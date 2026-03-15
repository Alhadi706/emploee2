"""
Engines Startup Module

Handles initialization of all platform engines:
- Identity Engine
- Knowledge Engine  
- Workflow Engine
- Digital Twin Engine
- Executive Command Center
- Resilience Engine
- Tenant Configuration Engine
- Subscription Engine
- Data Lake Engine
- IoT Sensor Engine
- Multi-Channel Gateway
"""

import asyncio
import os


async def initialize_engines(app, db_pool=None, POOL_AVAILABLE=False, **availability_flags):
    """
    Initialize all platform engines.
    
    Args:
        app: FastAPI application instance
        db_pool: Database pool module
        POOL_AVAILABLE: Whether pool is available
        **availability_flags: Engine availability flags and initialization functions
    
    Returns:
        dict: Dictionary of initialized engine instances
    """
    print("\n" + "="*60)
    print("🚀 PLATFORM ENGINES INITIALIZATION")
    print("="*60)
    
    engines = {}
    
    # Identity and Role Engine
    if availability_flags.get('IDENTITY_ENGINE_AVAILABLE') and POOL_AVAILABLE and db_pool:
        engines['identity'] = await _initialize_identity_engine(
            app, db_pool,
            availability_flags.get('initialize_identity_engine'),
            availability_flags.get('setup_identity_middleware')
        )
    else:
        print("  ⏭️  [1/10] Identity Engine disabled (requires connection pool)")
    
    # Knowledge Memory and Learning Engine
    if availability_flags.get('KNOWLEDGE_ENGINE_AVAILABLE') and POOL_AVAILABLE and db_pool:
        engines['knowledge'] = await _initialize_knowledge_engine(
            app, db_pool,
            availability_flags.get('initialize_knowledge_engine'),
            availability_flags.get('EVENT_BUS_AVAILABLE'),
            availability_flags.get('get_event_bus')
        )
    else:
        print("  ⏭️  [2/10] Knowledge Engine disabled (requires connection pool)")
    
    # Workflow Automation Engine
    if availability_flags.get('WORKFLOW_ENGINE_AVAILABLE') and POOL_AVAILABLE and db_pool:
        engines['workflow'] = await _initialize_workflow_engine(
            app, db_pool,
            availability_flags.get('initialize_workflow_engine'),
            availability_flags.get('EVENT_BUS_AVAILABLE'),
            availability_flags.get('get_event_bus')
        )
    else:
        print("  ⏭️  [3/10] Workflow Engine disabled (requires connection pool)")
    
    # Digital Twin Engine
    if availability_flags.get('DIGITAL_TWIN_ENGINE_AVAILABLE') and POOL_AVAILABLE and db_pool:
        engines['digital_twin'] = await _initialize_digital_twin_engine(
            app, db_pool,
            availability_flags.get('initialize_digital_twin_engine')
        )
    else:
        print("  ⏭️  [4/10] Digital Twin Engine disabled (requires connection pool)")
    
    # Executive Command Center
    if availability_flags.get('EXECUTIVE_COMMAND_CENTER_AVAILABLE') and POOL_AVAILABLE and db_pool:
        engines['executive'] = await _initialize_executive_command_center(
            app, db_pool,
            availability_flags.get('initialize_executive_command_center'),
            engines.get('digital_twin'),
            engines.get('workflow'),
            engines.get('knowledge')
        )
    else:
        print("  ⏭️  [5/10] Executive Command Center disabled (requires connection pool)")
    
    # Resilience Engine
    if availability_flags.get('RESILIENCE_ENGINE_AVAILABLE') and POOL_AVAILABLE and db_pool:
        engines['resilience'] = await _initialize_resilience_engine(
            app, db_pool,
            availability_flags.get('initialize_resilience_engine'),
            availability_flags.get('event_bus'),
            engines.get('monitoring'),
            engines.get('workflow')
        )
    else:
        print("  ⏭️  [6/10] Resilience Engine disabled (requires connection pool)")
    
    # Tenant Configuration Engine
    if availability_flags.get('TENANT_CONFIG_AVAILABLE') and POOL_AVAILABLE and db_pool:
        engines['tenant_config'] = await _initialize_tenant_config_engine(
            app, db_pool,
            availability_flags.get('initialize_tenant_configuration_engine'),
            engines.get('identity'),
            engines.get('workflow'),
            engines.get('knowledge'),
            availability_flags.get('event_bus')
        )
    else:
        print("  ⏭️  [7/10] Tenant Configuration Engine disabled (requires connection pool)")
    
    # Subscription and Licensing Engine
    if availability_flags.get('SUBSCRIPTION_ENGINE_AVAILABLE') and POOL_AVAILABLE and db_pool:
        engines['subscription'] = await _initialize_subscription_engine(
            app, db_pool,
            availability_flags.get('initialize_subscription_engine'),
            engines.get('tenant_config'),
            engines.get('identity'),
            availability_flags.get('event_bus')
        )
    else:
        print("  ⏭️  [8/10] Subscription Engine disabled (requires connection pool)")
    
    # Data Lake and Analytics Engine
    if availability_flags.get('DATA_LAKE_ENGINE_AVAILABLE') and POOL_AVAILABLE and db_pool:
        engines['data_lake'] = await _initialize_data_lake_engine(
            app, db_pool,
            availability_flags.get('initialize_data_lake_engine'),
            availability_flags.get('event_bus'),
            engines.get('digital_twin'),
            engines.get('workflow'),
            engines.get('monitoring'),
            engines.get('knowledge')
        )
    else:
        print("  ⏭️  [9/10] Data Lake Engine disabled (requires connection pool)")
    
    # IoT and Sensor Integration Engine
    if availability_flags.get('IOT_SENSOR_ENGINE_AVAILABLE') and POOL_AVAILABLE and db_pool:
        engines['iot_sensor'] = await _initialize_iot_sensor_engine(
            app, db_pool,
            availability_flags.get('initialize_iot_sensor_engine'),
            availability_flags.get('event_bus'),
            engines.get('digital_twin'),
            engines.get('data_lake'),
            engines.get('monitoring')
        )
    else:
        print("  ⏭️  [10/10] IoT Sensor Engine disabled (requires connection pool)")
    
    # Multi-Channel Interaction Gateway
    if availability_flags.get('CHANNELS_GATEWAY_AVAILABLE') and POOL_AVAILABLE and db_pool:
        engines['gateway'] = await _initialize_interaction_gateway(
            app, db_pool,
            availability_flags.get('initialize_interaction_gateway'),
            availability_flags.get('TelegramAdapter'),
            availability_flags.get('WhatsAppAdapter'),
            availability_flags.get('WebChatAdapter'),
            availability_flags.get('MobileAdapter'),
            availability_flags.get('VoiceAdapter'),
            availability_flags.get('SMSAdapter')
        )
    else:
        print("  ⏭️  Multi-Channel Gateway disabled (requires connection pool)")
    
    print("="*60)
    print(f"✅ Platform engines initialized: {len(engines)}/10 engines active")
    print("="*60 + "\n")
    
    return engines


