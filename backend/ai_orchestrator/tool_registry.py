"""
Tool Registry - سجل الأدوات المتاحة
====================================

Registry of all available system tools that AI can invoke.

Tool Categories:
    - Data Query: Database queries, analytics
    - GIS Operations: Map analysis, spatial queries
    - Reports: Generate various reports
    - System Status: Health checks, monitoring
    - Asset Management: Query assets, maintenance status
"""

import logging
from typing import Dict, List, Any, Callable, Optional
from enum import Enum

logger = logging.getLogger(__name__)


class ToolCategory(Enum):
    """فئات الأدوات"""
    DATA_QUERY = "data_query"
    GIS_ANALYSIS = "gis_analysis"
    REPORT_GENERATION = "report_generation"
    SYSTEM_STATUS = "system_status"
    ASSET_MANAGEMENT = "asset_management"
    PROJECT_MANAGEMENT = "project_management"
    MAINTENANCE = "maintenance"
    ANALYTICS = "analytics"


class Tool:
    """تعريف أداة في النظام"""
    
    def __init__(
        self,
        name: str,
        category: ToolCategory,
        description: str,
        parameters: Dict[str, Any],
        handler: Optional[Callable] = None,
        requires_auth: bool = True,
        keywords: List[str] = None
    ):
        self.name = name
        self.category = category
        self.description = description
        self.parameters = parameters
        self.handler = handler
        self.requires_auth = requires_auth
        self.keywords = keywords or []
    
    def to_dict(self) -> Dict[str, Any]:
        """تحويل الأداة إلى قاموس"""
        return {
            "name": self.name,
            "category": self.category.value,
            "description": self.description,
            "parameters": self.parameters,
            "requires_auth": self.requires_auth,
            "keywords": self.keywords
        }


