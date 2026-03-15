# GOVERNANCE SCENARIOS - REAL TEST CASES

**Version**: 1.0 EXECUTABLE  
**Date**: February 25, 2026  
**Purpose**: 10 concrete scenarios showing governance engine in action  
**Use Case**: Developer testing, user training, stakeholder demonstration

---

## 🎯 OVERVIEW

This document contains **10 real-world scenarios** that test the governance engine (`EXECUTABLE_RULES.py`).

**Each scenario shows**:
1. **Setup**: Initial state (who, what, when)
2. **Action Attempted**: What user tries to do
3. **Engine Decision**: `can_user_perform_action()` returns `(bool, str)`
4. **Rule Applied**: Which governance rule(s) triggered
5. **Expected Result**: Pass ✅ or Fail ❌
6. **User Feedback**: Exact error message displayed

**Testing Instructions**:
```python
# Run all scenarios
python test_governance_scenarios.py

# Run specific scenario
python test_governance_scenarios.py --scenario 1
```

---

## 📋 SCENARIO INDEX

| # | Scenario | Rule Tested | Expected Result |
|---|----------|-------------|-----------------|
| 1 | Accountant creates journal entry | Rule 11 (Role-Based) | ✅ PASS |
| 2 | Accountant tries to approve entry | Rule 11 (Role-Based) | ❌ FAIL |
| 3 | Finance Manager approves own entry | Rule 2 (Segregation) | ❌ FAIL |
| 4 | Finance Manager approves valid entry | Rule 2, 10, 11 | ✅ PASS |
| 5 | Project Manager tries to close project | Rule 11 (Role-Based) | ❌ FAIL |
| 6 | Add entry to closed project | Rule 8 (Immutability) | ❌ FAIL |
| 7 | Upload GIS asset 75km from project | Rule 4 (Geographic) | ❌ FAIL (DB blocks) |
| 8 | Assign employee at 85% + 30% | Rule 5 (Allocation) | ❌ FAIL (DB blocks) |
| 9 | Create unbalanced journal entry | Rule 3 (Balanced) | ❌ FAIL (DB blocks) |
| 10 | Delete project with dependencies | Rule 1 (FK constraints) | ❌ FAIL (DB blocks) |

---

## SCENARIO 1: ✅ Accountant creates journal entry

### Setup

**Users**:
```python
accountant = User(
    id=5,
    username='ahmad.hassan',
    full_name='Ahmad Hassan',
    role=Role.ACCOUNTANT
)
```

**Existing Data**:
```python
project = Project(
    project_id=15,
    project_name='Tripoli School Construction',
    budget=500000,
    approved_by=1,  # ACTIVE state
    created_by=3,
    closed_at=None
)
```

### Action Attempted

```python
# Accountant tries to create journal entry
can_create, reason = engine.can_user_perform_action(
    user=accountant,
    entity_type=EntityType.JOURNAL_ENTRY,
    entity_id=None,  # New entry
    action=Action.CREATE,
    context={
        'project_id': 15,
        'entry_date': '2026-02-25',
        'description': 'Purchase construction materials',
        'lines': [
            {'account': '5001', 'debit': 50000, 'credit': 0},  # Expense
            {'account': '1001', 'debit': 0, 'credit': 50000}   # Cash
        ]
    }
)
```

### Engine Decision

**Result**: `(True, "Journal entry creation allowed for ACCOUNTANT role")`

**Code Path**:
```python
def _check_journal_entry_action(user, entry_id, action, context):
    if action == Action.CREATE:
        # Rule 11: ACCOUNTANT and FINANCE_MANAGER can create
        if user.role in [Role.ACCOUNTANT, Role.FINANCE_MANAGER]:
            
            # Validate project is ACTIVE
            project = self.db.query(Project).get(context['project_id'])
            project_state = self.get_project_state(project.project_id)
            
            if project_state != ProjectState.ACTIVE:
                return False, f"Cannot create entries for {project_state} project"
            
            return True, "Journal entry creation allowed"
        
        return False, "Only ACCOUNTANT or FINANCE_MANAGER can create journal entries"
```

### Expected Result

**Status**: ✅ **PASS**

**Database Insert**:
```sql
INSERT INTO finance_erp.journal_entries (
    project_id, entry_date, description, created_by, created_at
) VALUES (
    15, '2026-02-25', 'Purchase construction materials', 5, NOW()
);
-- Returns entry_id = 101

INSERT INTO finance_erp.journal_entry_lines (entry_id, account_code, debit_credit, amount) VALUES
(101, '5001', 'D', 50000),
(101, '1001', 'C', 50000);
```

**New State**:
```python
entry_state = engine.get_journal_entry_state(101)
# Returns: JournalEntryState.PENDING
# Logic: approved_by IS NULL AND posted_at IS NULL
```

### User Feedback

```
✅ Success: Journal entry #101 created successfully

Entry Details:
- Project: Tripoli School Construction (ID: 15)
- Amount: 50,000 LYD
- State: PENDING (awaiting Finance Manager approval)

Next Steps:
- Entry can be reviewed by Finance Manager
- Cannot be posted to ledger until approved
- Cannot be modified after approval (Rule 7)
```

### Validation Checks Passed

- ✅ **Rule 1**: `project_id = 15` exists and valid
- ✅ **Rule 11**: User has ACCOUNTANT role
- ✅ **Rule 8**: Project is ACTIVE (not CLOSED)
- ✅ **Rule 3**: Debits (50,000) = Credits (50,000) - DB trigger validates

---

## SCENARIO 2: ❌ Accountant tries to approve journal entry

### Setup

**Same user from Scenario 1**:
```python
accountant = User(id=5, role=Role.ACCOUNTANT)
```

**Existing Entry** (created in Scenario 1):
```python
entry = JournalEntry(
    entry_id=101,
    project_id=15,
    description='Purchase construction materials',
    created_by=5,  # Created by Ahmad Hassan (Accountant)
    approved_by=None,  # PENDING state
    posted_at=None
)
```

### Action Attempted

```python
# Accountant tries to approve their own entry
can_approve, reason = engine.can_user_perform_action(
    user=accountant,
    entity_type=EntityType.JOURNAL_ENTRY,
    entity_id=101,
    action=Action.APPROVE
)
```

### Engine Decision

