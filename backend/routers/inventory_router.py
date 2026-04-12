import os
"""
Inventory Router — PHASE INVENTORY-01
======================================
Warehouses · Inventory Items · Stock Receipts · Stock Issues · Balance

API prefix: /api/v1/inventory
Tenant:     resolved from X-Tenant-ID header; fallback to canonical INFRA_OPS
"""

import logging
from datetime import date, datetime
from typing import Optional

from fastapi import APIRouter, Header, HTTPException, Query
import asyncpg

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/inventory", tags=["Inventory"])

CANONICAL_TENANT = "aaaaaaaa-0000-4000-a000-000000000001"

# ─── DB helpers ───────────────────────────────────────────────────────────────

async def _conn():
    return await asyncpg.connect(
        host="localhost", port=5433,
        user="digital", password=os.getenv("DB_PASSWORD", ""),
        database="digital_employees",
    )

def _tid(x: Optional[str]) -> str:
    t = (x or "").strip()
    return CANONICAL_TENANT if not t or t.lower() == "default" else t

def _serial(v):
    if isinstance(v, dict):   return {k: _serial(vv) for k, vv in v.items()}
    if isinstance(v, list):   return [_serial(i) for i in v]
    if isinstance(v, (date, datetime)): return v.isoformat()
    return v

def _row(r) -> dict:  return _serial(dict(r)) if r else {}
def _rows(rs) -> list: return [_row(r) for r in rs]

def _parse_date(v) -> date:
    """تحويل string أو date إلى date object"""
    if v is None: return date.today()
    if isinstance(v, date): return v
    try: return date.fromisoformat(str(v))
    except Exception: return date.today()

async def _next_code(conn, tid: str, kind: str) -> str:
    today = date.today().strftime("%Y%m%d")
    tbl = {"WH": "warehouses", "SR": "stock_receipts", "SI": "stock_issues", "II": "inventory_items"}[kind]
    col = {"WH": "warehouse_code", "SR": "receipt_number", "SI": "issue_number", "II": "item_code"}[kind]
    cnt = await conn.fetchval(
        f"SELECT COUNT(*) FROM inventory_core.{tbl} WHERE tenant_id=$1", tid
    )
    prefix = {"WH": "WH", "SR": "SR", "SI": "SI", "II": "ITEM"}[kind]
    return f"{prefix}-{today}-{str(cnt + 1).zfill(4)}"

# ─── Context (projects / sites / warehouses) ──────────────────────────────────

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


@router.get("/projects/{project_id}/sites")
async def get_sites(project_id: int, x_tenant_id: Optional[str] = Header(None)):
    conn = await _conn()
    try:
        rows = await conn.fetch(
            "SELECT id, name, site_code AS code FROM workspace.project_sites WHERE project_id=$1 AND status='active' ORDER BY name",
            project_id,
        )
        return _rows(rows)
    finally:
        await conn.close()


# ─── Warehouses ───────────────────────────────────────────────────────────────

