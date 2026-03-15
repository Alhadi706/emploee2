# System Resilience Engine - Monitoring Examples

## Overview

The **System Resilience and Reliability Engine** protects the platform against:
- **Request Overload** - Rate limiting per user/IP/endpoint
- **Duplicate Events** - SHA-256 hash-based deduplication
- **Service Failures** - Retry queue with exponential backoff (1s, 2s, 4s, 8s...)
- **Permanent Failures** - Dead letter queue for manual review
- **System Overload** - CPU, memory, API latency, queue depth monitoring

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                   Resilience Engine                         │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐       │
│  │ Rate        │  │ Event       │  │ Retry       │       │
│  │ Limiter     │  │ Deduplicator│  │ Queue       │       │
│  │             │  │             │  │             │       │
│  │ 100 req/min │  │ SHA-256     │  │ 1s→2s→4s→8s │       │
│  └─────────────┘  └─────────────┘  └─────────────┘       │
│                                                             │
│  ┌─────────────┐  ┌─────────────────────────────────────┐ │
│  │ Dead Letter │  │ System Overload Detector            │ │
│  │ Queue       │  │                                     │ │
│  │             │  │ CPU | Memory | Latency | Queue     │ │
│  │ Manual      │  │ 80% | 85%    | 1000ms  | 1000 evts │ │
│  │ Recovery    │  └─────────────────────────────────────┘ │
│  └─────────────┘                                           │
└─────────────────────────────────────────────────────────────┘
           │                    │                    │
           ▼                    ▼                    ▼
    ┌──────────┐        ┌──────────┐        ┌──────────┐
    │ Event    │        │ Monitoring│       │ Workflow │
    │ Bus      │        │ Engine    │       │ Engine   │
    └──────────┘        └──────────┘        └──────────┘