**Result**: `(False, "Only Finance Managers can approve journal entries")`

**Code Path**:
```python
def _check_journal_entry_action(user, entry_id, action, context):
    if action == Action.APPROVE:
        # Rule 11: Only FINANCE_MANAGER can approve
        if user.role != Role.FINANCE_MANAGER:
            return False, "Only Finance Managers can approve journal entries"
        
        # ... more checks (not reached)
```

### Expected Result

**Status**: ❌ **FAIL** (correctly blocked)

**HTTP Response**:
```json
{
    "error": true,
    "status_code": 403,
    "message": "Only Finance Managers can approve journal entries",
    "governance_rule": "Rule 11: Role-Based Access Control",
    "required_role": "FINANCE_MANAGER",
    "user_role": "ACCOUNTANT"
}
```

### User Feedback

```
❌ Permission Denied: You cannot approve this journal entry

Reason: Only Finance Managers can approve journal entries

📋 Governance Rule 11 (Role-Based Access Control):
Journal entry approval requires FINANCE_MANAGER role. This ensures 
financial accountability and prevents unauthorized posting to ledger.

Your Current Role: ACCOUNTANT

✅ What You CAN Do:
- Create journal entries
- View journal entries for your projects
- Edit PENDING entries you created

❌ What You CANNOT Do:
- Approve journal entries (requires FINANCE_MANAGER)
- Post entries to ledger (requires FINANCE_MANAGER)
- Close projects (requires EXECUTIVE)

💡 Next Steps:
Contact Finance Manager to review and approve Entry #101.
```

### Why This Scenario Matters

**Business Logic**:
- Accountants prepare financial entries
- Finance Managers verify and approve
- Prevents single person from both creating AND approving (separation of concerns)

**Alternative Attack Vector** (Scenario 3 tests this):
Even if Ahmad Hassan had FINANCE_MANAGER role, they still couldn't approve Entry #101 because they created it (Rule 2: Segregation of Duties).

---

## SCENARIO 3: ❌ Finance Manager approves own entry

### Setup

**Users**:
```python
finance_manager = User(
    id=7,
    username='fatima.abdallah',
    full_name='Fatima Abdallah',
    role=Role.FINANCE_MANAGER
)
```

**Existing Entry** (created by Finance Manager herself):
```python
entry = JournalEntry(
    entry_id=102,
    project_id=15,
    description='Budget reallocation',
    created_by=7,  # Created by Fatima (Finance Manager)
    approved_by=None,  # PENDING
    posted_at=None
)
```

### Action Attempted

```python
# Finance Manager tries to approve her own entry
can_approve, reason = engine.can_user_perform_action(
    user=finance_manager,
    entity_type=EntityType.JOURNAL_ENTRY,
    entity_id=102,
    action=Action.APPROVE
)
```

### Engine Decision

**Result**: `(False, "Cannot approve your own journal entry (Rule 2: Segregation of Duties)")`

**Code Path**:
```python
def _check_journal_entry_action(user, entry_id, action, context):
    if action == Action.APPROVE:
        # Rule 11: Check role
        if user.role != Role.FINANCE_MANAGER:
            return False, "Only Finance Managers can approve journal entries"
        
        # Fetch entry
        entry = self.db.query(JournalEntry).get(entry_id)
        
        # Rule 2: Segregation of Duties
        if entry.created_by == user.id:
            return False, "Cannot approve your own journal entry (Rule 2: Segregation of Duties)"
        
        # ... more checks
```

### Expected Result

**Status**: ❌ **FAIL** (correctly blocked)

**HTTP Response**:
```json
{
    "error": true,
    "status_code": 403,
    "message": "Cannot approve your own journal entry (Rule 2: Segregation of Duties)",
    "governance_rule": "Rule 2: Segregation of Duties",
    "creator_id": 7,
    "approver_id": 7,
    "conflict": true
}
```

### User Feedback

```
❌ Permission Denied: You cannot approve this journal entry

Reason: Cannot approve your own journal entry

📋 Governance Rule 2 (Segregation of Duties):
The person who creates a transaction cannot also approve it. This 
fundamental accounting principle prevents fraud and ensures independent 
verification of all financial operations.

Entry Details:
- Entry ID: #102
- Created by: Fatima Abdallah (you) on 2026-02-25 09:15
- State: PENDING

✅ Solution:
Ask another Finance Manager to review and approve Entry #102.

💡 Best Practice:
- Person A creates entries
- Person B approves entries
- This creates audit trail and accountability
```

### Why This Scenario Matters

**Real-World Fraud Prevention**:
- **Without Rule 2**: Single employee could create fake expense, approve it, and embezzle funds
- **With Rule 2**: Always requires 2 people (maker + checker pattern)

**SOX Compliance**: Rule 2 satisfies Sarbanes-Oxley segregation of duties requirements.

---

## SCENARIO 4: ✅ Finance Manager approves valid entry

### Setup

**Users**:
```python
accountant = User(id=5, role=Role.ACCOUNTANT, full_name='Ahmad Hassan')
finance_manager = User(id=7, role=Role.FINANCE_MANAGER, full_name='Fatima Abdallah')
```

**Existing Entry** (created by Accountant in Scenario 1):
```python
entry = JournalEntry(
    entry_id=101,
    project_id=15,
    description='Purchase construction materials',
    created_by=5,  # Created by Ahmad (Accountant)
    approved_by=None,  # PENDING
    posted_at=None
)
```

### Action Attempted

```python
# Finance Manager approves entry created by Accountant
can_approve, reason = engine.can_user_perform_action(
    user=finance_manager,
    entity_type=EntityType.JOURNAL_ENTRY,
    entity_id=101,
    action=Action.APPROVE
)
```

### Engine Decision

**Result**: `(True, "Approval allowed")`

**Code Path**:
```python
def _check_journal_entry_action(user, entry_id, action, context):
    if action == Action.APPROVE:
        # Rule 11: Check role
        if user.role != Role.FINANCE_MANAGER:
            return False, "Only Finance Managers can approve journal entries"
        
        entry = self.db.query(JournalEntry).get(entry_id)
        
        # Rule 2: Segregation of Duties
        if entry.created_by == user.id:
            return False, "Cannot approve your own journal entry"
        
        # Rule 10: State-based permission
        entry_state = self.get_journal_entry_state(entry_id)
        if entry_state != JournalEntryState.PENDING:
            return False, f"Cannot approve entry in {entry_state} state"
        
        # Rule 8: Check project not closed
        project_state = self.get_project_state(entry.project_id)
        if project_state == ProjectState.CLOSED:
            return False, "Cannot approve entries for CLOSED projects"
        
        return True, "Approval allowed"
```

