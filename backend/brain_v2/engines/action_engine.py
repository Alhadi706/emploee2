"""
brain_v2/engines/action_engine.py
يكتشف الأوامر (أنشئ / عدّل / كلّف) وينفّذها مباشرة في DB مع أوديت كامل.
- INSERT في work_orders يُنفَّذ فوراً ويعيد رقم الأمر.
- عمليات أخرى تعيد proposal للمراجعة.
"""
from __future__ import annotations

import json
import logging
import os
import re
import time
from datetime import date
from typing import Any

import asyncpg

from ..utils.groq_client import call_groq
from ..security.audit_logger import log_event

logger = logging.getLogger("brain_v2.action_engine")

_DB_CONFIG = {
    "host":     os.getenv("DB_HOST", "localhost"),
    "port":     int(os.getenv("DB_PORT", "5433")),
    "database": os.getenv("DB_NAME", "digital_employees"),
    "user":     os.getenv("DB_USER", "digital"),
    "password": os.getenv("DB_PASSWORD", "DigitalPass2026!"),
}

_EXTRACT_SYSTEM = """\
أنت محرك استخراج أوامر لنظام ERP. مهمتك:
1. اقرأ طلب المستخدم واستخرج العملية المطلوبة.
2. أعد JSON فقط بهذا الشكل:
{
  "operation": "insert|update|skip",
  "table": "workspace.work_orders",
  "data": {
    "title": "عنوان إنجليزي مختصر",
    "title_ar": "عنوان بالعربية",
    "work_type": "maintenance|inspection|repair|installation",
    "priority": "low|medium|high|critical",
    "asset_name": "اسم الأصل أو null",
    "description": "وصف تفصيلي"
  },
  "reason": "ملخص قصير للعملية"
}
3. إذا كان الطلب غامضاً أو لا يمثل إجراءً واضحاً، أعد operation=skip.
4. الجداول المسموح بالإدراج فيها: workspace.work_orders فقط.
5. لا تسمح بـ DELETE أو DROP تحت أي ظرف.
لا تضف أي نص خارج JSON.
"""

_ALLOWED = {"workspace.employees", "workspace.work_orders", "workspace.maintenance_records"}


async def _next_wo_number(conn: asyncpg.Connection) -> tuple[int, str]:
    """يأخذ القيمة التالية من تسلسل الـ id ويبني رقم الأمر."""
    row = await conn.fetchrow("SELECT NEXTVAL('workspace.work_orders_id_seq') AS n")
    n = int(row["n"])
    return n, f"WO-{date.today().year}-{n:04d}"


async def _execute_work_order(
    data: dict,
    user_id: str,
) -> dict:
    """ينفّذ INSERT في workspace.work_orders ويعيد السجل المُنشأ."""
    conn = await asyncpg.connect(**_DB_CONFIG, command_timeout=10)
    try:
        wo_id, wo_number = await _next_wo_number(conn)
        row = await conn.fetchrow(
            """
            INSERT INTO workspace.work_orders
              (id, work_order_number, title, title_ar,
               work_type, priority, status,
               asset_name, description,
               created_by, created_at, updated_at)
            VALUES
              ($1, $2, $3, $4, $5, $6, 'open', $7, $8, $9, NOW(), NOW())
            RETURNING id, work_order_number, title, status, priority, created_at
            """,
            wo_id,
            wo_number,
            data.get("title", "Maintenance Work Order"),
            data.get("title_ar", data.get("title", "أمر صيانة")),
            data.get("work_type", "maintenance"),
            data.get("priority", "medium"),
            data.get("asset_name") or None,
            data.get("description") or None,
            user_id,
        )
        return dict(row)
    finally:
        await conn.close()


_WO_CREATE_TRIGGERS = [
    "افتح", "أنشئ", "انشئ", "أضف", "سجل", "سجّل", "ابدأ", "أرسل", "ارسل", "create", "open",
]
_PRIORITY_MAP = {
    "عاجل": "high", "عاجلة": "high", "طارئ": "critical", "طارئة": "critical",
    "حرج": "critical", "حرجة": "critical", "critical": "critical", "urgent": "high",
    "منخفض": "low", "منخفضة": "low", "low": "low",
    "عالي": "high", "high": "high",
}
_WORK_TYPE_MAP = {
    "صيانة": "maintenance", "maintenance": "maintenance",
    "فحص": "inspection", "inspection": "inspection",
    "إصلاح": "repair", "repair": "repair",
    "تركيب": "installation", "installation": "installation",
}


