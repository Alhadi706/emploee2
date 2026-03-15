"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🗺️ GIS CORE DATABASE MODULE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Spatial data layer with normalized GIS structure
Schema: gis_core (NEW - separate from erp_core)

Data Model:
  - datasets: Uploaded file metadata
  - assets: High-level spatial entities (e.g., "Schools in Tripoli")
  - asset_features: Individual geometries (points/lines/polygons)

Relationships:
  - Project (erp_core) → has many → Assets (gis_core)
  - Dataset → has many → Assets
  - Asset → has many → Features (geometries)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncpg
import json
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SCHEMA INITIALIZATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def init_gis_schema(pool: asyncpg.Pool):
    """Create gis_core schema and tables"""
    async with pool.acquire() as conn:
        # Create schema
        await conn.execute("""
            CREATE SCHEMA IF NOT EXISTS gis_core;
        """)
        
        # Enable PostGIS if not already enabled
        await conn.execute("""
            CREATE EXTENSION IF NOT EXISTS postgis;
        """)
        
        # ======================================
        # TABLE 1: datasets (source files)
        # ======================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS gis_core.datasets (
                id SERIAL PRIMARY KEY,
                user_id VARCHAR(255) NOT NULL,
                project_id INTEGER REFERENCES erp_core.projects(id) ON DELETE SET NULL,
                dataset_name VARCHAR(500) NOT NULL,
                filename VARCHAR(500),
                file_type VARCHAR(100),
                file_path TEXT,
                feature_count INTEGER DEFAULT 0,
                bounds JSONB,
                metadata JSONB,
                tags TEXT[],
                status VARCHAR(50) DEFAULT 'active',
                created_at TIMESTAMP DEFAULT NOW(),
                updated_at TIMESTAMP DEFAULT NOW()
            );
            
            CREATE INDEX IF NOT EXISTS idx_gis_datasets_user_id ON gis_core.datasets(user_id);
            CREATE INDEX IF NOT EXISTS idx_gis_datasets_project_id ON gis_core.datasets(project_id);
            CREATE INDEX IF NOT EXISTS idx_gis_datasets_status ON gis_core.datasets(status);
        """)
        
        # ======================================
        # TABLE 2: assets (spatial entities)
        # ======================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS gis_core.assets (
                id SERIAL PRIMARY KEY,
                dataset_id INTEGER REFERENCES gis_core.datasets(id) ON DELETE CASCADE,
                project_id INTEGER REFERENCES erp_core.projects(id) ON DELETE SET NULL,
                asset_name VARCHAR(500) NOT NULL,
                asset_type VARCHAR(100),
                asset_category VARCHAR(100),
                description TEXT,
                feature_count INTEGER DEFAULT 0,
                bounds JSONB,
                centroid_lat DOUBLE PRECISION,
                centroid_lon DOUBLE PRECISION,
                metadata JSONB,
                status VARCHAR(50) DEFAULT 'active',
                created_at TIMESTAMP DEFAULT NOW(),
                updated_at TIMESTAMP DEFAULT NOW()
            );
            
            CREATE INDEX IF NOT EXISTS idx_gis_assets_dataset_id ON gis_core.assets(dataset_id);
            CREATE INDEX IF NOT EXISTS idx_gis_assets_project_id ON gis_core.assets(project_id);
            CREATE INDEX IF NOT EXISTS idx_gis_assets_type ON gis_core.assets(asset_type);
            CREATE INDEX IF NOT EXISTS idx_gis_assets_category ON gis_core.assets(asset_category);
        """)
        
        # ======================================
        # TABLE 3: asset_features (geometries)
        # ======================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS gis_core.asset_features (
                id SERIAL PRIMARY KEY,
                asset_id INTEGER REFERENCES gis_core.assets(id) ON DELETE CASCADE,
                feature_index INTEGER,
                geometry GEOMETRY(Geometry, 4326),
                properties JSONB,
                created_at TIMESTAMP DEFAULT NOW()
            );
            
            CREATE INDEX IF NOT EXISTS idx_gis_features_asset_id ON gis_core.asset_features(asset_id);
            CREATE INDEX IF NOT EXISTS idx_gis_features_geometry ON gis_core.asset_features USING GIST(geometry);
        """)
        
        logger.info("✅ GIS Core schema initialized successfully")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CRUD OPERATIONS - DATASETS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def create_gis_dataset(
    pool: asyncpg.Pool,
    user_id: str,
    dataset_name: str,
    filename: str,
    file_type: str = None,
    file_path: str = None,
    feature_count: int = 0,
    bounds: Dict = None,
    metadata: Dict = None,
    tags: List[str] = None,
    project_id: int = None
) -> int:
    """Create a new GIS dataset record"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO gis_core.datasets 
            (user_id, project_id, dataset_name, filename, file_type, file_path, 
             feature_count, bounds, metadata, tags)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
            RETURNING id
        """, user_id, project_id, dataset_name, filename, file_type, file_path,
             feature_count, json.dumps(bounds or {}), json.dumps(metadata or {}), tags or [])
        
        dataset_id = row['id']
        logger.info(f"✅ Created GIS dataset ID {dataset_id}: {dataset_name}")
        return dataset_id


async def get_dataset_by_id(pool: asyncpg.Pool, dataset_id: int) -> Optional[Dict]:
    """Get dataset by ID"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT id, user_id, project_id, dataset_name, filename, file_type, file_path,
                   feature_count, bounds, metadata, tags, status, created_at, updated_at
            FROM gis_core.datasets
            WHERE id = $1
        """, dataset_id)
        
        return dict(row) if row else None


async def get_datasets_by_project(pool: asyncpg.Pool, project_id: int) -> List[Dict]:
    """Get all datasets for a project"""
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT id, user_id, project_id, dataset_name, filename, file_type,
                   feature_count, tags, status, created_at, updated_at
            FROM gis_core.datasets
            WHERE project_id = $1 AND status = 'active'
            ORDER BY created_at DESC
        """, project_id)
        
        return [dict(row) for row in rows]


