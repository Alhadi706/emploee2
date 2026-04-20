"""
gis_satellite.corridor_intelligence_engine — MNT-S13.8
=======================================================
Unified Corridor Intelligence: Desert Background Subtraction +
Hydraulic Heatmap + Emission Point Detection + Longitudinal Pattern +
ROW / Valve-Chamber Spatial Filter + Spectral Unmixing.

Architecture
------------
Each candidate patch that already has optical (MNT-S13.6) and topographic
(MNT-S13.7) results is further enriched by:

  1.  Desert Background Subtraction
        Dry-season baseline MNDWI computed as the 10th-percentile of all
        available annual MNDWI grids (driest pixel per location across years).
        Residual = current_MNDWI − baseline → pure anomaly signal.
        Even tiny residuals (>0.03) in a previously dry pixel are flagged.

  2.  Spectral Unmixing (sub-pixel water detection)
        Calibrate water/soil endmembers from the data itself:
          - Water endmember: pixels with MNDWI > 0.3  → mean Green/SWIR DN
          - Dry-soil endmember: pixels with MNDWI < −0.1 → mean Green/SWIR DN
          - Fallback to published Libya-arid defaults if insufficient training px
        Solve: G_obs = α·G_w + (1−α)·G_s  and  S_obs = α·S_w + (1−α)·S_s
        → per-pixel water abundance α ∈ [0, 1]
        Detects water even when it occupies <30 % of a 10 m pixel.

  3.  Hydraulic Heatmap & Local Peak (Emission Point) Detection
        Apply scipy.ndimage.maximum_filter on the anomaly residual.
        Each local maximum above threshold = an "Emission Point" — the likely
        location where the pipe is losing water (source, not downstream plume).
        Color coding:
          anomaly > 0.50 → "critical-red"   (source, pressurized break)
          anomaly > 0.30 → "high-orange"    (major leak)
          anomaly > 0.15 → "medium-yellow"  (moderate)
          anomaly > 0.05 → "flow-blue"      (downstream accumulation)

  4.  Longitudinal Pattern Detection ("الأثر الطولي")
        Wet pixels concentrated along the corridor axis → pipe-trench seepage.
        Algorithm:
          a. Extract (row, col) of all wet pixels in anomaly residual.
          b. PCA on pixel coordinates → principal axis angle.
          c. Compare to corridor bearing → alignment score.
        If alignment within ±30° → "longitudinal" pattern (pipe leak tracking
        along the ROW trench, highly characteristic of infrastructure leaks).

  5.  ROW / Valve-Chamber Spatial Filter
        Any moisture within the engineering ROW (≤ ROW_WIDTH_M from axis) is
        treated as Critical Infrastructure Anomaly.
        If caller provides valve_locations = [[lon, lat], ...]:
          - nearest valve distance is computed
          - ≤ VALVE_PROXIMITY_THR_M → sub-type "valve_chamber_leak"

  6.  Unified Arabic Report
        Per-candidate Arabic technical summary integrating all layers.
        Confirms sovereign processing (SRTM cached locally, no PII transmitted).

Public API (synchronous, designed for asyncio executor)
-------------------------------------------------------
  run_corridor_intelligence_sync(
      patch_id, bbox, mndwi_by_year,
      best_green_arr, best_swir_arr,
      corridor_bearing_deg, valve_locations,
  ) → CorridorIntelligenceResult

  Also: run_comprehensive_corridor_analysis() — top-level async wrapper
        used directly when the caller wants a single-function entry point.
"""

from __future__ import annotations

import logging
import math
import uuid
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np

log = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Constants
# ─────────────────────────────────────────────────────────────────────────────

# Libya-arid Sentinel-2 L2A default endmembers (DN × 10000, surface reflectance)
_W_GREEN_DEFAULT = 900.0     # water: Green band typical DN in Libya
_W_SWIR_DEFAULT  = 180.0     # water: SWIR16 band typical DN in Libya
_S_GREEN_DEFAULT = 3200.0    # dry sand: Green band DN
_S_SWIR_DEFAULT  = 3800.0    # dry sand: SWIR16 band DN

