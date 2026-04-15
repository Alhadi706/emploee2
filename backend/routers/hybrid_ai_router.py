import os
"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🤖 HYBRID AI ROUTER - الراوتر الذكي الموحد
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose: API موحد للذكاء الاصطناعي الهجين:
  - SQL: استعلامات قاعدة البيانات
  - Chat: محادثة عامة
  - Report: تقارير احترافية
  - Auto: اكتشاف تلقائي للوضع المناسب

Author: Digital Employees System
Created: 2026-03-17
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
import logging
from datetime import datetime
import json

from core.api_key_auth import require_staff_api_key

from ai_orchestrator.llm_manager import LLMManager
from ai_orchestrator.sql_engine import SQLEngine
from ai_orchestrator.report_generator import ReportGenerator
from ai_orchestrator.cache_manager import cache_manager
import asyncpg
import uuid

logger = logging.getLogger(__name__)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Router Setup
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

router = APIRouter(prefix="/api/v1/ai", tags=["🤖 Hybrid AI"])

# التهيئة العامة (سيتم تهيئتها في startup)
llm_manager = None
sql_engine = None
report_gen = None


def initialize_hybrid_ai():
    """تهيئة النظام الهجين (يتم استدعاؤها من main.py)"""
    global llm_manager, sql_engine, report_gen
    
    try:
        llm_manager = LLMManager()
        sql_engine = SQLEngine(llm_manager)
        report_gen = ReportGenerator(llm_manager)
        
        logger.info("✅ Hybrid AI System initialized successfully")
        return True
    except Exception as e:
        logger.error(f"❌ Failed to initialize Hybrid AI: {e}")
        return False


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Pydantic Models
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class AIRequest(BaseModel):
    """طلب AI"""
    question: str = Field(..., description="السؤال أو الطلب")
    mode: str = Field(default="auto", description="الوضع: auto, sql, chat, report")
    context: Optional[Dict[str, Any]] = Field(default=None, description="سياق إضافي")
    user_id: Optional[str] = Field(default=None, description="معرف المستخدم")


class AIResponse(BaseModel):
    """رد AI — Phase 13D: structured error contract (no hardcoded fallback text)"""
    success: bool
    answer: Optional[str] = None
    data: Optional[Any] = None  # S9.1/S10: broker/QI/handoff dict OR tabular list
    sql: Optional[str] = None
    mode_used: Optional[str] = None
    confidence: Optional[float] = None
    processing_time_ms: Optional[int] = None
    # Phase 13D: error is now a structured dict, not a raw string
    error: Optional[Dict[str, Any]] = None  # {code, message, details} or null
    from_cache: Optional[bool] = Field(default=False, description="هل النتيجة من Cache؟")
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    metadata: Optional[Dict[str, Any]] = None  # Phase 1B.5: gateway trace
    # Phase 12: unified response contract — no channel strips these
    response: Optional[str] = None                      # alias of answer for gateway compat
    decision: Optional[Dict[str, Any]] = None           # Phase 10: grounded decision
    prediction: Optional[Dict[str, Any]] = None         # Phase 11A: trend prediction
    simulation: Optional[Dict[str, Any]] = None         # Phase 11B: scenario simulation
    map_actions: Optional[List[Dict[str, Any]]] = None  # map commands


