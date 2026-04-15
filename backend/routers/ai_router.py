"""
AI & Chat Router

This module contains all AI/Chat-related endpoints including:
- Legacy /chat endpoint (backward compatibility)
- Main /ask endpoint (PHASE D.1 Governed)
- Feedback API (Learning Brain)
- Executive Partner conversational AI
- Analytics & Read-Only AI Query Service (PHASE 3)
- PHASE 4: All AI endpoints are READ-ONLY and audited

Originally extracted from main.py to improve maintainability.
"""
import os
import time
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
import logging

try:
    from core.api_key_auth import require_staff_api_key
    _API_KEY_DEP = [Depends(require_staff_api_key)]
except ImportError:
    _API_KEY_DEP = []
    logging.warning("⚠️ [AI Router] api_key_auth not found — /ask is UNPROTECTED")

# Import database and AI services
try:
    from db import get_pool
    from ai_query_service import execute_ai_query, get_available_queries, format_response_as_text
    from governance import log_action, ActionType, extract_user_id_from_request, get_user_role
    AI_QUERY_ENABLED = True
except Exception as e:
    AI_QUERY_ENABLED = False
    logging.warning(f"⚠️ AI Query Service not available: {e}")

# Setup logger
logger = logging.getLogger(__name__)

# ─── LEGACY ENDPOINTS GUARD ───────────────────────────────────────────────────
# DEPRECATED: /chat و /ask (هذا الملف) تم إيقافهم — يُستخدم /api/v1/ask بدلاً.
# لتمكين الـ endpoints القديمة مؤقتاً (للطوارئ فقط): USE_LEGACY_ENDPOINTS=true
# ─────────────────────────────────────────────────────────────────────────────
_USE_LEGACY_ENDPOINTS = os.getenv("USE_LEGACY_ENDPOINTS", "false").lower() == "true"

# Router setup
router = APIRouter()


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PHASE 4: AI QUERY AUDIT WRAPPER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def audit_ai_query(request: Request, question: str, response: Dict) -> None:
    """Log AI query to audit log"""
    try:
        if AI_QUERY_ENABLED:
            pool = get_pool()
            user_id = extract_user_id_from_request(request)
            user_role = await get_user_role(pool, user_id)
            
            await log_action(
                pool=pool,
                user_id=user_id,
                user_role=user_role,
                action_type=ActionType.AI_QUERY,
                endpoint=str(request.url.path),
                method=request.method,
                request_body={"question": question},
                response_status=200,
                metadata={
                    "pattern": response.get("pattern"),
                    "status": response.get("status"),
                    "record_count": response.get("record_count", 0)
                }
            )
    except Exception as e:
        logger.error(f"❌ Failed to audit AI query: {e}")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# REQUEST/RESPONSE MODELS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class UserQuery(BaseModel):
    """Legacy chat request model"""
    question: str
    user_id: str
    employee_type: Optional[str] = "generic"


class AskRequest(BaseModel):
    """
    Main ask endpoint request model — Phase 2A: GIS context fields added

    يقبل هذا الـ endpoint الآن حقول GIS الصريحة بجانب حقل context العام.
    الأولوية: حقل صريح على مستوى أعلى → حقل داخل context dict.
    """
    question: str
    user_id: str
    employee_type: Optional[str] = "generic"
    context: Optional[Dict[str, Any]] = None  # generic passthrough أو context dict

    # Phase 2A: حقول GIS الصريحة — تُمرَّر للدماغ دون فقدان
    project_id: Optional[str] = None
    project_name: Optional[str] = None
    site_id: Optional[str] = None
    layer_id: Optional[str] = None
    layer_name: Optional[str] = None
    map_bounds: Optional[Dict[str, Any]] = None
    editing_state: Optional[str] = None
    visible_layers: Optional[List[str]] = None
    feature_count: Optional[int] = None
    last_user_actions: Optional[List[str]] = None
    module: Optional[str] = None
    location: Optional[Dict[str, float]] = None


class DigitalEmployeeResponse(BaseModel):
    """Legacy chat response model"""
    answer: str
    source: str
    confidence: float
    task_id: Optional[str] = None
    status: str
    brain_decision: Dict[str, Any]


