"""
Unified Projects Router
========================
Purpose: CRUD API for unified project management system
         Connects GIS, assets, workflows, risk, simulations, financials

Endpoints:
    POST   /api/v1/projects/          - Create new project
    GET    /api/v1/projects/          - List projects (with filters)
    GET    /api/v1/projects/{id}      - Get project by ID
    PUT    /api/v1/projects/{id}      - Update project
    DELETE /api/v1/projects/{id}      - Soft delete project
    GET    /api/v1/projects/{id}/versions - Get project version history

Author: Digital Employees Platform
Date: March 3, 2026
"""

from fastapi import APIRouter, HTTPException, Query, Header, Depends
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from uuid import UUID
import asyncpg
import asyncio
import json
import os
import logging

# Causal Chain Engine
try:
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/..")
    from causal_engine import (
        generate_project_causal_chain,
        fetch_latest_causal_analysis
    )
    CAUSAL_ENGINE_AVAILABLE = True
except ImportError as e:
    CAUSAL_ENGINE_AVAILABLE = False
    logging.warning(f"Causal Chain Engine not available: {e}")

# Narrative Generation Engine
try:
    from narrative_engine import (
        generate_project_narrative,
        fetch_latest_narrative
    )
    NARRATIVE_ENGINE_AVAILABLE = True
except ImportError as e:
    NARRATIVE_ENGINE_AVAILABLE = False
    logging.warning(f"Narrative Generation Engine not available: {e}")

# Decision Intelligence Engine
try:
    from decision_engine import (
        generate_decision_options,
        fetch_latest_decision_options
    )
    DECISION_ENGINE_AVAILABLE = True
except ImportError as e:
    DECISION_ENGINE_AVAILABLE = False
    logging.warning(f"Decision Intelligence Engine not available: {e}")

# Workflow Action Engine
try:
    from workflow_action_engine import (
        trigger_decision_action,
        initialize_schema
    )
    WORKFLOW_ENGINE_AVAILABLE = True
except ImportError as e:
    WORKFLOW_ENGINE_AVAILABLE = False
    logging.warning(f"⚠️ Workflow Action Engine not available: {e}")

# Executive Summary Engine
try:
    from executive_summary_engine import (
        generate_executive_summary
    )
    EXECUTIVE_SUMMARY_AVAILABLE = True
except ImportError as e:
    EXECUTIVE_SUMMARY_AVAILABLE = False
    logging.warning(f"⚠️ Executive Summary Engine not available: {e}")

# Spatial Intelligence Engine
try:
    from spatial_intelligence_engine import (
        analyze_project_spatial_context
    )
    SPATIAL_INTELLIGENCE_AVAILABLE = True
except ImportError as e:
    SPATIAL_INTELLIGENCE_AVAILABLE = False
    logging.warning(f"⚠️ Spatial Intelligence Engine not available: {e}")

router = APIRouter(prefix="/api/v1/projects", tags=["Unified Projects"])

logger = logging.getLogger(__name__)

# =====================================================
# DATABASE CONFIGURATION
# =====================================================

DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'postgres'),
    'port': int(os.getenv('DB_PORT', '5432')),
    'database': os.getenv('DB_NAME', 'digital_employees'),
    'user': os.getenv('DB_USER', 'digital'),
    'password': os.getenv('DATABASE_PASSWORD', 'DigitalPass2026!')
}

ASSET_DB_CONFIG = {
    'host': os.getenv('ASSET_DB_HOST', 'host.docker.internal'),
    'port': int(os.getenv('ASSET_DB_PORT', '5433')),
    'database': os.getenv('ASSET_DB_NAME', 'digital_employees'),
    'user': os.getenv('ASSET_DB_USER', 'asset_service'),
    'password': os.getenv('ASSET_DB_PASS', 'AssetIntel2026!SecurePass#AI')
}

_pool: Optional[asyncpg.Pool] = None
_asset_pool: Optional[asyncpg.Pool] = None

async def get_db_pool() -> asyncpg.Pool:
    """Get or create database connection pool"""
    global _pool
    if _pool is None:
        _pool = await asyncpg.create_pool(
            **DB_CONFIG,
            min_size=2,
            max_size=10,
            command_timeout=30
        )
    return _pool

async def get_asset_db_pool() -> asyncpg.Pool:
    """Get or create asset intelligence database connection pool"""
    global _asset_pool
    if _asset_pool is None:
        _asset_pool = await asyncpg.create_pool(
            **ASSET_DB_CONFIG,
            min_size=2,
            max_size=10,
            command_timeout=30
        )
    return _asset_pool

async def trigger_causal_analysis_background(project_id: str, trigger_source: str):
    """Trigger causal chain analysis in background (non-blocking)"""
    if not CAUSAL_ENGINE_AVAILABLE:
        logger.warning(f"Causal engine not available, skipping analysis for project {project_id}")
        return
    
    try:
        main_pool = await get_db_pool()
        asset_pool = await get_asset_db_pool()
        
        engine = CausalChainEngine(main_pool, asset_pool)
        analysis_result = await engine.analyze_project_causal_chain(
            project_id=project_id,
            trigger_source=trigger_source,
            max_depth=5
        )
        
        analysis_id = await save_causal_analysis(project_id, analysis_result, main_pool)
        logger.info(f"Causal analysis {analysis_id} completed for project {project_id} (trigger: {trigger_source})")
        
    except Exception as e:
        # Log error but don't fail the main operation
        logger.error(f"Causal analysis failed for project {project_id}: {str(e)}")

# =====================================================
# PYDANTIC MODELS
# =====================================================

class LinkedAsset(BaseModel):
    asset_id: str
    relationship: str = "related"  # primary, related, dependent
    asset_type: Optional[str] = None

class LinkedWorkflow(BaseModel):
    workflow_id: str
    workflow_instance_id: Optional[str] = None
    workflow_type: Optional[str] = None

class LinkedRisk(BaseModel):
    risk_assessment_ids: List[str] = []
    overall_risk_score: Optional[float] = None
    risk_category: Optional[str] = None

class LinkedSimulation(BaseModel):
    simulation_id: str
    simulation_type: str
    simulation_date: Optional[str] = None

class FinancialImpact(BaseModel):
    estimated_budget: Optional[float] = None
    actual_cost: Optional[float] = None
    currency: str = "SAR"
    funding_sources: List[Dict[str, Any]] = []

class LinkedNarrative(BaseModel):
    narrative_id: str
    narrative_type: str
    narrative_title: Optional[str] = None

class ProjectCreate(BaseModel):
    """Schema for creating a new project"""
    authority_id: Optional[str] = None  # Auto-detected from header if not provided
    project_name: str = Field(..., min_length=3, max_length=500)
    project_code: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    project_status: str = Field(default="draft", pattern="^(draft|planning|approved|in_progress|on_hold|completed|cancelled)$")
    priority: str = Field(default="medium", pattern="^(low|medium|high|critical)$")
    
    entity_id: Optional[str] = None
    entity_type: Optional[str] = None
    
    # Geometry as GeoJSON or WKT
    geometry_reference: Optional[Dict[str, Any]] = None
    
    linked_assets: List[LinkedAsset] = []
    linked_workflows: List[LinkedWorkflow] = []
    linked_risk: Optional[LinkedRisk] = None
    linked_simulations: List[LinkedSimulation] = []
    linked_financial_impact: Optional[FinancialImpact] = None
    linked_narratives: List[LinkedNarrative] = []
    
    tags: List[str] = []
    
    planned_start_date: Optional[date] = None
    planned_end_date: Optional[date] = None

