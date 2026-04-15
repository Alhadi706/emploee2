"""
Grounding Context Builder — Phase D3
=====================================

Minimal helper that extracts institutional context from norm.context
and formats it as a prompt-ready Arabic string.

Rules:
  - No DB access. No LLM calls. Deterministic output only.
  - Stays under 120 lines.
  - Used by response_synthesizer._synthesize_no_data()
    and response_synthesizer._build_phrasing_prompt() no-data branch.
"""

from typing import Dict, Any, Optional, List

_ENTITY_LABELS: Dict[str, str] = {
    "public_company":  "شركة عامة (قطاع عام)",
    "municipality":    "بلدية",
    "ministry":        "وزارة",
    "government_dept": "جهة حكومية",
    "private_company": "شركة خاصة",
    "ngo":             "منظمة غير حكومية",
    "authority":       "هيئة أو سلطة",
}

_ROLE_LABELS: Dict[str, str] = {
    "tenant_admin":  "مسؤول المنصة",
    "dept_director": "مدير قسم",
    "manager":       "مدير",
    "staff":         "موظف",
    "auditor":       "مدقق مالي / رقابي",
    "citizen":       "مواطن",
    "supervisor":    "مشرف",
}


def build_grounding_context_block(
    context: Dict[str, Any],
    map_actions: Optional[List[Dict]] = None,
) -> str:
    """
    Returns a formatted Arabic string summarising available institutional
    context. Used to inject into LLM prompts so it gives an informed
    response instead of a generic "no data" message.

    Never invents data. Only reflects what is already in norm.context.
    """
    lines: List[str] = []

    entity_type = context.get("entity_type")
    if entity_type:
        label = _ENTITY_LABELS.get(entity_type, entity_type)
        lines.append(f"نوع الجهة: {label}")

    user_role = context.get("user_role")
    if user_role:
        label = _ROLE_LABELS.get(user_role, user_role)
        lines.append(f"دور المستخدم: {label}")

    activated_departments: List[Dict] = context.get("activated_departments") or []
    if activated_departments:
        dept_names = [
            d.get("name_ar") or d.get("code", "")
            for d in activated_departments[:8]
        ]
        lines.append(
            f"الأقسام المفعّلة ({len(activated_departments)}): {', '.join(dept_names)}"
        )

    if not lines:
        return ""

    block = "السياق المؤسسي المتاح:\n" + "\n".join(f"• {l}" for l in lines)

    # Mention available actions for text-action alignment (no hallucination)
    if map_actions:
        nav_acts = [a for a in map_actions if a.get("type") == "navigate"]
        other_acts = [a for a in map_actions if a.get("type") != "navigate"]
        action_hints: List[str] = []
        if nav_acts:
            route_labels = [a.get("label") or a.get("route", "") for a in nav_acts[:3]]
            action_hints.append("التنقل: " + "، ".join(route_labels))
        for act in other_acts[:2]:
            act_type = act.get("type", "")
            lbl = act.get("label", "")
            if act_type == "open_task":
                action_hints.append(f"عرض المهام: {lbl}")
            elif act_type == "open_report":
                action_hints.append(f"فتح تقرير: {lbl}")
            elif act_type == "show_risk_context":
                action_hints.append(f"سياق المخاطر: {lbl}")
        if action_hints:
            block += "\nالإجراءات المتاحة: " + " | ".join(action_hints)

    return block


def build_safe_fallback_prompt(
    user_query: str,
    context: Dict[str, Any],
    map_actions: Optional[List[Dict]] = None,
) -> str:
    """
    Builds an LLM prompt for when no operational data is found.

    Guarantees:
    - Context-aware (uses activated_departments, entity_type, role)
    - Non-hallucinating (explicit prohibition on invented data)
    - Actionable (mentions available actions if any)
    - Produces 2-4 sentences, not just one "no data" line
    """
    ctx_block = build_grounding_context_block(context, map_actions)

    parts = [
        f"السؤال: {user_query}",
        "",
        "الوضع: لا توجد بيانات تشغيلية محددة لهذا الاستعلام في قاعدة البيانات.",
    ]

    if ctx_block:
        parts += ["", ctx_block]

    parts += [
        "",
        "التعليمات الصارمة للرد:",
        "1. اكتب 2-4 جمل عربية واضحة.",
        "2. اذكر ما لم يُعثر عليه بالتحديد (بدون اختراع أرقام).",
        "3. إذا توفّر سياق مؤسسي أعلاه، استخدمه لتوجيه المستخدم للقسم أو الإجراء المناسب.",
        "4. إذا ذُكرت إجراءات متاحة أعلاه، أشَر إليها باختصار في نهاية الرد.",
        "5. ممنوع منعاً باتاً: اختراع أرقام أو حقائق أو بيانات لم تُذكر.",
        "6. ممنوع: إرجاع جملة واحدة فارغة مثل 'لا أعلم' أو 'لا توجد معلومات' فقط.",
        "",
        "الرد:",
    ]

    return "\n".join(parts)