class ToolRegistry:
    """
    سجل الأدوات المركزي
    
    Manages all available tools and their metadata.
    """
    
    def __init__(self):
        self.tools: Dict[str, Tool] = {}
        self._initialize_system_tools()
        logger.info(f"🔧 Tool Registry initialized with {len(self.tools)} tools")
    
    def _initialize_system_tools(self):
        """تسجيل الأدوات الأساسية للنظام"""
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # PROJECT MANAGEMENT TOOLS
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        self.register(Tool(
            name="query_projects",
            category=ToolCategory.PROJECT_MANAGEMENT,
            description="استعلام عن المشاريع - البحث والتصفية حسب الحالة، الميزانية، الموقع",
            parameters={
                "status": {"type": "string", "optional": True, "description": "حالة المشروع"},
                "location": {"type": "string", "optional": True, "description": "الموقع الجغرافي"},
                "budget_min": {"type": "number", "optional": True},
                "budget_max": {"type": "number", "optional": True},
                "limit": {"type": "integer", "default": 10}
            },
            keywords=["مشاريع", "projects", "عدد المشاريع", "مشروع"]
        ))
        
        self.register(Tool(
            name="get_all_projects",
            category=ToolCategory.PROJECT_MANAGEMENT,
            description="الحصول على جميع المشاريع - عرض قائمة المشاريع مع التفاصيل الأساسية",
            parameters={
                "limit": {"type": "integer", "default": 20, "description": "عدد المشاريع المطلوبة"},
                "offset": {"type": "integer", "default": 0, "optional": True}
            },
            keywords=["ما هي المشاريع", "المشاريع", "قائمة المشاريع", "all projects", "list projects", "اعرض المشاريع"]
        ))
        
        self.register(Tool(
            name="get_active_projects",
            category=ToolCategory.PROJECT_MANAGEMENT,
            description="الحصول على المشاريع النشطة فقط - عرض المشاريع التي حالتها active",
            parameters={
                "limit": {"type": "integer", "default": 20, "description": "عدد المشاريع المطلوبة"}
            },
            keywords=["المشاريع النشطة", "مشاريع نشطة", "active projects", "مشاريع الجارية", "قيد التنفيذ"]
        ))
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # ASSET MANAGEMENT TOOLS
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        self.register(Tool(
            name="query_assets",
            category=ToolCategory.ASSET_MANAGEMENT,
            description="استعلام عن الأصول - البحث حسب النوع، الحالة، الموقع",
            parameters={
                "asset_type": {"type": "string", "optional": True},
                "condition": {"type": "string", "optional": True, "enum": ["excellent", "good", "fair", "poor"]},
                "location": {"type": "string", "optional": True},
                "limit": {"type": "integer", "default": 10},
                "question": {"type": "string", "optional": True},
                "query_type": {"type": "string", "optional": True}
            },
            keywords=["أصول", "assets", "معدات", "أصل", "equipment",
                      "مستشفى", "مستشفيات", "hospital", "hospitals",
                      "أسرّة", "أسرة", "سرير", "beds", "bed",
                      "مرضى", "مرافق", "منشآت", "طاقم", "staff", "capacity"]
        ))
        
        self.register(Tool(
            name="asset_health_status",
            category=ToolCategory.ASSET_MANAGEMENT,
            description="الحصول على حالة صحة الأصول والأصول الحرجة",
            parameters={
                "critical_only": {"type": "boolean", "default": False}
            },
            keywords=["صحة الأصول", "asset health", "حرجة", "critical", "حرج"]
        ))
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # MAINTENANCE TOOLS
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        self.register(Tool(
            name="maintenance_status",
            category=ToolCategory.MAINTENANCE,
            description="الحصول على حالة أعمال الصيانة - العاجلة، المجدولة، المكتملة",
            parameters={
                "priority": {"type": "string", "optional": True, "enum": ["urgent", "high", "medium", "low"]},
                "status": {"type": "string", "optional": True, "enum": ["pending", "in_progress", "completed"]},
                "limit": {"type": "integer", "default": 10}
            },
            keywords=["صيانة", "maintenance", "أعمال الصيانة", "عاجلة", "urgent"]
        ))
        
        self.register(Tool(
            name="maintenance_schedule",
            category=ToolCategory.MAINTENANCE,
            description="جدولة الصيانة الدورية والوقائية",
            parameters={
                "asset_id": {"type": "string", "required": True},
                "schedule_date": {"type": "string", "format": "date"},
                "maintenance_type": {"type": "string", "enum": ["preventive", "corrective", "predictive"]}
            },
            keywords=["جدولة", "schedule", "صيانة دورية", "preventive"]
        ))

        self.register(Tool(
            name="query_maintenance",
            category=ToolCategory.MAINTENANCE,
            description="استعلام أوامر الصيانة الفعلية من جداول work_orders",
            parameters={
                "query_type": {"type": "string", "optional": True, "default": "count"},
                "project_id": {"type": "string", "optional": True},
                "tenant_id": {"type": "string", "optional": True}
            },
            keywords=["أوامر صيانة", "work orders", "maintenance orders", "هل هناك صيانة"]
        ))

        self.register(Tool(
            name="query_finance",
            category=ToolCategory.DATA_QUERY,
            description="استعلام الميزانيات من finance_core.budgets",
            parameters={
                "query_type": {"type": "string", "optional": True, "default": "budget_summary"},
                "project_id": {"type": "string", "optional": True},
                "tenant_id": {"type": "string", "optional": True}
            },
            keywords=["ميزانية", "مالية", "budget", "expenses"]
        ))

        self.register(Tool(
            name="query_correspondence",
            category=ToolCategory.DATA_QUERY,
            description="استعلام المراسلات (وارد/صادر) من admin_core",
            parameters={
                "query_type": {"type": "string", "optional": True, "default": "count"},
                "tenant_id": {"type": "string", "optional": True}
            },
            keywords=["مراسلات", "وارد", "صادر", "correspondence", "letters"]
        ))

        self.register(Tool(
            name="query_operations",
            category=ToolCategory.DATA_QUERY,
            description="استعلام ملخص العمليات (الأصول + أوامر الصيانة)",
            parameters={
                "query_type": {"type": "string", "optional": True, "default": "summary"},
                "tenant_id": {"type": "string", "optional": True}
            },
            keywords=["عمليات", "operations", "kpi", "مؤشرات"]
        ))
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # GIS & SPATIAL ANALYSIS TOOLS
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        self.register(Tool(
            name="gis_analysis",
            category=ToolCategory.GIS_ANALYSIS,
            description="تحليل جغرافي مكاني - البحث عن المواقع، الحدود، المسافات",
            parameters={
                "analysis_type": {"type": "string", "enum": ["location", "proximity", "coverage", "routing"]},
                "center": {"type": "object", "properties": {"lat": "number", "lon": "number"}},
                "radius_km": {"type": "number", "optional": True}
            },
            keywords=["خريطة", "map", "موقع", "location", "gis", "جغرافي"]
        ))
        
        self.register(Tool(
            name="map_visualization",
            category=ToolCategory.GIS_ANALYSIS,
            description="إنشاء خريطة تفاعلية مع طبقات البيانات",
            parameters={
                "layers": {"type": "array", "items": {"type": "string"}},
                "center": {"type": "object", "properties": {"lat": "number", "lon": "number"}},
                "zoom": {"type": "integer", "default": 12}
            },
            keywords=["خريطة", "عرض", "map", "visualization", "layers"]
        ))
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # SPATIAL AI TOOLS (NEW - Phase 4)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        self.register(Tool(
            name="find_nearest_assets",
            category=ToolCategory.GIS_ANALYSIS,
            description="البحث عن أقرب الأصول من موقع محدد مع عرض على الخريطة",
            parameters={
                "lat": {"type": "number", "required": True, "description": "خط العرض"},
                "lon": {"type": "number", "required": True, "description": "خط الطول"},
                "asset_type": {"type": "string", "optional": True, "description": "نوع الأصل (pump, transformer, station)"},
                "limit": {"type": "integer", "default": 5, "description": "عدد النتائج"}
            },
            keywords=["أقرب", "قريب", "بالقرب", "nearest", "closest", "proximity", "قرب", "بجانب"]
        ))
        
        self.register(Tool(
            name="calculate_route",
            category=ToolCategory.GIS_ANALYSIS,
            description="حساب أفضل مسار بين موقعين مع تحسين المسافة والوقت",
            parameters={
                "start": {"type": "object", "required": True, "properties": {"lat": "number", "lon": "number"}},
                "end": {"type": "object", "required": True, "properties": {"lat": "number", "lon": "number"}},
                "waypoints": {"type": "array", "optional": True, "description": "نقاط وسطية"}
            },
            keywords=["مسار", "طريق", "route", "path", "navigate", "كيف أصل", "اوصلني"]
        ))
        
        self.register(Tool(
            name="detect_risk_zone",
            category=ToolCategory.GIS_ANALYSIS,
            description="كشف مناطق الخطر المكانية وتقييم مخاطر الأصول",
            parameters={
                "asset_id": {"type": "string", "required": True},
                "lat": {"type": "number", "required": True},
                "lon": {"type": "number", "required": True}
            },
            keywords=["مخاطر", "خطر", "risk", "danger", "hazard", "آمن", "أمان", "safe", "منطقة خطرة"]
        ))
        
        self.register(Tool(
            name="analyze_density",
            category=ToolCategory.GIS_ANALYSIS,
            description="تحليل كثافة الأصول وإنشاء خرائط حرارية",
            parameters={
                "asset_type": {"type": "string", "optional": True},
                "area": {"type": "object", "properties": {"center_lat": "number", "center_lon": "number", "radius_km": "number"}}
            },
            keywords=["كثافة", "توزيع", "density", "distribution", "heatmap", "خريطة حرارية", "تركز"]
        ))
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # REPORT GENERATION TOOLS
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        self.register(Tool(
            name="generate_report",
            category=ToolCategory.REPORT_GENERATION,
            description="توليد تقارير - مشاريع، أصول، صيانة، مالية",
            parameters={
                "report_type": {"type": "string", "enum": ["project", "asset", "maintenance", "financial"]},
                "period": {"type": "string", "optional": True},
                "format": {"type": "string", "enum": ["pdf", "excel", "json"], "default": "json"}
            },
            keywords=["تقرير", "report", "إحصائيات", "stats"]
        ))
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # SYSTEM STATUS TOOLS
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        self.register(Tool(
            name="system_health",
            category=ToolCategory.SYSTEM_STATUS,
            description="الحصول على حالة النظام الصحية والأداء",
            parameters={},
            keywords=["صحة النظام", "system health", "حالة النظام", "status"]
        ))
        
        self.register(Tool(
            name="system_stats",
            category=ToolCategory.SYSTEM_STATUS,
            description="إحصائيات النظام الشاملة",
            parameters={
                "include_historic": {"type": "boolean", "default": False}
            },
            keywords=["إحصائيات", "statistics", "stats", "أرقام"]
        ))
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # HR MANAGEMENT TOOLS (NEW)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        self.register(Tool(
            name="get_all_employees",
            category=ToolCategory.ANALYTICS,
            description="الحصول على قائمة جميع الموظفين مع تفاصيلهم",
            parameters={
                "limit": {"type": "integer", "default": 50, "description": "عدد الموظفين المطلوب"},
                "offset": {"type": "integer", "default": 0, "optional": True}
            },
            keywords=["موظفين", "employees", "عدد الموظفين", "الموظفين", "موظف", "employee", "قائمة الموظفين", "list employees", "كم موظف", "how many employees"]
        ))
        
        self.register(Tool(
            name="get_all_departments",
            category=ToolCategory.ANALYTICS,
            description="الحصول على قائمة جميع الأقسام والإدارات",
            parameters={
                "limit": {"type": "integer", "default": 50, "description": "عدد الأقسام المطلوب"}
            },
            keywords=["أقسام", "departments", "إدارات", "قسم", "department", "إدارة", "قائمة الأقسام", "list departments", "كم قسم"]
        ))
        
        self.register(Tool(
            name="query_employees",
            category=ToolCategory.ANALYTICS,
            description="البحث عن الموظفين حسب القسم، الوظيفة، أو الراتب",
            parameters={
                "department": {"type": "string", "optional": True, "description": "اسم القسم"},
                "role": {"type": "string", "optional": True, "description": "المسمى الوظيفي"},
                "salary_min": {"type": "number", "optional": True},
                "salary_max": {"type": "number", "optional": True},
                "limit": {"type": "integer", "default": 20}
            },
            keywords=["ابحث عن موظف", "search employee", "موظفو", "موظفين في", "employees in", "قسم"]
        ))
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # DATA QUERY & ANALYTICS TOOLS
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        self.register(Tool(
            name="analytics_dashboard",
            category=ToolCategory.ANALYTICS,
            description="الحصول على بيانات لوحة التحكم التحليلية",
            parameters={
                "date_range": {"type": "string", "optional": True},
                "metrics": {"type": "array", "items": {"type": "string"}}
            },
            keywords=["تحليلات", "analytics", "لوحة التحكم", "dashboard"]
        ))
    
    def register(self, tool: Tool):
        """تسجيل أداة جديدة"""
        self.tools[tool.name] = tool
        logger.debug(f"✅ Registered tool: {tool.name}")
    
    def get_tool(self, name: str) -> Optional[Tool]:
        """الحصول على أداة بالاسم"""
        return self.tools.get(name)
    
    def search_by_keywords(self, keywords: List[str]) -> List[Tool]:
        """البحث عن الأدوات بواسطة الكلمات المفتاحية"""
        matching_tools = []
        keywords_lower = [k.lower() for k in keywords]
        
        for tool in self.tools.values():
            tool_keywords = [k.lower() for k in tool.keywords]
            if any(kw in tool_keywords for kw in keywords_lower):
                matching_tools.append(tool)
        
        return matching_tools
    
    def get_by_category(self, category: ToolCategory) -> List[Tool]:
        """الحصول على جميع الأدوات في فئة معينة"""
        return [tool for tool in self.tools.values() if tool.category == category]
    
    def list_all(self) -> List[Dict[str, Any]]:
        """قائمة بجميع الأدوات المسجلة"""
        return [tool.to_dict() for tool in self.tools.values()]


# Singleton instance
_registry = None

def get_tool_registry() -> ToolRegistry:
    """الحصول على نسخة واحدة من سجل الأدوات"""
    global _registry
    if _registry is None:
        _registry = ToolRegistry()
    return _registry
