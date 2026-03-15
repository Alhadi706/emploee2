"""
PostgreSQL Connection Pool Manager - Production Hardened
Provides centralized database connection pooling for all backend services

Features:
- Async connection pooling with asyncpg
- Automatic pool recovery with retry logic
- Query timeout protection (default 30s)
- Connection leak prevention
- Circuit breaker for overload protection
- Structured logging for slow queries and errors
- Health monitoring and statistics

Author: Digital Employees System
Date: March 4, 2026
Last Updated: Production hardening complete
"""

import asyncpg
import os
import logging
import time
import asyncio
from typing import Optional, Dict, List
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from collections import deque

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global connection pool instance
_pool: Optional[asyncpg.Pool] = None

# Circuit breaker state
_circuit_breaker = {
    'open': False,
    'failures': 0,
    'last_failure_time': None,
    'threshold': 10,  # Open after 10 failures
    'recovery_timeout': 60,  # Try to close after 60 seconds
}

# Query performance tracking
_slow_query_threshold = 2.0  # seconds
_query_latencies = deque(maxlen=100)  # Track last 100 queries

# Pool configuration from environment
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': int(os.getenv('DB_PORT', '5432')),
    'database': os.getenv('DB_NAME', 'digital_employees'),
    'user': os.getenv('DB_USER', 'digital'),
    'password': os.getenv('DB_PASSWORD', 'DigitalPass2026!'),
}

POOL_CONFIG = {
    'min_size': int(os.getenv('DB_POOL_MIN', '5')),
    'max_size': int(os.getenv('DB_POOL_MAX', '20')),
    'timeout': float(os.getenv('DB_POOL_TIMEOUT', '30.0')),
    'command_timeout': float(os.getenv('DB_COMMAND_TIMEOUT', '30.0')),  # Default 30s timeout
    'max_retries': int(os.getenv('DB_POOL_MAX_RETRIES', '3')),
    'retry_delay': float(os.getenv('DB_POOL_RETRY_DELAY', '2.0')),
}


# ============================================================================
# Circuit Breaker Logic
# ============================================================================

def is_circuit_open() -> bool:
    """Check if circuit breaker is open (rejecting requests)"""
    if not _circuit_breaker['open']:
        return False
    
    # Try to close circuit after recovery timeout
    if _circuit_breaker['last_failure_time']:
        elapsed = time.time() - _circuit_breaker['last_failure_time']
        if elapsed > _circuit_breaker['recovery_timeout']:
            logger.info("🔄 Circuit breaker: Attempting recovery...")
            _circuit_breaker['open'] = False
            _circuit_breaker['failures'] = 0
            return False
    
    return True


def record_failure():
    """Record a database operation failure"""
    _circuit_breaker['failures'] += 1
    _circuit_breaker['last_failure_time'] = time.time()
    
    if _circuit_breaker['failures'] >= _circuit_breaker['threshold']:
        if not _circuit_breaker['open']:
            logger.error(f"🚨 Circuit breaker OPENED after {_circuit_breaker['failures']} failures")
            _circuit_breaker['open'] = True


def record_success():
    """Record a successful database operation"""
    if _circuit_breaker['failures'] > 0:
        _circuit_breaker['failures'] = max(0, _circuit_breaker['failures'] - 1)


def record_query_latency(latency_ms: float):
    """Record query latency for monitoring"""
    _query_latencies.append(latency_ms)


# ============================================================================
# Pool Management with Automatic Recovery
# ============================================================================

