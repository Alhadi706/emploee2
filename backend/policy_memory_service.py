"""
Policy Memory Service — PHASE POLICY-MEM
==========================================

Institutional memory for approved procedures and policy answers.

Responsibilities:
  - Search active policies by keyword / full-text match
  - Log every usage attempt (hit or miss)
  - Write/update/archive policies (policy_admin only — enforced at router level)
  - Aggregate daily usage summaries

This is NOT model learning.
This is NOT a freeform chat memory.
Only authorized officials write. Everyone reads via the brain.
"""

import re
import json
import logging
import uuid
from datetime import datetime, date, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

MIN_CONFIDENCE = 0.75           # minimum score to answer from policy
MAX_SEARCH_RESULTS = 3          # candidates returned before picking best
LOG_PRUNE_DAYS = 90             # usage_log rows older than this are pruned


# ---------------------------------------------------------------------------
# Scoring helpers
# ---------------------------------------------------------------------------

def _keyword_score(question: str, keywords: List[str], trigger_patterns: List[str]) -> float:
    """
    Returns a 0-1 confidence score based on keyword and pattern overlap.
    No LLM required.
    """
    if not question:
        return 0.0

    q_lower = question.lower()
    q_words = set(re.findall(r'\w+', q_lower))

    hits = 0
    total = 0

    # keyword exact-word overlap
    for kw in keywords:
        total += 1
        if kw.lower() in q_lower or kw.lower() in q_words:
            hits += 1

    # regex pattern match (trigger_patterns)
    for pattern in trigger_patterns:
        total += 1
        try:
            if re.search(pattern, question, re.IGNORECASE):
                hits += 2   # pattern match is stronger signal
        except re.error:
            pass  # ignore bad regex patterns

    if total == 0:
        return 0.0
    return min(1.0, hits / total)


# ---------------------------------------------------------------------------
# PolicyMemoryService
# ---------------------------------------------------------------------------

