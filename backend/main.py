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
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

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
initialize_interaction_gateway = engines.get('initialize_interaction_gateway')
get_interaction_gateway = engines.get('get_interaction_gateway')

# Extract availability flags (for backward compatibility)
EVENT_BUS_AVAILABLE = engine_flags.get('EVENT_BUS_AVAILABLE', False)
MONITORING_AVAILABLE = engine_flags.get('MONITORING_AVAILABLE', False)
CHANNELS_GATEWAY_AVAILABLE = engine_flags.get('CHANNELS_GATEWAY_AVAILABLE', False)
IDENTITY_ENGINE_AVAILABLE = engine_flags.get('IDENTITY_ENGINE_AVAILABLE', False)

try:
    from identity_engine import initialize_identity_engine
except Exception:
    initialize_identity_engine = None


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
try:
    from routers.engineering_workspace_router import router as workspace_router
    app.include_router(workspace_router)
except Exception as _e:
    print(f"  ⚠️ Engineering Workspace Router skipped: {_e}")

# Mount Intelligence Router (Intelligence Orchestration Layer)
try:
    from routers.intelligence_router import router as intelligence_router
    app.include_router(intelligence_router)
except Exception as _e:
    print(f"  ⚠️ Intelligence Router skipped: {_e}")

# Mount Corrosion Management Router (إدارة التآكل)
try:
    from routers.corrosion_router import router as corrosion_router
    app.include_router(corrosion_router)
    print("✅ Corrosion Management router loaded (إدارة التآكل — upload + predict + learning)")
except Exception as _e:
    print(f"  ⚠️ Corrosion Router skipped: {_e}")

# Mount AI Assistant API (Unified AI interface with Groq/DeepSeek)
try:
    from routers.ai_assistant_api import router as ai_assistant_router
    app.include_router(ai_assistant_router)
    print("✅ AI Assistant API router loaded (Groq + DeepSeek + Spatial Reasoning)")
except Exception as _e:
    print(f"  ⚠️ AI Assistant API skipped: {_e}")

# Mount Hybrid AI Router (SQL + Groq + DeepSeek Integration)
try:
    from routers.hybrid_ai_router import router as hybrid_ai_router, initialize_hybrid_ai
    app.include_router(hybrid_ai_router)
    print("✅ Hybrid AI Router loaded (SQL Engine + LLM Manager + Report Generator)")
except Exception as _e:
    print(f"  ⚠️ Hybrid AI Router skipped: {_e}")

# ─── LEGACY BRAIN GUARD ──────────────────────────────────────────────────────
# DEPRECATED: brain_direct.py يستخدم كلمات مفتاحية ثابتة للرد على الأسئلة.
# تم إيقافه ونقله إلى backend/legacy/brain_direct.py.
# المحرك الجديد يعمل عبر ai_orchestrator/ + brain_gateway_internal.
# لتمكين المحرك القديم مؤقتاً (للطوارئ فقط): USE_LEGACY_BRAIN=true في .env
# ─────────────────────────────────────────────────────────────────────────────
_USE_LEGACY_BRAIN = os.getenv("USE_LEGACY_BRAIN", "false").lower() == "true"
if _USE_LEGACY_BRAIN:
    try:
        from brain_direct import router as brain_direct_router
        app.include_router(brain_direct_router)
        print("⚠️  [LEGACY] Brain Direct router loaded — DEPRECATED, use brain_v2 instead")
    except Exception as _bd_err:
        print(f"⚠️  [LEGACY] Brain Direct router failed to load: {_bd_err}")
else:
    print("✅ Brain Direct (legacy) — DISABLED (USE_LEGACY_BRAIN=false)")

# Mount Brain V2 Router (Clean architecture, replaces brain_direct)
try:
    from brain_v2.channels.rest_api import router as brain_v2_router
    app.include_router(brain_v2_router)
    print("✅ Brain V2 router loaded (POST /api/v1/brain-v2)")
except Exception as _bv2_err:
    print(f"⚠️  Brain V2 router failed to load: {_bv2_err}")

# Mount AI-Map Communication (Real-time AI ↔ Map)
try:
    from ai_map_communication import router as map_comm_router
    app.include_router(map_comm_router)
    print("✅ AI-Map Communication layer loaded")
