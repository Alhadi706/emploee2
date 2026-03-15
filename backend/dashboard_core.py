"""
dashboard_core.py

Phase 8.0: Executive Dashboards & GIS Decision Layer
Decision Intelligence Platform - Backend Data Layer

Purpose: Aggregates data from erp_core + finance_core + operations_core + gis_core
into materialized views for fast dashboard queries. No RAM caching - pure PostgreSQL.

Architecture:
- Materialized views for performance (refreshed on-demand)
- Role-based data filtering
- Analytical metrics pre-calculated
- GeoJSON-ready data structures

Views Created:
1. mv_executive_summary - Top-level KPIs
2. mv_budget_vs_spending - Financial health by entity
3. mv_maintenance_backlog - Overdue/upcoming maintenance
4. mv_asset_health_overview - Asset condition aggregations
5. mv_project_performance - Project metrics with budget tracking
"""

import asyncpg
from typing import Dict, List, Optional, Tuple
from datetime import date, datetime, timedelta
from decimal import Decimal
import logging
import json

logger = logging.getLogger(__name__)


# ============================================================================
# SCHEMA INITIALIZATION
# ============================================================================

async def init_dashboard_schema(pool: asyncpg.Pool):
    """
    Initialize dashboard schema with materialized views.
    Called from db.py on startup.
    """
    logger.info("🏁 Initializing Dashboard Schema (Phase 8.0)...")
    
    async with pool.acquire() as conn:
        # Drop existing materialized views (for updates)
        await conn.execute("""
            DROP MATERIALIZED VIEW IF EXISTS mv_executive_summary CASCADE;
            DROP MATERIALIZED VIEW IF EXISTS mv_budget_vs_spending CASCADE;
            DROP MATERIALIZED VIEW IF EXISTS mv_maintenance_backlog CASCADE;
            DROP MATERIALIZED VIEW IF EXISTS mv_asset_health_overview CASCADE;
            DROP MATERIALIZED VIEW IF EXISTS mv_project_performance CASCADE;
        """)
        
        # ====================================================================
        # 1. EXECUTIVE SUMMARY - Top-level KPIs
        # ====================================================================
        await conn.execute("""
            CREATE MATERIALIZED VIEW mv_executive_summary AS
            WITH budget_stats AS (
                SELECT 
                    COUNT(*) as total_budgets,
                    COUNT(*) FILTER (WHERE status = 'active') as active_budgets,
                    COALESCE(SUM(total_amount), 0) as total_budget,
                    COALESCE(SUM(consumed_amount), 0) as total_consumed,
                    COALESCE(SUM(available_amount), 0) as total_available,
                    ROUND(AVG(CASE 
                        WHEN total_amount > 0 
                        THEN (consumed_amount::NUMERIC / total_amount::NUMERIC) * 100 
                        ELSE 0 
                    END), 2) as avg_consumption_pct
                FROM finance_core.budgets
                WHERE status IN ('active', 'approved')
            ),
            expense_stats AS (
                SELECT 
                    COUNT(*) as total_expenses,
                    COUNT(*) FILTER (WHERE status = 'posted') as posted_expenses,
                    COALESCE(SUM(amount), 0) as total_expense_amount,
                    COUNT(DISTINCT budget_id) as budgets_with_expenses
                FROM finance_core.expenses
                WHERE expense_date >= CURRENT_DATE - INTERVAL '90 days'
            ),
            asset_stats AS (
                SELECT 
                    COUNT(*) as total_assets,
                    COUNT(*) FILTER (WHERE status = 'operational') as operational_assets,
                    COUNT(*) FILTER (WHERE status IN ('maintenance', 'repair_needed')) as assets_needing_attention,
                    0 as healthy_assets,       -- Will be computed in mv_asset_health_overview
                    0 as moderate_assets,       -- Will be computed in mv_asset_health_overview
                    0 as critical_assets,       -- Will be computed in mv_asset_health_overview
                    0 as avg_health_score       -- Will be computed in mv_asset_health_overview
                FROM operations_core.assets
                WHERE status != 'decommissioned'
            ),
            work_order_stats AS (
                SELECT 
                    COUNT(*) as total_work_orders,
                    COUNT(*) FILTER (WHERE status = 'pending') as pending_orders,
                    COUNT(*) FILTER (WHERE status = 'in_progress') as active_orders,
                    COUNT(*) FILTER (WHERE status = 'completed') as completed_orders,
                    COUNT(*) FILTER (WHERE scheduled_start_date < CURRENT_DATE AND status NOT IN ('completed', 'cancelled')) as overdue_orders
                FROM operations_core.work_orders
                WHERE created_at >= CURRENT_DATE - INTERVAL '90 days'
            ),
            employee_stats AS (
                -- Placeholder for employee data (table may not exist yet)
                SELECT 
                    0 as total_employees,
                    0 as active_employees,
                    0 as active_departments
            )
            SELECT 
                CURRENT_TIMESTAMP as last_updated,
                
                -- Budget metrics
                bs.total_budgets,
                bs.active_budgets,
                bs.total_budget,
                bs.total_consumed,
                bs.total_available,
                bs.avg_consumption_pct,
                
                -- Expense metrics
                es.total_expenses,
                es.posted_expenses,
                es.total_expense_amount,
                es.budgets_with_expenses,
                
                -- Asset metrics
                ast.total_assets,
                ast.operational_assets,
                ast.assets_needing_attention,
                ast.healthy_assets,
                ast.moderate_assets,
                ast.critical_assets,
                ast.avg_health_score,
                
                -- Work order metrics
                wo.total_work_orders,
                wo.pending_orders,
                wo.active_orders,
                wo.completed_orders,
                wo.overdue_orders,
                
                -- Employee metrics
                emp.total_employees,
                emp.active_employees,
                emp.active_departments,
                
                -- Calculated KPIs
                CASE 
                    WHEN ast.total_assets > 0 
                    THEN ROUND((ast.operational_assets::NUMERIC / ast.total_assets::NUMERIC) * 100, 2)
                    ELSE 0 
                END as asset_availability_pct,
                
                CASE 
                    WHEN wo.total_work_orders > 0 
                    THEN ROUND((wo.completed_orders::NUMERIC / wo.total_work_orders::NUMERIC) * 100, 2)
                    ELSE 0 
                END as work_order_completion_rate,
                
                CASE 
                    WHEN bs.total_budget > 0 
                    THEN ROUND((bs.total_consumed::NUMERIC / bs.total_budget::NUMERIC) * 100, 2)
                    ELSE 0 
                END as overall_budget_consumption_pct
                
            FROM budget_stats bs, expense_stats es, asset_stats ast, work_order_stats wo, employee_stats emp;
        """)
        
        # ====================================================================
        # 2. BUDGET VS SPENDING - Financial health by entity
        # ====================================================================
        await conn.execute("""
            CREATE MATERIALIZED VIEW mv_budget_vs_spending AS
            WITH budget_base AS (
                SELECT 
                    b.id as budget_id,
                    b.budget_code,
                    b.budget_name,
                    b.budget_type,
                    b.entity_type,
                    b.entity_id,
                    b.budget_year,
                    b.start_date,
                    b.end_date,
                    b.total_amount,
                    b.consumed_amount,
                    b.available_amount,
                    b.status,
                    
                    -- Time progress
                    CASE 
                        WHEN b.end_date > b.start_date 
                        THEN ROUND(
                            ((CURRENT_DATE - b.start_date)::NUMERIC / 
                             GREATEST(1, (b.end_date - b.start_date))::NUMERIC) * 100, 2
                        )
                        ELSE 0 
                    END as time_elapsed_pct,
                    
                    -- Consumption rate
                    CASE 
                        WHEN b.total_amount > 0 
                        THEN ROUND((b.consumed_amount::NUMERIC / b.total_amount::NUMERIC) * 100, 2)
                        ELSE 0 
                    END as consumption_pct,
                    
                    -- Days remaining
                    GREATEST(0, b.end_date - CURRENT_DATE) as days_remaining,
                    
                    -- Spending rate (per day)
                    CASE 
                        WHEN CURRENT_DATE > b.start_date 
                        THEN ROUND(
                            b.consumed_amount::NUMERIC / GREATEST(1, CURRENT_DATE - b.start_date), 2
                        )
                        ELSE 0 
                    END as daily_spending_rate
                    
                FROM finance_core.budgets b
                WHERE b.status IN ('active', 'approved')
            ),
            allocation_summary AS (
                SELECT 
                    ba.budget_id,
                    COUNT(*) as allocation_count,
                    COUNT(*) FILTER (WHERE ba.available_amount < ba.allocated_amount * 0.1) as allocations_low,
                    COUNT(*) FILTER (WHERE ba.consumed_amount > ba.allocated_amount * 0.9) as allocations_critical,
                    json_agg(
                        json_build_object(
                            'category', ba.category,
                            'allocated', ba.allocated_amount,
                            'consumed', ba.consumed_amount,
                            'available', ba.available_amount,
                            'consumption_pct', ROUND((ba.consumed_amount::NUMERIC / NULLIF(ba.allocated_amount, 0)::NUMERIC) * 100, 2)
                        ) ORDER BY ba.consumed_amount DESC
                    ) as allocations
                FROM finance_core.budget_allocations ba
                GROUP BY ba.budget_id
            ),
            expense_summary AS (
                SELECT 
                    e.budget_id,
                    COUNT(*) as expense_count,
                    COUNT(*) FILTER (WHERE e.status = 'posted') as posted_count,
                    COALESCE(SUM(e.amount) FILTER (WHERE e.status = 'posted'), 0) as posted_amount,
                    COALESCE(SUM(e.amount) FILTER (WHERE e.status IN ('draft', 'approved')), 0) as pending_amount
                FROM finance_core.expenses e
                GROUP BY e.budget_id
            )
            SELECT 
                bb.*,
                
                -- Allocation metrics
                COALESCE(als.allocation_count, 0) as allocation_count,
                COALESCE(als.allocations_low, 0) as allocations_low,
                COALESCE(als.allocations_critical, 0) as allocations_critical,
                COALESCE(als.allocations, '[]'::json) as allocations,
                
                -- Expense metrics
                COALESCE(es.expense_count, 0) as expense_count,
                COALESCE(es.posted_count, 0) as posted_expense_count,
                COALESCE(es.posted_amount, 0) as posted_expense_amount,
                COALESCE(es.pending_amount, 0) as pending_expense_amount,
                
                -- Health indicators
                CASE 
                    WHEN bb.consumption_pct > bb.time_elapsed_pct + 20 THEN 'overspending'
                    WHEN bb.consumption_pct > bb.time_elapsed_pct + 10 THEN 'warning'
                    WHEN bb.consumption_pct < bb.time_elapsed_pct - 20 THEN 'underutilized'
                    ELSE 'on_track'
                END as spending_health,
                
                -- Projected consumption
                CASE 
                    WHEN bb.days_remaining > 0 AND bb.daily_spending_rate > 0
                    THEN ROUND(bb.consumed_amount + (bb.daily_spending_rate * bb.days_remaining), 2)
                    ELSE bb.consumed_amount
                END as projected_total_consumption,
                
                -- Risk level
                CASE 
                    WHEN bb.consumption_pct >= 95 THEN 'critical'
                    WHEN bb.consumption_pct >= 85 THEN 'high'
                    WHEN bb.consumption_pct >= 70 THEN 'medium'
                    ELSE 'low'
                END as risk_level
                
            FROM budget_base bb
            LEFT JOIN allocation_summary als ON bb.budget_id = als.budget_id
            LEFT JOIN expense_summary es ON bb.budget_id = es.budget_id
            ORDER BY bb.consumption_pct DESC, bb.budget_code;
        """)
        
        # ====================================================================
        # 3. MAINTENANCE BACKLOG - Overdue/upcoming maintenance
        # ====================================================================
        await conn.execute("""
            CREATE MATERIALIZED VIEW mv_maintenance_backlog AS
            WITH work_order_details AS (
                SELECT 
                    wo.id as work_order_id,
                    wo.wo_number as work_order_code,
                    wo.asset_id,
                    a.asset_code,
                    a.asset_name,
                    COALESCE(at.type_name, 'Unknown') as asset_type,
                    a.status as asset_status,
                    a.health_score,
                    a.location_id,
                    wo.priority,
                    wo.wo_type as work_type,
                    wo.status as work_order_status,
                    wo.scheduled_start_date,
                    wo.estimated_hours as estimated_duration_hours,
                    0 as estimated_cost,  -- TODO: Compute from labor + parts
                    wo.description,
                    wo.created_at,
                    wo.assigned_to_employee_id as assigned_to,
                    
                    -- Calculate delay (as integer days)
                    CASE 
                        WHEN wo.status NOT IN ('completed', 'cancelled') AND wo.scheduled_start_date < CURRENT_TIMESTAMP
                        THEN EXTRACT(DAY FROM (CURRENT_TIMESTAMP - wo.scheduled_start_date))::INTEGER
                        ELSE 0
                    END as days_overdue,
                    
                    -- Criticality score (0-100)
                    CASE 
                        WHEN wo.priority = 'emergency' THEN 100
                        WHEN wo.priority = 'urgent' THEN 80
                        WHEN wo.priority = 'high' THEN 60
                        WHEN wo.priority = 'normal' THEN 40
                        ELSE 20
                    END + 
                    CASE 
                        WHEN wo.status NOT IN ('completed', 'cancelled') AND wo.scheduled_start_date < CURRENT_TIMESTAMP
                        THEN LEAST(40, EXTRACT(DAY FROM (CURRENT_TIMESTAMP - wo.scheduled_start_date))::INTEGER * 2)  -- Add up to 40 points for delay
                        ELSE 0
                    END +
                    CASE 
                        WHEN a.health_score < 50 THEN 20
                        WHEN a.health_score < 70 THEN 10
                        ELSE 0
                    END as criticality_score
                    
                FROM operations_core.work_orders wo
                JOIN operations_core.assets a ON wo.asset_id = a.id
                LEFT JOIN operations_core.asset_types at ON a.asset_type_id = at.id
                WHERE wo.status IN ('pending', 'in_progress', 'on_hold')
            ),
            asset_maintenance_stats AS (
                SELECT 
                    asset_id,
                    COUNT(*) as pending_work_orders,
                    SUM(estimated_cost) as total_estimated_cost,
                    MIN(scheduled_start_date) as earliest_scheduled,
                    MAX(criticality_score) as max_criticality
                FROM work_order_details
                GROUP BY asset_id
            )
            SELECT 
                wod.*,
                
                -- Asset maintenance stats
                ams.pending_work_orders as asset_pending_orders,
                ams.total_estimated_cost as asset_total_maintenance_cost,
                ams.earliest_scheduled as asset_earliest_maintenance,
                
                -- Status categorization
                CASE 
                    WHEN wod.days_overdue > 30 THEN 'critical_overdue'
                    WHEN wod.days_overdue > 7 THEN 'overdue'
                    WHEN wod.scheduled_start_date <= CURRENT_DATE + 7 THEN 'due_soon'
                    WHEN wod.scheduled_start_date <= CURRENT_DATE + 30 THEN 'upcoming'
                    ELSE 'scheduled'
                END as backlog_category,
                
                -- Risk assessment
                CASE 
                    WHEN wod.criticality_score >= 90 THEN 'critical'
                    WHEN wod.criticality_score >= 70 THEN 'high'
                    WHEN wod.criticality_score >= 50 THEN 'medium'
                    ELSE 'low'
                END as risk_level,
                
                CURRENT_TIMESTAMP as last_updated
                
            FROM work_order_details wod
            LEFT JOIN asset_maintenance_stats ams ON wod.asset_id = ams.asset_id
            ORDER BY wod.criticality_score DESC, wod.scheduled_start_date ASC;
        """)
        
        # ====================================================================
        # 4. ASSET HEALTH OVERVIEW - Asset condition aggregations
        # ====================================================================
        await conn.execute("""
            CREATE MATERIALIZED VIEW mv_asset_health_overview AS
            WITH asset_financials AS (
                SELECT 
                    av.asset_id,
                    MAX(av.book_value) FILTER (WHERE av.valuation_date = (
                        SELECT MAX(valuation_date) FROM finance_core.asset_valuations WHERE asset_id = av.asset_id
                    )) as current_book_value,
                    MAX(av.accumulated_depreciation) as total_depreciation
                FROM finance_core.asset_valuations av
                GROUP BY av.asset_id
            ),
            asset_maintenance_history AS (
                SELECT 
                    wo.asset_id,
                    COUNT(*) as total_work_orders,
                    COUNT(*) FILTER (WHERE wo.status = 'completed') as completed_work_orders,
                    COUNT(*) FILTER (WHERE wo.status IN ('pending', 'in_progress')) as pending_work_orders,
                    COUNT(*) FILTER (WHERE wo.wo_type = 'preventive') as preventive_maintenance_count,
                    COUNT(*) FILTER (WHERE wo.wo_type = 'corrective') as corrective_maintenance_count,
                    COALESCE(SUM(COALESCE(wo.labor_cost, 0) + COALESCE(wo.parts_cost, 0)), 0) as total_maintenance_cost,
                    MAX(wo.actual_end_date) as last_maintenance_date
                FROM operations_core.work_orders wo
                WHERE wo.created_at >= CURRENT_DATE - INTERVAL '365 days'
                GROUP BY wo.asset_id
            ),
            asset_expenses AS (
                SELECT 
                    e.source_id as asset_id,
                    COUNT(*) as expense_count,
                    SUM(e.amount) as total_expense_amount
                FROM finance_core.expenses e
                WHERE e.source_type = 'asset_acquisition'
                   OR e.source_type = 'asset_disposal'
                GROUP BY e.source_id
            )
            SELECT 
                a.id as asset_id,
                a.asset_code,
                a.asset_name,
                a.asset_type_id,
                a.status,
                a.latitude,
                a.longitude,
                a.acquisition_cost,
                a.commissioning_date as acquisition_date,
                
                -- Calculate expected useful life based on asset type (simplified)
                COALESCE(
                    CASE 
                        WHEN LOWER(COALESCE(at.type_name, '')) LIKE '%vehicle%' THEN 10
                        WHEN LOWER(COALESCE(at.type_name, '')) LIKE '%equipment%' THEN 15
                        WHEN LOWER(COALESCE(at.type_name, '')) LIKE '%building%' THEN 50
                        ELSE 20  -- Default
                    END, 
                    20
                ) as expected_useful_life_years,
                
                -- Age calculation
                EXTRACT(YEAR FROM AGE(CURRENT_DATE, COALESCE(a.commissioning_date, a.created_at))) as asset_age_years,
                CASE 
                    WHEN EXTRACT(YEAR FROM AGE(CURRENT_DATE, COALESCE(a.commissioning_date, a.created_at))) > 0
                    THEN ROUND((EXTRACT(YEAR FROM AGE(CURRENT_DATE, COALESCE(a.commissioning_date, a.created_at))) / 20.0) * 100, 2)  -- Assume 20 year default life
                    ELSE 0
                END as lifecycle_progress_pct,
                
                -- Financial metrics
                COALESCE(af.current_book_value, a.acquisition_cost, a.current_value) as current_book_value,
                COALESCE(af.total_depreciation, 0) as accumulated_depreciation,
                COALESCE(ae.total_expense_amount, 0) as total_expenses,
                
                -- Maintenance metrics
                COALESCE(amh.total_work_orders, 0) as total_work_orders,
                COALESCE(amh.completed_work_orders, 0) as completed_work_orders,
                COALESCE(amh.pending_work_orders, 0) as pending_work_orders,
                COALESCE(amh.preventive_maintenance_count, 0) as preventive_count,
                COALESCE(amh.corrective_maintenance_count, 0) as corrective_count,
                COALESCE(amh.total_maintenance_cost, 0) as total_maintenance_cost,
                amh.last_maintenance_date,
                
                -- Maintenance ratio
                CASE 
                    WHEN COALESCE(amh.total_work_orders, 0) > 0 
                    THEN ROUND((COALESCE(amh.preventive_maintenance_count, 0)::NUMERIC / amh.total_work_orders::NUMERIC) * 100, 2)
                    ELSE 0
                END as preventive_maintenance_ratio,
                
                -- COMPUTED HEALTH SCORE (0-100) based on multiple factors
                GREATEST(0, LEAST(100, 
                    100 
                    - (COALESCE(amh.pending_work_orders, 0) * 10)  -- Deduct 10 points per pending work order
                    - (CASE WHEN amh.last_maintenance_date < CURRENT_DATE - INTERVAL '180 days' THEN 20 ELSE 0 END)  -- Deduct 20 if no maintenance in 6 months
                    - (CASE WHEN EXTRACT(YEAR FROM AGE(CURRENT_DATE, COALESCE(a.commissioning_date, a.created_at))) > 15 THEN 15 ELSE 0 END)  -- Deduct 15 if older than 15 years
                    - (CASE WHEN a.status IN ('repair_needed', 'maintenance') THEN 25 ELSE 0 END)  -- Deduct 25 if needs repair
                    - (CASE WHEN COALESCE(amh.corrective_maintenance_count, 0) > COALESCE(amh.preventive_maintenance_count, 0) * 2 THEN 15 ELSE 0 END)  -- Deduct 15 if too many corrective actions
                )) as health_score,
                
                -- Health categorization (based on computed score)
                CASE 
                    WHEN GREATEST(0, LEAST(100, 100 - (COALESCE(amh.pending_work_orders, 0) * 10) - (CASE WHEN amh.last_maintenance_date < CURRENT_DATE - INTERVAL '180 days' THEN 20 ELSE 0 END) - (CASE WHEN EXTRACT(YEAR FROM AGE(CURRENT_DATE, COALESCE(a.commissioning_date, a.created_at))) > 15 THEN 15 ELSE 0 END) - (CASE WHEN a.status IN ('repair_needed', 'maintenance') THEN 25 ELSE 0 END) - (CASE WHEN COALESCE(amh.corrective_maintenance_count, 0) > COALESCE(amh.preventive_maintenance_count, 0) * 2 THEN 15 ELSE 0 END))) >= 80 THEN 'excellent'
                    WHEN GREATEST(0, LEAST(100, 100 - (COALESCE(amh.pending_work_orders, 0) * 10) - (CASE WHEN amh.last_maintenance_date < CURRENT_DATE - INTERVAL '180 days' THEN 20 ELSE 0 END) - (CASE WHEN EXTRACT(YEAR FROM AGE(CURRENT_DATE, COALESCE(a.commissioning_date, a.created_at))) > 15 THEN 15 ELSE 0 END) - (CASE WHEN a.status IN ('repair_needed', 'maintenance') THEN 25 ELSE 0 END) - (CASE WHEN COALESCE(amh.corrective_maintenance_count, 0) > COALESCE(amh.preventive_maintenance_count, 0) * 2 THEN 15 ELSE 0 END))) >= 60 THEN 'good'
                    WHEN GREATEST(0, LEAST(100, 100 - (COALESCE(amh.pending_work_orders, 0) * 10) - (CASE WHEN amh.last_maintenance_date < CURRENT_DATE - INTERVAL '180 days' THEN 20 ELSE 0 END) - (CASE WHEN EXTRACT(YEAR FROM AGE(CURRENT_DATE, COALESCE(a.commissioning_date, a.created_at))) > 15 THEN 15 ELSE 0 END) - (CASE WHEN a.status IN ('repair_needed', 'maintenance') THEN 25 ELSE 0 END) - (CASE WHEN COALESCE(amh.corrective_maintenance_count, 0) > COALESCE(amh.preventive_maintenance_count, 0) * 2 THEN 15 ELSE 0 END))) >= 40 THEN 'fair'
                    WHEN GREATEST(0, LEAST(100, 100 - (COALESCE(amh.pending_work_orders, 0) * 10) - (CASE WHEN amh.last_maintenance_date < CURRENT_DATE - INTERVAL '180 days' THEN 20 ELSE 0 END) - (CASE WHEN EXTRACT(YEAR FROM AGE(CURRENT_DATE, COALESCE(a.commissioning_date, a.created_at))) > 15 THEN 15 ELSE 0 END) - (CASE WHEN a.status IN ('repair_needed', 'maintenance') THEN 25 ELSE 0 END) - (CASE WHEN COALESCE(amh.corrective_maintenance_count, 0) > COALESCE(amh.preventive_maintenance_count, 0) * 2 THEN 15 ELSE 0 END))) >= 20 THEN 'poor'
                    ELSE 'critical'
                END as health_category,
                
                -- Risk indicators (based on computed health score)
                CASE 
                    WHEN GREATEST(0, LEAST(100, 100 - (COALESCE(amh.pending_work_orders, 0) * 10) - (CASE WHEN amh.last_maintenance_date < CURRENT_DATE - INTERVAL '180 days' THEN 20 ELSE 0 END) - (CASE WHEN EXTRACT(YEAR FROM AGE(CURRENT_DATE, COALESCE(a.commissioning_date, a.created_at))) > 15 THEN 15 ELSE 0 END) - (CASE WHEN a.status IN ('repair_needed', 'maintenance') THEN 25 ELSE 0 END) - (CASE WHEN COALESCE(amh.corrective_maintenance_count, 0) > COALESCE(amh.preventive_maintenance_count, 0) * 2 THEN 15 ELSE 0 END))) < 40 AND COALESCE(amh.pending_work_orders, 0) > 0 THEN 'critical'
                    WHEN GREATEST(0, LEAST(100, 100 - (COALESCE(amh.pending_work_orders, 0) * 10) - (CASE WHEN amh.last_maintenance_date < CURRENT_DATE - INTERVAL '180 days' THEN 20 ELSE 0 END) - (CASE WHEN EXTRACT(YEAR FROM AGE(CURRENT_DATE, COALESCE(a.commissioning_date, a.created_at))) > 15 THEN 15 ELSE 0 END) - (CASE WHEN a.status IN ('repair_needed', 'maintenance') THEN 25 ELSE 0 END) - (CASE WHEN COALESCE(amh.corrective_maintenance_count, 0) > COALESCE(amh.preventive_maintenance_count, 0) * 2 THEN 15 ELSE 0 END))) < 60 AND COALESCE(amh.pending_work_orders, 0) > 2 THEN 'high'
                    WHEN GREATEST(0, LEAST(100, 100 - (COALESCE(amh.pending_work_orders, 0) * 10) - (CASE WHEN amh.last_maintenance_date < CURRENT_DATE - INTERVAL '180 days' THEN 20 ELSE 0 END) - (CASE WHEN EXTRACT(YEAR FROM AGE(CURRENT_DATE, COALESCE(a.commissioning_date, a.created_at))) > 15 THEN 15 ELSE 0 END) - (CASE WHEN a.status IN ('repair_needed', 'maintenance') THEN 25 ELSE 0 END) - (CASE WHEN COALESCE(amh.corrective_maintenance_count, 0) > COALESCE(amh.preventive_maintenance_count, 0) * 2 THEN 15 ELSE 0 END))) < 70 THEN 'medium'
                    ELSE 'low'
                END as risk_level,
                
                -- Utilization status
                CASE 
                    WHEN a.status = 'operational' AND GREATEST(0, LEAST(100, 100 - (COALESCE(amh.pending_work_orders, 0) * 10) - (CASE WHEN amh.last_maintenance_date < CURRENT_DATE - INTERVAL '180 days' THEN 20 ELSE 0 END) - (CASE WHEN EXTRACT(YEAR FROM AGE(CURRENT_DATE, COALESCE(a.commissioning_date, a.created_at))) > 15 THEN 15 ELSE 0 END) - (CASE WHEN a.status IN ('repair_needed', 'maintenance') THEN 25 ELSE 0 END) - (CASE WHEN COALESCE(amh.corrective_maintenance_count, 0) > COALESCE(amh.preventive_maintenance_count, 0) * 2 THEN 15 ELSE 0 END))) >= 70 THEN 'optimal'
                    WHEN a.status = 'operational' THEN 'suboptimal'
                    WHEN a.status IN ('maintenance', 'repair_needed') THEN 'unavailable'
                    WHEN a.status = 'decommissioned' THEN 'retired'
                    ELSE 'unknown'
                END as utilization_status,
                
                CURRENT_TIMESTAMP as last_updated
                
            FROM operations_core.assets a
            LEFT JOIN operations_core.asset_types at ON a.asset_type_id = at.id
            LEFT JOIN asset_financials af ON a.id = af.asset_id
            LEFT JOIN asset_maintenance_history amh ON a.id = amh.asset_id
            LEFT JOIN asset_expenses ae ON a.id = ae.asset_id
            WHERE a.status != 'decommissioned'
            ORDER BY health_score ASC, amh.pending_work_orders DESC;
        """)
        
        # ====================================================================
        # 5. PROJECT PERFORMANCE - Project metrics with budget tracking
        # ====================================================================
        await conn.execute("""
            CREATE MATERIALIZED VIEW mv_project_performance AS
            WITH project_budgets AS (
                SELECT 
                    b.entity_id as project_id,
                    COUNT(*) as budget_count,
                    SUM(b.total_amount) as total_budget,
                    SUM(b.consumed_amount) as total_consumed,
                    SUM(b.available_amount) as total_available,
                    ROUND(AVG(CASE 
                        WHEN b.total_amount > 0 
                        THEN (b.consumed_amount::NUMERIC / b.total_amount::NUMERIC) * 100 
                        ELSE 0 
                    END), 2) as avg_consumption_pct,
                    MIN(b.start_date) as budget_start_date,
                    MAX(b.end_date) as budget_end_date,
                    json_agg(
                        json_build_object(
                            'budget_code', b.budget_code,
                            'budget_name', b.budget_name,
                            'total', b.total_amount,
                            'consumed', b.consumed_amount,
                            'consumption_pct', ROUND((b.consumed_amount::NUMERIC / NULLIF(b.total_amount, 0)::NUMERIC) * 100, 2)
                        ) ORDER BY b.total_amount DESC
                    ) as budgets
                FROM finance_core.budgets b
                WHERE b.entity_type = 'project' AND b.status IN ('active', 'approved')
                GROUP BY b.entity_id
            ),
            project_assets AS (
                SELECT 
                    a.project_id,
                    COUNT(*) as asset_count,
                    COUNT(*) FILTER (WHERE a.status = 'operational') as operational_count,
                    COUNT(*) FILTER (WHERE a.health_score < 60) as assets_at_risk,
                    ROUND(AVG(a.health_score), 2) as avg_health_score,
                    SUM(a.acquisition_cost) as total_asset_value
                FROM operations_core.assets a
                WHERE a.project_id IS NOT NULL AND a.status != 'decommissioned'
                GROUP BY a.project_id
            ),
            project_work_orders AS (
                SELECT 
                    a.project_id,
                    COUNT(wo.id) as work_order_count,
                    COUNT(*) FILTER (WHERE wo.status = 'completed') as completed_orders,
                    COUNT(*) FILTER (WHERE wo.status IN ('pending', 'in_progress')) as active_orders,
                    COUNT(*) FILTER (WHERE wo.scheduled_start_date < CURRENT_TIMESTAMP AND wo.status NOT IN ('completed', 'cancelled')) as overdue_orders,
                    SUM(COALESCE(wo.labor_cost, 0) + COALESCE(wo.parts_cost, 0)) as total_maintenance_cost
                FROM operations_core.work_orders wo
                JOIN operations_core.assets a ON wo.asset_id = a.id
                WHERE a.project_id IS NOT NULL
                GROUP BY a.project_id
            )
            SELECT 
                pb.project_id,
                pb.budget_count,
                pb.total_budget,
                pb.total_consumed,
                pb.total_available,
                pb.avg_consumption_pct,
                pb.budget_start_date,
                pb.budget_end_date,
                pb.budgets,
                
                -- Time metrics
                CASE 
                    WHEN pb.budget_end_date > pb.budget_start_date 
                    THEN ROUND(
                        ((CURRENT_DATE - pb.budget_start_date)::NUMERIC / 
                         GREATEST(1, (pb.budget_end_date - pb.budget_start_date))::NUMERIC) * 100, 2
                    )
                    ELSE 0 
                END as time_elapsed_pct,
                
                GREATEST(0, pb.budget_end_date - CURRENT_DATE) as days_remaining,
                
                -- Asset metrics
                COALESCE(pa.asset_count, 0) as asset_count,
                COALESCE(pa.operational_count, 0) as operational_assets,
                COALESCE(pa.assets_at_risk, 0) as assets_at_risk,
                COALESCE(pa.avg_health_score, 0) as avg_asset_health,
                COALESCE(pa.total_asset_value, 0) as total_asset_value,
                
                -- Work order metrics
                COALESCE(pwo.work_order_count, 0) as work_order_count,
                COALESCE(pwo.completed_orders, 0) as completed_work_orders,
                COALESCE(pwo.active_orders, 0) as active_work_orders,
                COALESCE(pwo.overdue_orders, 0) as overdue_work_orders,
                COALESCE(pwo.total_maintenance_cost, 0) as total_maintenance_cost,
                
                -- Performance indicators
                CASE 
                    WHEN COALESCE(pwo.work_order_count, 0) > 0 
                    THEN ROUND((COALESCE(pwo.completed_orders, 0)::NUMERIC / pwo.work_order_count::NUMERIC) * 100, 2)
                    ELSE 0
                END as work_order_completion_rate,
                
                CASE 
                    WHEN COALESCE(pa.asset_count, 0) > 0 
                    THEN ROUND((COALESCE(pa.operational_count, 0)::NUMERIC / pa.asset_count::NUMERIC) * 100, 2)
                    ELSE 0
                END as asset_availability_rate,
                
                -- Health status
                CASE 
                    WHEN pb.avg_consumption_pct > 95 OR COALESCE(pa.avg_health_score, 0) < 50 OR COALESCE(pwo.overdue_orders, 0) > 5 THEN 'critical'
                    WHEN pb.avg_consumption_pct > 85 OR COALESCE(pa.avg_health_score, 0) < 60 OR COALESCE(pwo.overdue_orders, 0) > 2 THEN 'warning'
                    WHEN pb.avg_consumption_pct < 50 AND 
                         pb.budget_end_date > pb.budget_start_date AND
                         ((CURRENT_DATE - pb.budget_start_date)::NUMERIC / GREATEST(1, (pb.budget_end_date - pb.budget_start_date))::NUMERIC) * 100 > 60 
                    THEN 'underperforming'
                    ELSE 'healthy'
                END as project_health,
                
                CURRENT_TIMESTAMP as last_updated
                
            FROM project_budgets pb
            LEFT JOIN project_assets pa ON pb.project_id = pa.project_id
            LEFT JOIN project_work_orders pwo ON pb.project_id = pwo.project_id
            ORDER BY pb.avg_consumption_pct DESC;
        """)
        
        # Create indexes on materialized views
        await conn.execute("CREATE INDEX idx_mv_exec_summary_updated ON mv_executive_summary(last_updated);")
        await conn.execute("CREATE INDEX idx_mv_budget_spending_health ON mv_budget_vs_spending(spending_health);")
        await conn.execute("CREATE INDEX idx_mv_budget_spending_risk ON mv_budget_vs_spending(risk_level);")
        await conn.execute("CREATE INDEX idx_mv_maint_backlog_category ON mv_maintenance_backlog(backlog_category);")
        await conn.execute("CREATE INDEX idx_mv_maint_backlog_risk ON mv_maintenance_backlog(risk_level);")
        await conn.execute("CREATE INDEX idx_mv_asset_health_category ON mv_asset_health_overview(health_category);")
        await conn.execute("CREATE INDEX idx_mv_asset_health_risk ON mv_asset_health_overview(risk_level);")
        await conn.execute("CREATE INDEX idx_mv_project_perf_health ON mv_project_performance(project_health);")
        
        logger.info("✅ Dashboard schema initialized: 5 materialized views + 8 indexes")


