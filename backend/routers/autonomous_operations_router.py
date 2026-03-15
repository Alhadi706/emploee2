"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
AUTONOMOUS OPERATIONS ROUTER - Phase 29
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose:
    REST API for autonomous operations that automatically trigger
    operational actions based on analytics, alerts, and AI recommendations.

Endpoints:
    GET  /api/v1/autonomous/rules          - List autonomous rules
    POST /api/v1/autonomous/rules          - Create new rule
    GET  /api/v1/autonomous/rules/{rule_id} - Get rule details
    PUT  /api/v1/autonomous/rules/{rule_id}/status - Update rule status
    POST /api/v1/autonomous/execute        - Manually trigger rule execution
    GET  /api/v1/autonomous/logs           - Get execution logs
    GET  /api/v1/autonomous/actions        - List actions (pending/executed)
    POST /api/v1/autonomous/actions/{action_id}/approve - Approve action
    POST /api/v1/autonomous/actions/{action_id}/reject  - Reject action
    GET  /api/v1/autonomous/dashboard      - Dashboard statistics
    GET  /health                           - Health check

Created: 2025-02-24 (Phase 29)
Router: #79
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import logging

from autonomous_operations_engine import (
    get_autonomous_operations_engine,
    TriggerType, ActionType, ApprovalLevel, ExecutionStatus, RuleStatus,
    TriggerCondition, ActionDefinition, AutonomousRule
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/autonomous", tags=["Autonomous Operations"])


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PYDANTIC MODELS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# ━━━ Request Models ━━━

class TriggerConditionRequest(BaseModel):
    """Trigger condition definition"""
    trigger_type: str = Field(..., description="Type of trigger: alert, sensor_data, ai_recommendation, etc.")
    source_entity: str = Field(..., description="Source entity identifier (alert_id, sensor_id, etc.)")
    condition_expression: str = Field(..., description="Boolean expression to evaluate (e.g., 'severity == critical')")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Additional parameters for condition")
    
    class Config:
        json_schema_extra = {
            "example": {
                "trigger_type": "alert",
                "source_entity": "alert_type:infrastructure",
                "condition_expression": "severity == 'critical' and affected_count > 100",
                "parameters": {"threshold": 100}
            }
        }


class ActionDefinitionRequest(BaseModel):
    """Action definition to execute"""
    action_type: str = Field(..., description="Type of action: create_operation, schedule_maintenance, etc.")
    target_service: str = Field(..., description="Service/engine to execute action")
    action_parameters: Dict[str, Any] = Field(..., description="Parameters for action execution")
    approval_level: str = Field(default="auto", description="Approval level: auto, manual, critical, emergency")
    timeout_seconds: int = Field(default=300, ge=1, le=3600, description="Execution timeout in seconds")
    
    class Config:
        json_schema_extra = {
            "example": {
                "action_type": "create_operation",
                "target_service": "government_operations_engine",
                "action_parameters": {
                    "operation_title": "Emergency Infrastructure Repair",
                    "priority": "critical",
                    "department_id": "public_works"
                },
                "approval_level": "manual",
                "timeout_seconds": 300
            }
        }


class CreateRuleRequest(BaseModel):
    """Request to create new autonomous rule"""
    tenant_id: str = Field(..., description="Tenant ID")
    rule_name: str = Field(..., min_length=3, max_length=200, description="Rule name")
    description: str = Field(..., min_length=10, description="Rule description")
    trigger: TriggerConditionRequest = Field(..., description="Trigger condition")
    actions: List[ActionDefinitionRequest] = Field(..., min_items=1, max_items=10, description="Actions to execute")
    status: str = Field(default="active", description="Rule status: active, inactive, suspended, testing")
    priority: int = Field(default=5, ge=1, le=10, description="Rule priority (1-10)")
    created_by: str = Field(..., description="User creating the rule")
    
    class Config:
        json_schema_extra = {
            "example": {
                "tenant_id": "riyadh_gov",
                "rule_name": "Critical Infrastructure Alert Response",
                "description": "Automatically create emergency operation when critical infrastructure alert is triggered",
                "trigger": {
                    "trigger_type": "alert",
                    "source_entity": "alert_type:infrastructure",
                    "condition_expression": "severity == 'critical'",
                    "parameters": {}
                },
                "actions": [{
                    "action_type": "create_operation",
                    "target_service": "government_operations_engine",
                    "action_parameters": {
                        "operation_title": "Critical Infrastructure Response",
                        "priority": "critical"
                    },
                    "approval_level": "manual"
                }],
                "status": "active",
                "priority": 9,
                "created_by": "admin@example.com"
            }
        }


class UpdateRuleStatusRequest(BaseModel):
    """Request to update rule status"""
    status: str = Field(..., description="New status: active, inactive, suspended, testing")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "inactive"
            }
        }


