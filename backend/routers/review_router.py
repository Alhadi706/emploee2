"""
Review Router — سير عمل المراجعة والموافقة
============================================
GET  /api/v1/review/pending/{department}
POST /api/v1/review/approve/{asset_id}      (تسلسلي gis→admin→finance)
POST /api/v1/review/reject/{asset_id}
POST /api/v1/review/request-changes/{id}
POST /api/v1/review/edit/{asset_id}         (مع سجل التعديل)
GET  /api/v1/review/status/{asset_id}
GET  /api/v1/review/stats
GET  /api/v1/review/sync-status             (لوحة مراقبة عبر الأقسام)
GET  /api/v1/review/notifications
POST /api/v1/review/notifications/{id}/read
"""

import json, logging
from typing import Optional, Dict, Any
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from asset_types import classify_asset, get_next_review_level, DataCategory

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/review", tags=["Review Workflow"])

# ── Schemas ───────────────────────────────────────────────────────────────────

class ApproveRequest(BaseModel):
    department: str
    notes: Optional[str] = None
    tenant_id: str
    reviewer_id: Optional[str] = "system"

class RejectRequest(BaseModel):
    department: str
    reason: str
    tenant_id: str
    reviewer_id: Optional[str] = "system"

class ChangeRequest(BaseModel):
    department: str
    notes: str
    tenant_id: str
    requested_by: Optional[str] = "system"

class EditRequest(BaseModel):
    department: str
    properties: Dict[str, Any]
    reason: str
    tenant_id: str
    editor_id: Optional[str] = "system"

# ── Constants ─────────────────────────────────────────────────────────────────

_DEPT_APPROVAL_COL    = {"gis": "gis_approved",    "admin": "admin_approved",    "finance": "fin_approved"}
_DEPT_APPROVED_BY_COL = {"gis": "gis_approved_by", "admin": "admin_approved_by", "finance": "fin_approved_by"}
_DEPT_APPROVED_AT_COL = {"gis": "gis_approved_at", "admin": "admin_approved_at", "finance": "fin_approved_at"}
# _DEPT_NEXT removed in Phase 8 — routing is now handled by asset_types.get_next_review_level()

# ── Helpers ───────────────────────────────────────────────────────────────────

def _pool():
    try:
        from main import app
        return app.state.db_pool
    except Exception:
        try:
            from db_pool import get_pool
            return get_pool()
        except Exception as exc:
            raise RuntimeError(f"Cannot get DB pool: {exc}")

async def _notify(dept: str, asset_id: str, event: str, tenant_id: str = "", notes: str = ""):
    try:
        from notifications.notify import notify_department, notify_all_departments
        if dept == "all":
            await notify_all_departments(asset_id, event, tenant_id, notes)
        else:
            await notify_department(dept, asset_id, event, tenant_id, notes)
    except Exception as exc:
        logger.warning(f"notify failed: {exc}")

# ── Endpoints ────────────────────────────────────────────────────────────────

