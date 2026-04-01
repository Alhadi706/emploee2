"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Phase 11A — Minimal Grounded Trend Engine
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

CRITICAL DESIGN CONSTRAINTS:
  - NO LLM involvement in trend derivation
  - ALL signals derived from workspace.operational_memory_trace ONLY
  - STRICT tenant_id isolation — never cross-tenant
  - Returns "unknown" when history is insufficient
  - Conservative thresholds — prefers "unknown" over wrong claim
  - NO simulation, NO ML, NO embeddings, NO invented numbers
  - NO broad "what-if" simulation (reserved for Phase 11B)

Pipeline position:
  orchestrator result
      → DecisionEngine.derive()           (Phase 10)
      → TrendEngine.derive_async()        (Phase 11A — this file)
      → prediction dict: result["prediction"]
      → API exposes result["prediction"]
      → LLM only phrases what is already derived here

Trend rules (deterministic, ordered by specificity):
  T0 — insufficient history (< MIN_TRACES)  → unknown
  T1 — all grounded rows_count = 0          → stable / persistent_no_data
  T2 — rows_count monotonically increasing  → increasing
  T3 — rows_count monotonically decreasing  → decreasing
  T4 — rows_count within low-variance band  → stable
  T5 — mixed / no clear pattern             → unknown

Confidence bands:
  low    — 3-4 qualifying traces
  medium — 5-9 qualifying traces
  high   — ≥ 10 qualifying traces

Data source:
  workspace.operational_memory_trace
  Column used: grounded_result_summary->>'rows_count' (JSONB extraction)

Isolation:
  Every query is scoped to tenant_id — hardcoded in SQL
  Cross-tenant lookup is structurally impossible.

LLM role:
  The LLM may ONLY phrase an already-derived prediction in natural Arabic.
  The LLM must NOT derive the trend. The phrases are templated here.

الإصدار: 1.0 — Phase 11A
التاريخ: 2026-03-30
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("brain.trend")

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Configuration constants
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

MIN_TRACES_FOR_TREND = 3      # conservative minimum before making ANY claim
TREND_WINDOW_DAYS = 7         # look back this many days
MAX_TRACES_FETCHED = 50       # cap to avoid memory pressure
LOW_VARIANCE_THRESHOLD = 0.10 # if σ/mean ≤ this → "stable"
MONOTONE_TOLERANCE = 0.05     # allow up to 5% single-step deviation for monotone test

# Intent categories that produce numeric rows_count — safe for trend derivation
TREND_ELIGIBLE_INTENTS = {
    "query",
    "spatial_query",
    "admin_request",
    "report",
    "alert_investigation",
}

# Intent categories that never produce stable numeric signals — always unknown
TREND_INELIGIBLE_INTENTS = {
    "action",
    "simulation",
    "prediction",
    "memory_query",
    "unknown",
}