class PolicyMemoryService:
    """
    Core service for institutional policy memory.

    All public methods are async and require a live db_pool.
    Brain components call search_active() and log_usage() only.
    Admin API calls create_policy(), activate_policy(), archive_policy().
    """

    def __init__(self, db_pool):
        self.db_pool = db_pool

    # ----------------------------------------------------------------
    # READ — brain-facing
    # ----------------------------------------------------------------

    async def search_active(
        self,
        tenant_id: str,
        question: str,
        min_confidence: float = MIN_CONFIDENCE,
    ) -> List[Dict[str, Any]]:
        """
        Search active policies for a matching answer.

        Returns a list of hits sorted by confidence (highest first).
        Each hit includes the full canonical_answer and policy metadata.
        Returns empty list if no match meets min_confidence.
        """
        if not tenant_id or not question:
            return []

        try:
            async with self.db_pool.acquire() as conn:
                # Full-text search using PostgreSQL arabic tsvector
                rows = await conn.fetch("""
                    SELECT
                        policy_id,
                        topic,
                        title,
                        canonical_answer,
                        required_documents,
                        workflow_steps,
                        conditions,
                        keywords,
                        trigger_patterns,
                        approved_by,
                        version,
                        effective_from,
                        effective_until
                    FROM workspace.institutional_policy
                    WHERE tenant_id = $1
                      AND is_current_active = TRUE
                      AND status = 'active'
                      AND (effective_from IS NULL OR effective_from <= NOW())
                      AND (effective_until IS NULL OR effective_until > NOW())
                    ORDER BY
                        ts_rank(
                            to_tsvector('arabic',
                                coalesce(title, '') || ' ' ||
                                coalesce(canonical_answer, '') || ' ' ||
                                coalesce(topic, '')
                            ),
                            plainto_tsquery('arabic', $2)
                        ) DESC
                    LIMIT $3
                """, tenant_id, question, MAX_SEARCH_RESULTS)

        except Exception as e:
            logger.error(f"[PolicyMemory] DB search error: {e}")
            return []

        hits = []
        for row in rows:
            kw_score = _keyword_score(
                question,
                list(row["keywords"] or []),
                list(row["trigger_patterns"] or [])
            )
            # blend: 60% keyword/pattern, 40% full-text (full-text already sorted)
            # We use rank position as a proxy for ft score (1.0 / 1.2 / 1.5)
            ft_proxy = 0.4 if rows.index(row) == 0 else (0.25 if rows.index(row) == 1 else 0.1)
            score = round(kw_score * 0.6 + ft_proxy, 4)

            if score >= min_confidence:
                hits.append({
                    "policy_id": str(row["policy_id"]),
                    "topic": row["topic"],
                    "title": row["title"],
                    "canonical_answer": row["canonical_answer"],
                    "required_documents": list(row["required_documents"] or []),
                    "workflow_steps": row["workflow_steps"],
                    "conditions": row["conditions"],
                    "approved_by": row["approved_by"],
                    "version": row["version"],
                    "score": score,
                })

        hits.sort(key=lambda x: x["score"], reverse=True)
        logger.info(
            f"[PolicyMemory] search_active tenant={tenant_id} "
            f"q={question[:40]!r} → {len(hits)} hits"
        )
        return hits

    async def get_by_topic(self, tenant_id: str, topic: str) -> Optional[Dict[str, Any]]:
        """Return the single active policy for (tenant, topic), or None."""
        try:
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow("""
                    SELECT *
                    FROM workspace.institutional_policy
                    WHERE tenant_id = $1 AND topic = $2 AND is_current_active = TRUE
                """, tenant_id, topic)
            if not row:
                return None
            return dict(row)
        except Exception as e:
            logger.error(f"[PolicyMemory] get_by_topic error: {e}")
            return None

    async def get_version_history(self, tenant_id: str, topic: str) -> List[Dict[str, Any]]:
        """Return all archived versions for a topic, newest first."""
        try:
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch("""
                    SELECT history_id, policy_id, version, title, status,
                           approved_by, changed_by, change_reason, snapshot_at
                    FROM workspace.policy_version_history
                    WHERE tenant_id = $1 AND topic = $2
                    ORDER BY version DESC
                """, tenant_id, topic)
            return [dict(r) for r in rows]
        except Exception as e:
            logger.error(f"[PolicyMemory] get_version_history error: {e}")
            return []

    # ----------------------------------------------------------------
    # WRITE — brain-facing (usage logging only)
    # ----------------------------------------------------------------

    async def log_usage(
        self,
        tenant_id: str,
        matched_question: str,
        answered_from_policy: bool,
        policy_id: Optional[str] = None,
        topic: Optional[str] = None,
        user_id: Optional[str] = None,
        department_origin: Optional[str] = None,
        channel: str = "web",
        match_confidence: Optional[float] = None,
        gap_detected: bool = False,
        gap_description: Optional[str] = None,
    ) -> None:
        """
        Log a single policy memory query attempt.
        Called by ExecutionEngine whether a match was found or not.
        """
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO workspace.policy_usage_log (
                        log_id, policy_id, tenant_id, topic,
                        matched_question, user_id, department_origin, channel,
                        answered_from_policy, match_confidence,
                        gap_detected, gap_description
                    ) VALUES (
                        $1, $2::uuid, $3, $4,
                        $5, $6, $7, $8,
                        $9, $10,
                        $11, $12
                    )
                """,
                    str(uuid.uuid4()),
                    policy_id,
                    tenant_id,
                    topic,
                    matched_question[:1000],
                    user_id,
                    department_origin,
                    channel,
                    answered_from_policy,
                    match_confidence,
                    gap_detected,
                    gap_description,
                )
        except Exception as e:
            # Non-critical — log but never block the brain
            logger.error(f"[PolicyMemory] log_usage error: {e}")

    # ----------------------------------------------------------------
    # WRITE — admin-facing (governed operations)
    # ----------------------------------------------------------------

    async def create_policy(
        self,
        tenant_id: str,
        created_by: str,
        approved_by: str,
        topic: str,
        title: str,
        canonical_answer: str,
        department: Optional[str] = None,
        unit: Optional[str] = None,
        required_documents: Optional[List[str]] = None,
        workflow_steps: Optional[List[Dict]] = None,
        conditions: Optional[Dict] = None,
        keywords: Optional[List[str]] = None,
        trigger_patterns: Optional[List[str]] = None,
        effective_from: Optional[datetime] = None,
        effective_until: Optional[datetime] = None,
        change_reason: str = "إنشاء أولي",
        activate_immediately: bool = False,
    ) -> Dict[str, Any]:
        """
        Create a new policy draft (or active if activate_immediately=True).
        If an active policy already exists for (tenant, topic), it is
        archived atomically before the new one is activated.
        """
        policy_id = str(uuid.uuid4())
        status = "active" if activate_immediately else "draft"
        is_current_active = activate_immediately

        try:
            async with self.db_pool.acquire() as conn:
                async with conn.transaction():
                    # Archive existing active policy if activating immediately
                    if activate_immediately:
                        await self._archive_current_active(conn, tenant_id, topic, created_by, change_reason)

                    await conn.execute("""
                        INSERT INTO workspace.institutional_policy (
                            policy_id, tenant_id, department, unit, topic, title,
                            canonical_answer, required_documents, workflow_steps,
                            conditions, keywords, trigger_patterns,
                            approved_by, version, status, is_current_active,
                            effective_from, effective_until, change_reason,
                            created_by
                        ) VALUES (
                            $1::uuid, $2, $3, $4, $5, $6,
                            $7, $8, $9::jsonb,
                            $10::jsonb, $11, $12,
                            $13, 1, $14, $15,
                            $16, $17, $18,
                            $19
                        )
                    """,
                        policy_id, tenant_id, department, unit, topic, title,
                        canonical_answer,
                        required_documents or [],
                        json.dumps(workflow_steps or [], ensure_ascii=False),
                        json.dumps(conditions or {}, ensure_ascii=False),
                        keywords or [],
                        trigger_patterns or [],
                        approved_by, status, is_current_active,
                        effective_from, effective_until, change_reason,
                        created_by,
                    )

                    # Write initial snapshot to history
                    await self._write_history_snapshot(
                        conn, policy_id, tenant_id, topic, title, 1,
                        canonical_answer, required_documents or [],
                        workflow_steps or [], conditions or {},
                        status, approved_by, created_by, change_reason
                    )

            logger.info(f"[PolicyMemory] Policy created: {policy_id} topic={topic} status={status}")
            return {"policy_id": policy_id, "status": status, "version": 1}

        except Exception as e:
            logger.error(f"[PolicyMemory] create_policy error: {e}")
            raise

    async def activate_policy(
        self,
        tenant_id: str,
        policy_id: str,
        activated_by: str,
        change_reason: str,
    ) -> Dict[str, Any]:
        """
        Promote a draft policy to active.
        Archives any existing active policy for the same topic atomically.
        """
        try:
            async with self.db_pool.acquire() as conn:
                # Fetch the draft
                row = await conn.fetchrow("""
                    SELECT topic, title, canonical_answer, required_documents,
                           workflow_steps, conditions, approved_by, version
                    FROM workspace.institutional_policy
                    WHERE policy_id = $1::uuid AND tenant_id = $2 AND status = 'draft'
                """, policy_id, tenant_id)

                if not row:
                    raise ValueError(f"Draft policy {policy_id} not found for tenant {tenant_id}")

                topic = row["topic"]

                async with conn.transaction():
                    # Archive current active
                    await self._archive_current_active(conn, tenant_id, topic, activated_by, change_reason)

                    # Activate the draft
                    new_version = row["version"] + 1
                    await conn.execute("""
                        UPDATE workspace.institutional_policy
                        SET status = 'active',
                            is_current_active = TRUE,
                            version = $1,
                            change_reason = $2,
                            updated_at = NOW()
                        WHERE policy_id = $3::uuid
                    """, new_version, change_reason, policy_id)

                    # Snapshot
                    await self._write_history_snapshot(
                        conn, policy_id, tenant_id, topic, row["title"], new_version,
                        row["canonical_answer"], list(row["required_documents"] or []),
                        row["workflow_steps"], row["conditions"],
                        "active", row["approved_by"], activated_by, change_reason
                    )

            logger.info(f"[PolicyMemory] Policy activated: {policy_id} topic={topic} v{new_version}")
            return {"policy_id": policy_id, "status": "active", "version": new_version}

        except Exception as e:
            logger.error(f"[PolicyMemory] activate_policy error: {e}")
            raise

    async def update_active_policy(
        self,
        tenant_id: str,
        policy_id: str,
        updated_by: str,
        approved_by: str,
        change_reason: str,
        canonical_answer: Optional[str] = None,
        title: Optional[str] = None,
        required_documents: Optional[List[str]] = None,
        workflow_steps: Optional[List[Dict]] = None,
        conditions: Optional[Dict] = None,
        keywords: Optional[List[str]] = None,
        trigger_patterns: Optional[List[str]] = None,
        effective_from: Optional[datetime] = None,
        effective_until: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """
        Update an active policy in-place (same policy_id, increments version).
        Archives the old version to history before applying changes.
        """
        try:
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow("""
                    SELECT topic, title, canonical_answer, required_documents,
                           workflow_steps, conditions, keywords, trigger_patterns,
                           approved_by, version
                    FROM workspace.institutional_policy
                    WHERE policy_id = $1::uuid AND tenant_id = $2
                      AND is_current_active = TRUE
                """, policy_id, tenant_id)

                if not row:
                    raise ValueError(f"Active policy {policy_id} not found")

                new_version = row["version"] + 1
                new_title = title or row["title"]
                new_answer = canonical_answer or row["canonical_answer"]
                new_docs = required_documents if required_documents is not None else list(row["required_documents"] or [])
                new_steps = workflow_steps if workflow_steps is not None else row["workflow_steps"]
                new_cond = conditions if conditions is not None else row["conditions"]
                new_kw = keywords if keywords is not None else list(row["keywords"] or [])
                new_tp = trigger_patterns if trigger_patterns is not None else list(row["trigger_patterns"] or [])

                async with conn.transaction():
                    # Archive current state to history before overwriting
                    await self._write_history_snapshot(
                        conn, policy_id, tenant_id, row["topic"], row["title"], row["version"],
                        row["canonical_answer"], list(row["required_documents"] or []),
                        row["workflow_steps"], row["conditions"],
                        "archived", row["approved_by"], updated_by, change_reason
                    )

                    # Apply update
                    await conn.execute("""
                        UPDATE workspace.institutional_policy
                        SET title = $1,
                            canonical_answer = $2,
                            required_documents = $3,
                            workflow_steps = $4::jsonb,
                            conditions = $5::jsonb,
                            keywords = $6,
                            trigger_patterns = $7,
                            approved_by = $8,
                            version = $9,
                            change_reason = $10,
                            effective_from = COALESCE($11, effective_from),
                            effective_until = COALESCE($12, effective_until),
                            updated_at = NOW()
                        WHERE policy_id = $13::uuid
                    """,
                        new_title, new_answer, new_docs,
                        json.dumps(new_steps, ensure_ascii=False),
                        json.dumps(new_cond, ensure_ascii=False),
                        new_kw, new_tp, approved_by, new_version,
                        change_reason, effective_from, effective_until, policy_id,
                    )

            logger.info(f"[PolicyMemory] Policy updated: {policy_id} v{new_version}")
            return {"policy_id": policy_id, "status": "active", "version": new_version}

        except Exception as e:
            logger.error(f"[PolicyMemory] update_active_policy error: {e}")
            raise

    async def archive_policy(
        self,
        tenant_id: str,
        policy_id: str,
        archived_by: str,
        change_reason: str,
    ) -> Dict[str, Any]:
        """Manually archive an active or draft policy."""
        try:
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow("""
                    SELECT topic, title, canonical_answer, required_documents,
                           workflow_steps, conditions, approved_by, version, status
                    FROM workspace.institutional_policy
                    WHERE policy_id = $1::uuid AND tenant_id = $2
                """, policy_id, tenant_id)

                if not row:
                    raise ValueError(f"Policy {policy_id} not found")

                async with conn.transaction():
                    await self._write_history_snapshot(
                        conn, policy_id, tenant_id, row["topic"], row["title"], row["version"],
                        row["canonical_answer"], list(row["required_documents"] or []),
                        row["workflow_steps"], row["conditions"],
                        "archived", row["approved_by"], archived_by, change_reason
                    )

                    await conn.execute("""
                        UPDATE workspace.institutional_policy
                        SET status = 'archived',
                            is_current_active = FALSE,
                            change_reason = $1,
                            updated_at = NOW()
                        WHERE policy_id = $2::uuid
                    """, change_reason, policy_id)

            logger.info(f"[PolicyMemory] Policy archived: {policy_id}")
            return {"policy_id": policy_id, "status": "archived"}

        except Exception as e:
            logger.error(f"[PolicyMemory] archive_policy error: {e}")
            raise

    # ----------------------------------------------------------------
    # REPORTING — admin-facing
    # ----------------------------------------------------------------

    async def get_usage_report(
        self,
        tenant_id: str,
        from_date: date,
        to_date: date,
    ) -> List[Dict[str, Any]]:
        """
        Return per-topic usage summary for a date range.
        Reads from policy_usage_daily_summary if available,
        falls back to aggregating usage_log directly.
        """
        try:
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch("""
                    SELECT summary_date, topic, total_queries, answered_count,
                           gap_count, top_gap_questions
                    FROM workspace.policy_usage_daily_summary
                    WHERE tenant_id = $1
                      AND summary_date BETWEEN $2 AND $3
                    ORDER BY summary_date DESC, total_queries DESC
                """, tenant_id, from_date, to_date)

            return [dict(r) for r in rows]
        except Exception as e:
            logger.error(f"[PolicyMemory] get_usage_report error: {e}")
            return []

    async def get_gap_report(
        self,
        tenant_id: str,
        min_count: int = 2,
        days_back: int = 30,
    ) -> List[Dict[str, Any]]:
        """
        Questions that hit policy memory but were not fully covered (gap_detected=True).
        Groups by question pattern to surface most common missing procedures.
        """
        since = datetime.now(timezone.utc) - timedelta(days=days_back)
        try:
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch("""
                    SELECT
                        topic,
                        matched_question,
                        COUNT(*)::int AS occurrences,
                        MAX(created_at) AS last_seen
                    FROM workspace.policy_usage_log
                    WHERE tenant_id = $1
                      AND gap_detected = TRUE
                      AND created_at >= $2
                    GROUP BY topic, matched_question
                    HAVING COUNT(*) >= $3
                    ORDER BY occurrences DESC
                    LIMIT 50
                """, tenant_id, since, min_count)
            return [dict(r) for r in rows]
        except Exception as e:
            logger.error(f"[PolicyMemory] get_gap_report error: {e}")
            return []

    async def aggregate_daily_summary(
        self,
        tenant_id: str,
        target_date: Optional[date] = None,
    ) -> int:
        """
        Aggregate policy_usage_log into policy_usage_daily_summary for target_date.
        Returns number of topics aggregated.
        Designed to be called by a scheduled job (cron / FastAPI startup).
        """
        if target_date is None:
            target_date = (datetime.now(timezone.utc) - timedelta(days=1)).date()

        try:
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch("""
                    SELECT
                        topic,
                        COUNT(*)::int      AS total_queries,
                        COUNT(*) FILTER (WHERE answered_from_policy = TRUE)::int AS answered_count,
                        COUNT(*) FILTER (WHERE gap_detected = TRUE)::int AS gap_count,
                        jsonb_agg(
                            matched_question
                            ORDER BY created_at DESC
                        ) FILTER (WHERE gap_detected = TRUE) AS raw_gaps
                    FROM workspace.policy_usage_log
                    WHERE tenant_id = $1
                      AND created_at::date = $2
                    GROUP BY topic
                """, tenant_id, target_date)

                count = 0
                for row in rows:
                    # Deduplicate and truncate gap questions
                    raw = row["raw_gaps"] or []
                    seen = {}
                    for q in raw:
                        seen[q] = seen.get(q, 0) + 1
                    top_gaps = [
                        {"question": q, "count": c}
                        for q, c in sorted(seen.items(), key=lambda x: -x[1])[:10]
                    ]

                    await conn.execute("""
                        INSERT INTO workspace.policy_usage_daily_summary
                            (summary_date, tenant_id, topic,
                             total_queries, answered_count, gap_count,
                             top_gap_questions, computed_at)
                        VALUES ($1, $2, $3, $4, $5, $6, $7::jsonb, NOW())
                        ON CONFLICT (summary_date, tenant_id, topic) DO UPDATE
                            SET total_queries   = EXCLUDED.total_queries,
                                answered_count  = EXCLUDED.answered_count,
                                gap_count       = EXCLUDED.gap_count,
                                top_gap_questions = EXCLUDED.top_gap_questions,
                                computed_at     = NOW()
                    """,
                        target_date, tenant_id,
                        row["topic"] or "unknown",
                        row["total_queries"], row["answered_count"], row["gap_count"],
                        json.dumps(top_gaps, ensure_ascii=False),
                    )
                    count += 1

                # Prune old logs (>90 days) — non-destructive to summaries
                await conn.execute("""
                    DELETE FROM workspace.policy_usage_log
                    WHERE tenant_id = $1
                      AND created_at < NOW() - INTERVAL '90 days'
                """, tenant_id)

            logger.info(f"[PolicyMemory] Daily summary aggregated: {count} topics for {target_date}")
            return count

        except Exception as e:
            logger.error(f"[PolicyMemory] aggregate_daily_summary error: {e}")
            return 0

    async def list_active_policies(self, tenant_id: str) -> List[Dict[str, Any]]:
        """List all active policies for a tenant (admin view)."""
        try:
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch("""
                    SELECT policy_id, department, unit, topic, title,
                           version, approved_by, effective_from, effective_until,
                           created_at, updated_at
                    FROM workspace.institutional_policy
                    WHERE tenant_id = $1 AND is_current_active = TRUE
                    ORDER BY department NULLS LAST, topic
                """, tenant_id)
            return [dict(r) for r in rows]
        except Exception as e:
            logger.error(f"[PolicyMemory] list_active_policies error: {e}")
            return []

    # ----------------------------------------------------------------
    # Internal helpers
    # ----------------------------------------------------------------

    async def _archive_current_active(
        self,
        conn,
        tenant_id: str,
        topic: str,
        archived_by: str,
        change_reason: str,
    ) -> None:
        """
        Archive any currently active policy for (tenant, topic).
        Must be called within an open transaction.
        """
        row = await conn.fetchrow("""
            SELECT policy_id, title, canonical_answer, required_documents,
                   workflow_steps, conditions, approved_by, version
            FROM workspace.institutional_policy
            WHERE tenant_id = $1 AND topic = $2 AND is_current_active = TRUE
        """, tenant_id, topic)

        if not row:
            return  # nothing to archive

        # Write snapshot
        await self._write_history_snapshot(
            conn,
            str(row["policy_id"]), tenant_id, topic, row["title"], row["version"],
            row["canonical_answer"], list(row["required_documents"] or []),
            row["workflow_steps"], row["conditions"],
            "archived", row["approved_by"], archived_by, change_reason
        )

        # Mark archived
        await conn.execute("""
            UPDATE workspace.institutional_policy
            SET status = 'archived',
                is_current_active = FALSE,
                change_reason = $1,
                updated_at = NOW()
            WHERE policy_id = $2
        """, change_reason, row["policy_id"])

    @staticmethod
    async def _write_history_snapshot(
        conn,
        policy_id: str,
        tenant_id: str,
        topic: str,
        title: str,
        version: int,
        canonical_answer: str,
        required_documents: List[str],
        workflow_steps: Any,
        conditions: Any,
        status: str,
        approved_by: str,
        changed_by: str,
        change_reason: str,
    ) -> None:
        await conn.execute("""
            INSERT INTO workspace.policy_version_history (
                history_id, policy_id, tenant_id, topic, title, version,
                canonical_answer, required_documents, workflow_steps, conditions,
                status, approved_by, changed_by, change_reason
            ) VALUES (
                $1::uuid, $2::uuid, $3, $4, $5, $6,
                $7, $8, $9::jsonb, $10::jsonb,
                $11, $12, $13, $14
            )
        """,
            str(uuid.uuid4()), policy_id, tenant_id, topic, title, version,
            canonical_answer, required_documents,
            json.dumps(workflow_steps if isinstance(workflow_steps, (list, dict)) else list(workflow_steps or []), ensure_ascii=False),
            json.dumps(conditions if isinstance(conditions, dict) else dict(conditions or {}), ensure_ascii=False),
            status, approved_by, changed_by, change_reason,
        )


# ---------------------------------------------------------------------------
# Singleton factory
# ---------------------------------------------------------------------------

_policy_service_instance: Optional[PolicyMemoryService] = None


def get_policy_service(db_pool=None) -> PolicyMemoryService:
    """
    Singleton factory — same pattern as other brain services.
    Pass db_pool on first call; subsequent calls return cached instance.
    """
    global _policy_service_instance
    if _policy_service_instance is None:
        if db_pool is None:
            raise RuntimeError("PolicyMemoryService not initialized — pass db_pool on first call")
        _policy_service_instance = PolicyMemoryService(db_pool)
    return _policy_service_instance