@router.get("/pending/{department}")
async def get_pending_reviews(
    department: str,
    tenant_id: str = Query(...),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    if department not in _DEPT_APPROVAL_COL:
        raise HTTPException(400, f"Department must be one of: {list(_DEPT_APPROVAL_COL)}")
    approval_col = _DEPT_APPROVAL_COL[department]
    pool = _pool()
    try:
        async with pool.acquire() as conn:
            # Phase 8: filter by department's OWN approval flag, not just review_level
            # This shows each department ONLY what they need to approve
            rows = await conn.fetch(
                f"""SELECT COALESCE(asset_id, id::text) as asset_id,
                          asset_name, asset_type, status, source_type,
                          review_status, review_level, reviewed_by, reviewed_at,
                          review_notes, gis_approved, admin_approved, fin_approved,
                          change_requested_by, change_request_notes, created_at, properties
                   FROM workspace.assets
                   WHERE tenant_id=$1 AND review_status='pending_review'
                     AND review_level=$2 AND {approval_col}=FALSE
                     AND deleted_at IS NULL
                   ORDER BY created_at DESC LIMIT $3 OFFSET $4""",
                tenant_id, department, limit, offset,
            )
            total = await conn.fetchval(
                f"""SELECT COUNT(*) FROM workspace.assets
                   WHERE tenant_id=$1 AND review_status='pending_review'
                     AND review_level=$2 AND {approval_col}=FALSE
                     AND deleted_at IS NULL""",
                tenant_id, department,
            )
        return {"success": True, "department": department, "total": total,
                "count": len(rows), "data": [dict(r) for r in rows]}
    except Exception as e:
        logger.error(f"get_pending: {e}")
        raise HTTPException(500, str(e))


@router.post("/approve/{asset_id}")
async def approve_asset(asset_id: str, body: ApproveRequest):
    dept = body.department
    if dept not in _DEPT_APPROVAL_COL:
        raise HTTPException(400, f"Unknown department: {dept}")
    pool = _pool()
    try:
        async with pool.acquire() as conn:
            current = await conn.fetchrow(
                """SELECT review_level, gis_approved, admin_approved, fin_approved, properties
                   FROM workspace.assets
                   WHERE (asset_id=$1 OR id::text=$1) AND tenant_id=$2""",
                asset_id, body.tenant_id,
            )
            if not current:
                raise HTTPException(404, "Asset not found")
            if current["review_level"] != dept:
                raise HTTPException(409,
                    f"الأصل في مرحلة '{current['review_level']}' وليس '{dept}'")

            # ── Phase 8: smart next-level routing ────────────────────────────
            props = current["properties"] or {}
            if isinstance(props, str):
                try:
                    props = json.loads(props)
                except Exception:
                    props = {}
            data_cat_str = props.get("_data_category", "full")
            try:
                category = DataCategory(data_cat_str)
            except ValueError:
                category = DataCategory.FULL

            # ── Sequence Enforcement (Fix C) ──────────────────────────────
            # Finance cannot approve unless all prior departments have approved
            if dept == "finance":
                _needs_gis = data_cat_str in ("full", "gis_admin")
                _needs_admin = data_cat_str in ("full", "admin_finance", "gis_admin")
                if _needs_gis and not current["gis_approved"]:
                    raise HTTPException(409,
                        "تعذّر اعتماد المالية: لم تكتمل مراجعة قسم GIS بعد")
                if _needs_admin and not current["admin_approved"]:
                    raise HTTPException(409,
                        "تعذّر اعتماد المالية: لم تكتمل مراجعة الإدارة بعد")
            # Admin cannot approve if GIS is required and not yet approved
            if dept == "admin" and data_cat_str in ("full", "gis_admin"):
                if not current["gis_approved"]:
                    raise HTTPException(409,
                        "تعذّر اعتماد الإدارة: لم تكتمل مراجعة قسم GIS بعد")

            # Mark this department's approval
            await conn.execute(
                f"""UPDATE workspace.assets
                    SET {_DEPT_APPROVAL_COL[dept]}=TRUE,
                        {_DEPT_APPROVED_BY_COL[dept]}=$1,
                        {_DEPT_APPROVED_AT_COL[dept]}=NOW(),
                        reviewed_by=$1, reviewed_at=NOW(),
                        review_notes=CASE WHEN $2::text IS NOT NULL
                            THEN COALESCE(review_notes||E'\\n---\\n','') || $2::text
                            ELSE review_notes END
                    WHERE (asset_id=$3 OR id::text=$3) AND tenant_id=$4""",
                body.reviewer_id, body.notes, asset_id, body.tenant_id,
            )

            # Compute new approval state
            new_approvals = {
                "gis_approved":   True if dept == "gis"     else current["gis_approved"],
                "admin_approved": True if dept == "admin"   else current["admin_approved"],
                "fin_approved":   True if dept == "finance" else current["fin_approved"],
            }
            next_level = get_next_review_level(category, new_approvals)

            if next_level == "completed":
                await conn.execute(
                    """UPDATE workspace.assets
                       SET review_status='approved', review_level='completed', status='active'
                       WHERE (asset_id=$1 OR id::text=$1) AND tenant_id=$2""",
                    asset_id, body.tenant_id,
                )
                await _notify("all", asset_id, "approved", body.tenant_id)
                return {"success": True, "asset_id": asset_id, "final_status": "approved",
                        "message": "✅ جميع الأقسام وافقت — البيانات أصبحت نشطة.",
                        "data_category": data_cat_str}
            else:
                await conn.execute(
                    "UPDATE workspace.assets SET review_level=$1 WHERE (asset_id=$2 OR id::text=$2) AND tenant_id=$3",
                    next_level, asset_id, body.tenant_id,
                )
                await _notify(next_level, asset_id, "new_pending_review", body.tenant_id, f"وافق {dept}")
                return {"success": True, "asset_id": asset_id, "final_status": "pending_review",
                        "next_reviewer": next_level,
                        "data_category": data_cat_str,
                        "message": f"تمت موافقة {dept}. الإحالة إلى {next_level}."}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))


