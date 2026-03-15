"""
ERP Governance Rules Engine (MVP)
===================================

This module implements the 12 core governance rules defined in GOVERNANCE_CORE.md.

Usage:
    from governance import GovernanceEngine
    
    engine = GovernanceEngine(db_session)
    
    # Check if user can perform action
    can_do, reason = engine.can_user_perform_action(
        user=current_user,
        entity_type='journal_entry',
        entity_id=237,
        action='approve'
    )
    
    if not can_do:
        raise HTTPException(status_code=403, detail=reason)

Author: ERP Implementation Team
Date: February 25, 2026
Version: 1.0 MVP
"""

from typing import Tuple, Dict, List, Optional, Any
from datetime import date, datetime
from enum import Enum
from dataclasses import dataclass


# ============================================================================
# ENUMS & DATA CLASSES
# ============================================================================

class Role(str, Enum):
    """User roles in the system."""
    EXECUTIVE = 'EXECUTIVE'
    FINANCE_MANAGER = 'FINANCE_MANAGER'
    PROJECT_MANAGER = 'PROJECT_MANAGER'
    ACCOUNTANT = 'ACCOUNTANT'
    GIS_MANAGER = 'GIS_MANAGER'
    EMPLOYEE = 'EMPLOYEE'


class EntityType(str, Enum):
    """Entity types in the ERP system."""
    PROJECT = 'project'
    JOURNAL_ENTRY = 'journal_entry'
    EMPLOYEE_ASSIGNMENT = 'employee_assignment'
    GIS_ASSET = 'gis_asset'


class Action(str, Enum):
    """Actions that can be performed on entities."""
    CREATE = 'create'
    VIEW = 'view'
    UPDATE = 'update'
    DELETE = 'delete'
    APPROVE = 'approve'
    POST = 'post'
    CLOSE = 'close'
    PUBLISH = 'publish'


class ProjectState(str, Enum):
    """Derived project states."""
    DRAFT = 'DRAFT'
    ACTIVE = 'ACTIVE'
    CLOSED = 'CLOSED'


class JournalEntryState(str, Enum):
    """Derived journal entry states."""
    PENDING = 'PENDING'
    APPROVED = 'APPROVED'
    POSTED = 'POSTED'
    DELETED = 'DELETED'


class AssignmentState(str, Enum):
    """Derived employee assignment states."""
    PROPOSED = 'PROPOSED'
    ACTIVE = 'ACTIVE'
    COMPLETED = 'COMPLETED'


class GISAssetState(str, Enum):
    """Derived GIS asset states."""
    UPLOADED = 'UPLOADED'
    VALIDATED = 'VALIDATED'
    PUBLISHED = 'PUBLISHED'
    FINALIZED = 'FINALIZED'


@dataclass
class ValidationResult:
    """Result of a validation check."""
    valid: bool
    message: str
    rule_id: Optional[str] = None
    warnings: List[str] = None
    
    def __post_init__(self):
        if self.warnings is None:
            self.warnings = []


# ============================================================================
# GOVERNANCE ENGINE
# ============================================================================

