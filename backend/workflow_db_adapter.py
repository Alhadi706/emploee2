"""
Workflow DB Adapter
===================
Direct DB access layer for:
  public.workflow_instances
  public.workflow_steps
  public.workflow_templates

Replaces workflow_engine.py for REST endpoints — aligned to ACTUAL DB schema.
workflow_engine.py (791 lines) targets a non-existent schema; this module
provides the same business operations against the tables that exist.

Silently upgrades schema mismatches via Optional fields.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Arabic display labels
# ---------------------------------------------------------------------------

_STATUS_AR: Dict[str, str] = {
    "active":      "نشط",
    "pending":     "في الانتظار",
    "completed":   "مكتمل",
    "cancelled":   "ملغى",
    "in_progress": "جاري",
    "on_hold":     "موقوف",
}


def _label(status: Optional[str]) -> str:
    return _STATUS_AR.get(status or "", status or "")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _enrich_instance(d: Dict) -> Dict:
    d["status_label"] = _label(d.get("status"))
    return d


def _enrich_step(d: Dict) -> Dict:
    d["status_label"] = _label(d.get("status"))
    return d


def _parse_wf_def(raw: Any) -> Dict:
    if isinstance(raw, str):
        try:
            return json.loads(raw)
        except Exception:
            return {}
    return raw or {}


# ---------------------------------------------------------------------------
# Queries
# ---------------------------------------------------------------------------

async def list_instances(
    pool: Any,
    status: Optional[str] = None,
    limit: int = 50,
) -> List[Dict]:
    """List workflow instances joined with their template name."""
    async with pool.acquire() as conn:
        if status:
            rows = await conn.fetch(
                """
                SELECT wi.id, wi.template_id, wi.correspondence_id,
                       wi.status, wi.current_step, wi.started_at,
                       wi.completed_at, wi.sla_breach,
                       wt.name AS template_name, wt.name_ar AS template_name_ar
                FROM workflow_instances wi
                LEFT JOIN workflow_templates wt ON wt.id = wi.template_id
                WHERE wi.status = $1
                ORDER BY wi.started_at DESC LIMIT $2
                """,
                status, limit,
            )
        else:
            rows = await conn.fetch(
                """
                SELECT wi.id, wi.template_id, wi.correspondence_id,
                       wi.status, wi.current_step, wi.started_at,
                       wi.completed_at, wi.sla_breach,
                       wt.name AS template_name, wt.name_ar AS template_name_ar
                FROM workflow_instances wi
                LEFT JOIN workflow_templates wt ON wt.id = wi.template_id
                ORDER BY wi.started_at DESC LIMIT $1
                """,
                limit,
            )
    return [_enrich_instance(dict(r)) for r in rows]


async def get_instance(pool: Any, instance_id: int) -> Optional[Dict]:
    """Return one instance with its workflow_definition and all steps."""
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT wi.id, wi.template_id, wi.correspondence_id,
                   wi.status, wi.current_step, wi.started_at,
                   wi.completed_at, wi.sla_breach,
                   wt.name AS template_name, wt.name_ar AS template_name_ar,
                   wt.workflow_definition
            FROM workflow_instances wi
            LEFT JOIN workflow_templates wt ON wt.id = wi.template_id
            WHERE wi.id = $1
            """,
            instance_id,
        )
        if not row:
            return None

        result = _enrich_instance(dict(row))
        result["workflow_definition"] = _parse_wf_def(result.pop("workflow_definition", None))

        steps = await conn.fetch(
            """
            SELECT id, step_number, step_type, assigned_department,
                   assigned_role, assigned_user, action_taken, notes,
                   started_at, completed_at, duration_hours, status
            FROM workflow_steps
            WHERE workflow_instance_id = $1
            ORDER BY step_number
            """,
            instance_id,
        )
        result["steps"] = [_enrich_step(dict(s)) for s in steps]

    return result


async def list_pending_steps(
    pool: Any,
    role: Optional[str] = None,
    assigned_user: Optional[str] = None,
    limit: int = 50,
) -> List[Dict]:
    """Staff task queue — pending workflow steps with operation context."""
    conditions = ["ws.status = 'pending'"]
    params: list = []

    if role:
        params.append(role)
        conditions.append(f"ws.assigned_role = ${len(params)}")

    if assigned_user:
        params.append(assigned_user)
        conditions.append(f"ws.assigned_user = ${len(params)}")

    params.append(limit)
    where = " AND ".join(conditions)

    async with pool.acquire() as conn:
        rows = await conn.fetch(
            f"""
            SELECT ws.id, ws.workflow_instance_id, ws.step_number,
                   ws.step_type, ws.assigned_department, ws.assigned_role,
                   ws.assigned_user, ws.action_taken, ws.notes,
                   ws.started_at, ws.status,
                   wi.correspondence_id AS operation_id,
                   wt.name AS template_name, wt.name_ar AS template_name_ar
            FROM workflow_steps ws
            JOIN workflow_instances wi ON wi.id = ws.workflow_instance_id
            LEFT JOIN workflow_templates wt ON wt.id = wi.template_id
            WHERE {where}
            ORDER BY ws.started_at ASC LIMIT ${len(params)}
            """,
            *params,
        )
    return [_enrich_step(dict(r)) for r in rows]


async def complete_step(
    pool: Any,
    step_id: int,
    action_taken: str,
    notes: Optional[str] = None,
) -> bool:
    """
    Mark a step completed and advance the instance's current_step counter.

    `action_taken` must be one of the DB-allowed values:
      approve | reject | return | forward | execute | pending
    If a free-text description is supplied, it goes into `notes`.
    Any value outside the allowed list is silently mapped to 'execute'.
    """
    _ALLOWED = {"approve", "reject", "return", "forward", "execute", "pending"}
    if action_taken not in _ALLOWED:
        # move free text to notes, use canonical action
        notes = action_taken if not notes else f"{action_taken} — {notes}"
        action_taken = "execute"

    now = datetime.now()
    async with pool.acquire() as conn:
        step = await conn.fetchrow(
            "SELECT workflow_instance_id, step_number FROM workflow_steps WHERE id = $1",
            step_id,
        )
        if not step:
            return False

        await conn.execute(
            """
            UPDATE workflow_steps
            SET status      = 'completed',
                action_taken = $1,
                notes        = COALESCE($2, notes),
                completed_at = $3
            WHERE id = $4
            """,
            action_taken, notes, now, step_id,
        )

        # Advance instance step counter; mark completed if no more pending steps
        instance_id = step["workflow_instance_id"]
        await conn.execute(
            """
            UPDATE workflow_instances
            SET current_step = current_step + 1
            WHERE id = $1 AND status = 'active'
            """,
            instance_id,
        )

        remaining = await conn.fetchval(
            "SELECT COUNT(*) FROM workflow_steps WHERE workflow_instance_id=$1 AND status='pending'",
            instance_id,
        )
        if remaining == 0:
            await conn.execute(
                "UPDATE workflow_instances SET status='completed', completed_at=$1 WHERE id=$2",
                now, instance_id,
            )
            logger.info("Workflow instance %s completed (all steps done)", instance_id)

    return True


async def list_templates(pool: Any) -> List[Dict]:
    """Return all active workflow templates (without workflow_definition blob)."""
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT id, name, name_ar, description, category,
                   expected_duration_hours, is_active, created_at
            FROM workflow_templates
            WHERE is_active = true
            ORDER BY name
            """
        )
    return [dict(r) for r in rows]
