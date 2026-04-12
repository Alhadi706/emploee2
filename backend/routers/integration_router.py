import os
"""
integration_router.py — PHASE FINAL-INTEGRATION-01
Cross-module notifications, sync, and operational summary.
"""

from fastapi import APIRouter, Header, HTTPException, Query
from typing import Optional
import asyncpg
from datetime import datetime, timezone

DB_DSN = f"postgresql://digital:{os.getenv('DB_PASSWORD', '')}@localhost:5433/digital_employees"
TENANT_DEFAULT = "aaaaaaaa-0000-4000-a000-000000000001"

router = APIRouter(prefix="/api/v1/integration", tags=["Platform Integration"])


# ─────────────────────────────────────────────────────────────
# Helper: upsert a notification
# ─────────────────────────────────────────────────────────────
async def _upsert_notif(conn, tenant_id: str, ntype: str, severity: str,
                        module: str, entity_type: Optional[str], entity_id: Optional[int],
                        ref_code: Optional[str], title: str, message: Optional[str]):
    dedup = f"{tenant_id}:{ntype}:{entity_type}:{entity_id}"
    await conn.execute("""
        INSERT INTO workspace.platform_notifications
            (tenant_id, dedup_key, notification_type, severity, module,
             entity_type, entity_id, ref_code, title, message,
             is_resolved, resolved_at, is_read)
        VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10, FALSE, NULL, FALSE)
        ON CONFLICT (dedup_key) DO UPDATE SET
            title=EXCLUDED.title, message=EXCLUDED.message,
            severity=EXCLUDED.severity, is_resolved=FALSE,
            resolved_at=NULL, is_read=FALSE
    """, tenant_id, dedup, ntype, severity, module,
         entity_type, entity_id, ref_code, title, message)


async def _auto_resolve(conn, tenant_id: str, ntype: str,
                        entity_type: Optional[str], entity_id: Optional[int]):
    dedup = f"{tenant_id}:{ntype}:{entity_type}:{entity_id}"
    await conn.execute("""
        UPDATE workspace.platform_notifications
        SET is_resolved=TRUE, resolved_at=NOW()
        WHERE dedup_key=$1 AND is_resolved=FALSE
    """, dedup)


