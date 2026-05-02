import os
from fastapi import APIRouter, Header, HTTPException, BackgroundTasks, UploadFile, File, Form
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import json
import csv
import io
from uuid import UUID
from datetime import datetime, date
import asyncpg
import asyncio
import requests

try:
    from geopy.geocoders import Nominatim
except Exception:
    Nominatim = None

router = APIRouter(prefix="/api/v1/workspace", tags=["Engineering Workspace"])


def _parse_date(v) -> 'date | None':
    """Convert a string like '2026-04-01' or a date object to datetime.date for asyncpg."""
    if not v:
        return None
    if isinstance(v, date):
        return v
    try:
        return datetime.strptime(str(v)[:10], "%Y-%m-%d").date()
    except Exception:
        return None

_pool = None
async def get_db_pool():
    global _pool
    if not _pool:
        _pool = await asyncpg.create_pool(
            f"postgresql://digital:{os.getenv('DB_PASSWORD', '')}@localhost:5433/digital_employees"
        )
    return _pool

# Execute table creations lazily
_tables_created = False


def _geocode_location_text(location_text: Optional[str]) -> tuple[Optional[float], Optional[float]]:
    """Resolve textual address to coordinates using GeoPy when available, then Nominatim HTTP fallback."""
    if not location_text or not location_text.strip():
        return None, None

    query = location_text.strip()

    if Nominatim is not None:
        try:
            geolocator = Nominatim(user_agent="digital_employees_spatial_bridge")
            loc = geolocator.geocode(query, timeout=8)
            if loc:
                return float(loc.latitude), float(loc.longitude)
        except Exception:
            pass

    try:
        res = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": query, "format": "json", "limit": 1},
            headers={"User-Agent": "digital_employees_spatial_bridge/1.0"},
            timeout=8,
        )
        if res.ok:
            payload = res.json()
            if payload:
                return float(payload[0]["lat"]), float(payload[0]["lon"])
    except Exception:
        pass

    return None, None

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

            -- Phase 10: Soft delete columns
            ALTER TABLE workspace.projects ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMPTZ;
            ALTER TABLE workspace.projects ADD COLUMN IF NOT EXISTS deleted_by TEXT;
            ALTER TABLE workspace.project_sites ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMPTZ;
            ALTER TABLE workspace.project_sites ADD COLUMN IF NOT EXISTS deleted_by TEXT;
            ALTER TABLE workspace.layers ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMPTZ;
            ALTER TABLE workspace.layers ADD COLUMN IF NOT EXISTS deleted_by TEXT;
            ALTER TABLE workspace.assets ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMPTZ;
            ALTER TABLE workspace.assets ADD COLUMN IF NOT EXISTS deleted_by TEXT;

            -- Phase 12.3B: Ensure project_id and site_id columns exist on assets
            -- (these were missing from the base CREATE TABLE, causing import_geojson to always fail with 500)
            ALTER TABLE workspace.assets ADD COLUMN IF NOT EXISTS project_id TEXT;
            ALTER TABLE workspace.assets ADD COLUMN IF NOT EXISTS site_id INTEGER;

            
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

            -- Phase 10: Audit log table
            CREATE TABLE IF NOT EXISTS workspace.audit_log (
                id BIGSERIAL PRIMARY KEY,
                entity_type TEXT NOT NULL,
                entity_id TEXT NOT NULL,
                action TEXT NOT NULL,
                user_id TEXT,
                payload JSONB,
                created_at TIMESTAMPTZ DEFAULT NOW()
            );
        """)
        _tables_created = True

class ProjectBase(BaseModel):
    name: str
    code: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = "active"
    budget: Optional[float] = None
    organization: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    primary_admin_user_id: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    location_name: Optional[str] = None

class LayerBase(BaseModel):
    project_id: str
    name: str
    parent_layer_id: Optional[str] = None
    layer_type: Optional[str] = None
    description: Optional[str] = None
    owner_name: Optional[str] = None
    owner_email: Optional[str] = None
    owner_phone: Optional[str] = None
    # ── Real FK fields (integer references) ──────────────────────────────────
    department_id: Optional[int] = None          # FK → workspace.departments.id
    responsible_employee_id: Optional[int] = None # FK → workspace.employees.id
    responsible_role: Optional[str] = None
    managing_department_id: Optional[int] = None  # FK → workspace.departments.id
    site_id: Optional[int] = None               # FK → workspace.project_sites.id
    status: str = "ACTIVE"
    color: str = "#3b82f6"
    visible: bool = True
    # ── Deprecated text fields (accepted but ignored in DB writes) ──────────
    department: Optional[str] = None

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
    site_id: Optional[int] = None  # FK → workspace.project_sites.id

# ─── Permission constants ────────────────────────────────────────────────────
ADMIN_ROLES     = {'super_admin', 'project_admin'}
SITE_ADMIN_ROLES = {'super_admin', 'project_admin', 'site_manager'}
WRITE_ROLES     = {'super_admin', 'project_admin', 'site_manager', 'layer_owner', 'operator'}
SUB_LAYER_ROLES = {'super_admin', 'project_admin', 'site_manager', 'layer_owner'}
ALL_ROLES       = {'super_admin', 'project_admin', 'site_manager', 'layer_owner', 'operator', 'viewer'}

async def get_user_project_role(conn, project_id: int, user_id: Optional[str], header_role: Optional[str]) -> str:
    """
    Returns the effective workspace role for a user in a project.
    - 'super_admin' header role always bypasses DB lookup (system-level admin).
    - Otherwise queries workspace.project_memberships.
    - Returns 'none' if no membership found.
    """
    if header_role == 'super_admin':
        return 'super_admin'
    if not user_id or not user_id.strip().isdigit():
        return 'none'
    row = await conn.fetchrow(
        """SELECT role FROM workspace.project_memberships
           WHERE project_id = $1 AND employee_id = $2 AND status = 'active'""",
        project_id, int(user_id)
    )
    return row['role'] if row else 'none'

async def get_user_site_ids(conn, project_id: int, user_id: Optional[str], role: str) -> Optional[list]:
    """
    Returns list of accessible site_ids for a user.
    - super_admin / project_admin → None  (means all sites)
    - site_manager → only assigned sites from workspace.site_memberships
    - layer_owner / operator / viewer → None (site filtering is layer-based, not site-based)
    """
    if role in ('super_admin', 'project_admin', 'layer_owner', 'operator', 'viewer'):
        return None  # unrestricted at site level
    if role == 'site_manager' and user_id and user_id.strip().isdigit():
        rows = await conn.fetch(
            """SELECT site_id FROM workspace.site_memberships
               WHERE employee_id = $1 AND project_id = $2 AND status = 'active'""",
            int(user_id), project_id
        )
        return [r['site_id'] for r in rows] if rows else []
    return None

async def can_write_to_site(conn, project_id: int, site_id: Optional[int],
                             user_id: Optional[str], role: str) -> bool:
    """
    Super admin / project_admin → always yes.
    site_manager → only if this site_id is in their site_memberships.
    layer_owner / operator → yes (layer-level check handles restriction).
    viewer → no.
    """
    if role in ('super_admin', 'project_admin'):
        return True
    if role == 'viewer' or role == 'none':
        return False
    if role == 'site_manager':
        if site_id is None:
            return False  # site_manager must have an explicit site_id
        if not user_id or not user_id.strip().isdigit():
            return False
        row = await conn.fetchrow(
            """SELECT id FROM workspace.site_memberships
               WHERE employee_id = $1 AND site_id = $2 AND status = 'active'""",
            int(user_id), site_id
        )
        return row is not None
    return True  # layer_owner, operator


# ─── Phase 10: Audit Log Helper ─────────────────────────────────────────────
async def log_action(conn, entity_type: str, entity_id: str, action: str,
                     user_id: Optional[str], payload: dict = None):
    """يُسجّل كل عملية إنشاء/تحديث/حذف في workspace.audit_log"""
    try:
        await conn.execute(
            """INSERT INTO workspace.audit_log (entity_type, entity_id, action, user_id, payload)
               VALUES ($1, $2, $3, $4, $5::jsonb)""",
            entity_type, entity_id, action, user_id, json.dumps(payload or {})
        )
    except Exception as exc:
        print(f"[audit_log] فشل التسجيل: {exc}")


@router.get("/projects")
async def get_projects():
    """المصدر الموحد للمشاريع: workspace.projects + projects_core.projects"""
    await init_tables()
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT id::text, name, code, description, status, budget, organization,
                   start_date::text, end_date::text, latitude, longitude, location_name,
                   primary_admin_user_id, created_at,
                   NULL::int AS progress_pct, NULL::text AS priority,
                   NULL::numeric AS spent, NULL::text AS department
            FROM workspace.projects
            WHERE deleted_at IS NULL
            UNION ALL
            SELECT id::text, name, code, description, status, budget::numeric, department AS organization,
                   start_date::text, end_date::text, lat AS latitude, lon AS longitude,
                   NULL AS location_name, NULL AS primary_admin_user_id, created_at,
                   progress_pct, priority, spent, department
            FROM projects_core.projects
            WHERE NOT EXISTS (
                SELECT 1 FROM workspace.projects wp
                WHERE wp.code = projects_core.projects.code AND wp.deleted_at IS NULL
            )
            ORDER BY created_at DESC NULLS LAST
        """)
        return [{
            "id": r["id"],
            "name": r["name"],
            "code": r.get("code"),
            "description": r.get("description"),
            "status": r.get("status"),
            "priority": r.get("priority"),
            "progress_percentage": r.get("progress_pct"),
            "budget": float(r["budget"]) if r.get("budget") else None,
            "budget_spent": float(r["spent"]) if r.get("spent") else None,
            "organization": r.get("organization") or r.get("department"),
            "department": r.get("department") or r.get("organization"),
            "start_date": str(r.get("start_date")) if r.get("start_date") else None,
            "end_date": str(r.get("end_date")) if r.get("end_date") else None,
            "latitude": float(r["latitude"]) if r.get("latitude") else None,
            "longitude": float(r["longitude"]) if r.get("longitude") else None,
            "location_name": r.get("location_name"),
            "primary_admin_user_id": r.get("primary_admin_user_id"),
        } for r in rows]


@router.post("/projects/import_geojson")
async def import_geojson_project(
    payload: dict,
    x_user_id: Optional[str] = Header(None),
):
    """
    Phase 13C — Grounded GIS Import.
    Persists GeoJSON/KMZ-converted features into workspace.assets with:
    - tenant_id (resolved from workspace.projects — mandatory)
    - project_id, layer_id, geometry, import_batch UUID
    - Full audit log in workspace.ingestion_audit
    Returns structured error on failure; never a generic fallback.
    """
    from ai_orchestrator.ingestion_persistence import persist_geojson_to_assets
    await init_tables()
    pool = await get_db_pool()

    project_id = payload.get("project_id")
    layer_id = payload.get("layer_id")
    source_file = str(payload.get("name", "upload"))
    geojson = payload.get("geojson", {})
    site_id_raw = payload.get("site_id")
    site_id = int(site_id_raw) if site_id_raw and str(site_id_raw).isdigit() else None

    # Normalise geojson
    if isinstance(geojson, str):
        try:
            geojson = json.loads(geojson)
        except Exception:
            geojson = {}

    features = geojson.get("features", [])
    if not features and geojson.get("type") == "Feature":
        features = [geojson]

    if not project_id:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "project_id is required",
                "grounded": False,
                "features_inserted": 0,
            }
        )

    if not layer_id:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "layer_id is required — please create and select a layer first",
                "grounded": False,
                "features_inserted": 0,
            }
        )

    result = await persist_geojson_to_assets(
        pool,
        project_id=str(project_id),
        layer_id=str(layer_id),
        geojson_features=features,
        source_file=source_file,
        source_format="geojson",
        site_id=site_id,
        uploaded_by=x_user_id or "web",
    )

    if not result["success"]:
        raise HTTPException(
            status_code=422,
            detail={
                "error": result.get("error", "Persistence failed — 0 features inserted"),
                "grounded": False,
                "batch_id": result["batch_id"],
                "features_parsed": result["features_parsed"],
                "features_inserted": result["features_inserted"],
                "failure_reasons": result["failure_reasons"][:5],
            }
        )

    return {
        "success": True,
        "grounded": True,
        "message": f"Imported {result['features_inserted']} features into layer.",
        "batch_id": result["batch_id"],
        "tenant_id": result["tenant_id"],
        "inserted_ids": result["inserted_ids"],
        "deleted_stale": result["deleted_stale"],
        "features_parsed": result["features_parsed"],
        "features_inserted": result["features_inserted"],
        "features_failed": result["features_failed"],
        "failure_reasons": result["failure_reasons"][:5],
        "source": result["source"],
    }

