"""
sat_intel.repositories
======================
Database read/write for the satellite_intelligence schema.
All SQL for satellite_intelligence tables lives here.

Responsibilities:
- insert / upsert indicator_results_summary
- insert scene_comparisons (upsert on unique constraint)
- insert intelligence_outputs
- query / list records for API endpoints
- read indicator_catalog

No business logic. No indicator math. No interpretation.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import psycopg2.extras


# ── Catalog ────────────────────────────────────────────────────────────────────

def list_indicator_catalog(cur) -> List[Dict]:
    cur.execute(
        """
        SELECT indicator_key, display_name, category, formula,
               bands_required, value_range, use_cases,
               requires_swir, requires_thermal, is_active
        FROM satellite_intelligence.indicator_catalog
        ORDER BY category, indicator_key;
        """
    )
    return [dict(r) for r in cur.fetchall()]


# ── Analysis run helpers ───────────────────────────────────────────────────────

def get_or_create_analysis_run(
    cur, si_scene_id: int, indicator_type: str, is_real: bool
) -> int:
    """Return existing analysis_run.id or create a placeholder one."""
    cur.execute(
        """
        SELECT id FROM satellite_intelligence.analysis_runs
        WHERE scene_id = %s
        ORDER BY started_at DESC LIMIT 1;
        """,
        (si_scene_id,),
    )
    row = cur.fetchone()
    if row:
        return row["id"]
    cur.execute(
        """
        INSERT INTO satellite_intelligence.analysis_runs
            (scene_id, analysis_type, status, started_at, finished_at, stats, is_valid, data_is_real)
        VALUES (%s, %s, 'success', NOW(), NOW(), %s, TRUE, %s)
        RETURNING id;
        """,
        (si_scene_id, indicator_type, json.dumps({"auto_created": True}), is_real),
    )
    return cur.fetchone()["id"]


# ── indicator_results_summary ──────────────────────────────────────────────────

def upsert_indicator_result(
    cur,
    si_scene_id: int,
    analysis_run_id: int,
    indicator_type: str,
    stats: Dict,
    band_map: Dict,
    is_real: bool,
    center_lat: float,
    center_lon: float,
) -> int:
    """
    Insert or update a row in indicator_results_summary.
    UNIQUE constraint is (analysis_run_id, analysis_type).
    """
    cur.execute(
        """
        INSERT INTO satellite_intelligence.indicator_results_summary
            (scene_id, analysis_run_id, analysis_type,
             indicator_mean, indicator_std, indicator_min, indicator_max,
             band_map, valid_pixel_pct, pixel_count,
             data_is_real, center_lat, center_lon)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (analysis_run_id, analysis_type) DO UPDATE SET
            indicator_mean   = EXCLUDED.indicator_mean,
            indicator_std    = EXCLUDED.indicator_std,
            indicator_min    = EXCLUDED.indicator_min,
            indicator_max    = EXCLUDED.indicator_max,
            band_map         = EXCLUDED.band_map,
            valid_pixel_pct  = EXCLUDED.valid_pixel_pct,
            pixel_count      = EXCLUDED.pixel_count,
            data_is_real     = EXCLUDED.data_is_real,
            computed_at      = NOW()
        RETURNING id;
        """,
        (
            si_scene_id,
            analysis_run_id,
            indicator_type,
            stats["mean"],
            stats["std"],
            stats["min"],
            stats["max"],
            json.dumps(band_map),
            stats["valid_pixel_pct"],
            stats["pixel_count"],
            is_real,
            center_lat,
            center_lon,
        ),
    )
    return cur.fetchone()["id"]


def list_indicator_results(
    cur,
    scene_uid: Optional[str] = None,
    indicator_type: Optional[str] = None,
    limit: int = 50,
) -> List[Dict]:
    filters, params = [], []
    if scene_uid:
        filters.append("s.scene_uid = %s")
        params.append(scene_uid)
    if indicator_type:
        filters.append("r.analysis_type = %s")
        params.append(indicator_type)
    where = ("WHERE " + " AND ".join(filters)) if filters else ""
    cur.execute(
        f"""
        SELECT r.id, r.analysis_type AS indicator_type,
               r.indicator_mean AS mean_value, r.indicator_std  AS std_value,
               r.indicator_min  AS min_value,  r.indicator_max  AS max_value,
               r.pixel_count, r.valid_pixel_pct, r.band_map,
               r.data_is_real, r.computed_at, s.scene_uid
        FROM satellite_intelligence.indicator_results_summary r
        JOIN satellite_intelligence.scenes s ON s.id = r.scene_id
        {where}
        ORDER BY r.computed_at DESC
        LIMIT %s;
        """,
        params + [limit],
    )
    return [dict(r) for r in cur.fetchall()]


def get_latest_results_for_scene(
    cur, si_scene_id: int, indicator_types: List[str]
) -> List[Dict]:
    """Return latest result row per indicator type for a given scene."""
    cur.execute(
        """
        SELECT DISTINCT ON (analysis_type)
               id, analysis_type AS indicator_type,
               indicator_mean AS mean_value, data_is_real,
               valid_pixel_pct
        FROM satellite_intelligence.indicator_results_summary
        WHERE scene_id = %s AND analysis_type = ANY(%s)
        ORDER BY analysis_type, computed_at DESC;
        """,
        (si_scene_id, indicator_types),
    )
    return [dict(r) for r in cur.fetchall()]


# ── scene_comparisons ──────────────────────────────────────────────────────────

def upsert_scene_comparison(
    cur,
    si_before_id: int,
    si_after_id: int,
    indicator_type: str,
    delta_mean: float,
    delta_std: float,
    pct_inc: float,
    pct_dec: float,
    magnitude: str,
    is_real: bool,
    details: Dict,
) -> int:
    cur.execute(
        """
        INSERT INTO satellite_intelligence.scene_comparisons
            (scene_before_id, scene_after_id, indicator_type,
             delta_mean, delta_std,
             pct_pixels_increased, pct_pixels_decreased,
             change_threshold, change_magnitude, data_is_real, details)
        VALUES (%s, %s, %s, %s, %s, %s, %s, 0.05, %s, %s, %s)
        ON CONFLICT (scene_before_id, scene_after_id, indicator_type)
        DO UPDATE SET
            delta_mean           = EXCLUDED.delta_mean,
            delta_std            = EXCLUDED.delta_std,
            pct_pixels_increased = EXCLUDED.pct_pixels_increased,
            pct_pixels_decreased = EXCLUDED.pct_pixels_decreased,
            change_magnitude     = EXCLUDED.change_magnitude,
            computed_at          = NOW()
        RETURNING id;
        """,
        (
            si_before_id, si_after_id, indicator_type,
            delta_mean, delta_std, pct_inc, pct_dec,
            magnitude, is_real, json.dumps(details),
        ),
    )
    return cur.fetchone()["id"]


def list_scene_comparisons(
    cur, indicator_type: Optional[str] = None, limit: int = 50
) -> List[Dict]:
    where = "WHERE c.indicator_type = %s" if indicator_type else ""
    params = ([indicator_type] if indicator_type else []) + [limit]
    cur.execute(
        f"""
        SELECT c.id, c.indicator_type,
               sb.scene_uid AS before_uid, sa.scene_uid AS after_uid,
               c.delta_mean, c.delta_std,
               c.pct_pixels_increased, c.pct_pixels_decreased,
               c.change_magnitude, c.data_is_real, c.computed_at
        FROM satellite_intelligence.scene_comparisons c
        JOIN satellite_intelligence.scenes sb ON sb.id = c.scene_before_id
        JOIN satellite_intelligence.scenes sa ON sa.id = c.scene_after_id
        {where}
        ORDER BY c.computed_at DESC
        LIMIT %s;
        """,
        params,
    )
    return [dict(r) for r in cur.fetchall()]


# ── intelligence_outputs ───────────────────────────────────────────────────────

def insert_intelligence_output(
    cur,
    output_type: str,
    si_scene_id: int,
    source_run_ids: List[int],
    source_types: List[str],
    classification: str,
    is_real: bool,
    scene_date,
    details: Dict,
) -> int:
    cur.execute(
        """
        INSERT INTO satellite_intelligence.intelligence_outputs
            (output_type, scene_id, source_run_ids, source_indicator_types,
             classification, data_is_real, scene_date, details)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id;
        """,
        (
            output_type, si_scene_id, source_run_ids, source_types,
            classification, is_real, scene_date, json.dumps(details),
        ),
    )
    return cur.fetchone()["id"]


def list_intelligence_outputs(
    cur, output_type: Optional[str] = None, limit: int = 50
) -> List[Dict]:
    where = "WHERE o.output_type = %s" if output_type else ""
    params = ([output_type] if output_type else []) + [limit]
    cur.execute(
        f"""
        SELECT o.id, o.output_type, o.classification,
               o.source_indicator_types, o.confidence,
               o.data_is_real, o.scene_date, o.computed_at,
               s.scene_uid, o.details
        FROM satellite_intelligence.intelligence_outputs o
        LEFT JOIN satellite_intelligence.scenes s ON s.id = o.scene_id
        {where}
        ORDER BY o.computed_at DESC
        LIMIT %s;
        """,
        params,
    )
    return [dict(r) for r in cur.fetchall()]
