"""
Digital Government Operations Engine
====================================

Manages infrastructure operations across municipalities and government agencies,
including operational activities, maintenance tasks, and repair workflows.

Author: Digital Employees System
Created: March 5, 2026
"""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
import json
from dataclasses import dataclass, asdict
import logging
import uuid

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# =============================================================================
# ENUMS AND CONSTANTS
# =============================================================================

class EntityType(str, Enum):
    """Types of government entities"""
    MUNICIPALITY = "MUNICIPALITY"
    NATIONAL_AGENCY = "NATIONAL_AGENCY"
    REGIONAL_AUTHORITY = "REGIONAL_AUTHORITY"
    INFRASTRUCTURE_OPERATOR = "INFRASTRUCTURE_OPERATOR"
    SERVICE_PROVIDER = "SERVICE_PROVIDER"
    REGULATORY_BODY = "REGULATORY_BODY"


class OperationType(str, Enum):
    """Types of infrastructure operations"""
    INCIDENT_RESPONSE = "INCIDENT_RESPONSE"
    MAINTENANCE = "MAINTENANCE"
    REPAIR = "REPAIR"
    INSPECTION = "INSPECTION"
    UPGRADE = "UPGRADE"
    EMERGENCY = "EMERGENCY"
    PLANNED_WORK = "PLANNED_WORK"


class IncidentType(str, Enum):
    """Types of infrastructure incidents"""
    FAILURE = "FAILURE"
    DAMAGE = "DAMAGE"
    HAZARD = "HAZARD"
    SERVICE_DISRUPTION = "SERVICE_DISRUPTION"
    SAFETY_ISSUE = "SAFETY_ISSUE"
    ENVIRONMENTAL_VIOLATION = "ENVIRONMENTAL_VIOLATION"
    CAPACITY_EXCEEDED = "CAPACITY_EXCEEDED"
    QUALITY_ISSUE = "QUALITY_ISSUE"


class TaskStatus(str, Enum):
    """Status of operational tasks"""
    PENDING = "PENDING"
    ASSIGNED = "ASSIGNED"
    IN_PROGRESS = "IN_PROGRESS"
    ON_HOLD = "ON_HOLD"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    FAILED = "FAILED"


class TaskPriority(str, Enum):
    """Priority levels for tasks"""
    CRITICAL = "CRITICAL"      # Immediate action required
    HIGH = "HIGH"              # Action within 24 hours
    MEDIUM = "MEDIUM"          # Action within 3-5 days
    LOW = "LOW"                # Action within 1-2 weeks
    ROUTINE = "ROUTINE"        # Scheduled maintenance


class WorkflowStage(str, Enum):
    """Stages in operational workflow"""
    REPORTED = "REPORTED"
    ASSESSED = "ASSESSED"
    PLANNED = "PLANNED"
    APPROVED = "APPROVED"
    EXECUTING = "EXECUTING"
    TESTING = "TESTING"
    COMPLETED = "COMPLETED"
    CLOSED = "CLOSED"


# Priority response time targets (in hours)
PRIORITY_RESPONSE_TIMES = {
    TaskPriority.CRITICAL: 1,      # 1 hour
    TaskPriority.HIGH: 4,          # 4 hours
    TaskPriority.MEDIUM: 24,       # 24 hours (1 day)
    TaskPriority.LOW: 72,          # 72 hours (3 days)
    TaskPriority.ROUTINE: 168      # 168 hours (1 week)
}


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class GovernmentEntity:
    """Government entity profile"""
    entity_id: str
    entity_name: str
    entity_type: EntityType
    region_id: Optional[int] = None
    region_name: Optional[str] = None
    
    # Contact information
    contact_person: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    
    # Capabilities
    service_areas: List[str] = None  # e.g., ['water', 'roads', 'sewer']
    operational_capacity: Dict[str, Any] = None  # staff, equipment, budget
    
    # Performance
    active_operations: int = 0
    completed_operations: int = 0
    average_response_time_hours: float = 0.0
    performance_score: float = 0.0  # 0-100
    
    # Status
    is_active: bool = True
    created_at: datetime = None
    updated_at: datetime = None


