"""
Alert Rules Engine - محرك قواعد التنبيهات
==========================================

Defines rules and thresholds for generating alerts.

Rule Categories:
    - Asset Health: Asset condition monitoring
    - Maintenance: Maintenance schedule monitoring  
    - Projects: Project timeline & milestone tracking
    - Risk: Risk detection and assessment
    - Spatial: GIS anomaly detection
"""

import logging
from typing import Dict, Any, List, Optional
from enum import Enum
from dataclasses import dataclass
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class AlertType(Enum):
    """أنواع التنبيهات"""
    ASSET_HEALTH = "asset_health"
    MAINTENANCE_DUE = "maintenance_due"
    MAINTENANCE_OVERDUE = "maintenance_overdue"
    PROJECT_DELAY = "project_delay"
    PROJECT_MILESTONE = "project_milestone"
    RISK_DETECTED = "risk_detected"
    SPATIAL_ANOMALY = "spatial_anomaly"
    SYSTEM_HEALTH = "system_health"
    BUDGET_EXCEEDED = "budget_exceeded"


class AlertSeverity(Enum):
    """مستويات الخطورة"""
    CRITICAL = "critical"    # حرج - يتطلب إجراء فوري
    HIGH = "high"            # عالي - يتطلب إجراء خلال ساعات
    MEDIUM = "medium"        # متوسط - يتطلب إجراء خلال يوم
    LOW = "low"              # منخفض - للمتابعة


