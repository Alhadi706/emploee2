"""
satellite_indicator_service — Phase S3/S4 compatibility shim
=============================================================
IMPORTANT: This file is now a thin forwarding shim.
All logic has been moved to the sat_intel package:

  sat_intel.services         — IndicatorService, ComparisonService, IntelligenceService
  sat_intel.indicator_math   — pure spectral formulas
  sat_intel.raster_access    — PostGIS band loading
  sat_intel.interpretation   — deterministic classification
  sat_intel.repositories     — DB read/write
  sat_intel.config           — BAND_REQUIREMENTS, INTELLIGENCE_RULES, WORKFLOW_DEFINITIONS

This shim exists so that any existing import of SatelliteIndicatorService
or module-level constants continues to work without changes.
Do NOT add new logic here. Add it to the appropriate sat_intel module.
"""
from __future__ import annotations
from typing import Any, Dict, List, Optional

# Re-export all config symbols so callers that imported them directly still work
from sat_intel.config import (
    BAND_REQUIREMENTS,
    DEFAULT_SCALE_FACTOR,
    INTELLIGENCE_RULES,
    MAGNITUDE_THRESHOLDS,
    SINGLE_SCENE_INDICATORS,
    WORKFLOW_DEFINITIONS,
)

from sat_intel.services import ComparisonService, IndicatorService, IntelligenceService
from sat_intel.interpretation import (
    change_magnitude_label as _change_magnitude_label,
    intelligence_classification as _intel_classification,
)


class SatelliteIndicatorService:
    """
    Backward-compatible facade over the modular sat_intel services.
    Preserves the exact same public API as Phase S3.
    """

    def __init__(self) -> None:
        self._ind = IndicatorService()
        self._cmp = ComparisonService()
        self._int = IntelligenceService()

    def list_supported_indicators(self) -> List[Dict]:
        return self._ind.list_catalog()

    def compute_indicator(self, scene_uid: str, indicator_type: str) -> Dict[str, Any]:
        return self._ind.compute(scene_uid, indicator_type)

    def compute_all_indicators(self, scene_uid: str) -> List[Dict]:
        return self._ind.compute_available(scene_uid)

    def list_results(
        self,
        scene_uid: Optional[str] = None,
        indicator_type: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict]:
        return self._ind.list_results(scene_uid=scene_uid, indicator_type=indicator_type, limit=limit)

    def compare_scenes(
        self, before_uid: str, after_uid: str, indicator_type: str
    ) -> Dict[str, Any]:
        return self._cmp.compare(before_uid, after_uid, indicator_type)

    def list_comparisons(
        self, indicator_type: Optional[str] = None, limit: int = 50
    ) -> List[Dict]:
        return self._cmp.list_comparisons(indicator_type=indicator_type, limit=limit)

    def derive_intelligence_output(
        self, scene_uid: str, output_type: str
    ) -> Dict[str, Any]:
        return self._int.derive(scene_uid, output_type)

    def list_intelligence_outputs(
        self, output_type: Optional[str] = None, limit: int = 50
    ) -> List[Dict]:
        return self._int.list_outputs(output_type=output_type, limit=limit)
