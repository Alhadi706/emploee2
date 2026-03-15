# 🏗️ ERP CORE ARCHITECTURE DESIGN
## Digital Employees System - Phase 1 MVP

**Date:** 2026-02-25  
**Architect:** Senior ERP Systems Designer  
**Scope:** Project-Centric Relational Foundation  
**Database:** PostgreSQL 14+ with PostGIS 3+

---

## 📐 PART 1: ARCHITECTURAL PRINCIPLES

### 1.1 Core Axioms (Non-Negotiable)

```
AXIOM 1: Project is the Single Source of Truth
  ├─ Every financial transaction belongs to exactly ONE project
  ├─ Every employee assignment belongs to exactly ONE project  
  ├─ Every GIS asset belongs to exactly ONE project
  └─ No orphan records permitted at database level

AXIOM 2: Database-Level Integrity Enforcement
  ├─ Foreign Keys with CASCADE/RESTRICT rules
  ├─ CHECK constraints for business rules
  ├─ NOT NULL for mandatory relationships
  └─ Unique constraints for business identifiers

AXIOM 3: Geographic-Administrative Consistency
  ├─ GIS coordinates MUST match project location
  ├─ Auto-creation of ERP entities from GIS uploads
  └─ Prevent country/city mismatches
```

### 1.2 Current State Analysis

**Problems Identified:**
```
❌ SQLite file storage (gis_datasets.db) - isolated from ERP
❌ No project_id in spatial_features table
❌ No financial schema at all
❌ No HR-Project binding
❌ No Chart of Accounts
❌ GIS operates independently from ERP
```

**What Exists:**
```
✅ PostgreSQL database (digital_employees)
✅ PostGIS extension enabled
✅ gis_data schema with 3D cadastre support
✅ Basic spatial tables (but unlinked to projects)
```

---

## 📊 PART 2: ENTITY RELATIONSHIP DESIGN

### 2.1 Core Master Tables

```mermaid
erDiagram
    PROJECT ||--o{ FINANCIAL_TRANSACTION : "has many"
    PROJECT ||--o{ EMPLOYEE_ASSIGNMENT : "has many"
    PROJECT ||--o{ GIS_ASSET : "has many"
    PROJECT ||--o{ WORK_ORDER : "has many"
    
    CHART_OF_ACCOUNTS ||--o{ FINANCIAL_TRANSACTION : "categorizes"
    EMPLOYEE ||--o{ EMPLOYEE_ASSIGNMENT : "assigned to"
    
    PROJECT {
        bigserial project_id PK
        varchar project_code UK "PRJ-001"
        varchar project_name "Tripoli Infrastructure"
        varchar project_type "infrastructure|health|education"
        geometry location "SRID 4326"
        varchar country "Libya"
        varchar city "Tripoli"
        varchar status "active|completed|suspended"
        decimal budget_allocated
        decimal budget_spent
        date start_date
        date end_date
    }
```

### 2.2 Relational Hierarchy

```
┌─────────────────────────────────────────────────────────┐
│                     PROJECT (Master)                     │
│  - project_id (PK)                                      │
│  - location (GEOMETRY)                                  │
│  - country, city (TEXT - must match location)          │
└────────────┬────────────┬──────────────┬────────────────┘
             │            │              │
    ┌────────▼────┐  ┌────▼─────┐  ┌────▼─────────┐
    │  FINANCE    │  │    HR    │  │     GIS      │
    │             │  │          │  │              │
    │ - Chart of  │  │ - Employees│ │ - Assets    │
    │   Accounts  │  │ - Salaries │ │ - Features  │
    │ - Ledger    │  │ - Costs   │  │ - Layers    │
    └─────────────┘  └───────────┘  └──────────────┘
         ↓                ↓               ↓
    (All have project_id FK NOT NULL ON DELETE RESTRICT)
```

---

## 📁 PART 3: SCHEMA DESIGN (PostgreSQL)

### 3.1 Foundation Schema Structure

```sql
-- Schema Organization
digital_employees (database)
├── core_erp (schema)         -- Master entities
│   ├── projects
│   ├── organizational_units
│   └── fiscal_periods
│
├── finance_erp (schema)      -- Financial module
│   ├── chart_of_accounts
│   ├── journal_entries
│   ├── ledger
│   └── budget_lines
│
├── hr_erp (schema)           -- Human Resources
│   ├── employees
│   ├── employee_assignments
│   ├── payroll
│   └── attendance
│
└── gis_data (schema)         -- Spatial assets (exists)
    ├── gis_assets           -- NEW: ERP-linked
    ├── spatial_features     -- Modified: add project_id
    ├── buildings_3d
    └── property_units
```

