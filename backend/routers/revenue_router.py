import os
"""
Revenue Router — PHASE REVENUE-01
===================================
Customers / Invoices / Collections

Follows the same tenant-isolation + asyncpg direct-connect pattern
used across this backend (accounting_router, contracts_router, procurement_router).

API prefix: /api/v1/revenue
Tenant:     resolved from X-Tenant-ID header; falls back to canonical INFRA_OPS

Invoice statuses:  draft → issued → partial → paid | overdue | cancelled
Collection statuses: recorded → confirmed | cancelled
"""

import logging
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Header, HTTPException, Query, Body
import asyncpg

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/revenue", tags=["Revenue"])

CANONICAL_TENANT = "aaaaaaaa-0000-4000-a000-000000000001"

# ─── DB helpers ────────────────────────────────────────────────────────────────

async def _conn():
    return await asyncpg.connect(
        host="localhost", port=5433,
        user="digital", password=os.getenv("DB_PASSWORD", ""),
        database="digital_employees",
    )

def _tid(x: Optional[str]) -> str:
    t = (x or "").strip()
    return CANONICAL_TENANT if not t or t.lower() == "default" else t

def _parse_date(v):
    if v is None: return None
    if isinstance(v, date): return v
    try:    return date.fromisoformat(str(v).strip())
    except: return None

def _serial(v):
    if isinstance(v, dict):             return {k: _serial(vv) for k, vv in v.items()}
    if isinstance(v, list):             return [_serial(i) for i in v]
    if isinstance(v, (date, datetime)): return v.isoformat()
    if isinstance(v, Decimal):          return float(v)
    return v

def _row(r) -> dict:   return _serial(dict(r)) if r else {}
def _rows(rs) -> list: return [_row(r) for r in rs]

async def _next_code(conn, tid: str, prefix: str, table: str, col: str) -> str:
    today = date.today().strftime("%Y%m%d")
    cnt = await conn.fetchval(
        f"SELECT COUNT(*) FROM {table} WHERE tenant_id=$1", tid
    )
    return f"{prefix}-{today}-{str(cnt + 1).zfill(4)}"

# ══════════════════════════════════════════════════════════════════
# CONTEXT — Projects / Sites (same as other routers)
# ══════════════════════════════════════════════════════════════════

@router.get("/projects")
async def get_projects(x_tenant_id: Optional[str] = Header(None)):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        rows = await conn.fetch(
            "SELECT id, name, code FROM workspace.projects WHERE tenant_id=$1 AND status='active' ORDER BY name",
            tid,
        )
        return _rows(rows)
    finally:
        await conn.close()


