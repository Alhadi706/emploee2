"""
platform_scheduler.py — PHASE FINAL-INTEGRATION-01
APScheduler-based lightweight background job engine.
Runs every 15 minutes to refresh cross-module notifications.
"""

import asyncio
import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler

logger = logging.getLogger("platform_scheduler")

_scheduler: AsyncIOScheduler = None


async def _scheduled_scan():
    """Run the cross-module operational scan."""
    try:
        from routers.integration_router import run_scan
        result = await run_scan()
        logger.info(
            f"[Scheduler] Scan complete — active:{result.get('total_active',0)} "
            f"critical:{result.get('critical_count',0)} "
            f"unread:{result.get('unread_count',0)}"
        )
    except Exception as exc:
        logger.warning(f"[Scheduler] Scan error: {exc}")


def start_scheduler(interval_minutes: int = 15):
    global _scheduler
    try:
        _scheduler = AsyncIOScheduler(timezone="UTC")
        _scheduler.add_job(
            _scheduled_scan,
            "interval",
            minutes=interval_minutes,
            id="platform_scan",
            replace_existing=True,
            max_instances=1,
        )
        _scheduler.start()
        logger.info(f"[Scheduler] Started — scan every {interval_minutes} min")
        print(f"  ✅ Platform scheduler started (every {interval_minutes} min)")
    except Exception as e:
        print(f"  ⚠️ Platform scheduler failed to start: {e}")


def stop_scheduler():
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        print("  ✅ Platform scheduler stopped")


async def run_initial_scan():
    """Run an immediate scan at startup to populate fresh notifications."""
    await asyncio.sleep(5)  # Wait for DB pool to be ready
    await _scheduled_scan()
    print("  ✅ Initial cross-module scan complete")