@router.post("/projects")
async def create_project(
    project: ProjectBase,
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
    x_user_id: Optional[str] = Header(None, alias="X-User-Id"),
    x_employee_id: Optional[str] = Header(None, alias="X-Employee-ID"),
):
    """إنشاء مشروع جديد في workspace.projects (المصدر الوحيد)"""
    tenant_id = x_tenant_id or "aaaaaaaa-0000-4000-a000-000000000001"
    # تحديد employee_id من الهيدر
    creator_id_str = x_user_id or x_employee_id or ""

    resolved_lat = project.latitude
    resolved_lon = project.longitude
    if (resolved_lat is None or resolved_lon is None) and project.location_name:
        g_lat, g_lon = _geocode_location_text(project.location_name)
        if resolved_lat is None:
            resolved_lat = g_lat
        if resolved_lon is None:
            resolved_lon = g_lon

    await init_tables()
    pool = await get_db_pool()

    # asyncpg expects datetime.date objects for DATE columns, not strings
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO workspace.projects
                (name, code, description, status, budget, organization,
                 start_date, end_date, latitude, longitude, location_name,
                 primary_admin_user_id, tenant_id)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13)
            RETURNING id;
        """,
            project.name, project.code, project.description, project.status,
            project.budget, project.organization,
            _parse_date(project.start_date), _parse_date(project.end_date),
            resolved_lat, resolved_lon, project.location_name,
            project.primary_admin_user_id, tenant_id
        )
        new_id = row["id"]
        await log_action(conn, "project", str(new_id), "create", creator_id_str or None, {"name": project.name})
        # إضافة المنشئ كـ project_admin تلقائياً
        if creator_id_str and creator_id_str.strip().isdigit():
            emp_id = int(creator_id_str.strip())
            try:
                emp_exists = await conn.fetchval(
                    "SELECT id FROM workspace.employees WHERE id = $1", emp_id)
                if emp_exists:
                    await conn.execute("""
                        INSERT INTO workspace.project_memberships
                            (project_id, employee_id, role, status)
                        VALUES ($1, $2, 'project_admin', 'active')
                        ON CONFLICT (project_id, employee_id) DO NOTHING
                    """, new_id, emp_id)
            except Exception as e:
                print(f"[project_memberships] فشل إضافة العضوية: {e}")
        return {
            "id": str(new_id),
            **project.dict(),
            "latitude": resolved_lat,
            "longitude": resolved_lon,
        }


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
        rows = await conn.fetch("""
            SELECT l.id, l.project_id, l.parent_layer_id, l.name, l.layer_type, l.description,
                   l.owner_name, l.owner_email, l.owner_phone, l.department,
                   l.department_id, l.responsible_employee_id, l.responsible_role,
                   l.managing_department_id, l.status, l.color, l.visible,
                   d.name AS department_name, d.name_ar AS department_name_ar,
                   e.name AS employee_name, e.role AS employee_role
            FROM workspace.layers l
            LEFT JOIN workspace.departments d ON d.id = l.department_id
            LEFT JOIN workspace.employees e ON e.id = l.responsible_employee_id
            WHERE l.project_id = $1
        """, int(projectId))
        return [{
            "id": str(r["id"]),
            "projectId": str(r["project_id"]),
            "parentId": str(r["parent_layer_id"]) if r["parent_layer_id"] else None,
            "name": r["name"],
            "layer_type": r.get("layer_type"),
            "description": r["description"],
            "owner_name": r["owner_name"],
            "owner_email": r.get("owner_email"),
            "owner_phone": r.get("owner_phone"),
            "department_id": r.get("department_id"),
            "department_name": r.get("department_name"),
            "department_name_ar": r.get("department_name_ar"),
            "responsible_employee_id": r.get("responsible_employee_id"),
            "employee_name": r.get("employee_name"),
            "employee_role": r.get("employee_role"),
            "responsible_role": r.get("responsible_role"),
            "managing_department_id": r.get("managing_department_id"),
            "status": r.get("status"),
            "color": r["color"],
            "visible": r["visible"],
        } for r in rows]

@router.post("/layers")

class LayerPatch(BaseModel):
    name: Optional[str] = None
    department_id: Optional[int] = None
    responsible_employee_id: Optional[int] = None
    responsible_role: Optional[str] = None
    managing_department_id: Optional[int] = None
    status: Optional[str] = None

@router.post("/projects/{project_id}/layers/main")
async def create_main_layer(
    project_id: str,
    layer: LayerBase,
    x_user_role: Optional[str] = Header(None),
    x_user_id: Optional[str] = Header(None)
):
    await init_tables()
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        role = await get_user_project_role(conn, int(project_id), x_user_id, x_user_role)
        if role not in ADMIN_ROLES and role != 'site_manager':
            raise HTTPException(
                status_code=403,
                detail=f"Permission denied: creating main layers requires project_admin, site_manager, or super_admin. Your role: '{role}'"
            )
        # site_manager can only create layers on their assigned sites
        if role == 'site_manager':
            allowed = await can_write_to_site(conn, int(project_id), layer.site_id, x_user_id, role)
            if not allowed:
                raise HTTPException(
                    status_code=403,
                    detail=f"Permission denied: site_manager can only create layers on their assigned site(s)"
                )
        row = await conn.fetchrow("""
            INSERT INTO workspace.layers (
                project_id, name, layer_type, description, owner_name,
                department_id, responsible_employee_id, responsible_role,
                managing_department_id, site_id, status, color, visible
            )
            VALUES ($1, $2, 'main', $3, $4, $5, $6, $7, $8, $9, $10, $11, $12) RETURNING id;
        """, int(project_id), layer.name, layer.description, layer.owner_name,
             layer.department_id, layer.responsible_employee_id, layer.responsible_role,
             layer.managing_department_id, layer.site_id, layer.status or 'ACTIVE',
             layer.color, layer.visible)
        new_id = str(row["id"])
        await log_action(conn, "layer", new_id, "create", x_user_id, {"name": layer.name, "layer_type": "main", "project_id": project_id})
        return {"id": new_id, **layer.dict(), "projectId": project_id, "parentId": None, "layer_type": "main", "siteId": layer.site_id}

@router.post("/projects/{project_id}/layers/sub")
async def create_sub_layer(
    project_id: str, 
    layer: LayerBase,
    x_user_role: Optional[str] = Header(None),
    x_user_id: Optional[str] = Header(None)
):
    if not layer.parent_layer_id:
        raise HTTPException(status_code=400, detail="parent_layer_id is required for sub layers")
    await init_tables()
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        parent = await conn.fetchrow("""
            SELECT id, project_id, layer_type, responsible_employee_id, owner_name 
            FROM workspace.layers 
            WHERE id = $1::uuid
        """, layer.parent_layer_id)

        if not parent:
            raise HTTPException(status_code=404, detail="Parent layer not found")
        if str(parent['project_id']) != str(project_id):
            raise HTTPException(status_code=400, detail="Parent layer belongs to a different project")
        if parent['layer_type'] != 'main' and parent['layer_type'] is not None:
             raise HTTPException(status_code=400, detail="Sublayers can only be added to main layers")

        role = await get_user_project_role(conn, int(project_id), x_user_id, x_user_role)
        # layer_owner can create subs only under their own responsible main layer
        if role in ADMIN_ROLES:
            pass  # full access
        elif role == 'site_manager':
            # site_manager can create sub-layers on their assigned sites
            parent_site = await conn.fetchval(
                "SELECT site_id FROM workspace.layers WHERE id = $1::uuid", layer.parent_layer_id)
            allowed = await can_write_to_site(conn, int(project_id), parent_site, x_user_id, role)
            if not allowed:
                raise HTTPException(status_code=403,
                    detail="Permission denied: site_manager can only add sublayers on their assigned site")
        elif role == 'layer_owner':
            parent_emp_id = parent.get('responsible_employee_id')
            if not x_user_id or not x_user_id.strip().isdigit() or int(x_user_id) != parent_emp_id:
                raise HTTPException(
                    status_code=403,
                    detail="Permission denied: layer_owner can only add sublayers under their own assigned main layer"
                )
        else:
            raise HTTPException(
                status_code=403,
                detail=f"Permission denied: role '{role}' cannot create sublayers"
            )

        # Sublayer inherits site_id from parent if not explicitly provided
        parent_site = await conn.fetchval(
            "SELECT site_id FROM workspace.layers WHERE id = $1::uuid", layer.parent_layer_id
        )
        effective_site_id = layer.site_id if layer.site_id is not None else parent_site

        row = await conn.fetchrow("""
            INSERT INTO workspace.layers (
                project_id, parent_layer_id, name, layer_type, description, owner_name,
                department_id, responsible_employee_id, responsible_role,
                managing_department_id, site_id, status, color, visible
            )
            VALUES ($1, $2::uuid, $3, 'sub', $4, $5, $6, $7, $8, $9, $10, $11, $12, $13) RETURNING id;
        """, int(project_id), layer.parent_layer_id, layer.name, layer.description, layer.owner_name,
             layer.department_id, layer.responsible_employee_id, layer.responsible_role,
             layer.managing_department_id, effective_site_id, layer.status or 'ACTIVE',
             layer.color, layer.visible)
        new_id = str(row["id"])
        await log_action(conn, "layer", new_id, "create", x_user_id, {"name": layer.name, "layer_type": "sub", "project_id": project_id, "parent_layer_id": layer.parent_layer_id})
        return {"id": new_id, **layer.dict(), "projectId": project_id, "parentId": layer.parent_layer_id, "layer_type": "sub", "siteId": effective_site_id}

@router.get("/projects/{project_id}/layers/tree")
async def get_project_layers_tree(
    project_id: str,
    x_user_role: Optional[str] = Header(None),
    x_user_id: Optional[str] = Header(None),
    site_id: Optional[str] = None
):
    await init_tables()
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        project = await conn.fetchrow("SELECT id, name FROM workspace.projects WHERE id::text = $1", str(project_id))
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")

        role = await get_user_project_role(conn, int(project_id), x_user_id, x_user_role)

        # Build site filter fragment
        site_filter = ""
        site_params: list = [int(project_id)]
        if site_id and site_id.isdigit():
            site_filter = "AND l.site_id = $2"
            site_params.append(int(site_id))

        if role == 'layer_owner' and x_user_id and x_user_id.strip().isdigit():
            emp_id = int(x_user_id)
            emp_idx = len(site_params) + 1
            site_params.append(emp_id)
            layers = await conn.fetch(f"""
                SELECT l.id, l.parent_layer_id, l.name, l.layer_type, l.responsible_employee_id,
                       l.managing_department_id, l.site_id, l.status, l.color, l.visible,
                       COUNT(a.id) AS feature_count
                FROM workspace.layers l
                LEFT JOIN workspace.assets a ON a.layer_id = l.id
                WHERE l.project_id = $1 {site_filter}
                  AND (l.layer_type = 'main'
                       OR l.parent_layer_id IN (
                           SELECT id FROM workspace.layers
                           WHERE project_id = $1 AND responsible_employee_id = ${emp_idx}
                       ))
                GROUP BY l.id
            """, *site_params)
        else:
            layers = await conn.fetch(f"""
                SELECT l.id, l.parent_layer_id, l.name, l.layer_type, l.responsible_employee_id,
                       l.managing_department_id, l.site_id, l.status, l.color, l.visible,
                       COUNT(a.id) AS feature_count
                FROM workspace.layers l
                LEFT JOIN workspace.assets a ON a.layer_id = l.id
                WHERE l.project_id = $1 {site_filter}
                GROUP BY l.id
            """, *site_params)

        nodes = {}
        for l in layers:
            l_dict = dict(l)
            l_dict['id'] = str(l_dict['id'])
            l_dict['parent_layer_id'] = str(l_dict['parent_layer_id']) if l_dict['parent_layer_id'] else None
            l_dict['site_id'] = l_dict.get('site_id')
            l_dict['children'] = []
            l_dict['feature_count'] = int(l_dict.get('feature_count') or 0)
            nodes[l_dict['id']] = l_dict

        tree = []
        for l_id, l_dict in nodes.items():
            parent_id = l_dict.get('parent_layer_id')
            if parent_id and parent_id in nodes:
                nodes[parent_id]['children'].append(l_dict)
            else:
                tree.append(l_dict)
                
        return {
            "project": {"id": str(project["id"]), "name": project["name"]},
            "layers": tree
        }

@router.get("/projects/{project_id}/layers/visible")
async def get_project_layers_visible(project_id: str, site_id: Optional[str] = None):
    await init_tables()
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        if site_id and site_id.isdigit():
            rows = await conn.fetch("""
                SELECT id, parent_layer_id, name, layer_type, description, owner_name, department,
                       color, visible, responsible_employee_id, responsible_role,
                       managing_department_id, site_id, status
                FROM workspace.layers
                WHERE project_id = $1 AND site_id = $2
            """, int(project_id), int(site_id))
        else:
            rows = await conn.fetch("""
                SELECT id, parent_layer_id, name, layer_type, description, owner_name, department,
                       color, visible, responsible_employee_id, responsible_role,
                       managing_department_id, site_id, status
                FROM workspace.layers
                WHERE project_id = $1
            """, int(project_id))

        result = []
        for r in rows:
            d = dict(r)
            d['id'] = str(d['id'])
            d['projectId'] = project_id
            d['parentId'] = str(d['parent_layer_id']) if d['parent_layer_id'] else None
            d['siteId'] = d.get('site_id')
            result.append(d)
        return result

@router.patch("/layers/{layer_id}")
async def patch_layer(layer_id: str, patch: LayerPatch):
    await init_tables()
    pool = await get_db_pool()
    
    update_fields = []
    args = [layer_id]
    idx = 2
    for k, v in patch.dict(exclude_unset=True).items():
        update_fields.append(f"{k} = ${idx}")
        args.append(v)
        idx += 1
        
    if not update_fields:
        return {"status": "ok", "message": "No fields to update"}
        
    query = f"UPDATE workspace.layers SET {', '.join(update_fields)}, updated_at = CURRENT_TIMESTAMP WHERE id = $1 RETURNING *"
    
    async with pool.acquire() as conn:
        row = await conn.fetchrow(query, *args)
        if not row:
            raise HTTPException(status_code=404, detail="Layer not found")
        
        d = dict(row)
        d['id'] = str(d['id'])
        d['parent_layer_id'] = str(d['parent_layer_id']) if d['parent_layer_id'] else None
        return d

async def create_layer(layer: LayerBase):
    await init_tables()
    pool = await get_db_pool()
    # UUID parsing safe wrapper
    pid = layer.parent_layer_id if layer.parent_layer_id and layer.parent_layer_id != "" else None
    
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO workspace.layers (project_id, parent_layer_id, name, layer_type, description, owner_name, owner_email, owner_phone, department, color, visible, responsible_employee_id, responsible_role, managing_department_id, status)
            VALUES ($1, $2::uuid, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15) RETURNING id;
        """, layer.project_id, pid, layer.name, layer.layer_type, layer.description, layer.owner_name, layer.owner_email, layer.owner_phone, layer.department, layer.color, layer.visible, layer.responsible_employee_id, layer.responsible_role, layer.managing_department_id, layer.status)
        return {"id": str(row["id"]), **layer.dict(), "projectId": layer.project_id, "parentId": pid}

