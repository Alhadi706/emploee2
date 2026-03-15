# 🎯 ERP Core Foundation - Implementation Guide

**Status:** Architecture Design Complete - Ready for Review  
**Phase:** 1A - Core Foundation (Week 1)  
**Created:** 2026-02-25

---

## 📚 Documentation Files

### 1. Architecture Design
**File:** [`ERP_CORE_ARCHITECTURE.md`](./ERP_CORE_ARCHITECTURE.md)  
**Purpose:** Complete architectural specifications  
**Contents:**
- Entity Relationship Diagrams
- Table definitions with all constraints
- Trigger logic and validation rules
- Conceptual API endpoints
- Implementation checklist

**Status:** ✅ Complete - Ready for stakeholder review

---

### 2. SQL Migration Script
**File:** [`migrations/001_erp_core_foundation.sql`](./migrations/001_erp_core_foundation.sql)  
**Purpose:** Database schema creation  
**What it does:**
1. Creates 3 new schemas:
   - `core_erp` - Projects (master entity)
   - `finance_erp` - Chart of Accounts, Journal Entries
   - `hr_erp` - Employees, Assignments
2. Adds `project_id` foreign keys to existing GIS tables
3. Creates `gis_data.gis_assets` table (ERP-linked)
4. Implements triggers for:
   - Auto-update timestamps
   - Geographic validation (Libya bounds)
   - Balanced journal entries (debits = credits)
   - Assignment cost calculation
5. Creates validation functions:
   - `can_delete_project()` - Check dependencies
   - `get_project_financials()` - Financial summary
   - `find_orphan_records()` - Data integrity check
6. Creates integrity check view
7. Inserts sample data (1 project, basic chart of accounts)

**Status:** ✅ Ready to run (after review approval)

---

### 3. Test Suite
**File:** [`migrations/002_test_erp_integrity.sql`](./migrations/002_test_erp_integrity.sql)  
**Purpose:** Validates all integrity rules  
**Test Categories:**
- **Test 1:** Project constraints (location, budget, type validation)
- **Test 2:** Finance integrity (project_id mandatory, balanced entries)
- **Test 3:** HR integrity (employee assignments require projects)
- **Test 4:** GIS-ERP integration (assets must have projects)
- **Test 5:** Deletion protection (cannot delete projects with dependencies)
- **Test 6:** Validation functions (reporting, orphan detection)

**Status:** ✅ Ready to run (after migration)

---

## 🚀 Implementation Steps

### Step 1: Review Architecture (YOU ARE HERE)

**Reviewers:** Senior Architect, DBA, Lead Developer  
**Review Points:**
- [ ] Entity relationships make sense?
- [ ] Constraints are correct?
- [ ] Libya-specific requirements covered?
- [ ] Foreign key ON DELETE rules appropriate?
- [ ] Trigger logic sound?
- [ ] Sample chart of accounts acceptable?

**Action:** Read [`ERP_CORE_ARCHITECTURE.md`](./ERP_CORE_ARCHITECTURE.md)

---

### Step 2: Backup Database

**CRITICAL:** Backup before any schema changes

```bash
# Full database backup
pg_dump -U digital -h localhost -d digital_employees \
  -F c -b -v -f "backup_before_erp_core_$(date +%Y%m%d_%H%M%S).dump"

# Verify backup
pg_restore --list backup_before_erp_core_*.dump | head -20
```

**Success Criteria:**
- ✅ Backup file exists
- ✅ Backup file size > 1MB
- ✅ `pg_restore --list` shows table list

---

### Step 3: Run Migration (Test Environment First!)

```bash
# 1. Connect to test database
psql -U digital -h localhost -d digital_employees_test

# 2. Run migration
\i migrations/001_erp_core_foundation.sql

# Expected output:
# ╔════════════════════════════════════════════════════════════════╗
# ║  ✅ ERP CORE FOUNDATION MIGRATION COMPLETE                    ║
# ╚════════════════════════════════════════════════════════════════╝
```

**Verification:**
```sql
-- Check schemas exist
\dn core_erp
\dn finance_erp
\dn hr_erp

-- Check projects table
\d core_erp.projects

-- Check foreign keys
SELECT 
    conname AS constraint_name,
    conrelid::regclass AS table_name
FROM pg_constraint
WHERE confrelid = 'core_erp.projects'::regclass;

-- Should show:
-- fk_je_project              | finance_erp.journal_entries
-- fk_assignments_project     | hr_erp.employee_assignments
-- fk_gis_assets_project      | gis_data.gis_assets
-- fk_spatial_features_project| gis_data.spatial_features
```