def _template_extract_wo(question: str) -> dict | None:
    """
    يستخرج بيانات أمر العمل من الجملة مباشرة بدون LLM.
    يعيد None إذا لم يتعرف على النمط.
    """
    q = question.strip()
    q_lower = q.lower()

    # تحقق أن الطلب هو إنشاء أمر عمل
    is_wo = (
        any(t in q_lower for t in ["أمر صيانة", "أمر عمل", "work order", "طلب صيانة", "طلب عمل"])
        or (any(t in q_lower for t in _WO_CREATE_TRIGGERS) and any(t in q_lower for t in ["صيانة", "فحص", "إصلاح", "maintenance", "repair"]))
    )
    if not is_wo:
        return None

    # استخرج الأولوية
    priority = "medium"
    for kw, pval in _PRIORITY_MAP.items():
        if kw in q_lower:
            priority = pval
            break

    # استخرج نوع العمل
    work_type = "maintenance"
    for kw, wval in _WORK_TYPE_MAP.items():
        if kw in q_lower:
            work_type = wval
            break

    # استخرج اسم الأصل (الكلمات بعد حرف الجر "للـ" أو "لـ" أو "على")
    asset_name = None
    for prep in ["للـ", "لل", " لـ", " ل ", " على ", " لأصل ", "for the ", "for "]:
        idx = q.find(prep)
        if idx != -1:
            after = q[idx + len(prep):].strip()
            # خذ أول 4 كلمات كاسم الأصل
            asset_name = " ".join(after.split()[:4]).rstrip(".,،")
            break

    # بناء العنوان من أول 8 كلمات
    title_ar = " ".join(q.split()[:8])
    title = f"Work Order: {title_ar}"

    return {
        "operation": "insert",
        "table": "workspace.work_orders",
        "data": {
            "title": title,
            "title_ar": title_ar,
            "work_type": work_type,
            "priority": priority,
            "asset_name": asset_name,
            "description": q,
        },
        "reason": "template extraction (no LLM)",
    }


async def run(
    question: str,
    *,
    tenant_id: str,
    user_id: str,
    role: str,
) -> dict[str, Any]:
    """
    يعيد: {answer, proposal, executed, record, sql, source}
    - executed=True → تم INSERT فعلاً + رقم الأمر في record
    - executed=False → proposal فقط (يحتاج تأكيداً)
    """
    t0 = time.monotonic()

    # ─── 1. استخراج العملية من النص — template أولاً ثم LLM ───
    proposal = _template_extract_wo(question)
    if proposal:
        logger.info(f"[action_engine] template extracted: {proposal['data'].get('title_ar', '')[:60]}")
    else:
        try:
            raw = await call_groq(
                f"طلب المستخدم: {question}",
                system=_EXTRACT_SYSTEM,
                temperature=0.0,
                max_tokens=512,
            )
            match = re.search(r"\{.*\}", raw, re.DOTALL)
            if not match:
                raise ValueError(f"No JSON in LLM response: {raw[:120]}")
            proposal = json.loads(match.group())
        except Exception as e:
            logger.warning(f"[action_engine] extraction failed: {e}")
            return {
                "answer": "لم أتمكن من فهم الإجراء المطلوب. يرجى توضيح العملية.",
                "proposal": None,
                "executed": False,
                "record":   None,
                "sql":      "",
                "source":   "action",
            }

    op    = proposal.get("operation", "skip")
    table = proposal.get("table", "")

    if op == "skip":
        return {
            "answer":   "لم أتبين إجراءً محدداً في طلبك. هل تقصد استعلاماً؟",
            "proposal": None,
            "executed": False,
            "record":   None,
            "sql":      "",
            "source":   "action",
        }

    if table not in _ALLOWED:
        return {
            "answer":   f"الجدول '{table}' غير مسموح بالكتابة إليه.",
            "proposal": None,
            "executed": False,
            "record":   None,
            "sql":      "",
            "source":   "action",
        }

    # ─── 2. تنفيذ INSERT لأوامر العمل ───
    if op == "insert" and table == "workspace.work_orders":
        try:
            record = await _execute_work_order(proposal.get("data", {}), user_id)
        except Exception as e:
            logger.error(f"[action_engine] INSERT failed: {e}")
            return {
                "answer":   f"فشل إنشاء أمر العمل: {e}",
                "proposal": proposal,
                "executed": False,
                "record":   None,
                "sql":      "",
                "source":   "action",
            }

        wo_num = record.get("work_order_number", "?")

        await log_event(
            entity_type=table,
            entity_id=str(record.get("id", "?")),
            action="EXECUTED_INSERT",
            user_id=user_id,
            payload={"proposal": proposal, "record": record},
        )

        ms     = int((time.monotonic() - t0) * 1000)
        answer = (
            f"✅ تم فتح أمر العمل بنجاح\n"
            f"• رقم الأمر: **{wo_num}**\n"
            f"• العنوان: {record.get('title', '')}\n"
            f"• الحالة: {record.get('status', 'open')}\n"
            f"• الأولوية: {record.get('priority', '')}\n"
            f"• وقت الإنشاء: {record.get('created_at', '')}\n"
            f"• الزمن: {ms}ms"
        )
        return {
            "answer":   answer,
            "proposal": proposal,
            "executed": True,
            "record":   record,
            "sql":      f"INSERT INTO workspace.work_orders → {wo_num}",
            "count":    1,
            "source":   "action",
        }

    # ─── 3. عمليات أخرى: اقتراح يحتاج تأكيداً ───
    await log_event(
        entity_type=table,
        entity_id="proposed",
        action=f"PROPOSED_{op.upper()}",
        user_id=user_id,
        payload=proposal,
    )
    reason = proposal.get("reason", op)
    return {
        "answer": (
            f"تم اقتراح العملية التالية — يحتاج تأكيداً:\n"
            f"• الإجراء: {op.upper()}\n"
            f"• الجدول: {table}\n"
            f"• التفاصيل: {reason}"
        ),
        "proposal":              proposal,
        "executed":              False,
        "record":                None,
        "sql":                   "",
        "requires_confirmation": True,
        "source":                "action",
    }