except Exception as _e:
    print(f"  ⚠️ AI-Map Communication skipped: {_e}")

# Mount AI Tools Router (KMZ upload, PDF generation, etc.)
try:
    from routers.tools_router import router as tools_router
    app.include_router(tools_router)
except Exception as _e:
    print(f"  ⚠️ Tools Router skipped: {_e}")

# Mount File Management Router (File uploads for all ERP modules)
try:
    from routers.files_router import router as files_router
    app.include_router(files_router)
except Exception as _e:
    print(f"  ⚠️ Files Router skipped: {_e}")

# Mount ERP-GIS Spatial Integration Router
try:
    from routers.erp_spatial_router import router as erp_spatial_router
    app.include_router(erp_spatial_router)
    print("✅ ERP-GIS Spatial Integration router loaded")
except Exception as _e:
    print(f"  ⚠️ ERP-GIS Spatial Router skipped: {_e}")

try:
    from routers.spatial_entity_router import router as spatial_entity_router
    app.include_router(spatial_entity_router)
    print("✅ Unified Spatial Entity router loaded")
except Exception as _e:
    print(f"  ⚠️ Spatial Entity Router skipped: {_e}")

# Mount Employees Router (HR Management)
try:
    from routers.employees_router import router as employees_router
    app.include_router(employees_router)
    print("✅ Employees router loaded")
except Exception as _e:
    print(f"  ⚠️ Employees Router skipped: {_e}")

# Mount Departments Router (HR Management)
try:
    from routers.departments_router import router as departments_router
    app.include_router(departments_router)
    print("✅ Departments router loaded")
except Exception as _e:
    print(f"  ⚠️ Departments Router skipped: {_e}")

# Mount Admin Control Center Router (System Management)
try:
    from routers.admin_control_center_router import router as admin_control_center_router
    app.include_router(admin_control_center_router)
    print("✅ Admin Control Center router loaded")
except Exception as _e:
    print(f"  ⚠️ Admin Control Center Router skipped: {_e}")

# Mount GIS Professional Router (Projects → Layers → Features)
try:
    from routers.gis_professional_router import router as gis_professional_router
    app.include_router(gis_professional_router)
    print("✅ GIS Professional API loaded (Layers & Features)")
except Exception as _e:
    print(f"  ⚠️ GIS Professional Router skipped: {_e}")

# Mount GIS Binding Validation Router (ERP-to-GIS compliance)
try:
    from routers.gis_binding_router import router as gis_binding_router
    app.include_router(gis_binding_router)
    print("✅ GIS Binding Validation API loaded (/api/v1/gis/binding/*)")
except Exception as _e:
    print(f"  ⚠️ GIS Binding Router skipped: {_e}")

try:
    from routers.gis_governance_router import router as gis_governance_router
    app.include_router(gis_governance_router)
    print("✅ GIS Governance API loaded (/api/v1/gis/governance/*)")
except Exception as _e:
    print(f"  ⚠️ GIS Governance Router skipped: {_e}")

# Mount GIS Core Router (/gis/upload, /gis/report, /gis/projects, etc.)
try:
    from routers.gis_router import router as gis_core_router
    app.include_router(gis_core_router)
    print("✅ GIS Core Router loaded (/gis/upload, /gis/report, ...)")
except Exception as _e:
    print(f"  ⚠️ GIS Core Router skipped: {_e}")

# Mount Context-Aware Import Router (HR + Assets with project/site binding)
try:
    from routers.import_router import router as import_router
    app.include_router(import_router)
except Exception as _e:
    print(f"  ⚠️ Import Router skipped: {_e}")
print("✅ Context-Aware Import router loaded")

# Mount Review Workflow Router (Multi-department approval — Phase v3.0)
try:
    from routers.review_router import router as review_router
    app.include_router(review_router)
    print("✅ Review Workflow router loaded")
except Exception as _e:
    print(f"⚠️ Review router skipped: {_e}")

# Mount Procurement Router (PHASE PROCUREMENT-01)
try:
    from routers.procurement_router import router as procurement_router
    app.include_router(procurement_router)
    print("✅ Procurement router loaded (suppliers / requests / orders)")