@router.post("/reject/{asset_id}")
async def reject_asset(asset_id: str, body: RejectRequest):
    if body.department not in _DEPT_APPROVAL_COL:
        raise HTTPException(400, f"Unknown department: {body.department}")
    pool = _pool()
    try:
        async with pool.acquire() as conn:
            await conn.execute(
                """UPDATE workspace.assets
                   SET review_status='rejected', review_level=$1,
                       reviewed_by=$2, reviewed_at=NOW(), review_notes=$3, status='rejected'
                   WHERE (asset_id=$4 OR id::text=$4) AND tenant_id=$5""",
                body.department, body.reviewer_id, body.reason, asset_id, body.tenant_id,
            )
        await _notify("uploader", asset_id, "rejected", body.tenant_id, body.reason)
        return {"success": True, "asset_id": asset_id, "review_status": "rejected",
                "message": f"🚫 رُفض من {body.department}. السبب: {body.reason}"}
    except Exception as e:
        raise HTTPException(500, str(e))


@router.post("/request-changes/{asset_id}")
async def request_changes(asset_id: str, body: ChangeRequest):
    if body.department not in _DEPT_APPROVAL_COL:
        raise HTTPException(400, f"Unknown department: {body.department}")
    pool = _pool()
    try:
        async with pool.acquire() as conn:
            await conn.execute(
                """UPDATE workspace.assets
                   SET review_status='changes_requested',
                       change_requested_by=$1, change_requested_at=NOW(), change_request_notes=$2
                   WHERE (asset_id=$3 OR id::text=$3) AND tenant_id=$4""",
                body.requested_by, body.notes, asset_id, body.tenant_id,
            )
        await _notify("uploader", asset_id, "change_requested", body.tenant_id, body.notes)
        return {"success": True, "asset_id": asset_id, "message": "طُلبت تعديلات."}
    except Exception as e:
        raise HTTPException(500, str(e))


@router.post("/edit/{asset_id}")
async def edit_asset_properties(asset_id: str, body: EditRequest):
    if body.department not in _DEPT_APPROVAL_COL:
        raise HTTPException(400, f"Unknown department: {body.department}")
    pool = _pool()
    try:
        async with pool.acquire() as conn:
            current = await conn.fetchrow(
                """SELECT id, properties, review_status FROM workspace.assets
                   WHERE (asset_id=$1 OR id::text=$1) AND tenant_id=$2""",
                asset_id, body.tenant_id,
            )
            if not current:
                raise HTTPException(404, "Asset not found")
            old_props = current["properties"] or {}
            new_props = {**old_props, **body.properties}
            await conn.execute(
                """INSERT INTO workspace.asset_edit_history
                   (asset_internal_id, asset_id_label, edited_by, edited_by_department,
                    old_properties, new_properties, edit_reason)
                   VALUES ($1,$2,$3,$4,$5::jsonb,$6::jsonb,$7)""",
                current["id"], asset_id, body.editor_id, body.department,
                json.dumps(old_props, default=str), json.dumps(new_props, default=str), body.reason,
            )
            await conn.execute(
                """UPDATE workspace.assets SET properties=$1::jsonb
                   WHERE (asset_id=$2 OR id::text=$2) AND tenant_id=$3""",
                json.dumps(new_props, default=str), asset_id, body.tenant_id,
            )
            if current["review_status"] == "approved":
                reset_col = _DEPT_APPROVAL_COL[body.department]
                await conn.execute(
                    f"""UPDATE workspace.assets SET review_status='pending_review',review_level=$1,{reset_col}=FALSE,status='pending_review'
                       WHERE (asset_id=$2 OR id::text=$2) AND tenant_id=$3""",
                    body.department, asset_id, body.tenant_id,
                )
                await _notify(body.department, asset_id, "needs_re_review", body.tenant_id)
                msg = f"تم التعديل. أُعيد للمراجعة من مرحلة {body.department}."
            else:
                msg = "تم تحديث البيانات."
        return {"success": True, "asset_id": asset_id, "message": msg}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))


@router.get("/status/{asset_id}")
async def get_review_status(asset_id: str, tenant_id: str = Query(...)):
    pool = _pool()
    try:
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                """SELECT COALESCE(asset_id, id::text) as asset_id, id,
                          asset_name, review_status, review_level,
                          gis_approved, gis_approved_by, gis_approved_at,
                          admin_approved, admin_approved_by, admin_approved_at,
                          fin_approved, fin_approved_by, fin_approved_at,
                          reviewed_by, reviewed_at, review_notes,
                          change_requested_by, change_request_notes
                   FROM workspace.assets
                   WHERE (asset_id=$1 OR id::text=$1) AND tenant_id=$2""",
                asset_id, tenant_id,
            )
        if not row:
            raise HTTPException(404, "Asset not found")
        return {"success": True, "data": dict(row)}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))


