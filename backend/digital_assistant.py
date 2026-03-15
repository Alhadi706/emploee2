"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🤖 DIGITAL ASSISTANT WITH HUMAN-IN-THE-LOOP
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Controlled AI assistant that proposes actions but NEVER executes autonomously

Core Rules:
  - NEVER execute actions without human approval
  - ALWAYS respect user roles and permissions
  - ALWAYS log proposals and executions
  - Context stored in PostgreSQL (no RAM)
  
Philosophy:
  - AI proposes, humans decide
  - Transparency over autonomy
  - Auditability over convenience
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncpg
import json
import logging
from typing import Optional, List, Dict, Any
from enum import Enum
from datetime import datetime

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENUMS & TYPES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class ProposalStatus(str, Enum):
    """Action proposal lifecycle states"""
    PROPOSED = "proposed"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXECUTED = "executed"
    FAILED = "failed"


class ActionType(str, Enum):
    """Types of actions the assistant can propose"""
    DRAFT_MESSAGE = "draft_message"
    DRAFT_FINANCIAL_ENTRY = "draft_financial_entry"
    DRAFT_MAINTENANCE_TASK = "draft_maintenance_task"
    DRAFT_INSPECTION_TASK = "draft_inspection_task"
    GENERATE_REPORT = "generate_report"
    CREATE_PROJECT = "create_project"
    INGEST_DATA = "ingest_data"
    UPDATE_ASSET = "update_asset"
    # HR Actions (Phase 7.1)
    EXPLAIN_SALARY = "explain_salary"
    ANSWER_LEAVE_BALANCE = "answer_leave_balance"
    DRAFT_LEAVE_REQUEST = "draft_leave_request"
    DRAFT_HR_REPORT = "draft_hr_report"
    # Correspondence Actions (Phase 7.2)
    DRAFT_INCOMING_LETTER = "draft_incoming_letter"
    DRAFT_OUTGOING_LETTER = "draft_outgoing_letter"
    DRAFT_INTERNAL_MEMO = "draft_internal_memo"
    SUGGEST_CORRESPONDENCE_ROUTING = "suggest_correspondence_routing"
    # Operations Actions (Phase 7.3)
    PROPOSE_MAINTENANCE_WORK_ORDER = "propose_maintenance_work_order"
    DRAFT_ASSET_DECOMMISSION_REPORT = "draft_asset_decommission_report"
    EXPLAIN_ASSET_HISTORY = "explain_asset_history"
    # Financial Actions (Phase 7.4)
    EXPLAIN_BUDGET_CONSUMPTION = "explain_budget_consumption"
    PROPOSE_BUDGET_ADJUSTMENT = "propose_budget_adjustment"
    # Dashboard Query Actions (Phase 8.0)
    EXPLAIN_DASHBOARD_INSIGHT = "explain_dashboard_insight"
    ANSWER_WHY_ASSET_RED = "answer_why_asset_red"
    ANSWER_WHY_PROJECT_RED = "answer_why_project_red"
    FIND_HIGH_COST_ASSETS = "find_high_cost_assets"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SCHEMA INITIALIZATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def init_assistant_schema(pool: asyncpg.Pool):
    """Initialize assistant schema and tables"""
    async with pool.acquire() as conn:
        # Create schema
        await conn.execute("""
            CREATE SCHEMA IF NOT EXISTS assistant;
        """)
        
        # ========================================
        # TABLE 1: user_context
        # Store conversational context per user
        # ========================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS assistant.user_context (
                id SERIAL PRIMARY KEY,
                user_id VARCHAR(255) UNIQUE NOT NULL,
                last_project_id INTEGER,
                last_asset_id INTEGER,
                last_dataset_id INTEGER,
                recent_topics JSONB DEFAULT '[]'::jsonb,
                conversation_history JSONB DEFAULT '[]'::jsonb,
                preferences JSONB DEFAULT '{}'::jsonb,
                created_at TIMESTAMP DEFAULT NOW(),
                updated_at TIMESTAMP DEFAULT NOW()
            );
            
            CREATE INDEX IF NOT EXISTS idx_user_context_user_id ON assistant.user_context(user_id);
            CREATE INDEX IF NOT EXISTS idx_user_context_updated ON assistant.user_context(updated_at);
        """)
        
        # ========================================
        # TABLE 2: action_proposals
        # Store proposed actions awaiting approval
        # ========================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS assistant.action_proposals (
                id SERIAL PRIMARY KEY,
                user_id VARCHAR(255) NOT NULL,
                action_type VARCHAR(100) NOT NULL,
                action_description TEXT,
                action_payload JSONB NOT NULL,
                status VARCHAR(50) DEFAULT 'proposed',
                proposed_at TIMESTAMP DEFAULT NOW(),
                approved_at TIMESTAMP,
                approved_by VARCHAR(255),
                rejected_at TIMESTAMP,
                rejected_by VARCHAR(255),
                rejection_reason TEXT,
                executed_at TIMESTAMP,
                execution_result JSONB,
                execution_error TEXT,
                requires_role VARCHAR(50),
                metadata JSONB DEFAULT '{}'::jsonb
            );
            
            CREATE INDEX IF NOT EXISTS idx_proposals_user_id ON assistant.action_proposals(user_id);
            CREATE INDEX IF NOT EXISTS idx_proposals_status ON assistant.action_proposals(status);
            CREATE INDEX IF NOT EXISTS idx_proposals_action_type ON assistant.action_proposals(action_type);
            CREATE INDEX IF NOT EXISTS idx_proposals_proposed_at ON assistant.action_proposals(proposed_at);
        """)
        
        # ========================================
        # TABLE 3: execution_log
        # Detailed log of all executions
        # ========================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS assistant.execution_log (
                id SERIAL PRIMARY KEY,
                proposal_id INTEGER REFERENCES assistant.action_proposals(id) ON DELETE CASCADE,
                user_id VARCHAR(255) NOT NULL,
                action_type VARCHAR(100) NOT NULL,
                executed_at TIMESTAMP DEFAULT NOW(),
                execution_duration_ms INTEGER,
                success BOOLEAN,
                result JSONB,
                error_message TEXT,
                rollback_info JSONB
            );
            
            CREATE INDEX IF NOT EXISTS idx_execution_log_proposal_id ON assistant.execution_log(proposal_id);
            CREATE INDEX IF NOT EXISTS idx_execution_log_user_id ON assistant.execution_log(user_id);
            CREATE INDEX IF NOT EXISTS idx_execution_log_executed_at ON assistant.execution_log(executed_at);
        """)
        
        logger.info("✅ Assistant schema initialized successfully")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CONTEXT MANAGEMENT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def get_user_context(pool: asyncpg.Pool, user_id: str) -> Dict[str, Any]:
    """
    Retrieve user's conversational context
    Creates context record if doesn't exist
    """
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT id, user_id, last_project_id, last_asset_id, last_dataset_id,
                   recent_topics, conversation_history, preferences, updated_at
            FROM assistant.user_context
            WHERE user_id = $1
        """, user_id)
        
        if row:
            context = dict(row)
            # Ensure JSONB fields are parsed as Python objects, not strings
            if isinstance(context.get('recent_topics'), str):
                context['recent_topics'] = json.loads(context['recent_topics'])
            if isinstance(context.get('conversation_history'), str):
                context['conversation_history'] = json.loads(context['conversation_history'])
            if isinstance(context.get('preferences'), str):
                context['preferences'] = json.loads(context['preferences'])
            return context
        
        # Create new context
        row = await conn.fetchrow("""
            INSERT INTO assistant.user_context (user_id)
            VALUES ($1)
            RETURNING id, user_id, last_project_id, last_asset_id, last_dataset_id,
                      recent_topics, conversation_history, preferences, updated_at
        """, user_id)
        
        logger.info(f"✅ Created context for user {user_id}")
        context = dict(row)
        # Ensure JSONB fields are parsed
        if isinstance(context.get('recent_topics'), str):
            context['recent_topics'] = json.loads(context['recent_topics'])
        if isinstance(context.get('conversation_history'), str):
            context['conversation_history'] = json.loads(context['conversation_history'])
        if isinstance(context.get('preferences'), str):
            context['preferences'] = json.loads(context['preferences'])
        return context


async def update_user_context(
    pool: asyncpg.Pool,
    user_id: str,
    last_project_id: int = None,
    last_asset_id: int = None,
    last_dataset_id: int = None,
    add_topic: str = None,
    add_conversation: Dict = None,
    preferences: Dict = None
):
    """Update user's context with recent activity"""
    async with pool.acquire() as conn:
        updates = []
        params = [user_id]
        param_idx = 2
        
        if last_project_id is not None:
            updates.append(f"last_project_id = ${param_idx}")
            params.append(last_project_id)
            param_idx += 1
        
        if last_asset_id is not None:
            updates.append(f"last_asset_id = ${param_idx}")
            params.append(last_asset_id)
            param_idx += 1
        
        if last_dataset_id is not None:
            updates.append(f"last_dataset_id = ${param_idx}")
            params.append(last_dataset_id)
            param_idx += 1
        
        if add_topic:
            # Add topic to recent_topics array (keep last 10)
            updates.append(f"""
                recent_topics = (
                    SELECT COALESCE(jsonb_agg(value), '[]'::jsonb)
                    FROM (
                        SELECT value FROM jsonb_array_elements_text(
                            COALESCE(recent_topics, '[]'::jsonb)
                        ) value
                        WHERE value != ${param_idx}
                        ORDER BY value DESC LIMIT 9
                    ) t
                ) || to_jsonb(ARRAY[${param_idx}])
            """)
            params.append(add_topic)
            param_idx += 1
        
        if add_conversation:
            # Add to conversation history (keep last 20)
            updates.append(f"""
                conversation_history = (
                    SELECT COALESCE(jsonb_agg(value), '[]'::jsonb)
                    FROM (
                        SELECT value FROM jsonb_array_elements(
                            COALESCE(conversation_history, '[]'::jsonb)
                        ) value
                        ORDER BY (value->>'timestamp')::timestamp DESC LIMIT 19
                    ) t
                ) || ${param_idx}::jsonb
            """)
            params.append(json.dumps([add_conversation]))
            param_idx += 1
        
        if preferences:
            updates.append(f"preferences = ${param_idx}")
            params.append(json.dumps(preferences))
            param_idx += 1
        
        if updates:
            updates.append("updated_at = NOW()")
            query = f"""
                UPDATE assistant.user_context
                SET {', '.join(updates)}
                WHERE user_id = $1
            """
            await conn.execute(query, *params)


async def clear_user_context(pool: asyncpg.Pool, user_id: str):
    """Clear user's context (reset conversation)"""
    async with pool.acquire() as conn:
        result = await conn.execute("""
            UPDATE assistant.user_context
            SET last_project_id = NULL,
                last_asset_id = NULL,
                last_dataset_id = NULL,
                recent_topics = '[]'::jsonb,
                conversation_history = '[]'::jsonb,
                updated_at = NOW()
            WHERE user_id = $1
        """, user_id)
        
        logger.info(f"✅ Cleared context for user {user_id}")
        return {"success": True, "rows_updated": int(result.split()[-1])}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ACTION PROPOSAL ENGINE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def create_proposal(
    pool: asyncpg.Pool,
    user_id: str,
    action_type: ActionType,
    action_payload: Dict[str, Any],
    action_description: str = None,
    requires_role: str = None,
    metadata: Dict = None
) -> int:
    """
    Create an action proposal (does NOT execute)
    
    Returns: proposal_id
    """
    async with pool.acquire() as conn:
        proposal_id = await conn.fetchval("""
            INSERT INTO assistant.action_proposals 
            (user_id, action_type, action_description, action_payload, 
             requires_role, status, metadata)
            VALUES ($1, $2, $3, $4, $5, 'proposed', $6)
            RETURNING id
        """, user_id, action_type.value, action_description, 
            json.dumps(action_payload), requires_role, json.dumps(metadata or {}))
        
        logger.info(f"✅ Created proposal {proposal_id}: {action_type.value} for user {user_id}")
        return proposal_id


async def get_proposal(pool: asyncpg.Pool, proposal_id: int) -> Optional[Dict[str, Any]]:
    """Get proposal details"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT id, user_id, action_type, action_description, action_payload,
                   status, proposed_at, approved_at, approved_by, rejected_at,
                   rejected_by, rejection_reason, executed_at, execution_result,
                   execution_error, requires_role, metadata
            FROM assistant.action_proposals
            WHERE id = $1
        """, proposal_id)
        
        if row:
            data = dict(row)
            # Parse JSON fields
            if data.get('action_payload'):
                data['action_payload'] = json.loads(data['action_payload']) if isinstance(data['action_payload'], str) else data['action_payload']
            if data.get('execution_result'):
                data['execution_result'] = json.loads(data['execution_result']) if isinstance(data['execution_result'], str) else data['execution_result']
            if data.get('metadata'):
                data['metadata'] = json.loads(data['metadata']) if isinstance(data['metadata'], str) else data['metadata']
            return data
        
        return None


