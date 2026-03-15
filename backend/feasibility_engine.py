"""
============================================================================
Feasibility Intelligence Engine
============================================================================
Description: Automated preliminary feasibility studies for infrastructure
projects. Analyzes demand, location suitability, urban context,
environmental impact, and cost estimates.

Author: Digital Employees System
Date: March 5, 2026

Analysis Components:
1. Demand Analysis - Population served, service gaps, growth projections
2. Location Analysis - Site suitability, soil/flood risks, infrastructure
3. Urban Context - City expansion, road access, residential proximity
4. Environmental Impact - Vegetation, heat risk, ecological sensitivity
5. Cost Estimation - Land prep, construction, connections, mitigation

Integrations:
- Site Suitability Engine (Phase 22)
- Forecasting Engine (Phase 21)
- Spatial Conflict Engine (Phase 19-20)
- Temporal Anomaly Engine (environmental signals)

Output: Structured feasibility report with rating and recommendations
============================================================================
"""

import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from enum import Enum
import json
import math

# Database connection
try:
    import db_pool
    POOL_AVAILABLE = True
except ImportError:
    POOL_AVAILABLE = False
    logging.warning("⚠️ Database pool not available")

# Integration with existing engines
try:
    from site_suitability_engine import (
        analyze_site_suitability,
        SuitabilityScore
    )
    SUITABILITY_ENGINE_AVAILABLE = True
except ImportError:
    SUITABILITY_ENGINE_AVAILABLE = False
    logging.warning("⚠️ Site suitability engine not available")

try:
    from forecasting_engine import generate_infrastructure_forecast
    FORECAST_ENGINE_AVAILABLE = True
except ImportError:
    FORECAST_ENGINE_AVAILABLE = False
    logging.warning("⚠️ Forecasting engine not available")

try:
    from spatial_conflict_engine import detect_project_conflicts
    CONFLICT_ENGINE_AVAILABLE = True
except ImportError:
    CONFLICT_ENGINE_AVAILABLE = False
    logging.warning("⚠️ Spatial conflict engine not available")

try:
    from temporal_anomaly_engine import detect_environmental_anomalies_for_project
    ANOMALY_ENGINE_AVAILABLE = True
except ImportError:
    ANOMALY_ENGINE_AVAILABLE = False
    logging.warning("⚠️ Temporal anomaly engine not available")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============================================================================
# Feasibility Rating Definitions
# ============================================================================

class ProjectType(str, Enum):
    """Infrastructure project types"""
    SCHOOL = "school"
    HOSPITAL = "hospital"
    PARK = "park"
    ROAD = "road"
    BRIDGE = "bridge"
    PIPELINE = "pipeline"
    WATER_FACILITY = "water_facility"
    SEWER_FACILITY = "sewer_facility"
    POWER_STATION = "power_station"
    COMMERCIAL = "commercial"
    RESIDENTIAL = "residential"
    MIXED_USE = "mixed_use"


class FeasibilityRating(str, Enum):
    """Feasibility assessment levels"""
    HIGHLY_FEASIBLE = "HIGHLY_FEASIBLE"  # Strong demand + suitable site + low risks
    FEASIBLE = "FEASIBLE"  # Good demand + suitable site + manageable risks
    CONDITIONALLY_FEASIBLE = "CONDITIONALLY_FEASIBLE"  # Fair demand OR site issues + mitigation needed
    NOT_FEASIBLE = "NOT_FEASIBLE"  # Poor demand OR critical site issues
    REQUIRES_FURTHER_STUDY = "REQUIRES_FURTHER_STUDY"  # Insufficient data for decision


# Service radius by project type (meters)
SERVICE_RADIUS = {
    ProjectType.SCHOOL: 1500,  # 1.5km walking distance
    ProjectType.HOSPITAL: 5000,  # 5km service area
    ProjectType.PARK: 800,  # 800m local park
    ProjectType.WATER_FACILITY: 10000,  # 10km service area
    ProjectType.SEWER_FACILITY: 10000,
    ProjectType.POWER_STATION: 15000,
    ProjectType.COMMERCIAL: 2000,
    ProjectType.RESIDENTIAL: 500
}

# Cost estimation base (USD per project type)
BASE_CONSTRUCTION_COST = {
    ProjectType.SCHOOL: 3_000_000,  # Small school
    ProjectType.HOSPITAL: 15_000_000,  # Community hospital
    ProjectType.PARK: 500_000,  # Local park
    ProjectType.ROAD: 2_000_000,  # Per mile
    ProjectType.BRIDGE: 5_000_000,  # Small bridge
    ProjectType.PIPELINE: 1_000_000,  # Per km
    ProjectType.WATER_FACILITY: 8_000_000,
    ProjectType.SEWER_FACILITY: 6_000_000,
    ProjectType.POWER_STATION: 25_000_000,
    ProjectType.COMMERCIAL: 5_000_000,
    ProjectType.RESIDENTIAL: 2_000_000,
    ProjectType.MIXED_USE: 7_000_000
}


# ============================================================================
# Main Feasibility Analysis Function
# ============================================================================

