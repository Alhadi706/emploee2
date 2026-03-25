"""
User Preferences Engine - محرك التفضيلات الشخصية

يدير تفضيلات المستخدمين الشخصية ويوفر ذكاء مخصص لكل مستخدم.
يتعلم من سلوك المستخدم ويحسن التجربة تلقائياً.

Author: Digital Employees Team
Phase: 6 - Personal AI Intelligence Layer
Date: March 2026
"""

from enum import Enum
from typing import Dict, List, Optional, Any, Set
from datetime import datetime, timedelta
from dataclasses import dataclass, field
import logging
import json

from .personal_alerts import NotificationChannelType, AlertSeverityLevel

logger = logging.getLogger(__name__)


class PreferenceCategory(Enum):
    """فئات التفضيلات"""
    
    NOTIFICATIONS = "notifications"
    ALERTS = "alerts"
    LANGUAGE = "language"
    TIMEZONE = "timezone"
    CHANNELS = "channels"
    DASHBOARD = "dashboard"
    REPORTS = "reports"
    AI_BEHAVIOR = "ai_behavior"


class NotificationFrequency(Enum):
    """تكرار الإشعارات"""
    
    INSTANT = "instant"  # فوري
    HOURLY = "hourly"  # كل ساعة
    DAILY = "daily"  # يومي
    WEEKLY = "weekly"  # أسبوعي
    CUSTOM = "custom"  # مخصص


class DashboardLayout(Enum):
    """تخطيط لوحة التحكم"""
    
    DEFAULT = "default"
    COMPACT = "compact"
    DETAILED = "detailed"
    CUSTOM = "custom"


@dataclass
class UserPreferences:
    """
    تفضيلات المستخدم
    
    يحتوي على جميع إعدادات التخصيص الشخصية
    """
    
    user_id: str = ""
    
    # Language & Localization
    language: str = "ar"  # ar, en
    timezone: str = "Africa/Tripoli"
    date_format: str = "DD/MM/YYYY"
    time_format: str = "24h"  # 24h or 12h
    
    # Notification Preferences
    notification_frequency: NotificationFrequency = NotificationFrequency.INSTANT
    digest_time: Optional[int] = None  # Hour for daily digest (0-23)
    
    # Preferred Channels (ordered by preference)
    preferred_channels: List[NotificationChannelType] = field(
        default_factory=lambda: [NotificationChannelType.DASHBOARD]
    )
    
    # Quiet Hours
    enable_quiet_hours: bool = False
    quiet_hours_start: int = 22  # 10 PM
    quiet_hours_end: int = 7  # 7 AM
    
    # Critical alerts bypass quiet hours?
    critical_bypass_quiet: bool = True
    
    # Alert Preferences
    default_severity_threshold: AlertSeverityLevel = AlertSeverityLevel.INFO
    group_similar_alerts: bool = True
    auto_acknowledge_read: bool = False
    
    # Dashboard Preferences
    dashboard_layout: DashboardLayout = DashboardLayout.DEFAULT
    widgets_order: List[str] = field(default_factory=list)
    hidden_widgets: List[str] = field(default_factory=list)
    
    # Map Preferences
    default_map_center: Optional[Dict[str, float]] = None  # {"lat": 32.88, "lon": 13.19}
    default_map_zoom: int = 10
    show_asset_labels: bool = True
    show_project_boundaries: bool = True
    
    # AI Behavior
    ai_verbosity: str = "normal"  # brief, normal, detailed
    ai_explain_reasoning: bool = False
    ai_suggest_actions: bool = True
    ai_learn_from_feedback: bool = True
    
    # Report Preferences
    report_format: str = "pdf"  # pdf, excel, csv
    include_charts: bool = True
    include_maps: bool = True
    
    # Privacy & Security
    share_location: bool = False
    track_activity: bool = True
    
    # Custom Preferences (flexible key-value pairs)
    custom: Dict[str, Any] = field(default_factory=dict)
    
    # Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    last_accessed: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        """تحويل إلى قاموس"""
        return {
            "user_id": self.user_id,
            "language": self.language,
            "timezone": self.timezone,
            "date_format": self.date_format,
            "time_format": self.time_format,
            "notification_frequency": self.notification_frequency.value,
            "digest_time": self.digest_time,
            "preferred_channels": [ch.value for ch in self.preferred_channels],
            "quiet_hours": {
                "enabled": self.enable_quiet_hours,
                "start": self.quiet_hours_start,
                "end": self.quiet_hours_end,
                "critical_bypass": self.critical_bypass_quiet
            },
            "alerts": {
                "default_severity_threshold": self.default_severity_threshold.value,
                "group_similar": self.group_similar_alerts,
                "auto_acknowledge_read": self.auto_acknowledge_read
            },
            "dashboard": {
                "layout": self.dashboard_layout.value,
                "widgets_order": self.widgets_order,
                "hidden_widgets": self.hidden_widgets
            },
            "map": {
                "default_center": self.default_map_center,
                "default_zoom": self.default_map_zoom,
                "show_asset_labels": self.show_asset_labels,
                "show_project_boundaries": self.show_project_boundaries
            },
            "ai": {
                "verbosity": self.ai_verbosity,
                "explain_reasoning": self.ai_explain_reasoning,
                "suggest_actions": self.ai_suggest_actions,
                "learn_from_feedback": self.ai_learn_from_feedback
            },
            "reports": {
                "format": self.report_format,
                "include_charts": self.include_charts,
                "include_maps": self.include_maps
            },
            "privacy": {
                "share_location": self.share_location,
                "track_activity": self.track_activity
            },
            "custom": self.custom,
            "timestamps": {
                "created_at": self.created_at.isoformat(),
                "updated_at": self.updated_at.isoformat(),
                "last_accessed": self.last_accessed.isoformat()
            }
        }


