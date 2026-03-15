"""
=============================================================================
Digital Government Operations Router
=============================================================================
Description: FastAPI router for managing infrastructure operations across
             government entities, including incident response, maintenance
             tasks, and operational workflows
Author: Digital Employees System
Created: March 5, 2026
=============================================================================
"""

from fastapi import APIRouter, HTTPException, Query, Path, Body
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from enum import Enum
import logging

# Import the government operations engine
import sys
sys.path.append('..')
from government_operations_engine import (
    EntityType, OperationType, IncidentType, TaskStatus, TaskPriority, WorkflowStage,
    register_government_entity, get_government_entities, update_entity_performance,
    create_infrastructure_operation, assign_operation_to_entity,
    update_operation_status, get_infrastructure_operations,
    create_maintenance_task, update_maintenance_task, get_maintenance_tasks,
    create_operation_from_alert, create_operation_from_forecast,
    get_operational_summary
)
from utils.db_helpers import get_db_pool

logger = logging.getLogger(__name__)
router = APIRouter()

# =============================================================================
# PYDANTIC MODELS - REQUEST
# =============================================================================

class EntityRegistrationRequest(BaseModel):
    """Request model for registering a new government entity"""
    entity_name: str = Field(..., min_length=1, max_length=200, description="Entity name")
    entity_type: str = Field(..., description="Entity type (MUNICIPALITY, NATIONAL_AGENCY, etc.)")
    region_id: int = Field(..., gt=0, description="Region ID")
    service_areas: List[str] = Field(default=[], description="Service areas covered")
    contact_person: Optional[str] = Field(None, max_length=150, description="Contact person name")
    contact_email: Optional[str] = Field(None, max_length=150, description="Contact email")
    contact_phone: Optional[str] = Field(None, max_length=50, description="Contact phone")
    staff_count: Optional[int] = Field(0, ge=0, description="Number of staff")
    annual_budget: Optional[float] = Field(0, ge=0, description="Annual budget")
    
    @validator('entity_type')
    def validate_entity_type(cls, v):
        valid_types = ['MUNICIPALITY', 'NATIONAL_AGENCY', 'REGIONAL_AUTHORITY',
                       'INFRASTRUCTURE_OPERATOR', 'SERVICE_PROVIDER', 'REGULATORY_BODY']
        if v not in valid_types:
            raise ValueError(f"Invalid entity_type. Must be one of: {', '.join(valid_types)}")
        return v

class OperationCreateRequest(BaseModel):
    """Request model for creating an infrastructure operation"""
    operation_type: str = Field(..., description="Operation type (INCIDENT_RESPONSE, MAINTENANCE, etc.)")
    asset_id: str = Field(..., min_length=1, description="Asset ID")
    asset_name: Optional[str] = Field(None, description="Asset name")
    asset_category: str = Field(..., description="Asset category")
    region_id: int = Field(..., gt=0, description="Region ID")
    location_description: Optional[str] = Field(None, description="Location description")
    incident_type: Optional[str] = Field(None, description="Incident type (FAILURE, DAMAGE, etc.)")
    incident_description: Optional[str] = Field(None, description="Incident description")
    severity: str = Field(default="MEDIUM", description="Severity level")
    linked_alert_id: Optional[str] = Field(None, description="Linked alert ID")
    linked_forecast_id: Optional[str] = Field(None, description="Linked forecast ID")
    
    @validator('operation_type')
    def validate_operation_type(cls, v):
        valid_types = ['INCIDENT_RESPONSE', 'MAINTENANCE', 'REPAIR', 'INSPECTION',
                       'UPGRADE', 'EMERGENCY', 'PLANNED_WORK']
        if v not in valid_types:
            raise ValueError(f"Invalid operation_type. Must be one of: {', '.join(valid_types)}")
        return v
    
    @validator('severity')
    def validate_severity(cls, v):
        valid_severities = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'ROUTINE']
        if v not in valid_severities:
            raise ValueError(f"Invalid severity. Must be one of: {', '.join(valid_severities)}")
        return v

class OperationAssignmentRequest(BaseModel):
    """Request model for assigning an operation to an entity"""
    entity_id: str = Field(..., description="Entity ID to assign operation to")
    assigned_to_person: Optional[str] = Field(None, max_length=150, description="Person responsible")

