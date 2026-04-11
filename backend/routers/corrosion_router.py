"""
Corrosion Management Router — إدارة التآكل
===========================================
Provides:
  POST /api/v1/corrosion/upload          — CSV/XLS bulk observation ingestion
  POST /api/v1/corrosion/observations    — Single observation entry
  GET  /api/v1/corrosion/assets          — List assets with degradation data
  GET  /api/v1/corrosion/analysis/{id}   — Analysis results for asset
  GET  /api/v1/corrosion/risk/{id}       — Risk assessments for asset
  GET  /api/v1/corrosion/yearly/{id}     — Yearly dataset (predicted vs actual)
  GET  /api/v1/corrosion/summary         — Dashboard summary
  POST /api/v1/corrosion/predict/{id}    — Trigger prediction for asset
  GET  /api/v1/corrosion/types           — Degradation type catalogue
  GET  /api/v1/corrosion/observations/{asset_id} — Observation history
Date: April 6, 2026
"""

from fastapi import APIRouter, HTTPException, UploadFile, File, Query, BackgroundTasks, Form
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
import asyncpg
import asyncio
import csv
import io
import logging
import math
import os
import sys
import uuid

# Ensure backend root is on path for engine imports
_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/corrosion", tags=["corrosion", "degradation"])

# asset_service has USAGE+INSERT/SELECT on asset_intelligence
# and ALL on analytics.corrosion_yearly_dataset
DB_URL = "postgresql://asset_service:AssetIntel2026!SecurePass%23AI@localhost:5433/digital_employees"

_pool = None
async def get_pool():
    global _pool
    if not _pool:
        _pool = await asyncpg.create_pool(
            host="localhost", port=5433,
            database="digital_employees",
            user="asset_service", password="AssetIntel2026!SecurePass#AI",
            min_size=2, max_size=10
        )
    return _pool


# ─── Models ───────────────────────────────────────────────────────────────────

class ObservationIn(BaseModel):
    asset_id: str
    degradation_type_code: str
    measurement_value: float
    measurement_unit: str = "mm"
    measurement_timestamp: str          # ISO-8601 string
    confidence_level: str = "B"         # A-E
    inspector_name: Optional[str] = None
    inspector_company: Optional[str] = None
    location_description: Optional[str] = None
    measurement_method: Optional[str] = None


# ─── Column alias mapping: supports different naming conventions ───────────────

# All known aliases for each canonical column name.
# Rule: first exact match wins; see _resolve_columns() and _fuzzy_match_columns().
_COL_ALIASES: Dict[str, List[str]] = {
    "asset_id": [
        # Generic
        "asset_id", "asset", "id", "asset_uuid", "pipeline_id", "pipe_id",
        "segment_id", "asset_no", "asset_name", "asset_code", "asset_ref",
        "line", "line_id", "pipe", "pipe_ref", "unit_id", "facility_id",
        "structure_id", "element_id", "component", "component_id",
        # Cathodic Protection / Pipeline Survey
        "distance", "dist", "chainage_m", "position_m", "km_point_m",
        "ref#", "ref_no", "ref", "refno", "reference", "point",
        "معرف_الأصل", "رقم_الأصل", "الأصل", "المسافة", "المرجع",
    ],
    "degradation_type_code": [
        # Generic
        "degradation_type_code", "type_code", "degradation_type", "type",
        "corrosion_type", "defect_type", "failure_mode", "damage_type",
        "inspection_type", "defect", "damage", "anomaly_type", "issue_type",
        "condition_type", "deterioration_type", "fault_type", "category",
        # CP Survey
        "code", "status", "survey_code", "defect_code", "anomaly_code",
        "cp_code", "fault_code", "class", "classification",
        "نوع_التدهور", "نوع_التآكل", "نوع_العيب", "تصنيف", "الكود", "الحالة",
    ],
    "measurement_value": [
        # Generic
        "measurement_value", "value", "reading", "measurement", "قيمة",
        "val", "depth_mm", "thickness", "corrosion_depth", "corrosion_rate",
        "wall_thickness", "thickness_mm", "pit_depth", "measured_value",
        "depth", "rate", "loss", "metal_loss", "wt_loss",
        "corrosion_mm", "measured_depth", "anomaly_depth", "defect_depth",
        # Cathodic Protection Survey (CP/CIS)
        "natural_potential", "potential", "as_found", "shift", "as_left",
        "on_potential", "off_potential", "instant_off", "pipe_to_soil",
        "cp_value", "mv", "millivolts", "impressed_current",
        "القيمة", "القراءة", "السُمك", "العمق", "الجهد", "الإزاحة",
    ],
    "measurement_timestamp": [
        # Generic
        "measurement_timestamp", "timestamp", "date", "measured_at",
        "inspection_date", "observation_date", "obs_date", "تاريخ",
        "datetime", "time", "record_date", "survey_date", "reading_date",
        "inspection_year", "year", "scan_date", "test_date", "exam_date",
        "assessment_date", "dig_date", "repair_date", "ilit_date",
        # CP Survey
        "survey_time", "cp_date", "cis_date", "run_date",
        "التاريخ", "تاريخ_الفحص", "تاريخ_القراءة", "الوقت",
    ],
    "confidence_level": [
        "confidence_level", "confidence", "grade", "conf", "quality",
        "data_quality", "accuracy", "reliability", "grading",
        "مستوى_الثقة", "الجودة",
    ],
    "measurement_unit": [
        "measurement_unit", "unit", "units", "measure_unit", "uom",
        "وحدة", "وحدة_القياس",
    ],
    "inspector_name": [
        "inspector_name", "inspector", "engineer", "المهندس", "surveyor",
        "technician", "operator", "assessor", "analyst", "recorded_by",
    ],
    "inspector_company": [
        "inspector_company", "company", "firm", "contractor", "الشركة",
        "vendor", "service_provider", "owner",
    ],
    "location_description": [
        "location_description", "location", "location_desc", "site",
        "km", "chainage", "km_point", "chain", "section", "الموقع", "المقطع",
        "station", "milepost", "offset", "segment", "reach", "zone",
    ],
    "measurement_method": [
        "measurement_method", "method", "technique", "الطريقة", "instrument",
        "tool", "equipment", "sensor", "ilit_tool", "ndt_method",
    ],
}

def _resolve_columns(raw_headers: List[str]) -> Dict[str, str]:
    """Exact alias match. Returns {canonical: actual_header}."""
    norm_map = {h.strip().lower().replace(" ", "_"): h for h in raw_headers}
    resolved: Dict[str, str] = {}
    for canonical, aliases in _COL_ALIASES.items():
        for alias in aliases:
            if alias in norm_map:
                resolved[canonical] = norm_map[alias]
                break
    return resolved


def _fuzzy_match_columns(raw_headers: List[str], missing: List[str]) -> Dict[str, str]:
    """
    Levenshtein-based fuzzy matching for columns not found by exact alias match.
    Returns {canonical: best_matching_actual_header} for each missing canonical.
    Only accepts matches where similarity >= 0.6.
    """
    def _lev_ratio(a: str, b: str) -> float:
        """Simple Levenshtein distance ratio."""
        if a == b:
            return 1.0
        la, lb = len(a), len(b)
        if la == 0 or lb == 0:
            return 0.0
        # dp table
        prev = list(range(lb + 1))
        for i, ca in enumerate(a, 1):
            curr = [i]
            for j, cb in enumerate(b, 1):
                curr.append(min(
                    prev[j] + 1,
                    curr[j - 1] + 1,
                    prev[j - 1] + (0 if ca == cb else 1)
                ))
            prev = curr
        return 1.0 - prev[lb] / max(la, lb)

    suggestions: Dict[str, str] = {}
    # Flatten all known aliases for requested canonicals
    for canonical in missing:
        aliases = _COL_ALIASES.get(canonical, [])
        best_header, best_score = None, 0.0
        for actual_h in raw_headers:
            norm_h = actual_h.strip().lower().replace(" ", "_")
            # Partial containment boost
            for alias in aliases:
                if alias in norm_h or norm_h in alias:
                    score = 0.75
                else:
                    score = _lev_ratio(norm_h, alias)
                if score > best_score:
                    best_score, best_header = score, actual_h
        if best_score >= 0.6 and best_header:
            suggestions[canonical] = best_header
    return suggestions


def _auto_clean_df(df_raw) -> tuple:
    """
    Smart cleaning pipeline for messy real-world inspection Excel files.

    Steps:
    1. Scan first 50 rows — score each as potential header row.
    2. Set best-scoring row as header; drop everything above.
    3. Drop Unnamed / noise / >80%-empty columns.
    4. Trim trailing empty rows.

    Returns (clean_df, cleaning_report).
    """
    # Build flat keyword list from ALL known aliases for faster scoring
    ALL_HEADER_KEYWORDS: set = set()
    for aliases in _COL_ALIASES.values():
        for a in aliases:
            ALL_HEADER_KEYWORDS.update(a.replace("_", " ").split())
            ALL_HEADER_KEYWORDS.add(a)
    # Extra raw-language keywords common in field survey exports
    ALL_HEADER_KEYWORDS.update({
        "asset", "id", "pipeline", "chainage", "pipe", "segment", "line",
        "corrosion", "degradation", "type", "defect", "failure", "damage",
        "value", "measurement", "thickness", "rate", "depth", "reading", "loss",
        "date", "inspection", "observation", "timestamp", "year", "time",
        "scan", "ilit", "ndt", "pig", "mfl", "ut", "cp",
        # Cathodic Protection Survey keywords
        "ref", "ref#", "distance", "dist", "potential", "shift",
        "natural", "found", "code", "status", "millivolts",
        "cathodic", "cis", "dcvg", "acvg", "pigs", "smart",
    })

    NOISE_PATTERNS = [
        "template", "scale", "off_record", "off records", "unnamed",
        "notes", "ملاحظات", "blank", "filler", "spare",
    ]

    # ── Step 1: Score each row in first 50 as potential header ───────────────
    best_row, best_score = 0, -1
    scan_limit = min(50, len(df_raw))
    for i in range(scan_limit):
        row_vals = [
            str(v).strip().lower()
            for v in df_raw.iloc[i]
            if v is not None and str(v).strip().lower() not in ("", "nan", "none")
        ]
        if not row_vals:
            continue
        # Major signal: cell exactly matches a known alias
        exact = sum(1 for v in row_vals
                    if v.replace(" ", "_") in ALL_HEADER_KEYWORDS)
        # Minor signal: cell contains a keyword as substring
        partial = sum(1 for v in row_vals
                      if any(kw in v for kw in ALL_HEADER_KEYWORDS))
        # Penalize rows that look like data (all numeric) — not a header
        numeric_cells = sum(1 for v in row_vals if v.replace(".","").replace("-","").isdigit())
        data_penalty = numeric_cells / max(len(row_vals), 1)
        score = exact * 2 + partial * 0.5 - data_penalty * 3
        if score > best_score:
            best_score, best_row = score, i

    logger.info(f"🔍 Header detection: best_row={best_row}, score={best_score:.2f}")

    # ── Step 2: Build header list from detected row ──────────────────────────
    header_raw = df_raw.iloc[best_row]
    headers: List[str] = []
    seen: Dict[str, int] = {}
    for j, v in enumerate(header_raw):
        cell = str(v).strip() if (v is not None and
                                   str(v).strip().lower() not in ("", "nan", "none")) else ""
        if not cell:
            cell = f"Unnamed_{j}"
        # Deduplicate column names
        if cell in seen:
            seen[cell] += 1
            cell = f"{cell}_{seen[cell]}"
        else:
            seen[cell] = 0
        headers.append(cell)

    df_data = df_raw.iloc[best_row + 1:].reset_index(drop=True).copy()
    df_data.columns = headers[:len(df_data.columns)]

    # ── Step 3: Drop noise + sparse columns ──────────────────────────────────
    drop_cols: List[str] = []
    for col in list(df_data.columns):
        col_l = col.lower()
        if any(noise in col_l for noise in NOISE_PATTERNS):
            drop_cols.append(col)
            continue
        null_pct = df_data[col].apply(
            lambda x: str(x).strip().lower() in ("", "nan", "none")
        ).mean()
        if null_pct > 0.80:
            drop_cols.append(col)

    cols_removed = drop_cols[:]
    df_data = df_data.drop(columns=drop_cols, errors="ignore")

    # ── Step 4: Trim trailing empty rows ─────────────────────────────────────
    def _empty(row) -> bool:
        return all(str(v).strip().lower() in ("", "nan", "none") for v in row)

    good_idx = [i for i, row in df_data.iterrows() if not _empty(row)]
    if good_idx:
        df_data = df_data.loc[:good_idx[-1]].reset_index(drop=True)

    report = {
        "detected_header_row": best_row,
        "header_score": round(best_score, 2),
        "columns_used": list(df_data.columns),
        "columns_removed": cols_removed,
        "rows_cleaned": len(df_data),
        "was_cleaned": best_row > 0 or len(cols_removed) > 0,
    }
    logger.info(f"🧹 Auto-clean: header_row={best_row}, removed={cols_removed}, "
                f"rows_kept={len(df_data)}")
    return df_data, report


# ─── CP Survey deterministic UUID namespace ───────────────────────────────────
_SURVEY_NS = uuid.UUID("00000000-0000-5000-a000-000000000001")


def _to_asset_uuid(raw_val: str, pipeline_hint: str = "") -> str:
    """
    Convert any string identifier to a valid UUID for DB storage.
    - If raw_val already looks like a UUID → return as-is.
    - Otherwise generate a deterministic UUID5 from pipeline_hint + raw_val.
      This means the same distance on the same pipeline always gets the same UUID.
    """
    stripped = raw_val.strip()
    try:
        return str(uuid.UUID(stripped))
    except ValueError:
        pass
    name = f"{pipeline_hint.strip().upper()}|{stripped}"
    return str(uuid.uuid5(_SURVEY_NS, name))


def _df_to_rows_preview(df) -> tuple:
    """
    Module-level version of df→rows conversion used by /cp-preview.
    Returns (headers_list, rows_list_of_dicts).
    """
    headers = [str(c).strip() for c in df.columns.tolist()]
    rows: List[Dict] = []
    for _, row in df.iterrows():
        d: Dict[str, str] = {}
        for h, val in zip(headers, row):
            d[h] = "" if (val is None or str(val).strip().lower() in ("nan", "none", "")) else str(val).strip()
        rows.append(d)
    return headers, rows


