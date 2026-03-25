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
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
import logging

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
    """Main ask endpoint request model"""
    question: str
    user_id: str
    employee_type: Optional[str] = "generic"
    context: Optional[Dict[str, Any]] = {}


class DigitalEmployeeResponse(BaseModel):
    """Legacy chat response model"""
    answer: str
    source: str
    confidence: float
    task_id: Optional[str] = None
    status: str
    brain_decision: Dict[str, Any]


class AskResponse(BaseModel):
    """Main ask endpoint response model"""
    answer: str
    mode: str
    confidence: float
    metadata: Dict[str, Any]
    suggestions: Optional[List[str]] = None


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


@router.post("/chat", response_model=DigitalEmployeeResponse)
async def chat_endpoint(query: UserQuery):
    """
    DEPRECATED: Legacy endpoint for backward compatibility.
    
    This endpoint now routes ALL requests to /ask (PHASE D.1).
    All responses come from ResponseOrchestrator.
    
    MIGRATION PATH:
    - Old clients using /chat will continue to work
    - Response format adapted from /ask to maintain compatibility
    - Recommended: Update clients to use /ask directly
    
    LOCK: PHASE_D1_ROUTING_LOCKED
    """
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


@router.post("/ask", response_model=AskResponse)
async def ask_endpoint(request: AskRequest):
    """
    INTELLIGENT AI ASSISTANT ENDPOINT V3.0 (Orchestrated)
    
    NEW: Uses centralized AI Orchestrator for all operations
    
    Architecture:
    1. Question → Intent Detection → Task Planning → Execution → Synthesis
    2. Unified response format across all tools
    3. Comprehensive error handling
    
    Flow:
        User Request
        → AI Orchestrator (NEW)
          → Intent Engine
          → Task Planner
          → Execution Engine
          → Response Synthesis
        → Unified Response
    
    Backward compatible with V2.0 API format.
    """
    try:
        # Import AI Orchestrator (NEW - centralized layer)
        try:
            from ai_orchestrator import get_orchestrator
            from db import get_pool
            from ai_model_router import AIModelRouter
            
            ORCHESTRATOR_AVAILABLE = True
        except ImportError as e:
            ORCHESTRATOR_AVAILABLE = False
            logger.warning(f"⚠️ AI Orchestrator not available: {e}, using legacy fallback")
        
        logger.info(f"🤖 [AI_ROUTER_V3] Question from user {request.user_id}: {request.question[:100]}")
        logger.info(f"📊 [AI_ROUTER_V3] Request context: {request.context}")
        logger.info(f"👤 [AI_ROUTER_V3] Employee type: {request.employee_type}")
        
        # NEW: Use AI Orchestrator (centralized coordination)
        if ORCHESTRATOR_AVAILABLE:
            logger.info("🎭 [AI_ROUTER_V3] Using AI Orchestrator (NEW)")
            
            pool = get_pool()
            llm_router = AIModelRouter()
            
            orchestrator = get_orchestrator(db_pool=pool, llm_router=llm_router)
            
            # Process through orchestrator
            logger.info(f"⚙️ [AI_ROUTER_V3] Processing through orchestrator...")
            start_time = time.time()
            result = await orchestrator.process(
                question=request.question,
                user_id=request.user_id,
                context=request.context or {}
            )
            processing_time = (time.time() - start_time) * 1000
            logger.info(f"✅ [AI_ROUTER_V3] Orchestrator completed in {processing_time:.2f}ms")
            logger.info(f"📤 [AI_ROUTER_V3] Response type: {result.get('metadata', {}).get('response_type')}")
            logger.info(f"🔧 [AI_ROUTER_V3] Tools used: {result.get('metadata', {}).get('tools_used', [])}")
            
            # Map orchestrator response to API response format
            return {
                "answer": result.get("response", "عذراً، لم أتمكن من معالجة السؤال"),
                "mode": result.get("mode", result.get("metadata", {}).get("llm_provider", "orchestrator")),
                "confidence": result.get("confidence", result.get("metadata", {}).get("confidence", 0.8)),
                "metadata": {
                    "user_id": request.user_id,
                    "employee_type": request.employee_type,
                    "architecture": "orchestrator_v3",
                    "intent": result.get("metadata", {}).get("intent"),
                    "tools_used": result.get("metadata", {}).get("tools_used", []),
                    "processing_time_ms": result.get("metadata", {}).get("processing_time_ms", 0),
                    "actions": result.get("actions", []),
                    "map_commands": result.get("map_commands", []),
                    "llm_provider": result.get("llm_provider", result.get("metadata", {}).get("llm_provider")),
                    "mode": result.get("mode", "unknown"),
                    **result.get("metadata", {})
                },
                "suggestions": [
                    "كم عदد المشاريع؟",
                    "ما هي الأصول الحرجة؟",
                    "أعمال الصيانة العاجلة",
                    "إحصائيات النظام"
                ]
            }
        
        # FALLBACK: Legacy routing (backward compatibility)
        else:
            logger.info("📋 Using legacy routing (fallback)")
            try:
                from llm_intelligent_router import route_with_llm
                from db import get_pool
                
                pool = get_pool()
                result = await route_with_llm(
                    question=request.question,
                    user_id=request.user_id,
                    db_pool=pool,
                    context=request.context
                )
            except ImportError:
                from intelligent_query_router import route_intelligent_query
                from db import get_pool
                
                pool = get_pool()
                result = await route_intelligent_query(
                    question=request.question,
                    user_id=request.user_id,
                    db_pool=pool
                )
            
            # Format legacy response
            return {
                "answer": result.get("answer", "عذراً، لم أتمكن من معالجة السؤال"),
                "mode": result.get("llm_provider", result.get("intent", "legacy")),
                "confidence": result.get("confidence", 0.7),
                "metadata": {
                    "user_id": request.user_id,
                    "employee_type": request.employee_type,
                    "architecture": "legacy",
                    "tool_used": result.get("tool_used"),
                    "processing_time_ms": result.get("processing_time_ms", 0),
                    "llm_provider": result.get("llm_provider", "none"),
                    **result.get("metadata", {})
                },
                "suggestions": [
                    "كم عدد المشاريع؟",
                    "ما هي الأصول الحرجة؟",
                    "أعمال الصيانة العاجلة",
                    "إحصائيات النظام"
                ]
            }
        
    except ImportError as e:
        logger.error(f"❌ [AI_ROUTER] Missing dependency: {e}")
        
        # Fallback to basic response
        return {
            "answer": "🤖 **مساعد الذكاء الرقمي**\n\n"
                     "يمكنني مساعدتك في:\n"
                     "• الاستعلام عن المشاريع والأصول\n"
                     "• تحليل المخاطر والصيانة\n"
                     "• إحصائيات النظام\n\n"
                     "فقط اسألني!",
            "mode": "fallback",
            "confidence": 0.5,
            "metadata": {
                "error": str(e),
                "user_id": request.user_id,
                "employee_type": request.employee_type
            },
            "suggestions": [
                "كم عدد المشاريع؟",
                "ما هي الأصول الحرجة؟",
                "أعمال الصيانة العاجلة"
            ]
        }
        
    except Exception as e:
        logger.error(f"❌ [AI_ROUTER] Error in ask endpoint: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error processing question: {str(e)}"
        )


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


