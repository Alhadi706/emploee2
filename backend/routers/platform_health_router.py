"""
Platform Health Intelligence Engine - REST API Router

Provides REST API endpoints for monitoring and managing platform health.

Author: Digital Employees Platform
Phase: 30 - Platform Health Intelligence Engine
"""

from fastapi import APIRouter, HTTPException, Depends, Query, Body
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from pydantic import BaseModel, Field
import logging

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(
    prefix="/api/v1/platform",
    tags=["Platform Health Intelligence"]
)


# ============================================================================
# PYDANTIC MODELS
# ============================================================================

# Request Models

class SelfHealRequest(BaseModel):
    """Request model for self-healing action"""
    component_name: Optional[str] = Field(
        None,
        description="Specific component to heal (None for all critical components)"
    )
    force: bool = Field(
        False,
        description="Force healing even if component is not critical"
    )
    
    class Config:
        schema_extra = {
            "example": {
                "component_name": "Workflow Engine",
                "force": False
            }
        }


class MetricQuery(BaseModel):
    """Request model for metric queries"""
    component_name: Optional[str] = None
    metric_type: Optional[str] = None
    time_range_minutes: int = Field(60, ge=1, le=10080)  # 1 min to 7 days
    
    class Config:
        schema_extra = {
            "example": {
                "component_name": "System",
                "metric_type": "cpu_usage",
                "time_range_minutes": 60
            }
        }


# Response Models

class ComponentMetricResponse(BaseModel):
    """Response model for component metric"""
    metric_type: str
    value: float
    unit: str
    timestamp: datetime
    
    class Config:
        schema_extra = {
            "example": {
                "metric_type": "cpu_usage",
                "value": 45.2,
                "unit": "percent",
                "timestamp": "2026-03-07T10:30:00"
            }
        }


class ComponentHealthResponse(BaseModel):
    """Response model for component health"""
    component_name: str
    component_type: str
    status: str
    health_score: float
    metrics: Dict[str, float]
    issues: List[str]
    uptime_seconds: float
    error_count: int
    last_check: datetime
    
    class Config:
        schema_extra = {
            "example": {
                "component_name": "AI Decision Engine",
                "component_type": "engine",
                "status": "healthy",
                "health_score": 95.0,
                "metrics": {
                    "response_time": 45.2,
                    "throughput": 150
                },
                "issues": [],
                "uptime_seconds": 86400.0,
                "error_count": 0,
                "last_check": "2026-03-07T10:30:00"
            }
        }


class AnomalyResponse(BaseModel):
    """Response model for anomaly"""
    anomaly_id: str
    component_name: str
    anomaly_type: str
    severity: str
    detected_at: datetime
    metric_type: Optional[str]
    current_value: float
    expected_value: float
    deviation_percent: float
    description: str
    confidence: float
    
    class Config:
        schema_extra = {
            "example": {
                "anomaly_id": "anomaly_123",
                "component_name": "Database",
                "anomaly_type": "latency_spike",
                "severity": "warning",
                "detected_at": "2026-03-07T10:25:00",
                "metric_type": "database_latency",
                "current_value": 850.0,
                "expected_value": 200.0,
                "deviation_percent": 325.0,
                "description": "database_latency deviation: 325.0%",
                "confidence": 0.95
            }
        }


class DiagnosticResponse(BaseModel):
    """Response model for diagnostic finding"""
    finding_id: str
    category: str
    severity: str
    root_cause: str
    affected_components: List[str]
    impact_description: str
    recommendations: List[str]
    confidence: float
    detected_at: datetime
    
    class Config:
        schema_extra = {
            "example": {
                "finding_id": "diag_123",
                "category": "database_bottleneck",
                "severity": "error",
                "root_cause": "Database query latency exceeds threshold",
                "affected_components": ["Primary Database"],
                "impact_description": "Database latency at 850ms causing slow responses",
                "recommendations": [
                    "Optimize slow queries",
                    "Add database indexes",
                    "Increase connection pool"
                ],
                "confidence": 0.85,
                "detected_at": "2026-03-07T10:25:00"
            }
        }


