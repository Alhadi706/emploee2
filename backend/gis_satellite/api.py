"""
gis_satellite.api — Phase S1.5 Real Ingestion
===============================================
Full NDVI operational pipeline + real Sentinel-2 ingestion endpoints.

Endpoints:
  GET  /satellite/status                    — subsystem readiness
  GET  /satellite/scenes                    — list all available Sentinel-2 scenes
  POST /satellite/ndvi/compute              — trigger NDVI for a scene
  POST /satellite/ndvi/compute-all          — compute NDVI for all scenes
  GET  /satellite/ndvi/results              — fetch stored NDVI results
  GET  /satellite/ndvi/results/{scene_id}   — results for a specific scene
  POST /satellite/ingest/search             — search Earth Search for real scenes
  POST /satellite/ingest/real-scene         — ingest one real COG scene into PostGIS
  POST /satellite/ingest/best-available     — auto-ingest best available real scene
"""

import os
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

satellite_router = APIRouter(
    prefix="/satellite",
    tags=["Satellite Intelligence"],
)


# ── lazy service import (avoids import errors if DB is down at load time) ──
def _get_service():
    from satellite_ndvi_service import SatelliteNDVIService
    return SatelliteNDVIService()


def _get_ingestor():
    import sys
    for p in ["/usr/lib/python3/dist-packages",
              "/home/alhadi/.local/lib/python3.12/site-packages"]:
        if p not in sys.path:
            sys.path.insert(0, p)
    from satellite_real_ingestor import RealSceneIngestor
    return RealSceneIngestor()


# ── Request models ─────────────────────────────────────────────────────────

class NDVIComputeRequest(BaseModel):
    scene_id: str


class IngestSceneRequest(BaseModel):
    item_id: str  # STAC item ID from Earth Search
    date_from: Optional[str] = "2024-10-01"
    date_to: Optional[str] = "2025-03-31"
    max_cloud: Optional[float] = 15.0


class SearchScenesRequest(BaseModel):
    bbox: Optional[List[float]] = None   # [min_lon, min_lat, max_lon, max_lat]
    date_from: Optional[str] = "2024-10-01"
    date_to: Optional[str] = "2025-03-31"
    max_cloud: Optional[float] = 15.0
    limit: Optional[int] = 10


# ── Endpoints ──────────────────────────────────────────────────────────────

@satellite_router.get("/status")
async def satellite_status():
    """
    Subsystem readiness check.
    Returns credential availability and phase status.
    """
    copernicus_ready = bool(
        os.getenv("COPERNICUS_USERNAME") and os.getenv("COPERNICUS_PASSWORD")
    )
    nasa_ready = bool(os.getenv("NASA_API_KEY"))

    # Quick DB probe
    db_ok = False
    scenes_count = 0
    tiles_count = 0
    try:
        import psycopg2
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "5433")),
            database=os.getenv("DB_NAME", "digital_employees"),
            user=os.getenv("DB_USER", "digital"),
            password=os.getenv("DB_PASSWORD", "DigitalPass2026!"),
        )
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM satellite_data.sentinel2_scenes;")
        scenes_count = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM satellite_data.raster_tiles;")
        tiles_count = cur.fetchone()[0]
        conn.close()
        db_ok = True
    except Exception as e:
        pass

    return {
        "phase": "S1",
        "status": "operational" if db_ok else "db_unavailable",
        "credentials": {
            "copernicus": "configured" if copernicus_ready else "missing",
            "nasa": "configured" if nasa_ready else "missing",
        },
        "database": {
            "accessible": db_ok,
            "sentinel2_scenes": scenes_count,
            "raster_tiles": tiles_count,
        },
        "capabilities": [
            "ndvi_computation",
            "ndwi_computation",
            "result_persistence",
            "scene_listing",
        ],
    }


@satellite_router.get("/scenes")
async def list_scenes():
    """
    List all Sentinel-2 scenes available in the database,
    with indication of whether NDVI has been computed for each.
    """
    try:
        svc = _get_service()
        return {"scenes": svc.list_scenes()}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@satellite_router.post("/ndvi/compute")