@router.get("/stats")
async def review_stats(tenant_id: str = Query(...)):
    pool = _pool()
    try:
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT review_status, COUNT(*) as cnt FROM workspace.assets WHERE tenant_id=$1 AND deleted_at IS NULL GROUP BY review_status",
                tenant_id,
            )
        return {"success": True, "tenant_id": tenant_id,
                "stats": {r["review_status"]: r["cnt"] for r in rows}}
    except Exception as e:
        raise HTTPException(500, str(e))


@router.get("/sync-status")
async def sync_status(tenant_id: str = Query(...)):
    """لوحة مراقبة شاملة لحالة البيانات عبر الأقسام"""
    pool = _pool()
    try:
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                """SELECT
                    COUNT(*) AS total,
                    COUNT(*) FILTER (WHERE review_status='pending_review' AND review_level='gis')     AS pending_gis,
                    COUNT(*) FILTER (WHERE review_status='pending_review' AND review_level='admin')   AS pending_admin,
                    COUNT(*) FILTER (WHERE review_status='pending_review' AND review_level='finance') AS pending_finance,
                    COUNT(*) FILTER (WHERE review_status='changes_requested')                         AS changes_requested,
                    COUNT(*) FILTER (WHERE review_status='approved')                                  AS approved,
                    COUNT(*) FILTER (WHERE review_status='rejected')                                  AS rejected,
                    COUNT(*) FILTER (WHERE gis_approved=TRUE)   AS gis_done,
                    COUNT(*) FILTER (WHERE admin_approved=TRUE) AS admin_done,
                    COUNT(*) FILTER (WHERE fin_approved=TRUE)   AS finance_done
                   FROM workspace.assets WHERE tenant_id=$1 AND deleted_at IS NULL""",
                tenant_id,
            )
        return {"success": True, "tenant_id": tenant_id, "data": dict(row)}
    except Exception as e:
        raise HTTPException(500, str(e))


@router.get("/notifications")
async def get_notifications(
    department: str = Query(...),
    tenant_id: str = Query(...),
    unread_only: bool = Query(False),
    limit: int = Query(30, ge=1, le=100),
):
    pool = _pool()
    try:
        async with pool.acquire() as conn:
            await conn.execute(
                """CREATE TABLE IF NOT EXISTS workspace.workflow_notifications (
                    id BIGSERIAL PRIMARY KEY, tenant_id VARCHAR(100), department VARCHAR(50),
                    asset_id VARCHAR(100), event VARCHAR(80), message TEXT, notes TEXT,
                    is_read BOOLEAN DEFAULT FALSE, created_at TIMESTAMPTZ DEFAULT NOW()
                )"""
            )
            q = """SELECT id, asset_id, event, message, notes, is_read, created_at
                   FROM workspace.workflow_notifications
                   WHERE tenant_id=$1 AND (department=$2 OR department='all')"""
            params: list = [tenant_id, department]
            if unread_only:
                q += " AND is_read=FALSE"
            q += f" ORDER BY created_at DESC LIMIT ${len(params)+1}"
            params.append(limit)
            rows = await conn.fetch(q, *params)
        return {"success": True, "count": len(rows), "data": [dict(r) for r in rows]}
    except Exception as e:
        raise HTTPException(500, str(e))


@router.post("/notifications/{notification_id}/read")
async def mark_notification_read(notification_id: int, tenant_id: str = Query(...)):
    pool = _pool()
    try:
        async with pool.acquire() as conn:
            await conn.execute(
                "UPDATE workspace.workflow_notifications SET is_read=TRUE WHERE id=$1 AND tenant_id=$2",
                notification_id, tenant_id,
            )
        return {"success": True}
    except Exception as e:
        raise HTTPException(500, str(e))


# ── Phase 7: Auto-Matching ────────────────────────────────────────────────────