@router.get("/assets")
async def get_assets(
    projectId: Optional[str] = None,
    siteId: Optional[str] = None,
    layerId: Optional[str] = None,
    page: int = 1,
    limit: int = 2000
):
    await init_tables()
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        # Build filter: project optional, site optional, layer optional
        conditions = ["a.deleted_at IS NULL"]
        params: list = []

        if projectId and projectId.strip():
            params.append(int(projectId))
            conditions.append(f"l.project_id = ${len(params)}")

        if siteId and siteId.isdigit():
            params.append(int(siteId))
            conditions.append(f"a.site_id = ${len(params)}")

        if layerId and layerId.strip():
            # Phase 12.4: explicit ::uuid cast — asyncpg sends str as text, UUID column
            # comparison needs explicit cast to avoid implicit cast failures.
            params.append(layerId.strip())
            conditions.append(f"a.layer_id = ${len(params)}::uuid")

        where_clause = " AND ".join(conditions)
        # Clamp pagination — raised from 500 to 5000 to avoid truncating large datasets
        page = max(1, page)
        limit = min(max(1, limit), 5000)
        offset = (page - 1) * limit
        params.extend([limit, offset])
        rows = await conn.fetch(f"""
            SELECT a.id, a.layer_id, a.asset_id, a.asset_type, a.asset_name, a.status,
                   a.health_score, a.installation_date, a.department_owner,
                   ST_AsGeoJSON(a.geometry) as geometry, a.properties, a.site_id
            FROM workspace.assets a
            JOIN workspace.layers l ON a.layer_id = l.id
            WHERE {where_clause}
            ORDER BY a.created_at DESC
            LIMIT ${len(params)-1} OFFSET ${len(params)};
        """, *params)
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
                "department_owner": r["department_owner"],
                "site_id": r["site_id"]
            }
        } for r in rows]

@router.post("/assets")
async def create_asset(
    asset: AssetBase,
    x_user_role: Optional[str] = Header(None),
    x_user_id: Optional[str] = Header(None)
):
    await init_tables()
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        # Resolve the layer's project to check membership
        layer_row = await conn.fetchrow(
            "SELECT project_id FROM workspace.layers WHERE id = $1", asset.layer_id
        )
        if not layer_row:
            raise HTTPException(status_code=404, detail="Layer not found")
        project_id = int(layer_row['project_id'])
        role = await get_user_project_role(conn, project_id, x_user_id, x_user_role)
        if role not in WRITE_ROLES:
            raise HTTPException(
                status_code=403,
                detail=f"Permission denied: role '{role}' cannot add assets. Required: operator or above"
            )
        geom_str = json.dumps(asset.geometry)
        props_str = json.dumps(asset.properties)
        # Resolve site_id: use explicit value or inherit from layer
        effective_site_id = asset.site_id
        if effective_site_id is None:
            effective_site_id = await conn.fetchval(
                "SELECT site_id FROM workspace.layers WHERE id = $1", asset.layer_id
            )
        # Phase 13C: resolve tenant_id from project — MANDATORY for brain visibility
        tenant_id = await conn.fetchval(
            "SELECT tenant_id FROM workspace.projects WHERE id = $1 AND deleted_at IS NULL",
            project_id
        )
        row = await conn.fetchrow("""
            INSERT INTO workspace.assets
                (project_id, layer_id, asset_id, asset_type, asset_name, status,
                 health_score, installation_date, department_owner, geometry, properties,
                 site_id, tenant_id, ingested_by)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, ST_SetSRID(ST_GeomFromGeoJSON($10), 4326),
                    $11::jsonb, $12, $13, $14)
            RETURNING id;
        """, str(project_id), asset.layer_id, asset.asset_id, asset.asset_type, asset.asset_name,
             asset.status, asset.health_score, asset.installation_date, asset.department_owner,
             geom_str, props_str, effective_site_id, tenant_id, x_user_id)
        new_asset_id = str(row["id"])
        await log_action(conn, "asset", new_asset_id, "create", x_user_id, {"asset_name": asset.asset_name, "asset_type": asset.asset_type, "layer_id": asset.layer_id})
        return {"id": new_asset_id, "site_id": effective_site_id, "tenant_id": tenant_id}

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
async def delete_asset(
    id: str,
    x_user_role: Optional[str] = Header(None),
    x_user_id: Optional[str] = Header(None)
):
    await init_tables()
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        asset_row = await conn.fetchrow(
            "SELECT a.id, l.project_id FROM workspace.assets a JOIN workspace.layers l ON l.id=a.layer_id WHERE a.id=$1",
            id
        )
        if not asset_row:
            raise HTTPException(status_code=404, detail="Asset not found")
        role = await get_user_project_role(conn, int(asset_row['project_id']), x_user_id, x_user_role)
        if role not in SUB_LAYER_ROLES:
            raise HTTPException(
                status_code=403,
                detail=f"Permission denied: role '{role}' cannot delete assets. Required: layer_owner or above"
            )
        await conn.execute(
            "UPDATE workspace.assets SET deleted_at = NOW(), deleted_by = $1 WHERE id = $2",
            x_user_id, id
        )
        await log_action(conn, "asset", id, "delete", x_user_id)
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
                    NULL::text as asset_name,
                    m.type as maintenance_type,
                    m.status,
                    m.date as maintenance_date,
                    m.cost,
                    m.description,
                    m.created_at
                FROM workspace.maintenance_records m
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


@router.get("/departments")
async def get_departments():
    """Get all departments from workspace.departments for dropdown selection."""
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        try:
            rows = await conn.fetch(
                "SELECT id, name, name_ar FROM workspace.departments WHERE status = 'active' OR status IS NULL ORDER BY name"
            )
            return [dict(r) for r in rows]
        except Exception as e:
            return []


@router.get("/employees")
async def get_employees():
    """Get all employees from workspace.employees for dropdown selection."""
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        try:
            rows = await conn.fetch(
                "SELECT id, name, role FROM workspace.employees ORDER BY name"
            )
            return [dict(r) for r in rows]
        except Exception as e:
            return []


@router.patch("/projects/{project_id}")
async def update_project(project_id: str, data: ProjectBase):
    """تحديث مشروع في workspace.projects"""
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        update_fields = []
        args = []
        idx = 1
        field_map = {
            "name": data.name, "code": data.code, "description": data.description,
            "status": data.status, "budget": data.budget, "organization": data.organization,
            "start_date": _parse_date(data.start_date), "end_date": _parse_date(data.end_date),
            "latitude": data.latitude, "longitude": data.longitude,
            "location_name": data.location_name, "primary_admin_user_id": data.primary_admin_user_id,
        }
        for field, val in field_map.items():
            if val is not None:
                update_fields.append(f"{field} = ${idx}")
                args.append(val)
                idx += 1
        if not update_fields:
            return {"id": project_id, "message": "لا توجد حقول للتحديث"}
        args.append(int(project_id))
        row = await conn.fetchrow(
            f"UPDATE workspace.projects SET {', '.join(update_fields)} WHERE id = ${idx} RETURNING id",
            *args
        )
        if not row:
            raise HTTPException(status_code=404, detail="المشروع غير موجود")
        return {"id": str(row["id"]), **data.dict()}

@router.delete("/projects/{project_id}")
async def delete_project(project_id: str,
                          x_user_id: Optional[str] = Header(None)):
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        result = await conn.execute(
            "UPDATE workspace.projects SET deleted_at = NOW(), deleted_by = $1 WHERE id = $2 AND deleted_at IS NULL",
            x_user_id, project_id
        )
        await log_action(conn, "project", project_id, "delete", x_user_id)
        return {"status": "success", "message": f"Project {project_id} deleted"}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PROJECT SITES  —  workspace.project_sites
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class SiteBase(BaseModel):
    name: str
    code: Optional[str] = None
    site_type: Optional[str] = "field"
    description: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    status: Optional[str] = "active"
    parent_site_id: Optional[int] = None


