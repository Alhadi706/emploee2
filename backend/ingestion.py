"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔄 DATA INGESTION MODULE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Controlled multi-source data entry with validation and audit tracking

Core Rules:
  - All data MUST link to a project (erp_core.projects)
  - All data MUST be tracked (source_type, source_reference, ingested_by)
  - All ingestion MUST be audited
  - No data stored in RAM (direct to PostgreSQL)
  
Supported Sources:
  - MANUAL: API endpoint submission
  - FILE_CSV: CSV/Excel tabular data
  - FILE_GIS: Shapefile/GeoJSON/KML/KMZ
  - API: External API integration
  - SATELLITE: Future satellite imagery analysis
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncpg
import json
import logging
from typing import Optional, List, Dict, Any, Tuple
from enum import Enum
from datetime import datetime
from io import BytesIO
import pandas as pd
from shapely.geometry import shape, Point, LineString, Polygon, mapping
from shapely import wkt
from shapely.ops import transform
import geopandas as gpd

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENUMS & TYPES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class SourceType(str, Enum):
    """Data ingestion source types"""
    MANUAL = "manual"
    FILE_CSV = "file_csv"
    FILE_EXCEL = "file_excel"
    FILE_SHAPEFILE = "file_shapefile"
    FILE_GEOJSON = "file_geojson"
    FILE_KML = "file_kml"
    FILE_KMZ = "file_kmz"
    API = "api"
    SATELLITE = "satellite"


class GeometryType(str, Enum):
    """Supported geometry types"""
    POINT = "Point"
    LINESTRING = "LineString"
    POLYGON = "Polygon"
    MULTIPOINT = "MultiPoint"
    MULTILINESTRING = "MultiLineString"
    MULTIPOLYGON = "MultiPolygon"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SCHEMA INITIALIZATION - ADD SOURCE TRACKING
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def add_source_tracking_columns(pool: asyncpg.Pool):
    """Add source tracking columns to existing tables"""
    async with pool.acquire() as conn:
        # Add to gis_core.datasets
        await conn.execute("""
            ALTER TABLE gis_core.datasets 
            ADD COLUMN IF NOT EXISTS source_type VARCHAR(50),
            ADD COLUMN IF NOT EXISTS source_reference VARCHAR(500),
            ADD COLUMN IF NOT EXISTS ingested_by VARCHAR(255),
            ADD COLUMN IF NOT EXISTS ingestion_timestamp TIMESTAMP DEFAULT NOW();
            
            CREATE INDEX IF NOT EXISTS idx_datasets_source_type ON gis_core.datasets(source_type);
        """)
        
        # Add to gis_core.assets
        await conn.execute("""
            ALTER TABLE gis_core.assets 
            ADD COLUMN IF NOT EXISTS source_type VARCHAR(50),
            ADD COLUMN IF NOT EXISTS source_reference VARCHAR(500),
            ADD COLUMN IF NOT EXISTS ingested_by VARCHAR(255),
            ADD COLUMN IF NOT EXISTS ingestion_timestamp TIMESTAMP DEFAULT NOW();
            
            CREATE INDEX IF NOT EXISTS idx_assets_source_type ON gis_core.assets(source_type);
        """)
        
        logger.info("✅ Source tracking columns added to gis_core tables")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# VALIDATION FUNCTIONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def validate_project_exists(pool: asyncpg.Pool, project_id: int) -> bool:
    """Verify project exists and is active (checks workspace.projects — canonical grounded table)"""
    async with pool.acquire() as conn:
        # Primary check: workspace.projects (canonical grounded table)
        result = await conn.fetchval("""
            SELECT EXISTS(
                SELECT 1 FROM workspace.projects 
                WHERE id::text = $1::text AND deleted_at IS NULL
            )
        """, str(project_id))
        return bool(result)


def validate_geometry(geom_wkt: str) -> Tuple[bool, Optional[str], Optional[Dict]]:
    """
    Validate WKT geometry string
    Returns: (is_valid, geometry_type, geojson)
    """
    try:
        geom = wkt.loads(geom_wkt)
        if not geom.is_valid:
            return False, None, None
        
        geom_type = geom.geom_type
        geojson = mapping(geom)
        return True, geom_type, geojson
    except Exception as e:
        logger.error(f"❌ Invalid geometry: {e}")
        return False, None, None