class GovernanceEngine:
    """
    Core governance rules engine.
    
    Implements the 12 non-negotiable rules from GOVERNANCE_CORE.md.
    All state derivation happens at runtime, no state columns required.
    """
    
    def __init__(self, db_session):
        """
        Initialize governance engine.
        
        Args:
            db_session: SQLAlchemy database session
        """
        self.db = db_session
    
    
    # ========================================================================
    # STATE DERIVATION (Runtime, No Storage)
    # ========================================================================
    
    def get_project_state(self, project_id: int) -> ProjectState:
        """
        Derive project state from data.
        
        Logic:
        - CLOSED: closed_at IS NOT NULL
        - ACTIVE: approved_by IS NOT NULL AND closed_at IS NULL
        - DRAFT: approved_by IS NULL AND closed_at IS NULL
        
        Args:
            project_id: Project ID
            
        Returns:
            ProjectState enum
        """
        from models import Project  # Assuming SQLAlchemy models
        
        project = self.db.query(Project).get(project_id)
        if not project:
            raise ValueError(f"Project {project_id} not found")
        
        if project.closed_at is not None:
            return ProjectState.CLOSED
        
        if project.approved_by is not None:
            return ProjectState.ACTIVE
        
        return ProjectState.DRAFT
    
    
    def get_journal_entry_state(self, entry_id: int) -> JournalEntryState:
        """
        Derive journal entry state from data.
        
        Logic:
        - DELETED: deleted_at IS NOT NULL
        - POSTED: posted_at IS NOT NULL AND deleted_at IS NULL
        - APPROVED: approved_by IS NOT NULL AND posted_at IS NULL
        - PENDING: approved_by IS NULL AND posted_at IS NULL AND deleted_at IS NULL
        
        Args:
            entry_id: Journal entry ID
            
        Returns:
            JournalEntryState enum
        """
        from models import JournalEntry
        
        entry = self.db.query(JournalEntry).get(entry_id)
        if not entry:
            raise ValueError(f"Journal entry {entry_id} not found")
        
        if entry.deleted_at is not None:
            return JournalEntryState.DELETED
        
        if entry.posted_at is not None:
            return JournalEntryState.POSTED
        
        if entry.approved_by is not None:
            return JournalEntryState.APPROVED
        
        return JournalEntryState.PENDING
    
    
    def get_assignment_state(self, assignment_id: int) -> AssignmentState:
        """
        Derive employee assignment state from data.
        
        Logic:
        - COMPLETED: end_date IS NOT NULL AND end_date <= CURRENT_DATE
        - ACTIVE: approved_by IS NOT NULL AND (end_date IS NULL OR end_date > CURRENT_DATE)
        - PROPOSED: approved_by IS NULL
        
        Args:
            assignment_id: Employee assignment ID
            
        Returns:
            AssignmentState enum
        """
        from models import EmployeeAssignment
        
        assignment = self.db.query(EmployeeAssignment).get(assignment_id)
        if not assignment:
            raise ValueError(f"Assignment {assignment_id} not found")
        
        if assignment.end_date and assignment.end_date <= date.today():
            return AssignmentState.COMPLETED
        
        if assignment.approved_by is not None:
            return AssignmentState.ACTIVE
        
        return AssignmentState.PROPOSED
    
    
    def get_gis_asset_state(self, asset_id: int) -> GISAssetState:
        """
        Derive GIS asset state from data.
        
        Logic:
        - FINALIZED: project.closed_at IS NOT NULL
        - PUBLISHED: published_at IS NOT NULL AND project.closed_at IS NULL
        - VALIDATED: validated_by IS NOT NULL AND published_at IS NULL
        - UPLOADED: validated_by IS NULL AND published_at IS NULL
        
        Args:
            asset_id: GIS asset ID
            
        Returns:
            GISAssetState enum
        """
        from models import GISAsset
        
        asset = self.db.query(GISAsset).get(asset_id)
        if not asset:
            raise ValueError(f"GIS asset {asset_id} not found")
        
        # Check if project is closed
        project_state = self.get_project_state(asset.project_id)
        if project_state == ProjectState.CLOSED:
            return GISAssetState.FINALIZED
        
        if asset.published_at is not None:
            return GISAssetState.PUBLISHED
        
        if asset.validated_by is not None:
            return GISAssetState.VALIDATED
        
        return GISAssetState.UPLOADED
    
    
    # ========================================================================
    # CORE PERMISSION CHECKS
    # ========================================================================
    
    def can_user_perform_action(
        self,
        user: Any,
        entity_type: EntityType,
        entity_id: int,
        action: Action,
        context: Optional[Dict] = None
    ) -> Tuple[bool, str]:
        """
        Main entry point: Check if user can perform action on entity.
        
        This function orchestrates all governance checks:
        1. Role-based permissions
        2. State-based permissions
        3. Business rules
        4. Database constraints (pre-check)
        
        Args:
            user: User object with .role and .id attributes
            entity_type: Type of entity (project, journal_entry, etc.)
            entity_id: ID of the entity
            action: Action to perform (create, approve, etc.)
            context: Optional context dict with additional data
            
        Returns:
            Tuple of (can_perform: bool, reason: str)
            
        Example:
            can_do, reason = engine.can_user_perform_action(
                user=current_user,
                entity_type=EntityType.JOURNAL_ENTRY,
                entity_id=237,
                action=Action.APPROVE
            )
            
            if not can_do:
                raise HTTPException(status_code=403, detail=reason)
        """
        context = context or {}
        
        try:
            # Dispatch to specific handler
            if entity_type == EntityType.PROJECT:
                return self._check_project_action(user, entity_id, action, context)
            
            elif entity_type == EntityType.JOURNAL_ENTRY:
                return self._check_journal_entry_action(user, entity_id, action, context)
            
            elif entity_type == EntityType.EMPLOYEE_ASSIGNMENT:
                return self._check_assignment_action(user, entity_id, action, context)
            
            elif entity_type == EntityType.GIS_ASSET:
                return self._check_gis_asset_action(user, entity_id, action, context)
            
            else:
                return False, f"Unknown entity type: {entity_type}"
        
        except Exception as e:
            return False, f"Governance check failed: {str(e)}"
    
    
    # ========================================================================
    # PROJECT ACTION CHECKS
    # ========================================================================
    
    def _check_project_action(
        self,
        user: Any,
        project_id: int,
        action: Action,
        context: Dict
    ) -> Tuple[bool, str]:
        """Check if user can perform action on project."""
        from models import Project
        
        project = self.db.query(Project).get(project_id)
        if not project and action != Action.CREATE:
            return False, f"Project {project_id} not found"
        
        state = self.get_project_state(project_id) if project else None
        
        # CREATE
        if action == Action.CREATE:
            if user.role not in [Role.PROJECT_MANAGER, Role.EXECUTIVE]:
                return False, "Only Project Managers or Executives can create projects"
            return True, "Creation allowed"
        
        # APPROVE (DRAFT → ACTIVE)
        elif action == Action.APPROVE:
            if user.role != Role.EXECUTIVE:
                return False, "Only Executives can approve projects"
            
            if state != ProjectState.DRAFT:
                return False, f"Cannot approve project in {state} state. Must be DRAFT."
            
            return True, "Approval allowed"
        
        # CLOSE (ACTIVE → CLOSED)
        elif action == Action.CLOSE:
            if user.role != Role.EXECUTIVE:
                return False, "Only Executives can close projects"
            
            if state != ProjectState.ACTIVE:
                return False, f"Cannot close project in {state} state. Must be ACTIVE."
            
            # Check for pending journal entries
            from models import JournalEntry
            pending_count = self.db.query(JournalEntry).filter(
                JournalEntry.project_id == project_id,
                JournalEntry.approved_by.is_(None),
                JournalEntry.deleted_at.is_(None)
            ).count()
            
            if pending_count > 0:
                return False, f"Cannot close project with {pending_count} pending journal entries. All entries must be approved."
            
            return True, "Closure allowed"
        
        # DELETE
        elif action == Action.DELETE:
            if user.role != Role.EXECUTIVE:
                return False, "Only Executives can delete projects"
            
            if state != ProjectState.DRAFT:
                return False, f"Cannot delete {state} projects. Can only delete DRAFT projects. Use CLOSE instead."
            
            # Check for dependencies (Rule 1: referential integrity)
            from models import JournalEntry, EmployeeAssignment, GISAsset
            
            journal_count = self.db.query(JournalEntry).filter(
                JournalEntry.project_id == project_id
            ).count()
            
            assignment_count = self.db.query(EmployeeAssignment).filter(
                EmployeeAssignment.project_id == project_id
            ).count()
            
            asset_count = self.db.query(GISAsset).filter(
                GISAsset.project_id == project_id
            ).count()
            
            total_dependencies = journal_count + assignment_count + asset_count
            
            if total_dependencies > 0:
                return False, (
                    f"Cannot delete project with dependencies: "
                    f"{journal_count} journal entries, "
                    f"{assignment_count} employee assignments, "
                    f"{asset_count} GIS assets. "
                    f"Database foreign key constraints prevent this operation."
                )
            
            return True, "Deletion allowed"
        
        # UPDATE
        elif action == Action.UPDATE:
            if user.role not in [Role.PROJECT_MANAGER, Role.EXECUTIVE]:
                return False, "Only Project Managers or Executives can update projects"
            
            if state == ProjectState.CLOSED:
                return False, "Cannot update closed project (Rule 8: Immutability after closure)"
            
            return True, "Update allowed"
        
        # VIEW
        elif action == Action.VIEW:
            # Everyone can view (row-level security handled elsewhere)
            return True, "View allowed"
        
        else:
            return False, f"Unknown action: {action}"
    
    
    # ========================================================================
    # JOURNAL ENTRY ACTION CHECKS
    # ========================================================================
    
    def _check_journal_entry_action(
        self,
        user: Any,
        entry_id: int,
        action: Action,
        context: Dict
    ) -> Tuple[bool, str]:
        """Check if user can perform action on journal entry."""
        from models import JournalEntry
        
        entry = self.db.query(JournalEntry).get(entry_id)
        if not entry and action != Action.CREATE:
            return False, f"Journal entry {entry_id} not found"
        
        state = self.get_journal_entry_state(entry_id) if entry else None
        
        # CREATE
        if action == Action.CREATE:
            if user.role not in [Role.ACCOUNTANT, Role.FINANCE_MANAGER]:
                return False, "Only Accountants or Finance Managers can create journal entries"
            
            # Rule 8: Check if project is not closed
            if 'project_id' in context:
                project_state = self.get_project_state(context['project_id'])
                if project_state == ProjectState.CLOSED:
                    return False, (
                        f"Cannot create entries for CLOSED projects (Rule 8: Immutability After Closure). "
                        "This project is permanently read-only."
                    )
            
            # Rule 1: project_id is mandatory (checked later in validation)
            # Rule 3: Entry must be balanced (checked later in validation)
            
            return True, "Creation allowed"
        
        # APPROVE (PENDING → APPROVED)
        elif action == Action.APPROVE:
            if user.role != Role.FINANCE_MANAGER:
                return False, "Only Finance Managers can approve journal entries"
            
            # Rule 2: Segregation of duties
            if entry.created_by == user.id:
                return False, (
                    "Cannot approve your own journal entry (Rule 2: Segregation of Duties). "
                    "Please ask another Finance Manager to review."
                )
            
            if state != JournalEntryState.PENDING:
                return False, f"Cannot approve entry in {state} state. Must be PENDING."
            
            # Check project is ACTIVE
            project_state = self.get_project_state(entry.project_id)
            if project_state != ProjectState.ACTIVE:
                return False, (
                    f"Cannot approve entries for {project_state} projects. "
                    f"Project must be ACTIVE."
                )
            
            return True, "Approval allowed"
        
        # POST (APPROVED → POSTED)
        elif action == Action.POST:
            if user.role != Role.FINANCE_MANAGER:
                return False, "Only Finance Managers can post journal entries to ledger"
            
            if state != JournalEntryState.APPROVED:
                return False, f"Cannot post entry in {state} state. Must be APPROVED."
            
            return True, "Posting allowed"
        
        # UPDATE
        elif action == Action.UPDATE:
            if user.role not in [Role.ACCOUNTANT, Role.FINANCE_MANAGER]:
                return False, "Only Accountants or Finance Managers can update journal entries"
            
            # Rule 7: Immutability after posting
            if state in [JournalEntryState.POSTED, JournalEntryState.DELETED]:
                return False, (
                    f"Cannot update entry in {state} state (Rule 7: Immutability after posting). "
                    "To correct errors, create a reversal entry."
                )
            
            # Can only update if you created it
            if entry.created_by != user.id and user.role != Role.FINANCE_MANAGER:
                return False, "Can only update entries you created"
            
            return True, "Update allowed"
        
        # DELETE
        elif action == Action.DELETE:
            if user.role not in [Role.ACCOUNTANT, Role.FINANCE_MANAGER]:
                return False, "Only Accountants or Finance Managers can delete journal entries"
            
            # Rule 7: Cannot delete posted entries
            if state == JournalEntryState.POSTED:
                return False, (
                    "Cannot delete posted journal entry (Rule 7: Immutability after posting). "
                    "To correct errors, create a reversal entry."
                )
            
            # Can only delete if you created it
            if entry.created_by != user.id and user.role != Role.FINANCE_MANAGER:
                return False, "Can only delete entries you created"
            
            return True, "Deletion allowed"
        
        # VIEW
        elif action == Action.VIEW:
            return True, "View allowed"
        
        else:
            return False, f"Unknown action: {action}"
    
    
    # ========================================================================
    # EMPLOYEE ASSIGNMENT ACTION CHECKS
    # ========================================================================
    
    def _check_assignment_action(
        self,
        user: Any,
        assignment_id: int,
        action: Action,
        context: Dict
    ) -> Tuple[bool, str]:
        """Check if user can perform action on employee assignment."""
        from models import EmployeeAssignment
        
        assignment = self.db.query(EmployeeAssignment).get(assignment_id)
        if not assignment and action != Action.CREATE:
            return False, f"Employee assignment {assignment_id} not found"
        
        state = self.get_assignment_state(assignment_id) if assignment else None
        
        # CREATE
        if action == Action.CREATE:
            if user.role != Role.PROJECT_MANAGER:
                return False, "Only Project Managers can create employee assignments"
            
            # Rule 1: project_id mandatory (checked later)
            # Rule 5: Allocation limit (checked later in validation)
            
            return True, "Creation allowed"
        
        # APPROVE (PROPOSED → ACTIVE)
        elif action == Action.APPROVE:
            if user.role != Role.PROJECT_MANAGER:
                return False, "Only Project Managers can approve employee assignments"
            
            if state != AssignmentState.PROPOSED:
                return False, f"Cannot approve assignment in {state} state. Must be PROPOSED."
            
            # Check project is ACTIVE
            project_state = self.get_project_state(assignment.project_id)
            if project_state != ProjectState.ACTIVE:
                return False, f"Cannot approve assignments for {project_state} projects."
            
            return True, "Approval allowed"
        
        # UPDATE
        elif action == Action.UPDATE:
            if user.role != Role.PROJECT_MANAGER:
                return False, "Only Project Managers can update employee assignments"
            
            if state == AssignmentState.COMPLETED:
                return False, "Cannot update completed assignments"
            
            return True, "Update allowed"
        
        # DELETE
        elif action == Action.DELETE:
            if user.role != Role.PROJECT_MANAGER:
                return False, "Only Project Managers can delete employee assignments"
            
            if state != AssignmentState.PROPOSED:
                return False, "Can only delete assignments in PROPOSED state. End active assignments instead."
            
            return True, "Deletion allowed"
        
        # VIEW
        elif action == Action.VIEW:
            return True, "View allowed"
        
        else:
            return False, f"Unknown action: {action}"
    
    
    # ========================================================================
    # GIS ASSET ACTION CHECKS
    # ========================================================================
    
    def _check_gis_asset_action(
        self,
        user: Any,
        asset_id: int,
        action: Action,
        context: Dict
    ) -> Tuple[bool, str]:
        """Check if user can perform action on GIS asset."""
        from models import GISAsset
        
        asset = self.db.query(GISAsset).get(asset_id)
        if not asset and action != Action.CREATE:
            return False, f"GIS asset {asset_id} not found"
        
        state = self.get_gis_asset_state(asset_id) if asset else None
        
        # CREATE (Upload)
        if action == Action.CREATE:
            if user.role not in [Role.GIS_MANAGER, Role.EMPLOYEE]:
                return False, "Only GIS Managers or designated GIS Officers can upload assets"
            
            # Rule 1: project_id mandatory (checked later)
            # Rule 4: Geographic validation (checked later)
            
            return True, "Upload allowed"
        
        # APPROVE (Validate: UPLOADED → VALIDATED)
        elif action == Action.APPROVE:
            if user.role != Role.GIS_MANAGER:
                return False, "Only GIS Managers can validate GIS assets"
            
            if state != GISAssetState.UPLOADED:
                return False, f"Cannot validate asset in {state} state. Must be UPLOADED."
            
            return True, "Validation allowed"
        
        # PUBLISH (VALIDATED → PUBLISHED)
        elif action == Action.PUBLISH:
            if user.role != Role.GIS_MANAGER:
                return False, "Only GIS Managers can publish GIS assets"
            
            if state != GISAssetState.VALIDATED:
                return False, f"Cannot publish asset in {state} state. Must be VALIDATED."
            
            return True, "Publication allowed"
        
        # UPDATE
        elif action == Action.UPDATE:
            if user.role != Role.GIS_MANAGER:
                return False, "Only GIS Managers can update GIS assets"
            
            if state in [GISAssetState.PUBLISHED, GISAssetState.FINALIZED]:
                return False, f"Cannot update asset in {state} state (immutable)"
            
            return True, "Update allowed"
        
        # DELETE
        elif action == Action.DELETE:
            if user.role != Role.GIS_MANAGER:
                return False, "Only GIS Managers can delete GIS assets"
            
            if state != GISAssetState.UPLOADED:
                return False, "Can only delete assets in UPLOADED state"
            
            return True, "Deletion allowed"
        
        # VIEW
        elif action == Action.VIEW:
            return True, "View allowed"
        
        else:
            return False, f"Unknown action: {action}"
    
    
    # ========================================================================
    # BUSINESS RULE VALIDATION
    # ========================================================================
    
    def validate_journal_entry(
        self,
        entry_data: Dict,
        lines_data: List[Dict]
    ) -> ValidationResult:
        """
        Validate journal entry before creation.
        
        Checks:
        - Rule 1: project_id is present
        - Rule 3: Entry is balanced (debits = credits)
        - Rule 8: Project is not closed
        - Rule 9: Budget warning (soft)
        
        Args:
            entry_data: Dict with entry fields (project_id, entry_date, etc.)
            lines_data: List of dicts with line fields (account_code, amount, debit_credit)
            
        Returns:
            ValidationResult with valid=True/False and messages
        """
        from models import Project
        
        # Rule 1: project_id mandatory
        if not entry_data.get('project_id'):
            return ValidationResult(
                valid=False,
                message="Cannot create journal entry without project_id. Every journal entry must be linked to a project.",
                rule_id="RULE_1"
            )
        
        project_id = entry_data['project_id']
        project = self.db.query(Project).get(project_id)
        
        if not project:
            return ValidationResult(
                valid=False,
                message=f"Project {project_id} not found. Please select a valid project.",
                rule_id="RULE_1"
            )
        
        # Rule 8: Project must not be closed
        project_state = self.get_project_state(project_id)
        if project_state == ProjectState.CLOSED:
            return ValidationResult(
                valid=False,
                message=f"Cannot create journal entry for closed project '{project.project_name}'. Please reopen project or use a different project.",
                rule_id="RULE_8"
            )
        
        # Rule 3: Entry must be balanced
        total_debits = sum(
            line['amount'] for line in lines_data 
            if line.get('debit_credit') == 'D'
        )
        
        total_credits = sum(
            line['amount'] for line in lines_data 
            if line.get('debit_credit') == 'C'
        )
        
        if abs(total_debits - total_credits) > 0.01:  # Allow for rounding
            return ValidationResult(
                valid=False,
                message=f"Journal entry must be balanced. Debits: {total_debits:.2f} LYD, Credits: {total_credits:.2f} LYD. Difference: {abs(total_debits - total_credits):.2f} LYD.",
                rule_id="RULE_3"
            )
        
        # Rule 9: Budget warning (soft - doesn't block)
        warnings = []
        budget_status = self.check_budget_status(project_id)
        
        if budget_status['percent'] > 90:
            warnings.append(
                f"⚠️ Warning: Project '{project.project_name}' has used {budget_status['percent']:.1f}% of budget. "
                f"Budget: {budget_status['budget']:,.2f} LYD, Spent: {budget_status['spent']:,.2f} LYD, "
                f"Remaining: {budget_status['remaining']:,.2f} LYD."
            )
        
        return ValidationResult(
            valid=True,
            message="Journal entry validation passed",
            warnings=warnings
        )
    
    
    def validate_employee_assignment(
        self,
        assignment_data: Dict
    ) -> ValidationResult:
        """
        Validate employee assignment before creation.
        
        Checks:
        - Rule 1: project_id is present
        - Rule 5: Employee allocation does not exceed 100%
        - Rule 8: Project is not closed
        
        Args:
            assignment_data: Dict with assignment fields
            
        Returns:
            ValidationResult
        """
        from models import Project, Employee, EmployeeAssignment
        
        # Rule 1: project_id mandatory
        if not assignment_data.get('project_id'):
            return ValidationResult(
                valid=False,
                message="Cannot create employee assignment without project_id.",
                rule_id="RULE_1"
            )
        
        project_id = assignment_data['project_id']
        project = self.db.query(Project).get(project_id)
        
        if not project:
            return ValidationResult(
                valid=False,
                message=f"Project {project_id} not found.",
                rule_id="RULE_1"
            )
        
        # Rule 8: Project must not be closed
        project_state = self.get_project_state(project_id)
        if project_state == ProjectState.CLOSED:
            return ValidationResult(
                valid=False,
                message=f"Cannot assign employees to closed project '{project.project_name}'.",
                rule_id="RULE_8"
            )
        
        # Rule 5: Check employee allocation limit
        employee_id = assignment_data.get('employee_id')
        new_allocation = assignment_data.get('allocation_percentage', 0)
        
        if employee_id:
            # Calculate current total allocation (only ACTIVE assignments)
            current_total = self.db.query(
                func.sum(EmployeeAssignment.allocation_percentage)
            ).filter(
                EmployeeAssignment.employee_id == employee_id,
                EmployeeAssignment.approved_by.isnot(None),
                or_(
                    EmployeeAssignment.end_date.is_(None),
                    EmployeeAssignment.end_date > date.today()
                )
            ).scalar() or 0
            
            if current_total + new_allocation > 100:
                employee = self.db.query(Employee).get(employee_id)
                return ValidationResult(
                    valid=False,
                    message=(
                        f"Employee '{employee.full_name}' is currently allocated at {current_total}%. "
                        f"Adding {new_allocation}% would exceed 100% limit (Rule 5: Allocation Limit). "
                        f"Available capacity: {100 - current_total}%."
                    ),
                    rule_id="RULE_5"
                )
        
        return ValidationResult(
            valid=True,
            message="Employee assignment validation passed"
        )
    
    
    def validate_gis_asset(
        self,
        asset_data: Dict
    ) -> ValidationResult:
        """
        Validate GIS asset before upload.
        
        Checks:
        - Rule 1: project_id is present
        - Rule 4: Asset is within 50km of project
        - Rule 6: Asset is within Libya bounds
        - Rule 8: Project is not closed
        
        Args:
            asset_data: Dict with asset fields (project_id, geometry, etc.)
            
        Returns:
            ValidationResult
        """
        from models import Project
        from sqlalchemy import func
        
        # Rule 1: project_id mandatory
        if not asset_data.get('project_id'):
            return ValidationResult(
                valid=False,
                message="Cannot upload GIS asset without project_id.",
                rule_id="RULE_1"
            )
        
        project_id = asset_data['project_id']
        project = self.db.query(Project).get(project_id)
        
        if not project:
            return ValidationResult(
                valid=False,
                message=f"Project {project_id} not found.",
                rule_id="RULE_1"
            )
        
        # Rule 8: Project must not be closed
        project_state = self.get_project_state(project_id)
        if project_state == ProjectState.CLOSED:
            return ValidationResult(
                valid=False,
                message=f"Cannot upload assets to closed project '{project.project_name}'.",
                rule_id="RULE_8"
            )
        
        # Rule 6: Check if within Libya bounds (14°N-33°N, 9°E-25°E)
        # Assuming asset_data has 'latitude' and 'longitude'
        lat = asset_data.get('latitude')
        lon = asset_data.get('longitude')
        
        if lat and lon:
            if not (14 <= lat <= 33 and 9 <= lon <= 25):
                return ValidationResult(
                    valid=False,
                    message=(
                        f"Asset location ({lat:.4f}°N, {lon:.4f}°E) is outside Libya bounds. "
                        f"Valid range: 14°N-33°N, 9°E-25°E (Rule 6: Libya Bounds)."
                    ),
                    rule_id="RULE_6"
                )
            
            # Rule 4: Check distance from project (50km limit)
            # Calculate using PostGIS ST_Distance
            project_point = func.ST_SetSRID(
                func.ST_MakePoint(project.location_longitude, project.location_latitude),
                4326
            )
            asset_point = func.ST_SetSRID(
                func.ST_MakePoint(lon, lat),
                4326
            )
            
            # Distance in meters
            distance_m = self.db.query(
                func.ST_Distance(
                    func.cast(project_point, Geography),
                    func.cast(asset_point, Geography)
                )
            ).scalar()
            
            distance_km = distance_m / 1000
            
            if distance_km > 50:
                return ValidationResult(
                    valid=False,
                    message=(
                        f"Asset location ({lat:.4f}°N, {lon:.4f}°E) is {distance_km:.1f}km from "
                        f"project location ({project.location_latitude:.4f}°N, {project.location_longitude:.4f}°E). "
                        f"Maximum allowed distance: 50km (Rule 4: Geographic Validation)."
                    ),
                    rule_id="RULE_4"
                )
        
        return ValidationResult(
            valid=True,
            message="GIS asset validation passed"
        )
    
    
    def check_budget_status(self, project_id: int) -> Dict:
        """
        Calculate project budget status.
        
        Returns dict with budget, spent, remaining, percent, warnings.
        This implements Rule 9 (Budget Warning).
        """
        from models import Project, JournalEntry, JournalEntryLine
        from sqlalchemy import func
        
        project = self.db.query(Project).get(project_id)
        if not project:
            return {}
        
        # Calculate total spending (expense accounts 5xxx, posted entries only)
        spent = self.db.query(
            func.sum(JournalEntryLine.amount)
        ).join(JournalEntry).filter(
            JournalEntry.project_id == project_id,
            JournalEntry.posted_at.isnot(None),  # Only posted
            JournalEntryLine.account_code.like('5%'),  # Expense accounts
            JournalEntryLine.debit_credit == 'D'  # Debits
        ).scalar() or 0
        
        remaining = project.budget - spent
        percent = (spent / project.budget * 100) if project.budget > 0 else 0
        
        warnings = []
        if percent > 100:
            warnings.append(f"🔴 CRITICAL: Project is {percent-100:.1f}% over budget")
        elif percent > 90:
            warnings.append(f"⚠️ WARNING: Project has used {percent:.1f}% of budget")
        elif percent > 75:
            warnings.append(f"⚠️ ALERT: Project has used {percent:.1f}% of budget")
        
        return {
            'budget': project.budget,
            'spent': spent,
            'remaining': remaining,
            'percent': percent,
            'warnings': warnings
        }
    
    
    # ========================================================================
    # HELPER METHODS
    # ========================================================================
    
    def get_allowed_actions(
        self,
        user: Any,
        entity_type: EntityType,
        entity_id: int
    ) -> List[Action]:
        """
        Get list of actions user can perform on entity in its current state.
        
        Useful for UI to show enabled/disabled buttons.
        
        Args:
            user: User object
            entity_type: Entity type
            entity_id: Entity ID
            
        Returns:
            List of allowed Action enums
        """
        allowed = []
        
        for action in Action:
            can_do, _ = self.can_user_perform_action(
                user=user,
                entity_type=entity_type,
                entity_id=entity_id,
                action=action
            )
            if can_do:
                allowed.append(action)
        
        return allowed
    
    
    def get_violation_reason(self, rule_id: str) -> str:
        """
        Get human-readable explanation for governance rule.
        
        Args:
            rule_id: Rule identifier (RULE_1, RULE_2, etc.)
            
        Returns:
            Detailed explanation string
        """
        reasons = {
            'RULE_1': (
                "Project-Centric Integrity: Every financial entry, employee assignment, "
                "and GIS asset MUST have a project_id. This ensures accountability and "
                "prevents orphan records."
            ),
            'RULE_2': (
                "Segregation of Duties: Creator cannot be approver. This prevents fraud "
                "and ensures independent oversight. Standard accounting best practice."
            ),
            'RULE_3': (
                "Balanced Journal Entries: Total debits MUST equal total credits. "
                "This is fundamental double-entry bookkeeping. Database trigger enforces this."
            ),
            'RULE_4': (
                "Geographic Validation: GIS assets must be within 50km of project location. "
                "This prevents misattribution of infrastructure and ensures spatial accuracy."
            ),
            'RULE_5': (
                "Employee Allocation Limit: Employee cannot be allocated >100% across all projects. "
                "Database CHECK constraint enforces this."
            ),
            'RULE_6': (
                "Libya Bounds Validation: All projects and GIS assets must be within Libya "
                "geographic bounds (14°N-33°N, 9°E-25°E). Database trigger enforces this."
            ),
            'RULE_7': (
                "Immutability After Posting: Once journal entry is POSTED, it cannot be modified. "
                "To correct errors, create a reversal entry. This maintains audit trail integrity."
            ),
            'RULE_8': (
                "Immutability After Project Closure: Once project is CLOSED, no new entities "
                "can be added. This locks historical records."
            ),
            'RULE_9': (
                "Budget Warning: System warns if project spending exceeds budget, but does NOT block. "
                "This is a soft rule to alert managers."
            ),
            'RULE_10': (
                "State-Based Permissions: Available actions depend on current state. "
                "For example, cannot approve an already-posted journal entry."
            ),
            'RULE_11': (
                "Role-Based Access: Users can only perform actions their role permits. "
                "For example, only Finance Managers can approve journal entries."
            ),
            'RULE_12': (
                "Read-Only Assistant: AI Assistant has SELECT-only database access. "
                "It cannot create, modify, or delete any records."
            )
        }
        
        return reasons.get(rule_id, "Unknown rule")


