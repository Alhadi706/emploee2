import os
"""
HR Structure Router — PHASE HR-GOVERNMENT-STRUCTURE-01
=======================================================
Government-grade HR structure layer:
  hr_core.grades                — درجات وظيفية
  hr_core.positions             — ملاك وظيفي (authorized positions)
  hr_core.job_titles            — مسميات وظيفية رسمية
  hr_core.position_assignments  — تعيين موظف على منصب
  hr_core.employee_promotions   — سجلات الترقيات

tenant_id convention: TEXT (same as workspace.*)
API prefix: /api/v1/hr-structure
"""

import logging
from datetime import date, datetime
from typing import Optional, List

from fastapi import APIRouter, Header, Query, HTTPException
from pydantic import BaseModel
import asyncpg

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/hr-structure", tags=["HR Government Structure"])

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

def _row(r):
    if r is None:
        return None
    return {k: (float(v) if hasattr(v, "__float__") and not isinstance(v, (int, bool)) else v)
            for k, v in dict(r).items()}

def _rows(rs):
    return [_row(r) for r in rs]


# ══════════════════════════════════════════════════════════════════
# PYDANTIC MODELS
# ══════════════════════════════════════════════════════════════════

class GradeIn(BaseModel):
    grade_code: str
    grade_name: str
    grade_name_ar: Optional[str] = None
    grade_level: int
    rank_order: Optional[int] = None
    base_salary_min: float = 0.0
    base_salary_max: float = 0.0
    description: Optional[str] = None
    status: str = "active"

class JobTitleIn(BaseModel):
    title_code: str
    title_name: str
    category: Optional[str] = None
    status: str = "active"
    notes: Optional[str] = None

class PositionIn(BaseModel):
    position_code: str
    position_name: str
    position_name_ar: Optional[str] = None
    department_id: Optional[int] = None
    grade_id: Optional[int] = None
    authorized_headcount: int = 1
    description: Optional[str] = None
    status: str = "active"

class AssignmentIn(BaseModel):
    employee_id: int
    position_id: int
    project_id: Optional[int] = None
    site_id: Optional[int] = None
    assigned_at: Optional[date] = None
    notes: Optional[str] = None

class PromotionIn(BaseModel):
    employee_id: int
    from_grade_id: Optional[int] = None
    to_grade_id: int
    promotion_date: date
    decision_number: Optional[str] = None
    notes: Optional[str] = None


# ══════════════════════════════════════════════════════════════════
# REFERENCE DATA (for dropdowns)
# ══════════════════════════════════════════════════════════════════

@router.get("/ref/departments")
async def list_departments(x_tenant_id: Optional[str] = Header(None)):
    """Workspace departments for dropdown filters."""
    conn = await _conn()
    try:
        rows = await conn.fetch(
            "SELECT id, name, name_ar, code FROM workspace.departments WHERE status='active' ORDER BY name"
        )
        return _rows(rows)
    finally:
        await conn.close()

@router.get("/ref/employees")
async def list_employees(x_tenant_id: Optional[str] = Header(None)):
    """Workspace employees for assignment dropdowns."""
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        rows = await conn.fetch(
            "SELECT id, name, role, department FROM workspace.employees WHERE tenant_id=$1 ORDER BY name",
            tid,
        )
        return _rows(rows)
    finally:
        await conn.close()

@router.get("/ref/projects")
async def list_projects(x_tenant_id: Optional[str] = Header(None)):
    """Projects for optional deployment linkage."""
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


# ══════════════════════════════════════════════════════════════════
# GRADES  (درجات وظيفية)
# ══════════════════════════════════════════════════════════════════

