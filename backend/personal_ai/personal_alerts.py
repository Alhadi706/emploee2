"""
Personal Alert System - نظام التنبيهات الشخصية

يوفر إدارة شاملة للتنبيهات الشخصية للمستخدمين.
يتيح للمستخدمين الاشتراك في أحداث معينة واستقبال إشعارات مخصصة.

Author: Digital Employees Team
Phase: 6 - Personal AI Intelligence Layer
Date: March 2026
"""

from enum import Enum
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from dataclasses import dataclass, field
import asyncio
import logging
from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


class AlertEventType(Enum):
    """أنواع الأحداث التي يمكن الاشتراك فيها"""
    
    # HR Events - أحداث الموارد البشرية
    SALARY_PROCESSED = "salary_processed"
    ATTENDANCE_VIOLATION = "attendance_violation"
    LEAVE_APPROVED = "leave_approved"
    LEAVE_REJECTED = "leave_rejected"
    OVERTIME_APPROVED = "overtime_approved"
    CONTRACT_EXPIRING = "contract_expiring"
    
    # Asset Events - أحداث الأصول
    ASSET_FAILURE = "asset_failure"
    ASSET_MAINTENANCE_DUE = "asset_maintenance_due"
    ASSET_HEALTH_CRITICAL = "asset_health_critical"
    ASSET_HEALTH_WARNING = "asset_health_warning"
    ASSET_OFFLINE = "asset_offline"
    
    # Project Events - أحداث المشاريع
    PROJECT_DELAY = "project_delay"
    PROJECT_MILESTONE = "project_milestone"
    PROJECT_BUDGET_WARNING = "project_budget_warning"
    PROJECT_BUDGET_EXCEEDED = "project_budget_exceeded"
    PROJECT_STATUS_CHANGE = "project_status_change"
    
    # Risk Events - أحداث المخاطر
    RISK_ALERT = "risk_alert"
    RISK_ESCALATED = "risk_escalated"
    RISK_MITIGATED = "risk_mitigated"
    
    # Maintenance Events - أحداث الصيانة
    MAINTENANCE_REQUIRED = "maintenance_required"
    MAINTENANCE_COMPLETED = "maintenance_completed"
    MAINTENANCE_OVERDUE = "maintenance_overdue"
    WORK_ORDER_CREATED = "work_order_created"
    WORK_ORDER_ASSIGNED = "work_order_assigned"
    
    # Location Events - أحداث الموقع
    LOCATION_ALERT = "location_alert"
    ASSET_NEAR_LOCATION = "asset_near_location"
    INCIDENT_NEAR_LOCATION = "incident_near_location"
    
    # Financial Events - أحداث مالية
    INVOICE_APPROVED = "invoice_approved"
    INVOICE_REJECTED = "invoice_rejected"
    PAYMENT_PROCESSED = "payment_processed"
    BUDGET_ALERT = "budget_alert"
    
    # Custom Events - أحداث مخصصة
    CUSTOM_EVENT = "custom_event"


class PersonalAlertType(Enum):
    """أنواع التنبيهات الشخصية"""
    
    PERSONAL_ALERT = "personal_alert"  # تنبيه شخصي للمستخدم
    DEPARTMENT_ALERT = "department_alert"  # تنبيه للقسم
    LOCATION_ALERT = "location_alert"  # تنبيه موقع جغرافي
    ASSET_ALERT = "asset_alert"  # تنبيه أصل محدد
    PROJECT_ALERT = "project_alert"  # تنبيه مشروع
    ROLE_ALERT = "role_alert"  # تنبيه حسب الدور الوظيفي


class AlertSeverityLevel(Enum):
    """مستويات خطورة التنبيهات"""
    
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class NotificationChannelType(Enum):
    """قنوات الإشعارات"""
    
    DASHBOARD = "dashboard"
    TELEGRAM = "telegram"
    WHATSAPP = "whatsapp"
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"


class SubscriptionStatus(Enum):
    """حالة الاشتراك"""
    
    ACTIVE = "active"
    PAUSED = "paused"
    INACTIVE = "inactive"
    EXPIRED = "expired"


