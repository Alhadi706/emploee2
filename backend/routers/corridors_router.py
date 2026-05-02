"""
corridors_router.py
===================
Phase S12 — Infrastructure Corridor Management & Satellite Integration

Routes:
  POST   /api/v1/corridors                      — create corridor
  GET    /api/v1/corridors                      — list corridors (by tenant)
  GET    /api/v1/corridors/{corridor_id}        — get single corridor
  DELETE /api/v1/corridors/{corridor_id}        — delete corridor
  POST   /api/v1/corridors/{corridor_id}/analyze — trigger satellite analysis
  GET    /api/v1/corridors/{corridor_id}/analysis — get latest analysis
  POST   /api/v1/corridors/{corridor_id}/detections/{detection_id}/work-order — create WO

Design:
  - Every corridor is persisted in workspace.infrastructure_corridors
  - Analysis results in workspace.corridor_analyses
  - Detection markers derived from Sentinel-2 change detection (no hallucination)
  - Brain-ready context assembled from real analysis data
  - Arabic report generated from structured data
"""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import asyncpg
from fastapi import APIRouter, Body, Header, HTTPException, Request
from pydantic import BaseModel, Field

import db as _db_module
from ai_orchestrator.event_merger import merge_to_events

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/corridors", tags=["Corridors S12"])

# ─── Helpers ──────────────────────────────────────────────────────────────────

def _pool(request: Request) -> asyncpg.Pool:
    """Return the module-level pool from db.py (same as every other router)."""
    try:
        return _db_module.get_pool()
    except RuntimeError:
        # Fallback: some routers store it on app.state
        pool = getattr(request.app.state, "pool", None)
        if pool:
            return pool
        raise HTTPException(status_code=503, detail="Database pool not available")


def _require_tenant(x_tenant_id: Optional[str]) -> str:
    if not x_tenant_id:
        raise HTTPException(status_code=401, detail="X-Tenant-ID header required")
    return x_tenant_id