class ProjectUpdate(BaseModel):
    """Schema for updating a project"""
    project_name: Optional[str] = Field(None, min_length=3, max_length=500)
    description: Optional[str] = None
    project_status: Optional[str] = Field(None, pattern="^(draft|planning|approved|in_progress|on_hold|completed|cancelled)$")
    priority: Optional[str] = Field(None, pattern="^(low|medium|high|critical)$")
    
    entity_id: Optional[str] = None
    entity_type: Optional[str] = None
    
    geometry_reference: Optional[Dict[str, Any]] = None
    
    linked_assets: Optional[List[LinkedAsset]] = None
    linked_workflows: Optional[List[LinkedWorkflow]] = None
    linked_risk: Optional[LinkedRisk] = None
    linked_simulations: Optional[List[LinkedSimulation]] = None
    linked_financial_impact: Optional[FinancialImpact] = None
    linked_narratives: Optional[List[LinkedNarrative]] = None
    
    tags: Optional[List[str]] = None
    
    planned_start_date: Optional[date] = None
    planned_end_date: Optional[date] = None
    actual_start_date: Optional[date] = None
    actual_end_date: Optional[date] = None

class ProjectResponse(BaseModel):
    """Schema for project response"""
    project_id: str
    authority_id: str
    project_name: str
    project_code: Optional[str]
    description: Optional[str]
    project_status: str
    priority: str
    
    entity_id: Optional[str]
    entity_type: Optional[str]
    
    linked_assets: List[Dict[str, Any]]
    linked_workflows: List[Dict[str, Any]]
    linked_risk: Dict[str, Any]
    linked_simulations: List[Dict[str, Any]]
    linked_financial_impact: Dict[str, Any]
    linked_narratives: List[Dict[str, Any]]
    
    tags: List[str]
    
    version: int
    is_current_version: bool
    
    planned_start_date: Optional[date]
    planned_end_date: Optional[date]
    actual_start_date: Optional[date]
    actual_end_date: Optional[date]
    
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime]

class ProjectListResponse(BaseModel):
    """Schema for project list response"""
    total_count: int
    page: int
    page_size: int
    projects: List[ProjectResponse]

class VersionResponse(BaseModel):
    """Schema for project version history"""
    version_id: str
    project_id: str
    version_number: int
    change_summary: Optional[str]
    change_type: Optional[str]
    created_by: Optional[str]
    created_at: datetime

# =====================================================
# HELPER FUNCTIONS
# =====================================================

async def get_authority_from_header(
    x_authority_id: Optional[str] = Header(None, alias="X-Authority-ID")
) -> str:
    """Get authority ID from header or return default"""
    if x_authority_id:
        return x_authority_id
    # Default to Municipality Demo
    return "11111111-aaaa-bbbb-cccc-000000000001"

def convert_geometry_to_wkt(geojson: Optional[Dict]) -> Optional[str]:
    """Convert GeoJSON geometry to WKT format for PostGIS"""
    if not geojson:
        return None
    
    geom_type = geojson.get("type", "").upper()
    coords = geojson.get("coordinates", [])
    
    if geom_type == "POINT":
        return f"POINT({coords[0]} {coords[1]})"
    elif geom_type == "LINESTRING":
        points = " ".join([f"{c[0]} {c[1]}" for c in coords])
        return f"LINESTRING({points})"
    elif geom_type == "POLYGON":
        rings = ", ".join([
            "(" + ", ".join([f"{c[0]} {c[1]}" for c in ring]) + ")"
            for ring in coords
        ])
        return f"POLYGON({rings})"
    
    return None

# =====================================================
# CRUD ENDPOINTS
# =====================================================

@router.post("/", response_model=ProjectResponse, status_code=201)
async def create_project(
    project: ProjectCreate,
    authority_id: str = Depends(get_authority_from_header)
):
    """
    Create a new unified project
    
    **Authority Context**: Detected from X-Authority-ID header or uses default
    
    **Request Body**:
    - project_name: Project name (required)
    - project_code: Unique project code (optional, auto-generated if not provided)
    - description: Project description
    - project_status: draft | planning | approved | in_progress | on_hold | completed | cancelled
    - priority: low | medium | high | critical
    - entity_id: Primary entity UUID this project relates to
    - entity_type: Type of entity (asset, parcel, building, etc.)
    - geometry_reference: GeoJSON geometry object
    - linked_assets: Array of linked asset objects
    - linked_workflows: Array of linked workflow objects
    - linked_risk: Risk assessment linkage object
    - linked_simulations: Array of simulation linkages
    - linked_financial_impact: Financial data object
    - linked_narratives: Array of narrative linkages
    - tags: Array of tag strings
    - planned_start_date: ISO date string
    - planned_end_date: ISO date string
    
    **Returns**: Created project object with generated project_id
    """
    pool = await get_db_pool()
    
    # Use authority_id from body if provided, otherwise from header
    final_authority_id = project.authority_id or authority_id
    
    # Convert geometry to WKT if provided
    geometry_wkt = convert_geometry_to_wkt(project.geometry_reference)
    
    # Convert Pydantic models to JSONB
    linked_assets_json = json.dumps([asset.dict() for asset in project.linked_assets])
    linked_workflows_json = json.dumps([wf.dict() for wf in project.linked_workflows])
    linked_risk_json = json.dumps(project.linked_risk.dict() if project.linked_risk else {})
    linked_simulations_json = json.dumps([sim.dict() for sim in project.linked_simulations])
    linked_financial_json = json.dumps(project.linked_financial_impact.dict() if project.linked_financial_impact else {})
    linked_narratives_json = json.dumps([narr.dict() for narr in project.linked_narratives])
    tags_json = json.dumps(project.tags)
    
    async with pool.acquire() as conn:
        # Start transaction for atomic operation
        async with conn.transaction():
            # Insert project
            query = """
                INSERT INTO unified_projects (
                    authority_id, project_name, project_code, description, 
                    project_status, priority, entity_id, entity_type,
                    geometry_reference, linked_assets, linked_workflows,
                    linked_risk, linked_simulations, linked_financial_impact,
                    linked_narratives, tags, planned_start_date, planned_end_date
                ) VALUES (
                    $1::UUID, $2, $3, $4, $5, $6, 
                    $7::UUID, $8, 
                    ST_GeomFromText($9, 4326),
                    $10::JSONB, $11::JSONB, $12::JSONB, $13::JSONB,
                    $14::JSONB, $15::JSONB, $16::JSONB, $17, $18
                )
                RETURNING 
                    project_id, authority_id, project_name, project_code, description,
                    project_status, priority, entity_id, entity_type,
                    linked_assets, linked_workflows, linked_risk, linked_simulations,
                    linked_financial_impact, linked_narratives, tags, version,
                    is_current_version, planned_start_date, planned_end_date,
                    actual_start_date, actual_end_date, created_at, updated_at, deleted_at
            """
            
            try:
                result = await conn.fetchrow(
                    query,
                    final_authority_id, project.project_name, project.project_code,
                    project.description, project.project_status, project.priority,
                    project.entity_id, project.entity_type, geometry_wkt,
                    linked_assets_json, linked_workflows_json, linked_risk_json,
                    linked_simulations_json, linked_financial_json, 
                    linked_narratives_json, tags_json,
                    project.planned_start_date, project.planned_end_date
                )
                
                project_id = str(result['project_id'])
                
                # Insert into relational tables (NEW - relational hardening)
                await insert_project_assets(conn, project_id, project.linked_assets)
                await insert_project_workflows(conn, project_id, project.linked_workflows)
                await upsert_project_risk_summary(conn, project_id, project.linked_risk)
                
            except asyncpg.UniqueViolationError:
                raise HTTPException(
                    status_code=400,
                    detail=f"Project code '{project.project_code}' already exists"
                )
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    # Trigger causal analysis after successful project creation (non-blocking)
    try:
        await trigger_causal_analysis_background(project_id, 'project_create')
    except Exception as e:
        logger.warning(f"Causal analysis trigger failed for project {project_id}: {e}")
    
    return ProjectResponse(**dict(result))


