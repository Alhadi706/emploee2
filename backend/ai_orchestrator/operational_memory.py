"""
Operational Memory - Phase 9
============================

Tenant-safe operational trace storage and conservative reuse checks.

Rules:
- Trace is stored only for grounded, engine/db-based outputs.
- Reuse is allowed only when strict compatibility checks pass.
- Any doubt => no reuse, fall back to normal execution.
"""

import os
import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


ALLOWED_TRACE_SOURCES = {
    "db",
    "database",
    "smart_query_router",
    "sql_engine",
    "spatial_engine",
    "asset_engine",
    "digital_twin_engine",
    "early_warning_engine",
    "engine",
}


class OperationalMemoryService:
    """Phase 9 operational memory service (trace first, reuse second)."""

    def __init__(self, db_pool=None, ttl_seconds: Optional[int] = None):
        self.db_pool = db_pool
        self.ttl_seconds = int(os.getenv("OP_MEMORY_TTL_SECONDS", str(ttl_seconds or 300)))

    @staticmethod
    def _safe_text(value: Any, max_len: int = 256) -> Optional[str]:
        if value is None:
            return None
        text = str(value).strip()
        if not text:
            return None
        return text[:max_len]

    @staticmethod
    def _normalize_list(values: Any) -> List[str]:
        if not values:
            return []
        if isinstance(values, list):
            return [str(v).strip() for v in values if str(v).strip()]
        return [str(values).strip()]

    def _context_summary(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "module": self._safe_text(ctx.get("module")),
            "page": self._safe_text(ctx.get("page")),
            "site_id": self._safe_text(ctx.get("site_id")),
            "layer_id": self._safe_text(ctx.get("layer_id")),
            "active_layer": self._safe_text(ctx.get("active_layer") or ctx.get("layer_name")),
            "selected_feature_id": self._safe_text(ctx.get("selected_feature_id")),
            "selected_feature_type": self._safe_text(ctx.get("selected_feature_type")),
            "visible_layers": self._normalize_list(ctx.get("visible_layers"))[:20],
            "editing_state": self._safe_text(ctx.get("editing_state")),
        }

    def _plan_summary(self, plan: Optional[Any]) -> Dict[str, Any]:
        if not plan:
            return {"strategy": "unknown", "steps_count": 0, "tools": []}

        strategy = getattr(getattr(plan, "strategy", None), "value", None) or "unknown"
        steps = getattr(plan, "steps", []) or []
        tools = [self._safe_text(getattr(s, "tool_name", ""), 120) for s in steps]
        tools = [t for t in tools if t]
        return {
            "strategy": strategy,
            "steps_count": len(steps),
            "tools": tools,
        }

    def _result_summary(self, result: Dict[str, Any]) -> Dict[str, Any]:
        metadata = result.get("metadata", {}) or {}
        data = result.get("data", {}) or {}

        preview = None
        if isinstance(data, dict):
            # Keep a compact and traceable preview only.
            preview = {
                "top_level_keys": list(data.keys())[:20],
            }
            if "query_result" in data and isinstance(data.get("query_result"), dict):
                q = data["query_result"]
                preview["query_result_keys"] = list(q.keys())[:20]
                if isinstance(q.get("count"), (int, float)):
                    preview["count"] = q.get("count")

        return {
            "rows_count": metadata.get("rows_count"),
            "no_data": bool(metadata.get("no_data", False)),
            "engine": self._safe_text(metadata.get("engine"), 120),
            "data_preview": preview,
        }

    def _is_allowed_source(self, source: Optional[str]) -> bool:
        if not source:
            return False
        s = str(source).strip().lower()
        if not s:
            return False
        if s in ALLOWED_TRACE_SOURCES:
            return True
        return any(k in s for k in ["db", "engine", "router", "sql", "spatial"])

    def _resolve_effective_source(self, result: Dict[str, Any]) -> Optional[str]:
        meta = result.get("metadata", {}) or {}
        source = meta.get("source") or result.get("source")
        if self._is_allowed_source(source):
            return str(source)

        # Fallback: if tool execution metadata exists, classify as engine-based.
        tools_used = meta.get("tools_used") or meta.get("engines_used") or []
        if isinstance(tools_used, list) and any(str(t).strip() for t in tools_used):
            return "engine_inferred"

        return source

    def should_store_trace(self, result: Dict[str, Any], tenant_id: Optional[str]) -> Tuple[bool, str]:
        if not tenant_id:
            return False, "missing_tenant"

        meta = result.get("metadata", {}) or {}
        grounded = bool(meta.get("grounded", False))
        source = self._resolve_effective_source(result)

        if not grounded:
            return False, "not_grounded"
        if not self._is_allowed_source(source):
            return False, "source_not_engine_db"
        return True, "ok"

    async def store_trace(
        self,
        *,
        norm_request: Any,
        intent_type: str,
        asset_type: Optional[str],
        plan: Optional[Any],
        tools_used: List[str],
        result: Dict[str, Any],
    ) -> Optional[str]:
        if not self.db_pool:
            return None

        allowed, reason = self.should_store_trace(result=result, tenant_id=getattr(norm_request, "tenant_id", None))
        if not allowed:
            logger.info(f"🧠 [OP_MEMORY] trace not stored: {reason}")
            return None

        ctx = getattr(norm_request, "context", {}) or {}
        tenant_id = self._safe_text(getattr(norm_request, "tenant_id", None), 120)
        project_id = self._safe_text(ctx.get("project_id"), 120)
        if not project_id:
            logger.info("🧠 [OP_MEMORY] trace not stored: missing_project_id")
            return None

        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(seconds=self.ttl_seconds)
        meta = result.get("metadata", {}) or {}

        # Keep a short snapshot for optional safe reuse; not treated as truth source.
        response_snapshot = self._safe_text(result.get("response"), 800)

        query = """
        INSERT INTO workspace.operational_memory_trace (
            tenant_id, project_id, question, normalized_context_summary,
            intent_type, asset_type, execution_plan_summary, tools_used,
            grounded_result_summary, grounded, result_source,
            selected_feature_id, site_id, layer_id, active_layer, visible_layers,
            response_snapshot, request_id, created_at, expires_at, metadata
        )
        VALUES (
            $1, $2, $3, $4::jsonb,
            $5, $6, $7::jsonb, $8::text[],
            $9::jsonb, $10, $11,
            $12, $13, $14, $15, $16::text[],
            $17, $18, $19, $20, $21::jsonb
        )
        RETURNING id::text
        """

        async with self.db_pool.acquire() as conn:
            trace_id = await conn.fetchval(
                query,
                tenant_id,
                project_id,
                self._safe_text(getattr(norm_request, "question", ""), 2000) or "",
                json.dumps(self._context_summary(ctx), ensure_ascii=False),
                self._safe_text(intent_type, 80) or "unknown",
                self._safe_text(asset_type, 120),
                json.dumps(self._plan_summary(plan), ensure_ascii=False),
                [t for t in tools_used if t],
                json.dumps(self._result_summary(result), ensure_ascii=False),
                True,
                self._safe_text((self._resolve_effective_source(result) or "unknown"), 120) or "unknown",
                self._safe_text(ctx.get("selected_feature_id"), 120),
                self._safe_text(ctx.get("site_id"), 120),
                self._safe_text(ctx.get("layer_id"), 120),
                self._safe_text(ctx.get("active_layer") or ctx.get("layer_name"), 160),
                self._normalize_list(ctx.get("visible_layers"))[:20],
                response_snapshot,
                self._safe_text(getattr(norm_request, "request_id", None), 120),
                now,
                expires_at,
                json.dumps(
                    {
                        "channel": getattr(norm_request, "channel", None),
                        "source_endpoint": getattr(norm_request, "source_endpoint", None),
                        "ttl_seconds": self.ttl_seconds,
                        "stored_by": "phase9_operational_memory",
                    },
                    ensure_ascii=False,
                ),
            )
            return trace_id

    def _is_context_compatible(self, current: Dict[str, Any], record: Dict[str, Any]) -> Tuple[bool, str]:
        # selected_feature: bypass unless exact match is safe
        cur_sf = self._safe_text(current.get("selected_feature_id"), 120)
        rec_sf = self._safe_text(record.get("selected_feature_id"), 120)
        if cur_sf or rec_sf:
            if not cur_sf or not rec_sf or cur_sf != rec_sf:
                return False, "selected_feature_conflict"

        # site conflict
        cur_site = self._safe_text(current.get("site_id"), 120)
        rec_site = self._safe_text(record.get("site_id"), 120)
        if cur_site or rec_site:
            if not cur_site or not rec_site or cur_site != rec_site:
                return False, "site_conflict"

        # layer conflict (layer_id / active_layer / visible_layers)
        cur_layer = self._safe_text(current.get("layer_id"), 120)
        rec_layer = self._safe_text(record.get("layer_id"), 120)
        if cur_layer or rec_layer:
            if not cur_layer or not rec_layer or cur_layer != rec_layer:
                return False, "layer_id_conflict"

        cur_active = self._safe_text(current.get("active_layer") or current.get("layer_name"), 160)
        rec_active = self._safe_text(record.get("active_layer"), 160)
        if cur_active or rec_active:
            if not cur_active or not rec_active or cur_active != rec_active:
                return False, "active_layer_conflict"

        cur_visible = sorted(self._normalize_list(current.get("visible_layers"))[:20])
        rec_visible = sorted(self._normalize_list(record.get("visible_layers"))[:20])
        if cur_visible or rec_visible:
            if not cur_visible or not rec_visible or cur_visible != rec_visible:
                return False, "visible_layers_conflict"

        return True, "compatible"

    async def find_reusable_record(
        self,
        *,
        tenant_id: Optional[str],
        project_id: Optional[str],
        question: str,
        intent_type: str,
        asset_type: Optional[str],
        context: Dict[str, Any],
    ) -> Tuple[Optional[Dict[str, Any]], str]:
        if not self.db_pool:
            return None, "db_pool_unavailable"
        if not tenant_id:
            return None, "missing_tenant"
        if not project_id:
            return None, "missing_project"
        if not intent_type:
            return None, "missing_intent"

        # Conservative: only exact-question reuse in Phase 9.
        q = (question or "").strip()
        if not q:
            return None, "empty_question"

        sql = """
        SELECT
            id::text,
            tenant_id,
            project_id,
            question,
            intent_type,
            asset_type,
            selected_feature_id,
            site_id,
            layer_id,
            active_layer,
            visible_layers,
            response_snapshot,
            grounded_result_summary,
            result_source,
            grounded,
            created_at,
            expires_at
        FROM workspace.operational_memory_trace
        WHERE tenant_id = $1
          AND project_id = $2
          AND intent_type = $3
          AND question = $4
          AND grounded = TRUE
          AND expires_at > NOW()
          AND result_source IS NOT NULL
          AND (
              $5::text IS NULL
              OR asset_type = $5
              OR asset_type IS NULL
          )
        ORDER BY created_at DESC
        LIMIT 10
        """

        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch(sql, tenant_id, project_id, intent_type, q, asset_type)

        if not rows:
            return None, "no_fresh_match"

        for row in rows:
            row_dict = dict(row)
            if not row_dict.get("grounded"):
                continue
            if not self._is_allowed_source(row_dict.get("result_source")):
                continue

            compatible, reason = self._is_context_compatible(context, row_dict)
            if compatible:
                return row_dict, "reused"
            logger.info(f"🧠 [OP_MEMORY] reuse rejected: {reason}")

        return None, "context_not_compatible"

    def build_reuse_response(self, record: Dict[str, Any]) -> Dict[str, Any]:
        summary = record.get("grounded_result_summary") or {}
        if isinstance(summary, str):
            try:
                summary = json.loads(summary)
            except Exception:
                summary = {"raw": summary}

        preview = summary.get("data_preview") if isinstance(summary, dict) else None
        rows_count = summary.get("rows_count") if isinstance(summary, dict) else None

        # Phase 13F: use the stored LLM-synthesized response snapshot instead of a template
        response_snapshot = (record.get("response_snapshot") or "").strip()
        message = response_snapshot if response_snapshot else "لا توجد بيانات متاحة مؤقتاً."

        return {
            "response": message,
            "confidence": 0.9,
            "source": "operational_memory",
            "actions": [],
            "map_commands": [],
            "data": {
                "reused": True,
                "trace_id": record.get("id"),
                "result_preview": preview,
            },
            "metadata": {
                "memory_reused": True,
                "memory_trace_id": record.get("id"),
                "memory_created_at": str(record.get("created_at")),
                "memory_expires_at": str(record.get("expires_at")),
                "grounded": True,
                "source": record.get("result_source") or "operational_memory",
                "reuse_mode": "strict_phase9",
            },
        }