---

## 🔧 PART 4: DETAILED TABLE DEFINITIONS

### 4.1 CORE: Projects Table (Master Entity)

```sql
-- ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
-- MASTER TABLE: Projects
-- ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CREATE SCHEMA IF NOT EXISTS core_erp;

CREATE TABLE core_erp.projects (
    -- Primary Key
    project_id BIGSERIAL PRIMARY KEY,
    
    -- Business Identifier (Human-readable, unique)
    project_code VARCHAR(50) NOT NULL UNIQUE,  -- PRJ-001, PRJ-TRIPOLI-2026
    
    -- Core Information
    project_name VARCHAR(255) NOT NULL,
    project_name_ar VARCHAR(255),              -- Arabic name
    project_type VARCHAR(100) NOT NULL,        -- infrastructure, health, education
    
    -- Geographic Binding (CRITICAL for GIS-ERP consistency)
    location GEOMETRY(Point, 4326) NOT NULL,   -- Project center point
    country VARCHAR(100) NOT NULL DEFAULT 'Libya',
    region VARCHAR(100),                       -- Tripolitania, Cyrenaica, Fezzan
    city VARCHAR(100) NOT NULL,                -- Tripoli, Benghazi, Misrata
    
    -- Administrative
    parent_project_id BIGINT REFERENCES core_erp.projects(project_id),
    organizational_unit_id BIGINT,             -- Which department owns it
    
    -- Financial
    budget_allocated DECIMAL(18,2) NOT NULL DEFAULT 0,
    budget_spent DECIMAL(18,2) NOT NULL DEFAULT 0,
    currency_code VARCHAR(3) DEFAULT 'LYD',
    
    -- Timeline
    start_date DATE NOT NULL,
    end_date DATE,
    estimated_completion_date DATE,
    actual_completion_date DATE,
    
    -- Status Management
    status VARCHAR(50) NOT NULL DEFAULT 'active',
        -- Values: planning, active, suspended, completed, cancelled
    
    -- Audit Trail
    created_by VARCHAR(100),
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    
    -- Data Integrity Constraints
    CONSTRAINT chk_budget_positive CHECK (budget_allocated >= 0),
    CONSTRAINT chk_spent_not_exceed_allocated CHECK (budget_spent <= budget_allocated),
    CONSTRAINT chk_dates_logical CHECK (
        end_date IS NULL OR end_date >= start_date
    ),
    CONSTRAINT chk_status_valid CHECK (
        status IN ('planning', 'active', 'suspended', 'completed', 'cancelled')
    ),
    CONSTRAINT chk_project_type_valid CHECK (
        project_type IN (
            'infrastructure', 'health', 'education', 
            'water', 'energy', 'housing', 'transport', 'other'
        )
    )
);

-- Indexes for Performance
CREATE INDEX idx_projects_status ON core_erp.projects(status) WHERE status = 'active';
CREATE INDEX idx_projects_city ON core_erp.projects(city);
CREATE INDEX idx_projects_type ON core_erp.projects(project_type);
CREATE INDEX idx_projects_location ON core_erp.projects USING GIST(location);
CREATE INDEX idx_projects_parent ON core_erp.projects(parent_project_id);

-- Trigger: Auto-update timestamp
CREATE OR REPLACE FUNCTION core_erp.update_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_projects_updated
    BEFORE UPDATE ON core_erp.projects
    FOR EACH ROW
    EXECUTE FUNCTION core_erp.update_timestamp();

-- Trigger: Validate Geographic Consistency
CREATE OR REPLACE FUNCTION core_erp.validate_project_location()
RETURNS TRIGGER AS $$
BEGIN
    -- Ensure location is in Libya (rough bounding box)
    IF NOT ST_Within(
        NEW.location, 
        ST_MakeEnvelope(9.0, 19.0, 26.0, 34.0, 4326)  -- Libya bounds
    ) THEN
        RAISE EXCEPTION 'Project location must be within Libya';
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_projects_location_validation
    BEFORE INSERT OR UPDATE ON core_erp.projects
    FOR EACH ROW
    EXECUTE FUNCTION core_erp.validate_project_location();
```

### 4.2 FINANCE: Chart of Accounts