class ExecuteRuleRequest(BaseModel):
    """Request to manually execute a rule"""
    tenant_id: str = Field(..., description="Tenant ID")
    rule_id: str = Field(..., description="Rule ID to execute")
    trigger_data: Dict[str, Any] = Field(..., description="Trigger data context")
    executed_by: str = Field(..., description="User executing the rule")
    
    class Config:
        json_schema_extra = {
            "example": {
                "tenant_id": "riyadh_gov",
                "rule_id": "550e8400-e29b-41d4-a716-446655440000",
                "trigger_data": {
                    "alert_id": "alert_123",
                    "severity": "critical",
                    "source": "manual_trigger"
                },
                "executed_by": "operator@example.com"
            }
        }


class ApproveActionRequest(BaseModel):
    """Request to approve pending action"""
    action_id: str = Field(..., description="Action ID to approve")
    tenant_id: str = Field(..., description="Tenant ID")
    approved_by: str = Field(..., description="User approving the action")
    notes: Optional[str] = Field(None, description="Approval notes")
    
    class Config:
        json_schema_extra = {
            "example": {
                "action_id": "660e8400-e29b-41d4-a716-446655440000",
                "tenant_id": "riyadh_gov",
                "approved_by": "supervisor@example.com",
                "notes": "Approved for immediate execution"
            }
        }


class RejectActionRequest(BaseModel):
    """Request to reject pending action"""
    action_id: str = Field(..., description="Action ID to reject")
    tenant_id: str = Field(..., description="Tenant ID")
    rejected_by: str = Field(..., description="User rejecting the action")
    reason: str = Field(..., min_length=10, description="Rejection reason")
    
    class Config:
        json_schema_extra = {
            "example": {
                "action_id": "660e8400-e29b-41d4-a716-446655440000",
                "tenant_id": "riyadh_gov",
                "rejected_by": "supervisor@example.com",
                "reason": "Duplicate operation already in progress"
            }
        }


# ━━━ Response Models ━━━

class TriggerConditionResponse(BaseModel):
    """Trigger condition in response"""
    trigger_type: str
    source_entity: str
    condition_expression: str
    parameters: Dict[str, Any]


class ActionDefinitionResponse(BaseModel):
    """Action definition in response"""
    action_type: str
    target_service: str
    action_parameters: Dict[str, Any]
    approval_level: str
    timeout_seconds: int


class RuleResponse(BaseModel):
    """Autonomous rule response"""
    rule_id: str
    tenant_id: str
    rule_name: str
    description: str
    trigger: TriggerConditionResponse
    actions: List[ActionDefinitionResponse]
    status: str
    priority: int
    execution_count: int
    success_count: int
    failure_count: int
    success_rate_percent: Optional[float]
    last_triggered: Optional[str]
    created_by: str
    created_at: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "rule_id": "550e8400-e29b-41d4-a716-446655440000",
                "tenant_id": "riyadh_gov",
                "rule_name": "Critical Infrastructure Alert Response",
                "description": "Automatically create emergency operation",
                "trigger": {
                    "trigger_type": "alert",
                    "source_entity": "alert_type:infrastructure",
                    "condition_expression": "severity == 'critical'",
                    "parameters": {}
                },
                "actions": [{
                    "action_type": "create_operation",
                    "target_service": "government_operations_engine",
                    "action_parameters": {"priority": "critical"},
                    "approval_level": "manual",
                    "timeout_seconds": 300
                }],
                "status": "active",
                "priority": 9,
                "execution_count": 15,
                "success_count": 14,
                "failure_count": 1,
                "success_rate_percent": 93.33,
                "last_triggered": "2025-02-24T10:30:00Z",
                "created_by": "admin@example.com",
                "created_at": "2025-02-20T08:00:00Z"
            }
        }


