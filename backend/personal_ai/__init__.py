"""
Personal AI Intelligence Layer - طبقة الذكاء الشخصي

يوفر تنبيهات شخصية، اشتراكات مخصصة، وتفضيلات ذكية لكل مستخدم.

Phase: 6 - Personal AI Intelligence Layer
Author: Digital Employees Team
Date: March 2026
"""

from .personal_alerts import (
    PersonalAlert,
    AlertSubscription,
    AlertEventType,
    PersonalAlertType,
    AlertSeverityLevel,
    NotificationChannelType,
    SubscriptionStatus,
    PersonalAlertEngine,
    get_personal_alert_engine
)

from .subscription_manager import (
    SubscriptionManager,
    get_subscription_manager
)

from .user_preferences_engine import (
    UserPreferences,
    UserBehaviorPattern,
    PreferenceCategory,
    NotificationFrequency,
    DashboardLayout,
    UserPreferencesEngine,
    get_preferences_engine
)

from .alert_subscription_router import router

__all__ = [
    # Personal Alerts
    "PersonalAlert",
    "AlertSubscription",
    "AlertEventType",
    "PersonalAlertType",
    "AlertSeverityLevel",
    "NotificationChannelType",
    "SubscriptionStatus",
    "PersonalAlertEngine",
    "get_personal_alert_engine",
    
    # Subscription Manager
    "SubscriptionManager",
    "get_subscription_manager",
    
    # User Preferences
    "UserPreferences",
    "UserBehaviorPattern",
    "PreferenceCategory",
    "NotificationFrequency",
    "DashboardLayout",
    "UserPreferencesEngine",
    "get_preferences_engine",
    
    # Router
    "router"
]

__version__ = "1.0.0"
