"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🏢 ERP ROUTER - GOVERNANCE-PROTECTED ENDPOINTS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Minimal API endpoints for ERP operations with full governance integration.

Endpoints:
- POST /api/erp/journal-entries/create
- POST /api/erp/journal-entries/{id}/approve
- POST /api/erp/journal-entries/{id}/post
- POST /api/erp/projects/create
- POST /api/erp/projects/{id}/close
- POST /api/erp/assignments/create
- POST /api/erp/assignments/{id}/approve
- POST /api/erp/gis-assets/create
- POST /api/erp/gis-assets/{id}/validate

Status: ✅ DRY-RUN READY (February 25, 2026)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

from fastapi import APIRouter, Depends, HTTPException, Body
from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field
from datetime import datetime

from governance_integration import (
    GovernanceEngine,
    UserContext,
    GovernanceResponse,
    ValidationResponse,
    EntityStateResponse,
    get_governance_engine,
    check_governance,
    GovernanceViolationException,
    get_mock_db
)

# Create router
router = APIRouter(prefix="/api/erp", tags=["ERP Governance"])

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# REQUEST MODELS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class JournalEntryLine(BaseModel):
    account_code: str
    debit_credit: str  # 'D' or 'C'
    amount: float

class CreateJournalEntryRequest(BaseModel):
    user: UserContext
    project_id: int
    entry_date: str
    description: str
    lines: List[JournalEntryLine]

class CreateProjectRequest(BaseModel):
    user: UserContext
    project_name: str
    budget: float
    location_latitude: float
    location_longitude: float

class CreateAssignmentRequest(BaseModel):
    user: UserContext
    project_id: int
    employee_id: int
    role: str
    allocation_percentage: int

class CreateGISAssetRequest(BaseModel):
    user: UserContext
    project_id: int
    asset_type: str
    latitude: float
    longitude: float
    description: str

class ActionRequest(BaseModel):
    user: UserContext

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# JOURNAL ENTRY ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/journal-entries/create")
async def create_journal_entry(
    request: CreateJournalEntryRequest,
    engine: GovernanceEngine = Depends(get_governance_engine),
    db = Depends(get_mock_db)
):
    """
    Create a new journal entry.
    
    Governance checks:
    - User has ACCOUNTANT or FINANCE_MANAGER role (Rule 11)
    - Project is ACTIVE (Rule 8)
    - Entry is balanced (Rule 3)
    """
    
    # Step 1: Check governance
    gov_response = check_governance(
        user=request.user,
        entity_type='JOURNAL_ENTRY',
        entity_id=None,  # New entity
        action='CREATE',
        context={
            'project_id': request.project_id,
            'entry_date': request.entry_date,
            'description': request.description
        },
        engine=engine
    )
    
    if not gov_response.allowed:
        raise GovernanceViolationException(
            reason=gov_response.reason,
            rule_ids=gov_response.rule_ids
        )
    
    # Step 2: Validate entry
    validation = engine.validate_journal_entry(
        entry_data={'project_id': request.project_id},
        lines_data=[
            {
                'account_code': line.account_code,
                'debit_credit': line.debit_credit,
                'amount': line.amount
            }
            for line in request.lines
        ]
    )
    
    if not validation.valid:
        raise HTTPException(
            status_code=422,
            detail={
                "error": "VALIDATION_FAILED",
                "message": validation.message,
                "rules_violated": validation.rules_violated
            }
        )
    
    # Step 3: Create entry (mock)
    entry_id = 103  # Mock ID
    db.journal_entries[entry_id] = {
        'entry_id': entry_id,
        'project_id': request.project_id,
        'entry_date': request.entry_date,
        'description': request.description,
        'created_by': request.user.id,
        'approved_by': None,
        'posted_at': None
    }
    
    # Step 4: Return success
    return {
        "success": True,
        "message": "Journal entry created successfully",
        "entry_id": entry_id,
        "state": "PENDING",
        "governance": {
            "allowed": True,
            "reason": gov_response.reason,
            "rule_ids": gov_response.rule_ids
        },
        "next_steps": [
            "Entry can be reviewed by Finance Manager",
            "Cannot be posted until approved",
            "Cannot be modified after approval (Rule 7)"
        ]
    }

