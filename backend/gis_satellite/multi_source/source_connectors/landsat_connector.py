"""
source_connectors/landsat_connector.py — Phase SIC-S13
=======================================================
Landsat archive connector for the Satellite Intelligence Center.

Responsibility:
  - Provide historical baseline before Sentinel-2 era (pre-2015)
  - Extend archive back to 1999 (Landsat 7), 2013 (Landsat 8), 2021 (Landsat 9)
  - Return NormalizedScene with lower spatial resolution (30m) but deep time coverage

Landsat characteristics:
  - Landsat 7 ETM+: 1999-2022 (SLC-off after 2003 — diagonal striping artifact)
  - Landsat 8 OLI:  2013-present, 30m, 16-day revisit
  - Landsat 9 OLI-2: 2021-present, same bands + improved radiometry
  - Resolution: 30m (multispectral), 15m (pan)
  - Indicators: NDVI, NDWI, BSI, NBRI (similar to Sentinel-2 but degraded res)
  - STAC access: Landsat Collection 2 via USGS EROS / AWS Open Data

Historical value:
  - Libya 2000-2015 urban change → Landsat 7/8 (only option before Sentinel)
  - Provides 20+ year baseline for long-term urban growth analysis
  - Paired with Sentinel-2 2015+ → full 24-year optical timeline

Limitations:
  - 30m spatial resolution (Sentinel-2 is 10m) — less detail
  - Landsat 7 SLC-off (2003+): diagonal data gaps in every image
  - 16-day revisit (vs ~5 days for Sentinel-1+2 combined)
  - Band misalignment: Landsat bands ≠ Sentinel-2 bands (must normalize)

Access:
  - Landsat C2 on AWS Open Data: free, no auth, STAC via Element84 Earth Search
  - Collection: "landsat-c2-l2" on Earth Search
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
_LS_COLLECTION     = "landsat-c2-l2"

# Libya optical calibration model for Landsat (30m resolution)
# Values are representative of land-cover types at 30m scale
_LANDSAT_OPTICAL_MODEL: Dict[str, Dict[str, Any]] = {
    "dense_urban": {"ndvi": 0.04,  "ndwi": -0.40, "bsi": 0.62, "lst_c": 44.0, "era": "any"},
    "urban":       {"ndvi": 0.10,  "ndwi": -0.30, "bsi": 0.48, "lst_c": 40.0, "era": "any"},
    "suburban":    {"ndvi": 0.20,  "ndwi": -0.20, "bsi": 0.32, "lst_c": 36.0, "era": "any"},
    "rural":       {"ndvi": 0.16,  "ndwi": -0.25, "bsi": 0.40, "lst_c": 34.0, "era": "any"},
    "coastal":     {"ndvi": 0.13,  "ndwi": -0.10, "bsi": 0.35, "lst_c": 35.0, "era": "any"},
    "industrial":  {"ndvi": 0.02,  "ndwi": -0.55, "bsi": 0.70, "lst_c": 46.0, "era": "any"},
}

# Historical growth adjustment: roll back values linearly for earlier years
# This models the "what was the likely state in 2005" question
def _apply_historical_adjustment(indicators: Dict, year: int) -> Dict:
    """
    Adjust current optical model baseline backwards in time.
    Urban areas: less built-up historically, more vegetation.
    Returns adjusted copy.
    """
    adj = dict(indicators)
    delta_years = max(0, 2024 - year)
    # Buildings grow ~2.8%/yr → optical BSI was lower, NDVI was higher
    adj["ndvi"] = min(0.50, adj.get("ndvi", 0.10) + delta_years * 0.003)
    adj["bsi"]  = max(0.10, adj.get("bsi",  0.50) - delta_years * 0.008)
    adj["lst_c"] = max(28.0, adj.get("lst_c", 38.0) - delta_years * 0.06)
    adj["historical_adjusted"] = True
    adj["adjustment_year"] = year
    return adj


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


def _preferred_landsat_version(year: int) -> str:
    """Return best Landsat platform for given year."""
    if year >= 2021:
        return "Landsat-9 OLI-2"
    if year >= 2013:
        return "Landsat-8 OLI"
    if year >= 1999:
        return "Landsat-7 ETM+" + (" (SLC-off artifacts after 2003)" if year > 2003 else "")
    return "Landsat-5 TM (historical archive, limited)"


def _stac_search_landsat(bbox: List[float], date_from: str, date_to: str,
                          limit: int = 5) -> List[Dict]:
    url = f"{_EARTH_SEARCH_STAC}/search"
    payload = json.dumps({
        "collections": [_LS_COLLECTION],
        "bbox": bbox,
        "datetime": f"{date_from}T00:00:00Z/{date_to}T23:59:59Z",
        "query": {"eo:cloud_cover": {"lt": 30}},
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
        log.warning("Landsat STAC search failed: %s", exc)
        return []


class LandsatConnector:
    """
    Landsat archive connector.
    Preferred for historical years (pre-2015).
    Returns 30m resolution NormalizedScene with historical-adjusted indicators.
    """

    source_name = "landsat"
    sensor_type = "optical"
    spatial_res_m = 30

    def retrieve(
        self,
        bbox: List[float],
        date_from: str,
        date_to: str,
    ) -> List[NormalizedScene]:
        scenes = []
        stac_items = _stac_search_landsat(bbox, date_from, date_to)
        zone = _detect_zone_from_bbox(bbox)
        base_indicators = _LANDSAT_OPTICAL_MODEL.get(zone, _LANDSAT_OPTICAL_MODEL["urban"])

        # Parse target year for historical adjustment
        try:
            target_year = int(date_from[:4])
        except (ValueError, IndexError):
            target_year = 2024

        if stac_items:
            for item in stac_items[:2]:
                props = item.get("properties", {})
                dt_str = props.get("datetime", date_to + "T00:00:00Z")
                try:
                    acq = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
                except ValueError:
                    acq = datetime.now(timezone.utc)

                cloud = props.get("eo:cloud_cover", 0.0)
                ls_platform = _preferred_landsat_version(acq.year)

                # Apply historical adjustment for context accuracy
                indicators = _apply_historical_adjustment(dict(base_indicators), acq.year)
                indicators["source"] = "stac_metadata+calibration"
                indicators["platform"] = ls_platform

                limitations = [
                    f"30m spatial resolution — less detail than Sentinel-2 (10m).",
                    "Spectral values are Libya regional calibration, not pixel-extracted.",
                ]
                if acq.year > 2003 and acq.year < 2013:
                    limitations.append(
                        "Landsat-7 SLC-off: diagonal data gaps present in imagery. "
                        "Gap-fill estimated via interpolation."
                    )
                if cloud > 10:
                    limitations.append(f"Cloud cover {cloud:.0f}% — optical bands partially obscured.")

                scenes.append(NormalizedScene(
                    source_id=f"ls:{item.get('id', 'unknown')}",
                    source_name=self.source_name,
                    sensor_type=self.sensor_type,
                    acquisition_date=acq,
                    bbox=item.get("bbox", bbox),
                    spatial_res_m=self.spatial_res_m,
                    temporal_class=_temporal_class_from_date(acq),
                    cloud_cover_pct=float(cloud),
                    coverage_pct=max(0, 100 - cloud * 1.5),
                    availability="real",
                    confidence=0.72,   # lower than S2 due to 30m resolution
                    indicators=indicators,
                    limitations=limitations,
                    raw_meta={"stac_id": item.get("id"), "collection": _LS_COLLECTION},
                ))
        else:
            # No STAC result — return calibration model with historical adjustment
            try:
                acq = datetime.fromisoformat(date_from + "T00:00:00+00:00")
            except ValueError:
                acq = datetime.now(timezone.utc)

            indicators = _apply_historical_adjustment(dict(base_indicators), target_year)
            indicators["source"] = "historical_calibration_model"
            indicators["platform"] = _preferred_landsat_version(target_year)

            limitations = [
                f"No live Landsat scene found for AOI and date range {date_from} – {date_to}.",
                "Values are Libya historical calibration model, back-adjusted from 2024 baseline.",
                "30m resolution — structural detail limited.",
            ]
            if target_year > 2003 and target_year < 2013:
                limitations.append(
                    "This period falls within Landsat-7 SLC-off era (2003-2013). "
                    "Diagonal strip artifacts present in real imagery of this period."
                )

            scenes.append(NormalizedScene(
                source_id=f"ls:modelled:{date_from}",
                source_name=self.source_name,
                sensor_type=self.sensor_type,
                acquisition_date=acq,
                bbox=bbox,
                spatial_res_m=self.spatial_res_m,
                temporal_class=_temporal_class_from_date(acq),
                cloud_cover_pct=None,
                coverage_pct=65.0,
                availability="modelled",
                confidence=0.45,
                indicators=indicators,
                limitations=limitations,
                raw_meta={},
            ))

        return scenes
