"""
SAT-1: Satellite Corridor Intelligence Engine
Phase SAT-1 — Controlled, grounded, corridor-based change detection.

Sources:
  - Copernicus STAC API (Sentinel-2 L2A) — public search, no auth required
  - Statistics from SCL (Scene Classification Layer) embedded in STAC item properties
    Fields: vegetation, not_vegetated, water, dark_area, cloud_shadow, nodata, etc.

Approach:
  1. Extract corridor bounding box from line coords + buffer
  2. Search STAC for best image per epoch year (lowest cloud cover)
  3. Compare SCL statistics across epochs — 100% grounded, no ML
  4. Detect change zones from rule-based delta analysis
  5. Return structured output contract

No ML. No hallucination. No large-scale area download.
Bounding-box queries only.
"""

from __future__ import annotations

import asyncio
import logging
import math
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import requests
from shapely.geometry import LineString, Point, box
from shapely.ops import transform
import pyproj

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Constants
# ─────────────────────────────────────────────────────────────────────────────

STAC_SEARCH_URL = "https://catalogue.dataspace.copernicus.eu/stac/search"
STAC_COLLECTION  = "sentinel-2-l2a"

# Minimum cloud cover threshold to consider an image usable
MAX_USABLE_CLOUD_COVER = 40.0   # %

# Change detection thresholds (rule-based, explainable)
VEGETATION_LOSS_THRESHOLD    = 5.0   # % point drop in vegetation class
WATER_EXPANSION_THRESHOLD    = 3.0   # % point rise in water class
GROUND_DISTURBANCE_THRESHOLD = 8.0   # % point shift in not_vegetated class

# Confidence grading from image quality
CONFIDENCE_HIGH_CLOUD_MAX   = 5.0    # nodata < 15% AND cloud < this → HIGH
CONFIDENCE_MEDIUM_CLOUD_MAX = 20.0   # → MEDIUM

# Epoch windows used for historical snapshot scan
EPOCH_WINDOWS = {
    "2015": ("2015-01-01", "2015-12-31"),
    "2018": ("2018-01-01", "2018-12-31"),
    "2021": ("2021-01-01", "2021-12-31"),
    "2024": ("2024-01-01", "2024-12-31"),
}

# ─────────────────────────────────────────────────────────────────────────────
# Data structures
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class SatelliteEpoch:
    """Best STAC image for one time window."""
    year:        str
    image_id:    str
    date:        str
    cloud_cover: float
    statistics:  Dict[str, float]   # from SCL: vegetation, not_vegetated, water, …
    bbox:        Tuple[float, float, float, float]  # lon_min, lat_min, lon_max, lat_max
    confidence:  str = "medium"     # high / medium / low

    @property
    def vegetation(self) -> float:
        return self.statistics.get("vegetation", 0.0)

    @property
    def not_vegetated(self) -> float:
        return self.statistics.get("not_vegetated", 0.0)

    @property
    def water(self) -> float:
        return self.statistics.get("water", 0.0)

    @property
    def nodata_pct(self) -> float:
        return self.statistics.get("nodata", 0.0)

    def to_dict(self) -> Dict:
        return {
            "year":        self.year,
            "image_id":    self.image_id,
            "date":        self.date,
            "cloud_cover": round(self.cloud_cover, 2),
            "confidence":  self.confidence,
            "statistics":  {k: round(v, 2) for k, v in self.statistics.items()},
        }


@dataclass
class CorridorChange:
    """A detected change between two epochs."""
    epoch_from:  str
    epoch_to:    str
    change_type: str          # vegetation_loss | water_expansion | ground_disturbance | no_significant_change
    magnitude:   float        # delta percentage points
    confidence:  str          # high | medium | low
    basis:       List[str]    # human-readable evidence strings

    def to_dict(self) -> Dict:
        return {
            "epoch_from":  self.epoch_from,
            "epoch_to":    self.epoch_to,
            "change_type": self.change_type,
            "magnitude":   round(self.magnitude, 2),
            "confidence":  self.confidence,
            "basis":       self.basis,
        }


# ─────────────────────────────────────────────────────────────────────────────
# Corridor geometry helpers
# ─────────────────────────────────────────────────────────────────────────────

