"""
Workflow Router - REST API for Workflow Automation Engine
Created: March 6, 2026
Purpose: Expose workflow management and task execution endpoints
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

from workflow_engine import get_workflow_engine


router = APIRouter(
    prefix="/api/v1/workflows",
    tags=["workflows", "automation"]
)


# ============================================================================
# REQUEST/RESPONSE MODELS
# ============================================================================

class StartWorkflowRequest(BaseModel):
    tenant_id: str = Field(..., description="Tenant identifier")
    template_code: str = Field(..., description="Workflow template code")
    entity_type: str = Field(..., description="Entity type (incident, project, maintenance)")
    entity_id: str = Field(..., description="Entity ID this workflow manages")
    started_by: str = Field(..., description="User starting workflow")
    priority: str = Field("medium", description="Workflow priority: low, medium, high, critical")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")


class CompleteTaskRequest(BaseModel):
    completed_by: str = Field(..., description="User completing task")
    result: str = Field(..., description="Task result: approved, rejected, completed, escalated")
    decision_notes: Optional[str] = Field(None, description="Notes from task executor")
    form_data: Optional[Dict[str, Any]] = Field(None, description="Custom form data")
    attachments: Optional[List[Dict[str, str]]] = Field(None, description="Attachment metadata")


class AssignTaskRequest(BaseModel):
    assigned_user_id: str = Field(..., description="User to assign task to")
    assigned_by: str = Field(..., description="User performing assignment")


class CancelWorkflowRequest(BaseModel):
    cancelled_by: str = Field(..., description="User cancelling workflow")
    reason: str = Field(..., description="Cancellation reason")


class ResolveEscalationRequest(BaseModel):
    resolved_by: str = Field(..., description="User resolving escalation")
    resolution_notes: str = Field(..., description="Resolution notes")


class WorkflowResponse(BaseModel):
    workflow_id: str
    tenant_id: str
    template_name: str
    template_code: str
    entity_type: str
    entity_id: str
    status: str
    current_stage_name: Optional[str]
    current_stage_sequence: int
    progress_percentage: int
    priority: str
    started_by: str
    started_at: datetime
    completed_at: Optional[datetime]
    due_date: Optional[datetime]
    is_overdue: bool
    tasks: List[Dict[str, Any]]


class TaskResponse(BaseModel):
    task_id: str
    tenant_id: str
    workflow_id: str
    stage_name: str
    task_name: str
    task_type: str
    description: Optional[str]
    assigned_role: Optional[str]
    assigned_user_id: Optional[str]
    status: str
    priority: str
    result: Optional[str]
    completed_by: Optional[str]
    completed_at: Optional[datetime]
    due_date: Optional[datetime]
    is_overdue: bool


# ============================================================================
# WORKFLOW ENDPOINTS
# ============================================================================

@router.post("/start", response_model=Dict[str, Any])
async def start_workflow(request: StartWorkflowRequest):
    """
    Start a new workflow instance from template
    
    Automatically creates first stage tasks and begins workflow execution.
    
    **Template Codes:**
    - `citizen_incident_workflow` - Citizen report processing
    - `infrastructure_repair_workflow` - Infrastructure repair management
    - `maintenance_workflow` - Preventive maintenance
    - `project_approval_workflow` - Project approval process
    """
    
    engine = get_workflow_engine()
    
    try:
        workflow = await engine.start_workflow(
            tenant_id=request.tenant_id,
            template_code=request.template_code,
            entity_type=request.entity_type,
            entity_id=request.entity_id,
            started_by=request.started_by,
            priority=request.priority,
            metadata=request.metadata
        )
        
        return {
            "status": "started",
            "workflow": workflow
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start workflow: {str(e)}")


@router.get("/{workflow_id}", response_model=Dict[str, Any])
async def get_workflow(workflow_id: str):
    """
    Get workflow instance details
    
    Returns complete workflow state including:
    - Current stage
    - Progress percentage
    - All tasks (pending, completed, cancelled)
    - Workflow metadata
    """
    
    engine = get_workflow_engine()
    
    try:
        workflow = await engine.get_workflow(workflow_id)
        return workflow
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get workflow: {str(e)}")


@router.post("/{workflow_id}/advance", response_model=Dict[str, Any])
async def advance_workflow(
    workflow_id: str,
    completed_by: str = Query(..., description="User completing current stage")
):
    """
    Advance workflow to next stage
    
    Moves workflow to the next stage in sequence. If all stages complete,
    workflow status changes to 'completed'.
    
    Automatically creates tasks for the new stage.
    """
    
    engine = get_workflow_engine()
    
    try:
        workflow = await engine.advance_workflow(workflow_id, completed_by)
        
        return {
            "status": "advanced",
            "workflow": workflow
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to advance workflow: {str(e)}")


@router.post("/{workflow_id}/cancel", response_model=Dict[str, str])
async def cancel_workflow(workflow_id: str, request: CancelWorkflowRequest):
    """
    Cancel an active workflow
    
    Cancels workflow and all pending tasks. Cannot be reversed.
    """
    
    engine = get_workflow_engine()
    
    try:
        success = await engine.cancel_workflow(
            workflow_id=workflow_id,
            cancelled_by=request.cancelled_by,
            reason=request.reason
        )
        
        return {
            "status": "cancelled",
            "workflow_id": workflow_id
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to cancel workflow: {str(e)}")


@router.get("/active", response_model=List[Dict[str, Any]])
async def get_active_workflows(
    tenant_id: str = Query(..., description="Tenant ID"),
    limit: int = Query(50, ge=1, le=200, description="Max results")
):
    """
    Get all active workflows for tenant
    
    Returns workflows that are 'pending' or 'in_progress'.
    Ordered by priority (descending) and start date (recent first).
    """
    
    engine = get_workflow_engine()
    
    try:
        workflows = await engine.get_active_workflows(tenant_id, limit)
        return workflows
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get active workflows: {str(e)}")


# ============================================================================
# TASK ENDPOINTS
# ============================================================================

@router.get("/tasks", response_model=List[Dict[str, Any]])
async def get_tasks(
    tenant_id: Optional[str] = Query(None, description="Tenant ID"),
    user_id: Optional[str] = Query(None, description="Assigned user ID"),
    role: Optional[str] = Query(None, description="Assigned role"),
    status: Optional[str] = Query(None, description="Task status"),
    limit: int = Query(50, ge=1, le=200, description="Max results")
):
    """
    Get task queue
    
    Retrieve tasks based on filters:
    - **user_id**: Tasks assigned to specific user
    - **role**: Tasks assigned to role (RBAC)
    - **status**: Filter by status (pending, assigned, in_progress, completed)
    - **tenant_id**: Tenant isolation
    
    Returns tasks ordered by priority and due date.
    """
    
    engine = get_workflow_engine()
    
    try:
        tasks = await engine.get_user_tasks(
            user_id=user_id,
            role=role,
            tenant_id=tenant_id,
            status=status,
            limit=limit
        )
        
        return tasks
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get tasks: {str(e)}")


@router.get("/tasks/{task_id}", response_model=Dict[str, Any])
async def get_task(task_id: str):
    """
    Get task details
    
    Returns complete task information including:
    - Task metadata
    - Workflow context
    - Assignment details
    - Form data
    - Attachments
    """
    
    engine = get_workflow_engine()
    
    try:
        task = await engine.get_task(task_id)
        return task
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get task: {str(e)}")


@router.post("/tasks/{task_id}/assign", response_model=Dict[str, str])
async def assign_task(task_id: str, request: AssignTaskRequest):
    """
    Assign task to specific user
    
    Updates task status to 'assigned' and sets assigned_user_id.
    """
    
    engine = get_workflow_engine()
    
    try:
        success = await engine.assign_task(
            task_id=task_id,
            assigned_user_id=request.assigned_user_id,
            assigned_by=request.assigned_by
        )
        
        return {
            "status": "assigned",
            "task_id": task_id,
            "assigned_user_id": request.assigned_user_id
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to assign task: {str(e)}")


@router.post("/tasks/{task_id}/complete", response_model=Dict[str, Any])
async def complete_task(task_id: str, request: CompleteTaskRequest):
    """
    Complete a workflow task
    
    Marks task as completed and may auto-advance workflow if stage allows.
    
    **Result Values:**
    - `approved` - Task approved
    - `rejected` - Task rejected
    - `completed` - Task action completed
    - `escalated` - Task escalated to higher authority
    
    **Auto-Advance:**
    If stage has `auto_advance=true` and all tasks in stage are complete,
    workflow automatically advances to next stage.
    """
    
    engine = get_workflow_engine()
    
    try:
        workflow = await engine.complete_task(
            task_id=task_id,
            completed_by=request.completed_by,
            result=request.result,
            decision_notes=request.decision_notes,
            form_data=request.form_data,
            attachments=request.attachments
        )
        
        return {
            "status": "completed",
            "task_id": task_id,
            "workflow": workflow
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to complete task: {str(e)}")


# ============================================================================
# ESCALATION ENDPOINTS
# ============================================================================

@router.get("/escalations", response_model=List[Dict[str, Any]])
async def get_escalations(
    tenant_id: str = Query(..., description="Tenant ID"),
    status: str = Query("pending", description="Escalation status"),
    limit: int = Query(50, ge=1, le=200)
):
    """
    Get workflow escalations
    
    Returns escalations for overdue tasks.
    """
    
    engine = get_workflow_engine()
    
    try:
        async with engine.db_pool.acquire() as conn:
            escalations = await conn.fetch("""
                SELECT 
                    e.*,
                    wt.task_name,
                    wi.entity_type,
                    wi.entity_id
                FROM workflow_escalations e
                JOIN workflow_tasks wt ON e.task_id = wt.task_id
                JOIN workflow_instances wi ON e.workflow_id = wi.workflow_id
                WHERE e.tenant_id = $1 AND e.status = $2
                ORDER BY e.created_at DESC
                LIMIT $3
            """, tenant_id, status, limit)
            
            return [dict(esc) for esc in escalations]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get escalations: {str(e)}")


@router.post("/escalations/{escalation_id}/resolve", response_model=Dict[str, str])
async def resolve_escalation(escalation_id: str, request: ResolveEscalationRequest):
    """
    Resolve an escalation
    
    Marks escalation as resolved. Does not automatically complete the task -
    task still needs to be completed separately.
    """
    
    engine = get_workflow_engine()
    
    try:
        success = await engine.resolve_escalation(
            escalation_id=escalation_id,
            resolved_by=request.resolved_by,
            resolution_notes=request.resolution_notes
        )
        
        return {
            "status": "resolved",
            "escalation_id": escalation_id
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to resolve escalation: {str(e)}")


@router.post("/check-overdue", response_model=Dict[str, int])
async def check_overdue_tasks():
    """
    Manually trigger overdue task check
    
    Checks all active tasks for overdue status and creates escalations.
    This runs automatically every hour in background.
    """
    
    engine = get_workflow_engine()
    
    try:
        escalation_count = await engine.check_overdue_tasks()
        
        return {
            "escalations_created": escalation_count
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to check overdue tasks: {str(e)}")


# ============================================================================
# ANALYTICS ENDPOINTS
# ============================================================================

@router.get("/statistics", response_model=Dict[str, Any])
async def get_workflow_statistics(
    tenant_id: str = Query(..., description="Tenant ID"),
    days_back: int = Query(30, ge=1, le=365, description="Days to analyze")
):
    """
    Get workflow performance statistics
    
    Returns comprehensive analytics:
    - Overall workflow completion rates
    - Performance by template
    - Task completion metrics
    - Escalation statistics
    """
    
    engine = get_workflow_engine()
    
    try:
        stats = await engine.get_workflow_statistics(tenant_id, days_back)
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get statistics: {str(e)}")


@router.get("/history/{workflow_id}", response_model=List[Dict[str, Any]])
async def get_workflow_history(
    workflow_id: str,
    limit: int = Query(100, ge=1, le=500)
):
    """
    Get workflow history
    
    Returns complete audit trail of workflow actions.
    """
    
    engine = get_workflow_engine()
    
    try:
        async with engine.db_pool.acquire() as conn:
            history = await conn.fetch("""
                SELECT 
                    wh.*,
                    u.username as action_by_username
                FROM workflow_history wh
                LEFT JOIN users u ON wh.action_by = u.user_id
                WHERE wh.workflow_id = $1
                ORDER BY wh.created_at DESC
                LIMIT $2
            """, workflow_id, limit)
            
            return [dict(h) for h in history]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get history: {str(e)}")


# ============================================================================
# TEMPLATE MANAGEMENT ENDPOINTS
# ============================================================================

@router.get("/templates", response_model=List[Dict[str, Any]])
async def get_workflow_templates(
    tenant_id: str = Query(..., description="Tenant ID"),
    entity_type: Optional[str] = Query(None, description="Filter by entity type")
):
    """
    Get available workflow templates
    
    Returns list of workflow templates that can be started.
    """
    
    engine = get_workflow_engine()
    
    try:
        async with engine.db_pool.acquire() as conn:
            if entity_type:
                templates = await conn.fetch("""
                    SELECT 
                        template_id, template_name, template_code, entity_type,
                        description, estimated_duration_hours, auto_start_on_event,
                        requires_approval
                    FROM workflow_templates
                    WHERE tenant_id = $1 AND entity_type = $2 AND is_active = true
                    ORDER BY template_name
                """, tenant_id, entity_type)
            else:
                templates = await conn.fetch("""
                    SELECT 
                        template_id, template_name, template_code, entity_type,
                        description, estimated_duration_hours, auto_start_on_event,
                        requires_approval
                    FROM workflow_templates
                    WHERE tenant_id = $1 AND is_active = true
                    ORDER BY template_name
                """, tenant_id)
            
            return [dict(t) for t in templates]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get templates: {str(e)}")


@router.get("/templates/{template_code}/stages", response_model=List[Dict[str, Any]])
async def get_template_stages(template_code: str, tenant_id: str = Query(...)):
    """
    Get stages for a workflow template
    
    Returns ordered list of stages with role assignments.
    """
    
    engine = get_workflow_engine()
    
    try:
        async with engine.db_pool.acquire() as conn:
            # Get template ID
            template = await conn.fetchrow("""
                SELECT template_id FROM workflow_templates
                WHERE tenant_id = $1 AND template_code = $2
            """, tenant_id, template_code)
            
            if not template:
                raise ValueError(f"Template {template_code} not found")
            
            # Get stages
            stages = await conn.fetch("""
                SELECT 
                    stage_id, stage_name, stage_code, description,
                    responsible_role, sequence_order, requires_approval,
                    auto_advance, max_duration_hours, escalation_role
                FROM workflow_stages
                WHERE template_id = $1
                ORDER BY sequence_order
            """, template["template_id"])
            
            return [dict(s) for s in stages]
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get template stages: {str(e)}")


# ============================================================================
# HEALTH CHECK
# ============================================================================

@router.get("/health")
async def health_check():
    """Workflow engine health check"""
    
    try:
        engine = get_workflow_engine()
        
        # Quick database check
        async with engine.db_pool.acquire() as conn:
            count = await conn.fetchval("SELECT COUNT(*) FROM workflow_templates")
        
        return {
            "status": "healthy",
            "engine_initialized": True,
            "templates_available": count
        }
    except RuntimeError:
        return {
            "status": "unhealthy",
            "engine_initialized": False,
            "error": "Workflow engine not initialized"
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }
