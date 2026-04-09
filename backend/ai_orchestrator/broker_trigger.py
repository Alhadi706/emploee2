"""
broker_trigger.py
=================
Spatiotemporal Context Broker — Trigger Detector (Phase S9.1)

Determines whether a brain request requires enrichment from the
Spatiotemporal Context Broker before the orchestrator generates a response.

Design principles:
  - Deterministic, no LLM needed for detection
  - Multi-domain: works for corrosion, planning, SIC, municipality, etc.
  - Returns a richly annotated BrokerTrigger object (not a bool)
  - Never triggers for conversations, greetings, simple HR/finance queries

Trigger categories:
  AREA_CONTEXT     — polygon/AOI + any data request
  TEMPORAL_CONTEXT — request with date range or historical period
  DOMAIN_ENRICH    — domain (corrosion, planning) needing environmental context
  SCENE_EXPLAIN    — explain a satellite scene or SIC result
  NONE             — no broker needed
"""

import re
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


class TriggerCategory(Enum):
    NONE           = "none"
    AREA_CONTEXT   = "area_context"     # drawn polygon / AOI context request
    TEMPORAL_CONTEXT = "temporal"       # historical date range
    DOMAIN_ENRICH  = "domain_enrich"    # domain data + environmental enrichment
    SCENE_EXPLAIN  = "scene_explain"    # explain SIC scene / context summary


@dataclass
class BrokerTrigger:
    """
    Annotated decision: should the broker be called for this request?

    Fields are the raw material passed directly to broker_request_builder.
    """
    category:           TriggerCategory
    triggered:          bool

    # Signals extracted from request
    has_polygon:        bool = False
    has_scene_uid:      bool = False
    has_date_range:     bool = False
    has_project_id:     bool = False
    has_map_bounds:     bool = False

    # Extracted values (may be populated by detector)
    scene_uid:          Optional[str]  = None
    project_id:         Optional[str]  = None
    date_from:          Optional[str]  = None
    date_to:            Optional[str]  = None
    polygon:            Optional[list] = None   # raw coords if available
    map_bounds:         Optional[Dict] = None

    # Which context groups to request
    suggested_groups:   List[str] = field(default_factory=list)

    # Domain hint for the merge phase
    domain:             Optional[str]  = None   # corrosion / planning / municipality / sic

    # Explanation (logged + injected into brain metadata)
    reason:             str = "not triggered"

    @property
    def needs_broker(self) -> bool:
        return self.triggered

    def to_log_summary(self) -> str:
        return (
            f"category={self.category.value} "
            f"triggered={self.triggered} "
            f"polygon={self.has_polygon} "
            f"scene={self.scene_uid or '—'} "
            f"domain={self.domain or '—'} "
            f"reason={self.reason}"
        )


# ─── Keyword sets (Arabic + English) ──────────────────────────────────────────

_HISTORICAL_KW = {
    "تاريخي", "في السابق", "قبل سنوات", "قبل سنة", "منذ", "سنة", "عام",
    "خلال فترة", "خلال فترة", "بيانات قديمة", "تغير عبر الزمن",
    "مقارنة تاريخية", "تاريخ", "خلال", "خلف",
    "historical", "history", "past", "years ago", "temporal", "over time",
    "date range", "from to", "between", "period",
}

_AREA_KW = {
    "المنطقة", "هذه المنطقة", "المنطقة المحددة", "المنطقة المرسومة",
    "للمنطقة", "منطقة", "بالمنطقة", "الحيز", "المساحة", "النطاق",
    "الإطار", "الموقع الحالي",
    "حلّل المنطقة", "سياق المنطقة", "ما في المنطقة", "ما يوجد في",
    "area", "zone", "region", "drawn area", "polygon", "aoi",
    "analyze area", "area context", "what is in", "within",
}