def extract_corridor_bbox(
    coords: List[Tuple[float, float]],
    buffer_m: float = 50.0,
) -> Tuple[float, float, float, float]:
    """
    Given a list of (lon, lat) pairs and a buffer in metres, return
    (lon_min, lat_min, lon_max, lat_max) bounding box of the buffered corridor.

    Uses pyproj for accurate metric projection and shapely for geometry.
    """
    if not coords:
        raise ValueError("coords list is empty")

    # Estimate centre for projection
    centre_lon = sum(c[0] for c in coords) / len(coords)
    centre_lat = sum(c[1] for c in coords) / len(coords)

    # Use local Azimuthal Equidistant projection for accurate metric buffering
    aeqd = pyproj.CRS(
        proj="aeqd", lat_0=centre_lat, lon_0=centre_lon, datum="WGS84", units="m"
    )
    wgs84 = pyproj.CRS("EPSG:4326")

    to_local  = pyproj.Transformer.from_crs(wgs84, aeqd, always_xy=True).transform
    to_wgs84  = pyproj.Transformer.from_crs(aeqd, wgs84, always_xy=True).transform

    if len(coords) == 1:
        geom = Point(coords[0])
    else:
        geom = LineString(coords)

    local_geom    = transform(to_local, geom)
    buffered      = local_geom.buffer(buffer_m)
    world_buffered = transform(to_wgs84, buffered)

    minx, miny, maxx, maxy = world_buffered.bounds
    return (
        round(minx, 6), round(miny, 6),
        round(maxx, 6), round(maxy, 6),
    )


def bbox_centre(bbox: Tuple[float, float, float, float]) -> Tuple[float, float]:
    """Return (lat, lon) centre of bbox."""
    lon_min, lat_min, lon_max, lat_max = bbox
    return ((lat_min + lat_max) / 2, (lon_min + lon_max) / 2)


def bbox_area_km2(bbox: Tuple[float, float, float, float]) -> float:
    """Approximate area of bbox in km²."""
    lon_min, lat_min, lon_max, lat_max = bbox
    lat_c = (lat_min + lat_max) / 2
    km_per_deg_lat = 111.32
    km_per_deg_lon = 111.32 * math.cos(math.radians(lat_c))
    return (lon_max - lon_min) * km_per_deg_lon * (lat_max - lat_min) * km_per_deg_lat


# ─────────────────────────────────────────────────────────────────────────────
# STAC access helpers (synchronous, run in executor)
# ─────────────────────────────────────────────────────────────────────────────

def _stac_search(
    bbox: Tuple[float, float, float, float],
    start_date: str,
    end_date: str,
    max_cloud: float = MAX_USABLE_CLOUD_COVER,
    limit: int = 10,
) -> List[Dict]:
    """
    Query Copernicus STAC (public endpoint, no auth) for Sentinel-2 L2A items.
    Returns list of STAC feature dicts sorted by cloud cover ascending.
    """
    query = {
        "collections": [STAC_COLLECTION],
        "bbox":        list(bbox),
        "datetime":    f"{start_date}T00:00:00Z/{end_date}T23:59:59Z",
        "limit":       limit,
        "query": {
            "eo:cloud_cover": {"lte": max_cloud}
        },
    }
    try:
        resp = requests.post(
            STAC_SEARCH_URL,
            json=query,
            headers={"Content-Type": "application/json"},
            timeout=20,
        )
        if resp.status_code != 200:
            logger.warning(f"[STAC] {resp.status_code} for {start_date}–{end_date}: {resp.text[:120]}")
            return []
        features = resp.json().get("features", [])
        # Sort by cloud cover
        features.sort(key=lambda f: f.get("properties", {}).get("eo:cloud_cover", 99))
        return features
    except Exception as e:
        logger.warning(f"[STAC] search error: {e}")
        return []


def _parse_stac_item(feature: Dict, year: str, bbox: Tuple) -> Optional[SatelliteEpoch]:
    """Extract SatelliteEpoch from a STAC feature dict."""
    props      = feature.get("properties", {})
    stats_raw  = props.get("statistics", {})
    cloud      = float(props.get("eo:cloud_cover", 99.0))
    date_str   = props.get("datetime", "")[:10]
    image_id   = feature.get("id", "unknown")

    if not stats_raw:
        return None

    # normalise statistics keys (Copernicus uses underscores)
    stats = {k.lower().replace(" ", "_"): float(v) for k, v in stats_raw.items()}

    # Grade confidence from image quality
    nodata_pct = stats.get("nodata", 0.0)
    if cloud <= CONFIDENCE_HIGH_CLOUD_MAX and nodata_pct < 15:
        confidence = "high"
    elif cloud <= CONFIDENCE_MEDIUM_CLOUD_MAX and nodata_pct < 30:
        confidence = "medium"
    else:
        confidence = "low"

    return SatelliteEpoch(
        year=year,
        image_id=image_id,
        date=date_str,
        cloud_cover=cloud,
        statistics=stats,
        bbox=bbox,
        confidence=confidence,
    )


