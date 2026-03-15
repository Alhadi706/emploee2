"""
ADMINISTRATIVE STRUCTURE & CORRESPONDENCE SYSTEM
================================================

Government-grade administrative hierarchy and formal correspondence management.

Features:
- Dynamic organizational structure (departments, sections, units)
- Formal correspondence (incoming letters, outgoing letters, internal memos)
- Automatic reference numbers
- Status tracking and routing
- Attachments and marginal notes
- Full audit trail
"""

import asyncpg
import logging
from datetime import datetime, date
from typing import Optional, Dict, Any, List
from enum import Enum

logger = logging.getLogger(__name__)


# ============================================================================
# ENUMS
# ============================================================================

class UnitType(str, Enum):
    """Organizational unit types"""
    DEPARTMENT = "department"
    SECTION = "section"
    DIVISION = "division"
    OFFICE = "office"
    UNIT = "unit"


class CorrespondenceType(str, Enum):
    """Types of correspondence"""
    INCOMING = "incoming"  # From external entities
    OUTGOING = "outgoing"  # To external entities
    INTERNAL = "internal"  # Between departments


class CorrespondenceStatus(str, Enum):
    """Correspondence workflow status"""
    DRAFT = "draft"
    SENT = "sent"
    RECEIVED = "received"
    UNDER_REVIEW = "under_review"
    FORWARDED = "forwarded"
    REPLIED = "replied"
    ARCHIVED = "archived"


class Priority(str, Enum):
    """Correspondence priority levels"""
    NORMAL = "normal"
    URGENT = "urgent"
    CONFIDENTIAL = "confidential"


class RoutingType(str, Enum):
    """Routing action types"""
    FORWARD = "forward"
    CC = "cc"
    REPLY = "reply"
    DELEGATE = "delegate"


class CommentType(str, Enum):
    """Comment types"""
    COMMENT = "comment"
    MARGINAL_NOTE = "marginal_note"
    INSTRUCTION = "instruction"
    REVIEW = "review"


# ============================================================================
# SCHEMA INITIALIZATION
# ============================================================================

