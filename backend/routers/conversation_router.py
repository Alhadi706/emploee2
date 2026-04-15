"""
=============================================================================
Conversational Intelligence Router
=============================================================================
Description: FastAPI router for natural language conversation interface
             with citizens, employees, and government officials
Author: Digital Employees System
Created: March 5, 2026
=============================================================================
"""

from fastapi import APIRouter, Depends, HTTPException, Body, Query

from core.api_key_auth import require_staff_api_key as require_staff_auth
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum
import logging

# Import the conversation engine
import sys
sys.path.append('..')
from conversation_engine import (
    RequestIntent, ConversationChannel, ConversationState, Language,
    ReportStatus, InterpretationResult,
    interpret_message, create_conversation_session, update_session_activity,
    get_session_context, update_session_context,
    create_citizen_report, create_operation_from_report,
    learn_from_conversation
)
from db_pool import get_pool as _get_pool


async def get_db_pool():
    """Return initialized asyncpg pool for conversation endpoints."""
    pool = _get_pool()
    if pool is None:
        raise RuntimeError("Database pool is not initialized")
    return pool

logger = logging.getLogger(__name__)
router = APIRouter()

# =============================================================================
# PYDANTIC MODELS - REQUEST
# =============================================================================

class ConversationInterpretRequest(BaseModel):
    """Request model for message interpretation"""
    message: str = Field(..., min_length=1, max_length=2000, description="User message")
    user_id: str = Field(..., min_length=1, description="User identifier")
    session_id: Optional[str] = Field(None, description="Session ID (optional for new conversation)")
    channel: str = Field(default="web", description="Communication channel")
    metadata: Optional[Dict[str, Any]] = Field(default={}, description="Additional metadata")
    
    @validator('channel')
    def validate_channel(cls, v):
        valid_channels = ['telegram', 'whatsapp', 'web', 'mobile', 'voice', 'sms']
        if v not in valid_channels:
            raise ValueError(f"Invalid channel. Must be one of: {', '.join(valid_channels)}")
        return v

class ConfirmActionRequest(BaseModel):
    """Request model for confirming an action"""
    session_id: str = Field(..., description="Session ID")
    action_id: str = Field(..., description="Action to confirm")
    confirmed: bool = Field(..., description="User confirmation")
    additional_info: Optional[Dict[str, Any]] = Field(default={}, description="Additional information")

class ReportSubmissionRequest(BaseModel):
    """Request model for direct report submission"""
    user_id: str = Field(..., description="User/Citizen ID")
    session_id: Optional[str] = Field(None, description="Session ID")
    report_type: str = Field(..., description="Report type")
    description: str = Field(..., min_length=10, description="Report description")
    location: Optional[str] = Field(None, description="Location description")
    urgency: str = Field(default="MEDIUM", description="Urgency level")
    photo_urls: Optional[List[str]] = Field(default=[], description="Photo URLs")
    
    @validator('urgency')
    def validate_urgency(cls, v):
        valid_urgencies = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW']
        if v not in valid_urgencies:
            raise ValueError(f"Invalid urgency. Must be one of: {', '.join(valid_urgencies)}")
        return v

class FeedbackRequest(BaseModel):
    """Request model for conversation feedback"""
    session_id: str = Field(..., description="Session ID")
    rating: int = Field(..., ge=1, le=5, description="Rating (1-5)")
    comment: Optional[str] = Field(None, description="Feedback comment")

# =============================================================================
# PYDANTIC MODELS - RESPONSE
# =============================================================================

class InterpretationResponse(BaseModel):
    """Response model for message interpretation"""
    intent: str
    confidence: float
    clarification_needed: bool
    extracted_entities: Dict[str, Any]
    suggested_actions: List[Dict[str, Any]]
    clarification_questions: List[str]
    response: str
    language: str
    session_id: str
    session_state: str