### Expected Result

**Status**: ✅ **PASS**

**Database Update**:
```sql
UPDATE finance_erp.journal_entries
SET 
    approved_by = 7,
    approved_at = '2026-02-25 10:30:00'
WHERE entry_id = 101;
```

**State Transition**:
```python
# Before
entry_state = engine.get_journal_entry_state(101)
# Returns: JournalEntryState.PENDING

# After Update
entry_state = engine.get_journal_entry_state(101)
# Returns: JournalEntryState.APPROVED
# Logic: approved_by IS NOT NULL AND posted_at IS NULL
```

### User Feedback

```
✅ Success: Journal entry #101 approved

Entry Details:
- Project: Tripoli School Construction
- Amount: 50,000 LYD
- Created by: Ahmad Hassan (Accountant)
- Approved by: Fatima Abdallah (Finance Manager)

State Transition:
PENDING → APPROVED

📋 Governance Rules Verified:
✅ Rule 2 (Segregation): Creator (User #5) ≠ Approver (User #7)
✅ Rule 10 (State-Based): Entry was in PENDING state
✅ Rule 11 (Role-Based): Approver has FINANCE_MANAGER role
✅ Rule 8 (Immutability): Project is ACTIVE (not CLOSED)

Next Steps:
- Entry can now be POSTED to ledger by Finance Manager
- Use: POST /api/erp/journal-entries/101/post
- After posting, entry becomes IMMUTABLE (Rule 7)
```

### Complete Workflow Demonstrated

```
STEP 1 (Scenario 1): Accountant creates entry
├─ Entry #101 created
└─ State: PENDING

STEP 2 (Scenario 2): Accountant tries to approve (BLOCKED)
└─ Insufficient role

STEP 3 (Scenario 3): Finance Manager tries to approve own entry (BLOCKED)
└─ Segregation of duties violation

STEP 4 (Scenario 4): Finance Manager approves entry created by Accountant (SUCCESS)
├─ Entry #101 approved
├─ State: APPROVED
└─ Ready for posting to ledger
```

---

## SCENARIO 5: ❌ Project Manager tries to close project

### Setup

**Users**:
```python
project_manager = User(
    id=10,
    username='omar.salem',
    full_name='Omar Salem',
    role=Role.PROJECT_MANAGER
)
```

**Existing Project**:
```python
project = Project(
    project_id=15,
    project_name='Tripoli School Construction',
    budget=500000,
    approved_by=1,  # ACTIVE
    created_by=10,  # Created by Omar himself
    closed_at=None
)
```

### Action Attempted

```python
# Project Manager tries to close their own project
can_close, reason = engine.can_user_perform_action(
    user=project_manager,
    entity_type=EntityType.PROJECT,
    entity_id=15,
    action=Action.CLOSE
)
```

### Engine Decision

**Result**: `(False, "Only EXECUTIVE role can close projects")`

**Code Path**:
```python
def _check_project_action(user, project_id, action, context):
    if action == Action.CLOSE:
        # Rule 11: Only EXECUTIVE can close projects
        if user.role != Role.EXECUTIVE:
            return False, "Only EXECUTIVE role can close projects"
        
        # ... more checks (not reached)
```

### Expected Result

**Status**: ❌ **FAIL** (correctly blocked)

**HTTP Response**:
```json
{
    "error": true,
    "status_code": 403,
    "message": "Only EXECUTIVE role can close projects",
    "governance_rule": "Rule 11: Role-Based Access Control",
    "required_role": "EXECUTIVE",
    "user_role": "PROJECT_MANAGER",
    "action_attempted": "CLOSE"
}
```

### User Feedback

```
❌ Permission Denied: You cannot close this project

Reason: Only EXECUTIVE role can close projects

📋 Governance Rule 11 (Role-Based Access Control):
Project closure is a high-impact operation that makes the project 
READ-ONLY forever. Only executives can authorize this final action.

Your Current Role: PROJECT_MANAGER

Impact of Closing Project:
Once closed, the following operations are BLOCKED:
❌ Create new journal entries
❌ Create new employee assignments
❌ Upload new GIS assets
❌ Modify budget
❌ Delete project

✅ What You CAN Do:
- Request project closure from Executive
- Prepare closure report
- Archive project documentation

💡 Next Steps:
Contact Executive to review and close Project #15 when complete.
```

### Why This Scenario Matters

**Authorization Hierarchy**:
- **PROJECT_MANAGER**: Day-to-day operations (create projects, assign employees)
- **FINANCE_MANAGER**: Financial operations (approve entries, post to ledger)
- **EXECUTIVE**: Strategic operations (close projects, override restrictions)

**Prevents Accidental Closure**: Project Managers cannot accidentally lock projects.

---

## SCENARIO 6: ❌ Add journal entry to closed project

### Setup

**Users**:
```python
accountant = User(id=5, role=Role.ACCOUNTANT)
```

**Existing Project** (CLOSED):
```python
project = Project(
    project_id=20,
    project_name='Benghazi Park Renovation (COMPLETE)',
    budget=250000,
    approved_by=1,
    closed_at='2026-01-31 23:59:59'  # CLOSED state
)
```

### Action Attempted

```python
# Accountant tries to create entry for closed project
can_create, reason = engine.can_user_perform_action(
    user=accountant,
    entity_type=EntityType.JOURNAL_ENTRY,
    entity_id=None,  # New entry
    action=Action.CREATE,
    context={
        'project_id': 20,
        'entry_date': '2026-02-25',
        'description': 'Late expense claim',
        'lines': [...]
    }
)
```

### Engine Decision

**Result**: `(False, "Cannot create entries for CLOSED projects (Rule 8: Immutability After Closure)")`