async def init_admin_schema(pool: asyncpg.Pool) -> None:
    """
    Initialize administrative structure and correspondence schema.
    
    Creates 9 tables:
    1. departments - Top-level organizational units
    2. sections - Sub-units within departments
    3. organizational_units - Flexible hierarchy
    4. incoming_letters - External incoming correspondence
    5. outgoing_letters - External outgoing correspondence
    6. internal_memos - Internal communication
    7. correspondence_attachments - File attachments
    8. correspondence_comments - Comments and marginal notes
    9. correspondence_routing - Routing history
    """
    logger.info("🏛️ Initializing admin_core schema...")
    
    async with pool.acquire() as conn:
        # Create schema
        await conn.execute("CREATE SCHEMA IF NOT EXISTS admin_core")
        
        # ====================================================================
        # TABLE 1: departments
        # ====================================================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS admin_core.departments (
                id SERIAL PRIMARY KEY,
                department_code VARCHAR(50) UNIQUE NOT NULL,
                department_name VARCHAR(200) NOT NULL,
                department_name_ar VARCHAR(200),
                parent_department_id INTEGER REFERENCES admin_core.departments(id),
                description TEXT,
                head_employee_id INTEGER,  -- References hr_core.employees
                is_active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by VARCHAR(100),
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_by VARCHAR(100)
            )
        """)
        
        # Indexes for departments
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_departments_code ON admin_core.departments(department_code)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_departments_parent ON admin_core.departments(parent_department_id)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_departments_head ON admin_core.departments(head_employee_id)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_departments_active ON admin_core.departments(is_active)
        """)
        
        # ====================================================================
        # TABLE 2: sections
        # ====================================================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS admin_core.sections (
                id SERIAL PRIMARY KEY,
                section_code VARCHAR(50) UNIQUE NOT NULL,
                section_name VARCHAR(200) NOT NULL,
                section_name_ar VARCHAR(200),
                department_id INTEGER REFERENCES admin_core.departments(id) ON DELETE CASCADE,
                description TEXT,
                head_employee_id INTEGER,  -- References hr_core.employees
                is_active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by VARCHAR(100),
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_by VARCHAR(100)
            )
        """)
        
        # Indexes for sections
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_sections_code ON admin_core.sections(section_code)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_sections_department ON admin_core.sections(department_id)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_sections_head ON admin_core.sections(head_employee_id)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_sections_active ON admin_core.sections(is_active)
        """)
        
        # ====================================================================
        # TABLE 3: organizational_units (flexible hierarchy)
        # ====================================================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS admin_core.organizational_units (
                id SERIAL PRIMARY KEY,
                unit_code VARCHAR(50) UNIQUE NOT NULL,
                unit_name VARCHAR(200) NOT NULL,
                unit_name_ar VARCHAR(200),
                unit_type VARCHAR(50) NOT NULL,  -- department/section/division/office/unit
                parent_unit_id INTEGER REFERENCES admin_core.organizational_units(id),
                department_id INTEGER REFERENCES admin_core.departments(id),
                section_id INTEGER REFERENCES admin_core.sections(id),
                level INTEGER DEFAULT 1,  -- Hierarchy level (1=top, 2=dept, 3=section)
                head_employee_id INTEGER,  -- References hr_core.employees
                project_id INTEGER,  -- Optional: for project-specific units
                is_active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by VARCHAR(100),
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_by VARCHAR(100)
            )
        """)
        
        # Indexes for organizational_units
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_org_units_code ON admin_core.organizational_units(unit_code)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_org_units_type ON admin_core.organizational_units(unit_type)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_org_units_parent ON admin_core.organizational_units(parent_unit_id)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_org_units_department ON admin_core.organizational_units(department_id)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_org_units_section ON admin_core.organizational_units(section_id)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_org_units_level ON admin_core.organizational_units(level)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_org_units_project ON admin_core.organizational_units(project_id)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_org_units_active ON admin_core.organizational_units(is_active)
        """)
        
        # ====================================================================
        # TABLE 4: incoming_letters
        # ====================================================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS admin_core.incoming_letters (
                id SERIAL PRIMARY KEY,
                reference_number VARCHAR(100) UNIQUE NOT NULL,
                external_reference VARCHAR(200),  -- Original sender's reference
                sender_name VARCHAR(200) NOT NULL,  -- External entity name
                sender_organization VARCHAR(200),
                subject VARCHAR(500) NOT NULL,
                content TEXT,
                priority VARCHAR(50) DEFAULT 'normal',
                received_date DATE NOT NULL,
                received_by INTEGER,  -- Employee who registered it
                recipient_department_id INTEGER REFERENCES admin_core.departments(id),
                recipient_section_id INTEGER REFERENCES admin_core.sections(id),
                assigned_to INTEGER,  -- Employee assigned to handle
                status VARCHAR(50) DEFAULT 'received',
                due_date DATE,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by VARCHAR(100),
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_by VARCHAR(100)
            )
        """)
        
        # Indexes for incoming_letters
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_incoming_reference ON admin_core.incoming_letters(reference_number)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_incoming_sender ON admin_core.incoming_letters(sender_name)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_incoming_department ON admin_core.incoming_letters(recipient_department_id)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_incoming_section ON admin_core.incoming_letters(recipient_section_id)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_incoming_assigned ON admin_core.incoming_letters(assigned_to)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_incoming_status ON admin_core.incoming_letters(status)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_incoming_received_date ON admin_core.incoming_letters(received_date)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_incoming_due_date ON admin_core.incoming_letters(due_date)
        """)
        
        # ====================================================================
        # TABLE 5: outgoing_letters
        # ====================================================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS admin_core.outgoing_letters (
                id SERIAL PRIMARY KEY,
                reference_number VARCHAR(100) UNIQUE NOT NULL,
                recipient_name VARCHAR(200) NOT NULL,  -- External entity name
                recipient_organization VARCHAR(200),
                recipient_address TEXT,
                subject VARCHAR(500) NOT NULL,
                content TEXT NOT NULL,
                priority VARCHAR(50) DEFAULT 'normal',
                sender_department_id INTEGER REFERENCES admin_core.departments(id),
                sender_section_id INTEGER REFERENCES admin_core.sections(id),
                prepared_by INTEGER,  -- Employee who prepared
                approved_by INTEGER,  -- Employee who approved
                sent_date DATE,
                status VARCHAR(50) DEFAULT 'draft',
                in_reply_to INTEGER REFERENCES admin_core.incoming_letters(id),  -- Reply to incoming
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by VARCHAR(100),
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_by VARCHAR(100)
            )
        """)
        
        # Indexes for outgoing_letters
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_outgoing_reference ON admin_core.outgoing_letters(reference_number)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_outgoing_recipient ON admin_core.outgoing_letters(recipient_name)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_outgoing_department ON admin_core.outgoing_letters(sender_department_id)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_outgoing_section ON admin_core.outgoing_letters(sender_section_id)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_outgoing_prepared ON admin_core.outgoing_letters(prepared_by)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_outgoing_approved ON admin_core.outgoing_letters(approved_by)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_outgoing_status ON admin_core.outgoing_letters(status)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_outgoing_sent_date ON admin_core.outgoing_letters(sent_date)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_outgoing_reply_to ON admin_core.outgoing_letters(in_reply_to)
        """)
        
        # ====================================================================
        # TABLE 6: internal_memos
        # ====================================================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS admin_core.internal_memos (
                id SERIAL PRIMARY KEY,
                reference_number VARCHAR(100) UNIQUE NOT NULL,
                subject VARCHAR(500) NOT NULL,
                content TEXT NOT NULL,
                priority VARCHAR(50) DEFAULT 'normal',
                sender_employee_id INTEGER NOT NULL,  -- Employee sender
                sender_department_id INTEGER REFERENCES admin_core.departments(id),
                sender_section_id INTEGER REFERENCES admin_core.sections(id),
                recipient_employee_id INTEGER,  -- Employee recipient (optional)
                recipient_department_id INTEGER REFERENCES admin_core.departments(id),
                recipient_section_id INTEGER REFERENCES admin_core.sections(id),
                status VARCHAR(50) DEFAULT 'draft',
                sent_date DATE,
                received_date DATE,
                due_date DATE,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by VARCHAR(100),
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_by VARCHAR(100)
            )
        """)
        
        # Indexes for internal_memos
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_memos_reference ON admin_core.internal_memos(reference_number)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_memos_sender_emp ON admin_core.internal_memos(sender_employee_id)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_memos_sender_dept ON admin_core.internal_memos(sender_department_id)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_memos_recipient_emp ON admin_core.internal_memos(recipient_employee_id)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_memos_recipient_dept ON admin_core.internal_memos(recipient_department_id)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_memos_status ON admin_core.internal_memos(status)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_memos_sent_date ON admin_core.internal_memos(sent_date)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_memos_due_date ON admin_core.internal_memos(due_date)
        """)
        
        # ====================================================================
        # TABLE 7: correspondence_attachments
        # ====================================================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS admin_core.correspondence_attachments (
                id SERIAL PRIMARY KEY,
                correspondence_id INTEGER NOT NULL,
                correspondence_type VARCHAR(50) NOT NULL,  -- incoming/outgoing/internal
                file_name VARCHAR(500) NOT NULL,
                file_path VARCHAR(1000) NOT NULL,
                file_size BIGINT,  -- In bytes
                file_type VARCHAR(100),  -- MIME type
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                uploaded_by VARCHAR(100)
            )
        """)
        
        # Indexes for correspondence_attachments
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_attachments_correspondence ON admin_core.correspondence_attachments(correspondence_id, correspondence_type)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_attachments_type ON admin_core.correspondence_attachments(correspondence_type)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_attachments_uploaded ON admin_core.correspondence_attachments(uploaded_at)
        """)
        
        # ====================================================================
        # TABLE 8: correspondence_comments
        # ====================================================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS admin_core.correspondence_comments (
                id SERIAL PRIMARY KEY,
                correspondence_id INTEGER NOT NULL,
                correspondence_type VARCHAR(50) NOT NULL,  -- incoming/outgoing/internal
                comment_text TEXT NOT NULL,
                comment_type VARCHAR(50) DEFAULT 'comment',  -- comment/marginal_note/instruction/review
                created_by VARCHAR(100),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Indexes for correspondence_comments
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_comments_correspondence ON admin_core.correspondence_comments(correspondence_id, correspondence_type)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_comments_type ON admin_core.correspondence_comments(correspondence_type)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_comments_created ON admin_core.correspondence_comments(created_at)
        """)
        
        # ====================================================================
        # TABLE 9: correspondence_routing
        # ====================================================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS admin_core.correspondence_routing (
                id SERIAL PRIMARY KEY,
                correspondence_id INTEGER NOT NULL,
                correspondence_type VARCHAR(50) NOT NULL,  -- incoming/outgoing/internal
                from_department_id INTEGER REFERENCES admin_core.departments(id),
                to_department_id INTEGER REFERENCES admin_core.departments(id),
                from_employee_id INTEGER,
                to_employee_id INTEGER,
                routing_type VARCHAR(50) NOT NULL,  -- forward/cc/reply/delegate
                routing_notes TEXT,
                routed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                routed_by VARCHAR(100),
                status VARCHAR(50) DEFAULT 'pending',  -- pending/received/reviewed
                reviewed_at TIMESTAMP,
                reviewed_by VARCHAR(100)
            )
        """)
        
        # Indexes for correspondence_routing
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_routing_correspondence ON admin_core.correspondence_routing(correspondence_id, correspondence_type)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_routing_from_dept ON admin_core.correspondence_routing(from_department_id)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_routing_to_dept ON admin_core.correspondence_routing(to_department_id)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_routing_to_emp ON admin_core.correspondence_routing(to_employee_id)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_routing_type ON admin_core.correspondence_routing(routing_type)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_routing_status ON admin_core.correspondence_routing(status)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_routing_routed_at ON admin_core.correspondence_routing(routed_at)
        """)
        
        logger.info("✅ admin_core schema initialized with 9 tables")


# ============================================================================
# REFERENCE NUMBER GENERATION
# ============================================================================

async def generate_reference_number(
    pool: asyncpg.Pool,
    correspondence_type: str,
    department_code: str
) -> str:
    """
    Generate automatic reference number.
    
    Format:
    - Incoming: INC-2024-DEPT-0001
    - Outgoing: OUT-2024-DEPT-0001
    - Internal: MEM-2024-DEPT-0001
    """
    year = datetime.now().year
    prefix = {
        "incoming": "INC",
        "outgoing": "OUT",
        "internal": "MEM"
    }.get(correspondence_type, "COR")
    
    # Get next sequence number for this type/year/department
    async with pool.acquire() as conn:
        if correspondence_type == "incoming":
            count = await conn.fetchval("""
                SELECT COUNT(*) FROM admin_core.incoming_letters
                WHERE reference_number LIKE $1
            """, f"{prefix}-{year}-{department_code}-%")
        elif correspondence_type == "outgoing":
            count = await conn.fetchval("""
                SELECT COUNT(*) FROM admin_core.outgoing_letters
                WHERE reference_number LIKE $1
            """, f"{prefix}-{year}-{department_code}-%")
        else:  # internal
            count = await conn.fetchval("""
                SELECT COUNT(*) FROM admin_core.internal_memos
                WHERE reference_number LIKE $1
            """, f"{prefix}-{year}-{department_code}-%")
    
    sequence = (count or 0) + 1
    return f"{prefix}-{year}-{department_code}-{sequence:04d}"


# ============================================================================
# DEPARTMENT MANAGEMENT
# ============================================================================

async def create_department(
    pool: asyncpg.Pool,
    data: Dict[str, Any],
    created_by: str
) -> int:
    """Create a new department"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO admin_core.departments (
                department_code, department_name, department_name_ar,
                parent_department_id, description, head_employee_id,
                is_active, created_by
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            RETURNING id
        """,
            data['department_code'],
            data['department_name'],
            data.get('department_name_ar'),
            data.get('parent_department_id'),
            data.get('description'),
            data.get('head_employee_id'),
            data.get('is_active', True),
            created_by
        )
        
        department_id = row['id']
        logger.info(f"✅ Created department {data['department_code']} (ID: {department_id})")
        return department_id


async def get_department(pool: asyncpg.Pool, department_id: int) -> Optional[Dict]:
    """Get department by ID"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT * FROM admin_core.departments WHERE id = $1
        """, department_id)
        return dict(row) if row else None


async def list_departments(pool: asyncpg.Pool, filters: Optional[Dict] = None) -> List[Dict]:
    """List departments with optional filters"""
    filters = filters or {}
    query = "SELECT * FROM admin_core.departments WHERE 1=1"
    params = []
    
    if filters.get('is_active') is not None:
        params.append(filters['is_active'])
        query += f" AND is_active = ${len(params)}"
    
    if filters.get('parent_department_id') is not None:
        params.append(filters['parent_department_id'])
        query += f" AND parent_department_id = ${len(params)}"
    
    query += " ORDER BY department_name"
    
    async with pool.acquire() as conn:
        rows = await conn.fetch(query, *params)
        return [dict(row) for row in rows]


# ============================================================================
# SECTION MANAGEMENT
# ============================================================================

async def create_section(
    pool: asyncpg.Pool,
    data: Dict[str, Any],
    created_by: str
) -> int:
    """Create a new section"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO admin_core.sections (
                section_code, section_name, section_name_ar,
                department_id, description, head_employee_id,
                is_active, created_by
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            RETURNING id
        """,
            data['section_code'],
            data['section_name'],
            data.get('section_name_ar'),
            data['department_id'],
            data.get('description'),
            data.get('head_employee_id'),
            data.get('is_active', True),
            created_by
        )
        
        section_id = row['id']
        logger.info(f"✅ Created section {data['section_code']} (ID: {section_id})")
        return section_id


async def list_sections(pool: asyncpg.Pool, filters: Optional[Dict] = None) -> List[Dict]:
    """List sections with optional filters"""
    filters = filters or {}
    query = "SELECT * FROM admin_core.sections WHERE 1=1"
    params = []
    
    if filters.get('department_id'):
        params.append(filters['department_id'])
        query += f" AND department_id = ${len(params)}"
    
    if filters.get('is_active') is not None:
        params.append(filters['is_active'])
        query += f" AND is_active = ${len(params)}"
    
    query += " ORDER BY section_name"
    
    async with pool.acquire() as conn:
        rows = await conn.fetch(query, *params)
        return [dict(row) for row in rows]


# ============================================================================
# INCOMING LETTER MANAGEMENT
# ============================================================================

async def create_incoming_letter(
    pool: asyncpg.Pool,
    data: Dict[str, Any],
    created_by: str
) -> int:
    """Register a new incoming letter"""
    # Generate reference number
    department = await get_department(pool, data['recipient_department_id'])
    ref_number = await generate_reference_number(
        pool, "incoming", department['department_code']
    )
    
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO admin_core.incoming_letters (
                reference_number, external_reference, sender_name, sender_organization,
                subject, content, priority, received_date, received_by,
                recipient_department_id, recipient_section_id, assigned_to,
                status, due_date, notes, created_by
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16)
            RETURNING id
        """,
            ref_number,
            data.get('external_reference'),
            data['sender_name'],
            data.get('sender_organization'),
            data['subject'],
            data.get('content'),
            data.get('priority', 'normal'),
            data.get('received_date', date.today()),
            data.get('received_by'),
            data['recipient_department_id'],
            data.get('recipient_section_id'),
            data.get('assigned_to'),
            data.get('status', 'received'),
            data.get('due_date'),
            data.get('notes'),
            created_by
        )
        
        letter_id = row['id']
        logger.info(f"✅ Created incoming letter {ref_number} (ID: {letter_id})")
        return letter_id