def _read_all_sheets(raw_bytes: bytes, engine: str) -> tuple:
    """
    Read all non-chart sheets from an Excel file and return the best data sheet.

    Sheet filtering rules:
    - SKIP: sheets whose name contains 'chart', 'graph', 'pivot', 'legend', 'index'
    - PREFER: sheets whose name contains 'data', 'survey', 'readings', 'cp', 'cathodic'
    - FALLBACK: first sheet if no preferred found

    Returns (combined_df, sheets_info_dict).
    """
    import pandas as pd

    SKIP_KW  = ["chart", "graph", "pivot", "legend", "index", "cover", "contents"]
    PREFER_KW = ["data", "survey", "readings", "results", "cp", "cathodic", "cis", "dcvg"]

    xf = pd.ExcelFile(io.BytesIO(raw_bytes), engine=engine)
    all_names = xf.sheet_names

    valid   = [n for n in all_names if not any(k in n.lower() for k in SKIP_KW)]
    preferred = [n for n in valid    if any(k in n.lower() for k in PREFER_KW)]
    targets = preferred if preferred else (valid if valid else all_names[:1])

    dfs = []
    for name in targets:
        try:
            df = pd.read_excel(xf, sheet_name=name, dtype=str, header=None)
            dfs.append(df)
        except Exception as e:
            logger.warning(f"⚠ Sheet '{name}' skipped: {e}")

    if not dfs:
        df_fallback = pd.read_excel(xf, sheet_name=0, dtype=str, header=None)
        dfs = [df_fallback]

    combined = dfs[0] if len(dfs) == 1 else __import__('pandas').concat(dfs, ignore_index=True)
    sheets_info = {
        "all_sheets": all_names,
        "sheets_skipped": [n for n in all_names if n not in targets],
        "sheets_processed": targets,
    }
    logger.info(f"📑 Sheets: total={len(all_names)}, processed={targets}, skipped={[n for n in all_names if n not in targets]}")
    return combined, sheets_info


_TS_FORMATS = [
    "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M",          # ISO datetime with/without seconds
    "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%SZ",       # ISO 8601
    "%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%MZ",             # ISO 8601 no-seconds
    "%Y-%m-%d",                                        # ISO date only
    "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M",            # EU datetime
    "%d/%m/%Y", "%d-%m-%Y",                            # EU date
    "%m/%d/%Y %H:%M:%S", "%m/%d/%Y",                  # US date
    "%Y/%m/%d %H:%M:%S", "%Y/%m/%d",                  # JP date
    "%d %b %Y", "%d %B %Y",                           # e.g. "15 Mar 2024"
    "%b %d %Y", "%B %d %Y",                           # e.g. "Mar 15 2024"
]

def _parse_ts(s: str) -> datetime:
    s = s.strip()
    # Handle Excel serial date numbers
    try:
        serial = float(s)
        if 20000 < serial < 100000:
            from datetime import date as _date, timedelta as _td
            origin = _date(1900, 1, 1)
            dt = datetime.combine(origin + _td(days=int(serial) - 2),
                                  datetime.min.time())
            return dt.replace(tzinfo=timezone.utc)
    except ValueError:
        pass
    for fmt in _TS_FORMATS:
        try:
            return datetime.strptime(s, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    raise ValueError(f"صيغة تاريخ غير معروفة: '{s}'")


# ─── Background pipeline runner ───────────────────────────────────────────────

async def _run_pipeline_for_asset(asset_id: str, type_code: str):
    """
    Background task: run degradation engine → inline risk calculation.
    Uses asset_service credentials for both engines.
    """
    import json as _json

    # ── Step 1: degradation engine (psycopg2 sync → thread executor) ──────────
    def _run_degradation_sync():
        import psycopg2
        conn = psycopg2.connect(
            host="localhost", port=5433, dbname="digital_employees",
            user="asset_service", password="AssetIntel2026!SecurePass#AI"
        )
        conn.autocommit = False
        try:
            from degradation_engine import compute_degradation_for_asset
            result_id = compute_degradation_for_asset(asset_id, type_code, conn)
            conn.commit()
            return result_id
        except Exception as exc:
            conn.rollback()
            raise exc
        finally:
            conn.close()

    try:
        loop = asyncio.get_event_loop()
        analysis_id = await loop.run_in_executor(None, _run_degradation_sync)
        logger.info(f"✓ Degradation engine: asset={asset_id[:8]} type={type_code} id={analysis_id}")
    except Exception as exc:
        logger.warning(f"⚠ Degradation engine failed for {asset_id[:8]}/{type_code}: {exc}")
        return

    # ── Step 2: risk calculation (async, using router's own pool) ─────────────
    await asyncio.sleep(0.3)
    try:
        pool = await get_pool()
        async with pool.acquire() as conn:
            # Fetch latest degradation analysis for this asset
            analysis = await conn.fetchrow("""
                SELECT rle_min_years, rle_max_years, degradation_rate,
                       data_completeness_score, is_accelerating
                FROM asset_intelligence.asset_degradation_analysis_results
                WHERE asset_id = $1 AND is_current = TRUE
                ORDER BY analysis_timestamp DESC LIMIT 1
            """, asset_id)

            if not analysis:
                logger.warning(f"⚠ No analysis results found yet for {asset_id[:8]}")
                return

            rle_mid = float((float(analysis["rle_min_years"] or 0) +
                             float(analysis["rle_max_years"] or 0)) / 2.0)
            if rle_mid <= 0:
                rle_mid = 0.1
            deg_rate = float(analysis["degradation_rate"] or 0.02)
            confidence = float(analysis["data_completeness_score"] or 75.0)

            # Fetch criticality (public schema) — fallback to defaults if missing
            crit = await conn.fetchrow("""
                SELECT criticality_score, criticality_category
                FROM public.criticality_profiles
                WHERE asset_id = $1
                ORDER BY last_assessed_at DESC LIMIT 1
            """, asset_id)
            crit_score = float(crit["criticality_score"]) if crit else 50.0
            crit_cat   = crit["criticality_category"]     if crit else "MEDIUM"

            # Calculate PoF per horizon using exponential model: PoF = 1 - exp(-t / RLE)
            def _pof(rle: float, t: int, dr: float, conf: float) -> tuple:
                lam = 1.0 / max(rle, 0.1)
                if dr > 0.05:
                    lam *= (1.0 + dr)
                pof = 1.0 - math.exp(-lam * t)
                pof = max(0.01, min(0.98, pof))
                if conf < 70:
                    pof = min(pof * (1 + (70 - conf) / 200), 0.98)
                unc = (1 - conf / 100) * pof * 0.3
                return (pof, max(0.01, pof - unc), min(0.98, pof + unc))

            # Mark previous risk assessments for this asset as not current
            await conn.execute("""
                UPDATE asset_intelligence.asset_risk_assessment
                SET is_current = FALSE
                WHERE asset_id = $1
            """, asset_id)

            for horizon in [1, 3, 5]:
                pof_med, pof_min, pof_max = _pof(rle_mid, horizon, deg_rate, confidence)
                risk_score = crit_score * pof_med
                risk_cls = (
                    "EXTREME"  if risk_score >= 70 or (pof_med > 0.9 and crit_score >= 60) else
                    "HIGH"     if risk_score >= 45 else
                    "MODERATE" if risk_score >= 20 else
                    "LOW"
                )
                notes = (f"pipeline_trigger | RLE={rle_mid:.1f}y | "
                         f"rate={deg_rate*100:.1f}%/yr | conf={confidence:.0f}%")
                await conn.execute("""
                    INSERT INTO asset_intelligence.asset_risk_assessment (
                        asset_id, time_horizon_years,
                        risk_score, risk_classification,
                        criticality_score, criticality_classification,
                        probability_of_failure, pof_min, pof_max,
                        risk_score_min, risk_score_max,
                        degradation_rate, rle_min_years, rle_max_years,
                        calculation_method, calculation_notes,
                        pof_calculation_method, is_current,
                        calculated_by, calculation_trigger
                    ) VALUES (
                        $1,$2,$3,$4,$5,$6,$7,$8,$9,$10,
                        $11,$12,$13,$14,$15,$16,$17,$18,$19,$20
                    )
                """,
                    asset_id, horizon,
                    round(risk_score, 4), risk_cls,
                    round(crit_score, 4), crit_cat,
                    round(pof_med, 6), round(pof_min, 6), round(pof_max, 6),
                    round(crit_score * pof_min, 4), round(crit_score * pof_max, 4),
                    round(deg_rate, 6),
                    round(float(analysis["rle_min_years"] or rle_mid * 0.9), 4),
                    round(float(analysis["rle_max_years"] or rle_mid * 1.1), 4),
                    "EXPONENTIAL_POF", notes, "EXPONENTIAL", True,
                    "corrosion_router_pipeline", "UPLOAD_PIPELINE"
                )

        logger.info(f"✓ Risk engine: asset={asset_id[:8]} — 3 horizons written")
    except Exception as exc:
        logger.warning(f"⚠ Risk engine failed for {asset_id[:8]}: {exc}")


# ─── Table check (corrosion_yearly_dataset lives in analytics schema) ─────────

async def ensure_tables():
    """No-op: tables are pre-created in analytics schema by migration."""
    pass


def _get_tenant_code_from_context() -> str:
    """Extract tenant code from request context — fallback to 'DEFAULT'."""
    try:
        from starlette_context import context
        return context.get("tenant_code") or "DEFAULT"
    except Exception:
        return "DEFAULT"


# ─── CP Survey Auto-Detection Helpers ────────────────────────────────────────

# CP Survey field signatures: (canonical_name, aliases_lowercase, score_weight)
_CP_SIGNATURE: List[tuple] = [
    ("distance",          ["distance", "dist", "chainage", "km_point_m", "ref#", "ref", "refno", "position_m", "meter", "point_no"], 3),
    ("natural_potential", ["natural potential", "nat potential", "natural pot", "np", "nat_pot"], 3),
    ("as_found",          ["as found", "as-found", "asfound", "af", "as_found"], 3),
    ("time",              ["time", "survey time", "hh:mm", "timestamp"], 2),
    ("as_left",           ["as left", "as-left", "asleft", "al", "as_left"], 2),
    ("shift",             ["shift", "potential shift", "ps", "shift_mv"], 2),
    ("on_potential",      ["on potential", "on-potential", "on pot", "on_pot", "on"], 1),
    ("off_potential",     ["off potential", "off-potential", "off pot", "off_pot", "off"], 1),
    ("instant_off",       ["instant off", "inst off", "instant_off", "io"], 1),
    ("pipe_to_soil",      ["pipe to soil", "p/s", "pipe/soil", "pts"], 1),
    ("status",            ["status", "on/off", "type", "reading type"], 1),
    ("code",              ["code", "location code", "loc code", "loc_code"], 1),
]

_CP_CANONICAL_MAP: Dict[str, str] = {
    "distance":          "chainage_distance",
    "natural_potential": "natural_potential",
    "as_found":          "as_found",
    "as_left":           "as_left",
    "shift":             "shift_value",
    "on_potential":      "on_potential",
    "off_potential":     "off_potential",
    "instant_off":       "instant_off",
    "pipe_to_soil":      "pipe_to_soil",
    "time":              "measurement_time",
    "status":            "status_field",
    "code":              "location_code",
}


def _detect_cp_survey_signature(headers: List[str], rows: List[Dict]) -> Dict:
    """
    Detect if the file is a CP (Cathodic Protection) survey.
    Returns detection metadata: confidence, detected fields, column mapping.
    """
    import re as _re
    headers_lower = [h.strip().lower() for h in headers]
    detected: Dict[str, str] = {}   # canonical_name → actual_header
    score = 0

    for field, aliases, weight in _CP_SIGNATURE:
        for alias in aliases:
            for i, hl in enumerate(headers_lower):
                if alias == hl or alias in hl or hl in alias:
                    detected[field] = headers[i]
                    score += weight
                    break
            if field in detected:
                break

    # Scan first 20 rows for HH:MM:SS time patterns → extra confidence
    time_pattern = _re.compile(r'^\d{1,2}:\d{2}(:\d{2})?$')
    for row in rows[:20]:
        for val in row.values():
            if val and time_pattern.match(str(val).strip()):
                if "time" not in detected:
                    score += 2
                break

    # CP Survey requires at minimum: distance + one potential column
    has_distance = "distance" in detected
    has_potential = any(f in detected for f in ["natural_potential", "as_found", "shift", "on_potential", "off_potential"])
    is_cp = (has_distance and has_potential) or score >= 6
    confidence = min(1.0, score / 10.0)

    # Build column_map: db_column → actual_header
    col_map: Dict[str, str] = {}
    for field, actual_h in detected.items():
        db_col = _CP_CANONICAL_MAP.get(field, field)
        col_map[db_col] = actual_h

    return {
        "is_cp_survey": is_cp,
        "confidence": round(confidence, 2),
        "score": score,
        "detected_fields": list(detected.keys()),
        "column_map": col_map,          # db_column → actual_header
        "detected_column_map": detected,  # canonical → actual_header
    }


def _extract_cp_survey_date(df_raw) -> str | None:
    """
    Scan metadata rows above the header for a survey date.
    Returns ISO date string or None.
    """
    import re as _re
    date_patterns = [
        _re.compile(r'(\d{4}[-/]\d{2}[-/]\d{2})'),           # 2025-06-15
        _re.compile(r'(\d{2}[-/]\d{2}[-/]\d{4})'),           # 15/06/2025
        _re.compile(r'(\d{1,2}\s+\w+\s+\d{4})'),            # 15 June 2025
    ]
    scan_limit = min(20, len(df_raw))
    for i in range(scan_limit):
        for val in df_raw.iloc[i]:
            cell = str(val).strip()
            for pat in date_patterns:
                m = pat.search(cell)
                if m:
                    raw = m.group(1)
                    try:
                        from datetime import datetime as _dt
                        for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%d-%m-%Y"):
                            try:
                                return _dt.strptime(raw, fmt).date().isoformat()
                            except ValueError:
                                continue
                    except Exception:
                        pass
    return None


def _safe_float(val) -> float | None:
    """Convert value to float, return None on failure."""
    if val is None:
        return None
    try:
        s = str(val).strip().replace(",", ".")
        if s in ("", "nan", "none", "-", "n/a", "#n/a"):
            return None
        return float(s)
    except (ValueError, TypeError):
        return None


async def _insert_cp_survey_data(
    conn,
    rows: List[Dict],
    detection: Dict,
    survey_date_str: str | None,
    pipeline_id: str | None,
    filename: str,
    tenant_code: str,
    upload_id: str | None,
) -> Dict:
    """
    Insert detected CP survey into cp_survey_sessions + cp_survey_points.
    Returns insert stats dict.
    """
    import re as _re
    from datetime import date as _date, time as _time, datetime as _datetime, timedelta as _td
    from datetime import timezone as _tz

    col_map = detection["column_map"]  # db_column → actual_header
    detected_fields = detection["detected_fields"]

    def _get_col(row: Dict, db_col: str):
        actual = col_map.get(db_col)
        if actual:
            return row.get(actual, "")
        return ""

    # Determine distance range
    distances = []
    dist_header = col_map.get("chainage_distance")
    if dist_header:
        for row in rows:
            v = _safe_float(row.get(dist_header, ""))
            if v is not None:
                distances.append(v)
    start_dist = min(distances) if distances else None
    end_dist   = max(distances) if distances else None

    # Survey date
    survey_date = None
    if survey_date_str:
        try:
            survey_date = _date.fromisoformat(survey_date_str)
        except ValueError:
            pass

    # Insert session
    session_id = await conn.fetchval("""
        INSERT INTO asset_intelligence.cp_survey_sessions
            (tenant_code, upload_id, file_name, survey_date, pipeline_id,
             start_distance, end_distance, total_points)
        VALUES ($1, $2::uuid, $3, $4, $5, $6, $7, $8)
        RETURNING session_id
    """,
        tenant_code,
        upload_id,
        filename,
        survey_date,
        pipeline_id,
        start_dist,
        end_dist,
        len(rows),
    )

    # Base datetime for combining date+time
    base_dt = _datetime(survey_date.year, survey_date.month, survey_date.day, tzinfo=_tz.utc) \
        if survey_date else _datetime(2000, 1, 1, tzinfo=_tz.utc)

    time_pattern = _re.compile(r'^(\d{1,2}):(\d{2})(?::(\d{2}))?$')

    inserted  = 0
    skipped   = 0
    errors: List[str] = []

    for idx, row in enumerate(rows):
        try:
            dist_val = _safe_float(_get_col(row, "chainage_distance"))

            # Parse time
            t_raw = str(_get_col(row, "measurement_time")).strip()
            mtime = None
            mts   = None
            m = time_pattern.match(t_raw)
            if m:
                h, mi, s = int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)
                try:
                    mtime = _time(h, mi, s)
                    mts   = base_dt + _td(hours=h, minutes=mi, seconds=s)
                except ValueError:
                    pass

            await conn.execute("""
                INSERT INTO asset_intelligence.cp_survey_points
                    (session_id, point_index, chainage_distance,
                     measurement_time, measurement_timestamp,
                     natural_potential, as_found, as_left, shift_value,
                     on_potential, off_potential, instant_off, pipe_to_soil,
                     status_field, location_code)
                VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15)
            """,
                session_id,
                idx + 1,
                dist_val,
                mtime,
                mts,
                _safe_float(_get_col(row, "natural_potential")),
                _safe_float(_get_col(row, "as_found")),
                _safe_float(_get_col(row, "as_left")),
                _safe_float(_get_col(row, "shift_value")),
                _safe_float(_get_col(row, "on_potential")),
                _safe_float(_get_col(row, "off_potential")),
                _safe_float(_get_col(row, "instant_off")),
                _safe_float(_get_col(row, "pipe_to_soil")),
                str(_get_col(row, "status_field") or "").strip() or None,
                str(_get_col(row, "location_code") or "").strip() or None,
            )
            inserted += 1
        except Exception as e:
            errors.append(f"سطر {idx+2}: {str(e)[:100]}")
            skipped += 1

    # Update total_points
    await conn.execute(
        "UPDATE asset_intelligence.cp_survey_sessions SET total_points=$1 WHERE session_id=$2",
        inserted, session_id
    )

    return {
        "session_id": str(session_id),
        "inserted": inserted,
        "skipped": skipped,
        "errors": errors,
        "start_distance": start_dist,
        "end_distance": end_dist,
        "survey_date": survey_date_str,
    }


