"""
brain_v2/memory/few_shot_loader.py
يحمل آخر 5 أمثلة ناجحة من conversation_history لتحسين الـ prompt.
"""
from __future__ import annotations

import asyncpg
import logging
import os

logger = logging.getLogger("brain_v2.few_shot")

_DB_CONFIG = {
    "host":     os.getenv("DB_HOST", "localhost"),
    "port":     int(os.getenv("DB_PORT", "5433")),
    "database": os.getenv("DB_NAME", "digital_employees"),
    "user":     os.getenv("DB_USER", "digital"),
    "password": os.getenv("DB_PASSWORD", "DigitalPass2026!"),
}


async def load_few_shots(tenant_id: str, limit: int = 5) -> str:
    """
    يعيد نصاً يحتوي على أمثلة سؤال/إجابة ناجحة للمستأجر.
    يستخدم في prompt المحركات لتحسين دقة الإجابات.
    """
    try:
        conn = await asyncpg.connect(**_DB_CONFIG, command_timeout=5)
        try:
            rows = await conn.fetch(
                """
                SELECT user_question, ai_response, generated_sql
                FROM workspace.conversation_history
                WHERE tenant_id = $1
                  AND sql_success = true
                  AND confidence >= 0.8
                  AND ai_response IS NOT NULL
                  AND length(ai_response) > 10
                ORDER BY created_at DESC
                LIMIT $2
                """,
                tenant_id,
                limit,
            )
        finally:
            await conn.close()

        if not rows:
            return ""

        lines = ["--- أمثلة من محادثات سابقة ناجحة ---"]
        for i, row in enumerate(rows, 1):
            lines.append(f"\nمثال {i}:")
            lines.append(f"  السؤال: {row['user_question']}")
            if row["generated_sql"]:
                lines.append(f"  SQL: {row['generated_sql'][:120]}")
            lines.append(f"  الإجابة: {str(row['ai_response'])[:200]}")
        lines.append("--- نهاية الأمثلة ---\n")

        result = "\n".join(lines)
        logger.debug(f"[few_shot] loaded {len(rows)} examples for tenant={tenant_id}")
        return result

    except Exception as exc:
        logger.warning(f"[few_shot] failed (non-fatal): {exc}")
        return ""
