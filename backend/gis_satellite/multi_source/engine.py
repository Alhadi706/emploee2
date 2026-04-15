"""
gis_satellite.multi_source.engine — Phase SIC-S13
===================================================
MultiSourceEngine — central orchestrator for the multi-source satellite stack.

Usage:
    from gis_satellite.multi_source import MultiSourceEngine

    engine = MultiSourceEngine()
    result = await engine.retrieve(
        bbox       = [13.1, 32.5, 13.4, 32.7],
        year_from  = 2020,
        year_to    = 2024,
        use_case   = "area",
    )

Contract:
    retrieve() always returns a MultiSourceResult (never raises).
    All source failures are caught and documented in limitations[].
    The caller (API layer / context broker) never needs to know which
    source succeeded or failed — it only sees the fused truth.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import asdict
from datetime import datetime
from typing import Any, Dict, List, Optional

from gis_satellite.multi_source.normalization import NormalizedScene
from gis_satellite.multi_source.source_connectors import (
    LandsatConnector,
    NisarConnector,
    Sentinel1Connector,
    Sentinel2Connector,
)
from gis_satellite.multi_source.source_selection import UseCase, select_sources
from gis_satellite.multi_source.fusion import FusedResult, fuse_scenes

log = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────────────────
# Result type
# ──────────────────────────────────────────────────────────────────────────────

class MultiSourceResult:
    """
    Full output of MultiSourceEngine.retrieve().

    Attributes are intentionally flat for easy serialisation to JSON/broker.
    """

    def __init__(
        self,
        *,
        request_bbox:    List[float],
        year_from:       Optional[int],
        year_to:         Optional[int],
        use_case:        str,
        fused:           FusedResult,
        strategy_note_ar: str,
        strategy_note_en: str,
        retrieved_at:    str,
    ):
        self.request_bbox     = request_bbox
        self.year_from        = year_from
        self.year_to          = year_to
        self.use_case         = use_case
        self.fused            = fused
        self.strategy_note_ar = strategy_note_ar
        self.strategy_note_en = strategy_note_en
        self.retrieved_at     = retrieved_at

    def to_dict(self) -> Dict[str, Any]:
        env = self.fused.environmental
        return {
            "request": {
                "bbox":      self.request_bbox,
                "year_from": self.year_from,
                "year_to":   self.year_to,
                "use_case":  self.use_case,
            },
            "retrieved_at":        self.retrieved_at,
            # Source provenance
            "source_stack":        self.fused.source_stack,
            "primary_source":      self.fused.primary_source,
            "scene_count":         self.fused.scene_count,
            "availability":        self.fused.availability_summary,
            # Quality
            "confidence":          self.fused.fused_confidence,
            "evidence_level":      self.fused.evidence_level,
            "temporal_class":      self.fused.temporal_class,
            "cloud_cover_pct":     self.fused.cloud_cover_pct,
            # Environmental indicators
            "environmental": {
                "ndvi":            env.ndvi,
                "bsi":             env.bsi,
                "ndbi":            env.ndbi,
                "lst_c":           env.lst_c,
                "vv_db":           env.vv_db,
                "vh_db":           env.vh_db,
                "moisture_signal": env.moisture_signal,
                "building_density": env.building_density,
                "urban_expansion": env.urban_expansion,
            },
            # Explanation
            "strategy_note_ar":    self.strategy_note_ar,
            "strategy_note_en":    self.strategy_note_en,
            "evidence_notes_ar":   self.fused.evidence_notes_ar,
            "evidence_notes_en":   self.fused.evidence_notes_en,
            "limitations":         self.fused.limitations,
            "source_meta":         self.fused.source_meta,
        }


# ──────────────────────────────────────────────────────────────────────────────
# Engine
# ──────────────────────────────────────────────────────────────────────────────

class MultiSourceEngine:
    """
    Orchestrates multi-source satellite retrieval.

    Lifecycle:
      1. select_sources()  → SourceSelectionPlan (which connectors to run)
      2. retrieve from each connector (async, concurrent)
      3. fuse_scenes()     → FusedResult
      4. wrap in MultiSourceResult
    """

    def __init__(self) -> None:
        self._s2  = Sentinel2Connector()
        self._s1  = Sentinel1Connector()
        self._ls  = LandsatConnector()
        self._nisar = NisarConnector()

        self._connector_map = {
            "sentinel-2": self._s2,
            "sentinel-1": self._s1,
            "landsat":    self._ls,
            "nisar":      self._nisar,
        }

    async def retrieve(
        self,
        bbox:      List[float],
        year_from: Optional[int] = None,
        year_to:   Optional[int] = None,
        use_case:  str = "area",
    ) -> MultiSourceResult:
        """
        Retrieve and fuse multi-source satellite data for a given AOI + period.

        Parameters
        ----------
        bbox      : [min_lon, min_lat, max_lon, max_lat]
        year_from : earliest year (default: current year)
        year_to   : latest year (default: current year)
        use_case  : 'area' | 'corridor' | 'anomaly' | 'temporal' |
                    'historical' | 'long_term'

        Returns
        -------
        MultiSourceResult — always returns, never raises.
        """
        from datetime import date
        now = datetime.utcnow()
        current_year = now.year
        y_from = year_from or current_year
        y_to   = year_to   or current_year

        # Map string use_case → enum
        try:
            uc = UseCase(use_case)
        except ValueError:
            uc = UseCase.AREA
            log.warning("Unknown use_case '%s' — defaulting to 'area'", use_case)

        # Step 1: Select sources
        plan = select_sources(year_from=y_from, year_to=y_to, use_case=uc)
        log.info(
            "SIC-S13 source plan: primary=%s secondary=%s excluded=%s",
            plan.primary_sources, plan.secondary_sources, plan.excluded_sources,
        )

        # Step 2: Activate connectors (primary + secondary, skip excluded)
        active_sources = list(dict.fromkeys(plan.primary_sources + plan.secondary_sources))

        scenes: List[NormalizedScene] = []
        tasks = {}
        for src in active_sources:
            connector = self._connector_map.get(src)
            if connector:
                tasks[src] = connector

        # Run connectors concurrently
        if tasks:
            coroutines = {
                name: self._safe_retrieve(conn, bbox, y_from, y_to)
                for name, conn in tasks.items()
            }
            results = await asyncio.gather(*coroutines.values(), return_exceptions=False)
            for scene in results:
                if scene is not None:
                    scenes.append(scene)

        # Also include NISAR scaffold (for limitations transparency)
        nisar_scene = await self._safe_retrieve(self._nisar, bbox, y_from, y_to)
        if nisar_scene:
            scenes.append(nisar_scene)

        # Step 3: Fuse
        fused = fuse_scenes(scenes)

        return MultiSourceResult(
            request_bbox=bbox,
            year_from=y_from,
            year_to=y_to,
            use_case=use_case,
            fused=fused,
            strategy_note_ar=plan.strategy_note_ar,
            strategy_note_en=plan.strategy_note_en,
            retrieved_at=now.isoformat() + "Z",
        )

    async def _safe_retrieve(
        self,
        connector,
        bbox:     List[float],
        y_from:   int,
        y_to:     int,
    ) -> Optional[NormalizedScene]:
        """
        Adapts the engine's (bbox, year_int, year_int) API to each connector's
        (bbox, date_str, date_str) API.

        Connectors are synchronous (blocking STAC HTTP) — run them in a thread
        executor so we don't block the event loop.

        Connectors return List[NormalizedScene]; we take the best scene
        (highest confidence).

        Returns None on any failure (logged, not raised).
        """
        import asyncio
        loop = asyncio.get_event_loop()

        date_from = f"{y_from}-01-01"
        date_to   = f"{y_to}-12-31"

        def _call_sync() -> Optional[NormalizedScene]:
            try:
                result = connector.retrieve(
                    bbox=bbox,
                    date_from=date_from,
                    date_to=date_to,
                )
                if result:
                    best = max(result, key=lambda s: s.confidence)
                    return best
                return None
            except Exception as exc:
                log.error(
                    "Connector %s failed: %s",
                    getattr(connector, "__class__", type(connector)).__name__,
                    exc,
                    exc_info=True,
                )
                return None

        try:
            return await loop.run_in_executor(None, _call_sync)
        except Exception as exc:
            log.error("run_in_executor failed for %s: %s",
                      type(connector).__name__, exc, exc_info=True)
            return None