# ─── SVY File Analyser ────────────────────────────────────────────────────────

def _analyse_svy_file(raw: bytes, filename: str) -> Dict:
    """
    Inspect a .svy file and return a structured analysis dict.

    Returns a dict with keys:
      file_mode   : 'svy_text' | 'svy_binary' | 'svy_unknown'
      supported   : bool
      delimiter   : str | None          (if text)
      raw_headers : list[str]           (if text)
      rows        : list[dict]          (sample, if text)
      row_count   : int                 (if text)
      gis_usable  : bool
      coord_fields: dict                (semantic → detected column name)
      gis_points  : list[dict]         (geojson-compatible, if gis_usable)
      crs_guess   : str | None
      message_ar  : str
      details     : str
    """
    result: Dict = {
        "file_mode": "svy_unknown",
        "supported": False,
        "delimiter": None,
        "raw_headers": [],
        "rows": [],
        "row_count": 0,
        "gis_usable": False,
        "coord_fields": {},
        "gis_points": [],
        "crs_guess": None,
        "message_ar": "",
        "details": "",
    }

    if not raw:
        result["message_ar"] = "الملف فارغ أو تالف"
        result["details"] = "empty file"
        return result

    # ── 1. Binary / text detection ────────────────────────────────────────────
    sample_bytes = raw[:4096]
    null_count   = sample_bytes.count(b'\x00')
    printable    = sum(1 for b in sample_bytes if 32 <= b < 127 or b in (9, 10, 13))
    printable_ratio = printable / len(sample_bytes) if sample_bytes else 0

    # Known binary magic bytes for common .svy origins
    # Trimble .svy / Job-XML compressed: starts with PK or binary blob
    IS_BINARY = (
        null_count > len(sample_bytes) * 0.02       # >2% nulls → binary
        or printable_ratio < 0.90                   # <90% printable → binary
        or raw[:4] == b'PK\x03\x04'                 # ZIP/OXML container
        or raw[:2] == b'\xff\xfe'                    # UTF-16 LE BOM (some Trimble)
        or raw[:2] == b'\xfe\xff'                    # UTF-16 BE BOM
    )

    if IS_BINARY:
        result["file_mode"] = "svy_binary"
        result["message_ar"] = (
            "الملف بصيغة مساحية خاصة (binary) — غير قابل للقراءة المباشرة حالياً. "
            "يرجى تصديره من برنامج المساحة بصيغة CSV أو DXF أو TXT أو XLSX."
        )
        result["details"] = (
            f"null_count={null_count}, printable_ratio={printable_ratio:.2f}, "
            f"magic={raw[:4].hex()}"
        )
        return result

    # ── 2. Text-based parsing ─────────────────────────────────────────────────
    result["file_mode"] = "svy_text"

    try:
        # Try UTF-8 first, fall back to latin-1
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("latin-1", errors="replace")

        lines = [l for l in text.splitlines() if l.strip()]

        if not lines:
            result["message_ar"] = "الملف نصي لكنه فارغ"
            result["details"] = "no non-empty lines"
            return result

        # Detect delimiter from first non-comment line
        sample_line = next((l for l in lines if not l.startswith(("#", "!", ";", "/"))), lines[0])
        tab_c   = sample_line.count("\t")
        comma_c = sample_line.count(",")
        semi_c  = sample_line.count(";")
        space_c = len(sample_line.split()) - 1

        if tab_c >= 2:
            delim = "\t"
        elif comma_c >= 2:
            delim = ","
        elif semi_c >= 2:
            delim = ";"
        elif space_c >= 2:
            delim = r"\s+"     # whitespace-split (fixed-width style)
        else:
            delim = ","        # fallback

        import csv as _csv_mod
        import pandas as _pd

        if delim == r"\s+":
            df = _pd.read_csv(
                io.StringIO(text), sep=r"\s+", comment="#",
                dtype=str, header=None, engine="python",
                on_bad_lines="skip"
            )
            delim_display = "whitespace"
        else:
            df = _pd.read_csv(
                io.StringIO(text), sep=delim, comment="#",
                dtype=str, header=None, engine="python",
                on_bad_lines="skip"
            )
            delim_display = repr(delim)

        if df.empty:
            result["message_ar"] = "تعذّر استخراج بيانات من الملف النصي"
            result["details"] = "pandas returned empty dataframe"
            return result

        # Promote first row to header if it looks like text labels
        first_row = df.iloc[0].fillna("").astype(str)
        looks_like_header = all(
            not _is_numeric_str(v) for v in first_row if v.strip()
        )
        if looks_like_header and len(df) > 1:
            df.columns = [str(v).strip() for v in first_row]
            df = df.iloc[1:].reset_index(drop=True)
        else:
            df.columns = [f"col_{i}" for i in range(len(df.columns))]

        df = df.fillna("")
        headers = list(df.columns)
        sample_rows = df.head(20).to_dict(orient="records")
        row_count = len(df)

        result["supported"]    = True
        result["delimiter"]    = delim_display
        result["raw_headers"]  = headers
        result["rows"]         = sample_rows
        result["row_count"]    = row_count
        result["message_ar"]   = f"تم قراءة الملف بنجاح — {row_count} صف، {len(headers)} عمود"
        result["details"]      = f"delimiter={delim_display}, rows={row_count}, cols={len(headers)}"

        # ── 3. Semantic column detection ──────────────────────────────────────
        coord_map = _detect_svy_coord_columns(headers, sample_rows)
        result["coord_fields"] = coord_map

        # ── 4. GIS-ready output ───────────────────────────────────────────────
        if coord_map.get("x") and coord_map.get("y"):
            points = []
            crs_guess = None
            x_col = coord_map["x"]
            y_col = coord_map["y"]
            z_col = coord_map.get("z")
            id_col = coord_map.get("id")
            code_col = coord_map.get("code")
            dist_col = coord_map.get("distance")

            for _, row in df.iterrows():
                try:
                    xv = float(str(row.get(x_col, "")).replace(",", "."))
                    yv = float(str(row.get(y_col, "")).replace(",", "."))
                except (ValueError, TypeError):
                    continue

                # CRS heuristic: lat/lon range
                if crs_guess is None:
                    if -180 <= xv <= 180 and -90 <= yv <= 90:
                        crs_guess = "EPSG:4326 (WGS84 — inferred from value range)"
                    elif 200000 <= abs(xv) <= 900000:
                        crs_guess = "UTM-projected (easting range — confirm zone)"
                    else:
                        crs_guess = "unknown — please confirm CRS"

                props: Dict = {
                    "x": xv, "y": yv,
                    "nace_standard": "SP0169",
                }
                if z_col and str(row.get(z_col, "")).strip():
                    try:
                        props["elevation"] = float(str(row[z_col]).replace(",", "."))
                    except ValueError:
                        pass
                if id_col:
                    props["point_id"] = str(row.get(id_col, "")).strip()
                if code_col:
                    props["code"] = str(row.get(code_col, "")).strip()
                if dist_col and str(row.get(dist_col, "")).strip():
                    try:
                        props["chainage"] = float(str(row[dist_col]).replace(",", "."))
                    except ValueError:
                        pass

                geom_coords = [xv, yv]
                if "elevation" in props:
                    geom_coords.append(props["elevation"])

                points.append({
                    "type": "Feature",
                    "geometry": {"type": "Point", "coordinates": geom_coords},
                    "properties": props,
                })

            if points:
                result["gis_usable"] = True
                result["gis_points"] = points[:500]   # cap at 500 for preview
                result["crs_guess"]  = crs_guess
                result["message_ar"] += (
                    f" — {len(points)} نقطة جيوديسية مكتشفة"
                    + (f" | إحداثيات: {crs_guess}" if crs_guess else "")
                )

    except Exception as exc:
        result["file_mode"] = "svy_unknown"
        result["supported"] = False
        result["message_ar"] = f"خطأ أثناء قراءة الملف: {str(exc)[:200]}"
        result["details"] = str(exc)[:400]

    return result


def _is_numeric_str(s: str) -> bool:
    """Return True if the string looks like a number (int or float)."""
    try:
        float(s.replace(",", "."))
        return True
    except (ValueError, AttributeError):
        return False


# Column aliases for SVY semantic detection
_SVY_COORD_ALIASES: Dict[str, List[str]] = {
    "id": [
        "pt", "point", "point_id", "pt_id", "id", "name", "no", "num",
        "point no", "point name", "station", "stn", "ref", "reference",
        "رقم", "نقطة", "اسم",
    ],
    "x": [
        "x", "easting", "east", "e", "lon", "longitude", "long",
        "x_coord", "xcoord", "x coord", "x(m)", "easting(m)",
        "إحداثي س", "شرقية",
    ],
    "y": [
        "y", "northing", "north", "n", "lat", "latitude",
        "y_coord", "ycoord", "y coord", "y(m)", "northing(m)",
        "إحداثي ص", "شمالية",
    ],
    "z": [
        "z", "elev", "elevation", "height", "h", "ht", "alt", "altitude",
        "z_coord", "z(m)", "elev(m)", "ground_elev",
        "ارتفاع", "منسوب",
    ],
    "code": [
        "code", "desc", "description", "feature", "type", "class",
        "sym", "symbol", "attribute", "layer",
        "رمز", "وصف", "نوع",
    ],
    "distance": [
        "dist", "distance", "chainage", "chain", "km", "station",
        "chainage_m", "ch", "milepost",
        "مسافة", "كيلومتراج",
    ],
}


