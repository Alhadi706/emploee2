"""
HR Router - API endpoints with strict access control
=====================================================

Access Control:
- EMPLOYEE: Can read ONLY their own data (self-service)
- HR: Can manage all employee data
- ADMIN: Full access to all HR functions
- Assistant: Read-only + proposal mode (through assistant system)
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import date, datetime
import asyncpg
from decimal import Decimal

from db import get_pool
from governance import get_current_user, require_role, log_action

# Import HR core functions
import hr_core
from hr_core import (
    EmploymentStatus, ContractType, LeaveType, LeaveStatus,
    AttendanceStatus, CalculationType
)


router = APIRouter(prefix="/hr", tags=["HR Core"])


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ACCESS CONTROL
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def require_hr_access(user: dict = Depends(get_current_user)) -> dict:
    """Require HR or ADMIN role"""
    if user['role'] not in ['HR', 'ADMIN']:
        raise HTTPException(status_code=403, detail="HR or ADMIN access required")
    return user


async def require_admin_access(user: dict = Depends(get_current_user)) -> dict:
    """Require ADMIN role"""
    if user['role'] != 'ADMIN':
        raise HTTPException(status_code=403, detail="ADMIN access required")
    return user


async def get_employee_access(
    pool: asyncpg.Pool,
    employee_id: int,
    user: dict
) -> bool:
    """
    Check if user can access employee data
    - ADMIN/HR: can access all
    - EMPLOYEE: can access only their own data
    """
    if user['role'] in ['ADMIN', 'HR']:
        return True
    
    # Check if it's the employee's own record
    employee = await hr_core.get_employee_by_user_id(pool, user['user_id'])
    if employee and employee['id'] == employee_id:
        return True
    
    return False


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# REQUEST/RESPONSE MODELS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class EmployeeCreate(BaseModel):
    employee_number: str
    user_id: str
    first_name: str
    last_name: str
    email: str
    hire_date: date
    position_id: Optional[int] = None
    grade_id: Optional[int] = None
    manager_id: Optional[int] = None
    first_name_ar: Optional[str] = None
    last_name_ar: Optional[str] = None
    national_id: Optional[str] = None
    date_of_birth: Optional[date] = None
    gender: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None


class ContractCreate(BaseModel):
    employee_id: int
    contract_number: str
    contract_type: str
    start_date: date
    end_date: Optional[date] = None
    base_salary: float


class LeaveRequestCreate(BaseModel):
    leave_type: str
    start_date: date
    end_date: date
    reason: Optional[str] = None
    covering_employee_id: Optional[int] = None


class LeaveRequestReview(BaseModel):
    action: str  # 'approve' or 'reject'
    rejection_reason: Optional[str] = None


class AllowanceRuleCreate(BaseModel):
    rule_code: str
    rule_name: str
    rule_name_ar: Optional[str] = None
    calculation_type: str
    effective_from: date
    fixed_amount: Optional[float] = None
    percentage_value: Optional[float] = None
    applies_to: Optional[str] = None
    tiered_config: Optional[Dict] = None
    eligible_positions: Optional[List[int]] = None
    eligible_grades: Optional[List[int]] = None
    min_service_months: int = 0
    description: Optional[str] = None


class DeductionRuleCreate(BaseModel):
    rule_code: str
    rule_name: str
    rule_name_ar: Optional[str] = None
    calculation_type: str
    effective_from: date
    fixed_amount: Optional[float] = None
    percentage_value: Optional[float] = None
    applies_to: Optional[str] = None
    tiered_config: Optional[Dict] = None
    applies_to_all: bool = True
    is_mandatory: bool = False
    description: Optional[str] = None


class PositionCreate(BaseModel):
    position_code: str
    position_name: str
    position_name_ar: Optional[str] = None
    department: str
    description: Optional[str] = None
    reports_to: Optional[int] = None


class GradeCreate(BaseModel):
    grade_code: str
    grade_name: str
    grade_name_ar: Optional[str] = None
    grade_level: int
    base_salary_min: float
    base_salary_max: float
    description: Optional[str] = None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# EMPLOYEE ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get("/employees/me")
async def get_my_profile(
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(get_current_user)
):
    """Get current user's employee profile (self-service)"""
    employee = await hr_core.get_employee_by_user_id(pool, user['user_id'])
    
    if not employee:
        raise HTTPException(status_code=404, detail="Employee profile not found")
    
    # Sanitize sensitive fields for employee view
    employee.pop('national_id', None)  # Keep national ID private from API response
    
    return {
        "success": True,
        "employee": employee
    }