```sql
-- ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
-- FINANCE MODULE: Chart of Accounts
-- ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CREATE SCHEMA IF NOT EXISTS finance_erp;

CREATE TABLE finance_erp.chart_of_accounts (
    account_id BIGSERIAL PRIMARY KEY,
    
    -- Account Identification
    account_code VARCHAR(50) NOT NULL UNIQUE,  -- 1000, 1100, 2000, etc.
    account_name VARCHAR(255) NOT NULL,
    account_name_ar VARCHAR(255),
    
    -- Hierarchy
    parent_account_id BIGINT REFERENCES finance_erp.chart_of_accounts(account_id),
    account_level INTEGER NOT NULL DEFAULT 1,  -- 1=root, 2=sub, 3=detail
    
    -- Classification
    account_type VARCHAR(50) NOT NULL,
        -- asset, liability, equity, revenue, expense
    account_category VARCHAR(100),
        -- current_asset, fixed_asset, operating_expense, etc.
    
    -- Behavior
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_control_account BOOLEAN NOT NULL DEFAULT FALSE,  -- Has children, no direct posting
    
    -- Balance tracking
    current_balance DECIMAL(18,2) NOT NULL DEFAULT 0,
    currency_code VARCHAR(3) DEFAULT 'LYD',
    
    -- Audit
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    
    CONSTRAINT chk_account_type_valid CHECK (
        account_type IN ('asset', 'liability', 'equity', 'revenue', 'expense')
    )
);

CREATE INDEX idx_coa_type ON finance_erp.chart_of_accounts(account_type);
CREATE INDEX idx_coa_parent ON finance_erp.chart_of_accounts(parent_account_id);
CREATE INDEX idx_coa_active ON finance_erp.chart_of_accounts(is_active) WHERE is_active = TRUE;
```

### 4.3 FINANCE: Journal Entries (Project-Bound)

```sql
-- ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
-- CRITICAL: Every financial transaction MUST have project_id
-- ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CREATE TABLE finance_erp.journal_entries (
    entry_id BIGSERIAL PRIMARY KEY,
    
    -- MANDATORY Project Link (Single Source of Truth)
    project_id BIGINT NOT NULL REFERENCES core_erp.projects(project_id) 
        ON DELETE RESTRICT,  -- Cannot delete project with transactions
    
    -- Entry Identification
    entry_number VARCHAR(50) NOT NULL UNIQUE,  -- JE-2026-001
    entry_date DATE NOT NULL,
    posting_date DATE NOT NULL,
    
    -- Classification
    entry_type VARCHAR(50) NOT NULL,  -- payment, receipt, journal, adjustment
    reference_number VARCHAR(100),     -- Invoice #, PO #, etc.
    
    -- Description
    description TEXT NOT NULL,
    description_ar TEXT,
    
    -- Status
    status VARCHAR(50) NOT NULL DEFAULT 'draft',
        -- draft, posted, approved, voided
    
    -- Metadata
    fiscal_period VARCHAR(20),  -- 2026-Q1, 2026-01
    created_by VARCHAR(100) NOT NULL,
    approved_by VARCHAR(100),
    approved_at TIMESTAMP,
    
    -- Audit
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    
    CONSTRAINT chk_je_status_valid CHECK (
        status IN ('draft', 'posted', 'approved', 'voided')
    ),
    CONSTRAINT chk_je_type_valid CHECK (
        entry_type IN ('payment', 'receipt', 'journal', 'adjustment', 'payroll')
    )
);

-- Indexes
CREATE INDEX idx_je_project ON finance_erp.journal_entries(project_id);
CREATE INDEX idx_je_date ON finance_erp.journal_entries(entry_date);
CREATE INDEX idx_je_status ON finance_erp.journal_entries(status);
CREATE INDEX idx_je_fiscal ON finance_erp.journal_entries(fiscal_period);
```

### 4.4 FINANCE: Journal Entry Lines

