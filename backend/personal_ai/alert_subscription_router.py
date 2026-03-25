"""
Alert Subscription Router - موجه اشتراكات التنبيهات

يوفر FastAPI endpoints لإدارة الاشتراكات والتفضيلات الشخصية.

Author: Digital Employees Team
Phase: 6 - Personal AI Intelligence Layer
Date: March 2026
"""

from fastapi import APIRouter, HTTPException, Depends, Header, Request
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from datetime import datetime
import logging

from .personal_alerts import (
    AlertEventType,
    PersonalAlertType,
    AlertSeverityLevel,
    NotificationChannelType,
    SubscriptionStatus,
    get_personal_alert_engine
)
from .subscription_manager import get_subscription_manager
from .user_preferences_engine import (
    get_preferences_engine,
    NotificationFrequency,
    DashboardLayout
)

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/personal-ai", tags=["Personal AI"])


# ==================== Pydantic Models ====================

class CreateSubscriptionRequest(BaseModel):
    """طلب إنشاء اشتراك جديد"""
    event_type: str = Field(..., description="نوع الحدث")
    alert_type: Optional[str] = Field("personal_alert", description="نوع التنبيه")
    entity_type: Optional[str] = Field(None, description="نوع الكيان")
    entity_id: Optional[str] = Field(None, description="معرف الكيان")
    department: Optional[str] = Field(None, description="القسم")
    location_lat: Optional[float] = Field(None, description="خط العرض")
    location_lon: Optional[float] = Field(None, description="خط الطول")
    radius_km: Optional[float] = Field(None, description="نطاق المسافة")
    severity_threshold: Optional[str] = Field("info", description="حد الخطورة")
    channels: Optional[List[str]] = Field(["dashboard"], description="قنوات الإشعار")
    quiet_hours_start: Optional[int] = Field(None, description="بداية ساعات الهدوء")
    quiet_hours_end: Optional[int] = Field(None, description="نهاية ساعات الهدوء")
    expires_at: Optional[str] = Field(None, description="تاريخ الانتهاء")
    description: Optional[str] = Field("", description="وصف الاشتراك")
    tags: Optional[List[str]] = Field([], description="وسوم")


class NaturalLanguageSubscriptionRequest(BaseModel):
    """طلب إنشاء اشتراك من لغة طبيعية"""
    message: str = Field(..., description="الرسالة الطبيعية")
    location_lat: Optional[float] = Field(None, description="خط العرض")
    location_lon: Optional[float] = Field(None, description="خط الطول")
    radius_km: Optional[float] = Field(5.0, description="نطاق المسافة")
    source: Optional[str] = Field(None, description="مصدر الرسالة")


class UpdateSubscriptionRequest(BaseModel):
    """طلب تحديث اشتراك"""
    severity_threshold: Optional[str] = None
    channels: Optional[List[str]] = None
    quiet_hours_start: Optional[int] = None
    quiet_hours_end: Optional[int] = None
    status: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[List[str]] = None


class UpdatePreferencesRequest(BaseModel):
    """طلب تحديث التفضيلات"""
    language: Optional[str] = None
    timezone: Optional[str] = None
    notification_frequency: Optional[str] = None
    preferred_channels: Optional[List[str]] = None
    enable_quiet_hours: Optional[bool] = None
    quiet_hours_start: Optional[int] = None
    quiet_hours_end: Optional[int] = None
    critical_bypass_quiet: Optional[bool] = None
    default_severity_threshold: Optional[str] = None
    dashboard_layout: Optional[str] = None
    ai_verbosity: Optional[str] = None
    ai_learn_from_feedback: Optional[bool] = None


class FeedbackRequest(BaseModel):
    """طلب تقييم"""
    is_positive: bool = Field(..., description="هل التقييم إيجابي")
    comment: Optional[str] = Field(None, description="تعليق")


# ==================== Helper Functions ====================

def get_user_id(x_user_id: Optional[str] = Header(None)) -> str:
    """
    استخراج معرف المستخدم من الـ headers
    
    في الإنتاج، استخدم JWT authentication
    """
    if not x_user_id:
        raise HTTPException(status_code=401, detail="User ID header required")
    return x_user_id