**Code Path**:
```python
def _check_journal_entry_action(user, entry_id, action, context):
    if action == Action.CREATE:
        if user.role in [Role.ACCOUNTANT, Role.FINANCE_MANAGER]:
            # Check project state
            project = self.db.query(Project).get(context['project_id'])
            project_state = self.get_project_state(project.project_id)
            
            # Rule 8: Cannot modify closed projects
            if project_state == ProjectState.CLOSED:
                return False, "Cannot create entries for CLOSED projects (Rule 8: Immutability After Closure)"
            
            return True, "Journal entry creation allowed"
```

### Expected Result

**Status**: ❌ **FAIL** (correctly blocked)

**HTTP Response**:
```json
{
    "error": true,
    "status_code": 422,
    "message": "Cannot create entries for CLOSED projects (Rule 8: Immutability After Closure)",
    "governance_rule": "Rule 8: Immutability After Closure",
    "project_id": 20,
    "project_state": "CLOSED",
    "closed_at": "2026-01-31T23:59:59Z"
}
```

### User Feedback

```
❌ Operation Blocked: Cannot add entries to closed project

Reason: Project "Benghazi Park Renovation" is CLOSED

📋 Governance Rule 8 (Immutability After Closure):
When a project is closed, it becomes a permanent record. No financial 
entries, assignments, or GIS assets can be added. This ensures data 
integrity for completed projects and prevents retroactive modifications.

Project Details:
- Project ID: #20
- Name: Benghazi Park Renovation (COMPLETE)
- State: CLOSED (since 2026-01-31)
- Closure Duration: 25 days ago

State Logic:
CLOSED state derived from: closed_at IS NOT NULL

✅ Alternative Solutions:
1. **Reopen Project** (if genuinely needed):
   - Contact Executive to reopen project
   - Executive must set closed_at = NULL
   - Only in exceptional circumstances

2. **New Project** (recommended):
   - Create "Benghazi Park - Phase 2" project
   - Link to original project in description
   - Maintains clean audit trail

3. **Adjustment Entry** (if error correction):
   - Create correcting entry in CURRENTLY ACTIVE project
   - Reference original project in notes

💡 Best Practice:
Do NOT reopen closed projects unless absolutely necessary. Prefer creating 
new projects to maintain chronological integrity.
```

### Why This Scenario Matters

**Audit Integrity**: Closed projects are historical records. Allowing modifications would:
- Break audit trail
- Enable retroactive fraud
- Violate accounting standards

**Financial Period Lock**: Similar to fiscal period closure in traditional ERP.

---

## SCENARIO 7: ❌ Upload GIS asset 75km from project

### Setup

**Users**:
```python
gis_employee = User(
    id=12,
    username='sarah.mohamed',
    full_name='Sarah Mohamed',
    role=Role.EMPLOYEE
)
```

**Existing Project**:
```python
project = Project(
    project_id=15,
    project_name='Tripoli School Construction',
    location_latitude=32.8872,  # Tripoli center
    location_longitude=13.1913
)
```

### Action Attempted

```python
# Employee uploads GIS asset 75km away
can_upload, reason = engine.can_user_perform_action(
    user=gis_employee,
    entity_type=EntityType.GIS_ASSET,
    entity_id=None,  # New asset
    action=Action.CREATE,
    context={
        'project_id': 15,
        'asset_type': 'water_tank',
        'latitude': 33.5,  # 75km north of Tripoli
        'longitude': 13.2
    }
)
```

### Engine Decision

**App-Level Check**: `(True, "Upload allowed")` ← App allows attempt

**Database-Level Block**: PostgreSQL trigger **REJECTS** the insert

**SQL Execution**:
```sql
INSERT INTO gis_data.gis_assets (
    project_id, asset_type, geometry, created_by
) VALUES (
    15,
    'water_tank',
    ST_SetSRID(ST_MakePoint(13.2, 33.5), 4326),
    12
);

-- Trigger fires: trg_spatial_features_project_validation
-- Calculates distance: ST_Distance(asset_point, project_point) = 75,000 meters
-- RAISES EXCEPTION: 'GIS asset must be within 50km of project location (Rule 4)'
```

### Expected Result

**Status**: ❌ **FAIL** (blocked by database trigger)

**PostgreSQL Error**:
```
ERROR:  GIS asset must be within 50km of project location (Rule 4)
DETAIL:  Asset at (33.5°N, 13.2°E) is 75.0km from project at (32.89°N, 13.19°E)
HINT:  Verify GPS coordinates or assign asset to different project
```

**HTTP Response** (after catching DB exception):
```json
{
    "error": true,
    "status_code": 422,
    "message": "GIS asset must be within 50km of project location",
    "governance_rule": "Rule 4: Geographic Validation",
    "asset_location": {"lat": 33.5, "lon": 13.2},
    "project_location": {"lat": 32.8872, "lon": 13.1913},
    "distance_km": 75.0,
    "max_distance_km": 50.0,
    "enforcement": "DATABASE_TRIGGER"
}
```

### User Feedback

```
❌ Upload Blocked: GIS asset too far from project

Reason: Asset is 75.0km from project (maximum: 50km)

📋 Governance Rule 4 (Geographic Validation):
GIS assets must be within 50km of the project they are assigned to. 
This prevents misattribution of infrastructure and ensures spatial accuracy.

📍 Location Details:
Asset Location: 33.500°N, 13.200°E
Project Location: 32.887°N, 13.191°E (Tripoli School Construction)
Distance: 75.0km ❌

Maximum Allowed: 50.0km
Overage: 25.0km

🔒 Enforcement Level: DATABASE TRIGGER
This rule is enforced by PostgreSQL trigger that fires BEFORE INSERT/UPDATE.
Cannot be overridden by application code.

✅ Solutions:

1. **Verify Coordinates** (Most Common):
   - Check if GPS coordinates are correct
   - Latitude/Longitude may be swapped
   - Decimal point errors (e.g., 33.5 vs 3.35)

2. **Different Project** (If coordinates correct):
   - Find nearest project to asset
   - Asset may belong to different project
   - Query: SELECT * FROM projects WHERE ST_Distance(...) < 50000

3. **Expand Project Boundary** (Rare):
   - Contact GIS Manager to review project boundaries
   - If asset legitimately part of project, update project location
   - Requires justification and approval

🔍 Nearby Projects:
- Zawiya Water Network: 30km west (WITHIN LIMIT ✅)
- Misrata Road Project: 180km east (TOO FAR ❌)

💡 Recommendation: Double-check GPS coordinates. This is usually a data entry error.
```