**If migration fails:**
- Check error message carefully
- Most likely causes:
  1. PostgreSQL version < 14 (need newer version)
  2. PostGIS extension not installed (`CREATE EXTENSION postgis;`)
  3. Existing data in `gis_data.spatial_features` with invalid `project_id`
  4. Permission issues (need CREATE SCHEMA privilege)

---

### Step 4: Run Test Suite

```bash
# Run comprehensive tests
psql -U digital -h localhost -d digital_employees_test \
  -f migrations/002_test_erp_integrity.sql

# Expected output: Series of ✅ PASS messages
```

**Success Criteria:**
- ✅ All tests pass
- ✅ No `❌ FAIL` messages
- ✅ Integrity check view shows all `✅ PASS` or `⚠️ WARN`
- ✅ Orphan records count = 0
- ✅ Test data rolls back (database unchanged)

**If tests fail:**
- Read error message carefully
- Check which test failed
- Most common issues:
  1. Sample accounts not created (check chart_of_accounts table)
  2. Test project creation failed (check location validation)
  3. Foreign key violation (existing bad data)

---

### Step 5: Verify Integrity Rules (Manual Testing)

```sql
-- Test 1: Try to create journal entry without project (should FAIL)
INSERT INTO finance_erp.journal_entries (
    entry_number, entry_date, posting_date, entry_type,
    description, status, created_by
) VALUES (
    'TEST-NO-PROJECT', CURRENT_DATE, CURRENT_DATE, 'journal',
    'No project test', 'draft', 'test'
);
-- Expected: ERROR: null value in column "project_id"

-- Test 2: Check integrity view
SELECT * FROM core_erp.integrity_check;
-- Expected: All rows show ✅ PASS (or ⚠️ WARN for spatial_features if existing data)

-- Test 3: Try to delete project with data (should FAIL)
DELETE FROM core_erp.projects WHERE project_code = 'PRJ-TRIPOLI-2026';
-- Expected: ERROR: violates foreign key constraint

-- Test 4: Check project can be deleted
SELECT * FROM core_erp.can_delete_project(1);
-- Expected: can_delete=FALSE, blocking_entities shows dependencies

-- Test 5: Check project finances
SELECT * FROM core_erp.get_project_financials(1);
-- Expected: Shows budget allocated, spent, remaining
```

**Success Criteria:**
- ✅ Cannot create orphan financial records
- ✅ Cannot create orphan HR records
- ✅ Cannot create orphan GIS records
- ✅ Cannot delete projects with dependencies
- ✅ All validation functions work

---

### Step 6: Migrate Existing Data (If Any)

**If you have existing GIS data without `project_id`:**

```sql
-- 1. Create default "Legacy" project
INSERT INTO core_erp.projects (
    project_code, project_name, project_type, location, city,
    budget_allocated, start_date, status, created_by
) VALUES (
    'LEGACY-GIS-DATA',
    'Legacy GIS Data Migration',
    'other',
    ST_SetSRID(ST_MakePoint(17.228331, 26.3351), 4326),  -- Libya center
    'Various',
    0,
    '2020-01-01',
    'completed',
    'migration_script'
) RETURNING project_id;

-- 2. Update existing spatial features (if project_id is NULL)
UPDATE gis_data.spatial_features
SET project_id = (SELECT project_id FROM core_erp.projects WHERE project_code = 'LEGACY-GIS-DATA')
WHERE project_id IS NULL;

-- 3. Update existing buildings_3d (if table exists)
UPDATE gis_data.buildings_3d
SET project_id = (SELECT project_id FROM core_erp.projects WHERE project_code = 'LEGACY-GIS-DATA')
WHERE project_id IS NULL;

-- 4. Verify no orphans remain
SELECT * FROM core_erp.find_orphan_records();
-- Expected: All counts = 0
```

---

### Step 7: Run on Production

**ONLY AFTER:**
- ✅ Architecture approved by stakeholders
- ✅ Test environment migration successful
- ✅ All tests pass
- ✅ Manual verification complete
- ✅ Production backup created
- ✅ Rollback plan prepared

```bash
# 1. Backup production
pg_dump -U digital -h localhost -d digital_employees \
  -F c -b -v -f "backup_prod_before_erp_$(date +%Y%m%d_%H%M%S).dump"

# 2. Run migration during maintenance window
psql -U digital -h localhost -d digital_employees \
  -f migrations/001_erp_core_foundation.sql

# 3. Verify
psql -U digital -h localhost -d digital_employees \
  -c "SELECT * FROM core_erp.integrity_check;"

# 4. Restart application
sudo systemctl restart digital_employees_api
```

---