class OperationUpdateRequest(BaseModel):
    """Request model for updating operation status"""
    status: Optional[str] = Field(None, description="New status")
    workflow_stage: Optional[str] = Field(None, description="New workflow stage")
    resolution_summary: Optional[str] = Field(None, description="Resolution summary")
    actual_cost: Optional[float] = Field(None, ge=0, description="Actual cost")
    
    @validator('status')
    def validate_status(cls, v):
        if v is None:
            return v
        valid_statuses = ['PENDING', 'ASSIGNED', 'IN_PROGRESS', 'ON_HOLD',
                         'COMPLETED', 'CANCELLED', 'FAILED']
        if v not in valid_statuses:
            raise ValueError(f"Invalid status. Must be one of: {', '.join(valid_statuses)}")
        return v

class MaintenanceTaskCreateRequest(BaseModel):
    """Request model for creating a maintenance task"""
    task_type: str = Field(..., description="Task type (preventive, corrective, predictive, emergency)")
    task_description: str = Field(..., min_length=1, description="Task description")
    asset_id: str = Field(..., min_length=1, description="Asset ID")
    asset_name: str = Field(..., min_length=1, description="Asset name")
    asset_category: str = Field(..., description="Asset category")
    region_id: int = Field(..., gt=0, description="Region ID")
    priority: str = Field(default="MEDIUM", description="Priority level")
    assigned_entity_id: Optional[str] = Field(None, description="Assigned entity ID")
    scheduled_date: Optional[datetime] = Field(None, description="Scheduled date")
    deadline: Optional[datetime] = Field(None, description="Deadline")
    is_recurring: bool = Field(default=False, description="Whether task recurs")
    recurrence_interval_days: Optional[int] = Field(None, ge=1, description="Days between recurrences")
    estimated_duration_hours: Optional[float] = Field(None, ge=0, description="Estimated duration in hours")
    estimated_cost: Optional[float] = Field(None, ge=0, description="Estimated cost")
    
    @validator('task_type')
    def validate_task_type(cls, v):
        valid_types = ['preventive', 'corrective', 'predictive', 'emergency']
        if v not in valid_types:
            raise ValueError(f"Invalid task_type. Must be one of: {', '.join(valid_types)}")
        return v
    
    @validator('priority')
    def validate_priority(cls, v):
        valid_priorities = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'ROUTINE']
        if v not in valid_priorities:
            raise ValueError(f"Invalid priority. Must be one of: {', '.join(valid_priorities)}")
        return v

class MaintenanceTaskUpdateRequest(BaseModel):
    """Request model for updating a maintenance task"""
    status: Optional[str] = Field(None, description="New status")
    completion_percentage: Optional[int] = Field(None, ge=0, le=100, description="Completion percentage")
    actual_duration_hours: Optional[float] = Field(None, ge=0, description="Actual duration in hours")
    actual_cost: Optional[float] = Field(None, ge=0, description="Actual cost")
    work_completed: Optional[str] = Field(None, description="Work completed description")
    issues_found: Optional[List[str]] = Field(None, description="Issues found during work")
    recommendations: Optional[List[str]] = Field(None, description="Recommendations")
    
    @validator('status')
    def validate_status(cls, v):
        if v is None:
            return v
        valid_statuses = ['PENDING', 'ASSIGNED', 'IN_PROGRESS', 'ON_HOLD',
                         'COMPLETED', 'CANCELLED', 'FAILED']
        if v not in valid_statuses:
            raise ValueError(f"Invalid status. Must be one of: {', '.join(valid_statuses)}")
        return v

# =============================================================================
# PYDANTIC MODELS - RESPONSE
# =============================================================================

class EntityResponse(BaseModel):
    """Response model for a government entity"""
    entity_id: str
    entity_name: str
    entity_type: str
    region_id: int
    region_name: Optional[str] = None
    service_areas: List[str] = []
    contact_person: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    active_operations: int = 0
    completed_operations: int = 0
    average_response_time_hours: float = 0.0
    performance_score: float = 0.0
    is_active: bool = True
    created_at: datetime

class EntityListResponse(BaseModel):
    """Response model for list of entities"""
    entities: List[EntityResponse]
    total: int

