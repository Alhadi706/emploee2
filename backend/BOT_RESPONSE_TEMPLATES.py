"""
⛔ DEPRECATED [2026-04-14] — BOT_RESPONSE_TEMPLATES.py
مؤرشَف في: backend/legacy/deprecated_brains/BOT_RESPONSE_TEMPLATES.py.deprecated
لا يُستخدم في أي كود إنتاجي نشط.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔥 PHASE 10: BOT RESPONSE TEMPLATES [LEGACY]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Copy-paste ready templates for command_router.py

Based on:
- Phase 9 UX friction findings
- Zero-Training Principle
- SLA acceleration goals
- Status transparency requirements
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any


class ResponseTemplates:
    """
    Phase 10 UX-hardened response templates
    
    All templates follow:
    - Zero-Training Principle (assume user never read docs)
    - Contextual Hints (show next steps)
    - Role-Specific (citizen vs employee vs manager)
    - No Jargon (citizen-friendly language)
    """
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # /start COMMAND RESPONSES
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    @staticmethod
    def start_citizen(user_name: str = "المواطن") -> str:
        """Citizen /start with top 5 actions + examples"""
        return f"""مرحباً {user_name}! أنا مساعد البلدية الرقمي 🏛️

🎯 ماذا تريد أن تفعل؟

1️⃣ إبلاغ عن مشكلة (طرق، إنارة، نظافة، إلخ)
   → اكتب وصف المشكلة مباشرة
   → أو استخدم: /report

2️⃣ تتبع طلب سابق
   → /track REQ-2026-0123

3️⃣ الاستفسار عن الخدمات
   → /services

4️⃣ تقديم شكوى أو اقتراح
   → /feedback

5️⃣ عرض جميع الأوامر
   → /help

━━━━━━━━━━━━━━━━━━━━━━━━━━━
💡 مثال سريع:
اكتب: "يوجد حفرة كبيرة في الشارع الرئيسي"
وسأقوم بتسجيل البلاغ فوراً ✅

📍 نصيحة: يمكنك إرسال صورة أو موقع جغرافي مع بلاغك
━━━━━━━━━━━━━━━━━━━━━━━━━━━

❓ محتاج مساعدة؟ اكتب /help في أي وقت"""
    
    @staticmethod
    def start_employee(user_name: str, role: str = "موظف") -> str:
        """Employee /start with role-specific tasks"""
        return f"""مرحباً {user_name}! 👨‍💼
أنت مسجل كـ: {role}

🎯 المهام المتاحة:

1️⃣ عرض المهام المعلقة
   → /my_tasks

2️⃣ معالجة طلب جديد
   → /process [request_id]

3️⃣ تحديث حالة طلب
   → /update [request_id] [status]

4️⃣ إرسال طلب للموافقة
   → /submit [proposal_id]

5️⃣ البحث عن طلب
   → /search [keyword]

━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 لوحة التحكم:
   • /dashboard - نظرة عامة على أدائك
   • /pending - الطلبات المعلقة
   • /urgent - الطلبات العاجلة فقط

📚 الموارد:
   • /guide - دليل سير العمل
   • /help - جميع الأوامر
━━━━━━━━━━━━━━━━━━━━━━━━━━━

💡 نصيحة: استخدم /my_tasks لعرض المهام اليومية"""
    
    @staticmethod
    def start_manager(user_name: str, department: str, pending_count: int, overdue_count: int) -> str:
        """Manager /start with urgent items + performance summary"""
        return f"""مرحباً {user_name}! 👔
أنت مسجل كـ: مدير القسم - {department}

🎯 لوحة التحكم الإدارية:

1️⃣ الموافقات المعلقة (عاجل) 🚨
   → /pending_approvals
   → حالياً: {pending_count} طلبات تحتاج موافقة

2️⃣ الموافقة على اقتراح
   → /approve [proposal_id]
   → /reject [proposal_id] [السبب]

3️⃣ عرض أداء الفريق
   → /team_performance

4️⃣ تقارير الأداء (KPI)
   → /kpi

5️⃣ الطلبات المتأخرة (تجاوزت SLA)
   → /overdue

━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚠️ تنبيهات:
   • {overdue_count} طلبات تجاوزت SLA 4 ساعات
   • {pending_count} طلبات تحتاج موافقة فورية

