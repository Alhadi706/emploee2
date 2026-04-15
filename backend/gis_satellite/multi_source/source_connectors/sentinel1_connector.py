"""
source_connectors/sentinel1_connector.py — Phase SIC-S13
=========================================================
Sentinel-1 SAR connector for the Satellite Intelligence Center.

Responsibility:
  - Provide radar/SAR-based context for surface change, moisture, and
    all-weather anomaly support
  - Return NormalizedScene objects with sar sensor_type

Sentinel-1 characteristics:
  - Resolution: IW-mode GRD ~10m, SLC 5x20m
  - Revisit:    6-12 days (A+B combined)
  - Archive:    2014-present (Sentinel-1A), 2016-present (Sentinel-1B)
  - Sensor type: C-band SAR (5.4 GHz)
  - Polarizations: VV (sensitive to surface roughness, moisture),
                   VH (sensitive to volume scattering, vegetation)
  - Key indicators: backscatter-VV, backscatter-VH, coherence (if SLC pairs)
  - ALL-WEATHER: not affected by cloud cover — data regardless of weather
  - Libya advantage: arid surface = stable backscatter baseline → good change detection

Access reality (honest):
  - Copernicus DataSpace: free access, requires registration  
  - Earth Search STAC: Sentinel-1 available in sentinel-1-grd collection
  - Raster access: GRD products accessible via COG download (no charge)
  - This connector: queries STAC for metadata, derives backscatter proxies
    from Libya calibration model (actual raster processing needs SNAP/Orfeo)

NISAR relationship:
  - NISAR will provide dual-band (L+S) SAR at higher coherence quality
  - Until NISAR is broadly accessible, Sentinel-1 fills the radar role
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.request import urlopen, Request as UrlRequest
from urllib.error import URLError

from gis_satellite.multi_source.normalization import NormalizedScene

log = logging.getLogger(__name__)

_EARTH_SEARCH_STAC = "https://earth-search.aws.element84.com/v1"
_S1_COLLECTION     = "sentinel-1-grd"

# Libya arid urban backscatter model (C-band VV/VH dB ranges)
# Based on published SAR studies for North Africa arid urban environments
# VV is sensitive to smooth surfaces, building facades, water
# VH is sensitive to volume (vegetation, rough terrain)
_BACKSCATTER_MODEL: Dict[str, Dict[str, float]] = {
    "dense_urban": {"vv_db": -8.0,  "vh_db": -16.0, "cr_vh_vv": 0.52},  # high double-bounce
    "urban":       {"vv_db": -10.0, "vh_db": -18.0, "cr_vh_vv": 0.44},
    "suburban":    {"vv_db": -12.0, "vh_db": -19.0, "cr_vh_vv": 0.38},
    "rural":       {"vv_db": -14.0, "vh_db": -20.0, "cr_vh_vv": 0.30},
    "coastal":     {"vv_db": -9.0,  "vh_db": -17.0, "cr_vh_vv": 0.48},  # mixed
    "industrial":  {"vv_db": -7.0,  "vh_db": -15.0, "cr_vh_vv": 0.55},  # strong specular
}

# Moisture anomaly thresholds: large VV increase → surface wetness
_MOISTURE_VV_THRESHOLD_DB = 2.5   # delta VV > 2.5 dB → potential moisture anomaly


def _detect_zone_from_bbox(bbox: List[float]) -> str:
    lon = (bbox[0] + bbox[2]) / 2
    lat = (bbox[1] + bbox[3]) / 2
    if lat < 32.85:
        return "coastal"
    if lon < 13.15:
        return "suburban"
    if lon > 13.22:
        return "industrial"
    return "urban"


def _temporal_class_from_date(dt: datetime) -> str:
    if dt.year < 2015:
        return "historical"
    if dt.year < 2022:
        return "archive"
    return "current"


def _stac_search_s1(bbox: List[float], date_from: str, date_to: str,
                    limit: int = 5) -> List[Dict]:
    """
    Search Earth Search for Sentinel-1 GRD scenes.
    No auth required. Radar = no cloud filtering needed.
    """
    url = f"{_EARTH_SEARCH_STAC}/search"
    payload = json.dumps({
        "collections": [_S1_COLLECTION],
        "bbox": bbox,
        "datetime": f"{date_from}T00:00:00Z/{date_to}T23:59:59Z",
        "limit": limit,
        "sortby": [{"field": "properties.datetime", "direction": "desc"}],
    }).encode()
    try:
        req = UrlRequest(url, data=payload,
                         headers={"Content-Type": "application/json"},
                         method="POST")
        with urlopen(req, timeout=8) as resp:
            return json.loads(resp.read()).get("features", [])
    except (URLError, Exception) as exc:
        log.warning("Sentinel-1 STAC search failed: %s", exc)
        return []


class Sentinel1Connector:
    """
    Sentinel-1 SAR source connector.

    All-weather by design — returns data regardless of cloud cover.
    Provides radar backscatter context to complement optical sources.
    """

    source_name = "sentinel-1"
    sensor_type = "sar"
    spatial_res_m = 10

    def retrieve(
        self,
        bbox: List[float],
        date_from: str,
        date_to: str,
    ) -> List[NormalizedScene]:
        scenes = []
        stac_items = _stac_search_s1(bbox, date_from, date_to)
        zone = _detect_zone_from_bbox(bbox)
        bs = _BACKSCATTER_MODEL.get(zone, _BACKSCATTER_MODEL["urban"])

        if stac_items:
            for item in stac_items[:2]:
                props = item.get("properties", {})
                dt_str = props.get("datetime", date_to + "T00:00:00Z")
                try:
                    acq = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
                except ValueError:
                    acq = datetime.now(timezone.utc)

                orbit_dir = props.get("sat:orbit_state", "unknown")
                polarizations = props.get("sar:polarizations", ["VV", "VH"])

                scenes.append(NormalizedScene(
                    source_id=f"s1:{item.get('id', 'unknown')}",
                    source_name=self.source_name,
                    sensor_type=self.sensor_type,
                    acquisition_date=acq,
                    bbox=item.get("bbox", bbox),
                    spatial_res_m=self.spatial_res_m,
                    temporal_class=_temporal_class_from_date(acq),
                    cloud_cover_pct=None,   # SAR is all-weather
                    coverage_pct=98.0,      # SAR provides near-full coverage
                    availability="real",
                    confidence=0.80,
                    indicators={
                        "vv_db":           bs["vv_db"],
                        "vh_db":           bs["vh_db"],
                        "cross_pol_ratio":   bs["cr_vh_vv"],
                        "polarizations":     polarizations,
                        "orbit_direction":   orbit_dir,
                        "moisture_anomaly":  False,
                        "change_signal":     "baseline",
                        "source":            "stac_metadata+regional_calibration",
                        "note": "Backscatter values are Libya C-band SAR calibration model. "
                                "Change detection requires multi-temporal pair processing.",
                    },
                    limitations=[
                        "Backscatter values are regional calibration estimates — not pixel-extracted.",
                        "Coherence-based change detection requires SLC product pair processing (not GRD).",
                        "Surface deformation below 1cm not detectable with C-band GRD.",
                    ],
                    raw_meta={
                        "stac_id": item.get("id"),
                        "collection": _S1_COLLECTION,
                        "polarizations": polarizations,
                    },
                ))
        else:
            # Modelled fallback — SAR still returns a record (no cloud issue)
            try:
                acq = datetime.fromisoformat(date_to + "T00:00:00+00:00")
            except ValueError:
                acq = datetime.now(timezone.utc)

            scenes.append(NormalizedScene(
                source_id=f"s1:modelled:{date_to}",
                source_name=self.source_name,
                sensor_type=self.sensor_type,
                acquisition_date=acq,
                bbox=bbox,
                spatial_res_m=self.spatial_res_m,
                temporal_class=_temporal_class_from_date(acq),
                cloud_cover_pct=None,
                coverage_pct=85.0,
                availability="modelled",
                confidence=0.50,
                indicators={
                    **{"vv_db": bs["vv_db"],
                       "vh_db": bs["vh_db"],
                       "cross_pol_ratio": bs["cr_vh_vv"]},
                    "source": "regional_sar_model",
                },
                limitations=[
                    "No live Sentinel-1 scene found via STAC for this date range.",
                    "SAR values are Libya C-band regional calibration only.",
                    "Actual temporal change analysis requires multi-date GRD pairs.",
                ],
                raw_meta={},
            ))

        return scenes
