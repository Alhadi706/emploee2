import os
"""
PHASE WORKFLOW-APPROVAL-01
Government-grade multi-level approval workflow
Integrates with: procurement, inventory, accounting
"""
from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel
from typing import Optional
import asyncpg
from datetime import datetime

router = APIRouter(prefix="/api/v1/approval", tags=["approval-workflow"])

DB_DSN = f"postgresql://digital:{os.getenv('DB_PASSWORD', '')}@localhost:5433/digital_employees"

_DEFAULT_TEMPLATES = {
    "purchase_request": [
        (1, "مراجعة المشرف المباشر",    "supervisor"),
        (2, "اعتماد المراقب المالي",     "finance_controller"),
        (3, "موافقة الإدارة",            "management"),
    ],
    "purchase_order": [
        (1, "مراجعة المشرف",            "supervisor"),
        (2, "اعتماد المراقب المالي",     "finance_controller"),
        (3, "موافقة المدير العام",       "director"),
    ],
    "journal_entry": [
        (1, "مراجعة المحاسب الأول",     "supervisor"),
        (2, "اعتماد المراقب المالي",     "finance_controller"),
    ],
    "stock_issue": [
        (1, "موافقة أمين المستودع",     "supervisor"),
    ],
}

ROLE_LABELS = {
    "supervisor":         "المشرف المباشر",
    "finance_controller": "المراقب المالي",
    "management":         "الإدارة",
    "director":           "المدير العام",
}


async def _seed_templates(conn, tenant_id: str):
    for etype, steps in _DEFAULT_TEMPLATES.items():
        for step_order, step_name, role in steps:
            await conn.execute("""
                INSERT INTO workflow_core.workflow_templates
                    (tenant_id, entity_type, step_order, step_name, role_required)
                VALUES ($1,$2,$3,$4,$5)
                ON CONFLICT (tenant_id, entity_type, step_order) DO NOTHING
            """, tenant_id, etype, step_order, step_name, role)


async def _trigger_integration(conn, entity_type: str, entity_id: int, action: str,
                              tenant_id: str = "aaaaaaaa-0000-4000-a000-000000000001",
                              approval_request_id: Optional[int] = None,
                              title: str = ""):
    try:
        if action == "approved":
            if entity_type == "journal_entry":
                await conn.execute(
                    "UPDATE accounting_core.journal_entries SET status='posted', updated_at=NOW() WHERE id=$1 AND status='draft'",
                    entity_id)
            elif entity_type == "purchase_request":
                await conn.execute(
                    "UPDATE procurement_core.purchase_requests SET status='approved', updated_at=NOW() WHERE id=$1",
                    entity_id)
            elif entity_type == "purchase_order":
                await conn.execute(
                    "UPDATE procurement_core.purchase_orders SET status='approved', updated_at=NOW() WHERE id=$1",
                    entity_id)
        elif action == "rejected":
            if entity_type == "purchase_request":
                await conn.execute(
                    "UPDATE procurement_core.purchase_requests SET status='rejected', updated_at=NOW() WHERE id=$1",
                    entity_id)
            elif entity_type == "purchase_order":
                await conn.execute(
                    "UPDATE procurement_core.purchase_orders SET status='rejected', updated_at=NOW() WHERE id=$1",
                    entity_id)

        # ── Emit completion notification & resolve pending one ──
        if approval_request_id:
            # Auto-resolve the "pending_approval" notification
            dedup_pending = f"{tenant_id}:pending_approval:approval_request:{approval_request_id}"
            await conn.execute("""
                UPDATE workspace.platform_notifications
                SET is_resolved=TRUE, resolved_at=NOW()
                WHERE dedup_key=$1 AND is_resolved=FALSE
            """, dedup_pending)
            # Create a completion notification
            emoji = "✅" if action == "approved" else "❌"
            label = "معتمد" if action == "approved" else "مرفوض"
            sev   = "info" if action == "approved" else "warning"
            dedup = f"{tenant_id}:approval_{action}:approval_request:{approval_request_id}"
            await conn.execute("""
                INSERT INTO workspace.platform_notifications
                    (tenant_id, dedup_key, notification_type, severity, module,
                     entity_type, entity_id, title, message, is_resolved, is_read)
                VALUES ($1,$2,$3,$4,'workflow','approval_request',$5,$6,$7, FALSE, FALSE)
                ON CONFLICT (dedup_key) DO NOTHING
            """, tenant_id, dedup, f"approval_{action}", sev,
                 approval_request_id,
                 f"{emoji} طلب {label}: {title}",
                 f"اكتملت دورة الاعتماد — النتيجة: {label}")
    except Exception:
        pass