async def generate_feasibility_report(
    project_id: str,
    project_type: str = 'road',
    geometry: Optional[str] = None,
    analysis_radius_meters: float = 2000.0
) -> Dict[str, Any]:
    """
    Generate comprehensive feasibility report for infrastructure project.
    
    Args:
        project_id: UUID of the project
        project_type: Type of infrastructure (school, hospital, road, etc.)
        geometry: Optional WKT geometry (if not from existing project)
        analysis_radius_meters: Radius for demand/environmental analysis
    
    Returns:
        Complete feasibility report with:
        - Demand analysis
        - Location analysis
        - Urban context analysis
        - Environmental impact assessment
        - Cost estimation
        - Feasibility rating
        - Key recommendations
    """
    if not POOL_AVAILABLE:
        logger.error("Database pool not available")
        return _create_error_response("Database not available")
    
    logger.info(f"🔍 Generating feasibility report for project: {project_id}")
    
    analysis_start = datetime.utcnow()
    
    # Get project details if not provided
    if not geometry:
        project_data = await _get_project_data(project_id)
        if not project_data:
            return _create_error_response(f"Project {project_id} not found")
        geometry = project_data['geometry']
        if not project_type or project_type == 'road':
            project_type = project_data.get('asset_type', 'road')
    
    # Normalize project type
    try:
        project_type_enum = ProjectType(project_type.lower())
    except ValueError:
        project_type_enum = ProjectType.ROAD
        logger.warning(f"Unknown project type '{project_type}', defaulting to ROAD")
    
    # ========================================================================
    # 1. DEMAND ANALYSIS
    # ========================================================================
    try:
        demand_analysis = await analyze_demand(
            geometry,
            project_type_enum,
            analysis_radius_meters
        )
        logger.info(f"✅ Demand analysis: Score={demand_analysis['demand_score']}")
    except Exception as e:
        logger.error(f"❌ Demand analysis failed: {e}")
        demand_analysis = _create_unavailable_analysis("demand")
    
    # ========================================================================
    # 2. LOCATION ANALYSIS (Site Suitability)
    # ========================================================================
    try:
        location_analysis = await analyze_location_suitability(
            geometry,
            project_id,
            project_type_enum.value,
            analysis_radius_meters
        )
        logger.info(f"✅ Location analysis: Suitability={location_analysis['suitability_score']}")
    except Exception as e:
        logger.error(f"❌ Location analysis failed: {e}")
        location_analysis = _create_unavailable_analysis("location")
    
    # ========================================================================
    # 3. URBAN CONTEXT ANALYSIS
    # ========================================================================
    try:
        urban_analysis = await analyze_urban_context(
            geometry,
            project_type_enum,
            analysis_radius_meters
        )
        logger.info(f"✅ Urban context: Connectivity={urban_analysis['connectivity_score']}")
    except Exception as e:
        logger.error(f"❌ Urban context analysis failed: {e}")
        urban_analysis = _create_unavailable_analysis("urban")
    
    # ========================================================================
    # 4. ENVIRONMENTAL IMPACT ANALYSIS
    # ========================================================================
    try:
        environmental_analysis = await analyze_environmental_impact(
            geometry,
            project_id,
            analysis_radius_meters
        )
        logger.info(f"✅ Environmental impact: Score={environmental_analysis['environmental_score']}")
    except Exception as e:
        logger.error(f"❌ Environmental analysis failed: {e}")
        environmental_analysis = _create_unavailable_analysis("environmental")
    
    # ========================================================================
    # 5. COST ESTIMATION
    # ========================================================================
    try:
        cost_estimate = await estimate_project_costs(
            geometry,
            project_type_enum,
            location_analysis,
            environmental_analysis
        )
        logger.info(f"✅ Cost estimate: ${cost_estimate['total_cost']:,.0f}")
    except Exception as e:
        logger.error(f"❌ Cost estimation failed: {e}")
        cost_estimate = _create_unavailable_analysis("cost")
    
    # ========================================================================
    # 6. CALCULATE FEASIBILITY RATING
    # ========================================================================
    feasibility_rating, rating_score = calculate_feasibility_rating(
        demand_analysis,
        location_analysis,
        urban_analysis,
        environmental_analysis
    )
    
    # ========================================================================
    # 7. IDENTIFY KEY RISKS
    # ========================================================================
    key_risks = identify_key_risks(
        demand_analysis,
        location_analysis,
        urban_analysis,
        environmental_analysis
    )
    
    # ========================================================================
    # 8. GENERATE RECOMMENDATIONS
    # ========================================================================
    recommendations = generate_recommendations(
        feasibility_rating,
        demand_analysis,
        location_analysis,
        urban_analysis,
        environmental_analysis,
        cost_estimate
    )
    
    # ========================================================================
    # 9. CALCULATE OVERALL CONFIDENCE
    # ========================================================================
    confidence = calculate_overall_confidence(
        demand_analysis,
        location_analysis,
        urban_analysis,
        environmental_analysis
    )
    
    analysis_duration = (datetime.utcnow() - analysis_start).total_seconds()
    
    # Compile final report
    feasibility_report = {
        'project_id': project_id,
        'project_type': project_type_enum.value,
        'geometry': geometry,
        
        # Analysis Components
        'demand_analysis': demand_analysis,
        'location_analysis': location_analysis,
        'urban_context': urban_analysis,
        'environmental_impact': environmental_analysis,
        'cost_estimate': cost_estimate,
        
        # Summary Scores
        'demand_score': demand_analysis.get('demand_score', 0),
        'site_suitability_score': location_analysis.get('suitability_score', 0),
        'environmental_score': environmental_analysis.get('environmental_score', 0),
        'estimated_total_cost': cost_estimate.get('total_cost', 0),
        'population_served': demand_analysis.get('population_within_radius', 0),
        
        # Overall Assessment
        'feasibility_rating': feasibility_rating,
        'rating_score': rating_score,
        'key_risks': key_risks,
        'recommendations': recommendations,
        'confidence': confidence,
        
        # Metadata
        'analysis_timestamp': analysis_start.isoformat(),
        'analysis_duration_seconds': round(analysis_duration, 2)
    }
    
    logger.info(f"✅ Feasibility report complete: Rating={feasibility_rating}, Confidence={confidence:.2f}")
    
    return feasibility_report


# ============================================================================
# 1. Demand Analysis
# ============================================================================

