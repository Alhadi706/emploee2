# ERP ASSISTANT READINESS

**Version**: 1.0  
**Status**: ⚪ DRAFT  
**Date**: February 25, 2026  
**Authority**: Chief ERP Architect  
**Scope**: National Digital Employees System (Libya)

---

## 🎯 PURPOSE

This document defines how an **AI Assistant** can safely interact with the ERP system to provide **read-only intelligence**. The assistant can query data, generate reports, detect anomalies, and answer "why" questions—but **CANNOT** create, modify, or delete any records.

---

## 📋 TABLE OF CONTENTS

1. [Assistant Principles](#assistant-principles)
2. [Read-Only Access Patterns](#read-only-access-patterns)
3. [Report Generation Capabilities](#report-generation-capabilities)
4. [Anomaly Detection Rules](#anomaly-detection-rules)
5. [Explainability ("Why" Questions)](#explainability-why-questions)
6. [Query Safety Rules](#query-safety-rules)
7. [Integration Architecture](#integration-architecture)
8. [Example Interactions](#example-interactions)

---

## 🏛️ ASSISTANT PRINCIPLES

### Principle 1: Read-Only by Design
**Rule**: The assistant has **zero write permissions** at the database level.

**Implementation**:
- Database user `erp_assistant` has `SELECT` only (no `INSERT`, `UPDATE`, `DELETE`)
- Application API blocks all mutation operations from assistant context
- UI clearly marks assistant responses as "informational only"

**Rationale**: Prevent accidental or malicious data modification. Assistant is an advisor, not an operator.

---

### Principle 2: Respect Governance Rules
**Rule**: The assistant understands and respects organizational hierarchy. It cannot suggest actions that violate governance.

**Example**:
- ❌ Bad: "I'll approve this journal entry for you."
- ✅ Good: "This journal entry is in PENDING state. According to governance rules, Finance Manager must review and approve it. Would you like me to notify the Finance Manager?"

**Implementation**: Assistant has access to governance rules document and references it in responses.

---

### Principle 3: Transparency & Citations
**Rule**: The assistant always cites the source of its information (data + rule).

**Example**:
- ❌ Bad: "Project is over budget."
- ✅ Good: "Project 'Tripoli Schools' (ID: 15) has spent 5,200,000 LYD against budget of 5,000,000 LYD (104%). Source: finance_erp.journal_entries aggregated by project_id=15."

**Rationale**: Enable verification, build trust, support audit trail.

---

### Principle 4: Context-Aware Responses
**Rule**: The assistant considers user role, project context, and current state before answering.

**Example**:
- If user is Project Manager: Show projects they manage
- If user is Accountant: Show pending journal entries for their projects
- If user is GIS Officer: Show uploaded assets awaiting validation

**Implementation**: User context passed to assistant with every query.

---

### Principle 5: Proactive Guidance
**Rule**: The assistant suggests next actions based on current state, but never executes them.

**Example**:
- "You have 3 journal entries in PENDING state for >48 hours. Governance rules recommend approval within 24 hours. Would you like to review them?"

**Rationale**: Help users navigate complex ERP workflows without doing the work for them.

---

## 🔍 READ-ONLY ACCESS PATTERNS

### Pattern 1: Project Summary Query

**User Intent**: "Show me details of Project 15"

**Assistant Query**:
```sql
SELECT 
    p.project_id,
    p.project_name,
    p.project_type,
    p.state,
    p.budget,
    p.start_date,
    p.end_date,
    p.location_latitude,
    p.location_longitude,
    COALESCE(SUM(jel.amount), 0) AS total_spent,
    p.budget - COALESCE(SUM(jel.amount), 0) AS remaining_budget,
    (COALESCE(SUM(jel.amount), 0) / p.budget * 100) AS percent_spent
FROM core_erp.projects p
LEFT JOIN finance_erp.journal_entries je ON je.project_id = p.project_id
LEFT JOIN finance_erp.journal_entry_lines jel ON jel.entry_id = je.entry_id 
    AND jel.account_code LIKE '5%'  -- Expense accounts
WHERE p.project_id = 15
GROUP BY p.project_id;
```

**Assistant Response**:
```
Project: Tripoli Schools Renovation (ID: 15)
State: ACTIVE
Type: Education
Budget: 5,000,000 LYD
Spent: 4,800,000 LYD (96%)
Remaining: 200,000 LYD
Timeline: Jan 1, 2026 → Dec 31, 2026
Location: 32.8872°N, 13.1913°E (Tripoli)

📊 Financial Health: ⚠️ Warning - 96% budget used with 10 months remaining.
👥 Team: 5 employees assigned (view details)
🗺️ Assets: 3 GIS assets published
```

---

### Pattern 2: Budget Status Across All Projects

**User Intent**: "Which projects are over budget?"

**Assistant Query**:
```sql
SELECT 
    p.project_id,
    p.project_name,
    p.budget,
    COALESCE(SUM(CASE WHEN jel.account_code LIKE '5%' THEN jel.amount ELSE 0 END), 0) AS total_spent,
    (COALESCE(SUM(CASE WHEN jel.account_code LIKE '5%' THEN jel.amount ELSE 0 END), 0) / p.budget * 100) AS percent_spent
FROM core_erp.projects p
LEFT JOIN finance_erp.journal_entries je ON je.project_id = p.project_id AND je.state IN ('POSTED', 'LOCKED')
LEFT JOIN finance_erp.journal_entry_lines jel ON jel.entry_id = je.entry_id
WHERE p.state = 'ACTIVE'
GROUP BY p.project_id, p.project_name, p.budget
HAVING COALESCE(SUM(CASE WHEN jel.account_code LIKE '5%' THEN jel.amount ELSE 0 END), 0) > p.budget
ORDER BY percent_spent DESC;
```

**Assistant Response**:
```
⚠️ 2 active projects are currently over budget:

1. **Benghazi Roads** (ID: 12)
   - Budget: 7,500,000 LYD
   - Spent: 8,100,000 LYD (108%)
   - Overage: 600,000 LYD
   - Action: Requires Finance Director approval for budget revision

2. **Misrata Health Clinics** (ID: 18)
   - Budget: 4,200,000 LYD  
   - Spent: 4,350,000 LYD (103.6%)
   - Overage: 150,000 LYD
   - Action: Review with Project Manager

📋 Governance Note: Budget overages >10% require Executive Director approval (ERP_GOVERNANCE_RULES.md, Rule 2).
```

---

### Pattern 3: Pending Approvals

**User Intent**: "What's waiting for my approval?"

**Assistant Query** (Context: User is Finance Manager):
```sql
SELECT 
    je.entry_id,
    je.entry_date,
    p.project_name,
    je.description,
    SUM(CASE WHEN jel.debit_credit = 'D' THEN jel.amount ELSE 0 END) AS total_amount,
    je.created_by,
    je.created_at,
    EXTRACT(HOUR FROM (NOW() - je.created_at)) AS hours_pending
FROM finance_erp.journal_entries je
JOIN finance_erp.journal_entry_lines jel ON jel.entry_id = je.entry_id
JOIN core_erp.projects p ON p.project_id = je.project_id
WHERE je.state = 'PENDING'
AND p.project_id IN (SELECT project_id FROM user_project_access WHERE user_id = :current_user_id)
GROUP BY je.entry_id, je.entry_date, p.project_name, je.description, je.created_by, je.created_at
ORDER BY je.created_at ASC;
```

**Assistant Response**:
```
📬 You have 4 journal entries awaiting approval:

1. **Entry #237** - Office Supplies Purchase
   - Project: Tripoli Schools
   - Amount: 1,200 LYD
   - Created by: Accountant Ahmed (24 hours ago)
   - ⚠️ Exceeds recommended approval time (24h)

2. **Entry #238** - Equipment Rental  
   - Project: Benghazi Roads
   - Amount: 15,000 LYD
   - Created by: Accountant Fatima (18 hours ago)

3. **Entry #239** - Contractor Payment
   - Project: Tripoli Schools
   - Amount: 250,000 LYD
   - Created by: Accountant Ahmed (6 hours ago)
   - 🔴 High value - Review carefully

4. **Entry #240** - Employee Salaries
   - Project: Misrata Health Clinics
   - Amount: 45,000 LYD
   - Created by: Accountant Sarah (2 hours ago)

💡 Tip: Review Entry #237 first (oldest pending).
```

---

### Pattern 4: Employee Allocation Analysis

**User Intent**: "Is Employee 42 over-allocated?"

**Assistant Query**:
```sql
SELECT 
    e.employee_id,
    e.full_name,
    ea.project_id,
    p.project_name,
    ea.allocation_percentage,
    ea.role,
    ea.state
FROM hr_erp.employees e
JOIN hr_erp.employee_assignments ea ON ea.employee_id = e.employee_id
JOIN core_erp.projects p ON p.project_id = ea.project_id
WHERE e.employee_id = 42
AND ea.state = 'ACTIVE'
ORDER BY ea.allocation_percentage DESC;

-- Calculate total
SELECT SUM(allocation_percentage) AS total_allocation
FROM hr_erp.employee_assignments
WHERE employee_id = 42 AND state = 'ACTIVE';
```

**Assistant Response**:
```
Employee: **Ali Mohammed** (ID: 42)
Role: Civil Engineer
Status: ✅ Within allocation limits

Current Assignments:
1. **Tripoli Schools** - 60% (Senior Engineer)
2. **Benghazi Roads** - 30% (Technical Reviewer)

Total Allocation: **90%** / 100%
Available Capacity: **10%**

📊 Analysis:
- Current allocation is healthy (90% is optimal)
- Can accept 1 more small assignment (≤10%)
- Database constraint prevents over-allocation (enforced by trigger)

💡 Governance Note: Total allocation cannot exceed 100% (hr_erp.employee_assignments CHECK constraint).
```

---

### Pattern 5: GIS Asset Validation Queue

**User Intent**: "Show me GIS assets waiting for validation"

**Assistant Query** (Context: User is GIS Manager):
```sql
SELECT 
    ga.asset_id,
    ga.asset_type,
    p.project_name,
    ga.description,
    ga.created_by,
    ga.created_at,
    ST_AsText(ga.geometry) AS location,
    ST_Distance(
        ga.geometry::geography, 
        ST_SetSRID(ST_MakePoint(p.location_longitude, p.location_latitude), 4326)::geography
    ) / 1000 AS distance_from_project_km
FROM gis_data.gis_assets ga
JOIN core_erp.projects p ON p.project_id = ga.project_id
WHERE ga.state = 'UPLOADED'
ORDER BY ga.created_at ASC;
```

**Assistant Response**:
```
🗺️ 5 GIS assets awaiting validation:

1. **School Building** (Asset #89)
   - Project: Tripoli Schools
   - Location: 32.8912°N, 13.1876°E
   - Distance from project: 2.4 km (✅ within 50km limit)
   - Uploaded by: GIS Officer Khaled (3 days ago)
   - ⚠️ Exceeds recommended validation time (3 days)

2. **Road Segment** (Asset #90)
   - Project: Benghazi Roads
   - Location: 32.1195°N, 20.0859°E
   - Distance from project: 45.7 km (⚠️ near 50km limit)
   - Uploaded by: GIS Officer Amira (2 days ago)
   - 🔍 Verify location accuracy

3. **Health Clinic** (Asset #91)
   - Project: Misrata Health Clinics
   - Location: 32.3754°N, 15.0877°E
   - Distance from project: 8.3 km (✅ normal)
   - Uploaded by: GIS Officer Khaled (1 day ago)

4. **Water Tank** (Asset #92)
   - Project: Tripoli Schools
   - Location: 32.8801°N, 13.1998°E
   - Distance from project: 1.1 km (✅ normal)
   - Uploaded by: GIS Officer Khaled (12 hours ago)

5. **Hospital Wing** (Asset #93)
   - Project: Misrata Health Clinics
   - Location: 32.3698°N, 15.0934°E
   - Distance from project: 9.1 km (✅ normal)
   - Uploaded by: GIS Officer Amira (6 hours ago)

💡 Recommendation: Validate Asset #89 first (oldest). Carefully verify Asset #90 location (near distance limit).
```

---

## 📊 REPORT GENERATION CAPABILITIES

### Report 1: Project Financial Summary

**User Request**: "Generate financial report for Project 15"

**Assistant Process**:
1. Query project details
2. Aggregate journal entries by account type
3. Calculate budget utilization
4. Identify top expenses
5. Generate narrative summary

**Generated Report**:
```markdown
# FINANCIAL SUMMARY REPORT
**Project**: Tripoli Schools Renovation (ID: 15)  
**Period**: Jan 1, 2026 - Feb 25, 2026  
**Generated**: Feb 25, 2026 14:30 Libya Time  
**Generated by**: ERP AI Assistant

---

## BUDGET OVERVIEW
| Metric | Amount (LYD) | Percentage |
|--------|--------------|------------|
| Total Budget | 5,000,000 | 100% |
| Spent to Date | 4,800,000 | 96% |
| Remaining | 200,000 | 4% |
| Committed (Pending) | 50,000 | 1% |
| Available | 150,000 | 3% |

⚠️ **Status**: HIGH RISK - Only 4% budget remaining with 10 months left in project.

---

## SPENDING BY CATEGORY
| Account | Description | Spent (LYD) | % of Budget |
|---------|-------------|-------------|-------------|
| 5100 | Salaries | 1,800,000 | 36% |
| 5200 | Contractors | 2,200,000 | 44% |
| 5300 | Equipment | 450,000 | 9% |
| 5400 | Materials | 250,000 | 5% |
| 5500 | Travel | 50,000 | 1% |
| 5900 | Miscellaneous | 50,000 | 1% |

🔍 **Analysis**: Contractor costs (44%) are highest expense. Consider reviewing contractor agreements.

---

## TOP 5 LARGEST EXPENSES
1. **Contractor Payment #3** - 500,000 LYD (Jan 20, 2026)
2. **Contractor Payment #2** - 450,000 LYD (Jan 15, 2026)
3. **Equipment Purchase** - 320,000 LYD (Feb 5, 2026)
4. **Monthly Salaries (Jan)** - 180,000 LYD (Jan 31, 2026)
5. **Contractor Payment #4** - 150,000 LYD (Feb 10, 2026)

---

## RECOMMENDATIONS
1. **Budget Revision**: Consider requesting budget increase or reducing scope. Current trajectory suggests overrun.
2. **Spending Control**: Implement approval threshold for expenses >10,000 LYD.
3. **Contractor Review**: Top 3 expenses are contractor payments. Review contractor invoices for accuracy.
4. **Monthly Monitoring**: Schedule weekly budget review meetings with Finance Manager.

---

## GOVERNANCE NOTES
- Budget revision >20% requires Finance Director approval (ERP_GOVERNANCE_RULES.md, Rule 2)
- If budget exceeded by >10%, automatic notification to Finance Director
- Project closure requires all journal entries in APPROVED or POSTED state

---

**Data Source**: finance_erp.journal_entries, finance_erp.journal_entry_lines  
**Report Accuracy**: Based on POSTED and LOCKED entries only (PENDING entries shown separately)
```

---

### Report 2: Employee Utilization Report

**User Request**: "Show me employee utilization across all projects"

**Generated Report**:
```markdown
# EMPLOYEE UTILIZATION REPORT
**Period**: February 2026  
**Generated**: Feb 25, 2026 14:45 Libya Time

---

## UTILIZATION SUMMARY
| Metric | Count | Percentage |
|--------|-------|------------|
| Total Employees | 77 | 100% |
| Fully Allocated (90-100%) | 45 | 58% |
| Partially Allocated (50-89%) | 22 | 29% |
| Under-Utilized (<50%) | 8 | 10% |
| Unassigned (0%) | 2 | 3% |

---

## OVER-UTILIZED EMPLOYEES (⚠️ AT CAPACITY)
| Employee | Current Allocation | Projects |
|----------|-------------------|----------|
| Ali Mohammed | 90% | Tripoli Schools (60%), Benghazi Roads (30%) |
| Fatima Hassan | 95% | Misrata Health (70%), Tripoli Schools (25%) |
| Ahmed Salim | 100% | Benghazi Roads (100%) |

💡 **Note**: These employees cannot accept new assignments without reducing current allocations.

---

## UNDER-UTILIZED EMPLOYEES (📊 CAPACITY AVAILABLE)
| Employee | Current Allocation | Available | Skills |
|----------|-------------------|-----------|--------|
| Omar Khalil | 40% | 60% | Civil Engineer, GIS |
| Layla Ibrahim | 35% | 65% | Accountant |
| Mustafa Said | 20% | 80% | Surveyor |

💡 **Recommendation**: Consider assigning these employees to new projects to maximize resource utilization.

---

## UNASSIGNED EMPLOYEES (🔴 IDLE)
1. **Nour Abdullah** - Accountant (Hired Feb 1, 2026) - NEW HIRE
2. **Yusuf Ahmed** - GIS Officer (Assignment ended Feb 20, 2026) - AVAILABLE

💡 **Action Required**: HR Manager should assign these employees to active projects.

---

**Data Source**: hr_erp.employees, hr_erp.employee_assignments  
**Allocation Constraint**: Database enforces max 100% allocation per employee
```

---

### Report 3: GIS Asset Inventory

**User Request**: "Generate GIS asset inventory report"

**Generated Report**:
```markdown
# GIS ASSET INVENTORY REPORT
**Generated**: Feb 25, 2026 15:00 Libya Time

---

## ASSET SUMMARY BY STATE
| State | Count | Percentage |
|-------|-------|------------|
| UPLOADED (Awaiting Validation) | 5 | 26% |
| VALIDATED (Ready for Publication) | 8 | 42% |
| PUBLISHED (Public) | 4 | 21% |
| FINALIZED (Project Closed) | 2 | 11% |
| **TOTAL** | **19** | **100%** |

---

## ASSETS BY TYPE
| Asset Type | Count | Public | Internal |
|------------|-------|--------|----------|
| School | 6 | 2 | 4 |
| Road | 5 | 1 | 4 |
| Health Clinic | 4 | 1 | 3 |
| Water Infrastructure | 3 | 0 | 3 |
| Other | 1 | 0 | 1 |

---

## ASSETS BY PROJECT
| Project | Assets | UPLOADED | VALIDATED | PUBLISHED |
|---------|--------|----------|-----------|-----------|
| Tripoli Schools | 8 | 2 | 4 | 2 |
| Benghazi Roads | 5 | 1 | 2 | 2 |
| Misrata Health Clinics | 6 | 2 | 2 | 0 |

---

## VALIDATION QUEUE (⏳ PENDING)
- Average validation time: 2.8 days
- Oldest pending: 3 days (Asset #89)
- ⚠️ 1 asset near distance limit (45.7km from project)

---

## GEOGRAPHIC COVERAGE
- Total area covered: ~1,200 km² (based on 50km radius per project)
- Regions: Tripoli, Benghazi, Misrata
- All assets within Libya bounds: ✅ YES
- Assets violating 50km project radius: ❌ NONE (enforced by database trigger)

---

**Data Source**: gis_data.gis_assets  
**Geographic Validation**: Enforced by trigger validate_feature_in_project_area()
```

---

## 🚨 ANOMALY DETECTION RULES

The assistant continuously monitors ERP data for anomalies and proactively alerts users.

---

### Anomaly 1: Budget Overrun Trajectory

**Detection Rule**:
```sql
-- Flag projects spending >30% of budget in first 20% of timeline
SELECT project_id, project_name
FROM (
    SELECT 
        p.project_id,
        p.project_name,
        p.budget,
        SUM(jel.amount) AS spent,
        (SUM(jel.amount) / p.budget * 100) AS percent_spent,
        (EXTRACT(DAYS FROM (CURRENT_DATE - p.start_date)) / 
         EXTRACT(DAYS FROM (p.end_date - p.start_date)) * 100) AS percent_timeline
    FROM core_erp.projects p
    LEFT JOIN finance_erp.journal_entries je ON je.project_id = p.project_id
    LEFT JOIN finance_erp.journal_entry_lines jel ON jel.entry_id = je.entry_id AND jel.account_code LIKE '5%'
    WHERE p.state = 'ACTIVE'
    GROUP BY p.project_id
) subq
WHERE percent_spent > percent_timeline * 1.5;  -- Spending 50% faster than timeline
```

**Alert Example**:
```
🔴 ANOMALY DETECTED: Budget Overrun Risk

Project: **Tripoli Schools** (ID: 15)
- Budget: 5,000,000 LYD
- Spent: 4,800,000 LYD (96%)
- Timeline: 55 days / 365 days (15% complete)
- **Issue**: Spent 96% of budget but only 15% through timeline

📈 Projection: At current rate, project will exceed budget by ~540% by Dec 31.

🚨 **Action Required**:
1. Review spending with Project Manager
2. Identify cost overrun causes
3. Prepare budget revision request
4. Consider project scope reduction

📋 Governance: Budget revision >20% requires Finance Director approval.
```

---

### Anomaly 2: Duplicate Journal Entries

**Detection Rule**:
```sql
-- Flag entries with identical amount, date, and project within 24 hours
SELECT 
    je1.entry_id AS entry1,
    je2.entry_id AS entry2,
    je1.project_id,
    je1.entry_date,
    SUM(jel1.amount) AS amount,
    je1.created_by
FROM finance_erp.journal_entries je1
JOIN finance_erp.journal_entry_lines jel1 ON jel1.entry_id = je1.entry_id
JOIN finance_erp.journal_entries je2 ON 
    je2.project_id = je1.project_id 
    AND je2.entry_date = je1.entry_date
    AND je2.entry_id > je1.entry_id  -- Avoid duplicate pairs
    AND je2.created_at BETWEEN je1.created_at AND je1.created_at + INTERVAL '24 hours'
JOIN finance_erp.journal_entry_lines jel2 ON jel2.entry_id = je2.entry_id
WHERE je1.state NOT IN ('DELETED', 'REJECTED')
AND je2.state NOT IN ('DELETED', 'REJECTED')
GROUP BY je1.entry_id, je2.entry_id, je1.project_id, je1.entry_date, je1.created_by
HAVING SUM(jel1.amount) = SUM(jel2.amount);
```

**Alert Example**:
```
⚠️ ANOMALY DETECTED: Possible Duplicate Entry

Entry #237 and Entry #238:
- Project: Tripoli Schools
- Date: Feb 24, 2026
- Amount: 1,200 LYD (Debits), 1,200 LYD (Credits)
- Description: "Office Supplies Purchase" (both)
- Created by: Accountant Ahmed (1 hour apart)

🔍 **Possible Issue**: Duplicate entry created by mistake

💡 **Recommendation**:
1. Review both entries with Accountant Ahmed
2. If duplicate, REJECT one entry
3. If legitimately two separate purchases, add distinguishing details to descriptions

📋 Governance: Finance Manager can reject entries before approval.
```

---

### Anomaly 3: Geographic Outlier

**Detection Rule**:
```sql
-- Flag GIS assets >40km from project (approaching 50km limit)
SELECT 
    ga.asset_id,
    ga.asset_type,
    p.project_name,
    ST_Distance(
        ga.geometry::geography, 
        ST_SetSRID(ST_MakePoint(p.location_longitude, p.location_latitude), 4326)::geography
    ) / 1000 AS distance_km
FROM gis_data.gis_assets ga
JOIN core_erp.projects p ON p.project_id = ga.project_id
WHERE ga.state IN ('UPLOADED', 'VALIDATED')
AND ST_Distance(
    ga.geometry::geography, 
    ST_SetSRID(ST_MakePoint(p.location_longitude, p.location_latitude), 4326)::geography
) > 40000;  -- 40km
```

**Alert Example**:
```
⚠️ ANOMALY DETECTED: Geographic Outlier

Asset: **Road Segment** (Asset #90)
- Project: Benghazi Roads (Location: 32.1167°N, 20.0686°E)
- Asset Location: 32.1195°N, 20.0859°E
- Distance: **45.7 km** from project center
- Limit: 50 km (database constraint)
- Margin: Only 4.3 km before constraint violation

🔍 **Possible Issues**:
1. Incorrect coordinates (GPS error)
2. Asset assigned to wrong project
3. Project boundary needs expansion

💡 **Recommendation**:
1. Verify asset coordinates with GIS Officer
2. If correct, check if asset should be assigned to different project
3. If legitimately part of this project, request Technical Director to expand project boundary

📋 Governance: Database trigger will BLOCK uploads >50km. This asset is approaching limit.
```

---

### Anomaly 4: Stale Pending Approvals

**Detection Rule**:
```sql
-- Flag journal entries pending >72 hours
SELECT 
    je.entry_id,
    je.entry_date,
    p.project_name,
    je.description,
    je.created_by,
    EXTRACT(HOUR FROM (NOW() - je.created_at)) AS hours_pending
FROM finance_erp.journal_entries je
JOIN core_erp.projects p ON p.project_id = je.project_id
WHERE je.state = 'PENDING'
AND je.created_at < NOW() - INTERVAL '72 hours';
```

**Alert Example**:
```
⚠️ ANOMALY DETECTED: Stale Approvals

3 journal entries have been PENDING for >72 hours:

1. **Entry #225** - Equipment Purchase
   - Project: Benghazi Roads
   - Amount: 85,000 LYD
   - Pending: 96 hours (4 days)
   - 🔴 Exceeds governance guideline (24 hours)

2. **Entry #228** - Contractor Payment
   - Project: Tripoli Schools
   - Amount: 250,000 LYD
   - Pending: 84 hours (3.5 days)

3. **Entry #230** - Office Rent
   - Project: Misrata Health Clinics
   - Amount: 12,000 LYD
   - Pending: 78 hours (3.25 days)

📋 **Governance Impact**: 
- Recommended approval time: 24 hours
- These entries are 3-4x overdue
- May delay month-end close

💡 **Action Required**:
1. Notify Finance Manager
2. Review approval queue
3. Identify approval bottleneck (vacation? workload?)

📋 Governance: Finance Manager is responsible for timely approvals.
```

---

### Anomaly 5: Employee Allocation Near Limit

**Detection Rule**:
```sql
-- Flag employees with >95% allocation
SELECT 
    e.employee_id,
    e.full_name,
    SUM(ea.allocation_percentage) AS total_allocation,
    COUNT(ea.assignment_id) AS project_count
FROM hr_erp.employees e
JOIN hr_erp.employee_assignments ea ON ea.employee_id = e.employee_id
WHERE ea.state = 'ACTIVE'
GROUP BY e.employee_id, e.full_name
HAVING SUM(ea.allocation_percentage) > 95;
```

**Alert Example**:
```
⚠️ ANOMALY DETECTED: Employees Near Allocation Limit

2 employees are >95% allocated:

1. **Fatima Hassan** (ID: 28)
   - Current Allocation: 95%
   - Projects: Misrata Health (70%), Tripoli Schools (25%)
   - Available: 5%
   - ⚠️ Cannot accept assignments >5%

2. **Ahmed Salim** (ID: 42)
   - Current Allocation: 100%
   - Projects: Benghazi Roads (100%)
   - Available: 0%
   - 🔴 At maximum capacity

📋 **Governance Impact**:
- Database constraint prevents allocations >100%
- These employees effectively unavailable for new work

💡 **Recommendation**:
1. Review project priorities with HR Manager
2. Consider reducing allocation on lower-priority projects
3. If workload is sustained, hire additional staff

📋 Governance: HR Manager manages employee assignments (ERP_GOVERNANCE_RULES.md).
```

---

## 🤔 EXPLAINABILITY ("WHY" QUESTIONS)

The assistant can answer "why" questions by referencing governance rules, database constraints, and historical data.

---

### Question 1: "Why can't I approve this journal entry?"

**Context**: Accountant tries to approve their own entry.

**Assistant Analysis**:
1. Check user role: Accountant
2. Check entry creator: Same user
3. Reference governance rule: Segregation of Duties

**Assistant Response**:
```
❌ You cannot approve Journal Entry #237 for the following reason:

**Governance Rule Violation**: Segregation of Duties

According to **ERP_GOVERNANCE_RULES.md, Section: Segregation of Duties**:
> "No single person can complete a full transaction cycle alone."
> "Accountant creates journal entry → Finance Manager approves"

📋 **Explanation**:
- You (Accountant Ahmed) created this entry
- The same person cannot also approve it
- This prevents fraud and ensures oversight

✅ **What You Can Do**:
- Contact Finance Manager Layla to review and approve
- In urgent cases, notify Finance Director

🔒 **Why This Rule Exists**:
- Prevent fraudulent entries
- Ensure independent verification
- Meet audit requirements
- Standard accounting best practice
```

---

### Question 2: "Why was my GIS upload rejected?"

**Context**: GIS Officer's asset upload blocked by database.

**Assistant Analysis**:
1. Query gis_assets table for rejected record
2. Check validation trigger logs
3. Calculate distance from project
4. Reference constraint rule

**Assistant Response**:
```
❌ Your GIS upload (Asset #94 - "School Building") was rejected for the following reason:

**Database Constraint Violation**: Geographic Validation Failed

📍 **Location Details**:
- Asset Location: 32.6541°N, 13.2910°E
- Project Location: 32.8872°N, 13.1913°E (Tripoli Schools)
- **Distance: 53.2 km**
- **Maximum Allowed: 50 km**

🔒 **Triggered Constraint**:
Database trigger `trg_spatial_features_project_validation` enforces:
```sql
IF distance > 50000 THEN  -- 50km in meters
    RAISE EXCEPTION 'Asset location is %.1f km from project. Maximum allowed: 50 km', distance/1000;
END IF;
```

📋 **Governance Rule** (ERP_CORE_ARCHITECTURE.md):
> "All GIS assets must fall within the project's geographic area of responsibility (50km radius)."

✅ **What You Can Do**:
1. **Verify Coordinates**: Check if GPS coordinates are correct (most common issue)
2. **Different Project**: If correct, this asset may belong to a different project
3. **Expand Boundary**: If legitimately part of Tripoli Schools project, request Technical Director to expand project boundary

🔍 **Nearest Projects** (for reference):
- Tripoli Urban Development: 15.2 km from asset (too far)
- Zawiya Schools: 48.9 km from asset (within limit!)

💡 **Recommendation**: Try assigning to "Zawiya Schools" project (48.9 km < 50 km limit).

📋 Why This Rule Exists: Prevent misattribution of infrastructure, ensure spatial accuracy, maintain data quality.
```

---

### Question 3: "Why can't I delete this project?"

**Context**: User attempts to delete project with dependencies.

**Assistant Analysis**:
1. Call database function: `can_delete_project(project_id)`
2. Function returns list of dependencies
3. Reference governance rule on deletion

**Assistant Response**:
```
❌ You cannot delete Project "Tripoli Schools" (ID: 15) for the following reason:

**Database Constraint**: Project Has Dependencies

The database function `can_delete_project(15)` returned:
```json
{
  "can_delete": false,
  "journal_entries": 43,
  "employee_assignments": 5,
  "gis_assets": 8,
  "spatial_features": 12
}
```

📋 **Explanation**:
This project has:
- 43 financial journal entries
- 5 employee assignments
- 8 GIS assets
- 12 spatial features

🔒 **Governance Rule** (ERP_GOVERNANCE_RULES.md, Rule 5):
> "Cannot delete projects with dependencies. Please archive these first or contact System Administrator."

✅ **What You Should Do Instead**:

**Option 1: Close Project (Recommended)**
- Change project state to CLOSED
- All child records become read-only
- Historical data preserved
- No data loss

**Option 2: Request Archive**
- If project is very old (>5 years after closure)
- Contact System Administrator
- Data moved to cold storage
- Still preserved but not actively used

**Option 3: Force Delete (Exceptional)**
- Requires Executive Director approval
- System Administrator manually cleans dependencies
- Comprehensive audit log required
- Only for critical errors (e.g., test data in production)

💡 **Recommendation**: Use Option 1 (Close Project). This is standard operational procedure.

📋 **Why This Rule Exists**:
- Prevent accidental data loss
- Maintain referential integrity
- Preserve audit trail
- Cannot orphan child records
```

---

### Question 4: "Why is this project flagged as high risk?"

**Context**: User sees risk warning on project dashboard.

**Assistant Analysis**:
1. Query project financial data
2. Calculate spending rate
3. Compare to timeline
4. Reference anomaly detection rule

**Assistant Response**:
```
⚠️ Project "Tripoli Schools" (ID: 15) is flagged as **HIGH RISK** for the following reason:

**Anomaly Detected**: Budget Burn Rate Exceeds Timeline

📊 **Financial Analysis**:
- Budget: 5,000,000 LYD
- Spent: 4,800,000 LYD (96%)
- Remaining: 200,000 LYD (4%)

📅 **Timeline Analysis**:
- Start Date: Jan 1, 2026
- End Date: Dec 31, 2026
- Days Elapsed: 55 / 365 (15% complete)
- Days Remaining: 310 (85% remaining)

🔴 **Problem**:
- Spent 96% of budget
- Only 15% through timeline
- **Spending 6.4x faster than timeline progression**

📈 **Projection**:
If current burn rate continues:
- Estimated total spend: ~31,200,000 LYD
- Budget overrun: ~26,200,000 LYD (524%)
- Budget exhausted by: Early March 2026 (~10 days)

🚨 **Risk Factors**:
1. **Immediate**: Will run out of money in ~10 days at current rate
2. **Financial**: Cannot complete project without budget revision
3. **Operational**: May need to halt work until funding secured
4. **Reputational**: Contractors unpaid, employees unassigned

✅ **Required Actions**:
1. **Immediate**: Meet with Project Manager and Finance Director
2. **Analysis**: Identify cause of overspending (scope creep? wrong estimates? fraud?)
3. **Decision**: Either:
   - Request budget increase (requires Executive Director approval if >50%)
   - Reduce project scope
   - Suspend project (change state to ON-HOLD)
4. **Prevention**: Implement weekly budget reviews

📋 **Governance Path**:
- Budget revision >20%: Finance Director approval
- Budget revision >50%: Executive Director approval
- Project suspension: Project Manager can request, Director approves

💡 **Similar Historical Cases**:
- Benghazi Roads (2025): Similar issue at 3 months, budget increased by 30%
- Misrata Health (2024): Scope reduced by 15%, completed on budget

📋 **Anomaly Detection Rule** (ERP_ASSISTANT_READINESS.md):
> "Flag projects spending >30% of budget in first 20% of timeline"

This is an automated alert. Human review and decision required.
```

---

## 🔒 QUERY SAFETY RULES

### Safety Rule 1: No Mutations Allowed

**Enforcement**:
```python
# Application-level check
def execute_assistant_query(sql: str) -> Result:
    """Execute query with safety checks."""
    
    # Block mutation keywords
    forbidden_keywords = ['INSERT', 'UPDATE', 'DELETE', 'DROP', 'ALTER', 'TRUNCATE', 'GRANT', 'REVOKE']
    
    for keyword in forbidden_keywords:
        if keyword in sql.upper():
            raise SecurityError(f"Assistant queries cannot contain {keyword} operations")
    
    # Execute with read-only user
    result = db.execute_as_user('erp_assistant', sql)
    return result
```

**Database-level Enforcement**:
```sql
-- Create read-only user for assistant
CREATE USER erp_assistant WITH PASSWORD 'secure_password';

-- Grant SELECT only
GRANT CONNECT ON DATABASE digital_employees TO erp_assistant;
GRANT USAGE ON SCHEMA core_erp, finance_erp, hr_erp, gis_data TO erp_assistant;
GRANT SELECT ON ALL TABLES IN SCHEMA core_erp TO erp_assistant;
GRANT SELECT ON ALL TABLES IN SCHEMA finance_erp TO erp_assistant;
GRANT SELECT ON ALL TABLES IN SCHEMA hr_erp TO erp_assistant;
GRANT SELECT ON ALL TABLES IN SCHEMA gis_data TO erp_assistant;

-- Explicitly deny mutations
REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON ALL TABLES IN SCHEMA core_erp FROM erp_assistant;
REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON ALL TABLES IN SCHEMA finance_erp FROM erp_assistant;
REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON ALL TABLES IN SCHEMA hr_erp FROM erp_assistant;
REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON ALL TABLES IN SCHEMA gis_data FROM erp_assistant;
```

---

### Safety Rule 2: Query Resource Limits

**Enforcement**:
```python
# Prevent expensive queries
MAX_QUERY_TIME = 30  # seconds
MAX_ROWS_RETURNED = 1000

def execute_assistant_query(sql: str) -> Result:
    """Execute with resource limits."""
    
    # Add LIMIT if not present
    if 'LIMIT' not in sql.upper():
        sql += f' LIMIT {MAX_ROWS_RETURNED}'
    
    # Set query timeout
    db.execute(f'SET statement_timeout = {MAX_QUERY_TIME * 1000}')  # milliseconds
    
    try:
        result = db.execute_as_user('erp_assistant', sql)
        return result
    except QueryTimeoutError:
        raise ResourceLimitError(f"Query exceeded time limit ({MAX_QUERY_TIME}s)")
```

---

### Safety Rule 3: Row-Level Security (Future Enhancement)

**Concept**: Users should only see data they have access to.

**Implementation** (PostgreSQL RLS):
```sql
-- Enable row-level security on projects
ALTER TABLE core_erp.projects ENABLE ROW LEVEL SECURITY;

-- Policy: Users can only see projects they're assigned to
CREATE POLICY project_access_policy ON core_erp.projects
FOR SELECT
USING (
    project_id IN (
        SELECT project_id 
        FROM user_project_access 
        WHERE user_id = current_user_id()
    )
    OR has_role(current_user_id(), 'EXECUTIVE_DIRECTOR')  -- Execs see all
);
```

**Note**: This is Phase 2 (RBAC). For now, application-level filtering.

---

### Safety Rule 4: Query Logging & Audit

**Enforcement**:
```python
def execute_assistant_query(sql: str, user_id: int, context: dict) -> Result:
    """Execute with full audit logging."""
    
    query_id = generate_uuid()
    start_time = time.time()
    
    # Log query start
    audit_log.info(
        event="ASSISTANT_QUERY_START",
        query_id=query_id,
        user_id=user_id,
        sql=sql,
        context=context
    )
    
    try:
        result = db.execute_as_user('erp_assistant', sql)
        duration = time.time() - start_time
        
        # Log success
        audit_log.info(
            event="ASSISTANT_QUERY_SUCCESS",
            query_id=query_id,
            duration_ms=duration * 1000,
            rows_returned=len(result)
        )
        
        return result
    
    except Exception as e:
        # Log failure
        audit_log.error(
            event="ASSISTANT_QUERY_FAILURE",
            query_id=query_id,
            error=str(e),
            error_type=type(e).__name__
        )
        raise
```

---

## 🏗️ INTEGRATION ARCHITECTURE

### Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                         USER                                │
│                  (Web Browser / Mobile)                     │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                      FRONTEND UI                            │
│               (Next.js Dashboard)                           │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │              AI Assistant Chat Widget                │  │
│  │  - User types question                               │  │
│  │  - Assistant responds with data + visualization      │  │
│  │  - "Read-Only" badge visible                         │  │
│  └──────────────────────────────────────────────────────┘  │
└──────────────────────────┬──────────────────────────────────┘
                           │ HTTPS
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                    BACKEND API                              │
│                  (FastAPI on port 8000)                     │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │          AI Assistant Service                        │  │
│  │  - Parse user question                               │  │
│  │  - Generate SQL query                                │  │
│  │  - Apply safety checks                               │  │
│  │  - Execute query (as erp_assistant user)             │  │
│  │  - Format response                                   │  │
│  │  - Log to audit trail                                │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │          Query Safety Layer                          │  │
│  │  - Block mutations (INSERT/UPDATE/DELETE)            │  │
│  │  - Apply resource limits (timeout, row limit)        │  │
│  │  - Validate SQL syntax                               │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │          Anomaly Detection Engine                    │  │
│  │  - Run scheduled checks (hourly)                     │  │
│  │  - Detect budget overruns, stale approvals, etc.     │  │
│  │  - Generate proactive alerts                         │  │
│  └──────────────────────────────────────────────────────┘  │
└──────────────────────────┬──────────────────────────────────┘
                           │ PostgreSQL Protocol
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                    DATABASE                                 │
│              (PostgreSQL with PostGIS)                      │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │   User: erp_assistant (READ-ONLY)                    │  │
│  │   Permissions: SELECT only                           │  │
│  │   Schemas: core_erp, finance_erp, hr_erp, gis_data   │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌───────────────┬───────────────┬────────────────────────┐│
│  │  core_erp     │ finance_erp   │   hr_erp               ││
│  │  - projects   │ - journal_... │   - employees          ││
│  │               │ - chart_...   │   - assignments        ││
│  └───────────────┴───────────────┴────────────────────────┘│
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │   Triggers & Constraints (UNCHANGED)                 │  │
│  │   - Enforce data integrity                           │  │
│  │   - Block invalid operations                         │  │
│  │   - Cascade state changes                            │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

---

### API Endpoint: `/api/assistant/ask`

**Request**:
```json
{
  "question": "Show me projects over budget",
  "context": {
    "user_id": 15,
    "user_role": "FINANCE_MANAGER",
    "current_project_id": null
  }
}
```

**Assistant Processing**:
1. Parse question: "projects over budget"
2. Generate SQL query (using pattern 2 above)
3. Apply safety checks (no mutations, resource limits)
4. Execute as `erp_assistant` user
5. Format results
6. Add governance notes
7. Log query

**Response**:
```json
{
  "answer": "⚠️ 2 active projects are currently over budget:\n\n1. **Benghazi Roads** (ID: 12)...",
  "data": [
    {"project_id": 12, "project_name": "Benghazi Roads", "budget": 7500000, "spent": 8100000},
    {"project_id": 18, "project_name": "Misrata Health Clinics", "budget": 4200000, "spent": 4350000}
  ],
  "visualization": {
    "type": "bar_chart",
    "x_axis": "project_name",
    "y_axis": ["budget", "spent"]
  },
  "governance_notes": [
    "Budget overages >10% require Executive Director approval (ERP_GOVERNANCE_RULES.md, Rule 2)"
  ],
  "query_id": "a1b2c3d4-5678-90ef-ghij-klmnopqrstuv",
  "timestamp": "2026-02-25T14:30:00Z"
}
```

---

## 💬 EXAMPLE INTERACTIONS

### Example 1: Simple Query

**User**: "What projects do I manage?"

**Context**: User is Project Manager Ali

**Assistant**:
```
You manage 2 active projects:

1. **Tripoli Schools Renovation** (ID: 15)
   - State: ACTIVE
   - Budget: 5,000,000 LYD (96% spent)
   - Timeline: Jan 1 - Dec 31, 2026 (15% complete)
   - Team: 5 employees
   - ⚠️ High budget utilization

2. **Zawiya Water Infrastructure** (ID: 22)
   - State: ACTIVE
   - Budget: 3,200,000 LYD (45% spent)
   - Timeline: Feb 1 - Aug 31, 2026 (25% complete)
   - Team: 3 employees
   - ✅ On track

💡 Tip: Project #15 requires immediate attention (budget risk).
```

---

### Example 2: Complex Analysis

**User**: "Why is Benghazi Roads project taking so long?"

**Context**: Project started 8 months ago, planned for 12 months.

**Assistant**:
```
Let me analyze Project "Benghazi Roads" (ID: 12):

📅 **Timeline Analysis**:
- Start Date: Jun 1, 2025
- End Date: Jun 1, 2026 (12 months)
- Current: Feb 25, 2026 (9 months elapsed, 75% complete)
- Days Behind Schedule: ~45 days

📊 **Progress Indicators**:
- Budget: 96% spent (8,100,000 / 7,500,000 LYD)
- GIS Assets: 3 / 15 planned (20% complete)
- Milestones: 5 / 8 completed (62.5%)

🔍 **Identified Issues**:

1. **Budget Overrun** (108% of budget)
   - Overspent by 600,000 LYD
   - Top expense: Contractor payments (65% of total)
   - Suggests scope creep or underestimation

2. **Low GIS Asset Completion** (20%)
   - Only 3 road segments digitized out of 15 planned
   - Bottleneck: GIS validation queue (2 assets pending 5+ days)

3. **Employee Allocation Changes**
   - Ahmed Salim reduced from 100% → 60% (Jan 15)
   - Reason: Reassigned to higher priority project
   - Impact: Reduced team capacity by 40%

4. **Pending Approvals** (Financial)
   - 7 journal entries in PENDING state (avg 4 days)
   - May indicate approval bottleneck

📈 **Historical Comparison**:
Similar infrastructure projects (3 analyzed):
- Average duration: 14 months (vs 12 planned, 16-20% overrun is normal)
- Average budget overrun: 12% (Benghazi is at 8%, actually below average)
- Common issue: GIS data collection delays

✅ **Recommendations**:

1. **Immediate** (This Week):
   - Expedite GIS validation queue (notify GIS Manager)
   - Review pending journal entries with Finance Manager

2. **Short-term** (This Month):
   - Reassess timeline: Consider 2-month extension
   - Review contractor performance (65% of spending)
   - Increase GIS team allocation temporarily

3. **Documentation** (For Closure):
   - Document lessons learned (scope estimation)
   - Update project templates with realistic timelines

📋 **Governance Notes**:
- Timeline extension requires Director approval
- Budget is already approved at higher amount (done in Jan)
- No governance violations detected

💡 **Assessment**: Project is facing normal infrastructure delays. Budget overrun is controlled. Main issue is GIS data collection lagging behind construction.
```

---

### Example 3: Proactive Alert

**Assistant** (Unprompted, scheduled check at 9 AM):
```
☀️ Good morning Ali. I've detected 3 items requiring your attention:

🔴 **URGENT** - Budget Risk (Project #15)
Project "Tripoli Schools" has spent 96% of budget but only 15% through timeline. Recommend immediate review.
[View Details]

⚠️ **ATTENTION** - Pending Approvals (4 items)
You have 4 journal entries awaiting approval for >24 hours. Governance recommends same-day approval.
[Review Queue]

✅ **INFO** - New GIS Asset (Project #22)
GIS Officer Khaled uploaded new water tank asset for Zawiya project. Ready for your review.
[View Asset]

---

📊 **Daily Summary** (Your Projects):
- Total Budget: 8,200,000 LYD
- Spent: 5,850,000 LYD (71%)
- Active Employees: 8
- Pending Tasks: 11

[View Full Dashboard]
```

---

## ✅ ASSISTANT READINESS SUMMARY

**This document establishes**:
1. ✅ 5 core principles (read-only, governance-respecting, transparent, context-aware, proactive)
2. ✅ 5 read-only access patterns (project summary, budget status, pending approvals, employee utilization, GIS queue)
3. ✅ 3 comprehensive report types (financial, employee, GIS inventory)
4. ✅ 5 anomaly detection rules (budget overrun, duplicates, geographic outliers, stale approvals, allocation limits)
5. ✅ 4 "why" question examples (explainability with governance citations)
6. ✅ 4 query safety rules (no mutations, resource limits, RLS future, audit logging)
7. ✅ Complete integration architecture (frontend → API → database)
8. ✅ 3 example interactions (simple, complex, proactive)

**What This Document Does NOT Do**:
- ❌ Implement AI model (that's ML engineering)
- ❌ Build UI components (that's Phase 1E)
- ❌ Modify database structure (ERP Core is frozen)
- ❌ Enable write operations (read-only by design)

**Next Steps**:
1. Create database user `erp_assistant` with SELECT-only permissions
2. Implement query safety layer in FastAPI backend
3. Build AI Assistant API endpoint (`/api/assistant/ask`)
4. Integrate anomaly detection scheduled jobs
5. Design chat widget UI component
6. Train AI model on ERP governance rules + sample queries
7. Pilot with limited users (Finance Managers, Project Managers)
8. Collect feedback and refine

**Success Criteria**:
- ✅ Zero accidental data modifications by assistant
- ✅ 100% of responses include governance citations
- ✅ <3 second response time for simple queries
- ✅ >90% user satisfaction with explanations
- ✅ Proactive anomaly detection catches issues before manual review

---

**Document Owner**: Chief ERP Architect  
**Review Cycle**: Quarterly  
**Last Updated**: February 25, 2026  
**Next Review**: May 25, 2026

---

END OF DOCUMENT
