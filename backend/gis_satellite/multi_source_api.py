"""
gis_satellite.multi_source_api — Phase SIC-S13
================================================
FastAPI router for the Multi-Source Satellite Intelligence endpoints.

Mounted under /api/v1/satellite/multi-source/

Routes:
  POST /api/v1/satellite/multi-source/area       — AOI area analysis
  POST /api/v1/satellite/multi-source/corridor   — linear corridor analysis
  POST /api/v1/satellite/multi-source/historical — historical archive query
  GET  /api/v1/satellite/multi-source/status     — source availability status

Architecture: Sources → Engine → Fusion → Broker Adapter → Response
"""

from __future__ import annotations

import logging
from datetime import date as _date
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Body, Header
from pydantic import BaseModel, Field

from gis_satellite.multi_source import MultiSourceEngine
from gis_satellite.multi_source.broker_adapters import build_broker_payload
from gis_satellite.multi_source.source_connectors.nisar_connector import NisarConnector

log = logging.getLogger(__name__)

multi_source_router = APIRouter(
    prefix="/api/v1/satellite/multi-source",
    tags=["Multi-Source Satellite SIC-S13"],
)

# Singleton engine (connectors are stateless, safe to share)
_engine = MultiSourceEngine()


# ──────────────────────────────────────────────────────────────────────────────
# Request schemas
# ──────────────────────────────────────────────────────────────────────────────

class AOIRequest(BaseModel):
    bbox: List[float] = Field(
        ...,
        min_items=4, max_items=4,
        description="[min_lon, min_lat, max_lon, max_lat]",
        example=[13.18, 32.87, 13.22, 32.91],
    )
    year_from: Optional[int] = Field(None, description="Earliest year of interest", example=2020)
    year_to:   Optional[int] = Field(None, description="Latest year of interest",   example=2024)
    zone:      Optional[str] = Field(None, description="Optional zone label: dense_urban|urban|suburban|rural|coastal|industrial")


class CorridorRequest(BaseModel):
    bbox: List[float] = Field(
        ...,
        min_items=4, max_items=4,
        description="[min_lon, min_lat, max_lon, max_lat] — bounding box of corridor",
    )
    year_from: Optional[int] = None
    year_to:   Optional[int] = None
    zone:      Optional[str] = None


class HistoricalRequest(BaseModel):
    bbox:      List[float] = Field(..., min_items=4, max_items=4)
    year_from: int = Field(..., description="Start of historical period", example=2000)
    year_to:   int = Field(..., description="End of historical period",   example=2014)
    zone:      Optional[str] = None


class CorridorFullRequest(BaseModel):
    """
    MNT-S13 — Full corridor analysis request accepted by the SIC.

    Maintenance sends corridor geometry + user-selected parameters.
    SIC runs multi-source fusion, change detection, inference, and returns
    ready-to-use events + detections.
    """
    geometry: List[List[float]] = Field(
        ...,
        description="Corridor coordinates [[lon, lat], ...] — LineString equivalent",
    )
    buffer_m: float = Field(
        200.0, ge=50, le=2000,
        description="Half-width buffer around corridor centre line (metres)",
    )
    year_from: int = Field(2015, ge=2000, le=2026, description="Analysis start year")
    year_to:   int = Field(2024, ge=2000, le=2026, description="Analysis end year")
    corridor_id: Optional[str] = Field(None, description="Corridor DB identifier (for detection tagging)")


# ──────────────────────────────────────────────────────────────────────────────
# Endpoints
# ──────────────────────────────────────────────────────────────────────────────

@multi_source_router.post("/area")
async def multi_source_area(
    body: AOIRequest = Body(...),
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
) -> Dict[str, Any]:
    """
    Multi-source area analysis.

    Automatically selects optimal sources (Sentinel-2, Sentinel-1, Landsat)
    based on the requested time period, fuses them, and returns a unified
    environmental context envelope.

    Use case: standard AOI analysis, reporting, planning context.
    """
    result = await _engine.retrieve(
        bbox=body.bbox,
        year_from=body.year_from,
        year_to=body.year_to,
        use_case="area",
    )
    result_dict = result.to_dict()

    broker_payload = build_broker_payload(
        result_dict,
        tenant_id=x_tenant_id or "default",
        zone=body.zone,
        department_target="area_analysis",
    )

    return {
        "status":  "ok",
        "engine":  "MultiSourceEngine-S13",
        "result":  result_dict,
        "broker":  broker_payload,
    }


@multi_source_router.post("/corridor")
async def multi_source_corridor(
    body: CorridorRequest = Body(...),
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
) -> Dict[str, Any]:
    """
    Multi-source corridor (linear infrastructure) analysis.

    Sentinel-1 (SAR radar) is promoted to primary for corridor requests:
    detects ground disturbance, subsidence, and movement along pipeline/road
    corridors regardless of cloud cover.

    Sentinel-2 provides optical vegetation/land-cover context.
    """
    result = await _engine.retrieve(
        bbox=body.bbox,
        year_from=body.year_from,
        year_to=body.year_to,
        use_case="corridor",
    )
    result_dict = result.to_dict()

    broker_payload = build_broker_payload(
        result_dict,
        tenant_id=x_tenant_id or "default",
        zone=body.zone,
        department_target="corridor_maintenance",
    )

    return {
        "status":  "ok",
        "engine":  "MultiSourceEngine-S13",
        "result":  result_dict,
        "broker":  broker_payload,
    }