class AskResponse(BaseModel):
    """Main ask endpoint response model — Phase 13D: structured contract with error field"""
    answer: Optional[str] = None   # Phase 13D: None in error cases (no hardcoded text)
    mode: str = "unknown"
    confidence: float = 0.0
    metadata: Dict[str, Any] = {}
    suggestions: Optional[List[str]] = None
    # Phase 12: unified response contract — no channel strips these
    response: Optional[str] = None          # alias of answer for gateway compat
    decision: Optional[Dict[str, Any]] = None    # Phase 10: grounded decision
    prediction: Optional[Dict[str, Any]] = None  # Phase 11A: trend prediction
    simulation: Optional[Dict[str, Any]] = None  # Phase 11B: scenario simulation
    map_actions: Optional[List[Dict[str, Any]]] = None  # map commands
    # Phase 13D: structured error — replaces all hardcoded fallback text
    error: Optional[Dict[str, Any]] = None  # {code, message, details} or null
    # S9.1 / S10: broker context + quantified intelligence (null if not triggered)
    data: Optional[Dict[str, Any]] = None


class FeedbackRequest(BaseModel):
    """Request model for feedback submission"""
    interaction_id: str
    feedback_score: int  # 1-5 rating
    feedback_text: Optional[str] = None
    user_id: Optional[str] = None


class FeedbackResponse(BaseModel):
    """Response model for feedback submission"""
    success: bool
    action_taken: str
    learning_applied: bool
    message: str
    details: Dict[str, Any]


class ExecutiveChatRequest(BaseModel):
    """Request model for Executive Partner chat"""
    message: str
    user_id: Optional[str] = "default_user"
    session_data: Optional[Dict[str, Any]] = None


class ExecutiveChatResponse(BaseModel):
    """Response model for Executive Partner chat"""
    message: str
    context: Dict[str, Any]
    executed: bool
    execution_result: Optional[Dict[str, Any]] = None
    suggestions: List[str]
    metadata: Dict[str, Any]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


@router.post("/chat", response_model=DigitalEmployeeResponse, dependencies=_API_KEY_DEP)
async def chat_endpoint(query: UserQuery):
    """
    ⛔ DEPRECATED [2026-04-14] — Legacy endpoint. مؤقوف بـ USE_LEGACY_ENDPOINTS=false.
    استخدم POST /api/v1/ask بدلاً من هذا.
    """
    if not _USE_LEGACY_ENDPOINTS:
        raise HTTPException(
            status_code=410,
            detail="⛔ LEGACY_ENDPOINT_DISABLED: استخدم POST /api/v1/ask — /chat مؤقوف (USE_LEGACY_ENDPOINTS=false)",
        )
    # Route through /ask (the ONLY governed path)
    ask_request = AskRequest(
        question=query.question,
        user_id=str(query.user_id),
        employee_type=query.employee_type,
        context={}
    )
    
    # Get governed response from /ask
    ask_response = await ask_endpoint(ask_request)
    
    # Adapt to old response format for backward compatibility
    return {
        "answer": ask_response["answer"],
        "source": f"orchestrator_{ask_response['mode']}",
        "confidence": ask_response["confidence"],
        "task_id": None,
        "status": "final",
        "brain_decision": ask_response.get("metadata", {})
    }