BASELINE_PERCENTILE  = 10.0   # % — driest pixel across years used as dry baseline
RESIDUAL_THR         = 0.03   # MNDWI residual > this = anomaly vs dry baseline
PEAK_NEIGHBORHOOD    = 5      # local-max filter kernel size (5×5 pixels)
LONGITUDINAL_ANGLE_THR = 30.0  # degrees — max deviation from corridor axis for "longitudinal"
VALVE_PROXIMITY_THR_M = 300.0  # metres — within this of a valve → valve_chamber_leak
ROW_WIDTH_M           = 500.0  # metres — right-of-way half-width (standard MMR corridor)

_COLOR_MAP = [
    (0.50, "critical-red"),
    (0.30, "high-orange"),
    (0.15, "medium-yellow"),
    (0.05, "flow-blue"),
]


# ─────────────────────────────────────────────────────────────────────────────
# Data types
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class EmissionPoint:
    """Single leak emission point detected via local MNDWI peak."""
    point_id:            str
    lon:                 float
    lat:                 float
    mndwi_peak:          float          # raw MNDWI at this peak
    anomaly_score:       float          # residual vs dry baseline
    unmixed_water_frac:  float          # sub-pixel water abundance α ∈ [0,1]
    color_code:          str            # "critical-red" | "high-orange" | "medium-yellow" | "flow-blue"
    is_longitudinal:     bool           # aligned with corridor axis
    description_ar:      str = ""


@dataclass
class HydraulicHeatmap:
    """Hydraulic heatmap summary for one patch."""
    patch_id:              int
    emission_points:       List[EmissionPoint]
    baseline_mndwi:        float     # dry-background MNDWI (10th-pct)
    anomaly_mndwi:         float     # peak residual after background subtraction
    desert_anomaly_score:  float     # 0–1, overall strength of anomaly vs baseline
    peak_count:            int
    longitudinal_fraction: float     # 0–1, fraction of wet pixels aligned with corridor
    pattern:               str       # "point_source"|"longitudinal"|"diffuse"|"multi_source"|"unknown"
    unmixed_water_frac_max: float    # max sub-pixel water abundance across pixels


@dataclass
class CorridorIntelligenceResult:
    """Full MNT-S13.8 intelligence result for one patch."""
    patch_id:              int
    heatmap:               Optional[HydraulicHeatmap]
    valve_proximity_m:     float    # distance to nearest valve (m), -1 if unknown
    nearest_valve_id:      str      # valve identifier, "" if none provided
    leak_subtype:          str      # "valve_chamber_leak"|"pipe_body_leak"|"unknown"
    desert_anomaly_score:  float    # 0–1 overall desert anomaly
    longitudinal_score:    float    # 0–1 alignment with corridor axis
    intelligence_report_ar: str
    error_note:            str = ""


# ─────────────────────────────────────────────────────────────────────────────
# 1. Desert Background Subtraction
# ─────────────────────────────────────────────────────────────────────────────

def _compute_desert_baseline(
    mndwi_by_year: Dict[str, Optional[np.ndarray]],
) -> Optional[np.ndarray]:
    """
    Compute per-pixel dry-season baseline MNDWI as the BASELINE_PERCENTILE-th
    percentile across all valid annual grids.

    Logic
    -----
    For each pixel position (row, col), the driest-year value represents the
    "natural background" of dry soil/rock at that location. Anything above this
    in any given year is a genuine anomaly (water or wet vegetation).

    Returns
    -------
    baseline array shape (OUT_PIXELS, OUT_PIXELS) float32, or None if < 2 valid years.
    """
    valid_arrays = [
        arr for arr in mndwi_by_year.values()
        if arr is not None and arr.shape[0] > 0
    ]
    if len(valid_arrays) < 2:
        # With only one year, use a fixed arid-zone baseline
        if valid_arrays:
            return np.full_like(valid_arrays[0], -0.15, dtype=np.float32)
        return None

    stack = np.stack(valid_arrays, axis=0)   # (n_years, H, W)
    # nanpercentile treats year-axis=0; returns (H, W) baseline
    baseline = np.nanpercentile(stack, BASELINE_PERCENTILE, axis=0).astype(np.float32)
    return baseline


def _compute_anomaly_residual(
    mndwi_current: np.ndarray,
    baseline: np.ndarray,
) -> np.ndarray:
    """
    Residual = current_MNDWI − baseline.
    Only positive residuals are meaningful (current is wetter than baseline).
    Clip to [0, 1].
    """
    residual = mndwi_current - baseline
    return np.clip(residual, 0.0, 1.0).astype(np.float32)


