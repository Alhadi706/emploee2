"""
digital_twin_readiness.py
=========================
Phase 13A — Grounded Digital Twin health layer.

Replaces/wraps the legacy DigitalTwinEngine for the unified brain pipeline.

Strategy:
  • Uses workspace.vw_twin_health (derived from workspace.assets.health_score)
    → 100% grounded — no mocked data.
  • Uses workspace.early_warning_events (seeded from workspace.risk_alerts)
    → 40 real alert rows.
  • All functions return the standard engine contract:
      {success, grounded, source, data, map_actions, rows_count, project_id, tenant_id}

Entry points used by execution_engine._call_digital_twin:
  get_infrastructure_health_grounded(db_pool, tenant_id, project_id)

Entry points used by execution_engine._call_early_warning:
  get_grounded_alerts(db_pool, project_id, tenant_id, severity, limit)
  get_alert_summary(db_pool, project_id, tenant_id)
"""

import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import asyncpg

logger = logging.getLogger(__name__)

_SOURCE_TWIN = "workspace.vw_twin_health"
_SOURCE_EW   = "workspace.early_warning_events"


# ─────────────────────────────────────────────────────────────────────────────
# 1.  Twin Health — grounded from workspace.assets.health_score
# ─────────────────────────────────────────────────────────────────────────────

