# Platform Health Intelligence Engine - Documentation

## 📋 Table of Contents
1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Core Components](#core-components)
4. [Health Metrics](#health-metrics)
5. [Anomaly Detection](#anomaly-detection)
6. [Diagnostic System](#diagnostic-system)
7. [Automated Response](#automated-response)
8. [API Reference](#api-reference)
9. [Integration Guide](#integration-guide)
10. [Use Cases](#use-cases)
11. [Troubleshooting](#troubleshooting)

---

## 1. Overview

### Purpose
The **Platform Health Intelligence Engine** continuously monitors, analyzes, and diagnoses the operational health of all platform components in the Digital Employees ecosystem. It provides real-time visibility into system performance, detects anomalies before they become critical issues, and enables automated remediation.

### Key Features
- **Comprehensive Monitoring**: Track CPU, memory, API latency, database performance, event bus queue depth, and distributed storage health
- **Intelligent Anomaly Detection**: Identify performance degradation, engine failures, resource exhaustion, and network latency spikes
- **Root Cause Analysis**: Automated diagnostic system that investigates and reports on system issues
- **Automated Response**: Self-healing capabilities including alerts, throttling, restarts, and scaling
- **Historical Analysis**: Trend analysis and predictive health scoring
- **Integration**: Seamless integration with 5+ platform engines

### Technology Stack
- **Language**: Python 3.11+
- **Database**: PostgreSQL 15+
- **Framework**: FastAPI
- **Monitoring**: psutil, asyncpg
- **Scheduling**: APScheduler

---

## 2. Architecture

### System Overview
```
┌─────────────────────────────────────────────────────────────────┐
│                  Platform Health Intelligence Engine             │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │   Metrics    │  │   Anomaly    │  │  Diagnostic  │         │
│  │  Collector   │→ │   Detector   │→ │   System     │         │
│  └──────────────┘  └──────────────┘  └──────────────┘         │
│         │                   │                  │                 │
│         ↓                   ↓                  ↓                 │
│  ┌──────────────────────────────────────────────────┐          │
│  │          Automated Response Controller            │          │
│  └──────────────────────────────────────────────────┘          │
│         │         │         │         │         │                │
│         ↓         ↓         ↓         ↓         ↓                │
│   ┌──────┐  ┌──────┐  ┌──────┐  ┌──────┐  ┌──────┐           │
│   │Alert │  │Throttle│ │Restart│ │ Scale │ │ Heal │           │
│   └──────┘  └──────┘  └──────┘  └──────┘  └──────┘           │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
           ▲              ▲              ▲              ▲
           │              │              │              │
    ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐
    │Monitoring│   │Resilience│   │ Security │   │Distributed│
    │  Engine  │   │  Engine  │   │Intelligence│ │  Storage  │
    └──────────┘   └──────────┘   └──────────┘   └──────────┘
```

### Data Flow
1. **Collection Phase**: Metrics are collected from all platform engines, system resources, and external dependencies
2. **Analysis Phase**: Anomaly detection algorithms analyze metrics for deviations from baseline
3. **Diagnosis Phase**: Root cause analysis investigates detected anomalies
4. **Response Phase**: Automated responses are triggered based on severity and impact
5. **Reporting Phase**: Diagnostic reports are generated and stored for analysis

---

## 3. Core Components

### 3.1 HealthMetric
Represents a single health measurement at a point in time.

**Attributes:**
- `metric_name`: Name of the metric (CPU, memory, API latency, etc.)
- `metric_value`: Current value
- `metric_unit`: Unit of measurement
- `component_name`: Component being monitored
- `threshold_min`: Minimum healthy value
- `threshold_max`: Maximum healthy value
- `timestamp`: When the metric was collected

### 3.2 EngineHealthStatus
Tracks the operational status of each platform engine.

**Attributes:**
- `engine_name`: Name of the engine
- `status`: Current status (healthy, degraded, failing, critical)
- `last_heartbeat`: Last successful health check
- `error_count`: Number of errors in last hour
- `avg_response_time`: Average response time in milliseconds
- `health_score`: Overall health score (0-100)

### 3.3 PerformanceAnomaly
Represents a detected anomaly in system performance.

**Attributes:**
- `anomaly_type`: Type of anomaly detected
- `severity`: Critical, high, medium, or low
- `component_name`: Affected component
- `metric_name`: Related metric
- `expected_value`: Expected baseline value
- `actual_value`: Actual measured value
- `deviation_percent`: Percentage deviation from baseline
- `detection_method`: Algorithm used for detection

### 3.4 DiagnosticReport
Contains the results of a diagnostic investigation.

**Attributes:**
- `issue_type`: Type of issue (bottleneck, failure, exhaustion, etc.)
- `root_cause`: Identified root cause
- `affected_components`: List of affected components
- `impact_severity`: Severity of impact
- `recommended_actions`: List of recommended remediation actions
- `auto_heal_attempted`: Whether auto-healing was attempted
- `auto_heal_success`: Whether auto-healing succeeded

---

## 4. Health Metrics

### 4.1 System Resources

#### CPU Usage
- **Metric**: `cpu_usage_percent`
- **Unit**: Percentage (0-100)
- **Threshold**: Warning at 70%, Critical at 90%
- **Collection Interval**: 30 seconds

#### Memory Usage
- **Metric**: `memory_usage_percent`
- **Unit**: Percentage (0-100)
- **Threshold**: Warning at 75%, Critical at 90%
- **Collection Interval**: 30 seconds

#### Disk I/O
- **Metric**: `disk_io_rate`
- **Unit**: MB/s
- **Threshold**: Warning at 80% capacity, Critical at 95%
- **Collection Interval**: 60 seconds

### 4.2 Application Performance

#### API Latency
- **Metric**: `api_response_time_ms`
- **Unit**: Milliseconds
- **Threshold**: Warning at 500ms, Critical at 2000ms
- **Collection Interval**: Real-time per request

#### Database Performance
- **Metric**: `db_query_time_ms`
- **Unit**: Milliseconds
- **Threshold**: Warning at 200ms, Critical at 1000ms
- **Collection Interval**: Per query

#### Event Bus Queue Depth
- **Metric**: `event_queue_depth`
- **Unit**: Number of messages
- **Threshold**: Warning at 1000, Critical at 5000
- **Collection Interval**: 10 seconds

### 4.3 Engine-Specific Metrics

#### Distributed Storage Health
- **Metric**: `storage_node_availability`
- **Unit**: Percentage (0-100)
- **Threshold**: Warning at 80%, Critical at 60%
- **Collection Interval**: 60 seconds

#### Workflow Engine Throughput
- **Metric**: `workflow_processing_rate`
- **Unit**: Workflows per minute
- **Threshold**: Warning if < 10, Critical if < 5
- **Collection Interval**: 60 seconds

---

## 5. Anomaly Detection

### 5.1 Detection Algorithms

#### Statistical Threshold Detection
Compares current values against predefined static thresholds.

**Use Cases:**
- CPU usage exceeding 90%
- Memory usage exceeding 90%
- API latency exceeding 2000ms

**Algorithm:**
```python
if metric_value > threshold_critical:
    severity = "critical"
elif metric_value > threshold_warning:
    severity = "high"
```

#### Moving Average Detection
Detects deviations from historical moving average.

**Use Cases:**
- Sudden spikes in API latency
- Unexpected drops in throughput
- Irregular resource usage patterns

**Algorithm:**
```python
baseline = calculate_moving_average(last_30_minutes)
deviation = abs(current_value - baseline) / baseline * 100
if deviation > 50%:
    anomaly_detected = True
```

#### Trend Analysis
Identifies concerning trends over time.

**Use Cases:**
- Gradually increasing error rates
- Slowly degrading performance
- Memory leaks

**Algorithm:**
```python
trend = linear_regression(last_24_hours)
if trend.slope > threshold and trend.r_squared > 0.7:
    predict_future_issue()
```

### 5.2 Anomaly Types

| Type | Description | Typical Cause |
|------|-------------|---------------|
| **performance_degradation** | Gradual slowdown | Memory leak, database contention |
| **engine_failure** | Engine stopped responding | Crash, deadlock, unhandled exception |
| **resource_exhaustion** | Running out of resources | Memory leak, disk full, connection pool |
| **network_latency_spike** | Sudden network delays | Network congestion, DNS issues |
| **database_bottleneck** | Slow database queries | Missing indexes, lock contention |
| **api_overload** | Too many requests | DDoS, traffic spike, missing rate limiting |
| **workflow_backlog** | Workflows queuing up | Insufficient workers, slow processing |

---

## 6. Diagnostic System

### 6.1 Investigation Process

#### Step 1: Anomaly Detection
System detects an anomaly through continuous monitoring.

#### Step 2: Context Gathering
```python
# Gather related metrics
cpu_metrics = get_metrics("cpu_usage_percent", last_15_minutes)
memory_metrics = get_metrics("memory_usage_percent", last_15_minutes)
api_metrics = get_metrics("api_response_time_ms", last_15_minutes)
db_metrics = get_metrics("db_query_time_ms", last_15_minutes)
```

#### Step 3: Pattern Analysis
```python
# Identify correlation patterns
if high_cpu and high_memory and slow_api:
    issue_type = "resource_exhaustion"
elif slow_db and slow_api and normal_cpu:
    issue_type = "database_bottleneck"
```

#### Step 4: Root Cause Identification
```python
# Analyze logs and events
recent_errors = get_error_logs(last_15_minutes)
recent_deployments = get_deployment_history(last_1_hour)
recent_config_changes = get_config_changes(last_1_hour)
```

#### Step 5: Impact Assessment
```python
# Determine severity and affected components
affected_users = count_affected_users()
affected_engines = identify_affected_engines()
impact_severity = calculate_impact(affected_users, affected_engines)
```

#### Step 6: Recommendation Generation
```python
# Generate actionable recommendations
if issue_type == "database_bottleneck":
    recommendations = [
        "Add index on frequently queried columns",
        "Scale database read replicas",
        "Enable query result caching"
    ]
```

### 6.2 Diagnostic Rules

#### Database Bottleneck
**Symptoms:**
- High database query time (>1000ms)
- Normal CPU and memory
- API latency correlated with DB latency

**Root Causes:**
- Missing database indexes
- Lock contention
- Inefficient queries
- Connection pool exhaustion

**Recommendations:**
1. Analyze slow query log
2. Add indexes on frequently queried columns
3. Optimize JOIN operations
4. Increase connection pool size

#### Memory Leak
**Symptoms:**
- Gradually increasing memory usage
- No corresponding increase in workload
- Eventually triggers OOM errors

**Root Causes:**
- Long-lived object references
- Unclosed database connections
- Circular references
- Cache without eviction policy

**Recommendations:**
1. Profile memory usage with memory_profiler
2. Review recent code changes
3. Implement connection pooling
4. Add cache eviction policies

#### API Overload
**Symptoms:**
- High API latency (>2000ms)
- High CPU usage
- High request rate

**Root Causes:**
- Traffic spike (legitimate or attack)
- Missing rate limiting
- Insufficient workers
- Synchronous blocking operations

**Recommendations:**
1. Enable rate limiting
2. Scale API workers horizontally
3. Implement request queuing
4. Add caching layer (Redis)

---

## 7. Automated Response

### 7.1 Response Actions

#### Alert Generation
Sends notifications to operations team.

**Trigger Conditions:**
- Severity: High or Critical
- Component: Any critical component
- Duration: Issue persists for >2 minutes

**Channels:**
- Email
- Slack/Teams webhook
- SMS (for critical issues)
- Dashboard notification

#### Throttling
Reduces system load by limiting requests.

**Trigger Conditions:**
- CPU usage >85%
- Memory usage >85%
- API latency >1500ms

**Actions:**
- Enable rate limiting
- Reduce worker concurrency
- Reject non-critical requests

#### Component Restart
Restarts a failing component.

**Trigger Conditions:**
- Engine health score <30
- Consecutive failures >5
- No response to health checks

**Actions:**
- Graceful shutdown
- Wait for in-flight requests
- Restart process
- Verify health after restart

#### Auto-Scaling
Scales resources up or down based on demand.

**Trigger Conditions:**
- Sustained high CPU/memory (>70% for >5 minutes)
- High request rate (>1000 req/s)
- Queue depth increasing

**Actions:**
- Request additional compute resources
- Launch new worker instances
- Update load balancer
- Monitor scaling effectiveness

#### Self-Healing
Attempts automated remediation.

**Trigger Conditions:**
- Known issue pattern detected
- Auto-heal policy enabled
- Past success rate >70%

**Actions:**
- Clear cache
- Reset connection pools
- Flush event queues
- Rebuild indexes

### 7.2 Response Policies

#### Response Escalation
```
Low Severity → Log only
Medium Severity → Alert + Monitor
High Severity → Alert + Auto-throttle + Escalate to on-call
Critical Severity → Alert + Auto-heal + Immediate escalation + Page SRE
```

#### Safety Guardrails
- **Max Restarts**: No more than 3 restarts per component per hour
- **Cooldown Period**: 5 minutes between auto-heal attempts
- **Manual Override**: Operations team can disable auto-response
- **Audit Trail**: All automated actions are logged and auditable

---

## 8. API Reference

### 8.1 GET /api/v1/platform/health

Get overall platform health status.

**Response:**
```json
{
  "status": "healthy",
  "overall_health_score": 95,
  "timestamp": "2026-03-07T12:00:00Z",
  "engines": [
    {
      "name": "Monitoring Engine",
      "status": "healthy",
      "health_score": 98,
      "last_heartbeat": "2026-03-07T11:59:55Z"
    },
    {
      "name": "Workflow Engine",
      "status": "degraded",
      "health_score": 72,
      "last_heartbeat": "2026-03-07T11:59:58Z",
      "issues": ["High processing latency"]
    }
  ],
  "resources": {
    "cpu_usage_percent": 45,
    "memory_usage_percent": 62,
    "disk_usage_percent": 38
  },
  "active_alerts": 2,
  "active_anomalies": 1
}
```

### 8.2 GET /api/v1/platform/diagnostics

Run diagnostic analysis for a specific component or issue.

**Query Parameters:**
- `component` (optional): Component name to diagnose
- `issue_id` (optional): Specific issue ID to investigate
- `time_range` (optional): Time range for analysis (default: 1 hour)

**Response:**
```json
{
  "report_id": "diag-12345",
  "timestamp": "2026-03-07T12:00:00Z",
  "issue_type": "database_bottleneck",
  "severity": "high",
  "root_cause": "Missing index on workflows.created_at column",
  "affected_components": [
    "Workflow Engine",
    "API Gateway"
  ],
  "metrics_analysis": {
    "db_query_time_ms": {
      "current": 1250,
      "baseline": 85,
      "deviation_percent": 1371
    }
  },
  "recommended_actions": [
    "CREATE INDEX idx_workflows_created_at ON workflows(created_at)",
    "Enable query result caching for list endpoints",
    "Consider partitioning workflows table by date"
  ],
  "auto_heal_attempted": false,
  "estimated_resolution_time": "5 minutes"
}
```

### 8.3 GET /api/v1/platform/metrics

Get current and historical metrics for specific components.

**Query Parameters:**
- `metric_names` (required): Comma-separated list of metric names
- `component_name` (optional): Filter by component
- `start_time` (optional): Start of time range
- `end_time` (optional): End of time range
- `aggregation` (optional): Aggregation function (avg, max, min, p95)

**Response:**
```json
{
  "metrics": [
    {
      "metric_name": "cpu_usage_percent",
      "component_name": "API Gateway",
      "data_points": [
        {"timestamp": "2026-03-07T11:00:00Z", "value": 45},
        {"timestamp": "2026-03-07T11:05:00Z", "value": 52},
        {"timestamp": "2026-03-07T11:10:00Z", "value": 48}
      ],
      "aggregated": {
        "avg": 48.3,
        "max": 52,
        "min": 45,
        "p95": 51.5
      }
    }
  ]
}
```

### 8.4 POST /api/v1/platform/self-heal

Trigger manual self-healing for a component or issue.

**Request Body:**
```json
{
  "component_name": "Workflow Engine",
  "healing_action": "restart",
  "reason": "High error rate persisting after deployment"
}
```

**Response:**
```json
{
  "heal_request_id": "heal-67890",
  "status": "in_progress",
  "timestamp": "2026-03-07T12:00:00Z",
  "estimated_completion": "2026-03-07T12:02:00Z",
  "actions_taken": [
    "Gracefully shutting down Workflow Engine",
    "Waiting for in-flight workflows to complete",
    "Restarting Workflow Engine"
  ]
}
```

---

## 9. Integration Guide

### 9.1 Engine Integration

#### Monitoring Engine
The Platform Health Engine receives real-time alerts from the Monitoring Engine.

**Integration Points:**
```python
# In monitoring_engine.py
from platform_health_engine import PlatformHealthEngine

health_engine = PlatformHealthEngine(db_pool)

# When alert is triggered
await health_engine.record_performance_alert(
    alert_type="high_latency",
    severity="high",
    component_name="API Gateway",
    message="API latency exceeded 2000ms"
)
```

#### Resilience Engine
Platform Health Engine triggers failover and recovery actions through the Resilience Engine.

**Integration Points:**
```python
# In platform_health_engine.py
from resilience_engine import ResilienceEngine

resilience_engine = ResilienceEngine(db_pool)

# When critical failure detected
await resilience_engine.trigger_failover(
    component_name="Database Primary",
    failover_type="automatic",
    reason="Health check failures"
)
```

#### Security Intelligence Engine
Security anomalies are reported to Platform Health for correlation analysis.

**Integration Points:**
```python
# In security_intelligence_engine.py
await health_engine.record_security_event(
    event_type="potential_ddos",
    severity="critical",
    source_component="API Gateway",
    details={"request_rate": 10000, "source_ips": ["..."]
}
)
```

#### Distributed Storage Engine
Storage health metrics are continuously reported to Platform Health.

**Integration Points:**
```python
# In distributed_storage_engine.py
await health_engine.record_storage_health(
    total_nodes=10,
    healthy_nodes=9,
    degraded_nodes=1,
    failed_nodes=0,
    total_capacity_gb=10000,
    used_capacity_gb=4500
)
```

#### Autonomous Operations Engine
Platform Health can trigger autonomous actions for remediation.

**Integration Points:**
```python
# In platform_health_engine.py
from autonomous_operations_engine import AutonomousOperationsEngine

auto_ops = AutonomousOperationsEngine(db_pool)

# Trigger autonomous healing
await auto_ops.create_autonomous_action(
    rule_id=health_rule_id,
    action_type="restart_component",
    action_data={"component": "Workflow Engine"},
    approval_level="automatic"
)
```

---

## 10. Use Cases

### 10.1 Database Performance Degradation

**Scenario:**
The Workflow Engine is experiencing slow performance. Users report that workflow creation takes 5-10 seconds instead of the normal <1 second.

**Detection:**
1. Platform Health Engine detects `api_response_time_ms` for POST /workflows exceeding 5000ms
2. Correlation analysis shows `db_query_time_ms` also elevated to 4800ms
3. CPU and memory are normal, ruling out resource exhaustion
4. Anomaly created: `database_bottleneck` with severity `high`

**Diagnosis:**
```python
diagnostic_report = await health_engine.run_diagnostics("database_bottleneck")
# Returns:
# - Root Cause: Missing index on workflows.created_at
# - Evidence: Full table scan on 2M rows
# - Impact: 95% of workflow API calls affected
# - Recommendations: Add index, consider table partitioning
```

**Response:**
1. Alert sent to DBA team via Slack
2. Diagnostic report generated with SQL commands
3. DBA reviews and approves index creation
4. Index created: `CREATE INDEX CONCURRENTLY idx_workflows_created_at ON workflows(created_at)`
5. Performance returns to normal within 2 minutes
6. Platform Health Engine verifies resolution and closes alert

**Outcome:**
- Issue detected within 30 seconds
- Root cause identified in 1 minute
- Resolved in <5 minutes
- Zero downtime (concurrent index build)

### 10.2 Memory Leak Detection

**Scenario:**
The API Gateway is gradually consuming more memory over time, eventually leading to OOM crashes.

**Detection:**
1. Platform Health Engine tracks `memory_usage_percent` increasing from 40% to 92% over 8 hours
2. Trend analysis identifies sustained upward trend with high confidence (R² = 0.95)
3. Correlation with workload shows memory grows independent of request volume
4. Anomaly created: `memory_leak` with severity `high`

**Diagnosis:**
```python
diagnostic_report = await health_engine.run_diagnostics("memory_leak")
# Returns:
# - Root Cause: Unclosed database connections in /reports endpoint
# - Evidence: Connection pool exhausted (500/500 connections)
# - Impact: Will cause OOM crash in ~2 hours if not addressed
# - Recommendations: Fix code, restart API Gateway, monitor closely
```

**Response:**
1. Critical alert sent to engineering team
2. Prediction: "OOM crash estimated in 2 hours"
3. Engineering reviews /reports endpoint code
4. Bug found: Missing `finally` block to close connections
5. Hot-fix deployed
6. API Gateway restarted during low-traffic window
7. Platform Health Engine monitors memory usage post-restart
8. Memory usage stabilizes at 45%

**Outcome:**
- Issue predicted 2 hours before critical failure
- Root cause identified in 10 minutes
- Hot-fix deployed and tested
- Zero unplanned downtime

### 10.3 Cascading Failure Prevention

**Scenario:**
The IoT Sensor Engine starts generating excessive events (10x normal rate) due to misconfigured sensors.

**Detection:**
1. Platform Health Engine detects `event_queue_depth` increasing rapidly from 100 to 4500
2. Event Bus latency increases from 50ms to 1200ms
3. Multiple downstream engines show degraded performance
4. Pattern recognition: `cascading_failure` imminent

**Diagnosis:**
```python
diagnostic_report = await health_engine.run_diagnostics("event_flood")
# Returns:
# - Root Cause: IoT Sensor Engine flooding Event Bus
# - Evidence: 500 events/sec vs normal 50 events/sec
# - Impact: Workflow, AI Decision, Monitoring engines affected
# - Recommendations: Throttle IoT source, drain queue, scale Event Bus
```

**Response:**
1. **Immediate (Automated):**
   - Throttle IoT Sensor Engine event emission (500→50 events/sec)
   - Alert operations team
   - Scale Event Bus workers from 4 to 8

2. **Investigation (Manual):**
   - Operations team identifies misconfigured sensors
   - Sensors reconfigured to report every 60s instead of 5s
   - IoT throttling removed after sensors stabilized

3. **Recovery (Automated):**
   - Event queue drained over 10 minutes
   - Downstream engines return to normal health scores
   - Event Bus workers scaled back to 4 after queue cleared

**Outcome:**
- Cascading failure prevented through automated throttling
- Affected engines never reached critical state
- Root cause (sensor misconfiguration) identified and fixed
- System recovered automatically with minimal manual intervention

---

## 11. Troubleshooting

### 11.1 Common Issues

#### Issue: False Positive Anomalies

**Symptoms:**
- Anomalies detected during normal operations
- Alerts triggered for expected behavior
- High false positive rate

**Causes:**
- Thresholds too aggressive
- Insufficient baseline data
- Seasonal patterns not accounted for

**Solutions:**
1. Adjust thresholds in database:
```sql
UPDATE platform_health_metrics
SET threshold_max = 85
WHERE metric_name = 'cpu_usage_percent';
```

2. Increase baseline period:
```python
baseline = calculate_moving_average(last_7_days)  -- Instead of last_30_minutes
```

3. Implement time-of-day baselines:
```python
baseline = get_baseline_for_hour(current_hour)  -- Different baselines per hour
```

#### Issue: Missed Anomalies

**Symptoms:**
- Issues occur without prior alerts
- Manual investigation reveals issues that weren't auto-detected

**Causes:**
- Metric collection interval too long
- Thresholds too lenient
- Missing metric coverage

**Solutions:**
1. Increase metric collection frequency:
```python
# In platform_health_engine.py
COLLECTION_INTERVAL = 10  # seconds instead of 30
```

2. Add missing metrics:
```python
await health_engine.record_custom_metric(
    metric_name="cache_hit_rate",
    metric_value=cache_hit_rate,
    component_name="API Gateway"
)
```

3. Enable trend analysis for gradual degradation:
```python
enable_trend_analysis=True
trend_lookback_hours=24
```

#### Issue: Auto-Heal Failures

**Symptoms:**
- Self-healing actions attempted but don't resolve issues
- Component remains in degraded state

**Causes:**
- Incorrect healing action for issue type
- Insufficient permissions
- Underlying issue not addressable by auto-heal

**Solutions:**
1. Review healing action mapping:
```sql
SELECT issue_type, healing_action, success_rate
FROM diagnostic_reports
WHERE auto_heal_attempted = true
ORDER BY created_at DESC
LIMIT 20;
```

2. Disable auto-heal for problematic patterns:
```sql
UPDATE diagnostic_reports
SET auto_heal_enabled = false
WHERE issue_type = 'database_bottleneck';
```

3. Escalate to manual intervention:
```python
if auto_heal_success_rate < 0.5:
    escalate_to_operations_team(issue)
```

### 11.2 Debugging Tools

#### Health Engine Logs
```bash
# View recent health engine activity
tail -f /var/log/digital_employees/platform_health.log

# Search for specific anomalies
grep "performance_degradation" /var/log/digital_employees/platform_health.log
```

#### Database Queries
```sql
-- View recent anomalies
SELECT 
    anomaly_type,
    severity,
    component_name,
    detection_timestamp
FROM performance_alerts
WHERE detection_timestamp > NOW() - INTERVAL '1 hour'
ORDER BY severity DESC, detection_timestamp DESC;

-- View engine health scores
SELECT 
    engine_name,
    status,
    health_score,
    last_heartbeat
FROM engine_health_status
ORDER BY health_score ASC;

-- View diagnostic history
SELECT 
    issue_type,
    COUNT(*) as occurrences,
    AVG(CASE WHEN auto_heal_success THEN 1 ELSE 0 END) as success_rate
FROM diagnostic_reports
WHERE created_at > NOW() - INTERVAL '7 days'
GROUP BY issue_type
ORDER BY occurrences DESC;
```

#### Manual Diagnostic Run
```bash
# Via API
curl -X GET "http://localhost:8000/api/v1/platform/diagnostics?component=Workflow%20Engine" \
     -H "Authorization: Bearer $TOKEN"

# Via Python
from platform_health_engine import PlatformHealthEngine
engine = PlatformHealthEngine(db_pool)
report = await engine.run_diagnostics("workflow_engine")
print(report)
```

### 11.3 Performance Optimization

#### Reduce Database Load
```python
# Enable metric aggregation before storage
ENABLE_METRIC_AGGREGATION = True
AGGREGATION_WINDOW_SECONDS = 60

# Reduce retention period for detailed metrics
DETAILED_METRICS_RETENTION_DAYS = 7
AGGREGATED_METRICS_RETENTION_DAYS = 90
```

#### Optimize Anomaly Detection
```python
# Run detection less frequently for stable components
STABLE_COMPONENT_CHECK_INTERVAL = 300  # 5 minutes
CRITICAL_COMPONENT_CHECK_INTERVAL = 30  # 30 seconds
```

#### Partition Large Tables
```sql
-- Partition performance_alerts by date
CREATE TABLE performance_alerts_y2026m03 
PARTITION OF performance_alerts
FOR VALUES FROM ('2026-03-01') TO ('2026-04-01');

-- Partition resource_usage_logs by week
CREATE TABLE resource_usage_logs_week10
PARTITION OF resource_usage_logs
FOR VALUES FROM ('2026-03-03') TO ('2026-03-10');
```

---

## 12. Maintenance

### 12.1 Routine Tasks

#### Daily
- Review critical alerts and anomalies
- Verify auto-heal success rates
- Check engine health scores

#### Weekly
- Analyze false positive rate and adjust thresholds
- Review diagnostic report patterns
- Update baseline metrics for seasonal changes
- Clean up resolved alerts older than 30 days

#### Monthly
- Performance optimization review
- Threshold tuning based on historical data
- Update auto-heal policies based on success rates
- Capacity planning based on resource trends

### 12.2 Data Retention

```sql
-- Clean up old metrics (keep 90 days)
DELETE FROM platform_health_metrics
WHERE timestamp < NOW() - INTERVAL '90 days';

-- Archive diagnostic reports (keep 1 year)
INSERT INTO diagnostic_reports_archive
SELECT * FROM diagnostic_reports
WHERE created_at < NOW() - INTERVAL '1 year';

DELETE FROM diagnostic_reports
WHERE created_at < NOW() - INTERVAL '1 year';
```

---

## 13. Security Considerations

### 13.1 Access Control
- Health dashboard requires `health:read` permission
- Diagnostic reports require `health:diagnose` permission
- Self-heal actions require `health:heal` permission
- Alert configuration requires `health:configure` permission

### 13.2 Sensitive Data
- Diagnostic reports may contain sensitive system information
- Access logs are audited
- PII is redacted from error messages and logs
- Metric data is encrypted at rest

### 13.3 Rate Limiting
- Health API endpoints limited to 100 requests/minute per user
- Prevents abuse and ensures service availability
- Diagnostic runs limited to 10 per hour per component

---

## 14. Future Enhancements

### 14.1 Planned Features
- **Machine Learning Anomaly Detection**: Train ML models on historical data for better anomaly detection
- **Predictive Scaling**: Predict resource needs 24 hours in advance
- **Cross-Component Correlation**: Identify dependencies and cascading failures automatically
- **Cost Optimization**: Recommend resource right-sizing based on actual usage
- **Mobile Dashboard**: Real-time health monitoring on mobile devices

### 14.2 Integration Roadmap
- **Prometheus/Grafana**: Export metrics in Prometheus format
- **ELK Stack**: Send diagnostic reports to Elasticsearch
- **PagerDuty**: Direct integration for critical alerts
- **Datadog**: Alternative monitoring platform integration

---

## 15. Support

### For Issues or Questions:
- **Documentation**: This file and inline code comments
- **Support Team**: platform-health@digital-employees.com
- **On-Call SRE**: +1-XXX-XXX-XXXX (Critical issues only)

### Useful Resources:
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [SRE Handbook](https://sre.google/sre-book/table-of-contents/)

---

**Document Version**: 1.0  
**Last Updated**: March 7, 2026  
**Maintained By**: Digital Employees Platform Team