@router.post("/ask", response_model=AskResponse, dependencies=_API_KEY_DEP)
async def ask_endpoint(request: AskRequest, http_request: Request = None):
    """
    ⛔ DEPRECATED [2026-04-14] — هذا الـ endpoint مؤقوف بـ USE_LEGACY_ENDPOINTS=false.
    استخدم POST /api/v1/ask (ai_assistant_api.py) بدلاً من هذا.
    """
    try:
        if not _USE_LEGACY_ENDPOINTS:
            raise HTTPException(
                status_code=410,
                detail="⛔ LEGACY_ENDPOINT_DISABLED: استخدم POST /api/v1/ask — هذا الـ endpoint مؤقوف (USE_LEGACY_ENDPOINTS=false)",
            )

        from brain_gateway_internal import normalize_from_ai_router, brain_gateway_internal

        # Phase 12: extract tenant_id from header (required by gateway)
        tenant_id = None
        if http_request is not None:
            tenant_id = http_request.headers.get("X-Tenant-ID")
        if not tenant_id:
            raise HTTPException(
                status_code=400,
                detail="TENANT_ID_REQUIRED: يجب إرسال X-Tenant-ID في كل طلب",
            )

        logger.info(f"🤖 [/ask] question from user={request.user_id}: {request.question[:80]}")

        request_data = {
            "question":      request.question,
            "user_id":       str(request.user_id or "api_user"),
            "employee_type": request.employee_type,
            "context":       request.context,
            "channel":       "web",
            "tenant_id":     tenant_id,
            # Phase 2A: حقول GIS الصريحة — أولوية على context dict
            "project_id":    request.project_id or (request.context or {}).get("project_id"),
            "project_name":  request.project_name or (request.context or {}).get("project_name"),
            "site_id":       request.site_id or (request.context or {}).get("site_id"),
            "layer_id":      request.layer_id or (request.context or {}).get("layer_id"),
            "layer_name":    request.layer_name or (request.context or {}).get("layer_name"),
            "map_bounds":    request.map_bounds or (request.context or {}).get("map_bounds"),
            "editing_state": request.editing_state or (request.context or {}).get("editing_state"),
            "visible_layers": request.visible_layers or (request.context or {}).get("visible_layers", []),
            "feature_count": request.feature_count or (request.context or {}).get("feature_count"),
            "last_user_actions": request.last_user_actions or (request.context or {}).get("last_user_actions", []),
            "module":        request.module or (request.context or {}).get("module"),
            "location":      request.location or (request.context or {}).get("location"),
        }
        norm = normalize_from_ai_router(request_data)

        result = await brain_gateway_internal(norm)

        # Phase 13D: extract response text — None means no text (not a hardcoded fallback)
        from ai_orchestrator.response_contract import extract_brain_response, ErrorCode
        meta = result.get("metadata", {})
        map_actions = (
            result.get("map_actions")
            or result.get("actions")
            or result.get("map_commands")
            or None
        )
        answer_text = extract_brain_response(result)
        if answer_text is None:
            # Phase 13D: structured error — no hardcoded Arabic fallback
            return {
                "answer":   None,
                "response": None,
                "mode":     "error",
                "confidence": 0.0,
                "metadata": {
                    "user_id":         request.user_id,
                    "architecture":    "brain_gateway_v1b",
                },
                "error": {
                    "code":    ErrorCode.LLM_EMPTY_OUTPUT.value,
                    "message": "brain_gateway returned no response text",
                    "details": {"result_keys": list(result.keys())},
                },
                "suggestions": None,
                "decision":    None,
                "prediction":  None,
                "simulation":  None,
                "map_actions": None,
            }
        return {
            "answer": answer_text,
            "response": answer_text,  # Phase 12: unified field
            "mode": meta.get("llm_provider", "orchestrator"),
            "confidence": result.get("confidence", meta.get("confidence", 0.8)),
            "metadata": {
                "user_id":             request.user_id,
                "employee_type":       request.employee_type,
                "architecture":        "brain_gateway_v1b",
                "intent":              meta.get("intent"),
                "tools_used":          meta.get("tools_used", []),
                "processing_time_ms":  meta.get("processing_time_ms", 0),
                "actions":             result.get("actions", []),
                "map_commands":        result.get("map_commands", []),
                "llm_provider":        meta.get("llm_provider"),
                "source_endpoint":     meta.get("source_endpoint"),
                "request_id":          meta.get("request_id"),
                **{k: v for k, v in meta.items() if k not in ("tools_used", "processing_time_ms", "llm_provider", "source_endpoint", "request_id", "intent")},
            },
            "suggestions": [
                "كم عدد المشاريع؟",
                "ما هي الأصول الحرجة؟",
                "أعمال الصيانة العاجلة",
                "إحصائيات النظام",
            ],
            # Phase 12: full contract — never stripped
            "decision":    result.get("decision"),
            "prediction":  result.get("prediction"),
            "simulation":  result.get("simulation"),
            "map_actions": map_actions,
            # S9.1 / S10: broker + quantified intelligence data
            "data":        result.get("data"),
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ [/ask] error: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing question: {str(e)}")


@router.post("/api/feedback", response_model=FeedbackResponse)
async def submit_feedback(request: FeedbackRequest):
    """
    PHASE 4: Submit feedback for learning brain
    
    Allows users to rate answers and help the system learn.
    
    Feedback Score:
    - 1-2: Negative → Mark for review, adjust weights
    - 3: Neutral → No action
    - 4-5: Positive → Reinforce pattern, boost confidence
    
    Returns:
        FeedbackResponse with action taken and learning status
    """
    try:
        # Import learning brain
        from brain.learning_brain import get_learning_brain
        
        learning_brain = get_learning_brain()
        
        # Validate score
        if not (1 <= request.feedback_score <= 5):
            raise HTTPException(
                status_code=400,
                detail="Feedback score must be between 1 and 5"
            )
        
        # Process feedback
        result = learning_brain.learn_from_feedback(
            interaction_id=request.interaction_id,
            feedback_score=request.feedback_score,
            feedback_text=request.feedback_text
        )
        
        return FeedbackResponse(
            success=True,
            action_taken=result.get("action_taken", "feedback_recorded"),
            learning_applied=result.get("learning_applied", False),
            message=result.get("message", "Feedback processed successfully"),
            details=result
        )
        
    except ImportError as e:
        raise HTTPException(
            status_code=503,
            detail=f"Learning Brain not available: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing feedback: {str(e)}"
        )


@router.post("/api/executive/chat")
async def executive_chat(request: ExecutiveChatRequest, http_request: Request):
    """
    EXECUTIVE PARTNER — Phase 12: redirected to brain_gateway_internal.

    All conversational AI MUST pass through brain_gateway_internal.
    Returns full response contract: response, decision, prediction, simulation, metadata, map_actions.
    """
    try:
        from brain_gateway_internal import normalize_from_ai_router, brain_gateway_internal

        # Phase 12: require X-Tenant-ID
        tenant_id = http_request.headers.get("X-Tenant-ID")
        if not tenant_id:
            raise HTTPException(
                status_code=400,
                detail="TENANT_ID_REQUIRED: يجب إرسال X-Tenant-ID في كل طلب",
            )

        logger.info(f"🤖 [/api/executive/chat] Phase 12: routing through brain_gateway_internal. message={request.message[:80]}")

        request_data = {
            "question":  request.message,
            "user_id":   str(request.user_id or "api_user"),
            "tenant_id": tenant_id,
            "channel":   "web",
            "context":   request.session_data or {},
        }
        norm = normalize_from_ai_router(request_data)
        result = await brain_gateway_internal(norm)

        meta = result.get("metadata", {})
        map_actions = (
            result.get("map_actions")
            or result.get("actions")
            or result.get("map_commands")
            or None
        )
        return {
            # ExecutiveChatResponse-compatible fields
            "message":          result.get("response", ""),
            "context":          {"request_id": meta.get("request_id"), "channel": meta.get("channel")},
            "executed":         True,
            "execution_result": None,
            "suggestions":      [],
            # Phase 12: full contract
            "response":     result.get("response", ""),
            "decision":     result.get("decision"),
            "prediction":   result.get("prediction"),
            "simulation":   result.get("simulation"),
            "map_actions":  map_actions,
            "metadata":     meta,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ [/api/executive/chat] error: {e}")
        raise HTTPException(status_code=500, detail=f"Error in executive chat: {str(e)}")


@router.get("/api/executive/stats")
async def get_executive_stats():
    """Get Executive Partner statistics"""
    from main import EXECUTIVE_PARTNER_ENABLED, executive_partner
    
    if not EXECUTIVE_PARTNER_ENABLED or executive_partner is None:
        raise HTTPException(
            status_code=503,
            detail="Executive Partner not available"
        )
    
    try:
        stats = executive_partner.get_stats()
        return {"success": True, "stats": stats}
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error getting stats: {str(e)}"
        )


@router.get("/api/executive/user-summary/{user_id}")
async def get_user_summary(user_id: str):
    """Get summary for specific user"""
    from main import EXECUTIVE_PARTNER_ENABLED, executive_partner
    
    if not EXECUTIVE_PARTNER_ENABLED or executive_partner is None:
        raise HTTPException(
            status_code=503,
            detail="Executive Partner not available"
        )
    
    try:
        summary = executive_partner.get_user_summary(user_id)
        return {"success": True, "summary": summary}
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error getting user summary: {str(e)}"
        )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PHASE 3: ANALYTICS & READ-ONLY AI QUERY SERVICE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class AnalyticsQueryRequest(BaseModel):
    """Request model for AI-powered analytics queries"""
    question: str
    user_id: Optional[str] = None
    project_id: Optional[int] = None
    format: Optional[str] = "json"  # json or text