## 📊 Post-Migration Verification

### Check List

```sql
-- 1. Schemas exist
SELECT schema_name FROM information_schema.schemata 
WHERE schema_name IN ('core_erp', 'finance_erp', 'hr_erp');
-- Expected: 3 rows

-- 2. Tables created
SELECT COUNT(*) FROM information_schema.tables 
WHERE table_schema IN ('core_erp', 'finance_erp', 'hr_erp');
-- Expected: 7 tables

-- 3. Foreign keys enforced
SELECT COUNT(*) FROM information_schema.table_constraints 
WHERE constraint_type = 'FOREIGN KEY'
  AND table_schema IN ('core_erp', 'finance_erp', 'hr_erp', 'gis_data')
  AND constraint_name LIKE '%project%';
-- Expected: At least 5 constraints

-- 4. Triggers active
SELECT COUNT(*) FROM information_schema.triggers 
WHERE trigger_schema IN ('core_erp', 'finance_erp', 'hr_erp', 'gis_data');
-- Expected: At least 5 triggers

-- 5. Functions created
SELECT COUNT(*) FROM information_schema.routines 
WHERE routine_schema IN ('core_erp', 'finance_erp', 'hr_erp', 'gis_data')
  AND routine_type = 'FUNCTION';
-- Expected: At least 8 functions

-- 6. Sample data exists
SELECT COUNT(*) FROM core_erp.projects;
-- Expected: At least 1 (PRJ-TRIPOLI-2026)

SELECT COUNT(*) FROM finance_erp.chart_of_accounts;
-- Expected: At least 9 accounts

-- 7. Integrity view works
SELECT * FROM core_erp.integrity_check;
```

---

## 🔄 Rollback Plan (If Migration Fails)

### Emergency Rollback

```bash
# Stop application
sudo systemctl stop digital_employees_api

# Restore from backup
pg_restore -U digital -h localhost -d digital_employees \
  --clean --if-exists -v backup_before_erp_core_*.dump

# Restart application
sudo systemctl start digital_employees_api

# Verify restoration
psql -U digital -h localhost -d digital_employees \
  -c "SELECT COUNT(*) FROM gis_data.spatial_features;"
```

### Partial Rollback (Remove ERP Core Only)

```sql
-- Drop ERP schemas (keeps existing GIS data)
DROP SCHEMA IF EXISTS hr_erp CASCADE;
DROP SCHEMA IF EXISTS finance_erp CASCADE;
DROP SCHEMA IF EXISTS core_erp CASCADE;

-- Remove project_id from GIS tables
ALTER TABLE gis_data.spatial_features DROP COLUMN IF EXISTS project_id;
ALTER TABLE gis_data.buildings_3d DROP COLUMN IF EXISTS project_id;
DROP TABLE IF EXISTS gis_data.gis_assets;
```

---

## 🎓 Training & Documentation

### For Developers

**Key Takeaways:**
1. **EVERY financial, HR, or GIS record MUST have a valid `project_id`**
2. **Foreign keys are enforced** - you cannot create orphan records
3. **Journal entries MUST be balanced** - debits must equal credits
4. **Projects cannot be deleted** if they have dependencies
5. **GIS features are validated** - must be within 50km of project location

**API Development Guidelines:**
```python
# ❌ WRONG: Will fail with FK violation
journal_entry = {
    "entry_number": "JE-001",
    # Missing project_id!
    "description": "Test entry"
}

# ✅ CORRECT: Always include project_id
journal_entry = {
    "project_id": 1,  # MANDATORY
    "entry_number": "JE-001",
    "description": "Test entry"
}

# ✅ CORRECT: Always check if project can be deleted
result = await db.execute("SELECT * FROM core_erp.can_delete_project($1)", project_id)
if not result['can_delete']:
    raise HTTPException(
        status_code=400,
        detail=f"Cannot delete: {result['blocking_entities']}"
    )
```

### For End Users

**What Changed:**
- ✅ All projects now have geographic locations (visible on map)
- ✅ Financial transactions are now linked to projects (better reporting)
- ✅ Employee costs automatically affect project budgets
- ✅ GIS assets are now part of ERP system (unified view)

**What's New:**
- 📊 Project financial dashboard (budget vs actual)
- 👥 Employee assignment tracking
- 📍 Geographic validation (prevents data entry errors)
- 🔒 Data integrity rules (no orphan records)

---

## 🔍 Troubleshooting

### Issue 1: Migration fails with "relation already exists"

**Cause:** Running migration twice  
**Solution:**
```sql
-- Check if schemas exist
\dn core_erp
-- If exists, either:
-- A) Rollback first: DROP SCHEMA core_erp CASCADE;
-- B) Skip migration (already done)
```