@dataclass
class PersonalAlert:
    """
    تنبيه شخصي
    
    يمثل تنبيه واحد يمكن إرساله للمستخدم
    """
    
    id: Optional[int] = None
    user_id: str = ""
    alert_type: PersonalAlertType = PersonalAlertType.PERSONAL_ALERT
    event_type: AlertEventType = AlertEventType.CUSTOM_EVENT
    title: str = ""
    message: str = ""
    severity: AlertSeverityLevel = AlertSeverityLevel.INFO
    
    # Context data
    entity_type: Optional[str] = None  # "asset", "project", "employee"
    entity_id: Optional[str] = None
    location_lat: Optional[float] = None
    location_lon: Optional[float] = None
    
    # Metadata
    data: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)
    
    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    sent_at: Optional[datetime] = None
    read_at: Optional[datetime] = None
    
    # Status
    is_sent: bool = False
    is_read: bool = False
    is_acknowledged: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """تحويل إلى قاموس"""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "alert_type": self.alert_type.value,
            "event_type": self.event_type.value,
            "title": self.title,
            "message": self.message,
            "severity": self.severity.value,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "location": {
                "lat": self.location_lat,
                "lon": self.location_lon
            } if self.location_lat and self.location_lon else None,
            "data": self.data,
            "tags": self.tags,
            "created_at": self.created_at.isoformat(),
            "sent_at": self.sent_at.isoformat() if self.sent_at else None,
            "read_at": self.read_at.isoformat() if self.read_at else None,
            "is_sent": self.is_sent,
            "is_read": self.is_read,
            "is_acknowledged": self.is_acknowledged
        }