class AnalyticsQueryResponse(BaseModel):
    """Response model for analytics queries"""
    status: str
    question: str
    pattern: Optional[str] = None
    description: Optional[str] = None
    data: Any
    record_count: int = 0
    formatted_text: Optional[str] = None
    suggestions: Optional[List[str]] = None


@router.post("/ai/query", response_model=AnalyticsQueryResponse)
async def ai_analytics_query(request: Request, query_request: AnalyticsQueryRequest):
    """
    ⛔ DEPRECATED [2026-04-14] — مُغلق نهائياً (USE_LEGACY_ENDPOINTS=false).
    كان يتجاوز brain_gateway_internal — خطر أمني. استخدم POST /api/v1/ask.
    """
    logger.warning(
        f"⛔ [LEGACY] محاولة وصول إلى /ai/query المغلق — question={str(query_request.question)[:80]}"
    )
    if not _USE_LEGACY_ENDPOINTS:
        raise HTTPException(
            status_code=410,
            detail="⛔ LEGACY_ENDPOINT_DISABLED: /ai/query مغلق (USE_LEGACY_ENDPOINTS=false). استخدم POST /api/v1/ask.",
        )
    raise HTTPException(
        status_code=410,
        detail=(
            "هذا الـ endpoint مغلق (Phase 12 — AI Channel Unification). "
            "استخدم POST /api/v1/ask لإجراء استعلاماتك."
        ),
    )


