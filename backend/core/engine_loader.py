"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
ENGINE LOADER - Dynamic Engine Import System
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose:
    Dynamically imports and loads all Digital Employees engines, replacing
    200+ lines of repetitive try-except blocks with a clean registry pattern.

Architecture:
    - ENGINE_REGISTRY: Central registry of all engines
    - load_engines(): Dynamically imports all engines
    - get_engine_functions(): Returns loaded engine functions
    - get_engine_flags(): Returns availability flags

Usage:
    from core import load_engines, get_engine_flags
    
    engines, flags = load_engines()
    EVENT_BUS_AVAILABLE = flags['EVENT_BUS_AVAILABLE']
    initialize_event_bus = engines.get('initialize_event_bus')

Created: 2025-01-XX (Bootstrap Refactoring Phase)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import logging

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENGINE REGISTRY
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

ENGINE_REGISTRY = [
    {
        'name': 'Event Bus',
        'module': 'event_bus',
        'functions': ['initialize_event_bus', 'get_event_bus'],
        'flag': 'EVENT_BUS_AVAILABLE',
        'phase': 'core'
    },
    {
        'name': 'Event Listeners',
        'module': 'event_listeners',
        'functions': ['register_all_listeners'],
        'flag': None,  # Uses EVENT_BUS_AVAILABLE flag
        'phase': 'core'
    },
    {
        'name': 'Monitoring Engine',
        'module': 'monitoring_engine',
        'functions': ['initialize_monitoring_engine', 'get_monitoring_engine'],
        'flag': 'MONITORING_AVAILABLE',
        'phase': 'core'
    },
    {
        'name': 'Multi-Channel Gateway',
        'module': 'interaction_gateway',
        'functions': ['initialize_interaction_gateway', 'get_interaction_gateway'],
        'flag': 'CHANNELS_GATEWAY_AVAILABLE',
        'phase': 'core'
    },
    {
        'name': 'Gateway Adapters',
        'module': 'adapters',
        'functions': ['TelegramAdapter', 'WhatsAppAdapter', 'WebChatAdapter', 
                     'MobileAdapter', 'VoiceAdapter', 'SMSAdapter'],
        'flag': None,  # Uses CHANNELS_GATEWAY_AVAILABLE flag
        'phase': 'core'
    },
    {
        'name': 'Identity Engine',
        'module': 'identity_engine',
        'functions': ['initialize_identity_engine', 'get_identity_engine'],
        'flag': 'IDENTITY_ENGINE_AVAILABLE',
        'phase': 10
    },
    {
        'name': 'Identity Middleware',
        'module': 'identity_middleware',
        'functions': ['setup_identity_middleware'],
        'flag': None,  # Uses IDENTITY_ENGINE_AVAILABLE flag
        'phase': 10
    },
    {
        'name': 'Knowledge Engine',
        'module': 'knowledge_memory_engine',
        'functions': ['initialize_knowledge_engine', 'get_knowledge_engine'],
        'flag': 'KNOWLEDGE_ENGINE_AVAILABLE',
        'phase': 11
    },
    {
        'name': 'Workflow Engine',
        'module': 'workflow_engine',
        'functions': ['initialize_workflow_engine', 'get_workflow_engine'],
        'flag': 'WORKFLOW_ENGINE_AVAILABLE',
        'phase': 12
    },
    {
        'name': 'Digital Twin Engine',
        'module': 'digital_twin_engine',
        'functions': ['initialize_digital_twin_engine', 'get_digital_twin_engine'],
        'flag': 'DIGITAL_TWIN_ENGINE_AVAILABLE',
        'phase': 13
    },
    {
        'name': 'Executive Command Center',
        'module': 'executive_command_center',
        'functions': ['initialize_executive_command_center', 'get_executive_command_center'],
        'flag': 'EXECUTIVE_COMMAND_CENTER_AVAILABLE',
        'phase': 14
    },
    {
        'name': 'Resilience Engine',
        'module': 'resilience_engine',
        'functions': ['initialize_resilience_engine', 'get_resilience_engine'],
        'flag': 'RESILIENCE_ENGINE_AVAILABLE',
        'phase': 15
    },
    {
        'name': 'Tenant Configuration Engine',
        'module': 'tenant_configuration_engine',
        'functions': ['initialize_tenant_configuration_engine', 'get_tenant_configuration_engine'],
        'flag': 'TENANT_CONFIG_AVAILABLE',
        'phase': 15
    },
    {
        'name': 'Subscription Engine',
        'module': 'subscription_engine',
        'functions': ['initialize_subscription_engine', 'get_subscription_engine'],
        'flag': 'SUBSCRIPTION_ENGINE_AVAILABLE',
        'phase': 16
    },
    {
        'name': 'Data Lake Engine',
        'module': 'data_lake_engine',
        'functions': ['initialize_data_lake_engine', 'get_data_lake_engine'],
        'flag': 'DATA_LAKE_ENGINE_AVAILABLE',
        'phase': 17
    },
    {
        'name': 'IoT Sensor Engine',
        'module': 'iot_sensor_engine',
        'functions': ['initialize_iot_sensor_engine', 'get_iot_sensor_engine'],
        'flag': 'IOT_SENSOR_ENGINE_AVAILABLE',
        'phase': 18
    },
    {
        'name': 'Strategic Advisor Engine',
        'module': 'strategic_advisor_engine',
        'functions': ['initialize_strategic_advisor_engine', 'get_strategic_advisor_engine'],
        'flag': 'STRATEGIC_ADVISOR_ENGINE_AVAILABLE',
        'phase': 19
    },
    {
        'name': 'Scenario Simulation Engine',
        'module': 'scenario_simulation_engine',
        'functions': ['initialize_scenario_simulation_engine', 'get_scenario_simulation_engine'],
        'flag': 'SCENARIO_SIMULATION_ENGINE_AVAILABLE',
        'phase': 20
    },
    {
        'name': 'Backup & Recovery Engine',
        'module': 'backup_recovery_engine',
        'functions': ['initialize_backup_recovery_engine', 'get_backup_recovery_engine'],
        'flag': 'BACKUP_RECOVERY_ENGINE_AVAILABLE',
        'phase': 21
    },
    {
        'name': 'Blockchain Integrity Engine',
        'module': 'blockchain_integrity_engine',
        'functions': ['initialize_blockchain_integrity_engine', 'get_blockchain_integrity_engine'],
        'flag': 'BLOCKCHAIN_INTEGRITY_ENGINE_AVAILABLE',
        'phase': 22
    },
    {
        'name': 'Security Intelligence Engine',
        'module': 'security_intelligence_engine',
        'functions': ['initialize_security_intelligence_engine', 'get_security_intelligence_engine'],
        'flag': 'SECURITY_INTELLIGENCE_ENGINE_AVAILABLE',
        'phase': 23
    },
    {
        'name': 'Disaster Recovery Engine',
        'module': 'disaster_recovery_engine',
        'functions': ['initialize_disaster_recovery_engine', 'get_disaster_recovery_engine'],
        'flag': 'DISASTER_RECOVERY_ENGINE_AVAILABLE',
        'phase': 24
    },
    {
        'name': 'Executive Reporting Engine',
        'module': 'executive_reporting_engine',
        'functions': ['initialize_executive_reporting_engine', 'get_executive_reporting_engine'],
        'flag': 'EXECUTIVE_REPORTING_ENGINE_AVAILABLE',
        'phase': 25
    },
    {
        'name': 'Platform Update Engine',
        'module': 'platform_update_engine',
        'functions': ['initialize_platform_update_engine', 'get_platform_update_engine'],
        'flag': 'PLATFORM_UPDATE_ENGINE_AVAILABLE',
        'phase': 26
    },
    {
        'name': 'AI Decision Intelligence Engine',
        'module': 'ai_decision_engine',
        'functions': ['initialize_ai_decision_engine', 'get_ai_decision_engine'],
        'flag': 'AI_DECISION_ENGINE_AVAILABLE',
        'phase': 27
    },
    {
        'name': 'Distributed Storage Engine',
        'module': 'distributed_storage_engine',
        'functions': ['initialize_distributed_storage_engine', 'get_distributed_storage_engine'],
        'flag': 'DISTRIBUTED_STORAGE_ENGINE_AVAILABLE',
        'phase': 28
    },
    {
        'name': 'Autonomous Operations Engine',
        'module': 'autonomous_operations_engine',
        'functions': ['initialize_autonomous_operations_engine', 'get_autonomous_operations_engine'],
        'flag': 'AUTONOMOUS_OPERATIONS_ENGINE_AVAILABLE',
        'phase': 29
    },
    {
        'name': 'Platform Health Intelligence Engine',
        'module': 'platform_health_engine',
        'functions': ['initialize_platform_health_engine', 'get_platform_health_engine'],
        'flag': 'PLATFORM_HEALTH_ENGINE_AVAILABLE',
        'phase': 30
    },
    {
        'name': 'Smart Deployment and Scaling Engine',
        'module': 'deployment_scaling_engine',
        'functions': ['initialize_deployment_scaling_engine', 'get_deployment_scaling_engine'],
        'flag': 'DEPLOYMENT_SCALING_ENGINE_AVAILABLE',
        'phase': 31
    },
    {
        'name': 'Strategic Simulation and Policy Engine',
        'module': 'strategic_simulation_engine',
        'functions': ['initialize_strategic_simulation_engine', 'get_strategic_simulation_engine'],
        'flag': 'STRATEGIC_SIMULATION_ENGINE_AVAILABLE',
        'phase': 32
    },
    {
        'name': 'City Economy Intelligence Engine',
        'module': 'city_economy_engine',
        'functions': ['initialize_city_economy_engine', 'get_city_economy_engine'],
        'flag': 'CITY_ECONOMY_ENGINE_AVAILABLE',
        'phase': 33
    },
    {
        'name': 'Anti-Corruption Analytics Engine',
        'module': 'anti_corruption_engine',
        'functions': ['initialize_anti_corruption_engine', 'get_anti_corruption_engine'],
        'flag': 'ANTI_CORRUPTION_ENGINE_AVAILABLE',
        'phase': 34
    },
    {
        'name': 'Advanced Digital Twin Simulation Engine',
        'module': 'advanced_digital_twin_engine',
        'functions': ['initialize_advanced_digital_twin_engine', 'get_advanced_digital_twin_engine'],
        'flag': 'ADVANCED_TWIN_ENGINE_AVAILABLE',
        'phase': 35
    }
]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DYNAMIC ENGINE LOADER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def load_engines():
    """
    Dynamically load all registered engines.
    
    Returns:
        tuple: (engines_dict, flags_dict)
            - engines_dict: {function_name: function_object}
            - flags_dict: {flag_name: availability_bool}
    
    Example:
        engines, flags = load_engines()
        
        # Access engine functions
        if engines.get('initialize_event_bus'):
            await engines['initialize_event_bus'](db_pool)
        
        # Access availability flags
        if flags['EVENT_BUS_AVAILABLE']:
            print("Event Bus is available")
    """
    engines = {}
    flags = {}
    
    print("\n" + "="*60)
    print("🔌 LOADING DIGITAL EMPLOYEES ENGINES")
    print("="*60)
    
    # Track loaded engines by flag
    loaded_flags = {}
    
    for engine_def in ENGINE_REGISTRY:
        engine_name = engine_def['name']
        module_name = engine_def['module']
        functions = engine_def['functions']
        flag_name = engine_def['flag']
        
        # Check if this engine depends on parent flag
        if flag_name is None:
            # Find parent flag (e.g., adapters depend on gateway)
            parent_loaded = True  # Assume true if no dependency
            if 'Adapters' in engine_name or 'Listeners' in engine_name or 'Middleware' in engine_name:
                # These depend on their parent engines
                parent_flag = None
                if 'Adapters' in engine_name:
                    parent_flag = 'CHANNELS_GATEWAY_AVAILABLE'
                elif 'Listeners' in engine_name:
                    parent_flag = 'EVENT_BUS_AVAILABLE'
                elif 'Identity Middleware' in engine_name:
                    parent_flag = 'IDENTITY_ENGINE_AVAILABLE'
                
                if parent_flag and not loaded_flags.get(parent_flag, False):
                    print(f"  ⏭️  {engine_name} - skipped (parent not available)")
                    continue
        
        # Try to import engine
        try:
            module = __import__(module_name, fromlist=functions)
            
            # Load all functions from module
            for func_name in functions:
                if hasattr(module, func_name):
                    engines[func_name] = getattr(module, func_name)
                else:
                    logger.warning(f"Function {func_name} not found in {module_name}")
            
            # Set availability flag
            if flag_name:
                flags[flag_name] = True
                loaded_flags[flag_name] = True
                print(f"  ✅ {engine_name} loaded")
            else:
                print(f"  ✅ {engine_name} loaded")
        
        except Exception as e:
            # Engine not available
            if flag_name:
                flags[flag_name] = False
                loaded_flags[flag_name] = False
                print(f"  ⚠️  {engine_name} not available: {e}")
            else:
                print(f"  ⚠️  {engine_name} not available: {e}")
            
            # Set functions to None
            for func_name in functions:
                engines[func_name] = None
    
    # Set future engine flags to False
    future_flags = {
        'ONTOLOGY_ENGINE_AVAILABLE': False,
        'FORECASTING_ENGINE_AVAILABLE': False,
        'EARLY_WARNING_ENGINE_AVAILABLE': False,
        'SPATIAL_CONFLICT_ENGINE_AVAILABLE': False,
        'GOVERNMENT_OPERATIONS_ENGINE_AVAILABLE': False,
        'NATIONAL_INFRASTRUCTURE_ENGINE_AVAILABLE': False,
    }
    flags.update(future_flags)
    
    print("="*60)
    print(f"✅ Engine loading complete: {sum(1 for v in flags.values() if v)}/{len([f for f in flags if not f.startswith('ONTOLOGY')])} engines available")
    print("="*60 + "\n")
    
    return engines, flags


def get_engine_info():
    """
    Get information about registered engines.
    
    Returns:
        dict: Engine registry information
    """
    return {
        'total_engines': len(ENGINE_REGISTRY),
        'engines': [
            {
                'name': e['name'],
                'module': e['module'],
                'phase': e['phase'],
                'functions': len(e['functions'])
            }
            for e in ENGINE_REGISTRY
        ]
    }