@router.get("/", response_model=ProjectListResponse)
async def list_projects(
    authority_id: str = Depends(get_authority_from_header),
    status: Optional[str] = Query(None, description="Filter by project status"),
    priority: Optional[str] = Query(None, description="Filter by priority"),
    entity_type: Optional[str] = Query(None, description="Filter by entity type"),
    tags: Optional[str] = Query(None, description="Comma-separated tags to filter"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page")
):
    """
    List projects with optional filters
    
    **Authority Context**: Filters projects by authority from X-Authority-ID header
    
    **Query Parameters**:
    - status: Filter by project status (draft, planning, approved, etc.)
    - priority: Filter by priority (low, medium, high, critical)
    - entity_type: Filter by entity type
    - tags: Comma-separated list of tags (returns projects with ANY of these tags)
    - page: Page number (default 1)
    - page_size: Items per page (default 20, max 100)
    
    **Returns**: Paginated list of projects with total count
    """
    pool = await get_db_pool()
    offset = (page - 1) * page_size
    
    # Build WHERE conditions
    conditions = ["authority_id = $1::UUID", "deleted_at IS NULL"]
    params = [authority_id]
    param_idx = 2
    
    if status:
        conditions.append(f"project_status = ${param_idx}")
        params.append(status)
        param_idx += 1
    
    if priority:
        conditions.append(f"priority = ${param_idx}")
        params.append(priority)
        param_idx += 1
    
    if entity_type:
        conditions.append(f"entity_type = ${param_idx}")
        params.append(entity_type)
        param_idx += 1
    
    if tags:
        tag_list = [t.strip() for t in tags.split(",")]
        conditions.append(f"tags ?| ${param_idx}")
        params.append(tag_list)
        param_idx += 1
    
    where_clause = " AND ".join(conditions)
    
    async with pool.acquire() as conn:
        # Get total count
        count_query = f"SELECT COUNT(*) FROM unified_projects WHERE {where_clause}"
        total_count = await conn.fetchval(count_query, *params)
        
        # Get projects
        query = f"""
            SELECT 
                project_id, authority_id, project_name, project_code, description,
                project_status, priority, entity_id, entity_type,
                linked_assets, linked_workflows, linked_risk, linked_simulations,
                linked_financial_impact, linked_narratives, tags, version,
                is_current_version, planned_start_date, planned_end_date,
                actual_start_date, actual_end_date, created_at, updated_at, deleted_at
            FROM unified_projects
            WHERE {where_clause}
            ORDER BY created_at DESC
            LIMIT ${param_idx} OFFSET ${param_idx + 1}
        """
        
        rows = await conn.fetch(query, *params, page_size, offset)
        projects = [ProjectResponse(**dict(row)) for row in rows]
        
        return ProjectListResponse(
            total_count=total_count,
            page=page,
            page_size=page_size,
            projects=projects
        )


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: str,
    authority_id: str = Depends(get_authority_from_header)
):
    """
    Get project by ID
    
    **Authority Context**: Only returns project if it belongs to the requesting authority
    
    **Path Parameters**:
    - project_id: UUID of the project
    
    **Returns**: Project details
    """
    pool = await get_db_pool()
    
    async with pool.acquire() as conn:
        query = """
            SELECT 
                project_id, authority_id, project_name, project_code, description,
                project_status, priority, entity_id, entity_type,
                linked_assets, linked_workflows, linked_risk, linked_simulations,
                linked_financial_impact, linked_narratives, tags, version,
                is_current_version, planned_start_date, planned_end_date,
                actual_start_date, actual_end_date, created_at, updated_at, deleted_at
            FROM unified_projects
            WHERE project_id = $1::UUID 
              AND authority_id = $2::UUID
              AND deleted_at IS NULL
        """
        
        result = await conn.fetchrow(query, project_id, authority_id)
        
        if not result:
            raise HTTPException(status_code=404, detail="Project not found")
        
        return ProjectResponse(**dict(result))


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: str,
    updates: ProjectUpdate,
    authority_id: str = Depends(get_authority_from_header)
):
    """
    Update project
    
    **Authority Context**: Only updates project if it belongs to the requesting authority
    
    **Path Parameters**:
    - project_id: UUID of the project to update
    
    **Request Body**: Only fields to update (partial update supported)
    
    **Returns**: Updated project details
    
    **Note**: Version number auto-increments on significant changes
    """
    pool = await get_db_pool()
    
    # Build update SET clause dynamically
    set_clauses = []
    params = [project_id, authority_id]
    param_idx = 3
    
    update_dict = updates.dict(exclude_unset=True)
    
    for field, value in update_dict.items():
        if value is not None:
            if field == "geometry_reference":
                wkt = convert_geometry_to_wkt(value)
                if wkt:
                    set_clauses.append(f"geometry_reference = ST_GeomFromText(${param_idx}, 4326)")
                    params.append(wkt)
                    param_idx += 1
            elif field in ["linked_assets", "linked_workflows", "linked_simulations", "linked_narratives"]:
                set_clauses.append(f"{field} = ${param_idx}::JSONB")
                params.append(json.dumps([item.dict() for item in value]))
                param_idx += 1
            elif field in ["linked_risk", "linked_financial_impact"]:
                set_clauses.append(f"{field} = ${param_idx}::JSONB")
                params.append(json.dumps(value.dict()))
                param_idx += 1
            elif field == "tags":
                set_clauses.append(f"tags = ${param_idx}::JSONB")
                params.append(json.dumps(value))
                param_idx += 1
            else:
                set_clauses.append(f"{field} = ${param_idx}")
                params.append(value)
                param_idx += 1
    
    if not set_clauses:
        raise HTTPException(status_code=400, detail="No fields to update")
    
    # Track if we need to sync relational tables
    sync_assets = "linked_assets" in update_dict
    sync_workflows = "linked_workflows" in update_dict
    sync_risk = "linked_risk" in update_dict
    
    async with pool.acquire() as conn:
        # Use transaction for atomic update
        async with conn.transaction():
            query = f"""
                UPDATE unified_projects
                SET {", ".join(set_clauses)}
                WHERE project_id = $1::UUID 
                  AND authority_id = $2::UUID
                  AND deleted_at IS NULL
                RETURNING 
                    project_id, authority_id, project_name, project_code, description,
                    project_status, priority, entity_id, entity_type,
                    linked_assets, linked_workflows, linked_risk, linked_simulations,
                    linked_financial_impact, linked_narratives, tags, version,
                    is_current_version, planned_start_date, planned_end_date,
                    actual_start_date, actual_end_date, created_at, updated_at, deleted_at
            """
            
            try:
                result = await conn.fetchrow(query, *params)
                
                if not result:
                    raise HTTPException(status_code=404, detail="Project not found")
                
                # Sync relational tables if linkage fields were updated (NEW - relational hardening)
                if sync_assets and updates.linked_assets is not None:
                    # Delete existing asset links and re-insert
                    await conn.execute("DELETE FROM project_assets WHERE project_id = $1::UUID", project_id)
                    await insert_project_assets(conn, project_id, updates.linked_assets)
                
                if sync_workflows and updates.linked_workflows is not None:
                    # Delete existing workflow links and re-insert
                    await conn.execute("DELETE FROM project_workflows WHERE project_id = $1::UUID", project_id)
                    await insert_project_workflows(conn, project_id, updates.linked_workflows)
                
                if sync_risk and updates.linked_risk is not None:
                    # Update risk summary
                    await upsert_project_risk_summary(conn, project_id, updates.linked_risk)
                    
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"Update failed: {str(e)}")
    
    # Trigger causal analysis after successful update (non-blocking)
    try:
        await trigger_causal_analysis_background(project_id, 'project_update')
    except Exception as e:
        logger.warning(f"Causal analysis trigger failed for project {project_id}: {e}")
    
    return ProjectResponse(**dict(result))