@router.post("/api/executive/chat", response_model=ExecutiveChatResponse)
async def executive_chat(request: ExecutiveChatRequest):
    """
    EXECUTIVE PARTNER v2.0 - Conversational AI
    
    Transforms brain from "answering machine" to "executive partner"
    
    Features:
    - Understands context (emotions, roles, conversation flow)
    - Executes real commands (add projects, send reports)
    - Talks naturally (not robotic!)
    - Remembers conversations
    - Suggests next steps intelligently
    
    Example:
        Request: "مرحبا!"
        Response: "أهلاً! شلون أقدر أساعدك اليوم؟ 🤝"
        
        Request: "أضف مشروع اسمه مستشفى طرابلس في الهضبة"
        Response: "✅ تمت إضافة المشروع. حمّلت له 5 طبقات افتراضية"
    
    Returns:
        ExecutiveChatResponse with natural message + context + execution result
    """
    from main import EXECUTIVE_PARTNER_ENABLED, executive_partner
    
    if not EXECUTIVE_PARTNER_ENABLED or executive_partner is None:
        raise HTTPException(
            status_code=503,
            detail="Executive Partner not available. Check system configuration."
        )
    
    try:
        # Call Executive Partner
        response = await executive_partner.chat(
            message=request.message,
            user_id=request.user_id,
            session_data=request.session_data
        )
        
        return ExecutiveChatResponse(**response)
        
    except Exception as e:
        logger.error(f"❌ Executive chat error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error in executive chat: {str(e)}"
        )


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
    🤖 AI-Powered Analytics Query Endpoint (READ-ONLY)
    
    Ask questions about your projects, datasets, and assets using natural language.
    The AI maps your question to predefined database queries.
    
    **PHASE 4: This endpoint is READ-ONLY and all queries are audited.**
    
    Examples:
    - "Show project 1 summary"
    - "What are the top projects?"
    - "Show recent uploads"
    - "كل المشاريع" (Show all projects in Arabic)
    """
    if not AI_QUERY_ENABLED:
        raise HTTPException(
            status_code=503,
            detail="AI Query Service not available. Check system configuration."
        )
    
    try:
        pool = get_pool()
        
        # Build context
        context = {
            "user_id": query_request.user_id,
            "project_id": query_request.project_id
        }
        
        # Execute query
        response = await execute_ai_query(pool, query_request.question, context)
        
        # PHASE 4: Audit the AI query
        await audit_ai_query(request, query_request.question, response)
        
        # Format as text if requested
        formatted_text = None
        if query_request.format == "text":
            formatted_text = format_response_as_text(response)
        
        return AnalyticsQueryResponse(
            status=response["status"],
            question=response["question"],
            pattern=response.get("pattern"),
            description=response.get("description"),
            data=response.get("data"),
            record_count=response.get("record_count", 0),
            formatted_text=formatted_text
        )
    
    except Exception as e:
        logger.error(f"❌ AI query error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error executing AI query: {str(e)}"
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