@dataclass
class InfrastructureOperation:
    """Infrastructure operation record"""
    operation_id: str
    operation_type: OperationType
    
    # Asset information
    asset_id: Optional[str] = None
    asset_category: Optional[str] = None
    region_id: Optional[int] = None
    location_description: Optional[str] = None
    
    # Incident details (if applicable)
    incident_type: Optional[IncidentType] = None
    incident_description: Optional[str] = None
    severity: Optional[TaskPriority] = None
    
    # Assignment
    assigned_entity_id: Optional[str] = None
    assigned_entity_name: Optional[str] = None
    assigned_to_person: Optional[str] = None
    
    # Workflow
    status: TaskStatus = TaskStatus.PENDING
    workflow_stage: WorkflowStage = WorkflowStage.REPORTED
    
    # Timeline
    reported_at: datetime = None
    assigned_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    target_completion: Optional[datetime] = None
    
    # Cost and resources
    estimated_cost: float = 0.0
    actual_cost: float = 0.0
    resources_required: List[str] = None
    
    # Integration data
    linked_alert_id: Optional[str] = None  # From early warning system
    linked_forecast_id: Optional[str] = None  # From infrastructure forecasting
    linked_conflict_id: Optional[str] = None  # From spatial conflict detection
    
    # Outcome
    resolution_summary: Optional[str] = None
    lessons_learned: Optional[str] = None
    
    created_at: datetime = None
    updated_at: datetime = None


@dataclass
class MaintenanceTask:
    """Maintenance task record"""
    task_id: str
    task_type: str  # 'preventive', 'corrective', 'predictive', 'emergency'
    task_description: str
    
    # Asset
    asset_id: str
    asset_name: str
    asset_category: str
    region_id: int
    
    # Priority
    priority: TaskPriority

    # Assignment (required — must precede optional fields)
    assigned_entity_id: str
    assigned_entity_name: str

    # Status (required — must precede optional fields)
    status: TaskStatus
    workflow_stage: WorkflowStage

    # Scheduling (optional)
    scheduled_date: Optional[datetime] = None
    deadline: Optional[datetime] = None
    assigned_technician: Optional[str] = None
    completion_percentage: int = 0
    
    # Work details
    estimated_duration_hours: float = 0.0
    actual_duration_hours: float = 0.0
    materials_required: List[Dict[str, Any]] = None
    equipment_required: List[str] = None
    
    # Cost
    estimated_cost: float = 0.0
    actual_cost: float = 0.0
    
    # Recurrence (for preventive maintenance)
    is_recurring: bool = False
    recurrence_interval_days: Optional[int] = None
    last_maintenance_date: Optional[datetime] = None
    next_maintenance_date: Optional[datetime] = None
    
    # Outcome
    work_completed: Optional[str] = None
    issues_found: List[str] = None
    recommendations: List[str] = None
    
    # Metadata
    created_by: str = "system"
    created_at: datetime = None
    updated_at: datetime = None
    completed_at: Optional[datetime] = None


@dataclass
class OperationalWorkflow:
    """Complete operational workflow from incident to resolution"""
    workflow_id: str
    workflow_name: str
    
    # Linked records
    operation_id: str
    related_tasks: List[str]  # List of task_ids
    
    # Stages with timestamps
    stage_history: List[Dict[str, Any]]  # [{stage, timestamp, notes}]
    current_stage: WorkflowStage
    
    # Approvals and sign-offs
    approvals_required: List[str]  # ['technical_manager', 'budget_officer']
    approvals_received: List[Dict[str, Any]]  # [{approver, timestamp, status}]
    
    # Performance metrics
    total_duration_hours: float = 0.0
    within_sla: bool = True
    sla_compliance_percentage: float = 100.0
    
    # Summary
    total_cost: float = 0.0
    resources_utilized: Dict[str, Any] = None
    outcome_rating: Optional[int] = None  # 1-5 scale
    
    created_at: datetime = None
    completed_at: Optional[datetime] = None


# =============================================================================
# ENTITY MANAGEMENT FUNCTIONS
# =============================================================================

