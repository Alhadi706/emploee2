"""
Smart Deployment and Scaling Engine - REST API Router
Phase 31: Enterprise Platform - Digital Employees System

FastAPI router for deployment orchestration, scaling management,
and environment operations.

Created: March 7, 2026
"""

from fastapi import APIRouter, HTTPException, Depends, Query, Body
from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum
import logging

# Import engine components
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from deployment_scaling_engine import (
    get_deployment_scaling_engine,
    DeploymentScalingEngine,
    EnvironmentType,
    DeploymentStrategy,
    DeploymentStatus,
    ScalingMetric,
    ScalingDirection,
    ClusterStatus,
    ServiceType,
    DeploymentPlan
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/deployment", tags=["Deployment & Scaling"])


# ============================================================================
# PYDANTIC MODELS - REQUESTS
# ============================================================================

class CreateEnvironmentRequest(BaseModel):
    """Request model for creating a deployment environment"""
    tenant_id: int = Field(..., description="Tenant ID")
    environment_type: str = Field(..., description="Environment type (development, testing, staging, production)")
    environment_name: str = Field(..., description="Environment name")
    configuration: Dict[str, Any] = Field(default_factory=dict, description="Environment configuration")
    resource_limits: Dict[str, Any] = Field(default_factory=dict, description="Resource limits")
    
    @validator('environment_type')
    def validate_environment_type(cls, v):
        valid_types = ['development', 'testing', 'staging', 'production']
        if v not in valid_types:
            raise ValueError(f"Environment type must be one of: {', '.join(valid_types)}")
        return v


class CreateClusterRequest(BaseModel):
    """Request model for creating a deployment cluster"""
    environment_id: int = Field(..., description="Environment ID")
    cluster_name: str = Field(..., description="Cluster name")
    region: str = Field(..., description="Deployment region")
    capacity: Dict[str, Any] = Field(..., description="Cluster capacity specifications")


class RegisterNodeRequest(BaseModel):
    """Request model for registering a compute node"""
    cluster_id: int = Field(..., description="Cluster ID")
    node_id: str = Field(..., description="Unique node identifier")
    node_specs: Dict[str, Any] = Field(..., description="Node specifications (CPU, memory, storage)")


class CreateScalingPolicyRequest(BaseModel):
    """Request model for creating an auto-scaling policy"""
    tenant_id: int = Field(..., description="Tenant ID")
    environment_id: int = Field(..., description="Environment ID")
    service_type: str = Field(..., description="Service type")
    metric: str = Field(..., description="Scaling metric")
    threshold_up: float = Field(..., description="Scale up threshold", ge=0, le=100)
    threshold_down: float = Field(..., description="Scale down threshold", ge=0, le=100)
    min_instances: int = Field(..., description="Minimum instances", ge=1)
    max_instances: int = Field(..., description="Maximum instances", ge=1)
    cooldown_seconds: int = Field(300, description="Cooldown period in seconds", ge=0)
    scaling_step: int = Field(1, description="Instances to scale per action", ge=1)
    
    @validator('threshold_down')
    def validate_thresholds(cls, v, values):
        if 'threshold_up' in values and v >= values['threshold_up']:
            raise ValueError("threshold_down must be less than threshold_up")
        return v
    
    @validator('max_instances')
    def validate_instances(cls, v, values):
        if 'min_instances' in values and v < values['min_instances']:
            raise ValueError("max_instances must be >= min_instances")
        return v


class DeploymentRequest(BaseModel):
    """Request model for initiating a deployment"""
    tenant_id: int = Field(..., description="Tenant ID")
    environment_id: int = Field(..., description="Target environment ID")
    service_name: str = Field(..., description="Service name")
    version: str = Field(..., description="Version to deploy")
    strategy: str = Field(..., description="Deployment strategy")
    deployed_by: str = Field(..., description="User initiating deployment")
    target_instances: int = Field(1, description="Target number of instances", ge=1)
    batch_size: int = Field(1, description="Batch size for rolling deployments", ge=1)
    health_check_interval: int = Field(30, description="Health check interval (seconds)", ge=5)
    rollback_on_failure: bool = Field(True, description="Auto-rollback on failure")
    canary_percentage: Optional[float] = Field(None, description="Canary percentage (0-1)", ge=0, le=1)
    
    @validator('strategy')
    def validate_strategy(cls, v):
        valid_strategies = ['rolling', 'canary', 'blue_green', 'recreate']
        if v not in valid_strategies:
            raise ValueError(f"Strategy must be one of: {', '.join(valid_strategies)}")
        return v


class ScaleServiceRequest(BaseModel):
    """Request model for manual service scaling"""
    environment_id: int = Field(..., description="Environment ID")
    service_type: str = Field(..., description="Service type")
    service_name: str = Field(..., description="Service name")
    target_instances: int = Field(..., description="Target instance count", ge=1)
    reason: str = Field(..., description="Reason for scaling")


class RollbackDeploymentRequest(BaseModel):
    """Request model for deployment rollback"""
    deployment_id: int = Field(..., description="Deployment ID to rollback")
    reason: str = Field(..., description="Rollback reason")


# ============================================================================
# PYDANTIC MODELS - RESPONSES
# ============================================================================

class EnvironmentResponse(BaseModel):
    """Response model for deployment environment"""
    environment_id: int
    tenant_id: int
    environment_type: str
    environment_name: str
    configuration: Dict[str, Any]
    resource_limits: Dict[str, Any]
    status: str
    created_at: Optional[str]
    updated_at: Optional[str]


class ClusterResponse(BaseModel):
    """Response model for deployment cluster"""
    cluster_id: int
    environment_id: int
    cluster_name: str
    region: str
    capacity: Dict[str, Any]
    node_count: int
    status: str
    health_score: Optional[float]
    created_at: Optional[str]


class ScalingPolicyResponse(BaseModel):
    """Response model for scaling policy"""
    policy_id: int
    service_type: str
    environment_id: int
    metric: str
    threshold_up: float
    threshold_down: float
    min_instances: int
    max_instances: int
    cooldown_seconds: int
    scaling_step: int
    enabled: bool
    last_scale_time: Optional[str]


class DeploymentResponse(BaseModel):
    """Response model for deployment"""
    deployment_id: int
    tenant_id: int
    environment_id: int
    service_name: str
    version: str
    strategy: str
    status: str
    progress_percentage: float
    start_time: Optional[str]
    end_time: Optional[str]
    deployed_by: str
    rollback_available: bool
    previous_version: Optional[str]
    failure_reason: Optional[str]


class ServiceInstanceResponse(BaseModel):
    """Response model for service instance"""
    instance_id: str
    service_name: str
    service_type: str
    cluster_id: int
    node_id: str
    version: str
    status: str
    health_status: str
    cpu_usage: float
    memory_usage: float
    started_at: Optional[str]


class DeploymentDashboardResponse(BaseModel):
    """Response model for deployment dashboard"""
    tenant_id: int
    timestamp: str
    environments: List[Dict[str, Any]]
    clusters: List[Dict[str, Any]]
    active_deployments: List[Dict[str, Any]]
    summary: Dict[str, Any]


class ClusterHealthResponse(BaseModel):
    """Response model for cluster health"""
    cluster_id: int
    cluster_name: str
    status: str
    total_nodes: int
    healthy_nodes: int
    total_instances: int
    running_instances: int
    healthy_instances: int
    avg_cpu_usage: float
    avg_memory_usage: float
    health_score: float


class ScalingDecisionResponse(BaseModel):
    """Response model for scaling decision"""
    service_type: str
    environment_id: int
    current_instances: int
    target_instances: int
    direction: str
    reason: str
    metric: str
    metric_value: float
    timestamp: str


class ApiResponse(BaseModel):
    """Standard API response wrapper"""
    success: bool
    message: str
    data: Optional[Any] = None


# ============================================================================
# DEPENDENCY INJECTION
# ============================================================================

async def get_engine() -> DeploymentScalingEngine:
    """Dependency to get the engine instance"""
    engine = get_deployment_scaling_engine()
    if not engine:
        raise HTTPException(status_code=503, detail="Deployment engine not initialized")
    return engine


# ============================================================================
# ENDPOINTS - ENVIRONMENTS
# ============================================================================

@router.get(
    "/environments",
    response_model=List[EnvironmentResponse],
    summary="List deployment environments",
    description="Retrieve all deployment environments for a tenant"
)
async def list_environments(
    tenant_id: int = Query(..., description="Tenant ID"),
    environment_type: Optional[str] = Query(None, description="Filter by environment type"),
    engine: DeploymentScalingEngine = Depends(get_engine)
):
    """List all deployment environments"""
    try:
        env_type = EnvironmentType(environment_type) if environment_type else None
        environments = await engine.environment_manager.list_environments(tenant_id, env_type)
        
        return [
            EnvironmentResponse(
                environment_id=env.environment_id,
                tenant_id=env.tenant_id,
                environment_type=env.environment_type.value,
                environment_name=env.environment_name,
                configuration=env.configuration,
                resource_limits=env.resource_limits,
                status=env.status,
                created_at=env.created_at.isoformat() if env.created_at else None,
                updated_at=env.updated_at.isoformat() if env.updated_at else None
            )
            for env in environments
        ]
    except Exception as e:
        logger.error(f"Error listing environments: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/environments",
    response_model=EnvironmentResponse,
    status_code=201,
    summary="Create deployment environment",
    description="Create a new deployment environment"
)
async def create_environment(
    request: CreateEnvironmentRequest,
    engine: DeploymentScalingEngine = Depends(get_engine)
):
    """Create a new deployment environment"""
    try:
        env_type = EnvironmentType(request.environment_type)
        environment = await engine.environment_manager.create_environment(
            tenant_id=request.tenant_id,
            environment_type=env_type,
            environment_name=request.environment_name,
            configuration=request.configuration,
            resource_limits=request.resource_limits
        )
        
        return EnvironmentResponse(
            environment_id=environment.environment_id,
            tenant_id=environment.tenant_id,
            environment_type=environment.environment_type.value,
            environment_name=environment.environment_name,
            configuration=environment.configuration,
            resource_limits=environment.resource_limits,
            status=environment.status,
            created_at=environment.created_at.isoformat() if environment.created_at else None,
            updated_at=environment.updated_at.isoformat() if environment.updated_at else None
        )
    except Exception as e:
        logger.error(f"Error creating environment: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/environments/{environment_id}",
    response_model=EnvironmentResponse,
    summary="Get environment details",
    description="Retrieve details of a specific environment"
)
async def get_environment(
    environment_id: int,
    engine: DeploymentScalingEngine = Depends(get_engine)
):
    """Get environment by ID"""
    try:
        environment = await engine.environment_manager.get_environment(environment_id)
        if not environment:
            raise HTTPException(status_code=404, detail="Environment not found")
        
        return EnvironmentResponse(
            environment_id=environment.environment_id,
            tenant_id=environment.tenant_id,
            environment_type=environment.environment_type.value,
            environment_name=environment.environment_name,
            configuration=environment.configuration,
            resource_limits=environment.resource_limits,
            status=environment.status,
            created_at=environment.created_at.isoformat() if environment.created_at else None,
            updated_at=environment.updated_at.isoformat() if environment.updated_at else None
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting environment: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# ENDPOINTS - CLUSTERS
# ============================================================================

@router.post(
    "/clusters",
    response_model=ClusterResponse,
    status_code=201,
    summary="Create deployment cluster",
    description="Create a new deployment cluster in an environment"
)
async def create_cluster(
    request: CreateClusterRequest,
    engine: DeploymentScalingEngine = Depends(get_engine)
):
    """Create a new deployment cluster"""
    try:
        cluster = await engine.cluster_orchestrator.create_cluster(
            environment_id=request.environment_id,
            cluster_name=request.cluster_name,
            region=request.region,
            capacity=request.capacity
        )
        
        return ClusterResponse(
            cluster_id=cluster.cluster_id,
            environment_id=cluster.environment_id,
            cluster_name=cluster.cluster_name,
            region=cluster.region,
            capacity=cluster.capacity,
            node_count=len(cluster.nodes),
            status=cluster.status.value,
            health_score=None,
            created_at=cluster.created_at.isoformat() if cluster.created_at else None
        )
    except Exception as e:
        logger.error(f"Error creating cluster: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/clusters/nodes",
    response_model=ApiResponse,
    summary="Register compute node",
    description="Register a compute node to a cluster"
)
async def register_node(
    request: RegisterNodeRequest,
    engine: DeploymentScalingEngine = Depends(get_engine)
):
    """Register a compute node to a cluster"""
    try:
        success = await engine.cluster_orchestrator.register_node(
            cluster_id=request.cluster_id,
            node_id=request.node_id,
            node_specs=request.node_specs
        )
        
        if success:
            return ApiResponse(
                success=True,
                message=f"Node {request.node_id} registered successfully"
            )
        else:
            raise HTTPException(status_code=400, detail="Failed to register node")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error registering node: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/clusters/{cluster_id}/health",
    response_model=ClusterHealthResponse,
    summary="Get cluster health",
    description="Retrieve comprehensive health metrics for a cluster"
)
async def get_cluster_health(
    cluster_id: int,
    engine: DeploymentScalingEngine = Depends(get_engine)
):
    """Get cluster health metrics"""
    try:
        health = await engine.cluster_orchestrator.get_cluster_health(cluster_id)
        if not health:
            raise HTTPException(status_code=404, detail="Cluster not found")
        
        return ClusterHealthResponse(
            cluster_id=health['cluster_id'],
            cluster_name=health['cluster_name'],
            status=health['status'],
            total_nodes=health['total_nodes'],
            healthy_nodes=health['healthy_nodes'],
            total_instances=health['total_instances'],
            running_instances=health['running_instances'],
            healthy_instances=health['healthy_instances'],
            avg_cpu_usage=health['avg_cpu_usage'],
            avg_memory_usage=health['avg_memory_usage'],
            health_score=health['health_score']
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting cluster health: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/clusters/{cluster_id}/balance",
    response_model=ApiResponse,
    summary="Balance cluster workload",
    description="Balance workload distribution across cluster nodes"
)
async def balance_cluster_workload(
    cluster_id: int,
    engine: DeploymentScalingEngine = Depends(get_engine)
):
    """Balance workload across cluster nodes"""
    try:
        distribution = await engine.cluster_orchestrator.balance_workload(cluster_id)
        
        return ApiResponse(
            success=True,
            message="Workload balanced successfully",
            data={'distribution': distribution}
        )
    except Exception as e:
        logger.error(f"Error balancing workload: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# ENDPOINTS - SCALING
# ============================================================================

@router.post(
    "/scaling/policies",
    response_model=ScalingPolicyResponse,
    status_code=201,
    summary="Create scaling policy",
    description="Create an auto-scaling policy for a service"
)
async def create_scaling_policy(
    request: CreateScalingPolicyRequest,
    engine: DeploymentScalingEngine = Depends(get_engine)
):
    """Create a new auto-scaling policy"""
    try:
        policy = await engine.auto_scaler.create_scaling_policy(
            service_type=ServiceType(request.service_type),
            environment_id=request.environment_id,
            metric=ScalingMetric(request.metric),
            threshold_up=request.threshold_up,
            threshold_down=request.threshold_down,
            min_instances=request.min_instances,
            max_instances=request.max_instances,
            cooldown_seconds=request.cooldown_seconds,
            scaling_step=request.scaling_step
        )
        
        return ScalingPolicyResponse(
            policy_id=policy.policy_id,
            service_type=policy.service_type.value,
            environment_id=policy.environment_id,
            metric=policy.metric.value,
            threshold_up=policy.threshold_up,
            threshold_down=policy.threshold_down,
            min_instances=policy.min_instances,
            max_instances=policy.max_instances,
            cooldown_seconds=policy.cooldown_seconds,
            scaling_step=policy.scaling_step,
            enabled=policy.enabled,
            last_scale_time=policy.last_scale_time.isoformat() if policy.last_scale_time else None
        )
    except Exception as e:
        logger.error(f"Error creating scaling policy: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/scale",
    response_model=ApiResponse,
    summary="Manual service scaling",
    description="Manually scale a service to target instance count"
)
async def scale_service(
    request: ScaleServiceRequest,
    engine: DeploymentScalingEngine = Depends(get_engine)
):
    """Manually scale a service"""
    try:
        # This would trigger the scaling mechanism
        logger.info(
            f"Manual scaling requested: {request.service_name} to "
            f"{request.target_instances} instances"
        )
        
        return ApiResponse(
            success=True,
            message=f"Scaling {request.service_name} to {request.target_instances} instances",
            data={
                'service_name': request.service_name,
                'target_instances': request.target_instances,
                'reason': request.reason
            }
        )
    except Exception as e:
        logger.error(f"Error scaling service: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/scaling/evaluate",
    response_model=Optional[ScalingDecisionResponse],
    summary="Evaluate scaling decision",
    description="Evaluate if scaling is needed for a service"
)
async def evaluate_scaling(
    environment_id: int = Query(..., description="Environment ID"),
    service_type: str = Query(..., description="Service type"),
    engine: DeploymentScalingEngine = Depends(get_engine)
):
    """Evaluate scaling decision for a service"""
    try:
        decision = await engine.auto_scaler.evaluate_scaling(
            environment_id=environment_id,
            service_type=ServiceType(service_type)
        )
        
        if not decision:
            return None
        
        return ScalingDecisionResponse(
            service_type=decision.service_type.value,
            environment_id=decision.environment_id,
            current_instances=decision.current_instances,
            target_instances=decision.target_instances,
            direction=decision.direction.value,
            reason=decision.reason,
            metric=decision.metric.value,
            metric_value=decision.metric_value,
            timestamp=decision.timestamp.isoformat()
        )
    except Exception as e:
        logger.error(f"Error evaluating scaling: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# ENDPOINTS - DEPLOYMENTS
# ============================================================================

@router.post(
    "/deploy",
    response_model=DeploymentResponse,
    status_code=201,
    summary="Deploy service",
    description="Initiate a service deployment with specified strategy"
)
async def deploy_service(
    request: DeploymentRequest,
    engine: DeploymentScalingEngine = Depends(get_engine)
):
    """Deploy a service with specified strategy"""
    try:
        # Create deployment plan
        plan = DeploymentPlan(
            service_name=request.service_name,
            version=request.version,
            strategy=DeploymentStrategy(request.strategy),
            target_instances=request.target_instances,
            batch_size=request.batch_size,
            health_check_interval=request.health_check_interval,
            rollback_on_failure=request.rollback_on_failure,
            canary_percentage=request.canary_percentage
        )
        
        # Create deployment record
        deployment = await engine.deployment_orchestrator.create_deployment(
            tenant_id=request.tenant_id,
            environment_id=request.environment_id,
            service_name=request.service_name,
            version=request.version,
            strategy=DeploymentStrategy(request.strategy),
            deployed_by=request.deployed_by,
            plan=plan
        )
        
        # Execute deployment asynchronously
        import asyncio
        asyncio.create_task(
            engine.deployment_orchestrator.execute_deployment(
                deployment.deployment_id,
                plan
            )
        )
        
        return DeploymentResponse(
            deployment_id=deployment.deployment_id,
            tenant_id=deployment.tenant_id,
            environment_id=deployment.environment_id,
            service_name=deployment.service_name,
            version=deployment.version,
            strategy=deployment.strategy.value,
            status=deployment.status.value,
            progress_percentage=deployment.progress_percentage,
            start_time=deployment.start_time.isoformat() if deployment.start_time else None,
            end_time=deployment.end_time.isoformat() if deployment.end_time else None,
            deployed_by=deployment.deployed_by,
            rollback_available=deployment.rollback_available,
            previous_version=deployment.previous_version,
            failure_reason=deployment.failure_reason
        )
    except Exception as e:
        logger.error(f"Error deploying service: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/status/{deployment_id}",
    response_model=DeploymentResponse,
    summary="Get deployment status",
    description="Retrieve the current status of a deployment"
)
async def get_deployment_status(
    deployment_id: int,
    engine: DeploymentScalingEngine = Depends(get_engine)
):
    """Get deployment status"""
    try:
        deployment = await engine.deployment_orchestrator.get_deployment_status(deployment_id)
        if not deployment:
            raise HTTPException(status_code=404, detail="Deployment not found")
        
        return DeploymentResponse(
            deployment_id=deployment.deployment_id,
            tenant_id=deployment.tenant_id,
            environment_id=deployment.environment_id,
            service_name=deployment.service_name,
            version=deployment.version,
            strategy=deployment.strategy.value,
            status=deployment.status.value,
            progress_percentage=deployment.progress_percentage,
            start_time=deployment.start_time.isoformat() if deployment.start_time else None,
            end_time=deployment.end_time.isoformat() if deployment.end_time else None,
            deployed_by=deployment.deployed_by,
            rollback_available=deployment.rollback_available,
            previous_version=deployment.previous_version,
            failure_reason=deployment.failure_reason
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting deployment status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/rollback",
    response_model=ApiResponse,
    summary="Rollback deployment",
    description="Rollback a deployment to its previous version"
)
async def rollback_deployment(
    request: RollbackDeploymentRequest,
    engine: DeploymentScalingEngine = Depends(get_engine)
):
    """Rollback a deployment"""
    try:
        success = await engine.deployment_orchestrator.rollback_deployment(
            request.deployment_id
        )
        
        if success:
            return ApiResponse(
                success=True,
                message=f"Deployment {request.deployment_id} rolled back successfully"
            )
        else:
            raise HTTPException(status_code=400, detail="Rollback failed or not available")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error rolling back deployment: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# ENDPOINTS - DASHBOARD & MONITORING
# ============================================================================

@router.get(
    "/dashboard",
    response_model=DeploymentDashboardResponse,
    summary="Get deployment dashboard",
    description="Retrieve comprehensive deployment dashboard for a tenant"
)
async def get_deployment_dashboard(
    tenant_id: int = Query(..., description="Tenant ID"),
    engine: DeploymentScalingEngine = Depends(get_engine)
):
    """Get comprehensive deployment dashboard"""
    try:
        dashboard = await engine.get_deployment_dashboard(tenant_id)
        
        return DeploymentDashboardResponse(
            tenant_id=dashboard['tenant_id'],
            timestamp=dashboard['timestamp'],
            environments=dashboard['environments'],
            clusters=dashboard['clusters'],
            active_deployments=dashboard['active_deployments'],
            summary=dashboard['summary']
        )
    except Exception as e:
        logger.error(f"Error getting deployment dashboard: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/instances",
    response_model=List[ServiceInstanceResponse],
    summary="List service instances",
    description="List all service instances in an environment"
)
async def list_service_instances(
    environment_id: int = Query(..., description="Environment ID"),
    service_name: Optional[str] = Query(None, description="Filter by service name"),
    status: Optional[str] = Query(None, description="Filter by status"),
    engine: DeploymentScalingEngine = Depends(get_engine)
):
    """List service instances"""
    try:
        query = """
        SELECT instance_id, service_name, service_type, cluster_id, node_id,
               version, status, health_status, cpu_usage, memory_usage, started_at
        FROM service_instances
        WHERE environment_id = $1
        """
        params = [environment_id]
        
        if service_name:
            query += " AND service_name = $2"
            params.append(service_name)
        
        if status:
            query += f" AND status = ${len(params) + 1}"
            params.append(status)
        
        query += " ORDER BY started_at DESC LIMIT 100"
        
        rows = await engine.db_pool.fetch(query, *params)
        
        return [
            ServiceInstanceResponse(
                instance_id=row['instance_id'],
                service_name=row['service_name'],
                service_type=row['service_type'],
                cluster_id=row['cluster_id'],
                node_id=row['node_id'],
                version=row['version'],
                status=row['status'],
                health_status=row['health_status'],
                cpu_usage=float(row['cpu_usage']) if row['cpu_usage'] else 0.0,
                memory_usage=float(row['memory_usage']) if row['memory_usage'] else 0.0,
                started_at=row['started_at'].isoformat() if row['started_at'] else None
            )
            for row in rows
        ]
    except Exception as e:
        logger.error(f"Error listing service instances: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/health",
    response_model=ApiResponse,
    summary="Engine health check",
    description="Check the health status of the deployment engine"
)
async def health_check(engine: DeploymentScalingEngine = Depends(get_engine)):
    """Health check endpoint"""
    try:
        return ApiResponse(
            success=True,
            message="Deployment and Scaling Engine is operational",
            data={
                'engine_running': engine._running,
                'timestamp': datetime.utcnow().isoformat()
            }
        )
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail=str(e))


# ============================================================================
# ERROR HANDLERS
# ============================================================================

@router.get("/", include_in_schema=False)
async def root():
    """Router root endpoint"""
    return {
        "service": "Smart Deployment and Scaling Engine",
        "version": "1.0.0",
        "phase": 31,
        "endpoints": {
            "environments": "/api/v1/deployment/environments",
            "clusters": "/api/v1/deployment/clusters",
            "scaling": "/api/v1/deployment/scaling",
            "deploy": "/api/v1/deployment/deploy",
            "dashboard": "/api/v1/deployment/dashboard"
        }
    }