async def get_incoming_letter(pool: asyncpg.Pool, letter_id: int) -> Optional[Dict]:
    """Get incoming letter by ID with joins"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT 
                il.*,
                d.department_name,
                s.section_name
            FROM admin_core.incoming_letters il
            LEFT JOIN admin_core.departments d ON il.recipient_department_id = d.id
            LEFT JOIN admin_core.sections s ON il.recipient_section_id = s.id
            WHERE il.id = $1
        """, letter_id)
        return dict(row) if row else None


async def list_incoming_letters(
    pool: asyncpg.Pool,
    filters: Optional[Dict] = None
) -> List[Dict]:
    """List incoming letters with filters"""
    filters = filters or {}
    query = """
        SELECT 
            il.*,
            d.department_name,
            s.section_name
        FROM admin_core.incoming_letters il
        LEFT JOIN admin_core.departments d ON il.recipient_department_id = d.id
        LEFT JOIN admin_core.sections s ON il.recipient_section_id = s.id
        WHERE 1=1
    """
    params = []
    
    if filters.get('recipient_department_id'):
        params.append(filters['recipient_department_id'])
        query += f" AND il.recipient_department_id = ${len(params)}"
    
    if filters.get('assigned_to'):
        params.append(filters['assigned_to'])
        query += f" AND il.assigned_to = ${len(params)}"
    
    if filters.get('status'):
        params.append(filters['status'])
        query += f" AND il.status = ${len(params)}"
    
    query += " ORDER BY il.received_date DESC, il.created_at DESC"
    
    async with pool.acquire() as conn:
        rows = await conn.fetch(query, *params)
        return [dict(row) for row in rows]