### Issue 2: Foreign key violation on `spatial_features`

**Cause:** Existing GIS data has invalid `project_id` values  
**Solution:**
```sql
-- Find invalid project_ids
SELECT DISTINCT project_id 
FROM gis_data.spatial_features 
WHERE project_id NOT IN (SELECT project_id FROM core_erp.projects);

-- Either:
-- A) Create missing projects
-- B) Update to valid project_id
-- C) Create "Legacy" project and assign all
```

### Issue 3: Tests fail with "account not found"

**Cause:** Chart of accounts not seeded  
**Solution:**
```sql
-- Check if accounts exist
SELECT COUNT(*) FROM finance_erp.chart_of_accounts;
-- Should be >= 9

-- If 0, manually insert:
\i migrations/001_erp_core_foundation.sql  -- Re-run to get sample data
```

### Issue 4: Performance slow after migration

**Cause:** Missing indexes or autovacuum needed  
**Solution:**
```sql
-- Analyze tables
ANALYZE core_erp.projects;
ANALYZE finance_erp.journal_entries;
ANALYZE hr_erp.employee_assignments;
ANALYZE gis_data.gis_assets;

-- Check index usage
SELECT 
    schemaname, tablename, indexname, idx_scan
FROM pg_stat_user_indexes
WHERE schemaname IN ('core_erp', 'finance_erp', 'hr_erp')
ORDER BY idx_scan;
```

---

## 📞 Next Steps After Migration

### Phase 1B: API Development

1. **Create Project API** (`POST /api/erp/projects`)
   - Validate location is in Libya
   - Auto-generate project code
   - Return project_id for use in other APIs

2. **Financial API** (`POST /api/erp/finance/journal-entries`)
   - Require project_id in request
   - Validate balanced entries
   - Check budget before posting

3. **HR API** (`POST /api/erp/hr/assignments`)
   - Assign employees to projects
   - Calculate project cost
   - Update project budget_spent

4. **GIS Upload API** (`POST /api/gis/upload`)
   - Require project_id parameter
   - Validate features are near project
   - Auto-create gis_assets records

### Phase 1C: Reporting

1. **Project Dashboard**
   - Budget vs Actual chart
   - Employee allocation pie chart
   - GIS assets map view

2. **Financial Reports**
   - Trial Balance
   - Project Spending Report
   - Budget vs Actual by Project

3. **HR Reports**
   - Employee Assignment Report
   - Project Cost Summary
   - Utilization Report

---

## 📋 Appendix: Architecture Decisions

### Why Project is Master Entity?

**Decision:** Every record must link to a project  
**Rationale:**
- Real-world alignment: Projects represent actual government initiatives
- Simplifies reporting (all costs rollup to projects)
- Geographic binding (projects have locations)
- Budget tracking (project = budget container)

### Why ON DELETE RESTRICT?

**Decision:** Cannot delete projects with dependencies  
**Rationale:**
- Prevents accidental data loss
- Forces explicit cleanup (archive, not delete)
- Audit trail preservation
- Regulatory compliance (financial records must be immutable)

### Why Balanced Entry Trigger?

**Decision:** Database-level validation (not just API)  
**Rationale:**
- Defense in depth (API bugs won't corrupt data)
- Direct SQL access still safe
- Migration scripts can't bypass rules
- Batch imports validated automatically

### Why 50km Geographic Validation?

**Decision:** GIS features must be within 50km of project  
**Rationale:**
- Prevents data entry errors (wrong city selected)
- Reasonable for city-scale projects
- Can be overridden via trigger disable if needed
- Catches GPS coordinate swaps (lat/lon reversed)

---

## ✅ Success Criteria

**Architecture Phase Complete When:**
- [x] Entity Relationship Diagram documented
- [x] All table DDL written with constraints
- [x] Triggers implemented for business rules
- [x] Validation functions created
- [x] Test suite written
- [x] Migration rollback plan prepared

**Migration Phase Complete When:**
- [ ] Test environment migration successful
- [ ] All tests pass
- [ ] Production backup created
- [ ] Production migration successful
- [ ] Application connects successfully
- [ ] No orphan records found

**Ready for Phase 2 When:**
- [ ] API endpoints created
- [ ] Frontend can create projects
- [ ] Financial transactions can be posted
- [ ] Employees can be assigned
- [ ] GIS uploads link to projects

---

**Document Version:** 1.0  
**Last Updated:** 2026-02-25  
**Contact:** Senior ERP Architect  
**Status:** 🟢 Ready for Implementation