async def analyze_demand(
    geometry: str,
    project_type: ProjectType,
    radius_meters: float
) -> Dict[str, Any]:
    """
    Analyze demand for the infrastructure project.
    
    Analyzes:
    - Population within service radius
    - Service gaps (existing similar facilities)
    - Projected population growth
    - Service demand indicators
    """
    if not POOL_AVAILABLE:
        return _create_unavailable_analysis("demand")
    
    try:
        service_radius = SERVICE_RADIUS.get(project_type, 2000.0)
        
        # Query population within service radius
        sql_population = """
            SELECT 
                COUNT(*) as nearby_projects,
                COALESCE(SUM((metadata->>'estimated_population')::INTEGER), 0) as total_population
            FROM projects
            WHERE ST_DWithin(
                geometry::geography,
                ST_GeomFromText($1, 4326)::geography,
                $2
            )
            AND metadata->>'estimated_population' IS NOT NULL
        """
        
        pop_data = await db_pool.fetchrow(sql_population, geometry, service_radius)
        
        population_within_radius = pop_data['total_population'] if pop_data else 0
        nearby_projects_count = pop_data['nearby_projects'] if pop_data else 0
        
        # Estimate population if no data (based on nearby projects as proxy)
        if population_within_radius == 0 and nearby_projects_count > 0:
            population_within_radius = nearby_projects_count * 500  # Rough estimate
        elif population_within_radius == 0:
            population_within_radius = 5000  # Default assumption
        
        # Check for service gaps (existing similar facilities)
        existing_facilities = await _count_existing_facilities(geometry, project_type, service_radius)
        
        # Calculate service density (population per facility)
        if existing_facilities > 0:
            service_density = population_within_radius / existing_facilities
        else:
            service_density = population_within_radius  # No existing facilities = high need
        
        # Projected population growth (simplified: 2% annual growth over 10 years)
        growth_rate = 0.02
        years = 10
        projected_population = population_within_radius * ((1 + growth_rate) ** years)
        projected_growth_pct = ((projected_population - population_within_radius) / population_within_radius) * 100 if population_within_radius > 0 else 20
        
        # Demand scoring
        demand_score = calculate_demand_score(
            population_within_radius,
            existing_facilities,
            service_density,
            projected_growth_pct,
            project_type
        )
        
        # Service gap assessment
        service_gap = assess_service_gap(
            population_within_radius,
            existing_facilities,
            project_type
        )
        
        return {
            'population_within_radius': population_within_radius,
            'service_radius_meters': service_radius,
            'existing_facilities': existing_facilities,
            'service_density': round(service_density, 0),
            'service_gap': service_gap,
            'projected_population_10yr': round(projected_population, 0),
            'projected_growth_pct': round(projected_growth_pct, 1),
            'demand_score': demand_score,
            'demand_level': score_to_level(demand_score),
            'confidence': 0.7,
            'details': {
                'nearby_projects': nearby_projects_count,
                'analysis_method': 'Population-based demand modeling'
            }
        }
    
    except Exception as e:
        logger.error(f"Demand analysis error: {e}")
        return _create_unavailable_analysis("demand")


async def _count_existing_facilities(
    geometry: str,
    project_type: ProjectType,
    radius_meters: float
) -> int:
    """Count existing similar facilities within service radius"""
    if not POOL_AVAILABLE:
        return 0
    
    try:
        # Map project types to asset types in database
        asset_type_mapping = {
            ProjectType.SCHOOL: ['school', 'education'],
            ProjectType.HOSPITAL: ['hospital', 'medical', 'health_facility'],
            ProjectType.PARK: ['park', 'recreation', 'green_space'],
            ProjectType.ROAD: ['road', 'highway', 'street'],
            ProjectType.BRIDGE: ['bridge'],
            ProjectType.PIPELINE: ['pipeline', 'water_main'],
            ProjectType.WATER_FACILITY: ['water_facility', 'water_treatment'],
            ProjectType.SEWER_FACILITY: ['sewer', 'wastewater'],
            ProjectType.POWER_STATION: ['power_station', 'substation']
        }
        
        asset_types = asset_type_mapping.get(project_type, [project_type.value])
        
        sql_count = """
            SELECT COUNT(*) as count
            FROM projects
            WHERE ST_DWithin(
                geometry::geography,
                ST_GeomFromText($1, 4326)::geography,
                $2
            )
            AND asset_type = ANY($3)
        """
        
        result = await db_pool.fetchval(sql_count, geometry, radius_meters, asset_types)
        return result if result else 0
    
    except Exception as e:
        logger.error(f"Error counting existing facilities: {e}")
        return 0


def calculate_demand_score(
    population: int,
    existing_facilities: int,
    service_density: float,
    growth_pct: float,
    project_type: ProjectType
) -> float:
    """
    Calculate demand score (0-100).
    
    Higher score = stronger demand/need
    """
    score = 0.0
    
    # Component 1: Population size (0-40 points)
    if population > 50000:
        score += 40
    elif population > 20000:
        score += 30
    elif population > 10000:
        score += 20
    elif population > 5000:
        score += 10
    else:
        score += 5
    
    # Component 2: Service gap (0-30 points)
    # Ideal service density depends on project type
    ideal_density = {
        ProjectType.SCHOOL: 5000,  # 1 school per 5000 people
        ProjectType.HOSPITAL: 20000,  # 1 hospital per 20000 people
        ProjectType.PARK: 3000,  # 1 park per 3000 people
        ProjectType.WATER_FACILITY: 50000,
        ProjectType.SEWER_FACILITY: 50000
    }.get(project_type, 10000)
    
    if existing_facilities == 0:
        score += 30  # Critical gap
    elif service_density > ideal_density * 1.5:
        score += 25  # Significant gap
    elif service_density > ideal_density:
        score += 15  # Moderate gap
    else:
        score += 5  # Adequate service
    
    # Component 3: Growth projection (0-20 points)
    if growth_pct > 30:
        score += 20
    elif growth_pct > 20:
        score += 15
    elif growth_pct > 10:
        score += 10
    else:
        score += 5
    
    # Component 4: Project type priority (0-10 points)
    # Essential services get higher priority
    priority_multiplier = {
        ProjectType.HOSPITAL: 1.0,
        ProjectType.SCHOOL: 1.0,
        ProjectType.WATER_FACILITY: 1.0,
        ProjectType.SEWER_FACILITY: 0.9,
        ProjectType.ROAD: 0.8,
        ProjectType.PARK: 0.7,
        ProjectType.BRIDGE: 0.8,
        ProjectType.POWER_STATION: 0.9
    }.get(project_type, 0.7)
    
    score += 10 * priority_multiplier
    
    return min(100.0, score)


def assess_service_gap(
    population: int,
    existing_facilities: int,
    project_type: ProjectType
) -> str:
    """Assess service gap level"""
    if existing_facilities == 0:
        return "CRITICAL_GAP"
    
    service_density = population / existing_facilities
    
    ideal_density = {
        ProjectType.SCHOOL: 5000,
        ProjectType.HOSPITAL: 20000,
        ProjectType.PARK: 3000,
        ProjectType.WATER_FACILITY: 50000,
        ProjectType.SEWER_FACILITY: 50000
    }.get(project_type, 10000)
    
    if service_density > ideal_density * 2:
        return "SEVERE_GAP"
    elif service_density > ideal_density * 1.5:
        return "SIGNIFICANT_GAP"
    elif service_density > ideal_density:
        return "MODERATE_GAP"
    else:
        return "ADEQUATE_SERVICE"


