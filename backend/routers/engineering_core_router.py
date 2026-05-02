"""
engineering_core_router.py — محرك الإدارة الهندسية السيادية
═══════════════════════════════════════════════════════════════════
GET  /api/v1/engineering/assets              → قائمة الأصول الهندسية
POST /api/v1/engineering/assets              → حفظ أصل جديد
DELETE /api/v1/engineering/assets/{id}       → حذف أصل
PATCH /api/v1/engineering/assets/{id}/monitoring → تبديل المراقبة الفضائية

POST /api/v1/engineering/extract-from-osm   → استخراج مكونات من OSM (Overpass)
POST /api/v1/engineering/intersection-check → فحص التقاطعات مع الأصول الهندسية
POST /api/v1/engineering/bulk-ingest        → رفع ملف (KML / GeoJSON / Excel)

GET  /api/v1/engineering/sovereign-summary  → ملخص الطبقة الهندسية لبقية الإدارات
"""
import os, json, time, uuid, io
from typing import Optional, List, Any, Dict
import asyncpg
import httpx
from fastapi import APIRouter, Request, HTTPException, UploadFile, File, Form, Query
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/engineering", tags=["Engineering Core"])

TENANT_DEFAULT = "aaaaaaaa-0000-4000-a000-000000000001"

# ── DB helper ─────────────────────────────────────────────────────────────────
async def _conn():
    return await asyncpg.connect(
        host="localhost", port=5433,
        user="digital",
        password=os.getenv("DB_PASSWORD", "DigitalPass2026!"),
        database="digital_employees",
    )


# ── Asset type catalogue ──────────────────────────────────────────────────────
ASSET_TYPES: Dict[str, Dict[str, Any]] = {
    "wadi": {
        "label": "وادي / مجرى مائي",
        "osm_filter": '["waterway"~"stream|river|wadi|drain"]',
        "osm_element": "way",
        "category": "hydrology",
        "color": "#3b82f6",
        "geometry_type": "line",
    },
    "road": {
        "label": "طريق",
        "osm_filter": '["highway"~"primary|secondary|tertiary|trunk"]',
        "osm_element": "way",
        "category": "transport",
        "color": "#94a3b8",
        "geometry_type": "line",
    },
    "power_line": {
        "label": "خط كهرباء",
        "osm_filter": '["power"="line"]',
        "osm_element": "way",
        "category": "electrical",
        "color": "#f59e0b",
        "geometry_type": "line",
    },
    "school": {
        "label": "مدرسة",
        "osm_filter": '["amenity"="school"]',
        "osm_element": "node",
        "category": "education",
        "color": "#8b5cf6",
        "geometry_type": "point",
    },
    "hospital": {
        "label": "مستشفى / مركز صحي",
        "osm_filter": '["amenity"~"hospital|clinic|health_post"]',
        "osm_element": "node",
        "category": "health",
        "color": "#ef4444",
        "geometry_type": "point",
    },
    "pipeline": {
        "label": "أنبوب / مجاري",
        "osm_filter": '["man_made"~"pipeline|sewer"]',
        "osm_element": "way",
        "category": "utilities",
        "color": "#22d3ee",
        "geometry_type": "line",
    },
    "bridge": {
        "label": "جسر",
        "osm_filter": '["bridge"="yes"]["highway"]',
        "osm_element": "way",
        "category": "transport",
        "color": "#f97316",
        "geometry_type": "line",
    },
    "mosque": {
        "label": "مسجد",
        "osm_filter": '["amenity"="place_of_worship"]["religion"="muslim"]',
        "osm_element": "node",
        "category": "social",
        "color": "#10b981",
        "geometry_type": "point",
    },
    "power_station": {
        "label": "محطة كهرباء",
        "osm_filter": '["power"~"station|substation|plant"]',
        "osm_element": "node",
        "category": "electrical",
        "color": "#fbbf24",
        "geometry_type": "point",
    },
}