@router.get("/sites")
async def get_sites(
    project_id: Optional[int] = Query(None),
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        if project_id:
            rows = await conn.fetch(
                "SELECT id, name, code, project_id FROM workspace.project_sites WHERE project_id=$1 ORDER BY name",
                project_id,
            )
        else:
            rows = await conn.fetch(
                """SELECT ps.id, ps.name, ps.code, ps.project_id
                   FROM workspace.project_sites ps
                   JOIN workspace.projects p ON p.id=ps.project_id
                   WHERE p.tenant_id=$1 ORDER BY ps.name""",
                tid,
            )
        return _rows(rows)
    finally:
        await conn.close()


# ══════════════════════════════════════════════════════════════════
# CUSTOMERS
# ══════════════════════════════════════════════════════════════════

@router.get("/customers")
async def list_customers(
    search: Optional[str]  = Query(None),
    status: Optional[str]  = Query(None),
    customer_type: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        where = ["tenant_id=$1"]
        params: list = [tid]
        p = 2
        if search:
            where.append(f"(customer_name ILIKE ${p} OR customer_code ILIKE ${p} OR phone ILIKE ${p} OR email ILIKE ${p})")
            params.append(f"%{search}%"); p += 1
        if status:
            where.append(f"status=${p}"); params.append(status); p += 1
        if customer_type:
            where.append(f"customer_type=${p}"); params.append(customer_type); p += 1
        w = " AND ".join(where)
        rows  = await conn.fetch(
            f"SELECT * FROM revenue_core.customers WHERE {w} ORDER BY customer_name LIMIT ${p} OFFSET ${p+1}",
            *params, limit, offset
        )
        total = await conn.fetchval(f"SELECT COUNT(*) FROM revenue_core.customers WHERE {w}", *params)
        return {"customers": _rows(rows), "total": total}
    finally:
        await conn.close()


@router.post("/customers")
async def create_customer(
    body: dict = Body(...),
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    name = (body.get("customer_name") or "").strip()
    if not name:
        raise HTTPException(400, "customer_name مطلوب")
    conn = await _conn()
    try:
        code = body.get("customer_code") or await _next_code(conn, tid, "CUS", "revenue_core.customers", "customer_code")
        row = await conn.fetchrow(
            """INSERT INTO revenue_core.customers
               (tenant_id, customer_code, customer_name, customer_type, phone, email, address, status, notes)
               VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9)
               RETURNING *""",
            tid, code, name,
            body.get("customer_type", "entity"),
            body.get("phone"),
            body.get("email"),
            body.get("address"),
            body.get("status", "active"),
            body.get("notes"),
        )
        return _row(row)
    except asyncpg.UniqueViolationError:
        raise HTTPException(409, f"رمز العميل '{code}' مستخدم مسبقاً")
    finally:
        await conn.close()


@router.put("/customers/{cid}")
async def update_customer(
    cid: int,
    body: dict = Body(...),
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        existing = await conn.fetchrow(
            "SELECT id FROM revenue_core.customers WHERE id=$1 AND tenant_id=$2", cid, tid
        )
        if not existing:
            raise HTTPException(404, "العميل غير موجود")
        row = await conn.fetchrow(
            """UPDATE revenue_core.customers SET
               customer_name=$3, customer_type=$4, phone=$5, email=$6,
               address=$7, status=$8, notes=$9, updated_at=NOW()
               WHERE id=$1 AND tenant_id=$2 RETURNING *""",
            cid, tid,
            body.get("customer_name"),
            body.get("customer_type", "entity"),
            body.get("phone"),
            body.get("email"),
            body.get("address"),
            body.get("status", "active"),
            body.get("notes"),
        )
        return _row(row)
    finally:
        await conn.close()


@router.get("/customers/{cid}")
async def get_customer(cid: int, x_tenant_id: Optional[str] = Header(None)):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        row = await conn.fetchrow(
            "SELECT * FROM revenue_core.customers WHERE id=$1 AND tenant_id=$2", cid, tid
        )
        if not row:
            raise HTTPException(404, "العميل غير موجود")
        return _row(row)
    finally:
        await conn.close()


# ══════════════════════════════════════════════════════════════════
# INVOICES
# ══════════════════════════════════════════════════════════════════

@router.get("/invoices")
async def list_invoices(
    search: Optional[str]  = Query(None),
    status: Optional[str]  = Query(None),
    customer_id: Optional[int] = Query(None),
    project_id: Optional[int]  = Query(None),
    site_id: Optional[int]     = Query(None),
    invoice_type: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        where = ["i.tenant_id=$1"]
        params: list = [tid]
        p = 2
        if search:
            where.append(f"(i.invoice_number ILIKE ${p} OR i.invoice_title ILIKE ${p} OR c.customer_name ILIKE ${p})")
            params.append(f"%{search}%"); p += 1
        if status:
            where.append(f"i.status=${p}"); params.append(status); p += 1
        if customer_id:
            where.append(f"i.customer_id=${p}"); params.append(customer_id); p += 1
        if project_id:
            where.append(f"i.project_id=${p}"); params.append(project_id); p += 1
        if site_id:
            where.append(f"i.site_id=${p}"); params.append(site_id); p += 1
        if invoice_type:
            where.append(f"i.invoice_type=${p}"); params.append(invoice_type); p += 1
        w = " AND ".join(where)
        rows = await conn.fetch(
            f"""SELECT i.*,
                    c.customer_name, c.customer_code, c.customer_type AS ctype,
                    pr.name AS project_name,
                    s.name  AS site_name,
                    COALESCE(
                        (SELECT SUM(col.amount_received)
                         FROM revenue_core.collections col
                         WHERE col.invoice_id=i.id AND col.status!='cancelled'), 0
                    ) AS collected_amount
               FROM revenue_core.invoices i
               JOIN revenue_core.customers c ON c.id=i.customer_id
               LEFT JOIN workspace.projects pr ON pr.id=i.project_id
               LEFT JOIN workspace.project_sites s ON s.id=i.site_id
               WHERE {w}
               ORDER BY i.created_at DESC
               LIMIT ${p} OFFSET ${p+1}""",
            *params, limit, offset
        )
        total = await conn.fetchval(
            f"""SELECT COUNT(*) FROM revenue_core.invoices i
                JOIN revenue_core.customers c ON c.id=i.customer_id
                WHERE {w}""",
            *params
        )
        return {"invoices": _rows(rows), "total": total}
    finally:
        await conn.close()


@router.post("/invoices")
async def create_invoice(
    body: dict = Body(...),
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    title = (body.get("invoice_title") or "").strip()
    if not title:
        raise HTTPException(400, "invoice_title مطلوب")
    customer_id = body.get("customer_id")
    if not customer_id:
        raise HTTPException(400, "customer_id مطلوب")
    amount = body.get("invoice_amount", 0)
    if float(amount) < 0:
        raise HTTPException(400, "invoice_amount لا يمكن أن يكون سالباً")
    conn = await _conn()
    try:
        # verify customer belongs to tenant
        cust = await conn.fetchrow(
            "SELECT id FROM revenue_core.customers WHERE id=$1 AND tenant_id=$2", customer_id, tid
        )
        if not cust:
            raise HTTPException(404, "العميل غير موجود")
        inv_num = body.get("invoice_number") or await _next_code(conn, tid, "INV", "revenue_core.invoices", "invoice_number")
        row = await conn.fetchrow(
            """INSERT INTO revenue_core.invoices
               (tenant_id, project_id, site_id, customer_id, invoice_number,
                invoice_title, invoice_type, invoice_amount, currency,
                issue_date, due_date, status, description, notes)
               VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14)
               RETURNING *""",
            tid,
            body.get("project_id"),
            body.get("site_id"),
            customer_id,
            inv_num,
            title,
            body.get("invoice_type", "service"),
            Decimal(str(amount)),
            body.get("currency", "LYD"),
            _parse_date(body.get("issue_date")) or date.today(),
            _parse_date(body.get("due_date")),
            body.get("status", "draft"),
            body.get("description"),
            body.get("notes"),
        )
        return _row(row)
    except asyncpg.UniqueViolationError:
        raise HTTPException(409, f"رقم الفاتورة مستخدم مسبقاً")
    finally:
        await conn.close()


@router.put("/invoices/{iid}")
async def update_invoice(
    iid: int,
    body: dict = Body(...),
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        existing = await conn.fetchrow(
            "SELECT id, status FROM revenue_core.invoices WHERE id=$1 AND tenant_id=$2", iid, tid
        )
        if not existing:
            raise HTTPException(404, "الفاتورة غير موجودة")
        if existing["status"] in ("paid", "cancelled"):
            raise HTTPException(400, f"لا يمكن تعديل فاتورة بحالة '{existing['status']}'")
        amount = body.get("invoice_amount", 0)
        if float(amount) < 0:
            raise HTTPException(400, "invoice_amount لا يمكن أن يكون سالباً")
        row = await conn.fetchrow(
            """UPDATE revenue_core.invoices SET
               project_id=$3, site_id=$4, customer_id=$5, invoice_title=$6,
               invoice_type=$7, invoice_amount=$8, currency=$9,
               issue_date=$10, due_date=$11, status=$12, description=$13, notes=$14,
               updated_at=NOW()
               WHERE id=$1 AND tenant_id=$2 RETURNING *""",
            iid, tid,
            body.get("project_id"),
            body.get("site_id"),
            body.get("customer_id"),
            body.get("invoice_title"),
            body.get("invoice_type", "service"),
            Decimal(str(amount)),
            body.get("currency", "LYD"),
            _parse_date(body.get("issue_date")) or date.today(),
            _parse_date(body.get("due_date")),
            body.get("status", "draft"),
            body.get("description"),
            body.get("notes"),
        )
        return _row(row)
    finally:
        await conn.close()


@router.get("/invoices/{iid}")
async def get_invoice(iid: int, x_tenant_id: Optional[str] = Header(None)):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        row = await conn.fetchrow(
            """SELECT i.*,
                      c.customer_name, c.customer_code,
                      pr.name AS project_name,
                      s.name  AS site_name
               FROM revenue_core.invoices i
               JOIN revenue_core.customers c ON c.id=i.customer_id
               LEFT JOIN workspace.projects pr ON pr.id=i.project_id
               LEFT JOIN workspace.project_sites s ON s.id=i.site_id
               WHERE i.id=$1 AND i.tenant_id=$2""",
            iid, tid
        )
        if not row:
            raise HTTPException(404, "الفاتورة غير موجودة")
        return _row(row)
    finally:
        await conn.close()


# ══════════════════════════════════════════════════════════════════
# COLLECTIONS
# ══════════════════════════════════════════════════════════════════

@router.get("/collections")
async def list_collections(
    search: Optional[str]  = Query(None),
    status: Optional[str]  = Query(None),
    invoice_id: Optional[int] = Query(None),
    project_id: Optional[int] = Query(None),
    site_id: Optional[int]    = Query(None),
    payment_method: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        where = ["col.tenant_id=$1"]
        params: list = [tid]
        p = 2
        if search:
            where.append(f"(col.collection_number ILIKE ${p} OR col.notes ILIKE ${p} OR i.invoice_number ILIKE ${p})")
            params.append(f"%{search}%"); p += 1
        if status:
            where.append(f"col.status=${p}"); params.append(status); p += 1
        if invoice_id:
            where.append(f"col.invoice_id=${p}"); params.append(invoice_id); p += 1
        if project_id:
            where.append(f"col.project_id=${p}"); params.append(project_id); p += 1
        if site_id:
            where.append(f"col.site_id=${p}"); params.append(site_id); p += 1
        if payment_method:
            where.append(f"col.payment_method=${p}"); params.append(payment_method); p += 1
        w = " AND ".join(where)
        rows = await conn.fetch(
            f"""SELECT col.*,
                    i.invoice_number, i.invoice_title, i.invoice_amount, i.currency,
                    c.customer_name,
                    pr.name AS project_name,
                    s.name  AS site_name
               FROM revenue_core.collections col
               JOIN revenue_core.invoices  i  ON i.id=col.invoice_id
               JOIN revenue_core.customers c  ON c.id=i.customer_id
               LEFT JOIN workspace.projects pr ON pr.id=col.project_id
               LEFT JOIN workspace.project_sites s ON s.id=col.site_id
               WHERE {w}
               ORDER BY col.collection_date DESC, col.created_at DESC
               LIMIT ${p} OFFSET ${p+1}""",
            *params, limit, offset
        )
        total = await conn.fetchval(
            f"""SELECT COUNT(*) FROM revenue_core.collections col
                JOIN revenue_core.invoices i ON i.id=col.invoice_id
                WHERE {w}""",
            *params
        )
        return {"collections": _rows(rows), "total": total}
    finally:
        await conn.close()


@router.post("/collections")
async def create_collection(
    body: dict = Body(...),
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    invoice_id = body.get("invoice_id")
    if not invoice_id:
        raise HTTPException(400, "invoice_id مطلوب")
    amount = body.get("amount_received", 0)
    if float(amount) < 0:
        raise HTTPException(400, "amount_received لا يمكن أن يكون سالباً")
    if float(amount) == 0:
        raise HTTPException(400, "amount_received يجب أن يكون أكبر من صفر")
    conn = await _conn()
    try:
        # verify invoice exists and belongs to tenant
        inv = await conn.fetchrow(
            "SELECT id, invoice_amount, status, project_id, site_id FROM revenue_core.invoices WHERE id=$1 AND tenant_id=$2",
            invoice_id, tid
        )
        if not inv:
            raise HTTPException(404, "الفاتورة غير موجودة")
        if inv["status"] == "cancelled":
            raise HTTPException(400, "لا يمكن تسجيل تحصيل على فاتورة ملغاة")

        # Check if collection would exceed invoice total
        already_collected = await conn.fetchval(
            "SELECT COALESCE(SUM(amount_received),0) FROM revenue_core.collections WHERE invoice_id=$1 AND status!='cancelled'",
            invoice_id
        )
        remaining = float(inv["invoice_amount"]) - float(already_collected)
        if float(amount) > remaining + 0.001:
            raise HTTPException(
                400,
                f"المبلغ المدخل ({amount}) يتجاوز المبلغ المتبقي للفاتورة ({remaining:.3f})"
            )

        col_num = body.get("collection_number") or await _next_code(conn, tid, "COL", "revenue_core.collections", "collection_number")
        # use invoice's project/site if not specified
        project_id = body.get("project_id") or inv["project_id"]
        site_id    = body.get("site_id")    or inv["site_id"]

        col_row = await conn.fetchrow(
            """INSERT INTO revenue_core.collections
               (tenant_id, project_id, site_id, invoice_id, collection_number,
                collection_date, amount_received, payment_method, status, notes)
               VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10)
               RETURNING *""",
            tid, project_id, site_id, invoice_id, col_num,
            _parse_date(body.get("collection_date")) or date.today(),
            Decimal(str(amount)),
            body.get("payment_method", "bank_transfer"),
            body.get("status", "recorded"),
            body.get("notes"),
        )

        # ── auto-update invoice status ──────────────────────────────
        new_collected = float(already_collected) + float(amount)
        inv_amount    = float(inv["invoice_amount"])
        if new_collected >= inv_amount - 0.001:
            new_status = "paid"
        elif new_collected > 0:
            new_status = "partial"
        else:
            new_status = inv["status"]

        if new_status != inv["status"]:
            await conn.execute(
                "UPDATE revenue_core.invoices SET status=$1, updated_at=NOW() WHERE id=$2",
                new_status, invoice_id
            )

        return _row(col_row)
    except asyncpg.UniqueViolationError:
        raise HTTPException(409, "رقم التحصيل مستخدم مسبقاً")
    finally:
        await conn.close()


@router.put("/collections/{colid}")
async def update_collection(
    colid: int,
    body: dict = Body(...),
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        existing = await conn.fetchrow(
            "SELECT id, status FROM revenue_core.collections WHERE id=$1 AND tenant_id=$2", colid, tid
        )
        if not existing:
            raise HTTPException(404, "التحصيل غير موجود")
        row = await conn.fetchrow(
            """UPDATE revenue_core.collections SET
               collection_date=$3, payment_method=$4, status=$5, notes=$6, updated_at=NOW()
               WHERE id=$1 AND tenant_id=$2 RETURNING *""",
            colid, tid,
            _parse_date(body.get("collection_date")) or date.today(),
            body.get("payment_method", "bank_transfer"),
            body.get("status", existing["status"]),
            body.get("notes"),
        )
        return _row(row)
    finally:
        await conn.close()


# ══════════════════════════════════════════════════════════════════
# SUMMARY endpoint (for AI brain / dashboard)
# ══════════════════════════════════════════════════════════════════

@router.get("/summary")
async def revenue_summary(
    project_id: Optional[int] = Query(None),
    x_tenant_id: Optional[str] = Header(None),
):
    """AI-readable revenue summary for current tenant/project context."""
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        base_filter = "tenant_id=$1"
        params: list = [tid]
        if project_id:
            base_filter += " AND project_id=$2"
            params.append(project_id)

        stats = await conn.fetchrow(
            f"""SELECT
                COUNT(*) FILTER (WHERE status='draft')    AS draft_count,
                COUNT(*) FILTER (WHERE status='issued')   AS issued_count,
                COUNT(*) FILTER (WHERE status='partial')  AS partial_count,
                COUNT(*) FILTER (WHERE status='paid')     AS paid_count,
                COUNT(*) FILTER (WHERE status='overdue')  AS overdue_count,
                COUNT(*) FILTER (WHERE status='cancelled') AS cancelled_count,
                COALESCE(SUM(invoice_amount) FILTER (WHERE status!='cancelled'), 0) AS total_invoiced,
                COALESCE(SUM(invoice_amount) FILTER (WHERE status='paid'), 0) AS total_paid
               FROM revenue_core.invoices WHERE {base_filter}""",
            *params
        )
        cust_count = await conn.fetchval(
            "SELECT COUNT(*) FROM revenue_core.customers WHERE tenant_id=$1 AND status='active'", tid
        )
        col_total = await conn.fetchval(
            f"""SELECT COALESCE(SUM(amount_received),0)
                FROM revenue_core.collections col
                {'JOIN revenue_core.invoices i ON i.id=col.invoice_id' if project_id else ''}
                WHERE col.tenant_id=$1 AND col.status!='cancelled'
                {'AND col.project_id=$2' if project_id else ''}""",
            *params
        )
        return {
            "active_customers": cust_count,
            "invoices": _row(stats),
            "total_collected": float(col_total),
        }
    finally:
        await conn.close()