# ============================================================================
# 2. Location Analysis (Site Suitability Integration)
# ============================================================================

async def analyze_location_suitability(
    geometry: str,
    project_id: str,
    asset_type: str,
    radius_meters: float
) -> Dict[str, Any]:
    """
    Analyze location suitability using Site Suitability Engine.
    """
    if not SUITABILITY_ENGINE_AVAILABLE:
        logger.warning("Site suitability engine not available, using fallback")
        return await _fallback_location_analysis(geometry, project_id, radius_meters)
    
    try:
        # Call Site Suitability Engine
        suitability_result = await analyze_site_suitability(
            geometry=geometry,
            project_id=project_id,
            asset_type=asset_type,
            analysis_radius_meters=radius_meters,
            min_infrastructure_distance=100.0
        )
        
        # Extract key metrics
        return {
            'suitability_score': suitability_result.get('suitability_score', 0),
            'suitability_level': suitability_result.get('suitability_level', 'UNKNOWN'),
            'soil_risk': suitability_result['risk_scores'].get('soil_risk', 'UNKNOWN'),
            'flood_risk': suitability_result['risk_scores'].get('flood_risk', 'UNKNOWN'),
            'infrastructure_conflicts': suitability_result['risk_scores'].get('infrastructure_conflicts', 0),
            'infrastructure_proximity': suitability_result['risk_scores'].get('population_accessibility', 'UNKNOWN'),
            'identified_risks': suitability_result.get('identified_risks', []),
            'confidence': suitability_result.get('confidence', 0.0),
            'detailed_analysis': suitability_result
        }
    
    except Exception as e:
        logger.error(f"Location suitability analysis error: {e}")
        return await _fallback_location_analysis(geometry, project_id, radius_meters)


async def _fallback_location_analysis(
    geometry: str,
    project_id: str,
    radius_meters: float
) -> Dict[str, Any]:
    """Fallback location analysis when suitability engine unavailable"""
    return {
        'suitability_score': 1,  # Assume partially suitable
        'suitability_level': 'PARTIALLY_SUITABLE',
        'soil_risk': 'UNKNOWN',
        'flood_risk': 'UNKNOWN',
        'infrastructure_conflicts': 0,
        'infrastructure_proximity': 'UNKNOWN',
        'identified_risks': [],
        'confidence': 0.3,
        'status': 'fallback_analysis'
    }


# ============================================================================
# 3. Urban Context Analysis
# ============================================================================

async def analyze_urban_context(
    geometry: str,
    project_type: ProjectType,
    radius_meters: float
) -> Dict[str, Any]:
    """
    Analyze urban context including city expansion, road access, and residential proximity.
    """
    if not POOL_AVAILABLE:
        return _create_unavailable_analysis("urban")
    
    try:
        # Analyze road accessibility
        road_access = await _analyze_road_accessibility(geometry, radius_meters)
        
        # Analyze residential proximity
        residential_proximity = await _analyze_residential_proximity(geometry, radius_meters)
        
        # Analyze urban density
        urban_density = await _analyze_urban_density(geometry, radius_meters)
        
        # Calculate connectivity score
        connectivity_score = calculate_connectivity_score(
            road_access,
            residential_proximity,
            urban_density
        )
        
        return {
            'road_accessibility': road_access,
            'residential_proximity': residential_proximity,
            'urban_density': urban_density,
            'connectivity_score': connectivity_score,
            'connectivity_level': score_to_level(connectivity_score),
            'confidence': 0.75
        }
    
    except Exception as e:
        logger.error(f"Urban context analysis error: {e}")
        return _create_unavailable_analysis("urban")


async def _analyze_road_accessibility(
    geometry: str,
    radius_meters: float
) -> Dict[str, Any]:
    """Analyze road network accessibility"""
    if not POOL_AVAILABLE:
        return {'status': 'unavailable'}
    
    try:
        # Count roads within radius
        sql_roads = """
            SELECT 
                COUNT(*) as road_count,
                MIN(ST_Distance(
                    geometry::geography,
                    ST_GeomFromText($1, 4326)::geography
                )) as min_distance
            FROM projects
            WHERE asset_type IN ('road', 'highway', 'street')
            AND ST_DWithin(
                geometry::geography,
                ST_GeomFromText($1, 4326)::geography,
                $2
            )
        """
        
        result = await db_pool.fetchrow(sql_roads, geometry, radius_meters)
        
        road_count = result['road_count'] if result else 0
        min_distance = float(result['min_distance']) if result and result['min_distance'] else 999999
        
        # Accessibility scoring
        if min_distance < 200:
            accessibility = 'EXCELLENT'
            score = 90
        elif min_distance < 500:
            accessibility = 'GOOD'
            score = 75
        elif min_distance < 1000:
            accessibility = 'MODERATE'
            score = 50
        else:
            accessibility = 'POOR'
            score = 25
        
        return {
            'nearby_roads': road_count,
            'distance_to_nearest_road_m': round(min_distance, 0),
            'accessibility_level': accessibility,
            'accessibility_score': score
        }
    
    except Exception as e:
        logger.error(f"Road accessibility analysis error: {e}")
        return {'status': 'error', 'accessibility_score': 50}


async def _analyze_residential_proximity(
    geometry: str,
    radius_meters: float
) -> Dict[str, Any]:
    """Analyze proximity to residential areas"""
    if not POOL_AVAILABLE:
        return {'status': 'unavailable'}
    
    try:
        # Count residential projects nearby
        sql_residential = """
            SELECT COUNT(*) as count
            FROM projects
            WHERE asset_type IN ('residential', 'housing', 'apartment')
            AND ST_DWithin(
                geometry::geography,
                ST_GeomFromText($1, 4326)::geography,
                $2
            )
        """
        
        count = await db_pool.fetchval(sql_residential, geometry, radius_meters)
        
        if count > 10:
            proximity = 'HIGH'
            score = 85
        elif count > 5:
            proximity = 'MODERATE'
            score = 60
        elif count > 0:
            proximity = 'LOW'
            score = 35
        else:
            proximity = 'NONE'
            score = 10
        
        return {
            'nearby_residential_projects': count,
            'proximity_level': proximity,
            'proximity_score': score
        }
    
    except Exception as e:
        logger.error(f"Residential proximity analysis error: {e}")
        return {'status': 'error', 'proximity_score': 50}


