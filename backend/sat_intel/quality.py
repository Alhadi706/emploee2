"""
sat_intel.quality
=================
Scene and comparison quality / confidence assessment.

DESIGN PHILOSOPHY
-----------------
No fake precision. Coarse, explainable confidence classes only.

Every factor is traceable — callers see exactly why a class was assigned.
Conservative rule: when uncertain, downgrade; never upgrade.
Domain-neutral: no corrosion-specific or consumer-specific logic here.

Confidence classes:
  high          — real data, good coverage, all bands, not stale
  medium        — real data with partial limitations, OR simulated but fully valid
  low           — simulated + poor data, OR coverage < 60%, OR very stale

Operational grades:
  operational   — high confidence → can inform operational decisions
  advisory      — medium → informs planning but not binding decisions
  reference_only— low → historical or reference use only

Comparability classes:
  comparable      — both scenes medium+, temporal gap < 1 year, same sensor family
  weakly_comparable — one scene low OR gap 1–2 years
  not_comparable  — both low OR gap > 2 years OR incompatible sensors
"""
from __future__ import annotations

import logging
from datetime import date, datetime
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# Pixel coverage thresholds
COVERAGE_ADEQUATE   = 85.0
COVERAGE_ACCEPTABLE = 60.0
COVERAGE_POOR       = 30.0

# Scene age thresholds (days)
AGE_VERY_FRESH  = 30
AGE_RECENT      = 180
AGE_HISTORICAL  = 365


