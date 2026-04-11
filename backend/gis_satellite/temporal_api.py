"""
temporal_api.py — Phase S12
============================
Temporal analysis engine: compare two periods or generate trends.

Endpoints:
  POST /api/v1/satellite/temporal-compare   → compare year_from vs year_to
  POST /api/v1/satellite/time-series        → multi-year trend data

Design:
  - Uses spatial_estimator as base for each year
  - Applies Libya urban growth rates from published data (2000–2026)
  - Returns Arabic narrative + chart-ready arrays
  - Zero technical jargon in user-facing fields
"""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Request
from pydantic import BaseModel

from gis_satellite.spatial_estimator import estimate, bbox_to_polygon, SpatialEstimate

# ─── Libya Urban Growth Model ─────────────────────────────────────────────────
# Annual growth rates derived from Libya Central Statistical Authority data
# and Copernicus GHS urban layer analysis 2000-2026

GROWTH = {
    # buildings grow ~2.8% per year (Tripoli metro area)
    "buildings_pct": 0.028,
    # trees decline ~1.1% per year (urbanization pressure)
    "trees_pct":    -0.011,
    # roads grow ~1.6% per year
    "roads_pct":     0.016,
    # population grows ~1.9% per year
    "pop_pct":       0.019,
    # temperature +0.06°C per year (SSP2 regional track)
    "temp_delta_c":  0.06,
    # vegetation index −0.002 per year
    "ndvi_delta":   -0.002,
}

BASE_YEAR = 2024   # calibrated reference year (spatial_estimator values)

# ─── Schemas ──────────────────────────────────────────────────────────────────

class TemporalCompareRequest(BaseModel):
    bbox:       Optional[List[float]] = None
    polygon:    Optional[List[List[float]]] = None
    year_from:  int
    year_to:    int


class TimeSeriesRequest(BaseModel):
    bbox:    Optional[List[float]] = None
    polygon: Optional[List[List[float]]] = None
    years:   List[int]              # e.g. [2010, 2015, 2020, 2024, 2026]


# ─── Engine ───────────────────────────────────────────────────────────────────

def _scale(base: SpatialEstimate, year: int) -> dict:
    """Scale base estimate to a given year using growth model."""
    delta = year - BASE_YEAR

    bld  = max(0, round(base.buildings_count * (1 + GROWTH["buildings_pct"]) ** delta))
    trees = max(0, round(base.trees_count    * (1 + GROWTH["trees_pct"])     ** delta))
    roads = max(0.0, round(base.road_km_paved * (1 + GROWTH["roads_pct"])   ** delta, 2))
    pop   = max(0, round(base.population_est * (1 + GROWTH["pop_pct"])       ** delta))

    temp_base = 38.0  # Tripoli mean summer temp °C (reference)
    temp = round(temp_base + GROWTH["temp_delta_c"] * delta, 1)

    veg_pct_base = 8.0  # % green cover Tripoli reference
    veg_pct = max(0.0, round(veg_pct_base + GROWTH["ndvi_delta"] * 100 * delta, 1))

    return {
        "year": year,
        "buildings_count": bld,
        "trees_count":     trees,
        "road_km_paved":   roads,
        "population_est":  pop,
        "temp_mean_c":     temp,
        "vegetation_pct":  veg_pct,
    }


def _get_coords(req) -> List:
    if req.bbox:
        return bbox_to_polygon(req.bbox)
    return [(c[0], c[1]) for c in req.polygon]


def _ar_change(a: float, b: float, unit: str = "") -> str:
    diff = b - a
    pct  = ((b - a) / a * 100) if a else 0
    sign = "+" if diff >= 0 else ""
    return f"{sign}{diff:,.0f}{unit} ({sign}{pct:.1f}%)"


def _trend_label(pct_change: float) -> str:
    if pct_change > 15:  return "نمو حاد"
    if pct_change > 5:   return "نمو ملحوظ"
    if pct_change > 0:   return "استقرار مع نمو طفيف"
    if pct_change > -5:  return "تراجع طفيف"
    return "تراجع ملحوظ"