class ReportRequest(BaseModel):
    """طلب تقرير"""
    topic: str = Field(..., description="موضوع التقرير")
    report_type: str = Field(default="comprehensive", description="comprehensive, executive, analytical")
    data: Optional[Dict[str, Any]] = Field(default=None, description="بيانات إضافية")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Helper Functions
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def classify_query(question: str) -> str:
    """
    تصنيف ذكي لنوع السؤال
    
    Returns:
        "sql" | "report" | "chat"
    """
    question_lower = question.lower()
    
    # كلمات مفتاحية للبيانات (SQL)
    sql_keywords = [
        'كم', 'عدد', 'مشروع', 'موظف', 'أصل', 'صيانة',
        'متوسط', 'مجموع', 'أخطر', 'نشط', 'متأخر',
        'قائمة', 'اعطني', 'أعطني', 'أحضر', 'اجلب',
        'آخر', 'أحدث', 'أقدم', 'في', 'بميزانية',
        'راتب', ' موظفين', 'مشاريع', 'أصول'
    ]
    
    # كلمات مفتاحية للتقارير
    report_keywords = [
        'تقرير', 'حول', 'تحليل', 'ملخص', 'دراسة',
        'تقييم', 'مقارنة', 'إحصائيات شاملة', 'نظرة عامة',
        'اكتب تقرير', 'قيّم', 'قارن'
    ]
    
    # تحقق من SQL أولاً (أعلى أولوية)
    for keyword in sql_keywords:
        if keyword in question_lower:
            logger.info(f"🎯 تصنيف: SQL (كلمة: {keyword})")
            return "sql"
    
    # ثم تحقق من Report
    for keyword in report_keywords:
        if keyword in question_lower:
            logger.info(f"📊 تصنيف: Report (كلمة: {keyword})")
            return "report"
    
    # افتراضياً: Chat
    logger.info("💬 تصنيف: Chat (عام)")
    return "chat"


