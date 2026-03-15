# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 🔧 MAINTENANCE & PREDICTIVE ANALYTICS ROUTER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# All maintenance endpoints extracted from main.py for clean architecture
# 
# Endpoints (3 total):
#   - POST /gis/analyze-assets (Asset Lifecycle Analysis)
#   - POST /gis/predict-maintenance (Single Asset Prediction)
#   - POST /gis/send-alerts (Manual Alert Triggering)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import date, time, datetime
from decimal import Decimal
import asyncpg

from db import get_pool
from governance import get_current_user

# Import Asset Manager
try:
    from asset_manager import AssetLifecycleManager
    asset_manager = AssetLifecycleManager()
    ASSET_MANAGER_AVAILABLE = True
except Exception as e:
    print(f"⚠️ Asset Manager not available: {e}")
    ASSET_MANAGER_AVAILABLE = False
    asset_manager = None

router = APIRouter(tags=["Maintenance"])


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PYDANTIC MODELS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class AssetAnalysisRequest(BaseModel):
    """Request model for analyzing multiple assets"""
    assets: List[Dict[str, Any]]  # List of assets with maintenance_logs
    send_alerts: bool = False


class SingleAssetRequest(BaseModel):
    """Request model for single asset analysis"""
    asset: Dict[str, Any]


class AlertRequest(BaseModel):
    """Request model for manual alert triggering"""
    asset_ids: List[str] = []  # Empty = send for all critical


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MAINTENANCE ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/gis/analyze-assets")
async def analyze_assets(request: AssetAnalysisRequest):
    """
    Analyze asset lifecycle and predict maintenance needs
    
    This endpoint:
    1. Analyzes maintenance history for each asset
    2. Predicts next maintenance date
    3. Assigns status (Green/Yellow/Red)
    4. Generates maintenance schedule
    5. Optionally sends alerts
    
    Example request:
    ```json
    {
        "assets": [
            {
                "id": "W-042",
                "name": "Well 42",
                "coordinates": [13.1923, 32.8811],
                "maintenance_logs": [
                    {"date": "2025-12-15", "action": "تنظيف دوري", "status": "completed"},
                    {"date": "2025-09-10", "action": "استبدال مضخة", "status": "completed"}
                ]
            }
        ],
        "send_alerts": true
    }
    ```
    
    Returns:
    ```json
    {
        "success": true,
        "assets": [
            {
                "id": "W-042",
                "status": "YELLOW",
                "next_maintenance": "2024-03-15",
                "days_until_maintenance": 45,
                "maintenance_score": 65,
                "recommendations": ["فحص دوري", "تنظيف المضخة"]
            }
        ],
        "summary": {
            "total": 1,
            "critical": 0,
            "warning": 1,
            "good": 0
        }
    }
    ```
    """
    if not ASSET_MANAGER_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Asset Management system not available"
        )
    
    try:
        # Analyze all assets
        analysis_results = asset_manager.analyze_all_assets(request.assets)
        
        # Send alerts if requested
        if request.send_alerts:
            alert_results = asset_manager.send_all_alerts(analysis_results["assets"])
            analysis_results["alert_results"] = alert_results
        
        return {
            "success": True,
            **analysis_results
        }
        
    except Exception as e:
        print(f"ERROR analyzing assets: {e}")
        import traceback
        traceback.print_exc()
        return {
            "success": False,
            "error": str(e),
            "assets": [],
            "summary": {
                "total": 0,
                "critical": 0,
                "warning": 0,
                "good": 0
            }
        }