async def update_incoming_letter_status(
    pool: asyncpg.Pool,
    letter_id: int,
    status: str,
    updated_by: str
) -> bool:
    """Update incoming letter status"""
    async with pool.acquire() as conn:
        await conn.execute("""
            UPDATE admin_core.incoming_letters
            SET status = $1, updated_at = CURRENT_TIMESTAMP, updated_by = $2
            WHERE id = $3
        """, status, updated_by, letter_id)
        
        logger.info(f"✅ Updated incoming letter {letter_id} status to {status}")
        return True


# ============================================================================
# OUTGOING LETTER MANAGEMENT
# ============================================================================

async def create_outgoing_letter(
    pool: asyncpg.Pool,
    data: Dict[str, Any],
    created_by: str
) -> int:
    """Create a new outgoing letter (draft)"""
    # Generate reference number
    department = await get_department(pool, data['sender_department_id'])
    ref_number = await generate_reference_number(
        pool, "outgoing", department['department_code']
    )
    
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO admin_core.outgoing_letters (
                reference_number, recipient_name, recipient_organization, recipient_address,
                subject, content, priority, sender_department_id, sender_section_id,
                prepared_by, status, in_reply_to, notes, created_by
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
            RETURNING id
        """,
            ref_number,
            data['recipient_name'],
            data.get('recipient_organization'),
            data.get('recipient_address'),
            data['subject'],
            data['content'],
            data.get('priority', 'normal'),
            data['sender_department_id'],
            data.get('sender_section_id'),
            data.get('prepared_by'),
            data.get('status', 'draft'),
            data.get('in_reply_to'),
            data.get('notes'),
            created_by
        )
        
        letter_id = row['id']
        logger.info(f"✅ Created outgoing letter {ref_number} (ID: {letter_id})")
        return letter_id


async def approve_outgoing_letter(
    pool: asyncpg.Pool,
    letter_id: int,
    approved_by_username: str,
    approved_by_employee_id: Optional[int] = None
) -> bool:
    """Approve outgoing letter (changes status to 'sent')"""
    async with pool.acquire() as conn:
        await conn.execute("""
            UPDATE admin_core.outgoing_letters
            SET status = 'sent', sent_date = CURRENT_DATE,
                approved_by = $1, updated_at = CURRENT_TIMESTAMP, updated_by = $2
            WHERE id = $3
        """, approved_by_employee_id, approved_by_username, letter_id)
        
        logger.info(f"✅ Approved outgoing letter {letter_id}")
        return True


async def list_outgoing_letters(
    pool: asyncpg.Pool,
    filters: Optional[Dict] = None
) -> List[Dict]:
    """List outgoing letters with filters"""
    filters = filters or {}
    query = """
        SELECT 
            ol.*,
            d.department_name,
            s.section_name
        FROM admin_core.outgoing_letters ol
        LEFT JOIN admin_core.departments d ON ol.sender_department_id = d.id
        LEFT JOIN admin_core.sections s ON ol.sender_section_id = s.id
        WHERE 1=1
    """
    params = []
    
    if filters.get('sender_department_id'):
        params.append(filters['sender_department_id'])
        query += f" AND ol.sender_department_id = ${len(params)}"
    
    if filters.get('prepared_by'):
        params.append(filters['prepared_by'])
        query += f" AND ol.prepared_by = ${len(params)}"
    
    if filters.get('status'):
        params.append(filters['status'])
        query += f" AND ol.status = ${len(params)}"
    
    query += " ORDER BY ol.created_at DESC"
    
    async with pool.acquire() as conn:
        rows = await conn.fetch(query, *params)
        return [dict(row) for row in rows]


# ============================================================================
# INTERNAL MEMO MANAGEMENT
# ============================================================================

async def create_internal_memo(
    pool: asyncpg.Pool,
    data: Dict[str, Any],
    created_by: str
) -> int:
    """Create a new internal memo"""
    # Generate reference number
    department = await get_department(pool, data['sender_department_id'])
    ref_number = await generate_reference_number(
        pool, "internal", department['department_code']
    )
    
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO admin_core.internal_memos (
                reference_number, subject, content, priority,
                sender_employee_id, sender_department_id, sender_section_id,
                recipient_employee_id, recipient_department_id, recipient_section_id,
                status, due_date, notes, created_by
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
            RETURNING id
        """,
            ref_number,
            data['subject'],
            data['content'],
            data.get('priority', 'normal'),
            data['sender_employee_id'],
            data['sender_department_id'],
            data.get('sender_section_id'),
            data.get('recipient_employee_id'),
            data.get('recipient_department_id'),
            data.get('recipient_section_id'),
            data.get('status', 'draft'),
            data.get('due_date'),
            data.get('notes'),
            created_by
        )
        
        memo_id = row['id']
        logger.info(f"✅ Created internal memo {ref_number} (ID: {memo_id})")
        return memo_id


