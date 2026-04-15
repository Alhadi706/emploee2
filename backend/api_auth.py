"""
API Authentication — Pilot-Safe Staff Auth
==========================================
Minimal FastAPI Depends()-based auth for staff-only and internal endpoints.

Auth model:
    Static API key validated via:
      - X-Staff-Token: <key>          (preferred — for internal service calls)
      - Authorization: Bearer <key>   (standard — for browser/API clients)

Key source:
    STAFF_API_KEY env var.
    If absent, a secure key is auto-generated for the session and printed
    to the log so operators can copy it into backend/.env.

Usage — individual endpoint:
    from api_auth import require_staff_auth
    from fastapi import Depends

    @router.get("/staff-only")
    async def my_endpoint(_: str = Depends(require_staff_auth)):
        ...

Usage — all routes in a router:
    router = APIRouter(dependencies=[Depends(require_staff_auth)])

Pilot scope:
    This is NOT a full JWT/OAuth2 production auth layer.
    It prevents unauthenticated direct API access during the controlled pilot.
    Replace with OAuth2/JWT + role claims before public-scale launch.

Security properties:
    - Constant-time comparison (secrets.compare_digest) prevents timing attacks
    - 401 with WWW-Authenticate: Bearer on failure
    - No token in error response body (opaque rejection)
    - Works over internal loopback (gateway → API) and external HTTPS
"""

from __future__ import annotations

import logging
import os
import secrets
from typing import Optional

from fastapi import Header, HTTPException, status

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Key Bootstrap
# ---------------------------------------------------------------------------

def _load_or_generate_key() -> str:
    """
    Load STAFF_API_KEY from env, or auto-generate a secure random key.
    Auto-generated key is valid only for this process lifetime unless saved.
    """
    key = (os.getenv("STAFF_API_KEY") or "").strip()
    if key:
        logger.info("api_auth: STAFF_API_KEY loaded from environment (%d chars)", len(key))
        return key

    key = secrets.token_urlsafe(32)
    os.environ["STAFF_API_KEY"] = key
    logger.warning(
        "\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "⚠️  STAFF_API_KEY not found in environment.\n"
        "    Auto-generated for this session:\n"
        "\n"
        "    %s\n"
        "\n"
        "    Persist this key by adding to backend/.env:\n"
        "    STAFF_API_KEY=%s\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        key,
        key,
    )
    return key


# Module-level singleton — resolved once at import time.
STAFF_API_KEY: str = _load_or_generate_key()


# ---------------------------------------------------------------------------
# Auth Dependency
# ---------------------------------------------------------------------------

_UNAUTHORIZED = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="مطلوب رمز مصادقة للوصول إلى هذا المسار. تواصل مع مدير النظام.",
    headers={"WWW-Authenticate": "Bearer"},
)


async def require_staff_auth(
    x_staff_token: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
) -> str:
    """
    FastAPI Depends() — validate staff token.

    Accepts:
      X-Staff-Token: <key>
      Authorization: Bearer <key>

    Returns the validated token string; raises HTTP 401 on failure.
    """
    # Extract bearer token from Authorization header if present
    bearer: Optional[str] = None
    if authorization and authorization.lower().startswith("bearer "):
        bearer = authorization[7:].strip()

    provided = x_staff_token or bearer

    if not provided:
        logger.debug("api_auth: request rejected — no token provided")
        raise _UNAUTHORIZED

    # Constant-time comparison prevents timing-based key enumeration
    if not secrets.compare_digest(provided.encode(), STAFF_API_KEY.encode()):
        logger.warning("api_auth: request rejected — invalid token")
        raise _UNAUTHORIZED

    return provided