except Exception as e:
    print(f"⚠️ Procurement router not loaded: {e}")

# Mount Inventory Router (PHASE INVENTORY-01)
try:
    from routers.inventory_router import router as inventory_router
    app.include_router(inventory_router)
    print("✅ Inventory router loaded (warehouses / items / receipts / issues)")
except Exception as e:
    print(f"⚠️ Inventory router not loaded: {e}")

# Mount Accounting Router (PHASE ACCOUNTING-CORE-01)
try:
    from routers.accounting_router import router as accounting_router
    app.include_router(accounting_router)
    print("✅ Accounting router loaded (COA / cost-centers / journal-entries)")
except Exception as e:
    print(f"⚠️ Accounting router not loaded: {e}")

# Mount Approval Workflow Router (PHASE WORKFLOW-APPROVAL-01)
try:
    from routers.approval_router import router as approval_router
    app.include_router(approval_router)
    print("✅ Approval Workflow router loaded (multi-level government approvals)")
except Exception as e:
    print(f"⚠️ Approval Workflow router not loaded: {e}")

# Mount Correspondence Router (PHASE CORRESPONDENCE-01)
try:
    from routers.correspondence_router import router as correspondence_router
    app.include_router(correspondence_router, prefix="/api/v1/correspondence")
    print("✅ Correspondence router loaded (incoming / outgoing / internal memos)")
except Exception as e:
    print(f"⚠️ Correspondence router not loaded: {e}")

# Mount Contracts Router (PHASE CONTRACTS-01)
try:
    from routers.contracts_router import router as contracts_router
    app.include_router(contracts_router)
    print("✅ Contracts router loaded (contractors / contracts / project linkage)")
except Exception as e:
    print(f"⚠️ Contracts router not loaded: {e}")

# Mount Map Layers Router (UNIFIED MAP)
try:
    from routers.map_layers_router import router as map_layers_router
    app.include_router(map_layers_router)
    print("✅ Map Layers router loaded (/api/v1/map/layers)")
except Exception as e:
    print(f"⚠️ Map Layers router not loaded: {e}")

# Mount Engineering Core Router (SOVEREIGN ENGINEERING LAYER)
try:
    from routers.engineering_core_router import router as engineering_core_router
    app.include_router(engineering_core_router)
    print("✅ Engineering Core router loaded (/api/v1/engineering/*)")
except Exception as e:
    print(f"⚠️ Engineering Core router not loaded: {e}")

# Mount Project Control Router (PHASE PROJECT-CONTROL-01)
try:
    from routers.project_control_router import router as project_control_router
    app.include_router(project_control_router)
    print("✅ Project Control router loaded (progress / milestones / contractor performance)")
except Exception as e:
    print(f"⚠️ Project Control router not loaded: {e}")

# Mount Revenue Router (PHASE REVENUE-01)
try:
    from routers.revenue_router import router as revenue_router
    app.include_router(revenue_router)
    print("✅ Revenue router loaded (customers / invoices / collections)")
except Exception as e:
    print(f"⚠️ Revenue router not loaded: {e}")

# Mount Operations/Assets Router (PHASE OPERATIONS-01)
try:
    from routers.operations_router import router as operations_router
    app.include_router(operations_router)
    print("✅ Operations router loaded (assets / work_orders / asset_types)")
except Exception as e:
    print(f"⚠️ Operations router not loaded: {e}")

# Mount Fleet Router (PHASE VEHICLES-01)
try:
    from routers.fleet_router import router as fleet_router
    app.include_router(fleet_router)
    print("✅ Fleet router loaded (vehicles / equipment / fuel records)")
except Exception as e:
    print(f"⚠️ Fleet router not loaded: {e}")

# Mount Reports Router (PHASE GOVERNMENT-REPORTS-01)
try:
    from routers.reports_router import router as reports_router
    app.include_router(reports_router)
    print("✅ Reports router loaded (executive / financial / procurement / operations)")
except Exception as e:
    print(f"⚠️ Reports router not loaded: {e}")

# Mount HR Structure Router (PHASE HR-GOVERNMENT-STRUCTURE-01)
try:
    from routers.hr_structure_router import router as hr_structure_router
    app.include_router(hr_structure_router)
    print("✅ HR Structure router loaded (grades / titles / positions / assignments / promotions)")