class TrendEngine:
    """
    محرك الاتجاهات الأدنى — Phase 11A

    يشتق إشارات اتجاه قصيرة الأمد من سجلات التتبع الحقيقية فقط.
    لا تنبؤ بالأرقام. لا اختراع. لا نماذج لغوية.
    """

    def __init__(self, db_pool=None):
        self.db_pool = db_pool

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # Public API
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    async def derive_async(
        self,
        tenant_id: str,
        project_id: str,
        intent_type: str,
        asset_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        اشتق إشارة اتجاه مستندة إلى السجلات التاريخية.

        Parameters
        ----------
        tenant_id   : مُعرِّف المؤجر — يُستخدم لعزل البيانات دائماً
        project_id  : مُعرِّف المشروع
        intent_type : نوع النية من محرك النيات
        asset_type  : نوع الأصل (اختياري، يُضيّق النطاق إن وُجد)

        Returns
        -------
        {
            "insight":    str,   # وصف الاتجاه باللغة العربية
            "trend":      str,   # "increasing"|"decreasing"|"stable"|"unknown"
            "confidence": str,   # "low"|"medium"|"high"
            "basis":      list,  # الحقول التي قادت هذا الاستنتاج
            "engine":     str,   # "trend_engine_v1" — يُثبت أنه ليس LLM
            "grounded":   bool,  # دائماً True — مشتق من بيانات حقيقية
        }
        """
        if not self.db_pool:
            return self._unknown("db_pool_not_available", [])

        if not tenant_id or not project_id:
            return self._unknown("missing_tenant_or_project", [])

        # Guard: ineligible intent type
        intent_lower = (intent_type or "unknown").lower()
        if intent_lower in TREND_INELIGIBLE_INTENTS:
            return self._unknown(
                f"intent_ineligible_for_trend={intent_type}",
                [f"intent={intent_type}"],
            )

        # Fetch historical traces (tenant-scoped)
        try:
            counts, fetch_basis = await self._fetch_row_counts(
                tenant_id=tenant_id,
                project_id=project_id,
                intent_type=intent_type,
                asset_type=asset_type,
            )
        except Exception as exc:
            logger.warning(f"⚠️ [TREND] fetch failed: {exc}")
            return self._unknown(f"fetch_error:{exc}", [])

        return self._apply_rules(counts, fetch_basis, intent_type, asset_type)

    # Synchronous wrapper for unit testing (no async context needed)
    def derive_sync(
        self,
        counts: List[int],
        intent_type: str = "query",
        asset_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Synchronous rule application for testing without DB."""
        basis = [f"trace_count={len(counts)}", f"intent={intent_type}"]
        if asset_type:
            basis.append(f"asset_type={asset_type}")
        return self._apply_rules(counts, basis, intent_type, asset_type)

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # DB fetch (tenant-scoped — isolation is structural, not advisory)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    async def _fetch_row_counts(
        self,
        tenant_id: str,
        project_id: str,
        intent_type: str,
        asset_type: Optional[str],
    ) -> Tuple[List[int], List[str]]:
        """
        Fetch rows_count values from historical grounded traces, ordered oldest-first.

        Tenant isolation: tenant_id is always a required parameter binding — SQL
        structurally cannot return data from another tenant.

        Asset type: optional narrowing filter. If provided and no records match,
        we fall back to intent-level only to give more history coverage, but note
        in basis that asset_type narrowing was tried.
        """
        cutoff = datetime.now(timezone.utc) - timedelta(days=TREND_WINDOW_DAYS)

        # Primary query: scoped by tenant + project + intent + asset_type (if provided)
        sql = """
            SELECT
                (grounded_result_summary->>'rows_count')::integer AS rows_count
            FROM workspace.operational_memory_trace
            WHERE tenant_id    = $1
              AND project_id   = $2
              AND intent_type  = $3
              AND grounded     = TRUE
              AND created_at  >= $4
              AND grounded_result_summary->>'rows_count' IS NOT NULL
              AND ($5::text IS NULL OR asset_type = $5)
            ORDER BY created_at ASC
            LIMIT $6
        """

        basis = [
            f"tenant_id={tenant_id}",
            f"project_id={project_id}",
            f"intent_type={intent_type}",
            f"window_days={TREND_WINDOW_DAYS}",
        ]
        if asset_type:
            basis.append(f"asset_type={asset_type}")

        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch(
                sql,
                tenant_id,
                project_id,
                intent_type,
                cutoff,
                asset_type,
                MAX_TRACES_FETCHED,
            )

        raw_counts = [r["rows_count"] for r in rows if r["rows_count"] is not None]

        # If asset_type narrowing gave < MIN_TRACES and we have an asset_type,
        # try wider query (intent only) and note the fallback in basis.
        if asset_type and len(raw_counts) < MIN_TRACES_FOR_TREND:
            basis.append("asset_type_narrowing_insufficient_falling_back_to_intent_scope")
            async with self.db_pool.acquire() as conn:
                rows2 = await conn.fetch(
                    sql,
                    tenant_id,
                    project_id,
                    intent_type,
                    cutoff,
                    None,  # no asset_type filter
                    MAX_TRACES_FETCHED,
                )
            raw_counts = [r["rows_count"] for r in rows2 if r["rows_count"] is not None]

        basis.append(f"qualifying_traces={len(raw_counts)}")
        return raw_counts, basis

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # Deterministic trend rules
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    def _apply_rules(
        self,
        counts: List[int],
        basis: List[str],
        intent_type: str,
        asset_type: Optional[str],
    ) -> Dict[str, Any]:
        """Apply deterministic trend rules. Conservative: prefers unknown."""

        # T0 — Insufficient history
        if len(counts) < MIN_TRACES_FOR_TREND:
            return self._unknown(
                f"insufficient_traces={len(counts)}_need={MIN_TRACES_FOR_TREND}",
                basis,
            )

        confidence = self._confidence(len(counts))
        subject = asset_type or "السجلات"

        # T1 — All zeros: persistent no-data pattern
        if all(c == 0 for c in counts):
            return self._build(
                insight=f"جميع الاستعلامات الأخيرة لـ {subject} أعادت نتيجة صفرية — النمط ثابت",
                trend="stable",
                confidence=confidence,
                basis=basis + ["pattern=persistent_no_data", f"zero_traces={len(counts)}"],
            )

        # T4 — Low variance → stable (checked BEFORE monotone to avoid false positives)
        # A sequence with small fluctuations is definitively stable even if it
        # technically passes the monotone tolerance check. Variance wins.
        variance_ratio = self._variance_ratio(counts)
        if variance_ratio is not None and variance_ratio <= LOW_VARIANCE_THRESHOLD:
            mean_val = round(sum(counts) / len(counts))
            return self._build(
                insight=f"حجم بيانات {subject} مستقر حول {mean_val} سجل (تباين منخفض {variance_ratio:.1%})",
                trend="stable",
                confidence=confidence,
                basis=basis + [f"mean={mean_val}", f"variance_ratio={variance_ratio:.4f}"],
            )

        # T2 — Monotonically increasing (only reached if variance is high)
        if self._is_monotone_increasing(counts):
            delta = counts[-1] - counts[0]
            return self._build(
                insight=f"حجم بيانات {subject} في تصاعد: من {counts[0]} إلى {counts[-1]} خلال آخر {TREND_WINDOW_DAYS} أيام",
                trend="increasing",
                confidence=confidence,
                basis=basis + [f"first={counts[0]}", f"last={counts[-1]}", f"delta={delta}"],
            )

        # T3 — Monotonically decreasing (only reached if variance is high)
        if self._is_monotone_decreasing(counts):
            delta = counts[0] - counts[-1]
            return self._build(
                insight=f"حجم بيانات {subject} في تراجع: من {counts[0]} إلى {counts[-1]} خلال آخر {TREND_WINDOW_DAYS} أيام",
                trend="decreasing",
                confidence=confidence,
                basis=basis + [f"first={counts[0]}", f"last={counts[-1]}", f"delta={-delta}"],
            )

        # T5 — Mixed / no clear pattern
        return self._unknown(
            f"mixed_pattern_variance={variance_ratio:.4f}" if variance_ratio is not None else "mixed_pattern",
            basis + [f"counts_sample={counts[:5]}"],
        )

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # Math helpers — deterministic, no external deps
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    def _is_monotone_increasing(self, counts: List[int]) -> bool:
        """
        All consecutive differences ≥ 0 (allowing up to MONOTONE_TOLERANCE * value slack).
        Must have at least one actual increase.
        """
        if len(counts) < 2:
            return False
        has_increase = False
        for i in range(1, len(counts)):
            prev, curr = counts[i - 1], counts[i]
            # Allow a small dip relative to previous value
            tolerance = max(1, round(prev * MONOTONE_TOLERANCE))
            if curr < prev - tolerance:
                return False
            if curr > prev:
                has_increase = True
        return has_increase

    def _is_monotone_decreasing(self, counts: List[int]) -> bool:
        """
        All consecutive differences ≤ 0 (with tolerance). Must have at least one decrease.
        """
        if len(counts) < 2:
            return False
        has_decrease = False
        for i in range(1, len(counts)):
            prev, curr = counts[i - 1], counts[i]
            tolerance = max(1, round(prev * MONOTONE_TOLERANCE))
            if curr > prev + tolerance:
                return False
            if curr < prev:
                has_decrease = True
        return has_decrease

    def _variance_ratio(self, counts: List[int]) -> Optional[float]:
        """Coefficient of variation: σ / mean. Returns None if mean == 0."""
        if not counts:
            return None
        mean = sum(counts) / len(counts)
        if mean == 0:
            return None
        variance = sum((c - mean) ** 2 for c in counts) / len(counts)
        return (variance ** 0.5) / mean

    def _confidence(self, n: int) -> str:
        """Derive confidence band from trace count."""
        if n >= 10:
            return "high"
        if n >= 5:
            return "medium"
        return "low"

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # Struct builders
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    def _build(
        self,
        insight: str,
        trend: str,
        confidence: str,
        basis: List[str],
    ) -> Dict[str, Any]:
        return {
            "insight":    insight,
            "trend":      trend,       # "increasing"|"decreasing"|"stable"
            "confidence": confidence,  # "low"|"medium"|"high"
            "basis":      basis,
            "engine":     "trend_engine_v1",
            "grounded":   True,
        }

    def _unknown(self, reason: str, basis: List[str]) -> Dict[str, Any]:
        """Return the canonical unknown prediction. No information is invented."""
        return {
            "insight":    "لا تتوفر بيانات تاريخية كافية لاشتقاق اتجاه موثوق",
            "trend":      "unknown",
            "confidence": "low",
            "basis":      basis + [f"unknown_reason={reason}"],
            "engine":     "trend_engine_v1",
            "grounded":   True,
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Singleton accessor
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

_trend_engine_instance: Optional[TrendEngine] = None


def get_trend_engine(db_pool=None) -> TrendEngine:
    """Return the process-level singleton TrendEngine, optionally injecting db_pool."""
    global _trend_engine_instance
    if _trend_engine_instance is None:
        _trend_engine_instance = TrendEngine(db_pool=db_pool)
    elif db_pool is not None and _trend_engine_instance.db_pool is None:
        _trend_engine_instance.db_pool = db_pool
    return _trend_engine_instance
