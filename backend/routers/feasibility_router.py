"""
============================================================================
Feasibility Intelligence Router - REST API
============================================================================
Description: REST API endpoints for automated preliminary feasibility studies

Endpoints:
- POST /api/v1/projects/{project_id}/feasibility-report
- GET /api/v1/projects/{project_id}/feasibility-report
- GET /api/v1/feasibility-reports/highly-feasible
- GET /api/v1/feasibility-reports/infeasible
- GET /api/v1/feasibility-reports/summary
- GET /api/v1/feasibility-reports/health

Author: Digital Employees System
Date: March 5, 2026
Phase: 23 - Feasibility Intelligence Engine
============================================================================
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from fastapi import APIRouter, HTTPException, Query, Path
from pydantic import BaseModel, Field, validator
import json

# Database connection
try:
    import db_pool
    POOL_AVAILABLE = True
except ImportError:
    POOL_AVAILABLE = False
    logging.warning("⚠️ Database pool not available")

# Import feasibility engine
try:
    from feasibility_engine import (
        generate_feasibility_report,
        save_feasibility_report,
        get_project_feasibility_report,
        ProjectType,
        FeasibilityRating
    )
    ENGINE_AVAILABLE = True
except ImportError:
    ENGINE_AVAILABLE = False
    logging.error("❌ Feasibility engine not available")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize router
router = APIRouter(prefix="/api/v1", tags=["Feasibility Intelligence"])


# ============================================================================
# Request/Response Models
# ============================================================================

class FeasibilityReportRequest(BaseModel):
    """Request model for generating feasibility report"""
    project_type: str = Field(
        default="road",
        description="Type of infrastructure project"
    )
    analysis_radius_meters: float = Field(
        default=2000.0,
        ge=100.0,
        le=50000.0,
        description="Radius for demand/environmental analysis (100-50000 meters)"
    )
    save_to_database: bool = Field(
        default=True,
        description="Whether to save report to database"
    )
    
    @validator('project_type')
    def validate_project_type(cls, v):
        valid_types = [
            'school', 'hospital', 'park', 'road', 'bridge', 'pipeline',
            'water_facility', 'sewer_facility', 'power_station',
            'commercial', 'residential', 'mixed_use'
        ]
        if v.lower() not in valid_types:
            raise ValueError(f"Invalid project type. Must be one of: {', '.join(valid_types)}")
        return v.lower()


class DemandAnalysisResponse(BaseModel):
    """Demand analysis results"""
    population_within_radius: int
    service_radius_meters: float
    existing_facilities: int
    service_gap: str
    demand_score: float
    demand_level: str
    projected_population_10yr: int
    projected_growth_pct: float
    confidence: float


class LocationAnalysisResponse(BaseModel):
    """Location suitability analysis results"""
    suitability_score: int
    suitability_level: str
    soil_risk: str
    flood_risk: str
    infrastructure_conflicts: int
    infrastructure_proximity: str
    confidence: float


class UrbanContextResponse(BaseModel):
    """Urban context analysis results"""
    connectivity_score: float
    connectivity_level: str
    road_accessibility: str
    residential_proximity: str
    urban_density: str
    confidence: float


class EnvironmentalAnalysisResponse(BaseModel):
    """Environmental impact analysis results"""
    environmental_score: float
    impact_level: str
    environmental_sensitivity: str
    vegetation_coverage: str
    environmental_anomalies: int
    confidence: float


class CostEstimateResponse(BaseModel):
    """Cost estimation breakdown"""
    base_construction_cost: float
    land_preparation_cost: float
    infrastructure_connection_cost: float
    environmental_mitigation_cost: float
    contingency: float
    total_cost: float
    currency: str
    confidence: float


class FeasibilityReportResponse(BaseModel):
    """Complete feasibility report"""
    project_id: str
    project_type: str
    
    # Analysis Components
    demand_analysis: Optional[Dict[str, Any]] = None
    location_analysis: Optional[Dict[str, Any]] = None
    urban_context: Optional[Dict[str, Any]] = None
    environmental_impact: Optional[Dict[str, Any]] = None
    cost_estimate: Optional[Dict[str, Any]] = None
    
    # Summary Scores
    demand_score: float
    site_suitability_score: int
    environmental_score: float
    estimated_total_cost: float
    population_served: int
    
    # Overall Assessment
    feasibility_rating: str
    rating_score: float
    key_risks: List[str]
    recommendations: List[str]
    confidence: float
    
    # Metadata
    analysis_timestamp: str
    analysis_duration_seconds: float
    report_id: Optional[str] = None


class FeasibilityProjectSummary(BaseModel):
    """Summary of project feasibility"""
    project_id: str
    project_name: str
    project_type: str
    feasibility_rating: str
    rating_score: float
    demand_score: float
    estimated_total_cost: float
    population_served: int
    created_at: str


class FeasibilitySummaryStats(BaseModel):
    """System-wide feasibility statistics"""
    feasibility_rating: str
    project_count: int
    avg_rating_score: float
    avg_demand_score: float
    avg_cost: float
    total_cost: float
    avg_population_served: float
    total_population_served: int
    avg_confidence: float


class HealthCheckResponse(BaseModel):
    """Health check for feasibility intelligence system"""
    status: str
    engine_available: bool
    database_available: bool
    timestamp: str
    total_reports: int
    reports_last_24h: int
    avg_analysis_time_seconds: float


# ============================================================================
# Endpoint 1: Generate Feasibility Report
# ============================================================================

@router.post(
    "/projects/{project_id}/feasibility-report",
    response_model=FeasibilityReportResponse,
    summary="Generate Feasibility Report",
    description="""
    Generate comprehensive preliminary feasibility study for an infrastructure project.
    
    **Analysis Components:**
    - **Demand Analysis:** Population served, service gaps, growth projections
    - **Location Analysis:** Site suitability, soil/flood risks, infrastructure
    - **Urban Context:** City expansion, road access, residential proximity
    - **Environmental Impact:** Vegetation coverage, heat risk, sensitivity
    - **Cost Estimation:** Land prep, construction, connections, mitigation
    
    **Returns:**
    - Feasibility rating (HIGHLY_FEASIBLE, FEASIBLE, CONDITIONALLY_FEASIBLE, NOT_FEASIBLE, REQUIRES_FURTHER_STUDY)
    - Composite score (0-100)
    - Key risks and actionable recommendations
    - Cost estimates with breakdown
    """,
    responses={
        200: {"description": "Feasibility report generated successfully"},
        404: {"description": "Project not found"},
        500: {"description": "Analysis failed"}
    }
)
async def generate_project_feasibility_report(
    project_id: str = Path(..., description="UUID of the project to analyze"),
    request: FeasibilityReportRequest = FeasibilityReportRequest()
):
    """
    Generate automated preliminary feasibility study for infrastructure project.
    """
    if not ENGINE_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Feasibility engine not available"
        )
    
    logger.info(f"📊 Generating feasibility report: project_id={project_id}, type={request.project_type}")
    
    try:
        # Generate feasibility report
        report = await generate_feasibility_report(
            project_id=project_id,
            project_type=request.project_type,
            analysis_radius_meters=request.analysis_radius_meters
        )
        
        if not report or 'error' in report:
            error_msg = report.get('error', 'Unknown error') if report else 'Failed to generate report'
            raise HTTPException(
                status_code=500,
                detail=f"Feasibility analysis failed: {error_msg}"
            )
        
        # Save to database if requested
        report_id = None
        if request.save_to_database and POOL_AVAILABLE:
            try:
                report_id = await save_feasibility_report(report)
                if report_id:
                    report['report_id'] = report_id
                    logger.info(f"✅ Saved feasibility report: {report_id}")
            except Exception as save_error:
                logger.error(f"⚠️ Failed to save report: {save_error}")
                # Continue without saving - don't fail the entire request
        
        # Format response
        response = FeasibilityReportResponse(
            project_id=report['project_id'],
            project_type=report['project_type'],
            demand_analysis=report.get('demand_analysis'),
            location_analysis=report.get('location_analysis'),
            urban_context=report.get('urban_context'),
            environmental_impact=report.get('environmental_impact'),
            cost_estimate=report.get('cost_estimate'),
            demand_score=report['demand_score'],
            site_suitability_score=report['site_suitability_score'],
            environmental_score=report['environmental_score'],
            estimated_total_cost=report['estimated_total_cost'],
            population_served=report['population_served'],
            feasibility_rating=report['feasibility_rating'],
            rating_score=report['rating_score'],
            key_risks=report['key_risks'],
            recommendations=report['recommendations'],
            confidence=report['confidence'],
            analysis_timestamp=report['analysis_timestamp'],
            analysis_duration_seconds=report['analysis_duration_seconds'],
            report_id=report_id
        )
        
        logger.info(f"✅ Feasibility report complete: Rating={report['feasibility_rating']}, Score={report['rating_score']}")
        
        return response
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Feasibility report generation failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal error during feasibility analysis: {str(e)}"
        )


# ============================================================================
# Endpoint 2: Get Project Feasibility Report
# ============================================================================

@router.get(
    "/projects/{project_id}/feasibility-report",
    response_model=FeasibilityReportResponse,
    summary="Get Latest Feasibility Report",
    description="Retrieve the most recent feasibility report for a project"
)
async def get_latest_feasibility_report(
    project_id: str = Path(..., description="UUID of the project")
):
    """
    Get latest feasibility report for a project from database.
    """
    if not POOL_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Database not available"
        )
    
    try:
        # Query database for latest report
        sql_query = """
            SELECT 
                report_id,
                project_id,
                project_type,
                demand_score,
                site_suitability_score,
                connectivity_score,
                environmental_score,
                estimated_total_cost,
                population_served,
                service_radius_meters,
                existing_facilities_count,
                service_gap_level,
                land_preparation_cost,
                construction_cost,
                infrastructure_connection_cost,
                environmental_mitigation_cost,
                contingency_cost,
                soil_risk,
                flood_risk,
                infrastructure_conflicts,
                environmental_sensitivity,
                feasibility_rating,
                rating_score,
                key_risks,
                recommendations,
                confidence,
                analysis_duration_seconds,
                analysis_timestamp,
                demand_analysis_data,
                location_analysis_data,
                urban_context_data,
                environmental_analysis_data,
                cost_breakdown_data
            FROM project_feasibility_reports
            WHERE project_id = $1
            ORDER BY created_at DESC
            LIMIT 1
        """
        
        row = await db_pool.fetchrow(sql_query, project_id)
        
        if not row:
            raise HTTPException(
                status_code=404,
                detail=f"No feasibility report found for project {project_id}"
            )
        
        # Parse JSONB fields
        key_risks = json.loads(row['key_risks']) if isinstance(row['key_risks'], str) else row['key_risks']
        recommendations = json.loads(row['recommendations']) if isinstance(row['recommendations'], str) else row['recommendations']
        
        response = FeasibilityReportResponse(
            project_id=str(row['project_id']),
            project_type=row['project_type'],
            demand_analysis=row.get('demand_analysis_data'),
            location_analysis=row.get('location_analysis_data'),
            urban_context=row.get('urban_context_data'),
            environmental_impact=row.get('environmental_analysis_data'),
            cost_estimate=row.get('cost_breakdown_data'),
            demand_score=float(row['demand_score']),
            site_suitability_score=int(row['site_suitability_score']),
            environmental_score=float(row['environmental_score']),
            estimated_total_cost=float(row['estimated_total_cost']),
            population_served=int(row['population_served']),
            feasibility_rating=row['feasibility_rating'],
            rating_score=float(row['rating_score']),
            key_risks=key_risks,
            recommendations=recommendations,
            confidence=float(row['confidence']),
            analysis_timestamp=row['analysis_timestamp'].isoformat(),
            analysis_duration_seconds=float(row['analysis_duration_seconds']) if row['analysis_duration_seconds'] else 0.0,
            report_id=str(row['report_id'])
        )
        
        return response
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Failed to retrieve feasibility report: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Database error: {str(e)}"
        )


# ============================================================================
# Endpoint 3: Get Highly Feasible Projects
# ============================================================================

@router.get(
    "/feasibility-reports/highly-feasible",
    response_model=List[FeasibilityProjectSummary],
    summary="Get Highly Feasible Projects",
    description="Retrieve projects with HIGHLY_FEASIBLE or FEASIBLE ratings - priority for investment"
)
async def get_highly_feasible_projects(
    limit: int = Query(20, ge=1, le=100, description="Maximum number of results"),
    min_rating_score: float = Query(70.0, ge=0, le=100, description="Minimum rating score"),
    min_confidence: float = Query(0.6, ge=0, le=1.0, description="Minimum confidence threshold")
):
    """
    Get list of highly feasible projects - best investment opportunities.
    """
    if not POOL_AVAILABLE:
        raise HTTPException(status_code=503, detail="Database not available")
    
    try:
        sql_query = """
            SELECT 
                pfr.project_id,
                p.name AS project_name,
                pfr.project_type,
                pfr.feasibility_rating,
                pfr.rating_score,
                pfr.demand_score,
                pfr.estimated_total_cost,
                pfr.population_served,
                pfr.created_at
            FROM v_highly_feasible_projects pfr
            JOIN projects p ON pfr.project_id = p.id
            WHERE pfr.rating_score >= $1
              AND pfr.confidence >= $2
            ORDER BY pfr.rating_score DESC, pfr.demand_score DESC
            LIMIT $3
        """
        
        rows = await db_pool.fetch(sql_query, min_rating_score, min_confidence, limit)
        
        results = [
            FeasibilityProjectSummary(
                project_id=str(row['project_id']),
                project_name=row['project_name'],
                project_type=row['project_type'],
                feasibility_rating=row['feasibility_rating'],
                rating_score=float(row['rating_score']),
                demand_score=float(row['demand_score']),
                estimated_total_cost=float(row['estimated_total_cost']),
                population_served=int(row['population_served']),
                created_at=row['created_at'].isoformat()
            )
            for row in rows
        ]
        
        logger.info(f"✅ Retrieved {len(results)} highly feasible projects")
        return results
    
    except Exception as e:
        logger.error(f"❌ Failed to retrieve highly feasible projects: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Endpoint 4: Get Infeasible Projects
# ============================================================================

@router.get(
    "/feasibility-reports/infeasible",
    response_model=List[FeasibilityProjectSummary],
    summary="Get Infeasible Projects",
    description="Retrieve projects with NOT_FEASIBLE rating - recommend cancellation or relocation"
)
async def get_infeasible_projects(
    limit: int = Query(20, ge=1, le=100, description="Maximum number of results")
):
    """
    Get list of infeasible projects - should not proceed.
    """
    if not POOL_AVAILABLE:
        raise HTTPException(status_code=503, detail="Database not available")
    
    try:
        sql_query = """
            SELECT 
                pfr.project_id,
                p.name AS project_name,
                pfr.project_type,
                pfr.feasibility_rating,
                pfr.rating_score,
                pfr.demand_score,
                pfr.estimated_total_cost,
                pfr.population_served,
                pfr.created_at
            FROM v_infeasible_projects pfr
            JOIN projects p ON pfr.project_id = p.id
            ORDER BY pfr.created_at DESC
            LIMIT $1
        """
        
        rows = await db_pool.fetch(sql_query, limit)
        
        results = [
            FeasibilityProjectSummary(
                project_id=str(row['project_id']),
                project_name=row['project_name'],
                project_type=row['project_type'],
                feasibility_rating=row['feasibility_rating'],
                rating_score=float(row['rating_score']),
                demand_score=float(row['demand_score']),
                estimated_total_cost=float(row['estimated_total_cost']),
                population_served=int(row['population_served']),
                created_at=row['created_at'].isoformat()
            )
            for row in rows
        ]
        
        logger.info(f"✅ Retrieved {len(results)} infeasible projects")
        return results
    
    except Exception as e:
        logger.error(f"❌ Failed to retrieve infeasible projects: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Endpoint 5: Get Feasibility Summary Statistics
# ============================================================================

@router.get(
    "/feasibility-reports/summary",
    response_model=List[FeasibilitySummaryStats],
    summary="Get Feasibility Summary Statistics",
    description="Aggregate statistics across all feasibility ratings"
)
async def get_feasibility_summary():
    """
    Get system-wide feasibility statistics by rating.
    """
    if not POOL_AVAILABLE:
        raise HTTPException(status_code=503, detail="Database not available")
    
    try:
        sql_query = """
            SELECT 
                feasibility_rating,
                project_count,
                avg_rating_score,
                avg_demand_score,
                avg_cost,
                total_cost,
                avg_population_served,
                total_population_served,
                avg_confidence
            FROM v_feasibility_summary_stats
            ORDER BY 
                CASE feasibility_rating
                    WHEN 'HIGHLY_FEASIBLE' THEN 1
                    WHEN 'FEASIBLE' THEN 2
                    WHEN 'CONDITIONALLY_FEASIBLE' THEN 3
                    WHEN 'NOT_FEASIBLE' THEN 4
                    WHEN 'REQUIRES_FURTHER_STUDY' THEN 5
                END
        """
        
        rows = await db_pool.fetch(sql_query)
        
        results = [
            FeasibilitySummaryStats(
                feasibility_rating=row['feasibility_rating'],
                project_count=int(row['project_count']),
                avg_rating_score=round(float(row['avg_rating_score']), 2),
                avg_demand_score=round(float(row['avg_demand_score']), 2),
                avg_cost=round(float(row['avg_cost']), 2),
                total_cost=round(float(row['total_cost']), 2),
                avg_population_served=round(float(row['avg_population_served']), 0),
                total_population_served=int(row['total_population_served']),
                avg_confidence=round(float(row['avg_confidence']), 3)
            )
            for row in rows
        ]
        
        logger.info(f"✅ Retrieved feasibility summary statistics: {len(results)} rating levels")
        return results
    
    except Exception as e:
        logger.error(f"❌ Failed to retrieve summary statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Endpoint 6: Health Check
# ============================================================================

@router.get(
    "/feasibility-reports/health",
    response_model=HealthCheckResponse,
    summary="Health Check",
    description="Check status of feasibility intelligence system"
)
async def feasibility_health_check():
    """
    Health check for feasibility intelligence system.
    """
    try:
        # Check database connectivity
        total_reports = 0
        reports_last_24h = 0
        avg_analysis_time = 0.0
        
        if POOL_AVAILABLE:
            try:
                # Count total reports
                total_reports = await db_pool.fetchval(
                    "SELECT COUNT(*) FROM project_feasibility_reports"
                )
                
                # Count recent reports
                reports_last_24h = await db_pool.fetchval(
                    """
                    SELECT COUNT(*) 
                    FROM project_feasibility_reports 
                    WHERE created_at >= NOW() - INTERVAL '24 hours'
                    """
                )
                
                # Average analysis time
                avg_time_row = await db_pool.fetchval(
                    """
                    SELECT AVG(analysis_duration_seconds) 
                    FROM project_feasibility_reports 
                    WHERE created_at >= NOW() - INTERVAL '7 days'
                      AND analysis_duration_seconds IS NOT NULL
                    """
                )
                avg_analysis_time = round(float(avg_time_row), 2) if avg_time_row else 0.0
                
            except Exception as db_error:
                logger.error(f"Database health check failed: {db_error}")
        
        return HealthCheckResponse(
            status="healthy" if ENGINE_AVAILABLE and POOL_AVAILABLE else "degraded",
            engine_available=ENGINE_AVAILABLE,
            database_available=POOL_AVAILABLE,
            timestamp=datetime.utcnow().isoformat(),
            total_reports=total_reports,
            reports_last_24h=reports_last_24h,
            avg_analysis_time_seconds=avg_analysis_time
        )
    
    except Exception as e:
        logger.error(f"❌ Health check failed: {e}")
        return HealthCheckResponse(
            status="unhealthy",
            engine_available=ENGINE_AVAILABLE,
            database_available=POOL_AVAILABLE,
            timestamp=datetime.utcnow().isoformat(),
            total_reports=0,
            reports_last_24h=0,
            avg_analysis_time_seconds=0.0
        )


# ============================================================================
# Module Exports
# ============================================================================

__all__ = ['router']
