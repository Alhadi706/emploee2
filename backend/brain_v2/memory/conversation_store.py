"""
brain_v2/memory/conversation_store.py
يقرأ ويكتب conversation_history في workspace.
"""
from __future__ import annotations

import asyncpg
import json
import logging
import os
from datetime import datetime
from typing import Any

logger = logging.getLogger("brain_v2.conversation_store")

_DB_CONFIG = {
    "host":     os.getenv("DB_HOST", "localhost"),
    "port":     int(os.getenv("DB_PORT", "5433")),
    "database": os.getenv("DB_NAME", "digital_employees"),
    "user":     os.getenv("DB_USER", "digital"),
    "password": os.getenv("DB_PASSWORD", "DigitalPass2026!"),
}


async def get_history(
    session_id: str,
    *,
    limit: int = 5,
) -> list[dict]:
    """يعيد آخر N تبادلات في الجلسة."""
    try:
        conn = await asyncpg.connect(**_DB_CONFIG, command_timeout=5)
        try:
            rows = await conn.fetch(
                """
                SELECT user_question, ai_response, mode, generated_sql, confidence
                FROM workspace.conversation_history
                WHERE session_id = $1
                ORDER BY created_at DESC
                LIMIT $2
                """,
                session_id,
                limit,
            )
        finally:
            await conn.close()
        return [dict(r) for r in reversed(rows)]
    except Exception as exc:
        logger.warning(f"[conv_store] get_history failed: {exc}")
        return []


async def save_turn(
    *,
    session_id: str,
    user_id: str,
    tenant_id: str,
    question: str,
    answer: str,
    mode: str = "brain_v2",
    sql: str = "",
    sql_success: bool = True,
    confidence: float = 0.9,
    processing_time_ms: int = 0,
    metadata: dict[str, Any] | None = None,
) -> None:
    """يحفظ تبادلاً في conversation_history."""
    try:
        conn = await asyncpg.connect(**_DB_CONFIG, command_timeout=5)
        try:
            await conn.execute(
                """
                INSERT INTO workspace.conversation_history
                  (session_id, user_id, tenant_id,
                   user_question, ai_response, mode,
                   generated_sql, sql_success, confidence,
                   processing_time_ms, from_cache, metadata, created_at)
                VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13)
                """,
                session_id,
                str(user_id),
                str(tenant_id),
                question,
                answer,
                mode,
                sql,
                sql_success,
                confidence,
                processing_time_ms,
                False,
                json.dumps(metadata or {}),
                datetime.utcnow(),
            )
        finally:
            await conn.close()
        logger.debug(f"[conv_store] turn saved session={session_id}")
    except Exception as exc:
        logger.warning(f"[conv_store] save_turn failed (non-fatal): {exc}")
