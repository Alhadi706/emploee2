"""
Monitoring Startup Module

Handles observability and monitoring system initialization.
"""

import asyncio


async def initialize_monitoring_system(app, db_pool=None, MONITORING_AVAILABLE=False, POOL_AVAILABLE=False,
                                       initialize_monitoring_engine=None, get_monitoring_engine=None):
    """
    Initialize observability and monitoring system.
    
    Args:
        app: FastAPI application instance
        db_pool: Database pool module
        MONITORING_AVAILABLE: Whether monitoring is available
        POOL_AVAILABLE: Whether pool is available
        initialize_monitoring_engine: Monitoring engine initialization function
        get_monitoring_engine: Monitoring engine getter function
    
    Returns:
        object: Initialized monitoring engine instance or None
    """
    print("\n" + "="*60)
    print("📊 OBSERVABILITY & MONITORING INITIALIZATION")
    print("="*60)
    
    monitoring_engine = None
    
    if MONITORING_AVAILABLE and POOL_AVAILABLE and db_pool:
        try:
            print("📊 Initializing Observability & Monitoring System...")
            
            # Initialize monitoring engine with database pool
            monitoring_engine = initialize_monitoring_engine(db_pool.pool)
            print("  ✓ Monitoring engine initialized")
            
            # Store monitoring engine in app state for middleware access
            app.state.monitoring_engine = monitoring_engine
            
            # Start background monitoring tasks
            await monitoring_engine.start_monitoring()
            print("  ✓ Background monitoring tasks started")
            
            print("  ✅ Observability & Monitoring System ready")
        except Exception as e:
            print(f"  ⚠️ Monitoring engine initialization failed: {e}")
            monitoring_engine = None
    else:
        print("  ⏭️  Observability & Monitoring System disabled (requires connection pool)")
    
    print("="*60)
    print(f"✅ Monitoring system initialization complete: {'✓' if monitoring_engine else '✗'}")
    print("="*60 + "\n")
    
    return monitoring_engine
