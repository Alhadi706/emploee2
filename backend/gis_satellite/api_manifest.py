"""
gis_satellite.api_manifest
===========================
Satellite API surface classification registry.

PURPOSE
-------
Reduce conceptual confusion about the satellite API surface by explicitly
classifying every endpoint into one of four tiers:

  canonical  — recommended for new consumers; stable contract guarantee
  stable     — maintained and functional; not the primary integration path
  legacy     — compatibility only; receives no new features; may be deprecated
  internal   — technical/administration endpoints; not for consumer systems

This manifest is machine-readable (used by summary_api) and human-readable.

CLASSIFICATION RATIONALE
------------------------
canonical:
  - /satellite/summary/* → full contracts with confidence + validity (S5)
  - /satellite/ops/*     → workflow execution engine (S4)

stable:
  - /satellite/intelligence/* → S3 generic indicators and comparisons (direct compute)
  - /satellite/domain/*       → S2 scene management and domain ingestion

legacy:
  - /satellite/ndvi/*    → S1 NDVI-only endpoints (pre-generalization)
  - /satellite/ingest/*  → S1 ingestion pipeline (infrastructure concern)

internal:
  - /satellite/status    → system health check (not a data endpoint)
  - /satellite/scenes    → raw scene listing (S1.5, low-level)
"""
from __future__ import annotations

from typing import Any, Dict, List

# ── Classification registry ────────────────────────────────────────────────────

