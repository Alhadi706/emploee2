"""
broker_merge.py
===============
Spatiotemporal Context Broker — Brain ↔ Broker Merge Layer (Phase S9.1)

Receives a BrokerResult and merges it into the brain's tool_data dict
so the response_synthesizer can produce Arabic-language answers that
cite source_type, temporal match, confidence, and structured limitations.

Usage (called from brain_gateway_internal.py after broker enrichment):

    from ai_orchestrator.broker_merge import build_broker_context_block

    broker_ctx = build_broker_context_block(broker_result, trigger)
    if broker_ctx:
        tool_data.setdefault("data", {})["broker_context"] = broker_ctx
        tool_data["grounded"] = True
"""

import logging
from typing import Any, Dict, List, Optional

from .broker_integration import BrokerResult
from .broker_trigger import BrokerTrigger

logger = logging.getLogger(__name__)

# ─── Metric-level helpers ─────────────────────────────────────────────────────

def _render_metric(m: Dict[str, Any]) -> Dict[str, Any]:
    """
    Flatten a single metric dict from the broker, keeping source_type visible.
    Returns a clean dict for the synthesizer.
    """
    return {
        "label":       m.get("label") or m.get("name", "—"),
        "value":       m.get("value"),
        "unit":        m.get("unit", ""),
        "source_type": m.get("source_type", "unavailable"),
        "note":        m.get("note", ""),
    }


def _source_type_ar(source_type: str) -> str:
    return {
        "observed":    "مُقاس",
        "estimated":   "مُقدَّر",
        "interpreted": "مُفسَّر",
        "inferred":    "مُستنتَج",
        "recommended": "موصى به",
        "unavailable": "غير متوفر",
    }.get(source_type, source_type)


def _confidence_ar(confidence: str) -> str:
    return {
        "high":   "عالية",
        "medium": "متوسطة",
        "low":    "منخفضة",
        "none":   "غير محددة",
    }.get(confidence, confidence)


# ─── Group rendering ──────────────────────────────────────────────────────────

def _render_group(group_id: str, group_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Render a full context group into a structured block with
    labeled metrics, source types, and any nested sub-dicts.
    """
    metrics = []
    for key, val in group_data.items():
        if key in ("group_label", "group_label_ar", "source_type", "note"):
            continue
        if isinstance(val, dict):
            if "value" in val or "source_type" in val:
                entry = dict(val)
                entry.setdefault("name", key)
                entry.setdefault("label", key)
                metrics.append(_render_metric(entry))
            elif "metrics" in val:
                for m in val["metrics"]:
                    metrics.append(_render_metric(m))
        elif isinstance(val, (int, float, str)):
            metrics.append({
                "label":       key,
                "value":       val,
                "unit":        "",
                "source_type": group_data.get("source_type", "estimated"),
                "note":        "",
            })

    return {
        "group_id":       group_id,
        "group_label":    group_data.get("group_label", group_id),
        "group_label_ar": group_data.get("group_label_ar", group_id),
        "metrics":        metrics,
        "group_note":     group_data.get("note", ""),
    }


# ─── Recommendations rendering ────────────────────────────────────────────────

def _render_recommendations(recs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    out = []
    for r in recs:
        rendered = {
            "text":        r.get("text") or r.get("recommendation", ""),
            "priority":    r.get("priority", "medium"),
            "source_type": r.get("source_type", "recommended"),
            "domain":      r.get("domain", "general"),
        }
        if rendered["text"]:
            out.append(rendered)
    return out


# ─── Main merge function ──────────────────────────────────────────────────────

def build_broker_context_block(
    broker_result: BrokerResult,
    trigger: BrokerTrigger,
) -> Optional[Dict[str, Any]]:
    """
    Build a structured broker_context block from a BrokerResult.
    Returns None if the result has no useful content.

    The returned dict is injected into tool_data["data"]["broker_context"].
    The response_synthesizer recognises this key and includes it in the
    Arabic summary structure.
    """
    if not broker_result.success or not broker_result.has_content:
        logger.warning(
            f"⚠️ [BROKER_MERGE] skipping — success={broker_result.success} "
            f"has_content={broker_result.has_content} error={broker_result.error}"
        )
        return None

    # Render groups
    rendered_groups: List[Dict[str, Any]] = []
    for gid, gdata in broker_result.context_groups.items():
        if isinstance(gdata, dict):
            rendered_groups.append(_render_group(gid, gdata))

    # Render recommendations
    recs = _render_recommendations(broker_result.recommendations)

    # Temporal quality label
    temporal_quality_ar = broker_result.temporal_quality_ar()

    # Confidence label
    confidence_ar = _confidence_ar(broker_result.confidence)

    block = {
        # ── Scene & temporal ──
        "scene_uid":          broker_result.scene_uid,
        "scene_date":         broker_result.scene_date,
        "data_is_real":       broker_result.data_is_real,
        "temporal_match":     broker_result.temporal_match,
        "temporal_match_ar":  broker_result.temporal_match_ar,
        "temporal_gap_days":  broker_result.temporal_gap_days,
        "temporal_quality_ar": temporal_quality_ar,

        # ── Geometry ──
        "geometry_summary":   broker_result.geometry_summary,

        # ── Content ──
        "context_groups":     rendered_groups,
        "inferred_needs":     broker_result.inferred_needs,
        "recommendations":    recs,

        # ── Quality ──
        "confidence":         broker_result.confidence,
        "confidence_ar":      confidence_ar,
        "data_type":          broker_result.data_type,
        "limitations":        broker_result.limitations,

        # ── Provenance ──
        "domain":             trigger.domain,
        "trigger_reason":     trigger.reason,
        "trigger_category":   trigger.category.value,
        "latency_ms":         broker_result.latency_ms,
        "request_type":       broker_result.request_type,
    }

    logger.info(
        f"✅ [BROKER_MERGE] block built — "
        f"domain={trigger.domain} groups={[g['group_id'] for g in rendered_groups]} "
        f"recs={len(recs)} confidence={broker_result.confidence}"
    )
    return block


def inject_broker_into_tool_data(
    tool_data: Dict[str, Any],
    broker_result: BrokerResult,
    trigger: BrokerTrigger,
) -> Dict[str, Any]:
    """
    High-level merge: build broker block and inject it into tool_data.
    Sets grounded=True so the synthesizer doesn't route to no_data path.
    Returns the (possibly modified) tool_data.
    """
    block = build_broker_context_block(broker_result, trigger)
    if not block:
        return tool_data

    tool_data.setdefault("data", {}).setdefault("broker_context", block)

    # Only promote grounded if we have real satellite data
    if broker_result.data_is_real:
        tool_data["grounded"] = True

    return tool_data
