"""
Alert Engine - محرك التنبيهات
==============================

Coordinates the alert generation workflow:
    Event → Rules Evaluation → Storage → Notification

Workflow:
    1. Receive event from EventListener
    2. Evaluate against AlertRules
    3. Store triggered alerts
    4. Forward to NotificationRouter
"""

import logging
import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime

from .event_listener import SystemEvent, EventType, get_event_listener
from .alert_rules import get_rules_engine, AlertType, AlertSeverity

logger = logging.getLogger(__name__)


class GeneratedAlert:
    """تنبيه تم توليده"""
    
    def __init__(
        self,
        alert_id: str,
        alert_type: AlertType,
        severity: AlertSeverity,
        message: str,
        event: SystemEvent,
        actions: List[str],
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.alert_id = alert_id
        self.alert_type = alert_type
        self.severity = severity
        self.message = message
        self.event = event
        self.actions = actions
        self.metadata = metadata or {}
        self.created_at = datetime.now()
        self.status = "new"  # new, acknowledged, resolved, dismissed
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "alert_id": self.alert_id,
            "alert_type": self.alert_type.value,
            "severity": self.severity.value,
            "message": self.message,
            "event_id": self.event.event_id,
            "event_type": self.event.event_type.value,
            "event_source": self.event.source,
            "event_data": self.event.data,
            "actions": self.actions,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "status": self.status
        }