📊 ملخص اليوم:
   ✅ معلق: {pending_count} طلبات
━━━━━━━━━━━━━━━━━━━━━━━━━━━

💡 نصيحة: استخدم /pending_approvals لعرض الطلبات العاجلة"""
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # CONFIRMATION MESSAGES (After Actions)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    @staticmethod
    def report_confirmed(
        request_id: str,
        request_type: str,
        location: str,
        timestamp: datetime
    ) -> str:
        """Confirmation after citizen reports issue - WITH contextual hints"""
        return f"""✅ تم تسجيل بلاغك بنجاح!

📋 معلومات البلاغ:
   الرقم: {request_id}
   النوع: {request_type}
   الموقع: {location}
   التاريخ: {timestamp.strftime('%Y-%m-%d %H:%M')}

📍 الخطوات التالية:
   1. سيقوم فريق الاستقبال بمراجعة بلاغك (خلال ساعة)
   2. سيتم تحويله للقسم المختص
   3. ستصلك رسالة عند كل تحديث 📱

━━━━━━━━━━━━━━━━━━━━━━━━━━━
💡 لمتابعة حالة البلاغ في أي وقت:
   /track {request_id}

💡 لعرض جميع بلاغاتك:
   /my_reports

❓ محتاج مساعدة؟ اكتب /help
━━━━━━━━━━━━━━━━━━━━━━━━━━━"""
    
    @staticmethod
    def approval_confirmed(
        proposal_id: int,
        request_type: str,
        location: str,
        cost: float,
        pending_count: int
    ) -> str:
        """Manager approval confirmation - WITH next steps"""
        return f"""✅ تمت الموافقة على الاقتراح #{proposal_id}

📋 التفاصيل:
   النوع: {request_type}
   الموقع: {location}
   التكلفة: {cost:,.0f} ريال
   التاريخ: {datetime.now().strftime('%Y-%m-%d %H:%M')}

━━━━━━━━━━━━━━━━━━━━━━━━━━━
📍 ما يحدث الآن:
   ✅ تم إشعار المواطن بالموافقة
   ✅ تم إرسال مهمة للفني
   ⏳ متوقع البدء خلال ساعتين

💡 لعرض الموافقات المعلقة الأخرى:
   /pending_approvals (لا يزال لديك {pending_count} طلبات)

📊 عرض أداء الفريق:
   /team_performance
━━━━━━━━━━━━━━━━━━━━━━━━━━━"""
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # APPROVAL NOTIFICATIONS (WITH SLA COUNTDOWN)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    @staticmethod
    def approval_notification_urgent(
        proposal_id: int,
        request_type: str,
        description: str,
        location: str,
        priority: str,
        cost: float,
        technician_name: str,
        hours_remaining: float
    ) -> str:
        """
        Approval notification WITH SLA countdown
        
        Key improvement: Manager sees urgency + all context
        Expected impact: -60% approval delays
        """
        priority_emoji = "🔴" if priority == "high" else "🟡" if priority == "medium" else "🟢"
        urgency_warning = "⚠️ SLA ينتهي قريباً!" if hours_remaining < 2 else ""
        
        return f"""🚨 طلب موافقة عاجل #{proposal_id}

📋 التفاصيل:
   النوع: {request_type}
   الوصف: {description}
   الموقع: {location}
   الأولوية: {priority_emoji} {priority}
   التكلفة المقدرة: {cost:,.0f} ريال
   الفني المقترح: {technician_name}

━━━━━━━━━━━━━━━━━━━━━━━━━━━
⏰ الوقت المتبقي على SLA: {hours_remaining:.1f} ساعة {urgency_warning}

⚠️ التصعيد التلقائي:
   • تذكير بعد 12 ساعة (إذا لم يتم الرد)
   • تصعيد للمشرف بعد 24 ساعة
━━━━━━━━━━━━━━━━━━━━━━━━━━━

الموافقة: /approve {proposal_id}
الرفض: /reject {proposal_id} [السبب]
مزيد من التفاصيل: /proposal {proposal_id}

