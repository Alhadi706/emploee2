"""LLM integration (minimal stub).

The GIS router expects `deepseek_real_data_analysis()`.
In this workspace snapshot, the full LLM stack is not present; this stub preserves
runtime stability and returns a deterministic, data-grounded narrative.
"""

from __future__ import annotations

from typing import Any, Dict, Optional


def deepseek_real_data_analysis(
    *,
    file_name: str,
    data_preview: str,
    stats: Optional[Dict[str, Any]] = None,
) -> str:
    stats = stats or {}
    feature_count = stats.get("feature_count") or stats.get("total_features") or "?"
    domain = stats.get("domain") or stats.get("category") or "general"

    preview = (data_preview or "").strip()
    if len(preview) > 1200:
        preview = preview[:1200] + "…"

    return (
        f"🧠 تحليل أولي (بدون نموذج خارجي)\n"
        f"- الملف: {file_name}\n"
        f"- المجال: {domain}\n"
        f"- عدد المعالم (تقريباً): {feature_count}\n\n"
        f"📌 مقتطف من البيانات/السرد التحليلي:\n{preview}\n"
    ).strip()
