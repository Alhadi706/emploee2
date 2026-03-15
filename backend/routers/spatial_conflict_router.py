"""
============================================================================
Spatial Conflict Intelligence Router
============================================================================
Description: REST API endpoints for spatial conflict detection and management
Provides access to spatial conflict intelligence for infrastructure projects

Author: Digital Employees System
Date: March 5, 2026
============================================================================
"""

from fastapi import APIRouter, HTTPException, Query, Path
from pydantic import BaseModel, Field
from typing import Optional, Dict, List, Any
from datetime import datetime
import logging

# Import spatial conflict engine
try:
    from spatial_conflict_engine import (
        detect_project_conflicts,
        get_project_conflicts,
        ConflictType,
        ConflictSeverity
    )
    ENGINE_AVAILABLE = True
except ImportError:
    ENGINE_AVAILABLE = False
    logging.warning("⚠️ Spatial conflict engine not available")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/projects",
    tags=["Spatial Conflict Intelligence"]
)


# ============================================================================
# Request/Response Models
# ============================================================================

class ConflictDetectionRequest(BaseModel):
    """Request model for conflict detection"""
    proximity_threshold_meters: float = Field(
        50.0,
        description="Distance threshold in meters for proximity conflict detection",
        ge=1.0,
        le=1000.0
    )


class SpatialConflictResponse(BaseModel):
    """Response model for spatial conflicts"""
    conflict_id: str
    project_id: str
    conflicting_object_id: str
    conflicting_object_name: str
    conflict_type: str
    severity: str
    description: str
    geometry: Optional[Dict[str, Any]]
    metadata: Dict[str, Any]
    created_at: str


class ConflictSummary(BaseModel):
    """Summary of conflicts for a project"""
    project_id: str
    total_conflicts: int
    by_severity: Dict[str, int]
    by_type: Dict[str, int]
    critical_conflicts: List[SpatialConflictResponse]


class ConflictDetectionResult(BaseModel):
    """Result of conflict detection operation"""
    project_id: str
    detection_timestamp: str
    conflicts_detected: int
    conflicts: List[Dict[str, Any]]
    early_warnings_generated: int


# ============================================================================
# API Endpoints
# ============================================================================

@router.get(
    "/{project_id}/spatial-conflicts",
    response_model=Dict[str, Any],
    summary="Get Spatial Conflicts for Project",
    description="""
    Retrieve all detected spatial conflicts for a specific project.
    
    Returns conflicts with:
    - Conflicting object details
    - Conflict description and severity
    - Risk level assessment
    - Affected geometry (GeoJSON)
    
    Conflicts include:
    - Project-project overlaps
    - Project-asset intersections
    - Environmental anomaly zones
    - Historical excavation areas
    - Proximity risks
    """
)
async def get_project_spatial_conflicts(
    project_id: str = Path(..., description="UUID of the project"),
    severity: Optional[str] = Query(
        None,
        description="Filter by severity level (CRITICAL, HIGH, MODERATE, LOW)"
    )
):
    """
    Get all stored spatial conflicts for a project.
    """
    if not ENGINE_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Spatial conflict engine is not available"
        )
    
    try:
        logger.info(f"📍 Fetching spatial conflicts for project: {project_id}")
        
        # Get conflicts from database
        conflicts = await get_project_conflicts(project_id, severity)
        
        # Group by severity and type
        by_severity = {}
        by_type = {}
        
        for conflict in conflicts:
            # Count by severity
            sev = conflict['severity']
            by_severity[sev] = by_severity.get(sev, 0) + 1
            
            # Count by type
            ctype = conflict['conflict_type']
            by_type[ctype] = by_type.get(ctype, 0) + 1
        
        # Get critical conflicts
        critical_conflicts = [
            c for c in conflicts
            if c['severity'] == ConflictSeverity.CRITICAL.value
        ]
        
        return {
            'project_id': project_id,
            'total_conflicts': len(conflicts),
            'by_severity': by_severity,
            'by_type': by_type,
            'critical_conflicts': critical_conflicts[:5],  # Top 5 critical
            'all_conflicts': conflicts,
            'timestamp': datetime.utcnow().isoformat()
        }
    
    except Exception as e:
        logger.error(f"❌ Error fetching spatial conflicts: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching spatial conflicts: {str(e)}"
        )


