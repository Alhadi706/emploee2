import os
"""
PHASE PROJECT-CONTROL-01 — Project Execution, Progress Tracking, Contract Linkage
Prefix: /api/v1/project-control
"""
from fastapi import APIRouter, Header, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional
import asyncpg, os
from datetime import date, datetime

router = APIRouter(prefix="/api/v1/project-control", tags=["Project Control"])

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "5433"))
DB_NAME = os.getenv("DB_NAME", "digital_employees")
DB_USER = os.getenv("DB_USER", "digital")
DB_PASS = os.getenv("DB_PASSWORD", os.getenv("DB_PASS", "DigitalPass2026!"))


async def _conn():
    return await asyncpg.connect(
        host=DB_HOST, port=DB_PORT, database=DB_NAME,
        user=DB_USER, password=DB_PASS
    )


def _tenant(x_tenant_id: str) -> str:
    if not x_tenant_id or len(x_tenant_id) < 10:
        raise HTTPException(400, "X-Tenant-ID header required")
    return x_tenant_id.strip()


def _parse_date(v) -> Optional[date]:
    if v is None or v == "":
        return None
    if isinstance(v, date):
        return v
    try:
        return datetime.strptime(str(v)[:10], "%Y-%m-%d").date()
    except Exception:
        return None


# ─── Status auto-calc ────────────────────────────────────────────────────────

def _calc_status(progress: float, last_update: date) -> str:
    """Simple heuristic: if not updated in >7 days and < 100%, flag as delayed."""
    if progress >= 100:
        return "on_track"
    days_stale = (date.today() - last_update).days if last_update else 0
    if days_stale > 30:
        return "critical"
    if days_stale > 7:
        return "delayed"
    return "on_track"


# ─── Pydantic Models ─────────────────────────────────────────────────────────

class ProgressCreate(BaseModel):
    project_id: int
    site_id: Optional[int] = None
    contract_id: Optional[int] = None
    progress_percentage: float = Field(0, ge=0, le=100)
    last_update_date: Optional[str] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class ProgressUpdate(BaseModel):
    progress_percentage: Optional[float] = Field(None, ge=0, le=100)
    last_update_date: Optional[str] = None
    status: Optional[str] = None
    notes: Optional[str] = None
    site_id: Optional[int] = None
    contract_id: Optional[int] = None


class MilestoneCreate(BaseModel):
    project_id: int
    contract_id: Optional[int] = None
    milestone_name: str
    planned_percentage: float = Field(0, ge=0, le=100)
    actual_percentage: float = Field(0, ge=0, le=100)
    planned_date: Optional[str] = None
    actual_date: Optional[str] = None
    status: str = "pending"


class MilestoneUpdate(BaseModel):
    milestone_name: Optional[str] = None
    planned_percentage: Optional[float] = Field(None, ge=0, le=100)
    actual_percentage: Optional[float] = Field(None, ge=0, le=100)
    planned_date: Optional[str] = None
    actual_date: Optional[str] = None
    status: Optional[str] = None
    contract_id: Optional[int] = None


# ─── Dropdown helpers ────────────────────────────────────────────────────────

@router.get("/projects")
async def list_projects(x_tenant_id: str = Header(...)):
    tid = _tenant(x_tenant_id)
    conn = await _conn()
    try:
        rows = await conn.fetch(
            "SELECT id, name AS project_name, status FROM workspace.projects WHERE tenant_id=$1 ORDER BY name",
            tid
        )
        return {"projects": [dict(r) for r in rows]}
    finally:
        await conn.close()


@router.get("/projects/{project_id}/sites")
async def list_sites(project_id: int, x_tenant_id: str = Header(...)):
    tid = _tenant(x_tenant_id)
    conn = await _conn()
    try:
        rows = await conn.fetch(
            "SELECT id, name AS site_name FROM workspace.project_sites WHERE project_id=$1 AND tenant_id=$2 ORDER BY name",
            project_id, tid
        )
        return {"sites": [dict(r) for r in rows]}
    finally:
        await conn.close()