# ============================================================================
# REFRESH FUNCTIONS
# ============================================================================

async def refresh_all_dashboards(pool: asyncpg.Pool) -> Dict[str, datetime]:
    """
    Refresh all materialized views.
    Returns dict of view names with refresh timestamps.
    """
    views = [
        'mv_executive_summary',
        'mv_budget_vs_spending',
        'mv_maintenance_backlog',
        'mv_asset_health_overview',
        'mv_project_performance'
    ]
    
    refresh_times = {}
    async with pool.acquire() as conn:
        for view in views:
            start_time = datetime.now()
            await conn.execute(f"REFRESH MATERIALIZED VIEW {view};")
            refresh_times[view] = datetime.now()
            logger.info(f"✓ Refreshed {view} in {(refresh_times[view] - start_time).total_seconds():.2f}s")
    
    return refresh_times


async def refresh_dashboard(pool: asyncpg.Pool, dashboard_name: str) -> datetime:
    """
    Refresh a specific materialized view.
    Returns refresh timestamp.
    """
    view_map = {
        'executive': 'mv_executive_summary',
        'budget': 'mv_budget_vs_spending',
        'maintenance': 'mv_maintenance_backlog',
        'assets': 'mv_asset_health_overview',
        'projects': 'mv_project_performance'
    }
    
    view_name = view_map.get(dashboard_name)
    if not view_name:
        raise ValueError(f"Unknown dashboard: {dashboard_name}")
    
    async with pool.acquire() as conn:
        await conn.execute(f"REFRESH MATERIALIZED VIEW {view_name};")
    
    refresh_time = datetime.now()
    logger.info(f"✓ Refreshed {view_name}")
    return refresh_time