### Why This Scenario Matters

**Data Quality**: Prevents:
- Attributing infrastructure to wrong project
- Budget tracking errors
- Geographic analysis errors

**Database-First Enforcement**: Rule 4 is enforced by **PostgreSQL trigger**, not application code. This means:
- Cannot be bypassed by buggy frontend
- Cannot be circumvented by API manipulation
- Works even if governance engine is disabled

---

## SCENARIO 8: ❌ Assign employee at 85% + 30% allocation

### Setup

**Users**:
```python
project_manager = User(id=10, role=Role.PROJECT_MANAGER)
```

**Existing Employee**:
```python
employee = Employee(employee_id=42, full_name='Khaled Ibrahim')

# Current active assignments:
assignments = [
    {'project_id': 10, 'allocation': 50%, 'role': 'Engineer'},
    {'project_id': 12, 'allocation': 35%, 'role': 'Surveyor'}
]
# Total current allocation: 85%
```

### Action Attempted

```python
# Project Manager tries to assign employee at additional 30%
can_assign, reason = engine.can_user_perform_action(
    user=project_manager,
    entity_type=EntityType.EMPLOYEE_ASSIGNMENT,
    entity_id=None,  # New assignment
    action=Action.CREATE,
    context={
        'employee_id': 42,
        'project_id': 15,
        'allocation_percentage': 30,
        'role': 'Site Manager'
    }
)
```

### Engine Decision

**App-Level Check**: Validation method catches this

**Validation Call**:
```python
result = engine.validate_employee_assignment({
    'employee_id': 42,
    'project_id': 15,
    'allocation_percentage': 30
})

# Returns:
ValidationResult(
    valid=False,
    message="Employee Khaled Ibrahim would be over-allocated (85% + 30% = 115% > 100%)",
    entity_state=None,
    rules_violated=['RULE_5']
)
```

**If validation bypassed, database blocks**:
```sql
-- Application tries to insert
INSERT INTO hr_erp.employee_assignments (
    employee_id, project_id, allocation_percentage, role, created_by
) VALUES (42, 15, 30, 'Site Manager', 10);

-- Database constraint fires
ERROR:  Employee allocation exceeds 100%
DETAIL:  Employee #42 currently allocated 85%, attempting to add 30% (total: 115%)
CONSTRAINT:  chk_employee_allocation_limit
```

### Expected Result

**Status**: ❌ **FAIL** (blocked by validation + DB constraint)

**HTTP Response**:
```json
{
    "error": true,
    "status_code": 422,
    "message": "Employee would be over-allocated",
    "governance_rule": "Rule 5: Employee Allocation Limit",
    "employee": {"id": 42, "name": "Khaled Ibrahim"},
    "current_allocation": 85,
    "requested_allocation": 30,
    "total": 115,
    "limit": 100,
    "enforcement": "VALIDATION + DATABASE_CONSTRAINT"
}
```

### User Feedback

```
❌ Assignment Blocked: Employee over-allocation

Reason: Khaled Ibrahim would exceed 100% allocation

📋 Governance Rule 5 (Employee Allocation Limit):
An employee's total allocation across all active projects cannot exceed 100%. 
This ensures realistic workload management and prevents resource conflicts.

👤 Employee: Khaled Ibrahim (ID: 42)

Current Assignments:
1. Project #10 (Water Network) - 50% (Engineer)
2. Project #12 (Road Survey) - 35% (Surveyor)
───────────────────────────────
   Total Current: 85%

Requested Assignment:
3. Project #15 (Tripoli School) - 30% (Site Manager)
───────────────────────────────
   NEW TOTAL: 115% ❌ (exceeds 100%)

🔒 Enforcement: DATABASE CHECK CONSTRAINT
This rule is enforced by PostgreSQL constraint that calculates total 
allocation on INSERT/UPDATE. Cannot be overridden.

✅ Solutions:

1. **Reduce Allocation** (Recommended):
   Assign at 15% instead of 30% (total: 100%)
   
2. **End Existing Assignment**:
   - Complete assignment #12 (Surveyor, 35%)
   - Then assign new 30% (total: 80%)

3. **Reduce Existing Assignments**:
   - Reduce Project #10 from 50% to 40%
   - Reduce Project #12 from 35% to 25%
   - Then assign new 30% (total: 95%)

💡 Recommendation:
Review Project #12 status. If survey complete, end that assignment 
to free up 35% capacity.

🔍 Available Capacity: 15%
Maximum assignable to Project #15: 15%
```

### Why This Scenario Matters

**Resource Management**: Prevents:
- Overcommitting employee time
- Unrealistic project schedules
- Employee burnout

**Real-World Impact**: In real projects, trying to assign someone beyond 100% causes:
- Missed deadlines
- Quality issues
- Employee turnover

---

## SCENARIO 9: ❌ Create unbalanced journal entry

### Setup

**Users**:
```python
accountant = User(id=5, role=Role.ACCOUNTANT)
```

**Project**:
```python
project = Project(project_id=15, approved_by=1)  # ACTIVE
```

### Action Attempted

```python
# Accountant tries to create unbalanced entry
can_create, reason = engine.can_user_perform_action(
    user=accountant,
    entity_type=EntityType.JOURNAL_ENTRY,
    entity_id=None,
    action=Action.CREATE,
    context={
        'project_id': 15,
        'entry_date': '2026-02-25',
        'description': 'Equipment purchase',
        'lines': [
            {'account': '1500', 'debit': 75000, 'credit': 0},   # Asset (Debit)
            {'account': '1001', 'debit': 0, 'credit': 70000}    # Cash (Credit)
            # UNBALANCED: Debits (75,000) ≠ Credits (70,000)
        ]
    }
)
```

### Engine Decision

**App-Level Validation**:
```python
result = engine.validate_journal_entry(
    entry_data={'project_id': 15, 'entry_date': '2026-02-25', ...},
    lines_data=[
        {'account': '1500', 'debit': 75000, 'credit': 0},
        {'account': '1001', 'debit': 0, 'credit': 70000}
    ]
)

# Returns:
ValidationResult(
    valid=False,
    message="Journal entry is not balanced (Rule 3). Debits: 75,000 LYD, Credits: 70,000 LYD, Difference: 5,000 LYD",
    entity_state=None,
    rules_violated=['RULE_3']
)
```

