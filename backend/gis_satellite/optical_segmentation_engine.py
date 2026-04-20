"""
gis_satellite.optical_segmentation_engine — MNT-S13.6
=======================================================
Visual Leak Segmentation Engine

Uses actual Sentinel-2 COG band data (Green B03 + SWIR16 B11) from
AWS Earth-search to compute pixel-level MNDWI and detect wet/moist
patches through:

  1. AWS STAC query → best cloud-free scene for each year
  2. Windowed COG read (Green + SWIR16, OUT_PIXELS×OUT_PIXELS grid per patch)
  3. MNDWI = (Green − SWIR16) / (Green + SWIR16 + 1) computation
  4. Threshold → binary mask of wet/moist pixels
  5. Connected component labeling (scipy.ndimage.label)
  6. Size + shape filtering (remove noise, keep plausible patches)
  7. Polygon extraction + WGS84 reprojection
  8. Historical traceback: track wet fraction per year, classify trend

Architecture
------------
  - Called from leak_candidate_engine.py as an async segmentation step
  - Only runs on patches that pass statistical pre-screening
  - Falls back gracefully to bbox polygon if any raster step fails
  - All rasterio I/O runs in executor (non-blocking)

Public API
----------
  run_optical_segmentation(
      patch          : PatchWindow,
      epoch_years    : List[int],
      loop           : asyncio.AbstractEventLoop,
      executor       : optional ThreadPoolExecutor,
  ) → PatchOpticalSummary

  Each PatchOpticalSummary contains:
    - segments         : List[SegmentedZone] (one per epoch with valid signal)
    - best_mndwi       : float
    - first_wet_year   : Optional[int]
    - last_wet_year    : Optional[int]
    - wet_years        : List[int]
    - trend            : "new"|"expanding"|"stable"|"seasonal"|"unknown"
    - best_polygon     : [[lon,lat],...] closed ring
"""

from __future__ import annotations

import asyncio
import logging
import math
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import requests

log = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Constants
# ─────────────────────────────────────────────────────────────────────────────

AWS_STAC_URL   = "https://earth-search.aws.element84.com/v1/search"
AWS_COLLECTION = "sentinel-2-l2a"

MAX_CLOUD_COG    = 20.0   # % — accept scenes up to 20% cloud (desert = usually low)
OUT_PIXELS       = 96     # grid size for windowed read (96×96 = 9216 px per patch, ~12m/px for 1.2km patch)
MNDWI_WET_THR   = 0.04   # MNDWI > this → wet/moist surface (relaxed slightly for Libya arid zones)
MNDWI_ARID_STD  = 1.2    # In arid zones: detect pixels > mean + N*std (relative anomaly detection)
MIN_WET_FRACTION = 0.015  # ≥ 1.5% of patch pixels must be wet (catches smaller leak zones)
MAX_WET_FRACTION = 0.85   # > 85% = likely permanent open water body (downrank)
MIN_CC_FRACTION  = 0.008  # smallest connected component: ≥ 0.8% of total pixels (was 2% — detects smaller leaks)
DARK_DN_THR      = 600    # raw Sentinel-2 DN ≤ this = optically dark (wet-surface proxy)
COG_TIMEOUT      = 12     # seconds per COG HTTP connection open


# ─────────────────────────────────────────────────────────────────────────────
# Data types
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class SegmentedZone:
    """A visually-segmented wet/dark patch from pixel-level MNDWI analysis."""
    zone_id:          str
    patch_id:         int
    year:             int
    geometry_polygon: List[List[float]]   # [[lon,lat],...] closed ring (WGS84)
    center_lon:       float
    center_lat:       float
    mndwi_mean:       float               # mean MNDWI inside wet zone (higher = wetter)
    wet_fraction:     float               # fraction of patch pixels that were wet
    dark_fraction:    float               # fraction of pixels that were optically dark
    pixel_area_m2:    float               # estimated area of the wet zone (m²)
    confidence:       str                 # "optical-high" | "optical-medium" | "optical-low"
    source:           str = "sentinel-2-cog"
    was_fallback:     bool = False        # True if COG read failed, bbox used as zone
    # MNT-S13.8: raw MNDWI array for desert background subtraction
    mndwi_array:      Optional[np.ndarray] = field(default=None, repr=False)


