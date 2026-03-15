"""Sovereign Brain adapter.

This project historically routed questions through `response_orchestrator.generate_smart_answer`.
Audit requirement: GIS Chat must call `answer_question()` and include KMZ/KML metadata context.

This module provides a stable entrypoint without changing orchestrator behavior.
"""

from __future__ import annotations

from typing import Any, Dict, Optional


def answer_question(
    *,
    question: str,
    user_id: str,
    employee_type: str = "generic",
    context: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    from main_helpers import USER_DATA_CONTEXT, USER_DATASETS, DEBUG_LAST_UPLOAD
    from response_orchestrator import generate_smart_answer

    full_context: Dict[str, Any] = dict(context or {})

    upload_summary = USER_DATA_CONTEXT.get(str(user_id))
    if upload_summary:
        full_context.setdefault("upload_summary", upload_summary)
        full_context.setdefault("has_recent_data", True)

    # Add structured latest dataset metadata (including KMZ/KML metadata) if available.
    latest_dataset = None
    history = USER_DATASETS.get(str(user_id)) or []
    if history:
        ds = history[-1] or {}
        md = (ds.get("metadata") or {})
        latest_dataset = {
            "dataset_id": ds.get("dataset_id"),
            "filename": ds.get("filename"),
            "count": ds.get("count"),
            "project_category": ds.get("project_category"),
            "tags": ds.get("tags"),
            "kml_metadata": md.get("kml_metadata"),
            "kmz_metadata": (md.get("kml_metadata") or {}).get("kmz"),
            "geojson_metrics": md.get("geojson_metrics"),
            "file_path": ds.get("file_path"),
        }

    if latest_dataset:
        full_context.setdefault("latest_dataset", latest_dataset)

    last_upload = DEBUG_LAST_UPLOAD.get(str(user_id))
    if last_upload:
        full_context.setdefault("last_upload", last_upload)

    return generate_smart_answer(
        question=question,
        user_id=str(user_id),
        brain_decision={},
        registry_status={},
        spatial_result=None,
        decision_result=None,
        context=full_context,
    )