# ── Pydantic schemas ──────────────────────────────────────────────────────────
class AssetIn(BaseModel):
    name: str
    asset_type: str = "manual"
    category: str = "infrastructure"
    geometry: Dict[str, Any]          # GeoJSON geometry object
    geometry_type: str = "point"
    source: str = "manual"
    source_ref: Optional[str] = None
    properties: Dict[str, Any] = {}
    satellite_monitoring: bool = False
    monitoring_frequency: str = "weekly"
    tenant_id: Optional[str] = None
    created_by: str = "engineering"


class ExtractionRequest(BaseModel):
    asset_type: str
    bbox: List[float]   # [west, south, east, north]  EPSG:4326
    limit: int = 50
    tenant_id: Optional[str] = None
    save_to_db: bool = False


class IntersectionCheckRequest(BaseModel):
    geometry: Dict[str, Any]          # GeoJSON geometry to test
    check_types: List[str] = ["wadi", "power_line", "pipeline"]
    tenant_id: Optional[str] = None
    buffer_meters: float = 0          # optional buffer radius for proximity check


class MonitoringPatch(BaseModel):
    satellite_monitoring: bool
    monitoring_frequency: str = "weekly"


# ── GET /assets ───────────────────────────────────────────────────────────────
@router.get("/assets")
async def list_assets(
    tenant_id: Optional[str] = None,
    asset_type: Optional[str] = None,
    category: Optional[str] = None,
    status: str = "active",
    limit: int = Query(200, le=1000),
    offset: int = 0,
):
    tenant = tenant_id or TENANT_DEFAULT
    conn = await _conn()
    try:
        rows = await conn.fetch(
            """
            SELECT id::text, name, asset_type, category,
                   ST_AsGeoJSON(geometry)::jsonb AS geometry,
                   geometry_type, source, source_ref,
                   properties, satellite_monitoring, monitoring_frequency,
                   last_satellite_check, status, created_by, created_at
            FROM gis_core.engineering_master_assets
            WHERE tenant_id = $1
              AND status = $4
              AND deleted_at IS NULL
              AND ($2::text IS NULL OR asset_type = $2)
              AND ($3::text IS NULL OR category  = $3)
            ORDER BY created_at DESC
            LIMIT $5 OFFSET $6
            """,
            tenant, asset_type, category, status, limit, offset,
        )
        total = await conn.fetchval(
            """SELECT COUNT(*) FROM gis_core.engineering_master_assets
               WHERE tenant_id=$1 AND status=$2 AND deleted_at IS NULL
               AND ($3::text IS NULL OR asset_type=$3)
               AND ($4::text IS NULL OR category=$4)""",
            tenant, status, asset_type, category,
        )
        return {
            "tenant_id": tenant,
            "total": total,
            "count": len(rows),
            "assets": [
                {
                    "id": r["id"],
                    "name": r["name"],
                    "asset_type": r["asset_type"],
                    "category": r["category"],
                    "geometry": r["geometry"],
                    "geometry_type": r["geometry_type"],
                    "source": r["source"],
                    "source_ref": r["source_ref"],
                    "properties": dict(r["properties"] or {}),
                    "satellite_monitoring": r["satellite_monitoring"],
                    "monitoring_frequency": r["monitoring_frequency"],
                    "last_satellite_check": r["last_satellite_check"].isoformat() if r["last_satellite_check"] else None,
                    "status": r["status"],
                    "created_by": r["created_by"],
                    "created_at": r["created_at"].isoformat(),
                    "color": ASSET_TYPES.get(r["asset_type"], {}).get("color", "#94a3b8"),
                }
                for r in rows
            ],
        }
    finally:
        await conn.close()


