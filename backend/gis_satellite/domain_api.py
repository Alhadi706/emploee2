"""
gis_satellite.domain_api — Phase S2
=====================================
Internal domain-backed API for satellite_intelligence schema.

Design:
  - Canonical path: queries satellite_intelligence schema
  - Legacy path: existing /api/v1/satellite/* endpoints (preserved)
  - No duplication of endpoints that are identical
  - New endpoints are ADDITIVE, not replacements

Canonical endpoints added here:
  GET  /satellite/domain/status          — domain-level health + schema stats
  GET  /satellite/domain/scenes          — scenes from canonical schema
  GET  /satellite/domain/scenes/{uid}    — scene detail + run history
  GET  /satellite/domain/ingestions      — ingestion run history
  GET  /satellite/domain/analyses        — analysis run history
  GET  /satellite/domain/results         — canonical indicator results
  POST /satellite/domain/backfill        — migrate S1.5 data into canonical schema
  POST /satellite/domain/ndvi/compute    — domain-aware NDVI (records provenance)
  POST /satellite/domain/ingest          — domain-aware real scene ingestion
"""

from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

domain_router = APIRouter(
    prefix="/satellite/domain",
    tags=["Satellite Intelligence — Domain (S2)"],
)


def _get_domain_svc():
    from satellite_domain_service import SatelliteDomainService
    return SatelliteDomainService()


def _get_pipeline():
    from satellite_domain_pipeline import DomainPipeline
    return DomainPipeline()


# ── Request models ─────────────────────────────────────────────────────────

class DomainNDVIRequest(BaseModel):
    scene_uid: str


class DomainIngestRequest(BaseModel):
    aoi_bbox: Optional[list] = None       # [min_lon, min_lat, max_lon, max_lat]
    date_from: Optional[str] = "2024-10-01"
    date_to: Optional[str] = "2025-03-31"
    max_cloud: Optional[float] = 15.0


# ── Endpoints ──────────────────────────────────────────────────────────────

@domain_router.get("/status")
async def domain_status():
    """
    Domain-level health check for satellite_intelligence schema.
    Returns canonical schema stats alongside legacy schema stats
    for transparency during the transition period.
    """
    try:
        svc = _get_domain_svc()
        return {
            "phase": "S2",
            "canonical_schema": "satellite_intelligence",
            "schema_status": "operational",
            **svc.get_domain_summary(),
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@domain_router.get("/scenes")
async def list_domain_scenes(
    real_only: bool = Query(False, description="Filter to non-simulated scenes only"),
    limit: int = Query(100, ge=1, le=500),
):
    """
    List scenes from canonical satellite_intelligence.scenes table.
    Includes ingestion_count and analysis_count per scene.

    Use real_only=true to see only real acquired scenes (is_simulated=FALSE).
    """
    try:
        svc = _get_domain_svc()
        is_simulated = False if real_only else None
        scenes = svc.list_scenes(is_simulated=is_simulated, limit=limit)
        return {
            "source": "satellite_intelligence.scenes",
            "count": len(scenes),
            "scenes": scenes,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@domain_router.get("/scenes/{scene_uid:path}")
async def get_domain_scene_detail(scene_uid: str):
    """
    Full scene detail from canonical schema including:
    - metadata
    - ingestion run count and last ingestion date
    - analysis run count and last analysis date
    """
    try:
        svc = _get_domain_svc()
        detail = svc.get_scene_details(scene_uid)
        if detail is None:
            raise HTTPException(
                status_code=404,
                detail=(
                    f"Scene '{scene_uid}' not found in satellite_intelligence.scenes. "
                    "Run POST /satellite/domain/backfill to migrate from legacy schema."
                ),
            )
        return detail
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@domain_router.get("/ingestions")
async def list_ingestion_runs(
    scene_uid: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
):
    """
    List ingestion runs from satellite_intelligence.ingestion_runs.
    Provides full audit history: source, status, bands, tile ids, duration.
    """
    try:
        svc = _get_domain_svc()
        runs = svc.list_ingestion_runs(scene_uid=scene_uid, limit=limit)
        return {"count": len(runs), "ingestion_runs": runs}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@domain_router.get("/analyses")
async def list_analysis_runs(
    scene_uid: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
):
    """
    List analysis runs from satellite_intelligence.analysis_runs.
    Includes algorithm version, data_is_real flag, pixel count, duration.
    """
    try:
        svc = _get_domain_svc()
        runs = svc.list_analysis_runs(scene_uid=scene_uid, limit=limit)
        return {"count": len(runs), "analysis_runs": runs}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@domain_router.get("/results")
async def list_domain_results(
    scene_uid: Optional[str] = Query(None),
    analysis_type: Optional[str] = Query(None,
        description="Filter by type: ndvi, ndwi, nbr"),
    real_only: bool = Query(False),
    limit: int = Query(50, ge=1, le=500),
):
    """
    List indicator result summaries from canonical schema.
    These are canonical results with full provenance linkage.
    real_only=true returns only results from non-simulated scenes.
    """
    try:
        svc = _get_domain_svc()
        results = svc.list_results(
            scene_uid=scene_uid,
            analysis_type=analysis_type,
            real_only=real_only,
            limit=limit,
        )
        return {
            "source": "satellite_intelligence.indicator_results_summary",
            "count": len(results),
            "results": results,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@domain_router.post("/backfill")
async def backfill_legacy_data():
    """
    Migrate existing satellite_data and public.geo_intelligence_memory
    records into the canonical satellite_intelligence schema.

    Safe to run multiple times (upsert semantics).
    Does NOT modify or delete legacy tables.

    This is the one-time migration from S1.5 activation-era storage
    into the S2 canonical domain.
    """
    try:
        pipeline = _get_pipeline()
        summary = pipeline.backfill_existing_data()
        return {
            "status": "completed",
            "summary": summary,
            "note": "Legacy tables (satellite_data, public.geo_intelligence_memory) preserved unchanged.",
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@domain_router.post("/ndvi/compute")
async def domain_compute_ndvi(body: DomainNDVIRequest):
    """
    Compute NDVI for a scene with full domain provenance tracking.

    Differences from legacy /satellite/ndvi/compute:
    - Records analysis_run in satellite_intelligence.analysis_runs
    - Writes result to satellite_intelligence.indicator_results_summary
    - Also writes to legacy public.geo_intelligence_memory (backward compat)
    - Returns domain.analysis_run_id and domain.result_id in response

    Use this endpoint for new production workflows.
    """
    try:
        pipeline = _get_pipeline()
        result = pipeline.compute_ndvi(body.scene_uid, triggered_by="api")
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("error"))
        return result
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@domain_router.post("/ingest")
async def domain_ingest_scene(body: DomainIngestRequest):
    """
    Ingest the best available real Sentinel-2 scene with full domain tracking.

    Differences from legacy /satellite/ingest/best-available:
    - Registers scene in satellite_intelligence.scenes
    - Records ingestion_run in satellite_intelligence.ingestion_runs
      (with COG URLs, band stats, tile rids, spatial variance flag)
    - Returns domain.scene_id and domain.ingestion_run_id in response

    Use this endpoint for new production ingestion workflows.
    """
    try:
        pipeline = _get_pipeline()
        from satellite_real_ingestor import DEFAULT_AOI
        aoi = tuple(body.aoi_bbox) if body.aoi_bbox and len(body.aoi_bbox) == 4 else DEFAULT_AOI
        result = pipeline.ingest_and_register(
            aoi_wgs84=aoi,
            date_from=body.date_from,
            date_to=body.date_to,
            max_cloud=body.max_cloud,
        )
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("error"))
        return result
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