```sql
CREATE TABLE finance_erp.journal_entry_lines (
    line_id BIGSERIAL PRIMARY KEY,
    
    -- Parent Entry
    entry_id BIGINT NOT NULL REFERENCES finance_erp.journal_entries(entry_id)
        ON DELETE CASCADE,
    
    -- Account Link
    account_id BIGINT NOT NULL REFERENCES finance_erp.chart_of_accounts(account_id)
        ON DELETE RESTRICT,
    
    -- Amounts (Double-Entry Bookkeeping)
    debit_amount DECIMAL(18,2) NOT NULL DEFAULT 0,
    credit_amount DECIMAL(18,2) NOT NULL DEFAULT 0,
    
    -- Line Details
    line_description TEXT,
    cost_center VARCHAR(100),
    
    -- Audit
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    
    CONSTRAINT chk_jel_amounts_positive CHECK (
        debit_amount >= 0 AND credit_amount >= 0
    ),
    CONSTRAINT chk_jel_one_side_only CHECK (
        (debit_amount > 0 AND credit_amount = 0) OR
        (credit_amount > 0 AND debit_amount = 0)
    )
);

CREATE INDEX idx_jel_entry ON finance_erp.journal_entry_lines(entry_id);
CREATE INDEX idx_jel_account ON finance_erp.journal_entry_lines(account_id);

-- Trigger: Ensure balanced entries
CREATE OR REPLACE FUNCTION finance_erp.validate_balanced_entry()
RETURNS TRIGGER AS $$
DECLARE
    total_debits DECIMAL(18,2);
    total_credits DECIMAL(18,2);
BEGIN
    -- Calculate totals for the entry
    SELECT 
        COALESCE(SUM(debit_amount), 0),
        COALESCE(SUM(credit_amount), 0)
    INTO total_debits, total_credits
    FROM finance_erp.journal_entry_lines
    WHERE entry_id = COALESCE(NEW.entry_id, OLD.entry_id);
    
    -- Check if balanced
    IF ABS(total_debits - total_credits) > 0.01 THEN  -- Allow 1 fils rounding
        RAISE EXCEPTION 'Journal entry must be balanced: Debits=% Credits=%', 
            total_debits, total_credits;
    END IF;
    
    RETURN COALESCE(NEW, OLD);
END;
$$ LANGUAGE plpgsql;

CREATE CONSTRAINT TRIGGER trg_jel_balanced
    AFTER INSERT OR UPDATE OR DELETE ON finance_erp.journal_entry_lines
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW
    EXECUTE FUNCTION finance_erp.validate_balanced_entry();
```

---

## 🔗 PART 5: GIS-ERP ENFORCEMENT

### 5.1 Modified GIS Tables (Add Project Link)

```sql
-- ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
-- CRITICAL MODIFICATION: Link GIS to Projects
-- ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

-- 1. Add project_id to spatial_features (if not exists)
ALTER TABLE gis_data.spatial_features 
ADD COLUMN IF NOT EXISTS project_id BIGINT NOT NULL REFERENCES core_erp.projects(project_id)
    ON DELETE RESTRICT;

CREATE INDEX IF NOT EXISTS idx_spatial_features_project 
ON gis_data.spatial_features(project_id);

-- 2. Add project_id to buildings_3d
ALTER TABLE gis_data.buildings_3d
ADD COLUMN IF NOT EXISTS project_id BIGINT NOT NULL REFERENCES core_erp.projects(project_id)
    ON DELETE RESTRICT;

CREATE INDEX IF NOT EXISTS idx_buildings_3d_project 
ON gis_data.buildings_3d(project_id);

-- 3. Validate Geographic Consistency
CREATE OR REPLACE FUNCTION gis_data.validate_feature_in_project_area()
RETURNS TRIGGER AS $$
DECLARE
    project_location GEOMETRY;
    project_city VARCHAR;
    max_distance_km DECIMAL := 50;  -- Features must be within 50km of project
BEGIN
    -- Get project location
    SELECT location, city 
    INTO project_location, project_city
    FROM core_erp.projects
    WHERE project_id = NEW.project_id;
    
    IF project_location IS NULL THEN
        RAISE EXCEPTION 'Project not found: %', NEW.project_id;
    END IF;
    
    -- Check if feature is within reasonable distance from project
    IF ST_Distance(
        ST_Transform(NEW.geometry, 3857),  -- Web Mercator for meters
        ST_Transform(project_location, 3857)
    ) > (max_distance_km * 1000) THEN
        RAISE EXCEPTION 'Feature is too far from project location (>%km)', max_distance_km;
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_spatial_features_project_validation
    BEFORE INSERT OR UPDATE ON gis_data.spatial_features
    FOR EACH ROW
    EXECUTE FUNCTION gis_data.validate_feature_in_project_area();
```

### 5.2 GIS Asset Registry (NEW Table)