class OperationResponse(BaseModel):
    """Response model for an infrastructure operation"""
    operation_id: str
    operation_type: str
    asset_id: str
    asset_name: Optional[str] = None
    asset_category: str
    region_id: int
    location_description: Optional[str] = None
    incident_type: Optional[str] = None
    incident_description: Optional[str] = None
    severity: str
    assigned_entity_id: Optional[str] = None
    assigned_entity_name: Optional[str] = None
    assigned_to_person: Optional[str] = None
    status: str
    workflow_stage: str
    reported_at: datetime
    assigned_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    target_completion: Optional[datetime] = None
    estimated_cost: float = 0.0
    actual_cost: float = 0.0
    linked_alert_id: Optional[str] = None
    linked_forecast_id: Optional[str] = None
    resolution_summary: Optional[str] = None
    created_at: datetime

class OperationListResponse(BaseModel):
    """Response model for list of operations"""
    operations: List[OperationResponse]
    total: int

class MaintenanceTaskResponse(BaseModel):
    """Response model for a maintenance task"""
    task_id: str
    task_type: str
    task_description: str
    asset_id: str
    asset_name: str
    asset_category: str
    region_id: int
    priority: str
    scheduled_date: Optional[datetime] = None
    deadline: Optional[datetime] = None
    assigned_entity_id: Optional[str] = None
    assigned_entity_name: Optional[str] = None
    assigned_technician: Optional[str] = None
    status: str
    workflow_stage: str
    completion_percentage: int = 0
    estimated_duration_hours: float = 0.0
    actual_duration_hours: float = 0.0
    estimated_cost: float = 0.0
    actual_cost: float = 0.0
    is_recurring: bool = False
    recurrence_interval_days: Optional[int] = None
    next_maintenance_date: Optional[datetime] = None
    work_completed: Optional[str] = None
    issues_found: List[str] = []
    recommendations: List[str] = []
    created_at: datetime
    completed_at: Optional[datetime] = None

class MaintenanceTaskListResponse(BaseModel):
    """Response model for list of maintenance tasks"""
    tasks: List[MaintenanceTaskResponse]
    total: int

class OperationalSummaryResponse(BaseModel):
    """Response model for operational summary"""
    operations: Dict[str, Any]
    maintenance: Dict[str, Any]
    time_period_days: int
    generated_at: datetime

class SuccessResponse(BaseModel):
    """Generic success response"""
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None

class HealthCheckResponse(BaseModel):
    """Health check response"""
    status: str
    timestamp: datetime
    database_connected: bool
    version: str = "1.0.0"

# =============================================================================
# ENDPOINT 1: GET /api/v1/government/entities
# =============================================================================

@router.get("/entities", response_model=EntityListResponse, tags=["Government Operations"])
async def list_government_entities(
    entity_type: Optional[str] = Query(None, description="Filter by entity type"),
    region_id: Optional[int] = Query(None, gt=0, description="Filter by region ID"),
    is_active: Optional[bool] = Query(None, description="Filter by active status")
):
    """
    Retrieve list of government entities with optional filters
    
    **Parameters:**
    - `entity_type`: Filter by entity type (MUNICIPALITY, NATIONAL_AGENCY, etc.)
    - `region_id`: Filter by region ID
    - `is_active`: Filter by active status
    
    **Returns:**
    - List of government entities with performance metrics
    """
    try:
        db_pool = await get_db_pool()
        
        # Get entities from engine
        entities = await get_government_entities(
            db_pool=db_pool,
            entity_type=entity_type,
            region_id=region_id,
            is_active=is_active
        )
        
        # Convert to response models
        entity_responses = []
        for entity in entities:
            entity_responses.append(EntityResponse(
                entity_id=str(entity.entity_id),
                entity_name=entity.entity_name,
                entity_type=entity.entity_type.value,
                region_id=entity.region_id,
                region_name=entity.region_name,
                service_areas=entity.service_areas or [],
                contact_person=entity.contact_person,
                contact_email=entity.contact_email,
                contact_phone=entity.contact_phone,
                active_operations=entity.active_operations,
                completed_operations=entity.completed_operations,
                average_response_time_hours=entity.average_response_time_hours,
                performance_score=entity.performance_score,
                is_active=entity.is_active,
                created_at=entity.created_at
            ))
        
        return EntityListResponse(
            entities=entity_responses,
            total=len(entity_responses)
        )
        
    except Exception as e:
        logger.error(f"Error retrieving entities: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve entities: {str(e)}")

# =============================================================================
# ENDPOINT 2: POST /api/v1/government/entities/register
# =============================================================================