@router.delete("/{project_id}", status_code=204)
async def delete_project(
    project_id: str,
    authority_id: str = Depends(get_authority_from_header)
):
    """
    Soft delete project
    
    **Authority Context**: Only deletes project if it belongs to the requesting authority
    
    **Path Parameters**:
    - project_id: UUID of the project to delete
    
    **Returns**: 204 No Content on success
    
    **Note**: This is a soft delete. The project is marked as deleted but not removed from database.
    """
    pool = await get_db_pool()
    
    async with pool.acquire() as conn:
        query = """
            UPDATE unified_projects
            SET deleted_at = NOW(), is_current_version = FALSE
            WHERE project_id = $1::UUID 
              AND authority_id = $2::UUID
              AND deleted_at IS NULL
            RETURNING project_id
        """
        
        result = await conn.fetchrow(query, project_id, authority_id)
        
        if not result:
            raise HTTPException(status_code=404, detail="Project not found")
        
        return None


@router.get("/{project_id}/versions", response_model=List[VersionResponse])
async def get_project_versions(
    project_id: str,
    authority_id: str = Depends(get_authority_from_header)
):
    """
    Get project version history
    
    **Authority Context**: Only returns versions if project belongs to the requesting authority
    
    **Path Parameters**:
    - project_id: UUID of the project
    
    **Returns**: List of version records ordered by version number (newest first)
    """
    pool = await get_db_pool()
    
    async with pool.acquire() as conn:
        # First verify project belongs to authority
        project_check = await conn.fetchval(
            "SELECT 1 FROM unified_projects WHERE project_id = $1::UUID AND authority_id = $2::UUID",
            project_id, authority_id
        )
        
        if not project_check:
            raise HTTPException(status_code=404, detail="Project not found")
        
        query = """
            SELECT 
                version_id, project_id, version_number, 
                change_summary, change_type, created_by, created_at
            FROM project_versions
            WHERE project_id = $1::UUID
            ORDER BY version_number DESC
        """
        
        rows = await conn.fetch(query, project_id)
        
        return [VersionResponse(**dict(row)) for row in rows]


# =====================================================
# RELATIONAL LINKAGE HELPERS
# =====================================================

async def insert_project_assets(conn, project_id: str, assets: List[LinkedAsset]):
    """Insert assets into project_assets relational table"""
    if not assets:
        return
    
    for asset in assets:
        await conn.execute("""
            INSERT INTO project_assets (project_id, asset_id, relationship_type, asset_type, linked_at)
            VALUES ($1::UUID, $2::UUID, $3, $4, NOW())
            ON CONFLICT (project_id, asset_id) 
            DO UPDATE SET 
                relationship_type = EXCLUDED.relationship_type,
                asset_type = EXCLUDED.asset_type
        """, project_id, asset.asset_id, asset.relationship, asset.asset_type)

async def insert_project_workflows(conn, project_id: str, workflows: List[LinkedWorkflow]):
    """Insert workflows into project_workflows relational table"""
    if not workflows:
        return
    
    for wf in workflows:
        if wf.workflow_instance_id:  # Only insert if instance ID provided
            await conn.execute("""
                INSERT INTO project_workflows (project_id, workflow_instance_id, workflow_type, linked_at)
                VALUES ($1::UUID, $2::UUID, $3, NOW())
                ON CONFLICT (project_id, workflow_instance_id) 
                DO UPDATE SET workflow_type = EXCLUDED.workflow_type
            """, project_id, wf.workflow_instance_id, wf.workflow_type)

async def upsert_project_risk_summary(conn, project_id: str, risk_data: Optional[LinkedRisk]):
    """Insert/update project risk summary in relational table"""
    if not risk_data:
        return
    
    await conn.execute("""
        INSERT INTO project_risk_summary (
            project_id, aggregated_risk_score, highest_risk_classification, last_calculated_at
        )
        VALUES ($1::UUID, $2, $3, NOW())
        ON CONFLICT (project_id) 
        DO UPDATE SET 
            aggregated_risk_score = EXCLUDED.aggregated_risk_score,
            highest_risk_classification = EXCLUDED.highest_risk_classification,
            last_calculated_at = NOW()
    """, project_id, risk_data.overall_risk_score, risk_data.risk_category)

# =====================================================
# RELATIONAL ASSET ENDPOINTS
# =====================================================

class ProjectAssetResponse(BaseModel):
    """Response model for project asset linkage"""
    project_id: str
    asset_id: str
    relationship_type: str
    asset_type: Optional[str]
    linked_at: datetime

class ProjectWorkflowResponse(BaseModel):
    """Response model for project workflow linkage"""
    project_id: str
    workflow_instance_id: str
    workflow_type: Optional[str]
    workflow_status: Optional[str]
    linked_at: datetime

class DegradationTrendInfo(BaseModel):
    """Degradation trend information for project assets"""
    accelerating_assets_count: int
    average_degradation_rate: Optional[float]
    fastest_degrading_asset_id: Optional[str]
    fastest_degradation_rate: Optional[float]
    assets_with_data: int

class ProjectRiskSummaryResponse(BaseModel):
    """Response model for project risk summary"""
    project_id: str
    aggregated_risk_score: Optional[float]
    critical_assets_count: int
    high_risk_assets_count: int
    medium_risk_assets_count: int
    low_risk_assets_count: int
    highest_risk_classification: Optional[str]
    last_calculated_at: datetime
    degradation_trend: Optional[DegradationTrendInfo] = None

@router.get("/{project_id}/assets", response_model=List[ProjectAssetResponse])
async def get_project_assets(
    project_id: str,
    authority_id: str = Depends(get_authority_from_header),
    relationship_type: Optional[str] = Query(None, description="Filter by relationship type")
):
    """
    Get all assets linked to a project (from relational table)
    
    **Authority Context**: Only returns assets if project belongs to requesting authority
    
    **Path Parameters**:
    - project_id: UUID of the project
    
    **Query Parameters**:
    - relationship_type: Filter by relationship (primary, secondary, dependent, related)
    
    **Returns**: List of linked assets with relationship metadata
    """
    pool = await get_db_pool()
    
    async with pool.acquire() as conn:
        # Verify project belongs to authority
        project_check = await conn.fetchval(
            "SELECT 1 FROM unified_projects WHERE project_id = $1::UUID AND authority_id = $2::UUID AND deleted_at IS NULL",
            project_id, authority_id
        )
        
        if not project_check:
            raise HTTPException(status_code=404, detail="Project not found")
        
        # Build query with optional filter
        if relationship_type:
            query = """
                SELECT project_id, asset_id, relationship_type, asset_type, linked_at
                FROM project_assets
                WHERE project_id = $1::UUID AND relationship_type = $2
                ORDER BY linked_at DESC
            """
            rows = await conn.fetch(query, project_id, relationship_type)
        else:
            query = """
                SELECT project_id, asset_id, relationship_type, asset_type, linked_at
                FROM project_assets
                WHERE project_id = $1::UUID
                ORDER BY relationship_type, linked_at DESC
            """
            rows = await conn.fetch(query, project_id)
        
        return [ProjectAssetResponse(**dict(row)) for row in rows]

@router.post("/{project_id}/assets", status_code=201)
async def link_asset_to_project(
    project_id: str,
    asset: LinkedAsset,
    authority_id: str = Depends(get_authority_from_header)
):
    """
    Link an asset to a project
    
    **Authority Context**: Only links if project belongs to requesting authority
    
    **Path Parameters**:
    - project_id: UUID of the project
    
    **Request Body**:
    - asset_id: UUID of asset to link
    - relationship: Relationship type (primary, secondary, dependent, related)
    - asset_type: Optional asset type descriptor
    
    **Returns**: Success message with asset linkage details
    """
    pool = await get_db_pool()
    
    async with pool.acquire() as conn:
        # Verify project belongs to authority
        project_check = await conn.fetchval(
            "SELECT 1 FROM unified_projects WHERE project_id = $1::UUID AND authority_id = $2::UUID AND deleted_at IS NULL",
            project_id, authority_id
        )
        
        if not project_check:
            raise HTTPException(status_code=404, detail="Project not found")
        
        # Insert asset linkage
        await conn.execute("""
            INSERT INTO project_assets (project_id, asset_id, relationship_type, asset_type, linked_at)
            VALUES ($1::UUID, $2::UUID, $3, $4, NOW())
            ON CONFLICT (project_id, asset_id) 
            DO UPDATE SET 
                relationship_type = EXCLUDED.relationship_type,
                asset_type = EXCLUDED.asset_type
        """, project_id, asset.asset_id, asset.relationship, asset.asset_type)
        
        return {
            "status": "success",
            "message": f"Asset {asset.asset_id} linked to project {project_id}",
            "relationship_type": asset.relationship
        }

