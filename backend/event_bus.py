"""
Event-Driven Architecture - Event Bus Module
Created: March 5, 2026
Purpose: Scalable infrastructure operations with asynchronous event processing
"""

import asyncio
import uuid
import json
import traceback
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable, Any, Union
from dataclasses import dataclass, field, asdict
from enum import Enum
import logging

# Configure logging
logger = logging.getLogger(__name__)


# ============================================================================
# ENUMS
# ============================================================================

class EventPriority(str, Enum):
    """Event priority levels"""
    CRITICAL = "critical"
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"


class EventStatus(str, Enum):
    """Event processing status"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ExecutionStatus(str, Enum):
    """Listener execution status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class Event:
    """Core event data structure"""
    event_type: str
    payload: Dict[str, Any]
    source: str
    tenant_id: str
    
    # Optional fields
    event_id: Optional[str] = None
    source_entity_type: Optional[str] = None
    source_entity_id: Optional[str] = None
    priority: EventPriority = EventPriority.NORMAL
    correlation_id: Optional[str] = None
    causation_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    # Timestamps
    created_at: Optional[datetime] = None
    
    def __post_init__(self):
        """Initialize default values"""
        if self.event_id is None:
            self.event_id = str(uuid.uuid4())
        if self.created_at is None:
            self.created_at = datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        data = asdict(self)
        # Convert datetime to ISO string
        if isinstance(data.get('created_at'), datetime):
            data['created_at'] = data['created_at'].isoformat()
        return data


@dataclass
class EventListener:
    """Event listener/subscriber configuration"""
    listener_id: str
    listener_name: str
    event_type: str
    handler: Callable
    
    # Configuration
    is_active: bool = True
    is_async: bool = True
    execution_order: int = 100
    timeout_seconds: int = 30
    retry_enabled: bool = True
    max_retries: int = 3
    retry_delay_seconds: int = 5
    filter_conditions: Optional[Dict[str, Any]] = None
    description: Optional[str] = None


@dataclass
class ExecutionResult:
    """Result of listener execution"""
    execution_id: str
    event_id: str
    listener_name: str
    status: ExecutionStatus
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_ms: Optional[int] = None
    result: Optional[Any] = None
    error_message: Optional[str] = None
    error_stack: Optional[str] = None
    attempt_number: int = 1


# ============================================================================
# EVENT BUS
# ============================================================================

