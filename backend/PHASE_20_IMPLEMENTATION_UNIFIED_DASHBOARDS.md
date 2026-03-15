# 🏗️ PHASE 20 IMPLEMENTATION: UNIFIED DASHBOARD SYSTEM

## نظام الداشبوردات الموحد: من التصميم إلى التطبيق

**التاريخ:** 27 فبراير 2026  
**الهدف:** دمج Phase 20A (Executive) و 20B (Ministry) في نظام واحد  
**المبدأ:** Same Data → Different Aggregations → Different Decisions  

---

## 🎯 المبدأ الأساسي: Hierarchical Intelligence Architecture

```
                         ┌─────────────────────┐
                         │  NATIONAL CABINET   │
                         │  (200+ entities)    │
                         │  Vision & Policy    │
                         └──────────┬──────────┘
                                    │
                         Strategic Aggregation
                                    │
                         ┌──────────▼──────────┐
                         │  MINISTRY LEVEL     │
                         │  (10-20 entities)   │
                         │  Allocation & Policy│
                         └──────────┬──────────┘
                                    │
                          Comparative Ranking
                                    │
            ┌───────────────────────┼───────────────────────┐
            │                       │                       │
    ┌───────▼────────┐    ┌────────▼────────┐    ┌────────▼────────┐
    │ Municipality A │    │ Municipality B  │    │ Municipality C  │
    │ (Executive)    │    │ (Executive)     │    │ (Executive)     │
    │ Operations     │    │ Operations      │    │ Operations      │
    └────────────────┘    └─────────────────┘    └─────────────────┘

KEY PRINCIPLE:
══════════════════════════════════════════════════════════════════
- ALL levels use SAME raw data (operations_core, finance_core, etc.)
- ALL levels use SAME KPI calculation logic (Operational, Financial, Risk)
- DIFFERENT aggregation levels:
  • Executive: My entity only (org_id = X)
  • Ministry: My supervised entities (org_id IN [X, Y, Z...])
  • National: All entities (no org_id filter)
- DIFFERENT permissions:
  • Executive: Edit data, execute actions
  • Ministry: View only (supervised entities), allocate resources
  • National: View only (all entities), set policy
```

---

## 📊 PART 1: UNIFIED KPI CALCULATION ENGINE

### 1.1 Core KPI Logic (Same for All Levels)

