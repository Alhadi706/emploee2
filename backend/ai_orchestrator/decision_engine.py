"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Phase 10 — Grounded Decision Intelligence (Rule-Driven)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

CRITICAL DESIGN CONSTRAINTS:
  - NO LLM involvement in decision derivation
  - ALL decisions derived from actual execution results only
  - NO prediction, NO hallucination, NO invented metrics
  - Rules are explicit, deterministic, and explainable
  - LLM role: ONLY synthesize the main response from real data
    The decision struct is produced here, independently of LLM.

Pipeline position:
  orchestrator result
      → DecisionEngine.derive(result, context, intent_type, asset_type)
      → decision dict attached to result["decision"]
      → API response exposes result["decision"] as structured field

The LLM never sees the decision derivation logic.
The decision text is produced by deterministic rule templates (Arabic strings).

Rules implemented (explicit, ordered by specificity):
  R1 — selected_feature_id present     → focus on that asset
  R2 — alert data in result             → risk from actual alert count
  R3 — rows_count == 0 / no data        → low risk, guidance to expand
  R4 — spatial query result             → map-oriented recommendation
  R5a — sparse data (1–9 rows)          → noteworthy, verify completeness
  R5b — large dataset (> threshold)     → suggest narrowing query
  R6 — medium data (10–100 rows)        → standard review recommendation

غَيرُ LLM. لا تنبؤ. لا اختراع. البيانات الحقيقية فقط.

الإصدار: 1.0 — Phase 10
التاريخ: 2026-03-30
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import logging
from typing import Dict, Any, Optional, List

logger = logging.getLogger("brain.decision")

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Explicit thresholds — constants, not magic numbers
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

ALERT_HIGH_THRESHOLD = 5       # count ≥ this → risk_level = "high"
ALERT_MEDIUM_THRESHOLD = 1     # 1 ≤ count < 5 → risk_level = "medium"
SMALL_DATASET_THRESHOLD = 10   # rows_count < this (>0) → sparse data band
LARGE_DATASET_THRESHOLD = 100  # rows_count > this → recommend narrowing

# Sources that indicate spatial result
_SPATIAL_SOURCE_FRAGMENTS = ("spatial", "gis", "nearest", "polygon", "radius", "st_")

# Sources that indicate alert result
_ALERT_SOURCE_FRAGMENTS = ("alert", "warning", "early_warning", "risk")