# Threshold above which stock_issue requires finance_controller approval
STOCK_ISSUE_FINANCE_THRESHOLD = 5000.0

class SubmitBody(BaseModel):
    entity_type:  str
    entity_id:    int
    title:        str
    submitted_by: str
    notes:        Optional[str] = None
    amount:       Optional[float] = None  # used for stock_issue conditional step


class ActionBody(BaseModel):
    action:       str
    performed_by: str
    role:         str
    comments:     Optional[str] = None


class TemplateBody(BaseModel):
    entity_type:   str
    step_order:    int
    step_name:     str
    role_required: str


# ── templates ─────────────────────────────────────────────────────────────────
@router.get("/templates")
async def list_templates(entity_type: Optional[str] = None, x_tenant_id: str = Header(...)):
    conn = await asyncpg.connect(DB_DSN)
    try:
        await _seed_templates(conn, x_tenant_id)
        if entity_type:
            rows = await conn.fetch(
                "SELECT * FROM workflow_core.workflow_templates WHERE tenant_id=$1 AND entity_type=$2 AND is_active=TRUE ORDER BY step_order",
                x_tenant_id, entity_type)
        else:
            rows = await conn.fetch(
                "SELECT * FROM workflow_core.workflow_templates WHERE tenant_id=$1 AND is_active=TRUE ORDER BY entity_type, step_order",
                x_tenant_id)
        return {"templates": [dict(r) for r in rows], "total": len(rows)}
    finally:
        await conn.close()


@router.post("/templates")
async def upsert_template(body: TemplateBody, x_tenant_id: str = Header(...)):
    valid_types = ("purchase_request","purchase_order","journal_entry","stock_issue","contract")
    valid_roles = ("supervisor","finance_controller","management","director")
    if body.entity_type not in valid_types:
        raise HTTPException(400, "نوع الكيان غير صالح")
    if body.role_required not in valid_roles:
        raise HTTPException(400, "الدور غير صالح")
    conn = await asyncpg.connect(DB_DSN)
    try:
        row = await conn.fetchrow("""
            INSERT INTO workflow_core.workflow_templates
                (tenant_id, entity_type, step_order, step_name, role_required)
            VALUES ($1,$2,$3,$4,$5)
            ON CONFLICT (tenant_id, entity_type, step_order)
            DO UPDATE SET step_name=EXCLUDED.step_name, role_required=EXCLUDED.role_required
            RETURNING *
        """, x_tenant_id, body.entity_type, body.step_order, body.step_name, body.role_required)
        return dict(row)
    finally:
        await conn.close()


@router.delete("/templates/{template_id}")
async def delete_template(template_id: int, x_tenant_id: str = Header(...)):
    conn = await asyncpg.connect(DB_DSN)
    try:
        r = await conn.execute(
            "UPDATE workflow_core.workflow_templates SET is_active=FALSE WHERE id=$1 AND tenant_id=$2",
            template_id, x_tenant_id)
        if r == "UPDATE 0":
            raise HTTPException(404, "القالب غير موجود")
        return {"message": "تم حذف خطوة القالب"}
    finally:
        await conn.close()


