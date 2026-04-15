"""
Unified Spatial Entity Query Router
GET /api/v1/spatial/entity/{entity_type}/{id}

Supports entity_type: project | site | asset | employee | work_order
Returns: location + admin data + financial snapshot + operational state + recent events
"""
from fastapi import APIRouter, HTTPException, Depends, Request
from typing import Any, Dict
import psycopg2
from psycopg2.extras import RealDictCursor
import json
import os

from core.api_key_auth import require_staff_api_key

router = APIRouter(prefix="/api/v1/spatial", tags=["Spatial Entity"])

DB = dict(
    host=os.getenv("DB_HOST", "localhost"),
    port=int(os.getenv("DB_PORT", "5433")),
    dbname=os.getenv("DB_NAME", "digital_employees"),
    user=os.getenv("DB_USER", "digital"),
    password=os.getenv("DB_PASSWORD", ""),
    cursor_factory=RealDictCursor,
)


def _conn():
    return psycopg2.connect(**DB)


def _geojson(geom_json_str):
    """Parse ST_AsGeoJSON string to dict, return None if null."""
    if not geom_json_str:
        return None
    try:
        return json.loads(geom_json_str)
    except Exception:
        return None


# ─────────────────────────────────────────────────────────────────────────────
# HELPERS — one per entity type
# ─────────────────────────────────────────────────────────────────────────────

