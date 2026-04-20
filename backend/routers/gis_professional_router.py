import os
"""
GIS Professional API Router
============================
Endpoints for Projects → Layers → Features hierarchy
Supports professional GIS operations with proper data separation
"""

from fastapi import APIRouter, HTTPException, Query, Header
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from uuid import UUID
import asyncpg
import json
from datetime import datetime

router = APIRouter(prefix="/api/v1/gis", tags=["GIS Professional"])

# Database connection pool
_pool = None

async def get_db_pool():
    global _pool
    if not _pool:
        _pool = await asyncpg.create_pool(
            f"postgresql://digital:{os.getenv('DB_PASSWORD', '')}@localhost:5433/digital_employees",
            min_size=2,
            max_size=10
        )
    return _pool

# ============================================================================
# PYDANTIC MODELS
# ============================================================================

class LayerCreate(BaseModel):
    project_id: int
    layer_name: str
    layer_type: Optional[str] = "infrastructure"
    description: Optional[str] = None
    owner_name: Optional[str] = None
    owner_email: Optional[str] = None
    owner_phone: Optional[str] = None
    department: Optional[str] = None
    color: str = "#3b82f6"
    enable_clustering: bool = True

class LayerUpdate(BaseModel):
    layer_name: Optional[str] = None
    description: Optional[str] = None
    color: Optional[str] = None
    is_visible: Optional[bool] = None
    display_order: Optional[int] = None

class FeatureCreate(BaseModel):
    project_id: int
    layer_id: UUID
    feature_name: str
    feature_type: str  # 'point', 'line', 'polygon'
    geometry: Dict[str, Any]  # GeoJSON geometry
    properties: Optional[Dict[str, Any]] = {}
    style_override: Optional[Dict[str, Any]] = None

class FeatureUpdate(BaseModel):
    feature_name: Optional[str] = None
    geometry: Optional[Dict[str, Any]] = None
    properties: Optional[Dict[str, Any]] = None
    is_visible: Optional[bool] = None

# ============================================================================
# PROJECT LAYERS ENDPOINTS
# ============================================================================

