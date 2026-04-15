"""
MNT-S13.1 — Corridor Multi-Source Bridge
==========================================
Connects the Maintenance Department's corridor analysis to the
Multi-Source Satellite Intelligence Center (SIC-S13) via the broker adapter.

Architecture:  Maintenance → [this bridge] → MultiSourceEngine → broker payload
No Sentinel/STAC calls here. All source logic lives in the SIC.

Public functions
----------------
call_multi_source_corridor()    — call SIC engine for a corridor bbox
enrich_detections_with_ms()     — upgrade SCL detections with fused evidence
build_sector_ranking()          — rank corridor sectors by inspection priority
build_ms_temporal_story()       — Arabic temporal narrative from fused evidence
"""

from __future__ import annotations

import logging
import math
from typing import Any, Dict, List, Optional, Tuple

log = logging.getLogger(__name__)

# Evidence level scores (for ranking arithmetic)
_EV_SCORE = {"observed": 4, "confirmed": 3, "estimated": 2, "inferred": 1, "unavailable": 0}
_SEV_SCORE = {"high": 3, "medium": 2, "low": 1}


# ─────────────────────────────────────────────────────────────────────────────
# 1. Multi-source engine call
# ─────────────────────────────────────────────────────────────────────────────

async def call_multi_source_corridor(
    bbox:      Tuple[float, float, float, float],
    year_from: int,
    year_to:   int,
) -> Dict[str, Any]:
    """
    Call the SIC MultiSourceEngine for a corridor bbox and return the
    full response dict {result: ..., broker: ...}.

    Never raises — on failure returns minimal fallback with limitations.
    """
    try:
        from gis_satellite.multi_source import MultiSourceEngine
        from gis_satellite.multi_source.broker_adapters import build_broker_payload

        engine = MultiSourceEngine()
        ms_result = await engine.retrieve(
            bbox=list(bbox),
            year_from=year_from,
            year_to=year_to,
            use_case="corridor",
        )
        result_dict = ms_result.to_dict()
        broker = build_broker_payload(
            result_dict,
            tenant_id="maintenance_department",
            department_target="corridor_maintenance",
        )
        return {"result": result_dict, "broker": broker}
    except Exception as e:
        log.warning(f"[MNT-S13.1] Multi-source corridor call failed: {e}")
        return {
            "result": {},
            "broker": {
                "multi_source": {
                    "source_stack":      [],
                    "primary_source":    "unavailable",
                    "evidence_level":    "unavailable",
                    "confidence":        0.0,
                    "temporal_class":    "unknown",
                    "strategy_note_ar":  f"لم يتم الحصول على بيانات متعددة المصادر: {str(e)[:80]}",
                },
                "fused_anomaly_context": {"anomalies": [], "anomaly_count": 0, "any_anomaly": False},
                "indicators": {},
                "evidence_notes": {"ar": [], "en": []},
                "limitations": [f"Multi-source engine unavailable: {str(e)[:80]}"],
            },
        }


# ─────────────────────────────────────────────────────────────────────────────
# 2. Detection enrichment
# ─────────────────────────────────────────────────────────────────────────────