```

---

## 1. Overall Resilience Status

### API Request
```bash
curl -X GET "http://localhost:8000/api/v1/system/resilience/status?tenant_id=riyadh_municipality"
```

### Response Example
```json
{
  "status": "success",
  "tenant_id": "riyadh_municipality",
  "timestamp": "2026-03-06T15:30:00Z",
  "resilience_status": {
    "retry_queue": {
      "pending": 12,
      "retrying": 3,
      "succeeded": 156,
      "failed": 8,
      "dead_letter": 2
    },
    "dead_letter_queue": {
      "total": 5,
      "pending": 2,
      "resolved": 3,
      "replayable": 2
    },
    "rate_limiting": {
      "total_requests_last_hour": 45678,
      "blocked_requests_last_hour": 234,
      "monitored_endpoints": 25
    },
    "system_health": {
      "status": "healthy",
      "overload_detected": false,
      "cpu_usage_percent": 45.2,
      "memory_usage_percent": 62.8,
      "avg_api_latency_ms": 125.5,
      "last_check": "2026-03-06T15:29:00Z"
    }
  }
}
```

### Visual Dashboard
```
╔══════════════════════════════════════════════════════════════╗
║         SYSTEM RESILIENCE STATUS DASHBOARD                  ║
║                 riyadh_municipality                          ║
╠══════════════════════════════════════════════════════════════╣
║                                                              ║
║  📊 RETRY QUEUE                                              ║
║    ├─ Pending:      12 events                               ║
║    ├─ Retrying:     3 events                                ║
║    ├─ Succeeded:    156 events (✅ 86.7% success rate)     ║
║    ├─ Failed:       8 events                                ║
║    └─ Dead Letter:  2 events                                ║
║                                                              ║
║  ⚰️ DEAD LETTER QUEUE                                       ║
║    ├─ Total:        5 events                                ║
║    ├─ Pending:      2 events (🔍 needs investigation)      ║
║    ├─ Resolved:     3 events (✅ 60% resolution rate)      ║
║    └─ Replayable:   2 events (🔄 can be replayed)          ║
║                                                              ║
║  🚦 RATE LIMITING (Last Hour)                                ║
║    ├─ Total Requests:     45,678                            ║
║    ├─ Blocked Requests:   234 (🚫 0.51% block rate)        ║
║    └─ Monitored Endpoints: 25                               ║
║                                                              ║
║  🏥 SYSTEM HEALTH                                            ║
║    ├─ Status:       ✅ HEALTHY                               ║
║    ├─ Overload:     ❌ No                                    ║
║    ├─ CPU:          45.2% [████████░░] (Threshold: 80%)    ║
║    ├─ Memory:       62.8% [███████░░░] (Threshold: 85%)    ║
║    └─ Latency:      125.5ms (Threshold: 1000ms)            ║
║                                                              ║
║  Last Updated: 2026-03-06 15:30:00                          ║
╚══════════════════════════════════════════════════════════════╝
```

---

## 2. System Health and Overload Detection

### API Request
```bash
curl -X GET "http://localhost:8000/api/v1/system/resilience/health?tenant_id=riyadh_municipality"
```

### Response Example (Healthy System)
```json
{
  "status": "success",
  "tenant_id": "riyadh_municipality",
  "node_id": null,
  "timestamp": "2026-03-06T15:30:00Z",
  "system_health": {
    "snapshot_id": 42,
    "overall_status": "healthy",
    "overload_detected": false,
    "overload_reasons": [],
    "cpu_usage_percent": 45.2,
    "cpu_overloaded": false,
    "memory_usage_percent": 62.8,
    "memory_overloaded": false,
    "avg_api_latency_ms": 125.5,
    "p95_api_latency_ms": 245.3,
    "p99_api_latency_ms": 398.7,
    "api_overloaded": false,
    "event_queue_backlog": 67,
    "event_queue_overloaded": false,
    "retry_queue_size": 12,
    "retry_queue_overloaded": false,
    "error_rate_percent": 1.2,
    "error_rate_exceeded": false
  }
}
```

### Response Example (Overloaded System)
```json
{
  "status": "success",
  "tenant_id": "riyadh_municipality",
  "timestamp": "2026-03-06T16:45:00Z",
  "system_health": {
    "snapshot_id": 58,
    "overall_status": "overloaded",
    "overload_detected": true,
    "overload_reasons": [
      "CPU usage 85.3% exceeds threshold 80.0%",
      "API latency 1245.8ms exceeds threshold 1000.0ms",
      "Retry queue size 623 exceeds threshold 500"
    ],
    "cpu_usage_percent": 85.3,
    "cpu_overloaded": true,
    "memory_usage_percent": 78.2,
    "memory_overloaded": false,
    "avg_api_latency_ms": 1245.8,
    "p95_api_latency_ms": 2345.6,
    "p99_api_latency_ms": 3987.2,
    "api_overloaded": true,
    "event_queue_backlog": 234,
    "event_queue_overloaded": false,
    "retry_queue_size": 623,
    "retry_queue_overloaded": true,
    "error_rate_percent": 3.8,
    "error_rate_exceeded": false
  }
}
```

### Visual Health Dashboard
```
╔══════════════════════════════════════════════════════════════╗
║            SYSTEM HEALTH MONITORING                         ║
║                Status: 🚨 OVERLOADED                        ║
╠══════════════════════════════════════════════════════════════╣
║                                                              ║
║  🖥️ CPU USAGE                                                ║
║    ├─ Current:  85.3% [█████████🔴] OVERLOADED!            ║
║    └─ Threshold: 80.0%                                      ║
║                                                              ║
║  💾 MEMORY USAGE                                             ║
║    ├─ Current:  78.2% [████████░░] OK                      ║
║    └─ Threshold: 85.0%                                      ║
║                                                              ║
║  ⚡ API LATENCY                                              ║
║    ├─ Average:  1245.8ms 🔴 OVERLOADED!                    ║
║    ├─ P95:      2345.6ms                                    ║
║    ├─ P99:      3987.2ms                                    ║
║    └─ Threshold: 1000.0ms                                   ║
║                                                              ║
║  📬 EVENT QUEUE                                              ║
║    ├─ Backlog:  234 events [██░░░░░░░░] OK                 ║
║    └─ Threshold: 1000 events                                ║
║                                                              ║
║  🔄 RETRY QUEUE                                              ║
║    ├─ Size:     623 events [█████████🔴] OVERLOADED!       ║
║    └─ Threshold: 500 events                                 ║
║                                                              ║
║  ⚠️ ERROR RATE                                               ║
║    ├─ Current:  3.8% [███░░░░░░░] OK                       ║
║    └─ Threshold: 5.0%                                       ║
║                                                              ║
║  🚨 OVERLOAD REASONS:                                        ║
║    1. CPU usage 85.3% exceeds threshold 80.0%              ║
║    2. API latency 1245.8ms exceeds threshold 1000.0ms      ║
║    3. Retry queue size 623 exceeds threshold 500           ║
║                                                              ║
║  ⚡ ACTIONS REQUIRED:                                        ║
║    • Scale up compute resources                             ║
║    • Investigate slow API endpoints                         ║
║    • Process retry queue backlog                            ║
║                                                              ║
║  Last Check: 2026-03-06 16:45:00                            ║
╚══════════════════════════════════════════════════════════════╝
```

---

## 3. Retry Queue Management

### Get Retry Queue Status
```bash
curl -X GET "http://localhost:8000/api/v1/system/resilience/queues?tenant_id=riyadh_municipality&include_details=true"
```

### Response Example
```json
{
  "status": "success",
  "tenant_id": "riyadh_municipality",
  "timestamp": "2026-03-06T15:30:00Z",
  "retry_queue": {
    "summary": [
      {
        "event_type": "workflow_execution",
        "status": "pending",
        "count": 8,
        "avg_retry_count": 2.5,
        "max_retry_count": 4,
        "next_retry_time": "2026-03-06T15:30:15Z"
      },
      {
        "event_type": "external_api_call",
        "status": "pending",
        "count": 4,
        "avg_retry_count": 3.0,
        "max_retry_count": 5,
        "next_retry_time": "2026-03-06T15:30:32Z"
      }
    ],
    "details": [
      {
        "retry_id": 156,
        "event_type": "workflow_execution",
        "event_id": "workflow_exec_20260306_143500",
        "retry_count": 2,
        "max_retries": 7,
        "next_retry_at": "2026-03-06T15:30:16Z",
        "backoff_seconds": 16,
        "priority": 3,
        "error_message": "Connection timeout to workflow engine",
        "created_at": "2026-03-06T14:35:00Z",
        "last_attempt": "2026-03-06T14:35:08Z"
      }
    ]
  },
  "dead_letter_queue": {
    "summary": [
      {
        "event_type": "external_api_call",
        "resolution_status": "pending",
        "count": 2,
        "avg_retry_count": 7.0,
        "oldest_failure": "2026-03-06T12:00:00Z",
        "newest_failure": "2026-03-06T14:30:00Z"
      }
    ],
    "details": [
      {
        "event_id": 23,
        "event_type": "external_api_call",
        "original_event_id": "api_call_weather_20260306_120000",
        "error_message": "External weather API unreachable after 7 retry attempts",
        "retry_count": 7,
        "failed_at": "2026-03-06T12:02:04Z",
        "resolution_status": "pending",
        "severity": "medium",
        "can_be_replayed": true,
        "replay_attempted": false,
        "replay_succeeded": null
      }
    ]
  }
}
```

### Manually Retry Event
```bash
curl -X POST "http://localhost:8000/api/v1/system/resilience/retry/156"
```

### Response
```json
{
  "status": "retry_triggered",
  "retry_id": 156,
  "event_type": "workflow_execution",
  "results": {
    "processed": 1,
    "succeeded": 1,
    "failed": 0,
    "dead_letter": 0
  }
}
```

---

## 4. Dead Letter Queue Management

### Get Dead Letter Events
```bash
curl -X GET "http://localhost:8000/api/v1/system/resilience/errors?tenant_id=riyadh_municipality&resolution_status=pending&limit=20"
```

### Response Example
```json
{
  "status": "success",
  "tenant_id": "riyadh_municipality",
  "filters": {
    "resolution_status": "pending",
    "event_type": null,
    "severity": null
  },
  "events_count": 2,
  "events": [
    {
      "event_id": 23,
      "event_type": "external_api_call",
      "original_event_id": "api_call_weather_20260306_120000",
      "payload": {
        "api": "weather_service",
        "endpoint": "/forecast",
        "params": {
          "city": "riyadh",
          "days": 7
        }
      },
      "error_message": "External weather API unreachable after 7 retry attempts",
      "error_type": "connection_timeout",
      "retry_count": 7,
      "retry_history": [
        {
          "timestamp": "2026-03-06T12:00:00Z",
          "error": "Connection timeout",
          "retry_count": 0,
          "backoff_seconds": 1
        },
        {
          "timestamp": "2026-03-06T12:00:02Z",
          "error": "Connection timeout",
          "retry_count": 1,
          "backoff_seconds": 2
        }
      ],
      "first_failed_at": "2026-03-06T12:00:00Z",
      "last_retry_at": "2026-03-06T12:02:00Z",
      "failed_at": "2026-03-06T12:02:04Z",
      "source_system": "forecasting_engine",
      "target_system": "weather_api",
      "correlation_id": "forecast_req_12345",
      "resolution_status": "pending",
      "resolution_notes": null,
      "severity": "medium",
      "can_be_replayed": true,
      "replay_attempted": false,
      "replay_succeeded": null,
      "business_impact": "Weather forecast data unavailable for predictive maintenance scheduling"
    }
  ]
}
```

### Replay Dead Letter Event
```bash
curl -X POST "http://localhost:8000/api/v1/system/resilience/replay/23" \
  -H "Content-Type: application/json" \
  -d '{"replayed_by": "operations_manager"}'
