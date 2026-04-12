import os
from fastapi import APIRouter, Depends, HTTPException, Header
from typing import Optional, List
import asyncpg
from datetime import datetime
import logging

router = APIRouter(prefix="/api/v1/workspace", tags=["Employees"])
logger = logging.getLogger(__name__)

# Database connection (same as other routers)
async def get_db_connection():
    return await asyncpg.connect(
        host="localhost",
        port=5433,
        user="digital",
        password=os.getenv("DB_PASSWORD", ""),
        database="digital_employees"
    )

@router.get("/employees")
async def get_employees(
    x_tenant_id: str = Header(..., alias="X-Tenant-ID"),
    limit: int = 100,
    offset: int = 0
):
    """Get all employees from workspace.employees table"""
    try:
        conn = await get_db_connection()
        
        try:
            # Get employees - using actual schema columns
            query = """
                SELECT 
                    id, name, role, department,
                    salary, hire_date, created_at
                FROM workspace.employees
                ORDER BY created_at DESC
                LIMIT $1 OFFSET $2
            """
            rows = await conn.fetch(query, limit, offset)
            
            # Get total count
            count_query = "SELECT COUNT(*) as total FROM workspace.employees"
            total_row = await conn.fetchrow(count_query)
            
            employees = [dict(row) for row in rows]
            
            logger.info(f"✅ Retrieved {len(employees)} employees (total: {total_row['total']})")
            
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
    """Create a new employee"""
    try:
        conn = await get_db_connection()
        
        try:
            # Parse hire_date string to date if provided
            hire_date = None
            if employee_data.get('hire_date'):
                hire_date_str = employee_data.get('hire_date')
                if hire_date_str:
                    hire_date = datetime.fromisoformat(hire_date_str).date()
            
            query = """
                INSERT INTO workspace.employees (
                    name, role, department, salary, hire_date
                ) VALUES ($1, $2, $3, $4, $5)
                RETURNING id, name, role, department, salary, hire_date, created_at
            """
            
            result = await conn.fetchrow(
                query,
                employee_data.get('name'),
                employee_data.get('role'),
                employee_data.get('department'),
                employee_data.get('salary'),
                hire_date
            )
            
            logger.info(f"✅ Created employee: {result['name']}")
            
            return dict(result)
            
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
            query = """
                SELECT id, name, role, department, salary, hire_date, created_at
                FROM workspace.employees
                WHERE id = $1
            """
            row = await conn.fetchrow(query, employee_id)
            
            if not row:
                raise HTTPException(status_code=404, detail="Employee not found")
            
            return dict(row)
            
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
    """Update an existing employee"""
    try:
        conn = await get_db_connection()
        
        try:
            # Parse hire_date string to date if provided
            hire_date = None
            if employee_data.get('hire_date'):
                hire_date_str = employee_data.get('hire_date')
                if hire_date_str:
                    hire_date = datetime.fromisoformat(hire_date_str).date()
            
            query = """
                UPDATE workspace.employees
                SET 
                    name = $1,
                    role = $2,
                    department = $3,
                    salary = $4,
                    hire_date = $5
                WHERE id = $6
                RETURNING id, name, role, department, salary, hire_date
            """
            
            result = await conn.fetchrow(
                query,
                employee_data.get('name'),
                employee_data.get('role'),
                employee_data.get('department'),
                employee_data.get('salary'),
                hire_date,
                employee_id
            )
            
            if not result:
                raise HTTPException(status_code=404, detail="Employee not found")
            
            logger.info(f"✅ Updated employee: {result['name']}")
            
            return dict(result)
            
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
    """Delete an employee"""
    try:
        conn = await get_db_connection()
        
        try:
            query = "DELETE FROM workspace.employees WHERE id = $1 RETURNING id, name"
            result = await conn.fetchrow(query, employee_id)
            
            if not result:
                raise HTTPException(status_code=404, detail="Employee not found")
            
            logger.info(f"✅ Deleted employee: {result['name']}")
            
            return {"message": f"Employee {result['name']} deleted successfully"}
            
        finally:
            await conn.close()
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error deleting employee: {e}")
        raise HTTPException(status_code=500, detail=str(e))
