"""
brain_v2/engines/monitor_engine.py
يقرأ early_warning_events و risk_alerts ويلخصها.
"""
from __future__ import annotations

import logging
from typing import Any

from ..utils.sql_executor import run_select
from ..utils.groq_client import call_groq

logger = logging.getLogger("brain_v2.monitor_engine")

_MONITOR_SYSTEM = """\
أنت نظام مراقبة ذكي. لديك تنبيهات ومخاطر من قاعدة البيانات.
لخّص الوضع الحالي بالعربية بوضوح:
- كم تنبيهاً نشطاً؟ ما مستوى الخطورة؟
- هل هناك مشاكل عاجلة تحتاج تدخلاً فورياً؟
- قدّم توصية واحدة واضحة.
استند فقط على البيانات المُعطاة، لا تُهلوس.
"""


async def run(
    question: str,
    *,
    tenant_id: str,
    role: str,
) -> dict[str, Any]:
    """يعيد: {answer, alerts, risks, count, source}"""

    # اجلب التنبيهات النشطة
    try:
        alerts = await run_select(
            """
            SELECT event_id, alert_type, severity, title, description,
                   created_at, resolved
            FROM workspace.early_warning_events
            WHERE resolved = false
            ORDER BY created_at DESC
            LIMIT 20
            """,
            tenant_id=tenant_id,
        )
    except Exception as e:
        logger.warning(f"[monitor_engine] early_warning_events failed: {e}")
        alerts = []

    # اجلب تنبيهات المخاطر
    try:
        risks = await run_select(
            """
            SELECT id, asset_id, severity, description, detected_date, resolved
            FROM workspace.risk_alerts
            WHERE resolved = false
            ORDER BY detected_date DESC
            LIMIT 20
            """,
            tenant_id=None,  # risk_alerts قد لا يحتوي tenant_id
        )
    except Exception as e:
        logger.warning(f"[monitor_engine] risk_alerts failed: {e}")
        risks = []

    total_alerts = len(alerts) + len(risks)

    if total_alerts == 0:
        return {
            "answer": "لا توجد تنبيهات أو مخاطر نشطة حالياً. النظام في وضع طبيعي.",
            "alerts": [], "risks": [], "count": 0, "source": "monitor",
        }

    data_text = (
        f"السؤال: {question}\n\n"
        f"التنبيهات النشطة ({len(alerts)}):\n{alerts}\n\n"
        f"تنبيهات المخاطر ({len(risks)}):\n{risks}"
    )

    try:
        answer = await call_groq(data_text, system=_MONITOR_SYSTEM, max_tokens=512)
    except Exception as e:
        logger.warning(f"[monitor_engine] Groq failed: {e}")
        answer = f"يوجد {total_alerts} تنبيه نشط يستحق المراجعة."

    return {
        "answer": answer,
        "alerts": alerts,
        "risks":  risks,
        "count":  total_alerts,
        "source": "monitor",
    }
