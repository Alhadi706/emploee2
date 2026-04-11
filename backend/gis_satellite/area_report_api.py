"""
area_report_api.py — Phase S11
================================
POST /api/v1/satellite/area-report

FIRST REAL OUTPUT:
  A complete human-readable Arabic spatial report
  with REAL numbers derived from polygon geometry
  and satellite data when available.

Input:
  {
    "bbox": [min_lon, min_lat, max_lon, max_lat],   # OR
    "polygon": [[lon, lat], ...],                    # list of coordinates
    "date_from": "2025-01-01",                       # optional
    "date_to": "2025-12-31",                         # optional
    "scene_uid": "S2B_33SUS_20250309_0_L2A"         # optional, override auto-select
  }

Output:
  {
    "human_summary": "...",
    "spatial_estimates": { buildings_count, trees_count, ... },
    "environment_summary": { ... },
    "risk_signals": { ... },
    "recommendations": [...],
    "meta": { confidence, data_source, computed_at }
  }
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import asyncpg
from fastapi import APIRouter, Body, HTTPException
from pydantic import BaseModel, Field, validator

from gis_satellite.spatial_estimator import (
    SpatialEstimate,
    bbox_to_polygon,
    estimate,
    detect_zone,
    _zone_ar,
)

log = logging.getLogger(__name__)

area_report_router = APIRouter(
    prefix="/satellite",
    tags=["Satellite — Area Report S11"],
)

# ─── DB helper ────────────────────────────────────────────────────────────────

async def _get_conn() -> Optional[asyncpg.Connection]:
    try:
        return await asyncpg.connect(
            host="localhost", port=5433,
            user="digital", password="DigitalPass2026!",
            database="digital_employees",
        )
    except Exception as exc:
        log.warning("DB connection failed — will use geometry-only estimation: %s", exc)
        return None


# ─── Satellite data fetch ─────────────────────────────────────────────────────

async def _fetch_satellite_data(
    scene_uid: Optional[str],
    date_from: Optional[str],
    date_to: Optional[str],
) -> Optional[dict]:
    """
    Try to fetch indicator averages from satellite_intelligence schema.
    Returns dict with ndvi_mean, lst_mean_c, bsi_mean, ndwi_mean, data_is_real
    or None if no data available.
    """
    conn = await _get_conn()
    if conn is None:
        return None
    try:
        # Try canonical results table first
        if scene_uid:
            rows = await conn.fetch(
                """
                SELECT indicator_type, mean_value, data_is_real
                FROM satellite_intelligence.analysis_results
                WHERE scene_uid = $1
                ORDER BY computed_at DESC
                LIMIT 20
                """,
                scene_uid,
            )
        else:
            # Auto-select most recent scene
            date_clause = ""
            params: List[Any] = []
            if date_from:
                params.append(date_from)
                date_clause += f" AND acquisition_date >= ${len(params)}"
            if date_to:
                params.append(date_to)
                date_clause += f" AND acquisition_date <= ${len(params)}"
            rows = await conn.fetch(
                f"""
                SELECT ar.indicator_type, ar.mean_value, s.data_is_real
                FROM satellite_intelligence.analysis_results ar
                JOIN satellite_intelligence.scenes s ON s.scene_uid = ar.scene_uid
                WHERE s.status = 'completed' {date_clause}
                ORDER BY s.acquisition_date DESC
                LIMIT 20
                """,
                *params,
            )

        if not rows:
            return None

        data: dict = {"data_is_real": False}
        for row in rows:
            ind = row["indicator_type"]
            val = float(row["mean_value"] or 0)
            if row.get("data_is_real"):
                data["data_is_real"] = True
            if ind in ("ndvi", "NDVI"):
                data["ndvi_mean"] = val
            elif ind in ("lst", "LST", "land_surface_temperature"):
                data["lst_mean_c"] = val
            elif ind in ("bsi", "BSI", "bare_soil_index"):
                data["bsi_mean"] = val
            elif ind in ("ndwi", "NDWI", "ndwi_gao"):
                data["ndwi_mean"] = val

        return data if len(data) > 1 else None

    except Exception as exc:
        log.warning("Satellite data fetch failed: %s", exc)
        return None
    finally:
        await conn.close()


# ─── Arabic Report Builder ────────────────────────────────────────────────────

def _build_arabic_summary(est: SpatialEstimate) -> str:
    """
    Generate a complete, human-readable Arabic spatial report.
    No NDVI, no technical jargon, no raw numbers without context.
    """
    lines: List[str] = []

    # ── Header ────────────────────────────────────────────────────────────────
    zone_ar = _zone_ar(est.zone)
    if est.area_hectares >= 100:
        area_str = f"{est.area_km2:.1f} كيلومتر مربع"
    else:
        area_str = f"{est.area_hectares:.1f} هكتار"

    lines.append(f"المنطقة المحددة تقع في نطاق {zone_ar}، وتبلغ مساحتها الإجمالية {area_str}.")

    # ── Buildings ─────────────────────────────────────────────────────────────
    bld = est.buildings_count
    if bld >= 1000:
        bld_str = f"{bld:,}"
    else:
        bld_str = str(bld)

    lines.append(
        f"يُقدَّر عدد المباني في هذه المنطقة بحوالي {bld_str} مبنى، "
        f"بمتوسط {est.floors_avg:.0f} طوابق للمبنى الواحد."
    )

    # ── Trees ─────────────────────────────────────────────────────────────────
    trees = est.trees_count
    if trees == 0:
        lines.append("لا تُسجَّل أشجار تُذكر في هذه المنطقة.")
    elif trees < 50:
        lines.append(f"يُقدَّر عدد الأشجار بحوالي {trees} شجرة — وهو عدد منخفض جداً.")
    elif trees < 300:
        lines.append(f"يُقدَّر عدد الأشجار بحوالي {trees} شجرة.")
    else:
        lines.append(f"يُقدَّر عدد الأشجار بحوالي {trees:,} شجرة.")

    # ── Roads ─────────────────────────────────────────────────────────────────
    if est.road_km_paved > 0 or est.road_km_unpaved > 0:
        road_parts = []
        if est.road_km_paved >= 0.1:
            road_parts.append(f"{est.road_km_paved:.1f} كم معبّد")
        if est.road_km_unpaved >= 0.1:
            road_parts.append(f"{est.road_km_unpaved:.1f} كم غير معبّد")
        if road_parts:
            lines.append(f"الشبكة الطرقية المُقدَّرة: {' و'.join(road_parts)} ({est.road_km_total:.1f} كم إجمالاً).")

    # ── Population ────────────────────────────────────────────────────────────
    pop = est.population_est
    if pop > 100:
        lines.append(f"التقدير السكاني للمنطقة: حوالي {pop:,} نسمة.")

    # ── Government facilities ─────────────────────────────────────────────────
    if est.gov_facilities > 0:
        lines.append(f"المرافق الحكومية المُقدَّرة: {est.gov_facilities} مرفق (مدارس، مستشفيات، دوائر حكومية).")

    # ── Environmental status ──────────────────────────────────────────────────
    if est.vegetation_status != "غير متاح":
        veg_line = f"الغطاء النباتي: {est.vegetation_status}"
        if est.vegetation_pct is not None:
            veg_line += f" (يُغطّي حوالي {est.vegetation_pct:.0f}% من المساحة)"
        lines.append(veg_line + ".")

    if est.heat_level != "غير متاح":
        temp_line = f"درجة الحرارة السطحية: {est.heat_level}"
        if est.temp_mean_c is not None:
            temp_line += f" (متوسط {est.temp_mean_c:.0f}°م)"
        lines.append(temp_line + ".")

    if est.soil_moisture != "غير متاح":
        lines.append(f"حالة التربة والرطوبة: {est.soil_moisture}.")

    if est.surface_water:
        lines.append("تُوجد مسطحات مائية أو قنوات مرئية من الأقمار الصناعية.")

    # ── Risk summary ──────────────────────────────────────────────────────────
    risks = []
    if est.heat_stress not in ("غير محدد", "منخفض"):
        risks.append(f"إجهاد حراري: {est.heat_stress}")
    if est.flood_risk not in ("منخفض",):
        risks.append(f"خطر الفيضانات: {est.flood_risk}")
    if est.fire_risk not in ("منخفض",):
        risks.append(f"خطر الحرائق: {est.fire_risk}")

    if risks:
        lines.append("إشارات المخاطر: " + " | ".join(risks) + ".")
    else:
        lines.append("لا توجد مخاطر بيئية بارزة في الفترة المحددة.")

    # ── Data quality note ─────────────────────────────────────────────────────
    lines.append(f"[الثقة: {est.confidence} — المصدر: {est.data_source}]")

    return "\n".join(lines)


def _build_recommendations(est: SpatialEstimate) -> List[Dict[str, str]]:
    recs: List[Dict[str, str]] = []

    # Tree cover
    area_ha = est.area_hectares
    min_trees = round(area_ha * 80)  # 80 trees/ha minimum urban standard
    if est.trees_count < min_trees:
        deficit = min_trees - est.trees_count
        recs.append({
            "text": f"الغطاء النباتي أقل من الحد الأدنى الموصى به. يُقترح زراعة {deficit:,} شجرة إضافية على طول الطرق والأحياء.",
            "priority": "high",
            "department": "إدارة التخطيط العمراني والبيئة",
        })

    # Heat stress
    if est.heat_stress in ("مرتفع", "شديد"):
        recs.append({
            "text": "الإجهاد الحراري مرتفع — يُوصى بزيادة المساحات الخضراء وتوفير مظلات في التجمعات السكانية.",
            "priority": "high",
            "department": "إدارة الصحة والبيئة",
        })

    # Flood risk
    if est.flood_risk not in ("منخفض",):
        recs.append({
            "text": "خطر الفيضانات متوسط — يُوصى بمراجعة أنظمة الصرف قبل موسم الأمطار.",
            "priority": "medium",
            "department": "إدارة البنية التحتية والمرافق",
        })

    # Road coverage
    if est.road_km_unpaved > est.road_km_paved * 0.5:
        recs.append({
            "text": f"نسبة الطرق غير المعبّدة مرتفعة ({est.road_km_unpaved:.1f} كم). يُوصى بإدراجها في خطة الرصف.",
            "priority": "medium",
            "department": "إدارة الطرق والبنية التحتية",
        })

    # Surface water risk
    if est.surface_water:
        recs.append({
            "text": "رُصدت مسطحات مائية — يُوصى بالتحقق من أنظمة الصرف والوقاية من التسرب.",
            "priority": "medium",
            "department": "إدارة المياه والصرف الصحي",
        })

    if not recs:
        recs.append({
            "text": "لا توصيات عاجلة. المنطقة ضمن المعدلات المقبولة.",
            "priority": "info",
            "department": "—",
        })

    return recs


# ─── Request / Response models ────────────────────────────────────────────────

class AreaReportRequest(BaseModel):
    bbox: Optional[List[float]] = Field(
        None,
        min_items=4, max_items=4,
        description="[min_lon, min_lat, max_lon, max_lat]",
        example=[13.18, 32.88, 13.22, 32.91],
    )
    polygon: Optional[List[List[float]]] = Field(
        None,
        description="List of [lon, lat] pairs forming the polygon ring",
    )
    date_from: Optional[str] = Field(None, example="2025-01-01")
    date_to:   Optional[str] = Field(None, example="2025-12-31")
    scene_uid: Optional[str] = Field(None, description="Override satellite scene UID")

    @validator("bbox")
    def validate_bbox(cls, v):
        if v is not None:
            lo0, la0, lo1, la1 = v
            if lo0 >= lo1 or la0 >= la1:
                raise ValueError("bbox: min_lon/lat must be less than max_lon/lat")
            if not (-180 <= lo0 <= 180 and -90 <= la0 <= 90):
                raise ValueError("bbox: coordinates out of valid range")
        return v


# ─── Endpoint ─────────────────────────────────────────────────────────────────

@area_report_router.post(
    "/area-report",
    summary="تقرير مساحي بشري — Human Area Report",
    description="""