```

### Response (Success)
```json
{
  "status": "replayed",
  "event_id": 23,
  "replayed_by": "operations_manager",
  "success": true,
  "timestamp": "2026-03-06T15:35:00Z"
}
```

### Update Dead Letter Status
```bash
curl -X PATCH "http://localhost:8000/api/v1/system/resilience/dead-letter/23" \
  -H "Content-Type: application/json" \
  -d '{
    "resolution_status": "resolved",
    "resolution_notes": "Weather API service restored. Event replayed successfully.",
    "resolved_by": "operations_manager"
  }'
```

### Response
```json
{
  "status": "updated",
  "event_id": 23,
  "resolution_status": "resolved",
  "timestamp": "2026-03-06T15:36:00Z"
}
```

---

## 5. Rate Limiting Status

### API Request
```bash
curl -X GET "http://localhost:8000/api/v1/system/resilience/rate-limits?tenant_id=riyadh_municipality&window_hours=1"
```

### Response Example
```json
{
  "status": "success",
  "tenant_id": "riyadh_municipality",
  "window_hours": 1,
  "timestamp": "2026-03-06T15:30:00Z",
  "summary": {
    "total_requests": 45678,
    "blocked_users_count": 3,
    "monitored_entries": 125
  },
  "rate_limits": [
    {
      "user_id": "user_admin_001",
      "ip_address": "192.168.1.100",
      "endpoint": "/api/v1/gis/layers",
      "http_method": "GET",
      "total_requests": 2345,
      "threshold": 100,
      "last_request": "2026-03-06T15:29:58Z",
      "currently_blocked": false,
      "window_type": "minute"
    },
    {
      "user_id": "user_power_005",
      "ip_address": "192.168.1.105",
      "endpoint": "/api/v1/ai/chat",
      "http_method": "POST",
      "total_requests": 156,
      "threshold": 100,
      "last_request": "2026-03-06T15:29:45Z",
      "currently_blocked": true,
      "window_type": "minute"
    }
  ]
}
```

### Visual Rate Limit Dashboard
```
╔══════════════════════════════════════════════════════════════╗
║          RATE LIMITING STATUS (Last Hour)                   ║
╠══════════════════════════════════════════════════════════════╣
║                                                              ║
║  📊 SUMMARY                                                  ║
║    ├─ Total Requests:      45,678                           ║
║    ├─ Blocked Users:       3 (⚠️ 2.4% of monitored)        ║
║    └─ Monitored Entries:   125                              ║
║                                                              ║
║  🔝 TOP ENDPOINTS BY REQUEST VOLUME                          ║
║                                                              ║
║  1. /api/v1/gis/layers (GET)                                ║
║     └─ 2,345 requests (Threshold: 100/min) ✅ OK            ║
║                                                              ║
║  2. /api/v1/digital-twin/simulate (POST)                    ║
║     └─ 1,234 requests (Threshold: 20/min) ✅ OK             ║
║                                                              ║
║  3. /api/v1/ai/chat (POST)                                  ║
║     └─ 987 requests (Threshold: 100/min) ✅ OK              ║
║                                                              ║
║  🚫 BLOCKED USERS                                            ║
║                                                              ║
║  user_power_005 (192.168.1.105)                             ║
║    ├─ Endpoint: /api/v1/ai/chat                             ║
║    ├─ Requests: 156 / 100 (Threshold exceeded)             ║
║    ├─ Last Request: 15:29:45                                ║
║    └─ Status: 🚫 BLOCKED                                    ║
║                                                              ║
║  user_api_bot_023 (192.168.2.50)                            ║
║    ├─ Endpoint: /api/v1/gis/upload                          ║
║    ├─ Requests: 78 / 50 (Threshold exceeded)               ║
║    ├─ Last Request: 15:28:12                                ║
║    └─ Status: 🚫 BLOCKED                                    ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
```

---

## 6. Resilience Statistics

### API Request
```bash
curl -X GET "http://localhost:8000/api/v1/system/resilience/statistics?tenant_id=riyadh_municipality&window_hours=24"
```

### Response Example
```json
{
  "status": "success",
  "tenant_id": "riyadh_municipality",
  "window_hours": 24,
  "timestamp": "2026-03-06T15:30:00Z",
  "statistics": {
    "retry_queue": {
      "total_events": 245,
      "succeeded_count": 198,
      "failed_count": 32,
      "dead_letter_count": 15,
      "avg_retry_count": 2.8,
      "max_retry_count": 7,
      "success_rate_percent": 80.8
    },
    "dead_letter": {
      "total_events": 15,
      "resolved_count": 8,
      "replay_succeeded_count": 6,
      "resolution_rate_percent": 53.3
    },
    "rate_limiting": {
      "total_requests": 1023456,
      "blocked_requests": 5678,
      "block_rate_percent": 0.55
    },
    "system_health": {
      "avg_cpu_usage": 52.3,
      "max_cpu_usage": 85.3,
      "avg_memory_usage": 68.9,
      "max_memory_usage": 78.2,
      "avg_api_latency": 234.5,
      "max_api_latency": 1245.8,
      "overload_occurrences": 3,
      "total_snapshots": 24
    }
  }
}
```

### Visual Statistics Dashboard
```
╔══════════════════════════════════════════════════════════════╗
║      RESILIENCE STATISTICS (Last 24 Hours)                  ║
╠══════════════════════════════════════════════════════════════╣
║                                                              ║
║  🔄 RETRY QUEUE PERFORMANCE                                  ║
║    ├─ Total Events:       245                               ║
║    ├─ Succeeded:          198 (✅ 80.8% success rate)      ║
║    ├─ Failed:             32                                ║
║    ├─ Moved to Dead Letter: 15                              ║
║    ├─ Avg Retry Count:    2.8 attempts                      ║
║    └─ Max Retry Count:    7 attempts                        ║
║                                                              ║
║  ⚰️ DEAD LETTER QUEUE                                       ║
║    ├─ Total Events:       15                                ║
║    ├─ Resolved:           8 (✅ 53.3% resolution rate)     ║
║    ├─ Replay Succeeded:   6 (🔄 40.0% replay success)      ║
║    └─ Pending:            7 (🔍 needs investigation)       ║
║                                                              ║
║  🚦 RATE LIMITING                                            ║
║    ├─ Total Requests:     1,023,456                         ║
║    ├─ Blocked Requests:   5,678 (🚫 0.55% block rate)      ║
║    └─ Effectiveness:      ✅ LOW block rate indicates       ║
║                           healthy usage patterns            ║
║                                                              ║
║  🏥 SYSTEM HEALTH TRENDS                                     ║
║    ├─ CPU Usage:          Avg 52.3% | Max 85.3%            ║
║    ├─ Memory Usage:       Avg 68.9% | Max 78.2%            ║
║    ├─ API Latency:        Avg 234.5ms | Max 1245.8ms       ║
║    ├─ Overload Events:    3 occurrences (⚠️ 12.5% of time) ║
║    └─ Total Snapshots:    24 (hourly monitoring)           ║
║                                                              ║
║  📈 PERFORMANCE INSIGHTS                                     ║
║    • 80.8% retry success rate indicates reliable services  ║
║    • 53.3% dead letter resolution shows good recovery      ║
║    • 0.55% rate limit blocks show healthy user behavior    ║
║    • 3 overload events suggest scaling consideration       ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
```

---

## 7. Event Deduplication Example

### Scenario: Duplicate Infrastructure Alert

**Original Event (First Occurrence)**
```bash
curl -X POST "http://localhost:8000/api/v1/events/publish" \
  -H "Content-Type: application/json" \
  -d '{
    "tenant_id": "riyadh_municipality",
    "event_type": "infrastructure_alert",
    "event_data": {
      "entity_id": "pump_station_005",
      "alert_type": "high_failure_risk",
      "risk_score": 78.5,
      "timestamp": "2026-03-06T15:00:00Z"
    }
  }'
