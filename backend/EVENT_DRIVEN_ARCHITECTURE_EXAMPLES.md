# Event-Driven Architecture - Usage Examples

## Document Information
- **Created**: March 5, 2026
- **System**: Event-Driven Architecture
- **Version**: 1.0
- **Purpose**: Demonstrate event flows, patterns, and integration examples

---

## Table of Contents
1. [Architecture Overview](#architecture-overview)
2. [Example 1: Citizen Report Flow](#example-1-citizen-report-flow)
3. [Example 2: Infrastructure Alert Flow](#example-2-infrastructure-alert-flow)
4. [Example 3: Operation Lifecycle Flow](#example-3-operation-lifecycle-flow)
5. [Example 4: Forecast-Driven Preventive Maintenance](#example-4-forecast-driven-preventive-maintenance)
6. [Example 5: Event Correlation and Tracing](#example-5-event-correlation-and-tracing)
7. [Integration Patterns](#integration-patterns)
8. [Testing and Monitoring](#testing-and-monitoring)

---

## Architecture Overview

### Core Components

```
┌─────────────────────────────────────────────────────────────┐
│                     EVENT BUS                                │
│  - Publish events                                            │
│  - Route to listeners                                        │
│  - Async processing                                          │
│  - Retry logic                                               │
│  - Error handling                                            │
└─────────────────────────────────────────────────────────────┘
                            ▲ │
                Publish     │ │     Consume
                            │ ▼
        ┌──────────────────────────────────────────┐
        │          EVENT LISTENERS                  │
        │  - Government Operations Engine           │
        │  - Early Warning System                   │
        │  - Analytics Engine                       │
        │  - Notification Service                   │
        │  - Ontology Engine                        │
        └──────────────────────────────────────────┘
                            │
                            ▼
        ┌──────────────────────────────────────────┐
        │       DOWNSTREAM ACTIONS                  │
        │  - Create operations                      │
        │  - Send notifications                     │
        │  - Update analytics                       │
        │  - Generate reports                       │
        │  - Update infrastructure ontology         │
        └──────────────────────────────────────────┘
```

### Event Types (30+ Predefined)

**Citizen Events** (5):
- `citizen_report_created` - New citizen report submitted
- `citizen_report_updated` - Report status updated
- `citizen_report_resolved` - Report resolved
- `citizen_feedback_received` - Feedback from citizen

**Operation Events** (5):
- `operation_created` - New operation initiated
- `operation_assigned` - Operation assigned to team
- `operation_started` - Operation execution started
- `operation_completed` - Operation finished successfully
- `operation_failed` - Operation execution failed

**Alert Events** (4):
- `alert_generated` - System alert created
- `alert_escalated` - Alert escalated to higher priority
- `alert_acknowledged` - Alert acknowledged by responsible party
- `alert_resolved` - Alert condition resolved

**Forecast Events** (3):
- `forecast_generated` - AI forecast/prediction generated
- `forecast_threshold_exceeded` - Prediction exceeds threshold
- `forecast_updated` - Forecast data updated

**Maintenance Events** (4):
- `maintenance_scheduled` - Maintenance work scheduled
- `maintenance_started` - Maintenance in progress
- `maintenance_completed` - Maintenance finished
- `maintenance_failed` - Maintenance incomplete

**Infrastructure Events** (4):
- `infrastructure_detected` - New infrastructure detected
- `infrastructure_updated` - Infrastructure entity updated
- `infrastructure_failure` - Infrastructure failure detected
- `infrastructure_restored` - Service restored

### Event Priority Levels

- **CRITICAL**: Requires immediate action (infrastructure failures, emergencies)
- **HIGH**: Important events (alerts, high-priority reports)
- **NORMAL**: Standard operations (most events)
- **LOW**: Background tasks, analytics updates

---

## Example 1: Citizen Report Flow

### Scenario
Citizen reports a pothole via mobile app → System creates operation → Department assigned → Work completed → Citizen notified

### Event Flow Diagram

```
┌─────────────────┐
│  CITIZEN APP    │
│  (Mobile/Web)   │
└────────┬────────┘
         │ Submit Report
         ▼
┌─────────────────────────────────────────────┐
│  Event: citizen_report_created               │
│  Priority: NORMAL                            │
│  Payload:                                    │
│    - report_id                               │
│    - report_type: "pothole"                  │
│    - location: {lat, lon}                    │
│    - urgency: "high"                         │
│    - description                             │
└────────┬────────────────────────────────────┘
         │
         ├─────────────────┬─────────────────┬─────────────────┐
         ▼                 ▼                 ▼                 ▼
   ┌─────────┐      ┌─────────┐      ┌─────────┐      ┌─────────┐
   │Operations│      │Analytics│      │Notification│   │Forecast │
   │ Engine   │      │ Engine  │      │  Service   │   │ Engine  │
   └────┬────┘      └────┬────┘      └────┬─────┘      └─────────┘
        │                │                 │
        │                │                 │
        ▼                ▼                 ▼
  Create Op       Update Stats      Send SMS/Email
        │
        ▼
┌──────────────────────────────────────────┐
│  Event: operation_created                 │
│  Priority: HIGH                           │
│  Causation: citizen_report_created        │
│  Payload:                                 │
│    - operation_id                         │
│    - operation_type: "resolve_pothole"    │
│    - source_report_id                     │
└────────┬─────────────────────────────────┘
         │
         ├──────────────────┬──────────────────┐
         ▼                  ▼                  ▼
   ┌─────────┐      ┌─────────┐       ┌─────────┐
   │Forecast │      │Resource │       │Timeline │
   │Analysis │      │Allocation│       │Update   │
   └─────────┘      └─────────┘       └─────────┘
         │
         ▼
   Predict duration,
   cost, resources
         │
         ▼
┌──────────────────────────────────────────┐
│  Event: operation_completed               │
│  Priority: NORMAL                         │
│  Causation: operation_created             │
│  Correlation: report flow (all related)   │
└────────┬─────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────┐
│  Event: citizen_report_resolved           │
│  Priority: NORMAL                         │
└────────┬─────────────────────────────────┘
         │
         ▼
   Citizen receives
   completion notification
```

### Implementation Code

**Step 1: Citizen submits report (API endpoint)**

```python
from fastapi import APIRouter
from event_bus import publish_event, EventPriority

router = APIRouter()

@router.post("/api/v1/citizen/reports")
async def create_citizen_report(report_data: dict, tenant_id: str):
    """Citizen submits a new report"""
    
    # Save report to database
    report_id = await save_report_to_db(report_data)
    
    # Publish event to event bus
    event_id = await publish_event(
        event_type="citizen_report_created",
        payload={
            "report_id": report_id,
            "report_type": report_data["type"],  # pothole, streetlight, etc.
            "location": report_data["location"],
            "urgency": report_data.get("urgency", "medium"),
            "description": report_data["description"],
            "citizen_id": report_data["citizen_id"],
            "attachments": report_data.get("attachments", [])
        },
        source="citizen_portal",
        tenant_id=tenant_id,
        priority=EventPriority.HIGH if report_data.get("urgency") == "high" else EventPriority.NORMAL,
        source_entity_type="citizen_report",
        source_entity_id=report_id,
        metadata={
            "ip_address": "192.168.1.1",
            "user_agent": "Mobile App v2.1"
        }
    )
    
    return {
        "report_id": report_id,
        "event_id": event_id,
        "status": "submitted",
        "message": "Report submitted successfully. You will receive updates via SMS."
    }
```

**Step 2: Event listeners process the report**

Event listeners are automatically triggered (defined in `event_listeners.py`):

1. **Operations Engine Listener** (`handle_citizen_report_created`):
   - Creates government operation
   - Publishes `operation_created` event

2. **Analytics Engine Listener** (`handle_analytics_citizen_report`):
   - Updates report statistics
   - Updates geographic heatmap
   - Calculates average response time

3. **Notification Service Listener** (`handle_citizen_report_notification`):
   - Routes report to appropriate department
   - Sends SMS to citizen: "We received your pothole report. Reference: #12345"
   - Sends email to department head

**Step 3: Follow-up events cascade automatically**

When operation is completed:
```python
await publish_event(
    event_type="operation_completed",
    payload={
        "operation_id": "op-123",
        "status": "success",
        "completion_time": "2026-03-05T14:30:00Z",
        "source_report_id": report_id,
        "actual_duration_hours": 3.5,
        "actual_cost": 4500
    },
    source="government_operations_engine",
    tenant_id=tenant_id,
    causation_id=operation_created_event_id,
    correlation_id=original_report_event_id  # Links entire flow
)
```

### Event Trace

Query to see entire flow:
```sql
-- Get all events in this flow
SELECT * FROM get_correlated_events('original-event-uuid');

-- Get event chain (causation)
SELECT * FROM get_event_chain('original-event-uuid');
```

Result:
```
Level 1: citizen_report_created
  ├─ Level 2: operation_created (caused by citizen_report_created)
  │   ├─ Level 3: forecast_generated (caused by operation_created)
  │   └─ Level 3: operation_completed (caused by operation_created)
  │       └─ Level 4: citizen_report_resolved (caused by operation_completed)
```

---

## Example 2: Infrastructure Alert Flow

### Scenario
Sensor detects water pressure drop → Alert generated → Emergency operation created → Maintenance scheduled

### Event Flow

```
┌──────────────┐
│  IoT SENSOR  │
│ (Water Main) │
└──────┬───────┘
       │ Pressure drop detected
       ▼
┌────────────────────────────────────────┐
│  Event: infrastructure_failure          │
│  Priority: CRITICAL                     │
│  Payload:                               │
│    - infrastructure_id                  │
│    - failure_type: "pressure_drop"      │
│    - severity: "high"                   │
│    - sensor_reading: 2.5 bar            │
│    - threshold: 6.0 bar                 │
└──────┬─────────────────────────────────┘
       │
       ▼
┌────────────────────────────────────────┐
│  Event: alert_generated                 │
│  Priority: CRITICAL                     │
│  Causation: infrastructure_failure      │
└──────┬─────────────────────────────────┘
       │
       ├─────────────────┬────────────────┬──────────────┐
       ▼                 ▼                ▼              ▼
  ┌────────┐      ┌──────────┐     ┌────────┐    ┌──────────┐
  │ Early  │      │Notification│   │Operations│  │Ontology │
  │Warning │      │  Service   │   │  Engine  │  │ Engine  │
  └────────┘      └──────────┘     └────────┘    └──────────┘
       │               │                │              │
       ▼               ▼                ▼              ▼
  Assess      Send SMS alerts    Create       Update impact
  threat      to stakeholders    emergency    relationships
  level                          operation
       │
       ▼
┌────────────────────────────────────────┐
│  Event: operation_created               │
│  Priority: CRITICAL                     │
│  Payload:                               │
│    - operation_type:                    │
│      "emergency_response_water_leak"    │
│    - alert_id                           │
└────────────────────────────────────────┘
```

### Implementation

**Step 1: Sensor publishes infrastructure failure**

```python
# IoT sensor integration
async def process_sensor_data(sensor_id, reading):
    if reading["pressure"] < 3.0:  # Critical threshold
        await publish_event(
            event_type="infrastructure_failure",
            payload={
                "infrastructure_id": sensor_id,
                "failure_type": "pressure_drop",
                "severity": "high",
                "sensor_reading": reading["pressure"],
                "threshold": 6.0,
                "location": reading["location"]
            },
            source="iot_monitoring_system",
            tenant_id="riyadh-water-dept",
            priority=EventPriority.CRITICAL,
            source_entity_type="water_infrastructure",
            source_entity_id=sensor_id
        )
```

**Step 2: Listener generates alert**

From `event_listeners.py`:
```python
async def handle_infrastructure_failure(event: Event):
    """Generate critical alert for infrastructure failure"""
    
    # Publish alert
    await publish_event(
        event_type="alert_generated",
        payload={
            "alert_id": str(uuid.uuid4()),
            "alert_type": "infrastructure_failure",
            "severity": event.payload["severity"],
            "infrastructure_id": event.payload["infrastructure_id"],
            "message": f"Critical: Pressure drop in water infrastructure"
        },
        source="infrastructure_monitoring",
        tenant_id=event.tenant_id,
        priority=EventPriority.CRITICAL,
        causation_id=event.event_id
    )
```

**Step 3: Early warning system assesses impact**

```python
async def handle_alert_generated(event: Event):
    """Process alert through early warning system"""
    
    # For critical infrastructure alerts, create emergency operation
    if event.payload["severity"] in ["critical", "high"]:
        await publish_event(
            event_type="operation_created",
            payload={
                "operation_id": str(uuid.uuid4()),
                "operation_type": f"emergency_response_{event.payload['alert_type']}",
                "alert_id": event.payload["alert_id"],
                "priority": "critical"
            },
            source="early_warning_engine",
            tenant_id=event.tenant_id,
            priority=EventPriority.CRITICAL,
            causation_id=event.event_id,
            correlation_id=event.correlation_id
        )
```

### Notification Example

Citizens in affected area automatically receive SMS:
```
⚠️ WATER SERVICE ALERT
Water pressure reduced in your area due to maintenance.
Expected restoration: 2 hours
Emergency hotline: 920-000-123
Ref: ALT-45678
```

---

## Example 3: Operation Lifecycle Flow

### Complete lifecycle of an infrastructure operation

```
┌──────────────────────────────────────────────────────────────┐
│                   OPERATION LIFECYCLE                         │
└──────────────────────────────────────────────────────────────┘

[1] operation_created
    ├─ Trigger: Citizen report OR Alert OR Manual creation
    ├─ Actions:
    │   ├─ Forecast engine predicts duration/cost
    │   ├─ Resource allocator assigns workers/equipment
    │   └─ Timeline service schedules work
    │
    ▼

[2] operation_assigned
    ├─ Department/team receives assignment
    ├─ Actions:
    │   ├─ Notification to team lead
    │   ├─ Calendar entry created
    │   └─ Resources reserved
    │
    ▼

[3] operation_started
    ├─ Worker checks in at site
    ├─ Actions:
    │   ├─ Start timer for SLA tracking
    │   ├─ Update dashboard status
    │   └─ Enable GPS tracking
    │
    ▼

[4] operation_completed / operation_failed
    ├─ Worker marks operation complete
    ├─ Actions:
    │   ├─ Close related citizen reports
    │   ├─ Send completion notification to citizen
    │   ├─ Record actual vs. predicted metrics
    │   ├─ Update success rate statistics
    │   ├─ Release allocated resources
    │   └─ Update infrastructure ontology
```

### Code Example

**Creating an operation programmatically:**

```python
async def create_infrastructure_operation(
    operation_type: str,
    description: str,
    location: dict,
    priority: str,
    tenant_id: str,
    source_report_id: str = None
):
    """Create a new infrastructure operation"""
    
    operation_id = str(uuid.uuid4())
    correlation_id = str(uuid.uuid4())  # New correlation group
    
    # Publish operation_created event
    event_id = await publish_event(
        event_type="operation_created",
        payload={
            "operation_id": operation_id,
            "operation_type": operation_type,
            "description": description,
            "location": location,
            "priority": priority,
            "source_report_id": source_report_id,
            "estimated_duration_hours": None,  # Will be filled by forecast
            "estimated_cost": None
        },
        source="government_operations_engine",
        tenant_id=tenant_id,
        priority=EventPriority.HIGH if priority == "high" else EventPriority.NORMAL,
        source_entity_type="operation",
        source_entity_id=operation_id,
        correlation_id=correlation_id,
        metadata={
            "created_by": "system",
            "creation_method": "automated"
        }
    )
    
    return operation_id, correlation_id
```

**Completing an operation:**

```python
async def complete_operation(
    operation_id: str,
    status: str,  # "success" or "failed"
    completion_notes: str,
    actual_duration_hours: float,
    actual_cost: float,
    tenant_id: str,
    correlation_id: str
):
    """Mark operation as completed"""
    
    event_type = "operation_completed" if status == "success" else "operation_failed"
    
    await publish_event(
        event_type=event_type,
        payload={
            "operation_id": operation_id,
            "status": status,
            "completion_time": datetime.utcnow().isoformat(),
            "completion_notes": completion_notes,
            "actual_duration_hours": actual_duration_hours,
            "actual_cost": actual_cost
        },
        source="field_operations_app",
        tenant_id=tenant_id,
        priority=EventPriority.NORMAL,
        source_entity_type="operation",
        source_entity_id=operation_id,
        correlation_id=correlation_id,
        metadata={
            "completed_by_worker_id": "worker-456"
        }
    )
```

---

## Example 4: Forecast-Driven Preventive Maintenance

### Scenario
AI forecasts infrastructure failure → Preventive maintenance scheduled → Failure prevented

### Event Flow

```
┌────────────────┐
│  FORECAST AI   │
│    ENGINE      │
└────────┬───────┘
         │ Predicts: Bridge stress level will exceed threshold in 30 days
         ▼
┌─────────────────────────────────────────┐
│  Event: forecast_generated               │
│  Priority: NORMAL                        │
│  Payload:                                │
│    - forecast_id                         │
│    - forecast_type: "infrastructure_stress"│
│    - infrastructure_id: "bridge-001"     │
│    - predicted_value: 95%                │
│    - current_value: 75%                  │
│    - days_until_threshold: 30            │
└────────┬────────────────────────────────┘
         │
         │ (AI detects threshold will be exceeded)
         ▼
┌─────────────────────────────────────────┐
│  Event: forecast_threshold_exceeded      │
│  Priority: HIGH                          │
│  Causation: forecast_generated           │
└────────┬────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  Event: operation_created                │
│  (Preventive maintenance)                │
│  Priority: HIGH                          │
└────────┬────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  Event: maintenance_scheduled            │
│  Priority: NORMAL                        │
└────────┬────────────────────────────────┘
         │
         │ (30 days later)
         ▼
┌─────────────────────────────────────────┐
│  Event: maintenance_completed            │
│  Priority: NORMAL                        │
└────────┬────────────────────────────────┘
         │
         ▼
   Infrastructure status updated
   Next maintenance scheduled
   Failure prevented! ✅
```

### Implementation

**Step 1: Forecast engine publishes prediction**

```python
async def publish_infrastructure_forecast(
    infrastructure_id: str,
    forecast_results: dict,
    tenant_id: str
):
    """AI forecast engine publishes prediction"""
    
    forecast_id = str(uuid.uuid4())
    
    # Publish forecast
    await publish_event(
        event_type="forecast_generated",
        payload={
            "forecast_id": forecast_id,
            "forecast_type": "infrastructure_stress",
            "infrastructure_id": infrastructure_id,
            "predictions": forecast_results,
            "confidence": 0.89,
            "model_version": "v2.3"
        },
        source="forecast_engine",
        tenant_id=tenant_id,
        priority=EventPriority.NORMAL,
        source_entity_type="infrastructure_entity",
        source_entity_id=infrastructure_id
    )
    
    # If threshold exceeded, publish separate event
    if forecast_results["predicted_value"] > forecast_results["threshold"]:
        await publish_event(
            event_type="forecast_threshold_exceeded",
            payload={
                "forecast_id": forecast_id,
                "forecast_type": "infrastructure_stress",
                "infrastructure_id": infrastructure_id,
                "predicted_value": forecast_results["predicted_value"],
                "threshold": forecast_results["threshold"],
                "days_until_threshold": forecast_results["days_until_threshold"]
            },
            source="forecast_engine",
            tenant_id=tenant_id,
            priority=EventPriority.HIGH,
            causation_id=forecast_id
        )
```

**Step 2: Listener creates preventive operation**

From `event_listeners.py`:
```python
async def handle_forecast_threshold(event: Event):
    """Create preventive operation from forecast"""
    
    operation_id = str(uuid.uuid4())
    
    await publish_event(
        event_type="operation_created",
        payload={
            "operation_id": operation_id,
            "operation_type": f"preventive_{event.payload['forecast_type']}",
            "forecast_id": event.payload["forecast_id"],
            "infrastructure_id": event.payload["infrastructure_id"],
            "priority": "high",
            "predicted_value": event.payload["predicted_value"],
            "threshold": event.payload["threshold"]
        },
        source="forecast_engine",
        tenant_id=event.tenant_id,
        priority=EventPriority.HIGH,
        causation_id=event.event_id,
        correlation_id=event.correlation_id
    )
```

---

## Example 5: Event Correlation and Tracing

### Correlation ID Usage

**Use Case**: Track all events related to a specific incident

```python
# Initial event creates correlation ID
correlation_id = str(uuid.uuid4())

# Event 1: Citizen report
report_event = await publish_event(
    event_type="citizen_report_created",
    payload={...},
    source="citizen_portal",
    tenant_id="riyadh",
    correlation_id=correlation_id  # ← Link all related events
)

# Event 2: Operation (caused by report)
await publish_event(
    event_type="operation_created",
    payload={...},
    source="operations_engine",
    tenant_id="riyadh",
    causation_id=report_event,  # ← Parent event
    correlation_id=correlation_id  # ← Same correlation group
)

# Event 3: Operation completion (caused by operation creation)
await publish_event(
    event_type="operation_completed",
    payload={...},
    source="field_app",
    tenant_id="riyadh",
    causation_id=operation_event,
    correlation_id=correlation_id  # ← Same correlation group
)

# Query all related events
correlated_events = await conn.fetch(
    "SELECT * FROM get_correlated_events($1)",
    correlation_id
)
```

### Causation Chain Tracing

```python
# Get complete causation chain
event_chain = await conn.fetch(
    "SELECT * FROM get_event_chain($1)",
    root_event_id
)

# Result:
# Level 1: citizen_report_created (root)
# Level 2: operation_created (caused by Level 1)
# Level 3: forecast_generated (caused by Level 2)
# Level 3: resource_allocated (caused by Level 2)
# Level 3: operation_completed (caused by Level 2)
# Level 4: citizen_report_resolved (caused by Level 3)
```

---

## Integration Patterns

### Pattern 1: Publish from API Endpoint

```python
from fastapi import APIRouter
from event_bus import publish_event, EventPriority

router = APIRouter()

@router.post("/api/v1/maintenance/complete")
async def complete_maintenance(data: dict, tenant_id: str):
    """Complete maintenance and publish event"""
    
    # Update database
    await update_maintenance_record(data["maintenance_id"], "completed")
    
    # Publish event
    await publish_event(
        event_type="maintenance_completed",
        payload={
            "maintenance_id": data["maintenance_id"],
            "infrastructure_id": data["infrastructure_id"],
            "maintenance_type": data["type"],
            "status": "success",
            "duration_hours": data["duration_hours"],
            "cost": data["cost"]
        },
        source="maintenance_api",
        tenant_id=tenant_id,
        priority=EventPriority.NORMAL,
        source_entity_type="maintenance_record",
        source_entity_id=data["maintenance_id"]
    )
    
    return {"status": "completed", "message": "Maintenance recorded successfully"}
```

### Pattern 2: Listener Publishes Follow-up Event

```python
async def handle_operation_completed(event: Event):
    """Operation completed → Close related reports"""
    
    operation_id = event.payload["operation_id"]
    source_report_id = event.payload.get("source_report_id")
    
    if source_report_id:
        # Publish follow-up event
        await publish_event(
            event_type="citizen_report_resolved",
            payload={
                "report_id": source_report_id,
                "resolved_by_operation": operation_id,
                "resolution_time": event.payload["completion_time"]
            },
            source="government_operations_engine",
            tenant_id=event.tenant_id,
            causation_id=event.event_id,  # ← Link to parent event
            correlation_id=event.correlation_id
        )
```

### Pattern 3: External System Integration

```python
async def sync_with_external_gis(event: Event):
    """Sync infrastructure changes to external GIS system"""
    
    if event.event_type == "infrastructure_updated":
        infrastructure_id = event.payload["infrastructure_id"]
        
        # Call external API
        response = await external_gis_client.update_feature(
            feature_id=infrastructure_id,
            geometry=event.payload["geometry"],
            attributes=event.payload["attributes"]
        )
        
        # Publish integration sync event
        if response.success:
            await publish_event(
                event_type="integration_sync",
                payload={
                    "system": "external_gis",
                    "entity_id": infrastructure_id,
                    "sync_status": "success"
                },
                source="integration_adapter",
                tenant_id=event.tenant_id,
                causation_id=event.event_id
            )
```

---

## Testing and Monitoring

### Testing Event Flows

**Unit Test Example:**

```python
import pytest
from event_bus import Event, EventPriority
from event_listeners import handle_citizen_report_created

@pytest.mark.asyncio
async def test_citizen_report_creates_operation():
    """Test that citizen report event creates operation"""
    
    # Create test event
    event = Event(
        event_type="citizen_report_created",
        payload={
            "report_id": "test-report-123",
            "report_type": "pothole",
            "location": {"lat": 24.7, "lon": 46.7},
            "urgency": "high"
        },
        source="test",
        tenant_id="test-tenant"
    )
    
    # Execute handler
    result = await handle_citizen_report_created(event)
    
    # Assertions
    assert result["success"] == True
    assert "operation_id" in result
    assert result["report_id"] == "test-report-123"
```

### Monitoring Event Processing

**Query pending events:**
```sql
SELECT * FROM system_events
WHERE status = 'pending'
ORDER BY created_at ASC;
```

**Query failed events:**
```sql
SELECT * FROM v_failed_events;
```

**Query listener performance:**
```sql
SELECT * FROM v_listener_performance;
```

**Query event statistics:**
```sql
SELECT * FROM calculate_event_stats('tenant-uuid', NULL, 24);
```

### Dashboard Metrics

Key metrics to monitor:

1. **Event Volume**: Events/hour by type
2. **Processing Latency**: Time from publish to completion
3. **Listener Success Rate**: % successful executions
4. **Failed Events**: Count requiring manual intervention
5. **Queue Depth**: Pending events count
6. **Average Processing Time**: ms per event type

### Example Monitoring Dashboard

```python
async def get_event_dashboard_metrics(tenant_id: str):
    """Get metrics for event bus dashboard"""
    
    async with db_pool.acquire() as conn:
        # Event statistics (last 24 hours)
        stats = await conn.fetch(
            "SELECT * FROM calculate_event_stats($1, NULL, 24)",
            tenant_id
        )
        
        # Recent failed events
        failed = await conn.fetch(
            "SELECT * FROM v_failed_events WHERE tenant_id = $1 LIMIT 10",
            tenant_id
        )
        
        # Listener performance
        performance = await conn.fetch(
            "SELECT * FROM v_listener_performance"
        )
        
        # Pending events count
        pending_count = await conn.fetchval(
            "SELECT COUNT(*) FROM system_events WHERE tenant_id = $1 AND status = 'pending'",
            tenant_id
        )
        
        return {
            "statistics": [dict(row) for row in stats],
            "failed_events": [dict(row) for row in failed],
            "listener_performance": [dict(row) for row in performance],
            "pending_count": pending_count
        }
```

---

## Best Practices

### 1. Event Payload Design

**✅ Good - Minimal, focused payload:**
```python
{
    "report_id": "uuid",
    "report_type": "pothole",
    "urgency": "high",
    "location": {"lat": 24.7, "lon": 46.7}
}
```

**❌ Bad - Excessive data:**
```python
{
    "report_id": "uuid",
    "report_type": "pothole",
    "urgency": "high",
    "location": {...},
    "citizen_full_profile": {...},  # ← Don't include entire objects
    "historical_reports": [...],    # ← Don't include large arrays
    "image_base64": "..."          # ← Store URLs, not binary data
}
```

### 2. Error Handling

**Always wrap handlers in try/catch:**
```python
async def handle_event(event: Event):
    try:
        # Handler logic
        result = await process_event(event)
        return {"success": True, "result": result}
    except Exception as e:
        logger.error(f"Handler failed: {e}")
        raise  # Let event bus handle retry
```

### 3. Idempotency

**Ensure listeners can handle duplicate events:**
```python
async def handle_operation_created(event: Event):
    operation_id = event.payload["operation_id"]
    
    # Check if already processed
    existing = await db.fetchval(
        "SELECT operation_id FROM operations WHERE operation_id = $1",
        operation_id
    )
    
    if existing:
        return {"success": True, "skipped": True, "reason": "Already processed"}
    
    # Process event
    await create_operation(operation_id, ...)
```

### 4. Use Correlation IDs

**Always link related events:**
```python
# Create correlation ID for new workflows
correlation_id = str(uuid.uuid4())

# Use same correlation ID for all related events
await publish_event(..., correlation_id=correlation_id)
```

### 5. Appropriate Priority Levels

- **CRITICAL**: Infrastructure failures, emergencies, safety alerts
- **HIGH**: Citizen reports (urgent), forecast thresholds, alert escalations
- **NORMAL**: Standard operations, analytics updates
- **LOW**: Background tasks, metric aggregation

---

## Conclusion

The Event-Driven Architecture provides:

✅ **Decoupling**: Systems communicate via events, not direct calls  
✅ **Asynchronous Processing**: Non-blocking, scalable event handling  
✅ **Audit Trail**: Complete event history with correlation and causation  
✅ **Resilience**: Automatic retries, error handling, and recovery  
✅ **Extensibility**: Add new listeners without modifying existing code  
✅ **Integration**: Easy integration with external systems  
✅ **Monitoring**: Built-in metrics and performance tracking  

**Use Cases**:
- Citizen service workflows (report → operation → resolution)
- Infrastructure monitoring and alerting
- Predictive maintenance workflows
- Inter-system communication
- Audit and compliance tracking
- Real-time analytics updates

---

*Document Version: 1.0*  
*Last Updated: March 5, 2026*  
*System: Event-Driven Architecture*
