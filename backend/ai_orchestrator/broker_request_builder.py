"""
broker_request_builder.py
=========================
Spatiotemporal Context Broker — Request Assembler (Phase S9.1)

Takes a BrokerTrigger (from broker_trigger.py) and the brain's
NormalizedBrainRequest context, and builds a valid broker API request body.

Supported sources for geometry:
  - drawn_polygon from context
  - map_bounds → bounding box polygon
  - project_id (passed through, broker resolves geometry server-side)

Date resolution:
  - explicit date_from/date_to from trigger extraction
  - last 90 days as safe default if no date signals

The result is a plain Python dict suitable for direct internal broker call.
"""

import logging
import math
from datetime import date, timedelta
from typing import Any, Dict, List, Optional

from .broker_trigger import BrokerTrigger, TriggerCategory

logger = logging.getLogger(__name__)

# Default lookback window if no date signals
_DEFAULT_LOOKBACK_DAYS = 365


def _today_str() -> str:
    return date.today().isoformat()


def _days_ago_str(n: int) -> str:
    return (date.today() - timedelta(days=n)).isoformat()


def _bbox_to_polygon(
    bounds: Dict[str, float],
) -> Optional[List[List[float]]]:
    """
    Convert map_bounds {north, south, east, west} to a closed ring
    [[lon,lat], ...] suitable for the broker geometry field.
    """
    try:
        n = float(bounds["north"])
        s = float(bounds["south"])
        e = float(bounds["east"])
        w = float(bounds["west"])
        # Sanity check
        if not (-90 <= s < n <= 90) or not (-180 <= w < e <= 180):
            logger.warning(f"⚠️ [BROKER_BUILDER] Invalid map_bounds: {bounds}")
            return None
        return [
            [w, s], [e, s], [e, n], [w, n], [w, s],
        ]
    except (KeyError, TypeError, ValueError) as e:
        logger.warning(f"⚠️ [BROKER_BUILDER] Cannot convert map_bounds to polygon: {e}")
        return None


def _infer_detail_level(domain: Optional[str]) -> str:
    """Choose detail level based on domain (brain consumers always need technical)."""
    if domain in ("sic",):
        return "technical"
    return "technical"  # always technical for brain consumption


class BrokerRequestBuilder:
    """
    Assembles a structured broker request from trigger + brain context.
    Pure function, no I/O.
    """

    def build(
        self,
        trigger: BrokerTrigger,
        brain_context: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        """
        Build a broker request dict.
        Returns None if no useful request can be assembled.

        Priority for geometry:
          1. drawn polygon (most accurate)
          2. map_bounds converted to bbox polygon  
          3. project_id (broker resolves geometry)
          4. no geometry (date-only request)
        """
        if not trigger.triggered:
            return None

        # Resolve geometry
        geometry = None
        if trigger.has_polygon and trigger.polygon:
            coords = trigger.polygon
            if isinstance(coords, list) and len(coords) >= 3:
                # Ensure closed ring
                if coords[0] != coords[-1]:
                    coords = list(coords) + [coords[0]]
                geometry = coords
            logger.debug(f"[BROKER_BUILDER] geometry from drawn polygon ({len(coords)} pts)")

        if geometry is None and trigger.has_map_bounds and trigger.map_bounds:
            geometry = _bbox_to_polygon(trigger.map_bounds)
            if geometry:
                logger.debug(f"[BROKER_BUILDER] geometry from map_bounds bbox")

        # Resolve date range
        date_from = trigger.date_from or brain_context.get("date_from")
        date_to   = trigger.date_to   or brain_context.get("date_to")

        if not date_from:
            date_from = _days_ago_str(_DEFAULT_LOOKBACK_DAYS)
        if not date_to:
            date_to = _today_str()

        # Resolve request_type
        if trigger.category == TriggerCategory.SCENE_EXPLAIN and trigger.scene_uid:
            request_type = "get_scene_context"
        elif trigger.category == TriggerCategory.DOMAIN_ENRICH and trigger.has_project_id:
            request_type = "get_project_context"
        else:
            request_type = "get_area_context"

        # project_id: pass as-is (broker accepts string or int)
        _project_id = trigger.project_id
        if _project_id:
            try:
                _project_id = int(_project_id)
            except (ValueError, TypeError):
                pass  # keep as string

        # Build the body
        body: Dict[str, Any] = {
            "request_type":   request_type,
            "geometry":       geometry,
            "scene_uid":      trigger.scene_uid,
            "project_id":     _project_id,
            "date_from":      date_from,
            "date_to":        date_to,
            "context_groups": trigger.suggested_groups if trigger.suggested_groups else None,
            "detail_level":   _infer_detail_level(trigger.domain),
        }

        logger.info(
            f"[BROKER_BUILDER] built request: type={request_type} "
            f"has_geom={geometry is not None} "
            f"scene={trigger.scene_uid or '—'} "
            f"proj={trigger.project_id or '—'} "
            f"dates={date_from}→{date_to} "
            f"groups={trigger.suggested_groups}"
        )

        return body


# ─── Singleton ────────────────────────────────────────────────────────────────

_builder: Optional[BrokerRequestBuilder] = None


def get_broker_request_builder() -> BrokerRequestBuilder:
    global _builder
    if _builder is None:
        _builder = BrokerRequestBuilder()
        logger.info("✅ BrokerRequestBuilder initialized (S9.1)")
    return _builder