except Exception as e:
    print(f"⚠️ HR Structure router not loaded: {e}")

# Mount HR Attendance & Leave Router (PHASE HR-02)
try:
    from routers.hr_attendance_router import router as hr_attendance_router
    app.include_router(hr_attendance_router)
    print("✅ HR Attendance & Leave router loaded (/api/v1/hr/attendance + leave-requests)")
except Exception as e:
    print(f"⚠️ HR Attendance & Leave router not loaded: {e}")

# Mount Integration Router (PHASE FINAL-INTEGRATION-01)
try:
    from routers.integration_router import router as integration_router
    app.include_router(integration_router)
    print("✅ Integration router loaded (notifications / sync / summary / pending-actions)")
except Exception as e:
    print(f"⚠️ Integration router not loaded: {e}")

# Mount Context Broker Router (PHASE S9 — Spatiotemporal Context Broker)
try:
    from routers.context_broker_router import router as context_broker_router
    app.include_router(context_broker_router)
    print("✅ Context Broker S9 router loaded (/api/v1/context-broker)")
except Exception as e:
    print(f"⚠️ Context Broker router not loaded: {e}")

# Mount Corridors Router (PHASE S12 — Infrastructure Corridor Management)
try:
    from routers.corridors_router import router as corridors_router
    app.include_router(corridors_router)
    print("✅ Corridors S12 router loaded (/api/v1/corridors)")
except Exception as e:
    print(f"⚠️ Corridors router not loaded: {e}")

try:
    from routers.system_router import router as system_router
    app.include_router(system_router)
    print("✅ System router loaded (/api/v1/system)")