@router.delete("/{project_id}/assets/{asset_id}", status_code=204)
async def unlink_asset_from_project(
    project_id: str,
    asset_id: str,
    authority_id: str = Depends(get_authority_from_header)
):
    """
    Unlink an asset from a project
    
    **Authority Context**: Only unlinks if project belongs to requesting authority
    
    **Path Parameters**:
    - project_id: UUID of the project
    - asset_id: UUID of asset to unlink
    
    **Returns**: 204 No Content on success
    """
    pool = await get_db_pool()
    
    async with pool.acquire() as conn:
        # Verify project belongs to authority
        project_check = await conn.fetchval(
            "SELECT 1 FROM unified_projects WHERE project_id = $1::UUID AND authority_id = $2::UUID AND deleted_at IS NULL",
            project_id, authority_id
        )
        
        if not project_check:
            raise HTTPException(status_code=404, detail="Project not found")
        
        # Delete asset linkage
        result = await conn.execute(
            "DELETE FROM project_assets WHERE project_id = $1::UUID AND asset_id = $2::UUID",
            project_id, asset_id
        )
        
        if result == "DELETE 0":
            raise HTTPException(status_code=404, detail="Asset linkage not found")
        
        return None

@router.get("/{project_id}/workflows", response_model=List[ProjectWorkflowResponse])
async def get_project_workflows(
    project_id: str,
    authority_id: str = Depends(get_authority_from_header)
):
    """
    Get all workflows linked to a project (from relational table)
    
    **Authority Context**: Only returns workflows if project belongs to requesting authority
    
    **Path Parameters**:
    - project_id: UUID of the project
    
    **Returns**: List of linked workflows with metadata
    """
    pool = await get_db_pool()
    
    async with pool.acquire() as conn:
        # Verify project belongs to authority
        project_check = await conn.fetchval(
            "SELECT 1 FROM unified_projects WHERE project_id = $1::UUID AND authority_id = $2::UUID AND deleted_at IS NULL",
            project_id, authority_id
        )
        
        if not project_check:
            raise HTTPException(status_code=404, detail="Project not found")
        
        query = """
            SELECT project_id, workflow_instance_id, workflow_type, workflow_status, linked_at
            FROM project_workflows
            WHERE project_id = $1::UUID
            ORDER BY linked_at DESC
        """
        
        rows = await conn.fetch(query, project_id)
        
        return [ProjectWorkflowResponse(**dict(row)) for row in rows]

@router.get("/{project_id}/risk-summary", response_model=ProjectRiskSummaryResponse)
async def get_project_risk_summary(
    project_id: str,
    authority_id: str = Depends(get_authority_from_header)
):
    """
    Get aggregated risk summary for a project (from relational table)
    
    **Authority Context**: Only returns risk if project belongs to requesting authority
    
    **Path Parameters**:
    - project_id: UUID of the project
    
    **Returns**: Aggregated risk data including degradation trends
    """
    pool = await get_db_pool()
    
    async with pool.acquire() as conn:
        # Verify project belongs to authority
        project_check = await conn.fetchval(
            "SELECT 1 FROM unified_projects WHERE project_id = $1::UUID AND authority_id = $2::UUID AND deleted_at IS NULL",
            project_id, authority_id
        )
        
        if not project_check:
            raise HTTPException(status_code=404, detail="Project not found")
        
        # Get risk summary from main database
        query = """
            SELECT 
                project_id, 
                aggregated_risk_score, 
                critical_assets_count,
                high_risk_assets_count,
                medium_risk_assets_count,
                low_risk_assets_count,
                highest_risk_classification,
                last_calculated_at
            FROM project_risk_summary
            WHERE project_id = $1::UUID
        """
        
        result = await conn.fetchrow(query, project_id)
        
        if not result:
            raise HTTPException(status_code=404, detail="Risk summary not found for this project")
        
        # Get linked assets for degradation trend analysis
        asset_query = "SELECT asset_id FROM project_assets WHERE project_id = $1::UUID"
        asset_rows = await conn.fetch(asset_query, project_id)
        asset_ids = [str(row['asset_id']) for row in asset_rows]
        
        # Initialize degradation trend data
        degradation_trend = None
        
        if asset_ids:
            # Query asset intelligence database for degradation data
            try:
                import asyncpg
                asset_db_config = {
                    'host': '127.0.0.1',
                    'port': 5433,
                    'database': 'digital_employees',
                    'user': 'asset_service',
                    'password': 'AssetIntel2026!SecurePass#AI'
                }
                
                asset_pool = await asyncpg.create_pool(**asset_db_config, min_size=1, max_size=2, command_timeout=10)
                
                async with asset_pool.acquire() as asset_conn:
                    # Get degradation data for all linked assets
                    degradation_query = """
                        SELECT 
                            asset_id,
                            degradation_rate,
                            is_accelerating
                        FROM asset_intelligence.asset_risk_assessment
                        WHERE asset_id = ANY($1::UUID[])
                          AND is_current = TRUE
                          AND time_horizon_years = 1
                          AND degradation_rate IS NOT NULL
                    """
                    
                    degradation_rows = await asset_conn.fetch(degradation_query, asset_ids)
                    
                    if degradation_rows:
                        # Calculate degradation trend metrics
                        accelerating_count = sum(1 for row in degradation_rows if row['is_accelerating'])
                        rates = [float(row['degradation_rate']) for row in degradation_rows if row['degradation_rate']]
                        
                        avg_rate = sum(rates) / len(rates) if rates else None
                        
                        # Find fastest degrading asset
                        fastest_asset = None
                        fastest_rate = None
                        if rates:
                            max_rate_row = max(degradation_rows, key=lambda r: float(r['degradation_rate']) if r['degradation_rate'] else 0)
                            fastest_asset = str(max_rate_row['asset_id'])
                            fastest_rate = float(max_rate_row['degradation_rate'])
                        
                        degradation_trend = DegradationTrendInfo(
                            accelerating_assets_count=accelerating_count,
                            average_degradation_rate=round(avg_rate, 4) if avg_rate else None,
                            fastest_degrading_asset_id=fastest_asset,
                            fastest_degradation_rate=round(fastest_rate, 4) if fastest_rate else None,
                            assets_with_data=len(degradation_rows)
                        )
                
                await asset_pool.close()
            
            except Exception as e:
                # Log error but don't fail the request
                import logging
                logging.warning(f"Failed to fetch degradation trend data for project {project_id}: {e}")
        
        # Build response with degradation trend
        response_data = dict(result)
        response_data['degradation_trend'] = degradation_trend
        
        return ProjectRiskSummaryResponse(**response_data)

# =====================================================
# CAUSAL CHAIN ANALYSIS ENDPOINT
# =====================================================

class CausalChainStepResponse(BaseModel):
    """Single step in causal chain"""
    step: int
    cause: str
    effect: str
    confidence: float
    evidence: List[str]
    mechanism: Optional[str] = None

class CausalTimeLagResponse(BaseModel):
    """Time lag between causal steps"""
    from_step: int
    to_step: int
    estimated_lag_months: int
    lag_confidence: float

class CausalConfidencePropagationResponse(BaseModel):
    """Confidence propagation through chain"""
    step: int
    initial_confidence: float
    propagated_confidence: float

