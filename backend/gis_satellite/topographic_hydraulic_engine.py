"""
gis_satellite.topographic_hydraulic_engine — MNT-S13.7
=======================================================
Topographic & Hydraulic Validation for Leak Candidates.

Architecture
------------
  For each candidate patch with observed MNDWI > threshold:

    1.  Tile resolution  — determine SRTM1 tile(s) covering the patch bbox
    2.  DEM fetch        — download 30m SRTM1 HGT from AWS Terrain Tiles (no auth,
                           sovereign: data never leaves the analysis pipeline)
    3.  Disk cache       — tiles cached to /tmp/srtm1_cache/ as .npy; subsequent
                           calls are instant
    4.  Window extract   — extract DEM window = bbox + PADDING cells on each side
                           (prevents flow-accumulation edge artifacts)
    5.  Horn slope/aspect— 8-neighbour weighted gradient → slope (°) + aspect (°)
    6.  D8 flow direction— steepest 8-neighbour descent: integer direction code (0-7)
    7.  Flow accumulation— topological sort (Kahn's algo, O(n)) → upslope cell count
    8.  TWI              — ln( a / tan(β) )  where a = specific catchment area (m)
    9.  Leak classifier:
          slope > 2°  AND  MNDWI > 0.05   → "pressurized_leak"
          MNDWI >> TWI natural prediction  → "high_confidence_infrastructure_leak"
          MNDWI consistent with TWI        → "natural_accumulation"  (FP guard)
   10.  Downstream path  — trace D8 flow for up to FLOW_STEPS cells from center
   11.  Arabic report    — structured summary of topo risk for maintenance teams

All processing is SYNC (runs inside asyncio executor) and FULLY LOCAL — only
outbound call is the one-time DEM tile download from AWS public bucket.

Public API
----------
  run_topo_hydraulic_analysis_sync(patch_id, bbox, best_mndwi)
      → TopoHydroResult   (run via loop.run_in_executor for async integration)
"""

from __future__ import annotations

import gzip
import logging
import math
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import requests

log = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Constants
# ─────────────────────────────────────────────────────────────────────────────

_SRTM_BASE   = "https://s3.amazonaws.com/elevation-tiles-prod/skadi"
_TILE_N      = 3601          # SRTM1: 3601×3601 int16 big-endian per 1°×1° tile
_ARC_SEC     = 1.0 / 3600    # angular resolution ≈ 30m at equator
_HGT_NODATA  = -32768
_CACHE_DIR   = Path("/tmp/srtm1_cache")

# Analysis parameters
SLOPE_PRESS_THR  = 2.0    # degrees — MNDWI on slope > this = pressurized leak
MNDWI_TOPO_THR   = 0.05   # minimum MNDWI for topographic validation to activate
TWI_NATURAL_THR  = 8.0    # TWI above this indicates a natural accumulation zone
TWI_HIGH_THR     = 10.5   # very high natural moisture potential
TWI_CAP          = 18.0   # cap extreme TWI values (flat cells with huge catchment)

# DEM window padding to avoid edge effects in flow accumulation
PAD = 55               # cells on each side of the bbox extraction window

# Downstream path trace
FLOW_STEPS = 30        # trace up to 30 D8 steps downstream (~900m at 30m/step)

# D8 neighbour deltas (N, NE, E, SE, S, SW, W, NW — clockwise from North)
_D8_DR = [-1, -1,  0,  1,  1,  1,  0, -1]
_D8_DC = [ 0,  1,  1,  1,  0, -1, -1, -1]
_D8_COMPASS = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']

_DIRECTION_AR: Dict[str, str] = {
    'N':  'شمال',      'NE': 'شمال شرق',
    'E':  'شرق',       'SE': 'جنوب شرق',
    'S':  'جنوب',      'SW': 'جنوب غرب',
    'W':  'غرب',       'NW': 'شمال غرب',
    'unknown': 'غير محدد',
}

