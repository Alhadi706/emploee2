from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import json
from uuid import UUID
from datetime import datetime
import asyncpg
import asyncio

router = APIRouter(prefix="/api/v1/workspace", tags=["Engineering Workspace"])

_pool = None
async def get_db_pool():
    global _pool
    if not _pool:
        _pool = await asyncpg.create_pool(
            "postgresql://digital:DigitalPass2026!@localhost:5433/digital_employees"
        )
    return _pool

# Execute table creations lazily
_tables_created = False

async def init_tables():
    global _tables_created
    if _tables_created:
        return
    pool = await get_db_pool()
    if not pool:
        return
    async with pool.acquire() as conn:
        await conn.execute("""
            CREATE SCHEMA IF NOT EXISTS workspace;

            -- Add new project columns
            ALTER TABLE workspace.projects ADD COLUMN IF NOT EXISTS organization TEXT;
            ALTER TABLE workspace.projects ADD COLUMN IF NOT EXISTS start_date TEXT;
            
            -- Add new layer columns
            ALTER TABLE workspace.layers ADD COLUMN IF NOT EXISTS layer_type TEXT;
            ALTER TABLE workspace.layers ADD COLUMN IF NOT EXISTS owner_email TEXT;
            ALTER TABLE workspace.layers ADD COLUMN IF NOT EXISTS owner_phone TEXT;

            
            CREATE TABLE IF NOT EXISTS workspace.projects (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                name TEXT NOT NULL,
                description TEXT,
                owner_name TEXT,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
            );

            CREATE TABLE IF NOT EXISTS workspace.layers (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                project_id UUID,
                name TEXT NOT NULL,
                description TEXT,
                owner_name TEXT,
                department TEXT,
                color TEXT,
                visible BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
            );

            CREATE TABLE IF NOT EXISTS workspace.assets (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                layer_id UUID REFERENCES workspace.layers(id) ON DELETE CASCADE,
                asset_id TEXT,
                asset_type TEXT,
                asset_name TEXT,
                status TEXT,
                health_score INTEGER,
                installation_date TEXT,
                department_owner TEXT,
                geometry geometry,
                properties JSONB,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
            );
        """)
        _tables_created = True

class ProjectBase(BaseModel):
    name: str
    description: Optional[str] = None
    status: Optional[str] = "active"
    budget: Optional[float] = None
    organization: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None

class LayerBase(BaseModel):
    project_id: str
    name: str
    layer_type: Optional[str] = None
    description: Optional[str] = None
    owner_name: Optional[str] = None
    owner_email: Optional[str] = None
    owner_phone: Optional[str] = None
    department: Optional[str] = None
    color: str = "#3b82f6"
    visible: bool = True

class AssetBase(BaseModel):
    layer_id: str
    asset_id: Optional[str] = None
    asset_type: str
    asset_name: str
    status: str
    health_score: int
    installation_date: str
    department_owner: str
    geometry: Dict[str, Any]
    properties: Dict[str, Any]

