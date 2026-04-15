"""
brain_v2/engines/analyze_engine.py
يجلب بيانات متعددة ويطلب من Groq تحليلاً مع توصيات.
"""
from __future__ import annotations

import logging
from typing import Any

from ..utils.groq_client import call_groq
from ..utils.sql_executor import run_select

logger = logging.getLogger("brain_v2.analyze_engine")

_ANALYZE_SYSTEM = """\
أنت محلل بيانات خبير لنظام إدارة حكومي. لديك بيانات من قاعدة البيانات.
مهمتك:
1. حلّل البيانات المُعطاة بدقة.
2. اكتشف الأنماط والاتجاهات والشواذات.
3. قارن بين الفئات أو الفترات إذا كان ذلك ممكناً.
4. قدّم 2-3 توصيات عملية قابلة للتنفيذ.
5. استند فقط على البيانات — لا تُهلوس أو تتخيل أرقاماً.
أجب بالعربية بأسلوب مهني ومنظم.
"""


async def run(
    question: str,
    *,
    tenant_id: str,
    role: str,
) -> dict[str, Any]:
    """يعيد: {answer, data_sources, source}"""

    # جمع بيانات متعددة لإثراء التحليل
    data_parts: list[str] = []
    all_data: dict[str, Any] = {}

    # موظفون — توزيع على الأقسام
    try:
        emp = await run_select(
            """
            SELECT department, COUNT(*) as count, AVG(salary) as avg_salary
            FROM workspace.employees
            GROUP BY department
            ORDER BY count DESC
            LIMIT 10
            """,
            tenant_id=tenant_id,
        )
        if emp:
            data_parts.append(f"توزيع الموظفين على الأقسام:\n{emp}")
            all_data["employees_by_dept"] = emp
    except Exception as e:
        logger.debug(f"[analyze] employees query failed: {e}")

    # مشاريع — حسب الحالة
    try:
        proj = await run_select(
            """
            SELECT status, COUNT(*) as count
            FROM workspace.projects
            GROUP BY status
            ORDER BY count DESC
            """,
            tenant_id=tenant_id,
        )
        if proj:
            data_parts.append(f"توزيع المشاريع حسب الحالة:\n{proj}")
            all_data["projects_by_status"] = proj
    except Exception as e:
        logger.debug(f"[analyze] projects query failed: {e}")

    # أوامر العمل المفتوحة
    try:
        wo = await run_select(
            """
            SELECT priority, COUNT(*) as count
            FROM workspace.work_orders
            WHERE status IN ('open', 'in_progress')
            GROUP BY priority
            ORDER BY count DESC
            """,
            tenant_id=None,
        )
        if wo:
            data_parts.append(f"أوامر العمل النشطة حسب الأولوية:\n{wo}")
            all_data["work_orders_open"] = wo
    except Exception as e:
        logger.debug(f"[analyze] work_orders query failed: {e}")

    if not data_parts:
        return {
            "answer": "لا توجد بيانات كافية للتحليل حالياً.",
            "data_sources": {}, "source": "analyze",
        }

    prompt = f"السؤال: {question}\n\n" + "\n\n".join(data_parts)

    try:
        answer = await call_groq(prompt, system=_ANALYZE_SYSTEM, max_tokens=1024)
    except Exception as e:
        logger.warning(f"[analyze] Groq failed: {e}")
        answer = "تعذر إنتاج التحليل. البيانات متوفرة لكن خدمة LLM غير متاحة."

    return {
        "answer":       answer,
        "data_sources": all_data,
        "source":       "analyze",
    }
