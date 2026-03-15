# Observability & Monitoring System - Examples & Usage Guide

**Created:** March 5, 2026  
**Purpose:** Comprehensive guide for using the observability and monitoring layer to track system health, performance, and usage metrics.

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Quick Start](#quick-start)
3. [Example 1: Recording Metrics Programmatically](#example-1-recording-metrics-programmatically)
4. [Example 2: Using Tracking Decorators](#example-2-using-tracking-decorators)
5. [Example 3: Dashboard Queries](#example-3-dashboard-queries)
6. [Example 4: Alert Configuration](#example-4-alert-configuration)
7. [Example 5: Health Check Monitoring](#example-5-health-check-monitoring)
8. [Example 6: Performance Analysis Workflow](#example-6-performance-analysis-workflow)
9. [Grafana/Prometheus Integration](#grafanaprometheus-integration)
10. [Best Practices](#best-practices)

---

## Architecture Overview

### System Components

```
┌─────────────────────────────────────────────────────────────┐
│                    Application Layer                        │
│  (FastAPI endpoints, business logic, background workers)   │
└─────────────────┬─────────────────────────────┬─────────────┘
                  │                             │
                  │                             │
         ┌────────▼────────┐         ┌─────────▼────────┐
         │ Monitoring      │         │ Tracking         │
         │ Engine          │         │ Decorators       │
         │                 │         │                  │
         │ • MetricCollector│         │ @track_api_call │
         │ • AlertManager   │         │ @track_db_query │
         │ • HealthChecker  │         │ @track_llm      │
         └────────┬─────────┘         └─────────┬────────┘
                  │                             │
                  └─────────────┬───────────────┘
                                │
                    ┌───────────▼──────────┐
                    │   Database Layer     │
                    │  (PostgreSQL Pool)   │
                    │                      │
                    │ • system_metrics     │
                    │ • alert_history      │
                    │ • health_status      │
                    │ • aggregations       │
                    └───────────┬──────────┘
                                │
                    ┌───────────▼──────────┐
                    │  API Endpoints       │
                    │  /api/v1/system/*    │
                    │                      │
                    │ • GET /metrics       │
                    │ • GET /health        │
                    │ • GET /alerts        │
                    │ • GET /dashboard     │
                    └──────────────────────┘
```

### Metric Categories (7 Total)

| Category      | Description                               | Example Metrics                                    |
|---------------|-------------------------------------------|----------------------------------------------------|
| **Performance** | Response times, query durations          | api_response_time, db_query_time, llm_response_time |
| **Usage**       | Request counts, user activity            | api_request_count, conversation_volume, active_users |
| **Errors**      | Error counts and rates                   | api_error_count, api_error_rate, failed_operations |
| **Resources**   | CPU, memory, disk, connections           | cpu_usage, memory_usage, db_connection_pool_utilization |
| **Business**    | Domain-specific metrics                  | operation_completion_rate, forecast_accuracy |
| **Health**      | Service status, uptime                   | uptime, health_check_status, event_processing_lag |
| **Security**    | Authentication, suspicious activity      | failed_login_count, invalid_token_count |

---

## Quick Start

### 1. Deploy Database Schema

```bash
cd /home/alhadi/digital_employees/backend
psql -U digital -d digital_employees -f schema_observability_monitoring.sql
```

### 2. Verify System Startup

When the application starts, you should see:

```
📊 [7/7] Initializing Observability & Monitoring System...
  ✓ Monitoring engine initialized
  ✓ Background monitoring tasks started
  ✅ Observability & Monitoring System ready
```

### 3. Test API Endpoint

```bash
# Get metrics for API response time (last hour)
curl http://localhost:8002/api/v1/system/metrics?metric_type=api_response_time&hours_back=1

# Get system health
curl http://localhost:8002/api/v1/system/health

# Get active alerts
curl http://localhost:8002/api/v1/system/alerts?status=active
```

---

## Example 1: Recording Metrics Programmatically

### Scenario: Track Custom Business Metrics

```python
from monitoring_engine import get_monitoring_engine

async def process_infrastructure_report(project_id: str, user_id: str):
    """Process infrastructure report with metric tracking"""
    monitoring = get_monitoring_engine()
    
    # Track report generation start
    await monitoring.increment_counter(
        'report_generation_count',
        component='reports',
        operation='generate_infrastructure_report',
        dimensions={
            'project_id': project_id,
            'user_id': user_id,
            'report_type': 'infrastructure'
        }
    )
    
    start_time = time.time()
    
    try:
        # Generate report (business logic)
        report = await generate_report(project_id)
        
        # Track success
        duration_seconds = time.time() - start_time
        await monitoring.record_metric(
            'report_generation_time',
            duration_seconds * 1000,  # Convert to ms
            component='reports',
            operation='generate_infrastructure_report',
            dimensions={'status': 'success', 'project_id': project_id}
        )
        
        return report
        
    except Exception as e:
        # Track error
        duration_seconds = time.time() - start_time
        await monitoring.record_error(
            e,
            component='reports',
            operation='generate_infrastructure_report',
            project_id=project_id,
            error_stage='generation'
        )
        
        await monitoring.record_metric(
            'report_generation_time',
            duration_seconds * 1000,
            component='reports',
            dimensions={'status': 'failed', 'project_id': project_id}
        )
        
        raise
```

### Scenario: Track GIS Processing Metrics

```python
async def process_spatial_analysis(geometry_data: dict):
    """Track spatial analysis performance"""
    monitoring = get_monitoring_engine()
    
    # Use context manager for automatic timing
    async with monitoring.track_time(
        'gis_spatial_analysis_time',
        component='gis_engine',
        operation='spatial_intersection',
        dimensions={'geometry_type': geometry_data['type']}
    ):
        # Perform spatial analysis
        result = await spatial_engine.intersect(geometry_data)
    
    # Track result size
    await monitoring.record_metric(
        'gis_result_feature_count',
        len(result['features']),
        component='gis_engine',
        dimensions={'geometry_type': geometry_data['type']}
    )
    
    return result
```

---

## Example 2: Using Tracking Decorators

### Auto-Track API Endpoints

```python
from monitoring_engine import track_api_metrics
from fastapi import APIRouter

router = APIRouter()

@router.get("/projects")
@track_api_metrics('/api/v1/projects')
async def get_projects(tenant_id: str):
    """
    Automatically tracks:
    - api_request_count
    - api_response_time
    - api_success_count (or api_error_count if exception)
    """
    projects = await db.fetch("SELECT * FROM projects WHERE tenant_id = $1", tenant_id)
    return projects
```

### Custom Tracking Decorator

```python
from functools import wraps
import time

def track_database_operation(operation_name: str):
    """Decorator to track database operations"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            monitoring = get_monitoring_engine()
            
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                
                # Track success
                duration_ms = (time.time() - start_time) * 1000
                await monitoring.record_metric(
                    'db_query_time',
                    duration_ms,
                    component='database',
                    operation=operation_name,
                    dimensions={'status': 'success'}
                )
                
                return result
                
            except Exception as e:
                # Track error
                duration_ms = (time.time() - start_time) * 1000
                await monitoring.record_metric(
                    'db_query_time',
                    duration_ms,
                    component='database',
                    operation=operation_name,
                    dimensions={'status': 'error'}
                )
                await monitoring.record_error(
                    e,
                    component='database',
                    operation=operation_name
                )
                raise
        
        return wrapper
    return decorator

# Usage
@track_database_operation('fetch_maintenance_alerts')
async def get_maintenance_alerts(municipality_id: str):
    async with db_pool.acquire() as conn:
        return await conn.fetch(
            "SELECT * FROM maintenance_alerts WHERE municipality_id = $1",
            municipality_id
        )
```

---

## Example 3: Dashboard Queries

### SQL Query: Last Hour Performance Summary

```sql
-- Get performance summary for last hour
SELECT 
    metric_type,
    COUNT(*) as sample_count,
    ROUND(AVG(value)::numeric, 2) as avg_value,
    ROUND(MIN(value)::numeric, 2) as min_value,
    ROUND(MAX(value)::numeric, 2) as max_value,
    ROUND(PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY value)::numeric, 2) as p95_value
FROM system_metrics
WHERE timestamp > NOW() - INTERVAL '1 hour'
AND metric_type IN (
    'api_response_time',
    'db_query_time',
    'cpu_usage',
    'memory_usage',
    'db_connection_pool_utilization'
)
GROUP BY metric_type
ORDER BY metric_type;
```

**Sample Output:**
```
    metric_type              | sample_count | avg_value | min_value | max_value | p95_value 
-----------------------------+--------------+-----------+-----------+-----------+-----------
 api_response_time           |         3421 |    125.34 |     18.50 |   2891.20 |    450.75
 cpu_usage                   |           60 |     42.30 |     28.10 |     67.80 |     65.20
 db_connection_pool_utilization |        60 |     35.20 |     15.00 |     58.30 |     55.10
 db_query_time               |         8943 |     18.92 |      1.20 |    456.80 |     89.50
 memory_usage                |           60 |     68.50 |     65.20 |     72.30 |     71.80
```

### API Query: Get Metrics via REST API

```bash
# Get API response time statistics (last 24 hours)
curl "http://localhost:8002/api/v1/system/metrics?metric_type=api_response_time&hours_back=24" | jq .

# Response:
{
  "metric_type": "api_response_time",
  "sample_count": 82105,
  "avg_value": 132.45,
  "min_value": 15.20,
  "max_value": 3821.50,
  "p50_value": 98.30,
  "p95_value": 412.80,
  "p99_value": 1205.60,
  "start_time": "2026-03-04T08:30:00Z",
  "end_time": "2026-03-05T08:30:00Z"
}
```

### Time Series Data for Charts

```bash
# Get time series data (5-minute buckets, last 6 hours)
curl "http://localhost:8002/api/v1/system/metrics/api_response_time/timeseries?bucket_size=5min&hours_back=6" | jq .

# Response:
{
  "metric_type": "api_response_time",
  "bucket_size": "5min",
  "data_points": [
    {
      "timestamp": "2026-03-05T02:30:00Z",
      "value": 125.34,
      "count": 412
    },
    {
      "timestamp": "2026-03-05T02:35:00Z",
      "value": 138.92,
      "count": 398
    },
    ...
  ]
}
```

### Slowest Endpoints Analysis

```sql
-- Find slowest endpoints (last 24 hours)
SELECT 
    endpoint,
    COUNT(*) as request_count,
    ROUND(AVG(value)::numeric, 2) as avg_response_time_ms,
    ROUND(MAX(value)::numeric, 2) as max_response_time_ms,
    ROUND(PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY value)::numeric, 2) as p95_response_time_ms
FROM system_metrics
WHERE metric_type = 'api_response_time'
AND timestamp > NOW() - INTERVAL '24 hours'
AND endpoint IS NOT NULL
GROUP BY endpoint
HAVING COUNT(*) > 100  -- At least 100 requests
ORDER BY avg_response_time_ms DESC
LIMIT 10;
```

### Error Rate by Endpoint

```sql
-- Calculate error rate by endpoint (last 24 hours)
WITH request_counts AS (
    SELECT 
        endpoint,
        SUM(value) as total_requests
    FROM system_metrics
    WHERE metric_type = 'api_request_count'
    AND timestamp > NOW() - INTERVAL '24 hours'
    AND endpoint IS NOT NULL
    GROUP BY endpoint
),
error_counts AS (
    SELECT 
        endpoint,
        SUM(value) as total_errors
    FROM system_metrics
    WHERE metric_type = 'api_error_count'
    AND timestamp > NOW() - INTERVAL '24 hours'
    AND endpoint IS NOT NULL
    GROUP BY endpoint
)
SELECT 
    rc.endpoint,
    rc.total_requests::INT,
    COALESCE(ec.total_errors, 0)::INT as total_errors,
    ROUND((COALESCE(ec.total_errors, 0) / rc.total_requests * 100)::numeric, 2) as error_rate_percent
FROM request_counts rc
LEFT JOIN error_counts ec ON rc.endpoint = ec.endpoint
WHERE rc.total_requests >= 100  -- Minimum requests threshold
ORDER BY error_rate_percent DESC
LIMIT 10;
```

---

## Example 4: Alert Configuration

### View Current Alert Thresholds

```sql
SELECT 
    metric_type,
    warning_threshold,
    warning_operator,
    critical_threshold,
    critical_operator,
    evaluation_window_minutes,
    is_active
FROM alert_thresholds
WHERE is_active = true
ORDER BY metric_type;
```

**Current Default Thresholds:**

| Metric | Warning | Critical | Window | Purpose |
|--------|---------|----------|--------|---------|
| api_response_time | > 1000ms | > 3000ms | 5 min | Detect slow API responses |
| api_error_rate | > 5% | > 10% | 5 min | Detect high error rates |
| cpu_usage | > 80% | > 95% | 5 min | Prevent CPU overload |
| memory_usage | > 80% | > 95% | 5 min | Prevent memory exhaustion |
| db_connection_pool_utilization | > 80% | > 95% | 5 min | Prevent connection exhaustion |
| event_processing_lag | > 60s | > 300s | 5 min | Detect event bus backup |
| failed_login_count | > 10 | > 50 | 5 min | Detect brute force attacks |

### Add Custom Alert Threshold

```sql
-- Add alert for slow GIS processing
INSERT INTO alert_thresholds (
    metric_type,
    warning_threshold,
    warning_operator,
    critical_threshold,
    critical_operator,
    evaluation_window_minutes,
    consecutive_breaches,
    alert_cooldown_minutes,
    notification_channels,
    is_active
) VALUES (
    'gis_spatial_analysis_time',
    5000.0,          -- Warning: > 5 seconds
    '>',
    15000.0,         -- Critical: > 15 seconds
    '>',
    10,              -- Evaluate over 10 minute window
    3,               -- Alert after 3 consecutive breaches
    30,              -- Wait 30 minutes between alerts
    '["email", "slack"]'::jsonb,
    true
);
```

### View Active Alerts

```sql
-- Get all active alerts
SELECT 
    alert_id,
    metric_type,
    severity,
    current_value,
    threshold_value,
    message,
    component,
    endpoint,
    triggered_at,
    EXTRACT(EPOCH FROM (NOW() - triggered_at))/60 as minutes_active
FROM alert_history
WHERE status = 'active'
ORDER BY 
    CASE severity
        WHEN 'critical' THEN 1
        WHEN 'warning' THEN 2
    END,
    triggered_at DESC;
```

### Acknowledge Alert (via API)

```bash
# Acknowledge alert
curl -X POST http://localhost:8002/api/v1/system/alerts/{alert_id}/acknowledge \
  -H "Content-Type: application/json" \
  -d '{
    "acknowledged_by": "admin@example.com",
    "notes": "Investigating high response time on /api/v1/reports endpoint"
  }'
```

### Resolve Alert (via API)

```bash
# Resolve alert
curl -X POST http://localhost:8002/api/v1/system/alerts/{alert_id}/resolve \
  -H "Content-Type: application/json" \
  -d '{
    "resolution_notes": "Optimized database query, added missing index on reports.project_id"
  }'
```

---

## Example 5: Health Check Monitoring

### View System Health Dashboard

```bash
# Get overall system health
curl http://localhost:8002/api/v1/system/health | jq .

# Response:
{
  "overall_status": "healthy",
  "checked_at": "2026-03-05T08:30:00Z",
  "components": [
    {
      "component": "api_server",
      "status": "healthy",
      "last_check": "2026-03-05T08:29:45Z",
      "last_healthy": "2026-03-05T08:29:45Z",
      "consecutive_failures": 0,
      "metadata": {
        "error_rate_percent": 0.8
      }
    },
    {
      "component": "database",
      "status": "healthy",
      "last_check": "2026-03-05T08:29:45Z",
      "last_healthy": "2026-03-05T08:29:45Z",
      "consecutive_failures": 0,
      "metadata": {
        "pool_utilization": 42.5,
        "active_connections": 17
      }
    },
    {
      "component": "event_bus",
      "status": "degraded",
      "last_check": "2026-03-05T08:29:45Z",
      "last_healthy": "2026-03-05T08:20:12Z",
      "consecutive_failures": 2,
      "metadata": {
        "old_pending_events": 125
      }
    }
  ],
  "degraded_components": ["event_bus"],
  "down_components": []
}
```

### Check Specific Component Health

```bash
# Check database health
curl http://localhost:8002/api/v1/system/health/database | jq .
```

### SQL Query: Component Health History

```sql
-- Get health status history (last 24 hours)
SELECT 
    component,
    status,
    last_check,
    last_healthy,
    consecutive_failures,
    metadata
FROM system_health_status
ORDER BY 
    CASE status
        WHEN 'down' THEN 1
        WHEN 'degraded' THEN 2
        WHEN 'healthy' THEN 3
    END,
    last_check DESC;
```

---

## Example 6: Performance Analysis Workflow

### Workflow: Investigate Slow API Endpoint

#### Step 1: Identify Slow Endpoints

```bash
curl "http://localhost:8002/api/v1/system/metrics/endpoints?hours_back=24&limit=10" | jq .
```

**Result:** `/api/v1/reports/generate` has p95 response time of 4.2 seconds

#### Step 2: Get Detailed Metrics

```bash
curl "http://localhost:8002/api/v1/system/metrics?metric_type=api_response_time&hours_back=24&endpoint=/api/v1/reports/generate" | jq .
```

**Analysis:**
- Average: 1850ms
- p95: 4200ms
- p99: 8900ms
- Sample count: 3,421

#### Step 3: Check Time Series for Trends

```bash
curl "http://localhost:8002/api/v1/system/metrics/api_response_time/timeseries?bucket_size=1hour&hours_back=24&endpoint=/api/v1/reports/generate" | jq .
```

**Finding:** Response time increased from 800ms to 1850ms after 14:00 yesterday

#### Step 4: Check Database Query Performance

```sql
-- Check database query times around the same period
SELECT 
    DATE_TRUNC('hour', timestamp) as hour,
    COUNT(*) as query_count,
    ROUND(AVG(value)::numeric, 2) as avg_query_time_ms,
    ROUND(PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY value)::numeric, 2) as p95_query_time_ms
FROM system_metrics
WHERE metric_type = 'db_query_time'
AND timestamp > NOW() - INTERVAL '24 hours'
GROUP BY hour
ORDER BY hour;
```

**Finding:** Database query time also increased at the same time

#### Step 5: Check Resource Usage

```sql
-- Check CPU and memory usage
SELECT 
    DATE_TRUNC('hour', timestamp) as hour,
    metric_type,
    ROUND(AVG(value)::numeric, 2) as avg_value,
    ROUND(MAX(value)::numeric, 2) as max_value
FROM system_metrics
WHERE metric_type IN ('cpu_usage', 'memory_usage', 'db_connection_pool_utilization')
AND timestamp > NOW() - INTERVAL '24 hours'
GROUP BY hour, metric_type
ORDER BY hour, metric_type;
```

**Finding:** Database connection pool utilization increased to 85%

#### Step 6: Root Cause & Resolution

**Root Cause:** Database connection pool exhaustion due to increased report generation load

**Resolution:**
1. Increase database connection pool size from 40 to 80
2. Add query result caching for frequently requested reports
3. Optimize slow SQL queries (add missing indexes)

#### Step 7: Verify Fix

```bash
# Monitor metrics after fix deployment
curl "http://localhost:8002/api/v1/system/metrics?metric_type=api_response_time&hours_back=1&endpoint=/api/v1/reports/generate" | jq .
```

**Result:** Average response time reduced to 420ms (77% improvement)

---

## Grafana/Prometheus Integration

### Prometheus Metrics Exposition

Create `/api/v1/system/metrics/prometheus` endpoint to expose metrics in Prometheus format:

```python
from fastapi import APIRouter, Request
from fastapi.responses import PlainTextResponse

@router.get("/metrics/prometheus", response_class=PlainTextResponse)
async def prometheus_metrics(request: Request):
    """Expose metrics in Prometheus format"""
    async with request.app.state.db_pool.acquire() as conn:
        # Get latest metrics (last 5 minutes)
        rows = await conn.fetch("""
            SELECT 
                metric_type,
                component,
                endpoint,
                AVG(value) as avg_value
            FROM system_metrics
            WHERE timestamp > NOW() - INTERVAL '5 minutes'
            GROUP BY metric_type, component, endpoint
        """)
        
        # Convert to Prometheus format
        lines = []
        for row in rows:
            metric_name = row['metric_type']
            labels = []
            if row['component']:
                labels.append(f'component="{row["component"]}"')
            if row['endpoint']:
                labels.append(f'endpoint="{row["endpoint"]}"')
            
            label_str = "{" + ",".join(labels) + "}" if labels else ""
            lines.append(f'{metric_name}{label_str} {row["avg_value"]}')
        
        return "\n".join(lines)
```

### Prometheus Scrape Configuration

Add to `prometheus.yml`:

```yaml
scrape_configs:
  - job_name: 'digital_employees'
    scrape_interval: 60s
    static_configs:
      - targets: ['localhost:8002']
    metrics_path: '/api/v1/system/metrics/prometheus'
```

### Grafana Dashboard JSON

Create dashboard with panels:

**Panel 1: API Response Time**
```json
{
  "title": "API Response Time (p95)",
  "targets": [
    {
      "expr": "api_response_time{quantile=\"0.95\"}"
    }
  ],
  "yAxis": {
    "label": "Milliseconds"
  }
}
```

**Panel 2: System Resource Usage**
```json
{
  "title": "System Resources",
  "targets": [
    {"expr": "cpu_usage", "legendFormat": "CPU"},
    {"expr": "memory_usage", "legendFormat": "Memory"}
  ],
  "yAxis": {
    "label": "Percent",
    "max": 100
  }
}
```

---

## Best Practices

### 1. Metric Naming Conventions

**Format:** `{category}_{entity}_{measurement}_{unit}`

Examples:
- ✅ `api_response_time_ms`
- ✅ `db_connection_pool_utilization_percent`
- ✅ `gis_feature_count`
- ❌ `response_time` (too generic)
- ❌ `APITime` (inconsistent casing)

### 2. Use Dimensions for Context

Always include relevant dimensions:

```python
await monitoring.record_metric(
    'api_response_time',
    duration_ms,
    endpoint='/api/v1/reports',
    component='api_server',
    dimensions={
        'tenant_id': tenant_id,
        'user_role': user_role,
        'report_type': 'infrastructure',
        'data_source': 'postgresql'
    }
)
```

### 3. Alert Threshold Guidelines

| Severity | Use Case | Response Time |
|----------|----------|---------------|
| **Warning** | Potential issue | Within 30 minutes |
| **Critical** | Service degradation | Immediate (< 5 minutes) |

**Warning thresholds:** Set to catch issues before they impact users  
**Critical thresholds:** Set to indicate actual service degradation

### 4. Metric Retention Strategy

| Aggregation Level | Retention Period | Use Case |
|-------------------|------------------|----------|
| Raw metrics | 7 days | Recent troubleshooting |
| 5-minute aggregates | 30 days | Short-term trends |
| 1-hour aggregates | 90 days | Medium-term analysis |
| 1-day aggregates | 1 year | Long-term trends |

### 5. Performance Optimization

**Batch Metric Recording:**
```python
# Good: Use batch recording for high-volume metrics
monitoring.batch_size = 500  # Batch 500 metrics before writing

# Bad: Individual record calls in tight loop
for item in large_list:
    await monitoring.record_metric(...)  # Don't do this
```

**Use Pre-Aggregated Queries:**
```sql
-- Good: Query pre-aggregated data
SELECT * FROM metric_aggregations
WHERE bucket_size = '1hour'
AND time_bucket > NOW() - INTERVAL '7 days';

-- Bad: Aggregate raw data in query
SELECT AVG(value) FROM system_metrics
WHERE timestamp > NOW() - INTERVAL '7 days'
GROUP BY DATE_TRUNC('hour', timestamp);  -- Slow on millions of rows
```

### 6. Alert Fatigue Prevention

1. **Set appropriate thresholds** - Avoid alerts for normal variance
2. **Use evaluation windows** - Require sustained threshold breach
3. **Implement cooldown periods** - Prevent alert spam
4. **Group related alerts** - Combine similar alerts into one notification

### 7. Security Considerations

**Sanitize Metrics:**
```python
# Bad: Expose sensitive data
await monitoring.record_metric(
    'user_login',
    1,
    dimensions={'password': user_password}  # DON'T DO THIS
)

# Good: Only include non-sensitive context
await monitoring.record_metric(
    'user_login',
    1,
    dimensions={'user_role': user_role, 'login_method': 'oauth'}
)
```

---

## Troubleshooting

### Issue: Metrics Not Appearing

**Possible Causes:**
1. Monitoring engine not initialized
2. Database connection pool unavailable
3. Metrics batch not flushed

**Solution:**
```python
# Verify monitoring is initialized
from monitoring_engine import get_monitoring_engine
monitoring = get_monitoring_engine()  # Should not raise error

# Manually flush batch
await monitoring.metric_collector.flush()

# Check database
SELECT COUNT(*) FROM system_metrics WHERE timestamp > NOW() - INTERVAL '1 hour';
```

### Issue: High Database Load from Metrics

**Solution:** Enable partitioning for `system_metrics` table (see comments in SQL schema)

```sql
-- Enable monthly partitioning
-- Uncomment partition configuration in schema_observability_monitoring.sql
-- Run partition creation script
```

### Issue: Alert Not Triggering

**Debug Steps:**
1. Check threshold configuration: `SELECT * FROM alert_thresholds WHERE metric_type = 'your_metric';`
2. Verify metric exists: `SELECT * FROM system_metrics WHERE metric_type = 'your_metric' LIMIT 10;`
3. Check alert cooldown: `SELECT * FROM alert_history WHERE metric_type = 'your_metric' ORDER BY triggered_at DESC LIMIT 5;`
4. Test threshold function: `SELECT * FROM check_alert_thresholds();`

---

## Support & Additional Resources

- **Database Schema:** `/home/alhadi/digital_employees/backend/schema_observability_monitoring.sql`
- **Monitoring Engine:** `/home/alhadi/digital_employees/backend/monitoring_engine.py`
- **API Router:** `/home/alhadi/digital_employees/backend/routers/monitoring_router.py`
- **Integration:** See `main.py` startup event for initialization

For questions or issues, contact the DevOps team or create a ticket in the issue tracker.
