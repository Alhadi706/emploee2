"""
satellite_domain_pipeline.py — Phase S2
=========================================
Domain-aware pipeline wrapper.

This module is the BRIDGE between:
  • Phase S1.5 activation services (satellite_real_ingestor, satellite_ndvi_service)
  • Phase S2 canonical domain (satellite_intelligence schema)

It does NOT replace the activation services.
It calls them and records full provenance in satellite_intelligence.

Usage:
    from satellite_domain_pipeline import DomainPipeline
    pipeline = DomainPipeline()

    # Ingest a new real scene with full domain tracking
    result = pipeline.ingest_and_register(aoi_wgs84=(12.9, 32.6, 13.5, 33.1))

    # Compute NDVI with domain tracking
    result = pipeline.compute_ndvi(scene_uid="S2B_33SUS_20250309_0_L2A")

    # Backfill existing S1.5 data into canonical schema
    pipeline.backfill_existing_data()
"""

import logging
import sys
import time
from typing import Optional

logger = logging.getLogger(__name__)

# Ensure rasterio-dependent libs can be found
for _p in ["/usr/lib/python3/dist-packages",
           "/home/alhadi/.local/lib/python3.12/site-packages"]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

from satellite_domain_service import SatelliteDomainService
from satellite_ndvi_service import SatelliteNDVIService
from satellite_real_ingestor import RealSceneIngestor, DEFAULT_AOI