async def compute_ndvi(body: NDVIComputeRequest):
    """
    Trigger NDVI (and NDWI) computation for a single Sentinel-2 scene.

    The pipeline:
      1. Loads B04 (Red) + B08 (NIR) rasters from PostGIS
      2. Scales to reflectance (×0.0001)
      3. Computes NDVI = (NIR - Red) / (NIR + Red)
      4. Persists result to geo_intelligence_memory
      5. Returns full result dict

    Body: {"scene_id": "S2A_MSIL2A_..."}
    """
    try:
        svc = _get_service()
        result = svc.compute_ndvi_for_scene(body.scene_id)
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("error"))
        return result
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@satellite_router.post("/ndvi/compute-all")
async def compute_all_ndvi():
    """
    Compute NDVI for ALL available Sentinel-2 scenes.
    Results are persisted to geo_intelligence_memory (upsert on conflict).
    """
    try:
        svc = _get_service()
        results = svc.compute_all_scenes()
        succeeded = [r for r in results if r.get("success")]
        failed = [r for r in results if not r.get("success")]
        return {
            "total": len(results),
            "succeeded": len(succeeded),
            "failed": len(failed),
            "results": results,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@satellite_router.get("/ndvi/results")
async def get_ndvi_results(limit: int = Query(50, ge=1, le=500)):
    """
    Fetch stored NDVI computation results from geo_intelligence_memory.
    Ordered by most recently analyzed first.
    """
    try:
        svc = _get_service()
        rows = svc.get_ndvi_results(limit=limit)
        return {
            "count": len(rows),
            "results": rows,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@satellite_router.get("/ndvi/results/{scene_id:path}")
async def get_ndvi_result_by_scene(scene_id: str):
    """
    Fetch the latest NDVI result for a specific scene_id.
    Returns 404 if no result has been computed yet.
    """
    try:
        svc = _get_service()
        result = svc.get_result_by_scene(scene_id)
        if result is None:
            raise HTTPException(
                status_code=404,
                detail=f"No NDVI result found for scene '{scene_id}'. "
                       "Run POST /satellite/ndvi/compute first.",
            )
        return result
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# ── Real ingestion endpoints ───────────────────────────────────────────────

@satellite_router.post("/ingest/search")
async def search_real_scenes(body: SearchScenesRequest):
    """
    Search Earth Search (AWS Element84) for real Sentinel-2 L2A scenes
    matching the given parameters. No ingestion is performed.

    Returns list of STAC items with id, date, cloud_cover, and band URLs.
    No authentication required (public dataset).
    """
    try:
        ingestor = _get_ingestor()
        from satellite_real_ingestor import DEFAULT_AOI
        bbox = tuple(body.bbox) if body.bbox else DEFAULT_AOI
        items = ingestor.search_scenes(
            bbox=bbox,
            date_from=body.date_from,
            date_to=body.date_to,
            max_cloud=body.max_cloud,
            limit=body.limit,
        )
        scenes = [
            {
                "item_id": it["id"],
                "date": it.get("properties", {}).get("datetime", "")[:10],
                "cloud_pct": it.get("properties", {}).get("eo:cloud_cover"),
                "platform": it.get("properties", {}).get("platform", ""),
                "bbox": it.get("bbox"),
                "band_urls": {
                    k: it.get("assets", {}).get(k, {}).get("href", "")
                    for k in ["red", "nir", "green", "blue"]
                    if it.get("assets", {}).get(k)
                },
            }
            for it in items
        ]
        return {
            "count": len(scenes),
            "source": "earth-search-aws-element84",
            "scenes": scenes,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@satellite_router.post("/ingest/real-scene")
async def ingest_real_scene(body: IngestSceneRequest):
    """
    Ingest a specific real Sentinel-2 L2A scene by its STAC item ID.

    Pipeline:
      1. Search Earth Search for the given item_id
      2. Read B04 (Red) + B08 (NIR) + B03 (Green) via rasterio COG over HTTP
      3. Validate spatial variance (rejects uniform/simulated data)
      4. Insert scene metadata (is_simulated=FALSE) into sentinel2_scenes
      5. Insert raster tiles (32BF, is_simulated=FALSE) into raster_tiles

    Body: {"item_id": "S2B_33SUS_20250309_0_L2A"}
    """
    try:
        ingestor = _get_ingestor()
        from satellite_real_ingestor import DEFAULT_AOI

        # Search for the specific item
        items = ingestor.search_scenes(
            date_from=body.date_from,
            date_to=body.date_to,
            max_cloud=body.max_cloud,
            limit=50,
        )
        target = next((it for it in items if it["id"] == body.item_id), None)
        if target is None:
            raise HTTPException(
                status_code=404,
                detail=(
                    f"Scene '{body.item_id}' not found in Earth Search "
                    f"for date range {body.date_from}..{body.date_to}. "
                    "Try /satellite/ingest/search to discover available scenes."
                ),
            )

        result = ingestor.ingest_scene(target)
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("error"))
        return result

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@satellite_router.post("/ingest/best-available")
async def ingest_best_available_scene():
    """
    Search Earth Search and automatically ingest the best available
    (lowest cloud cover) real Sentinel-2 L2A scene over Tripoli T33SUS.

    Tries scenes in order of cloud cover until one succeeds.
    Returns full ingestion result including band statistics.
    """
    try:
        ingestor = _get_ingestor()
        result = ingestor.ingest_best_available()
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("error"))
        return result
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@satellite_router.get("/ingest/real-scenes")
async def list_real_scenes_db():
    """
    List all real (non-simulated) scenes currently stored in the database.
    Shows is_simulated=FALSE entries only.
    """
    try:
        ingestor = _get_ingestor()
        scenes = ingestor.list_real_scenes()
        return {"count": len(scenes), "real_scenes": scenes}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

