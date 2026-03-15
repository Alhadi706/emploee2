"""
System Startup Orchestrator

Master orchestrator that coordinates all startup modules in the correct sequence.
"""

import asyncio
from .database_startup import initialize_database
from .event_bus_startup import initialize_event_system
from .monitoring_startup import initialize_monitoring_system
from .engines_startup import initialize_engines
from .integrations_startup import initialize_integrations


async def initialize_system(app, **dependencies):
    """
    Master orchestrator for system initialization.
    
    Coordinates all startup modules in the correct sequence:
    1. Database (connection pool & schema)
    2. Event Bus (event-driven architecture)
    3. Monitoring (observability & metrics)
    4. Engines (all platform engines)
    5. Integrations (cross-engine connections)
    
    Args:
        app: FastAPI application instance
        **dependencies: All module dependencies and availability flags
    
    Returns:
        dict: Initialization results and engine instances
    """
    print("\n" + "━"*70)
    print("🚀 DIGITAL EMPLOYEES SYSTEM - STARTUP ORCHESTRATION")
    print("━"*70)
    print("Starting modular initialization sequence...")
    print("━"*70 + "\n")
    
    startup_results = {
        'database': None,
        'event_bus': None,
        'monitoring': None,
        'engines': {},
        'integrations': None
    }
    
    # 1. Database Initialization
    try:
        startup_results['database'] = await initialize_database(
            app,
            db_pool=dependencies.get('db_pool'),
            init_db=dependencies.get('init_db'),
            DB_AVAILABLE=dependencies.get('DB_AVAILABLE', False),
            POOL_AVAILABLE=dependencies.get('POOL_AVAILABLE', False)
        )
    except Exception as e:
        print(f"⚠️ Database initialization failed: {e}")
    
    # 2. Event Bus Initialization
    try:
        startup_results['event_bus'] = await initialize_event_system(
            app,
            db_pool=dependencies.get('db_pool'),
            EVENT_BUS_AVAILABLE=dependencies.get('EVENT_BUS_AVAILABLE', False),
            POOL_AVAILABLE=dependencies.get('POOL_AVAILABLE', False),
            initialize_event_bus=dependencies.get('initialize_event_bus'),
            register_all_listeners=dependencies.get('register_all_listeners'),
            get_event_bus=dependencies.get('get_event_bus')
        )
    except Exception as e:
        print(f"⚠️ Event bus initialization failed: {e}")
    
    # 3. Monitoring System Initialization
    try:
        startup_results['monitoring'] = await initialize_monitoring_system(
            app,
            db_pool=dependencies.get('db_pool'),
            MONITORING_AVAILABLE=dependencies.get('MONITORING_AVAILABLE', False),
            POOL_AVAILABLE=dependencies.get('POOL_AVAILABLE', False),
            initialize_monitoring_engine=dependencies.get('initialize_monitoring_engine'),
            get_monitoring_engine=dependencies.get('get_monitoring_engine')
        )
    except Exception as e:
        print(f"⚠️ Monitoring system initialization failed: {e}")
    
    # 4. Platform Engines Initialization
    try:
        # Pass event_bus and monitoring to engines
        engine_dependencies = {
            **dependencies,
            'event_bus': startup_results['event_bus'],
            'monitoring': startup_results['monitoring']
        }
        
        startup_results['engines'] = await initialize_engines(
            app,
            db_pool=dependencies.get('db_pool'),
            POOL_AVAILABLE=dependencies.get('POOL_AVAILABLE', False),
            **engine_dependencies
        )
    except Exception as e:
        print(f"⚠️ Engines initialization failed: {e}")
    
    # 5. Cross-Engine Integrations
    try:
        startup_results['integrations'] = await initialize_integrations(
            app,
            engines=startup_results['engines']
        )
    except Exception as e:
        print(f"⚠️ Integrations initialization failed: {e}")
    
    # Startup Summary
    _print_startup_summary(startup_results)
    
    return startup_results


def _print_startup_summary(results):
    """Print comprehensive startup summary"""
    print("\n" + "━"*70)
    print("📊 STARTUP SUMMARY")
    print("━"*70)
    
    # Database Status
    db_status = results['database']
    if db_status:
        print(f"🗄️  Database:")
        print(f"   Pool: {'✅' if db_status.get('pool_created') else '❌'}")
        print(f"   Schema: {'✅' if db_status.get('schema_initialized') else '❌'}")
        if db_status.get('pool_stats'):
            stats = db_status['pool_stats']
            print(f"   Connections: {stats.get('min_size', 0)}-{stats.get('max_size', 0)}")
    else:
        print("🗄️  Database: ❌ Not initialized")
    
    # Event Bus Status
    print(f"\n🔄 Event Bus: {'✅ Active' if results['event_bus'] else '❌ Disabled'}")
    
    # Monitoring Status
    print(f"📊 Monitoring: {'✅ Active' if results['monitoring'] else '❌ Disabled'}")
    
    # Engines Status
    engines = results['engines']
    total_engines = 10  # Total possible engines
    active_engines = len([e for e in engines.values() if e is not None])
    
    print(f"\n🚀 Platform Engines: {active_engines}/{total_engines} Active")
    
    engine_status_map = {
        'identity': '🔐 Identity & Role Engine',
        'knowledge': '🧠 Knowledge & Learning Engine',
        'workflow': '📋 Workflow Automation Engine',
        'digital_twin': '🏙️  Digital Twin Engine',
        'executive': '📊 Executive Command Center',
        'resilience': '🛡️  Resilience Engine',
        'tenant_config': '🏢 Tenant Configuration Engine',
        'subscription': '💳 Subscription & Licensing Engine',
        'data_lake': '📊 Data Lake & Analytics Engine',
        'iot_sensor': '📡 IoT & Sensor Integration Engine'
    }
    
    for key, label in engine_status_map.items():
        status = '✅' if engines.get(key) else '❌'
        print(f"   {status} {label}")
    
    # Integrations Status
    integrations = results['integrations']
    if integrations:
        count = integrations.get('integrations_completed', 0)
        print(f"\n🔗 Cross-Engine Integrations: {count} completed")
    
    print("\n" + "━"*70)
    print("✅ SYSTEM READY - All Startup Modules Completed")
    print(f"   {active_engines} engines active and operational")
    print("━"*70 + "\n")