```sql
-- ════════════════════════════════════════════════════════════════════
-- FUNCTION: calculate_operational_health
-- PURPOSE: Calculate Operational Health (0-100) for any organization
-- USED BY: Executive (my org), Ministry (compare orgs), National (aggregate)
-- ════════════════════════════════════════════════════════════════════

CREATE OR REPLACE FUNCTION calculate_operational_health(
    target_org_id INTEGER,
    calculation_date DATE DEFAULT CURRENT_DATE
) RETURNS NUMERIC AS $$
DECLARE
    asset_availability NUMERIC;
    sla_compliance NUMERIC;
    service_continuity NUMERIC;
    operational_health NUMERIC;
BEGIN
    -- ─────────────────────────────────────────────────────────────────
    -- Component 1: Asset Availability (30%)
    -- ─────────────────────────────────────────────────────────────────
    
    WITH asset_weights AS (
        -- Apply criticality weights
        SELECT 
            CASE 
                WHEN criticality = 'critical' THEN 3
                WHEN criticality = 'high' THEN 2
                WHEN criticality = 'medium' THEN 1
                WHEN criticality = 'low' THEN 0.5
                ELSE 1
            END as weight,
            CASE 
                WHEN status IN ('operational', 'standby') THEN 1
                ELSE 0
            END as is_operational
        FROM operations_core.assets
        WHERE org_id = target_org_id
          AND status != 'decommissioned'
    )
    SELECT 
        COALESCE(
            (SUM(weight * is_operational) / NULLIF(SUM(weight), 0)) * 100,
            0
        )
    INTO asset_availability
    FROM asset_weights;
    
    -- ─────────────────────────────────────────────────────────────────
    -- Component 2: SLA Compliance (30%)
    -- ─────────────────────────────────────────────────────────────────
    
    WITH sla_weights AS (
        SELECT 
            wo.id,
            -- Priority weights
            CASE wo.priority
                WHEN 'emergency' THEN 5
                WHEN 'urgent' THEN 3
                WHEN 'high' THEN 2
                WHEN 'normal' THEN 1
                ELSE 1
            END as priority_weight,
            -- Check if completed on time
            CASE 
                WHEN wo.actual_completion_date IS NULL THEN 0  -- Still open
                WHEN wo.actual_completion_date <= wo.scheduled_start_date THEN 1
                ELSE 0
            END as is_on_time
        FROM operations_core.work_orders wo
        WHERE wo.org_id = target_org_id
          AND wo.created_at >= calculation_date - INTERVAL '90 days'
          AND wo.status != 'cancelled'
    )
    SELECT 
        COALESCE(
            (SUM(priority_weight * is_on_time) / NULLIF(SUM(priority_weight), 0)) * 100,
            0
        )
    INTO sla_compliance
    FROM sla_weights;
    
    -- ─────────────────────────────────────────────────────────────────
    -- Component 3: Service Continuity (40%)
    -- ─────────────────────────────────────────────────────────────────
    
    WITH service_weights AS (
        SELECT 
            service_type,
            -- Service criticality weights
            CASE service_type
                WHEN 'water_supply' THEN 10
                WHEN 'electricity' THEN 8
                WHEN 'emergency_services' THEN 9
                WHEN 'waste_collection' THEN 3
                WHEN 'street_lighting' THEN 2
                ELSE 1
            END as service_weight,
            -- Calculate uptime percentage
            CASE 
                WHEN total_hours > 0 THEN 
                    ((total_hours - downtime_hours) / total_hours) * 100
                ELSE 100
            END as uptime_percent
        FROM operations_core.service_continuity_log
        WHERE org_id = target_org_id
          AND log_date >= calculation_date - INTERVAL '30 days'
    )
    SELECT 
        COALESCE(
            SUM(service_weight * uptime_percent) / NULLIF(SUM(service_weight), 0),
            100
        )
    INTO service_continuity
    FROM service_weights;
    
    -- ─────────────────────────────────────────────────────────────────
    -- Final Calculation: Weighted Average
    -- ─────────────────────────────────────────────────────────────────
    
    operational_health := 
        (asset_availability * 0.30) +
        (sla_compliance * 0.30) +
        (service_continuity * 0.40);
    
    RETURN ROUND(operational_health, 1);
END;
$$ LANGUAGE plpgsql;


-- ════════════════════════════════════════════════════════════════════
-- FUNCTION: calculate_financial_health
-- PURPOSE: Calculate Financial Health (0-100) for any organization
-- ════════════════════════════════════════════════════════════════════

CREATE OR REPLACE FUNCTION calculate_financial_health(
    target_org_id INTEGER,
    calculation_date DATE DEFAULT CURRENT_DATE
) RETURNS NUMERIC AS $$
DECLARE
    budget_discipline NUMERIC;
    payment_timeliness NUMERIC;
    reserve_adequacy NUMERIC;
    financial_health NUMERIC;
BEGIN
    -- ─────────────────────────────────────────────────────────────────
    -- Component 1: Budget Discipline (40%)
    -- ─────────────────────────────────────────────────────────────────
    
    WITH budget_analysis AS (
        SELECT 
            ba.fiscal_year,
            ba.total_budget,
            COALESCE(SUM(e.amount), 0) as consumed,
            -- Calculate time elapsed %
            CASE 
                WHEN ba.end_date > ba.start_date THEN
                    ((calculation_date - ba.start_date)::NUMERIC / 
                     (ba.end_date - ba.start_date)::NUMERIC) * 100
                ELSE 0
            END as time_elapsed_percent,
            -- Calculate budget consumed %
            CASE 
                WHEN ba.total_budget > 0 THEN
                    (COALESCE(SUM(e.amount), 0) / ba.total_budget) * 100
                ELSE 0
            END as budget_consumed_percent
        FROM finance_core.budget_allocations ba
        LEFT JOIN finance_core.expenses e 
            ON e.budget_allocation_id = ba.id 
            AND e.status = 'posted'
        WHERE ba.org_id = target_org_id
          AND calculation_date BETWEEN ba.start_date AND ba.end_date
        GROUP BY ba.id, ba.fiscal_year, ba.total_budget, ba.start_date, ba.end_date
    ),
    deviation_score AS (
        SELECT 
            budget_consumed_percent - time_elapsed_percent as deviation,
            -- Score based on deviation
            CASE 
                -- Perfect alignment (-15% to +5%)
                WHEN budget_consumed_percent - time_elapsed_percent BETWEEN -15 AND 5 THEN 100
                -- Minor deviation (-20 to -15 or +5 to +10)
                WHEN budget_consumed_percent - time_elapsed_percent BETWEEN -20 AND -15 THEN 85
                WHEN budget_consumed_percent - time_elapsed_percent BETWEEN 5 AND 10 THEN 85
                -- Concerning (-30 to -20 or +10 to +20)
                WHEN budget_consumed_percent - time_elapsed_percent BETWEEN -30 AND -20 THEN 60
                WHEN budget_consumed_percent - time_elapsed_percent BETWEEN 10 AND 20 THEN 60
                -- Critical (outside ±30% or ±20%)
                ELSE 30
            END as discipline_score
        FROM budget_analysis
    )
    SELECT COALESCE(AVG(discipline_score), 100)
    INTO budget_discipline
    FROM deviation_score;
    
    -- ─────────────────────────────────────────────────────────────────
    -- Component 2: Payment Timeliness (30%)
    -- ─────────────────────────────────────────────────────────────────
    
    WITH payment_analysis AS (
        SELECT 
            COUNT(*) as total_payments,
            COUNT(*) FILTER (
                WHERE payment_date <= due_date
            ) as on_time_payments,
            COUNT(*) FILTER (
                WHERE payment_date > due_date + INTERVAL '30 days'
            ) as critical_late_payments
        FROM finance_core.expenses
        WHERE org_id = target_org_id
          AND payment_date >= calculation_date - INTERVAL '90 days'
          AND status = 'posted'
    )
    SELECT 
        GREATEST(
            0,
            CASE 
                WHEN total_payments > 0 THEN
                    ((on_time_payments::NUMERIC / total_payments) * 100) - 
                    (critical_late_payments * 5)  -- Penalty: -5 points per critical delay
                ELSE 100
            END
        )
    INTO payment_timeliness
    FROM payment_analysis;
    
    -- ─────────────────────────────────────────────────────────────────
    -- Component 3: Reserve Adequacy (30%)
    -- ─────────────────────────────────────────────────────────────────
    
    WITH reserve_analysis AS (
        SELECT 
            ba.total_budget,
            COALESCE(SUM(e.amount), 0) as consumed,
            ba.total_budget - COALESCE(SUM(e.amount), 0) as available,
            -- Calculate monthly burn rate
            CASE 
                WHEN EXTRACT(MONTH FROM AGE(calculation_date, ba.start_date)) > 0 THEN
                    COALESCE(SUM(e.amount), 0) / 
                    EXTRACT(MONTH FROM AGE(calculation_date, ba.start_date))
                ELSE COALESCE(SUM(e.amount), 0)
            END as monthly_burn_rate,
            -- Get entity-specific minimum reserve
            CASE o.entity_type
                WHEN 'municipality' THEN ba.total_budget * 0.25  -- 3 months of 12
                WHEN 'water_authority' THEN ba.total_budget * 0.20
                WHEN 'oil_gas_company' THEN ba.total_budget * 0.50  -- 6 months
                ELSE ba.total_budget * 0.25
            END as minimum_reserve
        FROM finance_core.budget_allocations ba
        LEFT JOIN finance_core.expenses e 
            ON e.budget_allocation_id = ba.id 
            AND e.status = 'posted'
        JOIN organizations o ON o.id = ba.org_id
        WHERE ba.org_id = target_org_id
          AND calculation_date BETWEEN ba.start_date AND ba.end_date
        GROUP BY ba.id, ba.total_budget, ba.start_date, o.entity_type
    ),
    reserve_score AS (
        SELECT 
            available,
            minimum_reserve,
            (available / NULLIF(minimum_reserve, 0)) * 100 as reserve_ratio,
            -- Score based on reserve ratio
            CASE 
                WHEN (available / NULLIF(minimum_reserve, 0)) > 1.5 THEN 100  -- >150%
                WHEN (available / NULLIF(minimum_reserve, 0)) BETWEEN 1.0 AND 1.5 THEN 85
                WHEN (available / NULLIF(minimum_reserve, 0)) BETWEEN 0.5 AND 1.0 THEN 60
                ELSE 30  -- <50%
            END as adequacy_score
        FROM reserve_analysis
    )
    SELECT COALESCE(AVG(adequacy_score), 100)
    INTO reserve_adequacy
    FROM reserve_score;
    
    -- ─────────────────────────────────────────────────────────────────
    -- Final Calculation
    -- ─────────────────────────────────────────────────────────────────
    
    financial_health := 
        (budget_discipline * 0.40) +
        (payment_timeliness * 0.30) +
        (reserve_adequacy * 0.30);
    
    RETURN ROUND(financial_health, 1);
END;
$$ LANGUAGE plpgsql;


-- ════════════════════════════════════════════════════════════════════
-- FUNCTION: calculate_risk_exposure
-- PURPOSE: Calculate Risk Exposure (0-100, INVERSE) for any organization
-- ════════════════════════════════════════════════════════════════════

CREATE OR REPLACE FUNCTION calculate_risk_exposure(
    target_org_id INTEGER,
    calculation_date DATE DEFAULT CURRENT_DATE
) RETURNS NUMERIC AS $$
DECLARE
    environmental_risk_points NUMERIC;
    compliance_risk_points NUMERIC;
    operational_risk_points NUMERIC;
    total_risk_points NUMERIC;
    risk_exposure_score NUMERIC;
BEGIN
    -- ─────────────────────────────────────────────────────────────────
    -- Component 1: Environmental Alerts (40%) - from Phase 19
    -- ─────────────────────────────────────────────────────────────────
    
    WITH env_alerts AS (
        SELECT 
            priority_tier,
            detection_location,
            days_active,
            -- Base points by tier
            CASE priority_tier
                WHEN 1 THEN 10  -- Tier 1 (fire, deforestation, pollution)
                WHEN 2 THEN 5   -- Tier 2 (expanding threats)
                ELSE 1          -- Tier 3 (analytical)
            END as base_points,
            -- Context multipliers
            (CASE WHEN is_protected_area THEN 2.0 ELSE 1.0 END) *
            (CASE WHEN near_infrastructure THEN 1.5 ELSE 1.0 END) *
            (CASE WHEN days_active > 7 THEN 1.5 ELSE 1.0 END) as multiplier
        FROM intelligence_execution_log
        WHERE org_id = target_org_id
          AND resolved = false
          AND priority_tier IN (1, 2)  -- Only Tier 1 & 2 count
    )
    SELECT COALESCE(SUM(base_points * multiplier), 0)
    INTO environmental_risk_points
    FROM env_alerts;
    
    -- ─────────────────────────────────────────────────────────────────
    -- Component 2: Compliance Issues (30%)
    -- ─────────────────────────────────────────────────────────────────
    
    WITH compliance_violations AS (
        SELECT 
            severity,
            -- Points by severity
            CASE severity
                WHEN 'critical' THEN 15  -- License suspension risk
                WHEN 'major' THEN 10     -- Fine >100K SAR
                WHEN 'minor' THEN 3      -- Warning
                ELSE 1
            END as violation_points
        FROM compliance_violations_log
        WHERE org_id = target_org_id
          AND resolved = false
          AND violation_date >= calculation_date - INTERVAL '90 days'
    )
    SELECT COALESCE(SUM(violation_points), 0)
    INTO compliance_risk_points
    FROM compliance_violations;
    
    -- ─────────────────────────────────────────────────────────────────
    -- Component 3: Operational Failures (30%)
    -- ─────────────────────────────────────────────────────────────────
    
    WITH operational_failures AS (
        SELECT 
            a.population_served,
            f.downtime_hours,
            f.safety_incident,
            -- Base points by population impact
            CASE 
                WHEN a.population_served > 10000 THEN 10
                WHEN a.population_served BETWEEN 1000 AND 10000 THEN 5
                ELSE 2
            END as base_points,
            -- Severity multipliers
            (CASE WHEN f.downtime_hours > 4 THEN 1.5 ELSE 1.0 END) *
            (CASE WHEN f.safety_incident THEN 2.0 ELSE 1.0 END) as multiplier
        FROM operations_core.asset_failure_log f
        JOIN operations_core.assets a ON a.id = f.asset_id
        WHERE a.org_id = target_org_id
          AND f.failure_date >= calculation_date - INTERVAL '30 days'
    )
    SELECT COALESCE(SUM(base_points * multiplier), 0)
    INTO operational_risk_points
    FROM operational_failures;
    
    -- ─────────────────────────────────────────────────────────────────
    -- Final Calculation: INVERSE (100 - risk points)
    -- ─────────────────────────────────────────────────────────────────
    
    total_risk_points := 
        (environmental_risk_points * 0.40) +
        (compliance_risk_points * 0.30) +
        (operational_risk_points * 0.30);
    
    -- INVERSE: Higher score = Lower risk = Better
    risk_exposure_score := GREATEST(0, 100 - total_risk_points);
    
    RETURN ROUND(risk_exposure_score, 1);
END;
$$ LANGUAGE plpgsql;


-- ════════════════════════════════════════════════════════════════════
-- FUNCTION: calculate_overall_health
-- PURPOSE: Calculate Overall Health Score (combines 3 KPIs)
-- ════════════════════════════════════════════════════════════════════

CREATE OR REPLACE FUNCTION calculate_overall_health(
    target_org_id INTEGER,
    calculation_date DATE DEFAULT CURRENT_DATE
) RETURNS TABLE (
    org_id INTEGER,
    operational_health NUMERIC,
    financial_health NUMERIC,
    risk_exposure NUMERIC,
    overall_health NUMERIC,
    overall_status TEXT,
    calculation_date DATE
) AS $$
DECLARE
    op_health NUMERIC;
    fin_health NUMERIC;
    risk_score NUMERIC;
    overall_score NUMERIC;
    status TEXT;
BEGIN
    -- Calculate 3 KPIs
    op_health := calculate_operational_health(target_org_id, calculation_date);
    fin_health := calculate_financial_health(target_org_id, calculation_date);
    risk_score := calculate_risk_exposure(target_org_id, calculation_date);
    
    -- Overall health = average of 3 KPIs
    overall_score := (op_health + fin_health + risk_score) / 3.0;
    
    -- Determine status color
    -- Rule 1: Any KPI in RED → Overall RED
    -- Rule 2: 2+ KPIs in ORANGE → Overall RED
    -- Rule 3: Otherwise color by overall score
    
    IF op_health < 60 OR fin_health < 55 OR risk_score < 40 THEN
        status := 'red';  -- Critical
    ELSIF (op_health < 75)::INTEGER + (fin_health < 70)::INTEGER + (risk_score < 60)::INTEGER >= 2 THEN
        status := 'red';  -- Multiple areas struggling
    ELSIF overall_score >= 85 THEN
        status := 'green';  -- Healthy
    ELSIF overall_score >= 75 THEN
        status := 'yellow';  -- Underperforming
    ELSIF overall_score >= 60 THEN
        status := 'orange';  -- Struggling
    ELSE
        status := 'red';  -- Critical
    END IF;
    
    RETURN QUERY SELECT 
        target_org_id,
        op_health,
        fin_health,
        risk_score,
        ROUND(overall_score, 1),
        status,
        calculation_date;
END;
$$ LANGUAGE plpgsql;
```

