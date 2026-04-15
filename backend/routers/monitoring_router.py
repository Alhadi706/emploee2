"""
Monitoring & Observability Router
Created: March 5, 2026
Purpose: API endpoints for system metrics, alerts, and health monitoring
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from pydantic import BaseModel, Field
import uuid

from monitoring_engine import get_monitoring_engine, AlertSeverity, HealthStatus


# ============================================================================
# RESPONSE MODELS
# ============================================================================

class MetricStatsResponse(BaseModel):
    """Metric statistics response"""
    metric_type: str
    sample_count: int
    avg_value: float
    min_value: float
    max_value: float
    p50_value: Optional[float] = None
    p95_value: Optional[float] = None
    p99_value: Optional[float] = None
    start_time: datetime
    end_time: datetime


class TimeSeriesPoint(BaseModel):
    """Single point in time series"""
    timestamp: datetime
    value: float
    count: Optional[int] = None


class TimeSeriesResponse(BaseModel):
    """Time series data response"""
    metric_type: str
    component: Optional[str] = None
    endpoint: Optional[str] = None
    bucket_size: str
    data_points: List[TimeSeriesPoint]


class HealthCheckResponse(BaseModel):
    """Component health check response"""
    component: str
    status: str  # healthy, degraded, down
    last_check: datetime
    last_healthy: Optional[datetime] = None
    last_error: Optional[str] = None
    consecutive_failures: int = 0
    metadata: Dict[str, Any] = {}


class SystemHealthResponse(BaseModel):
    """Overall system health response"""
    overall_status: str
    checked_at: datetime
    components: List[HealthCheckResponse]
    degraded_components: List[str] = []
    down_components: List[str] = []


class AlertResponse(BaseModel):
    """Alert response"""
    alert_id: str
    metric_type: str
    severity: str
    current_value: float
    threshold_value: float
    message: str
    component: Optional[str] = None
    endpoint: Optional[str] = None
    status: str  # active, acknowledged, resolved
    triggered_at: datetime
    acknowledged_at: Optional[datetime] = None
    acknowledged_by: Optional[str] = None
    resolved_at: Optional[datetime] = None
    minutes_active: Optional[int] = None


class AcknowledgeAlertRequest(BaseModel):
    """Request to acknowledge an alert"""
    acknowledged_by: str = Field(..., description="User who acknowledges the alert")
    notes: Optional[str] = Field(None, description="Acknowledgment notes")


class ResolveAlertRequest(BaseModel):
    """Request to resolve an alert"""
    resolution_notes: str = Field(..., description="Resolution notes")


class EndpointMetrics(BaseModel):
    """Endpoint performance metrics"""
    endpoint: str
    request_count: int
    avg_response_time_ms: float
    max_response_time_ms: float
    p95_response_time_ms: Optional[float] = None
    error_count: int = 0
    error_rate_percent: float = 0.0


class ErrorRateMetrics(BaseModel):
    """Error rate by endpoint"""
    endpoint: str
    total_requests: int
    total_errors: int
    error_rate_percent: float


class DashboardResponse(BaseModel):
    """Combined dashboard data"""
    timestamp: datetime
    system_health: SystemHealthResponse
    active_alerts_count: int
    critical_alerts_count: int
    warning_alerts_count: int
    top_metrics: Dict[str, float]
    slowest_endpoints: List[EndpointMetrics]
    error_rates: List[ErrorRateMetrics]


# ============================================================================
# ROUTER
# ============================================================================

router = APIRouter(
    prefix="/api/v1/monitoring",
    tags=["monitoring", "observability"]
)


# ============================================================================
# METRICS ENDPOINTS
# ============================================================================

@router.get("/metrics", response_model=MetricStatsResponse)
async def get_metrics(
    request: Request,
    metric_type: str = Query(..., description="Type of metric to retrieve"),
    hours_back: int = Query(1, ge=1, le=168, description="Hours of data to analyze (1-168)"),
    tenant_id: Optional[str] = Query(None, description="Filter by tenant ID"),
    component: Optional[str] = Query(None, description="Filter by component"),
    endpoint: Optional[str] = Query(None, description="Filter by endpoint")
):
    """
    Get statistics for a specific metric type over a time window.
    
    Returns aggregated statistics including avg, min, max, and percentiles.
    """
    try:
        async with request.app.state.db_pool.acquire() as conn:
            # Build query with filters
            filters = ["metric_type = $1", "timestamp > NOW() - ($2 || ' hours')::INTERVAL"]
            params = [metric_type, hours_back]
            param_idx = 3
            
            if tenant_id:
                filters.append(f"tenant_id = ${param_idx}")
                params.append(uuid.UUID(tenant_id))
                param_idx += 1
            
            if component:
                filters.append(f"component = ${param_idx}")
                params.append(component)
                param_idx += 1
            
            if endpoint:
                filters.append(f"endpoint = ${param_idx}")
                params.append(endpoint)
                param_idx += 1
            
            where_clause = " AND ".join(filters)
            
            # Query statistics
            stats = await conn.fetchrow(f"""
                SELECT 
                    COUNT(*) as sample_count,
                    AVG(value) as avg_value,
                    MIN(value) as min_value,
                    MAX(value) as max_value,
                    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY value) as p50_value,
                    PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY value) as p95_value,
                    PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY value) as p99_value,
                    MIN(timestamp) as start_time,
                    MAX(timestamp) as end_time
                FROM system_metrics
                WHERE {where_clause}
            """, *params)
            
            if not stats or stats['sample_count'] == 0:
                raise HTTPException(status_code=404, detail="No metrics found for the specified criteria")
            
            return MetricStatsResponse(
                metric_type=metric_type,
                sample_count=stats['sample_count'],
                avg_value=float(stats['avg_value']),
                min_value=float(stats['min_value']),
                max_value=float(stats['max_value']),
                p50_value=float(stats['p50_value']) if stats['p50_value'] else None,
                p95_value=float(stats['p95_value']) if stats['p95_value'] else None,
                p99_value=float(stats['p99_value']) if stats['p99_value'] else None,
                start_time=stats['start_time'],
                end_time=stats['end_time']
            )
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve metrics: {str(e)}")


@router.get("/metrics/{metric_type}/timeseries", response_model=TimeSeriesResponse)
async def get_metric_timeseries(
    request: Request,
    metric_type: str,
    bucket_size: str = Query("5min", regex="^(1min|5min|15min|1hour|1day)$", description="Time bucket size"),
    hours_back: int = Query(24, ge=1, le=720, description="Hours of data to retrieve"),
    component: Optional[str] = Query(None, description="Filter by component"),
    endpoint: Optional[str] = Query(None, description="Filter by endpoint")
):
    """
    Get time-series data for a metric.
    
    Returns bucketed data points suitable for charting.
    """
    try:
        async with request.app.state.db_pool.acquire() as conn:
            # Map bucket_size to interval
            bucket_interval_map = {
                "1min": "1 minute",
                "5min": "5 minutes",
                "15min": "15 minutes",
                "1hour": "1 hour",
                "1day": "1 day"
            }
            interval = bucket_interval_map[bucket_size]
            
            # Build query
            filters = ["metric_type = $1", "timestamp > NOW() - ($2 || ' hours')::INTERVAL"]
            params = [metric_type, hours_back]
            param_idx = 3
            
            if component:
                filters.append(f"component = ${param_idx}")
                params.append(component)
                param_idx += 1
            
            if endpoint:
                filters.append(f"endpoint = ${param_idx}")
                params.append(endpoint)
                param_idx += 1
            
            where_clause = " AND ".join(filters)
            
            # Query time-series data
            rows = await conn.fetch(f"""
                SELECT 
                    date_trunc('{bucket_size.replace('min', ' minute').replace('hour', ' hour').replace('day', ' day')}', timestamp) as bucket,
                    AVG(value) as avg_value,
                    COUNT(*) as sample_count
                FROM system_metrics
                WHERE {where_clause}
                GROUP BY bucket
                ORDER BY bucket
            """, *params)
            
            data_points = [
                TimeSeriesPoint(
                    timestamp=row['bucket'],
                    value=float(row['avg_value']),
                    count=row['sample_count']
                )
                for row in rows
            ]
            
            return TimeSeriesResponse(
                metric_type=metric_type,
                component=component,
                endpoint=endpoint,
                bucket_size=bucket_size,
                data_points=data_points
            )
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve time series: {str(e)}")


@router.get("/metrics/endpoints", response_model=List[EndpointMetrics])
async def get_endpoint_metrics(
    request: Request,
    hours_back: int = Query(1, ge=1, le=168, description="Hours of data to analyze"),
    limit: int = Query(20, ge=1, le=100, description="Number of endpoints to return")
):
    """
    Get performance metrics for API endpoints.
    
    Returns slowest endpoints ordered by average response time.
    """
    try:
        async with request.app.state.db_pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT 
                    endpoint,
                    COUNT(*) as request_count,
                    AVG(value) as avg_response_time_ms,
                    MAX(value) as max_response_time_ms,
                    PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY value) as p95_response_time_ms
                FROM system_metrics
                WHERE metric_type = 'api_response_time'
                AND timestamp > NOW() - ($1 || ' hours')::INTERVAL
                AND endpoint IS NOT NULL
                GROUP BY endpoint
                ORDER BY avg_response_time_ms DESC
                LIMIT $2
            """, hours_back, limit)
            
            # Get error counts
            error_counts = await conn.fetch("""
                SELECT 
                    endpoint,
                    SUM(value) as error_count
                FROM system_metrics
                WHERE metric_type = 'api_error_count'
                AND timestamp > NOW() - ($1 || ' hours')::INTERVAL
                AND endpoint IS NOT NULL
                GROUP BY endpoint
            """, hours_back)
            
            error_map = {row['endpoint']: int(row['error_count']) for row in error_counts}
            
            return [
                EndpointMetrics(
                    endpoint=row['endpoint'],
                    request_count=row['request_count'],
                    avg_response_time_ms=float(row['avg_response_time_ms']),
                    max_response_time_ms=float(row['max_response_time_ms']),
                    p95_response_time_ms=float(row['p95_response_time_ms']) if row['p95_response_time_ms'] else None,
                    error_count=error_map.get(row['endpoint'], 0),
                    error_rate_percent=(error_map.get(row['endpoint'], 0) / row['request_count'] * 100) if row['request_count'] > 0 else 0
                )
                for row in rows
            ]
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve endpoint metrics: {str(e)}")