class CausalAnalysisResponse(BaseModel):
    """Complete causal analysis response"""
    analysis_id: str
    project_id: str
    chain_steps: List[CausalChainStepResponse]
    time_lags: List[CausalTimeLagResponse]
    confidence_propagation: List[CausalConfidencePropagationResponse]
    chain_depth: int
    root_cause: str
    final_effect: str
    overall_confidence: float
    trigger_source: str
    analyzed_at: datetime

@router.get("/{project_id}/causal", response_model=CausalAnalysisResponse)
async def get_project_causal_analysis(
    project_id: str,
    authority_id: str = Depends(get_authority_from_header)
):
    """
    Get causal chain analysis for a project
    
    **Authority Context**: Only returns analysis if project belongs to requesting authority
    
    **Path Parameters**:
    - project_id: UUID of the project
    
    **Returns**: Latest causal chain analysis including:
    - chain_steps: Ordered cause-effect relationships (max 5 steps)
    - time_lags: Estimated temporal delays between steps
    - confidence_propagation: Confidence decay through the chain
    - overall_confidence: Final propagated confidence score
    
    **Example Response**:
    ```json
    {
      "chain_depth": 5,
      "root_cause": "Asset degradation accelerating",
      "final_effect": "Financial and infrastructure impact",
      "overall_confidence": 0.76,
      "chain_steps": [
        {
          "step": 1,
          "cause": "Asset degradation",
          "effect": "Elevated project risk score",
          "confidence": 0.95
        }
      ]
    }
    ```
    """
    if not CAUSAL_ENGINE_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Causal chain engine not available"
        )
    
    pool = await get_db_pool()
    
    async with pool.acquire() as conn:
        # Verify project belongs to authority
        project_check = await conn.fetchval(
            "SELECT 1 FROM unified_projects WHERE project_id = $1::UUID AND authority_id = $2::UUID AND deleted_at IS NULL",
            project_id, authority_id
        )
        
        if not project_check:
            raise HTTPException(status_code=404, detail="Project not found or access denied")
        
        # Get latest causal analysis using synchronous causal_engine (run in thread pool)
        try:
            import asyncio
            analysis = await asyncio.to_thread(fetch_latest_causal_analysis, project_id)
        except Exception as e:
            logger.error(f"Error fetching causal analysis: {e}")
            analysis = None
        
        if not analysis:
            # No analysis exists yet - trigger one now
            try:
                logger.info(f"Generating new causal analysis for project {project_id}")
                import asyncio
                analysis = await asyncio.to_thread(
                    generate_project_causal_chain,
                    project_id,
                    None,
                    'manual'
                )
                
            except Exception as e:
                logger.error(f"Failed to generate causal analysis for project {project_id}: {e}")
                raise HTTPException(
                    status_code=500,
                    detail=f"Failed to generate causal analysis: {str(e)}"
                )
        
        # Transform simplified causal_engine response to match expected format
        # Convert chain_steps from simplified format to detailed format
        chain_steps = []
        for step_data in analysis['chain_steps']:
            chain_steps.append(
                CausalChainStepResponse(
                    step=step_data['step'],
                    cause=step_data['title'],
                    effect=step_data['description'],
                    confidence=step_data['confidence'],
                    evidence=[f"{step_data['event']} detected"],
                    mechanism=f"Impact Level: {step_data['impact_level']}"
                )
            )
        
        # Time lags are already in the correct format from causal_engine
        time_lags = []
        for lag_data in analysis['time_lags']:
            time_lags.append(
                CausalTimeLagResponse(
                    from_step=lag_data['from_step'],
                    to_step=lag_data['to_step'],
                    estimated_lag_months=lag_data['estimated_lag_months'],
                    lag_confidence=lag_data['lag_confidence']
                )
            )
        
        # Confidence propagation is already in the correct format
        confidence_propagation = []
        for conf_data in analysis['confidence_propagation']:
            confidence_propagation.append(
                CausalConfidencePropagationResponse(
                    step=conf_data['step'],
                    initial_confidence=conf_data['initial_confidence'],
                    propagated_confidence=conf_data['propagated_confidence']
                )
            )
        
        # Use root cause and final effect from analysis
        return CausalAnalysisResponse(
            analysis_id=analysis['analysis_id'],
            project_id=analysis['project_id'],
            chain_steps=chain_steps,
            time_lags=time_lags,
            confidence_propagation=confidence_propagation,
            chain_depth=analysis['chain_depth'],
            root_cause=analysis['root_cause'],
            final_effect=analysis['final_effect'],
            overall_confidence=analysis['overall_confidence'],
            trigger_source=analysis['trigger_source'],
            analyzed_at=datetime.fromisoformat(analysis['analyzed_at'])
        )

# =====================================================
# NARRATIVE GENERATION ENDPOINT
# =====================================================

class NarrativeResponse(BaseModel):
    """Human-readable narrative summary response"""
    narrative_id: str
    project_id: str
    headline: str
    situation_summary: str
    main_causes: str
    possible_impacts: str
    confidence_level: float
    generated_from: str
    created_at: datetime

@router.get("/{project_id}/narrative", response_model=NarrativeResponse)
async def get_project_narrative(
    project_id: str,
    authority_id: str = Depends(get_authority_from_header)
):
    """
    Get human-readable decision narrative for a project
    
    **Authority Context**: Only returns narrative if project belongs to requesting authority
    
    **Path Parameters**:
    - project_id: UUID of the project
    
    **Returns**: Latest narrative summary including:
    - headline: Brief summary of project state
    - situation_summary: Current risk situation description
    - main_causes: Primary causes from causal analysis
    - possible_impacts: Potential future impacts
    - confidence_level: Confidence in the narrative (0-1)
    
    **Example Response**:
    ```json
    {
      "project_id": "...",
      "headline": "Moderate infrastructure risk detected requiring monitoring.",
      "situation_summary": "Current project risk score is 32.75 categorized as MODERATE.",
      "main_causes": "Accelerating asset degradation increasing failure probability.",
      "possible_impacts": "Potential service disruption and financial impact if unmanaged.",
      "confidence_level": 0.77
    }
    ```
    """
    if not NARRATIVE_ENGINE_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Narrative generation engine not available"
        )
    
    pool = await get_db_pool()
    
    async with pool.acquire() as conn:
        # Verify project belongs to authority
        project_check = await conn.fetchval(
            "SELECT 1 FROM unified_projects WHERE project_id = $1::UUID AND authority_id = $2::UUID AND deleted_at IS NULL",
            project_id, authority_id
        )
        
        if not project_check:
            raise HTTPException(status_code=404, detail="Project not found or access denied")
        
        # Get latest narrative using synchronous narrative_engine (run in thread pool)
        try:
            import asyncio
            narrative = await asyncio.to_thread(fetch_latest_narrative, project_id)
        except Exception as e:
            logger.error(f"Error fetching narrative: {e}")
            narrative = None
        
        if not narrative:
            # No narrative exists yet - trigger one now
            try:
                logger.info(f"Generating new narrative for project {project_id}")
                import asyncio
                narrative = await asyncio.to_thread(
                    generate_project_narrative,
                    project_id,
                    None,
                    'manual'
                )
                
            except Exception as e:
                logger.error(f"Failed to generate narrative for project {project_id}: {e}")
                raise HTTPException(
                    status_code=500,
                    detail=f"Failed to generate narrative: {str(e)}"
                )
        
        return NarrativeResponse(
            narrative_id=narrative['narrative_id'],
            project_id=narrative['project_id'],
            headline=narrative['headline'],
            situation_summary=narrative['situation_summary'],
            main_causes=narrative['main_causes'],
            possible_impacts=narrative['possible_impacts'],
            confidence_level=narrative['confidence_level'],
            generated_from=narrative['generated_from'],
            created_at=datetime.fromisoformat(narrative['created_at'])
        )

# =====================================================
# DECISION INTELLIGENCE ENDPOINT
# =====================================================

class DecisionOptionResponse(BaseModel):
    """Single decision option response"""
    decision_id: str
    option_type: str
    action_description: str
    expected_risk_reduction: float
    estimated_cost: float
    confidence_level: float