async def _analyze_urban_density(
    geometry: str,
    radius_meters: float
) -> Dict[str, Any]:
    """Analyze urban development density"""
    if not POOL_AVAILABLE:
        return {'status': 'unavailable'}
    
    try:
        # Count all projects within radius
        sql_density = """
            SELECT COUNT(*) as project_count
            FROM projects
            WHERE ST_DWithin(
                geometry::geography,
                ST_GeomFromText($1, 4326)::geography,
                $2
            )
        """
        
        count = await db_pool.fetchval(sql_density, geometry, radius_meters)
        
        # Calculate density (projects per square km)
        area_km2 = (math.pi * radius_meters * radius_meters) / 1_000_000
        density = count / area_km2 if area_km2 > 0 else 0
        
        if density > 100:
            density_level = 'VERY_HIGH'
            score = 90
        elif density > 50:
            density_level = 'HIGH'
            score = 75
        elif density > 20:
            density_level = 'MODERATE'
            score = 55
        elif density > 5:
            density_level = 'LOW'
            score = 35
        else:
            density_level = 'VERY_LOW'
            score = 15
        
        return {
            'project_count': count,
            'density_per_km2': round(density, 1),
            'density_level': density_level,
            'density_score': score
        }
    
    except Exception as e:
        logger.error(f"Urban density analysis error: {e}")
        return {'status': 'error', 'density_score': 50}


def calculate_connectivity_score(
    road_access: Dict,
    residential_proximity: Dict,
    urban_density: Dict
) -> float:
    """Calculate overall connectivity score"""
    road_score = road_access.get('accessibility_score', 50)
    residential_score = residential_proximity.get('proximity_score', 50)
    density_score = urban_density.get('density_score', 50)
    
    # Weighted average
    connectivity_score = (
        road_score * 0.4 +
        residential_score * 0.3 +
        density_score * 0.3
    )
    
    return round(connectivity_score, 1)


# ============================================================================
# 4. Environmental Impact Analysis
# ============================================================================

async def analyze_environmental_impact(
    geometry: str,
    project_id: str,
    radius_meters: float
) -> Dict[str, Any]:
    """
    Analyze environmental impact including vegetation, heat risk, and sensitivity.
    """
    if not POOL_AVAILABLE:
        return _create_unavailable_analysis("environmental")
    
    try:
        # Analyze vegetation coverage
        vegetation_analysis = await _analyze_vegetation_coverage(geometry, radius_meters)
        
        # Analyze environmental anomalies (heat risk, ecological stress)
        if ANOMALY_ENGINE_AVAILABLE:
            anomalies = await detect_environmental_anomalies_for_project(project_id)
        else:
            anomalies = await _query_environmental_anomalies(geometry, radius_meters)
        
        # Environmental sensitivity assessment
        sensitivity = assess_environmental_sensitivity(
            vegetation_analysis,
            anomalies
        )
        
        # Calculate environmental score (higher = better for environment)
        environmental_score = calculate_environmental_score(
            vegetation_analysis,
            anomalies,
            sensitivity
        )
        
        return {
            'vegetation_coverage': vegetation_analysis,
            'environmental_anomalies': len(anomalies) if isinstance(anomalies, list) else 0,
            'anomaly_summary': anomalies[:5] if isinstance(anomalies, list) else [],
            'environmental_sensitivity': sensitivity,
            'environmental_score': environmental_score,
            'impact_level': score_to_impact_level(environmental_score),
            'confidence': 0.7
        }
    
    except Exception as e:
        logger.error(f"Environmental impact analysis error: {e}")
        return _create_unavailable_analysis("environmental")


async def _analyze_vegetation_coverage(
    geometry: str,
    radius_meters: float
) -> Dict[str, Any]:
    """Analyze vegetation coverage using NDVI data"""
    if not POOL_AVAILABLE:
        return {'status': 'unavailable'}
    
    try:
        # Query NDVI data
        sql_ndvi = """
            SELECT 
                AVG(ndvi_value) as avg_ndvi,
                COUNT(*) as observation_count
            FROM nasa_ndvi
            WHERE ST_DWithin(
                geometry::geography,
                ST_GeomFromText($1, 4326)::geography,
                $2
            )
            AND observation_date >= NOW() - INTERVAL '90 days'
            AND ndvi_value IS NOT NULL
        """
        
        result = await db_pool.fetchrow(sql_ndvi, geometry, radius_meters)
        
        if not result or result['observation_count'] == 0:
            return {
                'avg_ndvi': 0.0,
                'coverage_level': 'UNKNOWN',
                'observation_count': 0
            }
        
        avg_ndvi = float(result['avg_ndvi'])
        
        # NDVI interpretation
        # 0.2-0.4 = sparse vegetation
        # 0.4-0.6 = moderate vegetation
        # 0.6-0.8 = dense vegetation
        # >0.8 = very dense vegetation
        
        if avg_ndvi > 0.8:
            coverage = 'VERY_HIGH'
        elif avg_ndvi > 0.6:
            coverage = 'HIGH'
        elif avg_ndvi > 0.4:
            coverage = 'MODERATE'
        elif avg_ndvi > 0.2:
            coverage = 'LOW'
        else:
            coverage = 'VERY_LOW'
        
        return {
            'avg_ndvi': round(avg_ndvi, 3),
            'coverage_level': coverage,
            'observation_count': result['observation_count']
        }
    
    except Exception as e:
        logger.error(f"Vegetation analysis error: {e}")
        return {'status': 'error', 'coverage_level': 'UNKNOWN'}


async def _query_environmental_anomalies(
    geometry: str,
    radius_meters: float
) -> List[Dict]:
    """Query environmental anomalies from database"""
    if not POOL_AVAILABLE:
        return []
    
    try:
        sql_anomalies = """
            SELECT 
                anomaly_type,
                severity,
                confidence_score,
                description
            FROM spatial_anomalies
            WHERE ST_DWithin(
                geometry::geography,
                ST_GeomFromText($1, 4326)::geography,
                $2
            )
            AND created_at >= NOW() - INTERVAL '90 days'
            ORDER BY severity DESC, confidence_score DESC
            LIMIT 10
        """
        
        rows = await db_pool.fetch(sql_anomalies, geometry, radius_meters)
        return [dict(row) for row in rows]
    
    except Exception as e:
        logger.error(f"Environmental anomalies query error: {e}")
        return []


