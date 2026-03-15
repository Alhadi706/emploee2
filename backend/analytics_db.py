"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 ANALYTICS & INSIGHTS MODULE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Read-only analytics layer that joins erp_core and gis_core
Provides SQL views and query functions for integrated insights

DESIGN PRINCIPLES:
  ✅ Read-only (no INSERT/UPDATE/DELETE)
  ✅ PostgreSQL-backed (no RAM storage)
  ✅ Joins erp_core + gis_core
  ✅ Returns structured data
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncpg
import logging
from typing import List, Dict, Optional, Any

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ANALYTICS VIEWS INITIALIZATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def init_analytics_views(pool: asyncpg.Pool):
    """Create or replace analytics views that join erp_core and gis_core"""
    async with pool.acquire() as conn:
        
        # ======================================
        # VIEW 1: Project GIS Summary
        # ======================================
        await conn.execute("""
            CREATE OR REPLACE VIEW analytics.vw_project_gis_summary AS
            SELECT 
                p.id as project_id,
                p.name as project_name,
                p.user_id,
                p.status as project_status,
                p.location_lat,
                p.location_lon,
                p.created_at as project_created_at,
                
                -- Dataset counts
                COUNT(DISTINCT d.id) as dataset_count,
                
                -- Asset counts by type
                COUNT(DISTINCT a.id) as total_assets,
                COUNT(DISTINCT CASE WHEN a.asset_type = 'Point' THEN a.id END) as point_assets,
                COUNT(DISTINCT CASE WHEN a.asset_type = 'LineString' THEN a.id END) as line_assets,
                COUNT(DISTINCT CASE WHEN a.asset_type = 'Polygon' THEN a.id END) as polygon_assets,
                COUNT(DISTINCT CASE WHEN a.asset_type NOT IN ('Point', 'LineString', 'Polygon') THEN a.id END) as other_assets,
                
                -- Feature totals
                SUM(a.feature_count) as total_features,
                
                -- Spatial metadata
                MIN(a.centroid_lat) as min_lat,
                MAX(a.centroid_lat) as max_lat,
                MIN(a.centroid_lon) as min_lon,
                MAX(a.centroid_lon) as max_lon
                
            FROM erp_core.projects p
            LEFT JOIN gis_core.datasets d ON d.project_id = p.id AND d.status = 'active'
            LEFT JOIN gis_core.assets a ON a.project_id = p.id AND a.status = 'active'
            WHERE p.status = 'active'
            GROUP BY p.id, p.name, p.user_id, p.status, p.location_lat, p.location_lon, p.created_at;
        """)
        
        # ======================================
        # VIEW 2: Asset Distribution by Category
        # ======================================
        await conn.execute("""
            CREATE OR REPLACE VIEW analytics.vw_asset_distribution AS
            SELECT 
                p.id as project_id,
                p.name as project_name,
                a.asset_type,
                a.asset_category,
                COUNT(a.id) as asset_count,
                SUM(a.feature_count) as total_features,
                AVG(a.centroid_lat) as avg_lat,
                AVG(a.centroid_lon) as avg_lon
            FROM erp_core.projects p
            LEFT JOIN gis_core.assets a ON a.project_id = p.id AND a.status = 'active'
            WHERE p.status = 'active'
            GROUP BY p.id, p.name, a.asset_type, a.asset_category;
        """)
        
        # ======================================
        # VIEW 3: Dataset Activity Timeline
        # ======================================
        await conn.execute("""
            CREATE OR REPLACE VIEW analytics.vw_dataset_timeline AS
            SELECT 
                d.id as dataset_id,
                d.dataset_name,
                d.user_id,
                d.project_id,
                p.name as project_name,
                d.file_type,
                d.feature_count,
                d.created_at,
                COUNT(a.id) as assets_created,
                STRING_AGG(DISTINCT a.asset_type, ', ') as asset_types
            FROM gis_core.datasets d
            LEFT JOIN erp_core.projects p ON d.project_id = p.id
            LEFT JOIN gis_core.assets a ON a.dataset_id = d.id
            WHERE d.status = 'active'
            GROUP BY d.id, d.dataset_name, d.user_id, d.project_id, p.name, d.file_type, d.feature_count, d.created_at
            ORDER BY d.created_at DESC;
        """)
        
        # ======================================
        # VIEW 4: User Activity Summary
        # ======================================
        await conn.execute("""
            CREATE OR REPLACE VIEW analytics.vw_user_activity AS
            SELECT 
                u.user_id,
                u.username,
                COUNT(DISTINCT p.id) as project_count,
                COUNT(DISTINCT d.id) as dataset_count,
                COUNT(DISTINCT a.id) as asset_count,
                SUM(a.feature_count) as total_features,
                MAX(d.created_at) as last_upload_date
            FROM erp_core.users u
            LEFT JOIN erp_core.projects p ON p.user_id = u.user_id AND p.status = 'active'
            LEFT JOIN gis_core.datasets d ON d.user_id = u.user_id AND d.status = 'active'
            LEFT JOIN gis_core.assets a ON a.project_id = p.id AND a.status = 'active'
            GROUP BY u.user_id, u.username;
        """)
        
        logger.info("✅ Analytics views created successfully")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# READ-ONLY QUERY FUNCTIONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def get_project_summary(pool: asyncpg.Pool, project_id: int) -> Optional[Dict]:
    """Get comprehensive summary for a project"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT * FROM analytics.vw_project_gis_summary
            WHERE project_id = $1
        """, project_id)
        
        return dict(row) if row else None