_RISK_AR: Dict[str, str] = {
    'critical': 'حرج',
    'high':     'عالٍ',
    'medium':   'متوسط',
    'low':      'منخفض',
    'unknown':  'غير محدد',
}

_LEAK_TYPE_AR: Dict[str, str] = {
    'pressurized_leak':
        'تسرب ضغطي — الرطوبة على منحدر لا يسمح بالتجمع الطبيعي، يشير إلى ضغط من شبكة الأنابيب',
    'high_confidence_infrastructure_leak':
        'تسرب بنية تحتية — الرطوبة المرصودة تتجاوز التوقع الطبيعي للتضاريس بشكل واضح',
    'natural_accumulation':
        'تجمع مائي طبيعي — الموقع في وادٍ أو منخفض طبوغرافي يتوقع منه تجمع المياه',
    'ambiguous':
        'حالة غير محددة — يتطلب فحصاً ميدانياً للتمييز بين التسرب والمصدر الطبيعي',
    'no_moisture_observed':
        'لا رطوبة مرصودة عند هذا الموقع',
}


# ─────────────────────────────────────────────────────────────────────────────
# Result dataclass
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class TopoHydroResult:
    patch_id:               int
    # Elevation
    center_elevation_m:     float = 0.0
    # Slope & Aspect
    slope_deg:              float = 0.0
    slope_pct:              float = 0.0   # slope as % (rise/run × 100)
    aspect_deg:             float = 0.0
    flow_direction:         str   = "unknown"
    flow_direction_ar:      str   = ""
    # Hydrology
    flow_acc_cells:         int   = 0
    specific_catchment_m:   float = 0.0
    twi:                    float = 0.0
    # Classification
    leak_type:              str   = "unknown"
    topo_risk:              str   = "unknown"
    # Downstream flow path
    downstream_path:        List[List[float]] = field(default_factory=list)
    downstream_distance_m:  float = 0.0
    # Arabic report
    topo_report_ar:         str   = ""
    error_note:             str   = ""


# ─────────────────────────────────────────────────────────────────────────────
# DEM fetching & caching
# ─────────────────────────────────────────────────────────────────────────────

def _tile_key(lat: float, lon: float) -> str:
    """Return SRTM1 tile key for coordinate interior, e.g. 'N32E013'."""
    lt = int(math.floor(lat))
    ln = int(math.floor(lon))
    ns = 'N' if lt >= 0 else 'S'
    ew = 'E' if ln >= 0 else 'W'
    return f"{ns}{abs(lt):02d}{ew}{abs(ln):03d}"


def _download_srtm_tile(tile_key: str) -> Optional[np.ndarray]:
    """
    Download SRTM1 HGT.gz tile from AWS Terrain Tiles.
    Returns 3601×3601 float32 elevation array (NaN for nodata).
    Result is cached to disk as .npy for instant reuse.
    """
    _CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_path = _CACHE_DIR / f"{tile_key}.npy"

    if cache_path.exists():
        try:
            return np.load(str(cache_path))
        except Exception:
            cache_path.unlink(missing_ok=True)

    # Tile directory = first 3 chars of tile key (e.g. "N32")
    ns_dir = tile_key[:3]
    url = f"{_SRTM_BASE}/{ns_dir}/{tile_key}.hgt.gz"

    try:
        log.info(f"[TOPO] Fetching SRTM1 tile {tile_key} …")
        resp = requests.get(url, timeout=60, stream=False)

        if resp.status_code == 404:
            # Ocean tile or missing — return zero array
            arr = np.zeros((_TILE_N, _TILE_N), dtype=np.float32)
            np.save(str(cache_path), arr)
            log.info(f"[TOPO] Tile {tile_key} is ocean/missing — zero elevation assumed")
            return arr

        resp.raise_for_status()
        raw = gzip.decompress(resp.content)
        arr = (
            np.frombuffer(raw, dtype='>i2')
            .reshape(_TILE_N, _TILE_N)
            .astype(np.float32)
        )
        arr[arr == _HGT_NODATA] = np.nan
        np.save(str(cache_path), arr)
        log.info(f"[TOPO] Tile {tile_key} cached ({arr.shape}, "
                 f"elev {np.nanmin(arr):.0f}–{np.nanmax(arr):.0f} m)")
        return arr

    except Exception as exc:
        log.warning(f"[TOPO] Cannot fetch tile {tile_key}: {exc}")
        return None


