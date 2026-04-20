"""
gis_satellite.leak_candidate_engine — MNT-S13.8
=================================================
Visual Leak Segmentation + Historical Traceback Engine.

Architecture (MNT-S13.6)
-------------------------
  Layer 1 — Screening
      Divide corridor buffer into N PatchWindows (~1.5 km each)
      Statistical pre-score using Copernicus SCL statistics

  Layer 2 — Visual Optical Segmentation (NEW)
      For patches passing statistical screening:
        - AWS Earth-search → best cloud-free Sentinel-2 L2A COG per year
        - Windowed COG read: Green (B03) + SWIR16 (B11) at OUT_PIXELS grid
        - MNDWI = (Green − SWIR16) / (Green + SWIR16 + 1) pixel-level
        - Threshold → wet binary mask
        - Connected component analysis → largest wet zone polygon
        - Per-year segmented polygon replaces coarse bbox geometry

  Layer 3 — Historical Traceback
      Track wet_fraction and MNDWI per patch across all years
      Classify temporal trend (new/expanding/stable/seasonal/unknown)
      Determines first_seen / last_seen from optical evidence

  Layer 4 — Evidence Fusion
      12-factor scoring model (11 MNT-S13.5 + 1 new):
          optical_segmentation — actual MNDWI-derived wet zone score
          All 11 MNT-S13.5 factors retained
      Trend boost applied post-scoring
      Optical polygon preferred over SCL bbox when available

All candidates carry honest labelling:
  "suspected leak candidate zone" — NEVER "confirmed leak"
  precision_level reflects actual data fidelity

Public API
----------
  run_refinement(coords, buffer_m, year_from, year_to,
                 corridor_id, ms_full, progress_cb)
      → list[LeakCandidate]  (sorted by score desc)
"""

from __future__ import annotations

import asyncio
import math
import uuid
import logging
from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

try:
    from gis_satellite.optical_segmentation_engine import (
        run_optical_segmentation,
        PatchOpticalSummary,
    )
    _OPTICAL_SEG_AVAILABLE = True
except ImportError:
    _OPTICAL_SEG_AVAILABLE = False

try:
    from gis_satellite.topographic_hydraulic_engine import (
        run_topo_hydraulic_analysis_sync,
        TopoHydroResult,
        MNDWI_TOPO_THR,
    )
    _TOPO_AVAILABLE = True
except ImportError:
    _TOPO_AVAILABLE = False

try:
    from gis_satellite.corridor_intelligence_engine import (
        run_corridor_intelligence,
        CorridorIntelligenceResult,
        EmissionPoint,
        HydraulicHeatmap,
    )
    _CIE_AVAILABLE = True
except ImportError:
    _CIE_AVAILABLE = False

log = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Tuning parameters — percentage scale (0–100)
# ─────────────────────────────────────────────────────────────────────────────

PATCH_LENGTH_M:     float = 1500.0   # Approximate along-corridor patch length (m)
MIN_PATCHES:        int   = 2        # Minimum number of patch windows
MAX_PATCHES:        int   = 30       # Cap per corridor analysis
WATER_BASELINE:     float = 2.5      # % — Natural water baseline for arid Libya corridor
VEG_BLOOM_THR:      float = 12.0     # % — Vegetation bloom threshold in desert zone
MOISTURE_DELTA_THR: float = 4.0      # pp — Year-over-year water% increase to flag
DARK_BASELINE:      float = 5.0      # % — Dark/shadow pixel baseline for wet-patch detection
NDWI_BASELINE:      float = 0.08     # NDWI-proxy above this indicates persistent wetness
MIN_PERSISTENCE:    int   = 2        # Anomaly must appear in ≥ this many years
MIN_SCORE:          float = 1.0      # Composite score cutoff
MIN_EVIDENCE_CH:    int   = 1        # Require ≥ 1 distinct evidence channel

# Trend boost / penalty modifiers applied to final score
TREND_BOOST: Dict[str, float] = {
    "new":       1.4,   # Recently emerged — highest concern
    "expanding": 1.25,  # Growing anomaly — elevated concern
    "stable":    1.0,   # Consistently present — no modifier
    "seasonal":  0.7,   # Alternating pattern — likely natural, reduce score
    "unknown":   0.9,   # Insufficient data
}

# MNT-S13.6 — Optical segmentation thresholds
OPT_SEG_MIN_STAT_SCORE:  float = 0.0   # Run optics on ALL patches (desert zones have near-zero baseline stats)
OPT_SEG_MNDWI_BONUS_MAX: float = 4.0   # Maximum extra score from optical MNDWI evidence
OPT_SEG_HIGH_MNDWI:      float = 0.30  # MNDWI mean ≥ this → full bonus
OPT_SEG_MIN_MNDWI:       float = 0.05  # MNDWI mean below this → no optical bonus

# MNT-S13.7 — Topographic-Hydraulic Validation score bonuses
TOPO_BONUS: Dict[str, float] = {
    "pressurized_leak_critical":                    4.0,
    "pressurized_leak_high":                        3.0,
    "high_confidence_infrastructure_leak_high":     2.5,
    "ambiguous_medium":                             0.5,
    "natural_accumulation_low":                    -2.0,   # false-positive suppression
    "no_moisture_observed_low":                     0.0,
}


# ─────────────────────────────────────────────────────────────────────────────
# Domain types
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class PatchWindow:
    patch_id:   int
    bbox:       Tuple[float, float, float, float]   # (min_lon, min_lat, max_lon, max_lat)
    center_lon: float
    center_lat: float
    frac:       float   # midpoint fraction along corridor (0–1)
    width_m:    float   # approximate geographic half-width × 2 (metres)
    length_m:   float   # approximate along-corridor patch length (metres)


@dataclass
class PatchEpoch:
    year:         int
    date:         str   = ""
    water_pct:    float = 0.0    # % (0–100) — from SCL water class
    veg_pct:      float = 0.0    # % (0–100) — from SCL vegetation class
    cloud_cover:  float = 100.0  # % (0–100)
    is_valid:     bool  = False   # False if cloud > 70 or STAC returned nothing
    change_type:  str   = ""     # "water_increase" | "vegetation_bloom" | ""
    magnitude:    float = 0.0    # pp magnitude of detected change
    # MNT-S13.5 additions — optical wetness signals
    dark_pct:     float = 0.0    # % dark/shadow pixels — wet-patch proxy
    bare_soil_pct: float = 0.0   # % bare soil — inverse wetness indicator
    ndwi_proxy:   float = 0.0    # (water_pct - bare_soil_pct)/(water_pct + bare_soil_pct + 1)
    #                               Approximate NDWI from SCL class fractions (0–1)


@dataclass
class LeakCandidate:
    candidate_id:           str
    geometry_polygon:       List[List[float]]   # [[lon, lat], ...] closed ring
    center_lat:             float
    center_lon:             float
    distance_to_corridor_m: float   # 0 = intersects centreline (by construction)
    first_seen:             str     # e.g. "2018"
    last_seen:              str     # e.g. "2023"
    confidence:             str     # "weak" | "moderate" | "high"
    precision_level:        str     # "corridor-level" | "sector-level" | "patch-level"
    evidence:               List[Dict]
    score:                  float
    recommended_action:     str
    label_ar:               str
    honest_note:            str
    anomaly_type:           str     # dominant anomaly class
    patch_id:               int
    frac_along_corridor:    float
    # MNT-S13.5 additions — temporal traceback & source stack
    temporal_trend:         str  = "unknown"  # "new"|"expanding"|"stable"|"seasonal"|"unknown"
    persistence_years:      int  = 0          # count of years with anomaly signal
    source_stack:           List[str] = field(default_factory=list)   # e.g. ["sentinel-2"]
    historical_years:       List[int] = field(default_factory=list)   # years anomaly was active
    # MNT-S13.7 additions — topographic-hydraulic validation
    topo_risk:              str   = "unknown"   # "critical"|"high"|"medium"|"low"|"unknown"
    slope_deg:              float = 0.0         # terrain slope at candidate center (degrees)
    slope_pct:              float = 0.0         # slope as percentage
    aspect_deg:             float = 0.0         # aspect (0=N, 90=E, clockwise)
    twi_value:              float = 0.0         # Topographic Wetness Index
    flow_direction_ar:      str   = ""          # Arabic compass direction of flow
    leak_type_topo:         str   = "unknown"   # topographic leak classification
    topo_report_ar:         str   = ""          # full Arabic topographic risk report
    downstream_path:        List[List[float]] = field(default_factory=list)  # [[lon,lat],...]
    downstream_distance_m:  float = 0.0         # downstream impact zone extent (m)
    # MNT-S13.8 additions — corridor intelligence (desert baseline, heatmap, longitudinal)
    desert_anomaly_score:   float = 0.0         # 0–1 residual vs dry background
    longitudinal_score:     float = 0.0         # 0–1 alignment with corridor axis
    heatmap_peak_count:     int   = 0           # number of detected emission points
    heatmap_pattern:        str   = "unknown"   # "point_source"|"longitudinal"|"diffuse"|...
    leak_subtype:           str   = "unknown"   # "valve_chamber_leak"|"pipe_body_leak"|"unknown"
    valve_proximity_m:      float = -1.0        # distance to nearest valve (-1 = unknown)
    nearest_valve_id:       str   = ""          # nearest valve identifier
    emission_points:        List[Dict] = field(default_factory=list)  # serialised EmissionPoints
    intelligence_report_ar: str   = ""          # full Arabic MNT-S13.8 unified report
    # MNT-S13.9: per-year MNDWI growth chart data {"2017": 0.52, "2019": 0.71, ...}
    mndwi_growth_chart:     Dict[str, float] = field(default_factory=dict)


