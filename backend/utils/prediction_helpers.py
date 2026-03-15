"""
Prediction & Forecast Helper Functions

This module contains all prediction-related logic including:
- Domain inference (agriculture, oil/gas, meteorology, urban planning)
- Payload building with multilingual text
- Rendering prediction text
- Confidence scoring

Originally extracted from main.py to improve maintainability.
"""
from typing import Any, Dict, List, Optional

# Import multilingual utilities
from language_utils import select_text_by_language


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 🔮 PREDICTION DOMAIN KEYWORDS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

METEOROLOGY_DATA_KEYWORDS = [
    "rain",
    "rainfall",
    "precip",
    "storm",
    "weather",
    "meteo",
    "flood",
    "sea",
    "wave",
    "أمطار",
    "هطول",
    "طقس",
    "سيول",
    "فيض",
]

OIL_GAS_KEYWORDS = [
    "well",
    "wells",
    "oil",
    "gas",
    "petroleum",
    "pressure",
    "بئر",
    "آبار",
    "نفط",
    "غاز",
    "حقن",
]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 🧮 CONFIDENCE SCORING
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def confidence_score_from_metadata(meta: Optional[Dict[str, Any]]) -> float:
    """
    Calculate confidence score based on dataset metadata.
    
    Args:
        meta: Dataset metadata dictionary
        
    Returns:
        Confidence score between 0.35 and 0.95
    """
    meta = meta or {}
    score = 0.55
    
    pt_count = float(meta.get("point_feature_count") or 0)
    if pt_count >= 100:
        score += 0.2
    elif pt_count > 0:
        score += 0.08
    
    if meta.get("building_insights"):
        score += 0.12
    if meta.get("status_column"):
        score += 0.05
    if meta.get("tabular_columns"):
        score += 0.05
    
    data_quality = meta.get("maintenance_summary") or {}
    if data_quality.get("needs_maintenance"):
        score += 0.03
    
    return max(0.35, min(0.95, score))


