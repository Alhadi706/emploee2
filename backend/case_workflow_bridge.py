"""
Case → Workflow Bridge
======================
Bridges citizen report operations to the existing workflow system
(public.workflow_instances + public.workflow_steps) using the
seeded workflow_templates (citizen_incident / maintenance_request /
emergency_response).

This is a THIN bridge — it does NOT replace workflow_engine.py,
it simply creates a workflow_instance + first workflow_step in the
EXISTING DB schema so that operations staff can pick up the case
via the workflow_steps / action_workflows views.

Silently degrades on any failure so that operation creation is never blocked.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

# Maps report urgency to workflow template name
_URGENCY_TEMPLATE_MAP = {
    "CRITICAL": "emergency_response",
    "HIGH": "citizen_incident",
    "MEDIUM": "citizen_incident",
    "LOW": "maintenance_request",
}


async def start_citizen_case_workflow(
    db_pool: Any,
    operation_id: str,
    report_type: str,
    urgency: str,
    description: str,
) -> Optional[int]:
    """
    Create a workflow_instance + first workflow_step for a citizen-reported
    operation, using the existing public.workflow_templates schema.

    Returns the workflow_instance id or None on failure.
    """
    template_name = _URGENCY_TEMPLATE_MAP.get(urgency, "citizen_incident")

    try:
        async with db_pool.acquire() as conn:
            # 1. Look up template
            template = await conn.fetchrow(
                "SELECT id, workflow_definition FROM workflow_templates WHERE name=$1 AND is_active=true",
                template_name,
            )
            if not template:
                # fallback to citizen_incident
                template = await conn.fetchrow(
                    "SELECT id, workflow_definition FROM workflow_templates WHERE name='citizen_incident' AND is_active=true"
                )
            if not template:
                logger.warning("No usable workflow template found for %s", template_name)
                return None

            wf_def = template["workflow_definition"]
            if isinstance(wf_def, str):
                wf_def = json.loads(wf_def)
            steps = wf_def.get("steps", [])
            first_step = steps[0] if steps else {}
            role_name = first_step.get("assigned_role", "منسق_مكتب")

            # 2. Resolve role → actual employee
            #    Workflow roles use underscores (منسق_مكتب), directory uses spaces (مدير صيانة)
            #    Strategy: keyword ILIKE match on first word, then any-active fallback
            assigned_user: Optional[str] = None
            try:
                role_keyword = role_name.replace("_", " ").split()[0] if role_name else ""
                emp = None
                if role_keyword:
                    emp = await conn.fetchrow(
                        """SELECT COALESCE(full_name_ar, full_name) AS name
                           FROM public.v_employee_directory
                           WHERE role_title ILIKE '%' || $1 || '%'
                             AND employment_status = 'active'
                           ORDER BY id LIMIT 1""",
                        role_keyword,
                    )
                if not emp:
                    # Fallback: any active employee (ensures queue is never empty)
                    emp = await conn.fetchrow(
                        """SELECT COALESCE(full_name_ar, full_name) AS name
                           FROM public.v_employee_directory
                           WHERE employment_status = 'active'
                             AND (full_name_ar IS NOT NULL OR full_name IS NOT NULL)
                           ORDER BY id LIMIT 1"""
                    )
                if emp:
                    assigned_user = emp["name"]
            except Exception as _eu:
                logger.debug("Employee lookup skipped: %s", _eu)

            # 3. Create workflow_instance
            #    correspondence_id is INT in DB — leave NULL (operation_id is VARCHAR)
            #    The link from operation → workflow is stored on infrastructure_operations.workflow_instance_id
            wf_id = await conn.fetchval(
                """
                INSERT INTO workflow_instances
                    (template_id, correspondence_id, status, current_step, started_at, sla_breach)
                VALUES ($1, NULL, 'active', 1, $2, false)
                RETURNING id
                """,
                template["id"],
                datetime.now(),
            )

            # 4. Create first workflow_step with resolved assigned_user
            #    Schema: id(serial), workflow_instance_id, step_number, step_type,
            #            assigned_department, assigned_role, assigned_user,
            #            action_taken, notes, started_at, completed_at,
            #            duration_hours, status
            await conn.execute(
                """
                INSERT INTO workflow_steps
                    (workflow_instance_id, step_number, step_type,
                     assigned_department, assigned_role, assigned_user,
                     action_taken, notes, started_at, status)
                VALUES ($1, $2, $3, $4, $5, $6, 'pending', $7, $8, 'pending')
                """,
                wf_id,
                first_step.get("step", 1),
                first_step.get("type", "department"),
                first_step.get("assigned_department", "خدمة_المراجعين"),
                role_name,
                assigned_user,
                f"[auto] {report_type}: {description[:200]}",
                datetime.now(),
            )

            # 5. Update operation: store workflow_instance_id + set stage
            try:
                await conn.execute(
                    """
                    UPDATE infrastructure_operations
                    SET workflow_stage = 'ASSESSED',
                        workflow_instance_id = $2,
                        updated_at = $3
                    WHERE operation_id = $1
                    """,
                    operation_id,
                    wf_id,
                    datetime.now(),
                )
            except Exception:
                pass  # column mismatch acceptable (safe degrade)

            logger.info(
                "Workflow instance %s created (template=%s) for operation %s",
                wf_id, template_name, operation_id,
            )
            return wf_id

    except Exception as exc:
        logger.warning(
            "case_workflow_bridge failed for operation %s: %s",
            operation_id,
            exc,
        )
        return None
