"""
HR Attendance & Leave Requests Router
API prefix: /api/v1/hr
Tables: hr_core.attendance, hr_core.leave_requests
"""
from __future__ import annotations
from typing import Optional, List
import asyncpg
from fastapi import APIRouter, Header, HTTPException, Query
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/hr", tags=["HR Attendance & Leave"])

DB_DSN = "postgresql://digital:DigitalPass2026!@localhost:5433/digital_employees"
TENANT  = "aaaaaaaa-0000-4000-a000-000000000001"


async def _conn():
    return await asyncpg.connect(DB_DSN)


def _row(r):
    return dict(r) if r else None


def _rows(rs):
    return [dict(r) for r in rs]


# ─── Attendance ────────────────────────────────────────────────────────────────

@router.get("/attendance")
async def list_attendance(
    date: Optional[str] = Query(None),
    employee_id: Optional[int] = Query(None),
    limit: int = Query(100, le=500),
):
    """List attendance records, optionally filtered by date."""
    conn = await _conn()
    try:
        conditions = ["a.employee_id = e.id"]
        params: list = []

        if date:
            params.append(date)
            conditions.append(f"a.attendance_date = ${len(params)}")
        if employee_id:
            params.append(employee_id)
            conditions.append(f"a.employee_id = ${len(params)}")

        where = " AND ".join(conditions) if conditions else "TRUE"

        rows = await conn.fetch(f"""
            SELECT
                a.id,
                a.employee_id,
                e.first_name || ' ' || e.last_name          AS full_name,
                e.first_name_ar || ' ' || e.last_name_ar    AS full_name_ar,
                a.attendance_date::text                      AS date,
                a.check_in_time::text                        AS check_in,
                a.check_out_time::text                       AS check_out,
                a.status,
                a.hours_worked                               AS work_hours,
                a.overtime_hours,
                a.location,
                a.notes
            FROM hr_core.attendance a
            JOIN hr_core.employees e ON {where}
            ORDER BY a.attendance_date DESC, a.id DESC
            LIMIT {limit}
        """, *params)

        result = []
        for r in rows:
            rec = dict(r)
            result.append({
                "id":          rec["id"],
                "employee_id": rec["employee_id"],
                "employee": {
                    "full_name":    rec["full_name"],
                    "full_name_ar": rec["full_name_ar"],
                },
                "date":           rec["date"],
                "check_in":       rec["check_in"],
                "check_out":      rec["check_out"],
                "status":         rec["status"],
                "work_hours":     float(rec["work_hours"]) if rec["work_hours"] else None,
                "overtime_hours": float(rec["overtime_hours"]) if rec["overtime_hours"] else None,
                "location":       rec["location"],
                "notes":          rec["notes"],
            })

        return {"attendance": result, "count": len(result), "date": date}
    finally:
        await conn.close()


class AttendanceIn(BaseModel):
    employee_id: int
    date: str
    check_in: Optional[str] = None
    check_out: Optional[str] = None
    status: str = "present"
    work_hours: Optional[float] = None
    overtime_hours: Optional[float] = None
    location: Optional[str] = None
    notes: Optional[str] = None