async def send_internal_memo(pool: asyncpg.Pool, memo_id: int, sent_by: str) -> bool:
    """Send internal memo (changes status from draft to sent)"""
    async with pool.acquire() as conn:
        await conn.execute("""
            UPDATE admin_core.internal_memos
            SET status = 'sent', sent_date = CURRENT_DATE,
                updated_at = CURRENT_TIMESTAMP, updated_by = $1
            WHERE id = $2
        """, sent_by, memo_id)
        
        logger.info(f"✅ Sent internal memo {memo_id}")
        return True


async def list_internal_memos(
    pool: asyncpg.Pool,
    filters: Optional[Dict] = None
) -> List[Dict]:
    """List internal memos with filters"""
    filters = filters or {}
    query = """
        SELECT 
            im.*,
            sd.department_name as sender_dept_name,
            rd.department_name as recipient_dept_name
        FROM admin_core.internal_memos im
        LEFT JOIN admin_core.departments sd ON im.sender_department_id = sd.id
        LEFT JOIN admin_core.departments rd ON im.recipient_department_id = rd.id
        WHERE 1=1
    """
    params = []
    
    if filters.get('sender_employee_id'):
        params.append(filters['sender_employee_id'])
        query += f" AND im.sender_employee_id = ${len(params)}"
    
    if filters.get('recipient_employee_id'):
        params.append(filters['recipient_employee_id'])
        query += f" AND im.recipient_employee_id = ${len(params)}"
    
    if filters.get('sender_department_id'):
        params.append(filters['sender_department_id'])
        query += f" AND im.sender_department_id = ${len(params)}"
    
    if filters.get('recipient_department_id'):
        params.append(filters['recipient_department_id'])
        query += f" AND im.recipient_department_id = ${len(params)}"
    
    if filters.get('status'):
        params.append(filters['status'])
        query += f" AND im.status = ${len(params)}"
    
    query += " ORDER BY im.created_at DESC"
    
    async with pool.acquire() as conn:
        rows = await conn.fetch(query, *params)
        return [dict(row) for row in rows]


