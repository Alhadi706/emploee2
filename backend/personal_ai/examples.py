"""
Example Integration Code - كود مثال التكامل

يوضح كيفية تكامل Personal AI مع الأنظمة الأخرى.

Author: Digital Employees Team
Phase: 6 - Personal AI Intelligence Layer
Date: March 2026
"""

# ==================== في main.py أو startup.py ====================

from backend.personal_ai import (
    get_personal_alert_engine,
    get_subscription_manager,
    get_preferences_engine,
    router as personal_ai_router
)
from backend.personal_ai.integration_helpers import (
    connect_personal_ai_to_alert_engine,
    connect_personal_ai_to_communication_gateway,
    connect_personal_ai_to_ai_orchestrator,
    initialize_personal_ai_system
)

# في دالة التشغيل الرئيسية:

async def startup():
    """تهيئة النظام عند التشغيل"""
    
    # 1. Initialize existing systems
    from backend.ai_orchestrator import get_orchestrator
    from backend.ai_events import get_alert_engine
    from backend.communication_gateway import get_gateway
    
    orchestrator = get_orchestrator()
    alert_engine = get_alert_engine()
    gateway = get_gateway()
    
    # 2. Initialize Personal AI System
    result = await initialize_personal_ai_system(
        alert_engine=alert_engine,
        communication_gateway=gateway,
        ai_orchestrator=orchestrator
    )
    
    if result["success"]:
        print("✅ Personal AI System initialized successfully")
        print(f"   Components: {result['components']}")
        print(f"   Integrations: {result['integrations']}")
    else:
        print(f"❌ Failed to initialize Personal AI: {result.get('error')}")
    
    # 3. Include Personal AI router in FastAPI app
    from fastapi import FastAPI
    app = FastAPI()
    app.include_router(personal_ai_router)
    
    print("✅ Personal AI endpoints registered")
    print("   Available at: /personal-ai/...")

# ==================== Integration Examples ====================

# Example 1: إنشاء اشتراك من كود Python
async def create_subscription_example():
    """مثال: إنشاء اشتراك في راتب الموظف"""
    from backend.personal_ai import (
        get_subscription_manager,
        AlertEventType,
        NotificationChannelType,
        AlertSeverityLevel
    )
    
    manager = get_subscription_manager()
    
    subscription = await manager.create_subscription(
        user_id="employee_123",
        event_type=AlertEventType.SALARY_PROCESSED,
        severity_threshold=AlertSeverityLevel.INFO,
        channels=[NotificationChannelType.TELEGRAM, NotificationChannelType.EMAIL],
        description="إشعار براتب الشهري"
    )
    
    print(f"✅ Created subscription: {subscription.id}")

# Example 2: إنشاء اشتراك من لغة طبيعية
async def create_subscription_from_natural_language_example():
    """مثال: إنشاء اشتراك من جملة طبيعية"""
    from backend.personal_ai import get_subscription_manager
    
    manager = get_subscription_manager()
    
    subscription = await manager.create_from_natural_language(
        user_id="employee_123",
        message="نبهني إذا صار عطل في أصول إدارة الصيانة",
        context={"source": "telegram"}
    )
    
    if subscription:
        print(f"✅ Created subscription from NL: {subscription.description}")

# Example 3: إرسال حدث يُطلق تنبيهات للمشتركين
async def trigger_event_example():
    """مثال: حدث يُرسل تنبيهات للمستخدمين المشتركين"""
    from backend.personal_ai import (
        get_personal_alert_engine,
        AlertEventType,
        AlertSeverityLevel
    )
    
    engine = get_personal_alert_engine()
    
    # حدث: نزول راتب
    sent_alerts = await engine.process_event(
        event_type=AlertEventType.SALARY_PROCESSED,
        title="💰 تم صرف الراتب",
        message="تم صرف راتب شهر مارس 2026. الرجاء مراجعة حسابك البنكي.",
        severity=AlertSeverityLevel.INFO,
        data={
            "month": "مارس",
            "year": 2026,
            "amount": "تم الصرف"
        }
    )
    
    print(f"✅ Event processed, sent {len(sent_alerts)} alerts")

