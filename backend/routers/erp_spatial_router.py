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
import logging

try:
    from spatial_bridge import install_spatial_bridge
except Exception:
    install_spatial_bridge = None

router = APIRouter(prefix="/api/v1/erp-spatial", tags=["ERP-GIS Integration"])
logger = logging.getLogger(__name__)
_SPATIAL_BRIDGE_READY = False


def ensure_spatial_bridge_installed(conn) -> None:
    """Install spatial bridge triggers once per process; fail-safe if unavailable."""
    global _SPATIAL_BRIDGE_READY
    if _SPATIAL_BRIDGE_READY:
        return
    if install_spatial_bridge is None:
        logger.warning("Spatial Bridge installer module not available")
        return
    install_spatial_bridge(conn)
    _SPATIAL_BRIDGE_READY = True

# ═══════════════════════════════════════════════════════════════
# DATABASE CONNECTION
# ═══════════════════════════════════════════════════════════════

def get_db_connection():
    """Get PostgreSQL connection with PostGIS"""
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5433")),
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
    health_threshold: Optional[float] = Query(None, description="Filter by health score below threshold"),
    tenant_id: Optional[str] = Query(None, description="Tenant ID for scoped query"),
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
                department_owner AS department,
                '' AS location,
                ST_X(ST_Centroid(geometry)) AS longitude,
                ST_Y(ST_Centroid(geometry)) AS latitude,
                ST_AsGeoJSON(geometry) as geom_json,
                created_at
            FROM workspace.assets
            WHERE geometry IS NOT NULL
        """
        
        params = []
        if tenant_id:
            query += " AND tenant_id = %s"
            params.append(tenant_id)
        if health_threshold is not None:
            query += " AND health_score < %s"
            params.append(health_threshold)
        
        query += " ORDER BY health_score ASC LIMIT 500"
        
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
                department_owner AS department, '' AS location,
                ST_Y(ST_Centroid(geometry)) AS latitude,
                ST_X(ST_Centroid(geometry)) AS longitude,
                ST_AsGeoJSON(geometry) as geom_json,
                created_at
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
    tenant_id: Optional[str] = Query(None, description="Tenant UUID"),
    status: Optional[str] = Query(None, description="Filter by status")
):
    """Get work orders as GeoJSON — uses project location since work_orders lacks geometry"""
    if not tenant_id:
        raise HTTPException(status_code=400, detail="tenant_id is required")
    conn = get_db_connection()
    try:
        cur = conn.cursor()

        query = """
            SELECT
                wo.id,
                wo.work_order_number,
                wo.title,
                wo.title_ar,
                wo.work_type,
                wo.priority,
                wo.status,
                wo.scheduled_date,
                wo.estimated_cost,
                p.id        AS project_id,
                p.name      AS project_name,
                p.latitude  AS lat,
                p.longitude AS lon,
                CASE
                    WHEN p.geometry IS NOT NULL
                        THEN ST_AsGeoJSON(p.geometry)
                    WHEN p.latitude IS NOT NULL AND p.longitude IS NOT NULL
                        THEN ST_AsGeoJSON(ST_SetSRID(ST_MakePoint(p.longitude::float, p.latitude::float), 4326))
                    ELSE NULL
                END AS geom_json
            FROM workspace.work_orders wo
            JOIN workspace.projects p ON wo.project_id = p.id
            WHERE p.tenant_id = %s
              AND p.deleted_at IS NULL
              AND (p.geometry IS NOT NULL OR (p.latitude IS NOT NULL AND p.longitude IS NOT NULL))
        """

        params: list = [tenant_id]
        if status:
            query += " AND wo.status = %s"
            params.append(status)

        cur.execute(query, params)
        work_orders = cur.fetchall()

        color_map = {'critical': 'red', 'high': 'orange', 'normal': 'blue', 'low': 'green'}

        features = []
        for wo in work_orders:
            if not wo['geom_json']:
                continue
            features.append({
                "type": "Feature",
                "id": f"wo-{wo['id']}",
                "geometry": json.loads(wo['geom_json']),
                "properties": {
                    "id": wo['id'],
                    "work_order_number": wo['work_order_number'],
                    "title": wo['title'],
                    "title_ar": wo['title_ar'],
                    "work_type": wo['work_type'],
                    "priority": wo['priority'],
                    "status": wo['status'],
                    "scheduled_date": wo['scheduled_date'].isoformat() if wo['scheduled_date'] else None,
                    "estimated_cost": float(wo['estimated_cost']) if wo['estimated_cost'] else 0,
                    "project_id": wo['project_id'],
                    "project_name": wo['project_name'],
                    "marker_color": color_map.get((wo['priority'] or 'normal').lower(), 'blue')
                }
            })

        return {
            "type": "FeatureCollection",
            "features": features,
            "metadata": {"total_work_orders": len(features), "tenant_id": tenant_id}
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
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
async def get_projects_geojson(
    tenant_id: Optional[str] = Query(None, description="Tenant UUID")
):
    """Get all projects as GeoJSON — queries workspace.projects directly"""
    if not tenant_id:
        raise HTTPException(status_code=400, detail="tenant_id is required")
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT
                id,
                name,
                status,
                budget,
                start_date,
                end_date,
                latitude,
                longitude,
                CASE
                    WHEN geometry IS NOT NULL
                        THEN ST_AsGeoJSON(geometry)
                    WHEN latitude IS NOT NULL AND longitude IS NOT NULL
                        THEN ST_AsGeoJSON(ST_SetSRID(ST_MakePoint(longitude::float, latitude::float), 4326))
                    ELSE NULL
                END AS geom_json
            FROM workspace.projects
            WHERE tenant_id = %s
              AND deleted_at IS NULL
              AND (geometry IS NOT NULL OR (latitude IS NOT NULL AND longitude IS NOT NULL))
        """, (tenant_id,))

        projects = cur.fetchall()

        features = []
        for proj in projects:
            if not proj['geom_json']:
                continue
            features.append({
                "type": "Feature",
                "id": f"project-{proj['id']}",
                "geometry": json.loads(proj['geom_json']),
                "properties": {
                    "id": proj['id'],
                    "name": proj['name'],
                    "status": proj['status'],
                    "budget": float(proj['budget']) if proj['budget'] else 0,
                    "start_date": proj['start_date'].isoformat() if proj['start_date'] else None,
                    "end_date": proj['end_date'].isoformat() if proj['end_date'] else None,
                    "lat": float(proj['latitude']) if proj['latitude'] else None,
                    "lon": float(proj['longitude']) if proj['longitude'] else None
                }
            })

        return {
            "type": "FeatureCollection",
            "features": features,
            "metadata": {"total": len(features), "tenant_id": tenant_id}
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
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


# ═══════════════════════════════════════════════════════════════
# EMPLOYEES GEOJSON — طبقة الموظفين المكانية
# ═══════════════════════════════════════════════════════════════

@router.get("/employees/geojson")
async def get_employees_geojson(
    tenant_id: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    active_only: bool = Query(True),
):
    """Get employees as GeoJSON FeatureCollection — coordinates derived from project/site"""
    conn = get_db_connection()
    try:
        ensure_spatial_bridge_installed(conn)
        cur = conn.cursor()

        filters = ["COALESCE(ps.latitude, p.latitude) IS NOT NULL", "COALESCE(ps.longitude, p.longitude) IS NOT NULL"]
        params: list = []

        if tenant_id:
            filters.append("(p.tenant_id = %s OR p.tenant_id IS NULL)")
            params.append(tenant_id)
        if department:
            filters.append("COALESCE(pos.department, '') = %s")
            params.append(department)
        if active_only:
            filters.append("COALESCE(e.employment_status, 'active') != 'terminated'")

        where = " AND ".join(filters)

        cur.execute(f"""
            SELECT
                e.id,
                CONCAT_WS(' ', e.first_name, e.last_name) AS name,
                COALESCE(pos.position_name_ar, pos.position_name, 'موظف') AS role,
                COALESCE(pos.department, 'غير محدد') AS department,
                COALESCE(ps.latitude, p.latitude) AS latitude,
                COALESCE(ps.longitude, p.longitude) AS longitude,
                CASE WHEN ps.id IS NOT NULL THEN 'site' ELSE 'project' END AS location_source,
                e.project_id,
                e.site_id,
                e.hire_date,
                COALESCE(g.grade_name_ar, g.grade_name) AS salary_grade,
                e.employment_status AS contract_type,
                p.name AS project_name,
                p.status AS project_status
            FROM hr_core.employees e
            LEFT JOIN hr_core.positions pos ON pos.id = e.position_id
            LEFT JOIN hr_core.grades g ON g.id = e.grade_id
            LEFT JOIN workspace.project_sites ps ON ps.id::text = e.site_id::text
            LEFT JOIN workspace.projects p ON p.id::text = e.project_id::text
            WHERE {where}
        """, params)

        rows = cur.fetchall()
        features = []
        for emp in rows:
            features.append({
                "type": "Feature",
                "id": f"emp-{emp['id']}",
                "geometry": {
                    "type": "Point",
                    "coordinates": [float(emp['longitude']), float(emp['latitude'])]
                },
                "properties": {
                    "entity_type": "employee",
                    "id": emp['id'],
                    "name": emp['name'],
                    "role": emp['role'],
                    "department": emp['department'],
                    "location_source": emp['location_source'],
                    "project_id": emp['project_id'],
                    "project_name": emp['project_name'],
                    "project_status": emp['project_status'],
                    "hire_date": str(emp['hire_date']) if emp['hire_date'] else None,
                    "salary_grade": emp['salary_grade'],
                    "contract_type": emp['contract_type'],
                    "erp_url": f"/dashboard/admin-gateway/hr/employees?id={emp['id']}",
                    "popup_title": emp['name'],
                    "popup_subtitle": f"{emp['department']} — {emp['project_name'] or 'غير محدد'}",
                }
            })

        return {
            "type": "FeatureCollection",
            "features": features,
            "metadata": {
                "total_employees": len(features),
                "tenant_id": tenant_id,
                "layer": "employees"
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch employees: {str(e)}")
    finally:
        conn.close()


@router.post("/spatial-bridge/install")
async def install_spatial_bridge_triggers():
    """Install/refresh automatic ERP->GIS synchronization triggers."""
    conn = get_db_connection()
    try:
        ensure_spatial_bridge_installed(conn)
        return {
            "success": True,
            "message": "Spatial Bridge triggers installed",
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Spatial Bridge install failed: {str(e)}")
    finally:
        conn.close()


# ═══════════════════════════════════════════════════════════════
# UNIFIED GEOJSON — طبقة موحدة مفلترة بالصلاحيات
# ═══════════════════════════════════════════════════════════════

@router.get("/unified/geojson")
async def get_unified_geojson(
    tenant_id: Optional[str] = Query(None),
    layers: Optional[str] = Query("assets,employees,work_orders,projects,warehouses,contracts,finance"),
    department: Optional[str] = Query(None),
):
    """
    Unified GeoJSON combining all spatial layers into one FeatureCollection.
    Client filters by 'layers' param (comma-separated):
      assets, employees, work_orders, projects, monitoring
    Role-based filtering is enforced by the calling frontend via layer param.
    """
    requested = {l.strip() for l in (layers or "").split(",") if l.strip()}
    conn = get_db_connection()
    try:
        ensure_spatial_bridge_installed(conn)
        cur = conn.cursor()
        all_features: list = []
        tid_filter = "AND tenant_id = %s" if tenant_id else ""
        tid_param = [tenant_id] if tenant_id else []

        # ── Assets ──────────────────────────────────────────────
        if "assets" in requested:
            cur.execute(f"""
                SELECT asset_id, asset_name, asset_type, status, health_score,
                       ST_X(geometry::geometry) as lon,
                       ST_Y(geometry::geometry) as lat,
                       department_owner, tenant_id
                FROM workspace.assets
                WHERE geometry IS NOT NULL
                  AND deleted_at IS NULL
                  {tid_filter}
            """, tid_param)
            for a in cur.fetchall():
                all_features.append({
                    "type": "Feature",
                    "id": f"asset-{a['asset_id']}",
                    "geometry": {"type": "Point", "coordinates": [float(a['lon']), float(a['lat'])]},
                    "properties": {
                        "entity_type": "asset",
                        "id": a['asset_id'],
                        "name": a['asset_name'],
                        "asset_type": a['asset_type'],
                        "status": a['status'],
                        "health_score": float(a['health_score']) if a['health_score'] else None,
                        "department": a['department_owner'],
                        "erp_url": f"/dashboard/admin-gateway/assets/registry?id={a['asset_id']}",
                        "popup_title": a['asset_name'],
                        "popup_subtitle": f"{a['asset_type']} — {a['status']}",
                        "color": "#22c55e" if (a['health_score'] or 0) >= 70 else ("#f97316" if (a['health_score'] or 0) >= 40 else "#ef4444"),
                    }
                })

        # ── Employees ───────────────────────────────────────────
        if "employees" in requested:
             dept_filter = "AND COALESCE(pos.department, '') = %s" if department else ""
            dept_param = [department] if department else []
            cur.execute(f"""
              SELECT e.id,
                  CONCAT_WS(' ', e.first_name, e.last_name) AS name,
                  COALESCE(pos.department, 'غير محدد') AS department,
                  COALESCE(pos.position_name_ar, pos.position_name, 'موظف') AS role,
                  COALESCE(ps.latitude, p.latitude) AS latitude,
                  COALESCE(ps.longitude, p.longitude) AS longitude,
                  CASE WHEN ps.id IS NOT NULL THEN 'site' ELSE 'project' END AS location_source,
                  p.name as project_name
              FROM hr_core.employees e
              LEFT JOIN hr_core.positions pos ON pos.id = e.position_id
              LEFT JOIN workspace.project_sites ps ON ps.id::text = e.site_id::text
              LEFT JOIN workspace.projects p ON p.id::text = e.project_id::text
              WHERE COALESCE(ps.latitude, p.latitude) IS NOT NULL
                {("AND (p.tenant_id = %s OR p.tenant_id IS NULL)" if tenant_id else "")}
                  {dept_filter}
            """, tid_param + dept_param)
            for e in cur.fetchall():
                all_features.append({
                    "type": "Feature",
                    "id": f"emp-{e['id']}",
                    "geometry": {"type": "Point", "coordinates": [float(e['longitude']), float(e['latitude'])]},
                    "properties": {
                        "entity_type": "employee",
                        "id": e['id'],
                        "name": e['name'],
                        "department": e['department'],
                        "role": e['role'],
                        "project_name": e['project_name'],
                        "erp_url": f"/dashboard/admin-gateway/hr/employees?id={e['id']}",
                        "popup_title": e['name'],
                        "popup_subtitle": f"{e['department']} — {e['project_name'] or ''}",
                        "color": "#60a5fa",
                    }
                })

        # ── Work Orders ─────────────────────────────────────────
        if "work_orders" in requested:
            cur.execute(f"""
                SELECT wo.work_order_id, wo.title, wo.priority, wo.status,
                       ST_X(s.geometry::geometry) as lon,
                       ST_Y(s.geometry::geometry) as lat
                FROM workspace.work_orders_spatial s
                JOIN workspace.work_orders wo ON wo.id = s.work_order_id
                WHERE s.geometry IS NOT NULL
                  {tid_filter}
                LIMIT 500
            """, tid_param)
            priority_color = {"critical": "#ef4444", "high": "#f97316", "medium": "#eab308", "low": "#22c55e"}
            for w in cur.fetchall():
                all_features.append({
                    "type": "Feature",
                    "id": f"wo-{w['work_order_id']}",
                    "geometry": {"type": "Point", "coordinates": [float(w['lon']), float(w['lat'])]},
                    "properties": {
                        "entity_type": "work_order",
                        "id": w['work_order_id'],
                        "name": w['title'],
                        "priority": w['priority'],
                        "status": w['status'],
                        "erp_url": f"/dashboard/admin-gateway/operations/work-orders?id={w['work_order_id']}",
                        "popup_title": w['title'],
                        "popup_subtitle": f"أمر عمل — {w['priority']}",
                        "color": priority_color.get(w['priority'], "#94a3b8"),
                    }
                })

        # ── Warehouses (Procurement) ───────────────────────────────────
        if "warehouses" in requested:
            wh_filter = "AND w.tenant_id = %s" if tenant_id else ""
            cur.execute(f"""
                SELECT w.id, w.warehouse_name, w.warehouse_type, w.status,
                       w.location_name, w.latitude, w.longitude, w.project_id,
                       p.name AS project_name
                FROM inventory_core.warehouses w
                LEFT JOIN workspace.projects p ON p.id::text = w.project_id::text
                WHERE w.latitude IS NOT NULL {wh_filter}
            """, tid_param if tenant_id else [])
            wh_colors = {"main":"#6366f1","electrical":"#f59e0b","parts":"#10b981","chemicals":"#ef4444","cold_storage":"#06b6d4"}
            for w in cur.fetchall():
                all_features.append({
                    "type": "Feature",
                    "id": f"wh-{w['id']}",
                    "geometry": {"type": "Point", "coordinates": [float(w['longitude']), float(w['latitude'])]},
                    "properties": {
                        "entity_type": "warehouse",
                        "id": w['id'],
                        "name": w['warehouse_name'],
                        "warehouse_type": w['warehouse_type'],
                        "status": w['status'],
                        "project_name": w['project_name'],
                        "color": wh_colors.get(w['warehouse_type'], "#8b5cf6"),
                        "erp_url": f"/dashboard/admin-gateway/procurement/warehouses?id={w['id']}",
                        "popup_title": w['warehouse_name'],
                        "popup_subtitle": f"مخزن {w['warehouse_type']}",
                    }
                })

        # ── Contracts (Procurement) ────────────────────────────────────
        if "contracts" in requested:
            c_filter = "AND cs.tenant_id = %s" if tenant_id else ""
            cur.execute(f"""
                SELECT cs.id, cs.contract_title, cs.contract_type, cs.contract_number,
                       cs.status, cs.contract_value, cs.currency, cs.project_name,
                       cs.latitude, cs.longitude
                FROM gis_core.v_contracts_spatial cs
                WHERE LOWER(cs.status) IN ('active','نشط') {c_filter}
            """, tid_param if tenant_id else [])
            for c in cur.fetchall():
                all_features.append({
                    "type": "Feature",
                    "id": f"contract-{c['id']}",
                    "geometry": {"type": "Point", "coordinates": [float(c['longitude']), float(c['latitude'])]},
                    "properties": {
                        "entity_type": "contract",
                        "id": c['id'],
                        "name": c['contract_title'],
                        "contract_type": c['contract_type'],
                        "contract_number": c['contract_number'],
                        "status": c['status'],
                        "project_name": c['project_name'],
                        "color": "#f59e0b",
                        "erp_url": f"/dashboard/admin-gateway/procurement/contracts?id={c['id']}",
                        "popup_title": c['contract_title'],
                        "popup_subtitle": f"عقد {c['contract_type']}",
                    }
                })

        # ── Finance (live join to project coordinates) ─────────────────
        if "finance" in requested:
            cur.execute("""
                SELECT EXISTS (
                    SELECT 1
                    FROM information_schema.tables
                    WHERE table_schema = 'finance_core' AND table_name = 'expenses'
                ) AS exists
            """)
            fin_exists = cur.fetchone()
            if fin_exists and fin_exists.get("exists"):
                fin_filter = "AND (p.tenant_id = %s OR p.tenant_id IS NULL)" if tenant_id else ""
                cur.execute(f"""
                    SELECT ex.id,
                           COALESCE(ex.description, ex.expense_type, 'معاملة مالية') AS title,
                           ex.amount,
                           ex.status,
                           ex.expense_date,
                           p.name AS project_name,
                           p.latitude,
                           p.longitude
                    FROM finance_core.expenses ex
                    LEFT JOIN workspace.projects p ON p.id::text = ex.project_id::text
                    WHERE p.latitude IS NOT NULL
                    {fin_filter}
                    ORDER BY ex.expense_date DESC
                    LIMIT 1500
                """, tid_param if tenant_id else [])
                for f in cur.fetchall():
                    all_features.append({
                        "type": "Feature",
                        "id": f"fin-{f['id']}",
                        "geometry": {"type": "Point", "coordinates": [float(f['longitude']), float(f['latitude'])]},
                        "properties": {
                            "entity_type": "finance",
                            "id": f['id'],
                            "name": f['title'],
                            "amount": float(f['amount']) if f.get('amount') is not None else None,
                            "status": f.get('status'),
                            "project_name": f.get('project_name'),
                            "expense_date": str(f['expense_date']) if f.get('expense_date') else None,
                            "color": "#14b8a6",
                            "erp_url": f"/dashboard/admin-gateway/finance/expenses?id={f['id']}",
                            "popup_title": f['title'],
                            "popup_subtitle": f"مالية — {f.get('project_name') or 'غير محدد'}",
                        }
                    })

        return {
            "type": "FeatureCollection",
            "features": all_features,
            "metadata": {
                "total": len(all_features),
                "layers": list(requested),
                "tenant_id": tenant_id
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unified GeoJSON failed: {str(e)}")
    finally:
        conn.close()




# ═══════════════════════════════════════════════════════════════
# WAREHOUSES GEOJSON — طبقة المخازن المكانية
# ═══════════════════════════════════════════════════════════════

@router.get("/warehouses/geojson")
async def get_warehouses_geojson(
    tenant_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
):
    """Get warehouses as GeoJSON with inventory summary per warehouse"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        filters = ["w.latitude IS NOT NULL", "w.longitude IS NOT NULL"]
        params: list = []
        if tenant_id:
            filters.append("w.tenant_id = %s")
            params.append(tenant_id)
        if status:
            filters.append("w.status = %s")
            params.append(status)
        where = " AND ".join(filters)
        cur.execute(f"""
            SELECT w.id, w.warehouse_name, w.warehouse_code, w.warehouse_type,
                   w.location_name, w.status, w.latitude, w.longitude, w.project_id,
                   p.name AS project_name, COUNT(sr.id) AS receipt_count
            FROM inventory_core.warehouses w
            LEFT JOIN workspace.projects p ON p.id = w.project_id
            LEFT JOIN inventory_core.stock_receipts sr ON sr.warehouse_id = w.id
            WHERE {where}
            GROUP BY w.id, w.warehouse_name, w.warehouse_code, w.warehouse_type,
                     w.location_name, w.status, w.latitude, w.longitude, w.project_id, p.name
        """, params)
        rows = cur.fetchall()
        type_colors = {"main":"#6366f1","electrical":"#f59e0b","parts":"#10b981","chemicals":"#ef4444","cold_storage":"#06b6d4"}
        features = []
        for w in rows:
            features.append({
                "type": "Feature", "id": f"wh-{w['id']}",
                "geometry": {"type": "Point", "coordinates": [float(w['longitude']), float(w['latitude'])]},
                "properties": {
                    "entity_type": "warehouse", "id": w['id'],
                    "name": w['warehouse_name'], "code": w['warehouse_code'],
                    "warehouse_type": w['warehouse_type'], "location_name": w['location_name'],
                    "status": w['status'], "project_id": w['project_id'],
                    "project_name": w['project_name'], "receipt_count": int(w['receipt_count']),
                    "color": type_colors.get(w['warehouse_type'], "#8b5cf6"),
                    "erp_url": f"/dashboard/admin-gateway/procurement/warehouses?id={w['id']}",
                    "popup_title": w['warehouse_name'],
                    "popup_subtitle": f"مخزن {w['warehouse_type']} — {w['location_name'] or ''}",
                }
            })
        return {"type":"FeatureCollection","features":features,
                "metadata":{"total_warehouses":len(features),"tenant_id":tenant_id,"layer":"warehouses"}}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Warehouses GeoJSON failed: {str(e)}")
    finally:
        conn.close()


# ═══════════════════════════════════════════════════════════════
# CONTRACTS GEOJSON — طبقة العقود النشطة
# ═══════════════════════════════════════════════════════════════

@router.get("/contracts/geojson")
async def get_contracts_geojson(
    tenant_id: Optional[str] = Query(None),
    status: Optional[str] = Query("active"),
):
    """Get active contracts as GeoJSON — coordinates from linked project"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        filters = []
        params: list = []
        if tenant_id:
            filters.append("cs.tenant_id = %s")
            params.append(tenant_id)
        if status:
            filters.append("LOWER(cs.status) = LOWER(%s)")
            params.append(status)
        where = ("WHERE " + " AND ".join(filters)) if filters else ""
        cur.execute(f"""
            SELECT cs.id, cs.tenant_id, cs.contract_number, cs.contract_title,
                   cs.contract_type, cs.contract_value, cs.currency, cs.status,
                   cs.start_date, cs.end_date, cs.project_id, cs.project_name,
                   cs.latitude, cs.longitude, cs.location_name
            FROM gis_core.v_contracts_spatial cs {where}
        """, params)
        rows = cur.fetchall()
        features = []
        for c in rows:
            features.append({
                "type": "Feature", "id": f"contract-{c['id']}",
                "geometry": {"type": "Point", "coordinates": [float(c['longitude']), float(c['latitude'])]},
                "properties": {
                    "entity_type": "contract", "id": c['id'],
                    "name": c['contract_title'], "contract_number": c['contract_number'],
                    "contract_type": c['contract_type'],
                    "contract_value": float(c['contract_value']) if c['contract_value'] else 0,
                    "currency": c['currency'], "status": c['status'],
                    "start_date": str(c['start_date']) if c['start_date'] else None,
                    "end_date": str(c['end_date']) if c['end_date'] else None,
                    "project_id": c['project_id'], "project_name": c['project_name'],
                    "color": "#f59e0b",
                    "erp_url": f"/dashboard/admin-gateway/procurement/contracts?id={c['id']}",
                    "popup_title": c['contract_title'],
                    "popup_subtitle": f"عقد {c['contract_type']} — {c['contract_number']}",
                }
            })
        return {"type":"FeatureCollection","features":features,
                "metadata":{"total_contracts":len(features),"tenant_id":tenant_id,"layer":"contracts"}}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Contracts GeoJSON failed: {str(e)}")
    finally:
        conn.close()


# ═══════════════════════════════════════════════════════════════
# VEHICLES GEOJSON — طبقة الأسطول
# ═══════════════════════════════════════════════════════════════

@router.get("/vehicles/geojson")
async def get_vehicles_geojson(
    status: Optional[str] = Query(None),
):
    """Get fleet vehicles as GeoJSON — location from assigned project"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        where = "WHERE vs.status = %s" if status else ""
        params = [status] if status else []
        cur.execute(f"""
            SELECT vs.id, vs.vehicle_code, vs.vehicle_name, vs.vehicle_type,
                   vs.plate_number, vs.make, vs.model, vs.year, vs.status,
                   vs.assigned_project_id, vs.project_name, vs.latitude, vs.longitude, vs.location_name
            FROM gis_core.v_vehicles_spatial vs {where}
        """, params)
        rows = cur.fetchall()
        vehicle_colors = {"truck":"#f97316","car":"#3b82f6","crane":"#a855f7","excavator":"#84cc16","bus":"#06b6d4"}
        features = []
        for v in rows:
            features.append({
                "type": "Feature", "id": f"vehicle-{v['id']}",
                "geometry": {"type": "Point", "coordinates": [float(v['longitude']), float(v['latitude'])]},
                "properties": {
                    "entity_type": "vehicle", "id": v['id'],
                    "name": v['vehicle_name'], "code": v['vehicle_code'],
                    "vehicle_type": v['vehicle_type'], "plate_number": v['plate_number'],
                    "make": v['make'], "model": v['model'], "year": v['year'],
                    "status": v['status'], "project_name": v['project_name'],
                    "color": vehicle_colors.get(v['vehicle_type'], "#64748b"),
                    "erp_url": f"/dashboard/admin-gateway/operations/fleet?id={v['id']}",
                    "popup_title": v['vehicle_name'],
                    "popup_subtitle": f"{v['vehicle_type']} — {v['plate_number']}",
                }
            })
        return {"type":"FeatureCollection","features":features,
                "metadata":{"total_vehicles":len(features),"layer":"vehicles"}}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Vehicles GeoJSON failed: {str(e)}")
    finally:
        conn.close()


# ═══════════════════════════════════════════════════════════════
# TRANSACTION MAP — خريطة النشاط اللحظي الموحد
# ═══════════════════════════════════════════════════════════════

@router.get("/transaction-map/geojson")
async def get_transaction_map_geojson(
    tenant_id: Optional[str] = Query(None),
    entity_types: Optional[str] = Query("employee,warehouse,contract,vehicle"),
):
    """Global Transaction Map — كل كيانات النظام في GeoJSON واحد من gis_core.v_transaction_map"""
    requested_types = {t.strip() for t in (entity_types or "").split(",") if t.strip()}
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        filters = []
        params: list = []
        if requested_types:
            placeholders = ",".join(["%s"] * len(requested_types))
            filters.append(f"entity_type IN ({placeholders})")
            params.extend(list(requested_types))
        if tenant_id:
            filters.append("(tenant_id = %s OR tenant_id IS NULL)")
            params.append(tenant_id)
        where = ("WHERE " + " AND ".join(filters)) if filters else ""
        cur.execute(f"""
            SELECT entity_type, entity_id, entity_name, category,
                   status, latitude, longitude, tenant_id, project_id, extra_info
            FROM gis_core.v_transaction_map {where}
        """, params)
        rows = cur.fetchall()
        color_map = {"employee":"#60a5fa","warehouse":"#a78bfa","contract":"#fbbf24","vehicle":"#f97316","asset":"#34d399"}
        features = []
        for r in rows:
            features.append({
                "type": "Feature",
                "id": f"{r['entity_type']}-{r['entity_id']}",
                "geometry": {"type": "Point", "coordinates": [float(r['longitude']), float(r['latitude'])]},
                "properties": {
                    "entity_type": r['entity_type'], "id": r['entity_id'],
                    "name": r['entity_name'], "category": r['category'],
                    "status": r['status'], "project_id": r['project_id'],
                    "extra_info": r['extra_info'],
                    "color": color_map.get(r['entity_type'], "#94a3b8"),
                    "popup_title": r['entity_name'],
                    "popup_subtitle": f"{r['entity_type']} — {r['category'] or ''}",
                }
            })
        by_type = {}
        for f in features:
            t = f["properties"]["entity_type"]
            by_type[t] = by_type.get(t, 0) + 1
        return {
            "type": "FeatureCollection", "features": features,
            "metadata": {"total": len(features), "by_type": by_type, "tenant_id": tenant_id}
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Transaction map failed: {str(e)}")
    finally:
        conn.close()