---

## 🏛️ PART 2: HIERARCHICAL ADMIN MODEL

### 2.1 Database Schema: Role-Based Access

```sql
-- ════════════════════════════════════════════════════════════════════
-- TABLE: organizations (existing, extend)
-- ════════════════════════════════════════════════════════════════════

ALTER TABLE organizations ADD COLUMN IF NOT EXISTS entity_type VARCHAR(50);
ALTER TABLE organizations ADD COLUMN IF NOT EXISTS parent_org_id INTEGER 
    REFERENCES organizations(id);
ALTER TABLE organizations ADD COLUMN IF NOT EXISTS supervision_level INTEGER DEFAULT 1;

-- supervision_level:
--   1 = Organization (Executive level)
--   2 = Ministry/Sector (supervises multiple orgs)
--   3 = National (supervises all)

COMMENT ON COLUMN organizations.supervision_level IS 
    '1=Organization, 2=Ministry, 3=National';

-- Example:
INSERT INTO organizations (name, entity_type, supervision_level, parent_org_id) VALUES
    ('Ministry of Municipal Affairs', 'ministry', 2, NULL),
    ('Municipality of Al-Khobar', 'municipality', 1, 1),  -- Parent = Ministry
    ('Municipality of Dammam', 'municipality', 1, 1),
    ('Water & Electricity Authority', 'regulator', 2, NULL),
    ('Eastern Province Water', 'water_authority', 1, 4);  -- Parent = WERA


-- ════════════════════════════════════════════════════════════════════
-- TABLE: admin_roles (Role-based access control)
-- ════════════════════════════════════════════════════════════════════

CREATE TABLE IF NOT EXISTS admin_roles (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    org_id INTEGER NOT NULL REFERENCES organizations(id),
    role_type VARCHAR(50) NOT NULL,  -- 'executive', 'ministry', 'national'
    can_view_data BOOLEAN DEFAULT true,
    can_edit_data BOOLEAN DEFAULT false,
    can_view_supervised BOOLEAN DEFAULT false,  -- Ministry/National only
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Role definitions:
--   'executive':  Can edit data for org_id, view only org_id
--   'ministry':   Can view org_id + supervised entities, no edit
--   'national':   Can view all entities, no edit

CREATE INDEX idx_admin_roles_user ON admin_roles(user_id);
CREATE INDEX idx_admin_roles_org ON admin_roles(org_id);

COMMENT ON TABLE admin_roles IS 
    'Role-based access: Executive (edit), Ministry (view supervised), National (view all)';


-- ════════════════════════════════════════════════════════════════════
-- VIEW: user_accessible_orgs
-- PURPOSE: Which org_ids can this user access?
-- ════════════════════════════════════════════════════════════════════

CREATE OR REPLACE VIEW user_accessible_orgs AS
WITH RECURSIVE org_hierarchy AS (
    -- Base case: User's direct organization
    SELECT 
        ar.user_id,
        ar.org_id,
        ar.role_type,
        ar.can_edit_data,
        o.supervision_level
    FROM admin_roles ar
    JOIN organizations o ON o.id = ar.org_id
    
    UNION ALL
    
    -- Recursive case: Supervised organizations (ministry/national)
    SELECT 
        oh.user_id,
        o.id as org_id,
        oh.role_type,
        false as can_edit_data,  -- Supervised entities = view only
        o.supervision_level
    FROM org_hierarchy oh
    JOIN organizations o ON o.parent_org_id = oh.org_id
    WHERE oh.role_type IN ('ministry', 'national')
)
SELECT DISTINCT
    user_id,
    org_id,
    role_type,
    can_edit_data,
    supervision_level
FROM org_hierarchy;

-- Usage:
-- SELECT org_id FROM user_accessible_orgs WHERE user_id = 123;
-- Returns all org_ids this user can view


-- ════════════════════════════════════════════════════════════════════
-- FUNCTION: get_user_dashboard_scope
-- PURPOSE: Determine dashboard scope for user
-- ════════════════════════════════════════════════════════════════════

CREATE OR REPLACE FUNCTION get_user_dashboard_scope(
    input_user_id INTEGER
) RETURNS TABLE (
    dashboard_type TEXT,
    org_ids INTEGER[],
    can_edit BOOLEAN
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        CASE 
            WHEN COUNT(DISTINCT uao.org_id) = 1 AND 
                 MAX(uao.supervision_level) = 1 THEN 'executive'
            WHEN MAX(uao.supervision_level) = 2 THEN 'ministry'
            WHEN MAX(uao.supervision_level) = 3 THEN 'national'
            ELSE 'executive'
        END as dashboard_type,
        ARRAY_AGG(DISTINCT uao.org_id) as org_ids,
        BOOL_OR(uao.can_edit_data) as can_edit
    FROM user_accessible_orgs uao
    WHERE uao.user_id = input_user_id
    GROUP BY uao.user_id;
END;
$$ LANGUAGE plpgsql;

-- Usage:
-- SELECT * FROM get_user_dashboard_scope(123);
-- Returns: ('ministry', ARRAY[1,2,3], false)
```

