"""
=====================================================
EXECUTIVE COMMAND CENTER - REST API ROUTER
=====================================================
Purpose: API endpoints for executive dashboards and
         operational intelligence

Endpoints:
- GET /overview - Executive overview dashboard
- GET /risk-map - Geographic risk visualization
- GET /incidents - Active incidents
- GET /infrastructure-health - Infrastructure breakdown
- GET /priorities - Top priorities
- GET /failing-assets - Assets requiring attention
- POST /snapshot - Generate new snapshot
- GET /alerts - Executive alerts
- POST /alerts - Create executive alert

Created: March 6, 2026
=====================================================
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any
from datetime import datetime
from executive_command_center import get_executive_command_center


router = APIRouter(
    prefix="/api/v1/executive",
    tags=["Executive Command Center"]
)


# ===========================
# PYDANTIC MODELS
# ===========================

class SnapshotRequest(BaseModel):
    """Request model for generating snapshot."""
    tenant_id: str = Field(..., description="Tenant identifier")
    snapshot_period: str = Field("hourly", description="Snapshot period: hourly, daily, weekly, monthly")
    generated_by: str = Field("api_user", description="User generating snapshot")


class AlertRequest(BaseModel):
    """Request model for creating executive alert."""
    tenant_id: str = Field(..., description="Tenant identifier")
    alert_type: str = Field(..., description="Alert type")
    alert_category: str = Field(..., description="Category: operational, financial, safety, compliance")
    severity: str = Field(..., description="Severity: critical, high, medium, low")
    alert_title: str = Field(..., description="Brief alert title")
    alert_description: str = Field(..., description="Detailed description")
    affected_systems: Optional[List[str]] = Field(None, description="Affected system IDs")
    affected_population: Optional[int] = Field(None, description="Affected population count")
    operational_impact: Optional[str] = Field(None, description="Impact: severe, moderate, minor, negligible")
    financial_impact: Optional[float] = Field(None, description="Estimated financial impact")
    reputational_risk: Optional[str] = Field(None, description="Reputational risk: high, medium, low")
    source_engine: Optional[str] = Field(None, description="Source engine")
    source_entity_id: Optional[str] = Field(None, description="Source entity ID")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")


class AlertUpdateRequest(BaseModel):
    """Request model for updating alert status."""
    status: str = Field(..., description="Status: acknowledged, investigating, resolved, dismissed")
    acknowledged_by: Optional[str] = Field(None)
    resolution_notes: Optional[str] = Field(None)


# ===========================
# EXECUTIVE OVERVIEW ENDPOINTS
# ===========================

@router.get("/overview")
async def get_executive_overview(
    tenant_id: str = Query(..., description="Tenant identifier")
):
    """
    Get comprehensive executive overview dashboard.
    
    Returns:
    - Latest snapshot metrics
    - Infrastructure health score
    - Risk index
    - Active incidents
    - Top 5 critical alerts
    - Top 5 priorities
    - Top 5 failing assets
    - Trend indicators
    """
    try:
        engine = get_executive_command_center()
        overview = await engine.get_executive_overview(tenant_id)
        
        return {
            "status": "success",
            "tenant_id": tenant_id,
            "overview": overview
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get executive overview: {str(e)}")


@router.get("/health")
async def health_check():
    """Health check for Executive Command Center."""
    try:
        engine = get_executive_command_center()
        return {
            "status": "healthy",
            "service": "Executive Command Center",
            "timestamp": datetime.now().isoformat(),
            "integrations": {
                "digital_twin_engine": engine.digital_twin_engine is not None,
                "workflow_engine": engine.workflow_engine is not None,
                "forecasting_engine": engine.forecasting_engine is not None,
                "early_warning_engine": engine.early_warning_engine is not None
            }
        }
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Service unhealthy: {str(e)}")


# ===========================
# INFRASTRUCTURE HEALTH ENDPOINTS
# ===========================

@router.get("/infrastructure-health")
async def get_infrastructure_health(
    tenant_id: str = Query(..., description="Tenant identifier")
):
    """
    Get infrastructure health breakdown by entity type.
    
    Returns:
    - Health metrics by entity type (road, bridge, utility, etc.)
    - Operational, degraded, failed counts
    - Average condition and service capacity scores
    - Critical risk counts
    """
    try:
        engine = get_executive_command_center()
        health = await engine.get_infrastructure_health_breakdown(tenant_id)
        
        return {
            "status": "success",
            "tenant_id": tenant_id,
            "infrastructure_health": health
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get infrastructure health: {str(e)}")


@router.get("/failing-assets")
async def get_failing_assets(
    tenant_id: str = Query(..., description="Tenant identifier"),
    limit: int = Query(10, ge=1, le=100, description="Maximum number of assets to return")
):
    """
    Get top failing infrastructure assets requiring immediate attention.
    
    Returns assets that are:
    - Failed or offline
    - Degraded with critical risk
    - High failure probability (≥70%)
    
    Sorted by severity and risk.
    """
    try:
        engine = get_executive_command_center()
        assets = await engine.get_failing_assets(tenant_id, limit)
        
        return {
            "status": "success",
            "tenant_id": tenant_id,
            "failing_assets_count": len(assets),
            "assets": assets
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get failing assets: {str(e)}")


# ===========================
# RISK & ALERTS ENDPOINTS
# ===========================

@router.get("/risk-map")
async def get_risk_map(
    tenant_id: str = Query(..., description="Tenant identifier")
):
    """
    Get risk map data for geographic visualization.
    
    Returns:
    - Risk zones with geographic boundaries (GeoJSON)
    - Risk scores (overall, infrastructure, environmental, social)
    - Population at risk
    - Critical infrastructure counts
    - Recommended actions
    """
    try:
        engine = get_executive_command_center()
        risk_map = await engine.get_risk_map(tenant_id)
        
        return {
            "status": "success",
            "tenant_id": tenant_id,
            "risk_zones_count": len(risk_map),
            "risk_zones": risk_map
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get risk map: {str(e)}")


@router.get("/incidents")
async def get_active_incidents(
    tenant_id: str = Query(..., description="Tenant identifier"),
    limit: int = Query(20, ge=1, le=100, description="Maximum incidents to return")
):
    """
    Get active incidents and critical alerts.
    
    Returns:
    - Critical and high severity alerts
    - Active incidents requiring executive attention
    - Alert details, impact, status
    """
    try:
        engine = get_executive_command_center()
        incidents = await engine.get_critical_alerts(tenant_id, limit)
        
        # Separate by severity
        critical = [i for i in incidents if i['severity'] == 'critical']
        high = [i for i in incidents if i['severity'] == 'high']
        
        return {
            "status": "success",
            "tenant_id": tenant_id,
            "total_incidents": len(incidents),
            "critical_count": len(critical),
            "high_priority_count": len(high),
            "incidents": {
                "critical": critical,
                "high_priority": high
            }
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get incidents: {str(e)}")


@router.get("/alerts")
async def get_executive_alerts(
    tenant_id: str = Query(..., description="Tenant identifier"),
    severity: Optional[str] = Query(None, description="Filter by severity: critical, high, medium, low"),
    status: Optional[str] = Query(None, description="Filter by status: active, acknowledged, resolved"),
    limit: int = Query(50, ge=1, le=200, description="Maximum alerts to return")
):
    """
    Get executive alerts with optional filtering.
    """
    try:
        engine = get_executive_command_center()
        
        # Build query filters
        filters = []
        if severity:
            filters.append(f"severity = '{severity}'")
        if status:
            filters.append(f"status = '{status}'")
        
        where_clause = " AND ".join(filters) if filters else "1=1"
        
        async with engine.db_pool.acquire() as conn:
            alerts = await conn.fetch(f"""
                SELECT * FROM executive_alerts
                WHERE tenant_id = $1 AND {where_clause}
                ORDER BY priority DESC, created_at DESC
                LIMIT $2
            """, tenant_id, limit)
        
        return {
            "status": "success",
            "tenant_id": tenant_id,
            "alerts_count": len(alerts),
            "alerts": [dict(alert) for alert in alerts]
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get alerts: {str(e)}")


@router.post("/alerts")
async def create_executive_alert(request: AlertRequest):
    """
    Create new executive alert.
    
    Use this to escalate critical issues to executive attention.
    """
    try:
        engine = get_executive_command_center()
        
        alert_id = await engine.create_executive_alert(
            tenant_id=request.tenant_id,
            alert_type=request.alert_type,
            alert_category=request.alert_category,
            severity=request.severity,
            alert_title=request.alert_title,
            alert_description=request.alert_description,
            affected_systems=request.affected_systems or [],
            affected_population=request.affected_population or 0,
            operational_impact=request.operational_impact or 'moderate',
            financial_impact=request.financial_impact or 0,
            reputational_risk=request.reputational_risk or 'medium',
            source_engine=request.source_engine or 'api',
            source_entity_id=request.source_entity_id,
            metadata=request.metadata or {}
        )
        
        return {
            "status": "created",
            "alert_id": alert_id
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create alert: {str(e)}")


@router.patch("/alerts/{alert_id}")
async def update_alert_status(
    alert_id: str,
    request: AlertUpdateRequest
):
    """
    Update executive alert status.
    
    Use to acknowledge, investigate, resolve, or dismiss alerts.
    """
    try:
        engine = get_executive_command_center()
        
        async with engine.db_pool.acquire() as conn:
            # Build update fields
            fields = ["status = $1", "updated_at = NOW()"]
            values = [request.status]
            param_count = 2
            
            if request.status == 'acknowledged' and request.acknowledged_by:
                fields.append(f"acknowledged_by = ${param_count}")
                fields.append(f"acknowledged_at = NOW()")
                values.append(request.acknowledged_by)
                param_count += 1
            
            if request.status == 'resolved':
                fields.append(f"resolved_at = NOW()")
                if request.acknowledged_by:
                    fields.append(f"resolved_by = ${param_count}")
                    values.append(request.acknowledged_by)
                    param_count += 1
                if request.resolution_notes:
                    fields.append(f"resolution_notes = ${param_count}")
                    values.append(request.resolution_notes)
                    param_count += 1
            
            values.append(alert_id)
            
            result = await conn.execute(f"""
                UPDATE executive_alerts
                SET {', '.join(fields)}
                WHERE alert_id = ${param_count}
            """, *values)
        
        return {
            "status": "updated",
            "alert_id": alert_id
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update alert: {str(e)}")


# ===========================
# PRIORITIES ENDPOINTS
# ===========================

@router.get("/priorities")
async def get_infrastructure_priorities(
    tenant_id: str = Query(..., description="Tenant identifier"),
    limit: int = Query(10, ge=1, le=50, description="Maximum priorities to return")
):
    """
    Get top infrastructure priorities.
    
    Returns:
    - Ranked infrastructure investment priorities
    - Cost estimates
    - ROI scores
    - Risk reduction potential
    - Population benefited
    """
    try:
        engine = get_executive_command_center()
        priorities = await engine.get_top_priorities(tenant_id, limit)
        
        # Categorize by type
        by_category = {}
        for priority in priorities:
            category = priority['priority_category']
            if category not in by_category:
                by_category[category] = []
            by_category[category].append(priority)
        
        return {
            "status": "success",
            "tenant_id": tenant_id,
            "priorities_count": len(priorities),
            "priorities": priorities,
            "by_category": by_category
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get priorities: {str(e)}")


# ===========================
# SNAPSHOT ENDPOINTS
# ===========================

@router.post("/snapshot")
async def generate_snapshot(request: SnapshotRequest):
    """
    Generate new executive snapshot.
    
    Aggregates data from all engines to create comprehensive
    point-in-time snapshot of operational intelligence.
    """
    try:
        engine = get_executive_command_center()
        
        snapshot = await engine.generate_snapshot(
            tenant_id=request.tenant_id,
            snapshot_period=request.snapshot_period,
            generated_by=request.generated_by
        )
        
        return {
            "status": "generated",
            "snapshot": snapshot
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate snapshot: {str(e)}")


@router.get("/snapshots")
async def get_recent_snapshots(
    tenant_id: str = Query(..., description="Tenant identifier"),
    limit: int = Query(10, ge=1, le=50, description="Number of snapshots to return")
):
    """
    Get recent executive snapshots for trend analysis.
    """
    try:
        engine = get_executive_command_center()
        snapshots = await engine.get_recent_snapshots(tenant_id, limit)
        
        return {
            "status": "success",
            "tenant_id": tenant_id,
            "snapshots_count": len(snapshots),
            "snapshots": snapshots
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get snapshots: {str(e)}")


@router.get("/snapshots/{snapshot_id}")
async def get_snapshot_by_id(snapshot_id: str):
    """
    Get specific snapshot by ID.
    """
    try:
        engine = get_executive_command_center()
        snapshot = await engine.get_snapshot(snapshot_id)
        
        if not snapshot:
            raise HTTPException(status_code=404, detail=f"Snapshot {snapshot_id} not found")
        
        return {
            "status": "success",
            "snapshot": snapshot
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get snapshot: {str(e)}")


# ===========================
# INSIGHTS & ANALYTICS ENDPOINTS
# ===========================

@router.get("/insights")
async def get_executive_insights(
    tenant_id: str = Query(..., description="Tenant identifier"),
    category: Optional[str] = Query(None, description="Filter by category: operational, financial, strategic, risk"),
    limit: int = Query(10, ge=1, le=50, description="Maximum insights to return")
):
    """
    Get AI-generated executive insights and recommendations.
    """
    try:
        engine = get_executive_command_center()
        
        # Build filter
        category_filter = f"AND insight_category = '{category}'" if category else ""
        
        async with engine.db_pool.acquire() as conn:
            insights = await conn.fetch(f"""
                SELECT * FROM executive_insights
                WHERE tenant_id = $1
                    {category_filter}
                    AND reviewed = FALSE
                ORDER BY importance_score DESC, generated_at DESC
                LIMIT $2
            """, tenant_id, limit)
        
        return {
            "status": "success",
            "tenant_id": tenant_id,
            "insights_count": len(insights),
            "insights": [dict(insight) for insight in insights]
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get insights: {str(e)}")


# ===========================
# SUMMARY ENDPOINTS
# ===========================

@router.get("/summary")
async def get_executive_summary(
    tenant_id: str = Query(..., description="Tenant identifier")
):
    """
    Get concise executive summary with key highlights.
    
    Returns:
    - Top 3 risks
    - Top 3 failing assets
    - Top 3 priorities
    - Critical metrics
    """
    try:
        engine = get_executive_command_center()
        
        # Get top items
        top_alerts = await engine.get_critical_alerts(tenant_id, limit=3)
        failing_assets = await engine.get_failing_assets(tenant_id, limit=3)
        top_priorities = await engine.get_top_priorities(tenant_id, limit=3)
        
        # Get latest metrics
        async with engine.db_pool.acquire() as conn:
            latest_snapshot = await conn.fetchrow("""
                SELECT 
                    infrastructure_health_score,
                    risk_index,
                    active_incidents,
                    critical_alerts,
                    workflow_backlog,
                    maintenance_backlog,
                    budget_risk_projection,
                    generated_at
                FROM executive_snapshots
                WHERE tenant_id = $1
                ORDER BY generated_at DESC
                LIMIT 1
            """, tenant_id)
        
        return {
            "status": "success",
            "tenant_id": tenant_id,
            "timestamp": datetime.now().isoformat(),
            "key_metrics": dict(latest_snapshot) if latest_snapshot else {},
            "top_risks": top_alerts,
            "top_failing_assets": failing_assets,
            "top_priorities": top_priorities
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get executive summary: {str(e)}")