@router.get("/projects")
async def get_projects():
    await init_tables()
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT id, name, code as description, status, created_at
            FROM admin_core.projects 
            ORDER BY created_at DESC
        """)
        return [{
            "id": str(r["id"]), 
            "name": r["name"], 
            "description": r["description"], 
            "status": r.get("status"), 
            "budget": None, 
            "organization": None, 
            "start_date": None, 
            "end_date": None,
            "latitude": None,
            "longitude": None,
            "location_name": None
        } for r in rows]


@router.post("/projects/import_geojson")
async def import_geojson_project(payload: dict):
    # This endpoint is now repurposed to import into a specific layer instead of creating a project.
    print("DEBUG: import_geojson_project called with payload keys:", payload.keys())
    await init_tables()
    pool = await get_db_pool()
    project_id = payload.get("project_id")
    layer_id = payload.get("layer_id")
    name = payload.get("name", "Uploaded Data")
    geojson = payload.get("geojson", {})
    
    # Sometimes geojson comes as a string or nested object
    import json
    if isinstance(geojson, str):
        try:
            geojson = json.loads(geojson)
        except:
            geojson = {}
            
    features = geojson.get("features", [])
    
    # Handle single feature
    if not features and geojson.get("type") == "Feature":
        features = [geojson]
        
    print(f"DEBUG: Extracted {len(features)} features. project_id={project_id}, layer_id={layer_id}")
    
    if not project_id:
        raise HTTPException(status_code=400, detail="project_id is required")
        
    if not layer_id:
        # Fallback to allow project-level storage if no layer created, but we enforce layer_id in phase 4. Return error nicely.
        raise HTTPException(status_code=400, detail="layer_id is required. Please create and select a layer first.")
        
    async with pool.acquire() as conn:
        async with conn.transaction():
            inserted_ids = []
            for i, feat in enumerate(features):
                geom_str = json.dumps(feat.get("geometry", {}))
                props = feat.get("properties", {}) or {}
                if not isinstance(props, dict):
                    props = {}
                props["layerId"] = str(layer_id)  # Embed layer_id into properties for frontend
                props_str = json.dumps(props)
                feat_name = str(props.get("name", f"Feature {i}"))
                
                if not geom_str or geom_str == "{}" or geom_str == "null":
                    continue
                    
                try:
                    row = await conn.fetchrow('''
                        INSERT INTO workspace.assets (project_id, layer_id, asset_type, asset_name, status, geometry, properties)
                        VALUES ($1, $2, $3, $4, $5, ST_SetSRID(ST_GeomFromGeoJSON($6), 4326), $7::jsonb)
                        RETURNING id;
                    ''', str(project_id), str(layer_id), "imported", feat_name, "active", geom_str, props_str)
                    inserted_ids.append(str(row["id"]))
                except Exception as e:
                    print(f"DEBUG: Error inserting feature {i}: {e}")
                    raise HTTPException(status_code=500, detail=f"Database insertion error: {str(e)}")
                
            print(f"DEBUG: Successfully inserted {len(inserted_ids)} features.")
            return {"success": True, "message": f"Imported {len(inserted_ids)} features into layer.", "inserted_ids": inserted_ids}

@router.post("/projects")
async def create_project(project: ProjectBase):
    await init_tables()
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO workspace.projects (name, description, status, budget, organization, start_date, end_date)
            VALUES ($1, $2, $3, $4, $5, $6, $7) RETURNING id;
        """, project.name, project.description, project.status, project.budget, project.organization, project.start_date, project.end_date)
        return {"id": str(row["id"]), **project.dict()}


# ==== Single Project Endpoints ==== #

@router.get("/projects/{project_id}/details")
async def get_project_details(project_id: str):
    """Get detailed information about a specific project"""
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        try:
            # Get project basic info
            project = await conn.fetchrow("""
                SELECT 
                    id, name, description, status, budget, organization,
                    start_date, end_date, created_at, latitude, longitude, location_name
                FROM workspace.projects
                WHERE id = $1
            """, int(project_id))
            
            if not project:
                raise HTTPException(status_code=404, detail="Project not found")
            
            # Get related counts
            assets_count = await conn.fetchval("""
                SELECT COUNT(*) FROM workspace.assets WHERE project_id = $1
            """, int(project_id))
            
            maintenance_count = await conn.fetchval("""
                SELECT COUNT(*) FROM workspace.maintenance_records m
                WHERE m.asset_id IN (
                    SELECT id FROM workspace.assets WHERE project_id = $1
                )
            """, int(project_id))
            
            return {
                "id": str(project["id"]),
                "name": project["name"],
                "description": project["description"],
                "status": project.get("status"),
                "budget": float(project["budget"]) if project.get("budget") else 0,
                "organization": project.get("organization"),
                "start_date": str(project["start_date"]) if project.get("start_date") else None,
                "end_date": str(project["end_date"]) if project.get("end_date") else None,
                "latitude": float(project["latitude"]) if project.get("latitude") else None,
                "longitude": float(project["longitude"]) if project.get("longitude") else None,
                "location_name": project.get("location_name"),
                "assets_count": assets_count or 0,
                "maintenance_count": maintenance_count or 0
            }
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))


@router.get("/projects/{project_id}/assets/count")
async def get_project_assets_count(project_id: str):
    """Get count of assets for a project"""
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        try:
            count = await conn.fetchval("""
                SELECT COUNT(*) FROM workspace.assets WHERE project_id = $1
            """, int(project_id))
            return {"count": count or 0}
        except Exception as e:
            return {"count": 0, "error": str(e)}