━━━━━━━━━━━━━━━━━━━━━━━━━━━
💡 نصيحة: يمكنك الموافقة مباشرة دون عرض التفاصيل"""
    
    @staticmethod
    def finance_approval_notification(
        proposal_id: int,
        amount: float,
        current_budget: float,
        rules_passed: list[str],
        hours_remaining: float
    ) -> str:
        """
        Finance approval WITH embedded rules
        
        Key improvement: Rules visible, no offline research needed
        Expected impact: -50% finance approval delays
        """
        remaining_budget = current_budget - amount
        remaining_percent = (remaining_budget / current_budget) * 100
        
        rules_text = "\n   ".join([f"✅ {rule}" for rule in rules_passed])
        
        return f"""💰 طلب موافقة مالية #{proposal_id}

📋 التفاصيل المالية:
   المبلغ المطلوب: {amount:,.0f} ريال
   الميزانية الحالية: {current_budget:,.0f} ريال (متوفر)
   الميزانية بعد الموافقة: {remaining_budget:,.0f} ريال
   النسبة المتبقية: {remaining_percent:.0f}% ✅

━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ التحقق من القواعد:
   {rules_text}

⚠️ SLA: باقي {hours_remaining:.0f} ساعة (استجابة خلال 24 ساعة)

━━━━━━━━━━━━━━━━━━━━━━━━━━━
الموافقة: /approve {proposal_id}
الرفض: /reject {proposal_id} [السبب]
إضافة ملاحظة: /note {proposal_id} [ملاحظة]
مراجعة سجل الميزانية: /budget_history

━━━━━━━━━━━━━━━━━━━━━━━━━━━
💡 كل الفحوصات تمت — يمكن الموافقة مباشرة ✅"""
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # STATUS TRACKING (CITIZEN-FRIENDLY)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    @staticmethod
    def track_response_citizen(
        request_id: str,
        status: str,
        request_type: str,
        location: str,
        created_at: datetime,
        priority: str,
        updates: list[Dict[str, Any]],
        estimated_completion_hours: Optional[int] = None
    ) -> str:
        """
        Status tracking for citizen - NO JARGON
        
        Status translations:
        - pending → "⏳ تحت المراجعة"
        - approved → "✅ تمت الموافقة، جاري التنفيذ"
        - in_progress → "🔧 الفريق يعمل على الحل"
        - completed → "✅ تم الإنجاز"
        - rejected → "❌ لا يمكن التنفيذ"
        """
        status_map = {
            'pending': '⏳ تحت المراجعة',
            'approved': '✅ تمت الموافقة، جاري التنفيذ',
            'in_progress': '🔧 الفريق يعمل على الحل',
            'completed': '✅ تم الإنجاز',
            'rejected': '❌ لا يمكن التنفيذ',
            'on_hold': '⏸️ متوقف مؤقتاً'
        }
        
        citizen_status = status_map.get(status, status)
        priority_emoji = "🔴" if priority == "high" else "🟡" if priority == "medium" else "🟢"
        
        # Format updates
        updates_text = "\n   ".join([
            f"{'✅' if u['completed'] else '🔧'} {u['timestamp'].strftime('%Y-%m-%d %H:%M')} - {u['description']}"
            for u in updates
        ])
        
        # Estimated completion
        completion_text = ""
        if estimated_completion_hours:
            completion_text = f"\n   • متوقع الانتهاء خلال {estimated_completion_hours} ساعات"
        
        return f"""📊 حالة طلبك: {request_id}

الحالة الحالية: {citizen_status}

━━━━━━━━━━━━━━━━━━━━━━━━━━━
📋 معلومات الطلب:
   النوع: {request_type}
   الموقع: {location}
   تاريخ البلاغ: {created_at.strftime('%Y-%m-%d %H:%M')}
   الأولوية: {priority_emoji} {priority}

━━━━━━━━━━━━━━━━━━━━━━━━━━━
📍 التحديثات:
   {updates_text}

━━━━━━━━━━━━━━━━━━━━━━━━━━━
⏱️ الوضع المتوقع:{completion_text}
   • سنرسل لك رسالة تلقائية عند الانتهاء 📱

