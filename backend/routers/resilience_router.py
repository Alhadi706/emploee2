"""
System Resilience and Reliability Router
==========================================

Purpose: REST API for resilience monitoring, queue management, and error tracking

Endpoints:
    GET  /api/v1/system/resilience/status - Overall resilience status
    GET  /api/v1/system/resilience/queues - Retry and dead letter queue details
    GET  /api/v1/system/resilience/errors - Dead letter events (permanently failed)
    GET  /api/v1/system/resilience/health - System health and overload detection
    GET  /api/v1/system/resilience/rate-limits - Rate limit status
    POST /api/v1/system/resilience/retry/{retry_id} - Manually retry event
    POST /api/v1/system/resilience/replay/{event_id} - Replay dead letter event
    PATCH /api/v1/system/resilience/dead-letter/{event_id} - Update dead letter status

Author: Digital Employees Platform
Created: 2026-03-06
"""

from fastapi import APIRouter, HTTPException, Query, Path, Body
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import logging

from resilience_engine import get_resilience_engine

logger = logging.getLogger(__name__)

router = APIRouter()


# =====================================================
# PYDANTIC MODELS
# =====================================================

class DeadLetterUpdateRequest(BaseModel):
    """Request to update dead letter event status"""
    resolution_status: str = Field(..., description="New resolution status: pending, investigating, resolved, abandoned")
    resolution_notes: Optional[str] = Field(None, description="Notes about resolution")
    resolved_by: Optional[str] = Field(None, description="User/system resolving the event")


class ReplayRequest(BaseModel):
    """Request to replay dead letter event"""
    replayed_by: str = Field(..., description="User/system attempting replay")


# =====================================================
# MONITORING ENDPOINTS
# =====================================================

@router.get("/api/v1/system/resilience/status")
async def get_resilience_status(
    tenant_id: str = Query(..., description="Tenant identifier")
):
    """
    Get overall resilience status
    
    Returns comprehensive status including:
        - Retry queue summary (pending, retrying, succeeded, failed, dead_letter)
        - Dead letter queue summary (total, pending, resolved, replayable)
        - Rate limiting summary (requests, blocks, endpoints)
        - System health summary (status, CPU, memory, latency)
    """
    try:
        resilience_engine = get_resilience_engine()
        status = await resilience_engine.get_resilience_status(tenant_id)
        
        return {
            'status': 'success',
            'tenant_id': tenant_id,
            'timestamp': datetime.now().isoformat(),
            'resilience_status': status
        }
    
    except Exception as e:
        logger.error(f"Error getting resilience status: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/v1/system/resilience/queues")