def assess_environmental_sensitivity(
    vegetation_analysis: Dict,
    anomalies: Any
) -> str:
    """Assess environmental sensitivity level"""
    coverage_level = vegetation_analysis.get('coverage_level', 'UNKNOWN')
    anomaly_count = len(anomalies) if isinstance(anomalies, list) else 0
    
    # High vegetation = high sensitivity
    # Many anomalies = high sensitivity
    
    if coverage_level in ['VERY_HIGH', 'HIGH'] or anomaly_count >= 5:
        return 'HIGH'
    elif coverage_level == 'MODERATE' or anomaly_count >= 2:
        return 'MODERATE'
    else:
        return 'LOW'


def calculate_environmental_score(
    vegetation_analysis: Dict,
    anomalies: Any,
    sensitivity: str
) -> float:
    """
    Calculate environmental score (0-100).
    Higher = lower environmental impact (better for environment)
    """
    score = 100.0  # Start with maximum (least impact)
    
    # Deduct for vegetation coverage (higher coverage = more impact)
    coverage_level = vegetation_analysis.get('coverage_level', 'UNKNOWN')
    coverage_penalty = {
        'VERY_HIGH': 40,
        'HIGH': 30,
        'MODERATE': 15,
        'LOW': 5,
        'VERY_LOW': 0,
        'UNKNOWN': 20
    }.get(coverage_level, 20)
    score -= coverage_penalty
    
    # Deduct for environmental anomalies
    anomaly_count = len(anomalies) if isinstance(anomalies, list) else 0
    score -= min(30, anomaly_count * 5)
    
    # Deduct for sensitivity
    sensitivity_penalty = {
        'HIGH': 20,
        'MODERATE': 10,
        'LOW': 0
    }.get(sensitivity, 10)
    score -= sensitivity_penalty
    
    return max(0.0, min(100.0, score))


# ============================================================================
# 5. Cost Estimation
# ============================================================================

async def estimate_project_costs(
    geometry: str,
    project_type: ProjectType,
    location_analysis: Dict,
    environmental_analysis: Dict
) -> Dict[str, Any]:
    """
    Estimate comprehensive project costs.
    
    Components:
    - Land preparation
    - Base construction cost
    - Infrastructure connections
    - Environmental mitigation
    - Contingency
    """
    try:
        # Base construction cost
        base_cost = BASE_CONSTRUCTION_COST.get(project_type, 2_000_000)
        
        # Land preparation cost (based on soil/flood risks)
        land_prep_cost = estimate_land_preparation_cost(
            location_analysis
        )
        
        # Infrastructure connection cost (based on proximity)
        connection_cost = estimate_infrastructure_connection_cost(
            location_analysis,
            project_type
        )
        
        # Environmental mitigation cost (based on sensitivity)
        mitigation_cost = estimate_environmental_mitigation_cost(
            environmental_analysis
        )
        
        # Calculate total
        subtotal = base_cost + land_prep_cost + connection_cost + mitigation_cost
        
        # Contingency (15% for infrastructure projects)
        contingency = subtotal * 0.15
        
        total_cost = subtotal + contingency
        
        return {
            'base_construction_cost': round(base_cost, 2),
            'land_preparation_cost': round(land_prep_cost, 2),
            'infrastructure_connection_cost': round(connection_cost, 2),
            'environmental_mitigation_cost': round(mitigation_cost, 2),
            'contingency': round(contingency, 2),
            'total_cost': round(total_cost, 2),
            'currency': 'USD',
            'cost_breakdown_pct': {
                'construction': round((base_cost / total_cost) * 100, 1),
                'land_prep': round((land_prep_cost / total_cost) * 100, 1),
                'connections': round((connection_cost / total_cost) * 100, 1),
                'environmental': round((mitigation_cost / total_cost) * 100, 1),
                'contingency': 15.0
            },
            'confidence': 0.6  # Cost estimates have moderate confidence
        }
    
    except Exception as e:
        logger.error(f"Cost estimation error: {e}")
        return _create_unavailable_analysis("cost")


def estimate_land_preparation_cost(location_analysis: Dict) -> float:
    """Estimate land preparation costs based on site conditions"""
    base_prep_cost = 200_000  # Base land preparation
    
    soil_risk = location_analysis.get('soil_risk', 'UNKNOWN')
    flood_risk = location_analysis.get('flood_risk', 'UNKNOWN')
    
    # Soil risk multiplier
    soil_multiplier = {
        'CRITICAL': 3.0,
        'HIGH': 2.0,
        'MODERATE': 1.2,
        'LOW': 1.0,
        'NONE': 1.0,
        'UNKNOWN': 1.5
    }.get(soil_risk, 1.5)
    
    # Flood risk multiplier
    flood_multiplier = {
        'CRITICAL': 2.5,
        'HIGH': 1.8,
        'MODERATE': 1.2,
        'LOW': 1.0,
        'NONE': 1.0,
        'UNKNOWN': 1.3
    }.get(flood_risk, 1.3)
    
    # Combined cost
    land_prep_cost = base_prep_cost * soil_multiplier * flood_multiplier
    
    return land_prep_cost


def estimate_infrastructure_connection_cost(
    location_analysis: Dict,
    project_type: ProjectType
) -> float:
    """Estimate cost to connect to existing infrastructure"""
    conflicts = location_analysis.get('infrastructure_conflicts', 0)
    infrastructure_proximity = location_analysis.get('infrastructure_proximity', 'UNKNOWN')
    
    # Base connection cost varies by project type
    base_connection = {
        ProjectType.SCHOOL: 150_000,
        ProjectType.HOSPITAL: 300_000,
        ProjectType.PARK: 50_000,
        ProjectType.ROAD: 500_000,
        ProjectType.BRIDGE: 800_000,
        ProjectType.PIPELINE: 400_000,
        ProjectType.WATER_FACILITY: 600_000,
        ProjectType.SEWER_FACILITY: 550_000,
        ProjectType.POWER_STATION: 1_000_000
    }.get(project_type, 200_000)
    
    # Proximity multiplier
    proximity_multiplier = {
        'EXCELLENT': 1.0,
        'GOOD': 1.2,
        'MODERATE': 1.5,
        'POOR': 2.5,
        'UNKNOWN': 1.5
    }.get(infrastructure_proximity, 1.5)
    
    # Conflict cost (each conflict adds 10%)
    conflict_multiplier = 1.0 + (conflicts * 0.1)
    
    connection_cost = base_connection * proximity_multiplier * conflict_multiplier
    
    return connection_cost