@router.get("/metrics/errors", response_model=List[ErrorRateMetrics])
async def get_error_rates(
    request: Request,
    hours_back: int = Query(1, ge=1, le=168, description="Hours of data to analyze"),
    min_requests: int = Query(10, ge=1, description="Minimum requests to include endpoint")
):
    """
    Get error rates by endpoint.
    
    Returns endpoints ordered by error rate percentage.
    """
    try:
        async with request.app.state.db_pool.acquire() as conn:
            rows = await conn.fetch("""
                WITH request_counts AS (
                    SELECT 
                        endpoint,
                        SUM(value) as total_requests
                    FROM system_metrics
                    WHERE metric_type = 'api_request_count'
                    AND timestamp > NOW() - ($1 || ' hours')::INTERVAL
                    AND endpoint IS NOT NULL
                    GROUP BY endpoint
                    HAVING SUM(value) >= $2
                ),
                error_counts AS (
                    SELECT 
                        endpoint,
                        SUM(value) as total_errors
                    FROM system_metrics
                    WHERE metric_type = 'api_error_count'
                    AND timestamp > NOW() - ($1 || ' hours')::INTERVAL
                    AND endpoint IS NOT NULL
                    GROUP BY endpoint
                )
                SELECT 
                    rc.endpoint,
                    rc.total_requests::INT,
                    COALESCE(ec.total_errors, 0)::INT as total_errors,
                    (COALESCE(ec.total_errors, 0) / rc.total_requests * 100) as error_rate_percent
                FROM request_counts rc
                LEFT JOIN error_counts ec ON rc.endpoint = ec.endpoint
                ORDER BY error_rate_percent DESC
            """, hours_back, min_requests)
            
            return [
                ErrorRateMetrics(
                    endpoint=row['endpoint'],
                    total_requests=row['total_requests'],
                    total_errors=row['total_errors'],
                    error_rate_percent=float(row['error_rate_percent'])
                )
                for row in rows
            ]
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve error rates: {str(e)}")


