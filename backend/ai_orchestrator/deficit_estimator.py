"""
deficit_estimator.py
====================
Phase S10 — Need / Deficit Estimation Model

Derives practical municipal and operational need estimates from
QuantifiedIntelligence and raw indicator values.

HONESTY CONTRACT:
  - All deficits are labeled "inferred" or "recommended"
  - Trigger rules are explicit and human-readable
  - WHO/planning standards are referenced but population-dependent gaps
    are flagged as "target not verifiable without population data"
  - No fake precision — tiers (low/medium/high/critical) not fake numbers
"""

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .quantified_intelligence import QuantifiedIntelligence, QuantMetric

logger = logging.getLogger(__name__)

# ─── Need tier labels ──────────────────────────────────────────────────────────

NEED_TIERS = ("منخفضة", "متوسطة", "مرتفعة", "عاجلة")
PRIORITY_AR = {"low": "منخفضة", "medium": "متوسطة", "high": "مرتفعة", "critical": "عاجلة"}


def _tier(val: float, t_med: float, t_high: float, t_crit: float) -> str:
    if val >= t_crit:   return "عاجلة"
    if val >= t_high:   return "مرتفعة"
    if val >= t_med:    return "متوسطة"
    return "منخفضة"


# ─── Deficit record ────────────────────────────────────────────────────────────

@dataclass
class DeficitRecord:
    id:           str
    label:        str
    label_ar:     str
    need_tier:    str            # منخفضة / متوسطة / مرتفعة / عاجلة
    score:        Optional[float]  # 0–100 if computable, else None
    source_type:  str            # inferred / recommended / unavailable
    trigger_rule: str            # human-readable rule that fired
    explanation:  str            # plain Arabic explanation
    department:   str            # responsible department hint
    note:         str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id":           self.id,
            "label":        self.label,
            "label_ar":     self.label_ar,
            "need_tier":    self.need_tier,
            "score":        self.score,
            "score_note":   "مؤشر 0–100، أعلى = حاجة أكبر" if self.score is not None else None,
            "source_type":  self.source_type,
            "trigger_rule": self.trigger_rule,
            "explanation":  self.explanation,
            "department":   self.department,
            "note":         self.note,
        }


@dataclass
class DeficitEstimate:
    """
    Complete need/deficit estimation for one broker request.
    All records labeled inferred/recommended.
    """
    deficits: List[DeficitRecord] = field(default_factory=list)
    cannot_estimate: List[Dict]   = field(default_factory=list)  # what we can't compute
    estimation_basis: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "contract_version": "s10",
            "deficits": [d.to_dict() for d in self.deficits],
            "cannot_estimate": self.cannot_estimate,
            "estimation_basis": self.estimation_basis,
            "honesty_note": (
                "جميع الأرقام مستنتجة من مؤشرات طيفية بقواعد محددة. "
                "لا تُستخدم وحدها لقرارات ميزانية أو تصميمية."
            ),
        }

    def highest_need(self) -> Optional[DeficitRecord]:
        if not self.deficits:
            return None
        tier_order = {"عاجلة": 4, "مرتفعة": 3, "متوسطة": 2, "منخفضة": 1}
        return max(self.deficits, key=lambda d: tier_order.get(d.need_tier, 0))


# ─── Greening deficit ─────────────────────────────────────────────────────────

def _estimate_greening_deficit(
    ind: Dict[str, Dict],
    area_km2: float,
) -> Optional[DeficitRecord]:
    """
    Greening deficit — based on green cover % vs 15% target.
    Also checks green space per area (WHO recommends 9m²/capita,
    but without population data we use area-based proxy).
    """
    ndvi = ind.get("ndvi")
    ndbi = ind.get("ndbi")
    if not ndvi:
        return None

    ndvi_v = float(ndvi["mean_value"])
    ndbi_v = float(ndbi["mean_value"]) if ndbi else 0.0

    # Green cover proxy: NDVI/0.65
    green_pct = max(0.0, min(100.0, ndvi_v / 0.65 * 100))

    # Green space per km² — proxy for density
    green_km2 = (area_km2 * green_pct / 100) if area_km2 > 0 else None

    # Score: 100 - green_pct (higher score = bigger deficit)
    score = round(max(0, 100 - green_pct), 1)

    # WHO standard: 9m²/person — flag as non-computable without population
    who_note = (
        "معيار منظمة الصحة العالمية (9 م²/شخص) غير قابل للتحقق بدون بيانات سكانية"
    )

    tier = _tier(100 - green_pct, 70, 85, 92)  # low = green_pct >30, high = <15

    return DeficitRecord(
        id="greening_deficit",
        label="Greening Deficit",
        label_ar="عجز التخضير",
        need_tier=tier,
        score=score,
        source_type="inferred",
        trigger_rule=f"NDVI ({ndvi_v:.3f}) → تغطية خضراء ~{green_pct:.1f}%",
        explanation=(
            f"الغطاء النباتي المقدَّر ~{green_pct:.1f}% من مساحة المنطقة. "
            f"{'المنطقة ذات كثافة عمرانية عالية (NDBI=' + str(round(ndbi_v,3)) + ')، مما يُضاعف الحاجة للتخضير.' if ndbi_v > 0.1 else ''} "
            f"{who_note}."
        ),
        department="التخطيط العمراني / البيئة / الحدائق العامة",
        note="تقدير طيفي — يتطلب مسح ميداني لتحديد التوزيع الفعلي",
    )