async def get_all_projects_summary(pool: asyncpg.Pool, user_id: str = None) -> List[Dict]:
    """Get summary for all projects (optionally filtered by user)"""
    async with pool.acquire() as conn:
        if user_id:
            rows = await conn.fetch("""
                SELECT * FROM analytics.vw_project_gis_summary
                WHERE user_id = $1
                ORDER BY project_created_at DESC
            """, user_id)
        else:
            rows = await conn.fetch("""
                SELECT * FROM analytics.vw_project_gis_summary
                ORDER BY project_created_at DESC
            """)
        
        return [dict(row) for row in rows]


async def get_asset_distribution(pool: asyncpg.Pool, project_id: int = None) -> List[Dict]:
    """Get asset distribution by type and category"""
    async with pool.acquire() as conn:
        if project_id:
            rows = await conn.fetch("""
                SELECT * FROM analytics.vw_asset_distribution
                WHERE project_id = $1 AND asset_type IS NOT NULL
                ORDER BY asset_count DESC
            """, project_id)
        else:
            rows = await conn.fetch("""
                SELECT * FROM analytics.vw_asset_distribution
                WHERE asset_type IS NOT NULL
                ORDER BY project_id, asset_count DESC
            """)
        
        return [dict(row) for row in rows]


async def get_dataset_timeline(pool: asyncpg.Pool, project_id: int = None, limit: int = 50) -> List[Dict]:
    """Get recent dataset upload timeline"""
    async with pool.acquire() as conn:
        if project_id:
            rows = await conn.fetch("""
                SELECT * FROM analytics.vw_dataset_timeline
                WHERE project_id = $1
                ORDER BY created_at DESC
                LIMIT $2
            """, project_id, limit)
        else:
            rows = await conn.fetch("""
                SELECT * FROM analytics.vw_dataset_timeline
                ORDER BY created_at DESC
                LIMIT $1
            """, limit)
        
        return [dict(row) for row in rows]


async def get_user_activity(pool: asyncpg.Pool, user_id: str = None) -> List[Dict]:
    """Get user activity summary"""
    async with pool.acquire() as conn:
        if user_id:
            row = await conn.fetchrow("""
                SELECT * FROM analytics.vw_user_activity
                WHERE user_id = $1
            """, user_id)
            return [dict(row)] if row else []
        else:
            rows = await conn.fetch("""
                SELECT * FROM analytics.vw_user_activity
                ORDER BY total_features DESC
            """)
            return [dict(row) for row in rows]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SPATIAL ANALYTICS QUERIES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def get_project_spatial_extent(pool: asyncpg.Pool, project_id: int) -> Optional[Dict]:
    """Get bounding box and centroid for a project"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT 
                project_id,
                min_lat,
                max_lat,
                min_lon,
                max_lon,
                (min_lat + max_lat) / 2.0 as center_lat,
                (min_lon + max_lon) / 2.0 as center_lon
            FROM analytics.vw_project_gis_summary
            WHERE project_id = $1
        """, project_id)
        
        return dict(row) if row else None


