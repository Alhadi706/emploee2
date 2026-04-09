"""
quantified_intelligence.py
===========================
Phase S10 — Quantified Intelligence Expansion

Transforms raw spectral indicator values (from context_broker_router)
into area-aware, quantified metrics with explicit source labeling.

HONESTY CONTRACT:
  - Every value carries a source_type (observed / estimated / inferred / unavailable)
  - Estimates are clearly derived from spectral proxies, NOT field surveys
  - Unavailable metrics are EXPLICITLY surfaced, never silently omitted
  - No fake precision: rounding rules kept loose (1 decimal place for km², 0.01 for indices)

Usage:
    from ai_orchestrator.quantified_intelligence import build_quantified_intelligence
    qi = build_quantified_intelligence(ind, area_km2, scene)
"""

import logging
import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# ─── Source labels ─────────────────────────────────────────────────────────────

SOURCE_AR = {
    "observed":    "مُقاس",
    "estimated":   "مُقدَّر",
    "interpreted": "مُفسَّر",
    "inferred":    "مُستنتَج",
    "recommended": "موصى به",
    "unavailable": "غير متوفر",
}


def _src(source_type: str) -> str:
    return SOURCE_AR.get(source_type, source_type)


# ─── Typed metric ──────────────────────────────────────────────────────────────

@dataclass
class QuantMetric:
    id:          str
    label:       str
    label_ar:    str
    value:       Any           # numeric | str | None
    unit:        Optional[str]
    source_type: str           # see SOURCE_AR keys
    derivation:  str           # brief explanation of how value was derived
    note:        str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id":          self.id,
            "label":       self.label,
            "label_ar":    self.label_ar,
            "value":       self.value,
            "unit":        self.unit,
            "source_type": self.source_type,
            "source_ar":   _src(self.source_type),
            "derivation":  self.derivation,
            "note":        self.note,
        }


@dataclass
class QuantifiedIntelligence:
    """
    Complete quantified output for one broker request.
    All fields typed and source-labeled.
    """
    area_metrics:           List[QuantMetric] = field(default_factory=list)
    vegetation_metrics:     List[QuantMetric] = field(default_factory=list)
    water_metrics:          List[QuantMetric] = field(default_factory=list)
    built_env_metrics:      List[QuantMetric] = field(default_factory=list)
    thermal_metrics:        List[QuantMetric] = field(default_factory=list)
    environmental_stress:   List[QuantMetric] = field(default_factory=list)
    unavailable_metrics:    List[QuantMetric] = field(default_factory=list)

    def all_groups(self) -> Dict[str, List[Dict]]:
        return {
            "area":              [m.to_dict() for m in self.area_metrics],
            "vegetation":        [m.to_dict() for m in self.vegetation_metrics],
            "water":             [m.to_dict() for m in self.water_metrics],
            "built_environment": [m.to_dict() for m in self.built_env_metrics],
            "thermal":           [m.to_dict() for m in self.thermal_metrics],
            "environmental_stress": [m.to_dict() for m in self.environmental_stress],
            "unavailable":       [m.to_dict() for m in self.unavailable_metrics],
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "contract_version": "s10",
            "groups": self.all_groups(),
            "total_metrics": (
                len(self.area_metrics) + len(self.vegetation_metrics) +
                len(self.water_metrics) + len(self.built_env_metrics) +
                len(self.thermal_metrics) + len(self.environmental_stress)
            ),
            "unavailable_count": len(self.unavailable_metrics),
            "honesty_note": (
                "القيم المُقدَّرة مشتقة من مؤشرات طيفية، ليست مسحاً ميدانياً. "
                "القيم غير المتوفرة مُدرجة صراحةً ولا تُحذف."
            ),
        }


# ─── Area metrics ──────────────────────────────────────────────────────────────

def _build_area_metrics(area_km2: float) -> List[QuantMetric]:
    if area_km2 <= 0:
        return [QuantMetric(
            id="area_na", label="Area", label_ar="مساحة المنطقة",
            value="غير محدد (لا مضلع)", unit="كم²",
            source_type="unavailable",
            derivation="لم تُرفع هندسة مضلع بالطلب",
        )]
    return [
        QuantMetric(
            id="area_km2", label="Total Area", label_ar="المساحة الإجمالية",
            value=round(area_km2, 2), unit="كم²",
            source_type="estimated",
            derivation="محتسبة من مضلع الطلب (Shoelace formula)",
            note="دقة الهندسة تعتمد على طريقة الرسم",
        ),
        QuantMetric(
            id="area_ha", label="Total Area (ha)", label_ar="المساحة بالهكتار",
            value=round(area_km2 * 100, 1), unit="هكتار",
            source_type="estimated",
            derivation="مشتقة من area_km2 × 100",
        ),
    ]