@router.post("/entities/register", response_model=SuccessResponse, tags=["Government Operations"])
async def register_entity(request: EntityRegistrationRequest):
    """
    Register a new government entity in the system
    
    **Parameters:**
    - Request body with entity details (name, type, region, contact info, etc.)
    
    **Returns:**
    - Success response with entity_id
    """
    try:
        db_pool = await get_db_pool()
        
        # Register entity
        entity_id = await register_government_entity(
            db_pool=db_pool,
            entity_name=request.entity_name,
            entity_type=EntityType[request.entity_type],
            region_id=request.region_id,
            service_areas=request.service_areas,
            contact_info={
                "contact_person": request.contact_person,
                "contact_email": request.contact_email,
                "contact_phone": request.contact_phone,
                "staff_count": request.staff_count,
                "annual_budget": request.annual_budget
            }
        )
        
        return SuccessResponse(
            success=True,
            message="Entity registered successfully",
            data={"entity_id": entity_id}
        )
        
    except Exception as e:
        logger.error(f"Error registering entity: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to register entity: {str(e)}")

# =============================================================================
# ENDPOINT 3: GET /api/v1/government/operations
# =============================================================================

@router.get("/operations", response_model=OperationListResponse, tags=["Government Operations"])
async def list_infrastructure_operations(
    entity_id: Optional[str] = Query(None, description="Filter by assigned entity ID"),
    region_id: Optional[int] = Query(None, gt=0, description="Filter by region ID"),
    status: Optional[str] = Query(None, description="Filter by status"),
    priority: Optional[str] = Query(None, description="Filter by severity/priority"),
    operation_type: Optional[str] = Query(None, description="Filter by operation type"),
    limit: int = Query(100, ge=1, le=500, description="Maximum number of results")
):
    """
    Retrieve list of infrastructure operations with optional filters
    
    **Parameters:**
    - `entity_id`: Filter by assigned entity
    - `region_id`: Filter by region
    - `status`: Filter by status (PENDING, ASSIGNED, IN_PROGRESS, etc.)
    - `priority`: Filter by severity (CRITICAL, HIGH, MEDIUM, LOW, ROUTINE)
    - `operation_type`: Filter by type (INCIDENT_RESPONSE, MAINTENANCE, etc.)
    - `limit`: Maximum number of results (default: 100, max: 500)
    
    **Returns:**
    - List of infrastructure operations
    """
    try:
        db_pool = await get_db_pool()
        
        # Get operations from engine
        operations = await get_infrastructure_operations(
            db_pool=db_pool,
            entity_id=entity_id,
            region_id=region_id,
            status=status,
            priority=priority,
            operation_type=operation_type,
            limit=limit
        )
        
        # Convert to response models
        operation_responses = []
        for operation in operations:
            operation_responses.append(OperationResponse(
                operation_id=str(operation.operation_id),
                operation_type=operation.operation_type.value,
                asset_id=operation.asset_id,
                asset_name=operation.asset_name,
                asset_category=operation.asset_category,
                region_id=operation.region_id,
                location_description=operation.location_description,
                incident_type=operation.incident_type.value if operation.incident_type else None,
                incident_description=operation.incident_description,
                severity=operation.severity.value,
                assigned_entity_id=str(operation.assigned_entity_id) if operation.assigned_entity_id else None,
                assigned_entity_name=operation.assigned_entity_name,
                assigned_to_person=operation.assigned_to_person,
                status=operation.status.value,
                workflow_stage=operation.workflow_stage.value,
                reported_at=operation.reported_at,
                assigned_at=operation.assigned_at,
                started_at=operation.started_at,
                completed_at=operation.completed_at,
                target_completion=operation.target_completion,
                estimated_cost=operation.estimated_cost,
                actual_cost=operation.actual_cost,
                linked_alert_id=str(operation.linked_alert_id) if operation.linked_alert_id else None,
                linked_forecast_id=str(operation.linked_forecast_id) if operation.linked_forecast_id else None,
                resolution_summary=operation.resolution_summary,
                created_at=operation.created_at
            ))
        
        return OperationListResponse(
            operations=operation_responses,
            total=len(operation_responses)
        )
        
    except Exception as e:
        logger.error(f"Error retrieving operations: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve operations: {str(e)}")

# =============================================================================
# ENDPOINT 4: POST /api/v1/government/operations/create
# =============================================================================

