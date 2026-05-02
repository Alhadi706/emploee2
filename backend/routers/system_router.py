"""
System Health and Monitoring Router
Provides endpoints for system health checks, database status, and monitoring

Author: Digital Employees System  
Date: March 4, 2026
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Dict, Optional, List
from datetime import datetime
import sys
import os

# Import connection pool
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
try:
    import db_pool
    POOL_AVAILABLE = True
except ImportError:
    db_pool = None
    POOL_AVAILABLE = False

# Router setup
router = APIRouter(
    prefix="/api/v1/system",
    tags=["System Health & Monitoring"],
    responses={404: {"description": "Not found"}}
)


# ============================================================================
# Pydantic Models
# ============================================================================

class PoolStats(BaseModel):
    """Connection pool statistics"""
    status: str = Field(..., description="Pool status (active/not_initialized)")
    size: int = Field(..., description="Current pool size")
    free: int = Field(..., description="Free/idle connections")
    active: int = Field(..., description="Active connections in use")
    min_size: int = Field(..., description="Minimum pool size")
    max_size: int = Field(..., description="Maximum pool size")


class PoolMetrics(BaseModel):
    """Detailed pool connection metrics"""
    size: int = Field(..., description="Total pool size")
    free: int = Field(..., description="Free connections")
    active: int = Field(..., description="Active connections")
    utilization_percent: float = Field(..., description="Pool utilization percentage")


class CircuitBreakerStatus(BaseModel):
    """Circuit breaker state"""
    status: str = Field(..., description="Circuit breaker status (open/closed)")
    failures: int = Field(..., description="Current failure count")
    threshold: Optional[int] = Field(None, description="Failure threshold")
    recovery_timeout: Optional[int] = Field(None, description="Recovery timeout in seconds")


class QueryPerformance(BaseModel):
    """Query performance statistics"""
    avg_latency_ms: Optional[float] = Field(None, description="Average query latency")
    p95_latency_ms: Optional[float] = Field(None, description="95th percentile latency")
    p99_latency_ms: Optional[float] = Field(None, description="99th percentile latency")
    sample_size: Optional[int] = Field(None, description="Number of queries sampled")


class PoolConfiguration(BaseModel):
    """Pool configuration parameters"""
    command_timeout: float = Field(..., description="Default query timeout in seconds")
    max_retries: int = Field(..., description="Maximum retry attempts")
    retry_delay: float = Field(..., description="Delay between retries in seconds")


class EnhancedPoolStats(BaseModel):
    """Comprehensive connection pool statistics with production monitoring"""
    status: str = Field(..., description="Overall pool status")
    timestamp: Optional[str] = Field(None, description="Stats collection timestamp")
    pool: Optional[PoolMetrics] = Field(None, description="Pool connection metrics")
    circuit_breaker: CircuitBreakerStatus = Field(..., description="Circuit breaker state")
    query_performance: QueryPerformance = Field(..., description="Query performance metrics")
    configuration: Optional[PoolConfiguration] = Field(None, description="Pool configuration")


class DatabaseHealth(BaseModel):
    """Database health status"""
    healthy: bool = Field(..., description="Overall health status")
    latency_ms: Optional[float] = Field(None, description="Query latency in milliseconds")
    pool: Optional[PoolStats] = Field(None, description="Connection pool statistics")
    database: Optional[str] = Field(None, description="Database name")
    host: Optional[str] = Field(None, description="Database host")
    error: Optional[str] = Field(None, description="Error message if unhealthy")


class SystemStatus(BaseModel):
    """Overall system status"""
    service: str = Field(..., description="Service name")
    status: str = Field(..., description="Service status")
    timestamp: str = Field(..., description="Current timestamp")
    database: DatabaseHealth = Field(..., description="Database health")
    pool_available: bool = Field(..., description="Connection pool availability")


# ============================================================================
# Endpoints
# ============================================================================

@router.get(
    "/database-status",
    response_model=DatabaseHealth,
    summary="Database Health Check",
    description="""
    Check PostgreSQL database health and connection pool status.
    
    Returns:
    - Connection pool statistics (size, active, free connections)
    - Query latency measurement
    - Database connectivity status
    - Error details if database is unhealthy
    
    This endpoint is useful for:
    - Load balancer health checks
    - Monitoring connection pool usage
    - Diagnosing database connection issues
    - Performance monitoring
    """
)
async def get_database_status():
    """
    Get detailed database and connection pool status.
    
    Returns:
        DatabaseHealth: Comprehensive database health information
    """
    if not POOL_AVAILABLE or db_pool is None:
        return DatabaseHealth(
            healthy=False,
            error="Connection pool module not available",
            latency_ms=None,
            pool=None,
            database=None,
            host=None
        )
    
    try:
        health = await db_pool.get_database_health()
        
        if health.get('healthy'):
            return DatabaseHealth(
                healthy=True,
                latency_ms=health.get('latency_ms'),
                pool=PoolStats(**health.get('pool', {})),
                database=health.get('database'),
                host=health.get('host'),
                error=None
            )
        else:
            return DatabaseHealth(
                healthy=False,
                error=health.get('error', 'Unknown error'),
                latency_ms=None,
                pool=None,
                database=None,
                host=None
            )
            
    except Exception as e:
        return DatabaseHealth(
            healthy=False,
            error=f"Health check failed: {str(e)}",
            latency_ms=None,
            pool=None,
            database=None,
            host=None
        )


@router.get(
    "/pool-stats",
    response_model=EnhancedPoolStats,
    summary="Enhanced Connection Pool Statistics",
    description="""
    Get comprehensive real-time connection pool statistics including:
    
    - **Pool Metrics**: Size, active connections, utilization percentage
    - **Circuit Breaker**: Status, failure count, threshold configuration
    - **Query Performance**: Average, p95, p99 latency metrics
    - **Configuration**: Timeout, retry settings
    
    This endpoint provides production-grade monitoring data for:
    - Connection pool health monitoring
    - Circuit breaker state tracking
    - Query performance analysis
    - Connection leak detection
    - Pool exhaustion warnings
    
    Sample response:
    ```json
    {
        "status": "active",
        "timestamp": "2026-03-04T12:00:00",
        "pool": {
            "size": 20,
            "free": 15,
            "active": 5,
            "utilization_percent": 25.0
        },
        "circuit_breaker": {
            "status": "closed",
            "failures": 0,
            "threshold": 10,
            "recovery_timeout": 60
        },
        "query_performance": {
            "avg_latency_ms": 42.5,
            "p95_latency_ms": 95.2,
            "p99_latency_ms": 150.8,
            "sample_size": 100
        },
        "configuration": {
            "command_timeout": 30.0,
            "max_retries": 3,
            "retry_delay": 2.0
        }
    }
    ```
    """
)
async def get_pool_statistics():
    """
    Get comprehensive connection pool statistics.
    
    Returns:
        EnhancedPoolStats: Detailed pool statistics with monitoring data
        
    Raises:
        HTTPException: If pool not available or stats retrieval fails
    """
    if not POOL_AVAILABLE or db_pool is None:
        raise HTTPException(
            status_code=503,
            detail="Connection pool not available"
        )
    
    try:
        stats = await db_pool.get_pool_stats()
        return EnhancedPoolStats(**stats)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get pool stats: {str(e)}"
        )


@router.get(
    "/health",
    response_model=SystemStatus,
    summary="Overall System Health",
    description="""
    Comprehensive system health check including:
    - Service availability
    - Database connectivity
    - Connection pool status
    
    This is the main health check endpoint for monitoring tools.
    """
)
async def get_system_health():
    """
    Get overall system health status.
    
    Returns:
        SystemStatus: Complete system health information
    """
    # Get database health
    db_health = await get_database_status()
    
    # Determine overall status
    overall_status = "healthy" if db_health.healthy else "degraded"
    
    return SystemStatus(
        service="Digital Employees System",
        status=overall_status,
        timestamp=datetime.utcnow().isoformat(),
        database=db_health,
        pool_available=POOL_AVAILABLE
    )


@router.get(
    "/database-version",
    summary="PostgreSQL Version",
    description="Get PostgreSQL server version information"
)
async def get_database_version():
    """
    Get PostgreSQL server version.
    
    Returns:
        dict: PostgreSQL version string
        
    Raises:
        HTTPException: If database not accessible
    """
    if not POOL_AVAILABLE or db_pool is None:
        raise HTTPException(
            status_code=503,
            detail="Connection pool not available"
        )
    
    try:
        version = await db_pool.get_server_version()
        return {
            "service": "PostgreSQL",
            "version": version,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get database version: {str(e)}"
        )


@router.get(
    "/test-connection",
    summary="Test Database Connection",
    description="Simple database connection test (returns boolean)"
)
async def test_database_connection():
    """
    Test if database connection is working.
    
    Returns:
        dict: Connection test result
    """
    if not POOL_AVAILABLE or db_pool is None:
        return {
            "connected": False,
            "error": "Connection pool not available"
        }
    
    try:
        connected = await db_pool.test_connection()
        return {
            "connected": connected,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        return {
            "connected": False,
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }


# ============================================================================
# LIVE HEALTH STATS — used by system-explorer dashboard
# ============================================================================

@router.get("/health-stats", summary="Live System Health Stats")
async def get_health_stats():
    """
    Returns real-time row counts per domain schema for the Production Tracer.
    Queries all key schemas and returns counts grouped by domain.
    """
    SCHEMAS = [
        'hr_core', 'finance_core', 'assets_core', 'projects_core',
        'admin_core', 'gis_data', 'workspace', 'inventory_core', 'procurement_core'
    ]

    counts: Dict[str, Dict[str, int]] = {s: {} for s in SCHEMAS}

    if not POOL_AVAILABLE or db_pool is None:
        return {
            "status": "degraded",
            "timestamp": datetime.utcnow().isoformat(),
            "schemas": counts,
            "error": "DB pool not available"
        }

    try:
        async with db_pool.pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT table_schema, table_name
                FROM information_schema.tables
                WHERE table_schema = ANY($1::text[])
                  AND table_type = 'BASE TABLE'
                ORDER BY table_schema, table_name
            """, SCHEMAS)

            for row in rows:
                schema = row['table_schema']
                table  = row['table_name']
                try:
                    cnt = await conn.fetchval(
                        f'SELECT COUNT(*) FROM {schema}.{table}'
                    )
                    counts[schema][table] = int(cnt)
                except Exception:
                    counts[schema][table] = -1

        # ── Aggregate totals per domain ──────────────────────────────────────
        def total(schema: str) -> int:
            return sum(v for v in counts.get(schema, {}).values() if v >= 0)

        def nonempty(schema: str) -> int:
            return sum(1 for v in counts.get(schema, {}).values() if v > 0)

        return {
            "status": "ok",
            "timestamp": datetime.utcnow().isoformat(),
            "schemas": counts,
            "summary": {
                "hr": {
                    "employees":  counts.get("hr_core", {}).get("employees", 0),
                    "positions":  counts.get("hr_core", {}).get("positions", 0),
                    "grades":     counts.get("hr_core", {}).get("grades", 0),
                    "total_rows": total("hr_core"),
                    "live_tables": nonempty("hr_core"),
                },
                "finance": {
                    "budgets":    counts.get("finance_core", {}).get("budgets", 0),
                    "expenses":   counts.get("finance_core", {}).get("expenses", 0),
                    "total_rows": total("finance_core"),
                    "live_tables": nonempty("finance_core"),
                },
                "admin": {
                    "incoming_letters": counts.get("admin_core", {}).get("incoming_letters", 0),
                    "outgoing_letters": counts.get("admin_core", {}).get("outgoing_letters", 0),
                    "total_rows": total("admin_core"),
                    "live_tables": nonempty("admin_core"),
                },
                "gis": {
                    "layers":     counts.get("gis_data", {}).get("layers", 0),
                    "total_rows": total("gis_data"),
                    "live_tables": nonempty("gis_data"),
                },
                "projects": {
                    "projects":   counts.get("projects_core", {}).get("projects", 0),
                    "total_rows": total("projects_core"),
                    "live_tables": nonempty("projects_core"),
                },
                "inventory": {
                    "warehouses":  counts.get("inventory_core", {}).get("warehouses", 0),
                    "items":       counts.get("inventory_core", {}).get("inventory_items", 0),
                    "total_rows":  total("inventory_core"),
                    "live_tables": nonempty("inventory_core"),
                },
                "procurement": {
                    "suppliers":   counts.get("procurement_core", {}).get("suppliers", 0),
                    "orders":      counts.get("procurement_core", {}).get("purchase_orders", 0),
                    "total_rows":  total("procurement_core"),
                    "live_tables": nonempty("procurement_core"),
                },
                "workspace": {
                    "projects":    counts.get("workspace", {}).get("projects", 0),
                    "employees":   counts.get("workspace", {}).get("employees", 0),
                    "total_rows":  total("workspace"),
                    "live_tables": nonempty("workspace"),
                },
                "assets": {
                    "assets":      counts.get("assets_core", {}).get("assets", 0),
                    "total_rows":  total("assets_core"),
                    "live_tables": nonempty("assets_core"),
                },
            }
        }

    except Exception as e:
        return {
            "status": "error",
            "timestamp": datetime.utcnow().isoformat(),
            "schemas": counts,
            "error": str(e)
        }


# Export router
__all__ = ['router']
