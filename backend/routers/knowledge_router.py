"""
Knowledge Router - REST API for Knowledge Memory and Learning
Created: March 6, 2026
Purpose: Expose knowledge management and learning endpoints
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
import asyncpg

from knowledge_memory_engine import get_knowledge_engine


router = APIRouter(
    prefix="/api/v1/knowledge",
    tags=["knowledge", "learning"]
)


# ============================================================================
# REQUEST/RESPONSE MODELS
# ============================================================================

class FAQResponse(BaseModel):
    faq_id: str
    question: str
    answer: str
    intent: Optional[str]
    category: Optional[str]
    ask_frequency: int
    confidence: float
    source: str
    is_active: bool
    created_at: datetime


class KnowledgePatternResponse(BaseModel):
    knowledge_id: str
    intent: str
    question_pattern: str
    recommended_response: str
    confidence: float
    usage_count: int
    success_count: int
    last_used_at: Optional[datetime]


class IncidentPatternResponse(BaseModel):
    pattern_id: str
    incident_type: str
    location_type: str
    frequency: int
    time_patterns: Dict[str, Any]
    severity_distribution: Dict[str, int]
    recommended_action: Optional[str]
    average_resolution_time: Optional[int]
    confidence: float
    last_seen_at: datetime


class LearnRequest(BaseModel):
    conversation_id: str = Field(..., description="Conversation ID to learn from")
    intent: str = Field(..., description="Detected intent")
    query: str = Field(..., description="User query")
    response: str = Field(..., description="System response")
    success: bool = Field(True, description="Was response successful?")
    tenant_id: str = Field(..., description="Tenant ID")


class ImproveRequest(BaseModel):
    conversation_id: str
    original_query: str
    intent: str
    system_response: str
    human_response: str
    human_agent_id: str
    improvement_reason: str = Field(
        "escalation",
        description="Reason for improvement: escalation, correction, better_quality"
    )
    tenant_id: str


class CreateFAQRequest(BaseModel):
    question: str
    answer: str
    intent: str
    category: Optional[str] = None
    tenant_id: str


class LearningStatsResponse(BaseModel):
    period_days: int
    knowledge: Dict[str, Any]
    faqs: Dict[str, Any]
    incidents: Dict[str, Any]
    learning_events: Dict[str, int]
    improvements: Dict[str, Any]


# ============================================================================
# FAQ ENDPOINTS
# ============================================================================

@router.get("/faqs", response_model=List[FAQResponse])
async def get_faqs(
    tenant_id: str = Query(..., description="Tenant ID"),
    category: Optional[str] = Query(None, description="Filter by category"),
    intent: Optional[str] = Query(None, description="Filter by intent"),
    limit: int = Query(50, ge=1, le=200, description="Max results"),
    db_pool=Depends(lambda: get_knowledge_engine().db_pool)
):
    """
    Get list of FAQs
    
    Filters:
    - category: FAQ category
    - intent: Intent type
    - limit: Max results
    """
    
    async with db_pool.acquire() as conn:
        query_parts = ["SELECT * FROM knowledge_faqs WHERE tenant_id = $1 AND is_active = true"]
        params = [tenant_id]
        param_count = 1
        
        if category:
            param_count += 1
            query_parts.append(f"AND category = ${param_count}")
            params.append(category)
        
        if intent:
            param_count += 1
            query_parts.append(f"AND intent = ${param_count}")
            params.append(intent)
        
        query_parts.append(f"ORDER BY ask_frequency DESC LIMIT ${param_count + 1}")
        params.append(limit)
        
        query = " ".join(query_parts)
        faqs = await conn.fetch(query, *params)
        
        return [FAQResponse(**dict(faq)) for faq in faqs]


@router.get("/faqs/search", response_model=List[FAQResponse])
async def search_faqs(
    tenant_id: str = Query(..., description="Tenant ID"),
    query: str = Query(..., min_length=3, description="Search query"),
    limit: int = Query(10, ge=1, le=50)
):
    """
    Search FAQs by text query (Arabic full-text search)
    """
    
    engine = get_knowledge_engine()
    results = await engine.search_faqs(tenant_id, query, limit)
    
    return [FAQResponse(**result) for result in results]


@router.post("/faqs", response_model=Dict[str, str])
async def create_faq(request: CreateFAQRequest):
    """
    Manually create a new FAQ
    """
    
    engine = get_knowledge_engine()
    
    try:
        faq_id = await engine.create_faq_from_pattern(
            tenant_id=request.tenant_id,
            intent=request.intent,
            question=request.question,
            answer=request.answer,
            frequency=1,
            category=request.category,
            source="manual"
        )
        
        return {"faq_id": faq_id, "status": "created"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create FAQ: {str(e)}")


@router.get("/faqs/candidates", response_model=List[Dict[str, Any]])
async def get_faq_candidates(
    tenant_id: str = Query(..., description="Tenant ID"),
    min_frequency: int = Query(5, ge=1, description="Minimum frequency"),
    days_back: int = Query(30, ge=1, le=90, description="Days to look back")
):
    """
    Get FAQ candidates (frequently asked questions not yet in FAQ database)
    """
    
    engine = get_knowledge_engine()
    candidates = await engine.detect_faq_candidates(tenant_id, days_back, min_frequency)
    
    return candidates


# ============================================================================
# KNOWLEDGE PATTERN ENDPOINTS
# ============================================================================

@router.get("/patterns", response_model=List[KnowledgePatternResponse])
async def get_knowledge_patterns(
    tenant_id: str = Query(..., description="Tenant ID"),
    intent: Optional[str] = Query(None, description="Filter by intent"),
    min_confidence: float = Query(0.7, ge=0.0, le=1.0, description="Minimum confidence"),
    limit: int = Query(50, ge=1, le=200),
    db_pool=Depends(lambda: get_knowledge_engine().db_pool)
):
    """
    Get learned conversational patterns
    """
    
    async with db_pool.acquire() as conn:
        if intent:
            patterns = await conn.fetch("""
                SELECT * FROM conversation_knowledge
                WHERE tenant_id = $1 AND intent = $2 AND confidence >= $3
                ORDER BY confidence DESC, usage_count DESC
                LIMIT $4
            """, tenant_id, intent, min_confidence, limit)
        else:
            patterns = await conn.fetch("""
                SELECT * FROM conversation_knowledge
                WHERE tenant_id = $1 AND confidence >= $2
                ORDER BY confidence DESC, usage_count DESC
                LIMIT $3
            """, tenant_id, min_confidence, limit)
        
        return [KnowledgePatternResponse(**dict(p)) for p in patterns]


@router.get("/patterns/{knowledge_id}", response_model=KnowledgePatternResponse)
async def get_knowledge_pattern(
    knowledge_id: str,
    db_pool=Depends(lambda: get_knowledge_engine().db_pool)
):
    """Get specific knowledge pattern by ID"""
    
    async with db_pool.acquire() as conn:
        pattern = await conn.fetchrow("""
            SELECT * FROM conversation_knowledge
            WHERE knowledge_id = $1
        """, knowledge_id)
        
        if not pattern:
            raise HTTPException(status_code=404, detail="Knowledge pattern not found")
        
        return KnowledgePatternResponse(**dict(pattern))


@router.get("/patterns/top-performing", response_model=List[Dict[str, Any]])
async def get_top_performing_patterns(
    tenant_id: str = Query(..., description="Tenant ID"),
    limit: int = Query(10, ge=1, le=50)
):
    """
    Get top performing knowledge patterns
    (high confidence, high usage)
    """
    
    engine = get_knowledge_engine()
    patterns = await engine.get_top_performing_knowledge(tenant_id, limit)
    
    return patterns


# ============================================================================
# INCIDENT PATTERN ENDPOINTS
# ============================================================================

@router.get("/incidents/patterns", response_model=List[IncidentPatternResponse])
async def get_incident_patterns(
    tenant_id: str = Query(..., description="Tenant ID"),
    incident_type: Optional[str] = Query(None, description="Filter by incident type"),
    min_confidence: float = Query(0.6, ge=0.0, le=1.0)
):
    """
    Get learned incident patterns
    """
    
    engine = get_knowledge_engine()
    patterns = await engine.get_incident_patterns(tenant_id, incident_type, min_confidence)
    
    return [IncidentPatternResponse(**p) for p in patterns]


@router.get("/incidents/statistics", response_model=Dict[str, Any])
async def get_incident_statistics(
    tenant_id: str = Query(..., description="Tenant ID"),
    days_back: int = Query(30, ge=1, le=365),
    db_pool=Depends(lambda: get_knowledge_engine().db_pool)
):
    """
    Get incident pattern statistics
    """
    
    async with db_pool.acquire() as conn:
        stats = await conn.fetch("""
            SELECT * FROM get_incident_pattern_stats($1, $2)
        """, tenant_id, days_back)
        
        return {
            "days_back": days_back,
            "patterns": [dict(s) for s in stats]
        }


# ============================================================================
# LEARNING ENDPOINTS
# ============================================================================

@router.post("/learn", response_model=Dict[str, Any])
async def learn_from_conversation(request: LearnRequest):
    """
    Learn from a conversation
    
    This endpoint is typically called after a conversation completes.
    It analyzes the conversation and updates knowledge base.
    """
    
    engine = get_knowledge_engine()
    
    try:
        result = await engine.learn_from_conversation(
            conversation_id=request.conversation_id,
            intent=request.intent,
            query=request.query,
            response=request.response,
            success=request.success,
            tenant_id=request.tenant_id
        )
        
        return {
            "status": "learned",
            **result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Learning failed: {str(e)}")


@router.post("/improve", response_model=Dict[str, str])
async def improve_from_human_response(request: ImproveRequest):
    """
    Record human improvement over system response
    
    Called when:
    - Conversation escalated to human agent
    - Human provides better response
    - System response needs correction
    """
    
    engine = get_knowledge_engine()
    
    try:
        improvement_id = await engine.record_response_improvement(
            tenant_id=request.tenant_id,
            conversation_id=request.conversation_id,
            original_query=request.original_query,
            intent=request.intent,
            system_response=request.system_response,
            human_response=request.human_response,
            human_agent_id=request.human_agent_id,
            improvement_reason=request.improvement_reason
        )
        
        # Apply improvement to knowledge base
        applied = await engine.apply_improvement_to_knowledge(improvement_id)
        
        return {
            "improvement_id": improvement_id,
            "status": "applied" if applied else "recorded"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Improvement failed: {str(e)}")


@router.post("/record-usage/{knowledge_id}")
async def record_knowledge_usage(
    knowledge_id: str,
    success: bool = Query(..., description="Was usage successful?"),
    escalated: bool = Query(False, description="Was conversation escalated?")
):
    """
    Record usage of knowledge entry
    
    This updates usage statistics and recalculates confidence.
    """
    
    engine = get_knowledge_engine()
    
    try:
        await engine.record_knowledge_usage(knowledge_id, success, escalated)
        return {"status": "recorded", "knowledge_id": knowledge_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Recording failed: {str(e)}")


# ============================================================================
# ANALYTICS ENDPOINTS
# ============================================================================

@router.get("/statistics", response_model=LearningStatsResponse)
async def get_learning_statistics(
    tenant_id: str = Query(..., description="Tenant ID"),
    days_back: int = Query(30, ge=1, le=365, description="Days to analyze")
):
    """
    Get comprehensive learning statistics
    
    Includes:
    - Knowledge base stats
    - FAQ stats
    - Incident pattern stats
    - Learning event counts
    - Response improvement stats
    """
    
    engine = get_knowledge_engine()
    stats = await engine.get_learning_statistics(tenant_id, days_back)
    
    return LearningStatsResponse(**stats)


@router.get("/effectiveness", response_model=List[Dict[str, Any]])
async def get_knowledge_effectiveness(
    knowledge_id: Optional[str] = Query(None, description="Specific knowledge ID"),
    days_back: int = Query(30, ge=1, le=90),
    db_pool=Depends(lambda: get_knowledge_engine().db_pool)
):
    """
    Get effectiveness metrics for knowledge entries
    """
    
    async with db_pool.acquire() as conn:
        if knowledge_id:
            metrics = await conn.fetch("""
                SELECT * FROM knowledge_effectiveness
                WHERE knowledge_id = $1 
                  AND measurement_date > CURRENT_DATE - $2
                ORDER BY measurement_date DESC
            """, knowledge_id, days_back)
        else:
            metrics = await conn.fetch("""
                SELECT 
                    ke.*,
                    ck.intent,
                    ck.question_pattern
                FROM knowledge_effectiveness ke
                JOIN conversation_knowledge ck ON ke.knowledge_id = ck.knowledge_id
                WHERE ke.measurement_date > CURRENT_DATE - $1
                ORDER BY ke.user_satisfaction DESC, ke.measurement_date DESC
                LIMIT 50
            """, days_back)
        
        return [dict(m) for m in metrics]


@router.get("/learning-events", response_model=List[Dict[str, Any]])
async def get_learning_events(
    tenant_id: str = Query(..., description="Tenant ID"),
    event_type: Optional[str] = Query(
        None,
        description="Event type: pattern_learned, faq_created, response_improved, model_updated"
    ),
    days_back: int = Query(7, ge=1, le=90),
    limit: int = Query(50, ge=1, le=200),
    db_pool=Depends(lambda: get_knowledge_engine().db_pool)
):
    """
    Get learning event audit trail
    """
    
    since_date = datetime.now().date()
    
    async with db_pool.acquire() as conn:
        if event_type:
            events = await conn.fetch("""
                SELECT * FROM learning_events
                WHERE tenant_id = $1 
                  AND event_type = $2
                  AND created_at > CURRENT_TIMESTAMP - ($3 || ' days')::INTERVAL
                ORDER BY created_at DESC
                LIMIT $4
            """, tenant_id, event_type, days_back, limit)
        else:
            events = await conn.fetch("""
                SELECT * FROM learning_events
                WHERE tenant_id = $1
                  AND created_at > CURRENT_TIMESTAMP - ($2 || ' days')::INTERVAL
                ORDER BY created_at DESC
                LIMIT $3
            """, tenant_id, days_back, limit)
        
        return [dict(e) for e in events]


@router.get("/trends", response_model=Dict[str, Any])
async def get_learning_trends(
    tenant_id: str = Query(..., description="Tenant ID"),
    days_back: int = Query(90, ge=7, le=365),
    db_pool=Depends(lambda: get_knowledge_engine().db_pool)
):
    """
    Get learning trend analysis
    """
    
    async with db_pool.acquire() as conn:
        # Learning effectiveness trends
        effectiveness_trends = await conn.fetch("""
            SELECT * FROM v_learning_effectiveness
            WHERE learning_date > CURRENT_DATE - $1
            ORDER BY learning_date DESC
        """, days_back)
        
        # Incident trends
        incident_trends = await conn.fetch("""
            SELECT * FROM v_incident_trends
            WHERE tenant_id = $1
        """, tenant_id)
        
        # FAQ candidate trends
        faq_candidates = await conn.fetch("""
            SELECT * FROM v_faq_candidates
            WHERE tenant_id = $1
            ORDER BY frequency DESC
            LIMIT 20
        """, tenant_id)
    
    return {
        "days_back": days_back,
        "effectiveness_trends": [dict(e) for e in effectiveness_trends],
        "incident_trends": [dict(i) for i in incident_trends],
        "faq_candidates": [dict(f) for f in faq_candidates]
    }


# ============================================================================
# HEALTH CHECK
# ============================================================================

@router.get("/health")
async def health_check():
    """Knowledge engine health check"""
    
    try:
        engine = get_knowledge_engine()
        return {
            "status": "healthy",
            "engine_initialized": True,
            "learning_enabled": engine.learning_enabled
        }
    except RuntimeError:
        return {
            "status": "unhealthy",
            "engine_initialized": False,
            "error": "Knowledge engine not initialized"
        }
