"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🤖 AI ASSISTANT API - UNIFIED INTELLIGENT INTERFACE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose: Unified AI assistant interface with:
  - Groq API integration
  - DeepSeek local fallback
  - Knowledge distillation
  - Memory system
  - Spatial reasoning
  - Map interaction

Endpoints:
  - POST /api/v1/ask - Main conversational interface
  - POST /api/v1/assistant/spatial - Spatial reasoning queries
  - POST /api/v1/assistant/map-action - Trigger map actions
  - GET /api/v1/assistant/memory - Retrieve learned knowledge
  - POST /api/v1/assistant/learn - Force learning from interaction

Created: March 16, 2026
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
import logging
import time
import uuid
from datetime import datetime

try:
    from core.api_key_auth import require_staff_api_key
    _AI_API_KEY_DEP = [Depends(require_staff_api_key)]
except ImportError:
    _AI_API_KEY_DEP = []
    logging.warning("⚠️ [AI Assistant] api_key_auth not found — /ask is UNPROTECTED")

# Import AI components
from ai_model_router import get_ai_router, TaskType
from knowledge_memory_engine import KnowledgeMemoryEngine
from intelligence_orchestrator import get_intelligence_orchestrator
from db import get_pool

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["AI Assistant"])


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# REQUEST/RESPONSE MODELS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class AskRequest(BaseModel):
    """
    Main AI assistant query request — Phase 2A: Canonical Context Contract

    حقول GIS السياقية موجودة على مستوى أعلى (top-level) بشكل صريح
    لضمان أن Pydantic لا يتجاهلها.
    None = غير محدد (لا يُخترع ولا يُقدَّر).
    """
    question: str = Field(..., description="السؤال أو الأمر")

    # ━━━ هوية المشروع ━━━
    project_id: Optional[str] = Field(None, description="معرف المشروع")
    project_name: Optional[str] = Field(None, description="اسم المشروع الحالي")
    site_id: Optional[str] = Field(None, description="معرف الموقع الفيزيائي")

    # ━━━ سياق GIS / الطبقات ━━━
    layer_id: Optional[str] = Field(None, description="معرف الطبقة النشطة")
    layer_name: Optional[str] = Field(None, description="اسم الطبقة النشطة")
    active_layer: Optional[str] = Field(None, description="الطبقة النشطة (مرادف layer_name)")
    feature_count: Optional[int] = Field(None, description="عدد العناصر في الطبقة النشطة")
    visible_layer_names: Optional[List[str]] = Field(None, description="أسماء الطبقات المرئية (legacy)")
    visible_layers: Optional[List[str]] = Field(None, description="الطبقات المرئية")

    # ━━━ سياق الخريطة ━━━
    location: Optional[Dict[str, float]] = Field(None, description="الموقع الحالي على الخريطة {lat,lon}")
    map_bounds: Optional[Dict[str, Any]] = Field(None, description="حدود الخريطة {north,south,east,west}")

    # ━━━ سياق العنصر المحدد ━━━
    asset_id: Optional[str] = Field(None, description="معرف الأصل/العنصر المحدد (legacy)")
    # Phase 8: حقل صريح لـ selected_feature_id الذي يُرسله الفرونتند
    selected_feature_id: Optional[str] = Field(None, description="معرف العنصر المحدد على الخريطة")
    selected_feature_type: Optional[str] = Field(None, description="نوع العنصر المحدد")

    # ━━━ سياق التشغيل ━━━
    editing_state: Optional[str] = Field(None, description="حالة التحرير: idle|drawing|editing|selecting")
    last_user_actions: Optional[List[str]] = Field(None, description="آخر إجراءات المستخدم (max 5)")

    # ━━━ سياق الصفحة/الوحدة ━━━
    module: Optional[str] = Field(None, description="الوحدة الحالية: engineering-workspace|dashboard|finance|hr")
    page: Optional[str] = Field(None, description="الصفحة الحالية داخل الوحدة")

    # ━━━ سياق الجلسة ━━━
    # conversation_history: نص المحادثة السابقة (string أو None)
    # لا تُرسَل كـ dict — استخدم الحقول الصريحة أعلاه للسياق الهيكلي
    conversation_history: Optional[str] = Field(None, description="تاريخ المحادثة السابقة (نص)")
    # Backward compat: قبول 'context' كمرادف لـ conversation_history
    context: Optional[str] = Field(None, description="[legacy] مرادف conversation_history")

    language: str = Field("ar", description="اللغة: 'ar' أو 'en'")

    # ━━━ Phase 15: وضع التقرير ━━━
    # short (default): إجابة مختصرة عادية
    # detailed: تقرير تحليلي هيكلي كامل
    report_mode: str = Field(
        "short",
        description="وضع التقرير: 'short' (افتراضي) | 'detailed' (تقرير تحليلي كامل)",
    )