@dataclass
class UserBehaviorPattern:
    """
    نمط سلوك المستخدم
    
    يتتبع كيف يتفاعل المستخدم مع النظام للتحسين التلقائي
    """
    
    user_id: str = ""
    
    # Activity Patterns
    most_active_hours: List[int] = field(default_factory=list)  # [9, 10, 14, 15]
    most_active_days: List[int] = field(default_factory=list)  # [0=Mon, 1=Tue, ...]
    
    # Interaction Patterns
    preferred_channels_usage: Dict[str, int] = field(default_factory=dict)  # {"telegram": 45, "web": 30}
    average_response_time: float = 0.0  # minutes
    
    # Alert Patterns
    frequently_acknowledged_event_types: List[str] = field(default_factory=list)
    frequently_ignored_event_types: List[str] = field(default_factory=list)
    
    # Query Patterns
    common_queries: Dict[str, int] = field(default_factory=dict)  # {"status": 50, "alerts": 30}
    common_entities: Dict[str, int] = field(default_factory=dict)  # {"PUMP_001": 20}
    
    # Location Patterns (if location sharing enabled)
    frequent_locations: List[Dict[str, Any]] = field(default_factory=list)
    
    # Feedback & Learning
    positive_feedback_count: int = 0
    negative_feedback_count: int = 0
    
    # Metadata
    total_interactions: int = 0
    last_interaction: Optional[datetime] = None
    pattern_confidence: float = 0.0  # 0.0 - 1.0
    
    def update_interaction(
        self,
        channel: Optional[str] = None,
        query_type: Optional[str] = None,
        entity_id: Optional[str] = None
    ):
        """تحديث أنماط التفاعل"""
        self.total_interactions += 1
        self.last_interaction = datetime.utcnow()
        
        # Update channel usage
        if channel:
            self.preferred_channels_usage[channel] = self.preferred_channels_usage.get(channel, 0) + 1
        
        # Update query patterns
        if query_type:
            self.common_queries[query_type] = self.common_queries.get(query_type, 0) + 1
        
        # Update entity patterns
        if entity_id:
            self.common_entities[entity_id] = self.common_entities.get(entity_id, 0) + 1
        
        # Update activity hours
        current_hour = datetime.utcnow().hour
        if current_hour not in self.most_active_hours:
            self.most_active_hours.append(current_hour)
        
        # Update confidence (increases with more interactions)
        self.pattern_confidence = min(1.0, self.total_interactions / 100.0)
    
    def to_dict(self) -> Dict[str, Any]:
        """تحويل إلى قاموس"""
        return {
            "user_id": self.user_id,
            "activity": {
                "most_active_hours": self.most_active_hours,
                "most_active_days": self.most_active_days
            },
            "channels": self.preferred_channels_usage,
            "response_time": self.average_response_time,
            "alerts": {
                "acknowledged": self.frequently_acknowledged_event_types,
                "ignored": self.frequently_ignored_event_types
            },
            "queries": self.common_queries,
            "entities": self.common_entities,
            "locations": self.frequent_locations,
            "feedback": {
                "positive": self.positive_feedback_count,
                "negative": self.negative_feedback_count
            },
            "meta": {
                "total_interactions": self.total_interactions,
                "last_interaction": self.last_interaction.isoformat() if self.last_interaction else None,
                "confidence": self.pattern_confidence
            }
        }