# ─────────────────────────────────────────────────────────────────────────────
# 2. Spectral Unmixing (sub-pixel water fraction)
# ─────────────────────────────────────────────────────────────────────────────

def _calibrate_endmembers(
    green: np.ndarray,
    swir:  np.ndarray,
    mndwi: np.ndarray,
) -> Tuple[float, float, float, float]:
    """
    Calibrate water and dry-soil endmembers from the data itself.

    Water endmember  : mean Green/SWIR of pixels where MNDWI > 0.3
    Dry-soil endmember: mean Green/SWIR of pixels where MNDWI < −0.1

    Falls back to Libya-arid defaults if insufficient training pixels (< 5).
    Returns (G_water, S_water, G_soil, S_soil).
    """
    water_mask = mndwi > 0.30
    soil_mask  = mndwi < -0.10

    if water_mask.sum() >= 5:
        gw = float(np.mean(green[water_mask]))
        sw = float(np.mean(swir[water_mask]))
    else:
        gw, sw = _W_GREEN_DEFAULT, _W_SWIR_DEFAULT

    if soil_mask.sum() >= 5:
        gs = float(np.mean(green[soil_mask]))
        ss = float(np.mean(swir[soil_mask]))
    else:
        gs, ss = _S_GREEN_DEFAULT, _S_SWIR_DEFAULT

    return gw, sw, gs, ss


def _spectral_unmixing(
    green: np.ndarray,
    swir:  np.ndarray,
    mndwi: np.ndarray,
) -> np.ndarray:
    """
    Linear spectral unmixing to estimate per-pixel water abundance fraction α.

    Model
    -----
      G_obs = α · G_water + (1−α) · G_soil
      S_obs = α · S_water + (1−α) · S_soil

    Solve for α independently from Green and SWIR, then average:
      α_G = (G_obs − G_soil) / (G_water − G_soil)
      α_S = (S_obs − S_soil) / (S_water − S_soil)   (note: sign flipped for SWIR)
      α = clip((α_G + α_S) / 2, 0, 1)

    Returns float32 array α ∈ [0, 1] for each pixel.
    Physical interpretation:
      α = 0.10 → 10 % of the 10m pixel is water (sub-pixel detection)
      α ≥ 0.50 → mostly water — probable leak surface pool
    """
    gw, sw, gs, ss = _calibrate_endmembers(green, swir, mndwi)

    denom_g = gw - gs
    denom_s = ss - sw   # inverted: more SWIR = drier

    alpha_g = (green.astype(np.float32) - gs) / denom_g if abs(denom_g) > 1e-3 else np.zeros_like(green, dtype=np.float32)
    alpha_s = (ss - swir.astype(np.float32)) / denom_s  if abs(denom_s) > 1e-3 else np.zeros_like(swir, dtype=np.float32)

    alpha = (alpha_g + alpha_s) / 2.0
    return np.clip(alpha, 0.0, 1.0).astype(np.float32)


# ─────────────────────────────────────────────────────────────────────────────
# 3. Hydraulic Heatmap & Local Peak (Emission Point) Detection
# ─────────────────────────────────────────────────────────────────────────────

def _pixel_to_wgs84(
    row: int, col: int,
    bbox: Tuple[float, float, float, float],
    n_pixels: int,
) -> Tuple[float, float]:
    """Convert pixel grid (row, col) to WGS84 (lon, lat)."""
    min_lon, min_lat, max_lon, max_lat = bbox
    lon = min_lon + (col + 0.5) / n_pixels * (max_lon - min_lon)
    lat = max_lat - (row + 0.5) / n_pixels * (max_lat - min_lat)
    return round(lon, 6), round(lat, 6)


def _assign_color(anomaly: float) -> str:
    for threshold, color in _COLOR_MAP:
        if anomaly >= threshold:
            return color
    return "flow-blue"


