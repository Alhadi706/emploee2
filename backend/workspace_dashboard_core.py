"""
workspace_dashboard_core.py

UNIFIED DASHBOARD DATA LAYER
Uses ONLY workspace schema (projects, employees, assets)
Replaces dashboard_core.py multi-schema approach

Purpose: Provide dashboard data from the SAME schema used by AI Assistant
"""

import asyncpg
from typing import Dict, List, Optional
from datetime import date, datetime, timedelta
from decimal import Decimal
import logging

logger = logging.getLogger(__name__)


# ============================================================================
# EXECUTIVE SUMMARY
# ============================================================================

async def get_executive_summary(pool: asyncpg.Pool) -> Dict:
    """
    Executive summary from workspace schema only.
    
    Returns:
    - Total projects, assets, employees
    - Status breakdowns
    - Quick KPIs
    """
    async with pool.acquire() as conn:
        # Projects
        total_projects = await conn.fetchval(
            "SELECT COUNT(*) FROM workspace.projects"
        ) or 0
        
        active_projects = await conn.fetchval(
            "SELECT COUNT(*) FROM workspace.projects WHERE status = 'active'"
        ) or 0
        
        completed_projects = await conn.fetchval(
            "SELECT COUNT(*) FROM workspace.projects WHERE status = 'completed'"
        ) or 0
        
        # Assets
        total_assets = await conn.fetchval(
            "SELECT COUNT(*) FROM workspace.assets"
        ) or 0
        
        operational_assets = await conn.fetchval(
            "SELECT COUNT(*) FROM workspace.assets WHERE status = 'operational'"
        ) or 0
        
        critical_assets = await conn.fetchval(
            "SELECT COUNT(*) FROM workspace.assets WHERE condition = 'critical'"
        ) or 0
        
        # Employees
        total_employees = await conn.fetchval(
            "SELECT COUNT(*) FROM workspace.employees"
        ) or 0
        
        active_employees = await conn.fetchval(
            "SELECT COUNT(*) FROM workspace.employees WHERE status = 'active'"
        ) or 0
        
        return {
            "projects": {
                "total": total_projects,
                "active": active_projects,
                "completed": completed_projects,
                "completion_rate": round(completed_projects / max(1, total_projects) * 100, 2)
            },
            "assets": {
                "total": total_assets,
                "operational": operational_assets,
                "critical": critical_assets,
                "availability_pct": round(operational_assets / max(1, total_assets) * 100, 2)
            },
            "employees": {
                "total": total_employees,
                "active": active_employees,
                "departments": 0  # Will be computed if departments table exists
            },
            "last_updated": datetime.now().isoformat()
        }


# ============================================================================
# PROJECTS DASHBOARD
# ============================================================================

async def get_project_performance(pool: asyncpg.Pool) -> Dict:
    """
    Project performance metrics from workspace.projects
    """
    async with pool.acquire() as conn:
        # Get all projects with details
        projects = await conn.fetch("""
            SELECT 
                id,
                project_name,
                status,
                priority,
                start_date,
                end_date,
                budget,
                progress,
                created_at
            FROM workspace.projects
            ORDER BY created_at DESC
            LIMIT 100
        """)
        
        # Convert to dict
        projects_list = []
        for p in projects:
            projects_list.append({
                "id": p['id'],
                "name": p['project_name'],
                "status": p['status'],
                "priority": p['priority'],
                "start_date": p['start_date'].isoformat() if p['start_date'] else None,
                "end_date": p['end_date'].isoformat() if p['end_date'] else None,
                "budget": float(p['budget']) if p['budget'] else 0,
                "progress": float(p['progress']) if p['progress'] else 0,
                "created_at": p['created_at'].isoformat() if p['created_at'] else None
            })
        
        # Aggregations
        total_budget = sum(p['budget'] for p in projects_list)
        avg_progress = sum(p['progress'] for p in projects_list) / max(1, len(projects_list))
        
        return {
            "projects": projects_list,
            "summary": {
                "count": len(projects_list),
                "total_budget": total_budget,
                "avg_progress": round(avg_progress, 2)
            }
        }


