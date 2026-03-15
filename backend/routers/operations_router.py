"""
OPERATIONS ROUTER - PHASE 7.3
==============================

REST API for industrial asset, inventory, and maintenance management.

Endpoints cover:
- Asset Management: Types, assets, lifecycle, status tracking
- Inventory Management: Warehouses, items, stock levels, movements
- Maintenance: Teams, work orders, spare parts issuance

Designed for utilities, oil & gas, and large infrastructure organizations.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict
from pydantic import BaseModel, Field
from datetime import date, datetime
from decimal import Decimal
import asyncpg

from db import get_pool
from governance import get_current_user
from operations_core import (
    # Asset Management
    create_asset_type, create_asset, update_asset_status,
    get_asset, list_assets, get_asset_status_history,
    
    # Inventory Management
    create_warehouse, create_item, record_stock_movement,
    get_stock_level, list_stock_levels, list_stock_movements,
    
    # Maintenance Management
    create_maintenance_team, create_work_order, update_work_order_status,
    complete_work_order, issue_spare_parts_to_work_order,
    get_work_order, list_work_orders, get_work_order_status_history,
    get_asset_maintenance_history,
    
    # Enums
    AssetStatus, MovementType, MaintenanceType, WorkOrderStatus, WorkOrderPriority
)


router = APIRouter()


# ============================================================================
# ACCESS CONTROL DEPENDENCIES
# ============================================================================

def require_admin_access(user: dict = Depends(get_current_user)) -> dict:
    """Require ADMIN role"""
    if user.get('role') != 'ADMIN':
        raise HTTPException(status_code=403, detail="Admin access required")
    return user


def require_operations_access(user: dict = Depends(get_current_user)) -> dict:
    """Require operations team access (ADMIN or OPERATIONS role)"""
    if user.get('role') not in ['ADMIN', 'OPERATIONS', 'MAINTENANCE']:
        raise HTTPException(status_code=403, detail="Operations access required")
    return user


# ============================================================================
# PYDANTIC MODELS
# ============================================================================

# Asset Models
class AssetTypeCreate(BaseModel):
    type_code: str
    type_name: str
    type_name_ar: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    expected_lifetime_years: Optional[int] = None
    requires_certification: Optional[bool] = False
    maintenance_interval_days: Optional[int] = None
    is_active: Optional[bool] = True


class AssetCreate(BaseModel):
    asset_code: str
    asset_name: str
    asset_name_ar: Optional[str] = None
    asset_type_id: int
    serial_number: Optional[str] = None
    manufacturer: Optional[str] = None
    model: Optional[str] = None
    manufacture_date: Optional[date] = None
    installation_date: Optional[date] = None
    commissioning_date: Optional[date] = None
    gis_feature_id: Optional[int] = None
    location_description: Optional[str] = None
    latitude: Optional[Decimal] = None
    longitude: Optional[Decimal] = None
    project_id: Optional[int] = None
    status: Optional[str] = "planned"
    parent_asset_id: Optional[int] = None
    acquisition_cost: Optional[Decimal] = None
    current_value: Optional[Decimal] = None
    depreciation_rate: Optional[Decimal] = None
    department_id: Optional[int] = None
    custodian_employee_id: Optional[int] = None
    warranty_expiry_date: Optional[date] = None
    specifications: Optional[Dict] = None
    certifications: Optional[Dict] = None
    notes: Optional[str] = None


class AssetStatusUpdate(BaseModel):
    new_status: str
    reason: str


# Inventory Models
class WarehouseCreate(BaseModel):
    warehouse_code: str
    warehouse_name: str
    warehouse_name_ar: Optional[str] = None
    warehouse_type: Optional[str] = "central"
    location_description: Optional[str] = None
    latitude: Optional[Decimal] = None
    longitude: Optional[Decimal] = None
    department_id: Optional[int] = None
    manager_employee_id: Optional[int] = None
    capacity_sqm: Optional[Decimal] = None
    is_active: Optional[bool] = True


class ItemCreate(BaseModel):
    item_code: str
    item_name: str
    item_name_ar: Optional[str] = None
    category: Optional[str] = None
    subcategory: Optional[str] = None
    unit_of_measure: str
    manufacturer: Optional[str] = None
    manufacturer_part_number: Optional[str] = None
    supplier: Optional[str] = None
    unit_cost: Optional[Decimal] = None
    reorder_level: Optional[int] = None
    reorder_quantity: Optional[int] = None
    lead_time_days: Optional[int] = None
    compatible_asset_types: Optional[List] = None
    requires_special_storage: Optional[bool] = False
    storage_conditions: Optional[str] = None
    shelf_life_days: Optional[int] = None
    is_critical: Optional[bool] = False
    is_hazardous: Optional[bool] = False
    hazard_class: Optional[str] = None
    specifications: Optional[Dict] = None
    notes: Optional[str] = None
    is_active: Optional[bool] = True


class StockMovementCreate(BaseModel):
    movement_type: str  # in/out/transfer/adjustment/return
    item_id: int
    warehouse_id: int
    quantity: Decimal
    unit_cost: Optional[Decimal] = None
    total_cost: Optional[Decimal] = None
    to_warehouse_id: Optional[int] = None  # For transfers
    work_order_id: Optional[int] = None
    project_id: Optional[int] = None
    purchase_order_reference: Optional[str] = None
    reference_document: Optional[str] = None
    notes: Optional[str] = None
    approved_by: Optional[str] = None


# Maintenance Models
class MaintenanceTeamCreate(BaseModel):
    team_code: str
    team_name: str
    team_name_ar: Optional[str] = None
    specialization: Optional[str] = None
    department_id: Optional[int] = None
    team_leader_employee_id: Optional[int] = None
    members: Optional[List] = None
    is_active: Optional[bool] = True


class WorkOrderCreate(BaseModel):
    wo_type: str  # preventive/corrective/emergency/inspection/calibration
    priority: Optional[str] = "normal"
    status: Optional[str] = "draft"
    asset_id: int
    asset_location: Optional[str] = None
    title: str
    description: Optional[str] = None
    failure_description: Optional[str] = None
    scheduled_start_date: Optional[datetime] = None
    scheduled_end_date: Optional[datetime] = None
    assigned_team_id: Optional[int] = None
    assigned_to_employee_id: Optional[int] = None
    estimated_hours: Optional[Decimal] = None
    requires_spare_parts: Optional[bool] = False
    spare_parts_requested: Optional[List] = None
    project_id: Optional[int] = None
    parent_wo_id: Optional[int] = None


class WorkOrderStatusUpdate(BaseModel):
    new_status: str
    reason: str


class WorkOrderCompletion(BaseModel):
    actual_start_date: Optional[datetime] = None
    actual_end_date: Optional[datetime] = None
    actual_hours: Optional[Decimal] = None
    work_performed: Optional[str] = None
    root_cause_analysis: Optional[str] = None
    labor_cost: Optional[Decimal] = None
    parts_cost: Optional[Decimal] = None
    total_cost: Optional[Decimal] = None
    completion_notes: Optional[str] = None


class SparePartIssuance(BaseModel):
    parts: List[Dict]  # [{item_id, quantity, warehouse_id}]


# ============================================================================
# ASSET MANAGEMENT ENDPOINTS
# ============================================================================

@router.post("/asset-types", response_model=dict, tags=["Asset Management"])
async def create_asset_type_endpoint(
    data: AssetTypeCreate,
    user: dict = Depends(require_admin_access),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """Create new asset type (ADMIN only)"""
    asset_type_id = await create_asset_type(pool, data.dict(), user['user_id'])
    return {"success": True, "asset_type_id": asset_type_id}


@router.get("/asset-types", response_model=List[dict], tags=["Asset Management"])
async def list_asset_types_endpoint(
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """List all asset types"""
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT * FROM operations_core.asset_types WHERE is_active = TRUE ORDER BY type_code")
        return [dict(row) for row in rows]


@router.post("/assets", response_model=dict, tags=["Asset Management"])
async def create_asset_endpoint(
    data: AssetCreate,
    user: dict = Depends(require_operations_access),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """Create new asset"""
    asset_id = await create_asset(pool, data.dict(), user['user_id'])
    return {"success": True, "asset_id": asset_id}


@router.get("/assets", response_model=List[dict], tags=["Asset Management"])
async def list_assets_endpoint(
    status: Optional[str] = Query(None),
    asset_type_id: Optional[int] = Query(None),
    department_id: Optional[int] = Query(None),
    project_id: Optional[int] = Query(None),
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """List assets with filters"""
    filters = {}
    if status:
        filters['status'] = status
    if asset_type_id:
        filters['asset_type_id'] = asset_type_id
    if department_id:
        filters['department_id'] = department_id
    if project_id:
        filters['project_id'] = project_id
    
    assets = await list_assets(pool, filters)
    return assets


@router.get("/assets/{asset_id}", response_model=dict, tags=["Asset Management"])
async def get_asset_endpoint(
    asset_id: int,
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """Get asset details"""
    asset = await get_asset(pool, asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    return asset


@router.post("/assets/{asset_id}/status", response_model=dict, tags=["Asset Management"])
async def update_asset_status_endpoint(
    asset_id: int,
    data: AssetStatusUpdate,
    user: dict = Depends(require_operations_access),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """Update asset status"""
    success = await update_asset_status(pool, asset_id, data.new_status, data.reason, user['user_id'])
    return {"success": success, "message": f"Asset status updated to {data.new_status}"}


@router.get("/assets/{asset_id}/status-history", response_model=List[dict], tags=["Asset Management"])
async def get_asset_status_history_endpoint(
    asset_id: int,
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """Get asset status change history"""
    history = await get_asset_status_history(pool, asset_id)
    return history


@router.get("/assets/{asset_id}/maintenance-history", response_model=List[dict], tags=["Asset Management"])
async def get_asset_maintenance_history_endpoint(
    asset_id: int,
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """Get maintenance history for asset"""
    history = await get_asset_maintenance_history(pool, asset_id)
    return history


# ============================================================================
# INVENTORY MANAGEMENT ENDPOINTS
# ============================================================================

@router.post("/warehouses", response_model=dict, tags=["Inventory Management"])
async def create_warehouse_endpoint(
    data: WarehouseCreate,
    user: dict = Depends(require_admin_access),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """Create new warehouse (ADMIN only)"""
    warehouse_id = await create_warehouse(pool, data.dict(), user['user_id'])
    return {"success": True, "warehouse_id": warehouse_id}


@router.get("/warehouses", response_model=List[dict], tags=["Inventory Management"])
async def list_warehouses_endpoint(
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """List all warehouses"""
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT * FROM operations_core.warehouses WHERE is_active = TRUE ORDER BY warehouse_code")
        return [dict(row) for row in rows]


@router.post("/items", response_model=dict, tags=["Inventory Management"])
async def create_item_endpoint(
    data: ItemCreate,
    user: dict = Depends(require_operations_access),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """Create new inventory item"""
    item_id = await create_item(pool, data.dict(), user['user_id'])
    return {"success": True, "item_id": item_id}


@router.get("/items", response_model=List[dict], tags=["Inventory Management"])
async def list_items_endpoint(
    category: Optional[str] = Query(None),
    critical_only: Optional[bool] = Query(False),
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """List inventory items"""
    query = "SELECT * FROM operations_core.items WHERE is_active = TRUE"
    params = []
    
    if category:
        params.append(category)
        query += f" AND category = ${len(params)}"
    
    if critical_only:
        query += " AND is_critical = TRUE"
    
    query += " ORDER BY item_code"
    
    async with pool.acquire() as conn:
        rows = await conn.fetch(query, *params)
        return [dict(row) for row in rows]


@router.post("/stock-movements", response_model=dict, tags=["Inventory Management"])
async def record_stock_movement_endpoint(
    data: StockMovementCreate,
    user: dict = Depends(require_operations_access),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """Record stock movement (in/out/transfer/adjustment/return)"""
    movement_id = await record_stock_movement(pool, data.dict(), user['user_id'])
    return {"success": True, "movement_id": movement_id}


@router.get("/stock-levels", response_model=List[dict], tags=["Inventory Management"])
async def list_stock_levels_endpoint(
    warehouse_id: Optional[int] = Query(None),
    item_id: Optional[int] = Query(None),
    below_reorder: Optional[bool] = Query(False),
    critical_only: Optional[bool] = Query(False),
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """List stock levels with filters"""
    filters = {}
    if warehouse_id:
        filters['warehouse_id'] = warehouse_id
    if item_id:
        filters['item_id'] = item_id
    if below_reorder:
        filters['below_reorder'] = True
    if critical_only:
        filters['critical_only'] = True
    
    stock_levels = await list_stock_levels(pool, filters)
    return stock_levels


@router.get("/stock-movements", response_model=List[dict], tags=["Inventory Management"])
async def list_stock_movements_endpoint(
    item_id: Optional[int] = Query(None),
    warehouse_id: Optional[int] = Query(None),
    movement_type: Optional[str] = Query(None),
    work_order_id: Optional[int] = Query(None),
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """List stock movements with filters"""
    filters = {}
    if item_id:
        filters['item_id'] = item_id
    if warehouse_id:
        filters['warehouse_id'] = warehouse_id
    if movement_type:
        filters['movement_type'] = movement_type
    if work_order_id:
        filters['work_order_id'] = work_order_id
    
    movements = await list_stock_movements(pool, filters)
    return movements


# ============================================================================
# MAINTENANCE MANAGEMENT ENDPOINTS
# ============================================================================

@router.post("/maintenance-teams", response_model=dict, tags=["Maintenance Management"])
async def create_maintenance_team_endpoint(
    data: MaintenanceTeamCreate,
    user: dict = Depends(require_admin_access),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """Create maintenance team (ADMIN only)"""
    team_id = await create_maintenance_team(pool, data.dict(), user['user_id'])
    return {"success": True, "team_id": team_id}


@router.get("/maintenance-teams", response_model=List[dict], tags=["Maintenance Management"])
async def list_maintenance_teams_endpoint(
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """List all maintenance teams"""
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT * FROM operations_core.maintenance_teams WHERE is_active = TRUE ORDER BY team_code")
        return [dict(row) for row in rows]


@router.post("/work-orders", response_model=dict, tags=["Maintenance Management"])
async def create_work_order_endpoint(
    data: WorkOrderCreate,
    user: dict = Depends(require_operations_access),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """Create maintenance work order"""
    wo_id = await create_work_order(pool, data.dict(), user['user_id'])
    wo = await get_work_order(pool, wo_id)
    return {"success": True, "work_order_id": wo_id, "wo_number": wo['wo_number']}


@router.get("/work-orders", response_model=List[dict], tags=["Maintenance Management"])
async def list_work_orders_endpoint(
    status: Optional[str] = Query(None),
    wo_type: Optional[str] = Query(None),
    asset_id: Optional[int] = Query(None),
    assigned_team_id: Optional[int] = Query(None),
    priority: Optional[str] = Query(None),
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """List work orders with filters"""
    filters = {}
    if status:
        filters['status'] = status
    if wo_type:
        filters['wo_type'] = wo_type
    if asset_id:
        filters['asset_id'] = asset_id
    if assigned_team_id:
        filters['assigned_team_id'] = assigned_team_id
    if priority:
        filters['priority'] = priority
    
    work_orders = await list_work_orders(pool, filters)
    return work_orders


@router.get("/work-orders/{wo_id}", response_model=dict, tags=["Maintenance Management"])
async def get_work_order_endpoint(
    wo_id: int,
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """Get work order details"""
    wo = await get_work_order(pool, wo_id)
    if not wo:
        raise HTTPException(status_code=404, detail="Work order not found")
    return wo


@router.post("/work-orders/{wo_id}/status", response_model=dict, tags=["Maintenance Management"])
async def update_work_order_status_endpoint(
    wo_id: int,
    data: WorkOrderStatusUpdate,
    user: dict = Depends(require_operations_access),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """Update work order status"""
    success = await update_work_order_status(pool, wo_id, data.new_status, data.reason, user['user_id'])
    return {"success": success, "message": f"Work order status updated to {data.new_status}"}


@router.post("/work-orders/{wo_id}/complete", response_model=dict, tags=["Maintenance Management"])
async def complete_work_order_endpoint(
    wo_id: int,
    data: WorkOrderCompletion,
    user: dict = Depends(require_operations_access),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """Complete work order with execution details"""
    success = await complete_work_order(pool, wo_id, data.dict(), user['user_id'])
    return {"success": success, "message": "Work order completed"}


@router.post("/work-orders/{wo_id}/issue-parts", response_model=dict, tags=["Maintenance Management"])
async def issue_spare_parts_endpoint(
    wo_id: int,
    data: SparePartIssuance,
    user: dict = Depends(require_operations_access),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """Issue spare parts to work order"""
    movement_ids = await issue_spare_parts_to_work_order(pool, wo_id, data.parts, user['user_id'])
    return {"success": True, "movement_ids": movement_ids, "parts_issued": len(data.parts)}


@router.get("/work-orders/{wo_id}/status-history", response_model=List[dict], tags=["Maintenance Management"])
async def get_work_order_status_history_endpoint(
    wo_id: int,
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """Get work order status change history"""
    history = await get_work_order_status_history(pool, wo_id)
    return history


# ============================================================================
# STATISTICS & DASHBOARD ENDPOINTS
# ============================================================================

@router.get("/statistics", response_model=dict, tags=["Statistics"])
async def get_operations_statistics_endpoint(
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """Get operations statistics and KPIs"""
    async with pool.acquire() as conn:
        # Asset statistics
        asset_stats = await conn.fetchrow("""
            SELECT 
                COUNT(*) as total_assets,
                COUNT(*) FILTER (WHERE status = 'operational') as operational,
                COUNT(*) FILTER (WHERE status = 'under_maintenance') as under_maintenance,
                COUNT(*) FILTER (WHERE status = 'faulty') as faulty,
                COUNT(*) FILTER (WHERE status = 'decommissioned') as decommissioned
            FROM operations_core.assets
        """)
        
        # Work order statistics
        wo_stats = await conn.fetchrow("""
            SELECT 
                COUNT(*) as total_work_orders,
                COUNT(*) FILTER (WHERE status = 'draft') as draft,
                COUNT(*) FILTER (WHERE status = 'planned') as planned,
                COUNT(*) FILTER (WHERE status = 'assigned') as assigned,
                COUNT(*) FILTER (WHERE status = 'in_progress') as in_progress,
                COUNT(*) FILTER (WHERE status = 'pending_parts') as pending_parts,
                COUNT(*) FILTER (WHERE status = 'completed') as completed,
                COUNT(*) FILTER (WHERE priority = 'critical') as critical_priority
            FROM operations_core.work_orders
        """)
        
        # Inventory statistics
        inventory_stats = await conn.fetchrow("""
            SELECT 
                COUNT(DISTINCT i.id) as total_items,
                COUNT(DISTINCT i.id) FILTER (WHERE i.is_critical = TRUE) as critical_items,
                COUNT(*) FILTER (WHERE sl.quantity_available < i.reorder_level) as below_reorder
            FROM operations_core.items i
            LEFT JOIN operations_core.stock_levels sl ON i.id = sl.item_id
            WHERE i.is_active = TRUE
        """)
        
        # Warehouse count
        warehouse_count = await conn.fetchval("""
            SELECT COUNT(*) FROM operations_core.warehouses WHERE is_active = TRUE
        """)
        
        # Team count
        team_count = await conn.fetchval("""
            SELECT COUNT(*) FROM operations_core.maintenance_teams WHERE is_active = TRUE
        """)
        
        return {
            "assets": dict(asset_stats),
            "work_orders": dict(wo_stats),
            "inventory": dict(inventory_stats),
            "warehouses": warehouse_count,
            "maintenance_teams": team_count
        }


@router.get("/dashboard/alerts", response_model=dict, tags=["Statistics"])
async def get_operations_alerts_endpoint(
    user: dict = Depends(get_current_user),
    pool: asyncpg.Pool = Depends(get_pool)
):
    """Get operational alerts (critical work orders, low stock, overdue maintenance)"""
    async with pool.acquire() as conn:
        # Critical work orders
        critical_wo = await conn.fetch("""
            SELECT wo_number, title, asset_id, scheduled_start_date
            FROM operations_core.work_orders
            WHERE priority = 'critical' AND status NOT IN ('completed', 'cancelled')
            ORDER BY scheduled_start_date
            LIMIT 10
        """)
        
        # Low stock items
        low_stock = await conn.fetch("""
            SELECT i.item_code, i.item_name, i.is_critical,
                   sl.warehouse_id, sl.quantity_available, i.reorder_level
            FROM operations_core.stock_levels sl
            JOIN operations_core.items i ON sl.item_id = i.id
            WHERE sl.quantity_available < i.reorder_level AND i.is_active = TRUE
            ORDER BY i.is_critical DESC, sl.quantity_available ASC
            LIMIT 20
        """)
        
        # Overdue maintenance
        overdue_maint = await conn.fetch("""
            SELECT asset_code, asset_name, next_maintenance_date, status
            FROM operations_core.assets
            WHERE next_maintenance_date < CURRENT_DATE 
              AND status = 'operational'
            ORDER BY next_maintenance_date
            LIMIT 10
        """)
        
        return {
            "critical_work_orders": [dict(row) for row in critical_wo],
            "low_stock_items": [dict(row) for row in low_stock],
            "overdue_maintenance": [dict(row) for row in overdue_maint]
        }