@dataclass
class PatchOpticalSummary:
    """Per-patch optical analysis result across all tracked epochs."""
    patch_id:       int
    segments:       List[SegmentedZone]   # one segment per year with positive signal
    best_mndwi:     float                 # highest MNDWI mean found across all segments
    first_wet_year: Optional[int]         # earliest year with wet signal above threshold
    last_wet_year:  Optional[int]         # most recent year with wet signal
    wet_years:      List[int]             # all years with wet signal
    trend:          str                   # "new"|"expanding"|"stable"|"seasonal"|"unknown"
    best_polygon:   List[List[float]]     # polygon from highest-confidence segment
    error_note:     str = ""              # set if all COG fetches failed
    # MNT-S13.8: per-year MNDWI arrays for desert background subtraction & peak detection
    mndwi_by_year:      Dict[str, Optional[np.ndarray]] = field(default_factory=dict)
    # MNT-S13.9: per-year scalar MNDWI mean for growth trend chart
    mndwi_mean_by_year: Dict[str, float] = field(default_factory=dict)


# ─────────────────────────────────────────────────────────────────────────────
# AWS STAC search (runs in executor — synchronous)
# ─────────────────────────────────────────────────────────────────────────────

def _search_aws_for_cogs(
    bbox: Tuple[float, float, float, float],
    start_date: str,
    end_date: str,
    max_cloud: float = MAX_CLOUD_COG,
) -> Optional[Dict]:
    """
    Search AWS Earth-search for the best (lowest cloud) Sentinel-2 L2A scene
    covering bbox between start_date and end_date.

    Returns the best STAC feature dict, or None if nothing found.
    Does NOT authenticate — AWS COGs are public.
    """
    try:
        resp = requests.post(
            AWS_STAC_URL,
            json={
                "collections": [AWS_COLLECTION],
                "bbox":        list(bbox),
                "datetime":    f"{start_date}T00:00:00Z/{end_date}T23:59:59Z",
                "limit":       5,
                "query":       {"eo:cloud_cover": {"lte": max_cloud}},
            },
            headers={"Content-Type": "application/json"},
            timeout=20,
        )
        if resp.status_code != 200:
            log.debug(f"[SEG] AWS STAC {resp.status_code}: {resp.text[:100]}")
            return None
        features = resp.json().get("features", [])
        if not features:
            # Relax cloud ceiling and retry once
            resp2 = requests.post(
                AWS_STAC_URL,
                json={
                    "collections": [AWS_COLLECTION],
                    "bbox":        list(bbox),
                    "datetime":    f"{start_date}T00:00:00Z/{end_date}T23:59:59Z",
                    "limit":       5,
                },
                headers={"Content-Type": "application/json"},
                timeout=15,
            )
            if resp2.status_code == 200:
                features = resp2.json().get("features", [])
        if not features:
            return None
        return min(features, key=lambda f: float(f.get("properties", {}).get("eo:cloud_cover", 99)))
    except Exception as ex:
        log.debug(f"[SEG] AWS STAC search error: {ex}")
        return None


# ─────────────────────────────────────────────────────────────────────────────
# COG band window read (runs in executor — synchronous)
# ─────────────────────────────────────────────────────────────────────────────