class DecisionOptionsResponse(BaseModel):
    """Complete decision options response"""
    project_id: str
    decision_options: List[DecisionOptionResponse]
    generated_at: datetime

@router.get("/{project_id}/decision-options", response_model=DecisionOptionsResponse)
async def get_project_decision_options(
    project_id: str,
    authority_id: str = Depends(get_authority_from_header)
):
    """
    Get structured decision options for a project
    
    **Authority Context**: Only returns decision options if project belongs to requesting authority
    
    **Path Parameters**:
    - project_id: UUID of the project
    
    **Returns**: 3 structured decision options:
    1. **Immediate Action** - High cost, high risk reduction
    2. **Monitoring** - Low cost, zero risk reduction
    3. **Delayed Action** - Medium cost, partial risk reduction
    
    These are OPTIONS, not RECOMMENDATIONS. The system presents factual alternatives
    without prescribing which to choose.
    
    **Example Response**:
    ```json
    {
      "project_id": "...",
      "decision_options": [
        {
          "option_type": "immediate_action",
          "action_description": "Perform maintenance or intervention immediately...",
          "expected_risk_reduction": 61.2,
          "estimated_cost": 1593000.0,
          "confidence_level": 0.80
        },
        {
          "option_type": "monitoring",
          "action_description": "Continue monitoring asset condition...",
          "expected_risk_reduction": 0.0,
          "estimated_cost": 7500.0,
          "confidence_level": 0.80
        },
        {
          "option_type": "delayed_action",
          "action_description": "Schedule intervention within next maintenance window...",
          "expected_risk_reduction": 30.6,
          "estimated_cost": 1274400.0,
          "confidence_level": 0.72
        }
      ],
      "generated_at": "2026-03-04T06:35:27"
    }
    ```
    """
    if not DECISION_ENGINE_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Decision intelligence engine not available"
        )
    
    pool = await get_db_pool()
    
    async with pool.acquire() as conn:
        # Verify project belongs to authority
        project_check = await conn.fetchval(
            "SELECT 1 FROM unified_projects WHERE project_id = $1::UUID AND authority_id = $2::UUID AND deleted_at IS NULL",
            project_id, authority_id
        )
        
        if not project_check:
            raise HTTPException(status_code=404, detail="Project not found or access denied")
        
        # Get latest decision options using synchronous decision_engine (run in thread pool)
        try:
            import asyncio
            decision_data = await asyncio.to_thread(fetch_latest_decision_options, project_id)
        except Exception as e:
            logger.error(f"Error fetching decision options: {e}")
            decision_data = None
        
        if not decision_data:
            # No decision options exist yet - trigger generation now
            try:
                logger.info(f"Generating new decision options for project {project_id}")
                import asyncio
                decision_data = await asyncio.to_thread(
                    generate_decision_options,
                    project_id,
                    None
                )
                
            except Exception as e:
                logger.error(f"Failed to generate decision options for project {project_id}: {e}")
                raise HTTPException(
                    status_code=500,
                    detail=f"Failed to generate decision options: {str(e)}"
                )
        
        # Convert to response model
        options = []
        for option in decision_data['decision_options']:
            options.append(
                DecisionOptionResponse(
                    decision_id=option['decision_id'],
                    option_type=option['option_type'],
                    action_description=option['action_description'],
                    expected_risk_reduction=option['expected_risk_reduction'],
                    estimated_cost=option['estimated_cost'],
                    confidence_level=option['confidence_level']
                )
            )
        
        return DecisionOptionsResponse(
            project_id=decision_data['project_id'],
            decision_options=options,
            generated_at=datetime.fromisoformat(decision_data['generated_at'])
        )

# =====================================================
# WORKFLOW ACTION TRIGGER ENDPOINT
# =====================================================

class StartActionRequest(BaseModel):
    """Request to start workflow action from decision option"""
    decision_id: str = Field(..., description="UUID of the decision option to execute")
    initiated_by: str = Field(..., description="User/authority identifier initiating the action")

class ActionResponse(BaseModel):
    """Workflow action trigger response"""
    action_id: str
    project_id: str
    decision_id: str
    workflow_instance_id: str
    action_type: str
    action_status: str
    workflow_template: str
    created_at: datetime

# =====================================================
# EXECUTIVE SUMMARY MODELS
# =====================================================

class RiskSummary(BaseModel):
    """Risk state summary"""
    score: Optional[float]
    category: Optional[str]
    available: bool

class CauseSummary(BaseModel):
    """Causal analysis summary"""
    root_cause: Optional[str]
    impact: Optional[str]
    chain_depth: Optional[int]
    available: bool

class SimulationSummary(BaseModel):
    """Simulation results summary"""
    risk_reduction: Optional[float]
    estimated_cost: Optional[float]
    simulation_type: Optional[str]
    projected_risk: Optional[float]
    available: bool

class NarrativeSummary(BaseModel):
    """Narrative summary"""
    headline: Optional[str]
    situation_summary: Optional[str]
    available: bool

class DecisionSummary(BaseModel):
    """Decision option summary"""
    decision_id: str
    type: str
    risk_reduction: Optional[float]
    estimated_cost: Optional[float]
    confidence: Optional[float]

class DataCompleteness(BaseModel):
    """Data availability metrics"""
    risk_available: bool
    causal_available: bool
    simulation_available: bool
    narrative_available: bool
    decisions_count: int

class ExecutiveSummaryResponse(BaseModel):
    """Executive summary aggregating full project intelligence pipeline"""
    project_id: str
    project_name: str
    project_status: str
    priority: str
    generated_at: str
    risk: RiskSummary
    cause: CauseSummary
    simulation: SimulationSummary
    narrative: NarrativeSummary
    decisions: List[DecisionSummary]
    confidence: float
    data_completeness: DataCompleteness

# =====================================================
# SPATIAL INTELLIGENCE MODELS
# =====================================================

class SpatialConflict(BaseModel):
    """Individual spatial conflict or risk"""
    conflict_type: str
    conflicting_object_id: Optional[str]
    conflicting_object_name: Optional[str]
    description: str
    risk_level: str
    confidence_score: float
    suggested_action: str
    detected_from: str

class ConflictsByType(BaseModel):
    """Conflict counts by type"""
    project_overlaps: int
    infrastructure_conflicts: int
    ownership_conflicts: int
    historical_signals: int
    geological_risks: int

class RiskSummaryStats(BaseModel):
    """Risk breakdown statistics"""
    critical_issues: int
    high_risk_issues: int
    medium_risk_issues: int
    low_risk_issues: int

class SpatialIntelligenceResponse(BaseModel):
    """Comprehensive spatial intelligence analysis"""
    project_id: str
    project_name: str
    analysis_timestamp: str
    overall_risk_level: str
    overall_confidence: float
    total_conflicts_found: int
    conflicts_by_type: ConflictsByType
    conflicts: List[SpatialConflict]
    summary: RiskSummaryStats
    recommendations: List[str]