# ─── DB bootstrap (called from lifespan) ──────────────────────────────────────

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS workspace.infrastructure_corridors (
    corridor_id   UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id     UUID        NOT NULL,
    project_id    UUID,
    name          TEXT        NOT NULL,
    geometry      JSONB       NOT NULL,   -- [[lon, lat], ...]
    buffer_meters FLOAT       NOT NULL DEFAULT 200.0,
    created_by    TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    source        TEXT        NOT NULL DEFAULT 'maintenance_department',
    metadata      JSONB       NOT NULL DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_corridors_tenant ON workspace.infrastructure_corridors(tenant_id);
CREATE INDEX IF NOT EXISTS idx_corridors_project ON workspace.infrastructure_corridors(project_id);

CREATE TABLE IF NOT EXISTS workspace.corridor_analyses (
    analysis_id  UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    corridor_id  UUID        NOT NULL REFERENCES workspace.infrastructure_corridors(corridor_id) ON DELETE CASCADE,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    status       TEXT        NOT NULL DEFAULT 'pending',  -- pending|running|completed|failed
    raw_result   JSONB,
    detections   JSONB,   -- processed DetectionPoint[]
    temporal_data JSONB,  -- epoch statistics timeseries
    brain_context JSONB,  -- assembled brain-ready payload
    report_ar    TEXT,    -- Arabic report string
    error        TEXT
);

CREATE INDEX IF NOT EXISTS idx_corridor_analyses_corridor ON workspace.corridor_analyses(corridor_id);

-- S12.5 — Progressive analysis columns (idempotent)
ALTER TABLE workspace.corridor_analyses
    ADD COLUMN IF NOT EXISTS progress           JSONB DEFAULT '{}'::jsonb;
ALTER TABLE workspace.corridor_analyses
    ADD COLUMN IF NOT EXISTS partial_detections JSONB DEFAULT '[]'::jsonb;
ALTER TABLE workspace.corridor_analyses
    ADD COLUMN IF NOT EXISTS partial_events     JSONB DEFAULT '[]'::jsonb;

-- MNT-S13.1 — Multi-Source Satellite Center integration (idempotent)
ALTER TABLE workspace.corridor_analyses
    ADD COLUMN IF NOT EXISTS sector_ranking      JSONB DEFAULT '[]'::jsonb;
ALTER TABLE workspace.corridor_analyses
    ADD COLUMN IF NOT EXISTS multi_source_context JSONB DEFAULT '{}'::jsonb;
"""


async def ensure_schema(pool: asyncpg.Pool) -> None:
    async with pool.acquire() as conn:
        await conn.execute(SCHEMA_SQL)
    log.info("[Corridors] Schema bootstrapped")


# ─── Pydantic models ──────────────────────────────────────────────────────────

class CorridorIn(BaseModel):
    name: str
    geometry: List[List[float]]      # [[lon, lat], ...]
    buffer_meters: float = 200.0
    project_id: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class CorridorOut(BaseModel):
    corridor_id: str
    name: str
    geometry: List[List[float]]
    buffer_meters: float
    project_id: Optional[str]
    created_by: Optional[str]
    created_at: str
    source: str
    metadata: Dict[str, Any]


class WorkOrderIn(BaseModel):
    detection_id: str
    detection_type: str      # leak | encroachment | stress
    detection_label: str
    lon: float
    lat: float
    severity: str            # high | medium | low
    confidence: str
    notes: Optional[str] = None
    assigned_team: Optional[str] = None
    project_id: Optional[str] = None


class AnalyzeIn(BaseModel):
    """S12.1 — optional parameters for dynamic corridor analysis."""
    year_from:       Optional[int]   = Field(None, ge=2015, le=2026,
                                             description="Start year (S2 available from 2015)")
    year_to:         Optional[int]   = Field(None, ge=2015, le=2026,
                                             description="End year")
    buffer_override: Optional[float] = Field(None, ge=50, le=2000,
                                             description="Override corridor buffer width (metres)")


# ─── Change-type → detection mapper ───────────────────────────────────────────

def _changes_to_detections(
    satellite_analysis: Dict,
    corridor_id: str,
) -> List[Dict]:
    """
    Map satellite change-detection results to typed detection markers.

    Rules (grounded, no hallucination):
      vegetation_loss    → stress      (environmental degradation along corridor)
      water_expansion    → leak        (unexpected water accumulation)
      ground_disturbance → encroachment (construction / soil disturbance)
      no_significant_change → no marker

    Confidence and source_type carried from satellite analysis.
    Position is placed at corridor bbox centroid (STAC gives bbox-level stats only).
    """
    if not satellite_analysis:
        return []

    changes  = satellite_analysis.get("changes", [])
    zones    = satellite_analysis.get("zones", [])
    bbox     = satellite_analysis.get("corridor_bbox", [])
    detections: List[Dict] = []

    change_map = {ch["epoch_from"] + "–" + ch["epoch_to"]: ch for ch in changes if "epoch_from" in ch}

    for zone in zones:
        ctype = zone.get("change_type", "")
        if ctype == "no_significant_change":
            continue

        if ctype == "vegetation_loss":
            det_type    = "stress"
            label_ar    = "إجهاد بيئي — فقدان غطاء نباتي"
            severity    = "high" if zone.get("magnitude", 0) > 15 else "medium"
        elif ctype == "water_expansion":
            det_type    = "leak"
            label_ar    = "تسرب محتمل — توسع مائي غير مبرر"
            severity    = "high" if zone.get("magnitude", 0) > 8 else "medium"
        elif ctype == "ground_disturbance":
            det_type    = "encroachment"
            label_ar    = "تعدٍّ محتمل — اضطراب في الأرض"
            severity    = "high" if zone.get("magnitude", 0) > 15 else "medium"
        else:
            continue

        # Derive lon/lat: use zone coordinates if available, else bbox centre
        lon = zone.get("lon")
        lat = zone.get("lat")
        if lon is None or lat is None:
            if len(bbox) == 4:
                lon = (bbox[0] + bbox[2]) / 2
                lat = (bbox[1] + bbox[3]) / 2
            else:
                continue

        yr = zone.get("year_range", "")
        epoch_ch = change_map.get(yr, {})

        detections.append({
            "id":           f"{det_type[:3]}-{uuid.uuid4().hex[:8]}",
            "corridor_id":  corridor_id,
            "type":         det_type,
            "label":        label_ar,
            "lon":          round(lon, 6),
            "lat":          round(lat, 6),
            "severity":     severity,
            "confidence":   zone.get("confidence", "medium"),
            "source_type":  "observed",           # from real STAC data
            "data_source":  "Sentinel-2 L2A SCL",
            "year_range":   yr,
            "magnitude":    zone.get("magnitude"),
            "details": {
                "change_type": ctype,
                "year_range":  yr,
                "magnitude":   f"{zone.get('magnitude', '?')} نقطة مئوية",
                "confidence":  zone.get("confidence", "?"),
                "basis":       epoch_ch.get("basis", [])[:3],   # first 3 lines
            },
        })

    return detections


def _single_change_to_detection(
    change_dict: Dict,
    corridor_id: str,
    centre: Tuple[float, float],   # (lat, lon)
) -> Optional[Dict]:
    """
    S12.5 — Convert a single CorridorChange.to_dict() into a detection dict
    for incremental insertion during progressive analysis.
    Returns None for no_significant_change entries.
    """
    ctype = change_dict.get("change_type", "")
    mag   = float(change_dict.get("magnitude") or 0)

    if ctype == "vegetation_loss":
        det_type = "stress"
        label_ar = "إجهاد بيئي — فقدان غطاء نباتي"
        severity = "high" if mag > 15 else "medium"
    elif ctype == "water_expansion":
        det_type = "leak"
        label_ar = "تسرب محتمل — توسع مائي غير مبرر"
        severity = "high" if mag > 8 else "medium"
    elif ctype == "ground_disturbance":
        det_type = "encroachment"
        label_ar = "تعدٍّ محتمل — اضطراب في الأرض"
        severity = "high" if mag > 15 else "medium"
    else:
        return None

    lat, lon = centre
    yr = f"{change_dict.get('epoch_from', '?')}–{change_dict.get('epoch_to', '?')}"
    return {
        "id":          f"{det_type[:3]}-{uuid.uuid4().hex[:8]}",
        "corridor_id": corridor_id,
        "type":        det_type,
        "label":       label_ar,
        "lon":         round(lon, 6),
        "lat":         round(lat, 6),
        "severity":    severity,
        "confidence":  change_dict.get("confidence", "medium"),
        "source_type": "observed",
        "data_source": "Sentinel-2 L2A SCL",
        "year_range":  yr,
        "magnitude":   change_dict.get("magnitude"),
        "details": {
            "change_type": ctype,
            "year_range":  yr,
            "magnitude":   f"{mag:.1f} نقطة مئوية",
            "confidence":  change_dict.get("confidence", "?"),
            "basis":       change_dict.get("basis", [])[:3],
        },
    }


def _build_temporal_data(epochs: List[Dict]) -> List[Dict]:
    """Build time-series for frontend charts from epoch statistics."""
    return [
        {
            "year":        e.get("year"),
            "date":        e.get("date"),
            "confidence":  e.get("confidence"),
            "cloud_cover": e.get("cloud_cover"),
            "vegetation":  round(e.get("statistics", {}).get("vegetation", 0), 2),
            "not_vegetated": round(e.get("statistics", {}).get("not_vegetated", 0), 2),
            "water":       round(e.get("statistics", {}).get("water", 0), 2),
            "source_type": "observed",
            "data_source": "Sentinel-2 L2A SCL",
        }
        for e in epochs
    ]


def _build_report_ar(
    corridor_name: str,
    satellite_analysis: Dict,
    detections: List[Dict],
    temporal_data: List[Dict],
    year_from: Optional[int] = None,
    year_to:   Optional[int] = None,
    buffer_m_used: float = 0,
    temporal_narrative: Optional[List[Dict]] = None,
    is_segmented: bool = False,
    sector_count: int = 1,
    sectors: Optional[List[Dict]] = None,
    events: Optional[List[Dict]] = None,
    candidates: Optional[List[Dict]] = None,   # MNT-S13 refine candidates
) -> str:
    """Generate structured, event-centered Arabic report (S12.3)."""
    now      = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    epochs   = satellite_analysis.get("epochs_available", [])
    area_km2 = satellite_analysis.get("corridor_area_km2", 0)
    buffer_m = buffer_m_used or satellite_analysis.get("buffer_m", 0)
    time_range_str = (
        f"{year_from}–{year_to}" if year_from and year_to
        else ", ".join(e["year"] for e in epochs) if epochs
        else "الفترة الافتراضية"
    )
    evts = events or []

    # Counts
    leaks  = [e for e in evts if e.get("issue_type") == "leak"]
    encrnc = [e for e in evts if e.get("issue_type") == "encroachment"]
    stress = [e for e in evts if e.get("issue_type") == "stress"]
    strong = [e for e in evts if e.get("confidence") == "strong"]

    report = f"""══════════════════════════════════════════════════
تقرير رصد الممر — {corridor_name}
تاريخ الإصدار: {now}
══════════════════════════════════════════════════

0. معاملات التحليل
════════════════════════════════
الممر: {corridor_name}
عرض الحزام: {buffer_m} م | النطاق الزمني: {time_range_str}
عدد الحقب المتاحة: {len(epochs)} | المساحة: {area_km2:.2f} كم²

1. الملخص التنفيذي
═══════════════════
المصدر: Sentinel-2 L2A — Copernicus STAC (بيانات حقيقية، بدون محاكاة).
أحداث مرصودة: {len(evts)} — تسريبات محتملة: {len(leaks)} | تعديات: {len(encrnc)} | إجهاد بيئي: {len(stress)}
أحداث بمؤشر قوي: {len(strong)}
"""

    if not evts:
        report += "لم تُرصد تغييرات جوهرية تستوجب التنبيه خلال الفترة المحللة.\n"
    else:
        report += f"\n2. جرد الأحداث المرصودة (إجمالي: {len(evts)} حدث)\n"
        report +=  "═══════════════════════════════════════════════\n"
        conf_ar = {"strong": "قوي", "moderate": "متوسط", "weak": "ضعيف"}
        trend_ar_map = {
            "increasing": "↑ تزايد", "stable": "→ مستقر",
            "declining": "↓ تراجع", "intermittent": "⌀ متقطع",
        }
        for ev in evts:
            report += (
                f"• [{ev.get('issue_type','?').upper()}] {ev.get('label_ar','')} | "
                f"أول رصد: ~{ev.get('first_seen','?')} | "
                f"آخر رصد: ~{ev.get('last_seen','?')} | "
                f"مؤشر: {conf_ar.get(ev.get('confidence','weak'),'?')} | "
                f"اتجاه: {trend_ar_map.get(ev.get('trend','stable'),'?')} | "
                f"إشارات: {ev.get('evidence_count',1)}\n"
            )

        report += f"\n3. تفاصيل كل حدث\n"
        report +=  "═══════════════════\n"
        for i, ev in enumerate(evts, 1):
            geo = ev.get("geometry", {})
            precision_ar = {
                "corridor-fraction estimate": "تقدير على طول الممر",
                "sector-level approximate":   "مركز القطاع (تقريبي)",
                "corridor-level approximate": "مركز الممر (تقريبي)",
            }.get(geo.get("precision", ""), geo.get("precision", "?"))
            report += (
                f"\n  [{i}] {ev.get('label_ar','')} (معرف: {ev.get('event_id','')})\n"
                f"      الموقع التقريبي: {geo.get('lat',0):.5f}°N، {geo.get('lon',0):.5f}°E "
                f"— دقة: {precision_ar}\n"
                f"      أول رصد: تقريباً عام {ev.get('first_seen','?')} | "
                f"آخر رصد: تقريباً {ev.get('last_seen','?')}\n"
                f"      مؤشر الثقة: {conf_ar.get(ev.get('confidence','weak'),'?')} | "
                f"الاتجاه: {trend_ar_map.get(ev.get('trend','stable'),'?')} | "
                f"إشارات مستقلة: {ev.get('evidence_count',1)}\n"
                f"      الجدول الزمني:\n"
            )
            for step in ev.get("lifecycle", []):
                report += f"        — {step.get('detail_ar','')}\n"
            report += f"      التوصية: {ev.get('recommended_action','مراقبة دورية')}\n"

    report += f"""
4. جودة البيانات
════════════════════
المصدر: Sentinel-2 L2A SCL عبر Copernicus STAC (إحصاءات قاعدية — بدون تعلم آلي)
الحقب المحللة: {len(epochs)} ({', '.join(e['year'] for e in epochs)})
ملاحظة: الكشف قائم على إحصاءات نطاق BBox — مواقع الأحداث تقديرية وليست دقة بكسل.
"""

    report += "\n5. التوصيات النهائية\n════════════════════\n"
    if leaks:
        report += f"• {len(leaks)} حدث تسرب محتمل — أولوية الفحص الميداني.\n"
    if encrnc:
        report += f"• {len(encrnc)} حدث تعدٍّ — يُوصى بتوثيق قانوني وميداني.\n"
    if stress:
        report += f"• {len(stress)} حدث إجهاد بيئي — متابعة وقائية.\n"
    if not evts:
        report += "• لا توصيات عاجلة. يُنصح بإعادة التحليل دورياً (كل 6 أشهر).\n"
        report += f"""
6. التحليل المجزَّأ — {sector_count} قطاعات
═══════════════════════════════════════
الممر تجاوز الحد الأقصى ({_SECTOR_MAX_KM2:.0f} كم²) فتم تقسيمه تلقائياً.\n"""
        for s in sectors:
            status = "✓ نجح" if s.get("success") else "✗ فشل"
            area_s = f"{s.get('area_km2', 0):.0f} كم²" if s.get("area_km2") else "—"
            report += (
                f"  القطاع {s['sector_id']}: {s.get('sector_label','')} | "
                f"المساحة {area_s} | {s.get('zone_count',0)} تغيير | {status}\n"
            )

    # ── MNT-S13 refine candidates section ─────────────────────────────────────
    cands = candidates or []
    if cands:
        # Sort by desert_anomaly_score + score, detect worsening trend
        def _cand_priority(c: Dict) -> float:
            chart = c.get("mndwi_growth_chart") or {}
            vals = sorted(chart.values()) if chart else []
            worsening_boost = 0.0
            if len(vals) >= 2:
                delta = vals[-1] - vals[0]  # negative = worsening (more negative MNDWI)
                if delta < -0.03:
                    worsening_boost = abs(delta) * 50
            return (c.get("desert_anomaly_score", 0) * 40) + (c.get("score", 0) / 10) + worsening_boost

        cands_sorted = sorted(cands, key=_cand_priority, reverse=True)
        section_num = 7 if (is_segmented and sectors) else 6
        report += f"\n{section_num}. نتائج التحليل الضوئي الدقيق (MNT-S13) — {len(cands)} منطقة مرشّحة\n"
        report +=  "══════════════════════════════════════════════════════════════\n"
        conf_ar = {"high": "عالية", "moderate": "متوسطة", "weak": "ضعيفة"}
        subtype_ar = {
            "pipe_body_leak":    "تسريب جسم الأنبوب",
            "valve_chamber_leak":"تسريب غرفة صمام",
            "chronic_wet_zone":  "منطقة رطبة مزمنة",
            "seasonal_moisture": "رطوبة موسمية",
        }
        for i, c in enumerate(cands_sorted, 1):
            chart = c.get("mndwi_growth_chart") or {}
            vals_sorted_by_year = [v for _, v in sorted(chart.items())]
            worsening_note = ""
            if len(vals_sorted_by_year) >= 2:
                delta = vals_sorted_by_year[-1] - vals_sorted_by_year[0]
                if delta < -0.03:
                    worsening_note = f" ⚠ اتجاه متفاقم (تراجع {abs(delta):.2f} وحدة)"
            anom = int((c.get("desert_anomaly_score") or 0) * 100)
            ep_list = c.get("emission_points") or []
            ep0 = ep_list[0] if ep_list else {}
            lat_str = f"{ep0.get('lat',0):.5f}°N" if ep0 else "—"
            lon_str = f"{ep0.get('lon',0):.5f}°E" if ep0 else "—"
            report += (
                f"\n  [{i}] {c.get('label_ar','')} ({conf_ar.get(c.get('confidence','weak'),'?')} الثقة){worsening_note}\n"
                f"      النوع الفرعي: {subtype_ar.get(c.get('leak_subtype',''),'غير محدد')}\n"
                f"      الشذوذ الصحراوي: {anom}٪ | الدرجة: {c.get('score',0):.1f} | "
                f"الموضع: {int((c.get('frac_along_corridor') or 0)*100)}٪ على الممر\n"
                f"      الفترة: {c.get('first_seen','?')} — {c.get('last_seen','?')}\n"
                f"      أقرب إحداثية ميدانية: {lat_str}، {lon_str} ({len(ep_list)} نقطة انبعاث)\n"
                f"      التوصية: {c.get('recommended_action','مراقبة دورية')}\n"
            )

        report += f"\nأولوية الفحص الميداني: المنطقة 1 أولاً"
        if any("⚠" in r for c in cands_sorted[:1]
               for r in [""]):
            pass
        report += "\n"

    return report.strip()

def _build_brain_context(
    corridor: Dict,
    satellite_analysis: Optional[Dict],
    detections: List[Dict],
    temporal_data: List[Dict],
    year_from: Optional[int] = None,
    year_to:   Optional[int] = None,
    buffer_m_used: Optional[float] = None,
    temporal_narrative: Optional[List[Dict]] = None,
    ms_broker: Optional[Dict] = None,
    sector_ranking: Optional[List[Dict]] = None,
) -> Dict:
    """Assemble brain-ready structured context payload (MNT-S13.1 — multi-source enriched)."""
    has_analysis = bool(satellite_analysis)
    return {
        "corridor": {
            "corridor_id":   corridor["corridor_id"],
            "name":          corridor["name"],
            "buffer_meters": buffer_m_used or corridor.get("buffer_meters"),
            "point_count":   len(corridor.get("geometry", [])),
            "source":        corridor.get("source", "maintenance_department"),
        },
        "analysis_params": {
            "year_from":   year_from,
            "year_to":     year_to,
            "buffer_m":    buffer_m_used,
            "time_range":  f"{year_from}\u2013{year_to}" if (year_from and year_to) else "\u0627\u0644\u0641\u062a\u0631\u0629 \u0627\u0644\u0627\u0641\u062a\u0631\u0627\u0636\u064a\u0629",
        },
        "satellite_context":  satellite_analysis if has_analysis else None,
        "temporal_data":      temporal_data,
        "temporal_narrative": temporal_narrative or [],
        "detections":         detections,
        "detection_summary": {
            "total":         len(detections),
            "leaks":         len([d for d in detections if d["type"] == "leak"]),
            "encroachments": len([d for d in detections if d["type"] == "encroachment"]),
            "stress":        len([d for d in detections if d["type"] == "stress"]),
            "high_severity": len([d for d in detections if d.get("severity") == "high"]),
        },
        "data_available":    has_analysis,
        "data_source":       (
            " + ".join(ms_broker.get("multi_source", {}).get("source_stack", []))
            if ms_broker and ms_broker.get("multi_source", {}).get("source_stack")
            else ("Sentinel-2 L2A via Copernicus STAC" if has_analysis else "unavailable")
        ),
        "source_type":       "observed" if has_analysis else "unavailable",
        # MNT-S13.1
        "multi_source_context": ms_broker or {},
        "sector_ranking":       sector_ranking or [],
    }


def _build_temporal_narrative(
    changes: List[Dict],
    year_from: Optional[int] = None,
    year_to:   Optional[int] = None,
) -> List[Dict]:
    """
    Build timeline-oriented summary of when changes likely began and how they evolved.
    Honest approximate wording only — never fabricates sub-year date precision.
    """
    type_map = {
        "vegetation_loss":    ("stress",       "\u0641\u0642\u062f\u0627\u0646 \u063a\u0637\u0627\u0621 \u0646\u0628\u0627\u062a\u064a"),
        "water_expansion":    ("leak",         "\u062a\u0648\u0633\u0639 \u0645\u0627\u0626\u064a \u063a\u064a\u0631 \u0645\u0628\u0631\u0651\u0631"),
        "ground_disturbance": ("encroachment", "\u0627\u0636\u0637\u0631\u0627\u0628 \u0623\u0631\u0636\u064a"),
    }
    narrative: List[Dict] = []
    for ch in changes:
        ctype = ch.get("change_type", "")
        if ctype not in type_map:
            continue
        det_type, event_ar = type_map[ctype]
        mag        = float(ch.get("magnitude") or 0)
        confidence = ch.get("confidence", "medium")
        epoch_from = ch.get("epoch_from", "?")
        epoch_to   = ch.get("epoch_to",   "?")

        if ctype == "water_expansion":
            if mag > 10:
                candidate_label = "\u0645\u0631\u0634\u0651\u062d \u0642\u0648\u064a \u0644\u062a\u0633\u0631\u0651\u0628 \u2014 \u064a\u0633\u062a\u0648\u062c\u0628 \u0641\u062d\u0635\u0627\u064b \u0645\u064a\u062f\u0627\u0646\u064a\u0627\u064b \u0639\u0627\u062c\u0644\u0627\u064b"
            elif mag > 4:
                candidate_label = "\u0645\u0624\u0634\u0631 \u062a\u0633\u0631\u0651\u0628 \u0645\u062a\u0648\u0633\u0637 \u2014 \u064a\u064f\u0646\u0635\u062d \u0628\u0627\u0644\u0641\u062d\u0635 \u0627\u0644\u0645\u064a\u062f\u0627\u0646\u064a"
            else:
                candidate_label = "\u0645\u0624\u0634\u0631 \u0636\u0639\u064a\u0641 \u2014 \u0642\u062f \u064a\u0643\u0648\u0646 \u0645\u0648\u0633\u0645\u064a\u0627\u064b\u060c \u0644\u0627 \u064a\u064f\u062c\u0632\u0645 \u0628\u062a\u0633\u0631\u0651\u0628"
        elif ctype == "vegetation_loss":
            if mag > 20:
                candidate_label = "\u062a\u062f\u0647\u0648\u0631 \u0628\u064a\u0626\u064a \u0648\u0627\u0636\u062d \u0639\u0644\u0649 \u0637\u0648\u0644 \u0627\u0644\u0645\u0645\u0631"
            elif mag > 10:
                candidate_label = "\u0625\u062c\u0647\u0627\u062f \u0628\u064a\u0626\u064a \u0645\u062a\u0648\u0633\u0637 \u2014 \u064a\u062d\u062a\u0627\u062c \u0645\u062a\u0627\u0628\u0639\u0629"
            else:
                candidate_label = "\u0625\u062c\u0647\u0627\u062f \u0628\u064a\u0626\u064a \u062e\u0641\u064a\u0641 \u2014 \u0645\u0631\u0627\u0642\u0628\u0629 \u0648\u0642\u0627\u0626\u064a\u0629"
        else:
            if mag > 20:
                candidate_label = "\u062a\u0639\u062f\u064d\u0651 \u0645\u062d\u062a\u0645\u0644 \u2014 \u0646\u0634\u0627\u0637 \u0628\u0634\u0631\u064a \u0645\u0631\u062a\u0641\u0639"
            elif mag > 10:
                candidate_label = "\u062a\u0639\u062f\u064d\u0651 \u0645\u0634\u062a\u0628\u0647 \u0628\u0647 \u2014 \u064a\u0633\u062a\u0648\u062c\u0628 \u0627\u0644\u062a\u0648\u062b\u064a\u0642 \u0627\u0644\u0645\u064a\u062f\u0627\u0646\u064a"
            else:
                candidate_label = "\u0627\u0636\u0637\u0631\u0627\u0628 \u0623\u0631\u0636\u064a \u0637\u0641\u064a\u0641 \u2014 \u0642\u062f \u064a\u0643\u0648\u0646 \u0637\u0628\u064a\u0639\u064a\u0627\u064b"

        trend_ar = {
            "high":   "\u0627\u0644\u062a\u063a\u064a\u064a\u0631 \u0645\u0644\u062d\u0648\u0638 \u2014 \u064a\u064f\u0648\u0635\u0649 \u0628\u0627\u0644\u062a\u062f\u062e\u0644 \u0627\u0644\u0639\u0627\u062c\u0644",
            "medium": "\u0627\u0644\u062a\u063a\u064a\u064a\u0631 \u062a\u062f\u0631\u064a\u062c\u064a \u2014 \u064a\u064f\u0648\u0635\u0649 \u0628\u0627\u0644\u0645\u062a\u0627\u0628\u0639\u0629 \u0627\u0644\u062f\u0648\u0631\u064a\u0629",
            "low":    "\u0627\u0644\u062a\u063a\u064a\u064a\u0631 \u062e\u0641\u064a\u0641 \u2014 \u064a\u064f\u0648\u0635\u0649 \u0628\u0627\u0644\u0645\u0631\u0627\u0642\u0628\u0629",
        }.get(confidence, "\u064a\u064f\u0648\u0635\u0649 \u0628\u0627\u0644\u0645\u062a\u0627\u0628\u0639\u0629")

        narrative.append({
            "epoch_from":      epoch_from,
            "epoch_to":        epoch_to,
            "type":            det_type,
            "event_ar":        event_ar,
            "candidate_label": candidate_label,
            "magnitude":       round(mag, 1),
            "confidence":      confidence,
            "trend_ar":        trend_ar,
            "approximate":     True,
            "note_ar": (
                f"\u0631\u064f\u0635\u062f \u0628\u064a\u0646 {epoch_from}\u2013{epoch_to} "
                f"(\u062f\u0642\u0629: \u0645\u0633\u062a\u0648\u0649 \u0627\u0644\u0633\u0646\u0629 \u2014 \u0644\u0627 \u062f\u0642\u0629 \u062a\u062d\u062a-\u0633\u0646\u0648\u064a\u0629 \u0645\u062a\u0627\u062d\u0629)"
            ),
        })
    narrative.sort(key=lambda x: str(x.get("epoch_from", "")))
    return narrative


# ─── S12.2: Auto-segmentation helpers ─────────────────────────────────────────

# Safe area per single engine call (keeps comfortably below 500 km² limit)
_SECTOR_MAX_KM2 = 400.0


async def _analyze_with_segmentation(
    engine,
    corridor_dict: Dict,
    coords: List[Tuple[float, float]],
    buffer_m: float,
    year_from: Optional[int],
    year_to: Optional[int],
) -> Dict:
    """
    S12.2 — Wrapper around SatelliteCorridorEngine.analyze_corridor that
    automatically segments oversized corridors and merges sector results.

    Returns the same shape as a single analyze_corridor call, plus:
        segmented        bool
        sector_count     int
        sectors          list[sector summary]
    """
    from ai_orchestrator.satellite_corridor_engine import (
        SatelliteCorridorEngine, segment_corridor_coords, extract_corridor_bbox, bbox_area_km2
    )

    # ── 1. Check if segmentation is needed ──────────────────────────────────
    try:
        full_bbox = extract_corridor_bbox(coords, buffer_m)
        full_area = bbox_area_km2(full_bbox)
    except Exception:
        full_area = 0.0

    if full_area <= _SECTOR_MAX_KM2:
        # Single-sector fast path
        result = await engine.analyze_corridor(
            coords=coords, buffer_m=buffer_m,
            year_from=year_from, year_to=year_to,
        )
        result["segmented"]    = False
        result["sector_count"] = 1
        result["sectors"]      = []
        return result

    # ── 2. Segment the corridor ──────────────────────────────────────────────
    log.info(f"[S12.2] Corridor area={full_area:.0f} km² > {_SECTOR_MAX_KM2} km² → segmenting")
    segments = segment_corridor_coords(coords, buffer_m, max_area_km2=_SECTOR_MAX_KM2)
    log.info(f"[S12.2] {len(segments)} sectors generated")

    # ── 3. Analyse each sector ───────────────────────────────────────────────
    sector_results: List[Dict] = []
    successful_sectors = 0

    for i, seg_coords in enumerate(segments):
        sector_label = f"Sector {i + 1}/{len(segments)}"
        log.info(f"[S12.2] Analysing {sector_label} ({len(seg_coords)} pts)")
        try:
            r = await engine.analyze_corridor(
                coords=seg_coords, buffer_m=buffer_m,
                year_from=year_from, year_to=year_to,
            )
        except Exception as e:
            log.warning(f"[S12.2] {sector_label} failed: {e}")
            r = {"success": False, "error": str(e)}

        # Compute sector bbox centre for loc attribution
        try:
            sb = extract_corridor_bbox(seg_coords, buffer_m)
            s_lat = round((sb[1] + sb[3]) / 2, 6)
            s_lon = round((sb[0] + sb[2]) / 2, 6)
        except Exception:
            s_lat, s_lon = coords[0][1], coords[0][0]

        sat = r.get("satellite_analysis") or {}
        sector_results.append({
            "sector_id":      i + 1,
            "sector_label":   sector_label,
            "point_range":    [i * max(1, len(coords) // len(segments)),
                               min(len(coords), (i + 1) * max(1, len(coords) // len(segments)))],
            "success":        r.get("success", False),
            "area_km2":       sat.get("corridor_area_km2"),
            "changes_detected": sat.get("changes_detected", False),
            "zone_count":     sat.get("zone_count", len(sat.get("zones", []))),
            "epochs_count":   len(sat.get("epochs_available", [])),
            "coverage_quality": sat.get("coverage_quality", "unknown"),
            "centre_lat":     s_lat,
            "centre_lon":     s_lon,
            "zones":          sat.get("zones", []),
            "changes":        sat.get("changes", []),
            "epochs":         sat.get("epochs_available", []),
            "error":          r.get("error") if not r.get("success") else None,
        })
        if r.get("success"):
            successful_sectors += 1

    # ── 4. Merge sector results ──────────────────────────────────────────────
    all_zones:   List[Dict] = []
    all_changes: List[Dict] = []
    all_epochs:  List[Dict] = []
    all_basis:   List[str]  = [
        f"S12.2 — تحليل مجزَّأ: {len(segments)} قطاعات | الإجمالي: {full_area:.0f} km²",
        f"قطاعات ناجحة: {successful_sectors}/{len(segments)}"
    ]
    coverage_counts: Dict[str, int] = {}

    for sr in sector_results:
        if not sr["success"]:
            continue
        # Tag each zone/change with sector
        for z in sr.get("zones", []):
            z2 = dict(z)
            z2["sector_id"]    = sr["sector_id"]
            z2["sector_label"] = sr["sector_label"]
            # Override lat/lon with sector centre (STAC gives bbox-level only)
            z2["lat"] = z.get("lat") or sr["centre_lat"]
            z2["lon"] = z.get("lon") or sr["centre_lon"]
            all_zones.append(z2)
        for c in sr.get("changes", []):
            c2 = dict(c)
            c2["sector_id"] = sr["sector_id"]
            all_changes.append(c2)
        all_epochs.extend(sr.get("epochs", []))
        cq = sr.get("coverage_quality", "unknown")
        coverage_counts[cq] = coverage_counts.get(cq, 0) + 1

    # Deduplicate epochs (may overlap across sectors)
    seen_ids: set = set()
    unique_epochs = []
    for e in all_epochs:
        k = (e.get("year"), e.get("date"))
        if k not in seen_ids:
            seen_ids.add(k)
            unique_epochs.append(e)
    unique_epochs.sort(key=lambda e: str(e.get("year", "")))

    # Overall coverage quality: worst common quality
    _cq_rank = {"full": 4, "good": 3, "partial": 2, "sparse": 1, "unknown": 0}
    merged_coverage = min(coverage_counts.keys(),
                          key=lambda q: _cq_rank.get(q, 0)) if coverage_counts else "unknown"

    merged_sat = {
        "changes_detected":  len(all_zones) > 0,
        "zones":             all_zones,
        "changes":           all_changes,
        "basis":             all_basis,
        "grounded":          True,
        "epochs_available":  unique_epochs,
        "epochs_missing":    [],
        "corridor_area_km2": round(full_area, 3),
        "corridor_bbox":     list(full_bbox),
        "buffer_m":          buffer_m,
        "coverage_quality":  merged_coverage,
        "year_from":         year_from,
        "year_to":           year_to,
        "segmented":         True,
        "sector_count":      len(segments),
    }

    # ── 5. Critical sector ranking ───────────────────────────────────────────
    critical_sectors = sorted(
        [s for s in sector_results if s["success"]],
        key=lambda s: s.get("zone_count", 0),
        reverse=True,
    )[:3]

    return {
        "success":       successful_sectors > 0,
        "grounded":      True,
        "source":        "Sentinel-2 L2A via Copernicus STAC (segmented)",
        "satellite_analysis": merged_sat,
        "map_actions":   [],
        "data": {
            "changes_detected": len(all_zones) > 0,
            "zone_count":       len(all_zones),
            "epochs_analyzed":  len(unique_epochs),
        },
        "metadata": {
            "method":         "SCL_statistics_rule_based_segmented",
            "ml_used":        False,
            "grounded":       True,
            "segmented":      True,
            "sector_count":   len(segments),
        },
        "segmented":      True,
        "sector_count":   len(segments),
        "sectors":        sector_results,
        "critical_sectors": critical_sectors,
    }


# ─── Endpoints ────────────────────────────────────────────────────────────────

@router.post("", status_code=201)
async def create_corridor(
    payload:       CorridorIn,
    request:       Request,
    x_tenant_id:   Optional[str] = Header(None),
    x_user_role:   Optional[str] = Header(None),
):
    """Create and persist a new infrastructure corridor."""
    tenant_id = _require_tenant(x_tenant_id)
    pool = _pool(request)

    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO workspace.infrastructure_corridors
                (tenant_id, project_id, name, geometry, buffer_meters,
                 created_by, source, metadata)
            VALUES ($1, $2::uuid, $3, $4::jsonb, $5, $6, $7, $8::jsonb)
            RETURNING corridor_id, name, geometry, buffer_meters,
                      project_id::text, created_by, created_at, source, metadata
            """,
            uuid.UUID(tenant_id),
            payload.project_id,
            payload.name,
            json.dumps(payload.geometry),
            payload.buffer_meters,
            x_user_role or "maintenance_user",
            "maintenance_department",
            json.dumps(payload.metadata),
        )

    # ── Cross-write to gis_core.map_features (unified map) ──────────────────
    try:
        coords = json.loads(row["geometry"]) if isinstance(row["geometry"], str) else row["geometry"]
        geojson = json.dumps({"type": "LineString", "coordinates": coords})
        async with pool.acquire() as conn2:
            await conn2.execute(
                """INSERT INTO gis_core.map_features
                   (tenant_id, name, category, department, feature_type, geometry, properties, color, created_by, status)
                   VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, 'active')
                   ON CONFLICT DO NOTHING""",
                uuid.UUID(tenant_id),
                payload.name,
                "maintenance_corridor",
                "maintenance",
                "LineString",
                geojson,
                json.dumps({"corridor_id": str(row["corridor_id"]), "buffer_meters": payload.buffer_meters}),
                "#f97316",
                x_user_role or "maintenance",
            )
    except Exception as _e:
        log.warning("cross-write to gis_core.map_features failed: %s", _e)

    return {
        "corridor_id":   str(row["corridor_id"]),
        "name":          row["name"],
        "geometry":      json.loads(row["geometry"]) if isinstance(row["geometry"], str) else row["geometry"],
        "buffer_meters": row["buffer_meters"],
        "project_id":    row["project_id"],
        "created_by":    row["created_by"],
        "created_at":    row["created_at"].isoformat(),
        "source":        row["source"],
        "metadata":      json.loads(row["metadata"]) if isinstance(row["metadata"], str) else row["metadata"],
    }


