"""
Workflow Router — aligned to actual DB schema
=============================================
Provides REST endpoints for:
  GET  /api/v1/workflows/health
  GET  /api/v1/workflows/templates
  GET  /api/v1/workflows/instances
  GET  /api/v1/workflows/instances/{id}
  GET  /api/v1/workflows/steps/pending
  POST /api/v1/workflows/steps/{step_id}/complete

Replaces the previous workflow_engine.py-based router which targeted a
non-existent DB schema (workflow_tasks, workflow_stages, tenant_id, etc.).
All queries go directly to the tables that actually exist.
"""
from __future__ import annotations

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional

from core.api_key_auth import require_staff_api_key as require_staff_auth

from db_pool import get_pool as _get_pool
from workflow_db_adapter import (
    list_instances,
    get_instance,
    list_pending_steps,
    complete_step,
    list_templates,
)

router = APIRouter(
    prefix="/api/v1/workflows",
    tags=["workflows"],
)


# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

async def _pool():
    pool = _get_pool()
    if pool is None:
        raise HTTPException(status_code=503, detail="Database pool not ready")
    return pool


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

class CompleteStepRequest(BaseModel):
    action_taken: str = Field(
        "execute",
        description="Action: approve | reject | return | forward | execute. "
                    "Free-text descriptions go in 'notes' and the action defaults to 'execute'.",
    )
    notes: Optional[str] = Field(None, description="Free-text description of work performed")


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

@router.get("/health")
async def workflow_health():
    """Workflow subsystem health — verifies DB connectivity and table access."""
    try:
        pool = await _pool()
        async with pool.acquire() as conn:
            active = await conn.fetchval(
                "SELECT COUNT(*) FROM workflow_instances WHERE status='active'"
            )
            templates = await conn.fetchval(
                "SELECT COUNT(*) FROM workflow_templates WHERE is_active=true"
            )
        return {
            "status": "healthy",
            "active_instances": active,
            "active_templates": templates,
        }
    except Exception as exc:
        return {"status": "unhealthy", "error": str(exc)}


# ---------------------------------------------------------------------------
# Templates
# ---------------------------------------------------------------------------

@router.get("/templates", response_model=List[Dict[str, Any]])
async def get_workflow_templates(_: str = Depends(require_staff_auth)):
    """List all active workflow templates."""
    pool = await _pool()
    return await list_templates(pool)


# ---------------------------------------------------------------------------
# Instances
# ---------------------------------------------------------------------------

@router.get("/instances", response_model=List[Dict[str, Any]])
async def get_workflow_instances(
    _: str = Depends(require_staff_auth),
    status: Optional[str] = Query(
        None,
        description="Filter by status: active | completed | cancelled",
    ),
    limit: int = Query(50, ge=1, le=200, description="Max results"),
):
    """List workflow instances, optionally filtered by status."""
    pool = await _pool()
    return await list_instances(pool, status=status, limit=limit)


@router.get("/instances/{instance_id}", response_model=Dict[str, Any])
async def get_workflow_instance(instance_id: int, _: str = Depends(require_staff_auth)):
    """Get a single workflow instance with all its steps."""
    pool = await _pool()
    result = await get_instance(pool, instance_id)
    if result is None:
        raise HTTPException(
            status_code=404,
            detail=f"Workflow instance {instance_id} not found",
        )
    return result


# ---------------------------------------------------------------------------
# Steps — Staff queue
# ---------------------------------------------------------------------------

@router.get("/steps/pending", response_model=List[Dict[str, Any]])
async def get_pending_steps(
    _: str = Depends(require_staff_auth),
    role: Optional[str] = Query(None, description="Filter by assigned role"),
    assigned_user: Optional[str] = Query(None, description="Filter by assigned user"),
    limit: int = Query(50, ge=1, le=200, description="Max results"),
):
    """
    Staff task queue — all pending workflow steps.

    Filter by `role` (e.g. `منسق_مكتب`) or `assigned_user` (Arabic name).
    Each step includes `operation_id` (the originating citizen report operation).
    """
    pool = await _pool()
    return await list_pending_steps(
        pool, role=role, assigned_user=assigned_user, limit=limit
    )


@router.post("/steps/{step_id}/complete", response_model=Dict[str, Any])
async def complete_workflow_step(step_id: int, req: CompleteStepRequest, _: str = Depends(require_staff_auth)):
    """
    Complete a workflow step.

    Marks the step as `completed`, records `action_taken`, and advances
    the workflow instance's `current_step` counter.
    If no further pending steps remain the instance is marked `completed`.
    """
    pool = await _pool()
    ok = await complete_step(pool, step_id, req.action_taken, req.notes)
    if not ok:
        raise HTTPException(
            status_code=404,
            detail=f"Step {step_id} not found",
        )
    return {"success": True, "step_id": step_id, "status": "completed"}
