# 🤖 Autonomous Operations Engine - Phase 29 Documentation

## Table of Contents
1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Key Features](#key-features)
4. [Rule Configuration](#rule-configuration)
5. [Action Types](#action-types)
6. [Safety Policies](#safety-policies)
7. [API Reference](#api-reference)
8. [Integration Guide](#integration-guide)
9. [Use Cases](#use-cases)
10. [Monitoring & Troubleshooting](#monitoring--troubleshooting)

---

## Overview

The **Autonomous Operations Engine** enables the Digital Employees platform to automatically trigger operational actions based on analytics, alerts, and AI recommendations without requiring human intervention for routine tasks, while maintaining comprehensive safety controls and human oversight capabilities.

### Key Capabilities

✅ **Multi-Source Trigger System**
- Monitoring alerts
- IoT sensor data
- AI recommendations
- Workflow status changes
- Infrastructure conditions
- Scheduled tasks

✅ **Comprehensive Action Types**
- Create government operations
- Schedule maintenance
- Assign teams
- Send notifications
- Trigger emergency responses
- Update workflows
- Adjust resources
- Escalate issues
- Generate reports
- Invoke procedures

✅ **Safety Mechanisms**
- Human override capability
- Approval thresholds (auto/manual/critical)
- Critical action confirmation
- Execution limits (rate, concurrency, daily)
- Policy enforcement
- Comprehensive audit logging

✅ **Platform Integration**
- AI Decision Engine
- IoT Sensor Engine
- Workflow Automation Engine
- Government Operations Engine
- Monitoring Engine
- Security Intelligence Engine

---

## Architecture

### System Components

```
┌─────────────────────────────────────────────────────────────┐
│                   TRIGGER SOURCES                           │
├─────────────────────────────────────────────────────────────┤
│  Monitoring    IoT         AI          Workflow   Infra     │
│  Alerts     │ Sensors  │ Recommends │ Status  │ Conditions │
└──────┬──────┴─────┬────┴──────┬─────┴────┬────┴──────┬─────┘
       │            │           │          │           │
       └────────────┴───────────┴──────────┴───────────┘
                            │
                            ▼
           ┌────────────────────────────────┐
           │   AUTONOMOUS OPERATIONS ENGINE  │
           ├────────────────────────────────┤
           │  • Rule Engine                 │
           │  • Condition Evaluator         │
           │  • Policy Enforcer             │
           │  • Action Executor             │
           └────────┬───────────────────────┘
                    │
       ┌────────────┼────────────┐
       │            │            │
       ▼            ▼            ▼
┌───────────┐ ┌──────────┐ ┌─────────────┐
│ Approval  │ │ Execute  │ │   Audit     │
│ Workflow  │ │ Actions  │ │   Logging   │
└───────────┘ └──────────┘ └─────────────┘
       │            │            │
       └────────────┴────────────┘
                    │
                    ▼
         ┌──────────────────────┐
         │  TARGET SERVICES     │
         ├──────────────────────┤
         │ • Government Ops     │
         │ • Maintenance System │
         │ • Notification Hub   │
         │ • Emergency Response │
         │ • Resource Manager   │
         └──────────────────────┘
```

### Data Flow

1. **Trigger Detection**: System monitors various sources for trigger conditions
2. **Rule Evaluation**: Matching rules are identified and conditions evaluated
3. **Policy Check**: Safety policies are enforced
4. **Approval Flow**: Actions routed through approval workflow if required
5. **Execution**: Approved actions are executed with timeout and error handling
6. **Audit Trail**: All operations logged for compliance and debugging

---

## Key Features

### 1. Rule-Based Automation

**Autonomous Rules** define:
- **Trigger Condition**: When should the rule activate?
- **Actions**: What should happen when triggered?
- **Approval Level**: Does it need human approval?
- **Priority**: How important is this rule? (1-10)
- **Status**: Is the rule active, inactive, suspended, or testing?

**Example Rule:**
```json
{
  "rule_name": "Critical Infrastructure Alert Response",
  "trigger": {
    "trigger_type": "alert",
    "source_entity": "alert_type:infrastructure",
    "condition_expression": "severity == 'critical' and affected_count > 100",
    "parameters": {"threshold": 100}
  },
  "actions": [
    {
      "action_type": "create_operation",
      "target_service": "government_operations_engine",
      "action_parameters": {
        "operation_title": "Emergency Infrastructure Repair",
        "priority": "critical",
        "department_id": "public_works"
      },
      "approval_level": "manual",
      "timeout_seconds": 300
    },
    {
      "action_type": "notify_department",
      "target_service": "notification_system",
      "action_parameters": {
        "department_id": "public_works",
        "message": "Critical infrastructure alert - operation created",
        "priority": "high"
      },
      "approval_level": "auto"
    }
  ],
  "priority": 9,
  "status": "active"
}
```

### 2. Trigger Types

| Trigger Type | Description | Example Use Case |
|--------------|-------------|------------------|
| **alert** | Monitoring alert triggered | Critical system failure detected |
| **sensor_data** | IoT sensor threshold exceeded | Temperature > 40°C |
| **ai_recommendation** | AI Decision Engine recommendation | AI suggests infrastructure upgrade |
| **workflow_status** | Workflow reached specific state | Approval workflow completed |
| **infrastructure_condition** | Infrastructure metric threshold | Traffic congestion > 80% |
| **scheduled** | Time-based scheduled trigger | Daily maintenance at 2 AM |
| **manual** | Manually triggered by operator | Operator initiates response |
| **cascade** | Triggered by another action | Previous action completed |

### 3. Action Types

| Action Type | Description | Approval Level | Target Service |
|-------------|-------------|----------------|----------------|
| **create_operation** | Create government operation | Manual/Critical | Government Operations |
| **schedule_maintenance** | Schedule maintenance task | Auto/Manual | Maintenance System |
| **assign_team** | Assign team to task | Auto | Team Management |
| **notify_department** | Send notification | Auto | Notification Hub |
| **trigger_emergency** | Trigger emergency response | Critical | Emergency System |
| **update_workflow** | Update workflow status | Auto | Workflow Engine |
| **adjust_resource** | Adjust resource allocation | Manual | Resource Manager |
| **escalate_issue** | Escalate to higher authority | Manual | Escalation System |
| **create_report** | Generate automated report | Auto | Reporting Engine |
| **invoke_procedure** | Invoke predefined procedure | Auto/Manual | Procedure Executor |

### 4. Approval Levels

| Level | Description | Use Case | Execution |
|-------|-------------|----------|-----------|
| **auto** | Automatic execution | Routine operations | Immediate |
| **manual** | Requires manual approval | Non-critical operations | After approval |
| **critical** | Requires authorized approval | High-impact operations | After critical approval |
| **emergency** | Emergency override | Life-threatening situations | Immediate with logging |

### 5. Safety Policies

**Policy Types:**

1. **Approval Threshold**
   - Defines which actions require approval
   - Can override action-level approval settings
   - Example: All emergency actions require critical approval

2. **Execution Limit**
   - Limits execution frequency
   - Prevents runaway automation
   - Example: Max 10 executions per hour

3. **Confirmation Required**
   - Requires explicit confirmation for certain actions
   - Example: Confirm before triggering emergency

4. **Human Override**
   - Allows human to override autonomous decisions
   - Requires reason documentation
   - Example: Operator cancels automated response

5. **Rollback Capable**
   - Defines which actions can be rolled back
   - Stores rollback data
   - Example: Resource adjustments can be reverted

**Example Policy:**
```json
{
  "policy_name": "Critical Emergency Actions Require Approval",
  "policy_type": "approval_threshold",
  "applicable_action_types": ["trigger_emergency"],
  "constraints": {
    "required_approval_level": "critical",
    "authorized_roles": ["emergency_coordinator", "city_director"]
  },
  "enabled": true
}
```

---

## Rule Configuration

### Creating a Rule

**Step 1: Define Trigger Condition**

```python
trigger = {
    "trigger_type": "sensor_data",
    "source_entity": "sensor:temperature:district_1",
    "condition_expression": "temperature > 35 and duration_minutes > 30",
    "parameters": {
        "temperature_threshold": 35,
        "duration_threshold_minutes": 30
    }
}
```

**Step 2: Define Actions**

```python
actions = [
    {
        "action_type": "notify_department",
        "target_service": "notification_system",
        "action_parameters": {
            "department_id": "climate_control",
            "message": "High temperature alert in District 1",
            "priority": "high",
            "channels": ["sms", "email", "system"]
        },
        "approval_level": "auto",
        "timeout_seconds": 60
    },
    {
        "action_type": "adjust_resource",
        "target_service": "resource_manager",
        "action_parameters": {
            "resource_type": "cooling_system",
            "district_id": "district_1",
            "adjustment": "increase_capacity",
            "adjustment_value": 20
        },
        "approval_level": "manual",
        "timeout_seconds": 300
    }
]
```

**Step 3: Create Rule via API**

```bash
curl -X POST http://localhost:8000/api/v1/autonomous/rules \
  -H "Content-Type: application/json" \
  -d '{
    "tenant_id": "riyadh_gov",
    "rule_name": "High Temperature Response",
    "description": "Automatically respond to high temperature alerts",
    "trigger": {
      "trigger_type": "sensor_data",
      "source_entity": "sensor:temperature:district_1",
      "condition_expression": "temperature > 35",
      "parameters": {"threshold": 35}
    },
    "actions": [...],
    "priority": 8,
    "status": "active",
    "created_by": "admin@example.com"
  }'
```

### Condition Expression Syntax

Condition expressions are evaluated as Python expressions with a safe namespace:

**Supported Operators:**
- Comparison: `==`, `!=`, `>`, `<`, `>=`, `<=`
- Logical: `and`, `or`, `not`
- Membership: `in`, `not in`
- Functions: `str()`, `int()`, `float()`, `len()`, `abs()`, `min()`, `max()`

**Examples:**

```python
# Simple comparison
"severity == 'critical'"

# Multiple conditions
"temperature > 35 and humidity < 20"

# Complex logic
"severity == 'critical' and (affected_count > 100 or duration_hours > 2)"

# String matching
"alert_type in ['infrastructure', 'emergency']"

# Numeric threshold
"utilization_percent > 80 and available_capacity < 10"
```

### Execution Thresholds

Configure rate limiting per rule:

```json
{
  "rule_id": "550e8400-e29b-41d4-a716-446655440000",
  "max_executions_per_hour": 10,
  "max_executions_per_day": 50,
  "max_concurrent_executions": 3,
  "cooldown_seconds": 300
}
```

- **max_executions_per_hour**: Maximum triggers per hour
- **max_executions_per_day**: Maximum triggers per day
- **max_concurrent_executions**: Maximum simultaneous executions
- **cooldown_seconds**: Minimum seconds between executions

---

## Action Types

### 1. Create Operation

**Description:** Create a government operation in the Government Operations Engine

**Parameters:**
```json
{
  "operation_title": "Emergency Infrastructure Repair",
  "description": "Repair critical infrastructure damage",
  "priority": "critical",
  "department_id": "public_works",
  "assigned_team": "emergency_response_team_1",
  "estimated_duration_hours": 48
}
```

**Approval:** Manual or Critical

**Rollback:** Not supported (operations are records, not reversible actions)

---

### 2. Schedule Maintenance

**Description:** Schedule maintenance task in the maintenance system

**Parameters:**
```json
{
  "task_name": "Routine Equipment Inspection",
  "asset_id": "pump_station_01",
  "scheduled_date": "2025-03-10T08:00:00Z",
  "priority": "normal",
  "estimated_duration_hours": 4,
  "assigned_technician": "tech_123"
}
```

**Approval:** Auto or Manual

**Rollback:** Supported (can cancel scheduled maintenance)

---

### 3. Assign Team

**Description:** Assign team to a task or operation

**Parameters:**
```json
{
  "team_id": "emergency_team_alpha",
  "task_id": "operation_456",
  "role": "primary_responder",
  "estimated_hours": 12
}
```

**Approval:** Auto

**Rollback:** Supported (can reassign)

---

### 4. Notify Department

**Description:** Send notification to department

**Parameters:**
```json
{
  "department_id": "public_works",
  "message": "Critical infrastructure alert - immediate response required",
  "priority": "high",
  "channels": ["sms", "email", "system"],
  "recipients": ["dept_head", "on_call_manager"]
}
```

**Approval:** Auto

**Rollback:** Not supported (messages cannot be unsent)

---

### 5. Trigger Emergency

**Description:** Trigger emergency response protocol

**Parameters:**
```json
{
  "emergency_type": "infrastructure_failure",
  "severity": "critical",
  "location": {
    "district": "district_1",
    "coordinates": [24.7136, 46.6753]
  },
  "description": "Major water main break affecting 5000 residents",
  "estimated_impact": "high",
  "required_response_teams": ["water_emergency", "traffic_control"]
}
```

**Approval:** Critical or Emergency

**Rollback:** Not supported (emergency responses logged but not reversible)

---

### 6. Update Workflow

**Description:** Update workflow status in Workflow Automation Engine

**Parameters:**
```json
{
  "workflow_id": "workflow_789",
  "new_status": "escalated",
  "reason": "Automatic escalation due to timeout",
  "escalation_level": 2
}
```

**Approval:** Auto

**Rollback:** Supported (can revert status)

---

### 7. Adjust Resource

**Description:** Adjust resource allocation (e.g., increase capacity, reallocate)

**Parameters:**
```json
{
  "resource_type": "traffic_control_system",
  "resource_id": "traffic_light_grid_01",
  "adjustment_type": "increase_capacity",
  "adjustment_value": 25,
  "duration_minutes": 120,
  "reason": "High traffic congestion detected"
}
```

**Approval:** Manual

**Rollback:** Supported (stores original allocation)

---

### 8. Escalate Issue

**Description:** Escalate issue to higher authority

**Parameters:**
```json
{
  "issue_id": "issue_321",
  "escalation_level": "director",
  "escalated_to": "city_director",
  "reason": "Critical infrastructure issue unresolved after 2 hours",
  "priority": "critical"
}
```

**Approval:** Manual

**Rollback:** Supported (can de-escalate)

---

### 9. Create Report

**Description:** Generate automated report

**Parameters:**
```json
{
  "report_type": "infrastructure_health_summary",
  "time_period": "last_24_hours",
  "include_sections": ["alerts", "incidents", "performance"],
  "recipients": ["operations_manager", "city_director"],
  "format": "pdf"
}
```

**Approval:** Auto

**Rollback:** Not applicable (reports are generated artifacts)

---

### 10. Invoke Procedure

**Description:** Invoke predefined operational procedure

**Parameters:**
```json
{
  "procedure_id": "emergency_shutdown_protocol",
  "target_system": "water_distribution_network",
  "district": "district_3",
  "parameters": {
    "shutdown_type": "controlled",
    "estimated_duration_hours": 6,
    "notify_residents": true
  }
}
```

**Approval:** Critical

**Rollback:** Depends on procedure (some procedures have rollback protocols)

---

## Safety Policies

### Creating Policies

**Example 1: Global Execution Rate Limit**

```json
{
  "policy_name": "Global Execution Rate Limit",
  "policy_type": "execution_limit",
  "description": "Limit all rules to prevent runaway automation",
  "applicable_rules": [],
  "constraints": {
    "max_executions_per_hour": 10,
    "max_executions_per_day": 100
  },
  "enabled": true,
  "priority": 8
}
```

**Example 2: Critical Actions Require Approval**

```json
{
  "policy_name": "Emergency Actions Require Critical Approval",
  "policy_type": "approval_threshold",
  "description": "All emergency triggers require critical approval",
  "applicable_action_types": ["trigger_emergency"],
  "constraints": {
    "required_approval_level": "critical",
    "authorized_roles": ["emergency_coordinator", "city_director"],
    "requires_reason": true
  },
  "enabled": true,
  "priority": 10
}
```

**Example 3: Confirmation Required for High-Impact Actions**

```json
{
  "policy_name": "Confirm High-Impact Operations",
  "policy_type": "confirmation_required",
  "description": "Require confirmation for operations affecting >1000 people",
  "applicable_action_types": ["create_operation", "adjust_resource"],
  "constraints": {
    "impact_threshold": 1000,
    "confirmation_timeout_seconds": 300,
    "require_secondary_approval": true
  },
  "enabled": true,
  "priority": 9
}
```

---

## API Reference

### Endpoints

#### 1. List Rules

```http
GET /api/v1/autonomous/rules?tenant_id=riyadh_gov&status=active
```

**Query Parameters:**
- `tenant_id` (required): Tenant ID
- `status` (optional): Filter by status (active, inactive, suspended, testing)
- `trigger_type` (optional): Filter by trigger type

**Response:**
```json
{
  "success": true,
  "total_count": 25,
  "active_count": 20,
  "inactive_count": 5,
  "rules": [...]
}
```

---

#### 2. Create Rule

```http
POST /api/v1/autonomous/rules
```

**Request Body:**
```json
{
  "tenant_id": "riyadh_gov",
  "rule_name": "Critical Infrastructure Alert Response",
  "description": "Automatically create emergency operation",
  "trigger": {...},
  "actions": [{...}],
  "status": "active",
  "priority": 9,
  "created_by": "admin@example.com"
}
```

**Response:** (201 Created)
```json
{
  "rule_id": "550e8400-e29b-41d4-a716-446655440000",
  "tenant_id": "riyadh_gov",
  "rule_name": "Critical Infrastructure Alert Response",
  ...
}
```

---

#### 3. Update Rule Status

```http
PUT /api/v1/autonomous/rules/{rule_id}/status?tenant_id=riyadh_gov
```

**Request Body:**
```json
{
  "status": "inactive"
}
```

**Response:**
```json
{
  "rule_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "inactive",
  ...
}
```

---

#### 4. Execute Rule Manually

```http
POST /api/v1/autonomous/execute
```

**Request Body:**
```json
{
  "tenant_id": "riyadh_gov",
  "rule_id": "550e8400-e29b-41d4-a716-446655440000",
  "trigger_data": {
    "alert_id": "alert_123",
    "severity": "critical"
  },
  "executed_by": "operator@example.com"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Rule 'Critical Infrastructure Alert Response' executed",
  "actions_created": 2,
  "action_ids": ["action_1", "action_2"]
}
```

---

#### 5. Get Execution Logs

```http
GET /api/v1/autonomous/logs?tenant_id=riyadh_gov&limit=100
```

**Query Parameters:**
- `tenant_id` (required): Tenant ID
- `rule_id` (optional): Filter by rule
- `status` (optional): Filter by execution status
- `limit` (optional): Maximum logs to return (1-1000)

**Response:**
```json
{
  "success": true,
  "total_count": 150,
  "logs": [
    {
      "action_id": "action_1",
      "rule_id": "rule_1",
      "action_type": "create_operation",
      "status": "completed",
      "created_at": "2025-02-24T10:30:00Z",
      ...
    }
  ]
}
```

---

#### 6. Approve Action

```http
POST /api/v1/autonomous/actions/{action_id}/approve
```

**Request Body:**
```json
{
  "action_id": "action_123",
  "tenant_id": "riyadh_gov",
  "approved_by": "supervisor@example.com",
  "notes": "Approved for immediate execution"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Action action_123 approved and executing",
  "action_id": "action_123",
  "approved_by": "supervisor@example.com"
}
```

---

#### 7. Reject Action

```http
POST /api/v1/autonomous/actions/{action_id}/reject
```

**Request Body:**
```json
{
  "action_id": "action_123",
  "tenant_id": "riyadh_gov",
  "rejected_by": "supervisor@example.com",
  "reason": "Duplicate operation already in progress"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Action action_123 rejected",
  "action_id": "action_123",
  "rejected_by": "supervisor@example.com",
  "reason": "Duplicate operation already in progress"
}
```

---

#### 8. Dashboard Statistics

```http
GET /api/v1/autonomous/dashboard?tenant_id=riyadh_gov
```

**Response:**
```json
{
  "success": true,
  "tenant_id": "riyadh_gov",
  "total_rules": 25,
  "active_rules": 20,
  "total_executions": 1250,
  "total_actions": 500,
  "pending_actions": 5,
  "completed_actions": 475,
  "failed_actions": 20,
  "success_rate_percent": 95.0,
  "actions_last_24h": 45,
  "top_performing_rules": [...],
  "recent_failures": [...]
}
```

---

## Integration Guide

### 1. Integrate with AI Decision Engine

**Step 1: Configure Trigger Listener**

```python
# In AI Decision Engine
from autonomous_operations_engine import get_autonomous_operations_engine

async def on_recommendation_generated(recommendation: Dict[str, Any]):
    """Called when AI generates a recommendation"""
    
    autonomous_engine = get_autonomous_operations_engine()
    if not autonomous_engine:
        return
    
    # Trigger autonomous rules
    trigger_data = {
        "tenant_id": recommendation["tenant_id"],
        "recommendation_id": recommendation["recommendation_id"],
        "recommendation_type": recommendation["type"],
        "confidence_score": recommendation["confidence"],
        "recommendation_text": recommendation["text"],
        "priority": recommendation["priority"]
    }
    
    await autonomous_engine.on_ai_recommendation_generated(trigger_data)
```

**Step 2: Create Rule to Act on AI Recommendations**

```json
{
  "rule_name": "High-Confidence AI Infrastructure Upgrade",
  "trigger": {
    "trigger_type": "ai_recommendation",
    "source_entity": "ai_decision_engine",
    "condition_expression": "recommendation_type == 'infrastructure_upgrade' and confidence_score > 0.85",
    "parameters": {}
  },
  "actions": [
    {
      "action_type": "create_operation",
      "target_service": "government_operations_engine",
      "action_parameters": {
        "operation_title": "AI-Recommended Infrastructure Upgrade",
        "priority": "normal"
      },
      "approval_level": "manual"
    }
  ]
}
```

---

### 2. Integrate with IoT Sensor Engine

**Step 1: Configure Sensor Data Listener**

```python
# In IoT Sensor Engine
from autonomous_operations_engine import get_autonomous_operations_engine

async def on_sensor_reading_received(sensor_data: Dict[str, Any]):
    """Called when sensor reading is received"""
    
    autonomous_engine = get_autonomous_operations_engine()
    if not autonomous_engine:
        return
    
    # Trigger autonomous rules
    trigger_data = {
        "tenant_id": sensor_data["tenant_id"],
        "sensor_id": sensor_data["sensor_id"],
        "sensor_type": sensor_data["type"],
        "reading_value": sensor_data["value"],
        "reading_unit": sensor_data["unit"],
        "timestamp": sensor_data["timestamp"],
        "location": sensor_data["location"]
    }
    
    await autonomous_engine.on_sensor_data_received(trigger_data)
```

**Step 2: Create Rule for Sensor Threshold**

```json
{
  "rule_name": "Temperature Threshold Alert",
  "trigger": {
    "trigger_type": "sensor_data",
    "source_entity": "sensor_type:temperature",
    "condition_expression": "reading_value > 40",
    "parameters": {"temperature_threshold": 40}
  },
  "actions": [
    {
      "action_type": "notify_department",
      "target_service": "notification_system",
      "action_parameters": {
        "department_id": "climate_control",
        "message": "High temperature alert"
      },
      "approval_level": "auto"
    }
  ]
}
```

---

### 3. Integrate with Monitoring Engine

**Step 1: Configure Alert Listener**

```python
# In Monitoring Engine
from autonomous_operations_engine import get_autonomous_operations_engine

async def on_alert_triggered(alert: Dict[str, Any]):
    """Called when monitoring alert is triggered"""
    
    autonomous_engine = get_autonomous_operations_engine()
    if not autonomous_engine:
        return
    
    # Trigger autonomous rules
    trigger_data = {
        "tenant_id": alert["tenant_id"],
        "alert_id": alert["alert_id"],
        "alert_type": alert["type"],
        "severity": alert["severity"],
        "title": alert["title"],
        "description": alert["description"],
        "affected_system": alert["affected_system"],
        "affected_count": alert.get("affected_count", 0)
    }
    
    await autonomous_engine.on_alert_triggered(trigger_data)
```

---

## Use Cases

### Use Case 1: Automatic Emergency Response

**Scenario:** Water main break detected by sensors, affecting 5000 residents

**Configuration:**

1. **Trigger:** IoT sensor detects pressure drop
2. **Actions:**
   - Create emergency operation
   - Notify emergency response team
   - Trigger traffic control adjustment (for repair crews)
   - Schedule maintenance once emergency resolved

**Rule:**
```json
{
  "rule_name": "Water Main Break Emergency Response",
  "trigger": {
    "trigger_type": "sensor_data",
    "source_entity": "sensor_type:water_pressure",
    "condition_expression": "pressure_drop_percent > 50 and affected_residents > 1000"
  },
  "actions": [
    {
      "action_type": "trigger_emergency",
      "approval_level": "emergency",
      "action_parameters": {
        "emergency_type": "water_infrastructure_failure"
      }
    },
    {
      "action_type": "notify_department",
      "approval_level": "auto",
      "action_parameters": {
        "department_id": "water_utilities",
        "priority": "critical"
      }
    }
  ],
  "priority": 10
}
```

---

### Use Case 2: AI-Driven Maintenance Scheduling

**Scenario:** AI predicts equipment failure in 30 days

**Configuration:**

1. **Trigger:** AI generates maintenance recommendation with high confidence
2. **Actions:**
   - Schedule preventive maintenance
   - Notify maintenance department
   - Order replacement parts

**Rule:**
```json
{
  "rule_name": "Predictive Maintenance Scheduling",
  "trigger": {
    "trigger_type": "ai_recommendation",
    "source_entity": "ai_decision_engine",
    "condition_expression": "recommendation_type == 'maintenance' and confidence_score > 0.9"
  },
  "actions": [
    {
      "action_type": "schedule_maintenance",
      "approval_level": "manual",
      "action_parameters": {
        "task_name": "Predictive Maintenance - Equipment Replacement"
      }
    }
  ],
  "priority": 7
}
```

---

### Use Case 3: Traffic Congestion Management

**Scenario:** Traffic sensors detect severe congestion

**Configuration:**

1. **Trigger:** Multiple traffic sensors report congestion > 80%
2. **Actions:**
   - Adjust traffic light timing
   - Notify traffic control center
   - Create incident report
   - Display alternative route suggestions

**Rule:**
```json
{
  "rule_name": "Traffic Congestion Response",
  "trigger": {
    "trigger_type": "sensor_data",
    "source_entity": "sensor_type:traffic_flow",
    "condition_expression": "congestion_percent > 80 and duration_minutes > 15"
  },
  "actions": [
    {
      "action_type": "adjust_resource",
      "approval_level": "auto",
      "action_parameters": {
        "resource_type": "traffic_light_system",
        "adjustment": "optimize_for_congestion"
      }
    },
    {
      "action_type": "notify_department",
      "approval_level": "auto",
      "action_parameters": {
        "department_id": "traffic_control"
      }
    }
  ],
  "priority": 8
}
```

---

## Monitoring & Troubleshooting

### Monitoring Dashboard

Access the dashboard for real-time monitoring:

```http
GET /api/v1/autonomous/dashboard?tenant_id=riyadh_gov
```

**Key Metrics:**
- Total Rules: Active, Inactive, Suspended
- Execution Statistics: Total, Success Rate, Failures
- Pending Approvals: Count and details
- Recent Activity: Last 24 hours
- Top Performing Rules: By success rate
- Recent Failures: For investigation

### Execution Logs

View detailed execution logs:

```http
GET /api/v1/autonomous/logs?tenant_id=riyadh_gov&limit=100
```

**Filters:**
- `rule_id`: Show logs for specific rule
- `status`: Filter by execution status
- `severity`: Filter by log severity

### Common Issues

#### Issue 1: Rule Not Triggering

**Symptoms:** Rule is active but not executing when expected

**Troubleshooting:**
1. Check rule status: `GET /api/v1/autonomous/rules/{rule_id}`
2. Verify trigger condition syntax
3. Check execution logs for evaluation errors
4. Verify trigger data is being sent correctly
5. Check execution thresholds (rate limits)

**Solution:**
- Review condition expression for syntax errors
- Ensure trigger data includes all required fields
- Check if rate limit is reached

---

#### Issue 2: Actions Pending Approval Not Executing

**Symptoms:** Actions stuck in pending status

**Troubleshooting:**
1. Check pending approvals: `GET /api/v1/autonomous/actions?status=pending`
2. Verify approval workflow is configured
3. Check if approvers are notified
4. Review approval level requirements

**Solution:**
- Manually approve via API: `POST /api/v1/autonomous/actions/{action_id}/approve`
- Adjust approval level if too restrictive
- Verify notification system is working

---

#### Issue 3: High Failure Rate

**Symptoms:** Many actions failing execution

**Troubleshooting:**
1. Check execution logs: `GET /api/v1/autonomous/logs?status=failed`
2. Review error messages
3. Check target service availability
4. Verify action parameters are correct

**Solution:**
- Fix action parameter errors
- Ensure target services are available
- Increase timeout if actions are timing out
- Add retry logic if appropriate

---

#### Issue 4: Execution Rate Limited

**Symptoms:** Rules not executing despite valid triggers

**Troubleshooting:**
1. Check threshold configuration
2. Review execution counters
3. Check cooldown period

**Solution:**
- Adjust execution limits if too restrictive
- Wait for cooldown period to expire
- Manually reset counters if appropriate

---

## Best Practices

### 1. Start with Testing Mode

Always start new rules in `testing` mode to observe behavior without executing actions:

```json
{
  "rule_name": "New Rule",
  "status": "testing",
  ...
}
```

### 2. Use Appropriate Approval Levels

- **auto**: Routine, low-impact operations
- **manual**: Operations requiring human review
- **critical**: High-impact operations affecting many people/systems
- **emergency**: Life-threatening situations only

### 3. Set Conservative Execution Limits

Start with conservative limits and increase gradually:

```json
{
  "max_executions_per_hour": 5,
  "max_executions_per_day": 20,
  "cooldown_seconds": 600
}
```

### 4. Implement Comprehensive Monitoring

- Monitor dashboard daily
- Set up alerts for high failure rates
- Review logs regularly
- Track success rates per rule

### 5. Document Rules Thoroughly

Use clear, descriptive names and detailed descriptions:

```json
{
  "rule_name": "Critical Infrastructure Alert - Emergency Operation Creation",
  "description": "When a critical infrastructure alert is triggered with >100 affected residents, automatically create an emergency operation and notify emergency response team. Requires manual approval before execution."
}
```

### 6. Test Condition Expressions

Test condition expressions before deployment:

```python
from autonomous_operations_engine import ConditionEvaluator

evaluator = ConditionEvaluator()

condition = TriggerCondition(
    trigger_type=TriggerType.ALERT,
    source_entity="alert_type:infrastructure",
    condition_expression="severity == 'critical' and affected_count > 100",
    parameters={}
)

test_data = {
    "severity": "critical",
    "affected_count": 150
}

result = evaluator.evaluate(condition, test_data)
# result = True
```

### 7. Implement Gradual Rollout

Roll out autonomous operations gradually:
1. Start with low-impact, high-frequency operations
2. Monitor for 1 week
3. Gradually add more complex operations
4. Monitor continuously

### 8. Regular Policy Review

Review and update policies quarterly:
- Are approval levels appropriate?
- Are execution limits reasonable?
- Are policies being enforced correctly?
- Are there new operations that need policies?

---

## Security Considerations

### 1. Role-Based Access Control

Implement strict RBAC for:
- Creating/modifying rules
- Approving actions
- Overriding autonomous decisions
- Viewing execution logs

### 2. Audit Trail

All autonomous operations are logged:
- Rule evaluations
- Action creations
- Approvals/rejections
- Executions and results
- Policy enforcements

### 3. Critical Action Confirmation

Critical actions require:
- Authorized user approval
- Reason documentation
- Secondary confirmation for high-impact operations

### 4. Emergency Override

Emergency override capability:
- Allows immediate halt of autonomous operations
- Requires administrative credentials
- Logged comprehensively
- Notifies supervisors

---

## Support

For issues or questions:

- **Documentation**: This file
- **API Reference**: `/api/v1/autonomous/docs`
- **Dashboard**: `/api/v1/autonomous/dashboard`
- **Health Check**: `/api/v1/autonomous/health`
- **Support Email**: autonomous-ops-support@example.com

---

**🤖 Autonomous Operations Engine - Intelligent Automation with Human Oversight**
