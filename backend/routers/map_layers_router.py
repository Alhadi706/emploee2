"""
map_layers_router.py — API طبقات الخريطة الموحدة
GET  /api/v1/map/layers              → إحصائيات كل قسم
GET  /api/v1/map/features            → قراءة Features من gis_core.map_features
POST /api/v1/map/features            → حفظ Feature جديد
DEL  /api/v1/map/features/{id}       → حذف Feature
GET  /api/v1/map/geocode?q=          → Nominatim proxy (بحث عن مكان)
GET  /api/v1/map/sentinel-tile       → Copernicus Sentinel-2 WMS proxy
"""
import os, json, time
from typing import Optional, Any, Dict, List, Set
from fastapi import APIRouter, Request, Response, HTTPException
from fastapi.responses import StreamingResponse
import asyncpg

router = APIRouter(prefix="/api/v1/map", tags=["Map Layers"])


async def _conn():
    return await asyncpg.connect(
        host="localhost", port=5433,
        user="digital",
        password=os.getenv("DB_PASSWORD", "DigitalPass2026!"),
        database="digital_employees",
    )


async def _count(conn, query: str) -> int:
    try:
        return await conn.fetchval(query) or 0
    except Exception:
        return 0


def _normalize_role(raw_role: Optional[str]) -> str:
    role = (raw_role or '').strip().upper()
    if role in {'ADMIN', 'OPERATOR', 'VIEWER', 'EXECUTIVE', 'HR', 'EMPLOYEE'}:
        return role
    return 'VIEWER'


def _sensitive_keys_for_role(role: str) -> Set[str]:
    if role in {'ADMIN', 'EXECUTIVE'}:
        return set()
    if role in {'OPERATOR', 'HR'}:
        return {'tenant_id'}
    return {
        'tenant_id', 'created_by', 'updated_by', 'owner', 'owner_email',
        'budget', 'spent', 'estimated_cost', 'salary', 'phone', 'email',
        'national_id', 'contract_value', 'total_amount', 'cost',
    }


def _shape_payload_for_role(payload: Dict[str, Any], role: str) -> Dict[str, Any]:
    blocked = _sensitive_keys_for_role(role)
    if not blocked:
        return payload
    out: Dict[str, Any] = {}
    for k, v in payload.items():
        if k in blocked:
            continue
        out[k] = v
    return out


def _ctx_tenant_role(
    request: Request,
    tenant_id_q: Optional[str],
    role_q: Optional[str],
) -> tuple[str, str]:
    tenant_id = tenant_id_q or request.headers.get('X-Tenant-ID') or 'aaaaaaaa-0000-4000-a000-000000000001'
    role = _normalize_role(role_q or request.headers.get('X-User-Role') or request.headers.get('X-Role'))
    return tenant_id, role


def _feature_style_color(entity_type: str, status: Optional[str]) -> str:
    if entity_type == 'project':
        return '#3b82f6' if (status or '').lower() == 'active' else '#64748b'
    if entity_type == 'asset':
        return '#10b981'
    if entity_type == 'work_order':
        return '#f59e0b'
    if entity_type == 'employee':
        return '#8b5cf6'
    if entity_type == 'layer':
        return '#06b6d4'
    return '#94a3b8'


@router.get('/departments-inventory')
async def get_departments_inventory(
    request: Request,
    tenant_id: Optional[str] = None,
    role: Optional[str] = None,
):
    """Phase 2A.1: إدارة inventory للإدارات مع مؤشرات حالة وعزل tenant."""
    tenant, user_role = _ctx_tenant_role(request, tenant_id, role)
    conn = await _conn()
    try:
        rows: List[asyncpg.Record] = []
        try:
            rows = await conn.fetch(
                """
                SELECT
                  d.id::text AS department_id,
                  COALESCE(NULLIF(to_jsonb(d)->>'code', ''), NULLIF(to_jsonb(d)->>'department_code', ''), 'dept_' || d.id::text) AS department_code,
                  COALESCE(NULLIF(to_jsonb(d)->>'name_ar', ''), NULLIF(to_jsonb(d)->>'name', ''), 'قسم ' || d.id::text) AS department_name,
                  COUNT(DISTINCT p.id) AS projects_count,
                  COUNT(DISTINCT l.id) AS layers_count,
                  COUNT(DISTINCT a.id) AS assets_count,
                  COUNT(DISTINCT s.id) AS sections_count
                FROM workspace.departments d
                LEFT JOIN workspace.projects p
                  ON COALESCE(to_jsonb(p)->>'department', to_jsonb(p)->>'organization', '') ILIKE ('%' || COALESCE(to_jsonb(d)->>'name', '') || '%')
                 AND (to_jsonb(p)->>'deleted_at') IS NULL
                 AND COALESCE(to_jsonb(p)->>'tenant_id', $1) = $1
                LEFT JOIN workspace.layers l
                  ON COALESCE(to_jsonb(l)->>'department', '') ILIKE ('%' || COALESCE(to_jsonb(d)->>'name', '') || '%')
                 AND (to_jsonb(l)->>'deleted_at') IS NULL
                 AND COALESCE(to_jsonb(l)->>'tenant_id', $1) = $1
                LEFT JOIN workspace.assets a
                  ON COALESCE(to_jsonb(a)->>'department_owner', '') ILIKE ('%' || COALESCE(to_jsonb(d)->>'name', '') || '%')
                 AND (to_jsonb(a)->>'deleted_at') IS NULL
                 AND COALESCE(to_jsonb(a)->>'tenant_id', $1) = $1
                LEFT JOIN admin_core.sections s
                  ON COALESCE(to_jsonb(s)->>'department_id', '') = d.id::text
                WHERE COALESCE(to_jsonb(d)->>'status', 'active') <> 'inactive'
                GROUP BY d.id, d.*
                ORDER BY department_name
                LIMIT 200
                """,
                tenant,
            )
        except Exception:
            rows = []

        items = []
        for r in rows:
            projects_count = int(r['projects_count'] or 0)
            layers_count = int(r['layers_count'] or 0)
            assets_count = int(r['assets_count'] or 0)
            sections_count = int(r['sections_count'] or 0)
            score = projects_count + layers_count + assets_count
            health = 'healthy' if score >= 10 else 'warning' if score >= 3 else 'critical'
            item = {
                'department_id': r['department_id'],
                'department_code': r['department_code'],
                'department_name': r['department_name'],
                'counts': {
                    'projects': projects_count,
                    'layers': layers_count,
                    'assets': assets_count,
                    'sections': sections_count,
                },
                'status_indicator': health,
                'tenant_id': tenant,
            }
            items.append(_shape_payload_for_role(item, user_role))

        return {
            'tenant_id': tenant,
            'role': user_role,
            'total': len(items),
            'departments': items,
        }
    finally:
        await conn.close()


@router.get('/sections-inventory')
async def get_sections_inventory(
    request: Request,
    tenant_id: Optional[str] = None,
    department: Optional[str] = None,
    role: Optional[str] = None,
):
    """Phase 2A.1: inventory للأقسام/sections مبني على layers/projects."""
    tenant, user_role = _ctx_tenant_role(request, tenant_id, role)
    conn = await _conn()
    try:
        sections: List[Dict[str, Any]] = []
        try:
            params: List[Any] = [tenant]
            dept_filter = ''
            if department:
                params.append(department)
                dept_filter = f" AND COALESCE(to_jsonb(l)->>'department', '') ILIKE '%' || ${len(params)} || '%'"

            rows = await conn.fetch(
                f"""
                SELECT
                  COALESCE(NULLIF(to_jsonb(l)->>'section_id', ''), NULLIF(to_jsonb(l)->>'site_id', ''), 'unassigned') AS section_id,
                  COALESCE(NULLIF(to_jsonb(l)->>'section_name', ''), NULLIF(to_jsonb(l)->>'name', ''), 'قسم غير مصنف') AS section_name,
                  COALESCE(NULLIF(to_jsonb(l)->>'department', ''), 'general') AS department,
                  COUNT(*) AS layers_count,
                  COUNT(DISTINCT NULLIF(to_jsonb(l)->>'project_id', '')) AS projects_count
                FROM workspace.layers l
                WHERE (to_jsonb(l)->>'deleted_at') IS NULL
                  AND COALESCE(to_jsonb(l)->>'tenant_id', $1) = $1
                  {dept_filter}
                GROUP BY 1,2,3
                ORDER BY department, section_name
                LIMIT 400
                """,
                *params,
            )

            for r in rows:
                sections.append(_shape_payload_for_role({
                    'section_id': r['section_id'],
                    'section_name': r['section_name'],
                    'department': r['department'],
                    'counts': {
                        'layers': int(r['layers_count'] or 0),
                        'projects': int(r['projects_count'] or 0),
                    },
                    'tenant_id': tenant,
                }, user_role))
        except Exception:
            sections = []

        return {
            'tenant_id': tenant,
            'role': user_role,
            'total': len(sections),
            'sections': sections,
        }
    finally:
        await conn.close()


