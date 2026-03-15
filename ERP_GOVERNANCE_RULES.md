# ERP GOVERNANCE RULES

**Version**: 1.0  
**Status**: ⚪ DRAFT  
**Date**: February 25, 2026  
**Authority**: Chief ERP Architect  
**Scope**: National Digital Employees System (Libya)

---

## 🎯 PURPOSE

This document defines **WHO** can perform **WHAT** actions in the ERP system, and **WHAT HAPPENS** when rules are violated or data is incomplete. These are organizational rules that enforce accountability, transparency, and data quality **above** the database-level constraints.

---

## 📋 TABLE OF CONTENTS

1. [Core Principles](#core-principles)
2. [Authority Matrix](#authority-matrix)
3. [Role Definitions](#role-definitions)
4. [Decision Rules](#decision-rules)
5. [Validation & Exception Handling](#validation--exception-handling)
6. [Segregation of Duties](#segregation-of-duties)
7. [Audit & Accountability](#audit--accountability)
8. [Escalation Paths](#escalation-paths)

---

## 🏛️ CORE PRINCIPLES

### Principle 1: Single Source of Truth
**Rule**: Every financial transaction, employee assignment, and GIS asset MUST be linked to exactly one Project.

**Rationale**: Projects represent real-world initiatives with defined budgets, timelines, and geographic boundaries. Without this linkage, accountability is impossible.

**Enforcement**: Database-level (foreign key constraints).

---

### Principle 2: Separation of Proposal and Approval
**Rule**: The person who creates a record CANNOT be the same person who approves it.

**Rationale**: Prevent fraud, ensure oversight, enforce checks and balances.

**Enforcement**: Application-level (this governance layer).

---

### Principle 3: Immutability After Approval
**Rule**: Once a financial entry is approved or a project is closed, it becomes read-only.

**Rationale**: Prevent retroactive tampering, ensure audit trail integrity.

**Enforcement**: Application-level (lifecycle state machine).

---

### Principle 4: Geographic Accountability
**Rule**: All GIS assets and spatial features must fall within the project's geographic area of responsibility (50km radius or within project boundaries).

**Rationale**: Prevent misattribution of infrastructure, ensure spatial accuracy.

**Enforcement**: Database-level (trigger validation).

---

### Principle 5: Transparency by Default
**Rule**: All ERP operations are logged with timestamp, user, and reason.

**Rationale**: Enable audits, detect anomalies, support accountability.

**Enforcement**: Application-level (audit trail system).

---

## 🔐 AUTHORITY MATRIX

| **Action** | **Draft** | **Active** | **Closed** | **Who Can Execute** | **Who Must Approve** |
|------------|-----------|------------|------------|---------------------|----------------------|
| **PROJECTS** |
| Create Project | ✅ | — | — | Project Manager, Director | Director |
| Modify Budget | ✅ | ⚠️ With justification | ❌ | Project Manager | Finance Director |
| Assign Location | ✅ | ❌ | ❌ | GIS Manager | Technical Director |
| Close Project | — | ✅ | — | Project Manager | Director + Finance Director |
| Delete Project | ✅ (if no data) | ❌ | ❌ | System Admin | Executive Director |
| **FINANCE** |
| Create Journal Entry | ✅ | — | — | Accountant | — |
| Approve Journal Entry | — | ✅ | — | Finance Manager | — |
| Post to Ledger | — | ✅ (if approved) | — | Finance Manager | — |
| Lock Period | — | ✅ | — | Finance Director | — |
| Reverse Entry | — | ⚠️ With justification | ❌ | Finance Director | Executive Director |
| **HR** |
| Create Employee | ✅ | — | — | HR Manager | — |
| Assign to Project | ✅ | — | — | HR Manager | Project Manager |
| Modify Allocation % | ✅ | ⚠️ With justification | ❌ | HR Manager | Project Manager |
| End Assignment | — | ✅ | — | HR Manager | Project Manager |
| **GIS** |
| Upload Asset | ✅ | — | — | GIS Officer | — |
| Validate Location | — | ✅ | — | GIS Manager | — |
| Publish to Public | — | — | ✅ | GIS Manager | Technical Director |
| Modify Geometry | ✅ | ⚠️ With justification | ❌ | GIS Officer | GIS Manager |

**Legend**:
- ✅ = Allowed
- ❌ = Blocked
- ⚠️ = Requires exceptional approval + audit log
- — = Not applicable

---

## 👥 ROLE DEFINITIONS

These are **responsibilities**, not technical permissions. Permissions will be defined in Phase 2 (RBAC implementation).

### Executive Director (المدير التنفيذي)
**Scope**: System-wide  
**Responsibilities**:
- Approve project closures
- Approve major budget revisions (>20% change)
- Approve deletion of projects with dependencies
- Access all audit logs

**Restrictions**:
- Cannot create financial entries (avoid conflict of interest)
- Cannot modify GIS data directly

**Accountability**: Reports to Board of Directors

---

### Finance Director (مدير المالية)
**Scope**: All financial operations  
**Responsibilities**:
- Approve budget allocations for projects
- Lock financial periods
- Reverse erroneous journal entries (with justification)
- Review monthly financial reports

**Restrictions**:
- Cannot approve their own journal entries
- Cannot modify project geographic boundaries

**Accountability**: Reports to Executive Director

---

### Project Manager (مدير المشروع)
**Scope**: Assigned projects only  
**Responsibilities**:
- Create and manage projects
- Approve employee assignments to their projects
- Request budget modifications
- Monitor project spending vs. budget

**Restrictions**:
- Cannot approve their own budget changes
- Cannot assign employees without HR validation
- Cannot close projects without Finance Director sign-off

**Accountability**: Reports to Director or Technical Director

---

### Finance Manager (مدير الحسابات)
**Scope**: Financial operations for assigned projects  
**Responsibilities**:
- Approve journal entries
- Post approved entries to ledger
- Generate financial reports
- Flag suspicious transactions

**Restrictions**:
- Cannot approve entries they created
- Cannot modify project budgets

**Accountability**: Reports to Finance Director

---

### HR Manager (مدير الموارد البشرية)
**Scope**: Employee lifecycle  
**Responsibilities**:
- Create employee records
- Assign employees to projects (with Project Manager approval)
- Calculate employee costs (salary + overhead)
- Monitor allocation percentages (cannot exceed 100%)

**Restrictions**:
- Cannot modify employee salaries without Finance Director approval
- Cannot assign employees to closed projects

**Accountability**: Reports to Executive Director

---

### GIS Manager (مدير نظم المعلومات الجغرافية)
**Scope**: Spatial data quality  
**Responsibilities**:
- Validate uploaded GIS assets
- Ensure assets fall within project boundaries
- Publish validated data to public portals
- Maintain spatial accuracy standards

**Restrictions**:
- Cannot modify project boundaries without Technical Director approval
- Cannot publish data before validation

**Accountability**: Reports to Technical Director

---

### GIS Officer (مسؤول GIS)
**Scope**: Data entry and upload  
**Responsibilities**:
- Upload KMZ/KML files
- Digitize spatial features
- Attach metadata to assets

**Restrictions**:
- Cannot publish data (requires GIS Manager approval)
- Cannot modify validated assets

**Accountability**: Reports to GIS Manager

---

### Accountant (محاسب)
**Scope**: Financial data entry  
**Responsibilities**:
- Create journal entries
- Attach supporting documents
- Ensure entries are balanced (debits = credits)

**Restrictions**:
- Cannot approve their own entries
- Cannot post to ledger (requires Finance Manager)

**Accountability**: Reports to Finance Manager

---

### System Administrator (مدير النظام)
**Scope**: Technical maintenance  
**Responsibilities**:
- Manage user accounts
- Monitor system health
- Execute database backups
- Apply system updates

**Restrictions**:
- Cannot modify financial or HR data
- Cannot approve business operations
- Cannot view audit logs without Executive Director approval

**Accountability**: Reports to Technical Director

---

## ⚖️ DECISION RULES

### Rule 1: Project Creation
**Trigger**: User initiates "Create Project"

**Required Data**:
- Project name (unique)
- Project type (Infrastructure / Education / Health / Other)
- Start date (cannot be in the past)
- End date (must be after start date)
- Budget (>0)
- Location (latitude, longitude within Libya)

**Validation**:
1. Check user has "Project Manager" or higher role
2. Validate location is within Libya bounds (14°N-33°N, 9°E-25°E)
3. Check project name is unique
4. Verify budget is reasonable (e.g., >1000 LYD, <1 billion LYD)

**If Valid**:
- Create project in "DRAFT" state
- Assign creating user as project owner
- Log operation with timestamp and reason

**If Invalid**:
- Return specific error message
- Log failed attempt
- Do NOT create record

**Authority**: Project Manager proposes → Director approves

---

### Rule 2: Budget Modification
**Trigger**: User modifies project budget after project is "ACTIVE"

**Required Data**:
- Project ID
- New budget amount
- Justification (minimum 50 characters)
- Supporting documents (optional but recommended)

**Validation**:
1. Check user is Project Manager for this project
2. Calculate change percentage: `|new - old| / old * 100`
3. If change > 20%: Require Finance Director approval
4. If change > 50%: Require Executive Director approval
5. Check project is not CLOSED

**If Approved**:
- Update budget
- Log old value, new value, approver, reason
- Notify stakeholders

**If Rejected**:
- Do NOT update budget
- Log rejection reason
- Notify requester

**Authority**: Project Manager requests → Finance Director approves (>20%) → Executive Director approves (>50%)

---

### Rule 3: Journal Entry Approval
**Trigger**: Accountant creates journal entry, Finance Manager approves

**Required Data**:
- Entry date
- Project ID (mandatory)
- Description
- At least 2 lines (debit and credit)
- Total debits = Total credits

**Validation**:
1. Check project exists and is ACTIVE
2. Verify entry is balanced (enforced by database trigger)
3. Check creator ≠ approver
4. Verify project budget not exceeded (warning only, not block)

**If Valid**:
- Change state from PENDING → APPROVED
- Post to ledger
- Update project spent amount
- Log approver and timestamp

**If Invalid**:
- Reject entry
- Notify creator with specific error
- Log rejection reason

**Authority**: Accountant creates → Finance Manager approves

---

### Rule 4: Employee Assignment
**Trigger**: HR Manager assigns employee to project

**Required Data**:
- Employee ID
- Project ID
- Role (e.g., "Engineer", "Surveyor", "Accountant")
- Allocation % (1-100)
- Start date

**Validation**:
1. Check project exists and is ACTIVE
2. Verify employee exists
3. Calculate total allocation across all projects for this employee
4. If total > 100%: REJECT (database constraint will also block)
5. Check employee has required skills for role (future enhancement)

**If Valid**:
- Create assignment
- Calculate monthly cost (salary × overhead × allocation%)
- Log assignment
- Notify Project Manager and employee

**If Invalid**:
- Reject with specific error
- Suggest alternative projects with capacity

**Authority**: HR Manager proposes → Project Manager approves

---

### Rule 5: GIS Asset Upload
**Trigger**: GIS Officer uploads KMZ file

**Required Data**:
- Project ID (mandatory)
- Asset type (School / Road / Clinic / Other)
- KMZ/KML file
- Description

**Validation**:
1. Check project exists and is ACTIVE
2. Parse KMZ file geometry
3. Check geometry is within Libya bounds
4. Check geometry is within 50km of project location (database trigger enforces)
5. Validate file size (<50MB)

**If Valid**:
- Extract geometries
- Store in gis_assets table
- Set state to UPLOADED
- Notify GIS Manager for validation

**If Invalid**:
- Reject upload
- Return specific error (e.g., "Geometry is 120km from project location")
- Log failed attempt

**Authority**: GIS Officer uploads → GIS Manager validates → Technical Director publishes (if public)

---

### Rule 6: Project Closure
**Trigger**: Project Manager initiates project closure

**Required Data**:
- Project ID
- Closure reason
- Final report (document)
- Confirmation all financial entries are approved

**Validation**:
1. Check all journal entries for this project are APPROVED or POSTED
2. Check all employee assignments are ended
3. Check no pending GIS assets (all VALIDATED or rejected)
4. Verify spent amount ≤ budget (warning if exceeded)

**If Valid**:
- Change project state to CLOSED
- Lock all financial entries (no more modifications)
- End all active employee assignments
- Lock GIS assets (no more uploads)
- Generate closure report
- Notify all stakeholders

**If Invalid**:
- Block closure
- Return list of pending items
- Suggest corrective actions

**Authority**: Project Manager requests → Finance Director verifies → Executive Director approves

---

## 🚨 VALIDATION & EXCEPTION HANDLING

### Missing Required Data

**Scenario**: User submits form with missing required fields

**System Response**:
1. **Do NOT save partial record** (database constraints will prevent it anyway)
2. Return user-friendly error: "Cannot create project without location. Please provide latitude and longitude within Libya."
3. Highlight missing fields in UI
4. Log validation failure (for analytics, not punishment)

**No Escalation Needed**: This is normal data entry error.

---

### Invalid Data Format

**Scenario**: User enters text in numeric field, or date in wrong format

**System Response**:
1. **Block at UI level** (before database)
2. Show inline validation: "Budget must be a positive number"
3. Provide example: "Example: 1500000 (for 1.5 million LYD)"
4. Log validation failure

**No Escalation Needed**: This is data quality issue.

---

### Constraint Violation

**Scenario**: Database rejects operation (e.g., FK violation, CHECK constraint failed)

**System Response**:
1. **Catch database error**
2. Translate technical error to business language:
   - `foreign key violation on project_id` → "The project you selected does not exist or has been deleted. Please select a valid project."
   - `check constraint "allocation_percentage"` → "Employee allocation cannot exceed 100%. Current total: 85%. You attempted: 30%."
   - `unbalanced journal entry` → "Journal entry must be balanced. Total debits: 5000 LYD. Total credits: 4800 LYD. Difference: 200 LYD."
3. Log error with full context (user, timestamp, attempted operation)
4. Suggest corrective action

**Escalation**: If same user triggers same error >5 times in 1 hour → Notify supervisor (potential training issue or malicious activity)

---

### Authorization Failure

**Scenario**: User attempts action they don't have authority for

**System Response**:
1. **Block operation immediately**
2. Show message: "You do not have permission to approve journal entries. Please contact Finance Manager."
3. Log unauthorized attempt with:
   - User ID
   - Attempted action
   - Timestamp
   - IP address
4. Do NOT reveal sensitive data in error message

**Escalation**: If same user attempts unauthorized action >3 times in 1 day → Notify System Administrator (potential security issue)

---

### Business Rule Violation

**Scenario**: Operation is technically valid but violates business logic (e.g., project budget exceeded)

**System Response**:
1. **Show warning** (not error, if soft rule)
2. Example: "⚠️ Warning: Project budget is 5,000,000 LYD. Current spending: 4,800,000 LYD. This entry will bring total to 5,200,000 LYD (104% of budget). Proceed anyway?"
3. If user confirms:
   - Allow operation
   - Log override with justification
   - Flag for audit review
4. If user cancels:
   - Abort operation
   - Log cancellation

**Escalation**: If project exceeds budget by >10% → Automatic notification to Finance Director

---

### Duplicate Data

**Scenario**: User attempts to create record that already exists (e.g., duplicate project name)

**System Response**:
1. **Block creation**
2. Show message: "A project named 'Tripoli Schools Renovation' already exists (ID: 15, Status: ACTIVE). Did you mean to update that project instead?"
3. Provide link to existing record
4. Offer "Create Anyway" option (appends timestamp to name)

**No Escalation Needed**: Normal operational scenario.

---

### Orphan Data Prevention

**Scenario**: User attempts to delete project that has dependencies

**System Response**:
1. **Query database function**: `can_delete_project(project_id)`
2. If function returns error list:
   - Block deletion
   - Show dependencies: "Cannot delete project. It has: 17 journal entries, 5 employees, 3 GIS assets. Please archive these first or contact System Administrator."
3. Suggest alternative: "Archive" instead of "Delete"

**Escalation**: If user insists on deletion → Requires Executive Director approval + manual cleanup

---

### Geographic Validation Failure

**Scenario**: GIS asset uploaded with location outside project area

**System Response**:
1. **Database trigger rejects** (automatic)
2. Application catches error and translates:
   - "Asset location (32.8°N, 13.2°E) is 73.4km from project location (32.9°N, 13.4°E). Maximum allowed distance: 50km. Please verify coordinates or request project boundary expansion."
3. Show map visualization with:
   - Project location (blue pin)
   - Attempted asset location (red pin)
   - 50km radius circle
4. Suggest corrective actions:
   - Correct coordinates
   - Assign to different project
   - Request boundary expansion

**Escalation**: If coordinates are correct → GIS Manager can request Technical Director to expand project boundary

---

## 🔒 SEGREGATION OF DUTIES

### Principle
**No single person can complete a full transaction cycle alone.**

### Implementation

#### Financial Transactions
1. **Accountant**: Creates journal entry (state: PENDING)
2. **Finance Manager**: Approves journal entry (state: APPROVED)
3. **Finance Manager**: Posts to ledger (state: POSTED)
4. **Finance Director**: Locks period (state: LOCKED)

**Rule**: Accountant ≠ Finance Manager ≠ Finance Director

---

#### Project Lifecycle
1. **Project Manager**: Creates project (state: DRAFT)
2. **Director**: Approves project (state: ACTIVE)
3. **Finance Manager**: Monitors budget
4. **Project Manager**: Requests closure (state: PENDING_CLOSURE)
5. **Finance Director**: Verifies finances
6. **Executive Director**: Approves closure (state: CLOSED)

**Rule**: Creator ≠ Approver ≠ Closer

---

#### GIS Data Publication
1. **GIS Officer**: Uploads asset (state: UPLOADED)
2. **GIS Manager**: Validates location (state: VALIDATED)
3. **Technical Director**: Approves publication (state: PUBLISHED)

**Rule**: Uploader ≠ Validator ≠ Publisher

---

#### Employee Assignments
1. **HR Manager**: Proposes assignment (state: PROPOSED)
2. **Project Manager**: Approves for their project (state: APPROVED)
3. **HR Manager**: Activates assignment (state: ACTIVE)

**Rule**: HR Manager ≠ Project Manager

---

### Exception Handling
**Scenario**: Small office with limited staff (e.g., only 1 Finance Manager)

**Temporary Workaround**:
- Allow role combination with explicit approval from Executive Director
- Log every operation with "ELEVATED_PRIVILEGES" flag
- Require weekly audit review
- Plan to hire additional staff

**Long-term Solution**: Hire adequate staff to maintain segregation

---

## 📊 AUDIT & ACCOUNTABILITY

### What Gets Logged

#### Every Operation Logs:
1. **Who**: User ID + Full Name
2. **What**: Action performed (e.g., "Created Project", "Approved Journal Entry")
3. **When**: Timestamp (UTC + Libya local time)
4. **Where**: IP address + Location (if available)
5. **Why**: Reason or justification (if required)
6. **Result**: Success or failure + error message if failed

#### Sensitive Operations Log Additionally:
- Old value vs. new value (for updates)
- Approver ID (for approvals)
- Document attachments (for financial entries)

---

### Audit Trail Requirements

#### Financial Operations (Retention: 10 years)
- All journal entries (created, modified, approved, posted, reversed)
- Budget modifications (old, new, approver, reason)
- Period locks (who locked, when)

#### HR Operations (Retention: 7 years)
- Employee assignments (created, modified, ended)
- Salary changes
- Allocation percentage changes

#### GIS Operations (Retention: Permanent)
- Asset uploads (who, when, coordinates)
- Geometry modifications
- Publication events

#### System Operations (Retention: 3 years)
- User logins
- Failed authorization attempts
- System configuration changes

---

### Audit Reports

#### Daily Reports (Automatic)
- Failed login attempts (>5)
- Authorization failures (>10)
- Constraint violations (>20)
- Budget overruns (>5%)

#### Weekly Reports (Automatic)
- Top 10 active users
- Top 10 projects by spending
- Pending approvals (>7 days old)
- Orphan data detection

#### Monthly Reports (Automatic)
- Financial summary by project
- Employee allocation analysis
- GIS asset growth
- System performance metrics

#### On-Demand Reports (Manual)
- Full audit trail for specific project
- User activity report
- Compliance verification
- Anomaly investigation

---

### Anomaly Detection (Automated)

#### Pattern 1: Unusual Spending
**Rule**: Flag if project spends >30% of budget in single day

**Action**:
- Send alert to Finance Manager
- Require justification from Project Manager
- Review transaction details

---

#### Pattern 2: Rapid Journal Entries
**Rule**: Flag if user creates >50 journal entries in 1 hour

**Action**:
- Check for data import (legitimate)
- Check for automation script (investigate)
- Check for data entry error (provide training)

---

#### Pattern 3: After-Hours Operations
**Rule**: Flag financial operations between 11 PM - 5 AM (Libya time)

**Action**:
- Log with "AFTER_HOURS" flag
- Require justification
- Review next business day

---

#### Pattern 4: Geographic Anomalies
**Rule**: Flag if GIS asset is >45km from project (approaching 50km limit)

**Action**:
- Notify GIS Manager
- Verify coordinates
- Check for measurement error

---

#### Pattern 5: Employee Over-Allocation
**Rule**: Flag if employee allocation approaches 100%

**Action**:
- Alert HR Manager when total >90%
- Block new assignments at 100% (database constraint)
- Suggest reducing allocation on other projects

---

## 🚨 ESCALATION PATHS

### Level 1: Operational Issues
**Examples**: Data entry error, missing field, format issue  
**Handler**: User's direct supervisor  
**Response Time**: Same day  
**Resolution**: Training, correction, guidance

---

### Level 2: Business Rule Violations
**Examples**: Budget overrun, duplicate data, authorization failure  
**Handler**: Department Manager (Finance Manager, HR Manager, GIS Manager)  
**Response Time**: 1-2 business days  
**Resolution**: Approval, rejection with reason, process adjustment

---

### Level 3: System Integrity Issues
**Examples**: Constraint violation loop, orphan data detected, trigger failure  
**Handler**: System Administrator + Technical Director  
**Response Time**: 4 hours  
**Resolution**: Database investigation, data cleanup, bug report

---

### Level 4: Security Incidents
**Examples**: Multiple unauthorized access attempts, suspicious activity  
**Handler**: Security Officer + Executive Director  
**Response Time**: Immediate  
**Resolution**: Account suspension, investigation, legal action if needed

---

### Level 5: Strategic Decisions
**Examples**: Major budget revision, project deletion, system-wide policy change  
**Handler**: Executive Director + Board of Directors  
**Response Time**: 1-2 weeks  
**Resolution**: Formal approval, policy document, system update

---

## 📝 GOVERNANCE CHECKLIST

Before any operation, verify:

- [ ] User has authority for this action (Authority Matrix)
- [ ] Required data is present and valid (Decision Rules)
- [ ] Operation does not violate segregation of duties
- [ ] Operation will be logged for audit
- [ ] Error handling is graceful and informative
- [ ] Escalation path is clear if operation fails

---

## 🔄 GOVERNANCE UPDATES

### Who Can Modify These Rules
- **Minor clarifications**: Technical Director
- **Process changes**: Department Managers (with Executive Director approval)
- **Structural changes**: Executive Director + Board of Directors

### Change Process
1. Propose change with justification
2. Review by affected departments
3. Pilot in test environment
4. Formal approval
5. Update documentation
6. Train users
7. Deploy to production

### Version Control
- All changes tracked in Git
- Major versions (1.0, 2.0) require board approval
- Minor versions (1.1, 1.2) require executive approval

---

## 📞 CONTACTS

| **Issue Type** | **Contact** | **Expected Response** |
|----------------|-------------|----------------------|
| Data entry error | Direct Supervisor | Same day |
| Budget approval | Finance Director | 2 business days |
| System error | System Administrator | 4 hours |
| Security incident | Executive Director | Immediate |
| Policy clarification | Technical Director | 1 business day |

---

## ✅ GOVERNANCE SUMMARY

**This document establishes**:
1. ✅ Clear authority for every operation (Authority Matrix)
2. ✅ Role-based responsibilities (8 roles defined)
3. ✅ Decision rules for complex operations (6 major rules)
4. ✅ Exception handling for 8 common scenarios
5. ✅ Segregation of duties for 4 critical processes
6. ✅ Comprehensive audit requirements
7. ✅ 5-level escalation structure

**What This Document Does NOT Do**:
- ❌ Define technical permissions (that's Phase 2: RBAC)
- ❌ Design user interface (that's Phase 1E)
- ❌ Modify database structure (ERP Core is frozen)
- ❌ Implement write-enabled AI (governance readiness only)

**Next Steps**:
1. Review with stakeholders (Finance, HR, GIS, Technical)
2. Pilot with limited users (1-2 months)
3. Adjust based on feedback
4. Formalize as official policy
5. Implement in application layer

---

**Document Owner**: Chief ERP Architect  
**Review Cycle**: Quarterly  
**Last Updated**: February 25, 2026  
**Next Review**: May 25, 2026

---

END OF DOCUMENT
