"""
sat_intel.validity
==================
Operational validity gates.

PURPOSE
-------
Prevent weak inputs from generating overconfident intelligence outputs.

Separates three distinct levels of output:
  computed      — math completed, value exists
  interpretable — value is meaningful given coverage and quality
  actionable    — output can inform an operational decision

A computed result is NOT automatically interpretable.
An interpretable result is NOT automatically actionable.

GATE RULES (deterministic, no ML)
-----------------------------------
Indicator validity:
  - valid_pixel_pct < 30  → SUPPRESSED   (no interpretation)
  - valid_pixel_pct < 60  → downgraded   (confidence forced to low)
  - simulated scene        → cap at advisory level
  - data is real + medium+ quality → accepted as-is

Comparison validity:
  - comparability = not_comparable → suppress change claims
  - comparability = weakly_comparable → downgrade magnitude labels
  - simulated scene in pair → cap at informational level

Intelligence output validity:
  - source indicator confidence low → suppress "critical" / "high" claims
  - simulated data → cap at advisory
  - downgrade "critical" to "moderate" when confidence is insufficient
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

# Coverage minimums (mirrors quality.py — must stay consistent)
_MIN_VALID_PCT_TO_INTERPRET = 30.0   # below this: suppress entirely
_MIN_VALID_PCT_FOR_MEDIUM   = 60.0   # below this: downgrade to "low"

# Magnitude labels that require sufficient confidence before using
_STRONG_MAGNITUDES = {"significant", "critical"}
_STRONG_CLASSIFICATIONS = {"high", "critical"}


def gate_indicator(
    mean_value: float,
    valid_pixel_pct: float,
    indicator_type: str,
    quality: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Gate an indicator result.

    Returns
    -------
    {
      verdict: "accepted" | "downgraded" | "suppressed",
      operational_level: "informational" | "advisory" | "operational",
      applied_rules: list of rule names that fired,
      suppression_reason: str | None,
      effective_confidence: str,
    }
    """
    rules: List[str] = []
    suppression_reason: Optional[str] = None
    confidence = quality.get("confidence_class", "low")

    # Rule G1: Insufficient coverage → suppress
    if valid_pixel_pct < _MIN_VALID_PCT_TO_INTERPRET:
        rules.append("G1_coverage_too_low")
        return {
            "verdict": "suppressed",
            "operational_level": "informational",
            "applied_rules": rules,
            "suppression_reason": (
                f"valid_pixel_pct={valid_pixel_pct:.1f}% is below minimum threshold "
                f"({_MIN_VALID_PCT_TO_INTERPRET}%) — value should not be interpreted"
            ),
            "effective_confidence": "low",
        }

    # Rule G2: Poor coverage → force confidence to low
    if valid_pixel_pct < _MIN_VALID_PCT_FOR_MEDIUM and confidence in ("high", "medium"):
        confidence = "low"
        rules.append("G2_coverage_poor_confidence_downgraded")

    # Rule G3: Simulated data → cap at advisory
    is_real = quality.get("data_is_real", False)
    if not is_real:
        rules.append("G3_simulated_data")
        if confidence == "high":
            confidence = "medium"
            rules.append("G3a_confidence_capped_at_medium")

    # Determine operational level
    level_map = {
        "high":   "operational",
        "medium": "advisory",
        "low":    "informational",
    }
    op_level = level_map.get(confidence, "informational")

    verdict = "downgraded" if rules else "accepted"
    return {
        "verdict": verdict,
        "operational_level": op_level,
        "applied_rules": rules,
        "suppression_reason": suppression_reason,
        "effective_confidence": confidence,
    }


