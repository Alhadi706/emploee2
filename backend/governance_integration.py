"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔒 GOVERNANCE ENGINE INTEGRATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Integration layer between FastAPI and GovernanceEngine.

Purpose:
- Load GovernanceEngine as FastAPI dependency
- Provide request/response models
- Handle governance exceptions
- Log all governance decisions

Status: ✅ DRY-RUN READY (February 25, 2026)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import sys
import os
from typing import Optional, Dict, Any, List
from datetime import datetime
import logging

# Try to import optional dependencies
try:
    from pydantic import BaseModel, Field
except ImportError:
    # Minimal pydantic substitute
    class BaseModel:
        def __init__(self, **data):
            for key, value in data.items():
                setattr(self, key, value)
        def dict(self):
            return {k: v for k, v in self.__dict__.items() if not k.startswith('_')}
        class Config:
            pass
    def Field(**kwargs):
        return None

try:
    from fastapi import Depends, HTTPException, Request
except ImportError:
    # Minimal FastAPI substitutes
    def Depends(func):
        return func
    class HTTPException(Exception):
        def __init__(self, status_code, detail):
            self.status_code = status_code
            self.detail = detail
            super().__init__(detail)
    class Request:
        pass

try:
    from sqlalchemy.orm import Session
except ImportError:
    # Minimal Session substitute
    class Session:
        pass

# Import GovernanceEngine from parent directory
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from EXECUTABLE_RULES import (
        GovernanceEngine, 
        Role, 
        EntityType, 
        Action,
        ProjectState,
        JournalEntryState,
        AssignmentState,
        GISAssetState,
        ValidationResult
    )
    GOVERNANCE_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ WARNING: GovernanceEngine not available: {e}")
    GOVERNANCE_AVAILABLE = False
    # Create mock classes for development
    class GovernanceEngine: pass
    class Role: pass
    class EntityType: pass
    class Action: pass

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("governance")

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# REQUEST/RESPONSE MODELS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class UserContext(BaseModel):
    """User context for governance checks."""
    id: int
    username: str
    full_name: str
    role: str  # Maps to Role enum
    
    class Config:
        schema_extra = {
            "example": {
                "id": 5,
                "username": "ahmad.hassan",
                "full_name": "Ahmad Hassan",
                "role": "ACCOUNTANT"
            }
        }

class GovernanceRequest(BaseModel):
    """Generic governance check request."""
    user: UserContext
    entity_type: str  # PROJECT, JOURNAL_ENTRY, ASSIGNMENT, GIS_ASSET
    entity_id: Optional[int] = None
    action: str  # CREATE, APPROVE, POST, CLOSE, DELETE
    context: Optional[Dict[str, Any]] = None
    
    class Config:
        schema_extra = {
            "example": {
                "user": {"id": 5, "username": "ahmad.hassan", "full_name": "Ahmad Hassan", "role": "ACCOUNTANT"},
                "entity_type": "JOURNAL_ENTRY",
                "entity_id": 101,
                "action": "APPROVE",
                "context": {}
            }
        }

class GovernanceResponse(BaseModel):
    """Governance decision response."""
    allowed: bool
    reason: str
    rule_ids: List[str] = []
    entity_state: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    
    class Config:
        schema_extra = {
            "example": {
                "allowed": False,
                "reason": "Only Finance Managers can approve journal entries",
                "rule_ids": ["RULE_11"],
                "entity_state": "PENDING",
                "timestamp": "2026-02-25T10:30:00"
            }
        }

class ValidationResponse(BaseModel):
    """Validation result response."""
    valid: bool
    message: str
    warnings: List[str] = []
    rules_violated: List[str] = []
    
    class Config:
        schema_extra = {
            "example": {
                "valid": False,
                "message": "Journal entry is not balanced",
                "warnings": [],
                "rules_violated": ["RULE_3"]
            }
        }

class EntityStateResponse(BaseModel):
    """Entity state response."""
    entity_type: str
    entity_id: int
    state: str
    derived_from: Dict[str, Any]
    
    class Config:
        schema_extra = {
            "example": {
                "entity_type": "JOURNAL_ENTRY",
                "entity_id": 101,
                "state": "PENDING",
                "derived_from": {
                    "approved_by": None,
                    "posted_at": None,
                    "deleted_at": None
                }
            }
        }

class GovernanceDecisionLog(BaseModel):
    """Log entry for governance decisions."""
    timestamp: datetime
    user_id: int
    username: str
    entity_type: str
    entity_id: Optional[int]
    action: str
    decision: bool
    reason: str
    rule_ids: List[str]
    request_context: Dict[str, Any]

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# IN-MEMORY GOVERNANCE LOG (For Dry-Run)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# Store all governance decisions in memory for analysis
GOVERNANCE_LOG: List[GovernanceDecisionLog] = []

