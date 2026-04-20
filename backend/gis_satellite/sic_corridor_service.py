"""
gis_satellite.sic_corridor_service
====================================
Satellite Intelligence Center (SIC) — Corridor Analysis Service
================================================================

This module is the SINGLE authoritative source of satellite logic for
corridor analysis. Maintenance must NOT call any satellite source directly.

Architecture
------------
  Maintenance → call run_sic_corridor_analysis()
             → MultiSourceEngine (S1 SAR + S2 optical + Landsat)
             → SCL change detection (STAC year-by-year)
             → Fusion + Inference
             → Sector ranking
             → return SICCorridorResult

Public interface
----------------
  run_sic_corridor_analysis(coords, buffer_m, year_from, year_to,
                            corridor_id, progress_cb)
      → SICCorridorResult

  SICCorridorResult has:
    .events           merged CorridorEvent list
    .detections       raw detection points
    .temporal_data    epoch stats (for charts)
    .temporal_narrative  Arabic timeline story
    .satellite_analysis  full sat_analysis dict (for brain context)
    .sector_ranking   sector rank list (for sector tab)
    .ms_broker        multi-source broker payload
    .inferences       inferential engine output
    .is_segmented     bool
    .sector_count     int
    .sectors          list[sector summary]
    .source_stack     list[str]
    .confidence       float
"""

from __future__ import annotations

import asyncio
import logging
import math
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

log = logging.getLogger(__name__)

_SECTOR_MAX_KM2 = 400.0


# ─────────────────────────────────────────────────────────────────────────────
# Result type
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class SICCorridorResult:
    """Structured result returned to Maintenance. No satellite logic beyond here."""
    events:               List[Dict]        = field(default_factory=list)
    detections:           List[Dict]        = field(default_factory=list)
    temporal_data:        List[Dict]        = field(default_factory=list)
    temporal_narrative:   List[Dict]        = field(default_factory=list)
    satellite_analysis:   Dict[str, Any]    = field(default_factory=dict)
    sector_ranking:       List[Dict]        = field(default_factory=list)
    ms_broker:            Dict[str, Any]    = field(default_factory=dict)
    inferences:           List[Dict]        = field(default_factory=list)
    is_segmented:         bool              = False
    sector_count:         int               = 1
    sectors:              List[Dict]        = field(default_factory=list)
    source_stack:         List[str]         = field(default_factory=list)
    confidence:           float             = 0.0
    coverage_quality:     str              = "unknown"
    error:                Optional[str]     = None


# ─────────────────────────────────────────────────────────────────────────────
# Main entry point
# ─────────────────────────────────────────────────────────────────────────────

async def run_sic_corridor_analysis(
    coords:       List[Tuple[float, float]],
    buffer_m:     float,
    year_from:    int,
    year_to:      int,
    corridor_id:  str = "",
    progress_cb:  Optional[Callable] = None,
) -> SICCorridorResult:
    """
    Full satellite corridor analysis via the SIC.

    Steps
    -----
    1.  Plan strategy (single_progressive vs segmented)
    2.  Year-by-year STAC + SCL change detection
    3.  MultiSourceEngine — fused SAR + optical environmental context
    4.  Enrich detections with multi-source evidence
    5.  Inferential engine — hidden candidates
    6.  Merge to tracked events
    7.  Build temporal narratives (SCL + MS)
    8.  Sector ranking

    Parameters
    ----------
    progress_cb : async callable(progress_dict, partial_dets, partial_evts)
        Called after each epoch/sector for live UI updates. May be None.
    """
    async def _prog(phase: dict, dets: list = (), evts: list = ()) -> None:
        if progress_cb:
            try:
                await progress_cb(phase, list(dets), list(evts))
            except Exception as e:
                log.warning(f"[SIC] progress_cb error: {e}")

    try:
        return await _run_analysis(
            coords, buffer_m, year_from, year_to, corridor_id, _prog
        )
    except Exception as e:
        log.error(f"[SIC] corridor analysis error: {e}", exc_info=True)
        return SICCorridorResult(error=str(e))


# ─────────────────────────────────────────────────────────────────────────────
# Internal dispatcher
# ─────────────────────────────────────────────────────────────────────────────

