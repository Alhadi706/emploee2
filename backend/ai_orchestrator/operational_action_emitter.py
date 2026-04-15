"""
operational_action_emitter.py
==============================
D1.5 Fix 3: Rule-based structured action emission from brain pipeline.

Brain outputs were purely textual. This module emits structured action objects
based on intent_type, question keywords, and execution context — WITHOUT
touching LLM, without parser, without new DB schema.

Supported actions:
  navigate         — route to an activated department or module
  open_task        — open a specific task or task list
  open_report      — open a report or report section
  show_risk_context— surface risk/spatial alert with location

Wired into brain_gateway_internal.py AFTER orchestrator.process() returns.
Actions are merged into result["map_actions"] (existing contract field).
"""

import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger("brain.action_emitter")

# ── Navigation keyword indicators ─────────────────────────────────────────────

_NAV_KEYWORDS = [
    "اذهب", "انتقل", "افتح", "navigate", "go to", "open",
    "صفحة", "route", "department", "الإدارة", "قسم", "وحدة", "module",
]

_TASK_KEYWORDS = [
    "مهمة", "مهام", "task", "tasks", "معلق", "قيد التنفيذ",
    "مفتوح", "open task", "pending task",
]

_REPORT_KEYWORDS = [
    "تقرير", "reports", "report", "تقارير", "إحصاء", "ملخص", "summary",
    "analytics", "تحليل", "analysis",
]

_RISK_KEYWORDS = [
    "خطر", "risk", "مستوى الخطر", "تنبيه", "alert", "تحذير",
    "warning", "حادثة", "incident", "spatial risk",
    "اللواء", "منطقة", "zone", "مكاني",
]

# ── Dept name → route mapping (derived from activated_departments, supplemented by known catalog routes) ──

_KNOWN_DEPT_ROUTES: Dict[str, str] = {
    "DEPT_HR":      "/dashboard/admin-gateway/hr",
    "DEPT_FINANCE": "/dashboard/departments/finance",
    "DEPT_ADMIN":   "/dashboard/departments/admin",
    "DEPT_LEGAL":   "/dashboard/departments/legal",
    "DEPT_IT":      "/dashboard/admin-gateway/assets",
}

_DEPT_NAME_KEYWORDS: Dict[str, str] = {
    "موارد بشرية": "DEPT_HR",
    "hr": "DEPT_HR",
    "مالي": "DEPT_FINANCE",
    "المالية": "DEPT_FINANCE",
    "finance": "DEPT_FINANCE",
    "إداري": "DEPT_ADMIN",
    "الإدارة": "DEPT_ADMIN",
    "الشؤون الإداري": "DEPT_ADMIN",
    "الإدارة العامة": "DEPT_ADMIN",
    "admin": "DEPT_ADMIN",
    "قانوني": "DEPT_LEGAL",
    "القانونية": "DEPT_LEGAL",
    "legal": "DEPT_LEGAL",
    "تقنية": "DEPT_IT",
    "it": "DEPT_IT",
}

_MODULE_ROUTES: Dict[str, str] = {
    "gis": "/dashboard/gis-sovereignty",
    "gis-sovereignty": "/dashboard/gis-sovereignty",
    "command": "/dashboard/command-center",
    "command-center": "/dashboard/command-center",
    "لوحة القيادة": "/dashboard",
    "قيادة": "/dashboard/command-center",
    "dashboard": "/dashboard",
    "admin-gateway": "/dashboard/admin-gateway",
}


def _question_contains(question: str, keywords: List[str]) -> bool:
    q = question.lower()
    return any(kw.lower() in q for kw in keywords)


def _resolve_dept_route(question: str, activated_departments: List[Dict]) -> Optional[Dict]:
    """
    Tries to match question text against activated department names and codes.
    Returns {code, name_ar, route} or None.
    """
    q = question.lower()

    # First: match against activated departments (real DB data)
    for dept in activated_departments:
        name = (dept.get("name_ar") or "").lower()
        code = dept.get("code", "")
        if name and name in q:
            route = dept.get("route") or _KNOWN_DEPT_ROUTES.get(code) or \
                    f"/dashboard/departments/{code.lower().replace('dept_', '')}"
            return {"code": code, "name_ar": dept.get("name_ar"), "route": route}

    # Fallback: keyword map for common names
    for keyword, code in _DEPT_NAME_KEYWORDS.items():
        if keyword in q:
            # Only emit if this dept is in activated_departments (or no info available)
            activated_codes = {d.get("code") for d in activated_departments}
            if not activated_departments or code in activated_codes:
                route = _KNOWN_DEPT_ROUTES.get(code, f"/dashboard/departments/{code.lower().replace('dept_', '')}")
                return {"code": code, "name_ar": keyword, "route": route}

    return None


