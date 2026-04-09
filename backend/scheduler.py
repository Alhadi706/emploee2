"""
scheduler.py — PHASE FINAL-INTEGRATION-01
Lightweight scheduled job engine.
Runs independently as a background process; hits the integration scan endpoint periodically.

Usage: python3 scheduler.py
Configured via env vars or defaults below.
"""

import asyncio
import asyncpg
import logging
from datetime import datetime, timezone

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [SCHEDULER] %(levelname)s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
log = logging.getLogger("scheduler")

DB_DSN      = "postgresql://digital:DigitalPass2026!@localhost:5433/digital_employees"
SCAN_INTERVAL_SECONDS = 300   # 5 minutes
TENANT_ID   = "aaaaaaaa-0000-4000-a000-000000000001"


# ─────────────────────────────────────────────────────────────
# Import and reuse the scan function directly (no HTTP overhead)
# ─────────────────────────────────────────────────────────────
async def _run_once():
    try:
        # Lazy import to avoid circular deps at startup
        from routers.integration_router import run_scan
        stats = await run_scan(TENANT_ID)
        log.info(
            "Scan complete — active:%s critical:%s warning:%s unread:%s | "
            "approvals:%s invoices:%s contracts:%s stock:%s POs:%s positions:%s",
            stats.get("total_active", 0),
            stats.get("critical_count", 0),
            stats.get("unread_count", 0),
            stats.get("unread_count", 0),
            stats.get("pending_approvals", 0),
            stats.get("overdue_invoices", 0),
            stats.get("expiring_contracts", 0),
            stats.get("low_stock_items", 0),
            stats.get("stuck_purchase_orders", 0),
            stats.get("full_positions", 0),
        )
        # Record last run
        conn = await asyncpg.connect(DB_DSN)
        try:
            await conn.execute("""
                INSERT INTO workspace.platform_notifications
                    (tenant_id, dedup_key, notification_type, severity, module,
                     title, message, is_resolved, is_read)
                VALUES ($1, 'scheduler:last_run', 'scheduler_heartbeat', 'info', 'system',
                    'مزامنة تلقائية', $2, TRUE, TRUE)
                ON CONFLICT (dedup_key) DO UPDATE SET
                    message=EXCLUDED.message, resolved_at=NOW(), updated_at=NOW()
            """, TENANT_ID, f"آخر مزامنة: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
        finally:
            await conn.close()

    except Exception as exc:
        log.error("Scan failed: %s", exc, exc_info=True)


async def main_loop():
    log.info("Scheduler started — interval: %ds", SCAN_INTERVAL_SECONDS)
    # Run immediately on startup
    await _run_once()
    while True:
        await asyncio.sleep(SCAN_INTERVAL_SECONDS)
        await _run_once()


if __name__ == "__main__":
    import sys
    import os
    # Ensure we can import routers
    sys.path.insert(0, os.path.dirname(__file__))
    asyncio.run(main_loop())
