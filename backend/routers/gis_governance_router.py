"""
GIS Layer Governance Router
Manages layer ownership, visibility scope, edit policy, publish status, and audit trail.
All endpoints are tenant-safe and require tenant_id query parameter.
"""
import os
import json
from typing import Optional, List
import psycopg2
from psycopg2.extras import RealDictCursor
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/gis/governance", tags=["GIS Layer Governance"])


def _get_db():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5433")),
        database=os.getenv("DB_NAME", "digital_employees"),
        user=os.getenv("DB_USER", "digital"),
        password=os.getenv("DB_PASSWORD", ""),
        cursor_factory=RealDictCursor,
    )


# ── Pydantic models ────────────────────────────────────────────────────────────

class LayerVisibilityUpdate(BaseModel):
    layer_id: str
    visibility_scope: str          # private | shared_selected | organization_wide
    allowed_departments: List[str] = []
    changed_by: str = "system"

class LayerPublishUpdate(BaseModel):
    layer_id: str
    publish_status: str            # draft | reviewed | published
    changed_by: str = "system"
    change_summary: Optional[str] = None

class LayerEditPolicyUpdate(BaseModel):
    layer_id: str
    edit_policy: str               # owner_only | owner_plus_approved
    changed_by: str = "system"


# ── Helpers ────────────────────────────────────────────────────────────────────

def _record_audit(cur, layer_id: str, tenant_id: str, changed_by: str,
                  field: str, old_val: str, new_val: str, summary: str = ""):
    cur.execute("""
        INSERT INTO workspace.layer_governance_audit
            (layer_id, tenant_id, changed_by, field_changed, old_value, new_value, change_summary)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """, (layer_id, tenant_id, changed_by, field, old_val, new_val, summary))


# ── Endpoints ──────────────────────────────────────────────────────────────────

@router.get("/layers")
async def list_layers_with_governance(
    tenant_id: str = Query(..., description="Tenant ID"),
    department: Optional[str] = Query(None, description="Filter by department"),
    publish_status: Optional[str] = Query(None, description="Filter: draft|reviewed|published"),
    requesting_dept: Optional[str] = Query(None, description="Department requesting access — filters by visibility"),
):
    """
    Return all layers with governance metadata.
    If requesting_dept is provided, filters to layers that department is allowed to see.
    """
    conn = _get_db()
    try:
        cur = conn.cursor()

        base_query = """
            SELECT
                l.id, l.name, l.layer_type, l.description,
                l.owner_department, l.visibility_scope,
                l.edit_policy, l.publish_status,
                l.is_base_layer, l.geometry_type,
                l.department, l.status, l.created_at,
                COALESCE(
                    (SELECT array_agg(lvt.department)
                     FROM workspace.layer_visible_to lvt
                     WHERE lvt.layer_id = l.id),
                    ARRAY[]::text[]
                ) AS visible_to_departments
            FROM workspace.layers l
            WHERE (l.tenant_id = %s OR l.tenant_id IS NULL)
              AND l.deleted_at IS NULL
        """
        params = [tenant_id]

        if department:
            base_query += " AND l.owner_department = %s"
            params.append(department)
        if publish_status:
            base_query += " AND l.publish_status = %s"
            params.append(publish_status)
        if requesting_dept:
            base_query += """
              AND (
                l.visibility_scope = 'organization_wide'
                OR l.owner_department = %s
                OR (l.visibility_scope = 'shared_selected' AND EXISTS (
                    SELECT 1 FROM workspace.layer_visible_to lvt
                    WHERE lvt.layer_id = l.id AND lvt.department = %s
                ))
              )
            """
            params.extend([requesting_dept, requesting_dept])

        base_query += " ORDER BY l.is_base_layer DESC, l.created_at DESC LIMIT 500"

        cur.execute(base_query, params)
        rows = cur.fetchall()

        return {
            "tenant_id": tenant_id,
            "total": len(rows),
            "layers": [dict(r) for r in rows],
        }
    finally:
        conn.close()