class SitePatch(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    site_type: Optional[str] = None
    description: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    status: Optional[str] = None
    parent_site_id: Optional[int] = None


async def _ensure_sites_table(conn):
    """تأكد من وجود الجدول — يُنشئه إذا لم يكن موجوداً"""
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS workspace.project_sites (
            id             SERIAL PRIMARY KEY,
            project_id     INTEGER NOT NULL REFERENCES workspace.projects(id) ON DELETE CASCADE,
            name           TEXT NOT NULL,
            code           TEXT,
            site_type      TEXT DEFAULT 'field',
            description    TEXT,
            latitude       DOUBLE PRECISION,
            longitude      DOUBLE PRECISION,
            status         TEXT DEFAULT 'active',
            parent_site_id INTEGER REFERENCES workspace.project_sites(id) ON DELETE SET NULL,
            created_at     TIMESTAMPTZ DEFAULT NOW(),
            updated_at     TIMESTAMPTZ DEFAULT NOW()
        )
    """)


@router.get("/projects/{project_id}/my-permissions")
async def get_my_permissions(
    project_id: int,
    x_user_role: Optional[str] = Header(None),
    x_user_id: Optional[str] = Header(None)
):
    """
    يُعيد الصلاحيات الفعلية للمستخدم في هذا المشروع:
    - role
    - allowed_site_ids (null = كل المواقع، [] = لا شيء)
    - can_create_main_layer, can_create_sub_layer, can_upload, can_delete
    """
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        role = await get_user_project_role(conn, project_id, x_user_id, x_user_role)
        allowed_sites = await get_user_site_ids(conn, project_id, x_user_id, role)

        # Layer-level: layer_owner's owned layers
        owned_layer_ids: list = []
        if role == 'layer_owner' and x_user_id and x_user_id.strip().isdigit():
            rows = await conn.fetch(
                """SELECT id FROM workspace.layers
                   WHERE project_id = $1 AND responsible_employee_id = $2""",
                project_id, int(x_user_id)
            )
            owned_layer_ids = [str(r['id']) for r in rows]

        return {
            "project_id": project_id,
            "employee_id": int(x_user_id) if x_user_id and x_user_id.strip().isdigit() else None,
            "role": role,
            "allowed_site_ids": allowed_sites,   # None = all, [] = none
            "owned_layer_ids": owned_layer_ids,   # layer_owner only
            "permissions": {
                "can_view":              role in ALL_ROLES,
                "can_create_main_layer": role in ADMIN_ROLES or role == 'site_manager',
                "can_create_sub_layer":  role in SUB_LAYER_ROLES,
                "can_upload":            role in WRITE_ROLES,
                "can_draw":              role in WRITE_ROLES,
                "can_delete_asset":      role in SUB_LAYER_ROLES,
                "can_manage_sites":      role in ADMIN_ROLES,
                "can_manage_members":    role in ADMIN_ROLES,
            }
        }


@router.get("/projects/{project_id}/sites")
async def list_project_sites(
    project_id: int,
    x_user_role: Optional[str] = Header(None),
    x_user_id: Optional[str] = Header(None)
):
    """جلب مواقع المشروع — site_manager يرى مواقعه فقط"""
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        await _ensure_sites_table(conn)
        role = await get_user_project_role(conn, project_id, x_user_id, x_user_role)
        if role == 'none':
            raise HTTPException(status_code=403, detail="No access to this project")

        if role == 'site_manager':
            allowed_sites = await get_user_site_ids(conn, project_id, x_user_id, role)
            if allowed_sites is None or len(allowed_sites) == 0:
                return {"success": True, "sites": []}
            rows = await conn.fetch("""
                SELECT id, project_id, name, code, site_type, description,
                       latitude, longitude, status, parent_site_id,
                       created_at, updated_at
                FROM workspace.project_sites
                WHERE project_id = $1 AND id = ANY($2) AND deleted_at IS NULL
                ORDER BY id ASC
            """, project_id, allowed_sites)
        else:
            rows = await conn.fetch("""
                SELECT id, project_id, name, code, site_type, description,
                       latitude, longitude, status, parent_site_id,
                       created_at, updated_at
                FROM workspace.project_sites
                WHERE project_id = $1 AND deleted_at IS NULL
                ORDER BY id ASC
            """, project_id)
        return {"success": True, "sites": [dict(r) for r in rows]}


@router.post("/projects/{project_id}/sites")
async def create_project_site(project_id: int, site: SiteBase,
                               x_user_role: str = Header(default="viewer"),
                               x_user_id: str = Header(default="0")):
    """إنشاء موقع — project_admin أو super_admin فقط"""
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        role = await get_user_project_role(conn, project_id, x_user_id, x_user_role)
        if role not in ADMIN_ROLES:
            raise HTTPException(status_code=403, detail=f"Permission denied: only project_admin can create sites. Role: '{role}'")
        await _ensure_sites_table(conn)
        # تحقق من وجود المشروع
        proj = await conn.fetchrow("SELECT id FROM workspace.projects WHERE id = $1", project_id)
        if not proj:
            raise HTTPException(status_code=404, detail="المشروع غير موجود")
        row = await conn.fetchrow("""
            INSERT INTO workspace.project_sites
                (project_id, name, code, site_type, description,
                 latitude, longitude, status, parent_site_id)
            VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9)
            RETURNING *
        """, project_id, site.name, site.code, site.site_type, site.description,
            site.latitude, site.longitude, site.status, site.parent_site_id)
        new_site = dict(row)
        await log_action(conn, "project_site", str(new_site['id']), "create", x_user_id, {"name": site.name, "project_id": project_id})
        return {"success": True, "site": new_site}


@router.patch("/sites/{site_id}")
async def update_project_site(site_id: int, data: SitePatch,
                               x_user_role: str = Header(default="viewer"),
                               x_user_id: str = Header(default="0")):
    """تحديث موقع — project_admin أو site_manager على موقعه"""
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        # جلب project_id من الموقع
        site_row = await conn.fetchrow("SELECT project_id FROM workspace.project_sites WHERE id = $1", site_id)
        if not site_row:
            raise HTTPException(status_code=404, detail="الموقع غير موجود")
        proj_id = site_row['project_id']
        role = await get_user_project_role(conn, proj_id, x_user_id, x_user_role)
        if role not in ADMIN_ROLES:
            if role == 'site_manager':
                allowed = await can_write_to_site(conn, proj_id, site_id, x_user_id, role)
                if not allowed:
                    raise HTTPException(status_code=403, detail="site_manager لا يملك صلاحية تحديث هذا الموقع")
            else:
                raise HTTPException(status_code=403, detail=f"Permission denied: role '{role}' cannot update sites")
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        update_fields = []
        args = []
        idx = 1
        field_map = {
            "name": data.name, "code": data.code, "site_type": data.site_type,
            "description": data.description, "latitude": data.latitude,
            "longitude": data.longitude, "status": data.status,
            "parent_site_id": data.parent_site_id,
        }
        for field, val in field_map.items():
            if val is not None:
                update_fields.append(f"{field} = ${idx}")
                args.append(val)
                idx += 1
        if not update_fields:
            return {"success": True, "message": "لا توجد حقول للتحديث"}
        update_fields.append(f"updated_at = NOW()")
        args.append(site_id)
        row = await conn.fetchrow(
            f"UPDATE workspace.project_sites SET {', '.join(update_fields)} WHERE id = ${idx} RETURNING *",
            *args
        )
        if not row:
            raise HTTPException(status_code=404, detail="الموقع غير موجود")
        return {"success": True, "site": dict(row)}


@router.delete("/sites/{site_id}")
async def delete_project_site(site_id: int,
                               x_user_role: str = Header(default="viewer"),
                               x_user_id: str = Header(default="0")):
    """حذف موقع — project_admin أو super_admin فقط"""
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        site_row = await conn.fetchrow("SELECT project_id FROM workspace.project_sites WHERE id = $1", site_id)
        if not site_row:
            raise HTTPException(status_code=404, detail="الموقع غير موجود")
        role = await get_user_project_role(conn, site_row['project_id'], x_user_id, x_user_role)
        if role not in ADMIN_ROLES:
            raise HTTPException(status_code=403, detail=f"Permission denied: only project_admin can delete sites. Role: '{role}'")
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        result = await conn.execute(
            "UPDATE workspace.project_sites SET deleted_at = NOW(), deleted_by = $1 WHERE id = $2 AND deleted_at IS NULL",
            x_user_id, site_id
        )
        deleted = int(result.split()[-1]) if result else 0
        if not deleted:
            raise HTTPException(status_code=404, detail="الموقع غير موجود")
        await log_action(conn, "project_site", str(site_id), "delete", x_user_id)
        return {"success": True, "message": f"تم حذف الموقع {site_id}"}


# ──────────────────────────────────────────────────────────────────────────────
# Phase 11 — GIS Intelligence: Buffer / Nearby / Intersect (PostGIS)
# POST /api/v1/workspace/spatial/buffer
# POST /api/v1/workspace/spatial/nearby
# POST /api/v1/workspace/spatial/intersect
# ──────────────────────────────────────────────────────────────────────────────

class BufferRequest(BaseModel):
    geometry: Dict[str, Any]          # GeoJSON geometry (any type)
    distance_meters: float = 500.0   # Buffer distance in meters
    project_id: Optional[str] = None

class NearbyRequest(BaseModel):
    longitude: float
    latitude: float
    radius_meters: float = 500.0
    project_id: Optional[str] = None
    site_id: Optional[str] = None

class IntersectRequest(BaseModel):
    polygon: Dict[str, Any]           # GeoJSON Polygon geometry
    project_id: Optional[str] = None
    site_id: Optional[str] = None


@router.post("/spatial/buffer")
async def spatial_buffer(req: BufferRequest):
    """
    يُحسب نطاق (buffer) حول أي هندسة جغرافية بمسافة بالمتر.
    يستخدم PostGIS ST_Buffer + ST_Transform للدقة الكاملة.
    """
    await init_tables()
    pool = await get_db_pool()
    geom_str = json.dumps(req.geometry)
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT ST_AsGeoJSON(
                ST_Transform(
                    ST_Buffer(
                        ST_Transform(ST_SetSRID(ST_GeomFromGeoJSON($1), 4326), 3857),
                        $2
                    ),
                    4326
                )
            ) AS buffer_geom
        """, geom_str, req.distance_meters)
        if not row or not row['buffer_geom']:
            raise HTTPException(status_code=422, detail="فشل حساب النطاق — تحقق من الهندسة")
        return {
            "type": "Feature",
            "geometry": json.loads(row['buffer_geom']),
            "properties": {
                "distance_meters": req.distance_meters,
                "analysis_type": "buffer"
            }
        }


@router.post("/spatial/nearby")
async def spatial_nearby(req: NearbyRequest):
    """
    يجد جميع الأصول ضمن نطاق دائري (radius) حول نقطة محددة.
    يستخدم PostGIS ST_DWithin.
    """
    await init_tables()
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        conditions = ["a.deleted_at IS NULL",
                      "ST_Within(a.geometry::geometry, ST_MakeEnvelope(-180,-90,180,90,4326))",
                      "ST_DWithin(ST_Transform(a.geometry::geometry, 3857), ST_Transform(ST_SetSRID(ST_MakePoint($1,$2),4326), 3857), $3)"]
        params: list = [req.longitude, req.latitude, req.radius_meters]

        if req.project_id:
            try:
                params.append(int(req.project_id))
                conditions.append(f"l.project_id = ${len(params)}")
            except ValueError:
                pass
        if req.site_id and req.site_id.isdigit():
            params.append(int(req.site_id))
            conditions.append(f"a.site_id = ${len(params)}")

        where = " AND ".join(conditions)
        rows = await conn.fetch(f"""
            SELECT a.id, a.asset_id, a.asset_type, a.asset_name, a.status,
                   a.health_score, a.site_id, a.layer_id,
                   ST_AsGeoJSON(a.geometry::geometry) as geometry,
                   a.properties,
                   ST_Distance(
                       ST_Transform(a.geometry::geometry, 3857),
                       ST_Transform(ST_SetSRID(ST_MakePoint($1,$2),4326), 3857)
                   ) AS distance_m
            FROM workspace.assets a
            JOIN workspace.layers l ON a.layer_id = l.id
            WHERE {where}
            ORDER BY distance_m ASC
            LIMIT 200
        """, *params)

        features = []
        for r in rows:
            geom = json.loads(r['geometry']) if r['geometry'] else None
            props = json.loads(r['properties']) if r['properties'] else {}
            props.update({
                "id": str(r['id']),
                "asset_id": r['asset_id'],
                "asset_type": r['asset_type'],
                "asset_name": r['asset_name'],
                "status": r['status'],
                "health_score": r['health_score'],
                "distance_m": round(float(r['distance_m']), 1),
                "analysis_type": "nearby",
            })
            features.append({"type": "Feature", "geometry": geom, "properties": props})

        return {"type": "FeatureCollection", "features": features, "count": len(features)}