async def _run_analysis(
    coords:       List[Tuple[float, float]],
    buffer_m:     float,
    year_from:    int,
    year_to:      int,
    corridor_id:  str,
    prog:         Callable,
) -> SICCorridorResult:

    from ai_orchestrator.adaptive_corridor_engine import plan_analysis
    from ai_orchestrator.inferential_engine import apply_inference
    from ai_orchestrator.event_merger import merge_to_events
    from ai_orchestrator.satellite_corridor_engine import (
        extract_corridor_bbox, bbox_area_km2, bbox_centre,
        _stac_search, _parse_stac_item,
        detect_change_between_epochs, build_map_actions,
        _build_temporal_narrative as _sat_temporal_narrative,
    )

    await prog({
        "phase":      "initializing",
        "message_ar": "مركز SIC يُعد التحليل — اختيار الاستراتيجية…",
        "strategy":   None,
    })

    plan = plan_analysis(coords, buffer_m, year_from, year_to)
    loop = asyncio.get_event_loop()

    # ── SINGLE PROGRESSIVE ────────────────────────────────────────────────────
    if not plan.needs_segmentation:
        sat_result, detections = await _run_single_progressive(
            coords, buffer_m, year_from, year_to, corridor_id,
            plan, loop, prog,
            extract_corridor_bbox, bbox_area_km2, bbox_centre,
            _stac_search, _parse_stac_item, detect_change_between_epochs,
            build_map_actions, merge_to_events,
        )
        is_segmented = False
        sector_count = 1
        sectors: List[Dict] = []

    # ── SEGMENTED ─────────────────────────────────────────────────────────────
    else:
        sat_result, detections = await _run_segmented(
            coords, buffer_m, year_from, year_to, corridor_id,
            plan, loop, prog, merge_to_events,
            extract_corridor_bbox, bbox_area_km2,
        )
        is_segmented = sat_result.get("segmented", False)
        sector_count = sat_result.get("sector_count", 1)
        sectors      = sat_result.get("sectors", [])

    sat_analysis = sat_result.get("satellite_analysis") or {}

    # ── MULTI-SOURCE ENRICHMENT (SAR + optical fusion) ────────────────────────
    await prog({
        "phase":      "multi_source_fusion",
        "message_ar": "مركز SIC يستدعي محرك الدمج متعدد المصادر (SAR + بصري)…",
    })
    bbox_for_ms = list(extract_corridor_bbox(coords, buffer_m))
    ms_full   = await _call_multisource(bbox_for_ms, year_from, year_to)
    ms_broker = ms_full.get("broker", {})
    ms_result = ms_full.get("result", {})
    source_stack = (ms_broker.get("multi_source") or {}).get("source_stack", [])
    confidence   = float((ms_broker.get("multi_source") or {}).get("confidence", 0))

    # Enrich detections with fused evidence
    detections = _enrich_detections(detections, ms_full, coords)

    # ── INFERENTIAL ENGINE ────────────────────────────────────────────────────
    await prog({
        "phase":      "inferring",
        "message_ar": "محرك الاستدلال يبحث عن مؤشرات مخفية…",
    })
    inferences = apply_inference(detections, sat_analysis.get("epochs_available", []))

    # ── MERGE EVENTS ──────────────────────────────────────────────────────────
    await prog({
        "phase":      "merging_events",
        "message_ar": "دمج الأحداث وبناء الجدول الزمني…",
    })
    events = merge_to_events(detections, coords)

    # ── TEMPORAL NARRATIVES ───────────────────────────────────────────────────
    # Changes are stored as dicts (via .to_dict()) inside sat_analysis.
    # _sat_temporal_narrative expects CorridorChange objects, so we skip it here;
    # _build_ms_story provides the multi-source timeline which is richer anyway.
    ms_story = _build_ms_story(ms_full, year_from, year_to)
    temporal_narrative = ms_story

    # ── SECTOR RANKING ────────────────────────────────────────────────────────
    sector_ranking = _build_sector_ranking(coords, detections, events, ms_full)

    # ── TEMPORAL DATA (charts) ────────────────────────────────────────────────
    epochs       = sat_analysis.get("epochs_available", [])
    temporal_data = _build_temporal_data(epochs, source_stack)

    return SICCorridorResult(
        events             = events,
        detections         = detections,
        temporal_data      = temporal_data,
        temporal_narrative = temporal_narrative,
        satellite_analysis = sat_analysis,
        sector_ranking     = sector_ranking,
        ms_broker          = ms_broker,
        inferences         = inferences,
        is_segmented       = is_segmented,
        sector_count       = sector_count,
        sectors            = sectors,
        source_stack       = source_stack,
        confidence         = confidence,
        coverage_quality   = sat_analysis.get("coverage_quality", "unknown"),
    )


# ─────────────────────────────────────────────────────────────────────────────
# Single-corridor progressive analysis
# ─────────────────────────────────────────────────────────────────────────────