def enrich_detections_with_ms(
    detections: List[Dict],
    ms_full:    Dict[str, Any],   # {result: ..., broker: ...}
    coords:     List[Tuple[float, float]],
) -> List[Dict]:
    """
    Upgrade existing SCL detections with fused multi-source evidence.

    Rules
    -----
    - If SAR moisture_signal=True → upgrade leak candidate evidence_level
    - If NDVI < 0.15 (broker anomaly) → confirm stress detection
    - If BSI > 0.5 + encroachment exists → raise severity
    - Append source_stack and evidence_level to every detection
    - Generate new MS-only candidates if SAR moisture when no SCL leak exists
    """
    broker  = ms_full.get("broker", {})
    ms_meta = broker.get("multi_source", {})
    ind     = broker.get("indicators", {})
    anomalies = broker.get("fused_anomaly_context", {}).get("anomalies", [])

    ev_level    = ms_meta.get("evidence_level", "unavailable")
    src_stack   = ms_meta.get("source_stack", [])
    confidence  = ms_meta.get("confidence", 0.0)
    moisture    = ind.get("moisture_signal")
    vv_db       = ind.get("vv_db")
    ndvi        = ind.get("ndvi")
    bsi         = ind.get("bsi")

    # Enrich all existing detections with common MS fields
    enriched = []
    for det in detections:
        d = dict(det)
        d["evidence_level"]    = ev_level
        d["source_stack"]      = src_stack
        d["ms_confidence"]     = round(confidence, 3)
        d["moisture_signal"]   = moisture
        d["evidence_notes_ar"] = broker.get("evidence_notes", {}).get("ar", [])

        # Upgrade leak candidate if SAR confirms moisture
        if d.get("type") == "leak" and moisture is True and vv_db is not None and vv_db > 3:
            d["evidence_level"] = _upgrade_level(ev_level)
            d["ms_confirmed_ar"] = "رادار Sentinel-1 يُعزز مؤشر التسرب — رطوبة أرضية مكتشفة"

        # Upgrade encroachment if BSI high
        if d.get("type") == "encroachment" and bsi is not None and bsi > 0.5:
            d["severity"]        = "high"
            d["ms_confirmed_ar"] = "مؤشر BSI مرتفع — تآكل توربة أو أنشطة إنشائية محتملة"

        enriched.append(d)

    # Generate new SAR-only leak candidate if moisture detected but no SCL leak exists
    has_leak = any(d.get("type") == "leak" for d in enriched)
    if moisture is True and vv_db is not None and vv_db > 5 and not has_leak:
        import uuid
        centre_lon, centre_lat = _corridor_centre(coords)
        enriched.append({
            "id":             f"sar-{uuid.uuid4().hex[:8]}",
            "type":           "leak",
            "label":          "مرشح تسرب SAR — رطوبة أرضية مكتشفة بالرادار",
            "lon":            round(centre_lon, 6),
            "lat":            round(centre_lat, 6),
            "severity":       "medium" if vv_db < 8 else "high",
            "confidence":     "medium",
            "evidence_level": ev_level,
            "source_stack":   src_stack,
            "ms_confidence":  round(confidence, 3),
            "moisture_signal": True,
            "source_type":    "observed",
            "data_source":    "Sentinel-1 SAR (SIC-S13)",
            "year_range":     "مستمر",
            "magnitude":      round(vv_db, 1),
            "corridor_id":    detections[0].get("corridor_id", "") if detections else "",
            "ms_confirmed_ar": f"VV الرادار={vv_db:.1f} dB — مستوى رطوبة أرضية غير معتاد",
            "details": {
                "vv_db":      vv_db,
                "source":     "Sentinel-1 SAR",
                "evidence_level": ev_level,
            },
        })

    # Generate stress candidate from NDVI anomaly if not already captured
    has_stress = any(d.get("type") == "stress" for d in enriched)
    if ndvi is not None and ndvi < 0.10 and not has_stress:
        import uuid
        centre_lon, centre_lat = _corridor_centre(coords)
        enriched.append({
            "id":             f"ndv-{uuid.uuid4().hex[:8]}",
            "type":           "stress",
            "label":          f"إجهاد بيئي حاد — NDVI={ndvi:.3f} (مصدر مدمج)",
            "lon":            round(centre_lon, 6),
            "lat":            round(centre_lat, 6),
            "severity":       "high",
            "confidence":     "medium",
            "evidence_level": ev_level,
            "source_stack":   src_stack,
            "ms_confidence":  round(confidence, 3),
            "moisture_signal": moisture,
            "source_type":    "observed",
            "data_source":    ", ".join(src_stack) if src_stack else "Multi-Source SIC-S13",
            "year_range":     "مستمر",
            "magnitude":      round((0.3 - max(ndvi, 0)) * 100, 1),
            "corridor_id":    detections[0].get("corridor_id", "") if detections else "",
            "ms_confirmed_ar": f"NDVI={ndvi:.3f} — تدهور نباتي حاد مرصود بصرياً",
            "details": {
                "ndvi":       ndvi,
                "source":     "multi-source optical fusion",
                "evidence_level": ev_level,
            },
        })

    return enriched


# ─────────────────────────────────────────────────────────────────────────────
# 3. Sector ranking
# ─────────────────────────────────────────────────────────────────────────────