@router.post("/auto-match/{asset_internal_id}")
async def auto_match_asset(
    asset_internal_id: str,
    tenant_id: str = Query(...),
):
    """
    تشغيل المطابقة الذكية على أصل واحد.
    يفحص: تكرار الاسم • تعارض الموقع • انحراف عدد الموظفين • انحراف الميزانية.
    إذا اجتاز كل الفحوصات → يُعتمد تلقائيًا.
    """
    from services.matching_engine import matching_engine

    try:
        result = await matching_engine.match_asset(asset_internal_id, tenant_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        logger.error(f"auto-match error: {exc}")
        raise HTTPException(status_code=500, detail=str(exc))

    result_dict = result.to_dict()

    pool = _pool()
    async with pool.acquire() as conn:
        # Persist matching audit log
        await conn.execute(
            """
            INSERT INTO workspace.matching_audit
                (asset_internal_id, asset_id_label, match_results, auto_approvable)
            VALUES ($1, $2, $3::jsonb, $4)
            """,
            asset_internal_id,
            result.asset_id_label,
            json.dumps(result_dict),
            result.auto_approvable,
        )

        if result.auto_approvable:
            # Auto-approve: advance through all three stages at once
            await conn.execute(
                """
                UPDATE workspace.assets
                SET review_status   = 'approved',
                    review_level    = 'completed',
                    gis_approved    = TRUE,
                    admin_approved  = TRUE,
                    fin_approved    = TRUE,
                    gis_approved_by = 'auto_match',
                    gis_approved_at = NOW(),
                    admin_approved_by = 'auto_match',
                    admin_approved_at = NOW(),
                    fin_approved_by = 'auto_match',
                    fin_approved_at = NOW(),
                    review_notes = COALESCE(review_notes, '') ||
                                   E'\n✅ اعتماد تلقائي — جميع فحوصات المطابقة اجتازت بنجاح'
                WHERE id = $1
                """,
                asset_internal_id,
            )
            await _notify("all", result.asset_id_label, "approved", tenant_id,
                          "اعتماد تلقائي بواسطة محرك المطابقة")
        else:
            # Store match results inside properties for reviewer dashboard
            await conn.execute(
                """
                UPDATE workspace.assets
                SET properties = properties ||
                    jsonb_build_object('_auto_match_results', $1::jsonb)
                WHERE id = $2
                """,
                json.dumps(result_dict),
                asset_internal_id,
            )

    return result_dict


@router.post("/auto-match/batch/pending")
async def auto_match_all_pending(
    tenant_id: str = Query(...),
    limit: int = Query(50, ge=1, le=200),
):
    """
    تشغيل المطابقة الذكية على جميع الأصول التي تنتظر مراجعة GIS.
    مفيد عند الاستيراد الجماعي.
    """
    from services.matching_engine import matching_engine

    pool = _pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT id FROM workspace.assets
            WHERE review_status = 'pending_review'
              AND (tenant_id = $1 OR $1 = '')
              AND deleted_at IS NULL
            ORDER BY created_at
            LIMIT $2
            """,
            tenant_id,
            limit,
        )

    ids = [str(r["id"]) for r in rows]
    if not ids:
        return {"processed": 0, "auto_approved": 0, "requires_review": 0, "results": []}

    auto_approved = 0
    requires_review = 0
    summaries = []

    for aid in ids:
        try:
            result = await matching_engine.match_asset(aid, tenant_id)
            result_dict = result.to_dict()
            pool = _pool()
            async with pool.acquire() as conn:
                await conn.execute(
                    """INSERT INTO workspace.matching_audit
                           (asset_internal_id, asset_id_label, match_results, auto_approvable)
                       VALUES ($1, $2, $3::jsonb, $4)""",
                    aid, result.asset_id_label, json.dumps(result_dict), result.auto_approvable,
                )
                if result.auto_approvable:
                    await conn.execute(
                        """UPDATE workspace.assets
                           SET review_status='approved', review_level='completed',
                               gis_approved=TRUE, admin_approved=TRUE, fin_approved=TRUE,
                               gis_approved_by='auto_match', gis_approved_at=NOW(),
                               admin_approved_by='auto_match', admin_approved_at=NOW(),
                               fin_approved_by='auto_match', fin_approved_at=NOW()
                           WHERE id=$1""",
                        aid,
                    )
                    auto_approved += 1
                else:
                    await conn.execute(
                        """UPDATE workspace.assets
                           SET properties = properties ||
                               jsonb_build_object('_auto_match_results', $1::jsonb)
                           WHERE id=$2""",
                        json.dumps(result_dict), aid,
                    )
                    requires_review += 1
            summaries.append({
                "asset_id": result.asset_id_label,
                "name": result.asset_name,
                "auto_approvable": result.auto_approvable,
                "recommendations": result.recommendations,
            })
        except Exception as exc:
            logger.warning(f"batch auto-match failed for {aid}: {exc}")
            requires_review += 1
            summaries.append({"asset_id": aid, "error": str(exc)})

    return {
        "processed": len(ids),
        "auto_approved": auto_approved,
        "requires_review": requires_review,
        "results": summaries,
    }