async def register_government_entity(
    db_pool,
    entity_name: str,
    entity_type: EntityType,
    region_id: Optional[int] = None,
    service_areas: List[str] = None,
    contact_info: Dict[str, str] = None
) -> str:
    """
    Register a new government entity in the system
    """
    logger.info(f"Registering government entity: {entity_name} ({entity_type})")
    
    entity_id = str(uuid.uuid4())
    
    async with db_pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO government_entities (
                entity_id, entity_name, entity_type, region_id,
                service_areas, contact_person, contact_email, contact_phone,
                is_active, created_at
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
        """,
            entity_id,
            entity_name,
            entity_type.value,
            region_id,
            service_areas,
            contact_info.get('person') if contact_info else None,
            contact_info.get('email') if contact_info else None,
            contact_info.get('phone') if contact_info else None,
            True,
            datetime.now()
        )
    
    logger.info(f"Entity registered with ID: {entity_id}")
    return entity_id


async def get_government_entities(
    db_pool,
    entity_type: Optional[EntityType] = None,
    region_id: Optional[int] = None,
    is_active: bool = True
) -> List[GovernmentEntity]:
    """
    Retrieve government entities with optional filters
    """
    logger.info(f"Retrieving government entities (type={entity_type}, region={region_id})")
    
    async with db_pool.acquire() as conn:
        query = """
            SELECT 
                entity_id, entity_name, entity_type, region_id,
                service_areas, contact_person, contact_email, contact_phone,
                active_operations, completed_operations,
                average_response_time_hours, performance_score,
                is_active, created_at, updated_at
            FROM government_entities
            WHERE 1=1
        """
        params = []
        param_count = 1
        
        if entity_type:
            query += f" AND entity_type = ${param_count}"
            params.append(entity_type.value)
            param_count += 1
        
        if region_id:
            query += f" AND region_id = ${param_count}"
            params.append(region_id)
            param_count += 1
        
        query += f" AND is_active = ${param_count}"
        params.append(is_active)
        
        query += " ORDER BY entity_name"
        
        rows = await conn.fetch(query, *params)
        
        entities = [
            GovernmentEntity(
                entity_id=row['entity_id'],
                entity_name=row['entity_name'],
                entity_type=EntityType(row['entity_type']),
                region_id=row['region_id'],
                service_areas=row['service_areas'],
                contact_person=row['contact_person'],
                contact_email=row['contact_email'],
                contact_phone=row['contact_phone'],
                active_operations=row['active_operations'],
                completed_operations=row['completed_operations'],
                average_response_time_hours=float(row['average_response_time_hours']) if row['average_response_time_hours'] else 0.0,
                performance_score=float(row['performance_score']) if row['performance_score'] else 0.0,
                is_active=row['is_active'],
                created_at=row['created_at'],
                updated_at=row['updated_at']
            )
            for row in rows
        ]
    
    logger.info(f"Retrieved {len(entities)} entities")
    return entities


async def update_entity_performance(
    db_pool,
    entity_id: str
) -> None:
    """
    Update entity performance metrics based on operations
    """
    async with db_pool.acquire() as conn:
        # Calculate performance metrics
        metrics = await conn.fetchrow("""
            SELECT 
                COUNT(*) FILTER (WHERE status IN ('ASSIGNED', 'IN_PROGRESS')) as active_ops,
                COUNT(*) FILTER (WHERE status = 'COMPLETED') as completed_ops,
                AVG(EXTRACT(EPOCH FROM (completed_at - reported_at))/3600.0) 
                    FILTER (WHERE completed_at IS NOT NULL) as avg_response_hours
            FROM infrastructure_operations
            WHERE assigned_entity_id = $1
                AND created_at >= CURRENT_DATE - INTERVAL '90 days'
        """, entity_id)
        
        # Calculate performance score (0-100)
        # Based on: completion rate, response time, task success rate
        completed = metrics['completed_ops'] or 0
        active = metrics['active_ops'] or 0
        total = completed + active
        
        completion_rate = (completed / total * 100) if total > 0 else 0
        
        # Response time score (inverse relationship)
        avg_response = metrics['avg_response_hours'] or 24.0
        response_score = max(0, 100 - (avg_response / 24.0 * 50))  # 24 hours = 50% penalty
        
        # Overall performance score (weighted average)
        performance_score = (completion_rate * 0.6 + response_score * 0.4)
        
        # Update entity
        await conn.execute("""
            UPDATE government_entities
            SET active_operations = $2,
                completed_operations = $3,
                average_response_time_hours = $4,
                performance_score = $5,
                updated_at = $6
            WHERE entity_id = $1
        """,
            entity_id,
            active,
            completed,
            avg_response,
            performance_score,
            datetime.now()
        )


# =============================================================================
# OPERATIONS MANAGEMENT FUNCTIONS
# =============================================================================

async def create_infrastructure_operation(
    db_pool,
    operation_type: OperationType,
    asset_id: Optional[str],
    asset_category: Optional[str],
    region_id: Optional[int],
    incident_type: Optional[IncidentType] = None,
    incident_description: Optional[str] = None,
    severity: TaskPriority = TaskPriority.MEDIUM,
    linked_alert_id: Optional[str] = None
) -> str:
    """
    Create a new infrastructure operation
    """
    logger.info(f"Creating infrastructure operation: {operation_type} for asset {asset_id}")
    
    operation_id = str(uuid.uuid4())
    
    # Calculate target completion based on priority
    response_hours = PRIORITY_RESPONSE_TIMES.get(severity, 24)
    target_completion = datetime.now() + timedelta(hours=response_hours)
    
    async with db_pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO infrastructure_operations (
                operation_id, operation_type, asset_id, asset_category,
                region_id, incident_type, incident_description, severity,
                status, workflow_stage, reported_at, target_completion,
                linked_alert_id, created_at
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
        """,
            operation_id,
            operation_type.value,
            asset_id,
            asset_category,
            region_id,
            incident_type.value if incident_type else None,
            incident_description,
            severity.value,
            TaskStatus.PENDING.value,
            WorkflowStage.REPORTED.value,
            datetime.now(),
            target_completion,
            linked_alert_id,
            datetime.now()
        )
    
    logger.info(f"Operation created with ID: {operation_id}")
    return operation_id