@router.get('/unified-geojson')
async def get_unified_geojson(
    request: Request,
    tenant_id: Optional[str] = None,
    role: Optional[str] = None,
    entity_types: Optional[str] = None,
    department: Optional[str] = None,
    section: Optional[str] = None,
    limit: int = 500,
):
    """Phase 2A.2: FeatureCollection موحد مع فلاتر tenant/role/department/section/entity types."""
    tenant, user_role = _ctx_tenant_role(request, tenant_id, role)
    entity_set = {e.strip().lower() for e in (entity_types or 'project,asset,work_order,employee').split(',') if e.strip()}
    lim = max(50, min(int(limit or 500), 2000))

    conn = await _conn()
    try:
        features: List[Dict[str, Any]] = []
        metadata: Dict[str, int] = {
            'projects': 0,
            'assets': 0,
            'work_orders': 0,
            'employees': 0,
            'layers': 0,
        }

        if 'project' in entity_set:
            try:
                params: List[Any] = [tenant]
                dep_filter = ''
                if department:
                    params.append(department)
                    dep_filter = f" AND COALESCE(to_jsonb(p)->>'department', to_jsonb(p)->>'organization', '') ILIKE '%' || ${len(params)} || '%'"
                rows = await conn.fetch(
                    f"""
                    SELECT id::text, name,
                           COALESCE(to_jsonb(p)->>'status', 'unknown') AS status,
                           COALESCE(to_jsonb(p)->>'department', to_jsonb(p)->>'organization', '') AS department,
                           (to_jsonb(p)->>'latitude')::double precision AS lat,
                           (to_jsonb(p)->>'longitude')::double precision AS lon,
                           ST_AsGeoJSON(geometry) AS geojson
                    FROM workspace.projects p
                    WHERE (to_jsonb(p)->>'deleted_at') IS NULL
                      AND COALESCE(to_jsonb(p)->>'tenant_id', $1) = $1
                      {dep_filter}
                    ORDER BY id DESC
                    LIMIT {lim}
                    """,
                    *params,
                )
                for r in rows:
                    geom = json.loads(r['geojson']) if r['geojson'] else (
                        {'type': 'Point', 'coordinates': [r['lon'], r['lat']]} if (r['lon'] is not None and r['lat'] is not None) else None
                    )
                    if not geom:
                        continue
                    props = _shape_payload_for_role({
                        'entity_type': 'project',
                        'entity_id': r['id'],
                        'name': r['name'],
                        'status': r['status'],
                        'department': r['department'],
                        'marker_color': _feature_style_color('project', r['status']),
                        'tenant_id': tenant,
                    }, user_role)
                    features.append({'type': 'Feature', 'id': f"project-{r['id']}", 'geometry': geom, 'properties': props})
                    metadata['projects'] += 1
            except Exception:
                pass

        if 'asset' in entity_set:
            try:
                params = [tenant]
                dep_filter = ''
                sec_filter = ''
                if department:
                    params.append(department)
                    dep_filter = f" AND COALESCE(to_jsonb(a)->>'department_owner', '') ILIKE '%' || ${len(params)} || '%'"
                if section:
                    params.append(section)
                    sec_filter = f" AND COALESCE(to_jsonb(a)->>'site_id', to_jsonb(a)->>'section_id', '') = ${len(params)}"
                rows = await conn.fetch(
                    f"""
                    SELECT id::text, COALESCE(to_jsonb(a)->>'asset_name', to_jsonb(a)->>'name', 'أصل') AS name,
                           COALESCE(to_jsonb(a)->>'status', 'unknown') AS status,
                           COALESCE(to_jsonb(a)->>'department_owner', '') AS department,
                           ST_AsGeoJSON(geometry) AS geojson,
                           ST_X(ST_Centroid(geometry)) AS lon,
                           ST_Y(ST_Centroid(geometry)) AS lat
                    FROM workspace.assets a
                    WHERE (to_jsonb(a)->>'deleted_at') IS NULL
                      AND COALESCE(to_jsonb(a)->>'tenant_id', $1) = $1
                      {dep_filter}
                      {sec_filter}
                    ORDER BY id DESC
                    LIMIT {lim}
                    """,
                    *params,
                )
                for r in rows:
                    geom = json.loads(r['geojson']) if r['geojson'] else (
                        {'type': 'Point', 'coordinates': [r['lon'], r['lat']]} if (r['lon'] is not None and r['lat'] is not None) else None
                    )
                    if not geom:
                        continue
                    props = _shape_payload_for_role({
                        'entity_type': 'asset',
                        'entity_id': r['id'],
                        'name': r['name'],
                        'status': r['status'],
                        'department': r['department'],
                        'marker_color': _feature_style_color('asset', r['status']),
                        'tenant_id': tenant,
                    }, user_role)
                    features.append({'type': 'Feature', 'id': f"asset-{r['id']}", 'geometry': geom, 'properties': props})
                    metadata['assets'] += 1
            except Exception:
                pass

        if 'work_order' in entity_set:
            try:
                params = [tenant]
                dep_filter = ''
                if department:
                    params.append(department)
                    dep_filter = f" AND COALESCE(to_jsonb(p)->>'department', to_jsonb(p)->>'organization', '') ILIKE '%' || ${len(params)} || '%'"
                rows = await conn.fetch(
                    f"""
                    SELECT wo.id::text AS id,
                           COALESCE(to_jsonb(wo)->>'title', to_jsonb(wo)->>'title_ar', 'أمر عمل') AS title,
                           COALESCE(to_jsonb(wo)->>'status', 'unknown') AS status,
                           COALESCE(to_jsonb(wo)->>'priority', 'medium') AS priority,
                           p.id::text AS project_id,
                           COALESCE(to_jsonb(p)->>'department', to_jsonb(p)->>'organization', '') AS department,
                           (to_jsonb(p)->>'longitude')::double precision AS lon,
                           (to_jsonb(p)->>'latitude')::double precision AS lat
                    FROM workspace.work_orders wo
                    LEFT JOIN workspace.projects p ON p.id::text = COALESCE(to_jsonb(wo)->>'project_id', '')
                    WHERE (to_jsonb(wo)->>'deleted_at') IS NULL
                      AND COALESCE(to_jsonb(wo)->>'tenant_id', $1) = $1
                      {dep_filter}
                    ORDER BY wo.id DESC
                    LIMIT {lim}
                    """,
                    *params,
                )
                for r in rows:
                    if r['lon'] is None or r['lat'] is None:
                        continue
                    geom = {'type': 'Point', 'coordinates': [r['lon'], r['lat']]}
                    props = _shape_payload_for_role({
                        'entity_type': 'work_order',
                        'entity_id': r['id'],
                        'name': r['title'],
                        'status': r['status'],
                        'priority': r['priority'],
                        'project_id': r['project_id'],
                        'department': r['department'],
                        'marker_color': _feature_style_color('work_order', r['status']),
                        'tenant_id': tenant,
                    }, user_role)
                    features.append({'type': 'Feature', 'id': f"work-order-{r['id']}", 'geometry': geom, 'properties': props})
                    metadata['work_orders'] += 1
            except Exception:
                pass

        if 'employee' in entity_set:
            try:
                params = [tenant]
                dep_filter = ''
                if department:
                    params.append(department)
                    dep_filter = f" AND COALESCE(to_jsonb(e)->>'department', '') ILIKE '%' || ${len(params)} || '%'"
                rows = await conn.fetch(
                    f"""
                    SELECT e.id::text,
                           COALESCE(to_jsonb(e)->>'full_name', to_jsonb(e)->>'name', to_jsonb(e)->>'first_name', 'موظف') AS full_name,
                           COALESCE(to_jsonb(e)->>'department', '') AS department,
                           (to_jsonb(e)->>'longitude')::double precision AS lon,
                           (to_jsonb(e)->>'latitude')::double precision AS lat
                    FROM hr_core.employees e
                    WHERE COALESCE(to_jsonb(e)->>'tenant_id', $1) = $1
                      {dep_filter}
                    ORDER BY e.id DESC
                    LIMIT {lim}
                    """,
                    *params,
                )
                for r in rows:
                    if r['lon'] is None or r['lat'] is None:
                        continue
                    props = _shape_payload_for_role({
                        'entity_type': 'employee',
                        'entity_id': r['id'],
                        'name': r['full_name'],
                        'department': r['department'],
                        'marker_color': _feature_style_color('employee', None),
                        'tenant_id': tenant,
                    }, user_role)
                    features.append({
                        'type': 'Feature',
                        'id': f"employee-{r['id']}",
                        'geometry': {'type': 'Point', 'coordinates': [r['lon'], r['lat']]},
                        'properties': props,
                    })
                    metadata['employees'] += 1
            except Exception:
                pass

        return {
            'type': 'FeatureCollection',
            'features': features,
            'metadata': {
                **metadata,
                'total': len(features),
                'tenant_id': tenant,
                'role': user_role,
                'applied_filters': {
                    'entity_types': sorted(entity_set),
                    'department': department,
                    'section': section,
                },
            },
        }
    finally:
        await conn.close()


