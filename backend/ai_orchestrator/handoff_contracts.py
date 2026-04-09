"""
handoff_contracts.py
====================
Phase S10 — Department Handoff Contract Builders

Produces machine-usable AND human-readable structured handoff contracts
for downstream departmental consumers of the context broker output.

Supported contract types:
  A. corrosion_environmental  — for corrosion/infrastructure teams
  B. planning_municipality    — for urban planning / municipality
  C. survey_mapping           — for survey / mapping teams
  D. executive_summary        — concise decision-grade for executives

Each contract:
  - Has a machine_usable flat dict for API consumers
  - Has human_summary (2-3 Arabic sentences)
  - Has sections (temporal, measurements, estimates, inferred, limitations)
  - Preserves source_type on every value
  - Never hides unavailable metrics
"""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from .quantified_intelligence import QuantifiedIntelligence
from .deficit_estimator import DeficitEstimate

logger = logging.getLogger(__name__)

CONTRACT_VERSION = "s10"

# ─── Shared builders ───────────────────────────────────────────────────────────

def _temporal_section(broker_ctx: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "scene_uid":          broker_ctx.get("scene_uid"),
        "scene_date":         broker_ctx.get("scene_date"),
        "temporal_match":     broker_ctx.get("temporal_match"),
        "temporal_match_ar":  broker_ctx.get("temporal_match_ar"),
        "temporal_gap_days":  broker_ctx.get("temporal_gap_days"),
        "temporal_quality_ar": broker_ctx.get("temporal_quality_ar"),
        "data_is_real":       broker_ctx.get("data_is_real"),
        "data_type_ar":       "حقيقية" if broker_ctx.get("data_is_real") else "محاكاة",
        "freshness_note": (
            "⚠️ البيانات قديمة — التحقق بمشهد أحدث موصى به"
            if broker_ctx.get("temporal_match") in ("historical", "none")
            else "البيانات حديثة نسبياً"
        ),
    }


def _limitations_section(broker_ctx: Dict[str, Any], extra: List[str] = None) -> List[str]:
    base = list(broker_ctx.get("limitations") or [])
    if extra:
        base.extend(extra)
    return base


def _metric_list_from_groups(
    qi: QuantifiedIntelligence,
    groups: List[str],
) -> List[Dict[str, Any]]:
    """Extract flat list of visible metrics from specified QI groups."""
    all_groups = qi.all_groups()
    result = []
    for g in groups:
        for m in all_groups.get(g, []):
            result.append(m)
    return result


def _unavail_section(qi: QuantifiedIntelligence) -> List[Dict[str, Any]]:
    return [m.to_dict() for m in qi.unavailable_metrics[:8]]  # cap at 8 for readability


# ─── A. Corrosion / Environmental Handoff ─────────────────────────────────────