# ─────────────────────────────────────────────────────────────────────────────
# Change detection engine (rule-based, no ML)
# ─────────────────────────────────────────────────────────────────────────────

def _grade_confidence(epoch_a: SatelliteEpoch, epoch_b: SatelliteEpoch) -> str:
    """Combine confidence grades of two epochs."""
    order = {"high": 2, "medium": 1, "low": 0}
    combined = min(order[epoch_a.confidence], order[epoch_b.confidence])
    return {2: "high", 1: "medium", 0: "low"}[combined]


def detect_change_between_epochs(
    epoch_a: SatelliteEpoch,
    epoch_b: SatelliteEpoch,
) -> CorridorChange:
    """
    Rule-based change detection between two epochs.
    Uses SCL class percentages only (no pixel access, no ML).

    Rules:
      R1  Vegetation drop > 5pp  → vegetation_loss
      R2  Water rise     > 3pp   → water_expansion
      R3  Not-vegetated shift > 8pp → ground_disturbance
      R4  All deltas small       → no_significant_change
    """
    delta_veg  = epoch_b.vegetation     - epoch_a.vegetation
    delta_wat  = epoch_b.water          - epoch_a.water
    delta_bare = epoch_b.not_vegetated  - epoch_a.not_vegetated

    confidence = _grade_confidence(epoch_a, epoch_b)
    basis: List[str] = [
        f"vegetation:     {epoch_a.vegetation:.1f}% → {epoch_b.vegetation:.1f}% (Δ{delta_veg:+.1f}pp)",
        f"not_vegetated:  {epoch_a.not_vegetated:.1f}% → {epoch_b.not_vegetated:.1f}% (Δ{delta_bare:+.1f}pp)",
        f"water:          {epoch_a.water:.1f}% → {epoch_b.water:.1f}% (Δ{delta_wat:+.1f}pp)",
        f"cloud_cover:    {epoch_a.cloud_cover:.1f}% ({epoch_a.year}) / {epoch_b.cloud_cover:.1f}% ({epoch_b.year})",
        f"source:         Sentinel-2 L2A SCL statistics (grounded)",
    ]

    # R1 — vegetation loss dominates
    if delta_veg <= -VEGETATION_LOSS_THRESHOLD:
        return CorridorChange(
            epoch_from=epoch_a.year,
            epoch_to=epoch_b.year,
            change_type="vegetation_loss",
            magnitude=abs(delta_veg),
            confidence=confidence,
            basis=basis,
        )
    # R2 — water expansion
    if delta_wat >= WATER_EXPANSION_THRESHOLD:
        return CorridorChange(
            epoch_from=epoch_a.year,
            epoch_to=epoch_b.year,
            change_type="water_expansion",
            magnitude=abs(delta_wat),
            confidence=confidence,
            basis=basis,
        )
    # R3 — ground disturbance (bare soil increase)
    if delta_bare >= GROUND_DISTURBANCE_THRESHOLD:
        return CorridorChange(
            epoch_from=epoch_a.year,
            epoch_to=epoch_b.year,
            change_type="ground_disturbance",
            magnitude=abs(delta_bare),
            confidence=confidence,
            basis=basis,
        )
    # R4 — no significant change
    return CorridorChange(
        epoch_from=epoch_a.year,
        epoch_to=epoch_b.year,
        change_type="no_significant_change",
        magnitude=max(abs(delta_veg), abs(delta_wat), abs(delta_bare)),
        confidence=confidence,
        basis=basis,
    )


# ─────────────────────────────────────────────────────────────────────────────
# Map actions builder
# ─────────────────────────────────────────────────────────────────────────────

