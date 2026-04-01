"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Phase 11B — Controlled Scenario Simulation Engine
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

CRITICAL DESIGN CONSTRAINTS:
  - NO LLM involvement in scenario derivation
  - ALL scenarios derived from grounded execution + decision + prediction ONLY
  - NO ML, NO statistical forecasting, NO invented outcomes
  - NO broad arbitrary simulation — only 4 explicit scenario types
  - Returns None / "insufficient_basis" when data is missing
  - LLM may ONLY phrase an already-derived scenario in natural Arabic

Supported scenario types (ONLY these 4):
  S1 — Alert Escalation:
        alerts present in decision basis (risk=medium|high)
        → derive likely risk/priority change if alerts increase
  S2 — Scope Expansion:
        map_bounds present + low result count
        → derive expected result volume change if search area expands
  S3 — Selected Asset Worsening:
        selected_feature_id present + decision risk already elevated
        → derive priority escalation if that asset condition worsens
  S4 — No-Change / Stable:
        prediction.trend == "stable" AND prediction.grounded == True
        → derive continuity / absence of imminent escalation

Safety:
  If data is insufficient for any scenario:
  → returns {"scenario": "insufficient_basis", "grounded": False, ...}
  NEVER invents outcome from thin air.

Pipeline position:
  brain_gateway_internal:
      orchestrator result
          → DecisionEngine.derive()          (Phase 10)
          → TrendEngine.derive_async()       (Phase 11A)
          → ScenarioEngine.derive()          (Phase 11B — this file)  ← NEW
          → result["simulation"] attached
          → API exposes result["simulation"]

Schema of simulation output:
  {
    "scenario":           str,   # "alert_escalation" | "scope_expansion" |
                                 # "asset_worsening" | "no_change" |
                                 # "insufficient_basis"
    "expected_effect":    str,   # Arabic description of likely outcome
    "risk_shift":         str,   # "escalating" | "stable" | "de_escalating" | "unknown"
    "recommended_action": str,   # Arabic recommended action
    "basis":              list,  # which grounded inputs triggered this rule
    "engine":             str,   # "scenario_engine_v1"
    "grounded":           bool,  # True only when real data drove the scenario
  }

الإصدار: 1.0 — Phase 11B
التاريخ: 2026-03-30
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger("brain.scenario")

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Configuration constants — explicit, not magic numbers
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SCOPE_EXPANSION_THRESHOLD = 10     # rows_count < this with map_bounds → scope expansion scenario
ALERT_RISK_LEVELS = {"medium", "high"}  # decision risk levels that indicate active alerts
RISK_ESCALATION_MAP = {
    "low":    "medium",
    "medium": "high",
    "high":   "critical",  # beyond current top
}
PRIORITY_ESCALATION_MAP = {
    "low":    "medium",
    "medium": "high",
    "high":   "urgent",
}

# Arabic labels for risk levels
RISK_LABEL_AR = {
    "low":      "منخفض",
    "medium":   "متوسط",
    "high":     "عالٍ",
    "critical": "حرج",
    "urgent":   "عاجل",
}


class ScenarioEngine:
    """
    محرك السيناريوهات المضبوطة — Phase 11B

    يشتق سيناريوهات مستندة إلى بيانات حقيقية فقط.
    لا تنبؤ بالأرقام. لا اختراع. لا نماذج لغوية.
    لا ذكاء اصطناعي في منطق الاشتقاق.
    """

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # Public API
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    def derive(
        self,
        exec_result: Dict[str, Any],
        decision: Optional[Dict[str, Any]],
        prediction: Optional[Dict[str, Any]],
        context: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        """
        اشتق سيناريو مضبوطاً من المدخلات المعمَّدة الحالية.

        Parameters
        ----------
        exec_result : نتيجة تنفيذ المنسق (grounded)
        decision    : قرار Phase 10 (risk_level, priority, basis, ...)
        prediction  : توقع Phase 11A (trend, confidence, grounded, ...)
        context     : سياق الطلب الكامل (project_id, map_bounds, selected_feature_id, ...)

        Returns
        -------
        Dict or None
            قاموس السيناريو إن وُجد أساس بياني كافٍ، أو None.
            "insufficient_basis" يُعاد عند وجود السياق لكن دون بيانات كافية.
        """
        ctx = context or {}
        dec = decision or {}
        pred = prediction or {}

        # ── استخرج الحقول الأساسية من نتيجة التنفيذ ───────────────
        exec_meta     = exec_result.get("metadata", {}) or {}
        is_grounded   = exec_result.get("grounded", exec_meta.get("grounded", False))
        rows_count    = (
            exec_result.get("rows_count")
            or exec_meta.get("rows_count")
            or exec_meta.get("rows_returned")
            or self._infer_rows_count(exec_result.get("data"))
        )

        # ── حقول القرار ──────────────────────────────────────────────
        dec_risk     = dec.get("risk_level", "low") or "low"
        dec_priority = dec.get("priority", "low") or "low"
        dec_basis    = dec.get("basis", []) or []
        dec_grounded = dec.get("grounded", False)

        # ── حقول السياق ──────────────────────────────────────────────
        selected_feature_id = ctx.get("selected_feature_id")
        map_bounds          = ctx.get("map_bounds")

        # ━━━ فاحص الشرط الأساسي: هل هناك أساس بياني على الإطلاق؟ ━━━
        # PHASE 14D FIX: map_bounds alone is NOT sufficient basis for a scenario.
        # A scenario requires REAL grounded data (actual SQL/GIS rows returned).
        # Without this guard, any GIS workspace request with map_bounds triggers
        # a spurious "scope_expansion" scenario even when no data was fetched.
        has_any_basis = (
            (dec_grounded and dec_risk != "low")
            or (is_grounded and isinstance(rows_count, int) and rows_count > 0)
            or selected_feature_id
            or (pred.get("grounded") and pred.get("trend") == "stable")
            # NOTE: map_bounds alone intentionally excluded — it is always present
            # in GIS workspace requests and does NOT indicate real data retrieval.
        )
        if not has_any_basis:
            logger.debug("[SCENARIO] insufficient_basis: no grounded signals found")
            return self._build(
                scenario="insufficient_basis",
                expected_effect="لا تتوفر بيانات معمَّدة كافية لاشتقاق سيناريو موثوق",
                risk_shift="unknown",
                recommended_action="احرص على توفر بيانات مشروع وسياق محدد قبل تحليل السيناريوهات",
                basis=["no_grounded_signals"],
                grounded=False,
            )

        # ━━━ تطبيق القواعد بترتيب الخصوصية ━━━━━━━━━━━━━━━━━━━━━━━

        # S1 — Alert Escalation: هل يوجد خطر تنبيهات حقيقي؟
        alert_in_basis = any(
            "alert" in b.lower() for b in dec_basis
        )
        if alert_in_basis and dec_risk in ALERT_RISK_LEVELS:
            return self._scenario_alert_escalation(dec_risk, dec_priority, dec_basis)

        # S3 — Selected Asset Worsening: عنصر محدد + خطر مرتفع
        # (أولوية أعلى من S2 لأنه أكثر تحديداً)
        if selected_feature_id and dec_risk in ALERT_RISK_LEVELS:
            return self._scenario_asset_worsening(
                selected_feature_id, dec_risk, dec_priority, dec_basis
            )

        # S2 — Scope Expansion: حدود خريطة + نتائج قليلة + تم الاسترجاع فعلاً
        # PHASE 14D FIX: requires is_grounded=True — scope expansion only makes sense
        # when we DID execute a query and got sparse results, NOT when SQL was skipped.
        if (
            map_bounds
            and is_grounded
            and isinstance(rows_count, int)
            and rows_count < SCOPE_EXPANSION_THRESHOLD
        ):
            return self._scenario_scope_expansion(rows_count, map_bounds, dec_basis)

        # S4 — No-Change / Stable: اتجاه مستقر معمَّد
        if pred.get("grounded") and pred.get("trend") == "stable":
            return self._scenario_no_change(pred, dec_risk, dec_basis)

        # لم تُطابق أي قاعدة — لا سيناريو كافٍ
        logger.debug(
            f"[SCENARIO] no rule matched — risk={dec_risk} rows_count={rows_count} "
            f"selected_feature={selected_feature_id} map_bounds={'yes' if map_bounds else 'no'} "
            f"trend={pred.get('trend')}"
        )
        return None

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # S1 — Alert Escalation
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    def _scenario_alert_escalation(
        self,
        current_risk: str,
        current_priority: str,
        basis: List[str],
    ) -> Dict[str, Any]:
        """
        S1 — قاعدة: توجد تنبيهات نشطة (risk=medium|high في decision).
        السيناريو: إذا ازدادت التنبيهات → ماذا يحدث؟
        الإجابة: تصعيد محتمل إلى المستوى التالي.
        """
        next_risk     = RISK_ESCALATION_MAP.get(current_risk, "high")
        next_priority = PRIORITY_ESCALATION_MAP.get(current_priority, "high")
        next_risk_ar     = RISK_LABEL_AR.get(next_risk, next_risk)
        current_risk_ar  = RISK_LABEL_AR.get(current_risk, current_risk)

        return self._build(
            scenario="alert_escalation",
            expected_effect=(
                f"إذا ازدادت التنبيهات الحالية، فمن المرجح أن تنتقل درجة الخطورة "
                f"من '{current_risk_ar}' إلى '{next_risk_ar}'، مما يستدعي التدخل الفوري."
            ),
            risk_shift="escalating",
            recommended_action=(
                f"راجع التنبيهات النشطة حالاً وأبلغ الجهة المعنية قبل أن تتحول الأولوية "
                f"إلى '{RISK_LABEL_AR.get(next_priority, next_priority)}'."
            ),
            basis=basis + [f"current_risk={current_risk}", f"projected_risk={next_risk}"],
            grounded=True,
        )

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # S2 — Scope Expansion
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    def _scenario_scope_expansion(
        self,
        rows_count: int,
        map_bounds: Dict[str, Any],
        basis: List[str],
    ) -> Dict[str, Any]:
        """
        S2 — قاعدة: حدود خريطة محددة + نتائج قليلة (< SCOPE_EXPANSION_THRESHOLD).
        السيناريو: إذا اتسع نطاق البحث → ماذا يحدث؟
        الإجابة: من المرجح ظهور نتائج إضافية وزيادة الغموض.
        """
        bounds_desc = self._describe_bounds(map_bounds)
        count_str   = f"{rows_count} نتيجة" if rows_count > 0 else "لا نتائج"

        return self._build(
            scenario="scope_expansion",
            expected_effect=(
                f"النطاق الجغرافي الحالي ({bounds_desc}) أعطى {count_str} فقط. "
                f"توسيع النطاق سيكشف نتائج إضافية غير مؤكدة ويزيد الغموض في القرار."
            ),
            risk_shift="unknown",
            recommended_action=(
                "ضيِّق نطاق البحث أو أضف فلترة إضافية (نوع الأصل، المشروع) "
                "لضمان جودة النتائج قبل توسيع المنطقة الجغرافية."
            ),
            basis=basis + [
                f"rows_count={rows_count}",
                f"scope_expansion_threshold={SCOPE_EXPANSION_THRESHOLD}",
                "map_bounds_present=True",
            ],
            grounded=True,
        )

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # S3 — Selected Asset Worsening
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    def _scenario_asset_worsening(
        self,
        feature_id: str,
        current_risk: str,
        current_priority: str,
        basis: List[str],
    ) -> Dict[str, Any]:
        """
        S3 — قاعدة: عنصر محدد على الخريطة + درجة خطر مرتفعة في decision.
        السيناريو: إذا تدهور وضع هذا الأصل → ماذا يحدث؟
        الإجابة: تصعيد حتمي في الأولوية.
        """
        next_risk     = RISK_ESCALATION_MAP.get(current_risk, "high")
        next_priority = PRIORITY_ESCALATION_MAP.get(current_priority, "high")
        next_risk_ar     = RISK_LABEL_AR.get(next_risk, next_risk)
        current_risk_ar  = RISK_LABEL_AR.get(current_risk, current_risk)
        next_priority_ar = RISK_LABEL_AR.get(next_priority, next_priority)

        return self._build(
            scenario="asset_worsening",
            expected_effect=(
                f"العنصر '{feature_id}' يحمل خطورة '{current_risk_ar}' حالياً. "
                f"إذا تدهور وضعه، ستنتقل الخطورة إلى '{next_risk_ar}' "
                f"وستتصاعد الأولوية إلى '{next_priority_ar}'."
            ),
            risk_shift="escalating",
            recommended_action=(
                f"افتح أمر عمل لهذا العنصر أو أجرِ فحصاً ميدانياً فورياً "
                f"قبل أن تصل الحالة إلى مستوى '{next_risk_ar}'."
            ),
            basis=basis + [
                f"selected_feature_id={feature_id}",
                f"current_risk={current_risk}",
                f"projected_risk={next_risk}",
            ],
            grounded=True,
        )

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # S4 — No-Change / Stable
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    def _scenario_no_change(
        self,
        pred: Dict[str, Any],
        current_risk: str,
        basis: List[str],
    ) -> Dict[str, Any]:
        """
        S4 — قاعدة: prediction.trend == "stable" AND grounded.
        السيناريو: إذا استمرت الحالة الراهنة دون تغيير → ماذا يحدث؟
        الإجابة: لا تصعيد متوقع خلال النافذة الزمنية الحالية.
        """
        confidence_ar = {
            "high":   "عالية",
            "medium": "متوسطة",
            "low":    "منخفضة",
        }.get(pred.get("confidence", "low"), "منخفضة")
        current_risk_ar = RISK_LABEL_AR.get(current_risk, current_risk)

        return self._build(
            scenario="no_change",
            expected_effect=(
                f"بناءً على الاتجاه التاريخي المستقر (ثقة: {confidence_ar})، "
                f"إذا بقيت الحالة الراهنة دون تغيير، لا يُتوقع تصعيد فوري "
                f"عن مستوى الخطورة الحالي '{current_risk_ar}'."
            ),
            risk_shift="stable",
            recommended_action=(
                "واصل الرصد الدوري وفق الجدول الحالي. "
                "الاستقرار الموثَّق لا يعني الإهمال — راجع في حال ظهر تنبيه جديد."
            ),
            basis=basis + [
                f"prediction_trend=stable",
                f"prediction_grounded=True",
                f"prediction_confidence={pred.get('confidence', 'low')}",
                f"current_risk={current_risk}",
            ],
            grounded=True,
        )

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # مساعدات داخلية
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    @staticmethod
    def _build(
        scenario: str,
        expected_effect: str,
        risk_shift: str,
        recommended_action: str,
        basis: List[str],
        grounded: bool,
    ) -> Dict[str, Any]:
        return {
            "scenario":           scenario,
            "expected_effect":    expected_effect,
            "risk_shift":         risk_shift,
            "recommended_action": recommended_action,
            "basis":              basis,
            "engine":             "scenario_engine_v1",
            "grounded":           grounded,
        }

    @staticmethod
    def _infer_rows_count(data: Any) -> Optional[int]:
        """استنتاج عدد الصفوف من بيانات متنوعة الشكل."""
        if data is None:
            return None
        if isinstance(data, list):
            return len(data)
        if isinstance(data, dict):
            for key in ("count", "total", "rows_count", "rows_returned"):
                v = data.get(key)
                if isinstance(v, int):
                    return v
            return 0
        return None

    @staticmethod
    def _describe_bounds(bounds: Dict[str, Any]) -> str:
        """وصف مختصر لحدود الخريطة."""
        if not bounds:
            return "غير محدد"
        n = bounds.get("north", "?")
        s = bounds.get("south", "?")
        e = bounds.get("east", "?")
        w = bounds.get("west", "?")
        try:
            lat_span = round(float(n) - float(s), 3)
            lon_span = round(float(e) - float(w), 3)
            return f"ΔLat={lat_span}° × ΔLon={lon_span}°"
        except (TypeError, ValueError):
            return f"N={n} S={s} E={e} W={w}"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Singleton factory — matches pattern of decision_engine / trend_engine
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

_SCENARIO_ENGINE: Optional[ScenarioEngine] = None


def get_scenario_engine() -> ScenarioEngine:
    global _SCENARIO_ENGINE
    if _SCENARIO_ENGINE is None:
        _SCENARIO_ENGINE = ScenarioEngine()
        logger.info("🎬 [SCENARIO_ENGINE] ScenarioEngine initialised (scenario_engine_v1)")
    return _SCENARIO_ENGINE