# ============================================================================
# QUERY FUNCTIONS
# ============================================================================

async def get_executive_summary(pool: asyncpg.Pool) -> Dict:
    """
    Get executive summary dashboard data.
    Returns top-level KPIs across all domains.
    """
    async with pool.acquire() as conn:
        row = await conn.fetchrow("SELECT * FROM mv_executive_summary;")
        
        if not row:
            return {}
        
        return dict(row)


async def get_budget_vs_spending(
    pool: asyncpg.Pool,
    filters: Optional[Dict] = None
) -> List[Dict]:
    """
    Get budget vs spending analysis.
    
    Filters:
    - budget_type: project/department/activity/program
    - budget_year: int
    - risk_level: critical/high/medium/low
    - spending_health: overspending/warning/on_track/underutilized
    - entity_type: project/department/activity
    - entity_id: int
    """
    filters = filters or {}
    
    query = "SELECT * FROM mv_budget_vs_spending WHERE 1=1"
    params = []
    param_count = 1
    
    if filters.get('budget_type'):
        query += f" AND budget_type = ${param_count}"
        params.append(filters['budget_type'])
        param_count += 1
    
    if filters.get('budget_year'):
        query += f" AND budget_year = ${param_count}"
        params.append(filters['budget_year'])
        param_count += 1
    
    if filters.get('risk_level'):
        query += f" AND risk_level = ${param_count}"
        params.append(filters['risk_level'])
        param_count += 1
    
    if filters.get('spending_health'):
        query += f" AND spending_health = ${param_count}"
        params.append(filters['spending_health'])
        param_count += 1
    
    if filters.get('entity_type'):
        query += f" AND entity_type = ${param_count}"
        params.append(filters['entity_type'])
        param_count += 1
    
    if filters.get('entity_id'):
        query += f" AND entity_id = ${param_count}"
        params.append(filters['entity_id'])
        param_count += 1
    
    query += " ORDER BY risk_level DESC, consumption_pct DESC"
    
    async with pool.acquire() as conn:
        rows = await conn.fetch(query, *params)
        return [dict(row) for row in rows]