def build_sector_ranking(
    coords:     List[Tuple[float, float]],
    detections: List[Dict],
    events:     List[Dict],
    ms_full:    Dict[str, Any],
    n_sectors:  int = 3,
) -> List[Dict]:
    """
    Divide corridor into N equal-length sectors and rank by inspection priority.

    Scoring per sector:
      count × evidence_weight × severity_weight + event_bonus
    Higher score → higher priority.
    """
    if len(coords) < 2 or not detections:
        return _empty_sector_ranking(coords, n_sectors)

    broker   = ms_full.get("broker", {})
    ev_level = broker.get("multi_source", {}).get("evidence_level", "estimated")
    ev_w     = _EV_SCORE.get(ev_level, 2) / 4.0

    # Split coords into N sectors
    n = len(coords)
    sector_size = max(1, n // n_sectors)
    sectors = []
    for i in range(n_sectors):
        start = i * sector_size
        end   = n if i == n_sectors - 1 else (i + 1) * sector_size
        chunk = coords[start:end]
        if not chunk:
            continue
        lon, lat = _corridor_centre(chunk)
        # Assign detections to this sector by corridor fraction
        frac_start = i / n_sectors
        frac_end   = (i + 1) / n_sectors
        sec_dets = _detections_in_fraction(detections, coords, frac_start, frac_end)
        sec_evts = _events_in_fraction(events, coords, frac_start, frac_end)

        det_count = len(sec_dets)
        evt_count = len(sec_evts)
        sev_sum   = sum(_SEV_SCORE.get(d.get("severity", "low"), 1) for d in sec_dets)
        score     = (det_count * 2 + sev_sum) * ev_w + evt_count * 1.5

        issue_types = list({d.get("type", "unknown") for d in sec_dets})
        sectors.append({
            "sector_id":         i + 1,
            "score":             round(score, 2),
            "detection_count":   det_count,
            "event_count":       evt_count,
            "evidence_grade":    ev_level,
            "issue_types":       issue_types,
            "centre_lat":        round(lat, 6),
            "centre_lon":        round(lon, 6),
            "frac_start":        round(frac_start, 2),
            "frac_end":          round(frac_end, 2),
        })

    # Sort by score descending; assign priority rank
    sectors.sort(key=lambda s: s["score"], reverse=True)
    priority_labels = ["فحص عاجل", "مراقبة مكثفة", "رصد دوري"]
    for rank, sec in enumerate(sectors):
        sec["priority"]         = rank + 1
        sec["priority_label_ar"] = priority_labels[rank] if rank < len(priority_labels) else f"أولوية {rank+1}"
        sec["recommended_action"] = _sector_action(sec["issue_types"], rank, sec.get("detection_count", 0))

    return sectors


# ─────────────────────────────────────────────────────────────────────────────
# 4. MS temporal story
# ─────────────────────────────────────────────────────────────────────────────

def build_ms_temporal_story(
    ms_full:   Dict[str, Any],
    year_from: int,
    year_to:   int,
) -> List[Dict]:
    """
    Build Arabic temporal narrative from fused multi-source evidence.
    Supplements the SCL-based narrative with source & confidence context.
    """
    broker   = ms_full.get("broker", {})
    ms_meta  = broker.get("multi_source", {})
    notes_ar = broker.get("evidence_notes", {}).get("ar", [])
    anoms    = broker.get("fused_anomaly_context", {}).get("anomalies", [])
    ev_level = ms_meta.get("evidence_level", "unavailable")
    src      = ms_meta.get("source_stack", [])
    conf     = ms_meta.get("confidence", 0.0)
    note_ar  = ms_meta.get("strategy_note_ar", "")

    story: List[Dict] = []

    if not src:
        story.append({
            "period":   f"{year_from}–{year_to}",
            "event":    "لا بيانات متعددة المصادر متاحة",
            "icon":     "unavailable",
            "detail_ar": "لم يتم الحصول على بيانات من محرك الأقمار المتعددة.",
        })
        return story

    # Opening: source stack summary
    src_ar = " + ".join([_src_name_ar(s) for s in src])
    story.append({
        "period":    f"{year_from}–{year_to}",
        "event":     f"مصادر: {src_ar}",
        "icon":      "sources",
        "detail_ar": (
            f"تحليل {year_from}–{year_to} باستخدام: {src_ar}. "
            f"ثقة: {conf:.0%} | مستوى الدليل: {ev_level}. "
            + (note_ar[:120] if note_ar else "")
        ),
    })

    # Anomaly narrative
    for anom in anoms:
        story.append({
            "period":    str(year_to),
            "event":     anom.get("ar", anom.get("en", "")),
            "icon":      anom.get("type", "anomaly"),
            "detail_ar": (
                f"إشارة [{anom.get('signal','')}] من {_src_name_ar(ms_meta.get('primary_source',''))} — "
                f"خطورة: {anom.get('severity','?')} — لا يُعدّ تأكيداً"
            ),
        })

    # Evidence notes
    for note in notes_ar[:2]:
        story.append({
            "period":    f"{year_from}–{year_to}",
            "event":     note[:80],
            "icon":      "evidence",
            "detail_ar": note,
        })

    return story


# ─────────────────────────────────────────────────────────────────────────────
# Internal helpers
# ─────────────────────────────────────────────────────────────────────────────

def _corridor_centre(coords: List[Tuple[float, float]]) -> Tuple[float, float]:
    if not coords:
        return (0.0, 0.0)
    lon = sum(c[0] for c in coords) / len(coords)
    lat = sum(c[1] for c in coords) / len(coords)
    return (lon, lat)


def _upgrade_level(level: str) -> str:
    order = ["unavailable", "inferred", "estimated", "confirmed", "observed"]
    idx = order.index(level) if level in order else 0
    return order[min(idx + 1, len(order) - 1)]


def _corridor_fraction(
    coords: List[Tuple[float, float]],
    target_lon: float,
    target_lat: float,
) -> float:
    """Estimate where a (lon, lat) point sits along the corridor (0=start,1=end)."""
    if len(coords) < 2:
        return 0.5
    min_dist, best_frac = float("inf"), 0.5
    for i, (lo, la) in enumerate(coords):
        d = math.sqrt((lo - target_lon) ** 2 + (la - target_lat) ** 2)
        if d < min_dist:
            min_dist = d
            best_frac = i / (len(coords) - 1)
    return best_frac


def _detections_in_fraction(
    detections: List[Dict],
    coords:     List[Tuple[float, float]],
    frac_start: float,
    frac_end:   float,
) -> List[Dict]:
    out = []
    for d in detections:
        lon = d.get("lon") or d.get("geometry", {}).get("lon", 0)
        lat = d.get("lat") or d.get("geometry", {}).get("lat", 0)
        frac = _corridor_fraction(coords, lon, lat)
        if frac_start <= frac < frac_end or (frac_end == 1.0 and frac <= frac_end):
            out.append(d)
    return out


def _events_in_fraction(
    events:    List[Dict],
    coords:    List[Tuple[float, float]],
    frac_start: float,
    frac_end:   float,
) -> List[Dict]:
    out = []
    for e in events:
        geo = e.get("geometry", {})
        lon = geo.get("lon", 0) or e.get("lon", 0)
        lat = geo.get("lat", 0) or e.get("lat", 0)
        frac = _corridor_fraction(coords, lon, lat)
        if frac_start <= frac < frac_end or (frac_end == 1.0 and frac <= frac_end):
            out.append(e)
    return out


def _sector_action(issue_types: List[str], rank: int, det_count: int) -> str:
    if not issue_types or det_count == 0:
        return "مراقبة دورية وإعادة التقييم"
    if rank == 0:
        if "leak" in issue_types:
            return "فحص ميداني عاجل — مؤشرات تسرب"
        if "encroachment" in issue_types:
            return "توثيق ميداني عاجل وإجراءات قانونية"
        return "فحص ميداني عاجل — مؤشرات إجهاد"
    if rank == 1:
        return "متابعة مكثفة خلال 30 يوماً"
    return "رصد دوري كل 60 يوماً"


def _src_name_ar(src: str) -> str:
    return {
        "sentinel-2": "Sentinel-2 بصري",
        "sentinel-1": "Sentinel-1 رادار",
        "landsat":    "Landsat أرشيف",
        "nisar":      "NISAR (غير متاح)",
    }.get(src, src or "غير محدد")


def _empty_sector_ranking(
    coords:    List[Tuple[float, float]],
    n_sectors: int,
) -> List[Dict]:
    result = []
    n = max(1, len(coords))
    for i in range(n_sectors):
        chunk = coords[i * (n // n_sectors): (i + 1) * (n // n_sectors)] if coords else []
        lon, lat = _corridor_centre(chunk) if chunk else (0.0, 0.0)
        result.append({
            "sector_id":          i + 1,
            "priority":           i + 1,
            "priority_label_ar":  "رصد دوري",
            "score":              0.0,
            "detection_count":    0,
            "event_count":        0,
            "evidence_grade":     "unavailable",
            "issue_types":        [],
            "centre_lat":         round(lat, 6),
            "centre_lon":         round(lon, 6),
            "frac_start":         round(i / n_sectors, 2),
            "frac_end":           round((i + 1) / n_sectors, 2),
            "recommended_action": "رصد دوري وإعادة التقييم",
        })
    return result