@router.post("/spatial/intersect")
async def spatial_intersect(req: IntersectRequest):
    """
    يجد جميع الأصول التي تتقاطع مع مضلع محدد.
    يستخدم PostGIS ST_Intersects.
    """
    await init_tables()
    pool = await get_db_pool()
    polygon_str = json.dumps(req.polygon)
    async with pool.acquire() as conn:
        conditions = ["a.deleted_at IS NULL",
                      "ST_Within(a.geometry::geometry, ST_MakeEnvelope(-180,-90,180,90,4326))",
                      "ST_Intersects(a.geometry::geometry, ST_SetSRID(ST_GeomFromGeoJSON($1), 4326))"]
        params: list = [polygon_str]

        if req.project_id:
            try:
                params.append(int(req.project_id))
                conditions.append(f"l.project_id = ${len(params)}")
            except ValueError:
                pass
        if req.site_id and req.site_id.isdigit():
            params.append(int(req.site_id))
            conditions.append(f"a.site_id = ${len(params)}")

        where = " AND ".join(conditions)
        rows = await conn.fetch(f"""
            SELECT a.id, a.asset_id, a.asset_type, a.asset_name, a.status,
                   a.health_score, a.site_id, a.layer_id,
                   ST_AsGeoJSON(a.geometry::geometry) as geometry, a.properties
            FROM workspace.assets a
            JOIN workspace.layers l ON a.layer_id = l.id
            WHERE {where}
            LIMIT 500
        """, *params)

        features = []
        for r in rows:
            geom = json.loads(r['geometry']) if r['geometry'] else None
            props = json.loads(r['properties']) if r['properties'] else {}
            props.update({
                "id": str(r['id']),
                "asset_id": r['asset_id'],
                "asset_type": r['asset_type'],
                "asset_name": r['asset_name'],
                "status": r['status'],
                "health_score": r['health_score'],
                "analysis_type": "intersect",
            })
            features.append({"type": "Feature", "geometry": geom, "properties": props})

        return {"type": "FeatureCollection", "features": features, "count": len(features)}


# ──────────────────────────────────────────────────────────────────────────────
# Phase 9 — CSV / Excel Data Upload (ERP side)
# POST /api/v1/workspace/upload-csv
# ──────────────────────────────────────────────────────────────────────────────

class UploadResult(BaseModel):
    success: bool
    rows_imported: int
    rows_skipped: int
    rows_incomplete: int
    module: str
    project_id: Optional[int]
    site_id: Optional[int]
    preview: List[Dict[str, Any]]
    errors: List[str]


@router.post("/upload-csv", response_model=UploadResult)
async def upload_csv(
    file: UploadFile = File(...),
    module: str = Form("generic"),           # hr | assets | maintenance | finance | generic
    project_id: Optional[int] = Form(None),
    site_id: Optional[int] = Form(None),
    layer_id: Optional[str] = Form(None),   # Phase 13C: link rows to workspace layer
    column_map: Optional[str] = Form(None),  # JSON: {"csv_col": "db_field", ...}
    x_user_id: Optional[str] = Header(None),
):
    """
    Phase 13C — CSV/XLSX upload with grounded persistence.
    يقبل ملفات CSV (.csv) و Excel (.xlsx/.xls).
    - يخزّن كل صف في workspace.uploaded_data مع tenant_id (إلزامي)
    - إذا كانت الأعمدة تحتوي lat/lon وكان layer_id محدداً، يُدرج أصولاً في workspace.assets
    - السجلات الناقصة تُحفظ بوضع "incomplete" ولا تُحجب
    - خطأ DB الحقيقي يُعاد هيكلياً — لا رسالة عامة
    """
    from ai_orchestrator.ingestion_persistence import persist_tabular_to_assets
    filename = file.filename or ""
    lower_fn = filename.lower()

    content = await file.read()

    # ── Parse file content ────────────────────────────────────────────────────
    rows_raw: List[Dict[str, Any]] = []
    if lower_fn.endswith((".csv", ".txt")):
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError:
            try:
                text = content.decode("windows-1256")
            except Exception:
                raise HTTPException(status_code=400, detail={
                    "error": "تعذّر قراءة الملف — تأكد من ترميز UTF-8 أو Windows-1256",
                    "grounded": False,
                })
        rows_raw = list(csv.DictReader(io.StringIO(text)))

    elif lower_fn.endswith((".xlsx", ".xls")):
        try:
            import pandas as pd
            from io import BytesIO
            df = pd.read_excel(BytesIO(content))
            rows_raw = df.where(df.notna(), None).to_dict(orient="records")
        except ImportError:
            raise HTTPException(status_code=400, detail={
                "error": "pandas/openpyxl غير متاح — ارفع الملف بصيغة CSV",
                "grounded": False,
            })
        except Exception as e:
            raise HTTPException(status_code=400, detail={
                "error": f"فشل تحليل ملف Excel: {str(e)[:200]}",
                "grounded": False,
            })
    else:
        raise HTTPException(status_code=400, detail={
            "error": f"صيغة غير مدعومة: {filename} — استخدم CSV أو XLSX",
            "grounded": False,
        })

    if not rows_raw:
        raise HTTPException(status_code=400, detail={
            "error": "الملف فارغ أو لا يحتوي على صفوف",
            "grounded": False,
        })

    col_map: Dict[str, str] = {}
    if column_map:
        try:
            col_map = json.loads(column_map)
        except Exception:
            col_map = {}

    # Apply column remapping
    mapped_rows: List[Dict[str, Any]] = []
    for raw_row in rows_raw:
        row: Dict[str, Any] = {}
        for csv_col, val in raw_row.items():
            db_field = col_map.get(str(csv_col), str(csv_col))
            row[db_field] = val.strip() if isinstance(val, str) else val
        mapped_rows.append(row)

    source_format = "xlsx" if lower_fn.endswith((".xlsx", ".xls")) else "csv"

    # ── Phase 13C: use grounded persist engine ────────────────────────────────
    if project_id:
        layer_id_str = str(layer_id) if layer_id else None
        persist_result = await persist_tabular_to_assets(
            await get_db_pool(),
            project_id=str(project_id),
            layer_id=layer_id_str,
            rows=mapped_rows,
            source_file=filename,
            source_format=source_format,
            site_id=site_id,
            uploaded_by=x_user_id or "web",
        )

        if not persist_result["success"] and not persist_result.get("rows_stored_uploaded_data"):
            raise HTTPException(status_code=422, detail={
                "error": persist_result.get("error", "Persistence failed — no rows stored"),
                "grounded": False,
                "features_parsed": persist_result.get("features_parsed", len(mapped_rows)),
                "failure_reasons": persist_result.get("failure_reasons", [])[:5],
            })

        rows_imported = persist_result.get("rows_stored_uploaded_data", 0) or len(mapped_rows)
        rows_skipped = persist_result.get("features_failed", 0)
        rows_incomplete = 0
        errors_list = persist_result.get("failure_reasons", [])[:10]
        preview = [dict(r) for r in mapped_rows[:5]]

    else:
        # No project_id → legacy path: write to uploaded_data with no tenant linkage
        # but now correctly report this as a warning
        pool = await get_db_pool()
        rows_imported = 0
        rows_skipped = 0
        rows_incomplete = 0
        errors_list: List[str] = [
            "WARN: project_id missing — rows saved without tenant linkage (not queryable by AI brain)"
        ]
        preview: List[Dict[str, Any]] = []

        required_fields: Dict[str, List[str]] = {
            "hr":          ["name"],
            "assets":      ["asset_name"],
            "maintenance": ["title"],
            "finance":     ["amount"],
            "generic":     [],
        }
        required = required_fields.get(module, [])

        async with pool.acquire() as conn:
            for i, row in enumerate(mapped_rows):
                missing = [f for f in required if not row.get(f)]
                row_status = "incomplete" if missing else "complete"
                if missing:
                    rows_incomplete += 1
                try:
                    await conn.execute(
                        """INSERT INTO workspace.uploaded_data
                           (module, project_id, site_id, row_data, status, source_file, uploaded_by)
                           VALUES ($1, $2, $3, $4::jsonb, $5, $6, $7)""",
                        module, project_id, site_id,
                        json.dumps(row, ensure_ascii=False, default=str),
                        row_status, filename, x_user_id or "web",
                    )
                    rows_imported += 1
                except Exception as e:
                    rows_skipped += 1
                    errors_list.append(f"صف {i + 2}: {str(e)[:80]}")
                if len(preview) < 5:
                    preview.append({"_status": row_status, **row})

    return UploadResult(
        success=True,
        rows_imported=rows_imported,
        rows_skipped=rows_skipped,
        rows_incomplete=rows_incomplete,
        module=module,
        project_id=project_id,
        site_id=site_id,
        preview=preview,
        errors=errors_list[:10],
    )


@router.get("/uploaded-data")
async def get_uploaded_data(
    module: Optional[str] = None,
    project_id: Optional[int] = None,
    site_id: Optional[int] = None,
    limit: int = 100,
):
    """عرض البيانات المرفوعة مع فلترة"""
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        try:
            await conn.execute("SELECT 1 FROM workspace.uploaded_data LIMIT 1")
        except Exception:
            return {"rows": [], "total": 0}

        conditions = []
        params: List[Any] = []
        if module:
            params.append(module)
            conditions.append(f"module = ${len(params)}")
        if project_id is not None:
            params.append(project_id)
            conditions.append(f"project_id = ${len(params)}")
        if site_id is not None:
            params.append(site_id)
            conditions.append(f"site_id = ${len(params)}")

        where = "WHERE " + " AND ".join(conditions) if conditions else ""
        params.append(limit)
        rows = await conn.fetch(
            f"SELECT id, module, project_id, site_id, row_data, status, source_file, created_at "
            f"FROM workspace.uploaded_data {where} ORDER BY created_at DESC LIMIT ${len(params)}",
            *params,
        )
        result = []
        for r in rows:
            result.append({
                "id": r["id"],
                "module": r["module"],
                "project_id": r["project_id"],
                "site_id": r["site_id"],
                "data": json.loads(r["row_data"]) if isinstance(r["row_data"], str) else r["row_data"],
                "status": r["status"],
                "source_file": r["source_file"],
                "created_at": r["created_at"].isoformat() if r["created_at"] else None,
            })
        return {"rows": result, "total": len(result)}


# ──────────────────────────────────────────────────────────────────────────────
# Digital Brain — Context Summary (Phase 8)
# ──────────────────────────────────────────────────────────────────────────────

