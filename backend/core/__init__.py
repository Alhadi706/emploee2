"""
Core Module - Application Bootstrap and Router Management

This module provides centralized application creation, middleware configuration,
and router management for the Digital Employees platform.

Main Components:
    - app_factory.py: FastAPI application creation (Application Factory Pattern)
    - middleware_loader.py: Centralized middleware configuration
    - router_loader.py: Router registry and automatic loading system
    - engine_loader.py: Dynamic engine import system (NEW - replaces 200+ lines)

Usage:
    from core import create_app, load_routers, load_engines
    
    app = create_app()
    engines, flags = load_engines()
    load_routers(app)

Features:
    - Clean bootstrap architecture
    - Automatic router import and mounting (68 routers)
    - Dynamic engine loading (17+ engines)
    - Safe error handling for optional components
    - Comprehensive logging
    - Statistics and debugging utilities

Benefits:
    - Ultra-clean main.py (under 250 lines)
    - Separation of concerns
    - Testable components
    - Easy configuration management

Version: 2.1
Last Updated: March 6, 2026
Status: Production Ready
"""

from .app_factory import create_app, get_app_info
from .middleware_loader import configure_middlewares, get_middleware_info
from .engine_loader import load_engines, get_engine_info, ENGINE_REGISTRY
from .router_loader import (
    load_routers,
    get_router_count,
    get_categories,
    get_routers_by_category,
    print_registry_summary,
    ROUTER_REGISTRY
)

__all__ = [
    # App Factory
    'create_app',
    'get_app_info',
    
    # Middleware
    'configure_middlewares',
    'get_middleware_info',
    
    # Engine Loader
    'load_engines',
    'get_engine_info',
    'ENGINE_REGISTRY',
    
    # Router Loader
    'load_routers',
    'get_router_count',
    'get_categories',
    'get_routers_by_category',
    'print_registry_summary',
    'ROUTER_REGISTRY'
]

__version__ = '2.0'
__author__ = 'Digital Employees Development Team'
