# Multi-Tenant Architecture - Example Data Flow

## Document Information
- **Created**: March 5, 2026
- **System**: Multi-Tenant Infrastructure Intelligence Platform
- **Version**: 1.0
- **Purpose**: Demonstrate complete data isolation and tenant management workflows

---

## Table of Contents
1. [Architecture Overview](#architecture-overview)
2. [Scenario 1: Tenant Registration](#scenario-1-tenant-registration)
3. [Scenario 2: API Request with Tenant Context](#scenario-2-api-request-with-tenant-context)
4. [Scenario 3: Cross-Tenant Data Isolation](#scenario-3-cross-tenant-data-isolation)
5. [Scenario 4: Resource Limit Enforcement](#scenario-4-resource-limit-enforcement)
6. [Scenario 5: Feature Flag Management](#scenario-5-feature-flag-management)
7. [Scenario 6: Tenant Usage Analytics](#scenario-6-tenant-usage-analytics)
8. [Security Best Practices](#security-best-practices)

---

## Architecture Overview

### Multi-Tenant Isolation Strategy

The platform implements **Database-Level Tenant Isolation** with **Application-Level Enforcement**:

```
┌──────────────────────────────────────────────────────────────┐
│                    CLIENT APPLICATIONS                        │
│  (Riyadh Web App)   (Jeddah Mobile)   (Dubai Dashboard)     │
└──────────────────────────────────────────────────────────────┘
                            ↓
┌──────────────────────────────────────────────────────────────┐
│                   REQUEST HEADERS                             │
│  X-Tenant-Code: RIYADH     X-Tenant-ID: uuid-123             │
│  or subdomain: riyadh.platform.gov.sa                        │
└──────────────────────────────────────────────────────────────┘
                            ↓
┌──────────────────────────────────────────────────────────────┐
│              TENANT ISOLATION MIDDLEWARE                      │
│  1. Extract tenant identifier from request                    │
│  2. Load tenant from database                                 │
│  3. Validate tenant status (active/suspended/trial)          │
│  4. Attach tenant context to request.state                   │
│  5. Log access for audit trail                               │
└──────────────────────────────────────────────────────────────┘
                            ↓
┌──────────────────────────────────────────────────────────────┐
│                  APPLICATION ROUTERS                          │
│  - Every query includes WHERE tenant_id = $tenant_id         │
│  - No cross-tenant data access possible                      │
│  - Feature flags checked per tenant                          │
└──────────────────────────────────────────────────────────────┘
                            ↓
┌──────────────────────────────────────────────────────────────┐
│                     DATABASE LAYER                            │
│  - All core tables have tenant_id foreign key                │
│  - Indexes on (tenant_id, other_columns)                     │
│  - Optional: Row Level Security (RLS) for extra protection   │
└──────────────────────────────────────────────────────────────┘
```

### Tenant Identification Methods

**Priority Order**:
1. **X-Tenant-ID Header** (UUID) - Most explicit
2. **X-Tenant-Code Header** (e.g., "RIYADH") - User-friendly
3. **Subdomain** (riyadh.platform.gov.sa) - Transparent
4. **Query Parameter** (?tenant_code=RIYADH) - Fallback

---

## Scenario 1: Tenant Registration

### Use Case
A new city (Makkah Municipality) wants to join the platform.

### Step 1: Registration Request

**Endpoint**: `POST /api/v1/tenants/register`

```bash
curl -X POST https://platform.gov.sa/api/v1/tenants/register \
  -H "Content-Type: application/json" \
  -d '{
    "tenant_name": "Makkah Municipality",
    "tenant_code": "MAKKAH",
    "organization_type": "municipality",
    "country": "Saudi Arabia",
    "region": "Makkah Region",
    "city": "Makkah",
    "primary_contact_name": "Dr. Ahmed Al-Ghamdi",
    "primary_contact_email": "ahmed.ghamdi@makkah.gov.sa",
    "primary_contact_phone": "+966-12-5551234",
    "subscription_tier": "premium",
    "primary_color": "#006C35"
  }'
```

### Step 2: System Processing

**Database Actions**:
```sql
-- 1. Check uniqueness
SELECT tenant_id FROM tenants WHERE tenant_code = 'MAKKAH';
-- Result: NULL (doesn't exist, proceed)

-- 2. Create tenant using function
SELECT create_tenant(
    'Makkah Municipality',
    'MAKKAH',
    'Saudi Arabia',
    'municipality',
    'premium'
);
-- Result: UUID generated, e.g., '550e8400-e29b-41d4-a716-446655440001'

-- 3. Update additional details
UPDATE tenants SET
    region = 'Makkah Region',
    city = 'Makkah',
    primary_contact_name = 'Dr. Ahmed Al-Ghamdi',
    primary_contact_email = 'ahmed.ghamdi@makkah.gov.sa',
    primary_contact_phone = '+966-12-5551234',
    primary_color = '#006C35'
WHERE tenant_id = '550e8400-e29b-41d4-a716-446655440001';

-- 4. Set subscription limits based on tier (premium)
UPDATE tenants SET
    max_users = 300,
    max_projects = 150,
    max_assets = 30000,
    subscription_ends_at = NOW() + INTERVAL '1 year'
WHERE tenant_id = '550e8400-e29b-41d4-a716-446655440001';
```

### Step 3: Registration Response

```json
{
  "success": true,
  "tenant_id": "550e8400-e29b-41d4-a716-446655440001",
  "tenant_code": "MAKKAH",
  "message": "Tenant 'Makkah Municipality' registered successfully!",
  "trial_ends_at": null,
  "next_steps": [
    "1. Log in to the platform using your credentials",
    "2. Set up your first user accounts",
    "3. Configure GIS layers and infrastructure assets",
    "4. Explore the dashboard and analytics",
    "5. Contact support if you need assistance: support@platform.gov.sa"
  ]
}
```

### Step 4: Subdomain Setup (Optional)

**DNS Configuration**:
```
makkah.platform.gov.sa → CNAME platform.gov.sa
```

**Platform automatically detects subdomain and maps to tenant_code "MAKKAH"**

---

## Scenario 2: API Request with Tenant Context

### Use Case
Riyadh Municipality engineer wants to create a new infrastructure project.

### Request 1: Using X-Tenant-Code Header

```bash
curl -X POST https://platform.gov.sa/api/v1/projects \
  -H "Content-Type: application/json" \
  -H "X-Tenant-Code: RIYADH" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..." \
  -d '{
    "project_name": "King Fahd Road Expansion",
    "project_type": "road_infrastructure",
    "location": "King Fahd Road, Riyadh",
    "budget": 50000000,
    "start_date": "2026-04-01",
    "end_date": "2027-03-31"
  }'
```

### Middleware Processing Flow

**Step 1: Extract Tenant Identifier**
```python
# TenantIsolationMiddleware.dispatch()
tenant_code = request.headers.get("X-Tenant-Code")  # "RIYADH"
```

**Step 2: Load Tenant from Database**
```python
async with db_pool.acquire() as conn:
    row = await conn.fetchrow("""
        SELECT tenant_id, tenant_code, tenant_name, subscription_tier,
               features_enabled, max_users, max_projects, max_assets, status
        FROM tenants
        WHERE tenant_code = $1 AND status != 'deleted'
    """, "RIYADH")
    
    # Result:
    # tenant_id: '11111111-1111-1111-1111-111111111111'
    # tenant_name: 'Riyadh Municipality'
    # status: 'active'
    # subscription_tier: 'enterprise'
    # features_enabled: {"gis": true, "ai": true, "forecasting": true}
```

**Step 3: Validate Tenant Status**
```python
if tenant.status != 'active':
    # Return error (403 Forbidden or 410 Gone)
    pass
# Status is 'active', proceed
```

**Step 4: Attach to Request State**
```python
request.state.tenant = tenant
request.state.tenant_id = '11111111-1111-1111-1111-111111111111'
```

**Step 5: Process Request**
```python
# In router handler
@app.post("/api/v1/projects")
async def create_project(
    project: ProjectCreate,
    tenant_id: str = Depends(get_tenant_id),
    db: Connection = Depends(get_db)
):
    # tenant_id is automatically available and verified
    result = await db.fetchrow("""
        INSERT INTO projects (
            tenant_id, project_name, project_type, 
            location, budget, start_date, end_date
        ) VALUES ($1, $2, $3, $4, $5, $6, $7)
        RETURNING project_id
    """,
        tenant_id,  # ← AUTOMATIC TENANT ISOLATION
        project.project_name,
        project.project_type,
        project.location,
        project.budget,
        project.start_date,
        project.end_date
    )
    
    return {"project_id": result['project_id']}
```

**Step 6: Log Access**
```python
await conn.execute("""
    INSERT INTO tenant_access_logs (
        tenant_id, user_id, endpoint, method,
        ip_address, response_status, response_time_ms
    ) VALUES ($1, $2, $3, $4, $5, $6, $7)
""",
    '11111111-1111-1111-1111-111111111111',
    'user_riyadh_engineer_001',
    '/api/v1/projects',
    'POST',
    '203.0.113.45',
    201,
    145
)
```

### Response

```json
{
  "project_id": "proj-2026030501-RIYADH-001",
  "message": "Project created successfully"
}
```

**Response Headers**:
```
X-Tenant-ID: 11111111-1111-1111-1111-111111111111
X-Tenant-Code: RIYADH
X-Response-Time: 145ms
```

---

## Scenario 3: Cross-Tenant Data Isolation

### Use Case
Demonstrate that tenants CANNOT access each other's data.

### Setup: Multiple Tenants with Projects

**Database State**:
```sql
-- Riyadh Municipality Projects
INSERT INTO projects (tenant_id, project_name, project_type)
VALUES 
    ('11111111-1111-1111-1111-111111111111', 'King Fahd Road Expansion', 'road'),
    ('11111111-1111-1111-1111-111111111111', 'Metro Green Line Extension', 'transit');

-- Jeddah Municipality Projects  
INSERT INTO projects (tenant_id, project_name, project_type)
VALUES 
    ('22222222-2222-2222-2222-222222222222', 'Corniche Renewal', 'public_space'),
    ('22222222-2222-2222-2222-222222222222', 'North Jeddah Water Network', 'utilities');

-- Dubai Municipality Projects
INSERT INTO projects (tenant_id, project_name, project_type)
VALUES 
    ('33333333-3333-3333-3333-333333333333', 'Dubai Metro Red Line', 'transit'),
    ('33333333-3333-3333-3333-333333333333', 'Smart City Phase 2', 'smart_city');
```

### Attempt 1: Riyadh User Lists Projects

**Request**:
```bash
curl -X GET https://platform.gov.sa/api/v1/projects \
  -H "X-Tenant-Code: RIYADH" \
  -H "Authorization: Bearer riyadh_token"
```

**SQL Query Executed**:
```sql
SELECT * FROM projects 
WHERE tenant_id = '11111111-1111-1111-1111-111111111111'
ORDER BY created_at DESC;
```

**Response**:
```json
{
  "projects": [
    {
      "project_id": "proj-001",
      "project_name": "King Fahd Road Expansion",
      "project_type": "road"
    },
    {
      "project_id": "proj-002",
      "project_name": "Metro Green Line Extension",
      "project_type": "transit"
    }
  ],
  "total": 2
}
```

✅ **Result**: Only Riyadh's 2 projects returned.

### Attempt 2: Jeddah User Lists Projects

**Request**:
```bash
curl -X GET https://platform.gov.sa/api/v1/projects \
  -H "X-Tenant-Code: JEDDAH" \
  -H "Authorization: Bearer jeddah_token"
```

**SQL Query Executed**:
```sql
SELECT * FROM projects 
WHERE tenant_id = '22222222-2222-2222-2222-222222222222'
ORDER BY created_at DESC;
```

**Response**:
```json
{
  "projects": [
    {
      "project_id": "proj-003",
      "project_name": "Corniche Renewal",
      "project_type": "public_space"
    },
    {
      "project_id": "proj-004",
      "project_name": "North Jeddah Water Network",
      "project_type": "utilities"
    }
  ],
  "total": 2
}
```

✅ **Result**: Only Jeddah's 2 projects returned. No access to Riyadh or Dubai data.

### Attempt 3: Malicious User Tries to Access Another Tenant

**Request** (Attacker tries to manipulate tenant header):
```bash
curl -X GET https://platform.gov.sa/api/v1/projects \
  -H "X-Tenant-Code: RIYADH" \
  -H "Authorization: Bearer jeddah_token"  # ← Jeddah user's token
```

**Middleware Detection**:
```python
# Token validation extracts user's tenant_id
token_tenant_id = decode_jwt(token)['tenant_id']  # '22222222-...' (Jeddah)
header_tenant_code = request.headers.get("X-Tenant-Code")  # 'RIYADH'

# Load tenant from header
loaded_tenant_id = load_tenant(header_tenant_code)  # '11111111-...' (Riyadh)

# MISMATCH DETECTED
if token_tenant_id != loaded_tenant_id:
    return 403 Forbidden
```

**Response**:
```json
{
  "error": "tenant_mismatch",
  "message": "Your authentication token does not match the requested tenant.",
  "details": "Access denied for security reasons."
}
```

❌ **Result**: Attack prevented. Cross-tenant access blocked.

---

## Scenario 4: Resource Limit Enforcement

### Use Case
Tenant approaching user limit triggers warning.

### Setup: Jeddah Municipality Limits

**Database State**:
```sql
SELECT 
    tenant_name,
    max_users,
    (SELECT COUNT(*) FROM users WHERE tenant_id = t.tenant_id) as current_users
FROM tenants t
WHERE tenant_code = 'JEDDAH';

-- Result:
-- tenant_name: 'Jeddah Municipality'
-- max_users: 300
-- current_users: 298
```

### Attempt: Add New User

**Request**:
```bash
curl -X POST https://platform.gov.sa/api/v1/users \
  -H "X-Tenant-Code: JEDDAH" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Mohammed Hassan",
    "email": "mhasan@jeddah.gov.sa",
    "role": "engineer"
  }'
```

**Backend Processing**:
```python
@app.post("/api/v1/users")
async def create_user(
    user: UserCreate,
    tenant_id: str = Depends(get_tenant_id),
    db_pool = Depends(get_db_pool)
):
    # Check tenant limit BEFORE creating user
    has_capacity, stats = await check_tenant_resource_limit(
        db_pool, tenant_id, 'users'
    )
    
    # stats = {
    #     'current': 298,
    #     'limit': 300,
    #     'available': 2,
    #     'usage_percent': 99.33
    # }
    
    if not has_capacity:
        raise HTTPException(
            status_code=400,
            detail=f"User limit reached: {stats['current']}/{stats['limit']}. Please upgrade your subscription."
        )
    
    # Capacity available (99.33% < 100%), create user
    user_id = await create_user_in_db(tenant_id, user)
    
    # Send warning if approaching limit (> 90%)
    if stats['usage_percent'] > 90:
        await send_limit_warning_email(
            tenant_id,
            resource='users',
            usage_percent=stats['usage_percent'],
            remaining=stats['available']
        )
    
    return {"user_id": user_id, "warning": "Approaching user limit (99% used)"}
```

**Response**:
```json
{
  "user_id": "user-jeddah-299",
  "warning": "Approaching user limit (99% used). Only 1 user slot remaining.",
  "upgrade_url": "/api/v1/tenants/upgrade"
}
```

### Next User Creation (300/300)

**Request**: Same as above

**Response**:
```json
{
  "user_id": "user-jeddah-300",
  "warning": "User limit reached (100%). Please upgrade to add more users.",
  "current_usage": {
    "users": "300/300",
    "projects": "87/150",
    "assets": "12450/30000"
  }
}
```

### Next User Creation (301/300) - BLOCKED

**Request**: Same as above

**Response** (400 Bad Request):
```json
{
  "error": "resource_limit_exceeded",
  "message": "User limit reached: 300/300. Please upgrade your subscription.",
  "details": {
    "resource": "users",
    "current": 300,
    "limit": 300,
    "subscription_tier": "premium"
  },
  "upgrade_options": [
    {
      "tier": "enterprise",
      "max_users": 500,
      "price": "Contact Sales"
    }
  ]
}
```

---

## Scenario 5: Feature Flag Management

### Use Case
Tenant wants to enable/disable AI forecasting feature.

### Current Feature Status

**Request**:
```bash
curl -X GET https://platform.gov.sa/api/v1/tenants/current \
  -H "X-Tenant-Code: RIYADH"
```

**Response**:
```json
{
  "tenant_id": "11111111-1111-1111-1111-111111111111",
  "tenant_name": "Riyadh Municipality",
  "subscription_tier": "enterprise",
  "features_enabled": {
    "gis": true,
    "ai": true,
    "forecasting": true,
    "conversation": true
  }
}
```

### Disable AI Feature

**Request**:
```bash
curl -X POST https://platform.gov.sa/api/v1/tenants/features \
  -H "X-Tenant-Code: RIYADH" \
  -H "Content-Type: application/json" \
  -d '{
    "feature_name": "ai",
    "enabled": false
  }'
```

**Response**:
```json
{
  "success": true,
  "message": "Feature 'ai' disabled successfully",
  "feature": "ai",
  "enabled": false
}
```

### Attempt to Use Disabled Feature

**Request**:
```bash
curl -X POST https://platform.gov.sa/api/v1/ai/predict \
  -H "X-Tenant-Code: RIYADH" \
  -H "Content-Type: application/json" \
  -d '{"asset_id": "asset-123", "prediction_type": "failure"}'
```

**Backend Processing**:
```python
@app.post("/api/v1/ai/predict")
@require_feature("ai")  # ← Decorator checks feature flag
async def predict_failure(
    request: PredictionRequest,
    tenant: TenantContext = Depends(get_tenant_context)
):
    # This code never executes because decorator blocks request
    pass
```

**Response** (403 Forbidden):
```json
{
  "error": "feature_not_enabled",
  "message": "Feature 'ai' not enabled for tenant 'Riyadh Municipality'",
  "details": "This feature is not included in your current subscription.",
  "subscription_tier": "enterprise"
}
```

**Response Headers**:
```
X-Feature-Required: ai
X-Subscription-Tier: enterprise
```

---

## Scenario 6: Tenant Usage Analytics

### Use Case
Tenant administrator wants to view usage statistics.

### Request: Usage Stats

```bash
curl -X GET https://platform.gov.sa/api/v1/tenants/usage \
  -H "X-Tenant-Code: JEDDAH" \
  -H "Authorization: Bearer admin_token"
```

**Response**:
```json
{
  "tenant_id": "22222222-2222-2222-2222-222222222222",
  "tenant_name": "Jeddah Municipality",
  
  "active_users": 298,
  "total_projects": 87,
  "total_assets": 12450,
  "total_operations": 543,
  "total_reports": 1829,
  
  "max_users": 300,
  "max_projects": 150,
  "max_assets": 30000,
  
  "users_available": 2,
  "projects_available": 63,
  "assets_available": 17550,
  
  "users_usage_percent": 99.33,
  "projects_usage_percent": 58.00,
  "assets_usage_percent": 41.50
}
```

### Request: Activity Metrics

```bash
curl -X GET https://platform.gov.sa/api/v1/tenants/activity \
  -H "X-Tenant-Code: JEDDAH"
```

**Response**:
```json
{
  "tenant_id": "22222222-2222-2222-2222-222222222222",
  "tenant_name": "Jeddah Municipality",
  
  "api_calls_24h": 8542,
  "active_users_24h": 127,
  
  "new_reports_7d": 89,
  "new_operations_7d": 34,
  
  "conversations_30d": 1247,
  
  "last_access": "2026-03-05T14:32:18Z",
  "status": "active"
}
```

### Usage Dashboard Visualization

```
┌─────────────────────────────────────────────────────────────┐
│           JEDDAH MUNICIPALITY - USAGE DASHBOARD             │
└─────────────────────────────────────────────────────────────┘

📊 RESOURCE USAGE

  Users:     ████████████████████▌ 99.33%  (298/300) ⚠️
  Projects:  ███████████▌          58.00%  (87/150)
  Assets:    ████████▌             41.50%  (12,450/30,000)

⚡ ACTIVITY (Last 24 Hours)

  API Calls:      8,542
  Active Users:   127
  Avg Response:   142ms

📅 RECENT (Last 7 Days)

  New Reports:        89
  New Operations:     34
  Conversations:      1,247

⏰ LAST ACTIVITY: 2 minutes ago
```

---

## Security Best Practices

### 1. Always Include Tenant Context

❌ **WRONG**:
```python
# Query without tenant filter
projects = await db.fetch("SELECT * FROM projects")
```

✅ **CORRECT**:
```python
# Always filter by tenant_id
projects = await db.fetch(
    "SELECT * FROM projects WHERE tenant_id = $1",
    tenant_id
)
```

### 2. Use Dependency Injection

✅ **CORRECT**:
```python
from tenant_middleware import get_tenant_id, get_tenant_context

@app.get("/api/v1/projects")
async def get_projects(tenant_id: str = Depends(get_tenant_id)):
    # tenant_id is automatically validated by middleware
    return await fetch_projects(tenant_id)
```

### 3. Index All Tenant Queries

✅ **CORRECT**:
```sql
CREATE INDEX idx_projects_tenant_status 
ON projects(tenant_id, status);

CREATE INDEX idx_assets_tenant_type 
ON assets(tenant_id, asset_type);
```

### 4. Audit All Cross-Tenant Operations

```python
async def audit_cross_tenant_access(
    requesting_tenant_id: str,
    target_tenant_id: str,
    operation: str
):
    if requesting_tenant_id != target_tenant_id:
        await log_security_event(
            event_type="cross_tenant_attempt",
            requesting_tenant=requesting_tenant_id,
            target_tenant=target_tenant_id,
            operation=operation,
            blocked=True
        )
        raise HTTPException(403, "Cross-tenant access denied")
```

### 5. Test Tenant Isolation

```python
# Unit test for tenant isolation
async def test_tenant_isolation():
    # Create data for Tenant A
    proj_a = await create_project(tenant_id="tenant-A", name="Project A")
    
    # Create data for Tenant B
    proj_b = await create_project(tenant_id="tenant-B", name="Project B")
    
    # Tenant A should only see their project
    tenant_a_projects = await get_projects(tenant_id="tenant-A")
    assert len(tenant_a_projects) == 1
    assert tenant_a_projects[0].name == "Project A"
    
    # Tenant B should only see their project
    tenant_b_projects = await get_projects(tenant_id="tenant-B")
    assert len(tenant_b_projects) == 1
    assert tenant_b_projects[0].name == "Project B"
```

---

## Performance Considerations

### Database Query Optimization

**Slow Query** (Missing tenant index):
```sql
-- 2.3 seconds on 1M assets
SELECT * FROM assets 
WHERE tenant_id = '11111111-1111-1111-1111-111111111111'
AND asset_type = 'bridge';
```

**Optimized Query** (With composite index):
```sql
-- Create index
CREATE INDEX idx_assets_tenant_type 
ON assets(tenant_id, asset_type);

-- 45ms on 1M assets
SELECT * FROM assets 
WHERE tenant_id = '11111111-1111-1111-1111-111111111111'
AND asset_type = 'bridge';
```

### Connection Pooling per Tenant

For high-traffic tenants, consider dedicated connection pools:

```python
# Example: Riyadh gets dedicated pool
if tenant_code == 'RIYADH':
    db_pool = riyadh_dedicated_pool
else:
    db_pool = shared_pool
```

---

## Conclusion

The Multi-Tenant Architecture provides:

✅ **Complete Data Isolation** - No cross-tenant data access  
✅ **Resource Management** - Per-tenant limits enforced  
✅ **Feature Flags** - Flexible feature enablement  
✅ **Audit Trail** - All access logged  
✅ **Scalability** - Support unlimited tenants  
✅ **Security** - Multiple validation layers  

**Next Steps**:
1. Deploy schema migration to database
2. Test tenant middleware with real requests
3. Monitor tenant access logs
4. Set up automated limit warnings
5. Create tenant admin dashboard

---

*Document Version: 1.0*  
*Last Updated: March 5, 2026*  
*System: Multi-Tenant Infrastructure Platform*