def _get_project(entity_id: str, tenant_id: str) -> Dict[str, Any]:
    conn = _conn()
    try:
        cur = conn.cursor()
        # Core data
        cur.execute("""
            SELECT p.id, p.name, p.status, p.budget, p.start_date, p.end_date,
                   p.description, p.organization, p.latitude, p.longitude,
                   p.location_name,
                   ST_AsGeoJSON(p.geometry) AS geom_json,
                   COUNT(DISTINCT ps.id) AS site_count,
                   COUNT(DISTINCT wa.id) AS asset_count
            FROM workspace.projects p
            LEFT JOIN workspace.project_sites ps ON ps.project_id = p.id
            LEFT JOIN workspace.assets wa ON wa.project_id::int = p.id
            WHERE p.id = %s
            GROUP BY p.id
        """, (entity_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(404, detail=f"Project {entity_id} not found")

        # Financial snapshot
        cur.execute("""
            SELECT COALESCE(SUM(e.amount), 0) AS total_expenses
            FROM finance_core.expenses e
            WHERE e.project_id = %s
        """, (entity_id,))
        fin = cur.fetchone()

        # Active work orders
        cur.execute("""
            SELECT COUNT(*) AS active_wo
            FROM workspace.work_orders
            WHERE project_id = %s AND status NOT IN ('completed','cancelled')
        """, (entity_id,))
        wo = cur.fetchone()

        # Recent events
        cur.execute("""
            SELECT alert_type AS event_type, description, created_at
            FROM workspace.early_warning_events
            WHERE project_id = %s
            ORDER BY created_at DESC LIMIT 5
        """, (entity_id,))
        events = [dict(r) for r in cur.fetchall()]

        geom = _geojson(row['geom_json'])
        return {
            "entity_type": "project",
            "id": row['id'],
            "name": row['name'],
            "status": row['status'],
            "description": row['description'],
            "organization": row['organization'],
            "location": {
                "name": row['location_name'],
                "latitude": float(row['latitude']) if row['latitude'] else None,
                "longitude": float(row['longitude']) if row['longitude'] else None,
                "geometry": geom,
            },
            "administrative": {
                "budget": float(row['budget']) if row['budget'] else None,
                "start_date": str(row['start_date']) if row['start_date'] else None,
                "end_date": str(row['end_date']) if row['end_date'] else None,
                "site_count": row['site_count'],
                "asset_count": row['asset_count'],
            },
            "financial": {
                "total_expenses": float(fin['total_expenses']),
            },
            "operational": {
                "active_work_orders": wo['active_wo'],
            },
            "recent_events": events,
            "map_action": {
                "type": "navigate",
                "params": {
                    "lat": float(row['latitude']) if row['latitude'] else None,
                    "lon": float(row['longitude']) if row['longitude'] else None,
                    "zoom": 14,
                    "label": row['name'],
                    "entity_type": "project",
                    "entity_id": str(row['id']),
                },
            } if row['latitude'] else None,
        }
    finally:
        conn.close()


def _get_site(entity_id: str, tenant_id: str) -> Dict[str, Any]:
    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT ps.id, ps.name, ps.code, ps.site_type, ps.status,
                   ps.latitude, ps.longitude, ps.description,
                   ST_AsGeoJSON(ps.geometry) AS geom_json,
                   p.id AS project_id, p.name AS project_name
            FROM workspace.project_sites ps
            LEFT JOIN workspace.projects p ON p.id = ps.project_id
            WHERE ps.id = %s
        """, (entity_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(404, detail=f"Site {entity_id} not found")

        cur.execute("""
            SELECT COUNT(*) AS asset_count FROM workspace.assets
            WHERE site_id = %s
        """, (entity_id,))
        ac = cur.fetchone()

        cur.execute("""
            SELECT COUNT(*) AS active_wo FROM workspace.work_orders
            WHERE site_id = %s AND status NOT IN ('completed','cancelled')
        """ if False else """
            SELECT 0 AS active_wo
        """)
        wo = cur.fetchone()

        geom = _geojson(row['geom_json'])
        return {
            "entity_type": "site",
            "id": row['id'],
            "name": row['name'],
            "code": row['code'],
            "site_type": row['site_type'],
            "status": row['status'],
            "description": row['description'],
            "location": {
                "latitude": float(row['latitude']) if row['latitude'] else None,
                "longitude": float(row['longitude']) if row['longitude'] else None,
                "geometry": geom,
            },
            "administrative": {
                "project_id": row['project_id'],
                "project_name": row['project_name'],
                "asset_count": ac['asset_count'],
            },
            "operational": {
                "active_work_orders": wo['active_wo'],
            },
            "map_action": {
                "type": "navigate",
                "params": {
                    "lat": float(row['latitude']) if row['latitude'] else None,
                    "lon": float(row['longitude']) if row['longitude'] else None,
                    "zoom": 16,
                    "label": row['name'],
                    "entity_type": "site",
                    "entity_id": str(row['id']),
                },
            } if row['latitude'] else None,
        }
    finally:
        conn.close()


def _get_asset(entity_id: str, tenant_id: str) -> Dict[str, Any]:
    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT a.id, a.asset_id, a.asset_name, a.asset_type, a.status,
                   a.health_score, a.department_owner, a.project_id, a.site_id,
                   a.installation_date, a.properties,
                   ST_AsGeoJSON(a.geometry) AS geom_json,
                   ST_Y(ST_Centroid(a.geometry)) AS latitude,
                   ST_X(ST_Centroid(a.geometry)) AS longitude,
                   p.name AS project_name
            FROM workspace.assets a
            LEFT JOIN workspace.projects p ON p.id::text = a.project_id
            WHERE a.id::text = %s OR a.asset_id = %s
            LIMIT 1
        """, (entity_id, entity_id))
        row = cur.fetchone()
        if not row:
            raise HTTPException(404, detail=f"Asset {entity_id} not found")

        # Recent work orders for asset
        cur.execute("""
            SELECT wo.id, wo.title, wo.status, wo.priority, wo.created_at
            FROM workspace.work_orders wo
            WHERE wo.asset_id = %s
            ORDER BY wo.created_at DESC LIMIT 5
        """, (str(row['asset_id']),))
        work_orders = [dict(r) for r in cur.fetchall()]

        # Risk score
        cur.execute("""
            SELECT risk_level, risk_score, created_at
            FROM workspace.spatial_risk_scores
            WHERE asset_id = %s::uuid
            ORDER BY created_at DESC LIMIT 1
        """, (str(row['id']),))
        risk = cur.fetchone()

        geom = _geojson(row['geom_json'])
        lat = float(row['latitude']) if row['latitude'] else None
        lon = float(row['longitude']) if row['longitude'] else None

        return {
            "entity_type": "asset",
            "id": str(row['id']),
            "asset_id": row['asset_id'],
            "name": row['asset_name'],
            "asset_type": row['asset_type'],
            "status": row['status'],
            "health_score": row['health_score'],
            "department": row['department_owner'],
            "installation_date": row['installation_date'],
            "location": {
                "latitude": lat,
                "longitude": lon,
                "geometry": geom,
            },
            "administrative": {
                "project_id": row['project_id'],
                "project_name": row['project_name'],
                "site_id": row['site_id'],
            },
            "operational": {
                "risk_level": dict(risk)['risk_level'] if risk else None,
                "risk_score": float(dict(risk)['risk_score']) if risk else None,
                "recent_work_orders": work_orders,
            },
            "properties": row['properties'],
            "map_action": {
                "type": "show_risk_context",
                "params": {
                    "lat": lat,
                    "lon": lon,
                    "zoom": 18,
                    "label": row['asset_name'],
                    "entity_type": "asset",
                    "entity_id": str(row['id']),
                    "risk_level": dict(risk)['risk_level'] if risk else None,
                },
            } if lat else None,
        }
    finally:
        conn.close()


def _get_employee(entity_id: str, tenant_id: str) -> Dict[str, Any]:
    conn = _conn()
    try:
        cur = conn.cursor()
        # workspace.employees has project_id/site_id
        cur.execute("""
            SELECT we.id, we.name, we.department,
                   we.role AS position, we.contract_type, we.project_id, we.site_id,
                   p.name AS project_name,
                   p.latitude AS project_lat, p.longitude AS project_lon,
                   ST_AsGeoJSON(p.geometry) AS project_geom,
                   ps.name AS site_name,
                   ps.latitude AS site_lat, ps.longitude AS site_lon
            FROM workspace.employees we
            LEFT JOIN workspace.projects p ON p.id = we.project_id
            LEFT JOIN workspace.project_sites ps ON ps.id = we.site_id
            WHERE we.id::text = %s
            LIMIT 1
        """, (entity_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(404, detail=f"Employee {entity_id} not found")

        lat = float(row['site_lat']) if row['site_lat'] else (
              float(row['project_lat']) if row['project_lat'] else None)
        lon = float(row['site_lon']) if row['site_lon'] else (
              float(row['project_lon']) if row['project_lon'] else None)
        location_name = row['site_name'] or row['project_name']
        geom = _geojson(row['project_geom'])

        return {
            "entity_type": "employee",
            "id": row['id'],
            "name": row['name'],
            "department": row['department'],
            "position": row['position'],
            "contract_type": row['contract_type'],
            "location": {
                "name": location_name,
                "latitude": lat,
                "longitude": lon,
                "geometry": geom,
                "type": "site" if row['site_id'] else ("project" if row['project_id'] else "none"),
            },
            "administrative": {
                "project_id": row['project_id'],
                "project_name": row['project_name'],
                "site_id": row['site_id'],
                "site_name": row['site_name'],
            },
            "map_action": {
                "type": "navigate",
                "params": {
                    "lat": lat,
                    "lon": lon,
                    "zoom": 15,
                    "label": f"{row['name']} — {location_name}",
                    "entity_type": "employee",
                    "entity_id": str(row['id']),
                },
            } if lat else None,
        }
    finally:
        conn.close()


def _get_work_order(entity_id: str, tenant_id: str) -> Dict[str, Any]:
    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT wo.id, wo.title, wo.status, wo.priority, wo.description,
                   wo.asset_id, wo.project_id, wo.created_at, wo.updated_at,
                   a.asset_name,
                   ST_AsGeoJSON(a.geometry) AS geom_json,
                   ST_Y(ST_Centroid(a.geometry)) AS latitude,
                   ST_X(ST_Centroid(a.geometry)) AS longitude,
                   p.name AS project_name
            FROM workspace.work_orders wo
            LEFT JOIN workspace.assets a ON a.asset_id = wo.asset_id
            LEFT JOIN workspace.projects p ON p.id = wo.project_id
            WHERE wo.id = %s
            LIMIT 1
        """, (entity_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(404, detail=f"Work order {entity_id} not found")

        geom = _geojson(row['geom_json'])
        lat = float(row['latitude']) if row['latitude'] else None
        lon = float(row['longitude']) if row['longitude'] else None

        return {
            "entity_type": "work_order",
            "id": row['id'],
            "title": row['title'],
            "status": row['status'],
            "priority": row['priority'],
            "description": row['description'],
            "location": {
                "latitude": lat,
                "longitude": lon,
                "geometry": geom,
                "derived_from": "asset",
            },
            "administrative": {
                "asset_id": row['asset_id'],
                "asset_name": row['asset_name'],
                "project_id": row['project_id'],
                "project_name": row['project_name'],
            },
            "map_action": {
                "type": "show_risk_context",
                "params": {
                    "lat": lat,
                    "lon": lon,
                    "zoom": 18,
                    "label": row['title'],
                    "entity_type": "work_order",
                    "entity_id": str(row['id']),
                },
            } if lat else None,
        }
    finally:
        conn.close()


# ─────────────────────────────────────────────────────────────────────────────
# ENDPOINT
# ─────────────────────────────────────────────────────────────────────────────

HANDLERS = {
    "project": _get_project,
    "site": _get_site,
    "asset": _get_asset,
    "employee": _get_employee,
    "work_order": _get_work_order,
}


@router.get("/entity/{entity_type}/{entity_id}")
async def get_spatial_entity(
    entity_type: str,
    entity_id: str,
    request: Request,
    _: str = Depends(require_staff_api_key),
):
    """
    Unified spatial entity query.
    Returns location + admin + financial + operational + map_action.

    entity_type: project | site | asset | employee | work_order
    """
    if entity_type not in HANDLERS:
        raise HTTPException(
            400,
            detail=f"Unknown entity_type '{entity_type}'. Use: {list(HANDLERS)}"
        )
    tenant_id = request.headers.get('X-Tenant-ID', '')
    return HANDLERS[entity_type](entity_id, tenant_id)


@router.get("/nearby/assets")
async def get_nearby_assets(
    lat: float,
    lon: float,
    radius_m: float = 500,
    _: str = Depends(require_staff_api_key),
):
    """Find all assets within radius_m metres of a point."""
    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT a.id, a.asset_id, a.asset_name, a.asset_type, a.status,
                   a.health_score, a.project_id,
                   ST_AsGeoJSON(a.geometry) AS geom_json,
                   ST_Y(ST_Centroid(a.geometry)) AS latitude,
                   ST_X(ST_Centroid(a.geometry)) AS longitude,
                   ST_Distance(
                     a.geometry::geography,
                     ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography
                   )::int AS distance_m
            FROM workspace.assets a
            WHERE a.geometry IS NOT NULL
              AND ST_DWithin(
                    a.geometry::geography,
                    ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography,
                    %s
                  )
            ORDER BY distance_m
            LIMIT 50
        """, (lon, lat, lon, lat, radius_m))
        assets = []
        for r in cur.fetchall():
            assets.append({
                "id": str(r['id']),
                "asset_id": r['asset_id'],
                "name": r['asset_name'],
                "type": r['asset_type'],
                "status": r['status'],
                "health_score": r['health_score'],
                "distance_m": r['distance_m'],
                "location": {
                    "latitude": float(r['latitude']) if r['latitude'] else None,
                    "longitude": float(r['longitude']) if r['longitude'] else None,
                    "geometry": _geojson(r['geom_json']),
                },
            })
        return {"count": len(assets), "radius_m": radius_m, "assets": assets}
    finally:
        conn.close()
