# ERP OPERATIONAL LIFECYCLE

**Version**: 1.0  
**Status**: ⚪ DRAFT  
**Date**: February 25, 2026  
**Authority**: Chief ERP Architect  
**Scope**: National Digital Employees System (Libya)

---

## 🎯 PURPOSE

This document defines the **lifecycle states** for all ERP entities and the **transitions** between those states. Every record (Project, Financial Entry, Employee Assignment, GIS Asset) moves through a defined sequence of states, and only authorized users can trigger transitions.

---

## 📋 TABLE OF CONTENTS

1. [Lifecycle Principles](#lifecycle-principles)
2. [Project Lifecycle](#project-lifecycle)
3. [Financial Entry Lifecycle](#financial-entry-lifecycle)
4. [Employee Assignment Lifecycle](#employee-assignment-lifecycle)
5. [GIS Asset Lifecycle](#gis-asset-lifecycle)
6. [State Transition Rules](#state-transition-rules)
7. [Implementation Notes](#implementation-notes)

---

## 🏛️ LIFECYCLE PRINCIPLES

### Principle 1: One-Way Progressive Flow
**Rule**: Records generally move forward through states. Backward transitions require exceptional approval.

**Rationale**: Prevent retroactive tampering, maintain audit trail integrity.

**Example**: APPROVED → POSTED (allowed), POSTED → APPROVED (requires Finance Director approval + justification).

---

### Principle 2: State-Dependent Permissions
**Rule**: Available actions depend on current state. A CLOSED project cannot accept new financial entries.

**Rationale**: Enforce business logic, prevent invalid operations.

**Example**: Cannot add journal entry to CLOSED project (state check before database insert).

---

### Principle 3: Explicit State Changes
**Rule**: State changes are never automatic (except for cascading operations defined in triggers). Every transition is triggered by a user action.

**Rationale**: Human accountability, no "magic" state changes.

**Exception**: Automatic state changes for dependent records (e.g., closing project → ending employee assignments).

---

### Principle 4: State Immutability Lock
**Rule**: Once a record reaches a terminal state (CLOSED, LOCKED, ARCHIVED), it becomes read-only.

**Rationale**: Historical accuracy, audit compliance.

**Exception**: System Administrator can unlock with Executive Director approval + audit log.

---

### Principle 5: Transition Logging
**Rule**: Every state transition is logged with: old state, new state, who triggered it, when, why.

**Rationale**: Complete audit trail, anomaly detection.

---

## 🏗️ PROJECT LIFECYCLE

### State Diagram

```
        ┌──────────────────────────────────────────────────┐
        │                                                  │
        │                  PROJECT LIFECYCLE               │
        │                                                  │
        └──────────────────────────────────────────────────┘

  [CREATE]
     │
     ▼
  ╔═══════════╗     APPROVE      ╔═══════════╗
  ║   DRAFT   ║ ───────────────> ║  ACTIVE   ║
  ║           ║                  ║           ║
  ╚═══════════╝                  ╚═══════════╝
     │ △                            │ │ △
     │ │                            │ │ │
     │ │ REOPEN                     │ │ │ RESUME
     │ │                            │ │ │
     │ │                     SUSPEND│ │ │
     │ │                            │ │ │
     │ │                            ▼ │ │
     │ │         ╔═════════════╗      │ │
     │ │         ║   ON-HOLD   ║      │ │
     │ │         ║  (Paused)   ║      │ │
     │ │         ╚═════════════╝      │ │
     │ │                              │ │
  DELETE│                        CLOSE│ │
     │ │                              │ │
     │ │                              ▼ │
     │ │         ╔═════════════╗        │
     │ └─────────║ CANCELLED   ║        │
     └───────────║  (Aborted)  ║        │
                 ╚═════════════╝        │
                                        │
                      ╔═════════════╗   │
                      ║   CLOSED    ║<──┘
                      ║ (Complete)  ║
                      ╚═════════════╝
                             │
                             │ ARCHIVE (after 5 years)
                             ▼
                      ╔═════════════╗
                      ║  ARCHIVED   ║
                      ║  (Read-Only)║
                      ╚═════════════╝
```

---

### State Definitions

#### 1️⃣ DRAFT (مسودة)

**Description**: Project is created but not yet approved. Planning and preparation phase.

**Who Can Enter**: Project Manager creates new project → automatically DRAFT.

**Available Actions**:
- ✅ Modify project details (name, budget, location, dates)
- ✅ Delete project (if no dependencies)
- ✅ Request approval
- ❌ Add financial entries (must be ACTIVE first)
- ❌ Assign employees (must be ACTIVE first)
- ❌ Upload GIS assets (must be ACTIVE first)

**Who Can Modify**: Project Manager (creator) or Director.

**Exit Conditions**:
- **To ACTIVE**: Director approves → Requires: complete data, valid location, approved budget.
- **To CANCELLED**: Project Manager cancels → Requires: justification.
- **To DELETED**: System Admin deletes → Requires: no dependencies, Executive Director approval.

**Duration**: Typically 1-7 days (planning phase).

---

#### 2️⃣ ACTIVE (نشط)

**Description**: Project is approved and operational. Work is ongoing.

**Who Can Enter**: Director approves DRAFT project.

**Available Actions**:
- ✅ Add financial entries
- ✅ Assign employees
- ✅ Upload GIS assets
- ✅ Modify budget (with approval)
- ✅ Request suspension (temporary pause)
- ✅ Request closure (completion)
- ❌ Delete project (must close first, then archive)
- ❌ Modify location (requires Technical Director approval)

**Who Can Modify**: Project Manager, Finance Manager (for budget), GIS Manager (for assets).

**Exit Conditions**:
- **To ON-HOLD**: Project Manager suspends → Requires: justification (e.g., "Awaiting contractor").
- **To CLOSED**: Project Manager requests closure → Requires: all financials approved, no pending work.
- **To CANCELLED**: Executive Director cancels → Requires: critical failure (rare).

**Duration**: Typically 3-24 months (project execution phase).

---

#### 3️⃣ ON-HOLD (متوقف مؤقتًا)

**Description**: Project is temporarily paused. No new work can be added, but existing records remain accessible.

**Who Can Enter**: Project Manager suspends ACTIVE project.

**Available Actions**:
- ✅ View project data
- ✅ Request resumption
- ⚠️ Add financial entries (only with Finance Director approval, e.g., for maintenance costs)
- ❌ Assign new employees
- ❌ Upload new GIS assets
- ❌ Modify budget

**Who Can Modify**: Project Manager can request changes, but requires Director approval.

**Exit Conditions**:
- **To ACTIVE**: Director resumes → Requires: issue resolved (e.g., contractor returned).
- **To CANCELLED**: Director cancels → Requires: permanent blockage.
- **To CLOSED**: Director closes → Requires: decision to complete without resuming.

**Duration**: Typically 1-6 months (waiting period).

---

#### 4️⃣ CLOSED (مغلق)

**Description**: Project is completed. All work is finished, finances are reconciled.

**Who Can Enter**: Finance Director verifies + Executive Director approves closure.

**Available Actions**:
- ✅ View all data (read-only)
- ✅ Generate reports
- ✅ Archive (after retention period)
- ❌ Add any new records
- ❌ Modify existing records (except with System Admin + audit log)

**Who Can Modify**: System Administrator only (with Executive Director approval + clear reason).

**Exit Conditions**:
- **To ARCHIVED**: System Administrator archives → Requires: 5 years passed since closure + no ongoing audits.
- **To ACTIVE** (rare): Executive Director reopens → Requires: discover critical error, need to correct data.

**Duration**: Permanent (unless archived).

**Triggers**:
- All journal entries → state = LOCKED
- All employee assignments → end_date = closure_date
- All GIS assets → state = FINALIZED
- Project record → read_only = true

---

#### 5️⃣ CANCELLED (ملغي)

**Description**: Project was aborted before completion. Work stopped, budget unused.

**Who Can Enter**: Executive Director cancels project (rare scenario).

**Available Actions**:
- ✅ View all data (read-only)
- ✅ Generate closure reports
- ❌ Reopen (permanent cancellation)
- ❌ Modify any data

**Who Can Modify**: No one (immutable).

**Exit Conditions**:
- **To ARCHIVED**: After retention period (3 years for cancelled projects).

**Duration**: Permanent.

**Use Cases**:
- Contractor bankruptcy
- Political decision to halt initiative
- Critical safety issue
- Budget reallocation to higher priority

---

#### 6️⃣ ARCHIVED (أرشيف)

**Description**: Historical record kept for compliance. Data moved to cold storage.

**Who Can Enter**: System Administrator archives CLOSED or CANCELLED projects after retention period.

**Available Actions**:
- ✅ View data (with special permission)
- ✅ Export for audit
- ❌ Modify anything

**Who Can Modify**: No one (permanent read-only).

**Exit Conditions**: None (permanent state).

**Duration**: Permanent (retention: 10-50 years depending on project type).

---

### Transition Matrix

| **Current State** | **Target State** | **Trigger** | **Who Approves** | **Requirements** |
|-------------------|------------------|-------------|------------------|------------------|
| DRAFT | ACTIVE | Approve | Director | Complete data, valid location |
| DRAFT | CANCELLED | Cancel | Project Manager | Justification |
| DRAFT | DELETED | Delete | Executive Director | No dependencies |
| ACTIVE | ON-HOLD | Suspend | Project Manager | Justification |
| ACTIVE | CLOSED | Close | Finance Director + Executive Director | All financials approved, no pending work |
| ACTIVE | CANCELLED | Cancel | Executive Director | Critical failure |
| ON-HOLD | ACTIVE | Resume | Director | Issue resolved |
| ON-HOLD | CLOSED | Close | Director | Complete without resuming |
| ON-HOLD | CANCELLED | Cancel | Director | Permanent blockage |
| CLOSED | ARCHIVED | Archive | System Administrator | 5 years passed |
| CLOSED | ACTIVE | Reopen | Executive Director | Critical error found |
| CANCELLED | ARCHIVED | Archive | System Administrator | 3 years passed |

---

## 💰 FINANCIAL ENTRY LIFECYCLE

### State Diagram

```
        ┌──────────────────────────────────────────────────┐
        │                                                  │
        │           JOURNAL ENTRY LIFECYCLE                │
        │                                                  │
        └──────────────────────────────────────────────────┘

  [CREATE]
     │
     ▼
  ╔═══════════╗     APPROVE     ╔═══════════╗     POST     ╔═══════════╗
  ║  PENDING  ║ ──────────────> ║ APPROVED  ║ ──────────> ║  POSTED   ║
  ║ (Draft)   ║                 ║ (Verified)║             ║ (Ledger)  ║
  ╚═══════════╝                 ╚═══════════╝             ╚═══════════╝
     │ │                           │ │                        │
     │ │                           │ │                        │
     │ │ REJECT                    │ │ UNAPPROVE              │ LOCK PERIOD
     │ │                           │ │ (rare)                 │
     │ │                           │ │                        ▼
     │ │         ╔═════════════╗   │ │         ╔═════════════════════╗
     │ └────────>║  REJECTED   ║<──┘ │         ║     LOCKED          ║
     │           ║  (Invalid)  ║     │         ║  (Period Closed)    ║
     │           ╚═════════════╝     │         ╚═════════════════════╝
     │                               │                    │
     │                               │ REVERSE            │
  DELETE                             │ (exceptional)      │
     │                               │                    │
     │                               ▼                    │
     │           ╔═════════════╗                         │
     └──────────>║  DELETED    ║                         │
                 ║  (Voided)   ║                         │
                 ╚═════════════╝                         │
                                                          │
                               ╔════════════════════════╗ │
                               ║     REVERSED           ║<┘
                               ║  (Corrected)           ║
                               ╚════════════════════════╝
```

---

### State Definitions

#### 1️⃣ PENDING (معلق)

**Description**: Journal entry created but not yet verified.

**Who Can Enter**: Accountant creates new journal entry → automatically PENDING.

**Available Actions**:
- ✅ Modify entry (lines, amounts, description)
- ✅ Delete entry
- ✅ Submit for approval
- ❌ Post to ledger (must be approved first)

**Validation**:
- Must be balanced (debits = credits) ← enforced by database trigger
- Must have project_id ← enforced by database FK constraint
- Must have at least 2 lines (debit + credit)
- Entry date cannot be in the future
- Entry date cannot be in LOCKED period

**Exit Conditions**:
- **To APPROVED**: Finance Manager approves → Requires: balanced, valid project, reasonable amounts.
- **To REJECTED**: Finance Manager rejects → Requires: reason (e.g., "Wrong project", "Duplicate entry").
- **To DELETED**: Accountant deletes → Allowed only in PENDING state.

**Duration**: Typically same day (should not remain pending >24 hours).

---

#### 2️⃣ APPROVED (موافق عليه)

**Description**: Entry verified and ready to post to ledger.

**Who Can Enter**: Finance Manager approves PENDING entry.

**Available Actions**:
- ✅ Post to ledger
- ⚠️ Unapprove (return to PENDING) → Requires: Finance Director approval + reason
- ❌ Modify amounts (immutable after approval)
- ❌ Delete (must reverse instead)

**Who Can Post**: Finance Manager.

**Exit Conditions**:
- **To POSTED**: Finance Manager posts → Entry is now in official ledger.
- **To PENDING**: Finance Director unapproves → Requires: error discovered before posting.
- **To REJECTED**: Finance Director rejects → Requires: serious error (rare).

**Duration**: Typically same day to 3 days.

---

#### 3️⃣ POSTED (مرحل)

**Description**: Entry is in the general ledger. Affects project budget calculations.

**Who Can Enter**: Finance Manager posts APPROVED entry.

**Available Actions**:
- ✅ View entry (read-only)
- ✅ Generate reports
- ⚠️ Reverse (create offsetting entry) → Requires: Finance Director approval + justification
- ❌ Modify (immutable)
- ❌ Delete (immutable)

**Immutability**: Once POSTED, entry is read-only. Corrections must be done via REVERSAL.

**Exit Conditions**:
- **To LOCKED**: Finance Director locks period (e.g., month-end close) → Entry becomes part of historical record.
- **To REVERSED**: Finance Director reverses → Creates new offsetting entry, marks original as reversed.

**Duration**: Until period is locked (typically 1 month).

---

#### 4️⃣ LOCKED (مؤمن)

**Description**: Financial period is closed. Entry is now historical record.

**Who Can Enter**: Finance Director locks period (e.g., end of January 2026).

**Available Actions**:
- ✅ View entry (read-only)
- ✅ Generate reports
- ✅ Export for audit
- ❌ Modify (permanently read-only)
- ❌ Reverse (period is closed)

**Immutability**: Absolute. Cannot be changed by anyone.

**Exception**: If critical error discovered (e.g., legal issue), Executive Director can unlock period → Requires: formal justification, audit committee review.

**Exit Conditions**:
- **To UNLOCKED** (extremely rare): Executive Director unlocks period → Requires: accounting error with legal implications.

**Duration**: Permanent.

---

#### 5️⃣ REJECTED (مرفوض)

**Description**: Entry was reviewed and deemed invalid.

**Who Can Enter**: Finance Manager rejects PENDING entry.

**Available Actions**:
- ✅ View rejection reason
- ✅ Delete entry
- ✅ Create new corrected entry (learn from rejection)
- ❌ Resubmit same entry

**Why Rejected**:
- Wrong project assigned
- Duplicate entry
- Incorrect account codes
- Unbalanced entry (shouldn't happen due to trigger)
- Unreasonable amounts (e.g., 10 million LYD for office supplies)

**Exit Conditions**:
- **To DELETED**: Accountant acknowledges rejection and deletes.

**Duration**: Should be cleaned up within 1 week.

---

#### 6️⃣ REVERSED (معكوس)

**Description**: Entry was correct when posted but later needed correction. New offsetting entry created.

**Who Can Enter**: Finance Director reverses POSTED entry.

**How It Works**:
1. Original entry remains in ledger (marked as "reversed")
2. New entry created with opposite signs (debits ↔ credits)
3. Both entries linked (reversal_id)
4. Net effect: amounts cancel out

**Example**:
- Original Entry (Jan 15): Debit Expenses 5000, Credit Cash 5000
- Reversal Entry (Jan 20): Debit Cash 5000, Credit Expenses 5000
- Net Effect: Project spent = 0 (correction applied)

**Available Actions**:
- ✅ View both original and reversal
- ✅ Create corrected entry (with right values)
- ❌ Modify anything (both are immutable)

**Exit Conditions**: None (permanent state).

**Duration**: Permanent.

---

#### 7️⃣ DELETED (محذوف)

**Description**: Entry was removed before approval.

**Who Can Enter**: Accountant deletes PENDING or REJECTED entry.

**Available Actions**: None (soft delete, record kept for audit).

**Why Deleted**:
- Duplicate entry
- Created by mistake
- Wrong project (easier to delete and recreate)

**Note**: Deletion marks record as deleted but keeps it in database for audit trail. Cannot delete APPROVED or POSTED entries.

---

### Transition Matrix

| **Current State** | **Target State** | **Trigger** | **Who Approves** | **Requirements** |
|-------------------|------------------|-------------|------------------|------------------|
| PENDING | APPROVED | Approve | Finance Manager | Balanced, valid project, reasonable amounts |
| PENDING | REJECTED | Reject | Finance Manager | Reason provided |
| PENDING | DELETED | Delete | Accountant | Creator only |
| APPROVED | POSTED | Post | Finance Manager | — |
| APPROVED | PENDING | Unapprove | Finance Director | Error discovered, justification |
| APPROVED | REJECTED | Reject | Finance Director | Serious error |
| POSTED | LOCKED | Lock Period | Finance Director | Period end |
| POSTED | REVERSED | Reverse | Finance Director | Justification + new entry |
| LOCKED | UNLOCKED | Unlock | Executive Director | Critical error, legal issue |
| REJECTED | DELETED | Delete | Accountant | Acknowledge rejection |

---

## 👥 EMPLOYEE ASSIGNMENT LIFECYCLE

### State Diagram

```
        ┌──────────────────────────────────────────────────┐
        │                                                  │
        │        EMPLOYEE ASSIGNMENT LIFECYCLE             │
        │                                                  │
        └──────────────────────────────────────────────────┘

  [CREATE]
     │
     ▼
  ╔═══════════╗     APPROVE     ╔═══════════╗
  ║ PROPOSED  ║ ──────────────> ║  ACTIVE   ║
  ║ (Pending) ║                 ║ (Working) ║
  ╚═══════════╝                 ╚═══════════╝
     │ │                           │ │
     │ │                           │ │
     │ │ REJECT                    │ │ ADJUST
     │ │                           │ │
     │ │                           ▼ │
     │ │         ╔═════════════╗     │
     │ └────────>║  REJECTED   ║     │
     │           ║ (Declined)  ║     │
     │           ╚═════════════╝     │
     │                               │
  DELETE                             │ COMPLETE
     │                               │
     │                               ▼
     │           ╔═════════════╗
     └──────────>║  COMPLETED  ║
                 ║ (Finished)  ║
                 ╚═════════════╝
                        │
                        │ ARCHIVE
                        ▼
                 ╔═════════════╗
                 ║  ARCHIVED   ║
                 ╚═════════════╝
```

---

### State Definitions

#### 1️⃣ PROPOSED (مقترح)

**Description**: HR Manager proposes to assign employee to project. Awaiting Project Manager approval.

**Who Can Enter**: HR Manager creates assignment → automatically PROPOSED.

**Available Actions**:
- ✅ Modify allocation %
- ✅ Modify role
- ✅ Delete assignment
- ✅ Submit for approval
- ❌ Calculate costs (not yet active)

**Validation**:
- Employee must exist
- Project must exist and be ACTIVE
- Allocation % between 1-100
- Total allocation across all projects ≤ 100%
- Start date cannot be in the past (>7 days)

**Exit Conditions**:
- **To ACTIVE**: Project Manager approves → Employee starts working on project.
- **To REJECTED**: Project Manager rejects → Requires: reason (e.g., "Wrong skill set", "Budget exceeded").
- **To DELETED**: HR Manager cancels → Before approval, can delete.

**Duration**: Typically 1-3 days (approval cycle).

---

#### 2️⃣ ACTIVE (نشط)

**Description**: Employee is working on project. Costs are calculated and charged to project budget.

**Who Can Enter**: Project Manager approves PROPOSED assignment.

**Available Actions**:
- ✅ View assignment details
- ⚠️ Adjust allocation % (requires Project Manager approval + justification)
- ✅ Complete assignment (when work finished)
- ❌ Delete (must complete instead)

**Cost Calculation**:
- Monthly cost = (Employee salary × 1.30 overhead × Allocation %) ← calculated by database trigger
- Project budget is updated monthly

**Exit Conditions**:
- **To COMPLETED**: HR Manager completes → Work finished, employee moved off project.
- **To ACTIVE** (modified): Project Manager adjusts allocation → Requires: justification (e.g., "Increased scope").

**Duration**: Typically 3-18 months (project assignment duration).

---

#### 3️⃣ COMPLETED (مكتمل)

**Description**: Employee assignment finished. Work delivered, employee released.

**Who Can Enter**: HR Manager completes ACTIVE assignment.

**Available Actions**:
- ✅ View assignment history
- ✅ Generate reports (hours worked, cost incurred)
- ✅ Archive (after retention period)
- ❌ Modify (read-only)
- ❌ Reopen (create new assignment instead)

**End Date**: Automatically set to current date when completed.

**Exit Conditions**:
- **To ARCHIVED**: System Administrator archives → After 7 years (HR retention period).

**Duration**: Permanent (until archived).

---

#### 4️⃣ REJECTED (مرفوض)

**Description**: Project Manager declined proposed assignment.

**Who Can Enter**: Project Manager rejects PROPOSED assignment.

**Available Actions**:
- ✅ View rejection reason
- ✅ Delete assignment
- ✅ Create new assignment (with corrections)
- ❌ Resubmit same assignment

**Why Rejected**:
- Employee lacks required skills
- Project budget insufficient
- Employee already over-allocated
- Project already has enough staff

**Exit Conditions**:
- **To DELETED**: HR Manager acknowledges and deletes.

**Duration**: Should be cleaned up within 1 week.

---

#### 5️⃣ ARCHIVED (أرشيف)

**Description**: Historical record kept for compliance.

**Who Can Enter**: System Administrator archives COMPLETED assignment after retention period.

**Available Actions**:
- ✅ View data (with special permission)
- ✅ Export for audit
- ❌ Modify anything

**Exit Conditions**: None (permanent state).

**Duration**: Permanent (retention: 7-50 years).

---

### Transition Matrix

| **Current State** | **Target State** | **Trigger** | **Who Approves** | **Requirements** |
|-------------------|------------------|-------------|------------------|------------------|
| PROPOSED | ACTIVE | Approve | Project Manager | Valid employee, project active, allocation valid |
| PROPOSED | REJECTED | Reject | Project Manager | Reason provided |
| PROPOSED | DELETED | Delete | HR Manager | Before approval only |
| ACTIVE | COMPLETED | Complete | HR Manager | Work finished |
| ACTIVE | ACTIVE | Adjust | Project Manager | Justification for allocation change |
| COMPLETED | ARCHIVED | Archive | System Administrator | 7 years passed |
| REJECTED | DELETED | Delete | HR Manager | Acknowledge rejection |

---

## 🗺️ GIS ASSET LIFECYCLE

### State Diagram

```
        ┌──────────────────────────────────────────────────┐
        │                                                  │
        │             GIS ASSET LIFECYCLE                  │
        │                                                  │
        └──────────────────────────────────────────────────┘

  [UPLOAD]
     │
     ▼
  ╔═══════════╗    VALIDATE     ╔═══════════╗    PUBLISH    ╔═══════════╗
  ║ UPLOADED  ║ ──────────────> ║ VALIDATED ║ ───────────> ║ PUBLISHED ║
  ║ (Draft)   ║                 ║ (Verified)║              ║ (Public)  ║
  ╚═══════════╝                 ╚═══════════╝              ╚═══════════╝
     │ │                           │ │                         │
     │ │                           │ │                         │
     │ │ REJECT                    │ │ UNPUBLISH               │ FINALIZE
     │ │                           │ │ (rare)                  │ (when project closes)
     │ │                           │ │                         │
     │ │         ╔═════════════╗   │ │                         ▼
     │ └────────>║  REJECTED   ║<──┘ │         ╔═══════════════════════╗
     │           ║  (Invalid)  ║     │         ║     FINALIZED         ║
     │           ╚═════════════╝     │         ║  (Project Closed)     ║
     │                               │         ╚═══════════════════════╝
  DELETE                             │                    │
     │                               │                    │
     │                               │ ARCHIVE (corrected)│
     │                               │                    │
     │           ╔═════════════╗     │                    │
     └──────────>║  DELETED    ║     │                    │
                 ║  (Voided)   ║     │                    │
                 ╚═════════════╝     │                    │
                                     ▼                    │
                      ╔═════════════════════╗             │
                      ║     ARCHIVED        ║<────────────┘
                      ║  (Corrected)        ║
                      ╚═════════════════════╝
```

---

### State Definitions

#### 1️⃣ UPLOADED (محمل)

**Description**: GIS asset uploaded but not yet validated for location accuracy.

**Who Can Enter**: GIS Officer uploads KMZ/KML file → automatically UPLOADED.

**Available Actions**:
- ✅ Modify metadata (description, asset type)
- ✅ Delete asset
- ✅ Submit for validation
- ❌ Publish (must validate first)

**Validation Checks (Application-level)**:
- File size <50MB
- Valid KMZ/KML format
- Parseable geometry
- Coordinates within Libya bounds (14°N-33°N, 9°E-25°E)
- Project_id exists and project is ACTIVE

**Database-level Validation (Trigger)**:
- Geometry within 50km of project location ← enforced by trigger

**Exit Conditions**:
- **To VALIDATED**: GIS Manager validates → Location accuracy confirmed.
- **To REJECTED**: GIS Manager rejects → Requires: reason (e.g., "Wrong location", "Poor quality").
- **TO DELETED**: GIS Officer deletes → Before validation only.

**Duration**: Typically 1-3 days (validation cycle).

---

#### 2️⃣ VALIDATED (مدقق)

**Description**: Asset location accuracy confirmed. Ready for publication if needed.

**Who Can Enter**: GIS Manager validates UPLOADED asset.

**Available Actions**:
- ✅ Publish to public portal (if appropriate)
- ✅ Keep internal (if sensitive)
- ⚠️ Modify geometry (requires GIS Manager approval + justification)
- ⚠️ Archive (if error discovered, create corrected version)
- ❌ Delete (must archive instead)

**Who Can View**: Internal users + project team.

**Exit Conditions**:
- **To PUBLISHED**: Technical Director publishes → Asset visible on public map.
- **To ARCHIVED**: GIS Manager archives → Requires: error discovered, corrected version uploaded.
- **To REJECTED**: GIS Manager rejects → Requires: discovered error after initial validation.

**Duration**: Typically permanent (unless corrected or project closes).

---

#### 3️⃣ PUBLISHED (منشور)

**Description**: Asset visible on public portal (e.g., national GIS portal, OpenStreetMap).

**Who Can Enter**: Technical Director publishes VALIDATED asset.

**Available Actions**:
- ✅ View asset (public access)
- ✅ Generate public reports
- ⚠️ Unpublish (if sensitive data discovered) → Requires: Executive Director approval
- ❌ Modify (immutable in public domain)
- ❌ Delete (must unpublish first)

**Who Can View**: Anyone (public access).

**Exit Conditions**:
- **To VALIDATED**: Technical Director unpublishes → Requires: data sensitivity issue, legal request.
- **To FINALIZED**: Project closes → Asset becomes part of historical record.

**Duration**: Typically permanent (public data).

---

#### 4️⃣ FINALIZED (نهائي)

**Description**: Project is closed. Asset becomes read-only historical record.

**Who Can Enter**: Project closes → All PUBLISHED or VALIDATED assets automatically FINALIZED.

**Available Actions**:
- ✅ View asset (read-only)
- ✅ Export for archive
- ❌ Modify (permanently read-only)
- ❌ Delete (historical record)

**Who Can View**: Internal users (public still sees PUBLISHED version).

**Exit Conditions**:
- **To ARCHIVED**: System Administrator archives → After retention period (permanent for infrastructure).

**Duration**: Permanent.

---

#### 5️⃣ REJECTED (مرفوض)

**Description**: Asset validation failed.

**Who Can Enter**: GIS Manager rejects UPLOADED or VALIDATED asset.

**Available Actions**:
- ✅ View rejection reason
- ✅ Delete asset
- ✅ Upload corrected version
- ❌ Resubmit same asset

**Why Rejected**:
- Location outside project area (>50km)
- Poor geometry quality
- Duplicate asset
- Wrong asset type (e.g., uploaded road as school)
- Security concern (e.g., military facility)

**Exit Conditions**:
- **To DELETED**: GIS Officer acknowledges and deletes.

**Duration**: Should be cleaned up within 1 week.

---

#### 6️⃣ ARCHIVED (أرشيف)

**Description**: Asset was corrected or superseded. Original kept for historical record.

**Who Can Enter**: GIS Manager archives VALIDATED asset when corrected version uploaded.

**Available Actions**:
- ✅ View archived asset (with special permission)
- ✅ Compare with corrected version
- ❌ Modify anything

**Why Archived**:
- Corrected version uploaded (e.g., fixed coordinates)
- Asset demolished or removed (infrastructure no longer exists)
- Better data source available (higher accuracy)

**Exit Conditions**: None (permanent state).

**Duration**: Permanent.

---

#### 7️⃣ DELETED (محذوف)

**Description**: Asset removed before validation.

**Who Can Enter**: GIS Officer deletes UPLOADED or REJECTED asset.

**Available Actions**: None (soft delete, record kept for audit).

**Why Deleted**:
- Uploaded by mistake
- Wrong file
- Duplicate upload

**Note**: Deletion marks record as deleted but keeps it in database for audit trail. Cannot delete VALIDATED or PUBLISHED assets (must archive instead).

---

### Transition Matrix

| **Current State** | **Target State** | **Trigger** | **Who Approves** | **Requirements** |
|-------------------|------------------|-------------|------------------|------------------|
| UPLOADED | VALIDATED | Validate | GIS Manager | Location accurate, good quality |
| UPLOADED | REJECTED | Reject | GIS Manager | Reason provided |
| UPLOADED | DELETED | Delete | GIS Officer | Before validation only |
| VALIDATED | PUBLISHED | Publish | Technical Director | Appropriate for public view |
| VALIDATED | ARCHIVED | Archive | GIS Manager | Error discovered, corrected version available |
| VALIDATED | REJECTED | Reject | GIS Manager | Error discovered after validation |
| PUBLISHED | VALIDATED | Unpublish | Executive Director | Data sensitivity, legal request |
| PUBLISHED | FINALIZED | Finalize | Automatic (project closes) | Project state = CLOSED |
| FINALIZED | ARCHIVED | Archive | System Administrator | Retention period passed |
| REJECTED | DELETED | Delete | GIS Officer | Acknowledge rejection |

---

## ⚙️ STATE TRANSITION RULES

### Rule 1: Atomic Transitions
**What**: State changes are transactional (all-or-nothing).

**Example**: When project closes:
- Project state → CLOSED
- All journal entries → LOCKED
- All employee assignments → COMPLETED
- All GIS assets → FINALIZED

**Implementation**: Database transaction wraps all updates. If any fails, all rollback.

---

### Rule 2: Cascading State Changes
**What**: Changing parent entity state affects child entities.

**Examples**:
- Project ACTIVE → CLOSED: All child records become read-only
- Project ON-HOLD → ACTIVE: Child records become editable again
- Employee terminated: All ACTIVE assignments → COMPLETED

**Implementation**: Database triggers + application logic.

---

### Rule 3: Prerequisite Checks
**What**: Cannot transition to target state unless prerequisites met.

**Examples**:
- Project ACTIVE → CLOSED: Requires all journal entries APPROVED or POSTED
- Journal Entry PENDING → APPROVED: Requires balanced, valid project
- Employee Assignment PROPOSED → ACTIVE: Requires total allocation ≤ 100%

**Implementation**: Application-level validation before attempting database update.

---

### Rule 4: Approval Workflow
**What**: Some transitions require multi-step approval.

**Example**: Project Closure
1. Project Manager requests (state: PENDING_CLOSURE)
2. Finance Director verifies financials (approval 1/2)
3. Executive Director approves (approval 2/2)
4. System changes state to CLOSED

**Implementation**: Approval tracking table (separate from entity table).

---

### Rule 5: Forbidden Transitions
**What**: Some state changes are never allowed.

**Examples**:
- ❌ LOCKED → PENDING (financial entries)
- ❌ FINALIZED → UPLOADED (GIS assets)
- ❌ ARCHIVED → ACTIVE (any entity)

**Implementation**: Application logic blocks these. Database constraints prevent direct SQL updates.

---

### Rule 6: Emergency Override
**What**: In exceptional cases, Executive Director can override state restrictions.

**Requirements**:
- Written justification (minimum 200 characters)
- Audit committee notification
- Full audit log
- Time-limited access (24 hours)

**Example**: Unlock financial period to correct accounting error that prevents annual close.

**Implementation**: Special "OVERRIDE" permission + comprehensive logging.

---

## 🛠️ IMPLEMENTATION NOTES

### Database Implementation

#### State Column
```sql
-- Add state column to each table
ALTER TABLE core_erp.projects 
ADD COLUMN state VARCHAR(20) DEFAULT 'DRAFT' 
CHECK (state IN ('DRAFT', 'ACTIVE', 'ON-HOLD', 'CLOSED', 'CANCELLED', 'ARCHIVED'));

ALTER TABLE finance_erp.journal_entries 
ADD COLUMN state VARCHAR(20) DEFAULT 'PENDING' 
CHECK (state IN ('PENDING', 'APPROVED', 'POSTED', 'LOCKED', 'REJECTED', 'REVERSED', 'DELETED'));

ALTER TABLE hr_erp.employee_assignments 
ADD COLUMN state VARCHAR(20) DEFAULT 'PROPOSED' 
CHECK (state IN ('PROPOSED', 'ACTIVE', 'COMPLETED', 'REJECTED', 'ARCHIVED'));

ALTER TABLE gis_data.gis_assets 
ADD COLUMN state VARCHAR(20) DEFAULT 'UPLOADED' 
CHECK (state IN ('UPLOADED', 'VALIDATED', 'PUBLISHED', 'FINALIZED', 'REJECTED', 'ARCHIVED', 'DELETED'));
```

---

#### State Transition Trigger (Example)
```sql
CREATE OR REPLACE FUNCTION validate_state_transition()
RETURNS TRIGGER AS $$
BEGIN
    -- Project: Cannot go from CLOSED to ACTIVE without Executive Director approval
    IF TG_TABLE_NAME = 'projects' AND OLD.state = 'CLOSED' AND NEW.state = 'ACTIVE' THEN
        IF NOT (SELECT has_override_permission(CURRENT_USER)) THEN
            RAISE EXCEPTION 'Cannot reopen closed project without Executive Director approval';
        END IF;
    END IF;
    
    -- Journal Entry: Cannot modify LOCKED entries
    IF TG_TABLE_NAME = 'journal_entries' AND OLD.state = 'LOCKED' THEN
        RAISE EXCEPTION 'Cannot modify locked journal entry';
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_validate_state_transitions
BEFORE UPDATE ON core_erp.projects
FOR EACH ROW EXECUTE FUNCTION validate_state_transition();
```

---

### Application Implementation

#### State Machine Class (Python Example)
```python
class ProjectStateMachine:
    """Enforce project lifecycle state transitions."""
    
    TRANSITIONS = {
        'DRAFT': ['ACTIVE', 'CANCELLED', 'DELETED'],
        'ACTIVE': ['ON-HOLD', 'CLOSED', 'CANCELLED'],
        'ON-HOLD': ['ACTIVE', 'CLOSED', 'CANCELLED'],
        'CLOSED': ['ARCHIVED', 'ACTIVE'],  # ACTIVE requires override
        'CANCELLED': ['ARCHIVED'],
        'ARCHIVED': []  # Terminal state
    }
    
    def can_transition(self, current_state: str, target_state: str, user_role: str) -> bool:
        """Check if state transition is allowed."""
        if target_state not in self.TRANSITIONS.get(current_state, []):
            return False
        
        # Special cases
        if current_state == 'CLOSED' and target_state == 'ACTIVE':
            return user_role == 'EXECUTIVE_DIRECTOR'
        
        return True
    
    def transition(self, project_id: int, target_state: str, user_id: int, reason: str):
        """Perform state transition with validation."""
        project = db.query(Project).get(project_id)
        
        if not self.can_transition(project.state, target_state, get_user_role(user_id)):
            raise InvalidTransitionError(f"Cannot transition from {project.state} to {target_state}")
        
        # Validate prerequisites
        if target_state == 'CLOSED':
            if not self._all_financials_approved(project_id):
                raise PrerequisiteError("All journal entries must be approved before closing project")
        
        # Perform transition
        old_state = project.state
        project.state = target_state
        db.commit()
        
        # Log transition
        log_state_change(project_id, old_state, target_state, user_id, reason)
        
        # Trigger cascading changes
        if target_state == 'CLOSED':
            self._cascade_project_closure(project_id)
```

---

### API Endpoints

#### State Transition Endpoint
```python
@router.post("/api/erp/projects/{project_id}/transition")
async def transition_project_state(
    project_id: int,
    target_state: str,
    reason: str,
    current_user: User = Depends(get_current_user)
):
    """Transition project to new state."""
    state_machine = ProjectStateMachine()
    
    try:
        state_machine.transition(project_id, target_state, current_user.id, reason)
        return {"success": True, "new_state": target_state}
    except InvalidTransitionError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except PrerequisiteError as e:
        raise HTTPException(status_code=409, detail=str(e))
```

---

## 📊 LIFECYCLE MONITORING

### Metrics to Track

#### Project Lifecycle Metrics
- **Average time in DRAFT**: Should be <7 days
- **Average time in ACTIVE**: Varies by project type
- **% of projects COMPLETED vs CANCELLED**: Target >90% completion rate
- **Time from closure request to approved closure**: Should be <14 days

#### Financial Entry Metrics
- **Average approval time (PENDING → APPROVED)**: Should be <24 hours
- **% of entries rejected**: Should be <10%
- **Average time to post (APPROVED → POSTED)**: Should be same day

#### Employee Assignment Metrics
- **Average approval time (PROPOSED → ACTIVE)**: Should be <3 days
- **% of assignments rejected**: Should be <15%

#### GIS Asset Metrics
- **Average validation time (UPLOADED → VALIDATED)**: Should be <3 days
- **% of assets rejected**: Should be <20% (quality improvement over time)

---

## ✅ LIFECYCLE SUMMARY

**This document establishes**:
1. ✅ Complete state machines for 4 entity types
2. ✅ 6 states for Projects (DRAFT → ARCHIVED)
3. ✅ 7 states for Journal Entries (PENDING → REVERSED)
4. ✅ 5 states for Employee Assignments (PROPOSED → ARCHIVED)
5. ✅ 7 states for GIS Assets (UPLOADED → DELETED)
6. ✅ Transition rules and prerequisites
7. ✅ Implementation guidance (database + application)

**What This Document Does NOT Do**:
- ❌ Implement technical code (that's development phase)
- ❌ Design UI (that's Phase 1E)
- ❌ Modify database schema (ERP Core is frozen)
- ❌ Define permissions (that's Phase 2: RBAC)

**Next Steps**:
1. Add state columns to database tables (migration script)
2. Implement state machine classes in application
3. Add state validation triggers
4. Create state transition API endpoints
5. Build lifecycle monitoring dashboard

---

**Document Owner**: Chief ERP Architect  
**Review Cycle**: Quarterly  
**Last Updated**: February 25, 2026  
**Next Review**: May 25, 2026

---

END OF DOCUMENT