class PlatformHealthResponse(BaseModel):
    """Response model for overall platform health"""
    snapshot_time: datetime
    overall_status: str
    overall_health_score: float
    component_summary: Dict[str, int]
    components: List[ComponentHealthResponse]
    active_anomalies: List[AnomalyResponse]
    active_diagnostics: List[DiagnosticResponse]
    system_metrics: Dict[str, float]
    
    class Config:
        schema_extra = {
            "example": {
                "snapshot_time": "2026-03-07T10:30:00",
                "overall_status": "healthy",
                "overall_health_score": 92.5,
                "component_summary": {
                    "total": 12,
                    "healthy": 10,
                    "degraded": 1,
                    "critical": 1,
                    "failed": 0
                },
                "components": [],
                "active_anomalies": [],
                "active_diagnostics": [],
                "system_metrics": {
                    "cpu_usage": 45.2,
                    "memory_usage": 62.3,
                    "disk_usage": 35.8
                }
            }
        }


class MetricHistoryResponse(BaseModel):
    """Response model for metric history"""
    component_name: str
    metric_type: str
    time_range_minutes: int
    data_points: int
    metrics: List[ComponentMetricResponse]
    statistics: Dict[str, float]
    
    class Config:
        schema_extra = {
            "example": {
                "component_name": "System",
                "metric_type": "cpu_usage",
                "time_range_minutes": 60,
                "data_points": 120,
                "metrics": [],
                "statistics": {
                    "min": 30.5,
                    "max": 65.2,
                    "avg": 45.8,
                    "current": 45.2
                }
            }
        }


class SelfHealResponse(BaseModel):
    """Response model for self-healing action"""
    success: bool
    message: str
    actions_taken: int
    results: List[Dict[str, Any]]
    timestamp: datetime
    
    class Config:
        schema_extra = {
            "example": {
                "success": True,
                "message": "Self-healing completed",
                "actions_taken": 2,
                "results": [
                    {
                        "component": "Workflow Engine",
                        "action": "restart",
                        "success": True,
                        "details": "Component restart initiated"
                    }
                ],
                "timestamp": "2026-03-07T10:30:00"
            }
        }


class DiagnosticListResponse(BaseModel):
    """Response model for diagnostic list"""
    total_diagnostics: int
    active_diagnostics: int
    resolved_diagnostics: int
    diagnostics: List[DiagnosticResponse]
    summary_by_category: Dict[str, int]
    summary_by_severity: Dict[str, int]


class HealthDashboardResponse(BaseModel):
    """Response model for health dashboard"""
    overall_health: PlatformHealthResponse
    recent_alerts: List[AnomalyResponse]
    top_issues: List[DiagnosticResponse]
    resource_utilization: Dict[str, float]
    component_status_distribution: Dict[str, int]
    uptime_stats: Dict[str, Any]


# ============================================================================
# DEPENDENCY INJECTION
# ============================================================================

def get_health_engine():
    """Dependency to get health engine instance"""
    from platform_health_engine import get_platform_health_engine
    
    engine = get_platform_health_engine()
    if not engine:
        raise HTTPException(
            status_code=503,
            detail="Platform Health Engine not initialized"
        )
    return engine


# ============================================================================
# API ENDPOINTS
# ============================================================================