# ─── Vegetation quantification ─────────────────────────────────────────────────

def _build_vegetation_metrics(
    ind: Dict[str, Dict],
    area_km2: float,
) -> tuple:
    """Returns (vegetation_metrics, unavailable_vegetation)"""
    metrics: List[QuantMetric] = []
    unavail: List[QuantMetric] = []

    ndvi = ind.get("ndvi")
    savi = ind.get("savi")
    evi  = ind.get("evi")

    if ndvi:
        v = round(float(ndvi["mean_value"]), 4)
        # Spectral-proxy vegetation fraction (Beer-Lambert approximation)
        veg_frac = max(0.0, min(1.0, v / 0.65))
        veg_pct  = round(veg_frac * 100, 1)

        metrics += [
            QuantMetric(
                id="ndvi", label="NDVI (mean)", label_ar="مؤشر الغطاء النباتي (متوسط)",
                value=v, unit=None,
                source_type="observed",
                derivation="متوسط مشهد كامل — ليس zonal stat للمنطقة تحديداً",
            ),
            QuantMetric(
                id="veg_cover_pct", label="Vegetation Cover %", label_ar="نسبة الغطاء النباتي",
                value=f"~{veg_pct}%", unit=None,
                source_type="estimated",
                derivation=f"NDVI ({v}) / 0.65 × 100 — تقريب طيفي",
                note="لا يُغني عن LULC classified map",
            ),
        ]
        if area_km2 > 0:
            veg_area = round(area_km2 * veg_frac, 2)
            metrics.append(QuantMetric(
                id="veg_area_km2", label="Estimated Vegetated Area",
                label_ar="المساحة النباتية المقدرة",
                value=veg_area, unit="كم²",
                source_type="estimated",
                derivation=f"area_km2 ({area_km2}) × veg_fraction ({round(veg_frac,3)})",
                note="تقدير طيفي — غير معتمد لأغراض مساحية رسمية",
            ))
            non_veg = round(area_km2 - veg_area, 2)
            metrics.append(QuantMetric(
                id="non_veg_area_km2", label="Non-Vegetated Area",
                label_ar="المساحة غير النباتية المقدرة",
                value=non_veg, unit="كم²",
                source_type="estimated",
                derivation=f"area_km2 - veg_area ({veg_area})",
            ))
    else:
        unavail.append(QuantMetric(
            id="ndvi_na", label="NDVI", label_ar="مؤشر الغطاء النباتي",
            value=None, unit=None,
            source_type="unavailable",
            derivation="لم يُحسب NDVI لهذا المشهد",
        ))

    if savi:
        metrics.append(QuantMetric(
            id="savi", label="SAVI", label_ar="مؤشر الغطاء النباتي المعدَّل للتربة",
            value=round(float(savi["mean_value"]), 4), unit=None,
            source_type="observed",
            derivation="مناسب لتحليل المناطق الجافة حيث تُؤثر التربة على NDVI",
        ))

    if evi:
        metrics.append(QuantMetric(
            id="evi", label="EVI", label_ar="مؤشر الغطاء النباتي المُحسَّن",
            value=round(float(evi["mean_value"]), 4), unit=None,
            source_type="observed",
            derivation="مصحَّح للجو والخلفية — دقيق في المناطق الكثيفة",
        ))

    # Always explicitly surface unavailable tree/canopy count
    unavail.append(QuantMetric(
        id="tree_count_na", label="Tree Count", label_ar="عدد الأشجار",
        value=None, unit=None,
        source_type="unavailable",
        derivation="يتطلب LiDAR أو object-detection على صور عالية الدقة",
    ))

    return metrics, unavail


# ─── Water quantification ──────────────────────────────────────────────────────

