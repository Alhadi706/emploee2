import os
from fastapi import APIRouter, Depends, HTTPException, Header
from typing import Optional, List
import asyncpg
from datetime import datetime, date
import logging

router = APIRouter(prefix="/api/v1/workspace", tags=["Employees"])
logger = logging.getLogger(__name__)

async def get_db_connection():
    return await asyncpg.connect(
        host="localhost",
        port=5433,
        user="digital",
        password=os.getenv("DB_PASSWORD", "DigitalPass2026!"),
        database="digital_employees"
    )

def _format_employee(row: dict) -> dict:
    """Normalize hr_core.employees row to a flat dict the frontend expects."""
    first = row.get("first_name") or ""
    last  = row.get("last_name") or ""
    first_ar = row.get("first_name_ar") or ""
    last_ar  = row.get("last_name_ar") or ""
    full_name    = f"{first} {last}".strip() or row.get("employee_number", "")
    full_name_ar = f"{first_ar} {last_ar}".strip()
    grade_name  = row.get("grade_name") or row.get("grade_name_ar") or ""
    grade_min   = float(row.get("base_salary_min") or 0)
    grade_max   = float(row.get("base_salary_max") or 0)
    salary_mid  = (grade_min + grade_max) / 2 if grade_max > 0 else grade_min

    hire = row.get("hire_date")
    hire_str = hire.isoformat() if hasattr(hire, "isoformat") else (str(hire) if hire else None)
    created = row.get("created_at")
    created_str = created.isoformat() if hasattr(created, "isoformat") else (str(created) if created else None)

    return {
        "id":              row.get("id"),
        "employee_number": row.get("employee_number"),
        "name":            full_name,
        "name_ar":         full_name_ar,
        "first_name":      first,
        "last_name":       last,
        "first_name_ar":   first_ar,
        "last_name_ar":    last_ar,
        "email":           row.get("email"),
        "phone":           row.get("phone"),
        "national_id":     row.get("national_id"),
        "gender":          row.get("gender"),
        # role = position name, department = position department
        "role":            row.get("position_name") or row.get("position_name_ar") or "",
        "department":      row.get("dept_name") or row.get("position_department") or "",
        "position_id":     row.get("position_id"),
        "position_name":   row.get("position_name"),
        "position_name_ar":row.get("position_name_ar"),
        "grade_id":        row.get("grade_id"),
        "grade_name":      grade_name,
        "grade_level":     row.get("grade_level"),
        # salary: use midpoint of grade band as representative value
        "salary":          salary_mid,
        "base_salary_min": grade_min,
        "base_salary_max": grade_max,
        "employment_status": row.get("employment_status"),
        "hire_date":       hire_str,
        "created_at":      created_str,
        "project_id":      row.get("project_id"),
        "site_id":         row.get("site_id"),
        "is_active":       row.get("is_active", True),
        "annual_leave_balance": float(row.get("annual_leave_balance") or 0),
        "sick_leave_balance":   float(row.get("sick_leave_balance") or 0),
    }

_EMP_SELECT = """
    SELECT
        e.id, e.employee_number, e.first_name, e.last_name,
        e.first_name_ar, e.last_name_ar, e.national_id,
        e.gender, e.email, e.phone,
        e.position_id, e.grade_id, e.hire_date,
        e.employment_status, e.is_active, e.created_at,
        e.project_id, e.site_id,
        e.annual_leave_balance, e.sick_leave_balance,
        p.position_name, p.position_name_ar,
        p.department AS position_department,
        g.grade_name, g.grade_name_ar, g.grade_level,
        g.base_salary_min, g.base_salary_max
    FROM hr_core.employees e
    LEFT JOIN hr_core.positions p ON e.position_id = p.id
    LEFT JOIN hr_core.grades   g ON e.grade_id    = g.id
"""

