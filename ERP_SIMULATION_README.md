# 🔴 ERP SYSTEM STRESS TEST & REALITY SIMULATION

## 📋 Overview

This simulation generates **30 days of realistic ERP operations** in minutes to validate:
- Database constraints
- Foreign key integrity
- Trigger functionality
- Balance validation
- Geographic validation

**Goal:** Break the system before users do.

---

## 📦 Deliverables

1. **[test_erp_simulation.py](./test_erp_simulation.py)** - Main simulation engine (700+ lines)
2. **[run_erp_simulation.sh](./run_erp_simulation.sh)** - Bash wrapper with pre-flight checks
3. **[migrations/003_cleanup_simulation.sql](./migrations/003_cleanup_simulation.sql)** - Cleanup script

---

## 🎯 What Gets Simulated

### 1. Project Initialization
Creates 3 real-world projects:
- **Tripoli Schools Renovation** (Education) - 25 employees, 3.5M LYD budget
- **Benghazi Roads Infrastructure** (Infrastructure) - 30 employees, 5.2M LYD budget
- **Misrata Health Facilities** (Health) - 22 employees, 4.1M LYD budget

### 2. HR Operations
- Creates 77 employees (realistic Libyan names)
- Assigns to projects with roles (Project Manager, Engineer, etc.)
- Salary ranges: 1,500–5,000 LYD/month
- 100% allocation to projects

### 3. Financial Operations (30 Days)
- **Daily operational expenses** for each project (500–5,000 LYD/day)
- **Payroll processing** on Days 1, 15, 30
- **Balanced journal entries** (Debit = Credit)
- **Budget consumption** tracked in real-time

### 4. GIS Asset Creation
- 5–8 assets per project (schools, roads, clinics)
- Realistic Libyan coordinates (within project city)
- Auto-creation of ERP assets
- Geographic validation (within 50km of project)

### 5. Constraint Violation Tests
Attempts **8 invalid operations** that MUST fail:
1. ❌ Journal entry without `project_id`
2. ❌ Journal entry with invalid `project_id`
3. ❌ Employee assignment without `project_id`
4. ❌ GIS asset without `project_id`
5. ❌ Project location outside Libya (London coordinates)
6. ❌ Unbalanced journal entry (Debits ≠ Credits)
7. ❌ Delete project with dependencies
8. ❌ Employee allocation > 100%

---

## 🚀 Prerequisites

### 1. Database Setup

The ERP migration MUST be run first:

```bash
cd /home/alhadi/digital_employees

# Run migration
PGPASSWORD=your_password psql -h localhost -U your_user -d digital_employees \
  -f migrations/001_erp_core_foundation.sql
```

**Expected output:**
```
╔════════════════════════════════════════════════════════════════╗
║  ✅ ERP CORE FOUNDATION MIGRATION COMPLETE                    ║
╚════════════════════════════════════════════════════════════════╝
```

### 2. Python Dependencies

```bash
# Install asyncpg (PostgreSQL async driver)
pip3 install asyncpg
```

### 3. Database Credentials

**Update in `test_erp_simulation.py`:**

```python
DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "database": "digital_employees",
    "user": "digital",          # ← Update if different
    "password": "digital123"    # ← Update if different
}
```

---

## 🎬 How to Run

### Method 1: Automatic (Recommended)

```bash
cd /home/alhadi/digital_employees

# Make executable (first time only)
chmod +x run_erp_simulation.sh

# Run simulation
./run_erp_simulation.sh
```

**The script will:**
1. ✅ Check if ERP schema exists
2. ✅ Install Python dependencies if missing
3. ✅ Offer to clean previous simulation data
4. ✅ Run 30-day simulation (~60 seconds)
5. ✅ Generate comprehensive report

---

### Method 2: Manual

```bash
cd /home/alhadi/digital_employees

# Run Python simulation directly
python3 test_erp_simulation.py
```

---

## 📊 Expected Output

```
╔════════════════════════════════════════════════════════════════╗
║                                                                ║
║  🔴 ERP SYSTEM STRESS TEST & REALITY SIMULATION 🔴           ║
║                                                                ║
║  Goal: Break the system before users do                       ║
║  Duration: 30 simulated days in ~60 seconds                   ║
║                                                                ║
╚════════════════════════════════════════════════════════════════╝

━━━ Connecting to Database ━━━
✅ Connected to: digital_employees

━━━ Loading Chart of Accounts ━━━
  1110 - Cash
  5110 - Salaries
  ...
✅ Loaded 9 accounts

━━━ Creating Projects ━━━
[14:23:45] ✅ PASS PROJECT: Created: Tripoli Schools Renovation Program (ID=1)
[14:23:45] ✅ PASS PROJECT: Created: Benghazi Road Infrastructure Project (ID=2)
[14:23:45] ✅ PASS PROJECT: Created: Misrata Health Facilities Upgrade (ID=3)
✅ Created 3 projects

━━━ Creating Employees & Assignments ━━━
Project: Tripoli Schools Renovation Program
[14:23:46] ✅ PASS HR: EMP-0001 - Ahmed Al-Mansouri (Project Manager) → PRJ-TRIPOLI-SCHOOLS-2026
...
✅ Created 77 employees
✅ Created 77 assignments

━━━ Simulating 30 Days of Financial Operations ━━━
Day 5/30: 2026-01-05
[14:23:50] ✅ PASS FINANCE: Day 5: JE-PRJ-TRIPOLI-SCHOOLS-2026-20260105 = 2345.00 LYD
...
💰 Payroll Processing: 2026-01-15
[14:24:10] ✅ PASS FINANCE: PRJ-TRIPOLI-SCHOOLS-2026: 25 employees = 97500.00 LYD
...
✅ Created 93 journal entries

━━━ Creating GIS Assets ━━━
Project: Tripoli Schools Renovation Program
[14:24:15] ✅ PASS GIS: AST-PRJ-TRIPOLI-SCHOOLS-2026-001 - School #1 → PRJ-TRIPOLI-SCHOOLS-2026
...
✅ Created 19 GIS assets

━━━ Testing Constraint Violations (Failure Injection) ━━━
The following operations SHOULD fail...

  ✅ PASSED: Journal Entry without project_id - Correctly blocked
  ✅ PASSED: Journal Entry with invalid project_id - Correctly blocked
  ✅ PASSED: Employee assignment without project_id - Correctly blocked
  ✅ PASSED: GIS asset without project_id - Correctly blocked
  ✅ PASSED: Project location outside Libya (London) - Correctly blocked
  ✅ PASSED: Unbalanced journal entry - Correctly blocked
  ✅ PASSED: Delete project with dependencies - Correctly blocked
  ✅ PASSED: Employee allocation > 100% - Correctly blocked

Constraint Test Summary:
  Expected violations: 8
  Detected violations: 8
  ✅ ALL CONSTRAINTS WORKING CORRECTLY (100%)

════════════════════════════════════════════════════════════════
ERP SIMULATION REPORT
════════════════════════════════════════════════════════════════

1. SIMULATION STATISTICS
────────────────────────────────────────────────────────────────
  Projects created:           3
  Employees created:          77
  Assignments created:        77
  Journal entries created:    93
  GIS assets created:         19
  Total operations:           276
  Failed operations:          0
  Success rate:               100.0%

2. CONSTRAINT VALIDATION
────────────────────────────────────────────────────────────────
  Violations attempted:       8
  Violations blocked:         8
  Constraint effectiveness:   100.0%
  ✅ ALL CONSTRAINTS WORKING PERFECTLY

3. DATABASE INTEGRITY CHECK
────────────────────────────────────────────────────────────────
  ✅ journal_entries           | Records:    93 | NULL project_id:   0 | ✅ PASS
  ✅ employee_assignments      | Records:    77 | NULL project_id:   0 | ✅ PASS
  ✅ gis_assets                | Records:    19 | NULL project_id:   0 | ✅ PASS
  ⚠️  spatial_features         | Records:     0 | NULL project_id:   0 | ⚠️  WARN

4. PROJECT FINANCIAL SUMMARY
────────────────────────────────────────────────────────────────

  Tripoli Schools Renovation Program
    Budget Allocated:       3,500,000.00 LYD
    Budget Spent:             342,850.00 LYD
    Budget Remaining:       3,157,150.00 LYD
    Spend Percentage:              9.8%
    Transactions:                   31

  Benghazi Road Infrastructure Project
    Budget Allocated:       5,200,000.00 LYD
    Budget Spent:             458,920.00 LYD
    Budget Remaining:       4,741,080.00 LYD
    Spend Percentage:              8.8%
    Transactions:                   31

  Misrata Health Facilities Upgrade
    Budget Allocated:       4,100,000.00 LYD
    Budget Spent:             389,450.00 LYD
    Budget Remaining:       3,710,550.00 LYD
    Spend Percentage:              9.5%
    Transactions:                   31

5. PROJECT DELETION TEST
────────────────────────────────────────────────────────────────
  ❌ PRJ-TRIPOLI-SCHOOLS-2026        CANNOT be deleted
     Reason: Project has dependencies and cannot be deleted
     Blocking: {"gis_assets": 6, "journal_entries": 31, "active_employees": 25}
  
  ❌ PRJ-BENGHAZI-ROADS-2026         CANNOT be deleted
     Reason: Project has dependencies and cannot be deleted
     Blocking: {"gis_assets": 7, "journal_entries": 31, "active_employees": 30}
  
  ❌ PRJ-MISRATA-HEALTH-2026         CANNOT be deleted
     Reason: Project has dependencies and cannot be deleted
     Blocking: {"gis_assets": 6, "journal_entries": 31, "active_employees": 22}

6. ORPHAN RECORDS CHECK
────────────────────────────────────────────────────────────────
  ✅ NO ORPHAN RECORDS FOUND - Perfect integrity!

7. FAILED OPERATIONS (Non-Constraint)
────────────────────────────────────────────────────────────────
  ✅ NO UNEXPECTED FAILURES

════════════════════════════════════════════════════════════════
FINAL VERDICT
════════════════════════════════════════════════════════════════

  ✅✅✅ ERP SYSTEM INTEGRITY: EXCELLENT ✅✅✅

  All constraints working perfectly.
  No orphan records detected.
  All operations completed successfully.
  System is PRODUCTION-READY for pilot phase.

════════════════════════════════════════════════════════════════
```

