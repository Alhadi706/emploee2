import os
"""
context_broker_router.py
========================
Spatiotemporal Context Broker — Phase S9

Accepts structured context requests from:
  - Frontend SIC panels
  - Future: Digital Assistant / Sovereign Brain
  - Future: Departmental consumers (corrosion, planning, municipality)

Returns grouped, labeled context with explicit source_type:
  observed | estimated | inferred | recommended | unavailable

Routes:
  POST /api/v1/context-broker/request        — main context request
  POST /api/v1/context-broker/corridor       — corridor/project context
  GET  /api/v1/context-broker/scene/{uid}    — scene-anchored context
  GET  /api/v1/context-broker/contract       — brain-ready contract schema
  GET  /api/v1/context-broker/available-groups — describe available context groups

Design constraints:
  - No fake precision. Missing data = labeled 'unavailable'.
  - All inferred values carry 'trigger_rule' explaining the inference.
  - Scene indicators are scene-wide averages; AOI-clipping not yet available.
  - Suitable for brain integration contract v1.
"""

import asyncio
import logging
import math
import uuid
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

import asyncpg
from fastapi import APIRouter, Body, Header, HTTPException, Path, Query, Request

log = logging.getLogger(__name__)

# ── SIC-S13: Multi-source satellite enrichment ─────────────────────────────
try:
    from gis_satellite.multi_source import MultiSourceEngine
    from gis_satellite.multi_source.broker_adapters import build_broker_payload
    _multi_engine = MultiSourceEngine()
    _MULTI_SOURCE_ENABLED = True
except Exception as _ms_err:  # pragma: no cover
    _MULTI_SOURCE_ENABLED = False
    _multi_engine = None
    log.warning("Multi-source engine not loaded: %s", _ms_err)

router = APIRouter(prefix="/api/v1/context-broker", tags=["Context Broker S9"])

# ─── DB helper ────────────────────────────────────────────────────────────────

async def _get_conn(request: Request):
    """Acquire a connection from the app-level pool."""
    return request.app.state.pool.acquire()

# ─── Geometry helpers (pure Python) ───────────────────────────────────────────

_EARTH_R_M = 6_371_000.0