async def get_queue_status(
    tenant_id: str = Query(..., description="Tenant identifier"),
    include_details: bool = Query(False, description="Include detailed queue entries")
):
    """
    Get retry queue and dead letter queue status
    
    Returns:
        - Retry queue summary and optionally detailed entries
        - Dead letter queue summary and optionally detailed events
    """
    try:
        resilience_engine = get_resilience_engine()
        
        async with resilience_engine.db_pool.acquire() as conn:
            # Retry queue summary
            retry_summary = await conn.fetch("""
                SELECT event_type, status, COUNT(*) as count,
                       AVG(retry_count) as avg_retry_count,
                       MAX(retry_count) as max_retry_count,
                       MIN(next_retry_at) as next_retry_time
                FROM retry_queue
                WHERE tenant_id = $1
                GROUP BY event_type, status
                ORDER BY count DESC
            """, tenant_id)
            
            # Dead letter queue summary
            dead_letter_summary = await conn.fetch("""
                SELECT event_type, resolution_status, COUNT(*) as count,
                       AVG(retry_count) as avg_retry_count,
                       MIN(failed_at) as oldest_failure,
                       MAX(failed_at) as newest_failure
                FROM dead_letter_events
                WHERE tenant_id = $1
                GROUP BY event_type, resolution_status
                ORDER BY count DESC
            """, tenant_id)
            
            result = {
                'status': 'success',
                'tenant_id': tenant_id,
                'timestamp': datetime.now().isoformat(),
                'retry_queue': {
                    'summary': [dict(row) for row in retry_summary]
                },
                'dead_letter_queue': {
                    'summary': [dict(row) for row in dead_letter_summary]
                }
            }
            
            # Include detailed entries if requested
            if include_details:
                # Get pending retry queue entries
                retry_details = await conn.fetch("""
                    SELECT retry_id, event_type, event_id, retry_count, max_retries,
                           next_retry_at, backoff_seconds, priority, error_message,
                           created_at, last_attempt
                    FROM retry_queue
                    WHERE tenant_id = $1 AND status = 'pending'
                    ORDER BY priority ASC, next_retry_at ASC
                    LIMIT 50
                """, tenant_id)
                
                # Get pending dead letter events
                dead_letter_details = await conn.fetch("""
                    SELECT event_id, event_type, original_event_id, error_message,
                           retry_count, failed_at, resolution_status, severity,
                           can_be_replayed, replay_attempted, replay_succeeded
                    FROM dead_letter_events
                    WHERE tenant_id = $1 AND resolution_status = 'pending'
                    ORDER BY failed_at DESC
                    LIMIT 50
                """, tenant_id)
                
                result['retry_queue']['details'] = [dict(row) for row in retry_details]
                result['dead_letter_queue']['details'] = [dict(row) for row in dead_letter_details]
            
            return result
    
    except Exception as e:
        logger.error(f"Error getting queue status: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/v1/system/resilience/errors")
async def get_dead_letter_events(
    tenant_id: str = Query(..., description="Tenant identifier"),
    resolution_status: Optional[str] = Query(None, description="Filter by resolution status"),
    event_type: Optional[str] = Query(None, description="Filter by event type"),
    severity: Optional[str] = Query(None, description="Filter by severity"),
    limit: int = Query(50, ge=1, le=200, description="Maximum number of events to return")
):
    """
    Get dead letter events (permanently failed events)
    
    Query Parameters:
        - resolution_status: pending, investigating, resolved, abandoned
        - event_type: Filter by specific event type
        - severity: low, medium, high, critical
        - limit: Max events to return (1-200)
    
    Returns:
        List of dead letter events with full error context
    """
    try:
        resilience_engine = get_resilience_engine()
        
        async with resilience_engine.db_pool.acquire() as conn:
            query = """
                SELECT event_id, event_type, original_event_id, payload,
                       error_message, error_type, retry_count, retry_history,
                       first_failed_at, last_retry_at, failed_at,
                       source_system, target_system, correlation_id,
                       resolution_status, resolution_notes, severity,
                       can_be_replayed, replay_attempted, replay_succeeded,
                       business_impact
                FROM dead_letter_events
                WHERE tenant_id = $1
            """
            params = [tenant_id]
            param_index = 2
            
            if resolution_status:
                query += f" AND resolution_status = ${param_index}"
                params.append(resolution_status)
                param_index += 1
            
            if event_type:
                query += f" AND event_type = ${param_index}"
                params.append(event_type)
                param_index += 1
            
            if severity:
                query += f" AND severity = ${param_index}"
                params.append(severity)
                param_index += 1
            
            query += f" ORDER BY failed_at DESC LIMIT ${param_index}"
            params.append(limit)
            
            events = await conn.fetch(query, *params)
            
            return {
                'status': 'success',
                'tenant_id': tenant_id,
                'filters': {
                    'resolution_status': resolution_status,
                    'event_type': event_type,
                    'severity': severity
                },
                'events_count': len(events),
                'events': [dict(event) for event in events]
            }
    
    except Exception as e:
        logger.error(f"Error getting dead letter events: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/v1/system/resilience/health")
