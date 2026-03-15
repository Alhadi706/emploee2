"""
Smart Deployment and Scaling Engine
Phase 31: Enterprise Platform - Digital Employees System

This engine manages large-scale deployment orchestration, automatic scaling,
and environment management for the entire platform.

Created: March 7, 2026
"""

import asyncio
import asyncpg
import json
import logging
import psutil
import time
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Set, Tuple
from dataclasses import dataclass, asdict, field
from enum import Enum

logger = logging.getLogger(__name__)


# ============================================================================
# ENUMERATIONS
# ============================================================================

class EnvironmentType(str, Enum):
    """Deployment environment types"""
    DEVELOPMENT = "development"
    TESTING = "testing"
    STAGING = "staging"
    PRODUCTION = "production"


class DeploymentStrategy(str, Enum):
    """Deployment strategy types"""
    ROLLING = "rolling"
    CANARY = "canary"
    BLUE_GREEN = "blue_green"
    RECREATE = "recreate"


class DeploymentStatus(str, Enum):
    """Deployment execution status"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"
    PAUSED = "paused"


class ScalingMetric(str, Enum):
    """Metrics for auto-scaling decisions"""
    CPU_USAGE = "cpu_usage"
    MEMORY_USAGE = "memory_usage"
    API_TRAFFIC = "api_traffic"
    EVENT_QUEUE_LOAD = "event_queue_load"
    RESPONSE_TIME = "response_time"
    ERROR_RATE = "error_rate"


class ScalingDirection(str, Enum):
    """Direction of scaling operations"""
    UP = "up"
    DOWN = "down"
    NONE = "none"


class ClusterStatus(str, Enum):
    """Cluster operational status"""
    ACTIVE = "active"
    DEGRADED = "degraded"
    MAINTENANCE = "maintenance"
    OFFLINE = "offline"


class NodeStatus(str, Enum):
    """Compute node status"""
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    DRAINING = "draining"
    OFFLINE = "offline"


class ServiceType(str, Enum):
    """Service types in the platform"""
    API_SERVER = "api_server"
    WORKER = "worker"
    DATABASE = "database"
    CACHE = "cache"
    MESSAGE_QUEUE = "message_queue"
    STORAGE = "storage"


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class DeploymentEnvironment:
    """Represents a deployment environment"""
    environment_id: int
    tenant_id: int
    environment_type: EnvironmentType
    environment_name: str
    configuration: Dict[str, Any]
    resource_limits: Dict[str, Any]
    active_clusters: List[int] = field(default_factory=list)
    status: str = "active"
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


@dataclass
class DeploymentCluster:
    """Represents a deployment cluster"""
    cluster_id: int
    environment_id: int
    cluster_name: str
    region: str
    capacity: Dict[str, Any]
    nodes: List[Dict[str, Any]] = field(default_factory=list)
    status: ClusterStatus = ClusterStatus.ACTIVE
    workload_distribution: Dict[str, float] = field(default_factory=dict)
    created_at: Optional[datetime] = None


@dataclass
class ScalingPolicy:
    """Auto-scaling policy definition"""
    policy_id: int
    service_type: ServiceType
    environment_id: int
    metric: ScalingMetric
    threshold_up: float
    threshold_down: float
    min_instances: int
    max_instances: int
    cooldown_seconds: int
    scaling_step: int = 1
    enabled: bool = True
    last_scale_time: Optional[datetime] = None


@dataclass
class DeploymentRecord:
    """Deployment execution record"""
    deployment_id: int
    tenant_id: int
    environment_id: int
    service_name: str
    version: str
    strategy: DeploymentStrategy
    status: DeploymentStatus
    progress_percentage: float = 0.0
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    deployed_by: Optional[str] = None
    rollback_available: bool = False
    previous_version: Optional[str] = None
    failure_reason: Optional[str] = None


@dataclass
class ServiceInstance:
    """Running service instance"""
    instance_id: str
    service_name: str
    service_type: ServiceType
    cluster_id: int
    node_id: str
    version: str
    status: str
    health_status: str
    cpu_usage: float = 0.0
    memory_usage: float = 0.0
    request_count: int = 0
    error_count: int = 0
    started_at: Optional[datetime] = None
    last_health_check: Optional[datetime] = None


@dataclass
class ScalingDecision:
    """Auto-scaling decision"""
    service_type: ServiceType
    environment_id: int
    current_instances: int
    target_instances: int
    direction: ScalingDirection
    reason: str
    metric: ScalingMetric
    metric_value: float
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class DeploymentPlan:
    """Deployment execution plan"""
    service_name: str
    version: str
    strategy: DeploymentStrategy
    target_instances: int
    batch_size: int
    health_check_interval: int
    rollback_on_failure: bool
    canary_percentage: Optional[float] = None
    steps: List[Dict[str, Any]] = field(default_factory=list)


# ============================================================================
# ENVIRONMENT MANAGER
# ============================================================================

class EnvironmentManager:
    """Manages deployment environments"""
    
    def __init__(self, db_pool: asyncpg.Pool):
        self.db_pool = db_pool
        self._environment_cache: Dict[int, DeploymentEnvironment] = {}
    
    async def create_environment(
        self,
        tenant_id: int,
        environment_type: EnvironmentType,
        environment_name: str,
        configuration: Dict[str, Any],
        resource_limits: Dict[str, Any]
    ) -> DeploymentEnvironment:
        """Create a new deployment environment"""
        try:
            query = """
            INSERT INTO deployment_environments (
                tenant_id, environment_type, environment_name,
                configuration, resource_limits, status
            )
            VALUES ($1, $2, $3, $4, $5, 'active')
            RETURNING environment_id, created_at, updated_at
            """
            
            row = await self.db_pool.fetchrow(
                query,
                tenant_id,
                environment_type.value,
                environment_name,
                json.dumps(configuration),
                json.dumps(resource_limits)
            )
            
            environment = DeploymentEnvironment(
                environment_id=row['environment_id'],
                tenant_id=tenant_id,
                environment_type=environment_type,
                environment_name=environment_name,
                configuration=configuration,
                resource_limits=resource_limits,
                created_at=row['created_at'],
                updated_at=row['updated_at']
            )
            
            self._environment_cache[environment.environment_id] = environment
            logger.info(f"Created environment: {environment_name} ({environment_type.value})")
            
            return environment
            
        except Exception as e:
            logger.error(f"Error creating environment: {e}")
            raise
    
    async def get_environment(self, environment_id: int) -> Optional[DeploymentEnvironment]:
        """Retrieve environment by ID"""
        if environment_id in self._environment_cache:
            return self._environment_cache[environment_id]
        
        try:
            query = """
            SELECT environment_id, tenant_id, environment_type, environment_name,
                   configuration, resource_limits, status, created_at, updated_at
            FROM deployment_environments
            WHERE environment_id = $1
            """
            
            row = await self.db_pool.fetchrow(query, environment_id)
            if not row:
                return None
            
            environment = DeploymentEnvironment(
                environment_id=row['environment_id'],
                tenant_id=row['tenant_id'],
                environment_type=EnvironmentType(row['environment_type']),
                environment_name=row['environment_name'],
                configuration=json.loads(row['configuration']),
                resource_limits=json.loads(row['resource_limits']),
                status=row['status'],
                created_at=row['created_at'],
                updated_at=row['updated_at']
            )
            
            self._environment_cache[environment_id] = environment
            return environment
            
        except Exception as e:
            logger.error(f"Error retrieving environment: {e}")
            return None
    
    async def list_environments(
        self,
        tenant_id: int,
        environment_type: Optional[EnvironmentType] = None
    ) -> List[DeploymentEnvironment]:
        """List environments for a tenant"""
        try:
            if environment_type:
                query = """
                SELECT environment_id, tenant_id, environment_type, environment_name,
                       configuration, resource_limits, status, created_at, updated_at
                FROM deployment_environments
                WHERE tenant_id = $1 AND environment_type = $2
                ORDER BY created_at DESC
                """
                rows = await self.db_pool.fetch(query, tenant_id, environment_type.value)
            else:
                query = """
                SELECT environment_id, tenant_id, environment_type, environment_name,
                       configuration, resource_limits, status, created_at, updated_at
                FROM deployment_environments
                WHERE tenant_id = $1
                ORDER BY created_at DESC
                """
                rows = await self.db_pool.fetch(query, tenant_id)
            
            environments = []
            for row in rows:
                env = DeploymentEnvironment(
                    environment_id=row['environment_id'],
                    tenant_id=row['tenant_id'],
                    environment_type=EnvironmentType(row['environment_type']),
                    environment_name=row['environment_name'],
                    configuration=json.loads(row['configuration']),
                    resource_limits=json.loads(row['resource_limits']),
                    status=row['status'],
                    created_at=row['created_at'],
                    updated_at=row['updated_at']
                )
                environments.append(env)
            
            return environments
            
        except Exception as e:
            logger.error(f"Error listing environments: {e}")
            return []


# ============================================================================
# CLUSTER ORCHESTRATOR
# ============================================================================

class ClusterOrchestrator:
    """Manages deployment clusters and node orchestration"""
    
    def __init__(self, db_pool: asyncpg.Pool):
        self.db_pool = db_pool
        self._cluster_cache: Dict[int, DeploymentCluster] = {}
    
    async def create_cluster(
        self,
        environment_id: int,
        cluster_name: str,
        region: str,
        capacity: Dict[str, Any]
    ) -> DeploymentCluster:
        """Create a new deployment cluster"""
        try:
            query = """
            INSERT INTO deployment_clusters (
                environment_id, cluster_name, region, capacity,
                status, workload_distribution
            )
            VALUES ($1, $2, $3, $4, $5, $6)
            RETURNING cluster_id, created_at
            """
            
            row = await self.db_pool.fetchrow(
                query,
                environment_id,
                cluster_name,
                region,
                json.dumps(capacity),
                ClusterStatus.ACTIVE.value,
                json.dumps({})
            )
            
            cluster = DeploymentCluster(
                cluster_id=row['cluster_id'],
                environment_id=environment_id,
                cluster_name=cluster_name,
                region=region,
                capacity=capacity,
                status=ClusterStatus.ACTIVE,
                created_at=row['created_at']
            )
            
            self._cluster_cache[cluster.cluster_id] = cluster
            logger.info(f"Created cluster: {cluster_name} in region {region}")
            
            return cluster
            
        except Exception as e:
            logger.error(f"Error creating cluster: {e}")
            raise
    
    async def register_node(
        self,
        cluster_id: int,
        node_id: str,
        node_specs: Dict[str, Any]
    ) -> bool:
        """Register a compute node to a cluster"""
        try:
            # Get current nodes
            query = "SELECT nodes FROM deployment_clusters WHERE cluster_id = $1"
            row = await self.db_pool.fetchrow(query, cluster_id)
            
            if not row:
                return False
            
            nodes = json.loads(row['nodes']) if row['nodes'] else []
            
            # Add new node
            node_data = {
                'node_id': node_id,
                'status': NodeStatus.HEALTHY.value,
                'specs': node_specs,
                'registered_at': datetime.utcnow().isoformat(),
                'last_heartbeat': datetime.utcnow().isoformat()
            }
            nodes.append(node_data)
            
            # Update cluster
            update_query = """
            UPDATE deployment_clusters
            SET nodes = $1, updated_at = NOW()
            WHERE cluster_id = $2
            """
            await self.db_pool.execute(update_query, json.dumps(nodes), cluster_id)
            
            # Invalidate cache
            if cluster_id in self._cluster_cache:
                del self._cluster_cache[cluster_id]
            
            logger.info(f"Registered node {node_id} to cluster {cluster_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error registering node: {e}")
            return False
    
    async def balance_workload(self, cluster_id: int) -> Dict[str, float]:
        """Balance workload across cluster nodes"""
        try:
            # Get service instances in cluster
            query = """
            SELECT node_id, COUNT(*) as instance_count,
                   AVG(cpu_usage) as avg_cpu,
                   AVG(memory_usage) as avg_memory
            FROM service_instances
            WHERE cluster_id = $1 AND status = 'running'
            GROUP BY node_id
            """
            
            rows = await self.db_pool.fetch(query, cluster_id)
            
            if not rows:
                return {}
            
            # Calculate distribution scores
            distribution = {}
            total_instances = sum(row['instance_count'] for row in rows)
            
            for row in rows:
                node_id = row['node_id']
                instance_ratio = row['instance_count'] / total_instances if total_instances > 0 else 0
                resource_score = (row['avg_cpu'] + row['avg_memory']) / 2
                
                # Balance score (lower is better)
                balance_score = (instance_ratio * 0.5) + (resource_score * 0.5)
                distribution[node_id] = balance_score
            
            # Update cluster workload distribution
            update_query = """
            UPDATE deployment_clusters
            SET workload_distribution = $1, updated_at = NOW()
            WHERE cluster_id = $2
            """
            await self.db_pool.execute(
                update_query,
                json.dumps(distribution),
                cluster_id
            )
            
            logger.info(f"Balanced workload for cluster {cluster_id}")
            return distribution
            
        except Exception as e:
            logger.error(f"Error balancing workload: {e}")
            return {}
    
    async def distribute_service(
        self,
        cluster_id: int,
        service_name: str,
        instance_count: int
    ) -> List[str]:
        """Distribute service instances across nodes"""
        try:
            # Get cluster nodes
            query = """
            SELECT nodes FROM deployment_clusters WHERE cluster_id = $1
            """
            row = await self.db_pool.fetchrow(query, cluster_id)
            
            if not row or not row['nodes']:
                return []
            
            nodes = json.loads(row['nodes'])
            healthy_nodes = [
                n for n in nodes
                if n['status'] == NodeStatus.HEALTHY.value
            ]
            
            if not healthy_nodes:
                return []
            
            # Distribute instances round-robin
            distributed_nodes = []
            for i in range(instance_count):
                node = healthy_nodes[i % len(healthy_nodes)]
                distributed_nodes.append(node['node_id'])
            
            logger.info(
                f"Distributed {instance_count} instances of {service_name} "
                f"across {len(healthy_nodes)} nodes"
            )
            
            return distributed_nodes
            
        except Exception as e:
            logger.error(f"Error distributing service: {e}")
            return []
    
    async def get_cluster_health(self, cluster_id: int) -> Dict[str, Any]:
        """Get comprehensive cluster health metrics"""
        try:
            # Get cluster info
            cluster_query = """
            SELECT cluster_name, status, nodes
            FROM deployment_clusters
            WHERE cluster_id = $1
            """
            cluster_row = await self.db_pool.fetchrow(cluster_query, cluster_id)
            
            if not cluster_row:
                return {}
            
            nodes = json.loads(cluster_row['nodes']) if cluster_row['nodes'] else []
            
            # Get instance metrics
            instance_query = """
            SELECT COUNT(*) as total_instances,
                   COUNT(*) FILTER (WHERE status = 'running') as running_instances,
                   COUNT(*) FILTER (WHERE health_status = 'healthy') as healthy_instances,
                   AVG(cpu_usage) as avg_cpu,
                   AVG(memory_usage) as avg_memory
            FROM service_instances
            WHERE cluster_id = $1
            """
            instance_row = await self.db_pool.fetchrow(instance_query, cluster_id)
            
            health = {
                'cluster_id': cluster_id,
                'cluster_name': cluster_row['cluster_name'],
                'status': cluster_row['status'],
                'total_nodes': len(nodes),
                'healthy_nodes': sum(1 for n in nodes if n['status'] == NodeStatus.HEALTHY.value),
                'total_instances': instance_row['total_instances'] or 0,
                'running_instances': instance_row['running_instances'] or 0,
                'healthy_instances': instance_row['healthy_instances'] or 0,
                'avg_cpu_usage': float(instance_row['avg_cpu']) if instance_row['avg_cpu'] else 0.0,
                'avg_memory_usage': float(instance_row['avg_memory']) if instance_row['avg_memory'] else 0.0
            }
            
            # Calculate health score
            if health['total_nodes'] > 0:
                node_health = health['healthy_nodes'] / health['total_nodes']
            else:
                node_health = 0
            
            if health['total_instances'] > 0:
                instance_health = health['healthy_instances'] / health['total_instances']
            else:
                instance_health = 1.0  # No instances is not unhealthy
            
            health['health_score'] = (node_health * 0.4 + instance_health * 0.6) * 100
            
            return health
            
        except Exception as e:
            logger.error(f"Error getting cluster health: {e}")
            return {}


# ============================================================================
# AUTO-SCALER
# ============================================================================

class AutoScaler:
    """Manages automatic scaling of services"""
    
    def __init__(self, db_pool: asyncpg.Pool):
        self.db_pool = db_pool
        self._scaling_policies: Dict[int, ScalingPolicy] = {}
        self._last_scale_time: Dict[Tuple[int, ServiceType], datetime] = {}
    
    async def create_scaling_policy(
        self,
        service_type: ServiceType,
        environment_id: int,
        metric: ScalingMetric,
        threshold_up: float,
        threshold_down: float,
        min_instances: int,
        max_instances: int,
        cooldown_seconds: int,
        scaling_step: int = 1
    ) -> ScalingPolicy:
        """Create an auto-scaling policy"""
        try:
            query = """
            INSERT INTO scaling_policies (
                service_type, environment_id, metric,
                threshold_up, threshold_down, min_instances,
                max_instances, cooldown_seconds, scaling_step, enabled
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, true)
            RETURNING policy_id
            """
            
            row = await self.db_pool.fetchrow(
                query,
                service_type.value,
                environment_id,
                metric.value,
                threshold_up,
                threshold_down,
                min_instances,
                max_instances,
                cooldown_seconds,
                scaling_step
            )
            
            policy = ScalingPolicy(
                policy_id=row['policy_id'],
                service_type=service_type,
                environment_id=environment_id,
                metric=metric,
                threshold_up=threshold_up,
                threshold_down=threshold_down,
                min_instances=min_instances,
                max_instances=max_instances,
                cooldown_seconds=cooldown_seconds,
                scaling_step=scaling_step,
                enabled=True
            )
            
            self._scaling_policies[policy.policy_id] = policy
            logger.info(f"Created scaling policy for {service_type.value}")
            
            return policy
            
        except Exception as e:
            logger.error(f"Error creating scaling policy: {e}")
            raise
    
    async def evaluate_scaling(
        self,
        environment_id: int,
        service_type: ServiceType
    ) -> Optional[ScalingDecision]:
        """Evaluate if scaling is needed for a service"""
        try:
            # Get active policy
            policy = await self._get_policy(environment_id, service_type)
            if not policy or not policy.enabled:
                return None
            
            # Check cooldown period
            key = (environment_id, service_type)
            if key in self._last_scale_time:
                elapsed = (datetime.utcnow() - self._last_scale_time[key]).total_seconds()
                if elapsed < policy.cooldown_seconds:
                    return None
            
            # Get current metric value
            metric_value = await self._get_metric_value(
                environment_id,
                service_type,
                policy.metric
            )
            
            if metric_value is None:
                return None
            
            # Get current instance count
            current_instances = await self._get_instance_count(
                environment_id,
                service_type
            )
            
            # Determine scaling direction
            direction = ScalingDirection.NONE
            target_instances = current_instances
            reason = ""
            
            if metric_value >= policy.threshold_up:
                if current_instances < policy.max_instances:
                    direction = ScalingDirection.UP
                    target_instances = min(
                        current_instances + policy.scaling_step,
                        policy.max_instances
                    )
                    reason = f"{policy.metric.value} at {metric_value:.2f}% exceeds threshold {policy.threshold_up}%"
            
            elif metric_value <= policy.threshold_down:
                if current_instances > policy.min_instances:
                    direction = ScalingDirection.DOWN
                    target_instances = max(
                        current_instances - policy.scaling_step,
                        policy.min_instances
                    )
                    reason = f"{policy.metric.value} at {metric_value:.2f}% below threshold {policy.threshold_down}%"
            
            if direction == ScalingDirection.NONE:
                return None
            
            decision = ScalingDecision(
                service_type=service_type,
                environment_id=environment_id,
                current_instances=current_instances,
                target_instances=target_instances,
                direction=direction,
                reason=reason,
                metric=policy.metric,
                metric_value=metric_value
            )
            
            logger.info(
                f"Scaling decision: {service_type.value} from {current_instances} "
                f"to {target_instances} instances ({direction.value})"
            )
            
            return decision
            
        except Exception as e:
            logger.error(f"Error evaluating scaling: {e}")
            return None
    
    async def _get_policy(
        self,
        environment_id: int,
        service_type: ServiceType
    ) -> Optional[ScalingPolicy]:
        """Get active scaling policy"""
        try:
            query = """
            SELECT policy_id, service_type, environment_id, metric,
                   threshold_up, threshold_down, min_instances,
                   max_instances, cooldown_seconds, scaling_step,
                   enabled, last_scale_time
            FROM scaling_policies
            WHERE environment_id = $1 AND service_type = $2 AND enabled = true
            ORDER BY created_at DESC
            LIMIT 1
            """
            
            row = await self.db_pool.fetchrow(query, environment_id, service_type.value)
            if not row:
                return None
            
            policy = ScalingPolicy(
                policy_id=row['policy_id'],
                service_type=ServiceType(row['service_type']),
                environment_id=row['environment_id'],
                metric=ScalingMetric(row['metric']),
                threshold_up=float(row['threshold_up']),
                threshold_down=float(row['threshold_down']),
                min_instances=row['min_instances'],
                max_instances=row['max_instances'],
                cooldown_seconds=row['cooldown_seconds'],
                scaling_step=row['scaling_step'],
                enabled=row['enabled'],
                last_scale_time=row['last_scale_time']
            )
            
            return policy
            
        except Exception as e:
            logger.error(f"Error getting policy: {e}")
            return None
    
    async def _get_metric_value(
        self,
        environment_id: int,
        service_type: ServiceType,
        metric: ScalingMetric
    ) -> Optional[float]:
        """Get current metric value for scaling decision"""
        try:
            if metric == ScalingMetric.CPU_USAGE:
                query = """
                SELECT AVG(cpu_usage) as value
                FROM service_instances
                WHERE environment_id = $1 AND service_type = $2 AND status = 'running'
                """
            elif metric == ScalingMetric.MEMORY_USAGE:
                query = """
                SELECT AVG(memory_usage) as value
                FROM service_instances
                WHERE environment_id = $1 AND service_type = $2 AND status = 'running'
                """
            elif metric == ScalingMetric.API_TRAFFIC:
                query = """
                SELECT SUM(request_count) as value
                FROM service_instances
                WHERE environment_id = $1 AND service_type = $2 AND status = 'running'
                  AND last_health_check > NOW() - INTERVAL '5 minutes'
                """
            elif metric == ScalingMetric.EVENT_QUEUE_LOAD:
                # This would integrate with event bus
                return 0.0  # Placeholder
            else:
                return 0.0
            
            row = await self.db_pool.fetchrow(query, environment_id, service_type.value)
            return float(row['value']) if row and row['value'] else 0.0
            
        except Exception as e:
            logger.error(f"Error getting metric value: {e}")
            return None
    
    async def _get_instance_count(
        self,
        environment_id: int,
        service_type: ServiceType
    ) -> int:
        """Get current number of running instances"""
        try:
            query = """
            SELECT COUNT(*) as count
            FROM service_instances
            WHERE environment_id = $1 AND service_type = $2 AND status = 'running'
            """
            
            row = await self.db_pool.fetchrow(query, environment_id, service_type.value)
            return row['count'] if row else 0
            
        except Exception as e:
            logger.error(f"Error getting instance count: {e}")
            return 0
    
    async def execute_scaling(self, decision: ScalingDecision) -> bool:
        """Execute a scaling decision"""
        try:
            # Record scaling event
            record_query = """
            INSERT INTO scaling_events (
                environment_id, service_type, metric, metric_value,
                previous_instances, target_instances, direction, reason
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            """
            
            await self.db_pool.execute(
                record_query,
                decision.environment_id,
                decision.service_type.value,
                decision.metric.value,
                decision.metric_value,
                decision.current_instances,
                decision.target_instances,
                decision.direction.value,
                decision.reason
            )
            
            # Update last scale time
            update_query = """
            UPDATE scaling_policies
            SET last_scale_time = NOW()
            WHERE environment_id = $1 AND service_type = $2
            """
            await self.db_pool.execute(
                update_query,
                decision.environment_id,
                decision.service_type.value
            )
            
            # Update cache
            key = (decision.environment_id, decision.service_type)
            self._last_scale_time[key] = datetime.utcnow()
            
            logger.info(f"Executed scaling: {decision.direction.value} for {decision.service_type.value}")
            return True
            
        except Exception as e:
            logger.error(f"Error executing scaling: {e}")
            return False


# ============================================================================
# DEPLOYMENT ORCHESTRATOR
# ============================================================================

class DeploymentOrchestrator:
    """Manages deployment automation and strategies"""
    
    def __init__(self, db_pool: asyncpg.Pool, cluster_orchestrator: ClusterOrchestrator):
        self.db_pool = db_pool
        self.cluster_orchestrator = cluster_orchestrator
        self._active_deployments: Dict[int, DeploymentRecord] = {}
    
    async def create_deployment(
        self,
        tenant_id: int,
        environment_id: int,
        service_name: str,
        version: str,
        strategy: DeploymentStrategy,
        deployed_by: str,
        plan: DeploymentPlan
    ) -> DeploymentRecord:
        """Create a new deployment"""
        try:
            # Get previous version for rollback
            prev_query = """
            SELECT version FROM deployment_history
            WHERE tenant_id = $1 AND environment_id = $2 AND service_name = $3
              AND status = 'completed'
            ORDER BY start_time DESC
            LIMIT 1
            """
            prev_row = await self.db_pool.fetchrow(prev_query, tenant_id, environment_id, service_name)
            previous_version = prev_row['version'] if prev_row else None
            
            # Create deployment record
            query = """
            INSERT INTO deployment_history (
                tenant_id, environment_id, service_name, version,
                strategy, status, deployed_by, previous_version, start_time
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, NOW())
            RETURNING deployment_id, start_time
            """
            
            row = await self.db_pool.fetchrow(
                query,
                tenant_id,
                environment_id,
                service_name,
                version,
                strategy.value,
                DeploymentStatus.PENDING.value,
                deployed_by,
                previous_version
            )
            
            deployment = DeploymentRecord(
                deployment_id=row['deployment_id'],
                tenant_id=tenant_id,
                environment_id=environment_id,
                service_name=service_name,
                version=version,
                strategy=strategy,
                status=DeploymentStatus.PENDING,
                start_time=row['start_time'],
                deployed_by=deployed_by,
                previous_version=previous_version,
                rollback_available=previous_version is not None
            )
            
            self._active_deployments[deployment.deployment_id] = deployment
            logger.info(f"Created deployment {deployment.deployment_id}: {service_name} v{version}")
            
            return deployment
            
        except Exception as e:
            logger.error(f"Error creating deployment: {e}")
            raise
    
    async def execute_deployment(
        self,
        deployment_id: int,
        plan: DeploymentPlan
    ) -> bool:
        """Execute a deployment based on strategy"""
        deployment = self._active_deployments.get(deployment_id)
        if not deployment:
            return False
        
        try:
            # Update status
            await self._update_deployment_status(
                deployment_id,
                DeploymentStatus.IN_PROGRESS
            )
            
            # Execute based on strategy
            if deployment.strategy == DeploymentStrategy.ROLLING:
                success = await self._execute_rolling_deployment(deployment, plan)
            elif deployment.strategy == DeploymentStrategy.CANARY:
                success = await self._execute_canary_deployment(deployment, plan)
            elif deployment.strategy == DeploymentStrategy.BLUE_GREEN:
                success = await self._execute_blue_green_deployment(deployment, plan)
            elif deployment.strategy == DeploymentStrategy.RECREATE:
                success = await self._execute_recreate_deployment(deployment, plan)
            else:
                success = False
            
            # Update final status
            if success:
                await self._update_deployment_status(
                    deployment_id,
                    DeploymentStatus.COMPLETED,
                    progress=100.0
                )
            else:
                await self._update_deployment_status(
                    deployment_id,
                    DeploymentStatus.FAILED,
                    failure_reason="Deployment execution failed"
                )
            
            return success
            
        except Exception as e:
            logger.error(f"Error executing deployment: {e}")
            await self._update_deployment_status(
                deployment_id,
                DeploymentStatus.FAILED,
                failure_reason=str(e)
            )
            return False
    
    async def _execute_rolling_deployment(
        self,
        deployment: DeploymentRecord,
        plan: DeploymentPlan
    ) -> bool:
        """Execute rolling deployment strategy"""
        try:
            logger.info(f"Starting rolling deployment for {deployment.service_name}")
            
            total_batches = (plan.target_instances + plan.batch_size - 1) // plan.batch_size
            
            for batch_num in range(total_batches):
                start_idx = batch_num * plan.batch_size
                end_idx = min(start_idx + plan.batch_size, plan.target_instances)
                batch_count = end_idx - start_idx
                
                logger.info(f"Deploying batch {batch_num + 1}/{total_batches}: {batch_count} instances")
                
                # Deploy batch
                success = await self._deploy_instances(
                    deployment,
                    batch_count,
                    plan.health_check_interval
                )
                
                if not success:
                    if plan.rollback_on_failure:
                        logger.warning("Rolling deployment failed, initiating rollback")
                        await self.rollback_deployment(deployment.deployment_id)
                    return False
                
                # Update progress
                progress = ((batch_num + 1) / total_batches) * 100
                await self._update_deployment_status(
                    deployment.deployment_id,
                    DeploymentStatus.IN_PROGRESS,
                    progress=progress
                )
                
                # Wait between batches
                if batch_num < total_batches - 1:
                    await asyncio.sleep(5)
            
            logger.info(f"Rolling deployment completed for {deployment.service_name}")
            return True
            
        except Exception as e:
            logger.error(f"Rolling deployment error: {e}")
            return False
    
    async def _execute_canary_deployment(
        self,
        deployment: DeploymentRecord,
        plan: DeploymentPlan
    ) -> bool:
        """Execute canary deployment strategy"""
        try:
            logger.info(f"Starting canary deployment for {deployment.service_name}")
            
            canary_count = max(1, int(plan.target_instances * (plan.canary_percentage or 0.1)))
            
            # Deploy canary instances
            logger.info(f"Deploying {canary_count} canary instances")
            success = await self._deploy_instances(
                deployment,
                canary_count,
                plan.health_check_interval
            )
            
            if not success:
                logger.warning("Canary deployment failed")
                return False
            
            await self._update_deployment_status(
                deployment.deployment_id,
                DeploymentStatus.IN_PROGRESS,
                progress=30.0
            )
            
            # Monitor canary for issues
            await asyncio.sleep(plan.health_check_interval)
            
            canary_healthy = await self._check_canary_health(deployment)
            if not canary_healthy:
                logger.warning("Canary health check failed, rolling back")
                if plan.rollback_on_failure:
                    await self.rollback_deployment(deployment.deployment_id)
                return False
            
            await self._update_deployment_status(
                deployment.deployment_id,
                DeploymentStatus.IN_PROGRESS,
                progress=50.0
            )
            
            # Deploy remaining instances
            remaining_count = plan.target_instances - canary_count
            logger.info(f"Deploying {remaining_count} remaining instances")
            
            success = await self._deploy_instances(
                deployment,
                remaining_count,
                plan.health_check_interval
            )
            
            if not success:
                if plan.rollback_on_failure:
                    await self.rollback_deployment(deployment.deployment_id)
                return False
            
            logger.info(f"Canary deployment completed for {deployment.service_name}")
            return True
            
        except Exception as e:
            logger.error(f"Canary deployment error: {e}")
            return False
    
    async def _execute_blue_green_deployment(
        self,
        deployment: DeploymentRecord,
        plan: DeploymentPlan
    ) -> bool:
        """Execute blue-green deployment strategy"""
        try:
            logger.info(f"Starting blue-green deployment for {deployment.service_name}")
            
            # Deploy green environment (new version)
            logger.info("Deploying green environment")
            success = await self._deploy_instances(
                deployment,
                plan.target_instances,
                plan.health_check_interval,
                environment_label="green"
            )
            
            if not success:
                logger.warning("Green environment deployment failed")
                return False
            
            await self._update_deployment_status(
                deployment.deployment_id,
                DeploymentStatus.IN_PROGRESS,
                progress=60.0
            )
            
            # Health check green environment
            await asyncio.sleep(plan.health_check_interval)
            green_healthy = await self._check_environment_health(deployment, "green")
            
            if not green_healthy:
                logger.warning("Green environment health check failed")
                return False
            
            await self._update_deployment_status(
                deployment.deployment_id,
                DeploymentStatus.IN_PROGRESS,
                progress=80.0
            )
            
            # Switch traffic from blue to green
            logger.info("Switching traffic to green environment")
            await self._switch_traffic(deployment, "blue", "green")
            
            await self._update_deployment_status(
                deployment.deployment_id,
                DeploymentStatus.IN_PROGRESS,
                progress=90.0
            )
            
            # Decommission blue environment (old version)
            logger.info("Decommissioning blue environment")
            await self._decommission_instances(deployment, environment_label="blue")
            
            logger.info(f"Blue-green deployment completed for {deployment.service_name}")
            return True
            
        except Exception as e:
            logger.error(f"Blue-green deployment error: {e}")
            return False
    
    async def _execute_recreate_deployment(
        self,
        deployment: DeploymentRecord,
        plan: DeploymentPlan
    ) -> bool:
        """Execute recreate deployment strategy"""
        try:
            logger.info(f"Starting recreate deployment for {deployment.service_name}")
            
            # Stop all existing instances
            logger.info("Stopping existing instances")
            await self._stop_all_instances(deployment)
            
            await self._update_deployment_status(
                deployment.deployment_id,
                DeploymentStatus.IN_PROGRESS,
                progress=30.0
            )
            
            # Deploy new instances
            logger.info(f"Deploying {plan.target_instances} new instances")
            success = await self._deploy_instances(
                deployment,
                plan.target_instances,
                plan.health_check_interval
            )
            
            if not success:
                logger.warning("Recreate deployment failed")
                if plan.rollback_on_failure:
                    await self.rollback_deployment(deployment.deployment_id)
                return False
            
            logger.info(f"Recreate deployment completed for {deployment.service_name}")
            return True
            
        except Exception as e:
            logger.error(f"Recreate deployment error: {e}")
            return False
    
    async def _deploy_instances(
        self,
        deployment: DeploymentRecord,
        count: int,
        health_check_interval: int,
        environment_label: str = "default"
    ) -> bool:
        """Deploy service instances"""
        try:
            # Get target cluster
            cluster_query = """
            SELECT cluster_id FROM deployment_clusters
            WHERE environment_id = $1 AND status = 'active'
            ORDER BY created_at DESC
            LIMIT 1
            """
            cluster_row = await self.db_pool.fetchrow(cluster_query, deployment.environment_id)
            
            if not cluster_row:
                logger.error("No active cluster found")
                return False
            
            cluster_id = cluster_row['cluster_id']
            
            # Distribute instances across nodes
            node_ids = await self.cluster_orchestrator.distribute_service(
                cluster_id,
                deployment.service_name,
                count
            )
            
            if len(node_ids) < count:
                logger.error("Insufficient nodes for deployment")
                return False
            
            # Create service instances
            for i, node_id in enumerate(node_ids):
                instance_id = f"{deployment.service_name}-{deployment.version}-{environment_label}-{i}"
                
                insert_query = """
                INSERT INTO service_instances (
                    instance_id, service_name, service_type, cluster_id, node_id,
                    version, environment_id, status, health_status, environment_label, started_at
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7, 'running', 'healthy', $8, NOW())
                """
                
                await self.db_pool.execute(
                    insert_query,
                    instance_id,
                    deployment.service_name,
                    ServiceType.API_SERVER.value,  # Default, would come from deployment config
                    cluster_id,
                    node_id,
                    deployment.version,
                    deployment.environment_id,
                    environment_label
                )
            
            # Wait for health checks
            await asyncio.sleep(health_check_interval)
            
            # Verify instances are healthy
            health_query = """
            SELECT COUNT(*) as count
            FROM service_instances
            WHERE service_name = $1 AND version = $2 AND environment_label = $3
              AND status = 'running' AND health_status = 'healthy'
            """
            health_row = await self.db_pool.fetchrow(
                health_query,
                deployment.service_name,
                deployment.version,
                environment_label
            )
            
            healthy_count = health_row['count'] if health_row else 0
            
            if healthy_count < count:
                logger.warning(f"Only {healthy_count}/{count} instances are healthy")
                return False
            
            logger.info(f"Successfully deployed {count} instances")
            return True
            
        except Exception as e:
            logger.error(f"Error deploying instances: {e}")
            return False
    
    async def _check_canary_health(self, deployment: DeploymentRecord) -> bool:
        """Check health of canary instances"""
        try:
            query = """
            SELECT COUNT(*) as total,
                   COUNT(*) FILTER (WHERE health_status = 'healthy') as healthy,
                   AVG(error_count) as avg_errors
            FROM service_instances
            WHERE service_name = $1 AND version = $2
              AND status = 'running'
              AND started_at > NOW() - INTERVAL '10 minutes'
            """
            
            row = await self.db_pool.fetchrow(query, deployment.service_name, deployment.version)
            
            if not row or row['total'] == 0:
                return False
            
            health_ratio = row['healthy'] / row['total']
            avg_errors = float(row['avg_errors']) if row['avg_errors'] else 0
            
            # Canary is healthy if >90% instances healthy and low error rate
            return health_ratio > 0.9 and avg_errors < 10
            
        except Exception as e:
            logger.error(f"Error checking canary health: {e}")
            return False
    
    async def _check_environment_health(
        self,
        deployment: DeploymentRecord,
        environment_label: str
    ) -> bool:
        """Check health of deployment environment"""
        try:
            query = """
            SELECT COUNT(*) as total,
                   COUNT(*) FILTER (WHERE health_status = 'healthy') as healthy
            FROM service_instances
            WHERE service_name = $1 AND version = $2 AND environment_label = $3
              AND status = 'running'
            """
            
            row = await self.db_pool.fetchrow(
                query,
                deployment.service_name,
                deployment.version,
                environment_label
            )
            
            if not row or row['total'] == 0:
                return False
            
            health_ratio = row['healthy'] / row['total']
            return health_ratio > 0.95
            
        except Exception as e:
            logger.error(f"Error checking environment health: {e}")
            return False
    
    async def _switch_traffic(
        self,
        deployment: DeploymentRecord,
        from_env: str,
        to_env: str
    ) -> bool:
        """Switch traffic between environments"""
        try:
            # This would integrate with load balancer/service mesh
            # For now, we update instance labels
            
            query = """
            UPDATE service_instances
            SET environment_label = 'active', updated_at = NOW()
            WHERE service_name = $1 AND environment_label = $2
            """
            
            await self.db_pool.execute(query, deployment.service_name, to_env)
            
            logger.info(f"Switched traffic from {from_env} to {to_env}")
            return True
            
        except Exception as e:
            logger.error(f"Error switching traffic: {e}")
            return False
    
    async def _stop_all_instances(self, deployment: DeploymentRecord) -> bool:
        """Stop all instances of a service"""
        try:
            query = """
            UPDATE service_instances
            SET status = 'stopped', updated_at = NOW()
            WHERE service_name = $1 AND environment_id = $2 AND status = 'running'
            """
            
            await self.db_pool.execute(
                query,
                deployment.service_name,
                deployment.environment_id
            )
            
            logger.info(f"Stopped all instances of {deployment.service_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error stopping instances: {e}")
            return False
    
    async def _decommission_instances(
        self,
        deployment: DeploymentRecord,
        environment_label: str
    ) -> bool:
        """Decommission instances from an environment"""
        try:
            query = """
            DELETE FROM service_instances
            WHERE service_name = $1 AND environment_label = $2
            """
            
            await self.db_pool.execute(query, deployment.service_name, environment_label)
            
            logger.info(f"Decommissioned {environment_label} instances")
            return True
            
        except Exception as e:
            logger.error(f"Error decommissioning instances: {e}")
            return False
    
    async def _update_deployment_status(
        self,
        deployment_id: int,
        status: DeploymentStatus,
        progress: Optional[float] = None,
        failure_reason: Optional[str] = None
    ) -> bool:
        """Update deployment status"""
        try:
            updates = ["status = $2"]
            params = [deployment_id, status.value]
            param_count = 3
            
            if progress is not None:
                updates.append(f"progress_percentage = ${param_count}")
                params.append(progress)
                param_count += 1
            
            if failure_reason:
                updates.append(f"failure_reason = ${param_count}")
                params.append(failure_reason)
                param_count += 1
            
            if status in [DeploymentStatus.COMPLETED, DeploymentStatus.FAILED, DeploymentStatus.ROLLED_BACK]:
                updates.append("end_time = NOW()")
            
            query = f"""
            UPDATE deployment_history
            SET {', '.join(updates)}, updated_at = NOW()
            WHERE deployment_id = $1
            """
            
            await self.db_pool.execute(query, *params)
            
            # Update cache
            if deployment_id in self._active_deployments:
                self._active_deployments[deployment_id].status = status
                if progress is not None:
                    self._active_deployments[deployment_id].progress_percentage = progress
                if failure_reason:
                    self._active_deployments[deployment_id].failure_reason = failure_reason
            
            return True
            
        except Exception as e:
            logger.error(f"Error updating deployment status: {e}")
            return False
    
    async def rollback_deployment(self, deployment_id: int) -> bool:
        """Rollback a deployment to previous version"""
        deployment = self._active_deployments.get(deployment_id)
        if not deployment or not deployment.previous_version:
            return False
        
        try:
            logger.info(
                f"Rolling back {deployment.service_name} from {deployment.version} "
                f"to {deployment.previous_version}"
            )
            
            # Stop current version instances
            stop_query = """
            UPDATE service_instances
            SET status = 'stopped', updated_at = NOW()
            WHERE service_name = $1 AND version = $2 AND environment_id = $3
            """
            await self.db_pool.execute(
                stop_query,
                deployment.service_name,
                deployment.version,
                deployment.environment_id
            )
            
            # Restart previous version instances
            restart_query = """
            UPDATE service_instances
            SET status = 'running', health_status = 'healthy', updated_at = NOW()
            WHERE service_name = $1 AND version = $2 AND environment_id = $3
            """
            await self.db_pool.execute(
                restart_query,
                deployment.service_name,
                deployment.previous_version,
                deployment.environment_id
            )
            
            # Update deployment status
            await self._update_deployment_status(
                deployment_id,
                DeploymentStatus.ROLLED_BACK,
                failure_reason="Rolled back due to deployment failure"
            )
            
            logger.info(f"Rollback completed for {deployment.service_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error rolling back deployment: {e}")
            return False
    
    async def get_deployment_status(self, deployment_id: int) -> Optional[DeploymentRecord]:
        """Get current status of a deployment"""
        try:
            query = """
            SELECT deployment_id, tenant_id, environment_id, service_name,
                   version, strategy, status, progress_percentage,
                   start_time, end_time, deployed_by, previous_version,
                   rollback_available, failure_reason
            FROM deployment_history
            WHERE deployment_id = $1
            """
            
            row = await self.db_pool.fetchrow(query, deployment_id)
            if not row:
                return None
            
            deployment = DeploymentRecord(
                deployment_id=row['deployment_id'],
                tenant_id=row['tenant_id'],
                environment_id=row['environment_id'],
                service_name=row['service_name'],
                version=row['version'],
                strategy=DeploymentStrategy(row['strategy']),
                status=DeploymentStatus(row['status']),
                progress_percentage=float(row['progress_percentage']),
                start_time=row['start_time'],
                end_time=row['end_time'],
                deployed_by=row['deployed_by'],
                previous_version=row['previous_version'],
                rollback_available=row['rollback_available'],
                failure_reason=row['failure_reason']
            )
            
            return deployment
            
        except Exception as e:
            logger.error(f"Error getting deployment status: {e}")
            return None


# ============================================================================
# MAIN ENGINE
# ============================================================================

class DeploymentScalingEngine:
    """
    Main Smart Deployment and Scaling Engine
    
    Manages:
    - Deployment environment lifecycle
    - Cluster orchestration and load balancing
    - Automatic service scaling
    - Deployment automation with multiple strategies
    - Integration with platform health and monitoring
    """
    
    def __init__(self, db_pool: asyncpg.Pool):
        self.db_pool = db_pool
        
        # Sub-components
        self.environment_manager = EnvironmentManager(db_pool)
        self.cluster_orchestrator = ClusterOrchestrator(db_pool)
        self.auto_scaler = AutoScaler(db_pool)
        self.deployment_orchestrator = DeploymentOrchestrator(db_pool, self.cluster_orchestrator)
        
        # Background tasks
        self._scaling_task: Optional[asyncio.Task] = None
        self._health_monitoring_task: Optional[asyncio.Task] = None
        self._running = False
        
        logger.info("Deployment and Scaling Engine initialized")
    
    async def start(self):
        """Start the engine and background tasks"""
        if self._running:
            return
        
        self._running = True
        self._scaling_task = asyncio.create_task(self._auto_scaling_loop())
        self._health_monitoring_task = asyncio.create_task(self._health_monitoring_loop())
        
        logger.info("Deployment and Scaling Engine started")
    
    async def stop(self):
        """Stop the engine and background tasks"""
        self._running = False
        
        if self._scaling_task:
            self._scaling_task.cancel()
            try:
                await self._scaling_task
            except asyncio.CancelledError:
                pass
        
        if self._health_monitoring_task:
            self._health_monitoring_task.cancel()
            try:
                await self._health_monitoring_task
            except asyncio.CancelledError:
                pass
        
        logger.info("Deployment and Scaling Engine stopped")
    
    async def _auto_scaling_loop(self):
        """Background task for auto-scaling evaluation"""
        while self._running:
            try:
                # Get all active environments
                env_query = """
                SELECT DISTINCT environment_id
                FROM deployment_environments
                WHERE status = 'active'
                """
                rows = await self.db_pool.fetch(env_query)
                
                for row in rows:
                    environment_id = row['environment_id']
                    
                    # Evaluate scaling for each service type
                    for service_type in ServiceType:
                        decision = await self.auto_scaler.evaluate_scaling(
                            environment_id,
                            service_type
                        )
                        
                        if decision:
                            await self.auto_scaler.execute_scaling(decision)
                
                # Run every 60 seconds
                await asyncio.sleep(60)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in auto-scaling loop: {e}")
                await asyncio.sleep(60)
    
    async def _health_monitoring_loop(self):
        """Background task for cluster health monitoring"""
        while self._running:
            try:
                # Get all active clusters
                cluster_query = """
                SELECT cluster_id
                FROM deployment_clusters
                WHERE status = 'active'
                """
                rows = await self.db_pool.fetch(cluster_query)
                
                for row in rows:
                    cluster_id = row['cluster_id']
                    
                    # Get cluster health
                    health = await self.cluster_orchestrator.get_cluster_health(cluster_id)
                    
                    # Balance workload if needed
                    if health.get('health_score', 100) < 80:
                        await self.cluster_orchestrator.balance_workload(cluster_id)
                
                # Run every 5 minutes
                await asyncio.sleep(300)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in health monitoring loop: {e}")
                await asyncio.sleep(300)
    
    async def get_deployment_dashboard(self, tenant_id: int) -> Dict[str, Any]:
        """Get comprehensive deployment dashboard"""
        try:
            dashboard = {
                'tenant_id': tenant_id,
                'timestamp': datetime.utcnow().isoformat(),
                'environments': [],
                'clusters': [],
                'active_deployments': [],
                'scaling_policies': [],
                'summary': {}
            }
            
            # Get environments
            environments = await self.environment_manager.list_environments(tenant_id)
            dashboard['environments'] = [
                {
                    'environment_id': env.environment_id,
                    'name': env.environment_name,
                    'type': env.environment_type.value,
                    'status': env.status
                }
                for env in environments
            ]
            
            # Get clusters
            cluster_query = """
            SELECT c.cluster_id, c.cluster_name, c.region, c.status,
                   e.environment_name, e.environment_type
            FROM deployment_clusters c
            JOIN deployment_environments e ON c.environment_id = e.environment_id
            WHERE e.tenant_id = $1
            ORDER BY c.created_at DESC
            """
            cluster_rows = await self.db_pool.fetch(cluster_query, tenant_id)
            
            for row in cluster_rows:
                health = await self.cluster_orchestrator.get_cluster_health(row['cluster_id'])
                dashboard['clusters'].append({
                    'cluster_id': row['cluster_id'],
                    'name': row['cluster_name'],
                    'region': row['region'],
                    'status': row['status'],
                    'environment': row['environment_name'],
                    'health_score': health.get('health_score', 0)
                })
            
            # Get active deployments
            deployment_query = """
            SELECT deployment_id, service_name, version, strategy, status,
                   progress_percentage, start_time
            FROM deployment_history
            WHERE tenant_id = $1 AND status IN ('pending', 'in_progress')
            ORDER BY start_time DESC
            """
            deployment_rows = await self.db_pool.fetch(deployment_query, tenant_id)
            
            dashboard['active_deployments'] = [
                {
                    'deployment_id': row['deployment_id'],
                    'service': row['service_name'],
                    'version': row['version'],
                    'strategy': row['strategy'],
                    'status': row['status'],
                    'progress': float(row['progress_percentage']),
                    'started': row['start_time'].isoformat() if row['start_time'] else None
                }
                for row in deployment_rows
            ]
            
            # Get summary statistics
            summary_query = """
            SELECT
                COUNT(DISTINCT environment_id) as total_environments,
                COUNT(DISTINCT cluster_id) as total_clusters,
                COUNT(*) FILTER (WHERE status = 'completed') as successful_deployments,
                COUNT(*) FILTER (WHERE status = 'failed') as failed_deployments,
                COUNT(*) FILTER (WHERE status IN ('pending', 'in_progress')) as active_deployments
            FROM deployment_history
            WHERE tenant_id = $1 AND start_time > NOW() - INTERVAL '30 days'
            """
            summary_row = await self.db_pool.fetchrow(summary_query, tenant_id)
            
            dashboard['summary'] = {
                'total_environments': len(environments),
                'total_clusters': len(dashboard['clusters']),
                'successful_deployments_30d': summary_row['successful_deployments'],
                'failed_deployments_30d': summary_row['failed_deployments'],
                'active_deployments': summary_row['active_deployments']
            }
            
            return dashboard
            
        except Exception as e:
            logger.error(f"Error getting deployment dashboard: {e}")
            return {}


# ============================================================================
# INITIALIZATION
# ============================================================================

_engine_instance: Optional[DeploymentScalingEngine] = None


async def initialize_deployment_scaling_engine(db_pool: asyncpg.Pool) -> DeploymentScalingEngine:
    """Initialize the Deployment and Scaling Engine"""
    global _engine_instance
    
    if _engine_instance is None:
        _engine_instance = DeploymentScalingEngine(db_pool)
        await _engine_instance.start()
        logger.info("Deployment and Scaling Engine initialized and started")
    
    return _engine_instance


def get_deployment_scaling_engine() -> Optional[DeploymentScalingEngine]:
    """Get the initialized engine instance"""
    return _engine_instance
