import os
"""
Procurement Router — PHASE PROCUREMENT-01
==========================================
Endpoints for Suppliers / Purchase Requests / Purchase Orders.

Follows the same tenant-isolation + asyncpg direct-connect pattern
used across this backend (see employees_router.py, import_router.py).

API prefix: /api/v1/procurement
Tenant:     resolved from X-Tenant-ID header; falls back to canonical INFRA_OPS
Project/site context mandatory on write operations where applicable.
"""

import uuid
import logging
from datetime import date, datetime
from typing import Optional, List

from fastapi import APIRouter, Header, HTTPException, Query, Body
from fastapi.responses import JSONResponse
import asyncpg

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/procurement", tags=["Procurement"])

CANONICAL_TENANT = "aaaaaaaa-0000-4000-a000-000000000001"

# ─────────────────────────────────────────────────────────────
# DB helpers
# ─────────────────────────────────────────────────────────────

async def _conn():
    return await asyncpg.connect(
        host="localhost", port=5433,
        user="digital", password=os.getenv("DB_PASSWORD", ""),
        database="digital_employees",
    )


def _tid(x_tenant_id: Optional[str]) -> str:
    tid = (x_tenant_id or "").strip()
    if not tid or tid.lower() == "default":
        return CANONICAL_TENANT
    return tid


def _parse_date(v):
    """Convert ISO date string or None to Python date; returns None if unparseable."""
    if v is None:
        return None
    if isinstance(v, date):
        return v
    try:
        return date.fromisoformat(str(v).strip())
    except (ValueError, TypeError):
        return None


def _serial(v):
    """Make asyncpg records JSON-serialisable."""
    if isinstance(v, dict):
        return {k: _serial(vv) for k, vv in v.items()}
    if isinstance(v, list):
        return [_serial(i) for i in v]
    if isinstance(v, (date, datetime)):
        return v.isoformat()
    return v


def _row(r) -> dict:
    return _serial(dict(r)) if r else {}


def _rows(rs) -> list:
    return [_row(r) for r in rs]


# ─────────────────────────────────────────────────────────────
# Context helpers
# ─────────────────────────────────────────────────────────────

async def _next_code(conn, tenant_id: str, kind: str) -> str:
    """Generate PR-YYYYMMDD-NNNN or PO-YYYYMMDD-NNNN."""
    today = date.today().strftime("%Y%m%d")
    table = "purchase_requests" if kind == "PR" else "purchase_orders"
    col   = "request_number"    if kind == "PR" else "po_number"
    count = await conn.fetchval(
        f"SELECT COUNT(*) FROM procurement_core.{table} WHERE tenant_id=$1",
        tenant_id,
    )
    return f"{kind}-{today}-{str(count + 1).zfill(4)}"


# ═══════════════════════════════════════════════════════════════
# SUPPLIERS
# ═══════════════════════════════════════════════════════════════