@router.get("/context-summary")
async def get_context_summary(
    project_id: Optional[int] = None,
    site_id: Optional[int] = None,
    layer_id: Optional[str] = None,
    x_user_role: Optional[str] = Header(None),
    x_user_id: Optional[str] = Header(None),
):
    """
    ملخص الذكاء الرقمي للسياق المحدد (مشروع + موقع + طبقة).
    يُستخدم من AI Assistant وPlatform Intelligence.
    """
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        result: dict = {"context": {}, "summary": {}, "alerts": [], "ai_context_text": ""}

        # ── PROJECT ───────────────────────────────────────────────
        if project_id:
            proj = await conn.fetchrow(
                "SELECT id, name, code, status, description FROM workspace.projects WHERE id = $1",
                project_id
            )
            if proj:
                site_count = await conn.fetchval(
                    "SELECT COUNT(*) FROM workspace.project_sites WHERE project_id = $1", project_id
                )
                layer_count = await conn.fetchval(
                    "SELECT COUNT(*) FROM workspace.layers WHERE project_id = $1", project_id
                )
                asset_count = await conn.fetchval(
                    "SELECT COUNT(*) FROM workspace.assets WHERE project_id = $1", str(project_id)
                )
                result["context"]["project"] = {
                    "id": proj["id"], "name": proj["name"],
                    "code": proj["code"], "status": proj["status"]
                }
                result["summary"]["project"] = {
                    "sites": site_count, "layers": layer_count, "assets": asset_count
                }
                if site_count == 0:
                    result["alerts"].append({
                        "level": "warning",
                        "msg": f"المشروع '{proj['name']}' لا يحتوي على مواقع — يُنصح بإضافة موقع أولاً"
                    })
                if layer_count == 0:
                    result["alerts"].append({
                        "level": "info",
                        "msg": f"المشروع '{proj['name']}' لا يحتوي على طبقات بعد"
                    })

        # ── SITE ──────────────────────────────────────────────────
        if site_id:
            site = await conn.fetchrow(
                "SELECT id, name, code, site_type, status FROM workspace.project_sites WHERE id = $1",
                site_id
            )
            if site:
                site_layer_count = await conn.fetchval(
                    "SELECT COUNT(*) FROM workspace.layers WHERE site_id = $1", site_id
                )
                site_asset_count = await conn.fetchval(
                    "SELECT COUNT(*) FROM workspace.assets WHERE site_id = $1", site_id
                )
                result["context"]["site"] = {
                    "id": site["id"], "name": site["name"],
                    "type": site["site_type"], "status": site["status"]
                }
                result["summary"]["site"] = {
                    "layers": site_layer_count, "assets": site_asset_count
                }
                if site_layer_count == 0:
                    result["alerts"].append({
                        "level": "warning",
                        "msg": f"الموقع '{site['name']}' لا يحتوي على طبقات — أضف طبقة رئيسية لبدء العمل"
                    })

        # ── LAYER ─────────────────────────────────────────────────
        if layer_id:
            try:
                import uuid
                layer_uuid = uuid.UUID(layer_id)
                layer = await conn.fetchrow(
                    """SELECT id, name, layer_type, status,
                              responsible_employee_id
                       FROM workspace.layers WHERE id = $1""",
                    layer_uuid
                )
                if layer:
                    layer_asset_count = await conn.fetchval(
                        "SELECT COUNT(*) FROM workspace.assets WHERE layer_id = $1", layer_uuid
                    )
                    result["context"]["layer"] = {
                        "id": str(layer["id"]), "name": layer["name"],
                        "type": layer["layer_type"], "status": layer["status"]
                    }
                    result["summary"]["layer"] = {
                        "assets": layer_asset_count,
                        "feature_count": layer_asset_count
                    }
                    if not layer["responsible_employee_id"]:
                        result["alerts"].append({
                            "level": "info",
                            "msg": f"الطبقة '{layer['name']}' ليس لها موظف مسؤول معيّن"
                        })
                    if layer_asset_count == 0:
                        result["alerts"].append({
                            "level": "info",
                            "msg": f"الطبقة '{layer['name']}' لا تحتوي على بيانات بعد — ارفع ملفاً أو ارسم يدوياً"
                        })
            except Exception:
                pass  # invalid UUID — skip

        # ── بناء نص السياق للـ AI ─────────────────────────────────
        ctx_parts = []
        if "project" in result["context"]:
            p = result["context"]["project"]
            s = result["summary"]["project"]
            ctx_parts.append(
                f"المشروع: {p['name']} (الحالة: {p['status']}) — "
                f"{s['sites']} موقع، {s['layers']} طبقة، {s['assets']} أصل"
            )
        if "site" in result["context"]:
            s = result["context"]["site"]
            ss = result["summary"]["site"]
            ctx_parts.append(
                f"الموقع: {s['name']} (نوع: {s['type']}) — "
                f"{ss['layers']} طبقة، {ss['assets']} أصل"
            )
        if "layer" in result["context"]:
            l = result["context"]["layer"]
            ls = result["summary"]["layer"]
            ctx_parts.append(
                f"الطبقة: {l['name']} (نوع: {l['type']}) — {ls['assets']} أصل"
            )
        if result["alerts"]:
            ctx_parts.append("⚠️ تنبيهات: " + " | ".join(a["msg"] for a in result["alerts"]))

        result["ai_context_text"] = "\n".join(ctx_parts) if ctx_parts else "لم يتم تحديد سياق"
        return result


# ══════════════════════════════════════════════════════════════════════════════
# Phase 11B — Intelligence Hub: Digital Twin / Alerts / GIS-AI / Simulation
# جميع النقاط تستخدم workspace.assets مباشرة — لا تعتمد على جداول مفقودة
# ══════════════════════════════════════════════════════════════════════════════

# Digital Twin: تحليل صحة الأصول الرقمية حسب المشروع
@router.get("/intelligence/twin/{project_id}")
async def get_digital_twin_status(project_id: str):
    """
    نموذج التوأم الرقمي — يعيد حالة جميع أصول المشروع:
    - توزيع الصحة حسب نوع الأصل
    - قائمة الأصول عالية المخاطر (health < 60)
    - إحصائيات إجمالية
    """
    await init_tables()
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        # Overall health distribution
        summary = await conn.fetchrow("""
            SELECT
                count(*) AS total,
                count(*) FILTER (WHERE health_score >= 80) AS healthy,
                count(*) FILTER (WHERE health_score >= 60 AND health_score < 80) AS moderate,
                count(*) FILTER (WHERE health_score < 60 AND health_score IS NOT NULL) AS critical,
                count(*) FILTER (WHERE health_score IS NULL) AS unknown,
                round(avg(health_score) FILTER (WHERE health_score IS NOT NULL), 1) AS avg_health
            FROM workspace.assets
            WHERE project_id = $1 AND deleted_at IS NULL
        """, project_id)

        # Health by asset type
        by_type = await conn.fetch("""
            SELECT asset_type,
                   count(*) AS total,
                   round(avg(health_score) FILTER (WHERE health_score IS NOT NULL), 1) AS avg_health,
                   count(*) FILTER (WHERE health_score < 60 AND health_score IS NOT NULL) AS at_risk
            FROM workspace.assets
            WHERE project_id = $1 AND deleted_at IS NULL
            GROUP BY asset_type
            ORDER BY at_risk DESC
        """, project_id)

        # High-risk assets (health < 60 or status inactive)
        high_risk = await conn.fetch("""
            SELECT a.id::text, a.asset_id, a.asset_type, a.asset_name,
                   a.health_score, a.status, a.layer_id::text,
                   ST_AsGeoJSON(a.geometry::geometry) as geometry
            FROM workspace.assets a
            WHERE a.project_id = $1 AND a.deleted_at IS NULL
              AND (a.health_score < 60 OR a.status ILIKE '%inactive%' OR a.status ILIKE '%غير%')
              AND a.geometry IS NOT NULL
              AND ST_Within(a.geometry::geometry, ST_MakeEnvelope(-180,-90,180,90,4326))
            ORDER BY a.health_score ASC NULLS LAST
            LIMIT 50
        """, project_id)

        return {
            "project_id": project_id,
            "summary": {
                "total": summary["total"] or 0,
                "healthy": summary["healthy"] or 0,
                "moderate": summary["moderate"] or 0,
                "critical": summary["critical"] or 0,
                "unknown": summary["unknown"] or 0,
                "avg_health": float(summary["avg_health"]) if summary["avg_health"] else None,
            },
            "by_type": [
                {
                    "asset_type": r["asset_type"],
                    "total": r["total"],
                    "avg_health": float(r["avg_health"]) if r["avg_health"] else None,
                    "at_risk": r["at_risk"],
                }
                for r in by_type
            ],
            "high_risk": [
                {
                    "id": r["id"],
                    "asset_id": r["asset_id"],
                    "asset_type": r["asset_type"],
                    "asset_name": r["asset_name"],
                    "health_score": r["health_score"],
                    "status": r["status"],
                    "layer_id": r["layer_id"],
                    "geometry": json.loads(r["geometry"]) if r["geometry"] else None,
                }
                for r in high_risk
            ],
            "analysis_type": "digital_twin",
        }


# Early Warning: تنبيهات مبكرة من risk_alerts + أصول منخفضة الصحة
@router.get("/intelligence/alerts/{project_id}")
async def get_intelligence_alerts(project_id: str):
    """
    نظام الإنذار المبكر — يجمع:
    1. تنبيهات workspace.risk_alerts المرتبطة بأصول المشروع
    2. تنبيهات تلقائية من أصول health_score < 60
    """
    await init_tables()
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        # Get stored risk alerts for this project's assets
        stored_alerts = await conn.fetch("""
            SELECT ra.id::text, ra.asset_id::text, ra.severity, ra.description,
                   ra.detected_date, ra.resolved, ra.created_at,
                   a.asset_type, a.asset_name, a.health_score,
                   ST_AsGeoJSON(a.geometry::geometry) as geometry
            FROM workspace.risk_alerts ra
            JOIN workspace.assets a ON ra.asset_id::text = a.id::text
            WHERE a.project_id = $1 AND ra.resolved = false
              AND (a.geometry IS NULL OR ST_Within(a.geometry::geometry, ST_MakeEnvelope(-180,-90,180,90,4326)))
            ORDER BY CASE ra.severity
                WHEN 'CRITICAL' THEN 1 WHEN 'HIGH' THEN 2
                WHEN 'MODERATE' THEN 3 ELSE 4 END
        """, project_id)

        # Auto-generate warnings from low-health assets
        auto_alerts = await conn.fetch("""
            SELECT a.id::text, a.asset_id, a.asset_type, a.asset_name,
                   a.health_score, a.status,
                   ST_AsGeoJSON(a.geometry::geometry) as geometry
            FROM workspace.assets a
            WHERE a.project_id = $1 AND a.deleted_at IS NULL
              AND a.health_score IS NOT NULL AND a.health_score < 60
              AND (a.geometry IS NULL OR ST_Within(a.geometry::geometry, ST_MakeEnvelope(-180,-90,180,90,4326)))
            ORDER BY a.health_score ASC
            LIMIT 30
        """, project_id)

        def severity_from_health(h):
            if h is None: return "UNKNOWN"
            if h < 20: return "CRITICAL"
            if h < 40: return "HIGH"
            return "MODERATE"

        alerts = []
        # Add stored alerts
        for r in stored_alerts:
            alerts.append({
                "alert_id": r["id"],
                "source": "risk_alert",
                "asset_id": r["asset_id"],
                "asset_type": r["asset_type"],
                "asset_name": r["asset_name"],
                "severity": r["severity"],
                "description": r["description"],
                "health_score": r["health_score"],
                "detected_at": r["detected_date"].isoformat() if r["detected_date"] else None,
                "geometry": json.loads(r["geometry"]) if r["geometry"] else None,
            })
        # Add auto alerts
        existing_asset_ids = {r["asset_id"] for r in stored_alerts}
        for r in auto_alerts:
            if r["asset_id"] not in existing_asset_ids:
                alerts.append({
                    "alert_id": f"auto-{r['id']}",
                    "source": "auto_health",
                    "asset_id": r["asset_id"],
                    "asset_type": r["asset_type"],
                    "asset_name": r["asset_name"],
                    "severity": severity_from_health(r["health_score"]),
                    "description": f"صحة الأصل منخفضة: {r['health_score']}%",
                    "health_score": r["health_score"],
                    "detected_at": None,
                    "geometry": json.loads(r["geometry"]) if r["geometry"] else None,
                })

        return {
            "project_id": project_id,
            "total": len(alerts),
            "critical": sum(1 for a in alerts if a["severity"] == "CRITICAL"),
            "high": sum(1 for a in alerts if a["severity"] == "HIGH"),
            "moderate": sum(1 for a in alerts if a["severity"] == "MODERATE"),
            "alerts": alerts,
        }


class GisQueryRequest(BaseModel):
    query: str
    project_id: Optional[str] = None
    site_id: Optional[str] = None