@router.get("/projects/{project_id}/layers")
async def get_project_layers(project_id: int):
    """
    Get all layers for a specific project
    Returns layers ordered by display_order
    """
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT 
                l.id,
                l.project_id,
                l.layer_name,
                l.layer_type,
                l.description,
                l.color,
                l.is_visible,
                l.enable_clustering,
                l.display_order,
                l.owner_name,
                l.department,
                l.status,
                COUNT(f.id) AS feature_count,
                l.created_at
            FROM workspace.project_layers l
            LEFT JOIN workspace.layer_features f ON l.id = f.layer_id AND f.status = 'active'
            WHERE l.project_id = $1 AND l.status = 'active'
            GROUP BY l.id
            ORDER BY l.display_order, l.created_at
        """, project_id)
        
        return {
            "success": True,
            "project_id": project_id,
            "layers": [
                {
                    "id": str(row["id"]),
                    "project_id": row["project_id"],
                    "layer_name": row["layer_name"],
                    "layer_type": row["layer_type"],
                    "description": row["description"],
                    "color": row["color"],
                    "is_visible": row["is_visible"],
                    "enable_clustering": row["enable_clustering"],
                    "display_order": row["display_order"],
                    "owner_name": row["owner_name"],
                    "department": row["department"],
                    "feature_count": row["feature_count"],
                    "created_at": row["created_at"].isoformat() if row["created_at"] else None
                }
                for row in rows
            ]
        }

@router.post("/layers")
async def create_layer(layer: LayerCreate):
    """
    Create a new layer within a project
    """
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        # Check if project exists
        project = await conn.fetchrow(
            "SELECT id FROM workspace.projects WHERE id = $1",
            layer.project_id
        )
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        
        # Create layer
        row = await conn.fetchrow("""
            INSERT INTO workspace.project_layers (
                project_id, layer_name, layer_type, description,
                owner_name, owner_email, owner_phone, department,
                color, enable_clustering
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
            RETURNING id, created_at
        """, 
            layer.project_id,
            layer.layer_name,
            layer.layer_type,
            layer.description,
            layer.owner_name,
            layer.owner_email,
            layer.owner_phone,
            layer.department,
            layer.color,
            layer.enable_clustering
        )
        
        return {
            "success": True,
            "layer_id": str(row["id"]),
            "message": f"Layer '{layer.layer_name}' created successfully",
            **layer.dict()
        }

@router.put("/layers/{layer_id}")
async def update_layer(layer_id: UUID, update: LayerUpdate):
    """
    Update layer properties
    """
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        # Build dynamic UPDATE query
        set_clauses = []
        params = [layer_id]
        param_idx = 2
        
        if update.layer_name is not None:
            set_clauses.append(f"layer_name = ${param_idx}")
            params.append(update.layer_name)
            param_idx += 1
        
        if update.description is not None:
            set_clauses.append(f"description = ${param_idx}")
            params.append(update.description)
            param_idx += 1
        
        if update.color is not None:
            set_clauses.append(f"color = ${param_idx}")
            params.append(update.color)
            param_idx += 1
        
        if update.is_visible is not None:
            set_clauses.append(f"is_visible = ${param_idx}")
            params.append(update.is_visible)
            param_idx += 1
        
        if update.display_order is not None:
            set_clauses.append(f"display_order = ${param_idx}")
            params.append(update.display_order)
            param_idx += 1
        
        if not set_clauses:
            raise HTTPException(status_code=400, detail="No fields to update")
        
        set_clauses.append(f"updated_at = NOW()")
        
        query = f"""
            UPDATE workspace.project_layers
            SET {', '.join(set_clauses)}
            WHERE id = $1
            RETURNING id, layer_name
        """
        
        row = await conn.fetchrow(query, *params)
        
        if not row:
            raise HTTPException(status_code=404, detail="Layer not found")
        
        return {
            "success": True,
            "layer_id": str(row["id"]),
            "layer_name": row["layer_name"],
            "message": "Layer updated successfully"
        }

@router.delete("/layers/{layer_id}")
async def delete_layer(layer_id: UUID):
    """
    Delete a layer (and all its features via CASCADE)
    """
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        # Soft delete (set status to archived)
        row = await conn.fetchrow("""
            UPDATE workspace.project_layers
            SET status = 'archived', updated_at = NOW()
            WHERE id = $1
            RETURNING id, layer_name
        """, layer_id)
        
        if not row:
            raise HTTPException(status_code=404, detail="Layer not found")
        
        return {
            "success": True,
            "layer_id": str(row["id"]),
            "message": f"Layer '{row['layer_name']}' archived successfully"
        }

@router.post("/layers/{layer_id}/toggle")
async def toggle_layer_visibility(layer_id: UUID):
    """
    Toggle layer visibility (show/hide on map)
    """
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            UPDATE workspace.project_layers
            SET is_visible = NOT is_visible, updated_at = NOW()
            WHERE id = $1
            RETURNING id, layer_name, is_visible
        """, layer_id)
        
        if not row:
            raise HTTPException(status_code=404, detail="Layer not found")
        
        return {
            "success": True,
            "layer_id": str(row["id"]),
            "layer_name": row["layer_name"],
            "is_visible": row["is_visible"],
            "message": f"Layer visibility: {'shown' if row['is_visible'] else 'hidden'}"
        }

# ============================================================================
# LAYER FEATURES ENDPOINTS
# ============================================================================