async def _run_single_progressive(
    coords, buffer_m, year_from, year_to, corridor_id,
    plan, loop, prog,
    extract_corridor_bbox, bbox_area_km2, bbox_centre,
    _stac_search, _parse_stac_item, detect_change_between_epochs,
    build_map_actions, merge_to_events,
) -> Tuple[Dict, List[Dict]]:

    from ai_orchestrator.satellite_corridor_engine import _build_temporal_narrative as _sat_tn

    bbox        = extract_corridor_bbox(coords, buffer_m)
    centre      = bbox_centre(bbox)       # (lat, lon)
    area_km2    = bbox_area_km2(bbox)
    sorted_years = sorted(plan.epoch_windows.keys())

    all_epochs:     list = []
    all_changes:    list = []
    all_detections: list = []
    partial_events: list = []
    epoch_errors:   list = []

    for i, year in enumerate(sorted_years):
        start_d, end_d = plan.epoch_windows[year]

        await prog({
            "phase":             "loading_imagery",
            "current_year":      year,
            "years_done":        i,
            "total_years":       len(sorted_years),
            "strategy":          plan.strategy,
            "detections_so_far": len(all_detections),
            "message_ar":        f"SIC يحمّل بيانات {year} من Sentinel…",
        }, all_detections, partial_events)

        try:
            features = await loop.run_in_executor(
                None, _stac_search, bbox, start_d, end_d
            )
            epoch = _parse_stac_item(features[0], year, bbox) if features else None
            if epoch:
                all_epochs.append(epoch)
        except Exception as e:
            epoch_errors.append(f"{year}: {e}")
            log.warning(f"[SIC] STAC {year} error: {e}")

        await prog({
            "phase":             "analyzing_year",
            "current_year":      year,
            "years_done":        i + 1,
            "total_years":       len(sorted_years),
            "strategy":          plan.strategy,
            "detections_so_far": len(all_detections),
            "message_ar":        f"SIC يحلل مؤشرات التغيير لعام {year}…",
        }, all_detections, partial_events)

        # Change detection vs previous epoch
        if len(all_epochs) >= 2:
            chg = detect_change_between_epochs(all_epochs[-2], all_epochs[-1])
            all_changes.append(chg)
            if chg.change_type != "no_significant_change":
                det = _change_to_detection(chg.to_dict(), corridor_id, centre)
                if det:
                    all_detections.append(det)
                    from ai_orchestrator.event_merger import merge_to_events
                    partial_events = merge_to_events(all_detections, coords)
                    await prog({
                        "phase":             "analyzing_year",
                        "current_year":      year,
                        "years_done":        i + 1,
                        "total_years":       len(sorted_years),
                        "detections_so_far": len(all_detections),
                        "message_ar":        f"SIC اكتشف تغييراً في {year}!",
                    }, all_detections, partial_events)

    await prog({
        "phase":      "comparing_epochs",
        "strategy":   plan.strategy,
        "message_ar": "SIC يقارن الحقب الزمنية…",
    }, all_detections, partial_events)

    lat_c, lon_c = centre
    zones = [
        {
            "lat":         round(lat_c, 6),
            "lon":         round(lon_c, 6),
            "confidence":  chg.confidence,
            "year_range":  f"{chg.epoch_from}–{chg.epoch_to}",
            "change_type": chg.change_type,
            "magnitude":   round(chg.magnitude, 2),
        }
        for chg in all_changes
        if chg.change_type != "no_significant_change"
    ]

    avail = len(all_epochs)
    req   = len(sorted_years)
    cov_q = (
        "full"    if avail >= req         else
        "good"    if avail >= req * 0.67  else
        "partial" if avail >= req * 0.34  else
        "sparse"
    )

    basis = [
        "مصدر البيانات: Sentinel-2 L2A (Copernicus STAC) عبر مركز SIC-S13",
        f"نطاق التحليل: {area_km2:.2f} km² — bbox {list(bbox)}",
        f"عدد الحقب المحللة: {avail} من {req} مطلوبة",
    ]
    for e in all_epochs:
        basis.append(
            f"حقبة {e.year}: {e.date} — سحب {e.cloud_cover:.1f}% — نباتي {e.vegetation:.1f}%"
        )
    for ch in all_changes:
        basis.extend(ch.basis)

    epochs_dicts  = [e.to_dict() for e in all_epochs]
    changes_dicts = [ch.to_dict() for ch in all_changes]

    sat_analysis = {
        "changes_detected":  len(zones) > 0,
        "zones":             zones,
        "basis":             basis,
        "grounded":          True,
        "epochs_available":  epochs_dicts,
        "epochs_missing":    epoch_errors,
        "changes":           changes_dicts,
        "corridor_area_km2": round(area_km2, 3),
        "corridor_bbox":     list(bbox),
        "buffer_m":          buffer_m,
        "coverage_quality":  cov_q,
        "year_from":         year_from,
        "year_to":           year_to,
    }

    sat_result = {
        "success":            True,
        "grounded":           True,
        "source":             "SIC-S13 — Sentinel-2 L2A + SAR (progressive)",
        "satellite_analysis": sat_analysis,
        "map_actions":        build_map_actions(bbox, all_changes, coords),
        "segmented":          False,
        "sector_count":       1,
        "sectors":            [],
        "data": {
            "changes_detected": len(zones) > 0,
            "zone_count":       len(zones),
            "epochs_analyzed":  len(all_epochs),
        },
        "metadata": {
            "method":   "SIC_S13_progressive",
            "ml_used":  False,
            "grounded": True,
            "strategy": plan.strategy,
        },
    }

    # Final detections from sat_analysis zones
    sic_detections = _zones_to_detections(sat_analysis, corridor_id)
    # Merge with any incremental detections (same change, deduplicate by type)
    merged_dets = _dedup_detections(sic_detections or all_detections)

    return sat_result, merged_dets


# ─────────────────────────────────────────────────────────────────────────────
# Segmented corridor analysis
# ─────────────────────────────────────────────────────────────────────────────