@router.get("/ai/available-queries")
async def get_ai_available_queries():
    """
    📋 Get Available Analytics Query Patterns
    
    Returns a list of all question patterns that the AI can understand,
    with examples and descriptions.
    """
    if not AI_QUERY_ENABLED:
        raise HTTPException(
            status_code=503,
            detail="AI Query Service not available"
        )
    
    try:
        queries = get_available_queries()
        return {
            "success": True,
            "total": len(queries),
            "queries": queries
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching available queries: {str(e)}"
        )


@router.get("/analytics/projects")
async def get_analytics_projects(user_id: Optional[str] = None):
    """
    📊 Get Project Analytics Summary
    
    Returns comprehensive analytics for all projects including:
    - Asset counts by type
    - Feature counts
    - Spatial extent
    """
    if not AI_QUERY_ENABLED:
        raise HTTPException(
            status_code=503,
            detail="Analytics service not available"
        )
    
    try:
        from analytics_db import get_all_projects_summary
        pool = get_pool()
        data = await get_all_projects_summary(pool, user_id)
        
        return {
            "success": True,
            "count": len(data),
            "projects": data
        }
    except Exception as e:
        logger.error(f"❌ Analytics error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching project analytics: {str(e)}"
        )


@router.get("/analytics/system-stats")
async def get_analytics_system_stats():
    """
    📈 Get System-Wide Statistics
    
    Returns overall system statistics including:
    - Total projects, datasets, assets, features
    - Active vs inactive counts
    - User counts
    """
    if not AI_QUERY_ENABLED:
        raise HTTPException(
            status_code=503,
            detail="Analytics service not available"
        )
    
    try:
        from analytics_db import get_system_statistics
        pool = get_pool()
        stats = await get_system_statistics(pool)
        
        return {
            "success": True,
            "statistics": stats
        }
    except Exception as e:
        logger.error(f"❌ Analytics error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching system statistics: {str(e)}"
        )


@router.get("/analytics/project/{project_id}")
async def get_analytics_project_detail(project_id: int):
    """
    🔍 Get Detailed Analytics for a Specific Project
    
    Returns comprehensive analytics for a single project including:
    - Asset distribution by type
    - Spatial extent and bounds
    - Feature counts and geometry types
    """
    if not AI_QUERY_ENABLED:
        raise HTTPException(
            status_code=503,
            detail="Analytics service not available"
        )
    
    try:
        from analytics_db import (
            get_project_summary,
            get_asset_distribution,
            get_project_spatial_extent,
            count_features_by_geometry_type
        )
        pool = get_pool()
        
        # Gather all project analytics
        summary = await get_project_summary(pool, project_id)
        if not summary:
            raise HTTPException(status_code=404, detail="Project not found")
        
        asset_dist = await get_asset_distribution(pool, project_id)
        spatial = await get_project_spatial_extent(pool, project_id)
        geometry_types = await count_features_by_geometry_type(pool, project_id)
        
        return {
            "success": True,
            "project_id": project_id,
            "summary": summary,
            "asset_distribution": asset_dist,
            "spatial_extent": spatial,
            "geometry_types": geometry_types
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Analytics error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching project analytics: {str(e)}"
        )