# ── submit request ────────────────────────────────────────────────────────────
@router.post("/requests")
async def submit_request(body: SubmitBody, x_tenant_id: str = Header(...)):
    valid_types = ("purchase_request","purchase_order","journal_entry","stock_issue","contract")
    if body.entity_type not in valid_types:
        raise HTTPException(400, "نوع الكيان غير صالح")
    conn = await asyncpg.connect(DB_DSN)
    try:
        await _seed_templates(conn, x_tenant_id)

        dup = await conn.fetchval("""
            SELECT id FROM workflow_core.approval_requests
            WHERE tenant_id=$1 AND entity_type=$2 AND entity_id=$3 AND status IN ('pending','returned')
        """, x_tenant_id, body.entity_type, body.entity_id)
        if dup:
            raise HTTPException(400, "يوجد طلب اعتماد نشط لهذا الكيان بالفعل")

        steps = await conn.fetch("""
            SELECT step_order, step_name, role_required
            FROM workflow_core.workflow_templates
            WHERE tenant_id=$1 AND entity_type=$2 AND is_active=TRUE
            ORDER BY step_order
        """, x_tenant_id, body.entity_type)
        if not steps:
            raise HTTPException(400, f"لا يوجد تدفق اعتماد محدد لـ '{body.entity_type}'")

        # ── Fix D: Conditional step for stock_issue above amount threshold ──
        steps = list(steps)
        if (body.entity_type == "stock_issue"
                and body.amount is not None
                and body.amount > STOCK_ISSUE_FINANCE_THRESHOLD):
            # Only add if finance_controller step is not already in the template
            roles_in_template = {s["role_required"] for s in steps}
            if "finance_controller" not in roles_in_template:
                from asyncpg import Record
                # Build a virtual step dict (not inserted into templates — request-level only)
                steps.append({
                    "step_order":    len(steps) + 1,
                    "step_name":     f"اعتماد المراقب المالي (مبلغ {body.amount:,.0f} يتجاوز الحد)",
                    "role_required": "finance_controller",
                })

        count = await conn.fetchval(
            "SELECT COUNT(*) FROM workflow_core.approval_requests WHERE tenant_id=$1", x_tenant_id)
        req_number = f"WF-{datetime.now().strftime('%Y%m%d')}-{int(count)+1:04d}"

        req = await conn.fetchrow("""
            INSERT INTO workflow_core.approval_requests
                (tenant_id,request_number,entity_type,entity_id,title,
                 current_step,total_steps,status,submitted_by,notes)
            VALUES ($1,$2,$3,$4,$5, 1,$6,'pending',$7,$8)
            RETURNING *
        """, x_tenant_id, req_number, body.entity_type, body.entity_id,
            body.title, len(steps), body.submitted_by, body.notes)

        req_id = req["id"]
        for s in steps:
            await conn.execute("""
                INSERT INTO workflow_core.approval_steps
                    (approval_request_id, step_order, step_name, role_required, status)
                VALUES ($1,$2,$3,$4,'pending')
            """, req_id, s["step_order"], s["step_name"], s["role_required"])

        await conn.execute("""
            INSERT INTO workflow_core.approval_history
                (approval_request_id, action, performed_by, notes)
            VALUES ($1,'submitted',$2,$3)
        """, req_id, body.submitted_by, body.notes or f"تقديم طلب: {body.title}")

        return {
            **dict(req),
            "steps_created":    len(steps),
            "first_step_role":  steps[0]["role_required"],
            "first_step_label": ROLE_LABELS.get(steps[0]["role_required"], steps[0]["role_required"]),
        }
    finally:
        await conn.close()


# ── pending for role [BEFORE /{req_id}] ───────────────────────────────────────
@router.get("/requests/pending")
async def pending_by_role(role: Optional[str] = None, x_tenant_id: str = Header(...)):
    conn = await asyncpg.connect(DB_DSN)
    try:
        if role:
            rows = await conn.fetch("""
                SELECT ar.id, ar.request_number, ar.entity_type, ar.entity_id, ar.title,
                       ar.current_step, ar.total_steps, ar.submitted_by, ar.created_at, ar.notes,
                       ast.id AS step_id, ast.step_name, ast.role_required
                FROM workflow_core.approval_requests ar
                JOIN workflow_core.approval_steps ast
                     ON ast.approval_request_id=ar.id AND ast.step_order=ar.current_step
                WHERE ar.tenant_id=$1 AND ar.status='pending' AND ast.role_required=$2
                ORDER BY ar.created_at ASC
            """, x_tenant_id, role)
        else:
            rows = await conn.fetch("""
                SELECT ar.id, ar.request_number, ar.entity_type, ar.entity_id, ar.title,
                       ar.current_step, ar.total_steps, ar.submitted_by, ar.created_at, ar.notes,
                       ast.id AS step_id, ast.step_name, ast.role_required
                FROM workflow_core.approval_requests ar
                JOIN workflow_core.approval_steps ast
                     ON ast.approval_request_id=ar.id AND ast.step_order=ar.current_step
                WHERE ar.tenant_id=$1 AND ar.status='pending'
                ORDER BY ar.created_at ASC
            """, x_tenant_id)
        return {"pending": [dict(r) for r in rows], "total": len(rows)}
    finally:
        await conn.close()


