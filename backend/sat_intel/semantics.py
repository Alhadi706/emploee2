"""
sat_intel.semantics
===================
Formal semantic definitions for satellite intelligence outputs and indicators.

PURPOSE
-------
Strengthen the meaning of outputs so that labels like "vegetation_stress: high"
or "fire_risk: critical" carry explicit, documented operational significance —
not loose label assignments.

Each definition includes:
  meaning        — what the output actually measures
  inputs         — which indicators feed this output
  level_mapping  — classification → semantic level (informational/advisory/alert)
  suppress_quality_conditions — quality factors that trigger suppression
  use_guidance   — what downstream consumers SHOULD and SHOULD NOT do with this
  not_this       — explicit anti-confusion notes (what this is NOT)

Semantic levels:
  informational — confirms a signal exists; no decision should be based solely on this
  advisory      — warrants attention and contextual review; can inform planning
  alert         — warrants immediate professional attention and potential field verification

RULE: Alert level is ONLY reachable with real COG data + medium+ confidence.
"""
from __future__ import annotations

from typing import Any, Dict

# ── Intelligence output semantics ─────────────────────────────────────────────

INTEL_SEMANTICS: Dict[str, Dict[str, Any]] = {

    "vegetation_stress": {
        "meaning": (
            "A spectral signal suggesting reduced photosynthetic activity or "
            "biomass density compared to expected healthy vegetation levels. "
            "Derived from near-infrared / red reflectance ratios. "
            "Does NOT indicate a specific cause (drought, disease, clearing, fire)."
        ),
        "inputs": ["ndvi", "evi", "savi"],
        "level_mapping": {
            "none":     "informational",
            "moderate": "advisory",
            "high":     "advisory",
            "critical": "alert",
        },
        "suppress_quality_conditions": ["coverage_insufficient"],
        "use_guidance": (
            "Use to flag areas for follow-up ground survey or higher-resolution imagery. "
            "Do NOT use as a standalone proof of land degradation, environmental damage, "
            "or agricultural loss without ground-truth confirmation."
        ),
        "not_this": (
            "This is NOT a crop failure assessment. "
            "This is NOT a deforestation detection system. "
            "This is NOT a drought quantification metric."
        ),
        "applicable_consumers": [
            "environmental_monitoring",
            "agricultural_support",
            "infrastructure_greenery_auditing",
            "land_use_planning",
        ],
    },

    "flood_exposure": {
        "meaning": (
            "A spectral signal indicating anomalously high surface water presence "
            "or soil moisture levels. Derived from green / near-infrared / SWIR bands. "
            "Sensitive to standing water, saturated soils, and moist surfaces. "
            "Cloud shadows and dark surfaces can produce false positives."
        ),
        "inputs": ["ndwi", "mndwi"],
        "level_mapping": {
            "none":     "informational",
            "moderate": "advisory",
            "high":     "advisory",
            "critical": "alert",
        },
        "suppress_quality_conditions": ["coverage_insufficient", "coverage_poor"],
        "use_guidance": (
            "Use to identify areas warranting hydrological field inspection. "
            "Combine with rainfall records and DEM-based flood modelling for "
            "operational flood assessments. "
            "Do NOT issue evacuation or flood warnings based on this signal alone."
        ),
        "not_this": (
            "This is NOT a verified flood map. "
            "This is NOT a river gauge or hydraulic model output. "
            "This is NOT a precipitation measurement."
        ),
        "applicable_consumers": [
            "flood_awareness",
            "infrastructure_risk",
            "environmental_monitoring",
            "water_resource_management",
        ],
    },

    "fire_risk": {
        "meaning": (
            "A spectral signal indicating the presence of burn scars, active fire "
            "signatures, or post-fire vegetation loss. Derived from normalized "
            "burn ratio and burn area indices using near-infrared and SWIR bands. "
            "May also reflect dry, desiccated vegetation or certain rock types."
        ),
        "inputs": ["nbr", "bai"],
        "level_mapping": {
            "none":     "informational",
            "moderate": "advisory",
            "high":     "advisory",
            "critical": "alert",
        },
        "suppress_quality_conditions": ["coverage_insufficient"],
        "use_guidance": (
            "Use to flag candidate burn scar extents for verification. "
            "Combine with thermal anomaly data (MODIS/VIIRS) for active fire confirmation. "
            "Do NOT declare a fire emergency or issue fire risk warnings from this output alone."
        ),
        "not_this": (
            "This is NOT an active fire alert system. "
            "This is NOT a thermal hotspot detector. "
            "This is NOT a post-fire damage assessment without field verification."
        ),
        "applicable_consumers": [
            "fire_monitoring",
            "environmental_damage_assessment",
            "insurance_and_infrastructure",
            "forestry_and_land_management",
        ],
    },

    "urban_expansion": {
        "meaning": (
            "A spectral signal indicating increased built-up density, impervious "
            "surface coverage, or bare soil exposure. Derived from SWIR / NIR ratios "
            "sensitive to concrete, asphalt, compacted soil, and construction debris. "
            "Cannot distinguish informal vs. formal development or construction "
            "from demolition without temporal context."
        ),
        "inputs": ["ndbi", "bsi"],
        "level_mapping": {
            "none":     "informational",
            "moderate": "advisory",
            "high":     "advisory",
            "critical": "alert",
        },
        "suppress_quality_conditions": ["coverage_insufficient"],
        "use_guidance": (
            "Use to identify areas of potential unsanctioned construction or "
            "urban sprawl for planning review. "
            "Do NOT cite as definitive proof of illegal construction or encroachment "
            "without cross-referencing cadastral data and field inspection."
        ),
        "not_this": (
            "This is NOT a building footprint extractor. "
            "This is NOT a cadastral boundary verifier. "
            "This is NOT a legal encroachment determination."
        ),
        "applicable_consumers": [
            "urban_planning",
            "land_use_monitoring",
            "infrastructure_planning",
            "encroachment_detection_support",
            "security_monitoring_support",
        ],
    },
}