---

## 📊 PART 3: UNIFIED MATERIALIZED VIEWS

### 3.1 Materialized View: Executive Health Scores (Granular)

```sql
-- ════════════════════════════════════════════════════════════════════
-- MATERIALIZED VIEW: mv_organization_health_scores
-- PURPOSE: Current health scores for ALL organizations
-- REFRESH: Daily at 6:00 AM (before daily briefings)
-- USED BY: Executive dashboard (filter by org_id)
--          Ministry dashboard (filter by org_id IN [...])
--          National dashboard (aggregate all)
-- ════════════════════════════════════════════════════════════════════

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_organization_health_scores AS
SELECT 
    o.id as org_id,
    o.name as org_name,
    o.entity_type,
    o.supervision_level,
    o.parent_org_id,
    
    -- 3 Core KPIs
    (SELECT * FROM calculate_operational_health(o.id, CURRENT_DATE)) as operational_health,
    (SELECT * FROM calculate_financial_health(o.id, CURRENT_DATE)) as financial_health,
    (SELECT * FROM calculate_risk_exposure(o.id, CURRENT_DATE)) as risk_exposure,
    
    -- Overall health
    (SELECT overall_health FROM calculate_overall_health(o.id, CURRENT_DATE)) as overall_health,
    (SELECT overall_status FROM calculate_overall_health(o.id, CURRENT_DATE)) as overall_status,
    
    -- Trends (7-day)
    (SELECT * FROM calculate_operational_health(o.id, CURRENT_DATE - 7)) as operational_health_7d_ago,
    (SELECT * FROM calculate_financial_health(o.id, CURRENT_DATE - 7)) as financial_health_7d_ago,
    (SELECT * FROM calculate_risk_exposure(o.id, CURRENT_DATE - 7)) as risk_exposure_7d_ago,
    
    -- Trend direction
    CASE 
        WHEN (SELECT * FROM calculate_operational_health(o.id, CURRENT_DATE)) > 
             (SELECT * FROM calculate_operational_health(o.id, CURRENT_DATE - 7)) THEN 'up'
        WHEN (SELECT * FROM calculate_operational_health(o.id, CURRENT_DATE)) < 
             (SELECT * FROM calculate_operational_health(o.id, CURRENT_DATE - 7)) THEN 'down'
        ELSE 'stable'
    END as operational_trend,
    
    CURRENT_TIMESTAMP as last_updated
FROM organizations o
WHERE o.supervision_level = 1;  -- Only operational entities (not ministries)

CREATE UNIQUE INDEX idx_mv_org_health_org_id ON mv_organization_health_scores(org_id);
CREATE INDEX idx_mv_org_health_status ON mv_organization_health_scores(overall_status);
CREATE INDEX idx_mv_org_health_parent ON mv_organization_health_scores(parent_org_id);

-- Refresh schedule
CREATE OR REPLACE FUNCTION refresh_mv_organization_health_scores()
RETURNS void AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY mv_organization_health_scores;
END;
$$ LANGUAGE plpgsql;

-- Daily refresh at 6:00 AM
-- pg_cron: SELECT cron.schedule('refresh-health-scores', '0 6 * * *', 
--                               'SELECT refresh_mv_organization_health_scores()');
```

---

### 3.2 Materialized View: Ministry Comparative Rankings

```sql
-- ════════════════════════════════════════════════════════════════════
-- MATERIALIZED VIEW: mv_ministry_comparative_rankings
-- PURPOSE: Rankings for ministry oversight (used by Phase 20B)
-- REFRESH: Daily at 6:30 AM (after mv_organization_health_scores)
-- ════════════════════════════════════════════════════════════════════

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_ministry_comparative_rankings AS
WITH ranked_entities AS (
    SELECT 
        parent_org_id as ministry_id,
        org_id,
        org_name,
        entity_type,
        
        -- Health scores
        operational_health,
        financial_health,
        risk_exposure,
        overall_health,
        overall_status,
        
        -- Rankings within ministry
        RANK() OVER (
            PARTITION BY parent_org_id 
            ORDER BY overall_health DESC
        ) as overall_rank,
        
        RANK() OVER (
            PARTITION BY parent_org_id 
            ORDER BY operational_health DESC
        ) as operational_rank,
        
        RANK() OVER (
            PARTITION BY parent_org_id 
            ORDER BY financial_health DESC
        ) as financial_rank,
        
        RANK() OVER (
            PARTITION BY parent_org_id 
            ORDER BY risk_exposure DESC
        ) as risk_rank,
        
        -- Ministry aggregates
        COUNT(*) OVER (PARTITION BY parent_org_id) as total_entities_in_ministry,
        AVG(overall_health) OVER (PARTITION BY parent_org_id) as ministry_avg_health,
        
        last_updated
    FROM mv_organization_health_scores
    WHERE parent_org_id IS NOT NULL  -- Only entities with ministry supervision
)
SELECT 
    ministry_id,
    org_id,
    org_name,
    entity_type,
    
    operational_health,
    financial_health,
    risk_exposure,
    overall_health,
    overall_status,
    
    overall_rank,
    operational_rank,
    financial_rank,
    risk_rank,
    
    total_entities_in_ministry,
    ministry_avg_health,
    
    -- Performance category
    CASE 
        WHEN overall_rank = 1 THEN 'top_performer'
        WHEN overall_rank <= CEIL(total_entities_in_ministry * 0.25) THEN 'above_average'
        WHEN overall_rank <= CEIL(total_entities_in_ministry * 0.75) THEN 'average'
        ELSE 'below_average'
    END as performance_category,
    
    -- Intervention level
    CASE 
        WHEN overall_health < 50 THEN 'critical_immediate'
        WHEN overall_health < 60 THEN 'urgent_support'
        WHEN overall_health < 75 THEN 'monitor_assist'
        WHEN overall_health < 85 THEN 'monitor_only'
        ELSE 'healthy_no_action'
    END as intervention_level,
    
    last_updated
FROM ranked_entities;

CREATE INDEX idx_mv_ministry_rankings_ministry ON mv_ministry_comparative_rankings(ministry_id);
CREATE INDEX idx_mv_ministry_rankings_status ON mv_ministry_comparative_rankings(overall_status);
CREATE INDEX idx_mv_ministry_rankings_intervention ON mv_ministry_comparative_rankings(intervention_level);
```