def _detect_svy_coord_columns(headers: List[str], rows: List[Dict]) -> Dict[str, str]:
    """
    Map semantic field names to actual column headers found in the SVY file.
    Returns e.g. {'x': 'Easting', 'y': 'Northing', 'z': 'Elev', ...}
    """
    headers_lower = {h.lower().strip(): h for h in headers}
    result: Dict[str, str] = {}

    for sem_key, aliases in _SVY_COORD_ALIASES.items():
        for alias in aliases:
            al_lower = alias.lower().strip()
            if al_lower in headers_lower:
                result[sem_key] = headers_lower[al_lower]
                break

    # Positional fallback for headerless files with ≥3 numeric cols
    if not result and rows:
        numeric_cols = []
        for col in headers:
            vals = [r.get(col, "") for r in rows[:10]]
            numv = sum(1 for v in vals if _is_numeric_str(str(v)))
            if numv >= max(1, len(vals) // 2):
                numeric_cols.append(col)
        if len(numeric_cols) >= 2:
            result["x"] = numeric_cols[0]
            result["y"] = numeric_cols[1]
        if len(numeric_cols) >= 3:
            result["z"] = numeric_cols[2]

    return result


# ─── POST /cp-preview ─────────────────────────────────────────────────────────

@router.post("/cp-preview")
async def cp_survey_preview(
    file: UploadFile = File(...),
    pipeline_id: Optional[str] = Form(None),
):
    """
    Analyse uploaded file for CP Survey patterns WITHOUT inserting data.
    Returns detection metadata: file type, header row, total points,
    distance range, detected series, survey date.
    Frontend uses this to show the auto-detection preview panel.
    """
    await ensure_tables()
    content = await file.read()
    filename = file.filename or "upload"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    UNSUPPORTED = {"dxf", "dwg", "pdf", "doc", "docx", "ppt", "pptx",
                   "shp", "gpx", "kml", "geojson", "dat", "bin", "prn"}
    if ext in UNSUPPORTED:
        return {"is_cp_survey": False, "confidence": 0, "reason": f"unsupported format: .{ext}"}

    # ── SVY files: route to dedicated analyser ────────────────────────────────
    if ext == "svy":
        svy = _analyse_svy_file(content, filename)
        return {
            "is_cp_survey":      False,
            "confidence":        0,
            "file_type":         "svy",
            "svy_mode":          svy["file_mode"],
            "svy_supported":     svy["supported"],
            "svy_delimiter":     svy["delimiter"],
            "detected_fields":   svy["raw_headers"],
            "sample_rows":       svy["rows"][:5],
            "row_count":         svy["row_count"],
            "gis_usable":        svy["gis_usable"],
            "coord_fields":      svy["coord_fields"],
            "gis_points":        svy["gis_points"][:10],  # preview only
            "crs_guess":         svy["crs_guess"],
            "message_ar":        svy["message_ar"],
            "details":           svy["details"],
            "reason":            svy["file_mode"],
        }

    # ── Parse the file (same logic as upload endpoint) ────────────────────────
    raw = content
    rows: List[Dict] = []
    raw_headers: List[str] = []
    cleaning_report: Dict = {}
    engine_used = "unknown"
    df_raw_for_date = None  # keep for survey-date extraction

    try:
        import pandas as _pd

        if ext == "csv":
            text = raw.decode("utf-8-sig", errors="replace")
            sample = text[:2048]
            delimiter = "\t" if sample.count("\t") > sample.count(",") else \
                        ";" if sample.count(";") > sample.count(",") else ","
            engine_used = f"csv(delimiter='{delimiter}')"
            # Pre-scan to find max column count (handles files with metadata rows)
            import csv as _csv_mod
            max_fields = 1
            for line in text.split('\n')[:50]:
                try:
                    row = next(_csv_mod.reader([line], delimiter=delimiter))
                    if len(row) > max_fields:
                        max_fields = len(row)
                except Exception:
                    pass
            col_names = list(range(max_fields))
            try:
                df_raw_for_date = _pd.read_csv(
                    io.StringIO(text), sep=delimiter, dtype=str,
                    header=None, names=col_names, keep_default_na=False, engine="python"
                )
            except Exception:
                df_raw_for_date = _pd.DataFrame()
            df_clean, cleaning_report = _auto_clean_df(df_raw_for_date)
            raw_headers, rows = _df_to_rows_preview(df_clean)

        elif ext in ("xlsx", "xls"):
            eng = "openpyxl" if ext == "xlsx" else "xlrd"
            engine_used = eng
            df_sheets = _pd.read_excel(io.BytesIO(raw), sheet_name=None, engine=eng, header=None)
            # pick first non-chart sheet as primary
            chosen_df = None
            for sh_name, sh_df in df_sheets.items():
                if "chart" not in sh_name.lower():
                    if df_raw_for_date is None:
                        df_raw_for_date = sh_df
                    if chosen_df is None:
                        chosen_df = sh_df
            if chosen_df is None and df_sheets:
                chosen_df = list(df_sheets.values())[0]
            if chosen_df is not None:
                df_clean, cleaning_report = _auto_clean_df(chosen_df)
                raw_headers, rows = _df_to_rows_preview(df_clean)
                cleaning_report["sheets_processed"] = [k for k in df_sheets if "chart" not in k.lower()]
                cleaning_report["sheets_skipped"]   = [k for k in df_sheets if "chart" in k.lower()]
        else:
            return {"is_cp_survey": False, "confidence": 0, "reason": f"unsupported format: .{ext}"}

    except Exception as e:
        return {"is_cp_survey": False, "confidence": 0, "reason": str(e)[:200]}

    if not rows:
        return {"is_cp_survey": False, "confidence": 0, "reason": "empty file"}

    # ── Run CP detection ──────────────────────────────────────────────────────
    detection = _detect_cp_survey_signature(raw_headers, rows)

    # Try to extract survey date from metadata rows
    survey_date_found = None
    if df_raw_for_date is not None:
        survey_date_found = _extract_cp_survey_date(df_raw_for_date)

    # Distance range
    distances = []
    dist_header = detection["column_map"].get("chainage_distance")
    if dist_header:
        for row in rows:
            v = _safe_float(row.get(dist_header, ""))
            if v is not None:
                distances.append(v)

    sample_points = []
    for row in rows[:5]:
        sample_points.append({
            "distance": _safe_float(row.get(dist_header, "")) if dist_header else None,
            "natural_potential": _safe_float(row.get(detection["column_map"].get("natural_potential", ""), "")) if "natural_potential" in detection["column_map"] else None,
            "as_found": _safe_float(row.get(detection["column_map"].get("as_found", ""), "")) if "as_found" in detection["column_map"] else None,
        })

    return {
        "is_cp_survey": detection["is_cp_survey"],
        "confidence": detection["confidence"],
        "score": detection["score"],
        "detected_fields": detection["detected_fields"],
        "column_map": detection["column_map"],
        "all_headers": raw_headers,
        "total_points": len(rows),
        "start_distance": min(distances) if distances else None,
        "end_distance": max(distances) if distances else None,
        "survey_date": survey_date_found,
        "detected_header_row": cleaning_report.get("detected_header_row", 0),
        "sheets_processed": cleaning_report.get("sheets_processed", []),
        "sheets_skipped": cleaning_report.get("sheets_skipped", []),
        "engine_used": engine_used,
        "filename": filename,
        "sample_points": sample_points,
        "pipeline_id": pipeline_id,
    }


# ─── POST /upload ─────────────────────────────────────────────────────────────

@router.post("/upload")
async def upload_observations(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    user_mapping: Optional[str] = Form(None),
    pipeline_id: Optional[str] = Form(None),
    force_cp: Optional[str] = Form(None),
    survey_date: Optional[str] = Form(None),
):
    """
    Upload CSV / XLS / XLSX with corrosion or CP survey observations.
    - user_mapping: JSON {canonical: actual_column} for manual column override.
    - pipeline_id:  optional pipeline UUID/name used as UUID namespace.
    - force_cp:     "true" → skip generic mapping, insert directly as CP Survey.
    - survey_date:  ISO date override for CP survey sessions.
    """
    await ensure_tables()

    filename = file.filename or ""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    # ── Graceful rejection for known unsupported formats ─────────────────────
    UNSUPPORTED = {"dxf", "dwg", "pdf", "doc", "docx", "ppt", "pptx",
                   "shp", "gpx", "kml", "geojson", "dat", "bin", "prn"}
    if ext in UNSUPPORTED:
        raise HTTPException(422, detail={
            "status": "unsupported_format",
            "file_ext": ext,
            "message": f"صيغة .{ext} غير مدعومة مباشرةً.",
            "action": "يرجى تحويل الملف إلى CSV أو XLSX أو XLS ثم إعادة الرفع.",
        })

    # ── SVY files: dedicated analysis path ────────────────────────────────────
    if ext == "svy":
        raw = await file.read()
        svy = _analyse_svy_file(raw, filename)
        if not svy["supported"]:
            raise HTTPException(422, detail={
                "status":                     "svy_binary_detected" if svy["file_mode"] == "svy_binary" else "svy_unknown",
                "supported":                  False,
                "file_type":                  "svy",
                "svy_mode":                   svy["file_mode"],
                "message_ar":                 svy["message_ar"],
                "recommended_export_formats": ["CSV", "DXF", "TXT", "XLSX"],
                "action_ar": (
                    "يرجى فتح الملف في برنامج المساحة (مثل Trimble Access أو WinCAPS) وتصديره بصيغة CSV أو TXT."
                    if svy["file_mode"] == "svy_binary" else
                    "تعذّر قراءة هذا الملف — تحقّق من أن الملف غير تالف."
                ),
                "details": svy["details"],
            })
        # Text-parsed SVY: return structured result (not inserted into DB)
        return {
            "status":            "svy_parsed",
            "processing_status": "success",
            "file_type":         "svy",
            "svy_mode":          svy["file_mode"],
            "filename":          filename,
            "row_count":         svy["row_count"],
            "raw_headers":       svy["raw_headers"],
            "sample_rows":       svy["rows"][:10],
            "delimiter":         svy["delimiter"],
            "coord_fields":      svy["coord_fields"],
            "gis_usable":        svy["gis_usable"],
            "gis_points":        svy["gis_points"],
            "crs_guess":         svy["crs_guess"],
            "message_ar":        svy["message_ar"],
            "recommended_next": (
                "يمكن ربط هذه النقاط بجلسة مسح CP أو عمل فضاء جغرافي GIS"
                if svy["gis_usable"] else
                "تحقّق من أعمدة الملف وحدد كيفية استخدامه مع بيانات الخط"
            ),
            "total_rows":    svy["row_count"],
            "inserted_rows": 0,
            "skipped_rows":  0,
            "failed_rows":   0,
        }

    if ext not in ("csv", "xls", "xlsx"):
        raise HTTPException(422, detail={
            "status": "unsupported_format",
            "file_ext": ext,
            "message": f"الصيغة .{ext} غير مدعومة.",
            "action": "استخدم CSV أو XLS أو XLSX.",
        })

    raw = await file.read()
    logger.info(f"📂 Upload received: {filename} ({len(raw)} bytes, ext={ext})")

    raw_headers: List[str] = []
    rows: List[Dict[str, str]] = []
    engine_used: str = ""
    cleaning_report: Dict = {}

    # ── Magic byte sniff: detect real format regardless of extension ──────────
    def _sniff_ext(data: bytes, declared: str) -> str:
        if data[:4] == b'PK\x03\x04':                    return "xlsx"
        if data[:8] == b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1': return "xls"
        return declared

    effective_ext = _sniff_ext(raw, ext)
    if effective_ext != ext:
        logger.info(f"🔍 Magic-byte override: declared={ext} → actual={effective_ext}")
    ext = effective_ext

    def _df_to_rows(df) -> tuple:
        """Convert pandas DataFrame to (raw_headers, rows) in string form."""
        df.columns = [str(c).strip() for c in df.columns]
        hdrs = list(df.columns)
        result = [
            {
                hdrs[i]: ("" if val is None or (isinstance(val, float) and val != val)
                           else str(val).strip())
                for i, val in enumerate(r)
            }
            for _, r in df.iterrows()
        ]
        return hdrs, result

    if ext == "csv":
        text = raw.decode("utf-8-sig", errors="replace")
        sample = text[:2048]
        delimiter = "\t" if sample.count("\t") > sample.count(",") else \
                    ";" if sample.count(";") > sample.count(",") else ","
        engine_used = f"csv(delimiter='{delimiter}')"
        try:
            import pandas as pd
            import csv as _csv_up
            _max_f = 1
            for _ln in text.split('\n')[:50]:
                try:
                    _r = next(_csv_up.reader([_ln], delimiter=delimiter))
                    if len(_r) > _max_f:
                        _max_f = len(_r)
                except Exception:
                    pass
            df_raw = pd.read_csv(io.StringIO(text), sep=delimiter, dtype=str,
                                 header=None, names=list(range(_max_f)),
                                 keep_default_na=False, engine="python")
            df_clean, cleaning_report = _auto_clean_df(df_raw)
            raw_headers, rows = _df_to_rows(df_clean)
        except Exception:
            # Fallback to stdlib csv (no smart cleaning)
            engine_used = "csv(stdlib)"
            reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
            raw_headers = list(reader.fieldnames or [])
            rows = [dict(r) for r in reader]
            cleaning_report = {"detected_header_row": 0, "columns_removed": [],
                                "rows_cleaned": len(rows), "was_cleaned": False}

    elif ext == "xlsx":
        engine_used = "openpyxl"
        try:
            df_raw, sheets_info = _read_all_sheets(raw, "openpyxl")
            df_clean, cleaning_report = _auto_clean_df(df_raw)
            cleaning_report["sheets"] = sheets_info
            raw_headers, rows = _df_to_rows(df_clean)
        except Exception as exc_xlsx:
            raise HTTPException(400, f"فشل تحليل ملف XLSX: {exc_xlsx}")

    elif ext == "xls":
        engine_used = "xlrd"
        try:
            df_raw, sheets_info = _read_all_sheets(raw, "xlrd")
            df_clean, cleaning_report = _auto_clean_df(df_raw)
            cleaning_report["sheets"] = sheets_info
            raw_headers, rows = _df_to_rows(df_clean)
        except ImportError:
            raise HTTPException(400, "مكتبة xlrd غير متوفرة — شغّل: pip install xlrd==2.0.1")
        except Exception as exc_xls:
            raise HTTPException(400, f"فشل تحليل ملف XLS: {exc_xls}")

    else:
        raise HTTPException(400, "صيغة الملف غير مدعومة — استخدم CSV أو XLS أو XLSX")

    logger.info(f"📊 Parsed+cleaned: {len(rows)} rows | engine={engine_used} | "
                f"header_row={cleaning_report.get('detected_header_row', 0)} | "
                f"headers={raw_headers}")

    if not rows:
        raise HTTPException(422, detail={
            "status": "empty_file",
            "message": "الملف فارغ أو لا يحتوي على بيانات.",
            "action": "تحقق من أن الملف يحتوي على صفوف بيانات فعلية تحت صف العنوان.",
        })

    # ── CP Survey auto-detection ─────────────────────────────────────────────
    cp_detection = _detect_cp_survey_signature(raw_headers, rows)
    is_cp_confirmed = (force_cp or "").lower() == "true"
    is_cp_mode = is_cp_confirmed or cp_detection["is_cp_survey"]

    if is_cp_mode:
        logger.info(f"🔋 CP Survey mode | confidence={cp_detection['confidence']} | fields={cp_detection['detected_fields']}")
        # Extract survey date from file metadata if not provided
        cp_survey_date = survey_date
        if not cp_survey_date and ext in ("xlsx", "xls"):
            try:
                import pandas as _pd
                df_meta_raw = _pd.read_excel(
                    io.BytesIO(raw),
                    sheet_name=None,
                    engine="openpyxl" if ext == "xlsx" else "xlrd",
                    header=None
                )
                for sh_name, sh_df in df_meta_raw.items():
                    if "chart" not in sh_name.lower():
                        cp_survey_date = _extract_cp_survey_date(sh_df)
                        if cp_survey_date:
                            break
            except Exception:
                pass

        tenant_code = _get_tenant_code_from_context()
        pool = await get_pool()
        async with pool.acquire() as conn:
            cp_result = await _insert_cp_survey_data(
                conn=conn,
                rows=rows,
                detection=cp_detection,
                survey_date_str=cp_survey_date,
                pipeline_id=pipeline_id,
                filename=filename,
                tenant_code=tenant_code,
                upload_id=None,
            )

        # Also log to corrosion_file_uploads registry
        import json as _json_cp
        try:
            pool2 = await get_pool()
            async with pool2.acquire() as conn2:
                sheets_proc = cleaning_report.get("sheets", {}).get("processed") or []
                sheets_skip = cleaning_report.get("sheets", {}).get("skipped")   or []
                await conn2.execute("""
                    INSERT INTO asset_intelligence.corrosion_file_uploads
                        (tenant_code, filename, file_type, engine_used,
                         survey_date, pipeline_id,
                         total_rows, inserted_rows, skipped_rows, failed_rows,
                         processing_status, detected_header_row,
                         sheets_processed, sheets_skipped,
                         column_mapping, cleaning_report, error_messages)
                    VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,$17)
                """,
                    tenant_code, filename, "CP_SURVEY", engine_used,
                    cp_survey_date, pipeline_id,
                    len(rows), cp_result["inserted"], cp_result["skipped"], len(cp_result["errors"]),
                    "success" if cp_result["skipped"] == 0 else "partial",
                    cleaning_report.get("detected_header_row", 0),
                    sheets_proc, sheets_skip,
                    _json_cp.dumps(cp_detection["column_map"]),
                    _json_cp.dumps({"detected_fields": cp_detection["detected_fields"], "confidence": cp_detection["confidence"]}),
                    cp_result["errors"][:20] if cp_result["errors"] else [],
                )
        except Exception as reg_err:
            logger.warning(f"⚠ CP registry log failed: {reg_err}")

        return {
            "status": "cp_survey_inserted",
            "file_type": "CP_SURVEY",
            "engine_used": engine_used,
            "session_id": cp_result["session_id"],
            "total_rows": len(rows),
            "inserted": cp_result["inserted"],
            "skipped": cp_result["skipped"],
            "errors": cp_result["errors"][:20],
            "survey_date": cp_survey_date,
            "pipeline_id": pipeline_id,
            "start_distance": cp_result["start_distance"],
            "end_distance": cp_result["end_distance"],
            "detected_fields": cp_detection["detected_fields"],
            "confidence": cp_detection["confidence"],
            "cleaning_report": cleaning_report,
            "sample_rows": rows[:5],
        }

    # ── Column mapping: exact first, then fuzzy ───────────────────────────────
    col_map = _resolve_columns(raw_headers)
    logger.info(f"🗺 Exact mapping: {col_map}")

    # Apply user_mapping overrides (from UI re-submission after mapping_required)
    if user_mapping:
        import json as _json_um
        try:
            user_map_parsed: Dict[str, str] = _json_um.loads(user_mapping)
            col_map.update({k: v for k, v in user_map_parsed.items() if v and v in raw_headers})
            logger.info(f"👤 User mapping applied: {user_map_parsed}")
        except Exception as um_err:
            logger.warning(f"⚠ user_mapping parse error: {um_err}")

    # degradation_type_code is optional — falls back to CP default if absent
    REQUIRED_CANONICAL     = ["asset_id", "measurement_value", "measurement_timestamp"]
    OPTIONAL_WITH_FALLBACK = ["degradation_type_code"]
    ALL_CANONICAL          = REQUIRED_CANONICAL + OPTIONAL_WITH_FALLBACK

    # Determine default type_code from which value alias was matched
    _VAL_ALIAS_TO_TYPE: Dict[str, str] = {
        "natural_potential": "CP_CATHODIC_PROTECTION",
        "potential":         "CP_CATHODIC_PROTECTION",
        "as_found":          "CP_AS_FOUND",
        "as_left":           "CP_AS_LEFT",
        "shift":             "CP_SHIFT",
        "on_potential":      "CP_ON_POTENTIAL",
        "off_potential":     "CP_OFF_POTENTIAL",
        "instant_off":       "CP_INSTANT_OFF",
        "pipe_to_soil":      "CP_PIPE_TO_SOIL",
        "impressed_current": "CP_CURRENT",
        "cp_value":          "CP_CATHODIC_PROTECTION",
    }
    # Find which actual column header matched for measurement_value
    _matched_val_header = (col_map.get("measurement_value") or "").lower().replace(" ", "_")
    _default_type_code  = _VAL_ALIAS_TO_TYPE.get(_matched_val_header, "GENERAL_INSPECTION")

    missing = [c for c in REQUIRED_CANONICAL if c not in col_map]

    # ── If exact match misses something, try fuzzy ────────────────────────────
    if missing:
        fuzzy = _fuzzy_match_columns(raw_headers, missing)
        logger.info(f"🔎 Fuzzy suggestions: {fuzzy}")
        for canonical, best_h in fuzzy.items():
            if canonical not in col_map:
                col_map[canonical] = best_h
        missing = [c for c in REQUIRED_CANONICAL if c not in col_map]

    # ── Still missing → return mapping_required so UI can resolve ─────────────
    if missing:
        suggestions: Dict[str, Any] = {}
        for can in missing:
            aliases = _COL_ALIASES.get(can, [])
            suggestions[can] = {
                "label_ar": {
                    "asset_id": "معرّف الأصل / المسافة",
                    "degradation_type_code": "نوع التدهور / الكود",
                    "measurement_value": "قيمة القياس / الجهد",
                    "measurement_timestamp": "تاريخ/وقت القياس",
                }.get(can, can),
                "known_aliases": aliases[:10],
                "hint": (
                    "في ملفات مسح الحماية الكاثودية: استخدم عمود 'Distance' أو 'Ref#'"
                    if can == "asset_id" else
                    "في ملفات CP: استخدم 'Natural Potential' أو 'Shift'"
                    if can == "measurement_value" else
                    "في ملفات CP: استخدم 'Time' أو 'Date'"
                    if can == "measurement_timestamp" else None
                ),
            }
        raise HTTPException(422, detail={
            "status": "mapping_required",
            "message": "لم يتمكن النظام من التعرف تلقائياً على بعض الأعمدة المطلوبة.",
            "missing_columns": missing,
            "detected_columns": raw_headers,
            "auto_mapped": {k: v for k, v in col_map.items() if k in ALL_CANONICAL},
            "suggestions": suggestions,
            "cleaning_report": cleaning_report,
            "action": "يُرجى تحديد أي عمود يقابل كل حقل مطلوب باستخدام واجهة الربط.",
            "cp_survey_detected": any(h.lower() in ("distance", "ref#", "natural potential",
                                                    "shift", "as found")
                                      for h in raw_headers),
        })

    logger.info(f"✅ Final column mapping: {col_map} | default_type={_default_type_code}")

    def _get(row: Dict, canonical: str) -> str:
        actual = col_map.get(canonical, canonical)
        return row.get(actual, row.get(canonical, "")).strip()

    pool = await get_pool()
    inserted = 0
    errors: List[str] = []
    skipped_dup = 0
    asset_type_pairs: set = set()
    sample_rows: List[Dict] = []

    async with pool.acquire() as conn:
        for idx, row in enumerate(rows, start=2):
            try:
                raw_asset = _get(row, "asset_id")
                type_code = (_get(row, "degradation_type_code").upper()
                             if "degradation_type_code" in col_map else "")
                raw_val   = _get(row, "measurement_value")
                raw_ts    = _get(row, "measurement_timestamp")

                if not raw_asset:
                    errors.append(f"سطر {idx}: asset_id فارغ — تم تخطيه")
                    continue

                # ── Normalize type_code ──────────────────────────────────────
                if not type_code:
                    type_code = _default_type_code
                # Map CP survey numeric/status codes → valid DB type codes
                _CP_CODE_MAP = {
                    "0": "CP_CATHODIC_PROTECTION", "1": "CP_AS_FOUND",
                    "2": "EXTERNAL_CORROSION",     "3": "COATING_DEGRADATION",
                    "ok": "CP_CATHODIC_PROTECTION", "warn": "CP_AS_FOUND",
                    "crit": "EXTERNAL_CORROSION",   "normal": "CP_CATHODIC_PROTECTION",
                    "anomaly": "EXTERNAL_CORROSION","defect": "EXTERNAL_CORROSION",
                }
                if type_code.lower() in _CP_CODE_MAP or type_code.isdigit():
                    type_code = _CP_CODE_MAP.get(type_code.lower(), "CP_CATHODIC_PROTECTION")

                # ── Normalize asset_id → valid UUID ──────────────────────────
                original_location = raw_asset  # preserve original for location_desc
                asset_id = _to_asset_uuid(raw_asset,
                                          pipeline_hint=pipeline_id or filename)

                if raw_val == "":
                    errors.append(f"سطر {idx}: measurement_value فارغ — تم تخطيه")
                    continue
                if not raw_ts:
                    errors.append(f"سطر {idx}: measurement_timestamp فارغ — تم تخطيه")
                    continue

                try:
                    mval = float(raw_val.replace(",", "."))
                except ValueError:
                    errors.append(f"سطر {idx}: قيمة غير رقمية '{raw_val}' — تم تخطيه")
                    continue

                try:
                    ts = _parse_ts(raw_ts)
                except ValueError as e:
                    errors.append(f"سطر {idx}: {e} — تم تخطيه")
                    continue

                conf = (_get(row, "confidence_level") or "B").upper()
                if conf not in ("A", "B", "C", "D", "E"):
                    conf = "B"

                result = await conn.execute("""
                    INSERT INTO asset_intelligence.asset_degradation_observations
                        (asset_id, degradation_type_code, measurement_value,
                         measurement_unit, measurement_timestamp,
                         confidence_level, inspector_name, inspector_company,
                         location_description, measurement_method, created_by)
                    VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,'corrosion_upload_api')
                    ON CONFLICT DO NOTHING
                """,
                    asset_id, type_code, mval,
                    _get(row, "measurement_unit") or "mm",
                    ts, conf,
                    _get(row, "inspector_name") or None,
                    _get(row, "inspector_company") or None,
                    # If asset was identified by distance/chainage, preserve original value
                    _get(row, "location_description") or original_location or None,
                    _get(row, "measurement_method") or None,
                )

                if result == "INSERT 0 1":
                    inserted += 1
                    asset_type_pairs.add((asset_id, type_code))
                    if len(sample_rows) < 5:
                        sample_rows.append({
                            "asset_id": asset_id,
                            "type": type_code,
                            "value": mval,
                            "timestamp": ts.isoformat(),
                            "confidence": conf,
                        })
                else:
                    skipped_dup += 1

            except Exception as e:
                errors.append(f"سطر {idx}: {str(e)[:120]}")

    logger.info(f"✅ Upload complete: {inserted} inserted, {skipped_dup} duplicates, "
                f"{len(errors)} errors from {len(rows)} rows")

    # ── Trigger pg_notify + background pipeline ───────────────────────────────
    if asset_type_pairs:
        async with pool.acquire() as conn:
            import json as _json
            for (aid, tc) in asset_type_pairs:
                try:
                    payload = _json.dumps({
                        "asset_id": aid, "degradation_type_code": tc,
                        "source": "bulk_upload"
                    })
                    await conn.execute(
                        "SELECT pg_notify('degradation_observation_inserted', $1)", payload
                    )
                except Exception:
                    pass

        for (aid, tc) in asset_type_pairs:
            background_tasks.add_task(_run_pipeline_for_asset, aid, tc)

    # ── Log file upload to registry ───────────────────────────────────────────
    import json as _json_reg
    _tenant_code = _get_tenant_code_from_context()
    _upload_response = {
        "success": True,
        "status": "success",
        "filename": filename,
        "file_type": ext,
        "engine_used": engine_used,
        "total_rows": len(rows),
        "inserted": inserted,
        "skipped": skipped_dup + (len(rows) - inserted - skipped_dup),
        "rows_processed": inserted,
        "rows_failed": len(errors),
        "errors": errors[:20],
        "sample_rows": sample_rows,
        "triggered_analysis": list(asset_type_pairs),
        "pipeline_triggered": len(asset_type_pairs) > 0,
        "column_mapping": {k: v for k, v in col_map.items() if k in REQUIRED_CANONICAL},
        "cleaning_report": cleaning_report,
    }
    try:
        from datetime import date as _date
        _survey_date = None
        if sample_rows:
            try:
                _survey_date = _date.fromisoformat(sample_rows[0]["timestamp"][:10])
            except Exception:
                pass
        _col_map_json = _json_reg.dumps({k: v for k, v in col_map.items() if k in REQUIRED_CANONICAL})
        _sheets_proc = cleaning_report.get("sheets", {}).get("sheets_processed") or []
        _sheets_skip = cleaning_report.get("sheets", {}).get("sheets_skipped") or []
        _pool_reg = await get_pool()
        async with _pool_reg.acquire() as _conn_reg:
            await _conn_reg.execute("""
                INSERT INTO asset_intelligence.corrosion_file_uploads
                    (tenant_code, filename, file_type, engine_used, survey_date,
                     pipeline_id, total_rows, inserted_rows, skipped_rows, failed_rows,
                     processing_status, detected_header_row, sheets_processed, sheets_skipped,
                     column_mapping, cleaning_report, sample_rows, error_messages)
                VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15::jsonb,$16::jsonb,$17::jsonb,$18)
            """,
                _tenant_code, filename, ext, engine_used, _survey_date,
                pipeline_id, len(rows), inserted,
                skipped_dup + (len(rows) - inserted - skipped_dup), len(errors),
                "partial" if errors else "success",
                cleaning_report.get("detected_header_row"),
                _sheets_proc, _sheets_skip,
                _col_map_json,
                _json_reg.dumps(cleaning_report),
                _json_reg.dumps(sample_rows),
                errors[:20] if errors else [],
            )
    except Exception as _reg_err:
        logger.warning(f"Could not log upload to registry: {_reg_err}")

    return _upload_response


# ─── POST /observations ───────────────────────────────────────────────────────

@router.post("/observations")
async def add_observation(obs: ObservationIn):
    """Add a single corrosion observation manually"""
    await ensure_tables()

    try:
        ts = datetime.fromisoformat(obs.measurement_timestamp.replace("Z", "+00:00"))
    except Exception:
        raise HTTPException(400, f"صيغة التاريخ غير صحيحة: {obs.measurement_timestamp}")

    if obs.confidence_level not in ("A", "B", "C", "D", "E"):
        raise HTTPException(400, "مستوى الثقة يجب أن يكون: A, B, C, D, أو E")

    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO asset_intelligence.asset_degradation_observations
                (asset_id, degradation_type_code, measurement_value,
                 measurement_unit, measurement_timestamp, confidence_level,
                 inspector_name, inspector_company, location_description,
                 measurement_method, created_by)
            VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,'manual_entry')
            RETURNING observation_id, created_at
        """,
            obs.asset_id, obs.degradation_type_code, obs.measurement_value,
            obs.measurement_unit, ts, obs.confidence_level,
            obs.inspector_name, obs.inspector_company,
            obs.location_description, obs.measurement_method,
        )

        import json as _json
        payload = _json.dumps({
            "asset_id": obs.asset_id,
            "degradation_type_code": obs.degradation_type_code,
            "observation_id": str(row["observation_id"]),
        })
        await conn.execute("SELECT pg_notify('degradation_observation_inserted', $1)", payload)

    return {
        "status": "inserted",
        "observation_id": str(row["observation_id"]),
        "created_at": row["created_at"].isoformat(),
    }


# ─── GET /assets ──────────────────────────────────────────────────────────────

@router.get("/assets")
async def list_corrosion_assets(
    status: Optional[str] = Query(None, description="NORMAL|WARNING|CRITICAL|ALREADY_FAILED"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """List assets that have degradation analysis results"""
    await ensure_tables()
    pool = await get_pool()
    async with pool.acquire() as conn:
        where = "WHERE a.is_current = TRUE"
        params: list = []
        if status:
            params.append(status)
            where += f" AND a.rle_status = ${len(params)}"

        rows = await conn.fetch(f"""
            SELECT
                a.asset_id,
                a.degradation_type_code,
                a.rle_status,
                a.rle_min_years,
                a.rle_max_years,
                a.degradation_rate,
                a.r_squared,
                a.is_accelerating,
                a.acceleration_magnitude,
                a.current_value,
                a.failure_threshold,
                a.confidence_level,
                a.data_completeness_score,
                a.analysis_timestamp,
                a.next_recommended_inspection,
                a.observations_used,
                r.risk_score,
                r.risk_classification,
                r.probability_of_failure
            FROM asset_intelligence.asset_degradation_analysis_results a
            LEFT JOIN asset_intelligence.asset_risk_assessment r
                ON r.asset_id = a.asset_id
                AND r.time_horizon_years = 1
                AND r.is_current = TRUE
            {where}
            ORDER BY
                CASE a.rle_status
                    WHEN 'ALREADY_FAILED' THEN 0
                    WHEN 'CRITICAL' THEN 1
                    WHEN 'WARNING' THEN 2
                    WHEN 'NORMAL' THEN 3
                    ELSE 4
                END,
                r.risk_score DESC NULLS LAST
            LIMIT ${len(params)+1} OFFSET ${len(params)+2}
        """, *params, limit, offset)

        total = await conn.fetchval(f"""
            SELECT COUNT(*) FROM asset_intelligence.asset_degradation_analysis_results a
            {where}
        """, *params)

        return {
            "total": total,
            "assets": [dict(r) for r in rows],
        }


# ─── GET /analysis/{asset_id} ─────────────────────────────────────────────────

@router.get("/analysis/{asset_id}")
async def get_analysis(asset_id: str):
    """Get all current degradation analysis for an asset"""
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT * FROM asset_intelligence.asset_degradation_analysis_results
            WHERE asset_id = $1 AND is_current = TRUE
            ORDER BY degradation_type_code
        """, asset_id)
        if not rows:
            return {"asset_id": asset_id, "analyses": []}
        return {"asset_id": asset_id, "analyses": [dict(r) for r in rows]}