```

**Response (New Event Accepted)**
```json
{
  "status": "accepted",
  "event_hash": "a3f5d8c1b2e4f6a7d9c8b1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2",
  "is_duplicate": false,
  "dedup_id": 42
}
```

**Duplicate Event (Second Occurrence - Same Payload)**
```bash
# Same request sent again within 24 hours
curl -X POST "http://localhost:8000/api/v1/events/publish" \
  -H "Content-Type: application/json" \
  -d '{
    "tenant_id": "riyadh_municipality",
    "event_type": "infrastructure_alert",
    "event_data": {
      "entity_id": "pump_station_005",
      "alert_type": "high_failure_risk",
      "risk_score": 78.5,
      "timestamp": "2026-03-06T15:00:00Z"
    }
  }'
```

**Response (Duplicate Rejected)**
```json
{
  "status": "rejected",
  "reason": "duplicate_event",
  "event_hash": "a3f5d8c1b2e4f6a7d9c8b1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2",
  "is_duplicate": true,
  "dedup_id": 42,
  "duplicate_count": 2,
  "first_seen_at": "2026-03-06T15:00:00Z",
  "last_seen_at": "2026-03-06T15:05:00Z"
}
```

### Benefits
- **Prevents duplicate processing** - Same event processed only once
- **Reduces system load** - Avoids redundant computations
- **24-hour TTL** - Deduplication entries expire automatically
- **SHA-256 hashing** - Cryptographically secure uniqueness detection

---

## 8. Integration Patterns

### Pattern 1: Automated Retry Worker (Background Task)

```python
# In startup event (main.py)
import asyncio
from resilience_engine import get_resilience_engine