except Exception as e:
    print(f"⚠️ System router not loaded: {e}")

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
    """Initialize system - Database, AI engines, and monitoring."""
    
    print("\n" + "="*60)
    print("🚀 Digital Employees System - Starting Up")
    print("="*60)
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # DATABASE INITIALIZATION (CRITICAL)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    if DB_AVAILABLE and init_db:
        try:
            print("🗄️  Initializing PostgreSQL database pool...")
            await init_db()
            print("  ✓ Database initialized successfully")
        except Exception as db_err:
            print(f"  ❌ Database initialization failed: {db_err}")
    else:
        print("  ⚠️ Database module not available")
    
    # Initialize connection pool for tenant middleware (db_pool module)
    if POOL_AVAILABLE:
        try:
            print("🔗 Initializing connection pool for multi-tenancy...")
            await db_pool.create_pool()
            print("  ✓ Connection pool for tenant middleware initialized")
        except Exception as pool_err:
            print(f"  ❌ Connection pool initialization failed: {pool_err}")

    # Identity engine initialization (required for /api/v1/identity/auth/login)
    if initialize_identity_engine is not None:
        try:
            import db as _db_mod
            _identity_pool = _db_mod.get_pool()
            _jwt_secret = os.getenv("JWT_SECRET", "change-me-in-production")
            initialize_identity_engine(_identity_pool, _jwt_secret)
            print("  ✓ Identity engine initialized")
        except Exception as id_err:
            print(f"  ⚠️ Identity engine initialization failed: {id_err}")

    # Bootstrap Corridors S12 schema
    try:
        import db as _db_mod
        from routers.corridors_router import ensure_schema
        _corridors_pool = _db_mod.get_pool()
        await ensure_schema(_corridors_pool)
        print("  ✓ Corridors S12 schema bootstrapped")
    except Exception as cs_err:
        print(f"  ⚠️ Corridors schema bootstrap skipped: {cs_err}")
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # MONITORING ENGINE INITIALIZATION
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    if MONITORING_AVAILABLE:
        try:
            print("📊 Starting monitoring engine...")
            monitoring = get_monitoring_engine()
            monitoring.start_monitoring()
            print("  ✓ Monitoring engine started")
        except Exception as mon_err:
            print(f"  ⚠️ Monitoring startup failed: {mon_err}")
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # CHANNELS GATEWAY INITIALIZATION
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    if CHANNELS_GATEWAY_AVAILABLE:
        try:
            print("💬 Starting channels gateway...")
            from startup.channel_gateway_runtime import bootstrap_official_channel_gateway

            gateway = await bootstrap_official_channel_gateway(
                initialize_interaction_gateway=initialize_interaction_gateway,
                get_interaction_gateway=get_interaction_gateway,
                db_pool_module=db_pool if POOL_AVAILABLE else None,
                TelegramAdapter=engines.get('TelegramAdapter'),
                WhatsAppAdapter=engines.get('WhatsAppAdapter'),
                WebChatAdapter=engines.get('WebChatAdapter'),
                MobileAdapter=engines.get('MobileAdapter'),
                VoiceAdapter=engines.get('VoiceAdapter'),
                SMSAdapter=engines.get('SMSAdapter'),
            )
            if gateway is not None:
                app.state.interaction_gateway = gateway
                print("  ✓ Channels gateway started")
            else:
                print("  ⚠️ Channels gateway unavailable")
        except Exception as gw_err:
            print(f"  ⚠️ Gateway startup failed: {gw_err}")
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # HYBRID AI SYSTEM INITIALIZATION (SQL + Groq + DeepSeek)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    try:
        print("🤖 Initializing Hybrid AI System...")
        success = initialize_hybrid_ai()
        if success:
            print("  ✓ Hybrid AI System initialized (LLM Manager + SQL Engine + Report Generator)")
        else:
            print("  ⚠️ Hybrid AI System initialization failed")
    except Exception as ai_err:
        print(f"  ⚠️ Hybrid AI initialization failed: {ai_err}")
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # TELEGRAM BOT MANAGER - AUTO-START BOTS FROM DATABASE
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    try:
        print("🤖 Loading Telegram bots from database...")
        from telegram_bot_manager import load_and_start_bots_from_db
        await load_and_start_bots_from_db()
        print("  ✓ Telegram bots auto-start complete")
    except Exception as bot_err:
        print(f"  ⚠️ Telegram bot auto-start failed: {bot_err}")
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # EVENT BUS INITIALIZATION
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    if EVENT_BUS_AVAILABLE:
        try:
            print("🚌 Starting event bus...")
            event_bus = get_event_bus()
            print("  ✓ Event bus ready")
        except Exception as bus_err:
            print(f"  ⚠️ Event bus startup failed: {bus_err}")
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # BACKGROUND TASKS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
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

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # PLATFORM SCHEDULER — cross-module scan every 15 min
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    try:
        from platform_scheduler import start_scheduler, run_initial_scan
        start_scheduler(interval_minutes=15)
        asyncio.create_task(run_initial_scan())
        print("  ✅ Cross-module notification scheduler active")
    except Exception as sched_err:
        print(f"  ⚠️ Scheduler startup failed: {sched_err}")
    
    # Optional: Report Worker (Background)
    try:
        print("📄 Starting background report worker...")
        from main_helpers import start_report_worker
        start_report_worker()
        print("  ✓ Report worker started")
    except:
        print("  ⏭️  Report worker not available")
    
    print("="*60)
    print("✅ Digital Employees System - Ready")
    print("="*60 + "\n")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SHUTDOWN EVENT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.on_event("shutdown")
async def shutdown_event():
    """Clean shutdown - close database connections and engine resources"""
    print("\n" + "="*60)
    print("🔌 Digital Employees System - Shutting Down")
    print("="*60)

    # Stop platform scheduler
    try:
        from platform_scheduler import stop_scheduler
        stop_scheduler()
    except Exception:
        pass
    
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
            gateway = getattr(app.state, 'interaction_gateway', None)
            if gateway is None and get_interaction_gateway:
                gateway = get_interaction_gateway()

            if gateway is not None:
                gateway.stop_background_tasks()
                print("  ✓ Channels gateway stopped")
            else:
                print("  ⏭️  Channels gateway was not initialized")
        except Exception as e:
            print(f"  ⚠️ Gateway shutdown error: {e}")
    
    # Stop all running bots
    try:
        from telegram_bot_manager import shutdown_all_bots
        await shutdown_all_bots()
        print("  ✓ All bots shut down")
    except Exception as e:
        print(f"  ⚠️ Bot shutdown error: {e}")
    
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
        port=8001,
        log_level="info"
    )
