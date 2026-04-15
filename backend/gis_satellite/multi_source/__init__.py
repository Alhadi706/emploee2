"""
gis_satellite.multi_source — Phase SIC-S13
==========================================
Multi-source free satellite integration stack for the Satellite Intelligence Center.

Architecture:
  source_connectors/  — per-source adapters (Sentinel-1/2, Landsat, NISAR scaffold)
  normalization/      — unified internal scene record format
  fusion/             — multi-source evidence fusion
  source_selection/   — strategy engine: which source(s) for which request
  broker_adapters/    — upgrade Context Broker outputs with multi-source provenance

Entry point for external callers:

  from gis_satellite.multi_source import MultiSourceEngine
  engine = MultiSourceEngine()
  result = engine.retrieve(request)
"""
from gis_satellite.multi_source.engine import MultiSourceEngine

__all__ = ["MultiSourceEngine"]
