"""
Workflow Notifications — إشعارات سير العمل
============================================
Simple in-process notification log.
Does NOT send actual push/email — logs to DB table `workspace.workflow_notifications`
for frontend polling, and prints to logger for immediate visibility.

Usage:
    from notifications.notify import notify_department, notify_all_departments
    await notify_department("gis", asset_id="ABC-001", event="new_pending_review", tenant_id="...")
"""

import logging
import asyncio
from typing import Optional

logger = logging.getLogger("workflow.notify")

# ── Notification event labels ─────────────────────────────────────────────────
EVENTS = {
    "new_pending_review":    "بيانات جديدة بانتظار مراجعتك",
    "approved":              "تمت الموافقة النهائية — البيانات نشطة",
    "rejected":              "تم الرفض",
    "needs_re_review":       "تم تعديل البيانات — يلزم إعادة المراجعة",
    "needs_location":        "بيانات بدون موقع — يرجى إضافة الإحداثيات",
    "change_requested":      "طُلبت تعديلات على بياناتك",
    "forwarded":             "تم إحالة البيانات للمرحلة التالية",
}


def _get_pool():
    try:
        from main import app
        return app.state.db_pool
    except Exception:
        try:
            from db_pool import get_pool
            return get_pool()
        except Exception:
            return None


async def notify_department(
    department: str,
    asset_id: str,
    event: str,
    tenant_id: str = "",
    notes: str = "",
) -> None:
    """
    تسجيل إشعار لقسم محدد.
    department: "gis" | "admin" | "finance" | "uploader"
    event: مفتاح من EVENTS
    """
    message = EVENTS.get(event, event)
    logger.info(f"🔔 [NOTIFY→{department.upper()}] asset={asset_id} event={event}: {message}")

    pool = _get_pool()
    if pool is None:
        return

    try:
        async with pool.acquire() as conn:
            await conn.execute(
                """
                CREATE TABLE IF NOT EXISTS workspace.workflow_notifications (
                    id           BIGSERIAL    PRIMARY KEY,
                    tenant_id    VARCHAR(100),
                    department   VARCHAR(50),
                    asset_id     VARCHAR(100),
                    event        VARCHAR(80),
                    message      TEXT,
                    notes        TEXT,
                    is_read      BOOLEAN      DEFAULT FALSE,
                    created_at   TIMESTAMPTZ  DEFAULT NOW()
                )
                """,
            )
            await conn.execute(
                """
                INSERT INTO workspace.workflow_notifications
                    (tenant_id, department, asset_id, event, message, notes)
                VALUES ($1, $2, $3, $4, $5, $6)
                """,
                tenant_id, department, asset_id, event, message, notes,
            )
    except Exception as exc:
        logger.warning(f"⚠️ [NOTIFY] Could not persist notification: {exc}")


async def notify_all_departments(
    asset_id: str,
    event: str,
    tenant_id: str = "",
    notes: str = "",
) -> None:
    """إشعار جميع الأقسام دفعة واحدة"""
    await asyncio.gather(
        notify_department("gis",     asset_id, event, tenant_id, notes),
        notify_department("admin",   asset_id, event, tenant_id, notes),
        notify_department("finance", asset_id, event, tenant_id, notes),
    )
