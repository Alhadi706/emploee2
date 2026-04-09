"""
sat_intel.orchestrator
======================
Operational workflow orchestration.

An "orchestration run" bundles:
  1. what indicators to compute for a scene
  2. (optionally) a comparison against a second scene
  3. what intelligence outputs to derive
  4. a summary of all results

Workflows are declaratively defined in config.WORKFLOW_DEFINITIONS.
The engine here executes them without knowing domain specifics.

This is NOT an async task queue. It is a synchronous, transactional runner
suitable for direct API calls. Heavy multi-scene batch jobs should delegate
to Celery / Dramatiq if added later.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sat_intel import config
from sat_intel.services import ComparisonService, IndicatorService, IntelligenceService

logger = logging.getLogger(__name__)

_indicators = IndicatorService()
_comparisons = ComparisonService()
_intelligence = IntelligenceService()


def list_workflows() -> List[Dict]:
    """Return catalog of all workflow definitions (pure config, no DB)."""
    return [
        {
            "workflow_key": key,
            "description": defn["description"],
            "indicators": defn["indicators"],
            "intel_outputs": defn["intel_outputs"],
            "needs_compare": defn["needs_compare"],
        }
        for key, defn in config.WORKFLOW_DEFINITIONS.items()
    ]


def run_workflow(
    workflow_key: str,
    scene_uid: str,
    compare_scene_uid: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Execute a canonical workflow for a scene.

    Returns a summary dict with:
      - workflow metadata
      - computed indicator results (successful only)
      - skipped indicators (missing bands)
      - intelligence outputs derived
      - comparison results (if workflow needs_compare and compare_scene_uid given)
      - overall status
    """
    defn = config.WORKFLOW_DEFINITIONS.get(workflow_key)
    if defn is None:
        raise ValueError(
            f"Unknown workflow '{workflow_key}'. "
            f"Valid: {sorted(config.WORKFLOW_DEFINITIONS)}"
        )

    started = datetime.now(timezone.utc)
    summary: Dict[str, Any] = {
        "workflow_key": workflow_key,
        "scene_uid": scene_uid,
        "compare_scene_uid": compare_scene_uid,
        "started_at": started.isoformat(),
        "indicators_computed": [],
        "indicators_skipped": [],
        "comparisons": [],
        "intelligence_outputs": [],
        "errors": [],
        "status": "running",
    }

    # ── Step 1: Compute indicators ─────────────────────────────────────────────
    for ind in defn["indicators"]:
        try:
            result = _indicators.compute(scene_uid, ind)
            summary["indicators_computed"].append({
                "indicator_type": ind,
                "mean": result["mean"],
                "interpretation": result.get("interpretation", {}),
                "result_id": result["result_id"],
                "data_is_real": result["data_is_real"],
                "quality": {
                    "confidence_class": result.get("quality", {}).get("confidence_class", "unknown"),
                    "operational_grade": result.get("quality", {}).get("operational_grade", "unknown"),
                },
                "validity_verdict": result.get("validity", {}).get("verdict", "unknown"),
            })
        except ValueError as exc:
            # Missing bands or scene not found
            summary["indicators_skipped"].append({"indicator_type": ind, "reason": str(exc)})
            logger.debug("Skipped indicator %s/%s: %s", workflow_key, ind, exc)
        except Exception as exc:
            summary["errors"].append({"step": f"compute_{ind}", "error": str(exc)})
            logger.warning("Error computing %s for %s: %s", ind, scene_uid, exc)

    # ── Step 2: Scene comparison ───────────────────────────────────────────────
    if defn["needs_compare"] and compare_scene_uid:
        for ind in defn["indicators"]:
            # Only compare indicators that were successfully computed
            computed_keys = {r["indicator_type"] for r in summary["indicators_computed"]}
            if ind not in computed_keys:
                continue
            try:
                comp = _comparisons.compare(compare_scene_uid, scene_uid, ind)
                summary["comparisons"].append({
                    "indicator_type": ind,
                    "delta_mean": comp["delta_mean"],
                    "change_magnitude": comp["change_magnitude"],
                    "effective_magnitude": comp.get("effective_magnitude", comp["change_magnitude"]),
                    "change_direction": comp["change_direction"],
                    "comparison_id": comp["comparison_id"],
                    "comparability_class": comp.get("comparability", {}).get("comparability_class", "unknown"),
                    "validity_verdict": comp.get("comparison_validity", {}).get("verdict", "unknown"),
                })
            except Exception as exc:
                summary["errors"].append({"step": f"compare_{ind}", "error": str(exc)})

    # ── Step 3: Derive intelligence outputs ────────────────────────────────────
    # Only attempt if at least one relevant indicator was computed
    computed_keys = {r["indicator_type"] for r in summary["indicators_computed"]}
    for out_type in defn["intel_outputs"]:
        rule = config.INTELLIGENCE_RULES.get(out_type, {})
        needed = set(rule.get("sources", []))
        if not needed.intersection(computed_keys):
            summary["indicators_skipped"].append({
                "indicator_type": out_type,
                "reason": f"No source indicators available for '{out_type}'",
            })
            continue
        try:
            out = _intelligence.derive(scene_uid, out_type)
            summary["intelligence_outputs"].append({
                "output_type": out_type,
                "classification": out["classification"],
                "effective_classification": out.get("effective_classification", out["classification"]),
                "semantic_level": out.get("semantic_level", "informational"),
                "combined_signal": out["combined_signal"],
                "output_id": out["output_id"],
                "data_is_real": out["data_is_real"],
                "validity_verdict": out.get("validity", {}).get("verdict", "unknown"),
            })
        except Exception as exc:
            summary["errors"].append({"step": f"intelligence_{out_type}", "error": str(exc)})

    # ── Finalize ───────────────────────────────────────────────────────────────
    summary["status"] = "error" if summary["errors"] else "success"
    summary["finished_at"] = datetime.now(timezone.utc).isoformat()
    summary["indicators_computed_count"] = len(summary["indicators_computed"])
    summary["indicators_skipped_count"]  = len(summary["indicators_skipped"])

    logger.info(
        "Workflow '%s' for scene '%s': %d computed, %d skipped, %d intel outputs, status=%s",
        workflow_key,
        scene_uid,
        summary["indicators_computed_count"],
        summary["indicators_skipped_count"],
        len(summary["intelligence_outputs"]),
        summary["status"],
    )
    return summary