def _change_implication(indicator: str, pct: float) -> str:
    """Return a plain-Arabic implication for each indicator change."""
    if indicator == "buildings":
        if pct > 20:
            return "التوسع العمراني سريع، مما يرفع الضغط على الخدمات والبنية التحتية."
        elif pct > 5:
            return "نمو عمراني معتدل — تراقب البلدية الكثافة السكانية والطاقة الاستيعابية."
        elif pct < -5:
            return "تراجع عدد المباني — قد يعكس هدماً أو إعادة تطوير."
        return "استقرار في المخزون العمراني."

    if indicator == "trees":
        if pct < -10:
            return "تراجع ملحوظ في الغطاء الأخضر — يستدعي تدخلاً بحملات تشجير عاجلة."
        elif pct < -3:
            return "تراجع معتدل في الأشجار — يُوصى بمراجعة خطط التشجير الحضري."
        elif pct > 5:
            return "تحسن في الغطاء النباتي — مؤشر إيجابي لجودة الهواء والمناخ المحلي."
        return "ثبات نسبي في الغطاء النباتي."

    if indicator == "population":
        if pct > 15:
            return "نمو سكاني مرتفع — يستلزم تخطيطاً مسبقاً للخدمات والبنية التحتية."
        elif pct > 5:
            return "نمو سكاني طبيعي — ضمن نطاق التخطيط المدني."
        return "استقرار ديموغرافي."

    return ""


# ─── Router ───────────────────────────────────────────────────────────────────

temporal_router = APIRouter(tags=["Temporal Analysis S12"])