async def count_features_by_geometry_type(pool: asyncpg.Pool, project_id: int) -> Dict[str, int]:
    """Count features grouped by geometry type for a project"""
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT 
                ST_GeometryType(geometry) as geom_type,
                COUNT(*) as count
            FROM gis_core.asset_features f
            JOIN gis_core.assets a ON f.asset_id = a.id
            WHERE a.project_id = $1
            GROUP BY ST_GeometryType(geometry)
        """, project_id)
        
        return {row['geom_type']: row['count'] for row in rows}


async def get_assets_near_location(
    pool: asyncpg.Pool, 
    lat: float, 
    lon: float, 
    radius_km: float = 10.0,
    project_id: int = None
) -> List[Dict]:
    """Get assets within a radius of a location"""
    async with pool.acquire() as conn:
        if project_id:
            rows = await conn.fetch("""
                SELECT 
                    a.id,
                    a.asset_name,
                    a.asset_type,
                    a.centroid_lat,
                    a.centroid_lon,
                    ST_Distance(
                        ST_SetSRID(ST_MakePoint(a.centroid_lon, a.centroid_lat), 4326)::geography,
                        ST_SetSRID(ST_MakePoint($2, $1), 4326)::geography
                    ) / 1000.0 as distance_km
                FROM gis_core.assets a
                WHERE a.project_id = $4
                  AND a.status = 'active'
                  AND a.centroid_lat IS NOT NULL
                  AND a.centroid_lon IS NOT NULL
                  AND ST_DWithin(
                      ST_SetSRID(ST_MakePoint(a.centroid_lon, a.centroid_lat), 4326)::geography,
                      ST_SetSRID(ST_MakePoint($2, $1), 4326)::geography,
                      $3 * 1000
                  )
                ORDER BY distance_km
            """, lat, lon, radius_km, project_id)
        else:
            rows = await conn.fetch("""
                SELECT 
                    a.id,
                    a.asset_name,
                    a.asset_type,
                    a.centroid_lat,
                    a.centroid_lon,
                    a.project_id,
                    ST_Distance(
                        ST_SetSRID(ST_MakePoint(a.centroid_lon, a.centroid_lat), 4326)::geography,
                        ST_SetSRID(ST_MakePoint($2, $1), 4326)::geography
                    ) / 1000.0 as distance_km
                FROM gis_core.assets a
                WHERE a.status = 'active'
                  AND a.centroid_lat IS NOT NULL
                  AND a.centroid_lon IS NOT NULL
                  AND ST_DWithin(
                      ST_SetSRID(ST_MakePoint(a.centroid_lon, a.centroid_lat), 4326)::geography,
                      ST_SetSRID(ST_MakePoint($2, $1), 4326)::geography,
                      $3 * 1000
                  )
                ORDER BY distance_km
            """, lat, lon, radius_km)
        
        return [dict(row) for row in rows]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# COMPARISON & RANKING QUERIES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def get_top_projects_by_assets(pool: asyncpg.Pool, limit: int = 10) -> List[Dict]:
    """Get projects ranked by number of assets"""
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT 
                project_id,
                project_name,
                total_assets,
                total_features,
                dataset_count
            FROM analytics.vw_project_gis_summary
            WHERE total_assets > 0
            ORDER BY total_assets DESC
            LIMIT $1
        """, limit)
        
        return [dict(row) for row in rows]


async def get_projects_with_no_data(pool: asyncpg.Pool) -> List[Dict]:
    """Get projects that have no GIS data"""
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT 
                project_id,
                project_name,
                user_id,
                project_created_at
            FROM analytics.vw_project_gis_summary
            WHERE total_assets = 0 OR total_assets IS NULL
            ORDER BY project_created_at DESC
        """)
        
        return [dict(row) for row in rows]


async def get_system_statistics(pool: asyncpg.Pool) -> Dict[str, Any]:
    """Get overall system statistics"""
    async with pool.acquire() as conn:
        # Count totals from original tables
        stats = {}
        
        # Project stats
        row = await conn.fetchrow("""
            SELECT COUNT(*) as total, 
                   COUNT(CASE WHEN status = 'active' THEN 1 END) as active
            FROM erp_core.projects
        """)
        stats['projects'] = dict(row)
        
        # Dataset stats
        row = await conn.fetchrow("""
            SELECT COUNT(*) as total,
                   COUNT(CASE WHEN status = 'active' THEN 1 END) as active
            FROM gis_core.datasets
        """)
        stats['datasets'] = dict(row)
        
        # Asset stats
        row = await conn.fetchrow("""
            SELECT COUNT(*) as total,
                   COUNT(CASE WHEN status = 'active' THEN 1 END) as active
            FROM gis_core.assets
        """)
        stats['assets'] = dict(row)
        
        # Feature stats
        row = await conn.fetchrow("""
            SELECT COUNT(*) as total
            FROM gis_core.asset_features
        """)
        stats['features'] = dict(row)
        
        # User stats
        row = await conn.fetchrow("""
            SELECT COUNT(*) as total
            FROM erp_core.users
        """)
        stats['users'] = dict(row)
        
        return stats
