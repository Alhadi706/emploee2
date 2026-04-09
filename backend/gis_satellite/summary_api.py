"""
gis_satellite.summary_api — Phase S5 Canonical Intelligence Endpoints
======================================================================
These are the CANONICAL endpoints recommended for all downstream consumers.

They return self-contained intelligence contracts (from sat_intel.contracts)
that include:
  - indicator values
  - intelligence outputs
  - confidence / quality
  - provenance
  - limitations
  - usage_grade

All other satellite endpoints (/satellite/intelligence/*, /satellite/ops/*)
remain operational but serve as lower-level or technical interfaces.

Endpoints:
  GET  /satellite/summary/scene/{scene_uid}     — canonical scene intelligence contract
  POST /satellite/summary/compare               — canonical comparison contract
  GET  /satellite/summary/indicator-semantics   — formal definitions per indicator
  GET  /satellite/summary/output-semantics      — formal definitions per intel output type
  GET  /satellite/summary/api-manifest          — API surface classification registry
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from sat_intel.contracts import build_comparison_summary, build_scene_summary
from sat_intel.semantics import (
    INDICATOR_SEMANTICS,
    INTEL_SEMANTICS,
    get_indicator_semantics,
    get_output_semantics,
)
from gis_satellite.api_manifest import API_MANIFEST, get_manifest_summary

logger = logging.getLogger(__name__)

summary_router = APIRouter(prefix="/satellite/summary", tags=["satellite-summary-canonical"])


# ── Request models ─────────────────────────────────────────────────────────────


class CompareRequest(BaseModel):
    before_uid: str
    after_uid: str
    indicator_types: Optional[List[str]] = None


# ── Scene intelligence summary ─────────────────────────────────────────────────


@summary_router.get("/scene/{scene_uid:path}")
async def scene_intelligence_summary(
    scene_uid: str,
    workflow: str = Query(
        default="environment_summary",
        description="Workflow to run for this scene (default: environment_summary)",
    ),
) -> Dict[str, Any]:
    """
    Canonical consumer endpoint: full intelligence contract for a scene.

    Returns a self-contained summary including:
    - spectral indicators (with quality and validity)
    - intelligence outputs (with semantic level and validity gates)
    - confidence class and operational grade
    - provenance and limitations
    - plain-language summary text

    Recommended for all downstream consumers.
    """
    try:
        summary = build_scene_summary(scene_uid, workflow_key=workflow)
        return {"status": "ok", "summary": summary}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        logger.exception("scene_intelligence_summary error for %s", scene_uid)
        raise HTTPException(status_code=500, detail=str(exc))


# ── Comparison intelligence summary ───────────────────────────────────────────


@summary_router.post("/compare")
async def comparison_intelligence_summary(req: CompareRequest) -> Dict[str, Any]:
    """
    Canonical consumer endpoint: comparison intelligence contract between two scenes.

    Returns a self-contained summary including:
    - per-indicator change signals (with validity gating)
    - comparability assessment (are these scenes truly comparable?)
    - reliable_changes: only changes that passed validity gates
    - provenance, limitations, and usage grade

    Downstream consumers should use 'reliable_changes' for decision-making,
    not the raw 'comparisons' list.
    """
    try:
        summary = build_comparison_summary(
            req.before_uid, req.after_uid, req.indicator_types
        )
        return {"status": "ok", "summary": summary}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        logger.exception("comparison_summary error for %s / %s", req.before_uid, req.after_uid)
        raise HTTPException(status_code=500, detail=str(exc))


# ── Semantic definitions ────────────────────────────────────────────────────────


@summary_router.get("/indicator-semantics")
async def list_indicator_semantics(
    key: Optional[str] = Query(default=None, description="Specific indicator key (optional)"),
) -> Dict[str, Any]:
    """
    Return formal semantic definitions for spectral indicators.

    These definitions explain what each indicator measures, its reliable range,
    and interpretation guidance. Intended for consumers who need to understand
    the meaning behind a value before using it.
    """
    if key:
        return {"status": "ok", "semantics": get_indicator_semantics(key)}
    return {
        "status": "ok",
        "count": len(INDICATOR_SEMANTICS),
        "semantics": {k: get_indicator_semantics(k) for k in INDICATOR_SEMANTICS},
    }


@summary_router.get("/output-semantics")
async def list_output_semantics(
    output_type: Optional[str] = Query(default=None, description="Specific output type (optional)"),
) -> Dict[str, Any]:
    """
    Return formal semantic definitions for intelligence output types.

    Each definition includes:
    - what the output means
    - what inputs feed it
    - semantic level per classification
    - use guidance (what TO do)
    - not_this (what NOT to do — anti-confusion notes)
    - applicable consumer domains
    """
    if output_type:
        return {"status": "ok", "semantics": get_output_semantics(output_type)}
    return {
        "status": "ok",
        "count": len(INTEL_SEMANTICS),
        "semantics": {k: get_output_semantics(k) for k in INTEL_SEMANTICS},
    }


# ── API manifest ────────────────────────────────────────────────────────────────


@summary_router.get("/api-manifest")
async def api_surface_manifest() -> Dict[str, Any]:
    """
    Return the full API surface classification for the satellite intelligence platform.

    Classifies all endpoints as:
      canonical  — recommended for new consumers
      stable     — maintained, not primary
      legacy     — compatibility only, may be deprecated
      internal   — technical/admin, not for consumer use

    Use this to determine which endpoints to integrate with.
    """
    return {
        "status": "ok",
        "manifest": get_manifest_summary(),
        "recommendation": (
            "New consumers should use 'canonical' endpoints only. "
            "Stable endpoints are maintained but not recommended for fresh integrations. "
            "Legacy endpoints will not receive new features. "
            "Internal endpoints should not be called from downstream systems."
        ),
    }