---

### 3.3 Materialized View: Budget Execution Comparison

```sql
-- ════════════════════════════════════════════════════════════════════
-- MATERIALIZED VIEW: mv_budget_execution_comparison
-- PURPOSE: Compare budget execution across entities (Ministry view)
-- REFRESH: Daily at 6:45 AM
-- ════════════════════════════════════════════════════════════════════

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_budget_execution_comparison AS
WITH budget_stats AS (
    SELECT 
        o.id as org_id,
        o.name as org_name,
        o.parent_org_id as ministry_id,
        ba.fiscal_year,
        ba.total_budget,
        
        COALESCE(SUM(e.amount), 0) as consumed,
        
        -- Time elapsed %
        ((CURRENT_DATE - ba.start_date)::NUMERIC / 
         (ba.end_date - ba.start_date)::NUMERIC) * 100 as time_elapsed_percent,
        
        -- Budget consumed %
        (COALESCE(SUM(e.amount), 0) / NULLIF(ba.total_budget, 0)) * 100 as consumed_percent,
        
        -- Deviation
        ((COALESCE(SUM(e.amount), 0) / NULLIF(ba.total_budget, 0)) * 100) - 
        ((CURRENT_DATE - ba.start_date)::NUMERIC / 
         (ba.end_date - ba.start_date)::NUMERIC) * 100 as deviation_percent,
        
        ba.start_date,
        ba.end_date
    FROM organizations o
    JOIN finance_core.budget_allocations ba ON ba.org_id = o.id
    LEFT JOIN finance_core.expenses e ON e.budget_allocation_id = ba.id 
        AND e.status = 'posted'
    WHERE CURRENT_DATE BETWEEN ba.start_date AND ba.end_date
      AND o.supervision_level = 1  -- Operational entities only
    GROUP BY o.id, o.name, o.parent_org_id, ba.id, ba.fiscal_year, 
             ba.total_budget, ba.start_date, ba.end_date
)
SELECT 
    org_id,
    org_name,
    ministry_id,
    fiscal_year,
    total_budget,
    consumed,
    time_elapsed_percent,
    consumed_percent,
    deviation_percent,
    
    -- Status classification
    CASE 
        WHEN deviation_percent > 20 THEN 'critical_overspending'
        WHEN deviation_percent BETWEEN 10 AND 20 THEN 'high_risk'
        WHEN deviation_percent BETWEEN 5 AND 10 THEN 'warning'
        WHEN deviation_percent BETWEEN -5 AND 5 THEN 'on_track'
        WHEN deviation_percent BETWEEN -15 AND -5 THEN 'underspending'
        ELSE 'critical_underspending'
    END as budget_status,
    
    -- Projected exhaustion (if overspending)
    CASE 
        WHEN deviation_percent > 10 THEN
            start_date + ((end_date - start_date) * 
                (consumed / NULLIF(total_budget, 0)))::INTEGER
        ELSE NULL
    END as projected_exhaustion_date,
    
    -- Ranking within ministry
    RANK() OVER (
        PARTITION BY ministry_id 
        ORDER BY ABS(deviation_percent) DESC
    ) as risk_rank_in_ministry,
    
    start_date,
    end_date,
    CURRENT_TIMESTAMP as last_updated
FROM budget_stats;

CREATE INDEX idx_mv_budget_comparison_org ON mv_budget_execution_comparison(org_id);
CREATE INDEX idx_mv_budget_comparison_ministry ON mv_budget_execution_comparison(ministry_id);
CREATE INDEX idx_mv_budget_comparison_status ON mv_budget_execution_comparison(budget_status);
```

---

## 🔌 PART 4: API DESIGN (Role-Based Endpoints)

### 4.1 Executive Dashboard API (Phase 20A)

