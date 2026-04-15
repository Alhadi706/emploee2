"""
source_connectors/nisar_connector.py — Phase SIC-S13
=====================================================
NISAR (NASA/ISRO SAR) connector — SCAFFOLD ONLY.

STATUS: NOT YET OPERATIONAL
Reason: NISAR data access is not broadly available as of April 2026.
        This module is scaffolded for future integration when data becomes accessible.

NISAR characteristics (expected):
  - Launch: January 2024 (launched per schedule)
  - Dual frequency: L-band (24cm) + S-band (9.4cm)
  - Resolution: L-band ~3-10m, S-band ~6-10m depending on mode
  - Revisit: Global 12-day (L-band full coverage)
  - L-band advantage: penetrates vegetation canopy → sub-canopy structure
  - Advantage over Sentinel-1: L-band coherence for mm-scale displacement
  - Key output: InSAR surface deformation maps, subsidence monitoring
  - Libya use case: ground subsidence near infrastructure corridors,
    underground utility leak-driven ground movement

Why not operational yet:
  - NISAR Science Team has not yet opened broad global data access to public users
  - No public STAC endpoint available as of April 2026
  - Expected access pathway: NASA Earthdata + NISAR Data System (~Q3 2026 estimate)
  - S-band datasets not yet distributed (only L-band test data released)

What this connector will provide when available:
  - Sub-cm surface deformation over corridors (pipeline/road subsidence detection)
  - Improved all-weather change confidence over Sentinel-1
  - L-band coherence maps for long-period comparisons

What to do to activate this connector:
  1. Register at urs.earthdata.nasa.gov
  2. Request NISAR data access when public distribution opens
  3. Implement _stac_search_nisar() using NASA CMR STAC or NISAR-specific endpoint
  4. Replace _modelled_unavailable() with real retrieval
  5. Update _NISAR_OPERATIONAL = True

Until then:
  - This connector ALWAYS returns availability='unavailable'
  - It clearly documents what is missing
  - It does NOT fake any data
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import List

from gis_satellite.multi_source.normalization import NormalizedScene

log = logging.getLogger(__name__)

_NISAR_OPERATIONAL = False   # Set True when real access is available


class NisarConnector:
    """
    NISAR connector scaffold.
    Always returns 'unavailable' until data access is granted.
    Call retrieve() to get the limitation notice in broker output.
    """

    source_name = "nisar"
    sensor_type = "sar"
    spatial_res_m = 5

    def retrieve(
        self,
        bbox: List[float],
        date_from: str,
        date_to: str,
    ) -> List[NormalizedScene]:
        """
        Returns a single NormalizedScene with availability='unavailable'.
        This is honest — downstream fusion will see no real data from NISAR
        and will document the gap.
        """
        if _NISAR_OPERATIONAL:
            # Placeholder for future real implementation
            raise NotImplementedError(
                "NISAR operational — implement _stac_search_nisar() and raster pipeline."
            )

        try:
            acq = datetime.fromisoformat(date_from + "T00:00:00+00:00")
        except ValueError:
            acq = datetime.now(timezone.utc)

        return [NormalizedScene(
            source_id=f"nisar:unavailable:{date_from}",
            source_name=self.source_name,
            sensor_type=self.sensor_type,
            acquisition_date=acq,
            bbox=bbox,
            spatial_res_m=self.spatial_res_m,
            temporal_class="current",
            cloud_cover_pct=None,
            coverage_pct=0.0,
            availability="unavailable",
            confidence=0.0,
            indicators={},
            limitations=[
                "NISAR data is not yet publicly accessible as of April 2026.",
                "No STAC endpoint available for NISAR global distribution.",
                "Expected pathway: NASA Earthdata access, estimated Q3 2026.",
                "When available: will provide L-band SAR for sub-cm displacement monitoring.",
                "This module is scaffolded and ready — set _NISAR_OPERATIONAL=True to activate.",
            ],
            raw_meta={"connector_status": "scaffold_pending"},
        )]

    @staticmethod
    def availability_note() -> str:
        return (
            "NISAR: مصدر SAR ذو دقة عالية — غير متاح بعد (أبريل 2026). "
            "سيُتيح رصد الهبوط الأرضي ودقة ملليمترية عند إطلاقه للعامة."
        )
