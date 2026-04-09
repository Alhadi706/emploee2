"""
satellite_domain_service.py — Phase S2
=======================================
Canonical domain service for the Satellite Intelligence Center.

Responsibilities:
  1. Scene catalog management (satellite_intelligence.scenes)
  2. Ingestion run tracking (satellite_intelligence.ingestion_runs)
  3. Analysis run tracking (satellite_intelligence.analysis_runs)
  4. Result summary access (satellite_intelligence.indicator_results_summary)

Design principles:
  - Does NOT replace existing activation services (satellite_ndvi_service.py,
    satellite_real_ingestor.py) — it wraps them and records provenance.
  - All writes to the new canonical schema go through this service.
  - backward-compatibility: existing data in satellite_data and
    public.geo_intelligence_memory is untouched.
  - No heavy framework, no circular imports.

Relationship map:
  RealSceneIngestor  ──calls──▶ ingestor.ingest_scene()
                     ──records─▶ SatelliteDomainService.record_ingestion_run()
                     ──upserts──▶ satellite_intelligence.scenes

  SatelliteNDVIService ──calls──▶ ndvi_service.compute_ndvi_for_scene()
                        ──records─▶ SatelliteDomainService.record_analysis_run()
                        ──writes──▶ satellite_intelligence.analysis_runs
                                    satellite_intelligence.indicator_results_summary
"""

import logging
import os
import time
from datetime import datetime, date
from typing import Optional

import psycopg2
import psycopg2.extras

logger = logging.getLogger(__name__)

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5433")),
    "database": os.getenv("DB_NAME", "digital_employees"),
    "user": os.getenv("DB_USER", "digital"),
    "password": os.getenv("DB_PASSWORD", "DigitalPass2026!"),
}

SCHEMA = "satellite_intelligence"


