"""
Startup Module - Modular Initialization Components

This package contains modular startup components extracted from main.py
to improve maintainability and reduce file size.

Components:
- database_startup: Database pool and schema initialization
- event_bus_startup: Event bus and listener registration
- monitoring_startup: Monitoring engine initialization
- engines_startup: All engine initializations
- integrations_startup: Cross-engine integrations
- system_startup: Master orchestrator
- dependencies_builder: Builds startup dependencies dictionary (NEW)

Usage:
    from startup import initialize_system, build_startup_dependencies
    from core import load_engines
    
    engines, flags = load_engines()
    deps = build_startup_dependencies(db_pool, init_db, engines, flags)
    await initialize_system(app, **deps)
"""

from .system_startup import initialize_system
from .dependencies_builder import build_startup_dependencies, get_dependencies_info

__all__ = ['initialize_system', 'build_startup_dependencies', 'get_dependencies_info']