@router.get("/projects/{project_id}/contracts")
async def list_contracts_for_project(project_id: int, x_tenant_id: str = Header(...)):
    tid = _tenant(x_tenant_id)
    conn = await _conn()
    try:
        rows = await conn.fetch(
            """SELECT c.id, c.contract_number, c.contract_title, c.status,
                      ct.contractor_name
               FROM contracts_core.contracts c
               LEFT JOIN contracts_core.contractors ct ON ct.id = c.contractor_id
               WHERE c.project_id=$1 AND c.tenant_id=$2
               ORDER BY c.contract_number""",
            project_id, tid
        )
        return {"contracts": [dict(r) for r in rows]}
    finally:
        await conn.close()


# ─── Progress CRUD ───────────────────────────────────────────────────────────

@router.get("/progress")
async def list_progress(
    project_id: Optional[int] = None,
    site_id: Optional[int] = None,
    contract_id: Optional[int] = None,
    status: Optional[str] = None,
    limit: int = Query(100, ge=1, le=500),
    offset: int = 0,
    x_tenant_id: str = Header(...)
):
    tid = _tenant(x_tenant_id)
    conn = await _conn()
    try:
        filters = ["pp.tenant_id=$1"]
        params = [tid]
        idx = 2
        if project_id:
            filters.append(f"pp.project_id=${idx}"); params.append(project_id); idx += 1
        if site_id:
            filters.append(f"pp.site_id=${idx}"); params.append(site_id); idx += 1
        if contract_id:
            filters.append(f"pp.contract_id=${idx}"); params.append(contract_id); idx += 1
        if status:
            filters.append(f"pp.status=${idx}"); params.append(status); idx += 1

        where = " AND ".join(filters)
        rows = await conn.fetch(
            f"""SELECT pp.*,
                       p.name AS project_name,
                       ps.name AS site_name,
                       con.contract_number,
                       con.contract_title,
                       ct.contractor_name
                FROM project_control.project_progress pp
                LEFT JOIN workspace.projects p ON p.id = pp.project_id
                LEFT JOIN workspace.project_sites ps ON ps.id = pp.site_id
                LEFT JOIN contracts_core.contracts con ON con.id = pp.contract_id
                LEFT JOIN contracts_core.contractors ct ON ct.id = con.contractor_id
                WHERE {where}
                ORDER BY pp.updated_at DESC
                
                LIMIT ${idx} OFFSET ${idx+1}""",
            *params, limit, offset
        )
        total = await conn.fetchval(
            f"SELECT COUNT(*) FROM project_control.project_progress pp WHERE {where}",
            *params
        )
        return {"progress": [dict(r) for r in rows], "total": total}
    finally:
        await conn.close()


@router.post("/progress", status_code=201)
async def create_progress(body: ProgressCreate, x_tenant_id: str = Header(...)):
    tid = _tenant(x_tenant_id)
    conn = await _conn()
    try:
        # Validate project exists for tenant
        proj = await conn.fetchrow(
            "SELECT id FROM workspace.projects WHERE id=$1 AND tenant_id=$2", body.project_id, tid
        )
        if not proj:
            raise HTTPException(404, "المشروع غير موجود")

        # Validate contract if provided
        if body.contract_id:
            c = await conn.fetchrow(
                "SELECT id FROM contracts_core.contracts WHERE id=$1 AND tenant_id=$2",
                body.contract_id, tid
            )
            if not c:
                raise HTTPException(404, "العقد غير موجود أو لا ينتمي لهذا المستأجر")

        upd_date = _parse_date(body.last_update_date) or date.today()
        status = body.status or _calc_status(body.progress_percentage, upd_date)

        if status not in ("on_track", "delayed", "critical"):
            raise HTTPException(400, "الحالة يجب أن تكون: on_track / delayed / critical")

        row = await conn.fetchrow(
            """INSERT INTO project_control.project_progress
               (tenant_id, project_id, site_id, contract_id, progress_percentage,
                last_update_date, status, notes)
               VALUES ($1,$2,$3,$4,$5,$6,$7,$8)
               RETURNING *""",
            tid, body.project_id, body.site_id, body.contract_id,
            body.progress_percentage, upd_date, status, body.notes
        )
        return dict(row)
    except asyncpg.UniqueViolationError:
        raise HTTPException(409, "سجل تقدم لهذا المشروع والعقد موجود بالفعل — استخدم PUT للتحديث")
    finally:
        await conn.close()


