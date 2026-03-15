"""
GIS Layer Management Router
Handles layer CRUD operations (Get, Delete, Toggle visibility)

This router manages the newly added layer management features:
- GET /api/layers - List all user layers
- DELETE /api/layers/{id} - Delete a layer
- PUT /api/layers/{id}/toggle - Toggle visibility
"""

from fastapi import APIRouter, HTTPException, Query, Body
import sqlite3
import json
from typing import Dict, Any

router = APIRouter(prefix="/api", tags=["layers"])


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# HELPER: Database Connection
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def _get_db_connection() -> sqlite3.Connection:
    """Get SQLite database connection"""
    import os
    db_path = os.path.join(os.path.dirname(__file__), "..", "gis_datasets.db")
    conn = sqlite3.connect(db_path)
    return conn


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# LAYER MANAGEMENT ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get("/layers")
async def get_user_layers(user_id: str = Query("1")):
    """
    Get all GIS layers for a user
    Returns list of uploaded datasets with metadata
    
    Example Response:
    {
        "success": true,
        "layers": [
            {
                "layer_id": 1,
                "name": "schools.csv",
                "feature_count": 150,
                "geometry_type": "Point",
                "created_at": "2026-02-23 10:30:00"
            }
        ],
        "total": 1
    }
    """
    try:
        conn = _get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT dataset_id, file_name, status, feature_count, created_at, 
                   bounds, geometry_type
            FROM gis_datasets 
            WHERE user_id = ? 
            ORDER BY created_at DESC
        """, (user_id,))
        
        rows = cursor.fetchall()
        conn.close()
        
        layers = []
        for row in rows:
            dataset_id, filename, status, count, created_at, bounds_json, geom_type = row
            
            # Parse bounds if available
            bounds = None
            if bounds_json:
                try:
                    bounds = json.loads(bounds_json)
                except:
                    pass
            
            layers.append({
                "layer_id": dataset_id,
                "dataset_id": dataset_id,  # Backward compatibility
                "name": filename,
                "filename": filename,
                "feature_count": count or 0,
                "status": status,
                "geometry_type": geom_type,
                "created_at": created_at,
                "bounds": bounds,
                "visible": True  # Default to visible
            })
        
        return {
            "success": True,
            "layers": layers,
            "total": len(layers)
        }
        
    except Exception as e:
        print(f"❌ Error fetching layers: {e}")
        import traceback
        traceback.print_exc()
        return {
            "success": False,
            "error": str(e),
            "layers": []
        }


@router.delete("/layers/{layer_id}")
async def delete_layer(layer_id: int, user_id: str = Query("1")):
    """
    Delete a GIS layer/dataset
    
    User requested: "ما فيش كيف نمسح ملف او طبقة" - No way to delete layers
    This fixes that!
    
    Args:
        layer_id: Dataset ID to delete
        user_id: User ID (for ownership verification)
    
    Returns:
        {
            "success": true,
            "message": "تم حذف الطبقة 'schools.csv' بنجاح",
            "deleted_layer_id": 1
        }
    
    Raises:
        404: Layer not found
        403: User doesn't own the layer
        500: Database error
    """
    try:
        conn = _get_db_connection()
        cursor = conn.cursor()
        
        # Verify ownership before delete
        cursor.execute("""
            SELECT dataset_id, user_id, file_name 
            FROM gis_datasets 
            WHERE dataset_id = ?
        """, (layer_id,))
        
        row = cursor.fetchone()
        
        if not row:
            conn.close()
            raise HTTPException(status_code=404, detail="الطبقة غير موجودة")
        
        dataset_id, owner_id, filename = row
        
        # Check ownership
        if str(owner_id) != str(user_id):
            conn.close()
            raise HTTPException(status_code=403, detail="غير مصرح بحذف هذه الطبقة")
        
        # DELETE CASCADE should handle memory_datasets automatically
        cursor.execute("DELETE FROM gis_datasets WHERE dataset_id = ?", (layer_id,))
        conn.commit()
        conn.close()
        
        print(f"✅ Deleted layer {layer_id}: {filename}")
        
        return {
            "success": True,
            "message": f"تم حذف الطبقة '{filename}' بنجاح",
            "message_en": f"Layer '{filename}' deleted successfully",
            "deleted_layer_id": layer_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error deleting layer {layer_id}: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"فشل حذف الطبقة: {str(e)}")


@router.put("/layers/{layer_id}/toggle")
async def toggle_layer_visibility(layer_id: int, visible: bool = Body(...), user_id: str = Query("1")):
    """
    Toggle layer visibility (for frontend UI state)
    
    Note: This is a client-side state management endpoint.
    The actual visibility is managed by the frontend.
    
    Args:
        layer_id: Dataset ID
        visible: True to show, False to hide
        user_id: User ID (for ownership verification)
    
    Returns:
        {
            "success": true,
            "layer_id": 1,
            "visible": true,
            "message": "تم تحديث حالة الطبقة"
        }
    """
    try:
        # Verify layer exists and user owns it
        conn = _get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT dataset_id FROM gis_datasets 
            WHERE dataset_id = ? AND user_id = ?
        """, (layer_id, user_id))
        
        if not cursor.fetchone():
            conn.close()
            raise HTTPException(status_code=404, detail="الطبقة غير موجودة")
        
        conn.close()
        
        return {
            "success": True,
            "layer_id": layer_id,
            "visible": visible,
            "message": "تم تحديث حالة الطبقة" if visible else "تم إخفاء الطبقة"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error toggling layer {layer_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
