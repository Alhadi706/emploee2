"""
AI Spatial Enrichment
─────────────────────
Intercepts AI responses and injects geometry + map_action when the question
is about the location / status of a specific entity (asset, project, site, employee).

Called inside brain_gateway_internal.py just before `return result`.
Non-fatal: any failure is caught and logged.
"""
import re
import logging
import psycopg2
from psycopg2.extras import RealDictCursor
import json
import os

logger = logging.getLogger("spatial_enrichment")

# ── AR / EN trigger patterns ──────────────────────────────────────────────────
_LOCATION_PATTERNS = re.compile(
    r"(وين|أين|موقع|مكان|where is|location of|find|show me|navigate|show on map"
    r"|على الخريطة|إظهار|حدد موقع|اعرض)",
    re.IGNORECASE,
)
_ENTITY_PATTERNS = {
    "asset": re.compile(
        r"(مضخة|محطة|خزان|بئر|pump|station|tank|well|asset|الأصل|pipe|أنبوب"
        r"|generator|مولد|valve|صمام|meter|عداد)",
        re.IGNORECASE,
    ),
    "project": re.compile(
        r"(مشروع|project|بنية|infrastructure)",
        re.IGNORECASE,
    ),
    "employee": re.compile(
        r"(موظف|employee|مهندس|engineer|فني|technician|مدير|manager|staff)",
        re.IGNORECASE,
    ),
}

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


def _geojson(s):
    if not s:
        return None
    try:
        return json.loads(s)
    except Exception:
        return None


def _is_spatial_question(question: str) -> bool:
    """Return True if the question is asking about location."""
    return bool(_LOCATION_PATTERNS.search(question))


def _asset_spatial(context: dict) -> list:
    """
    If context has asset-related data (from SQL result), look up geometry.
    Returns list of map_action dicts.
    """
    actions = []
    conn = _conn()
    try:
        cur = conn.cursor()
        # Try to pull asset names mentioned in AI result data
        # context may have: project_id, asset_id, asset_type, layer_id
        project_id = context.get("project_id")
        asset_id = context.get("asset_id") or context.get("selected_feature_id")

        if asset_id:
            cur.execute("""
                SELECT a.asset_id, a.asset_name, a.asset_type, a.status, a.health_score,
                       ST_Y(ST_Centroid(a.geometry)) AS lat, ST_X(ST_Centroid(a.geometry)) AS lon,
                       ST_AsGeoJSON(a.geometry) AS geom_json
                FROM workspace.assets a
                WHERE (a.id::text = %s OR a.asset_id = %s)
                  AND a.geometry IS NOT NULL
                LIMIT 1
            """, (str(asset_id), str(asset_id)))
            row = cur.fetchone()
            if row:
                actions.append({
                    "type": "show_risk_context",
                    "params": {
                        "lat": float(row["lat"]),
                        "lon": float(row["lon"]),
                        "zoom": 18,
                        "label": row["asset_name"] or row["asset_id"],
                        "entity_type": "asset",
                        "entity_id": str(row["asset_id"]),
                        "status": row["status"],
                        "health_score": row["health_score"],
                        "geometry": _geojson(row["geom_json"]),
                    },
                })
        elif project_id:
            cur.execute("""
                SELECT a.asset_id, a.asset_name, a.asset_type, a.status, a.health_score,
                       ST_Y(ST_Centroid(a.geometry)) AS lat, ST_X(ST_Centroid(a.geometry)) AS lon,
                       ST_AsGeoJSON(a.geometry) AS geom_json
                FROM workspace.assets a
                WHERE a.project_id = %s AND a.geometry IS NOT NULL
                ORDER BY a.health_score ASC NULLS LAST
                LIMIT 5
            """, (str(project_id),))
            for row in cur.fetchall():
                actions.append({
                    "type": "show_risk_context",
                    "params": {
                        "lat": float(row["lat"]),
                        "lon": float(row["lon"]),
                        "zoom": 17,
                        "label": row["asset_name"] or row["asset_id"],
                        "entity_type": "asset",
                        "entity_id": str(row["asset_id"]),
                        "status": row["status"],
                        "health_score": row["health_score"],
                        "geometry": _geojson(row["geom_json"]),
                    },
                })
        else:
            # No specific ID — return top geolocated assets (lowest health = most critical)
            cur.execute("""
                SELECT a.asset_id, a.asset_name, a.asset_type, a.status, a.health_score,
                       ST_Y(ST_Centroid(a.geometry)) AS lat, ST_X(ST_Centroid(a.geometry)) AS lon,
                       ST_AsGeoJSON(a.geometry) AS geom_json
                FROM workspace.assets a
                WHERE a.geometry IS NOT NULL
                ORDER BY a.health_score ASC NULLS LAST
                LIMIT 5
            """)
            for row in cur.fetchall():
                actions.append({
                    "type": "show_risk_context",
                    "params": {
                        "lat": float(row["lat"]),
                        "lon": float(row["lon"]),
                        "zoom": 16,
                        "label": row["asset_name"] or row["asset_id"],
                        "entity_type": "asset",
                        "entity_id": str(row["asset_id"]),
                        "status": row["status"],
                        "health_score": row["health_score"],
                        "geometry": _geojson(row["geom_json"]),
                    },
                })
    except Exception as e:
        logger.warning(f"[SPATIAL] _asset_spatial error: {e}")
    finally:
        conn.close()
    return actions