# GIS AI Query: استعلام ذكي باللغة الطبيعية
@router.post("/intelligence/gis-query")
async def gis_intelligence_query(req: GisQueryRequest):
    """
    استعلام GIS ذكي — يفسر الاستعلام ويُنفذ عملية مكانية مناسبة:
    - "أصول خطرة" / "risky" → assets with health < 60
    - "خطوط أنابيب" / "pipeline" → filter by asset_type
    - "أقرب" / "nearest to" + coords → ST_DWithin
    - "ضمن منطقة" / "within area" → ST_Intersects
    """
    from map_query_engine import parse_natural_language_query
    q = req.query.lower()

    # Parse intent with engine
    parsed = parse_natural_language_query(req.query)

    pool = await get_db_pool()
    async with pool.acquire() as conn:
        conditions = ["a.deleted_at IS NULL"]
        params: list = []

        if req.project_id:
            params.append(req.project_id)
            conditions.append(f"a.project_id = ${len(params)}")

        # Intent routing — keyword-based for Arabic and English
        intent = "search"
        result_label = "نتائج البحث"

        risk_kws = ["خطر", "مخاطر", "تالف", "risky", "risk", "critical", "حرج", "منخفض"]
        pipeline_kws = ["أنبوب", "خط", "pipeline", "pipe", "duct"]
        sensor_kws = ["حساس", "مستشعر", "sensor"]
        reservoir_kws = ["خزان", "بركة", "reservoir", "tank"]
        inactive_kws = ["متوقف", "معطل", "inactive", "offline", "غير فعال"]

        if any(kw in q for kw in risk_kws):
            intent = "high_risk"
            result_label = "الأصول عالية المخاطر"
            conditions.append("a.health_score < 60 AND a.health_score IS NOT NULL")
        elif any(kw in q for kw in pipeline_kws):
            intent = "asset_type"
            result_label = "خطوط الأنابيب"
            params.append("Pipeline")
            conditions.append(f"a.asset_type ILIKE ${len(params)}")
        elif any(kw in q for kw in sensor_kws):
            intent = "asset_type"
            result_label = "الحساسات"
            params.append("Sensor")
            conditions.append(f"a.asset_type ILIKE ${len(params)}")
        elif any(kw in q for kw in reservoir_kws):
            intent = "asset_type"
            result_label = "الخزانات"
            params.append("Reservoir")
            conditions.append(f"a.asset_type ILIKE ${len(params)}")
        elif any(kw in q for kw in inactive_kws):
            intent = "inactive"
            result_label = "الأصول المتوقفة"
            conditions.append("a.status ILIKE '%inactive%' OR a.status ILIKE '%غير%'")

        where = " AND ".join(conditions)
        rows = await conn.fetch(f"""
            SELECT a.id::text, a.asset_id, a.asset_type, a.asset_name,
                   a.health_score, a.status, a.layer_id::text,
                   ST_AsGeoJSON(a.geometry::geometry) as geometry
            FROM workspace.assets a
            WHERE {where}
              AND a.geometry IS NOT NULL
              AND ST_Within(a.geometry::geometry, ST_MakeEnvelope(-180,-90,180,90,4326))
            ORDER BY a.health_score ASC NULLS LAST
            LIMIT 100
        """, *params)

        features = [
            {
                "type": "Feature",
                "geometry": json.loads(r["geometry"]),
                "properties": {
                    "id": r["id"],
                    "asset_id": r["asset_id"],
                    "asset_type": r["asset_type"],
                    "asset_name": r["asset_name"],
                    "health_score": r["health_score"],
                    "status": r["status"],
                    "layer_id": r["layer_id"],
                    "analysis_type": "gis_query",
                }
            }
            for r in rows
        ]

        return {
            "query": req.query,
            "intent": intent,
            "result_label": result_label,
            "engine_parse": parsed,
            "count": len(features),
            "type": "FeatureCollection",
            "features": features,
        }


class SimulateRequest(BaseModel):
    project_id: str
    event_type: str = "pipe_failure"   # pipe_failure | sensor_outage | flood | power_loss
    severity: str = "medium"           # low | medium | high | critical
    asset_id: Optional[str] = None     # specific asset to simulate

# Simulation: ماذا يحدث لو؟
@router.post("/intelligence/simulate")
async def simulate_scenario(req: SimulateRequest):
    """
    محرك السيناريوهات — يحاكي تأثير حدث على الأصول:
    يحدد الأصول المتأثرة استناداً إلى علاقات المشروع والقرب الجغرافي.
    """