@router.get("/employees/{employee_id}")
async def get_employee(
    employee_id: int,
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(get_current_user)
):
    """Get employee by ID (with access control)"""
    # Check access
    has_access = await get_employee_access(pool, employee_id, user)
    if not has_access:
        raise HTTPException(status_code=403, detail="Access denied")
    
    employee = await hr_core.get_employee(pool, employee_id)
    
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    return {
        "success": True,
        "employee": employee
    }


@router.get("/employees")
async def list_employees(
    department: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = Query(100, le=500),
    offset: int = 0,
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(require_hr_access)
):
    """List employees (HR/ADMIN only) with tenant isolation"""
    employees = await hr_core.list_employees(
        pool,
        tenant_id=user.get('tenant_id'),
        department=department,
        status=status,
        limit=limit,
        offset=offset
    )
    
    return {
        "success": True,
        "employees": employees,
        "count": len(employees)
    }


@router.post("/employees")
async def create_employee(
    request: EmployeeCreate,
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(require_hr_access)
):
    """Create new employee (HR/ADMIN only)"""
    try:
        employee_id = await hr_core.create_employee(
            pool=pool,
            employee_number=request.employee_number,
            user_id=request.user_id,
            first_name=request.first_name,
            last_name=request.last_name,
            email=request.email,
            hire_date=request.hire_date,
            position_id=request.position_id,
            grade_id=request.grade_id,
            manager_id=request.manager_id,
            first_name_ar=request.first_name_ar,
            last_name_ar=request.last_name_ar,
            national_id=request.national_id,
            date_of_birth=request.date_of_birth,
            gender=request.gender,
            phone=request.phone,
            address=request.address,
            created_by=user['user_id']
        )
        
        return {
            "success": True,
            "employee_id": employee_id,
            "message": "Employee created successfully"
        }
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CONTRACT ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/contracts")
async def create_contract(
    request: ContractCreate,
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(require_hr_access)
):
    """Create employment contract (HR/ADMIN only)"""
    try:
        contract_id = await hr_core.create_contract(
            pool=pool,
            employee_id=request.employee_id,
            contract_number=request.contract_number,
            contract_type=request.contract_type,
            start_date=request.start_date,
            end_date=request.end_date,
            base_salary=request.base_salary,
            created_by=user['user_id']
        )
        
        return {
            "success": True,
            "contract_id": contract_id,
            "message": "Contract created successfully"
        }
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/employees/{employee_id}/contract")
async def get_employee_contract(
    employee_id: int,
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(get_current_user)
):
    """Get active contract for employee"""
    # Check access
    has_access = await get_employee_access(pool, employee_id, user)
    if not has_access:
        raise HTTPException(status_code=403, detail="Access denied")
    
    contract = await hr_core.get_active_contract(pool, employee_id)
    
    if not contract:
        raise HTTPException(status_code=404, detail="No active contract found")
    
    # Sanitize salary info for non-HR users
    if user['role'] not in ['HR', 'ADMIN']:
        # Employees can see their contract but not all details
        contract = {k: v for k, v in contract.items() if k != 'base_salary'}
    
    return {
        "success": True,
        "contract": contract
    }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# LEAVE REQUEST ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/leave-requests")
