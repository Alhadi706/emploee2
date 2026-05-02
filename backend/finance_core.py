"""
FINANCE CORE MODULE - PHASE 7.4
=================================

Public-sector financial operations and budget control for:
- Government agencies
- Large infrastructure organizations
- Public utilities

Provides:
- Budget Management: Multi-level budgets, allocations, consumption tracking
- Operational Expenses: Auto-generated from operations, full traceability
- Asset Financial Tracking: Valuation, depreciation, decommission records
- Budget Enforcement: Overspending prevention and alerts

Designed for government accountability and financial transparency.
"""

import asyncpg
import logging
import json
from typing import Dict, List, Optional, Any
from datetime import date, datetime, timedelta
from enum import Enum
from decimal import Decimal

logger = logging.getLogger(__name__)


# ============================================================================
# ENUMS
# ============================================================================

class BudgetType(str, Enum):
    """Budget classification types"""
    PROJECT = "project"
    DEPARTMENT = "department"
    ACTIVITY = "activity"
    PROGRAM = "program"

class BudgetStatus(str, Enum):
    """Budget lifecycle status"""
    DRAFT = "draft"
    APPROVED = "approved"
    ACTIVE = "active"
    CLOSED = "closed"
    CANCELLED = "cancelled"

class AllocationCategory(str, Enum):
    """Budget allocation categories"""
    SALARIES = "salaries"
    OPERATIONS = "operations"
    MAINTENANCE = "maintenance"
    CAPITAL_EXPENDITURE = "capital_expenditure"
    MATERIALS = "materials"
    SERVICES = "services"
    UTILITIES = "utilities"
    TRAINING = "training"

class ExpenseStatus(str, Enum):
    """Expense approval status"""
    DRAFT = "draft"
    APPROVED = "approved"
    POSTED = "posted"
    CANCELLED = "cancelled"

class ExpenseSourceType(str, Enum):
    """Source of expense"""
    WORK_ORDER = "work_order"
    STOCK_MOVEMENT = "stock_movement"
    ASSET_ACQUISITION = "asset_acquisition"
    ASSET_DISPOSAL = "asset_disposal"
    SALARY = "salary"
    MANUAL = "manual"

class ValuationType(str, Enum):
    """Asset valuation types"""
    ACQUISITION = "acquisition"
    REVALUATION = "revaluation"
    DEPRECIATION = "depreciation"
    DECOMMISSION = "decommission"


# ============================================================================
# SCHEMA INITIALIZATION
# ============================================================================