@router.post("/operations/create", response_model=SuccessResponse, tags=["Government Operations"])
async def create_operation(request: OperationCreateRequest):
    """
    Create a new infrastructure operation
    
    **Parameters:**
    - Request body with operation details
    
    **Returns:**
    - Success response with operation_id
    """
    try:
        db_pool = await get_db_pool()
        
        # Create operation
        operation_id = await create_infrastructure_operation(
            db_pool=db_pool,
            operation_type=OperationType[request.operation_type],
            asset_id=request.asset_id,
            asset_category=request.asset_category,
            region_id=request.region_id,
            incident_type=IncidentType[request.incident_type] if request.incident_type else None,
            incident_description=request.incident_description,
            severity=TaskPriority[request.severity],
            linked_alert_id=request.linked_alert_id
        )
        
        return SuccessResponse(
            success=True,
            message="Operation created successfully",
            data={"operation_id": operation_id}
        )
        
    except Exception as e:
        logger.error(f"Error creating operation: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to create operation: {str(e)}")

# =============================================================================
# ENDPOINT 5: PATCH /api/v1/government/operations/{operation_id}/assign
# =============================================================================

@router.patch("/operations/{operation_id}/assign", response_model=SuccessResponse, tags=["Government Operations"])
async def assign_operation(
    operation_id: str = Path(..., description="Operation ID"),
    request: OperationAssignmentRequest = Body(...)
):
    """
    Assign an infrastructure operation to a government entity
    
    **Parameters:**
    - `operation_id`: UUID of the operation
    - Request body with entity_id and optional assigned_to_person
    
    **Returns:**
    - Success response
    """
    try:
        db_pool = await get_db_pool()
        
        # Assign operation
        success = await assign_operation_to_entity(
            db_pool=db_pool,
            operation_id=operation_id,
            entity_id=request.entity_id,
            assigned_to_person=request.assigned_to_person
        )
        
        if not success:
            raise HTTPException(status_code=404, detail="Operation not found")
        
        return SuccessResponse(
            success=True,
            message="Operation assigned successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error assigning operation: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to assign operation: {str(e)}")

# =============================================================================
# ENDPOINT 6: PATCH /api/v1/government/operations/{operation_id}/update
# =============================================================================

@router.patch("/operations/{operation_id}/update", response_model=SuccessResponse, tags=["Government Operations"])
async def update_operation(
    operation_id: str = Path(..., description="Operation ID"),
    request: OperationUpdateRequest = Body(...)
):
    """
    Update the status and details of an infrastructure operation
    
    **Parameters:**
    - `operation_id`: UUID of the operation
    - Request body with updates (status, workflow_stage, resolution, cost)
    
    **Returns:**
    - Success response
    """
    try:
        db_pool = await get_db_pool()
        
        # Update operation
        success = await update_operation_status(
            db_pool=db_pool,
            operation_id=operation_id,
            status=TaskStatus[request.status] if request.status else None,
            workflow_stage=WorkflowStage[request.workflow_stage] if request.workflow_stage else None,
            resolution_summary=request.resolution_summary,
            actual_cost=request.actual_cost
        )
        
        if not success:
            raise HTTPException(status_code=404, detail="Operation not found")
        
        return SuccessResponse(
            success=True,
            message="Operation updated successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating operation: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to update operation: {str(e)}")

# =============================================================================
# ENDPOINT 7: GET /api/v1/government/tasks
# =============================================================================

