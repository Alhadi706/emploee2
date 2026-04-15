"""
gis_satellite.multi_source.broker_adapters — Phase SIC-S13
============================================================
Context Broker adapter layer.

Converts a MultiSourceResult (internal format) into the
enriched Context Broker envelope that departments consume.

The broker output extends the existing broker schema with new
multi-source provenance fields — backwards-compatible (new fields
are additive, existing fields preserved).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional


def build_broker_payload(
    multi_source_dict: Dict[str, Any],
    *,
    tenant_id:         str,
    zone:              Optional[str] = None,
    department_target: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Build the enriched Context Broker payload from a MultiSourceResult dict.

    Parameters
    ----------
    multi_source_dict  : output of MultiSourceResult.to_dict()
    tenant_id          : broker tenant identifier
    zone               : optional zone label (e.g. "dense_urban")
    department_target  : optional target department slug

    Returns
    -------
    dict compatible with /api/v1/context-broker/ response schema,
    with new multi-source fields added.
    """
    env   = multi_source_dict.get("environmental", {})
    req   = multi_source_dict.get("request", {})

    # Build environmental context summary (Arabic)
    env_summary_ar = _build_env_summary_ar(env, multi_source_dict)
    env_summary_en = _build_env_summary_en(env, multi_source_dict)

    payload: Dict[str, Any] = {
        # ── Identification ─────────────────────────────────────────────────
        "tenant_id":           tenant_id,
        "zone":                zone,
        "department_target":   department_target,
        "generated_at":        multi_source_dict.get("retrieved_at"),

        # ── Multi-source provenance (NEW in S13) ───────────────────────────
        "multi_source": {
            "source_stack":          multi_source_dict.get("source_stack", []),
            "primary_source":        multi_source_dict.get("primary_source"),
            "scene_count":           multi_source_dict.get("scene_count", 0),
            "availability":          multi_source_dict.get("availability"),
            "confidence":            multi_source_dict.get("confidence"),
            "evidence_level":        multi_source_dict.get("evidence_level"),
            "temporal_class":        multi_source_dict.get("temporal_class"),
            "cloud_cover_pct":       multi_source_dict.get("cloud_cover_pct"),
            "strategy_note_ar":      multi_source_dict.get("strategy_note_ar"),
            "strategy_note_en":      multi_source_dict.get("strategy_note_en"),
        },

        # ── Environmental context (compatible with existing broker schema) ──
        "fused_environmental_context": {
            "ar": env_summary_ar,
            "en": env_summary_en,
        },

        # ── Raw indicators for department dashboards ───────────────────────
        "indicators": {
            "ndvi":            env.get("ndvi"),
            "bsi":             env.get("bsi"),
            "ndbi":            env.get("ndbi"),
            "lst_c":           env.get("lst_c"),
            "vv_db":           env.get("vv_db"),
            "vh_db":           env.get("vh_db"),
            "moisture_signal": env.get("moisture_signal"),
        },

        # ── Anomaly / fused anomaly context ────────────────────────────────
        "fused_anomaly_context": _build_anomaly_context(env, multi_source_dict),

        # ── Evidence notes ─────────────────────────────────────────────────
        "evidence_notes": {
            "ar": multi_source_dict.get("evidence_notes_ar", []),
            "en": multi_source_dict.get("evidence_notes_en", []),
        },

        # ── Limitations (explicit, not hidden) ─────────────────────────────
        "limitations":           multi_source_dict.get("limitations", []),

        # ── Source metadata for tracing ────────────────────────────────────
        "source_meta":           multi_source_dict.get("source_meta", []),

        # ── Request echo ───────────────────────────────────────────────────
        "request_echo": {
            "bbox":      req.get("bbox"),
            "year_from": req.get("year_from"),
            "year_to":   req.get("year_to"),
            "use_case":  req.get("use_case"),
        },
    }

    return payload


# ──────────────────────────────────────────────────────────────────────────────
# Summary builders
# ──────────────────────────────────────────────────────────────────────────────