@router.get("/layers/{layer_id}")
async def get_layer_governance(
    layer_id: str,
    tenant_id: str = Query(...),
):
    """Return full governance detail for a specific layer"""
    conn = _get_db()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT l.*,
                COALESCE(
                    (SELECT array_agg(lvt.department)
                     FROM workspace.layer_visible_to lvt
                     WHERE lvt.layer_id = l.id),
                    ARRAY[]::text[]
                ) AS visible_to_departments
            FROM workspace.layers l
            WHERE l.id = %s AND (l.tenant_id = %s OR l.tenant_id IS NULL)
        """, (layer_id, tenant_id))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Layer not found")
        return dict(row)
    finally:
        conn.close()


@router.put("/layers/{layer_id}/visibility")
async def update_layer_visibility(
    layer_id: str,
    body: LayerVisibilityUpdate,
    tenant_id: str = Query(...),
):
    """
    Update layer visibility scope.
    For shared_selected, body.allowed_departments lists the permitted departments.
    Logs to layer_governance_audit.
    """
    conn = _get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT visibility_scope FROM workspace.layers WHERE id = %s AND (tenant_id=%s OR tenant_id IS NULL)",
            (layer_id, tenant_id)
        )
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Layer not found")

        old_scope = row["visibility_scope"]
        cur.execute(
            "UPDATE workspace.layers SET visibility_scope=%s, updated_at=now() WHERE id=%s",
            (body.visibility_scope, layer_id)
        )

        # Update visible_to table
        if body.visibility_scope == "shared_selected":
            cur.execute("DELETE FROM workspace.layer_visible_to WHERE layer_id=%s", (layer_id,))
            for dept in body.allowed_departments:
                cur.execute(
                    "INSERT INTO workspace.layer_visible_to (layer_id, department, granted_by) VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",
                    (layer_id, dept, body.changed_by)
                )
        elif body.visibility_scope in ("private", "organization_wide"):
            cur.execute("DELETE FROM workspace.layer_visible_to WHERE layer_id=%s", (layer_id,))

        _record_audit(cur, layer_id, tenant_id, body.changed_by,
                      "visibility_scope", old_scope, body.visibility_scope,
                      f"Visibility changed to {body.visibility_scope}")
        conn.commit()
        return {"status": "ok", "layer_id": layer_id, "visibility_scope": body.visibility_scope}
    finally:
        conn.close()


@router.put("/layers/{layer_id}/publish")
async def update_layer_publish_status(
    layer_id: str,
    body: LayerPublishUpdate,
    tenant_id: str = Query(...),
):
    """
    Advance or rollback publish lifecycle: draft → reviewed → published.
    Records audit trail for every transition.
    """
    valid_transitions = {
        "draft": ["reviewed"],
        "reviewed": ["published", "draft"],
        "published": ["reviewed"],
    }
    conn = _get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT publish_status, name, owner_department FROM workspace.layers WHERE id=%s AND (tenant_id=%s OR tenant_id IS NULL)",
            (layer_id, tenant_id)
        )
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Layer not found")

        current = row["publish_status"]
        if body.publish_status not in valid_transitions.get(current, []):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid transition: {current} → {body.publish_status}. Allowed: {valid_transitions.get(current,[])}",
            )

        cur.execute(
            "UPDATE workspace.layers SET publish_status=%s, updated_at=now() WHERE id=%s",
            (body.publish_status, layer_id)
        )
        summary = body.change_summary or f"Layer '{row['name']}' moved from {current} to {body.publish_status}"
        _record_audit(cur, layer_id, tenant_id, body.changed_by,
                      "publish_status", current, body.publish_status, summary)
        conn.commit()
        return {"status": "ok", "layer_id": layer_id, "publish_status": body.publish_status, "audit_recorded": True}
    finally:
        conn.close()


@router.put("/layers/{layer_id}/edit-policy")
async def update_layer_edit_policy(
    layer_id: str,
    body: LayerEditPolicyUpdate,
    tenant_id: str = Query(...),
):
    """Update who can edit the layer."""
    conn = _get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT edit_policy FROM workspace.layers WHERE id=%s AND (tenant_id=%s OR tenant_id IS NULL)",
            (layer_id, tenant_id)
        )
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Layer not found")

        old_policy = row["edit_policy"]
        cur.execute(
            "UPDATE workspace.layers SET edit_policy=%s, updated_at=now() WHERE id=%s",
            (body.edit_policy, layer_id)
        )
        _record_audit(cur, layer_id, tenant_id, body.changed_by,
                      "edit_policy", old_policy, body.edit_policy,
                      f"Edit policy changed to {body.edit_policy}")
        conn.commit()
        return {"status": "ok", "layer_id": layer_id, "edit_policy": body.edit_policy}
    finally:
        conn.close()


@router.get("/layers/{layer_id}/audit")
async def get_layer_audit(
    layer_id: str,
    tenant_id: str = Query(...),
):
    """Return full audit trail for a layer (lifecycle changes)."""
    conn = _get_db()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT id, changed_by, changed_at, field_changed,
                   old_value, new_value, change_summary
            FROM workspace.layer_governance_audit
            WHERE layer_id = %s AND (tenant_id = %s OR tenant_id IS NULL)
            ORDER BY changed_at DESC
            LIMIT 200
        """, (layer_id, tenant_id))
        rows = cur.fetchall()
        return {"layer_id": layer_id, "audit_count": len(rows), "audit": [dict(r) for r in rows]}
    finally:
        conn.close()


