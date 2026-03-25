"""
Subscription Manager - مدير الاشتراكات

يوفر إدارة شاملة لاشتراكات المستخدمين في التنبيهات.
يتيح إنشاء، تعديل، حذف، وتعطيل الاشتراكات.

Author: Digital Employees Team
Phase: 6 - Personal AI Intelligence Layer
Date: March 2026
"""

from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import logging
import re
from dataclasses import asdict

from .personal_alerts import (
    AlertSubscription,
    AlertEventType,
    PersonalAlertType,
    AlertSeverityLevel,
    NotificationChannelType,
    SubscriptionStatus
)

logger = logging.getLogger(__name__)


class SubscriptionManager:
    """
    مدير الاشتراكات
    
    يدير جميع اشتراكات التنبيهات للمستخدمين
    """
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, 'initialized'):
            self.subscriptions: List[AlertSubscription] = []
            self.personal_alert_engine = None
            self.initialized = True
            logger.info("✅ Subscription Manager initialized")
    
    def set_personal_alert_engine(self, engine):
        """ربط مع Personal Alert Engine"""
        self.personal_alert_engine = engine
        # Sync subscriptions
        if self.personal_alert_engine:
            self.personal_alert_engine.subscriptions = self.subscriptions
        logger.info("✅ Personal Alert Engine connected to Subscription Manager")
    
    async def create_subscription(
        self,
        user_id: str,
        event_type: AlertEventType,
        alert_type: PersonalAlertType = PersonalAlertType.PERSONAL_ALERT,
        entity_type: Optional[str] = None,
        entity_id: Optional[str] = None,
        department: Optional[str] = None,
        location_lat: Optional[float] = None,
        location_lon: Optional[float] = None,
        radius_km: Optional[float] = None,
        severity_threshold: AlertSeverityLevel = AlertSeverityLevel.INFO,
        channels: Optional[List[NotificationChannelType]] = None,
        quiet_hours_start: Optional[int] = None,
        quiet_hours_end: Optional[int] = None,
        expires_at: Optional[datetime] = None,
        description: str = "",
        tags: Optional[List[str]] = None
    ) -> AlertSubscription:
        """
        إنشاء اشتراك جديد
        
        Args:
            user_id: معرف المستخدم
            event_type: نوع الحدث
            alert_type: نوع التنبيه
            entity_type: نوع الكيان (optional)
            entity_id: معرف الكيان (optional)
            department: القسم (optional)
            location_lat: خط العرض للموقع (optional)
            location_lon: خط الطول للموقع (optional)
            radius_km: نطاق المسافة بالكيلومتر (optional)
            severity_threshold: حد الخطورة الأدنى
            channels: قنوات الإشعارات
            quiet_hours_start: بداية ساعات الهدوء (optional)
            quiet_hours_end: نهاية ساعات الهدوء (optional)
            expires_at: تاريخ انتهاء الاشتراك (optional)
            description: وصف الاشتراك
            tags: وسوم (optional)
        
        Returns:
            AlertSubscription: الاشتراك المُنشأ
        """
        # Validate inputs
        if channels is None:
            channels = [NotificationChannelType.DASHBOARD]
        
        if tags is None:
            tags = []
        
        # Check for duplicates
        existing = self._find_duplicate_subscription(
            user_id, event_type, entity_type, entity_id, department
        )
        
        if existing:
            logger.warning(f"Similar subscription already exists for user {user_id}")
            return existing
        
        # Create subscription
        subscription = AlertSubscription(
            id=len(self.subscriptions) + 1,
            user_id=user_id,
            alert_type=alert_type,
            event_type=event_type,
            entity_type=entity_type,
            entity_id=entity_id,
            department=department,
            location_lat=location_lat,
            location_lon=location_lon,
            radius_km=radius_km,
            severity_threshold=severity_threshold,
            channels=channels,
            quiet_hours_start=quiet_hours_start,
            quiet_hours_end=quiet_hours_end,
            status=SubscriptionStatus.ACTIVE,
            expires_at=expires_at,
            description=description,
            tags=tags
        )
        
        self.subscriptions.append(subscription)
        
        # Sync with alert engine
        if self.personal_alert_engine:
            self.personal_alert_engine.subscriptions = self.subscriptions
        
        logger.info(
            f"✅ Created subscription {subscription.id} for user {user_id}: "
            f"{event_type.value} via {[ch.value for ch in channels]}"
        )
        
        return subscription
    
    async def create_from_natural_language(
        self,
        user_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Optional[AlertSubscription]:
        """
        إنشاء اشتراك من جملة طبيعية
        
        أمثلة:
        - "نبهني إذا نزل المرتب"
        - "نبهني إذا صار عطل في أصول إدارة الصيانة"
        - "نبهني إذا صار خطر قرب هذا الموقع"
        
        Args:
            user_id: معرف المستخدم
            message: الرسالة الطبيعية
            context: سياق إضافي (موقع، قسم، إلخ)
        
        Returns:
            AlertSubscription أو None إذا فشل التحليل
        """
        message_lower = message.lower()
        
        # Extract event type from message
        event_type = self._extract_event_type(message_lower)
        if not event_type:
            logger.warning(f"Could not determine event type from: {message}")
            return None
        
        # Extract entity information
        entity_type = self._extract_entity_type(message_lower)
        entity_id = None
        
        # Extract location if mentioned
        location_lat = None
        location_lon = None
        radius_km = None
        
        if context:
            location_lat = context.get("location_lat")
            location_lon = context.get("location_lon")
            radius_km = context.get("radius_km", 5.0)  # Default 5km
            entity_id = context.get("entity_id")
        
        # Extract department if mentioned
        department = self._extract_department(message_lower)
        
        # Determine alert type
        alert_type = self._determine_alert_type(
            message_lower, entity_type, department, location_lat is not None
        )
        
        # Determine severity threshold
        severity_threshold = self._extract_severity(message_lower)
        
        # Determine channels
        channels = self._extract_channels(message_lower, context)
        
        # Create description
        description = f"اشتراك تلقائي: {message}"
        
        # Create subscription
        subscription = await self.create_subscription(
            user_id=user_id,
            event_type=event_type,
            alert_type=alert_type,
            entity_type=entity_type,
            entity_id=entity_id,
            department=department,
            location_lat=location_lat,
            location_lon=location_lon,
            radius_km=radius_km,
            severity_threshold=severity_threshold,
            channels=channels,
            description=description,
            tags=["auto-created", "natural-language"]
        )
        
        logger.info(f"✅ Created subscription from natural language: '{message}'")
        return subscription
    
    def _extract_event_type(self, message: str) -> Optional[AlertEventType]:
        """استخراج نوع الحدث من الرسالة"""
        
        # Salary events
        if any(kw in message for kw in ["مرتب", "راتب", "salary"]):
            return AlertEventType.SALARY_PROCESSED
        
        # Asset events
        if any(kw in message for kw in ["عطل", "خلل", "failure", "broken"]):
            return AlertEventType.ASSET_FAILURE
        
        if any(kw in message for kw in ["صيانة", "maintenance"]):
            return AlertEventType.MAINTENANCE_REQUIRED
        
        # Project events
        if any(kw in message for kw in ["تأخير", "delay"]):
            return AlertEventType.PROJECT_DELAY
        
        if any(kw in message for kw in ["مشروع", "project"]):
            return AlertEventType.PROJECT_STATUS_CHANGE
        
        # Risk events
        if any(kw in message for kw in ["خطر", "risk", "تهديد", "threat"]):
            return AlertEventType.RISK_ALERT
        
        # Attendance events
        if any(kw in message for kw in ["حضور", "غياب", "attendance"]):
            return AlertEventType.ATTENDANCE_VIOLATION
        
        # Leave events
        if any(kw in message for kw in ["إجازة", "leave"]):
            return AlertEventType.LEAVE_APPROVED
        
        # Work order events
        if any(kw in message for kw in ["أمر عمل", "work order"]):
            return AlertEventType.WORK_ORDER_CREATED
        
        # Location events
        if any(kw in message for kw in ["موقع", "مكان", "location", "قرب", "near"]):
            return AlertEventType.LOCATION_ALERT
        
        return None
    
    def _extract_entity_type(self, message: str) -> Optional[str]:
        """استخراج نوع الكيان من الرسالة"""
        
        if any(kw in message for kw in ["أصل", "asset", "معدة", "equipment"]):
            return "asset"
        
        if any(kw in message for kw in ["مشروع", "project"]):
            return "project"
        
        if any(kw in message for kw in ["موظف", "employee"]):
            return "employee"
        
        if any(kw in message for kw in ["قسم", "department", "إدارة"]):
            return "department"
        
        return None
    
    def _extract_department(self, message: str) -> Optional[str]:
        """استخراج اسم القسم من الرسالة"""
        
        departments = {
            "صيانة": "maintenance",
            "مالية": "finance",
            "موارد بشرية": "hr",
            "مشاريع": "projects",
            "أصول": "assets",
            "maintenance": "maintenance",
            "finance": "finance",
            "hr": "hr",
            "projects": "projects"
        }
        
        for arabic, english in departments.items():
            if arabic in message or english in message:
                return english
        
        return None
    
    def _determine_alert_type(
        self,
        message: str,
        entity_type: Optional[str],
        department: Optional[str],
        has_location: bool
    ) -> PersonalAlertType:
        """تحديد نوع التنبيه"""
        
        if has_location:
            return PersonalAlertType.LOCATION_ALERT
        
        if department:
            return PersonalAlertType.DEPARTMENT_ALERT
        
        if entity_type == "asset":
            return PersonalAlertType.ASSET_ALERT
        
        if entity_type == "project":
            return PersonalAlertType.PROJECT_ALERT
        
        return PersonalAlertType.PERSONAL_ALERT
    
    def _extract_severity(self, message: str) -> AlertSeverityLevel:
        """استخراج مستوى الخطورة من الرسالة"""
        
        if any(kw in message for kw in ["عاجل", "حرج", "critical", "urgent"]):
            return AlertSeverityLevel.CRITICAL
        
        if any(kw in message for kw in ["عالي", "high", "مهم", "important"]):
            return AlertSeverityLevel.HIGH
        
        if any(kw in message for kw in ["متوسط", "medium"]):
            return AlertSeverityLevel.MEDIUM
        
        return AlertSeverityLevel.INFO
    
    def _extract_channels(
        self,
        message: str,
        context: Optional[Dict[str, Any]]
    ) -> List[NotificationChannelType]:
        """استخراج قنوات الإشعار المطلوبة"""
        
        channels = []
        
        # Check message for channel mentions
        if any(kw in message for kw in ["تليجرام", "telegram"]):
            channels.append(NotificationChannelType.TELEGRAM)
        
        if any(kw in message for kw in ["واتساب", "whatsapp"]):
            channels.append(NotificationChannelType.WHATSAPP)
        
        if any(kw in message for kw in ["ايميل", "email", "بريد"]):
            channels.append(NotificationChannelType.EMAIL)
        
        # Check context for user's current channel
        if context and "source" in context:
            source = context["source"]
            if source == "telegram" and NotificationChannelType.TELEGRAM not in channels:
                channels.append(NotificationChannelType.TELEGRAM)
            elif source == "whatsapp" and NotificationChannelType.WHATSAPP not in channels:
                channels.append(NotificationChannelType.WHATSAPP)
        
        # Default to dashboard
        if not channels:
            channels.append(NotificationChannelType.DASHBOARD)
        
        return channels
    
    def _find_duplicate_subscription(
        self,
        user_id: str,
        event_type: AlertEventType,
        entity_type: Optional[str],
        entity_id: Optional[str],
        department: Optional[str]
    ) -> Optional[AlertSubscription]:
        """البحث عن اشتراك مماثل"""
        
        for sub in self.subscriptions:
            if (sub.user_id == user_id and
                sub.event_type == event_type and
                sub.entity_type == entity_type and
                sub.entity_id == entity_id and
                sub.department == department and
                sub.status == SubscriptionStatus.ACTIVE):
                return sub
        
        return None
    
    async def update_subscription(
        self,
        subscription_id: int,
        user_id: str,
        **updates
    ) -> Optional[AlertSubscription]:
        """
        تحديث اشتراك موجود
        
        Args:
            subscription_id: معرف الاشتراك
            user_id: معرف المستخدم (للتحقق من الصلاحية)
            **updates: التحديثات المطلوبة
        
        Returns:
            AlertSubscription المحدث أو None
        """
        subscription = self.get_subscription(subscription_id, user_id)
        if not subscription:
            logger.warning(f"Subscription {subscription_id} not found for user {user_id}")
            return None
        
        # Update allowed fields
        allowed_fields = [
            'severity_threshold', 'channels', 'quiet_hours_start',
            'quiet_hours_end', 'status', 'description', 'tags',
            'expires_at', 'location_lat', 'location_lon', 'radius_km'
        ]
        
        for key, value in updates.items():
            if key in allowed_fields and hasattr(subscription, key):
                setattr(subscription, key, value)
        
        subscription.updated_at = datetime.utcnow()
        
        # Sync with alert engine
        if self.personal_alert_engine:
            self.personal_alert_engine.subscriptions = self.subscriptions
        
        logger.info(f"✅ Updated subscription {subscription_id}")
        return subscription
    
    async def delete_subscription(
        self,
        subscription_id: int,
        user_id: str
    ) -> bool:
        """
        حذف اشتراك
        
        Args:
            subscription_id: معرف الاشتراك
            user_id: معرف المستخدم (للتحقق من الصلاحية)
        
        Returns:
            True إذا تم الحذف بنجاح
        """
        subscription = self.get_subscription(subscription_id, user_id)
        if not subscription:
            logger.warning(f"Subscription {subscription_id} not found for user {user_id}")
            return False
        
        self.subscriptions.remove(subscription)
        
        # Sync with alert engine
        if self.personal_alert_engine:
            self.personal_alert_engine.subscriptions = self.subscriptions
        
        logger.info(f"✅ Deleted subscription {subscription_id}")
        return True
    
    async def pause_subscription(
        self,
        subscription_id: int,
        user_id: str
    ) -> bool:
        """إيقاف اشتراك مؤقتاً"""
        return await self.update_subscription(
            subscription_id,
            user_id,
            status=SubscriptionStatus.PAUSED
        ) is not None
    
    async def resume_subscription(
        self,
        subscription_id: int,
        user_id: str
    ) -> bool:
        """استئناف اشتراك"""
        return await self.update_subscription(
            subscription_id,
            user_id,
            status=SubscriptionStatus.ACTIVE
        ) is not None
    
    def get_subscription(
        self,
        subscription_id: int,
        user_id: str
    ) -> Optional[AlertSubscription]:
        """الحصول على اشتراك محدد"""
        for sub in self.subscriptions:
            if sub.id == subscription_id and sub.user_id == user_id:
                return sub
        return None
    
    async def get_user_subscriptions(
        self,
        user_id: str,
        active_only: bool = False
    ) -> List[AlertSubscription]:
        """
        الحصول على جميع اشتراكات المستخدم
        
        Args:
            user_id: معرف المستخدم
            active_only: فقط الاشتراكات النشطة
        
        Returns:
            List[AlertSubscription]: قائمة الاشتراكات
        """
        user_subs = [sub for sub in self.subscriptions if sub.user_id == user_id]
        
        if active_only:
            user_subs = [sub for sub in user_subs if sub.is_active()]
        
        # Sort by created_at descending
        user_subs.sort(key=lambda s: s.created_at, reverse=True)
        
        return user_subs
    
    async def get_subscriptions_by_event(
        self,
        event_type: AlertEventType
    ) -> List[AlertSubscription]:
        """الحصول على جميع الاشتراكات لنوع حدث معين"""
        return [
            sub for sub in self.subscriptions
            if sub.event_type == event_type and sub.is_active()
        ]
    
    async def get_subscription_stats(self, user_id: str) -> Dict[str, Any]:
        """إحصائيات الاشتراكات للمستخدم"""
        user_subs = await self.get_user_subscriptions(user_id)
        
        return {
            "total": len(user_subs),
            "active": len([s for s in user_subs if s.status == SubscriptionStatus.ACTIVE]),
            "paused": len([s for s in user_subs if s.status == SubscriptionStatus.PAUSED]),
            "by_event_type": {
                event_type.value: len([
                    s for s in user_subs if s.event_type == event_type
                ])
                for event_type in AlertEventType
            },
            "by_alert_type": {
                alert_type.value: len([
                    s for s in user_subs if s.alert_type == alert_type
                ])
                for alert_type in PersonalAlertType
            },
            "by_channel": {
                "telegram": len([s for s in user_subs if NotificationChannelType.TELEGRAM in s.channels]),
                "whatsapp": len([s for s in user_subs if NotificationChannelType.WHATSAPP in s.channels]),
                "email": len([s for s in user_subs if NotificationChannelType.EMAIL in s.channels]),
                "dashboard": len([s for s in user_subs if NotificationChannelType.DASHBOARD in s.channels])
            }
        }
    
    async def cleanup_expired_subscriptions(self) -> int:
        """
        تنظيف الاشتراكات المنتهية
        
        Returns:
            عدد الاشتراكات التي تم حذفها
        """
        now = datetime.utcnow()
        expired = [
            sub for sub in self.subscriptions
            if sub.expires_at and sub.expires_at < now
        ]
        
        for sub in expired:
            sub.status = SubscriptionStatus.EXPIRED
        
        logger.info(f"✅ Marked {len(expired)} subscriptions as expired")
        return len(expired)


# Singleton instance
_subscription_manager = None


def get_subscription_manager() -> SubscriptionManager:
    """الحصول على instance وحيد من SubscriptionManager"""
    global _subscription_manager
    if _subscription_manager is None:
        _subscription_manager = SubscriptionManager()
    return _subscription_manager
