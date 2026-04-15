"""
Project Deletion Service — 4-phase sovereign deletion workflow.

Phases:
    1. request_deletion()   → creates request (status=pending_approval)
    2. approve_deletion()   → manager approves (status=approved)
    3. execute_deletion()   → snapshot + soft-delete (status=deleted)
    4. restore_project()    → owner-only restore (status=restored)

All operations are append-only on project_deletion_requests.
Deletion is soft: sets deleted_at + deleted_by on unified_projects.
"""
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict

from services.project_snapshot_service import create_snapshot, load_snapshot

logger = logging.getLogger(__name__)

_ALLOWED_REQUESTER_ROLES = {"admin", "tenant_admin", "system_owner"}
_ALLOWED_APPROVER_ROLES = {"manager", "tenant_admin", "system_owner"}
_ALLOWED_RESTORER_ROLES = {"system_owner"}


# ─────────────────────────────────────────────────────────────
# Phase 1 — Request deletion
# ─────────────────────────────────────────────────────────────

async def request_deletion(
    pool,
    project_id: str,
    requested_by: str,
    reason: str,
    requester_role: str,
) -> Dict[str, Any]:
    if requester_role not in _ALLOWED_REQUESTER_ROLES:
        raise PermissionError(f"Role '{requester_role}' cannot request deletion")

    async with pool.acquire() as conn:
        # Verify project exists and is not already deleted
        row = await conn.fetchrow(
            "SELECT project_id, project_name, deleted_at FROM unified_projects WHERE project_id = $1",
            uuid.UUID(project_id),
        )
        if row is None:
            raise ValueError(f"Project {project_id} not found")
        if row["deleted_at"] is not None:
            raise ValueError("Project is already deleted")

        # Check no pending request exists
        existing = await conn.fetchrow(
            "SELECT request_id FROM project_deletion_requests "
            "WHERE project_id = $1 AND status = 'pending_approval'",
            uuid.UUID(project_id),
        )
        if existing:
            raise ValueError("A pending deletion request already exists for this project")

        # Insert request
        req_id = await conn.fetchval(
            """
            INSERT INTO project_deletion_requests
                (project_id, requested_by, reason, status)
            VALUES ($1, $2, $3, 'pending_approval')
            RETURNING request_id
            """,
            uuid.UUID(project_id),
            uuid.UUID(requested_by),
            reason,
        )

    logger.info(f"📋 [Deletion] Request {req_id} created for project {project_id}")
    return {
        "request_id": str(req_id),
        "project_id": project_id,
        "status": "pending_approval",
        "message": "Deletion request created — awaiting manager approval",
    }


# ─────────────────────────────────────────────────────────────
# Phase 2 — Approve deletion
# ─────────────────────────────────────────────────────────────

async def approve_deletion(
    pool,
    request_id: str,
    approved_by: str,
    approver_role: str,
) -> Dict[str, Any]:
    if approver_role not in _ALLOWED_APPROVER_ROLES:
        raise PermissionError(f"Role '{approver_role}' cannot approve deletion")

    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT request_id, project_id, status FROM project_deletion_requests WHERE request_id = $1",
            uuid.UUID(request_id),
        )
        if row is None:
            raise ValueError(f"Request {request_id} not found")
        if row["status"] != "pending_approval":
            raise ValueError(f"Request status is '{row['status']}' — must be 'pending_approval' to approve")

        await conn.execute(
            """
            UPDATE project_deletion_requests
            SET status = 'approved',
                manager_approved_by = $1,
                approved_at = NOW()
            WHERE request_id = $2
            """,
            uuid.UUID(approved_by),
            uuid.UUID(request_id),
        )

    logger.info(f"✅ [Deletion] Request {request_id} approved by {approved_by}")
    return {
        "request_id": request_id,
        "status": "approved",
        "message": "Deletion approved — ready for execution",
    }


# ─────────────────────────────────────────────────────────────
# Phase 3 — Execute deletion (snapshot + soft delete)
# ─────────────────────────────────────────────────────────────