def _project_spatial(context: dict) -> list:
    """Inject project location as navigate action."""
    project_id = context.get("project_id")
    if not project_id:
        return []
    actions = []
    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT id, name, status, latitude, longitude,
                   location_name, ST_AsGeoJSON(geometry) AS geom_json
            FROM workspace.projects
            WHERE id = %s AND (latitude IS NOT NULL OR geometry IS NOT NULL)
            LIMIT 1
        """, (str(project_id),))
        row = cur.fetchone()
        if row and (row["latitude"] or row["geom_json"]):
            lat = float(row["latitude"]) if row["latitude"] else None
            lon = float(row["longitude"]) if row["longitude"] else None
            actions.append({
                "type": "navigate",
                "params": {
                    "lat": lat,
                    "lon": lon,
                    "zoom": 14,
                    "label": row["name"],
                    "entity_type": "project",
                    "entity_id": str(row["id"]),
                    "status": row["status"],
                    "geometry": _geojson(row["geom_json"]),
                },
            })
    except Exception as e:
        logger.debug(f"[SPATIAL] _project_spatial error: {e}")
    finally:
        conn.close()
    return actions


# ── Public API ────────────────────────────────────────────────────────────────

def enrich_with_spatial(question: str, context: dict, result: dict) -> dict:
    """
    Enrich AI result with spatial context if the question is location-related.
    Modifies result in place (non-destructive: only adds, never removes).
    """
    if not _is_spatial_question(question):
        return result

    try:
        new_actions = []
        logger.info(f"[SPATIAL] enriching for question: {question[:50]}")

        # Determine entity type from question + context
        entity_type_hint = None
        for etype, pat in _ENTITY_PATTERNS.items():
            if pat.search(question):
                entity_type_hint = etype
                break

        if entity_type_hint == "asset" or context.get("asset_id"):
            new_actions.extend(_asset_spatial(context))
        if entity_type_hint == "project" or context.get("project_id"):
            new_actions.extend(_project_spatial(context))
        if not entity_type_hint:
            # Generic: try both
            new_actions.extend(_asset_spatial(context))
            if not new_actions:
                new_actions.extend(_project_spatial(context))

        if new_actions:
            existing = result.get("map_actions") or []
            existing_keys = {(a.get("type"), a.get("params", {}).get("entity_id")) for a in existing}
            deduped = [
                a for a in new_actions
                if (a.get("type"), a.get("params", {}).get("entity_id")) not in existing_keys
            ]
            if deduped:
                result["map_actions"] = existing + deduped
                result["spatial_enriched"] = True
                logger.info(f"🗺️ [SPATIAL] injected {len(deduped)} spatial action(s) for: {question[:60]}")

    except Exception as e:
        logger.warning(f"⚠️ [SPATIAL] enrich_with_spatial non-fatal error: {e}")

    return result