async def get_maintenance_backlog(
    pool: asyncpg.Pool,
    filters: Optional[Dict] = None
) -> List[Dict]:
    """
    Get maintenance backlog analysis.
    
    Filters:
    - backlog_category: critical_overdue/overdue/due_soon/upcoming/scheduled
    - risk_level: critical/high/medium/low
    - priority: emergency/urgent/high/normal/low
    - asset_type: str
    - location_id: int
    - min_criticality_score: int (0-100)
    """
    filters = filters or {}
    
    query = "SELECT * FROM mv_maintenance_backlog WHERE 1=1"
    params = []
    param_count = 1
    
    if filters.get('backlog_category'):
        query += f" AND backlog_category = ${param_count}"
        params.append(filters['backlog_category'])
        param_count += 1
    
    if filters.get('risk_level'):
        query += f" AND risk_level = ${param_count}"
        params.append(filters['risk_level'])
        param_count += 1
    
    if filters.get('priority'):
        query += f" AND priority = ${param_count}"
        params.append(filters['priority'])
        param_count += 1
    
    if filters.get('asset_type'):
        query += f" AND asset_type = ${param_count}"
        params.append(filters['asset_type'])
        param_count += 1
    
    if filters.get('location_id'):
        query += f" AND location_id = ${param_count}"
        params.append(filters['location_id'])
        param_count += 1
    
    if filters.get('min_criticality_score'):
        query += f" AND criticality_score >= ${param_count}"
        params.append(filters['min_criticality_score'])
        param_count += 1
    
    query += " ORDER BY criticality_score DESC, scheduled_start_date ASC"
    
    async with pool.acquire() as conn:
        rows = await conn.fetch(query, *params)
        return [dict(row) for row in rows]


