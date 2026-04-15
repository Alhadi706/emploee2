"""
brain_v2/orchestrator.py
المدخل الرئيسي لـ brain_v2:
  1. يصنف النية
  2. يحمّل few-shots
  3. يختار المحرك المناسب
  4. يجمع النتيجة
  5. يحفظ في conversation_history
  6. مهمة خلفية لتحديث schema كل 600 ثانية
"""
from __future__ import annotations

import asyncio
import logging
import time
import uuid
from typing import Any

from .intent_classifier import classify
from .memory.conversation_store import get_history, save_turn
from .memory.few_shot_loader import load_few_shots
from .utils.response_cache import get as cache_get, put as cache_put, invalidate_all as cache_invalidate
from .utils import schema_loader

logger = logging.getLogger("brain_v2.orchestrator")

# ── مهمة تحديث الـ Schema في الخلفية ────────────────────────────────────────
_schema_task: asyncio.Task | None = None


async def _schema_refresh_loop() -> None:
    """تُشغَّل مرة واحدة عند أول طلب — تُحدِّث schema كل CACHE_TTL ثانية."""
    try:
        await schema_loader.force_refresh()          # تحميل فوري أول مرة
        logger.info("[orchestrator] initial schema load done")
    except Exception as exc:
        logger.error(f"[orchestrator] initial schema load failed: {exc}")

    while True:
        await asyncio.sleep(schema_loader.CACHE_TTL)
        try:
            await schema_loader.force_refresh()
            logger.info("[orchestrator] schema auto-refreshed (background)")
        except Exception as exc:
            logger.error(f"[orchestrator] schema auto-refresh failed: {exc}")


async def process(
    *,
    question: str,
    tenant_id: str,
    user_id: str,
    role: str = "viewer",
    department: str | None = None,
    session_id: str | None = None,
    extra_context: dict | None = None,
) -> dict[str, Any]:
    """
    نقطة الدخول الموحدة.
    يعيد dict يحتوي على: answer, intent, source, count, sql, metadata
    """
    global _schema_task

    t0 = time.monotonic()
    session_id = session_id or str(uuid.uuid4())

    # ── بدء مهمة تحديث الـ schema إذا لم تكن تعمل ──────────────────────────
    if _schema_task is None or _schema_task.done():
        try:
            _schema_task = asyncio.create_task(_schema_refresh_loop())
            logger.info("[orchestrator] schema refresh background task started")
        except RuntimeError:
            pass  # خارج event loop — لا تشغيل في بيئة sync

    extra_context = extra_context or {}
    employee_db_id: int | None = extra_context.get("employee_db_id")

    logger.info(f"[orchestrator] question='{question[:60]}' tenant={tenant_id} role={role}")

    # ── كاش الردود (يتجاوز كل المعالجة للأسئلة المتشابهة) ────────────────
    cached = cache_get(question)
    if cached:
        cached["metadata"]["from_cache"] = True
        cached["metadata"]["total_ms"] = int((time.monotonic() - t0) * 1000)
        return cached

    # 1. تصنيف النية
    intent_result = await classify(question)
    intent = intent_result["intent"]

    # 2. تحميل few-shots للمحركات التي تحتاجها
    few_shot_ctx = await load_few_shots(tenant_id)

    # 3. اختيار المحرك وتشغيله
    engine_result: dict[str, Any] = {}

    if intent == "QUERY":
        from .engines.query_engine import run as query_run
        engine_result = await query_run(
            question,
            tenant_id=tenant_id,
            role=role,
            department=department,
            few_shot_context=few_shot_ctx,
            user_id=user_id,
            employee_db_id=employee_db_id,
        )

    elif intent == "ACTION":
        from .engines.action_engine import run as action_run
        engine_result = await action_run(
            question,
            tenant_id=tenant_id,
            user_id=user_id,
            role=role,
        )

    elif intent == "MONITOR":
        from .engines.monitor_engine import run as monitor_run
        engine_result = await monitor_run(
            question,
            tenant_id=tenant_id,
            role=role,
        )

    elif intent == "ANALYZE":
        from .engines.analyze_engine import run as analyze_run
        engine_result = await analyze_run(
            question,
            tenant_id=tenant_id,
            role=role,
        )

    elif intent == "SUMMARY":
        from .engines.summary_engine import run as summary_run
        engine_result = await summary_run(
            question,
            tenant_id=tenant_id,
            role=role,
        )

    elif intent == "HEALTH":
        from .engines.health_engine import run as health_run
        engine_result = await health_run(
            question,
            tenant_id=tenant_id,
            user_id=user_id,
            role=role,
        )

    elif intent == "GIS":
        from .engines.gis_engine import run as gis_run
        engine_result = await gis_run(
            question,
            tenant_id=tenant_id,
            role=role,
        )

    else:
        # fallback
        from .engines.query_engine import run as query_run
        engine_result = await query_run(
            question,
            tenant_id=tenant_id,
            role=role,
            department=department,
            few_shot_context=few_shot_ctx,
            user_id=user_id,
            employee_db_id=employee_db_id,
        )

    processing_ms = int((time.monotonic() - t0) * 1000)

    # 4. حفظ في conversation_history
    answer = engine_result.get("answer", "")
    await save_turn(
        session_id=session_id,
        user_id=user_id,
        tenant_id=tenant_id,
        question=question,
        answer=answer,
        mode=f"brain_v2_{intent.lower()}",
        sql=engine_result.get("sql", ""),
        sql_success=engine_result.get("source") not in ("error",),
        confidence=0.9,
        processing_time_ms=processing_ms,
        metadata={
            "intent": intent,
            "intent_confidence": intent_result.get("confidence"),
            "source": engine_result.get("source"),
        },
    )

    # 5. بناء الاستجابة النهائية — مسح الكاش عند ACTION (يغيّر البيانات)
    if intent == "ACTION" and engine_result.get("executed"):
        cache_invalidate()
        # كتابة إشعار في workspace.notifications لأي ACTION منفَّذ
        try:
            from .engines.notification_engine import send_notification
            wo_id = engine_result.get("record", {}).get("id") or engine_result.get("record", {}).get("number", "")
            await send_notification(
                user_id,
                answer,
                related_id=str(wo_id),
                related_type="work_order",
                channel="system",
                tenant_id=tenant_id,
                employee_id=employee_db_id,
            )
        except Exception as _notif_err:
            logger.warning(f"[orchestrator] notification write failed: {_notif_err}")
    extra: dict = {}
    for key in ("issues", "kpis", "assets", "record", "executed", "proposal", "data_sources", "alerts", "risks"):
        if key in engine_result:
            extra[key] = engine_result[key]

    result = {
        "answer":   answer,
        "intent":   intent,
        "source":   engine_result.get("source", "unknown"),
        "count":    engine_result.get("count", 0),
        "sql":      engine_result.get("sql", ""),
        "rows":     engine_result.get("rows", []),
        "metadata": {
            "intent_confidence": intent_result.get("confidence"),
            "intent_reason":     intent_result.get("reason"),
            "processing_ms":     processing_ms,
            "session_id":        session_id,
            "total_ms":          int((time.monotonic() - t0) * 1000),
            "from_cache":        False,
            **extra,
        },
    }

    # حفظ في الكاش (فقط ردود ناجحة)
    if engine_result.get("source") not in ("error", None) and answer:
        cache_put(question, result)

    return result