def _build_env_summary_ar(env: Dict, result: Dict) -> str:
    """Build a short Arabic environmental summary sentence."""
    parts = []

    ndvi = env.get("ndvi")
    if ndvi is not None:
        if ndvi > 0.5:
            parts.append("غطاء نباتي كثيف")
        elif ndvi > 0.3:
            parts.append("غطاء نباتي متوسط")
        elif ndvi > 0.1:
            parts.append("غطاء نباتي خفيف")
        else:
            parts.append("غطاء نباتي شحيح جداً أو غائب")

    ndbi = env.get("ndbi")
    if ndbi is not None:
        if ndbi > 0.3:
            parts.append("كثافة بنائية مرتفعة")
        elif ndbi > 0.1:
            parts.append("كثافة بنائية متوسطة")
        else:
            parts.append("كثافة بنائية منخفضة")

    lst = env.get("lst_c")
    if lst is not None:
        if lst > 40:
            parts.append(f"حرارة سطحية مرتفعة جداً ({lst:.1f}°C)")
        elif lst > 32:
            parts.append(f"حرارة سطحية مرتفعة ({lst:.1f}°C)")
        elif lst > 25:
            parts.append(f"حرارة سطحية معتدلة ({lst:.1f}°C)")
        else:
            parts.append(f"حرارة سطحية منخفضة ({lst:.1f}°C)")

    moisture = env.get("moisture_signal")
    if moisture is True:
        parts.append("رطوبة أرضية مكتشفة بالرادار")
    elif moisture is False:
        parts.append("لا يوجد مؤشر رطوبة أرضية")

    if not parts:
        avail = result.get("availability", "مجهولة")
        return f"لا توجد بيانات بيئية كافية (الإتاحة: {avail})"

    conf = result.get("confidence", 0)
    level = result.get("evidence_level", "")
    return "، ".join(parts) + f" [ثقة: {conf:.0%}، مستوى الدليل: {level}]"


def _build_env_summary_en(env: Dict, result: Dict) -> str:
    """Build a short English environmental summary sentence."""
    parts = []

    ndvi = env.get("ndvi")
    if ndvi is not None:
        if ndvi > 0.5:   parts.append("dense vegetation")
        elif ndvi > 0.3: parts.append("moderate vegetation")
        elif ndvi > 0.1: parts.append("sparse vegetation")
        else:            parts.append("very sparse/no vegetation (NDVI<0.1)")

    ndbi = env.get("ndbi")
    if ndbi is not None:
        if ndbi > 0.3:   parts.append("high building density")
        elif ndbi > 0.1: parts.append("moderate building density")
        else:            parts.append("low building density")

    lst = env.get("lst_c")
    if lst is not None:
        parts.append(f"LST {lst:.1f}°C")

    moisture = env.get("moisture_signal")
    if moisture is True:  parts.append("SAR soil moisture detected")
    elif moisture is False: parts.append("no SAR soil moisture signal")

    if not parts:
        return f"Insufficient environmental data (availability: {result.get('availability', 'unknown')})"

    conf = result.get("confidence", 0)
    level = result.get("evidence_level", "")
    return ", ".join(parts) + f" [confidence: {conf:.0%}, evidence: {level}]"


def _build_anomaly_context(env: Dict, result: Dict) -> Dict[str, Any]:
    """Build a structured anomaly context dict for department dashboards."""
    anomalies = []

    ndvi = env.get("ndvi")
    if ndvi is not None and ndvi < 0.15:
        anomalies.append({
            "type":    "vegetation_loss",
            "signal":  "NDVI < 0.15",
            "value":   ndvi,
            "ar":      "انهيار شبه كامل للغطاء النباتي",
            "en":      "Near-complete vegetation loss",
            "severity": "high",
        })

    lst = env.get("lst_c")
    if lst is not None and lst > 40:
        anomalies.append({
            "type":    "heat_anomaly",
            "signal":  "LST > 40°C",
            "value":   lst,
            "ar":      "شذوذ حراري مرتفع — جزيرة حرارية محتملة",
            "en":      "Heat anomaly — potential urban heat island",
            "severity": "medium",
        })

    moisture = env.get("moisture_signal")
    vv = env.get("vv_db")
    if moisture is True and vv is not None and vv > 5:
        anomalies.append({
            "type":    "moisture_anomaly",
            "signal":  f"VV_dB={vv:.1f} > 5",
            "value":   vv,
            "ar":      "مستوى رطوبة أرضية غير عادي — رصد بالرادار",
            "en":      "Unusual soil moisture — SAR detection",
            "severity": "medium",
        })

    return {
        "anomalies":     anomalies,
        "anomaly_count": len(anomalies),
        "any_anomaly":   len(anomalies) > 0,
    }