# ── list requests ─────────────────────────────────────────────────────────────
@router.get("/requests")
async def list_requests(
    status: Optional[str] = None,
    entity_type: Optional[str] = None,
    submitted_by: Optional[str] = None,
    x_tenant_id: str = Header(...)
):
    conn = await asyncpg.connect(DB_DSN)
    try:
        conds = ["tenant_id=$1"]; params = [x_tenant_id]; i = 2
        if status:       conds.append(f"status=${i}");       params.append(status);       i += 1
        if entity_type:  conds.append(f"entity_type=${i}");  params.append(entity_type);  i += 1
        if submitted_by: conds.append(f"submitted_by=${i}"); params.append(submitted_by); i += 1
        rows = await conn.fetch(
            f"SELECT * FROM workflow_core.approval_requests WHERE {' AND '.join(conds)} ORDER BY created_at DESC",
            *params)
        return {"requests": [dict(r) for r in rows], "total": len(rows)}
    finally:
        await conn.close()


# ── request detail ────────────────────────────────────────────────────────────
@router.get("/requests/{req_id}")
async def get_request(req_id: int, x_tenant_id: str = Header(...)):
    conn = await asyncpg.connect(DB_DSN)
    try:
        req = await conn.fetchrow(
            "SELECT * FROM workflow_core.approval_requests WHERE id=$1 AND tenant_id=$2",
            req_id, x_tenant_id)
        if not req:
            raise HTTPException(404, "طلب الاعتماد غير موجود")
        steps = await conn.fetch(
            "SELECT * FROM workflow_core.approval_steps WHERE approval_request_id=$1 ORDER BY step_order",
            req_id)
        history = await conn.fetch(
            "SELECT * FROM workflow_core.approval_history WHERE approval_request_id=$1 ORDER BY performed_at",
            req_id)
        return {**dict(req), "steps": [dict(s) for s in steps], "history": [dict(h) for h in history]}
    finally:
        await conn.close()


# ── action: approve / reject / return ─────────────────────────────────────────
@router.post("/requests/{req_id}/action")
async def take_action(req_id: int, body: ActionBody, x_tenant_id: str = Header(...)):
    if body.action not in ("approve","reject","return"):
        raise HTTPException(400, "الإجراء غير صالح — المسموح: approve / reject / return")

    # Fix E: comment is mandatory for reject / return
    if body.action in ("reject", "return") and not (body.comments or "").strip():
        raise HTTPException(
            422,
            "يجب توفير سبب واضح في حقل التعليق عند الرفض أو الإرجاع"
        )

    conn = await asyncpg.connect(DB_DSN)
    try:
        req = await conn.fetchrow(
            "SELECT * FROM workflow_core.approval_requests WHERE id=$1 AND tenant_id=$2",
            req_id, x_tenant_id)
        if not req:
            raise HTTPException(404, "الطلب غير موجود")
        if req["status"] != "pending":
            raise HTTPException(400, f"الطلب في حالة '{req['status']}' — لا يمكن اتخاذ إجراء عليه")

        step = await conn.fetchrow(
            "SELECT * FROM workflow_core.approval_steps WHERE approval_request_id=$1 AND step_order=$2",
            req_id, req["current_step"])
        if not step or step["status"] != "pending":
            raise HTTPException(400, "الخطوة الحالية غير متاحة للتصرف")
        if step["role_required"] != body.role:
            raise HTTPException(403,
                f"هذه الخطوة تتطلب دور '{ROLE_LABELS.get(step['role_required'], step['role_required'])}' "
                f"وليس '{ROLE_LABELS.get(body.role, body.role)}'")

        now = datetime.utcnow()
        status_map = {"approve": "approved", "reject": "rejected", "return": "returned"}
        step_status = status_map[body.action]

        await conn.execute("""
            UPDATE workflow_core.approval_steps
            SET status=$1, action_date=$2, comments=$3, acted_by=$4 WHERE id=$5
        """, step_status, now, body.comments, body.performed_by, step["id"])

        if body.action == "approve" and req["current_step"] < req["total_steps"]:
            new_status = "pending"; new_step = req["current_step"] + 1
        elif body.action == "approve":
            new_status = "approved"; new_step = req["current_step"]
            await _trigger_integration(conn, req["entity_type"], req["entity_id"], "approved",
                tenant_id=req["tenant_id"], approval_request_id=req_id, title=req["title"])
        elif body.action == "reject":
            new_status = "rejected"; new_step = req["current_step"]
            await _trigger_integration(conn, req["entity_type"], req["entity_id"], "rejected",
                tenant_id=req["tenant_id"], approval_request_id=req_id, title=req["title"])
        else:
            new_status = "returned"; new_step = req["current_step"]

        await conn.execute("""
            UPDATE workflow_core.approval_requests
            SET status=$1, current_step=$2, updated_at=$3 WHERE id=$4
        """, new_status, new_step, now, req_id)

        await conn.execute("""
            INSERT INTO workflow_core.approval_history
                (approval_request_id, step_id, action, performed_by, notes)
            VALUES ($1,$2,$3,$4,$5)
        """, req_id, step["id"], step_status, body.performed_by, body.comments)

        msgs = {
            "approve": "تمت الموافقة على الخطوة" + (
                " — الطلب معتمد بالكامل ✅" if new_status == "approved"
                else f" — انتقل إلى الخطوة {new_step} من {req['total_steps']}"
            ),
            "reject": "تم رفض الطلب ❌",
            "return": "تم إعادة الطلب للمراجعة 🔄",
        }
        return {
            "request_id": req_id, "action": body.action,
            "new_status": new_status, "current_step": new_step,
            "message": msgs[body.action],
        }
    finally:
        await conn.close()