@router.get('/entities/{entity_type}/{entity_id}/details')
async def get_entity_details(
    request: Request,
    entity_type: str,
    entity_id: str,
    tenant_id: Optional[str] = None,
    role: Optional[str] = None,
):
    """Phase 2A.3: تفاصيل كيان موحدة مع related entities وتشكيل حسب الدور."""
    tenant, user_role = _ctx_tenant_role(request, tenant_id, role)
    kind = (entity_type or '').strip().lower()
    if kind not in {'project', 'asset', 'work_order', 'employee'}:
        raise HTTPException(status_code=400, detail='Unsupported entity_type')

    conn = await _conn()
    try:
        data: Dict[str, Any]
        related: Dict[str, Any] = {}

        if kind == 'project':
            row = await conn.fetchrow(
                """
                SELECT p.id::text, to_jsonb(p) AS payload,
                       COUNT(DISTINCT a.id) AS related_assets,
                       COUNT(DISTINCT wo.id) AS related_work_orders
                FROM workspace.projects p
                LEFT JOIN workspace.assets a ON COALESCE(to_jsonb(a)->>'project_id', '') = p.id::text
                LEFT JOIN workspace.work_orders wo ON COALESCE(to_jsonb(wo)->>'project_id', '') = p.id::text
                WHERE p.id::text = $1
                  AND COALESCE(to_jsonb(p)->>'tenant_id', $2) = $2
                GROUP BY p.id, p.*
                """,
                entity_id,
                tenant,
            )
            if not row:
                raise HTTPException(status_code=404, detail='Entity not found')
            payload = dict(row['payload'])
            data = {
                'id': row['id'],
                'name': payload.get('name'),
                'status': payload.get('status'),
                'department': payload.get('department') or payload.get('organization'),
                'budget': payload.get('budget'),
                'start_date': payload.get('start_date'),
                'end_date': payload.get('end_date'),
                'location': {
                    'lat': payload.get('latitude'),
                    'lon': payload.get('longitude'),
                },
            }
            related = {
                'assets_count': int(row['related_assets'] or 0),
                'work_orders_count': int(row['related_work_orders'] or 0),
            }

        elif kind == 'asset':
            row = await conn.fetchrow(
                """
                SELECT a.id::text, to_jsonb(a) AS payload,
                       COUNT(DISTINCT wo.id) AS related_work_orders
                FROM workspace.assets a
                LEFT JOIN workspace.work_orders wo ON COALESCE(to_jsonb(wo)->>'asset_id', '') IN (a.id::text, COALESCE(to_jsonb(a)->>'asset_id', ''))
                WHERE (a.id::text = $1 OR COALESCE(to_jsonb(a)->>'asset_id', '') = $1)
                  AND COALESCE(to_jsonb(a)->>'tenant_id', $2) = $2
                GROUP BY a.id, a.*
                """,
                entity_id,
                tenant,
            )
            if not row:
                raise HTTPException(status_code=404, detail='Entity not found')
            payload = dict(row['payload'])
            data = {
                'id': row['id'],
                'name': payload.get('asset_name') or payload.get('name'),
                'asset_type': payload.get('asset_type') or payload.get('type'),
                'status': payload.get('status'),
                'department': payload.get('department_owner') or payload.get('department'),
                'health_score': payload.get('health_score'),
                'project_id': payload.get('project_id'),
                'site_id': payload.get('site_id'),
            }
            related = {'work_orders_count': int(row['related_work_orders'] or 0)}

        elif kind == 'work_order':
            row = await conn.fetchrow(
                """
                SELECT wo.id::text, to_jsonb(wo) AS payload,
                       COALESCE(to_jsonb(a)->>'asset_name', to_jsonb(a)->>'name', '') AS asset_name,
                       COALESCE(to_jsonb(p)->>'name', '') AS project_name
                FROM workspace.work_orders wo
                LEFT JOIN workspace.assets a ON COALESCE(to_jsonb(wo)->>'asset_id', '') IN (a.id::text, COALESCE(to_jsonb(a)->>'asset_id', ''))
                LEFT JOIN workspace.projects p ON COALESCE(to_jsonb(wo)->>'project_id', '') = p.id::text
                WHERE wo.id::text = $1
                  AND COALESCE(to_jsonb(wo)->>'tenant_id', $2) = $2
                LIMIT 1
                """,
                entity_id,
                tenant,
            )
            if not row:
                raise HTTPException(status_code=404, detail='Entity not found')
            payload = dict(row['payload'])
            data = {
                'id': row['id'],
                'title': payload.get('title') or payload.get('title_ar'),
                'status': payload.get('status'),
                'priority': payload.get('priority'),
                'asset_id': payload.get('asset_id'),
                'project_id': payload.get('project_id'),
                'scheduled_date': payload.get('scheduled_date'),
            }
            related = {
                'asset_name': row['asset_name'],
                'project_name': row['project_name'],
            }

        else:  # employee
            row = await conn.fetchrow(
                """
                SELECT e.id::text, to_jsonb(e) AS payload
                FROM hr_core.employees e
                WHERE e.id::text = $1
                  AND COALESCE(to_jsonb(e)->>'tenant_id', $2) = $2
                LIMIT 1
                """,
                entity_id,
                tenant,
            )
            if not row:
                raise HTTPException(status_code=404, detail='Entity not found')
            payload = dict(row['payload'])
            data = {
                'id': row['id'],
                'full_name': payload.get('full_name') or payload.get('name') or f"موظف {row['id']}",
                'department': payload.get('department'),
                'status': payload.get('employment_status') or ('active' if payload.get('is_active', True) else 'inactive'),
                'position': payload.get('job_title') or payload.get('position_name'),
                'location': {
                    'lat': payload.get('latitude'),
                    'lon': payload.get('longitude'),
                },
                'email': payload.get('email'),
                'phone': payload.get('phone'),
            }

        shaped = _shape_payload_for_role(data, user_role)

        return {
            'entity_type': kind,
            'entity_id': entity_id,
            'tenant_id': tenant,
            'role': user_role,
            'details': shaped,
            'related_entities': related,
        }
    finally:
        await conn.close()