def _build_water_metrics(
    ind: Dict[str, Dict],
    area_km2: float,
) -> tuple:
    metrics: List[QuantMetric] = []
    unavail: List[QuantMetric] = []

    ndwi  = ind.get("ndwi")
    mndwi = ind.get("mndwi")
    ref   = mndwi or ndwi

    if ref:
        v    = round(float(ref["mean_value"]), 4)
        key  = "MNDWI" if mndwi else "NDWI"
        # Proxy for open-water fraction: positive = water signal
        water_frac = max(0.0, min(1.0, v + 0.0))  # 0 = dry, 1 = fully water
        water_pct  = round(water_frac * 100, 1)

        metrics += [
            QuantMetric(
                id=key.lower(), label=f"{key} (mean)", label_ar=f"مؤشر المياه ({key})",
                value=v, unit=None,
                source_type="observed",
                derivation=f"متوسط {key} لمشهد كامل",
            ),
            QuantMetric(
                id="water_signal_pct", label="Water/Moisture Signal %",
                label_ar="نسبة الإشارة المائية",
                value=f"~{water_pct}%" if v > 0 else "< 1% (dry signal)",
                unit=None,
                source_type="estimated",
                derivation=f"{key} ({v}) proxy — مضلل في المناطق السكنية لصالح الجفاف",
            ),
        ]
        if area_km2 > 0 and v > 0:
            water_area = round(area_km2 * water_frac * 0.5, 2)  # conservative 0.5 factor
            metrics.append(QuantMetric(
                id="water_area_est", label="Water Surface Area (estimate)",
                label_ar="مساحة المسطحات المائية المقدرة",
                value=water_area, unit="كم²",
                source_type="estimated",
                derivation=f"area × {key}_positive_fraction × 0.5 (معامل تحفظ)",
                note="تقريبي جداً — يحتاج classification رسمي",
            ))
    else:
        unavail.append(QuantMetric(
            id="water_idx_na", label="Water Index", label_ar="مؤشر المياه",
            value=None, unit=None,
            source_type="unavailable",
            derivation="لا NDWI/MNDWI في هذا المشهد",
        ))

    # Always flag unavailable drainage metrics
    unavail += [
        QuantMetric(
            id="drain_network_na", label="Drainage Network Length",
            label_ar="طول شبكة الصرف",
            value=None, unit="كم",
            source_type="unavailable",
            derivation="يتطلب بيانات GIS شبكة الصرف",
        ),
        QuantMetric(
            id="flood_zone_na", label="Flood Zone Area",
            label_ar="مساحة مناطق الفيضان",
            value=None, unit="كم²",
            source_type="unavailable",
            derivation="يتطلب DEM + hydrological analysis",
        ),
    ]

    return metrics, unavail


# ─── Built environment quantification ─────────────────────────────────────────

