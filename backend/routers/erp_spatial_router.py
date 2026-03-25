# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 🗺️ ERP-GIS SPATIAL INTEGRATION ROUTER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Connects ERP operational data to PostGIS spatial infrastructure
# 
# Integration Points:
#   - Assets → Spatial Markers
#   - Work Orders → Maintenance Events
#   - Projects → Spatial Boundaries
#   - Monitoring → Alert Markers
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import psycopg2
from psycopg2.extras import RealDictCursor
import json
import os

router = APIRouter(prefix="/api/v1/erp-spatial", tags=["ERP-GIS Integration"])

# ═══════════════════════════════════════════════════════════════
# DATABASE CONNECTION
# ═══════════════════════════════════════════════════════════════

def get_db_connection():
    """Get PostgreSQL connection with PostGIS"""
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        database=os.getenv("DB_NAME", "digital_employees"),
        user=os.getenv("DB_USER", "digital"),
        password=os.getenv("DB_PASSWORD", ""),
        cursor_factory=RealDictCursor
    )

# ═══════════════════════════════════════════════════════════════
# PYDANTIC MODELS
# ═══════════════════════════════════════════════════════════════

class SpatialPoint(BaseModel):
    latitude: float = Field(..., ge=-90, le=90, description="Latitude coordinate")
    longitude: float = Field(..., ge=-180, le=180, description="Longitude coordinate")

class AssetSpatialCreate(BaseModel):
    asset_id: int
    asset_name: str
    asset_type: str
    latitude: float
    longitude: float
    status: str = "active"
    health_score: Optional[float] = 100.0
    department: Optional[str] = None
    location: Optional[str] = None

class AssetSpatialUpdate(BaseModel):
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    status: Optional[str] = None
    health_score: Optional[float] = None

class WorkOrderSpatialLink(BaseModel):
    work_order_id: int
    asset_id: int
    work_order_type: str
    priority: str
    status: str

class ProjectBoundary(BaseModel):
    project_id: int
    project_name: str
    boundary_type: str  # 'polygon', 'line', 'point'
    coordinates: List[List[float]]  # GeoJSON style coordinates
    description: Optional[str] = None

class MonitoringEvent(BaseModel):
    event_type: str
    asset_id: int
    severity: str
    latitude: float
    longitude: float
    description: Optional[str] = None

class GeoJSONFeature(BaseModel):
    type: str = "Feature"
    geometry: Dict[str, Any]
    properties: Dict[str, Any]

class GeoJSONFeatureCollection(BaseModel):
    type: str = "FeatureCollection"
    features: List[GeoJSONFeature]

# ═══════════════════════════════════════════════════════════════
# 1. ASSET SPATIAL INTEGRATION
# ═══════════════════════════════════════════════════════════════

@router.post("/assets/spatial")
async def create_asset_spatial(asset: AssetSpatialCreate):
    """Create or update asset with spatial geometry in PostGIS"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        
        # Create workspace.assets table if not exists (with spatial support)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS workspace.assets (
                id SERIAL PRIMARY KEY,
                asset_id INTEGER UNIQUE NOT NULL,
                asset_name VARCHAR(300) NOT NULL,
                asset_type VARCHAR(100) NOT NULL,
                status VARCHAR(50) DEFAULT 'active',
                health_score DECIMAL(5,2) DEFAULT 100.0,
                department VARCHAR(200),
                location VARCHAR(300),
                latitude DECIMAL(10,7),
                longitude DECIMAL(11,7),
                geometry GEOMETRY(Point, 4326),
                properties JSONB DEFAULT '{}',
                created_at TIMESTAMPTZ DEFAULT NOW(),
                updated_at TIMESTAMPTZ DEFAULT NOW()
            );
            
            CREATE INDEX IF NOT EXISTS idx_assets_geometry ON workspace.assets USING GIST(geometry);
            CREATE INDEX IF NOT EXISTS idx_assets_asset_id ON workspace.assets(asset_id);
            CREATE INDEX IF NOT EXISTS idx_assets_health ON workspace.assets(health_score);
        """)
        
        # Insert or update asset with PostGIS geometry
        cur.execute("""
            INSERT INTO workspace.assets (
                asset_id, asset_name, asset_type, latitude, longitude,
                geometry, status, health_score, department, location
            ) VALUES (
                %s, %s, %s, %s, %s,
                ST_SetSRID(ST_MakePoint(%s, %s), 4326),
                %s, %s, %s, %s
            )
            ON CONFLICT (asset_id) DO UPDATE SET
                asset_name = EXCLUDED.asset_name,
                asset_type = EXCLUDED.asset_type,
                latitude = EXCLUDED.latitude,
                longitude = EXCLUDED.longitude,
                geometry = EXCLUDED.geometry,
                status = EXCLUDED.status,
                health_score = EXCLUDED.health_score,
                department = EXCLUDED.department,
                location = EXCLUDED.location,
                updated_at = NOW()
            RETURNING id, asset_id, ST_AsGeoJSON(geometry) as geom_json
        """, (
            asset.asset_id, asset.asset_name, asset.asset_type,
            asset.latitude, asset.longitude,
            asset.longitude, asset.latitude,  # ST_MakePoint(lon, lat)
            asset.status, asset.health_score, asset.department, asset.location
        ))
        
        result = cur.fetchone()
        conn.commit()
        
        return {
            "success": True,
            "id": result['id'],
            "asset_id": result['asset_id'],
            "geometry": json.loads(result['geom_json']),
            "message": "Asset spatial data created/updated successfully"
        }
        
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to create asset spatial data: {str(e)}")
    finally:
        conn.close()

