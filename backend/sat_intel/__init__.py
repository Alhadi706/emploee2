"""
sat_intel — Satellite Intelligence Package
==========================================
Modular satellite intelligence engine.

Module map (S4):
  config          — domain constants (BAND_REQUIREMENTS, INTELLIGENCE_RULES, WORKFLOW_DEFINITIONS)
  raster_access   — PostGIS band loading, scene resolution
  indicator_math  — pure spectral index formulas (no DB)
  interpretation  — deterministic value → label classification
  repositories    — SQL read/write for satellite_intelligence tables
  services        — IndicatorService, ComparisonService, IntelligenceService
  orchestrator    — run_workflow(), list_workflows()

Module map (S5 additions):
  quality         — scene and comparison confidence assessment
  validity        — operational gates (suppress/downgrade weak outputs)
  semantics       — formal definitions for indicators and intel output types
  contracts       — consumer-facing integration contracts (summaries)

Backward compatibility:
  satellite_indicator_service.SatelliteIndicatorService is preserved as a thin shim.
"""

from sat_intel.services import ComparisonService, IndicatorService, IntelligenceService
from sat_intel.orchestrator import list_workflows, run_workflow
from sat_intel.contracts import build_scene_summary, build_comparison_summary

__all__ = [
    "IndicatorService",
    "ComparisonService",
    "IntelligenceService",
    "list_workflows",
    "run_workflow",
    "build_scene_summary",
    "build_comparison_summary",
]