@router.get("/tasks", response_model=MaintenanceTaskListResponse, tags=["Government Operations"])
async def list_maintenance_tasks(
    entity_id: Optional[str] = Query(None, description="Filter by assigned entity ID"),
    asset_id: Optional[str] = Query(None, description="Filter by asset ID"),
    status: Optional[str] = Query(None, description="Filter by status"),
    priority: Optional[str] = Query(None, description="Filter by priority"),
    overdue: Optional[bool] = Query(None, description="Filter overdue tasks only"),
    limit: int = Query(100, ge=1, le=500, description="Maximum number of results")
):
    """
    Retrieve list of maintenance tasks with optional filters
    
    **Parameters:**
    - `entity_id`: Filter by assigned entity
    - `asset_id`: Filter by asset
    - `status`: Filter by status
    - `priority`: Filter by priority
    - `overdue`: Show only overdue tasks
    - `limit`: Maximum number of results (default: 100, max: 500)
    
    **Returns:**
    - List of maintenance tasks
    """
    try:
        db_pool = await get_db_pool()
        
        # Get tasks from engine
        tasks = await get_maintenance_tasks(
            db_pool=db_pool,
            entity_id=entity_id,
            asset_id=asset_id,
            status=status,
            priority=priority,
            overdue=overdue,
            limit=limit
        )
        
        # Convert to response models
        task_responses = []
        for task in tasks:
            task_responses.append(MaintenanceTaskResponse(
                task_id=str(task.task_id),
                task_type=task.task_type,
                task_description=task.task_description,
                asset_id=task.asset_id,
                asset_name=task.asset_name,
                asset_category=task.asset_category,
                region_id=task.region_id,
                priority=task.priority.value,
                scheduled_date=task.scheduled_date,
                deadline=task.deadline,
                assigned_entity_id=str(task.assigned_entity_id) if task.assigned_entity_id else None,
                assigned_entity_name=task.assigned_entity_name,
                assigned_technician=task.assigned_technician,
                status=task.status.value,
                workflow_stage=task.workflow_stage.value,
                completion_percentage=task.completion_percentage,
                estimated_duration_hours=task.estimated_duration_hours,
                actual_duration_hours=task.actual_duration_hours,
                estimated_cost=task.estimated_cost,
                actual_cost=task.actual_cost,
                is_recurring=task.is_recurring,
                recurrence_interval_days=task.recurrence_interval_days,
                next_maintenance_date=task.next_maintenance_date,
                work_completed=task.work_completed,
                issues_found=task.issues_found or [],
                recommendations=task.recommendations or [],
                created_at=task.created_at,
                completed_at=task.completed_at
            ))
        
        return MaintenanceTaskListResponse(
            tasks=task_responses,
            total=len(task_responses)
        )
        
    except Exception as e:
        logger.error(f"Error retrieving maintenance tasks: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve maintenance tasks: {str(e)}")

# =============================================================================
# ENDPOINT 8: POST /api/v1/government/tasks/create
# =============================================================================

@router.post("/tasks/create", response_model=SuccessResponse, tags=["Government Operations"])
async def create_task(request: MaintenanceTaskCreateRequest):
    """
    Create a new maintenance task
    
    **Parameters:**
    - Request body with task details
    
    **Returns:**
    - Success response with task_id
    """
    try:
        db_pool = await get_db_pool()
        
        # Create task
        task_id = await create_maintenance_task(
            db_pool=db_pool,
            task_type=request.task_type,
            task_description=request.task_description,
            asset_id=request.asset_id,
            asset_name=request.asset_name,
            asset_category=request.asset_category,
            region_id=request.region_id,
            priority=TaskPriority[request.priority],
            assigned_entity_id=request.assigned_entity_id,
            scheduled_date=request.scheduled_date,
            deadline=request.deadline,
            is_recurring=request.is_recurring,
            recurrence_interval_days=request.recurrence_interval_days
        )
        
        return SuccessResponse(
            success=True,
            message="Maintenance task created successfully",
            data={"task_id": task_id}
        )
        
    except Exception as e:
        logger.error(f"Error creating maintenance task: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to create maintenance task: {str(e)}")

# =============================================================================
# ENDPOINT 9: PATCH /api/v1/government/tasks/{task_id}/update
# =============================================================================

@router.patch("/tasks/{task_id}/update", response_model=SuccessResponse, tags=["Government Operations"])
async def update_task(
    task_id: str = Path(..., description="Task ID"),
    request: MaintenanceTaskUpdateRequest = Body(...)
):
    """
    Update the status and progress of a maintenance task
    
    **Parameters:**
    - `task_id`: UUID of the task
    - Request body with updates (status, completion %, cost, work details)
    
    **Returns:**
    - Success response
    
    **Note:** If task is recurring and status is set to COMPLETED, a new task will be automatically created
    """
    try:
        db_pool = await get_db_pool()
        
        # Update task
        success = await update_maintenance_task(
            db_pool=db_pool,
            task_id=task_id,
            status=TaskStatus[request.status] if request.status else None,
            completion_percentage=request.completion_percentage,
            actual_duration_hours=request.actual_duration_hours,
            actual_cost=request.actual_cost,
            work_completed=request.work_completed,
            issues_found=request.issues_found,
            recommendations=request.recommendations
        )
        
        if not success:
            raise HTTPException(status_code=404, detail="Maintenance task not found")
        
        return SuccessResponse(
            success=True,
            message="Maintenance task updated successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating maintenance task: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to update maintenance task: {str(e)}")

# =============================================================================
# ENDPOINT 10: GET /api/v1/government/summary
# =============================================================================