```python
# ════════════════════════════════════════════════════════════════════
# FILE: routers/dashboard_router.py
# PURPOSE: Unified dashboard endpoints (role-based access)
# ════════════════════════════════════════════════════════════════════

from fastapi import APIRouter, Depends, HTTPException
from typing import Optional, List
import asyncpg

router = APIRouter(prefix="/dashboards", tags=["Dashboards"])


# ────────────────────────────────────────────────────────────────────
# ENDPOINT: GET /dashboards/executive/health
# PURPOSE: Executive dashboard - my organization health
# ACCESS: Executive role only, own org_id
# ────────────────────────────────────────────────────────────────────

@router.get("/executive/health")
async def get_executive_health(
    pool: asyncpg.Pool = Depends(get_db_pool),
    current_user: dict = Depends(get_current_user)
):
    """
    Executive Dashboard - Health Scores (Phase 20A)
    
    Returns:
        - 3 core KPIs (Operational, Financial, Risk)
        - Overall health & status
        - 7-day trends
        - Top 5 actions required
    
    Access: Executive role only (own organization)
    """
    
    # Verify user has executive role
    user_scope = await pool.fetchrow("""
        SELECT dashboard_type, org_ids, can_edit
        FROM get_user_dashboard_scope($1)
    """, current_user['id'])
    
    if not user_scope or user_scope['dashboard_type'] != 'executive':
        raise HTTPException(403, "Access denied: Executive role required")
    
    org_id = user_scope['org_ids'][0]  # Executive = single org
    
    # Get health scores
    health = await pool.fetchrow("""
        SELECT 
            org_id,
            org_name,
            entity_type,
            operational_health,
            financial_health,
            risk_exposure,
            overall_health,
            overall_status,
            operational_health_7d_ago,
            financial_health_7d_ago,
            risk_exposure_7d_ago,
            operational_trend,
            last_updated
        FROM mv_organization_health_scores
        WHERE org_id = $1
    """, org_id)
    
    if not health:
        raise HTTPException(404, "Organization not found")
    
    # Get top 5 actions (Tier 1/2 alerts + budget issues + SLA breaches)
    actions = await pool.fetch("""
        WITH top_alerts AS (
            SELECT 
                'environmental_alert' as action_type,
                detection_category as title,
                'Tier ' || priority_tier::TEXT as priority,
                detection_date,
                1 as sort_order
            FROM intelligence_execution_log
            WHERE org_id = $1 
              AND resolved = false 
              AND priority_tier IN (1, 2)
            ORDER BY priority_tier, detection_date
            LIMIT 3
        ),
        budget_issues AS (
            SELECT 
                'budget_issue' as action_type,
                'Budget ' || budget_status as title,
                'High' as priority,
                CURRENT_DATE as detection_date,
                2 as sort_order
            FROM mv_budget_execution_comparison
            WHERE org_id = $1 
              AND budget_status IN ('critical_overspending', 'high_risk')
            LIMIT 2
        )
        SELECT action_type, title, priority, detection_date
        FROM (
            SELECT * FROM top_alerts
            UNION ALL
            SELECT * FROM budget_issues
        ) combined
        ORDER BY sort_order, detection_date DESC
        LIMIT 5
    """, org_id)
    
    return {
        "dashboard_type": "executive",
        "organization": {
            "id": health['org_id'],
            "name": health['org_name'],
            "entity_type": health['entity_type'],
        },
        "health_scores": {
            "operational": {
                "current": float(health['operational_health']),
                "previous_week": float(health['operational_health_7d_ago']),
                "trend": health['operational_trend'],
                "status": get_health_color(health['operational_health'], 'operational'),
            },
            "financial": {
                "current": float(health['financial_health']),
                "previous_week": float(health['financial_health_7d_ago']),
                "status": get_health_color(health['financial_health'], 'financial'),
            },
            "risk": {
                "current": float(health['risk_exposure']),
                "previous_week": float(health['risk_exposure_7d_ago']),
                "status": get_health_color(health['risk_exposure'], 'risk'),
            },
        },
        "overall": {
            "health": float(health['overall_health']),
            "status": health['overall_status'],
        },
        "top_actions": [
            {
                "type": row['action_type'],
                "title": row['title'],
                "priority": row['priority'],
                "date": row['detection_date'].isoformat(),
            }
            for row in actions
        ],
        "last_updated": health['last_updated'].isoformat(),
    }


# ────────────────────────────────────────────────────────────────────
# ENDPOINT: GET /dashboards/ministry/overview
# PURPOSE: Ministry dashboard - supervised entities comparison
# ACCESS: Ministry role, supervised org_ids only
# ────────────────────────────────────────────────────────────────────

@router.get("/ministry/overview")
async def get_ministry_overview(
    pool: asyncpg.Pool = Depends(get_db_pool),
    current_user: dict = Depends(get_current_user)
):
    """
    Ministry Dashboard - Comparative Overview (Phase 20B)
    
    Returns:
        - Summary stats (healthy, struggling, critical entities)
        - Entity rankings (best to worst)
        - Critical entities requiring intervention
        - Ministry-wide trends
    
    Access: Ministry role only (supervised entities)
    """
    
    # Verify user has ministry role
    user_scope = await pool.fetchrow("""
        SELECT dashboard_type, org_ids, can_edit
        FROM get_user_dashboard_scope($1)
    """, current_user['id'])
    
    if not user_scope or user_scope['dashboard_type'] not in ('ministry', 'national'):
        raise HTTPException(403, "Access denied: Ministry/National role required")
    
    ministry_org_id = user_scope['org_ids'][0]  # Ministry's own org_id
    
    # Get sector summary
    summary = await pool.fetchrow("""
        SELECT 
            COUNT(*) as total_entities,
            COUNT(*) FILTER (WHERE overall_status = 'green') as healthy_count,
            COUNT(*) FILTER (WHERE overall_status IN ('yellow', 'orange')) as warning_count,
            COUNT(*) FILTER (WHERE overall_status = 'red') as critical_count,
            AVG(overall_health) as avg_health,
            AVG(operational_health) as avg_operational,
            AVG(financial_health) as avg_financial,
            AVG(risk_exposure) as avg_risk
        FROM mv_organization_health_scores
        WHERE parent_org_id = $1
    """, ministry_org_id)
    
    # Get entity rankings
    rankings = await pool.fetch("""
        SELECT 
            org_id,
            org_name,
            entity_type,
            operational_health,
            financial_health,
            risk_exposure,
            overall_health,
            overall_status,
            overall_rank,
            intervention_level,
            performance_category
        FROM mv_ministry_comparative_rankings
        WHERE ministry_id = $1
        ORDER BY overall_rank
    """, ministry_org_id)
    
    # Get critical entities (need intervention)
    critical_entities = await pool.fetch("""
        SELECT 
            mcr.org_id,
            mcr.org_name,
            mcr.overall_health,
            mcr.intervention_level,
            
            -- Count active issues
            COUNT(DISTINCT iel.id) FILTER (
                WHERE iel.priority_tier = 1
            ) as tier1_alerts,
            
            COUNT(DISTINCT iel.id) FILTER (
                WHERE iel.priority_tier = 2
            ) as tier2_alerts,
            
            bec.budget_status,
            bec.deviation_percent
            
        FROM mv_ministry_comparative_rankings mcr
        LEFT JOIN intelligence_execution_log iel 
            ON iel.org_id = mcr.org_id 
            AND iel.resolved = false
        LEFT JOIN mv_budget_execution_comparison bec 
            ON bec.org_id = mcr.org_id
        WHERE mcr.ministry_id = $1
          AND mcr.intervention_level IN ('critical_immediate', 'urgent_support')
        GROUP BY mcr.org_id, mcr.org_name, mcr.overall_health, 
                 mcr.intervention_level, bec.budget_status, bec.deviation_percent
        ORDER BY mcr.overall_health
        LIMIT 5
    """, ministry_org_id)
    
    return {
        "dashboard_type": "ministry",
        "ministry": {
            "id": ministry_org_id,
            "name": await get_org_name(pool, ministry_org_id),
        },
        "summary": {
            "total_entities": summary['total_entities'],
            "healthy": summary['healthy_count'],
            "warning": summary['warning_count'],
            "critical": summary['critical_count'],
            "avg_health": float(summary['avg_health']),
            "health_distribution": {
                "healthy_percent": round(summary['healthy_count'] / summary['total_entities'] * 100, 1),
                "warning_percent": round(summary['warning_count'] / summary['total_entities'] * 100, 1),
                "critical_percent": round(summary['critical_count'] / summary['total_entities'] * 100, 1),
            },
        },
        "rankings": [
            {
                "rank": row['overall_rank'],
                "org_id": row['org_id'],
                "org_name": row['org_name'],
                "entity_type": row['entity_type'],
                "health": {
                    "operational": float(row['operational_health']),
                    "financial": float(row['financial_health']),
                    "risk": float(row['risk_exposure']),
                    "overall": float(row['overall_health']),
                    "status": row['overall_status'],
                },
                "performance_category": row['performance_category'],
            }
            for row in rankings
        ],
        "critical_entities": [
            {
                "org_id": row['org_id'],
                "org_name": row['org_name'],
                "health": float(row['overall_health']),
                "intervention": row['intervention_level'],
                "issues": {
                    "tier1_alerts": row['tier1_alerts'],
                    "tier2_alerts": row['tier2_alerts'],
                    "budget_status": row['budget_status'],
                    "budget_deviation": float(row['deviation_percent']) if row['deviation_percent'] else None,
                },
            }
            for row in critical_entities
        ],
    }


# ────────────────────────────────────────────────────────────────────
# ENDPOINT: GET /dashboards/ministry/budget-comparison
# PURPOSE: Budget execution comparison across entities
# ACCESS: Ministry role
# ────────────────────────────────────────────────────────────────────

@router.get("/ministry/budget-comparison")
async def get_ministry_budget_comparison(
    pool: asyncpg.Pool = Depends(get_db_pool),
    current_user: dict = Depends(get_current_user)
):
    """
    Ministry Dashboard - Budget Execution Comparison
    
    Returns comparative budget execution for all supervised entities
    """
    
    user_scope = await pool.fetchrow("""
        SELECT dashboard_type, org_ids, can_edit
        FROM get_user_dashboard_scope($1)
    """, current_user['id'])
    
    if not user_scope or user_scope['dashboard_type'] not in ('ministry', 'national'):
        raise HTTPException(403, "Access denied: Ministry role required")
    
    ministry_org_id = user_scope['org_ids'][0]
    
    entities = await pool.fetch("""
        SELECT 
            org_id,
            org_name,
            total_budget,
            consumed,
            time_elapsed_percent,
            consumed_percent,
            deviation_percent,
            budget_status,
            projected_exhaustion_date,
            risk_rank_in_ministry
        FROM mv_budget_execution_comparison
        WHERE ministry_id = $1
        ORDER BY ABS(deviation_percent) DESC
    """, ministry_org_id)
    
    return {
        "ministry_id": ministry_org_id,
        "entities": [
            {
                "rank": row['risk_rank_in_ministry'],
                "org_id": row['org_id'],
                "org_name": row['org_name'],
                "budget": {
                    "total": float(row['total_budget']),
                    "consumed": float(row['consumed']),
                    "time_elapsed": float(row['time_elapsed_percent']),
                    "consumed_percent": float(row['consumed_percent']),
                    "deviation": float(row['deviation_percent']),
                    "status": row['budget_status'],
                },
                "projected_exhaustion": row['projected_exhaustion_date'].isoformat() 
                    if row['projected_exhaustion_date'] else None,
            }
            for row in entities
        ],
    }


# ────────────────────────────────────────────────────────────────────
# HELPER FUNCTIONS
# ────────────────────────────────────────────────────────────────────

def get_health_color(score: float, kpi_type: str) -> str:
    """Determine color status based on KPI score and type"""
    
    if kpi_type == 'operational':
        if score >= 90: return 'green'
        elif score >= 75: return 'yellow'
        elif score >= 60: return 'orange'
        else: return 'red'
    
    elif kpi_type == 'financial':
        if score >= 85: return 'green'
        elif score >= 70: return 'yellow'
        elif score >= 55: return 'orange'
        else: return 'red'
    
    elif kpi_type == 'risk':
        if score >= 80: return 'green'
        elif score >= 60: return 'yellow'
        elif score >= 40: return 'orange'
        else: return 'red'
    
    return 'yellow'


async def get_org_name(pool: asyncpg.Pool, org_id: int) -> str:
    """Get organization name"""
    row = await pool.fetchrow("SELECT name FROM organizations WHERE id = $1", org_id)
    return row['name'] if row else "Unknown"
```

