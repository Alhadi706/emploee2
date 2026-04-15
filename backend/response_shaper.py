"""
Response Shaper + Safe Output Filter
=====================================
Transforms raw backend API responses into user-appropriate output.

Responsibilities:
  - Shape the TEXT of a response based on user type (citizen / staff)
  - Strip internal/sensitive data from citizen-facing responses
  - Translate technical status codes to human-readable Arabic
  - Never raise — always return a safe string

No LLM is invoked. This is pure format + structure + word substitution.
"""
from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional

from user_context import UserContext, UserType

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Arabic status/urgency maps (reused from conversation_router, DRY-duplicated
# to keep this module dependency-free)
# ---------------------------------------------------------------------------

_URGENCY_AR = {
    "CRITICAL": "حالة طارئة",
    "HIGH":     "عاجل",
    "MEDIUM":   "متوسط",
    "LOW":      "عادي",
}

_STATUS_CITIZEN = {
    "submitted":         "تم استلام بلاغك",
    "under_review":      "جاري مراجعة البلاغ",
    "in_progress":       "جاري العمل عليه",
    "resolved":          "تم الحل",
    "closed":            "تم الإغلاق",
    "pending":           "في الانتظار",
    "active":            "قيد المتابعة",
    "open":              "مفتوح",
    "operation_created": "تم إنشاء طلب صيانة",
    "confirmed":         "تم تأكيد البلاغ",
}

_STATUS_STAFF = {
    "submitted":         "مُقدَّم — انتظار معالجة",
    "under_review":      "قيد المراجعة",
    "in_progress":       "تحت التنفيذ",
    "resolved":          "مُنجز",
    "closed":            "مُغلق",
    "pending":           "معلَّق",
    "active":            "نشط",
    "open":              "مفتوح",
    "operation_created": "تم فتح أمر عمل",
    "confirmed":         "مؤكَّد",
}

_STEP_TYPE_AR = {
    "department": "مراجعة إدارية",
    "role":       "مراجعة وظيفية",
    "approval":   "اعتماد",
    "execution":  "تنفيذ ميداني",
    "notification": "إشعار",
}


# ---------------------------------------------------------------------------
# Fields that must NEVER appear in citizen-facing output
# ---------------------------------------------------------------------------

_CITIZEN_BLOCKED_FIELDS = {
    "salary", "salary_grade", "national_id", "grade_id",
    "position_id", "manager_id", "hire_date", "contract_type",
    "email", "phone",                # staff contact info
    "assigned_entity_id",            # internal ID
    "operation_type",                # internal classification
    "incident_type",                 # may contain internal codes
    "severity",                      # internal triage field
    "workflow_definition",           # raw JSON template
    "workflow_instance_id",          # internal FK
    "template_id",                   # internal FK
    "correspondence_id",             # internal FK
    "step_type",                     # technical
    "action_taken",                  # internal audit
    "duration_hours",                # internal metric
    "sla_breach",                    # internal SLA
    "total_duration_hours",
}

# Regex patterns that must be scrubbed from citizen text output
_SENSITIVE_PATTERNS: List[re.Pattern] = [
    re.compile(r'\b\d{10}\b'),                     # national ID (10 digits)
    re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'),  # email
    re.compile(r'salary\s*=\s*[\d,]+', re.I),         # salary=... in output text
    re.compile(r'(?:Internal|DEBUG|Stack trace|Traceback)', re.I),          # leak signals
    re.compile(r'asyncpg|psycopg|sqlalchemy', re.I),                        # DB names
    re.compile(r'password|passwd|secret|token', re.I),                      # credential words
]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def shape_ai_response(
    raw_answer: str,
    user_ctx: UserContext,
    intent: Optional[str] = None,
) -> str:
    """
    Shape an AI/backend text answer for the given user type.

    For citizens:
      - Scrub sensitive patterns
      - Replace technical jargon with plain Arabic
      - Add a gentle framing line if intent is citizen_report/complaint

    For staff:
      - Minimal changes, add staff context prefix when intent is task-related
    """
    if user_ctx.user_type is UserType.CITIZEN:
        return _shape_for_citizen(raw_answer, intent)
    return _shape_for_staff(raw_answer, user_ctx, intent)


def filter_report_for_citizen(report: Dict[str, Any]) -> Dict[str, Any]:
    """
    Remove all internal fields from a citizen_reports / infrastructure_operations dict.
    Returns a new dict — does NOT mutate input.
    """
    out = {}
    for k, v in report.items():
        if k in _CITIZEN_BLOCKED_FIELDS:
            continue
        # Translate status fields
        if k in ("status", "operation_status"):
            out[k] = _STATUS_CITIZEN.get(str(v), str(v) if v else v)
        elif k == "urgency":
            out[k] = _URGENCY_AR.get(str(v), str(v) if v else v)
        else:
            out[k] = v
    return out


def filter_workflow_step_for_citizen(step: Dict[str, Any]) -> Dict[str, Any]:
    """Minimal safe view of a workflow step for citizen display."""
    status = step.get("status", "pending")
    return {
        "step_number": step.get("step_number"),
        "stage": _STEP_TYPE_AR.get(step.get("step_type", ""), "مرحلة تنفيذ"),
        "status": _STATUS_CITIZEN.get(status, status),
        "department": step.get("assigned_department"),
        # Do NOT expose assigned_user, assigned_role, action_taken to citizen
    }


def enrich_workflow_step_for_staff(step: Dict[str, Any]) -> Dict[str, Any]:
    """Full step view for staff — translate labels but keep all fields."""
    out = dict(step)
    status = out.get("status", "pending")
    out["status_label"]   = _STATUS_STAFF.get(status, status)
    out["step_type_label"] = _STEP_TYPE_AR.get(out.get("step_type", ""), out.get("step_type", ""))
    return out


def check_intent_allowed(intent: str, user_ctx: UserContext) -> bool:
    """Return True if the user type is permitted to use this intent."""
    return intent in user_ctx.allowed_intents


def build_intent_denied_response(intent: str, user_ctx: UserContext) -> str:
    """Citizen-safe error message when an intent is not allowed."""
    if user_ctx.user_type is UserType.CITIZEN:
        return (
            "عذراً، هذا النوع من الاستفسارات متاح فقط للموظفين المعتمدين. "
            "يمكنك تقديم بلاغ أو استفسار عام."
        )
    return f"Intent '{intent}' is not permitted for your account."


def build_access_denied_response(user_ctx: UserContext) -> str:
    """Returned when a citizen tries to access a staff-only endpoint."""
    if user_ctx.user_type is UserType.CITIZEN:
        return (
            "عذراً، هذه الخدمة مخصصة للموظفين فقط. "
            "يرجى التواصل مع الجهة المختصة."
        )
    return "Access denied — insufficient role."


# ---------------------------------------------------------------------------
# Response shaping helpers
# ---------------------------------------------------------------------------

def _scrub_citizen(text: str) -> str:
    """Remove sensitive patterns from a text string."""
    for pattern in _SENSITIVE_PATTERNS:
        text = pattern.sub("***", text)
    return text


def _replace_jargon(text: str) -> str:
    """Replace technical/internal labels with plain Arabic."""
    replacements = {
        "workflow_instance":         "طلب خدمة",
        "workflow":                  "إجراء",
        "infrastructure_operation":  "طلب صيانة",
        "citizen_report":            "بلاغ",
        "CRITICAL":                  "حالة طارئة",
        "HIGH":                      "عاجل",
        "MEDIUM":                    "عادي",
        "LOW":                       "بسيط",
        "traceback":                  "",
        "exception":                  "",
        "null":                       "غير محدد",
        "None":                       "غير محدد",
    }
    for tech, arab in replacements.items():
        text = text.replace(tech, arab)
    return text


def _shape_for_citizen(text: str, intent: Optional[str]) -> str:
    text = _scrub_citizen(text)
    text = _replace_jargon(text)

    # For case-type intents, always add a helpful framing line
    if intent in ("citizen_report", "complaint", "emergency"):
        if text and "يمكنك متابعة" not in text:
            text = text.rstrip(".")
            text = (
                "شكراً لتواصلك. "
                + text
                + "\nيمكنك متابعة حالة بلاغك عبر رقم الطلب المُرسَل إليك."
            )

    return text.strip()


def _shape_for_staff(text: str, user_ctx: UserContext, intent: Optional[str]) -> str:
    # Staff get raw technically precise text — only add a context prefix for task intents
    if intent in ("task_management", "workflow_action") and user_ctx.employee_name:
        text = f"[{user_ctx.employee_name}] " + text
    return text.strip()
