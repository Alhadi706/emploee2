"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔄 DATA INGESTION API ROUTER
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Controlled multi-source data entry with role-based access

Endpoints:
  - POST /ingestion/manual - Manual feature submission (OPERATOR+)
  - POST /ingestion/file - File upload ingestion (OPERATOR+)
  - GET /ingestion/history - Ingestion audit trail (all users)
  - GET /ingestion/stats - Ingestion statistics (ADMIN)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
import logging

from db import get_pool
from ingestion import (
    SourceType,
    ingest_manual_feature,
    ingest_csv_file,
    ingest_geojson,
    ingest_kml_kmz,
    get_ingestion_history,
    get_ingestion_statistics,
    add_source_tracking_columns
)
from governance import (
    require_write_access,
    require_admin,
    get_user_role,
    log_action,
    ActionType
)

logger = logging.getLogger(__name__)
router = APIRouter()


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# REQUEST MODELS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class ManualFeatureRequest(BaseModel):
    """Manual feature submission (OPERATOR+ only)"""
    project_id: int = Field(..., description="Target project ID (must exist)")
    asset_name: str = Field(..., description="Name for this feature/asset")
    geometry_wkt: str = Field(..., description="WKT geometry (e.g., POINT(13.1913 32.8872))")
    asset_category: Optional[str] = Field(None, description="Category (e.g., Education, Healthcare)")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional properties")
    description: Optional[str] = Field(None, description="Feature description")


class FileIngestionRequest(BaseModel):
    """File upload metadata"""
    project_id: int = Field(..., description="Target project ID")
    lat_column: Optional[str] = Field("latitude", description="CSV: Latitude column name")
    lon_column: Optional[str] = Field("longitude", description="CSV: Longitude column name")
    name_column: Optional[str] = Field("name", description="CSV: Name column")
    category_column: Optional[str] = Field(None, description="CSV: Category column")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# HELPER: EXTRACT USER ID (SIMPLIFIED)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def get_user_id_from_request(request: Request) -> str:
    """Extract user_id from request (from query, header, or default)"""
    # Try query parameter first
    user_id = request.query_params.get('user_id')
    if user_id:
        return user_id
    
    # Try header
    user_id = request.headers.get('X-User-ID')
    if user_id:
        return user_id
    
    # Default for testing
    return "system"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/ingestion/manual", dependencies=[Depends(require_write_access)])
async def submit_manual_feature(
    request: Request,
    data: ManualFeatureRequest
):
    """
    📍 **Manual Feature Submission** (OPERATOR or ADMIN only)
    
    Submit a single feature with geometry via API.
    
    **Requirements:**
    - Valid project_id (must exist and be active)
    - WKT geometry (e.g., `POINT(13.1913 32.8872)`)
    - User must have OPERATOR or ADMIN role
    
    **Returns:**
    - asset_id, feature_id, geometry_type, source_reference
    
    **Audit:** All submissions are logged to governance.audit_log
    """
    pool = get_pool()
    user_id = get_user_id_from_request(request)
    
    try:
        result = await ingest_manual_feature(
            pool=pool,
            project_id=data.project_id,
            user_id=user_id,
            asset_name=data.asset_name,
            geometry_wkt=data.geometry_wkt,
            asset_category=data.asset_category,
            metadata=data.metadata,
            description=data.description
        )
        
        # Log to audit
        user_role = await get_user_role(pool, user_id)
        await log_action(
            pool=pool,
            user_id=user_id,
            action_type=ActionType.WRITE,
            endpoint="/ingestion/manual",
            method="POST",
            user_role=user_role,
            request_body=data.dict(),
            response_status=200,
            metadata={"project_id": data.project_id, "asset_id": result.get("asset_id")}
        )
        
        logger.info(f"✅ Manual feature ingested by {user_id}: asset_id={result['asset_id']}")
        
        return {
            "success": True,
            "message": "Feature ingested successfully",
            "data": result
        }
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail={"error": str(e), "grounded": False, "features_inserted": 0})
    except Exception as e:
        logger.error(f"❌ Manual ingestion failed: {e}")
        raise HTTPException(status_code=500, detail={"error": str(e), "grounded": False, "features_inserted": 0, "source": "ingestion_router.manual"})