@router.get("/projects/{project_id}/maintenance/count")
async def get_project_maintenance_count(project_id: str):
    """Get count of maintenance records for a project"""
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        try:
            count = await conn.fetchval("""
                SELECT COUNT(*) FROM workspace.maintenance_records m
                WHERE m.asset_id IN (
                    SELECT id FROM workspace.assets WHERE project_id = $1
                )
            """, int(project_id))
            return {"count": count or 0}
        except Exception as e:
            return {"count": 0, "error": str(e)}


@router.get("/projects/{project_id}/work-orders/count")
async def get_project_work_orders_count(project_id: str):
    """Get count of work orders for a project"""
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        try:
            # Assuming work_orders has asset_id that links to assets with project_id
            count = await conn.fetchval("""
                SELECT COUNT(*) FROM workspace.work_orders w
                WHERE w.asset_id IN (
                    SELECT CAST(id AS VARCHAR) FROM workspace.assets WHERE project_id = $1
                )
            """, int(project_id))
            return {"count": count or 0}
        except Exception as e:
            return {"count": 0, "error": str(e)}

@router.get("/layers")
async def get_layers(projectId: str):
    await init_tables()
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT id, project_id, name, layer_type, description, owner_name, owner_email, owner_phone, department, color, visible FROM workspace.layers WHERE project_id = $1;", projectId)
        return [{"id": str(r["id"]), "projectId": str(r["project_id"]), "name": r["name"], "layer_type": r.get("layer_type"), "description": r["description"], "owner_name": r["owner_name"], "owner_email": r.get("owner_email"), "owner_phone": r.get("owner_phone"), "department": r["department"], "color": r["color"], "visible": r["visible"]} for r in rows]

@router.post("/layers")
async def create_layer(layer: LayerBase):
    await init_tables()
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO workspace.layers (project_id, name, layer_type, description, owner_name, owner_email, owner_phone, department, color, visible)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10) RETURNING id;
        """, layer.project_id, layer.name, layer.layer_type, layer.description, layer.owner_name, layer.owner_email, layer.owner_phone, layer.department, layer.color, layer.visible)
        return {"id": str(row["id"]), **layer.dict(), "projectId": layer.project_id}

@router.get("/assets")
async def get_assets(projectId: str):
    await init_tables()
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT a.id, a.layer_id, a.asset_id, a.asset_type, a.asset_name, a.status, a.health_score, a.installation_date, a.department_owner, ST_AsGeoJSON(a.geometry) as geometry, a.properties
            FROM workspace.assets a
            JOIN workspace.layers l ON a.layer_id = l.id
            WHERE l.project_id = $1;
        """, projectId)
        return [{
            "id": str(r["id"]),
            "type": "Feature",
            "geometry": json.loads(r["geometry"]) if r["geometry"] else None,
            "properties": {
                **(json.loads(r["properties"]) if r["properties"] else {}),
                "layerId": str(r["layer_id"]),
                "asset_id": r["asset_id"],
                "asset_type": r["asset_type"],
                "asset_name": r["asset_name"],
                "status": r["status"],
                "health_score": r["health_score"],
                "installation_date": r["installation_date"],
                "department_owner": r["department_owner"]
            }
        } for r in rows]

@router.post("/assets")
async def create_asset(asset: AssetBase):
    await init_tables()
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        geom_str = json.dumps(asset.geometry)
        props_str = json.dumps(asset.properties)
        row = await conn.fetchrow("""
            INSERT INTO workspace.assets (project_id, layer_id, asset_id, asset_type, asset_name, status, health_score, installation_date, department_owner, geometry, properties)
            VALUES ((SELECT project_id FROM workspace.layers WHERE id = $1), $1, $2, $3, $4, $5, $6, $7, $8, ST_SetSRID(ST_GeomFromGeoJSON($9), 4326), $10::jsonb) RETURNING id;
        """, asset.layer_id, asset.asset_id, asset.asset_type, asset.asset_name, asset.status, asset.health_score, asset.installation_date, asset.department_owner, geom_str, props_str)
        return {"id": str(row["id"])}

@router.put("/assets/{id}")
async def update_asset(id: str, asset: AssetBase):
    await init_tables()
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        geom_str = json.dumps(asset.geometry)
        props_str = json.dumps(asset.properties)
        await conn.execute("""
            UPDATE workspace.assets 
            SET layer_id = $1, asset_id = $2, asset_type = $3, asset_name = $4, status = $5, health_score = $6, installation_date = $7, department_owner = $8, geometry = ST_GeomFromGeoJSON($9), properties = $10::jsonb
            WHERE id = $11
        """, asset.layer_id, asset.asset_id, asset.asset_type, asset.asset_name, asset.status, asset.health_score, asset.installation_date, asset.department_owner, geom_str, props_str, id)
        return {"id": id}

