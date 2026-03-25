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

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
import logging
from datetime import datetime
import json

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
    """رد AI"""
    success: bool
    answer: Optional[str] = None
    data: Optional[List[Dict[str, Any]]] = None
    sql: Optional[str] = None
    mode_used: Optional[str] = None
    confidence: Optional[float] = None
    processing_time_ms: Optional[int] = None
    error: Optional[str] = None
    from_cache: Optional[bool] = Field(default=False, description="هل النتيجة من Cache؟")
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())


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
            password="DigitalPass2026!",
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
async def ai_ask(request: AIRequest):
    """
    🚀 الواجهة الموحدة للذكاء الاصطناعي الهجين
    
    **الأوضاع المتاحة:**
    - `auto`: اكتشاف تلقائي للوضع المناسب (افتراضي)
    - `sql`: استعلام قاعدة البيانات فقط
    - `chat`: محادثة عامة
    - `report`: توليد تقارير احترافية
    
    **أمثلة:**
    - "كم عدد المشاريع النشطة؟" → SQL
    - "تقرير عن أداء الموظفين" → Report
    - "ما هي أفضل ممارسات الإدارة؟" → Chat
    """
    start_time = datetime.now()
    
    # التحقق من التهيئة
    if not llm_manager or not sql_engine or not report_gen:
        initialize_hybrid_ai()
        if not llm_manager:
            raise HTTPException(status_code=500, detail="Hybrid AI not initialized")
    
    try:
        # تحديد الوضع
        mode = request.mode
        if mode == "auto":
            mode = classify_query(request.question)
        
        logger.info(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        logger.info(f"📌 السؤال: {request.question}")
        logger.info(f"🎯 الوضع: {mode}")
        logger.info(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 💾 Cache Check: فحص الذاكرة المؤقتة
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        cached_result = cache_manager.get(
            question=request.question,
            mode=mode,
            context=request.context
        )
        
        if cached_result:
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            logger.info(f"✅ Returning CACHED result (saved {processing_time}ms + API cost)")
            
            # إضافة معلومة أن النتيجة من Cache
            cached_result["processing_time_ms"] = processing_time
            cached_result["from_cache"] = True
            
            return AIResponse(**cached_result)
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # SQL Mode: استعلام قاعدة البيانات
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        if mode == "sql":
            result = await sql_engine.ask(request.question)
            
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            response_data = {
                "success": result["success"],
                "answer": result.get("answer"),
                "data": result.get("data"),
                "sql": result.get("sql"),
                "mode_used": "sql",
                "confidence": 0.98 if result["success"] else 0.5,
                "processing_time_ms": processing_time,
                "error": result.get("error"),
                "from_cache": False
            }
            
            # 💾 تخزين في Cache (فقط عند النجاح)
            if result["success"]:
                cache_manager.set(
                    question=request.question,
                    data=response_data,
                    mode=mode,
                    context=request.context
                )
            
            # 💬 حفظ المحادثة في قاعدة البيانات
            await save_conversation(
                question=request.question,
                answer=response_data["answer"],
                mode=mode,
                user_id=request.user_id,
                sql=response_data.get("sql"),
                sql_success=result["success"],
                confidence=response_data["confidence"],
                processing_time_ms=processing_time,
                from_cache=False,
                metadata=request.context
            )
            
            return AIResponse(**response_data)
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # Report Mode: توليد تقارير
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        elif mode == "report":
            # محاولة جلب بيانات من قاعدة البيانات
            data = None
            try:
                data_query = "إحصائيات شاملة: عدد المشاريع، الموظفين، الأصول"
                data_result = await sql_engine.execute_raw(
                    "SELECT 'projects' as type, COUNT(*) as count FROM workspace.projects UNION ALL "
                    "SELECT 'employees', COUNT(*) FROM workspace.employees UNION ALL "
                    "SELECT 'assets', COUNT(*) FROM workspace.assets;"
                )
                
                if data_result["success"]:
                    data = {"statistics": data_result["data"]}
            except:
                logger.warning("⚠️ لم يتم جلب بيانات إضافية للتقرير")
            
            # توليد التقرير
            report = await report_gen.generate(
                topic=request.question,
                data=data or request.context,
                report_type="comprehensive"
            )
            
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            response_data = {
                "success": True,
                "answer": report,
                "mode_used": "report",
                "confidence": 0.95,
                "processing_time_ms": processing_time,
                "from_cache": False
            }
            
            # 💾 تخزين في Cache
            cache_manager.set(
                question=request.question,
                data=response_data,
                mode=mode,
                context=request.context
            )
            
            # 💬 حفظ المحادثة في قاعدة البيانات
            await save_conversation(
                question=request.question,
                answer=report,
                mode=mode,
                user_id=request.user_id,
                confidence=response_data["confidence"],
                processing_time_ms=processing_time,
                from_cache=False,
                metadata=request.context
            )
            
            return AIResponse(**response_data)
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # Chat Mode: محادثة عامة (Context-Aware)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        else:
            # 🎯 استخدام Context-Aware System Prompt
            system_prompt = get_context_system_prompt(request.context)
            
            logger.info(f"🎨 Using context mode: {request.context.get('active_mode', 'generic') if request.context else 'generic'}")
            
            response = await llm_manager.smart_generate(
                request.question,
                task_type="creative",
                system_prompt=system_prompt
            )
            
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            response_data = {
                "success": True,
                "answer": response,
                "mode_used": "chat",
                "confidence": 0.85,
                "processing_time_ms": processing_time,
                "from_cache": False
            }
            
            # 💾 تخزين في Cache
            cache_manager.set(
                question=request.question,
                data=response_data,
                mode=mode,
                context=request.context
            )
            
            # 💬 حفظ المحادثة في قاعدة البيانات
            await save_conversation(
                question=request.question,
                answer=response,
                mode=mode,
                user_id=request.user_id,
                confidence=response_data["confidence"],
                processing_time_ms=processing_time,
                from_cache=False,
                metadata=request.context
            )
            
            return AIResponse(**response_data)
    
    except Exception as e:
        logger.error(f"❌ خطأ في Hybrid AI: {e}", exc_info=True)
        
        processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
        
        return AIResponse(
            success=False,
            error=str(e),
            mode_used=request.mode,
            processing_time_ms=processing_time
        )


@router.post("/stream")
async def ai_ask_stream(request: AIRequest):
    """
    🌊 الواجهة الموحدة مع Streaming (تدفق مباشر)
    
    **الميزة:** الرد يصل كلمة بكلمة (مثل ChatGPT) بدلاً من الانتظار للرد الكامل
    
    **الأوضاع المدعومة:**
    - `chat`: محادثة عامة (مع streaming)
    - `auto`: يتم تصنيف السؤال، وإذا كان chat، يتم streaming
    
    **ملاحظة:** SQL و Report لا يدعمان streaming (سيتم الرد العادي)
    """
    # التحقق من التهيئة
    if not llm_manager or not sql_engine or not report_gen:
        initialize_hybrid_ai()
        if not llm_manager:
            raise HTTPException(status_code=500, detail="Hybrid AI not initialized")
    
    # تحديد الوضع
    mode = request.mode
    if mode == "auto":
        mode = classify_query(request.question)
    
    logger.info(f"🌊 Streaming Mode: {mode}")
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # Chat Mode: محادثة عامة مع Streaming
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    if mode == "chat":
        system_prompt = """أنت مساعد ذكي ومفيد لنظام الموظفين الرقميين.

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
        
        async def generate_stream():
            """Generator للـ streaming response"""
            try:
                async for chunk in llm_manager.groq_generate_stream(
                    request.question,
                    system_prompt=system_prompt,
                    temperature=0.7
                ):
                    # إرسال كل chunk كـ Server-Sent Event (SSE)
                    yield f"data: {json.dumps({'chunk': chunk})}\n\n"
                
                # إشارة نهاية الـ stream
                yield f"data: {json.dumps({'done': True})}\n\n"
                
            except Exception as e:
                logger.error(f"❌ خطأ في Streaming: {e}")
                yield f"data: {json.dumps({'error': str(e)})}\n\n"
        
        return StreamingResponse(
            generate_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no"  # تعطيل buffering في nginx
            }
        )
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # SQL/Report: استخدام /ask العادي (لا يدعم streaming)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    else:
        # إعادة توجيه إلى /ask العادي
        return await ai_ask(request)


@router.post("/report", response_model=AIResponse)
async def generate_report(request: ReportRequest):
    """
    📊 توليد تقرير احترافي منظم
    
    **أنواع التقارير:**
    - `comprehensive`: تقرير شامل مفصل
    - `executive`: ملخص تنفيذي مختصر
    - `analytical`: تقرير تحليلي متعمق
    """
    start_time = datetime.now()
    
    if not report_gen:
        initialize_hybrid_ai()
        if not report_gen:
            raise HTTPException(status_code=500, detail="Report Generator not initialized")
    
    try:
        report = await report_gen.generate(
            topic=request.topic,
            data=request.data,
            report_type=request.report_type
        )
        
        processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
        
        return AIResponse(
            success=True,
            answer=report,
            mode_used=f"report_{request.report_type}",
            confidence=0.95,
            processing_time_ms=processing_time
        )
    
    except Exception as e:
        logger.error(f"❌ خطأ في توليد التقرير: {e}")
        
        processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
        
        return AIResponse(
            success=False,
            error=str(e),
            mode_used=f"report_{request.report_type}",
            processing_time_ms=processing_time
        )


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
    🧪 اختبار DeepSeek المحلي مباشرة
    """
    if not llm_manager:
        initialize_hybrid_ai()
        if not llm_manager:
            raise HTTPException(status_code=500, detail="LLM Manager not initialized")
    
    try:
        response = await llm_manager.deepseek_generate(request.question)
        
        return {
            "success": True,
            "response": response,
            "source": "deepseek_local",
            "available": llm_manager.deepseek_available
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "source": "deepseek_local"
        }


@router.post("/test/groq")
async def test_groq(request: AIRequest):
    """
    🧪 اختبار Groq مباشرة
    """
    if not llm_manager:
        initialize_hybrid_ai()
        if not llm_manager:
            raise HTTPException(status_code=500, detail="LLM Manager not initialized")
    
    try:
        response = await llm_manager.groq_generate(request.question)
        
        return {
            "success": True,
            "response": response,
            "source": "groq_cloud",
            "model": llm_manager.groq_model
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "source": "groq_cloud"
        }


@router.post("/sql/direct")
async def execute_sql_direct(
    sql: str = Query(..., description="استعلام SQL مباشر")
):
    """
    ⚠️ تنفيذ SQL مباشر (للاختبار فقط)
    """
    if not sql_engine:
        initialize_hybrid_ai()
        if not sql_engine:
            raise HTTPException(status_code=500, detail="SQL Engine not initialized")
    
    try:
        result = await sql_engine.execute_raw(sql)
        return result
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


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
