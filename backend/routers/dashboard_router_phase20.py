"""
════════════════════════════════════════════════════════════════════════
PHASE 20: UNIFIED DASHBOARD ROUTER
════════════════════════════════════════════════════════════════════════
Purpose: Role-based dashboard endpoints (Executive + Ministry + National)
Principle: Same Data → Different Aggregations → Different Permissions
Date: February 27, 2026
════════════════════════════════════════════════════════════════════════
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional, List, Dict, Any
import asyncpg
from datetime import datetime, date, timedelta

router = APIRouter(prefix="/dashboards", tags=["Dashboards - Phase 20"])


# ════════════════════════════════════════════════════════════════════
# DEPENDENCIES
# ════════════════════════════════════════════════════════════════════

async def get_db_pool():
    """Get database connection pool (implement based on your setup)"""
    # TODO: Replace with your actual database pool
    pass


async def get_current_user():
    """Get current authenticated user (implement based on your auth)"""
    # TODO: Replace with your actual auth system
    # Should return: {"id": int, "username": str, "org_id": int}
    pass


# ════════════════════════════════════════════════════════════════════
# EXECUTIVE DASHBOARD ENDPOINTS (Phase 20A)
# ════════════════════════════════════════════════════════════════════

@router.get("/executive/health", summary="Executive Dashboard - Health Scores")
async def get_executive_health(
    pool: asyncpg.Pool = Depends(get_db_pool),
    current_user: dict = Depends(get_current_user)
):
    """
    **Executive Dashboard - My Organization Health (Phase 20A)**
    
    Returns:
    - 3 core KPIs (Operational, Financial, Risk)
    - Overall health & status color
    - 7-day trends (up/down/stable)
    - Top 5 actions required today
    
    Access: Executive role only (own organization)
    
    Example Response:
    ```json
    {
        "dashboard_type": "executive",
        "organization": {
            "id": 5,
            "name": "Municipality of Al-Khobar",
            "entity_type": "municipality"
        },
        "health_scores": {
            "operational": {
                "current": 87.0,
                "previous_week": 85.0,
                "trend": "up",
                "status": "green"
            },
            "financial": {
                "current": 76.0,
                "previous_week": 78.0,
                "trend": "down",
                "status": "yellow"
            },
            "risk": {
                "current": 85.0,
                "previous_week": 80.0,
                "trend": "up",
                "status": "green"
            }
        },
        "overall": {
            "health": 82.7,
            "status": "green"
        },
        "top_actions": [
            {
                "type": "environmental_alert",
                "title": "Fire District 7",
                "priority": "Tier 1",
                "date": "2026-02-27"
            }
        ]
    }
    ```
    """
    
    # Verify user has executive role
    user_scope = await pool.fetchrow("""
        SELECT dashboard_type, org_ids, can_edit
        FROM get_user_dashboard_scope($1)
    """, current_user['id'])
    
    if not user_scope or user_scope['dashboard_type'] != 'executive':
        raise HTTPException(
            status_code=403,
            detail="Access denied: Executive role required"
        )
    
    org_id = user_scope['org_ids'][0]  # Executive = single org
    
    # Get health scores
    health = await pool.fetchrow("""
        SELECT 
            org_id,
            org_name,
            entity_type,
            operational_health,
            financial_health,
            risk_exposure,
            overall_health,
            overall_status,
            operational_health_7d_ago,
            financial_health_7d_ago,
            risk_exposure_7d_ago,
            operational_trend,
            last_updated
        FROM mv_organization_health_scores
        WHERE org_id = $1
    """, org_id)
    
    if not health:
        raise HTTPException(status_code=404, detail="Organization not found")
    
    # Get top 5 actions (Tier 1/2 alerts + budget issues + SLA breaches)
    actions = await pool.fetch("""
        WITH top_alerts AS (
            SELECT 
                'environmental_alert' as action_type,
                detection_category as title,
                'Tier ' || priority_tier::TEXT as priority,
                detection_date,
                1 as sort_order
            FROM intelligence_execution_log
            WHERE org_id = $1 
              AND resolved = false 
              AND priority_tier IN (1, 2)
            ORDER BY priority_tier, detection_date
            LIMIT 3
        ),
        budget_issues AS (
            SELECT 
                'budget_issue' as action_type,
                'Budget ' || budget_status as title,
                'High' as priority,
                CURRENT_DATE as detection_date,
                2 as sort_order
            FROM mv_budget_execution_comparison
            WHERE org_id = $1 
              AND budget_status IN ('critical_overspending', 'high_risk')
            LIMIT 2
        )
        SELECT action_type, title, priority, detection_date
        FROM (
            SELECT * FROM top_alerts
            UNION ALL
            SELECT * FROM budget_issues
        ) combined
        ORDER BY sort_order, detection_date DESC
        LIMIT 5
    """, org_id)
    
    return {
        "dashboard_type": "executive",
        "organization": {
            "id": health['org_id'],
            "name": health['org_name'],
            "entity_type": health['entity_type'],
        },
        "health_scores": {
            "operational": {
                "current": float(health['operational_health']),
                "previous_week": float(health['operational_health_7d_ago']),
                "trend": health['operational_trend'],
                "status": get_health_color(health['operational_health'], 'operational'),
            },
            "financial": {
                "current": float(health['financial_health']),
                "previous_week": float(health['financial_health_7d_ago']),
                "status": get_health_color(health['financial_health'], 'financial'),
            },
            "risk": {
                "current": float(health['risk_exposure']),
                "previous_week": float(health['risk_exposure_7d_ago']),
                "status": get_health_color(health['risk_exposure'], 'risk'),
            },
        },
        "overall": {
            "health": float(health['overall_health']),
            "status": health['overall_status'],
        },
        "top_actions": [
            {
                "type": row['action_type'],
                "title": row['title'],
                "priority": row['priority'],
                "date": row['detection_date'].isoformat(),
            }
            for row in actions
        ],
        "last_updated": health['last_updated'].isoformat(),
    }


@router.get("/executive/briefing", summary="Executive Daily Briefing")
async def get_executive_daily_briefing(
    pool: asyncpg.Pool = Depends(get_db_pool),
    current_user: dict = Depends(get_current_user),
    briefing_date: Optional[date] = Query(None, description="Briefing date (default: today)")
):
    """
    **Executive Daily Briefing (Phase 20A-3)**
    
    Returns one-page daily briefing:
    - Health snapshot
    - Yesterday summary (resolved + new issues)
    - Top 3 risks
    - Actions required today
    - Critical alert (if Tier 1 active)
    
    Access: Executive role only
    """
    
    user_scope = await pool.fetchrow("""
        SELECT dashboard_type, org_ids
        FROM get_user_dashboard_scope($1)
    """, current_user['id'])
    
    if not user_scope or user_scope['dashboard_type'] != 'executive':
        raise HTTPException(status_code=403, detail="Executive role required")
    
    org_id = user_scope['org_ids'][0]
    target_date = briefing_date or date.today()
    
    # Get health scores
    health = await pool.fetchrow("""
        SELECT operational_health, financial_health, risk_exposure, overall_health, overall_status
        FROM mv_organization_health_scores
        WHERE org_id = $1
    """, org_id)
    
    # Yesterday summary
    yesterday_summary = await pool.fetchrow("""
        SELECT 
            COUNT(*) FILTER (WHERE status = 'completed' AND actual_completion_date = $2) as resolved_count,
            COUNT(*) FILTER (WHERE created_at::date = $2 AND status != 'completed') as new_issues_count
        FROM operations_core.work_orders
        WHERE org_id = $1
    """, org_id, target_date - timedelta(days=1))
    
    # Top 3 risks
    top_risks = await pool.fetch("""
        SELECT 
            detection_category as risk_type,
            description as issue,
            priority_tier,
            detection_date
        FROM intelligence_execution_log
        WHERE org_id = $1 
          AND resolved = false
        ORDER BY priority_tier, detection_date DESC
        LIMIT 3
    """, org_id)
    
    # Critical alert (Tier 1)
    critical_alert = await pool.fetchrow("""
        SELECT 
            detection_category,
            description,
            detection_location,
            detection_date
        FROM intelligence_execution_log
        WHERE org_id = $1 
          AND resolved = false 
          AND priority_tier = 1
        ORDER BY detection_date DESC
        LIMIT 1
    """, org_id)
    
    return {
        "briefing_date": target_date.isoformat(),
        "recipient": current_user.get('username', 'Executive'),
        "organization_id": org_id,
        "health_snapshot": {
            "operational": float(health['operational_health']),
            "financial": float(health['financial_health']),
            "risk": float(health['risk_exposure']),
            "overall_status": health['overall_status'],
        },
        "yesterday_summary": {
            "resolved": yesterday_summary['resolved_count'],
            "new_issues": yesterday_summary['new_issues_count'],
        },
        "top_3_risks": [
            {
                "risk_type": row['risk_type'],
                "issue": row['issue'],
                "tier": row['priority_tier'],
                "date": row['detection_date'].isoformat(),
            }
            for row in top_risks
        ],
        "critical_alert": {
            "active": critical_alert is not None,
            "category": critical_alert['detection_category'] if critical_alert else None,
            "description": critical_alert['description'] if critical_alert else None,
            "location": critical_alert['detection_location'] if critical_alert else None,
        } if critical_alert else None,
    }


# ════════════════════════════════════════════════════════════════════
# MINISTRY DASHBOARD ENDPOINTS (Phase 20B)
# ════════════════════════════════════════════════════════════════════

@router.get("/ministry/overview", summary="Ministry Dashboard - Comparative Overview")
async def get_ministry_overview(
    pool: asyncpg.Pool = Depends(get_db_pool),
    current_user: dict = Depends(get_current_user)
):
    """
    **Ministry Dashboard - Comparative Overview (Phase 20B)**
    
    Returns:
    - Sector summary (healthy/warning/critical counts)
    - Entity rankings (best to worst)
    - Critical entities requiring intervention
    - Ministry-wide average health
    
    Access: Ministry or National role
    
    Example Response:
    ```json
    {
        "dashboard_type": "ministry",
        "ministry": {
            "id": 1,
            "name": "Ministry of Municipal Affairs"
        },
        "summary": {
            "total_entities": 12,
            "healthy": 7,
            "warning": 3,
            "critical": 2,
            "avg_health": 78.5,
            "health_distribution": {
                "healthy_percent": 58.3,
                "warning_percent": 25.0,
                "critical_percent": 16.7
            }
        },
        "rankings": [
            {
                "rank": 1,
                "org_id": 10,
                "org_name": "Municipality D",
                "health": {
                    "operational": 94.0,
                    "financial": 92.0,
                    "risk": 87.0,
                    "overall": 91.0,
                    "status": "green"
                },
                "performance_category": "top_performer"
            }
        ],
        "critical_entities": [
            {
                "org_id": 5,
                "org_name": "Municipality A",
                "health": 48.0,
                "intervention": "critical_immediate",
                "issues": {
                    "tier1_alerts": 2,
                    "tier2_alerts": 5,
                    "budget_status": "critical_overspending",
                    "budget_deviation": 70.0
                }
            }
        ]
    }
    ```
    """
    
    # Verify user has ministry/national role
    user_scope = await pool.fetchrow("""
        SELECT dashboard_type, org_ids, can_edit
        FROM get_user_dashboard_scope($1)
    """, current_user['id'])
    
    if not user_scope or user_scope['dashboard_type'] not in ('ministry', 'national'):
        raise HTTPException(
            status_code=403,
            detail="Access denied: Ministry or National role required"
        )
    
    ministry_org_id = user_scope['org_ids'][0]
    
    # Get sector summary
    summary = await pool.fetchrow("""
        SELECT 
            COUNT(*) as total_entities,
            COUNT(*) FILTER (WHERE overall_status = 'green') as healthy_count,
            COUNT(*) FILTER (WHERE overall_status IN ('yellow', 'orange')) as warning_count,
            COUNT(*) FILTER (WHERE overall_status = 'red') as critical_count,
            AVG(overall_health) as avg_health,
            AVG(operational_health) as avg_operational,
            AVG(financial_health) as avg_financial,
            AVG(risk_exposure) as avg_risk
        FROM mv_organization_health_scores
        WHERE parent_org_id = $1
    """, ministry_org_id)
    
    # Get entity rankings
    rankings = await pool.fetch("""
        SELECT 
            org_id,
            org_name,
            entity_type,
            operational_health,
            financial_health,
            risk_exposure,
            overall_health,
            overall_status,
            overall_rank,
            intervention_level,
            performance_category
        FROM mv_ministry_comparative_rankings
        WHERE ministry_id = $1
        ORDER BY overall_rank
    """, ministry_org_id)
    
    # Get critical entities
    critical_entities = await pool.fetch("""
        SELECT 
            mcr.org_id,
            mcr.org_name,
            mcr.overall_health,
            mcr.intervention_level,
            
            COUNT(DISTINCT iel.id) FILTER (WHERE iel.priority_tier = 1) as tier1_alerts,
            COUNT(DISTINCT iel.id) FILTER (WHERE iel.priority_tier = 2) as tier2_alerts,
            
            bec.budget_status,
            bec.deviation_percent
            
        FROM mv_ministry_comparative_rankings mcr
        LEFT JOIN intelligence_execution_log iel 
            ON iel.org_id = mcr.org_id 
            AND iel.resolved = false
        LEFT JOIN mv_budget_execution_comparison bec 
            ON bec.org_id = mcr.org_id
        WHERE mcr.ministry_id = $1
          AND mcr.intervention_level IN ('critical_immediate', 'urgent_support')
        GROUP BY mcr.org_id, mcr.org_name, mcr.overall_health, 
                 mcr.intervention_level, bec.budget_status, bec.deviation_percent
        ORDER BY mcr.overall_health
        LIMIT 5
    """, ministry_org_id)
    
    return {
        "dashboard_type": "ministry",
        "ministry": {
            "id": ministry_org_id,
            "name": await get_org_name(pool, ministry_org_id),
        },
        "summary": {
            "total_entities": summary['total_entities'],
            "healthy": summary['healthy_count'],
            "warning": summary['warning_count'],
            "critical": summary['critical_count'],
            "avg_health": float(summary['avg_health']) if summary['avg_health'] else 0,
            "health_distribution": {
                "healthy_percent": round(summary['healthy_count'] / summary['total_entities'] * 100, 1) 
                    if summary['total_entities'] > 0 else 0,
                "warning_percent": round(summary['warning_count'] / summary['total_entities'] * 100, 1)
                    if summary['total_entities'] > 0 else 0,
                "critical_percent": round(summary['critical_count'] / summary['total_entities'] * 100, 1)
                    if summary['total_entities'] > 0 else 0,
            },
        },
        "rankings": [
            {
                "rank": row['overall_rank'],
                "org_id": row['org_id'],
                "org_name": row['org_name'],
                "entity_type": row['entity_type'],
                "health": {
                    "operational": float(row['operational_health']),
                    "financial": float(row['financial_health']),
                    "risk": float(row['risk_exposure']),
                    "overall": float(row['overall_health']),
                    "status": row['overall_status'],
                },
                "performance_category": row['performance_category'],
            }
            for row in rankings
        ],
        "critical_entities": [
            {
                "org_id": row['org_id'],
                "org_name": row['org_name'],
                "health": float(row['overall_health']),
                "intervention": row['intervention_level'],
                "issues": {
                    "tier1_alerts": row['tier1_alerts'],
                    "tier2_alerts": row['tier2_alerts'],
                    "budget_status": row['budget_status'],
                    "budget_deviation": float(row['deviation_percent']) if row['deviation_percent'] else None,
                },
            }
            for row in critical_entities
        ],
    }


@router.get("/ministry/budget-comparison", summary="Ministry - Budget Comparison")
async def get_ministry_budget_comparison(
    pool: asyncpg.Pool = Depends(get_db_pool),
    current_user: dict = Depends(get_current_user)
):
    """
    **Ministry Dashboard - Budget Execution Comparison (Phase 20B)**
    
    Returns comparative budget execution for all supervised entities.
    
    Access: Ministry or National role
    """
    
    user_scope = await pool.fetchrow("""
        SELECT dashboard_type, org_ids
        FROM get_user_dashboard_scope($1)
    """, current_user['id'])
    
    if not user_scope or user_scope['dashboard_type'] not in ('ministry', 'national'):
        raise HTTPException(status_code=403, detail="Ministry role required")
    
    ministry_org_id = user_scope['org_ids'][0]
    
    entities = await pool.fetch("""
        SELECT 
            org_id,
            org_name,
            total_budget,
            consumed,
            time_elapsed_percent,
            consumed_percent,
            deviation_percent,
            budget_status,
            projected_exhaustion_date,
            risk_rank_in_ministry
        FROM mv_budget_execution_comparison
        WHERE ministry_id = $1
        ORDER BY ABS(deviation_percent) DESC
    """, ministry_org_id)
    
    return {
        "ministry_id": ministry_org_id,
        "entities": [
            {
                "rank": row['risk_rank_in_ministry'],
                "org_id": row['org_id'],
                "org_name": row['org_name'],
                "budget": {
                    "total": float(row['total_budget']),
                    "consumed": float(row['consumed']),
                    "time_elapsed": float(row['time_elapsed_percent']),
                    "consumed_percent": float(row['consumed_percent']),
                    "deviation": float(row['deviation_percent']),
                    "status": row['budget_status'],
                },
                "projected_exhaustion": row['projected_exhaustion_date'].isoformat() 
                    if row['projected_exhaustion_date'] else None,
            }
            for row in entities
        ],
    }


# ════════════════════════════════════════════════════════════════════
# HELPER FUNCTIONS
# ════════════════════════════════════════════════════════════════════

def get_health_color(score: float, kpi_type: str) -> str:
    """
    Determine color status based on KPI score and type.
    
    Returns: 'green', 'yellow', 'orange', or 'red'
    """
    
    if kpi_type == 'operational':
        if score >= 90: return 'green'
        elif score >= 75: return 'yellow'
        elif score >= 60: return 'orange'
        else: return 'red'
    
    elif kpi_type == 'financial':
        if score >= 85: return 'green'
        elif score >= 70: return 'yellow'
        elif score >= 55: return 'orange'
        else: return 'red'
    
    elif kpi_type == 'risk':
        if score >= 80: return 'green'
        elif score >= 60: return 'yellow'
        elif score >= 40: return 'orange'
        else: return 'red'
    
    return 'yellow'


async def get_org_name(pool: asyncpg.Pool, org_id: int) -> str:
    """Get organization name by ID"""
    row = await pool.fetchrow(
        "SELECT name FROM organizations WHERE id = $1", 
        org_id
    )
    return row['name'] if row else "Unknown Organization"


# ════════════════════════════════════════════════════════════════════
# ADMIN ENDPOINTS (Setup & Testing)
# ════════════════════════════════════════════════════════════════════

@router.post("/admin/refresh-views", summary="Refresh Dashboard Views")
async def refresh_dashboard_views(
    pool: asyncpg.Pool = Depends(get_db_pool),
    current_user: dict = Depends(get_current_user)
):
    """
    **Admin: Manually refresh all dashboard materialized views**
    
    Normally runs automatically at 6:00 AM daily via pg_cron.
    Use this endpoint for testing or emergency refresh.
    
    Access: Admin only
    """
    
    # TODO: Add admin permission check
    # if current_user.get('role') != 'admin':
    #     raise HTTPException(403, "Admin access required")
    
    try:
        await pool.execute("SELECT refresh_all_dashboard_views()")
        return {
            "status": "success",
            "message": "Dashboard views refreshed successfully",
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Refresh failed: {str(e)}")


@router.get("/admin/user-scope/{user_id}", summary="Check User Dashboard Scope")
async def check_user_scope(
    user_id: int,
    pool: asyncpg.Pool = Depends(get_db_pool),
    current_user: dict = Depends(get_current_user)
):
    """
    **Admin: Check which dashboard type and org_ids a user can access**
    
    Useful for debugging role-based access.
    """
    
    scope = await pool.fetchrow("""
        SELECT dashboard_type, org_ids, can_edit
        FROM get_user_dashboard_scope($1)
    """, user_id)
    
    if not scope:
        raise HTTPException(404, "User has no dashboard access configured")
    
    return {
        "user_id": user_id,
        "dashboard_type": scope['dashboard_type'],
        "accessible_org_ids": scope['org_ids'],
        "can_edit_data": scope['can_edit'],
    }


# ════════════════════════════════════════════════════════════════════
# ROUTER REGISTRATION
# ════════════════════════════════════════════════════════════════════

"""
To use this router in main.py:

from routers import dashboard_router_phase20

app.include_router(dashboard_router_phase20.router)

Available endpoints:
- GET  /dashboards/executive/health           - Executive health scores
- GET  /dashboards/executive/briefing         - Daily briefing
- GET  /dashboards/ministry/overview          - Ministry comparative overview
- GET  /dashboards/ministry/budget-comparison - Budget comparison
- POST /dashboards/admin/refresh-views        - Manual refresh
- GET  /dashboards/admin/user-scope/{user_id} - Check user access
"""
