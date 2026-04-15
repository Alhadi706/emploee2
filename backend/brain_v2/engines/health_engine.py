"""
brain_v2/engines/health_engine.py
يفحص جودة البيانات ويكتب نتائجه في workspace.audit_log.
"""
from __future__ import annotations

import logging
from typing import Any

from ..utils.sql_executor import run_select
from ..utils.groq_client import call_groq
from ..security.audit_logger import log_event

logger = logging.getLogger("brain_v2.health_engine")

_HEALTH_SYSTEM = """\
أنت مراجع جودة بيانات. لديك تقرير عن البيانات المفقودة أو الخاطئة في النظام.
قدّم:
1. ملخصاً لمشاكل الجودة المكتشفة
2. أولوية الإصلاح (عالية/متوسطة/منخفضة)
3. خطوات الإصلاح المقترحة
أجب بالعربية بأسلوب تقني واضح.
"""


async def run(
    question: str,
    *,
    tenant_id: str,
    user_id: str,
    role: str,
) -> dict[str, Any]:
    """يعيد: {answer, issues, source}"""

    issues: list[dict] = []

    checks = [
        {
            "name": "موظفون بدون قسم",
            "sql": "SELECT COUNT(*) as c FROM workspace.employees WHERE department IS NULL OR department = ''",
            "severity": "high",
        },
        {
            "name": "مشاريع بدون ميزانية",
            "sql": "SELECT COUNT(*) as c FROM workspace.projects WHERE budget IS NULL OR budget = 0",
            "severity": "medium",
        },
        {
            "name": "مشاريع بدون تاريخ بداية",
            "sql": "SELECT COUNT(*) as c FROM workspace.projects WHERE start_date IS NULL",
            "severity": "medium",
        },
        {
            "name": "أصول بدون اسم",
            "sql": "SELECT COUNT(*) as c FROM workspace.assets WHERE (asset_name IS NULL OR asset_name = '') AND deleted_at IS NULL",
            "severity": "low",
        },
        {
            "name": "أوامر عمل متأخرة",
            "sql": "SELECT COUNT(*) as c FROM workspace.work_orders WHERE due_date < CURRENT_DATE AND status != 'completed'",
            "severity": "high",
        },
    ]

    for check in checks:
        try:
            rows = await run_select(check["sql"], tenant_id=tenant_id)
            count = int(list(rows[0].values())[0]) if rows else 0
            if count > 0:
                issues.append({
                    "name":     check["name"],
                    "count":    count,
                    "severity": check["severity"],
                })
        except Exception as e:
            logger.debug(f"[health] check '{check['name']}' failed: {e}")

    # سجل نتيجة الفحص
    await log_event(
        entity_type="data_quality",
        entity_id="health_check",
        action="HEALTH_CHECK",
        user_id=user_id,
        payload={"issues_found": len(issues), "issues": issues},
    )

    if not issues:
        return {
            "answer": "لا توجد مشاكل في جودة البيانات حالياً. النظام في حالة جيدة.",
            "issues": [], "source": "health",
        }

    prompt = f"السؤال: {question}\n\nمشاكل الجودة المكتشفة:\n{issues}"
    try:
        answer = await call_groq(prompt, system=_HEALTH_SYSTEM, max_tokens=512)
    except Exception as e:
        logger.warning(f"[health] Groq failed: {e}")
        lines = [f"• {iss['name']}: {iss['count']} ({iss['severity']})" for iss in issues]
        answer = "مشاكل الجودة:\n" + "\n".join(lines)

    return {"answer": answer, "issues": issues, "source": "health"}