@router.delete("/assets/{id}")
async def delete_asset(id: str):
    await init_tables()
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        await conn.execute("DELETE FROM workspace.assets WHERE id = $1", id)
        return {"id": id}


# ==== Temporal Analysis Routes ==== #

@router.get("/temporal-analysis/patterns")
async def get_temporal_patterns():
    await init_tables()
    pool = await get_db_pool()
    try:
        from services.temporal_analysis_engine import run_temporal_analysis
        await run_temporal_analysis(pool)
    except Exception as e:
        print(f"Failed to run temporal analysis: {e}")
        
    async with pool.acquire() as conn:
        records = await conn.fetch("SELECT analysis_id, asset_id, analysis_type, confidence_score, detected_pattern, first_detected, last_updated FROM workspace.asset_temporal_analysis ORDER BY confidence_score DESC")
        return [dict(r) for r in records]

@router.get("/temporal-analysis/assets")
async def get_temporal_assets():
    # Return assets that have issues, effectively doing the same but shaped per-asset
    await init_tables()
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        records = await conn.fetch("""
            SELECT a.id, a.asset_name, a.asset_type, t.analysis_type, t.confidence_score, t.detected_pattern
            FROM workspace.asset_temporal_analysis t
            JOIN workspace.assets a ON t.asset_id = a.id
            ORDER BY t.confidence_score DESC
        """)
        return [dict(r) for r in records]


# ==== Monitoring Engine Routes ==== #

@router.get("/events")
async def get_asset_events():
    await init_tables()
    pool = await get_db_pool()
    try:
        from services.asset_monitoring_engine import evaluate_all_assets
        await evaluate_all_assets(pool)
    except Exception as e:
        print(f"Failed to run monitoring engine: {e}")
        
    async with pool.acquire() as conn:
        records = await conn.fetch("SELECT event_id, asset_id, event_type, severity, timestamp, description, resolved FROM workspace.asset_events WHERE resolved = FALSE ORDER BY timestamp DESC")
        return [dict(r) for r in records]

@router.post("/events/{event_id}/resolve")
async def resolve_asset_event(event_id: str):
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        await conn.execute("UPDATE workspace.asset_events SET resolved = TRUE WHERE event_id = $1", UUID(event_id))
    return {"status": "success"}


# ==== Simple Assets API (for Frontend Registry Page) ==== #

@router.get("/assets/all")
async def get_all_assets(
    status: Optional[str] = None,
    asset_type: Optional[str] = None,
    limit: int = 100
):
    """
    Get all assets without project filtering (for admin gateway assets registry)
    """
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        # Try to detect which asset table structure we have
        try:
            # Try workspace.assets with name, type, condition structure
            query = """
                SELECT 
                    id,
                    name as asset_name,
                    type as asset_type,
                    condition as status,
                    latitude,
                    longitude,
                    project_id,
                    installation_date as acquisition_date,
                    last_maintenance,
                    created_at
                FROM workspace.assets
            """
            conditions = []
            params = []
            param_count = 1
            
            if status:
                conditions.append(f"condition = ${param_count}")
                params.append(status)
                param_count += 1
            
            if asset_type:
                conditions.append(f"type = ${param_count}")
                params.append(asset_type)
                param_count += 1
                
            if conditions:
                query += " WHERE " + " AND ".join(conditions)
                
            query += f" ORDER BY created_at DESC LIMIT ${param_count}"
            params.append(limit)
            
            records = await conn.fetch(query, *params)
            
            return {
                "success": True,
                "assets": [dict(r) for r in records],
                "count": len(records)
            }
            
        except Exception as e:
            # Fallback to empty result with error message
            return {
                "success": False,
                "assets": [],
                "count": 0,
                "error": str(e)
            }


# ==== Finance Endpoints ==== #