def log_governance_decision(
    user: UserContext,
    entity_type: str,
    entity_id: Optional[int],
    action: str,
    decision: bool,
    reason: str,
    rule_ids: List[str],
    context: Dict[str, Any]
):
    """Log governance decision for audit trail."""
    log_entry = GovernanceDecisionLog(
        timestamp=datetime.now(),
        user_id=user.id,
        username=user.username,
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        decision=decision,
        reason=reason,
        rule_ids=rule_ids,
        request_context=context or {}
    )
    
    GOVERNANCE_LOG.append(log_entry)
    
    # Also log to console for debugging
    status = "✅ ALLOWED" if decision else "❌ BLOCKED"
    logger.info(
        f"{status} | User: {user.username} ({user.role}) | "
        f"Action: {action} | Entity: {entity_type}#{entity_id or 'NEW'} | "
        f"Reason: {reason}"
    )
    
    return log_entry

def get_governance_log() -> List[GovernanceDecisionLog]:
    """Retrieve all logged governance decisions."""
    return GOVERNANCE_LOG

def clear_governance_log():
    """Clear governance log (for testing)."""
    global GOVERNANCE_LOG
    GOVERNANCE_LOG = []

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MOCK DATABASE SESSION (For Dry-Run)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class MockDBSession:
    """Mock database session for dry-run testing."""
    
    def __init__(self):
        # In-memory storage for dry-run
        self.projects = {}
        self.journal_entries = {}
        self.assignments = {}
        self.gis_assets = {}
        
        # Seed some test data
        self._seed_test_data()
    
    def _seed_test_data(self):
        """Seed mock data for testing."""
        # Mock Project (ACTIVE)
        self.projects[15] = {
            'project_id': 15,
            'project_name': 'Tripoli School Construction',
            'budget': 500000,
            'created_by': 10,  # Project Manager
            'approved_by': 1,  # Executive (ACTIVE)
            'closed_at': None
        }
        
        # Mock closed project
        self.projects[20] = {
            'project_id': 20,
            'project_name': 'Benghazi Park Renovation',
            'budget': 250000,
            'created_by': 10,
            'approved_by': 1,
            'closed_at': datetime(2026, 1, 31)  # CLOSED
        }
        
        # Mock Journal Entry (APPROVED - ready for posting)
        self.journal_entries[101] = {
            'entry_id': 101,
            'project_id': 15,
            'description': 'Purchase construction materials',
            'created_by': 5,  # Accountant
            'approved_by': 7,  # Finance Manager (APPROVED for scenario 3)
            'posted_at': None
        }
        
        # Mock Journal Entry created by Finance Manager (for self-approval test)
        self.journal_entries[102] = {
            'entry_id': 102,
            'project_id': 15,
            'description': 'Budget reallocation',
            'created_by': 7,  # Finance Manager
            'approved_by': None,
            'posted_at': None
        }
        
        # Mock Journal Entry in PENDING state (for approval test)
        self.journal_entries[103] = {
            'entry_id': 103,
            'project_id': 15,
            'description': 'Equipment purchase',
            'created_by': 5,  # Accountant
            'approved_by': None,  # PENDING
            'posted_at': None
        }
    
    def query(self, model):
        """Mock query method."""
        return MockQuery(self, model)

class MockQuery:
    """Mock SQLAlchemy query."""
    def __init__(self, session, model):
        self.session = session
        self.model_name = model.__name__ if hasattr(model, '__name__') else str(model).lower()
    
    def get(self, entity_id):
        """Mock get method."""
        model_name = self.model_name.lower()
        
        # Create a mock object with dict-like access and default attributes
        class MockEntity:
            def __init__(self, data):
                # Default attributes for all entities
                self.id = None
                self.created_by = None
                self.created_at = None
                self.approved_by = None
                self.approved_at = None
                self.posted_at = None
                self.deleted_at = None
                self.closed_at = None
                self.end_date = None
                self.validated_by = None
                self.validated_at = None
                self.published_at = None
                
                # Apply actual data
                if data:
                    for k, v in data.items():
                        setattr(self, k, v)
        
        if 'project' in model_name:
            data = self.session.projects.get(entity_id, {})
            return MockEntity(data) if data else None
        elif 'journal' in model_name:
            data = self.session.journal_entries.get(entity_id, {})
            return MockEntity(data) if data else None
        elif 'assignment' in model_name:
            data = self.session.assignments.get(entity_id, {})
            return MockEntity(data) if data else None
        elif 'asset' in model_name:
            data = self.session.gis_assets.get(entity_id, {})
            return MockEntity(data) if data else None
        
        return None
    
    def filter(self, *args, **kwargs):
        """Mock filter method."""
        return self
    
    def count(self):
        """Mock count method."""
        return 0

# Global mock session for dry-run
_mock_db_session = MockDBSession()

def get_mock_db():
    """Dependency to get mock database session."""
    return _mock_db_session

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# GOVERNANCE ENGINE DEPENDENCY
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def get_governance_engine(db: Session = Depends(get_mock_db)) -> GovernanceEngine:
    """
    FastAPI dependency to get GovernanceEngine instance.
    
    In production, this would use real database session.
    For dry-run, uses mock session.
    """
    if not GOVERNANCE_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Governance Engine not available"
        )
    
    return GovernanceEngine(db)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# GOVERNANCE CHECK HELPER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def check_governance(
    user: UserContext,
    entity_type: str,
    entity_id: Optional[int],
    action: str,
    context: Optional[Dict[str, Any]],
    engine: GovernanceEngine
) -> GovernanceResponse:
    """
    Check governance and return decision.
    
    This is the main entry point for all governance checks.
    """
    try:
        # Convert string enums to actual enums
        entity_type_enum = getattr(EntityType, entity_type)
        action_enum = getattr(Action, action)
        
        # Create user object (mock for now)
        user_obj = type('User', (), {
            'id': user.id,
            'username': user.username,
            'full_name': user.full_name,
            'role': getattr(Role, user.role)
        })()
        
        # Call governance engine
        can_do, reason = engine.can_user_perform_action(
            user=user_obj,
            entity_type=entity_type_enum,
            entity_id=entity_id,
            action=action_enum,
            context=context or {}
        )
        
        # Extract rule IDs from reason (simple parsing)
        rule_ids = []
        if "Rule" in reason:
            import re
            matches = re.findall(r'Rule (\d+)', reason)
            rule_ids = [f"RULE_{m}" for m in matches]
        
        # Get entity state if entity_id provided
        entity_state = None
        if entity_id:
            try:
                if entity_type == 'PROJECT':
                    entity_state = engine.get_project_state(entity_id).value
                elif entity_type == 'JOURNAL_ENTRY':
                    entity_state = engine.get_journal_entry_state(entity_id).value
                elif entity_type == 'ASSIGNMENT':
                    entity_state = engine.get_assignment_state(entity_id).value
                elif entity_type == 'GIS_ASSET':
                    entity_state = engine.get_gis_asset_state(entity_id).value
            except:
                pass
        
        # Log decision
        log_governance_decision(
            user=user,
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            decision=can_do,
            reason=reason,
            rule_ids=rule_ids,
            context=context or {}
        )
        
        return GovernanceResponse(
            allowed=can_do,
            reason=reason,
            rule_ids=rule_ids,
            entity_state=entity_state
        )
        
    except Exception as e:
        logger.error(f"Governance check error: {e}")
        
        # Log the error as blocked decision
        log_governance_decision(
            user=user,
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            decision=False,
            reason=f"Governance engine error: {str(e)}",
            rule_ids=["ERROR"],
            context=context or {}
        )
        
        raise HTTPException(
            status_code=500,
            detail=f"Governance check failed: {str(e)}"
        )

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# GOVERNANCE EXCEPTION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class GovernanceViolationException(HTTPException):
    """Custom exception for governance violations."""
    
    def __init__(
        self,
        reason: str,
        rule_ids: List[str] = [],
        entity_state: Optional[str] = None
    ):
        super().__init__(
            status_code=403,
            detail={
                "error": "GOVERNANCE_VIOLATION",
                "message": reason,
                "rule_ids": rule_ids,
                "entity_state": entity_state
            }
        )

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# GOVERNANCE MIDDLEWARE (Optional)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def governance_middleware(request: Request, call_next):
    """
    Middleware to automatically check governance for certain endpoints.
    
    (Optional - can be used to automatically protect all /api/erp/* endpoints)
    """
    # Check if this is an ERP endpoint that needs governance
    if request.url.path.startswith("/api/erp/"):
        # Add governance metadata to request state
        request.state.governance_required = True
    
    response = await call_next(request)
    return response

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# EXPORT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

__all__ = [
    'GovernanceEngine',
    'Role',
    'EntityType',
    'Action',
    'UserContext',
    'GovernanceRequest',
    'GovernanceResponse',
    'ValidationResponse',
    'EntityStateResponse',
    'GovernanceDecisionLog',
    'get_governance_engine',
    'check_governance',
    'log_governance_decision',
    'get_governance_log',
    'clear_governance_log',
    'GovernanceViolationException',
    'governance_middleware',
    'get_mock_db',
    'GOVERNANCE_AVAILABLE'
]