@router.get("/projects/{project_id}/gis-overview")
async def get_project_gis_overview(
    project_id: int,
    site_id: Optional[int] = None,
    x_tenant_id: Optional[str] = Header(None),
):
    """
    نظرة موحدة للمشروع تربط:
    - بيانات المشروع والمواقع
    - طبقات GIS والأصول المكانية
    - التقدم التنفيذي (مهام/معالم/وثائق/ميزانية)
    - ملخص جاهز للتقارير والتحليلات
    """
    await init_tables()
    pool = await get_db_pool()

    def _point_feature(feature_id: str, name: str, longitude, latitude, properties: Dict[str, Any]):
        if longitude is None or latitude is None:
            return None
        return {
            "type": "Feature",
            "id": feature_id,
            "geometry": {
                "type": "Point",
                "coordinates": [float(longitude), float(latitude)]
            },
            "properties": {
                "name": name,
                **properties,
            }
        }

    async with pool.acquire() as conn:
        await _ensure_sites_table(conn)

        project_query = """
            SELECT
                p.id,
                p.tenant_id,
                p.name,
                p.code,
                p.status,
                p.description,
                p.organization,
                p.budget,
                p.start_date,
                p.end_date,
                p.location_name,
                p.latitude,
                p.longitude,
                CASE
                    WHEN p.geometry IS NOT NULL THEN ST_AsGeoJSON(p.geometry)
                    ELSE NULL
                END AS geometry_geojson
            FROM workspace.projects p
            WHERE p.id = $1
              AND p.deleted_at IS NULL
              AND ($2::text IS NULL OR p.tenant_id = $2)
        """
        project = await conn.fetchrow(project_query, project_id, x_tenant_id)
        if not project:
            raise HTTPException(status_code=404, detail="المشروع غير موجود أو لا يتبع هذا المستأجر")

        if site_id is not None:
            site_exists = await conn.fetchval(
                "SELECT EXISTS(SELECT 1 FROM workspace.project_sites WHERE id = $1 AND project_id = $2 AND deleted_at IS NULL)",
                site_id, project_id
            )
            if not site_exists:
                raise HTTPException(status_code=404, detail="الموقع غير موجود ضمن هذا المشروع")

        site_rows = await conn.fetch(
            """
            SELECT
                s.id,
                s.project_id,
                s.name,
                s.code,
                s.site_type,
                s.description,
                s.latitude,
                s.longitude,
                s.status,
                s.parent_site_id,
                s.created_at,
                s.updated_at,
                CASE
                    WHEN s.geometry IS NOT NULL THEN ST_AsGeoJSON(s.geometry)
                    ELSE NULL
                END AS geometry_geojson,
                COALESCE(ls.layer_count, 0) AS layer_count,
                COALESCE(ast.asset_count, 0) AS asset_count
            FROM workspace.project_sites s
            LEFT JOIN (
                SELECT site_id, COUNT(*) AS layer_count
                FROM workspace.layers
                WHERE project_id = $1 AND deleted_at IS NULL
                GROUP BY site_id
            ) ls ON ls.site_id = s.id
            LEFT JOIN (
                SELECT site_id, COUNT(*) AS asset_count
                FROM workspace.assets
                WHERE deleted_at IS NULL
                GROUP BY site_id
            ) ast ON ast.site_id = s.id
            WHERE s.project_id = $1
              AND s.deleted_at IS NULL
              AND ($2::int IS NULL OR s.id = $2)
            ORDER BY s.id ASC
            """,
            project_id,
            site_id
        )

        layer_rows = await conn.fetch(
            """
            SELECT
                l.id,
                l.name,
                l.layer_type,
                l.status,
                l.color,
                l.site_id,
                l.parent_layer_id,
                COALESCE(NULLIF(TRIM(l.department), ''), 'غير مصنف') AS department,
                l.responsible_employee_id,
                l.created_at
            FROM workspace.layers l
            WHERE l.project_id = $1
              AND l.deleted_at IS NULL
              AND ($2::int IS NULL OR l.site_id = $2)
            ORDER BY l.created_at DESC
            """,
            project_id,
            site_id
        )

        asset_rows = await conn.fetch(
            """
            SELECT
                a.id,
                a.asset_id,
                a.asset_name,
                a.asset_type,
                a.status,
                a.health_score,
                a.department_owner,
                a.site_id,
                a.layer_id,
                CASE
                    WHEN a.geometry IS NOT NULL THEN ST_AsGeoJSON(a.geometry)
                    ELSE NULL
                END AS geometry_geojson
            FROM workspace.assets a
            LEFT JOIN workspace.layers l ON l.id = a.layer_id
            WHERE a.deleted_at IS NULL
              AND (
                                        a.project_id = $3
                                        OR l.project_id = $1
                    OR a.site_id IN (
                        SELECT id FROM workspace.project_sites
                                                WHERE project_id = $1 AND deleted_at IS NULL
                    )
              )
              AND ($2::int IS NULL OR a.site_id = $2)
            ORDER BY a.created_at DESC NULLS LAST
            """,
            project_id,
                        site_id,
                        str(project_id)
        )

        execution_row = await conn.fetchrow(
            """
            WITH budget_stats AS (
                SELECT
                    COUNT(*) AS budgets_count,
                    COALESCE(SUM(allocated_amount), 0) AS allocated_amount,
                    COALESCE(SUM(spent_amount), 0) AS spent_amount
                FROM workspace.project_budgets
                WHERE project_id = $1
                  AND ($2::text IS NULL OR tenant_id = $2)
            ),
            milestone_stats AS (
                SELECT
                    COUNT(*) AS milestones_count,
                    COUNT(*) FILTER (WHERE LOWER(COALESCE(status, '')) IN ('completed', 'done', 'closed')) AS completed_milestones
                FROM workspace.milestones
                WHERE project_id = $1
                  AND ($2::text IS NULL OR tenant_id = $2)
            ),
            task_stats AS (
                SELECT
                    COUNT(*) AS tasks_count,
                    COUNT(*) FILTER (WHERE LOWER(COALESCE(status, '')) IN ('completed', 'done', 'closed')) AS completed_tasks,
                    COUNT(*) FILTER (WHERE LOWER(COALESCE(status, '')) IN ('pending', 'open', 'todo', 'in_progress')) AS open_tasks
                FROM workspace.tasks
                WHERE project_id = $1
                  AND ($2::text IS NULL OR tenant_id = $2)
            ),
            document_stats AS (
                SELECT COUNT(*) AS documents_count
                FROM workspace.documents
                WHERE project_id = $1
                  AND ($2::text IS NULL OR tenant_id = $2)
            )
            SELECT *
            FROM budget_stats, milestone_stats, task_stats, document_stats
            """,
            project_id,
            x_tenant_id
        )

        layer_department_counts: Dict[str, int] = {}
        for row in layer_rows:
            layer_department_counts[row['department']] = layer_department_counts.get(row['department'], 0) + 1

        asset_department_stats: Dict[str, Dict[str, int]] = {}
        mapped_assets = 0
        for row in asset_rows:
            department = row['department_owner'] or 'غير مصنف'
            stats = asset_department_stats.setdefault(
                department,
                {"total": 0, "critical": 0, "warning": 0, "healthy": 0, "mapped": 0}
            )
            stats['total'] += 1
            if row['geometry_geojson']:
                stats['mapped'] += 1
                mapped_assets += 1
            score = row['health_score'] if row['health_score'] is not None else 100
            if score < 50:
                stats['critical'] += 1
            elif score < 80:
                stats['warning'] += 1
            else:
                stats['healthy'] += 1

        mapped_sites = sum(
            1 for row in site_rows
            if row['geometry_geojson'] or (row['longitude'] is not None and row['latitude'] is not None)
        )
        site_features = []
        for row in site_rows:
            if row['geometry_geojson']:
                site_features.append({
                    "type": "Feature",
                    "id": f"site-{row['id']}",
                    "geometry": json.loads(row['geometry_geojson']),
                    "properties": {
                        "site_id": row['id'],
                        "project_id": row['project_id'],
                        "name": row['name'],
                        "code": row['code'],
                        "site_type": row['site_type'],
                        "status": row['status'],
                        "layer_count": row['layer_count'],
                        "asset_count": row['asset_count'],
                    }
                })
            else:
                feature = _point_feature(
                    f"site-{row['id']}",
                    row['name'],
                    row['longitude'],
                    row['latitude'],
                    {
                        "site_id": row['id'],
                        "project_id": row['project_id'],
                        "code": row['code'],
                        "site_type": row['site_type'],
                        "status": row['status'],
                        "layer_count": row['layer_count'],
                        "asset_count": row['asset_count'],
                    }
                )
                if feature:
                    site_features.append(feature)

        asset_features = []
        for row in asset_rows[:300]:
            if row['geometry_geojson']:
                asset_features.append({
                    "type": "Feature",
                    "id": f"asset-{row['id']}",
                    "geometry": json.loads(row['geometry_geojson']),
                    "properties": {
                        "asset_id": row['asset_id'],
                        "asset_name": row['asset_name'],
                        "asset_type": row['asset_type'],
                        "status": row['status'],
                        "health_score": row['health_score'],
                        "department_owner": row['department_owner'],
                        "site_id": row['site_id'],
                        "layer_id": str(row['layer_id']) if row['layer_id'] else None,
                    }
                })

        project_feature = None
        if project['geometry_geojson']:
            project_feature = {
                "type": "Feature",
                "id": f"project-{project['id']}",
                "geometry": json.loads(project['geometry_geojson']),
                "properties": {
                    "project_id": project['id'],
                    "name": project['name'],
                    "status": project['status'],
                    "budget": float(project['budget']) if project['budget'] is not None else 0,
                    "location_name": project['location_name'],
                }
            }
        else:
            project_feature = _point_feature(
                f"project-{project['id']}",
                project['name'],
                project['longitude'],
                project['latitude'],
                {
                    "project_id": project['id'],
                    "status": project['status'],
                    "budget": float(project['budget']) if project['budget'] is not None else 0,
                    "location_name": project['location_name'],
                }
            )

        allocated_amount = float(execution_row['allocated_amount'] or 0)
        spent_amount = float(execution_row['spent_amount'] or 0)
        budget_utilization = round((spent_amount / allocated_amount) * 100, 2) if allocated_amount > 0 else 0.0
        task_completion = round((execution_row['completed_tasks'] / execution_row['tasks_count']) * 100, 2) if execution_row['tasks_count'] else 0.0
        milestone_completion = round((execution_row['completed_milestones'] / execution_row['milestones_count']) * 100, 2) if execution_row['milestones_count'] else 0.0

        recommendations = []
        if not site_rows:
            recommendations.append("إنشاء مواقع للمشروع حتى يمكن ربطه فعلياً بالخريطة والتحليلات المكانية")
        if site_rows and mapped_sites < len(site_rows):
            recommendations.append("استكمال الإحداثيات أو الهندسة للمواقع الناقصة لرفع تغطية GIS")
        if not layer_rows:
            recommendations.append("إنشاء طبقات GIS تشغيلية وربطها بالمواقع والأقسام")
        if not asset_rows:
            recommendations.append("ربط الأصول أو المعالم التشغيلية بالمشروع والمواقع لتمكين التحليلات الفنية")
        if budget_utilization == 0 and execution_row['budgets_count'] == 0:
            recommendations.append("ربط ميزانية المشروع لإظهار مؤشرات الصرف والتقارير التنفيذية")
        if execution_row['tasks_count'] == 0:
            recommendations.append("إضافة مهام ومعالم تشغيلية حتى تظهر مؤشرات التقدم والتوقعات")

        return {
            "success": True,
            "project": {
                "id": project['id'],
                "tenant_id": project['tenant_id'],
                "name": project['name'],
                "code": project['code'],
                "status": project['status'],
                "description": project['description'],
                "organization": project['organization'],
                "budget": float(project['budget']) if project['budget'] is not None else None,
                "start_date": project['start_date'].isoformat() if project['start_date'] else None,
                "end_date": project['end_date'].isoformat() if project['end_date'] else None,
                "location_name": project['location_name'],
                "latitude": float(project['latitude']) if project['latitude'] is not None else None,
                "longitude": float(project['longitude']) if project['longitude'] is not None else None,
                "has_geometry": bool(project['geometry_geojson']),
            },
            "spatial_summary": {
                "sites_total": len(site_rows),
                "sites_mapped": mapped_sites,
                "layers_total": len(layer_rows),
                "assets_total": len(asset_rows),
                "assets_mapped": mapped_assets,
                "gis_coverage_pct": round(((mapped_sites + mapped_assets) / max(len(site_rows) + len(asset_rows), 1)) * 100, 2),
            },
            "execution_summary": {
                "budgets_count": execution_row['budgets_count'],
                "allocated_amount": allocated_amount,
                "spent_amount": spent_amount,
                "budget_utilization_pct": budget_utilization,
                "milestones_count": execution_row['milestones_count'],
                "completed_milestones": execution_row['completed_milestones'],
                "milestone_completion_pct": milestone_completion,
                "tasks_count": execution_row['tasks_count'],
                "completed_tasks": execution_row['completed_tasks'],
                "open_tasks": execution_row['open_tasks'],
                "task_completion_pct": task_completion,
                "documents_count": execution_row['documents_count'],
            },
            "department_linkage": {
                "layer_departments": layer_department_counts,
                "asset_departments": asset_department_stats,
                "linked_departments_count": len(set(list(layer_department_counts.keys()) + list(asset_department_stats.keys()))),
            },
            "sites": [dict(row) for row in site_rows],
            "layers": [
                {
                    **dict(row),
                    "id": str(row['id']),
                    "parent_layer_id": str(row['parent_layer_id']) if row['parent_layer_id'] else None,
                }
                for row in layer_rows
            ],
            "report_context": {
                "project_feature": project_feature,
                "sites_geojson": {
                    "type": "FeatureCollection",
                    "features": site_features,
                },
                "assets_geojson": {
                    "type": "FeatureCollection",
                    "features": asset_features,
                    "truncated": len(asset_rows) > len(asset_features),
                }
            },
            "recommendations": recommendations,
            "generated_at": datetime.utcnow().isoformat(),
        }

    await init_tables()
    pool = await get_db_pool()

    severity_radius = {"low": 200, "medium": 500, "high": 1500, "critical": 5000}
    severity_health_impact = {"low": 10, "medium": 25, "high": 50, "critical": 80}
    radius_m = severity_radius.get(req.severity, 500)
    health_drop = severity_health_impact.get(req.severity, 25)

    async with pool.acquire() as conn:
        # Get source asset if specified
        source_asset = None
        if req.asset_id:
            source_asset = await conn.fetchrow("""
                SELECT a.id::text, a.asset_id, a.asset_type, a.asset_name,
                       a.health_score, a.status,
                       ST_AsGeoJSON(a.geometry::geometry) as geometry,
                       ST_X(ST_Centroid(a.geometry::geometry)) as lon,
                       ST_Y(ST_Centroid(a.geometry::geometry)) as lat
                FROM workspace.assets a
                WHERE (a.id::text = $1 OR a.asset_id = $1)
                  AND a.deleted_at IS NULL
                  AND a.geometry IS NOT NULL
                  AND ST_Within(a.geometry::geometry, ST_MakeEnvelope(-180,-90,180,90,4326))
            """, req.asset_id)

        # If no asset or no geometry, get centroid of project assets
        if not source_asset:
            source_asset = await conn.fetchrow("""
                SELECT ST_X(ST_Centroid(ST_Collect(a.geometry::geometry))) as lon,
                       ST_Y(ST_Centroid(ST_Collect(a.geometry::geometry))) as lat
                FROM workspace.assets a
                WHERE a.project_id = $1 AND a.deleted_at IS NULL
                  AND a.geometry IS NOT NULL
                  AND ST_Within(a.geometry::geometry, ST_MakeEnvelope(-180,-90,180,90,4326))
            """, req.project_id)

        if not source_asset or not source_asset["lon"]:
            raise HTTPException(status_code=404, detail="لم يتم العثور على أصل للمحاكاة")

        lon, lat = float(source_asset["lon"]), float(source_asset["lat"])

        # Find affected assets within radius
        affected = await conn.fetch("""
            SELECT a.id::text, a.asset_id, a.asset_type, a.asset_name,
                   a.health_score, a.status,
                   ST_AsGeoJSON(a.geometry::geometry) as geometry,
                   ST_Distance(
                       ST_Transform(a.geometry::geometry, 3857),
                       ST_Transform(ST_SetSRID(ST_MakePoint($1,$2), 4326), 3857)
                   ) AS distance_m
            FROM workspace.assets a
            WHERE a.project_id = $3 AND a.deleted_at IS NULL
              AND a.geometry IS NOT NULL
              AND ST_Within(a.geometry::geometry, ST_MakeEnvelope(-180,-90,180,90,4326))
              AND ST_DWithin(
                  ST_Transform(a.geometry::geometry, 3857),
                  ST_Transform(ST_SetSRID(ST_MakePoint($1,$2), 4326), 3857),
                  $4
              )
            ORDER BY distance_m ASC
            LIMIT 100
        """, lon, lat, req.project_id, float(radius_m))

        event_labels = {
            "pipe_failure": "انكسار خط أنابيب",
            "sensor_outage": "عطل حساس",
            "flood": "فيضان",
            "power_loss": "انقطاع الكهرباء",
        }

        affected_features = []
        for r in affected:
            projected_health = max(0, (r["health_score"] or 80) - health_drop)
            affected_features.append({
                "type": "Feature",
                "geometry": json.loads(r["geometry"]) if r["geometry"] else None,
                "properties": {
                    "id": r["id"],
                    "asset_id": r["asset_id"],
                    "asset_type": r["asset_type"],
                    "asset_name": r["asset_name"],
                    "current_health": r["health_score"],
                    "projected_health": projected_health,
                    "health_drop": health_drop,
                    "distance_m": round(float(r["distance_m"]), 1),
                    "impact_level": "critical" if projected_health < 20 else "high" if projected_health < 40 else "moderate",
                    "analysis_type": "simulation",
                }
            })

        return {
            "project_id": req.project_id,
            "event_type": req.event_type,
            "event_label": event_labels.get(req.event_type, req.event_type),
            "severity": req.severity,
            "epicenter": {"lon": lon, "lat": lat, "radius_m": radius_m},
            "total_affected": len(affected_features),
            "critical_assets": sum(1 for f in affected_features if f["properties"]["impact_level"] == "critical"),
            "estimated_health_drop": health_drop,
            "type": "FeatureCollection",
            "features": affected_features,
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PHASE 13C — POST-INGESTION VALIDATION ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get("/validate-upload/{batch_id}")
async def validate_upload_batch(
    batch_id: str,
    tenant_id: Optional[str] = None,
    project_id: Optional[str] = None,
    x_user_id: Optional[str] = Header(None),
):
    """
    التحقق من استمرارية دفعة تحميل بيانات — Verify that an ingestion batch persisted correctly.

    Returns:
    - audit_record: the workspace.ingestion_audit row
    - assets_count: number of workspace.assets rows with this import_batch
    - geometry_valid_count: count with valid geometry
    - brain_visible: whether grounded brain can query these assets
    - grounded: True if all checks pass
    """
    pool = get_pool()
    from ai_orchestrator.ingestion_persistence import validate_ingestion_batch
    import uuid as _uuid
    try:
        batch_uuid = _uuid.UUID(batch_id)
    except ValueError:
        return JSONResponse(
            status_code=400,
            content={"error": f"batch_id غير صالح: {batch_id}", "grounded": False}
        )

    result = await validate_ingestion_batch(
        pool=pool,
        batch_id=batch_uuid,
        tenant_id=tenant_id,
        project_id=project_id
    )
    status_code = 200 if result.get("grounded") else 422
    return JSONResponse(status_code=status_code, content=result)


@router.get("/brain-visibility")
async def brain_visibility_check(
    tenant_id: str,
    project_id: Optional[str] = None,
    batch_id: Optional[str] = None,
    x_user_id: Optional[str] = Header(None),
):
    """
    التحقق من رؤية المخ المعرفي للبيانات — Check whether the grounded brain can see uploaded assets.

    Uses the exact SQL path the grounded brain uses:
      SELECT * FROM workspace.assets WHERE tenant_id=$1 [AND project_id=$2] [AND import_batch=$3]

    Returns:
    - visible_count: number of assets the brain can see
    - sample_ids: first 5 asset UUIDs
    - grounded: True if visible_count > 0
    """
    pool = get_pool()
    from ai_orchestrator.ingestion_persistence import validate_brain_visibility
    import uuid as _uuid

    batch_uuid = None
    if batch_id:
        try:
            batch_uuid = _uuid.UUID(batch_id)
        except ValueError:
            return JSONResponse(
                status_code=400,
                content={"error": f"batch_id غير صالح: {batch_id}", "grounded": False}
            )

    result = await validate_brain_visibility(
        pool=pool,
        tenant_id=tenant_id,
        project_id=project_id,
        batch_id=batch_uuid
    )
    status_code = 200 if result.get("grounded") else 404
    return JSONResponse(status_code=status_code, content=result)