# ─────────────────────────────────────────────────────────────
# Core scan logic (called by scheduler and /sync endpoint)
# ─────────────────────────────────────────────────────────────
async def run_scan(tenant_id: str = TENANT_DEFAULT) -> dict:
    conn = await asyncpg.connect(DB_DSN)
    try:
        stats = {}

        # ── 1. Pending approvals ──────────────────────────────
        approvals = await conn.fetch("""
            SELECT id, request_number, title,
                   EXTRACT(EPOCH FROM (NOW()-created_at))/3600 AS age_hours
            FROM workflow_core.approval_requests
            WHERE tenant_id=$1 AND status='pending'
        """, tenant_id)
        seen_app = set()
        for a in approvals:
            seen_app.add(a["id"])
            h = float(a["age_hours"] or 0)
            sev = "critical" if h > 48 else "warning" if h > 24 else "info"
            await _upsert_notif(conn, tenant_id, "pending_approval", sev,
                "workflow", "approval_request", a["id"], a["request_number"],
                f"اعتماد معلق: {a['title']}",
                f"في الانتظار منذ {int(h)} ساعة — طلب رقم {a['request_number']}")

        stale = await conn.fetch("""
            SELECT entity_id FROM workspace.platform_notifications
            WHERE tenant_id=$1 AND notification_type='pending_approval' AND is_resolved=FALSE
        """, tenant_id)
        for r in stale:
            if r["entity_id"] not in seen_app:
                await _auto_resolve(conn, tenant_id, "pending_approval", "approval_request", r["entity_id"])
        stats["pending_approvals"] = len(approvals)

        # ── 2. Overdue invoices ───────────────────────────────
        overdue = await conn.fetch("""
            SELECT id, invoice_number, invoice_title, due_date,
                   invoice_amount, currency
            FROM revenue_core.invoices
            WHERE tenant_id=$1 AND status NOT IN ('paid','cancelled')
              AND due_date IS NOT NULL AND due_date < NOW()
        """, tenant_id)
        seen_inv = set()
        for inv in overdue:
            seen_inv.add(inv["id"])
            days = (datetime.now(timezone.utc) - inv["due_date"].replace(tzinfo=timezone.utc)).days
            await _upsert_notif(conn, tenant_id, "overdue_invoice", "critical",
                "revenue", "invoice", inv["id"], inv["invoice_number"],
                f"فاتورة متأخرة: {inv['invoice_title'] or inv['invoice_number']}",
                f"تأخرت {abs(days)} يوم — {inv['invoice_amount']} {inv['currency']}")

        stale_inv = await conn.fetch("""
            SELECT entity_id FROM workspace.platform_notifications
            WHERE tenant_id=$1 AND notification_type='overdue_invoice' AND is_resolved=FALSE
        """, tenant_id)
        for r in stale_inv:
            if r["entity_id"] not in seen_inv:
                await _auto_resolve(conn, tenant_id, "overdue_invoice", "invoice", r["entity_id"])
        stats["overdue_invoices"] = len(overdue)

        # ── 3. Contracts nearing expiry (30 days) ────────────
        expiring = await conn.fetch("""
            SELECT id, contract_number, contract_title, end_date,
                   EXTRACT(DAY FROM (end_date::TIMESTAMPTZ - NOW())) AS days_left
            FROM contracts_core.contracts
            WHERE tenant_id=$1 AND status='active'
              AND end_date BETWEEN NOW() AND NOW()+INTERVAL '30 days'
        """, tenant_id)
        seen_con = set()
        for c in expiring:
            seen_con.add(c["id"])
            dl = int(c["days_left"] or 0)
            sev = "critical" if dl <= 7 else "warning"
            await _upsert_notif(conn, tenant_id, "expiring_contract", sev,
                "contracts", "contract", c["id"], c["contract_number"],
                f"عقد على وشك الانتهاء: {c['contract_title']}",
                f"ينتهي خلال {dl} يوم — رقم العقد {c['contract_number']}")

        stale_con = await conn.fetch("""
            SELECT entity_id FROM workspace.platform_notifications
            WHERE tenant_id=$1 AND notification_type='expiring_contract' AND is_resolved=FALSE
        """, tenant_id)
        for r in stale_con:
            if r["entity_id"] not in seen_con:
                await _auto_resolve(conn, tenant_id, "expiring_contract", "contract", r["entity_id"])
        stats["expiring_contracts"] = len(expiring)

        # ── 4. Low stock items ────────────────────────────────
        low_stock = await conn.fetch("""
            SELECT i.id, i.item_code, i.item_name, i.min_stock_level,
                   COALESCE(SUM(sri.quantity), 0) AS current_qty
            FROM inventory_core.inventory_items i
            LEFT JOIN inventory_core.stock_receipt_items sri
                   ON sri.inventory_item_id = i.id
            WHERE i.tenant_id=$1 AND i.min_stock_level IS NOT NULL AND i.status='active'
            GROUP BY i.id, i.item_code, i.item_name, i.min_stock_level
            HAVING COALESCE(SUM(sri.quantity), 0) < i.min_stock_level
        """, tenant_id)
        seen_ls = set()
        for item in low_stock:
            seen_ls.add(item["id"])
            await _upsert_notif(conn, tenant_id, "low_stock", "warning",
                "inventory", "inventory_item", item["id"], item["item_code"],
                f"مخزون منخفض: {item['item_name']}",
                f"الحالي: {int(item['current_qty'])} — الحد الأدنى: {item['min_stock_level']}")

        stale_ls = await conn.fetch("""
            SELECT entity_id FROM workspace.platform_notifications
            WHERE tenant_id=$1 AND notification_type='low_stock' AND is_resolved=FALSE
        """, tenant_id)
        for r in stale_ls:
            if r["entity_id"] not in seen_ls:
                await _auto_resolve(conn, tenant_id, "low_stock", "inventory_item", r["entity_id"])
        stats["low_stock_items"] = len(low_stock)

        # ── 5. Full positions ─────────────────────────────────
        full_pos = await conn.fetch("""
            SELECT id, position_code, position_name_ar,
                   authorized_headcount, occupied_headcount
            FROM hr_core.positions
            WHERE tenant_id=$1 AND status='active'
              AND authorized_headcount > 0
              AND occupied_headcount >= authorized_headcount
        """, tenant_id)
        seen_fp = set()
        for pos in full_pos:
            seen_fp.add(pos["id"])
            await _upsert_notif(conn, tenant_id, "position_full", "info",
                "hr", "position", pos["id"], pos["position_code"],
                f"منصب مكتمل الشغور: {pos['position_name_ar'] or pos['position_code']}",
                f"مشغول: {pos['occupied_headcount']}/{pos['authorized_headcount']}")

        stale_fp = await conn.fetch("""
            SELECT entity_id FROM workspace.platform_notifications
            WHERE tenant_id=$1 AND notification_type='position_full' AND is_resolved=FALSE
        """, tenant_id)
        for r in stale_fp:
            if r["entity_id"] not in seen_fp:
                await _auto_resolve(conn, tenant_id, "position_full", "position", r["entity_id"])
        stats["full_positions"] = len(full_pos)

        # ── 6. POs stuck in draft/submitted > 5 days ─────────
        stuck_pos = await conn.fetch("""
            SELECT id, po_number, title, status,
                   EXTRACT(EPOCH FROM (NOW()-created_at))/86400 AS age_days
            FROM procurement_core.purchase_orders
            WHERE tenant_id=$1 AND status IN ('draft','submitted')
              AND created_at < NOW() - INTERVAL '5 days'
        """, tenant_id)
        seen_po = set()
        for po in stuck_pos:
            seen_po.add(po["id"])
            sev = "critical" if float(po["age_days"] or 0) > 14 else "warning"
            await _upsert_notif(conn, tenant_id, "stuck_purchase_order", sev,
                "procurement", "purchase_order", po["id"], po["po_number"],
                f"أمر شراء معلق: {po['title'] or po['po_number']}",
                f"في حالة {po['status']} منذ {int(float(po['age_days']))} يوم")

        stale_po = await conn.fetch("""
            SELECT entity_id FROM workspace.platform_notifications
            WHERE tenant_id=$1 AND notification_type='stuck_purchase_order' AND is_resolved=FALSE
        """, tenant_id)
        for r in stale_po:
            if r["entity_id"] not in seen_po:
                await _auto_resolve(conn, tenant_id, "stuck_purchase_order", "purchase_order", r["entity_id"])
        stats["stuck_purchase_orders"] = len(stuck_pos)

        # ── Totals ────────────────────────────────────────────
        stats["total_active"] = await conn.fetchval("""
            SELECT COUNT(*) FROM workspace.platform_notifications
            WHERE tenant_id=$1 AND is_resolved=FALSE
        """, tenant_id)
        stats["critical_count"] = await conn.fetchval("""
            SELECT COUNT(*) FROM workspace.platform_notifications
            WHERE tenant_id=$1 AND is_resolved=FALSE AND severity='critical'
        """, tenant_id)
        stats["unread_count"] = await conn.fetchval("""
            SELECT COUNT(*) FROM workspace.platform_notifications
            WHERE tenant_id=$1 AND is_resolved=FALSE AND is_read=FALSE
        """, tenant_id)
        return stats
    finally:
        await conn.close()