```sql
-- ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
-- NEW: GIS Assets as ERP Entities
-- Auto-created when KMZ/KML/Shapefile is uploaded
-- ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CREATE TABLE gis_data.gis_assets (
    asset_id BIGSERIAL PRIMARY KEY,
    
    -- MANDATORY Project Link
    project_id BIGINT NOT NULL REFERENCES core_erp.projects(project_id)
        ON DELETE RESTRICT,
    
    -- Asset Identification
    asset_code VARCHAR(100) NOT NULL,  -- Auto-generated: AST-PRJ001-001
    asset_name VARCHAR(255) NOT NULL,
    asset_type VARCHAR(100) NOT NULL,  -- building, road, pipeline, tower, etc.
    
    -- Geographic Reference
    spatial_feature_id BIGINT REFERENCES gis_data.spatial_features(feature_id)
        ON DELETE SET NULL,
    building_id BIGINT REFERENCES gis_data.buildings_3d(building_id)
        ON DELETE SET NULL,
    
    -- Financial Link (for depreciation, valuation)
    acquisition_cost DECIMAL(18,2),
    current_value DECIMAL(18,2),
    acquisition_date DATE,
    
    -- Operational
    status VARCHAR(50) NOT NULL DEFAULT 'active',
        -- active, maintenance, disabled, disposed
    condition_rating VARCHAR(20),  -- excellent, good, fair, poor
    
    -- Metadata
    properties JSONB,
    photos_urls TEXT[],
    
    -- Audit
    created_from_upload BOOLEAN DEFAULT TRUE,
    upload_file_id BIGINT,  -- Reference to uploaded KMZ/KML file
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    
    CONSTRAINT uq_gis_assets_code UNIQUE(project_id, asset_code),
    CONSTRAINT chk_asset_type_valid CHECK (
        asset_type IN (
            'building', 'road', 'pipeline', 'tower', 'bridge', 
            'water_tank', 'transformer', 'pump_station', 'other'
        )
    )
);

CREATE INDEX idx_gis_assets_project ON gis_data.gis_assets(project_id);
CREATE INDEX idx_gis_assets_type ON gis_data.gis_assets(asset_type);
CREATE INDEX idx_gis_assets_status ON gis_data.gis_assets(status) WHERE status = 'active';
```

---

## 👥 PART 6: HR-PROJECT INTEGRATION

### 6.1 Employees Table

```sql
-- ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
-- HR MODULE: Employees
-- ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CREATE SCHEMA IF NOT EXISTS hr_erp;

CREATE TABLE hr_erp.employees (
    employee_id BIGSERIAL PRIMARY KEY,
    
    -- Identification
    employee_code VARCHAR(50) NOT NULL UNIQUE,  -- EMP-001
    national_id VARCHAR(50) UNIQUE,
    passport_number VARCHAR(50),
    
    -- Personal Information
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    first_name_ar VARCHAR(100),
    last_name_ar VARCHAR(100),
    date_of_birth DATE,
    nationality VARCHAR(100) DEFAULT 'Libya',
    
    -- Contact
    email VARCHAR(255) UNIQUE,
    phone VARCHAR(50),
    mobile VARCHAR(50),
    emergency_contact_name VARCHAR(255),
    emergency_contact_phone VARCHAR(50),
    
    -- Employment
    hire_date DATE NOT NULL,
    termination_date DATE,
    employment_status VARCHAR(50) NOT NULL DEFAULT 'active',
        -- active, on_leave, suspended, terminated
    job_title VARCHAR(255),
    department VARCHAR(100),
    
    -- Financial
    base_salary DECIMAL(18,2),
    currency_code VARCHAR(3) DEFAULT 'LYD',
    
    -- Audit
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    
    CONSTRAINT chk_emp_status_valid CHECK (
        employment_status IN ('active', 'on_leave', 'suspended', 'terminated')
    )
);

CREATE INDEX idx_employees_status ON hr_erp.employees(employment_status) 
    WHERE employment_status = 'active';
CREATE INDEX idx_employees_code ON hr_erp.employees(employee_code);
```

### 6.2 Employee Assignments (Project-Bound)