async def _run_segmented(
    coords, buffer_m, year_from, year_to, corridor_id,
    plan, loop, prog, merge_to_events,
    extract_corridor_bbox, bbox_area_km2,
) -> Tuple[Dict, List[Dict]]:

    from ai_orchestrator.satellite_corridor_engine import (
        SatelliteCorridorEngine, segment_corridor_coords,
    )

    num_sectors = plan.sector_count
    await prog({
        "phase":          "analyzing_sector",
        "current_sector": 0,
        "total_sectors":  num_sectors,
        "strategy":       plan.strategy,
        "message_ar":     f"ممر طويل — SIC يُقسّمه إلى {num_sectors} قطاعات…",
    })

    # reuse existing segmentation logic via engine
    engine = SatelliteCorridorEngine()
    full_bbox = extract_corridor_bbox(coords, buffer_m)
    full_area = bbox_area_km2(full_bbox)

    segments = segment_corridor_coords(coords, buffer_m, max_area_km2=_SECTOR_MAX_KM2)
    sector_results: List[Dict] = []
    successful = 0
    all_detections: list = []

    for i, seg_coords in enumerate(segments):
        await prog({
            "phase":          "analyzing_sector",
            "current_sector": i + 1,
            "total_sectors":  len(segments),
            "strategy":       plan.strategy,
            "message_ar":     f"SIC يحلل القطاع {i+1} من {len(segments)}…",
        }, all_detections, [])

        try:
            r = await engine.analyze_corridor(
                coords=seg_coords, buffer_m=buffer_m,
                year_from=year_from, year_to=year_to,
            )
        except Exception as e:
            log.warning(f"[SIC] Sector {i+1} error: {e}")
            r = {"success": False, "error": str(e)}

        try:
            sb = extract_corridor_bbox(seg_coords, buffer_m)
            s_lat = round((sb[1] + sb[3]) / 2, 6)
            s_lon = round((sb[0] + sb[2]) / 2, 6)
        except Exception:
            s_lat, s_lon = coords[0][1], coords[0][0]

        sat = r.get("satellite_analysis") or {}
        sector_results.append({
            "sector_id":        i + 1,
            "sector_label":     f"Sector {i+1}/{len(segments)}",
            "success":          r.get("success", False),
            "area_km2":         sat.get("corridor_area_km2"),
            "changes_detected": sat.get("changes_detected", False),
            "zone_count":       len(sat.get("zones", [])),
            "epochs_count":     len(sat.get("epochs_available", [])),
            "coverage_quality": sat.get("coverage_quality", "unknown"),
            "centre_lat":       s_lat,
            "centre_lon":       s_lon,
            "zones":            sat.get("zones", []),
            "changes":          sat.get("changes", []),
            "epochs":           sat.get("epochs_available", []),
            "error":            r.get("error") if not r.get("success") else None,
        })
        if r.get("success"):
            successful += 1
            sec_dets = _zones_to_detections(sat, corridor_id)
            for d in sec_dets:
                d["sector_id"] = i + 1
            all_detections.extend(sec_dets)

    # Merge all sectors into one sat_analysis
    all_zones:   list = []
    all_changes: list = []
    all_epochs:  list = []
    basis = [
        f"SIC-S13 — تحليل مجزَّأ: {len(segments)} قطاعات | إجمالي: {full_area:.0f} km²",
        f"قطاعات ناجحة: {successful}/{len(segments)}",
    ]
    seen_epoch_ids: set = set()

    for sr in sector_results:
        if not sr["success"]:
            continue
        for z in sr["zones"]:
            z2 = dict(z)
            z2["sector_id"] = sr["sector_id"]
            z2["lat"] = z.get("lat") or sr["centre_lat"]
            z2["lon"] = z.get("lon") or sr["centre_lon"]
            all_zones.append(z2)
        for c in sr["changes"]:
            c2 = dict(c)
            c2["sector_id"] = sr["sector_id"]
            all_changes.append(c2)
        for e in sr["epochs"]:
            k = (e.get("year"), e.get("date"))
            if k not in seen_epoch_ids:
                seen_epoch_ids.add(k)
                all_epochs.append(e)

    all_epochs.sort(key=lambda e: str(e.get("year", "")))

    sat_analysis = {
        "changes_detected":  len(all_zones) > 0,
        "zones":             all_zones,
        "changes":           all_changes,
        "basis":             basis,
        "grounded":          True,
        "epochs_available":  all_epochs,
        "epochs_missing":    [],
        "corridor_area_km2": round(full_area, 3),
        "corridor_bbox":     list(full_bbox),
        "buffer_m":          buffer_m,
        "coverage_quality":  "partial",
        "year_from":         year_from,
        "year_to":           year_to,
        "segmented":         True,
        "sector_count":      len(segments),
    }

    sat_result = {
        "success":            successful > 0,
        "grounded":           True,
        "source":             "SIC-S13 — Sentinel-2 L2A + SAR (segmented)",
        "satellite_analysis": sat_analysis,
        "map_actions":        [],
        "segmented":          True,
        "sector_count":       len(segments),
        "sectors":            sector_results,
    }

    return sat_result, _dedup_detections(all_detections)


# ─────────────────────────────────────────────────────────────────────────────
# Multi-source engine call (SIC-S13)
# ─────────────────────────────────────────────────────────────────────────────

async def _call_multisource(
    bbox:      List[float],
    year_from: int,
    year_to:   int,
) -> Dict[str, Any]:
    """
    Call MultiSourceEngine directly (no HTTP hop — same process).
    Always returns a valid dict, never raises.
    """
    try:
        from gis_satellite.multi_source import MultiSourceEngine
        from gis_satellite.multi_source.broker_adapters import build_broker_payload

        engine = MultiSourceEngine()
        ms_result = await engine.retrieve(
            bbox=bbox,
            year_from=year_from,
            year_to=year_to,
            use_case="corridor",
        )
        result_dict = ms_result.to_dict()
        broker = build_broker_payload(
            result_dict,
            tenant_id="sic_corridor_service",
            department_target="corridor_maintenance",
        )
        return {"result": result_dict, "broker": broker}
    except Exception as e:
        log.warning(f"[SIC] MultiSourceEngine call failed: {e}")
        return {
            "result": {},
            "broker": {
                "multi_source": {
                    "source_stack": [], "primary_source": "unavailable",
                    "evidence_level": "unavailable", "confidence": 0.0,
                    "temporal_class": "unknown",
                    "strategy_note_ar": f"SIC: لم يتوفر دمج متعدد المصادر — {str(e)[:80]}",
                },
                "fused_anomaly_context": {"anomalies": [], "anomaly_count": 0, "any_anomaly": False},
                "indicators": {},
                "evidence_notes": {"ar": [], "en": []},
                "limitations": [f"multi-source engine unavailable: {str(e)[:80]}"],
            },
        }