━━━━━━━━━━━━━━━━━━━━━━━━━━━
💡 ستصلك تحديثات تلقائية — لا حاجة للسؤال!
💡 للاستفسار: /help أو اتصل بنا: 920012345"""
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # ERROR MESSAGES (CLEAR + HELPFUL)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    @staticmethod
    def error_permission_denied(user_role: str, command: str) -> str:
        """Permission error - NO JARGON, show what user CAN do"""
        available_commands = {
            'citizen': [
                '/report - إبلاغ عن مشكلة',
                '/track - تتبع طلبك',
                '/help - عرض الأوامر المتاحة لك'
            ],
            'employee': [
                '/my_tasks - عرض مهامك',
                '/process - معالجة طلب',
                '/help - عرض الأوامر'
            ]
        }
        
        available = '\n   • '.join(available_commands.get(user_role, ['/help']))
        
        return f"""❌ عذراً، الأمر {command} متاح للمدراء فقط

أنت مسجل كـ: {user_role}

━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ يمكنك استخدام:
   • {available}

💡 إذا كنت مديراً، تواصل مع قسم تقنية المعلومات
   لتفعيل صلاحياتك
━━━━━━━━━━━━━━━━━━━━━━━━━━━"""
    
    @staticmethod
    def error_invalid_request_id(provided_id: str) -> str:
        """Invalid request ID - HELPFUL, show how to fix"""
        return f"""❌ لم نجد طلباً برقم: {provided_id}

━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔍 تحقق من:
   • هل الرقم صحيح؟ (مثال: REQ-2026-0123)
   • هل الطلب مسجل باسمك؟

💡 لعرض جميع طلباتك:
   /my_reports

💡 للبحث عن طلب:
   /search [كلمة مفتاحية]

❓ محتاج مساعدة؟ /help
━━━━━━━━━━━━━━━━━━━━━━━━━━━"""
    
    @staticmethod
    def error_generic(error_message: str, suggested_action: str) -> str:
        """Generic error - always provide next step"""
        return f"""❌ حدث خطأ: {error_message}

━━━━━━━━━━━━━━━━━━━━━━━━━━━
💡 جرّب:
   {suggested_action}

❓ المشكلة مستمرة؟
   📞 اتصل: 920012345
   📧 البريد: support@municipality.gov.sa
━━━━━━━━━━━━━━━━━━━━━━━━━━━"""
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # AUTO-STATUS UPDATES (PROACTIVE)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    @staticmethod
    def auto_update_approved(request_id: str, estimated_hours: int) -> str:
        """Auto-sent to citizen when manager approves"""
        return f"""📢 تحديث على طلبك: {request_id}

✅ خبر جيد! تمت الموافقة على طلبك

━━━━━━━━━━━━━━━━━━━━━━━━━━━
📍 الخطوات التالية:
   🔧 سيتم إرسال فني للموقع خلال ساعتين
   ⏱️ متوقع الانتهاء: خلال {estimated_hours} ساعات

━━━━━━━━━━━━━━━━━━━━━━━━━━━
💡 لمتابعة التقدم في أي وقت:
   /track {request_id}

💡 لا حاجة للسؤال — سنرسل لك تحديثات تلقائية"""
    
    @staticmethod
    def auto_update_in_progress(request_id: str, technician_name: str) -> str:
        """Auto-sent when technician starts work"""
        return f"""📢 تحديث على طلبك: {request_id}

🔧 الفريق بدأ العمل!

━━━━━━━━━━━━━━━━━━━━━━━━━━━
   الفني: {technician_name}
   الحالة: يعمل على الموقع الآن

━━━━━━━━━━━━━━━━━━━━━━━━━━━
💡 سنرسل لك رسالة عند الانتهاء
💡 لمتابعة اللحظية: /track {request_id}"""
    
    @staticmethod
    def auto_update_completed(request_id: str, completion_notes: str) -> str:
        """Auto-sent when work is completed"""
        return f"""📢 تحديث على طلبك: {request_id}

✅ تم إنجاز العمل بنجاح!

━━━━━━━━━━━━━━━━━━━━━━━━━━━
📝 ملاحظات:
   {completion_notes}

━━━━━━━━━━━━━━━━━━━━━━━━━━━
🌟 نسعد بتقييمك:
   ممتاز: /rate {request_id} 5
   جيد: /rate {request_id} 4
   مقبول: /rate {request_id} 3

💡 شكراً لاستخدام خدماتنا!"""
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # HELP COMMAND (ROLE-SPECIFIC)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    @staticmethod
    def help_citizen() -> str:
        """Help for citizens - WITH EXAMPLES"""
        return """📚 الأوامر المتاحة لك

━━━━━━━━━━━━━━━━━━━━━━━━━━━
🏠 الأساسيات:
   /start - القائمة الرئيسية
   /help - هذه المساعدة