class SpatialQueryRequest(BaseModel):
    """Spatial reasoning query"""
    query: str = Field(..., description="الاستعلام المكاني")
    bounds: Optional[Dict[str, Any]] = Field(None, description="حدود الخريطة الحالية")
    asset_ids: Optional[List[str]] = Field(None, description="الأصول المرئية حالياً")
    

class MapActionRequest(BaseModel):
    """Request to trigger map action"""
    action: str = Field(..., description="النوع: highlight_asset, zoom_to, draw_route, show_risk")
    params: Dict[str, Any] = Field(..., description="معاملات الإجراء")


class AssistantResponse(BaseModel):
    """Unified assistant response — Phase 13D: structured contract with error field"""
    response: Optional[str] = None   # Phase 13D: None when error occurred (no hardcoded text)
    model_used: str = "unknown"
    latency_ms: int = 0
    map_actions: Optional[List[Dict[str, Any]]] = None
    knowledge_learned: Optional[bool] = None
    spatial_insights: Optional[List[Dict[str, Any]]] = None
    confidence: float = 0.0
    metadata: Optional[Dict[str, Any]] = None
    decision: Optional[Dict[str, Any]] = None  # Phase 10: grounded rule-derived decision
    prediction: Optional[Dict[str, Any]] = None  # Phase 11A: grounded trend prediction
    simulation: Optional[Dict[str, Any]] = None  # Phase 11B: controlled scenario simulation
    report: Optional[Dict[str, Any]] = None      # Phase 15: structured analytical report
    # Phase 13D: structured error — replaces all hardcoded fallback text
    error: Optional[Dict[str, Any]] = None  # {code, message, details} or null
    # Sprint 0: BrainResponse contract fields — wired from brain_gateway_internal
    source: Optional[str] = None                    # sql|tool|spatial|monitoring|llm_fallback
    evidence: Optional[List[Dict[str, Any]]] = None # real DB records
    entities: Optional[List[Dict[str, Any]]] = None # {type, id, name}
    actions: Optional[List[Dict[str, Any]]] = None  # {type, label, policy, payload}
    alerts: Optional[List[Dict[str, Any]]] = None   # active monitoring alerts
    answer: Optional[str] = None                    # alias for response (frontend compat)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MAIN ASK ENDPOINT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/ask", response_model=AssistantResponse, dependencies=_AI_API_KEY_DEP)