# ─────────────────────────────────────────────────────────────────────────────
# Public entry point
# ─────────────────────────────────────────────────────────────────────────────

async def run_refinement(
    coords:      List[Tuple[float, float]],
    buffer_m:    float,
    year_from:   int,
    year_to:     int,
    corridor_id: str                     = "",
    ms_full:     Optional[Dict]          = None,
    progress_cb: Optional[Callable]      = None,
) -> List[LeakCandidate]:
    """
    Run patch-level refinement over a corridor.

    Parameters
    ----------
    coords      : [[lon, lat], ...] centreline coordinates
    buffer_m    : half-width buffer (metres)
    year_from   : analysis start year
    year_to     : analysis end year
    corridor_id : corridor DB identifier (for candidate tagging)
    ms_full     : pre-computed multi-source dict from _call_multisource()
    progress_cb : async callable({phase, message_ar, current_patch, total_patches, ...})
    """
    ms_full = ms_full or {}

    async def _prog(info: dict) -> None:
        if progress_cb:
            try:
                await progress_cb(info)
            except Exception as e:
                log.debug(f"[REFINE] progress_cb error: {e}")

    try:
        return await _refine_inner(
            coords, buffer_m, year_from, year_to, corridor_id, ms_full, _prog
        )
    except Exception as e:
        log.error(f"[REFINE] Fatal error: {e}", exc_info=True)
        return []


# ─────────────────────────────────────────────────────────────────────────────
# Core refinement pipeline
# ─────────────────────────────────────────────────────────────────────────────