```sql
-- ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
-- CRITICAL: Employees MUST be assigned to Projects
-- ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CREATE TABLE hr_erp.employee_assignments (
    assignment_id BIGSERIAL PRIMARY KEY,
    
    -- MANDATORY Links
    employee_id BIGINT NOT NULL REFERENCES hr_erp.employees(employee_id)
        ON DELETE CASCADE,
    project_id BIGINT NOT NULL REFERENCES core_erp.projects(project_id)
        ON DELETE RESTRICT,
    
    -- Assignment Details
    start_date DATE NOT NULL,
    end_date DATE,
    allocation_percentage DECIMAL(5,2) NOT NULL DEFAULT 100.00,  -- 100% = full-time
    
    -- Role in Project
    role VARCHAR(100),  -- Project Manager, Engineer, Technician, etc.
    responsibilities TEXT,
    
    -- Financial Impact
    monthly_cost DECIMAL(18,2),  -- Cost to project (salary + overhead)
    cost_center VARCHAR(100),
    
    -- Status
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    
    -- Audit
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    
    CONSTRAINT chk_allocation_valid CHECK (
        allocation_percentage > 0 AND allocation_percentage <= 100
    ),
    CONSTRAINT chk_assignment_dates CHECK (
        end_date IS NULL OR end_date >= start_date
    ),
    -- An employee cannot have overlapping assignments to same project
    CONSTRAINT uq_employee_project_active UNIQUE (employee_id, project_id, is_active)
);

CREATE INDEX idx_assignments_employee ON hr_erp.employee_assignments(employee_id);
CREATE INDEX idx_assignments_project ON hr_erp.employee_assignments(project_id);
CREATE INDEX idx_assignments_active ON hr_erp.employee_assignments(is_active) WHERE is_active = TRUE;

-- Trigger: Auto-calculate project cost from assignment
CREATE OR REPLACE FUNCTION hr_erp.calculate_assignment_cost()
RETURNS TRIGGER AS $$
DECLARE
    emp_salary DECIMAL(18,2);
    overhead_factor DECIMAL(5,4) := 1.30;  -- 30% overhead (benefits, taxes)
BEGIN
    -- Get employee base salary
    SELECT base_salary INTO emp_salary
    FROM hr_erp.employees
    WHERE employee_id = NEW.employee_id;
    
    -- Calculate monthly cost to project
    NEW.monthly_cost := (emp_salary * overhead_factor * NEW.allocation_percentage / 100);
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_assignment_cost
    BEFORE INSERT OR UPDATE ON hr_erp.employee_assignments
    FOR EACH ROW
    EXECUTE FUNCTION hr_erp.calculate_assignment_cost();
```

---

## ⚙️ PART 7: DATA INTEGRITY RULES

### 7.1 Referential Integrity Enforcement

```sql
-- ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
-- INTEGRITY RULES: Database-Level Enforcement
-- ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

-- Rule 1: Cannot delete project with active financial transactions
-- Already enforced by: ON DELETE RESTRICT on project_id FK

-- Rule 2: Cannot delete project with assigned employees
-- Already enforced by: ON DELETE RESTRICT on project_id FK

-- Rule 3: Cannot delete project with GIS assets
-- Already enforced by: ON DELETE RESTRICT on project_id FK

-- Rule 4: Cannot post unbalanced journal entries
-- Already enforced by: trg_jel_balanced trigger

-- Rule 5: GIS features must be near their project
-- Already enforced by: trg_spatial_features_project_validation

-- Rule 6: Project budget cannot be exceeded (warning, not blocking)
CREATE OR REPLACE FUNCTION finance_erp.check_budget_overspending()
RETURNS TRIGGER AS $$
DECLARE
    total_spent DECIMAL(18,2);
    project_budget DECIMAL(18,2);
BEGIN
    -- Calculate total spent on project
    SELECT COALESCE(SUM(jel.debit_amount), 0)
    INTO total_spent
    FROM finance_erp.journal_entries je
    JOIN finance_erp.journal_entry_lines jel ON je.entry_id = jel.entry_id
    JOIN finance_erp.chart_of_accounts coa ON jel.account_id = coa.account_id
    WHERE je.project_id = NEW.project_id
      AND coa.account_type = 'expense'
      AND je.status = 'posted';
    
    -- Get project budget
    SELECT budget_allocated INTO project_budget
    FROM core_erp.projects
    WHERE project_id = NEW.project_id;
    
    -- Warning if over budget (not blocking, just logging)
    IF total_spent > project_budget THEN
        RAISE WARNING 'Project % is over budget: Spent=% Budget=%', 
            NEW.project_id, total_spent, project_budget;
    END IF;
    
    -- Update project spent amount
    UPDATE core_erp.projects 
    SET budget_spent = total_spent
    WHERE project_id = NEW.project_id;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_je_budget_check
    AFTER INSERT OR UPDATE ON finance_erp.journal_entries
    FOR EACH ROW
    EXECUTE FUNCTION finance_erp.check_budget_overspending();
```

### 7.2 Business Rule Validation Functions