def parse_enum_value(value: str, enum_class):
    """تحويل string إلى enum"""
    try:
        return enum_class[value.upper()]
    except KeyError:
        return enum_class(value.lower())


# ==================== Subscription Endpoints ====================

@router.post("/subscriptions", status_code=201)
async def create_subscription(
    request: CreateSubscriptionRequest,
    user_id: str = Depends(get_user_id)
) -> Dict[str, Any]:
    """
    إنشاء اشتراك جديد في التنبيهات
    
    **مثال:**
    ```json
    {
      "event_type": "salary_processed",
      "alert_type": "personal_alert",
      "severity_threshold": "info",
      "channels": ["telegram", "dashboard"]
    }
    ```
    """
    try:
        manager = get_subscription_manager()
        
        # Parse enums
        event_type = parse_enum_value(request.event_type, AlertEventType)
        alert_type = parse_enum_value(request.alert_type, PersonalAlertType)
        severity_threshold = parse_enum_value(request.severity_threshold, AlertSeverityLevel)
        channels = [parse_enum_value(ch, NotificationChannelType) for ch in request.channels]
        
        # Parse expires_at
        expires_at = None
        if request.expires_at:
            expires_at = datetime.fromisoformat(request.expires_at)
        
        # Create subscription
        subscription = await manager.create_subscription(
            user_id=user_id,
            event_type=event_type,
            alert_type=alert_type,
            entity_type=request.entity_type,
            entity_id=request.entity_id,
            department=request.department,
            location_lat=request.location_lat,
            location_lon=request.location_lon,
            radius_km=request.radius_km,
            severity_threshold=severity_threshold,
            channels=channels,
            quiet_hours_start=request.quiet_hours_start,
            quiet_hours_end=request.quiet_hours_end,
            expires_at=expires_at,
            description=request.description,
            tags=request.tags
        )
        
        return {
            "success": True,
            "subscription": subscription.to_dict(),
            "message": "تم إنشاء الاشتراك بنجاح"
        }
    
    except Exception as e:
        logger.error(f"❌ Failed to create subscription: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/subscriptions/natural-language", status_code=201)