@router.get("/progress/{progress_id}")
async def get_progress(progress_id: int, x_tenant_id: str = Header(...)):
    tid = _tenant(x_tenant_id)
    conn = await _conn()
    try:
        row = await conn.fetchrow(
            """SELECT pp.*,
                      p.name AS project_name, ps.name AS site_name,
                      con.contract_number, con.contract_title,
                      ct.contractor_name
               FROM project_control.project_progress pp
               LEFT JOIN workspace.projects p ON p.id = pp.project_id
               LEFT JOIN workspace.project_sites ps ON ps.id = pp.site_id
               LEFT JOIN contracts_core.contracts con ON con.id = pp.contract_id
               LEFT JOIN contracts_core.contractors ct ON ct.id = con.contractor_id
               WHERE pp.id=$1 AND pp.tenant_id=$2""",
            progress_id, tid
        )
        if not row:
            raise HTTPException(404, "سجل التقدم غير موجود")
        return dict(row)
    finally:
        await conn.close()


@router.put("/progress/{progress_id}")
async def update_progress(progress_id: int, body: ProgressUpdate, x_tenant_id: str = Header(...)):
    tid = _tenant(x_tenant_id)
    conn = await _conn()
    try:
        existing = await conn.fetchrow(
            "SELECT * FROM project_control.project_progress WHERE id=$1 AND tenant_id=$2",
            progress_id, tid
        )
        if not existing:
            raise HTTPException(404, "سجل التقدم غير موجود")

        new_pct = body.progress_percentage if body.progress_percentage is not None else float(existing["progress_percentage"])
        new_date = _parse_date(body.last_update_date) or existing["last_update_date"]
        new_status = body.status or _calc_status(new_pct, new_date)
        if new_status not in ("on_track", "delayed", "critical"):
            raise HTTPException(400, "الحالة يجب أن تكون: on_track / delayed / critical")

        new_site = body.site_id if body.site_id is not None else existing["site_id"]
        new_contract = body.contract_id if body.contract_id is not None else existing["contract_id"]
        new_notes = body.notes if body.notes is not None else existing["notes"]

        row = await conn.fetchrow(
            """UPDATE project_control.project_progress
               SET progress_percentage=$1, last_update_date=$2, status=$3,
                   site_id=$4, contract_id=$5, notes=$6, updated_at=NOW()
               WHERE id=$7 AND tenant_id=$8
               RETURNING *""",
            new_pct, new_date, new_status, new_site, new_contract, new_notes,
            progress_id, tid
        )
        return dict(row)
    finally:
        await conn.close()


# ─── Milestones CRUD ─────────────────────────────────────────────────────────

@router.get("/milestones")
async def list_milestones(
    project_id: Optional[int] = None,
    contract_id: Optional[int] = None,
    status: Optional[str] = None,
    limit: int = Query(200, ge=1, le=1000),
    offset: int = 0,
    x_tenant_id: str = Header(...)
):
    tid = _tenant(x_tenant_id)
    conn = await _conn()
    try:
        filters = ["pm.tenant_id=$1"]
        params = [tid]
        idx = 2
        if project_id:
            filters.append(f"pm.project_id=${idx}"); params.append(project_id); idx += 1
        if contract_id:
            filters.append(f"pm.contract_id=${idx}"); params.append(contract_id); idx += 1
        if status:
            filters.append(f"pm.status=${idx}"); params.append(status); idx += 1

        where = " AND ".join(filters)
        rows = await conn.fetch(
            f"""SELECT pm.*,
                       p.name AS project_name,
                       con.contract_number, con.contract_title,
                       ct.contractor_name
                FROM project_control.project_milestones pm
                LEFT JOIN workspace.projects p ON p.id = pm.project_id
                LEFT JOIN contracts_core.contracts con ON con.id = pm.contract_id
                LEFT JOIN contracts_core.contractors ct ON ct.id = con.contractor_id
                WHERE {where}
                ORDER BY pm.planned_date ASC NULLS LAST, pm.id ASC
                LIMIT ${idx} OFFSET ${idx+1}""",
            *params, limit, offset
        )
        total = await conn.fetchval(
            f"SELECT COUNT(*) FROM project_control.project_milestones pm WHERE {where}",
            *params
        )
        return {"milestones": [dict(r) for r in rows], "total": total}
    finally:
        await conn.close()