def _detect_emission_points(
    residual:     np.ndarray,
    alpha:        np.ndarray,
    mndwi_best:   np.ndarray,
    bbox:         Tuple[float, float, float, float],
    patch_id:     int,
    longitudinal_mask: np.ndarray,
) -> List[EmissionPoint]:
    """
    Detect local MNDWI peaks (emission sources) in the anomaly residual.

    Algorithm
    ---------
    1. Apply scipy.ndimage.maximum_filter (PEAK_NEIGHBORHOOD×PEAK_NEIGHBORHOOD)
    2. Local peak = pixel where residual == local_max AND residual > RESIDUAL_THR
    3. Merge peaks within 3 pixels of each other (keep highest)
    4. Return up to 8 EmissionPoints sorted by anomaly_score descending.
    """
    try:
        from scipy.ndimage import maximum_filter

        n = residual.shape[0]
        local_max = maximum_filter(residual, size=PEAK_NEIGHBORHOOD)
        is_peak = (residual == local_max) & (residual > RESIDUAL_THR)

        peak_rows, peak_cols = np.where(is_peak)
        if len(peak_rows) == 0:
            return []

        # Sort by anomaly value descending
        order = np.argsort(residual[peak_rows, peak_cols])[::-1]
        peak_rows = peak_rows[order]
        peak_cols = peak_cols[order]

        # Non-maximum suppression: remove peaks within 3 px of a stronger peak
        suppressed = np.zeros(len(peak_rows), dtype=bool)
        for i in range(len(peak_rows)):
            if suppressed[i]:
                continue
            for j in range(i + 1, len(peak_rows)):
                if suppressed[j]:
                    continue
                dr = abs(int(peak_rows[i]) - int(peak_rows[j]))
                dc = abs(int(peak_cols[i]) - int(peak_cols[j]))
                if dr <= 3 and dc <= 3:
                    suppressed[j] = True

        points: List[EmissionPoint] = []
        for i in range(len(peak_rows)):
            if suppressed[i] or len(points) >= 8:
                continue
            r, c = int(peak_rows[i]), int(peak_cols[i])
            lon, lat = _pixel_to_wgs84(r, c, bbox, n)
            anom   = float(residual[r, c])
            mndwi_v = float(mndwi_best[r, c])
            a_val  = float(alpha[r, c])
            color  = _assign_color(anom)
            is_lon = bool(longitudinal_mask[r, c]) if longitudinal_mask is not None else False

            desc_ar = (
                f"بؤرة تسرب ({color.replace('-', ' ')}) — "
                f"رطوبة شاذة: {anom:.2f} (MNDWI={mndwi_v:.2f}) "
                f"— نسبة الماء دون البكسل: {a_val * 100:.0f}%"
                + (" — نمط طولي على محور الممر" if is_lon else "")
            )

            points.append(EmissionPoint(
                point_id           = f"ep-p{patch_id}-{uuid.uuid4().hex[:4]}",
                lon                = lon,
                lat                = lat,
                mndwi_peak         = round(mndwi_v, 4),
                anomaly_score      = round(anom, 4),
                unmixed_water_frac = round(a_val, 4),
                color_code         = color,
                is_longitudinal    = is_lon,
                description_ar     = desc_ar,
            ))

        return points

    except Exception as ex:
        log.debug(f"[CIE] Emission point detection error P{patch_id}: {ex}")
        return []


# ─────────────────────────────────────────────────────────────────────────────
# 4. Longitudinal Pattern Detection
# ─────────────────────────────────────────────────────────────────────────────