@router.get("/assets/geojson")
async def get_assets_geojson(
    health_threshold: Optional[float] = Query(None, description="Filter by health score below threshold")
):
    """Get all assets as GeoJSON FeatureCollection with health-based styling"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        
        query = """
            SELECT 
                asset_id,
                asset_name,
                asset_type,
                status,
                health_score,
                department,
                location,
                latitude,
                longitude,
                ST_AsGeoJSON(geometry) as geom_json,
                created_at,
                updated_at
            FROM workspace.assets
            WHERE geometry IS NOT NULL
        """
        
        params = []
        if health_threshold is not None:
            query += " AND health_score < %s"
            params.append(health_threshold)
        
        query += " ORDER BY health_score ASC"
        
        cur.execute(query, params)
        assets = cur.fetchall()
        
        features = []
        for asset in assets:
            # Determine marker color based on health
            if asset['health_score'] >= 80:
                marker_color = "green"
                alert_level = "healthy"
            elif asset['health_score'] >= 50:
                marker_color = "yellow"
                alert_level = "warning"
            else:
                marker_color = "red"
                alert_level = "critical"
            
            features.append({
                "type": "Feature",
                "id": f"asset-{asset['asset_id']}",
                "geometry": json.loads(asset['geom_json']),
                "properties": {
                    "asset_id": asset['asset_id'],
                    "asset_name": asset['asset_name'],
                    "asset_type": asset['asset_type'],
                    "status": asset['status'],
                    "health_score": float(asset['health_score']) if asset['health_score'] else 100.0,
                    "department": asset['department'],
                    "location": asset['location'],
                    "marker_color": marker_color,
                    "alert_level": alert_level,
                    "latitude": float(asset['latitude']) if asset['latitude'] else None,
                    "longitude": float(asset['longitude']) if asset['longitude'] else None
                }
            })
        
        return {
            "type": "FeatureCollection",
            "features": features,
            "metadata": {
                "total_assets": len(features),
                "healthy": len([f for f in features if f['properties']['alert_level'] == 'healthy']),
                "warning": len([f for f in features if f['properties']['alert_level'] == 'warning']),
                "critical": len([f for f in features if f['properties']['alert_level'] == 'critical'])
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch assets: {str(e)}")
    finally:
        conn.close()

@router.get("/assets/{asset_id}")
async def get_asset_spatial(asset_id: int):
    """Get single asset with spatial data"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT 
                asset_id, asset_name, asset_type, status, health_score,
                department, location, latitude, longitude,
                ST_AsGeoJSON(geometry) as geom_json,
                created_at, updated_at
            FROM workspace.assets
            WHERE asset_id = %s
        """, (asset_id,))
        
        asset = cur.fetchone()
        if not asset:
            raise HTTPException(status_code=404, detail="Asset not found")
        
        return {
            "asset_id": asset['asset_id'],
            "asset_name": asset['asset_name'],
            "asset_type": asset['asset_type'],
            "status": asset['status'],
            "health_score": float(asset['health_score']) if asset['health_score'] else 100.0,
            "department": asset['department'],
            "location": asset['location'],
            "latitude": float(asset['latitude']) if asset['latitude'] else None,
            "longitude": float(asset['longitude']) if asset['longitude'] else None,
            "geometry": json.loads(asset['geom_json']) if asset['geom_json'] else None
        }
    finally:
        conn.close()

@router.put("/assets/{asset_id}/spatial")
async def update_asset_spatial(asset_id: int, update: AssetSpatialUpdate):
    """Update asset spatial location and properties"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        
        # Build dynamic UPDATE query
        updates = []
        params = []
        
        if update.latitude is not None and update.longitude is not None:
            updates.append("latitude = %s, longitude = %s, geometry = ST_SetSRID(ST_MakePoint(%s, %s), 4326)")
            params.extend([update.latitude, update.longitude, update.longitude, update.latitude])
        
        if update.status is not None:
            updates.append("status = %s")
            params.append(update.status)
        
        if update.health_score is not None:
            updates.append("health_score = %s")
            params.append(update.health_score)
        
        if not updates:
            raise HTTPException(status_code=400, detail="No fields to update")
        
        updates.append("updated_at = NOW()")
        params.append(asset_id)
        
        query = f"""
            UPDATE workspace.assets 
            SET {', '.join(updates)}
            WHERE asset_id = %s
            RETURNING asset_id, ST_AsGeoJSON(geometry) as geom_json
        """
        
        cur.execute(query, params)
        result = cur.fetchone()
        
        if not result:
            raise HTTPException(status_code=404, detail="Asset not found")
        
        conn.commit()
        return {
            "success": True,
            "asset_id": result['asset_id'],
            "geometry": json.loads(result['geom_json']) if result['geom_json'] else None
        }
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