def build_corrosion_handoff(
    broker_ctx: Dict[str, Any],
    qi: QuantifiedIntelligence,
    deficit: DeficitEstimate,
    trigger_reason: str = "",
) -> Dict[str, Any]:
    """
    Handoff contract for corrosion / infrastructure / pipeline teams.

    Provides:
    - Temporal context (critical: when was data collected vs asset event)
    - Environmental measurements (water, thermal, built signals)
    - Inferred environmental stress
    - Limitations on proxy data
    - Machine-usable key values for automated pipeline consumption
    """
    temporal = _temporal_section(broker_ctx)

    # Environmental measurements relevant to corrosion
    env_metrics = (
        _metric_list_from_groups(qi, ["water", "thermal", "environmental_stress"])
    )

    # Key inferred needs relevant to corrosion
    corrosion_deficits = [
        d.to_dict() for d in deficit.deficits
        if d.id in ("drainage_review_need", "field_validation_need")
    ]

    # Recommendations filtered for corrosion departments
    raw_recs = broker_ctx.get("recommendations") or []
    corrosion_recs = [
        r for r in raw_recs
        if isinstance(r, dict) and any(kw in (r.get("domain") or r.get("department") or "")
            for kw in ("alb", "infra", "الشبكات", "البنية", "الطوارئ", "الصرف", "البيئة"))
    ] or raw_recs[:3]  # fallback: first 3

    # Machine-usable flat contract
    water_val     = next((m["value"] for m in env_metrics if m.get("id") in ("ndwi","mndwi")), None)
    stress_val    = next((m["value"] for m in qi.environmental_stress if m.id == "env_stress_idx"), None)
    stress_tier   = next((m["value"] for m in qi.environmental_stress if m.id == "env_stress_tier"), None)
    drain_need    = next((d["need_tier"] for d in corrosion_deficits if d["id"] == "drainage_review_need"), None)
    field_need    = next((d["need_tier"] for d in deficit.deficits if d.id == "field_validation_need"), None)

    machine_usable = {
        "scene_uid":             temporal["scene_uid"],
        "scene_date":            temporal["scene_date"],
        "data_is_real":          temporal["data_is_real"],
        "temporal_match":        temporal["temporal_match"],
        "temporal_gap_days":     temporal["temporal_gap_days"],
        "water_moisture_signal": water_val,
        "environmental_stress_index":  stress_val,
        "environmental_stress_tier":   stress_tier,
        "drainage_review_need":  drain_need,
        "field_validation_need": field_need,
        "confidence":            broker_ctx.get("confidence"),
    }

    human_summary = (
        f"البيانات البيئية المتاحة للممر/الأصل مشتقة من مشهد فضائي بتاريخ "
        f"{temporal.get('scene_date','غير محدد')} ({temporal.get('temporal_quality_ar','—')}). "
        f"الإشارة المائية الطيفية {'مرتفعة — تُشير لاحتمال رطوبة/تراكم' if (water_val and isinstance(water_val, (int,float)) and water_val > 0) else 'منخفضة أو غير متوفرة'}. "
        f"{'البيانات من محاكاة — يلزم التحقق الميداني.' if not temporal.get('data_is_real') else 'البيانات من رصد حقيقي.'}"
    )

    return {
        "contract_type":    "corrosion_environmental",
        "contract_version": CONTRACT_VERSION,
        "department":       "الشبكات والبنية التحتية / التآكل والصيانة",
        "generated_at":     datetime.utcnow().isoformat() + "Z",
        "trigger_reason":   trigger_reason,
        "sections": {
            "temporal_context":    temporal,
            "environmental_measurements": env_metrics,
            "inferred_conditions": [m.to_dict() for m in qi.environmental_stress],
            "operational_needs":   corrosion_deficits,
            "recommendations":     corrosion_recs,
            "limitations":         _limitations_section(broker_ctx, [
                "الإشارة الطيفية المائية proxy للرطوبة — ليست قياساً مباشراً للتآكل",
                "تأثير الرطوبة على التآكل يتطلب بيانات الملوحة/الأس الهيدروجيني",
            ]),
            "unavailable_metrics": _unavail_section(qi),
        },
        "machine_usable":  machine_usable,
        "human_summary":   human_summary,
    }


# ─── B. Planning / Municipality Handoff ───────────────────────────────────────