# ── Spectral indicator semantics ──────────────────────────────────────────────

INDICATOR_SEMANTICS: Dict[str, Dict[str, Any]] = {
    "ndvi": {
        "meaning": "Vegetation greenness proxy via NIR/RED contrast",
        "reliable_range": [-1.0, 1.0],
        "typical_range_vegetation": [0.2, 0.8],
        "interpretation_notes": "Values < 0 typically indicate water or cloud shadows",
    },
    "ndwi": {
        "meaning": "Surface water / vegetation water content via GREEN/NIR",
        "reliable_range": [-1.0, 1.0],
        "typical_range_water": [0.1, 1.0],
        "interpretation_notes": "Urban areas and dry vegetation produce negative values",
    },
    "mndwi": {
        "meaning": "Modified water index using GREEN/SWIR — better urban water separation",
        "reliable_range": [-1.0, 1.0],
        "interpretation_notes": "More specific than NDWI in built-up environments",
    },
    "nbr": {
        "meaning": "Burn scar indicator via NIR/SWIR2 contrast",
        "reliable_range": [-1.0, 1.0],
        "interpretation_notes": "Healthy vegetation: high values; burned: low/negative values",
    },
    "ndbi": {
        "meaning": "Built-up surface indicator via SWIR1/NIR contrast",
        "reliable_range": [-1.0, 1.0],
        "interpretation_notes": "Positive values indicate impervious/built surfaces",
    },
    "savi": {
        "meaning": "Soil-adjusted vegetation — corrects for bare soil background",
        "reliable_range": [-1.5, 1.5],
        "interpretation_notes": "More reliable than NDVI in semi-arid / sparse vegetation areas",
    },
    "evi": {
        "meaning": "Enhanced vegetation — atmospheric corrected, less saturation at high biomass",
        "reliable_range": [-1.0, 1.0],
        "interpretation_notes": "Complementary to NDVI; more sensitive in dense canopy areas",
    },
    "bai": {
        "meaning": "Burn Area Index — discriminates active fire and fresh char",
        "reliable_range": [0.0, 1000.0],
        "interpretation_notes": "High values (>20) indicate active or very recent burning",
    },
    "bsi": {
        "meaning": "Bare soil index — sensitive to soil exposure and degradation",
        "reliable_range": [-1.0, 1.0],
        "interpretation_notes": "Positive values indicate high bare soil fraction",
    },
    "dnbr": {
        "meaning": "Differenced NBR — requires two scenes; quantifies burn severity change",
        "reliable_range": [-2.0, 2.0],
        "interpretation_notes": "Requires pre/post fire scenes; >0.27 = moderate severity",
    },
}


def get_output_semantics(output_type: str) -> Dict[str, Any]:
    """Return the full semantic definition for an intelligence output type."""
    sem = INTEL_SEMANTICS.get(output_type)
    if sem is None:
        return {
            "output_type": output_type,
            "meaning": "No semantic definition available for this output type.",
            "note": "Register this output type in sat_intel.semantics.INTEL_SEMANTICS.",
        }
    return {"output_type": output_type, **sem}


def get_indicator_semantics(indicator_key: str) -> Dict[str, Any]:
    """Return the semantic definition for a spectral indicator."""
    sem = INDICATOR_SEMANTICS.get(indicator_key)
    if sem is None:
        return {
            "indicator_key": indicator_key,
            "meaning": "No semantic definition registered.",
        }
    return {"indicator_key": indicator_key, **sem}


def resolve_semantic_level(
    output_type: str,
    effective_classification: str,
    is_real: bool,
    confidence_class: str,
) -> str:
    """
    Determine the final semantic level for an intelligence output,
    applying the ALERT guard: only real + medium+ data can reach alert.

    Returns: "informational" | "advisory" | "alert"
    """
    sem = INTEL_SEMANTICS.get(output_type, {})
    raw_level = sem.get("level_mapping", {}).get(effective_classification, "informational")

    if raw_level == "alert":
        # Guard: alert requires real data + sufficient confidence
        if not is_real or confidence_class not in ("high", "medium"):
            return "advisory"
    return raw_level