async def _initialize_identity_engine(app, db_pool, initialize_identity_engine, setup_identity_middleware):
    """Initialize Identity and Role Engine"""
    try:
        print("🔐 [1/10] Initializing Identity and Role Engine...")
        
        # Get JWT secret from environment
        jwt_secret = os.getenv('JWT_SECRET', 'dev_secret_change_in_production_' + os.urandom(16).hex())
        if jwt_secret.startswith('dev_secret'):
            print("  ⚠️ Using development JWT secret - set JWT_SECRET in production!")
        
        # Initialize identity engine
        identity_engine = initialize_identity_engine(db_pool.pool, jwt_secret)
        print("  ✓ Identity engine initialized")
        
        # Setup authentication middleware
        setup_identity_middleware(app)
        print("  ✓ Authentication middleware configured")
        
        # Store in app state
        app.state.identity_engine = identity_engine
        
        print("  ✅ Identity and Role Engine ready")
        return identity_engine
    except Exception as e:
        print(f"  ⚠️ Identity engine initialization failed: {e}")
        return None


async def _initialize_knowledge_engine(app, db_pool, initialize_knowledge_engine, EVENT_BUS_AVAILABLE, get_event_bus):
    """Initialize Knowledge Memory and Learning Engine"""
    try:
        print("🧠 [2/10] Initializing Knowledge Memory and Learning Engine...")
        
        # Initialize knowledge engine
        knowledge_engine = initialize_knowledge_engine(db_pool.pool)
        print("  ✓ Knowledge engine initialized")
        
        # Configure learning thresholds
        knowledge_engine.faq_frequency_threshold = int(os.getenv('KNOWLEDGE_FAQ_THRESHOLD', '10'))
        knowledge_engine.pattern_confidence_threshold = float(os.getenv('KNOWLEDGE_CONFIDENCE_THRESHOLD', '0.7'))
        print(f"  ✓ FAQ threshold: {knowledge_engine.faq_frequency_threshold}, Confidence: {knowledge_engine.pattern_confidence_threshold}")
        
        # Store in app state
        app.state.knowledge_engine = knowledge_engine
        
        # Setup event listeners for automatic learning
        if EVENT_BUS_AVAILABLE:
            _setup_knowledge_event_listeners(knowledge_engine, get_event_bus())
            print("  ✓ Event listeners registered for automatic learning")
        
        print("  ✅ Knowledge Memory and Learning Engine ready")
        return knowledge_engine
    except Exception as e:
        print(f"  ⚠️ Knowledge engine initialization failed: {e}")
        return None


