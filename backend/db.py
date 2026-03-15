"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🗄️ DATABASE CONNECTION MODULE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PostgreSQL connection management with asyncpg
Schema: erp_core (NEW - does not touch legacy sovereign_admin)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import os
import asyncpg
from typing import Optional
import logging
import json

logger = logging.getLogger(__name__)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DATABASE CONNECTION CONFIGURATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://digital:DigitalPass2026!@localhost:5433/asset_intelligence"
)

# Global connection pool
_pool: Optional[asyncpg.Pool] = None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CONNECTION POOL MANAGEMENT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def init_db():
    """Initialize database connection pool and create schema/tables"""
    global _pool
    
    try:
        # Create connection pool
        _pool = await asyncpg.create_pool(
            DATABASE_URL,
            min_size=2,
            max_size=10,
            command_timeout=60
        )
        
        logger.info("✅ PostgreSQL connection pool created successfully")
        
        # Initialize ERP Core schema and tables
        await create_schema()
        logger.info("✅ ERP Core schema initialized")
        
        # Initialize GIS Core schema and tables
        try:
            from gis_db import init_gis_schema
            await init_gis_schema(_pool)
            logger.info("✅ GIS Core schema initialized")
        except Exception as gis_err:
            logger.warning(f"⚠️ GIS Core schema initialization skipped: {gis_err}")
        
        # Initialize Analytics schema and views
        try:
            # Create analytics schema first
            async with _pool.acquire() as conn:
                await conn.execute("CREATE SCHEMA IF NOT EXISTS analytics;")
            
            from analytics_db import init_analytics_views
            await init_analytics_views(_pool)
            logger.info("✅ Analytics views initialized")
        except Exception as analytics_err:
            logger.warning(f"⚠️ Analytics views initialization skipped: {analytics_err}")
        
        # Initialize Governance schema and audit logging
        try:
            from governance import init_governance_schema
            await init_governance_schema(_pool)
            logger.info("✅ Governance schema initialized")
        except Exception as gov_err:
            logger.warning(f"⚠️ Governance schema initialization skipped: {gov_err}")
        
        # Initialize Data Ingestion source tracking columns
        try:
            from ingestion import add_source_tracking_columns
            await add_source_tracking_columns(_pool)
            logger.info("✅ Ingestion source tracking columns initialized")
        except Exception as ingest_err:
            logger.warning(f"⚠️ Ingestion tracking initialization skipped: {ingest_err}")
        
        # Initialize Digital Assistant schema
        try:
            from digital_assistant import init_assistant_schema
            await init_assistant_schema(_pool)
            logger.info("✅ Digital Assistant schema initialized")
        except Exception as assistant_err:
            logger.warning(f"⚠️ Digital Assistant initialization skipped: {assistant_err}")
        
        # Initialize HR Core schema (Phase 7.1)
        try:
            from hr_core import init_hr_schema
            await init_hr_schema(_pool)
            logger.info("✅ HR Core schema initialized")
        except Exception as hr_err:
            logger.warning(f"⚠️ HR Core initialization skipped: {hr_err}")
        
        # Initialize Administrative Structure & Correspondence schema (Phase 7.2)
        try:
            from admin_core import init_admin_schema
            await init_admin_schema(_pool)
            logger.info("✅ Administrative & Correspondence schema initialized")
        except Exception as admin_err:
            logger.warning(f"⚠️ Administrative schema initialization skipped: {admin_err}")
        
        # Initialize Operations (Asset, Inventory & Maintenance) schema (Phase 7.3)
        try:
            from operations_core import init_operations_schema
            await init_operations_schema(_pool)
            logger.info("✅ Operations (Asset/Inventory/Maintenance) schema initialized")
        except Exception as ops_err:
            logger.warning(f"⚠️ Operations schema initialization skipped: {ops_err}")
        
        # Initialize Financial Operations & Budget Control schema (Phase 7.4)
        try:
            from finance_core import init_finance_schema
            await init_finance_schema(_pool)
            logger.info("✅ Financial Operations schema initialized with 8 tables and 32 indexes")
        except Exception as finance_err:
            logger.warning(f"⚠️ Finance schema initialization skipped: {finance_err}")
        
        # Initialize Executive Dashboards & GIS Decision Layer (Phase 8.0)
        try:
            from dashboard_core import init_dashboard_schema
            await init_dashboard_schema(_pool)
            logger.info("✅ Dashboard schema initialized with 5 materialized views")
        except Exception as dashboard_err:
            logger.warning(f"⚠️ Dashboard schema initialization skipped: {dashboard_err}")
        
    except Exception as e:
        logger.error(f"❌ Database connection failed: {e}")
        raise