@router.get("/projects/{project_id}/features")
async def get_project_features(
    project_id: int,
    layer_id: Optional[UUID] = Query(None, description="Filter by specific layer"),
    visible_only: bool = Query(True, description="Show only visible features"),
    bbox: Optional[str] = Query(None, description="Bounding box: min_lng,min_lat,max_lng,max_lat")
):
    """
    Get all features for a project (optionally filtered by layer or bounding box)
    Returns GeoJSON FeatureCollection
    """
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        # Build query filters
        filters = ["f.project_id = $1", "f.status = 'active'", "l.status = 'active'"]
        params = [project_id]
        param_idx = 2
        
        if layer_id:
            filters.append(f"f.layer_id = ${param_idx}")
            params.append(layer_id)
            param_idx += 1
        
        if visible_only:
            filters.append("f.is_visible = TRUE")
            filters.append("l.is_visible = TRUE")
        
        # Bounding box filter (for viewport optimization)
        if bbox:
            try:
                min_lng, min_lat, max_lng, max_lat = map(float, bbox.split(','))
                filters.append(f"""
                    ST_Intersects(
                        f.geometry,
                        ST_MakeEnvelope(${param_idx}, ${param_idx+1}, ${param_idx+2}, ${param_idx+3}, 4326)
                    )
                """)
                params.extend([min_lng, min_lat, max_lng, max_lat])
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"Invalid bbox format: {e}")
        
        query = f"""
            SELECT 
                f.id,
                f.feature_name,
                f.feature_type,
                ST_AsGeoJSON(f.geometry) as geometry,
                f.properties,
                f.style_override,
                f.cluster_group,
                f.disable_clustering,
                l.id AS layer_id,
                l.layer_name,
                l.layer_type,
                l.color AS layer_color,
                l.enable_clustering AS layer_clustering
            FROM workspace.layer_features f
            JOIN workspace.project_layers l ON f.layer_id = l.id
            WHERE {' AND '.join(filters)}
            ORDER BY l.display_order, f.display_order
        """
        
        rows = await conn.fetch(query, *params)
        
        features = []
        for row in rows:
            geometry = json.loads(row["geometry"]) if row["geometry"] else None
            features.append({
                "type": "Feature",
                "id": str(row["id"]),
                "geometry": geometry,
                "properties": {
                    "feature_name": row["feature_name"],
                    "feature_type": row["feature_type"],
                    "layer_id": str(row["layer_id"]),
                    "layer_name": row["layer_name"],
                    "layer_type": row["layer_type"],
                    "layer_color": row["layer_color"],
                    "should_cluster": row["layer_clustering"] and not row["disable_clustering"],
                    "cluster_group": row["cluster_group"],
                    **(row["properties"] or {})
                }
            })
        
        return {
            "type": "FeatureCollection",
            "project_id": project_id,
            "feature_count": len(features),
            "features": features
        }

@router.post("/features")
async def create_feature(feature: FeatureCreate):
    """
    Create a new feature (point/line/polygon) in a layer
    """
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        # Validate layer exists and belongs to project
        layer = await conn.fetchrow("""
            SELECT id, project_id FROM workspace.project_layers
            WHERE id = $1 AND project_id = $2 AND status = 'active'
        """, feature.layer_id, feature.project_id)
        
        if not layer:
            raise HTTPException(status_code=404, detail="Layer not found or doesn't belong to this project")
        
        # Convert GeoJSON to PostGIS geometry
        geometry_wkt = json.dumps(feature.geometry)
        
        try:
            row = await conn.fetchrow("""
                INSERT INTO workspace.layer_features (
                    project_id, layer_id, feature_name, feature_type,
                    geometry, properties, style_override
                )
                VALUES (
                    $1, $2, $3, $4,
                    ST_GeomFromGeoJSON($5), $6::jsonb, $7::jsonb
                )
                RETURNING id, ST_AsGeoJSON(geometry) as geometry
            """,
                feature.project_id,
                feature.layer_id,
                feature.feature_name,
                feature.feature_type,
                geometry_wkt,
                json.dumps(feature.properties),
                json.dumps(feature.style_override) if feature.style_override else None
            )
            
            return {
                "success": True,
                "feature_id": str(row["id"]),
                "geometry": json.loads(row["geometry"]),
                "message": f"Feature '{feature.feature_name}' created successfully"
            }
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid geometry: {str(e)}")