class SatelliteDomainService:
    """
    Domain service for satellite_intelligence schema.
    Provides the canonical read/write path for all domain entities.
    Keep methods small and purposeful — no heavy ORM abstraction.
    """

    def _get_conn(self):
        return psycopg2.connect(**DB_CONFIG)

    # ── Scene catalog ─────────────────────────────────────────

    def upsert_scene(
        self,
        scene_uid: str,
        acquisition_date,
        cloud_cover_pct: float = 0.0,
        bands_available: list = None,
        bbox_wgs84: tuple = None,   # (min_lon, min_lat, max_lon, max_lat)
        is_simulated: bool = False,
        processing_level: str = "L2A",
        data_source: str = None,
        sensor: str = "sentinel-2",
        platform: str = None,
        tile_id: str = None,
        aoi_name: str = "Tripoli",
        spatial_resolution_m: int = 10,
        provider_item_id: str = None,
    ) -> int:
        """
        Upsert a scene record into satellite_intelligence.scenes.
        Returns the integer scene id.
        ON CONFLICT on scene_uid → update mutable fields only.
        """
        bbox_wkt = None
        if bbox_wgs84:
            l, b, r, t = bbox_wgs84
            bbox_wkt = (
                f"SRID=4326;POLYGON(({l} {b},{r} {b},{r} {t},{l} {t},{l} {b}))"
            )

        if isinstance(acquisition_date, str):
            acquisition_date = date.fromisoformat(acquisition_date[:10])

        # Infer tile_id from scene_uid if not provided
        if not tile_id and "_" in scene_uid:
            parts = scene_uid.split("_")
            for p in parts:
                if len(p) == 5 and p[:2].isdigit():
                    tile_id = p
                    break

        with self._get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"""
                    INSERT INTO {SCHEMA}.scenes (
                        scene_uid, sensor, platform, processing_level,
                        acquisition_date, cloud_cover_pct, spatial_resolution_m,
                        bands_available, bbox, tile_id, aoi_name,
                        is_simulated, data_source, provider_item_id
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s,
                              ST_GeomFromEWKT(%s), %s, %s, %s, %s, %s)
                    ON CONFLICT (scene_uid) DO UPDATE SET
                        cloud_cover_pct = EXCLUDED.cloud_cover_pct,
                        bands_available = EXCLUDED.bands_available,
                        bbox            = EXCLUDED.bbox,
                        data_source     = EXCLUDED.data_source,
                        updated_at      = NOW()
                    RETURNING id;
                    """,
                    (
                        scene_uid, sensor, platform, processing_level,
                        acquisition_date, cloud_cover_pct, spatial_resolution_m,
                        bands_available, bbox_wkt, tile_id, aoi_name,
                        is_simulated, data_source, provider_item_id,
                    ),
                )
                row = cur.fetchone()
                conn.commit()
                return row[0]

    def get_scene_id(self, scene_uid: str) -> Optional[int]:
        """Look up internal integer id by external scene_uid. Returns None if not found."""
        with self._get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"SELECT id FROM {SCHEMA}.scenes WHERE scene_uid = %s;",
                    (scene_uid,),
                )
                row = cur.fetchone()
                return row[0] if row else None

    def list_scenes(
        self,
        is_simulated: Optional[bool] = None,
        limit: int = 100,
    ) -> list:
        """Return scenes from canonical schema. Optionally filter by is_simulated."""
        query = f"""
            SELECT s.id, s.scene_uid, s.sensor, s.platform, s.processing_level,
                   s.acquisition_date, s.cloud_cover_pct, s.bands_available,
                   s.tile_id, s.aoi_name, s.is_simulated, s.data_source,
                   s.status, s.created_at,
                   (SELECT COUNT(*) FROM {SCHEMA}.ingestion_runs ir WHERE ir.scene_id = s.id AND ir.status='success') AS ingestion_count,
                   (SELECT COUNT(*) FROM {SCHEMA}.analysis_runs ar WHERE ar.scene_id = s.id AND ar.status='success')   AS analysis_count
            FROM {SCHEMA}.scenes s
        """
        params = []
        if is_simulated is not None:
            query += " WHERE s.is_simulated = %s"
            params.append(is_simulated)
        query += f" ORDER BY s.acquisition_date DESC LIMIT {limit};"

        with self._get_conn() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(query, params)
                return [dict(r) for r in cur.fetchall()]

    def get_scene_details(self, scene_uid: str) -> Optional[dict]:
        """Full scene record including linked ingestion and analysis run counts."""
        with self._get_conn() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(
                    f"""
                    SELECT s.*,
                           (SELECT COUNT(*) FROM {SCHEMA}.ingestion_runs ir WHERE ir.scene_id = s.id) AS total_ingestion_runs,
                           (SELECT COUNT(*) FROM {SCHEMA}.ingestion_runs ir WHERE ir.scene_id = s.id AND ir.status='success') AS successful_ingestions,
                           (SELECT COUNT(*) FROM {SCHEMA}.analysis_runs ar WHERE ar.scene_id = s.id AND ar.status='success') AS successful_analyses,
                           (SELECT MAX(ir.finished_at) FROM {SCHEMA}.ingestion_runs ir WHERE ir.scene_id = s.id AND ir.status='success') AS last_ingested,
                           (SELECT MAX(ar.finished_at) FROM {SCHEMA}.analysis_runs ar WHERE ar.scene_id = s.id AND ar.status='success') AS last_analyzed
                    FROM {SCHEMA}.scenes s
                    WHERE s.scene_uid = %s;
                    """,
                    (scene_uid,),
                )
                row = cur.fetchone()
                return dict(row) if row else None

    # ── Ingestion run tracking ────────────────────────────────

    def start_ingestion_run(
        self,
        scene_id: int,
        scene_uid: str,
        source_type: str,
        source_url: str = None,
        cog_urls: dict = None,
        aoi_bbox: list = None,
        bands_requested: list = None,
        read_size_px: int = 300,
        triggered_by: str = "system",
    ) -> int:
        """
        Open a new ingestion_run record in 'running' state.
        Returns the ingestion run id.
        Call finish_ingestion_run() when done.
        """
        with self._get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"""
                    INSERT INTO {SCHEMA}.ingestion_runs (
                        scene_id, scene_uid, source_type, source_url,
                        cog_urls, aoi_bbox, bands_requested, read_size_px,
                        status, triggered_by
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'running', %s)
                    RETURNING id;
                    """,
                    (
                        scene_id, scene_uid, source_type, source_url,
                        psycopg2.extras.Json(cog_urls or {}),
                        psycopg2.extras.Json(aoi_bbox or []),
                        bands_requested, read_size_px,
                        triggered_by,
                    ),
                )
                run_id = cur.fetchone()[0]
                conn.commit()
                return run_id

    def finish_ingestion_run(
        self,
        run_id: int,
        status: str,               # 'success' | 'failed' | 'partial'
        bands_ingested: list = None,
        tile_rids: list = None,
        band_stats: dict = None,
        spatial_variance_valid: bool = None,
        error_message: str = None,
        started_at_ms: float = None,  # epoch ms for duration calc
    ) -> None:
        """Close an ingestion run with its result."""
        now = datetime.utcnow()
        duration_ms = None
        if started_at_ms:
            duration_ms = int((time.time() * 1000) - started_at_ms)

        with self._get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"""
                    UPDATE {SCHEMA}.ingestion_runs SET
                        status = %s,
                        finished_at = %s,
                        duration_ms = %s,
                        bands_ingested = %s,
                        tile_rids = %s,
                        band_stats = %s,
                        spatial_variance_valid = %s,
                        error_message = %s
                    WHERE id = %s;
                    """,
                    (
                        status, now, duration_ms,
                        bands_ingested,
                        tile_rids,
                        psycopg2.extras.Json(band_stats or {}),
                        spatial_variance_valid,
                        error_message,
                        run_id,
                    ),
                )
                conn.commit()

    def list_ingestion_runs(self, scene_uid: str = None, limit: int = 50) -> list:
        """List ingestion runs optionally filtered by scene."""
        query = f"""
            SELECT ir.id, ir.scene_uid, ir.source_type, ir.status,
                   ir.bands_ingested, ir.started_at, ir.finished_at, ir.duration_ms,
                   ir.spatial_variance_valid, ir.error_message, ir.triggered_by,
                   array_length(ir.tile_rids, 1) AS tiles_stored
            FROM {SCHEMA}.ingestion_runs ir
        """
        params = []
        if scene_uid:
            query += " WHERE ir.scene_uid = %s"
            params.append(scene_uid)
        query += f" ORDER BY ir.started_at DESC LIMIT {limit};"

        with self._get_conn() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(query, params)
                return [dict(r) for r in cur.fetchall()]

    # ── Analysis run tracking ─────────────────────────────────

    def start_analysis_run(
        self,
        scene_id: int,
        analysis_type: str,
        bands_used: dict,
        data_is_real: bool = False,
        algorithm_version: str = "1.0",
        triggered_by: str = "system",
    ) -> int:
        """Open a new analysis_run in 'running' state. Returns run id."""
        with self._get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"""
                    INSERT INTO {SCHEMA}.analysis_runs (
                        scene_id, analysis_type, algorithm_version,
                        bands_used, data_is_real, triggered_by
                    ) VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING id;
                    """,
                    (
                        scene_id, analysis_type, algorithm_version,
                        psycopg2.extras.Json(bands_used),
                        data_is_real, triggered_by,
                    ),
                )
                run_id = cur.fetchone()[0]
                conn.commit()
                return run_id

    def finish_analysis_run(
        self,
        run_id: int,
        status: str,
        result_id: int = None,
        pixel_count: int = None,
        error_message: str = None,
        started_at_ms: float = None,
    ) -> None:
        """Close an analysis run with its result."""
        now = datetime.utcnow()
        duration_ms = None
        if started_at_ms:
            duration_ms = int((time.time() * 1000) - started_at_ms)

        with self._get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"""
                    UPDATE {SCHEMA}.analysis_runs SET
                        status = %s,
                        finished_at = %s,
                        duration_ms = %s,
                        result_id = %s,
                        pixel_count = %s,
                        error_message = %s
                    WHERE id = %s;
                    """,
                    (status, now, duration_ms, result_id,
                     pixel_count, error_message, run_id),
                )
                conn.commit()

    def list_analysis_runs(self, scene_uid: str = None, limit: int = 50) -> list:
        """List analysis runs optionally filtered by scene."""
        query = f"""
            SELECT ar.id, s.scene_uid, ar.analysis_type, ar.algorithm_version,
                   ar.status, ar.data_is_real, ar.pixel_count,
                   ar.started_at, ar.finished_at, ar.duration_ms,
                   ar.error_message, ar.triggered_by
            FROM {SCHEMA}.analysis_runs ar
            JOIN {SCHEMA}.scenes s ON ar.scene_id = s.id
        """
        params = []
        if scene_uid:
            query += " WHERE s.scene_uid = %s"
            params.append(scene_uid)
        query += f" ORDER BY ar.started_at DESC LIMIT {limit};"

        with self._get_conn() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(query, params)
                return [dict(r) for r in cur.fetchall()]

    # ── Result summary ────────────────────────────────────────

    def write_result_summary(
        self,
        analysis_run_id: int,
        scene_id: int,
        analysis_type: str,
        indicator_min: float,
        indicator_max: float,
        indicator_mean: float,
        indicator_std: float,
        health_score: float = None,
        secondary_index_mean: float = None,
        secondary_index_std: float = None,
        secondary_index_type: str = None,
        aoi_bbox: list = None,
        center_lat: float = None,
        center_lon: float = None,
        data_is_real: bool = False,
        legacy_memory_id: int = None,
    ) -> int:
        """
        Insert an indicator result into indicator_results_summary.
        Returns the new result id.
        Also back-fills analysis_runs.result_id.
        """
        is_uniform = bool(abs(indicator_std) < 1e-4)

        with self._get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"""
                    INSERT INTO {SCHEMA}.indicator_results_summary (
                        analysis_run_id, scene_id, analysis_type,
                        indicator_min, indicator_max, indicator_mean, indicator_std,
                        health_score,
                        secondary_index_mean, secondary_index_std, secondary_index_type,
                        aoi_bbox, center_lat, center_lon,
                        data_is_real, is_spatially_uniform, legacy_memory_id
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (analysis_run_id, analysis_type) DO UPDATE SET
                        indicator_mean = EXCLUDED.indicator_mean,
                        indicator_std  = EXCLUDED.indicator_std,
                        health_score   = EXCLUDED.health_score,
                        computed_at    = NOW()
                    RETURNING id;
                    """,
                    (
                        analysis_run_id, scene_id, analysis_type,
                        indicator_min, indicator_max, indicator_mean, indicator_std,
                        health_score,
                        secondary_index_mean, secondary_index_std, secondary_index_type,
                        psycopg2.extras.Json(aoi_bbox or []),
                        center_lat, center_lon,
                        data_is_real, is_uniform, legacy_memory_id,
                    ),
                )
                result_id = cur.fetchone()[0]

                # Back-fill reference on analysis_run
                cur.execute(
                    f"UPDATE {SCHEMA}.analysis_runs SET result_id=%s WHERE id=%s;",
                    (result_id, analysis_run_id),
                )
                conn.commit()
                return result_id

    def list_results(
        self,
        scene_uid: str = None,
        analysis_type: str = None,
        real_only: bool = False,
        limit: int = 50,
    ) -> list:
        """Fetch indicator result summaries from canonical schema."""
        query = f"""
            SELECT rs.id, s.scene_uid, rs.analysis_type,
                   rs.indicator_mean, rs.indicator_std, rs.indicator_min, rs.indicator_max,
                   rs.health_score,
                   rs.secondary_index_mean, rs.secondary_index_type,
                   rs.data_is_real, rs.is_spatially_uniform,
                   s.acquisition_date, s.is_simulated,
                   rs.computed_at, rs.legacy_memory_id
            FROM {SCHEMA}.indicator_results_summary rs
            JOIN {SCHEMA}.scenes s ON rs.scene_id = s.id
        """
        conditions = []
        params = []
        if scene_uid:
            conditions.append("s.scene_uid = %s")
            params.append(scene_uid)
        if analysis_type:
            conditions.append("rs.analysis_type = %s")
            params.append(analysis_type)
        if real_only:
            conditions.append("rs.data_is_real = TRUE")
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += f" ORDER BY rs.computed_at DESC LIMIT {limit};"

        with self._get_conn() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(query, params)
                return [dict(r) for r in cur.fetchall()]

    def get_latest_result(self, scene_uid: str, analysis_type: str = "ndvi") -> Optional[dict]:
        """Get the most recent result for a specific scene and analysis type."""
        rows = self.list_results(scene_uid=scene_uid, analysis_type=analysis_type, limit=1)
        return rows[0] if rows else None

    # ── Domain summary (for status endpoint) ─────────────────

    def get_domain_summary(self) -> dict:
        """Quick stats for the satellite_intelligence domain."""
        with self._get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(f"""
                    SELECT
                        (SELECT COUNT(*) FROM {SCHEMA}.scenes) AS total_scenes,
                        (SELECT COUNT(*) FROM {SCHEMA}.scenes WHERE is_simulated=FALSE) AS real_scenes,
                        (SELECT COUNT(*) FROM {SCHEMA}.scenes WHERE is_simulated=TRUE) AS simulated_scenes,
                        (SELECT COUNT(*) FROM {SCHEMA}.ingestion_runs WHERE status='success') AS successful_ingestions,
                        (SELECT COUNT(*) FROM {SCHEMA}.analysis_runs WHERE status='success') AS successful_analyses,
                        (SELECT COUNT(*) FROM {SCHEMA}.indicator_results_summary WHERE data_is_real=TRUE) AS real_results,
                        -- Legacy counters for transparency
                        (SELECT COUNT(*) FROM satellite_data.sentinel2_scenes) AS legacy_scenes,
                        (SELECT COUNT(*) FROM satellite_data.raster_tiles) AS legacy_tiles,
                        (SELECT COUNT(*) FROM public.geo_intelligence_memory WHERE analysis_type='ndvi_computation') AS legacy_results;
                """)
                row = cur.fetchone()
                return {
                    "canonical_schema": "satellite_intelligence",
                    "scenes": {
                        "total": row[0],
                        "real": row[1],
                        "simulated": row[2],
                    },
                    "ingestion_runs": {"successful": row[3]},
                    "analysis_runs": {"successful": row[4]},
                    "results": {"real_data": row[5]},
                    "legacy": {
                        "satellite_data.sentinel2_scenes": row[6],
                        "satellite_data.raster_tiles": row[7],
                        "public.geo_intelligence_memory": row[8],
                        "status": "preserved_transitional",
                    },
                }
