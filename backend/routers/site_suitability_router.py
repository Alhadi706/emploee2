"""
============================================================================
Site Suitability Intelligence Router
============================================================================
Description: REST API endpoints for site suitability analysis
Evaluates location suitability for infrastructure projects

Author: Digital Employees System
Date: March 5, 2026

Endpoints:
- POST /api/v1/site-suitability/analyze - Analyze site suitability
- GET /api/v1/site-suitability/project/{id} - Get project suitability
- GET /api/v1/site-suitability/unsuitable - List unsuitable sites
- GET /api/v1/site-suitability/suitable - List suitable sites  
- GET /api/v1/site-suitability/summary - System-wide summary
============================================================================
"""

from fastapi import APIRouter, HTTPException, Query, Path, Body
from pydantic import BaseModel, Field
from typing import Optional, Dict, List, Any
from datetime import datetime
import logging

# Import site suitability engine
try:
    from site_suitability_engine import (
        analyze_site_suitability,
        save_suitability_analysis,
        get_project_suitability_analysis,
        SuitabilityScore,
        RiskLevel
    )
    ENGINE_AVAILABLE = True
except ImportError:
    ENGINE_AVAILABLE = False
    logging.warning("⚠️ Site suitability engine not available")

# Database pool
try:
    import db_pool
    POOL_AVAILABLE = True
except ImportError:
    POOL_AVAILABLE = False
    logging.warning("⚠️ Database pool not available")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/site-suitability",
    tags=["Site Suitability Intelligence"]
)


# ============================================================================
# Request/Response Models
# ============================================================================

class SuitabilityAnalysisRequest(BaseModel):
    """Request model for site suitability analysis"""
    geometry: str = Field(
        ...,
        description="WKT geometry (POINT, LINESTRING, or POLYGON)",
        example="POINT(46.7356 24.6736)"
    )
    project_id: Optional[str] = Field(
        None,
        description="Optional UUID of existing project"
    )
    asset_type: str = Field(
        'road',
        description="Type of infrastructure asset",
        example="road"
    )
    analysis_radius_meters: float = Field(
        500.0,
        description="Radius for environmental analysis (meters)",
        ge=100.0,
        le=5000.0
    )
    min_infrastructure_distance: float = Field(
        100.0,
        description="Minimum safe distance to existing infrastructure (meters)",
        ge=10.0,
        le=1000.0
    )
    save_to_database: bool = Field(
        True,
        description="Whether to save analysis results to database"
    )


class RiskScoreDetails(BaseModel):
    """Detailed risk scores"""
    soil_risk: str
    flood_risk: str
    infrastructure_conflicts: int
    environmental_risk: str
    population_accessibility: str


class IdentifiedRisk(BaseModel):
    """Individual identified risk"""
    category: str
    risk_level: str
    risk_score: float
    description: str
    confidence: float


class SuitabilityAnalysisResponse(BaseModel):
    """Response model for suitability analysis"""
    analysis_id: Optional[str] = None
    suitability_score: int = Field(..., ge=0, le=2)
    suitability_level: str
    risk_scores: RiskScoreDetails
    identified_risks: List[IdentifiedRisk]
    recommendations: List[str]
    confidence: float
    analysis_timestamp: str
    analysis_duration_seconds: float
    geometry: str
    asset_type: str


class SuitabilitySummaryItem(BaseModel):
    """Summary item for suitability overview"""
    analysis_id: str
    project_id: Optional[str]
    suitability_score: int
    confidence: float
    created_at: str
    risk_summary: Dict[str, Any]


class SystemSuitabilitySummary(BaseModel):
    """System-wide suitability summary"""
    total_analyses: int
    suitable_sites: int
    partially_suitable_sites: int
    unsuitable_sites: int
    avg_confidence: float
    high_risk_areas: Dict[str, int]
    recent_analyses: List[SuitabilitySummaryItem]


# ============================================================================
# API Endpoints
# ============================================================================