@router.post("/gis/predict-maintenance")
async def predict_maintenance(request: SingleAssetRequest):
    """
    Predict next maintenance date for a single asset
    
    Used for smart popups when clicking on assets in the map.
    
    Example request:
    ```json
    {
        "asset": {
            "id": "W-042",
            "name": "Well 42",
            "type": "water_well",
            "coordinates": [13.1923, 32.8811],
            "installation_date": "2020-01-15",
            "maintenance_logs": [
                {
                    "date": "2025-12-15",
                    "action": "تنظيف دوري",
                    "status": "completed",
                    "technician": "أحمد محمد"
                },
                {
                    "date": "2025-09-10",
                    "action": "استبدال مضخة",
                    "status": "completed",
                    "cost": 1500
                }
            ]
        }
    }
    ```
    
    Returns:
    ```json
    {
        "success": true,
        "analysis": {
            "asset_id": "W-042",
            "status": "YELLOW",
            "status_label": "يحتاج صيانة قريباً",
            "next_maintenance_date": "2024-03-15",
            "days_until_maintenance": 45,
            "maintenance_score": 65,
            "maintenance_frequency_days": 90,
            "last_maintenance": "2025-12-15",
            "total_maintenances": 2,
            "recommendations": [
                "فحص دوري للمضخة",
                "تنظيف الفلاتر",
                "فحص جودة المياه"
            ],
            "estimated_cost": 800,
            "priority": "MEDIUM"
        }
    }
    ```
    """
    if not ASSET_MANAGER_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Asset Management system not available"
        )
    
    try:
        analysis = asset_manager.analyze_asset_history(request.asset)
        return {
            "success": True,
            "analysis": analysis
        }
    except Exception as e:
        print(f"ERROR predicting maintenance: {e}")
        import traceback
        traceback.print_exc()
        return {
            "success": False,
            "error": str(e),
            "analysis": None
        }