# ============================================================================
# ASSETS DASHBOARD
# ============================================================================

async def get_asset_health_overview(pool: asyncpg.Pool) -> Dict:
    """
    Asset health overview from workspace.assets
    """
    async with pool.acquire() as conn:
        # Get all assets
        assets = await conn.fetch("""
            SELECT 
                id,
                asset_name,
                asset_type,
                status,
                condition,
                health_score,
                location,
                last_maintenance,
                next_maintenance,
                created_at
            FROM workspace.assets
            ORDER BY health_score ASC
            LIMIT 100
        """)
        
        # Convert to dict
        assets_list = []
        for a in assets:
            assets_list.append({
                "id": a['id'],
                "name": a['asset_name'],
                "type": a['asset_type'],
                "status": a['status'],
                "condition": a['condition'],
                "health_score": float(a['health_score']) if a['health_score'] else 0,
                "location": a['location'],
                "last_maintenance": a['last_maintenance'].isoformat() if a['last_maintenance'] else None,
                "next_maintenance": a['next_maintenance'].isoformat() if a['next_maintenance'] else None,
                "created_at": a['created_at'].isoformat() if a['created_at'] else None
            })
        
        # Health categories
        excellent = len([a for a in assets_list if a['health_score'] >= 90])
        good = len([a for a in assets_list if 70 <= a['health_score'] < 90])
        fair = len([a for a in assets_list if 50 <= a['health_score'] < 70])
        poor = len([a for a in assets_list if 30 <= a['health_score'] < 50])
        critical = len([a for a in assets_list if a['health_score'] < 30])
        
        avg_health = sum(a['health_score'] for a in assets_list) / max(1, len(assets_list))
        
        return {
            "assets": assets_list,
            "summary": {
                "count": len(assets_list),
                "avg_health_score": round(avg_health, 2),
                "health_categories": {
                    "excellent": excellent,
                    "good": good,
                    "fair": fair,
                    "poor": poor,
                    "critical": critical
                }
            }
        }


# ============================================================================
# EMPLOYEES DASHBOARD
# ============================================================================

async def get_employee_overview(pool: asyncpg.Pool) -> Dict:
    """
    Employee overview from workspace.employees
    """
    async with pool.acquire() as conn:
        # Get all employees
        employees = await conn.fetch("""
            SELECT 
                id,
                employee_name,
                position,
                department,
                status,
                hire_date,
                created_at
            FROM workspace.employees
            ORDER BY created_at DESC
            LIMIT 100
        """)
        
        # Convert to dict
        employees_list = []
        for e in employees:
            employees_list.append({
                "id": e['id'],
                "name": e['employee_name'],
                "position": e['position'],
                "department": e['department'],
                "status": e['status'],
                "hire_date": e['hire_date'].isoformat() if e['hire_date'] else None,
                "created_at": e['created_at'].isoformat() if e['created_at'] else None
            })
        
        # Department breakdown
        departments = {}
        for emp in employees_list:
            dept = emp['department'] or 'Unknown'
            departments[dept] = departments.get(dept, 0) + 1
        
        return {
            "employees": employees_list,
            "summary": {
                "count": len(employees_list),
                "departments": departments,
                "active": len([e for e in employees_list if e['status'] == 'active'])
            }
        }


# ============================================================================
# MAINTENANCE BACKLOG (from assets)
# ============================================================================