@router.post(
    "/{project_id}/spatial-conflicts/detect",
    response_model=ConflictDetectionResult,
    summary="Detect Spatial Conflicts",
    description="""
    Run spatial conflict detection for a project.
    
    This endpoint:
    1. Analyzes project geometry against all infrastructure elements
    2. Detects overlaps, intersections, and proximity risks
    3. Saves conflicts to database
    4. Generates early warning alerts for severe conflicts
    
    Detection includes:
    - ST_Overlaps: Project-project overlaps
    - ST_Intersects: Project-asset intersections
    - ST_DWithin: Proximity risks
    - ST_Area: Conflict area calculation
    """
)
async def detect_spatial_conflicts(
    project_id: str = Path(..., description="UUID of the project"),
    request: Optional[ConflictDetectionRequest] = None
):
    """
    Run spatial conflict detection for a project.
    """
    if not ENGINE_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Spatial conflict engine is not available"
        )
    
    try:
        logger.info(f"🔍 Running spatial conflict detection for project: {project_id}")
        
        # Default parameters
        proximity_threshold = 50.0
        if request:
            proximity_threshold = request.proximity_threshold_meters
        
        # Run conflict detection
        conflicts = await detect_project_conflicts(
            project_id=project_id,
            proximity_threshold_meters=proximity_threshold
        )
        
        # Count early warnings generated
        early_warnings = sum(
            1 for c in conflicts
            if c['severity'] in [ConflictSeverity.CRITICAL.value, ConflictSeverity.HIGH.value]
        )
        
        return {
            'project_id': project_id,
            'detection_timestamp': datetime.utcnow().isoformat(),
            'conflicts_detected': len(conflicts),
            'conflicts': conflicts,
            'early_warnings_generated': early_warnings
        }
    
    except Exception as e:
        logger.error(f"❌ Error detecting spatial conflicts: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error detecting spatial conflicts: {str(e)}"
        )


@router.get(
    "/{project_id}/spatial-conflicts/summary",
    response_model=Dict[str, Any],
    summary="Get Conflict Summary",
    description="Get a summarized view of all spatial conflicts for a project"
)
async def get_conflict_summary(
    project_id: str = Path(..., description="UUID of the project")
):
    """
    Get a high-level summary of spatial conflicts.
    """
    if not ENGINE_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Spatial conflict engine is not available"
        )
    
    try:
        conflicts = await get_project_conflicts(project_id)
        
        # Calculate summary statistics
        total = len(conflicts)
        critical_count = sum(1 for c in conflicts if c['severity'] == 'CRITICAL')
        high_count = sum(1 for c in conflicts if c['severity'] == 'HIGH')
        
        # Most common conflict type
        type_counts = {}
        for c in conflicts:
            ctype = c['conflict_type']
            type_counts[ctype] = type_counts.get(ctype, 0) + 1
        
        most_common_type = max(type_counts.items(), key=lambda x: x[1])[0] if type_counts else None
        
        # Determine overall risk level
        if critical_count > 0:
            risk_level = 'CRITICAL'
            risk_message = f"{critical_count} critical conflict(s) require immediate attention"
        elif high_count > 0:
            risk_level = 'HIGH'
            risk_message = f"{high_count} high-severity conflict(s) require resolution"
        elif total > 0:
            risk_level = 'MODERATE'
            risk_message = f"{total} conflict(s) require monitoring"
        else:
            risk_level = 'NONE'
            risk_message = "No spatial conflicts detected"
        
        return {
            'project_id': project_id,
            'total_conflicts': total,
            'critical_conflicts': critical_count,
            'high_conflicts': high_count,
            'most_common_type': most_common_type,
            'risk_level': risk_level,
            'risk_message': risk_message,
            'timestamp': datetime.utcnow().isoformat()
        }
    
    except Exception as e:
        logger.error(f"❌ Error fetching conflict summary: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching conflict summary: {str(e)}"
        )


@router.get(
    "/spatial-conflicts/types",
    response_model=List[str],
    summary="List Conflict Types",
    description="Get list of all supported spatial conflict types"
)
async def list_conflict_types():
    """
    Get list of all supported conflict types.
    """
    return [ctype.value for ctype in ConflictType]


@router.get(
    "/spatial-conflicts/health",
    summary="Health Check",
    description="Check if spatial conflict engine is available"
)
async def health_check():
    """
    Health check endpoint for spatial conflict system.
    """
    return {
        'status': 'healthy' if ENGINE_AVAILABLE else 'degraded',
        'engine_available': ENGINE_AVAILABLE,
        'timestamp': datetime.utcnow().isoformat()
    }


# ============================================================================
# Exports
# ============================================================================

__all__ = ['router']