@router.post(
    "/analyze",
    response_model=Dict[str, Any],
    summary="Analyze Site Suitability",
    description="""
    Comprehensive site suitability analysis for infrastructure projects.
    
    Analyzes 6 key factors:
    1. **Soil Stability** - Ground conditions and moisture levels
    2. **Environmental Risks** - Vegetation stress and ecological concerns
    3. **Flood Risk** - Historical flooding and water accumulation
    4. **Spatial Conflicts** - Conflicts with existing infrastructure
    5. **Infrastructure Proximity** - Accessibility and connectivity
    6. **Population Density** - Service demand and impact
    
    Returns suitability score:
    - **0 (UNSUITABLE)**: Critical risks present, project not recommended
    - **1 (PARTIALLY SUITABLE)**: Moderate risks, mitigation required
    - **2 (SUITABLE)**: Low risks, ideal for construction
    
    Integrates with:
    - Temporal Anomaly Engine (environmental + soil analysis)
    - Spatial Conflict Engine (conflict detection)
    - Forecasting Engine (long-term viability)
    """
)
async def analyze_site(
    request: SuitabilityAnalysisRequest = Body(
        ...,
        example={
            "geometry": "POINT(46.7356 24.6736)",
            "asset_type": "road",
            "analysis_radius_meters": 500.0,
            "min_infrastructure_distance": 100.0,
            "save_to_database": True
        }
    )
):
    """
    Run comprehensive site suitability analysis for a location.
    """
    if not ENGINE_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Site suitability engine is not available"
        )
    
    try:
        logger.info(f"🔍 Analyzing site suitability for: {request.geometry[:50]}...")
        
        # Run analysis
        result = await analyze_site_suitability(
            geometry=request.geometry,
            project_id=request.project_id,
            asset_type=request.asset_type,
            analysis_radius_meters=request.analysis_radius_meters,
            min_infrastructure_distance=request.min_infrastructure_distance
        )
        
        # Save to database if requested
        analysis_id = None
        if request.save_to_database:
            analysis_id = await save_suitability_analysis(result, request.project_id)
            result['analysis_id'] = analysis_id
        
        logger.info(f"✅ Site suitability analysis complete: Score={result['suitability_score']}/2")
        
        return {
            'status': 'success',
            'analysis': result,
            'saved_to_database': analysis_id is not None
        }
    
    except Exception as e:
        logger.error(f"❌ Error analyzing site suitability: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Site suitability analysis failed: {str(e)}"
        )


@router.get(
    "/project/{project_id}",
    response_model=Dict[str, Any],
    summary="Get Project Suitability Analysis",
    description="Retrieve latest site suitability analysis for a specific project"
)
async def get_project_suitability(
    project_id: str = Path(..., description="UUID of the project")
):
    """
    Get the most recent site suitability analysis for a project.
    """
    if not ENGINE_AVAILABLE or not POOL_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Site suitability engine or database is not available"
        )
    
    try:
        logger.info(f"📊 Fetching suitability analysis for project: {project_id}")
        
        analysis = await get_project_suitability_analysis(project_id)
        
        if not analysis:
            raise HTTPException(
                status_code=404,
                detail=f"No suitability analysis found for project {project_id}"
            )
        
        return {
            'status': 'success',
            'project_id': project_id,
            'analysis': analysis
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error fetching project suitability: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch project suitability: {str(e)}"
        )


@router.get(
    "/unsuitable",
    response_model=Dict[str, Any],
    summary="Get Unsuitable Sites",
    description="List all sites with critical risks (suitability_score = 0)"
)
async def get_unsuitable_sites(
    limit: int = Query(50, description="Maximum number of results", ge=1, le=500)
):
    """
    Get list of unsuitable sites (critical risks present).
    """
    if not POOL_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Database is not available"
        )
    
    try:
        logger.info(f"📊 Fetching unsuitable sites (limit: {limit})")
        
        sql_query = """
            SELECT 
                analysis_id,
                project_id,
                ST_AsText(geometry) as geometry,
                soil_risk,
                flood_risk,
                infrastructure_conflicts,
                environmental_risk,
                suitability_score,
                confidence,
                recommendations,
                created_at
            FROM site_suitability_analysis
            WHERE suitability_score = 0
            ORDER BY created_at DESC
            LIMIT $1
        """
        
        rows = await db_pool.fetch(sql_query, limit)
        
        sites = []
        for row in rows:
            sites.append({
                'analysis_id': str(row['analysis_id']),
                'project_id': str(row['project_id']) if row['project_id'] else None,
                'geometry': row['geometry'],
                'risk_summary': {
                    'soil_risk': row['soil_risk'],
                    'flood_risk': row['flood_risk'],
                    'infrastructure_conflicts': row['infrastructure_conflicts'],
                    'environmental_risk': row['environmental_risk']
                },
                'suitability_score': row['suitability_score'],
                'confidence': float(row['confidence']),
                'recommendations': row['recommendations'],
                'created_at': row['created_at'].isoformat()
            })
        
        return {
            'status': 'success',
            'count': len(sites),
            'sites': sites
        }
    
    except Exception as e:
        logger.error(f"❌ Error fetching unsuitable sites: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch unsuitable sites: {str(e)}"
        )