def build_map_actions(
    bbox: Tuple[float, float, float, float],
    changes: List[CorridorChange],
    corridor_coords: List[Tuple[float, float]],
) -> List[Dict]:
    """Build GIS map_actions for the frontend map."""
    actions: List[Dict] = []
    lat, lon = bbox_centre(bbox)

    # Zoom to corridor
    actions.append({
        "action":    "zoom_to",
        "type":      "corridor",
        "lat":       lat,
        "lon":       lon,
        "zoom":      13,
        "label":     "منطقة تحليل الممر",
    })

    # Highlight bbox
    actions.append({
        "action":    "highlight_bbox",
        "type":      "satellite_corridor",
        "bbox":      list(bbox),
        "color":     "#f59e0b",
        "label":     "نطاق تحليل القمر الاصطناعي",
    })

    # Per-change overlay
    has_real_change = any(c.change_type != "no_significant_change" for c in changes)
    if has_real_change:
        for ch in changes:
            if ch.change_type == "no_significant_change":
                continue
            color_map = {
                "vegetation_loss":    "#ef4444",   # red
                "water_expansion":    "#3b82f6",   # blue
                "ground_disturbance": "#f97316",   # orange
            }
            actions.append({
                "action":      "highlight_change_zone",
                "type":        ch.change_type,
                "lat":         lat,
                "lon":         lon,
                "confidence":  ch.confidence,
                "year_range":  f"{ch.epoch_from}–{ch.epoch_to}",
                "color":       color_map.get(ch.change_type, "#94a3b8"),
                "label":       f"تغيير: {ch.change_type.replace('_', ' ')} ({ch.confidence})",
            })

    return actions


# ─────────────────────────────────────────────────────────────────────────────
# Main engine
# ─────────────────────────────────────────────────────────────────────────────