def validate_coordinates(lat: float, lon: float) -> bool:
    """Validate latitude/longitude ranges"""
    return -90 <= lat <= 90 and -180 <= lon <= 180


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MANUAL DATA ENTRY
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def ingest_manual_feature(
    pool: asyncpg.Pool,
    project_id: int,
    user_id: str,
    asset_name: str,
    geometry_wkt: str,
    asset_category: str = None,
    metadata: Dict = None,
    description: str = None
) -> Dict[str, Any]:
    """
    Ingest a single feature via manual API entry
    
    Returns:
        {
            "asset_id": int,
            "feature_id": int,
            "geometry_type": str,
            "source_reference": str
        }
    """
    # Validate project exists
    if not await validate_project_exists(pool, project_id):
        raise ValueError(f"Project {project_id} does not exist or is inactive")
    
    # Validate geometry
    is_valid, geom_type, geojson = validate_geometry(geometry_wkt)
    if not is_valid:
        raise ValueError("Invalid geometry provided")
    
    # Generate source reference
    source_ref = f"manual_api_{user_id}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
    
    async with pool.acquire() as conn:
        # Create dataset (if not exists for this manual session)
        dataset_id = await conn.fetchval("""
            INSERT INTO gis_core.datasets 
            (user_id, project_id, dataset_name, file_type, feature_count, 
             source_type, source_reference, ingested_by)
            VALUES ($1, $2, $3, $4, 1, $5, $6, $7)
            RETURNING id
        """, user_id, project_id, f"Manual Entry - {asset_name}", "manual", 
            SourceType.MANUAL.value, source_ref, user_id)
        
        # Calculate centroid
        geom_obj = wkt.loads(geometry_wkt)
        centroid = geom_obj.centroid
        
        # Create asset
        asset_id = await conn.fetchval("""
            INSERT INTO gis_core.assets 
            (dataset_id, project_id, asset_name, asset_type, asset_category, 
             description, feature_count, centroid_lat, centroid_lon, metadata,
             source_type, source_reference, ingested_by)
            VALUES ($1, $2, $3, $4, $5, $6, 1, $7, $8, $9, $10, $11, $12)
            RETURNING id
        """, dataset_id, project_id, asset_name, geom_type, asset_category,
            description, centroid.y, centroid.x, json.dumps(metadata or {}),
            SourceType.MANUAL.value, source_ref, user_id)
        
        # Insert geometry feature
        feature_id = await conn.fetchval("""
            INSERT INTO gis_core.asset_features 
            (asset_id, feature_index, geometry, properties)
            VALUES ($1, 0, ST_GeomFromText($2, 4326), $3)
            RETURNING id
        """, asset_id, geometry_wkt, json.dumps(metadata or {}))
        
        logger.info(f"✅ Manual feature ingested: asset_id={asset_id}, feature_id={feature_id}")
        
        return {
            "asset_id": asset_id,
            "feature_id": feature_id,
            "dataset_id": dataset_id,
            "geometry_type": geom_type,
            "source_reference": source_ref,
            "ingested_at": datetime.utcnow().isoformat()
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CSV/EXCEL INGESTION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def ingest_csv_file(
    pool: asyncpg.Pool,
    project_id: int,
    user_id: str,
    file_content: bytes,
    filename: str,
    lat_column: str = "latitude",
    lon_column: str = "longitude",
    name_column: str = "name",
    category_column: str = None
) -> Dict[str, Any]:
    """
    Ingest CSV/Excel file with point locations
    
    Expected columns: latitude, longitude, name, [optional: category, description, etc.]
    
    Returns:
        {
            "dataset_id": int,
            "features_ingested": int,
            "features_failed": int,
            "source_reference": str
        }
    """
    # Validate project
    if not await validate_project_exists(pool, project_id):
        raise ValueError(f"Project {project_id} does not exist or is inactive")
    
    # Parse file
    try:
        if filename.endswith('.csv'):
            df = pd.read_csv(BytesIO(file_content))
            file_type = SourceType.FILE_CSV.value
        elif filename.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(BytesIO(file_content))
            file_type = SourceType.FILE_EXCEL.value
        else:
            raise ValueError("Unsupported file format. Use CSV or Excel.")
    except Exception as e:
        raise ValueError(f"Failed to parse file: {e}")
    
    # Validate required columns
    if lat_column not in df.columns or lon_column not in df.columns:
        raise ValueError(f"Missing required columns: {lat_column}, {lon_column}")
    
    # Generate source reference
    source_ref = f"file_{filename}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
    
    # Create dataset
    async with pool.acquire() as conn:
        dataset_id = await conn.fetchval("""
            INSERT INTO gis_core.datasets 
            (user_id, project_id, dataset_name, filename, file_type, feature_count,
             source_type, source_reference, ingested_by)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            RETURNING id
        """, user_id, project_id, f"CSV Import - {filename}", filename, file_type,
            len(df), file_type, source_ref, user_id)
        
        features_ingested = 0
        features_failed = 0
        
        # Group by name to create assets
        if name_column in df.columns:
            grouped = df.groupby(name_column)
        else:
            # Create single asset for all points
            grouped = [(filename, df)]
        
        for asset_name, group_df in grouped:
            try:
                # Calculate bounds
                min_lat = group_df[lat_column].min()
                max_lat = group_df[lat_column].max()
                min_lon = group_df[lon_column].min()
                max_lon = group_df[lon_column].max()
                centroid_lat = group_df[lat_column].mean()
                centroid_lon = group_df[lon_column].mean()
                
                # Get category if exists
                category = None
                if category_column and category_column in group_df.columns:
                    category = str(group_df[category_column].iloc[0])
                
                # Create asset
                asset_id = await conn.fetchval("""
                    INSERT INTO gis_core.assets 
                    (dataset_id, project_id, asset_name, asset_type, asset_category,
                     feature_count, centroid_lat, centroid_lon, bounds,
                     source_type, source_reference, ingested_by)
                    VALUES ($1, $2, $3, 'Point', $4, $5, $6, $7, $8, $9, $10, $11)
                    RETURNING id
                """, dataset_id, project_id, str(asset_name), category, len(group_df),
                    centroid_lat, centroid_lon, 
                    json.dumps({
                        "min_lat": float(min_lat), "max_lat": float(max_lat),
                        "min_lon": float(min_lon), "max_lon": float(max_lon)
                    }),
                    file_type, source_ref, user_id)
                
                # Insert features
                for idx, row in group_df.iterrows():
                    try:
                        lat = float(row[lat_column])
                        lon = float(row[lon_column])
                        
                        if not validate_coordinates(lat, lon):
                            features_failed += 1
                            continue
                        
                        # Build properties from all columns
                        properties = row.to_dict()
                        
                        await conn.execute("""
                            INSERT INTO gis_core.asset_features 
                            (asset_id, feature_index, geometry, properties)
                            VALUES ($1, $2, ST_SetSRID(ST_MakePoint($3, $4), 4326), $5)
                        """, asset_id, int(idx), lon, lat, json.dumps(properties, default=str))
                        
                        features_ingested += 1
                    except Exception as e:
                        logger.warning(f"⚠️ Failed to insert feature at row {idx}: {e}")
                        features_failed += 1
            
            except Exception as e:
                logger.error(f"❌ Failed to process asset '{asset_name}': {e}")
                features_failed += len(group_df)
        
        logger.info(f"✅ CSV ingestion complete: {features_ingested} features, {features_failed} failed")
        
        return {
            "dataset_id": dataset_id,
            "features_ingested": features_ingested,
            "features_failed": features_failed,
            "source_reference": source_ref,
            "ingested_at": datetime.utcnow().isoformat()
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# GIS FILE INGESTION (Shapefile, GeoJSON, KML/KMZ)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def ingest_geojson(
    pool: asyncpg.Pool,
    project_id: int,
    user_id: str,
    file_content: bytes,
    filename: str
) -> Dict[str, Any]:
    """
    Ingest GeoJSON file with geometries
    
    Returns:
        {
            "dataset_id": int,
            "assets_created": int,
            "features_ingested": int,
            "source_reference": str
        }
    """
    # Validate project
    if not await validate_project_exists(pool, project_id):
        raise ValueError(f"Project {project_id} does not exist or is inactive")
    
    # Parse GeoJSON
    try:
        geojson_data = json.loads(file_content.decode('utf-8'))
        
        if geojson_data.get('type') == 'FeatureCollection':
            features = geojson_data.get('features', [])
        elif geojson_data.get('type') == 'Feature':
            features = [geojson_data]
        else:
            raise ValueError("Invalid GeoJSON: must be Feature or FeatureCollection")
    except Exception as e:
        raise ValueError(f"Failed to parse GeoJSON: {e}")
    
    # Generate source reference
    source_ref = f"geojson_{filename}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
    
    async with pool.acquire() as conn:
        # Create dataset
        dataset_id = await conn.fetchval("""
            INSERT INTO gis_core.datasets 
            (user_id, project_id, dataset_name, filename, file_type, feature_count,
             source_type, source_reference, ingested_by)
            VALUES ($1, $2, $3, $4, 'geojson', $5, $6, $7, $8)
            RETURNING id
        """, user_id, project_id, f"GeoJSON - {filename}", filename, len(features),
            SourceType.FILE_GEOJSON.value, source_ref, user_id)
        
        # Group features by geometry type and properties
        assets_created = 0
        features_ingested = 0
        
        # Process each feature
        for idx, feature in enumerate(features):
            try:
                geometry = feature.get('geometry')
                properties = feature.get('properties', {})
                
                if not geometry:
                    continue
                
                geom_type = geometry.get('type')
                
                # Convert to Shapely geometry
                geom_obj = shape(geometry)
                centroid = geom_obj.centroid
                
                # Determine asset name
                asset_name = properties.get('name') or properties.get('Name') or f"Feature_{idx}"
                category = properties.get('category') or properties.get('type')
                
                # Create asset per feature (can be optimized to group similar features)
                asset_id = await conn.fetchval("""
                    INSERT INTO gis_core.assets 
                    (dataset_id, project_id, asset_name, asset_type, asset_category,
                     feature_count, centroid_lat, centroid_lon, metadata,
                     source_type, source_reference, ingested_by)
                    VALUES ($1, $2, $3, $4, $5, 1, $6, $7, $8, $9, $10, $11)
                    RETURNING id
                """, dataset_id, project_id, asset_name, geom_type, category,
                    centroid.y, centroid.x, json.dumps(properties),
                    SourceType.FILE_GEOJSON.value, source_ref, user_id)
                
                # Insert feature geometry
                await conn.execute("""
                    INSERT INTO gis_core.asset_features 
                    (asset_id, feature_index, geometry, properties)
                    VALUES ($1, $2, ST_GeomFromGeoJSON($3), $4)
                """, asset_id, idx, json.dumps(geometry), json.dumps(properties))
                
                assets_created += 1
                features_ingested += 1
            
            except Exception as e:
                logger.warning(f"⚠️ Failed to ingest feature {idx}: {e}")
        
        logger.info(f"✅ GeoJSON ingestion: {assets_created} assets, {features_ingested} features")
        
        return {
            "dataset_id": dataset_id,
            "assets_created": assets_created,
            "features_ingested": features_ingested,
            "source_reference": source_ref,
            "ingested_at": datetime.utcnow().isoformat()
        }


async def ingest_kml_kmz(
    pool: asyncpg.Pool,
    project_id: int,
    user_id: str,
    file_content: bytes,
    filename: str
) -> Dict[str, Any]:
    """
    Ingest KML/KMZ file using existing parser
    
    Note: Leverages brain/kml_kmz_parser.py for parsing
    """
    from brain.kml_kmz_parser import KMLKMZParser
    
    # Validate project
    if not await validate_project_exists(pool, project_id):
        raise ValueError(f"Project {project_id} does not exist or is inactive")
    
    # Parse KML/KMZ
    parser = KMLKMZParser()
    parsed_data = parser.process_file(file_content, filename)
    
    if not parsed_data.get('success'):
        raise ValueError(f"KML/KMZ parsing failed: {parsed_data.get('error')}")
    
    # Extract features
    features = parsed_data.get('features', [])
    
    # Generate source reference
    source_type = SourceType.FILE_KMZ if filename.endswith('.kmz') else SourceType.FILE_KML
    source_ref = f"kml_{filename}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
    
    async with pool.acquire() as conn:
        # Create dataset
        dataset_id = await conn.fetchval("""
            INSERT INTO gis_core.datasets 
            (user_id, project_id, dataset_name, filename, file_type, feature_count,
             metadata, source_type, source_reference, ingested_by)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
            RETURNING id
        """, user_id, project_id, f"KML Import - {filename}", filename, 
            source_type.value, len(features), 
            json.dumps(parsed_data.get('metadata', {})),
            source_type.value, source_ref, user_id)
        
        assets_created = 0
        features_ingested = 0
        
        # Process placemarks
        for idx, feature in enumerate(features):
            try:
                geometry = feature.get('geometry')
                properties = feature.get('properties', {})
                
                if not geometry:
                    continue
                
                # Create asset
                asset_name = properties.get('name', f"Placemark_{idx}")
                geom_type = geometry.get('type', 'Point')
                
                # Calculate centroid from geometry
                coords = geometry.get('coordinates', [])
                if geom_type == 'Point':
                    centroid_lon, centroid_lat = coords[0], coords[1] if len(coords) >= 2 else (0, 0)
                else:
                    # For LineString/Polygon, calculate from coordinate array
                    centroid_lon = sum(c[0] for c in coords) / len(coords) if coords else 0
                    centroid_lat = sum(c[1] for c in coords) / len(coords) if coords else 0
                
                asset_id = await conn.fetchval("""
                    INSERT INTO gis_core.assets 
                    (dataset_id, project_id, asset_name, asset_type, description,
                     feature_count, centroid_lat, centroid_lon, metadata,
                     source_type, source_reference, ingested_by)
                    VALUES ($1, $2, $3, $4, $5, 1, $6, $7, $8, $9, $10, $11)
                    RETURNING id
                """, dataset_id, project_id, asset_name, geom_type, 
                    properties.get('description', ''),
                    centroid_lat, centroid_lon, json.dumps(properties),
                    source_type.value, source_ref, user_id)
                
                # Insert feature
                await conn.execute("""
                    INSERT INTO gis_core.asset_features 
                    (asset_id, feature_index, geometry, properties)
                    VALUES ($1, $2, ST_GeomFromGeoJSON($3), $4)
                """, asset_id, idx, json.dumps(geometry), json.dumps(properties))
                
                assets_created += 1
                features_ingested += 1
            
            except Exception as e:
                logger.warning(f"⚠️ Failed to ingest KML feature {idx}: {e}")
        
        logger.info(f"✅ KML/KMZ ingestion: {assets_created} assets, {features_ingested} features")
        
        return {
            "dataset_id": dataset_id,
            "assets_created": assets_created,
            "features_ingested": features_ingested,
            "source_reference": source_ref,
            "ingested_at": datetime.utcnow().isoformat()
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# AUDIT & TRACKING QUERIES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def get_ingestion_history(
    pool: asyncpg.Pool,
    project_id: int = None,
    user_id: str = None,
    source_type: SourceType = None,
    limit: int = 100
) -> List[Dict[str, Any]]:
    """Get ingestion history from workspace.ingestion_audit (grounded brain table)"""
    async with pool.acquire() as conn:
        query = """
            SELECT ia.id, ia.batch_id, ia.tenant_id, ia.project_id,
                   ia.layer_id, ia.source_file, ia.source_format,
                   ia.features_parsed, ia.features_inserted, ia.features_failed,
                   ia.grounded, ia.status, ia.uploaded_by, ia.created_at
            FROM workspace.ingestion_audit ia
            WHERE 1=1
        """
        params = []
        param_idx = 1
        
        if project_id:
            query += f" AND ia.project_id = ${param_idx}"
            params.append(str(project_id))
            param_idx += 1
        
        if user_id:
            query += f" AND ia.uploaded_by = ${param_idx}"
            params.append(user_id)
            param_idx += 1
        
        if source_type:
            query += f" AND ia.source_format = ${param_idx}"
            params.append(source_type.value)
            param_idx += 1
        
        query += f" ORDER BY ia.created_at DESC LIMIT ${param_idx}"
        params.append(limit)
        
        rows = await conn.fetch(query, *params)
        return [dict(row) for row in rows]


async def get_ingestion_statistics(pool: asyncpg.Pool) -> Dict[str, Any]:
    """Get overall ingestion statistics from workspace.ingestion_audit (grounded brain table)"""
    async with pool.acquire() as conn:
        # Total ingestions by source format
        source_stats = await conn.fetch("""
            SELECT source_format, COUNT(*) as count,
                   SUM(features_inserted) as total_features
            FROM workspace.ingestion_audit
            WHERE source_format IS NOT NULL
            GROUP BY source_format
            ORDER BY count DESC
        """)
        
        # Recent ingestions (last 24 hours)
        recent_count = await conn.fetchval("""
            SELECT COUNT(*) FROM workspace.ingestion_audit
            WHERE created_at > NOW() - INTERVAL '24 hours'
        """)
        
        # Total features ingested
        total_features = await conn.fetchval("""
            SELECT SUM(features_inserted) FROM workspace.ingestion_audit
        """)
        
        # Brain-grounded count
        grounded_count = await conn.fetchval("""
            SELECT COUNT(*) FROM workspace.assets
            WHERE deleted_at IS NULL AND tenant_id IS NOT NULL
        """)
        
        return {
            "by_source_format": [dict(row) for row in source_stats],
            "recent_24h": recent_count or 0,
            "total_features_ingested": total_features or 0,
            "grounded_assets_count": grounded_count or 0
        }
