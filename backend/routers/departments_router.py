import os
from fastapi import APIRouter, Depends, HTTPException, Header
from typing import Optional, List
import asyncpg
from datetime import datetime
import logging

router = APIRouter(prefix="/api/v1/workspace", tags=["Departments"])
logger = logging.getLogger(__name__)

# Database connection
async def get_db_connection():
    return await asyncpg.connect(
        host="localhost",
        port=5433,
        user="digital",
        password=os.getenv("DB_PASSWORD", ""),
        database="digital_employees"
    )

@router.get("/departments")
async def get_departments(
    x_tenant_id: str = Header(..., alias="X-Tenant-ID"),
    limit: int = 100,
    offset: int = 0
):
    """Get all departments"""
    try:
        conn = await get_db_connection()
        
        try:
            query = """
                SELECT 
                    id, name, name_ar, code, parent_id,
                    manager_id, description, status, created_at
                FROM workspace.departments
                WHERE status = 'active'
                ORDER BY created_at DESC
                LIMIT $1 OFFSET $2
            """
            rows = await conn.fetch(query, limit, offset)
            
            count_query = "SELECT COUNT(*) as total FROM workspace.departments WHERE status = 'active'"
            total_row = await conn.fetchrow(count_query)
            
            departments = [dict(row) for row in rows]
            
            logger.info(f"✅ Retrieved {len(departments)} departments (total: {total_row['total']})")
            
            return departments
            
        finally:
            await conn.close()
            
    except Exception as e:
        logger.error(f"❌ Error fetching departments: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/departments")
async def create_department(
    department_data: dict,
    x_tenant_id: str = Header(..., alias="X-Tenant-ID")
):
    """Create a new department"""
    try:
        conn = await get_db_connection()
        
        try:
            query = """
                INSERT INTO workspace.departments (
                    name, name_ar, code, parent_id, manager_id, description, status
                ) VALUES ($1, $2, $3, $4, $5, $6, $7)
                RETURNING id, name, name_ar, code, status, created_at
            """
            
            result = await conn.fetchrow(
                query,
                department_data.get('name'),
                department_data.get('name_ar'),
                department_data.get('code'),
                department_data.get('parent_id'),
                department_data.get('manager_id'),
                department_data.get('description'),
                department_data.get('status', 'active')
            )
            
            logger.info(f"✅ Created department: {result['name']}")
            
            return dict(result)
            
        finally:
            await conn.close()
            
    except Exception as e:
        logger.error(f"❌ Error creating department: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/departments/{department_id}")
async def get_department(
    department_id: int,
    x_tenant_id: str = Header(..., alias="X-Tenant-ID")
):
    """Get a specific department by ID"""
    try:
        conn = await get_db_connection()
        
        try:
            query = """
                SELECT id, name, name_ar, code, parent_id, manager_id, 
                       description, status, created_at
                FROM workspace.departments
                WHERE id = $1
            """
            row = await conn.fetchrow(query, department_id)
            
            if not row:
                raise HTTPException(status_code=404, detail="Department not found")
            
            return dict(row)
            
        finally:
            await conn.close()
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error fetching department: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/departments/{department_id}")
async def update_department(
    department_id: int,
    department_data: dict,
    x_tenant_id: str = Header(..., alias="X-Tenant-ID")
):
    """Update an existing department"""
    try:
        conn = await get_db_connection()
        
        try:
            query = """
                UPDATE workspace.departments
                SET 
                    name = $1,
                    name_ar = $2,
                    code = $3,
                    parent_id = $4,
                    manager_id = $5,
                    description = $6,
                    status = $7,
                    updated_at = NOW()
                WHERE id = $8
                RETURNING id, name, name_ar, code, status
            """
            
            result = await conn.fetchrow(
                query,
                department_data.get('name'),
                department_data.get('name_ar'),
                department_data.get('code'),
                department_data.get('parent_id'),
                department_data.get('manager_id'),
                department_data.get('description'),
                department_data.get('status'),
                department_id
            )
            
            if not result:
                raise HTTPException(status_code=404, detail="Department not found")
            
            logger.info(f"✅ Updated department: {result['name']}")
            
            return dict(result)
            
        finally:
            await conn.close()
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error updating department: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/departments/{department_id}")
async def delete_department(
    department_id: int,
    x_tenant_id: str = Header(..., alias="X-Tenant-ID")
):
    """Delete a department (soft delete - set status to inactive)"""
    try:
        conn = await get_db_connection()
        
        try:
            query = """
                UPDATE workspace.departments 
                SET status = 'inactive', updated_at = NOW()
                WHERE id = $1
                RETURNING id, name
            """
            result = await conn.fetchrow(query, department_id)
            
            if not result:
                raise HTTPException(status_code=404, detail="Department not found")
            
            logger.info(f"✅ Deleted department: {result['name']}")
            
            return {"message": f"Department {result['name']} deleted successfully"}
            
        finally:
            await conn.close()
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error deleting department: {e}")
        raise HTTPException(status_code=500, detail=str(e))