```sql
-- ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
-- VALIDATION FUNCTIONS: For API Layer
-- ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

-- Check if project can be deleted
CREATE OR REPLACE FUNCTION core_erp.can_delete_project(p_project_id BIGINT)
RETURNS TABLE (
    can_delete BOOLEAN,
    reason TEXT,
    blocking_entities TEXT[]
) AS $$
DECLARE
    je_count INTEGER;
    emp_count INTEGER;
    asset_count INTEGER;
    blocks TEXT[] := ARRAY[]::TEXT[];
BEGIN
    -- Check financial transactions
    SELECT COUNT(*) INTO je_count
    FROM finance_erp.journal_entries
    WHERE project_id = p_project_id;
    
    IF je_count > 0 THEN
        blocks := array_append(blocks, format('%s journal entries', je_count));
    END IF;
    
    -- Check employee assignments
    SELECT COUNT(*) INTO emp_count
    FROM hr_erp.employee_assignments
    WHERE project_id = p_project_id AND is_active = TRUE;
    
    IF emp_count > 0 THEN
        blocks := array_append(blocks, format('%s active employees', emp_count));
    END IF;
    
    -- Check GIS assets
    SELECT COUNT(*) INTO asset_count
    FROM gis_data.gis_assets
    WHERE project_id = p_project_id;
    
    IF asset_count > 0 THEN
        blocks := array_append(blocks, format('%s GIS assets', asset_count));
    END IF;
    
    -- Return result
    IF array_length(blocks, 1) IS NULL THEN
        RETURN QUERY SELECT TRUE, 'No blocking entities'::TEXT, ARRAY[]::TEXT[];
    ELSE
        RETURN QUERY SELECT 
            FALSE, 
            'Cannot delete project with dependencies'::TEXT, 
            blocks;
    END IF;
END;
$$ LANGUAGE plpgsql;

-- Get project financial summary
CREATE OR REPLACE FUNCTION core_erp.get_project_financials(p_project_id BIGINT)
RETURNS TABLE (
    project_id BIGINT,
    budget_allocated DECIMAL,
    budget_spent DECIMAL,
    budget_remaining DECIMAL,
    spend_percentage DECIMAL,
    transaction_count BIGINT,
    last_transaction_date DATE
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        p.project_id,
        p.budget_allocated,
        p.budget_spent,
        p.budget_allocated - p.budget_spent AS budget_remaining,
        CASE 
            WHEN p.budget_allocated > 0 
            THEN ROUND((p.budget_spent / p.budget_allocated * 100)::NUMERIC, 2)
            ELSE 0
        END AS spend_percentage,
        COUNT(je.entry_id) AS transaction_count,
        MAX(je.entry_date) AS last_transaction_date
    FROM core_erp.projects p
    LEFT JOIN finance_erp.journal_entries je ON p.project_id = je.project_id
    WHERE p.project_id = p_project_id
    GROUP BY p.project_id, p.budget_allocated, p.budget_spent;
END;
$$ LANGUAGE plpgsql;
```

---

## 🔌 PART 8: API CONCEPTS (Minimal Design)

### 8.1 Project Management API (Conceptual)

```
POST   /api/erp/projects              Create project (validates location in Libya)
GET    /api/erp/projects               List all projects (with filters)
GET    /api/erp/projects/{id}          Get project details + financials + employees
PUT    /api/erp/projects/{id}          Update project (budget, status, etc.)
DELETE /api/erp/projects/{id}          Delete project (checks dependencies first)

GET    /api/erp/projects/{id}/financials     Project financial summary
GET    /api/erp/projects/{id}/employees      Assigned employees
GET    /api/erp/projects/{id}/assets         GIS assets in project
```

### 8.2 Finance API (Conceptual)

```
POST   /api/erp/finance/journal-entries              Create entry (must have project_id)
GET    /api/erp/finance/journal-entries               List entries (filter by project)
POST   /api/erp/finance/journal-entries/{id}/post    Post entry (validates balance)
POST   /api/erp/finance/journal-entries/{id}/void    Void entry

GET    /api/erp/finance/chart-of-accounts            Get chart of accounts
POST   /api/erp/finance/reports/trial-balance        Generate trial balance
POST   /api/erp/finance/reports/project-spending     Project spending report
```

### 8.3 GIS-ERP Integration API (Conceptual)

```
POST   /api/gis/upload                            Upload KMZ/KML (MUST specify project_id)
       → Validates file location matches project
       → Creates GIS features in spatial_features table
       → Auto-creates GIS assets in gis_assets table
       → Links everything to project

GET    /api/gis/projects/{project_id}/assets     Get all GIS assets for project
GET    /api/gis/projects/{project_id}/map        Get map data (features + layers)
```