# ============================================================================
# ROUTING MANAGEMENT
# ============================================================================

async def forward_correspondence(
    pool: asyncpg.Pool,
    correspondence_id: int,
    correspondence_type: str,
    to_department_id: int,
    to_employee_id: Optional[int],
    routing_notes: Optional[str],
    routed_by: str
) -> int:
    """Forward correspondence to another department/employee"""
    async with pool.acquire() as conn:
        # Get current department from correspondence
        if correspondence_type == "incoming":
            from_dept = await conn.fetchval("""
                SELECT recipient_department_id FROM admin_core.incoming_letters WHERE id = $1
            """, correspondence_id)
        elif correspondence_type == "outgoing":
            from_dept = await conn.fetchval("""
                SELECT sender_department_id FROM admin_core.outgoing_letters WHERE id = $1
            """, correspondence_id)
        else:  # internal
            from_dept = await conn.fetchval("""
                SELECT sender_department_id FROM admin_core.internal_memos WHERE id = $1
            """, correspondence_id)
        
        # Create routing record
        row = await conn.fetchrow("""
            INSERT INTO admin_core.correspondence_routing (
                correspondence_id, correspondence_type,
                from_department_id, to_department_id,
                to_employee_id, routing_type, routing_notes, routed_by
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            RETURNING id
        """,
            correspondence_id,
            correspondence_type,
            from_dept,
            to_department_id,
            to_employee_id,
            'forward',
            routing_notes,
            routed_by
        )
        
        # Update correspondence status
        if correspondence_type == "incoming":
            await conn.execute("""
                UPDATE admin_core.incoming_letters
                SET status = 'forwarded', updated_at = CURRENT_TIMESTAMP
                WHERE id = $1
            """, correspondence_id)
        
        routing_id = row['id']
        logger.info(f"✅ Forwarded {correspondence_type} correspondence {correspondence_id} to department {to_department_id}")
        return routing_id


