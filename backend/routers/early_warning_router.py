"""
============================================================================
Early Warning Alerts API Router
============================================================================
Description: REST API endpoints for infrastructure early warning system
Date: March 4, 2026
Author: Digital Employees System

Endpoints:
- GET  /api/v1/alerts/early-warning - Get all active alerts (with filters)
- GET  /api/v1/projects/{id}/early-warnings - Get project-specific warnings
- POST /api/v1/projects/{id}/early-warnings/generate - Generate new warnings
- PATCH /api/v1/alerts/early-warning/{alert_id}/resolve - Mark alert as resolved
============================================================================
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
from datetime import datetime
from enum import Enum
import json
import logging

# Import early warning engine
try:
    from early_warning_engine import (
        generate_early_warnings,
        get_active_alerts,
        save_warning_to_database,
        WarningSeverity,
        WarningType,
        TimeToImpact
    )
    ENGINE_AVAILABLE = True
except ImportError:
    ENGINE_AVAILABLE = False
    logging.warning("⚠️ Early warning engine not available")

# Import database pool
try:
    import db_pool
    POOL_AVAILABLE = True
except ImportError:
    POOL_AVAILABLE = False
    logging.warning("⚠️ Database pool not available")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Router setup
router = APIRouter(
    prefix="/api/v1",
    tags=["Early Warning Alerts"],
    responses={404: {"description": "Not found"}}
)


# ============================================================================
# Pydantic Models
# ============================================================================

class AlertSeverity(str, Enum):
    """Alert severity levels for API"""
    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class BudgetEstimate(BaseModel):
    """Budget estimation model"""
    min: float = Field(..., description="Minimum estimated cost")
    median: float = Field(..., description="Median estimated cost")
    max: float = Field(..., description="Maximum estimated cost")
    currency: str = Field(default="USD", description="Currency code")


class RecommendedAction(BaseModel):
    """Recommended action model"""
    action: str = Field(..., description="Action identifier")
    priority: str = Field(..., description="Priority level (critical, high, medium, low)")
    description: str = Field(..., description="Human-readable description")
    estimated_duration: Optional[str] = Field(None, description="Estimated time to complete")


class LocationInfo(BaseModel):
    """Location information model"""
    type: Optional[str] = Field(None, description="Location type (asset, project-wide, etc.)")
    asset_type: Optional[str] = Field(None, description="Type of asset")
    asset_id: Optional[str] = Field(None, description="Asset identifier")
    anomaly_type: Optional[str] = Field(None, description="Environmental anomaly type")


class EarlyWarningAlert(BaseModel):
    """Early warning alert response model"""
    alert_id: str = Field(..., description="Unique alert identifier")
    project_id: str = Field(..., description="Project UUID")
    project_name: Optional[str] = Field(None, description="Project name")
    authority_id: Optional[str] = Field(None, description="Authority UUID")
    asset_id: Optional[str] = Field(None, description="Asset UUID (if applicable)")
    
    warning_type: str = Field(..., description="Type of infrastructure risk")
    severity: AlertSeverity = Field(..., description="Alert severity level")
    confidence_score: float = Field(..., ge=0, le=1, description="Confidence in prediction (0-1)")
    
    estimated_time_to_impact: str = Field(..., description="Estimated time until problem occurs")
    budget_estimate: BudgetEstimate = Field(..., description="Cost estimates for intervention")
    
    recommended_actions: List[RecommendedAction] = Field(..., description="List of recommended actions")
    
    geometry: Optional[Dict[str, Any]] = Field(None, description="GeoJSON geometry")
    location: Optional[LocationInfo] = Field(None, description="Location details")
    affected_area: Optional[str] = Field(None, description="Description of affected area")
    
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional context and details")
    
    created_at: datetime = Field(..., description="When alert was created")
    updated_at: Optional[datetime] = Field(None, description="Last update time")
    resolved_at: Optional[datetime] = Field(None, description="When alert was resolved")
    
    class Config:
        schema_extra = {
            "example": {
                "alert_id": "123e4567-e89b-12d3-a456-426614174000",
                "project_id": "123e4567-e89b-12d3-a456-426614174001",
                "project_name": "Highway Reconstruction Project",
                "authority_id": "123e4567-e89b-12d3-a456-426614174002",
                "asset_id": "123e4567-e89b-12d3-a456-426614174003",
                "warning_type": "road_subsidence_risk",
                "severity": "HIGH",
                "confidence_score": 0.78,
                "estimated_time_to_impact": "6_months",
                "budget_estimate": {
                    "min": 50000.0,
                    "median": 150000.0,
                    "max": 350000.0,
                    "currency": "USD"
                },
                "recommended_actions": [
                    {
                        "action": "urgent_inspection",
                        "priority": "high",
                        "description": "Conduct urgent inspection within 48 hours",
                        "estimated_duration": "2-3 days"
                    }
                ],
                "geometry": {"type": "LineString", "coordinates": [[...], [...]]},
                "location": {
                    "type": "asset",
                    "asset_type": "road",
                    "asset_id": "123e4567-e89b-12d3-a456-426614174003"
                },
                "affected_area": "Asset length: 1500m",
                "created_at": "2026-03-04T12:00:00Z"
            }
        }


class AlertSummary(BaseModel):
    """Summary of alert counts and costs"""
    total_alerts: int = Field(..., description="Total number of alerts")
    critical_count: int = Field(default=0, description="Number of critical alerts")
    high_count: int = Field(default=0, description="Number of high severity alerts")
    moderate_count: int = Field(default=0, description="Number of moderate alerts")
    low_count: int = Field(default=0, description="Number of low severity alerts")
    total_estimated_cost: float = Field(default=0, description="Sum of median cost estimates")
    avg_confidence: float = Field(default=0, description="Average confidence score")


class GenerateWarningsRequest(BaseModel):
    """Request model for generating warnings"""
    confidence_threshold: float = Field(
        default=0.5, 
        ge=0, 
        le=1, 
        description="Minimum confidence to generate warning"
    )
    save_to_database: bool = Field(
        default=True,
        description="Whether to save warnings to database"
    )


class GenerateWarningsResponse(BaseModel):
    """Response model for warning generation"""
    project_id: str
    warnings_generated: int
    warnings_saved: int
    execution_time_seconds: float
    warnings: List[EarlyWarningAlert]


class ResolveAlertRequest(BaseModel):
    """Request model for resolving an alert"""
    resolved_by: Optional[str] = Field(None, description="User ID who resolved the alert")
    resolution_notes: Optional[str] = Field(None, description="Notes about resolution")


# ============================================================================
# API Endpoints
# ============================================================================

@router.get(
    "/alerts/early-warning",
    response_model=List[EarlyWarningAlert],
    summary="Get Active Early Warning Alerts",
    description="""
    Retrieve all active early warning alerts with optional filtering.
    
    Filters:
    - **severity**: Filter by severity level (LOW, MODERATE, HIGH, CRITICAL)
    - **authority_id**: Filter by authority UUID
    - **project_id**: Filter by project UUID
    - **limit**: Maximum number of alerts to return (default: 100)
    
    Returns alerts sorted by severity (CRITICAL first) then by creation date (newest first).
    """
)
async def get_early_warning_alerts(
    severity: Optional[AlertSeverity] = Query(None, description="Filter by severity level"),
    authority_id: Optional[str] = Query(None, description="Filter by authority UUID"),
    project_id: Optional[str] = Query(None, description="Filter by project UUID"),
    limit: int = Query(100, ge=1, le=500, description="Maximum alerts to return")
):
    """
    Get active early warning alerts with optional filtering.
    
    Returns:
        List of active early warning alerts
    """
    if not ENGINE_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Early warning engine not available"
        )
    
    if not POOL_AVAILABLE or db_pool.get_pool() is None:
        raise HTTPException(
            status_code=503,
            detail="Database connection not available"
        )
    
    try:
        # Fetch alerts from database
        alerts = await get_active_alerts(
            severity=severity.value if severity else None,
            authority_id=authority_id,
            project_id=project_id,
            limit=limit
        )
        
        # Format response
        formatted_alerts = []
        for alert in alerts:
            # Parse recommended actions from JSON
            actions = json.loads(alert.get('recommended_action', '[]'))
            
            # Parse geometry from GeoJSON string
            geometry = None
            if alert.get('geometry'):
                try:
                    geometry = json.loads(alert['geometry'])
                except:
                    geometry = None
            
            # Parse metadata
            metadata = alert.get('metadata', {})
            if isinstance(metadata, str):
                try:
                    metadata = json.loads(metadata)
                except:
                    metadata = {}
            
            formatted_alert = EarlyWarningAlert(
                alert_id=str(alert['alert_id']),
                project_id=str(alert['project_id']),
                project_name=alert.get('project_name'),
                authority_id=str(alert['authority_id']) if alert.get('authority_id') else None,
                asset_id=str(alert['asset_id']) if alert.get('asset_id') else None,
                warning_type=alert['warning_type'],
                severity=AlertSeverity(alert['severity']),
                confidence_score=float(alert['confidence_score']),
                estimated_time_to_impact=alert['estimated_time_to_impact'],
                budget_estimate=BudgetEstimate(
                    min=float(alert['estimated_budget_min']),
                    median=float(alert['estimated_budget_median']),
                    max=float(alert['estimated_budget_max'])
                ),
                recommended_actions=[
                    RecommendedAction(**action) for action in actions
                ],
                geometry=geometry,
                location=LocationInfo(**metadata.get('location', {})) if metadata.get('location') else None,
                affected_area=metadata.get('affected_area'),
                metadata=metadata,
                created_at=alert['created_at'],
                updated_at=alert.get('updated_at'),
                resolved_at=alert.get('resolved_at')
            )
            
            formatted_alerts.append(formatted_alert)
        
        logger.info(f"Retrieved {len(formatted_alerts)} active alerts")
        return formatted_alerts
        
    except Exception as e:
        logger.error(f"Error fetching alerts: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch alerts: {str(e)}"
        )


@router.get(
    "/projects/{project_id}/early-warnings",
    response_model=List[EarlyWarningAlert],
    summary="Get Project-Specific Early Warnings",
    description="""
    Retrieve all active early warning alerts for a specific project.
    
    Returns alerts sorted by severity (CRITICAL first) then by creation date (newest first).
    """
)
async def get_project_early_warnings(
    project_id: str,
    include_resolved: bool = Query(False, description="Include resolved alerts")
):
    """
    Get early warning alerts for a specific project.
    
    Args:
        project_id: UUID of the project
        include_resolved: Whether to include resolved alerts
    
    Returns:
        List of early warning alerts for the project
    """
    if not ENGINE_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Early warning engine not available"
        )
    
    if not POOL_AVAILABLE or db_pool.get_pool() is None:
        raise HTTPException(
            status_code=503,
            detail="Database connection not available"
        )
    
    try:
        # Build query
        resolved_clause = "" if include_resolved else "AND ewa.resolved_at IS NULL"
        
        query = f"""
            SELECT 
                ewa.alert_id,
                ewa.project_id,
                ewa.asset_id,
                ewa.warning_type,
                ewa.severity,
                ewa.confidence_score,
                ewa.estimated_time_to_impact,
                ewa.estimated_budget_min,
                ewa.estimated_budget_median,
                ewa.estimated_budget_max,
                ewa.recommended_action,
                ST_AsGeoJSON(ewa.geometry) as geometry,
                ewa.metadata,
                ewa.created_at,
                ewa.updated_at,
                ewa.resolved_at,
                p.name as project_name,
                p.authority_id
            FROM early_warning_alerts ewa
            JOIN projects p ON ewa.project_id = p.id
            WHERE ewa.project_id = $1
            {resolved_clause}
            ORDER BY 
                CASE ewa.severity
                    WHEN 'CRITICAL' THEN 1
                    WHEN 'HIGH' THEN 2
                    WHEN 'MODERATE' THEN 3
                    WHEN 'LOW' THEN 4
                END,
                ewa.created_at DESC
        """
        
        alerts = await db_pool.fetch(query, project_id)
        
        # Format response (reuse formatting logic from above)
        formatted_alerts = []
        for alert in alerts:
            actions = json.loads(alert.get('recommended_action', '[]'))
            
            geometry = None
            if alert.get('geometry'):
                try:
                    geometry = json.loads(alert['geometry'])
                except:
                    pass
            
            metadata = alert.get('metadata', {})
            if isinstance(metadata, str):
                try:
                    metadata = json.loads(metadata)
                except:
                    metadata = {}
            
            formatted_alert = EarlyWarningAlert(
                alert_id=str(alert['alert_id']),
                project_id=str(alert['project_id']),
                project_name=alert.get('project_name'),
                authority_id=str(alert['authority_id']) if alert.get('authority_id') else None,
                asset_id=str(alert['asset_id']) if alert.get('asset_id') else None,
                warning_type=alert['warning_type'],
                severity=AlertSeverity(alert['severity']),
                confidence_score=float(alert['confidence_score']),
                estimated_time_to_impact=alert['estimated_time_to_impact'],
                budget_estimate=BudgetEstimate(
                    min=float(alert['estimated_budget_min']),
                    median=float(alert['estimated_budget_median']),
                    max=float(alert['estimated_budget_max'])
                ),
                recommended_actions=[
                    RecommendedAction(**action) for action in actions
                ],
                geometry=geometry,
                location=LocationInfo(**metadata.get('location', {})) if metadata.get('location') else None,
                affected_area=metadata.get('affected_area'),
                metadata=metadata,
                created_at=alert['created_at'],
                updated_at=alert.get('updated_at'),
                resolved_at=alert.get('resolved_at')
            )
            
            formatted_alerts.append(formatted_alert)
        
        logger.info(f"Retrieved {len(formatted_alerts)} alerts for project {project_id}")
        return formatted_alerts
        
    except Exception as e:
        logger.error(f"Error fetching project alerts: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch project alerts: {str(e)}"
        )


@router.post(
    "/projects/{project_id}/early-warnings/generate",
    response_model=GenerateWarningsResponse,
    summary="Generate Early Warnings for Project",
    description="""
    Generate new early warning alerts for a project by analyzing:
    - Asset degradation and risk scores
    - Environmental anomalies
    - Causal chain signals
    - Infrastructure criticality
    
    Warnings are automatically saved to the database unless save_to_database=false.
    """
)
async def generate_project_warnings(
    project_id: str,
    request: GenerateWarningsRequest = GenerateWarningsRequest()
):
    """
    Generate early warnings for a specific project.
    
    Args:
        project_id: UUID of the project
        request: Generation parameters
    
    Returns:
        Generated warnings and execution statistics
    """
    if not ENGINE_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Early warning engine not available"
        )
    
    if not POOL_AVAILABLE or db_pool.get_pool() is None:
        raise HTTPException(
            status_code=503,
            detail="Database connection not available"
        )
    
    try:
        import time
        start_time = time.time()
        
        # Generate warnings
        logger.info(f"Generating warnings for project {project_id}...")
        warnings = await generate_early_warnings(
            project_id=project_id,
            confidence_threshold=request.confidence_threshold
        )
        
        warnings_saved = 0
        
        # Save to database if requested
        if request.save_to_database:
            logger.info(f"Saving {len(warnings)} warnings to database...")
            for warning in warnings:
                try:
                    alert_id = await save_warning_to_database(warning)
                    warning['alert_id'] = alert_id
                    warnings_saved += 1
                except Exception as e:
                    logger.error(f"Failed to save warning: {e}")
        
        execution_time = time.time() - start_time
        
        # Format warnings for response
        formatted_warnings = []
        for warning in warnings:
            actions = warning.get('recommended_action')
            if isinstance(actions, str):
                actions = json.loads(actions)
            
            formatted_warning = EarlyWarningAlert(
                alert_id=warning.get('alert_id', 'not-saved'),
                project_id=warning['project_id'],
                project_name=None,
                authority_id=None,
                asset_id=warning.get('asset_id'),
                warning_type=warning['warning_type'],
                severity=AlertSeverity(warning['severity']),
                confidence_score=warning['confidence_score'],
                estimated_time_to_impact=warning['estimated_time_to_impact'],
                budget_estimate=BudgetEstimate(
                    min=warning['estimated_budget_min'],
                    median=warning['estimated_budget_median'],
                    max=warning['estimated_budget_max']
                ),
                recommended_actions=[
                    RecommendedAction(**action) for action in actions
                ],
                geometry=warning.get('geometry'),
                location=LocationInfo(**warning.get('location', {})) if warning.get('location') else None,
                affected_area=warning.get('affected_area'),
                metadata={
                    'risk_details': warning.get('risk_details'),
                    'environmental_details': warning.get('environmental_details'),
                    'causal_details': warning.get('causal_details'),
                },
                created_at=datetime.now()
            )
            
            formatted_warnings.append(formatted_warning)
        
        response = GenerateWarningsResponse(
            project_id=project_id,
            warnings_generated=len(warnings),
            warnings_saved=warnings_saved,
            execution_time_seconds=round(execution_time, 2),
            warnings=formatted_warnings
        )
        
        logger.info(f"Generated {len(warnings)} warnings in {execution_time:.2f}s")
        return response
        
    except Exception as e:
        logger.error(f"Error generating warnings: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate warnings: {str(e)}"
        )


@router.patch(
    "/alerts/early-warning/{alert_id}/resolve",
    summary="Resolve Early Warning Alert",
    description="""
    Mark an early warning alert as resolved.
    
    This endpoint updates the alert's resolved_at timestamp and optionally records
    who resolved it and any resolution notes.
    """
)
async def resolve_alert(
    alert_id: str,
    request: ResolveAlertRequest
):
    """
    Mark an alert as resolved.
    
    Args:
        alert_id: UUID of the alert
        request: Resolution details
    
    Returns:
        Success message
    """
    if not POOL_AVAILABLE or db_pool.get_pool() is None:
        raise HTTPException(
            status_code=503,
            detail="Database connection not available"
        )
    
    try:
        result = await db_pool.execute("""
            UPDATE early_warning_alerts
            SET 
                resolved_at = NOW(),
                resolved_by = $2,
                resolution_notes = $3
            WHERE alert_id = $1
            AND resolved_at IS NULL
        """, alert_id, request.resolved_by, request.resolution_notes)
        
        if result == "UPDATE 0":
            raise HTTPException(
                status_code=404,
                detail="Alert not found or already resolved"
            )
        
        logger.info(f"Alert {alert_id} marked as resolved")
        return {
            "success": True,
            "message": "Alert marked as resolved",
            "alert_id": alert_id,
            "resolved_at": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error resolving alert: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to resolve alert: {str(e)}"
        )


@router.get(
    "/alerts/summary",
    response_model=AlertSummary,
    summary="Get Alert Summary Statistics",
    description="Get summary statistics for active alerts including counts by severity and total estimated costs."
)
async def get_alert_summary(
    authority_id: Optional[str] = Query(None, description="Filter by authority")
):
    """Get summary statistics for active alerts."""
    if not POOL_AVAILABLE or db_pool.get_pool() is None:
        raise HTTPException(
            status_code=503,
            detail="Database connection not available"
        )
    
    try:
        authority_filter = "AND p.authority_id = $1" if authority_id else ""
        params = [authority_id] if authority_id else []
        
        query = f"""
            SELECT 
                COUNT(*) as total_alerts,
                COUNT(*) FILTER (WHERE ewa.severity = 'CRITICAL') as critical_count,
                COUNT(*) FILTER (WHERE ewa.severity = 'HIGH') as high_count,
                COUNT(*) FILTER (WHERE ewa.severity = 'MODERATE') as moderate_count,
                COUNT(*) FILTER (WHERE ewa.severity = 'LOW') as low_count,
                COALESCE(SUM(ewa.estimated_budget_median), 0) as total_estimated_cost,
                COALESCE(AVG(ewa.confidence_score), 0) as avg_confidence
            FROM early_warning_alerts ewa
            JOIN projects p ON ewa.project_id = p.id
            WHERE ewa.resolved_at IS NULL
            {authority_filter}
        """
        
        result = await db_pool.fetchrow(query, *params)
        
        return AlertSummary(
            total_alerts=result['total_alerts'],
            critical_count=result['critical_count'],
            high_count=result['high_count'],
            moderate_count=result['moderate_count'],
            low_count=result['low_count'],
            total_estimated_cost=float(result['total_estimated_cost']),
            avg_confidence=float(result['avg_confidence'])
        )
        
    except Exception as e:
        logger.error(f"Error fetching alert summary (table may not exist): {e}")
        return AlertSummary(
            total_alerts=0,
            critical_count=0,
            high_count=0,
            moderate_count=0,
            low_count=0,
            total_estimated_cost=0.0,
            avg_confidence=0.0
        )


# Export router
__all__ = ['router']
