"""
============================================================================
PHASE 24: URBAN AND ENVIRONMENTAL INTELLIGENCE ROUTER
============================================================================
Purpose: REST API endpoints for environmental and urban services analysis
Endpoints:
    - GET /api/v1/areas/{id}/environmental-analysis
    - GET /api/v1/areas/{id}/urban-services-analysis
    - GET /api/v1/environmental-analysis/critical-areas
    - GET /api/v1/environmental-analysis/summary
    - GET /api/v1/environmental-analysis/health
============================================================================
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import asyncpg
import logging
import time

# Database connection
try:
    import db_pool
    POOL_AVAILABLE = True
except ImportError:
    POOL_AVAILABLE = False
    logging.warning("⚠️ Database pool not available")

# Import the urban environment engine
from urban_environment_engine import (
    analyze_urban_environment,
    RiskLevel,
    QualityLevel,
    ServiceCoverage
)

# Configure logging
logger = logging.getLogger(__name__)

# Initialize router
router = APIRouter(
    prefix="/api/v1",
    tags=["Urban & Environmental Intelligence"]
)

# ============================================================================
# PYDANTIC MODELS - REQUEST
# ============================================================================

class EnvironmentalAnalysisRequest(BaseModel):
    """Request parameters for environmental analysis"""
    buffer_meters: int = Field(
        default=5000,
        ge=500,
        le=50000,
        description="Buffer radius in meters for analysis (500-50,000m)"
    )
    save_to_database: bool = Field(
        default=True,
        description="Whether to save analysis results to database"
    )

# ============================================================================
# PYDANTIC MODELS - RESPONSE COMPONENTS
# ============================================================================

class GreenCoverageResponse(BaseModel):
    """Green coverage analysis results"""
    tree_count: int
    tree_density_per_km2: float
    parks_count: int
    green_coverage_percentage: float
    average_ndvi: Optional[float]
    vegetation_quality: str
    green_space_ratio: float
    confidence: float

class HeatIslandLocation(BaseModel):
    """Heat island location details"""
    location_wkt: str
    severity: str
    temperature_celsius: float
    confidence_score: float

class UrbanHeatResponse(BaseModel):
    """Urban heat analysis results"""
    average_temperature_celsius: float
    max_temperature_celsius: float
    temperature_variability: float
    heat_risk_level: str
    heat_islands_detected: int
    heat_island_locations: List[HeatIslandLocation]
    confidence: float

class EnvironmentalIssue(BaseModel):
    """Major environmental issue details"""
    issue_type: str
    severity: str
    location_wkt: str
    description: str
    confidence_score: float

class EnvironmentalQualityResponse(BaseModel):
    """Environmental quality analysis results"""
    air_quality_index: float
    air_quality_category: str
    waste_sites_nearby: int
    environmental_hazards: int
    quality_level: str
    anomalies_detected: int
    major_issues: List[EnvironmentalIssue]
    confidence: float

class ServiceRatio(BaseModel):
    """Service ratio per 10,000 population"""
    schools: float
    hospitals: float
    parks: float
    water_facilities: float
    sewer_facilities: float
    public_transport: float

class CoverageAssessment(BaseModel):
    """Service coverage assessment"""
    schools: str
    hospitals: str
    parks: str
    water_facilities: str
    sewer_facilities: str
    public_transport: str

class ServicesDistributionResponse(BaseModel):
    """Urban services distribution analysis results"""
    schools_count: int
    hospitals_count: int
    parks_count: int
    water_facilities_count: int
    sewer_facilities_count: int
    public_transport_stations: int
    total_services: int
    service_density_per_km2: float
    estimated_population: int
    service_ratios_per_10k: ServiceRatio
    coverage_assessment: CoverageAssessment
    confidence: float

class ServiceDistances(BaseModel):
    """Average distances to services in meters"""
    school_distance_m: Optional[float]
    hospital_distance_m: Optional[float]
    park_distance_m: Optional[float]

class AccessibilityResponse(BaseModel):
    """Accessibility analysis results"""
    accessibility_score: float
    accessibility_level: str
    road_connectivity: str
    average_distances_to_services: ServiceDistances
    service_coverage_gaps: List[str]
    confidence: float

class PriorityAction(BaseModel):
    """Priority action with urgency level"""
    priority: int
    urgency: str
    category: str
    action: str
    expected_impact: str

# ============================================================================
# PYDANTIC MODELS - MAIN RESPONSES
# ============================================================================

class EnvironmentalAnalysisResponse(BaseModel):
    """Complete environmental analysis response"""
    analysis_id: Optional[str] = None
    area_id: str
    area_name: Optional[str] = None
    area_size_km2: float
    
    # Analysis Components
    green_coverage: GreenCoverageResponse
    urban_heat: UrbanHeatResponse
    environmental_quality: EnvironmentalQualityResponse
    services_distribution: ServicesDistributionResponse
    accessibility: AccessibilityResponse
    
    # Overall Scores
    environmental_score: float
    urban_quality_score: float
    
    # Recommendations
    recommendations: List[str]
    priority_actions: List[PriorityAction]
    
    # Metadata
    buffer_meters: int
    analysis_duration_seconds: float
    analyzed_at: datetime
    status: str = "success"

class UrbanServicesAnalysisResponse(BaseModel):
    """Urban services and accessibility analysis response"""
    analysis_id: Optional[str] = None
    area_id: str
    area_name: Optional[str] = None
    area_size_km2: float
    
    # Service Analysis
    services_distribution: ServicesDistributionResponse
    accessibility: AccessibilityResponse
    
    # Metadata
    buffer_meters: int
    analyzed_at: datetime
    status: str = "success"

class CriticalAreaSummary(BaseModel):
    """Summary of critical environmental area"""
    area_id: str
    area_name: Optional[str]
    priority_level: int
    primary_issue: str
    environmental_score: float
    urban_quality_score: float
    heat_risk_level: str
    air_quality_index: float
    critical_gaps_count: int
    analysis_date: datetime

class EnvironmentalSummaryStats(BaseModel):
    """System-wide environmental statistics"""
    total_areas_analyzed: int
    total_analyses: int
    analyses_last_30_days: int
    avg_environmental_score: float
    avg_urban_quality_score: float
    critical_heat_risk_areas: int
    poor_air_quality_areas: int
    low_green_coverage_areas: int
    total_service_gaps: int
    areas_with_critical_gaps: int
    latest_analysis_date: Optional[datetime]

class HealthCheckResponse(BaseModel):
    """Health check response"""
    status: str
    engine_available: bool
    database_available: bool
    total_analyses: int
    latest_analysis_date: Optional[datetime]
    timestamp: datetime

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

async def get_area_name(conn: asyncpg.Connection, area_id: str) -> Optional[str]:
    """Get area name from projects table"""
    try:
        result = await conn.fetchval(
            """
            SELECT project_name 
            FROM projects 
            WHERE project_id = $1
            LIMIT 1
            """,
            area_id
        )
        return result
    except Exception as e:
        logger.warning(f"Could not fetch area name for {area_id}: {e}")
        return None

def convert_analysis_to_response(
    analysis: Dict[str, Any],
    analysis_id: Optional[str] = None
) -> EnvironmentalAnalysisResponse:
    """Convert engine analysis dict to Pydantic response model"""
    
    # Convert green coverage
    green_coverage = GreenCoverageResponse(**analysis['green_coverage'])
    
    # Convert urban heat with heat island locations
    heat_data = analysis['urban_heat'].copy()
    heat_islands = [
        HeatIslandLocation(
            location_wkt=hi['location'],
            severity=hi['severity'],
            temperature_celsius=hi['temperature'],
            confidence_score=hi['confidence']
        )
        for hi in heat_data.get('heat_island_locations', [])
    ]
    heat_data['heat_island_locations'] = heat_islands
    urban_heat = UrbanHeatResponse(**heat_data)
    
    # Convert environmental quality with major issues
    env_data = analysis['environmental_quality'].copy()
    major_issues = [
        EnvironmentalIssue(
            issue_type=issue['issue_type'],
            severity=issue['severity'],
            location_wkt=issue['location'],
            description=issue['description'],
            confidence_score=issue['confidence_score']
        )
        for issue in env_data.get('major_issues', [])
    ]
    env_data['major_issues'] = major_issues
    environmental_quality = EnvironmentalQualityResponse(**env_data)
    
    # Convert services distribution
    services_data = analysis['services_distribution'].copy()
    services_data['service_ratios_per_10k'] = ServiceRatio(
        **services_data['service_ratios_per_10k']
    )
    services_data['coverage_assessment'] = CoverageAssessment(
        **services_data['coverage_assessment']
    )
    services_distribution = ServicesDistributionResponse(**services_data)
    
    # Convert accessibility
    access_data = analysis['accessibility'].copy()
    access_data['average_distances_to_services'] = ServiceDistances(
        **access_data['average_distances_to_services']
    )
    accessibility = AccessibilityResponse(**access_data)
    
    # Convert priority actions
    priority_actions = [
        PriorityAction(**action)
        for action in analysis.get('priority_actions', [])
    ]
    
    return EnvironmentalAnalysisResponse(
        analysis_id=analysis_id,
        area_id=analysis['area_id'],
        area_name=analysis.get('area_name'),
        area_size_km2=analysis['area_size_km2'],
        green_coverage=green_coverage,
        urban_heat=urban_heat,
        environmental_quality=environmental_quality,
        services_distribution=services_distribution,
        accessibility=accessibility,
        environmental_score=analysis['environmental_score'],
        urban_quality_score=analysis['urban_quality_score'],
        recommendations=analysis['recommendations'],
        priority_actions=priority_actions,
        buffer_meters=analysis['buffer_meters'],
        analysis_duration_seconds=analysis.get('analysis_duration_seconds', 0),
        analyzed_at=datetime.now()
    )

# ============================================================================
# ENDPOINTS
# ============================================================================

@router.get(
    "/areas/{area_id}/environmental-analysis",
    response_model=EnvironmentalAnalysisResponse,
    summary="Get Environmental Analysis",
    description="Analyze environmental conditions for an area including green coverage, urban heat, air quality, services, and accessibility"
)
async def get_environmental_analysis(
    area_id: str,
    buffer_meters: int = Query(
        default=5000,
        ge=500,
        le=50000,
        description="Buffer radius in meters"
    ),
    save_to_database: bool = Query(
        default=True,
        description="Save results to database"
    )
):
    """
    Comprehensive environmental analysis for an urban area.
    
    Analyzes:
    - Green Coverage: Tree density, NDVI, vegetation quality
    - Urban Heat: Temperature, heat islands, heat risk
    - Environmental Quality: Air quality index, waste sites, hazards
    - Services Distribution: Schools, hospitals, parks, utilities
    - Accessibility: Road connectivity, service distances, coverage gaps
    
    Returns overall environmental and urban quality scores with recommendations.
    """
    
    if not POOL_AVAILABLE:
        raise HTTPException(status_code=500, detail="Database connection not available")
    
    try:
        async with db_pool.acquire() as conn:
            # Get area name
            area_name = await get_area_name(conn, area_id)
            
            # Run environmental analysis
            logger.info(f"Starting environmental analysis for area {area_id}")
            start_time = time.time()
            
            analysis = await analyze_urban_environment(
                conn=conn,
                area_id=area_id,
                area_geometry=None,  # Will be fetched by engine
                buffer_meters=buffer_meters
            )
            
            duration = time.time() - start_time
            analysis['analysis_duration_seconds'] = duration
            analysis['area_name'] = area_name
            
            # Check if analysis was successful
            if analysis.get('status') == 'error':
                raise HTTPException(
                    status_code=404,
                    detail=analysis.get('message', 'Area not found or analysis failed')
                )
            
            # Save to database if requested
            analysis_id = None
            if save_to_database:
                from urban_environment_engine import (
                    save_environmental_analysis,
                    save_services_analysis
                )
                
                try:
                    env_id = await save_environmental_analysis(conn, analysis)
                    services_id = await save_services_analysis(conn, analysis)
                    analysis_id = env_id
                    logger.info(f"Saved analysis to database: {analysis_id}")
                except Exception as e:
                    logger.error(f"Failed to save analysis to database: {e}")
                    # Don't fail the request if saving fails
            
            # Convert to response model
            response = convert_analysis_to_response(analysis, analysis_id)
            
            logger.info(
                f"Environmental analysis completed for {area_id}: "
                f"ENV={response.environmental_score:.1f}, "
                f"URBAN={response.urban_quality_score:.1f}, "
                f"Duration={duration:.2f}s"
            )
            
            return response
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in environmental analysis: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Environmental analysis failed: {str(e)}"
        )

@router.get(
    "/areas/{area_id}/urban-services-analysis",
    response_model=UrbanServicesAnalysisResponse,
    summary="Get Urban Services Analysis",
    description="Analyze urban services distribution and accessibility for an area"
)
async def get_urban_services_analysis(
    area_id: str,
    buffer_meters: int = Query(
        default=5000,
        ge=500,
        le=50000,
        description="Buffer radius in meters"
    ),
    save_to_database: bool = Query(
        default=True,
        description="Save results to database"
    )
):
    """
    Urban services distribution and accessibility analysis.
    
    Analyzes:
    - Service Distribution: Count and density of urban services
    - Service Ratios: Per 10,000 population compared to standards
    - Coverage Assessment: EXCELLENT/ADEQUATE/INSUFFICIENT/CRITICAL_GAP
    - Accessibility: Road connectivity, distances to services, coverage gaps
    
    Returns service counts, accessibility scores, and identifies coverage gaps.
    """
    
    if not db_pool:
        raise HTTPException(status_code=500, detail="Database connection not available")
    
    try:
        async with db_pool.acquire() as conn:
            # Get area name
            area_name = await get_area_name(conn, area_id)
            
            # Run full analysis (needed for services + accessibility)
            logger.info(f"Starting services analysis for area {area_id}")
            
            analysis = await analyze_urban_environment(
                conn=conn,
                area_id=area_id,
                area_geometry=None,
                buffer_meters=buffer_meters
            )
            
            if analysis.get('status') == 'error':
                raise HTTPException(
                    status_code=404,
                    detail=analysis.get('message', 'Area not found or analysis failed')
                )
            
            # Save to database if requested
            analysis_id = None
            if save_to_database:
                from urban_environment_engine import save_services_analysis
                
                try:
                    analysis_id = await save_services_analysis(conn, analysis)
                    logger.info(f"Saved services analysis to database: {analysis_id}")
                except Exception as e:
                    logger.error(f"Failed to save services analysis: {e}")
            
            # Convert services and accessibility data
            services_data = analysis['services_distribution'].copy()
            services_data['service_ratios_per_10k'] = ServiceRatio(
                **services_data['service_ratios_per_10k']
            )
            services_data['coverage_assessment'] = CoverageAssessment(
                **services_data['coverage_assessment']
            )
            services_distribution = ServicesDistributionResponse(**services_data)
            
            access_data = analysis['accessibility'].copy()
            access_data['average_distances_to_services'] = ServiceDistances(
                **access_data['average_distances_to_services']
            )
            accessibility = AccessibilityResponse(**access_data)
            
            response = UrbanServicesAnalysisResponse(
                analysis_id=analysis_id,
                area_id=area_id,
                area_name=area_name,
                area_size_km2=analysis['area_size_km2'],
                services_distribution=services_distribution,
                accessibility=accessibility,
                buffer_meters=buffer_meters,
                analyzed_at=datetime.now()
            )
            
            logger.info(
                f"Services analysis completed for {area_id}: "
                f"Services={services_distribution.total_services}, "
                f"Accessibility={accessibility.accessibility_score:.1f}"
            )
            
            return response
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in services analysis: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Services analysis failed: {str(e)}"
        )

@router.get(
    "/environmental-analysis/critical-areas",
    response_model=List[CriticalAreaSummary],
    summary="Get Critical Environmental Areas",
    description="List areas with critical environmental conditions requiring immediate attention"
)
async def get_critical_areas(
    limit: int = Query(default=20, ge=1, le=100, description="Maximum results")
):
    """
    Retrieve areas with critical environmental conditions.
    
    Returns areas with:
    - High or critical heat risk
    - Poor air quality (AQI > 150)
    - Low green coverage (< 15%)
    - Low environmental or urban quality scores (< 40)
    
    Results sorted by priority level and scores.
    """
    
    if not db_pool:
        raise HTTPException(status_code=500, detail="Database connection not available")
    
    try:
        async with db_pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT 
                    area_id,
                    area_name,
                    priority_level,
                    primary_issue,
                    environmental_score,
                    urban_quality_score,
                    heat_risk_level,
                    air_quality_index,
                    critical_gaps_count,
                    created_at AS analysis_date
                FROM v_critical_environmental_areas
                ORDER BY priority_level ASC, environmental_score ASC
                LIMIT $1
                """,
                limit
            )
            
            results = [
                CriticalAreaSummary(
                    area_id=row['area_id'],
                    area_name=row['area_name'],
                    priority_level=row['priority_level'],
                    primary_issue=row['primary_issue'],
                    environmental_score=float(row['environmental_score'] or 0),
                    urban_quality_score=float(row['urban_quality_score'] or 0),
                    heat_risk_level=row['heat_risk_level'],
                    air_quality_index=float(row['air_quality_index'] or 0),
                    critical_gaps_count=row['critical_gaps_count'] or 0,
                    analysis_date=row['analysis_date']
                )
                for row in rows
            ]
            
            logger.info(f"Retrieved {len(results)} critical environmental areas")
            return results
            
    except Exception as e:
        logger.error(f"Error retrieving critical areas: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve critical areas: {str(e)}"
        )