async def assign_operation_to_entity(
    db_pool,
    operation_id: str,
    entity_id: str,
    assigned_to_person: Optional[str] = None
) -> bool:
    """
    Assign an operation to a government entity
    """
    logger.info(f"Assigning operation {operation_id} to entity {entity_id}")
    
    async with db_pool.acquire() as conn:
        # Get entity info
        entity = await conn.fetchrow("""
            SELECT entity_name FROM government_entities WHERE entity_id = $1
        """, entity_id)
        
        if not entity:
            logger.error(f"Entity {entity_id} not found")
            return False
        
        # Update operation
        result = await conn.execute("""
            UPDATE infrastructure_operations
            SET assigned_entity_id = $2,
                assigned_entity_name = $3,
                assigned_to_person = $4,
                status = $5,
                workflow_stage = $6,
                assigned_at = $7,
                updated_at = $7
            WHERE operation_id = $1
        """,
            operation_id,
            entity_id,
            entity['entity_name'],
            assigned_to_person,
            TaskStatus.ASSIGNED.value,
            WorkflowStage.ASSESSED.value,
            datetime.now()
        )
        
        # Update entity performance
        await update_entity_performance(db_pool, entity_id)
    
    logger.info(f"Operation assigned to {entity['entity_name']}")
    return True


async def update_operation_status(
    db_pool,
    operation_id: str,
    status: TaskStatus,
    workflow_stage: Optional[WorkflowStage] = None,
    resolution_summary: Optional[str] = None,
    actual_cost: Optional[float] = None
) -> bool:
    """
    Update operation status and workflow stage
    """
    logger.info(f"Updating operation {operation_id} to status {status}")
    
    async with db_pool.acquire() as conn:
        updates = []
        params = [operation_id]
        param_count = 2
        
        updates.append(f"status = ${param_count}")
        params.append(status.value)
        param_count += 1
        
        if workflow_stage:
            updates.append(f"workflow_stage = ${param_count}")
            params.append(workflow_stage.value)
            param_count += 1
        
        if status == TaskStatus.IN_PROGRESS:
            updates.append(f"started_at = ${param_count}")
            params.append(datetime.now())
            param_count += 1
        
        if status == TaskStatus.COMPLETED:
            updates.append(f"completed_at = ${param_count}")
            params.append(datetime.now())
            param_count += 1
            
            if resolution_summary:
                updates.append(f"resolution_summary = ${param_count}")
                params.append(resolution_summary)
                param_count += 1
        
        if actual_cost is not None:
            updates.append(f"actual_cost = ${param_count}")
            params.append(actual_cost)
            param_count += 1
        
        updates.append(f"updated_at = ${param_count}")
        params.append(datetime.now())
        
        query = f"""
            UPDATE infrastructure_operations
            SET {', '.join(updates)}
            WHERE operation_id = $1
        """
        
        result = await conn.execute(query, *params)
        
        # If completed, update entity performance
        if status == TaskStatus.COMPLETED:
            entity_id = await conn.fetchval("""
                SELECT assigned_entity_id FROM infrastructure_operations WHERE operation_id = $1
            """, operation_id)
            
            if entity_id:
                await update_entity_performance(db_pool, entity_id)
    
    logger.info(f"Operation status updated")
    return True