@router.get(
    "/suitable",
    response_model=Dict[str, Any],
    summary="Get Suitable Sites",
    description="List all sites with low risks (suitability_score = 2)"
)
async def get_suitable_sites(
    limit: int = Query(100, description="Maximum number of results", ge=1, le=500),
    min_confidence: float = Query(0.6, description="Minimum confidence score", ge=0.0, le=1.0)
):
    """
    Get list of suitable sites (low risks, ideal for construction).
    """
    if not POOL_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Database is not available"
        )
    
    try:
        logger.info(f"📊 Fetching suitable sites (limit: {limit}, min_confidence: {min_confidence})")
        
        sql_query = """
            SELECT 
                analysis_id,
                project_id,
                ST_AsText(geometry) as geometry,
                soil_risk,
                flood_risk,
                infrastructure_conflicts,
                environmental_risk,
                population_accessibility,
                suitability_score,
                confidence,
                recommendations,
                created_at
            FROM site_suitability_analysis
            WHERE suitability_score = 2
            AND confidence >= $1
            ORDER BY confidence DESC, created_at DESC
            LIMIT $2
        """
        
        rows = await db_pool.fetch(sql_query, min_confidence, limit)
        
        sites = []
        for row in rows:
            sites.append({
                'analysis_id': str(row['analysis_id']),
                'project_id': str(row['project_id']) if row['project_id'] else None,
                'geometry': row['geometry'],
                'risk_summary': {
                    'soil_risk': row['soil_risk'],
                    'flood_risk': row['flood_risk'],
                    'infrastructure_conflicts': row['infrastructure_conflicts'],
                    'environmental_risk': row['environmental_risk'],
                    'population_accessibility': row['population_accessibility']
                },
                'suitability_score': row['suitability_score'],
                'confidence': float(row['confidence']),
                'recommendations': row['recommendations'],
                'created_at': row['created_at'].isoformat()
            })
        
        return {
            'status': 'success',
            'count': len(sites),
            'sites': sites
        }
    
    except Exception as e:
        logger.error(f"❌ Error fetching suitable sites: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch suitable sites: {str(e)}"
        )


@router.get(
    "/high-risk-areas",
    response_model=Dict[str, Any],
    summary="Get High-Risk Areas",
    description="List sites with high soil or flood risks"
)
async def get_high_risk_areas(
    limit: int = Query(50, description="Maximum number of results", ge=1, le=500)
):
    """
    Get sites with high soil or flood risks requiring special attention.
    """
    if not POOL_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Database is not available"
        )
    
    try:
        logger.info(f"📊 Fetching high-risk areas (limit: {limit})")
        
        sql_query = """
            SELECT 
                analysis_id,
                project_id,
                ST_AsText(geometry) as geometry,
                soil_risk,
                flood_risk,
                environmental_risk,
                suitability_score,
                confidence,
                created_at,
                CASE 
                    WHEN soil_risk = 'CRITICAL' OR flood_risk = 'CRITICAL' THEN 'CRITICAL'
                    WHEN soil_risk = 'HIGH' OR flood_risk = 'HIGH' THEN 'HIGH'
                    ELSE 'MODERATE'
                END as overall_risk_level
            FROM site_suitability_analysis
            WHERE soil_risk IN ('HIGH', 'CRITICAL') 
               OR flood_risk IN ('HIGH', 'CRITICAL')
            ORDER BY 
                CASE 
                    WHEN soil_risk = 'CRITICAL' OR flood_risk = 'CRITICAL' THEN 1
                    WHEN soil_risk = 'HIGH' OR flood_risk = 'HIGH' THEN 2
                    ELSE 3
                END,
                created_at DESC
            LIMIT $1
        """
        
        rows = await db_pool.fetch(sql_query, limit)
        
        areas = []
        for row in rows:
            areas.append({
                'analysis_id': str(row['analysis_id']),
                'project_id': str(row['project_id']) if row['project_id'] else None,
                'geometry': row['geometry'],
                'soil_risk': row['soil_risk'],
                'flood_risk': row['flood_risk'],
                'environmental_risk': row['environmental_risk'],
                'overall_risk_level': row['overall_risk_level'],
                'suitability_score': row['suitability_score'],
                'confidence': float(row['confidence']),
                'created_at': row['created_at'].isoformat()
            })
        
        return {
            'status': 'success',
            'count': len(areas),
            'high_risk_areas': areas
        }
    
    except Exception as e:
        logger.error(f"❌ Error fetching high-risk areas: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch high-risk areas: {str(e)}"
        )