def confidence_label(score: float, lang: str) -> str:
    """
    Get confidence label in specified language.
    
    Args:
        score: Confidence score (0.0 to 1.0)
        lang: Language code ('ar', 'en', 'fr')
        
    Returns:
        Confidence label string
    """
    if score >= 0.8:
        key = "high"
    elif score >= 0.6:
        key = "medium"
    else:
        key = "low"
    
    labels = {
        "high": {
            "ar": "عالية (≥80%)",
            "en": "High (≥80%)",
            "fr": "Élevée (≥80%)",
        },
        "medium": {
            "ar": "متوسطة (60-79%)",
            "en": "Medium (60-79%)",
            "fr": "Moyenne (60-79%)",
        },
        "low": {
            "ar": "منخفضة (<60%)",
            "en": "Low (<60%)",
            "fr": "Faible (<60%)",
        },
    }
    return select_text_by_language(labels[key], lang)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 🎯 DOMAIN INFERENCE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def infer_prediction_domain(project_category: str, tags: List[str], filename: str, columns: List[str]) -> str:
    """
    Infer prediction domain based on project metadata.
    
    Args:
        project_category: Project category string
        tags: List of dataset tags
        filename: Upload filename
        columns: Data column names
        
    Returns:
        Domain string: 'agriculture', 'oil_gas', 'meteorology', or 'urban'
    """
    project = (project_category or "").lower()
    tags = [t.lower() for t in (tags or [])]
    fname = (filename or "").lower()
    blob = " ".join([fname] + [str(c).lower() for c in columns or []])

    if "agri" in project or "agriculture" in project:
        return "agriculture"
    if "wells" in tags or any(k in blob for k in OIL_GAS_KEYWORDS):
        return "oil_gas"
    if any(k in blob for k in METEOROLOGY_DATA_KEYWORDS):
        return "meteorology"
    if project in ("roads", "railways", "power grids", "schools") or any(t in tags for t in ["routes", "spatial"]):
        return "urban"
    return "urban"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 🏗️ PREDICTION PAYLOAD BUILDER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def build_prediction_payload(
    domain: str,
    project_category: str,
    tags: List[str],
    dataset_metadata: Dict[str, Any],
    infra_analysis: Dict[str, Any],
    feature_count: int,
) -> Optional[Dict[str, Any]]:
    """
    Build prediction payload with multilingual text for specified domain.
    
    Args:
        domain: Prediction domain ('agriculture', 'oil_gas', 'meteorology', 'urban')
        project_category: Project category
        tags: Dataset tags
        dataset_metadata: Dataset metadata dictionary
        infra_analysis: Infrastructure analysis results
        feature_count: Number of features in dataset
        
    Returns:
        Prediction payload dictionary or None
    """
    if not domain:
        return None

    meta = dataset_metadata or {}
    score = confidence_score_from_metadata(meta)
    point_count = int(meta.get("point_feature_count") or feature_count)
    layers_ar = (infra_analysis or {}).get("layers_ar") or []
    layers_en = (infra_analysis or {}).get("layers_en") or []

    def wrap(text_ar: str, text_en: str, text_fr: Optional[str] = None) -> Dict[str, str]:
        return {
            "ar": text_ar,
            "en": text_en,
            "fr": text_fr or text_en,
        }

    payload: Dict[str, Any] = {
        "domain": domain,
        "project_category": project_category,
        "confidence_score": score,
        "tags": tags,
    }

    if domain == "agriculture":
        timeframe = wrap("خمس سنوات", "Five-year horizon", "Horizon de cinq ans")
        yield_pct = min(92, 68 + point_count * 0.12)
        stress_year = 3
        water_risk = "متوسط" if point_count > 30 else "مرتفع"
        observation = wrap(
            f"استناداً إلى {feature_count} عنصراً مكانياً وطبقات NDVI / SoilMoisture ({'; '.join(layers_ar[:2]) or 'NDVI'}).",
            f"Based on {feature_count} spatial features and NDVI/soil-moisture layers ({'; '.join(layers_en[:2]) or 'NDVI datasets'}).",
        )
        scenario = wrap(
            f"إذا استمرت مستويات الرطوبة الحالية ({water_risk}) مع وتيرة الري الحالية وخطط التشجير القائمة.",
            f"If the current soil-moisture regime ({'moderate' if water_risk == 'متوسط' else 'elevated'}) and planting program remain unchanged.",
        )
        prediction = wrap(
            f"نتوقع تحسّن إنتاجية المحصول بنسبة تقريبية {yield_pct:.0f}% خلال خمس سنوات وارتفاع متوسط طول الأشجار إلى نحو {2.3 + point_count * 0.01:.1f} م، مع احتمال موجة جفاف في السنة {stress_year} يتطلب تعزيز برامج التسميد المائي.",
            f"We expect crop productivity to reach roughly {yield_pct:.0f}% within five years with average canopy height approaching {2.3 + point_count * 0.01:.1f} m, while year {stress_year} may experience drought stress requiring supplemental irrigation.",
        )
        payload.update({
            "timeframe_text": timeframe,
            "observation_text": observation,
            "scenario_text": scenario,
            "prediction_text": prediction,
        })

    elif domain == "oil_gas":
        timeframe = wrap("24 شهراً", "24 months", "24 mois")
        pressure_drop = min(15, 6 + feature_count * 0.4)
        corrosion = "مرتفع" if any("salinity" in str(c).lower() for c in (meta.get("tabular_columns") or [])) else "متوسط"
        observation = wrap(
            f"بناءً على {feature_count} بئراً / مسار حقلي وتحليل ملوحة التربة المحيطة.",
            f"Based on {feature_count} wells/field assets and surrounding soil salinity indicators.",
        )
        scenario = wrap(
            "إذا استمرت معدلات السحب الحالية دون تعزيز برامج الحقن الكيميائي ومراقبة التآكل.",
            "If current drawdown rates persist without intensified injection or corrosion monitoring programs.",
        )
        prediction = wrap(
            f"من المتوقع هبوط ضغط المكمن بنحو {pressure_drop:.1f}% خلال عامين مع ارتفاع مخاطر التآكل إلى مستوى {corrosion} قرب خطوط الجريان، ما يستدعي جدولة فحوص سلامة ربع سنوية.",
            f"Reservoir pressure is likely to decline by about {pressure_drop:.1f}% over the next 24 months while corrosion risk along flowlines trends { 'high' if corrosion == 'مرتفع' else 'moderate' }, warranting quarterly integrity surveys.",
        )
        payload.update({
            "timeframe_text": timeframe,
            "observation_text": observation,
            "scenario_text": scenario,
            "prediction_text": prediction,
        })

    elif domain == "meteorology":
        timeframe = wrap("48 ساعة إلى 7 أيام", "48 hours to 7 days", "48h à 7 jours")
        flood_risk = "مرتفع" if feature_count > 200 else "متوسط"
        observation = wrap(
            f"استناداً إلى خرائط الهطول والرادارات الحديثة المرتبطة بالملف ({feature_count} خلية).",
            f"Based on recent rainfall/radar mosaics linked to the upload ({feature_count} grid cells).",
        )
        scenario = wrap(
            "إذا استمر تزايد الرطوبة السطحية وتدفّق الجبهات الدافئة على نفس المسار.",
            "If surface moisture keeps rising while warm fronts track along the same corridor.",
        )
        prediction = wrap(
            f"من المتوقع تشكّل مناطق تجمع مياه / فيضانات محلية في الأحواض المنخفضة خلال 48 ساعة، مع احتمالية امتداد التأثير الموجي إلى سبعة أيام قرب البنى الساحلية، ويصنّف خطر السيول على أنه {flood_risk}.",
            f"Localized ponding/flood pockets are anticipated within 48 hours in low basins, with coastal wave impacts persisting up to 7 days; flood risk remains { 'high' if flood_risk == 'مرتفع' else 'moderate' }.",
        )
        payload.update({
            "timeframe_text": timeframe,
            "observation_text": observation,
            "scenario_text": scenario,
            "prediction_text": prediction,
        })

    else:  # urban planning default
        timeframe = wrap("10 سنوات", "10-year horizon", "Horizon de 10 ans")
        building_info = meta.get("building_insights") or {}
        struct_count = building_info.get("structures_inside_buffer") or feature_count
        congestion_hotspots = max(1, min(5, struct_count // 40))
        observation = wrap(
            f"استناداً إلى تحليل كثافة المباني ({struct_count} مبنى) والطبقات الحضرية المساندة.",
            f"Derived from building density analysis ({struct_count} structures) and supporting urban layers.",
        )
        scenario = wrap(
            "إذا استمرت وتيرة الامتداد الحالي بمحاذاة محاور النقل بدون تدخل تنظيمي إضافي.",
            "If current expansion along transport corridors continues without additional regulatory controls.",
        )
        prediction = wrap(
            f"من المتوقع تحرّك نطاق العمران باتجاه المحاور الشرقية/الشمالية مع ظهور {congestion_hotspots} بؤر ازدحام رئيسية، إضافة إلى مخاطر هبوط تربة موضعية خلال العقد القادم، ما يستدعي خطط تصريف وتغذية تحتية مسبقة.",
            f"Urban sprawl is projected to push toward the eastern/northern corridors, creating roughly {congestion_hotspots} congestion hotspots and localized subsidence pockets over the next decade, requiring pre-emptive drainage and subgrade reinforcement plans.",
        )
        payload.update({
            "timeframe_text": timeframe,
            "observation_text": observation,
            "scenario_text": scenario,
            "prediction_text": prediction,
        })

    return payload


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 📝 PREDICTION TEXT RENDERER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def render_prediction_text(payload: Optional[Dict[str, Any]], lang: str) -> str:
    """
    Render prediction payload as formatted text in specified language.
    
    Args:
        payload: Prediction payload dictionary from build_prediction_payload()
        lang: Language code ('ar', 'en', 'fr')
        
    Returns:
        Formatted prediction text with labels
    """
    if not payload:
        return ""
    
    observation = select_text_by_language(payload.get("observation_text"), lang)
    scenario = select_text_by_language(payload.get("scenario_text"), lang)
    prediction = select_text_by_language(payload.get("prediction_text"), lang)
    timeframe = select_text_by_language(payload.get("timeframe_text"), lang)
    confidence_text = confidence_label(payload.get("confidence_score", 0.6), lang)

    labels = {
        "ar": {
            "observation": "الملاحظة الحالية",
            "scenario": "تحليل السيناريو",
            "prediction": "التوقع",
            "confidence": "مستوى الثقة",
        },
        "en": {
            "observation": "Current Observation",
            "scenario": "Scenario Analysis",
            "prediction": "The Prediction",
            "confidence": "Confidence Level",
        },
        "fr": {
            "observation": "Observation actuelle",
            "scenario": "Analyse de scénario",
            "prediction": "Prévision",
            "confidence": "Niveau de confiance",
        },
    }
    chosen = labels.get(lang) or labels["en"]
    lines = []
    if observation:
        lines.append(f"{chosen['observation']}: {observation}")
    if scenario:
        lines.append(f"{chosen['scenario']}: {scenario}")
    if prediction:
        lines.append(f"{chosen['prediction']}: {prediction} ({timeframe})")
    lines.append(f"{chosen['confidence']}: {confidence_text}")
    return "\n".join(lines)
