# ERP ASSISTANT QUERY MAP (MVP)

**Version**: 1.0 EXECUTABLE  
**Date**: February 25, 2026  
**Purpose**: Map user questions to SQL queries and governance rules  
**Constraint**: Assistant is READ-ONLY (SELECT only)

---

## 🎯 OVERVIEW

This document defines:
1. **Allowed Questions**: What users can ask the AI Assistant
2. **SQL Queries**: Exact queries to execute (read-only)
3. **Governance Citations**: Which rules apply to each answer
4. **Response Templates**: How to format answers

**Key Principle**: Assistant READS data, EXPLAINS rules, but NEVER modifies data.

---

## 📋 TABLE OF CONTENTS

1. [Question Category 1: Project Status](#category-1-project-status)
2. [Question Category 2: Financial Queries](#category-2-financial-queries)
3. [Question Category 3: Approval Queues](#category-3-approval-queues)
4. [Question Category 4: Employee Allocation](#category-4-employee-allocation)
5. [Question Category 5: GIS Assets](#category-5-gis-assets)
6. [Question Category 6: "Why" Questions](#category-6-why-questions)
7. [Safety Rules](#safety-rules)
8. [Implementation Guide](#implementation-guide)

---

## 📊 CATEGORY 1: PROJECT STATUS

### Q1: "Show me project details for Project ID 15"

**User Intent**: Get project overview

**SQL Query**:
```sql
SELECT 
    p.project_id,
    p.project_name,
    p.project_type,
    p.budget,
    p.start_date,
    p.end_date,
    p.location_latitude,
    p.location_longitude,
    p.created_by,
    p.created_at,
    p.approved_by,
    p.approved_at,
    p.closed_at,
    -- Derive state
    CASE 
        WHEN p.closed_at IS NOT NULL THEN 'CLOSED'
        WHEN p.approved_by IS NOT NULL THEN 'ACTIVE'
        ELSE 'DRAFT'
    END AS state,
    -- Calculate spending
    COALESCE(SUM(CASE 
        WHEN je.posted_at IS NOT NULL 
        AND jel.account_code LIKE '5%' 
        AND jel.debit_credit = 'D' 
        THEN jel.amount 
        ELSE 0 
    END), 0) AS total_spent,
    p.budget - COALESCE(SUM(CASE 
        WHEN je.posted_at IS NOT NULL 
        AND jel.account_code LIKE '5%' 
        AND jel.debit_credit = 'D' 
        THEN jel.amount 
        ELSE 0 
    END), 0) AS remaining_budget
FROM core_erp.projects p
LEFT JOIN finance_erp.journal_entries je ON je.project_id = p.project_id
LEFT JOIN finance_erp.journal_entry_lines jel ON jel.entry_id = je.entry_id
WHERE p.project_id = :project_id
GROUP BY p.project_id;
```

**Response Template**:
```
Project: {{project_name}} (ID: {{project_id}})
State: {{state}}
Type: {{project_type}}

💰 Budget:
- Total: {{budget | format_currency}} LYD
- Spent: {{total_spent | format_currency}} LYD ({{percent_spent}}%)
- Remaining: {{remaining_budget | format_currency}} LYD

📅 Timeline:
- Start: {{start_date}}
- End: {{end_date}}
- Status: {{days_elapsed}} / {{total_days}} days ({{percent_complete}}%)

📍 Location: {{location_latitude}}°N, {{location_longitude}}°E

📋 Governance Note: 
- State derived from: {{state_logic}}
- Created by User #{{created_by}} on {{created_at}}
- {{#if approved_by}}Approved by User #{{approved_by}} on {{approved_at}}{{/if}}
```

**Governance Rules Applied**: Rule 1 (project-centric), Derived States

---

### Q2: "Which projects are over budget?"

**User Intent**: Identify budget overruns

**SQL Query**:
```sql
SELECT 
    p.project_id,
    p.project_name,
    p.budget,
    COALESCE(SUM(CASE 
        WHEN je.posted_at IS NOT NULL 
        AND jel.account_code LIKE '5%' 
        AND jel.debit_credit = 'D' 
        THEN jel.amount 
        ELSE 0 
    END), 0) AS total_spent,
    (COALESCE(SUM(CASE 
        WHEN je.posted_at IS NOT NULL 
        AND jel.account_code LIKE '5%' 
        AND jel.debit_credit = 'D' 
        THEN jel.amount 
        ELSE 0 
    END), 0) / NULLIF(p.budget, 0) * 100) AS percent_spent
FROM core_erp.projects p
LEFT JOIN finance_erp.journal_entries je ON je.project_id = p.project_id
LEFT JOIN finance_erp.journal_entry_lines jel ON jel.entry_id = je.entry_id
WHERE p.closed_at IS NULL  -- Only active projects
GROUP BY p.project_id, p.project_name, p.budget
HAVING COALESCE(SUM(CASE 
    WHEN je.posted_at IS NOT NULL 
    AND jel.account_code LIKE '5%' 
    AND jel.debit_credit = 'D' 
    THEN jel.amount 
    ELSE 0 
END), 0) > p.budget
ORDER BY percent_spent DESC;
```

**Response Template**:
```
⚠️ {{count}} active projects are currently over budget:

{{#each projects}}
{{@index + 1}}. **{{project_name}}** (ID: {{project_id}})
   - Budget: {{budget | format_currency}} LYD
   - Spent: {{total_spent | format_currency}} LYD ({{percent_spent}}%)
   - Overage: {{overage | format_currency}} LYD
   
{{/each}}

📋 Governance Note (Rule 9: Budget Warning):
Budget overruns do NOT block operations (soft rule), but:
- >20% overage requires Finance Manager notification
- >50% overage requires Executive approval for budget revision

💡 Recommended Actions:
1. Review spending with Project Manager
2. Request budget revision (if justified)
3. Reduce project scope (if necessary)
```

**Governance Rules Applied**: Rule 9 (Budget Warning - soft rule)

---

## 💰 CATEGORY 2: FINANCIAL QUERIES

### Q3: "Show me pending journal entries for Project 15"

**User Intent**: See un-approved financial entries

**SQL Query**:
```sql
SELECT 
    je.entry_id,
    je.entry_date,
    je.description,
    p.project_name,
    je.created_by,
    u.full_name AS creator_name,
    je.created_at,
    EXTRACT(HOUR FROM (NOW() - je.created_at)) AS hours_pending,
    SUM(CASE WHEN jel.debit_credit = 'D' THEN jel.amount ELSE 0 END) AS total_debits,
    SUM(CASE WHEN jel.debit_credit = 'C' THEN jel.amount ELSE 0 END) AS total_credits
FROM finance_erp.journal_entries je
JOIN core_erp.projects p ON p.project_id = je.project_id
JOIN users u ON u.id = je.created_by
JOIN finance_erp.journal_entry_lines jel ON jel.entry_id = je.entry_id
WHERE je.project_id = :project_id
AND je.approved_by IS NULL  -- PENDING state
AND je.posted_at IS NULL
AND je.deleted_at IS NULL
GROUP BY je.entry_id, je.entry_date, je.description, p.project_name, je.created_by, u.full_name, je.created_at
ORDER BY je.created_at ASC;
```

**Response Template**:
```
📬 Project "{{project_name}}" has {{count}} pending journal entries:

{{#each entries}}
{{@index + 1}}. **Entry #{{entry_id}}** - {{description}}
   - Amount: {{total_debits | format_currency}} LYD
   - Created by: {{creator_name}} ({{hours_pending}} hours ago)
   {{#if hours_pending > 24}}⚠️ Exceeds recommended approval time (24h){{/if}}
   
{{/each}}

📋 Governance Rules:
- Rule 2 (Segregation of Duties): Creator cannot approve
- Rule 10 (State-Based): Can only approve entries in PENDING state
- Recommended: Finance Manager should approve within 24 hours

💡 Next Steps:
{{#if user_role == 'FINANCE_MANAGER'}}
- You can approve these entries (if you didn't create them)
- Use: POST /api/erp/journal-entries/{entry_id}/approve
{{else}}
- Contact Finance Manager to review and approve
{{/if}}
```

**Governance Rules Applied**: Rule 2 (Segregation), Rule 10 (State-Based)

---

### Q4: "Calculate total spending by account for Project 15"

**User Intent**: Financial breakdown by account type

**SQL Query**:
```sql
SELECT 
    coa.account_code,
    coa.account_name,
    SUM(CASE WHEN jel.debit_credit = 'D' THEN jel.amount ELSE -jel.amount END) AS net_amount,
    COUNT(DISTINCT je.entry_id) AS transaction_count
FROM finance_erp.journal_entries je
JOIN finance_erp.journal_entry_lines jel ON jel.entry_id = je.entry_id
JOIN finance_erp.chart_of_accounts coa ON coa.account_code = jel.account_code
WHERE je.project_id = :project_id
AND je.posted_at IS NOT NULL  -- Only posted entries
GROUP BY coa.account_code, coa.account_name
ORDER BY net_amount DESC;
```

**Response Template**:
```
📊 Financial Breakdown for Project "{{project_name}}":

{{#each accounts}}
{{account_code}} - {{account_name}}
└─ {{net_amount | format_currency}} LYD ({{transaction_count}} transactions)

{{/each}}

💰 Total Spending: {{total_spending | format_currency}} LYD

📋 Governance Note:
- Only POSTED entries included (Rule 7: Immutability)
- PENDING and APPROVED entries not yet in ledger
- State derived from: posted_at IS NOT NULL
```

**Governance Rules Applied**: Rule 7 (Immutability after posting)

---

## ✅ CATEGORY 3: APPROVAL QUEUES

### Q5: "What's waiting for my approval?" (Context: Finance Manager)

**User Intent**: See items needing user's attention

**SQL Query**:
```sql
-- For Finance Manager: Pending journal entries
SELECT 
    'journal_entry' AS entity_type,
    je.entry_id AS entity_id,
    p.project_name,
    je.description,
    je.created_by,
    u.full_name AS creator_name,
    je.created_at,
    EXTRACT(HOUR FROM (NOW() - je.created_at)) AS hours_pending,
    SUM(CASE WHEN jel.debit_credit = 'D' THEN jel.amount ELSE 0 END) AS amount
FROM finance_erp.journal_entries je
JOIN core_erp.projects p ON p.project_id = je.project_id
JOIN users u ON u.id = je.created_by
JOIN finance_erp.journal_entry_lines jel ON jel.entry_id = je.entry_id
WHERE je.approved_by IS NULL
AND je.posted_at IS NULL
AND je.deleted_at IS NULL
AND je.created_by != :current_user_id  -- Cannot approve own work (Rule 2)
AND p.approved_by IS NOT NULL  -- Project must be ACTIVE
AND p.closed_at IS NULL
GROUP BY je.entry_id, p.project_name, je.description, je.created_by, u.full_name, je.created_at
ORDER BY je.created_at ASC;
```

**Response Template**:
```
📬 Hi {{user_name}}, you have {{count}} items awaiting your approval:

{{#each items}}
{{@index + 1}}. **{{entity_type | titlecase}} #{{entity_id}}** - {{description}}
   - Project: {{project_name}}
   - Amount: {{amount | format_currency}} LYD
   - Created by: {{creator_name}} ({{hours_pending}}h ago)
   {{#if hours_pending > 24}}⚠️ OVERDUE (>24h){{/if}}
   {{#if amount > 10000}}🔴 HIGH VALUE (>10,000 LYD) - Review carefully{{/if}}

{{/each}}

📋 Governance Rules Applied:
- Rule 2 (Segregation of Duties): You cannot see items you created
- Rule 10 (State-Based): Only PENDING items shown
- Rule 11 (Role-Based): You see items appropriate for FINANCE_MANAGER role

💡 Priority: Review oldest items first (FIFO).
```

**Governance Rules Applied**: Rule 2, Rule 10, Rule 11

---

### Q6: "What's waiting for my approval?" (Context: Project Manager)

**User Intent**: See items needing user's attention

**SQL Query**:
```sql
-- For Project Manager: Pending employee assignments (for their projects)
SELECT 
    'employee_assignment' AS entity_type,
    ea.assignment_id AS entity_id,
    p.project_name,
    e.full_name AS employee_name,
    ea.role,
    ea.allocation_percentage,
    ea.created_by,
    u.full_name AS creator_name,
    ea.created_at,
    EXTRACT(HOUR FROM (NOW() - ea.created_at)) AS hours_pending
FROM hr_erp.employee_assignments ea
JOIN core_erp.projects p ON p.project_id = ea.project_id
JOIN hr_erp.employees e ON e.employee_id = ea.employee_id
JOIN users u ON u.id = ea.created_by
WHERE ea.approved_by IS NULL  -- PROPOSED state
AND p.project_id IN (
    -- Projects this user manages
    SELECT project_id FROM project_managers WHERE user_id = :current_user_id
)
AND p.approved_by IS NOT NULL  -- Project must be ACTIVE
AND p.closed_at IS NULL
ORDER BY ea.created_at ASC;
```

**Response Template**:
```
📬 Hi {{user_name}}, you have {{count}} employee assignments awaiting your approval:

{{#each items}}
{{@index + 1}}. **{{employee_name}}** → {{project_name}}
   - Role: {{role}}
   - Allocation: {{allocation_percentage}}%
   - Requested by: {{creator_name}} ({{hours_pending}}h ago)
   {{#if hours_pending > 72}}⚠️ OVERDUE (>3 days){{/if}}

{{/each}}

📋 Governance Rules Applied:
- Rule 1 (Project-Centric): All assignments linked to projects
- Rule 5 (Allocation Limit): System will verify employee not over-allocated
- Rule 11 (Role-Based): You see only your projects

💡 Tip: Check employee current allocation before approving.
```

**Governance Rules Applied**: Rule 1, Rule 5, Rule 11

---

## 👥 CATEGORY 4: EMPLOYEE ALLOCATION

### Q7: "Is Employee ID 42 over-allocated?"

**User Intent**: Check employee allocation status

**SQL Query**:
```sql
SELECT 
    e.employee_id,
    e.full_name,
    ea.assignment_id,
    ea.project_id,
    p.project_name,
    ea.allocation_percentage,
    ea.role,
    CASE 
        WHEN ea.end_date IS NOT NULL AND ea.end_date <= CURRENT_DATE THEN 'COMPLETED'
        WHEN ea.approved_by IS NOT NULL THEN 'ACTIVE'
        ELSE 'PROPOSED'
    END AS assignment_state
FROM hr_erp.employees e
LEFT JOIN hr_erp.employee_assignments ea ON ea.employee_id = e.employee_id
LEFT JOIN core_erp.projects p ON p.project_id = ea.project_id
WHERE e.employee_id = :employee_id
AND ea.approved_by IS NOT NULL  -- Only ACTIVE assignments
AND (ea.end_date IS NULL OR ea.end_date > CURRENT_DATE)
ORDER BY ea.allocation_percentage DESC;

-- Calculate total
SELECT 
    SUM(ea.allocation_percentage) AS total_allocation
FROM hr_erp.employee_assignments ea
WHERE ea.employee_id = :employee_id
AND ea.approved_by IS NOT NULL
AND (ea.end_date IS NULL OR ea.end_date > CURRENT_DATE);
```

**Response Template**:
```
Employee: **{{full_name}}** (ID: {{employee_id}})

Current Assignments:
{{#each assignments}}
{{@index + 1}}. {{project_name}} - {{allocation_percentage}}% ({{role}})
{{/each}}

📊 Allocation Summary:
- Total Allocated: {{total_allocation}}% / 100%
- Available Capacity: {{100 - total_allocation}}%
- Status: {{#if total_allocation > 100}}🔴 OVER-ALLOCATED{{else if total_allocation > 90}}⚠️ NEAR LIMIT{{else}}✅ HEALTHY{{/if}}

📋 Governance Rule 5 (Allocation Limit):
- Database CHECK constraint prevents allocation >100%
- Constraint: CHECK (total_allocation <= 100)
- State derived from: approved_by IS NOT NULL AND (end_date IS NULL OR end_date > CURRENT_DATE)

{{#if total_allocation > 100}}
🚨 ERROR: This should not be possible! Database constraint violated.
Please contact System Administrator immediately.
{{else if total_allocation == 100}}
💡 Note: Employee at maximum capacity. Cannot accept new assignments without reducing existing allocations.
{{else}}
💡 Employee can accept assignments up to {{100 - total_allocation}}%.
{{/if}}
```

**Governance Rules Applied**: Rule 5 (Allocation Limit - DB enforced)

---

## 🗺️ CATEGORY 5: GIS ASSETS

### Q8: "Show me GIS assets waiting for validation"

**User Intent**: See uploaded but not yet validated assets (for GIS Manager)

**SQL Query**:
```sql
SELECT 
    ga.asset_id,
    ga.asset_type,
    p.project_id,
    p.project_name,
    ga.description,
    ga.created_by,
    u.full_name AS creator_name,
    ga.created_at,
    ST_AsText(ga.geometry) AS location_wkt,
    -- Calculate distance from project
    ST_Distance(
        ga.geometry::geography,
        ST_SetSRID(ST_MakePoint(p.location_longitude, p.location_latitude), 4326)::geography
    ) / 1000 AS distance_from_project_km
FROM gis_data.gis_assets ga
JOIN core_erp.projects p ON p.project_id = ga.project_id
JOIN users u ON u.id = ga.created_by
WHERE ga.validated_by IS NULL  -- UPLOADED state
AND ga.published_at IS NULL
AND p.closed_at IS NULL  -- Project not closed
ORDER BY ga.created_at ASC;
```

**Response Template**:
```
🗺️ {{count}} GIS assets awaiting validation:

{{#each assets}}
{{@index + 1}}. **{{asset_type}}** (Asset #{{asset_id}})
   - Project: {{project_name}}
   - Description: {{description}}
   - Uploaded by: {{creator_name}} ({{days_ago}} days ago)
   - Distance from project: {{distance_from_project_km | round(1)}}km
   {{#if distance_from_project_km > 45}}⚠️ NEAR LIMIT (50km max){{/if}}
   {{#if days_ago > 3}}⚠️ OVERDUE (>3 days){{/if}}

{{/each}}

📋 Governance Rules Applied:
- Rule 4 (Geographic Validation): Assets must be within 50km of project
- Rule 6 (Libya Bounds): Assets must be within Libya bounds (14°N-33°N, 9°E-25°E)
- State derived from: validated_by IS NULL AND published_at IS NULL

💡 Recommendation:
{{#if has_near_limit_assets}}
- Prioritize assets near 50km limit (verify coordinates carefully)
{{/if}}
- Validate oldest assets first (FIFO)

🔍 To validate: POST /api/erp/gis-assets/{asset_id}/validate
```

**Governance Rules Applied**: Rule 4 (Geographic Validation), Rule 6 (Libya Bounds)

---

## ❓ CATEGORY 6: "WHY" QUESTIONS

### Q9: "Why can't I approve this journal entry?" (Entry #237)

**User Intent**: Understand permission denial

**Analysis Process**:
1. Fetch journal entry details
2. Check user role
3. Check entry state
4. Check creator vs approver
5. Identify blocking rule

**SQL Query**:
```sql
SELECT 
    je.entry_id,
    je.created_by,
    u_creator.full_name AS creator_name,
    je.approved_by,
    je.posted_at,
    je.deleted_at,
    p.project_id,
    p.project_name,
    p.approved_by AS project_approved_by,
    p.closed_at AS project_closed_at
FROM finance_erp.journal_entries je
JOIN users u_creator ON u_creator.id = je.created_by
JOIN core_erp.projects p ON p.project_id = je.project_id
WHERE je.entry_id = :entry_id;
```

**Response Logic**:
```python
# Pseudo-code for "why" logic
entry_state = derive_state(entry)
project_state = derive_state(project)

if user_role != 'FINANCE_MANAGER':
    return "Only Finance Managers can approve journal entries (Rule 11: Role-Based Access)"

if entry.created_by == current_user.id:
    return "Cannot approve your own journal entry (Rule 2: Segregation of Duties)"

if entry_state != 'PENDING':
    return f"Cannot approve entry in {entry_state} state (Rule 10: State-Based Permissions)"

if project_state != 'ACTIVE':
    return f"Cannot approve entries for {project_state} projects (Rule 8: Immutability After Closure)"

return "Approval allowed"
```

**Response Template**:
```
❌ You cannot approve Journal Entry #{{entry_id}} for the following reason:

**{{blocking_reason}}**

📋 Governance Rule: {{rule_id}} - {{rule_name}}
{{rule_explanation}}

📊 Current Status:
- Entry State: {{entry_state}} (derived from approved_by, posted_at, deleted_at)
- Project: {{project_name}} ({{project_state}})
- Created by: {{creator_name}}
- Your Role: {{user_role}}

✅ To Proceed:
{{next_steps}}

📖 Learn More: See GOVERNANCE_CORE.md, Rule {{rule_id}} for full explanation
```

**Governance Rules Applied**: Rule 2, Rule 10, Rule 11 (depending on scenario)

---

### Q10: "Why was my GIS upload rejected?" (Asset #94)

**User Intent**: Understand constraint violation

**SQL Query**:
```sql
-- Query recent failed operations from logs
SELECT 
    operation_log.timestamp,
    operation_log.operation,
    operation_log.entity_type,
    operation_log.entity_id,
    operation_log.error_message,
    operation_log.user_id
FROM operation_logs operation_log
WHERE operation_log.entity_type = 'gis_asset'
AND operation_log.entity_id = :asset_id
AND operation_log.success = FALSE
ORDER BY operation_log.timestamp DESC
LIMIT 1;

-- If asset exists in DB, query details
SELECT 
    ga.asset_id,
    ga.project_id,
    p.project_name,
    p.location_latitude AS project_lat,
    p.location_longitude AS project_lon,
    ST_Y(ga.geometry) AS asset_lat,
    ST_X(ga.geometry) AS asset_lon,
    ST_Distance(
        ga.geometry::geography,
        ST_SetSRID(ST_MakePoint(p.location_longitude, p.location_latitude), 4326)::geography
    ) / 1000 AS distance_km
FROM gis_data.gis_assets ga
JOIN core_erp.projects p ON p.project_id = ga.project_id
WHERE ga.asset_id = :asset_id;
```

**Response Template**:
```
❌ Your GIS upload (Asset #{{asset_id}}) was rejected for the following reason:

**{{error_message}}**

📍 Location Details:
- Asset Location: {{asset_lat}}°N, {{asset_lon}}°E
- Project Location: {{project_lat}}°N, {{project_lon}}°E ({{project_name}})
- Distance: {{distance_km | round(1)}}km
- Maximum Allowed: 50km

📋 Governance Rule 4 (Geographic Validation):
"GIS assets must be within 50km of project location. This prevents misattribution 
of infrastructure and ensures spatial accuracy."

🔒 Database Trigger Enforcement:
```sql
CREATE TRIGGER trg_spatial_features_project_validation
BEFORE INSERT OR UPDATE ON gis_data.gis_assets
FOR EACH ROW EXECUTE FUNCTION validate_feature_in_project_area();
```
This trigger automatically blocks uploads >50km.

✅ To Proceed:
1. **Verify Coordinates**: Check if GPS coordinates are correct (most common issue)
2. **Different Project**: If correct, asset may belong to different project
3. **Expand Boundary**: If legitimately part of {{project_name}}, request GIS Manager to expand project boundary

🔍 Nearest Projects (for reference):
{{#each nearby_projects}}
- {{project_name}}: {{distance_km}}km from asset {{#if distance_km < 50}}✅ WITHIN LIMIT{{/if}}
{{/each}}

💡 Recommendation: {{recommendation}}
```

**Governance Rules Applied**: Rule 4 (Geographic Validation), Rule 6 (Libya Bounds)

---

## 🔒 SAFETY RULES

### Safety Rule 1: Query Mutation Detection

**Implementation**:
```python
def is_safe_query(sql: str) -> tuple[bool, str]:
    """Check if query is read-only."""
    
    forbidden_keywords = [
        'INSERT', 'UPDATE', 'DELETE', 'DROP', 'ALTER', 
        'TRUNCATE', 'CREATE', 'GRANT', 'REVOKE'
    ]
    
    sql_upper = sql.upper()
    
    for keyword in forbidden_keywords:
        if keyword in sql_upper:
            return False, f"Assistant cannot execute {keyword} operations (Rule 12: Read-Only Assistant)"
    
    return True, "Query is safe"
```

---

### Safety Rule 2: Row Limit

**Implementation**:
```python
MAX_ROWS = 1000

def execute_assistant_query(sql: str) -> list:
    """Execute query with row limit."""
    
    # Add LIMIT if not present
    if 'LIMIT' not in sql.upper():
        sql += f' LIMIT {MAX_ROWS}'
    
    return db.execute(sql)
```

---

### Safety Rule 3: Timeout

**Implementation**:
```python
QUERY_TIMEOUT_SECONDS = 30

def execute_assistant_query(sql: str) -> list:
    """Execute query with timeout."""
    
    # Set statement timeout
    db.execute(f'SET statement_timeout = {QUERY_TIMEOUT_SECONDS * 1000}')
    
    try:
        return db.execute(sql)
    except QueryTimeoutError:
        raise HTTPException(
            status_code=408,
            detail=f"Query exceeded time limit ({QUERY_TIMEOUT_SECONDS}s). Please refine your question."
        )
```

---

### Safety Rule 4: User Context

**Implementation**:
```python
def execute_assistant_query(sql: str, user: User) -> list:
    """Execute query with user context (for row-level security)."""
    
    # Set user context for RLS (if implemented)
    db.execute(f"SET app.current_user_id = {user.id}")
    
    # Execute as read-only user
    return db.execute_as_user('erp_assistant', sql)
```

---

## 🛠️ IMPLEMENTATION GUIDE

### Step 1: Create Question Parser

```python
class AssistantQueryParser:
    """Parse natural language questions into query IDs."""
    
    QUESTION_PATTERNS = {
        'Q1': [
            r'show.*project.*(?:id|#)\s*(\d+)',
            r'project.*details.*(\d+)',
            r'what.*project.*(\d+)'
        ],
        'Q2': [
            r'which.*projects.*over budget',
            r'projects.*exceeding.*budget',
            r'budget.*overruns?'
        ],
        'Q3': [
            r'pending.*journal.*project.*(\d+)',
            r'unapproved.*entries.*(\d+)',
        ],
        # ... more patterns
    }
    
    def parse(self, question: str) -> tuple[str, dict]:
        """
        Parse question and return query ID + parameters.
        
        Returns:
            (query_id, params_dict)
        """
        for query_id, patterns in self.QUESTION_PATTERNS.items():
            for pattern in patterns:
                match = re.search(pattern, question, re.IGNORECASE):
                if match:
                    return query_id, {'param': match.group(1) if match.groups() else None}
        
        return 'UNKNOWN', {}
```

---

### Step 2: Execute Query Safely

```python
class AssistantQueryExecutor:
    """Execute assistant queries with safety checks."""
    
    def __init__(self, db_session, user: User):
        self.db = db_session
        self.user = user
    
    def execute(self, query_id: str, params: dict) -> dict:
        """Execute query and return formatted results."""
        
        # Load query template
        query_template = self.get_query_template(query_id)
        
        # Safety check
        is_safe, reason = is_safe_query(query_template)
        if not is_safe:
            raise SecurityError(reason)
        
        # Execute with timeout and row limit
        try:
            sql = query_template.format(**params)
            result = self.db.execute(sql).fetchall()
            
            # Format response
            response_template = self.get_response_template(query_id)
            return self.format_response(response_template, result)
        
        except Exception as e:
            return {
                'error': True,
                'message': f"Query failed: {str(e)}"
            }
```

---

### Step 3: Format Response with Governance Citations

```python
def format_response(
    template: str,
    data: list,
    governance_rules: list[str]
) -> str:
    """Format response with data and governance citations."""
    
    # Render template with data
    response = render_template(template, data=data)
    
    # Add governance citations
    if governance_rules:
        response += "\n\n📋 Governance Rules Applied:\n"
        for rule_id in governance_rules:
            rule_text = get_rule_explanation(rule_id)
            response += f"- {rule_id}: {rule_text}\n"
    
    return response
```

---

### Step 4: FastAPI Integration

```python
@app.post("/api/assistant/ask")
async def ask_assistant(
    question: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Ask AI Assistant a question.
    
    Assistant is READ-ONLY and cites governance rules.
    """
    
    # Parse question
    parser = AssistantQueryParser()
    query_id, params = parser.parse(question)
    
    if query_id == 'UNKNOWN':
        return {
            'answer': "I don't understand that question. Try asking about:\n"
                     "- Project status\n"
                     "- Budget overruns\n"
                     "- Pending approvals\n"
                     "- Employee allocation\n"
                     "- GIS assets"
        }
    
    # Execute query
    executor = AssistantQueryExecutor(db, current_user)
    result = executor.execute(query_id, params)
    
    return {
        'question': question,
        'query_id': query_id,
        'answer': result['formatted_response'],
        'data': result['raw_data'],
        'governance_rules': result['rules_applied']
    }
```

---

## 🎯 QUICK REFERENCE

### Supported Question Types

| Category | Example Question | Query ID | Governance Rules |
|----------|-----------------|----------|------------------|
| Project Status | "Show me project 15" | Q1 | Rule 1 (Project-Centric) |
| Budget Analysis | "Which projects are over budget?" | Q2 | Rule 9 (Budget Warning) |
| Approval Queue | "What needs my approval?" | Q5/Q6 | Rule 2, 10, 11 |
| Financial | "Pending entries for project 15" | Q3 | Rule 2, 10 |
| Employee | "Is employee 42 over-allocated?" | Q7 | Rule 5 (Allocation Limit) |
| GIS | "Assets waiting validation" | Q8 | Rule 4, 6 |
| Explainability | "Why can't I approve this?" | Q9 | Multiple (context-dependent) |

---

### Assistant Capabilities

✅ **CAN DO**:
- Query project status and financials
- Calculate budget spending
- List pending approvals
- Check employee allocation
- Show GIS asset queues
- Explain governance rules
- Detect anomalies (over budget, stale approvals)
- Generate reports

❌ **CANNOT DO**:
- Create, update, or delete any records
- Approve entries
- Post to ledger
- Close projects
- Modify budgets
- Execute any `INSERT`, `UPDATE`, `DELETE`

---

## 🚀 GO-LIVE CHECKLIST

- [ ] Database user `erp_assistant` created with SELECT-only permissions
- [ ] All 10 query templates tested with real data
- [ ] Response templates rendered correctly
- [ ] Governance rule citations verified accurate
- [ ] Safety checks blocking mutations
- [ ] Timeout and row limits working
- [ ] Question parser recognizing common patterns
- [ ] "Why" logic correctly identifying blocking rules

---

**Document Status**: ✅ READY FOR IMPLEMENTATION  
**Integration Point**: FastAPI endpoint `/api/assistant/ask`  
**Dependencies**: EXECUTABLE_RULES.py (for "why" logic)  
**Next Document**: GOVERNANCE_SCENARIOS.md (test cases)

---

END OF ASSISTANT QUERY MAP