# Example 4: الحصول على تنبيهات المستخدم
async def get_user_alerts_example():
    """مثال: الحصول على تنبيهات المستخدم"""
    from backend.personal_ai import get_personal_alert_engine
    
    engine = get_personal_alert_engine()
    
    alerts = await engine.get_user_alerts(
        user_id="employee_123",
        unread_only=True,
        limit=10
    )
    
    print(f"📬 User has {len(alerts)} unread alerts:")
    for alert in alerts:
        print(f"   - {alert.title} ({alert.severity.value})")

# Example 5: تحديث تفضيلات المستخدم
async def update_preferences_example():
    """مثال: تحديث تفضيلات المستخدم"""
    from backend.personal_ai import (
        get_preferences_engine,
        NotificationChannelType,
        NotificationFrequency
    )
    
    engine = get_preferences_engine()
    
    preferences = await engine.update_preferences(
        user_id="employee_123",
        updates={
            "language": "ar",
            "notification_frequency": NotificationFrequency.HOURLY,
            "preferred_channels": [
                NotificationChannelType.TELEGRAM,
                NotificationChannelType.EMAIL
            ],
            "enable_quiet_hours": True,
            "quiet_hours_start": 22,
            "quiet_hours_end": 7
        }
    )
    
    print("✅ Preferences updated successfully")

# Example 6: الحصول على اقتراحات ذكية
async def get_smart_suggestions_example():
    """مثال: الحصول على اقتراحات تحسين التفضيلات"""
    from backend.personal_ai import get_preferences_engine
    
    engine = get_preferences_engine()
    
    # تسجيل بعض التفاعلات أولاً
    await engine.record_interaction(
        user_id="employee_123",
        channel="telegram",
        query_type="status"
    )
    
    # الحصول على الاقتراحات
    suggestions = await engine.suggest_preferences("employee_123")
    
    print("💡 Smart suggestions:")
    for key, value in suggestions.items():
        print(f"   - {key}: {value}")

# Example 7: تكامل مع Telegram Bot
async def telegram_subscription_example(update, context):
    """مثال: معالجة أمر اشتراك من Telegram"""
    from backend.personal_ai.integration_helpers import (
        process_user_message_for_subscriptions
    )
    
    user_id = f"telegram_{update.effective_user.id}"
    message = update.message.text
    
    # Check if it's a subscription request
    result = await process_user_message_for_subscriptions(
        user_id=user_id,
        message=message,
        context={"source": "telegram"}
    )
    
    if result:
        # Send response
        await update.message.reply_text(result["message"])
    else:
        # Not a subscription request, process normally
        pass

# Example 8: إرسال تنبيه تجريبي
async def send_test_alert_example():
    """مثال: إرسال تنبيه تجريبي"""
    from backend.personal_ai.integration_helpers import send_test_personal_alert
    
    success = await send_test_personal_alert("employee_123")
    
    if success:
        print("✅ Test alert sent")
    else:
        print("❌ Failed to send test alert")

# ==================== Advanced Examples ====================

# Example 9: Location-based subscription
async def location_based_subscription_example():
    """مثال: اشتراك مبني على الموقع"""
    from backend.personal_ai import (
        get_subscription_manager,
        AlertEventType,
        PersonalAlertType
    )
    
    manager = get_subscription_manager()
    
    # "نبهني إذا صار خطر في دائرة 5 كم من موقعي"
    subscription = await manager.create_subscription(
        user_id="employee_123",
        event_type=AlertEventType.RISK_ALERT,
        alert_type=PersonalAlertType.LOCATION_ALERT,
        location_lat=32.8872,  # طرابلس
        location_lon=13.1913,
        radius_km=5.0,  # 5 km radius
        channels=[NotificationChannelType.TELEGRAM],
        description="تنبيهات المخاطر قرب موقعي"
    )
    
    print(f"✅ Location-based subscription created")

# Example 10: Department-wide subscription
async def department_subscription_example():
    """مثال: اشتراك على مستوى القسم"""
    from backend.personal_ai import (
        get_subscription_manager,
        AlertEventType,
        PersonalAlertType,
        AlertSeverityLevel
    )
    
    manager = get_subscription_manager()
    
    # "نبهني بأي عطل في أصول قسم الصيانة"
    subscription = await manager.create_subscription(
        user_id="manager_456",
        event_type=AlertEventType.ASSET_FAILURE,
        alert_type=PersonalAlertType.DEPARTMENT_ALERT,
        department="maintenance",
        severity_threshold=AlertSeverityLevel.MEDIUM,
        channels=[NotificationChannelType.TELEGRAM, NotificationChannelType.EMAIL],
        description="أعطال أصول قسم الصيانة"
    )
    
    print(f"✅ Department subscription created")