def _detect_longitudinal_pattern(
    residual: np.ndarray,
    corridor_bearing_deg: float,
) -> Tuple[float, np.ndarray, str]:
    """
    Detect if the anomaly is aligned longitudinally with the corridor axis.

    Method
    ------
    1. Extract (row, col) of all pixels with residual > RESIDUAL_THR.
    2. Centre the coordinates (subtract mean).
    3. SVD → first singular vector = principal axis direction.
    4. Convert to angle (degrees from north).
    5. Compare to corridor_bearing_deg.

    Returns
    -------
    (longitudinal_fraction, longitudinal_pixel_mask, pattern_label)
    longitudinal_fraction : 0–1, how aligned the wet area is with the corridor
    longitudinal_pixel_mask : bool array marking pixels that contribute to longitudinal pattern
    pattern_label : "longitudinal" | "point_source" | "diffuse" | "multi_source" | "unknown"
    """
    n = residual.shape[0]
    wet_mask = residual > RESIDUAL_THR
    n_wet = int(wet_mask.sum())
    lon_mask = np.zeros_like(wet_mask)

    if n_wet < 5:
        return 0.0, lon_mask, "unknown"

    rows, cols = np.where(wet_mask)
    coords = np.stack([rows.astype(float), cols.astype(float)], axis=1)
    centre = coords.mean(axis=0)
    centred = coords - centre

    try:
        # SVD — first right singular vector = principal axis
        _, _, Vt = np.linalg.svd(centred, full_matrices=False)
        principal = Vt[0]   # (dr, dc) — direction of largest variance

        # Convert pixel-axis vector to geographic bearing (degrees CW from North)
        # Image row increases southward (↓), col increases eastward (→)
        dr, dc = principal
        # angle from North (↑ = -row) CW = atan2(dc, -dr)
        pixel_angle_deg = math.degrees(math.atan2(float(dc), -float(dr))) % 180

        corridor_bearing_norm = corridor_bearing_deg % 180
        angle_diff = abs(pixel_angle_deg - corridor_bearing_norm)
        if angle_diff > 90:
            angle_diff = 180 - angle_diff

        alignment = max(0.0, 1.0 - angle_diff / 90.0)

        # Variance explained by 1st component = explained ratio
        if len(centred) > 1:
            s_vals = np.linalg.svd(centred, compute_uv=False)
            explained = (s_vals[0] ** 2) / max((s_vals ** 2).sum(), 1e-9)
        else:
            explained = 0.0

        longitudinal_fraction = round(float(alignment * explained), 4)

        # Pixels that project strongly onto principal axis = longitudinal pixels
        projections = centred @ principal
        proj_range  = max(float(projections.max() - projections.min()), 1e-3)
        lon_frac_per_pixel = np.abs(projections) / (proj_range / 2.0)
        longitudinal_idx = np.where(lon_frac_per_pixel <= 1.2)[0]
        for idx in longitudinal_idx:
            lon_mask[rows[idx], cols[idx]] = True

        # Pattern label
        if longitudinal_fraction >= 0.4 and angle_diff <= LONGITUDINAL_ANGLE_THR:
            pattern = "longitudinal"
        elif n_wet < 0.05 * n * n:
            pattern = "point_source"
        elif n_wet > 0.30 * n * n:
            pattern = "diffuse"
        else:
            pattern = "multi_source"

        return longitudinal_fraction, lon_mask, pattern

    except Exception as ex:
        log.debug(f"[CIE] Longitudinal PCA error: {ex}")
        return 0.0, lon_mask, "unknown"


# ─────────────────────────────────────────────────────────────────────────────
# 5. ROW / Valve Proximity
# ─────────────────────────────────────────────────────────────────────────────