def _read_band(url: str, bbox_wgs84: Tuple[float, float, float, float]) -> Optional[np.ndarray]:
    """
    Read a single band COG from AWS S3, windowed to bbox_wgs84.
    Reprojects bbox from WGS84 to the raster's native CRS before windowing.
    Returns a float32 array of shape (OUT_PIXELS, OUT_PIXELS), or None on failure.
    """
    try:
        import rasterio
        from rasterio.windows import from_bounds
        from rasterio.enums import Resampling
        from rasterio.warp import transform_bounds

        with rasterio.open(url) as src:
            # Reproject bbox from WGS84 → raster CRS (usually UTM)
            bounds_native = transform_bounds("EPSG:4326", src.crs, *bbox_wgs84)
            win = from_bounds(*bounds_native, src.transform)

            # Sanity-check window is within raster bounds
            if win.width <= 0 or win.height <= 0:
                log.debug(f"[SEG] Zero-size window for {url[:60]}")
                return None

            arr = src.read(
                1,
                window=win,
                out_shape=(OUT_PIXELS, OUT_PIXELS),
                resampling=Resampling.average,
            ).astype(np.float32)
            return arr
    except Exception as ex:
        log.debug(f"[SEG] COG read failed ({url[:50]}): {ex}")
        return None


def _read_patch_bands(
    feat: Dict,
    bbox_wgs84: Tuple[float, float, float, float],
) -> Tuple[Optional[np.ndarray], Optional[np.ndarray]]:
    """
    Read Green (B03) and SWIR16 (B11) bands for the given patch bbox.
    Returns (green_arr, swir_arr) — both float32, OUT_PIXELS×OUT_PIXELS.
    Either (or both) may be None if the read fails.
    """
    assets   = feat.get("assets", {})
    green_url = (assets.get("green") or {}).get("href", "")
    swir_url  = (assets.get("swir16") or {}).get("href", "")

    green = _read_band(green_url, bbox_wgs84) if green_url else None
    swir  = _read_band(swir_url, bbox_wgs84)  if swir_url  else None
    return green, swir


# ─────────────────────────────────────────────────────────────────────────────
# MNDWI computation + segmentation (pure numpy/scipy, in executor)
# ─────────────────────────────────────────────────────────────────────────────

def _compute_mndwi(green: np.ndarray, swir: np.ndarray) -> np.ndarray:
    """
    MNDWI = (Green − SWIR16) / (Green + SWIR16 + 1)
    Values in [-1, 1].
    Positive → moist / water. Negative → dry / bare / built.
    """
    denom  = green + swir + 1.0
    mndwi  = (green - swir) / np.where(denom == 0, 1.0, denom)
    return np.clip(mndwi, -1.0, 1.0)


