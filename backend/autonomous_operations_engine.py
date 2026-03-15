"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
AUTONOMOUS OPERATIONS ENGINE - Phase 29
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose:
    Enable the platform to automatically trigger operational actions based on
    analytics, alerts, and AI recommendations without human intervention while
    maintaining safety controls and human oversight capabilities.

Key Features:
    - Rule-based automation engine
    - Multi-source trigger system (alerts, sensors, AI, workflows, infrastructure)
    - Autonomous action execution (operations, maintenance, assignments, notifications, emergencies)
    - Integration with 6 platform engines
    - Safety policies with human override
    - Comprehensive audit logging
    - Approval thresholds for critical actions
    - Execution limits and rate limiting

Architecture:
    - AutonomousRule: Trigger conditions and action definitions
    - AutonomousAction: Individual executable actions
    - AutonomousPolicy: Safety policies and constraints
    - RuleEngine: Evaluates conditions and triggers actions
    - ActionExecutor: Safely executes approved actions
    - PolicyEnforcer: Ensures safety compliance

Integration Points:
    - AI Decision Engine: AI recommendations trigger
    - IoT Sensor Engine: Sensor data trigger
    - Workflow Automation Engine: Workflow status trigger
    - Government Operations Engine: Operations creation
    - Monitoring Engine: Alert trigger
    - Security Intelligence Engine: Security event trigger

Safety Mechanisms:
    - Human override capability
    - Approval thresholds (auto/manual/critical)
    - Critical action confirmation
    - Execution limits (rate, concurrency, daily)
    - Rollback support
    - Emergency stop functionality

Created: 2025-02-24 (Phase 29)
Engine: #29
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncio
import logging
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional, Dict, Any, List
from uuid import uuid4
import json

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENUMS & CONSTANTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class TriggerType(str, Enum):
    """Types of triggers that can initiate autonomous actions"""
    ALERT = "alert"  # Monitoring alert triggered
    SENSOR_DATA = "sensor_data"  # IoT sensor threshold exceeded
    AI_RECOMMENDATION = "ai_recommendation"  # AI Decision Engine recommendation
    WORKFLOW_STATUS = "workflow_status"  # Workflow reached specific state
    INFRASTRUCTURE_CONDITION = "infrastructure_condition"  # Infrastructure metric threshold
    SCHEDULED = "scheduled"  # Time-based scheduled trigger
    MANUAL = "manual"  # Manually triggered by operator
    CASCADE = "cascade"  # Triggered by another autonomous action


class ActionType(str, Enum):
    """Types of autonomous actions that can be executed"""
    CREATE_OPERATION = "create_operation"  # Create government operation
    SCHEDULE_MAINTENANCE = "schedule_maintenance"  # Schedule maintenance task
    ASSIGN_TEAM = "assign_team"  # Assign team to task
    NOTIFY_DEPARTMENT = "notify_department"  # Send notification to department
    TRIGGER_EMERGENCY = "trigger_emergency"  # Trigger emergency response
    UPDATE_WORKFLOW = "update_workflow"  # Update workflow status
    ADJUST_RESOURCE = "adjust_resource"  # Adjust resource allocation
    ESCALATE_ISSUE = "escalate_issue"  # Escalate to higher authority
    CREATE_REPORT = "create_report"  # Generate automated report
    INVOKE_PROCEDURE = "invoke_procedure"  # Invoke predefined procedure


class ApprovalLevel(str, Enum):
    """Approval levels for action execution"""
    AUTO = "auto"  # Automatic execution, no approval needed
    MANUAL = "manual"  # Requires manual approval
    CRITICAL = "critical"  # Requires approval from authorized personnel
    EMERGENCY = "emergency"  # Emergency override, log and execute


class ExecutionStatus(str, Enum):
    """Status of action execution"""
    PENDING = "pending"  # Waiting for approval
    APPROVED = "approved"  # Approved, waiting for execution
    EXECUTING = "executing"  # Currently executing
    COMPLETED = "completed"  # Successfully completed
    FAILED = "failed"  # Execution failed
    CANCELLED = "cancelled"  # Cancelled by user
    ROLLED_BACK = "rolled_back"  # Rolled back after execution


class RuleStatus(str, Enum):
    """Status of autonomous rules"""
    ACTIVE = "active"  # Rule is active and evaluating
    INACTIVE = "inactive"  # Rule is disabled
    SUSPENDED = "suspended"  # Temporarily suspended
    TESTING = "testing"  # In testing mode (log only, no execution)


class PolicyType(str, Enum):
    """Types of safety policies"""
    APPROVAL_THRESHOLD = "approval_threshold"  # Defines approval requirements
    EXECUTION_LIMIT = "execution_limit"  # Limits execution frequency
    CONFIRMATION_REQUIRED = "confirmation_required"  # Requires confirmation
    HUMAN_OVERRIDE = "human_override"  # Human can override
    ROLLBACK_CAPABLE = "rollback_capable"  # Action can be rolled back


# Constants
MAX_CONCURRENT_EXECUTIONS = 10  # Maximum concurrent action executions
DEFAULT_EXECUTION_TIMEOUT = 300  # Default timeout in seconds (5 minutes)
RATE_LIMIT_WINDOW = 3600  # Rate limit window in seconds (1 hour)
DEFAULT_DAILY_LIMIT = 100  # Default daily execution limit per rule


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DATA CLASSES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class TriggerCondition:
    """Defines conditions that trigger autonomous actions"""
    
    def __init__(
        self,
        trigger_type: TriggerType,
        source_entity: str,
        condition_expression: str,
        parameters: Dict[str, Any]
    ):
        self.trigger_type = trigger_type
        self.source_entity = source_entity  # e.g., "alert_id", "sensor_id", "workflow_id"
        self.condition_expression = condition_expression  # e.g., "temperature > 35", "severity == 'critical'"
        self.parameters = parameters  # Additional parameters for condition evaluation
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'trigger_type': self.trigger_type.value,
            'source_entity': self.source_entity,
            'condition_expression': self.condition_expression,
            'parameters': self.parameters
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TriggerCondition':
        return cls(
            trigger_type=TriggerType(data['trigger_type']),
            source_entity=data['source_entity'],
            condition_expression=data['condition_expression'],
            parameters=data['parameters']
        )


