"""Sovereign Brain — routes to ai_orchestrator.AIOrchestrator (the real brain).

Replaces the legacy response_orchestrator (which no longer exists) with
a direct call to the actual orchestration layer.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

_orchestrator = None


def _get_orchestrator(db_pool=None):
    global _orchestrator
    if _orchestrator is None:
        try:
            from ai_orchestrator.ai_orchestrator import AIOrchestrator
            _orchestrator = AIOrchestrator(db_pool=db_pool)
            logger.info("✅ Sovereign Brain: AIOrchestrator initialized")
        except Exception as e:
            logger.error(f"❌ Sovereign Brain: Failed to init AIOrchestrator: {e}")
            return None
    return _orchestrator


def answer_question(
    *,
    question: str,
    user_id: str,
    employee_type: str = "generic",
    context: Optional[Dict[str, Any]] = None,
    db_pool=None,
) -> Dict[str, Any]:
    orch = _get_orchestrator(db_pool)
    if orch is None:
        return {
            "success": False,
            "answer": "Brain initialization failed — orchestrator unavailable.",
            "error": {"code": "BRAIN_INIT_FAILED", "message": "AIOrchestrator could not be loaded"},
        }

    full_context: Dict[str, Any] = dict(context or {})

    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                future = pool.submit(
                    asyncio.run,
                    orch.process(question, str(user_id), full_context)
                )
                return future.result(timeout=30)
        else:
            return loop.run_until_complete(
                orch.process(question, str(user_id), full_context)
            )
    except Exception as e:
        logger.error(f"❌ Sovereign Brain: answer_question failed: {e}")
        return {
            "success": False,
            "answer": None,
            "error": {"code": "BRAIN_EXECUTION_ERROR", "message": str(e)},
        }