@router.get(
    "/summary",
    response_model=Dict[str, Any],
    summary="System-Wide Suitability Summary",
    description="Get aggregate statistics for all site suitability analyses"
)
async def get_suitability_summary():
    """
    Get system-wide summary of site suitability analyses.
    """
    if not POOL_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Database is not available"
        )
    
    try:
        logger.info("📊 Generating system-wide suitability summary")
        
        # Get overall counts
        sql_counts = """
            SELECT 
                COUNT(*) as total_analyses,
                COUNT(*) FILTER (WHERE suitability_score = 2) as suitable_sites,
                COUNT(*) FILTER (WHERE suitability_score = 1) as partially_suitable_sites,
                COUNT(*) FILTER (WHERE suitability_score = 0) as unsuitable_sites,
                AVG(confidence) as avg_confidence
            FROM site_suitability_analysis
        """
        
        counts = await db_pool.fetchrow(sql_counts)
        
        # Get high-risk area counts
        sql_risks = """
            SELECT 
                COUNT(*) FILTER (WHERE soil_risk IN ('HIGH', 'CRITICAL')) as high_soil_risk_areas,
                COUNT(*) FILTER (WHERE flood_risk IN ('HIGH', 'CRITICAL')) as high_flood_risk_areas,
                COUNT(*) FILTER (WHERE environmental_risk IN ('HIGH', 'CRITICAL')) as high_env_risk_areas,
                COUNT(*) FILTER (WHERE infrastructure_conflicts >= 5) as high_conflict_areas
            FROM site_suitability_analysis
        """
        
        risks = await db_pool.fetchrow(sql_risks)
        
        # Get recent analyses
        sql_recent = """
            SELECT 
                analysis_id,
                project_id,
                suitability_score,
                soil_risk,
                flood_risk,
                environmental_risk,
                infrastructure_conflicts,
                confidence,
                created_at
            FROM site_suitability_analysis
            ORDER BY created_at DESC
            LIMIT 10
        """
        
        recent_rows = await db_pool.fetch(sql_recent)
        
        recent_analyses = []
        for row in recent_rows:
            recent_analyses.append({
                'analysis_id': str(row['analysis_id']),
                'project_id': str(row['project_id']) if row['project_id'] else None,
                'suitability_score': row['suitability_score'],
                'confidence': float(row['confidence']),
                'created_at': row['created_at'].isoformat(),
                'risk_summary': {
                    'soil_risk': row['soil_risk'],
                    'flood_risk': row['flood_risk'],
                    'environmental_risk': row['environmental_risk'],
                    'infrastructure_conflicts': row['infrastructure_conflicts']
                }
            })
        
        return {
            'status': 'success',
            'summary': {
                'total_analyses': counts['total_analyses'],
                'suitable_sites': counts['suitable_sites'],
                'partially_suitable_sites': counts['partially_suitable_sites'],
                'unsuitable_sites': counts['unsuitable_sites'],
                'avg_confidence': round(float(counts['avg_confidence']), 3) if counts['avg_confidence'] else 0.0,
                'high_risk_areas': {
                    'soil_risk': risks['high_soil_risk_areas'],
                    'flood_risk': risks['high_flood_risk_areas'],
                    'environmental_risk': risks['high_env_risk_areas'],
                    'infrastructure_conflicts': risks['high_conflict_areas']
                },
                'recent_analyses': recent_analyses
            }
        }
    
    except Exception as e:
        logger.error(f"❌ Error generating suitability summary: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate suitability summary: {str(e)}"
        )


@router.get(
    "/health",
    summary="Health Check",
    description="Check if site suitability engine is available"
)
async def health_check():
    """
    Health check endpoint for site suitability system.
    """
    return {
        'status': 'healthy' if ENGINE_AVAILABLE else 'degraded',
        'engine_loaded': ENGINE_AVAILABLE,
        'database_connected': POOL_AVAILABLE,
        'timestamp': datetime.utcnow().isoformat()
    }


# ============================================================================
# Exports
# ============================================================================

__all__ = ['router']