def emit_operational_actions(
    intent_type: str,
    question: str,
    context: Dict[str, Any],
    exec_result: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """
    Main entry point. Returns list of structured action objects.
    Each action: {"type": str, ...payload}

    Called AFTER orchestrator.process() in brain_gateway_internal.
    Non-fatal — exceptions return empty list.
    """
    actions: List[Dict[str, Any]] = []

    try:
        activated_departments: List[Dict] = context.get("activated_departments") or []
        module: Optional[str] = context.get("module")
        location: Optional[Dict] = context.get("location")
        entity_type: Optional[str] = context.get("entity_type")

        # ── ACTION: navigate ─────────────────────────────────────────────────
        is_nav = _question_contains(question, _NAV_KEYWORDS) or intent_type == "action"

        if is_nav:
            dept_match = _resolve_dept_route(question, activated_departments)
            if dept_match:
                actions.append({
                    "type":    "navigate",
                    "route":   dept_match["route"],
                    "label":   dept_match.get("name_ar", dept_match["code"]),
                    "dept_code": dept_match["code"],
                    "source":  "dept_activation",
                })
                logger.info(f"🧭 [EMITTER] navigate → {dept_match['route']}")

            else:
                # Fallback: keyword-match question directly against module routes
                q_lower = question.lower()
                module_route = None
                module_label = None
                if module and module in _MODULE_ROUTES:
                    module_route = _MODULE_ROUTES[module]
                    module_label = module
                else:
                    for kw, route in _MODULE_ROUTES.items():
                        if kw.lower() in q_lower:
                            module_route = route
                            module_label = kw
                            break
                if module_route:
                    actions.append({
                        "type":   "navigate",
                        "route":  module_route,
                        "label":  module_label or module_route,
                        "source": "module_context",
                    })
                    logger.info(f"🧭 [EMITTER] navigate → {module_route} (module)")

        # ── ACTION: open_task ────────────────────────────────────────────────
        if _question_contains(question, _TASK_KEYWORDS) or intent_type in ("query", "action"):
            data = exec_result.get("data") or {}
            tasks = data.get("tasks") or data.get("pending_tasks") or []
            if tasks or _question_contains(question, _TASK_KEYWORDS):
                task_count = len(tasks) if isinstance(tasks, list) else None
                actions.append({
                    "type":       "open_task",
                    "route":      "/dashboard/command-center",
                    "label":      "قائمة المهام",
                    "task_count": task_count,
                    "source":     "task_intent",
                })
                logger.info(f"📋 [EMITTER] open_task (count={task_count})")

        # ── ACTION: open_report ──────────────────────────────────────────────
        if _question_contains(question, _REPORT_KEYWORDS) or intent_type == "report":
            actions.append({
                "type":   "open_report",
                "route":  "/dashboard/command-center",
                "label":  "التقارير التشغيلية",
                "source": "report_intent",
            })
            logger.info("📄 [EMITTER] open_report")

        # ── ACTION: show_risk_context ────────────────────────────────────────
        if _question_contains(question, _RISK_KEYWORDS) or intent_type in ("anomaly", "spatial"):
            risk_payload: Dict[str, Any] = {
                "type":        "show_risk_context",
                "route":       "/dashboard/gis-sovereignty",
                "label":       "سياق المخاطر",
                "source":      "risk_intent",
            }
            if location:
                risk_payload["lat"] = location.get("lat")
                risk_payload["lon"] = location.get("lon")
            if entity_type:
                risk_payload["entity_type"] = entity_type
            actions.append(risk_payload)
            logger.info(f"🔴 [EMITTER] show_risk_context (location={bool(location)})")

    except Exception as exc:
        logger.warning(f"⚠️ [EMITTER] action emission failed (non-fatal): {exc}")

    return actions