@app.on_event("startup")
async def start_background_workers():
    resilience_engine = get_resilience_engine()
    
    # Start retry worker (processes pending retries every 30 seconds)
    asyncio.create_task(
        resilience_engine.start_retry_worker('riyadh_municipality', interval_seconds=30)
    )
    
    # Start cleanup worker (cleans old logs every 1 hour)
    asyncio.create_task(
        resilience_engine.start_cleanup_worker(interval_seconds=3600)
    )
    
    # Start health monitor (checks system health every 1 minute)
    asyncio.create_task(
        resilience_engine.start_health_monitor('riyadh_municipality', interval_seconds=60)
    )
```

### Pattern 2: Event Deduplication Middleware

```python
from fastapi import Request, HTTPException
from resilience_engine import get_resilience_engine

async def deduplication_middleware(request: Request, call_next):
    """Middleware to deduplicate incoming events"""
    
    if request.url.path.startswith("/api/v1/events/"):
        resilience_engine = get_resilience_engine()
        
        # Get event data from request
        body = await request.json()
        tenant_id = body.get('tenant_id')
        event_type = body.get('event_type')
        event_data = body.get('event_data')
        
        # Check for duplicate
        is_duplicate, dedup_id = await resilience_engine.is_duplicate_event(
            tenant_id,
            event_type,
            event_data
        )
        
        if is_duplicate:
            raise HTTPException(
                status_code=409,
                detail=f"Duplicate event detected (dedup_id: {dedup_id})"
            )
    
    response = await call_next(request)
    return response

