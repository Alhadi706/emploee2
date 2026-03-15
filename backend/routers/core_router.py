"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CORE ROUTER - ESSENTIAL SYSTEM ENDPOINTS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose:
    Essential root-level endpoints for health checks, monitoring, and API info.
    These endpoints are critical for Docker healthchecks, load balancers,
    and monitoring systems.

Endpoints:
    - GET /health - Health check endpoint (Docker healthcheck)
    - GET / - API root with version and documentation links

Note:
    This router has no prefix - endpoints mount directly at root level.

Author: Digital Employees Development Team
Version: 1.0
Date: March 6, 2026
"""

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from datetime import datetime
from typing import Dict, Any

router = APIRouter(tags=["System"])


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MODULE-LEVEL STATE (set by main.py during startup)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

_router_stats = {"loaded": 0, "total_routers": 0}
_db_available = False


def set_system_state(router_stats: Dict[str, Any], db_available: bool) -> None:
    """
    Set system state for health check reporting.
    
    Called by main.py during startup to inject system state.
    
    Args:
        router_stats: Router loading statistics from router_loader
        db_available: Database availability status
    """
    global _router_stats, _db_available
    _router_stats = router_stats
    _db_available = db_available


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# HEALTH CHECK ENDPOINT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/health",
    summary="System Health Check",
    description="Health check endpoint for Docker healthcheck and monitoring systems"
)
async def health_check():
    """
    Health check endpoint for Docker healthcheck and monitoring systems.
    
    Returns:
        200 OK: System is healthy and operational
        503 Service Unavailable: System is degraded
        
    Response includes:
        - Overall status (healthy/degraded)
        - Timestamp (ISO 8601 UTC)
        - Version
        - Component status (API, database, routers)
    
    Used by:
        - Docker HEALTHCHECK
        - Kubernetes liveness probes
        - Load balancer health checks
        - Monitoring systems (Prometheus, Datadog, etc.)
    """
    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "version": "2.0.0",
        "components": {
            "api": "operational",
            "database": "connected" if _db_available else "unavailable",
            "routers": f"{_router_stats['loaded']}/{_router_stats['total_routers']} loaded",
            "multi_authority_mode": "active"
        }
    }
    
    # If database is down, return 503 Service Unavailable
    if not _db_available:
        health_status["status"] = "degraded"
        health_status["components"]["database"] = "disconnected"
        return JSONResponse(
            status_code=503,
            content=health_status
        )
    
    return health_status


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# API ROOT ENDPOINT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/",
    summary="API Root",
    description="API information and documentation links"
)
async def root():
    """
    Root endpoint providing API information and links to documentation.
    
    Returns:
        JSON response with:
        - API name and description
        - Version
        - Status
        - Documentation links (Swagger, ReDoc)
        - Available endpoints
        - Feature list
    
    This endpoint helps developers discover the API and navigate to documentation.
    """
    return {
        "name": "D-Me.ly Digital Employees API",
        "version": "2.0.0",
        "status": "operational",
        "description": "Intelligent GIS & Business Management Platform",
        "documentation": {
            "swagger": "/docs",
            "redoc": "/redoc",
            "openapi": "/openapi.json"
        },
        "endpoints": {
            "health": "/health",
            "system": "/api/v1/system",
            "api": "/api/v1"
        },
        "features": [
            "Multi-tenant architecture",
            "GIS data management",
            "AI-powered assistance",
            "Strategic recommendations",
            "Executive dashboards",
            "Workflow automation",
            "IoT sensor integration",
            "Data lake analytics",
            "Digital twin modeling",
            "Real-time monitoring"
        ],
        "support": {
            "docs": "https://docs.d-me.ly",
            "api_docs": "/docs"
        }
    }