class ConversationHistoryItem(BaseModel):
    """Single conversation message"""
    role: str  # user, assistant, system
    message: str
    timestamp: datetime
    intent: Optional[str] = None

class ConversationHistoryResponse(BaseModel):
    """Response model for conversation history"""
    session_id: str
    user_id: str
    channel: str
    started_at: datetime
    messages: List[ConversationHistoryItem]
    current_state: str

class ReportCreationResponse(BaseModel):
    """Response model for report creation"""
    success: bool
    report_id: str
    operation_id: Optional[str] = None
    message: str
    estimated_response_time: Optional[str] = None

class SessionResponse(BaseModel):
    """Response model for session info"""
    session_id: str
    user_id: str
    channel: str
    language: str
    state: str
    message_count: int
    started_at: datetime
    last_activity: datetime

class AnalyticsResponse(BaseModel):
    """Response model for conversation analytics"""
    total_sessions: int
    active_sessions: int
    total_messages: int
    by_channel: Dict[str, int]
    by_intent: Dict[str, int]
    by_language: Dict[str, int]
    reports_created: int
    tickets_escalated: int
    avg_satisfaction: Optional[float] = None

class HealthCheckResponse(BaseModel):
    """Health check response"""
    status: str
    timestamp: datetime
    database_connected: bool
    version: str = "1.0.0"

# =============================================================================
# ENDPOINT 1: POST /api/v1/conversation/interpret
# =============================================================================

@router.post("/interpret", response_model=InterpretationResponse, tags=["Conversation"])
async def interpret_conversation_message(request: ConversationInterpretRequest):
    """
    Interpret natural language message using the Digital Brain
    
    **This is the main endpoint for conversational intelligence**
    
    **Process:**
    1. Detect language (Arabic/English)
    2. Classify intent (inquiry, citizen_report, service_request, etc.)
    3. Extract entities (location, report type, urgency)
    4. Determine if clarification is needed
    5. Generate appropriate response and suggested actions
    
    **IMPORTANT: Clarification Layer**
    - The system will ask for confirmation before executing any action
    - User must explicitly confirm before operations are created
    
    **Parameters:**
    - `message`: User message text (Arabic or English)
    - `user_id`: User identifier
    - `session_id`: Optional session ID (created if not provided)
    - `channel`: Communication channel (telegram, whatsapp, web, mobile, voice, sms)
    - `metadata`: Additional context
    
    **Returns:**
    - Interpretation result with intent, confidence, clarification questions, and suggested actions
    
    **Example:**
    ```
    User: "هناك حفرة في الطريق عند محطة البنزين"
    
    System Response:
    - Intent: citizen_report
    - Confidence: 0.85
    - Clarification: "هل تريد الإبلاغ عن حفرة في الطريق عند محطة البنزين؟"
    - Suggested Actions: [create_citizen_report]
    ```
    """
    try:
        db_pool = await get_db_pool()
        
        # Get or create session
        session_id = request.session_id
        
        if not session_id:
            # Create new session
            channel = ConversationChannel[request.channel.upper()]
            session_id = await create_conversation_session(
                db_pool=db_pool,
                user_id=request.user_id,
                channel=channel
            )
            logger.info(f"Created new session {session_id} for user {request.user_id}")
        else:
            # Update existing session activity
            await update_session_activity(db_pool, session_id, ConversationState.LISTENING)
        
        # Get session context
        context = await get_session_context(db_pool, session_id)
        
        # Interpret message
        result = await interpret_message(
            message=request.message,
            user_id=request.user_id,
            session_id=session_id,
            context=context
        )
        
        # Update context with interpretation result
        context['last_interpretation'] = {
            'intent': result.intent.value,
            'confidence': result.confidence,
            'extracted_entities': result.extracted_entities,
            'timestamp': datetime.now().isoformat()
        }
        
        # If clarification needed, mark in context
        if result.clarification_needed:
            context['awaiting_confirmation'] = True
            context['pending_action'] = result.suggested_actions[0] if result.suggested_actions else None
            session_state = ConversationState.CLARIFYING
        else:
            session_state = ConversationState.LISTENING
        
        # Update context in database
        await update_session_context(db_pool, session_id, context)
        
        # Update session state
        await update_session_activity(db_pool, session_id, session_state)
        
        return InterpretationResponse(
            intent=result.intent.value,
            confidence=result.confidence,
            clarification_needed=result.clarification_needed,
            extracted_entities=result.extracted_entities,
            suggested_actions=result.suggested_actions,
            clarification_questions=result.clarification_questions,
            response=result.response_template,
            language=result.language.value,
            session_id=session_id,
            session_state=session_state.value
        )
        
    except Exception as e:
        logger.error(f"Error interpreting message: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to interpret message: {str(e)}")