@multi_source_router.post("/historical")
async def multi_source_historical(
    body: HistoricalRequest = Body(...),
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
) -> Dict[str, Any]:
    """
    Historical archive analysis (optimized for pre-2015 periods).

    For year_to < 2015:
      → Landsat archive is the only optical source (Sentinel-2 not launched).
      → Sentinel-1 SAR available from April 2014.

    For mixed periods crossing 2015:
      → Landsat for baseline, Sentinel-2 for post-2015 optical.

    All source coverage gaps are explicitly documented in limitations[].
    """
    result = await _engine.retrieve(
        bbox=body.bbox,
        year_from=body.year_from,
        year_to=body.year_to,
        use_case="historical",
    )
    result_dict = result.to_dict()

    broker_payload = build_broker_payload(
        result_dict,
        tenant_id=x_tenant_id or "default",
        zone=body.zone,
        department_target="historical_analysis",
    )

    return {
        "status":  "ok",
        "engine":  "MultiSourceEngine-S13",
        "result":  result_dict,
        "broker":  broker_payload,
    }


@multi_source_router.post("/corridor-full")
async def multi_source_corridor_full(
    body: CorridorFullRequest = Body(...),
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
) -> Dict[str, Any]:
    """
    MNT-S13 — Full corridor analysis via the Satellite Intelligence Center.

    This is the AUTHORITATIVE endpoint for Maintenance corridor analysis.
    Maintenance must NOT call any satellite source directly — use this.

    Inputs
    ------
    geometry   [[lon,lat],...] corridor coordinates
    buffer_m   half-width buffer in metres (default 200)
    year_from  start year (default 2015)
    year_to    end year (default 2024)

    Process
    -------
    Sentinel-2 SCL year-by-year change detection
    + Sentinel-1 SAR moisture / ground movement
    + Landsat archive (for pre-2015 or enrichment)
    → Fusion → Inferential engine → Merge events → Sector ranking

    Returns
    -------
    events          merged tracked events with lifecycle
    detections      raw detection points (typed + evidence-graded)
    temporal_data   epoch statistics for time-series charts
    temporal_narrative  Arabic timeline story
    sector_ranking  corridor sectors ranked by inspection priority
    confidence      0–1 evidence-weighted confidence
    sources         satellite source stack used
    """
    from gis_satellite.sic_corridor_service import run_sic_corridor_analysis

    coords = [tuple(pt) for pt in body.geometry]
    result = await run_sic_corridor_analysis(
        coords=coords,
        buffer_m=body.buffer_m,
        year_from=body.year_from,
        year_to=body.year_to,
        corridor_id=body.corridor_id or "",
        progress_cb=None,
    )

    if result.error:
        return {
            "status":     "error",
            "engine":     "SIC-S13",
            "error":      result.error,
            "events":     [],
            "detections": [],
        }

    return {
        "status":             "ok",
        "engine":             "SIC-S13",
        "events":             result.events,
        "detections":         result.detections,
        "temporal_data":      result.temporal_data,
        "temporal_narrative": result.temporal_narrative,
        "sector_ranking":     result.sector_ranking,
        "satellite_analysis": result.satellite_analysis,
        "ms_broker":          result.ms_broker,
        "confidence":         result.confidence,
        "sources":            result.source_stack,
        "coverage_quality":   result.coverage_quality,
        "is_segmented":       result.is_segmented,
        "sector_count":       result.sector_count,
    }


@multi_source_router.get("/status")
async def multi_source_status() -> Dict[str, Any]:
    """
    Returns current availability status of all satellite sources.

    Use this to understand what data is accessible before making a retrieval
    request. NISAR is always listed as unavailable with an honest note.
    """
    nisar_note = NisarConnector.availability_note()

    return {
        "status": "ok",
        "sources": {
            "sentinel-2": {
                "name":         "Sentinel-2 L2A",
                "sensor_type":  "optical",
                "resolution_m": 10,
                "availability": "real_or_modelled",
                "stac_api":     "https://earth-search.aws.element84.com/v1",
                "collection":   "sentinel-2-l2a",
                "coverage_start": "2015-06-01",
                "note_ar":      "المصدر البصري الأساسي — 10م دقة — يعتمد على STAC مفتوح",
                "note_en":      "Primary optical source — 10m — free STAC API",
            },
            "sentinel-1": {
                "name":         "Sentinel-1 GRD",
                "sensor_type":  "sar",
                "resolution_m": 10,
                "availability": "real_or_modelled",
                "stac_api":     "https://earth-search.aws.element84.com/v1",
                "collection":   "sentinel-1-grd",
                "coverage_start": "2014-04-01",
                "note_ar":      "رادار SAR مستقل عن الغيوم — كشف التغييرات الأرضية",
                "note_en":      "SAR radar — all-weather — surface change detection",
            },
            "landsat": {
                "name":         "Landsat Collection 2",
                "sensor_type":  "optical",
                "resolution_m": 30,
                "availability": "real_or_modelled",
                "stac_api":     "https://earth-search.aws.element84.com/v1",
                "collection":   "landsat-c2-l2",
                "coverage_start": "1999-01-01",
                "note_ar":      "الأرشيف التاريخي الأعمق (30م) — 1999 حتى الآن",
                "note_en":      "Deepest historical archive (30m) — 1999 to present",
            },
            "nisar": {
                "name":         "NISAR (NASA/ISRO)",
                "sensor_type":  "sar",
                "resolution_m": 3,
                "availability": "unavailable",
                "stac_api":     None,
                "collection":   None,
                "coverage_start": "2026 (expected)",
                "note_ar":      nisar_note,
                "note_en":      "Not publicly available. Expected Q3 2026. Connector scaffolded.",
            },
        },
        "engine_version": "SIC-S13",
        "stac_base":      "https://earth-search.aws.element84.com/v1",
    }
