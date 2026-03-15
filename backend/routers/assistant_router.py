"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🤖 DIGITAL ASSISTANT API ROUTER
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Human-in-the-loop AI assistant with proposal-approval-execution workflow

Endpoints:
  - POST /assistant/chat - Context-aware conversation
  - POST /assistant/propose - Create action proposal
  - GET /assistant/proposals - List user's proposals
  - POST /assistant/approve/{id} - Approve proposal
  - POST /assistant/reject/{id} - Reject proposal
  - POST /assistant/execute/{id} - Execute approved proposal
  - GET /assistant/context - Get user context
  - POST /assistant/context/clear - Clear user context
  - GET /assistant/stats - Get statistics (ADMIN)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
import logging

from db import get_pool
from digital_assistant import (
    ActionType,
    ProposalStatus,
    init_assistant_schema,
    get_user_context,
    update_user_context,
    clear_user_context,
    create_proposal,
    get_proposal,
    list_proposals,
    approve_proposal,
    reject_proposal,
    execute_proposal,
    get_proposal_statistics
)
from governance import (
    require_write_access,
    require_admin,
    get_user_role,
    log_action,
    ActionType as GovActionType
)

logger = logging.getLogger(__name__)
router = APIRouter()


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# REQUEST MODELS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class ChatRequest(BaseModel):
    """Context-aware chat message"""
    message: str = Field(..., description="User's message to assistant")
    project_id: Optional[int] = Field(None, description="Current project context")
    asset_id: Optional[int] = Field(None, description="Current asset context")


class ProposeActionRequest(BaseModel):
    """Create an action proposal"""
    action_type: str = Field(..., description="Type of action (draft_message, create_project, etc.)")
    action_description: str = Field(..., description="Human-readable description of what will be done")
    action_payload: Dict[str, Any] = Field(..., description="Action parameters")
    requires_role: Optional[str] = Field(None, description="Minimum role required (OPERATOR, ADMIN)")


class ApproveProposalRequest(BaseModel):
    """Approve a proposal"""
    proposal_id: int = Field(..., description="Proposal ID to approve")


class RejectProposalRequest(BaseModel):
    """Reject a proposal"""
    proposal_id: int = Field(..., description="Proposal ID to reject")
    reason: Optional[str] = Field(None, description="Reason for rejection")


class ExecuteProposalRequest(BaseModel):
    """Execute an approved proposal"""
    proposal_id: int = Field(..., description="Proposal ID to execute")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# HELPER FUNCTIONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def get_user_id_from_request(request: Request) -> str:
    """Extract user_id from request"""
    user_id = request.query_params.get('user_id')
    if user_id:
        return user_id
    
    user_id = request.headers.get('X-User-ID')
    if user_id:
        return user_id
    
    return "system"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/assistant/chat")
async def chat_with_assistant(
    request: Request,
    data: ChatRequest
):
    """
    💬 **Context-Aware Chat** (All authenticated users)
    
    Have a conversation with the digital assistant.
    The assistant remembers your context (last project, assets, topics).
    
    **Features:**
    - Maintains conversation history
    - Remembers recent projects and assets
    - Can propose actions based on context
    
    **Returns:**
    - Assistant's response
    - Optional: Action proposals if assistant suggests something
    
    **Note:** Assistant can propose actions but NEVER executes without approval
    """
    pool = get_pool()
    user_id = get_user_id_from_request(request)
    
    try:
        # Get user context
        context = await get_user_context(pool, user_id)
        
        # Update context with current conversation
        await update_user_context(
            pool=pool,
            user_id=user_id,
            last_project_id=data.project_id if data.project_id else context.get('last_project_id'),
            last_asset_id=data.asset_id if data.asset_id else context.get('last_asset_id'),
            add_conversation={
                "role": "user",
                "message": data.message,
                "timestamp": "now",
                "project_id": data.project_id,
                "asset_id": data.asset_id
            }
        )
        
        # Simple AI response logic (can be enhanced with LLM)
        response = _generate_assistant_response(data.message, context)
        
        # Update context with assistant response
        await update_user_context(
            pool=pool,
            user_id=user_id,
            add_conversation={
                "role": "assistant",
                "message": response["message"],
                "timestamp": "now"
            }
        )
        
        # Log interaction
        user_role = await get_user_role(pool, user_id)
        await log_action(
            pool=pool,
            user_id=user_id,
            action_type=GovActionType.AI_QUERY,
            endpoint="/assistant/chat",
            method="POST",
            user_role=user_role,
            request_body={"message": data.message[:100]},
            response_status=200
        )
        
        return {
            "success": True,
            "response": response["message"],
            "context": {
                "last_project_id": context.get('last_project_id'),
                "last_asset_id": context.get('last_asset_id'),
                "conversation_count": len(context.get('conversation_history', []))
            },
            "suggested_actions": response.get("suggested_actions", [])
        }
    
    except Exception as e:
        logger.error(f"❌ Chat failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/assistant/propose", dependencies=[Depends(require_write_access)])
