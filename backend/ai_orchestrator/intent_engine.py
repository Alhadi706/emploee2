"""
Intent Engine - محرك اكتشاف النوايا
===================================

PHASE 13: TRUE DIGITAL BRAIN
LLM IS THE DECISION MAKER — NOT KEYWORDS.

Flow:
    1. Fast pattern matching (deterministic, sub-ms)
    2. Keyword extraction (for known spatial/data patterns)
    3. LLM-powered intent classification (for EVERYTHING else)

Intent Categories:
    - query:    Information retrieval (data, assets, projects)
    - action:   Execute GIS operation (buffer, intersect, etc.)
    - report:   Generate analytical report
    - analysis: Deep data analysis (spatial, statistical)
    - spatial:  GIS spatial operations (buffer, nearby, intersect)
    - twin:     Digital twin operations (health, risk, simulation)
    - anomaly:  Anomaly / risk detection
    - help:     User assistance
"""

import re
import logging
from typing import Dict, Any, List, Optional
from enum import Enum

logger = logging.getLogger(__name__)


class IntentType(Enum):
    """أنواع النوايا — PHASE 13 EXPANDED"""
    QUERY = "query"                    # استعلام عن بيانات
    ACTION = "action"                  # تنفيذ عملية
    REPORT = "report"                  # توليد تقرير
    ANALYSIS = "analysis"              # تحليل بيانات
    SPATIAL = "spatial"                # عمليات GIS المكانية
    TWIN = "twin"                      # التوأم الرقمي + المحاكاة
    ANOMALY = "anomaly"                # كشف الشذوذ والمخاطر
    HELP = "help"                      # مساعدة
    GREETING = "greeting"              # تحية
    PROCEDURE = "procedure"            # PHASE POLICY-MEM — إجراء/سياسة مؤسسية
    UNKNOWN = "unknown"                # غير معروف — يُرسل للـ LLM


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
    1. Context-hint pre-check  (Phase 3 — context-aware)
    2. Fast pattern matching for common queries
    3. Keyword extraction for semantic matching
    4. LLM fallback for complex/ambiguous queries
    """

    # ── Phase 3: Layer name → semantic asset type ──────────────────────────
    # مفتاح الخريطة: جزء من اسم الطبقة (lower) → نوع الأصل الدلالي
    LAYER_TO_ASSET_TYPE: Dict[str, str] = {
        # مستشفيات
        "hospital": "hospital",   "hospitals": "hospital",
        "مستشفى":  "hospital",    "مستشفيات": "hospital",
        # مدارس
        "school":  "school",      "schools":   "school",
        "مدرسة":   "school",      "مدارس":     "school",
        # محطات ضخ / مياه
        "pump":    "pump",        "pumps":     "pump",
        "محطة ضخ": "pump",        "محطات ضخ":  "pump",
        "water":   "water",       "مياه":      "water",
        # طرق
        "road":    "road",        "roads":     "road",
        "طريق":    "road",        "طرق":       "road",
        # مباني
        "building":"building",    "buildings": "building",
        "مبنى":    "building",    "مباني":     "building",
        # كهرباء
        "electrical":"electrical","electricity":"electrical",
        "كهرباء":  "electrical",
        # مساجد
        "mosque":  "mosque",      "mosques":   "mosque",
        "مسجد":    "mosque",      "مساجد":     "mosque",
        # حدائق
        "park":    "park",        "parks":     "park",
        "حديقة":   "park",        "حدائق":     "park",
    }

    # كلمات مفتاحية تدل على نوع أصل محدد في نص السؤال ذاته
    # إذا وُجدت → لا تطغى الطبقة على نية النص الصريح
    SPECIFIC_ASSET_KEYWORDS: List[str] = [
        "مستشفى", "مستشفيات", "hospital", "hospitals",
        "مدرسة", "مدارس", "school", "schools",
        "مسجد", "مساجد", "mosque", "mosques",
        "طريق", "طرق", "road", "roads",
        "محطة ضخ", "محطات ضخ", "pump", "pumps",
        "مبنى", "مباني", "building", "buildings",
        "حديقة", "حدائق", "park", "parks",
    ]

    # أنواع query_type الخاصة التي لا تُستبدَل بحقل الطبقة
    SPECIFIC_QUERY_TYPES: set = {
        "hospital_list", "hospital_beds", "hospital_staff",
        "hospital_patients", "list_active", "list_recent",
        "list_names", "list_with_salary", "list_with_locations",
    }

    # Domain hints used to produce explicit "domain not mapped" responses
    DOMAIN_KEYWORDS: Dict[str, List[str]] = {
        "work_orders": ["أوامر صيانة", "امر صيانة", "work order", "work orders", "maintenance order"],
        "finance": ["ميزانية", "الميزانية", "budget", "مالية", "المصروفات", "expenses"],
        "correspondence": ["مراسلات", "مراسلة", "وارد", "صادر", "correspondence", "letters", "memo"],
        "operations": ["تشغيل", "العمليات", "operations", "kpi", "مؤشرات"],
        "procurement": ["مشتريات", "توريد", "مناقصات", "procurement", "tenders", "purchase orders"],
    }

    def __init__(self):
        self.patterns = self._initialize_patterns()
        logger.info("🎯 Intent Engine initialized (Phase 3 — context-aware)")

    # ── Phase 3: Context-hint helpers ─────────────────────────────────────

    def _build_context_hint(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        يبني كائن تلميح السياق من حقول context القادمة من NormalizedBrainRequest.
        يُستدعى مرة واحدة في بداية detect() ويُمرَّر لكل دوال التحسين.
        """
        return {
            "active_layer":  context.get("layer_name") or context.get("active_layer"),
            "visible_types": context.get("visible_layers") or [],
            "selected_type": context.get("selected_feature_type"),
            "editing_state": context.get("editing_state"),
            "module":        context.get("module"),
            "project_id":    context.get("project_id"),
        }

    def _layer_to_asset_type(self, layer_name: str) -> Optional[str]:
        """
        يحوّل اسم الطبقة إلى نوع أصل دلالي.
        يتحقق من تطابق جزئي (الاسم يحتوي على المفتاح أو العكس).
        """
        if not layer_name:
            return None
        ll = layer_name.lower().strip()
        for key, asset_type in self.LAYER_TO_ASSET_TYPE.items():
            k = key.lower()
            if k in ll or ll in k:
                return asset_type
        return None

    def _has_specific_asset_keyword(self, question: str) -> bool:
        """
        يتحقق إذا كان السؤال نفسه يذكر نوع أصل محدداً.
        إذا نعم → لا تطغى الطبقة الحالية على نية النص الصريح.
        """
        q = question.lower()
        return any(kw.lower() in q for kw in self.SPECIFIC_ASSET_KEYWORDS)

    def _detect_unmapped_domain(self, question_lower: str) -> Optional[str]:
        """Detect a recognizable domain keyword when no intent/tool mapping matched."""
        for domain, kws in self.DOMAIN_KEYWORDS.items():
            if any(kw.lower() in question_lower for kw in kws):
                return domain
        return None

    def _apply_context_hint(self, intent: Intent, context_hint: Dict[str, Any]) -> Intent:
        """
        Phase 3 — يُغني النية المكتشفة بمعلومات SياقGIS.

        القاعدة:
          إذا استعلام عن "assets" بشكل عام + طبقة نشطة محددة
          → ضبط asset_type من الطبقة (أولوية: selected_type > active_layer > أول visible)

        لا يُطبَّق إذا:
          - السؤال يذكر نوع أصل صريح ("مستشفى"، "مدارس"، ...)
          - query_type متخصص (hospital_list، hospital_beds، ...)
          - لا توجد معلومات طبقة في context
        """
        if not context_hint:
            return intent

        entities  = intent.entities
        target    = entities.get("target", "")
        qt        = entities.get("query_type", "")

        # ── CASE 1: استعلام عام عن "assets" بدون تحديد نوع ───────────────
        if (
            target == "assets"
            and "asset_type" not in entities
            and qt not in self.SPECIFIC_QUERY_TYPES
            and not self._has_specific_asset_keyword(entities.get("question", ""))
        ):
            asset_type = None
            source     = None

            # أولوية 1: selected_feature_type
            if context_hint.get("selected_type"):
                asset_type = context_hint["selected_type"]
                source     = "selected_feature_type"

            # أولوية 2: الطبقة النشطة
            elif context_hint.get("active_layer"):
                asset_type = self._layer_to_asset_type(context_hint["active_layer"])
                source     = "active_layer"

            # أولوية 3: أول طبقة مرئية قابلة للتعرف
            if not asset_type:
                for vl in context_hint.get("visible_types", []):
                    mapped = self._layer_to_asset_type(str(vl))
                    if mapped:
                        asset_type = mapped
                        source     = "visible_layers"
                        break

            if asset_type:
                entities["asset_type"] = asset_type
                entities.setdefault("query_type", "count")
                intent.metadata["context_enriched"]    = True
                intent.metadata["asset_type_source"]   = source
                logger.info(
                    f"🎯 [CONTEXT_HINT] Enriched: asset_type={asset_type} (from {source})"
                )

        # ── CASE 2: سؤال حالة/وضع دون هدف محدد + selected_feature_type ──
        elif (
            not target
            and context_hint.get("selected_type")
        ):
            entities["target"]     = "assets"
            entities["asset_type"] = context_hint["selected_type"]
            entities["query_type"] = "list"
            intent.metadata["context_enriched"]  = True
            intent.metadata["asset_type_source"] = "selected_feature_type"
            logger.info(
                f"🎯 [CONTEXT_HINT] Status query → asset_type={context_hint['selected_type']}"
            )

        # ── CASE 3: سؤال موظفين عام + الطبقة النشطة مستشفيات → hospital_staff ──
        # يمنع خلط "15 موظف إداري" مع "7050 موظف مستشفيات"
        _HOSPITAL_LAYER_HINTS = {"hospital", "مستشفى", "مستشفيات", "hospitals", "clinic", "medical", "طبي", "صحي"}
        _active_layer_lower = (context_hint.get("active_layer") or "").lower().strip()
        _is_hospital_layer = any(h in _active_layer_lower for h in _HOSPITAL_LAYER_HINTS)

        if (
            _is_hospital_layer
            and entities.get("target") == "employees"
            and not any(w in entities.get("question", "").lower() for w in ["إداري", "نظام", "admin", "الإدارة"])
        ):
            entities["target"]     = "assets"
            entities["query_type"] = "hospital_staff"
            intent.metadata["context_enriched"]    = True
            intent.metadata["rerouted_from"]        = "employees→hospital_staff"
            intent.metadata["active_layer"]         = _active_layer_lower
            logger.info(
                f"🔄 [CONTEXT_HINT] Rerouted employees→hospital_staff (layer={_active_layer_lower})"
            )

        return intent

    # ── End Phase 3 helpers ────────────────────────────────────────────────

    def _initialize_patterns(self) -> Dict[str, List[Dict[str, Any]]]:
        """تهيئة أنماط الكشف عن النوايا"""
        return {
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            # QUERY PATTERNS (استعلام) - ENHANCED with more Arabic patterns
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            IntentType.QUERY.value: [
                # ─── استعلام متعدد الوحدات — أولوية قصوى ───────────────────────
                {
                    "pattern": r"(مشاريع|projects).*(موظفين|employees|عمال)",
                    "confidence": 0.97,
                    "tools": ["get_all_projects", "get_all_employees"],
                    "entities": {"target": "multi:projects+employees"}
                },
                {
                    "pattern": r"(موظفين|employees).*(مشاريع|projects)",
                    "confidence": 0.97,
                    "tools": ["get_all_projects", "get_all_employees"],
                    "entities": {"target": "multi:projects+employees"}
                },
                {
                    "pattern": r"(مشروع|المشروع|projects?).*(صيانة|أوامر صيانة|maintenance).*(ميزانية|budget|مالية)",
                    "confidence": 0.98,
                    "tools": ["query_projects", "query_maintenance", "query_finance"],
                    "entities": {"target": "multi:projects+work_orders+finance"}
                },
                {
                    "pattern": r"(ميزانية|budget|مالية).*(صيانة|أوامر صيانة|maintenance).*(مشروع|projects?)",
                    "confidence": 0.98,
                    "tools": ["query_projects", "query_maintenance", "query_finance"],
                    "entities": {"target": "multi:projects+work_orders+finance"}
                },
                # ─────────────────────────────────────────────────────────────────

                # المشاريع (Projects)
                {
                    "pattern": r"(كم|عدد|شن|شنو|شنهو|how many|count).*(المشاريع|مشاريع|projects?)",
                    "confidence": 0.98,
                    "tools": ["query_projects"],
                    "entities": {"target": "projects", "query_type": "count"}
                },
                {
                    "pattern": r"(عدد|كم).*(مشاريع|project)",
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
                    "pattern": r"(مشاريع|projects?).*(في|داخل).*(طرابلس|tripoli)",
                    "confidence": 0.995,
                    "tools": ["gis_analysis", "query_projects"],
                    "entities": {"target": "multi:projects+gis", "query_type": "location"}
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
                
                # المستشفيات والمرافق الطبية (Hospitals / GIS facilities)
                # Catch "كم الاسرة" / "كم عدد الاسرة" (without diacritic/hamza)
                {
                    "pattern": r"(كم|عدد|مجموع).*(ال[او]سر[هة]|اسر[هة]|الاسرة|اسرة|أسرة|أسرّة|الاسره|سرير|سرر|beds?)",
                    "confidence": 0.99,
                    "tools": ["query_assets"],
                    "entities": {"target": "assets", "query_type": "hospital_beds"}
                },
                {
                    "pattern": r"(كم|عدد|مجموع|total|how many).*(أسرّة|أسرة|اسرة|الاسرة|سرير|سرر|beds?|الأسرّة)",
                    "confidence": 0.99,
                    "tools": ["query_assets"],
                    "entities": {"target": "assets", "query_type": "hospital_beds"}
                },
                {
                    "pattern": r"(مستشفى|مستشفيات|hospital|hospitals?).*(أسرّة|أسرة|اسرة|اسره|سرير|beds?|طاقة|capacity)",
                    "confidence": 0.99,
                    "tools": ["query_assets"],
                    "entities": {"target": "assets", "query_type": "hospital_beds"}
                },
                {
                    "pattern": r"(أسرّة|أسرة|اسرة|الاسرة|سرير|beds?).*(مستشفى|مستشفيات|hospital|الطبية|الصحية)",
                    "confidence": 0.99,
                    "tools": ["query_assets"],
                    "entities": {"target": "assets", "query_type": "hospital_beds"}
                },
                {
                    "pattern": r"(كم|عدد|مجموع|كمية).*(مستشفى|مستشفيات|hospital)",
                    "confidence": 0.98,
                    "tools": ["query_assets"],
                    "entities": {"target": "assets", "query_type": "hospital_list"}
                },
                {
                    "pattern": r"(اعرض|ورني|أعطني|list|show|وريني).*(مستشفيات|مستشفى|hospital)",
                    "confidence": 0.97,
                    "tools": ["query_assets"],
                    "entities": {"target": "assets", "query_type": "hospital_list"}
                },
                {
                    "pattern": r"(الطواقم الطبية|موظفي|طاقم|staff|عدد الموظفين).*(مستشفى|مستشفيات|hospital|الطبية)",
                    "confidence": 0.97,
                    "tools": ["query_assets"],
                    "entities": {"target": "assets", "query_type": "hospital_staff"}
                },
                {
                    "pattern": r"(مرضى|مرضي|patients?|زيارات).*(مستشفى|مستشفيات|hospital|الشهري)",
                    "confidence": 0.97,
                    "tools": ["query_assets"],
                    "entities": {"target": "assets", "query_type": "hospital_patients"}
                },
                {
                    "pattern": r"(مستشفى|مستشفيات|hospital|hospitals?)",
                    "confidence": 0.96,
                    "tools": ["query_assets"],
                    "entities": {"target": "assets", "query_type": "hospital_list"}
                },
                {
                    "pattern": r"(وين|أين|where).*(مضخة|pump|محطة\s*ضخ)",
                    "confidence": 0.98,
                    "tools": ["gis_analysis", "query_assets"],
                    "entities": {"target": "assets", "query_type": "location", "asset_type": "pump"}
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
                    "pattern": r"(أعطني|اعطني|أعطيني|اعطيني|وريني|show|list).*(الموظفين|موظفين|employees?)",
                    "confidence": 0.96,
                    "tools": ["get_all_employees"],
                    "entities": {"target": "employees", "query_type": "list"}
                },
                {
                    "pattern": r"(نبذة|ملخص|معلومات|احصائيات|إحصائيات|تقرير).*(الموظفين|موظفين|employees?)",
                    "confidence": 0.96,
                    "tools": ["get_all_employees"],
                    "entities": {"target": "employees", "query_type": "overview"}
                },
                {
                    "pattern": r"(الموظفين|موظفين|employees?).*(نبذة|ملخص|معلومات|احصائيات|تقرير)",
                    "confidence": 0.95,
                    "tools": ["get_all_employees"],
                    "entities": {"target": "employees", "query_type": "overview"}
                },
                {
                    "pattern": r"ما.*(الموظفين|موظفين|employees?)|(الموظفين|موظفين|employees?).*ما",
                    "confidence": 0.93,
                    "tools": ["get_all_employees"],
                    "entities": {"target": "employees", "query_type": "overview"}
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
                {
                    "pattern": r"(هل\s+هناك|يوجد|فيه|شن).*(أوامر\s*صيانة|امر\s*صيانة|work\s*orders?)",
                    "confidence": 0.96,
                    "tools": ["query_maintenance"],
                    "entities": {"target": "work_orders", "query_type": "count"}
                },

                # المالية (Finance)
                {
                    "pattern": r"(كم|عدد|شن|ما).*(الميزانية|ميزانية|budget|المصروفات|expenses)",
                    "confidence": 0.96,
                    "tools": ["query_finance"],
                    "entities": {"target": "finance", "query_type": "budget_summary"}
                },
                {
                    "pattern": r"(ميزانية|budget|مالية).*(المشروع|projects?|project)",
                    "confidence": 0.95,
                    "tools": ["query_finance"],
                    "entities": {"target": "finance", "query_type": "project_budget"}
                },

                # المراسلات (Correspondence)
                {
                    "pattern": r"(وارد|صادر|مراسلات|correspondence|letters?|memo)",
                    "confidence": 0.93,
                    "tools": ["query_correspondence"],
                    "entities": {"target": "correspondence", "query_type": "count"}
                },

                # العمليات (Operations)
                {
                    "pattern": r"(تشغيل|العمليات|operations|kpi|مؤشرات)",
                    "confidence": 0.92,
                    "tools": ["query_operations"],
                    "entities": {"target": "operations", "query_type": "summary"}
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

                # ─── PHASE 14D: Workspace Current-Layer Queries ───────────────
                # "ماذا يوجد في هذه الطبقة / الملف / هنا / المشروع"
                {
                    "pattern": r"(ماذا|ما الذي|ما\s+الذي|what('s|\s+is|\s+are)?)\s+(يوجد|موجود|في|هنا|بهذ|في\s+هذ|has|contain|exist|inside)",
                    "confidence": 0.91,
                    "tools": ["query_assets"],
                    "entities": {"target": "assets", "query_type": "list"}
                },
                # "يحتوي هذا الملف / هذه الطبقة"
                {
                    "pattern": r"(يحتوي|تحتوي|محتوى|محتويات|contents?)\s*(هذ|ال|على)?",
                    "confidence": 0.91,
                    "tools": ["query_assets"],
                    "entities": {"target": "assets", "query_type": "list"}
                },
                # "ما البيانات الموجودة" / "ما البيانات المتوفرة"
                {
                    "pattern": r"(ما\s+البيانات|ما\s+المعلومات|البيانات\s+الموجودة|البيانات\s+المتوفرة|what\s+data)",
                    "confidence": 0.91,
                    "tools": ["query_assets"],
                    "entities": {"target": "assets", "query_type": "list"}
                },
                # "اعرض البيانات" / "عرض الطبقة" / "أرني ما في الطبقة"
                {
                    "pattern": r"(اعرض|عرض|أرني|أعرض|show|display|وريني)\s*(البيانات|الطبقة|الملف|المحتوى|هنا|ما\s+في)?",
                    "confidence": 0.90,
                    "tools": ["query_assets"],
                    "entities": {"target": "assets", "query_type": "list"}
                },
                # "كم عدد المدارس / المساجد / المباني / النقاط / العناصر"
                {
                    "pattern": r"(كم|عدد|how many|count)\s+(المدارس|مدارس|المساجد|مساجد|المباني|مباني|النقاط|نقاط|العناصر|عناصر|الكائنات|schools?|mosques?|buildings?|points?|features?|elements?)",
                    "confidence": 0.97,
                    "tools": ["query_assets"],
                    "entities": {"target": "assets", "query_type": "count"}
                },
                # "كم عدد" + سياق طبقة (generic fallback) — معالجة لاحقاً بـ context enrichment
                {
                    "pattern": r"^(كم\s+عدد|عدد|كم\s+في|how many\s+in)\s+.{1,40}$",
                    "confidence": 0.88,
                    "tools": ["query_assets"],
                    "entities": {"target": "assets", "query_type": "count"}
                },
                # "ما هو محتوى هذا المشروع" / "ما في المشروع"
                {
                    "pattern": r"(في\s+المشروع|في\s+هذا\s+المشروع|في\s+هذه\s+الطبقة|in\s+this\s+(project|layer))",
                    "confidence": 0.90,
                    "tools": ["query_assets"],
                    "entities": {"target": "assets", "query_type": "list"}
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

            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            # PHASE POLICY-MEM: PROCEDURE / POLICY PATTERNS
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            IntentType.PROCEDURE.value: [
                # إجراءات / خطوات
                {
                    "pattern": r"(كيف|طريقة|خطوات|إجراء|إجراءات|ما هي خطوات|how to|procedure|steps)",
                    "confidence": 0.90,
                    "tools": ["policy_memory"],
                    "entities": {"procedure_query": True}
                },
                # متطلبات / وثائق
                {
                    "pattern": r"(ما هي|ما هو|ما\s+المطلوب|متطلبات|مستندات|وثائق|أوراق|"
                               r"requirements?|documents?|what.*need|what.*require)",
                    "confidence": 0.88,
                    "tools": ["policy_memory"],
                    "entities": {"procedure_query": True}
                },
                # تراخيص / تصاريح
                {
                    "pattern": r"(ترخيص|تصريح|رخصة|تراخيص|تصاريح|license|permit|approval)",
                    "confidence": 0.90,
                    "tools": ["policy_memory"],
                    "entities": {"procedure_query": True, "topic_hint": "ترخيص"}
                },
                # سياسة / لوائح / تعليمات
                {
                    "pattern": r"(سياسة|لائحة|تعليمات|اشتراطات|اشتراط|policy|regulation|"
                               r"instructions|criteria|conditions)",
                    "confidence": 0.87,
                    "tools": ["policy_memory"],
                    "entities": {"procedure_query": True}
                },
                # موافقات / صلاحيات إدارية
                {
                    "pattern": r"(موافقة|اعتماد|صلاحية|من يوافق|من يعتمد|approval process|"
                               r"who approves|authorized by)",
                    "confidence": 0.86,
                    "tools": ["policy_memory"],
                    "entities": {"procedure_query": True}
                },
                # رسوم / تكاليف رسمية
                {
                    "pattern": r"(رسوم|تكلفة|كم تكلف|fees?|cost|charges?|how much.*cost)",
                    "confidence": 0.83,
                    "tools": ["policy_memory"],
                    "entities": {"procedure_query": True, "topic_hint": "رسوم"}
                },
            ],
            
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            # PHASE 13: SPATIAL PATTERNS (مكانية / GIS)
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            IntentType.SPATIAL.value: [
                {
                    "pattern": r"(حرم|نطاق|دائرة|buffer)\s+(\d+)\s*(م|متر|meter|m|km|كيلو)?",
                    "confidence": 0.99,
                    "tools": ["spatial_buffer"],
                    "entities": {"operation": "buffer", "action": "buffer"}
                },
                {
                    "pattern": r"(ارسم|draw).*(حرم|نطاق|buffer|دائرة)",
                    "confidence": 0.98,
                    "tools": ["spatial_buffer"],
                    "entities": {"operation": "buffer", "action": "draw_buffer"}
                },
                {
                    "pattern": r"(ابحث|بحث|أقرب|قريب|nearby)\s+(\d+)\s*(م|متر|meter|m)?",
                    "confidence": 0.98,
                    "tools": ["spatial_nearby"],
                    "entities": {"operation": "nearby", "action": "nearby"}
                },
                {
                    "pattern": r"(أقرب|قريب|nearest|closest)\s+\w*(مستشفى|مدرسة|محطة|مبنى|مرفق|hospital|school|station)",
                    "confidence": 0.97,
                    "tools": ["spatial_nearby"],
                    "entities": {"operation": "nearby", "action": "nearest"}
                },
                {
                    "pattern": r"(داخل|within|تقاطع|intersect).*(المنطقة|الحدود|polygon|area)",
                    "confidence": 0.97,
                    "tools": ["spatial_intersect"],
                    "entities": {"operation": "intersect", "action": "intersect"}
                },
                {
                    "pattern": r"(كم|عدد).*(مبنى|عناصر|أصول|نقاط).*(داخل|within|حرم|نطاق)",
                    "confidence": 0.97,
                    "tools": ["spatial_count_within"],
                    "entities": {"operation": "count_within", "query_type": "count"}
                },
                {
                    "pattern": r"(أين|where|موقع|location).*(مستشفى|مدرسة|مبنى|طريق|hospital|school)",
                    "confidence": 0.95,
                    "tools": ["spatial_locate", "query_assets"],
                    "entities": {"operation": "locate", "query_type": "location"}
                },
                {
                    "pattern": r"(خريطة حرارية|heatmap|كثافة|density)",
                    "confidence": 0.95,
                    "tools": ["spatial_heatmap"],
                    "entities": {"operation": "heatmap", "action": "heatmap"}
                },
                {
                    "pattern": r"(تقاطع|overlap|تتقاطع).*(طبقات|layers?|مناطق)",
                    "confidence": 0.93,
                    "tools": ["spatial_intersect"],
                    "entities": {"operation": "layer_intersect"}
                },
            ],
            
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            # PHASE 13: DIGITAL TWIN / SIMULATION (توأم رقمي)
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            IntentType.TWIN.value: [
                {
                    "pattern": r"(صحة|health).*(البنية|الأصول|الشبكة|infrastructure|assets?)",
                    "confidence": 0.97,
                    "tools": ["digital_twin_health"],
                    "entities": {"operation": "health_check", "target": "infrastructure"}
                },
                {
                    "pattern": r"(محاكاة|simulation|simulate).*(تدفق|حركة|سيناريو|scenario)",
                    "confidence": 0.96,
                    "tools": ["simulation_engine"],
                    "entities": {"operation": "simulate"}
                },
                {
                    "pattern": r"(التوأم الرقمي|digital twin|twin)",
                    "confidence": 0.95,
                    "tools": ["digital_twin_health"],
                    "entities": {"operation": "twin_status"}
                },
                {
                    "pattern": r"(توقع|predict|تنبؤ|forecast).*(عطل|فشل|تدهور|failure|degradation)",
                    "confidence": 0.95,
                    "tools": ["digital_twin_health", "early_warning"],
                    "entities": {"operation": "predict_failure"}
                },
                # Phase 13B: Arabic direct patterns
                {
                    "pattern": r"(أعطني|اعرض|أريد|جلب|عرض).*(توأم|twin)",
                    "confidence": 0.95,
                    "tools": ["digital_twin_health"],
                    "entities": {"operation": "twin_status"}
                },
                {
                    "pattern": r"(أصول|منشآت).*(متدهورة|تالفة|حرجة|ضعيفة)",
                    "confidence": 0.96,
                    "tools": ["digital_twin_health"],
                    "entities": {"operation": "health_check", "target": "degraded_assets"}
                },
                {
                    "pattern": r"(هل.{0,3}توجد|هل.{0,3}هناك).*(أصول|منشآت).*(متدهورة|تالفة|خطرة|حرجة)",
                    "confidence": 0.95,
                    "tools": ["digital_twin_health"],
                    "entities": {"operation": "health_check", "target": "degraded_check"}
                },
                {
                    "pattern": r"(حالة|مستوى).*(البنية|الأصول|الشبكة|البنية التحتية)",
                    "confidence": 0.96,
                    "tools": ["digital_twin_health"],
                    "entities": {"operation": "health_check", "target": "infrastructure"}
                },
            ],
            
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            # PHASE 13: ANOMALY / RISK DETECTION (شذوذ ومخاطر)
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            IntentType.ANOMALY.value: [
                {
                    "pattern": r"(خطر|مخاطر|risk|risks?).*(هذه المنطقة|المشروع|الأصول|here|area)",
                    "confidence": 0.98,
                    "tools": ["risk_assessment", "early_warning"],
                    "entities": {"operation": "risk_analysis", "target": "area"}
                },
                {
                    "pattern": r"(هل هناك|هل يوجد|is there).*(خطر|مشكلة|شذوذ|risk|anomaly|problem)",
                    "confidence": 0.97,
                    "tools": ["risk_assessment", "early_warning"],
                    "entities": {"operation": "risk_check"}
                },
                {
                    "pattern": r"(إنذار|تحذير|alert|warning|early warning).*(مبكر|مخاطر)?",
                    "confidence": 0.96,
                    "tools": ["early_warning"],
                    "entities": {"operation": "early_warning"}
                },
                {
                    "pattern": r"(شذوذ|anomal|غير طبيعي|abnormal).*(بيانات|قراءات|data|readings?)",
                    "confidence": 0.95,
                    "tools": ["anomaly_detection", "early_warning"],
                    "entities": {"operation": "anomaly_detection"}
                },
                {
                    "pattern": r"(تقييم|assess|تحليل).*(مخاطر|risks?|أمان|safety)",
                    "confidence": 0.94,
                    "tools": ["risk_assessment"],
                    "entities": {"operation": "risk_assessment"}
                },
                # Phase 13B: Arabic direct patterns
                {
                    "pattern": r"(قائمة|أعطني|اعرض|أريد|جلب).*(تنبيهات|تحذيرات|إنذارات|alerts?|warnings?)",
                    "confidence": 0.97,
                    "tools": ["early_warning"],
                    "entities": {"operation": "early_warning"}
                },
                {
                    "pattern": r"(مستوى|درجة).*(الخطر|الخطورة|التحذير)",
                    "confidence": 0.97,
                    "tools": ["early_warning"],
                    "entities": {"operation": "risk_level_check"}
                },
                {
                    "pattern": r"(تنبيهات?|تحذيرات?|إنذارات?|مخاطر|مشاكل).*(نشطة|حالية|قائمة|active|current)",
                    "confidence": 0.96,
                    "tools": ["early_warning"],
                    "entities": {"operation": "active_alerts"}
                },
            ],

            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            # PHASE SAT-1: SATELLITE CORRIDOR INTELLIGENCE
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            "satellite": [
                {
                    "pattern": r"(قمر|فضائ|satellite|sentinel).*(ممر|مسار|تغيير|تحليل|corridor|change)",
                    "confidence": 0.97,
                    "tools": ["satellite_corridor"],
                    "entities": {"operation": "corridor_analysis"}
                },
                {
                    "pattern": r"(تحليل|كشف|detect).*(تغيير|تغير|change).*(ممر|مسار|منطقة|corridor|area)",
                    "confidence": 0.96,
                    "tools": ["satellite_corridor"],
                    "entities": {"operation": "corridor_change_detection"}
                },
                {
                    "pattern": r"(تاريخي|مقارنة|comparison|historical).*(صور|images?|satellite|قمر)",
                    "confidence": 0.95,
                    "tools": ["satellite_corridor"],
                    "entities": {"operation": "historical_comparison"}
                },
                {
                    "pattern": r"(satellite corridor|corridor analysis|تغيير فضائي|ممر قمر اصطناعي)",
                    "confidence": 0.98,
                    "tools": ["satellite_corridor"],
                    "entities": {"operation": "corridor_analysis"}
                },
            ],
        }
    
    def detect(self, question: str, context: Dict[str, Any] = None) -> Intent:
        """
        Phase 3: كشف النية — Context-Aware + Pattern + Keyword + LLM

        Flow:
        0. Context-driven status query check (Phase 3 — NEW)
        1. Fast pattern matching (ms-level)
        2. Keyword extraction (spatial/data/risk/twin)
        3. LLM classification fallback
        """
        logger.info(f"🎯 Detecting intent for: {question[:50]}...")

        context        = context or {}
        context_hint   = self._build_context_hint(context)
        question_lower = question.lower()

        # ── STAGE 0: Context-driven status/condition query (Phase 3) ──────
        # إذا يوجد selected_feature_type والسؤال قصير يسأل عن الحالة/الوضع
        # → يُحدد النوع من السياق فوراً دون الحاجة لمطابقة نمط
        if context_hint.get("selected_type"):
            status_keywords = [
                "حالة", "حاله", "وضع", "حالته", "حالتها",
                "وضعه", "وضعها", "status", "condition",
                "ما هو", "ما هي", "كيف", "هل",
            ]
            is_short_status_q = (
                len(question.strip()) < 30
                and any(kw in question_lower for kw in status_keywords)
            )
            if is_short_status_q:
                logger.info(
                    f"🎯 [STAGE_0] Short status query + selected_type={context_hint['selected_type']}"
                )
                intent = Intent(
                    intent_type=IntentType.QUERY,
                    confidence=0.92,
                    entities={
                        "target":     "assets",
                        "asset_type": context_hint["selected_type"],
                        "query_type": "list",
                        "question":   question,
                    },
                    suggested_tools=["query_assets"],
                    metadata={
                        "method":        "context_status",
                        "selected_type": context_hint["selected_type"],
                    },
                )
                return self._apply_context_hint(intent, context_hint)

        # ── STAGE 1: Fast pattern matching — best-confidence wins ──────
        best_match_intent = None
        best_match_conf   = 0.0
        for intent_type_str, patterns in self.patterns.items():
            for pattern_info in patterns:
                match = re.search(pattern_info["pattern"], question_lower, re.IGNORECASE)
                if match and pattern_info["confidence"] > best_match_conf:
                    best_match_conf = pattern_info["confidence"]
                    entities_with_q = {**pattern_info["entities"], "question": question}
                    best_match_intent = Intent(
                        intent_type=IntentType(intent_type_str),
                        confidence=pattern_info["confidence"],
                        entities=entities_with_q,
                        suggested_tools=pattern_info["tools"],
                        metadata={"match": match.group(0), "method": "pattern"},
                    )
        if best_match_intent is not None:
            logger.info(f"✅ [PATTERN] Best match: {best_match_intent.intent_type.value} (conf: {best_match_conf})")
            return self._apply_context_hint(best_match_intent, context_hint)

        # ── STAGE 2: Keyword extraction ───────────────────────────────
        intent = self._extract_from_keywords(question_lower)
        if intent.confidence > 0.6:
            logger.info(f"✅ [KEYWORD] Detected: {intent.intent_type.value} (conf: {intent.confidence})")
            intent.entities["question"] = question
            # Phase 3: enrich with context
            return self._apply_context_hint(intent, context_hint)

        # ── STAGE 3: LLM-powered classification fallback ──────────────
        logger.info(f"🧠 [LLM_CLASSIFY] Routing to LLM decision maker for: {question[:40]}")

        # ── STAGE 2.5: Layer-context workspace fallback ───────────────
        # If we still have UNKNOWN intent but the request comes from GIS workspace
        # with an active layer_id, treat generic queries as current-layer asset queries.
        _layer_id   = context.get("layer_id")
        _project_id = context.get("project_id")
        _layer_name = context.get("layer_name") or context.get("active_layer")
        if (_layer_id or _project_id) and _layer_name:
            _workspace_query_hints = [
                "كم", "عدد", "ما", "ماذا", "يحتوي", "يوجد", "موجود",
                "اعرض", "عرض", "أرني", "بيانات", "محتوى", "المحتوى",
                "show", "list", "what", "how many", "count", "display",
            ]
            if any(h in question_lower for h in _workspace_query_hints):
                _asset_type = self._layer_to_asset_type(_layer_name)
                _entities: Dict[str, Any] = {
                    "target": "assets",
                    "query_type": "list",
                    "question": question,
                }
                if _asset_type:
                    _entities["asset_type"] = _asset_type
                logger.info(
                    f"🎯 [STAGE_2.5] Layer-context fallback: layer={_layer_name} "
                    f"asset_type={_asset_type} project={_project_id}"
                )
                return Intent(
                    intent_type=IntentType.QUERY,
                    confidence=0.82,
                    entities=_entities,
                    suggested_tools=["query_assets"],
                    metadata={
                        "method":            "layer_context_fallback",
                        "layer_id":          _layer_id,
                        "layer_name":        _layer_name,
                        "context_enriched":  bool(_asset_type),
                        "asset_type_source": "active_layer_fallback",
                    },
                )
        # ─────────────────────────────────────────────────────────────
        _unmapped_domain = self._detect_unmapped_domain(question_lower)
        if _unmapped_domain:
            return Intent(
                intent_type=IntentType.UNKNOWN,
                confidence=0.75,
                entities={"question": question},
                suggested_tools=[],
                metadata={
                    "method": "domain_unmapped",
                    "unmapped_domain": _unmapped_domain,
                    "matched_keywords": [_unmapped_domain],
                },
            )

        intent = Intent(
            intent_type=IntentType.UNKNOWN,
            confidence=0.3,
            entities={"question": question},
            suggested_tools=["llm_decide"],
            metadata={"method": "llm_fallback", "needs_llm_routing": True},
        )
        # Phase 3: even UNKNOWN benefits from context enrichment
        return self._apply_context_hint(intent, context_hint)

    
    def _extract_from_keywords(self, question: str) -> Intent:
        """استخراج النية من الكلمات المفتاحية - ENHANCED"""
        
        # Count/Query keywords - محسّن للعربية
        query_keywords = [
            "كم", "عدد", "شن", "شنو", "شنهو",  # عربي ليبي
            "ما هي", "اعرض", "وريني", "أرني",  # عربي فصيح
            "how many", "count", "list", "show",  # إنجليزي
            # ─── إضافة: صيغ طلب المعلومات والنبذة ───
            "أعطني", "اعطني", "أعطيني", "اعطيني",  # صيغ الإعطاء (مع/بدون همزة)
            "نبذة", "ملخص", "معلومات", "احصائيات", "إحصائيات",  # طلب ملخص
            "تقرير", "بيانات", "ورني", "أظهر", "اظهر",  # طلب عرض
        ]
        
        has_query_keyword = any(kw in question for kw in query_keywords)
        
        if has_query_keyword:
            entities = {}
            tools = []
            confidence = 0.85  # ثقة معقولة

            # ─── استعلام متعدد الوحدات: اكتشاف أكثر من نوع بيانات في نفس السؤال ───
            _entity_hits = {
                "projects":  any(w in question for w in ["مشاريع", "مشروع", "projects"]),
                "employees": any(w in question for w in ["موظفين", "موظف", "employee"]),
                "assets":    any(w in question for w in ["أصول", "أصل", "asset", "معدات"]),
                "work_orders": any(w in question for w in ["اوامر", "أوامر", "صيانة", "work_order"]),
                "budget":    any(w in question for w in ["ميزانية", "مصروفات", "budget", "مالية"]),
            }
            _active_entities = [k for k, v in _entity_hits.items() if v]
            if len(_active_entities) >= 2:
                # multi-entity: map each entity to its tool
                _entity_tool_map = {
                    "projects":    "get_all_projects",
                    "employees":   "get_all_employees",
                    "assets":      "query_assets",
                    "work_orders": "query_maintenance",
                    "budget":      "query_finance",
                }
                tools = list(dict.fromkeys(
                    _entity_tool_map[e] for e in _active_entities
                    if e in _entity_tool_map
                ))
                entities["target"] = "multi:" + "+".join(_active_entities)
                confidence = 0.88
                logger.info(f"🔀 [INTENT] Multi-entity query detected: {_active_entities} → tools={tools}")
                return Intent(
                    intent_type=IntentType.QUERY,
                    confidence=confidence,
                    suggested_tools=tools,
                    entities=entities,
                    metadata={"method": "multi_entity_keyword"},
                )
            # ─── نهاية كتلة multi-entity ───

            # المشاريع (Projects) — only plural "مشاريع" to avoid matching "في المشروع" as context
            if any(word in question for word in ["مشاريع", "projects"]):
                # صيغ الإحصاء → query_projects (count) ؛ صيغ العرض/النبذة → get_all_projects (list)
                if any(w in question for w in ["كم", "عدد", "count", "how many"]):
                    tools.append("query_projects")
                    entities["target"] = "projects"
                    entities["query_type"] = "count"
                    confidence = 0.92
                else:
                    tools.append("get_all_projects")
                    entities["target"] = "projects"
                    confidence = 0.92

                # نشطة (Active)
                if any(word in question for word in ["نشط", "نشطة", "فعال", "فعالة", "active"]):
                    entities["status"] = "active"
                    confidence = 0.93
            
            # المستشفيات - أعلى أولوية قبل الأصول العامة (Hospitals - higher priority)
            elif any(word in question for word in ["مستشفى", "مستشفيات", "hospital", "hospitals",
                                                   "أسرّة", "أسرة", "اسرة", "الاسرة", "سرير", "سرر", "beds", "bed",
                                                   "مرضى", "patients", "منشآت صحية", "مرفق طبي"]):
                tools.append("query_assets")
                entities["target"] = "assets"
                confidence = 0.95
                # Detect sub-query type
                if any(w in question for w in ["أسرّة", "أسرة", "اسرة", "الاسرة", "سرير", "سرر", "beds", "bed", "طاقة", "capacity"]):
                    entities["query_type"] = "hospital_beds"
                elif any(w in question for w in ["مرضى", "patients", "زيارات"]):
                    entities["query_type"] = "hospital_patients"
                elif any(w in question for w in ["طاقم", "staff", "موظفي"]):
                    entities["query_type"] = "hospital_staff"
                else:
                    entities["query_type"] = "hospital_list"

            # موقع المضخة / assets location
            elif any(word in question for word in ["مضخة", "pump", "محطة ضخ"]) and any(
                word in question for word in ["وين", "أين", "where", "موقع", "location"]
            ):
                tools = ["gis_analysis", "query_assets"]
                entities["target"] = "assets"
                entities["query_type"] = "location"
                entities["asset_type"] = "pump"
                confidence = 0.95
            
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
            elif any(word in question for word in ["صيانة", "maintenance", "أوامر صيانة", "work order"]):
                tools.append("query_maintenance")
                entities["target"] = "maintenance"
                confidence = 0.88

            # المالية (Finance)
            elif any(word in question for word in ["ميزانية", "budget", "مالية", "مصروفات", "expenses"]):
                tools.append("query_finance")
                entities["target"] = "finance"
                entities["query_type"] = "budget_summary"
                confidence = 0.89

            # المراسلات (Correspondence)
            elif any(word in question for word in ["مراسلات", "وارد", "صادر", "correspondence", "letters"]):
                tools.append("query_correspondence")
                entities["target"] = "correspondence"
                confidence = 0.86

            # العمليات (Operations)
            elif any(word in question for word in ["العمليات", "تشغيل", "operations", "kpi", "مؤشرات"]):
                tools.append("query_operations")
                entities["target"] = "operations"
                confidence = 0.85
            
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
