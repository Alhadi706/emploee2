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
                project_id UUID REFERENCES workspace.projects(id) ON DELETE CASCADE,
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
                geometry geometry(JSON),
                properties JSONB,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
            );
        """)
        _tables_created = True

class ProjectBase(BaseModel):
    name: str
    description: Optional[str] = None
    owner_name: Optional[str] = None
    organization: Optional[str] = None
    start_date: Optional[str] = None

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
        rows = await conn.fetch("SELECT id, name, description, owner_name, organization, start_date FROM workspace.projects ORDER BY created_at DESC;")
        return [{"id": str(r["id"]), "name": r["name"], "description": r["description"], "owner_name": r["owner_name"], "organization": r.get("organization"), "start_date": r.get("start_date")} for r in rows]

@router.post("/projects")
async def create_project(project: ProjectBase):
    await init_tables()
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO workspace.projects (name, description, owner_name, organization, start_date)
            VALUES ($1, $2, $3, $4, $5) RETURNING id;
        """, project.name, project.description, project.owner_name, project.organization, project.start_date)
        return {"id": str(row["id"]), **project.dict()}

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
            INSERT INTO workspace.assets (layer_id, asset_id, asset_type, asset_name, status, health_score, installation_date, department_owner, geometry, properties)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, ST_GeomFromGeoJSON($9), $10::jsonb) RETURNING id;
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
