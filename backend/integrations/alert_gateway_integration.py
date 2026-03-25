"""
Alert Engine + Communication Gateway Integration
===============================================

This module connects the Alert Engine with the Communication Gateway
to enable multi-channel alert delivery (Telegram, WhatsApp, Voice, Web).

Usage:
    from backend.ai_events import get_alert_engine
    from backend.communication_gateway import get_gateway
    from backend.integrations import connect_alert_gateway
    
    alert_engine = get_alert_engine()
    gateway = get_gateway()
    
    # Connect them
    connect_alert_gateway(alert_engine, gateway)
"""

import logging

logger = logging.getLogger(__name__)


def connect_alert_gateway(alert_engine, communication_gateway):
    """
    ربط محرك التنبيهات مع بوابة الاتصالات
    
    Enables:
        - Alert Engine → Communication Gateway
        - Alert Engine → NotificationRouter → Communication Gateway
        - Multi-channel alert delivery
    
    Args:
        alert_engine: AlertEngine instance
        communication_gateway: CommunicationGateway instance
    """
    logger.info("🔗 Connecting Alert Engine with Communication Gateway...")
    
    # Connect gateway to notification router
    from backend.ai_events.notification_router import get_notification_router
    
    notification_router = get_notification_router()
    notification_router.set_communication_gateway(communication_gateway)
    
    logger.info("✅ Alert Engine ↔ Communication Gateway integration complete")
    logger.info("""
    📡 Alert Flow:
       Event → Alert Engine → Notification Router → Communication Gateway
          ↓          ↓              ↓                         ↓
       Database    Rules        Target Users       [Telegram, WhatsApp, Voice, Web]
    """)


def connect_orchestrator_gateway(orchestrator, communication_gateway):
    """
    ربط AI Orchestrator مع بوابة الاتصالات
    
    Enables:
        - Users send messages via Telegram/WhatsApp/Voice
        - Messages normalized and forwarded to AI Orchestrator
        - AI responses sent back through same channel
    
    Args:
        orchestrator: AIOrchestrator instance
        communication_gateway: CommunicationGateway instance
    """
    logger.info("🔗 Connecting AI Orchestrator with Communication Gateway...")
    
    # Connect orchestrator to gateway
    communication_gateway.set_ai_orchestrator(orchestrator)
    
    logger.info("✅ AI Orchestrator ↔ Communication Gateway integration complete")
    logger.info("""
    💬 Message Flow:
       User (Telegram/WhatsApp/Voice/Web)
          ↓
       Communication Gateway (Message Normalizer)
          ↓
       AI Orchestrator (Intent → Task → Execution)
          ↓
       Communication Gateway (Response Formatter)
          ↓
       User (same channel)
    """)


async def send_test_alert(communication_gateway, user_id: str = "telegram_123456"):
    """
    إرسال تنبيه اختباري
    
    Test the entire alert delivery pipeline.
    
    Args:
        communication_gateway: CommunicationGateway instance
        user_id: Target user ID (e.g., telegram_123456, whatsapp_+218912345678)
    """
    logger.info(f"📤 Sending test alert to {user_id}...")
    
    test_alert = {
        "alert_id": "TEST_ALERT_001",
        "title": "اختبار التنبيهات",
        "message": """
🧪 هذا تنبيه اختباري من نظام الموظفين الرقميين.

✅ إذا تلقيت هذه الرسالة، فإن نظام التنبيهات يعمل بشكل صحيح.

الميزات المفعّلة:
• Telegram Bot
• WhatsApp Integration
• Voice Interface
• Multi-channel Delivery

شكراً لاستخدامك النظام!
        """.strip(),
        "severity": "medium",
        "timestamp": "2026-03-16T12:00:00Z"
    }
    
    try:
        await communication_gateway.send_notification(
            user_id=user_id,
            notification=test_alert,
            channels=None  # Use user's preferences
        )
        logger.info("✅ Test alert sent successfully")
        return True
    except Exception as e:
        logger.error(f"❌ Test alert failed: {e}")
        return False


async def simulate_critical_alert(alert_engine):
    """
    محاكاة تنبيه حرج
    
    Simulates a critical alert to test the full pipeline.
    
    Args:
        alert_engine: AlertEngine instance
    """
    from backend.ai_events.event_listener import SystemEvent, EventType
    from datetime import datetime
    import uuid
    
    logger.info("🚨 Simulating CRITICAL alert...")
    
    # Create critical event
    event = SystemEvent(
        event_id=str(uuid.uuid4()),
        event_type=EventType.ASSET_HEALTH_CHANGE,
        source="test_simulation",
        data={
            "asset_id": "PUMP_CRITICAL_001",
            "asset_name": "محطة ضخ رئيسية - طرابلس",
            "asset_type": "pump_station",
            "health_score": 15.0,  # Critical threshold
            "previous_health_score": 85.0,
            "location": "طرابلس - المنطقة الصناعية",
            "severity": "CRITICAL"
        },
        timestamp=datetime.now()
    )
    
    # Process event (will trigger alerts)
    await alert_engine.process_event(event)
    
    logger.info("✅ Critical alert simulation complete")
