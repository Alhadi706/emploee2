"""
brain_v2/channels/telegram_bot.py
بوت تيليقرام مع RBAC كامل — يُشغَّل فقط إذا وُجد TELEGRAM_BOT_TOKEN_V2.

الميزات:
  - /start    — رسالة ترحيب
  - /register <employee_id> — ربط حساب التيليقرام بالحساب الوظيفي
  - /profile  — عرض بيانات المستخدم المُسجَّل
  - رسائل نصية — إرسالها للعقل الرقمي مع user_id و role الصحيحَين (RBAC)
"""
from __future__ import annotations

import asyncio
import logging
import os
from typing import Any

logger = logging.getLogger("brain_v2.telegram")

_TOKEN    = os.getenv("TELEGRAM_BOT_TOKEN_V2", "")
_TENANT   = os.getenv("DEFAULT_TENANT_ID", "aaaaaaaa-0000-4000-a000-000000000001")
_FALLBACK_ROLE = "employee"  # الدور الافتراضي للمستخدمين غير المُسجَّلين


# ─────────────────────────────────────────────────────────────────────────────
# تنسيق الإجابة للتيليقرام
# ─────────────────────────────────────────────────────────────────────────────

def _format_answer(result: dict[str, Any]) -> str:
    answer = result.get("answer", "لا توجد إجابة")
    intent = result.get("intent", "")
    source = result.get("source", "")
    ms     = result.get("metadata", {}).get("total_ms", 0)
    lines  = [answer, "", f"_╴ {intent} · {source} · {ms}ms_"]
    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────────────────────
# تشغيل البوت
# ─────────────────────────────────────────────────────────────────────────────