async def list_proposals(
    pool: asyncpg.Pool,
    user_id: str = None,
    status: ProposalStatus = None,
    action_type: ActionType = None,
    limit: int = 50
) -> List[Dict[str, Any]]:
    """List action proposals with filters"""
    async with pool.acquire() as conn:
        query = """
            SELECT id, user_id, action_type, action_description, status,
                   proposed_at, approved_at, rejected_at, executed_at,
                   requires_role
            FROM assistant.action_proposals
            WHERE 1=1
        """
        params = []
        param_idx = 1
        
        if user_id:
            query += f" AND user_id = ${param_idx}"
            params.append(user_id)
            param_idx += 1
        
        if status:
            query += f" AND status = ${param_idx}"
            params.append(status.value)
            param_idx += 1
        
        if action_type:
            query += f" AND action_type = ${param_idx}"
            params.append(action_type.value)
            param_idx += 1
        
        query += f" ORDER BY proposed_at DESC LIMIT ${param_idx}"
        params.append(limit)
        
        rows = await conn.fetch(query, *params)
        return [dict(row) for row in rows]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# APPROVAL WORKFLOW
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def approve_proposal(
    pool: asyncpg.Pool,
    proposal_id: int,
    approved_by: str
) -> bool:
    """
    Approve a proposal (changes status to APPROVED)
    Does NOT execute - requires separate execute call
    """
    async with pool.acquire() as conn:
        result = await conn.execute("""
            UPDATE assistant.action_proposals
            SET status = 'approved',
                approved_at = NOW(),
                approved_by = $2
            WHERE id = $1 AND status = 'proposed'
        """, proposal_id, approved_by)
        
        rows_updated = int(result.split()[-1])
        if rows_updated > 0:
            logger.info(f"✅ Proposal {proposal_id} approved by {approved_by}")
            return True
        
        return False