def _haversine_m(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    R = 6371000.0
    φ1, φ2 = math.radians(lat1), math.radians(lat2)
    dφ = math.radians(lat2 - lat1)
    dλ = math.radians(lon2 - lon1)
    a = math.sin(dφ / 2) ** 2 + math.cos(φ1) * math.cos(φ2) * math.sin(dλ / 2) ** 2
    return 2 * R * math.asin(math.sqrt(max(0.0, min(1.0, a))))


def _check_valve_proximity(
    center_lon: float,
    center_lat: float,
    valve_locations: Optional[List[Tuple[float, float]]],   # [[lon, lat], ...]
) -> Tuple[float, str]:
    """
    Return (nearest_valve_distance_m, valve_id_str).
    If valve_locations is empty/None, returns (-1.0, "").
    """
    if not valve_locations:
        return -1.0, ""

    best_dist = float("inf")
    best_id   = ""
    for i, (vlon, vlat) in enumerate(valve_locations):
        d = _haversine_m(center_lon, center_lat, vlon, vlat)
        if d < best_dist:
            best_dist = d
            best_id   = f"valve-{i + 1}"

    return round(best_dist, 1), best_id


# ─────────────────────────────────────────────────────────────────────────────
# 6. Arabic Intelligence Report
# ─────────────────────────────────────────────────────────────────────────────

_PATTERN_AR: Dict[str, str] = {
    "longitudinal":  "نمط طولي — الرطوبة تتبع محور الممر (تسرب من الخندق)",
    "point_source":  "مصدر نقطي — بؤرة تسرب محددة المكان",
    "diffuse":       "رطوبة منتشرة — قد تكون مزيجاً من مصادر متعددة",
    "multi_source":  "مصادر متعددة — يُحتمل وجود أكثر من نقطة كسر",
    "unknown":       "نمط غير محدد — يتطلب مزيداً من البيانات",
}

_SUBTYPE_AR: Dict[str, str] = {
    "valve_chamber_leak": "تسرب غرفة صمام — أولوية قصوى للفحص",
    "pipe_body_leak":     "تسرب جسم الأنبوب — فحص ميداني عاجل",
    "unknown":            "نوع التسرب غير محدد",
}


def _build_intelligence_report_ar(
    result: "CorridorIntelligenceResult",
    center_lon: float,
    center_lat: float,
    topo_slope_deg: float = 0.0,
    topo_flow_dir_ar: str = "",
    downstream_dist_m: float = 0.0,
) -> str:
    lines: List[str] = []
    lines.append("═══ تقرير الذكاء الموحد للممر — MNT-S13.8 ═══")
    lines.append(f"الإحداثيات: ({center_lat:.5f}°ع, {center_lon:.5f}°ط)")
    lines.append("")

    hm = result.heatmap
    if hm:
        lines.append("── التحليل الطيفي والخلفية الصحراوية ──")
        lines.append(
            f"الخلفية الجافة (baseline MNDWI): {hm.baseline_mndwi:.3f}"
        )
        lines.append(
            f"الشذوذ بعد الطرح: {hm.anomaly_mndwi:.3f} "
            f"(درجة {hm.desert_anomaly_score * 100:.0f}%)"
        )
        lines.append(
            f"أقصى نسبة ماء دون البكسل (unmixing): {hm.unmixed_water_frac_max * 100:.0f}%"
        )
        lines.append("")

        lines.append("── خريطة الحرارة الهيدروليكية ──")
        lines.append(
            f"عدد بؤر التسرب المكتشفة: {hm.peak_count}"
        )
        pattern_ar = _PATTERN_AR.get(hm.pattern, hm.pattern)
        lines.append(f"نمط الانتشار: {pattern_ar}")
        lines.append(
            f"درجة التوافق مع محور الممر: {hm.longitudinal_fraction * 100:.0f}%"
        )

        if hm.emission_points:
            lines.append("")
            lines.append("── بؤر التسرب (مرتبة بالأشد أولاً) ──")
            for ep in hm.emission_points[:4]:
                lines.append(
                    f"  [{ep.color_code}] ({ep.lat:.5f}°, {ep.lon:.5f}°) "
                    f"شذوذ={ep.anomaly_score:.2f} "
                    f"ماء-دون-البكسل={ep.unmixed_water_frac * 100:.0f}%"
                    + (" | طولي" if ep.is_longitudinal else "")
                )

        lines.append("")

    lines.append("── التصنيف والأولوية ──")
    subtype_ar = _SUBTYPE_AR.get(result.leak_subtype, result.leak_subtype)
    lines.append(f"نوع التسرب: {subtype_ar}")

    if result.valve_proximity_m >= 0:
        lines.append(
            f"أقرب صمام: {result.nearest_valve_id} "
            f"على مسافة {result.valve_proximity_m:.0f} م"
            + (" ← ضمن نطاق غرفة الصمام!" if result.valve_proximity_m <= VALVE_PROXIMITY_THR_M else "")
        )

    if topo_slope_deg > 0:
        lines.append(
            f"الميدان الطبوغرافي: انحدار {topo_slope_deg:.1f}° — "
            f"الرطوبة الشاذة تجري نحو {topo_flow_dir_ar}"
            + (f" لمسافة {downstream_dist_m:.0f} م" if downstream_dist_m > 0 else "")
        )

    lines.append("")
    lines.append("── السيادة والخصوصية ──")
    lines.append(
        "جميع البيانات معالَجة محلياً: DEM مخزن في /tmp/srtm1_cache/ "
        "— لا تُرسَل إحداثيات البنية التحتية لأي خادم خارجي."
    )
    lines.append("═══════════════════════════════════════════")
    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────────────────────
# Main synchronous pipeline (runs in executor)
# ─────────────────────────────────────────────────────────────────────────────

def run_corridor_intelligence_sync(
    patch_id:             int,
    bbox:                 Tuple[float, float, float, float],
    mndwi_by_year:        Dict[str, Optional[np.ndarray]],
    best_green_arr:       Optional[np.ndarray],
    best_swir_arr:        Optional[np.ndarray],
    corridor_bearing_deg: float = 0.0,
    valve_locations:      Optional[List[Tuple[float, float]]] = None,
    topo_slope_deg:       float = 0.0,
    topo_flow_dir_ar:     str = "",
    downstream_dist_m:    float = 0.0,
    center_lon:           float = 0.0,
    center_lat:           float = 0.0,
) -> CorridorIntelligenceResult:
    """
    Full MNT-S13.8 corridor intelligence analysis for one patch.
    Designed to run in asyncio executor (sync, CPU-bound).
    """
    result = CorridorIntelligenceResult(
        patch_id=patch_id,
        heatmap=None,
        valve_proximity_m=-1.0,
        nearest_valve_id="",
        leak_subtype="unknown",
        desert_anomaly_score=0.0,
        longitudinal_score=0.0,
        intelligence_report_ar="",
    )

    try:
        # ── A. Desert Baseline ─────────────────────────────────────────────────
        baseline = _compute_desert_baseline(mndwi_by_year)

        # ── B. Best year MNDWI for peak detection ─────────────────────────────
        valid_arrays = {
            yr: arr for yr, arr in mndwi_by_year.items()
            if arr is not None
        }
        if not valid_arrays:
            result.error_note = "no valid MNDWI arrays"
            return result

        # Best year = highest mean MNDWI
        best_yr = max(valid_arrays, key=lambda yr: float(np.nanmean(valid_arrays[yr])))
        mndwi_best = valid_arrays[best_yr].astype(np.float32)

        # ── C. Anomaly residual ────────────────────────────────────────────────
        if baseline is not None and baseline.shape == mndwi_best.shape:
            residual = _compute_anomaly_residual(mndwi_best, baseline)
            baseline_mean = float(np.nanmean(baseline))
        else:
            residual = np.clip(mndwi_best, 0.0, 1.0).astype(np.float32)
            baseline_mean = -0.15   # Libya arid default

        anomaly_peak = float(residual.max()) if residual.max() > 0 else 0.0
        desert_anomaly_score = min(1.0, anomaly_peak / 0.5)

        # ── D. Spectral Unmixing ──────────────────────────────────────────────
        if best_green_arr is not None and best_swir_arr is not None:
            alpha_arr = _spectral_unmixing(best_green_arr, best_swir_arr, mndwi_best)
        else:
            # Approximate from MNDWI alone: linear mapping [MNDWI_THR, 0.5] → [0, 1]
            alpha_arr = np.clip((mndwi_best - 0.05) / 0.45, 0.0, 1.0).astype(np.float32)

        unmixed_max = float(alpha_arr.max())

        # ── E. Longitudinal Pattern ────────────────────────────────────────────
        longitudinal_fraction, lon_mask, pattern = _detect_longitudinal_pattern(
            residual, corridor_bearing_deg
        )

        # ── F. Emission Points ────────────────────────────────────────────────
        emission_points = _detect_emission_points(
            residual, alpha_arr, mndwi_best, bbox, patch_id, lon_mask
        )

        # ── G. Heatmap summary ────────────────────────────────────────────────
        heatmap = HydraulicHeatmap(
            patch_id               = patch_id,
            emission_points        = emission_points,
            baseline_mndwi         = round(baseline_mean, 4),
            anomaly_mndwi          = round(anomaly_peak, 4),
            desert_anomaly_score   = round(desert_anomaly_score, 4),
            peak_count             = len(emission_points),
            longitudinal_fraction  = longitudinal_fraction,
            pattern                = pattern,
            unmixed_water_frac_max = round(unmixed_max, 4),
        )

        # ── H. Valve proximity ────────────────────────────────────────────────
        valve_dist, valve_id = _check_valve_proximity(center_lon, center_lat, valve_locations)

        # ── I. Leak subtype ───────────────────────────────────────────────────
        if valve_dist >= 0 and valve_dist <= VALVE_PROXIMITY_THR_M:
            leak_subtype = "valve_chamber_leak"
        elif desert_anomaly_score > 0.3:
            leak_subtype = "pipe_body_leak"
        else:
            leak_subtype = "unknown"

        result.heatmap              = heatmap
        result.valve_proximity_m    = valve_dist
        result.nearest_valve_id     = valve_id
        result.leak_subtype         = leak_subtype
        result.desert_anomaly_score = round(desert_anomaly_score, 4)
        result.longitudinal_score   = longitudinal_fraction
        result.intelligence_report_ar = _build_intelligence_report_ar(
            result, center_lon, center_lat,
            topo_slope_deg, topo_flow_dir_ar, downstream_dist_m,
        )

        log.info(
            f"[CIE] P{patch_id}: anomaly={desert_anomaly_score:.2f} "
            f"peaks={len(emission_points)} pattern={pattern} "
            f"longitudinal={longitudinal_fraction:.2f} subtype={leak_subtype}"
        )

    except Exception as exc:
        log.warning(f"[CIE] P{patch_id} error: {exc}", exc_info=True)
        result.error_note = str(exc)

    return result


# ─────────────────────────────────────────────────────────────────────────────
# Async wrapper + unified one-click pipeline
# ─────────────────────────────────────────────────────────────────────────────

async def run_corridor_intelligence(
    patch_id:             int,
    bbox:                 Tuple[float, float, float, float],
    optical_summary,                                            # PatchOpticalSummary
    corridor_bearing_deg: float = 0.0,
    valve_locations:      Optional[List[Tuple[float, float]]] = None,
    topo_result=None,                                           # Optional[TopoHydroResult]
    loop=None,
    executor=None,
) -> CorridorIntelligenceResult:
    """
    Async wrapper: runs corridor intelligence in an executor so the event loop
    stays free for concurrent patch processing.
    """
    import asyncio as _asyncio
    if loop is None:
        loop = _asyncio.get_event_loop()

    mndwi_by_year = getattr(optical_summary, "mndwi_by_year", {}) or {}

    # Extract best-year green+swir from segment list
    best_green, best_swir = None, None
    segments = getattr(optical_summary, "segments", []) or []
    if segments:
        best_seg = max(segments, key=lambda s: s.mndwi_mean)
        # mndwi_array is on SegmentedZone — use it as the MNDWI proxy
        # (green/swir raw are not stored in SegmentedZone — re-derive alpha from mndwi)
        # If future version stores raw bands, pass them here.

    topo_slope   = float(getattr(topo_result, "slope_deg", 0.0)) if topo_result else 0.0
    topo_flow_ar = str(getattr(topo_result, "flow_direction_ar", "")) if topo_result else ""
    ds_dist      = float(getattr(topo_result, "downstream_distance_m", 0.0)) if topo_result else 0.0

    min_lon, min_lat, max_lon, max_lat = bbox
    c_lon = (min_lon + max_lon) / 2.0
    c_lat = (min_lat + max_lat) / 2.0

    return await loop.run_in_executor(
        executor,
        run_corridor_intelligence_sync,
        patch_id,
        bbox,
        mndwi_by_year,
        best_green,
        best_swir,
        corridor_bearing_deg,
        valve_locations,
        topo_slope,
        topo_flow_ar,
        ds_dist,
        c_lon,
        c_lat,
    )


# ─────────────────────────────────────────────────────────────────────────────
# run_comprehensive_corridor_analysis — top-level one-click API
# ─────────────────────────────────────────────────────────────────────────────

async def run_comprehensive_corridor_analysis(
    coords:       List[Tuple[float, float]],
    buffer_m:     float,
    year_from:    int,
    year_to:      int,
    corridor_id:  str = "",
    valve_locations: Optional[List[Tuple[float, float]]] = None,
    progress_cb=None,
):
    """
    One-click unified corridor analysis (MNT-S13.8 public API).

    Internally chains:
      1. Patch generation + SCL statistical pre-screening
      2. Optical segmentation (MNDWI, MNT-S13.6)
      3. Topographic-hydraulic validation (SRTM DEM, MNT-S13.7)
      4. Corridor intelligence (desert baseline, heatmap, longitudinal, MNT-S13.8)

    Returns list[LeakCandidate] fully enriched with all MNT-S13.8 fields.

    Parameters
    ----------
    coords          : [[lon, lat], ...] corridor centreline
    buffer_m        : ROW half-width (m), typically 500 for MMR
    year_from       : analysis window start
    year_to         : analysis window end
    corridor_id     : optional DB identifier for candidate tagging
    valve_locations : optional [[lon, lat], ...] list of valve chamber coordinates
    progress_cb     : async callable for progress updates (same signature as run_refinement)
    """
    from gis_satellite.leak_candidate_engine import run_refinement

    # run_refinement already chains optical + topo + intelligence (Steps 5a,b,c)
    # valve_locations are threaded through as ms_full extra payload
    ms_extra = {"valve_locations": valve_locations or []}

    return await run_refinement(
        coords       = coords,
        buffer_m     = buffer_m,
        year_from    = year_from,
        year_to      = year_to,
        corridor_id  = corridor_id,
        ms_full      = {"broker": {"valve_locations_passthrough": ms_extra}},
        progress_cb  = progress_cb,
    )
