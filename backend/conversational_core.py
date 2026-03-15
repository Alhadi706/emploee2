"""
conversational_core.py

Phase 8.5: Database schema for conversational operations.

Tables:
- conversational_users: User identities across channels
- conversational_messages: Message history and audit trail
- service_requests: Citizen service requests from chat
- employee_notifications: Employee task notifications
- command_audit: Command execution audit log
"""

import asyncpg
import logging
from datetime import datetime
from typing import Optional, Dict, Any, List

logger = logging.getLogger(__name__)


async def init_conversational_schema(pool: asyncpg.Pool):
    """Initialize conversational operations schema."""
    logger.info("🗣️ Initializing Conversational Operations schema...")
    
    async with pool.acquire() as conn:
        # Create schema
        await conn.execute("CREATE SCHEMA IF NOT EXISTS conversational_core;")
        
        # ====================================================================
        # 1. CONVERSATIONAL USERS - Link external IDs to internal records
        # ====================================================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS conversational_core.users (
                id SERIAL PRIMARY KEY,
                
                -- Platform identity
                channel VARCHAR(50) NOT NULL,  -- telegram, whatsapp, sms
                channel_user_id VARCHAR(200) NOT NULL,  -- Platform-specific ID
                
                -- Internal linking
                employee_id INTEGER,  -- Link to erp_core.employees (if employee)
                citizen_id INTEGER,  -- Link to future citizens table
                
                -- User info from platform
                username VARCHAR(200),
                first_name VARCHAR(200),
                last_name VARCHAR(200),
                phone_number VARCHAR(50),
                
                -- Role & permissions
                role VARCHAR(50) DEFAULT 'citizen',  -- citizen, employee, admin
                permissions JSONB DEFAULT '[]'::jsonb,
                
                -- Status
                is_active BOOLEAN DEFAULT TRUE,
                is_verified BOOLEAN DEFAULT FALSE,
                verification_code VARCHAR(20),
                verification_expires_at TIMESTAMP,
                
                -- Preferences
                language VARCHAR(10) DEFAULT 'ar',
                timezone VARCHAR(50) DEFAULT 'Asia/Riyadh',
                notifications_enabled BOOLEAN DEFAULT TRUE,
                
                -- Metadata
                first_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                total_messages INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                
                UNIQUE(channel, channel_user_id)
            );
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_conv_users_channel_user 
            ON conversational_core.users(channel, channel_user_id);
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_conv_users_employee 
            ON conversational_core.users(employee_id) 
            WHERE employee_id IS NOT NULL;
        """)
        
        # ====================================================================
        # 2. CONVERSATIONAL MESSAGES - Complete message audit trail
        # ====================================================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS conversational_core.messages (
                id SERIAL PRIMARY KEY,
                
                -- Message identity
                message_id VARCHAR(200) NOT NULL,  -- Platform message ID
                channel VARCHAR(50) NOT NULL,
                direction VARCHAR(20) NOT NULL,  -- incoming, outgoing
                
                -- User
                user_id INTEGER REFERENCES conversational_core.users(id),
                channel_user_id VARCHAR(200) NOT NULL,
                
                -- Content
                message_text TEXT,
                message_type VARCHAR(50) DEFAULT 'text',  -- text, command, image, document, location
                attachments JSONB DEFAULT '[]'::jsonb,
                
                -- Command tracking (if message is command)
                is_command BOOLEAN DEFAULT FALSE,
                command_name VARCHAR(100),
                command_args JSONB DEFAULT '[]'::jsonb,
                
                -- Context
                session_id VARCHAR(100),
                conversation_id VARCHAR(100),
                thread_id VARCHAR(100),
                
                -- Linked entities
                service_request_id INTEGER,  -- Link to service request created from this
                work_order_id INTEGER,  -- Link to work order
                proposal_id INTEGER,  -- Link to assistant proposal
                
                -- Status
                status VARCHAR(50) DEFAULT 'received',  -- received, processed, failed, delivered
                processed_at TIMESTAMP,
                error_message TEXT,
                
                -- Metadata
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                raw_data JSONB,  -- Full platform payload
                
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_conv_messages_user 
            ON conversational_core.messages(user_id, timestamp DESC);
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_conv_messages_command 
            ON conversational_core.messages(command_name, timestamp DESC) 
            WHERE is_command = TRUE;
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_conv_messages_session 
            ON conversational_core.messages(session_id, timestamp);
        """)
        
        # ====================================================================
        # 3. SERVICE REQUESTS - Citizen requests from chat
        # ====================================================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS conversational_core.service_requests (
                id SERIAL PRIMARY KEY,
                
                -- Request identity
                request_number VARCHAR(50) UNIQUE NOT NULL,  -- e.g., REQ-2026-001
                
                -- Source
                user_id INTEGER REFERENCES conversational_core.users(id),
                channel VARCHAR(50) NOT NULL,
                originating_message_id INTEGER REFERENCES conversational_core.messages(id),
                
                -- Content
                request_type VARCHAR(100) NOT NULL,  -- complaint, inquiry, maintenance_request, service_request
                category VARCHAR(100),  -- water, electricity, roads, waste, etc.
                subject VARCHAR(500) NOT NULL,
                description TEXT,
                
                -- Location (if provided)
                location_id INTEGER,  -- Link to gis_core.locations
                latitude DECIMAL(10, 8),
                longitude DECIMAL(11, 8),
                location_description TEXT,
                
                -- Attachments
                attachments JSONB DEFAULT '[]'::jsonb,  -- Photos, documents
                
                -- Auto-classification
                ai_classification JSONB,  -- AI-suggested category, priority, department
                confidence_score DECIMAL(3, 2),
                
                -- Assignment
                assigned_to_department_id INTEGER,  -- Link to admin_core.departments
                assigned_to_employee_id INTEGER,  -- Link to employees
                assigned_at TIMESTAMP,
                
                -- Status tracking
                status VARCHAR(50) DEFAULT 'pending',  -- pending, assigned, in_progress, resolved, closed, cancelled
                priority VARCHAR(20) DEFAULT 'normal',  -- low, normal, high, urgent
                
                -- Response
                response_text TEXT,
                response_sent_at TIMESTAMP,
                
                -- Linked actions
                work_order_id INTEGER,  -- If work order was created
                ticket_id INTEGER,  -- If ticketing system integration
                
                -- SLA tracking
                expected_response_time INTERVAL,
                expected_resolution_time INTERVAL,
                first_response_at TIMESTAMP,
                resolved_at TIMESTAMP,
                closed_at TIMESTAMP,
                
                -- Satisfaction
                citizen_rating INTEGER,  -- 1-5 stars
                citizen_feedback TEXT,
                
                -- Metadata
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by VARCHAR(100),
                updated_by VARCHAR(100)
            );
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_service_requests_user 
            ON conversational_core.service_requests(user_id, created_at DESC);
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_service_requests_status 
            ON conversational_core.service_requests(status, priority, created_at DESC);
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_service_requests_assigned 
            ON conversational_core.service_requests(assigned_to_employee_id, status) 
            WHERE assigned_to_employee_id IS NOT NULL;
        """)
        
        # ====================================================================
        # 4. EMPLOYEE NOTIFICATIONS - Push notifications to employees
        # ====================================================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS conversational_core.employee_notifications (
                id SERIAL PRIMARY KEY,
                
                -- Target
                employee_id INTEGER NOT NULL,
                user_id INTEGER REFERENCES conversational_core.users(id),  -- Conversational user link
                
                -- Notification content
                notification_type VARCHAR(100) NOT NULL,  -- new_service_request, approval_needed, work_order_assigned, deadline_reminder
                title VARCHAR(500) NOT NULL,
                message TEXT NOT NULL,
                
                -- Linked entity
                entity_type VARCHAR(100),  -- service_request, work_order, proposal, budget
                entity_id INTEGER,
                
                -- Action required
                action_required BOOLEAN DEFAULT FALSE,
                action_type VARCHAR(100),  -- approve, review, start_work, provide_update
                action_url TEXT,  -- Deep link to web platform (optional)
                
                -- Interactive buttons (for Telegram/WhatsApp)
                inline_actions JSONB,  -- [{\"text\": \"Approve\", \"command\": \"/approve 123\"}]
                
                -- Status
                status VARCHAR(50) DEFAULT 'pending',  -- pending, sent, delivered, read, acted_upon
                sent_at TIMESTAMP,
                delivered_at TIMESTAMP,
                read_at TIMESTAMP,
                acted_at TIMESTAMP,
                
                -- Retry logic
                retry_count INTEGER DEFAULT 0,
                last_retry_at TIMESTAMP,
                
                -- Priority
                priority VARCHAR(20) DEFAULT 'normal',  -- low, normal, high, urgent
                
                -- Expiry
                expires_at TIMESTAMP,  -- Auto-cancel if not acted upon
                
                -- Metadata
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by VARCHAR(100) DEFAULT 'system'
            );
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_employee_notifs_employee 
            ON conversational_core.employee_notifications(employee_id, status, created_at DESC);
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_employee_notifs_entity 
            ON conversational_core.employee_notifications(entity_type, entity_id);
        """)
        
        # ====================================================================
        # 5. COMMAND AUDIT - Security audit trail for all commands
        # ====================================================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS conversational_core.command_audit (
                id SERIAL PRIMARY KEY,
                
                -- Identity
                message_id INTEGER REFERENCES conversational_core.messages(id),
                user_id INTEGER REFERENCES conversational_core.users(id),
                employee_id INTEGER,  -- If user is employee
                
                -- Command details
                command_name VARCHAR(100) NOT NULL,
                command_args JSONB DEFAULT '[]'::jsonb,
                full_command_text TEXT,
                
                -- Authorization
                role VARCHAR(50),
                permissions JSONB,
                authorization_status VARCHAR(50),  -- authorized, unauthorized, pending
                authorization_reason TEXT,
                
                -- Execution
                execution_status VARCHAR(50),  -- not_executed, executed, failed, requires_approval
                execution_result JSONB,
                error_message TEXT,
                
                -- Proposal tracking (if Human-in-the-Loop)
                proposal_id INTEGER,  -- Link to assistant proposals
                requires_approval BOOLEAN DEFAULT FALSE,
                approved_by_employee_id INTEGER,
                approved_at TIMESTAMP,
                approval_notes TEXT,
                
                -- Linked entities created/modified
                created_entity_type VARCHAR(100),
                created_entity_id INTEGER,
                modified_entities JSONB,  -- [{\"type\": \"work_order\", \"id\": 123}]
                
                -- Risk assessment
                risk_level VARCHAR(20),  -- low, medium, high, critical
                risk_factors JSONB,
                
                -- Metadata
                executed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                ip_address VARCHAR(50),
                user_agent TEXT
            );
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_command_audit_user 
            ON conversational_core.command_audit(user_id, executed_at DESC);
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_command_audit_command 
            ON conversational_core.command_audit(command_name, executed_at DESC);
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_command_audit_proposal 
            ON conversational_core.command_audit(proposal_id) 
            WHERE proposal_id IS NOT NULL;
        """)
        
        logger.info("✅ Conversational Operations schema initialized: 5 tables + 13 indexes")


# ============================================================================
# CONVERSATIONAL USERS - CRUD OPERATIONS
# ============================================================================

async def get_or_create_conversational_user(
    pool: asyncpg.Pool,
    channel: str,
    channel_user_id: str,
    username: Optional[str] = None,
    first_name: Optional[str] = None,
    last_name: Optional[str] = None,
    phone_number: Optional[str] = None
) -> Dict[str, Any]:
    """
    Get existing conversational user or create new one.
    Returns user record.
    """
    async with pool.acquire() as conn:
        # Try to find existing
        user = await conn.fetchrow("""
            SELECT * FROM conversational_core.users
            WHERE channel = $1 AND channel_user_id = $2
        """, channel, channel_user_id)
        
        if user:
            # Update last_seen_at
            await conn.execute("""
                UPDATE conversational_core.users
                SET last_seen_at = CURRENT_TIMESTAMP,
                    total_messages = total_messages + 1
                WHERE id = $1
            """, user['id'])
            
            return dict(user)
        
        # Create new user
        new_user = await conn.fetchrow("""
            INSERT INTO conversational_core.users (
                channel, channel_user_id, username, first_name, last_name, phone_number
            ) VALUES ($1, $2, $3, $4, $5, $6)
            RETURNING *
        """, channel, channel_user_id, username, first_name, last_name, phone_number)
        
        logger.info(f"Created new conversational user: {channel}:{channel_user_id}")
        return dict(new_user)


async def link_conversational_user_to_employee(
    pool: asyncpg.Pool,
    user_id: int,
    employee_id: int
) -> bool:
    """Link conversational user to employee record."""
    async with pool.acquire() as conn:
        await conn.execute("""
            UPDATE conversational_core.users
            SET employee_id = $2,
                role = 'employee',
                updated_at = CURRENT_TIMESTAMP
            WHERE id = $1
        """, user_id, employee_id)
        
        logger.info(f"Linked conversational user {user_id} to employee {employee_id}")
        return True


# ============================================================================
# SERVICE REQUESTS - CRUD OPERATIONS
# ============================================================================

async def create_service_request_from_message(
    pool: asyncpg.Pool,
    user_id: int,
    channel: str,
    message_id: int,
    request_type: str,
    subject: str,
    description: str,
    category: Optional[str] = None,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    attachments: Optional[List[Dict]] = None
) -> Dict[str, Any]:
    """
    Create service request from citizen message.
    Returns service request record with generated request_number.
    """
    async with pool.acquire() as conn:
        # Generate request number
        request_number = await _generate_request_number(conn)
        
        # Create service request
        service_request = await conn.fetchrow("""
            INSERT INTO conversational_core.service_requests (
                request_number, user_id, channel, originating_message_id,
                request_type, category, subject, description,
                latitude, longitude, attachments
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
            RETURNING *
        """, request_number, user_id, channel, message_id, request_type, category,
            subject, description, latitude, longitude, attachments or [])
        
        logger.info(f"Created service request: {request_number}")
        return dict(service_request)


async def _generate_request_number(conn) -> str:
    """Generate unique service request number (REQ-YYYY-NNNN)"""
    from datetime import datetime
    
    year = datetime.now().year
    
    # Get last request number for this year
    last_request = await conn.fetchrow("""
        SELECT request_number FROM conversational_core.service_requests
        WHERE request_number LIKE $1
        ORDER BY id DESC
        LIMIT 1
    """, f"REQ-{year}-%")
    
    if last_request:
        last_num = int(last_request['request_number'].split('-')[-1])
        next_num = last_num + 1
    else:
        next_num = 1
    
    return f"REQ-{year}-{next_num:04d}"


# ============================================================================
# EMPLOYEE NOTIFICATIONS
# ============================================================================

async def send_employee_notification(
    pool: asyncpg.Pool,
    employee_id: int,
    notification_type: str,
    title: str,
    message: str,
    entity_type: Optional[str] = None,
    entity_id: Optional[int] = None,
    action_required: bool = False,
    action_type: Optional[str] = None,
    inline_actions: Optional[List[Dict]] = None,
    priority: str = 'normal'
) -> Dict[str, Any]:
    """
    Create employee notification (will be sent via messaging channels).
    Returns notification record.
    """
    async with pool.acquire() as conn:
        # Find conversational user for employee
        user = await conn.fetchrow("""
            SELECT id FROM conversational_core.users
            WHERE employee_id = $1 AND is_active = TRUE
            LIMIT 1
        """, employee_id)
        
        user_id = user['id'] if user else None
        
        # Create notification
        notification = await conn.fetchrow("""
            INSERT INTO conversational_core.employee_notifications (
                employee_id, user_id, notification_type, title, message,
                entity_type, entity_id, action_required, action_type,
                inline_actions, priority
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
            RETURNING *
        """, employee_id, user_id, notification_type, title, message,
            entity_type, entity_id, action_required, action_type,
            inline_actions or [], priority)
        
        logger.info(f"Created notification for employee {employee_id}: {notification_type}")
        return dict(notification)


# ============================================================================
# COMMAND AUDIT
# ============================================================================

async def log_command_execution(
    pool: asyncpg.Pool,
    message_id: int,
    user_id: int,
    command_name: str,
    command_args: List[str],
    authorization_status: str,
    execution_status: str,
    employee_id: Optional[int] = None,
    proposal_id: Optional[int] = None,
    execution_result: Optional[Dict] = None,
    error_message: Optional[str] = None
) -> int:
    """
    Log command execution to audit trail.
    Returns audit log ID.
    """
    async with pool.acquire() as conn:
        audit_id = await conn.fetchval("""
            INSERT INTO conversational_core.command_audit (
                message_id, user_id, employee_id, command_name, command_args,
                authorization_status, execution_status, proposal_id,
                execution_result, error_message
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
            RETURNING id
        """, message_id, user_id, employee_id, command_name, command_args,
            authorization_status, execution_status, proposal_id,
            execution_result or {}, error_message)
        
        return audit_id