@router.get("")
async def list_corridors(
    request:     Request,
    x_tenant_id: Optional[str] = Header(None),
    project_id:  Optional[str] = None,
):
    """List all corridors for a tenant."""
    tenant_id = _require_tenant(x_tenant_id)
    pool = _pool(request)

    async with pool.acquire() as conn:
        if project_id:
            rows = await conn.fetch(
                """
                SELECT corridor_id, name, geometry, buffer_meters,
                       project_id::text, created_by, created_at, source, metadata
                FROM workspace.infrastructure_corridors
                WHERE tenant_id = $1 AND project_id = $2::uuid
                ORDER BY created_at DESC
                """,
                uuid.UUID(tenant_id), project_id,
            )
        else:
            rows = await conn.fetch(
                """
                SELECT corridor_id, name, geometry, buffer_meters,
                       project_id::text, created_by, created_at, source, metadata
                FROM workspace.infrastructure_corridors
                WHERE tenant_id = $1
                ORDER BY created_at DESC
                """,
                uuid.UUID(tenant_id),
            )

    return [
        {
            "corridor_id":   str(r["corridor_id"]),
            "name":          r["name"],
            "geometry":      r["geometry"] if isinstance(r["geometry"], list) else json.loads(r["geometry"]),
            "buffer_meters": r["buffer_meters"],
            "project_id":    r["project_id"],
            "created_by":    r["created_by"],
            "created_at":    r["created_at"].isoformat(),
            "source":        r["source"],
            "metadata":      r["metadata"] if isinstance(r["metadata"], dict) else json.loads(r["metadata"]),
        }
        for r in rows
    ]


