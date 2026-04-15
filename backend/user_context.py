"""
User Context Classifier
=======================
Determines whether a user is a CITIZEN or a STAFF member, and what
that means for the message flow.

Classification logic (in priority order):
  1. Explicit `user_type` in request metadata → use as-is
  2. Channel signal:
       - telegram / whatsapp / sms → CITIZEN by default
       - webchat / mobile → check DB employee directory
       - internal / api / staff_portal → STAFF
  3. DB lookup in v_employee_directory by user_id (CITIZEN if not found)

Design rules:
  - Stateless function — no cache, no side-effects
  - Silently degrades to CITIZEN on any DB error (safe default)
  - Never raises; always returns a UserContext
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# User type enum
# ---------------------------------------------------------------------------

class UserType(str, Enum):
    CITIZEN = "citizen"
    STAFF   = "staff"


# ---------------------------------------------------------------------------
# Context object (immutable-ish dataclass)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class UserContext:
    user_id: str
    user_type: UserType
    channel: str
    # Staff extras (None for citizens)
    employee_name:  Optional[str]  = None
    role_title:     Optional[str]  = None
    department:     Optional[str]  = None
    # Permitted intents
    allowed_intents: tuple = field(default_factory=tuple)
    # Internal flags
    can_access_internal_data: bool = False
    can_submit_reports:       bool = True
    is_staff:                 bool = False

    # Human-readable summary (for logging)
    def __str__(self) -> str:
        return (
            f"UserContext({self.user_type.value}, channel={self.channel}, "
            f"user_id={self.user_id[:12]}..., staff={self.is_staff})"
        )


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# Channels where the sender is assumed to be a citizen unless overridden
_CITIZEN_CHANNELS = {"telegram", "whatsapp", "sms", "voice"}

# Channels where the sender might be staff (webchat, mobile, internal portals)
_AMBIGUOUS_CHANNELS = {"web", "webchat", "mobile", "internal", "api", "staff_portal"}

# Explicit staff-only channels (always staff, no DB lookup needed)
_STAFF_CHANNELS = {"internal", "api", "staff_portal"}

# Intent lists
_CITIZEN_INTENTS = (
    "inquiry",
    "citizen_report",
    "complaint",
    "feedback",
    "emergency",
    "service_request",
)

_STAFF_INTENTS = (
    "inquiry",
    "citizen_report",
    "complaint",
    "feedback",
    "emergency",
    "service_request",
    "analysis_query",
    "data_access",
    "workflow_action",
    "task_management",
    "reporting",
    "admin",
)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

async def classify_user(
    user_id: str,
    channel: str,
    db_pool: Optional[Any] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> UserContext:
    """
    Classify a user as CITIZEN or STAFF.

    Parameters
    ----------
    user_id : str
    channel : str
        One of: telegram, whatsapp, sms, voice, web, webchat, mobile, internal, api, staff_portal
    db_pool : asyncpg pool (optional)
        When supplied, allows DB-based staff confirmation for ambiguous channels.
    metadata : dict (optional)
        May contain ``user_type`` ('citizen'|'staff') or ``role`` to override.

    Returns
    -------
    UserContext — never raises
    """
    meta = metadata or {}
    channel_lower = (channel or "").lower()

    # 1. Explicit override in metadata
    explicit = (meta.get("user_type") or "").lower()
    if explicit in ("citizen", "staff"):
        user_type = UserType(explicit)
        if user_type is UserType.STAFF:
            return _staff_context(user_id, channel_lower, meta)
        return _citizen_context(user_id, channel_lower)

    # 2. Hard-coded staff channels — no DB lookup needed
    if channel_lower in _STAFF_CHANNELS:
        return _staff_context(user_id, channel_lower, meta)

    # 3. Hard-coded citizen channels — still allow DB lookup to upgrade to staff
    if channel_lower in _CITIZEN_CHANNELS:
        # Telegram/WhatsApp employees also use these channels.
        # Only try DB if pool is available; default = citizen (safe)
        if db_pool:
            emp = await _lookup_employee(db_pool, user_id)
            if emp:
                return _staff_context(user_id, channel_lower, {}, emp_row=emp)
        return _citizen_context(user_id, channel_lower)

    # 4. Ambiguous channels (web, mobile) — DB lookup required
    if db_pool:
        emp = await _lookup_employee(db_pool, user_id)
        if emp:
            return _staff_context(user_id, channel_lower, {}, emp_row=emp)

    # Default: citizen (safest)
    return _citizen_context(user_id, channel_lower)


def is_staff_user_id(user_id: str) -> bool:
    """
    Lightweight heuristic: does the user_id look like a staff identifier?
    Staff IDs typically look like: EMP-0001, staff_xxx, or UUIDs with dept prefix.
    Citizens typically look like: telegram chat_id (all digits or tg_xxx).
    Used when DB is unavailable.
    """
    if not user_id:
        return False
    uid = user_id.lower()
    return (
        uid.startswith(("emp", "staff_", "hr_", "sys_", "admin"))
        or "_dept_" in uid
        or "_role_" in uid
    )


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

def _citizen_context(user_id: str, channel: str) -> UserContext:
    return UserContext(
        user_id=user_id,
        user_type=UserType.CITIZEN,
        channel=channel,
        allowed_intents=_CITIZEN_INTENTS,
        can_access_internal_data=False,
        can_submit_reports=True,
        is_staff=False,
    )


def _staff_context(
    user_id: str,
    channel: str,
    meta: Dict,
    emp_row: Optional[Any] = None,
) -> UserContext:
    name = dept = role = None
    if emp_row:
        name = emp_row.get("full_name_ar") or emp_row.get("full_name")
        role = emp_row.get("role_title")
        dept = emp_row.get("department_name")
    else:
        name = meta.get("employee_name")
        role = meta.get("role") or meta.get("role_title")
        dept = meta.get("department")

    return UserContext(
        user_id=user_id,
        user_type=UserType.STAFF,
        channel=channel,
        employee_name=name,
        role_title=role,
        department=dept,
        allowed_intents=_STAFF_INTENTS,
        can_access_internal_data=True,
        can_submit_reports=True,
        is_staff=True,
    )


async def _lookup_employee(db_pool: Any, user_id: str) -> Optional[Dict]:
    """
    Look up user_id in v_employee_directory.
    Returns a plain dict or None. Never raises.
    """
    try:
        async with db_pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                SELECT full_name, full_name_ar, role_title, department_name, employment_status
                FROM public.v_employee_directory
                WHERE user_id = $1 AND employment_status = 'active'
                LIMIT 1
                """,
                user_id,
            )
            if row:
                return dict(row)
            return None
    except Exception as exc:
        logger.debug("Employee DB lookup failed for %s: %s", user_id, exc)
        return None