# ─────────────────────────────────────────────────────────────────────────────
# Detection helpers (satellite logic — lives here, not in Maintenance)
# ─────────────────────────────────────────────────────────────────────────────

_CHANGE_TYPE_MAP = {
    "vegetation_loss":    ("stress",       "إجهاد بيئي — فقدان غطاء نباتي"),
    "water_expansion":    ("leak",         "تسرب محتمل — توسع مائي غير مبرر"),
    "ground_disturbance": ("encroachment", "تعدٍّ محتمل — اضطراب في الأرض"),
}


def _sev(det_type: str, mag: float) -> str:
    if det_type == "leak":
        return "high" if mag > 8 else "medium"
    return "high" if mag > 15 else "medium"


def _change_to_detection(
    change_dict: Dict,
    corridor_id: str,
    centre: Tuple[float, float],  # (lat, lon)
) -> Optional[Dict]:
    ctype = change_dict.get("change_type", "")
    if ctype not in _CHANGE_TYPE_MAP:
        return None
    mag = float(change_dict.get("magnitude") or 0)
    det_type, label_ar = _CHANGE_TYPE_MAP[ctype]
    lat, lon = centre
    yr = f"{change_dict.get('epoch_from','?')}–{change_dict.get('epoch_to','?')}"
    return {
        "id":          f"{det_type[:3]}-{uuid.uuid4().hex[:8]}",
        "corridor_id": corridor_id,
        "type":        det_type,
        "label":       label_ar,
        "lon":         round(lon, 6),
        "lat":         round(lat, 6),
        "severity":    _sev(det_type, mag),
        "confidence":  change_dict.get("confidence", "medium"),
        "source_type": "observed",
        "data_source": "SIC-S13 (Sentinel-2 L2A SCL)",
        "year_range":  yr,
        "magnitude":   mag,
        "details": {
            "change_type": ctype,
            "year_range":  yr,
            "magnitude":   f"{mag:.1f} نقطة مئوية",
            "confidence":  change_dict.get("confidence", "?"),
            "basis":       change_dict.get("basis", [])[:3],
        },
    }


def _zones_to_detections(sat_analysis: Dict, corridor_id: str) -> List[Dict]:
    """Map satellite zones list → detection points."""
    zones   = sat_analysis.get("zones", [])
    changes = {
        f"{c.get('epoch_from','')}–{c.get('epoch_to','')}": c
        for c in sat_analysis.get("changes", [])
        if c.get("epoch_from")
    }
    bbox   = sat_analysis.get("corridor_bbox", [])
    result = []
    for z in zones:
        ctype = z.get("change_type", "")
        if ctype not in _CHANGE_TYPE_MAP:
            continue
        mag = float(z.get("magnitude") or 0)
        det_type, label_ar = _CHANGE_TYPE_MAP[ctype]
        lon = z.get("lon")
        lat = z.get("lat")
        if lon is None or lat is None:
            if len(bbox) == 4:
                lon = (bbox[0] + bbox[2]) / 2
                lat = (bbox[1] + bbox[3]) / 2
            else:
                continue
        yr    = z.get("year_range", "")
        ch    = changes.get(yr, {})
        result.append({
            "id":          f"{det_type[:3]}-{uuid.uuid4().hex[:8]}",
            "corridor_id": corridor_id,
            "type":        det_type,
            "label":       label_ar,
            "lon":         round(float(lon), 6),
            "lat":         round(float(lat), 6),
            "severity":    _sev(det_type, mag),
            "confidence":  z.get("confidence", "medium"),
            "source_type": "observed",
            "data_source": "SIC-S13 (Sentinel-2 L2A SCL)",
            "year_range":  yr,
            "magnitude":   mag,
            "details": {
                "change_type": ctype,
                "year_range":  yr,
                "magnitude":   f"{mag:.1f} نقطة مئوية",
                "confidence":  z.get("confidence", "?"),
                "basis":       ch.get("basis", [])[:3],
            },
        })
    return result


def _dedup_detections(detections: List[Dict]) -> List[Dict]:
    """Keep first detection per (type, approx_location)."""
    seen: set = set()
    out:  list = []
    for d in detections:
        key = (
            d.get("type"),
            round(float(d.get("lon", 0)), 2),
            round(float(d.get("lat", 0)), 2),
            d.get("year_range"),
        )
        if key not in seen:
            seen.add(key)
            out.append(d)
    return out


# ─────────────────────────────────────────────────────────────────────────────
# Multi-source enrichment
# ─────────────────────────────────────────────────────────────────────────────

_EV_UPGRADE = {
    "unavailable": "inferred", "inferred": "estimated",
    "estimated": "confirmed",  "confirmed": "observed",
}