# ── POST /assets ──────────────────────────────────────────────────────────────
@router.post("/assets", status_code=201)
async def create_asset(body: AssetIn):
    tenant = body.tenant_id or TENANT_DEFAULT
    conn = await _conn()
    try:
        geom_json = json.dumps(body.geometry)
        row = await conn.fetchrow(
            """
            INSERT INTO gis_core.engineering_master_assets
              (tenant_id, name, asset_type, category, geometry, geometry_type,
               source, source_ref, properties, satellite_monitoring,
               monitoring_frequency, created_by)
            VALUES ($1,$2,$3,$4,
                    ST_SetSRID(ST_GeomFromGeoJSON($5), 4326),
                    $6,$7,$8,$9::jsonb,$10,$11,$12)
            RETURNING id::text, name, asset_type, created_at
            """,
            tenant, body.name, body.asset_type, body.category,
            geom_json, body.geometry_type,
            body.source, body.source_ref, json.dumps(body.properties),
            body.satellite_monitoring, body.monitoring_frequency, body.created_by,
        )
        return {
            "id": row["id"],
            "name": row["name"],
            "asset_type": row["asset_type"],
            "created_at": row["created_at"].isoformat(),
            "message": "تم حفظ الأصل الهندسي بنجاح",
        }
    finally:
        await conn.close()


# ── DELETE /assets/{id} ───────────────────────────────────────────────────────
@router.delete("/assets/{asset_id}", status_code=200)
async def delete_asset(asset_id: str, tenant_id: Optional[str] = None):
    tenant = tenant_id or TENANT_DEFAULT
    conn = await _conn()
    try:
        result = await conn.execute(
            "UPDATE gis_core.engineering_master_assets SET deleted_at=NOW(), status='archived' "
            "WHERE id=$1 AND tenant_id=$2 AND deleted_at IS NULL",
            uuid.UUID(asset_id), tenant,
        )
        if result == "UPDATE 0":
            raise HTTPException(status_code=404, detail="Asset not found")
        return {"message": "تم أرشفة الأصل", "id": asset_id}
    finally:
        await conn.close()


# ── PATCH /assets/{id}/monitoring ────────────────────────────────────────────
@router.patch("/assets/{asset_id}/monitoring")
async def toggle_monitoring(asset_id: str, body: MonitoringPatch, tenant_id: Optional[str] = None):
    tenant = tenant_id or TENANT_DEFAULT
    conn = await _conn()
    try:
        await conn.execute(
            "UPDATE gis_core.engineering_master_assets "
            "SET satellite_monitoring=$3, monitoring_frequency=$4, updated_at=NOW() "
            "WHERE id=$1 AND tenant_id=$2",
            uuid.UUID(asset_id), tenant, body.satellite_monitoring, body.monitoring_frequency,
        )
        return {
            "id": asset_id,
            "satellite_monitoring": body.satellite_monitoring,
            "monitoring_frequency": body.monitoring_frequency,
            "message": "تم تحديث إعدادات المراقبة",
        }
    finally:
        await conn.close()


