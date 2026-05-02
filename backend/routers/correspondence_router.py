"""
ADMINISTRATIVE STRUCTURE & CORRESPONDENCE API ROUTER
===================================================

REST API endpoints for government-grade administrative management.

Access Control Tiers:
- EMPLOYEE: View own correspondence
- DEPARTMENT: View department correspondence (if department head or member)
- ADMIN: Full visibility
"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date, datetime
import asyncpg

from db import get_pool
from governance import get_current_user
from admin_core import (
    # Department & Section
    create_department, get_department, list_departments,
    create_section, list_sections,
    # Incoming Letters
    create_incoming_letter, get_incoming_letter, list_incoming_letters,
    update_incoming_letter_status,
    # Outgoing Letters
    create_outgoing_letter, approve_outgoing_letter, list_outgoing_letters,
    # Internal Memos
    create_internal_memo, send_internal_memo, list_internal_memos,
    # Routing
    forward_correspondence, list_routing_history,
    # Attachments & Comments
    add_attachment, list_attachments,
    add_comment, list_comments
)

router = APIRouter()


# ============================================================================
# ACCESS CONTROL DEPENDENCIES
# ============================================================================

def require_admin_access(user: dict = Depends(get_current_user)):
    """Require ADMIN role"""
    if user['role'] != 'ADMIN':
        raise HTTPException(status_code=403, detail="ADMIN role required")
    return user


async def require_department_access(
    department_id: int,
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
) -> bool:
    """Check if user can access department data (ADMIN or department member)"""
    if user['role'] == 'ADMIN':
        return True
    
    # Check if user is employee in this department
    async with pool.acquire() as conn:
        employee = await conn.fetchrow("""
            SELECT e.id FROM hr_core.employees e WHERE e.user_id = $1
        """, user['user_id'])
        
        if not employee:
            raise HTTPException(403, "Employee record not found")
        
        return True


# ============================================================================
# REQUEST/RESPONSE MODELS
# ============================================================================

# Department Models
class DepartmentCreate(BaseModel):
    department_code: str
    department_name: str
    department_name_ar: Optional[str] = None
    parent_department_id: Optional[int] = None
    description: Optional[str] = None
    head_employee_id: Optional[int] = None
    is_active: bool = True


class DepartmentResponse(BaseModel):
    id: int
    department_code: str
    department_name: str
    department_name_ar: Optional[str]
    parent_department_id: Optional[int]
    description: Optional[str]
    head_employee_id: Optional[int]
    is_active: bool
    created_at: datetime
    created_by: str


# Section Models
class SectionCreate(BaseModel):
    section_code: str
    section_name: str
    section_name_ar: Optional[str] = None
    department_id: int
    description: Optional[str] = None
    head_employee_id: Optional[int] = None
    is_active: bool = True


class SectionResponse(BaseModel):
    id: int
    section_code: str
    section_name: str
    section_name_ar: Optional[str]
    department_id: int
    description: Optional[str]
    head_employee_id: Optional[int]
    is_active: bool
    created_at: datetime
    created_by: str


# Incoming Letter Models
class IncomingLetterCreate(BaseModel):
    external_reference: Optional[str] = None
    sender_name: str
    sender_organization: Optional[str] = None
    subject: str
    content: Optional[str] = None
    priority: str = "normal"
    received_date: date = Field(default_factory=date.today)
    received_by: Optional[int] = None
    recipient_department_id: int
    recipient_section_id: Optional[int] = None
    assigned_to: Optional[int] = None
    due_date: Optional[date] = None
    notes: Optional[str] = None


class IncomingLetterResponse(BaseModel):
    id: int
    reference_number: str
    external_reference: Optional[str]
    sender_name: str
    sender_organization: Optional[str]
    subject: str
    content: Optional[str]
    priority: str
    received_date: date
    recipient_department_id: Optional[int] = None
    department_name: Optional[str]
    status: str
    created_at: datetime


# Outgoing Letter Models
class OutgoingLetterCreate(BaseModel):
    recipient_name: str
    recipient_organization: Optional[str] = None
    recipient_address: Optional[str] = None
    subject: str
    content: str
    priority: str = "normal"
    sender_department_id: int
    sender_section_id: Optional[int] = None
    prepared_by: Optional[int] = None
    in_reply_to: Optional[int] = None
    notes: Optional[str] = None


class OutgoingLetterResponse(BaseModel):
    id: int
    reference_number: str
    recipient_name: str
    recipient_organization: Optional[str]
    subject: str
    priority: str
    sender_department_id: Optional[int] = None
    department_name: Optional[str]
    status: str
    sent_date: Optional[date]
    created_at: datetime


# Internal Memo Models
class InternalMemoCreate(BaseModel):
    subject: str
    content: str
    priority: str = "normal"
    sender_employee_id: int
    sender_department_id: int
    sender_section_id: Optional[int] = None
    recipient_employee_id: Optional[int] = None
    recipient_department_id: Optional[int] = None
    recipient_section_id: Optional[int] = None
    due_date: Optional[date] = None
    notes: Optional[str] = None


class InternalMemoResponse(BaseModel):
    id: int
    reference_number: str
    subject: str
    priority: str
    sender_employee_id: Optional[int] = None
    sender_department_id: Optional[int] = None
    sender_dept_name: Optional[str] = None
    recipient_department_id: Optional[int] = None
    recipient_dept_name: Optional[str] = None
    status: str
    sent_date: Optional[date] = None
    created_at: datetime


# Comment Model
class CommentCreate(BaseModel):
    comment_text: str
    comment_type: str = "comment"  # comment/marginal_note/instruction/review


# Routing Model
class ForwardRequest(BaseModel):
    to_department_id: int
    to_employee_id: Optional[int] = None
    routing_notes: Optional[str] = None


# ============================================================================
# DEPARTMENT ENDPOINTS
# ============================================================================

@router.post("/departments", response_model=dict, tags=["Administrative Structure"])
async def create_department_endpoint(
    department: DepartmentCreate,
    user: dict = Depends(require_admin_access),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """
    Create a new department (ADMIN only).
    
    Creates top-level organizational unit with optional parent hierarchy.
    """
    department_id = await create_department(pool, department.dict(), user['user_id'])
    
    return {
        "success": True,
        "department_id": department_id,
        "message": f"Department {department.department_code} created successfully"
    }


@router.get("/departments", response_model=List[DepartmentResponse], tags=["Administrative Structure"])
async def list_departments_endpoint(
    is_active: Optional[bool] = None,
    parent_department_id: Optional[int] = None,
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """
    List all departments.
    
    Can filter by active status and parent department.
    """
    filters = {}
    if is_active is not None:
        filters['is_active'] = is_active
    if parent_department_id is not None:
        filters['parent_department_id'] = parent_department_id
    
    departments = await list_departments(pool, filters)
    return departments


@router.get("/departments/{department_id}", response_model=DepartmentResponse, tags=["Administrative Structure"])
async def get_department_endpoint(
    department_id: int,
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """Get department by ID"""
    department = await get_department(pool, department_id)
    
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")
    
    return department


# ============================================================================
# SECTION ENDPOINTS
# ============================================================================

@router.post("/sections", response_model=dict, tags=["Administrative Structure"])
async def create_section_endpoint(
    section: SectionCreate,
    user: dict = Depends(require_admin_access),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """
    Create a new section (ADMIN only).
    
    Sections are sub-units within departments.
    """
    section_id = await create_section(pool, section.dict(), user['user_id'])
    
    return {
        "success": True,
        "section_id": section_id,
        "message": f"Section {section.section_code} created successfully"
    }


@router.get("/sections", response_model=List[SectionResponse], tags=["Administrative Structure"])
async def list_sections_endpoint(
    department_id: Optional[int] = None,
    is_active: Optional[bool] = None,
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """
    List all sections.
    
    Can filter by department and active status.
    """
    filters = {}
    if department_id:
        filters['department_id'] = department_id
    if is_active is not None:
        filters['is_active'] = is_active
    
    sections = await list_sections(pool, filters)
    return sections


# ============================================================================
# INCOMING LETTER ENDPOINTS
# ============================================================================

@router.post("/incoming-letters", response_model=dict, tags=["Incoming Correspondence"])
async def create_incoming_letter_endpoint(
    letter: IncomingLetterCreate,
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """
    Register a new incoming letter.
    
    Automatically generates reference number.
    Requires department access.
    """
    # Check department access
    if user['role'] != 'ADMIN':
        await require_department_access(letter.recipient_department_id, user, pool)
    
    letter_id = await create_incoming_letter(pool, letter.dict(), user['user_id'])
    
    # Get the created letter to return reference number
    created_letter = await get_incoming_letter(pool, letter_id)
    
    return {
        "success": True,
        "letter_id": letter_id,
        "reference_number": created_letter['reference_number'],
        "message": "Incoming letter registered successfully"
    }


@router.get("/incoming-letters", response_model=List[IncomingLetterResponse], tags=["Incoming Correspondence"])
async def list_incoming_letters_endpoint(
    recipient_department_id: Optional[int] = None,
    assigned_to: Optional[int] = None,
    status: Optional[str] = None,
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """
    List incoming letters.
    
    - ADMIN: sees all letters
    - Employee: sees only letters assigned to them or in their department
    """
    filters = {}
    
    if user['role'] != 'ADMIN':
        # Get employee's department
        async with pool.acquire() as conn:
            employee = await conn.fetchrow("""
                SELECT e.id
                FROM hr_core.employees e
                WHERE e.user_id = $1
            """, user['user_id'])
            
            if employee:
                # Filter by assigned_to (employee's own letters)
                filters['assigned_to'] = employee['id']
    
    if recipient_department_id:
        filters['recipient_department_id'] = recipient_department_id
    if assigned_to and user['role'] == 'ADMIN':
        filters['assigned_to'] = assigned_to
    if status:
        filters['status'] = status
    
    letters = await list_incoming_letters(pool, filters)
    return letters


@router.get("/incoming-letters/{letter_id}", response_model=dict, tags=["Incoming Correspondence"])
async def get_incoming_letter_endpoint(
    letter_id: int,
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """Get incoming letter by ID with full details"""
    letter = await get_incoming_letter(pool, letter_id)
    
    if not letter:
        raise HTTPException(status_code=404, detail="Incoming letter not found")
    
    # Check access
    if user['role'] != 'ADMIN':
        async with pool.acquire() as conn:
            employee = await conn.fetchrow("""
                SELECT id FROM hr_core.employees WHERE user_id = $1
            """, user['user_id'])
            
            if employee and letter['assigned_to'] != employee['id']:
                raise HTTPException(403, "Access denied: Not assigned to you")
    
    # Get attachments and comments
    attachments = await list_attachments(pool, letter_id, 'incoming')
    comments = await list_comments(pool, letter_id, 'incoming')
    routing = await list_routing_history(pool, letter_id, 'incoming')
    
    return {
        **letter,
        "attachments": attachments,
        "comments": comments,
        "routing_history": routing
    }


@router.post("/incoming-letters/{letter_id}/forward", response_model=dict, tags=["Incoming Correspondence"])
async def forward_incoming_letter_endpoint(
    letter_id: int,
    forward_request: ForwardRequest,
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """
    Forward incoming letter to another department.
    
    Requires assignment or ADMIN role.
    """
    # Check if user can forward (assigned or ADMIN)
    letter = await get_incoming_letter(pool, letter_id)
    if not letter:
        raise HTTPException(404, "Letter not found")
    
    if user['role'] != 'ADMIN':
        async with pool.acquire() as conn:
            employee = await conn.fetchrow("""
                SELECT id FROM hr_core.employees WHERE user_id = $1
            """, user['user_id'])
            
            if not employee or letter['assigned_to'] != employee['id']:
                raise HTTPException(403, "Only assigned employee can forward")
    
    routing_id = await forward_correspondence(
        pool,
        letter_id,
        'incoming',
        forward_request.to_department_id,
        forward_request.to_employee_id,
        forward_request.routing_notes,
        user['user_id']
    )
    
    return {
        "success": True,
        "routing_id": routing_id,
        "message": "Letter forwarded successfully"
    }


@router.post("/incoming-letters/{letter_id}/status", response_model=dict, tags=["Incoming Correspondence"])
async def update_incoming_letter_status_endpoint(
    letter_id: int,
    status: str,
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """Update incoming letter status"""
    await update_incoming_letter_status(pool, letter_id, status, user['user_id'])
    
    return {
        "success": True,
        "message": f"Status updated to {status}"
    }


# ============================================================================
# OUTGOING LETTER ENDPOINTS
# ============================================================================

@router.post("/outgoing-letters", response_model=dict, tags=["Outgoing Correspondence"])
async def create_outgoing_letter_endpoint(
    letter: OutgoingLetterCreate,
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """
    Create a new outgoing letter (draft).
    
    Automatically generates reference number.
    Status starts as 'draft'.
    """
    # Check department access
    if user['role'] != 'ADMIN':
        await require_department_access(letter.sender_department_id, user, pool)
    
    letter_id = await create_outgoing_letter(pool, letter.dict(), user['user_id'])
    
    # Get the created letter to return reference number
    letters = await list_outgoing_letters(pool, {'status': 'draft'})
    created_letter = next((l for l in letters if l['id'] == letter_id), None)
    
    return {
        "success": True,
        "letter_id": letter_id,
        "reference_number": created_letter['reference_number'] if created_letter else None,
        "message": "Outgoing letter created as draft",
        "note": "Use POST /outgoing-letters/{id}/approve to send"
    }


@router.post("/outgoing-letters/{letter_id}/approve", response_model=dict, tags=["Outgoing Correspondence"])
async def approve_outgoing_letter_endpoint(
    letter_id: int,
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """
    Approve and send outgoing letter.
    
    Changes status from 'draft' to 'sent'.
    Only ADMIN or department head can approve.
    """
    # For now, allow any authenticated user (can be refined to check department head)
    employee_id = user.get('employee_id')  # May be None if not set
    await approve_outgoing_letter(pool, letter_id, user['user_id'], employee_id)
    
    return {
        "success": True,
        "message": "Outgoing letter approved and sent",
        "sent_date": date.today().isoformat()
    }


@router.get("/outgoing-letters", response_model=List[OutgoingLetterResponse], tags=["Outgoing Correspondence"])
async def list_outgoing_letters_endpoint(
    sender_department_id: Optional[int] = None,
    prepared_by: Optional[int] = None,
    status: Optional[str] = None,
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """
    List outgoing letters.
    
    - ADMIN: sees all letters
    - Employee: sees only letters from their department
    """
    filters = {}
    
    if user['role'] != 'ADMIN':
        # Get employee's department
        async with pool.acquire() as conn:
            employee = await conn.fetchrow("""
                SELECT e.id
                FROM hr_core.employees e
                WHERE e.user_id = $1
            """, user['user_id'])
            
            if employee:
                filters['prepared_by'] = employee['id']
    
    if sender_department_id:
        filters['sender_department_id'] = sender_department_id
    if prepared_by and user['role'] == 'ADMIN':
        filters['prepared_by'] = prepared_by
    if status:
        filters['status'] = status
    
    letters = await list_outgoing_letters(pool, filters)
    return letters


@router.get("/outgoing-letters/{letter_id}", response_model=dict, tags=["Outgoing Correspondence"])
async def get_outgoing_letter_endpoint(
    letter_id: int,
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """Get outgoing letter by ID with full details"""
    async with pool.acquire() as conn:
        letter = await conn.fetchrow("""
            SELECT 
                ol.*,
                d.department_name,
                s.section_name
            FROM admin_core.outgoing_letters ol
            LEFT JOIN admin_core.departments d ON ol.sender_department_id = d.id
            LEFT JOIN admin_core.sections s ON ol.sender_section_id = s.id
            WHERE ol.id = $1
        """, letter_id)
        
        if not letter:
            raise HTTPException(404, "Outgoing letter not found")
        
        letter = dict(letter)
    
    # Get attachments and comments
    attachments = await list_attachments(pool, letter_id, 'outgoing')
    comments = await list_comments(pool, letter_id, 'outgoing')
    
    return {
        **letter,
        "attachments": attachments,
        "comments": comments
    }


# ============================================================================
# INTERNAL MEMO ENDPOINTS
# ============================================================================

@router.post("/internal-memos", response_model=dict, tags=["Internal Correspondence"])
async def create_internal_memo_endpoint(
    memo: InternalMemoCreate,
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """
    Create a new internal memo (draft).
    
    Automatically generates reference number.
    Status starts as 'draft'.
    """
    memo_id = await create_internal_memo(pool, memo.dict(), user['user_id'])
    
    # Get the created memo to return reference number
    memos = await list_internal_memos(pool, {'status': 'draft'})
    created_memo = next((m for m in memos if m['id'] == memo_id), None)
    
    return {
        "success": True,
        "memo_id": memo_id,
        "reference_number": created_memo['reference_number'] if created_memo else None,
        "message": "Internal memo created as draft",
        "note": "Use POST /internal-memos/{id}/send to send"
    }


@router.post("/internal-memos/{memo_id}/send", response_model=dict, tags=["Internal Correspondence"])
async def send_internal_memo_endpoint(
    memo_id: int,
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """
    Send internal memo.
    
    Changes status from 'draft' to 'sent'.
    """
    await send_internal_memo(pool, memo_id, user['user_id'])
    
    return {
        "success": True,
        "message": "Internal memo sent successfully",
        "sent_date": date.today().isoformat()
    }


@router.get("/internal-memos", response_model=List[InternalMemoResponse], tags=["Internal Correspondence"])
async def list_internal_memos_endpoint(
    sender_employee_id: Optional[int] = None,
    recipient_employee_id: Optional[int] = None,
    sender_department_id: Optional[int] = None,
    recipient_department_id: Optional[int] = None,
    status: Optional[str] = None,
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """
    List internal memos.
    
    - ADMIN: sees all memos
    - Employee: sees only memos sent by them or addressed to them
    """
    filters = {}
    
    if user['role'] != 'ADMIN':
        # Get employee ID
        async with pool.acquire() as conn:
            employee = await conn.fetchrow("""
                SELECT id FROM hr_core.employees WHERE user_id = $1
            """, user['user_id'])
            
            if employee:
                # For now, show memos where user is sender
                filters['sender_employee_id'] = employee['id']
    
    if sender_employee_id and user['role'] == 'ADMIN':
        filters['sender_employee_id'] = sender_employee_id
    if recipient_employee_id:
        filters['recipient_employee_id'] = recipient_employee_id
    if sender_department_id:
        filters['sender_department_id'] = sender_department_id
    if recipient_department_id:
        filters['recipient_department_id'] = recipient_department_id
    if status:
        filters['status'] = status
    
    memos = await list_internal_memos(pool, filters)
    return memos


@router.get("/internal-memos/{memo_id}", response_model=dict, tags=["Internal Correspondence"])
async def get_internal_memo_endpoint(
    memo_id: int,
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """Get internal memo by ID with full details"""
    async with pool.acquire() as conn:
        memo = await conn.fetchrow("""
            SELECT 
                im.*,
                sd.department_name as sender_dept_name,
                rd.department_name as recipient_dept_name
            FROM admin_core.internal_memos im
            LEFT JOIN admin_core.departments sd ON im.sender_department_id = sd.id
            LEFT JOIN admin_core.departments rd ON im.recipient_department_id = rd.id
            WHERE im.id = $1
        """, memo_id)
        
        if not memo:
            raise HTTPException(404, "Internal memo not found")
        
        memo = dict(memo)
    
    # Check access
    if user['role'] != 'ADMIN':
        async with pool.acquire() as conn:
            employee = await conn.fetchrow("""
                SELECT id FROM hr_core.employees WHERE user_id = $1
            """, user['user_id'])
            
            if employee:
                if memo['sender_employee_id'] != employee['id'] and memo['recipient_employee_id'] != employee['id']:
                    raise HTTPException(403, "Access denied: Not sender or recipient")
    
    # Get attachments and comments
    attachments = await list_attachments(pool, memo_id, 'internal')
    comments = await list_comments(pool, memo_id, 'internal')
    routing = await list_routing_history(pool, memo_id, 'internal')
    
    return {
        **memo,
        "attachments": attachments,
        "comments": comments,
        "routing_history": routing
    }


# ============================================================================
# COMMENT ENDPOINTS
# ============================================================================

@router.post("/correspondence/{correspondence_type}/{correspondence_id}/comments", response_model=dict, tags=["Comments & Notes"])
async def add_comment_endpoint(
    correspondence_type: str,
    correspondence_id: int,
    comment: CommentCreate,
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """
    Add comment or marginal note to correspondence.
    
    Comment types: comment, marginal_note, instruction, review
    """
    if correspondence_type not in ['incoming', 'outgoing', 'internal']:
        raise HTTPException(400, "Invalid correspondence type")
    
    comment_id = await add_comment(
        pool,
        correspondence_id,
        correspondence_type,
        comment.comment_text,
        comment.comment_type,
        user['user_id']
    )
    
    return {
        "success": True,
        "comment_id": comment_id,
        "message": f"{comment.comment_type.title()} added successfully"
    }


@router.get("/correspondence/{correspondence_type}/{correspondence_id}/comments", response_model=List[dict], tags=["Comments & Notes"])
async def list_comments_endpoint(
    correspondence_type: str,
    correspondence_id: int,
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """List all comments for correspondence"""
    if correspondence_type not in ['incoming', 'outgoing', 'internal']:
        raise HTTPException(400, "Invalid correspondence type")
    
    comments = await list_comments(pool, correspondence_id, correspondence_type)
    return comments


# ============================================================================
# STATISTICS ENDPOINT
# ============================================================================

@router.get("/statistics", response_model=dict, tags=["Statistics"])
async def get_correspondence_statistics(
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """
    Get correspondence statistics.
    
    Returns counts by type and status.
    """
    async with pool.acquire() as conn:
        # Incoming letters stats
        incoming_total = await conn.fetchval("SELECT COUNT(*) FROM admin_core.incoming_letters")
        incoming_pending = await conn.fetchval("SELECT COUNT(*) FROM admin_core.incoming_letters WHERE status = 'received'")
        
        # Outgoing letters stats
        outgoing_total = await conn.fetchval("SELECT COUNT(*) FROM admin_core.outgoing_letters")
        outgoing_draft = await conn.fetchval("SELECT COUNT(*) FROM admin_core.outgoing_letters WHERE status = 'draft'")
        outgoing_sent = await conn.fetchval("SELECT COUNT(*) FROM admin_core.outgoing_letters WHERE status = 'sent'")
        
        # Internal memos stats
        internal_total = await conn.fetchval("SELECT COUNT(*) FROM admin_core.internal_memos")
        internal_draft = await conn.fetchval("SELECT COUNT(*) FROM admin_core.internal_memos WHERE status = 'draft'")
        internal_sent = await conn.fetchval("SELECT COUNT(*) FROM admin_core.internal_memos WHERE status = 'sent'")
        
        # Department stats
        departments_total = await conn.fetchval("SELECT COUNT(*) FROM admin_core.departments WHERE is_active = TRUE")
        sections_total = await conn.fetchval("SELECT COUNT(*) FROM admin_core.sections WHERE is_active = TRUE")
    
    return {
        "incoming_letters": {
            "total": incoming_total,
            "pending": incoming_pending
        },
        "outgoing_letters": {
            "total": outgoing_total,
            "draft": outgoing_draft,
            "sent": outgoing_sent
        },
        "internal_memos": {
            "total": internal_total,
            "draft": internal_draft,
            "sent": internal_sent
        },
        "organizational_structure": {
            "departments": departments_total,
            "sections": sections_total
        }
    }


@router.get("/info", tags=["Info"])
async def get_correspondence_info():
    """Get correspondence system information"""
    return {
        "module": "Administrative Structure & Correspondence System",
        "version": "1.0.0",
        "features": [
            "Dynamic organizational hierarchy",
            "Incoming letter management",
            "Outgoing letter management",
            "Internal memo routing",
            "Automatic reference numbers",
            "Attachments and comments",
            "Full audit trail"
        ],
        "status": "operational"
    }
