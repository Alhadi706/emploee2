"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
APP FACTORY - FASTAPI APPLICATION CREATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose:
    Factory function for creating and configuring FastAPI application instance.
    Follows the Application Factory pattern for clean separation of concerns.

Benefits:
    - Single responsibility: app creation only
    - Testable: easy to create test instances
    - Configurable: different configs for dev/prod
    - Reusable: consistent app creation

Pattern:
    Application Factory Pattern - Returns fully configured FastAPI instance
    with metadata, middleware, and documentation settings.

Author: Digital Employees Development Team
Version: 1.0
Date: March 6, 2026
"""

from fastapi import FastAPI
from typing import Optional
import logging

logger = logging.getLogger(__name__)


def create_app(
    title: str = "D-Me.ly Digital Employees",
    description: str = "Intelligent GIS & Business Management Platform",
    version: str = "2.0.0",
    debug: bool = False,
    db_pool = None
) -> FastAPI:
    """
    Create and configure FastAPI application instance.
    
    This factory function creates a fully configured FastAPI application
    with middleware, documentation, and metadata.
    
    Args:
        title: Application title for API documentation
        description: Application description
        version: API version
        debug: Enable debug mode (more verbose logging)
        db_pool: Database connection pool (for middleware)
    
    Returns:
        Configured FastAPI application instance
    
    Example:
        >>> app = create_app()
        >>> # App is ready to mount routers and start
    """
    
    logger.info("🏗️ Creating FastAPI application...")
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # CREATE FASTAPI INSTANCE
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    app = FastAPI(
        title=title,
        description=description,
        version=version,
        debug=debug,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json"
    )
    
    logger.info(f"  ✅ FastAPI app created: {title} v{version}")
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # CONFIGURE MIDDLEWARE
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    from core.middleware_loader import configure_middlewares
    
    configure_middlewares(app, db_pool=db_pool)
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # APPLICATION METADATA
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    app.state.app_name = title
    app.state.app_version = version
    app.state.debug_mode = debug
    
    logger.info("✅ Application factory complete")
    
    return app


def get_app_info(app: FastAPI) -> dict:
    """
    Get application information.
    
    Args:
        app: FastAPI application instance
    
    Returns:
        Dictionary with application metadata
    """
    return {
        "title": app.title,
        "description": app.description,
        "version": app.version,
        "debug": getattr(app.state, 'debug_mode', False),
        "docs_url": app.docs_url,
        "redoc_url": app.redoc_url,
        "openapi_url": app.openapi_url
    }