def _segment_mndwi(
    mndwi: np.ndarray,
    green: np.ndarray,
    bbox_wgs84: Tuple[float, float, float, float],
    patch_id: int,
    year: int,
    cloud_cover: float,
) -> List[SegmentedZone]:
    """
    Threshold MNDWI → binary wet mask → connected components.
    Returns ALL components that pass size/fraction thresholds as individual
    SegmentedZone objects (sorted largest→smallest by area).
    Returns empty list if no valid signal found.

    Uses scipy.ndimage for connected component analysis.
    """
    try:
        from scipy import ndimage

        # ── Adaptive threshold: absolute OR relative anomaly ─────────────────
        # In arid Libya, MNDWI is typically -0.6 to -0.3 everywhere.
        # A pipe leak creates a local anomaly (+0.1 to +0.2 above surroundings).
        # Strategy: if patch mean is below 0, use relative anomaly detection.
        patch_mean = float(np.mean(mndwi))
        patch_std  = float(np.std(mndwi))

        if patch_mean < -0.05 and patch_std > 0.005:
            # Arid zone: detect relative anomalies above mean + N*std
            effective_thr = patch_mean + MNDWI_ARID_STD * patch_std
            # Cap: never go above 0.04 (absolute), use whichever is lower
            effective_thr = min(effective_thr, MNDWI_WET_THR)
        else:
            effective_thr = MNDWI_WET_THR

        wet_mask  = (mndwi > effective_thr).astype(np.uint8)
        dark_mask = (green <= DARK_DN_THR).astype(np.uint8)
        total_px  = OUT_PIXELS * OUT_PIXELS

        wet_fraction  = float(wet_mask.sum()) / total_px
        dark_fraction = float(dark_mask.sum()) / total_px

        if wet_fraction < MIN_WET_FRACTION:
            return []   # not enough wet signal in this patch/year

        # ── Connected Component Analysis — ALL components ──────────────────
        labeled, n_labels = ndimage.label(wet_mask)
        if n_labels == 0:
            return []

        sizes = ndimage.sum(wet_mask, labeled, range(1, n_labels + 1))
        # Sort labels by size descending (largest component first)
        sorted_indices = np.argsort(np.array(sizes))[::-1]

        # ── Convert pixel extent to WGS84 coords ────────────────────────────
        min_lon, min_lat, max_lon, max_lat = bbox_wgs84
        lon_range = max_lon - min_lon
        lat_range = max_lat - min_lat

        def px_to_lon(col: float) -> float:
            return min_lon + (col / OUT_PIXELS) * lon_range

        def px_to_lat(row: float) -> float:
            return max_lat - (row / OUT_PIXELS) * lat_range

        lat_c   = (min_lat + max_lat) / 2.0
        m_per_deg_lon = 111320.0 * math.cos(math.radians(lat_c))
        m_per_deg_lat = 111000.0
        patch_area_m2 = ((max_lon - min_lon) * m_per_deg_lon *
                         (max_lat - min_lat) * m_per_deg_lat)

        all_zones: List[SegmentedZone] = []

        for arr_idx in sorted_indices:
            label_id   = int(arr_idx) + 1   # 1-based label
            cc_size    = int(sizes[arr_idx])
            cc_fraction = cc_size / total_px

            if cc_fraction < MIN_CC_FRACTION:
                continue  # too small — skip (noise)

            cc_mask = (labeled == label_id)
            rows    = np.where(cc_mask.any(axis=1))[0]
            cols    = np.where(cc_mask.any(axis=0))[0]
            if len(rows) == 0 or len(cols) == 0:
                continue

            row_min, row_max = int(rows[0]), int(rows[-1])

            # Build row-profile polygon: actual shape of wet zone
            left_edge: list = []
            right_edge: list = []
            for row_i in range(row_min, row_max + 1):
                row_cols = np.where(cc_mask[row_i, :])[0]
                if len(row_cols) == 0:
                    continue
                c_min_r = int(row_cols[0])
                c_max_r = int(row_cols[-1])
                lat_y = px_to_lat(row_i + 0.5)
                left_edge.append([round(px_to_lon(c_min_r), 7), round(lat_y, 7)])
                right_edge.append([round(px_to_lon(c_max_r + 1), 7), round(lat_y, 7)])

            if not left_edge:
                continue

            polygon = left_edge + right_edge[::-1] + [left_edge[0]]
            deduped: list = [polygon[0]]
            for pt in polygon[1:]:
                if pt != deduped[-1]:
                    deduped.append(pt)
            polygon = deduped if deduped[-1] == deduped[0] else deduped + [deduped[0]]

            poly_lons = [p[0] for p in polygon]
            poly_lats = [p[1] for p in polygon]
            center_lon = (min(poly_lons) + max(poly_lons)) / 2.0
            center_lat = (min(poly_lats) + max(poly_lats)) / 2.0

            pixel_area_m2 = float(cc_fraction * patch_area_m2)

            mndwi_in_zone = mndwi[cc_mask]
            mndwi_mean    = float(np.mean(mndwi_in_zone))

            if cloud_cover < 5 and wet_fraction > 0.05 and cc_fraction > 0.03:
                confidence = "optical-high"
            elif cloud_cover < 15 and wet_fraction > 0.03:
                confidence = "optical-medium"
            else:
                confidence = "optical-low"

            all_zones.append(SegmentedZone(
                zone_id          = f"seg-p{patch_id}-y{year}-c{label_id}-{uuid.uuid4().hex[:4]}",
                patch_id         = patch_id,
                year             = year,
                geometry_polygon = polygon,
                center_lon       = round(center_lon, 7),
                center_lat       = round(center_lat, 7),
                mndwi_mean       = round(mndwi_mean, 4),
                wet_fraction     = round(wet_fraction, 4),
                dark_fraction    = round(dark_fraction, 4),
                pixel_area_m2    = round(pixel_area_m2, 1),
                confidence       = confidence,
            ))

        return all_zones

    except Exception as ex:
        log.debug(f"[SEG] Segmentation error P{patch_id} Y{year}: {ex}")
        return []


