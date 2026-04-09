"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🧠 BRAIN GATEWAY INTERNAL — Phase 1B
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

نقطة الدخول الداخلية الموحدة للدماغ.

المبدأ:
  كل endpoint خارجي يُطبِّع payload خاصه ويمرره هنا.
  هذه الدالة هي المكان الوحيد الذي يُستدعى منه orchestrator.

المسار الوحيد الصحيح:
  endpoint → normalize_*(request) → brain_gateway_internal() → orchestrator

الإصدار: 1.0 — Phase 1B (Entry Consolidation)
الإصدار: 1.1 — Phase 2A (Context Contract Lock)
التاريخ: 2026-03-30
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import uuid
import time
import logging
from typing import Optional, Dict, Any, List

logger = logging.getLogger("brain.gateway")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# عقد السياق الكنوني — Phase 2A
# هذا الثابت هو المرجع الحاكم لكل حقول السياق المقبولة.
# أي حقل غير مدرج هنا لا يُمرَّر للمنسق.
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

CANONICAL_CONTEXT_CONTRACT: Dict[str, Any] = {
    # هوية المستأجر
    "tenant_id":            None,   # str  — عزل متعدد المؤجرين (إجباري)

    # هوية المشروع
    "project_id":           None,   # str  — فلترة SQL الإلزامية
    "project_name":         None,   # str  — للـ LLM prompt
    "site_id":              None,   # str  — الموقع الفيزيائي

    # سياق GIS / الطبقات
    "layer_id":             None,   # str  — معرف الطبقة النشطة
    "layer_name":           None,   # str  — اسم الطبقة
    "active_layer":         None,   # str  — مرادف layer_name
    "visible_layers":       [],     # List[str] — الطبقات المرئية
    "feature_count":        None,   # int  — عدد العناصر في الطبقة

    # سياق الخريطة
    "map_bounds": None,             # Dict {north,south,east,west} — حدود الخريطة
    "location":   None,             # Dict {lat,lon} — موقع المؤشر

    # سياق العنصر المحدد
    "selected_feature_id":   None,  # str  — معرف العنصر المحدد على الخريطة
    "selected_feature_type": None,  # str  — نوع العنصر (asset_type)

    # سياق التشغيل
    "editing_state":        None,   # str  — "idle|drawing|editing|selecting"
    "last_user_actions":    [],     # List[str] — آخر 5 إجراءات للمستخدم

    # سياق الصفحة/الوحدة
    "module":               None,   # str  — "engineering-workspace|dashboard|finance|hr"
    "page":                 None,   # str  — الصفحة الحالية داخل الوحدة

    # سياق الجلسة
    "session_id":           None,   # str  — معرف الجلسة
    "conversation_history": None,   # str|List — تاريخ المحادثة

    # داخلي — يُضاف تلقائياً
    "question":             None,   # str  — السؤال الحالي (للمنسق)
}

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# مساعد بناء نص سياق مساحة العمل — Phase 2B
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def _build_workspace_context_string(raw: Dict[str, Any]) -> Optional[str]:
    """
    يبني نصاً مركّباً من حقول GIS ليصل مباشرة إلى LLM prompt عبر workspace_context.
    يُعاد None إذا لم تكن هناك حقول GIS ذات قيمة.
    """
    parts = []

    if raw.get("project_name"):
        parts.append(f"المشروع الحالي: {raw['project_name']}")
    elif raw.get("project_id"):
        parts.append(f"project_id={raw['project_id']}")

    if raw.get("layer_name") or raw.get("active_layer"):
        name = raw.get("layer_name") or raw.get("active_layer")
        parts.append(f"الطبقة النشطة: {name}")

    if raw.get("editing_state") and raw["editing_state"] != "idle":
        parts.append(f"حالة التحرير: {raw['editing_state']}")

    if raw.get("feature_count") is not None:
        parts.append(f"عدد العناصر المرئية: {raw['feature_count']}")

    visible = raw.get("visible_layers") or raw.get("visible_layer_names") or []
    if visible:
        parts.append(f"الطبقات المرئية: {', '.join(str(v) for v in visible[:5])}")

    if raw.get("selected_feature_type"):
        parts.append(f"نوع العنصر المحدد: {raw['selected_feature_type']}")

    if raw.get("module"):
        parts.append(f"الوحدة: {raw['module']}")

    if raw.get("page"):
        parts.append(f"الصفحة: {raw['page']}")

    actions = raw.get("last_user_actions") or []
    if actions:
        parts.append(f"آخر إجراءات المستخدم: {', '.join(str(a) for a in actions[:3])}")

    return "\n".join(parts) if parts else None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# الطلب المعياري الداخلي
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class NormalizedBrainRequest:
    """
    التمثيل الموحد لأي طلب يصل للدماغ.
    يُنشأ من أي endpoint، لا يُعدَّل بعد الإنشاء.
    """

    def __init__(
        self,
        question: str,
        source_endpoint: str,
        channel: str = "unknown",
        tenant_id: Optional[str] = None,
        user_id: str = "api_user",
        role: str = "unknown",
        request_id: Optional[str] = None,
        session_id: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
    ):
        self.request_id = request_id or f"req_{uuid.uuid4().hex[:12]}"
        self.session_id = session_id or f"sess_{uuid.uuid4().hex[:12]}"
        self.question = question
        self.source_endpoint = source_endpoint
        self.channel = channel
        self.tenant_id = tenant_id
        self.user_id = user_id
        self.role = role

        # السياق الكامل الموحد — None = مجهول، لا يُخترع
        raw = context or {}
        self.context: Dict[str, Any] = {
            "tenant_id":          self.tenant_id,
            "project_id":          raw.get("project_id"),
            "project_name":        raw.get("project_name"),
            "site_id":             raw.get("site_id"),
            "layer_id":            raw.get("layer_id"),
            "layer_name":          raw.get("layer_name") or raw.get("active_layer"),
            "active_layer":        raw.get("active_layer") or raw.get("layer_name"),
            "module":              raw.get("module"),
            "page":                raw.get("page"),
            "map_bounds":          raw.get("map_bounds"),
            "location":            raw.get("location"),
            "selected_feature_id":   raw.get("selected_feature_id") or raw.get("asset_id"),
            "selected_feature_type": raw.get("selected_feature_type"),
            "editing_state":       raw.get("editing_state"),
            "visible_layers":      raw.get("visible_layers") or raw.get("visible_layer_names") or [],
            "feature_count":       raw.get("feature_count"),
            "last_user_actions":   raw.get("last_user_actions") or [],
            "conversation_history": raw.get("conversation_history"),
            # سياق المحادثة (session)
            "session_id":          self.session_id,
            "question":            question,   # يُمرَّر للـ orchestrator كما اشترط Phase 13
            # workspace_context — نص مركّب يصل مباشرة إلى LLM prompt (Phase 2B)
            # response_synthesizer يقرأ هذا المفتاح ويضيفه للـ prompt
            "workspace_context":   _build_workspace_context_string(raw),
            # Phase 15: وضع التقرير — short أو detailed
            "report_mode":         raw.get("report_mode", "short"),
            # S9.1: spatial broker keys — passed through if present in raw context
            "drawn_polygon":       raw.get("drawn_polygon") or raw.get("polygon") or raw.get("aoi_polygon"),
            "polygon":             raw.get("polygon") or raw.get("drawn_polygon"),
            "aoi_polygon":         raw.get("aoi_polygon"),
            "date_from":           raw.get("date_from"),
            "date_to":             raw.get("date_to"),
            "scene_uid":           raw.get("scene_uid"),
            "department_hint":     raw.get("department_hint"),
        }

    def summary(self) -> str:
        """ملخص للطلب — يُستخدم في السجلات فقط."""
        ctx = self.context
        parts = [
            f"q={self.question[:60]}",
            f"src={self.source_endpoint}",
            f"ch={self.channel}",
            f"tenant={self.tenant_id}",
            f"user={self.user_id}",
            f"proj={ctx.get('project_id','—')}",
            f"layer={ctx.get('layer_name','—')}",
            f"edit={ctx.get('editing_state','—')}",
        ]
        return " | ".join(parts)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# دوال التطبيع لكل endpoint
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def normalize_from_ai_assistant_api(request_data: Dict[str, Any]) -> NormalizedBrainRequest:
    """
    تطبيع payload من POST /api/v1/ask  (ai_assistant_api.py)
    هذا الـ endpoint يحمل السياق الأكمل (GIS + project + map).
    Phase 2A: تحديث لاستيعاب site_id، page، selected_feature_type، conversation_history.
    """
    channel = "gis" if request_data.get("layer_id") or request_data.get("map_bounds") else "web"

    context = {
        "project_id":            request_data.get("project_id"),
        "project_name":          request_data.get("project_name"),
        "site_id":               request_data.get("site_id"),
        "layer_id":              request_data.get("layer_id"),
        "layer_name":            request_data.get("layer_name") or request_data.get("active_layer"),
        "active_layer":          request_data.get("active_layer") or request_data.get("layer_name"),
        "module":                request_data.get("module"),
        "page":                  request_data.get("page"),
        "map_bounds":            request_data.get("map_bounds"),
        "location":              request_data.get("location"),
        "selected_feature_id":   request_data.get("asset_id") or request_data.get("selected_feature_id"),
        "selected_feature_type": request_data.get("selected_feature_type"),
        "editing_state":         request_data.get("editing_state"),
        "visible_layers":        request_data.get("visible_layers") or request_data.get("visible_layer_names") or [],
        "feature_count":         request_data.get("feature_count"),
        "last_user_actions":     request_data.get("last_user_actions") or [],
        "conversation_history":  request_data.get("context"),
        # Phase 15: وضع التقرير
        "report_mode":           request_data.get("report_mode", "short"),
    }

    return NormalizedBrainRequest(
        question=request_data["question"],
        source_endpoint="POST /api/v1/ask",
        channel=channel,
        tenant_id=request_data.get("tenant_id"),
        user_id=request_data.get("user_id", "api_user"),
        role=request_data.get("role", "unknown"),
        session_id=request_data.get("session_id"),
        context=context,
    )


def normalize_from_ai_router(request_data: Dict[str, Any]) -> NormalizedBrainRequest:
    """
    تطبيع payload من POST /ask  (ai_router.py)
    Phase 2A: يستخرج حقول GIS الصريحة + يدعم الـ context dict كمصدر احتياطي.
    """
    # المصدر الاحتياطي — context dict إذا وُجد
    ctx_dict = request_data.get("context") if isinstance(request_data.get("context"), dict) else {}

    def _get(key: str):
        """أولوية: حقل صريح → context dict → None"""
        return request_data.get(key) or ctx_dict.get(key)

    channel = request_data.get("channel", "web")
    # كشف قناة GIS بصمت إذا وُجدت حقول خريطة
    if _get("map_bounds") or _get("layer_id"):
        channel = "gis"

    context = {
        "project_id":          _get("project_id"),
        "project_name":        _get("project_name"),
        "site_id":             _get("site_id"),
        "layer_id":            _get("layer_id"),
        "layer_name":          _get("layer_name") or _get("active_layer"),
        "active_layer":        _get("active_layer") or _get("layer_name"),
        "module":              _get("module"),
        "page":                _get("page"),
        "map_bounds":          _get("map_bounds"),
        "location":            _get("location"),
        "selected_feature_id": _get("selected_feature_id") or _get("asset_id"),
        "editing_state":       _get("editing_state"),
        "visible_layers":      _get("visible_layers") or _get("visible_layer_names") or [],
        "feature_count":       _get("feature_count"),
        "last_user_actions":   _get("last_user_actions") or [],
        # conversation_history: نص string إن وُجد، أو dict كاحتياطي
        "conversation_history": request_data.get("context")
            if isinstance(request_data.get("context"), str) else None,
        # Phase 15: وضع التقرير
        "report_mode":         request_data.get("report_mode", "short"),
        # S9.1 / S10: spatial broker signals — preserved from ctx_dict
        "drawn_polygon":       _get("drawn_polygon") or _get("polygon") or _get("aoi_polygon")
                               or (ctx_dict.get("geometry", {}) or {}).get("coordinates", [None])[0]
                               if ctx_dict.get("geometry") else _get("drawn_polygon"),
        "scene_uid":           _get("scene_uid"),
        "date_from":           _get("date_from"),
        "date_to":             _get("date_to"),
        "geometry":            _get("geometry"),
    }

    return NormalizedBrainRequest(
        question=request_data["question"],
        source_endpoint="POST /ask",
        channel=channel,
        tenant_id=request_data.get("tenant_id"),
        user_id=str(request_data.get("user_id", "api_user")),
        role=request_data.get("employee_type") or request_data.get("role", "unknown"),
        session_id=request_data.get("session_id"),
        context=context,
    )