# =============================================================================
# ENDPOINT 2: POST /api/v1/conversation/confirm
# =============================================================================

@router.post("/confirm", response_model=ReportCreationResponse, tags=["Conversation"])
async def confirm_action(request: ConfirmActionRequest):
    """
    Confirm user action after clarification
    
    **This endpoint is called after the user confirms their intent**
    
    **Process:**
    1. Retrieve pending action from session context
    2. If confirmed, execute the action (e.g., create citizen report)
    3. Create infrastructure operation if applicable
    4. Return confirmation with action ID
    
    **Parameters:**
    - `session_id`: Session identifier
    - `action_id`: Action to confirm
    - `confirmed`: User confirmation (true/false)
    - `additional_info`: Optional additional information
    
    **Returns:**
    - Action result with IDs and confirmation message
    """
    try:
        db_pool = await get_db_pool()
        
        # Get session context
        context = await get_session_context(db_pool, request.session_id)
        
        if not context.get('awaiting_confirmation'):
            raise HTTPException(status_code=400, detail="No pending confirmation for this session")
        
        if not request.confirmed:
            # User declined - reset context
            context['awaiting_confirmation'] = False
            context['pending_action'] = None
            await update_session_context(db_pool, request.session_id, context)
            
            return ReportCreationResponse(
                success=False,
                report_id="",
                message="Action cancelled by user"
            )
        
        # User confirmed - execute action
        pending_action = context.get('pending_action')
        
        if not pending_action:
            raise HTTPException(status_code=400, detail="No pending action found")
        
        action_type = pending_action.get('action')
        
        if action_type == 'create_citizen_report':
            # Get user_id from session
            async with db_pool.acquire() as conn:
                session = await conn.fetchrow(
                    'SELECT user_id FROM conversation_sessions WHERE session_id = $1',
                    request.session_id
                )
            
            if not session:
                raise HTTPException(status_code=404, detail="Session not found")
            
            # Create citizen report
            params = pending_action.get('params', {})
            report_id = await create_citizen_report(
                db_pool=db_pool,
                citizen_id=session['user_id'],
                session_id=request.session_id,
                report_type=params.get('report_type', 'general'),
                description=params.get('description', ''),
                location=params.get('location'),
                urgency=params.get('urgency', 'MEDIUM'),
                photo_urls=request.additional_info.get('photo_urls', [])
            )
            
            # Create infrastructure operation
            operation_id = await create_operation_from_report(db_pool, report_id)
            
            # Clear confirmation state
            context['awaiting_confirmation'] = False
            context['pending_action'] = None
            context['last_report_id'] = report_id
            await update_session_context(db_pool, request.session_id, context)
            
            # Update session state
            await update_session_activity(db_pool, request.session_id, ConversationState.COMPLETED)
            
            # Estimate response time based on urgency
            urgency = params.get('urgency', 'MEDIUM')
            response_times = {
                'CRITICAL': '1 hour',
                'HIGH': '4 hours',
                'MEDIUM': '24 hours',
                'LOW': '72 hours'
            }
            
            return ReportCreationResponse(
                success=True,
                report_id=report_id,
                operation_id=operation_id,
                message="Report created successfully and assigned to operations team",
                estimated_response_time=response_times.get(urgency, '24 hours')
            )
        
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported action type: {action_type}")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error confirming action: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to confirm action: {str(e)}")