# ─── Heat mitigation need ─────────────────────────────────────────────────────

def _estimate_heat_mitigation(ind: Dict[str, Dict]) -> Optional[DeficitRecord]:
    ndvi = ind.get("ndvi")
    ndbi = ind.get("ndbi")
    if not (ndvi and ndbi):
        return None

    ndvi_v = float(ndvi["mean_value"])
    ndbi_v = float(ndbi["mean_value"])

    # Heat burden proxy: high NDBI + low NDVI
    heat_proxy = max(0.0, ndbi_v) * 0.6 + max(0.0, (0.4 - ndvi_v) / 0.4) * 0.4
    score = round(min(100, heat_proxy * 100), 1)
    tier = _tier(score, 25, 50, 75)

    return DeficitRecord(
        id="heat_mitigation_need",
        label="Heat Mitigation Need",
        label_ar="الحاجة لتخفيف الحمل الحراري",
        need_tier=tier,
        score=score,
        source_type="inferred",
        trigger_rule=f"NDBI ({ndbi_v:.3f}) × 0.6 + VegDeficit × 0.4 = {heat_proxy:.3f}",
        explanation=(
            f"الكثافة العمرانية (NDBI={ndbi_v:.3f}) مع غطاء نباتي ({ndvi_v:.3f}) يُولدان "
            f"ضغطاً حرارياً مقدَّراً. "
            "تحديد درجة الحرارة الفعلية يتطلب Landsat/Sentinel-3 (LST — غير متوفر)."
        ),
        department="التخطيط / الصحة العامة / البنية التحتية",
        note="LST الحقيقي غير متوفر — هذا استنتاج من NDBI+NDVI فقط",
    )


# ─── Drainage / flood review need ────────────────────────────────────────────

def _estimate_drainage_need(ind: Dict[str, Dict]) -> Optional[DeficitRecord]:
    mndwi = ind.get("mndwi")
    ndwi  = ind.get("ndwi")
    ref   = mndwi or ndwi
    if not ref:
        return None

    v = float(ref["mean_value"])
    score = round(min(100, max(0, v * 200 + 10)), 1)
    tier = _tier(score, 15, 40, 65)

    return DeficitRecord(
        id="drainage_review_need",
        label="Drainage/Flood Review Need",
        label_ar="الحاجة لمراجعة شبكة الصرف",
        need_tier=tier,
        score=score,
        source_type="inferred",
        trigger_rule=f"{'MNDWI' if mndwi else 'NDWI'} = {v:.4f}",
        explanation=(
            f"الإشارة المائية الطيفية ({v:.4f}) تُشير إلى {'تراكم مائي سطحي' if v > 0.1 else 'رطوبة ملحوظة' if v > 0 else 'تربة جافة نسبياً'}. "
            "يوصى بمراجعة شبكة الصرف بصرف النظر عن هذا المؤشر."
        ),
        department="البنية التحتية / الطوارئ / الصرف الصحي",
        note="الإشارة الطيفية لا تُميز بين شبكة ري، مياه أمطار، أو صرف صحي مكشوف",
    )


# ─── Field validation need ────────────────────────────────────────────────────

def _estimate_field_validation_need(
    area_km2: float,
    is_simulated: bool,
    temporal_match: str,
) -> DeficitRecord:
    score = 30.0
    reasons = []

    if is_simulated:
        score += 40
        reasons.append("البيانات محاكاة — تحقق ميداني إلزامي")
    if temporal_match in ("historical", "none"):
        score += 20
        reasons.append(f"جودة الزمانية: {temporal_match} — البيانات قديمة")
    if area_km2 > 5:
        score += 10
        reasons.append(f"مساحة كبيرة ({area_km2:.1f} كم²)")

    score = round(min(100, score), 1)
    tier = _tier(score, 40, 60, 80)

    return DeficitRecord(
        id="field_validation_need",
        label="Field Validation Need",
        label_ar="أولوية التحقق الميداني",
        need_tier=tier,
        score=score,
        source_type="recommended",
        trigger_rule=f"محاكاة={is_simulated}, temporal={temporal_match}, area={area_km2:.1f}",
        explanation=". ".join(reasons) if reasons else "تقييم ميداني موصى به دائماً.",
        department="المساحة والتخطيط / الاستشعار عن بُعد",
    )


