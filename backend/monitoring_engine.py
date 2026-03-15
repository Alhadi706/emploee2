"""
Observability and Monitoring Engine
Created: March 5, 2026
Purpose: Track system health, performance, and usage metrics
"""

import asyncio
import uuid
import time
import psutil
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
from contextlib import asynccontextmanager

# Configure logging
logger = logging.getLogger(__name__)


# ============================================================================
# ENUMS
# ============================================================================

class MetricCategory(str, Enum):
    """Metric categories"""
    PERFORMANCE = "performance"
    USAGE = "usage"
    ERRORS = "errors"
    RESOURCES = "resources"
    BUSINESS = "business"
    HEALTH = "health"
    SECURITY = "security"


class HealthStatus(str, Enum):
    """Component health status"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    DOWN = "down"


class AlertSeverity(str, Enum):
    """Alert severity levels"""
    WARNING = "warning"
    CRITICAL = "critical"


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class Metric:
    """Core metric data structure"""
    metric_type: str
    value: float
    tenant_id: Optional[str] = None
    endpoint: Optional[str] = None
    component: Optional[str] = None
    operation: Optional[str] = None
    dimensions: Dict[str, Any] = field(default_factory=dict)
    timestamp: Optional[datetime] = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()


@dataclass
class Alert:
    """Alert data structure"""
    alert_id: str
    metric_type: str
    severity: AlertSeverity
    current_value: float
    threshold_value: float
    message: str
    component: Optional[str] = None
    endpoint: Optional[str] = None
    triggered_at: Optional[datetime] = None
    
    def __post_init__(self):
        if self.triggered_at is None:
            self.triggered_at = datetime.utcnow()


@dataclass
class HealthCheck:
    """Component health check result"""
    component: str
    status: HealthStatus
    last_check: datetime
    last_error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


# ============================================================================
# METRIC COLLECTOR
# ============================================================================

class MetricCollector:
    """
    Collects and persists metrics to database.
    Supports batching and async writes for performance.
    """
    
    def __init__(self, db_pool, batch_size: int = 100, flush_interval: float = 5.0):
        """
        Initialize metric collector
        
        Args:
            db_pool: AsyncPG database connection pool
            batch_size: Number of metrics to batch before writing
            flush_interval: Seconds between automatic flushes
        """
        self.db_pool = db_pool
        self.batch_size = batch_size
        self.flush_interval = flush_interval
        self.batch: List[Metric] = []
        self.batch_lock = asyncio.Lock()
        self.is_running = False
        
        logger.info(f"Metric Collector initialized (batch_size={batch_size}, flush_interval={flush_interval}s)")
    
    async def record(
        self,
        metric_type: str,
        value: float,
        tenant_id: Optional[str] = None,
        endpoint: Optional[str] = None,
        component: Optional[str] = None,
        operation: Optional[str] = None,
        dimensions: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Record a metric (adds to batch for async persistence)
        
        Returns:
            metric_id: UUID of recorded metric
        """
        metric = Metric(
            metric_type=metric_type,
            value=value,
            tenant_id=tenant_id,
            endpoint=endpoint,
            component=component,
            operation=operation,
            dimensions=dimensions or {}
        )
        
        async with self.batch_lock:
            self.batch.append(metric)
            
            # Auto-flush if batch is full
            if len(self.batch) >= self.batch_size:
                await self._flush_batch()
        
        # Generate metric ID (would be returned from DB in real implementation)
        return str(uuid.uuid4())
    
    async def _flush_batch(self):
        """Flush current batch to database"""
        if not self.batch:
            return
        
        batch_copy = self.batch.copy()
        self.batch.clear()
        
        try:
            async with self.db_pool.acquire() as conn:
                # Bulk insert metrics
                await conn.executemany("""
                    INSERT INTO system_metrics (
                        tenant_id, metric_type, value, endpoint, 
                        component, operation, dimensions, timestamp
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                """, [
                    (
                        uuid.UUID(m.tenant_id) if m.tenant_id else None,
                        m.metric_type,
                        m.value,
                        m.endpoint,
                        m.component,
                        m.operation,
                        m.dimensions,
                        m.timestamp
                    )
                    for m in batch_copy
                ])
                
            logger.debug(f"Flushed {len(batch_copy)} metrics to database")
            
        except Exception as e:
            logger.error(f"Failed to flush metrics batch: {e}")
            # Re-add to batch for retry
            async with self.batch_lock:
                self.batch.extend(batch_copy)
    
    async def start_background_flusher(self):
        """Start background task to periodically flush batches"""
        self.is_running = True
        logger.info("Starting background metric flusher")
        
        while self.is_running:
            try:
                await asyncio.sleep(self.flush_interval)
                async with self.batch_lock:
                    if self.batch:
                        await self._flush_batch()
            except Exception as e:
                logger.error(f"Error in background flusher: {e}")
    
    def stop_background_flusher(self):
        """Stop background flusher"""
        self.is_running = False
        logger.info("Stopping background metric flusher")
    
    async def flush(self):
        """Manually flush current batch"""
        async with self.batch_lock:
            await self._flush_batch()


