"""
brain_v2/utils/schema_loader.py
يقرأ schema قاعدة البيانات ديناميكياً من information_schema.

الميزات:
- كل الجداول والأعمدة في schema 'workspace'
- اكتشاف العلاقات من المفاتيح الخارجية الحقيقية + heuristic أسماء الأعمدة (*_id)
- TTL = 600 ثانية (10 دقائق) — يُحدَّث تلقائياً في الخلفية
- دعم التحديث اليدوي عبر force_refresh()
"""
from __future__ import annotations

import asyncio
import asyncpg
import logging
import os
import time
from typing import Any

logger = logging.getLogger("brain_v2.schema_loader")

_DB_CONFIG = {
    "host":     os.getenv("DB_HOST", "localhost"),
    "port":     int(os.getenv("DB_PORT", "5433")),
    "database": os.getenv("DB_NAME", "digital_employees"),
    "user":     os.getenv("DB_USER", "digital"),
    "password": os.getenv("DB_PASSWORD", "DigitalPass2026!"),
}

CACHE_TTL = 600  # 10 دقائق

# ── الحالة الداخلية ──────────────────────────────────────────────────────────
_state: dict[str, Any] = {
    "tables":        {},   # {table_name: {columns, column_types, has_tenant_id}}
    "relationships": [],   # [{from_table, from_col, to_table, to_col, source}]
    "loaded_at":     0.0,
    "text":          "",
}
_lock = asyncio.Lock()


# ─────────────────────────────────────────────────────────────────────────────
# القراءة من قاعدة البيانات
# ─────────────────────────────────────────────────────────────────────────────

async def _load_from_db() -> None:
    """يقرأ كل الجداول والأعمدة والعلاقات من information_schema ويحدّث _state."""
    conn = await asyncpg.connect(**_DB_CONFIG, command_timeout=15)
    try:
        # ── 1. الأعمدة ────────────────────────────────────────────────────
        col_rows = await conn.fetch("""
            SELECT table_name, column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = 'workspace'
            ORDER BY table_name, ordinal_position
        """)

        tables: dict[str, dict] = {}
        for row in col_rows:
            tbl = row["table_name"]
            if tbl not in tables:
                tables[tbl] = {"columns": [], "column_types": {}, "has_tenant_id": False}
            tables[tbl]["columns"].append(row["column_name"])
            tables[tbl]["column_types"][row["column_name"]] = row["data_type"]
            if row["column_name"] == "tenant_id":
                tables[tbl]["has_tenant_id"] = True

        # ── 2. المفاتيح الخارجية الحقيقية (FK constraints) ───────────────
        fk_rows = await conn.fetch("""
            SELECT
                kcu.table_name  AS from_table,
                kcu.column_name AS from_col,
                ccu.table_name  AS to_table,
                ccu.column_name AS to_col
            FROM information_schema.referential_constraints rc
            JOIN information_schema.key_column_usage kcu
                ON rc.constraint_name  = kcu.constraint_name
               AND rc.constraint_schema = kcu.table_schema
            JOIN information_schema.constraint_column_usage ccu
                ON rc.unique_constraint_name  = ccu.constraint_name
               AND rc.unique_constraint_schema = ccu.table_schema
            WHERE kcu.table_schema = 'workspace'
        """)

        relationships: list[dict] = []
        seen: set = set()

        for row in fk_rows:
            key = (row["from_table"], row["from_col"], row["to_table"])
            if key not in seen:
                seen.add(key)
                relationships.append({
                    "from_table": row["from_table"],
                    "from_col":   row["from_col"],
                    "to_table":   row["to_table"],
                    "to_col":     row["to_col"],
                    "source":     "fk_constraint",
                })

        # ── 3. heuristic: أعمدة تنتهي بـ _id بدون FK رسمي ────────────────
        for tbl, info in tables.items():
            for col in info["columns"]:
                if not col.endswith("_id") or col == "id":
                    continue
                stem = col[:-3]  # department_id → department
                target = None
                if stem in tables:
                    target = stem
                elif stem + "s" in tables:
                    target = stem + "s"
                elif stem + "es" in tables:
                    target = stem + "es"
                if target:
                    key = (tbl, col, target)
                    if key not in seen:
                        seen.add(key)
                        relationships.append({
                            "from_table": tbl,
                            "from_col":   col,
                            "to_table":   target,
                            "to_col":     "id",
                            "source":     "heuristic",
                        })

    finally:
        await conn.close()

    # ── 4. بناء نص الـ schema للـ prompt ─────────────────────────────────
    lines = [f"# Database Schema — workspace ({len(tables)} tables)", ""]
    for tbl in sorted(tables):
        info = tables[tbl]
        tenant_note = " [has tenant_id]" if info["has_tenant_id"] else ""
        lines.append(f"## workspace.{tbl}{tenant_note}")
        for col in info["columns"]:
            dtype = info["column_types"][col]
            lines.append(f"  - {col}: {dtype}")
        lines.append("")

    if relationships:
        lines.append("# Relationships")
        for rel in relationships:
            lines.append(
                f"  - workspace.{rel['from_table']}.{rel['from_col']}"
                f" → workspace.{rel['to_table']}.{rel['to_col']}"
                f"  ({rel['source']})"
            )

    _state["tables"]        = tables
    _state["relationships"] = relationships
    _state["loaded_at"]     = time.time()
    _state["text"]          = "\n".join(lines)

    logger.info(
        f"[schema_loader] loaded {len(tables)} tables, "
        f"{len(relationships)} relationships "
        f"({sum(1 for r in relationships if r['source']=='fk_constraint')} FK + "
        f"{sum(1 for r in relationships if r['source']=='heuristic')} heuristic)"
    )