يتلقى إحداثيات منطقة (bbox أو polygon) ويُعيد تقريراً بشرياً كاملاً باللغة العربية.
Accepts a bbox or polygon and returns a complete human-readable Arabic spatial report.
""",
)
async def area_report(req: AreaReportRequest = Body(...)) -> Dict[str, Any]:

    # ── Resolve polygon ───────────────────────────────────────────────────────
    if req.polygon:
        coords: List[Tuple[float, float]] = [(p[0], p[1]) for p in req.polygon]
    elif req.bbox:
        coords = bbox_to_polygon(req.bbox)
    else:
        raise HTTPException(status_code=422, detail="يجب توفير bbox أو polygon")

    if len(coords) < 3:
        raise HTTPException(status_code=422, detail="الحد الأدنى 3 نقاط للمضلع")

    # ── Fetch satellite data ──────────────────────────────────────────────────
    sat_data = await _fetch_satellite_data(
        scene_uid=req.scene_uid,
        date_from=req.date_from,
        date_to=req.date_to,
    )

    # ── Estimate ──────────────────────────────────────────────────────────────
    est = estimate(coords, satellite_data=sat_data)

    # ── Build Arabic summary ──────────────────────────────────────────────────
    human_summary = _build_arabic_summary(est)

    # ── Build recommendations ─────────────────────────────────────────────────
    recommendations = _build_recommendations(est)

    # ── Build response ────────────────────────────────────────────────────────
    return {
        "report_id": str(uuid.uuid4()),
        "computed_at": datetime.now(tz=timezone.utc).isoformat(),

        "human_summary": human_summary,

        "spatial_estimates": {
            "area_hectares":    est.area_hectares,
            "area_km2":         est.area_km2,
            "buildings_count":  est.buildings_count,
            "trees_count":      est.trees_count,
            "road_km_paved":    est.road_km_paved,
            "road_km_unpaved":  est.road_km_unpaved,
            "road_km_total":    est.road_km_total,
            "population_est":   est.population_est,
            "gov_facilities":   est.gov_facilities,
            "floors_avg":       est.floors_avg,
            "zone":             est.zone,
            "zone_ar":          _zone_ar(est.zone),
            "centroid":         [est.centroid_lon, est.centroid_lat],
        },

        "environment_summary": {
            "vegetation_status": est.vegetation_status,
            "vegetation_pct":    est.vegetation_pct,
            "heat_level":        est.heat_level,
            "temp_mean_c":       est.temp_mean_c,
            "soil_moisture":     est.soil_moisture,
            "surface_water":     est.surface_water,
            "satellite_enriched": sat_data is not None,
        },

        "risk_signals": {
            "flood_risk":  est.flood_risk,
            "fire_risk":   est.fire_risk,
            "heat_stress": est.heat_stress,
        },

        "recommendations": recommendations,

        "meta": {
            "confidence":   est.confidence,
            "data_source":  est.data_source,
            "buildings_basis":   est.buildings_basis,
            "trees_basis":       est.trees_basis,
            "roads_basis":       est.roads_basis,
            "population_basis":  est.population_basis,
        },
    }