@router.put("/features/{feature_id}")
async def update_feature(feature_id: UUID, update: FeatureUpdate):
    """
    Update feature properties or geometry
    """
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        set_clauses = []
        params = [feature_id]
        param_idx = 2
        
        if update.feature_name is not None:
            set_clauses.append(f"feature_name = ${param_idx}")
            params.append(update.feature_name)
            param_idx += 1
        
        if update.geometry is not None:
            set_clauses.append(f"geometry = ST_GeomFromGeoJSON(${param_idx})")
            params.append(json.dumps(update.geometry))
            param_idx += 1
        
        if update.properties is not None:
            set_clauses.append(f"properties = ${param_idx}::jsonb")
            params.append(json.dumps(update.properties))
            param_idx += 1
        
        if update.is_visible is not None:
            set_clauses.append(f"is_visible = ${param_idx}")
            params.append(update.is_visible)
            param_idx += 1
        
        if not set_clauses:
            raise HTTPException(status_code=400, detail="No fields to update")
        
        set_clauses.append("updated_at = NOW()")
        
        query = f"""
            UPDATE workspace.layer_features
            SET {', '.join(set_clauses)}
            WHERE id = $1
            RETURNING id, feature_name
        """
        
        row = await conn.fetchrow(query, *params)
        
        if not row:
            raise HTTPException(status_code=404, detail="Feature not found")
        
        return {
            "success": True,
            "feature_id": str(row["id"]),
            "message": "Feature updated successfully"
        }

