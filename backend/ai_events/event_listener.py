"""
Event Listener - مستمع الأحداث
================================

Listens to system events and triggers alert evaluation.

Event Sources:
    - Database triggers
    - API calls
    - Background jobs
    - External integrations

Event Types:
    - asset_health_change
    - maintenance_due
    - project_delay
    - risk_detection
    - spatial_anomaly
"""

import logging
import asyncio
from typing import Dict, Any, Callable, List, Optional
from enum import Enum
from dataclasses import dataclass
from datetime import datetime

logger = logging.getLogger(__name__)


class EventType(Enum):
    """أنواع الأحداث"""
    ASSET_HEALTH_CHANGE = "asset_health_change"
    ASSET_CREATED = "asset_created"
    ASSET_UPDATED = "asset_updated"
    
    MAINTENANCE_DUE = "maintenance_due"
    MAINTENANCE_COMPLETED = "maintenance_completed"
    MAINTENANCE_FAILED = "maintenance_failed"
    
    PROJECT_CREATED = "project_created"
    PROJECT_UPDATED = "project_updated"
    PROJECT_DELAY = "project_delay"
    PROJECT_MILESTONE = "project_milestone"
    
    RISK_DETECTED = "risk_detected"
    RISK_ESCALATED = "risk_escalated"
    
    SPATIAL_ANOMALY = "spatial_anomaly"
    SPATIAL_CHANGE = "spatial_change"
    
    SYSTEM_HEALTH = "system_health"
    BUDGET_CHANGE = "budget_change"


@dataclass
class SystemEvent:
    """حدث في النظام"""
    event_id: str
    event_type: EventType
    source: str  # Module/service that generated the event
    data: Dict[str, Any]
    timestamp: datetime
    tenant_id: Optional[str] = None
    user_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "event_type": self.event_type.value,
            "source": self.source,
            "data": self.data,
            "timestamp": self.timestamp.isoformat(),
            "tenant_id": self.tenant_id,
            "user_id": self.user_id
        }