# ─── Urban review urgency ─────────────────────────────────────────────────────

def _estimate_urban_review_urgency(ind: Dict[str, Dict]) -> Optional[DeficitRecord]:
    ndbi = ind.get("ndbi")
    ndvi = ind.get("ndvi")
    if not (ndbi and ndvi):
        return None

    ndbi_v = float(ndbi["mean_value"])
    ndvi_v = float(ndvi["mean_value"])

    if ndbi_v <= 0 and ndvi_v >= 0.3:
        score = 10.0
    else:
        # Urban review urgency: high built + low green
        score = round(min(100, max(0, ndbi_v * 80 + (0.3 - ndvi_v) * 80)), 1)

    tier = _tier(score, 20, 50, 75)

    return DeficitRecord(
        id="urban_review_urgency",
        label="Urban Review Urgency",
        label_ar="إلحاحية المراجعة العمرانية",
        need_tier=tier,
        score=score,
        source_type="inferred",
        trigger_rule=f"NDBI ({ndbi_v:.3f}) × 80 + (0.3-NDVI) × 80",
        explanation=(
            f"التوسع العمراني (NDBI={ndbi_v:.3f}) مقابل الغطاء النباتي (NDVI={ndvi_v:.3f}) "
            f"يُشير إلى {'ضرورة مراجعة فورية للاستخدامات العمرانية' if score > 70 else 'مراجعة دورية مطلوبة'}."
        ),
        department="التخطيط والتطوير العمراني",
    )


# ─── Cannot-estimate list ─────────────────────────────────────────────────────

def _build_cannot_estimate() -> List[Dict]:
    """Items we cannot estimate and must say so explicitly."""
    return [
        {
            "id":          "population_density",
            "label_ar":    "الكثافة السكانية",
            "reason":      "لا توجد بيانات سكانية مرتبطة بالمنطقة",
            "workaround":  "ربط بإحصاءات التعداد السكاني عند توفرها",
        },
        {
            "id":          "green_per_capita",
            "label_ar":    "المساحة الخضراء للفرد (معيار WHO)",
            "reason":      "يتطلب: مساحة خضراء دقيقة + سكان المنطقة",
            "workaround":  "تقدير بعد توفر بيانات سكانية رسمية",
        },
        {
            "id":          "service_coverage",
            "label_ar":    "تغطية الخدمات (مدارس/صحة/أسواق)",
            "reason":      "يتطلب قاعدة بيانات مؤسسات جيومكانية",
            "workaround":  "ربط بسجل المؤسسات الحكومية",
        },
        {
            "id":          "infrastructure_age",
            "label_ar":    "تقدير عمر البنية التحتية",
            "reason":      "لا توجد بيانات نشأة البنية في النطاق الزمني",
            "workaround":  "استخدام المحفوظ في نظام إدارة الأصول",
        },
    ]


# ─── Main estimator ────────────────────────────────────────────────────────────

def build_deficit_estimate(
    ind: Dict[str, Dict],
    area_km2: float = 0.0,
    is_simulated: bool = True,
    temporal_match: str = "none",
) -> DeficitEstimate:
    """
    Build a DeficitEstimate from spectral indicators and geometry.

    ind: output of context_broker_router._ind_map()
    area_km2: geometry area (0 if no geometry)
    is_simulated: from scene metadata
    temporal_match: from temporal_context
    """
    deficits: List[DeficitRecord] = []

    g = _estimate_greening_deficit(ind, area_km2)
    if g:
        deficits.append(g)

    h = _estimate_heat_mitigation(ind)
    if h:
        deficits.append(h)

    d = _estimate_drainage_need(ind)
    if d:
        deficits.append(d)

    deficits.append(
        _estimate_field_validation_need(area_km2, is_simulated, temporal_match)
    )

    u = _estimate_urban_review_urgency(ind)
    if u:
        deficits.append(u)

    basis_parts = [
        f"بيانات مؤشرات: {', '.join(k.upper() for k in ind.keys())}",
        f"مساحة: {area_km2:.2f} كم²" if area_km2 > 0 else "بدون مساحة محددة",
        f"نوع البيانات: {'محاكاة' if is_simulated else 'حقيقية'}",
        f"جودة زمانية: {temporal_match}",
    ]

    return DeficitEstimate(
        deficits=deficits,
        cannot_estimate=_build_cannot_estimate(),
        estimation_basis=" | ".join(basis_parts),
    )
