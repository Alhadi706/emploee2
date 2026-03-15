# Workflow Automation Engine - Examples & Documentation

**Created:** March 6, 2026  
**Status:** Production Ready  
**Purpose:** Multi-stage process automation for institutional operations

---

## Table of Contents

1. [System Overview](#system-overview)
2. [Architecture](#architecture)
3. [Core Concepts](#core-concepts)
4. [Example 1: Citizen Incident Workflow](#example-1-citizen-incident-workflow)
5. [Example 2: Project Approval Workflow](#example-2-project-approval-workflow)
6. [Example 3: Maintenance Workflow](#example-3-maintenance-workflow)
7. [Example 4: Task Assignment Patterns](#example-4-task-assignment-patterns)
8. [Example 5: Overdue Escalation](#example-5-overdue-escalation)
9. [Example 6: Event-Driven Triggers](#example-6-event-driven-triggers)
10. [Example 7: Custom Template Creation](#example-7-custom-template-creation)
11. [API Reference](#api-reference)
12. [Integration Patterns](#integration-patterns)
13. [Configuration](#configuration)
14. [Testing](#testing)
15. [Performance Optimization](#performance-optimization)

---

## System Overview

The **Workflow Automation Engine** manages multi-stage institutional processes with:

- **Multi-Stage Execution**: Sequential workflow progression through defined stages
- **RBAC Integration**: Role-based task assignment and execution
- **Auto-Escalation**: Automatic escalation of overdue tasks to supervisors
- **Event-Driven**: Auto-start workflows on specific system events
- **Progress Tracking**: Real-time progress percentage and completion metrics
- **Audit Trail**: Complete history of all workflow actions
- **Multi-Tenant**: Full tenant isolation across all operations

### Components

| Component | Description | Technology |
|-----------|-------------|------------|
| **workflow_engine.py** | Core Python engine (~650 lines) | Python 3.11, asyncio |
| **workflow_router.py** | REST API endpoints (~850 lines) | FastAPI, Pydantic |
| **schema_workflow_automation.sql** | Database schema (~1,000 lines) | PostgreSQL 14+ |
| **Event Bus Integration** | Auto-start workflows | Event-driven architecture |

### Database Tables

| Table | Purpose | Records |
|-------|---------|---------|
| `workflow_templates` | Reusable workflow definitions | 4 default templates |
| `workflow_stages` | Ordered stages within templates | 21 default stages |
| `workflow_instances` | Running workflow executions | Active & historical |
| `workflow_tasks` | Individual executable tasks | Per-stage tasks |
| `workflow_history` | Complete audit trail | All actions |
| `workflow_escalations` | Overdue task management | Auto-created |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        EVENT BUS                                │
│  (citizen_report_created, maintenance_scheduled, etc.)          │
└────────────┬────────────────────────────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────────────────────────────┐
│                   WORKFLOW ENGINE                               │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  1. Auto-Start Logic                                      │  │
│  │     - Detects event                                       │  │
│  │     - Matches template (auto_start_on_event)              │  │
│  │     - Creates workflow_instances                          │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  2. Stage Execution                                       │  │
│  │     - Creates tasks for current stage                     │  │
│  │     - Assigns to role or specific user                    │  │
│  │     - Waits for task completion                           │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  3. Auto-Advance Logic                                    │  │
│  │     - If stage.auto_advance = true                        │  │
│  │     - AND all tasks completed                             │  │
│  │     - THEN advance_workflow_stage()                       │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  4. Overdue Detection (Background - Hourly)               │  │
│  │     - Checks task.due_date < NOW                          │  │
│  │     - Creates escalation records                          │  │
│  │     - Assigns to escalation_role                          │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    POSTGRESQL DATABASE                          │
│  - workflow_instances (status, progress_percentage)             │
│  - workflow_tasks (assigned_user_id, status, result)            │
│  - workflow_history (audit trail)                               │
│  - workflow_escalations (overdue tasks)                         │
└─────────────────────────────────────────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      REST API (FastAPI)                         │
│  POST /workflows/start - Start workflow                         │
│  POST /workflows/tasks/{id}/complete - Complete task            │
│  GET  /workflows/tasks - Get user task queue                    │
│  GET  /workflows/statistics - Performance analytics             │
└─────────────────────────────────────────────────────────────────┘
```

---

## Core Concepts

### Workflow Templates

Reusable definitions for process types:

```python
{
  "template_code": "citizen_incident_workflow",
  "template_name": "إجراءات معالجة بلاغ المواطن",
  "entity_type": "incident",
  "auto_start_on_event": "citizen_report_created",
  "estimated_duration_hours": 72,
  "requires_approval": True
}
```

### Workflow Stages

Sequential steps in a workflow:

```python
{
  "stage_name": "الفحص الميداني",
  "stage_code": "field_inspection",
  "responsible_role": "field_inspector",
  "sequence_order": 3,
  "requires_approval": True,
  "auto_advance": False,
  "max_duration_hours": 48,
  "escalation_role": "operations_manager"
}
```

### Workflow Instances

Running workflow executions:

```python
{
  "workflow_id": "wf_abc123",
  "status": "in_progress",
  "current_stage_name": "الفحص الميداني",
  "current_stage_sequence": 3,
  "progress_percentage": 50,
  "entity_type": "incident",
  "entity_id": "inc_789"
}
```

### Workflow Tasks

Individual executable items:

```python
{
  "task_id": "task_xyz",
  "task_name": "الفحص الميداني",
  "task_type": "approval",
  "assigned_role": "field_inspector",
  "assigned_user_id": "user_123",
  "status": "assigned",
  "result": null,  # Will be: approved, rejected, completed
  "due_date": "2026-03-08T14:00:00"
}
```

---

## Example 1: Citizen Incident Workflow

### Scenario
Municipality receives citizen report about a street light malfunction. System must:
1. Log the incident
2. Review initial report
3. Conduct field inspection
4. Execute repair
5. Verify completion
6. Close incident

### Template Configuration

```sql
-- Template: citizen_incident_workflow
-- Stages: 6
-- Auto-start: citizen_report_created event
-- SLA: 72 hours

INSERT INTO workflow_templates VALUES (
    'tmpl_citizen_inc',
    'riyadh_municipality',
    'إجراءات معالجة بلاغ المواطن',
    'citizen_incident_workflow',
    'incident',
    'Automated workflow for citizen infrastructure complaints',
    true,
    1,
    'citizen_report_created',
    72,
    true,
    false,
    '{}'
);

-- Stage 1: استلام البلاغ (Initial Reception)
INSERT INTO workflow_stages VALUES (
    'stage_001', 'tmpl_citizen_inc',
    'استلام البلاغ', 'initial_reception',
    'incident_coordinator', 'operations', 1,
    false, false, true, 2, 'incident_supervisor',
    '{"action": "log_incident"}', '{}'
);

-- Stage 2: المراجعة الأولية (Initial Review)
INSERT INTO workflow_stages VALUES (
    'stage_002', 'tmpl_citizen_inc',
    'المراجعة الأولية', 'initial_review',
    'incident_reviewer', 'operations', 2,
    false, true, false, 24, 'incident_manager',
    '{"action": "review_incident", "check": "validity"}', '{}'
);

-- Stage 3: الفحص الميداني (Field Inspection)
INSERT INTO workflow_stages VALUES (
    'stage_003', 'tmpl_citizen_inc',
    'الفحص الميداني', 'field_inspection',
    'field_inspector', 'field_operations', 3,
    false, true, false, 48, 'operations_manager',
    '{"action": "inspect_on_site", "required": "photos"}', '{}'
);

-- Stage 4: تنفيذ الإصلاح (Repair Execution)
INSERT INTO workflow_stages VALUES (
    'stage_004', 'tmpl_citizen_inc',
    'تنفيذ الإصلاح', 'repair_execution',
    'maintenance_team', 'maintenance', 4,
    false, false, true, 72, 'maintenance_supervisor',
    '{"action": "execute_repair"}', '{}'
);

-- Stage 5: التحقق من الإنجاز (Verification)
INSERT INTO workflow_stages VALUES (
    'stage_005', 'tmpl_citizen_inc',
    'التحقق من الإنجاز', 'completion_verification',
    'quality_inspector', 'quality_assurance', 5,
    false, true, false, 24, 'quality_manager',
    '{"action": "verify_completion", "check": "quality"}', '{}'
);

-- Stage 6: إغلاق البلاغ (Incident Closure)
INSERT INTO workflow_stages VALUES (
    'stage_006', 'tmpl_citizen_inc',
    'إغلاق البلاغ', 'incident_closure',
    'incident_coordinator', 'operations', 6,
    false, true, false, 8, 'incident_supervisor',
    '{"action": "close_incident", "notify": "citizen"}', '{}'
);
```

### Workflow Execution

#### Step 1: Citizen Reports Incident

```python
# Event published by incident reporting system
event_bus.publish("citizen_report_created", {
    "tenant_id": "riyadh_municipality",
    "incident_id": "inc_20260306_001",
    "incident_type": "street_light_malfunction",
    "location": "King Fahd Road, District 123",
    "latitude": 24.7136,
    "longitude": 46.6753,
    "priority": "medium",
    "reporter_name": "Ahmad Al-Qahtani",
    "reporter_phone": "+966501234567"
})
```

#### Step 2: Workflow Auto-Starts

```python
# Event bus listener (configured in workflow_engine.integrate_with_event_bus)
@event_bus.subscribe("citizen_report_created")
async def on_citizen_report_created(event_data):
    workflow = await workflow_engine.start_workflow(
        tenant_id=event_data["tenant_id"],
        template_code="citizen_incident_workflow",
        entity_type="incident",
        entity_id=event_data["incident_id"],
        started_by="system",
        priority=event_data.get("priority", "medium"),
        metadata={
            "incident_type": event_data["incident_type"],
            "location": event_data["location"],
            "reporter": event_data["reporter_name"]
        }
    )
    
    # Workflow created:
    # workflow_id: wf_abc123
    # status: in_progress
    # current_stage: استلام البلاغ (stage 1)
    # progress_percentage: 17  (1/6 stages)
    # Task created: task_001 (assigned_role: incident_coordinator)
```

#### Step 3: Stage 1 Auto-Advances (auto_advance=true)

```python
# Stage 1 has auto_advance=true, so once task completes, workflow advances
# This happens automatically in complete_workflow_task() SQL function

# No API call needed - task completion triggers advance
```

#### Step 4: Stage 2 Requires Manual Review

```python
# Incident reviewer gets task
GET /api/v1/workflows/tasks?role=incident_reviewer

# Returns:
[{
    "task_id": "task_002",
    "workflow_id": "wf_abc123",
    "task_name": "المراجعة الأولية",
    "task_type": "approval",
    "assigned_role": "incident_reviewer",
    "status": "pending",
    "priority": "medium",
    "due_date": "2026-03-07T14:00:00",
    "is_overdue": false
}]

# Reviewer completes task
POST /api/v1/workflows/tasks/task_002/complete
{
    "completed_by": "user_reviewer_123",
    "result": "approved",
    "decision_notes": "تم التحقق من صحة البلاغ. الضرر مؤكد.",
    "form_data": {
        "validity_check": "passed",
        "incident_confirmed": true,
        "estimated_severity": "medium"
    }
}

# Response:
{
    "status": "completed",
    "task_id": "task_002",
    "workflow": {
        "workflow_id": "wf_abc123",
        "status": "in_progress",
        "current_stage_name": "الفحص الميداني",  # Advanced to stage 3
        "progress_percentage": 50  # 3/6 stages
    }
}
```

#### Step 5: Field Inspector Conducts Inspection

```python
# Assign task to specific field inspector
POST /api/v1/workflows/tasks/task_003/assign
{
    "assigned_user_id": "user_inspector_456",
    "assigned_by": "operations_manager_789"
}

# Inspector completes with photos
POST /api/v1/workflows/tasks/task_003/complete
{
    "completed_by": "user_inspector_456",
    "result": "approved",
    "decision_notes": "تم فحص الموقع. العمود رقم 456 يحتاج استبدال المصباح.",
    "attachments": [
        {
            "file_name": "pole_456_damage.jpg",
            "file_url": "s3://bucket/inspections/pole_456_damage.jpg",
            "file_type": "image/jpeg"
        },
        {
            "file_name": "location_map.jpg",
            "file_url": "s3://bucket/inspections/location_map.jpg",
            "file_type": "image/jpeg"
        }
    ],
    "form_data": {
        "pole_number": "456",
        "issue_type": "lamp_replacement",
        "estimated_cost": 500,
        "estimated_hours": 2
    }
}
```

#### Step 6: Maintenance Team Executes Repair (Auto-Advance)

```python
# Stage 4 has auto_advance=true
# Maintenance team completes repair
POST /api/v1/workflows/tasks/task_004/complete
{
    "completed_by": "maintenance_tech_789",
    "result": "completed",
    "decision_notes": "تم استبدال المصباح. تم التشغيل والاختبار.",
    "form_data": {
        "work_performed": "lamp_replacement",
        "parts_used": ["lamp_model_xyz"],
        "actual_hours": 1.5
    }
}

# Workflow automatically advances to stage 5 (Verification)
```

#### Step 7: Quality Inspector Verifies

```python
POST /api/v1/workflows/tasks/task_005/complete
{
    "completed_by": "quality_inspector_101",
    "result": "approved",
    "decision_notes": "تم التحقق من جودة العمل. المصباح يعمل بشكل صحيح.",
    "attachments": [
        {
            "file_name": "completion_photo.jpg",
            "file_url": "s3://bucket/verifications/completion_photo.jpg"
        }
    ]
}

# Advances to stage 6 (Closure)
```

#### Step 8: Incident Closure

```python
POST /api/v1/workflows/tasks/task_006/complete
{
    "completed_by": "incident_coordinator_202",
    "result": "completed",
    "decision_notes": "تم إغلاق البلاغ. تم إشعار المواطن.",
    "form_data": {
        "citizen_notified": true,
        "satisfaction_rating": 5,
        "resolution_time_hours": 48
    }
}

# Workflow status changes to 'completed'
# Progress: 100%
# Event published: workflow_completed
```

### Monitoring Progress

```python
# Get workflow details at any time
GET /api/v1/workflows/wf_abc123

# Returns:
{
    "workflow_id": "wf_abc123",
    "template_name": "إجراءات معالجة بلاغ المواطن",
    "status": "completed",
    "current_stage_name": null,
    "progress_percentage": 100,
    "started_at": "2026-03-06T10:00:00",
    "completed_at": "2026-03-08T10:00:00",
    "tasks": [
        {"task_name": "استلام البلاغ", "status": "completed", "result": "completed"},
        {"task_name": "المراجعة الأولية", "status": "completed", "result": "approved"},
        {"task_name": "الفحص الميداني", "status": "completed", "result": "approved"},
        {"task_name": "تنفيذ الإصلاح", "status": "completed", "result": "completed"},
        {"task_name": "التحقق من الإنجاز", "status": "completed", "result": "approved"},
        {"task_name": "إغلاق البلاغ", "status": "completed", "result": "completed"}
    ]
}

# Get audit trail
GET /api/v1/workflows/history/wf_abc123

# Returns complete history:
[
    {"action_type": "workflow_started", "action_by": "system", "created_at": "2026-03-06T10:00:00"},
    {"action_type": "stage_entered", "new_stage": "استلام البلاغ", "created_at": "2026-03-06T10:00:00"},
    {"action_type": "task_completed", "action_by": "user_coordinator", "created_at": "2026-03-06T10:15:00"},
    {"action_type": "stage_entered", "new_stage": "المراجعة الأولية", "created_at": "2026-03-06T10:15:00"},
    // ... complete audit trail
]
```

---

## Example 2: Project Approval Workflow

### Scenario
Engineering department submits new bridge project. Requires:
1. Project submission
2. Technical review (engineering feasibility)
3. Feasibility assessment (cost-benefit)
4. Financial approval (budget allocation)
5. Executive approval (final sign-off)

### Workflow Configuration

**Template:** `project_approval_workflow`  
**Stages:** 5  
**Estimated Duration:** 168 hours (1 week)  
**Parallel Execution:** No (sequential approvals)

### Stage Details

| Stage | Role | Duration | Approval Required | Auto-Advance |
|-------|------|----------|-------------------|--------------|
| تقديم المشروع | project_initiator | 24h | No | Yes |
| المراجعة الفنية | technical_reviewer | 72h | Yes | No |
| تقييم الجدوى | feasibility_analyst | 120h | Yes | No |
| الموافقة المالية | finance_director | 72h | Yes | No |
| الموافقة التنفيذية | executive_approver | 120h | Yes | No |

### Execution Flow

```python
# 1. Start workflow manually
POST /api/v1/workflows/start
{
    "tenant_id": "riyadh_municipality",
    "template_code": "project_approval_workflow",
    "entity_type": "project",
    "entity_id": "proj_bridge_001",
    "started_by": "eng_manager_123",
    "priority": "high",
    "metadata": {
        "project_name": "Al-Olaya Bridge Expansion",
        "estimated_cost": 15000000,
        "project_duration_months": 18
    }
}

# 2. Technical reviewer evaluates
POST /api/v1/workflows/tasks/{task_id}/complete
{
    "completed_by": "tech_reviewer_456",
    "result": "approved",
    "decision_notes": "التصميم الهندسي متوافق مع المعايير. يوصى بالموافقة.",
    "form_data": {
        "structural_feasibility": "approved",
        "safety_compliance": "passed",
        "environmental_impact": "moderate"
    }
}

# 3. Feasibility analyst assesses cost-benefit
POST /api/v1/workflows/tasks/{task_id}/complete
{
    "completed_by": "feasibility_analyst_789",
    "result": "approved",
    "decision_notes": "العائد المتوقع يبرر التكلفة. نسبة الجدوى الاقتصادية 1.8.",
    "form_data": {
        "roi": 1.8,
        "payback_period_years": 12,
        "economic_benefit": "high"
    }
}

# 4. Finance director approves budget
POST /api/v1/workflows/tasks/{task_id}/complete
{
    "completed_by": "finance_director_101",
    "result": "approved",
    "decision_notes": "الميزانية متوفرة في بند المشاريع الرأسمالية.",
    "form_data": {
        "budget_allocation": 15000000,
        "funding_source": "capital_projects_2026",
        "payment_schedule": "quarterly"
    }
}

# 5. Executive approval (final stage)
POST /api/v1/workflows/tasks/{task_id}/complete
{
    "completed_by": "executive_approver_202",
    "result": "approved",
    "decision_notes": "تمت الموافقة التنفيذية. يبدأ التنفيذ في Q2 2026.",
    "form_data": {
        "approval_date": "2026-03-15",
        "start_date": "2026-04-01",
        "project_manager": "pm_303"
    }
}

# Workflow completes - project approved
# Event published: workflow_completed
```

### Rejection Handling

```python
# If feasibility analyst rejects:
POST /api/v1/workflows/tasks/{task_id}/complete
{
    "completed_by": "feasibility_analyst_789",
    "result": "rejected",
    "decision_notes": "العائد المتوقع لا يبرر التكلفة العالية. يوصى بإعادة التصميم.",
    "form_data": {
        "rejection_reason": "insufficient_roi",
        "recommended_action": "redesign"
    }
}

# Workflow can be cancelled or sent back for revision
POST /api/v1/workflows/wf_xyz/cancel
{
    "cancelled_by": "eng_manager_123",
    "reason": "مرفوض من تقييم الجدوى. سيتم إعادة التقديم بعد التعديلات."
}
```

---

## Example 3: Maintenance Workflow

### Scenario
Scheduled preventive maintenance for water pump stations. Process:
1. Schedule maintenance
2. Conduct inspection
3. Document findings
4. Quality review

### Configuration

**Template:** `maintenance_workflow`  
**Auto-Start:** `maintenance_scheduled` event  
**Duration:** 48 hours  
**All Stages:** Auto-advance enabled

### Event-Driven Execution

```python
# Maintenance scheduling system publishes event
event_bus.publish("maintenance_scheduled", {
    "tenant_id": "riyadh_municipality",
    "maintenance_id": "maint_pump_station_A_202603",
    "asset_type": "pump_station",
    "asset_id": "pump_station_A",
    "maintenance_type": "preventive",
    "scheduled_date": "2026-03-10",
    "priority": "high"
})

# Workflow auto-starts (no API call needed)
# Stage 1: Maintenance Scheduling - auto_advance=true
# Stage 2: Inspection Execution - auto_advance=true
# Stage 3: Results Documentation - auto_advance=true
# Stage 4: Quality Review - requires_approval=true

# Only quality review requires manual intervention
GET /api/v1/workflows/tasks?role=quality_reviewer

POST /api/v1/workflows/tasks/{task_id}/complete
{
    "completed_by": "quality_reviewer_456",
    "result": "approved",
    "decision_notes": "الصيانة مطابقة للمواصفات. لا توجد مشاكل.",
    "form_data": {
        "quality_rating": 5,
        "issues_found": 0,
        "next_maintenance_date": "2026-06-10"
    }
}

# Workflow completes automatically
```

---

## Example 4: Task Assignment Patterns

### Pattern 1: Role-Based Assignment

```python
# Task assigned to role (any user with role can claim)
{
    "task_id": "task_123",
    "assigned_role": "field_inspector",
    "assigned_user_id": null,  # Not yet assigned to specific user
    "status": "pending"
}

# User with role claims task
POST /api/v1/workflows/tasks/task_123/assign
{
    "assigned_user_id": "user_inspector_456",
    "assigned_by": "supervisor_789"
}

# Now:
{
    "assigned_role": "field_inspector",
    "assigned_user_id": "user_inspector_456",
    "status": "assigned"
}
```

### Pattern 2: Direct User Assignment

```python
# Manager assigns task to specific user immediately
async def create_stage_tasks(workflow_id, tenant_id):
    # Custom logic to assign to specific user based on workload
    user_id = await get_least_busy_user("field_inspector")
    
    await workflow_engine.assign_task(
        task_id=task_id,
        assigned_user_id=user_id,
        assigned_by="system"
    )
```

### Pattern 3: Round-Robin Assignment

```python
# Custom assignment logic
class RoundRobinAssigner:
    def __init__(self):
        self.role_counters = {}
    
    async def assign_task_round_robin(self, task_id, role):
        # Get all users with this role
        users = await db.fetch("""
            SELECT user_id FROM users 
            WHERE role = $1 AND is_active = true
            ORDER BY user_id
        """, role)
        
        if not users:
            return None
        
        # Get counter for this role
        counter = self.role_counters.get(role, 0)
        selected_user = users[counter % len(users)]["user_id"]
        
        # Update counter
        self.role_counters[role] = counter + 1
        
        # Assign
        await workflow_engine.assign_task(
            task_id=task_id,
            assigned_user_id=selected_user,
            assigned_by="system"
        )
        
        return selected_user
```

---

## Example 5: Overdue Escalation

### Automatic Escalation

**Background Process:** Runs every hour

```python
# check_overdue_task() runs hourly
async def check_overdue_task():
    while True:
        await asyncio.sleep(3600)  # 1 hour
        
        escalation_count = await workflow_engine.check_overdue_tasks()
        
        if escalation_count > 0:
            print(f"⚠️ Created {escalation_count} escalations")
```

### Escalation Flow

```python
# Task due_date passes without completion
Task created: 2026-03-06 10:00:00
Due date: 2026-03-07 10:00:00
Status: assigned

# Hourly check at 2026-03-07 11:00:00
# Task is now 1 hour overdue

# SQL function creates escalation:
INSERT INTO workflow_escalations (
    workflow_id, task_id,
    escalation_type, escalated_to_role,
    overdue_by_hours, status
) VALUES (
    'wf_abc123', 'task_123',
    'task_overdue', 'operations_manager',
    1, 'pending'
);

# Update task
UPDATE workflow_tasks 
SET is_overdue = true, overdue_by_hours = 1
WHERE task_id = 'task_123';

# Event published
event_bus.publish("workflow_task_escalated", {
    "workflow_id": "wf_abc123",
    "task_id": "task_123",
    "escalation_id": "esc_456",
    "escalated_to_role": "operations_manager",
    "overdue_by_hours": 1
});
```

### Manager Handles Escalation

```python
# Manager views escalations
GET /api/v1/workflows/escalations?tenant_id=riyadh_municipality&status=pending

# Returns:
[{
    "escalation_id": "esc_456",
    "workflow_id": "wf_abc123",
    "task_id": "task_123",
    "task_name": "الفحص الميداني",
    "escalation_type": "task_overdue",
    "escalated_to_role": "operations_manager",
    "overdue_by_hours": 1,
    "original_assignee_role": "field_inspector"
}]

# Manager resolves escalation
POST /api/v1/workflows/escalations/esc_456/resolve
{
    "resolved_by": "manager_789",
    "resolution_notes": "تم التواصل مع المفتش. سيكمل المهمة خلال ساعتين."
}

# Escalation marked as resolved
# Task still needs completion by original assignee
```

---

## Example 6: Event-Driven Triggers

### Configuring Auto-Start

```sql
-- Template with auto-start
UPDATE workflow_templates
SET auto_start_on_event = 'citizen_report_created'
WHERE template_code = 'citizen_incident_workflow';
```

### Registering Event Listeners

```python
# In workflow_engine.integrate_with_event_bus()
@event_bus.subscribe("citizen_report_created")
async def on_citizen_report_created(event_data):
    await workflow_engine.start_workflow(
        tenant_id=event_data["tenant_id"],
        template_code="citizen_incident_workflow",
        entity_type="incident",
        entity_id=event_data["incident_id"],
        started_by="system",
        priority=event_data.get("priority", "medium")
    )
```

### Publishing Workflow Events

```python
# Workflow events published to event bus
workflow_engine.register_event_listener("workflow_completed",
    lambda data: event_bus.publish("workflow_completed", data))

workflow_engine.register_event_listener("workflow_task_escalated",
    lambda data: event_bus.publish("task_escalated", data))

# Other systems can subscribe
@event_bus.subscribe("workflow_completed")
async def on_workflow_completed(event_data):
    # Send notification to citizen
    # Update dashboard metrics
    # Trigger next workflow
    pass
```

---

## Example 7: Custom Template Creation

### Creating New Template

```python
# 1. Create template
POST /database (direct SQL or via admin API)

INSERT INTO workflow_templates (
    template_id, tenant_id, template_name, template_code,
    entity_type, description, is_active, version,
    auto_start_on_event, estimated_duration_hours,
    requires_approval, parallel_execution, metadata
) VALUES (
    'tmpl_custom_001',
    'riyadh_municipality',
    'إجراءات تراخيص البناء',
    'building_permit_workflow',
    'permit',
    'Workflow for building permit applications',
    true, 1,
    'building_permit_submitted',
    240,  -- 10 days
    true, false,
    '{"permit_types": ["residential", "commercial", "industrial"]}'
);

# 2. Create stages
INSERT INTO workflow_stages (
    stage_id, template_id, stage_name, stage_code,
    responsible_role, responsible_department, sequence_order,
    is_optional, requires_approval, auto_advance,
    max_duration_hours, escalation_role, actions, metadata
) VALUES
    ('stage_permit_001', 'tmpl_custom_001',
     'استلام الطلب', 'application_received',
     'permit_coordinator', 'permits', 1,
     false, false, true, 24, 'permit_supervisor',
     '{"action": "log_application"}', '{}'),
    
    ('stage_permit_002', 'tmpl_custom_001',
     'المراجعة الفنية', 'technical_review',
     'building_engineer', 'engineering', 2,
     false, true, false, 72, 'chief_engineer',
     '{"action": "review_plans", "required": "structural_compliance"}', '{}'),
    
    ('stage_permit_003', 'tmpl_custom_001',
     'مراجعة السلامة', 'safety_review',
     'safety_inspector', 'safety', 3,
     false, true, false, 48, 'safety_director',
     '{"action": "safety_assessment"}', '{}'),
    
    ('stage_permit_004', 'tmpl_custom_001',
     'اعتماد الترخيص', 'permit_approval',
     'permit_approver', 'permits', 4,
     false, true, false, 96, 'permits_director',
     '{"action": "issue_permit"}', '{}');

# 3. Use new template
POST /api/v1/workflows/start
{
    "tenant_id": "riyadh_municipality",
    "template_code": "building_permit_workflow",
    "entity_type": "permit",
    "entity_id": "permit_20260306_001",
    "started_by": "applicant_123",
    "priority": "medium"
}
```

---

## API Reference

### Workflow Management

#### Start Workflow

```bash
POST /api/v1/workflows/start
Content-Type: application/json

{
    "tenant_id": "riyadh_municipality",
    "template_code": "citizen_incident_workflow",
    "entity_type": "incident",
    "entity_id": "inc_123",
    "started_by": "user_456",
    "priority": "high",
    "metadata": {"location": "District 1"}
}

# Response 200 OK
{
    "status": "started",
    "workflow": {
        "workflow_id": "wf_abc123",
        "status": "in_progress",
        "current_stage_name": "استلام البلاغ",
        "progress_percentage": 17,
        "tasks": [...]
    }
}
```

#### Get Workflow

```bash
GET /api/v1/workflows/{workflow_id}

# Response 200 OK
{
    "workflow_id": "wf_abc123",
    "template_name": "إجراءات معالجة بلاغ المواطن",
    "status": "in_progress",
    "current_stage_name": "الفحص الميداني",
    "current_stage_sequence": 3,
    "progress_percentage": 50,
    "priority": "high",
    "started_at": "2026-03-06T10:00:00",
    "due_date": "2026-03-09T10:00:00",
    "is_overdue": false,
    "tasks": [...]
}
```

#### Advance Workflow

```bash
POST /api/v1/workflows/{workflow_id}/advance?completed_by=user_123

# Response 200 OK
{
    "status": "advanced",
    "workflow": {
        "workflow_id": "wf_abc123",
        "current_stage_name": "التحقق من الإنجاز",
        "current_stage_sequence": 5,
        "progress_percentage": 83
    }
}
```

#### Cancel Workflow

```bash
POST /api/v1/workflows/{workflow_id}/cancel
Content-Type: application/json

{
    "cancelled_by": "manager_789",
    "reason": "Request withdrawn by citizen"
}

# Response 200 OK
{
    "status": "cancelled",
    "workflow_id": "wf_abc123"
}
```

#### Get Active Workflows

```bash
GET /api/v1/workflows/active?tenant_id=riyadh_municipality&limit=50

# Response 200 OK
[
    {
        "workflow_id": "wf_abc123",
        "template_name": "إجراءات معالجة بلاغ المواطن",
        "status": "in_progress",
        "current_stage": "الفحص الميداني",
        "progress_percentage": 50,
        "priority": "high",
        "is_overdue": false,
        "pending_tasks": 1,
        "running_hours": 24
    }
]
```

### Task Management

#### Get Tasks

```bash
GET /api/v1/workflows/tasks?role=field_inspector&status=pending&limit=20

# Response 200 OK
[
    {
        "task_id": "task_123",
        "workflow_id": "wf_abc123",
        "task_name": "الفحص الميداني",
        "task_type": "approval",
        "assigned_role": "field_inspector",
        "assigned_user_id": null,
        "status": "pending",
        "priority": "high",
        "due_date": "2026-03-08T10:00:00",
        "is_overdue": false
    }
]
```

#### Get Task Details

```bash
GET /api/v1/workflows/tasks/{task_id}

# Response 200 OK
{
    "task_id": "task_123",
    "workflow_id": "wf_abc123",
    "workflow_name": "إجراءات معالجة بلاغ المواطن",
    "stage_name": "الفحص الميداني",
    "task_name": "الفحص الميداني",
    "task_type": "approval",
    "description": null,
    "assigned_role": "field_inspector",
    "assigned_user_id": "user_456",
    "status": "assigned",
    "priority": "high",
    "due_date": "2026-03-08T10:00:00",
    "requires_attachment": false,
    "form_data": {}
}
```

#### Assign Task

```bash
POST /api/v1/workflows/tasks/{task_id}/assign
Content-Type: application/json

{
    "assigned_user_id": "user_456",
    "assigned_by": "supervisor_789"
}

# Response 200 OK
{
    "status": "assigned",
    "task_id": "task_123",
    "assigned_user_id": "user_456"
}
```

#### Complete Task

```bash
POST /api/v1/workflows/tasks/{task_id}/complete
Content-Type: application/json

{
    "completed_by": "user_456",
    "result": "approved",
    "decision_notes": "تم الفحص بنجاح",
    "form_data": {
        "pole_number": "456",
        "issue_type": "lamp_replacement"
    },
    "attachments": [
        {
            "file_name": "inspection.jpg",
            "file_url": "s3://bucket/inspection.jpg",
            "file_type": "image/jpeg"
        }
    ]
}

# Response 200 OK
{
    "status": "completed",
    "task_id": "task_123",
    "workflow": {
        "workflow_id": "wf_abc123",
        "status": "in_progress",
        "current_stage_name": "تنفيذ الإصلاح",
        "progress_percentage": 67
    }
}
```

### Analytics

#### Get Statistics

```bash
GET /api/v1/workflows/statistics?tenant_id=riyadh_municipality&days_back=30

# Response 200 OK
{
    "overall_stats": {
        "total_workflows": 150,
        "completed_workflows": 120,
        "in_progress_workflows": 25,
        "cancelled_workflows": 5,
        "overdue_workflows": 3,
        "avg_progress_percentage": 75.5
    },
    "template_stats": [
        {
            "template_code": "citizen_incident_workflow",
            "total": 80,
            "completed": 70,
            "avg_completion_hours": 52.3,
            "overdue_workflows": 2
        }
    ],
    "task_stats": {
        "total_tasks": 450,
        "completed_tasks": 380,
        "pending_tasks": 60,
        "overdue_tasks": 10,
        "avg_completion_hours": 12.5
    },
    "escalation_stats": {
        "total_escalations": 15,
        "resolved_escalations": 12,
        "pending_escalations": 3,
        "avg_overdue_hours": 8.2
    }
}
```

---

## Integration Patterns

### 1. Event Bus Integration

```python
# Initialize workflow engine with event bus
@app.on_event("startup")
async def startup():
    workflow_engine = initialize_workflow_engine(db_pool)
    event_bus = get_event_bus()
    
    # Register workflow automation
    await workflow_engine.integrate_with_event_bus(event_bus)
    
    # Start background tasks
    await workflow_engine.start_background_tasks()
```

### 2. Identity Engine Integration

```python
# Validate user has required role
from identity_engine import get_identity_engine

async def validate_task_assignment(task_id, user_id):
    task = await workflow_engine.get_task(task_id)
    identity_engine = get_identity_engine()
    
    # Check user has required role
    user_roles = await identity_engine.get_user_roles(user_id)
    
    if task["assigned_role"] not in user_roles:
        raise PermissionError(f"User lacks role {task['assigned_role']}")
    
    return True
```

### 3. Knowledge Engine Integration

```python
# Learn from workflow patterns
from knowledge_engine import get_knowledge_engine

@event_bus.subscribe("workflow_completed")
async def learn_from_workflow(event_data):
    knowledge_engine = get_knowledge_engine()
    
    # Analyze workflow for learning
    workflow = await workflow_engine.get_workflow(event_data["workflow_id"])
    
    # Learn completion patterns
    await knowledge_engine.learn_from_incident(
        tenant_id=workflow["tenant_id"],
        incident_type=workflow["metadata"].get("incident_type"),
        resolution_time=workflow["actual_duration_hours"]
    )
```

---

## Configuration

### Environment Variables

```bash
# Database
DATABASE_URL=postgresql://user:pass@localhost:5432/digital_employees

# Workflow Engine
WORKFLOW_OVERDUE_CHECK_INTERVAL_HOURS=1
WORKFLOW_AUTO_ESCALATE=true
WORKFLOW_BACKGROUND_TASKS_ENABLED=true

# Event Bus
EVENT_BUS_POLL_INTERVAL_SECONDS=10
EVENT_BUS_BATCH_SIZE=100
```

### Customizing Escalation Thresholds

```python
# Modify escalation logic
async def check_overdue_workflows_custom():
    """Custom overdue detection with grace periods"""
    
    # Get tasks overdue by priority
    high_priority_threshold_hours = 0  # Immediate escalation
    medium_priority_threshold_hours = 4
    low_priority_threshold_hours = 24
    
    # ... custom logic
```

---

## Testing

### Unit Tests

```python
import pytest
from workflow_engine import WorkflowEngine

@pytest.mark.asyncio
async def test_workflow_creation():
    engine = WorkflowEngine(db_pool)
    
    workflow = await engine.start_workflow(
        tenant_id="test_tenant",
        template_code="citizen_incident_workflow",
        entity_type="incident",
        entity_id="test_inc_001",
        started_by="test_user",
        priority="medium"
    )
    
    assert workflow["status"] == "in_progress"
    assert workflow["progress_percentage"] == 17  # 1/6 stages

@pytest.mark.asyncio
async def test_task_completion_auto_advance():
    engine = WorkflowEngine(db_pool)
    
    # Start workflow
    workflow = await engine.start_workflow(...)
    task_id = workflow["tasks"][0]["task_id"]
    
    # Complete task (stage has auto_advance=true)
    updated_workflow = await engine.complete_task(
        task_id=task_id,
        completed_by="test_user",
        result="completed"
    )
    
    # Should have advanced to stage 2
    assert updated_workflow["current_stage_sequence"] == 2
```

### Integration Tests

```bash
# Deploy SQL schema
psql -U digital -d digital_employees -f schema_workflow_automation.sql

# Start server
python main.py

# Test workflow creation
curl -X POST http://localhost:8000/api/v1/workflows/start \
  -H "Content-Type: application/json" \
  -d '{
    "tenant_id": "riyadh_municipality",
    "template_code": "citizen_incident_workflow",
    "entity_type": "incident",
    "entity_id": "test_inc_001",
    "started_by": "test_user",
    "priority": "medium"
  }'

# Should return workflow_id

# Test task completion
curl -X POST http://localhost:8000/api/v1/workflows/tasks/{task_id}/complete \
  -H "Content-Type: application/json" \
  -d '{
    "completed_by": "test_user",
    "result": "approved"
  }'
```

---

## Performance Optimization

### Database Indexing

```sql
-- Key indexes already created in schema
CREATE INDEX idx_workflow_instances_status ON workflow_instances(status, tenant_id);
CREATE INDEX idx_workflow_tasks_assigned ON workflow_tasks(assigned_role, status, tenant_id);
CREATE INDEX idx_workflow_tasks_due_date ON workflow_tasks(due_date) WHERE status IN ('pending', 'assigned', 'in_progress');
```

### Query Optimization

```python
# Use views for complex queries
# v_active_workflows - Pre-joined workflow data
# v_user_task_queue - Pre-filtered task queue
# v_workflow_performance - Pre-aggregated metrics

# Efficient task queue retrieval
tasks = await engine.get_user_tasks(
    role="field_inspector",
    status="pending",
    limit=20  # Paginate results
)
```

### Caching Strategy

```python
# Cache workflow templates (templates rarely change)
from functools import lru_cache

@lru_cache(maxsize=100)
async def get_template_cached(template_code, tenant_id):
    # Cache for 1 hour
    return await db.fetch_template(template_code, tenant_id)
```

### Background Task Tuning

```python
# Adjust overdue check interval based on load
# Low load: Check every hour
# High load: Check every 30 minutes

async def start_background_tasks_optimized(self):
    interval = int(os.getenv('OVERDUE_CHECK_INTERVAL', 3600))
    
    async def check_overdue_task():
        while True:
            await asyncio.sleep(interval)
            await self.check_overdue_tasks()
```

---

## Conclusion

The Workflow Automation Engine provides comprehensive institutional process management with:

✅ **Multi-stage workflows** with sequential or parallel execution  
✅ **RBAC integration** for role-based task assignment  
✅ **Auto-escalation** for overdue tasks  
✅ **Event-driven automation** for seamless integration  
✅ **Complete audit trail** for compliance  
✅ **Real-time analytics** for performance monitoring  

For support or questions, contact the development team.

---

**Document Version:** 1.0  
**Last Updated:** March 6, 2026  
**Maintainer:** Digital Infrastructure Team