class RulesListResponse(BaseModel):
    """Response for list rules endpoint"""
    success: bool
    total_count: int
    active_count: int
    inactive_count: int
    rules: List[RuleResponse]


class ActionResponse(BaseModel):
    """Autonomous action response"""
    action_id: str
    rule_id: str
    tenant_id: str
    action_type: str
    status: str
    approval_level: str
    trigger_type: str
    trigger_source: Optional[str]
    approved_by: Optional[str]
    executed_by: Optional[str]
    result: Optional[Dict[str, Any]]
    error_message: Optional[str]
    created_at: str
    approved_at: Optional[str]
    executed_at: Optional[str]
    completed_at: Optional[str]
    duration_ms: Optional[int]


class ActionsListResponse(BaseModel):
    """Response for list actions endpoint"""
    success: bool
    total_count: int
    pending_count: int
    completed_count: int
    failed_count: int
    actions: List[ActionResponse]


class ExecutionLogResponse(BaseModel):
    """Execution log response"""
    log_id: str
    action_id: Optional[str]
    rule_id: Optional[str]
    tenant_id: str
    event_type: str
    event_category: str
    event_message: str
    severity: str
    event_data: Dict[str, Any]
    actor_id: Optional[str]
    created_at: str


class ExecutionLogsResponse(BaseModel):
    """Response for execution logs endpoint"""
    success: bool
    total_count: int
    logs: List[Dict[str, Any]]


class DashboardStatisticsResponse(BaseModel):
    """Dashboard statistics response"""
    success: bool
    tenant_id: str
    total_rules: int
    active_rules: int
    total_executions: int
    total_actions: int
    pending_actions: int
    completed_actions: int
    failed_actions: int
    success_rate_percent: float
    actions_last_24h: int
    last_rule_triggered: Optional[str]
    top_performing_rules: List[Dict[str, Any]]
    recent_failures: List[Dict[str, Any]]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# UTILITY FUNCTIONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def format_rule_response(rule: AutonomousRule) -> RuleResponse:
    """Format rule for response"""
    success_rate = None
    if rule.execution_count > 0:
        success_rate = round((rule.success_count / rule.execution_count) * 100, 2)
    
    return RuleResponse(
        rule_id=rule.rule_id,
        tenant_id=rule.tenant_id,
        rule_name=rule.rule_name,
        description=rule.description,
        trigger=TriggerConditionResponse(
            trigger_type=rule.trigger.trigger_type.value,
            source_entity=rule.trigger.source_entity,
            condition_expression=rule.trigger.condition_expression,
            parameters=rule.trigger.parameters
        ),
        actions=[
            ActionDefinitionResponse(
                action_type=a.action_type.value,
                target_service=a.target_service,
                action_parameters=a.action_parameters,
                approval_level=a.approval_level.value,
                timeout_seconds=a.timeout_seconds
            )
            for a in rule.actions
        ],
        status=rule.status.value,
        priority=rule.priority,
        execution_count=rule.execution_count,
        success_count=rule.success_count,
        failure_count=rule.failure_count,
        success_rate_percent=success_rate,
        last_triggered=rule.last_triggered.isoformat() if rule.last_triggered else None,
        created_by=rule.created_by,
        created_at=rule.created_at.isoformat()
    )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get("/rules", response_model=RulesListResponse)