def _enrich_detections(
    detections: List[Dict],
    ms_full:    Dict,
    coords:     List[Tuple[float, float]],
) -> List[Dict]:
    """Upgrade SCL detections with multi-source evidence; add SAR-only candidates."""
    broker   = ms_full.get("broker", {})
    ms_meta  = broker.get("multi_source", {})
    ind      = broker.get("indicators", {})
    anoms    = broker.get("fused_anomaly_context", {}).get("anomalies", [])

    ev_level  = ms_meta.get("evidence_level", "unavailable")
    src_stack = ms_meta.get("source_stack", [])
    confidence = float(ms_meta.get("confidence", 0))
    moisture  = ind.get("moisture_signal")
    vv_db     = ind.get("vv_db")
    ndvi      = ind.get("ndvi")
    bsi       = ind.get("bsi")

    enriched = []
    for det in detections:
        d = dict(det)
        d["evidence_level"] = ev_level
        d["source_stack"]   = src_stack
        d["ms_confidence"]  = round(confidence, 3)

        if d.get("type") == "leak" and moisture is True and vv_db is not None and vv_db > 3:
            d["evidence_level"]  = _EV_UPGRADE.get(ev_level, ev_level)
            d["ms_confirmed_ar"] = "Sentinel-1 SAR يُعزّز مؤشر التسرب — رطوبة أرضية"
        if d.get("type") == "encroachment" and bsi is not None and bsi > 0.5:
            d["severity"]        = "high"
            d["ms_confirmed_ar"] = "BSI مرتفع — تآكل تربة أو أنشطة إنشائية"
        enriched.append(d)

    # SAR-only leak candidate
    has_leak = any(d.get("type") == "leak" for d in enriched)
    if moisture is True and vv_db is not None and vv_db > 5 and not has_leak:
        c_lon, c_lat = _corridor_centre(coords)
        enriched.append({
            "id":            f"sar-{uuid.uuid4().hex[:8]}",
            "corridor_id":   detections[0].get("corridor_id", "") if detections else "",
            "type":          "leak",
            "label":         f"مرشّح تسرب SAR — رطوبة أرضية (VV={vv_db:.1f} dB)",
            "lon":           round(c_lon, 6),
            "lat":           round(c_lat, 6),
            "severity":      "high" if vv_db >= 8 else "medium",
            "confidence":    "medium",
            "evidence_level": ev_level,
            "source_stack":  src_stack,
            "ms_confidence": round(confidence, 3),
            "moisture_signal": True,
            "source_type":   "observed",
            "data_source":   "SIC-S13 / Sentinel-1 SAR",
            "year_range":    "مستمر",
            "magnitude":     round(vv_db, 1),
            "details":       {"vv_db": vv_db, "source": "Sentinel-1 SAR"},
        })

    # NDVI stress candidate — threshold aligned with broker (0.15, not 0.10)
    has_stress = any(d.get("type") == "stress" for d in enriched)
    if ndvi is not None and ndvi < 0.15 and not has_stress:
        c_lon, c_lat = _corridor_centre(coords)
        enriched.append({
            "id":            f"ndv-{uuid.uuid4().hex[:8]}",
            "corridor_id":   detections[0].get("corridor_id", "") if detections else "",
            "type":          "stress",
            "label":         f"إجهاد بيئي مرشَّح — NDVI={ndvi:.3f} (دلالة شُح نباتي)",
            "lon":           round(c_lon, 6),
            "lat":           round(c_lat, 6),
            "severity":      "high" if ndvi < 0.05 else "medium",
            "confidence":    "medium",
            "evidence_level": ev_level,
            "source_stack":  src_stack,
            "ms_confidence": round(confidence, 3),
            "source_type":   "observed",
            "data_source":   "SIC-S13 / " + ("+".join(src_stack) if src_stack else "multi-source"),
            "year_range":    "مستمر",
            "magnitude":     round((0.3 - max(ndvi, 0)) * 100, 1),
            "details":       {"ndvi": ndvi, "source": "multi-source optical fusion"},
        })

    # ── ANOMALY BRIDGE ────────────────────────────────────────────────────────
    # Direct conversion: fused_anomaly_context.anomalies → corridor detections.
    # Only activates when enriched is still empty — avoids duplicate candidates.
    # Each detection is clearly labelled as a corridor-level estimate.
    if not enriched and anoms:
        enriched = _convert_ms_anomalies_to_detections(
            anoms, ms_meta, ind, coords,
            corridor_id=detections[0].get("corridor_id", "") if detections else "",
        )

    return enriched