# ─── GET /risk/{asset_id} ─────────────────────────────────────────────────────

@router.get("/risk/{asset_id}")
async def get_risk(asset_id: str):
    """Get multi-horizon risk assessments for an asset"""
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT * FROM asset_intelligence.asset_risk_assessment
            WHERE asset_id = $1 AND is_current = TRUE
            ORDER BY time_horizon_years ASC
        """, asset_id)
        return {"asset_id": asset_id, "risk": [dict(r) for r in rows]}


# ─── GET /observations/{asset_id} ────────────────────────────────────────────

@router.get("/observations/{asset_id}")
async def get_observations(
    asset_id: str,
    degradation_type: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=1000),
):
    """Get observation history for an asset"""
    pool = await get_pool()
    async with pool.acquire() as conn:
        if degradation_type:
            rows = await conn.fetch("""
                SELECT observation_id, measurement_value, measurement_timestamp,
                       degradation_type_code, confidence_level, is_anomaly,
                       inspector_name, location_description
                FROM asset_intelligence.asset_degradation_observations
                WHERE asset_id = $1 AND degradation_type_code = $2
                ORDER BY measurement_timestamp ASC
                LIMIT $3
            """, asset_id, degradation_type, limit)
        else:
            rows = await conn.fetch("""
                SELECT observation_id, measurement_value, measurement_timestamp,
                       degradation_type_code, confidence_level, is_anomaly,
                       inspector_name, location_description
                FROM asset_intelligence.asset_degradation_observations
                WHERE asset_id = $1
                ORDER BY measurement_timestamp ASC
                LIMIT $2
            """, asset_id, limit)

        return {"asset_id": asset_id, "observations": [dict(r) for r in rows]}


# ─── GET /yearly/{asset_id} ───────────────────────────────────────────────────

@router.get("/yearly/{asset_id}")
async def get_yearly(asset_id: str):
    """Get yearly predicted vs actual comparison for an asset"""
    await ensure_tables()
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT year, degradation_type_code, predicted_value,
                   actual_value, error_margin,
                   CASE WHEN predicted_value IS NOT NULL AND predicted_value <> 0
                        THEN ROUND((error_margin / ABS(predicted_value)) * 100, 2)
                        ELSE NULL END AS error_pct,
                   learning_adjustment_factor
            FROM analytics.corrosion_yearly_dataset
            WHERE asset_id = $1
            ORDER BY degradation_type_code, year ASC
        """, asset_id)
        return {"asset_id": asset_id, "yearly": [dict(r) for r in rows]}