async def ask_assistant(request: AskRequest, http_request: Request):
    """
    Main AI assistant endpoint — Phase 1B: routes through brain_gateway_internal()

    Flow:
        User Question → normalize_from_ai_assistant_api()
                      → brain_gateway_internal()
                      → orchestrator → engines → LLM synthesis → response
    """
    start_time = time.time()

    try:
        from brain_gateway_internal import normalize_from_ai_assistant_api, brain_gateway_internal

        # Phase 8.5: tenant_id إجباري لعزل متعدد المؤجرين
        tenant_id = http_request.headers.get("X-Tenant-ID")
        if not tenant_id:
            raise HTTPException(
                status_code=400,
                detail="TENANT_ID_REQUIRED: يجب إرسال X-Tenant-ID لكل طلب",
            )

        # تطبيع الطلب إلى الصيغة المعيارية الداخلية
        request_data = {
            "question":             request.question,
            "tenant_id":            tenant_id,
            "user_id":              "api_user",
            # D1.5 Fix 1: read role from X-User-Role header (falls back to "unknown")
            "role":                 http_request.headers.get("X-User-Role", "unknown"),
            # هوية المشروع
            "project_id":           request.project_id,
            "project_name":         request.project_name,
            "site_id":              request.site_id,
            # سياق GIS
            "layer_id":             request.layer_id,
            "layer_name":           request.layer_name,
            "active_layer":         request.active_layer,
            "feature_count":        request.feature_count,
            "visible_layer_names":  request.visible_layer_names,
            "visible_layers":       request.visible_layers,
            # سياق الخريطة
            "location":             request.location,
            "map_bounds":           request.map_bounds,
            # سياق العنصر المحدد
            # Phase 8: selected_feature_id أولاً (قيمة الفرونتند الحديثة)،
            # asset_id كقيمة احتياطية للتوافق مع التكاملات القديمة
            "selected_feature_id":  request.selected_feature_id or request.asset_id,
            "asset_id":             request.asset_id,
            "selected_feature_type": request.selected_feature_type,
            # سياق التشغيل
            "editing_state":        request.editing_state,
            "last_user_actions":    request.last_user_actions,
            # سياق الصفحة
            "module":               request.module,
            "page":                 request.page,
            # سياق الجلسة — conversation_history يأخذ الأولوية، ثم context (legacy)
            "context": request.conversation_history or request.context,
            # Phase 15: وضع التقرير
            "report_mode": request.report_mode,
        }
        norm = normalize_from_ai_assistant_api(request_data)

        # استدعاء نقطة الدخول الداخلية الموحدة
        result = await brain_gateway_internal(norm)

        latency_ms = int((time.time() - start_time) * 1000)

        response_type = result.get("metadata", {}).get("response_type")
        spatial_insights = [{"type": response_type}] if response_type else None

        map_actions = (
            result.get("map_actions")
            or result.get("actions")
            or result.get("map_commands")
            or None
        )

        # Phase 13D: extract response text — None means no text from brain (not an error string)
        from ai_orchestrator.response_contract import extract_brain_response, ErrorCode
        response_text = extract_brain_response(result)

        meta = result.get("metadata", {})
        brain_meta = {
            "request_id":          meta.get("request_id"),
            "source_endpoint":     meta.get("source_endpoint"),
            "channel":             meta.get("channel"),
            "gateway":             meta.get("gateway"),
            "orchestrator":        True,
            "latency_ms":          latency_ms,
            "intent":              meta.get("intent"),
            "grounded":            meta.get("grounded"),
            "source":              meta.get("source"),
            "user_role":           meta.get("user_role"),
            "entity_type":         meta.get("entity_type"),
            "memory_reused":       meta.get("memory_reused", False),
            "memory_trace_id":     meta.get("memory_trace_id"),
            "memory_reuse_reason": meta.get("memory_reuse_reason"),
        }

        if response_text is None:
            # Phase 13D: structured error — no hardcoded fallback text
            return AssistantResponse(
                response=None,
                model_used=meta.get("llm_provider", "unknown"),
                latency_ms=latency_ms,
                confidence=0.0,
                metadata=brain_meta,
                error={
                    "code": ErrorCode.LLM_EMPTY_OUTPUT.value,
                    "message": "brain_gateway returned no response text",
                    "details": {"result_keys": list(result.keys())},
                },
            )

        return AssistantResponse(
            response=response_text,
            answer=response_text,
            model_used=meta.get("llm_provider", "groq"),
            latency_ms=latency_ms,
            map_actions=map_actions if map_actions else None,
            knowledge_learned=True,
            spatial_insights=spatial_insights,
            confidence=result.get("confidence", 0.95),
            metadata=brain_meta,
            decision=result.get("decision"),
            prediction=result.get("prediction"),
            simulation=result.get("simulation"),
            report=result.get("report"),
            error=None,
            # Sprint 0: BrainResponse contract fields
            source=result.get("source"),
            evidence=result.get("evidence") or [],
            entities=result.get("entities") or [],
            actions=result.get("actions") or [],
            alerts=result.get("alerts") or [],
        )

    except Exception as e:
        logger.error(f"❌ [/api/v1/ask] error: {e}")
        # Phase 13D: raise structured HTTP error — no hardcoded Arabic text
        raise HTTPException(
            status_code=500,
            detail={
                "code": "system_error",
                "message": f"AI processing failed: {str(e)}",
                "details": None,
            },
        )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SPATIAL REASONING ENDPOINT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/assistant/spatial")
