"""
Intelligence API — Phase S3
============================
Domain-neutral satellite intelligence endpoints under /satellite/intelligence/*.

Endpoints:
  GET  /indicators/catalog          — list all supported indicators
  POST /indicators/compute          — compute any indicator for a scene
  POST /indicators/compute-all      — compute all available indicators for a scene
  GET  /indicators/results          — paginated indicator results
  POST /scenes/compare              — compare two scenes on an indicator
  GET  /scenes/comparisons          — list scene comparisons
  POST /intelligence/derive         — derive high-level intelligence output
  GET  /intelligence/outputs        — list intelligence outputs
  GET  /intelligence/outputs/{type} — latest output for a type
  GET  /intelligence/status         — phase S3 health check
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

# S4: use modular sat_intel services directly
from sat_intel.services import IndicatorService, ComparisonService, IntelligenceService

logger = logging.getLogger(__name__)

intelligence_router = APIRouter(prefix="/satellite/intelligence", tags=["satellite-intelligence"])
_ind = IndicatorService()
_cmp = ComparisonService()
_int = IntelligenceService()


# backward-compat shim kept in case other code imported _svc
class _Shim:
    def list_supported_indicators(self): return _ind.list_catalog()
    def compute_indicator(self, s, i): return _ind.compute(s, i)
    def compute_all_indicators(self, s): return _ind.compute_available(s)
    def list_results(self, **kw): return _ind.list_results(**kw)
    def compare_scenes(self, b, a, i): return _cmp.compare(b, a, i)
    def list_comparisons(self, **kw): return _cmp.list_comparisons(**kw)
    def derive_intelligence_output(self, s, t): return _int.derive(s, t)
    def list_intelligence_outputs(self, **kw): return _int.list_outputs(**kw)

_svc = _Shim()

# ── Request models ─────────────────────────────────────────────────────────────


class ComputeIndicatorRequest(BaseModel):
    scene_uid: str
    indicator_type: str


class ComputeAllRequest(BaseModel):
    scene_uid: str


class CompareRequest(BaseModel):
    before_uid: str
    after_uid: str
    indicator_type: str


class DeriveOutputRequest(BaseModel):
    scene_uid: str
    output_type: str


# ── Catalog ────────────────────────────────────────────────────────────────────


@intelligence_router.get("/indicators/catalog")
async def list_indicator_catalog() -> Dict[str, Any]:
    """Return catalog of all supported spectral indicators."""
    try:
        items = _svc.list_supported_indicators()
        return {
            "status": "ok",
            "count": len(items),
            "indicators": items,
        }
    except Exception as exc:
        logger.exception("catalog error")
        raise HTTPException(status_code=500, detail=str(exc))


# ── Computation ────────────────────────────────────────────────────────────────


@intelligence_router.post("/indicators/compute")
async def compute_indicator(req: ComputeIndicatorRequest) -> Dict[str, Any]:
    """
    Compute a single indicator for a scene.
    The scene must already exist in satellite_intelligence.scenes.
    """
    try:
        result = _svc.compute_indicator(req.scene_uid, req.indicator_type)
        return {"status": "ok", "result": result}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    except Exception as exc:
        logger.exception("compute_indicator error")
        raise HTTPException(status_code=500, detail=str(exc))


@intelligence_router.post("/indicators/compute-all")
async def compute_all_indicators(req: ComputeAllRequest) -> Dict[str, Any]:
    """
    Compute every supported indicator for which the scene has the required bands.
    """
    try:
        results = _svc.compute_all_indicators(req.scene_uid)
        return {
            "status": "ok",
            "scene_uid": req.scene_uid,
            "computed": len(results),
            "results": results,
        }
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        logger.exception("compute_all error")
        raise HTTPException(status_code=500, detail=str(exc))


@intelligence_router.get("/indicators/results")
async def list_indicator_results(
    scene_uid: Optional[str] = Query(None),
    indicator_type: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
) -> Dict[str, Any]:
    """Paginated listing of computed indicator results."""
    try:
        rows = _svc.list_results(scene_uid=scene_uid, indicator_type=indicator_type, limit=limit)
        return {
            "status": "ok",
            "count": len(rows),
            "results": rows,
        }
    except Exception as exc:
        logger.exception("list_results error")
        raise HTTPException(status_code=500, detail=str(exc))


# ── Scene comparison ──────────────────────────────────────────────────────────


@intelligence_router.post("/scenes/compare")
async def compare_scenes(req: CompareRequest) -> Dict[str, Any]:
    """
    Compare two scenes (before/after) for a single indicator.
    Computes delta statistics and stores result in scene_comparisons.
    """
    try:
        result = _svc.compare_scenes(req.before_uid, req.after_uid, req.indicator_type)
        return {"status": "ok", "comparison": result}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        logger.exception("compare_scenes error")
        raise HTTPException(status_code=500, detail=str(exc))


@intelligence_router.get("/scenes/comparisons")
async def list_comparisons(
    indicator_type: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
) -> Dict[str, Any]:
    try:
        rows = _svc.list_comparisons(indicator_type=indicator_type, limit=limit)
        return {"status": "ok", "count": len(rows), "comparisons": rows}
    except Exception as exc:
        logger.exception("list_comparisons error")
        raise HTTPException(status_code=500, detail=str(exc))


# ── Intelligence outputs ───────────────────────────────────────────────────────


@intelligence_router.post("/intelligence/derive")
async def derive_intelligence_output(req: DeriveOutputRequest) -> Dict[str, Any]:
    """
    Derive a high-level intelligence output (e.g., vegetation_stress, fire_risk)
    by aggregating pre-computed indicator results.
    Indicators must be computed first via /indicators/compute.
    """
    try:
        result = _svc.derive_intelligence_output(req.scene_uid, req.output_type)
        return {"status": "ok", "output": result}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    except Exception as exc:
        logger.exception("derive_output error")
        raise HTTPException(status_code=500, detail=str(exc))


@intelligence_router.get("/intelligence/outputs")
async def list_intelligence_outputs(
    output_type: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
) -> Dict[str, Any]:
    try:
        rows = _svc.list_intelligence_outputs(output_type=output_type, limit=limit)
        return {"status": "ok", "count": len(rows), "outputs": rows}
    except Exception as exc:
        logger.exception("list_outputs error")
        raise HTTPException(status_code=500, detail=str(exc))


@intelligence_router.get("/intelligence/outputs/{output_type}")
async def get_latest_output(output_type: str) -> Dict[str, Any]:
    """Return the most recent intelligence output for a given type."""
    try:
        rows = _svc.list_intelligence_outputs(output_type=output_type, limit=1)
        if not rows:
            raise HTTPException(
                status_code=404,
                detail=f"No intelligence outputs found for type '{output_type}'",
            )
        return {"status": "ok", "output": rows[0]}
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("get_latest_output error")
        raise HTTPException(status_code=500, detail=str(exc))


# ── Status ─────────────────────────────────────────────────────────────────────


@intelligence_router.get("/intelligence/status")
async def intelligence_status() -> Dict[str, Any]:
    """Health check for the Phase S3 intelligence API."""
    try:
        catalog = _svc.list_supported_indicators()
        results = _svc.list_results(limit=5)
        outputs = _svc.list_intelligence_outputs(limit=5)
        comparisons = _svc.list_comparisons(limit=5)
        return {
            "status": "operational",
            "phase": "S3",
            "description": "Satellite Intelligence Generalization",
            "indicators_in_catalog": len(catalog),
            "recent_results": len(results),
            "recent_outputs": len(outputs),
            "recent_comparisons": len(comparisons),
        }
    except Exception as exc:
        logger.exception("status error")
        raise HTTPException(status_code=500, detail=str(exc))