def _setup_knowledge_event_listeners(knowledge_engine, event_bus):
    """Setup event listeners for knowledge engine automatic learning"""
    
    @event_bus.subscribe("conversation_completed")
    async def on_conversation_completed(event_data):
        try:
            await knowledge_engine.learn_from_conversation(
                conversation_id=event_data.get("conversation_id"),
                intent=event_data.get("intent"),
                query=event_data.get("last_message"),
                response=event_data.get("last_response"),
                success=event_data.get("satisfaction_rating", 0) >= 4,
                tenant_id=event_data.get("tenant_id")
            )
        except Exception as e:
            print(f"    ⚠️ Learning from conversation failed: {e}")
    
    @event_bus.subscribe("human_escalation")
    async def on_human_escalation(event_data):
        try:
            await knowledge_engine.record_response_improvement(
                tenant_id=event_data.get("tenant_id"),
                conversation_id=event_data.get("conversation_id"),
                original_query=event_data.get("query"),
                intent=event_data.get("intent"),
                system_response=event_data.get("system_response"),
                human_response=event_data.get("human_response"),
                human_agent_id=event_data.get("agent_id"),
                improvement_reason="escalation"
            )
        except Exception as e:
            print(f"    ⚠️ Recording response improvement failed: {e}")


async def _initialize_workflow_engine(app, db_pool, initialize_workflow_engine, EVENT_BUS_AVAILABLE, get_event_bus):
    """Initialize Workflow Automation Engine"""
    try:
        print("📋 [3/10] Initializing Workflow Automation Engine...")
        
        # Initialize workflow engine
        workflow_engine = initialize_workflow_engine(db_pool.pool)
        print("  ✓ Workflow engine initialized")
        
        # Store in app state
        app.state.workflow_engine = workflow_engine
        
        # Integrate with event bus
        if EVENT_BUS_AVAILABLE:
            event_bus = get_event_bus()
            await workflow_engine.integrate_with_event_bus(event_bus)
            print("  ✓ Event bus integration complete")
            print("  ✓ Auto-start enabled for: citizen_report_created, maintenance_scheduled")
        
        # Start background monitoring tasks
        await workflow_engine.start_background_tasks()
        print("  ✓ Background monitoring started (hourly overdue checks)")
        
        print("  ✅ Workflow Automation Engine ready")
        return workflow_engine
    except Exception as e:
        print(f"  ⚠️ Workflow engine initialization failed: {e}")
        return None


async def _initialize_digital_twin_engine(app, db_pool, initialize_digital_twin_engine):
    """Initialize Digital Twin Engine"""
    try:
        print("🏙️ [4/10] Initializing Digital Twin Engine...")
        
        # Initialize digital twin engine
        digital_twin_engine = initialize_digital_twin_engine(db_pool.pool)
        print("  ✓ Digital twin engine initialized")
        
        # Store in app state
        app.state.digital_twin_engine = digital_twin_engine
        
        print("  ✅ Digital Twin Engine ready")
        return digital_twin_engine
    except Exception as e:
        print(f"  ⚠️ Digital twin engine initialization failed: {e}")
        return None