# ── POST /extract-from-osm ────────────────────────────────────────────────────
@router.post("/extract-from-osm")
async def extract_from_osm(body: ExtractionRequest):
    """
    استدعاء Overpass API لاستخراج مكونات جغرافية داخل bbox.
    يعيد GeoJSON FeatureCollection ويمكن اختياريًا حفظها في DB.
    """
    if body.asset_type not in ASSET_TYPES:
        raise HTTPException(400, f"نوع الأصل غير مدعوم: {body.asset_type}. المدعومة: {list(ASSET_TYPES.keys())}")

    meta = ASSET_TYPES[body.asset_type]
    west, south, east, north = body.bbox
    # Overpass bbox format: south,west,north,east
    bbox_str = f"{south},{west},{north},{east}"

    overpass_query = f"""
[out:json][timeout:25];
(
  {meta['osm_element']}{meta['osm_filter']}({bbox_str});
);
out body;
>;
out skel qt;
"""

    features: List[Dict] = []
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                "https://overpass-api.de/api/interpreter",
                data={"data": overpass_query},
                headers={"User-Agent": "DigitalSovereigntyForce/1.0"},
            )
            resp.raise_for_status()
            osm_data = resp.json()

        # Build a node lookup for way geometry
        node_index: Dict[int, List[float]] = {}
        for elem in osm_data.get("elements", []):
            if elem["type"] == "node":
                node_index[elem["id"]] = [elem["lon"], elem["lat"]]

        count = 0
        for elem in osm_data.get("elements", []):
            if count >= body.limit:
                break
            if elem["type"] == "node" and meta["geometry_type"] == "point":
                features.append({
                    "type": "Feature",
                    "id": str(elem["id"]),
                    "geometry": {"type": "Point", "coordinates": [elem["lon"], elem["lat"]]},
                    "properties": {
                        **elem.get("tags", {}),
                        "_osm_id": elem["id"],
                        "_osm_type": "node",
                        "_asset_type": body.asset_type,
                        "_category": meta["category"],
                        "_color": meta["color"],
                        "_label": meta["label"],
                    },
                })
                count += 1
            elif elem["type"] == "way" and meta["geometry_type"] == "line":
                coords = [node_index[nid] for nid in elem.get("nodes", []) if nid in node_index]
                if len(coords) >= 2:
                    features.append({
                        "type": "Feature",
                        "id": str(elem["id"]),
                        "geometry": {"type": "LineString", "coordinates": coords},
                        "properties": {
                            **elem.get("tags", {}),
                            "_osm_id": elem["id"],
                            "_osm_type": "way",
                            "_asset_type": body.asset_type,
                            "_category": meta["category"],
                            "_color": meta["color"],
                            "_label": meta["label"],
                        },
                    })
                    count += 1

    except httpx.TimeoutException:
        raise HTTPException(504, "انتهت مهلة استجابة Overpass API — حاول تضييق نطاق البحث")
    except httpx.HTTPStatusError as e:
        raise HTTPException(502, f"خطأ من Overpass API: {e.response.status_code}")
    except Exception as e:
        raise HTTPException(500, f"خطأ في استخراج البيانات: {str(e)}")

    # Optional: auto-save extracted features to DB
    saved_ids = []
    if body.save_to_db and features:
        tenant = body.tenant_id or TENANT_DEFAULT
        conn = await _conn()
        try:
            for feat in features:
                geom = feat["geometry"]
                name = feat["properties"].get("name") or feat["properties"].get("_label", body.asset_type)
                try:
                    row = await conn.fetchrow(
                        """
                        INSERT INTO gis_core.engineering_master_assets
                          (tenant_id, name, asset_type, category, geometry, geometry_type,
                           source, source_ref, properties)
                        VALUES ($1,$2,$3,$4,
                                ST_SetSRID(ST_GeomFromGeoJSON($5),4326),
                                $6,'osm',$7,$8::jsonb)
                        ON CONFLICT DO NOTHING
                        RETURNING id::text
                        """,
                        tenant, name, body.asset_type, meta["category"],
                        json.dumps(geom), meta["geometry_type"],
                        str(feat.get("id", "")), json.dumps(feat["properties"]),
                    )
                    if row:
                        saved_ids.append(row["id"])
                except Exception:
                    pass
        finally:
            await conn.close()

    return {
        "asset_type": body.asset_type,
        "label": meta["label"],
        "category": meta["category"],
        "color": meta["color"],
        "bbox": body.bbox,
        "count": len(features),
        "saved_to_db": len(saved_ids),
        "geojson": {
            "type": "FeatureCollection",
            "features": features,
        },
    }