@router.get(
    "/health",
    response_model=PlatformHealthResponse,
    summary="Get Platform Health Status",
    description="Retrieves comprehensive health status of all platform components"
)
async def get_platform_health(
    include_metrics: bool = Query(True, description="Include detailed metrics"),
    include_anomalies: bool = Query(True, description="Include active anomalies"),
    include_diagnostics: bool = Query(True, description="Include diagnostic findings"),
    engine=Depends(get_health_engine)
):
    """
    Get current platform health status
    
    Returns:
    - Overall health status and score
    - Individual component health
    - Active anomalies (optional)
    - Diagnostic findings (optional)
    - System metrics
    """
    try:
        # Get health snapshot
        snapshot = await engine.get_health_snapshot()
        
        # Build response
        components_list = []
        for comp_name, comp_health in snapshot.components.items():
            components_list.append(ComponentHealthResponse(
                component_name=comp_health.component_name,
                component_type=comp_health.component_type.value,
                status=comp_health.status.value,
                health_score=comp_health.health_score,
                metrics={k.value: v for k, v in comp_health.metrics.items()},
                issues=comp_health.issues,
                uptime_seconds=comp_health.uptime_seconds,
                error_count=comp_health.error_count,
                last_check=comp_health.last_check
            ))
        
        # Count components by status
        status_counts = {}
        for comp in snapshot.components.values():
            status = comp.status.value
            status_counts[status] = status_counts.get(status, 0) + 1
        
        component_summary = {
            "total": len(snapshot.components),
            "healthy": status_counts.get("healthy", 0),
            "degraded": status_counts.get("degraded", 0),
            "critical": status_counts.get("critical", 0),
            "failed": status_counts.get("failed", 0),
            "unknown": status_counts.get("unknown", 0)
        }
        
        # Anomalies
        anomalies_list = []
        if include_anomalies:
            for anomaly in snapshot.active_anomalies:
                anomalies_list.append(AnomalyResponse(
                    anomaly_id=anomaly.anomaly_id,
                    component_name=anomaly.component_name,
                    anomaly_type=anomaly.anomaly_type.value,
                    severity=anomaly.severity.value,
                    detected_at=anomaly.detected_at,
                    metric_type=anomaly.metric_type.value if anomaly.metric_type else None,
                    current_value=anomaly.current_value,
                    expected_value=anomaly.expected_value,
                    deviation_percent=anomaly.deviation_percent,
                    description=anomaly.description,
                    confidence=anomaly.confidence
                ))
        
        # Diagnostics
        diagnostics_list = []
        if include_diagnostics:
            for diag in snapshot.active_diagnostics:
                diagnostics_list.append(DiagnosticResponse(
                    finding_id=diag.finding_id,
                    category=diag.category.value,
                    severity=diag.severity.value,
                    root_cause=diag.root_cause,
                    affected_components=diag.affected_components,
                    impact_description=diag.impact_description,
                    recommendations=diag.recommendations,
                    confidence=diag.confidence,
                    detected_at=diag.detected_at
                ))
        
        return PlatformHealthResponse(
            snapshot_time=snapshot.snapshot_time,
            overall_status=snapshot.overall_status.value,
            overall_health_score=snapshot.overall_health_score,
            component_summary=component_summary,
            components=components_list if include_metrics else [],
            active_anomalies=anomalies_list,
            active_diagnostics=diagnostics_list,
            system_metrics={k.value: v for k, v in snapshot.system_metrics.items()}
        )
        
    except Exception as e:
        logger.error(f"Error getting platform health: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/diagnostics",
    response_model=DiagnosticListResponse,
    summary="Get Diagnostic Reports",
    description="Retrieves diagnostic findings and root cause analysis"
)
async def get_diagnostics(
    category: Optional[str] = Query(None, description="Filter by category"),
    severity: Optional[str] = Query(None, description="Filter by severity"),
    component: Optional[str] = Query(None, description="Filter by affected component"),
    active_only: bool = Query(True, description="Return only active diagnostics"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of results"),
    engine=Depends(get_health_engine)
):
    """
    Get diagnostic reports
    
    Returns:
    - Active diagnostic findings
    - Root cause analysis
    - Recommendations
    - Affected components
    - Evidence data
    """
    try:
        # Get health snapshot
        snapshot = await engine.get_health_snapshot()
        
        diagnostics = snapshot.active_diagnostics if active_only else []
        
        # Apply filters
        if category:
            diagnostics = [d for d in diagnostics if d.category.value == category]
        
        if severity:
            diagnostics = [d for d in diagnostics if d.severity.value == severity]
        
        if component:
            diagnostics = [d for d in diagnostics if component in d.affected_components]
        
        # Limit results
        diagnostics = diagnostics[:limit]
        
        # Build response
        diagnostics_list = []
        for diag in diagnostics:
            diagnostics_list.append(DiagnosticResponse(
                finding_id=diag.finding_id,
                category=diag.category.value,
                severity=diag.severity.value,
                root_cause=diag.root_cause,
                affected_components=diag.affected_components,
                impact_description=diag.impact_description,
                recommendations=diag.recommendations,
                confidence=diag.confidence,
                detected_at=diag.detected_at
            ))
        
        # Summary by category
        summary_by_category = {}
        for diag in diagnostics:
            cat = diag.category.value
            summary_by_category[cat] = summary_by_category.get(cat, 0) + 1
        
        # Summary by severity
        summary_by_severity = {}
        for diag in diagnostics:
            sev = diag.severity.value
            summary_by_severity[sev] = summary_by_severity.get(sev, 0) + 1
        
        return DiagnosticListResponse(
            total_diagnostics=len(diagnostics_list),
            active_diagnostics=len([d for d in diagnostics_list if True]),  # All are active if active_only=True
            resolved_diagnostics=0,  # Would need to query database for historical
            diagnostics=diagnostics_list,
            summary_by_category=summary_by_category,
            summary_by_severity=summary_by_severity
        )
        
    except Exception as e:
        logger.error(f"Error getting diagnostics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/metrics",
    response_model=MetricHistoryResponse,
    summary="Get Health Metrics",
    description="Retrieves historical health metrics for components"
)
async def get_metrics(
    component_name: str = Query(..., description="Component name"),
    metric_type: str = Query(..., description="Metric type"),
    time_range_minutes: int = Query(60, ge=1, le=10080, description="Time range in minutes"),
    engine=Depends(get_health_engine)
):
    """
    Get health metrics history
    
    Returns:
    - Historical metric data
    - Statistical summary
    - Time series data points
    """
    try:
        # Get metric history from engine
        from platform_health_engine import MetricType
        
        # Convert string to enum
        try:
            metric_enum = MetricType[metric_type.upper()]
        except KeyError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid metric type: {metric_type}"
            )
        
        # Get history
        history = engine.component_tracker.get_metric_history(
            component_name,
            metric_enum,
            limit=time_range_minutes * 2  # Assuming ~2 measurements per minute
        )
        
        if not history:
            raise HTTPException(
                status_code=404,
                detail=f"No metrics found for {component_name}/{metric_type}"
            )
        
        # Build response
        metrics_list = []
        values = []
        for timestamp, value in history:
            metrics_list.append(ComponentMetricResponse(
                metric_type=metric_type,
                value=value,
                unit="",  # Would need to look up unit
                timestamp=timestamp
            ))
            values.append(value)
        
        # Calculate statistics
        statistics = {
            "min": min(values) if values else 0,
            "max": max(values) if values else 0,
            "avg": sum(values) / len(values) if values else 0,
            "current": values[-1] if values else 0,
            "count": len(values)
        }
        
        return MetricHistoryResponse(
            component_name=component_name,
            metric_type=metric_type,
            time_range_minutes=time_range_minutes,
            data_points=len(metrics_list),
            metrics=metrics_list,
            statistics=statistics
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/self-heal",
    response_model=SelfHealResponse,
    summary="Trigger Self-Healing",
    description="Manually triggers self-healing actions for degraded components"
)
async def trigger_self_heal(
    request: SelfHealRequest = Body(...),
    engine=Depends(get_health_engine)
):
    """
    Trigger self-healing actions
    
    Can target:
    - Specific component (if component_name provided)
    - All critical/failed components (if component_name is None)
    
    Actions may include:
    - Restarting components
    - Clearing caches
    - Scaling services
    - Alerting administrators
    """
    try:
        # Execute self-healing
        result = await engine.trigger_self_heal(request.component_name)
        
        if not result["success"]:
            raise HTTPException(status_code=400, detail=result.get("message", "Self-heal failed"))
        
        return SelfHealResponse(
            success=result["success"],
            message=f"Self-healing completed for {request.component_name or 'all critical components'}",
            actions_taken=result["actions_taken"],
            results=result["results"],
            timestamp=datetime.now()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error triggering self-heal: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/dashboard",
    response_model=HealthDashboardResponse,
    summary="Get Health Dashboard",
    description="Retrieves comprehensive health dashboard data"
)
async def get_health_dashboard(
    engine=Depends(get_health_engine)
):
    """
    Get comprehensive health dashboard
    
    Returns:
    - Overall health status
    - Recent alerts (last 24 hours)
    - Top issues requiring attention
    - Resource utilization trends
    - Component status distribution
    - Uptime statistics
    """
    try:
        # Get health snapshot
        snapshot = await engine.get_health_snapshot()
        
        # Build overall health response
        components_list = []
        for comp_name, comp_health in snapshot.components.items():
            components_list.append(ComponentHealthResponse(
                component_name=comp_health.component_name,
                component_type=comp_health.component_type.value,
                status=comp_health.status.value,
                health_score=comp_health.health_score,
                metrics={k.value: v for k, v in comp_health.metrics.items()},
                issues=comp_health.issues,
                uptime_seconds=comp_health.uptime_seconds,
                error_count=comp_health.error_count,
                last_check=comp_health.last_check
            ))
        
        # Component summary
        status_counts = {}
        for comp in snapshot.components.values():
            status = comp.status.value
            status_counts[status] = status_counts.get(status, 0) + 1
        
        component_summary = {
            "total": len(snapshot.components),
            "healthy": status_counts.get("healthy", 0),
            "degraded": status_counts.get("degraded", 0),
            "critical": status_counts.get("critical", 0),
            "failed": status_counts.get("failed", 0)
        }
        
        # Recent anomalies
        recent_alerts = []
        for anomaly in snapshot.active_anomalies[:10]:  # Top 10
            recent_alerts.append(AnomalyResponse(
                anomaly_id=anomaly.anomaly_id,
                component_name=anomaly.component_name,
                anomaly_type=anomaly.anomaly_type.value,
                severity=anomaly.severity.value,
                detected_at=anomaly.detected_at,
                metric_type=anomaly.metric_type.value if anomaly.metric_type else None,
                current_value=anomaly.current_value,
                expected_value=anomaly.expected_value,
                deviation_percent=anomaly.deviation_percent,
                description=anomaly.description,
                confidence=anomaly.confidence
            ))
        
        # Top issues
        top_issues = []
        for diag in snapshot.active_diagnostics[:5]:  # Top 5
            top_issues.append(DiagnosticResponse(
                finding_id=diag.finding_id,
                category=diag.category.value,
                severity=diag.severity.value,
                root_cause=diag.root_cause,
                affected_components=diag.affected_components,
                impact_description=diag.impact_description,
                recommendations=diag.recommendations,
                confidence=diag.confidence,
                detected_at=diag.detected_at
            ))
        
        # Resource utilization
        system_metrics = {k.value: v for k, v in snapshot.system_metrics.items()}
        
        # Uptime stats
        uptime_stats = {
            "total_components": len(snapshot.components),
            "average_uptime_seconds": sum(c.uptime_seconds for c in snapshot.components.values()) / len(snapshot.components) if snapshot.components else 0,
            "max_uptime_seconds": max((c.uptime_seconds for c in snapshot.components.values()), default=0)
        }
        
        overall_health = PlatformHealthResponse(
            snapshot_time=snapshot.snapshot_time,
            overall_status=snapshot.overall_status.value,
            overall_health_score=snapshot.overall_health_score,
            component_summary=component_summary,
            components=components_list,
            active_anomalies=[],  # Not included in dashboard
            active_diagnostics=[],  # Not included in dashboard
            system_metrics=system_metrics
        )
        
        return HealthDashboardResponse(
            overall_health=overall_health,
            recent_alerts=recent_alerts,
            top_issues=top_issues,
            resource_utilization=system_metrics,
            component_status_distribution=status_counts,
            uptime_stats=uptime_stats
        )
        
    except Exception as e:
        logger.error(f"Error getting health dashboard: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/components/{component_name}",
    response_model=ComponentHealthResponse,
    summary="Get Component Health",
    description="Retrieves health status for a specific component"
)
async def get_component_health(
    component_name: str,
    engine=Depends(get_health_engine)
):
    """
    Get health status for a specific component
    
    Returns:
    - Component health status
    - Current metrics
    - Active issues
    - Error count
    - Uptime
    """
    try:
        component = engine.component_tracker.get_component_health(component_name)
        
        if not component:
            raise HTTPException(
                status_code=404,
                detail=f"Component '{component_name}' not found"
            )
        
        return ComponentHealthResponse(
            component_name=component.component_name,
            component_type=component.component_type.value,
            status=component.status.value,
            health_score=component.health_score,
            metrics={k.value: v for k, v in component.metrics.items()},
            issues=component.issues,
            uptime_seconds=component.uptime_seconds,
            error_count=component.error_count,
            last_check=component.last_check
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting component health: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/status",
    summary="Health Check",
    description="Simple health check endpoint"
)
async def health_check(engine=Depends(get_health_engine)):
    """
    Simple health check endpoint
    
    Returns:
    - Engine status
    - Is running
    - Monitored components count
    """
    try:
        snapshot = await engine.get_health_snapshot()
        
        return {
            "status": "healthy",
            "engine_running": engine.is_running,
            "components_monitored": len(snapshot.components),
            "overall_health": snapshot.overall_status.value,
            "overall_score": snapshot.overall_health_score,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error in health check: {e}")
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }


# ============================================================================
# ERROR HANDLERS (if needed at router level)
# ============================================================================

# Custom error handling can be added here if needed