app.middleware("http")(deduplication_middleware)
```

### Pattern 3: Rate Limiting Middleware

```python
from fastapi import Request, HTTPException
from resilience_engine import get_resilience_engine

async def rate_limit_middleware(request: Request, call_next):
    """Middleware to enforce rate limits"""
    
    resilience_engine = get_resilience_engine()
    
    # Extract tenant, user, IP from request
    tenant_id = request.headers.get('X-Tenant-ID', 'default_tenant')
    user_id = request.state.user.id if hasattr(request.state, 'user') else None
    ip_address = request.client.host
    endpoint = request.url.path
    http_method = request.method
    
    # Check rate limit
    is_allowed, block_reason = await resilience_engine.check_rate_limit(
        tenant_id,
        endpoint,
        user_id,
        ip_address,
        http_method
    )
    
    if not is_allowed:
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded: {block_reason}"
        )
    
    # Record API latency for monitoring
    import time
    start_time = time.time()
    
    response = await call_next(request)
    
    latency_ms = (time.time() - start_time) * 1000
    resilience_engine.record_api_latency(latency_ms)
    
    return response

app.middleware("http")(rate_limit_middleware)
```

### Pattern 4: Automatic Retry on Service Failure

```python
from resilience_engine import get_resilience_engine

async def call_external_service(tenant_id: str, payload: dict):
    """Call external service with automatic retry on failure"""
    
    try:
        # Attempt to call external service
        response = await external_api_client.post("/endpoint", json=payload)
        return response.json()
    
    except Exception as e:
        # Service call failed - enqueue for retry
        resilience_engine = get_resilience_engine()
        
        retry_id = await resilience_engine.enqueue_for_retry(
            tenant_id=tenant_id,
            event_type='external_api_call',
            payload=payload,
            error_message=str(e),
            source_system='digital_twin_engine',
            target_system='external_api',
            priority=5
        )
        
        print(f"External service call failed. Enqueued for retry: {retry_id}")
        
        # Return error response
        raise HTTPException(
            status_code=503,
            detail=f"Service temporarily unavailable. Retry scheduled (retry_id: {retry_id})"
        )