async def get_maintenance_backlog(pool: asyncpg.Pool) -> Dict:
    """
    Maintenance backlog from workspace.assets
    Assets that need maintenance soon or are overdue
    """
    async with pool.acquire() as conn:
        today = datetime.now().date()
        
        # Overdue maintenance
        overdue = await conn.fetch("""
            SELECT 
                id,
                asset_name,
                asset_type,
                condition,
                last_maintenance,
                next_maintenance
            FROM workspace.assets
            WHERE next_maintenance < $1
            ORDER BY next_maintenance ASC
        """, today)
        
        # Due soon (next 30 days)
        due_soon = await conn.fetch("""
            SELECT 
                id,
                asset_name,
                asset_type,
                condition,
                last_maintenance,
                next_maintenance
            FROM workspace.assets
            WHERE next_maintenance >= $1 
            AND next_maintenance <= $2
            ORDER BY next_maintenance ASC
        """, today, today + timedelta(days=30))
        
        overdue_list = [dict(r) for r in overdue]
        due_soon_list = [dict(r) for r in due_soon]
        
        return {
            "overdue": overdue_list,
            "due_soon": due_soon_list,
            "summary": {
                "overdue_count": len(overdue_list),
                "due_soon_count": len(due_soon_list),
                "total_backlog": len(overdue_list) + len(due_soon_list)
            }
        }


# ============================================================================
# BUDGET VS SPENDING (from projects)
# ============================================================================

async def get_budget_vs_spending(pool: asyncpg.Pool) -> Dict:
    """
    Budget vs spending from workspace.projects
    """
    async with pool.acquire() as conn:
        # Get projects with budget info
        projects = await conn.fetch("""
            SELECT 
                id,
                project_name,
                budget,
                progress,
                status
            FROM workspace.projects
            WHERE budget IS NOT NULL
            AND budget > 0
            ORDER BY budget DESC
        """)
        
        budget_data = []
        for p in projects:
            # Estimate spending from progress
            estimated_spending = float(p['budget']) * float(p['progress'] or 0) / 100.0
            
            budget_data.append({
                "project_id": p['id'],
                "project_name": p['project_name'],
                "budget": float(p['budget']),
                "estimated_spending": estimated_spending,
                "remaining": float(p['budget']) - estimated_spending,
                "progress": float(p['progress'] or 0),
                "status": p['status']
            })
        
        total_budget = sum(p['budget'] for p in budget_data)
        total_spending = sum(p['estimated_spending'] for p in budget_data)
        
        return {
            "projects": budget_data,
            "summary": {
                "count": len(budget_data),
                "total_budget": total_budget,
                "total_spending": total_spending,
                "remaining": total_budget - total_spending,
                "consumption_pct": round(total_spending / max(1, total_budget) * 100, 2)
            }
        }


# ============================================================================
# UNIFIED DASHBOARD (ALL DATA)
# ============================================================================

async def get_executive_dashboard(pool: asyncpg.Pool) -> Dict:
    """
    Complete executive dashboard from workspace schema
    """
    return {
        "summary": await get_executive_summary(pool),
        "projects": await get_project_performance(pool),
        "assets": await get_asset_health_overview(pool),
        "employees": await get_employee_overview(pool),
        "maintenance": await get_maintenance_backlog(pool),
        "budget": await get_budget_vs_spending(pool)
    }


async def get_finance_dashboard(pool: asyncpg.Pool) -> Dict:
    """Finance dashboard (budget-focused)"""
    return {
        "budget": await get_budget_vs_spending(pool),
        "projects": await get_project_performance(pool)
    }


async def get_maintenance_dashboard(pool: asyncpg.Pool) -> Dict:
    """Maintenance dashboard (assets-focused)"""
    return {
        "backlog": await get_maintenance_backlog(pool),
        "assets": await get_asset_health_overview(pool)
    }


# ============================================================================
# REFRESH FUNCTIONS (NOOP - no materialized views)
# ============================================================================

async def refresh_dashboard(pool: asyncpg.Pool, dashboard_name: str) -> datetime:
    """No-op: We query live data, no materialized views"""
    logger.info(f"ℹ️ No refresh needed for {dashboard_name} (live data)")
    return datetime.now()


async def refresh_all_dashboards(pool: asyncpg.Pool) -> Dict[str, datetime]:
    """No-op: We query live data, no materialized views"""
    logger.info("ℹ️ No refresh needed (live data)")
    return {
        "executive": datetime.now(),
        "finance": datetime.now(),
        "maintenance": datetime.now()
    }