---

## 📋 PART 9: IMPLEMENTATION CHECKLIST

### Phase 1A: Core Foundation (Week 1)

```
□ Create core_erp schema
□ Create projects table with all constraints
□ Create finance_erp schema
□ Create chart_of_accounts table
□ Create journal_entries + journal_entry_lines
□ Implement balanced entry trigger
□ Test: Cannot create entry without project
```

### Phase 1B: HR Integration (Week 2)

```
□ Create hr_erp schema
□ Create employees table
□ Create employee_assignments table (with project_id FK)
□ Implement cost calculation trigger
□ Test: Employee cost flows to project budget
```

### Phase 1C: GIS-ERP Enforcement (Week 3)

```
□ ALTER gis_data.spatial_features ADD project_id FK
□ CREATE gis_data.gis_assets table
□ Implement geographic validation trigger
□ Test: Cannot upload KMZ without project
□ Test: Feature location must match project city
□ Implement auto-asset creation from KMZ upload
```

### Phase 1D: Integration & Testing (Week 4)

```
□ Create validation functions (can_delete_project)
□ Create reporting functions (get_project_financials)
□ Write API stubs (no implementation, just structure)
□ End-to-end test:
    1. Create project
    2. Upload KMZ (auto-creates assets)
    3. Assign employee (cost flows to project)
    4. Record expense (checks budget)
    5. Try to delete project (should fail with dependencies)
    6. Generate financial report
```

---

## ✅ PART 10: SUCCESS CRITERIA

### Database Level

```
✓ No financial record exists without project_id
✓ No employee assignment exists without project_id
✓ No GIS feature exists without project_id
✓ All journal entries are balanced (debits = credits)
✓ Geographic validation prevents city/country mismatches
✓ Cannot delete project with dependencies
✓ Budget overspending triggers warning
```

### Conceptual API Level

```
✓ API cannot create transaction without project
✓ API validates project exists before creating records
✓ API returns meaningful errors for constraint violations
✓ API provides project summary (finance + HR + GIS)
```

### Data Integrity

```
✓ Run: SELECT * FROM finance_erp.journal_entries WHERE project_id IS NULL
    Result: 0 rows
    
✓ Run: SELECT * FROM hr_erp.employee_assignments WHERE project_id IS NULL
    Result: 0 rows
    
✓ Run: SELECT * FROM gis_data.spatial_features WHERE project_id IS NULL
    Result: 0 rows

✓ Run: SELECT core_erp.can_delete_project(1)
    Result: Shows blocking entities if any exist
```

---

## 🎯 PART 11: CRITICAL NOTES

### What This Design DOES:

1. **Enforces Single Source of Truth** - Project is the master entity
2. **Database-Level Integrity** - Not just application validation
3. **Geographic Consistency** - Prevents GIS/Admin mismatches
4. **Financial Control** - Balanced entries, budget tracking
5. **Audit Trail** - Created_at, updated_at on all tables
6. **Scalability** - Can add modules without breaking core

### What This Design DOES NOT:

1. **UI Implementation** - Zero frontend code
2. **API Implementation** - Only conceptual endpoints
3. **Dynamic Schemas** - Fixed structure (for MVP)
4. **Multi-Currency** - Uses LYD only (can expand later)
5. **Complex Workflows** - Approval chains come in Phase 2

### Architectural Decisions:

| Decision | Rationale |
|----------|-----------|
| PostgreSQL + PostGIS | Geographic + relational in one DB |
| ON DELETE RESTRICT for projects | Prevent accidental data loss |
| Triggers for validation | Enforce rules at DB level |
| BIGSERIAL for PKs | Support growth to millions of records |
| JSONB for properties | Flexibility without schema changes |
| Deferred triggers | Allow transaction-level validation |

---

## 📞 NEXT STEPS

**For Architect:**
1. Review this design with stakeholders
2. Approve table structure
3. Approve constraint rules
4. Approve API concepts

**For Implementation Team:**
1. Create SQL migration script from this design
2. Run migrations on test database
3. Write test suite for integrity rules
4. Build minimal API following concepts
5. Do NOT build UI until Phase 2

**Critical Success Factor:**
```
EVERY financial, HR, or GIS record MUST have a valid project_id.
This is non-negotiable and enforced at the database level.
```

---

**END OF ARCHITECTURAL DESIGN**  
**Version:** 1.0  
**Status:** Ready for Review  
**Next:** Stakeholder Approval → SQL Migration → Testing
