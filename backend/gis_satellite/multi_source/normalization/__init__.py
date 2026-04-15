"""
gis_satellite.multi_source.normalization.schema
================================================
Unified internal satellite record.

Every source connector returns a NormalizedScene object.
No downstream code should ever touch source-specific raw fields.

Fields:
  source_id        — unique internal ID (source:uid)
  source_name      — 'sentinel-2' | 'sentinel-1' | 'landsat' | 'nisar'
  sensor_type      — 'optical' | 'radar' | 'sar'
  acquisition_date — datetime (UTC)
  bbox             — [minLon, minLat, maxLon, maxLat]
  spatial_res_m    — nominal spatial resolution in meters
  temporal_class   — 'historical'(pre-2015) | 'archive'(2015-2022) | 'current'(>2022)
  cloud_cover_pct  — float | None (radar = None)
  coverage_pct     — estimated AOI coverage 0-100
  availability     — 'real' | 'modelled' | 'unavailable'
  confidence       — 0.0-1.0 float
  indicators       — dict of available indicator estimates (ndvi, backscatter, etc.)
  limitations      — list of human-readable limitation strings
  raw_meta         — source-specific passthrough (not for downstream use)
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass
class NormalizedScene:
    source_id:        str
    source_name:      str                   # 'sentinel-2' | 'sentinel-1' | 'landsat' | 'nisar'
    sensor_type:      str                   # 'optical' | 'sar'
    acquisition_date: datetime
    bbox:             List[float]           # [minLon, minLat, maxLon, maxLat]
    spatial_res_m:    int                   # metres
    temporal_class:   str                   # 'historical' | 'archive' | 'current'
    cloud_cover_pct:  Optional[float]       # None for radar
    coverage_pct:     float                 # 0-100, how much of AOI is covered
    availability:     str                   # 'real' | 'modelled' | 'unavailable'
    confidence:       float                 # 0.0-1.0
    indicators:       Dict[str, Any]        # ndvi, lst, backscatter, coherence, etc.
    limitations:      List[str]             # human-readable caveats
    raw_meta:         Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "source_id":        self.source_id,
            "source_name":      self.source_name,
            "sensor_type":      self.sensor_type,
            "acquisition_date": self.acquisition_date.isoformat(),
            "bbox":             self.bbox,
            "spatial_res_m":    self.spatial_res_m,
            "temporal_class":   self.temporal_class,
            "cloud_cover_pct":  self.cloud_cover_pct,
            "coverage_pct":     self.coverage_pct,
            "availability":     self.availability,
            "confidence":       round(self.confidence, 3),
            "indicators":       self.indicators,
            "limitations":      self.limitations,
        }

    @property
    def is_real(self) -> bool:
        return self.availability == "real"

    @property
    def is_radar(self) -> bool:
        return self.sensor_type == "sar"

    @property
    def has_optical(self) -> bool:
        return self.sensor_type == "optical"