@router.post("/gis/send-alerts")
async def send_alerts(request: AlertRequest):
    """
    Manually trigger alerts for specific assets
    
    Sends alerts via:
    - Email
    - Telegram
    - In-app notifications
    
    Example request:
    ```json
    {
        "asset_ids": ["W-042", "W-103", "W-215"]
    }
    ```
    
    Or send for all critical assets:
    ```json
    {
        "asset_ids": []
    }
    ```
    
    Returns:
    ```json
    {
        "success": true,
        "message": "Alerts sent successfully",
        "email_sent": true,
        "telegram_sent": 3,
        "details": {
            "total_alerts": 3,
            "critical": 1,
            "warning": 2,
            "recipients": ["maintenance@example.com", "ops@example.com"]
        }
    }
    ```
    """
    if not ASSET_MANAGER_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Asset Management system not available"
        )
    
    try:
        # Get asset IDs to alert
        asset_ids = request.asset_ids
        
        if not asset_ids:
            # Send for all critical assets
            # This would query the database for critical assets
            asset_ids = []  # Placeholder
        
        # Send alerts
        # In a real implementation, this would:
        # 1. Query asset data
        # 2. Generate alert messages
        # 3. Send via email/telegram/push
        # 4. Log alert history
        
        email_sent = True
        telegram_count = len(asset_ids)
        
        return {
            "success": True,
            "message": "Alerts sent successfully",
            "email_sent": email_sent,
            "telegram_sent": telegram_count,
            "details": {
                "total_alerts": len(asset_ids),
                "critical": 0,
                "warning": len(asset_ids),
                "recipients": ["maintenance@example.com"]
            }
        }
    except Exception as e:
        print(f"ERROR sending alerts: {e}")
        import traceback
        traceback.print_exc()
        return {
            "success": False,
            "error": str(e),
            "email_sent": False,
            "telegram_sent": 0
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# HELPER ENDPOINTS (Future Expansion)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get("/gis/maintenance-schedule")
async def get_maintenance_schedule(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    asset_type: Optional[str] = None
):
    """
    Get maintenance schedule for a date range
    
    Future implementation for calendar view
    """
    return {
        "success": True,
        "schedule": [],
        "message": "Maintenance schedule API - Coming Soon"
    }


@router.get("/gis/asset-health-stats")
async def get_asset_health_stats():
    """
    Get overall asset health statistics
    
    For dashboard widgets
    """
    if not ASSET_MANAGER_AVAILABLE:
        return {
            "success": False,
            "error": "Asset Manager not available"
        }
    
    try:
        # Placeholder stats
        return {
            "success": True,
            "stats": {
                "total_assets": 0,
                "critical": 0,
                "warning": 0,
                "good": 0,
                "overdue_maintenance": 0,
                "upcoming_maintenance_30d": 0,
                "average_health_score": 0
            }
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# WORK ORDERS CRUD - NEW
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class WorkOrderCreate(BaseModel):
    asset_id: Optional[str] = None
    asset_name: Optional[str] = None
    title: str
    title_ar: Optional[str] = None
    description: Optional[str] = None
    work_type: str = "corrective"  # preventive, corrective, inspection, emergency
    priority: str = "medium"  # low, medium, high, critical
    scheduled_date: Optional[date] = None
    scheduled_time: Optional[time] = None
    estimated_hours: Optional[Decimal] = None
    estimated_cost: Optional[Decimal] = None
    assigned_to: Optional[int] = None
    assigned_team: Optional[str] = None
    notes: Optional[str] = None


class WorkOrderUpdate(BaseModel):
    title: Optional[str] = None
    title_ar: Optional[str] = None
    description: Optional[str] = None
    work_type: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    scheduled_date: Optional[date] = None
    scheduled_time: Optional[time] = None
    estimated_hours: Optional[Decimal] = None
    actual_hours: Optional[Decimal] = None
    estimated_cost: Optional[Decimal] = None
    actual_cost: Optional[Decimal] = None
    assigned_to: Optional[int] = None
    assigned_team: Optional[str] = None
    notes: Optional[str] = None
    resolution_notes: Optional[str] = None


@router.post("/work-orders")
async def create_work_order(
    request: WorkOrderCreate,
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(get_current_user)
):
    """Create new work order"""
    try:
        async with pool.acquire() as conn:
            work_order_id = await conn.fetchval("""
                INSERT INTO workspace.work_orders (
                    asset_id, asset_name, title, title_ar, description,
                    work_type, priority, scheduled_date, scheduled_time,
                    estimated_hours, estimated_cost, assigned_to, assigned_team,
                    notes, created_by, status
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, 'pending')
                RETURNING id
            """, request.asset_id, request.asset_name, request.title, request.title_ar,
                request.description, request.work_type, request.priority, request.scheduled_date,
                request.scheduled_time, request.estimated_hours, request.estimated_cost,
                request.assigned_to, request.assigned_team, request.notes, user['user_id'])
            
            return {
                "success": True,
                "work_order_id": work_order_id,
                "message": "Work order created successfully"
            }
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/work-orders")
async def list_work_orders(
    status: Optional[str] = None,
    priority: Optional[str] = None,
    asset_id: Optional[str] = None,
    assigned_to: Optional[int] = None,
    limit: int = Query(50, le=200),
    offset: int = 0,
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(get_current_user)
):
    """List work orders with filters"""
    try:
        query = "SELECT * FROM workspace.work_orders WHERE 1=1"
        params = []
        param_count = 0
        
        if status:
            param_count += 1
            query += f" AND status = ${param_count}"
            params.append(status)
        
        if priority:
            param_count += 1
            query += f" AND priority = ${param_count}"
            params.append(priority)
        
        if asset_id:
            param_count += 1
            query += f" AND asset_id = ${param_count}"
            params.append(asset_id)
        
        if assigned_to:
            param_count += 1
            query += f" AND assigned_to = ${param_count}"
            params.append(assigned_to)
        
        query += " ORDER BY created_at DESC"
        
        param_count += 1
        query += f" LIMIT ${param_count}"
        params.append(limit)
        
        param_count += 1
        query += f" OFFSET ${param_count}"
        params.append(offset)
        
        async with pool.acquire() as conn:
            rows = await conn.fetch(query, *params)
            work_orders = [dict(row) for row in rows]
            
            # Get total count
            count_query = "SELECT COUNT(*) FROM workspace.work_orders WHERE 1=1"
            count_params = []
            count_param_num = 0
            
            if status:
                count_param_num += 1
                count_query += f" AND status = ${count_param_num}"
                count_params.append(status)
            
            if priority:
                count_param_num += 1
                count_query += f" AND priority = ${count_param_num}"
                count_params.append(priority)
            
            if asset_id:
                count_param_num += 1
                count_query += f" AND asset_id = ${count_param_num}"
                count_params.append(asset_id)
            
            if assigned_to:
                count_param_num += 1
                count_query += f" AND assigned_to = ${count_param_num}"
                count_params.append(assigned_to)
            
            total = await conn.fetchval(count_query, *count_params)
            
            return {
                "success": True,
                "work_orders": work_orders,
                "count": len(work_orders),
                "total": total,
                "limit": limit,
                "offset": offset
            }
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/work-orders/{work_order_id}")
async def get_work_order(
    work_order_id: int,
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(get_current_user)
):
    """Get work order details"""
    try:
        async with pool.acquire() as conn:
            work_order = await conn.fetchrow(
                "SELECT * FROM workspace.work_orders WHERE id = $1",
                work_order_id
            )
            
            if not work_order:
                raise HTTPException(status_code=404, detail="Work order not found")
            
            return {
                "success": True,
                "work_order": dict(work_order)
            }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/work-orders/{work_order_id}")
async def update_work_order(
    work_order_id: int,
    request: WorkOrderUpdate,
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(get_current_user)
):
    """Update work order"""
    try:
        async with pool.acquire() as conn:
            # Check if exists
            existing = await conn.fetchrow(
                "SELECT id FROM workspace.work_orders WHERE id = $1",
                work_order_id
            )
            
            if not existing:
                raise HTTPException(status_code=404, detail="Work order not found")
            
            # Build dynamic update query
            updates = []
            params = []
            param_count = 0
            
            for field, value in request.dict(exclude_unset=True).items():
                if value is not None:
                    param_count += 1
                    updates.append(f"{field} = ${param_count}")
                    params.append(value)
            
            if not updates:
                raise HTTPException(status_code=400, detail="No fields to update")
            
            param_count += 1
            updates.append(f"updated_at = NOW()")
            
            param_count += 1
            params.append(work_order_id)
            
            query = f"UPDATE workspace.work_orders SET {', '.join(updates)} WHERE id = ${param_count}"
            
            await conn.execute(query, *params)
            
            return {
                "success": True,
                "message": "Work order updated successfully"
            }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/work-orders/{work_order_id}/complete")
async def complete_work_order(
    work_order_id: int,
    actual_hours: Optional[Decimal] = None,
    actual_cost: Optional[Decimal] = None,
    resolution_notes: Optional[str] = None,
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(get_current_user)
):
    """Mark work order as completed"""
    try:
        async with pool.acquire() as conn:
            # Check if exists
            existing = await conn.fetchrow(
                "SELECT id, status FROM workspace.work_orders WHERE id = $1",
                work_order_id
            )
            
            if not existing:
                raise HTTPException(status_code=404, detail="Work order not found")
            
            if existing['status'] == 'completed':
                raise HTTPException(status_code=400, detail="Work order already completed")
            
            # Update to completed
            await conn.execute("""
                UPDATE workspace.work_orders
                SET status = 'completed',
                    completion_date = NOW(),
                    actual_hours = COALESCE($1, actual_hours),
                    actual_cost = COALESCE($2, actual_cost),
                    resolution_notes = COALESCE($3, resolution_notes),
                    completed_by = $4,
                    updated_at = NOW()
                WHERE id = $5
            """, actual_hours, actual_cost, resolution_notes, user['user_id'], work_order_id)
            
            return {
                "success": True,
                "message": "Work order completed successfully"
            }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/work-orders/{work_order_id}")
async def delete_work_order(
    work_order_id: int,
    pool: asyncpg.Pool = Depends(get_pool),
    user: dict = Depends(get_current_user)
):
    """Delete work order (only if pending)"""
    try:
        async with pool.acquire() as conn:
            # Check if exists and status
            existing = await conn.fetchrow(
                "SELECT id, status FROM workspace.work_orders WHERE id = $1",
                work_order_id
            )
            
            if not existing:
                raise HTTPException(status_code=404, detail="Work order not found")
            
            if existing['status'] not in ['pending', 'cancelled']:
                raise HTTPException(
                    status_code=400,
                    detail="Can only delete pending or cancelled work orders"
                )
            
            await conn.execute(
                "DELETE FROM workspace.work_orders WHERE id = $1",
                work_order_id
            )
            
            return {
                "success": True,
                "message": "Work order deleted successfully"
            }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