# ── POST /intersection-check ──────────────────────────────────────────────────
@router.post("/intersection-check")
async def intersection_check(body: IntersectionCheckRequest):
    """
    فحص التقاطعات: يأخذ هندسة GeoJSON ويتحقق هل تتقاطع مع أصول الطبقة الهندسية.
    يُستخدم من الإدارات الأخرى قبل تنفيذ المشاريع.
    """
    tenant = body.tenant_id or TENANT_DEFAULT
    geom_json = json.dumps(body.geometry)
    conn = await _conn()
    try:
        # Build type filter
        type_placeholders = ",".join(f"${i+3}" for i in range(len(body.check_types)))
        params = [tenant, geom_json] + list(body.check_types)

        if body.buffer_meters and body.buffer_meters > 0:
            # Use ST_DWithin with buffer (in meters, using geography cast)
            geom_expr = f"ST_Buffer(geography(ST_SetSRID(ST_GeomFromGeoJSON($2),4326)), {body.buffer_meters})::geometry"
            intersect_cond = f"ST_Intersects(geometry, {geom_expr})"
        else:
            intersect_cond = "ST_Intersects(geometry, ST_SetSRID(ST_GeomFromGeoJSON($2),4326))"

        rows = await conn.fetch(
            f"""
            SELECT id::text, name, asset_type, category,
                   ST_AsGeoJSON(geometry)::jsonb AS geometry,
                   geometry_type, properties,
                   ASSET_TYPES.color
            FROM gis_core.engineering_master_assets
            JOIN (VALUES
              ('wadi','#3b82f6'),('road','#94a3b8'),('power_line','#f59e0b'),
              ('school','#8b5cf6'),('hospital','#ef4444'),('pipeline','#22d3ee'),
              ('bridge','#f97316'),('mosque','#10b981'),('power_station','#fbbf24'),
              ('manual','#94a3b8')
            ) AS ASSET_TYPES(atype, color) ON asset_type = atype
            WHERE tenant_id = $1
              AND deleted_at IS NULL
              AND status = 'active'
              AND asset_type IN ({type_placeholders})
              AND {intersect_cond}
            LIMIT 50
            """,
            *params,
        )

        conflicts = [
            {
                "id": r["id"],
                "name": r["name"],
                "asset_type": r["asset_type"],
                "category": r["category"],
                "geometry": r["geometry"],
                "geometry_type": r["geometry_type"],
                "properties": dict(r["properties"] or {}),
                "color": r["color"],
                "severity": "critical" if r["asset_type"] in ("wadi", "pipeline") else "warning",
                "message": _conflict_message(r["asset_type"], r["name"]),
            }
            for r in rows
        ]

        return {
            "has_conflicts": len(conflicts) > 0,
            "conflict_count": len(conflicts),
            "conflicts": conflicts,
            "check_types": body.check_types,
            "severity": "critical" if any(c["severity"] == "critical" for c in conflicts) else
                        "warning" if conflicts else "clear",
        }
    finally:
        await conn.close()


def _conflict_message(asset_type: str, name: str) -> str:
    messages = {
        "wadi":         f"⚠️ تتقاطع مع وادي/مجرى مائي: {name} — خطر فيضانات",
        "power_line":   f"⚡ تمر فوق خط كهرباء: {name} — يتطلب تنسيق مع الكهرباء",
        "pipeline":     f"🔴 تتقاطع مع أنبوب: {name} — خطر عالي",
        "road":         f"🛣️ تتقاطع مع طريق: {name} — يتطلب إذن مرور",
        "bridge":       f"🌉 تتقاطع مع جسر: {name} — يتطلب دراسة إنشائية",
        "school":       f"🏫 قريب من مدرسة: {name} — راعِ المنطقة التعليمية",
        "hospital":     f"🏥 قريب من مستشفى: {name} — ممنوع التشويش",
    }
    return messages.get(asset_type, f"تقاطع مع: {name}")


