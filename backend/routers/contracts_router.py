import os
"""
Contracts Router — PHASE CONTRACTS-01
=======================================
Endpoints for Contractors / Contracts / Project-Site Linkage.

Follows the same tenant-isolation + asyncpg direct-connect pattern
used across this backend (procurement_router, inventory_router, accounting_router).

API prefix: /api/v1/contracts
Tenant:     resolved from X-Tenant-ID header; falls back to canonical INFRA_OPS
"""

import logging
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Header, HTTPException, Query, Body
import asyncpg

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/contracts", tags=["Contracts"])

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

def _parse_date(v):
    if v is None: return None
    if isinstance(v, date): return v
    try:    return date.fromisoformat(str(v).strip())
    except: return None

def _serial(v):
    if isinstance(v, dict):            return {k: _serial(vv) for k, vv in v.items()}
    if isinstance(v, list):            return [_serial(i) for i in v]
    if isinstance(v, (date, datetime)): return v.isoformat()
    if isinstance(v, Decimal):         return float(v)
    return v

def _row(r) -> dict:   return _serial(dict(r)) if r else {}
def _rows(rs) -> list: return [_row(r) for r in rs]

async def _next_code(conn, tid: str, kind: str) -> str:
    """Generate CTR-YYYYMMDD-NNNN or CON-YYYYMMDD-NNNN."""
    today = date.today().strftime("%Y%m%d")
    if kind == "CONTRACTOR":
        cnt = await conn.fetchval(
            "SELECT COUNT(*) FROM contracts_core.contractors WHERE tenant_id=$1", tid
        )
        return f"CTR-{today}-{str(cnt + 1).zfill(4)}"
    else:  # CONTRACT
        cnt = await conn.fetchval(
            "SELECT COUNT(*) FROM contracts_core.contracts WHERE tenant_id=$1", tid
        )
        return f"CON-{today}-{str(cnt + 1).zfill(4)}"


