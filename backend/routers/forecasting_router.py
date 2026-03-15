"""
============================================================================
Infrastructure Forecasting API Router
============================================================================
Description: REST API endpoints for long-term infrastructure forecasting
Date: March 5, 2026
Author: Digital Employees System

Endpoints:
- GET  /api/v1/projects/{id}/forecast - Get/generate infrastructure forecast
- POST /api/v1/projects/{id}/forecast/generate - Force regenerate forecast
- GET  /api/v1/forecasts/critical - Get all critical forecasts (< 3 years)
- GET  /api/v1/forecasts/strategic - Get strategic planning forecasts (3-5 years)
- GET  /api/v1/forecasts/summary - Get system-wide forecast summary
============================================================================
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
from datetime import datetime
from enum import Enum
import json
import logging

# Import forecasting engine
try:
    from forecasting_engine import (
        generate_infrastructure_forecast,
        save_forecast_to_database,
        get_project_forecast,
        generate_strategic_warning_if_needed,
        generate_forecasts_for_all_projects,
        AssetType,
        ConditionLevel,
        ForecastConfidence,
    )
    ENGINE_AVAILABLE = True
except ImportError as e:
    ENGINE_AVAILABLE = False
    logging.warning(f"⚠️ Forecasting engine not available: {e}")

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
    tags=["Infrastructure Forecasting"],
    responses={404: {"description": "Not found"}}
)


# ============================================================================
# Pydantic Models
# ============================================================================

class ForecastRequest(BaseModel):
    """Request model for forecast generation"""
    asset_type: str = Field(
        default="road",
        description="Type of asset (road, bridge, pipeline, etc.)"
    )
    forecast_years: int = Field(
        default=10,
        ge=3,
        le=20,
        description="Number of years to forecast (3-20)"
    )
    save_to_database: bool = Field(
        default=True,
        description="Save forecast to database"
    )
    generate_strategic_warning: bool = Field(
        default=True,
        description="Generate early warning if failure < 5 years"
    )


class DegradationCurvePoint(BaseModel):
    """Single point on degradation curve"""
    year: int
    years_from_now: int
    predicted_condition: float
    condition_level: str


class AnalysisComponents(BaseModel):
    """Analysis components transparency"""
    age_analysis: Optional[Dict[str, Any]] = None
    degradation_analysis: Optional[Dict[str, Any]] = None
    environmental_analysis: Optional[Dict[str, Any]] = None
    repair_analysis: Optional[Dict[str, Any]] = None
    stress_analysis: Optional[Dict[str, Any]] = None


class ForecastParameters(BaseModel):
    """Parameters used in forecast calculation"""
    base_degradation_rate_per_year: float
    environmental_stress_factor: float
    operational_stress_factor: float
    maintenance_effectiveness: float
    forecast_years: int


class InfrastructureForecast(BaseModel):
    """Complete infrastructure forecast response"""
    forecast_id: Optional[str] = None
    project_id: str
    asset_id: str
    asset_type: str
    forecast_generated_at: str
    
    # Current state
    current_condition: float
    current_condition_level: str
    
    # Forecast outputs
    remaining_life_years: Optional[int]
    projected_failure_year: Optional[int]
    estimated_replacement_cost: float
    
    # Confidence
    confidence: float
    confidence_level: str
    
    # Degradation curve
    degradation_curve: List[DegradationCurvePoint]
    
    # Transparency (optional)
    analysis_components: Optional[AnalysisComponents] = None
    forecast_parameters: Optional[ForecastParameters] = None


class ForecastSummaryItem(BaseModel):
    """Summary item for critical/strategic forecasts"""
    forecast_id: str
    project_id: str
    project_name: Optional[str]
    remaining_life_years: int
    projected_failure_year: int
    current_condition: float
    estimated_replacement_cost: float
    confidence: float


class ForecastSystemSummary(BaseModel):
    """System-wide forecast summary"""
    total_forecasts: int
    critical_count: int  # < 3 years
    strategic_count: int  # 3-5 years
    long_term_count: int  # > 5 years
    total_estimated_costs_5_years: float
    total_estimated_costs_10_years: float
    avg_confidence: float
    forecasts_by_year: Dict[int, int]


# ============================================================================
# API Endpoints
# ============================================================================

@router.get(
    "/projects/{project_id}/forecast",
    response_model=InfrastructureForecast,
    summary="Get Infrastructure Forecast",
    description="""
    Get long-term infrastructure forecast for a project (3-10 years).
    
    If a recent forecast exists (< 30 days old), returns cached forecast.
    Otherwise, generates a new forecast analyzing:
    - Asset age and expected lifespan
    - Historical degradation trends
    - Environmental anomaly impacts
    - Repair history and maintenance effectiveness
    - Operational stress factors
    
    Returns:
    - Current condition and remaining useful life
    - Projected failure year
    - Multi-year degradation curve
    - Replacement cost estimate
    - Confidence scoring
    """
)
async def get_project_forecast(
    project_id: str,
    asset_type: str = Query(default="road", description="Asset type"),
    forecast_years: int = Query(default=10, ge=3, le=20, description="Years to forecast"),
    force_regenerate: bool = Query(default=False, description="Force regenerate forecast")
):
    """
    Get or generate infrastructure forecast for a project.
    
    Args:
        project_id: UUID of the project
        asset_type: Type of asset (road, bridge, etc.)
        forecast_years: Number of years to forecast
        force_regenerate: Force new forecast generation
    
    Returns:
        Infrastructure forecast with degradation curve
    """
    if not ENGINE_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Forecasting engine is not available"
        )
    
    if not POOL_AVAILABLE or db_pool.get_pool() is None:
        raise HTTPException(
            status_code=503,
            detail="Database connection not available"
        )
    
    try:
        # Check for existing forecast (unless force regenerate)
        if not force_regenerate:
            existing_forecast = await get_project_forecast(project_id)
            
            # If forecast exists and is recent (< 30 days), return it
            if existing_forecast:
                forecast_date = datetime.fromisoformat(existing_forecast['forecast_generated_at'])
                age_days = (datetime.now() - forecast_date).days
                
                if age_days < 30:
                    logger.info(f"Returning cached forecast for project {project_id} (age: {age_days} days)")
                    return InfrastructureForecast(**existing_forecast)
        
        # Generate new forecast
        logger.info(f"Generating new forecast for project {project_id}")
        forecast = await generate_infrastructure_forecast(
            project_id=project_id,
            asset_id=project_id,  # Use project_id as asset_id
            asset_type=asset_type,
            forecast_years=forecast_years
        )
        
        # Save to database
        forecast_id = await save_forecast_to_database(forecast)
        forecast['forecast_id'] = forecast_id
        
        # Generate strategic warning if needed
        await generate_strategic_warning_if_needed(forecast)
        
        return InfrastructureForecast(**forecast)
        
    except Exception as e:
        logger.error(f"Error getting project forecast: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error generating forecast: {str(e)}"
        )


@router.post(
    "/projects/{project_id}/forecast/generate",
    response_model=InfrastructureForecast,
    summary="Generate New Infrastructure Forecast",
    description="""
    Force generation of a new infrastructure forecast for a project.
    
    This endpoint always generates a fresh forecast regardless of existing data.
    Use this when you need the most up-to-date forecast analysis.
    """
)
async def generate_new_forecast(
    project_id: str,
    request: ForecastRequest = ForecastRequest()
):
    """
    Generate new infrastructure forecast for a project.
    
    Args:
        project_id: UUID of the project
        request: Forecast generation parameters
    
    Returns:
        Newly generated infrastructure forecast
    """
    if not ENGINE_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Forecasting engine is not available"
        )
    
    if not POOL_AVAILABLE or db_pool.get_pool() is None:
        raise HTTPException(
            status_code=503,
            detail="Database connection not available"
        )
    
    try:
        logger.info(f"Generating new forecast for project {project_id}")
        
        # Generate forecast
        forecast = await generate_infrastructure_forecast(
            project_id=project_id,
            asset_id=project_id,
            asset_type=request.asset_type,
            forecast_years=request.forecast_years
        )
        
        # Save to database if requested
        if request.save_to_database:
            forecast_id = await save_forecast_to_database(forecast)
            forecast['forecast_id'] = forecast_id
            logger.info(f"Forecast saved: {forecast_id}")
        
        # Generate strategic warning if requested and needed
        if request.generate_strategic_warning:
            await generate_strategic_warning_if_needed(forecast)
        
        return InfrastructureForecast(**forecast)
        
    except Exception as e:
        logger.error(f"Error generating forecast: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error generating forecast: {str(e)}"
        )


@router.get(
    "/forecasts/critical",
    response_model=List[ForecastSummaryItem],
    summary="Get Critical Infrastructure Forecasts",
    description="""
    Get all infrastructure forecasts with failure projected within 3 years.
    
    These are the highest priority assets requiring immediate strategic planning
    and budget allocation.
    
    Results are ordered by remaining life (shortest first) and confidence (highest first).
    """
)
async def get_critical_forecasts(
    limit: int = Query(default=50, ge=1, le=500, description="Maximum results")
):
    """
    Get critical infrastructure forecasts (failure within 3 years).
    
    Args:
        limit: Maximum number of forecasts to return
    
    Returns:
        List of critical infrastructure forecasts
    """
    if not POOL_AVAILABLE or db_pool.get_pool() is None:
        raise HTTPException(
            status_code=503,
            detail="Database connection not available"
        )
    
    try:
        forecasts = await db_pool.fetch("""
            SELECT 
                forecast_id,
                project_id,
                project_name,
                asset_id,
                current_condition,
                remaining_life_years,
                projected_failure_year,
                confidence,
                estimated_replacement_cost
            FROM critical_infrastructure_forecasts
            LIMIT $1
        """, limit)
        
        return [
            ForecastSummaryItem(
                forecast_id=str(f['forecast_id']),
                project_id=str(f['project_id']),
                project_name=f['project_name'],
                remaining_life_years=f['remaining_life_years'],
                projected_failure_year=f['projected_failure_year'],
                current_condition=f['current_condition'],
                estimated_replacement_cost=f['estimated_replacement_cost'],
                confidence=f['confidence']
            )
            for f in forecasts
        ]
        
    except Exception as e:
        logger.error(f"Error fetching critical forecasts: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching critical forecasts: {str(e)}"
        )


@router.get(
    "/forecasts/strategic",
    response_model=List[ForecastSummaryItem],
    summary="Get Strategic Planning Forecasts",
    description="""
    Get infrastructure forecasts requiring strategic planning (failure in 3-5 years).
    
    These assets should be included in mid-term planning and budget cycles.
    """
)
async def get_strategic_forecasts(
    limit: int = Query(default=100, ge=1, le=500, description="Maximum results")
):
    """
    Get strategic planning forecasts (failure in 3-5 years).
    
    Args:
        limit: Maximum number of forecasts to return
    
    Returns:
        List of strategic planning forecasts
    """
    if not POOL_AVAILABLE or db_pool.get_pool() is None:
        raise HTTPException(
            status_code=503,
            detail="Database connection not available"
        )
    
    try:
        forecasts = await db_pool.fetch("""
            SELECT 
                forecast_id,
                project_id,
                project_name,
                asset_id,
                current_condition,
                remaining_life_years,
                projected_failure_year,
                confidence,
                estimated_replacement_cost
            FROM strategic_planning_forecasts
            LIMIT $1
        """, limit)
        
        return [
            ForecastSummaryItem(
                forecast_id=str(f['forecast_id']),
                project_id=str(f['project_id']),
                project_name=f['project_name'],
                remaining_life_years=f['remaining_life_years'],
                projected_failure_year=f['projected_failure_year'],
                current_condition=f['current_condition'],
                estimated_replacement_cost=f['estimated_replacement_cost'],
                confidence=f['confidence']
            )
            for f in forecasts
        ]
        
    except Exception as e:
        logger.error(f"Error fetching strategic forecasts: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching strategic forecasts: {str(e)}"
        )


@router.get(
    "/forecasts/summary",
    response_model=ForecastSystemSummary,
    summary="Get Forecast System Summary",
    description="""
    Get system-wide infrastructure forecast summary statistics.
    
    Provides overview of:
    - Total forecasts and breakdown by urgency
    - Estimated costs for 5-year and 10-year horizons
    - Average forecast confidence
    - Distribution of failures by year
    """
)
async def get_forecast_summary():
    """
    Get system-wide forecast summary.
    
    Returns:
        Summary statistics for all infrastructure forecasts
    """
    if not POOL_AVAILABLE or db_pool.get_pool() is None:
        raise HTTPException(
            status_code=503,
            detail="Database connection not available"
        )
    
    try:
        # Get overall counts
        counts = await db_pool.fetchrow("""
            SELECT 
                COUNT(*) AS total,
                COUNT(*) FILTER (WHERE remaining_life_years <= 3) AS critical,
                COUNT(*) FILTER (WHERE remaining_life_years > 3 AND remaining_life_years <= 5) AS strategic,
                COUNT(*) FILTER (WHERE remaining_life_years > 5) AS long_term,
                AVG(confidence) AS avg_confidence
            FROM latest_project_forecasts
        """)
        
        # Get cost estimates
        costs_5yr = await db_pool.fetchval("""
            SELECT COALESCE(SUM(estimated_replacement_cost), 0)
            FROM latest_project_forecasts
            WHERE remaining_life_years <= 5
        """)
        
        costs_10yr = await db_pool.fetchval("""
            SELECT COALESCE(SUM(estimated_replacement_cost), 0)
            FROM latest_project_forecasts
            WHERE remaining_life_years <= 10
        """)
        
        # Get distribution by year
        by_year = await db_pool.fetch("""
            SELECT 
                projected_failure_year,
                COUNT(*) AS count
            FROM latest_project_forecasts
            WHERE projected_failure_year IS NOT NULL
            GROUP BY projected_failure_year
            ORDER BY projected_failure_year
            LIMIT 20
        """)
        
        forecasts_by_year = {
            row['projected_failure_year']: row['count']
            for row in by_year
        }
        
        return ForecastSystemSummary(
            total_forecasts=counts['total'],
            critical_count=counts['critical'],
            strategic_count=counts['strategic'],
            long_term_count=counts['long_term'],
            total_estimated_costs_5_years=float(costs_5yr),
            total_estimated_costs_10_years=float(costs_10yr),
            avg_confidence=float(counts['avg_confidence']) if counts['avg_confidence'] else 0.0,
            forecasts_by_year=forecasts_by_year
        )
        
    except Exception as e:
        logger.error(f"Error fetching forecast summary: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching forecast summary: {str(e)}"
        )


@router.post(
    "/forecasts/batch-generate",
    summary="Batch Generate Forecasts",
    description="""
    Generate forecasts for all high-risk projects.
    
    This is a batch operation that:
    1. Identifies high-risk projects (risk score >= threshold)
    2. Generates forecasts for each project
    3. Saves forecasts to database
    4. Generates strategic warnings where needed
    
    Use for periodic system-wide forecast updates (e.g., monthly).
    """
)
async def batch_generate_forecasts(
    min_risk_score: int = Query(default=40, ge=0, le=100, description="Minimum risk score"),
    forecast_years: int = Query(default=10, ge=3, le=20, description="Years to forecast")
):
    """
    Batch generate forecasts for all high-risk projects.
    
    Args:
        min_risk_score: Minimum risk score to include
        forecast_years: Number of years to forecast
    
    Returns:
        Summary of batch generation
    """
    if not ENGINE_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Forecasting engine is not available"
        )
    
    if not POOL_AVAILABLE or db_pool.get_pool() is None:
        raise HTTPException(
            status_code=503,
            detail="Database connection not available"
        )
    
    try:
        logger.info(f"Starting batch forecast generation (min_risk_score={min_risk_score})")
        
        forecasts = await generate_forecasts_for_all_projects(
            min_risk_score=min_risk_score,
            forecast_years=forecast_years
        )
        
        # Count by urgency
        critical_count = sum(1 for f in forecasts if f.get('remaining_life_years', 999) <= 3)
        strategic_count = sum(1 for f in forecasts if 3 < f.get('remaining_life_years', 999) <= 5)
        
        return {
            'success': True,
            'total_forecasts_generated': len(forecasts),
            'critical_forecasts': critical_count,
            'strategic_forecasts': strategic_count,
            'min_risk_score_used': min_risk_score,
            'forecast_years': forecast_years,
            'timestamp': datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error in batch forecast generation: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error in batch generation: {str(e)}"
        )


@router.get(
    "/forecasts/health",
    summary="Forecasting Engine Health Check",
    description="Check if the forecasting engine is available and operational."
)
async def health_check():
    """Health check for forecasting engine."""
    return {
        'status': 'available' if ENGINE_AVAILABLE else 'unavailable',
        'engine_loaded': ENGINE_AVAILABLE,
        'database_connected': POOL_AVAILABLE and db_pool.get_pool() is not None,
        'timestamp': datetime.now().isoformat()
    }