# ═══════════════════════════════════════════════════════════════
# 2. MAINTENANCE WORK ORDERS SPATIAL INTEGRATION
# ═══════════════════════════════════════════════════════════════

@router.post("/work-orders/spatial-link")
async def link_work_order_spatial(link: WorkOrderSpatialLink):
    """Link work order to spatial asset"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        
        # Create work_orders_spatial table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS workspace.work_orders_spatial (
                id SERIAL PRIMARY KEY,
                work_order_id INTEGER NOT NULL,
                asset_id INTEGER NOT NULL,
                work_order_type VARCHAR(100),
                priority VARCHAR(50),
                status VARCHAR(50),
                geometry GEOMETRY(Point, 4326),
                created_at TIMESTAMPTZ DEFAULT NOW(),
                FOREIGN KEY (asset_id) REFERENCES workspace.assets(asset_id) ON DELETE CASCADE
            );
            
            CREATE INDEX IF NOT EXISTS idx_wo_spatial_geom ON workspace.work_orders_spatial USING GIST(geometry);
            CREATE INDEX IF NOT EXISTS idx_wo_spatial_asset ON workspace.work_orders_spatial(asset_id);
        """)
        
        # Insert work order spatial link (inherit geometry from asset)
        cur.execute("""
            INSERT INTO workspace.work_orders_spatial (
                work_order_id, asset_id, work_order_type, priority, status, geometry
            )
            SELECT %s, %s, %s, %s, %s, a.geometry
            FROM workspace.assets a
            WHERE a.asset_id = %s
            RETURNING id, ST_AsGeoJSON(geometry) as geom_json
        """, (
            link.work_order_id, link.asset_id, link.work_order_type,
            link.priority, link.status, link.asset_id
        ))
        
        result = cur.fetchone()
        conn.commit()
        
        return {
            "success": True,
            "id": result['id'],
            "work_order_id": link.work_order_id,
            "asset_id": link.asset_id,
            "geometry": json.loads(result['geom_json'])
        }
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@router.get("/work-orders/geojson")
async def get_work_orders_geojson(
    status: Optional[str] = Query(None, description="Filter by status")
):
    """Get all work orders as GeoJSON with asset locations"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        
        query = """
            SELECT 
                wo.work_order_id,
                wo.asset_id,
                wo.work_order_type,
                wo.priority,
                wo.status,
                a.asset_name,
                a.asset_type,
                a.health_score,
                ST_AsGeoJSON(wo.geometry) as geom_json,
                wo.created_at
            FROM workspace.work_orders_spatial wo
            JOIN workspace.assets a ON wo.asset_id = a.asset_id
            WHERE wo.geometry IS NOT NULL
        """
        
        params = []
        if status:
            query += " AND wo.status = %s"
            params.append(status)
        
        cur.execute(query, params)
        work_orders = cur.fetchall()
        
        features = []
        for wo in work_orders:
            # Color by priority
            color_map = {
                'critical': 'red',
                'high': 'orange',
                'normal': 'blue',
                'low': 'green'
            }
            
            features.append({
                "type": "Feature",
                "id": f"wo-{wo['work_order_id']}",
                "geometry": json.loads(wo['geom_json']),
                "properties": {
                    "work_order_id": wo['work_order_id'],
                    "asset_id": wo['asset_id'],
                    "asset_name": wo['asset_name'],
                    "asset_type": wo['asset_type'],
                    "work_order_type": wo['work_order_type'],
                    "priority": wo['priority'],
                    "status": wo['status'],
                    "marker_color": color_map.get(wo['priority'].lower(), 'blue'),
                    "health_score": float(wo['health_score']) if wo['health_score'] else 100.0
                }
            })
        
        return {
            "type": "FeatureCollection",
            "features": features,
            "metadata": {
                "total_work_orders": len(features)
            }
        }
    finally:
        conn.close()

# ═══════════════════════════════════════════════════════════════
# 3. PROJECT SPATIAL BOUNDARIES
# ═══════════════════════════════════════════════════════════════

@router.post("/projects/boundary")
async def create_project_boundary(boundary: ProjectBoundary):
    """Create spatial boundary for project (polygon, line, or point)"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        
        # Create project_boundaries table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS workspace.project_boundaries (
                id SERIAL PRIMARY KEY,
                project_id INTEGER UNIQUE NOT NULL,
                project_name VARCHAR(300),
                boundary_type VARCHAR(50),
                geometry GEOMETRY(Geometry, 4326),
                description TEXT,
                created_at TIMESTAMPTZ DEFAULT NOW(),
                updated_at TIMESTAMPTZ DEFAULT NOW()
            );
            
            CREATE INDEX IF NOT EXISTS idx_project_boundaries_geom ON workspace.project_boundaries USING GIST(geometry);
        """)
        
        # Convert GeoJSON coordinates to PostGIS geometry
        if boundary.boundary_type == 'polygon':
            # Coordinates: [[[lon, lat], [lon, lat], ...]]
            geom_creation = "ST_GeomFromGeoJSON(%s)"
            geojson = json.dumps({
                "type": "Polygon",
                "coordinates": boundary.coordinates
            })
        elif boundary.boundary_type == 'line':
            # Coordinates: [[lon, lat], [lon, lat], ...]
            geojson = json.dumps({
                "type": "LineString",
                "coordinates": boundary.coordinates
            })
            geom_creation = "ST_GeomFromGeoJSON(%s)"
        else:  # point
            # Coordinates: [lon, lat]
            geojson = json.dumps({
                "type": "Point",
                "coordinates": boundary.coordinates
            })
            geom_creation = "ST_GeomFromGeoJSON(%s)"
        
        cur.execute(f"""
            INSERT INTO workspace.project_boundaries (
                project_id, project_name, boundary_type, geometry, description
            ) VALUES (
                %s, %s, %s, {geom_creation}, %s
            )
            ON CONFLICT (project_id) DO UPDATE SET
                project_name = EXCLUDED.project_name,
                boundary_type = EXCLUDED.boundary_type,
                geometry = EXCLUDED.geometry,
                description = EXCLUDED.description,
                updated_at = NOW()
            RETURNING id, project_id, ST_AsGeoJSON(geometry) as geom_json
        """, (
            boundary.project_id, boundary.project_name, boundary.boundary_type,
            geojson, boundary.description
        ))
        
        result = cur.fetchone()
        conn.commit()
        
        return {
            "success": True,
            "id": result['id'],
            "project_id": result['project_id'],
            "geometry": json.loads(result['geom_json'])
        }
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@router.get("/projects/geojson")
async def get_projects_geojson():
    """Get all project boundaries as GeoJSON"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT 
                project_id, project_name, boundary_type,
                ST_AsGeoJSON(geometry) as geom_json,
                description, created_at
            FROM workspace.project_boundaries
            WHERE geometry IS NOT NULL
        """)
        
        projects = cur.fetchall()
        
        features = []
        for proj in projects:
            features.append({
                "type": "Feature",
                "id": f"project-{proj['project_id']}",
                "geometry": json.loads(proj['geom_json']),
                "properties": {
                    "project_id": proj['project_id'],
                    "project_name": proj['project_name'],
                    "boundary_type": proj['boundary_type'],
                    "description": proj['description']
                }
            })
        
        return {
            "type": "FeatureCollection",
            "features": features
        }
    finally:
        conn.close()

# ═══════════════════════════════════════════════════════════════
# 4. MONITORING EVENTS SPATIAL INTEGRATION
# ═══════════════════════════════════════════════════════════════

@router.post("/monitoring/event")
async def create_monitoring_event(event: MonitoringEvent):
    """Create spatial monitoring event/alert"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        
        # Ensure asset_events table exists
        cur.execute("""
            CREATE TABLE IF NOT EXISTS workspace.asset_events (
                event_id SERIAL PRIMARY KEY,
                asset_id INTEGER,
                event_type VARCHAR(100),
                severity VARCHAR(50),
                description TEXT,
                latitude DECIMAL(10,7),
                longitude DECIMAL(11,7),
                geometry GEOMETRY(Point, 4326),
                resolved BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMPTZ DEFAULT NOW(),
                FOREIGN KEY (asset_id) REFERENCES workspace.assets(asset_id) ON DELETE CASCADE
            );
            
            CREATE INDEX IF NOT EXISTS idx_asset_events_geom ON workspace.asset_events USING GIST(geometry);
            CREATE INDEX IF NOT EXISTS idx_asset_events_severity ON workspace.asset_events(severity);
        """)
        
        cur.execute("""
            INSERT INTO workspace.asset_events (
                asset_id, event_type, severity, description, latitude, longitude, geometry
            ) VALUES (
                %s, %s, %s, %s, %s, %s,
                ST_SetSRID(ST_MakePoint(%s, %s), 4326)
            )
            RETURNING event_id, ST_AsGeoJSON(geometry) as geom_json
        """, (
            event.asset_id, event.event_type, event.severity, event.description,
            event.latitude, event.longitude, event.longitude, event.latitude
        ))
        
        result = cur.fetchone()
        conn.commit()
        
        return {
            "success": True,
            "event_id": result['event_id'],
            "geometry": json.loads(result['geom_json'])
        }
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@router.get("/monitoring/events/geojson")
async def get_monitoring_events_geojson(
    severity: Optional[str] = Query(None, description="Filter by severity"),
    resolved: bool = Query(False, description="Show only unresolved events")
):
    """Get monitoring events as GeoJSON alert markers"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        
        query = """
            SELECT 
                e.event_id,
                e.asset_id,
                e.event_type,
                e.severity,
                e.description,
                e.resolved,
                a.asset_name,
                a.asset_type,
                ST_AsGeoJSON(e.geometry) as geom_json,
                e.created_at
            FROM workspace.asset_events e
            LEFT JOIN workspace.assets a ON e.asset_id = a.asset_id
            WHERE e.geometry IS NOT NULL
        """
        
        params = []
        if severity:
            query += " AND e.severity = %s"
            params.append(severity)
        if not resolved:
            query += " AND e.resolved = FALSE"
        
        query += " ORDER BY e.created_at DESC"
        
        cur.execute(query, params)
        events = cur.fetchall()
        
        features = []
        for evt in events:
            severity_colors = {
                'critical': 'red',
                'high': 'orange',
                'medium': 'yellow',
                'low': 'blue'
            }
            
            features.append({
                "type": "Feature",
                "id": f"event-{evt['event_id']}",
                "geometry": json.loads(evt['geom_json']),
                "properties": {
                    "event_id": evt['event_id'],
                    "asset_id": evt['asset_id'],
                    "asset_name": evt['asset_name'],
                    "asset_type": evt['asset_type'],
                    "event_type": evt['event_type'],
                    "severity": evt['severity'],
                    "description": evt['description'],
                    "resolved": evt['resolved'],
                    "marker_color": severity_colors.get(evt['severity'].lower(), 'gray'),
                    "timestamp": evt['created_at'].isoformat() if evt['created_at'] else None
                }
            })
        
        return {
            "type": "FeatureCollection",
            "features": features,
            "metadata": {
                "total_events": len(features),
                "critical": len([f for f in features if f['properties']['severity'] == 'critical']),
                "high": len([f for f in features if f['properties']['severity'] == 'high'])
            }
        }
    finally:
        conn.close()

# ═══════════════════════════════════════════════════════════════
# 5. COMMAND CENTER INTEGRATION
# ═══════════════════════════════════════════════════════════════

@router.get("/command-center/unified-geojson")
async def get_command_center_unified():
    """Get unified GeoJSON combining all spatial layers for Command Center"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        
        # Get all assets (FIXED: id instead of asset_id)
        cur.execute("""
            SELECT 
                'asset' as layer_type,
                id as feature_id,
                name as name,
                type as type,
                condition as status,
                100 as health_score,
                latitude,
                longitude
            FROM workspace.assets
            WHERE latitude IS NOT NULL AND longitude IS NOT NULL
        """)
        assets = cur.fetchall()
        
        # Get active work orders (DISABLED - table doesn't exist yet)
        work_orders = []
        # cur.execute("""
        #     SELECT 
        #         'work_order' as layer_type,
        #         wo.work_order_id as feature_id,
        #         a.asset_name as name,
        #         wo.work_order_type as type,
        #         wo.status,
        #         wo.priority,
        #         ST_AsGeoJSON(wo.geometry) as geom_json
        #     FROM workspace.work_orders_spatial wo
        #     JOIN workspace.assets a ON wo.asset_id = a.asset_id
        #     WHERE wo.geometry IS NOT NULL AND wo.status != 'completed'
        # """)
        # work_orders = cur.fetchall()
        
        # Get unresolved events (DISABLED - table doesn't exist yet)
        events = []
        # cur.execute("""
        #     SELECT 
        #         'event' as layer_type,
        #         event_id as feature_id,
        #         event_type as name,
        #         severity as type,
        #         'active' as status,
        #         ST_AsGeoJSON(geometry) as geom_json
        #     FROM workspace.asset_events
        #     WHERE geometry IS NOT NULL AND resolved = FALSE
        # """)
        # events = cur.fetchall()
        
        # Get project boundaries (if exist) - DISABLED for now
        projects_boundaries = []
        # cur.execute("""
        #     SELECT 
        #         'project' as layer_type,
        #         project_id as feature_id,
        #         project_name as name,
        #         boundary_type as type,
        #         'active' as status,
        #         ST_AsGeoJSON(geometry) as geom_json
        #     FROM workspace.project_boundaries
        #     WHERE geometry IS NOT NULL
        # """)
        # projects_boundaries = cur.fetchall()
        
        # Also get projects with coordinates (NEW - from workspace.projects)
        cur.execute("""
            SELECT 
                'project' as layer_type,
                id as feature_id,
                name as name,
                status,
                budget,
                location_name,
                latitude,
                longitude
            FROM workspace.projects
            WHERE latitude IS NOT NULL AND longitude IS NOT NULL
        """)
        projects_direct = cur.fetchall()
        
        # Combine all features
        features = []
        
        for asset in assets:
            health = float(asset['health_score']) if asset['health_score'] else 100.0
            features.append({
                "type": "Feature",
                "id": f"asset-{asset['feature_id']}",
                "geometry": {
                    "type": "Point",
                    "coordinates": [float(asset['longitude']), float(asset['latitude'])]
                },
                "properties": {
                    "layer": "assets",
                    "id": asset['feature_id'],
                    "name": asset['name'],
                    "type": asset['type'],
                    "status": asset['status'],
                    "health_score": health,
                    "marker_color": "green" if health >= 80 else "yellow" if health >= 50 else "red"
                }
            })
        
        for wo in work_orders:
            features.append({
                "type": "Feature",
                "id": f"wo-{wo['feature_id']}",
                "geometry": json.loads(wo['geom_json']),
                "properties": {
                    "layer": "maintenance",
                    "id": wo['feature_id'],
                    "name": wo['name'],
                    "type": wo['type'],
                    "status": wo['status'],
                    "priority": wo.get('priority', 'normal'),
                    "marker_color": "orange"
                }
            })
        
        for evt in events:
            features.append({
                "type": "Feature",
                "id": f"event-{evt['feature_id']}",
                "geometry": json.loads(evt['geom_json']),
                "properties": {
                    "layer": "alerts",
                    "id": evt['feature_id'],
                    "name": evt['name'],
                    "severity": evt['type'],
                    "status": "alert",
                    "marker_color": "red"
                }
            })
        
        for proj in projects_boundaries:
            features.append({
                "type": "Feature",
                "id": f"project-boundary-{proj['feature_id']}",
                "geometry": json.loads(proj['geom_json']),
                "properties": {
                    "layer": "projects",
                    "id": proj['feature_id'],
                    "name": proj['name'],
                    "type": proj['type'],
                    "fill_color": "blue",
                    "fill_opacity": 0.2
                }
            })
        
        # Add projects with direct coordinates (NEW)
        for proj in projects_direct:
            features.append({
                "type": "Feature",
                "id": f"project-{proj['feature_id']}",
                "geometry": {
                    "type": "Point",
                    "coordinates": [float(proj['longitude']), float(proj['latitude'])]
                },
                "properties": {
                    "layer": "projects",
                    "id": proj['feature_id'],
                    "name": proj['name'],
                    "status": proj['status'],
                    "budget": float(proj['budget']) if proj['budget'] else 0,
                    "location_name": proj['location_name'],
                    "marker_color": "#3b82f6" if proj['status'] == 'active' else "#6b7280"
                }
            })
        
        return {
            "type": "FeatureCollection",
            "features": features,
            "metadata": {
                "total_features": len(features),
                "assets": len(assets),
                "work_orders": len(work_orders),
                "events": len(events),
                "projects": len(projects_boundaries) + len(projects_direct),
                "projects_boundaries": len(projects_boundaries),
                "projects_coordinates": len(projects_direct)
            }
        }
        
    finally:
        conn.close()