async def get_datasets_by_user(pool: asyncpg.Pool, user_id: str) -> List[Dict]:
    """Get all datasets for a user"""
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT id, user_id, project_id, dataset_name, filename, file_type,
                   feature_count, tags, status, created_at, updated_at
            FROM gis_core.datasets
            WHERE user_id = $1 AND status = 'active'
            ORDER BY created_at DESC
        """, user_id)
        
        return [dict(row) for row in rows]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CRUD OPERATIONS - ASSETS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def create_gis_asset(
    pool: asyncpg.Pool,
    dataset_id: int,
    project_id: int,
    asset_name: str,
    asset_type: str,
    asset_category: str = None,
    description: str = None,
    feature_count: int = 0,
    bounds: Dict = None,
    centroid_lat: float = None,
    centroid_lon: float = None,
    metadata: Dict = None
) -> int:
    """Create a new GIS asset"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO gis_core.assets 
            (dataset_id, project_id, asset_name, asset_type, asset_category, description,
             feature_count, bounds, centroid_lat, centroid_lon, metadata)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
            RETURNING id
        """, dataset_id, project_id, asset_name, asset_type, asset_category, description,
             feature_count, json.dumps(bounds or {}), centroid_lat, centroid_lon, 
             json.dumps(metadata or {}))
        
        asset_id = row['id']
        logger.info(f"✅ Created GIS asset ID {asset_id}: {asset_name}")
        return asset_id


async def get_assets_by_project(pool: asyncpg.Pool, project_id: int) -> List[Dict]:
    """Get all assets for a project"""
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT a.id, a.dataset_id, a.project_id, a.asset_name, a.asset_type,
                   a.asset_category, a.description, a.feature_count, a.bounds,
                   a.centroid_lat, a.centroid_lon, a.status, a.created_at,
                   d.dataset_name, d.filename
            FROM gis_core.assets a
            LEFT JOIN gis_core.datasets d ON a.dataset_id = d.id
            WHERE a.project_id = $1 AND a.status = 'active'
            ORDER BY a.created_at DESC
        """, project_id)
        
        return [dict(row) for row in rows]


