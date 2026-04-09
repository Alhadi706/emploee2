"""
sat_intel.contracts
===================
Consumer-facing integration contracts.

PURPOSE
-------
Define clean, stable interfaces for downstream consumers of satellite intelligence.
A consumer retrieves a summary and gets:
  - key indicator values
  - intelligence outputs WITH confidence and validity
  - provenance (where did this come from, is it real)
  - limitations (what NOT to conclude)
  - usage_grade (operational | advisory | reference_only)

DESIGN PRINCIPLES
-----------------
1. Every summary is self-contained — consumer does not need to know internal
   module structure to understand what they received and its reliability.
2. Quality and validity are embedded, not optional fields.
3. Limitations are stated explicitly; overconfident use is made visibly wrong.
4. Domain-neutral — no corrosion, flood management, or other domain wiring here.
   Consumers apply their domain lens on top.

CONTRACTS
---------
  SceneIntelligenceSummary     — full intelligence picture for a single scene
  ComparisonIntelligenceSummary — change signal between two scenes

Builders:
  build_scene_summary(scene_uid, workflow_key)
  build_comparison_summary(before_uid, after_uid, indicator_types)
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sat_intel import config, raster_access
from sat_intel.quality import assess_scene_quality, assess_comparison_quality
from sat_intel.semantics import get_output_semantics, resolve_semantic_level
from sat_intel.services import ComparisonService, IndicatorService, IntelligenceService
from sat_intel.validity import gate_indicator, gate_comparison, gate_intelligence_output

logger = logging.getLogger(__name__)

_ind = IndicatorService()
_cmp = ComparisonService()
_int = IntelligenceService()


def build_scene_summary(
    scene_uid: str,
    workflow_key: str = "environment_summary",
) -> Dict[str, Any]:
    """
    Build a canonical consumer-facing scene intelligence summary.

    Executes the specified workflow, applies quality and validity assessment,
    and returns a self-contained intelligence contract.

    Parameters
    ----------
    scene_uid    : scene identifier
    workflow_key : which workflow to run (default: environment_summary)

    Returns
    -------
    {
      contract_type: "scene_intelligence_summary",
      scene_uid, workflow_key, generated_at,
      provenance: {data_is_real, acquisition_date, data_source, ...},
      quality: {confidence_class, operational_grade, quality_score, factors, ...},
      indicators: [{type, mean, interpretation, validity, quality}, ...],
      intelligence_outputs: [{type, classification, semantic_level, validity, ...}],
      summary_text: str (plain-language summary),
      usage_grade: "operational" | "advisory" | "reference_only",
      limitations: [str, ...],
      computed_at: ISO timestamp,
    }
    """
    wf = config.WORKFLOW_DEFINITIONS.get(workflow_key)
    if wf is None:
        raise ValueError(
            f"Unknown workflow '{workflow_key}'. "
            f"Valid: {sorted(config.WORKFLOW_DEFINITIONS)}"
        )

    now = datetime.now(timezone.utc)
    limitations: List[str] = []
    indicators_out: List[Dict] = []
    intel_out: List[Dict] = []

    # ── Load scene metadata for quality assessment ────────────────────────────
    with raster_access.get_conn() as conn:
        with conn.cursor() as cur:
            ids = raster_access.resolve_scene(cur, scene_uid)
            if ids is None:
                raise ValueError(f"Scene not found: '{scene_uid}'")
            _, sid = ids
            is_real = raster_access.is_real_scene(cur, sid)
            meta = raster_access.get_scene_meta(cur, sid)
            avail_bands = raster_access.available_bands(cur, sid)

    # ── Compute indicators ────────────────────────────────────────────────────
    scene_valid_pixel_pcts: List[float] = []
    scene_quality: Optional[Dict] = None

    for ind_key in wf["indicators"]:
        required_band_names = list(config.BAND_REQUIREMENTS.get(ind_key, {}).values())
        try:
            result = _ind.compute(scene_uid, ind_key)
        except ValueError as exc:
            # Missing bands — skip silently, note limitations
            limitations.append(f"Indicator '{ind_key}' not available: {exc}")
            continue
        except Exception as exc:
            limitations.append(f"Indicator '{ind_key}' computation failed: {exc}")
            logger.warning("Indicator %s failed for %s: %s", ind_key, scene_uid, exc)
            continue

        vp = result.get("valid_pixel_pct", 0.0)
        scene_valid_pixel_pcts.append(vp)

        # Assess quality for this result
        q = assess_scene_quality(
            is_real=is_real,
            valid_pixel_pct=vp,
            acquisition_date=meta.get("acquisition_date") if meta else None,
            available_bands=avail_bands,
            required_bands=required_band_names,
        )
        if scene_quality is None:
            scene_quality = q  # use first indicator's quality as scene-level quality

        # Apply validity gate
        vig = gate_indicator(
            mean_value=result["mean"],
            valid_pixel_pct=vp,
            indicator_type=ind_key,
            quality=q,
        )
        limitations.extend(q["limitations"])

        indicators_out.append({
            "indicator_type": ind_key,
            "mean": result["mean"],
            "std": result.get("std"),
            "interpretation": result.get("interpretation", {}),
            "quality": {
                "confidence_class": q["confidence_class"],
                "operational_grade": q["operational_grade"],
                "quality_score": q["quality_score"],
                "valid_pixel_pct": vp,
            },
            "validity": vig,
        })

    # Fall-back: if no indicators computed, build a minimal quality from scene alone
    if scene_quality is None:
        scene_quality = assess_scene_quality(
            is_real=is_real,
            valid_pixel_pct=0.0,
            acquisition_date=meta.get("acquisition_date") if meta else None,
            available_bands=avail_bands,
            required_bands=[],
        )

    # ── Derive intelligence outputs ───────────────────────────────────────────
    computed_types = {i["indicator_type"] for i in indicators_out}
    for out_type in wf["intel_outputs"]:
        rule = config.INTELLIGENCE_RULES.get(out_type, {})
        needed = set(rule.get("sources", []))
        if not needed.intersection(computed_types):
            limitations.append(
                f"Intelligence output '{out_type}' skipped: "
                "no source indicators available"
            )
            continue
        try:
            raw = _int.derive(scene_uid, out_type)
        except Exception as exc:
            limitations.append(f"Intelligence '{out_type}' failed: {exc}")
            logger.warning("Intel derive %s/%s failed: %s", scene_uid, out_type, exc)
            continue

        raw_class = raw.get("classification", "none")
        vig = gate_intelligence_output(
            classification=raw_class,
            output_type=out_type,
            source_quality=scene_quality,
        )
        eff_class = vig["effective_classification"]
        sem_level = resolve_semantic_level(
            output_type=out_type,
            effective_classification=eff_class,
            is_real=is_real,
            confidence_class=scene_quality["confidence_class"],
        )
        sem = get_output_semantics(out_type)

        intel_out.append({
            "output_type": out_type,
            "raw_classification": raw_class,
            "effective_classification": eff_class,
            "semantic_level": sem_level,
            "validity": vig,
            "meaning": sem.get("meaning"),
            "use_guidance": sem.get("use_guidance"),
            "not_this": sem.get("not_this"),
        })

    # ── Deduplicate limitations ───────────────────────────────────────────────
    seen: set = set()
    unique_limitations: List[str] = []
    for lim in limitations:
        if lim not in seen:
            seen.add(lim)
            unique_limitations.append(lim)

    # ── Plain-language summary ────────────────────────────────────────────────
    usage_grade = scene_quality["operational_grade"]
    summary_text = _build_scene_summary_text(
        scene_uid, is_real, indicators_out, intel_out, scene_quality, usage_grade
    )

    return {
        "contract_type": "scene_intelligence_summary",
        "scene_uid": scene_uid,
        "workflow_key": workflow_key,
        "generated_at": now.isoformat(),
        "provenance": {
            "data_is_real": is_real,
            "acquisition_date": str(meta["acquisition_date"]) if meta else None,
            "data_source": meta.get("data_source") if meta else "unknown",
            "bands_available": avail_bands,
        },
        "quality": scene_quality,
        "indicators": indicators_out,
        "intelligence_outputs": intel_out,
        "summary_text": summary_text,
        "usage_grade": usage_grade,
        "limitations": unique_limitations,
        "computed_at": now.isoformat(),
    }


def build_comparison_summary(
    before_uid: str,
    after_uid: str,
    indicator_types: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Build a canonical comparison intelligence summary between two scenes.

    Parameters
    ----------
    before_uid       : UID of the baseline scene
    after_uid        : UID of the current/after scene
    indicator_types  : which indicators to compare (default: ndvi, ndwi, nbr)

    Returns
    -------
    {
      contract_type: "comparison_intelligence_summary",
      before_uid, after_uid, generated_at,
      provenance: {before: {...}, after: {...}},
      comparability: {comparability_class, confidence_class, temporal_gap_days, ...},
      comparisons: [{indicator_type, delta_mean, ..., validity, quality}, ...],
      reliable_changes: subset of comparisons not suppressed,
      usage_grade: str,
      limitations: [str, ...],
      computed_at: ISO timestamp,
    }
    """
    if indicator_types is None:
        indicator_types = ["ndvi", "ndwi", "nbr"]

    now = datetime.now(timezone.utc)
    limitations: List[str] = []

    # ── Load scene metadata ───────────────────────────────────────────────────
    with raster_access.get_conn() as conn:
        with conn.cursor() as cur:
            for uid, label in [(before_uid, "before"), (after_uid, "after")]:
                if raster_access.resolve_scene(cur, uid) is None:
                    raise ValueError(f"Scene not found ({label}): '{uid}'")

            is_real_b = raster_access.is_real_scene(cur, before_uid)
            is_real_a = raster_access.is_real_scene(cur, after_uid)
            meta_b = raster_access.get_scene_meta(cur, before_uid)
            meta_a = raster_access.get_scene_meta(cur, after_uid)
            avail_b = raster_access.available_bands(cur, before_uid)
            avail_a = raster_access.available_bands(cur, after_uid)

    # ── Assess scene quality (use 100% coverage proxy — no indicator computed yet) ──
    q_b = assess_scene_quality(
        is_real=is_real_b,
        valid_pixel_pct=95.0,  # conservative estimate before per-indicator computation
        acquisition_date=meta_b.get("acquisition_date") if meta_b else None,
        available_bands=avail_b,
        required_bands=[],
    )
    q_a = assess_scene_quality(
        is_real=is_real_a,
        valid_pixel_pct=95.0,
        acquisition_date=meta_a.get("acquisition_date") if meta_a else None,
        available_bands=avail_a,
        required_bands=[],
    )

    comparability = assess_comparison_quality(q_b, q_a, meta_b, meta_a)
    limitations.extend(comparability.get("limitations", []))

    # ── Perform comparisons ───────────────────────────────────────────────────
    comparisons_out: List[Dict] = []
    for ind_key in indicator_types:
        required_bands_b = list(config.BAND_REQUIREMENTS.get(ind_key, {}).values())
        required_bands_a = required_bands_b

        # Skip if bands absent in either scene
        missing_b = [b for b in required_bands_b if b not in avail_b]
        missing_a = [b for b in required_bands_a if b not in avail_a]
        if missing_b or missing_a:
            limitations.append(
                f"Indicator '{ind_key}' skipped: missing bands "
                f"before={missing_b}, after={missing_a}"
            )
            continue

        try:
            result = _cmp.compare(before_uid, after_uid, ind_key)
        except Exception as exc:
            limitations.append(f"Comparison '{ind_key}' failed: {exc}")
            logger.warning("Compare %s %s/%s failed: %s", ind_key, before_uid, after_uid, exc)
            continue

        # Per-comparison quality based on actual valid pixels from comparison
        # Use the after-scene valid_pixel_pct from the result if available
        vp_a = result.get("valid_pixel_pct_after", 95.0)

        comp_gate = gate_comparison(
            change_magnitude=result["change_magnitude"],
            change_direction=result["change_direction"],
            comparability=comparability,
        )

        comparisons_out.append({
            "indicator_type": ind_key,
            "delta_mean": result["delta_mean"],
            "delta_std": result.get("delta_std"),
            "change_magnitude": result["change_magnitude"],
            "effective_magnitude": comp_gate["effective_magnitude"],
            "change_direction": result["change_direction"],
            "pct_pixels_increased": result.get("pct_pixels_increased"),
            "pct_pixels_decreased": result.get("pct_pixels_decreased"),
            "validity": comp_gate,
            "data_is_real": result.get("data_is_real", False),
        })

    # ── Reliable changes: only those not suppressed ───────────────────────────
    reliable = [
        c for c in comparisons_out
        if c["validity"]["verdict"] != "suppressed"
        and c["effective_magnitude"] not in ("none", "suppressed")
    ]

    # Deduplicate limitations
    seen: set = set()
    unique_lims: List[str] = []
    for lim in limitations:
        if lim not in seen:
            seen.add(lim)
            unique_lims.append(lim)

    # Overall usage grade = weakest scene or comparability
    usage_grade = (
        "reference_only"
        if comparability["comparability_class"] == "not_comparable"
        else (
            "advisory"
            if comparability["comparability_class"] == "weakly_comparable"
            else "advisory"  # comparisons are advisory at best without field validation
        )
    )

    return {
        "contract_type": "comparison_intelligence_summary",
        "before_uid": before_uid,
        "after_uid": after_uid,
        "generated_at": now.isoformat(),
        "provenance": {
            "before": {
                "data_is_real": is_real_b,
                "acquisition_date": str(meta_b["acquisition_date"]) if meta_b else None,
                "data_source": meta_b.get("data_source") if meta_b else "unknown",
            },
            "after": {
                "data_is_real": is_real_a,
                "acquisition_date": str(meta_a["acquisition_date"]) if meta_a else None,
                "data_source": meta_a.get("data_source") if meta_a else "unknown",
            },
        },
        "comparability": comparability,
        "comparisons": comparisons_out,
        "reliable_changes": reliable,
        "usage_grade": usage_grade,
        "limitations": unique_lims,
        "computed_at": now.isoformat(),
    }