@router.get("/warehouses")
async def list_warehouses(
    project_id: Optional[int] = None,
    site_id:    Optional[int] = None,
    status:     Optional[str] = None,
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        q = """
            SELECT w.*,
                   p.name AS project_name, ps.name AS site_name
            FROM inventory_core.warehouses w
            LEFT JOIN workspace.projects p ON p.id = w.project_id
            LEFT JOIN workspace.project_sites ps ON ps.id = w.site_id
            WHERE w.tenant_id = $1
        """
        params = [tid]
        if project_id:
            params.append(project_id); q += f" AND w.project_id=${len(params)}"
        if site_id:
            params.append(site_id);    q += f" AND w.site_id=${len(params)}"
        if status:
            params.append(status);     q += f" AND w.status=${len(params)}"
        q += " ORDER BY w.warehouse_name"
        rows = await conn.fetch(q, *params)
        return {"warehouses": _rows(rows), "total": len(rows)}
    finally:
        await conn.close()


@router.post("/warehouses")
async def create_warehouse(
    body: dict,
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        code = body.get("warehouse_code") or await _next_code(conn, tid, "WH")
        row = await conn.fetchrow(
            """INSERT INTO inventory_core.warehouses
               (tenant_id,project_id,site_id,warehouse_code,warehouse_name,
                warehouse_type,location_name,notes,status)
               VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9)
               RETURNING *""",
            tid,
            body.get("project_id"),
            body.get("site_id"),
            code,
            body["warehouse_name"],
            body.get("warehouse_type", "general"),
            body.get("location_name"),
            body.get("notes"),
            body.get("status", "active"),
        )
        return _row(row)
    except asyncpg.UniqueViolationError:
        raise HTTPException(400, "رمز المستودع مستخدم مسبقاً لهذا المستأجر")
    finally:
        await conn.close()


@router.put("/warehouses/{wh_id}")
async def update_warehouse(
    wh_id: int,
    body: dict,
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        row = await conn.fetchrow(
            """UPDATE inventory_core.warehouses SET
               warehouse_name=$3, warehouse_type=$4, location_name=$5,
               notes=$6, status=$7, updated_at=NOW()
               WHERE id=$1 AND tenant_id=$2 RETURNING *""",
            wh_id, tid,
            body.get("warehouse_name"),
            body.get("warehouse_type", "general"),
            body.get("location_name"),
            body.get("notes"),
            body.get("status", "active"),
        )
        if not row:
            raise HTTPException(404, "المستودع غير موجود")
        return _row(row)
    finally:
        await conn.close()


# ─── Inventory Items ──────────────────────────────────────────────────────────

@router.get("/items")
async def list_items(
    search:   Optional[str] = None,
    category: Optional[str] = None,
    status:   Optional[str] = None,
    limit:    int = 200,
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        q = "SELECT * FROM inventory_core.inventory_items WHERE tenant_id=$1"
        params = [tid]
        if search:
            params.append(f"%{search}%")
            q += f" AND (item_name ILIKE ${len(params)} OR item_code ILIKE ${len(params)})"
        if category:
            params.append(category); q += f" AND item_category=${len(params)}"
        if status:
            params.append(status); q += f" AND status=${len(params)}"
        q += " ORDER BY item_name LIMIT $" + str(len(params) + 1)
        params.append(limit)
        rows = await conn.fetch(q, *params)
        return {"items": _rows(rows), "total": len(rows)}
    finally:
        await conn.close()


@router.post("/items")
async def create_item(
    body: dict,
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        row = await conn.fetchrow(
            """INSERT INTO inventory_core.inventory_items
               (tenant_id,item_code,item_name,item_category,unit,
                min_stock_level,max_stock_level,default_cost,notes,status)
               VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10) RETURNING *""",
            tid,
            body.get("item_code") or await _next_code(conn, tid, "II"),
            body["item_name"],
            body.get("item_category"),
            body.get("unit", "piece"),
            float(body.get("min_stock_level") or 0),
            float(body["max_stock_level"]) if body.get("max_stock_level") else None,
            float(body["default_cost"]) if body.get("default_cost") else None,
            body.get("notes"),
            body.get("status", "active"),
        )
        return _row(row)
    except asyncpg.UniqueViolationError:
        raise HTTPException(400, "رمز الصنف مستخدم مسبقاً")
    finally:
        await conn.close()


@router.put("/items/{item_id}")
async def update_item(
    item_id: int,
    body: dict,
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        row = await conn.fetchrow(
            """UPDATE inventory_core.inventory_items SET
               item_name=$3, item_category=$4, unit=$5,
               min_stock_level=$6, max_stock_level=$7, default_cost=$8,
               notes=$9, status=$10, updated_at=NOW()
               WHERE id=$1 AND tenant_id=$2 RETURNING *""",
            item_id, tid,
            body["item_name"],
            body.get("item_category"),
            body.get("unit", "piece"),
            float(body.get("min_stock_level") or 0),
            float(body["max_stock_level"]) if body.get("max_stock_level") else None,
            float(body["default_cost"]) if body.get("default_cost") else None,
            body.get("notes"),
            body.get("status", "active"),
        )
        if not row:
            raise HTTPException(404, "الصنف غير موجود")
        return _row(row)
    finally:
        await conn.close()


# ─── Stock Balance (computed) ─────────────────────────────────────────────────

@router.get("/balance")
async def get_balance(
    warehouse_id: Optional[int] = None,
    item_id:      Optional[int] = None,
    x_tenant_id:  Optional[str] = Header(None),
):
    """رصيد المخزون = إجمالي الاستلامات - إجمالي الصرف"""
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        q = """
        SELECT
            ii.id         AS item_id,
            ii.item_code,
            ii.item_name,
            ii.unit,
            ii.min_stock_level,
            COALESCE(r.received, 0) AS total_received,
            COALESCE(i.issued,   0) AS total_issued,
            COALESCE(r.received, 0) - COALESCE(i.issued, 0) AS current_balance
        FROM inventory_core.inventory_items ii
        LEFT JOIN (
            SELECT sri.inventory_item_id, SUM(sri.quantity) AS received
            FROM inventory_core.stock_receipt_items sri
            JOIN inventory_core.stock_receipts sr ON sr.id = sri.stock_receipt_id
            WHERE sr.tenant_id = $1
        """
        params = [tid]
        wh_clause = ""
        if warehouse_id:
            params.append(warehouse_id)
            wh_clause = f" AND sr.warehouse_id=${len(params)}"
        q += wh_clause + " GROUP BY sri.inventory_item_id) r ON r.inventory_item_id = ii.id"
        q += """
        LEFT JOIN (
            SELECT sii.inventory_item_id, SUM(sii.quantity) AS issued
            FROM inventory_core.stock_issue_items sii
            JOIN inventory_core.stock_issues si ON si.id = sii.stock_issue_id
            WHERE si.tenant_id = $1
        """
        if warehouse_id:
            q += wh_clause.replace("sr.", "si.")
        q += " GROUP BY sii.inventory_item_id) i ON i.inventory_item_id = ii.id"
        q += " WHERE ii.tenant_id = $1"
        if item_id:
            params.append(item_id); q += f" AND ii.id=${len(params)}"
        q += " ORDER BY ii.item_name"
        rows = await conn.fetch(q, *params)
        return {"balance": _rows(rows)}
    finally:
        await conn.close()


# ─── Stock Receipts ───────────────────────────────────────────────────────────

@router.get("/receipts")
async def list_receipts(
    project_id:   Optional[int] = None,
    site_id:      Optional[int] = None,
    warehouse_id: Optional[int] = None,
    limit:        int = 100,
    x_tenant_id:  Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        q = """
            SELECT sr.*,
                   w.warehouse_name, w.warehouse_code,
                   p.name  AS project_name,
                   ps.name AS site_name,
                   s.supplier_name,
                   (SELECT COUNT(*) FROM inventory_core.stock_receipt_items
                    WHERE stock_receipt_id=sr.id) AS item_count,
                   (SELECT COALESCE(SUM(total_cost),0) FROM inventory_core.stock_receipt_items
                    WHERE stock_receipt_id=sr.id) AS total_value
            FROM inventory_core.stock_receipts sr
            JOIN inventory_core.warehouses w ON w.id=sr.warehouse_id
            LEFT JOIN workspace.projects p ON p.id=sr.project_id
            LEFT JOIN workspace.project_sites ps ON ps.id=sr.site_id
            LEFT JOIN procurement_core.suppliers s ON s.id=sr.supplier_id
            WHERE sr.tenant_id=$1
        """
        params = [tid]
        if project_id:
            params.append(project_id); q += f" AND sr.project_id=${len(params)}"
        if site_id:
            params.append(site_id);    q += f" AND sr.site_id=${len(params)}"
        if warehouse_id:
            params.append(warehouse_id); q += f" AND sr.warehouse_id=${len(params)}"
        q += " ORDER BY sr.created_at DESC LIMIT $" + str(len(params) + 1)
        params.append(limit)
        rows = await conn.fetch(q, *params)
        return {"receipts": _rows(rows), "total": len(rows)}
    finally:
        await conn.close()


@router.post("/receipts")
async def create_receipt(
    body: dict,
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    if not body.get("warehouse_id"):
        raise HTTPException(400, "المستودع مطلوب")
    conn = await _conn()
    try:
        rec_num = body.get("receipt_number") or await _next_code(conn, tid, "SR")
        row = await conn.fetchrow(
            """INSERT INTO inventory_core.stock_receipts
               (tenant_id,project_id,site_id,warehouse_id,supplier_id,
                purchase_order_id,receipt_number,receipt_date,notes)
               VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9) RETURNING *""",
            tid,
            body.get("project_id"),
            body.get("site_id"),
            int(body["warehouse_id"]),
            body.get("supplier_id"),
            body.get("purchase_order_id"),
            rec_num,
            _parse_date(body.get("receipt_date")),
            body.get("notes"),
        )
        receipt_id = row["id"]
        for item in body.get("items", []):
            await conn.execute(
                """INSERT INTO inventory_core.stock_receipt_items
                   (stock_receipt_id,inventory_item_id,quantity,unit_cost)
                   VALUES($1,$2,$3,$4)""",
                receipt_id,
                int(item["inventory_item_id"]),
                float(item["quantity"]),
                float(item.get("unit_cost") or 0),
            )
        return _row(row)
    except asyncpg.UniqueViolationError:
        raise HTTPException(400, "رقم الاستلام مستخدم مسبقاً")
    finally:
        await conn.close()


@router.get("/receipts/{receipt_id}")
async def get_receipt(
    receipt_id: int,
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        row = await conn.fetchrow(
            "SELECT * FROM inventory_core.stock_receipts WHERE id=$1 AND tenant_id=$2",
            receipt_id, tid,
        )
        if not row:
            raise HTTPException(404, "الاستلام غير موجود")
        items = await conn.fetch(
            """SELECT sri.*, ii.item_name, ii.item_code, ii.unit
               FROM inventory_core.stock_receipt_items sri
               JOIN inventory_core.inventory_items ii ON ii.id=sri.inventory_item_id
               WHERE sri.stock_receipt_id=$1""",
            receipt_id,
        )
        result = _row(row)
        result["items"] = _rows(items)
        return result
    finally:
        await conn.close()


# ─── Stock Issues ─────────────────────────────────────────────────────────────

@router.get("/issues")
async def list_issues(
    project_id:   Optional[int] = None,
    site_id:      Optional[int] = None,
    warehouse_id: Optional[int] = None,
    limit:        int = 100,
    x_tenant_id:  Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        q = """
            SELECT si.*,
                   w.warehouse_name, w.warehouse_code,
                   p.name  AS project_name,
                   ps.name AS site_name,
                   (SELECT COUNT(*) FROM inventory_core.stock_issue_items
                    WHERE stock_issue_id=si.id) AS item_count,
                   (SELECT COALESCE(SUM(total_cost),0) FROM inventory_core.stock_issue_items
                    WHERE stock_issue_id=si.id) AS total_value
            FROM inventory_core.stock_issues si
            JOIN inventory_core.warehouses w ON w.id=si.warehouse_id
            LEFT JOIN workspace.projects p ON p.id=si.project_id
            LEFT JOIN workspace.project_sites ps ON ps.id=si.site_id
            WHERE si.tenant_id=$1
        """
        params = [tid]
        if project_id:
            params.append(project_id); q += f" AND si.project_id=${len(params)}"
        if site_id:
            params.append(site_id);    q += f" AND si.site_id=${len(params)}"
        if warehouse_id:
            params.append(warehouse_id); q += f" AND si.warehouse_id=${len(params)}"
        q += " ORDER BY si.created_at DESC LIMIT $" + str(len(params) + 1)
        params.append(limit)
        rows = await conn.fetch(q, *params)
        return {"issues": _rows(rows), "total": len(rows)}
    finally:
        await conn.close()


@router.post("/issues")
async def create_issue(
    body: dict,
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    if not body.get("warehouse_id"):
        raise HTTPException(400, "المستودع مطلوب")
    conn = await _conn()
    try:
        # validate balance per item
        for item in body.get("items", []):
            iid = int(item["inventory_item_id"])
            wid = int(body["warehouse_id"])
            bal = await conn.fetchval(
                """SELECT COALESCE(SUM(sri.quantity),0) - COALESCE(SUM(sii_out.quantity),0)
                   FROM inventory_core.inventory_items ii
                   LEFT JOIN inventory_core.stock_receipt_items sri
                     ON sri.inventory_item_id=ii.id
                   LEFT JOIN inventory_core.stock_receipts sr
                     ON sr.id=sri.stock_receipt_id AND sr.warehouse_id=$2
                   LEFT JOIN inventory_core.stock_issue_items sii_out
                     ON sii_out.inventory_item_id=ii.id
                   LEFT JOIN inventory_core.stock_issues si_out
                     ON si_out.id=sii_out.stock_issue_id AND si_out.warehouse_id=$2
                   WHERE ii.id=$1""",
                iid, wid,
            ) or 0
            if float(bal) < float(item["quantity"]):
                name = await conn.fetchval(
                    "SELECT item_name FROM inventory_core.inventory_items WHERE id=$1", iid
                )
                raise HTTPException(
                    400, f"الرصيد غير كافٍ للصنف '{name}': متاح={bal}"
                )

        iss_num = body.get("issue_number") or await _next_code(conn, tid, "SI")
        row = await conn.fetchrow(
            """INSERT INTO inventory_core.stock_issues
               (tenant_id,project_id,site_id,warehouse_id,issue_number,
                issue_date,issued_to,maintenance_record_id,work_order_id,
                asset_id,notes)
               VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11) RETURNING *""",
            tid,
            body.get("project_id"),
            body.get("site_id"),
            int(body["warehouse_id"]),
            iss_num,
            _parse_date(body.get("issue_date")),
            body.get("issued_to"),
            body.get("maintenance_record_id"),
            body.get("work_order_id"),
            body.get("asset_id"),
            body.get("notes"),
        )
        issue_id = row["id"]
        for item in body.get("items", []):
            await conn.execute(
                """INSERT INTO inventory_core.stock_issue_items
                   (stock_issue_id,inventory_item_id,quantity,unit_cost)
                   VALUES($1,$2,$3,$4)""",
                issue_id,
                int(item["inventory_item_id"]),
                float(item["quantity"]),
                float(item.get("unit_cost") or 0),
            )
        return _row(row)
    except asyncpg.UniqueViolationError:
        raise HTTPException(400, "رقم صرف مستخدم مسبقاً")
    finally:
        await conn.close()


@router.get("/issues/{issue_id}")
async def get_issue(
    issue_id: int,
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        row = await conn.fetchrow(
            "SELECT * FROM inventory_core.stock_issues WHERE id=$1 AND tenant_id=$2",
            issue_id, tid,
        )
        if not row:
            raise HTTPException(404, "السند غير موجود")
        items = await conn.fetch(
            """SELECT sii.*, ii.item_name, ii.item_code, ii.unit
               FROM inventory_core.stock_issue_items sii
               JOIN inventory_core.inventory_items ii ON ii.id=sii.inventory_item_id
               WHERE sii.stock_issue_id=$1""",
            issue_id,
        )
        result = _row(row)
        result["items"] = _rows(items)
        return result
    finally:
        await conn.close()


# ─── Summary (AI brain + dashboard) ──────────────────────────────────────────

@router.get("/summary")
async def get_summary(
    project_id:  Optional[int] = None,
    site_id:     Optional[int] = None,
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        wh_q = "SELECT COUNT(*) FROM inventory_core.warehouses WHERE tenant_id=$1"
        params_wh = [tid]
        if project_id:
            params_wh.append(project_id); wh_q += f" AND project_id=${len(params_wh)}"

        total_wh  = await conn.fetchval(wh_q, *params_wh)
        total_items = await conn.fetchval(
            "SELECT COUNT(*) FROM inventory_core.inventory_items WHERE tenant_id=$1", tid
        )
        total_receipts = await conn.fetchval(
            "SELECT COUNT(*) FROM inventory_core.stock_receipts WHERE tenant_id=$1", tid
        )
        total_issues = await conn.fetchval(
            "SELECT COUNT(*) FROM inventory_core.stock_issues WHERE tenant_id=$1", tid
        )
        total_receipt_value = await conn.fetchval(
            """SELECT COALESCE(SUM(sri.total_cost),0)
               FROM inventory_core.stock_receipt_items sri
               JOIN inventory_core.stock_receipts sr ON sr.id=sri.stock_receipt_id
               WHERE sr.tenant_id=$1""", tid
        ) or 0
        total_issue_value = await conn.fetchval(
            """SELECT COALESCE(SUM(sii.total_cost),0)
               FROM inventory_core.stock_issue_items sii
               JOIN inventory_core.stock_issues si ON si.id=sii.stock_issue_id
               WHERE si.tenant_id=$1""", tid
        ) or 0

        return {
            "tenant_id":    tid,
            "project_id":   project_id,
            "site_id":      site_id,
            "warehouses":   {"total": int(total_wh)},
            "items":        {"total": int(total_items)},
            "stock_receipts": {
                "total": int(total_receipts),
                "total_value": float(total_receipt_value),
            },
            "stock_issues": {
                "total": int(total_issues),
                "total_value": float(total_issue_value),
            },
        }
    finally:
        await conn.close()