async def get_infrastructure_health_grounded(
    db_pool,
    tenant_id: Optional[str] = None,
    project_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Return infrastructure health summary for a tenant/project.

    Source: workspace.vw_twin_health  (VIEW over workspace.assets.health_score)
    Contract: {success, grounded, source, data, map_actions, rows_count, project_id, tenant_id}
    """
    try:
        conditions: List[str] = []
        params: List[Any]     = []

        if tenant_id:
            params.append(tenant_id)
            conditions.append(f"tenant_id = ${len(params)}")
        if project_id:
            params.append(str(project_id))
            conditions.append(f"project_id = ${len(params)}")

        where = ("WHERE " + " AND ".join(conditions)) if conditions else ""

        query = f"""
            SELECT
                tenant_id,
                project_id,
                asset_type,
                total_assets,
                avg_health_score,
                healthy_count,
                degraded_count,
                critical_count,
                active_count,
                last_updated
            FROM workspace.vw_twin_health
            {where}
            ORDER BY avg_health_score ASC
        """

        async with db_pool.acquire() as conn:
            rows = await conn.fetch(query, *params)

        if not rows:
            return {
                "success": True,
                "grounded": True,
                "source": _SOURCE_TWIN,
                "data": {
                    "message": "لا توجد بيانات أصول لهذا الاستعلام.",
                    "total_assets": 0,
                    "avg_health_score": None,
                    "summary": [],
                },
                "map_actions": [],
                "rows_count": 0,
                "project_id": project_id,
                "tenant_id": tenant_id,
            }

        rows_list = [dict(r) for r in rows]

        # Aggregate totals
        total_assets  = sum(r["total_assets"]  for r in rows_list)
        total_healthy  = sum(r["healthy_count"]  for r in rows_list)
        total_degraded = sum(r["degraded_count"] for r in rows_list)
        total_critical = sum(r["critical_count"] for r in rows_list)
        avg_health     = (
            sum(r["avg_health_score"] * r["total_assets"] for r in rows_list) / total_assets
            if total_assets > 0 else 0
        )

        # Convert Decimal / datetime for JSON-serialisability
        for r in rows_list:
            for k, v in r.items():
                if hasattr(v, "isoformat"):
                    r[k] = v.isoformat()
                elif hasattr(v, "__float__"):
                    r[k] = float(v)

        overall_status = (
            "critical"  if total_critical > 0  else
            "degraded"  if total_degraded > 0  else
            "healthy"
        )

        return {
            "success": True,
            "grounded": True,
            "source": _SOURCE_TWIN,
            "data": {
                "total_assets":   total_assets,
                "avg_health_score": round(avg_health, 1),
                "healthy_count":  total_healthy,
                "degraded_count": total_degraded,
                "critical_count": total_critical,
                "overall_status": overall_status,
                "by_asset_type":  rows_list,
            },
            "map_actions": [],
            "rows_count":  len(rows_list),
            "project_id":  project_id,
            "tenant_id":   tenant_id,
        }

    except Exception as exc:
        logger.error(f"❌ [twin_health_grounded] {exc}")
        return {
            "success": False,
            "grounded": False,
            "source": _SOURCE_TWIN,
            "data": {"message": "تعذّر جلب بيانات التوأم الرقمي من قاعدة البيانات."},
            "map_actions": [],
            "rows_count": 0,
            "project_id": project_id,
            "tenant_id":  tenant_id,
            "error": str(exc),
        }


# ─────────────────────────────────────────────────────────────────────────────
# 2.  Early Warning — grounded from workspace.early_warning_events
# ─────────────────────────────────────────────────────────────────────────────

async def get_grounded_alerts(
    db_pool,
    project_id: Optional[str] = None,
    tenant_id:  Optional[str] = None,
    severity:   Optional[str] = None,
    limit:      int = 50,
) -> Dict[str, Any]:
    """
    Retrieve active early-warning alerts.

    Source: workspace.early_warning_events
    Contract: standard engine contract
    """
    try:
        conditions = ["resolved = FALSE"]
        params: List[Any] = []

        if tenant_id:
            params.append(tenant_id)
            conditions.append(f"tenant_id = ${len(params)}")
        if project_id:
            params.append(str(project_id))
            conditions.append(f"project_id = ${len(params)}")
        if severity:
            params.append(severity.lower())
            conditions.append(f"severity = ${len(params)}")

        params.append(limit)
        where = " AND ".join(conditions)

        query = f"""
            SELECT
                event_id::text,
                tenant_id,
                project_id,
                asset_id,
                alert_type,
                severity,
                title,
                description,
                location,
                source,
                grounded,
                resolved,
                metadata,
                created_at,
                related_risk_alert_id
            FROM workspace.early_warning_events
            WHERE {where}
            ORDER BY
                CASE severity
                    WHEN 'critical' THEN 1
                    WHEN 'high'     THEN 2
                    WHEN 'medium'   THEN 3
                    ELSE                 4
                END,
                created_at DESC
            LIMIT ${len(params)}
        """

        async with db_pool.acquire() as conn:
            rows = await conn.fetch(query, *params)

        alerts = []
        for r in rows:
            d = dict(r)
            # JSON-serialise datetimes
            for k, v in d.items():
                if hasattr(v, "isoformat"):
                    d[k] = v.isoformat()
            alerts.append(d)

        crit_count = sum(1 for a in alerts if a["severity"] == "critical")
        high_count = sum(1 for a in alerts if a["severity"] == "high")
        risk_level = (
            "critical" if crit_count > 0 else
            "elevated" if high_count  > 0 else
            "normal"
        )

        return {
            "success": True,
            "grounded": True,
            "source": _SOURCE_EW,
            "data": {
                "total_alerts":   len(alerts),
                "critical_count": crit_count,
                "high_count":     high_count,
                "risk_level":     risk_level,
                "alerts":         alerts,
            },
            "map_actions": [],
            "rows_count":  len(alerts),
            "project_id":  project_id,
            "tenant_id":   tenant_id,
        }

    except Exception as exc:
        logger.error(f"❌ [grounded_alerts] {exc}")
        return {
            "success": False,
            "grounded": False,
            "source": _SOURCE_EW,
            "data": {"message": "تعذّر جلب التحذيرات المبكرة."},
            "map_actions": [],
            "rows_count": 0,
            "project_id": project_id,
            "tenant_id":  tenant_id,
            "error": str(exc),
        }


async def get_alert_summary(
    db_pool,
    project_id: Optional[str] = None,
    tenant_id:  Optional[str] = None,
) -> Dict[str, Any]:
    """
    Aggregated alert count by severity.

    Source: workspace.early_warning_events
    """
    try:
        conditions = ["resolved = FALSE"]
        params: List[Any] = []

        if tenant_id:
            params.append(tenant_id)
            conditions.append(f"tenant_id = ${len(params)}")
        if project_id:
            params.append(str(project_id))
            conditions.append(f"project_id = ${len(params)}")

        where = " AND ".join(conditions)
        query = f"""
            SELECT
                severity,
                COUNT(*) AS cnt
            FROM workspace.early_warning_events
            WHERE {where}
            GROUP BY severity
        """

        async with db_pool.acquire() as conn:
            rows = await conn.fetch(query, *params)

        by_sev = {r["severity"]: r["cnt"] for r in rows}
        total  = sum(by_sev.values())

        return {
            "success": True,
            "grounded": True,
            "source": _SOURCE_EW,
            "data": {
                "total_active": total,
                "by_severity":  by_sev,
                "risk_level": (
                    "critical" if by_sev.get("critical", 0) > 0 else
                    "elevated" if by_sev.get("high", 0)     > 0 else
                    "normal"
                ),
            },
            "map_actions": [],
            "rows_count": total,
            "project_id": project_id,
            "tenant_id":  tenant_id,
        }

    except Exception as exc:
        logger.error(f"❌ [alert_summary] {exc}")
        return {
            "success": False,
            "grounded": False,
            "source": _SOURCE_EW,
            "data": {"message": "تعذّر جلب ملخص التحذيرات."},
            "map_actions": [],
            "rows_count": 0,
            "project_id": project_id,
            "tenant_id":  tenant_id,
            "error": str(exc),
        }


# ─────────────────────────────────────────────────────────────────────────────
# 3.  Standard Alert Contract — definition & factory
# ─────────────────────────────────────────────────────────────────────────────

ALERT_SEVERITY_VALUES = {"low", "medium", "high", "critical"}


def build_alert_event(
    *,
    tenant_id:   str,
    alert_type:  str,
    severity:    str,
    title:       str,
    description: str = "",
    project_id:  Optional[str] = None,
    asset_id:    Optional[str] = None,
    location:    Optional[Dict[str, Any]] = None,
    metadata:    Optional[Dict[str, Any]] = None,
    source:      str = "engine",
) -> Dict[str, Any]:
    """
    Factory: build a standard Phase 13A alert object.

    Required for any code that inserts into workspace.early_warning_events.

    Schema (matches the DB contract):
    {
        "alert_id":      str  (UUID — generated by DB on insert)
        "tenant_id":     str,
        "project_id":    str | None,
        "asset_id":      str | None,
        "alert_type":    str,  e.g. "asset_degradation" | "overdue_maintenance" | ...
        "severity":      "low" | "medium" | "high" | "critical",
        "title":         str,
        "description":   str,
        "location":      {"lat": float, "lon": float} | None,
        "source":        "engine",
        "grounded":      True,
        "resolved":      False,
        "metadata":      {...} | None,
        "timestamp":     ISO-8601 str
    }
    """
    if severity not in ALERT_SEVERITY_VALUES:
        raise ValueError(f"severity must be one of {ALERT_SEVERITY_VALUES}")

    return {
        "tenant_id":   tenant_id,
        "project_id":  project_id,
        "asset_id":    asset_id,
        "alert_type":  alert_type,
        "severity":    severity,
        "title":       title,
        "description": description,
        "location":    location,
        "source":      source,
        "grounded":    True,
        "resolved":    False,
        "metadata":    metadata or {},
        "timestamp":   datetime.now(timezone.utc).isoformat(),
    }


async def insert_alert_event(db_pool, alert: Dict[str, Any]) -> Optional[str]:
    """
    Persist a standard alert event to workspace.early_warning_events.

    Returns the new event_id (UUID str) or None on failure.
    """
    try:
        async with db_pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                INSERT INTO workspace.early_warning_events
                    (tenant_id, project_id, asset_id, alert_type, severity,
                     title, description, location, source, grounded, resolved, metadata)
                VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12)
                RETURNING event_id::text
                """,
                alert["tenant_id"],
                alert.get("project_id"),
                alert.get("asset_id"),
                alert["alert_type"],
                alert["severity"],
                alert["title"],
                alert.get("description", ""),
                json.dumps(alert["location"]) if alert.get("location") else None,
                alert.get("source", "engine"),
                True,
                False,
                json.dumps(alert.get("metadata") or {}),
            )
        return row["event_id"] if row else None
    except Exception as exc:
        logger.error(f"❌ [insert_alert_event] {exc}")
        return None