def build_planning_handoff(
    broker_ctx: Dict[str, Any],
    qi: QuantifiedIntelligence,
    deficit: DeficitEstimate,
    trigger_reason: str = "",
) -> Dict[str, Any]:
    """
    Handoff contract for urban planning / municipality departments.

    Provides:
    - Quantified area summary (built/green/bare estimates)
    - Green cover deficit and score
    - Urban expansion pressure
    - Heat mitigation need
    - Practical planning-grade recommendations
    - Cannot-estimate items clearly flagged
    """
    temporal = _temporal_section(broker_ctx)

    area_metrics = _metric_list_from_groups(qi, ["area"])
    veg_metrics  = _metric_list_from_groups(qi, ["vegetation"])
    built_metrics = _metric_list_from_groups(qi, ["built_environment"])

    # Key quantified values
    area_km2     = next((m["value"] for m in area_metrics if m.get("id") == "area_km2"), None)
    veg_pct      = next((m["value"] for m in veg_metrics  if m.get("id") == "veg_cover_pct"), None)
    veg_area     = next((m["value"] for m in veg_metrics  if m.get("id") == "veg_area_km2"), None)
    built_pct    = next((m["value"] for m in built_metrics if m.get("id") == "built_cover_pct"), None)
    built_area   = next((m["value"] for m in built_metrics if m.get("id") == "built_area_km2"), None)
    density_tier = next((m["value"] for m in built_metrics if m.get("id") == "built_density_tier"), None)
    stress_tier  = next((m["value"] for m in qi.environmental_stress if m.id == "env_stress_tier"), None)

    planning_deficits = [d.to_dict() for d in deficit.deficits]

    machine_usable = {
        "scene_uid":           temporal["scene_uid"],
        "scene_date":          temporal["scene_date"],
        "data_is_real":        temporal["data_is_real"],
        "area_km2":            area_km2,
        "veg_cover_pct":       veg_pct,
        "veg_area_km2":        veg_area,
        "built_cover_pct":     built_pct,
        "built_area_km2":      built_area,
        "urban_density_tier":  density_tier,
        "env_stress_tier":     stress_tier,
        "greening_deficit_score": next(
            (d["score"] for d in planning_deficits if d["id"] == "greening_deficit"), None
        ),
        "heat_mitigation_need": next(
            (d["need_tier"] for d in planning_deficits if d["id"] == "heat_mitigation_need"), None
        ),
        "cannot_estimate_population_density": True,
        "cannot_estimate_green_per_capita":   True,
    }

    greening_tier = next(
        (d["need_tier"] for d in deficit.deficits if d.id == "greening_deficit"), "—"
    )

    human_summary = (
        f"المنطقة ({area_km2} كم²) بها غطاء نباتي مقدَّر بـ {veg_pct} "
        f"ومساحات مبنية بـ {built_pct}. "
        f"عجز التخضير: {greening_tier}. "
        f"الكثافة العمرانية: {density_tier or '—'}. "
        f"{'البيانات من محاكاة — للاسترشاد.' if not temporal.get('data_is_real') else ''}"
    )

    return {
        "contract_type":    "planning_municipality",
        "contract_version": CONTRACT_VERSION,
        "department":       "التخطيط والتطوير العمراني / البلدية",
        "generated_at":     datetime.utcnow().isoformat() + "Z",
        "trigger_reason":   trigger_reason,
        "sections": {
            "temporal_context":    temporal,
            "area_summary": {
                "area_metrics":   area_metrics,
                "vegetation":     veg_metrics,
                "built_env":      built_metrics,
                "stress_index":   [m.to_dict() for m in qi.environmental_stress],
            },
            "need_estimates":      planning_deficits,
            "cannot_estimate":     deficit.cannot_estimate,
            "recommendations":     broker_ctx.get("recommendations") or [],
            "limitations":         _limitations_section(broker_ctx, [
                "النسب المئوية مشتقة من طيف الأقمار الصناعية — لا تُغني عن LULC مُصنَّف",
                "مساحة الطرق والمباني الفعلية تتطلب كاداستر رسمي",
            ]),
            "unavailable_metrics": _unavail_section(qi),
        },
        "machine_usable":  machine_usable,
        "human_summary":   human_summary,
    }


# ─── C. Survey / Mapping Handoff ──────────────────────────────────────────────