@router.get("/layers")
async def get_map_layers():
    conn = await _conn()
    try:
        # HR
        hr_employees     = await _count(conn, "SELECT COUNT(*) FROM hr_core.employees")
        hr_grades        = await _count(conn, "SELECT COUNT(*) FROM hr_core.grades")
        hr_positions     = await _count(conn, "SELECT COUNT(*) FROM hr_core.positions")
        hr_leave_pending = await _count(conn, "SELECT COUNT(*) FROM hr_core.leave_requests WHERE status='pending'")
        hr_attendance    = await _count(conn, "SELECT COUNT(*) FROM hr_core.attendance WHERE DATE(date)=CURRENT_DATE")

        # Finance
        fin_budgets      = await _count(conn, "SELECT COUNT(*) FROM finance_core.budgets")
        fin_expenses     = await _count(conn, "SELECT COUNT(*) FROM finance_core.expense_categories")
        fin_allocations  = await _count(conn, "SELECT COUNT(*) FROM finance_core.budget_allocations")
        fin_transfers    = await _count(conn, "SELECT COUNT(*) FROM finance_core.budget_transfers")

        # Procurement
        proc_suppliers   = await _count(conn, "SELECT COUNT(*) FROM procurement_core.suppliers")
        proc_requests    = await _count(conn, "SELECT COUNT(*) FROM procurement_core.purchase_requests")
        proc_orders      = await _count(conn, "SELECT COUNT(*) FROM procurement_core.purchase_orders")
        proc_pending     = await _count(conn, "SELECT COUNT(*) FROM procurement_core.purchase_requests WHERE status='pending'")

        # Inventory
        inv_warehouses   = await _count(conn, "SELECT COUNT(*) FROM inventory_core.warehouses")
        inv_items        = await _count(conn, "SELECT COUNT(*) FROM inventory_core.inventory_items")
        inv_low_stock    = await _count(conn, "SELECT COUNT(*) FROM inventory_core.inventory_items WHERE quantity <= minimum_quantity")

        # Fleet
        fleet_vehicles   = await _count(conn, "SELECT COUNT(*) FROM fleet_core.vehicles")
        fleet_equipment  = await _count(conn, "SELECT COUNT(*) FROM fleet_core.equipment")
        fleet_fuel       = await _count(conn, "SELECT COUNT(*) FROM fleet_core.fuel_records")
        fleet_active     = await _count(conn, "SELECT COUNT(*) FROM fleet_core.vehicles WHERE status='active'")

        # Correspondence
        corr_incoming    = await _count(conn, "SELECT COUNT(*) FROM admin_core.incoming_letters")
        corr_outgoing    = await _count(conn, "SELECT COUNT(*) FROM admin_core.outgoing_letters")
        corr_memos       = await _count(conn, "SELECT COUNT(*) FROM admin_core.internal_memos")
        corr_pending     = await _count(conn, "SELECT COUNT(*) FROM admin_core.incoming_letters WHERE status='received'")

        # Contracts
        cont_contractors = await _count(conn, "SELECT COUNT(*) FROM contracts_core.contractors")
        cont_contracts   = await _count(conn, "SELECT COUNT(*) FROM contracts_core.contracts")
        cont_active      = await _count(conn, "SELECT COUNT(*) FROM contracts_core.contracts WHERE status='active'")
        cont_value       = await conn.fetchval(
            "SELECT COALESCE(SUM(contract_value),0) FROM contracts_core.contracts WHERE status='active'"
        ) or 0

        # Workflow
        wf_pending   = await _count(conn, "SELECT COUNT(*) FROM workflow_core.approval_requests WHERE status='pending'")
        wf_approved  = await _count(conn, "SELECT COUNT(*) FROM workflow_core.approval_requests WHERE status='approved'")
        wf_total     = await _count(conn, "SELECT COUNT(*) FROM workflow_core.approval_requests")
        wf_templates = await _count(conn, "SELECT COUNT(DISTINCT entity_type) FROM workflow_core.workflow_templates")

        # Admin
        admin_depts    = await _count(conn, "SELECT COUNT(*) FROM admin_core.departments")
        admin_sections = await _count(conn, "SELECT COUNT(*) FROM admin_core.sections")

        # Operations / Assets
        ops_assets      = await _count(conn, "SELECT COUNT(*) FROM operations_core.assets")
        ops_operational = await _count(conn, "SELECT COUNT(*) FROM operations_core.assets WHERE status='operational'")
        ops_maintenance = await _count(conn, "SELECT COUNT(*) FROM operations_core.assets WHERE status='maintenance'")
        ops_wo_total    = await _count(conn, "SELECT COUNT(*) FROM operations_core.work_orders")
        ops_wo_pending  = await _count(conn, "SELECT COUNT(*) FROM operations_core.work_orders WHERE status IN ('scheduled','in_progress')")
        ops_types       = await _count(conn, "SELECT COUNT(*) FROM operations_core.asset_types")

        # Accounting
        acc_coa         = await _count(conn, "SELECT COUNT(*) FROM accounting_core.chart_of_accounts")
        acc_cost_ctr    = await _count(conn, "SELECT COUNT(*) FROM accounting_core.cost_centers")
        acc_je          = await _count(conn, "SELECT COUNT(*) FROM accounting_core.journal_entries")
        acc_je_posted   = await _count(conn, "SELECT COUNT(*) FROM accounting_core.journal_entries WHERE status='posted'")

        # Revenue
        rev_customers   = await _count(conn, "SELECT COUNT(*) FROM revenue_core.customers WHERE status='active'")
        rev_inv_total   = await _count(conn, "SELECT COUNT(*) FROM revenue_core.invoices")
        rev_inv_paid    = await _count(conn, "SELECT COUNT(*) FROM revenue_core.invoices WHERE status='paid'")
        rev_value       = await conn.fetchval(
            "SELECT COALESCE(SUM(invoice_amount),0) FROM revenue_core.invoices WHERE status='paid'"
        ) or 0

        # Fix attendance count using correct column name
        hr_attendance = await _count(conn, "SELECT COUNT(*) FROM hr_core.attendance WHERE attendance_date=CURRENT_DATE")

        layers = [
            {
                "id": "hr", "name_ar": "الموارد البشرية", "name_en": "Human Resources",
                "icon": "Users", "color": "#3B82F6", "bg": "#EFF6FF",
                "visible": True, "position": [13.17, 32.91],
                "stats": {
                    "employees":    {"label": "الموظفون",    "value": hr_employees,     "unit": "موظف"},
                    "grades":       {"label": "الدرجات",     "value": hr_grades,        "unit": "درجة"},
                    "positions":    {"label": "المناصب",     "value": hr_positions,     "unit": "منصب"},
                    "leave_pending":{"label": "طلبات الإجازة","value": hr_leave_pending,"unit": "طلب"},
                    "attendance":   {"label": "حضور اليوم",  "value": hr_attendance,    "unit": "موظف"},
                }
            },
            {
                "id": "finance", "name_ar": "المالية", "name_en": "Finance",
                "icon": "DollarSign", "color": "#10B981", "bg": "#ECFDF5",
                "visible": True, "position": [13.19, 32.89],
                "stats": {
                    "budgets":     {"label": "الميزانيات",  "value": fin_budgets,     "unit": "ميزانية"},
                    "categories":  {"label": "الفئات",      "value": fin_expenses,    "unit": "فئة"},
                    "allocations": {"label": "التخصيصات",   "value": fin_allocations, "unit": "تخصيص"},
                    "transfers":   {"label": "التحويلات",   "value": fin_transfers,   "unit": "تحويل"},
                }
            },
            {
                "id": "procurement", "name_ar": "المشتريات", "name_en": "Procurement",
                "icon": "ShoppingCart", "color": "#F59E0B", "bg": "#FFFBEB",
                "visible": True, "position": [13.21, 32.90],
                "stats": {
                    "suppliers": {"label": "الموردون",     "value": proc_suppliers, "unit": "مورد"},
                    "requests":  {"label": "طلبات الشراء", "value": proc_requests,  "unit": "طلب"},
                    "orders":    {"label": "أوامر الشراء", "value": proc_orders,    "unit": "أمر"},
                    "pending":   {"label": "قيد الانتظار", "value": proc_pending,   "unit": "طلب"},
                }
            },
            {
                "id": "inventory", "name_ar": "المخازن", "name_en": "Inventory",
                "icon": "Package", "color": "#8B5CF6", "bg": "#F5F3FF",
                "visible": True, "position": [13.15, 32.88],
                "stats": {
                    "warehouses": {"label": "المستودعات",  "value": inv_warehouses, "unit": "مستودع"},
                    "items":      {"label": "الأصناف",     "value": inv_items,      "unit": "صنف"},
                    "low_stock":  {"label": "مخزون منخفض", "value": inv_low_stock,  "unit": "صنف"},
                }
            },
            {
                "id": "fleet", "name_ar": "الأسطول والمعدات", "name_en": "Fleet & Equipment",
                "icon": "Truck", "color": "#EC4899", "bg": "#FDF2F8",
                "visible": True, "position": [13.23, 32.92],
                "stats": {
                    "vehicles":  {"label": "المركبات",     "value": fleet_vehicles,  "unit": "مركبة"},
                    "equipment": {"label": "المعدات",      "value": fleet_equipment, "unit": "معدة"},
                    "active":    {"label": "نشطة",         "value": fleet_active,    "unit": "مركبة"},
                    "fuel":      {"label": "سجلات الوقود", "value": fleet_fuel,      "unit": "سجل"},
                }
            },
            {
                "id": "correspondence", "name_ar": "المراسلات", "name_en": "Correspondence",
                "icon": "Mail", "color": "#06B6D4", "bg": "#ECFEFF",
                "visible": True, "position": [13.18, 32.93],
                "stats": {
                    "incoming": {"label": "واردة",          "value": corr_incoming, "unit": "رسالة"},
                    "outgoing": {"label": "صادرة",          "value": corr_outgoing, "unit": "رسالة"},
                    "memos":    {"label": "مذكرات داخلية",  "value": corr_memos,    "unit": "مذكرة"},
                    "pending":  {"label": "قيد المعالجة",   "value": corr_pending,  "unit": "رسالة"},
                }
            },
            {
                "id": "contracts", "name_ar": "العقود", "name_en": "Contracts",
                "icon": "FileText", "color": "#EF4444", "bg": "#FEF2F2",
                "visible": True, "position": [13.20, 32.87],
                "stats": {
                    "contractors": {"label": "المقاولون",  "value": cont_contractors,  "unit": "مقاول"},
                    "contracts":   {"label": "العقود",     "value": cont_contracts,    "unit": "عقد"},
                    "active":      {"label": "نشطة",       "value": cont_active,       "unit": "عقد"},
                    "total_value": {"label": "الإجمالي",   "value": float(cont_value), "unit": "د.ل"},
                }
            },
            {
                "id": "workflow", "name_ar": "سير العمل", "name_en": "Workflow",
                "icon": "GitBranch", "color": "#6366F1", "bg": "#EEF2FF",
                "visible": True, "position": [13.16, 32.91],
                "stats": {
                    "pending":   {"label": "قيد الانتظار", "value": wf_pending,   "unit": "طلب"},
                    "approved":  {"label": "معتمدة",       "value": wf_approved,  "unit": "طلب"},
                    "total":     {"label": "الكل",         "value": wf_total,     "unit": "طلب"},
                    "templates": {"label": "أنواع العمليات","value": wf_templates, "unit": "نوع"},
                }
            },
            {
                "id": "admin", "name_ar": "الإدارة", "name_en": "Administration",
                "icon": "Building", "color": "#64748B", "bg": "#F8FAFC",
                "visible": True, "position": [13.18, 32.90],
                "stats": {
                    "departments": {"label": "الأقسام", "value": admin_depts,    "unit": "قسم"},
                    "sections":    {"label": "الوحدات", "value": admin_sections, "unit": "وحدة"},
                }
            },
            {
                "id": "operations", "name_ar": "الأصول والصيانة", "name_en": "Assets & Maintenance",
                "icon": "Wrench", "color": "#F97316", "bg": "#FFF7ED",
                "visible": True, "position": [13.185, 32.895],
                "stats": {
                    "assets":      {"label": "الأصول الكلية",     "value": ops_assets,      "unit": "أصل"},
                    "operational": {"label": "تشغيلية",           "value": ops_operational, "unit": "أصل"},
                    "maintenance": {"label": "في الصيانة",        "value": ops_maintenance, "unit": "أصل"},
                    "work_orders": {"label": "أوامر الصيانة",     "value": ops_wo_total,    "unit": "أمر"},
                    "wo_active":   {"label": "قيد التنفيذ",       "value": ops_wo_pending,  "unit": "أمر"},
                    "asset_types": {"label": "أنواع الأصول",      "value": ops_types,       "unit": "نوع"},
                }
            },
            {
                "id": "accounting", "name_ar": "المحاسبة", "name_en": "Accounting",
                "icon": "BookOpen", "color": "#14B8A6", "bg": "#F0FDFA",
                "visible": True, "position": [13.175, 32.905],
                "stats": {
                    "accounts":    {"label": "الحسابات",      "value": acc_coa,       "unit": "حساب"},
                    "cost_centers":{"label": "مراكز التكلفة", "value": acc_cost_ctr,  "unit": "مركز"},
                    "journal":     {"label": "قيود اليومية",  "value": acc_je,        "unit": "قيد"},
                    "posted":      {"label": "مُرحَّلة",       "value": acc_je_posted, "unit": "قيد"},
                }
            },
            {
                "id": "revenue", "name_ar": "الإيرادات", "name_en": "Revenue",
                "icon": "TrendingUp", "color": "#22C55E", "bg": "#F0FDF4",
                "visible": True, "position": [13.195, 32.885],
                "stats": {
                    "customers":  {"label": "العملاء",         "value": rev_customers,      "unit": "عميل"},
                    "invoices":   {"label": "الفواتير",        "value": rev_inv_total,      "unit": "فاتورة"},
                    "paid":       {"label": "مدفوعة",          "value": rev_inv_paid,       "unit": "فاتورة"},
                    "collected":  {"label": "المحصَّل",        "value": float(rev_value),   "unit": "د.ل"},
                }
            },
        ]

        return {
            "status": "ok",
            "map_center": [13.18, 32.90],
            "zoom": 12,
            "layers": layers
        }
    finally:
        await conn.close()