# =============================================================================
# ENDPOINT 3: POST /api/v1/conversation/report
# =============================================================================

@router.post("/report", response_model=ReportCreationResponse, tags=["Conversation"])
async def submit_direct_report(request: ReportSubmissionRequest):
    """
    Submit a citizen report directly (bypass conversation flow)
    
    **Use this endpoint when report details are already known**
    
    **Parameters:**
    - `user_id`: Citizen/User ID
    - `session_id`: Optional session ID
    - `report_type`: Type of report (pothole, water_leak, etc.)
    - `description`: Detailed description
    - `location`: Location description
    - `urgency`: CRITICAL, HIGH, MEDIUM, or LOW
    - `photo_urls`: Optional list of photo URLs
    
    **Returns:**
    - Report ID and operation ID
    """
    try:
        db_pool = await get_db_pool()
        
        # Get or create session
        session_id = request.session_id
        if not session_id:
            session_id = await create_conversation_session(
                db_pool=db_pool,
                user_id=request.user_id,
                channel=ConversationChannel.WEB
            )
        
        # Create report
        report_id = await create_citizen_report(
            db_pool=db_pool,
            citizen_id=request.user_id,
            session_id=session_id,
            report_type=request.report_type,
            description=request.description,
            location=request.location,
            urgency=request.urgency,
            photo_urls=request.photo_urls
        )
        
        # Create operation
        operation_id = await create_operation_from_report(db_pool, report_id)
        
        # Estimate response time
        response_times = {
            'CRITICAL': '1 hour',
            'HIGH': '4 hours',
            'MEDIUM': '24 hours',
            'LOW': '72 hours'
        }
        
        return ReportCreationResponse(
            success=True,
            report_id=report_id,
            operation_id=operation_id,
            message="Report submitted successfully",
            estimated_response_time=response_times.get(request.urgency, '24 hours')
        )
        
    except Exception as e:
        logger.error(f"Error submitting report: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to submit report: {str(e)}")

# =============================================================================
# ENDPOINT 4: GET /api/v1/conversation/session/{session_id}
# =============================================================================

