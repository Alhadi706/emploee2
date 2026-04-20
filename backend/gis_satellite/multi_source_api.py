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

import asyncio
import logging
import uuid
from dataclasses import asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, Body, Header, HTTPException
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


class CorridorRefineRequest(BaseModel):
    """
    MNT-S13.3 — Patch-level refinement request.

    Launches an async background job that:
      1. Subdivides the corridor into N patch windows
      2. Queries Sentinel-2 STAC per patch per year (concurrent)
      3. Applies temporal validation and 8-factor scoring
      4. Returns zone polygons with structured evidence

    Poll GET /corridor-refine/{job_id} until status == "completed" or "failed".
    """
    geometry: List[List[float]] = Field(
        ...,
        description="Corridor coordinates [[lon, lat], ...] — LineString equivalent",
    )
    buffer_m: float = Field(200.0, ge=50, le=2000)
    year_from: int  = Field(2015, ge=2000, le=2026)
    year_to:   int  = Field(2024, ge=2000, le=2026)
    corridor_id: Optional[str] = Field(None)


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


# ──────────────────────────────────────────────────────────────────────────────
# MNT-S13.3 — Async refine job store (in-memory, single-process safe)
# ──────────────────────────────────────────────────────────────────────────────

_refine_jobs: Dict[str, Dict[str, Any]] = {}

# ── Corridor-level merged results (across all analysis runs) ──────────────────
# Key: corridor_id → list of merged candidate dicts
_corridor_merged: Dict[str, List[Dict[str, Any]]] = {}