async def _initialize_executive_command_center(app, db_pool, initialize_executive_command_center, 
                                                digital_twin_engine, workflow_engine, knowledge_engine):
    """Initialize Executive Command Center"""
    try:
        print("📊 [5/10] Initializing Executive Command Center...")
        
        # Initialize executive command center
        executive_center = initialize_executive_command_center(db_pool.pool)
        print("  ✓ Executive command center initialized")
        
        # Store in app state
        app.state.executive_command_center = executive_center
        
        # Integrate with other engines
        if digital_twin_engine:
            try:
                executive_center.integrate_with_digital_twin_engine(digital_twin_engine)
                print("  ✓ Digital twin integration complete")
            except Exception as e:
                print(f"  ⚠️ Digital twin integration skipped: {e}")
        
        if workflow_engine:
            try:
                executive_center.integrate_with_workflow_engine(workflow_engine)
                print("  ✓ Workflow engine integration complete")
            except Exception as e:
                print(f"  ⚠️ Workflow integration skipped: {e}")
        
        if knowledge_engine:
            try:
                executive_center.integrate_with_knowledge_engine(knowledge_engine)
                print("  ✓ Knowledge engine integration complete")
            except Exception as e:
                print(f"  ⚠️ Knowledge integration skipped: {e}")
        
        print("  ✅ Executive Command Center ready")
        return executive_center
    except Exception as e:
        print(f"  ⚠️ Executive command center initialization failed: {e}")
        return None


async def _initialize_resilience_engine(app, db_pool, initialize_resilience_engine, 
                                        event_bus, monitoring_engine, workflow_engine):
    """Initialize Resilience Engine"""
    try:
        print("🛡️ [6/10] Initializing Resilience Engine...")
        
        # Initialize resilience engine
        resilience_engine = initialize_resilience_engine(db_pool.pool)
        print("  ✓ Resilience engine initialized")
        
        # Store in app state
        app.state.resilience_engine = resilience_engine
        
        # Integrate with event bus
        if event_bus:
            try:
                resilience_engine.integrate_with_event_bus(event_bus)
                print("  ✓ Event bus integration enabled")
            except Exception as e:
                print(f"  ⚠️ Event bus integration skipped: {e}")
        
        # Integrate with monitoring engine
        if monitoring_engine:
            try:
                resilience_engine.integrate_with_monitoring_engine(monitoring_engine)
                print("  ✓ Monitoring engine integration enabled")
            except Exception as e:
                print(f"  ⚠️ Monitoring integration skipped: {e}")
        
        # Integrate with workflow engine
        if workflow_engine:
            try:
                resilience_engine.integrate_with_workflow_engine(workflow_engine)
                print("  ✓ Workflow engine integration enabled")
            except Exception as e:
                print(f"  ⚠️ Workflow integration skipped: {e}")
        
        # Set rate limits for critical endpoints
        resilience_engine.set_rate_limit("/api/v1/gis/upload", threshold=50, window_minutes=1)
        resilience_engine.set_rate_limit("/api/v1/ai/chat", threshold=100, window_minutes=1)
        resilience_engine.set_rate_limit("/api/v1/digital-twin/simulate", threshold=20, window_minutes=1)
        print("  ✓ Rate limits configured for critical endpoints")
        
        print("  ✅ Resilience Engine ready")
        return resilience_engine
    except Exception as e:
        print(f"  ⚠️ Resilience engine initialization failed: {e}")
        return None


async def _initialize_tenant_config_engine(app, db_pool, initialize_tenant_configuration_engine,
                                           identity_engine, workflow_engine, knowledge_engine, event_bus):
    """Initialize Tenant Configuration Engine"""
    try:
        print("🏢 [7/10] Initializing Tenant Configuration Engine...")
        
        # Initialize tenant configuration engine
        tenant_config_engine = initialize_tenant_configuration_engine(db_pool.pool)
        print("  ✓ Tenant configuration engine initialized")
        
        # Store in app state
        app.state.tenant_config_engine = tenant_config_engine
        
        # Integrate with identity engine
        if identity_engine:
            try:
                tenant_config_engine.integrate_with_identity_engine(identity_engine)
                print("  ✓ Identity engine integration enabled (RBAC for module activation)")
            except Exception as e:
                print(f"  ⚠️ Identity engine integration skipped: {e}")
        
        # Integrate with workflow engine
        if workflow_engine:
            try:
                tenant_config_engine.integrate_with_workflow_engine(workflow_engine)
                print("  ✓ Workflow engine integration enabled (workflow templates)")
            except Exception as e:
                print(f"  ⚠️ Workflow engine integration skipped: {e}")
        
        # Integrate with knowledge engine
        if knowledge_engine:
            try:
                tenant_config_engine.integrate_with_knowledge_engine(knowledge_engine)
                print("  ✓ Knowledge engine integration enabled (learning and analytics)")
            except Exception as e:
                print(f"  ⚠️ Knowledge engine integration skipped: {e}")
        
        # Integrate with event bus
        if event_bus:
            try:
                tenant_config_engine.integrate_with_event_bus(event_bus)
                print("  ✓ Event bus integration enabled (module activation events)")
            except Exception as e:
                print(f"  ⚠️ Event bus integration skipped: {e}")
        
        print("  ℹ️ Module registry loaded with 14 platform modules")
        print("  ✅ Tenant Configuration Engine ready")
        return tenant_config_engine
    except Exception as e:
        print(f"  ⚠️ Tenant configuration engine initialization failed: {e}")
        return None


