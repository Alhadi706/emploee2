"""
sat_intel.interpretation
========================
Deterministic interpretation layer.

Separates raw index values from domain meaning.

Rules:
- All logic is threshold-based — no ML, no randomness.
- Each function is pure (same input → same output).
- Thresholds are read from config, not hardcoded here.
"""
from __future__ import annotations

from typing import Any, Dict, List

from sat_intel.config import INTELLIGENCE_RULES, MAGNITUDE_THRESHOLDS


# ── Change magnitude ───────────────────────────────────────────────────────────

def change_magnitude_label(delta: float, indicator_key: str) -> str:
    """
    Convert a numeric delta (after - before) into a categorical label.
    Uses absolute value — direction is captured by delta sign, not severity.
    """
    thresholds = MAGNITUDE_THRESHOLDS.get(indicator_key, (0.0, 0.10, 0.20, 0.35))
    a = abs(delta)
    if a <= thresholds[0]:
        return "none"
    elif a <= thresholds[1]:
        return "minor"
    elif a <= thresholds[2]:
        return "moderate"
    elif a <= thresholds[3]:
        return "significant"
    else:
        return "critical"


def change_direction(delta: float, threshold: float = 0.02) -> str:
    """Return 'increase', 'decrease', or 'stable'."""
    if delta > threshold:
        return "increase"
    elif delta < -threshold:
        return "decrease"
    return "stable"


# ── Intelligence classification ────────────────────────────────────────────────

def intelligence_classification(combined_signal: float, rule_key: str) -> str:
    """
    Convert a combined signal value into a severity classification.

    Logic:
    - below low_threshold  → 'none'
    - between              → 'moderate'
    - above high_threshold → 'high'
    - above 1.8× high      → 'critical'

    Returns one of: none | low | moderate | high | critical | unknown
    """
    rule = INTELLIGENCE_RULES.get(rule_key)
    if rule is None:
        return "unknown"
    low = rule["low_threshold"]
    high = rule["high_threshold"]
    v = abs(combined_signal)
    if v < low:
        return "none"
    elif v < high:
        return "moderate"
    elif v < high * 1.8:
        return "high"
    else:
        return "critical"


def combine_signals(mean_values: List[float]) -> float:
    """
    Produce a single representative signal from multiple indicator means.
    Strategy: mean of absolute values — avoids positive/negative cancellation.
    """
    if not mean_values:
        return 0.0
    import numpy as np
    return float(np.mean(np.abs(mean_values)))


# ── Vegetation interpretation ──────────────────────────────────────────────────

def interpret_ndvi(mean_ndvi: float) -> str:
    """Human-readable NDVI health label."""
    if mean_ndvi > 0.6:
        return "dense_vegetation"
    elif mean_ndvi > 0.3:
        return "moderate_vegetation"
    elif mean_ndvi > 0.1:
        return "sparse_or_stressed"
    elif mean_ndvi > 0.0:
        return "bare_soil_or_rock"
    else:
        return "water_or_shadow"


def interpret_ndwi(mean_ndwi: float) -> str:
    if mean_ndwi > 0.3:
        return "water_body"
    elif mean_ndwi > 0.0:
        return "moisture_present"
    elif mean_ndwi > -0.3:
        return "dry_land"
    else:
        return "very_dry"


def interpret_nbr(mean_nbr: float, dnbr: float = None) -> str:
    """Interpret NBR with optional dNBR for burn severity."""
    if dnbr is not None:
        if dnbr > 0.66:
            return "high_severity_burn"
        elif dnbr > 0.44:
            return "moderate_high_burn"
        elif dnbr > 0.27:
            return "moderate_low_burn"
        elif dnbr > 0.10:
            return "low_severity_burn"
        else:
            return "unburned_or_regrowth"
    if mean_nbr > 0.5:
        return "healthy_vegetation_low_fire_risk"
    elif mean_nbr > 0.1:
        return "moderate_condition"
    else:
        return "possible_burn_area"


# ── Dispatch table for per-indicator interpretation ───────────────────────────

_INTERPRET_FN = {
    "ndvi": lambda mean, **_: interpret_ndvi(mean),
    "ndwi": lambda mean, **_: interpret_ndwi(mean),
    "nbr":  lambda mean, **kw: interpret_nbr(mean, dnbr=kw.get("dnbr")),
}


def interpret_indicator(indicator_key: str, mean_value: float, **kwargs) -> Dict[str, Any]:
    """
    Return an interpretation dict for an indicator result.
    Always returns a dict with at least 'label' and 'indicator' keys.
    """
    fn = _INTERPRET_FN.get(indicator_key)
    label = fn(mean_value, **kwargs) if fn else "computed"
    return {
        "indicator": indicator_key,
        "mean": round(mean_value, 4),
        "label": label,
    }