async def get_system_health(
    tenant_id: str = Query(..., description="Tenant identifier"),
    node_id: Optional[str] = Query(None, description="Node identifier (for multi-node deployments)")
):
    """
    Get current system health and overload detection
    
    Returns:
        - Overall system status (healthy, degraded, overloaded, critical)
        - CPU usage and overload status
        - Memory usage and overload status
        - API latency metrics (avg, p95, p99) and overload status
        - Event queue backlog and overload status
        - Retry queue size and overload status
        - Error rate and threshold status
        - Overload reasons (if any)
    """
    try:
        resilience_engine = get_resilience_engine()
        health_status = await resilience_engine.check_system_health(tenant_id, node_id)
        
        return {
            'status': 'success',
            'tenant_id': tenant_id,
            'node_id': node_id,
            'timestamp': datetime.now().isoformat(),
            'system_health': health_status
        }
    
    except Exception as e:
        logger.error(f"Error getting system health: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/v1/system/resilience/rate-limits")
async def get_rate_limit_status(
    tenant_id: str = Query(..., description="Tenant identifier"),
    user_id: Optional[str] = Query(None, description="Filter by user ID"),
    endpoint: Optional[str] = Query(None, description="Filter by endpoint"),
    window_hours: int = Query(1, ge=1, le=24, description="Time window in hours")
):
    """
    Get rate limit status
    
    Returns:
        - Rate limit status per user/endpoint
        - Total requests and blocked requests
        - Currently blocked users/IPs
        - Top endpoints by request volume
    """
    try:
        resilience_engine = get_resilience_engine()
        
        async with resilience_engine.db_pool.acquire() as conn:
            query = """
                SELECT user_id, ip_address, endpoint, http_method,
                       SUM(request_count) as total_requests,
                       MAX(rate_limit_threshold) as threshold,
                       MAX(timestamp) as last_request,
                       BOOL_OR(is_blocked) as currently_blocked,
                       MAX(rate_limit_window) as window_type
                FROM rate_limit_logs
                WHERE tenant_id = $1
                  AND timestamp >= NOW() - INTERVAL '1 hour' * $2
            """
            params = [tenant_id, window_hours]
            param_index = 3
            
            if user_id:
                query += f" AND user_id = ${param_index}"
                params.append(user_id)
                param_index += 1
            
            if endpoint:
                query += f" AND endpoint = ${param_index}"
                params.append(endpoint)
                param_index += 1
            
            query += " GROUP BY user_id, ip_address, endpoint, http_method"
            query += " ORDER BY total_requests DESC"
            query += " LIMIT 100"
            
            rate_limits = await conn.fetch(query, *params)
            
            # Calculate summary statistics
            total_requests = sum(row['total_requests'] for row in rate_limits)
            blocked_count = sum(1 for row in rate_limits if row['currently_blocked'])
            
            return {
                'status': 'success',
                'tenant_id': tenant_id,
                'window_hours': window_hours,
                'timestamp': datetime.now().isoformat(),
                'summary': {
                    'total_requests': total_requests,
                    'blocked_users_count': blocked_count,
                    'monitored_entries': len(rate_limits)
                },
                'rate_limits': [dict(row) for row in rate_limits]
            }
    
    except Exception as e:
        logger.error(f"Error getting rate limit status: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# =====================================================
# QUEUE MANAGEMENT ENDPOINTS
# =====================================================

@router.post("/api/v1/system/resilience/retry/{retry_id}")
async def manually_retry_event(
    retry_id: int = Path(..., description="Retry queue entry ID")
):
    """
    Manually trigger retry for a specific event
    
    This forces immediate retry of an event regardless of next_retry_at time.
    Useful for manual intervention when issues are resolved.
    """
    try:
        resilience_engine = get_resilience_engine()
        
        async with resilience_engine.db_pool.acquire() as conn:
            # Get event
            event = await conn.fetchrow("""
                SELECT * FROM retry_queue WHERE retry_id = $1
            """, retry_id)
            
            if not event:
                raise HTTPException(status_code=404, detail=f"Retry event {retry_id} not found")
            
            if event['status'] == 'succeeded':
                return {
                    'status': 'already_succeeded',
                    'retry_id': retry_id,
                    'message': 'Event has already succeeded'
                }
            
            if event['status'] == 'dead_letter':
                return {
                    'status': 'dead_letter',
                    'retry_id': retry_id,
                    'message': 'Event is in dead letter queue. Use replay endpoint instead.'
                }
            
            # Update next_retry_at to NOW to trigger immediate retry
            await conn.execute("""
                UPDATE retry_queue
                SET next_retry_at = NOW(),
                    updated_at = NOW()
                WHERE retry_id = $1
            """, retry_id)
            
            # Process the retry queue for this tenant
            results = await resilience_engine.process_retry_queue(event['tenant_id'], batch_size=1)
            
            return {
                'status': 'retry_triggered',
                'retry_id': retry_id,
                'event_type': event['event_type'],
                'results': results
            }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error manually retrying event: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/api/v1/system/resilience/replay/{event_id}")
async def replay_dead_letter_event(
    event_id: int = Path(..., description="Dead letter event ID"),
    replay_request: ReplayRequest = Body(...)
):
    """
    Replay a dead letter event
    
    Attempts to reprocess a permanently failed event.
    Only works for events with can_be_replayed=TRUE.
    """
    try:
        resilience_engine = get_resilience_engine()
        
        success = await resilience_engine.replay_dead_letter_event(
            event_id,
            replay_request.replayed_by
        )
        
        return {
            'status': 'replayed' if success else 'replay_failed',
            'event_id': event_id,
            'replayed_by': replay_request.replayed_by,
            'success': success,
            'timestamp': datetime.now().isoformat()
        }
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error replaying dead letter event: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.patch("/api/v1/system/resilience/dead-letter/{event_id}")
async def update_dead_letter_status(
    event_id: int = Path(..., description="Dead letter event ID"),
    update_request: DeadLetterUpdateRequest = Body(...)
):
    """
    Update dead letter event resolution status
    
    Used to track investigation and resolution of permanently failed events.
    Status options: pending, investigating, resolved, abandoned
    """
    try:
        resilience_engine = get_resilience_engine()
        
        # Validate resolution_status
        valid_statuses = ['pending', 'investigating', 'resolved', 'abandoned']
        if update_request.resolution_status not in valid_statuses:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid resolution_status. Must be one of: {', '.join(valid_statuses)}"
            )
        
        async with resilience_engine.db_pool.acquire() as conn:
            # Check if event exists
            event = await conn.fetchrow("""
                SELECT event_id FROM dead_letter_events WHERE event_id = $1
            """, event_id)
            
            if not event:
                raise HTTPException(status_code=404, detail=f"Dead letter event {event_id} not found")
            
            # Update status
            await conn.execute("""
                UPDATE dead_letter_events
                SET resolution_status = $1,
                    resolution_notes = COALESCE($2, resolution_notes),
                    resolved_by = COALESCE($3, resolved_by),
                    resolved_at = CASE WHEN $1 = 'resolved' THEN NOW() ELSE resolved_at END,
                    updated_at = NOW()
                WHERE event_id = $4
            """,
                update_request.resolution_status,
                update_request.resolution_notes,
                update_request.resolved_by,
                event_id
            )
            
            return {
                'status': 'updated',
                'event_id': event_id,
                'resolution_status': update_request.resolution_status,
                'timestamp': datetime.now().isoformat()
            }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating dead letter status: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# =====================================================
