"""
brain_v2/utils/response_cache.py
كاش دلالي للردود — يتجنب استدعاء LLM أو DB للأسئلة المتشابهة.

آلية العمل:
1. تطبيع السؤال (إزالة مسافات، حروف تشكيل، بدائل شائعة)
2. Exact hash lookup (فوري)
3. Token-overlap similarity >= 80% → اعتبارها نفس السؤال
4. TTL: 10 دقائق (البيانات تتغير)

أمثلة على التشابه الدلالي:
  "كم عدد الموظفين؟" ≡ "كو عدد الموظفين" ≡ "كم عدد الموظفين لديك"
"""
from __future__ import annotations

import hashlib
import re
import time
import logging
from typing import Any, Optional

logger = logging.getLogger("brain_v2.cache")

_CACHE_TTL_SECONDS = 600   # 10 دقائق
_MAX_CACHE_SIZE    = 500   # أقصى عدد من الأسئلة المحفوظة

# {normalized_key: {"result": dict, "expires_at": float}}
_store: dict[str, dict] = {}


# ── تطبيع السؤال ─────────────────────────────────────────────────────────────
_TASHKEEL = re.compile(r'[\u064b-\u065f\u0670]')  # حركات العربية
_PUNCT    = re.compile(r'[؟?!\.,،:;]')

_NORMALIZATIONS = [
    # أخطاء إملائية شائعة ↔ كلمة صحيحة
    (r'\bكو\b', 'كم'),
    (r'\bيلا\b', 'قائمة'),
    (r'\bعندنا\b', 'لدينا'),
    (r'\bلدينا\b', 'في النظام'),
    (r'\bاعطني\b', 'أظهر'),
    (r'\bاعرض\b', 'أظهر'),
    (r'\bاظهر\b', 'أظهر'),
    (r'\bhow many\b', 'كم'),
    (r'\bshow me\b', 'أظهر'),
    (r'\ball\b', 'قائمة'),
]


def _normalize(question: str) -> str:
    q = question.strip().lower()
    q = _TASHKEEL.sub('', q)       # إزالة التشكيل
    q = _PUNCT.sub('', q)           # إزالة علامات الترقيم
    q = re.sub(r'\s+', ' ', q)     # مسافات متعددة → واحدة
    for pat, rep in _NORMALIZATIONS:
        q = re.sub(pat, rep, q, flags=re.IGNORECASE)
    return q.strip()


def _cache_key(normalized: str) -> str:
    return hashlib.md5(normalized.encode()).hexdigest()


def _token_overlap(a: str, b: str) -> float:
    """نسبة التشابه بين سؤالين بناءً على الكلمات المشتركة."""
    ta = set(a.split())
    tb = set(b.split())
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / max(len(ta), len(tb))


# ── واجهة الكاش ──────────────────────────────────────────────────────────────
def get(question: str) -> Optional[dict]:
    """ابحث عن رد مخزَّن للسؤال. يعيد None إذا لم يوجد أو انتهت صلاحيته."""
    now = time.time()
    norm = _normalize(question)
    key  = _cache_key(norm)

    # 1. Exact match
    entry = _store.get(key)
    if entry and entry["expires_at"] > now:
        logger.info(f"[cache] HIT (exact): {question[:50]}")
        return entry["result"]

    # 2. Fuzzy match (token overlap ≥ 80%)
    for stored_key, entry in list(_store.items()):
        if entry["expires_at"] < now:
            continue
        overlap = _token_overlap(norm, entry["norm"])
        if overlap >= 0.80:
            logger.info(f"[cache] HIT (fuzzy {overlap:.0%}): {question[:50]}")
            return entry["result"]

    return None


def put(question: str, result: dict) -> None:
    """احفظ نتيجة سؤال في الكاش."""
    norm = _normalize(question)
    key  = _cache_key(norm)

    # تنظيف الكاش إذا وصل للحد الأقصى
    if len(_store) >= _MAX_CACHE_SIZE:
        # احذف الأقدم 10%
        sorted_keys = sorted(_store, key=lambda k: _store[k]["expires_at"])
        for old_key in sorted_keys[:_MAX_CACHE_SIZE // 10]:
            _store.pop(old_key, None)

    _store[key] = {
        "result":     result,
        "norm":       norm,
        "expires_at": time.time() + _CACHE_TTL_SECONDS,
    }
    logger.info(f"[cache] STORED: {question[:50]} (TTL={_CACHE_TTL_SECONDS}s)")


def invalidate_all() -> None:
    """مسح الكاش بالكامل (عند تغيير البيانات مثل ACTION)."""
    _store.clear()
    logger.info("[cache] CLEARED all entries")


def stats() -> dict:
    now = time.time()
    active = sum(1 for e in _store.values() if e["expires_at"] > now)
    return {"total": len(_store), "active": active, "ttl_seconds": _CACHE_TTL_SECONDS}