async def get_assets_by_dataset(pool: asyncpg.Pool, dataset_id: int) -> List[Dict]:
    """Get all assets for a dataset"""
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT id, dataset_id, project_id, asset_name, asset_type, asset_category,
                   feature_count, centroid_lat, centroid_lon, status, created_at
            FROM gis_core.assets
            WHERE dataset_id = $1 AND status = 'active'
            ORDER BY created_at DESC
        """, dataset_id)
        
        return [dict(row) for row in rows]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CRUD OPERATIONS - FEATURES (GEOMETRIES)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def create_asset_feature(
    pool: asyncpg.Pool,
    asset_id: int,
    feature_index: int,
    geojson_geometry: Dict,
    properties: Dict = None
) -> int:
    """Create a single feature (geometry) for an asset"""
    async with pool.acquire() as conn:
        # Convert GeoJSON geometry to PostGIS geometry
        geojson_str = json.dumps(geojson_geometry)
        
        row = await conn.fetchrow("""
            INSERT INTO gis_core.asset_features 
            (asset_id, feature_index, geometry, properties)
            VALUES ($1, $2, ST_GeomFromGeoJSON($3), $4)
            RETURNING id
        """, asset_id, feature_index, geojson_str, json.dumps(properties or {}))
        
        feature_id = row['id']
        return feature_id


async def bulk_create_features(
    pool: asyncpg.Pool,
    asset_id: int,
    geojson_features: List[Dict]
) -> int:
    """Bulk insert features for an asset from GeoJSON"""
    async with pool.acquire() as conn:
        # Prepare data for bulk insert
        insert_data = []
        for idx, feature in enumerate(geojson_features):
            geometry = feature.get('geometry', {})
            properties = feature.get('properties', {})
            geojson_str = json.dumps(geometry)
            insert_data.append((asset_id, idx, geojson_str, json.dumps(properties)))
        
        # Bulk insert using executemany
        await conn.executemany("""
            INSERT INTO gis_core.asset_features 
            (asset_id, feature_index, geometry, properties)
            VALUES ($1, $2, ST_GeomFromGeoJSON($3), $4)
        """, insert_data)
        
        count = len(insert_data)
        logger.info(f"✅ Inserted {count} features for asset {asset_id}")
        return count


async def get_features_by_asset(
    pool: asyncpg.Pool,
    asset_id: int,
    limit: int = 1000
) -> List[Dict]:
    """Get features for an asset as GeoJSON"""
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT 
                id,
                feature_index,
                ST_AsGeoJSON(geometry)::json as geometry,
                properties
            FROM gis_core.asset_features
            WHERE asset_id = $1
            ORDER BY feature_index
            LIMIT $2
        """, asset_id, limit)
        
        return [dict(row) for row in rows]