async def create_leave_request(
    request: LeaveRequestCreate,
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(get_current_user)
):
    """Create leave request (employee self-service)"""
    # Get employee ID from user
    employee = await hr_core.get_employee_by_user_id(pool, user['user_id'])
    
    if not employee:
        raise HTTPException(status_code=404, detail="Employee profile not found")
    
    try:
        leave_request_id = await hr_core.create_leave_request(
            pool=pool,
            employee_id=employee['id'],
            leave_type=request.leave_type,
            start_date=request.start_date,
            end_date=request.end_date,
            reason=request.reason,
            covering_employee_id=request.covering_employee_id
        )
        
        # Log action
        await log_action(
            pool=pool,
            user_id=user['user_id'],
            action="hr.leave.request",
            target_type="leave_request",
            target_id=leave_request_id,
            details={
                "leave_type": request.leave_type,
                "start_date": request.start_date.isoformat(),
                "end_date": request.end_date.isoformat()
            }
        )
        
        return {
            "success": True,
            "leave_request_id": leave_request_id,
            "message": "Leave request submitted successfully"
        }
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/leave-requests/me")
async def get_my_leave_requests(
    status: Optional[str] = None,
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(get_current_user)
):
    """Get current user's leave requests (self-service)"""
    employee = await hr_core.get_employee_by_user_id(pool, user['user_id'])
    
    if not employee:
        raise HTTPException(status_code=404, detail="Employee profile not found")
    
    leave_requests = await hr_core.list_leave_requests(
        pool,
        employee_id=employee['id'],
        status=status
    )
    
    return {
        "success": True,
        "leave_requests": leave_requests,
        "count": len(leave_requests)
    }


@router.get("/leave-requests")
async def list_leave_requests(
    employee_id: Optional[int] = None,
    status: Optional[str] = None,
    limit: int = Query(50, le=200),
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(require_hr_access)
):
    """List leave requests (HR/ADMIN only)"""
    leave_requests = await hr_core.list_leave_requests(
        pool,
        employee_id=employee_id,
        status=status,
        limit=limit
    )
    
    return {
        "success": True,
        "leave_requests": leave_requests,
        "count": len(leave_requests)
    }


@router.post("/leave-requests/{leave_request_id}/review")
async def review_leave_request(
    leave_request_id: int,
    request: LeaveRequestReview,
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(require_hr_access)
):
    """Approve or reject leave request (HR/ADMIN only)"""
    try:
        if request.action == 'approve':
            await hr_core.approve_leave_request(
                pool,
                leave_request_id,
                reviewed_by=user['user_id']
            )
            message = "Leave request approved"
        
        elif request.action == 'reject':
            if not request.rejection_reason:
                raise HTTPException(status_code=400, detail="Rejection reason required")
            
            await hr_core.reject_leave_request(
                pool,
                leave_request_id,
                reviewed_by=user['user_id'],
                rejection_reason=request.rejection_reason
            )
            message = "Leave request rejected"
        
        else:
            raise HTTPException(status_code=400, detail="Invalid action. Use 'approve' or 'reject'")
        
        return {
            "success": True,
            "message": message
        }
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SALARY CALCULATION ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get("/employees/me/salary-breakdown")
async def get_my_salary_breakdown(
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(get_current_user)
):
    """Get current user's salary breakdown (self-service)"""
    employee = await hr_core.get_employee_by_user_id(pool, user['user_id'])
    
    if not employee:
        raise HTTPException(status_code=404, detail="Employee profile not found")
    
    breakdown = await hr_core.calculate_employee_salary_breakdown(
        pool,
        employee['id']
    )
    
    return {
        "success": True,
        "salary_breakdown": breakdown
    }


@router.get("/employees/{employee_id}/salary-breakdown")
async def get_employee_salary_breakdown(
    employee_id: int,
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(require_hr_access)
):
    """Get employee salary breakdown (HR/ADMIN only)"""
    breakdown = await hr_core.calculate_employee_salary_breakdown(
        pool,
        employee_id
    )
    
    if "error" in breakdown:
        raise HTTPException(status_code=404, detail=breakdown["error"])
    
    return {
        "success": True,
        "salary_breakdown": breakdown
    }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# FINANCIAL RULES ENDPOINTS (ADMIN ONLY)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/allowance-rules")