async def get_asset_health_overview(
    pool: asyncpg.Pool,
    filters: Optional[Dict] = None
) -> List[Dict]:
    """
    Get asset health overview.
    
    Filters:
    - health_category: excellent/good/fair/poor/critical
    - risk_level: critical/high/medium/low
    - asset_type: str
    - category: str
    - location_id: int
    - min_health_score: int (0-100)
    - max_health_score: int (0-100)
    """
    filters = filters or {}
    
    query = "SELECT * FROM mv_asset_health_overview WHERE 1=1"
    params = []
    param_count = 1
    
    if filters.get('health_category'):
        query += f" AND health_category = ${param_count}"
        params.append(filters['health_category'])
        param_count += 1
    
    if filters.get('risk_level'):
        query += f" AND risk_level = ${param_count}"
        params.append(filters['risk_level'])
        param_count += 1
    
    if filters.get('asset_type'):
        query += f" AND asset_type = ${param_count}"
        params.append(filters['asset_type'])
        param_count += 1
    
    if filters.get('category'):
        query += f" AND category = ${param_count}"
        params.append(filters['category'])
        param_count += 1
    
    if filters.get('location_id'):
        query += f" AND location_id = ${param_count}"
        params.append(filters['location_id'])
        param_count += 1
    
    if filters.get('min_health_score') is not None:
        query += f" AND health_score >= ${param_count}"
        params.append(filters['min_health_score'])
        param_count += 1
    
    if filters.get('max_health_score') is not None:
        query += f" AND health_score <= ${param_count}"
        params.append(filters['max_health_score'])
        param_count += 1
    
    query += " ORDER BY health_score ASC, pending_work_orders DESC"
    
    async with pool.acquire() as conn:
        rows = await conn.fetch(query, *params)
        return [dict(row) for row in rows]