# STATISTICS ENDPOINTS
# =====================================================

@router.get("/api/v1/system/resilience/statistics")
async def get_resilience_statistics(
    tenant_id: str = Query(..., description="Tenant identifier"),
    window_hours: int = Query(24, ge=1, le=168, description="Time window in hours (max 7 days)")
):
    """
    Get resilience statistics over time window
    
    Returns:
        - Event processing statistics (total, succeeded, failed)
        - Retry statistics (avg retry count, success rate)
        - Dead letter statistics (total, resolved)
        - Rate limit statistics (total requests, blocks)
        - System health trends (avg CPU, memory, latency)
    """
    try:
        resilience_engine = get_resilience_engine()
        
        async with resilience_engine.db_pool.acquire() as conn:
            window_start = f"NOW() - INTERVAL '{window_hours} hours'"
            
            # Retry queue statistics
            retry_stats = await conn.fetchrow(f"""
                SELECT 
                    COUNT(*) as total_events,
                    COUNT(*) FILTER (WHERE status = 'succeeded') as succeeded_count,
                    COUNT(*) FILTER (WHERE status = 'failed') as failed_count,
                    COUNT(*) FILTER (WHERE status = 'dead_letter') as dead_letter_count,
                    AVG(retry_count) as avg_retry_count,
                    MAX(retry_count) as max_retry_count,
                    CAST(COUNT(*) FILTER (WHERE status = 'succeeded') AS FLOAT) / 
                        NULLIF(COUNT(*), 0) * 100 as success_rate_percent
                FROM retry_queue
                WHERE tenant_id = $1
                  AND created_at >= {window_start}
            """, tenant_id)
            
            # Dead letter statistics
            dead_letter_stats = await conn.fetchrow(f"""
                SELECT 
                    COUNT(*) as total_events,
                    COUNT(*) FILTER (WHERE resolution_status = 'resolved') as resolved_count,
                    COUNT(*) FILTER (WHERE replay_succeeded = TRUE) as replay_succeeded_count,
                    CAST(COUNT(*) FILTER (WHERE resolution_status = 'resolved') AS FLOAT) / 
                        NULLIF(COUNT(*), 0) * 100 as resolution_rate_percent
                FROM dead_letter_events
                WHERE tenant_id = $1
                  AND failed_at >= {window_start}
            """, tenant_id)
            
            # Rate limit statistics
            rate_limit_stats = await conn.fetchrow(f"""
                SELECT 
                    SUM(request_count) as total_requests,
                    COUNT(*) FILTER (WHERE is_blocked = TRUE) as blocked_requests,
                    CAST(COUNT(*) FILTER (WHERE is_blocked = TRUE) AS FLOAT) / 
                        NULLIF(COUNT(*), 0) * 100 as block_rate_percent
                FROM rate_limit_logs
                WHERE tenant_id = $1
                  AND timestamp >= {window_start}
            """, tenant_id)
            
            # System health trends
            health_trends = await conn.fetchrow(f"""
                SELECT 
                    AVG(cpu_usage_percent) as avg_cpu_usage,
                    MAX(cpu_usage_percent) as max_cpu_usage,
                    AVG(memory_usage_percent) as avg_memory_usage,
                    MAX(memory_usage_percent) as max_memory_usage,
                    AVG(avg_api_latency_ms) as avg_api_latency,
                    MAX(avg_api_latency_ms) as max_api_latency,
                    COUNT(*) FILTER (WHERE overload_detected = TRUE) as overload_occurrences,
                    COUNT(*) as total_snapshots
                FROM system_health_snapshots
                WHERE tenant_id = $1
                  AND snapshot_at >= {window_start}
            """, tenant_id)
            
            return {
                'status': 'success',
                'tenant_id': tenant_id,
                'window_hours': window_hours,
                'timestamp': datetime.now().isoformat(),
                'statistics': {
                    'retry_queue': dict(retry_stats) if retry_stats else {},
                    'dead_letter': dict(dead_letter_stats) if dead_letter_stats else {},
                    'rate_limiting': dict(rate_limit_stats) if rate_limit_stats else {},
                    'system_health': dict(health_trends) if health_trends else {}
                }
            }
    
    except Exception as e:
        logger.error(f"Error getting resilience statistics: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# =====================================================
# HEALTH CHECK
# =====================================================

@router.get("/api/v1/system/resilience/ping")
async def resilience_health_check():
    """Health check for resilience engine"""
    try:
        resilience_engine = get_resilience_engine()
        
        return {
            'status': 'healthy',
            'service': 'resilience_engine',
            'timestamp': datetime.now().isoformat(),
            'workers': {
                'retry_worker': resilience_engine.retry_worker_running,
                'cleanup_worker': resilience_engine.cleanup_worker_running,
                'health_monitor': resilience_engine.health_monitor_running
            }
        }
    
    except Exception as e:
        return JSONResponse(
            status_code=503,
            content={
                'status': 'unhealthy',
                'service': 'resilience_engine',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
        )