def _convert_ms_anomalies_to_detections(
    anoms:       List[Dict],
    ms_meta:     Dict,
    ind:         Dict,
    coords:      List[Tuple[float, float]],
    corridor_id: str = "",
) -> List[Dict]:
    """
    Convert fused_anomaly_context.anomalies into corridor detections.

    Called only when all other detection paths produced zero results.
    All detections carry honest labels — no fake precision, no fabricated
    geometry beyond the corridor midpoint estimate.

    Anomaly type → detection type mapping
    ──────────────────────────────────────
    vegetation_loss  → stress   (إجهاد بيئي مرشَّح)
    moisture_anomaly → leak     (مرشّح تسرب — ترطيب SAR)
    heat_anomaly     → stress   (شذوذ حراري)
    *                → stress   (شذوذ بيئي مجهول النوع)
    """
    ev_level   = ms_meta.get("evidence_level", "estimated")
    src_stack  = ms_meta.get("source_stack", [])
    confidence = float(ms_meta.get("confidence", 0))
    c_lon, c_lat = _corridor_centre(coords)

    # Determine the approximate corridor fraction for each detection.
    # Without pixel-level geometry we use evenly-spaced fractions.
    n = len(anoms)
    results: List[Dict] = []

    for i, anom in enumerate(anoms):
        atype   = anom.get("type", "unknown")
        asev    = anom.get("severity", "medium")
        avalue  = anom.get("value")
        asignal = anom.get("signal", "")
        ar_text = anom.get("ar", anom.get("en", "شذوذ مكتشف"))

        # Place detection evenly along corridor if multiple anomalies
        frac = (i + 0.5) / n if n > 1 else 0.5
        idx  = max(0, min(len(coords) - 1, int(frac * len(coords))))
        det_lon = round(coords[idx][0], 6) if coords else round(c_lon, 6)
        det_lat = round(coords[idx][1], 6) if coords else round(c_lat, 6)

        if atype == "vegetation_loss":
            det_type = "stress"
            label    = f"إجهاد بيئي مرشَّح — {ar_text} [تقدير على مستوى الممر]"
            detail   = (
                f"محرك SIC-S13 رصد {ar_text} عبر دمج متعدد المصادر. "
                f"الإشارة: {asignal}. الموقع: تقدير منتصف الممر تقريباً."
            )
        elif atype == "moisture_anomaly":
            det_type = "leak"
            label    = f"مرشّح تسرب — رطوبة أرضية شاذة بالرادار [تقدير على مستوى الممر]"
            detail   = (
                f"Sentinel-1 SAR كشف {ar_text}. الإشارة: {asignal}. "
                f"الموقع: تقدير منتصف الممر — يتطلب فحصاً ميدانياً للتأكيد."
            )
        elif atype == "heat_anomaly":
            det_type = "stress"
            label    = f"شذوذ حراري مرشَّح — {ar_text} [تقدير على مستوى الممر]"
            detail   = (
                f"مؤشر الحرارة السطحية أعلى من الطبيعي. الإشارة: {asignal}. "
                f"قد يدل على احتقان حراري أو نشاط صناعي."
            )
        else:
            det_type = "stress"
            label    = f"شذوذ بيئي مرشَّح — {ar_text} [تقدير على مستوى الممر]"
            detail   = f"نوع الشذوذ: {atype}. الإشارة: {asignal}."

        results.append({
            "id":               f"ms-{atype[:4]}-{uuid.uuid4().hex[:8]}",
            "corridor_id":      corridor_id,
            "type":             det_type,
            "label":            label,
            "detail_ar":        detail,
            "lon":              det_lon,
            "lat":              det_lat,
            "severity":         asev,
            "confidence":       "medium",          # honest — corridor-level estimate
            "evidence_level":   ev_level,
            "source_stack":     src_stack,
            "ms_confidence":    round(confidence, 3),
            "source_type":      "observed",        # came from real satellite data
            "data_source":      "SIC-S13 / دمج متعدد المصادر",
            "year_range":       "مستمر",
            "magnitude":        round(float(avalue), 3) if avalue is not None else 0.0,
            "anomaly_type":     atype,
            "anomaly_signal":   asignal,
            "location_note":    "تقدير على مستوى الممر — لا تتوفر إحداثيات دقيقة بدون تحليل بكسل",
            "corridor_fraction": round(frac, 2),
            "details": {
                "anomaly_type":  atype,
                "signal":        asignal,
                "value":         avalue,
                "source":        "multi-source fusion broker",
                "honest_note":   "location is corridor midpoint estimate, not pixel-precise",
            },
        })

    log.info(f"[SIC] anomaly-bridge: converted {len(results)} anomalies → detections")
    return results


# ─────────────────────────────────────────────────────────────────────────────
# Sector ranking (geographic + evidence-weighted)
# ─────────────────────────────────────────────────────────────────────────────

_EV_SCORE = {"observed": 4, "confirmed": 3, "estimated": 2, "inferred": 1, "unavailable": 0}
_SEV_SCORE = {"high": 3, "medium": 2, "low": 1}