async def get_project_performance(
    pool: asyncpg.Pool,
    filters: Optional[Dict] = None
) -> List[Dict]:
    """
    Get project performance metrics.
    
    Filters:
    - project_health: critical/warning/healthy/underperforming
    - project_id: int
    - min_budget: Decimal
    - min_consumption_pct: float
    """
    filters = filters or {}
    
    query = "SELECT * FROM mv_project_performance WHERE 1=1"
    params = []
    param_count = 1
    
    if filters.get('project_health'):
        query += f" AND project_health = ${param_count}"
        params.append(filters['project_health'])
        param_count += 1
    
    if filters.get('project_id'):
        query += f" AND project_id = ${param_count}"
        params.append(filters['project_id'])
        param_count += 1
    
    if filters.get('min_budget'):
        query += f" AND total_budget >= ${param_count}"
        params.append(filters['min_budget'])
        param_count += 1
    
    if filters.get('min_consumption_pct'):
        query += f" AND avg_consumption_pct >= ${param_count}"
        params.append(filters['min_consumption_pct'])
        param_count += 1
    
    query += " ORDER BY project_health DESC, avg_consumption_pct DESC"
    
    async with pool.acquire() as conn:
        rows = await conn.fetch(query, *params)
        return [dict(row) for row in rows]


