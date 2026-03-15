"""
dashboard_router.py

Phase 8.0: Dashboard API Router
RESTful endpoints for executive dashboards and analytics

Role-based access:
- Executive: High-level KPIs + critical alerts
- Finance: Budget health, spending trends
- Maintenance: Work order backlog, asset health
- Standard Users: Read-only access to relevant dashboards
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
from datetime import datetime, date
from decimal import Decimal

# Import dashboard core functions
import dashboard_core
from dashboard_core import (
    get_executive_summary,
    get_budget_vs_spending,
    get_maintenance_backlog,
    get_asset_health_overview,
    get_project_performance,
    get_executive_dashboard,
    get_finance_dashboard,
    get_maintenance_dashboard,
    refresh_all_dashboards,
    refresh_dashboard
)

# Import DB and auth utilities
from db import get_pool
from routers.admin_router import get_current_user_from_token

router = APIRouter()


# ============================================================================
# PYDANTIC MODELS
# ============================================================================

class DashboardRefreshRequest(BaseModel):
    dashboard_name: Optional[str] = Field(None, description="Specific dashboard to refresh (executive/budget/maintenance/assets/projects), or None for all")


class DashboardFilterRequest(BaseModel):
    budget_type: Optional[str] = Field(None, description="project/department/activity/program")
    budget_year: Optional[int] = Field(None, description="Budget year")
    risk_level: Optional[str] = Field(None, description="critical/high/medium/low")
    spending_health: Optional[str] = Field(None, description="overspending/warning/on_track/underutilized")
    entity_type: Optional[str] = Field(None, description="project/department/activity")
    entity_id: Optional[int] = Field(None, description="Entity ID")


class MaintenanceFilterRequest(BaseModel):
    backlog_category: Optional[str] = Field(None, description="critical_overdue/overdue/due_soon/upcoming/scheduled")
    risk_level: Optional[str] = Field(None, description="critical/high/medium/low")
    priority: Optional[str] = Field(None, description="emergency/urgent/high/normal/low")
    asset_type: Optional[str] = Field(None, description="Asset type")
    location_id: Optional[int] = Field(None, description="Location ID")
    min_criticality_score: Optional[int] = Field(None, description="Minimum criticality score (0-100)")


class AssetFilterRequest(BaseModel):
    health_category: Optional[str] = Field(None, description="excellent/good/fair/poor/critical")
    risk_level: Optional[str] = Field(None, description="critical/high/medium/low")
    asset_type: Optional[str] = Field(None, description="Asset type")
    category: Optional[str] = Field(None, description="Asset category")
    location_id: Optional[int] = Field(None, description="Location ID")
    min_health_score: Optional[int] = Field(None, description="Minimum health score (0-100)")
    max_health_score: Optional[int] = Field(None, description="Maximum health score (0-100)")


class ProjectFilterRequest(BaseModel):
    project_health: Optional[str] = Field(None, description="critical/warning/healthy/underperforming")
    project_id: Optional[int] = Field(None, description="Project ID")
    min_budget: Optional[float] = Field(None, description="Minimum budget amount")
    min_consumption_pct: Optional[float] = Field(None, description="Minimum consumption percentage")


# ============================================================================
# ACCESS CONTROL
# ============================================================================

def require_any_role(user):
    """All authenticated users can access dashboards (read-only)."""
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    return user


def require_executive_role(user):
    """Executive-level access (ADMIN role)."""
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    user_roles = user.get('roles', [])
    if 'ADMIN' not in user_roles:
        raise HTTPException(status_code=403, detail="Executive/Admin access required")
    
    return user


def require_finance_role(user):
    """Finance access (FINANCE or ADMIN role)."""
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    user_roles = user.get('roles', [])
    if 'FINANCE' not in user_roles and 'ADMIN' not in user_roles:
        raise HTTPException(status_code=403, detail="Finance access required")
    
    return user


def require_maintenance_role(user):
    """Maintenance access (MAINTENANCE or ADMIN role)."""
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    user_roles = user.get('roles', [])
    if 'MAINTENANCE' not in user_roles and 'ADMIN' not in user_roles:
        raise HTTPException(status_code=403, detail="Maintenance access required")
    
    return user


# ============================================================================
# REFRESH ENDPOINTS
# ============================================================================

@router.post("/dashboards/refresh")
async def refresh_dashboards_endpoint(
    request: DashboardRefreshRequest,
    user: dict = Depends(get_current_user_from_token)
):
    """
    Refresh materialized views for dashboards.
    Admin only - refreshing views can take time.
    """
    require_executive_role(user)
    
    pool = await get_pool()
    
    try:
        if request.dashboard_name:
            # Refresh specific dashboard
            refresh_time = await refresh_dashboard(pool, request.dashboard_name)
            return {
                "status": "success",
                "dashboard": request.dashboard_name,
                "refreshed_at": refresh_time.isoformat()
            }
        else:
            # Refresh all dashboards
            refresh_times = await refresh_all_dashboards(pool)
            return {
                "status": "success",
                "dashboards_refreshed": len(refresh_times),
                "refresh_times": {k: v.isoformat() for k, v in refresh_times.items()}
            }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Refresh failed: {str(e)}")


# ============================================================================
# EXECUTIVE DASHBOARD
# ============================================================================

@router.get("/dashboards/executive")
async def get_executive_dashboard_endpoint(
    user: dict = Depends(get_current_user_from_token)
):
    """
    Executive dashboard: High-level KPIs + critical alerts.
    
    Includes:
    - Top-level metrics (budget, assets, work orders, employees)
    - Critical alerts (budgets at risk, overdue maintenance, critical assets, failing projects)
    
    Access: ADMIN role required
    """
    require_executive_role(user)
    
    pool = await get_pool()
    
    try:
        dashboard = await get_executive_dashboard(pool)
        return dashboard
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch executive dashboard: {str(e)}")


@router.get("/dashboards/executive/summary")
async def get_executive_summary_endpoint(
    user: dict = Depends(get_current_user_from_token)
):
    """
    Get executive summary KPIs only (no drill-down data).
    
    Access: All authenticated users
    """
    require_any_role(user)
    
    pool = await get_pool()
    
    try:
        summary = await get_executive_summary(pool)
        return summary
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch executive summary: {str(e)}")


# ============================================================================
# FINANCE DASHBOARD
# ============================================================================

@router.get("/dashboards/finance")
async def get_finance_dashboard_endpoint(
    entity_type: Optional[str] = Query(None, description="Filter by entity type (project/department/activity)"),
    entity_id: Optional[int] = Query(None, description="Filter by entity ID"),
    user: dict = Depends(get_current_user_from_token)
):
    """
    Finance dashboard: Budget health, spending trends, overspending alerts.
    
    Includes:
    - Budget overview (overspending, warning, on-track, underutilized)
    - Detailed budget list by category
    
    Access: FINANCE or ADMIN role required
    """
    require_finance_role(user)
    
    pool = await get_pool()
    
    entity_filter = {}
    if entity_type:
        entity_filter['entity_type'] = entity_type
    if entity_id:
        entity_filter['entity_id'] = entity_id
    
    try:
        dashboard = await get_finance_dashboard(pool, entity_filter if entity_filter else None)
        return dashboard
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch finance dashboard: {str(e)}")


@router.post("/dashboards/finance/budget-analysis")
async def get_budget_analysis_endpoint(
    filters: DashboardFilterRequest,
    user: dict = Depends(get_current_user_from_token)
):
    """
    Get detailed budget vs spending analysis with filters.
    
    Access: All authenticated users
    """
    require_any_role(user)
    
    pool = await get_pool()
    
    try:
        filter_dict = {k: v for k, v in filters.dict().items() if v is not None}
        budgets = await get_budget_vs_spending(pool, filter_dict if filter_dict else None)
        return {
            "count": len(budgets),
            "budgets": budgets
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch budget analysis: {str(e)}")


# ============================================================================
# MAINTENANCE DASHBOARD
# ============================================================================

@router.get("/dashboards/maintenance")
async def get_maintenance_dashboard_endpoint(
    location_id: Optional[int] = Query(None, description="Filter by location ID"),
    user: dict = Depends(get_current_user_from_token)
):
    """
    Maintenance dashboard: Work order backlog, asset health, maintenance priorities.
    
    Includes:
    - Backlog summary (critical overdue, overdue, due soon)
    - Asset health breakdown
    - Prioritized work order list
    
    Access: MAINTENANCE or ADMIN role required
    """
    require_maintenance_role(user)
    
    pool = await get_pool()
    
    try:
        dashboard = await get_maintenance_dashboard(pool, location_id)
        return dashboard
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch maintenance dashboard: {str(e)}")


@router.post("/dashboards/maintenance/backlog")
async def get_maintenance_backlog_endpoint(
    filters: MaintenanceFilterRequest,
    user: dict = Depends(get_current_user_from_token)
):
    """
    Get maintenance backlog with filters.
    
    Access: All authenticated users
    """
    require_any_role(user)
    
    pool = await get_pool()
    
    try:
        filter_dict = {k: v for k, v in filters.dict().items() if v is not None}
        backlog = await get_maintenance_backlog(pool, filter_dict if filter_dict else None)
        return {
            "count": len(backlog),
            "work_orders": backlog
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch maintenance backlog: {str(e)}")


# ============================================================================
# ASSET DASHBOARD
# ============================================================================

@router.post("/dashboards/assets/health-overview")
async def get_asset_health_overview_endpoint(
    filters: AssetFilterRequest,
    user: dict = Depends(get_current_user_from_token)
):
    """
    Get asset health overview with filters.
    
    Access: All authenticated users
    """
    require_any_role(user)
    
    pool = await get_pool()
    
    try:
        filter_dict = {k: v for k, v in filters.dict().items() if v is not None}
        assets = await get_asset_health_overview(pool, filter_dict if filter_dict else None)
        return {
            "count": len(assets),
            "assets": assets
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch asset health overview: {str(e)}")


# ============================================================================
# PROJECT DASHBOARD
# ============================================================================

@router.post("/dashboards/projects/performance")
async def get_project_performance_endpoint(
    filters: ProjectFilterRequest,
    user: dict = Depends(get_current_user_from_token)
):
    """
    Get project performance metrics with filters.
    
    Access: All authenticated users
    """
    require_any_role(user)
    
    pool = await get_pool()
    
    try:
        filter_dict = {k: v for k, v in filters.dict().items() if v is not None}
        projects = await get_project_performance(pool, filter_dict if filter_dict else None)
        return {
            "count": len(projects),
            "projects": projects
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch project performance: {str(e)}")


# ============================================================================
# DRILL-DOWN ENDPOINTS
# ============================================================================

@router.get("/dashboards/budget/{budget_id}/detail")
async def get_budget_detail_endpoint(
    budget_id: int,
    user: dict = Depends(get_current_user_from_token)
):
    """
    Get detailed view of a specific budget.
    
    Access: All authenticated users
    """
    require_any_role(user)
    
    pool = await get_pool()
    
    try:
        budgets = await get_budget_vs_spending(pool, {'entity_id': budget_id})
        if not budgets:
            raise HTTPException(status_code=404, detail="Budget not found")
        
        return budgets[0]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch budget detail: {str(e)}")


@router.get("/dashboards/asset/{asset_id}/detail")
async def get_asset_detail_endpoint(
    asset_id: int,
    user: dict = Depends(get_current_user_from_token)
):
    """
    Get detailed view of a specific asset.
    
    Access: All authenticated users
    """
    require_any_role(user)
    
    pool = await get_pool()
    
    try:
        # Get asset from materialized view
        async with pool.acquire() as conn:
            asset = await conn.fetchrow("""
                SELECT * FROM mv_asset_health_overview
                WHERE asset_id = $1
            """, asset_id)
            
            if not asset:
                raise HTTPException(status_code=404, detail="Asset not found")
            
            # Get work orders for this asset
            work_orders = await conn.fetch("""
                SELECT * FROM mv_maintenance_backlog
                WHERE asset_id = $1
                ORDER BY criticality_score DESC
            """, asset_id)
            
            return {
                "asset": dict(asset),
                "pending_work_orders": [dict(wo) for wo in work_orders]
            }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch asset detail: {str(e)}")


@router.get("/dashboards/project/{project_id}/detail")
async def get_project_detail_endpoint(
    project_id: int,
    user: dict = Depends(get_current_user_from_token)
):
    """
    Get detailed view of a specific project.
    
    Access: All authenticated users
    """
    require_any_role(user)
    
    pool = await get_pool()
    
    try:
        # Get project from materialized view
        async with pool.acquire() as conn:
            project = await conn.fetchrow("""
                SELECT * FROM mv_project_performance
                WHERE project_id = $1
            """, project_id)
            
            if not project:
                raise HTTPException(status_code=404, detail="Project not found")
            
            return dict(project)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch project detail: {str(e)}")


# ============================================================================
# AGGREGATION ENDPOINTS
# ============================================================================

@router.get("/dashboards/aggregations/by-location")
async def get_aggregations_by_location_endpoint(
    user: dict = Depends(get_current_user_from_token)
):
    """
    Get aggregated metrics by location.
    Useful for geographic distribution analysis.
    
    Access: All authenticated users
    """
    require_any_role(user)
    
    pool = await get_pool()
    
    try:
        async with pool.acquire() as conn:
            rows = await conn.fetch("""
                WITH location_agg AS (
                    SELECT 
                        a.location_id,
                        l.location_name,
                        l.location_type,
                        COUNT(DISTINCT a.id) as asset_count,
                        ROUND(AVG(a.health_score), 2) as avg_health_score,
                        COUNT(DISTINCT wo.id) as work_order_count,
                        COUNT(DISTINCT wo.id) FILTER (WHERE wo.status IN ('pending', 'in_progress')) as active_work_orders,
                        COUNT(DISTINCT wo.id) FILTER (WHERE wo.scheduled_date < CURRENT_DATE AND wo.status NOT IN ('completed', 'cancelled')) as overdue_work_orders
                    FROM operations_core.assets a
                    LEFT JOIN gis_core.locations l ON a.location_id = l.id
                    LEFT JOIN operations_core.work_orders wo ON a.id = wo.asset_id
                    WHERE a.location_id IS NOT NULL
                      AND a.status != 'decommissioned'
                    GROUP BY a.location_id, l.location_name, l.location_type
                )
                SELECT * FROM location_agg
                ORDER BY asset_count DESC;
            """)
            
            return {
                "count": len(rows),
                "locations": [dict(row) for row in rows]
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch location aggregations: {str(e)}")


@router.get("/dashboards/aggregations/by-asset-type")
async def get_aggregations_by_asset_type_endpoint(
    user: dict = Depends(get_current_user_from_token)
):
    """
    Get aggregated metrics by asset type.
    
    Access: All authenticated users
    """
    require_any_role(user)
    
    pool = await get_pool()
    
    try:
        async with pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT 
                    a.asset_type,
                    COUNT(*) as asset_count,
                    ROUND(AVG(a.health_score), 2) as avg_health_score,
                    COUNT(*) FILTER (WHERE a.health_score < 50) as critical_count,
                    COUNT(*) FILTER (WHERE a.status = 'operational') as operational_count,
                    SUM(a.acquisition_cost) as total_acquisition_cost
                FROM operations_core.assets a
                WHERE a.status != 'decommissioned'
                GROUP BY a.asset_type
                ORDER BY asset_count DESC;
            """)
            
            return {
                "count": len(rows),
                "asset_types": [dict(row) for row in rows]
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch asset type aggregations: {str(e)}")


# ============================================================================
# TREND ENDPOINTS
# ============================================================================

@router.get("/dashboards/trends/budget-consumption")
async def get_budget_consumption_trends_endpoint(
    budget_id: Optional[int] = Query(None, description="Specific budget ID, or None for all"),
    months: int = Query(12, description="Number of months to retrieve"),
    user: dict = Depends(get_current_user_from_token)
):
    """
    Get budget consumption trends over time.
    
    Access: FINANCE or ADMIN role required
    """
    require_finance_role(user)
    
    pool = await get_pool()
    
    try:
        async with pool.acquire() as conn:
            if budget_id:
                # Single budget trend
                rows = await conn.fetch("""
                    SELECT 
                        DATE_TRUNC('month', bc.consumption_date) as month,
                        SUM(bc.amount) as monthly_consumption
                    FROM finance_core.budget_consumption bc
                    WHERE bc.budget_id = $1
                      AND bc.consumption_date >= CURRENT_DATE - INTERVAL '1 month' * $2
                    GROUP BY DATE_TRUNC('month', bc.consumption_date)
                    ORDER BY month ASC;
                """, budget_id, months)
            else:
                # All budgets aggregated
                rows = await conn.fetch("""
                    SELECT 
                        DATE_TRUNC('month', bc.consumption_date) as month,
                        SUM(bc.amount) as monthly_consumption,
                        COUNT(DISTINCT bc.budget_id) as budget_count
                    FROM finance_core.budget_consumption bc
                    WHERE bc.consumption_date >= CURRENT_DATE - INTERVAL '1 month' * $1
                    GROUP BY DATE_TRUNC('month', bc.consumption_date)
                    ORDER BY month ASC;
                """, months)
            
            return {
                "budget_id": budget_id,
                "months": months,
                "trend": [dict(row) for row in rows]
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch budget trends: {str(e)}")


@router.get("/dashboards/trends/maintenance-workload")
async def get_maintenance_workload_trends_endpoint(
    months: int = Query(12, description="Number of months to retrieve"),
    user: dict = Depends(get_current_user_from_token)
):
    """
    Get maintenance workload trends over time.
    
    Access: MAINTENANCE or ADMIN role required
    """
    require_maintenance_role(user)
    
    pool = await get_pool()
    
    try:
        async with pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT 
                    DATE_TRUNC('month', wo.created_at) as month,
                    COUNT(*) as work_orders_created,
                    COUNT(*) FILTER (WHERE wo.status = 'completed') as work_orders_completed,
                    COUNT(*) FILTER (WHERE wo.work_type = 'preventive') as preventive_count,
                    COUNT(*) FILTER (WHERE wo.work_type = 'corrective') as corrective_count,
                    COALESCE(AVG(wo.actual_cost), 0) as avg_cost
                FROM operations_core.work_orders wo
                WHERE wo.created_at >= CURRENT_DATE - INTERVAL '1 month' * $1
                GROUP BY DATE_TRUNC('month', wo.created_at)
                ORDER BY month ASC;
            """, months)
            
            return {
                "months": months,
                "trend": [dict(row) for row in rows]
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch maintenance trends: {str(e)}")
