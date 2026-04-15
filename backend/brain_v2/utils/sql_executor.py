"""
brain_v2/utils/sql_executor.py
ينفذ SQL بأمان (SELECT فقط) مع timeout ويعيد النتائج list[dict].
"""
from __future__ import annotations

import asyncpg
import logging
import os
import re
from datetime import date, datetime
from decimal import Decimal
from typing import Any

logger = logging.getLogger("brain_v2.sql_executor")

_DB_CONFIG = {
    "host":     os.getenv("DB_HOST", "localhost"),
    "port":     int(os.getenv("DB_PORT", "5433")),
    "database": os.getenv("DB_NAME", "digital_employees"),
    "user":     os.getenv("DB_USER", "digital"),
    "password": os.getenv("DB_PASSWORD", "DigitalPass2026!"),
}

_BLOCKED = re.compile(
    r"\b(insert|update|delete|drop|alter|create|truncate|grant|revoke|execute|copy)\b",
    re.IGNORECASE,
)
_TIMEOUT = float(os.getenv("SQL_TIMEOUT", "15"))


def _serialize(v: Any) -> Any:
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, memoryview):
        return "<binary>"
    return v


def _table_has_tenant(sql: str) -> bool:
    """
    يفحص schema الحي (من schema_loader) هل الجداول المذكورة في SQL
    تحتوي على عمود tenant_id. يستخدم الكاش المحمَّل — لا يتصل بـ DB.
    """
    try:
        from brain_v2.utils.schema_loader import get_schema_dict
        schema = get_schema_dict()
        if not schema:
            return True   # إذا لم يُحمَّل schema بعد → افترض وجود tenant_id (آمن)
        # استخرج أسماء الجداول من SQL بشكل بسيط
        tables_in_sql = re.findall(r"workspace\.(\w+)", sql, re.IGNORECASE)
        if not tables_in_sql:
            return False
        # إذا أي جدول مذكور يملك tenant_id → نحقن
        return any(
            schema.get(tbl, {}).get("has_tenant_id", False)
            for tbl in tables_in_sql
        )
    except Exception:
        return True  # fallback آمن


def _inject_tenant(sql: str, tenant_id: str) -> str:
    """يحقن شرط tenant_id في استعلام SELECT — فقط إذا كان العمود موجوداً فعلاً."""
    if "tenant_id" in sql.lower():
        return sql   # الاستعلام يحتوي بالفعل على tenant_id
    if not _table_has_tenant(sql):
        return sql   # الجدول لا يملك عمود tenant_id → لا نحقن
    base = sql.rstrip(";").rstrip()
    lower = base.lower()
    # أدرج الشرط في WHERE الموجود
    where_match = re.search(r"\bwhere\b", lower)
    if where_match:
        idx = where_match.end()
        return base[:idx] + f" tenant_id = '{tenant_id}' AND " + base[idx:] + ";"
    # أدرج WHERE قبل GROUP/ORDER/LIMIT
    for kw in ("group by", "order by", "limit"):
        kw_match = re.search(r"\b" + re.escape(kw) + r"\b", lower)
        if kw_match:
            idx = kw_match.start()
            return base[:idx].rstrip() + f" WHERE tenant_id = '{tenant_id}' " + base[idx:] + ";"
    return base + f" WHERE tenant_id = '{tenant_id}';"


async def run_select(
    sql: str,
    *,
    tenant_id: str | None = None,
    max_rows: int = 200,
) -> list[dict]:
    """
    ينفذ استعلام SELECT ويعيد النتائج.
    - يرفض أي كلمة تعديلية.
    - يحقن tenant_id تلقائياً إذا كان الجدول يدعمه.
    """
    clean = re.sub(r"```(?:sql)?\n?", "", sql, flags=re.IGNORECASE).replace("```", "").strip()
    if ";" in clean:
        clean = clean.split(";")[0] + ";"

    if not clean.lower().lstrip().startswith("select"):
        raise ValueError(f"Only SELECT allowed, got: {clean[:80]}")
    if _BLOCKED.search(clean):
        raise ValueError(f"Blocked keyword in SQL: {clean[:80]}")

    if tenant_id:
        clean = _inject_tenant(clean, tenant_id)

    logger.info(f"[sql_executor] → {clean[:120]}")

    conn = await asyncpg.connect(**_DB_CONFIG, command_timeout=_TIMEOUT)
    try:
        rows = await conn.fetch(clean)
    finally:
        await conn.close()

    result = [
        {k: _serialize(v) for k, v in dict(row).items()}
        for row in rows[:max_rows]
    ]
    logger.info(f"[sql_executor] ← {len(result)} rows")
    return result