async def spatial_reasoning(request: SpatialQueryRequest):
    """
    Spatial reasoning endpoint - understands map like a human
    
    Examples:
    - "أين الأصول المعطلة في هذه المنطقة؟"
    - "أقرب محطة ضخ من هنا"
    - "المناطق عالية المخاطر في الخريطة"
    """
    try:
        # Use spatial reasoning engine
        from spatial_reasoning_engine import SpatialReasoningEngine
        
        db_pool = get_pool()
        spatial_engine = SpatialReasoningEngine(db_pool)
        
        result = await spatial_engine.reason_spatial_query(
            query=request.query,
            bounds=request.bounds,
            visible_assets=request.asset_ids
        )
        
        return result
        
    except Exception as e:
        logger.error(f"❌ Spatial reasoning error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MAP ACTION TRIGGER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/assistant/map-action")
async def trigger_map_action(request: MapActionRequest):
    """
    Trigger map visualization action
    
    Actions:
    - highlight_asset: تمييز أصل معين
    - zoom_to_location: التكبير على موقع
    - draw_route: رسم مسار
    - show_risk_zone: عرض منطقة خطر
    - filter_assets: تصفية الأصول
    """
    try:
        action_result = {
            "action": request.action,
            "params": request.params,
            "status": "triggered",
            "timestamp": datetime.now().isoformat()
        }
        
        logger.info(f"🗺️ Map action triggered: {request.action}")
        
        return action_result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MEMORY & KNOWLEDGE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get("/assistant/memory")
