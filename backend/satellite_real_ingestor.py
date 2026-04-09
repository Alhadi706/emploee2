"""
Satellite Real Scene Ingestor — Phase S1.5
==========================================
Fetches real Sentinel-2 L2A scenes from Earth Search (AWS COG public dataset)
and ingests them into the PostGIS database without temporary files.

Data flow (fully in-memory, no disk fragility):
  STAC search (Earth Search) → COG windowed HTTP read (rasterio) →
  numpy array → ST_MakeEmptyRaster + ST_SetValues (PostGIS) →
  sentinel2_scenes + raster_tiles

Source: Element84 Earth Search v1 (https://earth-search.aws.element84.com/v1)
        Sentinel-2 L2A COG stored on AWS S3 (public, no auth required)

Key design rule: simulated=True/False distinguishes legacy simulated tiles
from real ingested data at BOTH the scene and tile level.
"""

import json
import logging
import math
import os
import time
from datetime import datetime
from typing import Optional

import numpy as np
import psycopg2
import psycopg2.extras
import requests

logger = logging.getLogger(__name__)

EARTH_SEARCH_URL = "https://earth-search.aws.element84.com/v1"
SCALE_FACTOR = 0.0001  # Sentinel-2 L2A standard: uint16 × 0.0001 = reflectance

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5433")),
    "database": os.getenv("DB_NAME", "digital_employees"),
    "user": os.getenv("DB_USER", "digital"),
    "password": os.getenv("DB_PASSWORD", "DigitalPass2026!"),
}

# Default AOI: Tripoli T33SUS region (verified to have data)
DEFAULT_AOI = (12.9, 32.6, 13.5, 33.1)  # (min_lon, min_lat, max_lon, max_lat) WGS84

# Band mapping: STAC asset name → Sentinel-2 band label
BAND_ASSET_MAP = {
    "red":   "B04",
    "nir":   "B08",
    "green": "B03",
    "blue":  "B02",
}


