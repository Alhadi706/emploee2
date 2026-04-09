"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Phase 15 — Structured Analytical Report Composer
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

موقع الطبقة في المسار:
  brain_gateway_internal:
      orchestrator.process()          (execution)
      decision_engine.derive()        (Phase 10)
      trend_engine.derive_async()     (Phase 11A)
      scenario_engine.derive()        (Phase 11B)
      → ReportComposer.compose()      (Phase 15 — هذا الملف)
      → result["report"] مُرفَق

القانون الأساسي:
  - لا يُولِّد بيانات جديدة — يُركِّب فقط ما جاء من المحركات
  - LLM دوره: صياغة لغوية لأقسام النص فقط
  - كل رقم في التقرير مشتق من grounded execution أو decision أو prediction
  - لا hallucination: إذا غابت البيانات → قسم يُكتب "لا توجد بيانات كافية"

وضعا التقرير:
  short   — الوضع الافتراضي: إجابة مختصرة (تُكتب response العادية)
  detailed — عند طلب "تقرير" أو "تحليل مفصل": هيكل كامل بأقسام

مخطط التقرير التفصيلي (detailed):
  {
    "title":         str,
    "generated_at":  str (ISO timestamp),
    "mode":          "detailed",
    "grounded":      bool,
    "sections": {
      "context":     {...}   — المشروع/الطبقة/النطاق
      "data":        {...}   — الحقائق من التنفيذ فقط
      "analysis":    {...}   — decision + prediction
      "scenario":    {...}   — simulation إن وُجدت
      "risks":       {...}   — risk_level + basis
      "recommendations": {...}
      "confidence_note": str
    }
  }

الإصدار: 1.0 — Phase 15
التاريخ: 2026-04-04
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import logging
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

logger = logging.getLogger("brain.report_composer")

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# كلمات مفتاحية لكشف وضع التقرير التفصيلي
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

_DETAILED_KEYWORDS = [
    "تقرير", "تقارير", "تحليل مفصل", "تفصيلي", "مفصل",
    "تحليل شامل", "شامل", "كامل", "تفاصيل", "أفدني",
    "report", "detailed", "analysis", "full report", "full analysis",
]

_RISK_LABELS = {
    "high":   "مرتفع",
    "medium": "متوسط",
    "low":    "منخفض",
}

_TREND_LABELS = {
    "increasing":         "متصاعد",
    "decreasing":         "متراجع",
    "stable":             "مستقر",
    "persistent_no_data": "لا بيانات مستمرة",
    "unknown":            "غير محدد",
}

_SCENARIO_LABELS = {
    "alert_escalation":    "تصاعد تحذيرات",
    "scope_expansion":     "توسّع نطاق",
    "asset_worsening":     "تدهور أصل",
    "no_change":           "استقرار",
    "insufficient_basis":  "أساس غير كافٍ",
}

