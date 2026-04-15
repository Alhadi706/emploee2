"""
Case Events Bridge
==================
Thin helper to publish citizen case events to the event bus without
adding logic directly to conversation_engine.py (which is near the
1000-line governance limit).

Silently degrades when the event bus is not yet initialized so that
report creation itself is never blocked by a missing bus instance.
"""

from __future__ import annotations

import logging
from typing import Optional

logger = logging.getLogger(__name__)

_CITIZEN_REPORT_SOURCE = "conversation_engine"
_DEFAULT_TENANT_ID = "ce6e8899-2b6d-42fa-a980-a9974fa90fe1"


async def publish_citizen_report_created(
    report_id: str,
    report_type: str,
    location: Optional[str],
    urgency: str,
    citizen_id: str,
    tenant_id: str = _DEFAULT_TENANT_ID,
) -> None:
    """
    Publish a citizen_report_created event to the event bus.

    Silently swallows RuntimeError (bus not initialized) and logs
    other exceptions at WARNING level so the caller is never impacted.
    """
    try:
        from event_bus import get_event_bus, EventPriority  # lazy import — bus may not exist at import time

        bus = get_event_bus()
        await bus.publish(
            event_type="citizen_report_created",
            payload={
                "report_id": report_id,
                "type": report_type,
                "location": location,
                "urgency": urgency,
                "citizen_id": citizen_id,
            },
            source=_CITIZEN_REPORT_SOURCE,
            tenant_id=tenant_id,
            priority=EventPriority.HIGH if urgency in ("CRITICAL", "HIGH") else EventPriority.NORMAL,
            source_entity_type="citizen_report",
            source_entity_id=report_id,
        )
        logger.info("citizen_report_created event published — report_id=%s", report_id)

    except RuntimeError:
        # Event bus not yet initialized (e.g., during tests or early startup)
        logger.debug(
            "Event bus not initialized; citizen_report_created not published for report_id=%s",
            report_id,
        )
    except Exception as exc:
        logger.warning(
            "Failed to publish citizen_report_created for report_id=%s: %s",
            report_id,
            exc,
        )