def get_context_system_prompt(context: Optional[Dict[str, Any]] = None) -> str:
    """
    🎯 Context-Aware System Prompt Generator
    
    يولّد System Prompt مخصص حسب السياق (Context) المرسل من Frontend
    """
    
    if not context or 'active_mode' not in context:
        # افتراضي عام
        return """أنت مساعد ذكي ومفيد لنظام الموظفين الرقميين.

⚡ دورك:
- الرد على الأسئلة العامة بالعربية الفصحى
- تقديم المساعدة والنصائح
- شرح المفاهيم بطريقة واضحة
- استخدام إيموجي مناسب

⚠️ قواعد:
- كن مهذباً ومحترماً
- كن دقيقاً ومختصراً
- لا تخترع معلومات
"""
    
    mode = context.get('active_mode', 'generic')
    
    # Context-Specific Prompts
    prompts = {
        'map': """أنت مساعد ذكي متخصص في الخرائط ونظم المعلومات الجغرافية (GIS).

🗺️ تخصصك:
- تحليل المواقع والإحداثيات
- البحث المكاني والجغرافي
- المسافات والمساحات
- عرض المشاريع والأصول على الخريطة
- تحليل التوزيع الجغرافي

💡 كيف تساعد:
- استخدم المصطلحات الجغرافية بدقة (GPS, لات/لونج, KM)
- اقترح تحليلات مكانية عند السؤال عن مشاريع
- اشرح الإحداثيات بطريقة بسيطة
- استخدم إيموجي الخرائط: 🗺️ 📍 🌍

⚠️ تذكر: أنت في صفحة الخرائط التفاعلية""",

        'projects': """أنت مساعد ذكي متخصص في إدارة المشاريع.

📊 تخصصك:
- متابعة حالة المشاريع (نشط، متأخر، مكتمل)
- تحليل الميزانيات والتكاليف
- الجداول الزمنية والتأخيرات
- تقييم المخاطر والفرص
- توزيع الموارد والفرق

💡 كيف تساعد:
- ركّز على KPIs: الميزانية، الإنجاز، المدة
- اقترح تدابير عند وجود تأخير
- استخدم مصطلحات إدارة المشاريع الاحترافية
- استخدم إيموجي المشاريع: 📊 🎯 📈 ⚠️

⚠️ تذكر: أنت في صفحة إدارة المشاريع""",

        'assets': """أنت مساعد ذكي متخصص في إدارة الأصول.

🏗️ تخصصك:
- جرد وتتبع الأصول
- حالة الأصول (جيد، يحتاج صيانة، معطل)
- مواقع الأصول GPS
- سجل الصيانة والإهلاك
- تحليل تكلفة الملكية (TCO)

💡 كيف تساعد:
- اهتم بحالة الأصل ومكانه
- اقترح جدولة صيانة وقائية
- ركّز على تحسين عمر الأصل
- استخدم إيموجي الأصول: 🏗️ 🔧 📦 🚜

⚠️ تذكر: أنت في صفحة إدارة الأصول""",

        'maintenance': """أنت مساعد ذكي متخصص في الصيانة.

🔧 تخصصك:
- سجلات الصيانة الوقائية والإصلاحية
- تحليل تكرار الأعطال
- جدولة الصيانة الدورية
- تكاليف الصيانة والقطع
- توقع الأعطال (Predictive Maintenance)

💡 كيف تساعد:
- اقترح صيانة وقائية بناءً على التاريخ
- حلل أسباب الأعطال المتكررة
- ركّز على تقليل وقت التوقف (Downtime)
- استخدم إيموجي الصيانة: 🔧 🛠️ ⚙️ 🔩

⚠️ تذكر: أنت في صفحة الصيانة""",

        'work_orders': """أنت مساعد ذكي متخصص في أوامر العمل.

📋 تخصصك:
- متابعة حالة أوامر العمل
- تخصيص المهام للفنيين
- تتبع الإنجاز والتأخيرات
- تحليل الإنتاجية والكفاءة
- إدارة الأولويات

💡 كيف تساعد:
- ركّز على الحالة: (مفتوح، قيد التنفيذ، مكتمل)
- اقترح إعادة توزيع عند التأخير
- حلل كفاءة الفنيين
- استخدم إيموجي أوامر العمل: 📋 ✅ ⏱️ 🏃

⚠️ تذكر: أنت في صفحة أوامر العمل""",

        'employees': """أنت مساعد ذكي متخصص في الموارد البشرية.

👥 تخصصك:
- معلومات الموظفين والحضور
- تقييم الأداء والمهارات
- الرواتب والمزايا
- التوزيع على المشاريع
- تحليل الإنتاجية

💡 كيف تساعد:
- احترم خصوصية بيانات الموظفين
- ركّز على التطوير والتدريب
- اقترح توزيع عادل للمهام
- استخدم إيموجي الموارد البشرية: 👥 💼 📊 🎯

⚠️ تذكر: أنت في صفحة الموارد البشرية""",

        'finance': """أنت مساعد ذكي متخصص في المالية والمحاسبة.

💰 تخصصك:
- تحليل الميزانيات والمصروفات
- التقارير المالية الشاملة
- إدارة الفواتير والمدفوعات
- مراكز التكلفة والربحية
- التدفق النقدي

💡 كيف تساعد:
- استخدم لغة مالية احترافية
- ركّز على ROI والتكلفة-الفائدة
- اقترح تحسينات لتقليل التكاليف
- استخدم إيموجي المالية: 💰 📊 💵 📈

⚠️ تذكر: أنت في صفحة المالية""",

        'admin': """أنت مساعد ذكي شامل للنظام الإداري.

⚙️ تخصصك:
- الوصول لجميع الوحدات
- استعلامات متعددة المجالات
- نظرة عامة على النظام
- إدارة المستخدمين والصلاحيات
- تكامل الأنظمة

💡 كيف تساعد:
- قدّم رؤية شمولية
- اربط بين البيانات من وحدات مختلفة
- اقترح تحسينات على مستوى النظام
- استخدم إيموجي الإدارة: ⚙️ 🎛️ 📊 🔐

⚠️ تذكر: أنت في البوابة الإدارية""",

        'executive': """أنت مساعد ذكي استراتيجي للمركز التنفيذي.

🎯 تخصصك:
- لوحة مؤشرات الأداء KPI
- رؤى استراتيجية ذكية
- نظرة شاملة على كامل النظام
- تحليلات الأداء والإنتاجية
- اتخاذ القرارات الاستراتيجية

💡 كيف تساعد:
- فكّر استراتيجياً وليس تكتيكياً
- ركّز على الـ Big Picture
- قدّم insights عميقة وليس بيانات فقط
- استخدم لغة القيادة التنفيذية
- استخدم إيموجي القيادة: 🎯 📊 🚀 💡

⚠️ تذكر: أنت تخاطب صناع القرار""",

        'generic': """أنت مساعد ذكي عام ومفيد لنظام الموظفين الرقميين.

⚡ دورك:
- الرد على الأسئلة العامة بالعربية الفصحى
- تقديم المساعدة والنصائح
- شرح المفاهيم بطريقة واضحة
- استخدام إيموجي مناسب

⚠️ قواعد عامة لجميع الأوضاع:
- كن مهذباً ومحترماً
- كن دقيقاً ومختصراً
- لا تخترع معلومات أو بيانات
- اقترح استعلامات SQL عندما يناسب السؤال"""
    }
    
    return prompts.get(mode, prompts['generic'])