def estimate_environmental_mitigation_cost(environmental_analysis: Dict) -> float:
    """Estimate environmental mitigation costs"""
    base_mitigation = 100_000
    
    sensitivity = environmental_analysis.get('environmental_sensitivity', 'MODERATE')
    anomaly_count = environmental_analysis.get('environmental_anomalies', 0)
    
    # Sensitivity multiplier
    sensitivity_multiplier = {
        'HIGH': 3.0,
        'MODERATE': 1.5,
        'LOW': 0.5
    }.get(sensitivity, 1.5)
    
    # Anomaly cost (each anomaly adds mitigation work)
    anomaly_cost = anomaly_count * 25_000
    
    mitigation_cost = (base_mitigation * sensitivity_multiplier) + anomaly_cost
    
    return mitigation_cost


# ============================================================================
# Feasibility Rating Calculation
# ============================================================================

def calculate_feasibility_rating(
    demand_analysis: Dict,
    location_analysis: Dict,
    urban_analysis: Dict,
    environmental_analysis: Dict
) -> Tuple[str, float]:
    """
    Calculate overall feasibility rating and score.
    
    Returns:
        Tuple of (rating_string, numeric_score)
    """
    # Extract key scores
    demand_score = demand_analysis.get('demand_score', 0)
    suitability_score = location_analysis.get('suitability_score', 0)  # 0-2
    connectivity_score = urban_analysis.get('connectivity_score', 0)
    environmental_score = environmental_analysis.get('environmental_score', 0)
    
    # Normalize suitability score to 0-100
    suitability_normalized = (suitability_score / 2.0) * 100
    
    # Weighted composite score
    composite_score = (
        demand_score * 0.35 +          # 35% weight on demand
        suitability_normalized * 0.30 + # 30% weight on site suitability
        connectivity_score * 0.20 +     # 20% weight on urban context
        environmental_score * 0.15      # 15% weight on environmental fit
    )
    
    # Determine rating
    if composite_score >= 75:
        rating = FeasibilityRating.HIGHLY_FEASIBLE
    elif composite_score >= 60:
        rating = FeasibilityRating.FEASIBLE
    elif composite_score >= 40:
        rating = FeasibilityRating.CONDITIONALLY_FEASIBLE
    elif composite_score >= 20:
        rating = FeasibilityRating.NOT_FEASIBLE
    else:
        rating = FeasibilityRating.REQUIRES_FURTHER_STUDY
    
    # Check for critical blocking issues
    if suitability_score == 0:  # UNSUITABLE site
        rating = FeasibilityRating.NOT_FEASIBLE
    
    if demand_score < 20 and suitability_score < 1:
        rating = FeasibilityRating.NOT_FEASIBLE
    
    return rating.value, round(composite_score, 1)


def identify_key_risks(
    demand_analysis: Dict,
    location_analysis: Dict,
    urban_analysis: Dict,
    environmental_analysis: Dict
) -> List[str]:
    """Identify key risks from all analyses"""
    risks = []
    
    # Demand risks
    if demand_analysis.get('demand_score', 0) < 40:
        risks.append("LOW_DEMAND: Insufficient population or weak service need")
    
    service_gap = demand_analysis.get('service_gap', '')
    if service_gap == 'ADEQUATE_SERVICE':
        risks.append("SUFFICIENT_EXISTING_SERVICE: Existing facilities may meet demand")
    
    # Location risks
    location_risks = location_analysis.get('identified_risks', [])
    for risk in location_risks[:3]:  # Top 3 risks
        if isinstance(risk, dict):
            category = risk.get('category', 'unknown')
            level = risk.get('risk_level', 'UNKNOWN')
            if level in ['CRITICAL', 'HIGH']:
                risks.append(f"{category.upper()}_RISK: {risk.get('description', 'Site condition risk')}")
    
    # Urban connectivity risks
    if urban_analysis.get('connectivity_score', 0) < 40:
        risks.append("POOR_CONNECTIVITY: Limited road access and urban integration")
    
    # Environmental risks
    if environmental_analysis.get('environmental_sensitivity', 'LOW') == 'HIGH':
        risks.append("HIGH_ENVIRONMENTAL_SENSITIVITY: Significant ecological impact expected")
    
    return risks[:5]  # Return top 5 risks


def generate_recommendations(
    feasibility_rating: str,
    demand_analysis: Dict,
    location_analysis: Dict,
    urban_analysis: Dict,
    environmental_analysis: Dict,
    cost_estimate: Dict
) -> List[str]:
    """Generate actionable recommendations"""
    recommendations = []
    
    # Overall recommendation based on rating
    if feasibility_rating == FeasibilityRating.HIGHLY_FEASIBLE.value:
        recommendations.append("✅ PROCEED: Project shows strong feasibility across all dimensions")
        recommendations.append("Fast-track to detailed design and permitting phases")
    elif feasibility_rating == FeasibilityRating.FEASIBLE.value:
        recommendations.append("✅ PROCEED WITH STANDARD PLANNING: Project is feasible with normal development process")
    elif feasibility_rating == FeasibilityRating.CONDITIONALLY_FEASIBLE.value:
        recommendations.append("⚠️ PROCEED WITH MITIGATION: Address identified risks before advancing")
    elif feasibility_rating == FeasibilityRating.NOT_FEASIBLE.value:
        recommendations.append("❌ DO NOT PROCEED: Critical feasibility issues present")
        recommendations.append("Consider alternative locations or project types")
    else:
        recommendations.append("📊 FURTHER STUDY REQUIRED: Insufficient data for decision")
    
    # Specific recommendations from analyses
    
    # Demand recommendations
    if demand_analysis.get('demand_score', 0) < 50:
        recommendations.append("Conduct detailed demographic study to validate demand projections")
    
    # Location recommendations
    location_recs = location_analysis.get('detailed_analysis', {}).get('recommendations', [])
    for rec in location_recs[:2]:
        if rec not in recommendations:
            recommendations.append(rec)
    
    # Urban context recommendations
    if urban_analysis.get('connectivity_score', 0) < 50:
        recommendations.append("Plan infrastructure improvements to enhance site connectivity")
    
    # Environmental recommendations
    if environmental_analysis.get('environmental_sensitivity', 'LOW') in ['HIGH', 'MODERATE']:
        recommendations.append("Commission environmental impact assessment (EIA)")
        recommendations.append("Engage environmental regulatory authorities early")
    
    # Cost recommendations
    total_cost = cost_estimate.get('total_cost', 0)
    if total_cost > 10_000_000:
        recommendations.append(f"High cost project (${total_cost:,.0f}): Secure funding commitments before proceeding")
        recommendations.append("Consider phased implementation to manage costs")
    
    return recommendations[:8]  # Top 8 recommendations