# ── Plain-language summary helpers ────────────────────────────────────────────

def _build_scene_summary_text(
    scene_uid: str,
    is_real: bool,
    indicators: List[Dict],
    intel_outputs: List[Dict],
    quality: Dict,
    usage_grade: str,
) -> str:
    """Generate a concise machine + human readable summary sentence."""
    data_type = "real COG acquisition" if is_real else "simulated scene"
    grade_notes = {
        "operational": "suitable for preliminary operational review",
        "advisory":    "suitable for advisory and planning use",
        "reference_only": "for reference only — not for operational decisions",
    }
    grade_note = grade_notes.get(usage_grade, usage_grade)
    conf = quality.get("confidence_class", "?")

    # Summarize intelligence outputs
    alerts = [
        o for o in intel_outputs
        if o["semantic_level"] == "alert" and o["validity"]["verdict"] != "suppressed"
    ]
    advisories = [
        o for o in intel_outputs
        if o["semantic_level"] == "advisory" and o["validity"]["verdict"] != "suppressed"
    ]

    parts = [
        f"Scene {scene_uid} ({data_type}); confidence={conf}; {grade_note}.",
    ]
    if alerts:
        alert_names = ", ".join(o["output_type"] for o in alerts)
        parts.append(f"ALERT-level signals: {alert_names}.")
    if advisories:
        adv_names = ", ".join(o["output_type"] for o in advisories)
        parts.append(f"Advisory signals: {adv_names}.")
    if not alerts and not advisories:
        parts.append("No advisory or alert-level signals detected in computed indicators.")

    valid_indicators = [i for i in indicators if i["validity"]["verdict"] != "suppressed"]
    if valid_indicators:
        ind_summary = "; ".join(
            f"{i['indicator_type']}={i['mean']:.3f}"
            for i in valid_indicators[:4]
        )
        parts.append(f"Key indicators: {ind_summary}.")

    return " ".join(parts)