@router.get("/{corridor_id}")
async def get_corridor(
    corridor_id: str,
    request:     Request,
    x_tenant_id: Optional[str] = Header(None),
):
    tenant_id = _require_tenant(x_tenant_id)
    pool = _pool(request)

    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT corridor_id, name, geometry, buffer_meters,
                   project_id::text, created_by, created_at, source, metadata
            FROM workspace.infrastructure_corridors
            WHERE corridor_id = $1::uuid AND tenant_id = $2::uuid
            """,
            corridor_id, uuid.UUID(tenant_id),
        )

    if not row:
        raise HTTPException(status_code=404, detail="Corridor not found")

    return {
        "corridor_id":   str(row["corridor_id"]),
        "name":          row["name"],
        "geometry":      row["geometry"] if isinstance(row["geometry"], list) else json.loads(row["geometry"]),
        "buffer_meters": row["buffer_meters"],
        "project_id":    row["project_id"],
        "created_by":    row["created_by"],
        "created_at":    row["created_at"].isoformat(),
        "source":        row["source"],
        "metadata":      row["metadata"] if isinstance(row["metadata"], dict) else json.loads(row["metadata"]),
    }


@router.delete("/{corridor_id}", status_code=204)
async def delete_corridor(
    corridor_id: str,
    request:     Request,
    x_tenant_id: Optional[str] = Header(None),
):
    tenant_id = _require_tenant(x_tenant_id)
    pool = _pool(request)

    async with pool.acquire() as conn:
        result = await conn.execute(
            "DELETE FROM workspace.infrastructure_corridors WHERE corridor_id = $1::uuid AND tenant_id = $2::uuid",
            corridor_id, uuid.UUID(tenant_id),
        )
    if result == "DELETE 0":
        raise HTTPException(status_code=404, detail="Corridor not found")


# ─── S12.5: Progressive background analysis task ─────────────────────────────

async def _run_corridor_analysis_bg(
    pool:           asyncpg.Pool,
    analysis_id:    str,
    corridor_id:    str,
    corridor_name:  str,
    corridor_dict:  Dict,
    coords:         List[Tuple[float, float]],
    buffer_m_used:  float,
    year_from:      Optional[int],
    year_to:        Optional[int],
) -> None:
    """
    S12.5 — Progressive background coroutine.
    Writes progress + partial results to DB after EACH epoch so the
    frontend can poll and display incremental events as they are found.
    """
    # ── DB helpers ────────────────────────────────────────────────────────────

    async def _set_prog(prog: dict, status: str = "running") -> None:
        async with pool.acquire() as conn:
            await conn.execute(
                """UPDATE workspace.corridor_analyses
                   SET progress=$2::jsonb, status=$3
                   WHERE analysis_id=$1::uuid""",
                analysis_id, json.dumps(prog), status,
            )

    async def _set_partial(dets: list, evts: list) -> None:
        async with pool.acquire() as conn:
            await conn.execute(
                """UPDATE workspace.corridor_analyses
                   SET partial_detections=$2::jsonb,
                       partial_events=$3::jsonb
                   WHERE analysis_id=$1::uuid""",
                analysis_id, json.dumps(dets), json.dumps(evts),
            )

    try:
        from ai_orchestrator.satellite_corridor_engine import (
            SatelliteCorridorEngine,
            generate_epoch_windows, extract_corridor_bbox,
            bbox_area_km2, bbox_centre,
            _stac_search, _parse_stac_item,
            detect_change_between_epochs,
            build_map_actions,
        )
        from ai_orchestrator.satellite_corridor_engine import (
            _build_temporal_narrative as _sat_temporal_narrative,
        )
        from ai_orchestrator.adaptive_corridor_engine import plan_analysis
        from ai_orchestrator.inferential_engine import apply_inference

        yf = year_from or 2015
        yt = year_to   or 2024

        # Phase: initialising ─────────────────────────────────────────────────
        await _set_prog({
            "phase":      "initializing",
            "message_ar": "تهيئة محرك التحليل التكيّفي…",
            "strategy":   None,
        })

        plan = plan_analysis(coords, buffer_m_used, yf, yt)
        loop = asyncio.get_event_loop()

        # ── SINGLE CORRIDOR — year-by-year progressive ────────────────────────
        if not plan.needs_segmentation:
            bbox        = extract_corridor_bbox(coords, buffer_m_used)
            centre      = bbox_centre(bbox)      # (lat, lon)
            area_km2    = bbox_area_km2(bbox)

            all_epochs:     list = []
            all_changes:    list = []
            all_detections: list = []
            partial_events: list = []
            epoch_errors:   list = []
            sorted_years = sorted(plan.epoch_windows.keys())

            for i, year in enumerate(sorted_years):
                start_d, end_d = plan.epoch_windows[year]

                # Phase: loading_imagery
                await _set_prog({
                    "phase":             "loading_imagery",
                    "current_year":      year,
                    "years_done":        i,
                    "total_years":       len(sorted_years),
                    "strategy":          plan.strategy,
                    "detections_so_far": len(all_detections),
                    "message_ar":        f"تحميل صور Sentinel-2 لعام {year}…",
                })

                try:
                    features = await loop.run_in_executor(
                        None, _stac_search, bbox, start_d, end_d
                    )
                    epoch = _parse_stac_item(features[0], year, bbox) if features else None
                    if epoch:
                        all_epochs.append(epoch)
                except Exception as e:
                    epoch_errors.append(f"{year}: {e}")
                    log.warning(f"[Corridors][Prog] {year} STAC error: {e}")

                # Phase: analyzing_year
                await _set_prog({
                    "phase":             "analyzing_year",
                    "current_year":      year,
                    "years_done":        i + 1,
                    "total_years":       len(sorted_years),
                    "strategy":          plan.strategy,
                    "detections_so_far": len(all_detections),
                    "message_ar":        f"تحليل مؤشرات التغيير لعام {year}…",
                })

                # Change detection vs previous epoch
                if len(all_epochs) >= 2:
                    chg = detect_change_between_epochs(all_epochs[-2], all_epochs[-1])
                    all_changes.append(chg)
                    if chg.change_type != "no_significant_change":
                        det = _single_change_to_detection(chg.to_dict(), corridor_id, centre)
                        if det:
                            all_detections.append(det)
                            partial_events = merge_to_events(all_detections, coords)
                            await _set_partial(all_detections, partial_events)

            # Phase: comparing_epochs
            await _set_prog({
                "phase":      "comparing_epochs",
                "strategy":   plan.strategy,
                "message_ar": "مقارنة الحقب الزمنية وتقييم الأنماط…",
            })

            # Build sat_analysis compatible dict from accumulated data
            lat_c, lon_c = centre
            zones = []
            for chg in all_changes:
                if chg.change_type != "no_significant_change":
                    zones.append({
                        "lat":         round(lat_c, 6),
                        "lon":         round(lon_c, 6),
                        "confidence":  chg.confidence,
                        "year_range":  f"{chg.epoch_from}–{chg.epoch_to}",
                        "change_type": chg.change_type,
                        "magnitude":   round(chg.magnitude, 2),
                    })

            changes_detected = len(zones) > 0
            avail  = len(all_epochs)
            req    = len(sorted_years)
            cov_q  = (
                "full"    if avail >= req         else
                "good"    if avail >= req * 0.67  else
                "partial" if avail >= req * 0.34  else
                "sparse"
            )
            all_basis = [
                f"مصدر البيانات: Sentinel-2 L2A (Copernicus STAC)",
                f"نطاق التحليل: {area_km2:.2f} km² — bbox {list(bbox)}",
                f"عدد الحقب المحللة: {avail} من {req} مطلوبة",
            ]
            for e in all_epochs:
                all_basis.append(
                    f"حقبة {e.year}: {e.date} — سحب {e.cloud_cover:.1f}% "
                    f"— نباتي {e.vegetation:.1f}%"
                )
            for ch in all_changes:
                all_basis.extend(ch.basis)

            epochs_dicts  = [e.to_dict() for e in all_epochs]
            changes_dicts = [ch.to_dict() for ch in all_changes]

            sat_analysis = {
                "changes_detected":  changes_detected,
                "zones":             zones,
                "basis":             all_basis,
                "grounded":          True,
                "epochs_available":  epochs_dicts,
                "epochs_missing":    epoch_errors,
                "changes":           changes_dicts,
                "corridor_area_km2": round(area_km2, 3),
                "corridor_bbox":     list(bbox),
                "buffer_m":          buffer_m_used,
                "coverage_quality":  cov_q,
                "year_from":         yf,
                "year_to":           yt,
            }
            is_segmented  = False
            sector_count  = 1
            sectors: list = []
            sat_result = {
                "success":    True,
                "grounded":   True,
                "source":     "Sentinel-2 L2A via Copernicus STAC (progressive)",
                "satellite_analysis": sat_analysis,
                "map_actions": build_map_actions(bbox, all_changes, coords),
                "segmented":  False,
                "sector_count": 1,
                "sectors":    [],
                "data": {
                    "changes_detected": changes_detected,
                    "zone_count":       len(zones),
                    "epochs_analyzed":  len(all_epochs),
                },
                "metadata": {
                    "method":   "SCL_statistics_rule_based_progressive",
                    "ml_used":  False,
                    "grounded": True,
                    "strategy": plan.strategy,
                },
            }
            # Final detections from the complete sat_analysis
            detections = _changes_to_detections(sat_analysis, corridor_id)

        # ── SEGMENTED CORRIDOR — sector-by-sector ─────────────────────────────
        else:
            engine = SatelliteCorridorEngine(db_pool=pool)
            num_sectors = plan.sector_count

            await _set_prog({
                "phase":         "analyzing_sector",
                "current_sector": 0,
                "total_sectors":  num_sectors,
                "strategy":       plan.strategy,
                "message_ar":     f"ممر مجزَّأ — {num_sectors} قطاعات…",
            })

            sat_result = await _analyze_with_segmentation(
                engine=engine,
                corridor_dict=corridor_dict,
                coords=coords,
                buffer_m=buffer_m_used,
                year_from=yf,
                year_to=yt,
            )
            is_segmented  = sat_result.get("segmented", False)
            sector_count  = sat_result.get("sector_count", 1)
            sectors       = sat_result.get("sectors", [])
            sat_analysis  = sat_result.get("satellite_analysis") or {}
            detections    = _changes_to_detections(sat_analysis, corridor_id)

        # ── Inferential engine ────────────────────────────────────────────────
        await _set_prog({
            "phase":      "inferring",
            "strategy":   plan.strategy,
            "message_ar": "تطبيق محرك الاستدلال…",
        })
        inferences = apply_inference(detections, sat_analysis.get("epochs_available", []))

        # ── MNT-S13.1: Multi-Source Satellite Center ─────────────────────────
        await _set_prog({
            "phase":      "multi_source_fusion",
            "strategy":   plan.strategy,
            "message_ar": "استشارة مركز الأقمار المتعددة (SAR + بصري)…",
        })
        try:
            from ai_orchestrator.corridor_ms_bridge import (
                call_multi_source_corridor,
                enrich_detections_with_ms,
                build_sector_ranking,
                build_ms_temporal_story,
            )
            _bbox_for_ms = list(extract_corridor_bbox(coords, buffer_m_used))
            ms_full = await call_multi_source_corridor(_bbox_for_ms, yf, yt)
            detections = enrich_detections_with_ms(detections, ms_full, coords)
            ms_broker = ms_full.get("broker", {})
        except Exception as _ms_err:
            log.warning(f"[Corridors][MNT-S13.1] MS bridge error: {_ms_err}")
            ms_full   = {}
            ms_broker = {}

        # ── Merging events + building report ─────────────────────────────────
        await _set_prog({
            "phase":      "merging_events",
            "strategy":   plan.strategy,
            "message_ar": "دمج الأحداث وبناء التقرير…",
        })

        events   = merge_to_events(detections, coords)
        epochs   = sat_analysis.get("epochs_available", [])
        temporal = _build_temporal_data(epochs)
        temporal_narrative = _build_temporal_narrative(
            sat_analysis.get("changes", []), yf, yt
        )
        # Merge MS story into temporal narrative
        try:
            ms_story = build_ms_temporal_story(ms_full, yf, yt)
            if ms_story:
                temporal_narrative = ms_story + temporal_narrative
        except Exception:
            pass

        # Sector ranking from MS + detections
        try:
            sector_ranking = build_sector_ranking(coords, detections, events, ms_full)
        except Exception as _sr_err:
            log.warning(f"[Corridors][MNT-S13.1] Sector ranking error: {_sr_err}")
            sector_ranking = []

        brain_ctx = _build_brain_context(
            corridor_dict, sat_analysis or None, detections, temporal,
            year_from=yf, year_to=yt,
            buffer_m_used=buffer_m_used, temporal_narrative=temporal_narrative,
            ms_broker=ms_broker, sector_ranking=sector_ranking,
        )
        brain_ctx["inferences"] = inferences   # S12.5

        report_ar = _build_report_ar(
            corridor_name, sat_analysis, detections, temporal,
            year_from=yf, year_to=yt,
            buffer_m_used=buffer_m_used, temporal_narrative=temporal_narrative,
            is_segmented=is_segmented, sector_count=sector_count, sectors=sectors,
            events=events,
        )

        status = "completed" if sat_result.get("success") else "failed"
        final_prog = {
            "phase":            status,
            "strategy":         plan.strategy,
            "total_epochs":     len(epochs),
            "total_events":     len(events),
            "detections_found": len(detections),
            "message_ar":       "اكتمل التحليل" if status == "completed" else "فشل التحليل",
        }

        async with pool.acquire() as conn:
            await conn.execute(
                """
                UPDATE workspace.corridor_analyses
                SET status=$2, raw_result=$3::jsonb, detections=$4::jsonb,
                    temporal_data=$5::jsonb, brain_context=$6::jsonb, report_ar=$7,
                    error=$8, progress=$9::jsonb,
                    partial_detections=$4::jsonb, partial_events=$10::jsonb,
                    sector_ranking=$11::jsonb, multi_source_context=$12::jsonb
                WHERE analysis_id=$1::uuid
                """,
                analysis_id, status,
                json.dumps(sat_result),
                json.dumps(detections),
                json.dumps(temporal),
                json.dumps(brain_ctx),
                report_ar,
                sat_result.get("error"),
                json.dumps(final_prog),
                json.dumps(events),
                json.dumps(sector_ranking),
                json.dumps(ms_broker),
            )
        log.info(
            f"[Corridors] Progressive analysis {analysis_id} → {status} "
            f"({len(detections)} dets, {len(events)} events)"
        )

    except Exception as e:
        log.error(f"[Corridors] BG analysis {analysis_id} error: {e}")
        try:
            async with pool.acquire() as conn:
                await conn.execute(
                    """UPDATE workspace.corridor_analyses
                       SET status='failed', error=$2,
                           progress=$3::jsonb
                       WHERE analysis_id=$1::uuid""",
                    analysis_id, str(e),
                    json.dumps({"phase": "failed", "message_ar": f"خطأ: {str(e)[:120]}"}),
                )
        except Exception:
            pass


@router.post("/{corridor_id}/analyze")
async def analyze_corridor(
    corridor_id: str,
    request:     Request,
    body:        Optional[AnalyzeIn] = Body(default=None),
    x_tenant_id: Optional[str] = Header(None),
):
    """
    S12.3 async fix — returns job immediately, analysis runs in background.
    Poll GET /{corridor_id}/analysis for status + results.
    """
    tenant_id = _require_tenant(x_tenant_id)
    pool = _pool(request)

    # ── Fetch corridor ──────────────────────────────────────────────────────
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT corridor_id, name, geometry, buffer_meters, project_id::text, metadata
            FROM workspace.infrastructure_corridors
            WHERE corridor_id = $1::uuid AND tenant_id = $2::uuid
            """,
            corridor_id, uuid.UUID(tenant_id),
        )
    if not row:
        raise HTTPException(status_code=404, detail="Corridor not found")

    geom = row["geometry"] if isinstance(row["geometry"], list) else json.loads(row["geometry"])
    coords: List[Tuple[float, float]] = [tuple(p) for p in geom]  # type: ignore[misc]

    buffer_m_used = (body.buffer_override if body and body.buffer_override else None) or row["buffer_meters"]
    year_from     = body.year_from if body else None
    year_to       = body.year_to   if body else None

    corridor_dict = {
        "corridor_id":   corridor_id,
        "name":          row["name"],
        "geometry":      geom,
        "buffer_meters": buffer_m_used,
        "project_id":    row["project_id"],
        "source":        "maintenance_department",
    }

    # ── Create analysis record (queued) — immediate DB write ───────────────
    async with pool.acquire() as conn:
        analysis_id_row = await conn.fetchrow(
            "INSERT INTO workspace.corridor_analyses (corridor_id, status) VALUES ($1::uuid, 'queued') RETURNING analysis_id",
            corridor_id,
        )
    analysis_id = str(analysis_id_row["analysis_id"])

    # ── Fire-and-forget background task ────────────────────────────────────
    asyncio.create_task(
        _run_corridor_analysis_bg(
            pool=pool,
            analysis_id=analysis_id,
            corridor_id=corridor_id,
            corridor_name=row["name"],
            corridor_dict=corridor_dict,
            coords=coords,
            buffer_m_used=buffer_m_used,
            year_from=year_from,
            year_to=year_to,
        )
    )

    # ── Return immediately (no 504) ─────────────────────────────────────────
    return {
        "analysis_id": analysis_id,
        "corridor_id": corridor_id,
        "status":      "queued",
    }


