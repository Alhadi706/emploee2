"""
============================================================================
Command Center Router
============================================================================
Description: Dashboard endpoints for infrastructure intelligence command center
Provides real-time aggregated data for executive decision-making

Author: Digital Employees System
Date: March 5, 2026

Endpoints:
- GET /api/v1/dashboard/alerts - Alert counts by severity
- GET /api/v1/dashboard/risk-map - Active alerts with geometry for map
- GET /api/v1/dashboard/budget-forecast - Infrastructure repair cost forecast
- GET /api/v1/dashboard/projects-status - Project summary by status
- GET /api/v1/dashboard/summary - Executive overview
============================================================================
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
from datetime import datetime
import logging

# Import command center engine
try:
    from command_center_engine import (
        get_alerts_by_severity,
        get_risk_map_data,
        get_budget_forecast,
        get_projects_status,
        get_executive_summary
    )
    ENGINE_AVAILABLE = True
except ImportError:
    ENGINE_AVAILABLE = False
    logging.warning("⚠️ Command center engine not available")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/dashboard",
    tags=["Command Center Dashboard"]
)


# ============================================================================
# Response Models
# ============================================================================

class AlertsSummaryResponse(BaseModel):
    """Response model for alerts summary"""
    total: int = Field(..., description="Total active alerts")
    by_severity: Dict[str, int] = Field(..., description="Alert counts by severity level")
    critical: int = Field(..., description="Critical alerts count")
    high: int = Field(..., description="High severity alerts count")
    moderate: int = Field(..., description="Moderate severity alerts count")
    low: int = Field(..., description="Low severity alerts count")
    timestamp: str = Field(..., description="Data timestamp (ISO 8601)")


class BudgetForecastResponse(BaseModel):
    """Response model for budget forecast"""
    total_estimate: Dict[str, Any] = Field(..., description="Total budget estimate (min/median/max)")
    by_severity: Dict[str, float] = Field(..., description="Budget breakdown by severity")
    by_warning_type: List[Dict[str, Any]] = Field(..., description="Budget breakdown by warning type")
    total_alerts: int = Field(..., description="Total alerts included in forecast")
    timestamp: str = Field(..., description="Data timestamp (ISO 8601)")


class ProjectsStatusResponse(BaseModel):
    """Response model for projects status"""
    total_projects: int = Field(..., description="Total number of projects")
    by_risk_level: Dict[str, int] = Field(..., description="Projects by risk level")
    projects_with_alerts: int = Field(..., description="Projects with active alerts")
    projects_with_anomalies: int = Field(..., description="Projects with detected anomalies")
    timestamp: str = Field(..., description="Data timestamp (ISO 8601)")


class ExecutiveSummaryResponse(BaseModel):
    """Response model for executive summary"""
    overview: Dict[str, int] = Field(..., description="High-level overview metrics")
    budget_exposure: Dict[str, float] = Field(..., description="Total budget exposure")
    risk_distribution: Dict[str, int] = Field(..., description="Risk distribution across projects")
    alert_trends: Dict[str, Any] = Field(..., description="Alert trends and resolution rates")
    critical_metrics: Dict[str, Any] = Field(..., description="Critical metrics requiring attention")
    timestamp: str = Field(..., description="Data timestamp (ISO 8601)")
    refresh_interval: int = Field(..., description="Recommended refresh interval (seconds)")


# ============================================================================
# Dashboard Endpoints
# ============================================================================

@router.get(
    "/alerts",
    response_model=AlertsSummaryResponse,
    summary="Get Alerts Summary",
    description="""
    Get count of active alerts grouped by severity level.
    
    Returns real-time counts of:
    - Total active alerts
    - Critical alerts (immediate action required)
    - High severity alerts (action within 7 days)
    - Moderate severity alerts (action within 30 days)
    - Low severity alerts (monitoring required)
    
    **Performance**: <50ms (optimized with indexes)
    **Refresh Rate**: Every 30-60 seconds recommended
    """
)
async def get_alerts_summary():
    """
    Get summary of active alerts by severity level.
    Optimized for dashboard display with fast response time.
    """
    if not ENGINE_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Command center engine is not available"
        )
    
    try:
        logger.info("📊 Fetching alerts summary for dashboard")
        result = await get_alerts_by_severity()
        
        if 'error' in result:
            raise HTTPException(status_code=500, detail=result['error'])
        
        return result
    
    except Exception as e:
        logger.error(f"❌ Error fetching alerts summary: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching alerts summary: {str(e)}"
        )


@router.get(
    "/risk-map",
    summary="Get Risk Map Data",
    description="""
    Get all active alerts with geometry for map visualization.
    
    Returns GeoJSON FeatureCollection with:
    - Alert locations (points, lines, polygons)
    - Severity levels (color-coded)
    - Confidence scores
    - Time to impact estimates
    
    **Format**: GeoJSON FeatureCollection (compatible with Leaflet, Mapbox, OpenLayers)
    **Performance**: <100ms (limited to 500 most critical alerts)
    **Refresh Rate**: Every 60 seconds recommended
    
    Example usage with Leaflet:
    ```javascript
    fetch('/api/v1/dashboard/risk-map')
      .then(response => response.json())
      .then(data => L.geoJSON(data).addTo(map));
    ```
    """
)
async def get_risk_map():
    """
    Get active alerts with geometry for map visualization.
    Returns GeoJSON FeatureCollection optimized for web mapping.
    """
    if not ENGINE_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Command center engine is not available"
        )
    
    try:
        logger.info("🗺️ Fetching risk map data for dashboard")
        result = await get_risk_map_data()
        
        if 'error' in result:
            raise HTTPException(status_code=500, detail=result['error'])
        
        return result
    
    except Exception as e:
        logger.error(f"❌ Error fetching risk map data: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching risk map data: {str(e)}"
        )


@router.get(
    "/budget-forecast",
    response_model=BudgetForecastResponse,
    summary="Get Budget Forecast",
    description="""
    Get aggregated infrastructure repair cost forecast.
    
    Provides budget estimates based on active early warning alerts:
    - **Total Estimate**: Min/Median/Max scenarios
    - **By Severity**: Budget breakdown by alert severity
    - **By Warning Type**: Top 10 warning types by cost
    
    Budget scenarios:
    - **Min**: Best case scenario (immediate action, no escalation)
    - **Median**: Expected case scenario (normal timeline)
    - **Max**: Worst case scenario (delayed action, increased damage)
    
    **Performance**: <75ms
    **Refresh Rate**: Every 5 minutes recommended
    **Currency**: USD
    """
)
async def get_budget_forecast_data():
    """
    Get infrastructure repair cost forecast.
    Aggregates budget estimates from all active early warning alerts.
    """
    if not ENGINE_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Command center engine is not available"
        )
    
    try:
        logger.info("💰 Fetching budget forecast for dashboard")
        result = await get_budget_forecast()
        
        if 'error' in result:
            raise HTTPException(status_code=500, detail=result['error'])
        
        return result
    
    except Exception as e:
        logger.error(f"❌ Error fetching budget forecast: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching budget forecast: {str(e)}"
        )


@router.get(
    "/projects-status",
    response_model=ProjectsStatusResponse,
    summary="Get Projects Status",
    description="""
    Get summary of projects grouped by status and risk level.
    
    Returns:
    - **Total Projects**: Overall project count
    - **By Risk Level**: Projects categorized by risk score
      - Critical (80-100): Immediate attention
      - High (60-79): Action within 7 days
      - Moderate (40-59): Action within 30 days
      - Low (0-39): Routine monitoring
    - **Projects with Alerts**: Count of projects with active warnings
    - **Projects with Anomalies**: Count of projects with detected issues
    
    **Performance**: <60ms
    **Refresh Rate**: Every 2 minutes recommended
    """
)
async def get_projects_status_data():
    """
    Get project status summary grouped by risk level.
    Provides overview of infrastructure project portfolio health.
    """
    if not ENGINE_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Command center engine is not available"
        )
    
    try:
        logger.info("📁 Fetching projects status for dashboard")
        result = await get_projects_status()
        
        if 'error' in result:
            raise HTTPException(status_code=500, detail=result['error'])
        
        return result
    
    except Exception as e:
        logger.error(f"❌ Error fetching projects status: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching projects status: {str(e)}"
        )


@router.get(
    "/summary",
    response_model=ExecutiveSummaryResponse,
    summary="Get Executive Summary",
    description="""
    Get comprehensive executive overview of infrastructure intelligence system.
    
    **Overview Metrics**:
    - Total projects monitored
    - Total active alerts
    - Critical/High alerts requiring immediate attention
    - Total detected anomalies
    - High confidence risk predictions
    
    **Budget Exposure**:
    - Min/Median/Max cost scenarios
    - Critical budget exposure (CRITICAL severity alerts)
    
    **Risk Distribution**:
    - Projects by risk level (Critical/High/Moderate/Low)
    
    **Alert Trends** (7-day window):
    - New alerts generated
    - Resolved alerts
    - Resolution rate percentage
    
    **Critical Metrics**:
    - Projects with active alerts
    - Average time to impact for critical alerts
    - Critical budget exposure
    
    **Performance**: <100ms (parallel query execution)
    **Refresh Rate**: Every 60 seconds recommended
    **Use Case**: Command center main dashboard, executive briefings
    """
)
async def get_executive_summary_data():
    """
    Get executive overview dashboard with all key metrics.
    Aggregates data from all system components for comprehensive view.
    """
    if not ENGINE_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Command center engine is not available"
        )
    
    try:
        logger.info("📈 Fetching executive summary for dashboard")
        result = await get_executive_summary()
        
        if 'error' in result:
            raise HTTPException(status_code=500, detail=result['error'])
        
        logger.info(f"✅ Executive summary generated: {result['overview']['total_active_alerts']} alerts, {result['overview']['total_projects']} projects")
        
        return result
    
    except Exception as e:
        logger.error(f"❌ Error fetching executive summary: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching executive summary: {str(e)}"
        )


@router.get(
    "/health",
    summary="Dashboard Health Check",
    description="Check if command center dashboard endpoints are operational"
)
async def dashboard_health():
    """
    Health check endpoint for command center dashboard.
    Returns status of all dashboard components.
    """
    return {
        'status': 'healthy' if ENGINE_AVAILABLE else 'degraded',
        'engine_available': ENGINE_AVAILABLE,
        'endpoints': [
            '/api/v1/dashboard/alerts',
            '/api/v1/dashboard/risk-map',
            '/api/v1/dashboard/budget-forecast',
            '/api/v1/dashboard/projects-status',
            '/api/v1/dashboard/summary'
        ],
        'timestamp': datetime.utcnow().isoformat()
    }


# ============================================================================
# Exports
# ============================================================================

__all__ = ['router']