# ─── POST /predict/{asset_id} ────────────────────────────────────────────────

@router.post("/predict/{asset_id}")
async def trigger_prediction(asset_id: str, background_tasks: BackgroundTasks):
    """
    Generate next-year prediction for all degradation types of an asset.
    Stored in corrosion_yearly_dataset.
    Also reconciles previous predictions against actual values.
    """
    await ensure_tables()
    pool = await get_pool()

    background_tasks.add_task(_run_prediction_loop, asset_id, pool)
    return {"status": "queued", "asset_id": asset_id}


async def _run_prediction_loop(asset_id: str, pool):
    """Background task: run prediction and learning update for asset"""
    import json as _json
    try:
        async with pool.acquire() as conn:
            # Get all current analyses for this asset
            analyses = await conn.fetch("""
                SELECT degradation_type_code, degradation_rate, current_value,
                       failure_threshold, rle_min_years, rle_max_years,
                       is_accelerating, acceleration_magnitude,
                       r_squared, confidence_level, data_completeness_score
                FROM asset_intelligence.asset_degradation_analysis_results
                WHERE asset_id = $1 AND is_current = TRUE
            """, asset_id)

            current_year = datetime.now().year
            next_year = current_year + 1

            for rec in analyses:
                type_code = rec["degradation_type_code"]
                rate = rec["degradation_rate"]
                current_val = rec["current_value"]

                if rate is None or current_val is None:
                    continue

                # ── Fetch learning weight from history ───────────────────────
                history = await conn.fetch("""
                    SELECT
                        CASE WHEN predicted_value IS NOT NULL AND predicted_value <> 0
                             THEN ROUND((error_margin / ABS(predicted_value)) * 100, 2)
                             ELSE NULL END AS error_pct,
                        learning_adjustment_factor
                    FROM analytics.corrosion_yearly_dataset
                    WHERE asset_id = $1 AND degradation_type_code = $2
                      AND actual_value IS NOT NULL
                    ORDER BY year DESC
                    LIMIT 5
                """, asset_id, type_code)

                # Adjusted rate: average historic error correction
                adjusted_rate = rate
                if history:
                    valid_errs = [float(h["error_pct"]) for h in history if h["error_pct"] is not None]
                    avg_err_pct = sum(valid_errs) / len(valid_errs) if valid_errs else 0
                    adjusted_rate = rate * (1 + avg_err_pct / 100 * 0.3) if avg_err_pct else rate

                predicted = float(current_val) + adjusted_rate  # one year ahead

                # ── Reconcile last year's prediction vs reality ──────────────
                last_year = current_year - 1
                # "actual" = aggregate real observations from last year
                actual_row = await conn.fetchrow("""
                    SELECT AVG(measurement_value)::NUMERIC(12,4) AS avg_val
                    FROM asset_intelligence.asset_degradation_observations
                    WHERE asset_id = $1 AND degradation_type_code = $2
                      AND EXTRACT(YEAR FROM measurement_timestamp) = $3
                """, asset_id, type_code, last_year)

                actual_val = actual_row["avg_val"] if actual_row else None

                # Update last year's row with actual + error
                if actual_val is not None:
                    existing_pred = await conn.fetchval("""
                        SELECT predicted_value FROM analytics.corrosion_yearly_dataset
                        WHERE asset_id = $1 AND degradation_type_code = $2 AND year = $3
                    """, asset_id, type_code, last_year)

                    error_margin = None
                    if existing_pred is not None:
                        error_margin = float(actual_val) - float(existing_pred)

                    await conn.execute("""
                        INSERT INTO analytics.corrosion_yearly_dataset
                            (asset_id, degradation_type_code, year,
                             actual_value, error_margin, updated_at)
                        VALUES ($1, $2, $3, $4, $5, NOW())
                        ON CONFLICT (asset_id, degradation_type_code, year)
                        DO UPDATE SET
                            actual_value = EXCLUDED.actual_value,
                            error_margin = EXCLUDED.error_margin,
                            updated_at   = NOW()
                    """, asset_id, type_code, last_year, actual_val, error_margin)

                # ── Store next-year prediction ───────────────────────────────
                adj_factor = float(history[0]["learning_adjustment_factor"]) if history else 1.0

                await conn.execute("""
                    INSERT INTO analytics.corrosion_yearly_dataset
                        (asset_id, degradation_type_code, year,
                         predicted_value, learning_adjustment_factor, updated_at)
                    VALUES ($1, $2, $3, $4, $5, NOW())
                    ON CONFLICT (asset_id, degradation_type_code, year)
                    DO UPDATE SET
                        predicted_value        = EXCLUDED.predicted_value,
                        learning_adjustment_factor = EXCLUDED.learning_adjustment_factor,
                        updated_at             = NOW()
                """, asset_id, type_code, next_year, predicted, adj_factor)

    except Exception as e:
        logger.error(f"Prediction loop error for {asset_id}: {e}", exc_info=True)


# ─── GET /summary ─────────────────────────────────────────────────────────────

