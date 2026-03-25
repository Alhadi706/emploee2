"""
Integration Helpers - مساعدات التكامل

يوفر دوال مساعدة لربط Personal AI مع الأنظمة الأخرى.

Author: Digital Employees Team
Phase: 6 - Personal AI Intelligence Layer
Date: March 2026
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


def connect_personal_ai_to_alert_engine(personal_alert_engine, alert_engine):
    """
    ربط Personal AI مع Alert Engine
    
    Args:
        personal_alert_engine: محرك التنبيهات الشخصية
        alert_engine: محرك التنبيهات الرئيسي
    """
    try:
        # When alert engine generates an alert, forward to personal AI
        original_notify = alert_engine.notify_alert if hasattr(alert_engine, 'notify_alert') else None
        
        async def enhanced_notify(alert_dict: Dict[str, Any], recipients: list):
            """Enhanced notification that includes personal AI"""
            # Call original notify
            if original_notify:
                await original_notify(alert_dict, recipients)
            
            # Process through Personal AI Engine
            from .personal_alerts import AlertEventType, AlertSeverityLevel
            
            # Map alert to event type
            event_type_map = {
                "asset_health": AlertEventType.ASSET_HEALTH_CRITICAL,
                "asset_failure": AlertEventType.ASSET_FAILURE,
                "project_delay": AlertEventType.PROJECT_DELAY,
                "risk": AlertEventType.RISK_ALERT,
                "maintenance": AlertEventType.MAINTENANCE_REQUIRED
            }
            
            event_type = event_type_map.get(
                alert_dict.get("alert_type"),
                AlertEventType.CUSTOM_EVENT
            )
            
            # Map severity
            severity_map = {
                "critical": AlertSeverityLevel.CRITICAL,
                "high": AlertSeverityLevel.HIGH,
                "medium": AlertSeverityLevel.MEDIUM,
                "low": AlertSeverityLevel.LOW,
                "info": AlertSeverityLevel.INFO
            }
            
            severity = severity_map.get(
                alert_dict.get("severity", "info").lower(),
                AlertSeverityLevel.INFO
            )
            
            # Process event through personal AI
            await personal_alert_engine.process_event(
                event_type=event_type,
                title=alert_dict.get("title", "تنبيه جديد"),
                message=alert_dict.get("message", ""),
                severity=severity,
                entity_type=alert_dict.get("entity_type"),
                entity_id=alert_dict.get("entity_id"),
                location_lat=alert_dict.get("location", {}).get("lat"),
                location_lon=alert_dict.get("location", {}).get("lon"),
                data=alert_dict
            )
        
        # Replace notify method
        alert_engine.notify_alert = enhanced_notify
        
        logger.info("✅ Personal AI connected to Alert Engine")
        logger.info("""
        Integration Flow:
        Event → Alert Engine → notify_alert() → Personal AI Engine
            → Check subscriptions → Send to subscribed users
        """)
        
    except Exception as e:
        logger.error(f"❌ Failed to connect Personal AI to Alert Engine: {str(e)}")


def connect_personal_ai_to_communication_gateway(
    personal_alert_engine,
    subscription_manager,
    communication_gateway
):
    """
    ربط Personal AI مع Communication Gateway
    
    Args:
        personal_alert_engine: محرك التنبيهات الشخصية
        subscription_manager: مدير الاشتراكات
        communication_gateway: بوابة الاتصالات
    """
    try:
        # Connect alert engine to gateway
        personal_alert_engine.set_communication_gateway(communication_gateway)
        
        # Connect subscription manager to alert engine
        subscription_manager.set_personal_alert_engine(personal_alert_engine)
        
        logger.info("✅ Personal AI connected to Communication Gateway")
        logger.info("""
        Integration Flow:
        User → Communication Gateway → Personal AI
            → Create/Manage Subscriptions
        
        Alert → Personal AI → Communication Gateway
            → Telegram/WhatsApp/Email/Dashboard
        """)
        
    except Exception as e:
        logger.error(f"❌ Failed to connect Personal AI to Communication Gateway: {str(e)}")


def connect_personal_ai_to_ai_orchestrator(
    subscription_manager,
    preferences_engine,
    ai_orchestrator
):
    """
    ربط Personal AI مع AI Orchestrator
    
    يتيح للمستخدمين إنشاء اشتراكات عبر الأوامر الطبيعية
    
    Args:
        subscription_manager: مدير الاشتراكات
        preferences_engine: محرك التفضيلات
        ai_orchestrator: موجه الذكاء الاصطناعي
    """
    try:
        # Register subscription commands
        subscription_commands = [
            "نبهني",
            "subscribe",
            "اشتراك",
            "أريد الحصول على",
            "أخبرني"
        ]
        
        async def handle_subscription_command(intent_result: Dict[str, Any]) -> Dict[str, Any]:
            """معالجة أوامر الاشتراك"""
            user_id = intent_result.get("user_id")
            message = intent_result.get("message", "")
            context = intent_result.get("context", {})
            
            # Create subscription from natural language
            subscription = await subscription_manager.create_from_natural_language(
                user_id=user_id,
                message=message,
                context=context
            )
            
            if subscription:
                return {
                    "success": True,
                    "response": f"✅ تم إنشاء الاشتراك: {subscription.description}",
                    "data": subscription.to_dict()
                }
            else:
                return {
                    "success": False,
                    "response": "❌ لم أتمكن من فهم طلب الاشتراك. يرجى المحاولة مرة أخرى.",
                    "suggestions": [
                        "نبهني إذا نزل المرتب",
                        "نبهني إذا صار عطل في الأصول",
                        "أخبرني بأي تأخير في المشاريع"
                    ]
                }
        
        # Register with orchestrator (if it has a tool registry)
        if hasattr(ai_orchestrator, 'register_tool'):
            ai_orchestrator.register_tool(
                name="create_subscription",
                handler=handle_subscription_command,
                description="إنشاء اشتراك في التنبيهات",
                keywords=subscription_commands
            )
        
        logger.info("✅ Personal AI connected to AI Orchestrator")
        logger.info("""
        Integration Flow:
        User: "نبهني إذا نزل المرتب"
            → AI Orchestrator → Intent Detection
            → create_subscription tool
            → Subscription Manager
            → ✅ Subscription created
        """)
        
    except Exception as e:
        logger.error(f"❌ Failed to connect Personal AI to AI Orchestrator: {str(e)}")


async def process_user_message_for_subscriptions(
    user_id: str,
    message: str,
    context: Optional[Dict[str, Any]] = None
) -> Optional[Dict[str, Any]]:
    """
    معالجة رسالة المستخدم للكشف عن طلبات الاشتراك
    
    Args:
        user_id: معرف المستخدم
        message: الرسالة
        context: السياق
    
    Returns:
        None إذا لم تكن رسالة اشتراك، أو Dict يحتوي على نتيجة الاشتراك
    """
    from .subscription_manager import get_subscription_manager
    
    # Check if message is a subscription request
    subscription_keywords = [
        "نبهني", "subscribe", "اشتراك", "أريد الحصول على",
        "أخبرني", "notify me", "alert me"
    ]
    
    message_lower = message.lower()
    is_subscription = any(kw in message_lower for kw in subscription_keywords)
    
    if not is_subscription:
        return None
    
    manager = get_subscription_manager()
    
    try:
        subscription = await manager.create_from_natural_language(
            user_id=user_id,
            message=message,
            context=context or {}
        )
        
        if subscription:
            return {
                "type": "subscription_created",
                "success": True,
                "subscription": subscription.to_dict(),
                "message": f"✅ تم إنشاء الاشتراك: {subscription.description}"
            }
        else:
            return {
                "type": "subscription_failed",
                "success": False,
                "message": "❌ لم أتمكن من فهم طلب الاشتراك."
            }
    
    except Exception as e:
        logger.error(f"❌ Failed to process subscription: {str(e)}")
        return {
            "type": "subscription_error",
            "success": False,
            "message": f"❌ خطأ في إنشاء الاشتراك: {str(e)}"
        }


async def send_test_personal_alert(user_id: str) -> bool:
    """
    إرسال تنبيه تجريبي للمستخدم
    
    Args:
        user_id: معرف المستخدم
    
    Returns:
        True إذا تم الإرسال بنجاح
    """
    from .personal_alerts import (
        get_personal_alert_engine,
        AlertEventType,
        AlertSeverityLevel,
        PersonalAlertType
    )
    
    try:
        engine = get_personal_alert_engine()
        
        alert = await engine.create_alert(
            user_id=user_id,
            event_type=AlertEventType.CUSTOM_EVENT,
            title="🧪 تنبيه تجريبي",
            message="هذا تنبيه تجريبي من نظام التنبيهات الشخصية. النظام يعمل بشكل صحيح!",
            severity=AlertSeverityLevel.INFO,
            alert_type=PersonalAlertType.PERSONAL_ALERT,
            data={
                "test": True,
                "timestamp": datetime.utcnow().isoformat()
            },
            tags=["test", "demo"]
        )
        
        success = await engine.send_alert(alert)
        
        if success:
            logger.info(f"✅ Test alert sent to user {user_id}")
        else:
            logger.warning(f"⚠️ Failed to send test alert to user {user_id}")
        
        return success
    
    except Exception as e:
        logger.error(f"❌ Failed to send test alert: {str(e)}")
        return False


async def initialize_personal_ai_system(
    alert_engine=None,
    communication_gateway=None,
    ai_orchestrator=None
) -> Dict[str, Any]:
    """
    تهيئة نظام Personal AI وربطه مع الأنظمة الأخرى
    
    Args:
        alert_engine: محرك التنبيهات (optional)
        communication_gateway: بوابة الاتصالات (optional)
        ai_orchestrator: موجه الذكاء الاصطناعي (optional)
    
    Returns:
        Dict يحتوي على حالة التهيئة
    """
    from .personal_alerts import get_personal_alert_engine
    from .subscription_manager import get_subscription_manager
    from .user_preferences_engine import get_preferences_engine
    
    try:
        # Initialize components
        personal_alert_engine = get_personal_alert_engine()
        subscription_manager = get_subscription_manager()
        preferences_engine = get_preferences_engine()
        
        logger.info("✅ Personal AI components initialized")
        
        # Connect to other systems
        if communication_gateway:
            connect_personal_ai_to_communication_gateway(
                personal_alert_engine,
                subscription_manager,
                communication_gateway
            )
        
        if alert_engine:
            connect_personal_ai_to_alert_engine(
                personal_alert_engine,
                alert_engine
            )
        
        if ai_orchestrator:
            connect_personal_ai_to_ai_orchestrator(
                subscription_manager,
                preferences_engine,
                ai_orchestrator
            )
        
        return {
            "success": True,
            "status": "operational",
            "components": {
                "personal_alert_engine": "initialized",
                "subscription_manager": "initialized",
                "preferences_engine": "initialized"
            },
            "integrations": {
                "alert_engine": alert_engine is not None,
                "communication_gateway": communication_gateway is not None,
                "ai_orchestrator": ai_orchestrator is not None
            }
        }
    
    except Exception as e:
        logger.error(f"❌ Failed to initialize Personal AI system: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }
