"""
Intent Engine - محرك اكتشاف النوايا
===================================

Detects user intent from natural language questions using:
    1. Pattern matching (fast, deterministic)
    2. Keyword extraction (semantic matching)
    3. LLM-powered intent detection (for complex queries)

Intent Categories:
    - query: Information retrieval
    - action: Execute operation
    - report: Generate report
    - analysis: Data analysis
    - help: User assistance
"""

import re
import logging
from typing import Dict, Any, List, Optional
from enum import Enum

logger = logging.getLogger(__name__)


class IntentType(Enum):
    """أنواع النوايا"""
    QUERY = "query"                    # استعلام عن بيانات
    ACTION = "action"                  # تنفيذ عملية
    REPORT = "report"                  # توليد تقرير
    ANALYSIS = "analysis"              # تحليل بيانات
    HELP = "help"                      # مساعدة
    GREETING = "greeting"              # تحية
    UNKNOWN = "unknown"                # غير معروف


class Intent:
    """نتيجة اكتشاف النية"""
    
    def __init__(
        self,
        intent_type: IntentType,
        confidence: float,
        entities: Dict[str, Any],
        suggested_tools: List[str] = None,
        metadata: Dict[str, Any] = None
    ):
        self.intent_type = intent_type
        self.confidence = confidence
        self.entities = entities
        self.suggested_tools = suggested_tools or []
        self.metadata = metadata or {}
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "intent_type": self.intent_type.value,
            "confidence": self.confidence,
            "entities": self.entities,
            "suggested_tools": self.suggested_tools,
            "metadata": self.metadata
        }