# Example 11: Scheduled digest
async def scheduled_digest_example():
    """مثال: ملخص يومي مجدول"""
    from backend.personal_ai import (
        get_preferences_engine,
        NotificationFrequency
    )
    
    engine = get_preferences_engine()
    
    # Set user to receive daily digest at 9 AM
    await engine.update_preferences(
        user_id="employee_123",
        updates={
            "notification_frequency": NotificationFrequency.DAILY,
            "digest_time": 9  # 9 AM
        }
    )
    
    print("✅ Daily digest configured for 9 AM")

# Example 12: Auto-learning from behavior
async def auto_learning_example():
    """مثال: التعلم التلقائي من السلوك"""
    from backend.personal_ai import get_preferences_engine
    
    engine = get_preferences_engine()
    
    # Record user interactions
    for _ in range(50):
        await engine.record_interaction(
            user_id="employee_123",
            channel="telegram"
        )
    
    # Record alert actions
    await engine.record_alert_action(
        user_id="employee_123",
        event_type="asset_failure",
        action="acknowledged"
    )
    
    # Auto-apply suggestions
    applied = await engine.auto_apply_suggestions(
        user_id="employee_123",
        apply_all=False  # Only high-confidence suggestions
    )
    
    print(f"✅ Auto-applied {len(applied)} suggestions")
    for key, value in applied.items():
        print(f"   - {key}: {value}")

# ==================== API Usage Examples ====================

"""
# Example API Calls (using curl or HTTP client):

# 1. Create subscription via API
curl -X POST http://localhost:8000/personal-ai/subscriptions \\
  -H "Content-Type: application/json" \\
  -H "X-User-ID: employee_123" \\
  -d '{
    "event_type": "salary_processed",
    "severity_threshold": "info",
    "channels": ["telegram", "dashboard"]
  }'

# 2. Create subscription from natural language
curl -X POST http://localhost:8000/personal-ai/subscriptions/natural-language \\
  -H "Content-Type: application/json" \\
  -H "X-User-ID: employee_123" \\
  -d '{
    "message": "نبهني إذا نزل المرتب",
    "source": "telegram"
  }'

# 3. Get all subscriptions
curl http://localhost:8000/personal-ai/subscriptions?active_only=true \\
  -H "X-User-ID: employee_123"

# 4. Get alerts
curl http://localhost:8000/personal-ai/alerts?unread_only=true&limit=10 \\
  -H "X-User-ID: employee_123"

# 5. Mark alert as read
curl -X POST http://localhost:8000/personal-ai/alerts/1/read \\
  -H "X-User-ID: employee_123"

# 6. Get preferences
curl http://localhost:8000/personal-ai/preferences \\
  -H "X-User-ID: employee_123"

# 7. Update preferences
curl -X PATCH http://localhost:8000/personal-ai/preferences \\
  -H "Content-Type: application/json" \\
  -H "X-User-ID: employee_123" \\
  -d '{
    "language": "ar",
    "notification_frequency": "hourly",
    "enable_quiet_hours": true
  }'

# 8. Get intelligence summary
curl http://localhost:8000/personal-ai/intelligence \\
  -H "X-User-ID: employee_123"

# 9. Get suggestions
curl http://localhost:8000/personal-ai/suggestions \\
  -H "X-User-ID: employee_123"

# 10. System status
curl http://localhost:8000/personal-ai/status
"""

# ==================== Run All Examples ====================

async def run_all_examples():
    """تشغيل جميع الأمثلة"""
    print("=" * 60)
    print("Personal AI Integration Examples")
    print("=" * 60)
    
    print("\n1. Creating subscription...")
    await create_subscription_example()
    
    print("\n2. Creating subscription from natural language...")
    await create_subscription_from_natural_language_example()
    
    print("\n3. Triggering event...")
    await trigger_event_example()
    
    print("\n4. Getting user alerts...")
    await get_user_alerts_example()
    
    print("\n5. Updating preferences...")
    await update_preferences_example()
    
    print("\n6. Getting smart suggestions...")
    await get_smart_suggestions_example()
    
    print("\n7. Sending test alert...")
    await send_test_alert_example()
    
    print("\n" + "=" * 60)
    print("✅ All examples completed!")
    print("=" * 60)


if __name__ == "__main__":
    import asyncio
    asyncio.run(run_all_examples())