async def create_subscription_from_text(
    request: NaturalLanguageSubscriptionRequest,
    user_id: str = Depends(get_user_id)
) -> Dict[str, Any]:
    """
    إنشاء اشتراك من جملة طبيعية
    
    **أمثلة:**
    - "نبهني إذا نزل المرتب"
    - "نبهني إذا صار عطل في أصول إدارة الصيانة"
    - "نبهني إذا صار خطر قرب هذا الموقع"
    """
    try:
        manager = get_subscription_manager()
        
        context = {
            "location_lat": request.location_lat,
            "location_lon": request.location_lon,
            "radius_km": request.radius_km,
            "source": request.source
        }
        
        subscription = await manager.create_from_natural_language(
            user_id=user_id,
            message=request.message,
            context=context
        )
        
        if not subscription:
            raise HTTPException(
                status_code=400,
                detail="لم أتمكن من فهم طلب الاشتراك. يرجى المحاولة مرة أخرى."
            )
        
        return {
            "success": True,
            "subscription": subscription.to_dict(),
            "message": f"تم إنشاء الاشتراك: {subscription.description}"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Failed to create subscription from text: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/subscriptions")
async def get_subscriptions(
    active_only: bool = False,
    user_id: str = Depends(get_user_id)
) -> Dict[str, Any]:
    """
    الحصول على جميع اشتراكات المستخدم
    
    **Query Parameters:**
    - active_only: فقط الاشتراكات النشطة
    """
    try:
        manager = get_subscription_manager()
        subscriptions = await manager.get_user_subscriptions(user_id, active_only)
        
        return {
            "success": True,
            "count": len(subscriptions),
            "subscriptions": [sub.to_dict() for sub in subscriptions]
        }
    
    except Exception as e:
        logger.error(f"❌ Failed to get subscriptions: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/subscriptions/{subscription_id}")
async def get_subscription(
    subscription_id: int,
    user_id: str = Depends(get_user_id)
) -> Dict[str, Any]:
    """الحصول على اشتراك محدد"""
    try:
        manager = get_subscription_manager()
        subscription = manager.get_subscription(subscription_id, user_id)
        
        if not subscription:
            raise HTTPException(status_code=404, detail="Subscription not found")
        
        return {
            "success": True,
            "subscription": subscription.to_dict()
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Failed to get subscription: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.patch("/subscriptions/{subscription_id}")
async def update_subscription(
    subscription_id: int,
    request: UpdateSubscriptionRequest,
    user_id: str = Depends(get_user_id)
) -> Dict[str, Any]:
    """تحديث اشتراك موجود"""
    try:
        manager = get_subscription_manager()
        
        # Build updates dict
        updates = {}
        if request.severity_threshold:
            updates['severity_threshold'] = parse_enum_value(
                request.severity_threshold, AlertSeverityLevel
            )
        if request.channels:
            updates['channels'] = [
                parse_enum_value(ch, NotificationChannelType) for ch in request.channels
            ]
        if request.status:
            updates['status'] = parse_enum_value(request.status, SubscriptionStatus)
        if request.quiet_hours_start is not None:
            updates['quiet_hours_start'] = request.quiet_hours_start
        if request.quiet_hours_end is not None:
            updates['quiet_hours_end'] = request.quiet_hours_end
        if request.description:
            updates['description'] = request.description
        if request.tags:
            updates['tags'] = request.tags
        
        subscription = await manager.update_subscription(
            subscription_id, user_id, **updates
        )
        
        if not subscription:
            raise HTTPException(status_code=404, detail="Subscription not found")
        
        return {
            "success": True,
            "subscription": subscription.to_dict(),
            "message": "تم تحديث الاشتراك بنجاح"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Failed to update subscription: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/subscriptions/{subscription_id}")
async def delete_subscription(
    subscription_id: int,
    user_id: str = Depends(get_user_id)
) -> Dict[str, Any]:
    """حذف اشتراك"""
    try:
        manager = get_subscription_manager()
        success = await manager.delete_subscription(subscription_id, user_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Subscription not found")
        
        return {
            "success": True,
            "message": "تم حذف الاشتراك بنجاح"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Failed to delete subscription: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/subscriptions/{subscription_id}/pause")
async def pause_subscription(
    subscription_id: int,
    user_id: str = Depends(get_user_id)
) -> Dict[str, Any]:
    """إيقاف اشتراك مؤقتاً"""
    try:
        manager = get_subscription_manager()
        success = await manager.pause_subscription(subscription_id, user_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Subscription not found")
        
        return {
            "success": True,
            "message": "تم إيقاف الاشتراك مؤقتاً"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Failed to pause subscription: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/subscriptions/{subscription_id}/resume")
async def resume_subscription(
    subscription_id: int,
    user_id: str = Depends(get_user_id)
) -> Dict[str, Any]:
    """استئناف اشتراك"""
    try:
        manager = get_subscription_manager()
        success = await manager.resume_subscription(subscription_id, user_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Subscription not found")
        
        return {
            "success": True,
            "message": "تم استئناف الاشتراك"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Failed to resume subscription: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/subscriptions/stats")
async def get_subscription_stats(
    user_id: str = Depends(get_user_id)
) -> Dict[str, Any]:
    """إحصائيات الاشتراكات"""
    try:
        manager = get_subscription_manager()
        stats = await manager.get_subscription_stats(user_id)
        
        return {
            "success": True,
            "stats": stats
        }
    
    except Exception as e:
        logger.error(f"❌ Failed to get subscription stats: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Alert Endpoints ====================

@router.get("/alerts")
async def get_alerts(
    unread_only: bool = False,
    limit: int = 50,
    user_id: str = Depends(get_user_id)
) -> Dict[str, Any]:
    """
    الحصول على تنبيهات المستخدم
    
    **Query Parameters:**
    - unread_only: فقط التنبيهات غير المقروءة
    - limit: الحد الأقصى للتنبيهات (default: 50)
    """
    try:
        engine = get_personal_alert_engine()
        alerts = await engine.get_user_alerts(user_id, unread_only, limit)
        
        return {
            "success": True,
            "count": len(alerts),
            "alerts": [alert.to_dict() for alert in alerts]
        }
    
    except Exception as e:
        logger.error(f"❌ Failed to get alerts: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/alerts/{alert_id}/read")
async def mark_alert_as_read(
    alert_id: int,
    user_id: str = Depends(get_user_id)
) -> Dict[str, Any]:
    """وضع علامة مقروء على التنبيه"""
    try:
        engine = get_personal_alert_engine()
        success = await engine.mark_as_read(alert_id, user_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        return {
            "success": True,
            "message": "تم وضع علامة مقروء"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Failed to mark alert as read: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: int,
    user_id: str = Depends(get_user_id)
) -> Dict[str, Any]:
    """تأكيد التنبيه"""
    try:
        engine = get_personal_alert_engine()
        success = await engine.acknowledge_alert(alert_id, user_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        # Record interaction
        prefs_engine = get_preferences_engine()
        await prefs_engine.record_alert_action(user_id, "unknown", "acknowledged")
        
        return {
            "success": True,
            "message": "تم تأكيد التنبيه"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Failed to acknowledge alert: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/alerts/stats")
async def get_alert_stats(
    user_id: str = Depends(get_user_id)
) -> Dict[str, Any]:
    """إحصائيات التنبيهات"""
    try:
        engine = get_personal_alert_engine()
        stats = await engine.get_alert_stats(user_id)
        
        return {
            "success": True,
            "stats": stats
        }
    
    except Exception as e:
        logger.error(f"❌ Failed to get alert stats: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Preferences Endpoints ====================

@router.get("/preferences")
async def get_preferences(
    user_id: str = Depends(get_user_id)
) -> Dict[str, Any]:
    """الحصول على تفضيلات المستخدم"""
    try:
        engine = get_preferences_engine()
        preferences = await engine.get_preferences(user_id)
        
        return {
            "success": True,
            "preferences": preferences.to_dict()
        }
    
    except Exception as e:
        logger.error(f"❌ Failed to get preferences: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.patch("/preferences")
async def update_preferences(
    request: UpdatePreferencesRequest,
    user_id: str = Depends(get_user_id)
) -> Dict[str, Any]:
    """تحديث تفضيلات المستخدم"""
    try:
        engine = get_preferences_engine()
        
        # Build updates dict
        updates = {}
        if request.language:
            updates['language'] = request.language
        if request.timezone:
            updates['timezone'] = request.timezone
        if request.notification_frequency:
            updates['notification_frequency'] = parse_enum_value(
                request.notification_frequency, NotificationFrequency
            )
        if request.preferred_channels:
            updates['preferred_channels'] = [
                parse_enum_value(ch, NotificationChannelType) for ch in request.preferred_channels
            ]
        if request.enable_quiet_hours is not None:
            updates['enable_quiet_hours'] = request.enable_quiet_hours
        if request.quiet_hours_start is not None:
            updates['quiet_hours_start'] = request.quiet_hours_start
        if request.quiet_hours_end is not None:
            updates['quiet_hours_end'] = request.quiet_hours_end
        if request.critical_bypass_quiet is not None:
            updates['critical_bypass_quiet'] = request.critical_bypass_quiet
        if request.default_severity_threshold:
            updates['default_severity_threshold'] = parse_enum_value(
                request.default_severity_threshold, AlertSeverityLevel
            )
        if request.dashboard_layout:
            updates['dashboard_layout'] = parse_enum_value(
                request.dashboard_layout, DashboardLayout
            )
        if request.ai_verbosity:
            updates['ai_verbosity'] = request.ai_verbosity
        if request.ai_learn_from_feedback is not None:
            updates['ai_learn_from_feedback'] = request.ai_learn_from_feedback
        
        preferences = await engine.update_preferences(user_id, updates)
        
        return {
            "success": True,
            "preferences": preferences.to_dict(),
            "message": "تم تحديث التفضيلات بنجاح"
        }
    
    except Exception as e:
        logger.error(f"❌ Failed to update preferences: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/intelligence")
async def get_intelligence_summary(
    user_id: str = Depends(get_user_id)
) -> Dict[str, Any]:
    """
    الحصول على ملخص الذكاء الشخصي
    
    يتضمن التفضيلات، الأنماط السلوكية، والاقتراحات
    """
    try:
        engine = get_preferences_engine()
        summary = await engine.get_user_intelligence_summary(user_id)
        
        return {
            "success": True,
            "intelligence": summary
        }
    
    except Exception as e:
        logger.error(f"❌ Failed to get intelligence summary: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/suggestions")
async def get_preference_suggestions(
    user_id: str = Depends(get_user_id)
) -> Dict[str, Any]:
    """الحصول على اقتراحات تحسين التفضيلات"""
    try:
        engine = get_preferences_engine()
        suggestions = await engine.suggest_preferences(user_id)
        
        return {
            "success": True,
            "suggestions": suggestions
        }
    
    except Exception as e:
        logger.error(f"❌ Failed to get suggestions: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/suggestions/apply")
async def apply_suggestions(
    apply_all: bool = False,
    user_id: str = Depends(get_user_id)
) -> Dict[str, Any]:
    """تطبيق الاقتراحات تلقائياً"""
    try:
        engine = get_preferences_engine()
        applied = await engine.auto_apply_suggestions(user_id, apply_all)
        
        return {
            "success": True,
            "applied": applied,
            "message": f"تم تطبيق {len(applied)} اقتراح"
        }
    
    except Exception as e:
        logger.error(f"❌ Failed to apply suggestions: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/feedback")
async def submit_feedback(
    request: FeedbackRequest,
    user_id: str = Depends(get_user_id)
) -> Dict[str, Any]:
    """إرسال تقييم"""
    try:
        engine = get_preferences_engine()
        await engine.record_feedback(user_id, request.is_positive)
        
        return {
            "success": True,
            "message": "شكراً على تقييمك!"
        }
    
    except Exception as e:
        logger.error(f"❌ Failed to submit feedback: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Export / Import ====================

@router.get("/preferences/export")
async def export_preferences(
    user_id: str = Depends(get_user_id)
) -> Dict[str, Any]:
    """تصدير التفضيلات كـ JSON"""
    try:
        engine = get_preferences_engine()
        json_data = await engine.export_preferences(user_id)
        
        return {
            "success": True,
            "data": json_data
        }
    
    except Exception as e:
        logger.error(f"❌ Failed to export preferences: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/preferences/import")
async def import_preferences(
    request: Dict[str, Any],
    user_id: str = Depends(get_user_id)
) -> Dict[str, Any]:
    """استيراد التفضيلات من JSON"""
    try:
        engine = get_preferences_engine()
        import json
        json_data = json.dumps(request)
        success = await engine.import_preferences(user_id, json_data)
        
        if not success:
            raise HTTPException(status_code=400, detail="Invalid preferences data")
        
        return {
            "success": True,
            "message": "تم استيراد التفضيلات بنجاح"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Failed to import preferences: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Health Check ====================

@router.get("/status")
async def get_status() -> Dict[str, Any]:
    """حالة Personal AI Layer"""
    try:
        engine = get_personal_alert_engine()
        manager = get_subscription_manager()
        prefs_engine = get_preferences_engine()
        
        return {
            "success": True,
            "status": "operational",
            "components": {
                "personal_alert_engine": "active",
                "subscription_manager": "active",
                "preferences_engine": "active"
            },
            "stats": {
                "total_alerts": len(engine.alerts),
                "total_subscriptions": len(manager.subscriptions),
                "total_users": len(prefs_engine.preferences)
            }
        }
    
    except Exception as e:
        logger.error(f"❌ Failed to get status: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