@dataclass
class AlertSubscription:
    """
    اشتراك في التنبيهات
    
    يحدد اشتراك المستخدم في نوع معين من الأحداث
    """
    
    id: Optional[int] = None
    user_id: str = ""
    
    # Alert configuration
    alert_type: PersonalAlertType = PersonalAlertType.PERSONAL_ALERT
    event_type: AlertEventType = AlertEventType.CUSTOM_EVENT
    
    # Filters
    entity_type: Optional[str] = None
    entity_id: Optional[str] = None
    department: Optional[str] = None
    
    # Location-based (for geo-proximity alerts)
    location_lat: Optional[float] = None
    location_lon: Optional[float] = None
    radius_km: Optional[float] = None  # Radius in kilometers
    
    # Severity threshold (only notify if >= this level)
    severity_threshold: AlertSeverityLevel = AlertSeverityLevel.INFO
    
    # Notification channels
    channels: List[NotificationChannelType] = field(default_factory=lambda: [NotificationChannelType.DASHBOARD])
    
    # Schedule (quiet hours, etc.)
    quiet_hours_start: Optional[int] = None  # Hour 0-23
    quiet_hours_end: Optional[int] = None
    
    # Status
    status: SubscriptionStatus = SubscriptionStatus.ACTIVE
    
    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None
    
    # Metadata
    description: str = ""
    tags: List[str] = field(default_factory=list)
    
    def is_active(self) -> bool:
        """تحقق إذا كان الاشتراك نشط"""
        if self.status != SubscriptionStatus.ACTIVE:
            return False
        
        if self.expires_at and self.expires_at < datetime.utcnow():
            return False
        
        return True
    
    def is_quiet_hours(self) -> bool:
        """تحقق إذا كنا في ساعات الهدوء"""
        if self.quiet_hours_start is None or self.quiet_hours_end is None:
            return False
        
        current_hour = datetime.utcnow().hour
        
        # Handle wrapping (e.g., 22:00 - 06:00)
        if self.quiet_hours_start <= self.quiet_hours_end:
            return self.quiet_hours_start <= current_hour <= self.quiet_hours_end
        else:
            return current_hour >= self.quiet_hours_start or current_hour <= self.quiet_hours_end
    
    def matches_event(
        self,
        event_type: AlertEventType,
        entity_type: Optional[str] = None,
        entity_id: Optional[str] = None,
        severity: AlertSeverityLevel = AlertSeverityLevel.INFO,
        location_lat: Optional[float] = None,
        location_lon: Optional[float] = None
    ) -> bool:
        """
        تحقق إذا كان هذا الاشتراك يطابق حدث معين
        
        Args:
            event_type: نوع الحدث
            entity_type: نوع الكيان (optional)
            entity_id: معرف الكيان (optional)
            severity: مستوى الخطورة
            location_lat: خط العرض (optional)
            location_lon: خط الطول (optional)
        
        Returns:
            True إذا كان الاشتراك يطابق الحدث
        """
        if not self.is_active():
            return False
        
        # Check event type
        if self.event_type != event_type:
            return False
        
        # Check severity threshold
        severity_order = [
            AlertSeverityLevel.INFO,
            AlertSeverityLevel.LOW,
            AlertSeverityLevel.MEDIUM,
            AlertSeverityLevel.HIGH,
            AlertSeverityLevel.CRITICAL
        ]
        
        if severity_order.index(severity) < severity_order.index(self.severity_threshold):
            return False
        
        # Check entity filters
        if self.entity_type and entity_type and self.entity_type != entity_type:
            return False
        
        if self.entity_id and entity_id and self.entity_id != entity_id:
            return False
        
        # Check location proximity (if subscription has location filter)
        if self.location_lat and self.location_lon and location_lat and location_lon:
            distance = self._calculate_distance(
                self.location_lat, self.location_lon,
                location_lat, location_lon
            )
            if self.radius_km and distance > self.radius_km:
                return False
        
        # Check quiet hours
        if self.is_quiet_hours():
            # Only allow critical alerts during quiet hours
            if severity != AlertSeverityLevel.CRITICAL:
                return False
        
        return True
    
    def _calculate_distance(
        self,
        lat1: float, lon1: float,
        lat2: float, lon2: float
    ) -> float:
        """
        حساب المسافة بين نقطتين (Haversine formula)
        
        Returns:
            المسافة بالكيلومترات
        """
        from math import radians, sin, cos, sqrt, atan2
        
        R = 6371  # Earth radius in km
        
        lat1_rad = radians(lat1)
        lat2_rad = radians(lat2)
        delta_lat = radians(lat2 - lat1)
        delta_lon = radians(lon2 - lon1)
        
        a = sin(delta_lat / 2) ** 2 + cos(lat1_rad) * cos(lat2_rad) * sin(delta_lon / 2) ** 2
        c = 2 * atan2(sqrt(a), sqrt(1 - a))
        
        distance = R * c
        return distance
    
    def to_dict(self) -> Dict[str, Any]:
        """تحويل إلى قاموس"""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "alert_type": self.alert_type.value,
            "event_type": self.event_type.value,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "department": self.department,
            "location": {
                "lat": self.location_lat,
                "lon": self.location_lon,
                "radius_km": self.radius_km
            } if self.location_lat and self.location_lon else None,
            "severity_threshold": self.severity_threshold.value,
            "channels": [ch.value for ch in self.channels],
            "quiet_hours": {
                "start": self.quiet_hours_start,
                "end": self.quiet_hours_end
            } if self.quiet_hours_start is not None else None,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "description": self.description,
            "tags": self.tags
        }