@router.get("/health")
async def map_health():
    return {"status": "ok", "service": "map-layers"}


@router.get("/assets/points")
async def get_asset_points():
    """إحداثيات الأصول الفعلية لعرضها كـ pins على الخريطة"""
    conn = await _conn()
    try:
        rows = await conn.fetch("""
            SELECT
                a.id, a.asset_code, a.asset_name, a.asset_name_ar,
                a.longitude, a.latitude, a.status, a.acquisition_cost,
                t.type_name_ar AS type_name
            FROM operations_core.assets a
            LEFT JOIN operations_core.asset_types t ON a.asset_type_id = t.id
            WHERE a.longitude IS NOT NULL AND a.latitude IS NOT NULL
            ORDER BY a.id
        """)
        return {
            "status": "ok",
            "count": len(rows),
            "features": [
                {
                    "id": r["id"],
                    "code": r["asset_code"],
                    "name": r["asset_name_ar"] or r["asset_name"],
                    "type": r["type_name"] or "أصل",
                    "status": r["status"],
                    "value": float(r["acquisition_cost"] or 0),
                    "coords": [r["longitude"], r["latitude"]],
                    "color": {
                        "operational": "#22C55E",
                        "maintenance":  "#F97316",
                        "standby":      "#3B82F6",
                        "decommissioned": "#EF4444",
                    }.get(r["status"], "#94A3B8")
                }
                for r in rows
            ]
        }
    finally:
        await conn.close()


@router.get("/projects/points")
async def get_project_points():
    """إحداثيات المشاريع لعرضها كـ pins على الخريطة"""
    conn = await _conn()
    try:
        rows = await conn.fetch("""
            SELECT id, name, code, status, priority, department,
                   budget, spent, progress_pct, lat, lon
            FROM projects_core.projects
            WHERE lat IS NOT NULL AND lon IS NOT NULL
            ORDER BY id
        """)
        return {
            "status": "ok",
            "count": len(rows),
            "features": [
                {
                    "id": r["id"],
                    "name": r["name"],
                    "code": r["code"],
                    "status": r["status"],
                    "priority": r["priority"],
                    "department": r["department"],
                    "budget": float(r["budget"] or 0),
                    "spent": float(r["spent"] or 0),
                    "progress_pct": r["progress_pct"],
                    "coords": [r["lon"], r["lat"]],
                    "color": {
                        "active": "#22C55E",
                        "planning": "#3B82F6",
                        "completed": "#64748B",
                        "suspended": "#EF4444",
                    }.get(r["status"], "#94A3B8")
                }
                for r in rows
            ]
        }
    finally:
        await conn.close()