# ─────────────────────────────────────────────────────────────────────────────
# 4.  Phase 13B — Twin Health with Spatial Map Actions
#     Enhances get_infrastructure_health_grounded with real geometry
# ─────────────────────────────────────────────────────────────────────────────

async def get_twin_health_with_spatial(
    db_pool,
    tenant_id: Optional[str] = None,
    project_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Phase 13B extension of get_infrastructure_health_grounded.

    Additional behavior:
      - Queries workspace.assets for degraded (health_score < 80) assets
      - Extracts real coordinates from PostGIS geometry column (ST_Y/ST_X)
      - Builds highlight_assets map_action only when degraded assets exist AND
        have non-null geometry
      - If no degraded assets or no geometry: map_actions = []
        → NEVER invents coordinates

    Source: workspace.vw_twin_health + workspace.assets
    Contract: standard engine contract
    """
    # Start with grounded twin health base
    base = await get_infrastructure_health_grounded(db_pool, tenant_id=tenant_id, project_id=project_id)

    if not base.get("success"):
        return base

    # Only attempt spatial enrichment if there are degraded/critical assets
    data = base.get("data", {})
    degraded = data.get("degraded_count", 0)
    critical = data.get("critical_count", 0)

    if (degraded + critical) == 0:
        # No degraded assets → no map_actions (correct — not empty by accident)
        base["map_actions"] = []
        base["twin_spatial_checked"] = True
        return base

    # There are degraded assets — try to locate them
    try:
        params: List[Any] = [80]   # health_score < 80 threshold
        where_parts = ["health_score IS NOT NULL", "health_score < $1", "deleted_at IS NULL"]
        if tenant_id:
            params.append(tenant_id)
            where_parts.append(f"tenant_id = ${len(params)}")
        if project_id:
            params.append(str(project_id))
            where_parts.append(f"project_id = ${len(params)}")

        where = " AND ".join(where_parts)

        async with db_pool.acquire() as conn:
            degraded_rows = await conn.fetch(
                f"""
                SELECT
                    asset_id,
                    asset_type,
                    health_score,
                    CASE WHEN geometry IS NOT NULL THEN ST_Y(geometry) ELSE NULL END AS lat,
                    CASE WHEN geometry IS NOT NULL THEN ST_X(geometry) ELSE NULL END AS lon
                FROM workspace.assets
                WHERE {where}
                LIMIT 50
                """,
                *params,
            )

        # Build map_actions only for those with real coordinates
        located_ids = [
            str(r["asset_id"])
            for r in degraded_rows
            if r["lat"] is not None and r["lon"] is not None
        ]

        if located_ids:
            base["map_actions"] = [{
                "type":   "highlight_assets",
                "ids":    located_ids,
                "reason": "twin_degraded_health",
                "label":  f"أصول متدهورة ({len(located_ids)} أصل)",
            }]
        else:
            base["map_actions"] = []   # assets exist but no geometry data

        base["twin_spatial_checked"] = True

    except Exception as exc:
        logger.warning(f"⚠️ [twin_spatial] spatial enrichment failed (non-fatal): {exc}")
        base["map_actions"] = []
        base["twin_spatial_checked"] = False

    return base


# ─────────────────────────────────────────────────────────────────────────────
# 5.  Phase 13B — Combined Alert View
#     Grounded alerts + derived warnings, clearly labelled
# ─────────────────────────────────────────────────────────────────────────────

async def get_combined_alert_view(
    db_pool,
    tenant_id: Optional[str] = None,
    project_id: Optional[str] = None,
    severity: Optional[str] = None,
    include_derived: bool = True,
) -> Dict[str, Any]:
    """
    Phase 13B: combined alert retrieval.

    Returns grounded alerts AND (optionally) derived warnings together.
    Each alert carries alert_class field:
      - 'grounded_alert'   — from workspace.early_warning_events
      - 'derived_warning'  — from workspace.derived_warnings

    The two classes are NEVER mixed within a single alert object.
    Classification is always explicit.

    Safety:
      - grounded_alerts fetched first (always)
      - derived_warnings fetched only if include_derived=True AND
        workspace.derived_warnings table exists
      - Both use the same tenant_id / project_id scope
    """
    from .derived_warning_engine import get_active_derived_warnings

    # Always get grounded alerts
    grounded_result = await get_grounded_alerts(
        db_pool,
        project_id=project_id,
        tenant_id=tenant_id,
        severity=severity,
        limit=50,
    )

    grounded_data  = grounded_result.get("data", {})
    grounded_list  = grounded_data.get("alerts", [])

    # Tag each grounded alert with its class
    for a in grounded_list:
        a.setdefault("alert_class", "grounded_alert")

    derived_list: List[Dict[str, Any]] = []
    derived_error: Optional[str] = None

    if include_derived and tenant_id:
        try:
            derived_result = await get_active_derived_warnings(
                db_pool,
                tenant_id=tenant_id,
                project_id=project_id,
                severity=severity,
            )
            derived_list = derived_result.get("data", {}).get("warnings", [])
            for w in derived_list:
                w.setdefault("alert_class", "derived_warning")
        except Exception as exc:
            logger.warning(f"⚠️ [combined_alerts] derived warnings fetch failed (non-fatal): {exc}")
            derived_error = str(exc)

    # Merge — grounded first, then derived
    all_alerts = grounded_list + derived_list

    # Aggregate counts
    crit  = sum(1 for a in all_alerts if a.get("severity") == "critical")
    high  = sum(1 for a in all_alerts if a.get("severity") == "high")
    med   = sum(1 for a in all_alerts if a.get("severity") == "medium")

    risk_level = (
        "critical" if crit > 0 else
        "elevated" if high  > 0 else
        "normal"
    )

    # Combine map_actions from both (only non-empty)
    map_actions: List[Dict[str, Any]] = []
    for ma in grounded_result.get("map_actions", []):
        map_actions.append(ma)

    result: Dict[str, Any] = {
        "success":  True,
        "grounded": True,
        "source":   f"{_SOURCE_EW} + workspace.derived_warnings",
        "data": {
            "total_alerts":         len(all_alerts),
            "grounded_alert_count": len(grounded_list),
            "derived_warning_count": len(derived_list),
            "critical_count":       crit,
            "high_count":           high,
            "medium_count":         med,
            "risk_level":           risk_level,
            "grounded_alerts":      grounded_list,
            "derived_warnings":     derived_list,
        },
        "map_actions": map_actions,
        "rows_count":  len(all_alerts),
        "project_id":  project_id,
        "tenant_id":   tenant_id,
    }

    if derived_error:
        result["derived_warning_error"] = derived_error

    return result