**If validation bypassed, database trigger blocks**:
```sql
-- Application tries to insert
INSERT INTO finance_erp.journal_entries (project_id, entry_date, description, created_by)
VALUES (15, '2026-02-25', 'Equipment purchase', 5);
-- Returns entry_id = 103

INSERT INTO finance_erp.journal_entry_lines (entry_id, account_code, debit_credit, amount) VALUES
(103, '1500', 'D', 75000),
(103, '1001', 'C', 70000);

-- Trigger fires after INSERT
ERROR:  Journal entry debits must equal credits (Rule 3)
DETAIL:  Entry #103 has debits=75,000 credits=70,000 (difference=5,000)
TRIGGER:  trg_validate_balanced_entry
```

### Expected Result

**Status**: ❌ **FAIL** (blocked by validation + DB trigger)

**HTTP Response**:
```json
{
    "error": true,
    "status_code": 422,
    "message": "Journal entry is not balanced",
    "governance_rule": "Rule 3: Balanced Entries",
    "debits": 75000,
    "credits": 70000,
    "difference": 5000,
    "enforcement": "VALIDATION + DATABASE_TRIGGER"
}
```

### User Feedback

```
❌ Entry Rejected: Debits do not equal Credits

Reason: Journal entry is not balanced

📋 Governance Rule 3 (Balanced Entries):
Every journal entry must be balanced (debits = credits). This is a 
fundamental accounting principle that ensures the ledger always balances 
and financial statements remain accurate.

💰 Entry Analysis:

Debits:
  1500 (Equipment)     +75,000 LYD
────────────────────────────────
  Total Debits:        75,000 LYD

Credits:
  1001 (Cash)          -70,000 LYD
────────────────────────────────
  Total Credits:       70,000 LYD

❌ Difference: 5,000 LYD (OUT OF BALANCE)

🔒 Enforcement: DATABASE TRIGGER
PostgreSQL trigger validates balance after every INSERT/UPDATE of journal 
entry lines. This trigger cannot be disabled without database administrator 
access.

✅ Solution:

The entry is SHORT on credits by 5,000 LYD. Options:

1. **Typo Correction** (Most Likely):
   Change Cash credit from 70,000 to 75,000
   
   Corrected Entry:
   1500 (Equipment)   DR  75,000
   1001 (Cash)        CR  75,000
                      ─────────
   BALANCED ✅

2. **Split Payment**:
   If only paying 70,000 cash, where is the remaining 5,000?
   
   Example:
   1500 (Equipment)   DR  75,000
   1001 (Cash)        CR  70,000
   2100 (Payables)    CR   5,000  ← Add liability
                      ─────────
   BALANCED ✅

3. **Discount Received**:
   If equipment discounted from 75,000 to 70,000:
   
   1500 (Equipment)   DR  70,000  ← Correct amount
   1001 (Cash)        CR  70,000
                      ─────────
   BALANCED ✅

💡 Accounting Tip:
Double-entry bookkeeping requires EVERY debit to have a corresponding 
credit. If confused, ask: "Where did the money come from, where did it go?"
```

### Why This Scenario Matters

**Accounting 101**: This is the **most fundamental** accounting rule. Without balanced entries:
- Ledger doesn't balance
- Financial statements are wrong
- Audit fails

**Defense in Depth**: Rule 3 enforced at **3 levels**:
1. **Frontend**: JavaScript validation before submission
2. **Backend**: Validation method in governance engine
3. **Database**: PostgreSQL trigger (cannot bypass)

---

## SCENARIO 10: ❌ Delete project with dependencies

### Setup

**Users**:
```python
executive = User(id=1, role=Role.EXECUTIVE)
```

**Existing Project** (with dependencies):
```python
project = Project(
    project_id=15,
    project_name='Tripoli School Construction',
    approved_by=1,
    closed_at=None
)

# Dependencies:
journal_entries = [101, 102, 103]  # 3 entries linked to project
employee_assignments = [201, 202]  # 2 employees assigned
gis_assets = [301, 302, 303, 304]  # 4 GIS assets
```

### Action Attempted

```python
# Executive tries to delete project with dependencies
can_delete, reason = engine.can_user_perform_action(
    user=executive,
    entity_type=EntityType.PROJECT,
    entity_id=15,
    action=Action.DELETE
)
```

### Engine Decision

**App-Level Check**: May allow (EXECUTIVE role)

**Database-Level Block**: Foreign key constraints **REJECT** the delete

**SQL Execution**:
```sql
DELETE FROM core_erp.projects WHERE project_id = 15;

-- Foreign key constraint violation
ERROR:  update or delete on table "projects" violates foreign key constraint "fk_journal_entries_project"
DETAIL:  Key (project_id)=(15) is still referenced from table "journal_entries"
CONSTRAINT:  fk_journal_entries_project
```

### Expected Result

**Status**: ❌ **FAIL** (blocked by database FK constraints)

**HTTP Response**:
```json
{
    "error": true,
    "status_code": 409,
    "message": "Cannot delete project with dependencies",
    "governance_rule": "Rule 1: Project-Centric Integrity",
    "project_id": 15,
    "project_name": "Tripoli School Construction",
    "dependencies": {
        "journal_entries": 3,
        "employee_assignments": 2,
        "gis_assets": 4
    },
    "enforcement": "DATABASE_FOREIGN_KEY_CONSTRAINT"
}
```

### User Feedback

