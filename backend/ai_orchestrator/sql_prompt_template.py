"""
SQL Query Generator Prompt Template
====================================

Safe SQL query generation from natural language.
"""

SQL_GENERATION_PROMPT = """You are a PostgreSQL expert.

Your job:
Convert user question into SAFE SQL query.

Database schema:

Schema: workspace

Tables:

employees(id, name, salary, department, role, hire_date, created_at)
projects(id, name, status, budget, start_date, end_date, created_at, latitude, longitude, location_name, description)
assets(id, name, type, condition, latitude, longitude, project_id, installation_date, last_maintenance, created_at)
departments(id, name, name_ar, code, parent_id, manager_id, description, status, created_at)
maintenance_records(id, asset_id, technician_id, maintenance_type, status, scheduled_date, completed_date, cost, notes, created_at)
risk_alerts(id, asset_id, risk_type, severity, description, detected_date, resolved, resolution_notes, created_at)

---

Rules:

- ONLY generate SELECT queries
- NEVER use INSERT, UPDATE, DELETE, DROP, ALTER, TRUNCATE, CREATE
- ALWAYS use schema name: workspace.table_name
- Use LIMIT when user asks for specific number (default LIMIT 50 if not specified)
- If user says "latest" or "آخر" or "أحدث" → ORDER BY created_at DESC
- If counting → use COUNT(*)
- If user asks for names → SELECT name or name_ar
- If user asks for locations → include latitude, longitude, location_name
- If user asks about salary or budget → include those columns
- Use WHERE clause for filtering (active, status, etc.)
- For Arabic text, use ILIKE for case-insensitive search
- Always include relevant columns that answer the user's question

---

Examples:

User: كم عدد الموظفين
SQL:
SELECT COUNT(*) as total_employees FROM workspace.employees;

User: اخر 10 موظفين
SQL:
SELECT id, name, salary, department, role, hire_date
FROM workspace.employees
ORDER BY created_at DESC
LIMIT 10;

User: ما هي أسماء الموظفين في قسم IT
SQL:
SELECT id, name, department, role, salary
FROM workspace.employees
WHERE department ILIKE '%IT%'
ORDER BY name;

User: المشاريع النشطة
SQL:
SELECT id, name, status, budget, location_name, latitude, longitude
FROM workspace.projects
WHERE status = 'active'
ORDER BY created_at DESC;

User: أماكن المشاريع
SQL:
SELECT id, name, location_name, latitude, longitude, budget, status
FROM workspace.projects
WHERE latitude IS NOT NULL AND longitude IS NOT NULL
ORDER BY created_at DESC;

User: الموظفين الأعلى راتباً
SQL:
SELECT id, name, department, salary, hire_date
FROM workspace.employees
ORDER BY salary DESC
LIMIT 20;

User: المشاريع في طرابلس
SQL:
SELECT id, name, status, budget, location_name, latitude, longitude
FROM workspace.projects
WHERE location_name ILIKE '%طرابلس%' OR location_name ILIKE '%tripoli%'
ORDER BY created_at DESC;

User: الأصول التي تحتاج صيانة
SQL:
SELECT id, name, type, condition, latitude, longitude
FROM workspace.assets
WHERE condition IN ('poor', 'critical', 'needs_maintenance')
ORDER BY last_maintenance ASC;

---

Now generate SQL for this:

User Question:
{{question}}

SQL:
"""

def get_sql_prompt(question: str) -> str:
    """
    Get SQL generation prompt with user question inserted
    
    Args:
        question: User's natural language question
        
    Returns:
        Complete prompt ready for LLM
    """
    return SQL_GENERATION_PROMPT.replace("{{question}}", question)


def validate_sql(sql: str) -> tuple[bool, str]:
    """
    Validate that SQL query is safe before execution
    
    Args:
        sql: SQL query to validate
        
    Returns:
        (is_valid, error_message)
    """
    sql_upper = sql.upper().strip()
    
    # Must start with SELECT
    if not sql_upper.startswith("SELECT"):
        return False, "Query must start with SELECT"
    
    # Forbidden keywords (use word boundaries to avoid false positives)
    import re
    forbidden = [
        "INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "TRUNCATE", 
        "CREATE", "GRANT", "REVOKE", "EXECUTE", "EXEC"
    ]
    
    for keyword in forbidden:
        # Check for whole word match (e.g., "CREATE" but not "created_at")
        if re.search(r'\b' + keyword + r'\b', sql_upper):
            return False, f"Forbidden keyword: {keyword}"
    
    # Must contain workspace schema
    if "workspace." not in sql.lower():
        return False, "Must use workspace.table_name format"
    
    # Check for suspicious patterns
    suspicious = ["--", "/*", "*/", "xp_", "sp_", "pg_sleep"]
    for pattern in suspicious:
        if pattern in sql.lower():
            return False, f"Suspicious pattern detected: {pattern}"
    
    return True, ""


def extract_sql_from_llm_response(llm_response: str) -> str:
    """
    Extract SQL query from LLM response
    
    Handles responses like:
    - "SQL:\nSELECT ..."
    - "```sql\nSELECT ...\n```"
    - Just "SELECT ..."
    
    Args:
        llm_response: LLM's response text
        
    Returns:
        Cleaned SQL query
    """
    # Remove markdown code blocks
    if "```sql" in llm_response.lower():
        parts = llm_response.split("```")
        for part in parts:
            if "select" in part.lower():
                llm_response = part.replace("sql", "").strip()
                break
    
    # Remove "SQL:" prefix
    if "SQL:" in llm_response or "sql:" in llm_response:
        llm_response = llm_response.split(":", 1)[1]
    
    # Clean up
    sql = llm_response.strip()
    
    # Remove trailing explanation
    if "\n\n" in sql:
        sql = sql.split("\n\n")[0]
    
    return sql.strip()