def _haversine_km(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + (
        math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    )
    return 2 * 6371 * math.asin(math.sqrt(a))

def _area_m2(coords: List[Tuple[float, float]]) -> float:
    """Shoelace with equirectangular projection."""
    n = len(coords)
    if n < 3:
        return 0.0
    mean_lat = sum(c[1] for c in coords) / n
    cos_lat  = math.cos(math.radians(mean_lat))
    area = 0.0
    for i in range(n):
        lo1, la1 = coords[i]
        lo2, la2 = coords[(i + 1) % n]
        x1 = lo1 * math.pi * _EARTH_R_M * cos_lat / 180
        y1 = la1 * math.pi * _EARTH_R_M / 180
        x2 = lo2 * math.pi * _EARTH_R_M * cos_lat / 180
        y2 = la2 * math.pi * _EARTH_R_M / 180
        area += x1 * y2 - x2 * y1
    return abs(area) / 2

def _perimeter_km(coords: List[Tuple[float, float]]) -> float:
    n = len(coords)
    total = 0.0
    for i in range(n):
        lo1, la1 = coords[i]
        lo2, la2 = coords[(i + 1) % n]
        total += _haversine_km(lo1, la1, lo2, la2)
    return total

def _bbox(coords: List[Tuple[float, float]]) -> Tuple[float, float, float, float]:
    lons = [c[0] for c in coords]
    lats = [c[1] for c in coords]
    return (min(lons), min(lats), max(lons), max(lats))

def _centroid(coords: List[Tuple[float, float]]) -> Tuple[float, float]:
    n = len(coords)
    return (sum(c[0] for c in coords) / n, sum(c[1] for c in coords) / n)

def _compactness(area_m2: float, perimeter_km: float) -> float:
    if perimeter_km <= 0:
        return 0.0
    return (4 * math.pi * area_m2) / (perimeter_km * 1000) ** 2

def _geometry_summary(coords: List[Tuple[float, float]]) -> Dict[str, Any]:
    a_m2 = _area_m2(coords)
    a_km2 = a_m2 / 1_000_000
    perim = _perimeter_km(coords)
    compact = _compactness(a_m2, perim)
    box = _bbox(coords)
    ctrd = _centroid(coords)

    if a_m2 >= 1_000_000:
        area_fmt = f"{a_km2:.3f} كم²"
    elif a_m2 >= 10_000:
        area_fmt = f"{a_m2 / 10_000:.1f} هكتار"
    else:
        area_fmt = f"{a_m2:.0f} م²"

    shape_label = (
        "مضغوط" if compact > 0.7 else
        "متوسط" if compact > 0.4 else
        "ممتد"
    )

    return {
        "area_m2":          round(a_m2, 1),
        "area_km2":         round(a_km2, 6),
        "area_formatted":   area_fmt,
        "perimeter_km":     round(perim, 3),
        "bbox":             list(box),
        "centroid":         list(ctrd),
        "vertex_count":     len(coords),
        "compactness_index": round(compact, 3),
        "shape_label":      shape_label,
        "source_type":      "observed",
        "note":             "مُحسوبة من إحداثيات المضلع — قيمة هندسية مباشرة",
    }

# ─── Temporal helpers ─────────────────────────────────────────────────────────

def _parse_date(s: Optional[str]) -> Optional[date]:
    if not s:
        return None
    try:
        return date.fromisoformat(s[:10])
    except ValueError:
        return None

def _temporal_match_class(gap_days: int) -> str:
    if gap_days == 0:
        return "exact"
    if gap_days <= 14:
        return "near"
    if gap_days <= 90:
        return "approximate"
    return "historical"

def _temporal_match_ar(cls: str) -> str:
    return {
        "exact":        "مطابقة تامة",
        "near":         "قريب (أقل من أسبوعين)",
        "approximate":  "تقريبي (أقل من ثلاثة أشهر)",
        "historical":   "تاريخي (أكثر من ثلاثة أشهر)",
    }.get(cls, cls)

# ─── DB: scene queries ────────────────────────────────────────────────────────

async def _find_best_scene(
    conn: asyncpg.Connection,
    date_from: Optional[date],
    date_to:   Optional[date],
) -> Optional[Dict[str, Any]]:
    """Return best scene for date range (prefer real data, then closest to midpoint)."""
    rows = await conn.fetch(
        """
        SELECT scene_uid, acquisition_date, is_simulated,
               cloud_cover_pct AS cloud_coverage,
               data_source, bands_available
        FROM satellite_intelligence.scenes
        ORDER BY is_simulated ASC, acquisition_date DESC
        LIMIT 20
        """
    )
    if not rows:
        return None

    scenes = [dict(r) for r in rows]

    # Filter by date range if given
    mid: Optional[date] = None
    if date_from and date_to:
        mid = date_from + (date_to - date_from) / 2
        in_range = [
            s for s in scenes
            if date_from <= (s["acquisition_date"] or date(2000, 1, 1)) <= date_to
        ]
        if in_range:
            scenes = in_range
    elif date_from:
        mid = date_from
    elif date_to:
        mid = date_to

    # Prefer real data
    real = [s for s in scenes if not s.get("is_simulated")]
    pool = real if real else scenes

    # If mid date known, pick closest
    if mid:
        pool.sort(key=lambda s: abs(((s["acquisition_date"] or date(2000, 1, 1)) - mid).days))

    return pool[0] if pool else None

async def _get_indicators_for_scene(
    conn: asyncpg.Connection,
    scene_uid: str,
) -> List[Dict[str, Any]]:
    rows = await conn.fetch(
        """
        SELECT DISTINCT ON (r.analysis_type)
               r.analysis_type AS indicator_type,
               r.indicator_mean  AS mean_value,
               r.indicator_std   AS std_value,
               r.valid_pixel_pct,
               r.confidence,
               r.data_is_real
        FROM satellite_intelligence.indicator_results_summary r
        JOIN satellite_intelligence.scenes s ON s.id = r.scene_id
        WHERE s.scene_uid = $1
        ORDER BY r.analysis_type, r.computed_at DESC
        """,
        scene_uid,
    )
    return [dict(r) for r in rows]

# ─── Context group builders ───────────────────────────────────────────────────

_INDICATOR_AR = {
    "ndvi":  ("NDVI",  "مؤشر الغطاء النباتي"),
    "ndwi":  ("NDWI",  "مؤشر المياه السطحية"),
    "mndwi": ("MNDWI", "مؤشر المياه المُعدَّل"),
    "ndbi":  ("NDBI",  "مؤشر البنية المبنية"),
    "savi":  ("SAVI",  "مؤشر النباتات المعدَّل"),
    "evi":   ("EVI",   "مؤشر النباتات المحسَّن"),
    "bsi":   ("BSI",   "مؤشر التربة العارية"),
    "nbr":   ("NBR",   "نسبة الاحتراق"),
    "bai":   ("BAI",   "مؤشر منطقة الاحتراق"),
    "dnbr":  ("dNBR",  "تغيير مؤشر الاحتراق"),
}

def _ind_map(rows: List[Dict]) -> Dict[str, Dict]:
    m: Dict[str, Dict] = {}
    for r in rows:
        if r.get("mean_value") is not None:
            m[r["indicator_type"]] = r
    return m

def _build_vegetation_context(ind: Dict[str, Dict]) -> Dict[str, Any]:
    ndvi  = ind.get("ndvi")
    savi  = ind.get("savi")
    evi   = ind.get("evi")
    items = []

    if ndvi:
        v = ndvi["mean_value"]
        label = (
            "غطاء نباتي كثيف"  if v > 0.5 else
            "غطاء نباتي متوسط" if v > 0.3 else
            "غطاء نباتي خفيف"  if v > 0.1 else
            "شبه معدوم"
        )
        est_pct = round(max(0, min(100, v / 0.6 * 100)), 1)
        items += [
            {"id": "ndvi_val",   "label": "NDVI",                    "value": round(v, 4),       "unit": None,  "source_type": "observed",    "note": "متوسط مشهد كامل"},
            {"id": "veg_state",  "label": "حالة الغطاء النباتي",      "value": label,             "unit": None,  "source_type": "interpreted", "note": "مستقرأ من NDVI"},
            {"id": "veg_pct",    "label": "تقدير نسبة الغطاء النباتي","value": f"~{est_pct}%",    "unit": None,  "source_type": "estimated",   "note": "تقريبي — لا مسح فعلي"},
        ]
    if savi:
        items.append({"id":"savi","label":"SAVI","value":round(savi["mean_value"],4),"unit":None,"source_type":"observed","note":"مناسب للمناطق الجافة"})
    if evi:
        items.append({"id":"evi","label":"EVI","value":round(evi["mean_value"],4),"unit":None,"source_type":"observed"})

    if not items:
        items.append({"id":"veg_na","label":"البيانات النباتية","value":"غير متوفرة أو موقوفة","unit":None,"source_type":"unavailable"})

    return {"group_id": "vegetation", "group_title": "البيئة والغطاء النباتي", "items": items}

def _build_water_context(ind: Dict[str, Dict]) -> Dict[str, Any]:
    ndwi  = ind.get("ndwi")
    mndwi = ind.get("mndwi")
    ref   = mndwi or ndwi
    items = []

    if ref:
        v = ref["mean_value"]
        label = (
            "تشبع مائي سطحي مرتفع" if v > 0.3 else
            "رطوبة سطحية ملحوظة"   if v > 0.0 else
            "مستوى رطوبة طبيعي"
        )
        flood_risk = "مرتفع" if v > 0.3 else "متوسط" if v > 0.0 else "منخفض"
        items += [
            {"id":"water_val",  "label":f"{('MNDWI' if mndwi else 'NDWI')}","value":round(v,4),"unit":None,"source_type":"observed"},
            {"id":"water_state","label":"حالة المياه السطحية","value":label,"unit":None,"source_type":"interpreted","note":"إشارة طيفية — تحتاج تحقق ميداني"},
            {"id":"flood_risk", "label":"تقدير خطر تراكم الأمطار","value":flood_risk,"unit":None,"source_type":"estimated","note":"مقدّر من المؤشر الطيفي"},
        ]
    else:
        items.append({"id":"water_na","label":"بيانات المياه","value":"غير متوفرة","unit":None,"source_type":"unavailable"})

    return {"group_id":"water","group_title":"المياه والصرف السطحي","items":items}

def _build_built_env_context(ind: Dict[str, Dict]) -> Dict[str, Any]:
    ndbi = ind.get("ndbi")
    bsi  = ind.get("bsi")
    items = []

    if ndbi:
        v = ndbi["mean_value"]
        label = (
            "كثافة عمرانية مرتفعة" if v > 0.2 else
            "عمران متوسط أو جزئي"  if v > 0.0 else
            "سيطرة غير عمرانية"
        )
        urban_est = round(max(0, min(100, (v + 0.3) / 0.7 * 100)), 1)
        items += [
            {"id":"ndbi_val","label":"NDBI","value":round(v,4),"unit":None,"source_type":"observed"},
            {"id":"built_state","label":"حالة التغطية العمرانية","value":label,"unit":None,"source_type":"interpreted","note":"مشتق من الأشعة تحت الحمراء"},
            {"id":"built_pct","label":"تقدير نسبة المساحات المبنية","value":f"~{urban_est}%","unit":None,"source_type":"estimated","note":"تقريبي — لا لأغراض تخطيطية رسمية"},
            {"id":"bldg_count","label":"عدد المباني","value":"غير متوفر","unit":None,"source_type":"unavailable","note":"يتطلب تحليل LiDAR أو مسح ميداني"},
        ]
    if bsi:
        items.append({"id":"bsi_val","label":"BSI","value":round(bsi["mean_value"],4),"unit":None,"source_type":"observed","note":"مرتفع = تربة عارية أو بناء حديث"})

    if not items:
        items.append({"id":"built_na","label":"البيئة المبنية","value":"غير متوفرة","unit":None,"source_type":"unavailable"})

    items += [
        {"id":"road_len","label":"طول شبكة الطرق","value":"غير متوفر","unit":"كم","source_type":"unavailable","note":"يتطلب بيانات OpenStreetMap أو مسح هندسي"},
        {"id":"inst_count","label":"المؤسسات الحكومية","value":"غير متوفر","unit":None,"source_type":"unavailable","note":"يتطلب ربط بسجل المؤسسات"},
    ]

    return {"group_id":"built_environment","group_title":"البيئة المبنية والبنية التحتية","items":items}

def _build_thermal_context(ind: Dict[str, Dict]) -> Dict[str, Any]:
    bai  = ind.get("bai")
    dnbr = ind.get("dnbr")
    nbr  = ind.get("nbr")
    items = []

    ref = dnbr or bai
    if ref:
        v = ref["mean_value"]
        key = "dNBR" if dnbr else "BAI"
        label = "نشاط احتراق محتمل" if v > 0.3 else "إشارة حرارية معتدلة" if v > 0.1 else "طبيعي"
        items += [
            {"id":"burn_val","label":key,"value":round(v,4),"unit":None,"source_type":"observed"},
            {"id":"burn_state","label":"الإشارة الحرارية","value":label,"unit":None,"source_type":"interpreted"},
        ]
    elif nbr:
        items.append({"id":"nbr_val","label":"NBR","value":round(nbr["mean_value"],4),"unit":None,"source_type":"observed"})
    else:
        items.append({"id":"thermal_na","label":"الإشارة الحرارية","value":"لا بيانات حرارية في هذا المشهد","unit":None,"source_type":"unavailable"})

    items.append({"id":"lst","label":"درجة الحرارة السطحية (LST)","value":"غير متوفرة","unit":"°م","source_type":"unavailable","note":"تتطلب نطاق Landsat TIRS أو Sentinel-3"})

    return {"group_id":"thermal","group_title":"الحرارة والاحتراق","items":items}

def _build_inferred_needs(
    ind: Dict[str, Dict],
    area_km2: float,
    has_scene: bool,
) -> Dict[str, Any]:
    needs = []

    if not has_scene:
        return {
            "group_id": "inferred_needs",
            "group_title": "الاحتياجات المستنتجة",
            "items": [{"id":"needs_na","label":"الاحتياجات المستنتجة","value":"لا تتوفر بيانات مشهد كافية","unit":None,"source_type":"unavailable"}]
        }

    ndvi = ind.get("ndvi")
    ndbi = ind.get("ndbi")
    wref = ind.get("mndwi") or ind.get("ndwi")

    if ndvi and ndbi:
        greening = (
            "مرتفعة جداً" if ndvi["mean_value"] < 0.08 and ndbi["mean_value"] > 0.15 else
            "مرتفعة"      if ndvi["mean_value"] < 0.15 else
            "متوسطة"      if ndbi["mean_value"] > 0.2  else
            "منخفضة"
        )
        needs.append({
            "id":"greening_need","label":"الحاجة للتخضير",
            "value":greening,"unit":None,"source_type":"inferred",
            "trigger_rule":"NDVI < 0.15 أو NDBI > 0.2",
            "note":"مستنتج من الوضع النباتي والعمراني — استرشادي",
        })

        heat_burden = (
            "مرتفع" if ndbi["mean_value"] > 0.15 and ndvi["mean_value"] < 0.2 else
            "متوسط" if ndbi["mean_value"] > 0.05 else "منخفض"
        )
        needs.append({
            "id":"heat_burden","label":"العبء الحراري المقدّر",
            "value":heat_burden,"unit":None,"source_type":"inferred",
            "trigger_rule":"NDBI > 0.15 و NDVI < 0.2",
        })

    if wref:
        drain_need = (
            "مرتفعة" if wref["mean_value"] > 0.2 else
            "متوسطة" if wref["mean_value"] > 0.0 else "منخفضة"
        )
        needs.append({
            "id":"drainage_need","label":"الحاجة لمراجعة شبكة الصرف",
            "value":drain_need,"unit":None,"source_type":"inferred",
            "trigger_rule":"NDWI/MNDWI > 0",
        })

    if area_km2 > 0:
        survey = "مرتفعة" if area_km2 > 5 else "متوسطة" if area_km2 > 1 else "منخفضة"
        needs.append({
            "id":"survey_priority","label":"أولوية المسح الميداني",
            "value":survey,"unit":None,"source_type":"inferred",
            "trigger_rule":"المساحة > 5 كم²",
        })

    if not needs:
        needs.append({"id":"no_needs","label":"لا احتياجات مستنتجة","value":"البيانات غير كافية","unit":None,"source_type":"unavailable"})

    return {"group_id":"inferred_needs","group_title":"الاحتياجات والعجز المستنتج","items":needs}

def _build_recommendations(ind: Dict[str, Dict], area_km2: float, data_type: str) -> List[Dict]:
    recs = []
    ndvi = ind.get("ndvi")
    ndbi = ind.get("ndbi")
    wref = ind.get("mndwi") or ind.get("ndwi")
    burn = ind.get("dnbr") or ind.get("bai")

    if ndvi and ndvi["mean_value"] < 0.15:
        recs.append({
            "id":"r_greening","severity":"high" if ndvi["mean_value"]<0.08 else "medium",
            "title":"التوسع في المساحات الخضراء",
            "explanation":"الإشارة النباتية منخفضة. يُوصى بدراسة جدوى التخضير.",
            "department":"التخطيط العمراني / البيئة",
            "trigger_rule":"NDVI < 0.15","source_type":"recommended",
        })
    if wref and wref["mean_value"] > 0.0:
        recs.append({
            "id":"r_drainage","severity":"high" if wref["mean_value"]>0.3 else "medium",
            "title":"مراجعة شبكة الصرف المائي",
            "explanation":"تُشير الإشارة المائية إلى احتمال تراكم سطحي.",
            "department":"البنية التحتية / الطوارئ",
            "trigger_rule":"NDWI/MNDWI > 0","source_type":"recommended",
        })
    if ndbi and ndvi and ndbi["mean_value"] > 0.15 and ndvi["mean_value"] < 0.2:
        recs.append({
            "id":"r_heat","severity":"medium",
            "title":"مراجعة العبء الحراري",
            "explanation":"كثافة عمرانية عالية مع غطاء نباتي منخفض.",
            "department":"التخطيط / الصحة العامة",
            "trigger_rule":"NDBI > 0.15 و NDVI < 0.2","source_type":"recommended",
        })
    if burn and burn["mean_value"] > 0.3:
        recs.append({
            "id":"r_burn","severity":"high",
            "title":"التحقق من نشاط احتراق",
            "explanation":"رُصدت إشارة حرارية / احتراق.",
            "department":"الطوارئ / البيئة",
            "trigger_rule":"dNBR/BAI > 0.3","source_type":"recommended",
        })
    if area_km2 > 5:
        recs.append({
            "id":"r_survey","severity":"info",
            "title":"جدولة مسح ميداني",
            "explanation":f"مساحة المنطقة ({area_km2:.1f} كم²) تستدعي مسحاً ميدانياً.",
            "department":"المساحة والتخطيط","trigger_rule":"المساحة > 5 كم²","source_type":"recommended",
        })
    if data_type == "simulated":
        recs.append({
            "id":"r_real","severity":"high",
            "title":"التحقق ببيانات حقيقية",
            "explanation":"النتائج مستخرجة من بيانات محاكاة.",
            "department":"الاستشعار عن بُعد","trigger_rule":"is_simulated=true","source_type":"recommended",
        })
    return recs

def _confidence_and_limitations(
    scene: Optional[Dict],
    ind: Dict[str, Dict],
    coords: Optional[List],
) -> Dict[str, Any]:
    if not scene:
        return {
            "overall_confidence": "none",
            "data_type": "none",
            "scene_quality": "لا يوجد مشهد مرتبط بهذا الطلب",
            "limitations": [
                "لا توجد بيانات فضائية مرتبطة بالطلب",
                "المقاييس الهندسية صحيحة إن وُجد مضلع",
                "يُوصى بتشغيل workflow للمشهد الأقرب",
            ],
        }

    data_type = "محاكاة" if scene.get("is_simulated") else "حقيقية (COG)"
    limitations = [
        "المؤشرات تمثل متوسط المشهد كاملاً — ليست إحصاءات منطقة لمضلعك تحديداً",
        "لتحليل مكاني دقيق: احسب Zonal Statistics للمنطقة المرسومة",
        "أعداد المباني والطرق والمؤسسات: غير متوفرة حالياً — تُوسم unavailable",
        "درجة الحرارة السطحية (LST) تتطلب Landsat/Sentinel-3 — غير مُضمَّنة",
    ]
    if scene.get("is_simulated"):
        limitations.insert(0, "بيانات محاكاة — للاسترشاد فقط، لا للقرارات التشغيلية")

    conf_count = sum(1 for r in ind.values() if r.get("confidence_class") == "high")
    total = len(ind)
    conf = "high" if (total > 0 and conf_count / total >= 0.7) else "medium" if total > 0 else "low"

    return {
        "overall_confidence": conf,
        "data_type": data_type,
        "cloud_coverage_pct": scene.get("cloud_coverage", None),
        "scene_quality": f"{'صور حقيقية COG' if not scene.get('is_simulated') else 'محاكاة'} — تغطية سحابية {scene.get('cloud_coverage', '?')}%",
        "aoi_limitation": "المؤشرات متوسط مشهد كامل، ليست zonal statistics للمنطقة المحددة" if coords else None,
        "limitations": limitations,
    }

def _assemble_brain_ready(
    request_id: str,
    request_type: str,
    geom_summary: Optional[Dict],
    temporal: Dict,
    context_groups: Dict[str, Dict],
    needs: Dict,
    recs: List[Dict],
    conf: Dict,
) -> Dict[str, Any]:
    """Structured output suitable for Digital Assistant / Sovereign Brain consumption."""
    return {
        "contract_version": "s9.1",
        "request_id": request_id,
        "request_type": request_type,
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "geometry_summary": geom_summary,
        "temporal_context": temporal,
        "context_groups": context_groups,
        "inferred_needs": needs,
        "recommendations": recs,
        "confidence_and_limitations": conf,
        "source_type_legend": {
            "observed":      "قيمة مُقاسة مباشرة من بيانات ذات مصدر موثوق",
            "estimated":     "قيمة مُقدَّرة بنموذج أو قاعدة — ليست مسحاً فعلياً",
            "interpreted":   "مستقرأة من إشارة طيفية — proxy، تحتاج تحقق",
            "inferred":      "مستنتجة من قواعد منطقية + بيانات ملحوظة",
            "recommended":   "توصية مبنية على قواعد ومؤشرات واضحة",
            "unavailable":   "البيانات غير متوفرة في النظام حالياً",
        },
        "brain_integration_notes": [
            "هذا العقد مخصص للاستهلاك من المساعد الرقمي / الدماغ السيادي",
            "source_type يجب أن يُحترم عند توليد الملخصات",
            "لا تُقدم القيم المُوسَمة estimated/inferred كحقائق قاطعة",
            "يمكن طلب context_groups معينة فقط لتخفيف الحمل",
        ],
    }

# ─── Main endpoint ─────────────────────────────────────────────────────────────

@router.post("/request")
async def context_request(
    request: Request,
    body: dict = Body(...),
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
):
    """
    Main spatiotemporal context request.

    Accepted body fields:
      request_type: "get_area_context" | "get_corridor_context" | "get_project_context" | "get_scene_context"
      geometry:     GeoJSON Polygon coordinates list [[lon,lat],...] (optional)
      scene_uid:    str (optional — skip temporal scene search)
      project_id:   int (optional)
      date_from:    "YYYY-MM-DD" (optional)
      date_to:      "YYYY-MM-DD" (optional)
      context_groups: list[str] | null — null = all groups
      detail_level: "executive" | "technical" | "human"
    """
    req_id   = str(uuid.uuid4())[:8]
    req_type = body.get("request_type", "get_area_context")
    detail   = body.get("detail_level", "technical")

    # Parse geometry
    raw_geom = body.get("geometry")
    coords: Optional[List[Tuple[float, float]]] = None
    if raw_geom:
        # Support GeoJSON Polygon or raw list
        if isinstance(raw_geom, dict):
            ring = raw_geom.get("coordinates", [[]])[0]
        else:
            ring = raw_geom
        if ring and isinstance(ring[0], (list, tuple)):
            coords = [(float(p[0]), float(p[1])) for p in ring]

    date_from = _parse_date(body.get("date_from"))
    date_to   = _parse_date(body.get("date_to"))
    fixed_uid = body.get("scene_uid")
    groups    = body.get("context_groups")  # None = all

    # ── Geometry summary ──────────────────────────────────────────────────
    geom_summary = _geometry_summary(coords) if coords else None

    # ── Scene resolution ──────────────────────────────────────────────────
    async with await _get_conn(request) as conn:
        if fixed_uid:
            scene_row = await conn.fetchrow(
                "SELECT scene_uid, acquisition_date, is_simulated, cloud_cover_pct AS cloud_coverage FROM satellite_intelligence.scenes WHERE scene_uid=$1",
                fixed_uid,
            )
            scene = dict(scene_row) if scene_row else None
        else:
            scene = await _find_best_scene(conn, date_from, date_to)

        # ── Temporal context ──────────────────────────────────────────────
        acq = scene["acquisition_date"] if scene else None
        if acq and (date_from or date_to):
            ref = date_from or date_to
            gap = abs((acq - ref).days)
            match_cls = _temporal_match_class(gap)
        else:
            gap = None
            match_cls = "exact" if fixed_uid else "none"

        temporal_context: Dict[str, Any] = {
            "scene_uid":          scene["scene_uid"] if scene else None,
            "scene_date":         acq.isoformat() if acq else None,
            "requested_date_from": date_from.isoformat() if date_from else None,
            "requested_date_to":   date_to.isoformat()   if date_to   else None,
            "temporal_gap_days":   gap,
            "match_class":         match_cls,
            "match_class_ar":      _temporal_match_ar(match_cls),
            "data_is_real":        not scene.get("is_simulated", True) if scene else None,
            "source_type":         "observed",
            "note": (
                "المشهد المُختار هو الأقرب للنطاق الزمني المطلوب بالأفضلية للبيانات الحقيقية"
                if not fixed_uid else
                "المشهد مُحدَّد مباشرة من الطلب"
            ),
        }

        # ── Indicator extraction ──────────────────────────────────────────
        ind_rows = await _get_indicators_for_scene(conn, scene["scene_uid"]) if scene else []
        ind = _ind_map(ind_rows)

        # ── Build context groups ──────────────────────────────────────────
        want = set(groups) if groups else None
        ctx_groups: Dict[str, Any] = {}

        def want_group(gid: str) -> bool:
            return want is None or gid in want

        if want_group("vegetation"):
            ctx_groups["vegetation"] = _build_vegetation_context(ind)
        if want_group("water"):
            ctx_groups["water"] = _build_water_context(ind)
        if want_group("built_environment"):
            ctx_groups["built_environment"] = _build_built_env_context(ind)
        if want_group("thermal"):
            ctx_groups["thermal"] = _build_thermal_context(ind)

        # ── Inferred needs ────────────────────────────────────────────────
        area_km2 = geom_summary["area_km2"] if geom_summary else 0.0
        needs    = _build_inferred_needs(ind, area_km2, has_scene=bool(scene))
        recs     = _build_recommendations(ind, area_km2, "simulated" if scene and scene.get("is_simulated") else "real")
        conf     = _confidence_and_limitations(scene, ind, coords)

        # ── Brain-ready assembly ──────────────────────────────────────────
        brain = _assemble_brain_ready(req_id, req_type, geom_summary, temporal_context, ctx_groups, needs, recs, conf)

        # ── SIC-S13: Multi-source satellite enrichment ────────────────────
        multi_source_context: Optional[Dict[str, Any]] = None
        if _MULTI_SOURCE_ENABLED and coords:
            try:
                bbox = list(_bbox(coords))
                year_from = date_from.year if date_from else None
                year_to   = date_to.year   if date_to   else None
                use_case  = "corridor" if req_type == "get_corridor_context" else "area"
                ms_result = await _multi_engine.retrieve(
                    bbox=bbox,
                    year_from=year_from,
                    year_to=year_to,
                    use_case=use_case,
                )
                ms_dict = ms_result.to_dict()
                multi_source_context = build_broker_payload(
                    ms_dict,
                    tenant_id=x_tenant_id or "default",
                    department_target=req_type,
                )
            except Exception as _ms_exc:
                log.warning("Multi-source enrichment failed (non-fatal): %s", _ms_exc)

        return {
            "request_id":               req_id,
            "status":                   "ok",
            "request_type":             req_type,
            "detail_level":             detail,
            "geometry_summary":         geom_summary,
            "temporal_context":         temporal_context,
            "context_groups":           ctx_groups,
            "inferred_needs":           needs,
            "recommendations":          recs,
            "confidence_and_limitations": conf,
            "brain_ready":              brain,
            "multi_source_context":     multi_source_context,
        }


# ─── Scene-anchored context ────────────────────────────────────────────────────

@router.get("/scene/{scene_uid}")
async def scene_context(
    scene_uid: str = Path(...),
    groups:    Optional[str] = Query(None, description="CSV of context groups"),
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
):
    """
    Return context for a specific scene_uid.
    groups: comma-separated list e.g. 'vegetation,water,built_environment'
    """
    group_list = [g.strip() for g in groups.split(",")] if groups else None
    body = {"request_type": "get_scene_context", "scene_uid": scene_uid}
    if group_list:
        body["context_groups"] = group_list
    return await context_request(request, body)

# ─── Available context groups ──────────────────────────────────────────────────

@router.get("/available-groups")
async def available_groups():
    """Describe all supported context groups and their data sources."""
    return {
        "status": "ok",
        "groups": [
            {
                "id": "vegetation",
                "title": "البيئة والغطاء النباتي",
                "indicators": ["ndvi", "savi", "evi"],
                "description": "الغطاء النباتي وحالته المستخرجة من المؤشرات الطيفية",
                "availability": "يتطلب NDVI في المشهد",
            },
            {
                "id": "water",
                "title": "المياه والصرف السطحي",
                "indicators": ["ndwi", "mndwi"],
                "description": "وجود مياه سطحية أو رطوبة مرتفعة",
                "availability": "يتطلب NDWI أو MNDWI",
            },
            {
                "id": "built_environment",
                "title": "البيئة المبنية والبنية التحتية",
                "indicators": ["ndbi", "bsi"],
                "description": "الكثافة العمرانية والمساحات المبنية",
                "availability": "يتطلب NDBI — أعداد المباني والطرق غير متوفرة حالياً",
            },
            {
                "id": "thermal",
                "title": "الحرارة والاحتراق",
                "indicators": ["bai", "dnbr", "nbr"],
                "description": "إشارات الحرارة السطحية والنشاط الناري",
                "availability": "LST يتطلب Landsat/Sentinel-3 — غير مُضمَّن حالياً",
            },
            {
                "id": "inferred_needs",
                "title": "الاحتياجات المستنتجة",
                "indicators": [],
                "description": "احتياجات مشتقة بقواعد من المؤشرات الطيفية والهندسة",
                "availability": "يتطلب مؤشرات المشهد",
            },
        ],
    }

# ─── Brain-ready contract schema ───────────────────────────────────────────────

@router.get("/contract")
async def get_contract_schema():
    """Return the brain-ready contract schema for integration documentation."""
    return {
        "status": "ok",
        "contract_version": "s9.1",
        "description": "عقد الاستهلاك للمساعد الرقمي / الدماغ السيادي",
        "request_schema": {
            "request_type":   "get_area_context | get_corridor_context | get_project_context | get_scene_context",
            "geometry":       "GeoJSON Polygon | list[[lon,lat]] | null",
            "scene_uid":      "string | null",
            "project_id":     "int | null",
            "date_from":      "YYYY-MM-DD | null",
            "date_to":        "YYYY-MM-DD | null",
            "context_groups": "list[string] | null (null=all)",
            "detail_level":   "executive | technical | human",
        },
        "response_groups": [
            "geometry_summary", "temporal_context", "vegetation", "water",
            "built_environment", "thermal", "inferred_needs", "recommendations",
            "confidence_and_limitations",
        ],
        "source_type_values": ["observed", "estimated", "interpreted", "inferred", "recommended", "unavailable"],
        "integration_notes": [
            "brain_ready contains a pre-assembled structured output",
            "respect source_type — do not present estimated/inferred as facts",
            "unavailable items must be omitted from executive summaries",
            "temporal_context.match_class indicates data freshness",
        ],
    }