# ── POST /bulk-ingest ─────────────────────────────────────────────────────────
@router.post("/bulk-ingest", status_code=201)
async def bulk_ingest(
    file: UploadFile = File(...),
    tenant_id: str = Form(default=TENANT_DEFAULT),
    asset_type: str = Form(default="manual"),
    created_by: str = Form(default="engineering"),
):
    """
    رفع ملف KML / GeoJSON / CSV وتحويله إلى أصول هندسية.
    """
    content = await file.read()
    filename = file.filename or ""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    features = []

    if ext in ("geojson", "json"):
        try:
            data = json.loads(content)
            if data.get("type") == "FeatureCollection":
                features = data.get("features", [])
            elif data.get("type") == "Feature":
                features = [data]
            else:
                raise HTTPException(400, "ملف GeoJSON غير صالح")
        except json.JSONDecodeError:
            raise HTTPException(400, "تنسيق JSON غير صالح")

    elif ext == "kml":
        features = _parse_kml(content)

    elif ext in ("xlsx", "xls", "csv"):
        features = _parse_spreadsheet(content, ext)

    else:
        raise HTTPException(400, f"صيغة الملف غير مدعومة: {ext}. المدعومة: geojson, kml, xlsx, csv")

    if not features:
        raise HTTPException(400, "لم يتم العثور على بيانات مكانية في الملف")

    # Save to DB
    conn = await _conn()
    saved, errors = 0, 0
    asset_meta = ASSET_TYPES.get(asset_type, {})
    category = asset_meta.get("category", "infrastructure")
    try:
        for feat in features:
            geom = feat.get("geometry")
            if not geom or not geom.get("coordinates"):
                errors += 1
                continue
            props = feat.get("properties") or {}
            name = props.get("name") or props.get("Name") or props.get("NAME") or f"أصل هندسي {saved+1}"
            geom_type_raw = geom.get("type", "Point").lower()
            geom_type = "point" if "point" in geom_type_raw else "line" if "line" in geom_type_raw else "polygon"
            try:
                await conn.execute(
                    """
                    INSERT INTO gis_core.engineering_master_assets
                      (tenant_id, name, asset_type, category, geometry,
                       geometry_type, source, properties, created_by)
                    VALUES ($1,$2,$3,$4,
                            ST_SetSRID(ST_GeomFromGeoJSON($5),4326),
                            $6,'uploaded',$7::jsonb,$8)
                    """,
                    tenant_id, name, asset_type, category,
                    json.dumps(geom), geom_type, json.dumps(props), created_by,
                )
                saved += 1
            except Exception:
                errors += 1
    finally:
        await conn.close()

    return {
        "message": f"تم رفع الملف بنجاح",
        "filename": filename,
        "total_features": len(features),
        "saved": saved,
        "errors": errors,
        "asset_type": asset_type,
    }


def _parse_kml(content: bytes) -> List[Dict]:
    """Parse KML bytes → list of GeoJSON-like feature dicts."""
    import xml.etree.ElementTree as ET
    features = []
    try:
        root = ET.fromstring(content)
        ns = {"kml": "http://www.opengis.net/kml/2.2"}
        for pm in root.iter("{http://www.opengis.net/kml/2.2}Placemark"):
            name = pm.findtext("{http://www.opengis.net/kml/2.2}name") or "بدون اسم"
            desc = pm.findtext("{http://www.opengis.net/kml/2.2}description") or ""
            geom = None

            point = pm.find(".//{http://www.opengis.net/kml/2.2}Point")
            if point is not None:
                coords_text = point.findtext("{http://www.opengis.net/kml/2.2}coordinates") or ""
                parts = coords_text.strip().split(",")
                if len(parts) >= 2:
                    geom = {"type": "Point", "coordinates": [float(parts[0]), float(parts[1])]}

            linestring = pm.find(".//{http://www.opengis.net/kml/2.2}LineString")
            if linestring is not None and geom is None:
                coords_text = linestring.findtext("{http://www.opengis.net/kml/2.2}coordinates") or ""
                coords = []
                for part in coords_text.strip().split():
                    p = part.split(",")
                    if len(p) >= 2:
                        coords.append([float(p[0]), float(p[1])])
                if len(coords) >= 2:
                    geom = {"type": "LineString", "coordinates": coords}

            polygon = pm.find(".//{http://www.opengis.net/kml/2.2}Polygon")
            if polygon is not None and geom is None:
                coords_text = polygon.findtext(
                    ".//{http://www.opengis.net/kml/2.2}coordinates") or ""
                coords = []
                for part in coords_text.strip().split():
                    p = part.split(",")
                    if len(p) >= 2:
                        coords.append([float(p[0]), float(p[1])])
                if len(coords) >= 3:
                    if coords[0] != coords[-1]:
                        coords.append(coords[0])
                    geom = {"type": "Polygon", "coordinates": [coords]}

            if geom:
                features.append({
                    "type": "Feature",
                    "geometry": geom,
                    "properties": {"name": name, "description": desc},
                })
    except ET.ParseError:
        pass
    return features


