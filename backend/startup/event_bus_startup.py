"""
Event Bus Startup Module

Handles event bus initialization and event listener registration.
"""

import asyncio


async def initialize_event_system(app, db_pool=None, EVENT_BUS_AVAILABLE=False, POOL_AVAILABLE=False,
                                   initialize_event_bus=None, register_all_listeners=None, get_event_bus=None):
    """
    Initialize event-driven architecture with event bus and listeners.
    
    Args:
        app: FastAPI application instance
        db_pool: Database pool module
        EVENT_BUS_AVAILABLE: Whether event bus is available
        POOL_AVAILABLE: Whether pool is available
        initialize_event_bus: Event bus initialization function
        register_all_listeners: Listener registration function
        get_event_bus: Event bus getter function
    
    Returns:
        object: Initialized event bus instance or None
    """
    print("\n" + "="*60)
    print("🔄 EVENT-DRIVEN ARCHITECTURE INITIALIZATION")
    print("="*60)
    
    event_bus = None
    
    if EVENT_BUS_AVAILABLE and POOL_AVAILABLE and db_pool:
        try:
            print("🔄 Initializing Event-Driven Architecture...")
            
            # Initialize event bus with database pool
            event_bus = initialize_event_bus(db_pool.pool)
            print("  ✓ Event bus initialized")
            
            # Register all event listeners
            register_all_listeners(event_bus)
            print("  ✓ Event listeners registered")
            
            # Start background event processor
            asyncio.create_task(event_bus.start_background_processor(poll_interval_seconds=10))
            print("  ✓ Background event processor started (10s interval)")
            
            # Store in app state
            app.state.event_bus = event_bus
            
            print("  ✅ Event-Driven Architecture ready")
        except Exception as e:
            print(f"  ⚠️ Event bus initialization failed: {e}")
            event_bus = None
    else:
        print("  ⏭️  Event-Driven Architecture disabled (requires connection pool)")
    
    print("="*60)
    print(f"✅ Event system initialization complete: {'✓' if event_bus else '✗'}")
    print("="*60 + "\n")
    
    return event_bus
