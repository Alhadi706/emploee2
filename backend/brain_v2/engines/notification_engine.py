"""
brain_v2/engines/notification_engine.py
محرك الإشعارات للعقل الرقمي.

يكتب الإشعارات في workspace.notifications.
يرسل إشعارات التيليقرام للمستخدمين المُسجَّلين عبر /register.
"""
from __future__ import annotations

import asyncio
import logging
import os
from datetime import datetime
from typing import Optional

import asyncpg

logger = logging.getLogger("brain_v2.notification_engine")

_DB_CONFIG = {
    "host":     os.getenv("DB_HOST", "localhost"),
    "port":     int(os.getenv("DB_PORT", "5433")),
    "database": os.getenv("DB_NAME", "digital_employees"),
    "user":     os.getenv("DB_USER", "digital"),
    "password": os.getenv("DB_PASSWORD", "DigitalPass2026!"),
}

_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN_V2", "")


# ─────────────────────────────────────────────────────────────────────────────
# كتابة إشعار في قاعدة البيانات
# ─────────────────────────────────────────────────────────────────────────────

async def send_notification(
    user_id: str,
    message: str,
    *,
    related_id: Optional[str] = None,
    related_type: Optional[str] = None,
    channel: str = "system",
    tenant_id: Optional[str] = None,
    employee_id: Optional[int] = None,
) -> int:
    """
    يكتب إشعاراً في workspace.notifications.
    يعيد id السجل المُنشأ.

    المعاملات:
        user_id      — معرف المستخدم (تيليقرام أو داخلي)
        message      — نص الإشعار
        related_id   — معرف الكيان المرتبط (مثل رقم أمر العمل)
        related_type — نوع الكيان (work_order / employee / asset ...)
        channel      — قناة الإرسال (system / telegram / email)
        tenant_id    — معرف المستأجر
        employee_id  — رقم الموظف في جدول employees
    """
    conn = await asyncpg.connect(**_DB_CONFIG, command_timeout=10)
    try:
        row = await conn.fetchrow(
            """
            INSERT INTO workspace.notifications
              (user_id, employee_id, message, related_id, related_type,
               channel, is_sent, tenant_id, created_at)
            VALUES ($1, $2, $3, $4, $5, $6, FALSE, $7, NOW())
            RETURNING id
            """,
            str(user_id),
            employee_id,
            message,
            str(related_id) if related_id else None,
            related_type,
            channel,
            tenant_id,
        )
        notif_id = row["id"]
        logger.info(
            f"[notification_engine] created notification id={notif_id} "
            f"user={user_id} channel={channel}"
        )
        return notif_id
    finally:
        await conn.close()


# ─────────────────────────────────────────────────────────────────────────────
# معالجة الإشعارات المعلقة وإرسالها عبر التيليقرام
# ─────────────────────────────────────────────────────────────────────────────

async def process_pending_notifications() -> dict:
    """
    يسترجع كل الإشعارات غير المُرسَلة (is_sent=False) channel='telegram'.
    يرسلها لأصحابها عبر تيليقرام إذا كانوا مسجَّلين.
    يُحدِّث is_sent=True بعد الإرسال.

    يعيد: {sent: int, failed: int, skipped: int}
    """
    if not _TOKEN:
        logger.debug("[notification_engine] no Telegram token — skipping")
        return {"sent": 0, "failed": 0, "skipped": 0}

    try:
        import telegram as tg
        bot = tg.Bot(token=_TOKEN)
    except ImportError:
        logger.warning("[notification_engine] python-telegram-bot not installed")
        return {"sent": 0, "failed": 0, "skipped": 0}

    conn = await asyncpg.connect(**_DB_CONFIG, command_timeout=15)
    sent_count = failed_count = skipped_count = 0

    try:
        # جلب الإشعارات المعلقة
        pending = await conn.fetch("""
            SELECT n.id, n.user_id, n.message, n.related_id, n.related_type,
                   tu.telegram_id
            FROM workspace.notifications n
            LEFT JOIN workspace.telegram_users tu
                   ON tu.employee_id::text = n.user_id
                   OR tu.telegram_id = n.user_id
            WHERE n.is_sent = FALSE
              AND n.channel = 'telegram'
            ORDER BY n.created_at
            LIMIT 50
        """)

        for row in pending:
            telegram_id = row["telegram_id"]
            if not telegram_id:
                skipped_count += 1
                continue

            try:
                text = row["message"]
                if row["related_id"]:
                    text += f"\n\n🔗 رقم مرجعي: {row['related_id']}"
                await bot.send_message(
                    chat_id=telegram_id,
                    text=text,
                    parse_mode="Markdown",
                )
                await conn.execute(
                    "UPDATE workspace.notifications SET is_sent=TRUE, sent_at=NOW() WHERE id=$1",
                    row["id"],
                )
                sent_count += 1
                logger.info(
                    f"[notification_engine] sent notif id={row['id']} → telegram={telegram_id}"
                )
            except Exception as e:
                logger.warning(
                    f"[notification_engine] failed to send notif id={row['id']}: {e}"
                )
                failed_count += 1

    finally:
        await conn.close()

    return {"sent": sent_count, "failed": failed_count, "skipped": skipped_count}