def build_survey_handoff(
    broker_ctx: Dict[str, Any],
    qi: QuantifiedIntelligence,
    deficit: DeficitEstimate,
    trigger_reason: str = "",
) -> Dict[str, Any]:
    """
    Handoff contract for survey and mapping teams.

    Provides:
    - Geometry/footprint context and area metrics
    - Scene quality notes for imagery usability
    - Coverage and cloud fraction
    - Terrain constraints (explicitly flagged where unavailable)
    - Spatial references and scale notes
    """
    temporal = _temporal_section(broker_ctx)
    area_metrics = _metric_list_from_groups(qi, ["area"])
    geom = broker_ctx.get("geometry_summary") or {}

    conf = broker_ctx.get("confidence") or "none"
    cloud = broker_ctx.get("limitations", [])

    # Extract area + perimeter for survey context
    area_km2  = geom.get("area_km2") or next(
        (m["value"] for m in area_metrics if m.get("id") == "area_km2"), None
    )
    perim_km  = geom.get("perimeter_km")
    centroid  = geom.get("centroid")
    bbox      = geom.get("bbox")

    machine_usable = {
        "scene_uid":        temporal["scene_uid"],
        "scene_date":       temporal["scene_date"],
        "data_is_real":     temporal["data_is_real"],
        "temporal_match":   temporal["temporal_match"],
        "area_km2":         area_km2,
        "perimeter_km":     perim_km,
        "centroid_lon":     centroid[0] if centroid else None,
        "centroid_lat":     centroid[1] if centroid else None,
        "bbox":             bbox,
        "overall_confidence": conf,
        "terrain_model_available": False,     # always flag
        "building_footprints_available": False,
    }

    human_summary = (
        f"المنطقة المرسومة مساحتها {area_km2} كم²"
        f"{' محيطها ' + str(round(perim_km,2)) + ' كم' if perim_km else ''}. "
        f"المشهد الفضائي المرجعي: {temporal.get('scene_uid','—')} ({temporal.get('scene_date','—')}). "
        f"{'محاكاة — لا يصلح للمراجع الجيوديسية.' if not temporal.get('data_is_real') else 'بيانات حقيقية — مناسبة كمرجع استرشادي.'} "
        "نموذج الارتفاع الرقمي (DEM) غير متوفر في هذه الواجهة."
    )

    return {
        "contract_type":    "survey_mapping",
        "contract_version": CONTRACT_VERSION,
        "department":       "المساحة والتخطيط المكاني",
        "generated_at":     datetime.utcnow().isoformat() + "Z",
        "trigger_reason":   trigger_reason,
        "sections": {
            "temporal_context":    temporal,
            "geometry_context": {
                "area_km2":    area_km2,
                "perimeter_km": perim_km,
                "centroid":     centroid,
                "bbox":         bbox,
                "area_metrics": area_metrics,
            },
            "scene_quality": {
                "confidence":   conf,
                "data_type":    broker_ctx.get("data_type"),
                "quality_note": broker_ctx.get("confidence"),
            },
            "terrain_context": {
                "dem_available":         False,
                "slope_available":       False,
                "building_footprints":   False,
                "note": "يتطلب LiDAR / DEM مستقل أو بيانات OSM-buildings",
            },
            "limitations":    _limitations_section(broker_ctx, [
                "الإحداثيات المرسومة ليست بدقة جيوديسية",
                "نموذج الارتفاع (DEM) غير متاح في هذه الواجهة",
            ]),
        },
        "machine_usable":  machine_usable,
        "human_summary":   human_summary,
    }


# ─── D. Executive Summary Handoff ─────────────────────────────────────────────