async def _refine_inner(
    coords, buffer_m, year_from, year_to, corridor_id, ms_full, prog,
) -> List[LeakCandidate]:

    await prog({
        "phase":      "dividing",
        "message_ar": "تقسيم الممر إلى نوافذ بحث مكانية…",
        "current_patch": 0, "total_patches": 0, "candidate_count": 0,
    })

    # ── Step 1: Patch generation ───────────────────────────────────────────────
    patches = _generate_patches(coords, buffer_m)
    n       = len(patches)

    await prog({
        "phase":         "patches_ready",
        "message_ar":    f"تم إنشاء {n} نافذة تحليل — بدء الاستعلام الفضائي…",
        "total_patches": n,
        "current_patch": 0,
        "candidate_count": 0,
    })

    # ── Step 2: Lazy satellite imports ─────────────────────────────────────────
    try:
        from ai_orchestrator.adaptive_corridor_engine import plan_analysis
        from ai_orchestrator.satellite_corridor_engine import (
            _stac_search, _parse_stac_item,
        )
    except ImportError as e:
        log.error(f"[REFINE] Cannot import satellite engine: {e}")
        return []

    # Compute date-range windows once (shared across all patches)
    plan         = plan_analysis(coords, buffer_m, year_from, year_to)
    epoch_wins   = plan.epoch_windows        # {year: (start_date, end_date)}
    sorted_years = sorted(epoch_wins.keys())
    total_epochs = len(sorted_years)
    loop         = asyncio.get_event_loop()

    patch_epochs: Dict[int, List[PatchEpoch]] = {p.patch_id: [] for p in patches}

    # ── Step 3: Year-by-year concurrent STAC query ────────────────────────────
    for yr_idx, year in enumerate(sorted_years):
        start_d, end_d = epoch_wins[year]

        await prog({
            "phase":               "querying_stac",
            "message_ar":          f"تحميل صور القمر الصناعي: سنة {year} ({yr_idx + 1} من {total_epochs})",
            "current_patch":       0,
            "total_patches":       n,
            "current_epoch":       yr_idx + 1,
            "total_epochs":        total_epochs,
            "current_stage_label": f"تحميل البيانات: {year} ({yr_idx + 1}/{total_epochs})",
            "candidate_count":     0,
            "progress_ratio":      round(0.45 + 0.07 * ((yr_idx + 1) / total_epochs), 3),
        })

        # MNT-S13.5: Default-argument capture avoids Python closure bug —
        # without _sd/_ed, all concurrent tasks would share the LAST year's dates.
        async def _fetch_patch(
            patch: PatchWindow,
            _sd: str = start_d,
            _ed: str = end_d,
            _yr: int = year,
        ) -> Tuple[int, Any]:
            try:
                feats = await loop.run_in_executor(
                    None, _stac_search, patch.bbox, _sd, _ed
                )
                if not feats:
                    return (patch.patch_id, None)
                # MNT-S13.5: Best-scene selection — pick scene with lowest cloud cover
                best = min(
                    feats,
                    key=lambda f: float(
                        (f.get("properties") or {}).get("eo:cloud_cover", 100)
                    ),
                )
                return (patch.patch_id, _parse_stac_item(best, _yr, patch.bbox))
            except Exception as ex:
                log.debug(f"[REFINE] P{patch.patch_id} Y{year}: {ex}")
                return (patch.patch_id, None)

        fetch_tasks = [_fetch_patch(p) for p in patches]
        results     = await asyncio.gather(*fetch_tasks)

        for pid, epoch_obj in results:
            if epoch_obj is None:
                patch_epochs[pid].append(PatchEpoch(year=year, is_valid=False))
                continue

            raw_stats = getattr(epoch_obj, "statistics", {}) or {}
            if not isinstance(raw_stats, dict):
                raw_stats = {}

            # Statistics are stored as percentages (0–100)
            veg_pct   = float(
                getattr(epoch_obj, "vegetation", raw_stats.get("vegetation", 0)) or 0
            )
            water_pct = float(raw_stats.get("water", 0) or 0)
            cloud_pct = float(getattr(epoch_obj, "cloud_cover", 100.0) or 100.0)

            # MNT-S13.5: Extract additional SCL class fractions for wetness signals
            # dark_pct  = shadow + dark area pixels (SCL class 2/3) — wet-patch optical proxy
            # bare_soil_pct = SCL bare soil (class 5) — inversely related to moisture
            dark_pct      = float(raw_stats.get("dark", raw_stats.get("shadow", 0)) or 0)
            bare_soil_pct = float(raw_stats.get("bare_soil", raw_stats.get("bare", 0)) or 0)
            # NDWI-proxy: positive = wetter than bare, range constrained to [-1,1]
            ndwi_num   = water_pct - bare_soil_pct
            ndwi_den   = water_pct + bare_soil_pct + 1.0   # +1 avoids div/0
            ndwi_proxy = round(max(-1.0, min(1.0, ndwi_num / ndwi_den)), 4)

            patch_epochs[pid].append(PatchEpoch(
                year          = year,
                date          = str(getattr(epoch_obj, "date", year)),
                water_pct     = water_pct,
                veg_pct       = veg_pct,
                cloud_cover   = cloud_pct,
                is_valid      = cloud_pct < 70.0,
                dark_pct      = dark_pct,
                bare_soil_pct = bare_soil_pct,
                ndwi_proxy    = ndwi_proxy,
            ))

    # ── Step 4: Temporal change analysis per patch ────────────────────────────
    await prog({
        "phase":         "temporal",
        "message_ar":    "تحليل التغيرات الزمنية لكل نافذة…",
        "current_patch": 0,
        "total_patches": n,
        "candidate_count": 0,
    })

    for patch in patches:
        epochs = patch_epochs[patch.patch_id]
        valid  = [e for e in epochs if e.is_valid]
        for j in range(1, len(valid)):
            prev, cur = valid[j - 1], valid[j]
            d_water = cur.water_pct - prev.water_pct
            d_veg   = cur.veg_pct   - prev.veg_pct
            if d_water >= MOISTURE_DELTA_THR:
                cur.change_type = "water_increase"
                cur.magnitude   = round(d_water, 2)
            elif d_veg >= 8.0 and cur.veg_pct >= VEG_BLOOM_THR:
                cur.change_type = "vegetation_bloom"
                cur.magnitude   = round(d_veg, 2)

    # ── Step 5: Score each patch → candidate or None ──────────────────────────
    await prog({
        "phase":               "scoring",
        "message_ar":          "تقييم المرشّحين بنموذج الأدلة متعددة المحاور…",
        "current_patch":       0,
        "total_patches":       n,
        "current_epoch":       total_epochs,
        "total_epochs":        total_epochs,
        "current_stage_label": "تسجيل المرشّحين",
        "candidate_count":     0,
        "progress_ratio":      0.55,
    })

    broker       = ms_full.get("broker", {})
    ms_meta      = broker.get("multi_source", {}) or {}
    ind          = broker.get("indicators", {}) or {}
    anoms        = broker.get("fused_anomaly_context", {}).get("anomalies", [])
    sar_moisture = bool(ind.get("moisture_signal", False))
    vv_db        = float(ind.get("vv_db") or 0)
    ndvi         = ind.get("ndvi")
    src_stack    = ms_meta.get("source_stack", [])

    # ── Step 5a: Optical Segmentation (MNT-S13.6) ────────────────────────────
    # Run visual MNDWI segmentation on all patches concurrently.
    # This uses AWS Earth-search COGs — runs in executor to stay non-blocking.
    optical_summaries: Dict[int, "PatchOpticalSummary"] = {}

    if _OPTICAL_SEG_AVAILABLE:
        await prog({
            "phase":               "optical_segmentation",
            "message_ar":          "تحليل الصور الجوية (MNDWI) — تقسيم المناطق الرطبة...",
            "current_patch":       0,
            "total_patches":       n,
            "current_epoch":       total_epochs,
            "total_epochs":        total_epochs,
            "current_stage_label": "التقطيع البصري للمناطق",
            "candidate_count":     0,
            "progress_ratio":      0.52,
        })

        # Compute a quick statistical pre-score for each patch to decide optics priority
        # This avoids running COG reads on patches with no statistical signal at all
        def _quick_stat_score(epochs: List["PatchEpoch"]) -> float:
            valid = [e for e in epochs if e.is_valid]
            if not valid:
                return 0.0
            max_water = max((e.water_pct for e in valid), default=0.0)
            max_veg   = max((e.veg_pct for e in valid), default=0.0)
            max_dark  = max((e.dark_pct for e in valid), default=0.0)
            s = 0.0
            if max_water >= WATER_BASELINE:
                s += (max_water / WATER_BASELINE) * 0.4
            if max_veg >= VEG_BLOOM_THR:
                s += (max_veg / VEG_BLOOM_THR) * 0.3
            if max_dark >= DARK_BASELINE:
                s += 0.3
            return s

        # Build concurrent optical segmentation tasks for ALL patches
        # (low pre-score patches just tend to return no segment — harmless)
        opt_tasks = []
        for patch in patches:
            pre_score = _quick_stat_score(patch_epochs[patch.patch_id])
            if pre_score >= OPT_SEG_MIN_STAT_SCORE:
                task = run_optical_segmentation(
                    patch_id      = patch.patch_id,
                    bbox          = patch.bbox,
                    epoch_windows = {yr: epoch_wins[yr] for yr in sorted_years},
                    loop          = loop,
                )
                opt_tasks.append((patch.patch_id, task))

        if opt_tasks:
            done_opt = 0
            total_opt = len(opt_tasks)
            pid_map = {id(t): pid for pid, t in opt_tasks}
            futures = {asyncio.ensure_future(t): pid for pid, t in opt_tasks}
            for fut in asyncio.as_completed(list(futures.keys())):
                pid = futures[fut]
                done_opt += 1
                try:
                    result = await fut
                    if result is not None:
                        optical_summaries[pid] = result
                except Exception as ex:
                    log.warning(f"[REFINE] Optical seg P{pid} EXCEPTION: {type(ex).__name__}: {ex}")
                await prog({
                    "phase":               "optical_segmentation",
                    "message_ar":          f"تحليل الصور البصرية: نافذة {done_opt} من {total_opt}",
                    "current_patch":       done_opt,
                    "total_patches":       total_opt,
                    "current_epoch":       total_epochs,
                    "total_epochs":        total_epochs,
                    "current_stage_label": f"التقطيع البصري {done_opt}/{total_opt}",
                    "candidate_count":     0,
                    "progress_ratio":      round(0.52 + 0.18 * (done_opt / total_opt), 3),
                })

        log.info(f"[REFINE] Optical segmentation: {len(optical_summaries)}/{n} patches with results")

    # ── Step 5b: Topographic-Hydraulic Validation (MNT-S13.7) ────────────────
    # Run full 30m SRTM terrain analysis for qualifying patches.
    # Determines slope, TWI, flow direction, downstream path, and whether
    # the observed moisture is consistent with terrain or signals a pipe leak.
    topo_results: Dict[int, "TopoHydroResult"] = {}

    if _TOPO_AVAILABLE:
        await prog({
            "phase":               "topo_analysis",
            "message_ar":          "التحقق الطبوغرافي-الهيدرولوجي (SRTM-30م) — تحليل الانحدار والتدفق…",
            "current_patch":       0,
            "total_patches":       n,
            "current_epoch":       total_epochs,
            "total_epochs":        total_epochs,
            "current_stage_label": "التحليل الطبوغرافي",
            "candidate_count":     0,
            "progress_ratio":      0.70,
        })

        # Run for patches with meaningful optical MNDWI or strong statistical signal
        topo_tasks = []
        for patch in patches:
            opt     = optical_summaries.get(patch.patch_id)
            mndwi   = opt.best_mndwi if opt is not None else 0.0
            pre_s   = _quick_stat_score(patch_epochs[patch.patch_id])
            if mndwi >= MNDWI_TOPO_THR or pre_s >= OPT_SEG_MIN_STAT_SCORE:
                topo_tasks.append((
                    patch.patch_id,
                    loop.run_in_executor(
                        None,
                        run_topo_hydraulic_analysis_sync,
                        patch.patch_id,
                        patch.bbox,
                        mndwi,
                    ),
                ))

        if topo_tasks:
            done_topo = 0
            total_topo = len(topo_tasks)
            topo_futures = {asyncio.ensure_future(t): pid for pid, t in topo_tasks}
            topo_res_map: dict = {}
            for fut in asyncio.as_completed(list(topo_futures.keys())):
                pid = topo_futures[fut]
                done_topo += 1
                try:
                    res = await fut
                    topo_res_map[pid] = res
                except Exception as ex:
                    log.debug(f"[REFINE] Topo P{pid}: {ex}")
                    topo_res_map[pid] = ex
                await prog({
                    "phase":               "topo_analysis",
                    "message_ar":          f"التحقق الطبوغرافي: نافذة {done_topo} من {total_topo}",
                    "current_patch":       done_topo,
                    "total_patches":       total_topo,
                    "current_epoch":       total_epochs,
                    "total_epochs":        total_epochs,
                    "current_stage_label": f"التحليل الطبوغرافي {done_topo}/{total_topo}",
                    "candidate_count":     0,
                    "progress_ratio":      round(0.70 + 0.12 * (done_topo / total_topo), 3),
                })
            # flatten to list for compatibility
            topo_res = [(pid, topo_res_map.get(pid)) for pid, _ in topo_tasks]
            for (pid, _), res in topo_res:
                if isinstance(res, Exception):
                    log.debug(f"[REFINE] Topo P{pid}: {res}")
                elif res is not None and not res.error_note:
                    topo_results[pid] = res

        log.info(f"[REFINE] Topo analysis: {len(topo_results)}/{n} patches completed")

    # ── Step 5c: Corridor Intelligence (MNT-S13.8) ───────────────────────────
    # Desert background subtraction, hydraulic heatmap, local peak detection,
    # longitudinal pattern, spectral unmixing, and ROW spatial filter.
    cie_results: Dict[int, "CorridorIntelligenceResult"] = {}

    if _CIE_AVAILABLE:
        await prog({
            "phase":               "corridor_intelligence",
            "message_ar":          "الذكاء الموحد للممر — طرح الخلفية الصحراوية وتحليل البؤر…",
            "current_patch":       0,
            "total_patches":       n,
            "current_epoch":       total_epochs,
            "total_epochs":        total_epochs,
            "current_stage_label": "الذكاء الموحد",
            "candidate_count":     0,
            "progress_ratio":      0.82,
        })

        corridor_bearing = _corridor_bearing_deg(coords)
        # Retrieve valve_locations from ms_full passthrough if provided
        valve_locs = []
        try:
            valve_locs = (
                (ms_full or {})
                .get("broker", {})
                .get("valve_locations_passthrough", {})
                .get("valve_locations", [])
            )
        except Exception:
            pass

        cie_tasks = []
        for patch in patches:
            opt = optical_summaries.get(patch.patch_id)
            topo = topo_results.get(patch.patch_id)
            pre_s = _quick_stat_score(patch_epochs[patch.patch_id])
            mndwi_v = opt.best_mndwi if opt is not None else 0.0
            # Only run CIE if there are optical results or strong topo signal
            if opt is not None and (mndwi_v >= 0.05 or pre_s >= OPT_SEG_MIN_STAT_SCORE):
                cie_tasks.append((
                    patch.patch_id,
                    run_corridor_intelligence(
                        patch_id             = patch.patch_id,
                        bbox                 = patch.bbox,
                        optical_summary      = opt,
                        corridor_bearing_deg = corridor_bearing,
                        valve_locations      = valve_locs,
                        topo_result          = topo,
                        loop                 = loop,
                        executor             = None,
                    ),
                ))

        if cie_tasks:
            done_cie = 0
            total_cie = len(cie_tasks)
            cie_futures = {asyncio.ensure_future(t): pid for pid, t in cie_tasks}
            for fut in asyncio.as_completed(list(cie_futures.keys())):
                pid = cie_futures[fut]
                done_cie += 1
                try:
                    res = await fut
                    if res is not None and not res.error_note:
                        cie_results[pid] = res
                except Exception as ex:
                    log.debug(f"[REFINE] CIE P{pid}: {ex}")
                await prog({
                    "phase":               "corridor_intelligence",
                    "message_ar":          f"الذكاء الموحد: نافذة {done_cie} من {total_cie}",
                    "current_patch":       done_cie,
                    "total_patches":       total_cie,
                    "current_epoch":       total_epochs,
                    "total_epochs":        total_epochs,
                    "current_stage_label": f"ذكاء الممر {done_cie}/{total_cie}",
                    "candidate_count":     0,
                    "progress_ratio":      round(0.82 + 0.10 * (done_cie / total_cie), 3),
                })

        log.info(f"[REFINE] CIE analysis: {len(cie_results)}/{n} patches completed")

    candidates: List[LeakCandidate] = []
    for pi, patch in enumerate(patches):
        epochs_for_patch = patch_epochs[patch.patch_id]
        # MNT-S13.5: compute temporal trend before scoring so scorer can use it
        trend = _classify_temporal_trend(epochs_for_patch)
        # MNT-S13.6: pass optical summary (may be None if seg not available/ran)
        opt_summary  = optical_summaries.get(patch.patch_id)
        topo_result  = topo_results.get(patch.patch_id)
        cie_result   = cie_results.get(patch.patch_id)   # MNT-S13.8
        cand = _score_patch(
            patch, epochs_for_patch,
            coords, buffer_m,
            sar_moisture, vv_db, ndvi, src_stack, anoms,
            corridor_id, year_from, year_to,
            temporal_trend=trend,
            optical_summary=opt_summary,
            topo_result=topo_result,
            cie_result=cie_result,
        )
        if cand is not None:
            candidates.append(cand)
            # Emit partial candidates progressively so UI can render them mid-run
            await prog({
                "phase":               "scoring",
                "message_ar":          f"نافذة {pi + 1}/{n} — {len(candidates)} مرشّح حتى الآن",
                "current_patch":       pi + 1,
                "total_patches":       n,
                "current_epoch":       total_epochs,
                "total_epochs":        total_epochs,
                "current_stage_label": f"نافذة {pi + 1}/{n} → مرشّح",
                "candidate_count":     len(candidates),
                "progress_ratio":      round(0.55 + 0.35 * ((pi + 1) / n), 3),
                "partial_candidates":  [asdict(c) for c in candidates],
            })

    # ── Step 6: False-positive filter + rank ──────────────────────────────────
    candidates = _filter_fp(candidates)
    candidates.sort(key=lambda c: c.score, reverse=True)

    await prog({
        "phase":               "refine_complete",
        "message_ar":          f"اكتمل تحليل S13.3 — {len(candidates)} منطقة مرشّحة",
        "candidate_count":     len(candidates),
        "current_patch":       n,
        "total_patches":       n,
        "current_epoch":       total_epochs,
        "total_epochs":        total_epochs,
        "current_stage_label": "مكتمل",
        "progress_ratio":      0.95,
        "partial_candidates":  [asdict(c) for c in candidates],
    })

    return candidates