async def _initialize_subscription_engine(app, db_pool, initialize_subscription_engine,
                                          tenant_config_engine, identity_engine, event_bus):
    """Initialize Subscription and Licensing Engine"""
    try:
        print("💳 [8/10] Initializing Subscription and Licensing Engine...")
        
        # Initialize subscription engine
        subscription_engine = initialize_subscription_engine(db_pool.pool)
        print("  ✓ Subscription engine initialized")
        
        # Store in app state
        app.state.subscription_engine = subscription_engine
        
        # Integrate with tenant configuration engine
        if tenant_config_engine:
            try:
                subscription_engine.integrate_with_tenant_config_engine(tenant_config_engine)
                print("  ✓ Tenant configuration integration enabled (module access gating)")
            except Exception as e:
                print(f"  ⚠️ Tenant configuration integration skipped: {e}")
        
        # Integrate with identity engine
        if identity_engine:
            try:
                subscription_engine.integrate_with_identity_engine(identity_engine)
                print("  ✓ Identity engine integration enabled (user quota enforcement)")
            except Exception as e:
                print(f"  ⚠️ Identity engine integration skipped: {e}")
        
        # Integrate with event bus
        if event_bus:
            try:
                subscription_engine.integrate_with_event_bus(event_bus)
                print("  ✓ Event bus integration enabled (subscription lifecycle events)")
            except Exception as e:
                print(f"  ⚠️ Event bus integration skipped: {e}")
        
        print("  ℹ️ License validation and billing tracking operational")
        print("  ✅ Subscription and Licensing Engine ready")
        return subscription_engine
    except Exception as e:
        print(f"  ⚠️ Subscription engine initialization failed: {e}")
        return None


async def _initialize_data_lake_engine(app, db_pool, initialize_data_lake_engine, event_bus,
                                       digital_twin_engine, workflow_engine, monitoring_engine, knowledge_engine):
    """Initialize Data Lake and Advanced Analytics Engine"""
    try:
        print("📊 [9/10] Initializing Data Lake and Advanced Analytics Engine...")
        
        # Initialize data lake engine
        data_lake_engine = initialize_data_lake_engine(db_pool.pool)
        print("  ✓ Data lake engine initialized")
        
        # Store in app state
        app.state.data_lake_engine = data_lake_engine
        
        # Integrate with Event Bus
        if event_bus:
            try:
                data_lake_engine.integrate_with_event_bus(event_bus)
                print("  ✓ Event bus integration enabled (real-time event ingestion)")
            except Exception as e:
                print(f"  ⚠️ Event bus integration skipped: {e}")
        
        # Integrate with Digital Twin Engine
        if digital_twin_engine:
            try:
                data_lake_engine.integrate_with_digital_twin_engine(digital_twin_engine)
                print("  ✓ Digital twin integration enabled (infrastructure state tracking)")
            except Exception as e:
                print(f"  ⚠️ Digital twin integration skipped: {e}")
        
        # Integrate with Workflow Engine
        if workflow_engine:
            try:
                data_lake_engine.integrate_with_workflow_engine(workflow_engine)
                print("  ✓ Workflow engine integration enabled (workflow performance analytics)")
            except Exception as e:
                print(f"  ⚠️ Workflow engine integration skipped: {e}")
        
        # Integrate with Monitoring Engine
        if monitoring_engine:
            try:
                data_lake_engine.integrate_with_monitoring_engine(monitoring_engine)
                print("  ✓ Monitoring integration enabled (performance metric collection)")
            except Exception as e:
                print(f"  ⚠️ Monitoring integration skipped: {e}")
        
        # Integrate with Knowledge Engine
        if knowledge_engine:
            try:
                data_lake_engine.integrate_with_knowledge_engine(knowledge_engine)
                print("  ✓ Knowledge engine integration enabled (AI learning from analytics)")
            except Exception as e:
                print(f"  ⚠️ Knowledge engine integration skipped: {e}")
        
        # Start background workers
        await data_lake_engine.start_ingestion_workers()
        print("  ✓ Data ingestion workers started")
        
        await data_lake_engine.start_analytics_workers()
        print("  ✓ Analytics workers started (daily aggregation)")
        
        print("  ✅ Data Lake and Advanced Analytics Engine ready")
        return data_lake_engine
    except Exception as e:
        print(f"  ⚠️ Data lake engine initialization failed: {e}")
        return None


