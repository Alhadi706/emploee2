"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
MIDDLEWARE LOADER - CENTRALIZED MIDDLEWARE CONFIGURATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose:
    Centralized middleware configuration and setup for FastAPI application.
    Separates middleware concerns from main application bootstrap.

Middleware Stack:
    1. Audit Middleware - Logs all critical actions
    2. CORS Middleware - Cross-origin resource sharing
    3. Tenant Isolation Middleware - Multi-tenant data isolation

Benefits:
    - Clean separation of concerns
    - Reusable middleware configuration
    - Easy to test and maintain
    - Simplified main.py

Author: Digital Employees Development Team
Version: 1.0
Date: March 6, 2026
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

logger = logging.getLogger(__name__)


def configure_middlewares(app: FastAPI, db_pool=None) -> None:
    """
    Configure all middleware for the FastAPI application.
    
    Args:
        app: FastAPI application instance
        db_pool: Database connection pool (required for tenant middleware)
    
    Middleware Order (applied in reverse):
        1. Tenant Isolation (first to process requests)
        2. CORS (cross-origin handling)
        3. Audit (last to process, logs everything)
    """
    
    logger.info("🔧 Configuring middleware stack...")
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # 1. AUDIT MIDDLEWARE (Governance & Compliance)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    try:
        from governance_middleware import AuditMiddleware
        app.add_middleware(AuditMiddleware)
        logger.info("  ✅ Audit Middleware enabled")
    except ImportError:
        logger.warning("  ⚠️ Audit Middleware not available (governance_middleware not found)")
    except Exception as e:
        logger.warning(f"  ⚠️ Audit Middleware initialization failed: {e}")
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # 2. CORS MIDDLEWARE (Cross-Origin Resource Sharing)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    cors_origins = [
        "https://d-me.ly",
        "https://www.d-me.ly",
        "http://localhost:3000",  # Development
        "http://localhost:3001",  # Alternative development port
    ]
    
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
        allow_headers=[
            "Content-Type",
            "Authorization",
            "Accept",
            "Origin",
            "X-Requested-With",
            "X-Tenant-ID",
            "X-Tenant-Code",
            "X-Staff-Token",
            "X-Staff-Api-Key",
        ],
        expose_headers=[
            "Content-Length",
            "Content-Range",
            "X-Tenant-ID",
            "X-Tenant-Code",
            "X-Response-Time"
        ],
        max_age=600,  # Cache preflight requests for 10 minutes
    )
    logger.info("  ✅ CORS Middleware enabled")
    logger.info(f"     Allowed origins: {len(cors_origins)}")
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # 3. TENANT ISOLATION MIDDLEWARE (Multi-Tenancy)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    try:
        from tenant_middleware import TenantIsolationMiddleware
        
        if db_pool is None:
            logger.warning("  ⚠️ Tenant Isolation Middleware skipped (db_pool not provided)")
        else:
            app.add_middleware(TenantIsolationMiddleware, db_pool=db_pool)
            logger.info("  ✅ Tenant Isolation Middleware enabled")
    
    except ImportError:
        logger.warning("  ⚠️ Tenant Isolation Middleware not available (tenant_middleware not found)")
    except Exception as e:
        logger.warning(f"  ⚠️ Tenant Isolation Middleware initialization failed: {e}")
    
    
    logger.info("✅ Middleware configuration complete")


def get_middleware_info() -> dict:
    """
    Get information about configured middleware.
    
    Returns:
        Dictionary with middleware information
    """
    return {
        "middleware_count": 3,
        "middleware_stack": [
            {
                "name": "Audit Middleware",
                "purpose": "Logs all critical actions for governance and compliance",
                "module": "governance_middleware"
            },
            {
                "name": "CORS Middleware",
                "purpose": "Handles cross-origin resource sharing",
                "module": "fastapi.middleware.cors"
            },
            {
                "name": "Tenant Isolation Middleware",
                "purpose": "Enforces multi-tenant data isolation",
                "module": "tenant_middleware"
            }
        ],
        "processing_order": [
            "1. Tenant Isolation (processes tenant context first)",
            "2. CORS (handles cross-origin requests)",
            "3. Audit (logs all actions last)"
        ]
    }