async def list_rules(
    tenant_id: str = Query(..., description="Tenant ID"),
    status: Optional[str] = Query(None, description="Filter by status: active, inactive, suspended, testing"),
    trigger_type: Optional[str] = Query(None, description="Filter by trigger type")
):
    """
    List autonomous rules with optional filters.
    
    **Use Case:**
    - View all automation rules
    - Filter by status or trigger type
    - Monitor rule performance
    
    **Returns:**
    - List of rules with execution statistics
    """
    try:
        engine = get_autonomous_operations_engine()
        if not engine:
            raise HTTPException(status_code=503, detail="Autonomous Operations Engine not available")
        
        # Parse filters
        status_filter = RuleStatus(status) if status else None
        trigger_type_filter = TriggerType(trigger_type) if trigger_type else None
        
        # Get rules
        rules = await engine.list_rules(
            tenant_id=tenant_id,
            status=status_filter,
            trigger_type=trigger_type_filter
        )
        
        # Format response
        formatted_rules = [format_rule_response(rule) for rule in rules]
        
        # Calculate statistics
        active_count = sum(1 for r in rules if r.status == RuleStatus.ACTIVE)
        inactive_count = sum(1 for r in rules if r.status == RuleStatus.INACTIVE)
        
        return RulesListResponse(
            success=True,
            total_count=len(rules),
            active_count=active_count,
            inactive_count=inactive_count,
            rules=formatted_rules
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing rules: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error listing rules: {str(e)}")


@router.post("/rules", response_model=RuleResponse, status_code=201)
async def create_rule(request: CreateRuleRequest):
    """
    Create a new autonomous rule.
    
    **Use Case:**
    - Configure automatic responses to alerts, sensor data, or AI recommendations
    - Define trigger conditions and actions
    - Set approval requirements and priorities
    
    **Parameters:**
    - rule_name: Descriptive name for the rule
    - trigger: Condition that triggers the rule
    - actions: List of actions to execute when triggered
    - priority: 1-10, higher = more important
    
    **Returns:**
    - Created rule with assigned rule_id
    """
    try:
        engine = get_autonomous_operations_engine()
        if not engine:
            raise HTTPException(status_code=503, detail="Autonomous Operations Engine not available")
        
        # Parse trigger
        trigger = TriggerCondition(
            trigger_type=TriggerType(request.trigger.trigger_type),
            source_entity=request.trigger.source_entity,
            condition_expression=request.trigger.condition_expression,
            parameters=request.trigger.parameters
        )
        
        # Parse actions
        actions = [
            ActionDefinition(
                action_type=ActionType(a.action_type),
                target_service=a.target_service,
                action_parameters=a.action_parameters,
                approval_level=ApprovalLevel(a.approval_level),
                timeout_seconds=a.timeout_seconds
            )
            for a in request.actions
        ]
        
        # Create rule
        rule = await engine.create_rule(
            tenant_id=request.tenant_id,
            rule_name=request.rule_name,
            description=request.description,
            trigger=trigger,
            actions=actions,
            created_by=request.created_by,
            priority=request.priority,
            status=RuleStatus(request.status)
        )
        
        logger.info(f"Created autonomous rule: {rule.rule_name} (ID: {rule.rule_id})")
        
        return format_rule_response(rule)
    
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid parameter: {str(e)}")
    except Exception as e:
        logger.error(f"Error creating rule: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error creating rule: {str(e)}")


@router.get("/rules/{rule_id}", response_model=RuleResponse)
async def get_rule(
    rule_id: str,
    tenant_id: str = Query(..., description="Tenant ID")
):
    """
    Get autonomous rule details.
    
    **Use Case:**
    - View rule configuration
    - Check execution statistics
    - Review trigger conditions and actions
    
    **Returns:**
    - Complete rule details including performance metrics
    """
    try:
        engine = get_autonomous_operations_engine()
        if not engine:
            raise HTTPException(status_code=503, detail="Autonomous Operations Engine not available")
        
        rule = await engine.get_rule(rule_id, tenant_id)
        
        if not rule:
            raise HTTPException(status_code=404, detail=f"Rule {rule_id} not found")
        
        return format_rule_response(rule)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting rule: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error getting rule: {str(e)}")


@router.put("/rules/{rule_id}/status", response_model=RuleResponse)
async def update_rule_status(
    rule_id: str,
    request: UpdateRuleStatusRequest,
    tenant_id: str = Query(..., description="Tenant ID")
):
    """
    Update rule status.
    
    **Use Case:**
    - Enable/disable rules
    - Suspend rules temporarily
    - Put rules in testing mode
    
    **Status Options:**
    - active: Rule is active and evaluating triggers
    - inactive: Rule is disabled
    - suspended: Temporarily suspended
    - testing: Test mode (log only, no execution)
    
    **Returns:**
    - Updated rule details
    """
    try:
        engine = get_autonomous_operations_engine()
        if not engine:
            raise HTTPException(status_code=503, detail="Autonomous Operations Engine not available")
        
        # Validate status
        new_status = RuleStatus(request.status)
        
        # Update status
        success = await engine.update_rule_status(rule_id, tenant_id, new_status)
        
        if not success:
            raise HTTPException(status_code=404, detail=f"Rule {rule_id} not found")
        
        # Get updated rule
        rule = await engine.get_rule(rule_id, tenant_id)
        
        logger.info(f"Updated rule {rule_id} status to {new_status.value}")
        
        return format_rule_response(rule)
    
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid status: {str(e)}")
    except Exception as e:
        logger.error(f"Error updating rule status: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error updating rule status: {str(e)}")


@router.post("/execute")
async def execute_rule(request: ExecuteRuleRequest):
    """
    Manually trigger execution of a rule.
    
    **Use Case:**
    - Test rule execution
    - Manually trigger automated response
    - Override normal trigger conditions
    
    **Parameters:**
    - rule_id: Rule to execute
    - trigger_data: Context data for execution
    - executed_by: User triggering execution
    
    **Returns:**
    - List of created actions
    """
    try:
        engine = get_autonomous_operations_engine()
        if not engine:
            raise HTTPException(status_code=503, detail="Autonomous Operations Engine not available")
        
        # Get rule
        rule = await engine.get_rule(request.rule_id, request.tenant_id)
        if not rule:
            raise HTTPException(status_code=404, detail=f"Rule {request.rule_id} not found")
        
        # Execute rule actions
        actions = await engine.execute_rule_actions(
            rule=rule,
            trigger_data=request.trigger_data,
            executed_by=request.executed_by
        )
        
        logger.info(f"Manually executed rule {rule.rule_name} by {request.executed_by}")
        
        return {
            "success": True,
            "message": f"Rule '{rule.rule_name}' executed",
            "rule_id": rule.rule_id,
            "actions_created": len(actions),
            "action_ids": [a.action_id for a in actions]
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error executing rule: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error executing rule: {str(e)}")


@router.get("/logs", response_model=ExecutionLogsResponse)
async def get_execution_logs(
    tenant_id: str = Query(..., description="Tenant ID"),
    rule_id: Optional[str] = Query(None, description="Filter by rule ID"),
    status: Optional[str] = Query(None, description="Filter by execution status"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of logs to return")
):
    """
    Get execution logs with filters.
    
    **Use Case:**
    - Audit autonomous operations
    - Debug rule execution
    - Monitor system activity
    
    **Filters:**
    - rule_id: Show logs for specific rule
    - status: Filter by execution status
    - limit: Limit number of results
    
    **Returns:**
    - List of execution log entries
    """
    try:
        engine = get_autonomous_operations_engine()
        if not engine:
            raise HTTPException(status_code=503, detail="Autonomous Operations Engine not available")
        
        # Parse status filter
        status_filter = ExecutionStatus(status) if status else None
        
        # Get logs
        logs = await engine.get_execution_logs(
            tenant_id=tenant_id,
            rule_id=rule_id,
            status=status_filter,
            limit=limit
        )
        
        return ExecutionLogsResponse(
            success=True,
            total_count=len(logs),
            logs=logs
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting execution logs: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error getting execution logs: {str(e)}")


@router.get("/actions", response_model=ActionsListResponse)
async def list_actions(
    tenant_id: str = Query(..., description="Tenant ID"),
    rule_id: Optional[str] = Query(None, description="Filter by rule ID"),
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of actions to return")
):
    """
    List autonomous actions (pending and executed).
    
    **Use Case:**
    - View pending approvals
    - Monitor action execution
    - Review action history
    
    **Filters:**
    - rule_id: Show actions from specific rule
    - status: Filter by execution status (pending, executing, completed, failed)
    
    **Returns:**
    - List of actions with execution details
    """
    try:
        engine = get_autonomous_operations_engine()
        if not engine:
            raise HTTPException(status_code=503, detail="Autonomous Operations Engine not available")
        
        # Parse status filter
        status_filter = ExecutionStatus(status) if status else None
        
        # Get actions (using execution logs query)
        actions = await engine.get_execution_logs(
            tenant_id=tenant_id,
            rule_id=rule_id,
            status=status_filter,
            limit=limit
        )
        
        # Calculate statistics
        pending_count = sum(1 for a in actions if a.get('status') == 'pending')
        completed_count = sum(1 for a in actions if a.get('status') == 'completed')
        failed_count = sum(1 for a in actions if a.get('status') == 'failed')
        
        return ActionsListResponse(
            success=True,
            total_count=len(actions),
            pending_count=pending_count,
            completed_count=completed_count,
            failed_count=failed_count,
            actions=[
                ActionResponse(
                    action_id=a['action_id'],
                    rule_id=a['rule_id'],
                    tenant_id=a['tenant_id'],
                    action_type=a['action_type'],
                    status=a['status'],
                    approval_level='auto',  # Simplified
                    trigger_type='alert',  # Simplified
                    trigger_source=None,
                    approved_by=a.get('approved_by'),
                    executed_by=a.get('executed_by'),
                    result=a.get('result'),
                    error_message=a.get('error_message'),
                    created_at=a['created_at'],
                    approved_at=a.get('approved_at'),
                    executed_at=a.get('executed_at'),
                    completed_at=a.get('completed_at'),
                    duration_ms=None
                )
                for a in actions
            ]
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing actions: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error listing actions: {str(e)}")


@router.post("/actions/{action_id}/approve")
async def approve_action(
    action_id: str,
    request: ApproveActionRequest
):
    """
    Approve a pending action for execution.
    
    **Use Case:**
    - Approve actions requiring manual approval
    - Authorize critical operations
    - Validate autonomous decisions
    
    **Parameters:**
    - action_id: Action to approve
    - approved_by: User approving the action
    - notes: Optional approval notes
    
    **Returns:**
    - Confirmation of approval and execution status
    """
    try:
        engine = get_autonomous_operations_engine()
        if not engine:
            raise HTTPException(status_code=503, detail="Autonomous Operations Engine not available")
        
        # Approve and execute action
        success = await engine.approve_action(
            action_id=request.action_id,
            tenant_id=request.tenant_id,
            approved_by=request.approved_by
        )
        
        if not success:
            raise HTTPException(status_code=404, detail=f"Action {action_id} not found or not pending")
        
        logger.info(f"Action {action_id} approved by {request.approved_by}")
        
        return {
            "success": True,
            "message": f"Action {action_id} approved and executing",
            "action_id": action_id,
            "approved_by": request.approved_by,
            "notes": request.notes
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error approving action: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error approving action: {str(e)}")


@router.post("/actions/{action_id}/reject")
async def reject_action(
    action_id: str,
    request: RejectActionRequest
):
    """
    Reject a pending action.
    
    **Use Case:**
    - Reject unnecessary or duplicate actions
    - Override autonomous decisions
    - Cancel scheduled operations
    
    **Parameters:**
    - action_id: Action to reject
    - rejected_by: User rejecting the action
    - reason: Reason for rejection (required)
    
    **Returns:**
    - Confirmation of rejection
    """
    try:
        engine = get_autonomous_operations_engine()
        if not engine:
            raise HTTPException(status_code=503, detail="Autonomous Operations Engine not available")
        
        # Reject action
        success = await engine.reject_action(
            action_id=request.action_id,
            tenant_id=request.tenant_id,
            rejected_by=request.rejected_by,
            reason=request.reason
        )
        
        if not success:
            raise HTTPException(status_code=404, detail=f"Action {action_id} not found or not pending")
        
        logger.info(f"Action {action_id} rejected by {request.rejected_by}: {request.reason}")
        
        return {
            "success": True,
            "message": f"Action {action_id} rejected",
            "action_id": action_id,
            "rejected_by": request.rejected_by,
            "reason": request.reason
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error rejecting action: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error rejecting action: {str(e)}")


@router.get("/dashboard", response_model=DashboardStatisticsResponse)
async def get_dashboard_statistics(
    tenant_id: str = Query(..., description="Tenant ID")
):
    """
    Get dashboard statistics for autonomous operations.
    
    **Use Case:**
    - Monitor overall system health
    - Track rule performance
    - Identify issues and trends
    
    **Returns:**
    - Comprehensive statistics including:
      - Rule counts and status
      - Execution statistics
      - Pending approvals
      - Success rates
      - Recent activity
    """
    try:
        engine = get_autonomous_operations_engine()
        if not engine:
            raise HTTPException(status_code=503, detail="Autonomous Operations Engine not available")
        
        # Get rules
        rules = await engine.list_rules(tenant_id=tenant_id)
        
        # Calculate statistics
        active_rules = sum(1 for r in rules if r.status == RuleStatus.ACTIVE)
        total_executions = sum(r.execution_count for r in rules)
        total_successes = sum(r.success_count for r in rules)
        
        success_rate = 0.0
        if total_executions > 0:
            success_rate = round((total_successes / total_executions) * 100, 2)
        
        # Get recent logs
        logs = await engine.get_execution_logs(tenant_id=tenant_id, limit=100)
        
        total_actions = len(logs)
        pending_actions = sum(1 for l in logs if l.get('status') == 'pending')
        completed_actions = sum(1 for l in logs if l.get('status') == 'completed')
        failed_actions = sum(1 for l in logs if l.get('status') == 'failed')
        
        # Actions in last 24 hours
        from datetime import datetime, timedelta
        now = datetime.now()
        day_ago = now - timedelta(days=1)
        actions_last_24h = sum(1 for l in logs 
                               if l.get('created_at') and 
                               datetime.fromisoformat(l['created_at'].replace('Z', '+00:00')) > day_ago)
        
        # Top performing rules
        top_performing = sorted(
            [r for r in rules if r.execution_count > 0],
            key=lambda r: (r.success_count / r.execution_count) if r.execution_count > 0 else 0,
            reverse=True
        )[:5]
        
        top_performing_rules = [
            {
                "rule_id": r.rule_id,
                "rule_name": r.rule_name,
                "success_rate_percent": round((r.success_count / r.execution_count) * 100, 2) if r.execution_count > 0 else 0,
                "execution_count": r.execution_count
            }
            for r in top_performing
        ]
        
        # Recent failures
        recent_failures = [
            {
                "action_id": l['action_id'],
                "rule_id": l['rule_id'],
                "error_message": l.get('error_message'),
                "created_at": l['created_at']
            }
            for l in logs if l.get('status') == 'failed'
        ][:10]
        
        # Last rule triggered
        last_triggered = None
        if rules:
            latest_rule = max((r for r in rules if r.last_triggered), 
                            key=lambda r: r.last_triggered, default=None)
            if latest_rule and latest_rule.last_triggered:
                last_triggered = latest_rule.last_triggered.isoformat()
        
        return DashboardStatisticsResponse(
            success=True,
            tenant_id=tenant_id,
            total_rules=len(rules),
            active_rules=active_rules,
            total_executions=total_executions,
            total_actions=total_actions,
            pending_actions=pending_actions,
            completed_actions=completed_actions,
            failed_actions=failed_actions,
            success_rate_percent=success_rate,
            actions_last_24h=actions_last_24h,
            last_rule_triggered=last_triggered,
            top_performing_rules=top_performing_rules,
            recent_failures=recent_failures
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting dashboard statistics: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error getting dashboard statistics: {str(e)}")


@router.get("/health")
async def health_check():
    """
    Health check endpoint.
    
    **Returns:**
    - Engine availability status
    """
    engine = get_autonomous_operations_engine()
    
    if engine:
        return {
            "status": "healthy",
            "service": "Autonomous Operations Engine",
            "timestamp": datetime.now().isoformat(),
            "version": "1.0.0"
        }
    else:
        return {
            "status": "unavailable",
            "service": "Autonomous Operations Engine",
            "timestamp": datetime.now().isoformat()
        }