async def get_infrastructure_operations(
    db_pool,
    entity_id: Optional[str] = None,
    region_id: Optional[int] = None,
    status: Optional[TaskStatus] = None,
    priority: Optional[TaskPriority] = None,
    operation_type: Optional[OperationType] = None,
    limit: int = 100
) -> List[InfrastructureOperation]:
    """
    Retrieve infrastructure operations with filters
    """
    logger.info("Retrieving infrastructure operations")
    
    async with db_pool.acquire() as conn:
        query = """
            SELECT 
                operation_id, operation_type, asset_id, asset_category,
                region_id, location_description, incident_type, incident_description,
                severity, assigned_entity_id, assigned_entity_name, assigned_to_person,
                status, workflow_stage, reported_at, assigned_at, started_at,
                completed_at, target_completion, estimated_cost, actual_cost,
                linked_alert_id, linked_forecast_id, resolution_summary,
                created_at, updated_at
            FROM infrastructure_operations
            WHERE 1=1
        """
        params = []
        param_count = 1
        
        if entity_id:
            query += f" AND assigned_entity_id = ${param_count}"
            params.append(entity_id)
            param_count += 1
        
        if region_id:
            query += f" AND region_id = ${param_count}"
            params.append(region_id)
            param_count += 1
        
        if status:
            query += f" AND status = ${param_count}"
            params.append(status.value)
            param_count += 1
        
        if priority:
            query += f" AND severity = ${param_count}"
            params.append(priority.value)
            param_count += 1
        
        if operation_type:
            query += f" AND operation_type = ${param_count}"
            params.append(operation_type.value)
            param_count += 1
        
        query += f" ORDER BY reported_at DESC LIMIT ${param_count}"
        params.append(limit)
        
        rows = await conn.fetch(query, *params)
        
        operations = [
            InfrastructureOperation(
                operation_id=row['operation_id'],
                operation_type=OperationType(row['operation_type']),
                asset_id=row['asset_id'],
                asset_category=row['asset_category'],
                region_id=row['region_id'],
                location_description=row['location_description'],
                incident_type=IncidentType(row['incident_type']) if row['incident_type'] else None,
                incident_description=row['incident_description'],
                severity=TaskPriority(row['severity']) if row['severity'] else None,
                assigned_entity_id=row['assigned_entity_id'],
                assigned_entity_name=row['assigned_entity_name'],
                assigned_to_person=row['assigned_to_person'],
                status=TaskStatus(row['status']),
                workflow_stage=WorkflowStage(row['workflow_stage']),
                reported_at=row['reported_at'],
                assigned_at=row['assigned_at'],
                started_at=row['started_at'],
                completed_at=row['completed_at'],
                target_completion=row['target_completion'],
                estimated_cost=float(row['estimated_cost']) if row['estimated_cost'] else 0.0,
                actual_cost=float(row['actual_cost']) if row['actual_cost'] else 0.0,
                linked_alert_id=row['linked_alert_id'],
                linked_forecast_id=row['linked_forecast_id'],
                resolution_summary=row['resolution_summary'],
                created_at=row['created_at'],
                updated_at=row['updated_at']
            )
            for row in rows
        ]
    
    logger.info(f"Retrieved {len(operations)} operations")
    return operations


# =============================================================================
# MAINTENANCE TASK MANAGEMENT
# =============================================================================

async def create_maintenance_task(
    db_pool,
    task_type: str,
    task_description: str,
    asset_id: str,
    asset_name: str,
    asset_category: str,
    region_id: int,
    priority: TaskPriority,
    assigned_entity_id: str,
    scheduled_date: Optional[datetime] = None,
    deadline: Optional[datetime] = None,
    is_recurring: bool = False,
    recurrence_interval_days: Optional[int] = None
) -> str:
    """
    Create a new maintenance task
    """
    logger.info(f"Creating maintenance task for asset {asset_id}")
    
    task_id = str(uuid.uuid4())
    
    async with db_pool.acquire() as conn:
        # Get entity name
        entity = await conn.fetchrow("""
            SELECT entity_name FROM government_entities WHERE entity_id = $1
        """, assigned_entity_id)
        
        entity_name = entity['entity_name'] if entity else 'Unknown'
        
        # Calculate next maintenance date for recurring tasks
        next_maintenance = None
        if is_recurring and recurrence_interval_days:
            next_maintenance = (scheduled_date or datetime.now()) + timedelta(days=recurrence_interval_days)
        
        await conn.execute("""
            INSERT INTO maintenance_tasks (
                task_id, task_type, task_description, asset_id, asset_name,
                asset_category, region_id, priority, scheduled_date, deadline,
                assigned_entity_id, assigned_entity_name, status, workflow_stage,
                is_recurring, recurrence_interval_days, next_maintenance_date,
                created_at
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17, $18)
        """,
            task_id, task_type, task_description, asset_id, asset_name,
            asset_category, region_id, priority.value, scheduled_date, deadline,
            assigned_entity_id, entity_name, TaskStatus.PENDING.value,
            WorkflowStage.PLANNED.value, is_recurring, recurrence_interval_days,
            next_maintenance, datetime.now()
        )
    
    logger.info(f"Maintenance task created with ID: {task_id}")
    return task_id