@router.get("/suppliers")
async def list_suppliers(
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
    status: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    limit: int = Query(100, le=500),
    offset: int = 0,
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        conds = ["tenant_id=$1"]
        params: list = [tid]
        if status:
            params.append(status)
            conds.append(f"status=${len(params)}")
        if search:
            params.append(f"%{search}%")
            conds.append(f"(supplier_name ILIKE ${len(params)} OR supplier_code ILIKE ${len(params)})")
        where = " AND ".join(conds)
        rows = await conn.fetch(
            f"SELECT * FROM procurement_core.suppliers WHERE {where} "
            f"ORDER BY created_at DESC LIMIT ${ len(params)+1 } OFFSET ${ len(params)+2 }",
            *params, limit, offset,
        )
        total = await conn.fetchval(
            f"SELECT COUNT(*) FROM procurement_core.suppliers WHERE {where}",
            *params,
        )
        return {"suppliers": _rows(rows), "total": total}
    finally:
        await conn.close()


@router.post("/suppliers")
async def create_supplier(
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
    body: dict = Body(...),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        row = await conn.fetchrow(
            """
            INSERT INTO procurement_core.suppliers (
                tenant_id, supplier_code, supplier_name, supplier_type,
                phone, email, address, city, country, status,
                evaluation_score, tax_number, contact_person, notes
            ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14)
            RETURNING *
            """,
            tid,
            body.get("supplier_code"),
            body.get("supplier_name", "").strip(),
            body.get("supplier_type", "general"),
            body.get("phone"),
            body.get("email"),
            body.get("address"),
            body.get("city"),
            body.get("country", "LY"),
            body.get("status", "active"),
            body.get("evaluation_score"),
            body.get("tax_number"),
            body.get("contact_person"),
            body.get("notes"),
        )
        log.info("Created supplier id=%s tenant=%s", row["id"], tid)
        return _row(row)
    except asyncpg.UniqueViolationError:
        raise HTTPException(status_code=409, detail="رمز المورّد مكرر")
    finally:
        await conn.close()


@router.put("/suppliers/{supplier_id}")
async def update_supplier(
    supplier_id: int,
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
    body: dict = Body(...),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        row = await conn.fetchrow(
            """
            UPDATE procurement_core.suppliers SET
                supplier_code   = COALESCE($3, supplier_code),
                supplier_name   = COALESCE($4, supplier_name),
                supplier_type   = COALESCE($5, supplier_type),
                phone           = COALESCE($6, phone),
                email           = COALESCE($7, email),
                address         = COALESCE($8, address),
                city            = COALESCE($9, city),
                status          = COALESCE($10, status),
                evaluation_score= COALESCE($11, evaluation_score),
                contact_person  = COALESCE($12, contact_person),
                notes           = COALESCE($13, notes),
                updated_at      = NOW()
            WHERE id=$1 AND tenant_id=$2
            RETURNING *
            """,
            supplier_id, tid,
            body.get("supplier_code"),
            body.get("supplier_name"),
            body.get("supplier_type"),
            body.get("phone"),
            body.get("email"),
            body.get("address"),
            body.get("city"),
            body.get("status"),
            body.get("evaluation_score"),
            body.get("contact_person"),
            body.get("notes"),
        )
        if not row:
            raise HTTPException(status_code=404, detail="المورّد غير موجود")
        return _row(row)
    finally:
        await conn.close()


@router.delete("/suppliers/{supplier_id}")
async def delete_supplier(
    supplier_id: int,
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        # Soft-block: check if linked to any PO
        linked = await conn.fetchval(
            "SELECT COUNT(*) FROM procurement_core.purchase_orders WHERE supplier_id=$1 AND tenant_id=$2",
            supplier_id, tid,
        )
        if linked:
            raise HTTPException(
                status_code=409,
                detail="لا يمكن حذف المورّد — مرتبط بأوامر شراء",
            )
        deleted = await conn.fetchval(
            "DELETE FROM procurement_core.suppliers WHERE id=$1 AND tenant_id=$2 RETURNING id",
            supplier_id, tid,
        )
        if not deleted:
            raise HTTPException(status_code=404, detail="المورّد غير موجود")
        return {"deleted": supplier_id}
    finally:
        await conn.close()


# ═══════════════════════════════════════════════════════════════
# PURCHASE REQUESTS
# ═══════════════════════════════════════════════════════════════

@router.get("/requests")
async def list_requests(
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
    project_id: Optional[int] = Query(None),
    site_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(100, le=500),
    offset: int = 0,
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        conds = ["pr.tenant_id=$1"]
        params: list = [tid]
        if project_id:
            params.append(project_id)
            conds.append(f"pr.project_id=${len(params)}")
        if site_id:
            params.append(site_id)
            conds.append(f"pr.site_id=${len(params)}")
        if status:
            params.append(status)
            conds.append(f"pr.status=${len(params)}")
        where = " AND ".join(conds)
        rows = await conn.fetch(
            f"""
            SELECT pr.*,
                   p.name  AS project_name,
                   s.name  AS site_name,
                   (SELECT json_agg(row_to_json(i)) FROM procurement_core.purchase_request_items i
                    WHERE i.purchase_request_id = pr.id) AS items
            FROM procurement_core.purchase_requests pr
            LEFT JOIN workspace.projects p ON p.id = pr.project_id
            LEFT JOIN workspace.project_sites s ON s.id = pr.site_id
            WHERE {where}
            ORDER BY pr.created_at DESC
            LIMIT ${len(params)+1} OFFSET ${len(params)+2}
            """,
            *params, limit, offset,
        )
        total = await conn.fetchval(
            f"SELECT COUNT(*) FROM procurement_core.purchase_requests pr WHERE {where}",
            *params,
        )
        return {"requests": _rows(rows), "total": total}
    finally:
        await conn.close()


@router.post("/requests")
async def create_request(
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
    body: dict = Body(...),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        rn = await _next_code(conn, tid, "PR")
        row = await conn.fetchrow(
            """
            INSERT INTO procurement_core.purchase_requests (
                tenant_id, project_id, site_id, request_number, title,
                description, request_type, priority, requested_by, department_id,
                asset_id, estimated_cost, status, required_date, notes
            ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15)
            RETURNING *
            """,
            tid,
            body.get("project_id"),
            body.get("site_id"),
            rn,
            body.get("title", "").strip(),
            body.get("description"),
            body.get("request_type", "goods"),
            body.get("priority", "normal"),
            body.get("requested_by"),
            body.get("department_id"),
            body.get("asset_id"),
            body.get("estimated_cost"),
            body.get("status", "draft"),
            _parse_date(body.get("required_date")),
            body.get("notes"),
        )
        pr_id = row["id"]

        # Insert items if provided
        items = body.get("items", [])
        for item in items:
            await conn.execute(
                """
                INSERT INTO procurement_core.purchase_request_items
                    (purchase_request_id, item_name, item_description, quantity, unit, estimated_unit_cost, notes)
                VALUES ($1,$2,$3,$4,$5,$6,$7)
                """,
                pr_id,
                item.get("item_name", ""),
                item.get("item_description"),
                item.get("quantity", 1),
                item.get("unit", "piece"),
                item.get("estimated_unit_cost"),
                item.get("notes"),
            )

        log.info("Created purchase_request id=%s number=%s tenant=%s", pr_id, rn, tid)
        return {**_row(row), "items_count": len(items)}
    finally:
        await conn.close()


@router.put("/requests/{pr_id}")
async def update_request(
    pr_id: int,
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
    body: dict = Body(...),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        row = await conn.fetchrow(
            """
            UPDATE procurement_core.purchase_requests SET
                title           = COALESCE($3, title),
                description     = COALESCE($4, description),
                priority        = COALESCE($5, priority),
                status          = COALESCE($6, status),
                estimated_cost  = COALESCE($7, estimated_cost),
                required_date   = COALESCE($8::date, required_date),
                notes           = COALESCE($9, notes),
                updated_at      = NOW()
            WHERE id=$1 AND tenant_id=$2
            RETURNING *
            """,
            pr_id, tid,
            body.get("title"),
            body.get("description"),
            body.get("priority"),
            body.get("status"),
            body.get("estimated_cost"),
            body.get("required_date"),
            body.get("notes"),
        )
        if not row:
            raise HTTPException(status_code=404, detail="طلب الشراء غير موجود")
        return _row(row)
    finally:
        await conn.close()


# ═══════════════════════════════════════════════════════════════
# PURCHASE ORDERS
# ═══════════════════════════════════════════════════════════════

@router.get("/orders")
async def list_orders(
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
    project_id: Optional[int] = Query(None),
    site_id: Optional[int] = Query(None),
    supplier_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(100, le=500),
    offset: int = 0,
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        conds = ["po.tenant_id=$1"]
        params: list = [tid]
        for val, col in [(project_id, "po.project_id"), (site_id, "po.site_id"), (supplier_id, "po.supplier_id")]:
            if val:
                params.append(val)
                conds.append(f"{col}=${len(params)}")
        if status:
            params.append(status)
            conds.append(f"po.status=${len(params)}")
        where = " AND ".join(conds)
        rows = await conn.fetch(
            f"""
            SELECT po.*,
                   p.name  AS project_name,
                   s.name  AS site_name,
                   sup.supplier_name,
                   pr.request_number AS linked_request_number,
                   (SELECT json_agg(row_to_json(i)) FROM procurement_core.purchase_order_items i
                    WHERE i.purchase_order_id = po.id) AS items
            FROM procurement_core.purchase_orders po
            LEFT JOIN workspace.projects p       ON p.id   = po.project_id
            LEFT JOIN workspace.project_sites s   ON s.id  = po.site_id
            LEFT JOIN procurement_core.suppliers sup ON sup.id = po.supplier_id
            LEFT JOIN procurement_core.purchase_requests pr ON pr.id = po.purchase_request_id
            WHERE {where}
            ORDER BY po.created_at DESC
            LIMIT ${len(params)+1} OFFSET ${len(params)+2}
            """,
            *params, limit, offset,
        )
        total = await conn.fetchval(
            f"SELECT COUNT(*) FROM procurement_core.purchase_orders po WHERE {where}",
            *params,
        )
        return {"orders": _rows(rows), "total": total}
    finally:
        await conn.close()


@router.post("/orders")
async def create_order(
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
    body: dict = Body(...),
):
    tid = _tid(x_tenant_id)
    if not body.get("supplier_id"):
        raise HTTPException(status_code=400, detail="supplier_id مطلوب")
    conn = await _conn()
    try:
        # Verify supplier belongs to tenant
        sup = await conn.fetchrow(
            "SELECT id FROM procurement_core.suppliers WHERE id=$1 AND tenant_id=$2",
            body["supplier_id"], tid,
        )
        if not sup:
            raise HTTPException(status_code=404, detail="المورّد غير موجود")

        pon = await _next_code(conn, tid, "PO")
        row = await conn.fetchrow(
            """
            INSERT INTO procurement_core.purchase_orders (
                tenant_id, project_id, site_id, purchase_request_id, supplier_id,
                po_number, title, description, total_amount, currency,
                status, issued_date, expected_delivery_date, notes
            ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14)
            RETURNING *
            """,
            tid,
            body.get("project_id"),
            body.get("site_id"),
            body.get("purchase_request_id"),
            body["supplier_id"],
            pon,
            body.get("title", "").strip(),
            body.get("description"),
            body.get("total_amount", 0),
            body.get("currency", "LYD"),
            body.get("status", "draft"),
            _parse_date(body.get("issued_date")),
            _parse_date(body.get("expected_delivery_date")),
            body.get("notes"),
        )
        po_id = row["id"]

        # Insert items and recalculate total
        items = body.get("items", [])
        total = 0.0
        for item in items:
            qty = float(item.get("quantity", 1))
            price = float(item.get("unit_price", 0))
            total += qty * price
            await conn.execute(
                """
                INSERT INTO procurement_core.purchase_order_items
                    (purchase_order_id, item_name, item_description, quantity, unit, unit_price, notes)
                VALUES ($1,$2,$3,$4,$5,$6,$7)
                """,
                po_id,
                item.get("item_name", ""),
                item.get("item_description"),
                qty,
                item.get("unit", "piece"),
                price,
                item.get("notes"),
            )

        if items:
            await conn.execute(
                "UPDATE procurement_core.purchase_orders SET total_amount=$1 WHERE id=$2",
                total, po_id,
            )

        log.info("Created purchase_order id=%s number=%s tenant=%s", po_id, pon, tid)
        return {**_row(row), "total_amount": total, "items_count": len(items)}
    except asyncpg.ForeignKeyViolationError as e:
        raise HTTPException(status_code=400, detail=f"خطأ في ربط البيانات: {e}")
    finally:
        await conn.close()


@router.put("/orders/{po_id}")
async def update_order(
    po_id: int,
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
    body: dict = Body(...),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        row = await conn.fetchrow(
            """
            UPDATE procurement_core.purchase_orders SET
                title                   = COALESCE($3, title),
                description             = COALESCE($4, description),
                status                  = COALESCE($5, status),
                total_amount            = COALESCE($6, total_amount),
                currency                = COALESCE($7, currency),
                issued_date             = COALESCE($8::date, issued_date),
                expected_delivery_date  = COALESCE($9::date, expected_delivery_date),
                notes                   = COALESCE($10, notes),
                updated_at              = NOW()
            WHERE id=$1 AND tenant_id=$2
            RETURNING *
            """,
            po_id, tid,
            body.get("title"),
            body.get("description"),
            body.get("status"),
            body.get("total_amount"),
            body.get("currency"),
            body.get("issued_date"),
            body.get("expected_delivery_date"),
            body.get("notes"),
        )
        if not row:
            raise HTTPException(status_code=404, detail="أمر الشراء غير موجود")
        return _row(row)
    finally:
        await conn.close()


# ═══════════════════════════════════════════════════════════════
# CONTEXT LOOKUPS (for frontend dropdowns)
# ═══════════════════════════════════════════════════════════════

@router.get("/projects")
async def list_projects(
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
):
    """Projects dropdown for procurement forms."""
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        rows = await conn.fetch(
            "SELECT id, name, code, status FROM workspace.projects "
            "WHERE tenant_id=$1 AND deleted_at IS NULL ORDER BY name",
            tid,
        )
        return _rows(rows)
    finally:
        await conn.close()


@router.get("/projects/{project_id}/sites")
async def list_sites(
    project_id: int,
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
):
    """Sites dropdown for a given project."""
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        rows = await conn.fetch(
            "SELECT id, name, code, site_type FROM workspace.project_sites "
            "WHERE project_id=$1 AND deleted_at IS NULL ORDER BY name",
            project_id,
        )
        return _rows(rows)
    finally:
        await conn.close()


# ═══════════════════════════════════════════════════════════════
# SUMMARY  (for AI brain + dashboard cards)
# ═══════════════════════════════════════════════════════════════

@router.get("/summary")
async def procurement_summary(
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
    project_id: Optional[int] = Query(None),
    site_id: Optional[int] = Query(None),
):
    """
    Aggregate summary queryable by the AI brain via project/site context.
    Returns key counts and totals for Suppliers / PRs / POs.
    """
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        sup_total = await conn.fetchval(
            "SELECT COUNT(*) FROM procurement_core.suppliers WHERE tenant_id=$1", tid
        )
        sup_active = await conn.fetchval(
            "SELECT COUNT(*) FROM procurement_core.suppliers WHERE tenant_id=$1 AND status='active'", tid
        )

        pr_conds = "tenant_id=$1"
        pr_params: list = [tid]
        if project_id:
            pr_params.append(project_id)
            pr_conds += f" AND project_id=${len(pr_params)}"
        if site_id:
            pr_params.append(site_id)
            pr_conds += f" AND site_id=${len(pr_params)}"

        pr_total   = await conn.fetchval(f"SELECT COUNT(*) FROM procurement_core.purchase_requests WHERE {pr_conds}", *pr_params)
        pr_pending = await conn.fetchval(f"SELECT COUNT(*) FROM procurement_core.purchase_requests WHERE {pr_conds} AND status IN ('draft','submitted','under_review')", *pr_params)
        pr_approved = await conn.fetchval(f"SELECT COUNT(*) FROM procurement_core.purchase_requests WHERE {pr_conds} AND status='approved'", *pr_params)

        po_total  = await conn.fetchval(f"SELECT COUNT(*) FROM procurement_core.purchase_orders WHERE {pr_conds}", *pr_params)
        po_open   = await conn.fetchval(f"SELECT COUNT(*) FROM procurement_core.purchase_orders WHERE {pr_conds} AND status IN ('draft','issued')", *pr_params)
        po_amount = await conn.fetchval(f"SELECT COALESCE(SUM(total_amount),0) FROM procurement_core.purchase_orders WHERE {pr_conds}", *pr_params)

        return {
            "tenant_id": tid,
            "project_id": project_id,
            "site_id": site_id,
            "suppliers": {"total": sup_total, "active": sup_active},
            "purchase_requests": {"total": pr_total, "pending": pr_pending, "approved": pr_approved},
            "purchase_orders": {"total": po_total, "open": po_open, "total_amount": float(po_amount or 0)},
        }
    finally:
        await conn.close()
