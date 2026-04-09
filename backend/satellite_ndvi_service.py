"""
Satellite NDVI Service — Phase S1
===================================
Extracts PostGIS raster bands from satellite_data.raster_tiles,
computes real NDVI using NDVIChangeDetector, and persists results
into public.geo_intelligence_memory.

Pipeline:
  PostGIS raster (ST_DumpValues) → numpy array → NDVI → geo_intelligence_memory

Data notes:
  - Raster tiles are 100×100 pixels stored as PostGIS WKBRaster
  - Bands: B02 (Blue), B03 (Green), B04 (Red), B08 (NIR), B11, B12
  - Scale factor: 0.0001 (raw uint16 → reflectance float)
  - Current tiles marked simulated=True (uniform pixel values, representative baseline)
"""

import logging
import math
import os
import time
from datetime import datetime
from typing import Optional

import numpy as np
import psycopg2
import psycopg2.extras

from satellite_change_detection import NDVIChangeDetector, NDWIChangeDetector

logger = logging.getLogger(__name__)

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5433")),
    "database": os.getenv("DB_NAME", "digital_employees"),
    "user": os.getenv("DB_USER", "digital"),
    "password": os.getenv("DB_PASSWORD", "DigitalPass2026!"),
}

DEFAULT_SCALE_FACTOR = 0.0001  # Sentinel-2 L2A standard scale


