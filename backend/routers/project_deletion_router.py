"""
Project Deletion Router — Sovereign 4-phase deletion + restore.

Endpoints:
    POST /api/v1/projects/{project_id}/deletion-request
         → Phase 1: admin requests deletion

    POST /api/v1/projects/deletion-requests/{request_id}/approve
         → Phase 2: manager approves

    POST /api/v1/projects/deletion-requests/{request_id}/execute
         → Phase 3: snapshot + soft delete

    POST /api/v1/projects/deletion-requests/{request_id}/restore
         → Phase 4: system_owner restores from snapshot

    GET  /api/v1/projects/deletion-requests
         → List all deletion requests (admin+ only)
"""
import logging
from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel

from core.api_key_auth import require_staff_api_key

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/projects",
    tags=["Project Deletion"],
    dependencies=[Depends(require_staff_api_key)],
)


# ─────────────────────────────────────────────────────────────
# Request bodies
# ─────────────────────────────────────────────────────────────

class DeletionRequestBody(BaseModel):
    requested_by: str      # UUID of requesting admin
    reason: str
    requester_role: str    # e.g. "admin", "tenant_admin"


class ApprovalBody(BaseModel):
    approved_by: str       # UUID of approving manager
    approver_role: str     # e.g. "manager", "tenant_admin"


class ExecutionBody(BaseModel):
    executed_by: str       # UUID of executor
    executor_role: str


class RestoreBody(BaseModel):
    restored_by: str       # UUID of restorer (must be system_owner)
    restorer_role: str


# ─────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────

async def _get_pool():
    """Resolve async DB pool from db module."""
    try:
        from db import get_pool
        return get_pool()
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"DB pool unavailable: {e}")


def _service_error_to_http(exc: Exception) -> HTTPException:
    if isinstance(exc, PermissionError):
        return HTTPException(status_code=403, detail=str(exc))
    if isinstance(exc, ValueError):
        return HTTPException(status_code=400, detail=str(exc))
    if isinstance(exc, FileNotFoundError):
        return HTTPException(status_code=404, detail=str(exc))
    return HTTPException(status_code=500, detail=f"Internal error: {exc}")


# ─────────────────────────────────────────────────────────────
# Phase 1 — Request deletion
# ─────────────────────────────────────────────────────────────

@router.post("/{project_id}/deletion-request")
async def request_project_deletion(project_id: str, body: DeletionRequestBody):
    """
    Phase 1: Admin requests project deletion.

    Creates a deletion request with status=pending_approval.
    No data is modified at this stage.
    """
    from services.project_deletion_service import request_deletion
    pool = await _get_pool()
    try:
        result = await request_deletion(
            pool=pool,
            project_id=project_id,
            requested_by=body.requested_by,
            reason=body.reason,
            requester_role=body.requester_role,
        )
        return result
    except Exception as e:
        raise _service_error_to_http(e)


# ─────────────────────────────────────────────────────────────
# Phase 2 — Approve deletion
# ─────────────────────────────────────────────────────────────

@router.post("/deletion-requests/{request_id}/approve")
async def approve_project_deletion(request_id: str, body: ApprovalBody):
    """
    Phase 2: Manager approves the deletion request.

    Transitions status: pending_approval → approved.
    """
    from services.project_deletion_service import approve_deletion
    pool = await _get_pool()
    try:
        result = await approve_deletion(
            pool=pool,
            request_id=request_id,
            approved_by=body.approved_by,
            approver_role=body.approver_role,
        )
        return result
    except Exception as e:
        raise _service_error_to_http(e)


# ─────────────────────────────────────────────────────────────
# Phase 3 — Execute deletion
# ─────────────────────────────────────────────────────────────

@router.post("/deletion-requests/{request_id}/execute")
async def execute_project_deletion(request_id: str, body: ExecutionBody):
    """
    Phase 3: Execute approved deletion.

    Steps (atomic intent, not DB transaction across snapshot+update):
        1. Create full JSON snapshot → /backups/projects/
        2. Soft-delete project (sets deleted_at, project_status=archived)
        3. Record snapshot_path + mark request as 'deleted'

    Project data is NEVER hard-deleted. Snapshot is always created first.
    """
    from services.project_deletion_service import execute_deletion
    pool = await _get_pool()
    try:
        result = await execute_deletion(
            pool=pool,
            request_id=request_id,
            executed_by=body.executed_by,
            executor_role=body.executor_role,
        )
        return result
    except Exception as e:
        raise _service_error_to_http(e)


# ─────────────────────────────────────────────────────────────
# Phase 4 — Restore project
# ─────────────────────────────────────────────────────────────

@router.post("/deletion-requests/{request_id}/restore")
async def restore_project_from_snapshot(request_id: str, body: RestoreBody):
    """
    Phase 4: System owner restores a soft-deleted project.

    - Reads snapshot from disk
    - Clears deleted_at / deleted_by on unified_projects
    - Marks request as 'restored'
    """
    from services.project_deletion_service import restore_project
    pool = await _get_pool()
    try:
        result = await restore_project(
            pool=pool,
            request_id=request_id,
            restored_by=body.restored_by,
            restorer_role=body.restorer_role,
        )
        return result
    except Exception as e:
        raise _service_error_to_http(e)


# ─────────────────────────────────────────────────────────────
# List deletion requests
# ─────────────────────────────────────────────────────────────

@router.get("/deletion-requests")
async def list_deletion_requests(status: Optional[str] = None):
    """
    List all deletion requests, optionally filtered by status.

    Status values: pending_approval | approved | executing | deleted | restored | rejected
    """
    pool = await _get_pool()
    try:
        async with pool.acquire() as conn:
            if status:
                rows = await conn.fetch(
                    "SELECT * FROM project_deletion_requests WHERE status = $1 ORDER BY created_at DESC",
                    status,
                )
            else:
                rows = await conn.fetch(
                    "SELECT * FROM project_deletion_requests ORDER BY created_at DESC LIMIT 200"
                )
            results = [dict(r) for r in rows]
            # Serialize UUIDs and timestamps
            for row in results:
                for k, v in row.items():
                    if hasattr(v, "isoformat"):
                        row[k] = v.isoformat()
                    elif not isinstance(v, (str, int, float, bool, dict, list, type(None))):
                        row[k] = str(v)
            return {"total": len(results), "requests": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