# ─────────────────────────────────────────────────────────────
# API Endpoints
# ─────────────────────────────────────────────────────────────

@router.get("/notifications/unread-count")
async def unread_count(x_tenant_id: str = Header(...)):
    conn = await asyncpg.connect(DB_DSN)
    try:
        total   = await conn.fetchval("SELECT COUNT(*) FROM workspace.platform_notifications WHERE tenant_id=$1 AND is_resolved=FALSE AND is_read=FALSE", x_tenant_id)
        critical= await conn.fetchval("SELECT COUNT(*) FROM workspace.platform_notifications WHERE tenant_id=$1 AND is_resolved=FALSE AND severity='critical'", x_tenant_id)
        warning = await conn.fetchval("SELECT COUNT(*) FROM workspace.platform_notifications WHERE tenant_id=$1 AND is_resolved=FALSE AND severity='warning'", x_tenant_id)
        return {"unread": total, "critical": critical, "warning": warning}
    finally:
        await conn.close()


@router.get("/notifications")
async def list_notifications(
    is_resolved: bool = False,
    severity: Optional[str] = None,
    module: Optional[str] = None,
    limit: int = Query(50, le=200),
    x_tenant_id: str = Header(...)
):
    conn = await asyncpg.connect(DB_DSN)
    try:
        conds  = ["tenant_id=$1", "is_resolved=$2"]
        params = [x_tenant_id, is_resolved]
        i = 3
        if severity:
            conds.append(f"severity=${i}"); params.append(severity); i += 1
        if module:
            conds.append(f"module=${i}"); params.append(module); i += 1
        where = " AND ".join(conds)
        rows = await conn.fetch(
            f"SELECT * FROM workspace.platform_notifications WHERE {where} ORDER BY created_at DESC LIMIT {limit}",
            *params)
        return [dict(r) for r in rows]
    finally:
        await conn.close()


@router.post("/notifications/{notification_id}/read")
async def mark_read(notification_id: int, x_tenant_id: str = Header(...)):
    conn = await asyncpg.connect(DB_DSN)
    try:
        # Auto-resolve completion-type notifications on read — they require no further action
        row = await conn.fetchrow(
            "SELECT notification_type FROM workspace.platform_notifications WHERE id=$1 AND tenant_id=$2",
            notification_id, x_tenant_id)
        if row and row['notification_type'] in ('approval_approved', 'approval_rejected'):
            await conn.execute(
                "UPDATE workspace.platform_notifications SET is_read=TRUE, is_resolved=TRUE, resolved_at=NOW() WHERE id=$1 AND tenant_id=$2",
                notification_id, x_tenant_id)
        else:
            await conn.execute(
                "UPDATE workspace.platform_notifications SET is_read=TRUE WHERE id=$1 AND tenant_id=$2",
                notification_id, x_tenant_id)
        return {"ok": True}
    finally:
        await conn.close()