def build_executive_handoff(
    broker_ctx: Dict[str, Any],
    qi: QuantifiedIntelligence,
    deficit: DeficitEstimate,
    domain: str = "عام",
    trigger_reason: str = "",
) -> Dict[str, Any]:
    """
    Concise decision-grade handoff for executive consumers.

    Provides:
    - Key finding (1 sentence)
    - Top 3 inferred needs with need tier
    - Top 2 recommendations
    - Confidence and data type
    - Explicit limitations count (don't enumerate for brevity)
    """
    temporal = _temporal_section(broker_ctx)
    stress_tier = next(
        (m.value for m in qi.environmental_stress if m.id == "env_stress_tier"), "—"
    )

    # Top needs by tier order
    tier_order = {"عاجلة": 4, "مرتفعة": 3, "متوسطة": 2, "منخفضة": 1}
    top_deficits = sorted(
        deficit.deficits,
        key=lambda d: tier_order.get(d.need_tier, 0),
        reverse=True,
    )[:3]

    top_recs = (broker_ctx.get("recommendations") or [])[:2]

    area_km2 = qi.area_metrics[0].value if qi.area_metrics else None

    key_finding = (
        f"منطقة بمساحة {area_km2} كم² — إجهاد بيئي: {stress_tier} — "
        f"الحاجة الأعلى: {top_deficits[0].label_ar} ({top_deficits[0].need_tier})"
        if top_deficits else
        "لم تُحدَّد احتياجات واضحة من البيانات المتاحة"
    )

    machine_usable = {
        "area_km2":          area_km2,
        "env_stress_tier":   stress_tier,
        "top_need_1":        top_deficits[0].label_ar if len(top_deficits) > 0 else None,
        "top_need_1_tier":   top_deficits[0].need_tier if len(top_deficits) > 0 else None,
        "top_need_2":        top_deficits[1].label_ar if len(top_deficits) > 1 else None,
        "top_need_2_tier":   top_deficits[1].need_tier if len(top_deficits) > 1 else None,
        "data_is_real":      temporal["data_is_real"],
        "confidence":        broker_ctx.get("confidence"),
        "temporal_quality":  temporal["temporal_match"],
        "limitations_count": len(broker_ctx.get("limitations") or []),
    }

    human_summary = (
        f"ملخص تنفيذي: {key_finding}. "
        f"البيانات من {'رصد حقيقي' if temporal.get('data_is_real') else 'محاكاة'} "
        f"بتاريخ {temporal.get('scene_date','—')} (جودة: {temporal.get('temporal_quality_ar','—')}). "
        f"الموثوقية الإجمالية: {broker_ctx.get('confidence','—')}."
    )

    return {
        "contract_type":    "executive_summary",
        "contract_version": CONTRACT_VERSION,
        "department":       "الإدارة التنفيذية / صنع القرار",
        "domain":           domain,
        "generated_at":     datetime.utcnow().isoformat() + "Z",
        "trigger_reason":   trigger_reason,
        "sections": {
            "key_finding":     key_finding,
            "temporal_note":   temporal["freshness_note"],
            "top_needs":       [d.to_dict() for d in top_deficits],
            "top_recommendations": top_recs,
            "data_confidence": {
                "level":      broker_ctx.get("confidence"),
                "data_type":  temporal["data_type_ar"],
                "caveats":    f"{len(broker_ctx.get('limitations') or [])} تحفظات مدرجة",
            },
        },
        "machine_usable":  machine_usable,
        "human_summary":   human_summary,
    }


# ─── Contract router ───────────────────────────────────────────────────────────

def build_handoff_contract(
    contract_type: str,
    broker_ctx: Dict[str, Any],
    qi: QuantifiedIntelligence,
    deficit: DeficitEstimate,
    domain: str = "عام",
    trigger_reason: str = "",
) -> Dict[str, Any]:
    """Route to the correct handoff contract builder."""
    if contract_type == "corrosion_environmental":
        return build_corrosion_handoff(broker_ctx, qi, deficit, trigger_reason)
    elif contract_type == "planning_municipality":
        return build_planning_handoff(broker_ctx, qi, deficit, trigger_reason)
    elif contract_type == "survey_mapping":
        return build_survey_handoff(broker_ctx, qi, deficit, trigger_reason)
    elif contract_type == "executive_summary":
        return build_executive_handoff(broker_ctx, qi, deficit, domain, trigger_reason)
    else:
        # Default: executive summary
        return build_executive_handoff(broker_ctx, qi, deficit, domain, trigger_reason)
