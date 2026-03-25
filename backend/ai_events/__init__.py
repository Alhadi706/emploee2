"""
AI Events Module - وحدة الأحداث الذكية
========================================

Autonomous alert generation and intelligent notification system.

Components:
    - EventListener: Monitors system events
    - AlertRules: Defines alert conditions
    - AlertEngine: Coordinates alert workflow
    - AIEventEngine: Provides AI-powered analysis
    - NotificationRouter: Routes alerts to users

Usage:
    from backend.ai_events import get_alert_engine
    
    engine = get_alert_engine()
    await engine.start()
"""

from .event_listener import (
    get_event_listener,
    EventListener,
    EventType,
    SystemEvent
)

from .alert_rules import (
    get_rules_engine,
    AlertRulesEngine,
    AlertType,
    AlertSeverity,
    AlertRule
)

from .alert_engine import (
    get_alert_engine,
    AlertEngine,
    GeneratedAlert
)

from .ai_event_engine import (
    get_ai_event_engine,
    AIEventEngine,
    AlertEnrichment
)

from .notification_router import (
    get_notification_router,
    NotificationRouter,
    NotificationChannel,
    UserRole,
    NotificationTarget
)


__all__ = [
    # Event Listener
    "get_event_listener",
    "EventListener",
    "EventType",
    "SystemEvent",
    
    # Alert Rules
    "get_rules_engine",
    "AlertRulesEngine",
    "AlertType",
    "AlertSeverity",
    "AlertRule",
    
    # Alert Engine
    "get_alert_engine",
    "AlertEngine",
    "GeneratedAlert",
    
    # AI Event Engine
    "get_ai_event_engine",
    "AIEventEngine",
    "AlertEnrichment",
    
    # Notification Router
    "get_notification_router",
    "NotificationRouter",
    "NotificationChannel",
    "UserRole",
    "NotificationTarget",
]


__version__ = "1.0.0"
__author__ = "Digital Employees Team"