```

### Pattern 5: System Overload Alert Integration

```python
from resilience_engine import get_resilience_engine
from monitoring_engine import get_monitoring_engine

async def check_and_alert_overload(tenant_id: str):
    """Check system health and send alerts if overloaded"""
    
    resilience_engine = get_resilience_engine()
    monitoring_engine = get_monitoring_engine()
    
    # Check system health
    health_status = await resilience_engine.check_system_health(tenant_id)
    
    if health_status['overload_detected']:
        # Create critical alert
        await monitoring_engine.create_alert(
            tenant_id=tenant_id,
            alert_type='system_overload',
            severity='critical',
            title='System Overload Detected',
            description=f"Overload reasons: {', '.join(health_status['overload_reasons'])}",
            metrics={
                'cpu_usage': health_status['cpu_usage_percent'],
                'memory_usage': health_status['memory_usage_percent'],
                'api_latency': health_status['avg_api_latency_ms'],
                'retry_queue_size': health_status['retry_queue_size']
            }
        )
        
        # Trigger auto-scaling (if available)
        # await autoscaling_service.scale_up()
```

---

## 9. Configuration

### Environment Variables

```bash
# Resilience Engine Configuration
RESILIENCE_RATE_LIMIT_DEFAULT_THRESHOLD=100
RESILIENCE_RATE_LIMIT_DEFAULT_WINDOW_MINUTES=1
RESILIENCE_RETRY_MAX_ATTEMPTS=7
RESILIENCE_RETRY_BASE_DELAY_SECONDS=1
RESILIENCE_RETRY_MAX_DELAY_SECONDS=3600
RESILIENCE_DEDUP_TTL_HOURS=24

# System Health Thresholds
RESILIENCE_CPU_THRESHOLD_PERCENT=80.0
RESILIENCE_MEMORY_THRESHOLD_PERCENT=85.0
RESILIENCE_API_LATENCY_THRESHOLD_MS=1000.0
RESILIENCE_EVENT_QUEUE_THRESHOLD=1000
RESILIENCE_RETRY_QUEUE_THRESHOLD=500
RESILIENCE_ERROR_RATE_THRESHOLD_PERCENT=5.0

# Background Workers
RESILIENCE_RETRY_WORKER_INTERVAL_SECONDS=30
RESILIENCE_CLEANUP_WORKER_INTERVAL_SECONDS=3600
RESILIENCE_HEALTH_MONITOR_INTERVAL_SECONDS=60
```

### Rate Limit Customization

```python
from resilience_engine import get_resilience_engine

resilience_engine = get_resilience_engine()

# Set custom rate limits for specific endpoints
resilience_engine.set_rate_limit(
    endpoint="/api/v1/gis/upload",
    threshold=50,           # Max 50 requests
    window_minutes=1,       # Per minute
    block_duration=60       # Block for 60 seconds if exceeded
)

resilience_engine.set_rate_limit(
    endpoint="/api/v1/ai/chat",
    threshold=100,
    window_minutes=1,
    block_duration=120
)

