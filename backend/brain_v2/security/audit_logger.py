"""
brain_v2/security/audit_logger.py
يسجل أي عملية مهمة في workspace.audit_log.
"""
from __future__ import annotations

import asyncpg
import json
import logging
import os
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger("brain_v2.audit")

_DB_CONFIG = {
    "host":     os.getenv("DB_HOST", "localhost"),
    "port":     int(os.getenv("DB_PORT", "5433")),
    "database": os.getenv("DB_NAME", "digital_employees"),
    "user":     os.getenv("DB_USER", "digital"),
    "password": os.getenv("DB_PASSWORD", "DigitalPass2026!"),
}


async def log_event(
    *,
    entity_type: str,
    entity_id: str,
    action: str,
    user_id: str,
    payload: dict[str, Any] | None = None,
) -> None:
    """
    يكتب سطراً في workspace.audit_log.
    لا يرفع exception — الفشل يُسجَّل فقط في logger.
    """
    try:
        conn = await asyncpg.connect(**_DB_CONFIG, command_timeout=5)
        try:
            await conn.execute(
                """
                INSERT INTO workspace.audit_log
                    (entity_type, entity_id, action, user_id, payload, created_at)
                VALUES ($1, $2, $3, $4, $5, $6)
                """,
                entity_type,
                str(entity_id),
                action,
                str(user_id),
                json.dumps(payload or {}),
                datetime.now(timezone.utc),
            )
        finally:
            await conn.close()
        logger.info(f"[audit] {action} on {entity_type}/{entity_id} by {user_id}")
    except Exception as exc:
        logger.warning(f"[audit] write failed (non-fatal): {exc}")