def _haversine_m(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    """Approximate distance in metres between two WGS84 points."""
    import math
    R = 6_371_000.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def _merge_candidates_into_corridor(corridor_id: str, new_candidates: List[Dict[str, Any]]) -> None:
    """
    Spatially merge new candidates into the corridor-level store.
    Two candidates within MERGE_RADIUS_M are considered the same leak point.
    The one with the higher score is kept; evidence lists are combined.
    """
    MERGE_RADIUS_M = 400.0  # candidates within 400m = same leak

    existing = _corridor_merged.setdefault(corridor_id, [])

    for nc in new_candidates:
        nc_lon = nc.get("center_lon") or nc.get("lon", 0.0)
        nc_lat = nc.get("center_lat") or nc.get("lat", 0.0)
        nc_score = float(nc.get("score", 0.0))

        matched = None
        for ec in existing:
            ec_lon = ec.get("center_lon") or ec.get("lon", 0.0)
            ec_lat = ec.get("center_lat") or ec.get("lat", 0.0)
            if _haversine_m(nc_lon, nc_lat, ec_lon, ec_lat) <= MERGE_RADIUS_M:
                matched = ec
                break

        if matched is None:
            # New unique point — add to store
            existing.append(dict(nc))
        else:
            # Merge: keep highest score, combine evidence
            ec_score = float(matched.get("score", 0.0))
            if nc_score > ec_score:
                # Replace core fields with better candidate
                matched.update({
                    "score":      nc_score,
                    "center_lon": nc_lon,
                    "center_lat": nc_lat,
                    "confidence": nc.get("confidence", matched.get("confidence")),
                })
            # Combine evidence from both (deduplicate by type)
            ec_ev = {e.get("type"): e for e in (matched.get("evidence") or [])}
            for ev in (nc.get("evidence") or []):
                t = ev.get("type")
                if t not in ec_ev or float(ev.get("value", 0)) > float(ec_ev[t].get("value", 0)):
                    ec_ev[t] = ev
            matched["evidence"] = list(ec_ev.values())
            # Track how many runs found this point
            matched["run_count"] = matched.get("run_count", 1) + 1
            # Higher run_count = stronger confidence
            matched["score"] = round(max(ec_score, nc_score) + 0.1 * matched["run_count"], 3)

    # Sort by score descending
    existing.sort(key=lambda c: float(c.get("score", 0.0)), reverse=True)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


async def _run_refine_background(job_id: str, body: CorridorRefineRequest) -> None:
    """
    Background coroutine for MNT-S13.3 patch-level refinement.

    Phase sequence
    --------------
    A. Multi-source context (SAR + optical broker)
    B. SIC corridor analysis (events, sector ranking, temporal data)
    C. Patch-level refinement via leak_candidate_engine
    D. Persist results in _refine_jobs[job_id]
    """
    from gis_satellite.sic_corridor_service import run_sic_corridor_analysis, _call_multisource
    from gis_satellite.leak_candidate_engine import run_refinement
    from ai_orchestrator.satellite_corridor_engine import extract_corridor_bbox

    job    = _refine_jobs[job_id]
    coords = [tuple(pt) for pt in body.geometry]

    def _update(**kwargs: Any) -> None:
        job.update(kwargs)

    try:
        # ── Phase A: Multi-source context ─────────────────────────────────────
        _update(status="running", phase="multi_source",
                message_ar="جاري تحليل السياق متعدد المصادر (SAR + بصري)…")
        bbox    = list(extract_corridor_bbox(coords, body.buffer_m))
        ms_full = await _call_multisource(bbox, body.year_from, body.year_to)

        # ── Phase B: SIC corridor analysis (events + sector ranking) ──────────
        _update(phase="sic_analysis",
                message_ar="تحليل SIC — استخراج الأحداث والقطاعات…",
                progress_ratio=0.15,
                current_stage_label="المرحلة ب: تحليل التغيرات الزمنية (SIC)")

        async def _prog_sic(phase_info, *_):
            _update(message_ar=phase_info.get("message_ar", "يعمل…"))

        sic_result = await run_sic_corridor_analysis(
            coords      = coords,
            buffer_m    = body.buffer_m,
            year_from   = body.year_from,
            year_to     = body.year_to,
            corridor_id = body.corridor_id or "",
            progress_cb = _prog_sic,
        )
        _update(
            sic_detections     = sic_result.detections,
            sic_events         = sic_result.events,
            sic_sector_ranking = sic_result.sector_ranking,
            sic_temporal_data  = sic_result.temporal_data,
            sic_ms_broker      = sic_result.ms_broker,
            sic_confidence     = sic_result.confidence,
            sic_sources        = sic_result.source_stack,
        )

        # ── Phase C: Patch-level refinement ───────────────────────────────────
        _update(phase="refining", message_ar="محرك S13.3 يُدقّق النوافذ الجغرافية…",
                progress_ratio=0.45, current_stage_label="المرحلة ج: تكرير نوافذ الرصد")

        async def _prog_refine(info: dict) -> None:
            cur   = info.get("current_patch",  job.get("current_patch",  0)) or 0
            total = info.get("total_patches",  job.get("total_patches",  0)) or 0
            # Use progress_ratio directly from engine if provided (it spans 0.45→0.95)
            # Fallback: compute from patch position
            ratio = (
                info["progress_ratio"]
                if "progress_ratio" in info
                else (0.45 + 0.5 * (cur / total) if total > 0 else job.get("progress_ratio", 0.45))
            )
            _update(
                phase                = info.get("phase", "refining"),
                message_ar           = info.get("message_ar", ""),
                current_patch        = cur,
                total_patches        = total,
                candidate_count      = info.get("candidate_count", 0),
                progress_ratio       = round(ratio, 3),
                current_epoch        = info.get("current_epoch", 0),
                total_epochs         = info.get("total_epochs",  0),
                current_stage_label  = info.get("current_stage_label", ""),
                partial_candidates   = info.get("partial_candidates", job.get("partial_candidates", [])),
            )

        candidates = await run_refinement(
            coords      = coords,
            buffer_m    = body.buffer_m,
            year_from   = body.year_from,
            year_to     = body.year_to,
            corridor_id = body.corridor_id or "",
            ms_full     = ms_full,
            progress_cb = _prog_refine,
        )

        # ── Done ──────────────────────────────────────────────────────────────
        completed_candidates = [asdict(c) for c in candidates]

        # ── Extract best intelligence report from top-scored candidate ─────────
        best_report_ar = ""
        for cand_dict in completed_candidates:
            rpt = cand_dict.get("intelligence_report_ar", "") or ""
            if rpt and len(rpt) > len(best_report_ar):
                best_report_ar = rpt

        # ── Merge into corridor-level store ───────────────────────────────────
        cid = (body.corridor_id or "").strip()
        if cid:
            _merge_candidates_into_corridor(cid, completed_candidates)
            merged_total = len(_corridor_merged.get(cid, []))
        else:
            merged_total = len(completed_candidates)

        _update(
            status          = "completed",
            phase           = "completed",
            message_ar      = f"اكتمل — {len(candidates)} منطقة مرشّحة ({merged_total} مدمجة للممر)",
            candidates      = completed_candidates,
            candidate_count = len(candidates),
            merged_candidates = _corridor_merged.get(cid, completed_candidates),
            merged_count    = merged_total,
            sic_report_ar   = best_report_ar,
            completed_at    = _now_iso(),
        )

    except Exception as e:
        log.error(f"[REFINE-BG] Job {job_id} failed: {e}", exc_info=True)
        _update(
            status       = "failed",
            phase        = "failed",
            message_ar   = f"فشل التحليل: {str(e)[:120]}",
            error        = str(e),
            completed_at = _now_iso(),
        )


@multi_source_router.post("/corridor-refine")
async def start_corridor_refine(
    body:             CorridorRefineRequest = Body(...),
    background_tasks: BackgroundTasks       = None,
    x_tenant_id:      Optional[str]         = Header(None, alias="X-Tenant-ID"),
) -> Dict[str, Any]:
    """
    MNT-S13.3 — Launch async patch-level leak candidate refinement.

    Returns immediately with a job_id. Poll GET /corridor-refine/{job_id}
    every 3–5 seconds until status is "completed" or "failed".

    This endpoint eliminates 504-timeout UX for long corridor analysis.

    Phases
    ------
    multi_source → sic_analysis → refining → completed / failed
    """
    if len(body.geometry) < 2:
        raise HTTPException(status_code=422, detail="geometry must have ≥ 2 points")

    job_id = f"refine-{uuid.uuid4().hex[:12]}"
    _refine_jobs[job_id] = {
        "job_id":              job_id,
        "status":              "queued",
        "phase":               "queued",
        "message_ar":          "في قائمة الانتظار…",
        "current_patch":       0,
        "total_patches":       0,
        "candidate_count":     0,
        "progress_ratio":      0.0,
        "current_epoch":       0,
        "total_epochs":        0,
        "current_stage_label": "",
        "partial_candidates":  [],
        "candidates":          [],
        "merged_candidates":   [],
        "merged_count":        0,
        "sic_detections":      [],
        "sic_events":          [],
        "sic_sector_ranking":  [],
        "sic_temporal_data":   [],
        "sic_ms_broker":       {},
        "sic_confidence":      0.0,
        "sic_sources":         [],
        "error":               None,
        "created_at":          _now_iso(),
        "completed_at":        None,
    }

    if background_tasks is not None:
        background_tasks.add_task(_run_refine_background, job_id, body)
    else:
        asyncio.create_task(_run_refine_background(job_id, body))

    return {
        "job_id":     job_id,
        "status":     "queued",
        "created_at": _refine_jobs[job_id]["created_at"],
        "message_ar": "تم إنشاء مهمة التحليل — استطلع الحالة كل 3 ثوانٍ",
    }


@multi_source_router.get("/corridor-refine/{job_id}")
async def get_corridor_refine_status(job_id: str) -> Dict[str, Any]:
    """
    MNT-S13.3 — Poll refinement job status.

    Status values: "queued" | "running" | "completed" | "failed" | "not_found"

    When completed, the response includes:
    - candidates[]          — LeakCandidate zone polygons with evidence (this run)
    - merged_candidates[]   — All candidates merged across ALL runs for this corridor
    - sic_detections[]      — Standard detection points (from SIC sub-analysis)
    - sic_sector_ranking[]  — Sector priority ranking
    - sic_temporal_data[]   — Temporal epoch data for charts
    """
    job = _refine_jobs.get(job_id)
    if not job:
        return {
            "status":  "not_found",
            "job_id":  job_id,
            "error":   "Job not found — may have expired or never created",
        }
    return job


@multi_source_router.get("/corridor-merged/{corridor_id}")
async def get_corridor_merged_results(corridor_id: str) -> Dict[str, Any]:
    """
    MNT-S13.9 — Return aggregated/merged candidates from ALL past analysis runs for a corridor.
    Candidates from different runs that are within 400m of each other are merged
    into one point (highest score kept, evidence combined).
    """
    merged = _corridor_merged.get(corridor_id, [])
    return {
        "corridor_id":    corridor_id,
        "candidate_count": len(merged),
        "candidates":     merged,
    }


@multi_source_router.delete("/corridor-merged/{corridor_id}")
async def clear_corridor_merged_results(corridor_id: str) -> Dict[str, Any]:
    """Clear merged results for a corridor (start fresh accumulation)."""
    _corridor_merged.pop(corridor_id, None)
    return {"corridor_id": corridor_id, "cleared": True}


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
