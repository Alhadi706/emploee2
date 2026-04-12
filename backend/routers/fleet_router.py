import os
"""
Fleet Router — PHASE VEHICLES-01
==================================
Vehicles / Equipment / Fuel Records

Follows the same tenant-isolation + asyncpg direct-connect pattern
used across this backend (accounting_router, contracts_router, revenue_router).

API prefix: /api/v1/fleet
Tenant:     resolved from X-Tenant-ID header; falls back to canonical INFRA_OPS

Vehicle / Equipment statuses: active | maintenance | out_of_service | reserved | retired
Fuel fuel_types:              diesel | petrol | lpg | other
"""

import logging
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Header, HTTPException, Query, Body
import asyncpg

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/fleet", tags=["Fleet"])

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

async def _next_code(conn, tid: str, prefix: str, table: str) -> str:
    today = date.today().strftime("%Y%m%d")
    cnt   = await conn.fetchval(f"SELECT COUNT(*) FROM {table} WHERE tenant_id=$1", tid)
    return f"{prefix}-{today}-{str(cnt + 1).zfill(4)}"


# ══════════════════════════════════════════════════════════════════
# CONTEXT — Projects / Sites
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
# VEHICLES
# ══════════════════════════════════════════════════════════════════

@router.get("/vehicles")
async def list_vehicles(
    search: Optional[str]       = Query(None),
    status: Optional[str]       = Query(None),
    vehicle_type: Optional[str] = Query(None),
    project_id: Optional[int]   = Query(None),
    site_id: Optional[int]      = Query(None),
    limit: int  = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    x_tenant_id: Optional[str]  = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        where = ["v.tenant_id=$1"]
        params: list = [tid]
        p = 2
        if search:
            where.append(f"(v.vehicle_name ILIKE ${p} OR v.vehicle_code ILIKE ${p} OR v.plate_number ILIKE ${p})")
            params.append(f"%{search}%"); p += 1
        if status:
            where.append(f"v.status=${p}"); params.append(status); p += 1
        if vehicle_type:
            where.append(f"v.vehicle_type=${p}"); params.append(vehicle_type); p += 1
        if project_id:
            where.append(f"v.assigned_project_id=${p}"); params.append(project_id); p += 1
        if site_id:
            where.append(f"v.assigned_site_id=${p}"); params.append(site_id); p += 1
        w = " AND ".join(where)
        rows = await conn.fetch(
            f"""SELECT v.*,
                    pr.name AS project_name,
                    s.name  AS site_name
               FROM fleet_core.vehicles v
               LEFT JOIN workspace.projects pr ON pr.id=v.assigned_project_id
               LEFT JOIN workspace.project_sites s ON s.id=v.assigned_site_id
               WHERE {w} ORDER BY v.vehicle_name
               LIMIT ${p} OFFSET ${p+1}""",
            *params, limit, offset
        )
        total = await conn.fetchval(
            f"SELECT COUNT(*) FROM fleet_core.vehicles v WHERE {w}", *params
        )
        return {"vehicles": _rows(rows), "total": total}
    finally:
        await conn.close()


VALID_VEHICLE_TYPES = {'truck', 'pickup', 'sedan', 'bus', 'van', 'crane'}

@router.post("/vehicles")
async def create_vehicle(
    body: dict = Body(...),
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    name = (body.get("vehicle_name") or "").strip()
    if not name:
        raise HTTPException(400, "vehicle_name مطلوب")
    v_type = body.get("vehicle_type", "truck")
    if v_type not in VALID_VEHICLE_TYPES:
        raise HTTPException(400, f"نوع المركبة غير صالح. الأنواع المسموح بها: {', '.join(sorted(VALID_VEHICLE_TYPES))}")
    conn = await _conn()
    try:
        code = body.get("vehicle_code") or await _next_code(conn, tid, "VEH", "fleet_core.vehicles")
        row = await conn.fetchrow(
            """INSERT INTO fleet_core.vehicles
               (tenant_id, vehicle_code, vehicle_name, vehicle_type, plate_number,
                make, model, year, status,
                assigned_project_id, assigned_site_id, assigned_employee_id, notes)
               VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13)
               RETURNING *""",
            tid, code, name,
            v_type,
            body.get("plate_number"),
            body.get("make"),
            body.get("model"),
            body.get("year"),
            body.get("status", "active"),
            body.get("assigned_project_id"),
            body.get("assigned_site_id"),
            body.get("assigned_employee_id"),
            body.get("notes"),
        )
        return _row(row)
    except asyncpg.UniqueViolationError:
        raise HTTPException(409, f"رمز المركبة مستخدم مسبقاً")
    except asyncpg.CheckViolationError as e:
        raise HTTPException(400, f"قيمة غير مسموح بها في بيانات المركبة: {e.constraint_name}")
    finally:
        await conn.close()


@router.put("/vehicles/{vid}")
async def update_vehicle(
    vid: int,
    body: dict = Body(...),
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        existing = await conn.fetchrow(
            "SELECT id, status FROM fleet_core.vehicles WHERE id=$1 AND tenant_id=$2", vid, tid
        )
        if not existing:
            raise HTTPException(404, "المركبة غير موجودة")
        new_status = body.get("status", existing["status"])
        if new_status == "retired" and body.get("assigned_project_id"):
            raise HTTPException(400, "لا يمكن تعيين مركبة متقاعدة لمشروع")
        row = await conn.fetchrow(
            """UPDATE fleet_core.vehicles SET
               vehicle_name=$3, vehicle_type=$4, plate_number=$5,
               make=$6, model=$7, year=$8, status=$9,
               assigned_project_id=$10, assigned_site_id=$11, assigned_employee_id=$12,
               notes=$13, updated_at=NOW()
               WHERE id=$1 AND tenant_id=$2 RETURNING *""",
            vid, tid,
            body.get("vehicle_name"),
            body.get("vehicle_type", "truck"),
            body.get("plate_number"),
            body.get("make"),
            body.get("model"),
            body.get("year"),
            body.get("status", "active"),
            body.get("assigned_project_id"),
            body.get("assigned_site_id"),
            body.get("assigned_employee_id"),
            body.get("notes"),
        )
        return _row(row)
    finally:
        await conn.close()


# ══════════════════════════════════════════════════════════════════
# EQUIPMENT
# ══════════════════════════════════════════════════════════════════

@router.get("/equipment")
async def list_equipment(
    search: Optional[str]         = Query(None),
    status: Optional[str]         = Query(None),
    equipment_type: Optional[str] = Query(None),
    project_id: Optional[int]     = Query(None),
    site_id: Optional[int]        = Query(None),
    limit: int  = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    x_tenant_id: Optional[str]    = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        where = ["e.tenant_id=$1"]
        params: list = [tid]
        p = 2
        if search:
            where.append(f"(e.equipment_name ILIKE ${p} OR e.equipment_code ILIKE ${p} OR e.serial_number ILIKE ${p})")
            params.append(f"%{search}%"); p += 1
        if status:
            where.append(f"e.status=${p}"); params.append(status); p += 1
        if equipment_type:
            where.append(f"e.equipment_type=${p}"); params.append(equipment_type); p += 1
        if project_id:
            where.append(f"e.assigned_project_id=${p}"); params.append(project_id); p += 1
        if site_id:
            where.append(f"e.assigned_site_id=${p}"); params.append(site_id); p += 1
        w = " AND ".join(where)
        rows = await conn.fetch(
            f"""SELECT e.*,
                    pr.name AS project_name,
                    s.name  AS site_name
               FROM fleet_core.equipment e
               LEFT JOIN workspace.projects pr ON pr.id=e.assigned_project_id
               LEFT JOIN workspace.project_sites s ON s.id=e.assigned_site_id
               WHERE {w} ORDER BY e.equipment_name
               LIMIT ${p} OFFSET ${p+1}""",
            *params, limit, offset
        )
        total = await conn.fetchval(
            f"SELECT COUNT(*) FROM fleet_core.equipment e WHERE {w}", *params
        )
        return {"equipment": _rows(rows), "total": total}
    finally:
        await conn.close()


VALID_EQUIPMENT_TYPES = {'excavator', 'crane', 'generator', 'pump', 'compressor', 'mixer'}

@router.post("/equipment")
async def create_equipment(
    body: dict = Body(...),
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    name = (body.get("equipment_name") or "").strip()
    if not name:
        raise HTTPException(400, "equipment_name مطلوب")
    e_type = body.get("equipment_type", "pump")
    if e_type not in VALID_EQUIPMENT_TYPES:
        raise HTTPException(400, f"نوع المعدة غير صالح. الأنواع المسموح بها: {', '.join(sorted(VALID_EQUIPMENT_TYPES))}")
    conn = await _conn()
    try:
        code = body.get("equipment_code") or await _next_code(conn, tid, "EQP", "fleet_core.equipment")
        row = await conn.fetchrow(
            """INSERT INTO fleet_core.equipment
               (tenant_id, equipment_code, equipment_name, equipment_type,
                serial_number, make, model, status,
                assigned_project_id, assigned_site_id, assigned_employee_id, notes)
               VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12)
               RETURNING *""",
            tid, code, name,
            e_type,
            body.get("serial_number"),
            body.get("make"),
            body.get("model"),
            body.get("status", "active"),
            body.get("assigned_project_id"),
            body.get("assigned_site_id"),
            body.get("assigned_employee_id"),
            body.get("notes"),
        )
        return _row(row)
    except asyncpg.UniqueViolationError:
        raise HTTPException(409, "رمز المعدة مستخدم مسبقاً")
    except asyncpg.CheckViolationError as e:
        raise HTTPException(400, f"قيمة غير مسموح بها في بيانات المعدة: {e.constraint_name}")
    finally:
        await conn.close()


@router.put("/equipment/{eid}")
async def update_equipment(
    eid: int,
    body: dict = Body(...),
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        existing = await conn.fetchrow(
            "SELECT id, status FROM fleet_core.equipment WHERE id=$1 AND tenant_id=$2", eid, tid
        )
        if not existing:
            raise HTTPException(404, "المعدة غير موجودة")
        new_status_e = body.get("status", existing["status"])
        if new_status_e == "retired" and body.get("assigned_project_id"):
            raise HTTPException(400, "لا يمكن تعيين معدة متقاعدة لمشروع")
        row = await conn.fetchrow(
            """UPDATE fleet_core.equipment SET
               equipment_name=$3, equipment_type=$4, serial_number=$5,
               make=$6, model=$7, status=$8,
               assigned_project_id=$9, assigned_site_id=$10, assigned_employee_id=$11,
               notes=$12, updated_at=NOW()
               WHERE id=$1 AND tenant_id=$2 RETURNING *""",
            eid, tid,
            body.get("equipment_name"),
            body.get("equipment_type", "pump"),
            body.get("serial_number"),
            body.get("make"),
            body.get("model"),
            body.get("status", "active"),
            body.get("assigned_project_id"),
            body.get("assigned_site_id"),
            body.get("assigned_employee_id"),
            body.get("notes"),
        )
        return _row(row)
    finally:
        await conn.close()


# ══════════════════════════════════════════════════════════════════
# FUEL RECORDS
# ══════════════════════════════════════════════════════════════════

@router.get("/fuel")
async def list_fuel(
    search: Optional[str]      = Query(None),
    vehicle_id: Optional[int]  = Query(None),
    equipment_id: Optional[int]= Query(None),
    project_id: Optional[int]  = Query(None),
    site_id: Optional[int]     = Query(None),
    fuel_type: Optional[str]   = Query(None),
    limit: int  = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        where = ["f.tenant_id=$1"]
        params: list = [tid]
        p = 2
        if search:
            where.append(f"(f.notes ILIKE ${p} OR v.vehicle_name ILIKE ${p} OR e.equipment_name ILIKE ${p})")
            params.append(f"%{search}%"); p += 1
        if vehicle_id:
            where.append(f"f.vehicle_id=${p}"); params.append(vehicle_id); p += 1
        if equipment_id:
            where.append(f"f.equipment_id=${p}"); params.append(equipment_id); p += 1
        if project_id:
            where.append(f"f.project_id=${p}"); params.append(project_id); p += 1
        if site_id:
            where.append(f"f.site_id=${p}"); params.append(site_id); p += 1
        if fuel_type:
            where.append(f"f.fuel_type=${p}"); params.append(fuel_type); p += 1
        w = " AND ".join(where)
        rows = await conn.fetch(
            f"""SELECT f.*,
                    v.vehicle_name, v.plate_number,
                    e.equipment_name,
                    pr.name AS project_name,
                    s.name  AS site_name
               FROM fleet_core.fuel_records f
               LEFT JOIN fleet_core.vehicles  v  ON v.id=f.vehicle_id
               LEFT JOIN fleet_core.equipment e  ON e.id=f.equipment_id
               LEFT JOIN workspace.projects  pr  ON pr.id=f.project_id
               LEFT JOIN workspace.project_sites s ON s.id=f.site_id
               WHERE {w}
               ORDER BY f.fuel_date DESC, f.created_at DESC
               LIMIT ${p} OFFSET ${p+1}""",
            *params, limit, offset
        )
        total = await conn.fetchval(
            f"""SELECT COUNT(*) FROM fleet_core.fuel_records f
                LEFT JOIN fleet_core.vehicles  v ON v.id=f.vehicle_id
                LEFT JOIN fleet_core.equipment e ON e.id=f.equipment_id
                WHERE {w}""",
            *params
        )
        return {"fuel_records": _rows(rows), "total": total}
    finally:
        await conn.close()


@router.post("/fuel")
async def create_fuel_record(
    body: dict = Body(...),
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    v_id = body.get("vehicle_id")
    e_id = body.get("equipment_id")
    if not v_id and not e_id:
        raise HTTPException(400, "يجب تحديد مركبة أو معدة على الأقل")
    qty = body.get("quantity", 0)
    if float(qty) <= 0:
        raise HTTPException(400, "الكمية يجب أن تكون أكبر من صفر")
    unit_cost = body.get("unit_cost", 0)
    if float(unit_cost) < 0:
        raise HTTPException(400, "سعر الوحدة لا يمكن أن يكون سالباً")
    conn = await _conn()
    try:
        # inherit project/site from vehicle or equipment if not specified
        project_id = body.get("project_id")
        site_id    = body.get("site_id")
        if not project_id and v_id:
            v_row = await conn.fetchrow("SELECT assigned_project_id, assigned_site_id FROM fleet_core.vehicles WHERE id=$1 AND tenant_id=$2", v_id, tid)
            if v_row:
                project_id = project_id or v_row["assigned_project_id"]
                site_id    = site_id    or v_row["assigned_site_id"]
        if not project_id and e_id:
            e_row = await conn.fetchrow("SELECT assigned_project_id, assigned_site_id FROM fleet_core.equipment WHERE id=$1 AND tenant_id=$2", e_id, tid)
            if e_row:
                project_id = project_id or e_row["assigned_project_id"]
                site_id    = site_id    or e_row["assigned_site_id"]

        row = await conn.fetchrow(
            """INSERT INTO fleet_core.fuel_records
               (tenant_id, project_id, site_id, vehicle_id, equipment_id,
                fuel_date, fuel_type, quantity, unit_cost, odometer_km, notes)
               VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11)
               RETURNING *""",
            tid,
            project_id,
            site_id,
            v_id,
            e_id,
            _parse_date(body.get("fuel_date")) or date.today(),
            body.get("fuel_type", "diesel"),
            Decimal(str(qty)),
            Decimal(str(unit_cost)),
            body.get("odometer_km"),
            body.get("notes"),
        )
        return _row(row)
    finally:
        await conn.close()


@router.put("/fuel/{fid}")
async def update_fuel_record(
    fid: int,
    body: dict = Body(...),
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        existing = await conn.fetchrow(
            "SELECT id FROM fleet_core.fuel_records WHERE id=$1 AND tenant_id=$2", fid, tid
        )
        if not existing:
            raise HTTPException(404, "سجل الوقود غير موجود")
        qty = body.get("quantity", 1)
        unit_cost = body.get("unit_cost", 0)
        row = await conn.fetchrow(
            """UPDATE fleet_core.fuel_records SET
               fuel_date=$3, fuel_type=$4, quantity=$5, unit_cost=$6,
               odometer_km=$7, notes=$8, updated_at=NOW()
               WHERE id=$1 AND tenant_id=$2 RETURNING *""",
            fid, tid,
            _parse_date(body.get("fuel_date")) or date.today(),
            body.get("fuel_type", "diesel"),
            Decimal(str(qty)),
            Decimal(str(unit_cost)),
            body.get("odometer_km"),
            body.get("notes"),
        )
        return _row(row)
    finally:
        await conn.close()


# ══════════════════════════════════════════════════════════════════
# SUMMARY endpoint (AI brain / dashboard)
# ══════════════════════════════════════════════════════════════════

@router.get("/summary")
async def fleet_summary(
    project_id: Optional[int] = Query(None),
    x_tenant_id: Optional[str] = Header(None),
):
    """AI-readable fleet summary for current tenant/project context."""
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        proj_filter = ""
        params_v: list = [tid]
        params_e: list = [tid]
        if project_id:
            proj_filter = " AND assigned_project_id=$2"
            params_v.append(project_id)
            params_e.append(project_id)

        vstats = await conn.fetchrow(
            f"""SELECT
                COUNT(*) FILTER (WHERE status='active')          AS active_count,
                COUNT(*) FILTER (WHERE status='maintenance')     AS maintenance_count,
                COUNT(*) FILTER (WHERE status='out_of_service')  AS out_count,
                COUNT(*) FILTER (WHERE status='reserved')        AS reserved_count,
                COUNT(*) FILTER (WHERE status='retired')         AS retired_count
               FROM fleet_core.vehicles WHERE tenant_id=$1{proj_filter}""",
            *params_v
        )
        estats = await conn.fetchrow(
            f"""SELECT
                COUNT(*) FILTER (WHERE status='active')          AS active_count,
                COUNT(*) FILTER (WHERE status='maintenance')     AS maintenance_count,
                COUNT(*) FILTER (WHERE status='out_of_service')  AS out_count,
                COUNT(*) FILTER (WHERE status='reserved')        AS reserved_count,
                COUNT(*) FILTER (WHERE status='retired')         AS retired_count
               FROM fleet_core.equipment WHERE tenant_id=$1{proj_filter}""",
            *params_e
        )
        fuel_params: list = [tid]
        fuel_project_filter = ""
        if project_id:
            fuel_project_filter = " AND project_id=$2"
            fuel_params.append(project_id)

        fuel_stats = await conn.fetchrow(
            f"""SELECT
                COALESCE(SUM(quantity),0)   AS total_quantity,
                COALESCE(SUM(total_cost),0) AS total_cost
               FROM fleet_core.fuel_records
               WHERE tenant_id=$1{fuel_project_filter}""",
            *fuel_params
        )
        return {
            "vehicles":  _row(vstats),
            "equipment": _row(estats),
            "fuel": {
                "total_quantity_liters": float(fuel_stats["total_quantity"]),
                "total_cost":           float(fuel_stats["total_cost"]),
            },
        }
    finally:
        await conn.close()