async def get_features_geojson(
    pool: asyncpg.Pool,
    asset_id: int
) -> Dict:
    """Get all features for an asset as a GeoJSON FeatureCollection"""
    features = await get_features_by_asset(pool, asset_id)
    
    geojson_features = []
    for f in features:
        geojson_features.append({
            "type": "Feature",
            "geometry": f['geometry'],
            "properties": f.get('properties', {})
        })
    
    return {
        "type": "FeatureCollection",
        "features": geojson_features
    }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SPATIAL QUERIES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def get_assets_in_bounds(
    pool: asyncpg.Pool,
    min_lat: float,
    min_lon: float,
    max_lat: float,
    max_lon: float,
    project_id: int = None
) -> List[Dict]:
    """Get assets within a bounding box"""
    async with pool.acquire() as conn:
        if project_id:
            rows = await conn.fetch("""
                SELECT DISTINCT a.id, a.asset_name, a.asset_type, a.centroid_lat, a.centroid_lon
                FROM gis_core.assets a
                JOIN gis_core.asset_features f ON a.id = f.asset_id
                WHERE a.project_id = $5
                  AND a.status = 'active'
                  AND ST_Intersects(
                      f.geometry,
                      ST_MakeEnvelope($1, $2, $3, $4, 4326)
                  )
            """, min_lon, min_lat, max_lon, max_lat, project_id)
        else:
            rows = await conn.fetch("""
                SELECT DISTINCT a.id, a.asset_name, a.asset_type, a.centroid_lat, a.centroid_lon
                FROM gis_core.assets a
                JOIN gis_core.asset_features f ON a.id = f.asset_id
                WHERE a.status = 'active'
                  AND ST_Intersects(
                      f.geometry,
                      ST_MakeEnvelope($1, $2, $3, $4, 4326)
                  )
            """, min_lon, min_lat, max_lon, max_lat)
        
        return [dict(row) for row in rows]


async def count_features_by_project(pool: asyncpg.Pool, project_id: int) -> int:
    """Count total features in a project"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT COUNT(f.id) as total
            FROM gis_core.asset_features f
            JOIN gis_core.assets a ON f.asset_id = a.id
            WHERE a.project_id = $1
        """, project_id)
        
        return row['total'] if row else 0


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DATA MIGRATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def migrate_legacy_datasets(pool: asyncpg.Pool) -> Dict[str, int]:
    """Migrate data from erp_core.gis_datasets to gis_core structure"""
    async with pool.acquire() as conn:
        # Check if legacy table exists
        legacy_exists = await conn.fetchval("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'erp_core' 
                AND table_name = 'gis_datasets'
            )
        """)
        
        if not legacy_exists:
            logger.info("ℹ️ No legacy datasets to migrate")
            return {"migrated": 0, "skipped": 0}
        
        # Get legacy datasets
        legacy_datasets = await conn.fetch("""
            SELECT id, user_id, dataset_name, filename, file_type, feature_count,
                   geojson, metadata, tags, created_at
            FROM erp_core.gis_datasets
            WHERE id NOT IN (
                SELECT COALESCE(metadata->>'legacy_id', '-1')::int 
                FROM gis_core.datasets 
                WHERE metadata ? 'legacy_id'
            )
        """)
        
        migrated = 0
        for legacy in legacy_datasets:
            try:
                # Create dataset in new structure
                geojson = legacy['geojson']
                metadata = legacy.get('metadata', {})
                metadata['legacy_id'] = legacy['id']
                metadata['migrated_at'] = datetime.now().isoformat()
                
                dataset_id = await create_gis_dataset(
                    pool,
                    user_id=legacy['user_id'],
                    dataset_name=legacy['dataset_name'],
                    filename=legacy['filename'],
                    file_type=legacy['file_type'],
                    feature_count=legacy['feature_count'],
                    metadata=metadata,
                    tags=legacy.get('tags', [])
                )
                
                # If GeoJSON exists, create asset and features
                if geojson and isinstance(geojson, (dict, str)):
                    if isinstance(geojson, str):
                        geojson = json.loads(geojson)
                    
                    features = geojson.get('features', [])
                    if features:
                        # Create asset
                        asset_id = await create_gis_asset(
                            pool,
                            dataset_id=dataset_id,
                            project_id=None,  # No project link yet
                            asset_name=legacy['dataset_name'],
                            asset_type='migrated',
                            feature_count=len(features)
                        )
                        
                        # Bulk insert features
                        await bulk_create_features(pool, asset_id, features)
                
                migrated += 1
                logger.info(f"✅ Migrated dataset {legacy['id']} → {dataset_id}")
                
            except Exception as e:
                logger.error(f"❌ Failed to migrate dataset {legacy['id']}: {e}")
        
        return {"migrated": migrated, "total": len(legacy_datasets)}