---

## 🧹 Cleanup After Testing

### Method 1: SQL Script (Recommended)

```bash
cd /home/alhadi/digital_employees

PGPASSWORD=your_password psql -h localhost -U your_user -d digital_employees \
  -f migrations/003_cleanup_simulation.sql
```

### Method 2: Re-run simulation (auto-cleans)

```bash
./run_erp_simulation.sh
# Script will detect previous data and offer to clean it
```

---

## 🔍 What to Look For

### ✅ GREEN FLAGS (System Working)
- All constraint tests show `✅ PASSED`
- Constraint effectiveness = 100%
- No orphan records found
- All journal entries balanced
- No unexpected failures
- All projects have blocking entities (cannot be deleted)

### 🟡 YELLOW FLAGS (Needs Investigation)
- Constraint effectiveness < 100%
- Unexpected errors in logs
- Performance issues (simulation takes > 2 minutes)

### 🔴 RED FLAGS (System Broken)
- Any constraint test shows `❌ FAILED`
- Orphan records detected
- Projects can be deleted despite dependencies
- Unbalanced journal entries allowed
- Geographic validation not working

---

## 📝 Simulation Scenarios

### Scenario 1: Normal Operations ✅
- Create projects → Assign employees → Record expenses → Create GIS assets
- **Expected:** All operations succeed

### Scenario 2: Constraint Violations ❌
- Try to create financial records without projects
- Try to assign employees without projects
- Try to put project outside Libya
- **Expected:** All operations FAIL with meaningful errors

### Scenario 3: Project Deletion 🔒
- Try to delete projects with data
- **Expected:** Deletion blocked, dependencies listed

### Scenario 4: Financial Integrity 💰
- Create unbalanced journal entries
- **Expected:** Transaction rolls back with balance error

### Scenario 5: Time Progression ⏰
- Simulate 30 days of operations
- **Expected:** Budget consumption tracked, payroll processed correctly

---

## 🛠️ Troubleshooting

### Issue 1: "Schema not found"

**Solution:**
```bash
# Run migration first
PGPASSWORD=your_password psql -h localhost -U your_user -d digital_employees \
  -f migrations/001_erp_core_foundation.sql
```

### Issue 2: "Connection refused"

**Cause:** PostgreSQL not running or wrong credentials

**Solution:**
```bash
# Check if PostgreSQL is running
sudo systemctl status postgresql

# Update DB_CONFIG in test_erp_simulation.py with correct credentials
```

### Issue 3: "asyncpg not found"

**Solution:**
```bash
pip3 install asyncpg
```

### Issue 4: Constraint tests fail

**Cause:** Database constraints not working properly

**Action:**
1. Stop simulation immediately
2. Check error messages
3. Run manual constraint tests:
   ```sql
   -- Try to create entry without project
   INSERT INTO finance_erp.journal_entries (entry_number, entry_date, posting_date, entry_type, description, status, created_by)
   VALUES ('TEST', CURRENT_DATE, CURRENT_DATE, 'journal', 'Test', 'draft', 'test');
   
   -- Expected: ERROR: null value in column "project_id"
   ```

