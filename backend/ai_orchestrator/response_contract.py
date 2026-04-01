"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Phase 13D — Unified Response / Error Contract

المبدأ الحاكم:
  كل مسار إجابة في النظام يجب أن يعيد إما:
    ① make_success_response(...) — ناجح، مستند، مرتكز
    ② make_error_response(...)  — فشل منظم، لا نص حر، لا اختلاق
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

القانون الصارم:
  ❌ لا يُعاد نص عربي أو إنجليزي مشفر (hardcoded) كنتيجة ذكاء اصطناعي
  ❌ ممنوع استخدام رسائل ثابتة مشفرة باللغة الطبيعية كردود على المستخدم
  ✅ يُعاد error.code + error.message دائماً عند الفشل
  ✅ response: null عند غياب البيانات — لا اختراع
"""

from enum import Enum
from typing import Any, Dict, List, Optional


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# رموز الخطأ المعيارية
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class ErrorCode(str, Enum):
    # نماذج اللغة
    LLM_UNAVAILABLE       = "llm_unavailable"        # كل النماذج فشلت
    LLM_EMPTY_OUTPUT      = "llm_empty_output"        # النموذج أعاد نصاً فارغاً

    # البيانات
    NO_DATA               = "no_data"                 # استعلام ناجح، النتيجة فارغة (grounded)
    UNSUPPORTED_QUERY     = "unsupported_query"       # نوع الاستعلام غير مدعوم بعد
    PERSISTENCE_FAILURE   = "persistence_failure"     # فشل حفظ البيانات

    # النظام
    SYSTEM_ERROR          = "system_error"            # استثناء غير متوقع
    TENANT_MISSING        = "tenant_missing"          # X-Tenant-ID مفقود
    PROJECT_MISSING       = "project_missing"         # project_id مفقود لاستعلام يستلزمه
    LEGACY_DISABLED       = "legacy_disabled"         # endpoint قديم تم إيقافه

    # البوابة
    GATEWAY_TIMEOUT       = "gateway_timeout"         # المنسق استغرق وقتاً طويلاً
    CONTEXT_INCOMPLETE    = "context_incomplete"      # السياق غير كافٍ لإجابة دقيقة


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# بانيو الاستجابة الموحدة
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def make_success_response(
    response: str,
    *,
    decision: Optional[Dict[str, Any]] = None,
    prediction: Optional[Dict[str, Any]] = None,
    simulation: Optional[Dict[str, Any]] = None,
    metadata: Optional[Dict[str, Any]] = None,
    confidence: float = 0.85,
    map_actions: Optional[List[Dict[str, Any]]] = None,
    grounded: bool = True,
) -> Dict[str, Any]:
    """
    بناء استجابة ناجحة موحدة.
    يُستخدم من كل router يستقبل نتيجة brain_gateway_internal ناجحة.

    القاعدة: response يجب أن يكون نصاً حقيقياً من LLM أو المحرك.
             لا يُمرَّر نص مشفر كـ response.
    """
    return {
        "response": response,
        "decision": decision,
        "prediction": prediction,
        "simulation": simulation,
        "map_actions": map_actions,
        "confidence": confidence,
        "grounded": grounded,
        "metadata": metadata or {},
        "error": None,
    }


def make_error_response(
    code: ErrorCode,
    message: str,
    *,
    details: Any = None,
    metadata: Optional[Dict[str, Any]] = None,
    grounded: bool = False,
) -> Dict[str, Any]:
    """
    بناء استجابة فشل موحدة.
    يُستخدم عند أي حالة خطأ عوضاً عن إعادة نص عربي مشفر.

    القانون: استخدم make_error_response(ErrorCode.SYSTEM_ERROR, str(e))
    بدلاً من إعادة نصوص ثابتة مشفرة باللغة الطبيعية.
    """
    return {
        "response": None,
        "decision": None,
        "prediction": None,
        "simulation": None,
        "map_actions": None,
        "confidence": 0.0,
        "grounded": grounded,
        "metadata": metadata or {},
        "error": {
            "code": code.value,
            "message": message,
            "details": details,
        },
    }


def make_no_data_response(
    query_context: str,
    *,
    metadata: Optional[Dict[str, Any]] = None,
    project_id: Optional[str] = None,
    tenant_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    نتيجة فارغة بشكل مرتكز (grounded empty result).
    الفرق الجوهري بين no_data وSystem_error:
      no_data    → الاستعلام نجح، لا توجد سجلات فعلاً
      system_error → الاستعلام نفسه فشل

    القانون: لا يُعاد نص "لا توجد بيانات" مشفر — يُعاد error.code = "no_data"
             والـ LLM / Frontend يترجم هذا بدلاً من اختراعه.
    """
    ctx_meta = {
        "query_context": query_context,
        "no_data_grounded": True,
        **({"project_id": project_id} if project_id else {}),
        **({"tenant_id": tenant_id} if tenant_id else {}),
        **(metadata or {}),
    }
    return {
        "response": None,
        "decision": None,
        "prediction": None,
        "simulation": None,
        "map_actions": None,
        "confidence": 1.0,   # الثقة عالية — الجواب الصحيح هو "لا يوجد"
        "grounded": True,    # هذا جواب مرتكز حقيقي (لا اختراع)
        "metadata": ctx_meta,
        "error": {
            "code": ErrorCode.NO_DATA.value,
            "message": f"no_data: {query_context}",
            "details": None,
        },
    }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# دالة مساعدة — تحقق من صحة استجابة brain_gateway_internal
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def extract_brain_response(result: Dict[str, Any]) -> str | None:
    """
    يستخرج نص الاستجابة من نتيجة brain_gateway_internal.
    يعيد None إذا كان النص فارغاً أو غير موجود — لا يعيد نصاً بديلاً.

    القاعدة: الـ router هو المسؤول عن بناء error_response إذا عاد None.
             لا يختار الـ router نصاً بديلاً بنفسه.
    """
    text = result.get("response") or result.get("answer")
    if not text or not str(text).strip():
        return None
    return str(text).strip()
