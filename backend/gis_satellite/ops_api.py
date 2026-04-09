"""
gis_satellite.ops_api — Phase S4 Operational API
=================================================
Orchestration-level endpoints. Sits on top of sat_intel.orchestrator.

These endpoints expose full workflow execution —
not individual indicator computation (that's intelligence_api.py).

Endpoints:
  GET  /satellite/ops/workflows            — list all workflow definitions
  POST /satellite/ops/run                  — execute a workflow for a scene
  GET  /satellite/ops/run/{workflow_key}   — last result for a workflow + scene
"""
from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from sat_intel import orchestrator

logger = logging.getLogger(__name__)

ops_router = APIRouter(prefix="/satellite/ops", tags=["satellite-ops"])


# ── Request models ─────────────────────────────────────────────────────────────


class RunWorkflowRequest(BaseModel):
    workflow_key: str
    scene_uid: str
    compare_scene_uid: Optional[str] = None


# ── Endpoints ──────────────────────────────────────────────────────────────────


@ops_router.get("/workflows")
async def list_workflows() -> Dict[str, Any]:
    """Return all canonical workflow definitions (no DB needed)."""
    try:
        items = orchestrator.list_workflows()
        return {"status": "ok", "count": len(items), "workflows": items}
    except Exception as exc:
        logger.exception("list_workflows error")
        raise HTTPException(status_code=500, detail=str(exc))


@ops_router.post("/run")
async def run_workflow(req: RunWorkflowRequest) -> Dict[str, Any]:
    """
    Execute a full operational workflow for a scene.

    The workflow engine will:
    - compute all relevant indicators (skip those missing bands)
    - run scene comparison if compare_scene_uid is provided
    - derive all configured intelligence outputs

    Returns a complete execution summary.
    """
    try:
        result = orchestrator.run_workflow(
            workflow_key=req.workflow_key,
            scene_uid=req.scene_uid,
            compare_scene_uid=req.compare_scene_uid,
        )
        return {"status": "ok", "run": result}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        logger.exception("run_workflow error")
        raise HTTPException(status_code=500, detail=str(exc))