class DecisionEngine:
    """
    محرك اشتقاق القرارات — قواعد صريحة، بيانات حقيقية فقط.

    Input:
        result      — raw orchestrator output dict
        context     — full NormalizedBrainRequest.context dict
        intent_type — detected intent string (from IntentEngine)
        asset_type  — detected asset type or None

    Output:
        {
            "insight":        str,   # ما الذي وجدته البيانات الفعلية
            "risk_level":     str,   # "low" | "medium" | "high"
            "recommendation": str,   # توصية مشتقة من البيانات
            "priority":       str,   # "low" | "medium" | "high"
            "basis":          list,  # أي حقول بيانات قادت هذا القرار
            "engine":         str,   # "rule_engine_v1" — يُثبت أنه ليس LLM
            "grounded":       bool,  # دائماً True — مشتق من بيانات حقيقية
        }

    القانون الأساسي: هذه الدالة NEVER تستدعي LLM.
    """

    def derive(
        self,
        result: Dict[str, Any],
        context: Dict[str, Any],
        intent_type: str = "unknown",
        asset_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        اشتق قراراً مستنداً إلى بيانات التنفيذ.

        الحقول المقروءة من result:
          - result.get("data")          — البيانات الخام من المحركات
          - result.get("rows_count")    — عدد الصفوف المُعادة
          - result.get("grounded")      — هل النتيجة مُعمَّدة؟
          - result.get("source")        — مصدر النتيجة
          - result.get("success")       — هل النتيجة ناجحة؟
          - result.get("map_actions")   — أوامر الخريطة (يدل على استعلام مكاني)
          - result.get("metadata")      — metadata الإضافية

        الحقول المقروءة من context:
          - selected_feature_id        — العنصر المحدد على الخريطة
          - site_id                    — الموقع الفيزيائي
          - map_bounds                 — حدود الخريطة المرئية
          - layer_id / active_layer    — الطبقة النشطة
        """
        # ── استخرج الحقول الأساسية ──────────────────────────────
        meta = result.get("metadata", {}) or {}
        raw_data = result.get("data", {}) or {}
        is_success = result.get("success", True)
        grounded = result.get("grounded", meta.get("grounded", False))
        source = result.get("source", meta.get("source", "unknown")) or "unknown"

        rows_count = (
            result.get("rows_count")
            or meta.get("rows_count")       # execution_engine stores here
            or meta.get("rows_returned")
            or self._infer_rows_count(raw_data)
        )

        # ── استخرج حقول السياق ────────────────────────────────────
        ctx = context or {}
        selected_feature_id = ctx.get("selected_feature_id")
        site_id = ctx.get("site_id")
        map_bounds = ctx.get("map_bounds")
        layer_id = ctx.get("layer_id") or ctx.get("active_layer")

        # ── حارس: تنفيذ فاشل أو غير معمَّد ──────────────────────
        if not is_success or not grounded:
            return self._build(
                insight="لم تسترجع المحركات بيانات معمَّدة قابلة للتحليل",
                risk_level="low",
                recommendation="تحقق من صحة الاستعلام أو توفر البيانات في قاعدة البيانات",
                priority="low",
                basis=["grounded=False" if not grounded else "success=False"],
            )

        # ━━━ تطبيق القواعد بترتيب الخصوصية ━━━━━━━━━━━━━━━━━━━━━━━

        # Q1: هل هناك عنصر محدد على الخريطة؟
        if selected_feature_id:
            return self._rule_selected_feature(
                raw_data, rows_count, selected_feature_id, source
            )

        # Q2: هل هناك بيانات تنبيهات؟
        alert_count = self._count_alerts(raw_data, source)
        if alert_count > 0:
            return self._rule_alerts(alert_count, source)

        # Q3: هل النتائج صفر؟
        if rows_count is not None and rows_count == 0:
            return self._rule_no_data(intent_type, asset_type, layer_id, map_bounds)

        # Q4: هل هو استعلام مكاني؟
        if self._is_spatial(source, result):
            return self._rule_spatial(rows_count, map_bounds)

        # Q5a: بيانات شحيحة (1 - SMALL_DATASET_THRESHOLD - 1)؟
        if isinstance(rows_count, int) and 0 < rows_count < SMALL_DATASET_THRESHOLD:
            return self._rule_sparse_data(rows_count, asset_type, intent_type)

        # Q5b: هل مجموعة البيانات كبيرة جداً؟
        if isinstance(rows_count, int) and rows_count > LARGE_DATASET_THRESHOLD:
            return self._rule_large_dataset(rows_count, asset_type)

        # Q6: بيانات متوسطة عادية — حالة عامة
        return self._rule_normal_data(rows_count, intent_type, asset_type, site_id)

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # القواعد — كل قاعدة تقرأ بيانات حقيقية وتُعيد decision محدداً
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    def _rule_selected_feature(
        self,
        data: Dict[str, Any],
        rows_count: Any,
        feature_id: str,
        source: str,
    ) -> Dict[str, Any]:
        """
        Q1 — القاعدة: عنصر محدد على الخريطة.
        القرار يتركز على ذلك العنصر حصراً.
        """
        basis = [f"selected_feature_id={feature_id}"]

        if rows_count == 0:
            return self._build(
                insight=f"لا توجد بيانات للعنصر المحدد: {feature_id}",
                risk_level="low",
                recommendation="تحقق من صحة معرف العنصر أو توفر بياناته في قاعدة البيانات",
                priority="low",
                basis=basis + ["rows_count=0"],
            )

        count_str = f"{rows_count} سجل" if isinstance(rows_count, int) else "سجلات"
        return self._build(
            insight=f"تم استرجاع {count_str} للعنصر المحدد: {feature_id}",
            risk_level="low",
            recommendation="راجع بيانات العنصر المحدد مباشرةً لاتخاذ القرار التشغيلي",
            priority="medium",
            basis=basis + [f"rows_count={rows_count}", f"source={source}"],
        )

    def _rule_alerts(
        self,
        alert_count: int,
        source: str,
    ) -> Dict[str, Any]:
        """
        Q2 — القاعدة: توجد بيانات تنبيهات في النتيجة.
        الخطر يُشتق من عدد التنبيهات الفعلي.
        """
        if alert_count >= ALERT_HIGH_THRESHOLD:
            return self._build(
                insight=f"رُصد {alert_count} تنبيهاً نشطاً — مستوى خطر مرتفع",
                risk_level="high",
                recommendation="إعطاء الأولوية الفورية لفحص المنطقة ومعالجة التنبيهات",
                priority="high",
                basis=[
                    f"alert_count={alert_count}",
                    f"threshold_high={ALERT_HIGH_THRESHOLD}",
                    f"source={source}",
                ],
            )
        # ALERT_MEDIUM_THRESHOLD <= alert_count < ALERT_HIGH_THRESHOLD
        return self._build(
            insight=f"رُصد {alert_count} تنبيه — مستوى خطر متوسط",
            risk_level="medium",
            recommendation="مراجعة التنبيهات وجدولة فحص في أقرب وقت ممكن",
            priority="medium",
            basis=[
                f"alert_count={alert_count}",
                f"threshold_medium={ALERT_MEDIUM_THRESHOLD}",
                f"source={source}",
            ],
        )

    def _rule_no_data(
        self,
        intent_type: str,
        asset_type: Optional[str],
        layer_id: Optional[str],
        map_bounds: Optional[Dict],
    ) -> Dict[str, Any]:
        """
        Q3 — القاعدة: لا نتائج مطابقة.
        """
        subject = asset_type or "السجلات المطلوبة"
        insight = f"لم يُعثر على {subject} مطابقة لهذا الاستعلام"

        if map_bounds:
            rec = "وسّع حدود منطقة البحث على الخريطة أو تحقق من الطبقة النشطة"
        elif layer_id:
            rec = f"تحقق من بيانات الطبقة: {layer_id} — قد تكون الطبقة فارغة أو غير مفلترة"
        else:
            rec = "تحقق من صحة البيانات أو وسّع معايير الاستعلام"

        return self._build(
            insight=insight,
            risk_level="low",
            recommendation=rec,
            priority="low",
            basis=["rows_count=0"],
        )

    def _rule_spatial(
        self,
        rows_count: Any,
        map_bounds: Optional[Dict],
    ) -> Dict[str, Any]:
        """
        Q4 — القاعدة: نتيجة استعلام مكاني.
        """
        count_str = f"{rows_count} عنصر" if isinstance(rows_count, int) else "عناصر"
        insight = f"استعلام مكاني: تم تحديد {count_str} ضمن النطاق المكاني"
        if map_bounds:
            rec = "راجع النتائج على الخريطة ضمن الحدود المرئية الحالية"
        else:
            rec = "راجع النتائج المكانية على الخريطة"

        return self._build(
            insight=insight,
            risk_level="low",
            recommendation=rec,
            priority="medium",
            basis=[f"source=spatial", f"rows_count={rows_count}", "map_actions_present"],
        )

    def _rule_sparse_data(
        self,
        rows_count: int,
        asset_type: Optional[str],
        intent_type: str,
    ) -> Dict[str, Any]:
        """
        Q5a — القاعدة: بيانات شحيحة (1 إلى SMALL_DATASET_THRESHOLD - 1 سجل).
        قد تكون النتيجة غير مكتملة أو تعكس استعلاماً مقيَّداً جداً.
        """
        subject = asset_type or "سجل"
        return self._build(
            insight=f"استُرجع {rows_count} {subject} فقط — نتيجة شحيحة",
            risk_level="low",
            recommendation="تحقق من صحة الفلاتر المطبَّقة — قد تكون القيود دقيقة جداً",
            priority="low",
            basis=[
                f"rows_count={rows_count}",
                f"small_dataset_threshold={SMALL_DATASET_THRESHOLD}",
                f"intent={intent_type}",
            ],
        )

    def _rule_large_dataset(
        self,
        rows_count: int,
        asset_type: Optional[str],
    ) -> Dict[str, Any]:
        """
        Q5b — القاعدة: مجموعة بيانات كبيرة (> LARGE_DATASET_THRESHOLD).
        """
        subject = asset_type or "سجل"
        return self._build(
            insight=f"استُرجع {rows_count} {subject} — مجموعة بيانات ضخمة",
            risk_level="low",
            recommendation="يُنصح بتضييق نطاق الاستعلام بفلتر إضافي للحصول على رؤية أدق",
            priority="low",
            basis=[
                f"rows_count={rows_count}",
                f"large_dataset_threshold={LARGE_DATASET_THRESHOLD}",
            ],
        )

    def _rule_normal_data(
        self,
        rows_count: Any,
        intent_type: str,
        asset_type: Optional[str],
        site_id: Optional[str],
    ) -> Dict[str, Any]:
        """
        Q6 — القاعدة: بيانات عادية مع نتائج.
        """
        subject = asset_type or "سجل"
        if isinstance(rows_count, int):
            count_val = str(rows_count)
            insight = f"تم استرجاع {count_val} {subject} — البيانات متاحة للمراجعة"
        else:
            insight = "تم استرجاع البيانات — متاحة للمراجعة"

        if site_id:
            rec = f"البيانات مقيّدة بالموقع: {site_id} — راجع السياق قبل اتخاذ القرار"
        else:
            rec = "راجع البيانات واتخذ قراراً مستنداً إلى الأرقام الفعلية"

        return self._build(
            insight=insight,
            risk_level="low",
            recommendation=rec,
            priority="low",
            basis=[f"rows_count={rows_count}", f"intent={intent_type}"],
        )

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # المساعدات
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    def _build(
        self,
        insight: str,
        risk_level: str,
        recommendation: str,
        priority: str,
        basis: List[str],
    ) -> Dict[str, Any]:
        """بناء dict القرار المعياري."""
        return {
            "insight":        insight,
            "risk_level":     risk_level,     # "low" | "medium" | "high"
            "recommendation": recommendation,
            "priority":       priority,        # "low" | "medium" | "high"
            "basis":          basis,           # ما الذي قاد هذا القرار
            "engine":         "rule_engine_v1",# دليل أنه لا LLM هنا
            "grounded":       True,            # دائماً True — مشتق من بيانات حقيقية
        }

    def _infer_rows_count(self, data: Dict[str, Any]) -> Optional[int]:
        """استنتج عدد الصفوف من dict البيانات عندما لا يكون مصرحاً به."""
        # حقول العد المباشرة
        for key in ("count", "total", "total_count", "rows_count", "num_results",
                    "total_records", "asset_count"):
            v = data.get(key)
            if isinstance(v, (int, float)):
                return int(v)

        # قوائم البيانات
        for key in ("assets", "projects", "alerts", "results", "records",
                    "items", "features", "rows"):
            v = data.get(key)
            if isinstance(v, list):
                return len(v)

        # مستوى واحد تحت
        for child in data.values():
            if not isinstance(child, dict):
                continue
            for key in ("count", "total", "rows_count"):
                v = child.get(key)
                if isinstance(v, (int, float)):
                    return int(v)
            for key in ("results", "items", "records", "assets"):
                v = child.get(key)
                if isinstance(v, list):
                    return len(v)

        return None

    def _count_alerts(self, data: Dict[str, Any], source: str) -> int:
        """احسب عدد التنبيهات من بيانات النتيجة."""
        # حقول العد المباشرة
        for key in ("alert_count", "alerts_count", "total_alerts",
                    "active_alerts_count", "warning_count"):
            v = data.get(key)
            if isinstance(v, (int, float)):
                return int(v)

        # قوائم التنبيهات
        for key in ("alerts", "active_alerts", "warnings", "risk_alerts"):
            v = data.get(key)
            if isinstance(v, list):
                return len(v)

        # مستوى واحد تحت
        for child in data.values():
            if not isinstance(child, dict):
                continue
            for key in ("alert_count", "alerts_count", "active_alerts_count"):
                v = child.get(key)
                if isinstance(v, (int, float)):
                    return int(v)
            for key in ("alerts", "warnings", "active_alerts"):
                v = child.get(key)
                if isinstance(v, list):
                    return len(v)

        return 0

    def _is_spatial(self, source: str, result: Dict[str, Any]) -> bool:
        """هل النتيجة من محرك مكاني؟"""
        src_lower = (source or "").lower()
        if any(frag in src_lower for frag in _SPATIAL_SOURCE_FRAGMENTS):
            return True
        # وجود map_actions يدل على استعلام مكاني
        if result.get("map_actions"):
            return True
        return False


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Singleton — لا حاجة لإنشاء instance جديد في كل طلب
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

_decision_engine: Optional[DecisionEngine] = None


def get_decision_engine() -> DecisionEngine:
    """أعد الـ singleton — آمن للاستخدام المتزامن (لا state قابل للتغيير)."""
    global _decision_engine
    if _decision_engine is None:
        _decision_engine = DecisionEngine()
        logger.info("🧩 [DECISION_ENGINE] Phase 10 rule engine initialized")
    return _decision_engine