# ============================================================================
# USAGE EXAMPLES
# ============================================================================

if __name__ == '__main__':
    """
    Example usage of governance engine.
    
    This demonstrates how to integrate the engine into your FastAPI endpoints.
    """
    
    # Mock objects for demonstration
    class MockUser:
        def __init__(self, id: int, role: Role):
            self.id = id
            self.role = role
    
    class MockDBSession:
        def query(self, model):
            return self
        
        def get(self, id):
            # Mock entity with required attributes
            class MockEntity:
                def __init__(self):
                    self.id = id
                    self.created_by = 1
                    self.approved_by = None
                    self.posted_at = None
                    self.closed_at = None
                    self.deleted_at = None
                    self.project_id = 15
            return MockEntity()
    
    
    # Example 1: Check if Finance Manager can approve journal entry
    print("=" * 60)
    print("Example 1: Can Finance Manager approve journal entry?")
    print("=" * 60)
    
    engine = GovernanceEngine(MockDBSession())
    finance_manager = MockUser(id=2, role=Role.FINANCE_MANAGER)
    
    can_do, reason = engine.can_user_perform_action(
        user=finance_manager,
        entity_type=EntityType.JOURNAL_ENTRY,
        entity_id=237,
        action=Action.APPROVE
    )
    
    print(f"Result: {can_do}")
    print(f"Reason: {reason}")
    print()
    
    
    # Example 2: Check if Accountant can approve their own entry
    print("=" * 60)
    print("Example 2: Can Accountant approve their own entry?")
    print("=" * 60)
    
    accountant = MockUser(id=1, role=Role.ACCOUNTANT)
    
    can_do, reason = engine.can_user_perform_action(
        user=accountant,
        entity_type=EntityType.JOURNAL_ENTRY,
        entity_id=237,
        action=Action.APPROVE
    )
    
    print(f"Result: {can_do}")
    print(f"Reason: {reason}")
    print()
    
    
    # Example 3: Validate journal entry
    print("=" * 60)
    print("Example 3: Validate balanced journal entry")
    print("=" * 60)
    
    entry_data = {
        'project_id': 15,
        'entry_date': '2026-02-25',
        'description': 'Office supplies purchase'
    }
    
    lines_data = [
        {'account_code': '5100', 'amount': 1200, 'debit_credit': 'D'},  # Expense
        {'account_code': '1010', 'amount': 1200, 'debit_credit': 'C'}   # Cash
    ]
    
    result = engine.validate_journal_entry(entry_data, lines_data)
    print(f"Valid: {result.valid}")
    print(f"Message: {result.message}")
    if result.warnings:
        for warning in result.warnings:
            print(f"  {warning}")
    print()
    
    
    # Example 4: Get allowed actions for user
    print("=" * 60)
    print("Example 4: What can Finance Manager do with this entry?")
    print("=" * 60)
    
    allowed = engine.get_allowed_actions(
        user=finance_manager,
        entity_type=EntityType.JOURNAL_ENTRY,
        entity_id=237
    )
    
    print(f"Allowed actions: {[a.value for a in allowed]}")
    print()


# ============================================================================
# FASTAPI INTEGRATION EXAMPLE
# ============================================================================

"""
# main.py (FastAPI application)

from fastapi import FastAPI, HTTPException, Depends
from governance import GovernanceEngine, EntityType, Action

app = FastAPI()

def get_governance_engine(db: Session = Depends(get_db)):
    return GovernanceEngine(db)

@app.post("/api/erp/journal-entries/{entry_id}/approve")
async def approve_journal_entry(
    entry_id: int,
    current_user: User = Depends(get_current_user),
    engine: GovernanceEngine = Depends(get_governance_engine)
):
    '''Approve journal entry with governance checks.'''
    
    # Check permission
    can_approve, reason = engine.can_user_perform_action(
        user=current_user,
        entity_type=EntityType.JOURNAL_ENTRY,
        entity_id=entry_id,
        action=Action.APPROVE
    )
    
    if not can_approve:
        raise HTTPException(status_code=403, detail=reason)
    
    # Perform approval
    entry = db.query(JournalEntry).get(entry_id)
    entry.approved_by = current_user.id
    entry.approved_at = datetime.now()
    db.commit()
    
    return {
        "success": True,
        "message": "Journal entry approved",
        "new_state": engine.get_journal_entry_state(entry.id)
    }
"""
