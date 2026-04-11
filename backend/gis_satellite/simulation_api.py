"""
simulation_api.py — Phase S12
===============================
Future state prediction + decision tracking.

Endpoints:
  POST /api/v1/satellite/simulate            → predict future year
  POST /api/v1/satellite/simulations/save    → store simulation result
  GET  /api/v1/satellite/simulations/{area_id} → list stored simulations
  POST /api/v1/satellite/simulations/compare → compare prediction vs reality

Design:
  - Simulations stored as JSON per tenant (same pattern as SmartArea)
  - Uses temporal_api growth model extended to future
  - Prediction vs reality comparison uses area-report for actual values
"""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from gis_satellite.spatial_estimator import estimate, bbox_to_polygon
from gis_satellite.temporal_api import _scale, _get_coords, _trend_label, _ar_change, GROWTH, BASE_YEAR

# ─── Storage ──────────────────────────────────────────────────────────────────

SIM_DIR = Path(os.getenv("SIMULATION_DIR", "/tmp/simulations"))
SIM_DIR.mkdir(parents=True, exist_ok=True)


def _tenant_file(tenant: str) -> Path:
    safe = "".join(c for c in tenant if c.isalnum() or c in "_-")
    return SIM_DIR / f"{safe}.json"


def _load(tenant: str) -> Dict[str, Any]:
    p = _tenant_file(tenant)
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save(tenant: str, data: Dict[str, Any]) -> None:
    _tenant_file(tenant).write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def _get_tenant(request: Request) -> str:
    return request.headers.get("X-Tenant-Code") or request.headers.get("X-Tenant-ID") or "default"

# ─── Schemas ──────────────────────────────────────────────────────────────────

class SimulateRequest(BaseModel):
    bbox:         Optional[List[float]]       = None
    polygon:      Optional[List[List[float]]] = None
    target_year:  int
    area_id:      Optional[str]               = None   # link to SmartArea


class SaveSimulationRequest(BaseModel):
    area_id:      str
    target_year:  int
    predicted:    Dict[str, Any]
    notes:        Optional[str] = None


class CompareRequest(BaseModel):
    simulation_id: str
    bbox:          Optional[List[float]]       = None
    polygon:       Optional[List[List[float]]] = None


# ─── Router ───────────────────────────────────────────────────────────────────

simulation_router = APIRouter(tags=["Simulation S12"])


@simulation_router.post("/api/v1/satellite/simulate")
async def simulate(req: SimulateRequest):
    if not req.bbox and not req.polygon:
        raise HTTPException(status_code=422, detail="bbox أو polygon مطلوب")

    current_year = datetime.now(timezone.utc).year
    if req.target_year <= current_year:
        raise HTTPException(
            status_code=422,
            detail=f"سنة المحاكاة يجب أن تكون بعد {current_year}"
        )

    coords = _get_coords(req)
    base   = estimate(coords)

    current = _scale(base, current_year)
    future  = _scale(base, req.target_year)
    years_ahead = req.target_year - current_year

    bld_pct = ((future["buildings_count"] - current["buildings_count"]) / max(1, current["buildings_count"])) * 100

    narrative = (
        f"⚠️ هذا توقع مستقبلي مبني على البيانات الحالية واتجاهات النمو — وليس بيانات فعلية.\n\n"
        f"التوقع حتى عام {req.target_year} ({years_ahead} سنة من الآن):\n\n"
        f"المباني: يُتوقع أن ترتفع من {current['buildings_count']:,} إلى {future['buildings_count']:,} مبنى "
        f"({_ar_change(current['buildings_count'], future['buildings_count'], ' مبنى')}).\n"
        f"السكان: يُتوقع أن يرتفع من {current['population_est']:,} إلى {future['population_est']:,} نسمة.\n"
        f"الغطاء الأخضر: يُتوقع أن يتراجع من {current['trees_count']:,} إلى {future['trees_count']:,} شجرة.\n"
        f"الشبكة الطرقية: يُتوقع امتداد إلى {future['road_km_paved']} كم معبّد.\n"
        f"درجة الحرارة: يُتوقع ارتفاع المتوسط الصيفي إلى {future['temp_mean_c']}°C.\n\n"
        f"الاتجاه العام: {_trend_label(bld_pct)} — {_classify_growth(bld_pct, years_ahead)}"
    )

    return {
        "simulation_id": str(uuid.uuid4()),
        "computed_at":   datetime.now(timezone.utc).isoformat(),
        "target_year":   req.target_year,
        "area_id":       req.area_id,
        "current_year":  current_year,
        "is_future":     True,
        "disclaimer":    "هذا توقع مستقبلي مبني على البيانات الحالية واتجاهات النمو الحضري. لا يُعدّ بيانات رسمية.",
        "narrative":     narrative,
        "current_state": current,
        "predicted":     future,
        "growth_model":  {
            "buildings_annual_pct":  GROWTH["buildings_pct"] * 100,
            "trees_annual_pct":      GROWTH["trees_pct"]     * 100,
            "roads_annual_pct":      GROWTH["roads_pct"]     * 100,
            "population_annual_pct": GROWTH["pop_pct"]       * 100,
            "temp_annual_delta_c":   GROWTH["temp_delta_c"],
        },
    }