async def create_pool(retry: int = 0) -> asyncpg.Pool:
    """
    Create and initialize the PostgreSQL connection pool with automatic retry.
    
    Args:
        retry: Current retry attempt (0 = first attempt)
    
    Returns:
        asyncpg.Pool: Initialized connection pool
        
    Raises:
        Exception: If pool creation fails after all retries
    """
    global _pool
    
    if _pool is not None:
        logger.warning("⚠️ Connection pool already exists, returning existing pool")
        return _pool
    
    max_retries = POOL_CONFIG['max_retries']
    retry_delay = POOL_CONFIG['retry_delay']
    
    try:
        if retry > 0:
            logger.info(f"🔄 Retry attempt {retry}/{max_retries} - waiting {retry_delay}s...")
            await asyncio.sleep(retry_delay)
        
        logger.info("🔌 Creating PostgreSQL connection pool...")
        logger.info(f"   Host: {DB_CONFIG['host']}:{DB_CONFIG['port']}")
        logger.info(f"   Database: {DB_CONFIG['database']}")
        logger.info(f"   User: {DB_CONFIG['user']}")
        logger.info(f"   Pool Size: {POOL_CONFIG['min_size']}-{POOL_CONFIG['max_size']}")
        logger.info(f"   Default Timeout: {POOL_CONFIG['command_timeout']}s")
        
        _pool = await asyncpg.create_pool(
            host=DB_CONFIG['host'],
            port=DB_CONFIG['port'],
            database=DB_CONFIG['database'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password'],
            min_size=POOL_CONFIG['min_size'],
            max_size=POOL_CONFIG['max_size'],
            timeout=POOL_CONFIG['timeout'],
            command_timeout=POOL_CONFIG['command_timeout'],
        )
        
        # Test connection
        async with _pool.acquire() as conn:
            version = await conn.fetchval('SELECT version()')
            logger.info(f"✅ Connection pool created successfully")
            logger.info(f"   PostgreSQL: {version[:50]}...")
        
        # Reset circuit breaker on successful connection
        _circuit_breaker['open'] = False
        _circuit_breaker['failures'] = 0
        
        return _pool
        
    except Exception as e:
        logger.error(f"❌ Failed to create connection pool (attempt {retry + 1}/{max_retries + 1}): {e}")
        
        # Record failure for circuit breaker
        record_failure()
        
        # Retry if attempts remaining
        if retry < max_retries:
            return await create_pool(retry=retry + 1)
        else:
            logger.critical(f"🚨 All {max_retries + 1} connection attempts failed - giving up")
            raise


async def close_pool() -> None:
    """
    Close the PostgreSQL connection pool gracefully.
    Waits for all connections to be released.
    """
    global _pool
    
    if _pool is None:
        logger.warning("⚠️ No connection pool to close")
        return
    
    try:
        logger.info("🔌 Closing PostgreSQL connection pool...")
        await _pool.close()
        _pool = None
        logger.info("✅ Connection pool closed successfully")
        
    except Exception as e:
        logger.error(f"❌ Error closing connection pool: {e}")
        raise


def get_pool() -> Optional[asyncpg.Pool]:
    """
    Get the current connection pool instance.
    
    Returns:
        Optional[asyncpg.Pool]: Connection pool or None if not initialized
    """
    if _pool is None:
        logger.warning("⚠️ Connection pool not initialized. Call create_pool() first.")
    return _pool


@asynccontextmanager
async def acquire():
    """
    Context manager to acquire a connection from the pool with leak prevention.
    Automatically releases the connection when done, even if exceptions occur.
    
    Usage:
        async with db_pool.acquire() as conn:
            result = await conn.fetch('SELECT * FROM table')
    
    Yields:
        asyncpg.Connection: Database connection from pool
        
    Raises:
        RuntimeError: If pool is not initialized or circuit breaker is open
    """
    # Check circuit breaker
    if is_circuit_open():
        logger.warning("⚠️ Circuit breaker is OPEN - rejecting request")
        raise RuntimeError("Database circuit breaker is open - service temporarily unavailable")
    
    pool = get_pool()
    if pool is None:
        logger.error("❌ Connection pool not initialized")
        record_failure()
        raise RuntimeError("Connection pool not initialized. Call create_pool() first.")
    
    conn = None
    acquired_at = time.time()
    
    try:
        # Acquire connection from pool
        conn = await pool.acquire()
        acquisition_time = (time.time() - acquired_at) * 1000
        
        # Log slow acquisition (pool exhaustion warning)
        if acquisition_time > 1000:  # > 1 second
            logger.warning(f"⚠️ Slow connection acquisition: {acquisition_time:.0f}ms - possible pool exhaustion")
        
        yield conn
        
        # Record successful operation
        record_success()
        
    except asyncio.TimeoutError:
        logger.error("❌ Connection acquisition timeout - pool may be exhausted")
        record_failure()
        raise
        
    except Exception as e:
        logger.error(f"❌ Error in connection context: {e}")
        record_failure()
        raise
        
    finally:
        # CRITICAL: Always release connection back to pool
        if conn is not None:
            try:
                await pool.release(conn)
            except Exception as release_error:
                logger.error(f"❌ Failed to release connection: {release_error}")


async def execute(query: str, *args, timeout: float = None):
    """
    Execute a query and return nothing (INSERT, UPDATE, DELETE).
    
    Args:
        query: SQL query string
        *args: Query parameters
        timeout: Query timeout in seconds (default: 30s from config)
        
    Returns:
        str: Query execution status
    """
    timeout = timeout or POOL_CONFIG['command_timeout']
    start_time = time.time()
    
    try:
        async with acquire() as conn:
            result = await conn.execute(query, *args, timeout=timeout)
            
        # Log slow queries
        duration = (time.time() - start_time) * 1000
        record_query_latency(duration)
        
        if duration > _slow_query_threshold * 1000:
            logger.warning(f"🐌 Slow query detected: {duration:.0f}ms - {query[:100]}")
        
        return result
        
    except asyncio.TimeoutError:
        duration = (time.time() - start_time) * 1000
        logger.error(f"⏱️ Query timeout after {duration:.0f}ms: {query[:100]}")
        raise


async def fetch(query: str, *args, timeout: float = None):
    """
    Execute a query and return all rows.
    
    Args:
        query: SQL query string
        *args: Query parameters
        timeout: Query timeout in seconds (default: 30s from config)
        
    Returns:
        List[asyncpg.Record]: Query results
    """
    timeout = timeout or POOL_CONFIG['command_timeout']
    start_time = time.time()
    
    try:
        async with acquire() as conn:
            result = await conn.fetch(query, *args, timeout=timeout)
            
        # Log slow queries
        duration = (time.time() - start_time) * 1000
        record_query_latency(duration)
        
        if duration > _slow_query_threshold * 1000:
            logger.warning(f"🐌 Slow query detected: {duration:.0f}ms - {query[:100]}")
        
        return result
        
    except asyncio.TimeoutError:
        duration = (time.time() - start_time) * 1000
        logger.error(f"⏱️ Query timeout after {duration:.0f}ms: {query[:100]}")
        raise


async def fetchrow(query: str, *args, timeout: float = None):
    """
    Execute a query and return a single row.
    
    Args:
        query: SQL query string
        *args: Query parameters
        timeout: Query timeout in seconds (default: 30s from config)
        
    Returns:
        Optional[asyncpg.Record]: Single row or None
    """
    timeout = timeout or POOL_CONFIG['command_timeout']
    start_time = time.time()
    
    try:
        async with acquire() as conn:
            result = await conn.fetchrow(query, *args, timeout=timeout)
            
        # Log slow queries
        duration = (time.time() - start_time) * 1000
        record_query_latency(duration)
        
        if duration > _slow_query_threshold * 1000:
            logger.warning(f"🐌 Slow query detected: {duration:.0f}ms - {query[:100]}")
        
        return result
        
    except asyncio.TimeoutError:
        duration = (time.time() - start_time) * 1000
        logger.error(f"⏱️ Query timeout after {duration:.0f}ms: {query[:100]}")
        raise


async def fetchval(query: str, *args, column: int = 0, timeout: float = None):
    """
    Execute a query and return a single value.
    
    Args:
        query: SQL query string
        *args: Query parameters
        column: Column index to return (default: 0)
        timeout: Query timeout in seconds (default: 30s from config)
        
    Returns:
        Any: Single value from query result
    """
    timeout = timeout or POOL_CONFIG['command_timeout']
    start_time = time.time()
    
    try:
        async with acquire() as conn:
            result = await conn.fetchval(query, *args, column=column, timeout=timeout)
            
        # Log slow queries
        duration = (time.time() - start_time) * 1000
        record_query_latency(duration)
        
        if duration > _slow_query_threshold * 1000:
            logger.warning(f"🐌 Slow query detected: {duration:.0f}ms - {query[:100]}")
        
        return result
        
    except asyncio.TimeoutError:
        duration = (time.time() - start_time) * 1000
        logger.error(f"⏱️ Query timeout after {duration:.0f}ms: {query[:100]}")
        raise


# ============================================================================
# Enhanced Pool Statistics and Health Monitoring
# ============================================================================

async def get_pool_stats() -> dict:
    """
    Get comprehensive connection pool statistics.
    
    Returns:
        dict: Detailed pool statistics including performance metrics
    """
    pool = get_pool()
    
    if pool is None:
        return {
            'status': 'not_initialized',
            'timestamp': datetime.utcnow().isoformat(),
            'pool': None,
            'circuit_breaker': {
                'status': 'unknown',
                'failures': 0,
                'threshold': _circuit_breaker['threshold'],
                'recovery_timeout': _circuit_breaker['recovery_timeout'],
            },
            'query_performance': {
                'avg_latency_ms': None,
                'p95_latency_ms': None,
                'p99_latency_ms': None,
                'sample_size': 0,
            },
            'configuration': {
                'command_timeout': POOL_CONFIG['command_timeout'],
                'max_retries': POOL_CONFIG['max_retries'],
                'retry_delay': POOL_CONFIG['retry_delay'],
            }
        }
    
    # Calculate query performance metrics
    latencies = list(_query_latencies)
    avg_latency = sum(latencies) / len(latencies) if latencies else None
    p95_latency = sorted(latencies)[int(len(latencies) * 0.95)] if latencies else None
    p99_latency = sorted(latencies)[int(len(latencies) * 0.99)] if latencies else None
    
    return {
        'status': 'active',
        'timestamp': datetime.utcnow().isoformat(),
        'pool': {
            'size': pool.get_size(),
            'free': pool.get_idle_size(),
            'active': pool.get_size() - pool.get_idle_size(),
            'utilization_percent': round((pool.get_size() - pool.get_idle_size()) / pool.get_max_size() * 100, 1),
        },
        'circuit_breaker': {
            'status': 'open' if _circuit_breaker['open'] else 'closed',
            'failures': _circuit_breaker['failures'],
            'threshold': _circuit_breaker['threshold'],
            'recovery_timeout': _circuit_breaker['recovery_timeout'],
        },
        'query_performance': {
            'avg_latency_ms': round(avg_latency, 2) if avg_latency else None,
            'p95_latency_ms': round(p95_latency, 2) if p95_latency else None,
            'p99_latency_ms': round(p99_latency, 2) if p99_latency else None,
            'sample_size': len(latencies),
        },
        'configuration': {
            'command_timeout': POOL_CONFIG['command_timeout'],
            'max_retries': POOL_CONFIG['max_retries'],
            'retry_delay': POOL_CONFIG['retry_delay'],
        }
    }


async def get_database_health() -> dict:
    """
    Check database connection health and measure latency.
    
    Returns:
        dict: Health status, latency, and connection info
    """
    import time
    
    try:
        pool = get_pool()
        if pool is None:
            return {
                'healthy': False,
                'error': 'Connection pool not initialized',
                'latency_ms': None,
            }
        
        # Measure query latency
        start_time = time.time()
        async with acquire() as conn:
            await conn.fetchval('SELECT 1')
        latency_ms = (time.time() - start_time) * 1000
        
        # Get pool stats
        stats = await get_pool_stats()
        
        return {
            'healthy': True,
            'latency_ms': round(latency_ms, 2),
            'pool': stats,
            'database': DB_CONFIG['database'],
            'host': DB_CONFIG['host'],
        }
        
    except Exception as e:
        logger.error(f"❌ Database health check failed: {e}")
        return {
            'healthy': False,
            'error': str(e),
            'latency_ms': None,
        }


# ============================================================================
# Utility Functions
# ============================================================================

async def test_connection() -> bool:
    """
    Test if database connection is working.
    
    Returns:
        bool: True if connection successful, False otherwise
    """
    try:
        async with acquire() as conn:
            result = await conn.fetchval('SELECT 1')
            return result == 1
    except Exception as e:
        logger.error(f"❌ Connection test failed: {e}")
        return False


async def get_server_version() -> str:
    """
    Get PostgreSQL server version.
    
    Returns:
        str: PostgreSQL version string
    """
    try:
        async with acquire() as conn:
            version = await conn.fetchval('SELECT version()')
            return version
    except Exception as e:
        logger.error(f"❌ Failed to get server version: {e}")
        return f"Error: {e}"


# ============================================================================
# Export Public API (Async Only)
# ============================================================================

__all__ = [
    'create_pool',
    'close_pool',
    'get_pool',
    'acquire',
    'execute',
    'fetch',
    'fetchrow',
    'fetchval',
    'get_pool_stats',
    'get_database_health',
    'test_connection',
    'get_server_version',
]