async def update_maintenance_task(
    db_pool,
    task_id: str,
    status: Optional[TaskStatus] = None,
    completion_percentage: Optional[int] = None,
    actual_duration_hours: Optional[float] = None,
    actual_cost: Optional[float] = None,
    work_completed: Optional[str] = None,
    issues_found: Optional[List[str]] = None,
    recommendations: Optional[List[str]] = None
) -> bool:
    """
    Update maintenance task progress and details
    """
    logger.info(f"Updating maintenance task {task_id}")
    
    async with db_pool.acquire() as conn:
        updates = []
        params = [task_id]
        param_count = 2
        
        if status:
            updates.append(f"status = ${param_count}")
            params.append(status.value)
            param_count += 1
            
            if status == TaskStatus.COMPLETED:
                updates.append(f"completed_at = ${param_count}")
                params.append(datetime.now())
                param_count += 1
        
        if completion_percentage is not None:
            updates.append(f"completion_percentage = ${param_count}")
            params.append(completion_percentage)
            param_count += 1
        
        if actual_duration_hours is not None:
            updates.append(f"actual_duration_hours = ${param_count}")
            params.append(actual_duration_hours)
            param_count += 1
        
        if actual_cost is not None:
            updates.append(f"actual_cost = ${param_count}")
            params.append(actual_cost)
            param_count += 1
        
        if work_completed:
            updates.append(f"work_completed = ${param_count}")
            params.append(work_completed)
            param_count += 1
        
        if issues_found:
            updates.append(f"issues_found = ${param_count}")
            params.append(issues_found)
            param_count += 1
        
        if recommendations:
            updates.append(f"recommendations = ${param_count}")
            params.append(recommendations)
            param_count += 1
        
        updates.append(f"updated_at = ${param_count}")
        params.append(datetime.now())
        
        query = f"""
            UPDATE maintenance_tasks
            SET {', '.join(updates)}
            WHERE task_id = $1
        """
        
        await conn.execute(query, *params)
        
        # If recurring task completed, create next occurrence
        if status == TaskStatus.COMPLETED:
            task = await conn.fetchrow("""
                SELECT is_recurring, recurrence_interval_days, next_maintenance_date,
                       task_type, task_description, asset_id, asset_name, asset_category,
                       region_id, priority, assigned_entity_id
                FROM maintenance_tasks
                WHERE task_id = $1
            """, task_id)
            
            if task and task['is_recurring'] and task['recurrence_interval_days']:
                # Create next occurrence
                next_task_id = await create_maintenance_task(
                    db_pool,
                    task_type=task['task_type'],
                    task_description=task['task_description'],
                    asset_id=task['asset_id'],
                    asset_name=task['asset_name'],
                    asset_category=task['asset_category'],
                    region_id=task['region_id'],
                    priority=TaskPriority(task['priority']),
                    assigned_entity_id=task['assigned_entity_id'],
                    scheduled_date=task['next_maintenance_date'],
                    is_recurring=True,
                    recurrence_interval_days=task['recurrence_interval_days']
                )
                logger.info(f"Created next recurring task: {next_task_id}")
    
    logger.info("Maintenance task updated")
    return True


async def get_maintenance_tasks(
    db_pool,
    entity_id: Optional[str] = None,
    asset_id: Optional[str] = None,
    status: Optional[TaskStatus] = None,
    priority: Optional[TaskPriority] = None,
    overdue: bool = False,
    limit: int = 100
) -> List[MaintenanceTask]:
    """
    Retrieve maintenance tasks with filters
    """
    logger.info("Retrieving maintenance tasks")
    
    async with db_pool.acquire() as conn:
        query = """
            SELECT 
                task_id, task_type, task_description, asset_id, asset_name,
                asset_category, region_id, priority, scheduled_date, deadline,
                assigned_entity_id, assigned_entity_name, assigned_technician,
                status, workflow_stage, completion_percentage,
                estimated_duration_hours, actual_duration_hours,
                estimated_cost, actual_cost, is_recurring, recurrence_interval_days,
                last_maintenance_date, next_maintenance_date, work_completed,
                issues_found, recommendations, created_at, updated_at, completed_at
            FROM maintenance_tasks
            WHERE 1=1
        """
        params = []
        param_count = 1
        
        if entity_id:
            query += f" AND assigned_entity_id = ${param_count}"
            params.append(entity_id)
            param_count += 1
        
        if asset_id:
            query += f" AND asset_id = ${param_count}"
            params.append(asset_id)
            param_count += 1
        
        if status:
            query += f" AND status = ${param_count}"
            params.append(status.value)
            param_count += 1
        
        if priority:
            query += f" AND priority = ${param_count}"
            params.append(priority.value)
            param_count += 1
        
        if overdue:
            query += f" AND deadline < ${param_count} AND status NOT IN ('COMPLETED', 'CANCELLED')"
            params.append(datetime.now())
            param_count += 1
        
        query += f" ORDER BY scheduled_date DESC, priority DESC LIMIT ${param_count}"
        params.append(limit)
        
        rows = await conn.fetch(query, *params)
        
        tasks = [
            MaintenanceTask(
                task_id=row['task_id'],
                task_type=row['task_type'],
                task_description=row['task_description'],
                asset_id=row['asset_id'],
                asset_name=row['asset_name'],
                asset_category=row['asset_category'],
                region_id=row['region_id'],
                priority=TaskPriority(row['priority']),
                scheduled_date=row['scheduled_date'],
                deadline=row['deadline'],
                assigned_entity_id=row['assigned_entity_id'],
                assigned_entity_name=row['assigned_entity_name'],
                assigned_technician=row['assigned_technician'],
                status=TaskStatus(row['status']),
                workflow_stage=WorkflowStage(row['workflow_stage']),
                completion_percentage=row['completion_percentage'],
                estimated_duration_hours=float(row['estimated_duration_hours']) if row['estimated_duration_hours'] else 0.0,
                actual_duration_hours=float(row['actual_duration_hours']) if row['actual_duration_hours'] else 0.0,
                estimated_cost=float(row['estimated_cost']) if row['estimated_cost'] else 0.0,
                actual_cost=float(row['actual_cost']) if row['actual_cost'] else 0.0,
                is_recurring=row['is_recurring'],
                recurrence_interval_days=row['recurrence_interval_days'],
                last_maintenance_date=row['last_maintenance_date'],
                next_maintenance_date=row['next_maintenance_date'],
                work_completed=row['work_completed'],
                issues_found=row['issues_found'],
                recommendations=row['recommendations'],
                created_at=row['created_at'],
                updated_at=row['updated_at'],
                completed_at=row['completed_at']
            )
            for row in rows
        ]
    
    logger.info(f"Retrieved {len(tasks)} maintenance tasks")
    return tasks