async def create_allowance_rule(
    request: AllowanceRuleCreate,
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(require_admin_access)
):
    """Create allowance rule (ADMIN only)"""
    try:
        rule_id = await hr_core.create_allowance_rule(
            pool=pool,
            rule_code=request.rule_code,
            rule_name=request.rule_name,
            rule_name_ar=request.rule_name_ar,
            calculation_type=request.calculation_type,
            effective_from=request.effective_from,
            created_by=user['user_id'],
            fixed_amount=request.fixed_amount,
            percentage_value=request.percentage_value,
            applies_to=request.applies_to,
            tiered_config=request.tiered_config,
            eligible_positions=request.eligible_positions,
            eligible_grades=request.eligible_grades,
            min_service_months=request.min_service_months,
            description=request.description
        )
        
        # Log action
        await log_action(
            pool=pool,
            user_id=user['user_id'],
            action="hr.allowance_rule.create",
            target_type="allowance_rule",
            target_id=rule_id,
            details={"rule_code": request.rule_code, "rule_name": request.rule_name}
        )
        
        return {
            "success": True,
            "rule_id": rule_id,
            "message": "Allowance rule created successfully"
        }
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/deduction-rules")
async def create_deduction_rule(
    request: DeductionRuleCreate,
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(require_admin_access)
):
    """Create deduction rule (ADMIN only)"""
    try:
        rule_id = await hr_core.create_deduction_rule(
            pool=pool,
            rule_code=request.rule_code,
            rule_name=request.rule_name,
            rule_name_ar=request.rule_name_ar,
            calculation_type=request.calculation_type,
            effective_from=request.effective_from,
            created_by=user['user_id'],
            fixed_amount=request.fixed_amount,
            percentage_value=request.percentage_value,
            applies_to=request.applies_to,
            tiered_config=request.tiered_config,
            applies_to_all=request.applies_to_all,
            is_mandatory=request.is_mandatory,
            description=request.description
        )
        
        # Log action
        await log_action(
            pool=pool,
            user_id=user['user_id'],
            action="hr.deduction_rule.create",
            target_type="deduction_rule",
            target_id=rule_id,
            details={"rule_code": request.rule_code, "rule_name": request.rule_name}
        )
        
        return {
            "success": True,
            "rule_id": rule_id,
            "message": "Deduction rule created successfully"
        }
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# POSITION & GRADE ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get("/positions")
async def list_positions(
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(get_current_user)
):
    """List all positions (all authenticated users)"""
    positions = await hr_core.list_positions(pool)
    
    return {
        "success": True,
        "positions": positions,
        "count": len(positions)
    }


@router.post("/positions")
async def create_position(
    request: PositionCreate,
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(require_admin_access)
):
    """Create position (ADMIN only)"""
    try:
        position_id = await hr_core.create_position(
            pool=pool,
            position_code=request.position_code,
            position_name=request.position_name,
            position_name_ar=request.position_name_ar,
            department=request.department,
            description=request.description,
            reports_to=request.reports_to
        )
        
        return {
            "success": True,
            "position_id": position_id,
            "message": "Position created successfully"
        }
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/grades")
async def list_grades(
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(get_current_user)
):
    """List all grades (all authenticated users)"""
    grades = await hr_core.list_grades(pool)
    
    return {
        "success": True,
        "grades": grades,
        "count": len(grades)
    }


