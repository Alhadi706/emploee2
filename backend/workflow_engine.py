"""
Workflow Automation Engine
Created: March 6, 2026
Purpose: Manage institutional processes and task approvals for infrastructure operations
"""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Callable
import uuid
import json


class WorkflowEngine:
    """
    Workflow automation engine for managing institutional processes
    
    Features:
    - Multi-stage workflow execution
    - Task assignment and tracking
    - Auto-escalation for overdue tasks
    - RBAC integration for role-based assignment
    - Event-driven workflow triggers
    - Performance metrics and analytics
    """
    
    def __init__(self, db_pool):
        self.db_pool = db_pool
        self.event_listeners = {}
        self.workflow_hooks = {}  # Custom hooks for workflow events
        
    # ============================================================================
    # WORKFLOW INSTANCE MANAGEMENT
    # ============================================================================
    
    async def start_workflow(
        self,
        tenant_id: str,
        template_code: str,
        entity_type: str,
        entity_id: str,
        started_by: str,
        priority: str = "medium",
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Start a new workflow instance from template
        
        Args:
            tenant_id: Tenant identifier
            template_code: Template code (e.g., 'citizen_incident_workflow')
            entity_type: Type of entity (incident, project, maintenance)
            entity_id: ID of the entity this workflow manages
            started_by: User who started workflow
            priority: Workflow priority (low, medium, high, critical)
            metadata: Additional workflow metadata
            
        Returns:
            Dict with workflow_id and initial state
        """
        
        async with self.db_pool.acquire() as conn:
            # Use SQL function to start workflow
            workflow_id = await conn.fetchval("""
                SELECT start_workflow_instance($1, $2, $3, $4, $5, $6)
            """, tenant_id, template_code, entity_type, entity_id, started_by, priority)
            
            # Get template info
            template = await conn.fetchrow("""
                SELECT template_id, template_name, estimated_duration_hours
                FROM workflow_templates
                WHERE tenant_id = $1 AND template_code = $2
            """, tenant_id, template_code)
            
            # Calculate due date
            if template["estimated_duration_hours"]:
                due_date = datetime.now() + timedelta(hours=template["estimated_duration_hours"])
                await conn.execute("""
                    UPDATE workflow_instances
                    SET due_date = $1, metadata = $2
                    WHERE workflow_id = $3
                """, due_date, json.dumps(metadata or {}), workflow_id)
            
            # Create initial tasks for first stage
            await self._create_stage_tasks(workflow_id, tenant_id)
            
            # Trigger workflow_started event
            await self._trigger_event("workflow_started", {
                "workflow_id": workflow_id,
                "tenant_id": tenant_id,
                "template_code": template_code,
                "entity_type": entity_type,
                "entity_id": entity_id,
                "started_by": started_by
            })
            
            # Get workflow details
            workflow = await self.get_workflow(workflow_id)
            
            return workflow
    
    async def get_workflow(self, workflow_id: str) -> Dict[str, Any]:
        """Get workflow instance details"""
        
        async with self.db_pool.acquire() as conn:
            workflow = await conn.fetchrow("""
                SELECT 
                    wi.*,
                    wt.template_name,
                    wt.template_code,
                    ws.stage_name as current_stage_name,
                    ws.stage_code as current_stage_code
                FROM workflow_instances wi
                JOIN workflow_templates wt ON wi.template_id = wt.template_id
                LEFT JOIN workflow_stages ws ON wi.current_stage_id = ws.stage_id
                WHERE wi.workflow_id = $1
            """, workflow_id)
            
            if not workflow:
                raise ValueError(f"Workflow {workflow_id} not found")
            
            # Get tasks
            tasks = await conn.fetch("""
                SELECT * FROM workflow_tasks
                WHERE workflow_id = $1
                ORDER BY created_at DESC
            """, workflow_id)
            
            result = dict(workflow)
            result["tasks"] = [dict(task) for task in tasks]
            result["metadata"] = json.loads(result["metadata"]) if result["metadata"] else {}
            
            return result
    
    async def advance_workflow(
        self,
        workflow_id: str,
        completed_by: str
    ) -> Dict[str, Any]:
        """
        Advance workflow to next stage
        
        Args:
            workflow_id: Workflow identifier
            completed_by: User completing current stage
            
        Returns:
            Updated workflow state
        """
        
        async with self.db_pool.acquire() as conn:
            # Get current workflow state
            workflow = await conn.fetchrow("""
                SELECT tenant_id, current_stage_sequence, template_id, status
                FROM workflow_instances
                WHERE workflow_id = $1
            """, workflow_id)
            
            if not workflow:
                raise ValueError(f"Workflow {workflow_id} not found")
            
            if workflow["status"] not in ["pending", "in_progress"]:
                raise ValueError(f"Cannot advance workflow in status: {workflow['status']}")
            
            # Use SQL function to advance
            success = await conn.fetchval("""
                SELECT advance_workflow_stage($1, $2)
            """, workflow_id, completed_by)
            
            if not success:
                raise RuntimeError("Failed to advance workflow")
            
            # Get updated workflow
            updated_workflow = await self.get_workflow(workflow_id)
            
            # If workflow still in progress, create tasks for new stage
            if updated_workflow["status"] == "in_progress":
                await self._create_stage_tasks(workflow_id, workflow["tenant_id"])
                
                # Trigger stage_entered event
                await self._trigger_event("workflow_stage_entered", {
                    "workflow_id": workflow_id,
                    "tenant_id": workflow["tenant_id"],
                    "stage_sequence": updated_workflow["current_stage_sequence"],
                    "stage_name": updated_workflow["current_stage_name"],
                    "completed_by": completed_by
                })
            else:
                # Workflow completed
                await self._trigger_event("workflow_completed", {
                    "workflow_id": workflow_id,
                    "tenant_id": workflow["tenant_id"],
                    "completed_by": completed_by,
                    "entity_type": updated_workflow["entity_type"],
                    "entity_id": updated_workflow["entity_id"]
                })
            
            return updated_workflow
    
    async def cancel_workflow(
        self,
        workflow_id: str,
        cancelled_by: str,
        reason: str
    ) -> bool:
        """Cancel an active workflow"""
        
        async with self.db_pool.acquire() as conn:
            # Get workflow info
            workflow = await conn.fetchrow("""
                SELECT tenant_id, status FROM workflow_instances
                WHERE workflow_id = $1
            """, workflow_id)
            
            if not workflow:
                raise ValueError(f"Workflow {workflow_id} not found")
            
            if workflow["status"] not in ["pending", "in_progress"]:
                raise ValueError(f"Cannot cancel workflow in status: {workflow['status']}")
            
            # Update workflow
            await conn.execute("""
                UPDATE workflow_instances
                SET 
                    status = 'cancelled',
                    cancelled_at = $1,
                    cancelled_by = $2,
                    cancellation_reason = $3,
                    updated_at = $1
                WHERE workflow_id = $4
            """, datetime.now(), cancelled_by, reason, workflow_id)
            
            # Cancel all pending tasks
            await conn.execute("""
                UPDATE workflow_tasks
                SET status = 'cancelled', updated_at = $1
                WHERE workflow_id = $2 AND status IN ('pending', 'assigned', 'in_progress')
            """, datetime.now(), workflow_id)
            
            # Record history
            await conn.execute("""
                INSERT INTO workflow_history (
                    history_id, tenant_id, workflow_id, action_type,
                    action_by, old_status, new_status, description, created_at
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            """, f"wh_{uuid.uuid4().hex[:12]}", workflow["tenant_id"],
                 workflow_id, "workflow_cancelled", cancelled_by,
                 workflow["status"], "cancelled", reason, datetime.now())
            
            # Trigger event
            await self._trigger_event("workflow_cancelled", {
                "workflow_id": workflow_id,
                "tenant_id": workflow["tenant_id"],
                "cancelled_by": cancelled_by,
                "reason": reason
            })
            
            return True
    
    # ============================================================================
    # TASK MANAGEMENT
    # ============================================================================
    
    async def _create_stage_tasks(
        self,
        workflow_id: str,
        tenant_id: str
    ) -> List[str]:
        """Create tasks for current stage"""
        
        async with self.db_pool.acquire() as conn:
            # Get current stage
            stage = await conn.fetchrow("""
                SELECT ws.*, wi.entity_id, wi.entity_type
                FROM workflow_instances wi
                JOIN workflow_stages ws ON wi.current_stage_id = ws.stage_id
                WHERE wi.workflow_id = $1
            """, workflow_id)
            
            if not stage:
                return []
            
            # Create task for stage
            task_id = f"task_{uuid.uuid4().hex[:12]}"
            
            # Calculate due date based on stage max_duration
            due_date = None
            if stage["max_duration_hours"]:
                due_date = datetime.now() + timedelta(hours=stage["max_duration_hours"])
            
            await conn.execute("""
                INSERT INTO workflow_tasks (
                    task_id, tenant_id, workflow_id, stage_id,
                    task_name, task_type, description, assigned_role,
                    status, priority, due_date, requires_attachment,
                    created_at
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13)
            """, task_id, tenant_id, workflow_id, stage["stage_id"],
                 stage["stage_name"],
                 "approval" if stage["requires_approval"] else "action",
                 stage["description"],
                 stage["responsible_role"],
                 "pending",
                 "medium",
                 due_date,
                 False,
                 datetime.now())
            
            # Trigger task_created event
            await self._trigger_event("workflow_task_created", {
                "task_id": task_id,
                "workflow_id": workflow_id,
                "tenant_id": tenant_id,
                "stage_name": stage["stage_name"],
                "assigned_role": stage["responsible_role"]
            })
            
            return [task_id]
    
    async def get_task(self, task_id: str) -> Dict[str, Any]:
        """Get task details"""
        
        async with self.db_pool.acquire() as conn:
            task = await conn.fetchrow("""
                SELECT 
                    wt.*,
                    wi.entity_type,
                    wi.entity_id,
                    tmpl.template_name as workflow_name,
                    ws.stage_name
                FROM workflow_tasks wt
                JOIN workflow_instances wi ON wt.workflow_id = wi.workflow_id
                JOIN workflow_templates tmpl ON wi.template_id = tmpl.template_id
                JOIN workflow_stages ws ON wt.stage_id = ws.stage_id
                WHERE wt.task_id = $1
            """, task_id)
            
            if not task:
                raise ValueError(f"Task {task_id} not found")
            
            result = dict(task)
            result["form_data"] = json.loads(result["form_data"]) if result["form_data"] else {}
            result["attachments"] = json.loads(result["attachments"]) if result["attachments"] else []
            result["metadata"] = json.loads(result["metadata"]) if result["metadata"] else {}
            
            return result
    
    async def assign_task(
        self,
        task_id: str,
        assigned_user_id: str,
        assigned_by: str
    ) -> bool:
        """Assign task to specific user"""
        
        async with self.db_pool.acquire() as conn:
            # Get task info
            task = await conn.fetchrow("""
                SELECT tenant_id, workflow_id, status
                FROM workflow_tasks
                WHERE task_id = $1
            """, task_id)
            
            if not task:
                raise ValueError(f"Task {task_id} not found")
            
            if task["status"] not in ["pending", "assigned"]:
                raise ValueError(f"Cannot assign task in status: {task['status']}")
            
            # Update task
            await conn.execute("""
                UPDATE workflow_tasks
                SET 
                    assigned_user_id = $1,
                    status = 'assigned',
                    updated_at = $2
                WHERE task_id = $3
            """, assigned_user_id, datetime.now(), task_id)
            
            # Record history
            await conn.execute("""
                INSERT INTO workflow_history (
                    history_id, tenant_id, workflow_id, task_id,
                    action_type, action_by, new_status, description, created_at
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            """, f"wh_{uuid.uuid4().hex[:12]}", task["tenant_id"],
                 task["workflow_id"], task_id, "task_assigned",
                 assigned_by, "assigned",
                 f"Task assigned to user {assigned_user_id}",
                 datetime.now())
            
            # Trigger event
            await self._trigger_event("workflow_task_assigned", {
                "task_id": task_id,
                "workflow_id": task["workflow_id"],
                "tenant_id": task["tenant_id"],
                "assigned_user_id": assigned_user_id,
                "assigned_by": assigned_by
            })
            
            return True
    
    async def complete_task(
        self,
        task_id: str,
        completed_by: str,
        result: str,
        decision_notes: Optional[str] = None,
        form_data: Optional[Dict[str, Any]] = None,
        attachments: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """
        Complete a workflow task
        
        Args:
            task_id: Task identifier
            completed_by: User completing task
            result: Task result ('approved', 'rejected', 'completed', 'escalated')
            decision_notes: Optional notes from task executor
            form_data: Custom form data collected
            attachments: List of attachment metadata
            
        Returns:
            Updated workflow state
        """
        
        async with self.db_pool.acquire() as conn:
            # Get task info
            task = await conn.fetchrow("""
                SELECT wt.*, wi.template_id, ws.auto_advance
                FROM workflow_tasks wt
                JOIN workflow_instances wi ON wt.workflow_id = wi.workflow_id
                JOIN workflow_stages ws ON wt.stage_id = ws.stage_id
                WHERE wt.task_id = $1
            """, task_id)
            
            if not task:
                raise ValueError(f"Task {task_id} not found")
            
            if task["status"] == "completed":
                raise ValueError("Task already completed")
            
            # Update task with form data and attachments
            if form_data:
                await conn.execute("""
                    UPDATE workflow_tasks SET form_data = $1 WHERE task_id = $2
                """, json.dumps(form_data), task_id)
            
            if attachments:
                await conn.execute("""
                    UPDATE workflow_tasks SET attachments = $1 WHERE task_id = $2
                """, json.dumps(attachments), task_id)
            
            # Use SQL function to complete task (handles auto-advance)
            success = await conn.fetchval("""
                SELECT complete_workflow_task($1, $2, $3, $4)
            """, task_id, completed_by, result, decision_notes)
            
            if not success:
                raise RuntimeError("Failed to complete task")
            
            # Trigger event
            await self._trigger_event("workflow_task_completed", {
                "task_id": task_id,
                "workflow_id": task["workflow_id"],
                "tenant_id": task["tenant_id"],
                "completed_by": completed_by,
                "result": result
            })
            
            # Get updated workflow
            workflow = await self.get_workflow(task["workflow_id"])
            
            return workflow
    
    async def get_user_tasks(
        self,
        user_id: Optional[str] = None,
        role: Optional[str] = None,
        tenant_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get tasks for user or role"""
        
        async with self.db_pool.acquire() as conn:
            query_parts = ["SELECT * FROM v_user_task_queue WHERE 1=1"]
            params = []
            param_count = 0
            
            if tenant_id:
                param_count += 1
                query_parts.append(f"AND tenant_id = ${param_count}")
                params.append(tenant_id)
            
            if user_id:
                param_count += 1
                query_parts.append(f"AND assigned_user_id = ${param_count}")
                params.append(user_id)
            
            if role:
                param_count += 1
                query_parts.append(f"AND assigned_role = ${param_count}")
                params.append(role)
            
            if status:
                param_count += 1
                query_parts.append(f"AND status = ${param_count}")
                params.append(status)
            
            param_count += 1
            query_parts.append(f"LIMIT ${param_count}")
            params.append(limit)
            
            query = " ".join(query_parts)
            tasks = await conn.fetch(query, *params)
            
            return [dict(task) for task in tasks]
    
    # ============================================================================
    # ESCALATION MANAGEMENT
    # ============================================================================
    
    async def check_overdue_tasks(self) -> int:
        """Check for overdue tasks and create escalations"""
        
        async with self.db_pool.acquire() as conn:
            # Use SQL function
            escalation_count = await conn.fetchval("""
                SELECT check_overdue_workflows()
            """)
            
            if escalation_count > 0:
                # Get created escalations
                escalations = await conn.fetch("""
                    SELECT * FROM workflow_escalations
                    WHERE status = 'pending'
                      AND created_at > CURRENT_TIMESTAMP - INTERVAL '1 minute'
                    ORDER BY created_at DESC
                    LIMIT $1
                """, escalation_count)
                
                # Trigger escalation events
                for escalation in escalations:
                    await self._trigger_event("workflow_task_escalated", {
                        "escalation_id": escalation["escalation_id"],
                        "task_id": escalation["task_id"],
                        "workflow_id": escalation["workflow_id"],
                        "tenant_id": escalation["tenant_id"],
                        "escalated_to_role": escalation["escalated_to_role"],
                        "overdue_by_hours": escalation["overdue_by_hours"]
                    })
            
            return escalation_count
    
    async def resolve_escalation(
        self,
        escalation_id: str,
        resolved_by: str,
        resolution_notes: str
    ) -> bool:
        """Resolve an escalation"""
        
        async with self.db_pool.acquire() as conn:
            # Get escalation info
            escalation = await conn.fetchrow("""
                SELECT tenant_id, workflow_id, task_id
                FROM workflow_escalations
                WHERE escalation_id = $1
            """, escalation_id)
            
            if not escalation:
                raise ValueError(f"Escalation {escalation_id} not found")
            
            # Update escalation
            await conn.execute("""
                UPDATE workflow_escalations
                SET 
                    status = 'resolved',
                    resolved_at = $1,
                    resolved_by = $2,
                    resolution_notes = $3
                WHERE escalation_id = $4
            """, datetime.now(), resolved_by, resolution_notes, escalation_id)
            
            # Trigger event
            await self._trigger_event("workflow_escalation_resolved", {
                "escalation_id": escalation_id,
                "workflow_id": escalation["workflow_id"],
                "tenant_id": escalation["tenant_id"],
                "resolved_by": resolved_by
            })
            
            return True
    
    # ============================================================================
    # ANALYTICS AND REPORTING
    # ============================================================================
    
    async def get_workflow_statistics(
        self,
        tenant_id: str,
        days_back: int = 30
    ) -> Dict[str, Any]:
        """Get workflow performance statistics"""
        
        since_date = datetime.now() - timedelta(days=days_back)
        
        async with self.db_pool.acquire() as conn:
            # Overall statistics
            overall_stats = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_workflows,
                    COUNT(*) FILTER (WHERE status = 'completed') as completed,
                    COUNT(*) FILTER (WHERE status = 'in_progress') as in_progress,
                    COUNT(*) FILTER (WHERE status = 'cancelled') as cancelled,
                    COUNT(*) FILTER (WHERE is_overdue = true) as overdue,
                    AVG(progress_percentage) as avg_progress
                FROM workflow_instances
                WHERE tenant_id = $1 AND created_at > $2
            """, tenant_id, since_date)
            
            # Template performance
            template_stats = await conn.fetch("""
                SELECT * FROM v_workflow_performance
                WHERE tenant_id = $1
                ORDER BY total_workflows DESC
            """, tenant_id)
            
            # Task statistics
            task_stats = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_tasks,
                    COUNT(*) FILTER (WHERE status = 'completed') as completed_tasks,
                    COUNT(*) FILTER (WHERE status IN ('pending', 'assigned')) as pending_tasks,
                    COUNT(*) FILTER (WHERE is_overdue = true) as overdue_tasks,
                    AVG(EXTRACT(EPOCH FROM (completed_at - created_at))/3600) FILTER (WHERE status = 'completed') as avg_completion_hours
                FROM workflow_tasks wt
                JOIN workflow_instances wi ON wt.workflow_id = wi.workflow_id
                WHERE wi.tenant_id = $1 AND wt.created_at > $2
            """, tenant_id, since_date)
            
            # Escalation statistics
            escalation_stats = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_escalations,
                    COUNT(*) FILTER (WHERE status = 'resolved') as resolved_escalations,
                    COUNT(*) FILTER (WHERE status = 'pending') as pending_escalations,
                    AVG(overdue_by_hours) as avg_overdue_hours
                FROM workflow_escalations
                WHERE tenant_id = $1 AND created_at > $2
            """, tenant_id, since_date)
        
        return {
            "period_days": days_back,
            "overall": dict(overall_stats) if overall_stats else {},
            "by_template": [dict(t) for t in template_stats],
            "tasks": dict(task_stats) if task_stats else {},
            "escalations": dict(escalation_stats) if escalation_stats else {}
        }
    
    async def get_active_workflows(
        self,
        tenant_id: str,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get all active workflows"""
        
        async with self.db_pool.acquire() as conn:
            workflows = await conn.fetch("""
                SELECT * FROM v_active_workflows
                WHERE tenant_id = $1
                ORDER BY priority DESC, started_at DESC
                LIMIT $2
            """, tenant_id, limit)
            
            return [dict(w) for w in workflows]
    
    # ============================================================================
    # EVENT SYSTEM
    # ============================================================================
    
    def register_event_listener(
        self,
        event_type: str,
        callback: Callable
    ):
        """Register callback for workflow events"""
        
        if event_type not in self.event_listeners:
            self.event_listeners[event_type] = []
        
        self.event_listeners[event_type].append(callback)
    
    async def _trigger_event(self, event_type: str, event_data: Dict[str, Any]):
        """Trigger workflow event"""
        
        if event_type in self.event_listeners:
            for callback in self.event_listeners[event_type]:
                try:
                    if asyncio.iscoroutinefunction(callback):
                        await callback(event_data)
                    else:
                        callback(event_data)
                except Exception as e:
                    print(f"Error in workflow event listener for {event_type}: {e}")
    
    # ============================================================================
    # INTEGRATION HOOKS
    # ============================================================================
    
    async def integrate_with_event_bus(self, event_bus):
        """Integrate workflow engine with event bus"""
        
        # Subscribe to external events that trigger workflows
        @event_bus.subscribe("citizen_report_created")
        async def on_citizen_report_created(event_data):
            """Auto-start citizen incident workflow"""
            try:
                await self.start_workflow(
                    tenant_id=event_data.get("tenant_id"),
                    template_code="citizen_incident_workflow",
                    entity_type="incident",
                    entity_id=event_data.get("incident_id"),
                    started_by="system",
                    priority=event_data.get("priority", "medium"),
                    metadata=event_data
                )
            except Exception as e:
                print(f"Failed to start citizen incident workflow: {e}")
        
        @event_bus.subscribe("maintenance_scheduled")
        async def on_maintenance_scheduled(event_data):
            """Auto-start maintenance workflow"""
            try:
                await self.start_workflow(
                    tenant_id=event_data.get("tenant_id"),
                    template_code="maintenance_workflow",
                    entity_type="maintenance",
                    entity_id=event_data.get("maintenance_id"),
                    started_by=event_data.get("scheduled_by", "system"),
                    priority="medium",
                    metadata=event_data
                )
            except Exception as e:
                print(f"Failed to start maintenance workflow: {e}")
        
        # Publish workflow events to event bus
        self.register_event_listener("workflow_completed", 
            lambda data: event_bus.publish("workflow_completed", data))
        
        self.register_event_listener("workflow_task_escalated",
            lambda data: event_bus.publish("task_escalated", data))
    
    async def start_background_tasks(self):
        """Start background monitoring tasks"""
        
        async def check_overdue_task():
            """Background task to check for overdue tasks"""
            while True:
                try:
                    await asyncio.sleep(3600)  # Run every hour
                    escalation_count = await self.check_overdue_tasks()
                    if escalation_count > 0:
                        print(f"  🔔 Created {escalation_count} workflow escalations")
                except Exception as e:
                    print(f"  ⚠️ Overdue check task error: {e}")
        
        asyncio.create_task(check_overdue_task())
        print("  ✓ Workflow background monitoring started")


# ============================================================================
# GLOBAL INSTANCE
# ============================================================================

_workflow_engine_instance = None


def initialize_workflow_engine(db_pool) -> WorkflowEngine:
    """Initialize global workflow engine instance"""
    global _workflow_engine_instance
    _workflow_engine_instance = WorkflowEngine(db_pool)
    return _workflow_engine_instance


def get_workflow_engine() -> WorkflowEngine:
    """Get global workflow engine instance"""
    if _workflow_engine_instance is None:
        raise RuntimeError("Workflow engine not initialized. Call initialize_workflow_engine() first.")
    return _workflow_engine_instance