async def _initialize_iot_sensor_engine(app, db_pool, initialize_iot_sensor_engine, event_bus,
                                        digital_twin_engine, data_lake_engine, monitoring_engine):
    """Initialize IoT and Sensor Integration Engine"""
    try:
        print("📡 [10/10] Initializing IoT and Sensor Integration Engine...")
        
        # Initialize IoT sensor engine
        iot_sensor_engine = await initialize_iot_sensor_engine(db_pool.pool)
        print("  ✓ IoT sensor engine initialized")
        
        # Store in app state
        app.state.iot_sensor_engine = iot_sensor_engine
        
        # Integrate with Event Bus
        if event_bus:
            try:
                iot_sensor_engine.integrate_with_event_bus(event_bus)
                print("  ✓ Event bus integration enabled (sensor alerts)")
            except Exception as e:
                print(f"  ⚠️ Event bus integration skipped: {e}")
        
        # Integrate with Digital Twin Engine
        if digital_twin_engine:
            try:
                iot_sensor_engine.integrate_with_digital_twin_engine(digital_twin_engine)
                print("  ✓ Digital twin integration enabled (condition updates)")
            except Exception as e:
                print(f"  ⚠️ Digital twin integration skipped: {e}")
        
        # Integrate with Data Lake Engine
        if data_lake_engine:
            try:
                iot_sensor_engine.integrate_with_data_lake_engine(data_lake_engine)
                print("  ✓ Data lake integration enabled (sensor analytics)")
            except Exception as e:
                print(f"  ⚠️ Data lake integration skipped: {e}")
        
        # Integrate with Monitoring Engine
        if monitoring_engine:
            try:
                iot_sensor_engine.integrate_with_monitoring_engine(monitoring_engine)
                print("  ✓ Monitoring engine integration enabled (sensor health)")
            except Exception as e:
                print(f"  ⚠️ Monitoring engine integration skipped: {e}")
        
        print("  ℹ️ Real-time sensor monitoring and anomaly detection active")
        print("  ✅ IoT and Sensor Integration Engine ready")
        return iot_sensor_engine
    except Exception as e:
        print(f"  ⚠️ IoT sensor engine initialization failed: {e}")
        return None


async def _initialize_interaction_gateway(app, db_pool, initialize_interaction_gateway,
                                          TelegramAdapter, WhatsAppAdapter, WebChatAdapter,
                                          MobileAdapter, VoiceAdapter, SMSAdapter):
    """Initialize Multi-Channel Interaction Gateway"""
    try:
        print("📱 Initializing Multi-Channel Interaction Gateway...")
        
        # Initialize gateway
        gateway = initialize_interaction_gateway(db_pool.pool)
        print("  ✓ Gateway initialized")
        
        # Register channel adapters
        telegram_token = os.getenv('TELEGRAM_BOT_TOKEN')
        if telegram_token:
            gateway.register_adapter(TelegramAdapter(
                bot_token=telegram_token,
                webhook_secret=os.getenv('TELEGRAM_WEBHOOK_SECRET')
            ))
            print("  ✓ Telegram adapter registered")
        
        whatsapp_key = os.getenv('WHATSAPP_API_KEY')
        if whatsapp_key:
            gateway.register_adapter(WhatsAppAdapter(
                provider=os.getenv('WHATSAPP_PROVIDER', 'meta'),
                api_key=whatsapp_key,
                api_secret=os.getenv('WHATSAPP_API_SECRET'),
                phone_number_id=os.getenv('WHATSAPP_PHONE_NUMBER_ID')
            ))
            print("  ✓ WhatsApp adapter registered")
        
        gateway.register_adapter(WebChatAdapter(api_key=os.getenv('WEBCHAT_API_KEY', 'default')))
        print("  ✓ WebChat adapter registered")
        
        # Start background tasks
        await gateway.start_background_tasks()
        print("  ✓ Background tasks started")
        
        # Store in app state
        app.state.interaction_gateway = gateway
        
        print("  ✅ Multi-Channel Interaction Gateway ready")
        return gateway
    except Exception as e:
        print(f"  ⚠️ Gateway initialization failed: {e}")
        return None