async def get_learned_knowledge(intent: Optional[str] = None, limit: int = 10):
    """
    Retrieve learned knowledge from memory
    """
    try:
        db_pool = get_pool()
        if not db_pool:
            raise HTTPException(status_code=503, detail="Database not available")
        
        memory_engine = KnowledgeMemoryEngine(db_pool)
        
        # Get frequently asked patterns
        async with db_pool.acquire() as conn:
            query = """
                SELECT 
                    knowledge_id,
                    intent,
                    question_pattern,
                    example_queries,
                    recommended_response,
                    confidence,
                    usage_count,
                    created_at
                FROM conversation_knowledge
                WHERE tenant_id = $1
            """
            
            params = ["default"]
            
            if intent:
                query += " AND intent = $2"
                params.append(intent)
            
            query += " ORDER BY usage_count DESC, confidence DESC LIMIT $" + str(len(params) + 1)
            params.append(limit)
            
            rows = await conn.fetch(query, *params)
            
            knowledge = [
                {
                    "knowledge_id": row['knowledge_id'],
                    "intent": row['intent'],
                    "pattern": row['question_pattern'],
                    "examples": row['example_queries'],
                    "response": row['recommended_response'],
                    "confidence": float(row['confidence']),
                    "usage_count": row['usage_count'],
                    "learned_at": row['created_at'].isoformat()
                }
                for row in rows
            ]
            
            return {
                "knowledge_base": knowledge,
                "total_entries": len(knowledge)
            }
        
    except Exception as e:
        logger.error(f"❌ Memory retrieval error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# HELPER FUNCTIONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def _detect_intent(question: str, context: Optional[str]) -> str:
    """Detect user intent from question"""
    q_lower = question.lower()
    
    # Spatial intents
    if any(word in q_lower for word in ['أين', 'where', 'موقع', 'location', 'قرب', 'near']):
        return 'spatial_query'
    
    if any(word in q_lower for word in ['خريطة', 'map', 'عرض', 'show', 'اظهر']):
        return 'map_interaction'
    
    # Risk/degradation intents
    if any(word in q_lower for word in ['خطر', 'risk', 'مخاطر', 'تدهور', 'degradation']):
        return 'risk_analysis'
    
    # Asset intents
    if any(word in q_lower for word in ['أصل', 'asset', 'معدة', 'equipment']):
        return 'asset_query'
    
    # Project intents
    if any(word in q_lower for word in ['مشروع', 'project']):
        return 'project_query'
    
    # General query
    return 'general_query'


def _intent_to_task_type(intent: str) -> TaskType:
    """Map intent to AI task type"""
    intent_map = {
        'spatial_query': TaskType.COMPLEX_REASONING,
        'map_interaction': TaskType.NATURAL_LANGUAGE,
        'risk_analysis': TaskType.DATA_ANALYSIS,
        'asset_query': TaskType.QUICK_QUERY,
        'project_query': TaskType.QUICK_QUERY,
        'general_query': TaskType.NATURAL_LANGUAGE
    }
    
    return intent_map.get(intent, TaskType.NATURAL_LANGUAGE)


async def _build_enhanced_prompt(
    question: str,
    context: Optional[str],
    intent: str,
    asset_id: Optional[str],
    project_id: Optional[str],
    location: Optional[Dict[str, float]]
) -> str:
    """Build enhanced prompt with context"""
    
    prompt_parts = []
    
    # System context
    prompt_parts.append("أنت مساعد ذكي لنظام إدارة المدن والبنية التحتية.")
    
    # Add spatial context if location provided
    if location:
        prompt_parts.append(f"الموقع الحالي على الخريطة: {location}")
    
    # Add asset context if provided
    if asset_id:
        prompt_parts.append(f"الأصل المحدد: {asset_id}")
    
    # Add actual question
    prompt_parts.append(f"\nالسؤال: {question}")
    
    # Add guidance based on intent
    if intent == 'spatial_query':
        prompt_parts.append("\nأجب بشكل مكاني مع ذكر المواقع والاتجاهات بدقة.")
    elif intent == 'map_interaction':
        prompt_parts.append("\nقدم إجابة قابلة للتصور على الخريطة.")
    
    return "\n".join(prompt_parts)


async def _extract_map_actions(
    response: str,
    question: str,
    asset_id: Optional[str],
    location: Optional[Dict[str, float]]
) -> List[Dict[str, Any]]:
    """Extract map actions from AI response"""
    actions = []
    
    # If asset mentioned, highlight it
    if asset_id:
        actions.append({
            "type": "highlight_asset",
            "asset_id": asset_id,
            "duration": 5000
        })
    
    # If location mentioned, zoom to it
    if location:
        actions.append({
            "type": "zoom_to_location",
            "lat": location.get('lat'),
            "lng": location.get('lng'),
            "zoom": 16
        })
    
    return actions if actions else None


async def _generate_spatial_insights(
    question: str,
    location: Optional[Dict[str, float]],
    asset_id: Optional[str]
) -> List[Dict[str, Any]]:
    """Generate spatial insights for map"""
    
    insights = []
    
    # Get intelligence orchestrator
    db_pool = get_pool()
    if db_pool:
        orchestrator = get_intelligence_orchestrator(db_pool)
        
        # Get nearby risks
        # This would query spatial data
        insights.append({
            "type": "nearby_risks",
            "message": "جاري تحليل المخاطر في المنطقة..."
        })
    
    return insights if insights else None