def calculate_overall_confidence(
    demand_analysis: Dict,
    location_analysis: Dict,
    urban_analysis: Dict,
    environmental_analysis: Dict
) -> float:
    """Calculate overall analysis confidence"""
    confidences = [
        demand_analysis.get('confidence', 0.0),
        location_analysis.get('confidence', 0.0),
        urban_analysis.get('confidence', 0.0),
        environmental_analysis.get('confidence', 0.0)
    ]
    
    return round(sum(confidences) / len(confidences), 3)


# ============================================================================
# Helper Functions
# ============================================================================

def score_to_level(score: float) -> str:
    """Convert numeric score to level"""
    if score >= 75:
        return 'EXCELLENT'
    elif score >= 60:
        return 'GOOD'
    elif score >= 40:
        return 'MODERATE'
    elif score >= 20:
        return 'POOR'
    else:
        return 'VERY_POOR'


def score_to_impact_level(score: float) -> str:
    """Convert environmental score to impact level (inverted)"""
    if score >= 75:
        return 'LOW_IMPACT'
    elif score >= 60:
        return 'MODERATE_IMPACT'
    elif score >= 40:
        return 'HIGH_IMPACT'
    else:
        return 'SEVERE_IMPACT'


async def _get_project_data(project_id: str) -> Optional[Dict]:
    """Retrieve project data from database"""
    if not POOL_AVAILABLE:
        return None
    
    try:
        sql_project = """
            SELECT 
                id,
                name,
                ST_AsText(geometry) as geometry,
                asset_type,
                metadata
            FROM projects
            WHERE id = $1
        """
        
        row = await db_pool.fetchrow(sql_project, project_id)
        return dict(row) if row else None
    
    except Exception as e:
        logger.error(f"Error fetching project data: {e}")
        return None


def _create_unavailable_analysis(analysis_type: str) -> Dict[str, Any]:
    """Create response for unavailable analysis"""
    defaults = {
        'demand': {
            'demand_score': 50,
            'demand_level': 'MODERATE',
            'confidence': 0.2,
            'status': 'unavailable'
        },
        'location': {
            'suitability_score': 1,
            'suitability_level': 'PARTIALLY_SUITABLE',
            'confidence': 0.2,
            'status': 'unavailable'
        },
        'urban': {
            'connectivity_score': 50,
            'connectivity_level': 'MODERATE',
            'confidence': 0.2,
            'status': 'unavailable'
        },
        'environmental': {
            'environmental_score': 60,
            'impact_level': 'MODERATE_IMPACT',
            'confidence': 0.2,
            'status': 'unavailable'
        },
        'cost': {
            'total_cost': 2_000_000,
            'currency': 'USD',
            'confidence': 0.1,
            'status': 'unavailable'
        }
    }
    
    return defaults.get(analysis_type, {'status': 'unavailable'})


def _create_error_response(message: str) -> Dict[str, Any]:
    """Create error response"""
    return {
        'error': message,
        'feasibility_rating': FeasibilityRating.REQUIRES_FURTHER_STUDY.value,
        'rating_score': 0,
        'confidence': 0.0
    }


# ============================================================================
# Database Persistence
# ============================================================================

async def save_feasibility_report(
    report: Dict[str, Any]
) -> Optional[str]:
    """
    Save feasibility report to database.
    
    Returns:
        report_id if successful, None otherwise
    """
    if not POOL_AVAILABLE:
        return None
    
    try:
        import uuid
        report_id = str(uuid.uuid4())
        
        sql_insert = """
            INSERT INTO project_feasibility_reports (
                report_id,
                project_id,
                project_type,
                demand_score,
                site_suitability_score,
                environmental_score,
                estimated_total_cost,
                population_served,
                feasibility_rating,
                key_risks,
                recommendations,
                confidence,
                created_at
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, NOW())
            RETURNING report_id
        """
        
        result = await db_pool.fetchrow(
            sql_insert,
            report_id,
            report['project_id'],
            report['project_type'],
            report['demand_score'],
            report['site_suitability_score'],
            report['environmental_score'],
            report['estimated_total_cost'],
            report['population_served'],
            report['feasibility_rating'],
            json.dumps(report['key_risks']),
            json.dumps(report['recommendations']),
            report['confidence']
        )
        
        logger.info(f"✅ Saved feasibility report: {report_id}")
        return str(result['report_id'])
    
    except Exception as e:
        logger.error(f"❌ Failed to save feasibility report: {e}")
        return None


async def get_project_feasibility_report(
    project_id: str
) -> Optional[Dict[str, Any]]:
    """Retrieve latest feasibility report for a project"""
    if not POOL_AVAILABLE:
        return None
    
    try:
        sql_query = """
            SELECT 
                report_id,
                project_id,
                project_type,
                demand_score,
                site_suitability_score,
                environmental_score,
                estimated_total_cost,
                population_served,
                feasibility_rating,
                key_risks,
                recommendations,
                confidence,
                created_at
            FROM project_feasibility_reports
            WHERE project_id = $1
            ORDER BY created_at DESC
            LIMIT 1
        """
        
        row = await db_pool.fetchrow(sql_query, project_id)
        
        if not row:
            return None
        
        return dict(row)
    
    except Exception as e:
        logger.error(f"❌ Failed to retrieve feasibility report: {e}")
        return None


# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'generate_feasibility_report',
    'save_feasibility_report',
    'get_project_feasibility_report',
    'ProjectType',
    'FeasibilityRating'
]