# =============================================================================
# INTEGRATION FUNCTIONS
# =============================================================================

async def create_operation_from_alert(
    db_pool,
    alert_id: str
) -> Optional[str]:
    """
    Create infrastructure operation from early warning alert
    """
    logger.info(f"Creating operation from alert {alert_id}")
    
    async with db_pool.acquire() as conn:
        # Get alert details
        alert = await conn.fetchrow("""
            SELECT 
                asset_id, infrastructure_category, region_id,
                alert_type, severity, risk_score, description
            FROM early_warning_alerts
            WHERE alert_id = $1
        """, alert_id)
        
        if not alert:
            logger.error(f"Alert {alert_id} not found")
            return None
        
        # Map alert severity to task priority
        severity_map = {
            'CRITICAL': TaskPriority.CRITICAL,
            'HIGH': TaskPriority.HIGH,
            'MEDIUM': TaskPriority.MEDIUM,
            'LOW': TaskPriority.LOW
        }
        priority = severity_map.get(alert['severity'], TaskPriority.MEDIUM)
        
        # Create operation
        operation_id = await create_infrastructure_operation(
            db_pool,
            operation_type=OperationType.INCIDENT_RESPONSE,
            asset_id=alert['asset_id'],
            asset_category=alert['infrastructure_category'],
            region_id=alert['region_id'],
            incident_type=IncidentType.HAZARD,
            incident_description=alert['description'],
            severity=priority,
            linked_alert_id=alert_id
        )
        
        logger.info(f"Created operation {operation_id} from alert {alert_id}")
        return operation_id


async def create_operation_from_forecast(
    db_pool,
    forecast_id: str
) -> Optional[str]:
    """
    Create preventive maintenance operation from infrastructure forecast
    """
    logger.info(f"Creating operation from forecast {forecast_id}")
    
    async with db_pool.acquire() as conn:
        # Get forecast details
        forecast = await conn.fetchrow("""
            SELECT 
                asset_id, infrastructure_category, region_id,
                failure_probability, estimated_failure_date, risk_score
            FROM infrastructure_forecasts
            WHERE forecast_id = $1
        """, forecast_id)
        
        if not forecast:
            logger.error(f"Forecast {forecast_id} not found")
            return None
        
        # Determine priority based on failure probability
        if forecast['failure_probability'] > 0.8:
            priority = TaskPriority.CRITICAL
        elif forecast['failure_probability'] > 0.6:
            priority = TaskPriority.HIGH
        elif forecast['failure_probability'] > 0.4:
            priority = TaskPriority.MEDIUM
        else:
            priority = TaskPriority.LOW
        
        # Create operation
        operation_id = await create_infrastructure_operation(
            db_pool,
            operation_type=OperationType.MAINTENANCE,
            asset_id=forecast['asset_id'],
            asset_category=forecast['infrastructure_category'],
            region_id=forecast['region_id'],
            incident_description=f"Preventive maintenance due to high failure probability ({forecast['failure_probability']:.1%})",
            severity=priority,
            linked_alert_id=None
        )
        
        # Link forecast to operation
        await conn.execute("""
            UPDATE infrastructure_operations
            SET linked_forecast_id = $2
            WHERE operation_id = $1
        """, operation_id, forecast_id)
        
        logger.info(f"Created operation {operation_id} from forecast {forecast_id}")
        return operation_id