class DomainPipeline:
    """
    Orchestrates full domain-aware ingestion and analysis.

    All operations are logged to satellite_intelligence tracking tables.
    Existing activation flow (satellite_data + public) is preserved.
    """

    def __init__(self):
        self.domain = SatelliteDomainService()
        self.ndvi_svc = SatelliteNDVIService()
        self.ingestor = RealSceneIngestor()

    # ── Backfill ──────────────────────────────────────────────

    def backfill_existing_data(self) -> dict:
        """
        Register existing satellite_data.sentinel2_scenes into
        the canonical satellite_intelligence.scenes table.
        Maps historical ingestion and analysis results into
        ingestion_runs and indicator_results_summary.

        Safe to run multiple times (upsert on scene_uid).
        Does NOT modify satellite_data or public.geo_intelligence_memory.
        """
        import psycopg2
        import psycopg2.extras
        import os

        db_cfg = {
            "host": os.getenv("DB_HOST", "localhost"),
            "port": int(os.getenv("DB_PORT", "5433")),
            "database": os.getenv("DB_NAME", "digital_employees"),
            "user": os.getenv("DB_USER", "digital"),
            "password": os.getenv("DB_PASSWORD", "DigitalPass2026!"),
        }

        conn = psycopg2.connect(**db_cfg)
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        # Fetch all legacy scenes
        cur.execute("""
            SELECT scene_id, acquisition_date, cloud_coverage,
                   bands_available, processing_level, data_source,
                   is_simulated, ingestion_mode, spatial_resolution_m,
                   ST_AsText(bbox) AS bbox_wkt,
                   ST_XMin(bbox::box2d) AS bbox_l, ST_YMin(bbox::box2d) AS bbox_b,
                   ST_XMax(bbox::box2d) AS bbox_r, ST_YMax(bbox::box2d) AS bbox_t
            FROM satellite_data.sentinel2_scenes;
        """)
        legacy_scenes = cur.fetchall()

        # Fetch NDVI results from public.geo_intelligence_memory
        cur.execute("""
            SELECT id, image_id, acquisition_date,
                   ndvi_min, ndvi_max, ndvi_mean, ndvi_std,
                   vegetation_health_score,
                   ndwi_min, ndwi_max, ndwi_mean,
                   data_is_real, analysis_confidence,
                   center_lat, center_lon, radius_km
            FROM public.geo_intelligence_memory
            WHERE analysis_type = 'ndvi_computation';
        """)
        legacy_results = {r["image_id"]: dict(r) for r in cur.fetchall()}

        conn.close()

        summary = {"scenes_registered": 0, "ingestion_runs_created": 0,
                   "analysis_runs_created": 0, "results_backfilled": 0, "errors": []}

        for s in legacy_scenes:
            scene_uid = s["scene_id"]
            try:
                bbox = None
                if s["bbox_l"] is not None:
                    bbox = (float(s["bbox_l"]), float(s["bbox_b"]),
                            float(s["bbox_r"]), float(s["bbox_t"]))

                # 1. Upsert scene record
                scene_id = self.domain.upsert_scene(
                    scene_uid=scene_uid,
                    acquisition_date=s["acquisition_date"],
                    cloud_cover_pct=float(s["cloud_coverage"] or 0),
                    bands_available=list(s["bands_available"] or []),
                    bbox_wgs84=bbox,
                    is_simulated=bool(s["is_simulated"]),
                    processing_level=s["processing_level"] or "L2A",
                    data_source=s["data_source"],
                    spatial_resolution_m=s["spatial_resolution_m"] or 10,
                )
                summary["scenes_registered"] += 1

                # 2. Create a historical ingestion_run record
                source_type = (
                    "simulated" if s["is_simulated"]
                    else "earth-search-aws"
                )
                run_id = self.domain.start_ingestion_run(
                    scene_id=scene_id,
                    scene_uid=scene_uid,
                    source_type=source_type,
                    bands_requested=list(s["bands_available"] or []),
                    triggered_by="backfill_s2",
                )
                self.domain.finish_ingestion_run(
                    run_id=run_id,
                    status="success",
                    bands_ingested=list(s["bands_available"] or []),
                    spatial_variance_valid=(not bool(s["is_simulated"])),
                )
                summary["ingestion_runs_created"] += 1

                # 3. Backfill NDVI result if it exists in legacy table
                if scene_uid in legacy_results:
                    lr = legacy_results[scene_uid]
                    data_is_real = not bool(s["is_simulated"])

                    analysis_run_id = self.domain.start_analysis_run(
                        scene_id=scene_id,
                        analysis_type="ndvi",
                        bands_used={"red": "B04", "nir": "B08"},
                        data_is_real=data_is_real,
                        triggered_by="backfill_s2",
                    )

                    result_id = self.domain.write_result_summary(
                        analysis_run_id=analysis_run_id,
                        scene_id=scene_id,
                        analysis_type="ndvi",
                        indicator_min=float(lr["ndvi_min"] or 0),
                        indicator_max=float(lr["ndvi_max"] or 0),
                        indicator_mean=float(lr["ndvi_mean"] or 0),
                        indicator_std=float(lr["ndvi_std"] or 0),
                        health_score=float(lr["vegetation_health_score"] or 0),
                        secondary_index_mean=float(lr["ndwi_mean"]) if lr["ndwi_mean"] else None,
                        secondary_index_std=None,
                        secondary_index_type="ndwi" if lr["ndwi_mean"] else None,
                        aoi_bbox=bbox and list(bbox),
                        center_lat=float(lr["center_lat"]) if lr["center_lat"] else None,
                        center_lon=float(lr["center_lon"]) if lr["center_lon"] else None,
                        data_is_real=data_is_real,
                        legacy_memory_id=lr["id"],
                    )
                    self.domain.finish_analysis_run(
                        run_id=analysis_run_id,
                        status="success",
                        result_id=result_id,
                    )
                    summary["analysis_runs_created"] += 1
                    summary["results_backfilled"] += 1

            except Exception as exc:
                logger.exception("Backfill failed for %s", scene_uid)
                summary["errors"].append({"scene_uid": scene_uid, "error": str(exc)})

        return summary

    # ── Real scene ingestion with domain tracking ─────────────

    def ingest_and_register(
        self,
        aoi_wgs84: tuple = DEFAULT_AOI,
        date_from: str = "2024-10-01",
        date_to: str = "2025-03-31",
        max_cloud: float = 15.0,
    ) -> dict:
        """
        Search, ingest, and fully register a real scene in the domain.

        Step 1: Search Earth Search for best candidate.
        Step 2: Call RealSceneIngestor.ingest_scene() (existing activation flow).
        Step 3: Register in satellite_intelligence.scenes.
        Step 4: Record ingestion_run with full provenance.
        Step 5: Return combined result.
        """
        # Find best scene
        candidates = self.ingestor.search_scenes(
            bbox=aoi_wgs84,
            date_from=date_from,
            date_to=date_to,
            max_cloud=max_cloud,
        )
        if not candidates:
            return {"success": False, "error": "No candidate scenes found in Earth Search"}

        item = candidates[0]
        scene_uid = item["id"]
        props = item.get("properties", {})
        assets = item.get("assets", {})
        t_start = time.time() * 1000

        # Pre-register scene in domain (or get existing id)
        scene_id = self.domain.upsert_scene(
            scene_uid=scene_uid,
            acquisition_date=props.get("datetime", "")[:10],
            cloud_cover_pct=float(props.get("eo:cloud_cover", 0)),
            is_simulated=False,
            data_source="earth-search-aws",
            platform=props.get("platform", ""),
        )

        # Open ingestion run record
        cog_urls = {
            k: assets.get(k, {}).get("href", "")
            for k in ["red", "nir", "green"] if assets.get(k)
        }
        run_id = self.domain.start_ingestion_run(
            scene_id=scene_id,
            scene_uid=scene_uid,
            source_type="earth-search-aws",
            cog_urls=cog_urls,
            aoi_bbox=list(aoi_wgs84),
            bands_requested=["B04", "B08", "B03"],
            read_size_px=300,
            triggered_by="domain_pipeline",
        )

        # Execute actual ingestion (writes to satellite_data.raster_tiles)
        ingest_result = self.ingestor.ingest_scene(item, aoi_wgs84)

        if ingest_result.get("success"):
            tile_rids = [t["rid"] for t in ingest_result.get("tile_ids", [])]
            band_stats = {b: s for b, s in ingest_result.get("bands", {}).items()}
            self.domain.finish_ingestion_run(
                run_id=run_id,
                status="success",
                bands_ingested=list(ingest_result.get("bands", {}).keys()),
                tile_rids=tile_rids,
                band_stats=band_stats,
                spatial_variance_valid=all(
                    v.get("is_spatially_varying", False)
                    for v in ingest_result.get("validation", {}).values()
                ),
                started_at_ms=t_start,
            )
            # Update scene with actual bands
            self.domain.upsert_scene(
                scene_uid=scene_uid,
                acquisition_date=props.get("datetime", "")[:10],
                cloud_cover_pct=float(props.get("eo:cloud_cover", 0)),
                bands_available=list(ingest_result.get("bands", {}).keys()),
                bbox_wgs84=aoi_wgs84,
                is_simulated=False,
                data_source="earth-search-aws",
            )
        else:
            self.domain.finish_ingestion_run(
                run_id=run_id,
                status="failed",
                error_message=ingest_result.get("error", ""),
                started_at_ms=t_start,
            )

        return {
            **ingest_result,
            "domain": {
                "scene_id": scene_id,
                "ingestion_run_id": run_id,
                "schema": "satellite_intelligence",
            },
        }

    # ── NDVI computation with domain tracking ─────────────────

    def compute_ndvi(self, scene_uid: str, triggered_by: str = "api") -> dict:
        """
        Compute NDVI for a scene and record the run in the domain.

        Step 1: Look up scene in satellite_intelligence.scenes.
        Step 2: Call SatelliteNDVIService.compute_ndvi_for_scene() (existing flow).
        Step 3: Record analysis_run + result in canonical tables.
        Step 4: Return combined result.
        """
        # Ensure scene is in canonical schema
        scene_id = self.domain.get_scene_id(scene_uid)
        if scene_id is None:
            # Scene exists in legacy but not yet in canonical — auto-register it
            backfill = self.backfill_existing_data()
            scene_id = self.domain.get_scene_id(scene_uid)
            if scene_id is None:
                return {
                    "success": False,
                    "error": f"Scene '{scene_uid}' not found in satellite_intelligence.scenes "
                             "and could not be auto-registered.",
                }

        # Determine if real data
        scenes = self.domain.list_scenes()
        is_simulated = next(
            (s["is_simulated"] for s in scenes if s["scene_uid"] == scene_uid),
            True,
        )
        data_is_real = not is_simulated

        t_start = time.time() * 1000

        # Open analysis run record
        analysis_run_id = self.domain.start_analysis_run(
            scene_id=scene_id,
            analysis_type="ndvi",
            bands_used={"red": "B04", "nir": "B08", "green": "B03"},
            data_is_real=data_is_real,
            triggered_by=triggered_by,
        )

        # Execute computation (writes to public.geo_intelligence_memory)
        ndvi_result = self.ndvi_svc.compute_ndvi_for_scene(scene_uid)

        if ndvi_result.get("success"):
            nd = ndvi_result["ndvi"]
            nw = ndvi_result.get("ndwi") or {}

            result_id = self.domain.write_result_summary(
                analysis_run_id=analysis_run_id,
                scene_id=scene_id,
                analysis_type="ndvi",
                indicator_min=nd["min"],
                indicator_max=nd["max"],
                indicator_mean=nd["mean"],
                indicator_std=nd["std"],
                health_score=nd["vegetation_health_score"],
                secondary_index_mean=nw.get("mean"),
                secondary_index_std=None,
                secondary_index_type="ndwi" if nw.get("mean") is not None else None,
                data_is_real=data_is_real,
                legacy_memory_id=ndvi_result.get("record_id"),
            )
            self.domain.finish_analysis_run(
                run_id=analysis_run_id,
                status="success",
                result_id=result_id,
                pixel_count=ndvi_result.get("pixel_count"),
                started_at_ms=t_start,
            )
        else:
            result_id = None
            self.domain.finish_analysis_run(
                run_id=analysis_run_id,
                status="failed",
                error_message=ndvi_result.get("error", ""),
                started_at_ms=t_start,
            )

        return {
            **ndvi_result,
            "domain": {
                "scene_id": scene_id,
                "analysis_run_id": analysis_run_id,
                "result_id": result_id,
                "schema": "satellite_intelligence",
            },
        }

    def compute_all_registered_scenes(self) -> list:
        """Compute NDVI for all scenes registered in canonical schema."""
        scenes = self.domain.list_scenes()
        return [self.compute_ndvi(s["scene_uid"], triggered_by="domain_pipeline_bulk")
                for s in scenes]