# ─────────────────────────────────────────────────────────────────────────────
# Per-epoch optical segmentation (sync — runs in executor)
# ─────────────────────────────────────────────────────────────────────────────

def _segment_epoch_sync(
    patch_id:   int,
    bbox:       Tuple[float, float, float, float],
    year:       int,
    start_date: str,
    end_date:   str,
) -> List[SegmentedZone]:
    """
    Full synchronous pipeline for one patch + one year:
      1. AWS STAC search
      2. Green + SWIR16 COG window read
      3. MNDWI computation + segmentation (ALL components)
    Returns List[SegmentedZone] — may be empty, one, or many zones.
    """
    feat = _search_aws_for_cogs(bbox, start_date, end_date)
    if feat is None:
        log.warning(f"[SEG] No AWS scene P{patch_id} Y{year}")
        return []

    cloud = float((feat.get("properties") or {}).get("eo:cloud_cover", 99))
    green, swir = _read_patch_bands(feat, bbox)

    if green is None or swir is None:
        log.warning(f"[SEG] Band read failed P{patch_id} Y{year}")
        return []

    mndwi = _compute_mndwi(green, swir)
    zones = _segment_mndwi(mndwi, green, bbox, patch_id, year, cloud)
    # MNT-S13.8: attach raw MNDWI array to each zone for intelligence engine
    for z in zones:
        z.mndwi_array = mndwi
    log.info(f"[SEG] P{patch_id} Y{year} → {len(zones)} zone(s) found")
    return zones

# ─────────────────────────────────────────────────────────────────────────────
# Temporal trend classifier (same logic as leak_candidate_engine, but
# based on actual wet_fraction values across epochs rather than SCL stats)
# ─────────────────────────────────────────────────────────────────────────────