@router.get("/{corridor_id}/analysis")
async def get_latest_analysis(
    corridor_id: str,
    request:     Request,
    x_tenant_id: Optional[str] = Header(None),
):
    """Return the most recent analysis for a corridor."""
    tenant_id = _require_tenant(x_tenant_id)
    pool = _pool(request)

    # Verify corridor ownership AND get geometry for event recomputation
    async with pool.acquire() as conn:
        corridor_row = await conn.fetchrow(
            "SELECT geometry FROM workspace.infrastructure_corridors "
            "WHERE corridor_id=$1::uuid AND tenant_id=$2::uuid",
            corridor_id, uuid.UUID(tenant_id),
        )
    if not corridor_row:
        raise HTTPException(status_code=404, detail="Corridor not found")

    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT analysis_id, created_at, status, detections,
                   temporal_data, brain_context, report_ar, error,
                   progress, partial_detections, partial_events,
                   sector_ranking, multi_source_context
            FROM workspace.corridor_analyses
            WHERE corridor_id = $1::uuid
            ORDER BY created_at DESC
            LIMIT 1
            """,
            corridor_id,
        )

    if not row:
        return {"has_analysis": False, "corridor_id": corridor_id}

    def _parse(v):
        if v is None:
            return None
        if isinstance(v, (dict, list)):
            return v
        try:
            return json.loads(v)
        except Exception:
            return v

    brain_ctx_parsed = _parse(row["brain_context"]) or {}
    temporal_narrative = (
        brain_ctx_parsed.get("temporal_narrative", [])
        if isinstance(brain_ctx_parsed, dict) else []
    )
    analysis_params = (
        brain_ctx_parsed.get("analysis_params", {})
        if isinstance(brain_ctx_parsed, dict) else {}
    )

    # S12.3 — events from stored detections + corridor geometry
    stored_dets = _parse(row["detections"]) or []
    raw_geom = corridor_row["geometry"]
    corridor_coords = (
        raw_geom if isinstance(raw_geom, list)
        else json.loads(raw_geom) if raw_geom else []
    )
    recomputed_events = merge_to_events(stored_dets, corridor_coords)

    # S12.5 — partial results for in-progress polling
    progress       = _parse(row["progress"]) or {}
    partial_dets   = _parse(row["partial_detections"]) or []
    partial_events = _parse(row["partial_events"]) or []

    return {
        "has_analysis":       True,
        "analysis_id":        str(row["analysis_id"]),
        "corridor_id":        corridor_id,
        "created_at":         row["created_at"].isoformat(),
        "status":             row["status"],
        "detections":         stored_dets,
        "temporal_data":      _parse(row["temporal_data"]) or [],
        "temporal_narrative": temporal_narrative,
        "analysis_params":    analysis_params,
        "brain_context":      brain_ctx_parsed,
        "report_ar":          row["report_ar"],
        "events":             recomputed_events,
        "segmented":          False,
        "sector_count":       1,
        "critical_sectors":   [],
        "error":              row["error"],
        # S12.5 progressive fields
        "progress":              progress,
        "partial_detections":    partial_dets,
        "partial_events":        partial_events,
        # MNT-S13.1 multi-source fields
        "sector_ranking":        _parse(row["sector_ranking"]) or [],
        "multi_source_context":  _parse(row["multi_source_context"]) or {},
    }


@router.post("/{corridor_id}/detections/{detection_id}/work-order", status_code=201)
async def create_work_order_from_detection(
    corridor_id:  str,
    detection_id: str,
    payload:      WorkOrderIn,
    request:      Request,
    x_tenant_id:  Optional[str] = Header(None),
    x_user_role:  Optional[str] = Header(None),
):
    """Create a work order in workspace.work_orders from a detection point."""
    tenant_id = _require_tenant(x_tenant_id)
    pool = _pool(request)

    type_ar = {"leak": "تسرب", "encroachment": "تعدٍّ", "stress": "إجهاد بيئي"}.get(payload.detection_type, payload.detection_type)
    sev_ar  = {"high": "عالية", "medium": "متوسطة", "low": "منخفضة"}.get(payload.severity, payload.severity)

    title_ar = f"[{type_ar}] {payload.detection_label}"
    desc = (
        f"أمر عمل مُنشأ تلقائياً من نتائج تحليل الممر.\n"
        f"المعرّف: {detection_id}\n"
        f"الممر: {corridor_id}\n"
        f"الموقع: {payload.lat:.6f}°N, {payload.lon:.6f}°E\n"
        f"الخطورة: {sev_ar} | الثقة: {payload.confidence}\n"
        f"المصدر: Sentinel-2 L2A (بيانات رصد فعلية)\n"
        + (f"ملاحظات: {payload.notes}" if payload.notes else "")
    )

    wo_type = {"leak": "corrective", "encroachment": "inspection", "stress": "preventive"}.get(payload.detection_type, "corrective")
    priority = "urgent" if payload.severity == "high" else ("normal" if payload.severity == "medium" else "low")

    async with pool.acquire() as conn:
        wo_row = await conn.fetchrow(
            """
            INSERT INTO workspace.work_orders
                (title, title_ar, description, work_type, priority, status,
                 notes, created_by, asset_name, created_at)
            VALUES ($1, $2, $3, $4, $5, 'open', $6, $7, $8, NOW())
            RETURNING id, work_order_number, created_at
            """,
            f"[{payload.detection_type.upper()}] {payload.detection_label}",
            title_ar,
            desc,
            wo_type,
            priority,
            f"corridor:{corridor_id} | detection:{detection_id} | lat:{payload.lat:.6f} lon:{payload.lon:.6f}",
            x_user_role or "maintenance_department",
            f"ممر: {corridor_id[:8]}…",
        )

    return {
        "work_order_id":     wo_row["id"],
        "work_order_number": wo_row["work_order_number"],
        "created_at":        wo_row["created_at"].isoformat() if wo_row["created_at"] else None,
        "corridor_id":       corridor_id,
        "detection_id":      detection_id,
        "title_ar":          title_ar,
        "priority":          priority,
        "status":            "open",
    }