# ─────────────────────────────────────────────────────────────────────────────
# ربط موظف بحساب تيليقرام
# ─────────────────────────────────────────────────────────────────────────────

async def register_telegram_user(
    telegram_id: str,
    employee_id: int,
    tenant_id: str,
) -> dict:
    """
    يربط telegram_id بالموظف employee_id.
    يعيد: {success: bool, message: str, employee_name: str | None}
    """
    conn = await asyncpg.connect(**_DB_CONFIG, command_timeout=10)
    try:
        # تحقق من وجود الموظف
        emp = await conn.fetchrow(
            "SELECT id, name, role, department FROM workspace.employees WHERE id=$1 AND tenant_id=$2",
            employee_id, tenant_id,
        )
        if not emp:
            return {
                "success": False,
                "message": f"❌ لم أجد موظفاً برقم {employee_id} في النظام.",
                "employee_name": None,
            }

        # تسجيل أو تحديث الربط
        await conn.execute("""
            INSERT INTO workspace.telegram_users (telegram_id, employee_id, tenant_id, registered_at)
            VALUES ($1, $2, $3, NOW())
            ON CONFLICT (telegram_id)
            DO UPDATE SET employee_id=$2, tenant_id=$3, registered_at=NOW()
        """, str(telegram_id), employee_id, tenant_id)

        logger.info(
            f"[notification_engine] registered telegram={telegram_id} "
            f"→ employee_id={employee_id} name={emp['name']}"
        )
        return {
            "success": True,
            "message": (
                f"✅ تم ربط حسابك بالموظف **{emp['name']}**\n"
                f"• الدور: {emp['role']}\n"
                f"• القسم: {emp['department'] or 'غير محدد'}"
            ),
            "employee_name": emp["name"],
            "employee_role": emp["role"],
            "employee_dept": emp["department"],
        }
    finally:
        await conn.close()


async def lookup_telegram_user(
    telegram_id: str,
    tenant_id: str,
) -> dict | None:
    """
    يجلب بيانات الموظف المرتبط بـ telegram_id.
    يعيد None إذا لم يكن مُسجَّلاً.
    """
    conn = await asyncpg.connect(**_DB_CONFIG, command_timeout=10)
    try:
        row = await conn.fetchrow("""
            SELECT e.id, e.name, e.role, e.department, e.salary,
                   tu.telegram_id
            FROM workspace.telegram_users tu
            JOIN workspace.employees e ON tu.employee_id = e.id
            WHERE tu.telegram_id = $1
              AND tu.tenant_id   = $2
        """, str(telegram_id), tenant_id)
        return dict(row) if row else None
    finally:
        await conn.close()


# ─────────────────────────────────────────────────────────────────────────────
# حلقة دورية للإرسال التلقائي
# ─────────────────────────────────────────────────────────────────────────────

async def start_notification_loop(interval_seconds: int = 60) -> None:
    """
    تُشغَّل في الخلفية — تُرسِل الإشعارات المعلقة كل interval_seconds ثانية.
    """
    logger.info(f"[notification_engine] loop started (interval={interval_seconds}s)")
    while True:
        try:
            result = await process_pending_notifications()
            if result["sent"] or result["failed"]:
                logger.info(f"[notification_engine] loop: {result}")
        except Exception as exc:
            logger.error(f"[notification_engine] loop error: {exc}")
        await asyncio.sleep(interval_seconds)
