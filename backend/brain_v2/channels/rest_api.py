"""
brain_v2/channels/rest_api.py
يضيف endpoint: POST /api/v1/brain-v2
"""
from __future__ import annotations

import logging
import os
import time

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

logger = logging.getLogger("brain_v2.rest_api")

# ——— Auth (نفس نمط بقية الروترات) ———
try:
    from core.api_key_auth import require_staff_api_key
    _AUTH = [Depends(require_staff_api_key)]
except ImportError:
    _AUTH = []
    logger.warning("[brain_v2] api_key_auth not found — endpoint is unprotected")

router = APIRouter(prefix="/api/v1", tags=["Brain V2"])


class BrainV2Request(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    user_id:  str = Field(default="anonymous")
    session_id: str | None = Field(default=None)
    role:        str = Field(default="viewer")
    department:  str | None = Field(default=None)
    extra_context: dict | None = Field(default=None)


class BrainV2Response(BaseModel):
    answer:  str
    intent:  str
    source:  str
    count:   int
    sql:     str
    metadata: dict


@router.post(
    "/brain-v2",
    response_model=BrainV2Response,
    dependencies=_AUTH,
    summary="Brain V2 — محرك الذكاء الاصطناعي الجديد",
)
async def brain_v2_endpoint(body: BrainV2Request, request: Request):
    """
    POST /api/v1/brain-v2
    Headers:
      X-Tenant-ID: <uuid>       (إلزامي)
      X-Staff-Api-Key: <key>    (إلزامي)
      X-User-Role: <role>       (اختياري — يتجاوز body.role)
    """
    t0 = time.monotonic()

    # استخرج tenant_id
    tenant_id = request.headers.get("X-Tenant-ID", "").strip()
    if not tenant_id:
        raise HTTPException(status_code=400, detail="X-Tenant-ID header is required")

    # دور من الهيدر يتفوق على body
    role = request.headers.get("X-User-Role", body.role).lower()

    logger.info(
        f"[brain_v2/api] question='{body.question[:60]}' tenant={tenant_id} role={role}"
    )

    try:
        from brain_v2.orchestrator import process
        result = await process(
            question=body.question,
            tenant_id=tenant_id,
            user_id=body.user_id,
            role=role,
            department=body.department,
            session_id=body.session_id,
            extra_context=body.extra_context,
        )
    except Exception as exc:
        logger.error(f"[brain_v2/api] orchestrator error: {exc}")
        raise HTTPException(status_code=500, detail=f"Brain V2 error: {exc}")

    result["metadata"]["total_ms"] = int((time.monotonic() - t0) * 1000)
    return {
        "answer":   result.get("answer", ""),
        "intent":   result.get("intent", "QUERY"),
        "source":   result.get("source", "unknown"),
        "count":    result.get("count", 0),
        "sql":      result.get("sql", ""),
        "metadata": result.get("metadata", {}),
    }