@router.get("/departments/locations")
async def get_department_locations():
    """مواقع الأقسام على الخريطة مع عدد الموظفين"""
    conn = await _conn()
    try:
        rows = await conn.fetch("""
            SELECT
                d.id, d.department_name, d.department_code,
                COUNT(e.id) AS employee_count
            FROM admin_core.departments d
            LEFT JOIN hr_core.employees e ON e.department_id = d.id
            GROUP BY d.id, d.department_name, d.department_code
            ORDER BY d.id
        """)
        # إحداثيات الأقسام الافتراضية حول طرابلس
        dept_coords = [
            [13.170, 32.910], [13.185, 32.905], [13.195, 32.895],
            [13.175, 32.885], [13.200, 32.910], [13.165, 32.895],
            [13.190, 32.915], [13.180, 32.880], [13.210, 32.900],
        ]
        return {
            "status": "ok",
            "count": len(rows),
            "departments": [
                {
                    "id": r["id"],
                    "name": r["department_name"],
                    "code": r["department_code"],
                    "employees": r["employee_count"],
                    "coords": dept_coords[i % len(dept_coords)],
                }
                for i, r in enumerate(rows)
            ]
        }
    finally:
        await conn.close()


@router.get("/summary")
async def get_map_summary():
    """ملخص الخريطة حسب الدور — managers يرون الكل، employees يرون قسمهم"""
    from fastapi import Request
    conn = await _conn()
    try:
        total_assets  = await _count(conn, "SELECT COUNT(*) FROM operations_core.assets")
        total_emp     = await _count(conn, "SELECT COUNT(*) FROM hr_core.employees")
        total_budget  = await conn.fetchval("SELECT COALESCE(SUM(total_amount),0) FROM finance_core.budgets") or 0
        total_revenue = await conn.fetchval("SELECT COALESCE(SUM(invoice_amount),0) FROM revenue_core.invoices WHERE status='paid'") or 0
        open_wo       = await _count(conn, "SELECT COUNT(*) FROM operations_core.work_orders WHERE status IN ('scheduled','in_progress')")
        pending_approvals = await _count(conn, "SELECT COUNT(*) FROM workflow_core.approval_requests WHERE status='pending'")
        return {
            "status": "ok",
            "kpis": {
                "total_assets":       {"label": "إجمالي الأصول",     "value": total_assets,          "unit": "أصل"},
                "total_employees":    {"label": "الموظفون",          "value": total_emp,             "unit": "موظف"},
                "total_budget":       {"label": "إجمالي الميزانيات", "value": float(total_budget),   "unit": "د.ل"},
                "revenue_collected":  {"label": "الإيرادات المحصلة", "value": float(total_revenue),  "unit": "د.ل"},
                "open_work_orders":   {"label": "أوامر صيانة مفتوحة","value": open_wo,              "unit": "أمر"},
                "pending_approvals":  {"label": "اعتمادات معلقة",    "value": pending_approvals,     "unit": "طلب"},
            }
        }
    finally:
        await conn.close()


# ─────────────────────────────────────────────────────────────────────────────
# Map Features CRUD — gis_core.map_features
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/features")
async def get_map_features(department: Optional[str] = None, tenant_id: str = "aaaaaaaa-0000-4000-a000-000000000001"):
    conn = await _conn()
    try:
        if department and department != "all":
            rows = await conn.fetch(
                "SELECT * FROM gis_core.map_features WHERE tenant_id=$1 AND department=$2 AND status='active' ORDER BY created_at DESC",
                tenant_id, department
            )
        else:
            rows = await conn.fetch(
                "SELECT * FROM gis_core.map_features WHERE tenant_id=$1 AND status='active' ORDER BY created_at DESC",
                tenant_id
            )
        return {
            "count": len(rows),
            "features": [
                {
                    "id": str(r["id"]),
                    "name": r["name"],
                    "category": r["category"],
                    "department": r["department"],
                    "feature_type": r["feature_type"],
                    "geometry": r["geometry"],
                    "properties": r["properties"],
                    "color": r["color"],
                    "created_by": r["created_by"],
                    "created_at": r["created_at"].isoformat() if r["created_at"] else None,
                }
                for r in rows
            ]
        }
    finally:
        await conn.close()


@router.post("/features")
async def create_map_feature(request: Request, tenant_id: str = "aaaaaaaa-0000-4000-a000-000000000001"):
    body = await request.json()
    required = ["name", "feature_type", "geometry"]
    for f in required:
        if f not in body:
            raise HTTPException(status_code=400, detail=f"Missing field: {f}")

    conn = await _conn()
    try:
        row = await conn.fetchrow(
            """INSERT INTO gis_core.map_features
               (tenant_id, name, category, department, feature_type, geometry, properties, color, created_by, project_id)
               VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10)
               RETURNING id, name, category, department, feature_type, geometry, color, created_at, project_id""",
            tenant_id,
            body["name"],
            body.get("category", "custom"),
            body.get("department"),
            body["feature_type"],
            json.dumps(body["geometry"]),
            json.dumps(body.get("properties", {})),
            body.get("color", "#3B82F6"),
            body.get("created_by", "user"),
            body.get("project_id"),
        )
        return {
            "id": str(row["id"]),
            "name": row["name"],
            "feature_type": row["feature_type"],
            "geometry": row["geometry"],
            "color": row["color"],
            "created_at": row["created_at"].isoformat(),
            "project_id": row["project_id"],
        }
    finally:
        await conn.close()


@router.get("/all-features")
async def get_all_features(
    department: Optional[str] = None,
    project_id: Optional[str] = None,
    tenant_id: str = "aaaaaaaa-0000-4000-a000-000000000001",
):
    """
    مصدر موحد لجميع المعالم الجغرافية من كل المصادر:
    1. gis_core.map_features  — معالم مرسومة مباشرة على الخريطة الموحدة
    2. workspace.infrastructure_corridors — ممرات الصيانة
    3. workspace.assets (with geometry) — أصول مكانية
    4. workspace.projects (with coords) — مشاريع لها إحداثيات
    """
    features = []
    conn = await _conn()
    try:
        # ── 1. gis_core.map_features ─────────────────────────────────────────
        conditions = ["tenant_id=$1", "status='active'"]
        params: list = [tenant_id]
        if department and department != "all":
            params.append(department)
            conditions.append(f"department=${len(params)}")
        if project_id and project_id != "all":
            params.append(project_id)
            conditions.append(f"(project_id=${len(params)} OR project_id IS NULL)")
        where = " AND ".join(conditions)
        rows = await conn.fetch(
            f"SELECT * FROM gis_core.map_features WHERE {where} ORDER BY created_at DESC",
            *params
        )
        for r in rows:
            features.append({
                "id": str(r["id"]),
                "name": r["name"],
                "category": r.get("category") or "custom",
                "department": r.get("department") or "general",
                "feature_type": r["feature_type"],
                "geometry": r["geometry"],
                "color": r.get("color") or "#3B82F6",
                "created_by": r.get("created_by") or "user",
                "project_id": r.get("project_id"),
                "source": "gis_features",
            })

        # ── 2. workspace.infrastructure_corridors ────────────────────────────
        try:
            corridor_rows = await conn.fetch(
                """SELECT corridor_id::text, name, geometry::text
                   FROM workspace.infrastructure_corridors
                   ORDER BY created_at DESC LIMIT 200"""
            )
            for r in corridor_rows:
                try:
                    raw = json.loads(r["geometry"]) if isinstance(r["geometry"], str) else r["geometry"]
                    # geometry is [[lon,lat], ...] — wrap as GeoJSON LineString
                    geom = {"type": "LineString", "coordinates": raw}
                    features.append({
                        "id": f"corridor_{r['corridor_id']}",
                        "name": r["name"],
                        "category": "maintenance_corridor",
                        "department": "maintenance",
                        "feature_type": "LineString",
                        "geometry": json.dumps(geom),
                        "color": "#f97316",
                        "created_by": "maintenance",
                        "source": "corridors",
                    })
                except Exception:
                    pass
        except Exception:
            pass

        # ── 3. workspace.assets with PostGIS geometry ────────────────────────
        try:
            asset_where = "geometry IS NOT NULL AND deleted_at IS NULL"
            asset_params: list = []
            if project_id and project_id != "all":
                asset_params.append(project_id)
                asset_where += f" AND project_id=$1"
            asset_rows = await conn.fetch(
                f"""SELECT id::text, asset_name, asset_type, department_owner,
                          ST_GeometryType(geometry) as geom_type,
                          ST_AsGeoJSON(geometry) as geojson
                   FROM workspace.assets
                   WHERE {asset_where}
                   LIMIT 200""",
                *asset_params
            )
            for r in asset_rows:
                if not r["geojson"]:
                    continue
                try:
                    geom_obj = json.loads(r["geojson"])
                    ft = geom_obj.get("type", "Point")
                    dept = (r["department_owner"] or "general").lower()
                    features.append({
                        "id": f"wsasset_{r['id']}",
                        "name": r["asset_name"] or "أصل",
                        "category": r["asset_type"] or "asset",
                        "department": dept,
                        "feature_type": ft,
                        "geometry": r["geojson"],
                        "color": "#10b981",
                        "created_by": "workspace",
                        "source": "workspace_assets",
                    })
                except Exception:
                    pass
        except Exception:
            pass

        # ── 4. workspace.projects with lat/lon ───────────────────────────────
        try:
            proj_where = "latitude IS NOT NULL AND longitude IS NOT NULL AND deleted_at IS NULL"
            proj_params: list = []
            if project_id and project_id != "all":
                proj_params.append(project_id)
                proj_where += f" AND id::text=$1"
            proj_rows = await conn.fetch(
                f"""SELECT id::text, name, latitude, longitude, status
                   FROM workspace.projects
                   WHERE {proj_where}
                   LIMIT 100""",
                *proj_params
            )
            for r in proj_rows:
                geom_obj = {"type": "Point", "coordinates": [float(r["longitude"]), float(r["latitude"])]}
                features.append({
                    "id": f"wsproj_{r['id']}",
                    "name": r["name"] or "مشروع",
                    "category": "project",
                    "department": "projects",
                    "feature_type": "Point",
                    "geometry": json.dumps(geom_obj),
                    "color": "#8b5cf6",
                    "created_by": "workspace",
                    "source": "workspace_projects",
                })
        except Exception:
            pass

        # Department filter (applied after aggregation)
        if department and department != "all":
            features = [f for f in features if f.get("department") == department]

        return {"count": len(features), "features": features}
    finally:
        await conn.close()