@router.get(
    "/environmental-analysis/summary",
    response_model=EnvironmentalSummaryStats,
    summary="Get Environmental Analysis Summary",
    description="Get system-wide environmental analysis statistics"
)
async def get_environmental_summary():
    """
    System-wide environmental analysis statistics.
    
    Returns:
    - Total areas and analyses count
    - Average environmental and urban quality scores
    - Count of areas with critical conditions
    - Service gap statistics
    """
    
    if not db_pool:
        raise HTTPException(status_code=500, detail="Database connection not available")
    
    try:
        async with db_pool.acquire() as conn:
            row = await conn.fetchrow("SELECT * FROM get_environmental_summary_stats()")
            
            if not row:
                return EnvironmentalSummaryStats(
                    total_areas_analyzed=0,
                    total_analyses=0,
                    analyses_last_30_days=0,
                    avg_environmental_score=0,
                    avg_urban_quality_score=0,
                    critical_heat_risk_areas=0,
                    poor_air_quality_areas=0,
                    low_green_coverage_areas=0,
                    total_service_gaps=0,
                    areas_with_critical_gaps=0,
                    latest_analysis_date=None
                )
            
            return EnvironmentalSummaryStats(
                total_areas_analyzed=row['total_areas_analyzed'],
                total_analyses=row['total_analyses'],
                analyses_last_30_days=row['analyses_last_30_days'],
                avg_environmental_score=float(row['avg_environmental_score'] or 0),
                avg_urban_quality_score=float(row['avg_urban_quality_score'] or 0),
                critical_heat_risk_areas=row['critical_heat_risk_areas'],
                poor_air_quality_areas=row['poor_air_quality_areas'],
                low_green_coverage_areas=row['low_green_coverage_areas'],
                total_service_gaps=row['total_service_gaps'],
                areas_with_critical_gaps=row['areas_with_critical_gaps'],
                latest_analysis_date=row['latest_analysis_date']
            )
            
    except Exception as e:
        logger.error(f"Error retrieving environmental summary: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve summary: {str(e)}"
        )