def _extract_dem_window(
    bbox: Tuple[float, float, float, float],
    padding: int = PAD,
) -> Optional[Tuple[np.ndarray, float, float]]:
    """
    Extract DEM array for bbox with padding cells on each side.

    Parameters
    ----------
    bbox    : (min_lon, min_lat, max_lon, max_lat) in WGS84 degrees
    padding : extra cells on each side for edge-free flow accumulation

    Returns
    -------
    (dem_array, top_lat, left_lon)  or  None on failure
      top_lat  = geographic latitude of row-0 of returned array
      left_lon = geographic longitude of col-0 of returned array
    """
    min_lon, min_lat, max_lon, max_lat = bbox

    # Identify all tiles that may overlap bbox (up to a 2×2 grid)
    needed: List[Tuple[int, int]] = []
    for lt in range(int(math.floor(min_lat)), int(math.floor(max_lat)) + 1):
        for ln in range(int(math.floor(min_lon)), int(math.floor(max_lon)) + 1):
            needed.append((lt, ln))

    tile_arrays: Dict[Tuple[int, int], np.ndarray] = {}
    for lt, ln in needed:
        key = _tile_key(lt + 0.5, ln + 0.5)
        arr = _download_srtm_tile(key)
        if arr is not None:
            tile_arrays[(lt, ln)] = arr

    if not tile_arrays:
        return None

    # ── Build mosaic (stitch tiles if bbox spans > 1 tile) ───────────────────
    lat_tiles = sorted({lt for lt, _ in tile_arrays})
    lon_tiles = sorted({ln for _, ln in tile_arrays})

    n_rows = len(lat_tiles) * (_TILE_N - 1) + 1
    n_cols = len(lon_tiles) * (_TILE_N - 1) + 1
    mosaic  = np.full((n_rows, n_cols), np.nan, dtype=np.float32)

    max_lat_tile = max(lat_tiles)
    min_lon_tile = min(lon_tiles)
    mosaic_top  = float(max_lat_tile + 1)   # row 0 = this latitude
    mosaic_left = float(min_lon_tile)        # col 0 = this longitude

    for (lt, ln), arr in tile_arrays.items():
        row_off = (max_lat_tile - lt) * (_TILE_N - 1)
        col_off = (ln - min_lon_tile) * (_TILE_N - 1)
        mosaic[row_off:row_off + _TILE_N, col_off:col_off + _TILE_N] = arr

    # ── Compute row/col bounds for bbox + padding ─────────────────────────────
    def _lat_row(lat: float) -> int:
        return int(round((mosaic_top - lat) / _ARC_SEC))

    def _lon_col(lon: float) -> int:
        return int(round((lon - mosaic_left) / _ARC_SEC))

    r0 = max(0,            _lat_row(max_lat) - padding)
    r1 = min(n_rows - 1,   _lat_row(min_lat) + padding)
    c0 = max(0,            _lon_col(min_lon) - padding)
    c1 = min(n_cols - 1,   _lon_col(max_lon) + padding)

    patch = mosaic[r0:r1 + 1, c0:c1 + 1].copy()

    # Fill any remaining NaN holes with local interpolation
    if np.any(np.isnan(patch)):
        fill = np.nanmean(patch) if not np.all(np.isnan(patch)) else 0.0
        patch = np.where(np.isnan(patch), fill, patch)

    out_top  = mosaic_top  - r0 * _ARC_SEC
    out_left = mosaic_left + c0 * _ARC_SEC
    return patch, out_top, out_left