@router.post("/notifications/{notification_id}/resolve")
async def mark_resolved(notification_id: int, x_tenant_id: str = Header(...)):
    conn = await asyncpg.connect(DB_DSN)
    try:
        await conn.execute(
            "UPDATE workspace.platform_notifications SET is_resolved=TRUE, resolved_at=NOW() WHERE id=$1 AND tenant_id=$2",
            notification_id, x_tenant_id)
        return {"ok": True}
    finally:
        await conn.close()


@router.post("/notifications/read-all")
async def read_all(x_tenant_id: str = Header(...)):
    conn = await asyncpg.connect(DB_DSN)
    try:
        await conn.execute(
            "UPDATE workspace.platform_notifications SET is_read=TRUE WHERE tenant_id=$1 AND is_resolved=FALSE",
            x_tenant_id)
        return {"ok": True}
    finally:
        await conn.close()


@router.post("/sync")
async def trigger_sync(x_tenant_id: str = Header(...)):
    """Manually trigger the cross-module scan and refresh notifications."""
    result = await run_scan(x_tenant_id)
    return {"scanned": True, "timestamp": datetime.now(timezone.utc).isoformat(), **result}


@router.get("/summary")
async def operational_summary(x_tenant_id: str = Header(...)):
    """AI-queryable operational summary across all modules."""
    conn = await asyncpg.connect(DB_DSN)
    try:
        by_module = await conn.fetch("""
            SELECT module, severity, COUNT(*) as cnt
            FROM workspace.platform_notifications
            WHERE tenant_id=$1 AND is_resolved=FALSE
            GROUP BY module, severity
            ORDER BY module, severity
        """, x_tenant_id)

        by_type = await conn.fetch("""
            SELECT notification_type, COUNT(*) as cnt, MAX(severity) as max_severity
            FROM workspace.platform_notifications
            WHERE tenant_id=$1 AND is_resolved=FALSE
            GROUP BY notification_type ORDER BY cnt DESC
        """, x_tenant_id)

        totals = await conn.fetchrow("""
            SELECT
                COUNT(*) FILTER (WHERE NOT is_resolved)          AS total_active,
                COUNT(*) FILTER (WHERE NOT is_resolved AND NOT is_read) AS unread,
                COUNT(*) FILTER (WHERE severity='critical' AND NOT is_resolved) AS critical,
                COUNT(*) FILTER (WHERE severity='warning'  AND NOT is_resolved) AS warning,
                COUNT(*) FILTER (WHERE severity='info'     AND NOT is_resolved) AS info
            FROM workspace.platform_notifications WHERE tenant_id=$1
        """, x_tenant_id)

        return {
            "totals": dict(totals),
            "by_module": [dict(r) for r in by_module],
            "by_type":   [dict(r) for r in by_type],
        }
    finally:
        await conn.close()


@router.get("/pending-actions")
async def pending_actions(x_tenant_id: str = Header(...)):
    """Cross-module list of items needing immediate human attention."""
    conn = await asyncpg.connect(DB_DSN)
    try:
        rows = await conn.fetch("""
            SELECT id, notification_type, severity, module, entity_type,
                   entity_id, ref_code, title, message, created_at
            FROM workspace.platform_notifications
            WHERE tenant_id=$1 AND is_resolved=FALSE
              AND severity IN ('critical','warning')
            ORDER BY
                CASE severity WHEN 'critical' THEN 0 ELSE 1 END,
                created_at ASC
            LIMIT 20
        """, x_tenant_id)
        return [dict(r) for r in rows]
    finally:
        await conn.close()


# ─────────────────────────────────────────────────────────────
# Public helper: create a notification from other routers
# ─────────────────────────────────────────────────────────────
async def create_notification(tenant_id: str, ntype: str, severity: str,
                               module: str, entity_type: Optional[str],
                               entity_id: Optional[int], ref_code: Optional[str],
                               title: str, message: Optional[str] = None):
    """Callable from other routers to insert a notification record."""
    try:
        conn = await asyncpg.connect(DB_DSN)
        try:
            await _upsert_notif(conn, tenant_id, ntype, severity, module,
                                entity_type, entity_id, ref_code, title, message)
        finally:
            await conn.close()
    except Exception:
        pass  # Never let notification failures break the caller