_CORROSION_ENVIRON_KW = {
    "تآكل", "صدأ", "أنابيب", "تدهور", "رطوبة", "حرارة", "طقس",
    "مناخ", "درجة الحرارة", "هطول", "المطر", "التربة", "الملوحة",
    "corrosion", "rust", "pipeline", "moisture", "temperature",
    "climate", "rainfall", "humidity", "soil", "salinity",
}

_PLANNING_KW = {
    "تخطيط", "عمراني", "بنية تحتية", "توسع", "مشروع",
    "ممر", "محور", "حزام", "شبكة طرق", "مباني", "تكثف",
    "planning", "urban", "infrastructure", "expansion", "corridor",
    "roads", "buildings", "land use", "land cover",
}

_MUNICIPALITY_KW = {
    "بلدية", "حي", "خدمات", "مرافق", "نفايات", "مياه",
    "صرف", "كهرباء", "إنارة", "حدائق", "مساحات خضراء",
    "municipality", "district", "services", "utilities", "waste",
    "drainage", "green space", "parks",
}

_SIC_KW = {
    "فضائي", "مشهد", "صورة", "تحليل", "مشهد فضائي",
    "مركز الاستخبارات الفضائية", "NDVI", "ndwi", "مؤشر", "SIC",
    "اشرح النتيجة", "اشرح التحليل", "ماذا يعني", "ما معنى",
    "satellite", "scene", "image analysis", "indicator", "spectral",
    "sentinel", "explain result", "explain analysis",
}

_ENRICH_DOMAINS: List[Tuple[str, str, List[str]]] = [
    # (domain_name, keyword_set, suggested_broker_groups)
    ("corrosion",    _CORROSION_ENVIRON_KW, ["vegetation", "water", "thermal"]),
    ("planning",     _PLANNING_KW,          ["built_environment", "vegetation", "water"]),
    ("municipality", _MUNICIPALITY_KW,      ["built_environment", "vegetation", "water", "inferred_needs"]),
    ("sic",          _SIC_KW,               ["vegetation", "water", "built_environment", "thermal"]),
]


# ─── Date extraction ───────────────────────────────────────────────────────────

_YEAR_RE        = re.compile(r'\b(20\d{2})\b')
_DATE_RE        = re.compile(r'\b(\d{4}-\d{2}-\d{2})\b')
_YEAR_RANGE_RE  = re.compile(r'\b(20\d{2})\s*[-–]\s*(20\d{2})\b')

def _extract_date_range(question: str) -> Tuple[Optional[str], Optional[str]]:
    """Extract date_from / date_to from free-text question."""
    # Explicit date range: 2023-2025
    m = _YEAR_RANGE_RE.search(question)
    if m:
        return f"{m.group(1)}-01-01", f"{m.group(2)}-12-31"
    # Explicit ISO dates
    dates = _DATE_RE.findall(question)
    if len(dates) >= 2:
        return sorted(dates)[0], sorted(dates)[-1]
    if len(dates) == 1:
        return dates[0], None
    # Single year
    years = _YEAR_RE.findall(question)
    if years:
        y = min(int(y) for y in years)
        return f"{y}-01-01", f"{y}-12-31"
    return None, None


def _kw_hit(question_lower: str, kw_set: set) -> bool:
    return any(kw in question_lower for kw in kw_set)


# ─── Main detector ────────────────────────────────────────────────────────────