def gate_comparison(
    change_magnitude: str,
    change_direction: str,
    comparability: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Gate a scene comparison result.

    Returns
    -------
    {
      verdict: "accepted" | "downgraded" | "suppressed",
      effective_magnitude: str (may be downgraded),
      operational_level: str,
      applied_rules: list,
      suppression_reason: str | None,
    }
    """
    rules: List[str] = []
    effective_magnitude = change_magnitude
    suppression_reason: Optional[str] = None
    comp_class = comparability.get("comparability_class", "not_comparable")

    # Rule C1: Not comparable → suppress change claims
    if comp_class == "not_comparable":
        rules.append("C1_not_comparable")
        return {
            "verdict": "suppressed",
            "effective_magnitude": "none",
            "operational_level": "informational",
            "applied_rules": rules,
            "suppression_reason": (
                "comparability_class=not_comparable — "
                "scenes cannot reliably support change detection"
            ),
        }

    # Rule C2: Weakly comparable → downgrade strong change labels
    if comp_class == "weakly_comparable" and change_magnitude in _STRONG_MAGNITUDES:
        _downgrade_map = {"significant": "moderate", "critical": "moderate"}
        effective_magnitude = _downgrade_map[change_magnitude]
        rules.append(
            f"C2_magnitude_downgraded: {change_magnitude} → {effective_magnitude} "
            f"(comparability=weakly_comparable)"
        )

    # Rule C3: Simulated pair → operational level capped at informational
    has_simulated = comparability.get("factors", [])
    is_simulated_pair = any("simulated_scene_in_pair" in f for f in has_simulated)
    if is_simulated_pair:
        rules.append("C3_simulated_pair_level_capped")

    op_level = "informational" if is_simulated_pair else (
        "advisory" if comp_class == "weakly_comparable" else "advisory"
    )
    # Note: comparisons never reach "operational" level without field validation

    verdict = "downgraded" if rules else "accepted"
    return {
        "verdict": verdict,
        "effective_magnitude": effective_magnitude,
        "operational_level": op_level,
        "applied_rules": rules,
        "suppression_reason": suppression_reason,
    }


def gate_intelligence_output(
    classification: str,
    output_type: str,
    source_quality: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Gate an intelligence output (vegetation_stress, fire_risk, etc.).

    Parameters
    ----------
    classification  : raw classification from interpretation (none/moderate/high/critical)
    output_type     : e.g. "vegetation_stress"
    source_quality  : quality result from assess_scene_quality for the input scene

    Returns
    -------
    {
      verdict: "accepted" | "downgraded" | "suppressed",
      effective_classification: str,
      operational_level: str,
      semantic_level: "informational" | "advisory" | "alert",
      applied_rules: list,
      suppression_reason: str | None,
    }
    """
    rules: List[str] = []
    effective = classification
    suppression_reason: Optional[str] = None
    conf = source_quality.get("confidence_class", "low")
    is_real = source_quality.get("data_is_real", False)
    vp = source_quality.get("valid_pixel_pct", 0.0)

    # Rule I1: Insufficient coverage → suppress entirely
    if vp < _MIN_VALID_PCT_TO_INTERPRET:
        rules.append("I1_coverage_too_low")
        return {
            "verdict": "suppressed",
            "effective_classification": "suppressed",
            "operational_level": "informational",
            "semantic_level": "informational",
            "applied_rules": rules,
            "suppression_reason": (
                f"Output suppressed: valid_pixel_pct={vp:.1f}% is below minimum "
                f"({_MIN_VALID_PCT_TO_INTERPRET}%)"
            ),
        }

    # Rule I2: Low confidence → cap "high" and "critical" at "moderate"
    if conf == "low" and classification in _STRONG_CLASSIFICATIONS:
        effective = "moderate"
        rules.append(
            f"I2_classification_capped: {classification} → moderate "
            f"(confidence_class=low)"
        )

    # Rule I3: Simulated data → no "critical" outputs
    if not is_real and classification == "critical":
        effective = "high" if effective == "critical" else effective
        rules.append("I3_simulated_no_critical")

    # Rule I4: Simulated → semantic level capped at advisory (never alert)
    if not is_real and effective in _STRONG_CLASSIFICATIONS:
        rules.append("I4_simulated_no_alert")

    # Determine semantic level
    # alert requires: real data + confidence medium+ + classification high or critical
    if (
        is_real
        and conf in ("high", "medium")
        and effective in ("high", "critical")
    ):
        semantic_level = "alert"
    elif effective == "none":
        semantic_level = "informational"
    else:
        semantic_level = "advisory"

    # Operational level follows overall quality
    op_level_map = {
        "high":   "operational",
        "medium": "advisory",
        "low":    "informational",
    }
    op_level = op_level_map.get(conf, "informational")
    if not is_real:
        op_level = "informational"

    verdict = "downgraded" if rules else "accepted"
    return {
        "verdict": verdict,
        "effective_classification": effective,
        "operational_level": op_level,
        "semantic_level": semantic_level,
        "applied_rules": rules,
        "suppression_reason": suppression_reason,
    }