class IntentEngine:
    """
    محرك اكتشاف النوايا
    
    Uses hybrid approach:
    1. Fast pattern matching for common queries
    2. Keyword extraction for semantic matching
    3. LLM fallback for complex/ambiguous queries
    """
    
    def __init__(self):
        self.patterns = self._initialize_patterns()
        logger.info("🎯 Intent Engine initialized")
    
    def _initialize_patterns(self) -> Dict[str, List[Dict[str, Any]]]:
        """تهيئة أنماط الكشف عن النوايا"""
        return {
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            # QUERY PATTERNS (استعلام) - ENHANCED with more Arabic patterns
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            IntentType.QUERY.value: [
                # المشاريع (Projects)
                {
                    "pattern": r"(كم|عدد|شن|شنو|شنهو|how many|count).*(المشاريع|المشروع|projects?)",
                    "confidence": 0.98,
                    "tools": ["query_projects"],
                    "entities": {"target": "projects", "query_type": "count"}
                },
                {
                    "pattern": r"(عدد|كم).*(مشاريع|مشروع|project)",
                    "confidence": 0.97,
                    "tools": ["query_projects"],
                    "entities": {"target": "projects", "query_type": "count"}
                },
                {
                    "pattern": r"(المشاريع).*(النشطة|الفعالة|active)",
                    "confidence": 0.96,
                    "tools": ["query_projects"],
                    "entities": {"target": "projects", "status": "active"}
                },
                {
                    "pattern": r"(ما هي|اعرض|وريني|list|show).*(المشاريع|projects?)",
                    "confidence": 0.95,
                    "tools": ["get_all_projects"],
                    "entities": {"target": "projects", "query_type": "list"}
                },
                {
                    "pattern": r"(آخر|اخر|أحدث|احدث).*(مشاريع|مشروع|projects?)",
                    "confidence": 0.95,
                    "tools": ["get_all_projects"],
                    "entities": {"target": "projects", "query_type": "list_recent"}
                },
                {
                    "pattern": r"(أعطني|اعطني|أعطيني|وريني).*(مشاريع|مشروع|projects?)",
                    "confidence": 0.94,
                    "tools": ["get_all_projects"],
                    "entities": {"target": "projects", "query_type": "list"}
                },
                {
                    "pattern": r"(أماكن|اماكن|مواقع|locations?).*(المشاريع|مشاريع|projects?)",
                    "confidence": 0.96,
                    "tools": ["get_all_projects"],
                    "entities": {"target": "projects", "query_type": "list_with_locations"}
                },
                {
                    "pattern": r"(المشاريع).*(النشطة|الفعالة|الجارية|active)",
                    "confidence": 0.96,
                    "tools": ["get_active_projects"],
                    "entities": {"target": "projects", "status": "active", "query_type": "list_active"}
                },
                {
                    "pattern": r"(مشاريع|projects?).*(نشطة|active)",
                    "confidence": 0.94,
                    "tools": ["get_active_projects"],
                    "entities": {"target": "projects", "status": "active", "query_type": "list_active"}
                },
                
                # الأصول (Assets)
                {
                    "pattern": r"(كم|عدد|شن|شنو|how many).*(الأصول|أصل|assets?|المعدات|equipment)",
                    "confidence": 0.98,
                    "tools": ["query_assets"],
                    "entities": {"target": "assets", "query_type": "count"}
                },
                {
                    "pattern": r"(عدد|كم).*(أصول|أصل|asset)",
                    "confidence": 0.97,
                    "tools": ["query_assets"],
                    "entities": {"target": "assets", "query_type": "count"}
                },
                {
                    "pattern": r"(الأصول|assets?).*(الحرجة|critical|حرج|حرجة|الخطرة)",
                    "confidence": 0.96,
                    "tools": ["query_assets"],
                    "entities": {"target": "assets", "condition": "critical"}
                },
                {
                    "pattern": r"(ما هي|اعرض|list).*(الأصول|assets?)",
                    "confidence": 0.95,
                    "tools": ["query_assets"],
                    "entities": {"target": "assets", "query_type": "list"}
                },
                
                # الموظفون (Employees)
                {
                    "pattern": r"(كم|عدد|شن|how many).*(الموظفين|موظف|employees?|العمال|workers?)",
                    "confidence": 0.98,
                    "tools": ["get_all_employees"],
                    "entities": {"target": "employees", "query_type": "count"}
                },
                {
                    "pattern": r"(عدد|كم).*(موظفين|موظف|employee)",
                    "confidence": 0.97,
                    "tools": ["get_all_employees"],
                    "entities": {"target": "employees", "query_type": "count"}
                },
                {
                    "pattern": r"(ما هي|اعرض|list|أعطني|أعطيني|وريني|show).*(أسماء|names?).*(الموظفين|موظف|employees?)",
                    "confidence": 0.97,
                    "tools": ["get_all_employees"],
                    "entities": {"target": "employees", "query_type": "list_names"}
                },
                {
                    "pattern": r"(أعطني|اعطني|أعطيني|وريني|show|list).*(الموظفين|employees?)",
                    "confidence": 0.96,
                    "tools": ["get_all_employees"],
                    "entities": {"target": "employees", "query_type": "list"}
                },
                {
                    "pattern": r"(قائمة|list).*(موظفين|موظف|employees?).*(رواتب|salary|salaries)",
                    "confidence": 0.97,
                    "tools": ["get_all_employees"],
                    "entities": {"target": "employees", "query_type": "list_with_salary"}
                },
                {
                    "pattern": r"(آخر|اخر|latest|recent).*(موظفين|موظف|employees?)",
                    "confidence": 0.96,
                    "tools": ["get_all_employees"],
                    "entities": {"target": "employees", "query_type": "list_recent"}
                },
                {
                    "pattern": r"(أسماء).*(الموظفين|موظف|employees?)",
                    "confidence": 0.95,
                    "tools": ["get_all_employees"],
                    "entities": {"target": "employees", "query_type": "list_names"}
                },
                {
                    "pattern": r"(ما هي|اعرض|list).*(الموظفين|employees?)",
                    "confidence": 0.94,
                    "tools": ["get_all_employees"],
                    "entities": {"target": "employees", "query_type": "list"}
                },
                
                # الصيانة (Maintenance)
                {
                    "pattern": r"(حالة|status|state).*(الصيانة|maintenance)",
                    "confidence": 0.95,
                    "tools": ["maintenance_status"],
                    "entities": {"target": "maintenance"}
                },
                {
                    "pattern": r"(كم|عدد).*(صيانة|maintenance)",
                    "confidence": 0.94,
                    "tools": ["query_maintenance"],
                    "entities": {"target": "maintenance", "query_type": "count"}
                },
                
                # صحة النظام (System Health)
                {
                    "pattern": r"(صحة|health).*(الأصول|assets?|النظام|system)",
                    "confidence": 0.95,
                    "tools": ["asset_health_status", "system_health"],
                    "entities": {"target": "health"}
                },
                
                # إحصائيات عامة (General Statistics)
                {
                    "pattern": r"(إحصائيات|احصائيات|statistics|stats)",
                    "confidence": 0.92,
                    "tools": ["system_stats"],
                    "entities": {"target": "statistics"}
                },
            ],
            
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            # REPORT PATTERNS (تقارير)
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            IntentType.REPORT.value: [
                {
                    "pattern": r"(تقرير|report).*(المشاريع|projects?|الأصول|assets?)",
                    "confidence": 0.95,
                    "tools": ["generate_report"],
                    "entities": {"action": "generate_report"}
                },
                {
                    "pattern": r"(أنشئ|generate|create).*(تقرير|report)",
                    "confidence": 0.9,
                    "tools": ["generate_report"],
                    "entities": {"action": "generate_report"}
                },
                {
                    "pattern": r"(إحصائيات|statistics|stats)",
                    "confidence": 0.85,
                    "tools": ["system_stats"],
                    "entities": {"target": "statistics"}
                },
            ],
            
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            # ANALYSIS PATTERNS (تحليل)
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            IntentType.ANALYSIS.value: [
                {
                    "pattern": r"(تحليل|analyz|analysis).*(جغرافي|spatial|gis|خريطة|map)",
                    "confidence": 0.9,
                    "tools": ["gis_analysis"],
                    "entities": {"analysis_type": "gis"}
                },
                {
                    "pattern": r"(خريطة|map|موقع|location)",
                    "confidence": 0.85,
                    "tools": ["gis_analysis", "map_visualization"],
                    "entities": {"target": "map"}
                },
                {
                    "pattern": r"(تحليلات|analytics).*(لوحة|dashboard)",
                    "confidence": 0.9,
                    "tools": ["analytics_dashboard"],
                    "entities": {"target": "dashboard"}
                },
            ],
            
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            # ACTION PATTERNS (إجراءات)
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            IntentType.ACTION.value: [
                {
                    "pattern": r"(جدول|schedule).*(صيانة|maintenance)",
                    "confidence": 0.95,
                    "tools": ["maintenance_schedule"],
                    "entities": {"action": "schedule_maintenance"}
                },
                {
                    "pattern": r"(ابحث|search|find).*(أصول|assets?|مشاريع|projects?)",
                    "confidence": 0.9,
                    "tools": ["query_assets", "query_projects"],
                    "entities": {"action": "search"}
                },
            ],
            
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            # GREETING & HELP PATTERNS
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            IntentType.GREETING.value: [
                {
                    "pattern": r"^(مرحبا|مرحباً|السلام عليكم|hello|hi|hey|good morning)",
                    "confidence": 1.0,
                    "tools": [],
                    "entities": {"greeting": True}
                },
            ],
            
            IntentType.HELP.value: [
                {
                    "pattern": r"(مساعدة|help|ما يمكنك|what can you|خدمات|services)",
                    "confidence": 0.95,
                    "tools": [],
                    "entities": {"help_requested": True}
                },
            ],
        }
    
    def detect(self, question: str, context: Dict[str, Any] = None) -> Intent:
        """
        كشف النية من السؤال
        
        Args:
            question: السؤال من المستخدم
            context: سياق إضافي (اختياري)
        
        Returns:
            Intent: النية المكتشفة مع مستوى الثقة
        """
        logger.info(f"🎯 Detecting intent for: {question[:50]}...")
        
        question_lower = question.lower()
        
        # Pattern matching للكشف السريع
        for intent_type_str, patterns in self.patterns.items():
            for pattern_info in patterns:
                match = re.search(pattern_info["pattern"], question_lower, re.IGNORECASE)
                if match:
                    logger.info(f"✅ Matched pattern: {intent_type_str} (confidence: {pattern_info['confidence']})")
                    return Intent(
                        intent_type=IntentType(intent_type_str),
                        confidence=pattern_info["confidence"],
                        entities=pattern_info["entities"],
                        suggested_tools=pattern_info["tools"],
                        metadata={"match": match.group(0), "method": "pattern"}
                    )
        
        # Keyword extraction للاستعلامات البسيطة
        intent = self._extract_from_keywords(question_lower)
        if intent.confidence > 0.6:
            logger.info(f"✅ Detected from keywords: {intent.intent_type.value}")
            return intent
        
        # Default: غير معروف
        logger.warning(f"⚠️ Unknown intent for: {question[:50]}")
        return Intent(
            intent_type=IntentType.UNKNOWN,
            confidence=0.3,
            entities={},
            suggested_tools=[],
            metadata={"method": "default"}
        )
    
    def _extract_from_keywords(self, question: str) -> Intent:
        """استخراج النية من الكلمات المفتاحية - ENHANCED"""
        
        # Count/Query keywords - محسّن للعربية
        query_keywords = [
            "كم", "عدد", "شن", "شنو", "شنهو",  # عربي ليبي
            "ما هي", "اعرض", "وريني", "أرني",  # عربي فصيح
            "how many", "count", "list", "show"  # إنجليزي
        ]
        
        has_query_keyword = any(kw in question for kw in query_keywords)
        
        if has_query_keyword:
            entities = {}
            tools = []
            confidence = 0.85  # ثقة معقولة
            
            # المشاريع (Projects)
            if any(word in question for word in ["مشاريع", "مشروع", "project"]):
                tools.append("query_projects")
                entities["target"] = "projects"
                confidence = 0.90
                
                # نشطة (Active)
                if any(word in question for word in ["نشط", "نشطة", "فعال", "فعالة", "active"]):
                    entities["status"] = "active"
                    confidence = 0.92
            
            # الأصول (Assets)
            elif any(word in question for word in ["أصول", "أصل", "asset", "معدات", "equipment"]):
                tools.append("query_assets")
                entities["target"] = "assets"
                confidence = 0.90
                
                # حرجة (Critical)
                if any(word in question for word in ["حرج", "حرجة", "critical", "خطر", "خطرة"]):
                    entities["condition"] = "critical"
                    confidence = 0.92
                    tools = ["query_assets"]  # Use asset query for critical
            
            # الموظفون (Employees)
            elif any(word in question for word in ["موظفين", "موظف", "employee", "عمال", "عامل"]):
                tools.append("query_employees")
                entities["target"] = "employees"
                confidence = 0.90
                
                # قسم محدد (Department)
                departments = ["صيانة", "كهرباء", "نقل", "مالية", "موارد بشرية"]
                for dept in departments:
                    if dept in question:
                        entities["department"] = dept
                        confidence = 0.93
            
            # الصيانة (Maintenance)
            elif any(word in question for word in ["صيانة", "maintenance"]):
                tools.append("query_maintenance")
                entities["target"] = "maintenance"
                confidence = 0.88
            
            # إحصائيات (Statistics)
            elif any(word in question for word in ["إحصائيات", "احصائيات", "stats", "statistics"]):
                tools.append("system_stats")
                entities["target"] = "statistics"
                confidence = 0.85
            
            if tools:
                logger.info(f"🎯 [KEYWORD_MATCH] Detected {entities.get('target')} query (confidence: {confidence})")
                return Intent(
                    intent_type=IntentType.QUERY,
                    confidence=confidence,
                    entities=entities,
                    suggested_tools=tools,
                    metadata={"method": "keyword_extraction"}
                )
            elif any(word in question for word in ["صيانة", "maintenance"]):
                tools.append("maintenance_status")
                entities["target"] = "maintenance"
            
            if tools:
                return Intent(
                    intent_type=IntentType.QUERY,
                    confidence=0.75,
                    entities=entities,
                    suggested_tools=tools,
                    metadata={"method": "keyword"}
                )
        
        # Report keywords
        report_keywords = ["تقرير", "report", "إحصائيات", "stats"]
        if any(kw in question for kw in report_keywords):
            return Intent(
                intent_type=IntentType.REPORT,
                confidence=0.7,
                entities={"action": "generate_report"},
                suggested_tools=["generate_report"],
                metadata={"method": "keyword"}
            )
        
        return Intent(
            intent_type=IntentType.UNKNOWN,
            confidence=0.4,
            entities={},
            suggested_tools=[],
            metadata={"method": "keyword"}
        )


# Singleton
_engine = None

def get_intent_engine() -> IntentEngine:
    """الحصول على نسخة واحدة من محرك النوايا"""
    global _engine
    if _engine is None:
        _engine = IntentEngine()
    return _engine