@router.post("/{project_id}/start-action", response_model=ActionResponse)
async def start_project_action(
    project_id: str,
    request: StartActionRequest,
    authority_id: str = Depends(get_authority_from_header)
):
    """
    Start workflow action from decision option
    
    Converts a selected decision option into an executable workflow instance.
    Creates action record, workflow instance, and audit log entry.
    
    **Authority Context**: Only allows action if project belongs to requesting authority
    
    **Path Parameters**:
    - project_id: UUID of the project
    
    **Request Body**:
    - decision_id: UUID of the decision option to execute (from /decision-options endpoint)
    - initiated_by: User identifier (email, username, or authority ID)
    
    **Returns**: Action details including workflow instance ID and status
    
    **Action Type Mapping**:
    - immediate_action → maintenance_workflow (4-step immediate intervention)
    - monitoring → monitoring_workflow (3-step continuous monitoring)
    - delayed_action → scheduled_maintenance_workflow (4-step planned maintenance)
    
    **Action Status Values**:
    - initiated: Action created, workflow pending execution
    - in_progress: Workflow actively executing (future enhancement)
    - completed: Workflow finished successfully (future enhancement)
    - cancelled: Action manually stopped (future enhancement)
    
    **Example Request**:
    ```json
    {
      "decision_id": "afa2e7ae-184b-4714-be48-d50cccfa928d",
      "initiated_by": "admin@authority.gov"
    }
    ```
    
    **Example Response**:
    ```json
    {
      "action_id": "f7b3e8c2-9a4d-4e1f-b6c7-8d2f9a1e3c5b",
      "project_id": "ec2340ff-dc5b-499f-ada4-9e36329ff904",
      "decision_id": "afa2e7ae-184b-4714-be48-d50cccfa928d",
      "workflow_instance_id": "a1b2c3d4-e5f6-4a5b-8c9d-0e1f2a3b4c5d",
      "action_type": "immediate_action",
      "action_status": "initiated",
      "workflow_template": "maintenance_workflow",
      "created_at": "2026-03-04T08:15:30"
    }
    ```
    
    **Database Tables Updated**:
    - workflow_instances: New workflow instance created
    - project_decision_actions: Action record created
    - decision_intelligence_log: Audit event logged
    """
    if not WORKFLOW_ENGINE_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Workflow action engine not available"
        )
    
    pool = await get_db_pool()
    
    async with pool.acquire() as conn:
        # Verify project belongs to authority
        project_check = await conn.fetchval(
            "SELECT 1 FROM unified_projects WHERE project_id = $1::UUID AND authority_id = $2::UUID AND deleted_at IS NULL",
            project_id, authority_id
        )
        
        if not project_check:
            raise HTTPException(
                status_code=404,
                detail="Project not found or access denied"
            )
        
        # Trigger workflow action (run synchronous function in thread pool)
        try:
            import asyncio
            result = await asyncio.to_thread(
                trigger_decision_action,
                project_id,
                request.decision_id,
                request.initiated_by,
                None  # Let function create its own connection
            )
            
            return ActionResponse(
                action_id=result['action_id'],
                project_id=result['project_id'],
                decision_id=result['decision_id'],
                workflow_instance_id=result['workflow_instance_id'],
                action_type=result['action_type'],
                action_status=result['action_status'],
                workflow_template=result['workflow_template'],
                created_at=datetime.fromisoformat(result['created_at'])
            )
            
        except ValueError as ve:
            # Decision not found or invalid mapping
            raise HTTPException(
                status_code=400,
                detail=str(ve)
            )
        except Exception as e:
            logger.error(f"Failed to trigger workflow action: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Failed to trigger workflow action: {str(e)}"
            )

# =====================================================
# EXECUTIVE SUMMARY ENDPOINT
# =====================================================

@router.get(
    "/{project_id}/executive-summary",
    response_model=ExecutiveSummaryResponse,
    summary="Get Executive Summary",
    description="""
    Aggregate project intelligence pipeline into unified executive summary.
    
    Combines data from:
    - Risk Analysis (project_risk_summary)
    - Causal Analysis (project_causal_analysis)
    - Simulation Results (project_simulations)
    - Narrative Generation (project_narratives)
    - Decision Options (project_decision_options)
    
    If data exists, returns aggregated summary.
    If data is missing, indicates availability status in response.
    """
)
async def get_executive_summary(
    project_id: str,
    authority_id: str = Header(..., alias="X-Authority-ID")
):
    """
    Generate executive summary for a project.
    
    Returns:
        ExecutiveSummaryResponse: Aggregated intelligence data
        
    Raises:
        404: Project not found or no access
        503: Executive summary engine not available
        500: Server error
    """
    if not EXECUTIVE_SUMMARY_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Executive summary engine is not available"
        )
    
    try:
        # Verify project belongs to requesting authority
        pool = await get_db_pool()
        async with pool.acquire() as conn:
            project_check = await conn.fetchrow(
                """
                SELECT project_id, project_name
                FROM unified_projects
                WHERE project_id = $1 AND authority_id = $2 AND deleted_at IS NULL
                """,
                project_id,
                authority_id
            )
            
            if not project_check:
                raise HTTPException(
                    status_code=404,
                    detail="Project not found or access denied"
                )
        
        # Generate summary (runs in thread pool to avoid blocking)
        summary = await asyncio.to_thread(
            generate_executive_summary,
            project_id
        )
        
        return ExecutiveSummaryResponse(**summary)
        
    except HTTPException:
        raise
    except ValueError as ve:
        raise HTTPException(
            status_code=404,
            detail=str(ve)
        )
    except Exception as e:
        logger.error(f"Failed to generate executive summary: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate executive summary: {str(e)}"
        )

# =====================================================
# SPATIAL INTELLIGENCE ENDPOINT
# =====================================================

@router.get(
    "/{project_id}/spatial-intelligence",
    response_model=SpatialIntelligenceResponse,
    summary="Get Spatial Intelligence Analysis",
    description="""
    Advanced spatial intelligence system detecting conflicts and hidden risks.
    
    Analyzes:
    - Direct spatial conflicts (project & infrastructure overlaps)
    - Ownership conflicts (land registry intersections)
    - Historical activity signals (excavation patterns from satellite imagery)
    - Geological risks (soil stability, subsidence)
    
    Uses PostGIS operations (ST_Intersects, ST_Overlap, ST_DWithin) for precision.
    Works even when infrastructure data is incomplete by analyzing historical signals.
    
    Returns comprehensive risk assessment with confidence scores and mitigation suggestions.
    """
)
async def get_spatial_intelligence(
    project_id: str,
    authority_id: str = Header(..., alias="X-Authority-ID")
):
    """
    Analyze project spatial context and detect conflicts.
    
    Returns:
        SpatialIntelligenceResponse: Comprehensive spatial analysis with detected conflicts
        
    Raises:
        404: Project not found or no access
        503: Spatial intelligence engine not available
        500: Server error
    """
    if not SPATIAL_INTELLIGENCE_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Spatial intelligence engine is not available"
        )
    
    try:
        # Verify project belongs to requesting authority
        pool = await get_db_pool()
        async with pool.acquire() as conn:
            project_check = await conn.fetchrow(
                """
                SELECT project_id, project_name
                FROM unified_projects
                WHERE project_id = $1 AND authority_id = $2 AND deleted_at IS NULL
                """,
                project_id,
                authority_id
            )
            
            if not project_check:
                raise HTTPException(
                    status_code=404,
                    detail="Project not found or access denied"
                )
        
        # Run spatial analysis (in thread pool to avoid blocking)
        analysis = await asyncio.to_thread(
            analyze_project_spatial_context,
            project_id
        )
        
        return SpatialIntelligenceResponse(**analysis)
        
    except HTTPException:
        raise
    except ValueError as ve:
        raise HTTPException(
            status_code=404,
            detail=str(ve)
        )
    except Exception as e:
        logger.error(f"Failed to analyze spatial intelligence: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to analyze spatial intelligence: {str(e)}"
        )

# =====================================================
# HEALTH CHECK
# =====================================================

@router.get("/health/status")
async def health_check():
    """Health check for projects router"""
    try:
        pool = await get_db_pool()
        async with pool.acquire() as conn:
            project_count = await conn.fetchval("SELECT COUNT(*) FROM unified_projects")
            asset_link_count = await conn.fetchval("SELECT COUNT(*) FROM project_assets")
            workflow_link_count = await conn.fetchval("SELECT COUNT(*) FROM project_workflows")
            risk_summary_count = await conn.fetchval("SELECT COUNT(*) FROM project_risk_summary")
            
            return {
                "status": "healthy",
                "router": "unified_projects",
                "architecture": "relational",
                "total_projects": project_count,
                "total_asset_links": asset_link_count,
                "total_workflow_links": workflow_link_count,
                "total_risk_summaries": risk_summary_count,
                "timestamp": datetime.utcnow().isoformat()
            }
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Service unavailable: {str(e)}")
