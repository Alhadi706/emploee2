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
    """Main AI assistant query request"""
    question: str = Field(..., description="السؤال أو الأمر")
    context: Optional[str] = Field(None, description="السياق: 'map', 'assets', 'projects'")
    asset_id: Optional[str] = Field(None, description="معرف الأصل (للاستعلامات المتعلقة بأصل معين)")
    project_id: Optional[str] = Field(None, description="معرف المشروع")
    project_name: Optional[str] = Field(None, description="اسم المشروع الحالي")
    layer_id: Optional[str] = Field(None, description="معرف الطبقة النشطة")
    layer_name: Optional[str] = Field(None, description="اسم الطبقة النشطة")
    feature_count: Optional[int] = Field(None, description="عدد العناصر في الطبقة النشطة")
    visible_layer_names: Optional[List[str]] = Field(None, description="أسماء الطبقات المرئية على الخريطة")
    module: Optional[str] = Field(None, description="الوحدة/الصفحة الحالية")
    location: Optional[Dict[str, float]] = Field(None, description="الموقع الحالي على الخريطة")
    language: str = Field("ar", description="اللغة: 'ar' أو 'en'")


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
    """Unified assistant response"""
    response: str
    model_used: str
    latency_ms: int
    map_actions: Optional[List[Dict[str, Any]]] = None
    knowledge_learned: Optional[bool] = None
    spatial_insights: Optional[List[Dict[str, Any]]] = None
    confidence: float = 1.0
    

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MAIN ASK ENDPOINT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/ask", response_model=AssistantResponse)
async def ask_assistant(request: AskRequest):
    """
    Main AI assistant endpoint with NEW Response Synthesis Layer
    
    NEW Features (Phase: Response Synthesis):
    - Automatic Response Synthesis using LLM after tool execution
    - Context-aware multi-turn conversations
    - Smart response types (count, list, location)
    - Map action detection and generation
    - Follow-up query resolution
    
    Flow:
        User Question → Orchestrator → Tool Execution → LLM Synthesis → Natural Response
    """
    start_time = time.time()
    conversation_id = f"conv_{uuid.uuid4().hex[:12]}"
    
    try:
        # Get Orchestrator (NEW)
        from ai_orchestrator import get_orchestrator
        from db_pool import get_pool as get_db_pool
        
        pool = get_db_pool()
        ai_router = get_ai_router()
        orchestrator = get_orchestrator(db_pool=pool, llm_router=ai_router)
        
        # Build workspace summary for LLM context
        workspace_parts = []
        if request.project_name:
            workspace_parts.append(f"المشروع: {request.project_name}")
        elif request.project_id:
            workspace_parts.append(f"معرف المشروع: {request.project_id}")
        if request.layer_name:
            workspace_parts.append(f"الطبقة النشطة: {request.layer_name}")
        if request.feature_count is not None:
            workspace_parts.append(f"عدد العناصر في الطبقة: {request.feature_count}")
        if request.visible_layer_names:
            workspace_parts.append(f"الطبقات المرئية: {', '.join(request.visible_layer_names)}")
        if request.module:
            workspace_parts.append(f"الوحدة: {request.module}")
        workspace_summary = " | ".join(workspace_parts) if workspace_parts else None

        # Build context dict
        context = {
            "session_id": conversation_id,
            "asset_id": request.asset_id,
            "project_id": request.project_id,
            "project_name": request.project_name,
            "layer_id": request.layer_id,
            "layer_name": request.layer_name,
            "feature_count": request.feature_count,
            "visible_layer_names": request.visible_layer_names or [],
            "module": request.module or "engineering-workspace",
            "location": request.location,
            "workspace_context": workspace_summary,
        }
        
        # Process through orchestrator (NEW - includes synthesis)
        logger.info(f"🎭 [ASK_ENDPOINT] Processing through orchestrator with synthesis")
        result = await orchestrator.process(
            question=request.question,
            user_id="api_user",  # Default user_id
            context=context
        )
        
        # Extract response
        latency_ms = int((time.time() - start_time) * 1000)
        
        # Format spatial_insights properly
        response_type = result.get("metadata", {}).get("response_type")
        spatial_insights = None
        if response_type:
            spatial_insights = [{"type": response_type}]
        
        # Orchestrator returns actions/map_commands, not map_actions directly
        map_actions = (
            result.get("map_actions")
            or result.get("actions")
            or result.get("map_commands")
            or None
        )

        return AssistantResponse(
            response=result.get("response", "تم معالجة الطلب بنجاح."),
            model_used=result.get("metadata", {}).get("llm_provider", "groq"),
            latency_ms=latency_ms,
            map_actions=map_actions if map_actions else None,
            knowledge_learned=True,
            spatial_insights=spatial_insights,
            confidence=result.get("confidence", 0.95)
        )
        
    except Exception as e:
        logger.error(f"❌ Ask endpoint error: {e}")
        raise HTTPException(status_code=500, detail=f"AI processing failed: {str(e)}")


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