class BrokerTriggerDetector:
    """
    Stateless detector — call detect() per request.
    No LLM involved. Sub-millisecond.
    """

    def detect(
        self,
        question: str,
        context: Dict[str, Any],
    ) -> BrokerTrigger:
        """
        Determine whether this request should be enriched by the context broker.

        Priority order:
          1. Explicit scene_uid in context → SCENE_EXPLAIN
          2. Drawn polygon/AOI in context → AREA_CONTEXT
          3. Historical keywords in question → TEMPORAL_CONTEXT
          4. Area keywords + map_bounds → AREA_CONTEXT
          5. Domain enrichment keywords → DOMAIN_ENRICH
          6. Otherwise → NONE
        """
        q_lower = question.lower()
        ctx = context or {}

        # ── Extract available signals ──────────────────────────────────────
        scene_uid   = ctx.get("scene_uid") or ctx.get("selected_feature_id") \
                      if ctx.get("selected_feature_type") == "scene" else None
        # Try to get scene_uid from page context or explicit field
        if not scene_uid and ctx.get("page") in ("satellite-intelligence-center", "sic"):
            scene_uid = ctx.get("selected_feature_id")

        polygon     = ctx.get("drawn_polygon") or ctx.get("polygon") or ctx.get("aoi_polygon")
        project_id  = ctx.get("project_id")
        map_bounds  = ctx.get("map_bounds")
        date_from, date_to = _extract_date_range(question)

        has_polygon    = bool(polygon and len(polygon) >= 3)
        has_scene_uid  = bool(scene_uid)
        has_date_range = bool(date_from)
        has_project_id = bool(project_id)
        has_map_bounds = bool(map_bounds)

        # ── 1. Scene explain ───────────────────────────────────────────────
        if has_scene_uid and _kw_hit(q_lower, _SIC_KW | {"اشرح", "explain", "ما", "what", "لماذا", "why"}):
            return BrokerTrigger(
                category       = TriggerCategory.SCENE_EXPLAIN,
                triggered      = True,
                has_scene_uid  = True,
                scene_uid      = scene_uid,
                has_date_range = has_date_range,
                date_from      = date_from,
                date_to        = date_to,
                has_project_id = has_project_id,
                project_id     = project_id,
                has_polygon    = has_polygon,
                polygon        = polygon,
                suggested_groups = ["vegetation", "water", "built_environment", "thermal"],
                domain         = "sic",
                reason         = f"scene_uid={scene_uid} — scene explanation requested",
            )

        # ── 2. Drawn polygon / AOI ─────────────────────────────────────────
        if has_polygon and _kw_hit(q_lower, _AREA_KW | {"حلل", "اشرح", "ما", "analyze", "explain", "what", "ملخص", "تقرير", "وضع", "موجز"}):
            groups = self._groups_for_question(q_lower)
            return BrokerTrigger(
                category       = TriggerCategory.AREA_CONTEXT,
                triggered      = True,
                has_polygon    = True,
                polygon        = polygon,
                has_date_range = has_date_range,
                date_from      = date_from,
                date_to        = date_to,
                has_project_id = has_project_id,
                project_id     = project_id,
                has_scene_uid  = has_scene_uid,
                scene_uid      = scene_uid,
                suggested_groups = groups,
                domain         = self._infer_domain(q_lower),
                reason         = f"drawn polygon detected — area context requested",
            )

        # ── 3. Historical / temporal ───────────────────────────────────────
        if has_date_range and _kw_hit(q_lower, _HISTORICAL_KW):
            groups = self._groups_for_question(q_lower)
            domain = self._infer_domain(q_lower)
            return BrokerTrigger(
                category        = TriggerCategory.TEMPORAL_CONTEXT,
                triggered       = True,
                has_date_range  = True,
                date_from       = date_from,
                date_to         = date_to,
                has_project_id  = has_project_id,
                project_id      = project_id,
                has_polygon     = has_polygon,
                polygon         = polygon,
                has_map_bounds  = has_map_bounds,
                map_bounds      = map_bounds,
                suggested_groups = groups or ["vegetation", "water"],
                domain          = domain,
                reason          = f"temporal keywords + date range {date_from}→{date_to}",
            )

        # ── 4. Area keywords + map bounds ──────────────────────────────────
        if _kw_hit(q_lower, _AREA_KW) and has_map_bounds:
            groups = self._groups_for_question(q_lower)
            return BrokerTrigger(
                category       = TriggerCategory.AREA_CONTEXT,
                triggered      = True,
                has_map_bounds = True,
                map_bounds     = map_bounds,
                has_date_range = has_date_range,
                date_from      = date_from,
                date_to        = date_to,
                has_project_id = has_project_id,
                project_id     = project_id,
                suggested_groups = groups,
                domain         = self._infer_domain(q_lower),
                reason         = f"area keywords + map_bounds present",
            )

        # ── 5. Domain enrichment ───────────────────────────────────────────
        for domain_name, kw_set, groups in _ENRICH_DOMAINS:
            if _kw_hit(q_lower, kw_set) and (has_project_id or has_map_bounds or has_polygon):
                return BrokerTrigger(
                    category         = TriggerCategory.DOMAIN_ENRICH,
                    triggered        = True,
                    has_project_id   = has_project_id,
                    project_id       = project_id,
                    has_polygon      = has_polygon,
                    polygon          = polygon,
                    has_map_bounds   = has_map_bounds,
                    map_bounds       = map_bounds,
                    has_date_range   = has_date_range,
                    date_from        = date_from,
                    date_to          = date_to,
                    suggested_groups = groups,
                    domain           = domain_name,
                    reason           = f"domain={domain_name} keywords + spatial context available",
                )

        # ── 6. SIC page — always trigger if on SIC module ─────────────────
        module = ctx.get("module", "") or ""
        page   = ctx.get("page", "") or ""
        if "satellite" in module.lower() or "satellite" in page.lower() or "sic" in page.lower():
            if _kw_hit(q_lower, _SIC_KW | _AREA_KW | {"اشرح", "حلل", "explain", "analyze"}):
                return BrokerTrigger(
                    category         = TriggerCategory.SCENE_EXPLAIN,
                    triggered        = True,
                    has_scene_uid    = has_scene_uid,
                    scene_uid        = scene_uid,
                    has_project_id   = has_project_id,
                    project_id       = project_id,
                    suggested_groups = ["vegetation", "water", "built_environment", "thermal"],
                    domain           = "sic",
                    reason           = f"SIC module page — satellite query",
                )

        # ── No trigger ─────────────────────────────────────────────────────
        return BrokerTrigger(
            category   = TriggerCategory.NONE,
            triggered  = False,
            reason     = "no broker trigger signals found",
        )

    def _groups_for_question(self, q_lower: str) -> List[str]:
        """Suggest context groups based on question content."""
        groups = []
        if any(k in q_lower for k in ("نبات", "vegetation", "أشجار", "خضر", "ndvi", "زراعة")):
            groups.append("vegetation")
        if any(k in q_lower for k in ("مياه", "water", "فيضان", "صرف", "رطوبة", "ndwi")):
            groups.append("water")
        if any(k in q_lower for k in ("عمران", "مباني", "بنية", "طرق", "urban", "building", "road", "ndbi")):
            groups.append("built_environment")
        if any(k in q_lower for k in ("حرارة", "احتراق", "حريق", "thermal", "fire", "burn", "bai")):
            groups.append("thermal")
        if any(k in q_lower for k in ("احتياج", "نقص", "عجز", "need", "gap", "deficiency")):
            groups.append("inferred_needs")
        if not groups:
            groups = ["vegetation", "water", "built_environment"]
        return groups

    def _infer_domain(self, q_lower: str) -> Optional[str]:
        for domain_name, kw_set, _ in _ENRICH_DOMAINS:
            if _kw_hit(q_lower, kw_set):
                return domain_name
        return None


# ─── Module-level singleton ────────────────────────────────────────────────────

_detector: Optional[BrokerTriggerDetector] = None


def get_broker_trigger_detector() -> BrokerTriggerDetector:
    global _detector
    if _detector is None:
        _detector = BrokerTriggerDetector()
        logger.info("✅ BrokerTriggerDetector initialized (S9.1)")
    return _detector