# ══════════════════════════════════════════════════════════════════════════════
# CONTEXT — Projects / Sites (for frontend dropdowns)
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/projects")
async def get_projects(x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID")):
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
async def get_sites(project_id: int, x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID")):
    conn = await _conn()
    try:
        rows = await conn.fetch(
            "SELECT id, name, site_code AS code FROM workspace.project_sites WHERE project_id=$1 AND status='active' ORDER BY name",
            project_id,
        )
        return _rows(rows)
    finally:
        await conn.close()


# ══════════════════════════════════════════════════════════════════════════════
# CONTRACTORS
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/contractors")
async def list_contractors(
    x_tenant_id:     Optional[str] = Header(None, alias="X-Tenant-ID"),
    status:          Optional[str] = Query(None),
    contractor_type: Optional[str] = Query(None),
    search:          Optional[str] = Query(None),
    limit:           int = Query(100, le=500),
    offset:          int = Query(0),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        params = [tid]
        q = "SELECT * FROM contracts_core.contractors WHERE tenant_id=$1"
        if status:
            params.append(status); q += f" AND status=${len(params)}"
        if contractor_type:
            params.append(contractor_type); q += f" AND contractor_type=${len(params)}"
        if search:
            params.append(f"%{search}%")
            q += f" AND (contractor_name ILIKE ${len(params)} OR contractor_code ILIKE ${len(params)})"
        q += " ORDER BY contractor_name"
        total = await conn.fetchval(
            f"SELECT COUNT(*) FROM ({q}) sub", *params
        )
        params.extend([limit, offset])
        rows = await conn.fetch(f"{q} LIMIT ${len(params)-1} OFFSET ${len(params)}", *params)
        return {"contractors": _rows(rows), "total": total}
    finally:
        await conn.close()


@router.post("/contractors")
async def create_contractor(
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
    body: dict = Body(...),
):
    tid = _tid(x_tenant_id)
    if not body.get("contractor_name", "").strip():
        raise HTTPException(400, "اسم المقاول مطلوب")
    conn = await _conn()
    try:
        code = body.get("contractor_code") or await _next_code(conn, tid, "CONTRACTOR")
        row = await conn.fetchrow(
            """INSERT INTO contracts_core.contractors
               (tenant_id, contractor_code, contractor_name, contractor_type,
                registration_number, classification, phone, email, address,
                city, country, contact_person, status, notes)
               VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14)
               RETURNING *""",
            tid,
            code,
            body["contractor_name"].strip(),
            body.get("contractor_type", "general"),
            body.get("registration_number"),
            body.get("classification"),
            body.get("phone"),
            body.get("email"),
            body.get("address"),
            body.get("city"),
            body.get("country", "LY"),
            body.get("contact_person"),
            body.get("status", "active"),
            body.get("notes"),
        )
        log.info("Created contractor id=%s code=%s tenant=%s", row["id"], code, tid)
        return _row(row)
    except asyncpg.UniqueViolationError:
        raise HTTPException(400, "رمز المقاول مستخدم مسبقاً")
    finally:
        await conn.close()


@router.put("/contractors/{ctr_id}")
async def update_contractor(
    ctr_id: int,
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
    body: dict = Body(...),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        row = await conn.fetchrow(
            """UPDATE contracts_core.contractors SET
               contractor_name     = COALESCE($3, contractor_name),
               contractor_type     = COALESCE($4, contractor_type),
               registration_number = COALESCE($5, registration_number),
               classification      = COALESCE($6, classification),
               phone               = COALESCE($7, phone),
               email               = COALESCE($8, email),
               address             = COALESCE($9, address),
               city                = COALESCE($10, city),
               contact_person      = COALESCE($11, contact_person),
               status              = COALESCE($12, status),
               notes               = COALESCE($13, notes),
               updated_at          = NOW()
            WHERE id=$1 AND tenant_id=$2 RETURNING *""",
            ctr_id, tid,
            body.get("contractor_name"),
            body.get("contractor_type"),
            body.get("registration_number"),
            body.get("classification"),
            body.get("phone"),
            body.get("email"),
            body.get("address"),
            body.get("city"),
            body.get("contact_person"),
            body.get("status"),
            body.get("notes"),
        )
        if not row:
            raise HTTPException(404, "المقاول غير موجود")
        return _row(row)
    finally:
        await conn.close()


# ══════════════════════════════════════════════════════════════════════════════
# CONTRACTS
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/list")
async def list_contracts(
    x_tenant_id:   Optional[str] = Header(None, alias="X-Tenant-ID"),
    project_id:    Optional[int] = Query(None),
    site_id:       Optional[int] = Query(None),
    contractor_id: Optional[int] = Query(None),
    status:        Optional[str] = Query(None),
    contract_type: Optional[str] = Query(None),
    search:        Optional[str] = Query(None),
    limit:         int = Query(100, le=500),
    offset:        int = Query(0),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        params = [tid]
        q = """
            SELECT c.*,
                   ctr.contractor_name, ctr.contractor_code, ctr.contractor_type AS ctr_type,
                   p.name AS project_name, p.code AS project_code,
                   ps.name AS site_name
            FROM contracts_core.contracts c
            LEFT JOIN contracts_core.contractors ctr ON ctr.id = c.contractor_id
            LEFT JOIN workspace.projects p ON p.id = c.project_id
            LEFT JOIN workspace.project_sites ps ON ps.id = c.site_id
            WHERE c.tenant_id=$1
        """
        if project_id:
            params.append(project_id); q += f" AND c.project_id=${len(params)}"
        if site_id:
            params.append(site_id); q += f" AND c.site_id=${len(params)}"
        if contractor_id:
            params.append(contractor_id); q += f" AND c.contractor_id=${len(params)}"
        if status:
            params.append(status); q += f" AND c.status=${len(params)}"
        if contract_type:
            params.append(contract_type); q += f" AND c.contract_type=${len(params)}"
        if search:
            params.append(f"%{search}%")
            q += f" AND (c.contract_title ILIKE ${len(params)} OR c.contract_number ILIKE ${len(params)})"
        q += " ORDER BY c.created_at DESC"

        total = await conn.fetchval(f"SELECT COUNT(*) FROM ({q}) sub", *params)
        params.extend([limit, offset])
        rows = await conn.fetch(f"{q} LIMIT ${len(params)-1} OFFSET ${len(params)}", *params)
        return {"contracts": _rows(rows), "total": total}
    finally:
        await conn.close()


@router.post("/list")
async def create_contract(
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
    body: dict = Body(...),
):
    tid = _tid(x_tenant_id)
    if not body.get("contractor_id"):
        raise HTTPException(400, "المقاول مطلوب")
    if not body.get("contract_title", "").strip():
        raise HTTPException(400, "عنوان العقد مطلوب")
    if not body.get("project_id"):
        raise HTTPException(400, "المشروع مطلوب")
    val = float(body.get("contract_value", 0) or 0)
    if val < 0:
        raise HTTPException(400, "قيمة العقد لا يمكن أن تكون سالبة")

    start = _parse_date(body.get("start_date"))
    end   = _parse_date(body.get("end_date"))
    if start and end and end < start:
        raise HTTPException(400, "تاريخ الانتهاء يجب أن يكون بعد تاريخ البداية")

    conn = await _conn()
    try:
        # Verify contractor belongs to tenant
        ctr = await conn.fetchrow(
            "SELECT id FROM contracts_core.contractors WHERE id=$1 AND tenant_id=$2 AND status != 'blacklisted'",
            int(body["contractor_id"]), tid,
        )
        if not ctr:
            raise HTTPException(404, "المقاول غير موجود أو في القائمة السوداء")

        num = body.get("contract_number") or await _next_code(conn, tid, "CONTRACT")
        row = await conn.fetchrow(
            """INSERT INTO contracts_core.contracts
               (tenant_id, project_id, site_id, contractor_id,
                contract_number, contract_title, contract_type,
                contract_value, currency, start_date, end_date,
                status, description, reference_type, reference_id, notes)
               VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16)
               RETURNING *""",
            tid,
            int(body["project_id"]),
            int(body["site_id"]) if body.get("site_id") else None,
            int(body["contractor_id"]),
            num,
            body["contract_title"].strip(),
            body.get("contract_type", "lump_sum"),
            val,
            body.get("currency", "LYD"),
            start,
            end,
            body.get("status", "draft"),
            body.get("description"),
            body.get("reference_type"),
            int(body["reference_id"]) if body.get("reference_id") else None,
            body.get("notes"),
        )
        log.info("Created contract id=%s number=%s tenant=%s", row["id"], num, tid)
        return _row(row)
    except asyncpg.UniqueViolationError:
        raise HTTPException(400, "رقم العقد مستخدم مسبقاً")
    except asyncpg.ForeignKeyViolationError as e:
        raise HTTPException(400, f"خطأ في ربط البيانات: {e}")
    finally:
        await conn.close()


@router.get("/list/{contract_id}")
async def get_contract(
    contract_id: int,
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        row = await conn.fetchrow(
            """SELECT c.*,
                      ctr.contractor_name, ctr.contractor_code, ctr.phone AS ctr_phone,
                      ctr.email AS ctr_email, ctr.contractor_type AS ctr_type,
                      p.name AS project_name, p.code AS project_code,
                      ps.name AS site_name
               FROM contracts_core.contracts c
               LEFT JOIN contracts_core.contractors ctr ON ctr.id = c.contractor_id
               LEFT JOIN workspace.projects p ON p.id = c.project_id
               LEFT JOIN workspace.project_sites ps ON ps.id = c.site_id
               WHERE c.id=$1 AND c.tenant_id=$2""",
            contract_id, tid,
        )
        if not row:
            raise HTTPException(404, "العقد غير موجود")
        return _row(row)
    finally:
        await conn.close()


@router.put("/list/{contract_id}")
async def update_contract(
    contract_id: int,
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
    body: dict = Body(...),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        # Block edits on completed/cancelled contracts
        existing = await conn.fetchrow(
            "SELECT status FROM contracts_core.contracts WHERE id=$1 AND tenant_id=$2",
            contract_id, tid,
        )
        if not existing:
            raise HTTPException(404, "العقد غير موجود")
        if existing["status"] in ("completed", "cancelled") and "status" not in body:
            raise HTTPException(400, "العقود المكتملة أو الملغية لا يمكن تعديلها")

        start = _parse_date(body.get("start_date"))
        end   = _parse_date(body.get("end_date"))
        if start and end and end < start:
            raise HTTPException(400, "تاريخ الانتهاء يجب أن يكون بعد تاريخ البداية")

        val = float(body["contract_value"]) if body.get("contract_value") is not None else None
        if val is not None and val < 0:
            raise HTTPException(400, "قيمة العقد لا يمكن أن تكون سالبة")

        row = await conn.fetchrow(
            """UPDATE contracts_core.contracts SET
               contract_title  = COALESCE($3, contract_title),
               contract_type   = COALESCE($4, contract_type),
               contract_value  = COALESCE($5, contract_value),
               currency        = COALESCE($6, currency),
               start_date      = COALESCE($7, start_date),
               end_date        = COALESCE($8, end_date),
               status          = COALESCE($9, status),
               description     = COALESCE($10, description),
               notes           = COALESCE($11, notes),
               updated_at      = NOW()
            WHERE id=$1 AND tenant_id=$2 RETURNING *""",
            contract_id, tid,
            body.get("contract_title"),
            body.get("contract_type"),
            val,
            body.get("currency"),
            start,
            end,
            body.get("status"),
            body.get("description"),
            body.get("notes"),
        )
        return _row(row)
    finally:
        await conn.close()


# ══════════════════════════════════════════════════════════════════════════════
# SUMMARY — AI Brain queryable
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/summary")
async def contracts_summary(
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
    project_id:  Optional[int] = Query(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        params = [tid]
        proj_filter = ""
        if project_id:
            params.append(project_id); proj_filter = f" AND project_id=${len(params)}"

        totals = await conn.fetchrow(
            f"""SELECT
                COUNT(*)                                        AS total,
                COUNT(*) FILTER (WHERE status='draft')         AS draft,
                COUNT(*) FILTER (WHERE status='active')        AS active,
                COUNT(*) FILTER (WHERE status='on_hold')       AS on_hold,
                COUNT(*) FILTER (WHERE status='completed')     AS completed,
                COUNT(*) FILTER (WHERE status='cancelled')     AS cancelled,
                COALESCE(SUM(contract_value) FILTER (WHERE status='active'),0) AS active_value,
                COALESCE(SUM(contract_value),0)                AS total_value
            FROM contracts_core.contracts WHERE tenant_id=$1{proj_filter}""",
            *params,
        )
        ctr_count = await conn.fetchval(
            "SELECT COUNT(*) FROM contracts_core.contractors WHERE tenant_id=$1 AND status='active'", tid
        )
        expiring = await conn.fetch(
            f"""SELECT contract_number, contract_title, end_date, status
                FROM contracts_core.contracts
                WHERE tenant_id=$1{proj_filter} AND status='active'
                  AND end_date BETWEEN CURRENT_DATE AND CURRENT_DATE + INTERVAL '60 days'
                ORDER BY end_date LIMIT 10""",
            *params,
        )
        return {
            "tenant_id": tid,
            "project_id": project_id,
            "active_contractors": ctr_count,
            "totals": _row(totals),
            "expiring_soon": _rows(expiring),
        }
    finally:
        await conn.close()