# =============================================================================
# REPORTING AND ANALYTICS
# =============================================================================

async def get_operational_summary(
    db_pool,
    entity_id: Optional[str] = None,
    region_id: Optional[int] = None,
    time_period_days: int = 30
) -> Dict[str, Any]:
    """
    Get operational summary and performance metrics
    """
    logger.info("Generating operational summary")
    
    async with db_pool.acquire() as conn:
        query_filter = "WHERE created_at >= CURRENT_DATE - $1::INTEGER * INTERVAL '1 day'"
        params = [time_period_days]
        param_count = 2
        
        if entity_id:
            query_filter += f" AND assigned_entity_id = ${param_count}"
            params.append(entity_id)
            param_count += 1
        
        if region_id:
            query_filter += f" AND region_id = ${param_count}"
            params.append(region_id)
        
        # Operations summary
        ops_summary = await conn.fetchrow(f"""
            SELECT 
                COUNT(*) as total_operations,
                COUNT(*) FILTER (WHERE status = 'PENDING') as pending,
                COUNT(*) FILTER (WHERE status = 'ASSIGNED') as assigned,
                COUNT(*) FILTER (WHERE status = 'IN_PROGRESS') as in_progress,
                COUNT(*) FILTER (WHERE status = 'COMPLETED') as completed,
                COUNT(*) FILTER (WHERE severity = 'CRITICAL') as critical_priority,
                AVG(EXTRACT(EPOCH FROM (completed_at - reported_at))/3600.0)
                    FILTER (WHERE completed_at IS NOT NULL) as avg_response_hours,
                AVG(actual_cost) FILTER (WHERE actual_cost > 0) as avg_cost
            FROM infrastructure_operations
            {query_filter}
        """, *params)
        
        # Maintenance tasks summary
        tasks_summary = await conn.fetchrow(f"""
            SELECT 
                COUNT(*) as total_tasks,
                COUNT(*) FILTER (WHERE status = 'COMPLETED') as completed_tasks,
                COUNT(*) FILTER (WHERE deadline < CURRENT_TIMESTAMP AND status NOT IN ('COMPLETED', 'CANCELLED')) as overdue_tasks,
                AVG(actual_cost) FILTER (WHERE actual_cost > 0) as avg_task_cost
            FROM maintenance_tasks
            {query_filter}
        """, *params)
        
        summary = {
            "period_days": time_period_days,
            "operations": {
                "total": ops_summary['total_operations'],
                "pending": ops_summary['pending'],
                "assigned": ops_summary['assigned'],
                "in_progress": ops_summary['in_progress'],
                "completed": ops_summary['completed'],
                "critical_priority": ops_summary['critical_priority'],
                "avg_response_hours": float(ops_summary['avg_response_hours']) if ops_summary['avg_response_hours'] else 0.0,
                "avg_cost": float(ops_summary['avg_cost']) if ops_summary['avg_cost'] else 0.0
            },
            "maintenance": {
                "total_tasks": tasks_summary['total_tasks'],
                "completed_tasks": tasks_summary['completed_tasks'],
                "overdue_tasks": tasks_summary['overdue_tasks'],
                "avg_task_cost": float(tasks_summary['avg_task_cost']) if tasks_summary['avg_task_cost'] else 0.0
            }
        }
    
    logger.info("Operational summary generated")
    return summary


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def calculate_sla_compliance(
    reported_at: datetime,
    completed_at: Optional[datetime],
    target_hours: int
) -> Tuple[bool, float]:
    """
    Calculate SLA compliance for an operation
    """
    if not completed_at:
        # Still in progress
        elapsed = datetime.now() - reported_at
        elapsed_hours = elapsed.total_seconds() / 3600
        return elapsed_hours <= target_hours, (elapsed_hours / target_hours * 100)
    
    elapsed = completed_at - reported_at
    elapsed_hours = elapsed.total_seconds() / 3600
    within_sla = elapsed_hours <= target_hours
    compliance_pct = min(100, (target_hours / elapsed_hours * 100))
    
    return within_sla, compliance_pct


# =============================================================================
# TESTING
# =============================================================================

if __name__ == "__main__":
    print("Digital Government Operations Engine")
    print("=" * 60)
    print("This module manages infrastructure operations across")
    print("municipalities and government agencies.")
    print()
    print("Key Functions:")
    print("  - register_government_entity()")
    print("  - create_infrastructure_operation()")
    print("  - create_maintenance_task()")
    print("  - assign_operation_to_entity()")
    print("  - update_operation_status()")
    print("  - create_operation_from_alert()")
    print("  - get_operational_summary()")