# ── cancel ────────────────────────────────────────────────────────────────────
@router.post("/requests/{req_id}/cancel")
async def cancel_request(req_id: int, x_tenant_id: str = Header(...), cancelled_by: str = ""):
    conn = await asyncpg.connect(DB_DSN)
    try:
        req = await conn.fetchrow(
            "SELECT * FROM workflow_core.approval_requests WHERE id=$1 AND tenant_id=$2",
            req_id, x_tenant_id)
        if not req:
            raise HTTPException(404, "الطلب غير موجود")
        if req["status"] not in ("pending","returned"):
            raise HTTPException(400, "لا يمكن إلغاء هذا الطلب في حالته الحالية")
        await conn.execute(
            "UPDATE workflow_core.approval_requests SET status='cancelled', updated_at=NOW() WHERE id=$1", req_id)
        await conn.execute("""
            INSERT INTO workflow_core.approval_history (approval_request_id, action, performed_by, notes)
            VALUES ($1,'cancelled',$2,'إلغاء الطلب')
        """, req_id, cancelled_by or req["submitted_by"])
        return {"message": "تم إلغاء الطلب بنجاح"}
    finally:
        await conn.close()


# ── AI summary ────────────────────────────────────────────────────────────────
@router.get("/summary")
async def summary(x_tenant_id: str = Header(...)):
    conn = await asyncpg.connect(DB_DSN)
    try:
        totals = await conn.fetchrow("""
            SELECT COUNT(*)                                     AS total,
                   COUNT(*) FILTER (WHERE status='pending')    AS pending,
                   COUNT(*) FILTER (WHERE status='approved')   AS approved,
                   COUNT(*) FILTER (WHERE status='rejected')   AS rejected,
                   COUNT(*) FILTER (WHERE status='returned')   AS returned,
                   COUNT(*) FILTER (WHERE status='cancelled')  AS cancelled
            FROM workflow_core.approval_requests WHERE tenant_id=$1
        """, x_tenant_id)
        by_type = await conn.fetch("""
            SELECT entity_type,
                   COUNT(*)                                  AS total,
                   COUNT(*) FILTER (WHERE status='pending')  AS pending
            FROM workflow_core.approval_requests WHERE tenant_id=$1
            GROUP BY entity_type ORDER BY entity_type
        """, x_tenant_id)
        by_role = await conn.fetch("""
            SELECT ast.role_required, COUNT(*) AS pending_count
            FROM workflow_core.approval_steps ast
            JOIN workflow_core.approval_requests ar ON ar.id=ast.approval_request_id
            WHERE ar.tenant_id=$1 AND ar.status='pending'
              AND ast.step_order=ar.current_step AND ast.status='pending'
            GROUP BY ast.role_required ORDER BY pending_count DESC
        """, x_tenant_id)
        return {
            "tenant_id":       x_tenant_id,
            "totals":          dict(totals),
            "by_entity_type":  [dict(r) for r in by_type],
            "pending_by_role": [dict(r) for r in by_role],
        }
    finally:
        await conn.close()