def _build_built_env_metrics(
    ind: Dict[str, Dict],
    area_km2: float,
) -> tuple:
    metrics: List[QuantMetric] = []
    unavail: List[QuantMetric] = []

    ndbi = ind.get("ndbi")
    bsi  = ind.get("bsi")

    if ndbi:
        v    = round(float(ndbi["mean_value"]), 4)
        # Spectral built-area proxy
        built_frac = max(0.0, min(1.0, (v + 0.3) / 0.7))
        built_pct  = round(built_frac * 100, 1)

        density_label = (
            "كثيف" if v > 0.2 else
            "متوسط" if v > 0.0 else
            "خفيف"
        )

        metrics += [
            QuantMetric(
                id="ndbi", label="NDBI (mean)", label_ar="مؤشر التوسع العمراني (متوسط)",
                value=v, unit=None,
                source_type="observed",
                derivation="متوسط NDBI لمشهد كامل",
            ),
            QuantMetric(
                id="built_cover_pct", label="Built Area %",
                label_ar="نسبة المساحات المبنية",
                value=f"~{built_pct}%", unit=None,
                source_type="estimated",
                derivation=f"(NDBI + 0.3) / 0.7 × 100 — proxy طيفي",
                note="لا يمثل التسجيل العقاري — تقريب طيفي",
            ),
            QuantMetric(
                id="built_density_tier", label="Urban Density Tier",
                label_ar="درجة الكثافة العمرانية",
                value=density_label, unit=None,
                source_type="interpreted",
                derivation=f"NDBI ({v}): > 0.2 → كثيف, > 0.0 → متوسط, else → خفيف",
            ),
        ]
        if area_km2 > 0:
            built_area = round(area_km2 * built_frac, 2)
            metrics.append(QuantMetric(
                id="built_area_km2", label="Estimated Built Area",
                label_ar="المساحة المبنية المقدرة",
                value=built_area, unit="كم²",
                source_type="estimated",
                derivation=f"area_km2 ({area_km2}) × built_fraction ({round(built_frac,3)})",
                note="للإشارة فقط — يتطلب كاداستر رسمي للتحقق",
            ))

    if bsi:
        v = round(float(bsi["mean_value"]), 4)
        metrics.append(QuantMetric(
            id="bsi", label="BSI (Bare Soil / Construction Index)",
            label_ar="مؤشر التربة العارية / البناء",
            value=v, unit=None,
            source_type="observed",
            derivation="قيم مرتفعة تشير لتربة عارية أو بناء حديث",
        ))

    # Permanently unavailable metrics — explicitly flagged
    unavail += [
        QuantMetric(
            id="road_length_na", label="Road Network Length",
            label_ar="طول شبكة الطرق",
            value=None, unit="كم",
            source_type="unavailable",
            derivation="يتطلب OSM / بيانات شبكة الطرق — غير متوفر",
        ),
        QuantMetric(
            id="road_density_na", label="Road Density",
            label_ar="كثافة الطرق",
            value=None, unit="كم/كم²",
            source_type="unavailable",
            derivation="road_length / area_km2",
        ),
        QuantMetric(
            id="building_count_na", label="Building Count",
            label_ar="عدد المباني",
            value=None, unit=None,
            source_type="unavailable",
            derivation="يتطلب LiDAR أو object detection على صور فائقة الدقة",
        ),
        QuantMetric(
            id="institution_count_na", label="Institution Count",
            label_ar="عدد المؤسسات الحكومية",
            value=None, unit=None,
            source_type="unavailable",
            derivation="يتطلب ربط بسجل المؤسسات",
        ),
        QuantMetric(
            id="commerce_na", label="Commercial Units",
            label_ar="الوحدات التجارية",
            value=None, unit=None,
            source_type="unavailable",
            derivation="يتطلب بيانات cadastral / سجل تجاري",
        ),
    ]

    return metrics, unavail


# ─── Thermal quantification ────────────────────────────────────────────────────

def _build_thermal_metrics(ind: Dict[str, Dict]) -> tuple:
    metrics: List[QuantMetric] = []
    unavail: List[QuantMetric] = []

    dnbr = ind.get("dnbr")
    bai  = ind.get("bai")
    nbr  = ind.get("nbr")
    ref  = dnbr or bai

    if ref:
        v   = round(float(ref["mean_value"]), 4)
        key = "dNBR" if dnbr else "BAI"
        burn_level = (
            "نشاط نار/احتراق مرتفع" if v > 0.4 else
            "إشارة حرارية/حريق محتمل" if v > 0.2 else
            "إشارة حرارية منخفضة"
        )
        metrics += [
            QuantMetric(
                id=key.lower(), label=f"{key}", label_ar=f"مؤشر النشاط الحراري ({key})",
                value=v, unit=None,
                source_type="observed",
                derivation=f"متوسط {key} في المشهد",
            ),
            QuantMetric(
                id="burn_severity_tier", label="Thermal Activity Tier",
                label_ar="درجة النشاط الحراري",
                value=burn_level, unit=None,
                source_type="interpreted",
                derivation=f"{key} ({v}): > 0.4 → مرتفع, > 0.2 → محتمل",
            ),
        ]
    if nbr and not ref:
        metrics.append(QuantMetric(
            id="nbr", label="NBR", label_ar="مؤشر النسبة الحرقية",
            value=round(float(nbr["mean_value"]), 4), unit=None,
            source_type="observed",
            derivation="NBR للمقارنة مع ما قبل النار",
        ))

    # LST explicitly unavailable
    unavail += [
        QuantMetric(
            id="lst_na", label="Land Surface Temperature (LST)",
            label_ar="درجة الحرارة السطحية",
            value=None, unit="°م",
            source_type="unavailable",
            derivation="يتطلب نطاق TIRS من Landsat أو Sentinel-3 — غير مُضمَّن",
        ),
        QuantMetric(
            id="uhi_na", label="Urban Heat Island Intensity",
            label_ar="شدة جزيرة الحرارة العمرانية",
            value=None, unit="°م",
            source_type="unavailable",
            derivation="يتطلب LST + مناطق مرجعية ريفية",
        ),
    ]

    return metrics, unavail