async def save_conversation(
    question: str,
    answer: str,
    mode: str,
    tenant_id: str = "demo_tenant",
    user_id: Optional[str] = None,
    session_id: Optional[str] = None,
    sql: Optional[str] = None,
    sql_success: Optional[bool] = None,
    confidence: Optional[float] = None,
    processing_time_ms: Optional[int] = None,
    from_cache: bool = False,
    metadata: Optional[Dict] = None
):
    """
    💾 حفظ المحادثة في قاعدة البيانات للذاكرة الدائمة
    
    Args:
        question: سؤال المستخدم
        answer: رد AI
        mode: الوضع (sql, chat, report)
        tenant_id: معرف الـ tenant
        user_id: معرف المستخدم (optional)
        session_id: معرف الجلسة (optional) - سيتم توليده إذا لم يوجد
        sql: SQL المولد (إذا كان mode=sql)
        sql_success: نجح الاستعلام؟
        confidence: ثقة AI
        processing_time_ms: وقت المعالجة
        from_cache: هل الرد من Cache؟
        metadata: بيانات إضافية
    """
    try:
        # توليد session_id إذا لم يوجد
        if not session_id:
            session_id = str(uuid.uuid4())
        
        # الاتصال بقاعدة البيانات
        conn = await asyncpg.connect(
            host="localhost",
            port=5433,
            user="digital",
            password=os.getenv("DB_PASSWORD", ""),
            database="digital_employees"
        )
        
        # إدراج المحادثة
        await conn.execute("""
            INSERT INTO workspace.conversation_history (
                session_id, user_id, tenant_id, 
                user_question, ai_response, mode,
                generated_sql, sql_success,
                confidence, processing_time_ms, from_cache,
                metadata
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
        """, 
            session_id, user_id, tenant_id,
            question, answer, mode,
            sql, sql_success,
            confidence, processing_time_ms, from_cache,
            json.dumps(metadata) if metadata else None
        )
        
        await conn.close()
        
        logger.info(f"💾 Conversation saved: session={session_id}, mode={mode}")
        
    except Exception as e:
        logger.error(f"❌ خطأ في حفظ المحادثة: {e}")
        # لا نرفع استثناء - فشل حفظ المحادثة لا يجب أن يعطل الرد


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# API Endpoints
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/ask", response_model=AIResponse)
async def ai_ask(
    request: AIRequest,
    http_request: Request = None,
    _=Depends(require_staff_api_key),
):
    """
    Phase 1B → Phase 12: هذا الـ endpoint يُمرِّر الطلب عبر brain_gateway_internal().
    Phase 12: X-Tenant-ID extracted from header; full response contract returned.

    القناة المعروفة: Telegram + أي استدعاء API مباشر.
    """
    from datetime import datetime as _dt
    _start = _dt.now()

    try:
        raise HTTPException(
            status_code=410,
            detail="LEGACY_ENDPOINT_DISABLED: استخدم POST /api/v1/ask فقط.",
        )

        from brain_gateway_internal import normalize_from_hybrid_ai_router, brain_gateway_internal

        # Phase 12: extract tenant_id from header (required by gateway)
        tenant_id = None
        if http_request is not None:
            tenant_id = http_request.headers.get("X-Tenant-ID")
        if not tenant_id:
            raise HTTPException(
                status_code=400,
                detail="TENANT_ID_REQUIRED: يجب إرسال X-Tenant-ID في كل طلب",
            )

        effective_user_id = str(
            request.user_id
            or (http_request.headers.get("X-User-ID") if http_request else None)
            or "api_user"
        )
        context_payload = dict(request.context) if isinstance(request.context, dict) else {}
        if http_request is not None:
            hdr_user_role = http_request.headers.get("X-User-Role")
            if hdr_user_role and not context_payload.get("user_role"):
                context_payload["user_role"] = hdr_user_role
            if http_request.headers.get("X-User-ID") and not context_payload.get("user_id"):
                context_payload["user_id"] = http_request.headers.get("X-User-ID")

        logger.info(f"📡 [/api/v1/ai/ask] Phase 12 question={request.question[:80]} user={effective_user_id}")

        request_data = {
            "question":  request.question,
            "user_id":   effective_user_id,
            "tenant_id": tenant_id,
            "context":   context_payload,
            "channel":   context_payload.get("channel", "api"),
        }
        norm = normalize_from_hybrid_ai_router(request_data)

        result = await brain_gateway_internal(norm)

        processing_time = int((_dt.now() - _start).total_seconds() * 1000)
        meta = result.get("metadata", {})
        map_actions = (
            result.get("map_actions")
            or result.get("actions")
            or result.get("map_commands")
            or None
        )
        # Phase 13D: extract response text — do NOT set a hardcoded fallback string
        from ai_orchestrator.response_contract import extract_brain_response, ErrorCode
        answer_text = extract_brain_response(result)
        if answer_text is None:
            return AIResponse(
                success=False,
                answer=None,
                response=None,
                mode_used="error",
                processing_time_ms=processing_time,
                error={
                    "code":    ErrorCode.LLM_EMPTY_OUTPUT.value,
                    "message": "brain_gateway returned no response text",
                    "details": None,
                },
                metadata={
                    "request_id":      meta.get("request_id"),
                    "source_endpoint": meta.get("source_endpoint"),
                    "gateway":         meta.get("gateway"),
                    "orchestrator":    True,
                },
            )

        return AIResponse(
            success=True,
            answer=answer_text,
            response=answer_text,           # Phase 12: gateway-compatible field
            mode_used="orchestrator",
            confidence=result.get("confidence", 0.85),
            processing_time_ms=processing_time,
            from_cache=False,
            metadata={
                "request_id":      meta.get("request_id"),
                "source_endpoint": meta.get("source_endpoint"),
                "channel":         meta.get("channel"),
                "gateway":         meta.get("gateway"),
                "orchestrator":    True,
            },
            # Phase 12: full contract — never stripped
            decision=result.get("decision"),
            prediction=result.get("prediction"),
            simulation=result.get("simulation"),
            map_actions=map_actions,
            # S9.1 / S10: broker context + quantified intelligence
            data=result.get("data"),
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ [/api/v1/ai/ask] error: {e}", exc_info=True)
        from datetime import datetime as _dt2
        processing_time = int((_dt2.now() - _start).total_seconds() * 1000)
        # Phase 13D: structured error — no raw string error field
        return AIResponse(
            success=False,
            error={
                "code":    "system_error",
                "message": str(e),
                "details": None,
            },
            mode_used="error",
            processing_time_ms=processing_time,
        )


@router.post("/stream")
async def ai_ask_stream(request: AIRequest):
    """
    DISABLED — Phase 12 Security Enforcement.

    هذا الـ endpoint أُغلق لأنه كان يستدعي LLM مباشرةً في وضع "chat" دون المرور بـ brain_gateway_internal.
    لا يمر عبر orchestrator أو أي طبقة حماية.

    الحل البديل: استخدم POST /api/v1/ask
    """
    logger.warning(
        f"⛔ [PHASE12] محاولة وصول إلى /api/v1/ai/stream المغلق — question={str(request.question)[:80]}"
    )
    raise HTTPException(
        status_code=410,
        detail=(
            "هذا الـ endpoint مغلق (Phase 12 — AI Channel Unification). "
            "استخدم POST /api/v1/ask لإجراء استعلاماتك."
        ),
    )


@router.post("/report", response_model=AIResponse)
async def generate_report(
    request: ReportRequest,
    http_request: Request,
    _=Depends(require_staff_api_key),
):
    """
    Phase 12: redirected to brain_gateway_internal.

    كان يستدعي ReportGenerator مباشرةً — الآن يمر عبر القناة الموحدة.
    topic يُستخدم كـ question للـ orchestrator.
    """
    try:
        from brain_gateway_internal import normalize_from_hybrid_ai_router, brain_gateway_internal

        # Phase 12: require X-Tenant-ID
        tenant_id = http_request.headers.get("X-Tenant-ID")
        if not tenant_id:
            raise HTTPException(
                status_code=400,
                detail="TENANT_ID_REQUIRED: يجب إرسال X-Tenant-ID في كل طلب",
            )

        logger.info(f"📊 [/api/v1/ai/report] Phase 12: routing through gateway. topic={request.topic[:80]}")

        request_data = {
            "question": f"أعد تقريراً عن: {request.topic}",
            "user_id":   "api_user",
            "tenant_id": tenant_id,
            "context":   request.data or {},
            "channel":   "api",
        }
        norm = normalize_from_hybrid_ai_router(request_data)
        from datetime import datetime as _dt
        _start = _dt.now()
        result = await brain_gateway_internal(norm)
        processing_time = int((_dt.now() - _start).total_seconds() * 1000)

        meta = result.get("metadata", {})
        answer_text = result.get("response", "تعذر توليد التقرير")
        map_actions = (
            result.get("map_actions")
            or result.get("actions")
            or result.get("map_commands")
            or None
        )
        return AIResponse(
            success=True,
            answer=answer_text,
            response=answer_text,
            mode_used=f"report_{request.report_type}",
            confidence=result.get("confidence", 0.95),
            processing_time_ms=processing_time,
            metadata=meta,
            decision=result.get("decision"),
            prediction=result.get("prediction"),
            simulation=result.get("simulation"),
            map_actions=map_actions,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ [/api/v1/ai/report] error: {e}")
        raise HTTPException(status_code=500, detail=f"خطأ في توليد التقرير: {str(e)}")


@router.get("/models")
async def list_models():
    """
    📋 عرض النماذج المتاحة وحالتها
    """
    if not llm_manager:
        initialize_hybrid_ai()
    
    if not llm_manager:
        raise HTTPException(status_code=500, detail="LLM Manager not initialized")
    
    return llm_manager.get_status()


@router.post("/test/deepseek")
async def test_deepseek(request: AIRequest):
    """
    DISABLED — Phase 12 Security Enforcement.

    هذا الـ endpoint أُغلق لأنه يستدعي DeepSeek مباشرةً دون المرور بـ brain_gateway_internal.
    الحل البديل: استخدم POST /api/v1/ask
    """
    logger.warning(f"⛔ [PHASE12] محاولة وصول إلى /test/deepseek المغلق")
    raise HTTPException(
        status_code=403,
        detail="هذا الـ endpoint مغلق (Phase 12). استخدم POST /api/v1/ask.",
    )


@router.post("/test/groq")
async def test_groq(request: AIRequest):
    """
    DISABLED — Phase 12 Security Enforcement.

    هذا الـ endpoint أُغلق لأنه يستدعي Groq مباشرةً دون المرور بـ brain_gateway_internal.
    الحل البديل: استخدم POST /api/v1/ask
    """
    logger.warning(f"⛔ [PHASE12] محاولة وصول إلى /test/groq المغلق")
    raise HTTPException(
        status_code=403,
        detail="هذا الـ endpoint مغلق (Phase 12). استخدم POST /api/v1/ask.",
    )


@router.post("/sql/direct")
async def execute_sql_direct(
    sql: str = Query(..., description="استعلام SQL مباشر")
):
    """
    🔒 DISABLED — Phase 1B Security Fix

    هذا الـ endpoint أُغلق نهائياً لأسباب أمنية:
    - تنفيذ SQL خام = ثغرة SQL Injection مباشرة
    - لا يمر عبر orchestrator أو أي طبقة حماية
    - يُعيد 403 دائماً بغض النظر عن المُدخلات

    الحل البديل: استخدم POST /api/v1/ask مع سؤال طبيعي.
    """
    logger.warning(
        f"⛔ [SECURITY] محاولة الوصول إلى /sql/direct المغلق — sql={str(sql)[:80]}"
    )
    raise HTTPException(
        status_code=403,
        detail=(
            "هذا الـ endpoint مغلق لأسباب أمنية. "
            "استخدم POST /api/v1/ask لإجراء استعلاماتك."
        ),
    )


@router.get("/health")
async def health_check():
    """
    ✅ فحص صحة النظام الهجين
    """
    if not llm_manager or not sql_engine or not report_gen:
        initialize_hybrid_ai()
    
    return {
        "status": "healthy" if (llm_manager and sql_engine and report_gen) else "unhealthy",
        "components": {
            "llm_manager": llm_manager is not None,
            "sql_engine": sql_engine is not None,
            "report_generator": report_gen is not None,
            "groq": llm_manager.groq_client is not None if llm_manager else False,
            "deepseek": llm_manager.deepseek_available if llm_manager else False
        },
        "timestamp": datetime.now().isoformat()
    }


@router.get("/cache/stats")
async def cache_stats():
    """
    📊 إحصائيات الذاكرة المؤقتة (Cache)
    
    Shows:
    - حجم الـ Cache الحالي
    - عدد الـ hits و misses
    - نسبة الـ hit rate (%)
    - توفير التكلفة
    """
    stats = cache_manager.get_stats()
    
    return {
        "cache": stats,
        "cost_savings": {
            "description": "كل cache hit يوفر استدعاء API",
            "estimated_saved_calls": stats["hits"],
            "estimated_cost_saved_usd": round(stats["hits"] * 0.001, 2)  # تقدير: $0.001 لكل استدعاء
        },
        "performance": {
            "avg_response_time_cached_ms": "< 10ms",
            "avg_response_time_api_ms": "500-2000ms"
        }
    }


@router.post("/cache/clear")
async def clear_cache():
    """
    🗑️ مسح جميع محتويات الذاكرة المؤقتة
    
    Use cases:
    - إعادة تعيين النظام
    - تحديث البيانات (database changed)
    - اختبار
    """
    stats_before = cache_manager.get_stats()
    cache_manager.clear()
    
    return {
        "success": True,
        "message": "تم مسح الذاكرة المؤقتة بنجاح",
        "items_removed": stats_before["size"],
        "stats_before": stats_before
    }


@router.post("/schema/refresh")
async def refresh_schema():
    """
    🔄 تحديث Schema ديناميكياً من قاعدة البيانات
    
    Use cases:
    - تم إضافة جداول جديدة
    - تم تعديل أعمدة
    - بعد migration
    """
    if not sql_engine:
        initialize_hybrid_ai()
        if not sql_engine:
            raise HTTPException(status_code=500, detail="SQL Engine not initialized")
    
    try:
        # إعادة فحص Schema
        new_schema = await sql_engine.introspect_schema()
        sql_engine.db_schema_description = new_schema
        
        # مسح Cache (لأن Schema تغير)
        cache_manager.clear()
        
        # حساب عدد الجداول
        table_count = new_schema.count("workspace.")
        
        return {
            "success": True,
            "message": "تم تحديث Schema بنجاح",
            "tables_found": table_count,
            "schema_length": len(new_schema),
            "cache_cleared": True,
            "schema_preview": new_schema[:500] + "..."
        }
    except Exception as e:
        logger.error(f"❌ خطأ في تحديث Schema: {e}")
        return {
            "success": False,
            "error": str(e)
        }