def _build_sector_ranking(
    coords:     List[Tuple[float, float]],
    detections: List[Dict],
    events:     List[Dict],
    ms_full:    Dict,
    n_sectors:  int = 3,
) -> List[Dict]:
    broker   = ms_full.get("broker", {})
    ev_level = (broker.get("multi_source") or {}).get("evidence_level", "estimated")
    ev_w     = _EV_SCORE.get(ev_level, 2) / 4.0

    if len(coords) < 2 or not detections:
        return _empty_sectors(coords, n_sectors, ev_level)

    n           = len(coords)
    sector_size = max(1, n // n_sectors)
    sectors     = []

    for i in range(n_sectors):
        start = i * sector_size
        end   = n if i == n_sectors - 1 else (i + 1) * sector_size
        chunk = coords[start:end]
        if not chunk:
            continue
        lon, lat   = _corridor_centre(chunk)
        frac_start = i / n_sectors
        frac_end   = (i + 1) / n_sectors
        sec_dets   = _dets_in_frac(detections, coords, frac_start, frac_end)
        sec_evts   = _evts_in_frac(events, coords, frac_start, frac_end)
        det_count  = len(sec_dets)
        sev_sum    = sum(_SEV_SCORE.get(d.get("severity", "low"), 1) for d in sec_dets)
        score      = (det_count * 2 + sev_sum) * ev_w + len(sec_evts) * 1.5
        issue_types = list({d.get("type", "unknown") for d in sec_dets})
        sectors.append({
            "sector_id":    i + 1,
            "score":        round(score, 2),
            "detection_count": det_count,
            "event_count":  len(sec_evts),
            "evidence_grade": ev_level,
            "issue_types":  issue_types,
            "centre_lat":   round(lat, 6),
            "centre_lon":   round(lon, 6),
            "frac_start":   round(frac_start, 2),
            "frac_end":     round(frac_end, 2),
        })

    sectors.sort(key=lambda s: s["score"], reverse=True)
    prio_labels = ["فحص عاجل", "مراقبة مكثفة", "رصد دوري"]
    for rank, sec in enumerate(sectors):
        sec["priority"]          = rank + 1
        sec["priority_label_ar"] = prio_labels[rank] if rank < len(prio_labels) else f"أولوية {rank+1}"
        sec["recommended_action"] = _sector_action(sec["issue_types"], rank, sec["detection_count"])
    return sectors


def _empty_sectors(coords, n, ev_level):
    result = []
    for i in range(n):
        chunk = coords[i * max(1, len(coords) // n): (i+1) * max(1, len(coords) // n)] if coords else []
        lon, lat = _corridor_centre(chunk) if chunk else (0.0, 0.0)
        result.append({
            "sector_id": i+1, "priority": i+1, "priority_label_ar": "رصد دوري",
            "score": 0.0, "detection_count": 0, "event_count": 0,
            "evidence_grade": ev_level, "issue_types": [],
            "centre_lat": round(lat, 6), "centre_lon": round(lon, 6),
            "frac_start": round(i/n, 2), "frac_end": round((i+1)/n, 2),
            "recommended_action": "رصد دوري وإعادة التقييم",
        })
    return result


def _corridor_centre(coords):
    if not coords:
        return (0.0, 0.0)
    return (sum(c[0] for c in coords)/len(coords), sum(c[1] for c in coords)/len(coords))


def _frac_along(coords, lon, lat):
    if len(coords) < 2:
        return 0.5
    best_i, best_d = 0, float("inf")
    for i, (lo, la) in enumerate(coords):
        d = math.sqrt((lo - lon)**2 + (la - lat)**2)
        if d < best_d:
            best_d, best_i = d, i
    return best_i / (len(coords) - 1)


def _dets_in_frac(dets, coords, fs, fe):
    out = []
    for d in dets:
        lon = d.get("lon") or 0; lat = d.get("lat") or 0
        f = _frac_along(coords, lon, lat)
        if fs <= f <= fe if fe == 1.0 else fs <= f < fe:
            out.append(d)
    return out


def _evts_in_frac(evts, coords, fs, fe):
    out = []
    for e in evts:
        geo = e.get("geometry", {})
        lon = geo.get("lon", 0) or e.get("lon", 0)
        lat = geo.get("lat", 0) or e.get("lat", 0)
        f = _frac_along(coords, lon, lat)
        if fs <= f <= fe if fe == 1.0 else fs <= f < fe:
            out.append(e)
    return out


def _sector_action(issue_types, rank, det_count):
    if not issue_types or det_count == 0:
        return "مراقبة دورية وإعادة التقييم"
    if rank == 0:
        if "leak" in issue_types:
            return "فحص ميداني عاجل — مؤشرات تسرب SAR + بصري"
        if "encroachment" in issue_types:
            return "توثيق ميداني عاجل — مؤشرات تعدٍّ"
        return "فحص ميداني عاجل — إجهاد بيئي حاد"
    if rank == 1:
        return "متابعة مكثفة خلال 30 يوماً"
    return "رصد دوري كل 60 يوماً"


# ─────────────────────────────────────────────────────────────────────────────
# Temporal data and MS story
# ─────────────────────────────────────────────────────────────────────────────

def _build_temporal_data(epochs: List[Dict], source_stack: List[str]) -> List[Dict]:
    src_label = " + ".join(source_stack) if source_stack else "SIC-S13 Multi-Source"
    return [
        {
            "year":          e.get("year"),
            "date":          e.get("date"),
            "confidence":    e.get("confidence"),
            "cloud_cover":   e.get("cloud_cover"),
            "vegetation":    round(e.get("statistics", {}).get("vegetation", 0), 2),
            "not_vegetated": round(e.get("statistics", {}).get("not_vegetated", 0), 2),
            "water":         round(e.get("statistics", {}).get("water", 0), 2),
            "source_type":   "observed",
            "data_source":   src_label,
        }
        for e in epochs
    ]


_SRC_AR = {
    "sentinel-2": "Sentinel-2 بصري",
    "sentinel-1": "Sentinel-1 رادار SAR",
    "landsat":    "Landsat أرشيف",
}


def _build_ms_story(ms_full: Dict, year_from: int, year_to: int) -> List[Dict]:
    broker  = ms_full.get("broker", {})
    ms_meta = broker.get("multi_source", {})
    src     = ms_meta.get("source_stack", [])
    ev      = ms_meta.get("evidence_level", "unavailable")
    conf    = float(ms_meta.get("confidence", 0))
    note_ar = ms_meta.get("strategy_note_ar", "")
    anoms   = broker.get("fused_anomaly_context", {}).get("anomalies", [])
    notes   = broker.get("evidence_notes", {}).get("ar", [])

    story = []
    if not src:
        return story

    src_ar = " + ".join(_SRC_AR.get(s, s) for s in src)
    story.append({
        "period":    f"{year_from}–{year_to}",
        "event":     f"SIC-S13 — مصادر: {src_ar}",
        "icon":      "sources",
        "detail_ar": (
            f"تحليل مدمج {year_from}–{year_to} | "
            f"ثقة: {conf:.0%} | مستوى الدليل: {ev}. "
            + (note_ar[:120] if note_ar else "")
        ),
    })
    for anom in anoms:
        story.append({
            "period":    str(year_to),
            "event":     anom.get("ar", anom.get("en", "")),
            "icon":      anom.get("type", "anomaly"),
            "detail_ar": (
                f"إشارة [{anom.get('signal','')}] — "
                f"خطورة: {anom.get('severity','?')} — لا يُعدّ تأكيداً"
            ),
        })
    for note in notes[:2]:
        story.append({
            "period": f"{year_from}–{year_to}",
            "event":  note[:80],
            "icon":   "evidence",
            "detail_ar": note,
        })
    return story