async def close_db():
    """Close database connection pool"""
    global _pool
    if _pool:
        await _pool.close()
        logger.info("🔌 Database connection pool closed")


def get_pool() -> asyncpg.Pool:
    """Get the global connection pool"""
    if _pool is None:
        raise RuntimeError("Database pool not initialized. Call init_db() first.")
    return _pool


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SCHEMA & TABLE CREATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def create_schema():
    """Create erp_core schema and tables (does NOT touch sovereign_admin)"""
    pool = get_pool()
    
    async with pool.acquire() as conn:
        # Create schema
        await conn.execute("""
            CREATE SCHEMA IF NOT EXISTS erp_core;
        """)
        
        # Create users table
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS erp_core.users (
                id SERIAL PRIMARY KEY,
                user_id VARCHAR(255) UNIQUE NOT NULL,
                username VARCHAR(255),
                email VARCHAR(255),
                created_at TIMESTAMP DEFAULT NOW(),
                updated_at TIMESTAMP DEFAULT NOW()
            );
        """)
        
        # Create projects table
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS erp_core.projects (
                id SERIAL PRIMARY KEY,
                user_id VARCHAR(255) NOT NULL,
                name VARCHAR(500) NOT NULL,
                description TEXT,
                location_lat DOUBLE PRECISION,
                location_lon DOUBLE PRECISION,
                status VARCHAR(50) DEFAULT 'active',
                metadata JSONB,
                created_at TIMESTAMP DEFAULT NOW(),
                updated_at TIMESTAMP DEFAULT NOW()
            );
            
            CREATE INDEX IF NOT EXISTS idx_projects_user_id ON erp_core.projects(user_id);
            CREATE INDEX IF NOT EXISTS idx_projects_status ON erp_core.projects(status);
        """)
        
        # Create gis_datasets table
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS erp_core.gis_datasets (
                id SERIAL PRIMARY KEY,
                user_id VARCHAR(255) NOT NULL,
                dataset_name VARCHAR(500) NOT NULL,
                filename VARCHAR(500),
                file_type VARCHAR(50),
                feature_count INTEGER DEFAULT 0,
                geojson JSONB,
                metadata JSONB,
                tags TEXT[],
                status VARCHAR(50) DEFAULT 'active',
                report_status VARCHAR(50) DEFAULT 'pending',
                report_path TEXT,
                created_at TIMESTAMP DEFAULT NOW(),
                updated_at TIMESTAMP DEFAULT NOW()
            );
            
            CREATE INDEX IF NOT EXISTS idx_datasets_user_id ON erp_core.gis_datasets(user_id);
            CREATE INDEX IF NOT EXISTS idx_datasets_status ON erp_core.gis_datasets(status);
            CREATE INDEX IF NOT EXISTS idx_datasets_tags ON erp_core.gis_datasets USING GIN(tags);
        """)
        
        logger.info("✅ Schema erp_core and tables created successfully")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CRUD OPERATIONS - GIS DATASETS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def store_gis_dataset(
    user_id: str,
    dataset_name: str,
    filename: str,
    file_type: str,
    feature_count: int,
    geojson: dict,
    metadata: dict,
    tags: list = None
) -> int:
    """Store a GIS dataset in PostgreSQL"""
    pool = get_pool()
    
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO erp_core.gis_datasets 
            (user_id, dataset_name, filename, file_type, feature_count, geojson, metadata, tags)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            RETURNING id
        """, user_id, dataset_name, filename, file_type, feature_count, 
             json.dumps(geojson), json.dumps(metadata), tags or [])
        
        dataset_id = row['id']
        logger.info(f"✅ Stored dataset ID {dataset_id} for user {user_id}")
        return dataset_id