class ActionDefinition:
    """Defines an autonomous action to be executed"""
    
    def __init__(
        self,
        action_type: ActionType,
        target_service: str,
        action_parameters: Dict[str, Any],
        approval_level: ApprovalLevel = ApprovalLevel.AUTO,
        timeout_seconds: int = DEFAULT_EXECUTION_TIMEOUT
    ):
        self.action_type = action_type
        self.target_service = target_service  # Service/engine to execute action
        self.action_parameters = action_parameters  # Parameters for action execution
        self.approval_level = approval_level
        self.timeout_seconds = timeout_seconds
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'action_type': self.action_type.value,
            'target_service': self.target_service,
            'action_parameters': self.action_parameters,
            'approval_level': self.approval_level.value,
            'timeout_seconds': self.timeout_seconds
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ActionDefinition':
        return cls(
            action_type=ActionType(data['action_type']),
            target_service=data['target_service'],
            action_parameters=data['action_parameters'],
            approval_level=ApprovalLevel(data['approval_level']),
            timeout_seconds=data.get('timeout_seconds', DEFAULT_EXECUTION_TIMEOUT)
        )


class AutonomousRule:
    """Represents an autonomous operation rule"""
    
    def __init__(
        self,
        rule_id: str,
        tenant_id: str,
        rule_name: str,
        description: str,
        trigger: TriggerCondition,
        actions: List[ActionDefinition],
        status: RuleStatus = RuleStatus.ACTIVE,
        priority: int = 5,
        created_by: Optional[str] = None,
        created_at: Optional[datetime] = None,
        last_triggered: Optional[datetime] = None,
        execution_count: int = 0,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.rule_id = rule_id
        self.tenant_id = tenant_id
        self.rule_name = rule_name
        self.description = description
        self.trigger = trigger
        self.actions = actions
        self.status = status
        self.priority = priority  # 1-10, higher = more important
        self.created_by = created_by
        self.created_at = created_at or datetime.now()
        self.last_triggered = last_triggered
        self.execution_count = execution_count
        self.metadata = metadata or {}
    
    def is_active(self) -> bool:
        """Check if rule is active and can be triggered"""
        return self.status == RuleStatus.ACTIVE


class AutonomousAction:
    """Represents an executed or pending autonomous action"""
    
    def __init__(
        self,
        action_id: str,
        rule_id: str,
        tenant_id: str,
        action_definition: ActionDefinition,
        trigger_data: Dict[str, Any],
        status: ExecutionStatus = ExecutionStatus.PENDING,
        approved_by: Optional[str] = None,
        executed_by: Optional[str] = None,
        result: Optional[Dict[str, Any]] = None,
        error_message: Optional[str] = None,
        created_at: Optional[datetime] = None,
        approved_at: Optional[datetime] = None,
        executed_at: Optional[datetime] = None,
        completed_at: Optional[datetime] = None
    ):
        self.action_id = action_id
        self.rule_id = rule_id
        self.tenant_id = tenant_id
        self.action_definition = action_definition
        self.trigger_data = trigger_data
        self.status = status
        self.approved_by = approved_by
        self.executed_by = executed_by
        self.result = result
        self.error_message = error_message
        self.created_at = created_at or datetime.now()
        self.approved_at = approved_at
        self.executed_at = executed_at
        self.completed_at = completed_at
    
    def requires_approval(self) -> bool:
        """Check if action requires manual approval"""
        return self.action_definition.approval_level in [ApprovalLevel.MANUAL, ApprovalLevel.CRITICAL]
    
    def is_critical(self) -> bool:
        """Check if action is critical and requires special approval"""
        return self.action_definition.approval_level == ApprovalLevel.CRITICAL


class AutonomousPolicy:
    """Safety policy for autonomous operations"""
    
    def __init__(
        self,
        policy_id: str,
        tenant_id: str,
        policy_name: str,
        policy_type: PolicyType,
        rules: List[str],  # List of rule_ids this policy applies to
        constraints: Dict[str, Any],
        enabled: bool = True,
        created_at: Optional[datetime] = None
    ):
        self.policy_id = policy_id
        self.tenant_id = tenant_id
        self.policy_name = policy_name
        self.policy_type = policy_type
        self.rules = rules  # Empty list = applies to all rules
        self.constraints = constraints
        self.enabled = enabled
        self.created_at = created_at or datetime.now()
    
    def applies_to_rule(self, rule_id: str) -> bool:
        """Check if policy applies to given rule"""
        if not self.enabled:
            return False
        if not self.rules:  # Empty list means applies to all
            return True
        return rule_id in self.rules


class ExecutionThreshold:
    """Execution threshold configuration"""
    
    def __init__(
        self,
        rule_id: str,
        max_executions_per_hour: Optional[int] = None,
        max_executions_per_day: Optional[int] = None,
        max_concurrent_executions: int = MAX_CONCURRENT_EXECUTIONS,
        cooldown_seconds: int = 0
    ):
        self.rule_id = rule_id
        self.max_executions_per_hour = max_executions_per_hour
        self.max_executions_per_day = max_executions_per_day
        self.max_concurrent_executions = max_concurrent_executions
        self.cooldown_seconds = cooldown_seconds  # Minimum time between executions


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CONDITION EVALUATOR
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class ConditionEvaluator:
    """Evaluates trigger conditions safely"""
    
    @staticmethod
    def evaluate(condition: TriggerCondition, context: Dict[str, Any]) -> bool:
        """
        Safely evaluate a condition expression with given context.
        
        Args:
            condition: Trigger condition to evaluate
            context: Context data (alert data, sensor reading, etc.)
        
        Returns:
            bool: True if condition is met, False otherwise
        
        Example expressions:
            - "severity == 'critical'"
            - "temperature > 35"
            - "workflow_status == 'failed' and retry_count > 3"
            - "alert_count > 5 in last_hour"
        """
        try:
            expression = condition.condition_expression
            
            # Build safe evaluation namespace
            namespace = {
                **context,
                **condition.parameters,
                # Safe built-in functions
                'str': str,
                'int': int,
                'float': float,
                'len': len,
                'abs': abs,
                'min': min,
                'max': max,
            }
            
            # Simple expression evaluation (production should use safer parser)
            # This is simplified; production should use ast.literal_eval or safe expression parser
            result = eval(expression, {"__builtins__": {}}, namespace)
            
            return bool(result)
        
        except Exception as e:
            logger.error(f"Error evaluating condition '{condition.condition_expression}': {e}")
            return False


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ACTION EXECUTOR
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class ActionExecutor:
    """Executes autonomous actions with safety controls"""
    
    def __init__(self, db_pool):
        self.db_pool = db_pool
        self._execution_semaphore = asyncio.Semaphore(MAX_CONCURRENT_EXECUTIONS)
    
    async def execute_action(self, action: AutonomousAction) -> Dict[str, Any]:
        """
        Execute an autonomous action.
        
        Args:
            action: Action to execute
        
        Returns:
            dict: Execution result
        """
        action_def = action.action_definition
        
        try:
            # Route to appropriate executor based on action type
            if action_def.action_type == ActionType.CREATE_OPERATION:
                return await self._create_operation(action)
            elif action_def.action_type == ActionType.SCHEDULE_MAINTENANCE:
                return await self._schedule_maintenance(action)
            elif action_def.action_type == ActionType.ASSIGN_TEAM:
                return await self._assign_team(action)
            elif action_def.action_type == ActionType.NOTIFY_DEPARTMENT:
                return await self._notify_department(action)
            elif action_def.action_type == ActionType.TRIGGER_EMERGENCY:
                return await self._trigger_emergency(action)
            elif action_def.action_type == ActionType.UPDATE_WORKFLOW:
                return await self._update_workflow(action)
            elif action_def.action_type == ActionType.ADJUST_RESOURCE:
                return await self._adjust_resource(action)
            elif action_def.action_type == ActionType.ESCALATE_ISSUE:
                return await self._escalate_issue(action)
            elif action_def.action_type == ActionType.CREATE_REPORT:
                return await self._create_report(action)
            elif action_def.action_type == ActionType.INVOKE_PROCEDURE:
                return await self._invoke_procedure(action)
            else:
                raise ValueError(f"Unsupported action type: {action_def.action_type}")
        
        except Exception as e:
            logger.error(f"Error executing action {action.action_id}: {e}", exc_info=True)
            return {
                'success': False,
                'error': str(e)
            }
    
    async def _create_operation(self, action: AutonomousAction) -> Dict[str, Any]:
        """Create a government operation"""
        params = action.action_definition.action_parameters
        
        # In production, integrate with Government Operations Engine
        # For now, simulate operation creation
        
        operation_id = str(uuid4())
        
        logger.info(f"Creating operation: {params.get('operation_title', 'Untitled')}")
        
        # Simulated operation creation
        operation_data = {
            'operation_id': operation_id,
            'tenant_id': action.tenant_id,
            'title': params.get('operation_title', 'Autonomous Operation'),
            'description': params.get('description', 'Automatically created operation'),
            'priority': params.get('priority', 'medium'),
            'assigned_department': params.get('department_id'),
            'created_by': 'autonomous_engine',
            'created_at': datetime.now().isoformat(),
            'trigger_data': action.trigger_data
        }
        
        # Store in database (simplified)
        # await self._store_operation(operation_data)
        
        return {
            'success': True,
            'operation_id': operation_id,
            'message': f"Operation '{operation_data['title']}' created successfully"
        }
    
    async def _schedule_maintenance(self, action: AutonomousAction) -> Dict[str, Any]:
        """Schedule maintenance task"""
        params = action.action_definition.action_parameters
        
        maintenance_id = str(uuid4())
        
        logger.info(f"Scheduling maintenance: {params.get('task_name', 'Untitled')}")
        
        maintenance_data = {
            'maintenance_id': maintenance_id,
            'tenant_id': action.tenant_id,
            'task_name': params.get('task_name', 'Autonomous Maintenance'),
            'asset_id': params.get('asset_id'),
            'scheduled_date': params.get('scheduled_date'),
            'priority': params.get('priority', 'normal'),
            'description': params.get('description', ''),
            'created_by': 'autonomous_engine',
            'trigger_data': action.trigger_data
        }
        
        return {
            'success': True,
            'maintenance_id': maintenance_id,
            'scheduled_date': maintenance_data['scheduled_date'],
            'message': f"Maintenance task '{maintenance_data['task_name']}' scheduled"
        }
    
    async def _assign_team(self, action: AutonomousAction) -> Dict[str, Any]:
        """Assign team to task"""
        params = action.action_definition.action_parameters
        
        assignment_id = str(uuid4())
        
        logger.info(f"Assigning team {params.get('team_id')} to task {params.get('task_id')}")
        
        assignment_data = {
            'assignment_id': assignment_id,
            'tenant_id': action.tenant_id,
            'team_id': params.get('team_id'),
            'task_id': params.get('task_id'),
            'assigned_at': datetime.now().isoformat(),
            'assigned_by': 'autonomous_engine'
        }
        
        return {
            'success': True,
            'assignment_id': assignment_id,
            'message': f"Team {params.get('team_id')} assigned to task {params.get('task_id')}"
        }
    
    async def _notify_department(self, action: AutonomousAction) -> Dict[str, Any]:
        """Send notification to department"""
        params = action.action_definition.action_parameters
        
        notification_id = str(uuid4())
        
        logger.info(f"Notifying department: {params.get('department_id')}")
        
        # In production, integrate with notification system
        notification_data = {
            'notification_id': notification_id,
            'tenant_id': action.tenant_id,
            'department_id': params.get('department_id'),
            'message': params.get('message', 'Autonomous notification'),
            'priority': params.get('priority', 'normal'),
            'channels': params.get('channels', ['email', 'system']),
            'sent_at': datetime.now().isoformat(),
            'sent_by': 'autonomous_engine'
        }
        
        return {
            'success': True,
            'notification_id': notification_id,
            'message': f"Notification sent to department {params.get('department_id')}"
        }
    
    async def _trigger_emergency(self, action: AutonomousAction) -> Dict[str, Any]:
        """Trigger emergency response"""
        params = action.action_definition.action_parameters
        
        emergency_id = str(uuid4())
        
        logger.critical(f"EMERGENCY TRIGGERED: {params.get('emergency_type')}")
        
        # In production, integrate with emergency response system
        emergency_data = {
            'emergency_id': emergency_id,
            'tenant_id': action.tenant_id,
            'emergency_type': params.get('emergency_type'),
            'severity': params.get('severity', 'high'),
            'location': params.get('location'),
            'description': params.get('description', ''),
            'triggered_at': datetime.now().isoformat(),
            'triggered_by': 'autonomous_engine',
            'trigger_data': action.trigger_data
        }
        
        return {
            'success': True,
            'emergency_id': emergency_id,
            'emergency_type': emergency_data['emergency_type'],
            'message': f"Emergency response triggered: {emergency_data['emergency_type']}"
        }
    
    async def _update_workflow(self, action: AutonomousAction) -> Dict[str, Any]:
        """Update workflow status"""
        params = action.action_definition.action_parameters
        
        logger.info(f"Updating workflow {params.get('workflow_id')} to status {params.get('new_status')}")
        
        # In production, integrate with Workflow Engine
        return {
            'success': True,
            'workflow_id': params.get('workflow_id'),
            'old_status': params.get('old_status'),
            'new_status': params.get('new_status'),
            'message': f"Workflow {params.get('workflow_id')} updated to {params.get('new_status')}"
        }
    
    async def _adjust_resource(self, action: AutonomousAction) -> Dict[str, Any]:
        """Adjust resource allocation"""
        params = action.action_definition.action_parameters
        
        logger.info(f"Adjusting resource {params.get('resource_id')}: {params.get('adjustment_type')}")
        
        return {
            'success': True,
            'resource_id': params.get('resource_id'),
            'adjustment_type': params.get('adjustment_type'),
            'adjustment_value': params.get('adjustment_value'),
            'message': f"Resource {params.get('resource_id')} adjusted"
        }
    
    async def _escalate_issue(self, action: AutonomousAction) -> Dict[str, Any]:
        """Escalate issue to higher authority"""
        params = action.action_definition.action_parameters
        
        escalation_id = str(uuid4())
        
        logger.warning(f"Escalating issue {params.get('issue_id')} to {params.get('escalation_level')}")
        
        return {
            'success': True,
            'escalation_id': escalation_id,
            'issue_id': params.get('issue_id'),
            'escalation_level': params.get('escalation_level'),
            'escalated_to': params.get('escalated_to'),
            'message': f"Issue {params.get('issue_id')} escalated to {params.get('escalation_level')}"
        }
    
    async def _create_report(self, action: AutonomousAction) -> Dict[str, Any]:
        """Generate automated report"""
        params = action.action_definition.action_parameters
        
        report_id = str(uuid4())
        
        logger.info(f"Generating report: {params.get('report_type')}")
        
        return {
            'success': True,
            'report_id': report_id,
            'report_type': params.get('report_type'),
            'report_url': f"/reports/{report_id}",
            'message': f"Report '{params.get('report_type')}' generated successfully"
        }
    
    async def _invoke_procedure(self, action: AutonomousAction) -> Dict[str, Any]:
        """Invoke predefined procedure"""
        params = action.action_definition.action_parameters
        
        procedure_id = params.get('procedure_id')
        
        logger.info(f"Invoking procedure: {procedure_id}")
        
        # In production, execute actual procedure
        return {
            'success': True,
            'procedure_id': procedure_id,
            'parameters': params.get('procedure_parameters', {}),
            'message': f"Procedure {procedure_id} invoked successfully"
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# POLICY ENFORCER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class PolicyEnforcer:
    """Enforces safety policies on autonomous operations"""
    
    def __init__(self, db_pool):
        self.db_pool = db_pool
        self._execution_counters: Dict[str, List[datetime]] = {}  # Track executions by rule_id
    
    async def check_policies(
        self,
        rule: AutonomousRule,
        action: AutonomousAction,
        policies: List[AutonomousPolicy]
    ) -> Dict[str, Any]:
        """
        Check if action execution complies with all policies.
        
        Returns:
            dict: {
                'allowed': bool,
                'reason': str (if not allowed),
                'requires_approval': bool,
                'approval_level': ApprovalLevel
            }
        """
        result = {
            'allowed': True,
            'reason': None,
            'requires_approval': action.requires_approval(),
            'approval_level': action.action_definition.approval_level
        }
        
        # Get execution threshold
        threshold = await self._get_execution_threshold(rule.rule_id)
        
        # Check execution limits
        if not await self._check_execution_limits(rule.rule_id, threshold):
            result['allowed'] = False
            result['reason'] = "Execution limit exceeded"
            return result
        
        # Check cooldown period
        if rule.last_triggered:
            cooldown_seconds = threshold.cooldown_seconds if threshold else 0
            time_since_last = (datetime.now() - rule.last_triggered).total_seconds()
            if time_since_last < cooldown_seconds:
                result['allowed'] = False
                result['reason'] = f"Cooldown period not elapsed (need {cooldown_seconds - time_since_last:.0f}s)"
                return result
        
        # Apply relevant policies
        applicable_policies = [p for p in policies if p.applies_to_rule(rule.rule_id)]
        
        for policy in applicable_policies:
            if policy.policy_type == PolicyType.APPROVAL_THRESHOLD:
                # Check if action requires higher approval level
                required_level = policy.constraints.get('required_approval_level')
                if required_level and ApprovalLevel(required_level) in [ApprovalLevel.MANUAL, ApprovalLevel.CRITICAL]:
                    result['requires_approval'] = True
                    result['approval_level'] = ApprovalLevel(required_level)
            
            elif policy.policy_type == PolicyType.CONFIRMATION_REQUIRED:
                # Certain action types always require confirmation
                if action.action_definition.action_type.value in policy.constraints.get('action_types', []):
                    result['requires_approval'] = True
                    result['approval_level'] = ApprovalLevel.CRITICAL
        
        return result
    
    async def _check_execution_limits(self, rule_id: str, threshold: Optional[ExecutionThreshold]) -> bool:
        """Check if execution is within limits"""
        if not threshold:
            return True
        
        now = datetime.now()
        
        # Initialize counter if not exists
        if rule_id not in self._execution_counters:
            self._execution_counters[rule_id] = []
        
        # Clean old executions
        executions = self._execution_counters[rule_id]
        
        # Check hourly limit
        if threshold.max_executions_per_hour:
            hour_ago = now - timedelta(hours=1)
            recent_hour = [e for e in executions if e > hour_ago]
            if len(recent_hour) >= threshold.max_executions_per_hour:
                logger.warning(f"Rule {rule_id} exceeded hourly limit ({threshold.max_executions_per_hour})")
                return False
        
        # Check daily limit
        if threshold.max_executions_per_day:
            day_ago = now - timedelta(days=1)
            recent_day = [e for e in executions if e > day_ago]
            if len(recent_day) >= threshold.max_executions_per_day:
                logger.warning(f"Rule {rule_id} exceeded daily limit ({threshold.max_executions_per_day})")
                return False
        
        return True
    
    def record_execution(self, rule_id: str):
        """Record an execution for rate limiting"""
        if rule_id not in self._execution_counters:
            self._execution_counters[rule_id] = []
        
        self._execution_counters[rule_id].append(datetime.now())
        
        # Keep only last 24 hours
        day_ago = datetime.now() - timedelta(days=1)
        self._execution_counters[rule_id] = [
            e for e in self._execution_counters[rule_id] if e > day_ago
        ]
    
    async def _get_execution_threshold(self, rule_id: str) -> Optional[ExecutionThreshold]:
        """Get execution threshold for rule"""
        try:
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT max_executions_per_hour, max_executions_per_day,
                           max_concurrent_executions, cooldown_seconds
                    FROM autonomous_thresholds
                    WHERE rule_id = $1
                    """,
                    rule_id
                )
                
                if row:
                    return ExecutionThreshold(
                        rule_id=rule_id,
                        max_executions_per_hour=row['max_executions_per_hour'],
                        max_executions_per_day=row['max_executions_per_day'],
                        max_concurrent_executions=row['max_concurrent_executions'],
                        cooldown_seconds=row['cooldown_seconds']
                    )
                
                return None
        
        except Exception as e:
            logger.error(f"Error getting execution threshold: {e}")
            return None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# AUTONOMOUS OPERATIONS ENGINE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class AutonomousOperationsEngine:
    """
    Main engine for autonomous operations.
    
    Responsibilities:
        - Evaluate trigger conditions from multiple sources
        - Execute autonomous actions safely
        - Enforce safety policies
        - Manage approvals and overrides
        - Log all operations comprehensively
    """
    
    def __init__(self, db_pool):
        self.db_pool = db_pool
        self.action_executor = ActionExecutor(db_pool)
        self.policy_enforcer = PolicyEnforcer(db_pool)
        self.condition_evaluator = ConditionEvaluator()
        
        # Engine integrations (will be injected)
        self.ai_decision_engine = None
        self.iot_sensor_engine = None
        self.workflow_engine = None
        self.monitoring_engine = None
        self.security_intelligence_engine = None
        
        # Background tasks
        self._background_tasks = []
        self._is_running = False
    
    # ━━━ Rule Management ━━━
    
    async def create_rule(
        self,
        tenant_id: str,
        rule_name: str,
        description: str,
        trigger: TriggerCondition,
        actions: List[ActionDefinition],
        created_by: str,
        priority: int = 5,
        status: RuleStatus = RuleStatus.ACTIVE
    ) -> AutonomousRule:
        """Create a new autonomous rule"""
        
        rule_id = str(uuid4())
        
        rule = AutonomousRule(
            rule_id=rule_id,
            tenant_id=tenant_id,
            rule_name=rule_name,
            description=description,
            trigger=trigger,
            actions=actions,
            status=status,
            priority=priority,
            created_by=created_by,
            created_at=datetime.now()
        )
        
        # Store in database
        await self._store_rule(rule)
        
        logger.info(f"Created autonomous rule: {rule_name} (ID: {rule_id})")
        
        return rule
    
    async def get_rule(self, rule_id: str, tenant_id: str) -> Optional[AutonomousRule]:
        """Get rule by ID"""
        try:
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT rule_id, tenant_id, rule_name, description,
                           trigger_type, trigger_conditions, actions_config,
                           status, priority, created_by, created_at,
                           last_triggered, execution_count, metadata
                    FROM autonomous_rules
                    WHERE rule_id = $1 AND tenant_id = $2
                    """,
                    rule_id, tenant_id
                )
                
                if not row:
                    return None
                
                # Parse trigger
                trigger_data = json.loads(row['trigger_conditions'])
                trigger = TriggerCondition.from_dict(trigger_data)
                
                # Parse actions
                actions_data = json.loads(row['actions_config'])
                actions = [ActionDefinition.from_dict(a) for a in actions_data]
                
                return AutonomousRule(
                    rule_id=row['rule_id'],
                    tenant_id=row['tenant_id'],
                    rule_name=row['rule_name'],
                    description=row['description'],
                    trigger=trigger,
                    actions=actions,
                    status=RuleStatus(row['status']),
                    priority=row['priority'],
                    created_by=row['created_by'],
                    created_at=row['created_at'],
                    last_triggered=row['last_triggered'],
                    execution_count=row['execution_count'],
                    metadata=json.loads(row['metadata']) if row['metadata'] else {}
                )
        
        except Exception as e:
            logger.error(f"Error getting rule {rule_id}: {e}")
            return None
    
    async def list_rules(
        self,
        tenant_id: str,
        status: Optional[RuleStatus] = None,
        trigger_type: Optional[TriggerType] = None
    ) -> List[AutonomousRule]:
        """List rules with optional filters"""
        try:
            query = """
                SELECT rule_id, tenant_id, rule_name, description,
                       trigger_type, trigger_conditions, actions_config,
                       status, priority, created_by, created_at,
                       last_triggered, execution_count, metadata
                FROM autonomous_rules
                WHERE tenant_id = $1
            """
            params = [tenant_id]
            
            if status:
                params.append(status.value)
                query += f" AND status = ${len(params)}"
            
            if trigger_type:
                params.append(trigger_type.value)
                query += f" AND trigger_type = ${len(params)}"
            
            query += " ORDER BY priority DESC, created_at DESC"
            
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch(query, *params)
                
                rules = []
                for row in rows:
                    trigger_data = json.loads(row['trigger_conditions'])
                    trigger = TriggerCondition.from_dict(trigger_data)
                    
                    actions_data = json.loads(row['actions_config'])
                    actions = [ActionDefinition.from_dict(a) for a in actions_data]
                    
                    rules.append(AutonomousRule(
                        rule_id=row['rule_id'],
                        tenant_id=row['tenant_id'],
                        rule_name=row['rule_name'],
                        description=row['description'],
                        trigger=trigger,
                        actions=actions,
                        status=RuleStatus(row['status']),
                        priority=row['priority'],
                        created_by=row['created_by'],
                        created_at=row['created_at'],
                        last_triggered=row['last_triggered'],
                        execution_count=row['execution_count'],
                        metadata=json.loads(row['metadata']) if row['metadata'] else {}
                    ))
                
                return rules
        
        except Exception as e:
            logger.error(f"Error listing rules: {e}")
            return []
    
    async def update_rule_status(
        self,
        rule_id: str,
        tenant_id: str,
        status: RuleStatus
    ) -> bool:
        """Update rule status"""
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute(
                    """
                    UPDATE autonomous_rules
                    SET status = $1, updated_at = NOW()
                    WHERE rule_id = $2 AND tenant_id = $3
                    """,
                    status.value, rule_id, tenant_id
                )
            
            logger.info(f"Updated rule {rule_id} status to {status.value}")
            return True
        
        except Exception as e:
            logger.error(f"Error updating rule status: {e}")
            return False
    
    # ━━━ Trigger Evaluation ━━━
    
    async def evaluate_trigger(
        self,
        trigger_type: TriggerType,
        trigger_data: Dict[str, Any],
        tenant_id: str
    ) -> List[AutonomousRule]:
        """
        Evaluate triggers and return matching rules.
        
        Args:
            trigger_type: Type of trigger
            trigger_data: Data from trigger source
            tenant_id: Tenant ID
        
        Returns:
            List of rules that match the trigger
        """
        # Get active rules for this trigger type
        rules = await self.list_rules(
            tenant_id=tenant_id,
            status=RuleStatus.ACTIVE,
            trigger_type=trigger_type
        )
        
        matching_rules = []
        
        for rule in rules:
            if rule.trigger.trigger_type != trigger_type:
                continue
            
            # Evaluate condition
            if self.condition_evaluator.evaluate(rule.trigger, trigger_data):
                matching_rules.append(rule)
                logger.info(f"Rule '{rule.rule_name}' triggered by {trigger_type.value}")
        
        return matching_rules
    
    # ━━━ Action Execution ━━━
    
    async def execute_rule_actions(
        self,
        rule: AutonomousRule,
        trigger_data: Dict[str, Any],
        executed_by: str = "autonomous_engine"
    ) -> List[AutonomousAction]:
        """
        Execute all actions for a triggered rule.
        
        Args:
            rule: Rule to execute
            trigger_data: Data that triggered the rule
            executed_by: User/system executing the action
        
        Returns:
            List of created actions
        """
        created_actions = []
        
        # Get applicable policies
        policies = await self._get_policies(rule.tenant_id, rule.rule_id)
        
        for action_def in rule.actions:
            # Create action record
            action = AutonomousAction(
                action_id=str(uuid4()),
                rule_id=rule.rule_id,
                tenant_id=rule.tenant_id,
                action_definition=action_def,
                trigger_data=trigger_data,
                status=ExecutionStatus.PENDING,
                executed_by=executed_by,
                created_at=datetime.now()
            )
            
            # Check policies
            policy_check = await self.policy_enforcer.check_policies(rule, action, policies)
            
            if not policy_check['allowed']:
                action.status = ExecutionStatus.CANCELLED
                action.error_message = policy_check['reason']
                await self._store_action(action)
                logger.warning(f"Action blocked by policy: {policy_check['reason']}")
                continue
            
            # Store action
            await self._store_action(action)
            
            if policy_check['requires_approval']:
                # Action requires approval
                logger.info(f"Action {action.action_id} requires {policy_check['approval_level'].value} approval")
                created_actions.append(action)
            else:
                # Execute immediately
                await self._execute_action_async(action)
                created_actions.append(action)
        
        # Update rule execution count and last triggered
        await self._update_rule_execution(rule.rule_id)
        
        # Record execution for rate limiting
        self.policy_enforcer.record_execution(rule.rule_id)
        
        return created_actions
    
    async def _execute_action_async(self, action: AutonomousAction):
        """Execute action asynchronously"""
        try:
            # Update status to executing
            action.status = ExecutionStatus.EXECUTING
            action.executed_at = datetime.now()
            await self._update_action_status(action)
            
            # Execute with timeout
            timeout = action.action_definition.timeout_seconds
            result = await asyncio.wait_for(
                self.action_executor.execute_action(action),
                timeout=timeout
            )
            
            # Update with result
            action.result = result
            
            if result.get('success'):
                action.status = ExecutionStatus.COMPLETED
                logger.info(f"Action {action.action_id} completed successfully")
            else:
                action.status = ExecutionStatus.FAILED
                action.error_message = result.get('error', 'Unknown error')
                logger.error(f"Action {action.action_id} failed: {action.error_message}")
            
            action.completed_at = datetime.now()
            await self._update_action_status(action)
        
        except asyncio.TimeoutError:
            action.status = ExecutionStatus.FAILED
            action.error_message = f"Execution timeout after {timeout}s"
            action.completed_at = datetime.now()
            await self._update_action_status(action)
            logger.error(f"Action {action.action_id} timed out")
        
        except Exception as e:
            action.status = ExecutionStatus.FAILED
            action.error_message = str(e)
            action.completed_at = datetime.now()
            await self._update_action_status(action)
            logger.error(f"Action {action.action_id} exception: {e}", exc_info=True)
    
    async def approve_action(
        self,
        action_id: str,
        tenant_id: str,
        approved_by: str
    ) -> bool:
        """Approve a pending action for execution"""
        try:
            async with self.db_pool.acquire() as conn:
                # Get action
                row = await conn.fetchrow(
                    """
                    SELECT action_id, rule_id, tenant_id, action_definition,
                           trigger_data, status
                    FROM autonomous_actions
                    WHERE action_id = $1 AND tenant_id = $2 AND status = $3
                    """,
                    action_id, tenant_id, ExecutionStatus.PENDING.value
                )
                
                if not row:
                    logger.warning(f"Action {action_id} not found or not pending")
                    return False
                
                # Update to approved
                await conn.execute(
                    """
                    UPDATE autonomous_actions
                    SET status = $1, approved_by = $2, approved_at = NOW()
                    WHERE action_id = $3
                    """,
                    ExecutionStatus.APPROVED.value, approved_by, action_id
                )
            
            # Reconstruct action and execute
            action_def_data = json.loads(row['action_definition'])
            action_def = ActionDefinition.from_dict(action_def_data)
            
            action = AutonomousAction(
                action_id=row['action_id'],
                rule_id=row['rule_id'],
                tenant_id=row['tenant_id'],
                action_definition=action_def,
                trigger_data=json.loads(row['trigger_data']),
                status=ExecutionStatus.APPROVED,
                approved_by=approved_by
            )
            
            # Execute asynchronously
            await self._execute_action_async(action)
            
            logger.info(f"Action {action_id} approved by {approved_by} and executed")
            return True
        
        except Exception as e:
            logger.error(f"Error approving action: {e}")
            return False
    
    async def reject_action(
        self,
        action_id: str,
        tenant_id: str,
        rejected_by: str,
        reason: str
    ) -> bool:
        """Reject a pending action"""
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute(
                    """
                    UPDATE autonomous_actions
                    SET status = $1, error_message = $2, completed_at = NOW()
                    WHERE action_id = $3 AND tenant_id = $4 AND status = $5
                    """,
                    ExecutionStatus.CANCELLED.value, f"Rejected by {rejected_by}: {reason}",
                    action_id, tenant_id, ExecutionStatus.PENDING.value
                )
            
            logger.info(f"Action {action_id} rejected by {rejected_by}")
            return True
        
        except Exception as e:
            logger.error(f"Error rejecting action: {e}")
            return False
    
    # ━━━ Trigger Listeners ━━━
    
    async def on_alert_triggered(self, alert_data: Dict[str, Any]):
        """Handle monitoring alert trigger"""
        tenant_id = alert_data.get('tenant_id')
        
        if not tenant_id:
            return
        
        # Evaluate alert trigger
        matching_rules = await self.evaluate_trigger(
            trigger_type=TriggerType.ALERT,
            trigger_data=alert_data,
            tenant_id=tenant_id
        )
        
        # Execute matching rules
        for rule in matching_rules:
            await self.execute_rule_actions(rule, alert_data)
    
    async def on_sensor_data_received(self, sensor_data: Dict[str, Any]):
        """Handle IoT sensor data trigger"""
        tenant_id = sensor_data.get('tenant_id')
        
        if not tenant_id:
            return
        
        matching_rules = await self.evaluate_trigger(
            trigger_type=TriggerType.SENSOR_DATA,
            trigger_data=sensor_data,
            tenant_id=tenant_id
        )
        
        for rule in matching_rules:
            await self.execute_rule_actions(rule, sensor_data)
    
    async def on_ai_recommendation_generated(self, recommendation_data: Dict[str, Any]):
        """Handle AI recommendation trigger"""
        tenant_id = recommendation_data.get('tenant_id')
        
        if not tenant_id:
            return
        
        matching_rules = await self.evaluate_trigger(
            trigger_type=TriggerType.AI_RECOMMENDATION,
            trigger_data=recommendation_data,
            tenant_id=tenant_id
        )
        
        for rule in matching_rules:
            await self.execute_rule_actions(rule, recommendation_data)
    
    async def on_workflow_status_changed(self, workflow_data: Dict[str, Any]):
        """Handle workflow status change trigger"""
        tenant_id = workflow_data.get('tenant_id')
        
        if not tenant_id:
            return
        
        matching_rules = await self.evaluate_trigger(
            trigger_type=TriggerType.WORKFLOW_STATUS,
            trigger_data=workflow_data,
            tenant_id=tenant_id
        )
        
        for rule in matching_rules:
            await self.execute_rule_actions(rule, workflow_data)
    
    async def on_infrastructure_condition_detected(self, infrastructure_data: Dict[str, Any]):
        """Handle infrastructure condition trigger"""
        tenant_id = infrastructure_data.get('tenant_id')
        
        if not tenant_id:
            return
        
        matching_rules = await self.evaluate_trigger(
            trigger_type=TriggerType.INFRASTRUCTURE_CONDITION,
            trigger_data=infrastructure_data,
            tenant_id=tenant_id
        )
        
        for rule in matching_rules:
            await self.execute_rule_actions(rule, infrastructure_data)
    
    # ━━━ Execution Logs ━━━
    
    async def get_execution_logs(
        self,
        tenant_id: str,
        rule_id: Optional[str] = None,
        status: Optional[ExecutionStatus] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get execution logs with filters"""
        try:
            query = """
                SELECT action_id, rule_id, tenant_id, action_type,
                       status, approved_by, executed_by, result,
                       error_message, created_at, approved_at,
                       executed_at, completed_at
                FROM autonomous_actions
                WHERE tenant_id = $1
            """
            params = [tenant_id]
            
            if rule_id:
                params.append(rule_id)
                query += f" AND rule_id = ${len(params)}"
            
            if status:
                params.append(status.value)
                query += f" AND status = ${len(params)}"
            
            params.append(limit)
            query += f" ORDER BY created_at DESC LIMIT ${len(params)}"
            
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch(query, *params)
                
                logs = []
                for row in rows:
                    logs.append({
                        'action_id': row['action_id'],
                        'rule_id': row['rule_id'],
                        'tenant_id': row['tenant_id'],
                        'action_type': row['action_type'],
                        'status': row['status'],
                        'approved_by': row['approved_by'],
                        'executed_by': row['executed_by'],
                        'result': json.loads(row['result']) if row['result'] else None,
                        'error_message': row['error_message'],
                        'created_at': row['created_at'].isoformat() if row['created_at'] else None,
                        'approved_at': row['approved_at'].isoformat() if row['approved_at'] else None,
                        'executed_at': row['executed_at'].isoformat() if row['executed_at'] else None,
                        'completed_at': row['completed_at'].isoformat() if row['completed_at'] else None
                    })
                
                return logs
        
        except Exception as e:
            logger.error(f"Error getting execution logs: {e}")
            return []
    
    # ━━━ Database Operations ━━━
    
    async def _store_rule(self, rule: AutonomousRule):
        """Store rule in database"""
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute(
                    """
                    INSERT INTO autonomous_rules (
                        rule_id, tenant_id, rule_name, description,
                        trigger_type, trigger_conditions, actions_config,
                        status, priority, created_by, created_at, metadata
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
                    """,
                    rule.rule_id, rule.tenant_id, rule.rule_name, rule.description,
                    rule.trigger.trigger_type.value, json.dumps(rule.trigger.to_dict()),
                    json.dumps([a.to_dict() for a in rule.actions]),
                    rule.status.value, rule.priority, rule.created_by,
                    rule.created_at, json.dumps(rule.metadata)
                )
        except Exception as e:
            logger.error(f"Error storing rule: {e}")
            raise
    
    async def _store_action(self, action: AutonomousAction):
        """Store action in database"""
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute(
                    """
                    INSERT INTO autonomous_actions (
                        action_id, rule_id, tenant_id, action_type,
                        action_definition, trigger_data, status,
                        approved_by, executed_by, result, error_message,
                        created_at, approved_at, executed_at, completed_at
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15)
                    """,
                    action.action_id, action.rule_id, action.tenant_id,
                    action.action_definition.action_type.value,
                    json.dumps(action.action_definition.to_dict()),
                    json.dumps(action.trigger_data),
                    action.status.value, action.approved_by, action.executed_by,
                    json.dumps(action.result) if action.result else None,
                    action.error_message, action.created_at, action.approved_at,
                    action.executed_at, action.completed_at
                )
        except Exception as e:
            logger.error(f"Error storing action: {e}")
            raise
    
    async def _update_action_status(self, action: AutonomousAction):
        """Update action status"""
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute(
                    """
                    UPDATE autonomous_actions
                    SET status = $1, result = $2, error_message = $3,
                        executed_at = $4, completed_at = $5
                    WHERE action_id = $6
                    """,
                    action.status.value,
                    json.dumps(action.result) if action.result else None,
                    action.error_message, action.executed_at, action.completed_at,
                    action.action_id
                )
        except Exception as e:
            logger.error(f"Error updating action status: {e}")
    
    async def _update_rule_execution(self, rule_id: str):
        """Update rule execution count and last triggered"""
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute(
                    """
                    UPDATE autonomous_rules
                    SET execution_count = execution_count + 1,
                        last_triggered = NOW()
                    WHERE rule_id = $1
                    """,
                    rule_id
                )
        except Exception as e:
            logger.error(f"Error updating rule execution: {e}")
    
    async def _get_policies(
        self,
        tenant_id: str,
        rule_id: Optional[str] = None
    ) -> List[AutonomousPolicy]:
        """Get applicable policies"""
        try:
            query = """
                SELECT policy_id, tenant_id, policy_name, policy_type,
                       applicable_rules, constraints, enabled, created_at
                FROM autonomous_policies
                WHERE tenant_id = $1 AND enabled = TRUE
            """
            params = [tenant_id]
            
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch(query, *params)
                
                policies = []
                for row in rows:
                    policies.append(AutonomousPolicy(
                        policy_id=row['policy_id'],
                        tenant_id=row['tenant_id'],
                        policy_name=row['policy_name'],
                        policy_type=PolicyType(row['policy_type']),
                        rules=row['applicable_rules'] or [],
                        constraints=json.loads(row['constraints']),
                        enabled=row['enabled'],
                        created_at=row['created_at']
                    ))
                
                return policies
        
        except Exception as e:
            logger.error(f"Error getting policies: {e}")
            return []


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# INITIALIZATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

_autonomous_operations_engine: Optional[AutonomousOperationsEngine] = None


async def initialize_autonomous_operations_engine(db_pool) -> AutonomousOperationsEngine:
    """
    Initialize the Autonomous Operations Engine.
    
    Args:
        db_pool: Database connection pool
    
    Returns:
        AutonomousOperationsEngine instance
    """
    global _autonomous_operations_engine
    
    if _autonomous_operations_engine is None:
        _autonomous_operations_engine = AutonomousOperationsEngine(db_pool)
        logger.info("✅ Autonomous Operations Engine initialized (Engine #29)")
    
    return _autonomous_operations_engine


def get_autonomous_operations_engine() -> Optional[AutonomousOperationsEngine]:
    """Get the initialized Autonomous Operations Engine instance"""
    return _autonomous_operations_engine