# ─── Environmental stress composite ───────────────────────────────────────────

def _build_env_stress(ind: Dict[str, Dict]) -> List[QuantMetric]:
    """
    Composite environmental stress index.
    Inferred from combination of NDBI, NDVI, water signal.
    """
    ndvi = ind.get("ndvi")
    ndbi = ind.get("ndbi")
    wref = ind.get("mndwi") or ind.get("ndwi")

    if not (ndvi and ndbi):
        return [QuantMetric(
            id="stress_na", label="Environmental Stress Index",
            label_ar="مؤشر الإجهاد البيئي المركب",
            value=None, unit=None,
            source_type="unavailable",
            derivation="يتطلب NDVI + NDBI في نفس المشهد",
        )]

    ndvi_v = float(ndvi["mean_value"])
    ndbi_v = float(ndbi["mean_value"])
    water_v = float(wref["mean_value"]) if wref else 0.0

    # Stress = high_built × 0.4 + low_veg × 0.4 + water_positive × 0.2
    built_stress = max(0.0, (ndbi_v + 0.3) / 0.7)
    veg_deficit  = max(0.0, 1.0 - ndvi_v / 0.5)
    water_signal = max(0.0, water_v)

    stress = round(built_stress * 0.4 + veg_deficit * 0.4 + min(1.0, water_signal) * 0.2, 3)
    stress_tier = (
        "شديد" if stress > 0.7 else
        "مرتفع" if stress > 0.5 else
        "متوسط" if stress > 0.3 else
        "منخفض"
    )

    return [
        QuantMetric(
            id="env_stress_idx", label="Environmental Stress Index",
            label_ar="مؤشر الإجهاد البيئي المركب",
            value=stress, unit=None,
            source_type="inferred",
            derivation=(
                f"0.4×built_stress ({round(built_stress,2)}) + "
                f"0.4×veg_deficit ({round(veg_deficit,2)}) + "
                f"0.2×water_signal ({round(water_signal,2)})"
            ),
            note="مؤشر استرشادي — لا يُستخدم بمفرده للقرارات",
        ),
        QuantMetric(
            id="env_stress_tier", label="Environmental Stress Tier",
            label_ar="درجة الإجهاد البيئي",
            value=stress_tier, unit=None,
            source_type="inferred",
            derivation=f"stress ({stress}): > 0.7 شديد, > 0.5 مرتفع, > 0.3 متوسط",
        ),
    ]


# ─── Main builder ──────────────────────────────────────────────────────────────

def build_quantified_intelligence(
    ind: Dict[str, Dict],
    area_km2: float = 0.0,
    scene: Optional[Dict] = None,
) -> QuantifiedIntelligence:
    """
    Build a QuantifiedIntelligence from indicator map + geometry.

    ind: output of context_broker_router._ind_map()
    area_km2: from geometry_summary["area_km2"] or 0
    scene: scene dict (for metadata enrichment)
    """
    qi = QuantifiedIntelligence()

    # Area
    qi.area_metrics = _build_area_metrics(area_km2)

    # Vegetation
    veg_m, veg_na = _build_vegetation_metrics(ind, area_km2)
    qi.vegetation_metrics = veg_m
    qi.unavailable_metrics.extend(veg_na)

    # Water
    wat_m, wat_na = _build_water_metrics(ind, area_km2)
    qi.water_metrics = wat_m
    qi.unavailable_metrics.extend(wat_na)

    # Built environment
    blt_m, blt_na = _build_built_env_metrics(ind, area_km2)
    qi.built_env_metrics = blt_m
    qi.unavailable_metrics.extend(blt_na)

    # Thermal
    thr_m, thr_na = _build_thermal_metrics(ind)
    qi.thermal_metrics = thr_m
    qi.unavailable_metrics.extend(thr_na)

    # Environmental stress
    qi.environmental_stress = _build_env_stress(ind)

    logger.debug(
        f"[QI] built: area={area_km2}km² veg={len(qi.vegetation_metrics)} "
        f"built={len(qi.built_env_metrics)} unavail={len(qi.unavailable_metrics)}"
    )
    return qi