class EventBus:
    """
    Central event bus for publishing and subscribing to events.
    Supports asynchronous processing, retries, and error handling.
    """
    
    def __init__(self, db_pool):
        """
        Initialize event bus
        
        Args:
            db_pool: AsyncPG database connection pool
        """
        self.db_pool = db_pool
        self.listeners: Dict[str, List[EventListener]] = {}
        self.processing_tasks: Dict[str, asyncio.Task] = {}
        self.is_running = False
        
        logger.info("Event Bus initialized")
    
    # ========================================================================
    # LISTENER REGISTRATION
    # ========================================================================
    
    def register_listener(
        self,
        event_type: str,
        handler: Callable,
        listener_name: str,
        execution_order: int = 100,
        is_async: bool = True,
        timeout_seconds: int = 30,
        filter_conditions: Optional[Dict[str, Any]] = None,
        description: Optional[str] = None
    ) -> str:
        """
        Register an event listener/subscriber
        
        Args:
            event_type: Type of event to listen for
            handler: Async function to call when event occurs
            listener_name: Unique name for this listener
            execution_order: Lower = executes first
            is_async: Whether to execute asynchronously
            timeout_seconds: Max execution time
            filter_conditions: Optional filter (e.g., {"priority": "high"})
            description: Description of what this listener does
        
        Returns:
            listener_id: Unique identifier for this listener
        """
        listener_id = str(uuid.uuid4())
        
        listener = EventListener(
            listener_id=listener_id,
            listener_name=listener_name,
            event_type=event_type,
            handler=handler,
            is_active=True,
            is_async=is_async,
            execution_order=execution_order,
            timeout_seconds=timeout_seconds,
            filter_conditions=filter_conditions,
            description=description
        )
        
        # Add to in-memory registry
        if event_type not in self.listeners:
            self.listeners[event_type] = []
        self.listeners[event_type].append(listener)
        
        # Sort by execution order
        self.listeners[event_type].sort(key=lambda l: l.execution_order)
        
        logger.info(f"Registered listener '{listener_name}' for event type '{event_type}'")
        return listener_id
    
    async def load_listeners_from_db(self):
        """Load listener configurations from database"""
        try:
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch("""
                    SELECT 
                        listener_id, listener_name, event_type,
                        handler_module, handler_function,
                        is_active, is_async, execution_order,
                        timeout_seconds, retry_enabled, max_retries,
                        retry_delay_seconds, filter_conditions,
                        description
                    FROM event_listeners
                    WHERE is_active = true
                    ORDER BY event_type, execution_order
                """)
                
                logger.info(f"Loaded {len(rows)} event listeners from database")
                
                # Note: In production, you'd dynamically import handlers
                # For now, listeners are registered via register_listener()
                
        except Exception as e:
            logger.error(f"Failed to load listeners from database: {e}")
    
    # ========================================================================
    # EVENT PUBLISHING
    # ========================================================================
    
    async def publish(
        self,
        event_type: str,
        payload: Dict[str, Any],
        source: str,
        tenant_id: str,
        priority: EventPriority = EventPriority.NORMAL,
        source_entity_type: Optional[str] = None,
        source_entity_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
        causation_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Publish an event to the bus
        
        Args:
            event_type: Type of event (e.g., 'citizen_report_created')
            payload: Event data
            source: Source system/module (e.g., 'citizen_portal')
            tenant_id: Tenant UUID
            priority: Event priority level
            source_entity_type: Type of entity that triggered event
            source_entity_id: ID of entity that triggered event
            correlation_id: ID to group related events
            causation_id: ID of parent event that caused this event
            metadata: Additional context
        
        Returns:
            event_id: UUID of created event
        """
        event = Event(
            event_type=event_type,
            payload=payload,
            source=source,
            tenant_id=tenant_id,
            priority=priority,
            source_entity_type=source_entity_type,
            source_entity_id=source_entity_id,
            correlation_id=correlation_id,
            causation_id=causation_id,
            metadata=metadata or {}
        )
        
        # Persist to database
        event_id = await self._persist_event(event)
        
        # Trigger async processing
        asyncio.create_task(self._process_event(event))
        
        logger.info(f"Published event '{event_type}' with ID {event_id}")
        return event_id
    
    async def _persist_event(self, event: Event) -> str:
        """Persist event to database"""
        try:
            async with self.db_pool.acquire() as conn:
                event_id = await conn.fetchval("""
                    INSERT INTO system_events (
                        event_id, tenant_id, event_type, source,
                        source_entity_type, source_entity_id,
                        payload, priority, status,
                        correlation_id, causation_id, metadata,
                        created_at
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13)
                    RETURNING event_id
                """,
                    event.event_id,
                    uuid.UUID(event.tenant_id) if event.tenant_id else None,
                    event.event_type,
                    event.source,
                    event.source_entity_type,
                    uuid.UUID(event.source_entity_id) if event.source_entity_id else None,
                    json.dumps(event.payload),
                    event.priority.value,
                    EventStatus.PENDING.value,
                    uuid.UUID(event.correlation_id) if event.correlation_id else None,
                    uuid.UUID(event.causation_id) if event.causation_id else None,
                    json.dumps(event.metadata),
                    event.created_at
                )
                
                return str(event_id)
                
        except Exception as e:
            logger.error(f"Failed to persist event: {e}")
            raise
    
    # ========================================================================
    # EVENT PROCESSING
    # ========================================================================
    
    async def _process_event(self, event: Event):
        """Process an event by invoking all registered listeners"""
        try:
            # Update status to processing
            await self._update_event_status(event.event_id, EventStatus.PROCESSING)
            
            # Get listeners for this event type
            listeners = self.listeners.get(event.event_type, [])
            
            if not listeners:
                logger.warning(f"No listeners registered for event type '{event.event_type}'")
                await self._update_event_status(event.event_id, EventStatus.COMPLETED)
                return
            
            # Filter listeners based on conditions
            active_listeners = [
                l for l in listeners 
                if l.is_active and self._matches_filter(event, l.filter_conditions)
            ]
            
            logger.info(f"Processing event {event.event_id} with {len(active_listeners)} listeners")
            
            # Execute listeners
            results = []
            for listener in active_listeners:
                result = await self._execute_listener(event, listener)
                results.append(result)
            
            # Check if all succeeded
            all_success = all(r.status == ExecutionStatus.COMPLETED for r in results)
            
            if all_success:
                await self._update_event_status(event.event_id, EventStatus.COMPLETED)
            else:
                failed_count = sum(1 for r in results if r.status == ExecutionStatus.FAILED)
                logger.error(f"Event {event.event_id}: {failed_count}/{len(results)} listeners failed")
                await self._update_event_status(
                    event.event_id, 
                    EventStatus.FAILED,
                    error_message=f"{failed_count} listeners failed"
                )
            
        except Exception as e:
            logger.error(f"Failed to process event {event.event_id}: {e}")
            await self._update_event_status(
                event.event_id,
                EventStatus.FAILED,
                error_message=str(e),
                error_stack=traceback.format_exc()
            )
    
    async def _execute_listener(
        self, 
        event: Event, 
        listener: EventListener,
        attempt_number: int = 1
    ) -> ExecutionResult:
        """Execute a single event listener"""
        execution_id = str(uuid.uuid4())
        start_time = datetime.utcnow()
        
        try:
            logger.debug(f"Executing listener '{listener.listener_name}' for event {event.event_id}")
            
            # Execute with timeout
            result = await asyncio.wait_for(
                listener.handler(event),
                timeout=listener.timeout_seconds
            )
            
            end_time = datetime.utcnow()
            duration_ms = int((end_time - start_time).total_seconds() * 1000)
            
            execution_result = ExecutionResult(
                execution_id=execution_id,
                event_id=event.event_id,
                listener_name=listener.listener_name,
                status=ExecutionStatus.COMPLETED,
                start_time=start_time,
                end_time=end_time,
                duration_ms=duration_ms,
                result=result,
                attempt_number=attempt_number
            )
            
            # Persist execution result
            await self._persist_execution(execution_result, listener.listener_id)
            
            logger.info(f"Listener '{listener.listener_name}' completed in {duration_ms}ms")
            return execution_result
            
        except asyncio.TimeoutError:
            end_time = datetime.utcnow()
            duration_ms = int((end_time - start_time).total_seconds() * 1000)
            
            execution_result = ExecutionResult(
                execution_id=execution_id,
                event_id=event.event_id,
                listener_name=listener.listener_name,
                status=ExecutionStatus.TIMEOUT,
                start_time=start_time,
                end_time=end_time,
                duration_ms=duration_ms,
                error_message=f"Execution exceeded timeout of {listener.timeout_seconds}s",
                attempt_number=attempt_number
            )
            
            await self._persist_execution(execution_result, listener.listener_id)
            
            logger.error(f"Listener '{listener.listener_name}' timed out after {listener.timeout_seconds}s")
            return execution_result
            
        except Exception as e:
            end_time = datetime.utcnow()
            duration_ms = int((end_time - start_time).total_seconds() * 1000)
            
            execution_result = ExecutionResult(
                execution_id=execution_id,
                event_id=event.event_id,
                listener_name=listener.listener_name,
                status=ExecutionStatus.FAILED,
                start_time=start_time,
                end_time=end_time,
                duration_ms=duration_ms,
                error_message=str(e),
                error_stack=traceback.format_exc(),
                attempt_number=attempt_number
            )
            
            await self._persist_execution(execution_result, listener.listener_id)
            
            logger.error(f"Listener '{listener.listener_name}' failed: {e}")
            
            # Retry if enabled
            if listener.retry_enabled and attempt_number < listener.max_retries:
                logger.info(f"Retrying listener '{listener.listener_name}' (attempt {attempt_number + 1}/{listener.max_retries})")
                await asyncio.sleep(listener.retry_delay_seconds)
                return await self._execute_listener(event, listener, attempt_number + 1)
            
            return execution_result
    
    def _matches_filter(self, event: Event, filter_conditions: Optional[Dict[str, Any]]) -> bool:
        """Check if event matches listener filter conditions"""
        if not filter_conditions:
            return True
        
        # Simple equality check for now
        for key, value in filter_conditions.items():
            if key == "priority" and event.priority.value != value:
                return False
            # Add more filter logic as needed
        
        return True
    
    # ========================================================================
    # DATABASE OPERATIONS
    # ========================================================================
    
    async def _update_event_status(
        self,
        event_id: str,
        status: EventStatus,
        error_message: Optional[str] = None,
        error_stack: Optional[str] = None
    ):
        """Update event status in database"""
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    UPDATE system_events
                    SET status = $1,
                        processed_at = CASE WHEN $1 = 'processing' THEN NOW() ELSE processed_at END,
                        completed_at = CASE WHEN $1 IN ('completed', 'failed') THEN NOW() ELSE completed_at END,
                        error_message = $2,
                        error_stack = $3
                    WHERE event_id = $4
                """, status.value, error_message, error_stack, uuid.UUID(event_id))
                
        except Exception as e:
            logger.error(f"Failed to update event status: {e}")
    
    async def _persist_execution(self, result: ExecutionResult, listener_id: str):
        """Persist execution result to database"""
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO event_executions (
                        execution_id, event_id, listener_id, listener_name,
                        status, start_time, end_time, duration_ms,
                        result, error_message, error_stack, attempt_number
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
                """,
                    uuid.UUID(result.execution_id),
                    uuid.UUID(result.event_id),
                    uuid.UUID(listener_id),
                    result.listener_name,
                    result.status.value,
                    result.start_time,
                    result.end_time,
                    result.duration_ms,
                    json.dumps(result.result) if result.result else None,
                    result.error_message,
                    result.error_stack,
                    result.attempt_number
                )
                
        except Exception as e:
            logger.error(f"Failed to persist execution result: {e}")
    
    # ========================================================================
    # BACKGROUND PROCESSING
    # ========================================================================
    
    async def start_background_processor(self, poll_interval_seconds: int = 5):
        """
        Start background task to process pending events from database.
        Useful for recovering from crashes or processing events from other instances.
        """
        self.is_running = True
        logger.info("Starting background event processor")
        
        while self.is_running:
            try:
                await self._process_pending_events()
                await asyncio.sleep(poll_interval_seconds)
            except Exception as e:
                logger.error(f"Error in background processor: {e}")
                await asyncio.sleep(poll_interval_seconds)
    
    async def _process_pending_events(self):
        """Process pending events from database"""
        try:
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch("""
                    SELECT event_id, tenant_id, event_type, source,
                           source_entity_type, source_entity_id,
                           payload, priority, correlation_id, causation_id,
                           metadata, created_at
                    FROM get_pending_events(50)
                """)
                
                if not rows:
                    return
                
                logger.info(f"Processing {len(rows)} pending events from database")
                
                for row in rows:
                    event = Event(
                        event_id=str(row['event_id']),
                        tenant_id=str(row['tenant_id']),
                        event_type=row['event_type'],
                        source=row['source'],
                        source_entity_type=row['source_entity_type'],
                        source_entity_id=str(row['source_entity_id']) if row['source_entity_id'] else None,
                        payload=row['payload'],
                        priority=EventPriority(row['priority']),
                        correlation_id=str(row['correlation_id']) if row['correlation_id'] else None,
                        causation_id=str(row['causation_id']) if row['causation_id'] else None,
                        metadata=row['metadata'] or {},
                        created_at=row['created_at']
                    )
                    
                    asyncio.create_task(self._process_event(event))
                    
        except Exception as e:
            logger.error(f"Failed to process pending events: {e}")
    
    def stop_background_processor(self):
        """Stop background processor"""
        self.is_running = False
        logger.info("Stopping background event processor")
    
    # ========================================================================
    # QUERY METHODS
    # ========================================================================
    
    async def get_event(self, event_id: str) -> Optional[Dict[str, Any]]:
        """Get event by ID"""
        try:
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow("""
                    SELECT * FROM system_events WHERE event_id = $1
                """, uuid.UUID(event_id))
                
                return dict(row) if row else None
                
        except Exception as e:
            logger.error(f"Failed to get event: {e}")
            return None
    
    async def get_event_executions(self, event_id: str) -> List[Dict[str, Any]]:
        """Get all listener executions for an event"""
        try:
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch("""
                    SELECT * FROM event_executions
                    WHERE event_id = $1
                    ORDER BY start_time
                """, uuid.UUID(event_id))
                
                return [dict(row) for row in rows]
                
        except Exception as e:
            logger.error(f"Failed to get event executions: {e}")
            return []
    
    async def get_event_stats(
        self, 
        tenant_id: str, 
        event_type: Optional[str] = None,
        hours_back: int = 24
    ) -> List[Dict[str, Any]]:
        """Get event processing statistics"""
        try:
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch("""
                    SELECT * FROM calculate_event_stats($1, $2, $3)
                """, uuid.UUID(tenant_id), event_type, hours_back)
                
                return [dict(row) for row in rows]
                
        except Exception as e:
            logger.error(f"Failed to get event stats: {e}")
            return []


# ============================================================================
# GLOBAL EVENT BUS INSTANCE
# ============================================================================

_event_bus: Optional[EventBus] = None


def initialize_event_bus(db_pool) -> EventBus:
    """Initialize global event bus instance"""
    global _event_bus
    _event_bus = EventBus(db_pool)
    logger.info("Global event bus initialized")
    return _event_bus


def get_event_bus() -> EventBus:
    """Get global event bus instance"""
    if _event_bus is None:
        raise RuntimeError("Event bus not initialized. Call initialize_event_bus() first.")
    return _event_bus


# ============================================================================
# CONVENIENCE FUNCTIONS
# ============================================================================

async def publish_event(
    event_type: str,
    payload: Dict[str, Any],
    source: str,
    tenant_id: str,
    **kwargs
) -> str:
    """
    Convenience function to publish an event
    
    Usage:
        await publish_event(
            "citizen_report_created",
            {"report_id": "123", "type": "pothole"},
            "citizen_portal",
            "tenant-uuid"
        )
    """
    bus = get_event_bus()
    return await bus.publish(event_type, payload, source, tenant_id, **kwargs)


def register_event_listener(
    event_type: str,
    handler: Callable,
    listener_name: str,
    **kwargs
) -> str:
    """
    Convenience function to register an event listener
    
    Usage:
        register_event_listener(
            "citizen_report_created",
            handle_citizen_report,
            "operations_engine"
        )
    """
    bus = get_event_bus()
    return bus.register_listener(event_type, handler, listener_name, **kwargs)