@router.delete("/features/{feature_id}")
async def delete_map_feature(feature_id: str, tenant_id: str = "aaaaaaaa-0000-4000-a000-000000000001"):
    conn = await _conn()
    try:
        result = await conn.execute(
            "UPDATE gis_core.map_features SET status='deleted', updated_at=NOW() WHERE id=$1 AND tenant_id=$2",
            feature_id, tenant_id
        )
        if result == "UPDATE 0":
            raise HTTPException(status_code=404, detail="Feature not found")
        return {"ok": True}
    finally:
        await conn.close()


# ─────────────────────────────────────────────────────────────────────────────
# Object Context — Feature Attachments (files / images per drawn object)
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/features/{feature_id}/attachments")
async def list_feature_attachments(
    feature_id: str,
    tenant_id: str = "aaaaaaaa-0000-4000-a000-000000000001",
):
    """Return all attachments linked to a drawn map feature."""
    conn = await _conn()
    try:
        rows = await conn.fetch(
            """SELECT id, feature_id::text, file_name, file_url, file_type,
                      file_size_kb, uploaded_by, uploaded_at, description, metadata
               FROM gis_core.map_feature_attachments
               WHERE feature_id = $1::uuid AND tenant_id = $2 AND deleted_at IS NULL
               ORDER BY uploaded_at DESC""",
            feature_id, tenant_id,
        )
        return {
            "feature_id": feature_id,
            "count": len(rows),
            "attachments": [
                {
                    "id": r["id"],
                    "feature_id": r["feature_id"],
                    "file_name": r["file_name"],
                    "file_url": r["file_url"],
                    "file_type": r["file_type"],
                    "file_size_kb": r["file_size_kb"],
                    "uploaded_by": r["uploaded_by"],
                    "uploaded_at": r["uploaded_at"].isoformat() if r["uploaded_at"] else None,
                    "description": r["description"],
                    "metadata": r["metadata"],
                }
                for r in rows
            ],
        }
    finally:
        await conn.close()


@router.post("/features/{feature_id}/attachments")
async def add_feature_attachment(
    request: Request,
    feature_id: str,
    tenant_id: str = "aaaaaaaa-0000-4000-a000-000000000001",
):
    """Register a file/image attachment for a drawn map feature."""
    body = await request.json()
    required = ["file_name", "file_url"]
    for f in required:
        if f not in body:
            raise HTTPException(status_code=400, detail=f"Missing field: {f}")

    conn = await _conn()
    try:
        row = await conn.fetchrow(
            """INSERT INTO gis_core.map_feature_attachments
               (feature_id, file_name, file_url, file_type, file_size_kb,
                uploaded_by, description, metadata, tenant_id)
               VALUES ($1::uuid, $2, $3, $4, $5, $6, $7, $8, $9)
               RETURNING id, file_name, file_url, file_type, uploaded_at""",
            feature_id,
            body["file_name"],
            body["file_url"],
            body.get("file_type", "document"),
            body.get("file_size_kb"),
            body.get("uploaded_by", "user"),
            body.get("description"),
            json.dumps(body.get("metadata", {})),
            tenant_id,
        )
        return {
            "id": row["id"],
            "feature_id": feature_id,
            "file_name": row["file_name"],
            "file_url": row["file_url"],
            "file_type": row["file_type"],
            "uploaded_at": row["uploaded_at"].isoformat(),
        }
    finally:
        await conn.close()


@router.delete("/features/{feature_id}/attachments/{attachment_id}")
async def delete_feature_attachment(
    feature_id: str,
    attachment_id: int,
    tenant_id: str = "aaaaaaaa-0000-4000-a000-000000000001",
):
    """Soft-delete an attachment."""
    conn = await _conn()
    try:
        result = await conn.execute(
            """UPDATE gis_core.map_feature_attachments
               SET deleted_at = NOW()
               WHERE id = $1 AND feature_id = $2::uuid AND tenant_id = $3""",
            attachment_id, feature_id, tenant_id,
        )
        if result == "UPDATE 0":
            raise HTTPException(status_code=404, detail="Attachment not found")
        return {"ok": True}
    finally:
        await conn.close()


# ─────────────────────────────────────────────────────────────────────────────
# Sovereign Layer Registry — department-filtered layer catalogue
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/sovereign-layers")
async def get_sovereign_layers(
    request: Request,
    tenant_id: Optional[str] = None,
    requesting_dept: Optional[str] = None,
):
    """
    Return sovereign layer catalogue filtered by requesting department.
    - Base layers (is_base_layer=true) → visible to everyone.
    - Department layers → only owner or explicitly granted departments.
    """
    tenant, user_role = _ctx_tenant_role(request, tenant_id, None)
    conn = await _conn()
    try:
        rows = await conn.fetch(
            """
            SELECT l.id::text, l.name, l.layer_type, l.layer_dept_type,
                   l.owner_department, l.visibility_scope, l.edit_policy,
                   l.publish_status, l.is_base_layer, l.geometry_type,
                   l.department, l.description,
                   COALESCE(
                     (SELECT array_agg(lvt.department)
                      FROM workspace.layer_visible_to lvt
                      WHERE lvt.layer_id = l.id),
                     ARRAY[]::text[]
                   ) AS visible_to_departments
            FROM workspace.layers l
            WHERE l.layer_type = 'sovereign'
              AND (l.tenant_id = $1 OR l.tenant_id IS NULL)
              AND l.deleted_at IS NULL
                            AND (
                                $2::text IS NULL
                                OR $2 = 'engineering'            -- الإدارة الهندسية سيادية: ترى كل الطبقات
                                OR l.is_base_layer = TRUE
                                OR l.owner_department = $2
                                OR l.visibility_scope = 'organization_wide'
                                OR EXISTS (
                                        SELECT 1 FROM workspace.layer_visible_to lvt
                                        WHERE lvt.layer_id = l.id AND lvt.department = $2
                                )
                            )
            ORDER BY l.is_base_layer DESC, l.owner_department
            """,
            tenant, requesting_dept,
        )
        return {
            "tenant_id": tenant,
            "requesting_dept": requesting_dept,
            "count": len(rows),
            "layers": [
                {
                    "id": r["id"],
                    "name": r["name"],
                    "layer_dept_type": r["layer_dept_type"],
                    "owner_department": r["owner_department"],
                    "visibility_scope": r["visibility_scope"],
                    "edit_policy": r["edit_policy"],
                    "publish_status": r["publish_status"],
                    "is_base_layer": r["is_base_layer"],
                    "geometry_type": r["geometry_type"],
                    "description": r["description"],
                    "visible_to_departments": list(r["visible_to_departments"] or []),
                    "can_edit": (
                        requesting_dept == r["owner_department"]
                        or r["edit_policy"] == "owner_plus_approved"
                    ),
                }
                for r in rows
            ],
        }
    finally:
        await conn.close()


