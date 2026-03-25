"""
dashboard_router.py - SIMPLIFIED FOR DATA UNIFICATION

Uses workspace_dashboard_core.py to ensure AI and Dashboards see same data.
"""

from fastapi import APIRouter, HTTPException
from typing import Dict
from datetime import datetime

# Import WORKSPACE dashboard core (unified schema)
from workspace_dashboard_core import (
    get_executive_summary,
    get_project_performance,
    get_asset_health_overview,
    get_employee_overview,
    get_executive_dashboard
)

from db import get_pool

router = APIRouter()


@router.get("/dashboards/executive/summary")
async def get_executive_summary_endpoint():
    """Executive summary from workspace schema"""
    pool = await get_pool()
    try:
        summary = await get_executive_summary(pool)
        return summary
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed: {str(e)}")


@router.get("/dashboards/projects")
async def get_projects_endpoint():
    """Projects from workspace.projects"""
    pool = await get_pool()
    try:
        data = await get_project_performance(pool)
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed: {str(e)}")


@router.get("/dashboards/assets")
async def get_assets_endpoint():
    """Assets from workspace.assets"""
    pool = await get_pool()
    try:
        data = await get_asset_health_overview(pool)
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed: {str(e)}")


@router.get("/dashboards/employees")
async def get_employees_endpoint():
    """Employees from workspace.employees"""
    pool = await get_pool()
    try:
        data = await get_employee_overview(pool)
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed: {str(e)}")


@router.get("/dashboards/executive")
async def get_executive_dashboard_endpoint():
    """Complete executive dashboard"""
    pool = await get_pool()
    try:
        dashboard = await get_executive_dashboard(pool)
        return dashboard
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed: {str(e)}")