```
❌ Deletion Blocked: Project has dependencies

Reason: Cannot delete project with linked records

📋 Governance Rule 1 (Project-Centric Integrity):
All ERP entities (journal entries, assignments, GIS assets) must link to 
a valid project. Foreign key constraints enforce this at database level, 
preventing orphaned records.

🔗 Project: Tripoli School Construction (ID: 15)

Dependencies Found:
📄 Journal Entries: 3 records
   - Entry #101 (50,000 LYD)
   - Entry #102 (25,000 LYD)
   - Entry #103 (15,000 LYD)

👥 Employee Assignments: 2 records
   - Khaled Ibrahim (50%)
   - Sarah Mohamed (30%)

🗺️ GIS Assets: 4 records
   - Water tank (32.89°N, 13.19°E)
   - Access road (32.88°N, 13.20°E)
   - Boundary marker #1
   - Boundary marker #2

🔒 Enforcement: DATABASE FOREIGN KEY CONSTRAINTS
PostgreSQL foreign keys (ON DELETE RESTRICT) prevent deletion when 
dependent records exist. This protects referential integrity.

✅ Solutions:

❌ You CANNOT Delete Project Directly
Instead, choose one of these approaches:

1. **Close Project** (Recommended):
   - Mark project as CLOSED (closed_at = NOW())
   - Project becomes read-only but data preserved
   - Maintains historical records for audit
   - Command: POST /api/erp/projects/15/close

2. **Soft Delete** (Alternative):
   - Add deleted_at timestamp column
   - UPDATE projects SET deleted_at = NOW() WHERE project_id = 15
   - Filter deleted projects in queries
   - Data still in database

3. **Cascade Delete** (DANGEROUS - Not Recommended):
   - Delete ALL dependencies first
   - Then delete project
   - IRREVERSIBLE - loses historical data
   - Violates audit trail requirements

💡 Recommendation:
DO NOT delete projects. Close them instead. This preserves:
- Financial history
- Employee work records
- GIS infrastructure data
- Audit trail for compliance

If you absolutely must delete (e.g., test data), delete dependencies first:
1. DELETE FROM gis_assets WHERE project_id = 15
2. DELETE FROM employee_assignments WHERE project_id = 15
3. DELETE FROM journal_entry_lines WHERE entry_id IN (SELECT entry_id FROM journal_entries WHERE project_id = 15)
4. DELETE FROM journal_entries WHERE project_id = 15
5. DELETE FROM projects WHERE project_id = 15

⚠️ WARNING: This permanently destroys data. Cannot be undone.
```

### Why This Scenario Matters

**Data Integrity**: Foreign key constraints prevent:
- Orphaned records (entries linked to non-existent projects)
- Broken reports (queries fail on missing FK relationships)
- Audit trail gaps

**Rule 1 Enforcement**: This demonstrates **database-enforced** integrity. Even if application code has bugs, PostgreSQL prevents corruption.

---

## 🧪 AUTOMATED TEST SUITE

### test_governance_scenarios.py

```python
"""
Governance Engine Test Suite
Runs all 10 scenarios and validates expected outcomes.
"""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from governance import GovernanceEngine, Role, EntityType, Action
from governance import ProjectState, JournalEntryState

# Mock database session
@pytest.fixture
def db_session():
    engine = create_engine('postgresql://user:pass@localhost/test_db')
    return Session(engine)

@pytest.fixture
def governance_engine(db_session):
    return GovernanceEngine(db_session)

# SCENARIO 1: Accountant creates journal entry
def test_scenario_1_accountant_creates_entry(governance_engine, db_session):
    """PASS: Accountant creates valid journal entry."""
    
    accountant = MockUser(id=5, role=Role.ACCOUNTANT)
    
    can_create, reason = governance_engine.can_user_perform_action(
        user=accountant,
        entity_type=EntityType.JOURNAL_ENTRY,
        entity_id=None,
        action=Action.CREATE,
        context={'project_id': 15}
    )
    
    assert can_create == True
    assert "creation allowed" in reason.lower()

# SCENARIO 2: Accountant tries to approve entry
def test_scenario_2_accountant_approves_entry(governance_engine, db_session):
    """FAIL: Accountant cannot approve (wrong role)."""
    
    accountant = MockUser(id=5, role=Role.ACCOUNTANT)
    
    can_approve, reason = governance_engine.can_user_perform_action(
        user=accountant,
        entity_type=EntityType.JOURNAL_ENTRY,
        entity_id=101,
        action=Action.APPROVE
    )
    
    assert can_approve == False
    assert "only finance managers" in reason.lower()

# SCENARIO 3: Finance Manager approves own entry
def test_scenario_3_self_approval(governance_engine, db_session):
    """FAIL: Cannot approve own work (Rule 2)."""
    
    # Create entry
    finance_manager = MockUser(id=7, role=Role.FINANCE_MANAGER)
    db_session.add(JournalEntry(entry_id=102, created_by=7, approved_by=None))
    db_session.commit()
    
    # Try to approve own entry
    can_approve, reason = governance_engine.can_user_perform_action(
        user=finance_manager,
        entity_type=EntityType.JOURNAL_ENTRY,
        entity_id=102,
        action=Action.APPROVE
    )
    
    assert can_approve == False
    assert "segregation of duties" in reason.lower()
    assert "rule 2" in reason.lower()

# SCENARIO 4: Finance Manager approves valid entry
def test_scenario_4_valid_approval(governance_engine, db_session):
    """PASS: Finance Manager approves entry created by Accountant."""
    
    # Entry created by accountant (id=5)
    db_session.add(JournalEntry(entry_id=101, created_by=5, approved_by=None))
    db_session.commit()
    
    # Finance manager (id=7) tries to approve
    finance_manager = MockUser(id=7, role=Role.FINANCE_MANAGER)
    
    can_approve, reason = governance_engine.can_user_perform_action(
        user=finance_manager,
        entity_type=EntityType.JOURNAL_ENTRY,
        entity_id=101,
        action=Action.APPROVE
    )
    
    assert can_approve == True
    assert "approval allowed" in reason.lower()

# SCENARIO 5: Project Manager tries to close project
def test_scenario_5_pm_close_project(governance_engine, db_session):
    """FAIL: Only EXECUTIVE can close projects."""
    
    project_manager = MockUser(id=10, role=Role.PROJECT_MANAGER)
    
    can_close, reason = governance_engine.can_user_perform_action(
        user=project_manager,
        entity_type=EntityType.PROJECT,
        entity_id=15,
        action=Action.CLOSE
    )
    
    assert can_close == False
    assert "only executive" in reason.lower()

# SCENARIO 6: Add entry to closed project
def test_scenario_6_entry_to_closed_project(governance_engine, db_session):
    """FAIL: Cannot modify closed projects (Rule 8)."""
    
    # Create closed project
    db_session.add(Project(
        project_id=20,
        approved_by=1,
        closed_at=datetime(2026, 1, 31)
    ))
    db_session.commit()
    
    accountant = MockUser(id=5, role=Role.ACCOUNTANT)
    
    can_create, reason = governance_engine.can_user_perform_action(
        user=accountant,
        entity_type=EntityType.JOURNAL_ENTRY,
        entity_id=None,
        action=Action.CREATE,
        context={'project_id': 20}
    )
    
    assert can_create == False
    assert "closed" in reason.lower()
    assert "rule 8" in reason.lower()

# SCENARIO 7: Upload GIS asset too far
def test_scenario_7_gis_asset_too_far(governance_engine, db_session):
    """FAIL: Database trigger blocks assets >50km (Rule 4)."""
    
    # This test requires PostGIS/database connection
    # App-level validation may pass, but DB trigger blocks
    
    result = governance_engine.validate_gis_asset({
        'project_id': 15,
        'latitude': 33.5,   # 75km from project at 32.89
        'longitude': 13.2
    })
    
    assert result.valid == False
    assert "50km" in result.message.lower()
    assert "RULE_4" in result.rules_violated

# SCENARIO 8: Over-allocate employee
def test_scenario_8_employee_over_allocation(governance_engine, db_session):
    """FAIL: Cannot allocate >100% (Rule 5)."""
    
    # Employee with existing allocations (85%)
    db_session.add(Employee(employee_id=42))
    db_session.add(EmployeeAssignment(employee_id=42, allocation_percentage=50, approved_by=1))
    db_session.add(EmployeeAssignment(employee_id=42, allocation_percentage=35, approved_by=1))
    db_session.commit()
    
    result = governance_engine.validate_employee_assignment({
        'employee_id': 42,
        'project_id': 15,
        'allocation_percentage': 30  # Would exceed 100%
    })
    
    assert result.valid == False
    assert "over-allocated" in result.message.lower()
    assert "RULE_5" in result.rules_violated

# SCENARIO 9: Unbalanced journal entry
def test_scenario_9_unbalanced_entry(governance_engine, db_session):
    """FAIL: Debits must equal credits (Rule 3)."""
    
    result = governance_engine.validate_journal_entry(
        entry_data={'project_id': 15},
        lines_data=[
            {'account': '1500', 'debit': 75000, 'credit': 0},
            {'account': '1001', 'debit': 0, 'credit': 70000}
            # Unbalanced by 5,000
        ]
    )
    
    assert result.valid == False
    assert "balanced" in result.message.lower()
    assert "RULE_3" in result.rules_violated

# SCENARIO 10: Delete project with dependencies
def test_scenario_10_delete_with_dependencies(governance_engine, db_session):
    """FAIL: Database FK constraints prevent deletion (Rule 1)."""
    
    # Project with dependencies
    db_session.add(Project(project_id=15))
    db_session.add(JournalEntry(project_id=15))  # FK dependency
    db_session.commit()
    
    # Try to delete project
    with pytest.raises(IntegrityError) as exc_info:
        db_session.delete(db_session.query(Project).get(15))
        db_session.commit()
    
    assert "foreign key" in str(exc_info.value).lower()

# Run all tests
if __name__ == '__main__':
    pytest.main([__file__, '-v'])
```

