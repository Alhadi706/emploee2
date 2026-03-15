"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STARTUP DEPENDENCIES BUILDER
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose:
    Builds the startup dependencies dictionary for system initialization.
    Extracts the ~80 line dependency mapping from main.py.

Architecture:
    - build_startup_dependencies(): Constructs dependencies dict
    - Takes engine functions and flags from engine_loader
    - Returns complete dependencies for initialize_system()

Usage:
    from startup import build_startup_dependencies
    from core import load_engines
    
    engines, flags = load_engines()
    startup_deps = build_startup_dependencies(
        db_pool=db_pool,
        init_db=init_db,
        engines=engines,
        flags=flags
    )
    await initialize_system(app, **startup_deps)

Created: 2025-01-XX (Bootstrap Refactoring Phase)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""


def build_startup_dependencies(db_pool=None, init_db=None, engines=None, flags=None):
    """
    Build startup dependencies dictionary for system initialization.
    
    Args:
        db_pool: Database connection pool instance
        init_db: Database initialization function
        engines (dict): Engine functions from load_engines()
        flags (dict): Engine availability flags from load_engines()
    
    Returns:
        dict: Complete startup dependencies ready for initialize_system()
    
    Example:
        engines, flags = load_engines()
        deps = build_startup_dependencies(
            db_pool=db_pool,
            init_db=init_db,
            engines=engines,
            flags=flags
        )
        await initialize_system(app, **deps)
    """
    engines = engines or {}
    flags = flags or {}
    
    # Build comprehensive dependencies dictionary
    dependencies = {
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # DATABASE DEPENDENCIES
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        'db_pool': db_pool,
        'init_db': init_db,
        'DB_AVAILABLE': init_db is not None,
        'POOL_AVAILABLE': db_pool is not None,
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # EVENT BUS (Event-Driven Architecture)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        'EVENT_BUS_AVAILABLE': flags.get('EVENT_BUS_AVAILABLE', False),
        'initialize_event_bus': engines.get('initialize_event_bus'),
        'register_all_listeners': engines.get('register_all_listeners'),
        'get_event_bus': engines.get('get_event_bus'),
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # MONITORING (Observability System)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        'MONITORING_AVAILABLE': flags.get('MONITORING_AVAILABLE', False),
        'initialize_monitoring_engine': engines.get('initialize_monitoring_engine'),
        'get_monitoring_engine': engines.get('get_monitoring_engine'),
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # IDENTITY ENGINE (Authentication & Authorization)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        'IDENTITY_ENGINE_AVAILABLE': flags.get('IDENTITY_ENGINE_AVAILABLE', False),
        'initialize_identity_engine': engines.get('initialize_identity_engine'),
        'setup_identity_middleware': engines.get('setup_identity_middleware'),
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # KNOWLEDGE ENGINE (Memory & Learning)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        'KNOWLEDGE_ENGINE_AVAILABLE': flags.get('KNOWLEDGE_ENGINE_AVAILABLE', False),
        'initialize_knowledge_engine': engines.get('initialize_knowledge_engine'),
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # WORKFLOW ENGINE (Process Automation)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        'WORKFLOW_ENGINE_AVAILABLE': flags.get('WORKFLOW_ENGINE_AVAILABLE', False),
        'initialize_workflow_engine': engines.get('initialize_workflow_engine'),
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # DIGITAL TWIN ENGINE (Physical Asset Simulation)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        'DIGITAL_TWIN_ENGINE_AVAILABLE': flags.get('DIGITAL_TWIN_ENGINE_AVAILABLE', False),
        'initialize_digital_twin_engine': engines.get('initialize_digital_twin_engine'),
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # EXECUTIVE COMMAND CENTER (Leadership Dashboard)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        'EXECUTIVE_COMMAND_CENTER_AVAILABLE': flags.get('EXECUTIVE_COMMAND_CENTER_AVAILABLE', False),
        'initialize_executive_command_center': engines.get('initialize_executive_command_center'),
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # RESILIENCE ENGINE (System Fault Tolerance)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        'RESILIENCE_ENGINE_AVAILABLE': flags.get('RESILIENCE_ENGINE_AVAILABLE', False),
        'initialize_resilience_engine': engines.get('initialize_resilience_engine'),
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # TENANT CONFIGURATION ENGINE (Multi-Tenancy)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        'TENANT_CONFIG_AVAILABLE': flags.get('TENANT_CONFIG_AVAILABLE', False),
        'initialize_tenant_configuration_engine': engines.get('initialize_tenant_configuration_engine'),
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # SUBSCRIPTION ENGINE (Licensing & Billing)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        'SUBSCRIPTION_ENGINE_AVAILABLE': flags.get('SUBSCRIPTION_ENGINE_AVAILABLE', False),
        'initialize_subscription_engine': engines.get('initialize_subscription_engine'),
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # DATA LAKE ENGINE (Advanced Analytics - Phase 17)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        'DATA_LAKE_ENGINE_AVAILABLE': flags.get('DATA_LAKE_ENGINE_AVAILABLE', False),
        'initialize_data_lake_engine': engines.get('initialize_data_lake_engine'),
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # IOT SENSOR ENGINE (Smart Device Integration - Phase 18)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        'IOT_SENSOR_ENGINE_AVAILABLE': flags.get('IOT_SENSOR_ENGINE_AVAILABLE', False),
        'initialize_iot_sensor_engine': engines.get('initialize_iot_sensor_engine'),
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # STRATEGIC ADVISOR ENGINE (AI Strategic Recommendations - Phase 19)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        'STRATEGIC_ADVISOR_ENGINE_AVAILABLE': flags.get('STRATEGIC_ADVISOR_ENGINE_AVAILABLE', False),
        'initialize_strategic_advisor_engine': engines.get('initialize_strategic_advisor_engine'),
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # MULTI-CHANNEL GATEWAY (Omnichannel Communication)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        'CHANNELS_GATEWAY_AVAILABLE': flags.get('CHANNELS_GATEWAY_AVAILABLE', False),
        'initialize_interaction_gateway': engines.get('initialize_interaction_gateway'),
        'TelegramAdapter': engines.get('TelegramAdapter'),
        'WhatsAppAdapter': engines.get('WhatsAppAdapter'),
        'WebChatAdapter': engines.get('WebChatAdapter'),
        'MobileAdapter': engines.get('MobileAdapter'),
        'VoiceAdapter': engines.get('VoiceAdapter'),
        'SMSAdapter': engines.get('SMSAdapter'),
    }
    
    return dependencies


def get_dependencies_info(dependencies):
    """
    Get summary information about startup dependencies.
    
    Args:
        dependencies (dict): Dependencies dictionary
    
    Returns:
        dict: Summary information
    """
    available_engines = sum(1 for k, v in dependencies.items() 
                           if k.endswith('_AVAILABLE') and v is True)
    
    total_engines = sum(1 for k in dependencies.keys() 
                       if k.endswith('_AVAILABLE'))
    
    return {
        'total_dependencies': len(dependencies),
        'available_engines': available_engines,
        'total_engines': total_engines,
        'availability_rate': f"{(available_engines/total_engines)*100:.1f}%"
    }
