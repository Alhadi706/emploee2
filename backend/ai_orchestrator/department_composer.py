"""
department_composer.py
======================
Phase S10 — Department Intent Detection and Response Composition

Detects which downstream department is the target of the user's question,
then composes the appropriate structured handoff contract.

Detection strategy: keyword matching (Arabic + English) on question + context.
Confidence is scored — if nothing exceeds threshold, returns None (no handoff).

Routes to:
  handoff_contracts.build_handoff_contract(...)
"""

import logging
import re
from typing import Any, Dict, List, Optional, Tuple

from .handoff_contracts import build_handoff_contract
from .quantified_intelligence import QuantifiedIntelligence
from .deficit_estimator import DeficitEstimate

logger = logging.getLogger(__name__)

# ─── Department keyword maps ───────────────────────────────────────────────────

_DEPT_KEYWORDS: Dict[str, List[str]] = {
    "corrosion_environmental": [
        "تآكل", "أنابيب", "أنبوب", "جسر", "كابل", "شبكة المياه", "شبكة الصرف",
        "رطوبة", "ملوحة", "بكتيريا", "معدن", "صدأ", "حماية الكاثود", "corrosion",
        "pipeline", "infrastructure", "moisture", "humidity", "اهتراء", "صيانة البنية",
        "ICCP", "حماية كهروكيميائية", "تدهور الأصول", "اهتراء الأصول",
    ],
    "planning_municipality": [
        "تخطيط", "بلدية", "عمراني", "عمران", "مناطق", "مساحة خضراء",
        "استخدام الأراضي", "كثافة", "أراضي", "منطقة سكنية", "منطقة تجارية",
        "مقترح عمراني", "تغيير استخدام", "امتداد عمراني", "planning", "municipality",
        "land use", "green space", "zoning", "urban expansion", "خطة التطوير",
        "مناطق التوسع", "حديقة", "تشجير", "غطاء نباتي مدني",
    ],
    "survey_mapping": [
        "مسح", "هندسية", "كاداستر", "توثيق", "رفع مساحي", "حدود", "قطعة",
        "مخطط", "إحداثيات", "طبوغرافيا", "خريطة", "رسم", "survey", "mapping",
        "cadastre", "boundary", "footprint", "topo", "DEM", "نموذج الارتفاع",
        "مستوى سطح البحر", "بصمة المشروع",
    ],
    "executive_summary": [
        "ملخص تنفيذي", "موجز", "مدير", "قرار", "اتخاذ قرار", "تقرير إداري",
        "توصية رئيسية", "أهم النقاط", "executive", "summary", "decision",
        "management report", "brief", "القيادة", "الرئيس", "المدير العام",
        "الجهة المسؤولة", "سياسة",
    ],
}

# Weights: later-position matches get full score; exact Arabic term > partial
_DEPT_WEIGHTS: Dict[str, float] = {
    "corrosion_environmental": 1.0,
    "planning_municipality":   1.0,
    "survey_mapping":          1.0,
    "executive_summary":       0.9,  # slightly lower, many questions could seem 'executive'
}

# Minimum weighted score to trigger a handoff
_THRESHOLD = 0.25


# ─── Detector ─────────────────────────────────────────────────────────────────

def detect_department_context(
    question: str,
    context: Optional[Dict[str, Any]] = None,
) -> Optional[str]:
    """
    Score the question + context against each department keyword set.

    Returns:
        str — department type key ("corrosion_environmental" etc.) if confident
        None — if no department is clearly indicated (don't force a handoff)
    """
    text = (question or "").lower()
    # Include any explicit department hint from calling context
    ctx_hint = ""
    if context:
        ctx_hint = str(context.get("department_hint") or "").lower()

    scores: Dict[str, float] = {}

    for dept, keywords in _DEPT_KEYWORDS.items():
        matches = 0
        weight = _DEPT_WEIGHTS.get(dept, 1.0)
        for kw in keywords:
            kw_lower = kw.lower()
            if kw_lower in text or (ctx_hint and kw_lower in ctx_hint):
                matches += 1
        # Normalize by number of keywords (partial recall → lower score)
        raw_score = matches / max(1, len(keywords) * 0.3)  # expect ~30% hit for match
        scores[dept] = min(1.0, raw_score) * weight

    if not scores or max(scores.values()) < _THRESHOLD:
        return None

    best = max(scores, key=lambda k: scores[k])
    logger.debug(f"[S10 dept-detect] scores={scores} → {best}")
    return best


def detect_department_context_scored(
    question: str,
    context: Optional[Dict[str, Any]] = None,
) -> Tuple[Optional[str], Dict[str, float]]:
    """Like detect_department_context but also returns the score breakdown."""
    text = (question or "").lower()
    ctx_hint = ""
    if context:
        ctx_hint = str(context.get("department_hint") or "").lower()

    scores: Dict[str, float] = {}
    for dept, keywords in _DEPT_KEYWORDS.items():
        matches = 0
        weight = _DEPT_WEIGHTS.get(dept, 1.0)
        for kw in keywords:
            if kw.lower() in text or (ctx_hint and kw.lower() in ctx_hint):
                matches += 1
        raw_score = matches / max(1, len(keywords) * 0.3)
        scores[dept] = min(1.0, raw_score) * weight

    if not scores or max(scores.values()) < _THRESHOLD:
        return None, scores
    return max(scores, key=lambda k: scores[k]), scores


# ─── Composer ─────────────────────────────────────────────────────────────────

def compose_department_response(
    broker_ctx: Dict[str, Any],
    qi: QuantifiedIntelligence,
    deficit: DeficitEstimate,
    dept_type: str,
    trigger_reason: str = "",
    domain: str = "عام",
) -> Dict[str, Any]:
    """
    Call the appropriate handoff contract builder and return the structured contract.

    Args:
        broker_ctx:     Assembled broker context dict (from broker_merge output)
        qi:             QuantifiedIntelligence instance
        deficit:        DeficitEstimate instance
        dept_type:      Department type key (from detect_department_context)
        trigger_reason: Human-readable trigger description
        domain:         Thematic domain label (vegetation, water, etc.)

    Returns:
        Structured handoff contract dict
    """
    try:
        contract = build_handoff_contract(
            contract_type=dept_type,
            broker_ctx=broker_ctx,
            qi=qi,
            deficit=deficit,
            domain=domain,
            trigger_reason=trigger_reason,
        )
        logger.info(f"[S10 handoff] Composed '{dept_type}' contract → {len(contract)} keys")
        return contract
    except Exception as exc:
        logger.warning(f"[S10 handoff] compose failed for dept_type={dept_type}: {exc}")
        return {
            "contract_type":    dept_type,
            "contract_version": "s10",
            "error":            str(exc),
            "human_summary":    "⚠️ فشل إنشاء العقد الوظيفي — راجع السجلات.",
            "machine_usable":   {},
            "sections":         {},
        }