def normalize_from_hybrid_ai_router(request_data: Dict[str, Any]) -> NormalizedBrainRequest:
    """
    تطبيع payload من POST /api/v1/ai/ask  (hybrid_ai_router.py)
    هذا الـ endpoint معروف بأنه مصدر تيليغرام والاستعلامات المباشرة.
    """
    # هل القناة تيليغرام؟
    user_id_str = str(request_data.get("user_id", "api_user"))
    channel = "telegram" if "telegram" in user_id_str.lower() else request_data.get("channel", "api")

    context = {
        "project_id":          None,
        "project_name":        None,
        "site_id":             None,
        "layer_id":            None,
        "layer_name":          None,
        "active_layer":        None,
        "module":              None,
        "page":                None,
        "map_bounds":          None,
        "location":            None,
        "selected_feature_id": None,
        "editing_state":       None,
        "visible_layers":      [],
        "feature_count":       None,
        "last_user_actions":   [],
        "conversation_history": None,
        # Phase 15: وضع التقرير
        "report_mode":         request_data.get("report_mode", "short"),
        # نقل أي context إضافي موجود في الطلب
        **(request_data.get("context") or {}),
    }

    return NormalizedBrainRequest(
        question=request_data["question"],
        source_endpoint="POST /api/v1/ai/ask",
        channel=channel,
        tenant_id=request_data.get("tenant_id"),
        user_id=user_id_str,
        role=request_data.get("role", "unknown"),
        session_id=request_data.get("session_id"),
        context=context,
    )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# نقطة الدخول الداخلية الموحدة
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def brain_gateway_internal(norm: NormalizedBrainRequest) -> Dict[str, Any]:
    """
    الدالة الداخلية الموحدة لجميع مداخل الدماغ.

    المسؤوليات:
      1. تسجيل كل طلب بمعرّفه الفريد ومصدره
      2. استدعاء orchestrator بالسياق الكامل
      3. إعادة نتيجة موحدة للـ endpoint الأصلي

    لا تعدّل هذه الدالة:
      - منطق orchestrator
      - منطق المحركات
      - منطق اللغة أو الـ prompt
    """
    t0 = time.time()

    # ━━━ سجل الاستقبال ━━━
    if not norm.tenant_id:
        raise ValueError("TENANT_ID_REQUIRED: missing tenant_id in normalized request")

    logger.info("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    logger.info(f"🧠 [BRAIN_GATEWAY] request_id={norm.request_id}")
    logger.info(f"📡 [BRAIN_GATEWAY] source_endpoint={norm.source_endpoint}")
    logger.info(f"📲 [BRAIN_GATEWAY] channel={norm.channel} | tenant={norm.tenant_id} | user={norm.user_id}")
    logger.info(f"📝 [BRAIN_GATEWAY] summary: {norm.summary()}")

    try:
        # ━━━ استيراد orchestrator + memory services ━━━
        from ai_orchestrator import get_orchestrator
        from ai_orchestrator.intent_engine import get_intent_engine
        from ai_orchestrator.task_planner import get_task_planner
        from ai_orchestrator.operational_memory import OperationalMemoryService
        from ai_orchestrator.decision_engine import get_decision_engine
        from db_pool import get_pool as get_db_pool
        from ai_model_router import get_ai_router

        pool = get_db_pool()
        ai_router = get_ai_router()

        # ━━━ pre-plan سريع لدعم Phase 9 memory rules ━━━
        pre_intent = None
        pre_plan = None
        intent_type = "unknown"
        asset_type = None
        plan_tools: List[str] = []

        try:
            intent_engine = get_intent_engine()
            task_planner = get_task_planner()
            pre_intent = intent_engine.detect(norm.question, norm.context)
            pre_plan = task_planner.plan(pre_intent, norm.context)
            intent_type = pre_intent.intent_type.value
            asset_type = pre_intent.entities.get("asset_type") if isinstance(pre_intent.entities, dict) else None
            plan_tools = [s.tool_name for s in (pre_plan.steps or [])]
        except Exception as plan_exc:
            logger.warning(f"⚠️ [BRAIN_GATEWAY] pre-plan failed (continue normal): {plan_exc}")

        memory_service = OperationalMemoryService(db_pool=pool)
        project_id = (norm.context or {}).get("project_id")
        reused_record = None
        reuse_reason = "reuse_not_attempted"

        # ━━━ محاولة إعادة استخدام آمنة جداً (Phase 9) ━━━
        try:
            reused_record, reuse_reason = await memory_service.find_reusable_record(
                tenant_id=norm.tenant_id,
                project_id=project_id,
                question=norm.question,
                intent_type=intent_type,
                asset_type=asset_type,
                context=norm.context or {},
            )
        except Exception as reuse_exc:
            reuse_reason = f"reuse_check_error:{reuse_exc}"
            logger.warning(f"⚠️ [BRAIN_GATEWAY] memory reuse check failed: {reuse_exc}")

        if reused_record:
            result = memory_service.build_reuse_response(reused_record)
            elapsed = int((time.time() - t0) * 1000)
            logger.info(f"🧠 [BRAIN_GATEWAY] request_id={norm.request_id} reused trace={reused_record.get('id')} in {elapsed}ms")

            # ━━━ Phase 10: derive decision from reused result ━━━
            decision = None
            try:
                decision_engine = get_decision_engine()
                decision = decision_engine.derive(
                    result=result,
                    context=norm.context or {},
                    intent_type=intent_type,
                    asset_type=asset_type,
                )
                logger.info(f"🧩 [BRAIN_GATEWAY] decision derived (reuse path): risk={decision.get('risk_level')} priority={decision.get('priority')}")
            except Exception as dec_exc:
                logger.warning(f"⚠️ [BRAIN_GATEWAY] decision derivation failed (reuse): {dec_exc}")

            # ━━━ Phase 11A: derive trend prediction from historical traces ━━━
            prediction = None
            try:
                from ai_orchestrator.trend_engine import get_trend_engine
                trend_engine = get_trend_engine(db_pool=pool)
                prediction = await trend_engine.derive_async(
                    tenant_id=norm.tenant_id,
                    project_id=project_id or "",
                    intent_type=intent_type,
                    asset_type=asset_type,
                )
                logger.info(f"📈 [BRAIN_GATEWAY] prediction (reuse path): trend={prediction.get('trend')} confidence={prediction.get('confidence')}")
            except Exception as trend_exc:
                logger.warning(f"⚠️ [BRAIN_GATEWAY] prediction derivation failed (reuse): {trend_exc}")

            # ━━━ Phase 11B: derive controlled scenario from grounded signals ━━━
            simulation = None
            try:
                from ai_orchestrator.scenario_engine import get_scenario_engine
                scenario_engine = get_scenario_engine()
                simulation = scenario_engine.derive(
                    exec_result=result,
                    decision=decision,
                    prediction=prediction,
                    context=norm.context or {},
                )
                if simulation:
                    logger.info(
                        f"🎬 [BRAIN_GATEWAY] simulation (reuse path): "
                        f"scenario={simulation.get('scenario')} "
                        f"risk_shift={simulation.get('risk_shift')}"
                    )
            except Exception as sim_exc:
                logger.warning(f"⚠️ [BRAIN_GATEWAY] simulation derivation failed (reuse): {sim_exc}")

            gateway_meta = {
                "request_id":      norm.request_id,
                "session_id":      norm.session_id,
                "source_endpoint": norm.source_endpoint,
                "channel":         norm.channel,
                "tenant_id":       norm.tenant_id,
                "orchestrator":    True,
                "gateway":         "brain_gateway_internal",
                "intent":          intent_type,
                "memory_reuse_reason": reuse_reason,
            }
            result.setdefault("metadata", {}).update(gateway_meta)
            if decision is not None:
                result["decision"] = decision
            if prediction is not None:
                result["prediction"] = prediction
            if simulation is not None:
                result["simulation"] = simulation  # Phase 11B

            # ━━━ Phase 15: report (reuse path) ━━━
            try:
                from ai_orchestrator.report_composer import get_report_composer
                _report_mode = (norm.context or {}).get("report_mode", "short")
                _rc = get_report_composer()
                _report = _rc.compose(
                    exec_result=result,
                    decision=decision,
                    prediction=prediction,
                    simulation=simulation,
                    context=norm.context or {},
                    question=norm.question,
                    report_mode=str(_report_mode),
                )
                if _report is not None:
                    result["report"] = _report
            except Exception as _re:
                logger.warning(f"⚠️ [BRAIN_GATEWAY] report (reuse path) failed: {_re}")

            logger.info("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
            return result

        logger.info(f"🔀 [BRAIN_GATEWAY] → calling orchestrator (reuse_reason={reuse_reason})")

        # ━━━ S9.1: Spatiotemporal Context Broker Enrichment ━━━
        # Runs BEFORE orchestrator so that broker context flows into tool_data.
        # Non-fatal — any failure is logged and skipped silently.
        try:
            from ai_orchestrator.broker_trigger import get_broker_trigger_detector
            from ai_orchestrator.broker_request_builder import get_broker_request_builder
            from ai_orchestrator.broker_integration import call_broker
            from ai_orchestrator.broker_merge import inject_broker_into_tool_data  # used at merge time

            _trigger = get_broker_trigger_detector().detect(norm.question, norm.context)
            if _trigger.triggered:
                logger.info(
                    f"🛰️ [BRAIN_GATEWAY] broker trigger ACTIVE — "
                    f"category={_trigger.category.value} domain={_trigger.domain} "
                    f"reason={_trigger.reason}"
                )
                _broker_body = get_broker_request_builder().build(_trigger, norm.context)
                if _broker_body:
                    _broker_result = await call_broker(
                        body=_broker_body,
                        tenant_id=norm.tenant_id or "INFRA_OPS",
                    )
                    if _broker_result.success and _broker_result.has_content:
                        from ai_orchestrator.broker_merge import build_broker_context_block
                        _broker_block = build_broker_context_block(_broker_result, _trigger)
                        if _broker_block:
                            # Stash broker context in norm.context so orchestrator passes it along
                            norm.context["broker_context"]      = _broker_block
                            norm.context["broker_data_is_real"] = _broker_result.data_is_real
                            norm.context["broker_triggered"]    = True
                            logger.info(
                                f"✅ [BRAIN_GATEWAY] broker context injected — "
                                f"scene={_broker_result.scene_uid} "
                                f"match={_broker_result.temporal_match} "
                                f"confidence={_broker_result.confidence} "
                                f"groups={list(_broker_result.context_groups.keys())}"
                            )
                    else:
                        logger.warning(
                            f"⚠️ [BRAIN_GATEWAY] broker returned no useful content — "
                            f"success={_broker_result.success} error={_broker_result.error}"
                        )
            else:
                logger.debug(f"🛰️ [BRAIN_GATEWAY] broker not triggered for this question")
        except Exception as _broker_exc:
            logger.warning(f"⚠️ [BRAIN_GATEWAY] broker enrichment failed (non-fatal): {_broker_exc}")
        # ━━━ END S9.1 ━━━

        # ━━━ S10: Quantified Intelligence + Department Handoff ━━━
        # Runs only when broker was triggered and returned content.
        # Adds qi/deficit/handoff to norm.context for synthesizer consumption.
        try:
            if (
                norm.context.get("broker_triggered")
                and norm.context.get("broker_context")
                and "_broker_result" in dir()  # noqa: F821 — set in S9.1 block above
            ):
                _bc = norm.context["broker_context"]
                _area_km2 = (_bc.get("geometry_summary") or {}).get("area_km2", 0.0) or 0.0
                _is_sim   = not (_bc.get("data_is_real") or False)
                _tmatch   = _bc.get("temporal_match") or "none"
                _ind_s10  = getattr(_broker_result, "raw_indicators", {}) or {}

                if _ind_s10:
                    from ai_orchestrator.quantified_intelligence import build_quantified_intelligence
                    from ai_orchestrator.deficit_estimator import build_deficit_estimate
                    from ai_orchestrator.department_composer import (
                        detect_department_context, compose_department_response,
                    )

                    _qi = build_quantified_intelligence(_ind_s10, _area_km2, _broker_result.scene_uid)
                    _de = build_deficit_estimate(_ind_s10, _area_km2, _is_sim, _tmatch)
                    norm.context["quantified_intelligence"] = _qi.to_dict()
                    norm.context["deficit_estimate"]        = _de.to_dict()

                    _dept_type = detect_department_context(norm.question, norm.context)
                    if _dept_type:
                        _handoff = compose_department_response(
                            broker_ctx=_bc,
                            qi=_qi,
                            deficit=_de,
                            dept_type=_dept_type,
                            trigger_reason=getattr(_trigger, "reason", ""),
                            domain=getattr(_trigger, "domain", "عام"),
                        )
                        norm.context["department_handoff"] = _handoff
                        logger.info(
                            f"🏛️ [S10] department handoff assembled: type={_dept_type}"
                        )
                    logger.info(
                        f"📊 [S10] quantified intelligence built — "
                        f"area={_area_km2:.3f}km² sim={_is_sim} dept={_dept_type}"
                    )
        except Exception as _s10_exc:
            logger.warning(f"⚠️ [S10] quantified intelligence failed (non-fatal): {_s10_exc}")
        # ━━━ END S10 ━━━

        orchestrator = get_orchestrator(db_pool=pool, llm_router=ai_router)

        # ━━━ استدعاء orchestrator بالسياق الكامل ━━━
        result = await orchestrator.process(
            question=norm.question,
            user_id=norm.user_id,
            context=norm.context,
        )

        # ━━━ S9.1: propagate broker_context into result.data so synthesizer sees it ━━━
        if norm.context.get("broker_context"):
            _r_data = result.get("data") or {}
            if not _r_data.get("broker_context"):
                _r_data["broker_context"] = norm.context["broker_context"]
                result["data"] = _r_data
                logger.info("🛰️ [BRAIN_GATEWAY] broker_context propagated into result.data")
        # ━━━ END S9.1 propagation ━━━

        # ━━━ S10: propagate quantified / deficit / handoff into result.data ━━━
        if norm.context.get("quantified_intelligence") or norm.context.get("department_handoff"):
            _r_data = result.get("data") or {}
            for _s10_key in ("quantified_intelligence", "deficit_estimate", "department_handoff"):
                if norm.context.get(_s10_key) and not _r_data.get(_s10_key):
                    _r_data[_s10_key] = norm.context[_s10_key]
            result["data"] = _r_data
            logger.info("📊 [S10] quantified / handoff data propagated into result.data")
        # ━━━ END S10 propagation ━━━

        # ━━━ تخزين trace تشغيلي tenant-safe بعد نجاح grounded ━━━
        trace_id = None
        try:
            meta_for_trace = result.get("metadata", {}) or {}
            tools_used = meta_for_trace.get("tools_used") or meta_for_trace.get("engines_used") or plan_tools
            trace_id = await memory_service.store_trace(
                norm_request=norm,
                intent_type=intent_type,
                asset_type=asset_type,
                plan=pre_plan,
                tools_used=[str(t) for t in (tools_used or [])],
                result=result,
            )
        except Exception as trace_exc:
            logger.warning(f"⚠️ [BRAIN_GATEWAY] trace storage failed: {trace_exc}")

        elapsed = int((time.time() - t0) * 1000)
        meta = result.get("metadata", {})
        engines_used = meta.get("tools_used") or meta.get("engines_used") or []
        response_source = meta.get("llm_provider") or meta.get("source") or "orchestrator"
        intent = meta.get("intent", intent_type)

        # ━━━ Phase 10: derive grounded decision from execution result ━━━
        decision = None
        try:
            decision_engine = get_decision_engine()
            decision = decision_engine.derive(
                result=result,
                context=norm.context or {},
                intent_type=intent_type,
                asset_type=asset_type,
            )
            logger.info(
                f"🧩 [BRAIN_GATEWAY] decision derived: "
                f"risk={decision.get('risk_level')} "
                f"priority={decision.get('priority')} "
                f"basis={decision.get('basis')}"
            )
        except Exception as dec_exc:
            logger.warning(f"⚠️ [BRAIN_GATEWAY] decision derivation failed: {dec_exc}")

        # ━━━ Phase 11A: derive trend prediction from historical traces ━━━
        prediction = None
        try:
            from ai_orchestrator.trend_engine import get_trend_engine
            trend_engine = get_trend_engine(db_pool=pool)
            prediction = await trend_engine.derive_async(
                tenant_id=norm.tenant_id,
                project_id=project_id or "",
                intent_type=intent_type,
                asset_type=asset_type,
            )
            logger.info(
                f"📈 [BRAIN_GATEWAY] prediction derived: "
                f"trend={prediction.get('trend')} "
                f"confidence={prediction.get('confidence')}"
            )
        except Exception as trend_exc:
            logger.warning(f"⚠️ [BRAIN_GATEWAY] prediction derivation failed: {trend_exc}")

        # ━━━ Phase 11B: derive controlled scenario from grounded signals ━━━
        simulation = None
        try:
            from ai_orchestrator.scenario_engine import get_scenario_engine
            scenario_engine = get_scenario_engine()
            simulation = scenario_engine.derive(
                exec_result=result,
                decision=decision,
                prediction=prediction,
                context=norm.context or {},
            )
            if simulation:
                logger.info(
                    f"🎬 [BRAIN_GATEWAY] simulation derived: "
                    f"scenario={simulation.get('scenario')} "
                    f"risk_shift={simulation.get('risk_shift')} "
                    f"grounded={simulation.get('grounded')}"
                )
        except Exception as sim_exc:
            logger.warning(f"⚠️ [BRAIN_GATEWAY] simulation derivation failed: {sim_exc}")

        # ━━━ سجل النجاح ━━━
        logger.info(f"✅ [BRAIN_GATEWAY] request_id={norm.request_id} done in {elapsed}ms")
        logger.info(f"   intent={intent} | engines={engines_used} | source={response_source}")
        if trace_id:
            logger.info(f"🧠 [BRAIN_GATEWAY] trace stored: {trace_id}")
        logger.info("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

        # ━━━ إرفاق metadata الموحدة بالنتيجة ━━━
        gateway_meta = {
            "request_id":      norm.request_id,
            "session_id":      norm.session_id,
            "source_endpoint": norm.source_endpoint,
            "channel":         norm.channel,
            "tenant_id":       norm.tenant_id,
            "orchestrator":    True,
            "gateway":         "brain_gateway_internal",
            "memory_reused":   False,
            "memory_reuse_reason": reuse_reason,
            "memory_trace_id": trace_id,
        }
        result.setdefault("metadata", {}).update(gateway_meta)

        # Phase 10: attach grounded decision to result
        if decision is not None:
            result["decision"] = decision

        # Phase 11A: attach grounded prediction to result
        if prediction is not None:
            result["prediction"] = prediction

        # Phase 11B: attach controlled simulation to result
        if simulation is not None:
            result["simulation"] = simulation

        # ━━━ Phase 15: compose structured analytical report ━━━
        report = None
        try:
            from ai_orchestrator.report_composer import get_report_composer
            report_mode = (norm.context or {}).get("report_mode", "short")
            report_composer = get_report_composer()
            report = report_composer.compose(
                exec_result=result,
                decision=decision,
                prediction=prediction,
                simulation=simulation,
                context=norm.context or {},
                question=norm.question,
                report_mode=str(report_mode),
            )
            if report is not None:
                logger.info(
                    f"📋 [BRAIN_GATEWAY] report composed: "
                    f"mode={report.get('mode')} "
                    f"grounded={report.get('grounded')} "
                    f"sections={list(report.get('sections', {}).keys())}"
                )
        except Exception as report_exc:
            logger.warning(f"⚠️ [BRAIN_GATEWAY] report composition failed (non-blocking): {report_exc}")

        if report is not None:
            result["report"] = report

        return result

    except Exception as exc:
        elapsed = int((time.time() - t0) * 1000)
        logger.error(f"❌ [BRAIN_GATEWAY] request_id={norm.request_id} FAILED after {elapsed}ms: {exc}")
        logger.info("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        raise
