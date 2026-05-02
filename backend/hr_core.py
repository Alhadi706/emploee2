"""
HR Core & Financial Rules Engine (Phase 7.1)
============================================

Government-grade HR system with:
- Employee management with strict access control
- Position and grade hierarchy
- Contract lifecycle management
- Attendance tracking
- Leave request workflow
- Configurable financial rules (allowances & deductions)

Core Principles:
- HR data is sensitive → strict access control
- All calculations rule-based, not hardcoded
- Employees see ONLY their own data
- Rules configurable by ADMIN without code changes
"""

import asyncpg
import json
import logging
from datetime import datetime, date, timedelta
from typing import Dict, List, Optional, Any
from enum import Enum
from decimal import Decimal

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENUMS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class EmploymentStatus(Enum):
    ACTIVE = "active"
    ON_LEAVE = "on_leave"
    SUSPENDED = "suspended"
    TERMINATED = "terminated"


class ContractType(Enum):
    PERMANENT = "permanent"
    FIXED_TERM = "fixed_term"
    TEMPORARY = "temporary"
    PROBATION = "probation"


class LeaveType(Enum):
    ANNUAL = "annual"
    SICK = "sick"
    EMERGENCY = "emergency"
    MATERNITY = "maternity"
    PATERNITY = "paternity"
    UNPAID = "unpaid"
    ADMINISTRATIVE = "administrative"