API_MANIFEST: Dict[str, Dict[str, Any]] = {

    # ── Canonical (S5): Consumer contracts with full confidence/validity ────────
    "/api/v1/satellite/summary/scene/{scene_uid}": {
        "tier": "canonical",
        "phase": "S5",
        "method": "GET",
        "description": "Full scene intelligence contract with quality, validity, semantics, and limitations",
        "recommended_for": ["all_consumers"],
        "use_instead_of": ["/satellite/ops/run", "/satellite/intelligence/indicators/compute"],
        "contract_guarantee": "Includes confidence_class, operational_grade, usage_grade, limitations",
    },
    "/api/v1/satellite/summary/compare": {
        "tier": "canonical",
        "phase": "S5",
        "method": "POST",
        "description": "Comparison intelligence contract with comparability assessment and valid-change filtering",
        "recommended_for": ["change_detection_consumers", "environmental_monitoring", "infrastructure_monitoring"],
        "use_instead_of": ["/satellite/intelligence/scenes/compare"],
        "contract_guarantee": "Returns reliable_changes (gated) separately from raw comparisons",
    },
    "/api/v1/satellite/summary/indicator-semantics": {
        "tier": "canonical",
        "phase": "S5",
        "method": "GET",
        "description": "Formal semantic definitions for all spectral indicators",
        "recommended_for": ["integration_developers", "reporting_systems"],
    },
    "/api/v1/satellite/summary/output-semantics": {
        "tier": "canonical",
        "phase": "S5",
        "method": "GET",
        "description": "Formal use guidance and anti-confusion notes for all intelligence output types",
        "recommended_for": ["integration_developers", "decision_support_systems"],
    },
    "/api/v1/satellite/summary/api-manifest": {
        "tier": "canonical",
        "phase": "S5",
        "method": "GET",
        "description": "This manifest — API surface classification and routing guide",
        "recommended_for": ["integration_developers"],
    },

    # ── Canonical (S4): Workflow orchestration ──────────────────────────────────
    "/api/v1/satellite/ops/workflows": {
        "tier": "canonical",
        "phase": "S4",
        "method": "GET",
        "description": "List canonical operational workflows",
        "recommended_for": ["workflow_orchestration_consumers"],
        "note": "Use /satellite/summary/scene for full contract; use this for workflow catalogue only",
    },
    "/api/v1/satellite/ops/run": {
        "tier": "canonical",
        "phase": "S4",
        "method": "POST",
        "description": "Execute an operational workflow; returns indicators + intelligence outputs",
        "recommended_for": ["workflow_orchestration_consumers"],
        "note": "Does not include quality/validity fields — use /satellite/summary/scene for full contract",
    },

    # ── Stable (S3): Generic indicators, comparisons, intelligence outputs ──────
    "/api/v1/satellite/intelligence/indicators/catalog": {
        "tier": "stable",
        "phase": "S3",
        "method": "GET",
        "description": "Indicator catalog with band requirements and metadata",
    },
    "/api/v1/satellite/intelligence/indicators/compute": {
        "tier": "stable",
        "phase": "S3",
        "method": "POST",
        "description": "Compute a single indicator for a scene",
        "note": "Does not include quality/validity fields",
    },
    "/api/v1/satellite/intelligence/indicators/compute-all": {
        "tier": "stable",
        "phase": "S3",
        "method": "POST",
        "description": "Compute all available indicators for a scene",
    },
    "/api/v1/satellite/intelligence/indicators/results": {
        "tier": "stable",
        "phase": "S3",
        "method": "GET",
        "description": "Paginated list of persisted indicator results",
    },
    "/api/v1/satellite/intelligence/scenes/compare": {
        "tier": "stable",
        "phase": "S3",
        "method": "POST",
        "description": "Direct scene comparison on a single indicator",
        "note": "No comparability assessment; use /satellite/summary/compare for full contract",
    },
    "/api/v1/satellite/intelligence/scenes/comparisons": {
        "tier": "stable",
        "phase": "S3",
        "method": "GET",
        "description": "List persisted scene comparisons",
    },
    "/api/v1/satellite/intelligence/intelligence/derive": {
        "tier": "stable",
        "phase": "S3",
        "method": "POST",
        "description": "Derive a single intelligence output",
    },
    "/api/v1/satellite/intelligence/intelligence/outputs": {
        "tier": "stable",
        "phase": "S3",
        "method": "GET",
        "description": "List persisted intelligence outputs",
    },
    "/api/v1/satellite/intelligence/intelligence/status": {
        "tier": "stable",
        "phase": "S3",
        "method": "GET",
        "description": "S3 phase health check",
    },

    # ── Stable (S2): Domain scene management ─────────────────────────────────
    "/api/v1/satellite/domain/scenes": {
        "tier": "stable",
        "phase": "S2",
        "method": "GET",
        "description": "List scenes registered in satellite_intelligence schema",
    },
    "/api/v1/satellite/domain/scenes/{scene_uid}": {
        "tier": "stable",
        "phase": "S2",
        "method": "GET",
        "description": "Single scene detail",
    },
    "/api/v1/satellite/domain/ingest": {
        "tier": "stable",
        "phase": "S2",
        "method": "POST",
        "description": "Trigger scene ingestion into satellite_intelligence schema",
    },
    "/api/v1/satellite/domain/status": {
        "tier": "stable",
        "phase": "S2",
        "method": "GET",
        "description": "S2 domain phase health check",
    },

    # ── Legacy (S1): Pre-generalization NDVI-only endpoints ────────────────────
    "/api/v1/satellite/ndvi/compute": {
        "tier": "legacy",
        "phase": "S1",
        "method": "POST",
        "description": "Compute NDVI for a scene (S1 legacy)",
        "deprecation_note": "Use /satellite/intelligence/indicators/compute with indicator_type=ndvi",
    },
    "/api/v1/satellite/ndvi/compute-all": {
        "tier": "legacy",
        "phase": "S1",
        "method": "GET",
        "description": "Compute NDVI for all scenes (S1 legacy)",
        "deprecation_note": "No direct replacement; use per-scene workflow execution",
    },
    "/api/v1/satellite/ndvi/results": {
        "tier": "legacy",
        "phase": "S1",
        "method": "GET",
        "description": "List NDVI results (S1 legacy table)",
    },

    # ── Internal (S1/S1.5): Infrastructure and raw listing ─────────────────────
    "/api/v1/satellite/ingest/real-scene": {
        "tier": "internal",
        "phase": "S1",
        "method": "POST",
        "description": "Ingest a real Sentinel-2 COG scene from AWS Earth Search",
        "note": "Infrastructure operation; not for downstream consumers",
    },
    "/api/v1/satellite/ingest/search": {
        "tier": "internal",
        "phase": "S1",
        "method": "GET",
        "description": "Search Copernicus STAC for available scenes",
    },
    "/api/v1/satellite/status": {
        "tier": "internal",
        "phase": "S1",
        "method": "GET",
        "description": "S1 system health check",
    },
    "/api/v1/satellite/scenes": {
        "tier": "internal",
        "phase": "S1.5",
        "method": "GET",
        "description": "Raw satellite_data.sentinel2_scenes listing",
    },
}


def get_manifest_summary() -> Dict[str, Any]:
    """Return manifest grouped by tier with counts."""
    tiers: Dict[str, List[Dict]] = {
        "canonical": [],
        "stable": [],
        "legacy": [],
        "internal": [],
    }
    for path, info in API_MANIFEST.items():
        tier = info.get("tier", "internal")
        entry = {"path": path, **info}
        tiers.setdefault(tier, []).append(entry)

    return {
        "total_endpoints": len(API_MANIFEST),
        "by_tier": {
            tier: {"count": len(items), "endpoints": items}
            for tier, items in tiers.items()
        },
    }