async def get_datasets_by_user(user_id: str) -> list:
    """Get all datasets for a user"""
    pool = get_pool()
    
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT id, user_id, dataset_name, filename, file_type, feature_count,
                   tags, status, report_status, report_path, created_at, updated_at
            FROM erp_core.gis_datasets
            WHERE user_id = $1
            ORDER BY created_at DESC
        """, user_id)
        
        return [dict(row) for row in rows]


async def get_dataset_by_id(dataset_id: int) -> Optional[dict]:
    """Get a specific dataset by ID"""
    pool = get_pool()
    
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT id, user_id, dataset_name, filename, file_type, feature_count,
                   geojson, metadata, tags, status, report_status, report_path,
                   created_at, updated_at
            FROM erp_core.gis_datasets
            WHERE id = $1
        """, dataset_id)
        
        return dict(row) if row else None


async def update_dataset_report_state(dataset_id: int, report_status: str, report_path: str = None):
    """Update dataset report status"""
    pool = get_pool()
    
    async with pool.acquire() as conn:
        await conn.execute("""
            UPDATE erp_core.gis_datasets
            SET report_status = $1, report_path = $2, updated_at = NOW()
            WHERE id = $3
        """, report_status, report_path, dataset_id)
        
        logger.info(f"✅ Updated dataset {dataset_id} report status to {report_status}")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CRUD OPERATIONS - PROJECTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def create_project(
    user_id: str,
    name: str,
    description: str = None,
    location_lat: float = None,
    location_lon: float = None,
    metadata: dict = None
) -> int:
    """Create a new project"""
    pool = get_pool()
    
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO erp_core.projects 
            (user_id, name, description, location_lat, location_lon, metadata)
            VALUES ($1, $2, $3, $4, $5, $6)
            RETURNING id
        """, user_id, name, description, location_lat, location_lon, json.dumps(metadata or {}))
        
        project_id = row['id']
        logger.info(f"✅ Created project ID {project_id} for user {user_id}")
        return project_id


async def get_projects_by_user(user_id: str = None) -> list:
    """Get all projects (optionally filtered by user)"""
    pool = get_pool()
    
    async with pool.acquire() as conn:
        if user_id:
            rows = await conn.fetch("""
                SELECT id, user_id, name, description, location_lat, location_lon,
                       status, metadata, created_at, updated_at
                FROM erp_core.projects
                WHERE user_id = $1
                ORDER BY created_at DESC
            """, user_id)
        else:
            rows = await conn.fetch("""
                SELECT id, user_id, name, description, location_lat, location_lon,
                       status, metadata, created_at, updated_at
                FROM erp_core.projects
                ORDER BY created_at DESC
            """)
        
        return [dict(row) for row in rows]


async def get_project_by_id(project_id: int) -> Optional[dict]:
    """Get a specific project by ID"""
    pool = get_pool()
    
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT id, user_id, name, description, location_lat, location_lon,
                   status, metadata, created_at, updated_at
            FROM erp_core.projects
            WHERE id = $1
        """, project_id)
        
        return dict(row) if row else None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CRUD OPERATIONS - USERS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def ensure_user(user_id: str, username: str = None, email: str = None):
    """Ensure user exists (create if not exists)"""
    pool = get_pool()
    
    async with pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO erp_core.users (user_id, username, email)
            VALUES ($1, $2, $3)
            ON CONFLICT (user_id) DO UPDATE
            SET username = COALESCE(EXCLUDED.username, erp_core.users.username),
                email = COALESCE(EXCLUDED.email, erp_core.users.email),
                updated_at = NOW()
        """, user_id, username, email)