# ─────────────────────────────────────────────────────────────────────────────
# API العام
# ─────────────────────────────────────────────────────────────────────────────

async def ensure_loaded() -> None:
    """يتحقق من أن الـ schema محمَّل وحديث (TTL 10 دقائق)."""
    if _state["loaded_at"] and (time.time() - _state["loaded_at"]) < CACHE_TTL:
        return
    async with _lock:
        # تحقق مرة أخرى بعد أخذ Lock (double-checked locking)
        if _state["loaded_at"] and (time.time() - _state["loaded_at"]) < CACHE_TTL:
            return
        try:
            await _load_from_db()
        except Exception as exc:
            logger.error(f"[schema_loader] refresh failed: {exc}")
            if not _state["loaded_at"]:
                raise  # فشل أول تحميل — أعد الخطأ


async def force_refresh() -> None:
    """يجبر إعادة القراءة من DB بغض النظر عن TTL."""
    async with _lock:
        try:
            await _load_from_db()
        except Exception as exc:
            logger.error(f"[schema_loader] force_refresh failed: {exc}")


# ── دوال sync (تستخدم الكاش الحالي بدون إعادة تحميل) ─────────────────────

def get_schema_text() -> str:
    """نص الـ schema المناسب لإدراجه في LLM prompt."""
    return _state.get("text") or "Schema not yet loaded."


def get_schema_dict() -> dict[str, dict]:
    """dict {table_name → {columns, column_types, has_tenant_id}}."""
    return _state.get("tables", {})


def get_table_names() -> list[str]:
    """قائمة بأسماء كل الجداول في workspace."""
    return list(_state.get("tables", {}).keys())


def get_relationships() -> list[dict]:
    """قائمة العلاقات المكتشَفة (FK + heuristic)."""
    return _state.get("relationships", [])


def get_joins_for_table(table: str) -> list[str]:
    """
    يعيد قائمة JOIN hints للـ table المحدد.
    مثال: ["LEFT JOIN workspace.departments d ON e.department_id = d.id"]
    """
    hints = []
    alias = table[0]  # اختصار أول حرف
    for rel in _state.get("relationships", []):
        if rel["from_table"] == table:
            to_alias = rel["to_table"][0] + "2"  # تجنب تعارض الاسم
            hints.append(
                f"LEFT JOIN workspace.{rel['to_table']} {to_alias} "
                f"ON {alias}.{rel['from_col']} = {to_alias}.{rel['to_col']}"
            )
    return hints


def schema_age_seconds() -> float:
    """عمر الكاش الحالي بالثواني."""
    if not _state["loaded_at"]:
        return float("inf")
    return time.time() - _state["loaded_at"]


# ── دالة التوافق مع الكود القديم ──────────────────────────────────────────

async def get_schema() -> str:
    """توافق مع الاستدعاءات القديمة — مكافئ لـ ensure_loaded() + get_schema_text()."""
    await ensure_loaded()
    return get_schema_text()