class LeaveStatus(Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


class AttendanceStatus(Enum):
    PRESENT = "present"
    ABSENT = "absent"
    LATE = "late"
    HALF_DAY = "half_day"
    REMOTE = "remote"


class RuleType(Enum):
    ALLOWANCE = "allowance"
    DEDUCTION = "deduction"


class CalculationType(Enum):
    FIXED = "fixed"              # Fixed amount
    PERCENTAGE = "percentage"    # Percentage of base salary
    TIERED = "tiered"           # Based on grade/position


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SCHEMA INITIALIZATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def init_hr_schema(pool: asyncpg.Pool):
    """
    Initialize HR Core schema and tables
    
    Schema: hr_core (separate from erp_core, gis_core, analytics, governance, assistant)
    Tables: 9 tables for comprehensive HR management
    """
    async with pool.acquire() as conn:
        # ========================================
        # SCHEMA
        # ========================================
        await conn.execute("""
            CREATE SCHEMA IF NOT EXISTS hr_core;
        """)
        
        # ========================================
        # TABLE 1: positions
        # Job positions in the organization
        # ========================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS hr_core.positions (
                id SERIAL PRIMARY KEY,
                position_code VARCHAR(50) UNIQUE NOT NULL,
                position_name VARCHAR(255) NOT NULL,
                position_name_ar VARCHAR(255),
                department VARCHAR(100),
                description TEXT,
                reports_to INTEGER REFERENCES hr_core.positions(id),
                is_active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT NOW(),
                updated_at TIMESTAMP DEFAULT NOW()
            );
            
            CREATE INDEX IF NOT EXISTS idx_positions_code ON hr_core.positions(position_code);
            CREATE INDEX IF NOT EXISTS idx_positions_department ON hr_core.positions(department);
        """)
        
        # ========================================
        # TABLE 2: grades
        # Salary grades with base compensation
        # ========================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS hr_core.grades (
                id SERIAL PRIMARY KEY,
                grade_code VARCHAR(50) UNIQUE NOT NULL,
                grade_name VARCHAR(255) NOT NULL,
                grade_name_ar VARCHAR(255),
                grade_level INTEGER NOT NULL,
                base_salary_min NUMERIC(12, 2) NOT NULL,
                base_salary_max NUMERIC(12, 2) NOT NULL,
                description TEXT,
                is_active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT NOW(),
                updated_at TIMESTAMP DEFAULT NOW(),
                CONSTRAINT check_salary_range CHECK (base_salary_max >= base_salary_min)
            );
            
            CREATE INDEX IF NOT EXISTS idx_grades_code ON hr_core.grades(grade_code);
            CREATE INDEX IF NOT EXISTS idx_grades_level ON hr_core.grades(grade_level);
        """)
        
        # ========================================
        # TABLE 3: employees
        # Core employee records
        # ========================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS hr_core.employees (
                id SERIAL PRIMARY KEY,
                employee_number VARCHAR(50) UNIQUE NOT NULL,
                user_id VARCHAR(255) UNIQUE NOT NULL,  -- Links to auth system
                
                -- Personal Info
                first_name VARCHAR(100) NOT NULL,
                last_name VARCHAR(100) NOT NULL,
                first_name_ar VARCHAR(100),
                last_name_ar VARCHAR(100),
                national_id VARCHAR(50) UNIQUE,
                date_of_birth DATE,
                gender VARCHAR(20),
                
                -- Contact
                email VARCHAR(255) UNIQUE NOT NULL,
                phone VARCHAR(50),
                address TEXT,
                
                -- Employment
                position_id INTEGER REFERENCES hr_core.positions(id),
                grade_id INTEGER REFERENCES hr_core.grades(id),
                hire_date DATE NOT NULL,
                employment_status VARCHAR(50) DEFAULT 'active',
                
                -- Reporting
                manager_id INTEGER REFERENCES hr_core.employees(id),
                
                -- Leave Balances (days)
                annual_leave_balance NUMERIC(5, 2) DEFAULT 0,
                sick_leave_balance NUMERIC(5, 2) DEFAULT 0,
                
                -- Metadata
                notes TEXT,
                is_active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT NOW(),
                updated_at TIMESTAMP DEFAULT NOW()
            );
            
            CREATE INDEX IF NOT EXISTS idx_employees_number ON hr_core.employees(employee_number);
            CREATE INDEX IF NOT EXISTS idx_employees_user_id ON hr_core.employees(user_id);
            CREATE INDEX IF NOT EXISTS idx_employees_email ON hr_core.employees(email);
            CREATE INDEX IF NOT EXISTS idx_employees_status ON hr_core.employees(employment_status);
            CREATE INDEX IF NOT EXISTS idx_employees_position ON hr_core.employees(position_id);
            CREATE INDEX IF NOT EXISTS idx_employees_grade ON hr_core.employees(grade_id);
            CREATE INDEX IF NOT EXISTS idx_employees_manager ON hr_core.employees(manager_id);
        """)
        
        # ========================================
        # TABLE 4: contracts
        # Employment contracts with salary details
        # ========================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS hr_core.contracts (
                id SERIAL PRIMARY KEY,
                employee_id INTEGER NOT NULL REFERENCES hr_core.employees(id) ON DELETE CASCADE,
                contract_number VARCHAR(50) UNIQUE NOT NULL,
                contract_type VARCHAR(50) NOT NULL,
                
                -- Contract Period
                start_date DATE NOT NULL,
                end_date DATE,
                
                -- Compensation
                base_salary NUMERIC(12, 2) NOT NULL,
                currency VARCHAR(10) DEFAULT 'SAR',
                
                -- Status
                is_active BOOLEAN DEFAULT TRUE,
                signed_date DATE,
                
                -- Document
                contract_document_url TEXT,
                
                -- Metadata
                notes TEXT,
                created_by VARCHAR(255),
                created_at TIMESTAMP DEFAULT NOW(),
                updated_at TIMESTAMP DEFAULT NOW(),
                
                CONSTRAINT check_contract_dates CHECK (end_date IS NULL OR end_date >= start_date)
            );
            
            CREATE INDEX IF NOT EXISTS idx_contracts_employee ON hr_core.contracts(employee_id);
            CREATE INDEX IF NOT EXISTS idx_contracts_number ON hr_core.contracts(contract_number);
            CREATE INDEX IF NOT EXISTS idx_contracts_active ON hr_core.contracts(is_active);
            CREATE INDEX IF NOT EXISTS idx_contracts_dates ON hr_core.contracts(start_date, end_date);
        """)
        
        # ========================================
        # TABLE 5: attendance
        # Daily attendance tracking
        # ========================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS hr_core.attendance (
                id SERIAL PRIMARY KEY,
                employee_id INTEGER NOT NULL REFERENCES hr_core.employees(id) ON DELETE CASCADE,
                attendance_date DATE NOT NULL,
                
                -- Times
                check_in_time TIME,
                check_out_time TIME,
                
                -- Status
                status VARCHAR(50) NOT NULL,
                
                -- Hours
                hours_worked NUMERIC(4, 2),
                overtime_hours NUMERIC(4, 2) DEFAULT 0,
                
                -- Location (for remote work)
                location VARCHAR(100),
                
                -- Notes
                notes TEXT,
                verified_by VARCHAR(255),
                verified_at TIMESTAMP,
                
                created_at TIMESTAMP DEFAULT NOW(),
                updated_at TIMESTAMP DEFAULT NOW(),
                
                UNIQUE(employee_id, attendance_date)
            );
            
            CREATE INDEX IF NOT EXISTS idx_attendance_employee ON hr_core.attendance(employee_id);
            CREATE INDEX IF NOT EXISTS idx_attendance_date ON hr_core.attendance(attendance_date);
            CREATE INDEX IF NOT EXISTS idx_attendance_status ON hr_core.attendance(status);
            CREATE INDEX IF NOT EXISTS idx_attendance_emp_date ON hr_core.attendance(employee_id, attendance_date);
        """)
        
        # ========================================
        # TABLE 6: leave_requests
        # Employee leave request workflow
        # ========================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS hr_core.leave_requests (
                id SERIAL PRIMARY KEY,
                employee_id INTEGER NOT NULL REFERENCES hr_core.employees(id) ON DELETE CASCADE,
                
                -- Leave Details
                leave_type VARCHAR(50) NOT NULL,
                start_date DATE NOT NULL,
                end_date DATE NOT NULL,
                days_requested NUMERIC(5, 2) NOT NULL,
                
                -- Request
                reason TEXT,
                status VARCHAR(50) DEFAULT 'pending',
                
                -- Approval Workflow
                reviewed_by VARCHAR(255),
                reviewed_at TIMESTAMP,
                rejection_reason TEXT,
                
                -- Coverage
                covering_employee_id INTEGER REFERENCES hr_core.employees(id),
                
                created_at TIMESTAMP DEFAULT NOW(),
                updated_at TIMESTAMP DEFAULT NOW(),
                
                CONSTRAINT check_leave_dates CHECK (end_date >= start_date)
            );
            
            CREATE INDEX IF NOT EXISTS idx_leave_requests_employee ON hr_core.leave_requests(employee_id);
            CREATE INDEX IF NOT EXISTS idx_leave_requests_status ON hr_core.leave_requests(status);
            CREATE INDEX IF NOT EXISTS idx_leave_requests_dates ON hr_core.leave_requests(start_date, end_date);
        """)
        
        # ========================================
        # TABLE 7: allowance_rules
        # Configurable allowance rules
        # ========================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS hr_core.allowance_rules (
                id SERIAL PRIMARY KEY,
                rule_code VARCHAR(50) UNIQUE NOT NULL,
                rule_name VARCHAR(255) NOT NULL,
                rule_name_ar VARCHAR(255),
                
                -- Calculation
                calculation_type VARCHAR(50) NOT NULL,  -- fixed, percentage, tiered
                
                -- Fixed Amount
                fixed_amount NUMERIC(12, 2),
                
                -- Percentage
                percentage_value NUMERIC(5, 2),  -- e.g., 10.5 for 10.5%
                applies_to VARCHAR(50),  -- 'base_salary', 'total_salary'
                
                -- Tiered (by grade level)
                tiered_config JSONB,  -- e.g., {"1-5": 500, "6-10": 1000, "11+": 1500}
                
                -- Eligibility
                eligible_positions JSONB,  -- Array of position IDs
                eligible_grades JSONB,     -- Array of grade IDs
                min_service_months INTEGER DEFAULT 0,
                
                -- Status
                is_active BOOLEAN DEFAULT TRUE,
                effective_from DATE NOT NULL,
                effective_to DATE,
                
                -- Metadata
                description TEXT,
                created_by VARCHAR(255),
                created_at TIMESTAMP DEFAULT NOW(),
                updated_at TIMESTAMP DEFAULT NOW()
            );
            
            CREATE INDEX IF NOT EXISTS idx_allowance_rules_code ON hr_core.allowance_rules(rule_code);
            CREATE INDEX IF NOT EXISTS idx_allowance_rules_active ON hr_core.allowance_rules(is_active);
            CREATE INDEX IF NOT EXISTS idx_allowance_rules_dates ON hr_core.allowance_rules(effective_from, effective_to);
        """)
        
        # ========================================
        # TABLE 8: deduction_rules
        # Configurable deduction rules
        # ========================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS hr_core.deduction_rules (
                id SERIAL PRIMARY KEY,
                rule_code VARCHAR(50) UNIQUE NOT NULL,
                rule_name VARCHAR(255) NOT NULL,
                rule_name_ar VARCHAR(255),
                
                -- Calculation
                calculation_type VARCHAR(50) NOT NULL,
                
                -- Fixed Amount
                fixed_amount NUMERIC(12, 2),
                
                -- Percentage
                percentage_value NUMERIC(5, 2),
                applies_to VARCHAR(50),
                
                -- Tiered
                tiered_config JSONB,
                
                -- Applicability
                applies_to_all BOOLEAN DEFAULT TRUE,
                exempt_positions JSONB,
                exempt_grades JSONB,
                
                -- Status
                is_active BOOLEAN DEFAULT TRUE,
                effective_from DATE NOT NULL,
                effective_to DATE,
                
                -- Legal
                is_mandatory BOOLEAN DEFAULT FALSE,  -- e.g., social insurance
                regulatory_reference TEXT,
                
                -- Metadata
                description TEXT,
                created_by VARCHAR(255),
                created_at TIMESTAMP DEFAULT NOW(),
                updated_at TIMESTAMP DEFAULT NOW()
            );
            
            CREATE INDEX IF NOT EXISTS idx_deduction_rules_code ON hr_core.deduction_rules(rule_code);
            CREATE INDEX IF NOT EXISTS idx_deduction_rules_active ON hr_core.deduction_rules(is_active);
            CREATE INDEX IF NOT EXISTS idx_deduction_rules_mandatory ON hr_core.deduction_rules(is_mandatory);
        """)
        
        # ========================================
        # TABLE 9: employee_rule_overrides
        # Individual exceptions to rules
        # ========================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS hr_core.employee_rule_overrides (
                id SERIAL PRIMARY KEY,
                employee_id INTEGER NOT NULL REFERENCES hr_core.employees(id) ON DELETE CASCADE,
                rule_type VARCHAR(50) NOT NULL,  -- 'allowance' or 'deduction'
                rule_id INTEGER NOT NULL,
                
                -- Override
                override_amount NUMERIC(12, 2),
                override_reason TEXT NOT NULL,
                
                -- Approval
                approved_by VARCHAR(255) NOT NULL,
                approved_at TIMESTAMP DEFAULT NOW(),
                
                -- Validity
                effective_from DATE NOT NULL,
                effective_to DATE,
                
                is_active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT NOW()
            );
            
            CREATE INDEX IF NOT EXISTS idx_rule_overrides_employee ON hr_core.employee_rule_overrides(employee_id);
            CREATE INDEX IF NOT EXISTS idx_rule_overrides_active ON hr_core.employee_rule_overrides(is_active);
        """)
        
        logger.info("✅ HR Core schema initialized successfully")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# EMPLOYEE MANAGEMENT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def create_employee(
    pool: asyncpg.Pool,
    employee_number: str,
    user_id: str,
    first_name: str,
    last_name: str,
    email: str,
    hire_date: date,
    position_id: int = None,
    grade_id: int = None,
    manager_id: int = None,
    first_name_ar: str = None,
    last_name_ar: str = None,
    national_id: str = None,
    date_of_birth: date = None,
    gender: str = None,
    phone: str = None,
    address: str = None,
    created_by: str = None
) -> int:
    """Create new employee record"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO hr_core.employees
            (employee_number, user_id, first_name, last_name, email, hire_date,
             position_id, grade_id, manager_id, first_name_ar, last_name_ar,
             national_id, date_of_birth, gender, phone, address)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16)
            RETURNING id
        """, employee_number, user_id, first_name, last_name, email, hire_date,
            position_id, grade_id, manager_id, first_name_ar, last_name_ar,
            national_id, date_of_birth, gender, phone, address)
        
        employee_id = row['id']
        
        # Note: Governance logging is handled at API router level
        
        logger.info(f"✅ Created employee {employee_number} (ID: {employee_id})")
        return employee_id


async def get_employee(pool: asyncpg.Pool, employee_id: int) -> Optional[Dict]:
    """Get employee by ID"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT e.*,
                   p.position_name, p.department,
                   g.grade_name, g.base_salary_min, g.base_salary_max,
                   m.first_name || ' ' || m.last_name AS manager_name
            FROM hr_core.employees e
            LEFT JOIN hr_core.positions p ON e.position_id = p.id
            LEFT JOIN hr_core.grades g ON e.grade_id = g.id
            LEFT JOIN hr_core.employees m ON e.manager_id = m.id
            WHERE e.id = $1
        """, employee_id)
        
        return dict(row) if row else None


async def get_employee_by_user_id(pool: asyncpg.Pool, user_id: str) -> Optional[Dict]:
    """Get employee by user_id (for self-service)"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT e.*,
                   p.position_name, p.department,
                   g.grade_name, g.base_salary_min, g.base_salary_max,
                   m.first_name || ' ' || m.last_name AS manager_name
            FROM hr_core.employees e
            LEFT JOIN hr_core.positions p ON e.position_id = p.id
            LEFT JOIN hr_core.grades g ON e.grade_id = g.id
            LEFT JOIN hr_core.employees m ON e.manager_id = m.id
            WHERE e.user_id = $1
        """, user_id)
        
        return dict(row) if row else None


async def list_employees(
    pool: asyncpg.Pool,
    tenant_id: str = None,
    department: str = None,
    status: str = None,
    manager_id: int = None,
    limit: int = 100,
    offset: int = 0
) -> List[Dict]:
    """List employees with filters including tenant isolation"""
    async with pool.acquire() as conn:
        query = """
            SELECT e.id, e.employee_number, e.first_name, e.last_name,
                   e.email, e.employment_status, e.hire_date,
                   p.position_name, p.department,
                   g.grade_name
            FROM hr_core.employees e
            LEFT JOIN hr_core.positions p ON e.position_id = p.id
            LEFT JOIN hr_core.grades g ON e.grade_id = g.id
            WHERE e.is_active = TRUE
        """
        params = []
        param_idx = 1

        if tenant_id:
            query += f" AND e.tenant_id = ${param_idx}"
            params.append(tenant_id)
            param_idx += 1
        
        if department:
            query += f" AND p.department = ${param_idx}"
            params.append(department)
            param_idx += 1
        
        if status:
            query += f" AND e.employment_status = ${param_idx}"
            params.append(status)
            param_idx += 1
        
        if manager_id:
            query += f" AND e.manager_id = ${param_idx}"
            params.append(manager_id)
            param_idx += 1
        
        query += f" ORDER BY e.employee_number LIMIT ${param_idx} OFFSET ${param_idx + 1}"
        params.extend([limit, offset])
        
        rows = await conn.fetch(query, *params)
        return [dict(row) for row in rows]


async def update_employee_leave_balance(
    pool: asyncpg.Pool,
    employee_id: int,
    leave_type: str,
    days: float
) -> bool:
    """Update employee leave balance"""
    async with pool.acquire() as conn:
        if leave_type == LeaveType.ANNUAL.value:
            await conn.execute("""
                UPDATE hr_core.employees
                SET annual_leave_balance = annual_leave_balance + $2,
                    updated_at = NOW()
                WHERE id = $1
            """, employee_id, days)
        elif leave_type == LeaveType.SICK.value:
            await conn.execute("""
                UPDATE hr_core.employees
                SET sick_leave_balance = sick_leave_balance + $2,
                    updated_at = NOW()
                WHERE id = $1
            """, employee_id, days)
        
        return True


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CONTRACT MANAGEMENT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def create_contract(
    pool: asyncpg.Pool,
    employee_id: int,
    contract_number: str,
    contract_type: str,
    start_date: date,
    base_salary: float,
    end_date: date = None,
    created_by: str = None
) -> int:
    """Create employment contract"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO hr_core.contracts
            (employee_id, contract_number, contract_type, start_date, end_date, base_salary, created_by)
            VALUES ($1, $2, $3, $4, $5, $6, $7)
            RETURNING id
        """, employee_id, contract_number, contract_type, start_date, end_date, base_salary, created_by)
        
        contract_id = row['id']
        
        # Log to governance
        try:
            from governance import log_action
            await log_action(
                pool=pool,
                user_id=created_by,
                action="hr.contract.create",
                target_type="contract",
                target_id=contract_id,
                details={"employee_id": employee_id, "contract_number": contract_number, "base_salary": base_salary}
            )
        except Exception as e:
            logger.warning(f"Failed to log contract creation: {e}")
        
        logger.info(f"✅ Created contract {contract_number} for employee {employee_id}")
        return contract_id


async def get_active_contract(pool: asyncpg.Pool, employee_id: int) -> Optional[Dict]:
    """Get active contract for employee"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT * FROM hr_core.contracts
            WHERE employee_id = $1
              AND is_active = TRUE
              AND start_date <= CURRENT_DATE
              AND (end_date IS NULL OR end_date >= CURRENT_DATE)
            ORDER BY start_date DESC
            LIMIT 1
        """, employee_id)
        
        return dict(row) if row else None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# LEAVE REQUEST WORKFLOW
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def create_leave_request(
    pool: asyncpg.Pool,
    employee_id: int,
    leave_type: str,
    start_date: date,
    end_date: date,
    reason: str = None,
    covering_employee_id: int = None
) -> int:
    """Create leave request"""
    # Calculate days
    days_requested = (end_date - start_date).days + 1
    
    async with pool.acquire() as conn:
        # Check balance
        employee = await get_employee(pool, employee_id)
        if leave_type == LeaveType.ANNUAL.value:
            if employee['annual_leave_balance'] < days_requested:
                raise ValueError(f"Insufficient annual leave balance. Available: {employee['annual_leave_balance']} days")
        elif leave_type == LeaveType.SICK.value:
            if employee['sick_leave_balance'] < days_requested:
                raise ValueError(f"Insufficient sick leave balance. Available: {employee['sick_leave_balance']} days")
        
        row = await conn.fetchrow("""
            INSERT INTO hr_core.leave_requests
            (employee_id, leave_type, start_date, end_date, days_requested, reason, covering_employee_id)
            VALUES ($1, $2, $3, $4, $5, $6, $7)
            RETURNING id
        """, employee_id, leave_type, start_date, end_date, days_requested, reason, covering_employee_id)
        
        leave_request_id = row['id']
        logger.info(f"✅ Created leave request {leave_request_id} for employee {employee_id}")
        return leave_request_id


async def approve_leave_request(
    pool: asyncpg.Pool,
    leave_request_id: int,
    reviewed_by: str
) -> bool:
    """Approve leave request and deduct from balance"""
    async with pool.acquire() as conn:
        # Get request details
        request = await conn.fetchrow("""
            SELECT * FROM hr_core.leave_requests WHERE id = $1
        """, leave_request_id)
        
        if not request:
            raise ValueError(f"Leave request {leave_request_id} not found")
        
        if request['status'] != LeaveStatus.PENDING.value:
            raise ValueError(f"Leave request already {request['status']}")
        
        # Update request status
        await conn.execute("""
            UPDATE hr_core.leave_requests
            SET status = $2,
                reviewed_by = $3,
                reviewed_at = NOW(),
                updated_at = NOW()
            WHERE id = $1
        """, leave_request_id, LeaveStatus.APPROVED.value, reviewed_by)
        
        # Deduct from balance
        await update_employee_leave_balance(
            pool,
            request['employee_id'],
            request['leave_type'],
            -request['days_requested']
        )
        
        # Note: Governance logging is handled at API router level
        
        logger.info(f"✅ Approved leave request {leave_request_id}")
        return True


async def reject_leave_request(
    pool: asyncpg.Pool,
    leave_request_id: int,
    reviewed_by: str,
    rejection_reason: str
) -> bool:
    """Reject leave request"""
    async with pool.acquire() as conn:
        await conn.execute("""
            UPDATE hr_core.leave_requests
            SET status = $2,
                reviewed_by = $3,
                reviewed_at = NOW(),
                rejection_reason = $4,
                updated_at = NOW()
            WHERE id = $1
        """, leave_request_id, LeaveStatus.REJECTED.value, reviewed_by, rejection_reason)
        
        logger.info(f"✅ Rejected leave request {leave_request_id}")
        return True


async def list_leave_requests(
    pool: asyncpg.Pool,
    employee_id: int = None,
    status: str = None,
    limit: int = 50
) -> List[Dict]:
    """List leave requests"""
    async with pool.acquire() as conn:
        query = """
            SELECT lr.*,
                   e.first_name || ' ' || e.last_name AS employee_name,
                   e.employee_number
            FROM hr_core.leave_requests lr
            JOIN hr_core.employees e ON lr.employee_id = e.id
            WHERE 1=1
        """
        params = []
        param_idx = 1
        
        if employee_id:
            query += f" AND lr.employee_id = ${param_idx}"
            params.append(employee_id)
            param_idx += 1
        
        if status:
            query += f" AND lr.status = ${param_idx}"
            params.append(status)
            param_idx += 1
        
        query += f" ORDER BY lr.created_at DESC LIMIT ${param_idx}"
        params.append(limit)
        
        rows = await conn.fetch(query, *params)
        return [dict(row) for row in rows]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# FINANCIAL RULES ENGINE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def create_allowance_rule(
    pool: asyncpg.Pool,
    rule_code: str,
    rule_name: str,
    calculation_type: str,
    effective_from: date,
    created_by: str,
    rule_name_ar: str = None,
    fixed_amount: float = None,
    percentage_value: float = None,
    applies_to: str = None,
    tiered_config: Dict = None,
    eligible_positions: List[int] = None,
    eligible_grades: List[int] = None,
    min_service_months: int = 0,
    description: str = None
) -> int:
    """Create configurable allowance rule"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO hr_core.allowance_rules
            (rule_code, rule_name, rule_name_ar, calculation_type, fixed_amount,
             percentage_value, applies_to, tiered_config, eligible_positions,
             eligible_grades, min_service_months, effective_from, description, created_by)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
            RETURNING id
        """, rule_code, rule_name, rule_name_ar, calculation_type, fixed_amount,
            percentage_value, applies_to, json.dumps(tiered_config) if tiered_config else None,
            json.dumps(eligible_positions) if eligible_positions else None,
            json.dumps(eligible_grades) if eligible_grades else None,
            min_service_months, effective_from, description, created_by)
        
        rule_id = row['id']
        logger.info(f"✅ Created allowance rule {rule_code} (ID: {rule_id})")
        return rule_id


async def create_deduction_rule(
    pool: asyncpg.Pool,
    rule_code: str,
    rule_name: str,
    calculation_type: str,
    effective_from: date,
    created_by: str,
    rule_name_ar: str = None,
    fixed_amount: float = None,
    percentage_value: float = None,
    applies_to: str = None,
    tiered_config: Dict = None,
    applies_to_all: bool = True,
    is_mandatory: bool = False,
    description: str = None
) -> int:
    """Create configurable deduction rule"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO hr_core.deduction_rules
            (rule_code, rule_name, rule_name_ar, calculation_type, fixed_amount,
             percentage_value, applies_to, tiered_config, applies_to_all,
             is_mandatory, effective_from, description, created_by)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13)
            RETURNING id
        """, rule_code, rule_name, rule_name_ar, calculation_type, fixed_amount,
            percentage_value, applies_to, json.dumps(tiered_config) if tiered_config else None,
            applies_to_all, is_mandatory, effective_from, description, created_by)
        
        rule_id = row['id']
        logger.info(f"✅ Created deduction rule {rule_code} (ID: {rule_id})")
        return rule_id


async def calculate_employee_allowances(
    pool: asyncpg.Pool,
    employee_id: int,
    calculation_date: date = None
) -> List[Dict]:
    """Calculate all applicable allowances for an employee"""
    if not calculation_date:
        calculation_date = date.today()
    
    async with pool.acquire() as conn:
        # Get employee details
        employee = await get_employee(pool, employee_id)
        if not employee:
            return []
        
        # Get active contract
        contract = await get_active_contract(pool, employee_id)
        if not contract:
            return []
        
        base_salary = float(contract['base_salary'])
        
        # Calculate service months
        hire_date = employee['hire_date']
        service_months = ((calculation_date.year - hire_date.year) * 12 + 
                         (calculation_date.month - hire_date.month))
        
        # Get applicable allowance rules
        rules = await conn.fetch("""
            SELECT * FROM hr_core.allowance_rules
            WHERE is_active = TRUE
              AND effective_from <= $1
              AND (effective_to IS NULL OR effective_to >= $1)
              AND min_service_months <= $2
            ORDER BY rule_code
        """, calculation_date, service_months)
        
        allowances = []
        
        for rule in rules:
            # Check eligibility (positions/grades)
            eligible = True
            
            if rule['eligible_positions']:
                eligible_positions = json.loads(rule['eligible_positions'])
                if employee['position_id'] not in eligible_positions:
                    eligible = False
            
            if rule['eligible_grades']:
                eligible_grades = json.loads(rule['eligible_grades'])
                if employee['grade_id'] not in eligible_grades:
                    eligible = False
            
            if not eligible:
                continue
            
            # Check for override
            override = await conn.fetchrow("""
                SELECT * FROM hr_core.employee_rule_overrides
                WHERE employee_id = $1
                  AND rule_type = 'allowance'
                  AND rule_id = $2
                  AND is_active = TRUE
                  AND effective_from <= $3
                  AND (effective_to IS NULL OR effective_to >= $3)
            """, employee_id, rule['id'], calculation_date)
            
            if override:
                amount = float(override['override_amount'])
            else:
                # Calculate based on rule type
                calc_type = rule['calculation_type']
                
                if calc_type == CalculationType.FIXED.value:
                    amount = float(rule['fixed_amount'])
                
                elif calc_type == CalculationType.PERCENTAGE.value:
                    percentage = float(rule['percentage_value'])
                    if rule['applies_to'] == 'base_salary':
                        amount = base_salary * (percentage / 100)
                    else:
                        amount = base_salary * (percentage / 100)  # Can add total_salary logic later
                
                elif calc_type == CalculationType.TIERED.value:
                    # Grade-based tiering
                    grade_level = employee.get('grade_level', 1)
                    tiered_config = json.loads(rule['tiered_config']) if rule['tiered_config'] else {}
                    
                    amount = 0
                    for tier_range, tier_amount in tiered_config.items():
                        if '-' in tier_range:
                            min_level, max_level = map(int, tier_range.split('-'))
                            if min_level <= grade_level <= max_level:
                                amount = tier_amount
                                break
                        elif tier_range.endswith('+'):
                            min_level = int(tier_range[:-1])
                            if grade_level >= min_level:
                                amount = tier_amount
                                break
                else:
                    amount = 0
            
            allowances.append({
                "rule_id": rule['id'],
                "rule_code": rule['rule_code'],
                "rule_name": rule['rule_name'],
                "rule_name_ar": rule['rule_name_ar'],
                "calculation_type": rule['calculation_type'],
                "amount": round(amount, 2)
            })
        
        return allowances


async def calculate_employee_deductions(
    pool: asyncpg.Pool,
    employee_id: int,
    calculation_date: date = None
) -> List[Dict]:
    """Calculate all applicable deductions for an employee"""
    if not calculation_date:
        calculation_date = date.today()
    
    async with pool.acquire() as conn:
        # Get employee details
        employee = await get_employee(pool, employee_id)
        if not employee:
            return []
        
        # Get active contract
        contract = await get_active_contract(pool, employee_id)
        if not contract:
            return []
        
        base_salary = float(contract['base_salary'])
        
        # Get applicable deduction rules
        rules = await conn.fetch("""
            SELECT * FROM hr_core.deduction_rules
            WHERE is_active = TRUE
              AND effective_from <= $1
              AND (effective_to IS NULL OR effective_to >= $1)
            ORDER BY rule_code
        """, calculation_date)
        
        deductions = []
        
        for rule in rules:
            # Check if applies to employee
            if not rule['applies_to_all']:
                # Check exemptions
                if rule['exempt_positions']:
                    exempt_positions = json.loads(rule['exempt_positions'])
                    if employee['position_id'] in exempt_positions:
                        continue
                
                if rule['exempt_grades']:
                    exempt_grades = json.loads(rule['exempt_grades'])
                    if employee['grade_id'] in exempt_grades:
                        continue
            
            # Check for override
            override = await conn.fetchrow("""
                SELECT * FROM hr_core.employee_rule_overrides
                WHERE employee_id = $1
                  AND rule_type = 'deduction'
                  AND rule_id = $2
                  AND is_active = TRUE
                  AND effective_from <= $3
                  AND (effective_to IS NULL OR effective_to >= $3)
            """, employee_id, rule['id'], calculation_date)
            
            if override:
                amount = float(override['override_amount'])
            else:
                # Calculate based on rule type
                calc_type = rule['calculation_type']
                
                if calc_type == CalculationType.FIXED.value:
                    amount = float(rule['fixed_amount'])
                
                elif calc_type == CalculationType.PERCENTAGE.value:
                    percentage = float(rule['percentage_value'])
                    if rule['applies_to'] == 'base_salary':
                        amount = base_salary * (percentage / 100)
                    else:
                        amount = base_salary * (percentage / 100)
                
                elif calc_type == CalculationType.TIERED.value:
                    grade_level = employee.get('grade_level', 1)
                    tiered_config = json.loads(rule['tiered_config']) if rule['tiered_config'] else {}
                    
                    amount = 0
                    for tier_range, tier_amount in tiered_config.items():
                        if '-' in tier_range:
                            min_level, max_level = map(int, tier_range.split('-'))
                            if min_level <= grade_level <= max_level:
                                amount = tier_amount
                                break
                        elif tier_range.endswith('+'):
                            min_level = int(tier_range[:-1])
                            if grade_level >= min_level:
                                amount = tier_amount
                                break
                else:
                    amount = 0
            
            deductions.append({
                "rule_id": rule['id'],
                "rule_code": rule['rule_code'],
                "rule_name": rule['rule_name'],
                "rule_name_ar": rule['rule_name_ar'],
                "calculation_type": rule['calculation_type'],
                "is_mandatory": rule['is_mandatory'],
                "amount": round(amount, 2)
            })
        
        return deductions


async def calculate_employee_salary_breakdown(
    pool: asyncpg.Pool,
    employee_id: int,
    calculation_date: date = None
) -> Dict:
    """Calculate complete salary breakdown for employee"""
    if not calculation_date:
        calculation_date = date.today()
    
    # Get contract
    contract = await get_active_contract(pool, employee_id)
    if not contract:
        return {"error": "No active contract"}
    
    base_salary = float(contract['base_salary'])
    
    # Calculate allowances
    allowances = await calculate_employee_allowances(pool, employee_id, calculation_date)
    total_allowances = sum(a['amount'] for a in allowances)
    
    # Calculate deductions
    deductions = await calculate_employee_deductions(pool, employee_id, calculation_date)
    total_deductions = sum(d['amount'] for d in deductions)
    
    # Net salary
    gross_salary = base_salary + total_allowances
    net_salary = gross_salary - total_deductions
    
    return {
        "employee_id": employee_id,
        "calculation_date": calculation_date.isoformat(),
        "base_salary": round(base_salary, 2),
        "allowances": allowances,
        "total_allowances": round(total_allowances, 2),
        "gross_salary": round(gross_salary, 2),
        "deductions": deductions,
        "total_deductions": round(total_deductions, 2),
        "net_salary": round(net_salary, 2),
        "currency": contract['currency']
    }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# POSITION & GRADE MANAGEMENT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def create_position(
    pool: asyncpg.Pool,
    position_code: str,
    position_name: str,
    department: str,
    position_name_ar: str = None,
    description: str = None,
    reports_to: int = None
) -> int:
    """Create job position"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO hr_core.positions
            (position_code, position_name, position_name_ar, department, description, reports_to)
            VALUES ($1, $2, $3, $4, $5, $6)
            RETURNING id
        """, position_code, position_name, position_name_ar, department, description, reports_to)
        
        return row['id']


async def create_grade(
    pool: asyncpg.Pool,
    grade_code: str,
    grade_name: str,
    grade_level: int,
    base_salary_min: float,
    base_salary_max: float,
    grade_name_ar: str = None,
    description: str = None
) -> int:
    """Create salary grade"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO hr_core.grades
            (grade_code, grade_name, grade_name_ar, grade_level, base_salary_min, base_salary_max, description)
            VALUES ($1, $2, $3, $4, $5, $6, $7)
            RETURNING id
        """, grade_code, grade_name, grade_name_ar, grade_level, base_salary_min, base_salary_max, description)
        
        return row['id']


async def list_positions(pool: asyncpg.Pool) -> List[Dict]:
    """List all active positions"""
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT * FROM hr_core.positions WHERE is_active = TRUE ORDER BY position_code
        """)
        return [dict(row) for row in rows]


async def list_grades(pool: asyncpg.Pool) -> List[Dict]:
    """List all active grades"""
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT * FROM hr_core.grades WHERE is_active = TRUE ORDER BY grade_level
        """)
        return [dict(row) for row in rows]