# ============================================================================
# ROLE-BASED VIEWS
# ============================================================================

async def get_executive_dashboard(pool: asyncpg.Pool) -> Dict:
    """
    Executive view: High-level KPIs + critical alerts.
    """
    summary = await get_executive_summary(pool)
    
    # Get critical issues
    critical_budgets = await get_budget_vs_spending(pool, {'risk_level': 'critical'})
    critical_maintenance = await get_maintenance_backlog(pool, {'risk_level': 'critical'})
    critical_assets = await get_asset_health_overview(pool, {'risk_level': 'critical'})
    critical_projects = await get_project_performance(pool, {'project_health': 'critical'})
    
    return {
        'summary': summary,
        'critical_alerts': {
            'budgets': critical_budgets[:5],  # Top 5
            'maintenance': critical_maintenance[:5],
            'assets': critical_assets[:5],
            'projects': critical_projects[:5]
        },
        'view_type': 'executive'
    }


async def get_finance_dashboard(pool: asyncpg.Pool, entity_filter: Optional[Dict] = None) -> Dict:
    """
    Finance view: Budget health, spending trends, overspending alerts.
    """
    budgets = await get_budget_vs_spending(pool, entity_filter)
    
    # Categorize budgets
    overspending = [b for b in budgets if b['spending_health'] == 'overspending']
    warning = [b for b in budgets if b['spending_health'] == 'warning']
    on_track = [b for b in budgets if b['spending_health'] == 'on_track']
    underutilized = [b for b in budgets if b['spending_health'] == 'underutilized']
    
    return {
        'summary': {
            'total_budgets': len(budgets),
            'overspending_count': len(overspending),
            'warning_count': len(warning),
            'on_track_count': len(on_track),
            'underutilized_count': len(underutilized)
        },
        'budgets': {
            'overspending': overspending,
            'warning': warning,
            'on_track': on_track[:10],  # Limit to 10
            'underutilized': underutilized
        },
        'view_type': 'finance'
    }