# ============================================================================
# HEALTH ENDPOINTS
# ============================================================================

@router.get("/health", response_model=SystemHealthResponse)
async def get_system_health(request: Request):
    """
    Get overall system health status.
    
    Returns health status for all monitored components.
    """
    try:
        async with request.app.state.db_pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT 
                    component,
                    status,
                    last_check,
                    last_healthy,
                    last_error,
                    consecutive_failures,
                    metadata
                FROM system_health_status
                ORDER BY 
                    CASE status
                        WHEN 'down' THEN 1
                        WHEN 'degraded' THEN 2
                        WHEN 'healthy' THEN 3
                    END,
                    last_check DESC
            """)
            
            components = [
                HealthCheckResponse(
                    component=row['component'],
                    status=row['status'],
                    last_check=row['last_check'],
                    last_healthy=row['last_healthy'],
                    last_error=row['last_error'],
                    consecutive_failures=row['consecutive_failures'],
                    metadata=row['metadata'] or {}
                )
                for row in rows
            ]
            
            # Determine overall status
            down_components = [c.component for c in components if c.status == 'down']
            degraded_components = [c.component for c in components if c.status == 'degraded']
            
            if down_components:
                overall_status = 'down'
            elif degraded_components:
                overall_status = 'degraded'
            else:
                overall_status = 'healthy'
            
            return SystemHealthResponse(
                overall_status=overall_status,
                checked_at=datetime.utcnow(),
                components=components,
                degraded_components=degraded_components,
                down_components=down_components
            )
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve system health: {str(e)}")


@router.get("/health/{component}", response_model=HealthCheckResponse)
async def get_component_health(request: Request, component: str):
    """
    Get health status for a specific component.
    """
    try:
        async with request.app.state.db_pool.acquire() as conn:
            row = await conn.fetchrow("""
                SELECT 
                    component, status, last_check, last_healthy,
                    last_error, consecutive_failures, metadata
                FROM system_health_status
                WHERE component = $1
            """, component)
            
            if not row:
                raise HTTPException(status_code=404, detail=f"Component '{component}' not found")
            
            return HealthCheckResponse(
                component=row['component'],
                status=row['status'],
                last_check=row['last_check'],
                last_healthy=row['last_healthy'],
                last_error=row['last_error'],
                consecutive_failures=row['consecutive_failures'],
                metadata=row['metadata'] or {}
            )
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve component health: {str(e)}")


# ============================================================================
# ALERT ENDPOINTS
# ============================================================================

@router.get("/alerts", response_model=List[AlertResponse])
async def get_alerts(
    request: Request,
    status: Optional[str] = Query(None, regex="^(active|acknowledged|resolved)$", description="Filter by status"),
    severity: Optional[str] = Query(None, regex="^(warning|critical)$", description="Filter by severity"),
    hours_back: int = Query(24, ge=1, le=720, description="Hours of history to retrieve"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum alerts to return")
):
    """
    Get system alerts.
    
    Returns active and historical alerts with optional filtering.
    """
    try:
        async with request.app.state.db_pool.acquire() as conn:
            # Build query with filters
            filters = ["triggered_at > NOW() - ($1 || ' hours')::INTERVAL"]
            params = [hours_back]
            param_idx = 2
            
            if status:
                filters.append(f"status = ${param_idx}")
                params.append(status)
                param_idx += 1
            
            if severity:
                filters.append(f"severity = ${param_idx}")
                params.append(severity)
                param_idx += 1
            
            where_clause = " AND ".join(filters)
            params.append(limit)
            
            rows = await conn.fetch(f"""
                SELECT 
                    alert_id, metric_type, severity, current_value,
                    threshold_value, message, component, endpoint,
                    status, triggered_at, acknowledged_at, acknowledged_by,
                    resolved_at,
                    EXTRACT(EPOCH FROM (NOW() - triggered_at))/60 as minutes_active
                FROM alert_history
                WHERE {where_clause}
                ORDER BY 
                    CASE severity
                        WHEN 'critical' THEN 1
                        WHEN 'warning' THEN 2
                    END,
                    triggered_at DESC
                LIMIT ${param_idx}
            """, *params)
            
            return [
                AlertResponse(
                    alert_id=str(row['alert_id']),
                    metric_type=row['metric_type'],
                    severity=row['severity'],
                    current_value=float(row['current_value']),
                    threshold_value=float(row['threshold_value']),
                    message=row['message'],
                    component=row['component'],
                    endpoint=row['endpoint'],
                    status=row['status'],
                    triggered_at=row['triggered_at'],
                    acknowledged_at=row['acknowledged_at'],
                    acknowledged_by=row['acknowledged_by'],
                    resolved_at=row['resolved_at'],
                    minutes_active=int(row['minutes_active']) if row['minutes_active'] else None
                )
                for row in rows
            ]
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve alerts: {str(e)}")


@router.post("/alerts/{alert_id}/acknowledge", response_model=AlertResponse)
async def acknowledge_alert(
    request: Request,
    alert_id: str,
    body: AcknowledgeAlertRequest
):
    """
    Acknowledge an alert.
    
    Marks the alert as acknowledged by a specific user.
    """
    try:
        async with request.app.state.db_pool.acquire() as conn:
            # Update alert
            row = await conn.fetchrow("""
                UPDATE alert_history
                SET 
                    status = 'acknowledged',
                    acknowledged_at = NOW(),
                    acknowledged_by = $2
                WHERE alert_id = $1
                AND status = 'active'
                RETURNING 
                    alert_id, metric_type, severity, current_value,
                    threshold_value, message, component, endpoint,
                    status, triggered_at, acknowledged_at, acknowledged_by,
                    resolved_at
            """, uuid.UUID(alert_id), body.acknowledged_by)
            
            if not row:
                raise HTTPException(status_code=404, detail="Alert not found or already acknowledged")
            
            return AlertResponse(
                alert_id=str(row['alert_id']),
                metric_type=row['metric_type'],
                severity=row['severity'],
                current_value=float(row['current_value']),
                threshold_value=float(row['threshold_value']),
                message=row['message'],
                component=row['component'],
                endpoint=row['endpoint'],
                status=row['status'],
                triggered_at=row['triggered_at'],
                acknowledged_at=row['acknowledged_at'],
                acknowledged_by=row['acknowledged_by'],
                resolved_at=row['resolved_at']
            )
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to acknowledge alert: {str(e)}")


@router.post("/alerts/{alert_id}/resolve", response_model=AlertResponse)
async def resolve_alert(
    request: Request,
    alert_id: str,
    body: ResolveAlertRequest
):
    """
    Resolve an alert.
    
    Marks the alert as resolved with resolution notes.
    """
    try:
        async with request.app.state.db_pool.acquire() as conn:
            # Update alert
            row = await conn.fetchrow("""
                UPDATE alert_history
                SET 
                    status = 'resolved',
                    resolved_at = NOW(),
                    resolution_notes = $2
                WHERE alert_id = $1
                AND status IN ('active', 'acknowledged')
                RETURNING 
                    alert_id, metric_type, severity, current_value,
                    threshold_value, message, component, endpoint,
                    status, triggered_at, acknowledged_at, acknowledged_by,
                    resolved_at
            """, uuid.UUID(alert_id), body.resolution_notes)
            
            if not row:
                raise HTTPException(status_code=404, detail="Alert not found or already resolved")
            
            return AlertResponse(
                alert_id=str(row['alert_id']),
                metric_type=row['metric_type'],
                severity=row['severity'],
                current_value=float(row['current_value']),
                threshold_value=float(row['threshold_value']),
                message=row['message'],
                component=row['component'],
                endpoint=row['endpoint'],
                status=row['status'],
                triggered_at=row['triggered_at'],
                acknowledged_at=row['acknowledged_at'],
                acknowledged_by=row['acknowledged_by'],
                resolved_at=row['resolved_at']
            )
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to resolve alert: {str(e)}")


# ============================================================================
# DASHBOARD ENDPOINT
# ============================================================================

@router.get("/dashboard", response_model=DashboardResponse)
async def get_dashboard_data(
    request: Request,
    hours_back: int = Query(1, ge=1, le=168, description="Hours of data for metrics")
):
    """
    Get combined dashboard data.
    
    Returns system health, alert counts, top metrics, and performance data.
    """
    try:
        # Get system health
        health = await get_system_health(request)
        
        async with request.app.state.db_pool.acquire() as conn:
            # Get alert counts
            alert_counts = await conn.fetchrow("""
                SELECT 
                    COUNT(*) FILTER (WHERE status = 'active') as active_count,
                    COUNT(*) FILTER (WHERE status = 'active' AND severity = 'critical') as critical_count,
                    COUNT(*) FILTER (WHERE status = 'active' AND severity = 'warning') as warning_count
                FROM alert_history
            """)
            
            # Get top metrics
            top_metrics_rows = await conn.fetch("""
                SELECT metric_type, AVG(value) as avg_value
                FROM system_metrics
                WHERE timestamp > NOW() - ($1 || ' hours')::INTERVAL
                AND metric_type IN (
                    'api_response_time', 'api_error_rate', 'cpu_usage',
                    'memory_usage', 'db_connection_pool_utilization'
                )
                GROUP BY metric_type
            """, hours_back)
            
            top_metrics = {row['metric_type']: float(row['avg_value']) for row in top_metrics_rows}
        
        # Get slowest endpoints
        slowest_endpoints = await get_endpoint_metrics(request, hours_back=hours_back, limit=5)
        
        # Get error rates
        error_rates = await get_error_rates(request, hours_back=hours_back, min_requests=10)
        
        return DashboardResponse(
            timestamp=datetime.utcnow(),
            system_health=health,
            active_alerts_count=alert_counts['active_count'],
            critical_alerts_count=alert_counts['critical_count'],
            warning_alerts_count=alert_counts['warning_count'],
            top_metrics=top_metrics,
            slowest_endpoints=slowest_endpoints[:5],
            error_rates=error_rates[:10]
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve dashboard data: {str(e)}")
