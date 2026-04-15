"""
brain_v2/intent_classifier.py
يصنف السؤال إلى نية واحدة — keyword matching أولاً، LLM كـ fallback.

الأنواع المدعومة:
  QUERY   — استعلام عن بيانات (عدد، قائمة، تفاصيل)
  ACTION  — طلب إجراء (إنشاء، تعديل، تكليف)
  MONITOR — طلب تنبيهات أو أحداث إنذار مبكر
  ANALYZE — طلب تحليل ومقارنة وتوصيات
  GIS     — طلب مكاني (خريطة، موقع، مسافة)
  SUMMARY — طلب ملخص شامل أو KPIs
  HEALTH  — طلب جودة بيانات أو صحة النظام
"""
from __future__ import annotations

import json
import logging
import re
from typing import Literal

from .utils.groq_client import call_groq

logger = logging.getLogger("brain_v2.intent")

IntentType = Literal["QUERY", "ACTION", "MONITOR", "ANALYZE", "GIS", "SUMMARY", "HEALTH"]

_VALID = {"QUERY", "ACTION", "MONITOR", "ANALYZE", "GIS", "SUMMARY", "HEALTH"}

_SYSTEM = """\
أنت محرك تصنيف نية للنظام. مهمتك الوحيدة: اقرأ سؤال المستخدم وأرجع JSON بهذا الشكل الصارم:
{"intent": "...", "confidence": 0.0-1.0, "reason": "..."}

القيم المسموح بها لـ intent:
- QUERY:   استعلام عن بيانات (عدد، قائمة، تفاصيل موظفين/مشاريع/أصول/صيانة/أقسام)
- ACTION:  طلب تنفيذ إجراء (إنشاء سجل، تعديل حالة، تكليف شخص، إرسال تقرير)
- MONITOR: طلب تنبيهات أو مراقبة أو أحداث إنذار مبكر أو مخاطر
- ANALYZE: طلب تحليل مقارن، اتجاهات، توصيات، مقارنة بين فترتين
- GIS:     طلب مكاني: خريطة، موقع، مسافة، طبقة جغرافية، GIS
- SUMMARY: طلب ملخص شامل، نظرة عامة، KPIs، لوحة متابعة
- HEALTH:  جودة بيانات، بيانات مفقودة أو خاطئة، صحة النظام

قواعد:
- أعد JSON فقط بدون أي نص إضافي أو markdown أو <think> tags
- confidence بين 0.0 و 1.0
- reason جملة قصيرة تشرح سبب الاختيار
"""


def _keyword_classify(q: str) -> str | None:
    """تصنيف سريع بالكلمات المفتاحية — يعيد None إذا لم يتطابق."""
    if any(w in q for w in ["خريطة", "موقع", "مسافة", "gis", "جغرافي", "إحداثي", "coordinates", "map", "location", "nearest", "closest"]):
        return "GIS"

    # ── QUERY quantifiers تأخذ الأولوية على ACTION nouns ─────────────────
    # "كم أمر صيانة"، "عدد أوامر العمل" → QUERY وليس ACTION
    _QUERY_QUANTIFIERS = ["كم", "عدد", "how many", "ما عدد", "كمية", "إجمالي"]
    if any(w in q for w in _QUERY_QUANTIFIERS):
        return "QUERY"

    # ── ACTION — أفعال طلبية صريحة فقط (لا أسماء مبهمة مثل "أمر عمل") ──
    if any(w in q for w in [
        "أنشئ", "انشئ", "أضف", "اضف", "سجّل", "سجل",
        "افتح أمر", "فتح أمر", "ابدأ أمر", "أرسل", "ارسل", "بلّغ", "بلغ",
        "افتح طلب", "open ticket", "maintenance request",
        "كلف", "عيّن", "عين",
        "create", "insert",
    ]):
        return "ACTION"

    if any(w in q for w in ["تنبيه", "إنذار", "خطر", "مراقب", "alert", "risk", "warning", "monitor", "مشكلة عاجلة"]):
        return "MONITOR"
    if any(w in q for w in ["صحة النظام", "جودة البيانات", "health check", "بيانات مفقودة", "missing data", "incomplete"]):
        return "HEALTH"
    if any(w in q for w in ["ملخص", "نظرة عامة", "kpi", "لوحة", "summary", "dashboard", "overview", "مؤشر", "وضع اليوم", "شن وضع"]):
        return "SUMMARY"
    if any(w in q for w in ["حلل", "تحليل", "قارن", "اتجاه", "analyze", "compare", "trend", "توصية", "recommend"]):
        return "ANALYZE"
    if any(w in q for w in ["قائمة", "اسم", "تفاصيل", "list", "show", "show me",
                              "أظهر", "اعطني", "اعرض", "ما هو", "ما هي", "ما هم",
                              "من", "أين", "متى", "ما مدخلات", "مدخلات"]):
        return "QUERY"
    return None


async def classify(question: str) -> dict:
    """
    يصنف السؤال ويعيد dict: {intent, confidence, reason}.
    يستخدم keyword matching أولاً (سريع بدون LLM)، ثم LLM كـ fallback.
    عند الفشل يعيد QUERY كقيمة افتراضية آمنة.
    """
    # ── Fast keyword-based pre-classification (لا يحتاج LLM) ──────────────
    q_lower = question.lower()
    keyword_intent = _keyword_classify(q_lower)
    if keyword_intent:
        logger.info(f"[intent] '{question[:60]}' → {keyword_intent} (keyword, fast)")
        return {"intent": keyword_intent, "confidence": 0.9, "reason": "keyword match"}

    # ── LLM classification (fallback للأسئلة الغامضة) ─────────────────────
    prompt = f"السؤال: {question}"
    try:
        raw = await call_groq(
            prompt,
            system=_SYSTEM,
            temperature=0.0,
            max_tokens=256,
        )
        # إزالة وسوم <think>...</think> التي يُدرجها DeepSeek-R1
        raw_clean = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()
        # استخرج JSON حتى لو أُحيط بنص أو markdown
        match = re.search(r"\{[^}]+\}", raw_clean, re.DOTALL)
        if not match:
            raise ValueError(f"No JSON in response: {raw_clean[:200]}")
        data = json.loads(match.group())
        intent = data.get("intent", "QUERY").upper()
        if intent not in _VALID:
            intent = "QUERY"
        result = {
            "intent":     intent,
            "confidence": float(data.get("confidence", 0.8)),
            "reason":     data.get("reason", ""),
        }
        logger.info(f"[intent] '{question[:60]}' → {result['intent']} ({result['confidence']:.2f})")
        return result
    except Exception as exc:
        logger.warning(f"[intent] classification failed, defaulting to QUERY: {exc}")
        return {"intent": "QUERY", "confidence": 0.5, "reason": "fallback"}