async def reject_proposal(
    pool: asyncpg.Pool,
    proposal_id: int,
    rejected_by: str,
    reason: str = None
) -> bool:
    """Reject a proposal"""
    async with pool.acquire() as conn:
        result = await conn.execute("""
            UPDATE assistant.action_proposals
            SET status = 'rejected',
                rejected_at = NOW(),
                rejected_by = $2,
                rejection_reason = $3
            WHERE id = $1 AND status = 'proposed'
        """, proposal_id, rejected_by, reason)
        
        rows_updated = int(result.split()[-1])
        if rows_updated > 0:
            logger.info(f"✅ Proposal {proposal_id} rejected by {rejected_by}")
            return True
        
        return False


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# EXECUTION ENGINE (Human-Approved Actions Only)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def execute_proposal(
    pool: asyncpg.Pool,
    proposal_id: int,
    executing_user: str
) -> Dict[str, Any]:
    """
    Execute an APPROVED proposal
    
    CRITICAL: Only executes if status == 'approved'
    
    Returns:
        {
            "success": bool,
            "result": Any,
            "error": Optional[str],
            "execution_time_ms": int
        }
    """
    start_time = datetime.utcnow()
    
    # Get proposal
    proposal = await get_proposal(pool, proposal_id)
    
    if not proposal:
        return {"success": False, "error": "Proposal not found"}
    
    if proposal['status'] != ProposalStatus.APPROVED.value:
        return {
            "success": False, 
            "error": f"Proposal status is '{proposal['status']}', expected 'approved'"
        }
    
    # Verify user has permission
    if proposal['user_id'] != executing_user:
        # In production, check if executing_user has ADMIN role to execute others' proposals
        pass
    
    action_type = proposal['action_type']
    payload = proposal['action_payload']
    
    try:
        # Dispatch to appropriate executor
        if action_type == ActionType.DRAFT_MESSAGE.value:
            result = await _execute_draft_message(pool, payload)
        elif action_type == ActionType.DRAFT_FINANCIAL_ENTRY.value:
            result = await _execute_draft_financial_entry(pool, payload)
        elif action_type == ActionType.DRAFT_MAINTENANCE_TASK.value:
            result = await _execute_draft_maintenance_task(pool, payload)
        elif action_type == ActionType.GENERATE_REPORT.value:
            result = await _execute_generate_report(pool, payload)
        elif action_type == ActionType.CREATE_PROJECT.value:
            result = await _execute_create_project(pool, payload)
        elif action_type == ActionType.INGEST_DATA.value:
            result = await _execute_ingest_data(pool, payload)
        # HR Actions (Phase 7.1)
        elif action_type == ActionType.EXPLAIN_SALARY.value:
            result = await _execute_explain_salary(pool, payload)
        elif action_type == ActionType.ANSWER_LEAVE_BALANCE.value:
            result = await _execute_answer_leave_balance(pool, payload)
        elif action_type == ActionType.DRAFT_LEAVE_REQUEST.value:
            result = await _execute_draft_leave_request(pool, payload)
        elif action_type == ActionType.DRAFT_HR_REPORT.value:
            result = await _execute_draft_hr_report(pool, payload)
        # Correspondence Actions (Phase 7.2)
        elif action_type == ActionType.DRAFT_INCOMING_LETTER.value:
            result = await _execute_draft_incoming_letter(pool, payload, proposal_id)
        elif action_type == ActionType.DRAFT_OUTGOING_LETTER.value:
            result = await _execute_draft_outgoing_letter(pool, payload, proposal_id)
        elif action_type == ActionType.DRAFT_INTERNAL_MEMO.value:
            result = await _execute_draft_internal_memo(pool, payload, proposal_id)
        elif action_type == ActionType.SUGGEST_CORRESPONDENCE_ROUTING.value:
            result = await _execute_suggest_routing(pool, payload, proposal_id)
        # Operations Actions (Phase 7.3)
        elif action_type == ActionType.PROPOSE_MAINTENANCE_WORK_ORDER.value:
            result = await _execute_propose_maintenance_wo(pool, payload, proposal_id)
        elif action_type == ActionType.DRAFT_ASSET_DECOMMISSION_REPORT.value:
            result = await _execute_draft_decommission_report(pool, payload, proposal_id)
        elif action_type == ActionType.EXPLAIN_ASSET_HISTORY.value:
            result = await _execute_explain_asset_history(pool, payload, proposal_id)
        elif action_type == ActionType.EXPLAIN_BUDGET_CONSUMPTION.value:
            result = await _execute_explain_budget_consumption(pool, payload, proposal_id)
        elif action_type == ActionType.DRAFT_FINANCIAL_ENTRY.value:
            result = await _execute_draft_financial_entry(pool, payload, proposal_id)
        elif action_type == ActionType.PROPOSE_BUDGET_ADJUSTMENT.value:
            result = await _execute_propose_budget_adjustment(pool, payload, proposal_id)
        elif action_type == ActionType.EXPLAIN_DASHBOARD_INSIGHT.value:
            result = await _execute_explain_dashboard_insight(pool, payload, proposal_id)
        elif action_type == ActionType.ANSWER_WHY_ASSET_RED.value:
            result = await _execute_answer_why_asset_red(pool, payload, proposal_id)
        elif action_type == ActionType.ANSWER_WHY_PROJECT_RED.value:
            result = await _execute_answer_why_project_red(pool, payload, proposal_id)
        elif action_type == ActionType.FIND_HIGH_COST_ASSETS.value:
            result = await _execute_find_high_cost_assets(pool, payload, proposal_id)
        else:
            result = {"success": False, "error": f"Unknown action type: {action_type}"}
        
        execution_time_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
        
        # Update proposal status
        async with pool.acquire() as conn:
            await conn.execute("""
                UPDATE assistant.action_proposals
                SET status = $2,
                    executed_at = NOW(),
                    execution_result = $3,
                    execution_error = $4
                WHERE id = $1
            """, proposal_id, 
                'executed' if result.get('success') else 'failed',
                json.dumps(result.get('result')),
                result.get('error'))
            
            # Log execution
            await conn.execute("""
                INSERT INTO assistant.execution_log
                (proposal_id, user_id, action_type, execution_duration_ms, 
                 success, result, error_message)
                VALUES ($1, $2, $3, $4, $5, $6, $7)
            """, proposal_id, executing_user, action_type, execution_time_ms,
                result.get('success'), json.dumps(result.get('result')),
                result.get('error'))
        
        logger.info(f"✅ Executed proposal {proposal_id} in {execution_time_ms}ms")
        
        return {
            "success": result.get('success'),
            "result": result.get('result'),
            "error": result.get('error'),
            "execution_time_ms": execution_time_ms
        }
    
    except Exception as e:
        execution_time_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
        error_msg = str(e)
        
        # Mark as failed
        async with pool.acquire() as conn:
            await conn.execute("""
                UPDATE assistant.action_proposals
                SET status = 'failed',
                    executed_at = NOW(),
                    execution_error = $2
                WHERE id = $1
            """, proposal_id, error_msg)
            
            await conn.execute("""
                INSERT INTO assistant.execution_log
                (proposal_id, user_id, action_type, execution_duration_ms,
                 success, error_message)
                VALUES ($1, $2, $3, $4, false, $5)
            """, proposal_id, executing_user, action_type, execution_time_ms, error_msg)
        
        logger.error(f"❌ Failed to execute proposal {proposal_id}: {e}")
        
        return {
            "success": False,
            "error": error_msg,
            "execution_time_ms": execution_time_ms
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ACTION EXECUTORS (Backend Service Integration)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def _execute_draft_message(pool: asyncpg.Pool, payload: Dict) -> Dict:
    """Execute: Draft official message"""
    # In production: integrate with messaging system
    # For now: store draft in database
    
    message_draft = {
        "recipient": payload.get("recipient"),
        "subject": payload.get("subject"),
        "body": payload.get("body"),
        "drafted_at": datetime.utcnow().isoformat()
    }
    
    return {
        "success": True,
        "result": {
            "message": "Draft message created",
            "draft": message_draft
        }
    }


async def _execute_draft_financial_entry(pool: asyncpg.Pool, payload: Dict) -> Dict:
    """Execute: Create draft financial entry"""
    # Integration with finance system
    entry_draft = {
        "entry_type": payload.get("entry_type"),
        "amount": payload.get("amount"),
        "description": payload.get("description"),
        "account": payload.get("account"),
        "drafted_at": datetime.utcnow().isoformat()
    }
    
    return {
        "success": True,
        "result": {
            "message": "Financial entry draft created",
            "draft": entry_draft
        }
    }


async def _execute_draft_maintenance_task(pool: asyncpg.Pool, payload: Dict) -> Dict:
    """Execute: Create maintenance task draft"""
    task_draft = {
        "task_type": payload.get("task_type"),
        "asset_id": payload.get("asset_id"),
        "description": payload.get("description"),
        "priority": payload.get("priority", "medium"),
        "drafted_at": datetime.utcnow().isoformat()
    }
    
    return {
        "success": True,
        "result": {
            "message": "Maintenance task draft created",
            "draft": task_draft
        }
    }


async def _execute_generate_report(pool: asyncpg.Pool, payload: Dict) -> Dict:
    """Execute: Generate structured report"""
    from analytics_db import get_project_summary
    from datetime import datetime, date
    
    project_id = payload.get("project_id")
    if not project_id:
        return {"success": False, "error": "project_id required"}
    
    # Generate report using analytics
    report = await get_project_summary(pool, project_id)
    
    if report:
        # Convert datetime objects to ISO format strings for JSON serialization
        for key, value in report.items():
            if isinstance(value, (datetime, date)):
                report[key] = value.isoformat()
        
        return {
            "success": True,
            "result": {
                "message": "Report generated successfully",
                "report": report
            }
        }
    else:
        return {"success": False, "error": "Failed to generate report"}


async def _execute_create_project(pool: asyncpg.Pool, payload: Dict) -> Dict:
    """Execute: Create new project"""
    from db import create_project
    
    try:
        project_id = await create_project(
            user_id=payload.get("user_id"),
            name=payload.get("name"),
            description=payload.get("description"),
            location_lat=payload.get("location_lat"),
            location_lon=payload.get("location_lon"),
            metadata=payload.get("metadata")
        )
        
        return {
            "success": True,
            "result": {
                "message": "Project created successfully",
                "project_id": project_id
            }
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


async def _execute_ingest_data(pool: asyncpg.Pool, payload: Dict) -> Dict:
    """Execute: Ingest data (manual feature)"""
    from ingestion import ingest_manual_feature
    
    try:
        result = await ingest_manual_feature(
            pool=pool,
            project_id=payload.get("project_id"),
            user_id=payload.get("user_id"),
            asset_name=payload.get("asset_name"),
            geometry_wkt=payload.get("geometry_wkt"),
            asset_category=payload.get("asset_category"),
            metadata=payload.get("metadata"),
            description=payload.get("description")
        )
        
        return {
            "success": True,
            "result": {
                "message": "Data ingested successfully",
                "ingestion_result": result
            }
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# HR ACTION EXECUTORS (Phase 7.1)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def _execute_explain_salary(pool: asyncpg.Pool, payload: Dict) -> Dict:
    """Execute: Explain salary components for employee"""
    from hr_core import calculate_employee_salary_breakdown, get_employee_by_user_id
    
    user_id = payload.get("user_id")
    if not user_id:
        return {"success": False, "error": "user_id required"}
    
    try:
        # Get employee
        employee = await get_employee_by_user_id(pool, user_id)
        if not employee:
            return {"success": False, "error": "Employee not found"}
        
        # Calculate breakdown
        breakdown = await calculate_employee_salary_breakdown(pool, employee['id'])
        
        if "error" in breakdown:
            return {"success": False, "error": breakdown["error"]}
        
        # Generate explanation
        explanation = {
            "employee_name": f"{employee['first_name']} {employee['last_name']}",
            "base_salary": breakdown["base_salary"],
            "allowances": breakdown["allowances"],
            "total_allowances": breakdown["total_allowances"],
            "gross_salary": breakdown["gross_salary"],
            "deductions": breakdown["deductions"],
            "total_deductions": breakdown["total_deductions"],
            "net_salary": breakdown["net_salary"],
            "currency": breakdown["currency"],
            "explanation_text": f"""
Your salary breakdown:
- Base Salary: {breakdown['base_salary']} {breakdown['currency']}
- Total Allowances: {breakdown['total_allowances']} {breakdown['currency']}
  ({len(breakdown['allowances'])} allowance(s) applied)
- Gross Salary: {breakdown['gross_salary']} {breakdown['currency']}
- Total Deductions: {breakdown['total_deductions']} {breakdown['currency']}
  ({len(breakdown['deductions'])} deduction(s) applied)
- Net Salary: {breakdown['net_salary']} {breakdown['currency']}
            """.strip()
        }
        
        return {
            "success": True,
            "result": explanation
        }
    
    except Exception as e:
        return {"success": False, "error": str(e)}


async def _execute_answer_leave_balance(pool: asyncpg.Pool, payload: Dict) -> Dict:
    """Execute: Answer leave balance question"""
    from hr_core import get_employee_by_user_id
    
    user_id = payload.get("user_id")
    if not user_id:
        return {"success": False, "error": "user_id required"}
    
    try:
        employee = await get_employee_by_user_id(pool, user_id)
        if not employee:
            return {"success": False, "error": "Employee not found"}
        
        annual_balance = float(employee['annual_leave_balance'])
        sick_balance = float(employee['sick_leave_balance'])
        
        answer = {
            "employee_name": f"{employee['first_name']} {employee['last_name']}",
            "annual_leave_balance": annual_balance,
            "sick_leave_balance": sick_balance,
            "answer_text": f"""
Your current leave balances:
- Annual Leave: {annual_balance} days remaining
- Sick Leave: {sick_balance} days remaining

You can request leave through the self-service portal.
            """.strip()
        }
        
        return {
            "success": True,
            "result": answer
        }
    
    except Exception as e:
        return {"success": False, "error": str(e)}


async def _execute_draft_leave_request(pool: asyncpg.Pool, payload: Dict) -> Dict:
    """Execute: Draft leave request (returns draft, doesn't submit)"""
    leave_type = payload.get("leave_type")
    start_date = payload.get("start_date")
    end_date = payload.get("end_date")
    reason = payload.get("reason", "")
    
    if not all([leave_type, start_date, end_date]):
        return {"success": False, "error": "leave_type, start_date, and end_date required"}
    
    try:
        # Calculate days
        from datetime import datetime
        start = datetime.fromisoformat(start_date).date()
        end = datetime.fromisoformat(end_date).date()
        days = (end - start).days + 1
        
        draft = {
            "leave_type": leave_type,
            "start_date": start_date,
            "end_date": end_date,
            "days_requested": days,
            "reason": reason,
            "draft_text": f"""
Leave Request Draft:

Type: {leave_type.replace('_', ' ').title()}
Start Date: {start_date}
End Date: {end_date}
Duration: {days} day(s)
Reason: {reason}

Next Steps:
1. Review the details above
2. Submit through /hr/leave-requests endpoint
3. Wait for HR approval

Note: This is a DRAFT. The request has NOT been submitted yet.
            """.strip()
        }
        
        return {
            "success": True,
            "result": draft
        }
    
    except Exception as e:
        return {"success": False, "error": str(e)}


async def _execute_draft_hr_report(pool: asyncpg.Pool, payload: Dict) -> Dict:
    """Execute: Generate HR report (department stats, headcount, etc.)"""
    report_type = payload.get("report_type", "department_summary")
    department = payload.get("department")
    
    try:
        async with pool.acquire() as conn:
            if report_type == "department_summary":
                # Get department statistics
                stats = await conn.fetchrow("""
                    SELECT
                        p.department,
                        COUNT(e.id) as employee_count,
                        COUNT(CASE WHEN e.employment_status = 'active' THEN 1 END) as active_count,
                        AVG(EXTRACT(YEAR FROM AGE(CURRENT_DATE, e.hire_date))) as avg_tenure_years
                    FROM hr_core.employees e
                    LEFT JOIN hr_core.positions p ON e.position_id = p.id
                    WHERE ($1::text IS NULL OR p.department = $1)
                      AND e.is_active = TRUE
                    GROUP BY p.department
                """, department)
                
                if not stats:
                    return {
                        "success": True,
                        "result": {
                            "message": f"No data found for department: {department}" if department else "No employee data available"
                        }
                    }
                
                report = {
                    "report_type": "department_summary",
                    "department": stats['department'],
                    "total_employees": stats['employee_count'],
                    "active_employees": stats['active_count'],
                    "average_tenure_years": round(float(stats['avg_tenure_years']), 1) if stats['avg_tenure_years'] else 0,
                    "generated_at": datetime.utcnow().isoformat()
                }
                
                return {
                    "success": True,
                    "result": report
                }
            
            else:
                return {"success": False, "error": f"Unknown report type: {report_type}"}
    
    except Exception as e:
        return {"success": False, "error": str(e)}


# ============================================================================
# CORRESPONDENCE ACTION EXECUTORS (Phase 7.2)
# ============================================================================

async def _execute_draft_incoming_letter(pool: asyncpg.Pool, payload: Dict, proposal_id: int) -> Dict:
    """
    Execute: Draft incoming letter registration
    
    Returns draft text for user review. Does NOT create the letter in database.
    User must approve and manually create via POST /correspondence/incoming-letters
    """
    try:
        sender_name = payload.get("sender_name", "")
        sender_organization = payload.get("sender_organization", "")
        subject = payload.get("subject", "")
        recipient_department_id = payload.get("recipient_department_id")
        priority = payload.get("priority", "normal")
        
        # Get department name
        department_name = "Unknown Department"
        if recipient_department_id:
            async with pool.acquire() as conn:
                dept = await conn.fetchrow("""
                    SELECT department_name FROM admin_core.departments WHERE id = $1
                """, recipient_department_id)
                if dept:
                    department_name = dept['department_name']
        
        draft_text = f"""
📨 INCOMING LETTER DRAFT

From: {sender_name}
Organization: {sender_organization or 'N/A'}
Subject: {subject}

To Department: {department_name} (ID: {recipient_department_id})
Priority: {priority.upper()}

Status: DRAFT - Not yet registered

⚠️ Action Required:
This is a draft preview. To register this incoming letter:
1. Review the information above
2. Use POST /correspondence/incoming-letters with the full details

Note: This proposal does NOT automatically create the letter.
        """.strip()
        
        return {
            "success": True,
            "result": {
                "draft_text": draft_text,
                "sender_name": sender_name,
                "sender_organization": sender_organization,
                "subject": subject,
                "recipient_department_id": recipient_department_id,
                "priority": priority,
                "note": "This is a draft. Create the letter via POST /correspondence/incoming-letters"
            }
        }
    
    except Exception as e:
        return {"success": False, "error": str(e)}


async def _execute_draft_outgoing_letter(pool: asyncpg.Pool, payload: Dict, proposal_id: int) -> Dict:
    """
    Execute: Draft outgoing letter
    
    Creates the letter in DRAFT status. User can then approve/send it.
    """
    try:
        # Import admin_core functions
        from admin_core import create_outgoing_letter, get_department
        
        recipient_name = payload.get("recipient_name", "")
        recipient_organization = payload.get("recipient_organization", "")
        subject = payload.get("subject", "")
        content = payload.get("content", "")
        sender_department_id = payload.get("sender_department_id")
        priority = payload.get("priority", "normal")
        created_by = payload.get("created_by", "assistant_system")
        
        if not recipient_name or not subject or not content or not sender_department_id:
            return {
                "success": False,
                "error": "Missing required fields: recipient_name, subject, content, sender_department_id"
            }
        
        # Create the outgoing letter (draft status)
        letter_data = {
            "recipient_name": recipient_name,
            "recipient_organization": recipient_organization,
            "subject": subject,
            "content": content,
            "priority": priority,
            "sender_department_id": sender_department_id,
            "status": "draft"
        }
        
        letter_id = await create_outgoing_letter(pool, letter_data, created_by)
        
        # Get reference number
        async with pool.acquire() as conn:
            letter = await conn.fetchrow("""
                SELECT reference_number FROM admin_core.outgoing_letters WHERE id = $1
            """, letter_id)
        
        return {
            "success": True,
            "result": {
                "letter_id": letter_id,
                "reference_number": letter['reference_number'] if letter else None,
                "status": "draft",
                "message": f"Outgoing letter created as draft",
                "next_step": f"Approve and send via POST /correspondence/outgoing-letters/{letter_id}/approve"
            }
        }
    
    except Exception as e:
        return {"success": False, "error": str(e)}


async def _execute_draft_internal_memo(pool: asyncpg.Pool, payload: Dict, proposal_id: int) -> Dict:
    """
    Execute: Draft internal memo
    
    Creates the memo in DRAFT status. User can then send it.
    """
    try:
        # Import admin_core functions
        from admin_core import create_internal_memo
        
        subject = payload.get("subject", "")
        content = payload.get("content", "")
        sender_employee_id = payload.get("sender_employee_id")
        sender_department_id = payload.get("sender_department_id")
        recipient_employee_id = payload.get("recipient_employee_id")
        recipient_department_id = payload.get("recipient_department_id")
        priority = payload.get("priority", "normal")
        created_by = payload.get("created_by", "assistant_system")
        
        if not subject or not content or not sender_employee_id or not sender_department_id:
            return {
                "success": False,
                "error": "Missing required fields: subject, content, sender_employee_id, sender_department_id"
            }
        
        # Create the internal memo (draft status)
        memo_data = {
            "subject": subject,
            "content": content,
            "priority": priority,
            "sender_employee_id": sender_employee_id,
            "sender_department_id": sender_department_id,
            "recipient_employee_id": recipient_employee_id,
            "recipient_department_id": recipient_department_id,
            "status": "draft"
        }
        
        memo_id = await create_internal_memo(pool, memo_data, created_by)
        
        # Get reference number
        async with pool.acquire() as conn:
            memo = await conn.fetchrow("""
                SELECT reference_number FROM admin_core.internal_memos WHERE id = $1
            """, memo_id)
        
        return {
            "success": True,
            "result": {
                "memo_id": memo_id,
                "reference_number": memo['reference_number'] if memo else None,
                "status": "draft",
                "message": f"Internal memo created as draft",
                "next_step": f"Send via POST /correspondence/internal-memos/{memo_id}/send"
            }
        }
    
    except Exception as e:
        return {"success": False, "error": str(e)}


async def _execute_suggest_routing(pool: asyncpg.Pool, payload: Dict, proposal_id: int) -> Dict:
    """
    Execute: Suggest routing for correspondence
    
    Analyzes correspondence and suggests appropriate departments/employees to forward to.
    """
    try:
        correspondence_id = payload.get("correspondence_id")
        correspondence_type = payload.get("correspondence_type")  # incoming/outgoing/internal
        
        if not correspondence_id or not correspondence_type:
            return {
                "success": False,
                "error": "Missing required fields: correspondence_id, correspondence_type"
            }
        
        # Get correspondence details
        async with pool.acquire() as conn:
            if correspondence_type == "incoming":
                corr = await conn.fetchrow("""
                    SELECT subject, content, recipient_department_id
                    FROM admin_core.incoming_letters WHERE id = $1
                """, correspondence_id)
            elif correspondence_type == "outgoing":
                corr = await conn.fetchrow("""
                    SELECT subject, content, sender_department_id as recipient_department_id
                    FROM admin_core.outgoing_letters WHERE id = $1
                """, correspondence_id)
            else:  # internal
                corr = await conn.fetchrow("""
                    SELECT subject, content, sender_department_id as recipient_department_id
                    FROM admin_core.internal_memos WHERE id = $1
                """, correspondence_id)
            
            if not corr:
                return {"success": False, "error": "Correspondence not found"}
            
            # Get all active departments
            departments = await conn.fetch("""
                SELECT id, department_code, department_name
                FROM admin_core.departments
                WHERE is_active = TRUE
                ORDER BY department_name
            """)
        
        # Simple keyword-based suggestion (can be enhanced with NLP)
        subject_lower = (corr['subject'] or "").lower()
        content_lower = (corr['content'] or "").lower()
        
        suggestions = []
        for dept in departments:
            dept_name_lower = dept['department_name'].lower()
            
            # Skip current department
            if dept['id'] == corr['recipient_department_id']:
                continue
            
            # Keyword matching (simplified)
            relevance_score = 0
            if 'finance' in subject_lower and 'finance' in dept_name_lower:
                relevance_score += 10
            if 'hr' in subject_lower and 'hr' in dept_name_lower:
                relevance_score += 10
            if 'technical' in subject_lower and 'technical' in dept_name_lower:
                relevance_score += 10
            if 'legal' in subject_lower and 'legal' in dept_name_lower:
                relevance_score += 10
            
            if relevance_score > 0:
                suggestions.append({
                    "department_id": dept['id'],
                    "department_code": dept['department_code'],
                    "department_name": dept['department_name'],
                    "relevance_score": relevance_score,
                    "reason": f"Keywords match department focus"
                })
        
        # Sort by relevance
        suggestions.sort(key=lambda x: x['relevance_score'], reverse=True)
        
        return {
            "success": True,
            "result": {
                "correspondence_id": correspondence_id,
                "correspondence_type": correspondence_type,
                "suggestions": suggestions[:5],  # Top 5
                "note": "These are AI-suggested departments. User should verify before forwarding."
            }
        }
    
    except Exception as e:
        return {"success": False, "error": str(e)}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PHASE 7.3: OPERATIONS ACTION EXECUTORS (Asset, Inventory, Maintenance)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def _execute_propose_maintenance_wo(pool: asyncpg.Pool, payload: Dict, proposal_id: int) -> Dict:
    """
    Propose maintenance work order (creates draft WO requiring approval)
    
    Payload:
        - asset_id: int (required)
        - wo_type: str (required: preventive/corrective/emergency/inspection/calibration)
        - title: str (required)
        - description: str
        - priority: str (low/normal/high/critical)
        - estimated_hours: float
        - requires_spare_parts: bool
        - spare_parts_requested: list
        - created_by: str
    """
    try:
        from operations_core import create_work_order, get_work_order, get_asset
        
        # Validate required fields
        if 'asset_id' not in payload or 'wo_type' not in payload or 'title' not in payload:
            return {
                "success": False,
                "error": "Missing required fields: asset_id, wo_type, title"
            }
        
        asset_id = payload['asset_id']
        
        # Get asset details
        async with pool.acquire() as conn:
            asset = await conn.fetchrow("""
                SELECT a.*, at.type_name as asset_type_name
                FROM operations_core.assets a
                LEFT JOIN operations_core.asset_types at ON a.asset_type_id = at.id
                WHERE a.id = $1
            """, asset_id)
            
            if not asset:
                return {"success": False, "error": f"Asset {asset_id} not found"}
        
        # Create work order in draft status
        wo_data = {
            'wo_type': payload['wo_type'],
            'priority': payload.get('priority', 'normal'),
            'status': 'draft',
            'asset_id': asset_id,
            'title': payload['title'],
            'description': payload.get('description'),
            'estimated_hours': payload.get('estimated_hours'),
            'requires_spare_parts': payload.get('requires_spare_parts', False),
            'spare_parts_requested': payload.get('spare_parts_requested'),
        }
        
        wo_id = await create_work_order(pool, wo_data, payload.get('created_by', 'assistant'))
        wo = await get_work_order(pool, wo_id)
        
        return {
            "success": True,
            "result": {
                "work_order_id": wo_id,
                "wo_number": wo['wo_number'],
                "wo_type": wo['wo_type'],
                "priority": wo['priority'],
                "status": "draft",
                "asset_code": asset['asset_code'],
                "asset_name": asset['asset_name'],
                "next_step": f"Review and update status via POST /operations/work-orders/{wo_id}/status"
            }
        }
    
    except Exception as e:
        return {"success": False, "error": str(e)}


async def _execute_draft_decommission_report(pool: asyncpg.Pool, payload: Dict, proposal_id: int) -> Dict:
    """
    Draft asset decommission report (returns report draft for review)
    
    Payload:
        - asset_id: int (required)
        - decommission_reason: str (required)
        - decommission_date: date
    """
    try:
        from operations_core import get_asset, get_asset_status_history, get_asset_maintenance_history
        
        if 'asset_id' not in payload:
            return {"success": False, "error": "Missing required field: asset_id"}
        
        asset_id = payload['asset_id']
        
        # Get asset details
        asset = await get_asset(pool, asset_id)
        if not asset:
            return {"success": False, "error": f"Asset {asset_id} not found"}
        
        # Get status history
        status_history = await get_asset_status_history(pool, asset_id)
        
        # Get maintenance history
        maintenance_history = await get_asset_maintenance_history(pool, asset_id)
        
        # Calculate operational years
        operational_years = 0
        if asset.get('commissioning_date'):
            from datetime import date
            commissioning_date = asset['commissioning_date']
            if isinstance(commissioning_date, str):
                from datetime import datetime
                commissioning_date = datetime.fromisoformat(commissioning_date).date()
            operational_years = (date.today() - commissioning_date).days / 365.25
        
        # Generate report draft
        report_text = f"""
ASSET DECOMMISSIONING REPORT (DRAFT)
=====================================

Asset Information:
------------------
Asset Code: {asset['asset_code']}
Asset Name: {asset['asset_name']}
Asset Type: {asset.get('asset_type_name', 'N/A')}
Serial Number: {asset.get('serial_number', 'N/A')}
Manufacturer: {asset.get('manufacturer', 'N/A')}
Model: {asset.get('model', 'N/A')}

Lifecycle Summary:
------------------
Installation Date: {asset.get('installation_date', 'N/A')}
Commissioning Date: {asset.get('commissioning_date', 'N/A')}
Operational Years: {operational_years:.1f} years
Current Status: {asset['status']}
Last Maintenance: {asset.get('last_maintenance_date', 'Never')}

Decommissioning Details:
-------------------------
Proposed Decommission Date: {payload.get('decommission_date', 'To be determined')}
Reason: {payload.get('decommission_reason', 'Not specified')}

Maintenance History:
--------------------
Total Work Orders: {len(maintenance_history)}
Completed Maintenance: {len([wo for wo in maintenance_history if wo['status'] == 'completed'])}

Status Change History:
----------------------
Total Status Changes: {len(status_history)}
"""
        
        if status_history:
            report_text += "\nRecent Status Changes:\n"
            for hist in status_history[:5]:
                report_text += f"  - {hist['changed_at']}: {hist['old_status']} → {hist['new_status']} ({hist['change_reason']})\n"
        
        report_text += f"""

Financial Information:
---------------------
Acquisition Cost: {asset.get('acquisition_cost', 'Not recorded')}
Current Value: {asset.get('current_value', 'Not assessed')}

Recommendation:
---------------
Based on the asset's operational history and current condition, decommissioning 
is recommended for the following reason: {payload.get('decommission_reason', 'To be specified')}

Next Steps:
-----------
1. Final inspection by maintenance team
2. Salvage assessment for reusable components
3. Update asset status to 'decommissioned'
4. Remove from operational inventory
5. Update GIS records if applicable

---
This is a DRAFT report generated by the AI assistant.
To proceed with decommissioning, update the asset status via:
POST /operations/assets/{asset_id}/status
"""
        
        return {
            "success": True,
            "result": {
                "asset_id": asset_id,
                "asset_code": asset['asset_code'],
                "report_draft": report_text,
                "operational_years": round(operational_years, 1),
                "total_maintenance_records": len(maintenance_history),
                "note": "This is a draft report. Review and update asset status manually after approval."
            }
        }
    
    except Exception as e:
        return {"success": False, "error": str(e)}


async def _execute_explain_asset_history(pool: asyncpg.Pool, payload: Dict, proposal_id: int) -> Dict:
    """
    Explain asset lifecycle and maintenance history (informational)
    
    Payload:
        - asset_id: int (required)
    """
    try:
        from operations_core import get_asset, get_asset_status_history, get_asset_maintenance_history
        
        if 'asset_id' not in payload:
            return {"success": False, "error": "Missing required field: asset_id"}
        
        asset_id = payload['asset_id']
        
        # Get asset details
        asset = await get_asset(pool, asset_id)
        if not asset:
            return {"success": False, "error": f"Asset {asset_id} not found"}
        
        # Get status history
        status_history = await get_asset_status_history(pool, asset_id)
        
        # Get maintenance history
        maintenance_history = await get_asset_maintenance_history(pool, asset_id)
        
        # Calculate metrics
        from datetime import date, datetime
        
        operational_years = 0
        if asset.get('commissioning_date'):
            commissioning_date = asset['commissioning_date']
            if isinstance(commissioning_date, str):
                commissioning_date = datetime.fromisoformat(commissioning_date).date()
            operational_years = (date.today() - commissioning_date).days / 365.25
        
        completed_maintenance = [wo for wo in maintenance_history if wo['status'] == 'completed']
        preventive_count = len([wo for wo in completed_maintenance if wo['wo_type'] == 'preventive'])
        corrective_count = len([wo for wo in completed_maintenance if wo['wo_type'] == 'corrective'])
        emergency_count = len([wo for wo in completed_maintenance if wo['wo_type'] == 'emergency'])
        
        # Generate explanation
        explanation = f"""
Asset History Summary for {asset['asset_code']} - {asset['asset_name']}
==============================================================================

📋 BASIC INFORMATION:
  • Asset Type: {asset.get('asset_type_name', 'N/A')} ({asset.get('asset_category', 'General')})
  • Manufacturer: {asset.get('manufacturer', 'N/A')}
  • Model: {asset.get('model', 'N/A')}
  • Serial Number: {asset.get('serial_number', 'N/A')}
  • Current Status: {asset['status'].upper()}

📅 LIFECYCLE TIMELINE:
  • Manufactured: {asset.get('manufacture_date', 'Not recorded')}
  • Installed: {asset.get('installation_date', 'Not recorded')}
  • Commissioned: {asset.get('commissioning_date', 'Not recorded')}
  • Operational Duration: {operational_years:.1f} years

🔧 MAINTENANCE SUMMARY:
  • Total Work Orders: {len(maintenance_history)}
  • Completed: {len(completed_maintenance)}
  • Preventive Maintenance: {preventive_count}
  • Corrective Maintenance: {corrective_count}
  • Emergency Repairs: {emergency_count}
  • Last Maintenance: {asset.get('last_maintenance_date', 'Never')}
  • Next Scheduled: {asset.get('next_maintenance_date', 'Not scheduled')}

📊 STATUS HISTORY:
  • Total Status Changes: {len(status_history)}
"""
        
        if status_history:
            explanation += "  • Recent Changes:\n"
            for hist in status_history[:3]:
                explanation += f"    - {hist['changed_at']}: {hist['old_status']} → {hist['new_status']}\n"
        
        if asset.get('gis_feature_id'):
            explanation += f"\n🗺️ GIS INTEGRATION:\n  • Linked to GIS Feature ID: {asset['gis_feature_id']}\n"
        
        if asset.get('project_id'):
            explanation += f"  • Associated with Project ID: {asset['project_id']}\n"
        
        explanation += f"""

💰 FINANCIAL DATA:
  • Acquisition Cost: {asset.get('acquisition_cost', 'Not recorded')}
  • Current Value: {asset.get('current_value', 'Not assessed')}
  • Depreciation Rate: {asset.get('depreciation_rate', 'Not set')}%

📍 LOCATION:
  • Description: {asset.get('location_description', 'Not specified')}
"""
        
        if asset.get('latitude') and asset.get('longitude'):
            explanation += f"  • Coordinates: {asset['latitude']}, {asset['longitude']}\n"
        
        # Generate insights
        insights = []
        
        if operational_years > 0:
            maintenance_rate = len(completed_maintenance) / operational_years if operational_years > 0 else 0
            insights.append(f"Average maintenance frequency: {maintenance_rate:.1f} work orders per year")
        
        if corrective_count > preventive_count:
            insights.append("⚠️ More corrective than preventive maintenance - consider increasing preventive schedule")
        
        if emergency_count > 0:
            insights.append(f"⚠️ {emergency_count} emergency repairs recorded - may indicate reliability issues")
        
        if asset['status'] == 'operational' and asset.get('next_maintenance_date'):
            next_maint = asset['next_maintenance_date']
            if isinstance(next_maint, str):
                next_maint = datetime.fromisoformat(next_maint).date()
            if next_maint < date.today():
                insights.append("⚠️ Maintenance overdue - schedule inspection immediately")
        
        if insights:
            explanation += "\n🔍 INSIGHTS:\n"
            for insight in insights:
                explanation += f"  • {insight}\n"
        
        return {
            "success": True,
            "result": {
                "asset_id": asset_id,
                "asset_code": asset['asset_code'],
                "asset_name": asset['asset_name'],
                "explanation": explanation,
                "metrics": {
                    "operational_years": round(operational_years, 1),
                    "total_work_orders": len(maintenance_history),
                    "completed_maintenance": len(completed_maintenance),
                    "preventive_count": preventive_count,
                    "corrective_count": corrective_count,
                    "emergency_count": emergency_count,
                    "status_changes": len(status_history)
                },
                "insights": insights
            }
        }
    
    except Exception as e:
        return {"success": False, "error": str(e)}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# FINANCIAL ACTIONS (Phase 7.4)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def _execute_explain_budget_consumption(pool: asyncpg.Pool, payload: Dict, proposal_id: int) -> Dict:
    """
    Explain budget consumption patterns and spending analysis (informational)
    
    Payload:
        - budget_id: int (required)
    """
    try:
        from finance_core import get_budget, get_budget_summary, list_budget_allocations
        from datetime import date, datetime
        import calendar
        
        if 'budget_id' not in payload:
            return {"success": False, "error": "Missing required field: budget_id"}
        
        budget_id = payload['budget_id']
        
        # Get budget details
        budget = await get_budget(pool, budget_id)
        if not budget:
            return {"success": False, "error": f"Budget {budget_id} not found"}
        
        # Get comprehensive budget summary
        summary = await get_budget_summary(pool, budget_id)
        
        # Get allocations
        allocations = await list_budget_allocations(pool, budget_id)
        
        # Calculate consumption metrics
        consumption_percentage = (float(budget['consumed_amount']) / float(budget['total_amount']) * 100) if float(budget['total_amount']) > 0 else 0
        
        # Calculate time-based metrics
        start_date = budget['start_date']
        end_date = budget['end_date']
        if isinstance(start_date, str):
            start_date = datetime.fromisoformat(start_date).date()
        if isinstance(end_date, str):
            end_date = datetime.fromisoformat(end_date).date()
        
        total_days = (end_date - start_date).days
        elapsed_days = (date.today() - start_date).days
        remaining_days = (end_date - date.today()).days
        
        time_percentage = (elapsed_days / total_days * 100) if total_days > 0 else 0
        
        # Calculate spending rate
        spending_rate_per_day = float(budget['consumed_amount']) / elapsed_days if elapsed_days > 0 else 0
        projected_consumption = spending_rate_per_day * total_days
        projected_consumption_percentage = (projected_consumption / float(budget['total_amount']) * 100) if float(budget['total_amount']) > 0 else 0
        
        # Generate explanation
        explanation = f"""
Budget Consumption Analysis for {budget['budget_code']}
==============================================================================

📊 BUDGET OVERVIEW:
  • Budget Type: {budget['budget_type'].upper()}
  • Budget Year: {budget['budget_year']}
  • Status: {budget['status'].upper()}
  • Period: {start_date} to {end_date}
  • Total Budget: SAR {budget['total_amount']:,.2f}
  • Consumed: SAR {budget['consumed_amount']:,.2f} ({consumption_percentage:.1f}%)
  • Reserved: SAR {budget['reserved_amount']:,.2f}
  • Available: SAR {budget['available_amount']:,.2f}
"""
        
        if budget.get('parent_budget_name'):
            explanation += f"  • Parent Budget: {budget['parent_budget_name']}\n"
        
        if budget.get('entity_type') and budget.get('entity_id'):
            explanation += f"  • Entity: {budget['entity_type']} (ID: {budget['entity_id']})\n"
        
        explanation += f"""

⏱️ TIME PROGRESS:
  • Elapsed: {elapsed_days} days ({time_percentage:.1f}%)
  • Remaining: {remaining_days} days
  • Spending Rate: SAR {spending_rate_per_day:,.2f} per day
  • Projected Total Consumption: SAR {projected_consumption:,.2f} ({projected_consumption_percentage:.1f}%)
"""
        
        # Analyze allocations
        if allocations:
            explanation += f"\n💰 ALLOCATION BREAKDOWN ({len(allocations)} categories):\n"
            for alloc in sorted(allocations, key=lambda x: float(x['consumed_amount']), reverse=True)[:5]:
                alloc_consumption_pct = float(alloc['consumption_percentage']) if alloc.get('consumption_percentage') else 0
                explanation += f"  • {alloc['category'].upper()}:\n"
                explanation += f"    - Allocated: SAR {alloc['allocated_amount']:,.2f}\n"
                explanation += f"    - Consumed: SAR {alloc['consumed_amount']:,.2f} ({alloc_consumption_pct:.1f}%)\n"
                explanation += f"    - Available: SAR {alloc['available_amount']:,.2f}\n"
        
        # Consumption trends by month
        if summary.get('consumption_by_month'):
            explanation += "\n📈 CONSUMPTION TRENDS BY MONTH:\n"
            for month_data in summary['consumption_by_month'][:6]:
                month_name = calendar.month_abbr[month_data['month']]
                explanation += f"  • {month_name} {month_data['year']}: SAR {month_data['total_amount']:,.2f}\n"
        
        # Top expenses
        if summary.get('top_expenses'):
            explanation += f"\n🔝 TOP EXPENSES (showing {min(5, len(summary['top_expenses']))}):\n"
            for i, expense in enumerate(summary['top_expenses'][:5], 1):
                explanation += f"  {i}. {expense['expense_code']} - SAR {expense['amount']:,.2f}\n"
                explanation += f"     Date: {expense['expense_date']}\n"
                if expense.get('description'):
                    explanation += f"     Description: {expense['description'][:60]}...\n" if len(expense.get('description', '')) > 60 else f"     Description: {expense['description']}\n"
                if expense.get('source_type'):
                    explanation += f"     Source: {expense['source_type']}\n"
        
        # Generate insights
        insights = []
        
        # Spending vs time analysis
        if consumption_percentage > time_percentage + 10:
            insights.append(f"⚠️ OVERSPENDING: Budget {consumption_percentage:.1f}% consumed but only {time_percentage:.1f}% of time elapsed")
        elif consumption_percentage < time_percentage - 10:
            insights.append(f"✅ UNDERSPENDING: Budget {consumption_percentage:.1f}% consumed with {time_percentage:.1f}% time elapsed")
        else:
            insights.append(f"✓ ON TRACK: Spending aligned with timeline ({consumption_percentage:.1f}% vs {time_percentage:.1f}% time)")
        
        # Projection analysis
        if projected_consumption_percentage > 100:
            overrun = projected_consumption - float(budget['total_amount'])
            insights.append(f"🚨 PROJECTED OVERRUN: At current rate, budget will exceed by SAR {overrun:,.2f} ({projected_consumption_percentage - 100:.1f}% over)")
        elif projected_consumption_percentage > 90:
            insights.append(f"⚠️ HIGH UTILIZATION: Projected to consume {projected_consumption_percentage:.1f}% of budget")
        
        # Allocation analysis
        for alloc in allocations:
            alloc_consumption_pct = float(alloc['consumption_percentage']) if alloc.get('consumption_percentage') else 0
            if alloc_consumption_pct > 90:
                insights.append(f"⚠️ {alloc['category'].upper()} allocation at {alloc_consumption_pct:.1f}% - consider reallocation")
            elif alloc_consumption_pct < 30 and remaining_days < 60:
                insights.append(f"💡 {alloc['category'].upper()} allocation only {alloc_consumption_pct:.1f}% used - potential for reallocation")
        
        # Available budget analysis
        if float(budget['available_amount']) < float(budget['total_amount']) * 0.1 and remaining_days > 30:
            insights.append(f"⚠️ Low remaining budget (SAR {budget['available_amount']:,.2f}) with {remaining_days} days left")
        
        if insights:
            explanation += "\n\n🔍 INSIGHTS & RECOMMENDATIONS:\n"
            for insight in insights:
                explanation += f"  {insight}\n"
        
        return {
            "success": True,
            "result": {
                "budget_id": budget_id,
                "budget_code": budget['budget_code'],
                "explanation": explanation,
                "metrics": {
                    "total_amount": float(budget['total_amount']),
                    "consumed_amount": float(budget['consumed_amount']),
                    "available_amount": float(budget['available_amount']),
                    "consumption_percentage": round(consumption_percentage, 2),
                    "time_percentage": round(time_percentage, 2),
                    "spending_rate_per_day": round(spending_rate_per_day, 2),
                    "projected_consumption": round(projected_consumption, 2),
                    "projected_consumption_percentage": round(projected_consumption_percentage, 2),
                    "remaining_days": remaining_days
                },
                "insights": insights
            }
        }
    
    except Exception as e:
        return {"success": False, "error": str(e)}


async def _execute_draft_financial_entry(pool: asyncpg.Pool, payload: Dict, proposal_id: int) -> Dict:
    """
    Draft a financial expense entry based on operational activity (requires manual creation)
    
    Payload:
        - amount: Decimal (required)
        - expense_date: date (required)
        - description: str (required)
        - budget_id: int (optional)
        - allocation_id: int (optional)
        - source_type: str (optional)
        - source_id: int (optional)
        - notes: str (optional)
    """
    try:
        from finance_core import generate_expense_code, list_expense_categories, get_budget, list_budget_allocations
        from decimal import Decimal
        from datetime import date, datetime
        
        # Validate required fields
        if 'amount' not in payload:
            return {"success": False, "error": "Missing required field: amount"}
        if 'expense_date' not in payload:
            return {"success": False, "error": "Missing required field: expense_date"}
        if 'description' not in payload:
            return {"success": False, "error": "Missing required field: description"}
        
        amount = Decimal(str(payload['amount']))
        expense_date_val = payload['expense_date']
        if isinstance(expense_date_val, str):
            expense_date_val = datetime.fromisoformat(expense_date_val).date()
        description = payload['description']
        
        # Generate expense code
        expense_code = await generate_expense_code(pool, expense_date_val)
        
        # Get expense categories for suggestion
        categories = await list_expense_categories(pool)
        
        # Simple category suggestion based on keywords
        suggested_category = None
        description_lower = description.lower()
        
        category_keywords = {
            'maintenance': ['maintenance', 'repair', 'service', 'fix', 'replace'],
            'materials': ['material', 'supply', 'equipment', 'part', 'component'],
            'utilities': ['utility', 'electricity', 'water', 'gas', 'energy'],
            'operations': ['operation', 'operational', 'running', 'daily'],
            'salaries': ['salary', 'wage', 'payroll', 'compensation'],
            'training': ['training', 'course', 'workshop', 'seminar', 'education']
        }
        
        for cat_name, keywords in category_keywords.items():
            if any(keyword in description_lower for keyword in keywords):
                # Find category with this name
                for cat in categories:
                    if cat_name in cat['category_code'].lower():
                        suggested_category = {
                            'category_id': cat['id'],
                            'category_code': cat['category_code'],
                            'description': cat['description']
                        }
                        break
                if suggested_category:
                    break
        
        # Get budget info if provided
        budget_info = None
        suggested_allocation = None
        
        if 'budget_id' in payload:
            budget = await get_budget(pool, payload['budget_id'])
            if budget:
                budget_info = {
                    'budget_id': budget['id'],
                    'budget_code': budget['budget_code'],
                    'available_amount': float(budget['available_amount']),
                    'status': budget['status']
                }
                
                # Get allocations for suggestion
                allocations = await list_budget_allocations(pool, payload['budget_id'])
                if allocations:
                    # Suggest allocation with most available budget
                    best_alloc = max(allocations, key=lambda a: float(a['available_amount']))
                    if float(best_alloc['available_amount']) >= float(amount):
                        suggested_allocation = {
                            'allocation_id': best_alloc['id'],
                            'allocation_code': best_alloc['allocation_code'],
                            'category': best_alloc['category'],
                            'available_amount': float(best_alloc['available_amount'])
                        }
        
        # Build expense draft
        expense_draft = {
            'expense_code': expense_code,
            'amount': float(amount),
            'expense_date': str(expense_date_val),
            'description': description,
            'status': 'draft'
        }
        
        if payload.get('budget_id'):
            expense_draft['budget_id'] = payload['budget_id']
        if payload.get('allocation_id'):
            expense_draft['allocation_id'] = payload['allocation_id']
        if payload.get('source_type'):
            expense_draft['source_type'] = payload['source_type']
        if payload.get('source_id'):
            expense_draft['source_id'] = payload['source_id']
        if payload.get('notes'):
            expense_draft['notes'] = payload['notes']
        
        # Generate explanation
        explanation = f"""
Financial Entry Draft: {expense_code}
==============================================================================

💰 EXPENSE DETAILS:
  • Amount: SAR {amount:,.2f}
  • Date: {expense_date_val}
  • Description: {description}
  • Status: DRAFT (requires manual creation)
"""
        
        if payload.get('source_type'):
            explanation += f"  • Source: {payload['source_type']}"
            if payload.get('source_id'):
                explanation += f" (ID: {payload['source_id']})\n"
            else:
                explanation += "\n"
        
        if suggested_category:
            explanation += f"\n📂 SUGGESTED CATEGORY:\n"
            explanation += f"  • {suggested_category['category_code']}: {suggested_category['description']}\n"
        
        if budget_info:
            explanation += f"\n💵 BUDGET INFORMATION:\n"
            explanation += f"  • Budget: {budget_info['budget_code']}\n"
            explanation += f"  • Status: {budget_info['status'].upper()}\n"
            explanation += f"  • Available: SAR {budget_info['available_amount']:,.2f}\n"
            
            if float(amount) > budget_info['available_amount']:
                explanation += f"  ⚠️ WARNING: Expense exceeds available budget by SAR {float(amount) - budget_info['available_amount']:,.2f}\n"
        
        if suggested_allocation:
            explanation += f"\n📊 SUGGESTED ALLOCATION:\n"
            explanation += f"  • Allocation: {suggested_allocation['allocation_code']}\n"
            explanation += f"  • Category: {suggested_allocation['category'].upper()}\n"
            explanation += f"  • Available: SAR {suggested_allocation['available_amount']:,.2f}\n"
        
        explanation += f"""

⚠️ NEXT STEPS:
  This is a draft expense entry. To create the actual expense:
  1. Review the draft details above
  2. Use POST /finance/expenses endpoint
  3. Approval required from Finance role
  4. Final posting requires Admin approval
"""
        
        return {
            "success": True,
            "result": {
                "expense_draft": expense_draft,
                "suggested_category": suggested_category,
                "budget_info": budget_info,
                "suggested_allocation": suggested_allocation,
                "explanation": explanation,
                "note": "This is a draft. User must manually create expense via POST /finance/expenses"
            }
        }
    
    except Exception as e:
        return {"success": False, "error": str(e)}


async def _execute_propose_budget_adjustment(pool: asyncpg.Pool, payload: Dict, proposal_id: int) -> Dict:
    """
    Propose a budget transfer/reallocation based on analysis (requires approval)
    
    Payload:
        - from_budget_id: int (optional, requires from_budget_id OR from_allocation_id)
        - from_allocation_id: int (optional)
        - to_budget_id: int (optional, requires to_budget_id OR to_allocation_id)
        - to_allocation_id: int (optional)
        - amount: Decimal (required)
        - reason: str (required)
    """
    try:
        from finance_core import (
            generate_transfer_code, get_budget, 
            list_budget_allocations, list_budgets
        )
        from decimal import Decimal
        from datetime import date, datetime
        
        # Validate required fields
        if 'amount' not in payload:
            return {"success": False, "error": "Missing required field: amount"}
        if 'reason' not in payload:
            return {"success": False, "error": "Missing required field: reason"}
        
        if not payload.get('from_budget_id') and not payload.get('from_allocation_id'):
            return {"success": False, "error": "Must specify from_budget_id or from_allocation_id"}
        if not payload.get('to_budget_id') and not payload.get('to_allocation_id'):
            return {"success": False, "error": "Must specify to_budget_id or to_allocation_id"}
        
        amount = Decimal(str(payload['amount']))
        reason = payload['reason']
        
        # Generate transfer code
        transfer_code = await generate_transfer_code(pool, date.today())
        
        # Get source information
        from_info = {}
        if payload.get('from_allocation_id'):
            # Get allocation
            from_allocs = await list_budget_allocations(pool, None)
            from_alloc = next((a for a in from_allocs if a['id'] == payload['from_allocation_id']), None)
            if from_alloc:
                from_info = {
                    'type': 'allocation',
                    'allocation_id': from_alloc['id'],
                    'allocation_code': from_alloc['allocation_code'],
                    'category': from_alloc['category'],
                    'allocated_amount': float(from_alloc['allocated_amount']),
                    'consumed_amount': float(from_alloc['consumed_amount']),
                    'available_amount': float(from_alloc['available_amount']),
                    'consumption_percentage': float(from_alloc['consumption_percentage']) if from_alloc.get('consumption_percentage') else 0
                }
        elif payload.get('from_budget_id'):
            from_budget = await get_budget(pool, payload['from_budget_id'])
            if from_budget:
                from_info = {
                    'type': 'budget',
                    'budget_id': from_budget['id'],
                    'budget_code': from_budget['budget_code'],
                    'total_amount': float(from_budget['total_amount']),
                    'consumed_amount': float(from_budget['consumed_amount']),
                    'available_amount': float(from_budget['available_amount']),
                    'consumption_percentage': (float(from_budget['consumed_amount']) / float(from_budget['total_amount']) * 100) if float(from_budget['total_amount']) > 0 else 0
                }
        
        # Get destination information
        to_info = {}
        if payload.get('to_allocation_id'):
            to_allocs = await list_budget_allocations(pool, None)
            to_alloc = next((a for a in to_allocs if a['id'] == payload['to_allocation_id']), None)
            if to_alloc:
                to_info = {
                    'type': 'allocation',
                    'allocation_id': to_alloc['id'],
                    'allocation_code': to_alloc['allocation_code'],
                    'category': to_alloc['category'],
                    'allocated_amount': float(to_alloc['allocated_amount']),
                    'consumed_amount': float(to_alloc['consumed_amount']),
                    'available_amount': float(to_alloc['available_amount']),
                    'consumption_percentage': float(to_alloc['consumption_percentage']) if to_alloc.get('consumption_percentage') else 0
                }
        elif payload.get('to_budget_id'):
            to_budget = await get_budget(pool, payload['to_budget_id'])
            if to_budget:
                to_info = {
                    'type': 'budget',
                    'budget_id': to_budget['id'],
                    'budget_code': to_budget['budget_code'],
                    'total_amount': float(to_budget['total_amount']),
                    'consumed_amount': float(to_budget['consumed_amount']),
                    'available_amount': float(to_budget['available_amount']),
                    'consumption_percentage': (float(to_budget['consumed_amount']) / float(to_budget['total_amount']) * 100) if float(to_budget['total_amount']) > 0 else 0
                }
        
        # Validate transfer amount
        if not from_info:
            return {"success": False, "error": "Source budget/allocation not found"}
        if not to_info:
            return {"success": False, "error": "Destination budget/allocation not found"}
        
        if float(amount) > from_info['available_amount']:
            return {"success": False, "error": f"Transfer amount exceeds source available amount (SAR {from_info['available_amount']:,.2f})"}
        
        # Build transfer proposal
        transfer_proposal = {
            'transfer_code': transfer_code,
            'transfer_date': str(date.today()),
            'amount': float(amount),
            'reason': reason,
            'status': 'draft'
        }
        
        if payload.get('from_budget_id'):
            transfer_proposal['from_budget_id'] = payload['from_budget_id']
        if payload.get('from_allocation_id'):
            transfer_proposal['from_allocation_id'] = payload['from_allocation_id']
        if payload.get('to_budget_id'):
            transfer_proposal['to_budget_id'] = payload['to_budget_id']
        if payload.get('to_allocation_id'):
            transfer_proposal['to_allocation_id'] = payload['to_allocation_id']
        
        # Generate justification analysis
        justification_parts = []
        
        # Source analysis
        if from_info['consumption_percentage'] < 50:
            justification_parts.append(f"Source is under-utilized at {from_info['consumption_percentage']:.1f}% consumption")
        elif from_info['consumption_percentage'] < 70:
            justification_parts.append(f"Source has moderate utilization at {from_info['consumption_percentage']:.1f}%")
        
        # Destination analysis
        if to_info['consumption_percentage'] > 85:
            justification_parts.append(f"Destination is critically high at {to_info['consumption_percentage']:.1f}% consumption")
        elif to_info['consumption_percentage'] > 70:
            justification_parts.append(f"Destination is approaching capacity at {to_info['consumption_percentage']:.1f}%")
        
        # Impact analysis
        new_from_available = from_info['available_amount'] - float(amount)
        new_to_available = to_info['available_amount'] + float(amount)
        
        justification_parts.append(f"After transfer: Source will have SAR {new_from_available:,.2f} available, Destination will have SAR {new_to_available:,.2f} available")
        
        justification = " | ".join(justification_parts)
        
        # Identify risks
        risks = []
        
        if from_info['consumption_percentage'] > 70:
            risks.append("⚠️ Source already has moderate-to-high utilization - ensure sufficient buffer remains")
        
        if new_from_available < from_info.get('total_amount', from_info.get('allocated_amount', 0)) * 0.1:
            risks.append("⚠️ Source will have less than 10% available after transfer")
        
        if to_info['consumption_percentage'] < 50:
            risks.append("💡 Destination has relatively low consumption - verify actual need")
        
        # Generate explanation
        explanation = f"""
Budget Transfer Proposal: {transfer_code}
==============================================================================

💸 TRANSFER DETAILS:
  • Amount: SAR {amount:,.2f}
  • Date: {date.today()}
  • Reason: {reason}
  • Status: DRAFT (requires Finance creation + Admin approval)

📤 FROM ({from_info['type'].upper()}):
"""
        
        if from_info['type'] == 'allocation':
            explanation += f"  • Allocation: {from_info['allocation_code']}\n"
            explanation += f"  • Category: {from_info['category'].upper()}\n"
            explanation += f"  • Allocated: SAR {from_info['allocated_amount']:,.2f}\n"
        else:
            explanation += f"  • Budget: {from_info['budget_code']}\n"
            explanation += f"  • Total: SAR {from_info['total_amount']:,.2f}\n"
        
        explanation += f"  • Consumed: SAR {from_info['consumed_amount']:,.2f} ({from_info['consumption_percentage']:.1f}%)\n"
        explanation += f"  • Available: SAR {from_info['available_amount']:,.2f}\n"
        explanation += f"  • After Transfer: SAR {new_from_available:,.2f}\n"
        
        explanation += f"\n📥 TO ({to_info['type'].upper()}):\n"
        
        if to_info['type'] == 'allocation':
            explanation += f"  • Allocation: {to_info['allocation_code']}\n"
            explanation += f"  • Category: {to_info['category'].upper()}\n"
            explanation += f"  • Allocated: SAR {to_info['allocated_amount']:,.2f}\n"
        else:
            explanation += f"  • Budget: {to_info['budget_code']}\n"
            explanation += f"  • Total: SAR {to_info['total_amount']:,.2f}\n"
        
        explanation += f"  • Consumed: SAR {to_info['consumed_amount']:,.2f} ({to_info['consumption_percentage']:.1f}%)\n"
        explanation += f"  • Available: SAR {to_info['available_amount']:,.2f}\n"
        explanation += f"  • After Transfer: SAR {new_to_available:,.2f}\n"
        
        explanation += f"\n📊 JUSTIFICATION:\n  {justification}\n"
        
        if risks:
            explanation += f"\n⚠️ RISKS & CONSIDERATIONS:\n"
            for risk in risks:
                explanation += f"  {risk}\n"
        
        explanation += f"""

⚠️ NEXT STEPS:
  This is a transfer proposal. To execute:
  1. Review the analysis above
  2. Finance role creates transfer via POST /finance/budget-transfers
  3. Admin approval required via POST /finance/budget-transfers/{{id}}/approve
  4. Transfer executes atomically upon approval
"""
        
        return {
            "success": True,
            "result": {
                "transfer_proposal": transfer_proposal,
                "from_info": from_info,
                "to_info": to_info,
                "new_from_available": round(new_from_available, 2),
                "new_to_available": round(new_to_available, 2),
                "justification": justification,
                "risks": risks,
                "explanation": explanation,
                "note": "This is a proposal. Finance must create via POST /finance/budget-transfers, then Admin must approve"
            }
        }
    
    except Exception as e:
        return {"success": False, "error": str(e)}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# STATISTICS & AUDIT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def get_proposal_statistics(pool: asyncpg.Pool, user_id: str = None) -> Dict[str, Any]:
    """Get proposal statistics"""
    async with pool.acquire() as conn:
        query_filter = "WHERE user_id = $1" if user_id else ""
        params = [user_id] if user_id else []
        
        # Count by status
        status_counts = await conn.fetch(f"""
            SELECT status, COUNT(*) as count
            FROM assistant.action_proposals
            {query_filter}
            GROUP BY status
        """, *params)
        
        # Count by action type
        action_counts = await conn.fetch(f"""
            SELECT action_type, COUNT(*) as count
            FROM assistant.action_proposals
            {query_filter}
            GROUP BY action_type
            ORDER BY count DESC
        """, *params)
        
        # Recent proposals
        recent_count = await conn.fetchval(f"""
            SELECT COUNT(*) FROM assistant.action_proposals
            {query_filter}
            {"AND" if user_id else "WHERE"} proposed_at > NOW() - INTERVAL '24 hours'
        """, *params)
        
        return {
            "by_status": {row['status']: row['count'] for row in status_counts},
            "by_action_type": {row['action_type']: row['count'] for row in action_counts},
            "recent_24h": recent_count or 0
        }


# ============================================================================
# PHASE 8.0 DASHBOARD QUERY EXECUTORS
# ============================================================================

async def _execute_explain_dashboard_insight(pool: asyncpg.Pool, payload: Dict, proposal_id: int) -> Dict:
    """
    Execute EXPLAIN_DASHBOARD_INSIGHT action.
    
    Analyzes dashboard data (budget, assets, maintenance, projects) and provides insights.
    The AI explains anomalies, patterns, and recommendations based on dashboard metrics.
    
    Payload:
    - insight_type: 'budget'/'asset'/'maintenance'/'project'/'executive'
    - filters: Optional dict with filters (location_id, budget_id, project_id, etc.)
    
    Returns:
    - insight_type
    - data: Retrieved dashboard data
    - analysis: AI-generated explanation
    - recommendations: List of actionable items
    """
    from dashboard_core import (
        get_executive_summary,
        get_budget_vs_spending,
        get_maintenance_backlog,
        get_asset_health_overview,
        get_project_performance
    )
    
    insight_type = payload.get('insight_type')
    filters = payload.get('filters', {})
    
    if not insight_type:
        return {"success": False, "error": "insight_type required"}
    
    try:
        data = None
        analysis = ""
        recommendations = []
        
        if insight_type == 'executive':
            # Executive summary insights
            data = await get_executive_summary(pool)
            
            analysis = f"""
Executive Dashboard Analysis
=============================

📊 OVERALL HEALTH:
  • Total Budgets: {data.get('total_budgets', 0)} ({data.get('active_budgets', 0)} active)
  • Budget Consumption: {data.get('overall_budget_consumption_pct', 0)}%
  • Asset Availability: {data.get('asset_availability_pct', 0)}%
  • Work Order Completion: {data.get('work_order_completion_rate', 0)}%

🚨 CRITICAL ALERTS:
  • Assets Needing Attention: {data.get('assets_needing_attention', 0)}
  • Overdue Work Orders: {data.get('overdue_orders', 0)}
  • Critical Assets: {data.get('critical_assets', 0)}

💰 FINANCIAL STATUS:
  • Total Budget: SAR {data.get('total_budget', 0):,.2f}
  • Consumed: SAR {data.get('total_consumed', 0):,.2f}
  • Available: SAR {data.get('total_available', 0):,.2f}
"""
            
            # Generate recommendations
            if data.get('overdue_orders', 0) > 5:
                recommendations.append("⚠️ High maintenance backlog - consider resource reallocation")
            if data.get('overall_budget_consumption_pct', 0) > 85:
                recommendations.append("💰 Budget consumption above 85% - review spending controls")
            if data.get('critical_assets', 0) > 0:
                recommendations.append(f"🔧 {data.get('critical_assets')} assets in critical condition - immediate action required")
            if data.get('asset_availability_pct', 0) < 70:
                recommendations.append("📉 Asset availability below 70% - investigate downtime causes")
        
        elif insight_type == 'budget':
            # Budget insights
            budgets = await get_budget_vs_spending(pool, filters)
            
            overspending_count = len([b for b in budgets if b.get('spending_health') == 'overspending'])
            critical_count = len([b for b in budgets if b.get('risk_level') == 'critical'])
            
            analysis = f"""
Budget Dashboard Analysis
=========================

📊 BUDGET OVERVIEW:
  • Total Budgets Analyzed: {len(budgets)}
  • Overspending: {overspending_count} budgets
  • Critical Risk: {critical_count} budgets

🔝 TOP CONCERNS:
"""
            
            # Highlight top 3 risky budgets
            risky_budgets = sorted(budgets, key=lambda x: x.get('consumption_pct', 0), reverse=True)[:3]
            for i, budget in enumerate(risky_budgets, 1):
                analysis += f"""
  {i}. {budget.get('budget_code')} - {budget.get('budget_name')}
     • Consumption: {budget.get('consumption_pct', 0)}%
     • Health: {budget.get('spending_health')}
     • Risk: {budget.get('risk_level')}
"""
            
            data = {"budgets": budgets, "summary": {"overspending": overspending_count, "critical": critical_count}}
            
            if overspending_count > 0:
                recommendations.append(f"💡 {overspending_count} budgets overspending - review allocations")
            if critical_count > 0:
                recommendations.append(f"🚨 {critical_count} budgets at critical risk - immediate budget review needed")
        
        elif insight_type == 'maintenance':
            # Maintenance backlog insights
            backlog = await get_maintenance_backlog(pool, filters)
            
            critical_overdue = len([w for w in backlog if w.get('backlog_category') == 'critical_overdue'])
            overdue = len([w for w in backlog if w.get('backlog_category') == 'overdue'])
            
            analysis = f"""
Maintenance Dashboard Analysis
==============================

📊 BACKLOG OVERVIEW:
  • Total Work Orders: {len(backlog)}
  • Critical Overdue: {critical_overdue}
  • Overdue: {overdue}
  • Due Soon: {len([w for w in backlog if w.get('backlog_category') == 'due_soon'])}

🔝 TOP PRIORITY ITEMS:
"""
            
            # Highlight top 3 critical items
            critical_items = sorted(backlog, key=lambda x: x.get('criticality_score', 0), reverse=True)[:3]
            for i, item in enumerate(critical_items, 1):
                analysis += f"""
  {i}. {item.get('work_order_code')} - {item.get('asset_name')}
     • Priority: {item.get('priority')}
     • Days Overdue: {item.get('days_overdue', 0)}
     • Criticality: {item.get('criticality_score')}/100
     • Risk: {item.get('risk_level')}
"""
            
            data = {"backlog": backlog, "summary": {"critical_overdue": critical_overdue, "overdue": overdue}}
            
            if critical_overdue > 0:
                recommendations.append(f"🚨 {critical_overdue} work orders critically overdue - immediate dispatch required")
            if overdue > 0:
                recommendations.append(f"⚠️ {overdue} work orders overdue - prioritize completion")
        
        elif insight_type == 'asset':
            # Asset health insights
            assets = await get_asset_health_overview(pool, filters)
            
            critical_assets = len([a for a in assets if a.get('health_category') == 'critical'])
            poor_assets = len([a for a in assets if a.get('health_category') == 'poor'])
            
            analysis = f"""
Asset Health Analysis
=====================

📊 ASSET OVERVIEW:
  • Total Assets: {len(assets)}
  • Critical: {critical_assets}
  • Poor: {poor_assets}
  • Average Health: {sum(a.get('health_score', 0) for a in assets) / len(assets) if assets else 0:.2f}

🔝 ASSETS AT RISK:
"""
            
            # Highlight bottom 3 by health
            at_risk = sorted(assets, key=lambda x: x.get('health_score', 100))[:3]
            for i, asset in enumerate(at_risk, 1):
                analysis += f"""
  {i}. {asset.get('asset_code')} - {asset.get('asset_name')}
     • Health: {asset.get('health_score')}/100
     • Status: {asset.get('status')}
     • Pending Work Orders: {asset.get('pending_work_orders', 0)}
     • Maintenance Cost: SAR {asset.get('total_maintenance_cost', 0):,.2f}
"""
            
            data = {"assets": assets, "summary": {"critical": critical_assets, "poor": poor_assets}}
            
            if critical_assets > 0:
                recommendations.append(f"🚨 {critical_assets} assets in critical condition - consider replacement or major overhaul")
            if poor_assets > 0:
                recommendations.append(f"⚠️ {poor_assets} assets in poor condition - schedule preventive maintenance")
        
        elif insight_type == 'project':
            # Project performance insights
            projects = await get_project_performance(pool, filters)
            
            critical_projects = len([p for p in projects if p.get('project_health') == 'critical'])
            warning_projects = len([p for p in projects if p.get('project_health') == 'warning'])
            
            analysis = f"""
Project Performance Analysis
============================

📊 PROJECT OVERVIEW:
  • Total Projects: {len(projects)}
  • Critical: {critical_projects}
  • Warning: {warning_projects}
  • Healthy: {len([p for p in projects if p.get('project_health') == 'healthy'])}

🔝 PROJECTS AT RISK:
"""
            
            # Highlight risky projects
            at_risk = sorted(projects, key=lambda x: x.get('avg_consumption_pct', 0), reverse=True)[:3]
            for i, project in enumerate(at_risk, 1):
                analysis += f"""
  {i}. Project {project.get('project_id')}
     • Budget: SAR {project.get('total_budget', 0):,.2f}
     • Consumption: {project.get('avg_consumption_pct', 0)}%
     • Health: {project.get('project_health')}
     • Assets: {project.get('asset_count', 0)} ({project.get('assets_at_risk', 0)} at risk)
"""
            
            data = {"projects": projects, "summary": {"critical": critical_projects, "warning": warning_projects}}
            
            if critical_projects > 0:
                recommendations.append(f"🚨 {critical_projects} projects in critical state - executive review required")
            if warning_projects > 0:
                recommendations.append(f"⚠️ {warning_projects} projects showing warning signs - monitor closely")
        
        else:
            return {"success": False, "error": f"Unknown insight_type: {insight_type}"}
        
        return {
            "success": True,
            "insight_type": insight_type,
            "data": data,
            "analysis": analysis.strip(),
            "recommendations": recommendations,
            "note": "Dashboard insights generated from materialized views (may be cached)"
        }
    
    except Exception as e:
        return {"success": False, "error": f"Failed to generate insight: {str(e)}"}


async def _execute_answer_why_asset_red(pool: asyncpg.Pool, payload: Dict, proposal_id: int) -> Dict:
    """
    Execute ANSWER_WHY_ASSET_RED action.
    
    Explains why a specific asset is marked as red/critical on the dashboard.
    Analyzes health score, pending work orders, maintenance history, financial costs.
    
    Payload:
    - asset_id: int (required)
    
    Returns:
    - asset_code
    - asset_name
    - health_score
    - risk_level
    - explanation: Why it's red
    - contributing_factors: List of issues
    - recommendations: Actions to improve
    """
    from dashboard_core import get_asset_health_overview
    
    asset_id = payload.get('asset_id')
    
    if not asset_id:
        return {"success": False, "error": "asset_id required"}
    
    try:
        # Get asset from dashboard view
        assets = await get_asset_health_overview(pool, {'risk_level': None})  # Get all, filter after
        asset = next((a for a in assets if a.get('asset_id') == asset_id), None)
        
        if not asset:
            return {"success": False, "error": f"Asset {asset_id} not found"}
        
        contributing_factors = []
        explanation_parts = []
        recommendations = []
        
        # Analyze health score
        health_score = asset.get('health_score', 0)
        if health_score < 50:
            contributing_factors.append(f"❌ Critical health score: {health_score}/100")
            explanation_parts.append(f"The asset has a critical health score of {health_score}, indicating severe degradation.")
            recommendations.append("🔧 Schedule immediate inspection and repair")
        elif health_score < 70:
            contributing_factors.append(f"⚠️ Poor health score: {health_score}/100")
            explanation_parts.append(f"The asset has a poor health score of {health_score}, showing significant wear.")
        
        # Analyze pending work orders
        pending_orders = asset.get('pending_work_orders', 0)
        if pending_orders > 3:
            contributing_factors.append(f"📋 High pending work orders: {pending_orders}")
            explanation_parts.append(f"There are {pending_orders} pending work orders, indicating accumulated maintenance needs.")
            recommendations.append(f"📝 Complete pending work orders (Priority: {pending_orders} items)")
        elif pending_orders > 0:
            contributing_factors.append(f"📋 Pending work orders: {pending_orders}")
        
        # Analyze maintenance history
        preventive_count = asset.get('preventive_count', 0)
        corrective_count = asset.get('corrective_count', 0)
        if corrective_count > preventive_count * 2 and preventive_count > 0:
            contributing_factors.append(f"🔄 Maintenance imbalance: {corrective_count} corrective vs {preventive_count} preventive")
            explanation_parts.append("The asset has required more corrective maintenance than preventive, suggesting reactive rather than proactive care.")
            recommendations.append("📅 Increase preventive maintenance frequency")
        
        # Analyze lifecycle
        lifecycle_pct = asset.get('lifecycle_progress_pct', 0)
        if lifecycle_pct > 80:
            contributing_factors.append(f"⏳ Lifecycle: {lifecycle_pct:.1f}% of expected life consumed")
            explanation_parts.append(f"The asset has consumed {lifecycle_pct:.1f}% of its expected useful life.")
            if lifecycle_pct > 100:
                recommendations.append("💡 Asset beyond expected life - consider replacement")
        
        # Analyze costs
        maintenance_cost = asset.get('total_maintenance_cost', 0)
        book_value = asset.get('current_book_value', 0)
        if maintenance_cost > book_value * 0.5 and book_value > 0:
            contributing_factors.append(f"💰 High maintenance costs: SAR {maintenance_cost:,.2f} (50%+ of book value)")
            explanation_parts.append(f"Maintenance costs (SAR {maintenance_cost:,.2f}) exceed 50% of the asset's book value (SAR {book_value:,.2f}), suggesting poor economic efficiency.")
            recommendations.append("💡 Conduct economic analysis: repair vs replace")
        
        # Build explanation
        explanation = f"""
Why is {asset.get('asset_code')} ({asset.get('asset_name')}) marked RED?
======================================================================

RISK LEVEL: {asset.get('risk_level', 'unknown').upper()}
HEALTH SCORE: {health_score}/100 ({asset.get('health_category', 'unknown')})

CONTRIBUTING FACTORS:
"""
        for factor in contributing_factors:
            explanation += f"\n  • {factor}"
        
        explanation += "\n\nDETAILED ANALYSIS:\n"
        for part in explanation_parts:
            explanation += f"\n{part}\n"
        
        if not contributing_factors:
            explanation += "\nNo critical factors identified. Asset may be borderline or data may be incomplete."
        
        return {
            "success": True,
            "asset_id": asset_id,
            "asset_code": asset.get('asset_code'),
            "asset_name": asset.get('asset_name'),
            "health_score": health_score,
            "risk_level": asset.get('risk_level'),
            "explanation": explanation.strip(),
            "contributing_factors": contributing_factors,
            "recommendations": recommendations
        }
    
    except Exception as e:
        return {"success": False, "error": f"Failed to analyze asset: {str(e)}"}


async def _execute_answer_why_project_red(pool: asyncpg.Pool, payload: Dict, proposal_id: int) -> Dict:
    """
    Execute ANSWER_WHY_PROJECT_RED action.
    
    Explains why a specific project is marked as red/critical on the dashboard.
    Analyzes budget consumption, asset health, work order status, timeline.
    
    Payload:
    - project_id: int (required)
    
    Returns:
    - project_id
    - project_health
    - explanation: Why it's red
    - budget_analysis
    - asset_analysis
    - recommendations
    """
    from dashboard_core import get_project_performance
    
    project_id = payload.get('project_id')
    
    if not project_id:
        return {"success": False, "error": "project_id required"}
    
    try:
        # Get project from dashboard view
        projects = await get_project_performance(pool, {'project_id': project_id})
        
        if not projects:
            return {"success": False, "error": f"Project {project_id} not found"}
        
        project = projects[0]
        
        contributing_factors = []
        explanation_parts = []
        recommendations = []
        
        # Analyze budget health
        consumption_pct = project.get('avg_consumption_pct', 0)
        time_elapsed_pct = project.get('time_elapsed_pct', 0)
        
        if consumption_pct > 95:
            contributing_factors.append(f"💰 Budget nearly exhausted: {consumption_pct:.1f}%")
            explanation_parts.append(f"Budget consumption at {consumption_pct:.1f}% - project at risk of funding shortfall.")
            recommendations.append("🚨 Emergency budget review required")
        elif consumption_pct > time_elapsed_pct + 20:
            contributing_factors.append(f"💰 Overspending: {consumption_pct:.1f}% consumed vs {time_elapsed_pct:.1f}% time elapsed")
            explanation_parts.append(f"Project is overspending relative to timeline ({consumption_pct:.1f}% vs {time_elapsed_pct:.1f}% time).")
            recommendations.append("💡 Review spending controls and forecast completion")
        
        # Analyze asset health
        assets_at_risk = project.get('assets_at_risk', 0)
        avg_asset_health = project.get('avg_asset_health', 0)
        
        if assets_at_risk > 0:
            contributing_factors.append(f"🔧 Assets at risk: {assets_at_risk}")
            explanation_parts.append(f"{assets_at_risk} assets are in poor or critical condition.")
            recommendations.append(f"🔧 Address {assets_at_risk} at-risk assets immediately")
        
        if avg_asset_health < 60:
            contributing_factors.append(f"📉 Low average asset health: {avg_asset_health:.1f}/100")
            explanation_parts.append("Overall asset health is below acceptable thresholds.")
        
        # Analyze work orders
        overdue_orders = project.get('overdue_work_orders', 0)
        completion_rate = project.get('work_order_completion_rate', 0)
        
        if overdue_orders > 5:
            contributing_factors.append(f"📋 High overdue work orders: {overdue_orders}")
            explanation_parts.append(f"{overdue_orders} work orders are overdue, indicating maintenance backlog.")
            recommendations.append("📝 Clear maintenance backlog")
        
        if completion_rate < 60:
            contributing_factors.append(f"📊 Low completion rate: {completion_rate:.1f}%")
            explanation_parts.append(f"Work order completion rate at {completion_rate:.1f}% indicates slow execution.")
        
        # Analyze availability
        availability_rate = project.get('asset_availability_rate', 0)
        if availability_rate < 70:
            contributing_factors.append(f"⏸️ Low asset availability: {availability_rate:.1f}%")
            explanation_parts.append(f"Only {availability_rate:.1f}% of project assets are operational.")
            recommendations.append("🔄 Improve asset uptime")
        
        # Build explanation
        explanation = f"""
Why is Project {project_id} marked RED?
======================================

PROJECT HEALTH: {project.get('project_health', 'unknown').upper()}

BUDGET STATUS:
  • Total Budget: SAR {project.get('total_budget', 0):,.2f}
  • Consumed: SAR {project.get('total_consumed', 0):,.2f} ({consumption_pct:.1f}%)
  • Available: SAR {project.get('total_available', 0):,.2f}
  • Time Elapsed: {time_elapsed_pct:.1f}%

ASSET STATUS:
  • Total Assets: {project.get('asset_count', 0)}
  • Operational: {project.get('operational_assets', 0)}
  • At Risk: {assets_at_risk}
  • Average Health: {avg_asset_health:.1f}/100

WORK ORDER STATUS:
  • Total: {project.get('work_order_count', 0)}
  • Completed: {project.get('completed_work_orders', 0)}
  • Overdue: {overdue_orders}
  • Completion Rate: {completion_rate:.1f}%

CONTRIBUTING FACTORS:
"""
        for factor in contributing_factors:
            explanation += f"\n  • {factor}"
        
        explanation += "\n\nDETAILED ANALYSIS:\n"
        for part in explanation_parts:
            explanation += f"\n{part}\n"
        
        if not contributing_factors:
            explanation += "\nNo critical factors identified. Project may be borderline or data may be incomplete."
        
        return {
            "success": True,
            "project_id": project_id,
            "project_health": project.get('project_health'),
            "explanation": explanation.strip(),
            "contributing_factors": contributing_factors,
            "budget_analysis": {
                "total": float(project.get('total_budget', 0)),
                "consumed": float(project.get('total_consumed', 0)),
                "consumption_pct": float(consumption_pct),
                "time_elapsed_pct": float(time_elapsed_pct)
            },
            "asset_analysis": {
                "total": project.get('asset_count', 0),
                "at_risk": assets_at_risk,
                "avg_health": float(avg_asset_health)
            },
            "recommendations": recommendations
        }
    
    except Exception as e:
        return {"success": False, "error": f"Failed to analyze project: {str(e)}"}


async def _execute_find_high_cost_assets(pool: asyncpg.Pool, payload: Dict, proposal_id: int) -> Dict:
    """
    Execute FIND_HIGH_COST_ASSETS action.
    
    Finds assets with high maintenance costs relative to book value.
    Useful for identifying assets to replace vs repair.
    
    Payload:
    - min_cost_ratio: float (default: 0.5 = 50% of book value)
    - limit: int (default: 20)
    - location_id: int (optional filter)
    
    Returns:
    - assets: List of high-cost assets
    - summary: Aggregate statistics
    - recommendations
    """
    from dashboard_core import get_asset_health_overview
    
    min_cost_ratio = payload.get('min_cost_ratio', 0.5)
    limit = payload.get('limit', 20)
    location_id = payload.get('location_id')
    
    try:
        # Get all assets
        filters = {}
        if location_id:
            filters['location_id'] = location_id
        
        assets = await get_asset_health_overview(pool, filters)
        
        # Filter by cost ratio
        high_cost_assets = []
        for asset in assets:
            maintenance_cost = asset.get('total_maintenance_cost', 0)
            book_value = asset.get('current_book_value', 1)  # Avoid division by zero
            
            if book_value > 0:
                cost_ratio = maintenance_cost / book_value
                if cost_ratio >= min_cost_ratio:
                    high_cost_assets.append({
                        'asset_id': asset.get('asset_id'),
                        'asset_code': asset.get('asset_code'),
                        'asset_name': asset.get('asset_name'),
                        'asset_type': asset.get('asset_type'),
                        'health_score': asset.get('health_score'),
                        'book_value': float(book_value),
                        'maintenance_cost': float(maintenance_cost),
                        'cost_ratio': float(cost_ratio),
                        'lifecycle_progress_pct': float(asset.get('lifecycle_progress_pct', 0)),
                        'recommendation': _get_replacement_recommendation(cost_ratio, asset.get('lifecycle_progress_pct', 0), asset.get('health_score', 0))
                    })
        
        # Sort by cost ratio descending
        high_cost_assets.sort(key=lambda x: x['cost_ratio'], reverse=True)
        
        # Limit results
        high_cost_assets = high_cost_assets[:limit]
        
        # Calculate summary
        total_book_value = sum(a['book_value'] for a in high_cost_assets)
        total_maintenance_cost = sum(a['maintenance_cost'] for a in high_cost_assets)
        avg_cost_ratio = sum(a['cost_ratio'] for a in high_cost_assets) / len(high_cost_assets) if high_cost_assets else 0
        
        # Generate explanation
        explanation = f"""
High-Cost Assets Analysis
=========================

SEARCH CRITERIA:
  • Minimum Cost Ratio: {min_cost_ratio * 100:.0f}% (maintenance cost / book value)
  • Limit: {limit} assets
  • Location Filter: {location_id if location_id else 'All locations'}

RESULTS:
  • Assets Found: {len(high_cost_assets)}
  • Total Book Value: SAR {total_book_value:,.2f}
  • Total Maintenance Cost: SAR {total_maintenance_cost:,.2f}
  • Average Cost Ratio: {avg_cost_ratio * 100:.1f}%

TOP HIGH-COST ASSETS:
"""
        
        for i, asset in enumerate(high_cost_assets[:10], 1):
            explanation += f"""
  {i}. {asset['asset_code']} - {asset['asset_name']}
     • Type: {asset['asset_type']}
     • Book Value: SAR {asset['book_value']:,.2f}
     • Maintenance Cost: SAR {asset['maintenance_cost']:,.2f} ({asset['cost_ratio'] * 100:.1f}%)
     • Health: {asset['health_score']}/100
     • Lifecycle: {asset['lifecycle_progress_pct']:.1f}% consumed
     • Recommendation: {asset['recommendation']}
"""
        
        # Generate recommendations
        recommendations = []
        if len(high_cost_assets) > 0:
            recommendations.append(f"📊 {len(high_cost_assets)} assets have maintenance costs ≥{min_cost_ratio * 100:.0f}% of book value")
        
        replacement_candidates = [a for a in high_cost_assets if a['cost_ratio'] > 0.8 or a['lifecycle_progress_pct'] > 90]
        if replacement_candidates:
            recommendations.append(f"🔄 {len(replacement_candidates)} assets are strong replacement candidates")
        
        if total_maintenance_cost > total_book_value:
            recommendations.append("⚠️ Total maintenance costs exceed total book value - asset portfolio optimization needed")
        
        return {
            "success": True,
            "assets": high_cost_assets,
            "summary": {
                "count": len(high_cost_assets),
                "total_book_value": float(total_book_value),
                "total_maintenance_cost": float(total_maintenance_cost),
                "avg_cost_ratio": float(avg_cost_ratio)
            },
            "explanation": explanation.strip(),
            "recommendations": recommendations,
            "note": f"Showing assets with maintenance cost ≥ {min_cost_ratio * 100:.0f}% of book value"
        }
    
    except Exception as e:
        return {"success": False, "error": f"Failed to find high-cost assets: {str(e)}"}


def _get_replacement_recommendation(cost_ratio: float, lifecycle_pct: float, health_score: int) -> str:
    """
    Generate recommendation based on cost ratio, lifecycle, and health.
    """
    if cost_ratio > 1.0 or lifecycle_pct > 100:
        return "🔴 REPLACE - Costs exceed value or past expected life"
    elif cost_ratio > 0.8 and health_score < 50:
        return "🟠 EVALUATE - High costs + poor health"
    elif lifecycle_pct > 90:
        return "🟡 MONITOR - Approaching end of life"
    elif cost_ratio > 0.7:
        return "🟡 REVIEW - Maintenance costs approaching book value"
    else:
        return "🟢 CONTINUE - Within acceptable parameters"