@router.get("/summary")
async def get_summary():
    """Dashboard-level summary: counts by status, top risky assets, recent activity"""
    await ensure_tables()
    pool = await get_pool()
    async with pool.acquire() as conn:
        # Status distribution
        status_rows = await conn.fetch("""
            SELECT rle_status, COUNT(*) AS cnt
            FROM asset_intelligence.asset_degradation_analysis_results
            WHERE is_current = TRUE
            GROUP BY rle_status
        """)

        # Risk distribution
        risk_rows = await conn.fetch("""
            SELECT risk_classification, COUNT(*) AS cnt
            FROM asset_intelligence.asset_risk_assessment
            WHERE is_current = TRUE AND time_horizon_years = 1
            GROUP BY risk_classification
        """)

        # Top 10 critical / high assets
        top_risk = await conn.fetch("""
            SELECT r.asset_id, r.risk_score, r.risk_classification,
                   r.probability_of_failure, r.rle_status, r.rle_min_years,
                   d.degradation_type_code, d.is_accelerating
            FROM asset_intelligence.asset_risk_assessment r
            LEFT JOIN asset_intelligence.asset_degradation_analysis_results d
                ON d.asset_id = r.asset_id AND d.is_current = TRUE
            WHERE r.is_current = TRUE AND r.time_horizon_years = 1
              AND r.risk_classification IN ('EXTREME','HIGH')
            ORDER BY r.risk_score DESC
            LIMIT 10
        """)

        # Latest observations
        latest_obs = await conn.fetch("""
            SELECT asset_id, degradation_type_code, measurement_value,
                   measurement_timestamp, confidence_level
            FROM asset_intelligence.asset_degradation_observations
            ORDER BY created_at DESC
            LIMIT 5
        """)

        # Prediction accuracy (last 3 years)
        accuracy = await conn.fetch("""
            SELECT year,
                   AVG(ABS(
                       CASE WHEN predicted_value IS NOT NULL AND predicted_value <> 0
                            THEN (error_margin / ABS(predicted_value)) * 100
                            ELSE NULL END
                   ))::NUMERIC(6,2) AS avg_error_pct,
                   COUNT(*) AS count
            FROM analytics.corrosion_yearly_dataset
            WHERE actual_value IS NOT NULL AND error_margin IS NOT NULL
              AND predicted_value IS NOT NULL AND predicted_value <> 0
            GROUP BY year
            ORDER BY year DESC
            LIMIT 3
        """)

        total_obs = await conn.fetchval(
            "SELECT COUNT(*) FROM asset_intelligence.asset_degradation_observations"
        )

        return {
            "total_observations": total_obs,
            "status_distribution": {r["rle_status"]: r["cnt"] for r in status_rows},
            "risk_distribution": {r["risk_classification"]: r["cnt"] for r in risk_rows},
            "top_risk_assets": [dict(r) for r in top_risk],
            "latest_observations": [dict(r) for r in latest_obs],
            "prediction_accuracy": [dict(r) for r in accuracy],
        }


# ─── GET /types ───────────────────────────────────────────────────────────────

@router.get("/types")
async def get_degradation_types():
    """Return degradation type catalogue"""
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT type_code, type_name_en, type_name_ar,
                   measurement_unit, measurement_direction,
                   applies_to_asset_types
            FROM asset_intelligence.degradation_types
            WHERE active = TRUE
            ORDER BY type_code
        """)
        return [dict(r) for r in rows]


# ─── CP Survey Endpoints ───────────────────────────────────────────────────────

_CP_RISK_EXPLANATIONS = {
    "PROTECTED":     "الجهد أقل من −850 mV — حماية كاثودية كاملة وفق معيار NACE SP0169",
    "MARGINAL":      "الجهد بين −700 و −850 mV — حماية هامشية، يُوصى بمراجعة نظام CP وفق NACE SP0169",
    "NOT_PROTECTED": "الجهد أعلى من −700 mV — لا توجد حماية كاثودية فعالة، خطر تآكل مباشر — NACE SP0169",
    "UNKNOWN":       "لا توجد بيانات قياس كافية لتحديد حالة الحماية",
}


def _compute_fixed_segments(chart_data: list, segment_size: float) -> list:
    """
    Divide pipeline into fixed-size buckets (e.g. 100 m each).
    Returns list of segment dicts with engineering classification.
    """
    if not chart_data or segment_size <= 0:
        return []
    distances = [p["distance"] for p in chart_data if p["distance"] is not None]
    if not distances:
        return []
    d_min = min(distances)
    d_max = max(distances)

    result = []
    bucket_start = (d_min // segment_size) * segment_size
    while bucket_start <= d_max:
        bucket_end = bucket_start + segment_size
        pts = [p for p in chart_data
               if p["distance"] is not None
               and bucket_start <= p["distance"] < bucket_end]
        if pts:
            np_vals = [p["natural_potential"] for p in pts if p["natural_potential"] is not None]
            sv_vals = [p["shift_value"]       for p in pts if p["shift_value"]       is not None]
            avg_np  = round(sum(np_vals) / len(np_vals), 1) if np_vals else None
            avg_sv  = round(sum(sv_vals) / len(sv_vals), 1) if sv_vals else None

            # Classify bucket by average potential
            status, _, severity = _classify_cp_point(avg_np / 1000.0 if avg_np is not None else None)

            protected_pts     = sum(1 for p in pts if p["protection_status"] == "PROTECTED")
            marginal_pts      = sum(1 for p in pts if p["protection_status"] == "MARGINAL")
            not_protected_pts = sum(1 for p in pts if p["protection_status"] == "NOT_PROTECTED")

            result.append({
                "seg_id":         f"{int(bucket_start)}-{int(bucket_end)}",
                "start_distance": bucket_start,
                "end_distance":   bucket_end,
                "point_count":    len(pts),
                "avg_potential":  avg_np,
                "avg_shift":      avg_sv,
                "classification": status,
                "severity_score": severity,
                "risk_explanation": _CP_RISK_EXPLANATIONS.get(status, ""),
                "protected_pts":     protected_pts,
                "marginal_pts":      marginal_pts,
                "not_protected_pts": not_protected_pts,
                # GIS-ready output
                "gis": {
                    "start_distance": bucket_start,
                    "end_distance":   bucket_end,
                    "risk_level":     status,
                    "severity_score": severity,
                },
            })
        bucket_start = bucket_end
    return result


@router.get("/cp-pipelines")
async def list_cp_pipelines():
    """Return unique pipeline IDs from cp_survey_sessions, with their sessions grouped."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT session_id, file_name, survey_date, pipeline_id,
                      start_distance, end_distance, total_points, created_at
               FROM asset_intelligence.cp_survey_sessions
               ORDER BY pipeline_id NULLS LAST, survey_date ASC NULLS LAST"""
        )
    # Group by pipeline_id
    from collections import defaultdict
    groups: dict = defaultdict(list)
    for r in rows:
        pid = r["pipeline_id"] or "__UNASSIGNED__"
        groups[pid].append({
            "session_id": str(r["session_id"]),
            "file_name": r["file_name"],
            "survey_date": r["survey_date"].isoformat() if r["survey_date"] else None,
            "start_distance": float(r["start_distance"]) if r["start_distance"] is not None else None,
            "end_distance": float(r["end_distance"]) if r["end_distance"] is not None else None,
            "total_points": r["total_points"],
            "created_at": r["created_at"].isoformat() if r["created_at"] else None,
        })
    pipelines = []
    for pid, sessions in groups.items():
        pipelines.append({
            "pipeline_id": None if pid == "__UNASSIGNED__" else pid,
            "display_name": pid if pid != "__UNASSIGNED__" else "خط غير محدد",
            "session_count": len(sessions),
            "sessions": sessions,
            "has_multi_survey": len(sessions) >= 2,
        })
    pipelines.sort(key=lambda p: (p["pipeline_id"] is None, p["display_name"]))
    return {"pipelines": pipelines, "total_sessions": len(rows)}


@router.get("/cp-sessions")
async def list_cp_sessions(pipeline_id: Optional[str] = Query(None)):
    """Return list of all CP survey sessions, optionally filtered by pipeline_id."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        if pipeline_id:
            rows = await conn.fetch(
                """SELECT session_id, tenant_code, upload_id, file_name, survey_date,
                          pipeline_id, start_distance, end_distance, total_points,
                          created_at
                   FROM asset_intelligence.cp_survey_sessions
                   WHERE pipeline_id = $1
                   ORDER BY created_at DESC""",
                pipeline_id
            )
        else:
            rows = await conn.fetch(
                """SELECT session_id, tenant_code, upload_id, file_name, survey_date,
                          pipeline_id, start_distance, end_distance, total_points,
                          created_at
                   FROM asset_intelligence.cp_survey_sessions
                   ORDER BY created_at DESC"""
            )
        sessions = []
        for r in rows:
            sessions.append({
                "session_id": str(r["session_id"]),
                "file_name": r["file_name"],
                "survey_date": r["survey_date"].isoformat() if r["survey_date"] else None,
                "pipeline_id": r["pipeline_id"],
                "start_distance": float(r["start_distance"]) if r["start_distance"] is not None else None,
                "end_distance": float(r["end_distance"]) if r["end_distance"] is not None else None,
                "total_points": r["total_points"],
                "created_at": r["created_at"].isoformat() if r["created_at"] else None,
            })
        return {"sessions": sessions, "count": len(sessions)}


_CP_THRESHOLD_V = -0.850   # Protection threshold in Volts (NACE standard: -850 mV / -0.850 V)
_CP_WEAK_V      = -0.700   # Weak protection start in Volts


def _classify_cp_point(natural_potential) -> tuple:
    """Return (protection_status, risk_level, severity_score 0-10)."""
    if natural_potential is None:
        return "UNKNOWN", "UNKNOWN", 5
    if natural_potential <= _CP_THRESHOLD_V:
        return "PROTECTED", "PROTECTED", 0
    if natural_potential <= _CP_WEAK_V:
        return "MARGINAL", "MARGINAL", 5
    return "NOT_PROTECTED", "NOT_PROTECTED", 10


def _build_segments(points_with_status: list) -> list:
    """Group consecutive points by protection status into segments."""
    if not points_with_status:
        return []
    segments = []
    cur_status = points_with_status[0]["protection_status"]
    seg_start = points_with_status[0]["distance"]
    seg_points = [points_with_status[0]]

    for pt in points_with_status[1:]:
        if pt["protection_status"] == cur_status:
            seg_points.append(pt)
        else:
            potentials = [p["natural_potential"] for p in seg_points if p["natural_potential"] is not None]
            segments.append({
                "start_distance": seg_start,
                "end_distance": seg_points[-1]["distance"],
                "status": cur_status,
                "point_count": len(seg_points),
                "avg_potential": (sum(potentials) / len(potentials)) if potentials else None,
            })
            cur_status = pt["protection_status"]
            seg_start = pt["distance"]
            seg_points = [pt]

    potentials = [p["natural_potential"] for p in seg_points if p["natural_potential"] is not None]
    segments.append({
        "start_distance": seg_start,
        "end_distance": seg_points[-1]["distance"],
        "status": cur_status,
        "point_count": len(seg_points),
        "avg_potential": (sum(potentials) / len(potentials)) if potentials else None,
    })
    return segments