# ──────────────────────────────────────────────────────────────────
class RealSceneIngestor:
    """
    Ingests real Sentinel-2 L2A scenes from Earth Search / AWS COG.

    No temporary files. All band data is read via rasterio's
    virtual /vsicurl/ HTTP driver and inserted using PostGIS
    ST_MakeEmptyRaster + ST_SetValues (bypasses ST_FromGDALRaster).
    """

    READ_SIZE = 300  # pixels per side in ingested window

    def __init__(self):
        self._check_rasterio()

    def _check_rasterio(self):
        """Verify rasterio is available (system path)."""
        import sys
        for p in ["/usr/lib/python3/dist-packages",
                  "/home/alhadi/.local/lib/python3.12/site-packages"]:
            if p not in sys.path:
                sys.path.insert(0, p)
        import rasterio  # will raise ImportError if not available
        self._rasterio = rasterio

    def _get_conn(self):
        return psycopg2.connect(**DB_CONFIG)

    # ── STAC search ───────────────────────────────────────────────

    def search_scenes(
        self,
        bbox: tuple = DEFAULT_AOI,
        date_from: str = "2024-10-01",
        date_to: str = "2025-03-31",
        max_cloud: float = 15.0,
        limit: int = 10,
    ) -> list:
        """
        Search Earth Search STAC for Sentinel-2 L2A scenes.
        Returns list of STAC item dicts, sorted by cloud cover ascending.
        No authentication required (public dataset).
        """
        payload = {
            "collections": ["sentinel-2-l2a"],
            "bbox": list(bbox),
            "datetime": f"{date_from}T00:00:00Z/{date_to}T23:59:59Z",
            "query": {"eo:cloud_cover": {"lte": max_cloud}},
            "limit": limit,
        }
        try:
            resp = requests.post(
                f"{EARTH_SEARCH_URL}/search",
                json=payload,
                timeout=20,
            )
            resp.raise_for_status()
            features = resp.json().get("features", [])
            # Sort by cloud cover ascending
            features.sort(key=lambda f: f.get("properties", {}).get("eo:cloud_cover", 100))
            return features
        except Exception as exc:
            logger.error("Earth Search search failed: %s", exc)
            return []

    # ── COG windowed read ─────────────────────────────────────────

    def _read_cog_band(
        self,
        url: str,
        aoi_wgs84: tuple,
        read_size: int = 300,
    ) -> Optional[np.ndarray]:
        """
        Read a windowed region from a Cloud Optimized GeoTIFF via HTTP.
        Returns raw uint16 numpy array (NOT scaled). Returns None on failure.

        No temp files — uses GDAL /vsicurl/ HTTP driver.
        """
        import rasterio
        from rasterio.crs import CRS
        from rasterio.warp import transform_bounds
        from rasterio.windows import from_bounds

        try:
            with rasterio.open(url) as src:
                # Convert AOI from WGS84 to native CRS (may be UTM)
                aoi_native = transform_bounds(
                    CRS.from_epsg(4326), src.crs, *aoi_wgs84
                )
                # Clip to raster bounds (prevents out-of-range errors)
                left   = max(aoi_native[0], src.bounds.left)
                bottom = max(aoi_native[1], src.bounds.bottom)
                right  = min(aoi_native[2], src.bounds.right)
                top    = min(aoi_native[3], src.bounds.top)

                if left >= right or bottom >= top:
                    logger.warning("AOI %s does not intersect raster %s", aoi_wgs84, url)
                    return None

                window = from_bounds(left, bottom, right, top, src.transform)
                data = src.read(
                    1,
                    window=window,
                    out_shape=(read_size, read_size),
                    resampling=rasterio.enums.Resampling.bilinear,
                )
                return data

        except Exception as exc:
            logger.error("COG read failed for %s: %s", url, exc)
            return None

    # ── PostGIS raster insert ─────────────────────────────────────

    def _insert_raster_tile(
        self,
        cur,
        scene_id: str,
        band_name: str,
        array_2d: np.ndarray,
        bbox_wgs84: tuple,
        acq_date,
        metadata: dict,
    ) -> Optional[int]:
        """
        Insert a numpy array as a PostGIS raster tile using
        ST_MakeEmptyRaster + ST_AddBand + ST_SetValues.

        CRS is stored as EPSG:4326. The bbox_wgs84 tuple defines the
        geotransform. Pixel values are stored as 32-bit float (reflectance-scaled).
        """
        h, w = array_2d.shape
        left, bottom, right, top = bbox_wgs84
        scalex = (right - left) / w
        scaley = -(top - bottom) / h  # negative (top-to-bottom)

        # Scale to reflectance before storage (stored as 32BF, already in reflectance units)
        # _load_band detects 32BF and uses scale=1.0, so no double-scaling
        scaled = (array_2d.astype(np.float32) * SCALE_FACTOR).tolist()

        cur.execute(
            """
            INSERT INTO satellite_data.raster_tiles
                (scene_id, band_name, rast, tile_index, acquisition_date, metadata, is_simulated)
            VALUES (
                %s, %s,
                ST_SetValues(
                    ST_AddBand(
                        ST_MakeEmptyRaster(%s, %s, %s, %s, %s, %s, 0, 0, 4326),
                        1, '32BF', 0, 0
                    ),
                    1, 1, 1, %s::float[][]
                ),
                1, %s, %s, FALSE
            )
            ON CONFLICT (scene_id, band_name, tile_index) DO NOTHING
            RETURNING rid;
            """,
            (
                scene_id, band_name,
                w, h, left, top, scalex, scaley,
                scaled,
                acq_date,
                json.dumps(metadata),
            ),
        )
        row = cur.fetchone()
        return row[0] if row else None

    def _insert_scene_record(
        self,
        cur,
        item: dict,
        bands_ingested: list,
        bbox_wgs84: tuple,
    ) -> Optional[int]:
        """Insert scene metadata into sentinel2_scenes. Returns id or None."""
        props = item.get("properties", {})
        scene_id = item["id"]
        acq_date = props.get("datetime", "")[:10]
        cloud = float(props.get("eo:cloud_cover", 0))
        left, bottom, right, top = bbox_wgs84

        # Build bbox polygon WKT
        bbox_wkt = (
            f"SRID=4326;POLYGON(({left} {bottom},{right} {bottom},"
            f"{right} {top},{left} {top},{left} {bottom}))"
        )

        metadata = {
            "tile_id": item.get("id", ""),
            "platform": props.get("platform", ""),
            "constellation": props.get("constellation", "sentinel-2"),
            "processing_baseline": props.get("s2:processing_baseline", ""),
            "source": "earth-search-aws",
            "ingest_timestamp": datetime.utcnow().isoformat(),
        }

        cur.execute(
            """
            INSERT INTO satellite_data.sentinel2_scenes
                (scene_id, acquisition_date, cloud_coverage, spatial_resolution_m,
                 bands_available, bbox, processing_level, data_source, metadata,
                 is_simulated, ingestion_mode)
            VALUES (%s, %s, %s, %s, %s, ST_GeomFromEWKT(%s), %s, %s, %s, FALSE, 'cog_windowed')
            ON CONFLICT DO NOTHING
            RETURNING id;
            """,
            (
                scene_id,
                acq_date,
                cloud,
                10,
                bands_ingested,
                bbox_wkt,
                "L2A",
                "Sentinel-2 L2A / Earth Search (AWS COG)",
                json.dumps(metadata),
            ),
        )
        row = cur.fetchone()
        return row[0] if row else None

    # ── Main pipeline ─────────────────────────────────────────────

    def ingest_scene(
        self,
        item: dict,
        aoi_wgs84: tuple = DEFAULT_AOI,
        bands: list = None,
    ) -> dict:
        """
        Full ingestion pipeline for one STAC item.

        Steps:
          1. Extract asset URLs for B04, B08, B03 (Red, NIR, Green)
          2. Read windowed COG data via HTTP (no temp files)
          3. Validate spatial variance (reject if std < threshold)
          4. Insert scene metadata → sentinel2_scenes (is_simulated=FALSE)
          5. Insert raster tiles  → raster_tiles    (is_simulated=FALSE)

        Returns result dict with success flag and band statistics.
        """
        if bands is None:
            bands = ["red", "nir", "green"]

        t0 = time.time()
        scene_id = item["id"]
        props = item.get("properties", {})
        assets = item.get("assets", {})

        result = {
            "success": False,
            "scene_id": scene_id,
            "date": props.get("datetime", "")[:10],
            "cloud_pct": props.get("eo:cloud_cover"),
            "source": "earth-search-aws",
            "aoi_wgs84": aoi_wgs84,
            "bands": {},
            "validation": {},
            "error": None,
        }

        # ── 1. Read bands ──────────────────────────────────────────
        band_arrays = {}
        for asset_key in bands:
            if asset_key not in assets:
                logger.warning("Band %s not in item assets", asset_key)
                continue
            url = assets[asset_key].get("href", "")
            if not url:
                continue
            logger.info("Reading %s (%s)…", asset_key, url[:60])
            arr = self._read_cog_band(url, aoi_wgs84, self.READ_SIZE)
            if arr is None:
                result["error"] = f"Failed to read band {asset_key}"
                return result
            band_name = BAND_ASSET_MAP.get(asset_key, asset_key.upper())
            band_arrays[band_name] = arr

            # Stats on raw uint16 values
            valid = arr[arr > 0]
            result["bands"][band_name] = {
                "asset_url": url,
                "raw_min": int(arr.min()),
                "raw_max": int(arr.max()),
                "raw_mean": round(float(arr.mean()), 1),
                "raw_std": round(float(arr.std()), 2),
                "valid_pixels": int(np.sum(arr > 0)),
                "total_pixels": int(arr.size),
            }

        # ── 2. Spatial variance validation ────────────────────────
        for bname, arr in band_arrays.items():
            std = float(arr.std())
            is_varying = std > 50  # >50 raw units = real variation
            result["validation"][bname] = {
                "std": round(std, 2),
                "is_spatially_varying": is_varying,
            }
            if not is_varying:
                result["error"] = (
                    f"Band {bname} has std={std:.2f} — data appears uniform. "
                    "Rejecting as potentially simulated or invalid."
                )
                return result

        if not band_arrays:
            result["error"] = "No bands could be read"
            return result

        # ── 3. Derive bbox from actual read area ───────────────────
        # Since we read within both the AOI and the tile bounds,
        # use the AOI (clipped to what was actually within the tile)
        # For consistency, use DEFAULT_AOI directly (it's fully within T33SUS)
        acq_date = props.get("datetime", "")[:10]

        # ── 4. Persist ─────────────────────────────────────────────
        conn = self._get_conn()
        try:
            cur = conn.cursor()

            # Scene record
            scene_db_id = self._insert_scene_record(
                cur, item, list(band_arrays.keys()), aoi_wgs84
            )
            result["scene_db_id"] = scene_db_id

            # Raster tiles
            tile_ids = []
            for band_name, arr in band_arrays.items():
                metadata = {
                    "scale_factor": SCALE_FACTOR,
                    "band_name": band_name,
                    "data_type": "32BF",
                    "simulated": False,
                    "source_url": assets.get(
                        {v: k for k, v in BAND_ASSET_MAP.items()}.get(band_name, ""), {}
                    ).get("href", ""),
                    "read_size": self.READ_SIZE,
                    "aoi_wgs84": list(aoi_wgs84),
                }
                rid = self._insert_raster_tile(
                    cur, scene_id, band_name, arr,
                    aoi_wgs84, acq_date, metadata
                )
                if rid:
                    tile_ids.append({"band": band_name, "rid": rid})

            conn.commit()
            cur.close()

            elapsed = round(time.time() - t0, 2)
            result.update({
                "success": True,
                "tile_ids": tile_ids,
                "processing_time_seconds": elapsed,
                "data_note": (
                    f"Real Sentinel-2 L2A scene ingested from Earth Search. "
                    f"{len(band_arrays)} bands × {self.READ_SIZE}×{self.READ_SIZE} pixels. "
                    f"is_simulated=FALSE."
                ),
            })
            return result

        except Exception as exc:
            conn.rollback()
            logger.exception("DB insert failed for scene %s", scene_id)
            result["error"] = str(exc)
            return result
        finally:
            conn.close()

    def ingest_best_available(
        self,
        aoi_wgs84: tuple = DEFAULT_AOI,
        date_from: str = "2024-10-01",
        date_to: str = "2025-03-31",
        max_cloud: float = 15.0,
    ) -> dict:
        """
        Search and ingest the best available real scene (lowest cloud cover).
        Returns the first successful ingestion result.
        """
        scenes = self.search_scenes(aoi_wgs84, date_from, date_to, max_cloud, limit=10)
        if not scenes:
            return {
                "success": False,
                "error": "No scenes found in Earth Search for the given AOI/date range",
            }

        for item in scenes:
            logger.info(
                "Attempting ingest: %s (cloud=%.1f%%)",
                item["id"],
                item.get("properties", {}).get("eo:cloud_cover", 0),
            )
            result = self.ingest_scene(item, aoi_wgs84)
            if result["success"]:
                return result
            logger.warning("Ingest failed for %s: %s", item["id"], result.get("error"))

        return {
            "success": False,
            "error": f"All {len(scenes)} candidate scenes failed ingestion",
            "candidates_tried": len(scenes),
        }

    def list_real_scenes(self) -> list:
        """List all non-simulated scenes in the database."""
        with self._get_conn() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(
                    """
                    SELECT s.scene_id, s.acquisition_date, s.cloud_coverage,
                           s.bands_available, s.processing_level, s.data_source,
                           s.is_simulated, s.ingestion_mode,
                           (SELECT COUNT(*) FROM satellite_data.raster_tiles t
                            WHERE t.scene_id = s.scene_id) AS tiles_count
                    FROM satellite_data.sentinel2_scenes s
                    WHERE s.is_simulated = FALSE
                    ORDER BY s.acquisition_date DESC;
                    """
                )
                return [dict(r) for r in cur.fetchall()]