@router.get("/session/{session_id}", response_model=SessionResponse, tags=["Conversation"])
async def get_session_info(session_id: str):
    """
    Get conversation session information
    
    **Parameters:**
    - `session_id`: Session identifier
    
    **Returns:**
    - Session details including state, message count, and timestamps
    """
    try:
        db_pool = await get_db_pool()
        
        async with db_pool.acquire() as conn:
            session = await conn.fetchrow('''
                SELECT session_id, user_id, channel, language, state,
                       message_count, started_at, last_activity
                FROM conversation_sessions
                WHERE session_id = $1
            ''', session_id)
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        return SessionResponse(
            session_id=str(session['session_id']),
            user_id=session['user_id'],
            channel=session['channel'],
            language=session['language'],
            state=session['state'],
            message_count=session['message_count'],
            started_at=session['started_at'],
            last_activity=session['last_activity']
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving session: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve session: {str(e)}")

# =============================================================================
# ENDPOINT 5: GET /api/v1/conversation/reports/user/{user_id}
# =============================================================================

# Arabic display helpers for citizen follow-up
_URGENCY_AR = {"CRITICAL": "حرج", "HIGH": "عالي", "MEDIUM": "متوسط", "LOW": "منخفض"}
_STATUS_AR_CR = {
    "submitted":    "تم استلام البلاغ",
    "under_review": "قيد المراجعة",
    "in_progress":  "جاري التنفيذ",
    "resolved":     "تم الحل",
    "closed":       "مغلق",
    "pending":      "في الانتظار",
    "active":       "نشط",
}


def _citizen_report_view(r: dict) -> dict:
    """Format a raw DB row into a citizen-friendly report card."""
    status = r.get("status") or "submitted"
    op_status = r.get("operation_status") or status
    return {
        "report_id":            r["report_id"],
        "report_type":          r["report_type"],
        "location":             r["location"],
        "description":          (r.get("description") or "")[:200],
        "urgency":              r["urgency"],
        "urgency_label":        _URGENCY_AR.get(r["urgency"] or "", r.get("urgency", "")),
        "status":               status,
        "status_label":         _STATUS_AR_CR.get(status, status),
        "operation_id":         r.get("operation_id"),
        "operation_status":     op_status,
        "operation_status_label": _STATUS_AR_CR.get(op_status, op_status),
        "workflow_step":        r.get("workflow_step_number"),
        "assigned_to":          r.get("assigned_user"),
        "is_assigned":          r.get("assigned_user") is not None,
        "is_resolved":          r.get("resolved_at") is not None,
        "created_at":           r.get("created_at"),
        "resolved_at":          r.get("resolved_at"),
    }


@router.get("/reports/user/{user_id}", tags=["Conversation"])
async def get_user_reports(
    user_id: str,
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(50, ge=1, le=200, description="Maximum results")
):
    """
    Get all reports submitted by a user

    **Parameters:**
    - `user_id`: User/Citizen ID
    - `status`: Optional status filter
    - `limit`: Maximum number of results

    **Returns:**
    - List of user's reports with status, workflow stage, and assignment details
    """
    try:
        db_pool = await get_db_pool()

        async with db_pool.acquire() as conn:
            query = '''
                SELECT
                    cr.report_id,
                    cr.report_type,
                    cr.location,
                    cr.description,
                    cr.urgency,
                    cr.status,
                    cr.operation_id,
                    cr.created_at,
                    cr.resolved_at,
                    io.status            AS operation_status,
                    io.assigned_entity_name,
                    wi.current_step      AS workflow_step_number,
                    ws.assigned_role,
                    ws.assigned_user
                FROM citizen_reports cr
                LEFT JOIN infrastructure_operations  io
                       ON cr.operation_id = io.operation_id
                LEFT JOIN workflow_instances wi
                       ON wi.id = io.workflow_instance_id
                      AND wi.status = \'active\'
                LEFT JOIN workflow_steps ws
                       ON ws.workflow_instance_id = wi.id
                      AND ws.step_number = wi.current_step
                WHERE cr.citizen_id = $1
            '''

            params = [user_id]

            if status:
                query += ' AND cr.status = $2'
                params.append(status)

            query += ' ORDER BY cr.created_at DESC LIMIT $' + str(len(params) + 1)
            params.append(limit)

            reports = await conn.fetch(query, *params)

        return {
            "user_id": user_id,
            "total": len(reports),
            "reports": [_citizen_report_view(dict(r)) for r in reports],
        }

    except Exception as e:
        logger.error(f"Error retrieving user reports: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve reports: {str(e)}")

# =============================================================================
# ENDPOINT 5b: GET /api/v1/conversation/reports/staff/{user_id}  (staff-only view)
# =============================================================================

@router.get("/reports/staff/{user_id}", tags=["Conversation"])
async def get_staff_report_view(
    user_id: str,
    _: str = Depends(require_staff_auth),
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(50, ge=1, le=200, description="Maximum results")
):
    """
    Staff view: all reports with full workflow, assignment, and operation details.
    Intended for internal staff portals only.
    """
    try:
        db_pool = await get_db_pool()

        async with db_pool.acquire() as conn:
            query = '''
                SELECT
                    cr.report_id,
                    cr.citizen_id,
                    cr.report_type,
                    cr.location,
                    cr.description,
                    cr.urgency,
                    cr.status,
                    cr.operation_id,
                    cr.created_at,
                    cr.resolved_at,
                    io.status            AS operation_status,
                    io.workflow_stage,
                    io.workflow_instance_id,
                    io.assigned_entity_name,
                    io.severity,
                    wi.current_step      AS workflow_step_number,
                    ws.assigned_role,
                    ws.assigned_user,
                    ws.step_type,
                    ws.status            AS step_status
                FROM citizen_reports cr
                LEFT JOIN infrastructure_operations io ON cr.operation_id = io.operation_id
                LEFT JOIN workflow_instances wi ON wi.id = io.workflow_instance_id AND wi.status = \'active\'
                LEFT JOIN workflow_steps ws
                       ON ws.workflow_instance_id = wi.id
                      AND ws.step_number = wi.current_step
                WHERE cr.citizen_id = $1
            '''
            params = [user_id]
            if status:
                query += ' AND cr.status = $2'
                params.append(status)
            query += ' ORDER BY cr.created_at DESC LIMIT $' + str(len(params) + 1)
            params.append(limit)
            reports = await conn.fetch(query, *params)

        # Staff view: enrich workflow steps but keep all fields
        try:
            from response_shaper import enrich_workflow_step_for_staff, _STATUS_STAFF, _URGENCY_AR
        except ImportError:
            enrich_workflow_step_for_staff = None

        def _staff_view(r: dict) -> dict:
            out = dict(r)
            if enrich_workflow_step_for_staff:
                from response_shaper import _STATUS_STAFF, _URGENCY_AR
                status_val = out.get("status", "")
                out["status_label"] = _STATUS_STAFF.get(status_val, status_val)
                urgency_val = out.get("urgency", "")
                out["urgency_label"] = _URGENCY_AR.get(urgency_val, urgency_val)
            return out

        return {
            "user_id": user_id,
            "total": len(reports),
            "reports": [_staff_view(dict(r)) for r in reports],
        }

    except Exception as e:
        logger.error(f"Error retrieving staff reports: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve reports: {str(e)}")

# =============================================================================
# ENDPOINT 6: POST /api/v1/conversation/feedback
# =============================================================================

@router.post("/feedback", tags=["Conversation"])
async def submit_feedback(request: FeedbackRequest):
    """
    Submit feedback for a conversation session
    
    **Parameters:**
    - `session_id`: Session identifier
    - `rating`: Rating from 1-5
    - `comment`: Optional feedback comment
    
    **Returns:**
    - Success confirmation
    """
    try:
        db_pool = await get_db_pool()
        
        # Get session and linked report
        async with db_pool.acquire() as conn:
            report = await conn.fetchrow('''
                SELECT report_id FROM citizen_reports
                WHERE session_id = $1
                ORDER BY created_at DESC
                LIMIT 1
            ''', request.session_id)
            
            if report:
                # Update report satisfaction
                await conn.execute('''
                    UPDATE citizen_reports
                    SET satisfaction_rating = $1,
                        satisfaction_comment = $2
                    WHERE report_id = $3
                ''', request.rating, request.comment, report['report_id'])
        
        return {
            "success": True,
            "message": "Feedback submitted successfully",
            "session_id": request.session_id
        }
        
    except Exception as e:
        logger.error(f"Error submitting feedback: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to submit feedback: {str(e)}")

# =============================================================================
# ENDPOINT 7: GET /api/v1/conversation/analytics
# =============================================================================

@router.get("/analytics", response_model=AnalyticsResponse, tags=["Conversation"])
async def get_conversation_analytics(
    _: str = Depends(require_staff_auth),
    days: int = Query(30, ge=1, le=365, description="Time period in days")
):
    """
    Get conversation analytics and statistics
    
    **Parameters:**
    - `days`: Time period for analysis (default: 30 days)
    
    **Returns:**
    - Comprehensive analytics including sessions, messages, reports, and satisfaction
    """
    try:
        db_pool = await get_db_pool()
        
        async with db_pool.acquire() as conn:
            # Total and active sessions
            sessions = await conn.fetchrow('''
                SELECT 
                    COUNT(*) as total,
                    COUNT(*) FILTER (WHERE state NOT IN ('completed', 'escalated')) as active
                FROM conversation_sessions
                WHERE started_at >= CURRENT_DATE - INTERVAL '%s days'
            ''' % days)
            
            # By channel
            by_channel = await conn.fetch('''
                SELECT channel, COUNT(*) as count
                FROM conversation_sessions
                WHERE started_at >= CURRENT_DATE - INTERVAL '%s days'
                GROUP BY channel
            ''' % days)
            
            # By intent
            by_intent = await conn.fetch('''
                SELECT last_intent, COUNT(*) as count
                FROM conversation_sessions
                WHERE started_at >= CURRENT_DATE - INTERVAL '%s days'
                    AND last_intent IS NOT NULL
                GROUP BY last_intent
            ''' % days)
            
            # By language
            by_language = await conn.fetch('''
                SELECT language, COUNT(*) as count
                FROM conversation_sessions
                WHERE started_at >= CURRENT_DATE - INTERVAL '%s days'
                GROUP BY language
            ''' % days)
            
            # Reports created
            reports_count = await conn.fetchval('''
                SELECT COUNT(*) FROM citizen_reports
                WHERE created_at >= CURRENT_DATE - INTERVAL '%s days'
            ''' % days)
            
            # Tickets escalated (table may not exist — degrade gracefully)
            try:
                tickets_count = await conn.fetchval('''
                    SELECT COUNT(*) FROM support_escalations
                    WHERE created_at >= CURRENT_DATE - INTERVAL '%s days'
                ''' % days)
            except Exception:
                tickets_count = 0
            
            # Average satisfaction
            avg_satisfaction = await conn.fetchval('''
                SELECT AVG(satisfaction_rating) FROM citizen_reports
                WHERE created_at >= CURRENT_DATE - INTERVAL '%s days'
                    AND satisfaction_rating IS NOT NULL
            ''' % days)
            
            # Total messages
            total_messages = await conn.fetchval('''
                SELECT SUM(message_count) FROM conversation_sessions
                WHERE started_at >= CURRENT_DATE - INTERVAL '%s days'
            ''' % days) or 0
        
        return AnalyticsResponse(
            total_sessions=sessions['total'],
            active_sessions=sessions['active'],
            total_messages=int(total_messages),
            by_channel={r['channel']: r['count'] for r in by_channel},
            by_intent={r['last_intent']: r['count'] for r in by_intent},
            by_language={r['language']: r['count'] for r in by_language},
            reports_created=reports_count,
            tickets_escalated=tickets_count,
            avg_satisfaction=float(avg_satisfaction) if avg_satisfaction else None
        )
        
    except Exception as e:
        logger.error(f"Error retrieving analytics: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve analytics: {str(e)}")

# =============================================================================
# ENDPOINT 8: GET /api/v1/conversation/health
# =============================================================================

@router.get("/health", response_model=HealthCheckResponse, tags=["Conversation"])
async def health_check():
    """
    Health check endpoint for conversational intelligence system
    
    **Returns:**
    - Health status and database connectivity
    """
    try:
        db_pool = await get_db_pool()
        
        # Test database connection
        async with db_pool.acquire() as conn:
            result = await conn.fetchval("SELECT 1")
            db_connected = (result == 1)
        
        return HealthCheckResponse(
            status="healthy" if db_connected else "degraded",
            timestamp=datetime.now(),
            database_connected=db_connected,
            version="1.0.0"
        )
        
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return HealthCheckResponse(
            status="unhealthy",
            timestamp=datetime.now(),
            database_connected=False,
            version="1.0.0"
        )

# =============================================================================
# END OF ROUTER
# =============================================================================