# ─────────────────────────────────────────────────────────────────────────────
# Patch window generation
# ─────────────────────────────────────────────────────────────────────────────

def _haversine_m(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    R = 6371000.0
    φ1, φ2 = math.radians(lat1), math.radians(lat2)
    Δφ     = math.radians(lat2 - lat1)
    Δλ     = math.radians(lon2 - lon1)
    a      = (math.sin(Δφ / 2) ** 2
               + math.cos(φ1) * math.cos(φ2) * math.sin(Δλ / 2) ** 2)
    return 2 * R * math.asin(math.sqrt(max(0.0, min(1.0, a))))


def _corridor_total_length_m(coords: List[Tuple[float, float]]) -> float:
    total = 0.0
    for i in range(1, len(coords)):
        total += _haversine_m(
            coords[i-1][0], coords[i-1][1],
            coords[i][0],   coords[i][1],
        )
    return max(total, 1.0)


def _corridor_bearing_deg(coords: List[Tuple[float, float]]) -> float:
    """
    Compute the overall bearing (degrees clockwise from North) of the corridor.
    Uses the start-to-end vector for a good approximation of the axis orientation.
    Returns 0.0 for degenerate (single-point) corridors.
    """
    if len(coords) < 2:
        return 0.0
    lon1, lat1 = coords[0]
    lon2, lat2 = coords[-1]
    dlon = math.radians(lon2 - lon1)
    lat1r, lat2r = math.radians(lat1), math.radians(lat2)
    x = math.sin(dlon) * math.cos(lat2r)
    y = math.cos(lat1r) * math.sin(lat2r) - math.sin(lat1r) * math.cos(lat2r) * math.cos(dlon)
    bearing = math.degrees(math.atan2(x, y)) % 360
    return round(bearing, 1)


def _fractional_point(
    coords: List[Tuple[float, float]], frac: float
) -> Tuple[float, float]:
    if not coords:
        return (0.0, 0.0)
    if frac <= 0.0:
        return coords[0]
    if frac >= 1.0:
        return coords[-1]
    total  = _corridor_total_length_m(coords)
    target = frac * total
    acc    = 0.0
    for i in range(1, len(coords)):
        seg = _haversine_m(
            coords[i-1][0], coords[i-1][1],
            coords[i][0],   coords[i][1],
        )
        if acc + seg >= target:
            t   = (target - acc) / max(seg, 1e-9)
            lon = coords[i-1][0] + t * (coords[i][0] - coords[i-1][0])
            lat = coords[i-1][1] + t * (coords[i][1] - coords[i-1][1])
            return (lon, lat)
        acc += seg
    return coords[-1]


def _meters_per_degree_lon(lat: float) -> float:
    return max(1.0, 111320.0 * math.cos(math.radians(lat)))


def _generate_patches(
    coords:   List[Tuple[float, float]],
    buffer_m: float,
) -> List[PatchWindow]:
    """Divide corridor into N evenly-spaced PatchWindows."""
    if len(coords) < 2:
        c   = coords[0] if coords else (0.0, 0.0)
        deg = buffer_m / 111000.0
        return [PatchWindow(
            patch_id=1, frac=0.5, width_m=buffer_m * 2, length_m=buffer_m * 2,
            center_lon=round(c[0], 7), center_lat=round(c[1], 7),
            bbox=(round(c[0]-deg, 7), round(c[1]-deg, 7),
                  round(c[0]+deg, 7), round(c[1]+deg, 7)),
        )]

    total_m = _corridor_total_length_m(coords)
    n       = max(MIN_PATCHES, min(MAX_PATCHES, int(math.ceil(total_m / PATCH_LENGTH_M))))
    patches: List[PatchWindow] = []

    for i in range(n):
        frac_s   = i / n
        frac_mid = (i + 0.5) / n
        frac_e   = (i + 1.0) / n

        lon_s, lat_s = _fractional_point(coords, frac_s)
        lon_m, lat_m = _fractional_point(coords, frac_mid)
        lon_e, lat_e = _fractional_point(coords, frac_e)

        avg_lat     = (lat_s + lat_m + lat_e) / 3.0
        buf_deg_lat = buffer_m / 111000.0
        buf_deg_lon = buffer_m / _meters_per_degree_lon(avg_lat)

        all_lons = [lon_s, lon_m, lon_e]
        all_lats = [lat_s, lat_m, lat_e]

        bbox = (
            round(min(all_lons) - buf_deg_lon, 7),
            round(min(all_lats) - buf_deg_lat, 7),
            round(max(all_lons) + buf_deg_lon, 7),
            round(max(all_lats) + buf_deg_lat, 7),
        )
        patches.append(PatchWindow(
            patch_id   = i + 1,
            bbox       = bbox,
            center_lon = round(lon_m, 7),
            center_lat = round(lat_m, 7),
            frac       = round(frac_mid, 4),
            width_m    = buffer_m * 2,
            length_m   = round(total_m / n, 1),
        ))

    return patches


# ─────────────────────────────────────────────────────────────────────────────
# Layer 3 — Historical Traceback: temporal trend classifier
# ─────────────────────────────────────────────────────────────────────────────

def _classify_temporal_trend(epochs: List[PatchEpoch]) -> str:
    """
    Classify the temporal behaviour of a patch's anomaly signal.

    Logic
    -----
    "new"       — anomaly only emerged in the most recent 1–2 years; absent before
    "expanding" — anomaly magnitude (water_pct) monotonically increases over time
    "stable"    — anomaly present in most years since first detection
    "seasonal"  — anomaly alternates present/absent (wet/dry season pattern)
    "unknown"   — fewer than 2 valid epochs

    Returns one of: "new" | "expanding" | "stable" | "seasonal" | "unknown"
    """
    valid = sorted([e for e in epochs if e.is_valid], key=lambda e: e.year)
    if len(valid) < 2:
        return "unknown"

    # Flag each valid epoch as anomalous
    anom_flags = [
        (e.year, (e.water_pct >= WATER_BASELINE or e.veg_pct >= VEG_BLOOM_THR))
        for e in valid
    ]
    n_total    = len(anom_flags)
    n_anom     = sum(1 for _, flag in anom_flags if flag)
    anom_years = [yr for yr, flag in anom_flags if flag]

    if n_anom == 0:
        return "unknown"

    # "new" — anomaly only in last 2 years, absent for ≥ 2 years before
    if anom_years:
        last_year = anom_flags[-1][0]
        recent_threshold = last_year - 1      # covers last 2 years
        early_years = [yr for yr, flag in anom_flags if yr < recent_threshold and not flag]
        recent_anom = [yr for yr in anom_years if yr >= recent_threshold]
        early_anom  = [yr for yr in anom_years if yr < recent_threshold]
        if recent_anom and not early_anom and len(early_years) >= 2:
            return "new"

    # "expanding" — water_pct shows monotonically increasing trend across anom epochs
    anom_epochs = [e for e in valid if e.water_pct >= WATER_BASELINE]
    if len(anom_epochs) >= 2:
        water_series = [e.water_pct for e in sorted(anom_epochs, key=lambda e: e.year)]
        if all(water_series[i] <= water_series[i + 1] for i in range(len(water_series) - 1)):
            return "expanding"

    # "seasonal" — anomaly alternates present/absent in consecutive years
    transitions = sum(
        1 for i in range(1, len(anom_flags))
        if anom_flags[i][1] != anom_flags[i - 1][1]
    )
    if transitions >= max(2, n_total // 2):
        return "seasonal"

    # "stable" — anomaly in majority of valid epochs
    if n_anom >= max(MIN_PERSISTENCE, int(0.6 * n_total)):
        return "stable"

    return "unknown"


# ─────────────────────────────────────────────────────────────────────────────
# Candidate scoring (11 evidence factors, MNT-S13.5)
# ─────────────────────────────────────────────────────────────────────────────

def _score_patch(
    patch:          PatchWindow,
    epochs:         List[PatchEpoch],
    coords:         List[Tuple[float, float]],
    buffer_m:       float,
    sar_moisture:   bool,
    vv_db:          float,
    ndvi,
    src_stack:      List[str],
    anoms:          List[Dict],
    corridor_id:    str,
    year_from:      int,
    year_to:        int,
    temporal_trend: str = "unknown",
    optical_summary=None,   # Optional[PatchOpticalSummary] — MNT-S13.6
    topo_result=None,       # Optional[TopoHydroResult]    — MNT-S13.7
    cie_result=None,        # Optional[CorridorIntelligenceResult] — MNT-S13.8
) -> Optional[LeakCandidate]:
    """Score one patch with 14-factor evidence model. Returns None if below thresholds."""
    valid = [e for e in epochs if e.is_valid]
    if not valid:
        return None

    evidence: List[Dict] = []
    score = 0.0

    # ── Factor 1: Corridor proximity (always present) ─────────────────────────
    evidence.append({
        "type":           "corridor_proximity",
        "description_ar": "النافذة داخل نطاق الممر المحمي",
        "value":          1.0,
        "weight":         0.5,
    })
    score += 0.5

    # ── Factor 2: Moisture signal (water% above baseline) ─────────────────────
    water_vals        = [e.water_pct for e in valid]
    max_water         = max(water_vals, default=0.0)
    water_anom_years  = [e.year for e in valid if e.water_pct >= WATER_BASELINE]

    if max_water >= WATER_BASELINE:
        ms = min(3.0, max_water / WATER_BASELINE)
        evidence.append({
            "type":           "moisture_signal",
            "description_ar": (
                f"رطوبة أرضية {max_water:.1f}% "
                f"(خط أساس الجفاف {WATER_BASELINE}%) "
                f"رُصدت في {len(water_anom_years)} من الحقب"
            ),
            "value":          round(max_water, 2),
            "years":          water_anom_years,
            "weight":         2.0,
        })
        score += ms * 2.0

    # ── Factor 3: Vegetation bloom in arid zone ───────────────────────────────
    veg_vals       = [e.veg_pct for e in valid]
    max_veg        = max(veg_vals, default=0.0)
    veg_bloom_yrs  = [e.year for e in valid if e.veg_pct >= VEG_BLOOM_THR]

    if max_veg >= VEG_BLOOM_THR:
        vs = min(2.0, max_veg / VEG_BLOOM_THR)
        evidence.append({
            "type":           "vegetation_bloom",
            "description_ar": (
                f"نمو نباتي شاذ في منطقة جافة: {max_veg:.1f}% "
                f"— يدل على رطوبة ليست طبيعية المصدر"
            ),
            "value":          round(max_veg, 2),
            "years":          veg_bloom_yrs,
            "weight":         1.5,
        })
        score += vs * 1.5

    # ── Factor 4: Temporal persistence ────────────────────────────────────────
    anom_epochs = [e for e in valid
                   if e.change_type in ("water_increase", "vegetation_bloom")]
    persistence = len(anom_epochs)

    if persistence >= MIN_PERSISTENCE:
        ps = min(2.0, persistence / MIN_PERSISTENCE)
        evidence.append({
            "type":           "temporal_persistence",
            "description_ar": (
                f"الشذوذ مستمر عبر {persistence} حقبة "
                f"— يستبعد أن يكون حادثة عرضية"
            ),
            "value":          persistence,
            "years":          [e.year for e in anom_epochs],
            "weight":         2.5,
        })
        score += ps * 2.5

    # ── Factor 5: Change magnitude ────────────────────────────────────────────
    magnitudes = [e.magnitude for e in valid if e.magnitude > 0]
    if magnitudes:
        max_mag = max(magnitudes)
        evidence.append({
            "type":           "change_magnitude",
            "description_ar": f"ذروة التغيير: {max_mag:.1f} نقطة مئوية",
            "value":          round(max_mag, 2),
            "weight":         1.0,
        })
        score += min(1.5, max_mag / 10.0) * 1.0

    # ── Factor 6: SAR support (corridor-level from ms_full broker) ────────────
    if sar_moisture and vv_db > 3.0:
        sar_s = min(2.0, vv_db / 5.0)
        evidence.append({
            "type":           "sar_support",
            "description_ar": (
                f"Sentinel-1 SAR يعزّز إشارة الرطوبة "
                f"(VV = {vv_db:.1f} dB)"
            ),
            "value":          round(vv_db, 2),
            "note":           "إشارة SAR على مستوى الممر — لا إحداثيات دقيقة",
            "weight":         2.0,
        })
        score += sar_s * 2.0

    # ── Factor 7: NDVI proxy (multi-source optical) ───────────────────────────
    if ndvi is not None and 0.0 <= float(ndvi) < 0.15:
        ndvi_f = float(ndvi)
        n_s    = min(1.0, (0.15 - ndvi_f) / 0.15)
        evidence.append({
            "type":           "ndvi_proxy",
            "description_ar": (
                f"NDVI منخفض ({ndvi_f:.3f}) — "
                f"ضعف الغطاء النباتي قد يشير إلى تدهور بيئي"
            ),
            "value":          round(ndvi_f, 4),
            "weight":         0.8,
        })
        score += n_s * 0.8

    # ── Factor 8: Fused MS anomaly bridge ─────────────────────────────────────
    for anom in anoms:
        if anom.get("type") in ("moisture_anomaly", "vegetation_loss"):
            evidence.append({
                "type":           "ms_anomaly",
                "description_ar": anom.get("ar", anom.get("en", "شذوذ من الدمج متعدد المصادر")),
                "value":          anom.get("value"),
                "signal":         anom.get("signal"),
                "weight":         1.0,
            })
            score += 1.0

    # ── Factor 9 (MNT-S13.5): Dark-patch persistence ─────────────────────────
    # Optically dark pixels (shadow/dark class in SCL) are a wet-surface optical proxy.
    # If dark_pct is elevated AND sustained across multiple epochs it supports a wet anomaly.
    dark_vals   = [e.dark_pct for e in valid if e.dark_pct > 0]
    max_dark    = max(dark_vals, default=0.0)
    dark_count  = sum(1 for e in valid if e.dark_pct >= DARK_BASELINE)

    if max_dark >= DARK_BASELINE and dark_count >= 1:
        dp_s = min(1.5, (dark_count / max(len(valid), 1)) * (max_dark / DARK_BASELINE))
        evidence.append({
            "type":           "dark_patch_persistence",
            "description_ar": (
                f"بقعة مظلمة بصرية: {max_dark:.1f}% "
                f"عبر {dark_count} حقبة — دليل بصري على الرطوبة السطحية"
            ),
            "value":          round(max_dark, 2),
            "epoch_count":    dark_count,
            "weight":         1.5,
        })
        score += dp_s * 1.5

    # ── Factor 10 (MNT-S13.5): Optical wetness signal (NDWI-proxy trend) ─────
    # NDWI-proxy = (water_pct - bare_soil_pct)/(water_pct + bare_soil_pct + 1)
    # Positive and rising across years supports persistent surface wetness.
    ndwi_vals  = [e.ndwi_proxy for e in valid if e.ndwi_proxy > 0]
    max_ndwi   = max(ndwi_vals, default=0.0)
    ndwi_above = [e for e in valid if e.ndwi_proxy >= NDWI_BASELINE]

    if max_ndwi >= NDWI_BASELINE and len(ndwi_above) >= 1:
        ow_s = min(2.0, max_ndwi / NDWI_BASELINE)
        evidence.append({
            "type":           "optical_wetness_signal",
            "description_ar": (
                f"إشارة رطوبة بصرية (NDWI-proxy): {max_ndwi:.3f} "
                f"عبر {len(ndwi_above)} حقبة — تدعم فرضية التسرب"
            ),
            "value":          round(max_ndwi, 4),
            "epoch_count":    len(ndwi_above),
            "weight":         2.0,
        })
        score += ow_s * 2.0

    # ── Factor 11 (MNT-S13.5): Stable-feature penalty (false-positive guard) ─
    # If anomaly is present in EVERY valid epoch since the start, it's likely a
    # natural feature (permanent pond, wadi). Penalise to avoid false positives.
    # Only apply when we have ≥ 3 valid epochs for statistical confidence.
    natural_feature_penalty = 0.0
    if len(valid) >= 3:
        all_anom = all(
            e.water_pct >= WATER_BASELINE or e.veg_pct >= VEG_BLOOM_THR
            for e in valid
        )
        if all_anom and temporal_trend != "expanding":
            # Consistent presence from the first epoch — likely a natural body of water
            natural_feature_penalty = 1.5
            evidence.append({
                "type":           "stable_feature_note",
                "description_ar": (
                    "الشذوذ موجود في كل الحقب منذ البداية — قد يكون معلماً طبيعياً. "
                    "تم تخفيض الدرجة لتجنّب الإيجابية الكاذبة."
                ),
                "value":          -natural_feature_penalty,
                "weight":         -1.5,
            })
            score -= natural_feature_penalty

    # ── Apply temporal trend modifier (MNT-S13.5) ────────────────────────────
    trend_multiplier = TREND_BOOST.get(temporal_trend, 1.0)

    # ── Factor 12 (MNT-S13.6): Optical Segmentation Evidence ─────────────────
    # Real pixel-level MNDWI signal from Sentinel-2 COG bands.
    # This is the strongest individual evidence when optical signal is available:
    # it means actual surface wetness was measured at sub-patch resolution.
    optical_polygon: List[List[float]] = []   # overrides bbox if available
    optical_wet_years: List[int] = []
    optical_trend = temporal_trend  # use stat trend as fallback

    if optical_summary is not None and optical_summary.wet_years:
        opt = optical_summary

        if opt.best_mndwi >= OPT_SEG_MIN_MNDWI:
            # Scale bonus 0→OPT_SEG_MNDWI_BONUS_MAX based on MNDWI value
            opt_scale = min(1.0, (opt.best_mndwi - OPT_SEG_MIN_MNDWI) /
                               (OPT_SEG_HIGH_MNDWI - OPT_SEG_MIN_MNDWI))
            opt_bonus = round(opt_scale * OPT_SEG_MNDWI_BONUS_MAX, 3)

            # Optical years enrich historical_years
            optical_wet_years = opt.wet_years
            # Override trend if optical has more data points
            if opt.trend != "unknown":
                optical_trend = opt.trend

            confidence_label = {
                "optical-high":   "عالية (COG رطوبة مؤكدة)",
                "optical-medium": "متوسطة (COG رطوبة ملحوظة)",
                "optical-low":    "منخفضة (COG إشارة ضعيفة)",
            }.get(
                (opt.segments and max(opt.segments, key=lambda s: s.mndwi_mean).confidence) or "",
                "COG رطوبة مرصودة",
            )

            evidence.append({
                "type":             "optical_segmentation",
                "description_ar":   (
                    f"تقطيع بصري MNDWI: {opt.best_mndwi:.3f} "
                    f"— رطوبة سطحية مرئية في {len(opt.wet_years)} حقبة "
                    f"({opt.first_wet_year}→{opt.last_wet_year}) "
                    f"— {confidence_label}"
                ),
                "value":            round(opt.best_mndwi, 4),
                "wet_years":        opt.wet_years,
                "optical_trend":    opt.trend,
                "bonus":            opt_bonus,
                "weight":           4.0,
            })
            score += opt_bonus

            # Use the optical trend's multiplier if more specific than stat trend
            if opt.trend != "unknown":
                trend_multiplier = TREND_BOOST.get(opt.trend, trend_multiplier)

            # Best optical polygon overrides the SCL bbox polygon
            if opt.best_polygon:
                optical_polygon = opt.best_polygon

    score = round(score * trend_multiplier, 3)

    # ── Factor 13 (MNT-S13.7): Topographic-Hydraulic Validation ──────────────
    # Compare observed MNDWI against what the terrain naturally predicts.
    # A pressurized pipe leak on a slope is the strongest possible signal.
    # A natural accumulation zone is a false-positive suppressor.
    topo_bonus = 0.0
    if topo_result is not None and topo_result.leak_type not in ("unknown", "no_moisture_observed"):
        topo = topo_result
        topo_key = f"{topo.leak_type}_{topo.topo_risk}"
        topo_bonus = TOPO_BONUS.get(topo_key, 0.0)

        topo_risk_ar = {
            "critical": "حرج",
            "high":     "عالٍ",
            "medium":   "متوسط",
            "low":      "منخفض",
        }.get(topo.topo_risk, topo.topo_risk)

        evidence.append({
            "type":             "topographic_hydraulic",
            "description_ar": (
                f"تحقق طبوغرافي: انحدار {topo.slope_deg:.1f}° "
                f"({topo.slope_pct:.1f}%) — TWI={topo.twi:.2f} — "
                f"التصنيف: {topo.leak_type.replace('_', ' ')} — "
                f"خطر {topo_risk_ar}"
            ),
            "slope_deg":        topo.slope_deg,
            "slope_pct":        topo.slope_pct,
            "twi":              topo.twi,
            "flow_direction":   topo.flow_direction,
            "flow_direction_ar": topo.flow_direction_ar,
            "leak_type":        topo.leak_type,
            "topo_risk":        topo.topo_risk,
            "bonus":            topo_bonus,
            "weight":           3.5,
        })
        score = round(score + topo_bonus, 3)

    # ── Factor 14 (MNT-S13.8): Corridor Intelligence ─────────────────────────
    # Desert background subtraction residual, longitudinal pattern alignment,
    # spectral unmixing sub-pixel water abundance, and valve proximity.
    cie_bonus = 0.0
    if cie_result is not None and cie_result.desert_anomaly_score > 0.05:
        cie = cie_result
        hm  = cie.heatmap

        if hm is not None:
            pattern = hm.pattern
            if pattern == "longitudinal" and cie.longitudinal_score >= 0.4:
                cie_bonus = 2.5     # strongest signal: wet area tracks corridor axis
            elif pattern == "point_source" and cie.desert_anomaly_score >= 0.5:
                cie_bonus = 2.0     # focused high-anomaly source point
            elif pattern == "multi_source":
                cie_bonus = 1.5     # multiple emission points — likely infrastructure
            elif pattern in ("diffuse", "unknown") and cie.desert_anomaly_score >= 0.3:
                cie_bonus = 1.0
            else:
                cie_bonus = 0.5

        if cie.leak_subtype == "valve_chamber_leak":
            cie_bonus += 1.0       # valve proximity confirmation

        if hm is not None and hm.unmixed_water_frac_max >= 0.30:
            cie_bonus += 0.5       # sub-pixel water confirmed via spectral unmixing

        cie_bonus = round(cie_bonus, 3)

        pattern_ar = {
            "longitudinal":  "طولي (يتبع محور الممر)",
            "point_source":  "مصدر نقطي",
            "diffuse":       "منتشر",
            "multi_source":  "متعدد المصادر",
            "unknown":       "غير محدد",
        }.get(hm.pattern if hm else "unknown", "غير محدد")

        evidence.append({
            "type":               "corridor_intelligence",
            "description_ar":     (
                f"ذكاء الممر (MNT-S13.8): شذوذ صحراوي {cie.desert_anomaly_score * 100:.0f}% "
                f"— نمط {pattern_ar} "
                f"— توافق محوري {cie.longitudinal_score * 100:.0f}%"
                + (f" — {hm.peak_count} بؤرة تسرب" if hm and hm.peak_count else "")
                + (f" — نوع: {cie.leak_subtype.replace('_', ' ')}" if cie.leak_subtype != "unknown" else "")
            ),
            "desert_anomaly":     cie.desert_anomaly_score,
            "longitudinal_score": cie.longitudinal_score,
            "pattern":            hm.pattern if hm else "unknown",
            "peak_count":         hm.peak_count if hm else 0,
            "unmixed_water_max":  hm.unmixed_water_frac_max if hm else 0.0,
            "leak_subtype":       cie.leak_subtype,
            "bonus":              cie_bonus,
            "weight":             3.0,
        })
        score = round(score + cie_bonus, 3)

    # ── Reject below thresholds ────────────────────────────────────────────────
    if score < MIN_SCORE or len(evidence) < MIN_EVIDENCE_CH:
        return None

    # ── Collect historical years across all anomaly signals ───────────────────
    all_anom_years = sorted(set(
        [e.year for e in valid if e.water_pct >= WATER_BASELINE]
        + [e.year for e in valid if e.veg_pct >= VEG_BLOOM_THR]
        + [e.year for e in anom_epochs]
        + optical_wet_years   # MNT-S13.6: merge optical evidence years
    ))
    persistence_years = len(all_anom_years)

    # ── Confidence tier (with trend modifier awareness) ────────────────────────
    has_optical  = bool(optical_polygon)  # MNT-S13.6: optical polygon = real pixel evidence
    has_topo_crit = (
        topo_result is not None
        and topo_result.topo_risk in ("critical", "high")
        and topo_result.leak_type in ("pressurized_leak", "high_confidence_infrastructure_leak")
    )
    has_cie_strong = (    # MNT-S13.8: high-anomaly corridor intelligence
        cie_result is not None
        and cie_result.desert_anomaly_score >= 0.4
    )
    if score >= 7.0 and persistence_years >= 3:
        confidence = "high"
    elif score >= 7.0 and optical_trend in ("new", "expanding"):
        confidence = "high"
    elif score >= 7.0 and has_optical:
        confidence = "high"
    elif score >= 7.0 and has_topo_crit:             # MNT-S13.7: topo validates → high
        confidence = "high"
    elif score >= 7.0 and has_cie_strong:            # MNT-S13.8: desert anomaly → high
        confidence = "high"
    elif score >= 3.5 and persistence_years >= MIN_PERSISTENCE:
        confidence = "moderate"
    elif score >= 3.5 and optical_trend in ("new", "expanding"):
        confidence = "moderate"
    elif score >= 3.5 and has_optical:
        confidence = "moderate"
    elif score >= 3.5 and has_topo_crit:             # MNT-S13.7: topo validates → moderate
        confidence = "moderate"
    elif score >= 3.5 and has_cie_strong:            # MNT-S13.8: desert anomaly → moderate
        confidence = "moderate"
    else:
        confidence = "weak"

    # ── First / last seen (prefer optical traceback if more complete) ──────────
    anom_years = sorted([e.year for e in anom_epochs])
    if all_anom_years:
        first_seen, last_seen = str(all_anom_years[0]), str(all_anom_years[-1])
    elif anom_years:
        first_seen, last_seen = str(anom_years[0]), str(anom_years[-1])
    elif water_anom_years:
        first_seen, last_seen = str(min(water_anom_years)), str(max(water_anom_years))
    else:
        first_seen, last_seen = str(year_from), str(year_to)

    # MNT-S13.6: use optical traceback first_seen/last_seen if richer
    if optical_summary is not None and optical_summary.first_wet_year is not None:
        opt_first = str(optical_summary.first_wet_year)
        opt_last  = str(optical_summary.last_wet_year)
        # Extend range if optical evidence reaches further back or forward
        if opt_first < first_seen:
            first_seen = opt_first
        if opt_last > last_seen:
            last_seen = opt_last

    # ── Dominant anomaly type ──────────────────────────────────────────────────
    if max_water >= WATER_BASELINE:
        anomaly_type = "moisture"
    elif max_veg >= VEG_BLOOM_THR:
        anomaly_type = "vegetation_bloom"
    elif sar_moisture:
        anomaly_type = "sar_moisture"
    else:
        anomaly_type = "multi_source"

    # ── Precision level ───────────────────────────────────────────────────────
    # MNT-S13.6: optical segmentation counts as sub-patch precision if available
    if optical_polygon:
        precision_level = "sub-patch-optical"   # real pixel segmentation
    elif len(valid) >= 3 and persistence_years >= MIN_PERSISTENCE:
        precision_level = "patch-level"
    elif len(valid) >= 1:
        precision_level = "sector-level"
    else:
        precision_level = "corridor-level"

    # ── Zone polygon ──────────────────────────────────────────────────────────
    # MNT-S13.6: prefer optical segmented polygon; fall back to SCL bbox polygon
    if optical_polygon:
        polygon = optical_polygon
    else:
        mn_lon, mn_lat, mx_lon, mx_lat = patch.bbox
        polygon = [
            [mn_lon, mn_lat], [mx_lon, mn_lat],
            [mx_lon, mx_lat], [mn_lon, mx_lat],
            [mn_lon, mn_lat],   # closed
        ]

    # ── Labels & actions ───────────────────────────────────────────────────────
    _TYPE_LABELS: Dict[str, str] = {
        "moisture":         "منطقة رطوبة مرشّحة — مراقبة تسرب",
        "vegetation_bloom": "نمو نباتي شاذ في منطقة جافة — مرشّح تسرب",
        "sar_moisture":     "رطوبة SAR مرشّحة — فحص ميداني",
        "multi_source":     "شذوذ بيئي مدمج — منطقة مرشّحة",
    }
    label_ar = _TYPE_LABELS.get(anomaly_type, "منطقة مرشّحة للفحص")

    # MNT-S13.5: Trend-aware label suffix
    _TREND_SUFFIX: Dict[str, str] = {
        "new":       " (ظهور حديث)",
        "expanding": " (توسّع ملحوظ)",
        "stable":    " (ثابت)",
        "seasonal":  " (موسمي/طبيعي محتمل)",
        "unknown":   "",
    }
    label_ar += _TREND_SUFFIX.get(temporal_trend, "")

    if confidence == "high":
        recommended_action = f"فحص ميداني عاجل (خلال 48 ساعة) — دقة: {precision_level}"
    elif confidence == "moderate":
        recommended_action = f"زيارة ميدانية مجدولة (خلال أسبوعين) — دقة: {precision_level}"
    else:
        recommended_action = f"رصد فضائي مكثف وإعادة التقييم — دقة: {precision_level}"

    # MNT-S13.5: Honest note includes temporal trend context
    _TREND_NOTE: Dict[str, str] = {
        "new":       "الشذوذ ظهر حديثاً — يستدعي اهتماماً عاجلاً. ",
        "expanding": "الشذوذ في توسّع مستمر — خطر متصاعد. ",
        "stable":    "الشذوذ ثابت عبر السنوات. ",
        "seasonal":  "النمط موسمي — احتمال أن يكون طبيعياً المصدر. ",
        "unknown":   "",
    }
    honest_note = (
        f"هذه منطقة مرشّحة مشتبه بها (suspected candidate zone) — "
        f"لا يُعدّ هذا تأكيداً للتسرب. "
        f"{_TREND_NOTE.get(optical_trend, '')}"
        f"الدقة المكانية: {precision_level}. "
        + (
            "مصدر الهندسة: تقطيع بصري MNDWI من Sentinel-2 COG (10–20م) — أعلى دقة مكانية متاحة. "
            if optical_polygon else
            "البيانات مشتقة من إحصاءات SCL / Sentinel-2 على مستوى المشهد الفضائي. "
        )
        + (
            f"تحقق طبوغرافي (MNT-S13.7): انحدار {topo_result.slope_deg:.1f}° — "
            f"تصنيف {topo_result.leak_type.replace('_', ' ')}. "
            if topo_result is not None and topo_result.leak_type not in ("unknown", "no_moisture_observed") else ""
        )
        + (
            f"ذكاء الممر (MNT-S13.8): شذوذ صحراوي {cie_result.desert_anomaly_score * 100:.0f}% — "
            f"نمط {cie_result.heatmap.pattern if cie_result and cie_result.heatmap else 'غير محدد'}. "
            if cie_result is not None and cie_result.desert_anomaly_score > 0.05 else ""
        )
        + "يتطلب التحقق الميداني قبل اتخاذ أي إجراء تشغيلي."
    )

    # ── Source stack from ms_full + sentinel-2 always present ────────────────
    active_sources: List[str] = list(src_stack) if src_stack else []
    if "sentinel-2" not in active_sources:
        active_sources.insert(0, "sentinel-2")

    return LeakCandidate(
        candidate_id           = f"cand-p{patch.patch_id}-{uuid.uuid4().hex[:6]}",
        geometry_polygon       = polygon,
        center_lat             = patch.center_lat,
        center_lon             = patch.center_lon,
        distance_to_corridor_m = 0.0,
        first_seen             = first_seen,
        last_seen              = last_seen,
        confidence             = confidence,
        precision_level        = precision_level,
        evidence               = evidence,
        score                  = round(score, 3),
        recommended_action     = recommended_action,
        label_ar               = label_ar,
        honest_note            = honest_note,
        anomaly_type           = anomaly_type,
        patch_id               = patch.patch_id,
        frac_along_corridor    = patch.frac,
        # MNT-S13.5 new fields
        temporal_trend         = optical_trend,   # prefer optical-derived trend
        persistence_years      = persistence_years,
        source_stack           = active_sources,
        historical_years       = all_anom_years,
        # MNT-S13.7 new fields
        topo_risk              = topo_result.topo_risk if topo_result else "unknown",
        slope_deg              = topo_result.slope_deg if topo_result else 0.0,
        slope_pct              = topo_result.slope_pct if topo_result else 0.0,
        aspect_deg             = topo_result.aspect_deg if topo_result else 0.0,
        twi_value              = topo_result.twi if topo_result else 0.0,
        flow_direction_ar      = topo_result.flow_direction_ar if topo_result else "",
        leak_type_topo         = topo_result.leak_type if topo_result else "unknown",
        topo_report_ar         = topo_result.topo_report_ar if topo_result else "",
        downstream_path        = topo_result.downstream_path if topo_result else [],
        downstream_distance_m  = topo_result.downstream_distance_m if topo_result else 0.0,
        # MNT-S13.8 new fields
        desert_anomaly_score   = cie_result.desert_anomaly_score if cie_result else 0.0,
        longitudinal_score     = cie_result.longitudinal_score if cie_result else 0.0,
        heatmap_peak_count     = (cie_result.heatmap.peak_count if cie_result and cie_result.heatmap else 0),
        heatmap_pattern        = (cie_result.heatmap.pattern if cie_result and cie_result.heatmap else "unknown"),
        leak_subtype           = cie_result.leak_subtype if cie_result else "unknown",
        valve_proximity_m      = cie_result.valve_proximity_m if cie_result else -1.0,
        nearest_valve_id       = cie_result.nearest_valve_id if cie_result else "",
        emission_points        = [
            {
                "point_id":           ep.point_id,
                "lon":                ep.lon,
                "lat":                ep.lat,
                "mndwi_peak":         ep.mndwi_peak,
                "anomaly_score":      ep.anomaly_score,
                "unmixed_water_frac": ep.unmixed_water_frac,
                "color_code":         ep.color_code,
                "is_longitudinal":    ep.is_longitudinal,
                "description_ar":     ep.description_ar,
            }
            for ep in (cie_result.heatmap.emission_points if cie_result and cie_result.heatmap else [])
        ],
        intelligence_report_ar = cie_result.intelligence_report_ar if cie_result else "",
        # MNT-S13.9: per-year MNDWI growth chart
        mndwi_growth_chart     = (optical_summary.mndwi_mean_by_year
                                   if optical_summary is not None
                                   and hasattr(optical_summary, 'mndwi_mean_by_year')
                                   else {}),
    )


# ─────────────────────────────────────────────────────────────────────────────
# False-positive filter
# ─────────────────────────────────────────────────────────────────────────────

def _filter_fp(candidates: List[LeakCandidate]) -> List[LeakCandidate]:
    """
    Suppress candidates below MIN_SCORE / MIN_EVIDENCE_CH.
    All passing candidates are kept regardless of confidence level —
    no artificial cap on the number of detections.
    """
    out    = [c for c in candidates
              if c.score >= MIN_SCORE and len(c.evidence) >= MIN_EVIDENCE_CH]
    # Sort by score descending so highest-confidence detections appear first
    return sorted(out, key=lambda x: x.score, reverse=True)