class SatelliteCorridorEngine:
    """
    SAT-1: Grounded, corridor-based, historical change detection.
    All data from Copernicus Sentinel-2 STAC metadata (SCL statistics).
    No ML. No downloads > 20KB. No hallucination.
    """

    def __init__(self, db_pool=None):
        self.db_pool = db_pool

    # ── Public API ──────────────────────────────────────────────────────────

    async def analyze_corridor(
        self,
        *,
        coords:     Optional[List[Tuple[float, float]]] = None,
        bbox:       Optional[Tuple[float, float, float, float]] = None,
        buffer_m:   float = 50.0,
        years:      Optional[List[str]] = None,
        tenant_id:  Optional[str] = None,
        project_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Main entry point.

        Args:
            coords:     list of (lon, lat) defining the corridor path
            bbox:       pre-computed bbox (if no coords)
            buffer_m:   corridor buffer in metres (default 50m)
            years:      list of epoch years to compare (default: 2015/2018/2021/2024)
            tenant_id:  for caching
            project_id: for caching

        Returns:
            Full output contract (see TASK 5)
        """
        t0 = time.monotonic()

        # ── 1. Resolve bbox ──────────────────────────────────────────────
        if bbox is None:
            if not coords:
                return self._error("يجب تحديد مسار الممر أو نطاق بحث")
            try:
                bbox = extract_corridor_bbox(coords, buffer_m)
            except Exception as e:
                return self._error(f"فشل استخراج نطاق الممر: {e}")
        else:
            coords = coords or [
                (bbox[0], bbox[1]),
                (bbox[2], bbox[3]),
            ]

        area_km2 = bbox_area_km2(bbox)
        if area_km2 > 500:
            return self._error(
                f"نطاق البحث كبير جداً ({area_km2:.0f} km²). الحد الأقصى 500 km²."
            )

        logger.info(f"[SAT-1] bbox={bbox} area={area_km2:.2f}km² buffer={buffer_m}m")

        # ── 2. Select epoch years ────────────────────────────────────────
        year_list = years or list(EPOCH_WINDOWS.keys())
        windows   = {y: EPOCH_WINDOWS[y] for y in year_list if y in EPOCH_WINDOWS}
        if not windows:
            return self._error("لم يتم تحديد سنوات صالحة للتحليل")

        # ── 3. Fetch best image per epoch (async wrapper over sync STAC) ─
        epochs: List[SatelliteEpoch] = []
        epoch_errors: List[str] = []

        loop = asyncio.get_event_loop()
        for year, (start, end) in sorted(windows.items()):
            try:
                features = await loop.run_in_executor(
                    None, _stac_search, bbox, start, end
                )
                if not features:
                    epoch_errors.append(f"{year}: لا توجد صور متاحة بتغطية سحابية < {MAX_USABLE_CLOUD_COVER}%")
                    logger.info(f"[SAT-1] {year}: no usable images")
                    continue
                epoch = _parse_stac_item(features[0], year, bbox)
                if epoch:
                    epochs.append(epoch)
                    logger.info(
                        f"[SAT-1] {year}: {epoch.date} cloud={epoch.cloud_cover:.1f}% "
                        f"conf={epoch.confidence} veg={epoch.vegetation:.1f}%"
                    )
            except Exception as e:
                epoch_errors.append(f"{year}: {e}")
                logger.warning(f"[SAT-1] epoch error {year}: {e}")

        if len(epochs) < 2:
            return self._no_data(
                bbox, epoch_errors,
                f"البيانات المتاحة غير كافية للمقارنة (وجدنا {len(epochs)} من {len(windows)} حقبة مطلوبة)"
            )

        # ── 4. Change detection (rule-based) ────────────────────────────
        changes: List[CorridorChange] = []
        for i in range(len(epochs) - 1):
            ch = detect_change_between_epochs(epochs[i], epochs[i + 1])
            changes.append(ch)

        # ── 5. Build zones list ──────────────────────────────────────────
        lat, lon = bbox_centre(bbox)
        zones = []
        for ch in changes:
            if ch.change_type != "no_significant_change":
                zones.append({
                    "lat":        round(lat, 6),
                    "lon":        round(lon, 6),
                    "confidence": ch.confidence,
                    "year_range": f"{ch.epoch_from}–{ch.epoch_to}",
                    "change_type": ch.change_type,
                    "magnitude":  round(ch.magnitude, 2),
                })

        changes_detected = len(zones) > 0

        # ── 6. Collect basis ─────────────────────────────────────────────
        basis: List[str] = [
            f"مصدر البيانات: Sentinel-2 L2A (Copernicus STAC)",
            f"نطاق التحليل: {area_km2:.2f} km² — bbox {bbox}",
            f"عدد الحقب المحللة: {len(epochs)} من {len(windows)} مطلوبة",
        ]
        for e in epochs:
            basis.append(
                f"حقبة {e.year}: {e.date} — سحب {e.cloud_cover:.1f}% — "
                f"غطاء نباتي {e.vegetation:.1f}% — أرض عارية {e.not_vegetated:.1f}%"
            )
        for ch in changes:
            basis.extend(ch.basis)

        # ── 7. Map actions ───────────────────────────────────────────────
        map_actions = build_map_actions(bbox, changes, coords)

        elapsed_ms = round((time.monotonic() - t0) * 1000)

        return {
            "success": True,
            "grounded": True,
            "source": "Sentinel-2 L2A via Copernicus STAC",
            "satellite_analysis": {
                "changes_detected": changes_detected,
                "zones": zones,
                "basis": basis,
                "grounded": True,
                "epochs_available": [e.to_dict() for e in epochs],
                "epochs_missing":   epoch_errors,
                "changes": [c.to_dict() for c in changes],
                "corridor_area_km2": round(area_km2, 3),
                "corridor_bbox": list(bbox),
                "buffer_m": buffer_m,
            },
            "map_actions": map_actions,
            "data": {
                "changes_detected": changes_detected,
                "zone_count":       len(zones),
                "epochs_analyzed":  len(epochs),
            },
            "metadata": {
                "method":         "SCL_statistics_rule_based",
                "ml_used":        False,
                "grounded":       True,
                "elapsed_ms":     elapsed_ms,
            },
        }

    # ── Private helpers ──────────────────────────────────────────────────────

    @staticmethod
    def _error(msg: str) -> Dict:
        return {
            "success": False,
            "grounded": True,
            "source": "satellite_corridor_engine",
            "satellite_analysis": None,
            "map_actions": [],
            "data": {},
            "error": msg,
            "metadata": {"error": msg},
        }

    @staticmethod
    def _no_data(bbox, epoch_errors, reason: str) -> Dict:
        return {
            "success": True,
            "grounded": True,
            "source": "Sentinel-2 L2A via Copernicus STAC",
            "no_data": True,
            "satellite_analysis": {
                "changes_detected": False,
                "zones": [],
                "basis": [reason] + epoch_errors,
                "grounded": True,
                "epochs_available": [],
                "epochs_missing": epoch_errors,
                "changes": [],
                "corridor_bbox": list(bbox),
            },
            "map_actions": [{
                "action": "zoom_to",
                "type":   "corridor",
                "lat":    (bbox[1] + bbox[3]) / 2,
                "lon":    (bbox[0] + bbox[2]) / 2,
                "zoom":   12,
                "label":  "منطقة التحليل (بيانات محدودة)",
            }],
            "data": {"changes_detected": False, "zone_count": 0},
            "metadata": {"reason": reason},
        }


# ─────────────────────────────────────────────────────────────────────────────
# Module-level singleton
# ─────────────────────────────────────────────────────────────────────────────

_engine_instance: Optional[SatelliteCorridorEngine] = None


def get_satellite_corridor_engine(db_pool=None) -> SatelliteCorridorEngine:
    global _engine_instance
    if _engine_instance is None:
        _engine_instance = SatelliteCorridorEngine(db_pool)
    elif db_pool and _engine_instance.db_pool is None:
        _engine_instance.db_pool = db_pool
    return _engine_instance