async def propose_action(
    request: Request,
    data: ProposeActionRequest
):
    """
    📝 **Create Action Proposal** (OPERATOR or ADMIN)
    
    Propose an action for the assistant to execute.
    The action will NOT be executed until explicitly approved.
    
    **Supported Action Types:**
    - `draft_message` - Draft official message
    - `draft_financial_entry` - Create financial entry draft
    - `draft_maintenance_task` - Create maintenance task
    - `generate_report` - Generate structured report
    - `create_project` - Create new project
    - `ingest_data` - Ingest GIS data
    
    **Workflow:**
    1. Create proposal (this endpoint)
    2. Review proposal details
    3. Approve via `/assistant/approve/{id}`
    4. Execute via `/assistant/execute/{id}`
    
    **Returns:** proposal_id for tracking
    """
    pool = get_pool()
    user_id = get_user_id_from_request(request)
    
    try:
        # Validate action type
        try:
            action_enum = ActionType(data.action_type)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid action_type: {data.action_type}"
            )
        
        # Create proposal
        proposal_id = await create_proposal(
            pool=pool,
            user_id=user_id,
            action_type=action_enum,
            action_payload=data.action_payload,
            action_description=data.action_description,
            requires_role=data.requires_role
        )
        
        # Log to audit
        user_role = await get_user_role(pool, user_id)
        await log_action(
            pool=pool,
            user_id=user_id,
            action_type=GovActionType.WRITE,
            endpoint="/assistant/propose",
            method="POST",
            user_role=user_role,
            request_body={"action_type": data.action_type},
            response_status=200,
            metadata={"proposal_id": proposal_id}
        )
        
        logger.info(f"✅ Proposal {proposal_id} created by {user_id}")
        
        return {
            "success": True,
            "message": "Action proposed successfully. Awaiting approval.",
            "proposal_id": proposal_id,
            "status": "proposed",
            "next_steps": [
                f"Review proposal: GET /assistant/proposals?proposal_id={proposal_id}",
                f"Approve: POST /assistant/approve/{proposal_id}",
                f"Or reject: POST /assistant/reject/{proposal_id}"
            ]
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Proposal creation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/assistant/proposals")
async def list_user_proposals(
    request: Request,
    status: Optional[str] = None,
    action_type: Optional[str] = None,
    limit: int = 50
):
    """
    📋 **List Proposals** (All authenticated users)
    
    List your action proposals with optional filters.
    
    **Filters:**
    - `status`: Filter by status (proposed, approved, rejected, executed, failed)
    - `action_type`: Filter by action type
    - `limit`: Max results (default 50)
    
    **Returns:** List of proposals with status and timestamps
    """
    pool = get_pool()
    user_id = get_user_id_from_request(request)
    
    try:
        # Parse enums
        status_enum = None
        if status:
            try:
                status_enum = ProposalStatus(status)
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Invalid status: {status}")
        
        action_enum = None
        if action_type:
            try:
                action_enum = ActionType(action_type)
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Invalid action_type: {action_type}")
        
        # Get proposals
        proposals = await list_proposals(
            pool=pool,
            user_id=user_id,
            status=status_enum,
            action_type=action_enum,
            limit=limit
        )
        
        return {
            "success": True,
            "count": len(proposals),
            "proposals": proposals
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Failed to list proposals: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/assistant/approve/{proposal_id}")
async def approve_action_proposal(
    request: Request,
    proposal_id: int
):
    """
    ✅ **Approve Proposal** (Proposal owner or ADMIN)
    
    Approve a proposed action. The action will NOT be executed automatically.
    After approval, you must explicitly call `/assistant/execute/{id}`.
    
    **Two-Step Safety:**
    1. Approve (this endpoint) - Changes status to 'approved'
    2. Execute (separate call) - Actually performs the action
    
    **Returns:** Updated proposal status
    """
    pool = get_pool()
    user_id = get_user_id_from_request(request)
    
    try:
        # Get proposal to verify ownership
        proposal = await get_proposal(pool, proposal_id)
        if not proposal:
            raise HTTPException(status_code=404, detail="Proposal not found")
        
        # Verify user can approve (owner or admin)
        user_role = await get_user_role(pool, user_id)
        if proposal['user_id'] != user_id and user_role.name != 'ADMIN':
            raise HTTPException(
                status_code=403,
                detail="You can only approve your own proposals"
            )
        
        # Approve
        success = await approve_proposal(pool, proposal_id, user_id)
        
        if not success:
            raise HTTPException(
                status_code=400,
                detail="Proposal cannot be approved (already processed or not in 'proposed' state)"
            )
        
        # Log to audit
        await log_action(
            pool=pool,
            user_id=user_id,
            action_type=GovActionType.ADMIN,
            endpoint=f"/assistant/approve/{proposal_id}",
            method="POST",
            user_role=user_role,
            response_status=200,
            metadata={"proposal_id": proposal_id}
        )
        
        return {
            "success": True,
            "message": "Proposal approved. Ready for execution.",
            "proposal_id": proposal_id,
            "status": "approved",
            "next_step": f"Execute: POST /assistant/execute/{proposal_id}"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Approval failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/assistant/reject/{proposal_id}")
async def reject_action_proposal(
    request: Request,
    proposal_id: int,
    reason: Optional[str] = None
):
    """
    ❌ **Reject Proposal** (Proposal owner or ADMIN)
    
    Reject a proposed action. The action will be marked as rejected
    and will NOT be executable.
    
    **Optional:** Provide a reason for the rejection
    
    **Returns:** Updated proposal status
    """
    pool = get_pool()
    user_id = get_user_id_from_request(request)
    
    try:
        # Get proposal to verify ownership
        proposal = await get_proposal(pool, proposal_id)
        if not proposal:
            raise HTTPException(status_code=404, detail="Proposal not found")
        
        # Verify user can reject
        user_role = await get_user_role(pool, user_id)
        if proposal['user_id'] != user_id and user_role.name != 'ADMIN':
            raise HTTPException(
                status_code=403,
                detail="You can only reject your own proposals"
            )
        
        # Reject
        success = await reject_proposal(pool, proposal_id, user_id, reason)
        
        if not success:
            raise HTTPException(
                status_code=400,
                detail="Proposal cannot be rejected (already processed)"
            )
        
        # Log to audit
        await log_action(
            pool=pool,
            user_id=user_id,
            action_type=GovActionType.ADMIN,
            endpoint=f"/assistant/reject/{proposal_id}",
            method="POST",
            user_role=user_role,
            response_status=200,
            metadata={"proposal_id": proposal_id, "reason": reason}
        )
        
        return {
            "success": True,
            "message": "Proposal rejected",
            "proposal_id": proposal_id,
            "status": "rejected",
            "reason": reason
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Rejection failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/assistant/execute/{proposal_id}", dependencies=[Depends(require_write_access)])
async def execute_approved_proposal(
    request: Request,
    proposal_id: int
):
    """
    ⚡ **Execute Approved Proposal** (OPERATOR or ADMIN)
    
    Execute a proposal that has been approved.
    
    **CRITICAL SAFETY:**
    - Only executes if status == 'approved'
    - Verifies user has required role
    - Logs execution to audit_log
    - Returns execution result
    
    **Two-Step Verification:**
    1. Human approved the proposal
    2. Human explicitly requested execution
    
    **Returns:** Execution result (success, result data, or error)
    """
    pool = get_pool()
    user_id = get_user_id_from_request(request)
    
    try:
        # Execute
        result = await execute_proposal(pool, proposal_id, user_id)
        
        # Log to audit
        user_role = await get_user_role(pool, user_id)
        await log_action(
            pool=pool,
            user_id=user_id,
            action_type=GovActionType.WRITE,
            endpoint=f"/assistant/execute/{proposal_id}",
            method="POST",
            user_role=user_role,
            response_status=200 if result['success'] else 500,
            metadata={
                "proposal_id": proposal_id,
                "execution_time_ms": result.get('execution_time_ms')
            }
        )
        
        if result['success']:
            return {
                "success": True,
                "message": "Proposal executed successfully",
                "proposal_id": proposal_id,
                "result": result['result'],
                "execution_time_ms": result['execution_time_ms']
            }
        else:
            return {
                "success": False,
                "message": "Execution failed",
                "proposal_id": proposal_id,
                "error": result['error'],
                "execution_time_ms": result.get('execution_time_ms')
            }
    
    except Exception as e:
        logger.error(f"❌ Execution failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/assistant/context")
async def get_current_context(request: Request):
    """
    🧠 **Get User Context** (All authenticated users)
    
    Retrieve your current conversational context:
    - Last project you worked on
    - Last asset you viewed
    - Recent topics discussed
    - Conversation history (last 20 messages)
    
    **Returns:** User's context data
    """
    pool = get_pool()
    user_id = get_user_id_from_request(request)
    
    try:
        context = await get_user_context(pool, user_id)
        
        return {
            "success": True,
            "context": context
        }
    
    except Exception as e:
        logger.error(f"❌ Failed to get context: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/assistant/context/clear")
async def clear_conversation_context(request: Request):
    """
    🗑️ **Clear Context** (All authenticated users)
    
    Clear your conversational context and start fresh.
    
    **What gets cleared:**
    - Conversation history
    - Recent topics
    - Last project/asset references
    
    **What's preserved:**
    - Your preferences
    - Historical proposals (not deleted, just context reset)
    
    **Returns:** Confirmation
    """
    pool = get_pool()
    user_id = get_user_id_from_request(request)
    
    try:
        await clear_user_context(pool, user_id)
        
        return {
            "success": True,
            "message": "Context cleared. Starting fresh conversation."
        }
    
    except Exception as e:
        logger.error(f"❌ Failed to clear context: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/assistant/stats", dependencies=[Depends(require_admin)])
async def get_assistant_statistics(request: Request):
    """
    📊 **Assistant Statistics** (ADMIN only)
    
    Get system-wide statistics about the digital assistant:
    - Proposals by status
    - Proposals by action type
    - Recent activity (24h)
    
    **Requires:** ADMIN role
    """
    pool = get_pool()
    
    try:
        stats = await get_proposal_statistics(pool)
        
        return {
            "success": True,
            "statistics": stats
        }
    
    except Exception as e:
        logger.error(f"❌ Failed to get stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/assistant/info")
async def get_assistant_info():
    """
    ℹ️ **Assistant Information** (Public)
    
    Get information about the digital assistant system.
    """
    return {
        "success": True,
        "assistant_info": {
            "version": "1.0.0",
            "mode": "human_in_the_loop",
            "philosophy": "AI proposes, humans decide",
            "supported_actions": [
                {
                    "type": "draft_message",
                    "description": "Draft official message for review",
                    "requires_role": "OPERATOR"
                },
                {
                    "type": "draft_financial_entry",
                    "description": "Create financial entry draft",
                    "requires_role": "OPERATOR"
                },
                {
                    "type": "draft_maintenance_task",
                    "description": "Create maintenance task draft",
                    "requires_role": "OPERATOR"
                },
                {
                    "type": "generate_report",
                    "description": "Generate structured report from analytics",
                    "requires_role": "VIEWER"
                },
                {
                    "type": "create_project",
                    "description": "Create new project",
                    "requires_role": "OPERATOR"
                },
                {
                    "type": "ingest_data",
                    "description": "Ingest GIS data (manual feature)",
                    "requires_role": "OPERATOR"
                }
            ],
            "workflow": {
                "1_propose": "Create action proposal",
                "2_review": "Human reviews proposal details",
                "3_approve": "Human explicitly approves",
                "4_execute": "Human explicitly triggers execution"
            },
            "safety_features": [
                "No autonomous execution",
                "Two-step approval process (approve + execute)",
                "Role-based access control",
                "Full audit logging",
                "Proposal history tracking"
            ]
        }
    }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# AI RESPONSE GENERATION (SIMPLE LOGIC)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def _generate_assistant_response(message: str, context: Dict) -> Dict[str, Any]:
    """
    Simple rule-based response generator
    In production: Replace with LLM integration
    """
    message_lower = message.lower()
    
    # Context-aware greetings
    if any(word in message_lower for word in ['hello', 'hi', 'hey']):
        return {
            "message": f"Hello! I'm your digital assistant. I can help you with projects, data ingestion, reports, and more. What would you like to do today?",
            "suggested_actions": []
        }
    
    # Project-related queries
    if 'project' in message_lower:
        if context.get('last_project_id'):
            return {
                "message": f"I see you were working on project ID {context['last_project_id']}. Would you like to generate a report or add data to this project?",
                "suggested_actions": [
                    {
                        "action": "generate_report",
                        "description": f"Generate report for project {context['last_project_id']}"
                    }
                ]
            }
        else:
            return {
                "message": "I can help you create a new project or list existing ones. What would you like to do?",
                "suggested_actions": [
                    {
                        "action": "create_project",
                        "description": "Create a new project"
                    }
                ]
            }
    
    # Report generation
    if 'report' in message_lower:
        if context.get('last_project_id'):
            return{
                "message": f"I can generate a report for project {context['last_project_id']}. Shall I create a proposal for this?",
                "suggested_actions": [
                    {
                        "action": "generate_report",
                        "description": f"Generate analytics report for project {context['last_project_id']}"
                    }
                ]
            }
        else:
            return {
                "message": "To generate a report, I need to know which project. Please specify a project ID or work on a project first.",
                "suggested_actions": []
            }
    
    # Data ingestion
    if any(word in message_lower for word in ['ingest', 'upload', 'add data']):
        return {
            "message": "I can help you ingest data from various sources (CSV, GeoJSON, KML, or manual entry). What type of data would you like to add?",
            "suggested_actions": [
                {
                    "action": "ingest_data",
                    "description": "Create data ingestion proposal"
                }
            ]
        }
    
    # Default response
    return {
        "message": "I'm your digital assistant for managing projects, data, and reports. I can propose actions for you to approve. How can I help you today?",
        "suggested_actions": []
    }