@router.get(
    "/environmental-analysis/health",
    response_model=HealthCheckResponse,
    summary="Health Check",
    description="Check health status of Urban & Environmental Intelligence Engine"
)
async def health_check():
    """
    Health check endpoint for monitoring.
    
    Returns:
    - Engine availability status
    - Database connectivity status
    - Total analyses count
    - Latest analysis timestamp
    """
    
    engine_available = True
    database_available = False
    total_analyses = 0
    latest_analysis_date = None
    
    # Check database
    if POOL_AVAILABLE:
        try:
            async with db_pool.acquire() as conn:
                result = await conn.fetchrow(
                    """
                    SELECT 
                        COUNT(*) as total,
                        MAX(created_at) as latest
                    FROM urban_environment_metrics
                    """
                )
                database_available = True
                total_analyses = result['total']
                latest_analysis_date = result['latest']
        except Exception as e:
            logger.error(f"Health check database error: {e}")
            database_available = False
    
    status = "healthy" if (engine_available and database_available) else "degraded"
    
    return HealthCheckResponse(
        status=status,
        engine_available=engine_available,
        database_available=database_available,
        total_analyses=total_analyses,
        latest_analysis_date=latest_analysis_date,
        timestamp=datetime.now()
    )

# ============================================================================
# ROUTER INITIALIZATION
# ============================================================================

logger.info("✓ Urban and Environmental Intelligence Router initialized")