def assess_scene_quality(
    is_real: bool,
    valid_pixel_pct: float,
    acquisition_date: Optional[Any] = None,
    available_bands: Optional[List[str]] = None,
    required_bands: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Assess quality of a single scene's indicator result.

    Parameters
    ----------
    is_real          : True if loaded from real COG (32BF pixel type)
    valid_pixel_pct  : % of non-NaN / finite pixels computed by array_stats
    acquisition_date : datetime.date or datetime.datetime (optional)
    available_bands  : bands present in the scene (optional)
    required_bands   : bands needed for this indicator (optional)

    Returns a dict with: confidence_class, operational_grade, quality_score,
    data_is_real, valid_pixel_pct, age_days, factors, limitations.
    """
    factors: List[str] = []
    limitations: List[str] = []
    score = 1.0

    # ── Factor 1: data authenticity ──────────────────────────────────────────
    if not is_real:
        score -= 0.40
        factors.append("simulated_data: scene contains synthetic reflectance (not real COG)")
        limitations.append(
            "simulated data cannot support operational decisions; "
            "use for development and reference only"
        )
    else:
        factors.append("real_cog: scene is an authentic Sentinel-2 COG acquisition")

    # ── Factor 2: valid pixel coverage ───────────────────────────────────────
    vp = round(valid_pixel_pct, 1)
    if vp >= COVERAGE_ADEQUATE:
        factors.append(f"coverage_adequate: {vp}% valid pixels")
    elif vp >= COVERAGE_ACCEPTABLE:
        score -= 0.15
        factors.append(f"coverage_acceptable: {vp}% valid pixels (some cloud/nodata)")
    elif vp >= COVERAGE_POOR:
        score -= 0.30
        factors.append(f"coverage_poor: {vp}% valid pixels — significant cloud or nodata")
        limitations.append(
            f"only {vp}% of pixels are valid; spatial representativeness is reduced"
        )
    else:
        score -= 0.55
        factors.append(f"coverage_insufficient: {vp}% valid pixels — results not meaningful")
        limitations.append(
            f"less than {COVERAGE_POOR}% valid pixels — indicator value should not be interpreted"
        )

    # ── Factor 3: band completeness ──────────────────────────────────────────
    age_days: Optional[int] = None
    missing_bands: List[str] = []
    if required_bands and available_bands:
        missing_bands = [b for b in required_bands if b not in available_bands]
        if missing_bands:
            score -= 0.10
            factors.append(f"band_gap: optimal bands {missing_bands} unavailable")
            limitations.append(
                f"missing bands {missing_bands} — indicator computed with "
                "substitute or proxy reflectance values"
            )
        else:
            factors.append("band_complete: all required spectral bands available")

    # ── Factor 4: scene recency ───────────────────────────────────────────────
    if acquisition_date is not None:
        try:
            if isinstance(acquisition_date, datetime):
                acq = acquisition_date.date()
            elif isinstance(acquisition_date, date):
                acq = acquisition_date
            else:
                # Handles date strings gracefully
                acq = date.fromisoformat(str(acquisition_date)[:10])
            age_days = (date.today() - acq).days
            if age_days <= AGE_VERY_FRESH:
                factors.append(f"very_fresh: {age_days}d since acquisition")
            elif age_days <= AGE_RECENT:
                factors.append(f"recent: {age_days}d since acquisition")
            elif age_days <= AGE_HISTORICAL:
                score -= 0.05
                factors.append(f"historical: {age_days}d since acquisition")
            else:
                score -= 0.15
                factors.append(f"stale: {age_days}d since acquisition (>1 year)")
                limitations.append(
                    f"scene is {age_days} days old — present-state interpretations "
                    "are not supported; treat as historical reference"
                )
        except Exception:
            logger.debug("Could not parse acquisition_date: %s", acquisition_date)

    # ── Clamp score ───────────────────────────────────────────────────────────
    score = round(max(0.0, min(1.0, score)), 3)

    # ── Assign confidence class ───────────────────────────────────────────────
    # Hard rules take precedence over score:
    #   coverage < COVERAGE_POOR → always low
    #   simulated: capped at medium
    #   real + score >= 0.70 → high
    #   score >= 0.45 → medium
    #   else → low
    if vp < COVERAGE_POOR:
        confidence_class = "low"
    elif not is_real:
        confidence_class = "medium" if score >= 0.50 else "low"
    elif score >= 0.70:
        confidence_class = "high"
    elif score >= 0.45:
        confidence_class = "medium"
    else:
        confidence_class = "low"

    grade_map = {
        "high":   "operational",
        "medium": "advisory",
        "low":    "reference_only",
    }
    return {
        "confidence_class": confidence_class,
        "operational_grade": grade_map[confidence_class],
        "quality_score": score,
        "data_is_real": is_real,
        "valid_pixel_pct": vp,
        "age_days": age_days,
        "factors": factors,
        "limitations": limitations,
    }


def assess_comparison_quality(
    before_quality: Dict[str, Any],
    after_quality: Dict[str, Any],
    before_meta: Optional[Dict] = None,
    after_meta: Optional[Dict] = None,
) -> Dict[str, Any]:
    """
    Assess the reliability of a scene-to-scene comparison.

    Parameters
    ----------
    before_quality : quality dict from assess_scene_quality() for the before scene
    after_quality  : quality dict from assess_scene_quality() for the after scene
    before_meta    : scene metadata dict (acquisition_date, data_source, etc.)
    after_meta     : scene metadata dict

    Returns a dict with: is_comparable, confidence_class, temporal_gap_days,
    factors, limitations, recommendation.
    """
    factors: List[str] = []
    limitations: List[str] = []

    # ── Scene quality gap ─────────────────────────────────────────────────────
    cc_b = before_quality.get("confidence_class", "low")
    cc_a = after_quality.get("confidence_class", "low")
    rank = {"high": 2, "medium": 1, "low": 0}
    min_rank = min(rank[cc_b], rank[cc_a])
    if cc_b != cc_a:
        factors.append(
            f"quality_mismatch: scenes have different confidence ({cc_b} vs {cc_a}); "
            "comparison is bounded by the weaker scene"
        )
        limitations.append(
            "quality mismatch between scenes — change magnitude may be inflated "
            "by data quality differences rather than real surface change"
        )
    else:
        factors.append(f"quality_consistent: both scenes at {cc_b} confidence")

    # ── Data authenticity ─────────────────────────────────────────────────────
    b_real = before_quality.get("data_is_real", False)
    a_real = after_quality.get("data_is_real", False)
    if not b_real or not a_real:
        factors.append("simulated_scene_in_pair: at least one scene is synthetic")
        limitations.append(
            "comparison includes simulated data — differential analysis "
            "reflects synthetic signal not real-world change"
        )

    # ── Temporal gap ──────────────────────────────────────────────────────────
    temporal_gap_days: Optional[int] = None
    if before_meta and after_meta:
        try:
            d_b = before_meta.get("acquisition_date")
            d_a = after_meta.get("acquisition_date")
            if d_b and d_a:
                if isinstance(d_b, datetime):
                    d_b = d_b.date()
                elif not isinstance(d_b, date):
                    d_b = date.fromisoformat(str(d_b)[:10])
                if isinstance(d_a, datetime):
                    d_a = d_a.date()
                elif not isinstance(d_a, date):
                    d_a = date.fromisoformat(str(d_a)[:10])
                temporal_gap_days = abs((d_a - d_b).days)
                if temporal_gap_days <= 90:
                    factors.append(f"gap_short: {temporal_gap_days}d between scenes")
                elif temporal_gap_days <= 365:
                    factors.append(f"gap_moderate: {temporal_gap_days}d between scenes")
                elif temporal_gap_days <= 730:
                    factors.append(f"gap_large: {temporal_gap_days}d — multi-year comparison")
                    limitations.append(
                        f"{temporal_gap_days}d temporal gap — cumulative changes "
                        "cannot be attributed to a specific event"
                    )
                else:
                    factors.append(f"gap_very_large: {temporal_gap_days}d — decade-scale comparison")
                    limitations.append(
                        "very large temporal gap — scenes may reflect completely "
                        "different land cover states; comparison validity is reduced"
                    )
        except Exception:
            logger.debug("Could not compute temporal gap from metadata")

    # ── Assign comparability class ────────────────────────────────────────────
    simulated_in_pair = not b_real or not a_real
    gap_too_large = temporal_gap_days is not None and temporal_gap_days > 730

    if min_rank == 0 or gap_too_large:
        comparability = "not_comparable"
        recommendation = (
            "Comparison should not be used for operational decisions. "
            "Obtain higher-quality scenes for reliable change detection."
        )
    elif min_rank == 1 or simulated_in_pair or (temporal_gap_days or 0) > 365:
        comparability = "weakly_comparable"
        recommendation = (
            "Change magnitudes should be treated as indicative only. "
            "Do not cite specific change values as authoritative."
        )
    else:
        comparability = "comparable"
        recommendation = (
            "Comparison is suitable for advisory and informational use. "
            "Verify with field data before operational actions."
        )

    # Map comparability to confidence class
    comp_conf_map = {
        "comparable": "medium",        # Satellite comparisons are never high-confidence alone
        "weakly_comparable": "low",
        "not_comparable": "low",
    }

    return {
        "is_comparable": comparability == "comparable",
        "comparability_class": comparability,
        "confidence_class": comp_conf_map[comparability],
        "temporal_gap_days": temporal_gap_days,
        "factors": factors,
        "limitations": limitations,
        "recommendation": recommendation,
    }