class AlertEngine:
    """
    محرك التنبيهات الرئيسي
    
    Main coordinator for the alert generation system.
    """
    
    def __init__(self):
        self.rules_engine = get_rules_engine()
        self.event_listener = get_event_listener()
        self.alert_store: List[GeneratedAlert] = []
        self.alert_history: Dict[str, GeneratedAlert] = {}
        self.deduplication_window = 300  # 5 minutes
        logger.info("🚨 Alert Engine initialized")
    
    async def start(self):
        """بدء محرك التنبيهات"""
        logger.info("▶️ Starting Alert Engine...")
        
        # Register event handlers
        self._register_event_handlers()
        
        # Start event listener
        await self.event_listener.start()
        
        logger.info("✅ Alert Engine started successfully")
    
    async def stop(self):
        """إيقاف محرك التنبيهات"""
        await self.event_listener.stop()
        logger.info("⏹️ Alert Engine stopped")
    
    def _register_event_handlers(self):
        """تسجيل معالجات الأحداث"""
        # Asset health changes
        self.event_listener.register_handler(
            EventType.ASSET_HEALTH_CHANGE,
            self.handle_asset_health_event
        )
        
        # Maintenance events
        self.event_listener.register_handler(
            EventType.MAINTENANCE_DUE,
            self.handle_maintenance_event
        )
        
        # Project events
        self.event_listener.register_handler(
            EventType.PROJECT_DELAY,
            self.handle_project_event
        )
        self.event_listener.register_handler(
            EventType.PROJECT_MILESTONE,
            self.handle_project_event
        )
        
        # Risk events
        self.event_listener.register_handler(
            EventType.RISK_DETECTED,
            self.handle_risk_event
        )
        self.event_listener.register_handler(
            EventType.RISK_ESCALATED,
            self.handle_risk_event
        )
        
        # Spatial events
        self.event_listener.register_handler(
            EventType.SPATIAL_ANOMALY,
            self.handle_spatial_event
        )
        
        # Budget events
        self.event_listener.register_handler(
            EventType.BUDGET_CHANGE,
            self.handle_budget_event
        )
        
        logger.info("✅ Registered handlers for 8 event types")
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # EVENT HANDLERS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def handle_asset_health_event(self, event: SystemEvent):
        """معالجة حدث صحة أصل"""
        logger.info(f"🏥 Processing asset health event: {event.data.get('asset_name')}")
        await self.process_event(event)
    
    async def handle_maintenance_event(self, event: SystemEvent):
        """معالجة حدث صيانة"""
        logger.info(f"🔧 Processing maintenance event: {event.data.get('asset_name')}")
        await self.process_event(event)
    
    async def handle_project_event(self, event: SystemEvent):
        """معالجة حدث مشروع"""
        logger.info(f"📋 Processing project event: {event.data.get('project_name')}")
        await self.process_event(event)
    
    async def handle_risk_event(self, event: SystemEvent):
        """معالجة حدث مخاطرة"""
        logger.info(f"⚠️ Processing risk event: {event.data.get('risk_type')}")
        await self.process_event(event)
    
    async def handle_spatial_event(self, event: SystemEvent):
        """معالجة حدث مكاني"""
        logger.info(f"🗺️ Processing spatial event: {event.data.get('anomaly_type')}")
        await self.process_event(event)
    
    async def handle_budget_event(self, event: SystemEvent):
        """معالجة حدث ميزانية"""
        logger.info(f"💰 Processing budget event")
        await self.process_event(event)
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # CORE PROCESSING
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def process_event(self, event: SystemEvent):
        """
        معالجة حدث وتوليد التنبيهات
        
        Workflow:
            1. Evaluate rules
            2. Check deduplication
            3. Store alerts
            4. Forward to notification router
        """
        try:
            # Evaluate all rules against this event
            triggered_alerts = self.rules_engine.evaluate_all(event.data)
            
            if not triggered_alerts:
                logger.debug(f"No alerts triggered for event {event.event_id}")
                return
            
            logger.info(f"🔔 {len(triggered_alerts)} alerts triggered")
            
            # Generate alert objects
            for alert_data in triggered_alerts:
                await self._generate_alert(event, alert_data)
        
        except Exception as e:
            logger.error(f"❌ Error processing event {event.event_id}: {e}")
    
    async def _generate_alert(self, event: SystemEvent, alert_data: Dict[str, Any]):
        """توليد كائن تنبيه"""
        # Check deduplication
        if self._is_duplicate(event, alert_data):
            logger.debug(f"Skipping duplicate alert: {alert_data['alert_type']}")
            return
        
        # Create alert object
        alert = GeneratedAlert(
            alert_id=self._generate_alert_id(),
            alert_type=AlertType(alert_data["alert_type"]),
            severity=AlertSeverity(alert_data["severity"]),
            message=alert_data["message"],
            event=event,
            actions=alert_data.get("recommendations", alert_data.get("actions", [])),
            metadata=alert_data.get("metadata", {})
        )
        
        # Store alert
        self.alert_store.append(alert)
        self.alert_history[alert.alert_id] = alert
        
        logger.info(f"✅ Alert generated: [{alert.severity.value}] {alert.message[:50]}...")
        
        # Forward to notification router (will be implemented)
        await self._forward_to_notification_router(alert)
        
        # Store in database (will be implemented)
        await self._store_in_database(alert)
    
    def _is_duplicate(self, event: SystemEvent, alert_data: Dict[str, Any]) -> bool:
        """
        فحص التكرار
        
        Prevents duplicate alerts for same issue within time window.
        """
        current_time = datetime.now()
        alert_type = alert_data["alert_type"]
        
        # Build deduplication key from event data
        dedup_key = self._build_dedup_key(event, alert_type)
        
        # Check recent alerts for duplicates
        for existing_alert in reversed(self.alert_store[-100:]):  # Last 100 alerts
            if existing_alert.alert_type.value != alert_type:
                continue
            
            # Check time window
            time_diff = (current_time - existing_alert.created_at).total_seconds()
            if time_diff > self.deduplication_window:
                continue
            
            # Check if same issue
            existing_dedup_key = self._build_dedup_key(existing_alert.event, alert_type)
            if dedup_key == existing_dedup_key:
                return True
        
        return False
    
    def _build_dedup_key(self, event: SystemEvent, alert_type: str) -> str:
        """بناء مفتاح deduplication"""
        data = event.data
        
        # Different keys for different alert types
        if "asset" in alert_type:
            return f"{alert_type}:{data.get('asset_id')}:{data.get('asset_name')}"
        elif "maintenance" in alert_type:
            return f"{alert_type}:{data.get('asset_id')}:{data.get('maintenance_type')}"
        elif "project" in alert_type:
            return f"{alert_type}:{data.get('project_id')}:{data.get('project_name')}"
        elif "risk" in alert_type:
            return f"{alert_type}:{data.get('risk_id')}:{data.get('location')}"
        elif "spatial" in alert_type:
            return f"{alert_type}:{data.get('location')}"
        else:
            return f"{alert_type}:{event.event_id}"
    
    async def _forward_to_notification_router(self, alert: GeneratedAlert):
        """إرسال التنبيه لموجه الإشعارات"""
        # Will be implemented when NotificationRouter is ready
        logger.debug(f"📬 Would forward alert {alert.alert_id} to notification router")
    
    async def _store_in_database(self, alert: GeneratedAlert):
        """حفظ التنبيه في قاعدة البيانات"""
        # Will be implemented when database table is ready
        logger.debug(f"💾 Would store alert {alert.alert_id} in database")
    
    def _generate_alert_id(self) -> str:
        """توليد معرف تنبيه"""
        import uuid
        return f"alert_{uuid.uuid4().hex[:16]}"
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # QUERY METHODS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def get_active_alerts(self) -> List[GeneratedAlert]:
        """الحصول على التنبيهات النشطة"""
        return [a for a in self.alert_store if a.status == "new"]
    
    def get_alerts_by_severity(self, severity: AlertSeverity) -> List[GeneratedAlert]:
        """الحصول على تنبيهات حسب الخطورة"""
        return [a for a in self.alert_store if a.severity == severity]
    
    def get_alerts_by_type(self, alert_type: AlertType) -> List[GeneratedAlert]:
        """الحصول على تنبيهات حسب النوع"""
        return [a for a in self.alert_store if a.alert_type == alert_type]
    
    def acknowledge_alert(self, alert_id: str):
        """تأكيد استلام تنبيه"""
        alert = self.alert_history.get(alert_id)
        if alert:
            alert.status = "acknowledged"
            logger.info(f"✅ Alert {alert_id} acknowledged")
    
    def resolve_alert(self, alert_id: str):
        """حل تنبيه"""
        alert = self.alert_history.get(alert_id)
        if alert:
            alert.status = "resolved"
            logger.info(f"✅ Alert {alert_id} resolved")


# Singleton
_alert_engine = None

def get_alert_engine() -> AlertEngine:
    """الحصول على نسخة واحدة من محرك التنبيهات"""
    global _alert_engine
    if _alert_engine is None:
        _alert_engine = AlertEngine()
    return _alert_engine