@router.post("/milestones", status_code=201)
async def create_milestone(body: MilestoneCreate, x_tenant_id: str = Header(...)):
    tid = _tenant(x_tenant_id)
    conn = await _conn()
    try:
        proj = await conn.fetchrow(
            "SELECT id FROM workspace.projects WHERE id=$1 AND tenant_id=$2", body.project_id, tid
        )
        if not proj:
            raise HTTPException(404, "المشروع غير موجود")

        if body.contract_id:
            c = await conn.fetchrow(
                "SELECT id FROM contracts_core.contracts WHERE id=$1 AND tenant_id=$2",
                body.contract_id, tid
            )
            if not c:
                raise HTTPException(404, "العقد غير موجود")

        valid_statuses = ("pending", "in_progress", "completed", "delayed")
        if body.status not in valid_statuses:
            raise HTTPException(400, f"الحالة يجب أن تكون إحدى: {', '.join(valid_statuses)}")

        row = await conn.fetchrow(
            """INSERT INTO project_control.project_milestones
               (tenant_id, project_id, contract_id, milestone_name,
                planned_percentage, actual_percentage, planned_date, actual_date, status)
               VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9)
               RETURNING *""",
            tid, body.project_id, body.contract_id, body.milestone_name,
            body.planned_percentage, body.actual_percentage,
            _parse_date(body.planned_date), _parse_date(body.actual_date),
            body.status
        )
        return dict(row)
    finally:
        await conn.close()


@router.get("/milestones/{milestone_id}")
async def get_milestone(milestone_id: int, x_tenant_id: str = Header(...)):
    tid = _tenant(x_tenant_id)
    conn = await _conn()
    try:
        row = await conn.fetchrow(
            """SELECT pm.*, p.name AS project_name,
                      con.contract_number, con.contract_title, ct.contractor_name
               FROM project_control.project_milestones pm
               LEFT JOIN workspace.projects p ON p.id = pm.project_id
               LEFT JOIN contracts_core.contracts con ON con.id = pm.contract_id
               LEFT JOIN contracts_core.contractors ct ON ct.id = con.contractor_id
               WHERE pm.id=$1 AND pm.tenant_id=$2""",
            milestone_id, tid
        )
        if not row:
            raise HTTPException(404, "المرحلة غير موجودة")
        return dict(row)
    finally:
        await conn.close()


@router.put("/milestones/{milestone_id}")
async def update_milestone(milestone_id: int, body: MilestoneUpdate, x_tenant_id: str = Header(...)):
    tid = _tenant(x_tenant_id)
    conn = await _conn()
    try:
        existing = await conn.fetchrow(
            "SELECT * FROM project_control.project_milestones WHERE id=$1 AND tenant_id=$2",
            milestone_id, tid
        )
        if not existing:
            raise HTTPException(404, "المرحلة غير موجودة")

        name = body.milestone_name or existing["milestone_name"]
        p_pct = body.planned_percentage if body.planned_percentage is not None else float(existing["planned_percentage"])
        a_pct = body.actual_percentage if body.actual_percentage is not None else float(existing["actual_percentage"])
        p_date = _parse_date(body.planned_date) if body.planned_date is not None else existing["planned_date"]
        a_date = _parse_date(body.actual_date) if body.actual_date is not None else existing["actual_date"]
        status = body.status or existing["status"]
        contract_id = body.contract_id if body.contract_id is not None else existing["contract_id"]

        valid_statuses = ("pending", "in_progress", "completed", "delayed")
        if status not in valid_statuses:
            raise HTTPException(400, f"الحالة يجب أن تكون إحدى: {', '.join(valid_statuses)}")

        row = await conn.fetchrow(
            """UPDATE project_control.project_milestones
               SET milestone_name=$1, planned_percentage=$2, actual_percentage=$3,
                   planned_date=$4, actual_date=$5, status=$6, contract_id=$7,
                   updated_at=NOW()
               WHERE id=$8 AND tenant_id=$9
               RETURNING *""",
            name, p_pct, a_pct, p_date, a_date, status, contract_id,
            milestone_id, tid
        )
        return dict(row)
    finally:
        await conn.close()