_RISK_SHIFT_LABELS = {
    "escalating":    "تصاعدي",
    "stable":        "مستقر",
    "de_escalating": "تراجعي",
    "unknown":       "غير محدد",
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# كلاس ReportComposer
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class ReportComposer:
    """
    مُركِّب التقارير التحليلية الهيكلية.

    يستقبل:
        exec_result   — نتيجة orchestrator.process()
        decision      — نتيجة decision_engine.derive()
        prediction    — نتيجة trend_engine.derive_async()
        simulation    — نتيجة scenario_engine.derive()
        context       — NormalizedBrainRequest.context
        question      — السؤال الأصلي
        report_mode   — "short" | "detailed"

    يُنتج:
        report dict مُرفَق بـ result["report"]
        في وضع detailed: هيكل كامل بأقسام
        في وضع short:    report = None (لا تغيير على الاستجابة الحالية)
    """

    def compose(
        self,
        exec_result: Dict[str, Any],
        decision: Optional[Dict[str, Any]],
        prediction: Optional[Dict[str, Any]],
        simulation: Optional[Dict[str, Any]],
        context: Dict[str, Any],
        question: str,
        report_mode: str = "short",
    ) -> Optional[Dict[str, Any]]:
        """
        يُركِّب تقريراً هيكلياً.

        إذا report_mode == "short" → يُعيد None (لا تقرير مطوّل).
        إذا report_mode == "detailed" → يُعيد هيكل التقرير الكامل.
        """
        # كشف تلقائي للوضع بناءً على الكلمات المفتاحية
        effective_mode = report_mode
        if effective_mode == "short" and self._is_detailed_request(question):
            effective_mode = "detailed"
            logger.info(f"📋 [REPORT_COMPOSER] Auto-detected detailed mode from question")

        if effective_mode != "detailed":
            return None  # short mode — لا تقرير مطوّل

        logger.info(f"📋 [REPORT_COMPOSER] Composing detailed report for: {question[:60]}")

        report = {
            "title":        self._build_title(question, context),
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "mode":         "detailed",
            "grounded":     self._is_grounded(exec_result, decision),
            "sections":     self._build_sections(
                exec_result=exec_result,
                decision=decision,
                prediction=prediction,
                simulation=simulation,
                context=context,
                question=question,
            ),
        }

        logger.info(
            f"✅ [REPORT_COMPOSER] Report composed: "
            f"grounded={report['grounded']} "
            f"sections={list(report['sections'].keys())}"
        )
        return report

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # كشف الوضع
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    def _is_detailed_request(self, question: str) -> bool:
        q = question.lower()
        return any(kw in q for kw in _DETAILED_KEYWORDS)

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # بناء العنوان
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    def _build_title(self, question: str, context: Dict[str, Any]) -> str:
        project = context.get("project_name") or context.get("project_id")
        layer   = context.get("layer_name")   or context.get("active_layer")

        if project and layer:
            return f"تقرير تحليلي — {project} / {layer}"
        elif project:
            return f"تقرير تحليلي — {project}"
        elif layer:
            return f"تقرير تحليلي — طبقة: {layer}"
        else:
            return "تقرير تحليلي"

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # التحقق من التعميد
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    def _is_grounded(
        self,
        exec_result: Dict[str, Any],
        decision: Optional[Dict[str, Any]],
    ) -> bool:
        exec_grounded = exec_result.get("metadata", {}).get("grounded", False)
        dec_grounded  = decision.get("grounded", False) if decision else False
        return exec_grounded or dec_grounded

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # بناء الأقسام
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    def _build_sections(
        self,
        exec_result: Dict[str, Any],
        decision: Optional[Dict[str, Any]],
        prediction: Optional[Dict[str, Any]],
        simulation: Optional[Dict[str, Any]],
        context: Dict[str, Any],
        question: str,
    ) -> Dict[str, Any]:
        return {
            "context":          self._section_context(context, question),
            "data":             self._section_data(exec_result),
            "analysis":         self._section_analysis(decision, prediction),
            "scenario":         self._section_scenario(simulation),
            "risks":            self._section_risks(decision),
            "recommendations":  self._section_recommendations(decision, prediction, simulation),
            "confidence_note":  self._section_confidence(exec_result, decision, prediction),
        }

    # ── قسم السياق ──────────────────────────────────────────────

    def _section_context(
        self, context: Dict[str, Any], question: str
    ) -> Dict[str, Any]:
        return {
            "question":    question,
            "project_id":  context.get("project_id"),
            "project_name":context.get("project_name"),
            "layer_name":  context.get("layer_name") or context.get("active_layer"),
            "tenant_id":   context.get("tenant_id"),
            "module":      context.get("module"),
            "map_bounds":  context.get("map_bounds"),
        }

    # ── قسم البيانات ─────────────────────────────────────────────

    def _section_data(self, exec_result: Dict[str, Any]) -> Dict[str, Any]:
        meta = exec_result.get("metadata", {})
        raw_data = exec_result.get("data", {})

        # استخراج rows_count من مصادر متعددة
        rows_count = (
            exec_result.get("rows_count")
            or meta.get("rows_count")
            or self._count_rows(raw_data)
        )

        # مصدر البيانات
        source = (
            meta.get("source")
            or meta.get("tool_executed")
            or exec_result.get("source")
            or "unknown"
        )

        grounded = meta.get("grounded", False)

        if not grounded or rows_count == 0:
            return {
                "available":   False,
                "rows_count":  0,
                "source":      source,
                "summary":     "لا توجد بيانات كافية لهذا الطلب في قاعدة البيانات.",
            }

        # ملخص مختصر من البيانات الخام (بدون JSON كامل)
        summary_lines: List[str] = [f"عدد السجلات: {rows_count}"]
        if isinstance(raw_data, dict):
            # نقل الإحصائيات إذا وُجدت
            for k in ("total", "count", "total_count"):
                if raw_data.get(k) and raw_data[k] != rows_count:
                    summary_lines.append(f"الإجمالي: {raw_data[k]}")
                    break
            # status counts إذا وُجدت
            for sub in raw_data.values():
                if isinstance(sub, dict) and sub.get("status_counts"):
                    sc = sub["status_counts"]
                    sc_txt = "، ".join(f"{k}: {v}" for k, v in list(sc.items())[:5])
                    summary_lines.append(f"توزيع الحالة: {sc_txt}")
                    break

        return {
            "available":  True,
            "rows_count": rows_count,
            "source":     source,
            "grounded":   grounded,
            "summary":    "\n".join(summary_lines),
        }

    def _count_rows(self, data: Any) -> int:
        """يحسب عدد الصفوف من أشكال data المختلفة."""
        if isinstance(data, list):
            return len(data)
        if isinstance(data, dict):
            for k in ("data", "projects", "employees", "assets", "features", "records"):
                v = data.get(k)
                if isinstance(v, list):
                    return len(v)
            # عدّ متعدد result_*
            multi = sum(
                len(v.get("data") or [])
                for k, v in data.items()
                if k.startswith("result_") and isinstance(v, dict)
            )
            if multi:
                return multi
        return 0

    # ── قسم التحليل ──────────────────────────────────────────────

    def _section_analysis(
        self,
        decision: Optional[Dict[str, Any]],
        prediction: Optional[Dict[str, Any]],
    ) -> Dict[str, Any]:
        section: Dict[str, Any] = {}

        # من decision_engine (Phase 10)
        if decision and decision.get("grounded"):
            section["insight"]        = decision.get("insight", "")
            section["risk_level"]     = _RISK_LABELS.get(
                decision.get("risk_level", "low"), decision.get("risk_level", "low")
            )
            section["recommendation"] = decision.get("recommendation", "")
            section["basis"]          = decision.get("basis", [])
            section["engine"]         = decision.get("engine", "rule_engine_v1")
        else:
            section["insight"]    = "لا توجد بيانات كافية لاشتقاق تحليل."
            section["risk_level"] = "غير محدد"

        # من trend_engine (Phase 11A)
        if prediction and prediction.get("grounded"):
            section["trend"]            = _TREND_LABELS.get(
                prediction.get("trend", "unknown"), prediction.get("trend", "unknown")
            )
            section["trend_confidence"] = prediction.get("confidence", "low")
            section["trend_basis"]      = prediction.get("basis", "")
        else:
            section["trend"] = "غير محدد — بيانات تاريخية غير كافية"

        return section

    # ── قسم السيناريو ─────────────────────────────────────────────

    def _section_scenario(
        self, simulation: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        if not simulation or not simulation.get("grounded"):
            return {
                "available":     False,
                "summary":       "لا يوجد سيناريو محتمل مشتق من البيانات الحالية.",
            }
        return {
            "available":         True,
            "scenario_type":     _SCENARIO_LABELS.get(
                simulation.get("scenario", ""), simulation.get("scenario", "")
            ),
            "expected_effect":   simulation.get("expected_effect", ""),
            "risk_shift":        _RISK_SHIFT_LABELS.get(
                simulation.get("risk_shift", "unknown"),
                simulation.get("risk_shift", "unknown")
            ),
            "recommended_action": simulation.get("recommended_action", ""),
            "basis":              simulation.get("basis", []),
        }

    # ── قسم المخاطر ──────────────────────────────────────────────

    def _section_risks(
        self, decision: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        if not decision or not decision.get("grounded"):
            return {
                "level":   "غير محدد",
                "summary": "لا توجد بيانات كافية لتقييم المخاطر.",
                "basis":   [],
            }
        level = decision.get("risk_level", "low")
        return {
            "level":    _RISK_LABELS.get(level, level),
            "priority": decision.get("priority", "low"),
            "basis":    decision.get("basis", []),
            "summary":  decision.get("recommendation", ""),
        }

    # ── قسم التوصيات ─────────────────────────────────────────────

    def _section_recommendations(
        self,
        decision: Optional[Dict[str, Any]],
        prediction: Optional[Dict[str, Any]],
        simulation: Optional[Dict[str, Any]],
    ) -> Dict[str, Any]:
        recs: List[str] = []

        if decision and decision.get("grounded") and decision.get("recommendation"):
            recs.append(decision["recommendation"])

        if simulation and simulation.get("grounded") and simulation.get("recommended_action"):
            recs.append(simulation["recommended_action"])

        if not recs:
            recs.append("لا توجد توصيات محددة بناءً على البيانات المتاحة.")

        return {
            "items": recs,
            "count": len(recs),
        }

    # ── ملاحظة الثقة ─────────────────────────────────────────────

    def _section_confidence(
        self,
        exec_result: Dict[str, Any],
        decision: Optional[Dict[str, Any]],
        prediction: Optional[Dict[str, Any]],
    ) -> str:
        parts = []
        meta = exec_result.get("metadata", {})

        if meta.get("grounded"):
            parts.append("البيانات مُعمَّدة من قاعدة البيانات.")
        else:
            parts.append("البيانات غير مُعمَّدة بالكامل — توخَّ الحذر.")

        if decision and decision.get("grounded"):
            parts.append("التحليل مشتق من قواعد حتمية (rule_engine_v1).")
        else:
            parts.append("التحليل غير مكتمل لعدم كفاية البيانات.")

        if prediction:
            conf = prediction.get("confidence", "unknown")
            trend = prediction.get("trend", "unknown")
            if trend != "unknown":
                parts.append(f"الاتجاه مشتق من بيانات تاريخية (ثقة: {conf}).")

        return " ".join(parts)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Singleton
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

_report_composer_instance: Optional[ReportComposer] = None


def get_report_composer() -> ReportComposer:
    global _report_composer_instance
    if _report_composer_instance is None:
        _report_composer_instance = ReportComposer()
        logger.info("📋 Report Composer initialized (Phase 15)")
    return _report_composer_instance