### Issue 5: Performance very slow

**Causes:**
- Database not indexed properly
- Network latency (if remote DB)
- Low resources

**Solutions:**
```sql
-- Check indexes exist
SELECT tablename, indexname FROM pg_indexes 
WHERE schemaname IN ('core_erp', 'finance_erp', 'hr_erp')
ORDER BY tablename;

-- Analyze tables
ANALYZE core_erp.projects;
ANALYZE finance_erp.journal_entries;
ANALYZE hr_erp.employee_assignments;
```

---

## 📊 Customization

### Change Simulation Duration

Edit `test_erp_simulation.py`:
```python
SIMULATION_DAYS = 30  # Change to 7, 14, 60, etc.
```

### Change Project Count

Edit `PROJECT_TEMPLATES` list:
```python
PROJECT_TEMPLATES = [
    # Add more project dictionaries here
]
```

### Change Employee Count

Edit project templates:
```python
{
    "code": "PRJ-...",
    "employee_count": 50,  # Change per project
}
```

### Add Custom Constraints

Add to `test_constraints()` method:
```python
await self.test_constraint(
    "Your test name",
    """
    SQL that should fail
    """,
    expected_error="error substring"
)
```

---

## 📈 Performance Metrics

**Expected Runtime:**
- Projects creation: ~1 second
- Employees creation: ~3-5 seconds
- 30-day finances: ~20-30 seconds
- GIS assets: ~2-3 seconds
- Constraint tests: ~5-10 seconds
- Report generation: ~3-5 seconds
- **Total: 40-60 seconds**

**Database Load:**
- ~270 INSERT operations
- ~8 failed operations (expected)
- ~10 SELECT operations (reports)

**Data Volume:**
- 3 projects
- 77 employees + 77 assignments
- 93 journal entries + 186 entry lines
- 19 GIS assets
- **Total: ~450 records**

---

## 🎯 Success Criteria

### System Passes If:
- ✅ All 8 constraint tests pass (100%)
- ✅ No orphan records
- ✅ All journal entries balanced
- ✅ All projects cannot be deleted
- ✅ Budget consumption tracked correctly
- ✅ No unexpected errors

### System Fails If:
- ❌ Any constraint test fails
- ❌ Orphan records found
- ❌ Unbalanced entries allowed
- ❌ Projects can be deleted despite dependencies
- ❌ Geographic validation not working

---

## 📞 Next Steps After Simulation

### If Tests Pass ✅
1. Review financial summary for each project
2. Check spend percentages
3. Verify employee costs calculated correctly
4. Inspect GIS asset creation
5. **Proceed to UI development**

### If Tests Fail ❌
1. Read error messages carefully
2. Check which constraint failed
3. Review trigger/function definitions
4. Run manual SQL tests
5. **Fix schema before continuing**

---

## 📚 Related Documentation

- **Architecture Design:** [ERP_CORE_ARCHITECTURE.md](./ERP_CORE_ARCHITECTURE.md)
- **Implementation Guide:** [ERP_IMPLEMENTATION_GUIDE.md](./ERP_IMPLEMENTATION_GUIDE.md)
- **Executive Summary:** [ERP_EXECUTIVE_SUMMARY.md](./ERP_EXECUTIVE_SUMMARY.md)
- **Migration Script:** [migrations/001_erp_core_foundation.sql](./migrations/001_erp_core_foundation.sql)
- **Test Suite:** [migrations/002_test_erp_integrity.sql](./migrations/002_test_erp_integrity.sql)

---

## 🔐 Security Notes

**⚠️ This is a SIMULATION on TEST DATA**

- All data is fake (generated names, amounts, dates)
- Created_by = 'simulation' tag for easy cleanup
- Does NOT affect production data
- Can be deleted at any time with cleanup script

**Do NOT run on production database without:**
1. Full backup
2. Stakeholder approval
3. Maintenance window
4. Rollback plan

---

## 📄 License & Credits

**Created:** 2026-02-25  
**Author:** Senior ERP QA Architect  
**Purpose:** Pre-production system validation  
**Status:** Ready for testing

**Based on:**
- ERP Core Architecture (Phase 1)
- PostgreSQL 14+ with PostGIS 3+
- Single Source of Truth principle
- Database-level integrity enforcement

---

**🚀 Ready to run? Execute: `./run_erp_simulation.sh`**