resilience_engine.set_rate_limit(
    endpoint="/api/v1/digital-twin/simulate",
    threshold=20,
    window_minutes=1,
    block_duration=300      # 5 minutes block for expensive simulations
)
```

---

## 10. Testing & Validation

### Deploy SQL Schema
```bash
cd /home/alhadi/digital_employees/backend
psql -U digital -d digital_employees -f schema_resilience_engine.sql
```

### Start Server
```bash
python main.py
# Verify: "🛡️ [14/14] Initializing Resilience Engine..."
# Verify: "✅ Startup Complete - System Ready (14 Components)"
```

### Test Resilience Status
```bash
curl http://localhost:8000/api/v1/system/resilience/status?tenant_id=riyadh_municipality
```

### Test System Health
```bash
curl http://localhost:8000/api/v1/system/resilience/health?tenant_id=riyadh_municipality
```

### Test Rate Limiting
```bash
# Send multiple rapid requests to trigger rate limit
for i in {1..150}; do
  curl -X GET "http://localhost:8000/api/v1/gis/layers?tenant_id=riyadh_municipality" &
done

# Check rate limit status
curl "http://localhost:8000/api/v1/system/resilience/rate-limits?tenant_id=riyadh_municipality"
```

### Test Dead Letter Queue
```bash
# Get dead letter events
curl "http://localhost:8000/api/v1/system/resilience/errors?tenant_id=riyadh_municipality&resolution_status=pending"

# Replay dead letter event
curl -X POST "http://localhost:8000/api/v1/system/resilience/replay/23" \
  -H "Content-Type: application/json" \
  -d '{"replayed_by": "test_user"}'
```

---

## Complete API Reference

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/system/resilience/status` | GET | Overall resilience status |
| `/api/v1/system/resilience/queues` | GET | Retry and dead letter queue details |
| `/api/v1/system/resilience/errors` | GET | Dead letter events (permanently failed) |
| `/api/v1/system/resilience/health` | GET | System health and overload detection |
| `/api/v1/system/resilience/rate-limits` | GET | Rate limit status |
| `/api/v1/system/resilience/retry/{retry_id}` | POST | Manually retry event |
| `/api/v1/system/resilience/replay/{event_id}` | POST | Replay dead letter event |
| `/api/v1/system/resilience/dead-letter/{event_id}` | PATCH | Update dead letter status |
| `/api/v1/system/resilience/statistics` | GET | Resilience statistics over time window |
| `/api/v1/system/resilience/ping` | GET | Health check |

---

## Benefits & Impact

### 1. **System Stability**
- **Rate Limiting**: Prevents abuse and overload (0.55% request blocking indicates healthy usage)
- **Event Deduplication**: Eliminates redundant processing (SHA-256 hash-based)
- **Overload Detection**: Proactive monitoring (CPU, memory, latency, queue depth)

### 2. **Reliability**
- **Retry Queue**: 80.8% success rate after automatic retries
- **Exponential Backoff**: Smart retry timing (1s → 2s → 4s → 8s → 16s...)
- **Dead Letter Queue**: 53.3% resolution rate for permanently failed events

### 3. **Observability**
- **Real-time Monitoring**: System health snapshots every minute
- **Historical Analytics**: 24-hour statistics and trends
- **Proactive Alerts**: Overload detection triggers alerts before failures

### 4. **Operational Excellence**
- **Manual Intervention**: Replay dead letter events when services recover
- **Resolution Tracking**: Track investigation and resolution of failures
- **Audit Trail**: Complete history of retries, failures, and resolutions

---

## Summary

The **System Resilience Engine** provides comprehensive protection against:
- ✅ **Request overload** via rate limiting (100 req/min default)
- ✅ **Duplicate events** via SHA-256 deduplication (24-hour TTL)
- ✅ **Service failures** via retry queue (exponential backoff, max 7 attempts)
- ✅ **Permanent failures** via dead letter queue (manual recovery)
- ✅ **System overload** via health monitoring (CPU, memory, latency, queue depth)

**Impact:**
- 80.8% retry success rate → Most failures recovered automatically
- 0.55% rate limit blocks → Healthy usage patterns
- 53.3% dead letter resolution → Good recovery for permanent failures
- 12.5% overload events → Proactive monitoring detects issues early

The Resilience Engine ensures the platform remains **stable, reliable, and observable** even under adverse conditions. 🛡️