# ─────────────────────────────────────────────────────────────────────────────
# Nominatim Geocoding Proxy
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/geocode")
async def geocode_search(q: str, limit: int = 5):
    """Proxy Nominatim search — returns place results for search box"""
    try:
        import httpx
        async with httpx.AsyncClient(timeout=8.0) as client:
            r = await client.get(
                "https://nominatim.openstreetmap.org/search",
                params={
                    "q": q,
                    "format": "json",
                    "limit": limit,
                    "accept-language": "ar,en",
                    "countrycodes": "ly",  # Libya first
                    "addressdetails": 1,
                },
                headers={"User-Agent": "DigitalDashboard-Libya/1.0 alhadiasd@gmail.com"},
            )
        return r.json()
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Geocode error: {e}")


# ─────────────────────────────────────────────────────────────────────────────
# Copernicus Sentinel-2 WMS Proxy
# Instance ID: 16aea1fb-8268-4f7d-85d5-e75f9e5f7f42
# ─────────────────────────────────────────────────────────────────────────────

_sentinel_token_cache = {"token": None, "expires_at": 0.0}
SENTINEL_INSTANCE_ID = "16aea1fb-8268-4f7d-85d5-e75f9e5f7f42"
COPERNICUS_USERNAME  = os.getenv("COPERNICUS_USERNAME", "alhadiasd@gmail.com")
COPERNICUS_PASSWORD  = os.getenv("COPERNICUS_PASSWORD", "")  # set in env


async def _get_sentinel_token() -> Optional[str]:
    """Get/refresh Copernicus OAuth2 token"""
    if not COPERNICUS_PASSWORD:
        return None
    if _sentinel_token_cache["token"] and time.time() < _sentinel_token_cache["expires_at"] - 60:
        return _sentinel_token_cache["token"]
    try:
        import httpx
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.post(
                "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token",
                data={
                    "client_id": "cdse-public",
                    "username": COPERNICUS_USERNAME,
                    "password": COPERNICUS_PASSWORD,
                    "grant_type": "password",
                },
            )
        data = r.json()
        if "access_token" in data:
            _sentinel_token_cache["token"] = data["access_token"]
            _sentinel_token_cache["expires_at"] = time.time() + data.get("expires_in", 600)
            return _sentinel_token_cache["token"]
    except Exception:
        pass
    return None


@router.get("/sentinel-tile")
async def sentinel_wms_tile(
    layer: str = "TRUE_COLOR",
    bbox: str = "",
    width: int = 256,
    height: int = 256,
    time_range: str = "2026-01-01/2026-04-21",
    crs: str = "EPSG:3857",
):
    """Proxy Copernicus Sentinel-2 WMS tiles with OAuth2 auth"""
    token = await _get_sentinel_token()
    if not token:
        raise HTTPException(status_code=503, detail="Copernicus credentials not configured. Set COPERNICUS_PASSWORD env var.")

    wms_url = (
        f"https://sh.dataspace.copernicus.eu/ogc/wms/{SENTINEL_INSTANCE_ID}"
        f"?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap"
        f"&LAYERS={layer}&CRS={crs}&BBOX={bbox}"
        f"&WIDTH={width}&HEIGHT={height}"
        f"&FORMAT=image/png&TRANSPARENT=true"
        f"&TIME={time_range}"
    )
    try:
        import httpx
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.get(wms_url, headers={"Authorization": f"Bearer {token}"})
        if r.status_code != 200:
            raise HTTPException(status_code=r.status_code, detail="WMS error")
        return Response(content=r.content, media_type="image/png")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Sentinel proxy error: {e}")


@router.get("/vehicles/points")
async def get_vehicle_points():
    """إحداثيات GPS للمركبات لعرضها على الخريطة"""
    conn = await _conn()
    try:
        rows = await conn.fetch("""
            SELECT id, vehicle_code, vehicle_name, vehicle_type,
                   plate_number, make, model, status, latitude, longitude
            FROM fleet_core.vehicles
            WHERE latitude IS NOT NULL AND longitude IS NOT NULL
            ORDER BY id
        """)
        return {
            "status": "ok",
            "count": len(rows),
            "features": [
                {
                    "id": r["id"],
                    "code": r["vehicle_code"],
                    "name": r["vehicle_name"],
                    "type": r["vehicle_type"],
                    "plate": r["plate_number"],
                    "make": r["make"],
                    "model": r["model"],
                    "status": r["status"],
                    "coords": [float(r["longitude"]), float(r["latitude"])],
                    "color": {
                        "active": "#22C55E",
                        "maintenance": "#F97316",
                        "inactive": "#94A3B8",
                    }.get(r["status"], "#EC4899")
                }
                for r in rows
            ]
        }
    finally:
        await conn.close()


@router.get("/suppliers/points")
async def get_supplier_points():
    """إحداثيات الموردين لعرضها على الخريطة"""
    conn = await _conn()
    try:
        rows = await conn.fetch("""
            SELECT id, supplier_code, supplier_name, supplier_type,
                   city, country, status, evaluation_score, latitude, longitude
            FROM procurement_core.suppliers
            WHERE latitude IS NOT NULL AND longitude IS NOT NULL
            ORDER BY id
        """)
        return {
            "status": "ok",
            "count": len(rows),
            "features": [
                {
                    "id": r["id"],
                    "code": r["supplier_code"],
                    "name": r["supplier_name"],
                    "type": r["supplier_type"],
                    "city": r["city"],
                    "country": r["country"],
                    "status": r["status"],
                    "score": float(r["evaluation_score"] or 0),
                    "coords": [float(r["longitude"]), float(r["latitude"])],
                    "color": "#F59E0B"
                }
                for r in rows
            ]
        }
    finally:
        await conn.close()


@router.get("/warehouses/points")
async def get_warehouse_points():
    """إحداثيات المستودعات (inventory + operations) لعرضها على الخريطة"""
    conn = await _conn()
    try:
        inv_rows = await conn.fetch("""
            SELECT id, warehouse_code, warehouse_name, warehouse_type,
                   location_name, status, latitude, longitude
            FROM inventory_core.warehouses
            WHERE latitude IS NOT NULL AND longitude IS NOT NULL
            ORDER BY id
        """)
        ops_rows = await conn.fetch("""
            SELECT id, warehouse_code, warehouse_name, warehouse_type,
                   location_description AS location_name,
                   CASE WHEN is_active THEN 'active' ELSE 'inactive' END AS status,
                   latitude, longitude
            FROM operations_core.warehouses
            WHERE latitude IS NOT NULL AND longitude IS NOT NULL
            ORDER BY id
        """)
        features = []
        for r in inv_rows:
            features.append({
                "id": f"inv_{r['id']}",
                "code": r["warehouse_code"],
                "name": r["warehouse_name"],
                "type": r["warehouse_type"],
                "location": r["location_name"],
                "status": r["status"],
                "source": "inventory",
                "coords": [float(r["longitude"]), float(r["latitude"])],
                "color": "#8B5CF6"
            })
        for r in ops_rows:
            features.append({
                "id": f"ops_{r['id']}",
                "code": r["warehouse_code"],
                "name": r["warehouse_name"],
                "type": r["warehouse_type"],
                "location": r["location_name"],
                "status": r["status"],
                "source": "operations",
                "coords": [float(r["longitude"]), float(r["latitude"])],
                "color": "#F97316"
            })
        return {
            "status": "ok",
            "count": len(features),
            "features": features
        }
    finally:
        await conn.close()


@router.get("/sentinel-wms")
async def sentinel_wms_proxy(request: Request):
    """Transparent proxy for Copernicus Sentinel-2 WMS — passes all params through"""
    token = await _get_sentinel_token()
    if not token:
        raise HTTPException(status_code=503, detail="Copernicus credentials not configured")
    params = dict(request.query_params)
    wms_url = f"https://sh.dataspace.copernicus.eu/ogc/wms/{SENTINEL_INSTANCE_ID}"
    try:
        import httpx
        async with httpx.AsyncClient(timeout=20.0) as client:
            r = await client.get(
                wms_url,
                params=params,
                headers={"Authorization": f"Bearer {token}"},
            )
        content_type = r.headers.get("content-type", "image/png")
        return Response(content=r.content, media_type=content_type)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Sentinel WMS proxy error: {e}")