async def init_finance_schema(pool: asyncpg.Pool):
    """Initialize finance_core schema and tables"""
    logger.info("🏦 Initializing finance_core schema...")
    
    async with pool.acquire() as conn:
        # Create schema
        await conn.execute("CREATE SCHEMA IF NOT EXISTS finance_core")
        
        # ====================================================================
        # EXPENSE CATEGORIES (hierarchical)
        # ====================================================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS finance_core.expense_categories (
                id SERIAL PRIMARY KEY,
                category_code VARCHAR(50) UNIQUE NOT NULL,
                category_name VARCHAR(200) NOT NULL,
                category_name_ar VARCHAR(200),
                parent_category_id INTEGER REFERENCES finance_core.expense_categories(id),
                description TEXT,
                is_active BOOLEAN DEFAULT true,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by VARCHAR(100)
            )
        """)
        
        # ====================================================================
        # BUDGETS (multi-level)
        # ====================================================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS finance_core.budgets (
                id SERIAL PRIMARY KEY,
                tenant_id TEXT NOT NULL DEFAULT 'aaaaaaaa-0000-4000-a000-000000000001',
                budget_code VARCHAR(50) UNIQUE NOT NULL,
                budget_name VARCHAR(200) NOT NULL,
                budget_name_ar VARCHAR(200),
                budget_type VARCHAR(50) NOT NULL,  -- project, department, activity, program
                budget_year INTEGER NOT NULL,
                start_date DATE NOT NULL,
                end_date DATE NOT NULL,
                
                -- Entity linking (polymorphic)
                entity_type VARCHAR(50),  -- 'project', 'department', 'activity'
                entity_id INTEGER,
                
                -- Financial amounts
                total_amount DECIMAL(15,2) NOT NULL,
                allocated_amount DECIMAL(15,2) DEFAULT 0,
                consumed_amount DECIMAL(15,2) DEFAULT 0,
                reserved_amount DECIMAL(15,2) DEFAULT 0,
                available_amount DECIMAL(15,2) GENERATED ALWAYS AS 
                    (total_amount - consumed_amount - reserved_amount) STORED,
                
                -- Hierarchical budgets
                parent_budget_id INTEGER REFERENCES finance_core.budgets(id),
                
                status VARCHAR(50) DEFAULT 'draft',  -- draft, approved, active, closed, cancelled
                
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by VARCHAR(100),
                approved_at TIMESTAMP,
                approved_by VARCHAR(100),
                
                CONSTRAINT check_budget_dates CHECK (end_date >= start_date),
                CONSTRAINT check_positive_amounts CHECK (
                    total_amount >= 0 AND 
                    allocated_amount >= 0 AND 
                    consumed_amount >= 0 AND
                    reserved_amount >= 0
                )
            )
        """)

        await conn.execute("""
            ALTER TABLE finance_core.budgets
            ADD COLUMN IF NOT EXISTS tenant_id TEXT NOT NULL DEFAULT 'aaaaaaaa-0000-4000-a000-000000000001'
        """)
        
        # ====================================================================
        # BUDGET ALLOCATIONS (breakdown by category)
        # ====================================================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS finance_core.budget_allocations (
                id SERIAL PRIMARY KEY,
                budget_id INTEGER NOT NULL REFERENCES finance_core.budgets(id) ON DELETE CASCADE,
                allocation_code VARCHAR(50) NOT NULL,
                allocation_name VARCHAR(200) NOT NULL,
                allocation_name_ar VARCHAR(200),
                
                category VARCHAR(100) NOT NULL,  -- salaries, operations, maintenance, etc.
                
                allocated_amount DECIMAL(15,2) NOT NULL,
                consumed_amount DECIMAL(15,2) DEFAULT 0,
                reserved_amount DECIMAL(15,2) DEFAULT 0,
                available_amount DECIMAL(15,2) GENERATED ALWAYS AS 
                    (allocated_amount - consumed_amount - reserved_amount) STORED,
                
                start_date DATE NOT NULL,
                end_date DATE NOT NULL,
                
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by VARCHAR(100),
                
                CONSTRAINT unique_budget_allocation UNIQUE(budget_id, allocation_code),
                CONSTRAINT check_allocation_dates CHECK (end_date >= start_date),
                CONSTRAINT check_positive_allocation CHECK (
                    allocated_amount >= 0 AND 
                    consumed_amount >= 0 AND
                    reserved_amount >= 0
                )
            )
        """)
        
        # ====================================================================
        # EXPENSES (operational expenses with traceability)
        # ====================================================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS finance_core.expenses (
                id SERIAL PRIMARY KEY,
                expense_code VARCHAR(50) UNIQUE NOT NULL,
                
                expense_category_id INTEGER REFERENCES finance_core.expense_categories(id),
                
                amount DECIMAL(15,2) NOT NULL,
                expense_date DATE NOT NULL,
                
                -- Source traceability
                source_type VARCHAR(50),  -- work_order, stock_movement, asset, salary, manual
                source_id INTEGER,
                
                -- Budget linkage
                budget_id INTEGER REFERENCES finance_core.budgets(id),
                allocation_id INTEGER REFERENCES finance_core.budget_allocations(id),
                
                description TEXT NOT NULL,
                notes TEXT,
                
                status VARCHAR(50) DEFAULT 'draft',  -- draft, approved, posted, cancelled
                
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by VARCHAR(100),
                approved_at TIMESTAMP,
                approved_by VARCHAR(100),
                posted_at TIMESTAMP,
                
                CONSTRAINT check_positive_expense CHECK (amount >= 0)
            )
        """)
        
        # ====================================================================
        # BUDGET CONSUMPTION (detailed consumption tracking)
        # ====================================================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS finance_core.budget_consumption (
                id SERIAL PRIMARY KEY,
                budget_id INTEGER NOT NULL REFERENCES finance_core.budgets(id) ON DELETE CASCADE,
                allocation_id INTEGER REFERENCES finance_core.budget_allocations(id) ON DELETE CASCADE,
                
                consumption_date DATE NOT NULL,
                amount DECIMAL(15,2) NOT NULL,
                
                -- Traceability
                expense_id INTEGER REFERENCES finance_core.expenses(id),
                source_type VARCHAR(50),
                source_id INTEGER,
                
                description TEXT NOT NULL,
                notes TEXT,
                
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by VARCHAR(100),
                
                CONSTRAINT check_positive_consumption CHECK (amount >= 0)
            )
        """)
        
        # ====================================================================
        # ASSET VALUATIONS (financial tracking of assets)
        # ====================================================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS finance_core.asset_valuations (
                id SERIAL PRIMARY KEY,
                asset_id INTEGER NOT NULL,  -- FK to operations_core.assets
                
                valuation_date DATE NOT NULL,
                valuation_type VARCHAR(50) NOT NULL,  -- acquisition, revaluation, depreciation, decommission
                
                book_value DECIMAL(15,2) NOT NULL,
                market_value DECIMAL(15,2),
                depreciation_amount DECIMAL(15,2),
                accumulated_depreciation DECIMAL(15,2),
                
                valuation_method VARCHAR(100),
                notes TEXT,
                
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by VARCHAR(100)
            )
        """)
        
        # ====================================================================
        # DECOMMISSION FINANCIAL RECORDS
        # ====================================================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS finance_core.decommission_financial_records (
                id SERIAL PRIMARY KEY,
                asset_id INTEGER NOT NULL,  -- FK to operations_core.assets
                
                decommission_date DATE NOT NULL,
                
                -- Financial summary
                original_cost DECIMAL(15,2) NOT NULL,
                accumulated_depreciation DECIMAL(15,2) DEFAULT 0,
                book_value DECIMAL(15,2) NOT NULL,
                
                -- Disposal details
                disposal_method VARCHAR(100),  -- sale, scrap, donation, etc.
                disposal_proceeds DECIMAL(15,2) DEFAULT 0,
                disposal_costs DECIMAL(15,2) DEFAULT 0,
                gain_loss DECIMAL(15,2) GENERATED ALWAYS AS 
                    (disposal_proceeds - disposal_costs - book_value) STORED,
                
                -- Link to expense if disposal cost incurred
                disposal_expense_id INTEGER REFERENCES finance_core.expenses(id),
                
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by VARCHAR(100)
            )
        """)
        
        # ====================================================================
        # BUDGET TRANSFERS (budget reallocation tracking)
        # ====================================================================
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS finance_core.budget_transfers (
                id SERIAL PRIMARY KEY,
                transfer_code VARCHAR(50) UNIQUE NOT NULL,
                transfer_date DATE NOT NULL,
                
                from_budget_id INTEGER REFERENCES finance_core.budgets(id),
                from_allocation_id INTEGER REFERENCES finance_core.budget_allocations(id),
                
                to_budget_id INTEGER REFERENCES finance_core.budgets(id),
                to_allocation_id INTEGER REFERENCES finance_core.budget_allocations(id),
                
                amount DECIMAL(15,2) NOT NULL,
                
                reason TEXT NOT NULL,
                status VARCHAR(50) DEFAULT 'draft',  -- draft, approved, posted, cancelled
                
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by VARCHAR(100),
                approved_at TIMESTAMP,
                approved_by VARCHAR(100),
                
                CONSTRAINT check_positive_transfer CHECK (amount > 0)
            )
        """)
        
        # ====================================================================
        # INDEXES
        # ====================================================================
        
        # Expense categories
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_expense_categories_code ON finance_core.expense_categories(category_code)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_expense_categories_parent ON finance_core.expense_categories(parent_category_id)")
        
        # Budgets
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_budgets_code ON finance_core.budgets(budget_code)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_budgets_type ON finance_core.budgets(budget_type)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_budgets_year ON finance_core.budgets(budget_year)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_budgets_entity ON finance_core.budgets(entity_type, entity_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_budgets_status ON finance_core.budgets(status)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_budgets_dates ON finance_core.budgets(start_date, end_date)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_budgets_parent ON finance_core.budgets(parent_budget_id)")
        
        # Budget allocations
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_budgets_tenant ON finance_core.budgets(tenant_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_budget_allocations_budget ON finance_core.budget_allocations(budget_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_budget_allocations_category ON finance_core.budget_allocations(category)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_budget_allocations_dates ON finance_core.budget_allocations(start_date, end_date)")
        
        # Expenses
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_expenses_code ON finance_core.expenses(expense_code)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_expenses_category ON finance_core.expenses(expense_category_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_expenses_date ON finance_core.expenses(expense_date)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_expenses_source ON finance_core.expenses(source_type, source_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_expenses_budget ON finance_core.expenses(budget_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_expenses_allocation ON finance_core.expenses(allocation_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_expenses_status ON finance_core.expenses(status)")
        
        # Budget consumption
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_budget_consumption_budget ON finance_core.budget_consumption(budget_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_budget_consumption_allocation ON finance_core.budget_consumption(allocation_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_budget_consumption_expense ON finance_core.budget_consumption(expense_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_budget_consumption_date ON finance_core.budget_consumption(consumption_date)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_budget_consumption_source ON finance_core.budget_consumption(source_type, source_id)")
        
        # Asset valuations
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_asset_valuations_asset ON finance_core.asset_valuations(asset_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_asset_valuations_date ON finance_core.asset_valuations(valuation_date)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_asset_valuations_type ON finance_core.asset_valuations(valuation_type)")
        
        # Decommission records
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_decommission_records_asset ON finance_core.decommission_financial_records(asset_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_decommission_records_date ON finance_core.decommission_financial_records(decommission_date)")
        
        # Budget transfers
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_budget_transfers_code ON finance_core.budget_transfers(transfer_code)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_budget_transfers_from ON finance_core.budget_transfers(from_budget_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_budget_transfers_to ON finance_core.budget_transfers(to_budget_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_budget_transfers_date ON finance_core.budget_transfers(transfer_date)")
        
        logger.info("✅ finance_core schema initialized with 8 tables and 32 indexes")


# ============================================================================
# EXPENSE CATEGORY FUNCTIONS
# ============================================================================

async def create_expense_category(pool: asyncpg.Pool, data: Dict, created_by: str) -> int:
    """Create expense category"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO finance_core.expense_categories 
            (category_code, category_name, category_name_ar, parent_category_id, description, created_by)
            VALUES ($1, $2, $3, $4, $5, $6)
            RETURNING id
        """, data['category_code'], data['category_name'], data.get('category_name_ar'),
            data.get('parent_category_id'), data.get('description'), created_by)
        
        category_id = row['id']
        logger.info(f"✅ Created expense category {data['category_code']} (ID: {category_id})")
        return category_id


async def list_expense_categories(pool: asyncpg.Pool, parent_id: Optional[int] = None) -> List[Dict]:
    """List expense categories"""
    async with pool.acquire() as conn:
        if parent_id is not None:
            rows = await conn.fetch("""
                SELECT * FROM finance_core.expense_categories
                WHERE parent_category_id = $1 AND is_active = true
                ORDER BY category_code
            """, parent_id)
        else:
            rows = await conn.fetch("""
                SELECT ec.*,
                       pc.category_name as parent_category_name
                FROM finance_core.expense_categories ec
                LEFT JOIN finance_core.expense_categories pc ON ec.parent_category_id = pc.id
                WHERE ec.is_active = true
                ORDER BY ec.category_code
            """)
        
        return [dict(row) for row in rows]


# ============================================================================
# BUDGET FUNCTIONS
# ============================================================================

async def generate_budget_code(pool: asyncpg.Pool, budget_type: str, budget_year: int) -> str:
    """Generate unique budget code"""
    prefix_map = {
        'project': 'BUD-PRJ',
        'department': 'BUD-DEPT',
        'activity': 'BUD-ACT',
        'program': 'BUD-PROG'
    }
    
    prefix = prefix_map.get(budget_type, 'BUD')
    
    async with pool.acquire() as conn:
        count = await conn.fetchval("""
            SELECT COUNT(*) FROM finance_core.budgets
            WHERE budget_type = $1 AND budget_year = $2
        """, budget_type, budget_year)
        
        sequence = count + 1
        budget_code = f"{prefix}-{budget_year}-{sequence:05d}"
        
        return budget_code


async def create_budget(pool: asyncpg.Pool, data: Dict, created_by: str) -> int:
    """Create budget"""
    async with pool.acquire() as conn:
        # Generate budget code if not provided
        if 'budget_code' not in data:
            data['budget_code'] = await generate_budget_code(
                pool, data['budget_type'], data['budget_year']
            )
        
        row = await conn.fetchrow("""
            INSERT INTO finance_core.budgets 
            (tenant_id, budget_code, budget_name, budget_name_ar, budget_type, budget_year,
             start_date, end_date, entity_type, entity_id,
             total_amount, parent_budget_id, status, notes, created_by)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15)
            RETURNING id
        """, data.get('tenant_id', 'aaaaaaaa-0000-4000-a000-000000000001'),
            data['budget_code'], data['budget_name'], data.get('budget_name_ar'),
            data['budget_type'], data['budget_year'],
            data['start_date'], data['end_date'],
            data.get('entity_type'), data.get('entity_id'),
            data['total_amount'], data.get('parent_budget_id'),
            data.get('status', 'draft'), data.get('notes'), created_by)
        
        budget_id = row['id']
        logger.info(f"✅ Created budget {data['budget_code']} (ID: {budget_id})")
        return budget_id


async def approve_budget(pool: asyncpg.Pool, budget_id: int, approved_by: str) -> bool:
    """Approve budget and activate it"""
    async with pool.acquire() as conn:
        await conn.execute("""
            UPDATE finance_core.budgets
            SET status = 'approved',
                approved_at = CURRENT_TIMESTAMP,
                approved_by = $1
            WHERE id = $2 AND status = 'draft'
        """, approved_by, budget_id)
        
        logger.info(f"✅ Budget {budget_id} approved by {approved_by}")
        return True


async def get_budget(pool: asyncpg.Pool, budget_id: int) -> Optional[Dict]:
    """Get budget with details"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT b.*,
                   pb.budget_name as parent_budget_name
            FROM finance_core.budgets b
            LEFT JOIN finance_core.budgets pb ON b.parent_budget_id = pb.id
            WHERE b.id = $1
        """, budget_id)
        
        if row:
            return dict(row)
        return None


async def list_budgets(pool: asyncpg.Pool, filters: Optional[Dict] = None) -> List[Dict]:
    """List budgets with optional filters"""
    filters = filters or {}
    
    query = """
        SELECT b.*,
               pb.budget_name as parent_budget_name,
               ROUND((b.consumed_amount / NULLIF(b.total_amount, 0) * 100), 2) as consumption_percentage
        FROM finance_core.budgets b
        LEFT JOIN finance_core.budgets pb ON b.parent_budget_id = pb.id
        WHERE 1=1
    """
    params = []
    param_count = 0

    if 'tenant_id' in filters:
        param_count += 1
        query += f" AND b.tenant_id = ${param_count}"
        params.append(filters['tenant_id'])
    
    if 'budget_type' in filters:
        param_count += 1
        query += f" AND b.budget_type = ${param_count}"
        params.append(filters['budget_type'])
    
    if 'budget_year' in filters:
        param_count += 1
        query += f" AND b.budget_year = ${param_count}"
        params.append(filters['budget_year'])
    
    if 'status' in filters:
        param_count += 1
        query += f" AND b.status = ${param_count}"
        params.append(filters['status'])
    
    if 'entity_type' in filters and 'entity_id' in filters:
        param_count += 1
        query += f" AND b.entity_type = ${param_count}"
        params.append(filters['entity_type'])
        param_count += 1
        query += f" AND b.entity_id = ${param_count}"
        params.append(filters['entity_id'])
    
    query += " ORDER BY b.budget_year DESC, b.budget_code"
    
    async with pool.acquire() as conn:
        rows = await conn.fetch(query, *params)
        return [dict(row) for row in rows]


# ============================================================================
# BUDGET ALLOCATION FUNCTIONS
# ============================================================================

async def create_budget_allocation(pool: asyncpg.Pool, data: Dict, created_by: str) -> int:
    """Create budget allocation"""
    async with pool.acquire() as conn:
        # Check budget available amount
        budget = await get_budget(pool, data['budget_id'])
        if not budget:
            raise ValueError(f"Budget {data['budget_id']} not found")
        
        # Calculate total allocated so far
        total_allocated = await conn.fetchval("""
            SELECT COALESCE(SUM(allocated_amount), 0)
            FROM finance_core.budget_allocations
            WHERE budget_id = $1
        """, data['budget_id'])
        
        # Convert to Decimal for comparison
        total_allocated_decimal = Decimal(str(total_allocated)) if total_allocated else Decimal('0')
        allocated_amount_decimal = Decimal(str(data['allocated_amount']))
        new_total = total_allocated_decimal + allocated_amount_decimal
        budget_total_amount = Decimal(str(budget['total_amount']))
        
        if new_total > budget_total_amount:
            raise ValueError(
                f"Allocation exceeds budget. Available: {budget_total_amount - total_allocated_decimal}, Requested: {allocated_amount_decimal}"
            )
        
        row = await conn.fetchrow("""
            INSERT INTO finance_core.budget_allocations 
            (budget_id, allocation_code, allocation_name, allocation_name_ar,
             category, allocated_amount, start_date, end_date, notes, created_by)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
            RETURNING id
        """, data['budget_id'], data['allocation_code'], data['allocation_name'],
            data.get('allocation_name_ar'), data['category'], data['allocated_amount'],
            data['start_date'], data['end_date'], data.get('notes'), created_by)
        
        # Update budget allocated_amount
        await conn.execute("""
            UPDATE finance_core.budgets
            SET allocated_amount = (
                SELECT COALESCE(SUM(allocated_amount), 0)
                FROM finance_core.budget_allocations
                WHERE budget_id = $1
            )
            WHERE id = $1
        """, data['budget_id'])
        
        allocation_id = row['id']
        logger.info(f"✅ Created budget allocation {data['allocation_code']} (ID: {allocation_id})")
        return allocation_id


async def list_budget_allocations(pool: asyncpg.Pool, budget_id: int) -> List[Dict]:
    """List allocations for a budget"""
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT *,
                   ROUND((consumed_amount / NULLIF(allocated_amount, 0) * 100), 2) as consumption_percentage
            FROM finance_core.budget_allocations
            WHERE budget_id = $1
            ORDER BY allocation_code
        """, budget_id)
        
        return [dict(row) for row in rows]


# ============================================================================
# EXPENSE FUNCTIONS
# ============================================================================

async def generate_expense_code(pool: asyncpg.Pool, expense_date: date) -> str:
    """Generate unique expense code"""
    year = expense_date.year
    
    async with pool.acquire() as conn:
        count = await conn.fetchval("""
            SELECT COUNT(*) FROM finance_core.expenses
            WHERE EXTRACT(YEAR FROM expense_date) = $1
        """, year)
        
        sequence = count + 1
        expense_code = f"EXP-{year}-{sequence:06d}"
        
        return expense_code


async def create_expense(pool: asyncpg.Pool, data: Dict, created_by: str) -> int:
    """Create expense with budget enforcement"""
    async with pool.acquire() as conn:
        async with conn.transaction():
            # Generate expense code if not provided
            if 'expense_code' not in data:
                data['expense_code'] = await generate_expense_code(pool, data['expense_date'])
            
            # Check budget availability if budget specified
            if data.get('budget_id'):
                budget = await get_budget(pool, data['budget_id'])
                if not budget:
                    raise ValueError(f"Budget {data['budget_id']} not found")
                
                if budget['status'] not in ['approved', 'active']:
                    raise ValueError(f"Budget is not active (status: {budget['status']})")
                
                # Check if within budget period
                expense_date = data['expense_date']
                if not (budget['start_date'] <= expense_date <= budget['end_date']):
                    raise ValueError(
                        f"Expense date {expense_date} outside budget period "
                        f"({budget['start_date']} to {budget['end_date']})"
                    )
                
                # Check allocation if specified
                if data.get('allocation_id'):
                    allocation = await conn.fetchrow("""
                        SELECT * FROM finance_core.budget_allocations WHERE id = $1
                    """, data['allocation_id'])
                    
                    if not allocation:
                        raise ValueError(f"Allocation {data['allocation_id']} not found")
                    
                    if allocation['budget_id'] != data['budget_id']:
                        raise ValueError("Allocation does not belong to specified budget")
                    
                    # Check allocation availability (if status is approved)
                    if data.get('status') == 'approved':
                        if allocation['available_amount'] < data['amount']:
                            raise ValueError(
                                f"Insufficient allocation. Available: {allocation['available_amount']}, "
                                f"Requested: {data['amount']}"
                            )
            
            # Create expense
            row = await conn.fetchrow("""
                INSERT INTO finance_core.expenses 
                (expense_code, expense_category_id, amount, expense_date,
                 source_type, source_id, budget_id, allocation_id,
                 description, notes, status, created_by)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
                RETURNING id
            """, data['expense_code'], data.get('expense_category_id'), data['amount'],
                data['expense_date'], data.get('source_type'), data.get('source_id'),
                data.get('budget_id'), data.get('allocation_id'),
                data['description'], data.get('notes'), data.get('status', 'draft'), created_by)
            
            expense_id = row['id']
            logger.info(f"✅ Created expense {data['expense_code']} (ID: {expense_id})")
            return expense_id


async def approve_expense(pool: asyncpg.Pool, expense_id: int, approved_by: str) -> bool:
    """Approve expense and update budget consumption"""
    async with pool.acquire() as conn:
        async with conn.transaction():
            # Get expense details
            expense = await conn.fetchrow("""
                SELECT * FROM finance_core.expenses WHERE id = $1 AND status = 'draft'
            """, expense_id)
            
            if not expense:
                raise ValueError(f"Expense {expense_id} not found or not in draft status")
            
            # Check budget availability
            if expense['budget_id']:
                budget = await get_budget(pool, expense['budget_id'])
                if budget['available_amount'] < expense['amount']:
                    raise ValueError(
                        f"Insufficient budget. Available: {budget['available_amount']}, "
                        f"Required: {expense['amount']}"
                    )
                
                # Check allocation if specified
                if expense['allocation_id']:
                    allocation = await conn.fetchrow("""
                        SELECT * FROM finance_core.budget_allocations WHERE id = $1
                    """, expense['allocation_id'])
                    
                    if allocation['available_amount'] < expense['amount']:
                        raise ValueError(
                            f"Insufficient allocation. Available: {allocation['available_amount']}, "
                            f"Required: {expense['amount']}"
                        )
            
            # Approve expense
            await conn.execute("""
                UPDATE finance_core.expenses
                SET status = 'approved',
                    approved_at = CURRENT_TIMESTAMP,
                    approved_by = $1
                WHERE id = $2
            """, approved_by, expense_id)
            
            # Record budget consumption if budget specified
            if expense['budget_id']:
                await conn.execute("""
                    INSERT INTO finance_core.budget_consumption 
                    (budget_id, allocation_id, consumption_date, amount,
                     expense_id, source_type, source_id, description, created_by)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                """, expense['budget_id'], expense['allocation_id'], expense['expense_date'],
                    expense['amount'], expense_id, expense['source_type'], expense['source_id'],
                    expense['description'], approved_by)
                
                # Update budget consumed_amount
                await conn.execute("""
                    UPDATE finance_core.budgets
                    SET consumed_amount = (
                        SELECT COALESCE(SUM(amount), 0)
                        FROM finance_core.budget_consumption
                        WHERE budget_id = $1
                    )
                    WHERE id = $1
                """, expense['budget_id'])
                
                # Update allocation consumed_amount if allocation specified
                if expense['allocation_id']:
                    await conn.execute("""
                        UPDATE finance_core.budget_allocations
                        SET consumed_amount = (
                            SELECT COALESCE(SUM(amount), 0)
                            FROM finance_core.budget_consumption
                            WHERE allocation_id = $1
                        )
                        WHERE id = $1
                    """, expense['allocation_id'])
            
            logger.info(f"✅ Expense {expense_id} approved and budget updated")
            return True


async def post_expense(pool: asyncpg.Pool, expense_id: int) -> bool:
    """Post expense to accounting (final step)"""
    async with pool.acquire() as conn:
        await conn.execute("""
            UPDATE finance_core.expenses
            SET status = 'posted',
                posted_at = CURRENT_TIMESTAMP
            WHERE id = $1 AND status = 'approved'
        """, expense_id)
        
        logger.info(f"✅ Expense {expense_id} posted")
        return True


async def list_expenses(pool: asyncpg.Pool, filters: Optional[Dict] = None) -> List[Dict]:
    """List expenses with optional filters"""
    filters = filters or {}
    
    query = """
        SELECT e.*,
               ec.category_name as expense_category_name,
               b.budget_name,
               ba.allocation_name
        FROM finance_core.expenses e
        LEFT JOIN finance_core.expense_categories ec ON e.expense_category_id = ec.id
        LEFT JOIN finance_core.budgets b ON e.budget_id = b.id
        LEFT JOIN finance_core.budget_allocations ba ON e.allocation_id = ba.id
        WHERE 1=1
    """
    params = []
    param_count = 0
    
    if 'status' in filters:
        param_count += 1
        query += f" AND e.status = ${param_count}"
        params.append(filters['status'])
    
    if 'budget_id' in filters:
        param_count += 1
        query += f" AND e.budget_id = ${param_count}"
        params.append(filters['budget_id'])
    
    if 'allocation_id' in filters:
        param_count += 1
        query += f" AND e.allocation_id = ${param_count}"
        params.append(filters['allocation_id'])
    
    if 'source_type' in filters:
        param_count += 1
        query += f" AND e.source_type = ${param_count}"
        params.append(filters['source_type'])
    
    if 'from_date' in filters:
        param_count += 1
        query += f" AND e.expense_date >= ${param_count}"
        params.append(filters['from_date'])
    
    if 'to_date' in filters:
        param_count += 1
        query += f" AND e.expense_date <= ${param_count}"
        params.append(filters['to_date'])
    
    query += " ORDER BY e.expense_date DESC, e.expense_code LIMIT 1000"
    
    async with pool.acquire() as conn:
        rows = await conn.fetch(query, *params)
        return [dict(row) for row in rows]


# ============================================================================
# ASSET VALUATION FUNCTIONS
# ============================================================================

async def create_asset_valuation(pool: asyncpg.Pool, data: Dict, created_by: str) -> int:
    """Create asset valuation record"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO finance_core.asset_valuations 
            (asset_id, valuation_date, valuation_type, book_value, market_value,
             depreciation_amount, accumulated_depreciation, valuation_method, notes, created_by)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
            RETURNING id
        """, data['asset_id'], data['valuation_date'], data['valuation_type'],
            data['book_value'], data.get('market_value'),
            data.get('depreciation_amount'), data.get('accumulated_depreciation'),
            data.get('valuation_method'), data.get('notes'), created_by)
        
        valuation_id = row['id']
        logger.info(f"✅ Created asset valuation for asset {data['asset_id']} (ID: {valuation_id})")
        return valuation_id


async def get_asset_current_valuation(pool: asyncpg.Pool, asset_id: int) -> Optional[Dict]:
    """Get most recent asset valuation"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT * FROM finance_core.asset_valuations
            WHERE asset_id = $1
            ORDER BY valuation_date DESC, created_at DESC
            LIMIT 1
        """, asset_id)
        
        if row:
            return dict(row)
        return None


async def list_asset_valuations(pool: asyncpg.Pool, asset_id: int) -> List[Dict]:
    """List all valuations for an asset"""
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT * FROM finance_core.asset_valuations
            WHERE asset_id = $1
            ORDER BY valuation_date DESC
        """, asset_id)
        
        return [dict(row) for row in rows]


# ============================================================================
# DECOMMISSION FINANCIAL FUNCTIONS
# ============================================================================

async def create_decommission_financial_record(pool: asyncpg.Pool, data: Dict, created_by: str) -> int:
    """Create decommission financial record"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO finance_core.decommission_financial_records 
            (asset_id, decommission_date, original_cost, accumulated_depreciation,
             book_value, disposal_method, disposal_proceeds, disposal_costs,
             disposal_expense_id, notes, created_by)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
            RETURNING id
        """, data['asset_id'], data['decommission_date'], data['original_cost'],
            data.get('accumulated_depreciation', 0), data['book_value'],
            data.get('disposal_method'), data.get('disposal_proceeds', 0),
            data.get('disposal_costs', 0), data.get('disposal_expense_id'),
            data.get('notes'), created_by)
        
        record_id = row['id']
        logger.info(f"✅ Created decommission financial record for asset {data['asset_id']} (ID: {record_id})")
        return record_id


async def get_decommission_financial_record(pool: asyncpg.Pool, asset_id: int) -> Optional[Dict]:
    """Get decommission financial record for an asset"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT * FROM finance_core.decommission_financial_records
            WHERE asset_id = $1
        """, asset_id)
        
        if row:
            return dict(row)
        return None


# ============================================================================
# BUDGET TRANSFER FUNCTIONS
# ============================================================================

async def generate_transfer_code(pool: asyncpg.Pool, transfer_date: date) -> str:
    """Generate unique transfer code"""
    year = transfer_date.year
    
    async with pool.acquire() as conn:
        count = await conn.fetchval("""
            SELECT COUNT(*) FROM finance_core.budget_transfers
            WHERE EXTRACT(YEAR FROM transfer_date) = $1
        """, year)
        
        sequence = count + 1
        transfer_code = f"BTFR-{year}-{sequence:05d}"
        
        return transfer_code


async def create_budget_transfer(pool: asyncpg.Pool, data: Dict, created_by: str) -> int:
    """Create budget transfer (reallocation)"""
    async with pool.acquire() as conn:
        # Generate transfer code if not provided
        if 'transfer_code' not in data:
            data['transfer_code'] = await generate_transfer_code(pool, data['transfer_date'])
        
        row = await conn.fetchrow("""
            INSERT INTO finance_core.budget_transfers 
            (transfer_code, transfer_date, from_budget_id, from_allocation_id,
             to_budget_id, to_allocation_id, amount, reason, status, created_by)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
            RETURNING id
        """, data['transfer_code'], data['transfer_date'],
            data.get('from_budget_id'), data.get('from_allocation_id'),
            data.get('to_budget_id'), data.get('to_allocation_id'),
            data['amount'], data['reason'], data.get('status', 'draft'), created_by)
        
        transfer_id = row['id']
        logger.info(f"✅ Created budget transfer {data['transfer_code']} (ID: {transfer_id})")
        return transfer_id


async def approve_budget_transfer(pool: asyncpg.Pool, transfer_id: int, approved_by: str) -> bool:
    """Approve and execute budget transfer"""
    async with pool.acquire() as conn:
        async with conn.transaction():
            # Get transfer details
            transfer = await conn.fetchrow("""
                SELECT * FROM finance_core.budget_transfers
                WHERE id = $1 AND status = 'draft'
            """, transfer_id)
            
            if not transfer:
                raise ValueError(f"Transfer {transfer_id} not found or not in draft status")
            
            # Check source availability
            if transfer['from_allocation_id']:
                allocation = await conn.fetchrow("""
                    SELECT * FROM finance_core.budget_allocations WHERE id = $1
                """, transfer['from_allocation_id'])
                
                if allocation['available_amount'] < transfer['amount']:
                    raise ValueError(
                        f"Insufficient funds in source allocation. Available: {allocation['available_amount']}, "
                        f"Required: {transfer['amount']}"
                    )
                
                # Decrease source allocation
                await conn.execute("""
                    UPDATE finance_core.budget_allocations
                    SET allocated_amount = allocated_amount - $1
                    WHERE id = $2
                """, transfer['amount'], transfer['from_allocation_id'])
            
            elif transfer['from_budget_id']:
                budget = await get_budget(pool, transfer['from_budget_id'])
                if budget['available_amount'] < transfer['amount']:
                    raise ValueError(
                        f"Insufficient funds in source budget. Available: {budget['available_amount']}, "
                        f"Required: {transfer['amount']}"
                    )
                
                # Decrease source budget
                await conn.execute("""
                    UPDATE finance_core.budgets
                    SET total_amount = total_amount - $1
                    WHERE id = $2
                """, transfer['amount'], transfer['from_budget_id'])
            
            # Increase destination
            if transfer['to_allocation_id']:
                await conn.execute("""
                    UPDATE finance_core.budget_allocations
                    SET allocated_amount = allocated_amount + $1
                    WHERE id = $2
                """, transfer['amount'], transfer['to_allocation_id'])
            
            elif transfer['to_budget_id']:
                await conn.execute("""
                    UPDATE finance_core.budgets
                    SET total_amount = total_amount + $1
                    WHERE id = $2
                """, transfer['amount'], transfer['to_budget_id'])
            
            # Approve transfer
            await conn.execute("""
                UPDATE finance_core.budget_transfers
                SET status = 'approved',
                    approved_at = CURRENT_TIMESTAMP,
                    approved_by = $1
                WHERE id = $2
            """, approved_by, transfer_id)
            
            logger.info(f"✅ Budget transfer {transfer_id} approved and executed")
            return True


# ============================================================================
# ANALYTICS & REPORTING FUNCTIONS
# ============================================================================

async def get_budget_summary(pool: asyncpg.Pool, budget_id: int) -> Dict:
    """Get comprehensive budget summary"""
    async with pool.acquire() as conn:
        # Budget details
        budget = await get_budget(pool, budget_id)
        if not budget:
            raise ValueError(f"Budget {budget_id} not found")
        
        # Allocations summary
        allocations = await conn.fetch("""
            SELECT category,
                   COUNT(*) as count,
                   SUM(allocated_amount) as total_allocated,
                   SUM(consumed_amount) as total_consumed,
                   SUM(available_amount) as total_available
            FROM finance_core.budget_allocations
            WHERE budget_id = $1
            GROUP BY category
        """, budget_id)
        
        # Consumption by month
        consumption_by_month = await conn.fetch("""
            SELECT DATE_TRUNC('month', consumption_date) as month,
                   SUM(amount) as total_amount
            FROM finance_core.budget_consumption
            WHERE budget_id = $1
            GROUP BY month
            ORDER BY month
        """, budget_id)
        
        # Top expenses
        top_expenses = await conn.fetch("""
            SELECT e.expense_code, e.description, e.amount, e.expense_date
            FROM finance_core.expenses e
            WHERE e.budget_id = $1 AND e.status IN ('approved', 'posted')
            ORDER BY e.amount DESC
            LIMIT 10
        """, budget_id)
        
        return {
            'budget': budget,
            'allocations_summary': [dict(row) for row in allocations],
            'consumption_by_month': [dict(row) for row in consumption_by_month],
            'top_expenses': [dict(row) for row in top_expenses]
        }


async def get_overspending_alerts(pool: asyncpg.Pool) -> List[Dict]:
    """Get budgets and allocations with overspending warnings"""
    async with pool.acquire() as conn:
        # Budgets over 90% consumed
        budget_alerts = await conn.fetch("""
            SELECT budget_code, budget_name, total_amount, consumed_amount, available_amount,
                   ROUND((consumed_amount / NULLIF(total_amount, 0) * 100), 2) as consumption_percentage
            FROM finance_core.budgets
            WHERE status IN ('approved', 'active')
              AND (consumed_amount / NULLIF(total_amount, 0)) > 0.9
            ORDER BY consumption_percentage DESC
        """)
        
        # Allocations over 90% consumed
        allocation_alerts = await conn.fetch("""
            SELECT ba.allocation_code, ba.allocation_name, ba.allocated_amount,
                   ba.consumed_amount, ba.available_amount,
                   b.budget_code, b.budget_name,
                   ROUND((ba.consumed_amount / NULLIF(ba.allocated_amount, 0) * 100), 2) as consumption_percentage
            FROM finance_core.budget_allocations ba
            JOIN finance_core.budgets b ON ba.budget_id = b.id
            WHERE b.status IN ('approved', 'active')
              AND (ba.consumed_amount / NULLIF(ba.allocated_amount, 0)) > 0.9
            ORDER BY consumption_percentage DESC
        """)
        
        return {
            'budget_alerts': [dict(row) for row in budget_alerts],
            'allocation_alerts': [dict(row) for row in allocation_alerts]
        }


async def get_financial_statistics(pool: asyncpg.Pool, filters: Optional[Dict] = None) -> Dict:
    """Get financial statistics"""
    filters = filters or {}
    
    async with pool.acquire() as conn:
        # Budget statistics
        budget_stats = await conn.fetchrow("""
            SELECT COUNT(*) as total_budgets,
                   COUNT(*) FILTER (WHERE status = 'approved') as approved_budgets,
                   COUNT(*) FILTER (WHERE status = 'active') as active_budgets,
                   SUM(total_amount) as total_budget_amount,
                   SUM(consumed_amount) as total_consumed_amount,
                   SUM(available_amount) as total_available_amount
            FROM finance_core.budgets
            WHERE ($1::INTEGER IS NULL OR budget_year = $1)
        """, filters.get('budget_year'))
        
        # Expense statistics
        expense_stats = await conn.fetchrow("""
            SELECT COUNT(*) as total_expenses,
                   COUNT(*) FILTER (WHERE status = 'approved') as approved_expenses,
                   COUNT(*) FILTER (WHERE status = 'posted') as posted_expenses,
                   SUM(amount) FILTER (WHERE status IN ('approved', 'posted')) as total_expense_amount
            FROM finance_core.expenses
            WHERE ($1::DATE IS NULL OR expense_date >= $1)
              AND ($2::DATE IS NULL OR expense_date <= $2)
        """, filters.get('from_date'), filters.get('to_date'))
        
        # Asset valuation statistics
        asset_stats = await conn.fetchrow("""
            SELECT COUNT(DISTINCT asset_id) as valued_assets,
                   SUM(book_value) as total_book_value
            FROM finance_core.asset_valuations av1
            WHERE valuation_date = (
                SELECT MAX(valuation_date)
                FROM finance_core.asset_valuations av2
                WHERE av2.asset_id = av1.asset_id
            )
        """)
        
        return {
            'budgets': dict(budget_stats) if budget_stats else {},
            'expenses': dict(expense_stats) if expense_stats else {},
            'assets': dict(asset_stats) if asset_stats else {}
        }