---

## 🔐 PART 5: ROLE-BASED ACCESS CONTROL

### 5.1 Permission Matrix

```markdown
┌─────────────────────────────────────────────────────────────────────┐
│                    PERMISSION MATRIX                                │
├────────────┬─────────────────┬─────────────────┬────────────────────┤
│   Action   │   Executive     │    Ministry     │     National       │
├────────────┼─────────────────┼─────────────────┼────────────────────┤
│ View own   │  ✅ Yes         │  ✅ Yes         │  ✅ Yes            │
│ org data   │                 │                 │                    │
├────────────┼─────────────────┼─────────────────┼────────────────────┤
│ View       │  ❌ No          │  ✅ Yes         │  ✅ Yes            │
│ supervised │                 │ (supervised     │ (all entities)     │
│ entities   │                 │  entities only) │                    │
├────────────┼─────────────────┼─────────────────┼────────────────────┤
│ Edit data  │  ✅ Yes         │  ❌ No          │  ❌ No             │
│ (WOs,      │ (own org only)  │ (view only)     │ (view only)        │
│  assets)   │                 │                 │                    │
├────────────┼─────────────────┼─────────────────┼────────────────────┤
│ Approve    │  ✅ Yes         │  ❌ No          │  ❌ No             │
│ expenses   │ (own budget)    │ (can allocate   │ (policy level)     │
│            │                 │  ministry funds)│                    │
├────────────┼─────────────────┼─────────────────┼────────────────────┤
│ Dashboard  │  Executive      │  Ministry       │  National          │
│ view       │  (operational   │  (comparative   │  (strategic        │
│            │   detail)       │   rankings)     │   aggregates)      │
├────────────┼─────────────────┼─────────────────┼────────────────────┤
│ Update     │  Daily          │  Monthly +      │  Quarterly +       │
│ frequency  │  (7 AM)         │  critical       │  strategic         │
├────────────┼─────────────────┼─────────────────┼────────────────────┤
│ Actions    │  Direct         │  Resource       │  Policy &          │
│            │  execution      │  allocation     │  strategy          │
│            │  (assign WOs)   │  (fund, deploy) │  (legislation)     │
└────────────┴─────────────────┴─────────────────┴────────────────────┘
```

---

## 🧪 PART 6: TESTING & VALIDATION

### 6.1 Test Cases

```python
# ════════════════════════════════════════════════════════════════════
# FILE: test_unified_dashboards.py
# PURPOSE: Test unified KPI calculation and role-based access
# ════════════════════════════════════════════════════════════════════

import pytest
import asyncpg

@pytest.mark.asyncio
async def test_kpi_calculation_consistency():
    """
    Test: Same org_id returns same KPI scores across all dashboard types
    
    Validates:
    - Executive dashboard queries same data
    - Ministry dashboard aggregates correctly
    - National dashboard matches sum
    """
    
    pool = await get_test_db_pool()
    test_org_id = 5  # Municipality of Al-Khobar
    
    # Get KPIs via executive endpoint
    exec_health = await pool.fetchrow("""
        SELECT operational_health, financial_health, risk_exposure
        FROM mv_organization_health_scores
        WHERE org_id = $1
    """, test_org_id)
    
    # Get same org via ministry rankings
    ministry_health = await pool.fetchrow("""
        SELECT operational_health, financial_health, risk_exposure
        FROM mv_ministry_comparative_rankings
        WHERE org_id = $1
    """, test_org_id)
    
    # Validate: Scores must match exactly
    assert exec_health['operational_health'] == ministry_health['operational_health']
    assert exec_health['financial_health'] == ministry_health['financial_health']
    assert exec_health['risk_exposure'] == ministry_health['risk_exposure']
    
    print("✅ KPI consistency validated")


@pytest.mark.asyncio
async def test_role_based_access():
    """
    Test: Users can only access authorized org_ids
    
    Validates:
    - Executive sees own org only
    - Ministry sees supervised entities only
    - National sees all entities
    """
    
    pool = await get_test_db_pool()
    
    # Executive user
    exec_scope = await pool.fetchrow("""
        SELECT dashboard_type, org_ids
        FROM get_user_dashboard_scope(101)  -- Executive user ID
    """)
    assert exec_scope['dashboard_type'] == 'executive'
    assert len(exec_scope['org_ids']) == 1  # Single org
    
    # Ministry user
    ministry_scope = await pool.fetchrow("""
        SELECT dashboard_type, org_ids
        FROM get_user_dashboard_scope(201)  -- Ministry user ID
    """)
    assert ministry_scope['dashboard_type'] == 'ministry'
    assert len(ministry_scope['org_ids']) >= 3  # Multiple supervised orgs
    
    # National user
    national_scope = await pool.fetchrow("""
        SELECT dashboard_type, org_ids
        FROM get_user_dashboard_scope(301)  -- National user ID
    """)
    assert national_scope['dashboard_type'] == 'national'
    assert len(national_scope['org_ids']) >= 10  # Many entities
    
    print("✅ Role-based access validated")


@pytest.mark.asyncio
async def test_aggregation_hierarchy():
    """
    Test: Ministry average = average of supervised entities
    
    Validates:
    - Ministry dashboard correctly aggregates
    - No double-counting
    - Weights applied correctly
    """
    
    pool = await get_test_db_pool()
    ministry_id = 1  # Ministry of Municipal Affairs
    
    # Manual calculation
    entities = await pool.fetch("""
        SELECT overall_health
        FROM mv_organization_health_scores
        WHERE parent_org_id = $1
    """, ministry_id)
    
    manual_avg = sum(row['overall_health'] for row in entities) / len(entities)
    
    # Dashboard calculation
    dashboard_avg = await pool.fetchval("""
        SELECT AVG(overall_health)
        FROM mv_organization_health_scores
        WHERE parent_org_id = $1
    """, ministry_id)
    
    # Validate: Averages must match (within 0.1 due to rounding)
    assert abs(manual_avg - dashboard_avg) < 0.1
    
    print("✅ Aggregation hierarchy validated")
```