# ─────────────────────────────────────────────────────────────────────────────
# Terrain analysis
# ─────────────────────────────────────────────────────────────────────────────

def _cell_sizes_m(center_lat: float) -> Tuple[float, float]:
    """
    Return (cell_x_m, cell_y_m) — east-west and north-south cell sizes in metres
    for SRTM1 at the given latitude.
    """
    cy = _ARC_SEC * 111000.0                                    # ≈ 30.87 m (constant)
    cx = _ARC_SEC * 111000.0 * math.cos(math.radians(center_lat))  # shrinks with lat
    return max(cx, 0.1), max(cy, 0.1)


def _slope_aspect(
    dem: np.ndarray, cx: float, cy: float
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Compute slope (degrees), aspect (degrees), and slope_rad arrays for
    all cells using Horn's 8-neighbour weighted gradient method.

    In the raster convention used:
      row 0 = northernmost row  (latitude decreases as row index increases)
      col 0 = westernmost column (longitude increases as col index increases)

    Returns
    -------
    slope_deg  : ndarray, shape = dem.shape, degrees [0, 90]
    aspect_deg : ndarray, shape = dem.shape, degrees [0, 360], 0 = North clockwise
    slope_rad  : ndarray, shape = dem.shape, radians
    """
    p = np.pad(dem, 1, mode='edge').astype(np.float64)

    # Horn's neighbourhood slices
    NW = p[0:-2, 0:-2];  N = p[0:-2, 1:-1];  NE = p[0:-2, 2:]
    W  = p[1:-1, 0:-2];                        E  = p[1:-1, 2:]
    SW = p[2:,   0:-2];  S = p[2:,   1:-1];  SE = p[2:,   2:]

    # East-west gradient (positive = terrain rises to east)
    dz_dx = ((NE + 2.0 * E + SE) - (NW + 2.0 * W + SW)) / (8.0 * cx)

    # North-south gradient (positive = terrain rises to north)
    # Row decreases going north; row i-1 is north of i, row i+1 is south.
    dz_dy = ((NW + 2.0 * N + NE) - (SW + 2.0 * S + SE)) / (8.0 * cy)

    slope_rad  = np.arctan(np.sqrt(dz_dx**2 + dz_dy**2))
    slope_deg  = np.degrees(slope_rad)

    # Aspect: 0 = North, increasing clockwise
    aspect_rad = np.arctan2(-dz_dx, dz_dy)
    aspect_deg = np.degrees(aspect_rad)
    aspect_deg = np.where(aspect_deg < 0.0, aspect_deg + 360.0, aspect_deg)

    return (
        slope_deg.astype(np.float32),
        aspect_deg.astype(np.float32),
        slope_rad.astype(np.float64),
    )


def _d8_flow_direction(dem: np.ndarray, cx: float, cy: float) -> np.ndarray:
    """
    D8 flow direction: for each cell, find the steepest descent neighbour.

    Returns int8 array where each value ∈ {0..7} = index into _D8_DR/_D8_DC
    (N=0, NE=1, E=2, SE=3, S=4, SW=5, W=6, NW=7), or -1 for pits/flats.
    """
    nrows, ncols = dem.shape
    diag = math.sqrt(cx**2 + cy**2)
    d8_dist = np.array([cy, diag, cx, diag, cy, diag, cx, diag], dtype=np.float64)

    pad = np.pad(dem.astype(np.float64), 1, mode='edge')
    max_drop = np.zeros((nrows, ncols), dtype=np.float64)
    flow_dir = np.full((nrows, ncols), -1, dtype=np.int8)

    for d in range(8):
        dr, dc = _D8_DR[d], _D8_DC[d]
        neighbour = pad[1 + dr:1 + dr + nrows, 1 + dc:1 + dc + ncols]
        drop = (dem.astype(np.float64) - neighbour) / d8_dist[d]
        better = drop > max_drop
        max_drop = np.where(better, drop, max_drop)
        flow_dir = np.where(better, d, flow_dir).astype(np.int8)

    return flow_dir


def _flow_accumulation(flow_dir: np.ndarray) -> np.ndarray:
    """
    Flow accumulation (Kahn's topological sort, O(n)).

    Each cell starts with count 1 (itself). The count of upstream cells
    propagates downstream along the D8 flow network.

    Returns int32 array of upslope contributing cell counts (include self).
    """
    nrows, ncols = flow_dir.shape
    acc    = np.ones((nrows, ncols), dtype=np.int32)
    in_deg = np.zeros((nrows, ncols), dtype=np.int32)

    # Count incoming edges for each cell
    for d in range(8):
        dr, dc = _D8_DR[d], _D8_DC[d]
        src_r, src_c = np.where(flow_dir == d)
        tgt_r = src_r + dr
        tgt_c = src_c + dc
        valid  = (tgt_r >= 0) & (tgt_r < nrows) & (tgt_c >= 0) & (tgt_c < ncols)
        np.add.at(in_deg, (tgt_r[valid], tgt_c[valid]), 1)

    # Kahn's algorithm: process headwater cells first
    queue: deque = deque(zip(*np.where(in_deg == 0)))
    while queue:
        r, c = queue.popleft()
        d = int(flow_dir[r, c])
        if d < 0:
            continue
        tr, tc = r + _D8_DR[d], c + _D8_DC[d]
        if 0 <= tr < nrows and 0 <= tc < ncols:
            acc[tr, tc] += acc[r, c]
            in_deg[tr, tc] -= 1
            if in_deg[tr, tc] == 0:
                queue.append((tr, tc))

    return acc


def _compute_twi(
    flow_acc: np.ndarray,
    slope_rad: np.ndarray,
    cx: float,
    cy: float,
) -> np.ndarray:
    """
    Topographic Wetness Index = ln( a / tan(β) )

    a  = specific catchment area (m) = (flow_acc) × cell_area / cell_width
       = flow_acc × cx × cy / cy = flow_acc × cx
    β  = slope in radians; tan(β) is floored at 0.001 to avoid log(∞)

    Higher TWI → natural tendency to accumulate water (valleys, flats).
    Lower TWI  → water should flow away (slopes) — moisture there signals a leak.
    """
    sca     = flow_acc.astype(np.float64) * cx          # specific catchment area (m)
    tan_b   = np.maximum(np.tan(slope_rad), 0.001)
    twi     = np.log(np.maximum(sca, 1.0) / tan_b)
    return np.clip(twi, 0.0, TWI_CAP).astype(np.float32)


def _trace_downstream(
    flow_dir: np.ndarray,
    start_r:  int,
    start_c:  int,
    top_lat:  float,
    left_lon: float,
    steps:    int = FLOW_STEPS,
) -> Tuple[List[List[float]], float]:
    """
    Trace the D8 flow path downstream from a starting cell.

    Returns (path, total_distance_m)
    path = list of [lon, lat] WGS84 coordinates along the flow path.
    """
    nrows, ncols = flow_dir.shape
    path: List[List[float]] = []
    r, c = start_r, start_c

    for _ in range(steps):
        lat = top_lat  - r * _ARC_SEC
        lon = left_lon + c * _ARC_SEC
        path.append([round(lon, 6), round(lat, 6)])
        d = int(flow_dir[r, c])
        if d < 0:
            break
        nr, nc = r + _D8_DR[d], c + _D8_DC[d]
        if nr < 0 or nr >= nrows or nc < 0 or nc >= ncols:
            break
        r, c = nr, nc

    # Compute cumulative distance
    total_m = 0.0
    for i in range(1, len(path)):
        lon1, lat1 = path[i - 1]
        lon2, lat2 = path[i]
        dx = (lon2 - lon1) * 111000.0 * math.cos(math.radians((lat1 + lat2) / 2))
        dy = (lat2 - lat1) * 111000.0
        total_m += math.sqrt(dx**2 + dy**2)

    return path, round(total_m, 1)


# ─────────────────────────────────────────────────────────────────────────────
# Leak type & risk classification
# ─────────────────────────────────────────────────────────────────────────────

def _classify_leak_type(
    mndwi:       float,
    slope_deg:   float,
    twi:         float,
) -> Tuple[str, str]:
    """
    Classify the moisture anomaly as infrastructure leak or natural feature.

    Decision logic
    --------------
    1. No moisture (MNDWI < threshold)           → no_moisture_observed / low
    2. Moisture ON slope (> 2°)                  → pressurized_leak / critical or high
       Water cannot accumulate on a slope naturally; must be pressurized source.
    3. Moisture in high-TWI zone (valley/flat):
       a. Observed MNDWI >> TWI-predicted expectation → infrastructure_leak / high
       b. Observed MNDWI ≈ TWI expectation            → natural_accumulation / low
    4. Moisture in low-to-medium TWI zone:
       MNDWI ≥ 0.15 → infrastructure_leak / high
       MNDWI ≥ 0.05 → ambiguous / medium

    Returns (leak_type, topo_risk)
    """
    if mndwi < MNDWI_TOPO_THR:
        return "no_moisture_observed", "low"

    # ── Pressurized leak: moisture on a slope ─────────────────────────────────
    if slope_deg >= SLOPE_PRESS_THR:
        risk = "critical" if mndwi >= 0.20 else "high"
        return "pressurized_leak", risk

    # ── Natural accumulation zone analysis ────────────────────────────────────
    if twi >= TWI_NATURAL_THR:
        # TWI-predicted moisture capacity: normalise [TWI_NATURAL_THR, TWI_HIGH_THR] → [0,1]
        twi_norm     = min(1.0, (twi - TWI_NATURAL_THR) / (TWI_HIGH_THR - TWI_NATURAL_THR))
        expected_mndwi = twi_norm * 0.18  # up to 0.18 MNDWI in natural valleys

        if mndwi > expected_mndwi * 2.5:
            # Observed far exceeds terrain prediction  → infrastructure signal
            return "high_confidence_infrastructure_leak", "high"
        # Consistent with terrain → natural, suppress as false positive
        return "natural_accumulation", "low"

    # ── Low TWI flat/slope — no natural accumulation expected ─────────────────
    if mndwi >= 0.15:
        return "high_confidence_infrastructure_leak", "high"
    return "ambiguous", "medium"


# ─────────────────────────────────────────────────────────────────────────────
# Arabic report generation
# ─────────────────────────────────────────────────────────────────────────────

def _slope_level_ar(slope_deg: float) -> str:
    """Return Arabic label for slope degree."""
    if slope_deg < 0.5:
        return "شبه مستوٍ (أقل من 0.5°)"
    if slope_deg < 2.0:
        return "منخفض جداً (لا يتدفق طبيعياً)"
    if slope_deg < 5.0:
        return "منخفض (تدفق بطيء)"
    if slope_deg < 15.0:
        return "متوسط (تدفق نشط)"
    if slope_deg < 30.0:
        return "مرتفع (تدفق سريع)"
    return "شديد الانحدار"


def _twi_level_ar(twi: float) -> str:
    """Return Arabic label for TWI value."""
    if twi < 4.0:
        return "منخفض جداً — لا رطوبة طبيعية متوقعة"
    if twi < 6.0:
        return "منخفض — تصريف سريع، الرطوبة الزائدة مشبوهة"
    if twi < 8.0:
        return "متوسط — شبه مستوٍ"
    if twi < 10.0:
        return "مرتفع — منطقة تجمع طبيعي محتمل"
    return "مرتفع جداً — وادٍ أو منخفض طوبوغرافي واضح"


def _build_report_ar(result: TopoHydroResult) -> str:
    """
    Generate a structured Arabic topographic risk summary for field teams.
    """
    lines: List[str] = []
    lines.append("═══ التقرير الطبوغرافي-الهيدرولوجي ═══")
    lines.append(
        f"الارتفاع: {result.center_elevation_m:.0f} م فوق مستوى البحر"
    )
    lines.append(
        f"الانحدار: {result.slope_deg:.1f}° "
        f"({result.slope_pct:.1f}%) — {_slope_level_ar(result.slope_deg)}"
    )
    lines.append(
        f"اتجاه التدفق الطبيعي: نحو {result.flow_direction_ar} "
        f"(الجهة التي سيتحرك إليها الماء المتسرب بفعل الجاذبية)"
    )
    lines.append(
        f"مؤشر الرطوبة الطبيعية (TWI): {result.twi:.2f} — {_twi_level_ar(result.twi)}"
    )
    lines.append(
        f"عدد الخلايا المغذية (حجم البدل): "
        f"{result.flow_acc_cells:,} خلية "
        f"(مساحة بدل {result.specific_catchment_m:.0f} م)"
    )

    lines.append("")
    lines.append("── التصنيف الهيدرولوجي ──")
    leak_ar = _LEAK_TYPE_AR.get(result.leak_type, result.leak_type)
    risk_ar  = _RISK_AR.get(result.topo_risk, result.topo_risk)
    lines.append(f"نوع التسرب المقترح: {leak_ar}")
    lines.append(f"مستوى الخطر الطبوغرافي: {risk_ar}")

    if result.leak_type == "pressurized_leak":
        lines.append(
            f"ملاحظة حرجة: رصد رطوبة على منحدر {result.slope_deg:.1f}° "
            f"— الماء لا يتجمع طبيعياً على المنحدرات، "
            f"مما يشير بقوة إلى ضغط من شبكة الأنابيب."
        )
    elif result.leak_type == "high_confidence_infrastructure_leak":
        lines.append(
            "ملاحظة: الرطوبة المرصودة بالأقمار الاصطناعية تتجاوز "
            "ما يتوقعه الوضع الطبوغرافي للمنطقة — مؤشر قوي على مصدر صناعي."
        )
    elif result.leak_type == "natural_accumulation":
        lines.append(
            "ملاحظة: الموقع في منخفض طبيعي — الرطوبة متوافقة مع "
            "التوقع الطبوغرافي. ينصح بالتحقق للتأكد من غياب تسرب متراكم."
        )

    if result.downstream_path and len(result.downstream_path) > 2:
        lines.append("")
        lines.append("── منطقة التأثير المحتملة ──")
        end = result.downstream_path[-1]
        lines.append(
            f"مسار التدفق: {len(result.downstream_path)} نقطة "
            f"عبر مسافة {result.downstream_distance_m:.0f} م "
            f"باتجاه {result.flow_direction_ar}."
        )
        lines.append(
            f"نقطة النهاية المحتملة: "
            f"({end[1]:.5f}°ع, {end[0]:.5f}°ط)"
        )
        lines.append(
            "يُنصح فريق الصيانة بفحص المنطقة الواقعة على طول هذا المسار "
            "للكشف عن الرطوبة الثانوية الناجمة عن الانتشار الأرضي."
        )

    lines.append("═══════════════════════════════════")
    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────────────────────
# Public synchronous API
# ─────────────────────────────────────────────────────────────────────────────

def run_topo_hydraulic_analysis_sync(
    patch_id:   int,
    bbox:       Tuple[float, float, float, float],
    best_mndwi: float,
) -> TopoHydroResult:
    """
    Full topographic-hydraulic analysis for one patch bbox.

    Designed to run in an asyncio executor (sync, blocking I/O).

    Parameters
    ----------
    patch_id   : patch identifier
    bbox       : (min_lon, min_lat, max_lon, max_lat) WGS84
    best_mndwi : best observed MNDWI for this patch from optical segmentation;
                 used in leak classification.

    Returns
    -------
    TopoHydroResult with all terrain metrics and Arabic report.
    """
    min_lon, min_lat, max_lon, max_lat = bbox
    center_lat = (min_lat + max_lat) / 2.0
    center_lon = (min_lon + max_lon) / 2.0

    result = TopoHydroResult(patch_id=patch_id)

    # ── 1. Fetch DEM ──────────────────────────────────────────────────────────
    dem_data = _extract_dem_window(bbox, padding=PAD)
    if dem_data is None:
        result.error_note = "DEM fetch failed — SRTM tile unavailable"
        log.warning(f"[TOPO] P{patch_id}: {result.error_note}")
        return result

    dem, top_lat, left_lon = dem_data
    nrows, ncols = dem.shape

    # Convert center coords to array indices
    crow = max(1, min(nrows - 2, int(round((top_lat - center_lat) / _ARC_SEC))))
    ccol = max(1, min(ncols - 2, int(round((center_lon - left_lon) / _ARC_SEC))))

    # ── 2. Cell sizes ─────────────────────────────────────────────────────────
    cx, cy = _cell_sizes_m(center_lat)

    # ── 3. Slope & Aspect ─────────────────────────────────────────────────────
    slope_deg, aspect_deg, slope_rad = _slope_aspect(dem, cx, cy)

    c_slope  = float(slope_deg[crow, ccol])
    c_aspect = float(aspect_deg[crow, ccol])

    # ── 4. D8 Flow Direction ──────────────────────────────────────────────────
    flow_dir = _d8_flow_direction(dem, cx, cy)
    d_code   = int(flow_dir[crow, ccol])
    compass  = _D8_COMPASS[d_code] if 0 <= d_code <= 7 else "unknown"

    # ── 5. Flow Accumulation ──────────────────────────────────────────────────
    flow_acc = _flow_accumulation(flow_dir)
    c_acc    = int(flow_acc[crow, ccol])
    sca      = c_acc * cx  # specific catchment area (m)

    # ── 6. TWI ────────────────────────────────────────────────────────────────
    twi_arr = _compute_twi(flow_acc, slope_rad, cx, cy)
    c_twi   = float(twi_arr[crow, ccol])

    # ── 7. Downstream flow path ───────────────────────────────────────────────
    path, path_dist = _trace_downstream(flow_dir, crow, ccol, top_lat, left_lon)

    # ── 8. Classify ───────────────────────────────────────────────────────────
    leak_type, topo_risk = _classify_leak_type(best_mndwi, c_slope, c_twi)

    # ── Build result ──────────────────────────────────────────────────────────
    result.center_elevation_m    = round(float(dem[crow, ccol]), 1)
    result.slope_deg             = round(c_slope, 2)
    result.slope_pct             = round(math.tan(math.radians(c_slope)) * 100.0, 1)
    result.aspect_deg            = round(c_aspect, 1)
    result.flow_direction        = compass
    result.flow_direction_ar     = _DIRECTION_AR.get(compass, compass)
    result.flow_acc_cells        = c_acc
    result.specific_catchment_m  = round(sca, 1)
    result.twi                   = round(c_twi, 3)
    result.leak_type             = leak_type
    result.topo_risk             = topo_risk
    result.downstream_path       = path
    result.downstream_distance_m = path_dist
    result.topo_report_ar        = _build_report_ar(result)

    log.info(
        f"[TOPO] P{patch_id}: elev={result.center_elevation_m}m "
        f"slope={result.slope_deg}° TWI={result.twi:.2f} "
        f"flow→{compass} leak={leak_type} risk={topo_risk}"
    )
    return result