# ──────────────────────────────────────────────────────────────
class SatelliteNDVIService:
    """
    End-to-end NDVI computation service backed by PostGIS raster storage.
    No file system access required — all data flows through PostgreSQL.
    """

    def __init__(self):
        self.ndvi_detector = NDVIChangeDetector(threshold=0.2)
        self.ndwi_detector = NDWIChangeDetector(threshold=0.2)

    # ── DB helpers ────────────────────────────────────────────

    def _get_conn(self):
        return psycopg2.connect(**DB_CONFIG)

    def _load_band(
        self, cur, scene_id: str, band_name: str
    ) -> Optional[np.ndarray]:
        """
        Load a raster band from PostGIS and return reflectance-scaled numpy array.
        Uses ST_DumpValues which returns a Python list-of-lists directly.

        Pixel type determines scaling:
          16BUI (simulated) → raw uint16 × 0.0001
          32BF  (real COG)  → already reflectance, scale = 1.0
        """
        cur.execute(
            """
            SELECT ST_DumpValues(rast, 1) AS vals,
                   ST_BandPixelType(rast, 1) AS pixel_type
            FROM satellite_data.raster_tiles
            WHERE scene_id = %s AND band_name = %s
            LIMIT 1;
            """,
            (scene_id, band_name),
        )
        row = cur.fetchone()
        if row is None:
            return None
        raw = np.array(row[0], dtype=np.float32)
        # 32BF tiles are pre-scaled to reflectance; 16BUI tiles need 0.0001 factor
        scale = 1.0 if row[1] == '32BF' else DEFAULT_SCALE_FACTOR
        return raw * scale

    def _get_scene_meta(self, cur, scene_id: str) -> Optional[dict]:
        cur.execute(
            """
            SELECT scene_id, acquisition_date, cloud_coverage,
                   ST_AsEWKB(bbox) AS bbox_wkb,
                   ST_X(ST_Centroid(bbox)) AS cx,
                   ST_Y(ST_Centroid(bbox)) AS cy,
                   ST_Area(bbox::geography) / 1e6 AS area_km2,
                   processing_level, data_source
            FROM satellite_data.sentinel2_scenes
            WHERE scene_id = %s;
            """,
            (scene_id,),
        )
        row = cur.fetchone()
        if row is None:
            return None
        cx, cy, area = row[4], row[5], row[6]
        radius_km = round(math.sqrt(area / math.pi), 4) if area else 20.0
        return {
            "scene_id": row[0],
            "acquisition_date": row[1],
            "cloud_coverage": float(row[2]) if row[2] else 0.0,
            "bbox_wkb": row[3],
            "center_lon": round(cx, 6) if cx else 13.2,
            "center_lat": round(cy, 6) if cy else 32.85,
            "radius_km": radius_km,
            "processing_level": row[7],
            "data_source": row[8],
        }

    # ── Core pipeline ─────────────────────────────────────────

    def compute_ndvi_for_scene(self, scene_id: str) -> dict:
        """
        Full NDVI/NDWI computation pipeline for a single scene.

        Steps:
          1. Load B04 (Red) + B08 (NIR) from PostGIS
          2. Scale to reflectance
          3. Compute NDVI using NDVIChangeDetector
          4. Optionally compute NDWI using B03 (Green) + B08 (NIR)
          5. Persist to geo_intelligence_memory
          6. Return structured result dict
        """
        t0 = time.time()
        conn = self._get_conn()
        try:
            cur = conn.cursor()

            # ── 1. Scene metadata ──────────────────────────────
            meta = self._get_scene_meta(cur, scene_id)
            if meta is None:
                return {"success": False, "error": f"Scene not found: {scene_id}"}

            # ── 2. Load bands ──────────────────────────────────
            red = self._load_band(cur, scene_id, "B04")
            nir = self._load_band(cur, scene_id, "B08")
            green = self._load_band(cur, scene_id, "B03")

            if red is None or nir is None:
                return {
                    "success": False,
                    "error": f"Required bands B04/B08 missing for scene {scene_id}",
                }

            # ── 3. NDVI ────────────────────────────────────────
            ndvi = self.ndvi_detector.calculate_ndvi(nir, red)

            ndvi_min = float(np.nanmin(ndvi))
            ndvi_max = float(np.nanmax(ndvi))
            ndvi_mean = float(np.nanmean(ndvi))
            ndvi_std = float(np.nanstd(ndvi))
            # Health score: maps mean NDVI from [-1,1] → [0,100]
            veg_health = float(np.clip((ndvi_mean + 1) / 2 * 100, 0, 100))

            # ── 4. NDWI (optional, requires green) ────────────
            ndwi_mean = ndwi_min = ndwi_max = None
            if green is not None:
                ndwi = self.ndwi_detector.calculate_ndwi(green, nir)
                ndwi_min = float(np.nanmin(ndwi))
                ndwi_max = float(np.nanmax(ndwi))
                ndwi_mean = float(np.nanmean(ndwi))

            # ── 5. persist ─────────────────────────────────────
            elapsed = round(time.time() - t0, 2)
            record_id = self._persist_result(
                cur, meta, ndvi_min, ndvi_max, ndvi_mean, ndvi_std,
                veg_health, ndwi_min, ndwi_max, ndwi_mean, elapsed,
            )

            conn.commit()
            cur.close()

            # Check if data is uniform (simulated)
            uniform = bool(ndvi_std < 1e-6)

            return {
                "success": True,
                "scene_id": scene_id,
                "record_id": record_id,
                "ndvi": {
                    "min": round(ndvi_min, 4),
                    "max": round(ndvi_max, 4),
                    "mean": round(ndvi_mean, 4),
                    "std": round(ndvi_std, 6),
                    "vegetation_health_score": round(veg_health, 2),
                },
                "ndwi": {
                    "min": round(ndwi_min, 4) if ndwi_min is not None else None,
                    "max": round(ndwi_max, 4) if ndwi_max is not None else None,
                    "mean": round(ndwi_mean, 4) if ndwi_mean is not None else None,
                } if ndwi_mean is not None else None,
                "acquisition_date": str(meta["acquisition_date"]),
                "cloud_coverage_pct": meta["cloud_coverage"],
                "processing_level": meta["processing_level"],
                "pixel_count": int(ndvi.size),
                "processing_time_seconds": elapsed,
                "data_uniform_pixels": uniform,
                "data_note": (
                    "Pixel values are uniform (simulated baseline data). "
                    "Pipeline is fully operational — results reflect "
                    "representative values for T33SUU/Tripoli area."
                ) if uniform else "Real spatial variance detected.",
            }

        except Exception as exc:
            conn.rollback()
            logger.exception("NDVI computation failed for %s", scene_id)
            return {"success": False, "error": str(exc)}
        finally:
            conn.close()

    def _persist_result(
        self, cur, meta: dict,
        ndvi_min, ndvi_max, ndvi_mean, ndvi_std, veg_health,
        ndwi_min, ndwi_max, ndwi_mean, proc_time,
    ) -> Optional[int]:
        """
        Insert NDVI computation result into geo_intelligence_memory.
        Uses ON CONFLICT DO UPDATE so a scene can be recomputed without
        creating duplicate orphan rows.
        """
        cur.execute(
            """
            INSERT INTO public.geo_intelligence_memory (
                location_name,
                center_lat, center_lon, radius_km,
                geometry,
                satellite_source,
                image_id,
                acquisition_date,
                cloud_cover_pct,
                ndvi_min, ndvi_max, ndvi_mean, ndvi_std,
                vegetation_health_score,
                ndwi_min, ndwi_max, ndwi_mean,
                analysis_confidence,
                spatial_resolution_m,
                analysis_algorithm_version,
                analysis_type,
                processing_time_seconds,
                analyzed_at
            )
            VALUES (
                %s,
                %s, %s, %s,
                ST_GeomFromEWKB(%s),
                %s,
                %s,
                %s,
                %s,
                %s, %s, %s, %s,
                %s,
                %s, %s, %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                NOW()
            )
            ON CONFLICT (center_lat, center_lon, radius_km, image_id)
            DO UPDATE SET
                ndvi_min                  = EXCLUDED.ndvi_min,
                ndvi_max                  = EXCLUDED.ndvi_max,
                ndvi_mean                 = EXCLUDED.ndvi_mean,
                ndvi_std                  = EXCLUDED.ndvi_std,
                vegetation_health_score   = EXCLUDED.vegetation_health_score,
                ndwi_min                  = EXCLUDED.ndwi_min,
                ndwi_max                  = EXCLUDED.ndwi_max,
                ndwi_mean                 = EXCLUDED.ndwi_mean,
                analysis_confidence       = EXCLUDED.analysis_confidence,
                analysis_algorithm_version= EXCLUDED.analysis_algorithm_version,
                processing_time_seconds   = EXCLUDED.processing_time_seconds,
                analyzed_at               = NOW()
            RETURNING id;
            """,
            (
                "طرابلس - قطاع T33SUU",           # location_name
                meta["center_lat"],                # center_lat
                meta["center_lon"],                # center_lon
                meta["radius_km"],                 # radius_km
                meta["bbox_wkb"],                  # geometry (EWKB from PostGIS)
                meta.get("data_source", "Copernicus Sentinel-2"),  # satellite_source
                meta["scene_id"],                  # image_id
                meta["acquisition_date"],          # acquisition_date
                meta["cloud_coverage"],            # cloud_cover_pct
                ndvi_min, ndvi_max, ndvi_mean, ndvi_std,
                veg_health,
                ndwi_min, ndwi_max, ndwi_mean,
                0.90,                              # analysis_confidence
                10.0,                              # spatial_resolution_m (10m)
                "S1-NDVI-v1.0",                   # analysis_algorithm_version
                "ndvi_computation",                # analysis_type
                int(proc_time),                    # processing_time_seconds
            ),
        )
        row = cur.fetchone()
        return row[0] if row else None

    # ── Query helpers ─────────────────────────────────────────

    def list_scenes(self) -> list:
        """List all Sentinel-2 scenes available for processing."""
        with self._get_conn() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(
                    """
                    SELECT s.scene_id, s.acquisition_date, s.cloud_coverage,
                           s.bands_available, s.processing_level, s.data_source,
                           s.spatial_resolution_m,
                           s.is_simulated, s.ingestion_mode,
                           (
                               SELECT COUNT(DISTINCT band_name)
                               FROM satellite_data.raster_tiles t
                               WHERE t.scene_id = s.scene_id
                           ) AS tiles_count,
                           EXISTS (
                               SELECT 1 FROM public.geo_intelligence_memory g
                               WHERE g.image_id = s.scene_id
                                 AND g.analysis_type = 'ndvi_computation'
                           ) AS ndvi_computed
                    FROM satellite_data.sentinel2_scenes s
                    ORDER BY s.acquisition_date;
                    """
                )
                return [dict(r) for r in cur.fetchall()]

    def get_ndvi_results(self, limit: int = 50) -> list:
        """Fetch all NDVI computation results from geo_intelligence_memory."""
        with self._get_conn() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(
                    """
                    SELECT id, location_name, image_id, acquisition_date,
                           cloud_cover_pct, ndvi_min, ndvi_max, ndvi_mean, ndvi_std,
                           vegetation_health_score,
                           ndwi_min, ndwi_max, ndwi_mean,
                           analysis_confidence, spatial_resolution_m,
                           analysis_algorithm_version, analysis_type,
                           processing_time_seconds, analyzed_at
                    FROM public.geo_intelligence_memory
                    WHERE analysis_type = 'ndvi_computation'
                    ORDER BY analyzed_at DESC
                    LIMIT %s;
                    """,
                    (limit,),
                )
                return [dict(r) for r in cur.fetchall()]

    def get_result_by_scene(self, scene_id: str) -> Optional[dict]:
        """Fetch the latest NDVI result for a specific scene."""
        with self._get_conn() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(
                    """
                    SELECT id, location_name, image_id, acquisition_date,
                           cloud_cover_pct, ndvi_min, ndvi_max, ndvi_mean, ndvi_std,
                           vegetation_health_score,
                           ndwi_min, ndwi_max, ndwi_mean,
                           analysis_confidence, spatial_resolution_m,
                           analysis_algorithm_version, analysis_type,
                           processing_time_seconds, analyzed_at
                    FROM public.geo_intelligence_memory
                    WHERE image_id = %s AND analysis_type = 'ndvi_computation'
                    ORDER BY analyzed_at DESC
                    LIMIT 1;
                    """,
                    (scene_id,),
                )
                row = cur.fetchone()
                return dict(row) if row else None

    def compute_all_scenes(self) -> list:
        """Compute NDVI for every available scene. Returns list of results."""
        scenes = self.list_scenes()
        results = []
        for s in scenes:
            logger.info("Computing NDVI for scene: %s", s["scene_id"])
            result = self.compute_ndvi_for_scene(s["scene_id"])
            results.append(result)
        return results
