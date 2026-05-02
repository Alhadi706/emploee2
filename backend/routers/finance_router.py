"""
FINANCE ROUTER - PHASE 7.4
============================

REST API endpoints for financial operations and budget control.

Access Control:
- ADMIN: Full access (create budgets, expense categories, approve)
- FINANCE: Manage expenses and budgets
- Standard users: Read-only access
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import date, datetime
from decimal import Decimal

from db import get_pool
from governance import get_current_user
import finance_core
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


# ============================================================================
# ACCESS CONTROL DEPENDENCIES
# ============================================================================

async def require_admin_access(current_user: Dict = Depends(get_current_user)):
    """Require ADMIN role"""
    if current_user['role'] != 'ADMIN':
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user


async def require_finance_access(current_user: Dict = Depends(get_current_user)):
    """Require ADMIN or FINANCE role"""
    if current_user['role'] not in ['ADMIN', 'FINANCE']:
        raise HTTPException(status_code=403, detail="Finance access required")
    return current_user


# ============================================================================
# PYDANTIC MODELS
# ============================================================================

class ExpenseCategoryCreate(BaseModel):
    category_code: str
    category_name: str
    category_name_ar: Optional[str] = None
    parent_category_id: Optional[int] = None
    description: Optional[str] = None


class BudgetCreate(BaseModel):
    budget_name: str
    budget_name_ar: Optional[str] = None
    budget_type: str  # project, department, activity, program
    budget_year: int
    start_date: date
    end_date: date
    entity_type: Optional[str] = None
    entity_id: Optional[int] = None
    total_amount: Decimal
    parent_budget_id: Optional[int] = None
    notes: Optional[str] = None


class BudgetAllocationCreate(BaseModel):
    budget_id: int
    allocation_code: str
    allocation_name: str
    allocation_name_ar: Optional[str] = None
    category: str  # salaries, operations, maintenance, etc.
    allocated_amount: Decimal
    start_date: date
    end_date: date
    notes: Optional[str] = None


class ExpenseCreate(BaseModel):
    expense_category_id: Optional[int] = None
    amount: Decimal
    expense_date: date
    source_type: Optional[str] = None
    source_id: Optional[int] = None
    budget_id: Optional[int] = None
    allocation_id: Optional[int] = None
    description: str
    notes: Optional[str] = None
    status: Optional[str] = "draft"


class AssetValuationCreate(BaseModel):
    asset_id: int
    valuation_date: date
    valuation_type: str  # acquisition, revaluation, depreciation, decommission
    book_value: Decimal
    market_value: Optional[Decimal] = None
    depreciation_amount: Optional[Decimal] = None
    accumulated_depreciation: Optional[Decimal] = None
    valuation_method: Optional[str] = None
    notes: Optional[str] = None


class DecommissionFinancialRecordCreate(BaseModel):
    asset_id: int
    decommission_date: date
    original_cost: Decimal
    accumulated_depreciation: Decimal = Decimal('0')
    book_value: Decimal
    disposal_method: Optional[str] = None
    disposal_proceeds: Decimal = Decimal('0')
    disposal_costs: Decimal = Decimal('0')
    disposal_expense_id: Optional[int] = None
    notes: Optional[str] = None


class BudgetTransferCreate(BaseModel):
    transfer_date: date
    from_budget_id: Optional[int] = None
    from_allocation_id: Optional[int] = None
    to_budget_id: Optional[int] = None
    to_allocation_id: Optional[int] = None
    amount: Decimal
    reason: str


# ============================================================================
# EXPENSE CATEGORY ENDPOINTS
# ============================================================================

@router.post("/expense-categories", dependencies=[Depends(require_admin_access)])
async def create_expense_category_endpoint(
    data: ExpenseCategoryCreate,
    current_user: Dict = Depends(get_current_user)
):
    """Create expense category (ADMIN only)"""
    try:
        pool = await get_pool()
        category_id = await finance_core.create_expense_category(
            pool, data.dict(), current_user['username']
        )
        return {"success": True, "category_id": category_id}
    except Exception as e:
        logger.error(f"Error creating expense category: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/expense-categories")
async def list_expense_categories_endpoint(
    parent_id: Optional[int] = None,
    current_user: Dict = Depends(get_current_user)
):
    """List expense categories"""
    try:
        pool = await get_pool()
        categories = await finance_core.list_expense_categories(pool, parent_id)
        return {"success": True, "categories": categories}
    except Exception as e:
        logger.error(f"Error listing expense categories: {e}")
        raise HTTPException(status_code=400, detail=str(e))


# ============================================================================
# BUDGET ENDPOINTS
# ============================================================================

@router.post("/budgets", dependencies=[Depends(require_finance_access)])
async def create_budget_endpoint(
    data: BudgetCreate,
    current_user: Dict = Depends(get_current_user)
):
    """Create budget (FINANCE access)"""
    try:
        pool = await get_pool()
        payload = data.dict()
        payload['tenant_id'] = current_user.get('tenant_id') or 'aaaaaaaa-0000-4000-a000-000000000001'
        budget_id = await finance_core.create_budget(pool, payload, current_user.get('user_id', 'system'))
        return {"success": True, "budget_id": budget_id}
    except Exception as e:
        logger.error(f"Error creating budget: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/budgets")
async def list_budgets_endpoint(
    budget_type: Optional[str] = None,
    budget_year: Optional[int] = None,
    status: Optional[str] = None,
    entity_type: Optional[str] = None,
    entity_id: Optional[int] = None,
    current_user: Dict = Depends(get_current_user)
):
    """List budgets with filters"""
    try:
        pool = await get_pool()
        filters = {}
        if budget_type:
            filters['budget_type'] = budget_type
        if budget_year:
            filters['budget_year'] = budget_year
        if status:
            filters['status'] = status
        if entity_type and entity_id:
            filters['entity_type'] = entity_type
            filters['entity_id'] = entity_id
        filters['tenant_id'] = current_user.get('tenant_id') or 'aaaaaaaa-0000-4000-a000-000000000001'
        
        budgets = await finance_core.list_budgets(pool, filters)
        return {"success": True, "budgets": budgets}
    except Exception as e:
        logger.error(f"Error listing budgets: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/budgets/{budget_id}")
async def get_budget_endpoint(
    budget_id: int,
    current_user: Dict = Depends(get_current_user)
):
    """Get budget details"""
    try:
        pool = await get_pool()
        budget = await finance_core.get_budget(pool, budget_id)
        if not budget:
            raise HTTPException(status_code=404, detail="Budget not found")
        return {"success": True, "budget": budget}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting budget: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/budgets/{budget_id}/approve", dependencies=[Depends(require_admin_access)])
async def approve_budget_endpoint(
    budget_id: int,
    current_user: Dict = Depends(get_current_user)
):
    """Approve budget (ADMIN only)"""
    try:
        pool = await get_pool()
        await finance_core.approve_budget(pool, budget_id, current_user['username'])
        return {"success": True, "message": "Budget approved"}
    except Exception as e:
        logger.error(f"Error approving budget: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/budgets/{budget_id}/summary")
async def get_budget_summary_endpoint(
    budget_id: int,
    current_user: Dict = Depends(get_current_user)
):
    """Get comprehensive budget summary"""
    try:
        pool = await get_pool()
        summary = await finance_core.get_budget_summary(pool, budget_id)
        return {"success": True, "summary": summary}
    except Exception as e:
        logger.error(f"Error getting budget summary: {e}")
        raise HTTPException(status_code=400, detail=str(e))


# ============================================================================
# BUDGET ALLOCATION ENDPOINTS
# ============================================================================

@router.post("/budget-allocations", dependencies=[Depends(require_finance_access)])
async def create_budget_allocation_endpoint(
    data: BudgetAllocationCreate,
    current_user: Dict = Depends(get_current_user)
):
    """Create budget allocation (FINANCE access)"""
    try:
        pool = await get_pool()
        allocation_id = await finance_core.create_budget_allocation(
            pool, data.dict(), current_user['username']
        )
        return {"success": True, "allocation_id": allocation_id}
    except Exception as e:
        logger.error(f"Error creating budget allocation: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/budgets/{budget_id}/allocations")
async def list_budget_allocations_endpoint(
    budget_id: int,
    current_user: Dict = Depends(get_current_user)
):
    """List allocations for a budget"""
    try:
        pool = await get_pool()
        allocations = await finance_core.list_budget_allocations(pool, budget_id)
        return {"success": True, "allocations": allocations}
    except Exception as e:
        logger.error(f"Error listing budget allocations: {e}")
        raise HTTPException(status_code=400, detail=str(e))


# ============================================================================
# EXPENSE ENDPOINTS
# ============================================================================

@router.post("/expenses", dependencies=[Depends(require_finance_access)])
async def create_expense_endpoint(
    data: ExpenseCreate,
    current_user: Dict = Depends(get_current_user)
):
    """Create expense (FINANCE access)"""
    try:
        pool = await get_pool()
        expense_id = await finance_core.create_expense(
            pool, data.dict(), current_user['username']
        )
        return {"success": True, "expense_id": expense_id}
    except Exception as e:
        logger.error(f"Error creating expense: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/expenses")
async def list_expenses_endpoint(
    status: Optional[str] = None,
    budget_id: Optional[int] = None,
    allocation_id: Optional[int] = None,
    source_type: Optional[str] = None,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    current_user: Dict = Depends(get_current_user)
):
    """List expenses with filters"""
    try:
        pool = await get_pool()
        filters = {}
        if status:
            filters['status'] = status
        if budget_id:
            filters['budget_id'] = budget_id
        if allocation_id:
            filters['allocation_id'] = allocation_id
        if source_type:
            filters['source_type'] = source_type
        if from_date:
            filters['from_date'] = from_date
        if to_date:
            filters['to_date'] = to_date
        
        expenses = await finance_core.list_expenses(pool, filters)
        return {"success": True, "expenses": expenses}
    except Exception as e:
        logger.error(f"Error listing expenses: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/expenses/{expense_id}/approve", dependencies=[Depends(require_finance_access)])
async def approve_expense_endpoint(
    expense_id: int,
    current_user: Dict = Depends(get_current_user)
):
    """Approve expense and update budget (FINANCE access)"""
    try:
        pool = await get_pool()
        await finance_core.approve_expense(pool, expense_id, current_user['username'])
        return {"success": True, "message": "Expense approved and budget updated"}
    except Exception as e:
        logger.error(f"Error approving expense: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/expenses/{expense_id}/post", dependencies=[Depends(require_admin_access)])
async def post_expense_endpoint(
    expense_id: int,
    current_user: Dict = Depends(get_current_user)
):
    """Post expense to accounting (ADMIN only)"""
    try:
        pool = await get_pool()
        await finance_core.post_expense(pool, expense_id)
        return {"success": True, "message": "Expense posted"}
    except Exception as e:
        logger.error(f"Error posting expense: {e}")
        raise HTTPException(status_code=400, detail=str(e))


# ============================================================================
# ASSET VALUATION ENDPOINTS
# ============================================================================

@router.post("/asset-valuations", dependencies=[Depends(require_finance_access)])
async def create_asset_valuation_endpoint(
    data: AssetValuationCreate,
    current_user: Dict = Depends(get_current_user)
):
    """Create asset valuation (FINANCE access)"""
    try:
        pool = await get_pool()
        valuation_id = await finance_core.create_asset_valuation(
            pool, data.dict(), current_user['username']
        )
        return {"success": True, "valuation_id": valuation_id}
    except Exception as e:
        logger.error(f"Error creating asset valuation: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/assets/{asset_id}/current-valuation")
async def get_asset_current_valuation_endpoint(
    asset_id: int,
    current_user: Dict = Depends(get_current_user)
):
    """Get current asset valuation"""
    try:
        pool = await get_pool()
        valuation = await finance_core.get_asset_current_valuation(pool, asset_id)
        return {"success": True, "valuation": valuation}
    except Exception as e:
        logger.error(f"Error getting asset valuation: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/assets/{asset_id}/valuations")
async def list_asset_valuations_endpoint(
    asset_id: int,
    current_user: Dict = Depends(get_current_user)
):
    """List all valuations for an asset"""
    try:
        pool = await get_pool()
        valuations = await finance_core.list_asset_valuations(pool, asset_id)
        return {"success": True, "valuations": valuations}
    except Exception as e:
        logger.error(f"Error listing asset valuations: {e}")
        raise HTTPException(status_code=400, detail=str(e))


# ============================================================================
# DECOMMISSION FINANCIAL ENDPOINTS
# ============================================================================

@router.post("/decommission-financial-records", dependencies=[Depends(require_finance_access)])
async def create_decommission_financial_record_endpoint(
    data: DecommissionFinancialRecordCreate,
    current_user: Dict = Depends(get_current_user)
):
    """Create decommission financial record (FINANCE access)"""
    try:
        pool = await get_pool()
        record_id = await finance_core.create_decommission_financial_record(
            pool, data.dict(), current_user['username']
        )
        return {"success": True, "record_id": record_id}
    except Exception as e:
        logger.error(f"Error creating decommission record: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/assets/{asset_id}/decommission-financial-record")
async def get_decommission_financial_record_endpoint(
    asset_id: int,
    current_user: Dict = Depends(get_current_user)
):
    """Get decommission financial record for an asset"""
    try:
        pool = await get_pool()
        record = await finance_core.get_decommission_financial_record(pool, asset_id)
        return {"success": True, "record": record}
    except Exception as e:
        logger.error(f"Error getting decommission record: {e}")
        raise HTTPException(status_code=400, detail=str(e))


# ============================================================================
# BUDGET TRANSFER ENDPOINTS
# ============================================================================

@router.post("/budget-transfers", dependencies=[Depends(require_finance_access)])
async def create_budget_transfer_endpoint(
    data: BudgetTransferCreate,
    current_user: Dict = Depends(get_current_user)
):
    """Create budget transfer (FINANCE access)"""
    try:
        pool = await get_pool()
        transfer_id = await finance_core.create_budget_transfer(
            pool, data.dict(), current_user['username']
        )
        return {"success": True, "transfer_id": transfer_id}
    except Exception as e:
        logger.error(f"Error creating budget transfer: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/budget-transfers/{transfer_id}/approve", dependencies=[Depends(require_admin_access)])
async def approve_budget_transfer_endpoint(
    transfer_id: int,
    current_user: Dict = Depends(get_current_user)
):
    """Approve and execute budget transfer (ADMIN only)"""
    try:
        pool = await get_pool()
        await finance_core.approve_budget_transfer(pool, transfer_id, current_user['username'])
        return {"success": True, "message": "Budget transfer approved and executed"}
    except Exception as e:
        logger.error(f"Error approving budget transfer: {e}")
        raise HTTPException(status_code=400, detail=str(e))


# ============================================================================
# REPORTING & ANALYTICS ENDPOINTS
# ============================================================================

@router.get("/reports/overspending-alerts")
async def get_overspending_alerts_endpoint(
    current_user: Dict = Depends(get_current_user)
):
    """Get overspending alerts (budgets/allocations over 90% consumed)"""
    try:
        pool = await get_pool()
        alerts = await finance_core.get_overspending_alerts(pool)
        return {"success": True, "alerts": alerts}
    except Exception as e:
        logger.error(f"Error getting overspending alerts: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/statistics")
async def get_financial_statistics_endpoint(
    budget_year: Optional[int] = None,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    current_user: Dict = Depends(get_current_user)
):
    """Get financial statistics"""
    try:
        pool = await get_pool()
        filters = {}
        if budget_year:
            filters['budget_year'] = budget_year
        if from_date:
            filters['from_date'] = from_date
        if to_date:
            filters['to_date'] = to_date
        
        statistics = await finance_core.get_financial_statistics(pool, filters)
        return {"success": True, "statistics": statistics}
    except Exception as e:
        logger.error(f"Error getting financial statistics: {e}")
        raise HTTPException(status_code=400, detail=str(e))


# ============================================================================
# UPDATE & DELETE ENDPOINTS (NEW)
# ============================================================================

@router.put("/budgets/{budget_id}", dependencies=[Depends(require_finance_access)])
async def update_budget_endpoint(
    budget_id: int,
    data: BudgetCreate,
    current_user: Dict = Depends(get_current_user)
):
    """Update budget details (FINANCE access)"""
    try:
        pool = await get_pool()
        async with pool.acquire() as conn:
            # Check if budget exists
            existing = await conn.fetchrow(
                "SELECT id, status FROM finance_core.budgets WHERE id = $1", budget_id
            )
            if not existing:
                raise HTTPException(status_code=404, detail="Budget not found")
            
            # Can't update approved budgets
            if existing['status'] == 'approved':
                raise HTTPException(status_code=400, detail="Cannot update approved budget")
            
            # Update budget
            await conn.execute("""
                UPDATE finance_core.budgets
                SET budget_name = $1, budget_name_ar = $2, budget_type = $3,
                    budget_year = $4, start_date = $5, end_date = $6,
                    entity_type = $7, entity_id = $8, total_amount = $9,
                    parent_budget_id = $10, notes = $11, updated_at = NOW()
                WHERE id = $12
            """, data.budget_name, data.budget_name_ar, data.budget_type,
                data.budget_year, data.start_date, data.end_date,
                data.entity_type, data.entity_id, data.total_amount,
                data.parent_budget_id, data.notes, budget_id)
            
            return {"success": True, "message": "Budget updated"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating budget: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/budgets/{budget_id}", dependencies=[Depends(require_admin_access)])
async def delete_budget_endpoint(
    budget_id: int,
    current_user: Dict = Depends(get_current_user)
):
    """Delete budget (ADMIN only, only if not approved)"""
    try:
        pool = await get_pool()
        async with pool.acquire() as conn:
            # Check if budget exists and status
            existing = await conn.fetchrow(
                "SELECT id, status FROM finance_core.budgets WHERE id = $1", budget_id
            )
            if not existing:
                raise HTTPException(status_code=404, detail="Budget not found")
            
            # Can't delete approved budgets
            if existing['status'] == 'approved':
                raise HTTPException(status_code=400, detail="Cannot delete approved budget")
            
            # Check if has allocations
            has_allocations = await conn.fetchval(
                "SELECT COUNT(*) FROM finance_core.budget_allocations WHERE budget_id = $1", budget_id
            )
            if has_allocations > 0:
                raise HTTPException(status_code=400, detail="Cannot delete budget with allocations")
            
            # Delete budget
            await conn.execute("DELETE FROM finance_core.budgets WHERE id = $1", budget_id)
            
            return {"success": True, "message": "Budget deleted"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting budget: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/expenses/{expense_id}", dependencies=[Depends(require_finance_access)])
async def update_expense_endpoint(
    expense_id: int,
    data: ExpenseCreate,
    current_user: Dict = Depends(get_current_user)
):
    """Update expense details (FINANCE access)"""
    try:
        pool = await get_pool()
        async with pool.acquire() as conn:
            # Check if expense exists
            existing = await conn.fetchrow(
                "SELECT id, status FROM finance_core.expenses WHERE id = $1", expense_id
            )
            if not existing:
                raise HTTPException(status_code=404, detail="Expense not found")
            
            # Can't update posted expenses
            if existing['status'] == 'posted':
                raise HTTPException(status_code=400, detail="Cannot update posted expense")
            
            # Update expense
            await conn.execute("""
                UPDATE finance_core.expenses
                SET expense_category_id = $1, amount = $2, expense_date = $3,
                    source_type = $4, source_id = $5, budget_id = $6,
                    allocation_id = $7, description = $8, notes = $9, updated_at = NOW()
                WHERE id = $10
            """, data.expense_category_id, data.amount, data.expense_date,
                data.source_type, data.source_id, data.budget_id,
                data.allocation_id, data.description, data.notes, expense_id)
            
            return {"success": True, "message": "Expense updated"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating expense: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/expenses/{expense_id}", dependencies=[Depends(require_admin_access)])
async def delete_expense_endpoint(
    expense_id: int,
    current_user: Dict = Depends(get_current_user)
):
    """Delete expense (ADMIN only, only if draft)"""
    try:
        pool = await get_pool()
        async with pool.acquire() as conn:
            # Check if expense exists and status
            existing = await conn.fetchrow(
                "SELECT id, status FROM finance_core.expenses WHERE id = $1", expense_id
            )
            if not existing:
                raise HTTPException(status_code=404, detail="Expense not found")
            
            # Can only delete draft expenses
            if existing['status'] != 'draft':
                raise HTTPException(status_code=400, detail="Can only delete draft expenses")
            
            # Delete expense
            await conn.execute("DELETE FROM finance_core.expenses WHERE id = $1", expense_id)
            
            return {"success": True, "message": "Expense deleted"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting expense: {e}")
        raise HTTPException(status_code=400, detail=str(e))
