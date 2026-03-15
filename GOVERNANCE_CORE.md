# ERP GOVERNANCE CORE (MVP)

**Version**: 1.0 EXECUTABLE  
**Date**: February 25, 2026  
**Purpose**: Minimum viable governance rules for immediate implementation  
**Scope**: 2-week executable sprint

---

## ⚡ EXECUTIVE SUMMARY

This document defines the **minimum** governance rules needed to safely operate the ERP system. Everything not listed here is **DEFERRED** to Phase 2.

**What This Enables**:
- ✅ Users can create projects, journal entries, employee assignments, GIS assets
- ✅ System enforces who can approve what
- ✅ AI Assistant can answer read-only questions
- ✅ Database constraints remain the ultimate enforcer

**What This Defers**:
- ❌ Complex approval workflows (multi-step)
- ❌ State persistence in database (states derived at runtime)
- ❌ Advanced anomaly detection
- ❌ Full audit trail system

---

## 📋 TABLE OF CONTENTS

1. [Core Roles (6)](#core-roles)
2. [Core Actions (4)](#core-actions)
3. [Non-Negotiable Rules (12)](#non-negotiable-rules)
4. [Derived States](#derived-states)
5. [Business Logic](#business-logic)
6. [Assistant Rules](#assistant-rules)
7. [Implementation Guide](#implementation-guide)

---

## 👥 CORE ROLES

### Role 1: EXECUTIVE
**Can Do**:
- View all data (system-wide)
- Close projects (final approval)
- Override restrictions (with justification)

**Cannot Do**:
- Create journal entries (conflict of interest)
- Approve their own actions

**Implementation**: `user.role = 'EXECUTIVE'`

---

### Role 2: FINANCE_MANAGER
**Can Do**:
- Approve journal entries (that they didn't create)
- Post entries to ledger
- Lock financial periods
- View financial data for all projects

**Cannot Do**:
- Approve entries they created
- Modify project budgets (requires EXECUTIVE)

**Implementation**: `user.role = 'FINANCE_MANAGER'`

---

### Role 3: PROJECT_MANAGER
**Can Do**:
- Create projects
- Modify projects they manage
- Approve employee assignments to their projects
- Request budget changes

**Cannot Do**:
- Approve their own budget changes
- Access other managers' projects (unless granted)

**Implementation**: `user.role = 'PROJECT_MANAGER' AND user.id IN project.managers`

---

### Role 4: ACCOUNTANT
**Can Do**:
- Create journal entries
- Modify entries in PENDING state
- Delete entries in PENDING state

**Cannot Do**:
- Approve journal entries
- Post to ledger
- Modify budget

**Implementation**: `user.role = 'ACCOUNTANT'`

---

### Role 5: GIS_MANAGER
**Can Do**:
- Validate uploaded GIS assets
- Approve publication to public portal
- Modify asset metadata

**Cannot Do**:
- Upload assets (GIS Officers do this)
- Modify project boundaries

**Implementation**: `user.role = 'GIS_MANAGER'`

---

### Role 6: EMPLOYEE (Default)
**Can Do**:
- View projects they're assigned to
- View their own timesheets
- Upload GIS assets (if designated GIS Officer)

**Cannot Do**:
- Create financial entries
- Approve anything
- View other projects

**Implementation**: `user.role = 'EMPLOYEE'` (default fallback)

---

## ⚙️ CORE ACTIONS

### Action 1: CREATE
**Entities**: Project, Journal Entry, Employee Assignment, GIS Asset

**General Rule**: Anyone with the appropriate role can CREATE, but creation doesn't mean approval.

**Examples**:
- PROJECT_MANAGER creates Project → State: DRAFT
- ACCOUNTANT creates Journal Entry → State: PENDING
- GIS Officer uploads asset → State: UPLOADED

---

### Action 2: APPROVE
**Entities**: Project, Journal Entry, Employee Assignment, GIS Asset

**General Rule**: Cannot approve what you created (segregation of duties).

**Examples**:
- EXECUTIVE approves Project (DRAFT → ACTIVE)
- FINANCE_MANAGER approves Journal Entry (PENDING → APPROVED)
- PROJECT_MANAGER approves Employee Assignment (PROPOSED → ACTIVE)
- GIS_MANAGER approves Asset (UPLOADED → VALIDATED)

---

### Action 3: POST
**Entities**: Journal Entry

**Rule**: Only FINANCE_MANAGER can post APPROVED entries to ledger.

**Effect**: Entry becomes read-only, affects project budget calculations.

---

### Action 4: CLOSE
**Entities**: Project, Financial Period

**Rule**: 
- Project: Requires EXECUTIVE approval
- Financial Period: Requires FINANCE_MANAGER

**Effect**: Locked, read-only, historical record.

---

## 🔒 NON-NEGOTIABLE RULES

### Rule 1: Project-Centric Integrity ✅ DATABASE ENFORCED
**Statement**: Every financial entry, employee assignment, and GIS asset MUST have a project_id.

**Enforcement**: 
- Database: Foreign key constraint
- Application: Check before INSERT

**Code**:
```python
if entity.project_id is None:
    raise ValidationError("project_id is required")
```

**Violation Message**: "Cannot create [entity]. Every [entity] must be linked to a project. Please select a project."

---

### Rule 2: Segregation of Duties
**Statement**: Creator cannot be approver.

**Enforcement**: Application-level only

**Code**:
```python
if action == 'APPROVE' and entity.created_by == current_user.id:
    raise AuthorizationError("Cannot approve your own work")
```

**Violation Message**: "You cannot approve this [entity] because you created it. Please ask [appropriate role] to review."

---

### Rule 3: Balanced Journal Entries ✅ DATABASE ENFORCED
**Statement**: Total debits MUST equal total credits.

**Enforcement**: 
- Database: Deferred constraint trigger
- Application: Pre-validation before INSERT

**Code**:
```python
total_debits = sum(line.amount for line in lines if line.debit_credit == 'D')
total_credits = sum(line.amount for line in lines if line.debit_credit == 'C')
if total_debits != total_credits:
    raise ValidationError(f"Entry is unbalanced. Debits: {total_debits}, Credits: {total_credits}")
```

**Violation Message**: "Journal entry must be balanced. Debits: [X] LYD, Credits: [Y] LYD. Difference: [Z] LYD."

---

### Rule 4: Geographic Validation ✅ DATABASE ENFORCED
**Statement**: GIS assets must be within 50km of project location.

**Enforcement**: 
- Database: Trigger validates distance
- Application: Pre-check before upload

**Code**:
```python
distance_km = calculate_distance(asset.geometry, project.location)
if distance_km > 50:
    raise ValidationError(f"Asset is {distance_km:.1f}km from project. Maximum: 50km")
```

**Violation Message**: "Asset location ([lat], [lon]) is [X]km from project location. Maximum allowed distance: 50km."

---

### Rule 5: Employee Allocation Limit ✅ DATABASE ENFORCED
**Statement**: Employee cannot be allocated >100% across all projects.

**Enforcement**: 
- Database: CHECK constraint
- Application: Pre-calculate before INSERT

**Code**:
```python
current_total = sum(assignment.allocation_percentage 
                   for assignment in employee.active_assignments)
if current_total + new_assignment.allocation_percentage > 100:
    raise ValidationError(f"Employee is at {current_total}% allocation. Cannot add {new_assignment.allocation_percentage}%")
```

**Violation Message**: "Employee [name] is currently allocated at [X]%. Adding [Y]% would exceed 100% limit."

---

### Rule 6: Libya Bounds Validation ✅ DATABASE ENFORCED
**Statement**: All projects and GIS assets must be within Libya geographic bounds (14°N-33°N, 9°E-25°E).

**Enforcement**: Database trigger

**Code**:
```python
if not (14 <= lat <= 33 and 9 <= lon <= 25):
    raise ValidationError(f"Location ({lat}, {lon}) is outside Libya bounds")
```

**Violation Message**: "Location ([lat], [lon]) is outside Libya. Valid range: 14°N-33°N, 9°E-25°E."

---

### Rule 7: Immutability After Posting
**Statement**: Once journal entry is POSTED, it cannot be modified.

**Enforcement**: Application-level

**Code**:
```python
if entity.state == 'POSTED' and action in ['UPDATE', 'DELETE']:
    raise AuthorizationError("Cannot modify posted journal entry")
```

**Violation Message**: "This journal entry is posted to the ledger and cannot be modified. To correct errors, create a reversal entry."

---

### Rule 8: Immutability After Project Closure
**Statement**: Once project is CLOSED, no new entities can be added.

**Enforcement**: Application-level

**Code**:
```python
if project.state == 'CLOSED':
    raise ValidationError("Cannot add entries to closed project")
```

**Violation Message**: "Project '[name]' is closed. Cannot add new [entities]. Please reopen project or use a different project."

---

### Rule 9: Budget Warning (Soft Rule)
**Statement**: System warns if project spending exceeds budget, but does NOT block.

**Enforcement**: Application-level warning only

**Code**:
```python
spent = calculate_project_spending(project_id)
if spent > project.budget:
    warnings.append(f"⚠️ Project is over budget. Budget: {project.budget}, Spent: {spent}")
```

**Violation Message**: "⚠️ Warning: This entry will bring project spending to [X] LYD, exceeding budget of [Y] LYD by [Z] LYD."

---

### Rule 10: State-Based Permissions
**Statement**: Available actions depend on current state.

**Enforcement**: Application-level

**Code**:
```python
allowed_actions = get_actions_for_state(entity.state, user.role)
if action not in allowed_actions:
    raise AuthorizationError(f"Action '{action}' not allowed in state '{entity.state}'")
```

**Violation Message**: "Cannot [action] this [entity] while in [state] state. Allowed actions: [list]."

---

### Rule 11: Role-Based Access
**Statement**: Users can only perform actions their role permits.

**Enforcement**: Application-level

**Code**:
```python
if not has_permission(user.role, entity_type, action):
    raise AuthorizationError(f"Role '{user.role}' cannot perform '{action}' on '{entity_type}'")
```

**Violation Message**: "Your role ([role]) does not have permission to [action] [entity]. Please contact [appropriate role]."

---

### Rule 12: Read-Only Assistant
**Statement**: AI Assistant has SELECT-only database access.

**Enforcement**: Database-level permissions

**Code**:
```sql
GRANT SELECT ON ALL TABLES IN SCHEMA core_erp, finance_erp, hr_erp, gis_data TO erp_assistant;
REVOKE INSERT, UPDATE, DELETE ON ALL TABLES FROM erp_assistant;
```

**Violation Message**: (Should never occur) "Assistant cannot modify data. Please use the ERP interface to make changes."

---

## 📊 DERIVED STATES

**Key Principle**: States are **calculated at runtime** from existing data, NOT stored in database.

### Project State Derivation

```python
def get_project_state(project_id: int) -> str:
    """Derive project state from data."""
    project = db.query(Project).get(project_id)
    
    # Check explicit closure
    if project.closed_at is not None:
        return 'CLOSED'
    
    # Check if active (has budget, dates set, approved)
    if project.approved_by is not None:
        return 'ACTIVE'
    
    # Default: still in draft
    return 'DRAFT'
```

**Indicators**:
- `DRAFT`: `approved_by IS NULL AND closed_at IS NULL`
- `ACTIVE`: `approved_by IS NOT NULL AND closed_at IS NULL`
- `CLOSED`: `closed_at IS NOT NULL`

---

### Journal Entry State Derivation

```python
def get_journal_entry_state(entry_id: int) -> str:
    """Derive journal entry state from data."""
    entry = db.query(JournalEntry).get(entry_id)
    
    # Check if deleted (soft delete)
    if entry.deleted_at is not None:
        return 'DELETED'
    
    # Check if posted to ledger
    if entry.posted_at is not None:
        return 'POSTED'
    
    # Check if approved
    if entry.approved_by is not None:
        return 'APPROVED'
    
    # Default: pending approval
    return 'PENDING'
```

**Indicators**:
- `PENDING`: `approved_by IS NULL AND posted_at IS NULL AND deleted_at IS NULL`
- `APPROVED`: `approved_by IS NOT NULL AND posted_at IS NULL`
- `POSTED`: `posted_at IS NOT NULL AND deleted_at IS NULL`
- `DELETED`: `deleted_at IS NOT NULL`

---

### Employee Assignment State Derivation

```python
def get_assignment_state(assignment_id: int) -> str:
    """Derive assignment state from data."""
    assignment = db.query(EmployeeAssignment).get(assignment_id)
    
    # Check if ended
    if assignment.end_date is not None and assignment.end_date <= date.today():
        return 'COMPLETED'
    
    # Check if started
    if assignment.approved_by is not None:
        return 'ACTIVE'
    
    # Default: proposed
    return 'PROPOSED'
```

**Indicators**:
- `PROPOSED`: `approved_by IS NULL`
- `ACTIVE`: `approved_by IS NOT NULL AND (end_date IS NULL OR end_date > CURRENT_DATE)`
- `COMPLETED`: `end_date IS NOT NULL AND end_date <= CURRENT_DATE`

---

### GIS Asset State Derivation

```python
def get_gis_asset_state(asset_id: int) -> str:
    """Derive GIS asset state from data."""
    asset = db.query(GISAsset).get(asset_id)
    
    # Check if finalized (project closed)
    project = asset.project
    if project.closed_at is not None:
        return 'FINALIZED'
    
    # Check if published
    if asset.published_at is not None:
        return 'PUBLISHED'
    
    # Check if validated
    if asset.validated_by is not None:
        return 'VALIDATED'
    
    # Default: uploaded
    return 'UPLOADED'
```

**Indicators**:
- `UPLOADED`: `validated_by IS NULL AND published_at IS NULL`
- `VALIDATED`: `validated_by IS NOT NULL AND published_at IS NULL`
- `PUBLISHED`: `published_at IS NOT NULL AND project.closed_at IS NULL`
- `FINALIZED`: `project.closed_at IS NOT NULL`

---

## 💼 BUSINESS LOGIC

### Logic 1: Can User Approve Journal Entry?

```python
def can_approve_journal_entry(user: User, entry: JournalEntry) -> tuple[bool, str]:
    """Check if user can approve journal entry."""
    
    # Rule 1: Must be FINANCE_MANAGER
    if user.role != 'FINANCE_MANAGER':
        return False, "Only Finance Managers can approve journal entries"
    
    # Rule 2: Cannot approve your own entry
    if entry.created_by == user.id:
        return False, "Cannot approve your own journal entry (segregation of duties)"
    
    # Rule 3: Entry must be in PENDING state
    state = get_journal_entry_state(entry.id)
    if state != 'PENDING':
        return False, f"Cannot approve entry in {state} state. Must be PENDING."
    
    # Rule 4: Project must be ACTIVE
    project_state = get_project_state(entry.project_id)
    if project_state != 'ACTIVE':
        return False, f"Cannot approve entries for {project_state} projects. Project must be ACTIVE."
    
    return True, "Approval allowed"
```

---

### Logic 2: Can User Close Project?

```python
def can_close_project(user: User, project: Project) -> tuple[bool, str]:
    """Check if user can close project."""
    
    # Rule 1: Must be EXECUTIVE
    if user.role != 'EXECUTIVE':
        return False, "Only Executives can close projects"
    
    # Rule 2: Project must be ACTIVE
    state = get_project_state(project.id)
    if state != 'ACTIVE':
        return False, f"Cannot close project in {state} state. Must be ACTIVE."
    
    # Rule 3: All journal entries must be posted or approved
    pending_entries = db.query(JournalEntry).filter(
        JournalEntry.project_id == project.id,
        JournalEntry.approved_by.is_(None),
        JournalEntry.deleted_at.is_(None)
    ).count()
    
    if pending_entries > 0:
        return False, f"Cannot close project with {pending_entries} pending journal entries. All entries must be approved."
    
    return True, "Closure allowed"
```

---

### Logic 3: Can User Delete Project?

```python
def can_delete_project(user: User, project: Project) -> tuple[bool, str]:
    """Check if user can delete project."""
    
    # Rule 1: Must be EXECUTIVE
    if user.role != 'EXECUTIVE':
        return False, "Only Executives can delete projects"
    
    # Rule 2: Project must be DRAFT (not yet approved)
    state = get_project_state(project.id)
    if state != 'DRAFT':
        return False, f"Cannot delete {state} projects. Can only delete DRAFT projects. Use CLOSE instead."
    
    # Rule 3: Check for dependencies
    journal_count = db.query(JournalEntry).filter(JournalEntry.project_id == project.id).count()
    assignment_count = db.query(EmployeeAssignment).filter(EmployeeAssignment.project_id == project.id).count()
    asset_count = db.query(GISAsset).filter(GISAsset.project_id == project.id).count()
    
    if journal_count + assignment_count + asset_count > 0:
        return False, f"Cannot delete project with dependencies: {journal_count} entries, {assignment_count} assignments, {asset_count} assets"
    
    return True, "Deletion allowed"
```

---

### Logic 4: Budget Overspending Check (Warning Only)

```python
def check_budget_status(project_id: int) -> dict:
    """Calculate budget status and return warnings."""
    
    project = db.query(Project).get(project_id)
    
    # Calculate total spending (expense accounts only: 5xxx)
    spent = db.query(func.sum(JournalEntryLine.amount)).join(JournalEntry).filter(
        JournalEntry.project_id == project_id,
        JournalEntry.posted_at.isnot(None),  # Only posted entries
        JournalEntryLine.account_code.like('5%'),  # Expense accounts
        JournalEntryLine.debit_credit == 'D'  # Debits
    ).scalar() or 0
    
    remaining = project.budget - spent
    percent = (spent / project.budget * 100) if project.budget > 0 else 0
    
    result = {
        'budget': project.budget,
        'spent': spent,
        'remaining': remaining,
        'percent': percent,
        'warnings': []
    }
    
    # Generate warnings
    if percent > 100:
        result['warnings'].append(f"⚠️ CRITICAL: Project is {percent-100:.1f}% over budget")
    elif percent > 90:
        result['warnings'].append(f"⚠️ WARNING: Project has used {percent:.1f}% of budget")
    elif percent > 75:
        result['warnings'].append(f"⚠️ ALERT: Project has used {percent:.1f}% of budget")
    
    return result
```

---

## 🤖 ASSISTANT RULES

### Assistant Principle 1: Read-Only Access
**Implementation**:
```python
# Database user 'erp_assistant' has SELECT only
# Application validates all assistant queries before execution

def execute_assistant_query(sql: str) -> Result:
    """Execute assistant query with safety checks."""
    
    # Block mutation keywords
    forbidden = ['INSERT', 'UPDATE', 'DELETE', 'DROP', 'ALTER', 'TRUNCATE']
    sql_upper = sql.upper()
    
    for keyword in forbidden:
        if keyword in sql_upper:
            raise SecurityError(f"Assistant cannot execute {keyword} operations")
    
    # Execute with read-only user
    return db.execute_as_user('erp_assistant', sql)
```

---

### Assistant Principle 2: Governance Citation
**Rule**: Every assistant answer must cite the source rule.

**Example**:
```
Q: "Why can't I approve this journal entry?"
A: "You cannot approve Journal Entry #237 because you created it. 

📋 Governance Rule: Segregation of Duties (Rule 2)
'Creator cannot be approver'

✅ Next Step: Ask Finance Manager Layla to review and approve."
```

---

### Assistant Principle 3: Proactive Warnings
**Rule**: Assistant can identify issues but cannot fix them.

**Example**:
```
⚠️ Proactive Alert:

Project "Tripoli Schools" (ID: 15) has spent 96% of budget but only 15% through timeline.

📊 Analysis:
- Budget: 5,000,000 LYD
- Spent: 4,800,000 LYD
- Timeline: 15% complete

🚨 Recommendation: Review spending with Finance Manager

💡 I can help you:
- Generate detailed spending report
- Identify top expenses
- Compare to similar projects

I cannot:
- Modify budget
- Approve entries
- Change project state
```

---

## 🛠️ IMPLEMENTATION GUIDE

### Step 1: Database Extensions (No Schema Changes)

Add tracking columns to existing tables (if not already present):

```sql
-- Projects table
ALTER TABLE core_erp.projects ADD COLUMN IF NOT EXISTS approved_by INTEGER REFERENCES users(id);
ALTER TABLE core_erp.projects ADD COLUMN IF NOT EXISTS approved_at TIMESTAMP;
ALTER TABLE core_erp.projects ADD COLUMN IF NOT EXISTS closed_at TIMESTAMP;

-- Journal Entries table
ALTER TABLE finance_erp.journal_entries ADD COLUMN IF NOT EXISTS approved_by INTEGER REFERENCES users(id);
ALTER TABLE finance_erp.journal_entries ADD COLUMN IF NOT EXISTS approved_at TIMESTAMP;
ALTER TABLE finance_erp.journal_entries ADD COLUMN IF NOT EXISTS posted_at TIMESTAMP;
ALTER TABLE finance_erp.journal_entries ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMP;

-- Employee Assignments table
ALTER TABLE hr_erp.employee_assignments ADD COLUMN IF NOT EXISTS approved_by INTEGER REFERENCES users(id);
ALTER TABLE hr_erp.employee_assignments ADD COLUMN IF NOT EXISTS approved_at TIMESTAMP;

-- GIS Assets table
ALTER TABLE gis_data.gis_assets ADD COLUMN IF NOT EXISTS validated_by INTEGER REFERENCES users(id);
ALTER TABLE gis_data.gis_assets ADD COLUMN IF NOT EXISTS validated_at TIMESTAMP;
ALTER TABLE gis_data.gis_assets ADD COLUMN IF NOT EXISTS published_at TIMESTAMP;
```

**Key Point**: These are timestamps/user IDs, NOT state enums. States are derived from these.

---

### Step 2: Create Governance Engine (Python)

See `EXECUTABLE_RULES.py` for full implementation.

**Core Functions**:
1. `get_entity_state(entity_type, entity_id)` - Derive state from data
2. `can_user_perform_action(user, entity, action)` - Permission check
3. `validate_business_rules(entity, action, context)` - Business logic validation
4. `get_violation_reason(rule_id)` - Human-readable error messages

---

### Step 3: Create Assistant Query Layer

See `ASSISTANT_QUERY_MAP.md` for full mapping.

**Core Components**:
1. Question parser (map natural language to query)
2. Safety validator (block mutations)
3. Query executor (as read-only user)
4. Response formatter (with governance citations)

---

### Step 4: Integrate into API

```python
# FastAPI endpoint example
@app.post("/api/erp/journal-entries/{entry_id}/approve")
async def approve_journal_entry(
    entry_id: int,
    current_user: User = Depends(get_current_user)
):
    """Approve journal entry with governance checks."""
    
    entry = db.query(JournalEntry).get(entry_id)
    
    # Governance check
    can_approve, reason = can_approve_journal_entry(current_user, entry)
    if not can_approve:
        raise HTTPException(status_code=403, detail=reason)
    
    # Perform approval
    entry.approved_by = current_user.id
    entry.approved_at = datetime.now()
    db.commit()
    
    return {
        "success": True,
        "message": "Journal entry approved",
        "new_state": get_journal_entry_state(entry.id)
    }
```

---

### Step 5: Test with Scenarios

See `GOVERNANCE_SCENARIOS.md` for 10 real test cases.

Run each scenario and verify:
1. ✅ Correct decision (allow/block)
2. ✅ Correct rule applied
3. ✅ Clear explanation returned
4. ✅ Database consistency maintained

---

## 📏 SCOPE BOUNDARIES

### ✅ IN SCOPE (MVP)
- 6 roles with clear permissions
- 4 core actions (create, approve, post, close)
- 12 non-negotiable rules
- State derivation (no state storage)
- Basic assistant queries
- Simple approval workflows

### ❌ OUT OF SCOPE (Phase 2)
- Multi-step approval workflows
- Advanced anomaly detection
- Comprehensive audit trail
- Row-level security
- Complex state machines
- UI components
- Email notifications
- Scheduled jobs

---

## 🎯 SUCCESS METRICS

### Technical Metrics
- ✅ All 12 rules enforced by code
- ✅ States derived correctly from data
- ✅ Assistant queries execute safely
- ✅ No database schema changes needed
- ✅ Implementation time: <2 weeks

### Business Metrics
- ✅ Users can create and approve entities
- ✅ Segregation of duties enforced
- ✅ Database constraints respected
- ✅ Clear error messages provided
- ✅ Assistant answers questions accurately

---

## 📞 QUICK REFERENCE

### Role Permission Matrix

| Action | EXECUTIVE | FINANCE_MGR | PROJECT_MGR | ACCOUNTANT | GIS_MGR | EMPLOYEE |
|--------|-----------|-------------|-------------|------------|---------|----------|
| Create Project | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ |
| Approve Project | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| Close Project | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| Create Journal Entry | ❌ | ✅ | ❌ | ✅ | ❌ | ❌ |
| Approve Journal Entry | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ |
| Post to Ledger | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ |
| Create Assignment | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |
| Approve Assignment | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |
| Upload GIS Asset | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |
| Validate GIS Asset | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ |
| Publish GIS Asset | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ |

---

### State Transition Quick Reference

**Project**:
- `DRAFT` → (approve) → `ACTIVE` → (close) → `CLOSED`

**Journal Entry**:
- `PENDING` → (approve) → `APPROVED` → (post) → `POSTED`

**Employee Assignment**:
- `PROPOSED` → (approve) → `ACTIVE` → (end date reached) → `COMPLETED`

**GIS Asset**:
- `UPLOADED` → (validate) → `VALIDATED` → (publish) → `PUBLISHED` → (project closes) → `FINALIZED`

---

### Common Error Messages

| Error | Rule | Solution |
|-------|------|----------|
| "project_id is required" | Rule 1 | Select a project before saving |
| "Cannot approve your own work" | Rule 2 | Ask appropriate manager to approve |
| "Entry is unbalanced" | Rule 3 | Adjust amounts so debits = credits |
| "Asset is 75km from project" | Rule 4 | Check coordinates or use different project |
| "Employee allocated at 85%, cannot add 30%" | Rule 5 | Reduce allocation on other projects |
| "Location outside Libya bounds" | Rule 6 | Verify coordinates are correct |
| "Cannot modify posted entry" | Rule 7 | Create reversal entry instead |
| "Cannot add to closed project" | Rule 8 | Reopen project or use different project |

---

## 🚀 GO-LIVE CHECKLIST

Before deploying governance MVP:

### Technical Readiness
- [ ] Database tracking columns added (approved_by, approved_at, etc.)
- [ ] Governance engine code written and tested
- [ ] Assistant query layer implemented
- [ ] API endpoints updated with governance checks
- [ ] All 10 scenarios pass tests

### Operational Readiness
- [ ] 6 roles defined in user management system
- [ ] Users assigned to appropriate roles
- [ ] Training materials prepared (quick reference guide)
- [ ] Error messages reviewed for clarity

### Data Readiness
- [ ] Existing data audited for orphan records
- [ ] Projects have `project_id` assigned
- [ ] Database constraints verified working
- [ ] Backup completed before deployment

### Stakeholder Readiness
- [ ] Executive approval obtained
- [ ] Finance Manager trained
- [ ] Project Managers briefed
- [ ] Support team ready for questions

---

**Document Status**: ✅ READY FOR IMPLEMENTATION  
**Estimated Implementation Time**: 10-14 days  
**Dependencies**: ERP Core (database) must be deployed first  
**Next Document**: EXECUTABLE_RULES.py (actual code implementation)

---

END OF GOVERNANCE CORE