@router.get("/employees")
async def get_employees(
    x_tenant_id: str = Header(..., alias="X-Tenant-ID"),
    limit: int = 200,
    offset: int = 0,
    search: str = "",
):
    """Get all employees from hr_core.employees with grade and position info."""
    try:
        conn = await get_db_connection()
        try:
            if search:
                query = _EMP_SELECT + """
                    WHERE (e.first_name ILIKE $3 OR e.last_name ILIKE $3
                           OR e.first_name_ar ILIKE $3 OR e.last_name_ar ILIKE $3
                           OR e.employee_number ILIKE $3)
                    ORDER BY e.created_at DESC LIMIT $1 OFFSET $2
                """
                rows = await conn.fetch(query, limit, offset, f"%{search}%")
            else:
                query = _EMP_SELECT + " ORDER BY e.created_at DESC LIMIT $1 OFFSET $2"
                rows = await conn.fetch(query, limit, offset)

            employees = [_format_employee(dict(r)) for r in rows]
            logger.info(f"✅ Retrieved {len(employees)} employees from hr_core")
            return employees
        finally:
            await conn.close()
    except Exception as e:
        logger.error(f"❌ Error fetching employees: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/employees")
async def create_employee(
    employee_data: dict,
    x_tenant_id: str = Header(..., alias="X-Tenant-ID")
):
    """Create a new employee in hr_core.employees"""
    try:
        conn = await get_db_connection()
        try:
            hire_date = None
            if employee_data.get("hire_date"):
                try:
                    hire_date = date.fromisoformat(employee_data["hire_date"][:10])
                except Exception:
                    pass

            # Support both flat (name) and structured (first_name/last_name) input
            first_name = employee_data.get("first_name") or ""
            last_name  = employee_data.get("last_name") or ""
            if not first_name and not last_name:
                parts = (employee_data.get("name") or "").split(" ", 1)
                first_name = parts[0]
                last_name  = parts[1] if len(parts) > 1 else ""

            query = """
                INSERT INTO hr_core.employees (
                    first_name, last_name, first_name_ar, last_name_ar,
                    email, phone, national_id, gender,
                    position_id, grade_id, hire_date,
                    employment_status, is_active,
                    project_id, site_id
                ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15)
                RETURNING id, first_name, last_name, employee_number, created_at
            """
            result = await conn.fetchrow(
                query,
                first_name,
                last_name,
                employee_data.get("first_name_ar") or "",
                employee_data.get("last_name_ar") or "",
                employee_data.get("email"),
                employee_data.get("phone"),
                employee_data.get("national_id"),
                employee_data.get("gender"),
                employee_data.get("position_id") or None,
                employee_data.get("grade_id") or None,
                hire_date,
                employee_data.get("employment_status", "active"),
                True,
                employee_data.get("project_id") or None,
                employee_data.get("site_id") or None,
            )
            emp_id = result["id"]
            # Fetch full row with joins for response
            row = await conn.fetchrow(_EMP_SELECT + " WHERE e.id = $1", emp_id)
            logger.info(f"✅ Created employee id={emp_id}")
            return _format_employee(dict(row))
        finally:
            await conn.close()
    except Exception as e:
        logger.error(f"❌ Error creating employee: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/employees/{employee_id}")