async def get_maintenance_dashboard(pool: asyncpg.Pool, location_filter: Optional[int] = None) -> Dict:
    """
    Maintenance view: Work order backlog, asset health, maintenance priorities.
    """
    filters = {'location_id': location_filter} if location_filter else {}
    
    backlog = await get_maintenance_backlog(pool, filters)
    assets = await get_asset_health_overview(pool, filters)
    
    # Categorize backlog
    critical_overdue = [w for w in backlog if w['backlog_category'] == 'critical_overdue']
    overdue = [w for w in backlog if w['backlog_category'] == 'overdue']
    due_soon = [w for w in backlog if w['backlog_category'] == 'due_soon']
    
    # Asset health breakdown
    critical_assets = [a for a in assets if a['health_category'] == 'critical']
    poor_assets = [a for a in assets if a['health_category'] == 'poor']
    
    return {
        'summary': {
            'total_backlog': len(backlog),
            'critical_overdue': len(critical_overdue),
            'overdue': len(overdue),
            'due_soon': len(due_soon),
            'critical_assets': len(critical_assets),
            'poor_assets': len(poor_assets)
        },
        'backlog': {
            'critical_overdue': critical_overdue,
            'overdue': overdue,
            'due_soon': due_soon[:20]
        },
        'assets_needing_attention': critical_assets + poor_assets,
        'view_type': 'maintenance'
    }


# ============================================================================
# ANALYTICS HELPERS
# ============================================================================

async def get_dashboard_health_color(health_status: str) -> str:
    """
    Return color code for health status (for GIS/frontend).
    """
    colors = {
        'critical': '#FF0000',       # Red
        'high': '#FF6B00',           # Orange-red
        'warning': '#FFA500',        # Orange
        'medium': '#FFD700',         # Yellow
        'low': '#90EE90',            # Light green
        'healthy': '#00FF00',        # Green
        'on_track': '#00FF00',       # Green
        'overspending': '#FF0000',   # Red
        'underutilized': '#ADD8E6',  # Light blue
        'excellent': '#00FF00',      # Green
        'good': '#90EE90',           # Light green
        'fair': '#FFD700',           # Yellow
        'poor': '#FFA500',           # Orange
        'critical': '#FF0000'        # Red
    }
    return colors.get(health_status.lower(), '#808080')  # Gray default
