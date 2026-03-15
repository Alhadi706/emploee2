"""
Database Startup Module

Handles PostgreSQL connection pool creation and schema initialization.
"""

import asyncio


async def initialize_database(app, db_pool=None, init_db=None, DB_AVAILABLE=False, POOL_AVAILABLE=False):
    """
    Initialize database connection pool and schema.
    
    Args:
        app: FastAPI application instance
        db_pool: Database pool module
        init_db: Database initialization function
        DB_AVAILABLE: Whether database module is available
        POOL_AVAILABLE: Whether pool module is available
    
    Returns:
        dict: Database initialization results
    """
    print("\n" + "="*60)
    print("🗄️  DATABASE INITIALIZATION")
    print("="*60)
    
    results = {
        'pool_created': False,
        'schema_initialized': False,
        'pool_stats': None
    }
    
    # 1. Connection Pool Creation
    if POOL_AVAILABLE and db_pool:
        try:
            print("📊 [1/2] Creating PostgreSQL connection pool...")
            await db_pool.create_pool()
            pool_stats = await db_pool.get_pool_stats()
            print(f"  ✓ Connection pool created: {pool_stats['min_size']}-{pool_stats['max_size']} connections")
            results['pool_created'] = True
            results['pool_stats'] = pool_stats
            
            # Store pool in app state
            app.state.db_pool = db_pool
        except Exception as e:
            print(f"  ⚠️ Connection pool creation failed: {e}")
            print("  ⚠️ Falling back to direct connections...")
    else:
        print("  ⏭️  [1/2] Connection pool not available")
    
    # 2. Database Schema Initialization
    try:
        print("📊 [2/2] Initializing database schema...")
        if DB_AVAILABLE and init_db:
            await init_db()
            print("  ✓ Schema erp_core initialized")
            results['schema_initialized'] = True
        else:
            print("  ⚠️ Database unavailable - running in memory-only mode")
    except Exception as e:
        print(f"  ⚠️ Database initialization error: {e}")
        print("  ⚠️ Continuing in maintenance mode...")
    
    print("="*60)
    print(f"✅ Database initialization complete")
    print(f"   Pool: {'✓' if results['pool_created'] else '✗'} | Schema: {'✓' if results['schema_initialized'] else '✗'}")
    print("="*60 + "\n")
    
    return results
