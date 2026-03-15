"""
System Resilience and Reliability Engine
=========================================

Purpose: Protect the platform against overload, duplicate events, and external service failures

Features:
    1. Rate Limiting - Prevent excessive requests per user/IP/endpoint
    2. Event Deduplication - Detect and reject duplicate events using SHA-256 hashing
    3. Retry Queue - Retry failed events with exponential backoff (1s, 2s, 4s, 8s...)
    4. Dead Letter Queue - Store permanently failed events for manual review
    5. System Overload Detection - Monitor CPU, API latency, event queue backlog
    6. Automatic Cleanup - TTL-based cleanup of old logs and expired entries

Integration:
    - event_bus: Subscribe to events and apply deduplication
    - monitoring_engine: Send system health metrics and alerts
    - workflow_engine: Coordinate retry processing

Author: Digital Employees Platform
Created: 2026-03-06
"""

import asyncio
import hashlib
import json
import time
import psutil
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


# =====================================================
# DATA CLASSES
# =====================================================

@dataclass
class RateLimitConfig:
    """Rate limit configuration"""
    threshold: int          # Max requests allowed
    window_minutes: int     # Time window in minutes
    block_duration: int     # Block duration in seconds if exceeded


@dataclass
class RetryConfig:
    """Retry configuration"""
    max_retries: int = 7
    base_delay_seconds: int = 1
    max_delay_seconds: int = 3600  # 1 hour
    strategy: str = 'exponential_backoff'  # or 'fixed_interval'


@dataclass
class SystemThresholds:
    """System overload thresholds"""
    cpu_percent: float = 80.0
    memory_percent: float = 85.0
    api_latency_ms: float = 1000.0
    event_queue_backlog: int = 1000
    retry_queue_backlog: int = 500
    error_rate_percent: float = 5.0


# =====================================================
# RESILIENCE ENGINE
# =====================================================

