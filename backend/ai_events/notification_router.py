"""
Notification Router - موجه الإشعارات
=====================================

Routes alerts to appropriate users via multiple channels.

Channels:
    - Database (always stored)
    - Email (future)
    - Mobile Push (future)
    - Dashboard (WebSocket - future)

Routing Logic:
    - Asset Health → Maintenance Manager
    - Maintenance → Maintenance Team
    - Projects → Project Manager
    - Risk → Executive + Related Manager
    - Budget → Finance + Executive
"""

import logging
from typing import Dict, Any, List, Optional
from enum import Enum
from dataclasses import dataclass

logger = logging.getLogger(__name__)


class NotificationChannel(Enum):
    """قنوات الإشعارات"""
    DATABASE = "database"  # Always used
    EMAIL = "email"
    PUSH = "push"
    DASHBOARD = "dashboard"  # Real-time WebSocket
    SMS = "sms"


class UserRole(Enum):
    """أدوار المستخدمين"""
    MAINTENANCE_MANAGER = "maintenance_manager"
    MAINTENANCE_OPERATOR = "maintenance_operator"
    PROJECT_MANAGER = "project_manager"
    EXECUTIVE = "executive"
    FINANCE_MANAGER = "finance_manager"
    GIS_ANALYST = "gis_analyst"
    SYSTEM_ADMIN = "system_admin"


@dataclass
class NotificationTarget:
    """هدف الإشعار"""
    role: UserRole
    user_ids: List[str]
    channels: List[NotificationChannel]
    priority: int  # 1=highest, 5=lowest