@router.get("/cp-analysis/{session_id}")
async def cp_analysis(
    session_id: str,
    segment_size: float = Query(100.0, ge=10.0, le=5000.0, description="Fixed segment bucket size in meters"),
):
    """Compute full CP survey engineering analysis for a session."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        # Load session metadata
        sess = await conn.fetchrow(
            """SELECT session_id, file_name, survey_date, pipeline_id,
                      start_distance, end_distance, total_points, created_at
               FROM asset_intelligence.cp_survey_sessions
               WHERE session_id = $1""",
            session_id
        )
        if not sess:
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

        # Load all measurement points ordered by distance
        rows = await conn.fetch(
            """SELECT chainage_distance, natural_potential, as_found, shift_value,
                      on_potential, off_potential, instant_off, pipe_to_soil,
                      status_field, location_code, measurement_time
               FROM asset_intelligence.cp_survey_points
               WHERE session_id = $1
               ORDER BY chainage_distance ASC, point_index ASC""",
            session_id
        )

    # Build chart_data with per-point analysis
    chart_data = []
    for r in rows:
        np_v = float(r["natural_potential"]) if r["natural_potential"] is not None else None
        af_v = float(r["as_found"])          if r["as_found"]          is not None else None
        sv   = float(r["shift_value"])       if r["shift_value"]       is not None else None
        prot_status, risk_level, severity = _classify_cp_point(np_v)
        chart_data.append({
            "distance":          float(r["chainage_distance"]) if r["chainage_distance"] is not None else None,
            "natural_potential": round(np_v * 1000, 1) if np_v is not None else None,
            "as_found":          round(af_v * 1000, 1) if af_v is not None else None,
            "shift_value":       round(sv  * 1000, 1) if sv   is not None else None,
            "on_potential":      round(float(r["on_potential"])  * 1000, 1) if r["on_potential"]  is not None else None,
            "off_potential":     round(float(r["off_potential"]) * 1000, 1) if r["off_potential"] is not None else None,
            "protection_status": prot_status,
            "risk_level":        risk_level,
            "severity_score":    severity,
            "risk_explanation":  _CP_RISK_EXPLANATIONS.get(prot_status, ""),
            "status_field":      r["status_field"],
        })

    # Compute statistics
    total = len(chart_data)
    protected     = sum(1 for p in chart_data if p["protection_status"] == "PROTECTED")
    marginal      = sum(1 for p in chart_data if p["protection_status"] == "MARGINAL")
    not_protected = sum(1 for p in chart_data if p["protection_status"] == "NOT_PROTECTED")
    protected_pct     = round(protected     / total * 100, 1) if total else 0
    marginal_pct      = round(marginal      / total * 100, 1) if total else 0
    not_protected_pct = round(not_protected / total * 100, 1) if total else 0

    np_values = [p["natural_potential"] for p in chart_data if p["natural_potential"] is not None]
    sv_values = [p["shift_value"]       for p in chart_data if p["shift_value"]       is not None]

    max_neg_potential = min(np_values) if np_values else None
    avg_shift         = round(sum(sv_values) / len(sv_values), 1) if sv_values else None

    # Consecutive-status segments (for natural break analysis)
    segments = _build_segments(chart_data)
    critical_zones = sum(1 for s in segments if s["status"] == "NOT_PROTECTED" and s["point_count"] >= 3)
    worst_segment = max(
        (s for s in segments if s["status"] == "NOT_PROTECTED"),
        key=lambda s: s["point_count"],
        default=None
    )

    # Fixed-size segment grid (engineering analysis buckets)
    fixed_segments = _compute_fixed_segments(chart_data, segment_size)

    # Manager overall status
    nace_compliant = protected_pct >= 80
    if protected_pct >= 80:
        overall_status  = "GOOD"
        manager_summary = f"NACE SP0169: الحماية الكاثودية فعالة — {protected_pct}% محمية، {marginal_pct}% هامشية، {not_protected_pct}% غير محمية."
        recommendation  = "الاستمرار في برنامج المتابعة الدورية وفق جدول NACE SP0169."
    elif protected_pct >= 50:
        overall_status  = "WARNING"
        manager_summary = f"NACE SP0169: حماية جزئية — {protected_pct}% محمية فقط، {not_protected_pct}% غير محمية، {critical_zones} منطقة حرجة."
        recommendation  = "مراجعة إعدادات نظام الحماية الكاثودية وزيادة التيار في المناطق الهامشية وفق NACE SP0169."
    else:
        overall_status  = "CRITICAL"
        manager_summary = f"NACE SP0169: حماية غير كافية — {not_protected_pct}% غير محمية، {critical_zones} منطقة حرجة تستوجب تدخلاً فورياً."
        recommendation  = "تدخل فوري: فحص وإعادة ضبط منظومة الحماية الكاثودية بالكامل وفق معيار NACE SP0169."

    return {
        "session": {
            "session_id":     str(sess["session_id"]),
            "file_name":      sess["file_name"],
            "survey_date":    sess["survey_date"].isoformat() if sess["survey_date"] else None,
            "pipeline_id":    sess["pipeline_id"],
            "start_distance": float(sess["start_distance"]) if sess["start_distance"] is not None else None,
            "end_distance":   float(sess["end_distance"])   if sess["end_distance"]   is not None else None,
            "total_points":   sess["total_points"],
        },
        "stats": {
            "total_points":           total,
            "protected_count":        protected,
            "marginal_count":         marginal,
            "not_protected_count":    not_protected,
            "protected_pct":          protected_pct,
            "marginal_pct":           marginal_pct,
            "not_protected_pct":      not_protected_pct,
            "critical_zones":         critical_zones,
            "max_negative_potential": max_neg_potential,
            "avg_shift":              avg_shift,
            "worst_segment": {
                "start":  worst_segment["start_distance"],
                "end":    worst_segment["end_distance"],
                "length": worst_segment["point_count"],
            } if worst_segment else None,
        },
        "compliance_summary": {
            "nace_standard":      "SP0169",
            "compliant":          nace_compliant,
            "protected_pct":      protected_pct,
            "marginal_pct":       marginal_pct,
            "not_protected_pct":  not_protected_pct,
            "critical_zones":     critical_zones,
            "notes": (
                "مطابق لمعيار NACE SP0169 — يُوصى بالمتابعة الدورية"
                if nace_compliant else
                "غير مطابق لمعيار NACE SP0169 — يُوصى بإجراءات تصحيحية عاجلة"
            ),
        },
        "data_quality": {
            "confidence_score": round(
                1.0 if total >= 200 else
                0.8 if total >= 100 else
                0.6 if total >= 50  else
                0.4, 2
            ),
            "total_points":      total,
            "missing_potential": sum(1 for p in chart_data if p["natural_potential"] is None),
            "missing_shift":     sum(1 for p in chart_data if p["shift_value"]       is None),
            "anomaly_count":     sum(
                1 for p in chart_data
                if p["natural_potential"] is not None
                and (p["natural_potential"] > 500 or p["natural_potential"] < -5000)
            ),
        },
        "overall_status":    overall_status,
        "manager_summary":   manager_summary,
        "recommendation":    recommendation,
        "risk_explanations": _CP_RISK_EXPLANATIONS,
        "chart_data":        chart_data,
        "segments":          segments,
        "fixed_segments":    fixed_segments,
        "segment_size_used": segment_size,
    }


@router.get("/cp-compare")
async def cp_compare(
    session_a: str = Query(..., description="First (older) session UUID"),
    session_b: str = Query(..., description="Second (newer) session UUID"),
    segment_size: float = Query(100.0, ge=10.0, le=5000.0),
):
    """
    Compare two CP survey sessions on the same pipeline.
    Returns per-segment degradation/improvement and protection-loss zones.
    If same pipeline has < 2 sessions, returns prediction_eligible=False.
    """
    from fastapi import HTTPException as _HTTPException

    pool = await get_pool()
    async with pool.acquire() as conn:
        sess_a = await conn.fetchrow(
            "SELECT session_id, file_name, survey_date, pipeline_id, total_points FROM asset_intelligence.cp_survey_sessions WHERE session_id=$1",
            session_a
        )
        sess_b = await conn.fetchrow(
            "SELECT session_id, file_name, survey_date, pipeline_id, total_points FROM asset_intelligence.cp_survey_sessions WHERE session_id=$1",
            session_b
        )
        if not sess_a or not sess_b:
            raise _HTTPException(404, "إحدى الجلستين أو كلتاهما غير موجودة")

        pts_a = await conn.fetch(
            """SELECT chainage_distance, natural_potential, as_found, shift_value
               FROM asset_intelligence.cp_survey_points WHERE session_id=$1
               ORDER BY chainage_distance ASC, point_index ASC""",
            session_a
        )
        pts_b = await conn.fetch(
            """SELECT chainage_distance, natural_potential, as_found, shift_value
               FROM asset_intelligence.cp_survey_points WHERE session_id=$1
               ORDER BY chainage_distance ASC, point_index ASC""",
            session_b
        )

    def _build_chart(rows):
        out = []
        for r in rows:
            np_v = float(r["natural_potential"]) if r["natural_potential"] is not None else None
            af_v = float(r["as_found"])          if r["as_found"]          is not None else None
            sv   = float(r["shift_value"])        if r["shift_value"]       is not None else None
            status, _, severity = _classify_cp_point(np_v)
            out.append({
                "distance":          float(r["chainage_distance"]) if r["chainage_distance"] is not None else None,
                "natural_potential": round(np_v * 1000, 1) if np_v is not None else None,
                "as_found":          round(af_v * 1000, 1) if af_v is not None else None,
                "shift_value":       round(sv   * 1000, 1) if sv   is not None else None,
                "protection_status": status,
                "severity_score":    severity,
            })
        return out

    chart_a = _build_chart(pts_a)
    chart_b = _build_chart(pts_b)

    segs_a = _compute_fixed_segments(chart_a, segment_size)
    segs_b = _compute_fixed_segments(chart_b, segment_size)

    # Build comparison: merge on seg_id
    map_b = {s["seg_id"]: s for s in segs_b}
    comparison = []
    protection_loss_zones = []

    for seg in segs_a:
        sid = seg["seg_id"]
        other = map_b.get(sid)
        if other:
            delta_potential = None
            if seg["avg_potential"] is not None and other["avg_potential"] is not None:
                delta_potential = round(other["avg_potential"] - seg["avg_potential"], 1)

            # Protection change: was protected in A, not in B → loss
            was_protected      = seg["classification"]   == "PROTECTED"
            now_protected      = other["classification"] == "PROTECTED"
            was_not_protected  = seg["classification"]   == "NOT_PROTECTED"
            now_not_protected  = other["classification"] == "NOT_PROTECTED"

            change = "stable"
            if was_protected and not now_protected:
                change = "protection_loss"
                protection_loss_zones.append({
                    "start_distance":  seg["start_distance"],
                    "end_distance":    seg["end_distance"],
                    "prev_class":      seg["classification"],
                    "curr_class":      other["classification"],
                    "delta_potential": delta_potential,
                })
            elif not was_not_protected and now_not_protected:
                change = "degraded_to_not_protected"
            elif was_not_protected and not now_not_protected:
                change = "improved"
            elif delta_potential is not None and delta_potential <= -50:
                change = "improved"
            elif delta_potential is not None and delta_potential >= 50:
                change = "degraded"

            comparison.append({
                "seg_id":              sid,
                "start_distance":      seg["start_distance"],
                "end_distance":        seg["end_distance"],
                "session_a_avg_mv":    seg["avg_potential"],
                "session_b_avg_mv":    other["avg_potential"],
                "delta_potential_mv":  delta_potential,
                "session_a_class":     seg["classification"],
                "session_b_class":     other["classification"],
                "change":              change,
                "gis": {
                    "start_distance": seg["start_distance"],
                    "end_distance":   seg["end_distance"],
                    "risk_level":     other["classification"],
                    "severity_score": other["severity_score"],
                    "change":         change,
                },
            })

    # Combined overlay chart (merge by nearest distance)
    combined_chart = []
    dist_map_b = {p["distance"]: p for p in chart_b if p["distance"] is not None}
    for p in chart_a:
        if p["distance"] is None:
            continue
        # Find closest point in B within ±5 m
        best_b = None
        for d in [p["distance"], p["distance"] + 0.5, p["distance"] - 0.5]:
            if d in dist_map_b:
                best_b = dist_map_b[d]
                break
        combined_chart.append({
            "distance": p["distance"],
            "np_a": p["natural_potential"],
            "np_b": best_b["natural_potential"] if best_b else None,
        })

    # Prediction eligibility + degradation rate
    same_pipeline = (sess_a["pipeline_id"] == sess_b["pipeline_id"])
    prediction_eligible = same_pipeline
    prediction_note = (
        "يمكن احتساب معدل التدهور لأن كلا المسحين على نفس الخط"
        if prediction_eligible else
        "التنبؤ يحتاج بيانات من أكثر من مسح زمني على نفس الخط"
    )

    # Compute degradation_rate_mv_per_month if both sessions have dates
    degradation_rate_mv_per_month = None
    trend = "stable"
    if sess_a["survey_date"] and sess_b["survey_date"] and prediction_eligible:
        from datetime import date
        d_a = sess_a["survey_date"]
        d_b = sess_b["survey_date"]
        months_apart = max(1, (d_b.year - d_a.year) * 12 + (d_b.month - d_a.month))
        # Average delta across all matched segments
        deltas = [c["delta_potential_mv"] for c in comparison if c["delta_potential_mv"] is not None]
        if deltas:
            avg_delta = sum(deltas) / len(deltas)
            degradation_rate_mv_per_month = round(avg_delta / months_apart, 2)
            if degradation_rate_mv_per_month >= 5:
                trend = "improving"
            elif degradation_rate_mv_per_month >= -5:
                trend = "stable"
            elif degradation_rate_mv_per_month >= -20:
                trend = "degrading"
            else:
                trend = "critical_degradation"

    return {
        "session_a": {
            "session_id": str(sess_a["session_id"]),
            "file_name": sess_a["file_name"],
            "survey_date": sess_a["survey_date"].isoformat() if sess_a["survey_date"] else None,
            "pipeline_id": sess_a["pipeline_id"],
        },
        "session_b": {
            "session_id": str(sess_b["session_id"]),
            "file_name": sess_b["file_name"],
            "survey_date": sess_b["survey_date"].isoformat() if sess_b["survey_date"] else None,
            "pipeline_id": sess_b["pipeline_id"],
        },
        "comparison": comparison,
        "protection_loss_zones": protection_loss_zones,
        "combined_chart": combined_chart,
        "prediction_eligible": prediction_eligible,
        "prediction_note": prediction_note,
        "degradation_rate_mv_per_month": degradation_rate_mv_per_month,
        "trend": trend,
        "segment_size_used": segment_size,
    }




@router.get("/uploads")
async def get_file_uploads(
    limit: int = Query(50, le=200),
    offset: int = Query(0, ge=0),
):
    """Return paginated list of uploaded survey files with metadata."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        # Try reading from corrosion_file_uploads; handle missing rows gracefully
        try:
            rows = await conn.fetch("""
                SELECT upload_id, tenant_code, filename, file_type, engine_used,
                       upload_timestamp, survey_date, pipeline_id,
                       total_rows, inserted_rows, skipped_rows, failed_rows,
                       processing_status, detected_header_row,
                       sheets_processed, sheets_skipped,
                       column_mapping, error_messages
                FROM asset_intelligence.corrosion_file_uploads
                ORDER BY upload_timestamp DESC
                LIMIT $1 OFFSET $2
            """, limit, offset)
            total = await conn.fetchval(
                "SELECT COUNT(*) FROM asset_intelligence.corrosion_file_uploads"
            )
        except Exception as e:
            logger.warning(f"Could not read uploads registry: {e}")
            return {"total": 0, "uploads": []}

        uploads = []
        for r in rows:
            d = dict(r)
            # Convert UUID to string
            d["upload_id"] = str(d["upload_id"])
            # Parse column_mapping JSON string if needed
            if isinstance(d.get("column_mapping"), str):
                import json as _j
                try:
                    d["column_mapping"] = _j.loads(d["column_mapping"])
                except Exception:
                    d["column_mapping"] = {}
            uploads.append(d)
        return {"total": total, "uploads": uploads}


# ─── GET /uploads/{upload_id} — File Detail ───────────────────────────────────

@router.get("/uploads/{upload_id}")
async def get_upload_detail(upload_id: str):
    """Detailed view of a single uploaded file."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        try:
            row = await conn.fetchrow("""
                SELECT *
                FROM asset_intelligence.corrosion_file_uploads
                WHERE upload_id = $1::uuid
            """, upload_id)
        except Exception as e:
            raise HTTPException(404, f"Upload not found: {e}")
        if not row:
            raise HTTPException(404, "Upload not found")

        d = dict(row)
        d["upload_id"] = str(d["upload_id"])
        import json as _j
        for field in ("column_mapping", "cleaning_report", "sample_rows"):
            if isinstance(d.get(field), str):
                try:
                    d[field] = _j.loads(d[field])
                except Exception:
                    pass
        return d


# ─── GET /historical/{pipeline_id} — Multi-year trend ────────────────────────

@router.get("/historical/{pipeline_id}")
async def get_historical_trend(pipeline_id: str):
    """
    Multi-year trend for a pipeline/segment — compare observations across uploads.
    Groups uploaded files by survey_date year and computes average value per type.
    """
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT
                EXTRACT(YEAR FROM o.measurement_timestamp)::INTEGER AS survey_year,
                o.degradation_type_code,
                COUNT(*) AS observation_count,
                AVG(o.measurement_value)::NUMERIC(10,4) AS avg_value,
                MIN(o.measurement_value)::NUMERIC(10,4) AS min_value,
                MAX(o.measurement_value)::NUMERIC(10,4) AS max_value,
                COUNT(CASE WHEN o.is_anomaly THEN 1 END) AS anomaly_count
            FROM asset_intelligence.asset_degradation_observations o
            WHERE o.location_description IS NOT NULL
            GROUP BY survey_year, o.degradation_type_code
            ORDER BY survey_year, o.degradation_type_code
        """)
        return {"pipeline_id": pipeline_id, "trend": [dict(r) for r in rows]}