class PersonalAlertEngine:
    """
    محرك التنبيهات الشخصية
    
    يدير إنشاء وإرسال التنبيهات الشخصية للمستخدمين
    """
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, 'initialized'):
            self.alerts: List[PersonalAlert] = []
            self.subscriptions: List[AlertSubscription] = []
            self.communication_gateway = None
            self.initialized = True
            logger.info("✅ Personal Alert Engine initialized")
    
    def set_communication_gateway(self, gateway):
        """ربط مع Communication Gateway"""
        self.communication_gateway = gateway
        logger.info("✅ Communication Gateway connected to Personal Alert Engine")
    
    async def create_alert(
        self,
        user_id: str,
        event_type: AlertEventType,
        title: str,
        message: str,
        severity: AlertSeverityLevel = AlertSeverityLevel.INFO,
        alert_type: PersonalAlertType = PersonalAlertType.PERSONAL_ALERT,
        entity_type: Optional[str] = None,
        entity_id: Optional[str] = None,
        location_lat: Optional[float] = None,
        location_lon: Optional[float] = None,
        data: Optional[Dict[str, Any]] = None,
        tags: Optional[List[str]] = None
    ) -> PersonalAlert:
        """
        إنشاء تنبيه شخصي جديد
        
        Args:
            user_id: معرف المستخدم
            event_type: نوع الحدث
            title: عنوان التنبيه
            message: نص التنبيه
            severity: مستوى الخطورة
            alert_type: نوع التنبيه
            entity_type: نوع الكيان (optional)
            entity_id: معرف الكيان (optional)
            location_lat: خط العرض (optional)
            location_lon: خط الطول (optional)
            data: بيانات إضافية (optional)
            tags: الوسوم (optional)
        
        Returns:
            PersonalAlert: التنبيه المُنشأ
        """
        alert = PersonalAlert(
            id=len(self.alerts) + 1,
            user_id=user_id,
            alert_type=alert_type,
            event_type=event_type,
            title=title,
            message=message,
            severity=severity,
            entity_type=entity_type,
            entity_id=entity_id,
            location_lat=location_lat,
            location_lon=location_lon,
            data=data or {},
            tags=tags or []
        )
        
        self.alerts.append(alert)
        logger.info(f"✅ Created personal alert {alert.id} for user {user_id}: {title}")
        
        return alert
    
    async def send_alert(
        self,
        alert: PersonalAlert,
        channels: Optional[List[NotificationChannelType]] = None
    ) -> bool:
        """
        إرسال تنبيه شخصي
        
        Args:
            alert: التنبيه المراد إرساله
            channels: القنوات المطلوبة (optional، يستخدم اشتراك المستخدم)
        
        Returns:
            True إذا تم الإرسال بنجاح
        """
        if alert.is_sent:
            logger.warning(f"Alert {alert.id} already sent")
            return False
        
        # Get channels from user subscriptions if not provided
        if channels is None:
            channels = self._get_user_channels(alert.user_id, alert.event_type)
        
        if not channels:
            channels = [NotificationChannelType.DASHBOARD]  # Default
        
        # Send via Communication Gateway
        if self.communication_gateway:
            try:
                notification = {
                    "title": alert.title,
                    "message": alert.message,
                    "severity": alert.severity.value,
                    "event_type": alert.event_type.value,
                    "data": alert.data,
                    "timestamp": alert.created_at.isoformat()
                }
                
                channel_names = [ch.value for ch in channels]
                
                await self.communication_gateway.send_notification(
                    user_id=alert.user_id,
                    notification=notification,
                    channels=channel_names
                )
                
                alert.is_sent = True
                alert.sent_at = datetime.utcnow()
                
                logger.info(f"✅ Sent alert {alert.id} to user {alert.user_id} via {channel_names}")
                return True
            
            except Exception as e:
                logger.error(f"❌ Failed to send alert {alert.id}: {str(e)}")
                return False
        else:
            logger.warning("Communication Gateway not connected")
            return False
    
    async def process_event(
        self,
        event_type: AlertEventType,
        title: str,
        message: str,
        severity: AlertSeverityLevel = AlertSeverityLevel.INFO,
        entity_type: Optional[str] = None,
        entity_id: Optional[str] = None,
        location_lat: Optional[float] = None,
        location_lon: Optional[float] = None,
        data: Optional[Dict[str, Any]] = None
    ) -> List[PersonalAlert]:
        """
        معالجة حدث وإرسال التنبيهات للمستخدمين المشتركين
        
        Args:
            event_type: نوع الحدث
            title: العنوان
            message: الرسالة
            severity: مستوى الخطورة
            entity_type: نوع الكيان
            entity_id: معرف الكيان
            location_lat: خط العرض
            location_lon: خط الطول
            data: بيانات إضافية
        
        Returns:
            List[PersonalAlert]: قائمة التنبيهات المُرسلة
        """
        sent_alerts = []
        
        # Find matching subscriptions
        matching_subs = [
            sub for sub in self.subscriptions
            if sub.matches_event(
                event_type=event_type,
                entity_type=entity_type,
                entity_id=entity_id,
                severity=severity,
                location_lat=location_lat,
                location_lon=location_lon
            )
        ]
        
        logger.info(f"Found {len(matching_subs)} matching subscriptions for event {event_type.value}")
        
        # Create and send alerts
        for sub in matching_subs:
            try:
                alert = await self.create_alert(
                    user_id=sub.user_id,
                    event_type=event_type,
                    title=title,
                    message=message,
                    severity=severity,
                    alert_type=sub.alert_type,
                    entity_type=entity_type,
                    entity_id=entity_id,
                    location_lat=location_lat,
                    location_lon=location_lon,
                    data=data
                )
                
                success = await self.send_alert(alert, sub.channels)
                if success:
                    sent_alerts.append(alert)
            
            except Exception as e:
                logger.error(f"❌ Failed to create/send alert for subscription {sub.id}: {str(e)}")
        
        logger.info(f"✅ Processed event {event_type.value}, sent {len(sent_alerts)} alerts")
        return sent_alerts
    
    def _get_user_channels(
        self,
        user_id: str,
        event_type: AlertEventType
    ) -> List[NotificationChannelType]:
        """الحصول على قنوات الإشعار المفضلة للمستخدم"""
        channels = set()
        
        for sub in self.subscriptions:
            if sub.user_id == user_id and sub.event_type == event_type and sub.is_active():
                channels.update(sub.channels)
        
        return list(channels) if channels else [NotificationChannelType.DASHBOARD]
    
    async def get_user_alerts(
        self,
        user_id: str,
        unread_only: bool = False,
        limit: int = 50
    ) -> List[PersonalAlert]:
        """
        الحصول على تنبيهات المستخدم
        
        Args:
            user_id: معرف المستخدم
            unread_only: فقط التنبيهات غير المقروءة
            limit: الحد الأقصى للتنبيهات
        
        Returns:
            List[PersonalAlert]: قائمة التنبيهات
        """
        user_alerts = [
            alert for alert in self.alerts
            if alert.user_id == user_id
        ]
        
        if unread_only:
            user_alerts = [alert for alert in user_alerts if not alert.is_read]
        
        # Sort by created_at descending
        user_alerts.sort(key=lambda a: a.created_at, reverse=True)
        
        return user_alerts[:limit]
    
    async def mark_as_read(self, alert_id: int, user_id: str) -> bool:
        """وضع علامة مقروء على التنبيه"""
        for alert in self.alerts:
            if alert.id == alert_id and alert.user_id == user_id:
                alert.is_read = True
                alert.read_at = datetime.utcnow()
                logger.info(f"✅ Marked alert {alert_id} as read")
                return True
        
        return False
    
    async def acknowledge_alert(self, alert_id: int, user_id: str) -> bool:
        """تأكيد التنبيه"""
        for alert in self.alerts:
            if alert.id == alert_id and alert.user_id == user_id:
                alert.is_acknowledged = True
                alert.is_read = True
                alert.read_at = datetime.utcnow()
                logger.info(f"✅ Acknowledged alert {alert_id}")
                return True
        
        return False
    
    async def get_alert_stats(self, user_id: str) -> Dict[str, Any]:
        """إحصائيات التنبيهات للمستخدم"""
        user_alerts = [alert for alert in self.alerts if alert.user_id == user_id]
        
        return {
            "total": len(user_alerts),
            "unread": len([a for a in user_alerts if not a.is_read]),
            "by_severity": {
                severity.value: len([
                    a for a in user_alerts if a.severity == severity
                ])
                for severity in AlertSeverityLevel
            },
            "by_type": {
                event_type.value: len([
                    a for a in user_alerts if a.event_type == event_type
                ])
                for event_type in AlertEventType
            }
        }


# Singleton instance
_personal_alert_engine = None


def get_personal_alert_engine() -> PersonalAlertEngine:
    """الحصول على instance وحيد من PersonalAlertEngine"""
    global _personal_alert_engine
    if _personal_alert_engine is None:
        _personal_alert_engine = PersonalAlertEngine()
    return _personal_alert_engine