class UserPreferencesEngine:
    """
    محرك التفضيلات الشخصية
    
    يدير تفضيلات المستخدمين ويحلل أنماط سلوكهم
    """
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, 'initialized'):
            self.preferences: Dict[str, UserPreferences] = {}
            self.behavior_patterns: Dict[str, UserBehaviorPattern] = {}
            self.initialized = True
            logger.info("✅ User Preferences Engine initialized")
    
    async def get_preferences(self, user_id: str) -> UserPreferences:
        """
        الحصول على تفضيلات المستخدم
        
        إذا لم توجد، يتم إنشاء تفضيلات افتراضية
        """
        if user_id not in self.preferences:
            self.preferences[user_id] = UserPreferences(user_id=user_id)
            logger.info(f"✅ Created default preferences for user {user_id}")
        
        # Update last accessed
        self.preferences[user_id].last_accessed = datetime.utcnow()
        
        return self.preferences[user_id]
    
    async def update_preferences(
        self,
        user_id: str,
        updates: Dict[str, Any]
    ) -> UserPreferences:
        """
        تحديث تفضيلات المستخدم
        
        Args:
            user_id: معرف المستخدم
            updates: التحديثات المطلوبة
        
        Returns:
            UserPreferences المحدثة
        """
        prefs = await self.get_preferences(user_id)
        
        # Update allowed fields
        for key, value in updates.items():
            if hasattr(prefs, key):
                setattr(prefs, key, value)
        
        prefs.updated_at = datetime.utcnow()
        
        logger.info(f"✅ Updated preferences for user {user_id}")
        return prefs
    
    async def get_behavior_pattern(self, user_id: str) -> UserBehaviorPattern:
        """
        الحصول على نمط سلوك المستخدم
        
        إذا لم يوجد، يتم إنشاء نمط جديد
        """
        if user_id not in self.behavior_patterns:
            self.behavior_patterns[user_id] = UserBehaviorPattern(user_id=user_id)
            logger.info(f"✅ Created behavior pattern for user {user_id}")
        
        return self.behavior_patterns[user_id]
    
    async def record_interaction(
        self,
        user_id: str,
        channel: Optional[str] = None,
        query_type: Optional[str] = None,
        entity_id: Optional[str] = None,
        location: Optional[Dict[str, float]] = None
    ):
        """
        تسجيل تفاعل المستخدم
        
        يستخدم لتحليل الأنماط والتحسين التلقائي
        """
        pattern = await self.get_behavior_pattern(user_id)
        pattern.update_interaction(channel, query_type, entity_id)
        
        # Update location if provided and permission granted
        prefs = await self.get_preferences(user_id)
        if location and prefs.share_location:
            # Add to frequent locations (simplified - in production, cluster nearby locations)
            if location not in pattern.frequent_locations:
                pattern.frequent_locations.append(location)
    
    async def record_alert_action(
        self,
        user_id: str,
        event_type: str,
        action: str  # "acknowledged", "ignored", "dismissed"
    ):
        """تسجيل تفاعل المستخدم مع التنبيهات"""
        pattern = await self.get_behavior_pattern(user_id)
        
        if action == "acknowledged":
            if event_type not in pattern.frequently_acknowledged_event_types:
                pattern.frequently_acknowledged_event_types.append(event_type)
        
        elif action == "ignored":
            if event_type not in pattern.frequently_ignored_event_types:
                pattern.frequently_ignored_event_types.append(event_type)
    
    async def record_feedback(
        self,
        user_id: str,
        is_positive: bool
    ):
        """تسجيل تقييم المستخدم"""
        pattern = await self.get_behavior_pattern(user_id)
        
        if is_positive:
            pattern.positive_feedback_count += 1
        else:
            pattern.negative_feedback_count += 1
    
    async def suggest_preferences(self, user_id: str) -> Dict[str, Any]:
        """
        اقتراح تفضيلات محسنة بناءً على أنماط السلوك
        
        Returns:
            Dict يحتوي على الاقتراحات
        """
        pattern = await self.get_behavior_pattern(user_id)
        prefs = await self.get_preferences(user_id)
        
        suggestions = {}
        
        # Suggest preferred channels based on usage
        if pattern.preferred_channels_usage:
            sorted_channels = sorted(
                pattern.preferred_channels_usage.items(),
                key=lambda x: x[1],
                reverse=True
            )
            suggested_channels = [ch for ch, _ in sorted_channels]
            
            if suggested_channels != [ch.value for ch in prefs.preferred_channels]:
                suggestions["preferred_channels"] = suggested_channels
        
        # Suggest quiet hours based on activity
        if len(pattern.most_active_hours) >= 5:
            inactive_start = max(pattern.most_active_hours) + 1
            inactive_end = min(pattern.most_active_hours) - 1
            
            if inactive_start != prefs.quiet_hours_start or inactive_end != prefs.quiet_hours_end:
                suggestions["quiet_hours"] = {
                    "start": inactive_start,
                    "end": inactive_end,
                    "reason": "بناءً على أوقات نشاطك"
                }
        
        # Suggest notification frequency
        if pattern.total_interactions > 50:
            avg_daily = pattern.total_interactions / 30  # Assume 30 days
            
            if avg_daily > 20 and prefs.notification_frequency == NotificationFrequency.INSTANT:
                suggestions["notification_frequency"] = {
                    "value": NotificationFrequency.HOURLY.value,
                    "reason": "لتقليل عدد الإشعارات المتكررة"
                }
        
        # Suggest severity threshold based on acknowledged alerts
        if len(pattern.frequently_ignored_event_types) > 3:
            suggestions["severity_threshold"] = {
                "value": AlertSeverityLevel.MEDIUM.value,
                "reason": "لتصفية التنبيهات غير المهمة"
            }
        
        return suggestions
    
    async def auto_apply_suggestions(
        self,
        user_id: str,
        apply_all: bool = False
    ) -> Dict[str, Any]:
        """
        تطبيق الاقتراحات تلقائياً
        
        Args:
            user_id: معرف المستخدم
            apply_all: تطبيق جميع الاقتراحات أم فقط الموصى بها بشدة
        
        Returns:
            Dict يحتوي على الاقتراحات المطبقة
        """
        prefs = await self.get_preferences(user_id)
        
        # Only auto-apply if user has AI learning enabled
        if not prefs.ai_learn_from_feedback:
            return {}
        
        suggestions = await self.suggest_preferences(user_id)
        applied = {}
        
        for key, value in suggestions.items():
            # Apply if confidence is high or apply_all is True
            pattern = await self.get_behavior_pattern(user_id)
            if pattern.pattern_confidence > 0.7 or apply_all:
                await self.update_preferences(user_id, {key: value})
                applied[key] = value
        
        if applied:
            logger.info(f"✅ Auto-applied {len(applied)} preference suggestions for user {user_id}")
        
        return applied
    
    async def get_user_intelligence_summary(self, user_id: str) -> Dict[str, Any]:
        """
        ملخص ذكي عن المستخدم
        
        يجمع التفضيلات والأنماط السلوكية
        """
        prefs = await self.get_preferences(user_id)
        pattern = await self.get_behavior_pattern(user_id)
        suggestions = await self.suggest_preferences(user_id)
        
        return {
            "user_id": user_id,
            "preferences": prefs.to_dict(),
            "behavior": pattern.to_dict(),
            "suggestions": suggestions,
            "intelligence": {
                "learning_enabled": prefs.ai_learn_from_feedback,
                "pattern_confidence": pattern.pattern_confidence,
                "total_interactions": pattern.total_interactions,
                "feedback_ratio": (
                    pattern.positive_feedback_count / 
                    (pattern.positive_feedback_count + pattern.negative_feedback_count)
                    if (pattern.positive_feedback_count + pattern.negative_feedback_count) > 0
                    else 0.0
                )
            }
        }
    
    async def export_preferences(self, user_id: str) -> str:
        """تصدير تفضيلات المستخدم كـ JSON"""
        prefs = await self.get_preferences(user_id)
        return json.dumps(prefs.to_dict(), indent=2, ensure_ascii=False)
    
    async def import_preferences(self, user_id: str, json_data: str) -> bool:
        """استيراد تفضيلات من JSON"""
        try:
            data = json.loads(json_data)
            await self.update_preferences(user_id, data)
            logger.info(f"✅ Imported preferences for user {user_id}")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to import preferences: {str(e)}")
            return False


# Singleton instance
_preferences_engine = None


def get_preferences_engine() -> UserPreferencesEngine:
    """الحصول على instance وحيد من UserPreferencesEngine"""
    global _preferences_engine
    if _preferences_engine is None:
        _preferences_engine = UserPreferencesEngine()
    return _preferences_engine