class NotificationRouter:
    """
    موجه الإشعارات
    
    Routes alerts to appropriate users based on:
        - Alert type
        - Alert severity
        - User roles
        - User preferences
    """
    
    def __init__(self):
        self.routing_rules = self._initialize_routing_rules()
        self.notification_queue: List[Dict[str, Any]] = []
        logger.info("📮 Notification Router initialized")
    
    def _initialize_routing_rules(self) -> Dict[str, List[UserRole]]:
        """تهيئة قواعد التوجيه"""
        return {
            # Asset-related alerts
            "asset_health": [
                UserRole.MAINTENANCE_MANAGER,
                UserRole.MAINTENANCE_OPERATOR
            ],
            
            # Maintenance alerts
            "maintenance_due": [
                UserRole.MAINTENANCE_MANAGER,
                UserRole.MAINTENANCE_OPERATOR
            ],
            "maintenance_overdue": [
                UserRole.MAINTENANCE_MANAGER,
                UserRole.EXECUTIVE  # Escalate to executive
            ],
            
            # Project alerts
            "project_delay": [
                UserRole.PROJECT_MANAGER,
                UserRole.EXECUTIVE
            ],
            "project_milestone": [
                UserRole.PROJECT_MANAGER
            ],
            
            # Risk alerts
            "risk_detected": [
                UserRole.EXECUTIVE,
                UserRole.PROJECT_MANAGER,
                UserRole.MAINTENANCE_MANAGER
            ],
            
            # Spatial alerts
            "spatial_anomaly": [
                UserRole.GIS_ANALYST,
                UserRole.MAINTENANCE_MANAGER
            ],
            
            # Budget alerts
            "budget_exceeded": [
                UserRole.FINANCE_MANAGER,
                UserRole.EXECUTIVE,
                UserRole.PROJECT_MANAGER
            ],
            
            # System alerts
            "system_health": [
                UserRole.SYSTEM_ADMIN
            ]
        }
    
    async def route_alert(
        self,
        alert: Dict[str, Any],
        enrichment: Optional[Dict[str, Any]] = None
    ):
        """
        توجيه التنبيه للمستخدمين المناسبين
        
        Args:
            alert: بيانات التنبيه
            enrichment: بيانات التحليل الذكي (اختياري)
        """
        alert_type = alert.get("alert_type", "")
        severity = alert.get("severity", "").upper()
        
        logger.info(f"📬 Routing alert: {alert_type} [{severity}]")
        
        # Determine target roles
        target_roles = self._determine_target_roles(alert_type, severity)
        
        # Determine channels based on severity
        channels = self._determine_channels(severity)
        
        # Create notification targets
        targets = self._create_notification_targets(target_roles, channels, severity)
        
        # Send notifications
        await self._send_notifications(alert, targets, enrichment)
        
        logger.info(f"✅ Alert routed to {len(targets)} role groups")
    
    def _determine_target_roles(
        self,
        alert_type: str,
        severity: str
    ) -> List[UserRole]:
        """تحديد الأدوار المستهدفة"""
        # Get base roles for this alert type
        roles = []
        
        for rule_type, rule_roles in self.routing_rules.items():
            if rule_type in alert_type:
                roles.extend(rule_roles)
        
        # Add escalation for critical alerts
        if severity == "CRITICAL":
            if UserRole.EXECUTIVE not in roles:
                roles.append(UserRole.EXECUTIVE)
        
        # Remove duplicates
        return list(set(roles))
    
    def _determine_channels(self, severity: str) -> List[NotificationChannel]:
        """تحديد قنوات الإشعار بناء على الخطورة"""
        channels = [NotificationChannel.DATABASE]  # Always store in DB
        
        if severity == "CRITICAL":
            # Critical alerts: All channels
            channels.extend([
                NotificationChannel.EMAIL,
                NotificationChannel.PUSH,
                NotificationChannel.DASHBOARD
            ])
        
        elif severity == "HIGH":
            # High alerts: Email + Dashboard
            channels.extend([
                NotificationChannel.EMAIL,
                NotificationChannel.DASHBOARD
            ])
        
        elif severity == "MEDIUM":
            # Medium alerts: Dashboard only
            channels.append(NotificationChannel.DASHBOARD)
        
        else:
            # Low alerts: Database only (already added)
            pass
        
        return channels
    
    def _create_notification_targets(
        self,
        roles: List[UserRole],
        channels: List[NotificationChannel],
        severity: str
    ) -> List[NotificationTarget]:
        """إنشاء أهداف الإشعار"""
        targets = []
        
        # Priority based on severity
        priority_map = {
            "CRITICAL": 1,
            "HIGH": 2,
            "MEDIUM": 3,
            "LOW": 4
        }
        priority = priority_map.get(severity, 3)
        
        for role in roles:
            # Get users with this role (placeholder - would query database)
            user_ids = self._get_users_by_role(role)
            
            # Filter channels by user preferences (placeholder)
            user_channels = self._filter_channels_by_preferences(user_ids, channels)
            
            targets.append(NotificationTarget(
                role=role,
                user_ids=user_ids,
                channels=user_channels,
                priority=priority
            ))
        
        return targets
    
    async def _send_notifications(
        self,
        alert: Dict[str, Any],
        targets: List[NotificationTarget],
        enrichment: Optional[Dict[str, Any]]
    ):
        """إرسال الإشعارات"""
        for target in targets:
            logger.info(f"📤 Sending to {target.role.value}: {len(target.user_ids)} users")
            
            for channel in target.channels:
                await self._send_via_channel(
                    channel=channel,
                    alert=alert,
                    target=target,
                    enrichment=enrichment
                )
    
    async def _send_via_channel(
        self,
        channel: NotificationChannel,
        alert: Dict[str, Any],
        target: NotificationTarget,
        enrichment: Optional[Dict[str, Any]]
    ):
        """إرسال عبر قناة محددة"""
        if channel == NotificationChannel.DATABASE:
            await self._store_in_database(alert, target, enrichment)
        
        elif channel == NotificationChannel.EMAIL:
            await self._send_email(alert, target, enrichment)
        
        elif channel == NotificationChannel.PUSH:
            await self._send_push(alert, target)
        
        elif channel == NotificationChannel.DASHBOARD:
            await self._send_to_dashboard(alert, target)
        
        elif channel == NotificationChannel.SMS:
            await self._send_sms(alert, target)
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # NEW - Phase 5: Communication Gateway Integration
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        elif channel == NotificationChannel.TELEGRAM:
            await self._send_telegram(alert, target)
        
        elif channel == NotificationChannel.WHATSAPP:
            await self._send_whatsapp(alert, target)
        
        elif channel == NotificationChannel.VOICE:
            await self._send_voice(alert, target)
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # CHANNEL IMPLEMENTATIONS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def _store_in_database(
        self,
        alert: Dict[str, Any],
        target: NotificationTarget,
        enrichment: Optional[Dict[str, Any]]
    ):
        """تخزين في قاعدة البيانات"""
        # Will be implemented when database table is ready
        logger.debug(f"💾 Stored alert {alert['alert_id']} for {target.role.value}")
        
        # Add to queue for now
        self.notification_queue.append({
            "alert_id": alert["alert_id"],
            "target_role": target.role.value,
            "user_ids": target.user_ids,
            "channel": "database",
            "status": "pending"
        })
    
    async def _send_email(
        self,
        alert: Dict[str, Any],
        target: NotificationTarget,
        enrichment: Optional[Dict[str, Any]]
    ):
        """إرسال بريد إلكتروني"""
        logger.debug(f"📧 Would send email for alert {alert['alert_id']}")
        
        # Future implementation:
        # - Build email template
        # - Include alert details + enrichment
        # - Send to user_ids
        # - Track delivery status
        
        self.notification_queue.append({
            "alert_id": alert["alert_id"],
            "target_role": target.role.value,
            "user_ids": target.user_ids,
            "channel": "email",
            "status": "pending"
        })
    
    async def _send_push(
        self,
        alert: Dict[str, Any],
        target: NotificationTarget
    ):
        """إرسال إشعار push"""
        logger.debug(f"📱 Would send push notification for alert {alert['alert_id']}")
        
        # Future implementation:
        # - Use Firebase Cloud Messaging or similar
        # - Send to registered device tokens
        # - Handle delivery failures
        
        self.notification_queue.append({
            "alert_id": alert["alert_id"],
            "target_role": target.role.value,
            "user_ids": target.user_ids,
            "channel": "push",
            "status": "pending"
        })
    
    async def _send_to_dashboard(
        self,
        alert: Dict[str, Any],
        target: NotificationTarget
    ):
        """إرسال للوحة التحكم (WebSocket)"""
        logger.debug(f"🖥️ Would send to dashboard for alert {alert['alert_id']}")
        
        # Future implementation:
        # - Use WebSocket connection manager
        # - Broadcast to active user sessions
        # - Update dashboard notifications badge
        
        self.notification_queue.append({
            "alert_id": alert["alert_id"],
            "target_role": target.role.value,
            "user_ids": target.user_ids,
            "channel": "dashboard",
            "status": "pending"
        })
    
    async def _send_sms(
        self,
        alert: Dict[str, Any],
        target: NotificationTarget
    ):
        """إرسال رسالة SMS"""
        logger.debug(f"💬 Would send SMS for alert {alert['alert_id']}")
        
        # Future implementation:
        # - Use Twilio or similar service
        # - Only for critical alerts
        # - Respect user preferences
        
        self.notification_queue.append({
            "alert_id": alert["alert_id"],
            "target_role": target.role.value,
            "user_ids": target.user_ids,
            "channel": "sms",
            "status": "pending"
        })
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # HELPER METHODS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def _get_users_by_role(self, role: UserRole) -> List[str]:
        """الحصول على المستخدمين حسب الدور"""
        # Placeholder - would query database
        # For now, return placeholder user IDs
        role_users = {
            UserRole.MAINTENANCE_MANAGER: ["user_maint_mgr_1"],
            UserRole.MAINTENANCE_OPERATOR: ["user_maint_op_1", "user_maint_op_2"],
            UserRole.PROJECT_MANAGER: ["user_proj_mgr_1"],
            UserRole.EXECUTIVE: ["user_exec_1"],
            UserRole.FINANCE_MANAGER: ["user_finance_1"],
            UserRole.GIS_ANALYST: ["user_gis_1"],
            UserRole.SYSTEM_ADMIN: ["user_admin_1"]
        }
        return role_users.get(role, [])
    
    def _filter_channels_by_preferences(
        self,
        user_ids: List[str],
        channels: List[NotificationChannel]
    ) -> List[NotificationChannel]:
        """تصفية القنوات حسب تفضيلات المستخدم"""
        # Placeholder - would query user preferences
        # For now, return all channels
        return channels
    
    def get_pending_notifications(self) -> List[Dict[str, Any]]:
        """الحصول على الإشعارات المعلقة"""
        return [n for n in self.notification_queue if n["status"] == "pending"]
    
    def mark_notification_sent(self, alert_id: str, channel: str):
        """وضع علامة "تم الإرسال" على إشعار"""
        for notification in self.notification_queue:
            if (notification["alert_id"] == alert_id and 
                notification["channel"] == channel):
                notification["status"] = "sent"
                logger.debug(f"✅ Marked {channel} notification as sent for {alert_id}")


# Singleton
_notification_router = None

def get_notification_router() -> NotificationRouter:
    """الحصول على نسخة واحدة من موجه الإشعارات"""
    global _notification_router
    if _notification_router is None:
        _notification_router = NotificationRouter()
    return _notification_router