@router.delete("/features/{feature_id}")
async def delete_feature(feature_id: UUID):
    """
    Delete a feature
    """
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            UPDATE workspace.layer_features
            SET status = 'archived', updated_at = NOW()
            WHERE id = $1
            RETURNING id, feature_name
        """, feature_id)
        
        if not row:
            raise HTTPException(status_code=404, detail="Feature not found")
        
        return {
            "success": True,
            "feature_id": str(row["id"]),
            "message": f"Feature '{row['feature_name']}' deleted successfully"
        }

# ============================================================================
# BATCH OPERATIONS
# ============================================================================

@router.post("/features/batch")
async def create_features_batch(features: List[FeatureCreate]):
    """
    Create multiple features in one request (bulk insert)
    Useful for file uploads
    """
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        created_ids = []
        
        async with conn.transaction():
            for feature in features:
                # Validate layer
                layer = await conn.fetchrow("""
                    SELECT id FROM workspace.project_layers
                    WHERE id = $1 AND project_id = $2 AND status = 'active'
                """, feature.layer_id, feature.project_id)
                
                if not layer:
                    continue  # Skip invalid features
                
                # Insert feature
                try:
                    row = await conn.fetchrow("""
                        INSERT INTO workspace.layer_features (
                            project_id, layer_id, feature_name, feature_type,
                            geometry, properties, style_override
                        )
                        VALUES ($1, $2, $3, $4, ST_GeomFromGeoJSON($5), $6::jsonb, $7::jsonb)
                        RETURNING id
                    """,
                        feature.project_id,
                        feature.layer_id,
                        feature.feature_name,
                        feature.feature_type,
                        json.dumps(feature.geometry),
                        json.dumps(feature.properties),
                        json.dumps(feature.style_override) if feature.style_override else None
                    )
                    created_ids.append(str(row["id"]))
                except Exception as e:
                    # Log error but continue with other features
                    print(f"Error creating feature {feature.feature_name}: {e}")
        
        return {
            "success": True,
            "created_count": len(created_ids),
            "feature_ids": created_ids,
            "message": f"Created {len(created_ids)} features successfully"
        }

# ============================================================================
# STATISTICS & ANALYSIS
# ============================================================================

@router.get("/projects/{project_id}/stats")
async def get_project_stats(project_id: int):
    """
    Get comprehensive statistics for a project
    """
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        stats = await conn.fetchrow("""
            SELECT
                COUNT(DISTINCT l.id) AS layer_count,
                COUNT(f.id) AS feature_count,
                COUNT(f.id) FILTER (WHERE f.feature_type = 'point') AS point_count,
                COUNT(f.id) FILTER (WHERE f.feature_type = 'line') AS line_count,
                COUNT(f.id) FILTER (WHERE f.feature_type = 'polygon') AS polygon_count,
                ST_Extent(f.geometry) AS bounding_box
            FROM workspace.project_layers l
            LEFT JOIN workspace.layer_features f ON l.id = f.layer_id AND f.status = 'active'
            WHERE l.project_id = $1 AND l.status = 'active'
        """, project_id)
        
        return {
            "project_id": project_id,
            "layer_count": stats["layer_count"] or 0,
            "feature_count": stats["feature_count"] or 0,
            "feature_types": {
                "points": stats["point_count"] or 0,
                "lines": stats["line_count"] or 0,
                "polygons": stats["polygon_count"] or 0
            },
            "bounding_box": str(stats["bounding_box"]) if stats["bounding_box"] else None
        }

# ============================================================================
# HEALTH CHECK
# ============================================================================

@router.get("/health")
async def health_check():
    """
    Check GIS API health and database connectivity
    """
    try:
        pool = await get_db_pool()
        async with pool.acquire() as conn:
            result = await conn.fetchval("SELECT COUNT(*) FROM workspace.project_layers")
            return {
                "status": "healthy",
                "database": "connected",
                "layers_count": result
            }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }


# ============================================================================
# UNIFIED GIS ENDPOINTS — ربط كل الإدارات بالخريطة
# ============================================================================

@router.get("/unified/sites")
async def get_unified_sites(
    project_ids: Optional[str] = Query(None, description="IDs مشاريع مفصولة بفاصلة"),
    x_tenant_id: Optional[str] = Header(None),
    x_user_role: Optional[str] = Header(None),
):
    """
    جلب كل المواقع من جميع المشاريع مع إحصاء الكيانات لكل إدارة.
    يُستخدم من الخريطة الموحدة لعرض الماركرات مع عداداتها.
    """
    pool = await get_db_pool()
    tenant_id = x_tenant_id or 'aaaaaaaa-0000-4000-a000-000000000001'

    async with pool.acquire() as conn:
        # تحديد المشاريع المطلوبة
        if project_ids:
            pids = [int(p.strip()) for p in project_ids.split(',') if p.strip().isdigit()]
        else:
            rows = await conn.fetch(
                "SELECT id FROM workspace.projects WHERE tenant_id=$1 AND deleted_at IS NULL",
                tenant_id
            )
            pids = [r['id'] for r in rows]

        if not pids:
            return {"success": True, "sites": []}

        # جلب المواقع مع أسماء مشاريعها
        sites_rows = await conn.fetch("""
            SELECT
                ps.id AS site_id,
                ps.name AS site_name,
                ps.code AS site_code,
                ps.site_type,
                ps.latitude,
                ps.longitude,
                ps.status,
                ps.project_id,
                p.name AS project_name
            FROM workspace.project_sites ps
            JOIN workspace.projects p ON ps.project_id = p.id
            WHERE ps.project_id = ANY($1) AND ps.deleted_at IS NULL
              AND ps.latitude IS NOT NULL AND ps.longitude IS NOT NULL
            ORDER BY ps.project_id, ps.id
        """, pids)

        # للكل موقع، نحسب الكيانات من كل إدارة
        results = []
        for s in sites_rows:
            site_id = s['site_id']
            project_id = s['project_id']

            counts: Dict[str, int] = {}

            # أصول
            try:
                cnt = await conn.fetchval(
                    "SELECT COUNT(*) FROM assets_core.assets WHERE site_id=$1 AND deleted_at IS NULL",
                    site_id
                )
                if cnt: counts['asset'] = int(cnt)
            except Exception:
                pass

            # موظفون
            try:
                cnt = await conn.fetchval(
                    "SELECT COUNT(*) FROM hr_core.employees WHERE site_id=$1 AND deleted_at IS NULL",
                    site_id
                )
                if cnt: counts['employee'] = int(cnt)
            except Exception:
                pass

            # أوامر عمل
            try:
                cnt = await conn.fetchval(
                    "SELECT COUNT(*) FROM maintenance_core.work_orders WHERE site_id=$1 AND deleted_at IS NULL",
                    site_id
                )
                if cnt: counts['work_order'] = int(cnt)
            except Exception:
                pass

            # أوامر شراء
            try:
                cnt = await conn.fetchval(
                    "SELECT COUNT(*) FROM procurement_core.purchase_orders WHERE site_id=$1 AND deleted_at IS NULL",
                    site_id
                )
                if cnt: counts['purchase_order'] = int(cnt)
            except Exception:
                pass

            # عقود
            try:
                cnt = await conn.fetchval(
                    "SELECT COUNT(*) FROM contracts_core.contracts WHERE site_id=$1 AND deleted_at IS NULL",
                    site_id
                )
                if cnt: counts['contract'] = int(cnt)
            except Exception:
                pass

            # مخزون
            try:
                cnt = await conn.fetchval(
                    "SELECT COUNT(*) FROM inventory_core.inventory_items WHERE site_id=$1 AND deleted_at IS NULL",
                    site_id
                )
                if cnt: counts['inventory_item'] = int(cnt)
            except Exception:
                pass

            results.append({
                "site_id": site_id,
                "site_name": s['site_name'],
                "site_code": s['site_code'],
                "site_type": s['site_type'] or 'field',
                "latitude": float(s['latitude']),
                "longitude": float(s['longitude']),
                "status": s['status'],
                "project_id": project_id,
                "project_name": s['project_name'] or f"مشروع #{project_id}",
                "entities_count": sum(counts.values()),
                "entities_by_category": counts,
            })

        return {"success": True, "sites": results}


@router.get("/unified/site/{site_id}/entities")
async def get_site_entities(
    site_id: int,
    categories: Optional[str] = Query(None, description="فئات مفصولة بفاصلة"),
    x_tenant_id: Optional[str] = Header(None),
):
    """
    جلب كل الكيانات لموقع معين من جميع الإدارات.
    يُستخدم عند النقر على ماركر في الخريطة.
    """
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        # جلب معلومات الموقع
        site = await conn.fetchrow(
            """SELECT ps.id, ps.name, ps.project_id, ps.latitude, ps.longitude,
                      p.name AS project_name
               FROM workspace.project_sites ps
               JOIN workspace.projects p ON ps.project_id = p.id
               WHERE ps.id=$1 AND ps.deleted_at IS NULL""",
            site_id
        )
        if not site:
            raise HTTPException(status_code=404, detail="الموقع غير موجود")

        project_id = site['project_id']
        cats = set(categories.split(',')) if categories else None

        entities = []

        # ── أصول ─────────────────────────────────────────────────────────────
        if not cats or 'asset' in cats:
            try:
                rows = await conn.fetch("""
                    SELECT id, asset_name, asset_type, status, health_score,
                           acquisition_value, created_at
                    FROM assets_core.assets
                    WHERE site_id=$1 AND deleted_at IS NULL
                    ORDER BY created_at DESC LIMIT 100
                """, site_id)
                for r in rows:
                    entities.append({
                        "id": r['id'], "category": "asset",
                        "title": r['asset_name'] or f"أصل #{r['id']}",
                        "subtitle": r['asset_type'],
                        "status": r['status'],
                        "value": f"صحة: {r['health_score']}%" if r['health_score'] else None,
                        "site_id": site_id, "project_id": project_id,
                        "created_at": r['created_at'].isoformat() if r['created_at'] else None,
                    })
            except Exception:
                pass

        # ── موظفون ────────────────────────────────────────────────────────────
        if not cats or 'employee' in cats:
            try:
                rows = await conn.fetch("""
                    SELECT id, full_name, job_title, status, created_at
                    FROM hr_core.employees
                    WHERE site_id=$1 AND deleted_at IS NULL
                    ORDER BY created_at DESC LIMIT 100
                """, site_id)
                for r in rows:
                    entities.append({
                        "id": r['id'], "category": "employee",
                        "title": r['full_name'] or f"موظف #{r['id']}",
                        "subtitle": r['job_title'],
                        "status": r['status'],
                        "site_id": site_id, "project_id": project_id,
                        "created_at": r['created_at'].isoformat() if r['created_at'] else None,
                    })
            except Exception:
                pass

        # ── أوامر عمل ─────────────────────────────────────────────────────────
        if not cats or 'work_order' in cats:
            try:
                rows = await conn.fetch("""
                    SELECT id, title, work_type, status, created_at
                    FROM maintenance_core.work_orders
                    WHERE site_id=$1 AND deleted_at IS NULL
                    ORDER BY created_at DESC LIMIT 100
                """, site_id)
                for r in rows:
                    entities.append({
                        "id": r['id'], "category": "work_order",
                        "title": r['title'] or f"أمر عمل #{r['id']}",
                        "subtitle": r['work_type'],
                        "status": r['status'],
                        "site_id": site_id, "project_id": project_id,
                        "created_at": r['created_at'].isoformat() if r['created_at'] else None,
                    })
            except Exception:
                pass

        # ── أوامر شراء ────────────────────────────────────────────────────────
        if not cats or 'purchase_order' in cats:
            try:
                rows = await conn.fetch("""
                    SELECT id, order_number, supplier_name, status, total_amount, created_at
                    FROM procurement_core.purchase_orders
                    WHERE site_id=$1 AND deleted_at IS NULL
                    ORDER BY created_at DESC LIMIT 100
                """, site_id)
                for r in rows:
                    entities.append({
                        "id": r['id'], "category": "purchase_order",
                        "title": r['order_number'] or f"أمر شراء #{r['id']}",
                        "subtitle": r['supplier_name'],
                        "status": r['status'],
                        "value": f"{float(r['total_amount']):,.0f} د.ل" if r['total_amount'] else None,
                        "site_id": site_id, "project_id": project_id,
                        "created_at": r['created_at'].isoformat() if r['created_at'] else None,
                    })
            except Exception:
                pass

        # ── عقود ──────────────────────────────────────────────────────────────
        if not cats or 'contract' in cats:
            try:
                rows = await conn.fetch("""
                    SELECT id, contract_number, contractor_name, status, contract_value, created_at
                    FROM contracts_core.contracts
                    WHERE site_id=$1 AND deleted_at IS NULL
                    ORDER BY created_at DESC LIMIT 50
                """, site_id)
                for r in rows:
                    entities.append({
                        "id": r['id'], "category": "contract",
                        "title": r['contract_number'] or f"عقد #{r['id']}",
                        "subtitle": r['contractor_name'],
                        "status": r['status'],
                        "value": f"{float(r['contract_value']):,.0f} د.ل" if r['contract_value'] else None,
                        "site_id": site_id, "project_id": project_id,
                        "created_at": r['created_at'].isoformat() if r['created_at'] else None,
                    })
            except Exception:
                pass

        # ── مخزون ─────────────────────────────────────────────────────────────
        if not cats or 'inventory_item' in cats:
            try:
                rows = await conn.fetch("""
                    SELECT id, item_name, item_type, status, quantity, created_at
                    FROM inventory_core.inventory_items
                    WHERE site_id=$1 AND deleted_at IS NULL
                    ORDER BY created_at DESC LIMIT 100
                """, site_id)
                for r in rows:
                    entities.append({
                        "id": r['id'], "category": "inventory_item",
                        "title": r['item_name'] or f"بند #{r['id']}",
                        "subtitle": r['item_type'],
                        "status": r['status'],
                        "value": f"الكمية: {r['quantity']}" if r['quantity'] else None,
                        "site_id": site_id, "project_id": project_id,
                        "created_at": r['created_at'].isoformat() if r['created_at'] else None,
                    })
            except Exception:
                pass

        return {
            "success": True,
            "site_id": site_id,
            "site_name": site['name'],
            "project_name": site['project_name'],
            "latitude": float(site['latitude']),
            "longitude": float(site['longitude']),
            "entities": entities,
            "entities_count": len(entities),
        }