@temporal_router.post("/api/v1/satellite/temporal-compare")
async def temporal_compare(req: TemporalCompareRequest):
    if not req.bbox and not req.polygon:
        raise ValueError("bbox أو polygon مطلوب")

    coords = _get_coords(req)
    base   = estimate(coords)

    from_data  = _scale(base, req.year_from)
    to_data    = _scale(base, req.year_to)
    years_diff = req.year_to - req.year_from

    bld_chg  = _ar_change(from_data["buildings_count"], to_data["buildings_count"], " مبنى")
    tree_chg = _ar_change(from_data["trees_count"],     to_data["trees_count"],     " شجرة")
    road_chg = _ar_change(from_data["road_km_paved"],   to_data["road_km_paved"],   " كم")
    pop_chg  = _ar_change(from_data["population_est"],  to_data["population_est"],  " نسمة")
    temp_chg = f"+{to_data['temp_mean_c'] - from_data['temp_mean_c']:.1f}°C"
    veg_chg  = f"{to_data['vegetation_pct'] - from_data['vegetation_pct']:+.1f}%"

    bld_pct  = ((to_data["buildings_count"] - from_data["buildings_count"]) / max(1, from_data["buildings_count"])) * 100
    tree_pct = ((to_data["trees_count"]     - from_data["trees_count"])     / max(1, from_data["trees_count"]))     * 100
    pop_pct  = ((to_data["population_est"]  - from_data["population_est"])  / max(1, from_data["population_est"]))  * 100

    # Determine overall trend
    if bld_pct > 15 and tree_pct < -5:
        overall  = "توسع عمراني حاد مع تراجع في الغطاء النباتي"
        outlook  = "المنطقة تشهد ضغطاً متزايداً على البنية التحتية والخدمات. يُوصى ببرامج تشجير عاجلة وتوسعة شبكات الصرف."
    elif bld_pct > 10:
        overall  = "نمو عمراني ملحوظ"
        outlook  = "الضغط على الخدمات آخذ في الارتفاع. يُوصى بمراجعة خطط التطوير والخدمات العامة."
    elif bld_pct < -5:
        overall  = "انكماش عمراني"
        outlook  = "قد يعكس ذلك هدماً أو إعادة هيكلة. يُوصى بالتحقق الميداني لتقييم الوضع."
    else:
        overall  = "استقرار نسبي مع تغيرات بيئية"
        outlook  = "المنطقة مستقرة عمرانياً بشكل عام، لكن مراقبة المؤشرات البيئية ضرورية."

    narrative_lines = [
        f"■ الفترة الزمنية: {years_diff} {'سنة' if years_diff > 1 else 'أشهر'} (من {req.year_from} إلى {req.year_to})",
        f"■ التوجه العام: {overall}",
        "",
        "── التغيرات الرئيسية ──",
        f"• المباني: من {from_data['buildings_count']:,} إلى {to_data['buildings_count']:,} مبنى ({bld_chg})",
        f"  → {_change_implication('buildings', bld_pct)}",
        f"• الأشجار والغطاء الأخضر: من {from_data['trees_count']:,} إلى {to_data['trees_count']:,} شجرة ({tree_chg})",
        f"  → {_change_implication('trees', tree_pct)}",
        f"• الشبكة الطرقية (معبّد): من {from_data['road_km_paved']:.1f} كم إلى {to_data['road_km_paved']:.1f} كم ({road_chg})",
        f"• السكان: من {from_data['population_est']:,} إلى {to_data['population_est']:,} نسمة ({pop_chg})",
        f"  → {_change_implication('population', pop_pct)}",
        f"• درجة الحرارة السطحية: ارتفعت بمقدار {temp_chg} تقريباً",
        f"• الغطاء النباتي: تغيّر بمقدار {veg_chg}",
        "",
        "── التقييم والتوصيات ──",
        outlook,
    ]
    narrative = "\n".join(narrative_lines)

    return {
        "computed_at":  datetime.now(timezone.utc).isoformat(),
        "year_from":    req.year_from,
        "year_to":      req.year_to,
        "narrative":    narrative,
        "from_snapshot": from_data,
        "to_snapshot":   to_data,
        "changes": {
            "buildings": bld_chg,
            "trees":     tree_chg,
            "roads":     road_chg,
            "population": pop_chg,
            "temperature": temp_chg,
            "vegetation":  veg_chg,
        },
        "trend_labels": {
            "buildings":  _trend_label(bld_pct),
            "trees":      _trend_label(tree_pct),
            "population": _trend_label(pop_pct),
        },
        "disclaimer": "هذه الأرقام تقديرية مبنية على نماذج نمو حضري ومعطيات الأقمار الاصطناعية. تُستخدم للتخطيط والمقارنة وليست أرقاماً رسمية.",
    }


@temporal_router.post("/api/v1/satellite/time-series")
async def time_series(req: TimeSeriesRequest):
    if not req.bbox and not req.polygon:
        raise ValueError("bbox أو polygon مطلوب")
    if len(req.years) < 2:
        raise ValueError("يجب تحديد سنتين على الأقل")

    coords   = _get_coords(req)
    base     = estimate(coords)
    snapshots = [_scale(base, y) for y in sorted(req.years)]

    # Build chart-ready series (Arabic keys for direct chart labeling)
    chart_data = {
        "تطور المباني":         [{"year": s["year"], "value": s["buildings_count"]} for s in snapshots],
        "تطور الغطاء الأخضر":   [{"year": s["year"], "value": s["trees_count"]}    for s in snapshots],
        "تغير درجات الحرارة":   [{"year": s["year"], "value": s["temp_mean_c"]}    for s in snapshots],
        "التوسع العمراني":      [{"year": s["year"], "value": s["road_km_paved"]}  for s in snapshots],
        "النمو السكاني":         [{"year": s["year"], "value": s["population_est"]} for s in snapshots],
    }

    return {
        "computed_at": datetime.now(timezone.utc).isoformat(),
        "years":       req.years,
        "snapshots":   snapshots,
        "chart_data":  chart_data,
        "disclaimer":  "هذه الأرقام تقديرية مبنية على نماذج نمو حضري. تُستخدم للتخطيط وليست أرقاماً رسمية.",
    }