# ============================================================================
# MONITORING ENGINE
# ============================================================================

class MonitoringEngine:
    """
    Core monitoring engine for tracking system metrics and health.
    Provides metric collection, alerting, and health checking.
    """
    
    def __init__(self, db_pool):
        """
        Initialize monitoring engine
        
        Args:
            db_pool: AsyncPG database connection pool
        """
        self.db_pool = db_pool
        self.metric_collector = MetricCollector(db_pool)
        self.alert_handlers: List[Callable] = []
        self.is_running = False
        
        # Cache for alert cooldowns (prevent alert spam)
        self.alert_cooldown_cache: Dict[str, datetime] = {}
        
        logger.info("Monitoring Engine initialized")
    
    # ========================================================================
    # METRIC RECORDING
    # ========================================================================
    
    async def record_metric(
        self,
        metric_type: str,
        value: float,
        **kwargs
    ) -> str:
        """
        Record a metric
        
        Args:
            metric_type: Type of metric (e.g., 'api_response_time')
            value: Metric value
            **kwargs: Additional context (tenant_id, endpoint, component, etc.)
        
        Returns:
            metric_id: UUID of recorded metric
        """
        return await self.metric_collector.record(metric_type, value, **kwargs)
    
    @asynccontextmanager
    async def track_time(
        self,
        metric_type: str = "api_response_time",
        **kwargs
    ):
        """
        Context manager to track execution time
        
        Usage:
            async with monitoring_engine.track_time('api_response_time', endpoint='/api/reports'):
                # Code to measure
                await process_request()
        """
        start_time = time.time()
        try:
            yield
        finally:
            duration_ms = (time.time() - start_time) * 1000
            await self.record_metric(metric_type, duration_ms, **kwargs)
    
    async def increment_counter(
        self,
        metric_type: str,
        increment: float = 1.0,
        **kwargs
    ):
        """
        Increment a counter metric
        
        Args:
            metric_type: Type of counter (e.g., 'api_request_count')
            increment: Amount to increment (default: 1)
            **kwargs: Additional context
        """
        await self.record_metric(metric_type, increment, **kwargs)
    
    async def record_error(
        self,
        error: Exception,
        component: Optional[str] = None,
        endpoint: Optional[str] = None,
        **kwargs
    ):
        """
        Record an error occurrence
        
        Args:
            error: Exception that occurred
            component: Component where error occurred
            endpoint: API endpoint (if applicable)
            **kwargs: Additional context
        """
        await self.increment_counter(
            'api_error_count',
            component=component,
            endpoint=endpoint,
            dimensions={
                'error_type': type(error).__name__,
                'error_message': str(error),
                **kwargs
            }
        )
    
    # ========================================================================
    # SYSTEM RESOURCE MONITORING
    # ========================================================================
    
    async def collect_system_metrics(self):
        """Collect system resource metrics (CPU, memory, disk)"""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            await self.record_metric('cpu_usage', cpu_percent, component='system')
            
            # Memory usage
            memory = psutil.virtual_memory()
            await self.record_metric('memory_usage', memory.percent, component='system')
            
            # Disk usage
            disk = psutil.disk_usage('/')
            await self.record_metric('disk_usage', disk.percent, component='system')
            
            # Disk I/O
            disk_io = psutil.disk_io_counters()
            if disk_io:
                await self.record_metric('disk_io_read', disk_io.read_bytes, component='system')
                await self.record_metric('disk_io_write', disk_io.write_bytes, component='system')
            
            logger.debug(f"System metrics: CPU={cpu_percent}%, Memory={memory.percent}%, Disk={disk.percent}%")
            
        except Exception as e:
            logger.error(f"Failed to collect system metrics: {e}")
    
    async def collect_database_metrics(self):
        """Collect database metrics (connection pool, query stats)"""
        try:
            async with self.db_pool.acquire() as conn:
                # Connection pool stats
                pool_size = self.db_pool.get_size()
                pool_free = self.db_pool.get_idle_size()
                pool_utilization = ((pool_size - pool_free) / pool_size * 100) if pool_size > 0 else 0
                
                await self.record_metric('db_connection_count', pool_size - pool_free, component='database')
                await self.record_metric('db_connection_pool_utilization', pool_utilization, component='database')
                
                # Query statistics (if pg_stat_statements extension is available)
                try:
                    query_stats = await conn.fetchrow("""
                        SELECT 
                            SUM(calls) as total_queries,
                            AVG(mean_exec_time) as avg_query_time
                        FROM pg_stat_statements
                        WHERE dbid = (SELECT oid FROM pg_database WHERE datname = current_database())
                    """)
                    
                    if query_stats:
                        await self.record_metric('db_query_count', query_stats['total_queries'], component='database')
                        await self.record_metric('db_query_time', query_stats['avg_query_time'], component='database')
                except:
                    # pg_stat_statements not available
                    pass
                
        except Exception as e:
            logger.error(f"Failed to collect database metrics: {e}")
    
    # ========================================================================
    # HEALTH CHECKING
    # ========================================================================
    
    async def check_component_health(self, component: str) -> HealthCheck:
        """
        Check health of a specific component
        
        Args:
            component: Component name (e.g., 'api_server', 'database')
        
        Returns:
            HealthCheck result
        """
        try:
            # Component-specific health checks
            if component == 'database':
                return await self._check_database_health()
            elif component == 'event_bus':
                return await self._check_event_bus_health()
            elif component == 'api_server':
                return await self._check_api_server_health()
            else:
                # Generic health check (component exists in DB)
                async with self.db_pool.acquire() as conn:
                    status_row = await conn.fetchrow("""
                        SELECT status, last_check, last_error
                        FROM system_health_status
                        WHERE component = $1
                    """, component)
                    
                    if status_row:
                        return HealthCheck(
                            component=component,
                            status=HealthStatus(status_row['status']),
                            last_check=status_row['last_check'],
                            last_error=status_row['last_error']
                        )
                    else:
                        # Component not found - assume healthy
                        return HealthCheck(
                            component=component,
                            status=HealthStatus.HEALTHY,
                            last_check=datetime.utcnow()
                        )
                        
        except Exception as e:
            logger.error(f"Health check failed for {component}: {e}")
            return HealthCheck(
                component=component,
                status=HealthStatus.DOWN,
                last_check=datetime.utcnow(),
                last_error=str(e)
            )
    
    async def _check_database_health(self) -> HealthCheck:
        """Check database health"""
        try:
            async with self.db_pool.acquire() as conn:
                # Simple query to verify connectivity
                await conn.fetchval("SELECT 1")
                
                # Check connection pool utilization
                pool_size = self.db_pool.get_size()
                pool_free = self.db_pool.get_idle_size()
                utilization = ((pool_size - pool_free) / pool_size * 100) if pool_size > 0 else 0
                
                # Degraded if pool is >90% utilized
                status = HealthStatus.DEGRADED if utilization > 90 else HealthStatus.HEALTHY
                
                return HealthCheck(
                    component='database',
                    status=status,
                    last_check=datetime.utcnow(),
                    metadata={
                        'pool_utilization': utilization,
                        'active_connections': pool_size - pool_free
                    }
                )
        except Exception as e:
            return HealthCheck(
                component='database',
                status=HealthStatus.DOWN,
                last_check=datetime.utcnow(),
                last_error=str(e)
            )
    
    async def _check_event_bus_health(self) -> HealthCheck:
        """Check event bus health"""
        try:
            async with self.db_pool.acquire() as conn:
                # Check for pending events older than 5 minutes
                pending_count = await conn.fetchval("""
                    SELECT COUNT(*)
                    FROM system_events
                    WHERE status = 'pending'
                    AND created_at < NOW() - INTERVAL '5 minutes'
                """)
                
                # Degraded if >100 old pending events
                status = HealthStatus.DEGRADED if pending_count > 100 else HealthStatus.HEALTHY
                
                return HealthCheck(
                    component='event_bus',
                    status=status,
                    last_check=datetime.utcnow(),
                    metadata={'old_pending_events': pending_count}
                )
        except Exception as e:
            return HealthCheck(
                component='event_bus',
                status=HealthStatus.DOWN,
                last_check=datetime.utcnow(),
                last_error=str(e)
            )
    
    async def _check_api_server_health(self) -> HealthCheck:
        """Check API server health"""
        try:
            # Check recent error rate
            async with self.db_pool.acquire() as conn:
                error_rate = await conn.fetchval("""
                    SELECT 
                        COALESCE(
                            100.0 * SUM(CASE WHEN metric_type = 'api_error_count' THEN value ELSE 0 END) /
                            NULLIF(SUM(CASE WHEN metric_type = 'api_request_count' THEN value ELSE 0 END), 0),
                            0
                        )
                    FROM system_metrics
                    WHERE timestamp > NOW() - INTERVAL '5 minutes'
                    AND metric_type IN ('api_request_count', 'api_error_count')
                """)
                
                # Degraded if error rate >5%, down if >20%
                if error_rate > 20:
                    status = HealthStatus.DOWN
                elif error_rate > 5:
                    status = HealthStatus.DEGRADED
                else:
                    status = HealthStatus.HEALTHY
                
                return HealthCheck(
                    component='api_server',
                    status=status,
                    last_check=datetime.utcnow(),
                    metadata={'error_rate_percent': float(error_rate)}
                )
        except Exception as e:
            return HealthCheck(
                component='api_server',
                status=HealthStatus.HEALTHY,  # Assume healthy if can't check
                last_check=datetime.utcnow(),
                last_error=str(e)
            )
    
    async def update_health_status(self, health_check: HealthCheck):
        """Update component health status in database"""
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO system_health_status (
                        component, status, last_check, last_error, metadata
                    ) VALUES ($1, $2, $3, $4, $5)
                    ON CONFLICT (component) DO UPDATE SET
                        status = EXCLUDED.status,
                        last_check = EXCLUDED.last_check,
                        last_error = EXCLUDED.last_error,
                        last_healthy = CASE 
                            WHEN EXCLUDED.status = 'healthy' THEN EXCLUDED.last_check
                            ELSE system_health_status.last_healthy
                        END,
                        consecutive_failures = CASE 
                            WHEN EXCLUDED.status = 'healthy' THEN 0
                            ELSE system_health_status.consecutive_failures + 1
                        END,
                        metadata = EXCLUDED.metadata
                """,
                    health_check.component,
                    health_check.status.value,
                    health_check.last_check,
                    health_check.last_error,
                    health_check.metadata
                )
        except Exception as e:
            logger.error(f"Failed to update health status for {health_check.component}: {e}")
    
    # ========================================================================
    # ALERTING
    # ========================================================================
    
    async def check_alerts(self):
        """Check for threshold breaches and trigger alerts"""
        try:
            async with self.db_pool.acquire() as conn:
                # Query for threshold breaches
                breaches = await conn.fetch("""
                    SELECT * FROM check_alert_thresholds()
                    WHERE should_alert = true
                """)
                
                for breach in breaches:
                    # Check cooldown
                    cooldown_key = f"{breach['threshold_id']}_{breach['metric_type']}"
                    if cooldown_key in self.alert_cooldown_cache:
                        last_alert = self.alert_cooldown_cache[cooldown_key]
                        if datetime.utcnow() - last_alert < timedelta(minutes=30):
                            continue  # Skip - still in cooldown
                    
                    # Create alert
                    alert = Alert(
                        alert_id=str(uuid.uuid4()),
                        metric_type=breach['metric_type'],
                        severity=AlertSeverity(breach['severity']),
                        current_value=float(breach['current_value']),
                        threshold_value=float(breach['threshold_value']),
                        message=f"{breach['metric_type']} {breach['severity']}: {breach['current_value']} (threshold: {breach['threshold_value']})"
                    )
                    
                    # Trigger alert
                    await self._trigger_alert(alert, breach['threshold_id'])
                    
                    # Update cooldown cache
                    self.alert_cooldown_cache[cooldown_key] = datetime.utcnow()
                    
        except Exception as e:
            logger.error(f"Failed to check alerts: {e}")
    
    async def _trigger_alert(self, alert: Alert, threshold_id: str):
        """Trigger an alert (persist and notify)"""
        try:
            async with self.db_pool.acquire() as conn:
                # Persist alert to history
                await conn.execute("""
                    INSERT INTO alert_history (
                        alert_id, threshold_id, metric_type, severity,
                        current_value, threshold_value, message, triggered_at
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                """,
                    uuid.UUID(alert.alert_id),
                    uuid.UUID(threshold_id),
                    alert.metric_type,
                    alert.severity.value,
                    alert.current_value,
                    alert.threshold_value,
                    alert.message,
                    alert.triggered_at
                )
            
            # Call registered alert handlers
            for handler in self.alert_handlers:
                try:
                    await handler(alert)
                except Exception as e:
                    logger.error(f"Alert handler failed: {e}")
            
            # Log alert
            log_method = logger.critical if alert.severity == AlertSeverity.CRITICAL else logger.warning
            log_method(f"🚨 ALERT [{alert.severity.value.upper()}] - {alert.message}")
            
        except Exception as e:
            logger.error(f"Failed to trigger alert: {e}")
    
    def register_alert_handler(self, handler: Callable):
        """
        Register a custom alert handler
        
        Args:
            handler: Async function that takes an Alert object
        
        Usage:
            async def send_slack_alert(alert: Alert):
                await slack_client.send_message(alert.message)
            
            monitoring_engine.register_alert_handler(send_slack_alert)
        """
        self.alert_handlers.append(handler)
        logger.info(f"Registered alert handler: {handler.__name__}")
    
    # ========================================================================
    # BACKGROUND TASKS
    # ========================================================================
    
    async def start_monitoring(self):
        """Start background monitoring tasks"""
        self.is_running = True
        logger.info("Starting monitoring engine background tasks")
        
        # Start metric collector background flusher
        asyncio.create_task(self.metric_collector.start_background_flusher())
        
        # Start monitoring loop
        asyncio.create_task(self._monitoring_loop())
    
    async def _monitoring_loop(self):
        """Main monitoring loop"""
        while self.is_running:
            try:
                # Collect system metrics every 60 seconds
                await self.collect_system_metrics()
                await self.collect_database_metrics()
                
                # Check component health
                for component in ['database', 'event_bus', 'api_server']:
                    health = await self.check_component_health(component)
                    await self.update_health_status(health)
                
                # Check for alerts
                await self.check_alerts()
                
                # Wait 60 seconds
                await asyncio.sleep(60)
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(60)
    
    def stop_monitoring(self):
        """Stop background monitoring"""
        self.is_running = False
        self.metric_collector.stop_background_flusher()
        logger.info("Stopped monitoring engine")


# ============================================================================
# GLOBAL INSTANCE
# ============================================================================

_monitoring_engine: Optional[MonitoringEngine] = None


def initialize_monitoring_engine(db_pool) -> MonitoringEngine:
    """Initialize global monitoring engine instance"""
    global _monitoring_engine
    _monitoring_engine = MonitoringEngine(db_pool)
    logger.info("Global monitoring engine initialized")
    return _monitoring_engine


def get_monitoring_engine() -> MonitoringEngine:
    """Get global monitoring engine instance"""
    if _monitoring_engine is None:
        raise RuntimeError("Monitoring engine not initialized. Call initialize_monitoring_engine() first.")
    return _monitoring_engine


# ============================================================================
# CONVENIENCE DECORATORS
# ============================================================================

def track_api_metrics(endpoint: str):
    """
    Decorator to automatically track API endpoint metrics
    
    Usage:
        @track_api_metrics('/api/v1/reports')
        async def get_reports():
            ...
    """
    def decorator(func):
        async def wrapper(*args, **kwargs):
            monitoring = get_monitoring_engine()
            
            # Track request count
            await monitoring.increment_counter('api_request_count', endpoint=endpoint)
            
            # Track response time
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                
                # Track success
                duration_ms = (time.time() - start_time) * 1000
                await monitoring.record_metric('api_response_time', duration_ms, endpoint=endpoint)
                await monitoring.increment_counter('api_success_count', endpoint=endpoint)
                
                return result
                
            except Exception as e:
                # Track error
                duration_ms = (time.time() - start_time) * 1000
                await monitoring.record_metric('api_response_time', duration_ms, endpoint=endpoint)
                await monitoring.record_error(e, endpoint=endpoint)
                raise
        
        return wrapper
    return decorator
