"""
brain_v2/engines/summary_engine.py
يجمع KPIs الرئيسية ويطلب من Groq تلخيصاً شاملاً.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from ..utils.groq_client import call_groq
from ..utils.sql_executor import run_select

logger = logging.getLogger("brain_v2.summary_engine")

_SUMMARY_SYSTEM = """\
أنت مساعد تنفيذي يقدم ملخصاً يومياً للمدير.
لديك KPIs من النظام. قدّم ملخصاً منظماً يشمل:
- إجمالي الموظفين والمشاريع والأصول
- أبرز المشاريع النشطة
- أي تنبيهات مهمة
- توصية واحدة
الأسلوب: موجز، مهني، بالعربية.
"""


async def _count(sql: str, tenant_id: str | None) -> int:
    try:
        rows = await run_select(sql, tenant_id=tenant_id)
        if rows and len(rows[0]) == 1:
            val = list(rows[0].values())[0]
            return int(val) if val is not None else 0
        return len(rows)
    except Exception:
        return -1


async def run(
    question: str,
    *,
    tenant_id: str,
    role: str,
) -> dict[str, Any]:
    """يعيد: {answer, kpis, source}"""

    # اجمع KPIs بشكل متوازٍ
    results = await asyncio.gather(
        _count("SELECT COUNT(*) FROM workspace.employees", tenant_id),
        _count("SELECT COUNT(*) FROM workspace.projects", tenant_id),
        _count("SELECT COUNT(*) FROM workspace.assets WHERE deleted_at IS NULL", None),
        _count("SELECT COUNT(*) FROM workspace.work_orders WHERE status != 'completed'", None),
        _count(
            "SELECT COUNT(*) FROM workspace.projects WHERE status = 'active'",
            tenant_id,
        ),
        return_exceptions=False,
    )

    emp_total, proj_total, asset_total, wo_open, proj_active = results

    # أبرز المشاريع النشطة
    try:
        active_projs = await run_select(
            """
            SELECT name, status, budget, location_name
            FROM workspace.projects
            WHERE status = 'active'
            LIMIT 5
            """,
            tenant_id=tenant_id,
        )
    except Exception:
        active_projs = []

    kpis = {
        "employees":      emp_total,
        "projects_total": proj_total,
        "projects_active": proj_active,
        "assets":         asset_total,
        "work_orders_open": wo_open,
    }

    prompt = (
        f"السؤال: {question}\n\n"
        f"KPIs:\n{kpis}\n\n"
        f"المشاريع النشطة:\n{active_projs}"
    )

    try:
        answer = await call_groq(prompt, system=_SUMMARY_SYSTEM, max_tokens=768)
    except Exception as e:
        logger.warning(f"[summary] Groq failed: {e}")
        answer = (
            f"ملخص النظام:\n"
            f"• الموظفون: {emp_total}\n"
            f"• المشاريع: {proj_total} (نشط: {proj_active})\n"
            f"• الأصول: {asset_total}\n"
            f"• أوامر العمل المفتوحة: {wo_open}"
        )

    return {"answer": answer, "kpis": kpis, "source": "summary"}