class EventListener:
    """
    مستمع الأحداث
    
    Listens to system events and forwards them to registered handlers.
    """
    
    def __init__(self):
        self.handlers: Dict[EventType, List[Callable]] = {}
        self.event_queue: asyncio.Queue = asyncio.Queue()
        self.is_running = False
        logger.info("👂 Event Listener initialized")
    
    def register_handler(self, event_type: EventType, handler: Callable):
        """
        تسجيل معالج لنوع حدث
        
        Args:
            event_type: نوع الحدث
            handler: async function to call when event occurs
        """
        if event_type not in self.handlers:
            self.handlers[event_type] = []
        
        self.handlers[event_type].append(handler)
        logger.debug(f"✅ Registered handler for {event_type.value}")
    
    async def emit(self, event: SystemEvent):
        """
        إصدار حدث جديد
        
        Args:
            event: الحدث المراد إصداره
        """
        logger.info(f"📤 Event emitted: {event.event_type.value} from {event.source}")
        await self.event_queue.put(event)
    
    async def emit_dict(self, event_type: EventType, data: Dict[str, Any], source: str, **kwargs):
        """
        إصدار حدث من dictionary
        
        Convenience method for quick event emission.
        """
        event = SystemEvent(
            event_id=self._generate_event_id(),
            event_type=event_type,
            source=source,
            data=data,
            timestamp=datetime.now(),
            tenant_id=kwargs.get("tenant_id"),
            user_id=kwargs.get("user_id")
        )
        await self.emit(event)
    
    async def start(self):
        """بدء الاستماع للأحداث"""
        if self.is_running:
            logger.warning("⚠️ Event Listener already running")
            return
        
        self.is_running = True
        logger.info("▶️ Event Listener started")
        
        # Start event processing loop
        asyncio.create_task(self._process_events())
    
    async def stop(self):
        """إيقاف الاستماع"""
        self.is_running = False
        logger.info("⏹️ Event Listener stopped")
    
    async def _process_events(self):
        """حلقة معالجة الأحداث"""
        while self.is_running:
            try:
                # Wait for event with timeout
                event = await asyncio.wait_for(self.event_queue.get(), timeout=1.0)
                
                # Process event
                await self._dispatch_event(event)
                
            except asyncio.TimeoutError:
                # No events in queue, continue
                continue
            except Exception as e:
                logger.error(f"❌ Error processing event: {e}")
    
    async def _dispatch_event(self, event: SystemEvent):
        """توزيع الحدث على المعالجات المسجلة"""
        handlers = self.handlers.get(event.event_type, [])
        
        if not handlers:
            logger.debug(f"No handlers for event type: {event.event_type.value}")
            return
        
        logger.info(f"🔄 Dispatching {event.event_type.value} to {len(handlers)} handlers")
        
        # Call all handlers
        for handler in handlers:
            try:
                await handler(event)
            except Exception as e:
                logger.error(f"❌ Handler error for {event.event_type.value}: {e}")
    
    def _generate_event_id(self) -> str:
        """توليد معرف فريد للحدث"""
        import uuid
        return f"evt_{uuid.uuid4().hex[:16]}"
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # CONVENIENCE METHODS FOR COMMON EVENTS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def emit_asset_health_change(
        self,
        asset_id: str,
        asset_name: str,
        health_score: float,
        previous_score: Optional[float] = None,
        location: Optional[str] = None,
        **kwargs
    ):
        """إصدار حدث تغيير صحة الأصل"""
        await self.emit_dict(
            event_type=EventType.ASSET_HEALTH_CHANGE,
            data={
                "asset_id": asset_id,
                "asset_name": asset_name,
                "health_score": health_score,
                "previous_score": previous_score,
                "location": location
            },
            source="asset_monitoring",
            **kwargs
        )
    
    async def emit_maintenance_due(
        self,
        asset_id: str,
        asset_name: str,
        maintenance_type: str,
        due_date: datetime,
        **kwargs
    ):
        """إصدار حدث استحقاق صيانة"""
        await self.emit_dict(
            event_type=EventType.MAINTENANCE_DUE,
            data={
                "asset_id": asset_id,
                "asset_name": asset_name,
                "maintenance_type": maintenance_type,
                "maintenance_due_date": due_date.isoformat(),
                "days_until_due": (due_date - datetime.now()).days
            },
            source="maintenance_scheduler",
            **kwargs
        )
    
    async def emit_project_delay(
        self,
        project_id: str,
        project_name: str,
        delay_days: int,
        reason: Optional[str] = None,
        **kwargs
    ):
        """إصدار حدث تأخير مشروع"""
        await self.emit_dict(
            event_type=EventType.PROJECT_DELAY,
            data={
                "project_id": project_id,
                "project_name": project_name,
                "delay_days": delay_days,
                "reason": reason
            },
            source="project_management",
            **kwargs
        )
    
    async def emit_risk_detected(
        self,
        risk_id: str,
        risk_type: str,
        risk_level: str,
        location: str,
        description: str,
        **kwargs
    ):
        """إصدار حدث اكتشاف مخاطرة"""
        await self.emit_dict(
            event_type=EventType.RISK_DETECTED,
            data={
                "risk_id": risk_id,
                "risk_type": risk_type,
                "risk_level": risk_level,
                "location": location,
                "description": description
            },
            source="risk_assessment",
            **kwargs
        )
    
    async def emit_spatial_anomaly(
        self,
        anomaly_type: str,
        location: Dict[str, Any],
        severity: str,
        description: str,
        **kwargs
    ):
        """إصدار حدث anomaly مكاني"""
        await self.emit_dict(
            event_type=EventType.SPATIAL_ANOMALY,
            data={
                "anomaly_type": anomaly_type,
                "location": location,
                "severity": severity,
                "description": description
            },
            source="gis_monitoring",
            **kwargs
        )


# Singleton
_event_listener = None

def get_event_listener() -> EventListener:
    """الحصول على نسخة واحدة من مستمع الأحداث"""
    global _event_listener
    if _event_listener is None:
        _event_listener = EventListener()
    return _event_listener