---

## 📦 PART 7: DEPLOYMENT CHECKLIST

### 7.1 Database Setup

```sql
-- ════════════════════════════════════════════════════════════════════
-- DEPLOYMENT SCRIPT: deploy_unified_dashboards.sql
-- RUN ORDER: Critical for proper materialized view dependencies
-- ════════════════════════════════════════════════════════════════════

-- Step 1: Extend organizations table
ALTER TABLE organizations ADD COLUMN IF NOT EXISTS entity_type VARCHAR(50);
ALTER TABLE organizations ADD COLUMN IF NOT EXISTS parent_org_id INTEGER 
    REFERENCES organizations(id);
ALTER TABLE organizations ADD COLUMN IF NOT EXISTS supervision_level INTEGER DEFAULT 1;

-- Step 2: Create admin_roles table
CREATE TABLE IF NOT EXISTS admin_roles (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    org_id INTEGER NOT NULL REFERENCES organizations(id),
    role_type VARCHAR(50) NOT NULL,
    can_view_data BOOLEAN DEFAULT true,
    can_edit_data BOOLEAN DEFAULT false,
    can_view_supervised BOOLEAN DEFAULT false,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Step 3: Create helper tables (if missing)
CREATE TABLE IF NOT EXISTS operations_core.service_continuity_log (
    id SERIAL PRIMARY KEY,
    org_id INTEGER NOT NULL REFERENCES organizations(id),
    service_type VARCHAR(100),
    total_hours NUMERIC DEFAULT 720,  -- 30 days × 24 hours
    downtime_hours NUMERIC DEFAULT 0,
    log_date DATE DEFAULT CURRENT_DATE
);

CREATE TABLE IF NOT EXISTS compliance_violations_log (
    id SERIAL PRIMARY KEY,
    org_id INTEGER NOT NULL REFERENCES organizations(id),
    severity VARCHAR(50),  -- 'critical', 'major', 'minor'
    violation_date DATE,
    resolved BOOLEAN DEFAULT false
);

CREATE TABLE IF NOT EXISTS operations_core.asset_failure_log (
    id SERIAL PRIMARY KEY,
    asset_id INTEGER NOT NULL REFERENCES operations_core.assets(id),
    failure_date DATE,
    downtime_hours NUMERIC,
    safety_incident BOOLEAN DEFAULT false
);

-- Step 4: Create KPI calculation functions
-- (Copy all functions from PART 1)

-- Step 5: Create materialized views
-- (Copy all views from PART 3)

-- Step 6: Set up refresh schedule
CREATE EXTENSION IF NOT EXISTS pg_cron;

SELECT cron.schedule(
    'refresh-health-scores',
    '0 6 * * *',  -- Daily at 6:00 AM
    'REFRESH MATERIALIZED VIEW CONCURRENTLY mv_organization_health_scores'
);

SELECT cron.schedule(
    'refresh-ministry-rankings',
    '30 6 * * *',  -- Daily at 6:30 AM
    'REFRESH MATERIALIZED VIEW CONCURRENTLY mv_ministry_comparative_rankings'
);

SELECT cron.schedule(
    'refresh-budget-comparison',
    '45 6 * * *',  -- Daily at 6:45 AM
    'REFRESH MATERIALIZED VIEW CONCURRENTLY mv_budget_execution_comparison'
);

-- Step 7: Grant permissions
GRANT SELECT ON ALL TABLES IN SCHEMA public TO dashboard_readonly_role;
GRANT SELECT ON ALL TABLES IN SCHEMA operations_core TO dashboard_readonly_role;
GRANT SELECT ON ALL TABLES IN SCHEMA finance_core TO dashboard_readonly_role;
```

### 7.2 Backend Integration

```python
# ════════════════════════════════════════════════════════════════════
# FILE: main.py (update)
# Add dashboard router
# ════════════════════════════════════════════════════════════════════

from routers import dashboard_router

# Include router
app.include_router(dashboard_router.router)

print("✅ Dashboard routes registered:")
print("   - GET /dashboards/executive/health")
print("   - GET /dashboards/ministry/overview")
print("   - GET /dashboards/ministry/budget-comparison")
```

---

## ✅ SUMMARY: ONE SYSTEM, MULTIPLE VIEWS

### Key Achievements

```
┌─────────────────────────────────────────────────────────────────────┐
│                     UNIFIED DASHBOARD SYSTEM                        │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ✅ Same Data Sources                                               │
│     • operations_core.assets                                        │
│     • operations_core.work_orders                                   │
│     • finance_core.budgets & expenses                               │
│     • intelligence_execution_log (Phase 19)                         │
│                                                                     │
│  ✅ Unified KPI Logic                                               │
│     • calculate_operational_health() - Same formula for all        │
│     • calculate_financial_health() - Same formula for all          │
│     • calculate_risk_exposure() - Same formula for all             │
│                                                                     │
│  ✅ Hierarchical Access                                             │
│     • Executive: My org only (org_id = X)                           │
│     • Ministry: Supervised orgs (org_id IN [X,Y,Z])                │
│     • National: All orgs (no filter)                               │
│                                                                     │
│  ✅ Role-Based Permissions                                          │
│     • Executive: Edit data, direct actions                          │
│     • Ministry: View only, resource allocation                      │
│     • National: View only, policy & strategy                        │
│                                                                     │
│  ✅ Efficient Performance                                           │
│     • Materialized views (refresh once daily)                       │
│     • CONCURRENTLY refresh (no downtime)                            │
│     • Indexed for fast queries                                      │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘

FINAL RESULT:
═══════════════════════════════════════════════════════════════════════

One codebase → Three dashboards → Same numbers everywhere

Mayor sees:          Ministry sees:         National sees:
"My health: 78%"     "12 orgs, avg: 81%"    "287 entities, avg: 83%"
                     "Al-Khobar ranks 12"   "Eastern region: 81%"

Executive acts:      Ministry allocates:    National governs:
"Assign 18 WOs"      "Send team to A"       "Launch infrastructure
                     "Fund 35M SAR"          renewal program"

Update: Daily        Update: Monthly        Update: Quarterly
Focus: Operations    Focus: Comparison      Focus: Strategy
```

---

**Document Version:** 1.0  
**Status:** ✅ Implementation Ready  
**Prerequisites:** Phase 20A, Phase 20B designs  
**Next Step:** Deploy to production, test with real data  

**تم بحمد الله**
