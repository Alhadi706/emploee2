"""
derived_warning_engine.py
=========================
Phase 13B — Controlled Derived Warning Rules

Generates EXPLICIT, EXPLAINABLE derived warnings from real grounded data.
This engine is DISTINCT from grounded alerts (early_warning_events).

STRICT DESIGN CONSTRAINTS:
  - NO LLM involvement
  - NO invented data or thresholds based on hunches
  - ALL warnings require grounded fields to be present
  - EVERY warning has: rule_id, basis, source, alert_class='derived_warning'
  - Dedup: dedup_key prevents duplicate warnings (idempotent)
  - Rate limiting: 1 warning per rule per tenant/project per calendar day
  - Missing required data → rule SILENTLY SKIPPED (never generate phantom warning)
  - alert_class='derived_warning' ALWAYS — NEVER mixed with 'grounded_alert'

Rules implemented (MINIMAL — 3 rules only):
  R1_DEGRADED_ASSET    — health_score < HEALTH_DEGRADED_THRESHOLD (80)
                         AND no existing grounded alert for same asset
  R2_CRITICAL_CLUSTER  — count(critical, unresolved EWE) ≥ CRITICAL_CLUSTER_MIN (3)
                         → ONE project-level derived warning
  R3_STALE_HIGH_ALERT  — count(high/critical, unresolved EWE, age ≥ STALE_DAYS) ≥ 1
                         → ONE scope-level derived warning about stale risk

DO NOT ADD MORE RULES without explicit specification.
DO NOT call any LLM.
DO NOT invent coordinates.

Source contract (for all outputs):
  {success, grounded, source, alert_class, data, map_actions, rows_count,
   project_id, tenant_id}

الإصدار: 1.0 — Phase 13B
التاريخ: 2026-03-30
"""

import json
import logging
from datetime import date
from typing import Any, Dict, List, Optional

import asyncpg

logger = logging.getLogger("brain.derived_warnings")

# ─────────────────────────────────────────────────────────────────────────────
# Configuration constants — explicit thresholds, never magic numbers
# ─────────────────────────────────────────────────────────────────────────────

HEALTH_DEGRADED_THRESHOLD = 80     # R1: health_score below this → degraded asset
CRITICAL_CLUSTER_MIN      = 3      # R2: ≥ this many critical alerts → cluster warning
STALE_DAYS_THRESHOLD      = 10     # R3: unresolved high/critical alert older than this
STALE_CLUSTER_MIN         = 1      # R3: ≥ this many stale alerts → stale warning

_SOURCE = "derived_rule_engine"
_CLASS  = "derived_warning"
_VALID_SEVERITIES = {"low", "medium", "high", "critical"}


# ─────────────────────────────────────────────────────────────────────────────
# Main entry point
# ─────────────────────────────────────────────────────────────────────────────