@dataclass
class AlertRule:
    """تعريف قاعدة تنبيه"""
    rule_id: str
    alert_type: AlertType
    name: str
    description: str
    condition: callable  # Function that returns True if alert should be triggered
    severity_calculator: callable  # Function that calculates severity
    message_template: str
    action_recommendations: List[str]
    
    def evaluate(self, event_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        تقييم القاعدة على البيانات
        
        Returns:
            Dict with alert info if triggered, None otherwise
        """
        try:
            if self.condition(event_data):
                severity = self.severity_calculator(event_data)
                message = self._format_message(event_data)
                
                return {
                    "rule_id": self.rule_id,
                    "alert_type": self.alert_type.value,
                    "severity": severity.value,
                    "message": message,
                    "recommendations": self.action_recommendations,
                    "event_data": event_data
                }
            return None
        except Exception as e:
            logger.error(f"Error evaluating rule {self.rule_id}: {e}")
            return None
    
    def _format_message(self, data: Dict[str, Any]) -> str:
        """تنسيق رسالة التنبيه"""
        try:
            return self.message_template.format(**data)
        except Exception:
            return self.message_template


class AlertRulesEngine:
    """
    محرك قواعد التنبيهات
    
    Manages and evaluates alert rules.
    """
    
    def __init__(self):
        self.rules: Dict[str, AlertRule] = {}
        self._initialize_default_rules()
        logger.info(f"🚨 Alert Rules Engine initialized with {len(self.rules)} rules")
    
    def _initialize_default_rules(self):
        """تهيئة القواعد الافتراضية"""
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # ASSET HEALTH RULES
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        self.register(AlertRule(
            rule_id="ASSET_HEALTH_CRITICAL",
            alert_type=AlertType.ASSET_HEALTH,
            name="Asset Health Critical",
            description="تنبيه عندما تكون صحة الأصل حرجة",
            condition=lambda data: data.get("health_score", 100) < 30,
            severity_calculator=lambda data: (
                AlertSeverity.CRITICAL if data.get("health_score", 100) < 20
                else AlertSeverity.HIGH
            ),
            message_template="⚠️ الأصل {asset_name} في حالة حرجة (صحة: {health_score}%). يتطلب صيانة عاجلة.",
            action_recommendations=[
                "جدولة صيانة عاجلة خلال 24 ساعة",
                "فحص شامل للأصل",
                "إيقاف التشغيل إذا لزم الأمر"
            ]
        ))
        
        self.register(AlertRule(
            rule_id="ASSET_HEALTH_WARNING",
            alert_type=AlertType.ASSET_HEALTH,
            name="Asset Health Warning",
            description="تحذير عندما تنخفض صحة الأصل",
            condition=lambda data: 30 <= data.get("health_score", 100) < 60,
            severity_calculator=lambda data: AlertSeverity.MEDIUM,
            message_template="🟡 الأصل {asset_name} يحتاج لصيانة قريباً (صحة: {health_score}%).",
            action_recommendations=[
                "جدولة صيانة وقائية خلال أسبوع",
                "مراقبة الأصل عن كثب"
            ]
        ))
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # MAINTENANCE RULES
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        self.register(AlertRule(
            rule_id="MAINTENANCE_OVERDUE",
            alert_type=AlertType.MAINTENANCE_OVERDUE,
            name="Maintenance Overdue",
            description="صيانة متأخرة",
            condition=lambda data: self._is_maintenance_overdue(data),
            severity_calculator=lambda data: self._calculate_overdue_severity(data),
            message_template="🔴 صيانة {maintenance_type} للأصل {asset_name} متأخرة {days_overdue} يوم.",
            action_recommendations=[
                "تنفيذ الصيانة فوراً",
                "تحديث الجدول الزمني",
                "إشعار المسؤول"
            ]
        ))
        
        self.register(AlertRule(
            rule_id="MAINTENANCE_DUE_SOON",
            alert_type=AlertType.MAINTENANCE_DUE,
            name="Maintenance Due Soon",
            description="صيانة مستحقة قريباً",
            condition=lambda data: self._is_maintenance_due_soon(data),
            severity_calculator=lambda data: AlertSeverity.MEDIUM,
            message_template="📅 صيانة {maintenance_type} مستحقة للأصل {asset_name} خلال {days_until_due} يوم.",
            action_recommendations=[
                "جدولة فريق الصيانة",
                "تحضير المواد المطلوبة"
            ]
        ))
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # PROJECT RULES
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        self.register(AlertRule(
            rule_id="PROJECT_DELAY",
            alert_type=AlertType.PROJECT_DELAY,
            name="Project Delay Detected",
            description="تأخير في المشروع",
            condition=lambda data: data.get("delay_days", 0) > 7,
            severity_calculator=lambda data: (
                AlertSeverity.CRITICAL if data.get("delay_days", 0) > 30
                else AlertSeverity.HIGH if data.get("delay_days", 0) > 14
                else AlertSeverity.MEDIUM
            ),
            message_template="⏰ المشروع {project_name} متأخر {delay_days} يوم عن الجدول الزمني.",
            action_recommendations=[
                "مراجعة خطة المشروع",
                "زيادة الموارد إذا لزم الأمر",
                "إعادة جدولة المراحل"
            ]
        ))
        
        self.register(AlertRule(
            rule_id="PROJECT_MILESTONE_MISSED",
            alert_type=AlertType.PROJECT_MILESTONE,
            name="Project Milestone Missed",
            description="فقدان milestone في المشروع",
            condition=lambda data: data.get("milestone_status") == "missed",
            severity_calculator=lambda data: AlertSeverity.HIGH,
            message_template="🎯 المشروع {project_name} تجاوز معلم {milestone_name}.",
            action_recommendations=[
                "اجتماع طارئ مع فريق المشروع",
                "إعادة تقييم الجدول الزمني"
            ]
        ))
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # RISK RULES
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        self.register(AlertRule(
            rule_id="HIGH_RISK_DETECTED",
            alert_type=AlertType.RISK_DETECTED,
            name="High Risk Detected",
            description="اكتشاف مخاطرة عالية",
            condition=lambda data: data.get("risk_level") in ["high", "critical"],
            severity_calculator=lambda data: (
                AlertSeverity.CRITICAL if data.get("risk_level") == "critical"
                else AlertSeverity.HIGH
            ),
            message_template="⚡ خطر {risk_type} تم اكتشافه في {location} بمستوى {risk_level}.",
            action_recommendations=[
                "تقييم فوري للوضع",
                "تفعيل بروتوكول الطوارئ",
                "إشعار الجهات المعنية"
            ]
        ))
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # BUDGET RULES
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        self.register(AlertRule(
            rule_id="BUDGET_EXCEEDED",
            alert_type=AlertType.BUDGET_EXCEEDED,
            name="Budget Exceeded",
            description="تجاوز الميزانية",
            condition=lambda data: data.get("budget_percentage", 0) > 100,
            severity_calculator=lambda data: (
                AlertSeverity.CRITICAL if data.get("budget_percentage", 0) > 120
                else AlertSeverity.HIGH
            ),
            message_template="💰 المشروع {project_name} تجاوز الميزانية ({budget_percentage}%).",
            action_recommendations=[
                "مراجعة النفقات",
                "طلب ميزانية إضافية",
                "تخفيض التكاليف"
            ]
        ))
    
    def register(self, rule: AlertRule):
        """تسجيل قاعدة جديدة"""
        self.rules[rule.rule_id] = rule
        logger.debug(f"✅ Registered alert rule: {rule.rule_id}")
    
    def evaluate_all(self, event_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        تقييم جميع القواعد على البيانات
        
        Returns:
            List of triggered alerts
        """
        triggered_alerts = []
        
        for rule in self.rules.values():
            alert = rule.evaluate(event_data)
            if alert:
                triggered_alerts.append(alert)
        
        return triggered_alerts
    
    def evaluate_by_type(self, alert_type: AlertType, event_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """تقييم قواعد نوع معين فقط"""
        triggered_alerts = []
        
        for rule in self.rules.values():
            if rule.alert_type == alert_type:
                alert = rule.evaluate(event_data)
                if alert:
                    triggered_alerts.append(alert)
        
        return triggered_alerts
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # HELPER METHODS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def _is_maintenance_overdue(self, data: Dict[str, Any]) -> bool:
        """التحقق من تأخر الصيانة"""
        due_date = data.get("maintenance_due_date")
        if not due_date:
            return False
        
        if isinstance(due_date, str):
            try:
                due_date = datetime.fromisoformat(due_date.replace('Z', '+00:00'))
            except:
                return False
        
        return datetime.now() > due_date
    
    def _is_maintenance_due_soon(self, data: Dict[str, Any]) -> bool:
        """التحقق من قرب موعد الصيانة"""
        due_date = data.get("maintenance_due_date")
        if not due_date:
            return False
        
        if isinstance(due_date, str):
            try:
                due_date = datetime.fromisoformat(due_date.replace('Z', '+00:00'))
            except:
                return False
        
        days_until = (due_date - datetime.now()).days
        return 0 < days_until <= 7
    
    def _calculate_overdue_severity(self, data: Dict[str, Any]) -> AlertSeverity:
        """حساب خطورة التأخير"""
        days_overdue = data.get("days_overdue", 0)
        
        if days_overdue > 30:
            return AlertSeverity.CRITICAL
        elif days_overdue > 14:
            return AlertSeverity.HIGH
        elif days_overdue > 7:
            return AlertSeverity.MEDIUM
        else:
            return AlertSeverity.LOW


# Singleton
_rules_engine = None

def get_rules_engine() -> AlertRulesEngine:
    """الحصول على نسخة واحدة من محرك القواعد"""
    global _rules_engine
    if _rules_engine is None:
        _rules_engine = AlertRulesEngine()
    return _rules_engine