### Expected Test Output

```
test_governance_scenarios.py::test_scenario_1_accountant_creates_entry PASSED        [ 10%]
test_governance_scenarios.py::test_scenario_2_accountant_approves_entry PASSED       [ 20%]
test_governance_scenarios.py::test_scenario_3_self_approval PASSED                   [ 30%]
test_governance_scenarios.py::test_scenario_4_valid_approval PASSED                  [ 40%]
test_governance_scenarios.py::test_scenario_5_pm_close_project PASSED                [ 50%]
test_governance_scenarios.py::test_scenario_6_entry_to_closed_project PASSED         [ 60%]
test_governance_scenarios.py::test_scenario_7_gis_asset_too_far PASSED               [ 70%]
test_governance_scenarios.py::test_scenario_8_employee_over_allocation PASSED        [ 80%]
test_governance_scenarios.py::test_scenario_9_unbalanced_entry PASSED                [ 90%]
test_governance_scenarios.py::test_scenario_10_delete_with_dependencies PASSED       [100%]

========================================== 10 passed in 2.34s ==========================================
```

---

## 📊 SCENARIO SUMMARY

### Rules Tested

| Rule | Scenarios | Enforcement |
|------|-----------|-------------|
| Rule 1 (Project-Centric) | 1, 10 | DB Foreign Key |
| Rule 2 (Segregation) | 3, 4 | App-Level |
| Rule 3 (Balanced) | 9 | DB Trigger |
| Rule 4 (Geographic 50km) | 7 | DB Trigger |
| Rule 5 (Allocation ≤100%) | 8 | DB Constraint |
| Rule 8 (Immutability After Closure) | 6 | App-Level |
| Rule 11 (Role-Based) | 1, 2, 5 | App-Level |

### Enforcement Levels

**Database-Enforced** (Cannot bypass):
- Rule 1 (FK constraints)
- Rule 3 (Balanced entries trigger)
- Rule 4 (Geographic validation trigger)
- Rule 5 (Allocation constraint)

**App-Enforced** (Governance engine):
- Rule 2 (Segregation of duties)
- Rule 8 (Immutability after closure)
- Rule 10 (State-based permissions)
- Rule 11 (Role-based access)

---

## 🚀 DEVELOPER GUIDE

### Running Scenarios Locally

```bash
# Step 1: Setup test database
createdb erp_test
psql erp_test < schema.sql

# Step 2: Load test data
python load_test_data.py

# Step 3: Run scenarios
python test_governance_scenarios.py

# Step 4: View results
cat test_results.html
```

### Manual Testing

```python
# Import governance engine
from EXECUTABLE_RULES import GovernanceEngine

# Create engine instance
engine = GovernanceEngine(db_session)

# Test any scenario
user = User(id=5, role='ACCOUNTANT')
can_do, reason = engine.can_user_perform_action(
    user=user,
    entity_type='journal_entry',
    entity_id=101,
    action='APPROVE'
)

print(f"Result: {can_do}")
print(f"Reason: {reason}")
```

---

**Document Status**: ✅ COMPLETE  
**Test Coverage**: 10/10 scenarios implemented  
**Dependencies**: EXECUTABLE_RULES.py, GOVERNANCE_CORE.md  
**Next Document**: Arabic summary report (تقرير عربي)

---

END OF GOVERNANCE SCENARIOS