@router.get("/grades")
async def list_grades(
    status: Optional[str] = Query(None),
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        where = "tenant_id=$1"
        params: list = [tid]
        if status:
            where += " AND status=$2"; params.append(status)
        rows = await conn.fetch(
            f"SELECT * FROM hr_core.grades WHERE {where} ORDER BY grade_level",
            *params,
        )
        return _rows(rows)
    finally:
        await conn.close()

@router.get("/grades/{grade_id}")
async def get_grade(grade_id: int, x_tenant_id: Optional[str] = Header(None)):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        row = await conn.fetchrow(
            "SELECT * FROM hr_core.grades WHERE id=$1 AND tenant_id=$2", grade_id, tid
        )
        if not row:
            raise HTTPException(404, "Grade not found")
        return _row(row)
    finally:
        await conn.close()

@router.post("/grades", status_code=201)
async def create_grade(body: GradeIn, x_tenant_id: Optional[str] = Header(None)):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        # Check code uniqueness within tenant
        existing = await conn.fetchval(
            "SELECT id FROM hr_core.grades WHERE tenant_id=$1 AND grade_code=$2", tid, body.grade_code
        )
        if existing:
            raise HTTPException(409, f"Grade code '{body.grade_code}' already exists")
        row = await conn.fetchrow("""
            INSERT INTO hr_core.grades
                (tenant_id, grade_code, grade_name, grade_name_ar, grade_level, rank_order,
                 base_salary_min, base_salary_max, description, status)
            VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10)
            RETURNING *
        """, tid, body.grade_code, body.grade_name, body.grade_name_ar,
             body.grade_level, body.rank_order or body.grade_level,
             body.base_salary_min, body.base_salary_max, body.description, body.status)
        return _row(row)
    finally:
        await conn.close()

@router.put("/grades/{grade_id}")
async def update_grade(grade_id: int, body: GradeIn, x_tenant_id: Optional[str] = Header(None)):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        row = await conn.fetchrow("""
            UPDATE hr_core.grades
            SET grade_code=$3, grade_name=$4, grade_name_ar=$5, grade_level=$6,
                rank_order=$7, base_salary_min=$8, base_salary_max=$9,
                description=$10, status=$11, updated_at=NOW()
            WHERE id=$1 AND tenant_id=$2
            RETURNING *
        """, grade_id, tid, body.grade_code, body.grade_name, body.grade_name_ar,
             body.grade_level, body.rank_order or body.grade_level,
             body.base_salary_min, body.base_salary_max, body.description, body.status)
        if not row:
            raise HTTPException(404, "Grade not found")
        return _row(row)
    finally:
        await conn.close()

@router.delete("/grades/{grade_id}", status_code=204)
async def delete_grade(grade_id: int, x_tenant_id: Optional[str] = Header(None)):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        # Block deletion if used in positions or promotions
        in_use = await conn.fetchval(
            "SELECT COUNT(*) FROM hr_core.positions WHERE grade_id=$1 AND tenant_id=$2", grade_id, tid
        )
        if in_use:
            raise HTTPException(409, "Grade is used by one or more positions")
        await conn.execute(
            "DELETE FROM hr_core.grades WHERE id=$1 AND tenant_id=$2", grade_id, tid
        )
    finally:
        await conn.close()


# ══════════════════════════════════════════════════════════════════
# JOB TITLES  (مسميات وظيفية)
# ══════════════════════════════════════════════════════════════════

@router.get("/job-titles")
async def list_job_titles(
    category: Optional[str] = Query(None),
    status:   Optional[str] = Query(None),
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        where = "tenant_id=$1"
        params: list = [tid]
        if category:
            where += f" AND category=${len(params)+1}"; params.append(category)
        if status:
            where += f" AND status=${len(params)+1}"; params.append(status)
        rows = await conn.fetch(
            f"SELECT * FROM hr_core.job_titles WHERE {where} ORDER BY title_name", *params
        )
        return _rows(rows)
    finally:
        await conn.close()

@router.get("/job-titles/{title_id}")
async def get_job_title(title_id: int, x_tenant_id: Optional[str] = Header(None)):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        row = await conn.fetchrow(
            "SELECT * FROM hr_core.job_titles WHERE id=$1 AND tenant_id=$2", title_id, tid
        )
        if not row:
            raise HTTPException(404, "Job title not found")
        return _row(row)
    finally:
        await conn.close()

@router.post("/job-titles", status_code=201)
async def create_job_title(body: JobTitleIn, x_tenant_id: Optional[str] = Header(None)):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        existing = await conn.fetchval(
            "SELECT id FROM hr_core.job_titles WHERE tenant_id=$1 AND title_code=$2", tid, body.title_code
        )
        if existing:
            raise HTTPException(409, f"Title code '{body.title_code}' already exists")
        row = await conn.fetchrow("""
            INSERT INTO hr_core.job_titles (tenant_id, title_code, title_name, category, status, notes)
            VALUES ($1,$2,$3,$4,$5,$6) RETURNING *
        """, tid, body.title_code, body.title_name, body.category, body.status, body.notes)
        return _row(row)
    finally:
        await conn.close()

@router.put("/job-titles/{title_id}")
async def update_job_title(title_id: int, body: JobTitleIn, x_tenant_id: Optional[str] = Header(None)):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        row = await conn.fetchrow("""
            UPDATE hr_core.job_titles
            SET title_code=$3, title_name=$4, category=$5, status=$6, notes=$7, updated_at=NOW()
            WHERE id=$1 AND tenant_id=$2 RETURNING *
        """, title_id, tid, body.title_code, body.title_name, body.category, body.status, body.notes)
        if not row:
            raise HTTPException(404, "Job title not found")
        return _row(row)
    finally:
        await conn.close()

@router.delete("/job-titles/{title_id}", status_code=204)
async def delete_job_title(title_id: int, x_tenant_id: Optional[str] = Header(None)):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        await conn.execute(
            "DELETE FROM hr_core.job_titles WHERE id=$1 AND tenant_id=$2", title_id, tid
        )
    finally:
        await conn.close()


# ══════════════════════════════════════════════════════════════════
# AUTHORIZED POSITIONS  (الملاك الوظيفي)
# ══════════════════════════════════════════════════════════════════

@router.get("/positions")
async def list_positions(
    department_id: Optional[int] = Query(None),
    status:        Optional[str] = Query(None),
    x_tenant_id:   Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        where = "p.tenant_id=$1"
        params: list = [tid]
        if department_id:
            where += f" AND p.department_id=${len(params)+1}"; params.append(department_id)
        if status:
            where += f" AND p.status=${len(params)+1}"; params.append(status)
        rows = await conn.fetch(f"""
            SELECT
              p.*,
              g.grade_name,
              g.grade_level,
              g.base_salary_min,
              g.base_salary_max,
              d.name  AS department_name,
              d.code  AS department_code
            FROM hr_core.positions p
            LEFT JOIN hr_core.grades           g ON g.id = p.grade_id
            LEFT JOIN workspace.departments    d ON d.id = p.department_id
            WHERE {where}
            ORDER BY p.position_code
        """, *params)
        return _rows(rows)
    finally:
        await conn.close()

@router.get("/positions/{position_id}")
async def get_position(position_id: int, x_tenant_id: Optional[str] = Header(None)):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        row = await conn.fetchrow("""
            SELECT p.*, g.grade_name, g.grade_level, d.name AS department_name
            FROM hr_core.positions p
            LEFT JOIN hr_core.grades        g ON g.id = p.grade_id
            LEFT JOIN workspace.departments d ON d.id = p.department_id
            WHERE p.id=$1 AND p.tenant_id=$2
        """, position_id, tid)
        if not row:
            raise HTTPException(404, "Position not found")
        return _row(row)
    finally:
        await conn.close()

@router.post("/positions", status_code=201)
async def create_position(body: PositionIn, x_tenant_id: Optional[str] = Header(None)):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        existing = await conn.fetchval(
            "SELECT id FROM hr_core.positions WHERE tenant_id=$1 AND position_code=$2", tid, body.position_code
        )
        if existing:
            raise HTTPException(409, f"Position code '{body.position_code}' already exists")
        row = await conn.fetchrow("""
            INSERT INTO hr_core.positions
                (tenant_id, position_code, position_name, position_name_ar,
                 department_id, grade_id, authorized_headcount, description, status)
            VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9)
            RETURNING *
        """, tid, body.position_code, body.position_name, body.position_name_ar,
             body.department_id, body.grade_id, body.authorized_headcount,
             body.description, body.status)
        return _row(row)
    finally:
        await conn.close()

@router.put("/positions/{position_id}")
async def update_position(position_id: int, body: PositionIn, x_tenant_id: Optional[str] = Header(None)):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        # Rule: occupied cannot exceed new authorized
        occ = await conn.fetchval(
            "SELECT occupied_headcount FROM hr_core.positions WHERE id=$1 AND tenant_id=$2",
            position_id, tid,
        )
        if occ is not None and body.authorized_headcount < occ:
            raise HTTPException(
                400,
                f"authorized_headcount ({body.authorized_headcount}) cannot be less than "
                f"occupied_headcount ({occ})"
            )
        row = await conn.fetchrow("""
            UPDATE hr_core.positions
            SET position_code=$3, position_name=$4, position_name_ar=$5,
                department_id=$6, grade_id=$7, authorized_headcount=$8,
                description=$9, status=$10, updated_at=NOW()
            WHERE id=$1 AND tenant_id=$2 RETURNING *
        """, position_id, tid, body.position_code, body.position_name,
             body.position_name_ar, body.department_id, body.grade_id,
             body.authorized_headcount, body.description, body.status)
        if not row:
            raise HTTPException(404, "Position not found")
        return _row(row)
    finally:
        await conn.close()

@router.delete("/positions/{position_id}", status_code=204)
async def delete_position(position_id: int, x_tenant_id: Optional[str] = Header(None)):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        in_use = await conn.fetchval(
            "SELECT COUNT(*) FROM hr_core.position_assignments WHERE position_id=$1 AND status='active'",
            position_id,
        )
        if in_use:
            raise HTTPException(409, "Position has active assignments")
        await conn.execute(
            "DELETE FROM hr_core.positions WHERE id=$1 AND tenant_id=$2", position_id, tid
        )
    finally:
        await conn.close()


# ══════════════════════════════════════════════════════════════════
# POSITION ASSIGNMENTS  (تعيين موظف على منصب)
# ══════════════════════════════════════════════════════════════════

@router.get("/assignments")
async def list_assignments(
    position_id:  Optional[int] = Query(None),
    employee_id:  Optional[int] = Query(None),
    project_id:   Optional[int] = Query(None),
    status:       Optional[str] = Query(None),
    x_tenant_id:  Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        where = "a.tenant_id=$1"
        params: list = [tid]
        if position_id:
            where += f" AND a.position_id=${len(params)+1}"; params.append(position_id)
        if employee_id:
            where += f" AND a.employee_id=${len(params)+1}"; params.append(employee_id)
        if project_id:
            where += f" AND a.project_id=${len(params)+1}"; params.append(project_id)
        if status:
            where += f" AND a.status=${len(params)+1}"; params.append(status)
        rows = await conn.fetch(f"""
            SELECT
              a.*,
              e.name          AS employee_name,
              e.role          AS employee_role,
              pos.position_name,
              pos.position_code,
              g.grade_name,
              pr.name         AS project_name
            FROM hr_core.position_assignments a
            JOIN workspace.employees       e   ON e.id    = a.employee_id
            JOIN hr_core.positions         pos ON pos.id  = a.position_id
            LEFT JOIN hr_core.grades       g   ON g.id    = pos.grade_id
            LEFT JOIN workspace.projects   pr  ON pr.id   = a.project_id
            WHERE {where}
            ORDER BY a.assigned_at DESC
        """, *params)
        return _rows(rows)
    finally:
        await conn.close()

@router.post("/assignments", status_code=201)
async def create_assignment(body: AssignmentIn, x_tenant_id: Optional[str] = Header(None)):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        # Rule 1: No conflicting active assignment for same employee+position
        conflict = await conn.fetchval("""
            SELECT id FROM hr_core.position_assignments
            WHERE tenant_id=$1 AND employee_id=$2 AND position_id=$3 AND status='active'
        """, tid, body.employee_id, body.position_id)
        if conflict:
            raise HTTPException(409, "Employee already has an active assignment to this position")

        # Rule 2: Check authorized_headcount vs occupied
        pos = await conn.fetchrow(
            "SELECT authorized_headcount, occupied_headcount FROM hr_core.positions WHERE id=$1 AND tenant_id=$2",
            body.position_id, tid,
        )
        if not pos:
            raise HTTPException(404, "Position not found")
        if pos["occupied_headcount"] >= pos["authorized_headcount"]:
            raise HTTPException(400,
                f"Position headcount full: {pos['occupied_headcount']}/{pos['authorized_headcount']}")

        async with conn.transaction():
            row = await conn.fetchrow("""
                INSERT INTO hr_core.position_assignments
                    (tenant_id, employee_id, position_id, project_id, site_id, assigned_at, status, notes)
                VALUES ($1,$2,$3,$4,$5,$6,'active',$7)
                RETURNING *
            """, tid, body.employee_id, body.position_id, body.project_id,
                 body.site_id, body.assigned_at or date.today(), body.notes)
            # Increment occupied count
            await conn.execute(
                "UPDATE hr_core.positions SET occupied_headcount=occupied_headcount+1 WHERE id=$1",
                body.position_id,
            )
        return _row(row)
    finally:
        await conn.close()

@router.delete("/assignments/{assignment_id}", status_code=204)
async def delete_assignment(assignment_id: int, x_tenant_id: Optional[str] = Header(None)):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        asgn = await conn.fetchrow(
            "SELECT position_id, status FROM hr_core.position_assignments WHERE id=$1 AND tenant_id=$2",
            assignment_id, tid,
        )
        if not asgn:
            raise HTTPException(404, "Assignment not found")
        async with conn.transaction():
            await conn.execute(
                "DELETE FROM hr_core.position_assignments WHERE id=$1 AND tenant_id=$2",
                assignment_id, tid,
            )
            if asgn["status"] == "active":
                await conn.execute(
                    "UPDATE hr_core.positions SET occupied_headcount=GREATEST(0,occupied_headcount-1) WHERE id=$1",
                    asgn["position_id"],
                )
    finally:
        await conn.close()


# ══════════════════════════════════════════════════════════════════
# PROMOTIONS  (سجلات الترقيات)
# ══════════════════════════════════════════════════════════════════

@router.get("/promotions")
async def list_promotions(
    employee_id: Optional[int] = Query(None),
    x_tenant_id: Optional[str] = Header(None),
):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        where = "p.tenant_id=$1"
        params: list = [tid]
        if employee_id:
            where += " AND p.employee_id=$2"; params.append(employee_id)
        rows = await conn.fetch(f"""
            SELECT
              p.*,
              e.name          AS employee_name,
              fg.grade_name   AS from_grade_name,
              fg.grade_level  AS from_grade_level,
              tg.grade_name   AS to_grade_name,
              tg.grade_level  AS to_grade_level
            FROM hr_core.employee_promotions p
            JOIN workspace.employees       e  ON e.id = p.employee_id
            LEFT JOIN hr_core.grades       fg ON fg.id = p.from_grade_id
            JOIN  hr_core.grades           tg ON tg.id = p.to_grade_id
            WHERE {where}
            ORDER BY p.promotion_date DESC
        """, *params)
        return _rows(rows)
    finally:
        await conn.close()

@router.post("/promotions", status_code=201)
async def create_promotion(body: PromotionIn, x_tenant_id: Optional[str] = Header(None)):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        # Rule: to_grade must have higher rank_order than from_grade if from is provided
        if body.from_grade_id:
            from_rank = await conn.fetchval(
                "SELECT rank_order FROM hr_core.grades WHERE id=$1 AND tenant_id=$2",
                body.from_grade_id, tid,
            )
            to_rank = await conn.fetchval(
                "SELECT rank_order FROM hr_core.grades WHERE id=$1 AND tenant_id=$2",
                body.to_grade_id, tid,
            )
            if from_rank is not None and to_rank is not None and to_rank <= from_rank:
                raise HTTPException(400,
                    f"Promotion must move to a higher rank (from rank {from_rank} → to rank {to_rank})")

        row = await conn.fetchrow("""
            INSERT INTO hr_core.employee_promotions
                (tenant_id, employee_id, from_grade_id, to_grade_id,
                 promotion_date, decision_number, notes)
            VALUES ($1,$2,$3,$4,$5,$6,$7)
            RETURNING *
        """, tid, body.employee_id, body.from_grade_id, body.to_grade_id,
             body.promotion_date, body.decision_number, body.notes)
        return _row(row)
    finally:
        await conn.close()

@router.delete("/promotions/{promotion_id}", status_code=204)
async def delete_promotion(promotion_id: int, x_tenant_id: Optional[str] = Header(None)):
    tid = _tid(x_tenant_id)
    conn = await _conn()
    try:
        await conn.execute(
            "DELETE FROM hr_core.employee_promotions WHERE id=$1 AND tenant_id=$2",
            promotion_id, tid,
        )
    finally:
        await conn.close()


# ══════════════════════════════════════════════════════════════════
# SUMMARY / BRAIN-QUERYABLE ENDPOINT
# ══════════════════════════════════════════════════════════════════

@router.get("/summary")
async def hr_structure_summary(
    department_id: Optional[int] = Query(None),
    project_id:    Optional[int] = Query(None),
    x_tenant_id:   Optional[str] = Header(None),
):
    """
    Cross-table HR structure summary — queryable by AI brain.
    Answers: headcount status, grades, vacancies, recent promotions.
    """
    tid = _tid(x_tenant_id)
    pf  = f" AND project_id={project_id}" if project_id else ""
    df  = f" AND department_id={department_id}" if department_id else ""
    conn = await _conn()
    try:
        grades_count = await conn.fetchval(
            "SELECT COUNT(*) FROM hr_core.grades WHERE tenant_id=$1 AND status='active'", tid)
        titles_count = await conn.fetchval(
            "SELECT COUNT(*) FROM hr_core.job_titles WHERE tenant_id=$1 AND status='active'", tid)
        positions = await conn.fetchrow(f"""
            SELECT
              COUNT(*) AS total,
              SUM(authorized_headcount) AS authorized,
              SUM(occupied_headcount)   AS occupied,
              SUM(authorized_headcount - occupied_headcount) AS vacancies
            FROM hr_core.positions WHERE tenant_id=$1 {df}
        """, tid)
        assignments = await conn.fetchrow(f"""
            SELECT COUNT(*) AS total,
              COUNT(*) FILTER (WHERE status='active') AS active
            FROM hr_core.position_assignments WHERE tenant_id=$1 {pf}
        """, tid)
        promotions_ytd = await conn.fetchval("""
            SELECT COUNT(*) FROM hr_core.employee_promotions
            WHERE tenant_id=$1 AND EXTRACT(YEAR FROM promotion_date)=EXTRACT(YEAR FROM NOW())
        """, tid)
        return {
            "generated_at": datetime.utcnow().isoformat(),
            "tenant_id": tid,
            "department_filter": department_id,
            "project_filter": project_id,
            "grades": {"active": grades_count},
            "job_titles": {"active": titles_count},
            "positions": _row(positions),
            "assignments": _row(assignments),
            "promotions_ytd": promotions_ytd,
        }
    finally:
        await conn.close()