@router.get("/summary", response_model=OperationalSummaryResponse, tags=["Government Operations"])
async def get_summary(
    entity_id: Optional[str] = Query(None, description="Filter by entity ID"),
    region_id: Optional[int] = Query(None, gt=0, description="Filter by region ID"),
    time_period_days: int = Query(30, ge=1, le=365, description="Time period in days")
):
    """
    Get operational summary for government operations
    
    **Parameters:**
    - `entity_id`: Filter by specific entity
    - `region_id`: Filter by region
    - `time_period_days`: Time period for analysis (default: 30 days)
    
    **Returns:**
    - Summary with operations and maintenance statistics
    """
    try:
        db_pool = await get_db_pool()
        
        # Get summary from engine
        summary = await get_operational_summary(
            db_pool=db_pool,
            entity_id=entity_id,
            region_id=region_id,
            time_period_days=time_period_days
        )
        
        return OperationalSummaryResponse(
            operations=summary.get("operations", {}),
            maintenance=summary.get("maintenance", {}),
            time_period_days=time_period_days,
            generated_at=datetime.now()
        )
        
    except Exception as e:
        logger.error(f"Error generating operational summary: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate operational summary: {str(e)}")

# =============================================================================
# ENDPOINT 11: POST /api/v1/government/operations/from-alert/{alert_id}
# =============================================================================

@router.post("/operations/from-alert/{alert_id}", response_model=SuccessResponse, tags=["Government Operations"])
async def create_operation_from_alert_endpoint(
    alert_id: str = Path(..., description="Alert ID to create operation from")
):
    """
    Create an infrastructure operation automatically from an early warning alert
    
    **Parameters:**
    - `alert_id`: UUID of the early warning alert
    
    **Returns:**
    - Success response with operation_id
    
    **Integration:** This endpoint integrates with the early warning system to automatically
    create operations when alerts are triggered
    """
    try:
        db_pool = await get_db_pool()
        
        # Create operation from alert
        operation_id = await create_operation_from_alert(
            db_pool=db_pool,
            alert_id=alert_id
        )
        
        if not operation_id:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        return SuccessResponse(
            success=True,
            message="Operation created from alert successfully",
            data={"operation_id": operation_id}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating operation from alert: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to create operation from alert: {str(e)}")

# =============================================================================
# ENDPOINT 12: POST /api/v1/government/operations/from-forecast/{forecast_id}
# =============================================================================

@router.post("/operations/from-forecast/{forecast_id}", response_model=SuccessResponse, tags=["Government Operations"])
async def create_operation_from_forecast_endpoint(
    forecast_id: str = Path(..., description="Forecast ID to create operation from")
):
    """
    Create a preventive maintenance operation automatically from an infrastructure forecast
    
    **Parameters:**
    - `forecast_id`: UUID of the infrastructure forecast
    
    **Returns:**
    - Success response with operation_id
    
    **Integration:** This endpoint integrates with the infrastructure forecasting system to
    proactively create maintenance operations before failures occur
    """
    try:
        db_pool = await get_db_pool()
        
        # Create operation from forecast
        operation_id = await create_operation_from_forecast(
            db_pool=db_pool,
            forecast_id=forecast_id
        )
        
        if not operation_id:
            raise HTTPException(status_code=404, detail="Forecast not found")
        
        return SuccessResponse(
            success=True,
            message="Preventive maintenance operation created from forecast successfully",
            data={"operation_id": operation_id}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating operation from forecast: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to create operation from forecast: {str(e)}")

# =============================================================================
# ENDPOINT 13: GET /api/v1/government/health
# =============================================================================

@router.get("/health", response_model=HealthCheckResponse, tags=["Government Operations"])
async def health_check():
    """
    Health check endpoint for government operations system
    
    **Returns:**
    - Health status and database connectivity
    """
    try:
        db_pool = await get_db_pool()
        
        # Test database connection
        async with db_pool.acquire() as conn:
            result = await conn.fetchval("SELECT 1")
            db_connected = (result == 1)
        
        return HealthCheckResponse(
            status="healthy" if db_connected else "degraded",
            timestamp=datetime.now(),
            database_connected=db_connected,
            version="1.0.0"
        )
        
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return HealthCheckResponse(
            status="unhealthy",
            timestamp=datetime.now(),
            database_connected=False,
            version="1.0.0"
        )

# =============================================================================
# END OF ROUTER
# =============================================================================