@router.get("/permissions/check")
async def check_layer_permission(
    layer_id: str = Query(...),
    tenant_id: str = Query(...),
    requesting_dept: str = Query(...),
    action: str = Query("view", description="view | edit"),
):
    """
    Returns whether a department is allowed to view or edit a layer.
    Rules:
      - view:  organization_wide → all; shared_selected → check layer_visible_to; private → owner only
      - edit:  owner_only → only owner_department; owner_plus_approved → check layer_permissions
    """
    conn = _get_db()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT owner_department, visibility_scope, edit_policy, publish_status
            FROM workspace.layers
            WHERE id=%s AND (tenant_id=%s OR tenant_id IS NULL)
        """, (layer_id, tenant_id))
        layer = cur.fetchone()
        if not layer:
            raise HTTPException(status_code=404, detail="Layer not found")

        allowed = False
        reason  = ""

        if action == "view":
            if layer["visibility_scope"] == "organization_wide":
                allowed = True; reason = "organization_wide layer"
            elif layer["visibility_scope"] == "private":
                allowed = (requesting_dept == layer["owner_department"])
                reason = "private — owner access only"
            elif layer["visibility_scope"] == "shared_selected":
                cur.execute(
                    "SELECT 1 FROM workspace.layer_visible_to WHERE layer_id=%s AND department=%s",
                    (layer_id, requesting_dept)
                )
                allowed = cur.fetchone() is not None or requesting_dept == layer["owner_department"]
                reason = "shared_selected — department in allowed list" if allowed else "shared_selected — department not in list"

        elif action == "edit":
            if layer["edit_policy"] == "owner_only":
                allowed = (requesting_dept == layer["owner_department"])
                reason = "owner_only edit policy"
            elif layer["edit_policy"] == "owner_plus_approved":
                if requesting_dept == layer["owner_department"]:
                    allowed = True; reason = "owner"
                else:
                    cur.execute("""
                        SELECT 1 FROM workspace.layer_permissions
                        WHERE layer_id=%s AND role IN ('editor','admin') AND status='active'
                    """, (layer_id,))
                    allowed = cur.fetchone() is not None
                    reason = "approved editor" if allowed else "not approved for edit"

        return {
            "layer_id": layer_id,
            "requesting_dept": requesting_dept,
            "action": action,
            "allowed": allowed,
            "reason": reason,
            "layer_publish_status": layer["publish_status"],
        }
    finally:
        conn.close()


@router.get("/satellite/pipeline")
async def get_satellite_pipeline(
    tenant_id: str = Query(...),
    requesting_dept: Optional[str] = Query(None),
    data_category: Optional[str] = Query(None, description="raw | processed"),
):
    """
    Return satellite data separated by pipeline stage (raw vs processed).
    If requesting_dept provided, filters to datasets the department is permitted to access.
    """
    conn = _get_db()
    try:
        cur = conn.cursor()

        query = """
            SELECT id, capture_date, satellite_name, coverage_area, band_type,
                   data_category, processing_status, resolution_m, cloud_coverage_pct,
                   allowed_departments, created_at
            FROM gis_data.satellite_data
            WHERE tenant_id = %s
        """
        params = [tenant_id]

        if data_category:
            query += " AND data_category = %s"
            params.append(data_category)

        if requesting_dept:
            query += " AND (allowed_departments @> ARRAY[%s]::text[] OR allowed_departments IS NULL)"
            params.append(requesting_dept)

        query += " ORDER BY capture_date DESC LIMIT 200"
        cur.execute(query, params)
        rows = cur.fetchall()

        raw_count  = sum(1 for r in rows if r["data_category"] == "raw")
        proc_count = sum(1 for r in rows if r["data_category"] == "processed")

        return {
            "tenant_id": tenant_id,
            "total": len(rows),
            "raw_count": raw_count,
            "processed_count": proc_count,
            "datasets": [dict(r) for r in rows],
        }
    finally:
        conn.close()


@router.get("/summary")
async def governance_summary(tenant_id: str = Query(...)):
    """Dashboard summary: layer counts by publish_status and department"""
    conn = _get_db()
    try:
        cur = conn.cursor()

        cur.execute("""
            SELECT
                COALESCE(owner_department, department, 'unassigned') AS dept,
                publish_status,
                COUNT(*) AS cnt
            FROM workspace.layers
            WHERE (tenant_id=%s OR tenant_id IS NULL) AND deleted_at IS NULL
            GROUP BY 1,2
            ORDER BY 1,2
        """, (tenant_id,))
        by_dept = cur.fetchall()

        cur.execute("""
            SELECT COUNT(*) AS total,
                   SUM(CASE WHEN is_base_layer THEN 1 ELSE 0 END) AS base,
                   SUM(CASE WHEN publish_status='published' THEN 1 ELSE 0 END) AS published,
                   SUM(CASE WHEN publish_status='reviewed' THEN 1 ELSE 0 END) AS reviewed,
                   SUM(CASE WHEN publish_status='draft' THEN 1 ELSE 0 END) AS draft
            FROM workspace.layers
            WHERE (tenant_id=%s OR tenant_id IS NULL) AND deleted_at IS NULL
        """, (tenant_id,))
        totals = cur.fetchone()

        cur.execute("""
            SELECT data_category, COUNT(*) AS cnt
            FROM gis_data.satellite_data
            WHERE tenant_id=%s
            GROUP BY data_category
        """, (tenant_id,))
        satellite = cur.fetchall()

        return {
            "layers": dict(totals) if totals else {},
            "by_department": [dict(r) for r in by_dept],
            "satellite_pipeline": [dict(r) for r in satellite],
        }
    finally:
        conn.close()