# ═══════════════════════════════════════════════════════════════
# 6. BIDIRECTIONAL NAVIGATION SUPPORT
# ═══════════════════════════════════════════════════════════════

@router.get("/navigation/asset-to-map/{asset_id}")
async def navigate_asset_to_map(asset_id: int):
    """Get map coordinates and zoom level for ERP asset → map navigation"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT latitude, longitude, asset_name, asset_type, health_score
            FROM workspace.assets
            WHERE asset_id = %s
        """, (asset_id,))
        
        asset = cur.fetchone()
        if not asset:
            raise HTTPException(status_code=404, detail="Asset not found")
        
        return {
            "asset_id": asset_id,
            "asset_name": asset['asset_name'],
            "asset_type": asset['asset_type'],
            "center": {
                "latitude": float(asset['latitude']) if asset['latitude'] else None,
                "longitude": float(asset['longitude']) if asset['longitude'] else None
            },
            "zoom": 16,  # Street level
            "health_score": float(asset['health_score']) if asset['health_score'] else 100.0,
            "map_url": f"/dashboard/gis-sovereignty/command-center?asset={asset_id}"
        }
    finally:
        conn.close()

@router.get("/navigation/map-to-asset")
async def navigate_map_to_asset(
    latitude: float = Query(..., description="Click latitude"),
    longitude: float = Query(..., description="Click longitude"),
    radius: float = Query(100, description="Search radius in meters")
):
    """Find nearest asset for map → ERP navigation"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        
        # Find nearest asset within radius using ST_DWithin
        cur.execute("""
            SELECT 
                asset_id,
                asset_name,
                asset_type,
                status,
                health_score,
                latitude,
                longitude,
                ST_Distance(
                    geometry::geography,
                    ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography
                ) as distance_meters
            FROM workspace.assets
            WHERE ST_DWithin(
                geometry::geography,
                ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography,
                %s
            )
            ORDER BY distance_meters ASC
            LIMIT 1
        """, (longitude, latitude, longitude, latitude, radius))
        
        asset = cur.fetchone()
        
        if not asset:
            return {
                "found": False,
                "message": "No asset found within specified radius"
            }
        
        return {
            "found": True,
            "asset_id": asset['asset_id'],
            "asset_name": asset['asset_name'],
            "asset_type": asset['asset_type'],
            "status": asset['status'],
            "health_score": float(asset['health_score']) if asset['health_score'] else 100.0,
            "distance_meters": float(asset['distance_meters']),
            "erp_url": f"/dashboard/admin-gateway/assets/registry?highlight={asset['asset_id']}"
        }
    finally:
        conn.close()