async def get_employee(
    employee_id: int,
    x_tenant_id: str = Header(..., alias="X-Tenant-ID")
):
    """Get a specific employee by ID"""
    try:
        conn = await get_db_connection()
        try:
            row = await conn.fetchrow(_EMP_SELECT + " WHERE e.id = $1", employee_id)
            if not row:
                raise HTTPException(status_code=404, detail="Employee not found")
            return _format_employee(dict(row))
        finally:
            await conn.close()
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error fetching employee: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/employees/{employee_id}")
async def update_employee(
    employee_id: int,
    employee_data: dict,
    x_tenant_id: str = Header(..., alias="X-Tenant-ID")
):
    """Update an employee in hr_core.employees"""
    try:
        conn = await get_db_connection()
        try:
            hire_date = None
            if employee_data.get("hire_date"):
                try:
                    hire_date = date.fromisoformat(employee_data["hire_date"][:10])
                except Exception:
                    pass

            first_name = employee_data.get("first_name") or ""
            last_name  = employee_data.get("last_name") or ""
            if not first_name and not last_name:
                parts = (employee_data.get("name") or "").split(" ", 1)
                first_name = parts[0]
                last_name  = parts[1] if len(parts) > 1 else ""

            query = """
                UPDATE hr_core.employees SET
                    first_name       = $1,
                    last_name        = $2,
                    first_name_ar    = $3,
                    last_name_ar     = $4,
                    email            = $5,
                    phone            = $6,
                    national_id      = $7,
                    gender           = $8,
                    position_id      = $9,
                    grade_id         = $10,
                    hire_date        = $11,
                    employment_status= $12,
                    project_id       = $13,
                    site_id          = $14,
                    updated_at       = NOW()
                WHERE id = $15
                RETURNING id
            """
            res = await conn.fetchrow(
                query,
                first_name, last_name,
                employee_data.get("first_name_ar") or "",
                employee_data.get("last_name_ar") or "",
                employee_data.get("email"),
                employee_data.get("phone"),
                employee_data.get("national_id"),
                employee_data.get("gender"),
                employee_data.get("position_id") or None,
                employee_data.get("grade_id") or None,
                hire_date,
                employee_data.get("employment_status", "active"),
                employee_data.get("project_id") or None,
                employee_data.get("site_id") or None,
                employee_id,
            )
            if not res:
                raise HTTPException(status_code=404, detail="Employee not found")
            row = await conn.fetchrow(_EMP_SELECT + " WHERE e.id = $1", employee_id)
            logger.info(f"✅ Updated employee id={employee_id}")
            return _format_employee(dict(row))
        finally:
            await conn.close()
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error updating employee: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/employees/{employee_id}")
async def delete_employee(
    employee_id: int,
    x_tenant_id: str = Header(..., alias="X-Tenant-ID")
):
    """Soft-delete: mark is_active=false"""
    try:
        conn = await get_db_connection()
        try:
            res = await conn.fetchrow(
                "UPDATE hr_core.employees SET is_active=false, updated_at=NOW() WHERE id=$1 RETURNING id, first_name, last_name",
                employee_id
            )
            if not res:
                raise HTTPException(status_code=404, detail="Employee not found")
            name = f"{res['first_name']} {res['last_name']}".strip()
            logger.info(f"✅ Deactivated employee id={employee_id}")
            return {"message": f"Employee {name} deactivated"}
        finally:
            await conn.close()
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error deleting employee: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/hr/grades")
async def get_grades(x_tenant_id: str = Header(..., alias="X-Tenant-ID")):
    """Get all grades from hr_core.grades"""
    conn = await get_db_connection()
    try:
        rows = await conn.fetch(
            "SELECT id, grade_code, grade_name, grade_name_ar, grade_level, base_salary_min, base_salary_max, is_active FROM hr_core.grades WHERE is_active=true ORDER BY grade_level"
        )
        return [dict(r) for r in rows]
    finally:
        await conn.close()


@router.get("/hr/job-titles")
async def get_job_titles(x_tenant_id: str = Header(..., alias="X-Tenant-ID")):
    """Get all job titles from hr_core.job_titles"""
    conn = await get_db_connection()
    try:
        rows = await conn.fetch(
            "SELECT id, title_code, title_name, category, status FROM hr_core.job_titles WHERE status='active' ORDER BY title_name"
        )
        return [dict(r) for r in rows]
    finally:
        await conn.close()


@router.get("/hr/positions")
async def get_positions(x_tenant_id: str = Header(..., alias="X-Tenant-ID")):
    """Get all positions from hr_core.positions"""
    conn = await get_db_connection()
    try:
        rows = await conn.fetch(
            """SELECT p.id, p.position_code, p.position_name, p.position_name_ar,
                      p.department, p.grade_id, p.authorized_headcount, p.occupied_headcount,
                      p.is_active, g.grade_name, g.grade_name_ar
               FROM hr_core.positions p
               LEFT JOIN hr_core.grades g ON p.grade_id = g.id
               WHERE p.is_active=true ORDER BY p.department, p.position_name"""
        )
        return [dict(r) for r in rows]
    finally:
        await conn.close()