📝 البلاغات:
   /report - إبلاغ عن مشكلة جديدة
      مثال: اكتب وصف المشكلة مباشرة
   
   /track [رقم الطلب] - تتبع حالة طلب
      مثال: /track REQ-2026-0123
   
   /my_reports - عرض جميع بلاغاتك

🔍 الاستفسارات:
   /services - الخدمات المتاحة
   /feedback - تقديم شكوى أو اقتراح
   /search [كلمة] - البحث في طلباتك

━━━━━━━━━━━━━━━━━━━━━━━━━━━
💡 نصائح سريعة:
   • يمكنك إرسال صورة أو موقع مع بلاغك 📸📍
   • ستصلك رسائل تلقائية عند كل تحديث 📱
   • معظم البلاغات تحل خلال 24 ساعة ✅

━━━━━━━━━━━━━━━━━━━━━━━━━━━
❓ لا تزال تحتاج مساعدة؟
   📞 اتصل: 920012345
   📧 البريد: support@municipality.gov.sa"""


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SLA CALCULATION HELPERS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def calculate_sla_remaining(created_at: datetime, sla_hours: int = 4) -> float:
    """
    Calculate hours remaining until SLA expires
    
    Args:
        created_at: When request/proposal was created
        sla_hours: SLA target in hours (default: 4)
    
    Returns:
        Hours remaining (negative if expired)
    """
    now = datetime.now()
    elapsed = (now - created_at).total_seconds() / 3600
    remaining = sla_hours - elapsed
    return remaining


def format_sla_countdown(hours_remaining: float) -> str:
    """
    Format SLA countdown for display
    
    Examples:
        3.5 → "3 ساعات و 30 دقيقة"
        0.5 → "30 دقيقة"
        -2 → "متأخر بـ 2 ساعة"
    """
    if hours_remaining < 0:
        hours = abs(int(hours_remaining))
        return f"⚠️ متأخر بـ {hours} ساعة"
    
    hours = int(hours_remaining)
    minutes = int((hours_remaining - hours) * 60)
    
    if hours > 0 and minutes > 0:
        return f"{hours} ساعات و {minutes} دقيقة"
    elif hours > 0:
        return f"{hours} ساعات"
    else:
        return f"{minutes} دقيقة"


def should_escalate(created_at: datetime, escalation_hours: int = 24) -> bool:
    """
    Check if request should be escalated
    
    Args:
        created_at: When request was created
        escalation_hours: Hours before escalation (default: 24)
    
    Returns:
        True if should escalate
    """
    now = datetime.now()
    elapsed = (now - created_at).total_seconds() / 3600
    return elapsed >= escalation_hours


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# USAGE EXAMPLES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

if __name__ == "__main__":
    # Example 1: Citizen /start
    print(ResponseTemplates.start_citizen("أحمد"))
    print("\n" + "="*60 + "\n")
    
    # Example 2: Manager approval notification with SLA
    print(ResponseTemplates.approval_notification_urgent(
        proposal_id=1234,
        request_type="صيانة طرق",
        description="حفرة كبيرة في الشارع الرئيسي",
        location="حي النزهة، شارع الملك فهد",
        priority="high",
        cost=8500,
        technician_name="محمد أحمد",
        hours_remaining=3.5
    ))
    print("\n" + "="*60 + "\n")
    
    # Example 3: Track response for citizen
    print(ResponseTemplates.track_response_citizen(
        request_id="REQ-2026-0123",
        status="in_progress",
        request_type="صيانة طرق",
        location="حي النزهة، شارع الملك فهد",
        created_at=datetime(2026, 2, 24, 10, 30),
        priority="high",
        updates=[
            {'timestamp': datetime(2026, 2, 24, 10, 45), 'description': 'تم استلام البلاغ', 'completed': True},
            {'timestamp': datetime(2026, 2, 24, 11, 0), 'description': 'تمت الموافقة من المدير', 'completed': True},
            {'timestamp': datetime(2026, 2, 26, 9, 0), 'description': 'تم إرسال فني للموقع', 'completed': True},
            {'timestamp': datetime(2026, 2, 26, 11, 0), 'description': 'الفريق يعمل حالياً', 'completed': False}
        ],
        estimated_completion_hours=4
    ))
