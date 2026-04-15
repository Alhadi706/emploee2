"""
API Key Authentication — Centralized dependency for staff API key validation.

Uses secrets.compare_digest for timing-safe comparison to prevent timing attacks.
Returns HTTP 403 for missing or invalid keys.

Usage:
    from core.api_key_auth import require_staff_api_key

    @router.post("/endpoint", dependencies=[Depends(require_staff_api_key)])
    async def my_endpoint(...):
        ...
"""
import os
import secrets
import logging
from fastapi import Header, HTTPException, Security
from fastapi.security.api_key import APIKeyHeader

logger = logging.getLogger(__name__)

_API_KEY_HEADER = APIKeyHeader(name="X-Staff-Api-Key", auto_error=False)

_VALID_KEY: str = os.environ.get("STAFF_API_KEY", "")


async def require_staff_api_key(api_key: str = Security(_API_KEY_HEADER)) -> None:
    """
    FastAPI dependency — validates X-Staff-Api-Key header.

    Rules:
        - Missing header → 403
        - Non-matching key → 403  (timing-safe comparison)
        - Valid key → passes through silently

    Raises:
        HTTPException(403) on any failure.
    """
    if not api_key:
        logger.warning("🔒 [API-KEY] Request rejected — missing X-Staff-Api-Key header")
        raise HTTPException(
            status_code=403,
            detail={"code": "MISSING_API_KEY", "message": "X-Staff-Api-Key header is required"},
        )

    if not _VALID_KEY:
        # Server misconfiguration — fail closed (deny by default)
        logger.error("🔒 [API-KEY] STAFF_API_KEY env var not set — denying all requests")
        raise HTTPException(
            status_code=503,
            detail={"code": "SERVER_MISCONFIGURED", "message": "Auth not configured"},
        )

    # Timing-safe comparison — prevents timing oracle attacks
    if not secrets.compare_digest(api_key.encode(), _VALID_KEY.encode()):
        logger.warning("🔒 [API-KEY] Request rejected — invalid X-Staff-Api-Key")
        raise HTTPException(
            status_code=403,
            detail={"code": "INVALID_API_KEY", "message": "Invalid API key"},
        )