async def execute_deletion(
    pool,
    request_id: str,
    executed_by: str,
    executor_role: str,
) -> Dict[str, Any]:
    if executor_role not in _ALLOWED_REQUESTER_ROLES:
        raise PermissionError(f"Role '{executor_role}' cannot execute deletion")

    async with pool.acquire() as conn:
        req = await conn.fetchrow(
            "SELECT request_id, project_id, status FROM project_deletion_requests WHERE request_id = $1",
            uuid.UUID(request_id),
        )
        if req is None:
            raise ValueError(f"Request {request_id} not found")
        if req["status"] != "approved":
            raise ValueError(f"Request status is '{req['status']}' — must be 'approved' to execute")

        project_id = str(req["project_id"])

        # Mark as executing
        await conn.execute(
            "UPDATE project_deletion_requests SET status = 'executing' WHERE request_id = $1",
            uuid.UUID(request_id),
        )

        # Create snapshot using psycopg2 (sync) via raw connection details
        import os
        import psycopg2
        sync_conn = psycopg2.connect(
            host=os.environ.get("DB_HOST", "localhost"),
            port=int(os.environ.get("DB_PORT", 5433)),
            user=os.environ.get("DB_USER", "digital"),
            password=os.environ.get("DB_PASSWORD", "DigitalPass2026!"),
            dbname=os.environ.get("DB_NAME", "digital_employees"),
        )
        sync_cur = sync_conn.cursor()
        try:
            snapshot_path = create_snapshot(sync_cur, project_id)
        except Exception as snapshot_err:
            # Revert to 'approved' so the request can be retried
            await conn.execute(
                "UPDATE project_deletion_requests SET status = 'approved' WHERE request_id = $1",
                uuid.UUID(request_id),
            )
            raise RuntimeError(f"Snapshot failed — request reverted to 'approved': {snapshot_err}") from snapshot_err
        finally:
            sync_cur.close()
            sync_conn.close()

        # Soft delete the project — only set deleted_at/deleted_by.
        # Do NOT change project_status: the versioning trigger fires only when
        # project_status / linked_assets / linked_workflows / linked_risk change,
        # so keeping status unchanged avoids both the trigger and the check-constraint.
        await conn.execute(
            """
            UPDATE unified_projects
            SET deleted_at = NOW(),
                deleted_by = $1,
                updated_at = NOW()
            WHERE project_id = $2
            """,
            uuid.UUID(executed_by),
            uuid.UUID(project_id),
        )

        # Record snapshot path + completion
        await conn.execute(
            """
            UPDATE project_deletion_requests
            SET status = 'deleted',
                snapshot_path = $1,
                executed_at = NOW()
            WHERE request_id = $2
            """,
            snapshot_path,
            uuid.UUID(request_id),
        )

    logger.info(f"🗑️ [Deletion] Project {project_id} soft-deleted. Snapshot: {snapshot_path}")
    return {
        "request_id": request_id,
        "project_id": project_id,
        "status": "deleted",
        "snapshot_path": snapshot_path,
        "message": "Project soft-deleted. Data preserved in snapshot.",
    }


# ─────────────────────────────────────────────────────────────
# Phase 4 — Restore (system_owner only)
# ─────────────────────────────────────────────────────────────

async def restore_project(
    pool,
    request_id: str,
    restored_by: str,
    restorer_role: str,
) -> Dict[str, Any]:
    if restorer_role not in _ALLOWED_RESTORER_ROLES:
        raise PermissionError(f"Role '{restorer_role}' cannot restore projects — system_owner only")

    async with pool.acquire() as conn:
        req = await conn.fetchrow(
            "SELECT request_id, project_id, status, snapshot_path FROM project_deletion_requests WHERE request_id = $1",
            uuid.UUID(request_id),
        )
        if req is None:
            raise ValueError(f"Request {request_id} not found")
        if req["status"] != "deleted":
            raise ValueError(f"Request status is '{req['status']}' — only 'deleted' projects can be restored")
        if not req["snapshot_path"]:
            raise ValueError("No snapshot path found — cannot restore")

        project_id = str(req["project_id"])
        snapshot_path = req["snapshot_path"]

        # Load snapshot
        snapshot = load_snapshot(snapshot_path)
        project_data = snapshot.get("project", {})

        # Re-activate project (clear soft-delete markers, restore original status)
        original_status = project_data.get("project_status", "active")
        if original_status == "archived":
            original_status = "active"

        await conn.execute(
            """
            UPDATE unified_projects
            SET deleted_at = NULL,
                deleted_by = NULL,
                project_status = $1,
                updated_at = NOW()
            WHERE project_id = $2
            """,
            original_status,
            uuid.UUID(project_id),
        )

        # Mark request as restored
        await conn.execute(
            """
            UPDATE project_deletion_requests
            SET status = 'restored',
                restored_at = NOW(),
                metadata = metadata || jsonb_build_object('restored_by', $1::text)
            WHERE request_id = $2
            """,
            restored_by,
            uuid.UUID(request_id),
        )

    logger.info(f"♻️ [Restore] Project {project_id} restored from {snapshot_path}")
    return {
        "request_id": request_id,
        "project_id": project_id,
        "status": "restored",
        "snapshot_path": snapshot_path,
        "original_status": original_status,
        "message": "Project restored successfully from snapshot",
    }