@router.post("/ingestion/file", dependencies=[Depends(require_write_access)])
async def upload_file_for_ingestion(
    request: Request,
    file: UploadFile = File(...),
    project_id: int = Form(...),
    lat_column: str = Form("latitude"),
    lon_column: str = Form("longitude"),
    name_column: str = Form("name"),
    category_column: Optional[str] = Form(None)
):
    """
    📁 **File Upload Ingestion** (OPERATOR or ADMIN only)
    
    Upload and ingest data files:
    - **CSV/Excel**: Require lat/lon columns for point data
    - **GeoJSON**: Full geometry support (Point/Line/Polygon)
    - **KML/KMZ**: Google Earth files with placemarks
    
    **Supported Formats:**
    - `.csv` - Comma-separated values
    - `.xlsx`, `.xls` - Microsoft Excel
    - `.geojson` - GeoJSON standard
    - `.kml`, `.kmz` - Keyhole Markup Language
    
    **Requirements:**
    - Valid project_id
    - OPERATOR or ADMIN role
    - File size < 50MB (recommended)
    
    **Returns:**
    - dataset_id, features_ingested, source_reference
    
    **Audit:** All uploads logged to governance.audit_log
    """
    pool = get_pool()
    user_id = get_user_id_from_request(request)
    
    # Read file content
    file_content = await file.read()
    filename = file.filename
    
    try:
        # Route to appropriate parser based on file extension
        if filename.endswith('.csv'):
            result = await ingest_csv_file(
                pool=pool,
                project_id=project_id,
                user_id=user_id,
                file_content=file_content,
                filename=filename,
                lat_column=lat_column,
                lon_column=lon_column,
                name_column=name_column,
                category_column=category_column
            )
        
        elif filename.endswith(('.xlsx', '.xls')):
            result = await ingest_csv_file(  # Uses same parser
                pool=pool,
                project_id=project_id,
                user_id=user_id,
                file_content=file_content,
                filename=filename,
                lat_column=lat_column,
                lon_column=lon_column,
                name_column=name_column,
                category_column=category_column
            )
        
        elif filename.endswith('.geojson'):
            result = await ingest_geojson(
                pool=pool,
                project_id=project_id,
                user_id=user_id,
                file_content=file_content,
                filename=filename
            )
        
        elif filename.endswith(('.kml', '.kmz')):
            result = await ingest_kml_kmz(
                pool=pool,
                project_id=project_id,
                user_id=user_id,
                file_content=file_content,
                filename=filename
            )
        
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file format: {filename}. Use CSV, Excel, GeoJSON, KML, or KMZ."
            )
        
        # Log to audit
        user_role = await get_user_role(pool, user_id)
        await log_action(
            pool=pool,
            user_id=user_id,
            action_type=ActionType.WRITE,
            endpoint="/ingestion/file",
            method="POST",
            user_role=user_role,
            request_body={"filename": filename, "project_id": project_id},
            response_status=200,
            metadata={
                "project_id": project_id,
                "dataset_id": result.get("dataset_id"),
                "features_ingested": result.get("features_ingested", 0)
            }
        )
        
        logger.info(f"✅ File ingested by {user_id}: {filename}, dataset_id={result.get('dataset_id')}")
        
        return {
            "success": True,
            "message": f"File '{filename}' ingested successfully",
            "data": result
        }
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail={"error": str(e), "grounded": False, "features_inserted": 0})
    except Exception as e:
        logger.error(f"❌ File ingestion failed for {filename}: {e}")
        raise HTTPException(status_code=500, detail={"error": str(e), "grounded": False, "features_inserted": 0, "filename": filename, "source": "ingestion_router.file"})


@router.get("/ingestion/history")
async def get_ingestion_audit_trail(
    request: Request,
    project_id: Optional[int] = None,
    source_type: Optional[str] = None,
    limit: int = 100
):
    """
    📜 **Ingestion History** (All authenticated users)
    
    Query ingestion audit trail with filters.
    
    **Filters:**
    - `project_id`: Filter by specific project
    - `source_type`: Filter by source (manual, file_csv, file_geojson, etc.)
    - `limit`: Max results (default 100)
    
    **Returns:**
    - List of ingestion records with timestamps, source info, feature counts
    """
    pool = get_pool()
    user_id = get_user_id_from_request(request)
    
    try:
        # Parse source_type enum if provided
        source_enum = None
        if source_type:
            try:
                source_enum = SourceType(source_type)
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Invalid source_type: {source_type}")
        
        history = await get_ingestion_history(
            pool=pool,
            project_id=project_id,
            user_id=user_id,
            source_type=source_enum,
            limit=limit
        )
        
        return {
            "success": True,
            "count": len(history),
            "data": history
        }
    
    except Exception as e:
        logger.error(f"❌ Failed to retrieve ingestion history: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve history")


@router.get("/ingestion/stats", dependencies=[Depends(require_admin)])
async def get_system_ingestion_statistics(request: Request):
    """
    📊 **Ingestion Statistics** (ADMIN only)
    
    Get overall ingestion statistics:
    - Total ingestions by source type
    - Recent activity (last 24 hours)
    - Total features ingested
    
    **Requires:** ADMIN role
    """
    pool = get_pool()
    
    try:
        stats = await get_ingestion_statistics(pool)
        
        return {
            "success": True,
            "data": stats
        }
    
    except Exception as e:
        logger.error(f"❌ Failed to retrieve ingestion stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve statistics")


@router.get("/ingestion/info")
async def get_ingestion_info():
    """
    ℹ️ **Ingestion System Info** (Public)
    
    Get information about supported ingestion sources and formats.
    """
    return {
        "success": True,
        "ingestion_system": {
            "version": "1.0.0",
            "supported_sources": [
                {
                    "type": "manual",
                    "description": "Manual API submission with WKT geometry",
                    "formats": ["WKT"],
                    "requires_role": "OPERATOR"
                },
                {
                    "type": "file_csv",
                    "description": "CSV files with lat/lon columns",
                    "formats": [".csv"],
                    "requires_role": "OPERATOR"
                },
                {
                    "type": "file_excel",
                    "description": "Microsoft Excel files with lat/lon columns",
                    "formats": [".xlsx", ".xls"],
                    "requires_role": "OPERATOR"
                },
                {
                    "type": "file_geojson",
                    "description": "GeoJSON with full geometry support",
                    "formats": [".geojson"],
                    "requires_role": "OPERATOR"
                },
                {
                    "type": "file_kml",
                    "description": "Google Earth KML files",
                    "formats": [".kml", ".kmz"],
                    "requires_role": "OPERATOR"
                }
            ],
            "audit_tracking": {
                "source_type": "Every record tracks its ingestion source",
                "source_reference": "Unique identifier for each ingestion session",
                "ingested_by": "User ID who performed the ingestion",
                "ingestion_timestamp": "ISO8601 timestamp of ingestion"
            },
            "validation_rules": [
                "All data must link to an existing active project",
                "Geometries must be valid (checked via Shapely)",
                "Coordinates must be in valid ranges (lat: -90 to 90, lon: -180 to 180)",
                "User must have OPERATOR or ADMIN role for write operations"
            ]
        }
    }