@router.get("/finance")
async def get_finance_data(limit: int = 100):
    """
    Get financial data from workspace.projects (budgets)
    """
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        try:
            records = await conn.fetch("""
                SELECT 
                    id,
                    name as project_name,
                    budget,
                    status,
                    organization,
                    start_date,
                    end_date,
                    created_at
                FROM workspace.projects
                WHERE budget IS NOT NULL
                ORDER BY budget DESC
                LIMIT $1
            """, limit)
            
            return {
                "success": True,
                "data": [dict(r) for r in records],
                "count": len(records)
            }
        except Exception as e:
            return {
                "success": False,
                "data": [],
                "count": 0,
                "error": str(e)
            }


@router.get("/finance/summary")
async def get_finance_summary():
    """
    Get financial summary statistics
    """
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        try:
            summary = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_projects,
                    SUM(budget) as total_budget,
                    AVG(budget) as avg_budget,
                    MIN(budget) as min_budget,
                    MAX(budget) as max_budget
                FROM workspace.projects
                WHERE budget IS NOT NULL
            """)
            
            return {
                "success": True,
                "summary": dict(summary)
            }
        except Exception as e:
            return {
                "success": False,
                "summary": {},
                "error": str(e)
            }


# ==== Maintenance Endpoints ==== #

@router.get("/maintenance")
async def get_maintenance_records(
    status: Optional[str] = None,
    limit: int = 100
):
    """
    Get maintenance records from workspace.maintenance_records
    """
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        try:
            query = """
                SELECT 
                    m.id,
                    m.asset_id,
                    a.name as asset_name,
                    m.type as maintenance_type,
                    m.status,
                    m.date as maintenance_date,
                    m.cost,
                    m.description,
                    m.created_at
                FROM workspace.maintenance_records m
                LEFT JOIN workspace.assets a ON m.asset_id = a.id
            """
            
            params = []
            if status:
                query += " WHERE m.status = $1"
                params.append(status)
            
            query += f" ORDER BY m.date DESC LIMIT ${len(params) + 1}"
            params.append(limit)
            
            records = await conn.fetch(query, *params)
            
            return {
                "success": True,
                "data": [dict(r) for r in records],
                "count": len(records)
            }
        except Exception as e:
            return {
                "success": False,
                "data": [],
                "count": 0,
                "error": str(e)
            }


@router.get("/maintenance/summary")
async def get_maintenance_summary():
    """
    Get maintenance summary statistics
    """
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        try:
            summary = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_records,
                    COUNT(DISTINCT asset_id) as assets_maintained,
                    SUM(cost) as total_cost,
                    AVG(cost) as avg_cost,
                    COUNT(*) FILTER (WHERE status = 'completed') as completed,
                    COUNT(*) FILTER (WHERE status = 'pending') as pending,
                    COUNT(*) FILTER (WHERE status = 'in_progress') as in_progress
                FROM workspace.maintenance_records
            """)
            
            return {
                "success": True,
                "summary": dict(summary)
            }
        except Exception as e:
            return {
                "success": False,
                "summary": {},
                "error": str(e)
            }


# ==== Work Orders Endpoints ==== #

@router.get("/work-orders")
async def get_work_orders(
    status: Optional[str] = None,
    limit: int = 100
):
    """
    Get work orders from workspace.work_orders
    """
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        try:
            query = """
                SELECT 
                    w.id,
                    w.work_order_number,
                    w.asset_id,
                    w.asset_name,
                    w.title,
                    w.title_ar,
                    w.description,
                    w.work_type,
                    w.priority,
                    w.status,
                    w.scheduled_date,
                    w.start_date,
                    w.completion_date,
                    w.estimated_cost,
                    w.actual_cost,
                    w.assigned_to,
                    w.assigned_team,
                    w.created_at
                FROM workspace.work_orders w
            """
            
            params = []
            if status:
                query += " WHERE w.status = $1"
                params.append(status)
            
            query += f" ORDER BY w.created_at DESC LIMIT ${len(params) + 1}"
            params.append(limit)
            
            records = await conn.fetch(query, *params)
            
            return {
                "success": True,
                "data": [dict(r) for r in records],
                "count": len(records)
            }
        except Exception as e:
            return {
                "success": False,
                "data": [],
                "count": 0,
                "error": str(e)
            }


@router.delete("/projects/{project_id}")
async def delete_project(project_id: str):
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        # Also let's just delete the project (and its assets via cascade if handled, but we use simple delete)
        await conn.execute("DELETE FROM workspace.projects WHERE id = $1", project_id)
        return {"status": "success", "message": f"Project {project_id} deleted"}