@router.post("/attendance", status_code=201)
async def create_attendance(body: AttendanceIn):
    conn = await _conn()
    try:
        row = await conn.fetchrow("""
            INSERT INTO hr_core.attendance
              (employee_id, attendance_date, check_in_time, check_out_time,
               status, hours_worked, overtime_hours, location, notes)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            RETURNING id
        """, body.employee_id, body.date, body.check_in, body.check_out,
             body.status, body.work_hours, body.overtime_hours,
             body.location, body.notes)
        return {"id": row["id"], "status": "created"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        await conn.close()


# ─── Leave Requests ────────────────────────────────────────────────────────────

@router.get("/leave-requests")
async def list_leave_requests(
    status: Optional[str] = Query(None),
    employee_id: Optional[int] = Query(None),
    limit: int = Query(200, le=500),
):
    """List leave requests with employee names."""
    conn = await _conn()
    try:
        conditions = ["lr.employee_id = e.id"]
        params: list = []

        if status and status != "all":
            params.append(status)
            conditions.append(f"lr.status = ${len(params)}")
        if employee_id:
            params.append(employee_id)
            conditions.append(f"lr.employee_id = ${len(params)}")

        where = " AND ".join(conditions)

        rows = await conn.fetch(f"""
            SELECT
                lr.id,
                lr.employee_id,
                e.first_name || ' ' || e.last_name          AS full_name,
                e.first_name_ar || ' ' || e.last_name_ar    AS full_name_ar,
                lr.leave_type,
                lr.start_date::text,
                lr.end_date::text,
                lr.days_requested                            AS days_count,
                lr.reason,
                lr.status,
                lr.reviewed_by,
                lr.rejection_reason,
                lr.created_at
            FROM hr_core.leave_requests lr
            JOIN hr_core.employees e ON {where}
            ORDER BY lr.created_at DESC
            LIMIT {limit}
        """, *params)

        result = []
        for r in rows:
            rec = dict(r)
            result.append({
                "id":               rec["id"],
                "employee_id":      rec["employee_id"],
                "employee": {
                    "full_name":    rec["full_name"],
                    "full_name_ar": rec["full_name_ar"],
                },
                "leave_type":       rec["leave_type"],
                "start_date":       rec["start_date"],
                "end_date":         rec["end_date"],
                "days_count":       float(rec["days_count"]) if rec["days_count"] else None,
                "reason":           rec["reason"],
                "status":           rec["status"],
                "reviewed_by":      rec["reviewed_by"],
                "rejection_reason": rec["rejection_reason"],
                "created_at":       rec["created_at"].isoformat() if rec["created_at"] else None,
            })

        return {"leave_requests": result, "count": len(result)}
    finally:
        await conn.close()


class LeaveRequestIn(BaseModel):
    employee_id: int
    leave_type: str = "annual"
    start_date: str
    end_date: str
    reason: Optional[str] = None


@router.post("/leave-requests", status_code=201)
async def create_leave_request(body: LeaveRequestIn):
    conn = await _conn()
    try:
        # Calculate days automatically
        row = await conn.fetchrow("""
            INSERT INTO hr_core.leave_requests
              (employee_id, leave_type, start_date, end_date,
               days_requested, reason, status)
            VALUES ($1, $2, $3, $4,
                    ($3::date - $4::date)::numeric * -1 + 1,
                    $5, 'pending')
            RETURNING id, days_requested
        """, body.employee_id, body.leave_type,
             body.start_date, body.end_date, body.reason)
        return {"id": row["id"], "days_requested": float(row["days_requested"]), "status": "pending"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        await conn.close()


@router.post("/leave-requests/{leave_id}/approve")
async def approve_leave_request(leave_id: int):
    conn = await _conn()
    try:
        result = await conn.execute("""
            UPDATE hr_core.leave_requests
            SET status = 'approved', reviewed_at = NOW()
            WHERE id = $1
        """, leave_id)
        if result == "UPDATE 0":
            raise HTTPException(status_code=404, detail="طلب الإجازة غير موجود")
        return {"id": leave_id, "status": "approved"}
    finally:
        await conn.close()


@router.post("/leave-requests/{leave_id}/reject")
async def reject_leave_request(
    leave_id: int,
    reason: Optional[str] = Query(None),
):
    conn = await _conn()
    try:
        result = await conn.execute("""
            UPDATE hr_core.leave_requests
            SET status = 'rejected', reviewed_at = NOW(), rejection_reason = $2
            WHERE id = $1
        """, leave_id, reason)
        if result == "UPDATE 0":
            raise HTTPException(status_code=404, detail="طلب الإجازة غير موجود")
        return {"id": leave_id, "status": "rejected"}
    finally:
        await conn.close()