async def run_derived_warning_rules(
    db_pool,
    tenant_id: str,
    project_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Evaluate all derived-warning rules for a tenant/project.

    Safety guarantees:
      - tenant_id is REQUIRED — no cross-tenant data leakage
      - project_id scopes results when provided
      - Each rule is idempotent: dedup_key prevents duplicate rows
      - Rules that cannot be scoped safely return empty list

    Returns standard engine contract.
    """
    if not tenant_id:
        logger.warning("[derived_warnings] tenant_id required — skipping all rules")
        return _empty_result(tenant_id, project_id, reason="tenant_id_required")

    today = date.today().isoformat()   # daily dedup window

    try:
        async with db_pool.acquire() as conn:
            r1 = await _rule_r1_degraded_asset(conn, tenant_id, project_id, today)
            r2 = await _rule_r2_critical_cluster(conn, tenant_id, project_id, today)
            r3 = await _rule_r3_stale_high_alert(conn, tenant_id, project_id, today)

            all_candidates = r1 + r2 + r3
            generated: List[Dict[str, Any]] = []

            for w in all_candidates:
                row_id = await _insert_if_new(conn, w)
                if row_id:
                    # Fresh insert — include with new id
                    w["id"] = row_id
                    generated.append(w)
                else:
                    # Already exists (dedup) — fetch existing row for idempotent return
                    existing = await conn.fetchrow(
                        """
                        SELECT id::text, rule_id, severity, title, description,
                               basis, asset_id, project_id, tenant_id,
                               alert_class, source, grounded, created_at::text
                        FROM workspace.derived_warnings
                        WHERE dedup_key = $1 AND resolved = FALSE
                        """,
                        w["dedup_key"],
                    )
                    if existing:
                        generated.append(dict(existing))

        generated_count = len(generated)
        map_actions = _build_map_actions(generated)

        return {
            "success":     True,
            "grounded":    True,
            "source":      _SOURCE,
            "alert_class": _CLASS,
            "data": {
                "derived_count": generated_count,
                "warnings":      generated,
                "rules_run":     ["R1_DEGRADED_ASSET", "R2_CRITICAL_CLUSTER", "R3_STALE_HIGH_ALERT"],
            },
            "map_actions": map_actions,
            "rows_count":  generated_count,
            "project_id":  project_id,
            "tenant_id":   tenant_id,
        }

    except Exception as exc:
        logger.error(f"❌ [derived_warnings] {exc}")
        return {
            "success":     False,
            "grounded":    False,
            "source":      _SOURCE,
            "alert_class": _CLASS,
            "data":        {"message": "تعذّر تشغيل قواعد التحذير المشتق."},
            "map_actions": [],
            "rows_count":  0,
            "project_id":  project_id,
            "tenant_id":   tenant_id,
            "error":       str(exc),
        }


# ─────────────────────────────────────────────────────────────────────────────
# Rule R1 — Degraded Asset (health_score below threshold)
# ─────────────────────────────────────────────────────────────────────────────

async def _rule_r1_degraded_asset(
    conn: asyncpg.Connection,
    tenant_id: str,
    project_id: Optional[str],
    today: str,
) -> List[Dict[str, Any]]:
    """
    R1_DEGRADED_ASSET: Assets with health_score < HEALTH_DEGRADED_THRESHOLD (80)
    that have NO active grounded early-warning alert for the same asset.

    Source:    workspace.assets (tenant_id + project_id scoped)
    Location:  Real geometry extracted via PostGIS (ST_Y/ST_X) — NULL if unavailable
    Safety:    health_score IS NOT NULL required — NULL → no warning
    Dedup:     rule_id:tenant_id:project_id:asset_id:today
    """
    params: List[Any] = [tenant_id, HEALTH_DEGRADED_THRESHOLD]
    where_project = ""
    if project_id:
        params.append(project_id)
        where_project = f" AND a.project_id = ${len(params)}"

    try:
        rows = await conn.fetch(
            f"""
            SELECT
                a.asset_id,
                a.asset_name,
                a.asset_type,
                a.health_score,
                a.project_id,
                a.tenant_id,
                CASE
                    WHEN a.geometry IS NOT NULL THEN ST_Y(a.geometry)
                    ELSE NULL
                END AS lat,
                CASE
                    WHEN a.geometry IS NOT NULL THEN ST_X(a.geometry)
                    ELSE NULL
                END AS lon
            FROM workspace.assets a
            WHERE a.tenant_id = $1
              AND a.health_score IS NOT NULL
              AND a.health_score < $2
              AND a.deleted_at IS NULL
              {where_project}
              AND NOT EXISTS (
                  SELECT 1 FROM workspace.early_warning_events ewe
                  WHERE ewe.asset_id = a.asset_id::text
                    AND ewe.resolved = FALSE
                    AND ewe.tenant_id = a.tenant_id
              )
            """,
            *params,
        )
    except Exception as exc:
        logger.error(f"❌ [R1_DEGRADED_ASSET] query failed: {exc}")
        return []

    warnings = []
    for r in rows:
        asset_id  = r["asset_id"]
        proj_id   = r["project_id"]
        score     = r["health_score"]
        lat, lon  = r["lat"], r["lon"]

        if score < 50:
            severity = "critical"
        elif score < 65:
            severity = "high"
        else:
            severity = "medium"

        location = (
            {"lat": float(lat), "lon": float(lon)}
            if lat is not None and lon is not None
            else None
        )

        dedup_key = f"R1:{tenant_id}:{proj_id or ''}:{asset_id}:{today}"

        warnings.append({
            "rule_id":     "R1_DEGRADED_ASSET",
            "tenant_id":   tenant_id,
            "project_id":  proj_id,
            "asset_id":    asset_id,
            "severity":    severity,
            "title":       f"أصل متدهور: {r['asset_name'] or asset_id}",
            "description": (
                f"معدل صحة الأصل {asset_id} "
                f"({r['asset_type']}) = {score} "
                f"أقل من العتبة {HEALTH_DEGRADED_THRESHOLD}."
            ),
            "location":    location,
            "basis": {
                "rule":      "R1_DEGRADED_ASSET",
                "field":     "workspace.assets.health_score",
                "value":     int(score),
                "threshold": HEALTH_DEGRADED_THRESHOLD,
                "asset_id":  asset_id,
            },
            "source":      _SOURCE,
            "alert_class": _CLASS,
            "grounded":    True,
            "dedup_key":   dedup_key,
        })

    logger.info(f"[R1] tenant={tenant_id} project={project_id} → {len(warnings)} degraded assets")
    return warnings


# ─────────────────────────────────────────────────────────────────────────────
# Rule R2 — Critical Alert Cluster
# ─────────────────────────────────────────────────────────────────────────────

async def _rule_r2_critical_cluster(
    conn: asyncpg.Connection,
    tenant_id: str,
    project_id: Optional[str],
    today: str,
) -> List[Dict[str, Any]]:
    """
    R2_CRITICAL_CLUSTER: ≥ CRITICAL_CLUSTER_MIN (3) active critical alerts in scope.

    Generates ONE project-level derived warning, not one per alert.
    Source:  workspace.early_warning_events (tenant_id + project_id scoped)
    Dedup:   R2:tenant_id:project_id:today
    """
    params: List[Any] = [tenant_id]
    where_project = ""
    if project_id:
        params.append(project_id)
        where_project = f" AND project_id = ${len(params)}"

    try:
        count = await conn.fetchval(
            f"""
            SELECT COUNT(*) FROM workspace.early_warning_events
            WHERE tenant_id = $1
              AND severity = 'critical'
              AND resolved = FALSE
              {where_project}
            """,
            *params,
        )
    except Exception as exc:
        logger.error(f"❌ [R2_CRITICAL_CLUSTER] query failed: {exc}")
        return []

    if count < CRITICAL_CLUSTER_MIN:
        logger.info(f"[R2] tenant={tenant_id} project={project_id} → {count} critical alerts < threshold {CRITICAL_CLUSTER_MIN} → no warning")
        return []

    dedup_key = f"R2:{tenant_id}:{project_id or ''}:{today}"
    scope_label = (f"المشروع {project_id}" if project_id else f"المستأجر {tenant_id}")
    logger.info(f"[R2] tenant={tenant_id} project={project_id} → {count} critical alerts ≥ threshold → 1 cluster warning")

    return [{
        "rule_id":     "R2_CRITICAL_CLUSTER",
        "tenant_id":   tenant_id,
        "project_id":  project_id,
        "asset_id":    None,
        "severity":    "critical",
        "title":       f"تراكم تحذيرات حرجة: {count} تنبيه نشط",
        "description": (
            f"رُصد {count} تنبيه بمستوى حرج في نطاق {scope_label}. "
            f"العتبة الحرجة: {CRITICAL_CLUSTER_MIN} تنبيهات."
        ),
        "location":    None,   # no specific asset — no location
        "basis": {
            "rule":            "R2_CRITICAL_CLUSTER",
            "field":           "workspace.early_warning_events.severity",
            "critical_count":  int(count),
            "threshold":       CRITICAL_CLUSTER_MIN,
            "scope_tenant":    tenant_id,
            "scope_project":   project_id,
        },
        "source":      _SOURCE,
        "alert_class": _CLASS,
        "grounded":    True,
        "dedup_key":   dedup_key,
    }]


# ─────────────────────────────────────────────────────────────────────────────
# Rule R3 — Stale High-Risk Alert
# ─────────────────────────────────────────────────────────────────────────────

async def _rule_r3_stale_high_alert(
    conn: asyncpg.Connection,
    tenant_id: str,
    project_id: Optional[str],
    today: str,
) -> List[Dict[str, Any]]:
    """
    R3_STALE_HIGH_ALERT: ≥ STALE_CLUSTER_MIN (1) high/critical alerts unresolved
    for ≥ STALE_DAYS_THRESHOLD (10) days.

    Generates ONE scope-level derived warning, not one per stale alert.
    Source:  workspace.early_warning_events (tenant_id scoped)
    Dedup:   R3:tenant_id:project_id:today
    """
    params: List[Any] = [tenant_id]
    where_project = ""
    if project_id:
        params.append(project_id)
        where_project = f" AND project_id = ${len(params)}"

    try:
        count = await conn.fetchval(
            f"""
            SELECT COUNT(*) FROM workspace.early_warning_events
            WHERE tenant_id = $1
              AND severity IN ('high', 'critical')
              AND resolved = FALSE
              AND created_at < NOW() - INTERVAL '{STALE_DAYS_THRESHOLD} days'
              {where_project}
            """,
            *params,
        )
    except Exception as exc:
        logger.error(f"❌ [R3_STALE_HIGH_ALERT] query failed: {exc}")
        return []

    if count < STALE_CLUSTER_MIN:
        logger.info(f"[R3] tenant={tenant_id} project={project_id} → {count} stale alerts < threshold {STALE_CLUSTER_MIN} → no warning")
        return []

    dedup_key = f"R3:{tenant_id}:{project_id or ''}:{today}"
    scope_label = (f"المشروع {project_id}" if project_id else f"المستأجر {tenant_id}")
    logger.info(f"[R3] tenant={tenant_id} project={project_id} → {count} stale alerts → 1 stale warning")

    return [{
        "rule_id":     "R3_STALE_HIGH_ALERT",
        "tenant_id":   tenant_id,
        "project_id":  project_id,
        "asset_id":    None,
        "severity":    "high",
        "title":       f"تحذيرات متراكمة لم تُعالَج: {count} تنبيه",
        "description": (
            f"يوجد {count} تنبيه بمستوى مرتفع/حرج لم يُحَل خلال "
            f"{STALE_DAYS_THRESHOLD} أيام في نطاق {scope_label}."
        ),
        "location":    None,
        "basis": {
            "rule":                  "R3_STALE_HIGH_ALERT",
            "field":                 "workspace.early_warning_events.created_at",
            "stale_count":           int(count),
            "stale_threshold_days":  STALE_DAYS_THRESHOLD,
            "min_count":             STALE_CLUSTER_MIN,
        },
        "source":      _SOURCE,
        "alert_class": _CLASS,
        "grounded":    True,
        "dedup_key":   dedup_key,
    }]


# ─────────────────────────────────────────────────────────────────────────────
# DB helpers
# ─────────────────────────────────────────────────────────────────────────────

async def _insert_if_new(
    conn: asyncpg.Connection,
    warning: Dict[str, Any],
) -> Optional[str]:
    """
    Insert derived warning if dedup_key not already present.
    Returns id::text on insert, None if already exists (no error).
    """
    try:
        row = await conn.fetchrow(
            """
            INSERT INTO workspace.derived_warnings
              (rule_id, tenant_id, project_id, asset_id, severity,
               title, description, location, basis, source, alert_class,
               grounded, dedup_key)
            VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13)
            ON CONFLICT (dedup_key) DO NOTHING
            RETURNING id::text
            """,
            warning["rule_id"],
            warning["tenant_id"],
            warning.get("project_id"),
            warning.get("asset_id"),
            warning["severity"],
            warning["title"],
            warning.get("description"),
            json.dumps(warning["location"]) if warning.get("location") else None,
            json.dumps(warning["basis"]),
            warning["source"],
            warning["alert_class"],
            warning["grounded"],
            warning["dedup_key"],
        )
        return row["id"] if row else None
    except Exception as exc:
        logger.error(f"❌ [_insert_if_new] rule={warning.get('rule_id')} dedup={warning.get('dedup_key')}: {exc}")
        return None


# ─────────────────────────────────────────────────────────────────────────────
# Read-only retrieval (for combined views)
# ─────────────────────────────────────────────────────────────────────────────

async def get_active_derived_warnings(
    db_pool,
    tenant_id: str,
    project_id: Optional[str] = None,
    severity: Optional[str] = None,
    limit: int = 50,
) -> Dict[str, Any]:
    """
    Retrieve active derived warnings from workspace.derived_warnings.

    Companion to get_grounded_alerts — for combined alert views.
    Does NOT run rules — only reads already-generated warnings.
    """
    if not tenant_id:
        return _empty_result(None, project_id, reason="tenant_id_required")

    try:
        params: List[Any] = [tenant_id]
        where_extra = ""
        if project_id:
            params.append(project_id)
            where_extra += f" AND project_id = ${len(params)}"
        if severity:
            params.append(severity.lower())
            where_extra += f" AND severity = ${len(params)}"
        params.append(limit)

        async with db_pool.acquire() as conn:
            rows = await conn.fetch(
                f"""
                SELECT
                    id::text, rule_id, tenant_id, project_id, asset_id,
                    severity, title, description, location::text, basis,
                    source, alert_class, grounded, resolved,
                    dedup_key, created_at::text
                FROM workspace.derived_warnings
                WHERE tenant_id = $1
                  AND resolved = FALSE
                  {where_extra}
                ORDER BY
                    CASE severity
                        WHEN 'critical' THEN 1
                        WHEN 'high'     THEN 2
                        WHEN 'medium'   THEN 3
                        ELSE 4
                    END,
                    created_at DESC
                LIMIT ${len(params)}
                """,
                *params,
            )

        warnings = []
        for r in rows:
            d = dict(r)
            # Deserialize JSONB stored as text
            for field in ("basis", "location"):
                if isinstance(d.get(field), str):
                    try:
                        d[field] = json.loads(d[field])
                    except Exception:
                        pass
            warnings.append(d)

        crit  = sum(1 for w in warnings if w["severity"] == "critical")
        high  = sum(1 for w in warnings if w["severity"] == "high")

        return {
            "success":     True,
            "grounded":    True,
            "source":      "workspace.derived_warnings",
            "alert_class": _CLASS,
            "data": {
                "derived_count": len(warnings),
                "critical_count": crit,
                "high_count":     high,
                "warnings":       warnings,
            },
            "map_actions": _build_map_actions(warnings),
            "rows_count":  len(warnings),
            "project_id":  project_id,
            "tenant_id":   tenant_id,
        }

    except Exception as exc:
        logger.error(f"❌ [get_active_derived_warnings] {exc}")
        return {
            "success":     False,
            "grounded":    False,
            "source":      "workspace.derived_warnings",
            "data":        {"message": "تعذّر جلب التحذيرات المشتقة."},
            "map_actions": [],
            "rows_count":  0,
            "project_id":  project_id,
            "tenant_id":   tenant_id,
        }


# ─────────────────────────────────────────────────────────────────────────────
# Map actions — only when real asset location is available
# ─────────────────────────────────────────────────────────────────────────────

def _build_map_actions(warnings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Build map_actions from derived warnings.

    Rules:
      - Only include asset_ids where location is NOT NULL
      - Never invent coordinates
      - If no location data → return []
    """
    actions = []

    # highlight_assets for those with locations (R1 — specific asset warnings)
    located = [
        w for w in warnings
        if w.get("asset_id") and w.get("location") and isinstance(w["location"], dict)
    ]
    if located:
        asset_ids = [w["asset_id"] for w in located]
        actions.append({
            "type":   "highlight_assets",
            "ids":    asset_ids,
            "reason": "derived_warning_r1",
            "label":  "أصول متدهورة — تحذيرات مشتقة",
        })

    # For cluster warnings (R2/R3) — no specific location, skip map action
    return actions


# ─────────────────────────────────────────────────────────────────────────────
# Utilities
# ─────────────────────────────────────────────────────────────────────────────

def _empty_result(tenant_id, project_id, reason: str = "") -> Dict[str, Any]:
    return {
        "success":     True,
        "grounded":    True,
        "source":      _SOURCE,
        "alert_class": _CLASS,
        "data": {
            "derived_count": 0,
            "warnings":      [],
            "rules_run":     [],
            "reason":        reason,
        },
        "map_actions": [],
        "rows_count":  0,
        "project_id":  project_id,
        "tenant_id":   tenant_id,
    }