class ResilienceEngine:
    """
    System Resilience and Reliability Engine
    
    Protects the platform against:
        - Request overload (rate limiting)
        - Duplicate events (deduplication)
        - Service failures (retry + dead letter queue)
        - System overload (CPU, latency, queue monitoring)
    """
    
    def __init__(self, db_pool):
        """
        Initialize Resilience Engine
        
        Args:
            db_pool: Database connection pool
        """
        self.db_pool = db_pool
        
        # Integration references
        self.event_bus = None
        self.monitoring_engine = None
        self.workflow_engine = None
        
        # Configuration
        self.rate_limit_configs: Dict[str, RateLimitConfig] = {}
        self.retry_config = RetryConfig()
        self.system_thresholds = SystemThresholds()
        
        # Default rate limits (can be overridden per endpoint)
        self.default_rate_limit = RateLimitConfig(
            threshold=100,      # 100 requests
            window_minutes=1,   # per minute
            block_duration=60   # block for 60 seconds
        )
        
        # System metrics cache
        self.metrics_cache = {
            'api_latencies': [],
            'request_count': 0,
            'error_count': 0,
            'last_snapshot_time': time.time()
        }
        
        # Background workers
        self.retry_worker_running = False
        self.cleanup_worker_running = False
        self.health_monitor_running = False
        
        logger.info("ResilienceEngine initialized")
    
    # =====================================================
    # INTEGRATION METHODS
    # =====================================================
    
    def integrate_with_event_bus(self, event_bus):
        """Integrate with event bus for event deduplication"""
        self.event_bus = event_bus
        logger.info("Integrated with event bus")
    
    def integrate_with_monitoring_engine(self, monitoring_engine):
        """Integrate with monitoring engine for system health alerts"""
        self.monitoring_engine = monitoring_engine
        logger.info("Integrated with monitoring engine")
    
    def integrate_with_workflow_engine(self, workflow_engine):
        """Integrate with workflow engine for retry coordination"""
        self.workflow_engine = workflow_engine
        logger.info("Integrated with workflow engine")
    
    # =====================================================
    # RATE LIMITING
    # =====================================================
    
    def set_rate_limit(self, endpoint: str, threshold: int, window_minutes: int = 1, block_duration: int = 60):
        """
        Set rate limit for specific endpoint
        
        Args:
            endpoint: API endpoint path
            threshold: Max requests allowed in window
            window_minutes: Time window in minutes
            block_duration: Block duration in seconds if exceeded
        """
        self.rate_limit_configs[endpoint] = RateLimitConfig(
            threshold=threshold,
            window_minutes=window_minutes,
            block_duration=block_duration
        )
        logger.info(f"Rate limit set for {endpoint}: {threshold} requests per {window_minutes} minute(s)")
    
    async def check_rate_limit(
        self,
        tenant_id: str,
        endpoint: str,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        http_method: str = 'GET'
    ) -> Tuple[bool, Optional[str]]:
        """
        Check if request should be rate limited
        
        Args:
            tenant_id: Tenant identifier
            endpoint: API endpoint path
            user_id: User identifier (optional)
            ip_address: Client IP address (optional)
            http_method: HTTP method
        
        Returns:
            Tuple of (is_allowed, block_reason)
            - is_allowed: True if request is allowed, False if blocked
            - block_reason: Reason for blocking (if blocked)
        """
        # Get rate limit config for endpoint (or use default)
        config = self.rate_limit_configs.get(endpoint, self.default_rate_limit)
        
        async with self.db_pool.acquire() as conn:
            # Check current request count in window
            window_start = datetime.now() - timedelta(minutes=config.window_minutes)
            
            query = """
                SELECT COALESCE(SUM(request_count), 0) as total_requests
                FROM rate_limit_logs
                WHERE tenant_id = $1
                  AND endpoint = $2
                  AND timestamp >= $3
            """
            
            params = [tenant_id, endpoint, window_start]
            
            # Add user_id or ip_address filter if provided
            if user_id:
                query += " AND user_id = $4"
                params.append(user_id)
            elif ip_address:
                query += " AND ip_address = $4"
                params.append(ip_address)
            
            result = await conn.fetchrow(query, *params)
            total_requests = result['total_requests']
            
            # Check if threshold exceeded
            if total_requests >= config.threshold:
                # Log blocked request
                await self._log_rate_limit(
                    conn,
                    tenant_id,
                    endpoint,
                    user_id,
                    ip_address,
                    http_method,
                    config,
                    is_blocked=True
                )
                
                block_reason = f"Rate limit exceeded: {total_requests}/{config.threshold} requests in {config.window_minutes} minute(s)"
                return False, block_reason
            
            # Log allowed request
            await self._log_rate_limit(
                conn,
                tenant_id,
                endpoint,
                user_id,
                ip_address,
                http_method,
                config,
                is_blocked=False
            )
            
            return True, None
    
    async def _log_rate_limit(
        self,
        conn,
        tenant_id: str,
        endpoint: str,
        user_id: Optional[str],
        ip_address: Optional[str],
        http_method: str,
        config: RateLimitConfig,
        is_blocked: bool
    ):
        """Log rate limit check to database"""
        window_start = datetime.now() - timedelta(minutes=config.window_minutes)
        window_end = datetime.now()
        
        await conn.execute("""
            INSERT INTO rate_limit_logs (
                tenant_id,
                user_id,
                ip_address,
                endpoint,
                http_method,
                request_count,
                rate_limit_window,
                rate_limit_threshold,
                is_blocked,
                window_start,
                window_end,
                blocked_reason
            ) VALUES ($1, $2, $3, $4, $5, 1, $6, $7, $8, $9, $10, $11)
        """,
            tenant_id,
            user_id,
            ip_address,
            endpoint,
            http_method,
            f"{config.window_minutes}minute" if config.window_minutes == 1 else f"{config.window_minutes}minutes",
            config.threshold,
            is_blocked,
            window_start,
            window_end,
            "Rate limit exceeded" if is_blocked else None
        )
    
    # =====================================================
    # EVENT DEDUPLICATION
    # =====================================================
    
    def calculate_event_hash(self, event_data: Dict[str, Any]) -> str:
        """
        Calculate SHA-256 hash of event data for deduplication
        
        Args:
            event_data: Event data dictionary
        
        Returns:
            SHA-256 hash string (64 characters)
        """
        # Sort keys for consistent hashing
        sorted_data = json.dumps(event_data, sort_keys=True)
        hash_object = hashlib.sha256(sorted_data.encode('utf-8'))
        return hash_object.hexdigest()
    
    async def is_duplicate_event(
        self,
        tenant_id: str,
        event_type: str,
        event_data: Dict[str, Any],
        source_id: Optional[str] = None,
        ttl_hours: int = 24
    ) -> Tuple[bool, Optional[str]]:
        """
        Check if event is a duplicate
        
        Args:
            tenant_id: Tenant identifier
            event_type: Type of event
            event_data: Event data dictionary
            source_id: Source system/entity ID
            ttl_hours: Time-to-live for deduplication entry (default 24 hours)
        
        Returns:
            Tuple of (is_duplicate, dedup_id)
            - is_duplicate: True if event is duplicate, False if new
            - dedup_id: Deduplication ID if exists
        """
        event_hash = self.calculate_event_hash(event_data)
        
        async with self.db_pool.acquire() as conn:
            # Check if hash exists
            result = await conn.fetchrow("""
                SELECT dedup_id, duplicate_count
                FROM event_deduplication
                WHERE event_hash = $1
                  AND expires_at > NOW()
            """, event_hash)
            
            if result:
                # Duplicate detected - update count and last_seen_at
                await conn.execute("""
                    UPDATE event_deduplication
                    SET duplicate_count = duplicate_count + 1,
                        last_seen_at = NOW()
                    WHERE dedup_id = $1
                """, result['dedup_id'])
                
                logger.warning(f"Duplicate event detected: {event_type} (hash: {event_hash[:16]}..., count: {result['duplicate_count'] + 1})")
                return True, str(result['dedup_id'])
            
            # New event - create deduplication entry
            expires_at = datetime.now() + timedelta(hours=ttl_hours)
            
            event_id = event_data.get('event_id') or event_data.get('id')
            event_summary = event_data.get('summary') or event_data.get('description') or f"{event_type} event"
            
            await conn.execute("""
                INSERT INTO event_deduplication (
                    tenant_id,
                    event_hash,
                    event_type,
                    event_id,
                    source_id,
                    event_summary,
                    expires_at
                ) VALUES ($1, $2, $3, $4, $5, $6, $7)
            """,
                tenant_id,
                event_hash,
                event_type,
                event_id,
                source_id,
                event_summary[:500],  # Truncate if too long
                expires_at
            )
            
            return False, None
    
    # =====================================================
    # RETRY QUEUE
    # =====================================================
    
    async def enqueue_for_retry(
        self,
        tenant_id: str,
        event_type: str,
        payload: Dict[str, Any],
        error_message: str,
        source_system: Optional[str] = None,
        target_system: Optional[str] = None,
        priority: int = 5,
        correlation_id: Optional[str] = None
    ) -> int:
        """
        Add failed event to retry queue
        
        Args:
            tenant_id: Tenant identifier
            event_type: Type of event
            payload: Event payload (full event data)
            error_message: Error message from failure
            source_system: System that generated event
            target_system: Target system for processing
            priority: Priority (1=highest, 10=lowest, default=5)
            correlation_id: Correlation ID for tracing
        
        Returns:
            retry_id: ID of retry queue entry
        """
        async with self.db_pool.acquire() as conn:
            retry_id = await conn.fetchval("""
                INSERT INTO retry_queue (
                    tenant_id,
                    event_type,
                    event_id,
                    payload,
                    retry_count,
                    max_retries,
                    retry_strategy,
                    last_attempt,
                    next_retry_at,
                    backoff_seconds,
                    status,
                    priority,
                    error_message,
                    error_count,
                    error_history,
                    source_system,
                    target_system,
                    correlation_id
                ) VALUES (
                    $1, $2, $3, $4, 0, $5, $6, NOW(), NOW() + INTERVAL '1 second',
                    1, 'pending', $7, $8, 1,
                    jsonb_build_array(jsonb_build_object(
                        'timestamp', NOW(),
                        'error', $8,
                        'retry_count', 0
                    )),
                    $9, $10, $11
                )
                RETURNING retry_id
            """,
                tenant_id,
                event_type,
                payload.get('event_id') or payload.get('id'),
                json.dumps(payload),
                self.retry_config.max_retries,
                self.retry_config.strategy,
                priority,
                error_message,
                source_system,
                target_system,
                correlation_id
            )
            
            logger.info(f"Event enqueued for retry: {event_type} (retry_id: {retry_id})")
            return retry_id
    
    async def process_retry_queue(self, tenant_id: str, batch_size: int = 10) -> Dict[str, int]:
        """
        Process events in retry queue that are ready for retry
        
        Args:
            tenant_id: Tenant identifier
            batch_size: Number of events to process in batch
        
        Returns:
            Dict with counts: {processed, succeeded, failed, dead_letter}
        """
        counts = {'processed': 0, 'succeeded': 0, 'failed': 0, 'dead_letter': 0}
        
        async with self.db_pool.acquire() as conn:
            # Get events ready for retry
            events = await conn.fetch("""
                SELECT retry_id, event_type, payload, retry_count, max_retries,
                       backoff_seconds, source_system, target_system, correlation_id
                FROM retry_queue
                WHERE tenant_id = $1
                  AND status = 'pending'
                  AND next_retry_at <= NOW()
                ORDER BY priority ASC, next_retry_at ASC
                LIMIT $2
            """, tenant_id, batch_size)
            
            for event in events:
                counts['processed'] += 1
                
                try:
                    # Attempt to process event
                    success = await self._process_retry_event(event)
                    
                    if success:
                        # Mark as succeeded
                        await conn.execute("""
                            UPDATE retry_queue
                            SET status = 'succeeded',
                                succeeded_at = NOW(),
                                updated_at = NOW()
                            WHERE retry_id = $1
                        """, event['retry_id'])
                        counts['succeeded'] += 1
                        logger.info(f"Retry succeeded: {event['event_type']} (retry_id: {event['retry_id']})")
                    
                    else:
                        # Retry failed - check if max retries exceeded
                        new_retry_count = event['retry_count'] + 1
                        
                        if new_retry_count >= event['max_retries']:
                            # Move to dead letter queue
                            await self._move_to_dead_letter(conn, event['retry_id'])
                            counts['dead_letter'] += 1
                            logger.error(f"Max retries exceeded, moved to dead letter: {event['event_type']} (retry_id: {event['retry_id']})")
                        
                        else:
                            # Calculate next retry time with exponential backoff
                            new_backoff = self._calculate_backoff(new_retry_count)
                            next_retry_at = datetime.now() + timedelta(seconds=new_backoff)
                            
                            await conn.execute("""
                                UPDATE retry_queue
                                SET retry_count = $1,
                                    last_attempt = NOW(),
                                    next_retry_at = $2,
                                    backoff_seconds = $3,
                                    error_count = error_count + 1,
                                    updated_at = NOW()
                                WHERE retry_id = $4
                            """, new_retry_count, next_retry_at, new_backoff, event['retry_id'])
                            counts['failed'] += 1
                            logger.warning(f"Retry failed, will retry in {new_backoff}s: {event['event_type']} (retry_id: {event['retry_id']}, attempt: {new_retry_count}/{event['max_retries']})")
                
                except Exception as e:
                    logger.error(f"Error processing retry event {event['retry_id']}: {str(e)}")
                    counts['failed'] += 1
        
        if counts['processed'] > 0:
            logger.info(f"Retry queue processed: {counts}")
        
        return counts
    
    async def _process_retry_event(self, event: Dict[str, Any]) -> bool:
        """
        Process a single retry event
        
        Args:
            event: Retry queue event record
        
        Returns:
            True if processing succeeded, False otherwise
        """
        # TODO: Implement actual event processing logic
        # This is a placeholder that simulates processing
        
        # For now, simulate processing based on target_system
        target_system = event.get('target_system')
        
        # Simulate 80% success rate
        import random
        return random.random() < 0.8
    
    def _calculate_backoff(self, retry_count: int) -> int:
        """
        Calculate exponential backoff delay
        
        Args:
            retry_count: Number of retries already attempted
        
        Returns:
            Backoff delay in seconds
        """
        # Exponential backoff: base_delay * 2^retry_count
        delay = self.retry_config.base_delay_seconds * (2 ** retry_count)
        
        # Cap at max_delay_seconds
        return min(delay, self.retry_config.max_delay_seconds)
    
    # =====================================================
    # DEAD LETTER QUEUE
    # =====================================================
    
    async def _move_to_dead_letter(self, conn, retry_id: int) -> int:
        """
        Move event from retry queue to dead letter queue
        
        Args:
            conn: Database connection
            retry_id: Retry queue entry ID
        
        Returns:
            event_id: Dead letter event ID
        """
        # Get retry record
        retry_record = await conn.fetchrow("""
            SELECT * FROM retry_queue WHERE retry_id = $1
        """, retry_id)
        
        if not retry_record:
            raise ValueError(f"Retry record {retry_id} not found")
        
        # Insert into dead letter queue
        event_id = await conn.fetchval("""
            INSERT INTO dead_letter_events (
                tenant_id,
                event_type,
                original_event_id,
                payload,
                error_message,
                retry_count,
                retry_history,
                first_failed_at,
                last_retry_at,
                source_system,
                target_system,
                correlation_id,
                severity
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, 'high')
            RETURNING event_id
        """,
            retry_record['tenant_id'],
            retry_record['event_type'],
            retry_record['event_id'],
            retry_record['payload'],
            retry_record['error_message'],
            retry_record['retry_count'],
            retry_record['error_history'],
            retry_record['created_at'],
            retry_record['last_attempt'],
            retry_record['source_system'],
            retry_record['target_system'],
            retry_record['correlation_id']
        )
        
        # Update retry queue status
        await conn.execute("""
            UPDATE retry_queue
            SET status = 'dead_letter',
                failed_at = NOW(),
                updated_at = NOW()
            WHERE retry_id = $1
        """, retry_id)
        
        logger.error(f"Event moved to dead letter queue: {retry_record['event_type']} (event_id: {event_id})")
        return event_id
    
    async def get_dead_letter_events(
        self,
        tenant_id: str,
        resolution_status: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Get dead letter events
        
        Args:
            tenant_id: Tenant identifier
            resolution_status: Filter by resolution status (pending, investigating, resolved, abandoned)
            limit: Maximum number of events to return
        
        Returns:
            List of dead letter event records
        """
        async with self.db_pool.acquire() as conn:
            query = """
                SELECT event_id, event_type, original_event_id, payload,
                       error_message, retry_count, failed_at,
                       resolution_status, severity, can_be_replayed
                FROM dead_letter_events
                WHERE tenant_id = $1
            """
            params = [tenant_id]
            
            if resolution_status:
                query += " AND resolution_status = $2"
                params.append(resolution_status)
            
            query += " ORDER BY failed_at DESC LIMIT $" + str(len(params) + 1)
            params.append(limit)
            
            events = await conn.fetch(query, *params)
            return [dict(event) for event in events]
    
    async def replay_dead_letter_event(self, event_id: int, replayed_by: str) -> bool:
        """
        Attempt to replay a dead letter event
        
        Args:
            event_id: Dead letter event ID
            replayed_by: User/system attempting replay
        
        Returns:
            True if replay succeeded, False otherwise
        """
        async with self.db_pool.acquire() as conn:
            # Get event
            event = await conn.fetchrow("""
                SELECT * FROM dead_letter_events WHERE event_id = $1
            """, event_id)
            
            if not event:
                raise ValueError(f"Dead letter event {event_id} not found")
            
            if not event['can_be_replayed']:
                raise ValueError(f"Event {event_id} cannot be replayed")
            
            # Mark as replay attempted
            await conn.execute("""
                UPDATE dead_letter_events
                SET replay_attempted = TRUE,
                    replayed_at = NOW(),
                    replayed_by = $1,
                    updated_at = NOW()
                WHERE event_id = $2
            """, replayed_by, event_id)
            
            try:
                # Attempt to process event
                payload = json.loads(event['payload']) if isinstance(event['payload'], str) else event['payload']
                success = await self._process_retry_event({
                    'event_type': event['event_type'],
                    'payload': payload,
                    'target_system': event['target_system']
                })
                
                # Update replay status
                await conn.execute("""
                    UPDATE dead_letter_events
                    SET replay_succeeded = $1,
                        resolution_status = CASE WHEN $1 THEN 'resolved' ELSE resolution_status END,
                        updated_at = NOW()
                    WHERE event_id = $2
                """, success, event_id)
                
                if success:
                    logger.info(f"Dead letter event replayed successfully: {event_id}")
                else:
                    logger.warning(f"Dead letter event replay failed: {event_id}")
                
                return success
            
            except Exception as e:
                logger.error(f"Error replaying dead letter event {event_id}: {str(e)}")
                await conn.execute("""
                    UPDATE dead_letter_events
                    SET replay_succeeded = FALSE,
                        updated_at = NOW()
                    WHERE event_id = $1
                """, event_id)
                return False
    
    # =====================================================
    # SYSTEM OVERLOAD DETECTION
    # =====================================================
    
    async def check_system_health(self, tenant_id: str, node_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Check system health and detect overload conditions
        
        Args:
            tenant_id: Tenant identifier
            node_id: Node identifier (for multi-node deployments)
        
        Returns:
            Dict with system health metrics and overload status
        """
        # Get CPU usage
        cpu_usage = psutil.cpu_percent(interval=0.1)
        
        # Get memory usage
        memory = psutil.virtual_memory()
        memory_usage_percent = memory.percent
        memory_usage_mb = memory.used / (1024 * 1024)
        
        # Get API latency metrics from cache
        api_latencies = self.metrics_cache.get('api_latencies', [])
        avg_latency = sum(api_latencies) / len(api_latencies) if api_latencies else 0
        
        # Calculate percentiles
        if api_latencies:
            sorted_latencies = sorted(api_latencies)
            p95_index = int(len(sorted_latencies) * 0.95)
            p99_index = int(len(sorted_latencies) * 0.99)
            p95_latency = sorted_latencies[p95_index] if p95_index < len(sorted_latencies) else avg_latency
            p99_latency = sorted_latencies[p99_index] if p99_index < len(sorted_latencies) else avg_latency
        else:
            p95_latency = 0
            p99_latency = 0
        
        # Get queue metrics from database
        async with self.db_pool.acquire() as conn:
            # Event queue backlog (if event_bus is integrated)
            event_queue_backlog = 0
            if self.event_bus:
                # TODO: Get actual queue depth from event bus
                event_queue_backlog = 0
            
            # Retry queue size
            retry_queue_size = await conn.fetchval("""
                SELECT COUNT(*) FROM retry_queue
                WHERE tenant_id = $1 AND status = 'pending'
            """, tenant_id)
            
            # Calculate error rate
            total_requests = self.metrics_cache.get('request_count', 0)
            error_count = self.metrics_cache.get('error_count', 0)
            error_rate = (error_count / total_requests * 100) if total_requests > 0 else 0
            
            # Check thresholds
            cpu_overloaded = cpu_usage >= self.system_thresholds.cpu_percent
            memory_overloaded = memory_usage_percent >= self.system_thresholds.memory_percent
            api_overloaded = avg_latency >= self.system_thresholds.api_latency_ms
            event_queue_overloaded = event_queue_backlog >= self.system_thresholds.event_queue_backlog
            retry_queue_overloaded = retry_queue_size >= self.system_thresholds.retry_queue_backlog
            error_rate_exceeded = error_rate >= self.system_thresholds.error_rate_percent
            
            # Determine overall status
            overload_detected = any([
                cpu_overloaded,
                memory_overloaded,
                api_overloaded,
                event_queue_overloaded,
                retry_queue_overloaded,
                error_rate_exceeded
            ])
            
            overload_reasons = []
            if cpu_overloaded:
                overload_reasons.append(f"CPU usage {cpu_usage:.1f}% exceeds threshold {self.system_thresholds.cpu_percent}%")
            if memory_overloaded:
                overload_reasons.append(f"Memory usage {memory_usage_percent:.1f}% exceeds threshold {self.system_thresholds.memory_percent}%")
            if api_overloaded:
                overload_reasons.append(f"API latency {avg_latency:.1f}ms exceeds threshold {self.system_thresholds.api_latency_ms}ms")
            if event_queue_overloaded:
                overload_reasons.append(f"Event queue backlog {event_queue_backlog} exceeds threshold {self.system_thresholds.event_queue_backlog}")
            if retry_queue_overloaded:
                overload_reasons.append(f"Retry queue size {retry_queue_size} exceeds threshold {self.system_thresholds.retry_queue_backlog}")
            if error_rate_exceeded:
                overload_reasons.append(f"Error rate {error_rate:.1f}% exceeds threshold {self.system_thresholds.error_rate_percent}%")
            
            if overload_detected:
                overall_status = 'overloaded'
            elif any([cpu_usage >= 60, memory_usage_percent >= 70, error_rate >= 2.0]):
                overall_status = 'degraded'
            else:
                overall_status = 'healthy'
            
            # Create snapshot
            snapshot_id = await conn.fetchval("""
                INSERT INTO system_health_snapshots (
                    tenant_id,
                    node_id,
                    cpu_usage_percent,
                    cpu_threshold_percent,
                    cpu_overloaded,
                    memory_usage_percent,
                    memory_usage_mb,
                    memory_threshold_percent,
                    memory_overloaded,
                    avg_api_latency_ms,
                    p95_api_latency_ms,
                    p99_api_latency_ms,
                    api_latency_threshold_ms,
                    api_overloaded,
                    event_queue_backlog,
                    event_queue_threshold,
                    event_queue_overloaded,
                    retry_queue_size,
                    retry_queue_threshold,
                    retry_queue_overloaded,
                    error_rate_percent,
                    error_rate_threshold_percent,
                    overall_status,
                    overload_detected,
                    overload_reasons
                ) VALUES (
                    $1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14,
                    $15, $16, $17, $18, $19, $20, $21, $22, $23, $24, $25
                )
                RETURNING snapshot_id
            """,
                tenant_id,
                node_id,
                cpu_usage,
                self.system_thresholds.cpu_percent,
                cpu_overloaded,
                memory_usage_percent,
                int(memory_usage_mb),
                self.system_thresholds.memory_percent,
                memory_overloaded,
                avg_latency,
                p95_latency,
                p99_latency,
                self.system_thresholds.api_latency_ms,
                api_overloaded,
                event_queue_backlog,
                self.system_thresholds.event_queue_backlog,
                event_queue_overloaded,
                retry_queue_size,
                self.system_thresholds.retry_queue_backlog,
                retry_queue_overloaded,
                error_rate,
                self.system_thresholds.error_rate_percent,
                overall_status,
                overload_detected,
                json.dumps(overload_reasons)
            )
            
            # Reset metrics cache after snapshot
            self.metrics_cache['api_latencies'] = []
            self.metrics_cache['request_count'] = 0
            self.metrics_cache['error_count'] = 0
            self.metrics_cache['last_snapshot_time'] = time.time()
            
            return {
                'snapshot_id': snapshot_id,
                'overall_status': overall_status,
                'overload_detected': overload_detected,
                'overload_reasons': overload_reasons,
                'cpu_usage_percent': cpu_usage,
                'cpu_overloaded': cpu_overloaded,
                'memory_usage_percent': memory_usage_percent,
                'memory_overloaded': memory_overloaded,
                'avg_api_latency_ms': avg_latency,
                'p95_api_latency_ms': p95_latency,
                'p99_api_latency_ms': p99_latency,
                'api_overloaded': api_overloaded,
                'event_queue_backlog': event_queue_backlog,
                'event_queue_overloaded': event_queue_overloaded,
                'retry_queue_size': retry_queue_size,
                'retry_queue_overloaded': retry_queue_overloaded,
                'error_rate_percent': error_rate,
                'error_rate_exceeded': error_rate_exceeded
            }
    
    def record_api_latency(self, latency_ms: float):
        """Record API request latency for monitoring"""
        self.metrics_cache['api_latencies'].append(latency_ms)
        self.metrics_cache['request_count'] += 1
        
        # Keep only last 1000 latencies
        if len(self.metrics_cache['api_latencies']) > 1000:
            self.metrics_cache['api_latencies'] = self.metrics_cache['api_latencies'][-1000:]
    
    def record_api_error(self):
        """Record API error for monitoring"""
        self.metrics_cache['error_count'] += 1
    
    # =====================================================
    # MONITORING & STATUS
    # =====================================================
    
    async def get_resilience_status(self, tenant_id: str) -> Dict[str, Any]:
        """
        Get comprehensive resilience status
        
        Args:
            tenant_id: Tenant identifier
        
        Returns:
            Dict with resilience status metrics
        """
        async with self.db_pool.acquire() as conn:
            # Get retry queue summary
            retry_summary = await conn.fetchrow("""
                SELECT 
                    COUNT(*) FILTER (WHERE status = 'pending') as pending_count,
                    COUNT(*) FILTER (WHERE status = 'retrying') as retrying_count,
                    COUNT(*) FILTER (WHERE status = 'succeeded') as succeeded_count,
                    COUNT(*) FILTER (WHERE status = 'failed') as failed_count,
                    COUNT(*) FILTER (WHERE status = 'dead_letter') as dead_letter_count
                FROM retry_queue
                WHERE tenant_id = $1
            """, tenant_id)
            
            # Get dead letter summary
            dead_letter_summary = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_count,
                    COUNT(*) FILTER (WHERE resolution_status = 'pending') as pending_count,
                    COUNT(*) FILTER (WHERE resolution_status = 'resolved') as resolved_count,
                    COUNT(*) FILTER (WHERE can_be_replayed = TRUE) as replayable_count
                FROM dead_letter_events
                WHERE tenant_id = $1
            """, tenant_id)
            
            # Get rate limit summary
            rate_limit_summary = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_requests,
                    COUNT(*) FILTER (WHERE is_blocked = TRUE) as blocked_requests,
                    COUNT(DISTINCT endpoint) as monitored_endpoints
                FROM rate_limit_logs
                WHERE tenant_id = $1
                  AND timestamp >= NOW() - INTERVAL '1 hour'
            """, tenant_id)
            
            # Get latest system health
            latest_health = await conn.fetchrow("""
                SELECT overall_status, overload_detected, cpu_usage_percent,
                       memory_usage_percent, avg_api_latency_ms, snapshot_at
                FROM system_health_snapshots
                WHERE tenant_id = $1
                ORDER BY snapshot_at DESC
                LIMIT 1
            """, tenant_id)
            
            return {
                'tenant_id': tenant_id,
                'retry_queue': {
                    'pending': retry_summary['pending_count'] if retry_summary else 0,
                    'retrying': retry_summary['retrying_count'] if retry_summary else 0,
                    'succeeded': retry_summary['succeeded_count'] if retry_summary else 0,
                    'failed': retry_summary['failed_count'] if retry_summary else 0,
                    'dead_letter': retry_summary['dead_letter_count'] if retry_summary else 0
                },
                'dead_letter_queue': {
                    'total': dead_letter_summary['total_count'] if dead_letter_summary else 0,
                    'pending': dead_letter_summary['pending_count'] if dead_letter_summary else 0,
                    'resolved': dead_letter_summary['resolved_count'] if dead_letter_summary else 0,
                    'replayable': dead_letter_summary['replayable_count'] if dead_letter_summary else 0
                },
                'rate_limiting': {
                    'total_requests_last_hour': rate_limit_summary['total_requests'] if rate_limit_summary else 0,
                    'blocked_requests_last_hour': rate_limit_summary['blocked_requests'] if rate_limit_summary else 0,
                    'monitored_endpoints': rate_limit_summary['monitored_endpoints'] if rate_limit_summary else 0
                },
                'system_health': {
                    'status': latest_health['overall_status'] if latest_health else 'unknown',
                    'overload_detected': latest_health['overload_detected'] if latest_health else False,
                    'cpu_usage_percent': float(latest_health['cpu_usage_percent']) if latest_health else 0,
                    'memory_usage_percent': float(latest_health['memory_usage_percent']) if latest_health else 0,
                    'avg_api_latency_ms': float(latest_health['avg_api_latency_ms']) if latest_health else 0,
                    'last_check': latest_health['snapshot_at'].isoformat() if latest_health else None
                }
            }
    
    # =====================================================
    # BACKGROUND WORKERS
    # =====================================================
    
    async def start_retry_worker(self, tenant_id: str, interval_seconds: int = 30):
        """
        Start background worker to process retry queue
        
        Args:
            tenant_id: Tenant identifier
            interval_seconds: How often to check retry queue (default 30 seconds)
        """
        self.retry_worker_running = True
        logger.info(f"Started retry worker for tenant {tenant_id} (interval: {interval_seconds}s)")
        
        while self.retry_worker_running:
            try:
                await self.process_retry_queue(tenant_id)
            except Exception as e:
                logger.error(f"Error in retry worker: {str(e)}")
            
            await asyncio.sleep(interval_seconds)
    
    async def start_cleanup_worker(self, interval_seconds: int = 3600):
        """
        Start background worker to cleanup old logs and expired entries
        
        Args:
            interval_seconds: How often to run cleanup (default 1 hour)
        """
        self.cleanup_worker_running = True
        logger.info(f"Started cleanup worker (interval: {interval_seconds}s)")
        
        while self.cleanup_worker_running:
            try:
                async with self.db_pool.acquire() as conn:
                    # Cleanup old rate limit logs
                    deleted_rate_limits = await conn.fetchval("SELECT cleanup_rate_limit_logs()")
                    if deleted_rate_limits > 0:
                        logger.info(f"Cleaned up {deleted_rate_limits} old rate limit logs")
                    
                    # Cleanup expired deduplication entries
                    deleted_dedups = await conn.fetchval("SELECT cleanup_expired_deduplication()")
                    if deleted_dedups > 0:
                        logger.info(f"Cleaned up {deleted_dedups} expired deduplication entries")
                    
                    # Cleanup old health snapshots
                    deleted_snapshots = await conn.fetchval("SELECT cleanup_old_health_snapshots()")
                    if deleted_snapshots > 0:
                        logger.info(f"Cleaned up {deleted_snapshots} old health snapshots")
            
            except Exception as e:
                logger.error(f"Error in cleanup worker: {str(e)}")
            
            await asyncio.sleep(interval_seconds)
    
    async def start_health_monitor(self, tenant_id: str, interval_seconds: int = 60):
        """
        Start background worker to monitor system health
        
        Args:
            tenant_id: Tenant identifier
            interval_seconds: How often to check system health (default 60 seconds)
        """
        self.health_monitor_running = True
        logger.info(f"Started health monitor for tenant {tenant_id} (interval: {interval_seconds}s)")
        
        while self.health_monitor_running:
            try:
                health_status = await self.check_system_health(tenant_id)
                
                # If overload detected, send alert to monitoring engine
                if health_status['overload_detected'] and self.monitoring_engine:
                    # TODO: Integrate with monitoring engine for alerts
                    logger.warning(f"System overload detected: {health_status['overload_reasons']}")
            
            except Exception as e:
                logger.error(f"Error in health monitor: {str(e)}")
            
            await asyncio.sleep(interval_seconds)
    
    def stop_workers(self):
        """Stop all background workers"""
        self.retry_worker_running = False
        self.cleanup_worker_running = False
        self.health_monitor_running = False
        logger.info("Stopped all background workers")


# =====================================================
# GLOBAL INSTANCE
# =====================================================

_resilience_engine = None

def initialize_resilience_engine(db_pool):
    """Initialize global resilience engine instance"""
    global _resilience_engine
    _resilience_engine = ResilienceEngine(db_pool)
    return _resilience_engine

def get_resilience_engine() -> ResilienceEngine:
    """Get global resilience engine instance"""
    if _resilience_engine is None:
        raise RuntimeError("ResilienceEngine not initialized. Call initialize_resilience_engine() first.")
    return _resilience_engine