def _parse_spreadsheet(content: bytes, ext: str) -> List[Dict]:
    """Parse Excel/CSV → list of GeoJSON point features (requires lat/lon columns)."""
    import io
    features = []
    try:
        if ext == "csv":
            import csv
            reader = csv.DictReader(io.StringIO(content.decode("utf-8", errors="replace")))
            rows = list(reader)
        else:
            import openpyxl
            wb = openpyxl.load_workbook(io.BytesIO(content))
            ws = wb.active
            headers = [str(c.value).strip().lower() if c.value else "" for c in next(ws.iter_rows(max_row=1))]
            rows = []
            for row in ws.iter_rows(min_row=2, values_only=True):
                rows.append({headers[i]: row[i] for i in range(len(headers))})

        lat_keys = ["lat", "latitude", "y", "خط_العرض", "الخط_العرضي"]
        lon_keys = ["lon", "lng", "longitude", "x", "خط_الطول", "الخط_الطولي"]
        name_keys = ["name", "الاسم", "اسم", "title", "العنوان"]

        for row in rows:
            row_lower = {str(k).strip().lower(): v for k, v in (row or {}).items()}
            lat = next((row_lower[k] for k in lat_keys if k in row_lower), None)
            lon = next((row_lower[k] for k in lon_keys if k in row_lower), None)
            if lat is None or lon is None:
                continue
            try:
                lat, lon = float(lat), float(lon)
            except (TypeError, ValueError):
                continue
            name = next((str(row_lower[k]) for k in name_keys if k in row_lower), f"نقطة ({lat:.4f}, {lon:.4f})")
            features.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lon, lat]},
                "properties": {"name": name, **row_lower},
            })
    except Exception:
        pass
    return features


# ── GET /asset-types ──────────────────────────────────────────────────────────
@router.get("/asset-types")
async def get_asset_types():
    """قائمة أنواع الأصول المدعومة مع معلوماتها."""
    return {
        "types": [
            {
                "key": k,
                "label": v["label"],
                "category": v["category"],
                "color": v["color"],
                "geometry_type": v["geometry_type"],
            }
            for k, v in ASSET_TYPES.items()
        ]
    }


# ── GET /sovereign-summary ────────────────────────────────────────────────────
@router.get("/sovereign-summary")
async def sovereign_summary(tenant_id: Optional[str] = None):
    """
    ملخص الطبقة الهندسية — يُستخدم من الإدارات الأخرى للاطلاع على الأصول المرجعية.
    """
    tenant = tenant_id or TENANT_DEFAULT
    conn = await _conn()
    try:
        rows = await conn.fetch(
            """
            SELECT asset_type, category, COUNT(*) as count,
                   SUM(CASE WHEN satellite_monitoring THEN 1 ELSE 0 END) as monitored
            FROM gis_core.engineering_master_assets
            WHERE tenant_id=$1 AND status='active' AND deleted_at IS NULL
            GROUP BY asset_type, category
            ORDER BY count DESC
            """,
            tenant,
        )
        total = await conn.fetchval(
            "SELECT COUNT(*) FROM gis_core.engineering_master_assets WHERE tenant_id=$1 AND status='active' AND deleted_at IS NULL",
            tenant,
        )
        return {
            "total_assets": total,
            "by_type": [
                {
                    "asset_type": r["asset_type"],
                    "category": r["category"],
                    "count": r["count"],
                    "monitored": r["monitored"],
                    "color": ASSET_TYPES.get(r["asset_type"], {}).get("color", "#94a3b8"),
                    "label": ASSET_TYPES.get(r["asset_type"], {}).get("label", r["asset_type"]),
                }
                for r in rows
            ],
        }
    finally:
        await conn.close()