def _classify_optical_trend(
    wet_by_year: Dict[int, float],   # year (int or str) → wet_fraction
    all_years:   List[int],          # all queried years (int or str)
) -> str:
    """
    Classify the temporal behaviour of the optical wet_fraction signal.

    "new"       — wet signal absent early, appears only in most recent 1-2 years
    "expanding" — wet_fraction monotonically increases over time
    "stable"    — wet signal present consistently since first detection
    "seasonal"  — signal alternates present/absent between consecutive years
    "unknown"   — fewer than 2 years with valid data
    """
    # Normalise keys to int for arithmetic comparisons
    wet_by_year_int: Dict[int, float] = {int(k): v for k, v in wet_by_year.items()}
    all_years_int: List[int] = sorted(int(y) for y in all_years)

    if len(wet_by_year_int) < 2:
        return "unknown"

    last_year    = all_years_int[-1]
    anom_years   = sorted(wet_by_year_int.keys())
    absent_years = [y for y in all_years_int if y not in wet_by_year_int]

    # "new" — only appears in last 2 years and absent for ≥ 2 early years
    recent_threshold = last_year - 1
    early_absent = [y for y in absent_years if y < recent_threshold]
    recent_anom  = [y for y in anom_years if y >= recent_threshold]
    early_anom   = [y for y in anom_years if y < recent_threshold]
    if recent_anom and not early_anom and len(early_absent) >= 2:
        return "new"

    # "expanding" — wet_fraction monotonically increases
    if len(anom_years) >= 2:
        fracs = [wet_by_year_int[y] for y in anom_years]
        if all(fracs[i] <= fracs[i + 1] for i in range(len(fracs) - 1)):
            return "expanding"

    # "seasonal" — alternates between present and absent
    flags = [(y in wet_by_year_int) for y in all_years_int]
    transitions = sum(1 for i in range(1, len(flags)) if flags[i] != flags[i - 1])
    if transitions >= max(2, len(all_years_int) // 2):
        return "seasonal"

    # "stable" — present majority of the time
    if len(anom_years) >= max(2, int(0.6 * len(all_years_int))):
        return "stable"

    return "unknown"


# ─────────────────────────────────────────────────────────────────────────────
# Public entry point
# ─────────────────────────────────────────────────────────────────────────────

async def run_optical_segmentation(
    patch_id:     int,
    bbox:         Tuple[float, float, float, float],
    epoch_windows: Dict[int, Tuple[str, str]],   # year → (start_date, end_date)
    loop=None,
    executor=None,
) -> PatchOpticalSummary:
    """
    Run optical segmentation for one patch across all epoch years.

    Processes each year concurrently (asyncio.gather over executor tasks).
    Returns PatchOpticalSummary with all usable segments and trend classification.

    Args:
        patch_id:      PatchWindow.patch_id
        bbox:          (min_lon, min_lat, max_lon, max_lat) WGS84
        epoch_windows: {year: (start_date, end_date)} from plan_analysis
        loop:          asyncio event loop (for run_in_executor)
        executor:      optional ThreadPoolExecutor
    """
    if loop is None:
        loop = asyncio.get_event_loop()

    sorted_years = sorted(epoch_windows.keys())

    # Concurrent per-year segmentation (each in executor = non-blocking)
    tasks = []
    for year in sorted_years:
        start_d, end_d = epoch_windows[year]
        task = loop.run_in_executor(
            executor,
            _segment_epoch_sync,
            patch_id, bbox, year, start_d, end_d,
        )
        tasks.append(task)

    results = await asyncio.gather(*tasks, return_exceptions=True)

    segments: List[SegmentedZone] = []
    wet_by_year: Dict[int, float] = {}
    mndwi_by_year: Dict[str, Optional[np.ndarray]] = {}

    mndwi_mean_by_year: Dict[str, float] = {}  # scalar per-year mean for growth chart
    for year, result in zip(sorted_years, results):
        if isinstance(result, Exception):
            log.debug(f"[SEG] P{patch_id} Y{year} exception: {result}")
            mndwi_by_year[str(year)] = None
            continue
        # result is now List[SegmentedZone] — extend with ALL zones found
        if result:
            segments.extend(result)
            # Track wet signal using the best (largest MNDWI) zone of this year
            best_yr = max(result, key=lambda z: z.mndwi_mean)
            wet_by_year[year] = best_yr.wet_fraction
            mndwi_by_year[str(year)] = best_yr.mndwi_array
            mndwi_mean_by_year[str(year)] = round(float(best_yr.mndwi_mean), 4)
        else:
            mndwi_by_year[str(year)] = None

    # ── Temporal traceback ────────────────────────────────────────────────────
    trend = _classify_optical_trend(wet_by_year, sorted_years)
    wet_years = sorted(wet_by_year.keys())

    # ── Best polygon = highest MNDWI mean segment ────────────────────────────
    best_seg = max(segments, key=lambda s: s.mndwi_mean) if segments else None
    best_polygon: List[List[float]] = []
    best_mndwi = 0.0

    if best_seg:
        best_polygon = best_seg.geometry_polygon
        best_mndwi   = best_seg.mndwi_mean

    return PatchOpticalSummary(
        patch_id       = patch_id,
        segments       = segments,
        best_mndwi     = round(best_mndwi, 4),
        first_wet_year = wet_years[0]  if wet_years else None,
        last_wet_year  = wet_years[-1] if wet_years else None,
        wet_years      = wet_years,
        trend          = trend,
        best_polygon   = best_polygon,
        error_note          = "" if segments else "No optical signal found in any epoch",
        mndwi_by_year       = mndwi_by_year,
        mndwi_mean_by_year  = mndwi_mean_by_year,
    )