async def list_routing_history(
    pool: asyncpg.Pool,
    correspondence_id: int,
    correspondence_type: str
) -> List[Dict]:
    """Get routing history for correspondence"""
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT 
                r.*,
                fd.department_name as from_dept_name,
                td.department_name as to_dept_name
            FROM admin_core.correspondence_routing r
            LEFT JOIN admin_core.departments fd ON r.from_department_id = fd.id
            LEFT JOIN admin_core.departments td ON r.to_department_id = td.id
            WHERE r.correspondence_id = $1 AND r.correspondence_type = $2
            ORDER BY r.routed_at ASC
        """, correspondence_id, correspondence_type)
        return [dict(row) for row in rows]


# ============================================================================
# ATTACHMENT MANAGEMENT
# ============================================================================

async def add_attachment(
    pool: asyncpg.Pool,
    correspondence_id: int,
    correspondence_type: str,
    file_name: str,
    file_path: str,
    file_size: int,
    file_type: str,
    uploaded_by: str
) -> int:
    """Add attachment to correspondence"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO admin_core.correspondence_attachments (
                correspondence_id, correspondence_type, file_name, file_path,
                file_size, file_type, uploaded_by
            ) VALUES ($1, $2, $3, $4, $5, $6, $7)
            RETURNING id
        """,
            correspondence_id, correspondence_type, file_name, file_path,
            file_size, file_type, uploaded_by
        )
        
        attachment_id = row['id']
        logger.info(f"✅ Added attachment {file_name} to {correspondence_type} {correspondence_id}")
        return attachment_id


async def list_attachments(
    pool: asyncpg.Pool,
    correspondence_id: int,
    correspondence_type: str
) -> List[Dict]:
    """List attachments for correspondence"""
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT * FROM admin_core.correspondence_attachments
            WHERE correspondence_id = $1 AND correspondence_type = $2
            ORDER BY uploaded_at ASC
        """, correspondence_id, correspondence_type)
        return [dict(row) for row in rows]


# ============================================================================
# COMMENT MANAGEMENT
# ============================================================================

async def add_comment(
    pool: asyncpg.Pool,
    correspondence_id: int,
    correspondence_type: str,
    comment_text: str,
    comment_type: str,
    created_by: str
) -> int:
    """Add comment or marginal note to correspondence"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO admin_core.correspondence_comments (
                correspondence_id, correspondence_type, comment_text,
                comment_type, created_by
            ) VALUES ($1, $2, $3, $4, $5)
            RETURNING id
        """,
            correspondence_id, correspondence_type, comment_text,
            comment_type, created_by
        )
        
        comment_id = row['id']
        logger.info(f"✅ Added {comment_type} to {correspondence_type} {correspondence_id}")
        return comment_id


async def list_comments(
    pool: asyncpg.Pool,
    correspondence_id: int,
    correspondence_type: str
) -> List[Dict]:
    """List comments for correspondence"""
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT * FROM admin_core.correspondence_comments
            WHERE correspondence_id = $1 AND correspondence_type = $2
            ORDER BY created_at ASC
        """, correspondence_id, correspondence_type)
        return [dict(row) for row in rows]