async def start_bot(tenant_id: str = _TENANT, default_role: str = _FALLBACK_ROLE) -> None:
    """
    يبدأ بوت تيليقرام مرتبطاً بـ tenant_id محدد.
    يُستدعى من main.py إذا كان TELEGRAM_BOT_TOKEN_V2 موجوداً.
    """
    if not _TOKEN:
        logger.info("[telegram_bot] TELEGRAM_BOT_TOKEN_V2 not set — bot disabled")
        return

    try:
        from telegram import Update
        from telegram.ext import (
            ApplicationBuilder, CommandHandler,
            MessageHandler, filters, ContextTypes,
        )
    except ImportError:
        logger.warning("[telegram_bot] python-telegram-bot not installed — bot disabled")
        return

    from brain_v2.orchestrator import process as orch_process
    from brain_v2.engines.notification_engine import (
        register_telegram_user, lookup_telegram_user,
        send_notification, start_notification_loop,
    )

    # ── /start ────────────────────────────────────────────────────────────
    async def start_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
        tg_id = str(update.effective_user.id)
        user  = await lookup_telegram_user(tg_id, tenant_id)
        if user:
            await update.message.reply_text(
                f"مرحباً **{user['name']}** 👋\n"
                f"• الدور: {user['role']}\n"
                f"• القسم: {user['department'] or 'غير محدد'}\n\n"
                "اكتب سؤالك وسأجيب من قاعدة البيانات مباشرة.",
                parse_mode="Markdown",
            )
        else:
            await update.message.reply_text(
                "مرحباً! أنا **العقل الرقمي** 🤖\n\n"
                "للحصول على صلاحيات كاملة، اربط حسابك:\n"
                "`/register <رقم_الموظف>`\n\n"
                "مثال: `/register 1005`",
                parse_mode="Markdown",
            )

    # ── /register <employee_id> ───────────────────────────────────────────
    async def register_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
        tg_id = str(update.effective_user.id)
        args  = ctx.args or []

        if not args or not args[0].isdigit():
            await update.message.reply_text(
                "⚠️ الاستخدام: `/register <رقم_الموظف>`\n"
                "مثال: `/register 1005`",
                parse_mode="Markdown",
            )
            return

        employee_id = int(args[0])
        result = await register_telegram_user(tg_id, employee_id, tenant_id)
        await update.message.reply_text(result["message"], parse_mode="Markdown")

    # ── /profile ──────────────────────────────────────────────────────────
    async def profile_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
        tg_id = str(update.effective_user.id)
        user  = await lookup_telegram_user(tg_id, tenant_id)
        if not user:
            await update.message.reply_text(
                "لم يتم ربط حسابك بعد.\n`/register <رقم_الموظف>`",
                parse_mode="Markdown",
            )
            return
        await update.message.reply_text(
            f"👤 **بياناتك**\n"
            f"• الاسم: {user['name']}\n"
            f"• الدور: {user['role']}\n"
            f"• القسم: {user['department'] or 'غير محدد'}\n"
            f"• رقم الموظف: {user['id']}",
            parse_mode="Markdown",
        )

    # ── رسائل عادية ───────────────────────────────────────────────────────
    async def handle_message(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
        question = update.message.text.strip()
        tg_id    = str(update.effective_user.id)

        # جلب بيانات الموظف المُسجَّل
        tg_user = await lookup_telegram_user(tg_id, tenant_id)

        if tg_user:
            user_id       = str(tg_user["id"])      # رقم الموظف في DB
            role          = _map_role(tg_user["role"])
            department    = tg_user.get("department")
            employee_db_id = tg_user["id"]
        else:
            user_id        = tg_id                  # معرف تيليقرام كـ fallback
            role           = default_role
            department     = None
            employee_db_id = None

        logger.info(
            f"[telegram_bot] tg={tg_id} emp={user_id} role={role} "
            f"q='{question[:60]}'"
        )

        await update.message.reply_text("⏳ جاري المعالجة...")

        try:
            result = await orch_process(
                question=question,
                tenant_id=tenant_id,
                user_id=user_id,
                role=role,
                department=department,
                extra_context={
                    "employee_db_id": employee_db_id,
                    "telegram_id": tg_id,
                },
            )
            reply = _format_answer(result)

            # إذا نُفِّذ ACTION → إشعار تأكيد
            meta = result.get("metadata", {})
            if result.get("intent") == "ACTION" and meta.get("executed"):
                record = meta.get("record", {})
                wo_num = record.get("work_order_number", "?")
                await send_notification(
                    user_id=tg_id,
                    message=f"✅ تم إنشاء أمر العمل **{wo_num}** بنجاح.",
                    related_id=wo_num,
                    related_type="work_order",
                    channel="telegram",
                    tenant_id=tenant_id,
                    employee_id=employee_db_id,
                )

        except Exception as exc:
            logger.error(f"[telegram_bot] error: {exc}")
            reply = f"❌ خطأ: {exc}"

        await update.message.reply_text(reply, parse_mode="Markdown")

    # ── بناء التطبيق وتشغيله ─────────────────────────────────────────────
    app = ApplicationBuilder().token(_TOKEN).build()
    app.add_handler(CommandHandler("start",    start_cmd))
    app.add_handler(CommandHandler("register", register_cmd))
    app.add_handler(CommandHandler("profile",  profile_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    # بدء حلقة الإشعارات في الخلفية
    asyncio.create_task(start_notification_loop(interval_seconds=60))

    logger.info(f"[telegram_bot] starting — tenant={tenant_id}")
    await app.run_polling()


# ─────────────────────────────────────────────────────────────────────────────
# تعيين أدوار النظام لأدوار التيليقرام
# ─────────────────────────────────────────────────────────────────────────────

def _map_role(db_role: str) -> str:
    """
    يحوِّل role من قاعدة البيانات (النص الحر) إلى role نظام RBAC.
    يستخدمه handle_message لتحديد صلاحيات المستخدم.
    """
    r = (db_role or "").lower()
    if any(x in r for x in ["مدير عام", "general manager", "gm"]):
        return "gm"
    if any(x in r for x in ["مدير", "director", "رئيس قسم", "dept_head", "head"]):
        return "dept_head"
    if any(x in r for x in ["مشرف", "supervisor", "رئيس فريق", "team lead"]):
        return "supervisor"
    if any(x in r for x in ["مهندس", "محاسب", "موظف", "engineer", "technician", "staff"]):
        return "employee"
    if any(x in r for x in ["تخطيط", "planning"]):
        return "planning"
    return "employee"  # افتراضي آمن