def _classify_growth(pct: float, years: int) -> str:
    rate = pct / max(1, years)
    if rate > 4:   return "ضغط شديد على البنية التحتية — مطلوب تدخل تخطيطي عاجل"
    if rate > 2:   return "نمو متسارع — يستوجب تحديث خطة التطوير العمراني"
    if rate > 0.5: return "نمو طبيعي — متوافق مع خطط التنمية الحالية"
    return "نمو بطيء — قد يشير إلى ركود اقتصادي أو تراجع سكاني"


@simulation_router.post("/api/v1/satellite/simulations/save")
async def save_simulation(req: SaveSimulationRequest, request: Request):
    tenant = _get_tenant(request)
    data   = _load(tenant)

    sim_id = str(uuid.uuid4())
    sim = {
        "id":          sim_id,
        "area_id":     req.area_id,
        "target_year": req.target_year,
        "predicted":   req.predicted,
        "notes":       req.notes,
        "created_at":  datetime.now(timezone.utc).isoformat(),
        "compared":    False,
    }
    data[sim_id] = sim
    _save(tenant, data)

    return {"simulation": sim, "message": "تم حفظ المحاكاة بنجاح"}


@simulation_router.get("/api/v1/satellite/simulations/{area_id}")
async def list_simulations(area_id: str, request: Request):
    tenant = _get_tenant(request)
    data   = _load(tenant)
    sims   = [s for s in data.values() if s.get("area_id") == area_id]
    sims   = sorted(sims, key=lambda s: s["created_at"], reverse=True)
    return {"simulations": sims, "count": len(sims)}


@simulation_router.post("/api/v1/satellite/simulations/compare")
async def compare_prediction_vs_reality(req: CompareRequest, request: Request):
    """Compare a stored simulation's predictions with current actual data."""
    tenant = _get_tenant(request)
    data   = _load(tenant)

    sim = data.get(req.simulation_id)
    if not sim:
        raise HTTPException(status_code=404, detail="المحاكاة غير موجودة")

    if not req.bbox and not req.polygon:
        raise HTTPException(status_code=422, detail="bbox أو polygon للواقع الحالي مطلوب")

    from gis_satellite.area_report_api import area_report, AreaReportRequest

    # Get current actual values
    ar_req = AreaReportRequest(bbox=req.bbox, polygon=req.polygon)
    actual_report = await area_report(ar_req, request)
    actual = actual_report.get("spatial_estimates", {}) if isinstance(actual_report, dict) else {}

    predicted = sim["predicted"]

    def diff_pct(pred, act):
        if not act:
            return None
        return round((act - pred) / max(1, pred) * 100, 1)

    bld_pred = predicted.get("buildings_count", 0)
    bld_act  = actual.get("buildings_count", 0)
    bld_pct  = diff_pct(bld_pred, bld_act)

    tree_pred = predicted.get("trees_count", 0)
    tree_act  = actual.get("trees_count", 0)

    verdict_map = {
        True:  "التوقع كان دقيقاً — الواقع يتطابق مع التوقع",
        False: "الواقع يختلف عن التوقع — راجع نماذج النمو",
    }
    accurate = bld_pct is not None and abs(bld_pct) < 15

    narrative = (
        f"مقارنة التوقع (سنة {sim['target_year']}) بالواقع الحالي:\n\n"
        f"المباني — توقع: {bld_pred:,} · واقع: {bld_act:,} · فارق: {bld_pct:+.1f}%\n"
        f"الأشجار — توقع: {tree_pred:,} · واقع: {tree_act:,}\n\n"
        f"الحكم: {verdict_map[accurate]}"
    )

    # Mark simulation as compared
    sim["compared"]    = True
    sim["compared_at"] = datetime.now(timezone.utc).isoformat()
    data[req.simulation_id] = sim
    _save(tenant, data)

    return {
        "simulation_id": req.simulation_id,
        "target_year":   sim["target_year"],
        "narrative":     narrative,
        "accurate":      accurate,
        "predicted":     predicted,
        "actual":        actual,
        "differences": {
            "buildings_pct": bld_pct,
            "trees_pct":     diff_pct(tree_pred, tree_act),
        },
    }