@router.post("/grades")
async def create_grade(
    request: GradeCreate,
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(require_admin_access)
):
    """Create grade (ADMIN only)"""
    try:
        grade_id = await hr_core.create_grade(
            pool=pool,
            grade_code=request.grade_code,
            grade_name=request.grade_name,
            grade_name_ar=request.grade_name_ar,
            grade_level=request.grade_level,
            base_salary_min=request.base_salary_min,
            base_salary_max=request.base_salary_max,
            description=request.description
        )
        
        return {
            "success": True,
            "grade_id": grade_id,
            "message": "Grade created successfully"
        }
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SYSTEM INFO
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get("/info")
async def get_hr_info():
    """Get HR system information (public)"""
    return {
        "service": "HR Core & Financial Rules Engine",
        "version": "1.0",
        "phase": "7.1",
        "status": "operational",
        "features": [
            "Employee management with self-service",
            "Contract lifecycle management",
            "Leave request workflow",
            "Configurable financial rules (allowances & deductions)",
            "Dynamic salary calculation engine",
            "Strict role-based access control",
            "Position and grade hierarchy",
            "Complete audit trail integration"
        ],
        "access_levels": {
            "EMPLOYEE": "Self-service: view own data, request leave, view salary breakdown",
            "HR": "Manage employees, contracts, review leave requests, view all data",
            "ADMIN": "Full access + configure financial rules + manage positions/grades"
        },
        "safety_features": [
            "Employees see ONLY their own data",
            "Salary rules configurable without code changes",
            "All HR actions logged to governance",
            "Leave balance validation",
            "Contract date validation"
        ]
    }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# UPDATE & DELETE ENDPOINTS (NEW)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.put("/employees/{employee_id}")
async def update_employee(
    employee_id: int,
    request: EmployeeCreate,
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(require_hr_access)
):
    """Update employee information (HR/ADMIN only)"""
    try:
        async with pool.acquire() as conn:
            # Check if employee exists
            existing = await conn.fetchrow(
                "SELECT id FROM hr_core.employees WHERE id = $1", employee_id
            )
            if not existing:
                raise HTTPException(status_code=404, detail="Employee not found")
            
            # Update employee
            await conn.execute("""
                UPDATE hr_core.employees
                SET employee_number = $1, user_id = $2, first_name = $3, last_name = $4,
                    email = $5, hire_date = $6, position_id = $7, grade_id = $8,
                    manager_id = $9, first_name_ar = $10, last_name_ar = $11,
                    national_id = $12, date_of_birth = $13, gender = $14,
                    phone = $15, address = $16, updated_at = NOW()
                WHERE id = $17
            """, request.employee_number, request.user_id, request.first_name, request.last_name,
                request.email, request.hire_date, request.position_id, request.grade_id,
                request.manager_id, request.first_name_ar, request.last_name_ar,
                request.national_id, request.date_of_birth, request.gender,
                request.phone, request.address, employee_id)
            
            return {
                "success": True,
                "message": "Employee updated successfully"
            }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/employees/{employee_id}")
async def delete_employee(
    employee_id: int,
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(require_admin_access)
):
    """Delete employee (ADMIN only)"""
    try:
        async with pool.acquire() as conn:
            # Check if employee exists
            existing = await conn.fetchrow(
                "SELECT id, status FROM hr_core.employees WHERE id = $1", employee_id
            )
            if not existing:
                raise HTTPException(status_code=404, detail="Employee not found")
            
            # Soft delete - mark as terminated instead of hard delete
            await conn.execute("""
                UPDATE hr_core.employees
                SET status = 'terminated', updated_at = NOW()
                WHERE id = $1
            """, employee_id)
            
            return {
                "success": True,
                "message": "Employee terminated successfully"
            }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/leave-requests/{leave_request_id}/approve")
async def approve_leave_request_endpoint(
    leave_request_id: int,
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(require_hr_access)
):
    """Approve leave request (HR/ADMIN only)"""
    try:
        await hr_core.approve_leave_request(
            pool,
            leave_request_id,
            reviewed_by=user['user_id']
        )
        
        return {
            "success": True,
            "message": "Leave request approved"
        }
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/leave-requests/{leave_request_id}/reject")
async def reject_leave_request_endpoint(
    leave_request_id: int,
    rejection_reason: str,
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(require_hr_access)
):
    """Reject leave request (HR/ADMIN only)"""
    try:
        if not rejection_reason:
            raise HTTPException(status_code=400, detail="Rejection reason required")
        
        await hr_core.reject_leave_request(
            pool,
            leave_request_id,
            reviewed_by=user['user_id'],
            rejection_reason=rejection_reason
        )
        
        return {
            "success": True,
            "message": "Leave request rejected"
        }
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