# ─── Summary / AI Brain endpoint ─────────────────────────────────────────────

@router.get("/summary")
async def get_summary(
    project_id: Optional[int] = None,
    x_tenant_id: str = Header(...)
):
    tid = _tenant(x_tenant_id)
    conn = await _conn()
    try:
        proj_filter = "AND pp.project_id=$2" if project_id else ""
        proj_params = [tid, project_id] if project_id else [tid]

        # Progress stats per project
        progress_rows = await conn.fetch(
            f"""SELECT pp.project_id, p.name AS project_name,
                       COUNT(*) as contract_count,
                       AVG(pp.progress_percentage) as avg_progress,
                       SUM(CASE WHEN pp.status='on_track' THEN 1 ELSE 0 END) as on_track,
                       SUM(CASE WHEN pp.status='delayed' THEN 1 ELSE 0 END) as delayed,
                       SUM(CASE WHEN pp.status='critical' THEN 1 ELSE 0 END) as critical
                FROM project_control.project_progress pp
                LEFT JOIN workspace.projects p ON p.id = pp.project_id
                WHERE pp.tenant_id=$1 {proj_filter}
                GROUP BY pp.project_id, p.name
                ORDER BY avg_progress DESC""",
            *proj_params
        )

        # Milestone stats
        ms_filter = "AND pm.project_id=$2" if project_id else ""
        ms_rows = await conn.fetch(
            f"""SELECT
                COUNT(*) as total,
                SUM(CASE WHEN pm.status='completed' THEN 1 ELSE 0 END) as completed,
                SUM(CASE WHEN pm.status='delayed' THEN 1 ELSE 0 END) as delayed,
                SUM(CASE WHEN pm.status='in_progress' THEN 1 ELSE 0 END) as in_progress,
                SUM(CASE WHEN pm.status='pending' THEN 1 ELSE 0 END) as pending
               FROM project_control.project_milestones pm
               WHERE pm.tenant_id=$1 {ms_filter}""",
            *(proj_params)
        )

        # Delayed contracts (via progress)
        delayed_rows = await conn.fetch(
            f"""SELECT pp.contract_id, con.contract_number, con.contract_title,
                       ct.contractor_name, pp.progress_percentage, pp.status,
                       pp.last_update_date
                FROM project_control.project_progress pp
                LEFT JOIN contracts_core.contracts con ON con.id = pp.contract_id
                LEFT JOIN contracts_core.contractors ct ON ct.id = con.contractor_id
                WHERE pp.tenant_id=$1 AND pp.status IN ('delayed','critical') {proj_filter}
                ORDER BY pp.status DESC, pp.progress_percentage ASC""",
            *proj_params
        )

        ms = dict(ms_rows[0]) if ms_rows else {}

        return {
            "tenant_id": tid,
            "project_id": project_id,
            "projects_summary": [
                {**dict(r), "avg_progress": round(float(r["avg_progress"] or 0), 2)}
                for r in progress_rows
            ],
            "milestones": {
                "total": int(ms.get("total") or 0),
                "completed": int(ms.get("completed") or 0),
                "in_progress": int(ms.get("in_progress") or 0),
                "delayed": int(ms.get("delayed") or 0),
                "pending": int(ms.get("pending") or 0),
            },
            "delayed_contracts": [dict(r) for r in delayed_rows],
        }
    finally:
        await conn.close()