@router.post("/journal-entries/{entry_id}/approve")
async def approve_journal_entry(
    entry_id: int,
    request: ActionRequest,
    engine: GovernanceEngine = Depends(get_governance_engine),
    db = Depends(get_mock_db)
):
    """
    Approve a journal entry.
    
    Governance checks:
    - User has FINANCE_MANAGER role (Rule 11)
    - User did not create the entry (Rule 2)
    - Entry is in PENDING state (Rule 10)
    - Project is ACTIVE (Rule 8)
    """
    
    # Step 1: Check governance
    gov_response = check_governance(
        user=request.user,
        entity_type='JOURNAL_ENTRY',
        entity_id=entry_id,
        action='APPROVE',
        context={},
        engine=engine
    )
    
    if not gov_response.allowed:
        raise GovernanceViolationException(
            reason=gov_response.reason,
            rule_ids=gov_response.rule_ids,
            entity_state=gov_response.entity_state
        )
    
    # Step 2: Perform approval (mock)
    entry = db.journal_entries.get(entry_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Journal entry not found")
    
    entry['approved_by'] = request.user.id
    entry['approved_at'] = datetime.now()
    
    # Step 3: Get new state
    new_state = engine.get_journal_entry_state(entry_id).value
    
    # Step 4: Return success
    return {
        "success": True,
        "message": f"Journal entry #{entry_id} approved",
        "entry_id": entry_id,
        "state_transition": f"{gov_response.entity_state} → {new_state}",
        "approved_by": {
            "id": request.user.id,
            "name": request.user.full_name
        },
        "governance": {
            "allowed": True,
            "reason": gov_response.reason,
            "rule_ids": gov_response.rule_ids,
            "rules_verified": [
                "✅ Rule 2 (Segregation): Creator ≠ Approver",
                "✅ Rule 10 (State-Based): Entry was in PENDING state",
                "✅ Rule 11 (Role-Based): Approver has FINANCE_MANAGER role"
            ]
        },
        "next_steps": [
            "Entry can now be POSTED to ledger",
            "Use: POST /api/erp/journal-entries/{entry_id}/post",
            "After posting, entry becomes IMMUTABLE (Rule 7)"
        ]
    }

@router.post("/journal-entries/{entry_id}/post")
async def post_journal_entry(
    entry_id: int,
    request: ActionRequest,
    engine: GovernanceEngine = Depends(get_governance_engine),
    db = Depends(get_mock_db)
):
    """
    Post journal entry to ledger.
    
    Governance checks:
    - User has FINANCE_MANAGER role (Rule 11)
    - Entry is in APPROVED state (Rule 10)
    - Project is ACTIVE (Rule 8)
    """
    
    # Step 1: Check governance
    gov_response = check_governance(
        user=request.user,
        entity_type='JOURNAL_ENTRY',
        entity_id=entry_id,
        action='POST',
        context={},
        engine=engine
    )
    
    if not gov_response.allowed:
        raise GovernanceViolationException(
            reason=gov_response.reason,
            rule_ids=gov_response.rule_ids,
            entity_state=gov_response.entity_state
        )
    
    # Step 2: Perform posting (mock)
    entry = db.journal_entries.get(entry_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Journal entry not found")
    
    entry['posted_at'] = datetime.now()
    entry['posted_by'] = request.user.id
    
    # Step 3: Get new state
    new_state = engine.get_journal_entry_state(entry_id).value
    
    # Step 4: Return success
    return {
        "success": True,
        "message": f"Journal entry #{entry_id} posted to ledger",
        "entry_id": entry_id,
        "state_transition": f"{gov_response.entity_state} → {new_state}",
        "posted_by": {
            "id": request.user.id,
            "name": request.user.full_name
        },
        "governance": {
            "allowed": True,
            "reason": gov_response.reason,
            "rule_ids": gov_response.rule_ids,
            "rules_verified": [
                "✅ Rule 7 (Immutability): Entry is now IMMUTABLE",
                "✅ Rule 10 (State-Based): Entry was in APPROVED state",
                "✅ Rule 11 (Role-Based): Only FINANCE_MANAGER can post"
            ]
        },
        "warning": "⚠️ Entry is now IMMUTABLE and cannot be modified or deleted"
    }

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PROJECT ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/projects/create")
async def create_project(
    request: CreateProjectRequest,
    engine: GovernanceEngine = Depends(get_governance_engine),
    db = Depends(get_mock_db)
):
    """
    Create a new project.
    
    Governance checks:
    - User has PROJECT_MANAGER or EXECUTIVE role (Rule 11)
    """
    
    # Step 1: Check governance
    gov_response = check_governance(
        user=request.user,
        entity_type='PROJECT',
        entity_id=None,
        action='CREATE',
        context={
            'project_name': request.project_name,
            'budget': request.budget
        },
        engine=engine
    )
    
    if not gov_response.allowed:
        raise GovernanceViolationException(
            reason=gov_response.reason,
            rule_ids=gov_response.rule_ids
        )
    
    # Step 2: Create project (mock)
    project_id = 50  # Mock ID
    db.projects[project_id] = {
        'project_id': project_id,
        'project_name': request.project_name,
        'budget': request.budget,
        'location_latitude': request.location_latitude,
        'location_longitude': request.location_longitude,
        'created_by': request.user.id,
        'approved_by': None,  # DRAFT state
        'closed_at': None
    }
    
    # Step 3: Return success
    return {
        "success": True,
        "message": "Project created successfully",
        "project_id": project_id,
        "state": "DRAFT",
        "governance": {
            "allowed": True,
            "reason": gov_response.reason
        },
        "next_steps": [
            "Project needs EXECUTIVE approval to become ACTIVE",
            "Cannot add entries/assignments until ACTIVE"
        ]
    }

@router.post("/projects/{project_id}/close")
async def close_project(
    project_id: int,
    request: ActionRequest,
    engine: GovernanceEngine = Depends(get_governance_engine),
    db = Depends(get_mock_db)
):
    """
    Close a project (makes it read-only).
    
    Governance checks:
    - User has EXECUTIVE role (Rule 11)
    - Project is ACTIVE (Rule 10)
    - No pending entries (business rule)
    """
    
    # Step 1: Check governance
    gov_response = check_governance(
        user=request.user,
        entity_type='PROJECT',
        entity_id=project_id,
        action='CLOSE',
        context={},
        engine=engine
    )
    
    if not gov_response.allowed:
        raise GovernanceViolationException(
            reason=gov_response.reason,
            rule_ids=gov_response.rule_ids
        )
    
    # Step 2: Close project (mock)
    project = db.projects.get(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    project['closed_at'] = datetime.now()
    project['closed_by'] = request.user.id
    
    # Step 3: Get new state
    new_state = engine.get_project_state(project_id).value
    
    # Step 4: Return success
    return {
        "success": True,
        "message": f"Project #{project_id} closed",
        "project_id": project_id,
        "project_name": project['project_name'],
        "state_transition": f"{gov_response.entity_state} → {new_state}",
        "closed_by": {
            "id": request.user.id,
            "name": request.user.full_name
        },
        "governance": {
            "allowed": True,
            "reason": gov_response.reason,
            "rule_ids": gov_response.rule_ids
        },
        "impact": [
            "❌ Cannot create new journal entries",
            "❌ Cannot create new assignments",
            "❌ Cannot upload new GIS assets",
            "✅ All data preserved for audit",
            "✅ Can still view historical data"
        ],
        "warning": "⚠️ Project is now READ-ONLY (Rule 8: Immutability After Closure)"
    }

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ASSIGNMENT ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/assignments/create")
async def create_assignment(
    request: CreateAssignmentRequest,
    engine: GovernanceEngine = Depends(get_governance_engine),
    db = Depends(get_mock_db)
):
    """
    Create an employee assignment.
    
    Governance checks:
    - User has PROJECT_MANAGER role (Rule 11)
    - Project is ACTIVE (Rule 8)
    - Employee allocation ≤ 100% (Rule 5)
    """
    
    # Step 1: Validate allocation
    validation = engine.validate_employee_assignment({
        'employee_id': request.employee_id,
        'project_id': request.project_id,
        'allocation_percentage': request.allocation_percentage
    })
    
    if not validation.valid:
        raise HTTPException(
            status_code=422,
            detail={
                "error": "VALIDATION_FAILED",
                "message": validation.message,
                "rules_violated": validation.rules_violated
            }
        )
    
    # Step 2: Check governance
    gov_response = check_governance(
        user=request.user,
        entity_type='ASSIGNMENT',
        entity_id=None,
        action='CREATE',
        context={
            'employee_id': request.employee_id,
            'project_id': request.project_id,
            'allocation_percentage': request.allocation_percentage
        },
        engine=engine
    )
    
    if not gov_response.allowed:
        raise GovernanceViolationException(
            reason=gov_response.reason,
            rule_ids=gov_response.rule_ids
        )
    
    # Step 3: Create assignment (mock)
    assignment_id = 300
    db.assignments[assignment_id] = {
        'assignment_id': assignment_id,
        'employee_id': request.employee_id,
        'project_id': request.project_id,
        'role': request.role,
        'allocation_percentage': request.allocation_percentage,
        'created_by': request.user.id,
        'approved_by': None  # PROPOSED state
    }
    
    # Step 4: Return success
    return {
        "success": True,
        "message": "Employee assignment created",
        "assignment_id": assignment_id,
        "state": "PROPOSED",
        "governance": {
            "allowed": True,
            "reason": gov_response.reason,
            "rules_verified": [
                "✅ Rule 5 (Allocation Limit): Employee not over-allocated",
                "✅ Rule 8 (Immutability): Project is ACTIVE"
            ]
        },
        "next_steps": [
            "Assignment needs PROJECT_MANAGER approval",
            "Will become ACTIVE after approval"
        ]
    }

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# GIS ASSET ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/gis-assets/create")
async def create_gis_asset(
    request: CreateGISAssetRequest,
    engine: GovernanceEngine = Depends(get_governance_engine),
    db = Depends(get_mock_db)
):
    """
    Upload a GIS asset.
    
    Governance checks:
    - User has GIS_MANAGER or designated EMPLOYEE role (Rule 11)
    - Project is ACTIVE (Rule 8)
    - Asset within 50km of project (Rule 4)
    - Asset within Libya bounds (Rule 6)
    """
    
    # Step 1: Validate asset
    validation = engine.validate_gis_asset({
        'project_id': request.project_id,
        'latitude': request.latitude,
        'longitude': request.longitude
    })
    
    if not validation.valid:
        raise HTTPException(
            status_code=422,
            detail={
                "error": "VALIDATION_FAILED",
                "message": validation.message,
                "rules_violated": validation.rules_violated,
                "warnings": validation.warnings
            }
        )
    
    # Step 2: Check governance
    gov_response = check_governance(
        user=request.user,
        entity_type='GIS_ASSET',
        entity_id=None,
        action='CREATE',
        context={
            'project_id': request.project_id,
            'asset_type': request.asset_type,
            'latitude': request.latitude,
            'longitude': request.longitude
        },
        engine=engine
    )
    
    if not gov_response.allowed:
        raise GovernanceViolationException(
            reason=gov_response.reason,
            rule_ids=gov_response.rule_ids
        )
    
    # Step 3: Create asset (mock)
    asset_id = 400
    db.gis_assets[asset_id] = {
        'asset_id': asset_id,
        'project_id': request.project_id,
        'asset_type': request.asset_type,
        'latitude': request.latitude,
        'longitude': request.longitude,
        'description': request.description,
        'created_by': request.user.id,
        'validated_by': None,
        'published_at': None
    }
    
    # Step 4: Return success
    return {
        "success": True,
        "message": "GIS asset uploaded",
        "asset_id": asset_id,
        "state": "UPLOADED",
        "governance": {
            "allowed": True,
            "reason": gov_response.reason,
            "rules_verified": [
                "✅ Rule 4 (Geographic): Asset within 50km of project",
                "✅ Rule 6 (Libya Bounds): Asset within Libya boundaries",
                "✅ Rule 8 (Immutability): Project is ACTIVE"
            ]
        },
        "next_steps": [
            "Asset needs GIS_MANAGER validation",
            "Can be published after validation"
        ]
    }

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# GOVERNANCE QUERY ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get("/governance/state/{entity_type}/{entity_id}")
async def get_entity_state(
    entity_type: str,
    entity_id: int,
    engine: GovernanceEngine = Depends(get_governance_engine)
):
    """Get current state of an entity."""
    
    try:
        if entity_type == 'project':
            state = engine.get_project_state(entity_id)
        elif entity_type == 'journal-entry':
            state = engine.get_journal_entry_state(entity_id)
        elif entity_type == 'assignment':
            state = engine.get_assignment_state(entity_id)
        elif entity_type == 'gis-asset':
            state = engine.get_gis_asset_state(entity_id)
        else:
            raise HTTPException(status_code=400, detail="Invalid entity type")
        
        return {
            "entity_type": entity_type,
            "entity_id": entity_id,
            "state": state.value,
            "timestamp": datetime.now()
        }
    
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/governance/check")
async def check_action(
    user: UserContext,
    entity_type: str,
    entity_id: Optional[int],
    action: str,
    engine: GovernanceEngine = Depends(get_governance_engine)
):
    """
    Check if user can perform action (without executing).
    
    Useful for UI to enable/disable buttons.
    """
    
    gov_response = check_governance(
        user=user,
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        context={},
        engine=engine
    )
    
    return gov_response

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# EXPORT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

__all__ = ['router']
