# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 🗺️ DIGITAL EMPLOYEES SYSTEM - MAIN APPLICATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 
# ULTRA-CLEAN BOOTSTRAP ARCHITECTURE
# 
# Structure:
#   1. Core Imports (Database, Engines)
#   2. App Creation (Factory Pattern)
#   3. Router Loading (Automatic)  
#   4. Startup Event (Modular System Initialization)
#   5. Shutdown Event (Resource Cleanup)
#   6. Main Entry Point
# 
# All configuration extracted to:
#   - core/app_factory.py (FastAPI app creation)
#   - core/middleware_loader.py (Middleware configuration)
#   - core/router_loader.py (Router management)
#   - routers/core_router.py (Health check, root endpoints)
#   - startup/ (Modular startup system)
# 
# Result: main.py reduced from 583 lines to ~220 lines (62% reduction)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

import asyncio

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CORE IMPORTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# Database initialization (PostgreSQL)
try:
    from db import init_db, close_db
    DB_AVAILABLE = True
    print("✅ PostgreSQL database module loaded")
except Exception as e:
    print(f"⚠️ Database module not available: {e}")
    init_db = None
    close_db = None
    DB_AVAILABLE = False

# Connection Pool (New - for multiprocess stability)
try:
    import db_pool
    POOL_AVAILABLE = True
    print("✅ PostgreSQL connection pool module loaded")
except Exception as e:
    print(f"⚠️ Connection pool not available: {e}")
    db_pool = None
    POOL_AVAILABLE = False

# Notification Service (for system alerts)
try:
    from notification_service import notification_service
except:
    notification_service = None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENGINE LOADER (Dynamic Loading - Replaces 200+ lines of imports)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

from core import load_engines

# Load all engines dynamically (Event Bus, Monitoring, Identity, Knowledge,
# Workflow, Digital Twin, Executive Command, Resilience, Tenant Config,
# Subscription, Data Lake, IoT Sensor, Strategic Advisor, etc.)
engines, engine_flags = load_engines()

# Extract commonly used engine functions (for backward compatibility)
get_event_bus = engines.get('get_event_bus')
get_monitoring_engine = engines.get('get_monitoring_engine')
get_interaction_gateway = engines.get('get_interaction_gateway')

# Extract availability flags (for backward compatibility)
EVENT_BUS_AVAILABLE = engine_flags.get('EVENT_BUS_AVAILABLE', False)
MONITORING_AVAILABLE = engine_flags.get('MONITORING_AVAILABLE', False)
CHANNELS_GATEWAY_AVAILABLE = engine_flags.get('CHANNELS_GATEWAY_AVAILABLE', False)
IDENTITY_ENGINE_AVAILABLE = engine_flags.get('IDENTITY_ENGINE_AVAILABLE', False)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# APP INITIALIZATION (Factory Pattern)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

from core import create_app, load_routers

# Create FastAPI app with middleware configured
app = create_app(
    title="D-Me.ly Digital Employees",
    description="Intelligent GIS & Business Management Platform",
    version="2.0.0",
    db_pool=db_pool if POOL_AVAILABLE else None
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ROUTER MOUNTING (Automatic)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# Load and mount all routers automatically (68 routers)
router_stats = load_routers(app)
from routers.engineering_workspace_router import router as workspace_router
app.include_router(workspace_router)

# Mount Intelligence Router (Intelligence Orchestration Layer)
from routers.intelligence_router import router as intelligence_router
app.include_router(intelligence_router)

# Mount AI Tools Router (KMZ upload, PDF generation, etc.)
from routers.tools_router import router as tools_router
app.include_router(tools_router)

# Mount File Management Router (File uploads for all ERP modules)
from routers.files_router import router as files_router
app.include_router(files_router)

# Mount ERP-GIS Spatial Integration Router
from routers.erp_spatial_router import router as erp_spatial_router
app.include_router(erp_spatial_router)
print("✅ ERP-GIS Spatial Integration router loaded")

# Set system state for health check endpoints
try:
    from routers.core_router import set_system_state
    set_system_state(router_stats, DB_AVAILABLE)
except Exception as e:
    print(f"⚠️ Could not set system state: {e}")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# STARTUP EVENT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.on_event("startup")
async def startup_event():
    """Initialize system using modular startup components."""
    
    # Import modular startup orchestrator and dependencies builder
    from startup import initialize_system, build_startup_dependencies
    
    # Optional: System notification (Background)
    async def send_system_notification():
        """Send system restored notification after 3 seconds"""
        await asyncio.sleep(3)
        try:
            if notification_service:
                await notification_service.send_system_alert(
                    alert_type="system_restored",
                    details="D-Me.ly platform operational: Backend ✅ Database ✅ GIS ✅ AI ✅"
                )
                print("  ✓ System notification sent")
        except Exception as e:
            print(f"  ⚠️ Notification failed: {e}")
    
    print("📢 Queueing system notification...")
    asyncio.create_task(send_system_notification())
    
    # Optional: Report Worker (Background)
    try:
        print("📄 Starting background report worker...")
        from main_helpers import start_report_worker
        start_report_worker()
        print("  ✓ Report worker started")
    except:
        print("  ⏭️  Report worker not available")
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # MODULAR SYSTEM INITIALIZATION
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    # Build startup dependencies from loaded engines
    startup_deps = build_startup_dependencies(
        db_pool=db_pool,
        init_db=init_db,
        engines=engines,
        flags=engine_flags
    )
    
    # Execute modular startup orchestration
    await initialize_system(app, **startup_deps)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SHUTDOWN EVENT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.on_event("shutdown")
async def shutdown_event():
    """Clean shutdown - close database connections and engine resources"""
    print("\n" + "="*60)
    print("🔌 Digital Employees System - Shutting Down")
    print("="*60)
    
    # Stop monitoring system
    if MONITORING_AVAILABLE:
        try:
            monitoring = get_monitoring_engine()
            monitoring.stop_monitoring()
            await monitoring.metric_collector.flush()
            print("  ✓ Monitoring system stopped")
        except Exception as e:
            print(f"  ⚠️ Monitoring shutdown error: {e}")
    
    # Stop channels gateway
    if CHANNELS_GATEWAY_AVAILABLE:
        try:
            gateway = get_interaction_gateway()
            gateway.stop_background_tasks()
            print("  ✓ Channels gateway stopped")
        except Exception as e:
            print(f"  ⚠️ Gateway shutdown error: {e}")
    
    # Identity engine cleanup
    if IDENTITY_ENGINE_AVAILABLE:
        print("  ✓ Identity engine shutdown complete")
    
    # Stop event bus background processor
    if EVENT_BUS_AVAILABLE:
        try:
            event_bus = get_event_bus()
            event_bus.stop_background_processor()
            print("  ✓ Event bus processor stopped")
        except Exception as e:
            print(f"  ⚠️ Event bus shutdown error: {e}")
    
    # Close connection pool
    if POOL_AVAILABLE and db_pool:
        try:
            await db_pool.close_pool()
            print("  ✓ Connection pool closed")
        except Exception as e:
            print(f"  ⚠️ Error closing pool: {e}")
    
    # Close database connections
    if DB_AVAILABLE and close_db:
        try:
            await close_db()
            print("  ✓ Database connections closed")
        except Exception as e:
            print(f"  ⚠️ Error closing database: {e}")
    
    print("="*60)
    print("✅ Shutdown Complete")
    print("="*60 + "\n")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MAIN ENTRY POINT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8002,
        log_level="info"
    )
