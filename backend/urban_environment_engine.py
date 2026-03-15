"""
============================================================================
Urban and Environmental Intelligence Engine
============================================================================
Description: Comprehensive analysis of environmental and urban conditions
for cities and municipalities. Analyzes green coverage, urban heat,
environmental quality, urban services distribution, and accessibility.

Author: Digital Employees System
Date: March 5, 2026
Phase: 24 - Urban and Environmental Intelligence

Analysis Components:
1. Green Coverage - Tree density, vegetation index (NDVI), park distribution
2. Urban Heat - Land surface temperature, heat island detection
3. Environmental Quality - Air pollution, waste sites, environmental hazards
4. Urban Services - Schools, hospitals, parks, public transport distribution
5. Accessibility - Travel time to services, road connectivity, service gaps

Output: Comprehensive environmental and urban analysis with recommendations
============================================================================
"""

import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from enum import Enum
import math
import json

# Database connection
try:
    import db_pool
    POOL_AVAILABLE = True
except ImportError:
    POOL_AVAILABLE = False
    logging.warning("⚠️ Database pool not available")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============================================================================
# Risk and Quality Level Definitions
# ============================================================================

class RiskLevel(str, Enum):
    """Environmental risk levels"""
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MODERATE = "MODERATE"
    LOW = "LOW"
    NONE = "NONE"


class QualityLevel(str, Enum):
    """Urban quality assessment levels"""
    EXCELLENT = "EXCELLENT"
    GOOD = "GOOD"
    FAIR = "FAIR"
    POOR = "POOR"
    VERY_POOR = "VERY_POOR"


class ServiceCoverage(str, Enum):
    """Service coverage adequacy"""
    EXCELLENT = "EXCELLENT"
    ADEQUATE = "ADEQUATE"
    INSUFFICIENT = "INSUFFICIENT"
    CRITICAL_GAP = "CRITICAL_GAP"


# Service standards (per 10,000 population)
SERVICE_STANDARDS = {
    'school': 2.0,           # 2 schools per 10K people
    'hospital': 0.5,         # 0.5 hospitals per 10K people
    'park': 1.5,             # 1.5 parks per 10K people
    'water_facility': 0.2,   # 0.2 water facilities per 10K people
    'sewer_facility': 0.2    # 0.2 sewer facilities per 10K people
}

# Recommended service distances (meters)
SERVICE_DISTANCE_STANDARDS = {
    'school': 1000,          # 1km (walking distance)
    'hospital': 5000,        # 5km
    'park': 500,             # 500m
    'water_facility': 15000, # 15km
    'public_transport': 800  # 800m
}


# ============================================================================
# Main Urban Environmental Analysis Function
# ============================================================================

async def analyze_urban_environment(
    area_id: str,
    area_geometry: Optional[str] = None,
    buffer_meters: float = 5000.0
) -> Dict[str, Any]:
    """
    Comprehensive urban and environmental analysis for a geographic area.
    
    Args:
        area_id: Identifier for the area (could be municipality, district, etc.)
        area_geometry: WKT geometry defining the area (if None, uses existing area)
        buffer_meters: Buffer radius for analysis (default 5km)
    
    Returns:
        Complete environmental and urban analysis report with:
        - Green coverage metrics
        - Urban heat assessment
        - Environmental quality indicators
        - Urban services distribution
        - Accessibility analysis
        - Recommendations for improvements
    """
    if not POOL_AVAILABLE:
        logger.error("Database pool not available")
        return _create_error_response("Database not available")
    
    logger.info(f"🌿 Starting urban environmental analysis: area_id={area_id}")
    
    analysis_start = datetime.utcnow()
    
    # Get or validate area geometry
    if not area_geometry:
        area_data = await _get_area_geometry(area_id)
        if not area_data:
            return _create_error_response(f"Area {area_id} not found")
        area_geometry = area_data['geometry']
        area_name = area_data.get('name', area_id)
    else:
        area_name = area_id
    
    # Calculate area size
    area_size_km2 = await _calculate_area_size(area_geometry)
    
    # ========================================================================
    # 1. GREEN COVERAGE ANALYSIS
    # ========================================================================
    try:
        green_coverage = await analyze_green_coverage(
            area_geometry,
            buffer_meters
        )
        logger.info(f"✅ Green coverage: {green_coverage['green_coverage_pct']:.1f}%")
    except Exception as e:
        logger.error(f"❌ Green coverage analysis failed: {e}")
        green_coverage = _create_unavailable_analysis("green_coverage")
    
    # ========================================================================
    # 2. URBAN HEAT ANALYSIS
    # ========================================================================
    try:
        urban_heat = await analyze_urban_heat(
            area_geometry,
            buffer_meters
        )
        logger.info(f"✅ Urban heat: Risk={urban_heat['heat_risk_level']}")
    except Exception as e:
        logger.error(f"❌ Urban heat analysis failed: {e}")
        urban_heat = _create_unavailable_analysis("urban_heat")
    
    # ========================================================================
    # 3. ENVIRONMENTAL QUALITY ANALYSIS
    # ========================================================================
    try:
        environmental_quality = await analyze_environmental_quality(
            area_geometry,
            buffer_meters
        )
        logger.info(f"✅ Environmental quality: {environmental_quality['quality_level']}")
    except Exception as e:
        logger.error(f"❌ Environmental quality analysis failed: {e}")
        environmental_quality = _create_unavailable_analysis("environmental_quality")
    
    # ========================================================================
    # 4. URBAN SERVICES DISTRIBUTION
    # ========================================================================
    try:
        services_distribution = await analyze_urban_services(
            area_geometry,
            buffer_meters
        )
        logger.info(f"✅ Services: {services_distribution['total_services']} facilities")
    except Exception as e:
        logger.error(f"❌ Services distribution analysis failed: {e}")
        services_distribution = _create_unavailable_analysis("services")
    
    # ========================================================================
    # 5. ACCESSIBILITY ANALYSIS
    # ========================================================================
    try:
        accessibility = await analyze_accessibility(
            area_geometry,
            services_distribution,
            buffer_meters
        )
        logger.info(f"✅ Accessibility: Score={accessibility['accessibility_score']:.1f}")
    except Exception as e:
        logger.error(f"❌ Accessibility analysis failed: {e}")
        accessibility = _create_unavailable_analysis("accessibility")
    
    # ========================================================================
    # 6. CALCULATE OVERALL SCORES
    # ========================================================================
    overall_environmental_score = calculate_environmental_score(
        green_coverage,
        urban_heat,
        environmental_quality
    )
    
    overall_urban_quality_score = calculate_urban_quality_score(
        services_distribution,
        accessibility,
        green_coverage
    )
    
    # ========================================================================
    # 7. GENERATE RECOMMENDATIONS
    # ========================================================================
    recommendations = generate_recommendations(
        green_coverage,
        urban_heat,
        environmental_quality,
        services_distribution,
        accessibility,
        area_size_km2
    )
    
    # ========================================================================
    # 8. IDENTIFY PRIORITY ACTIONS
    # ========================================================================
    priority_actions = identify_priority_actions(
        green_coverage,
        urban_heat,
        environmental_quality,
        services_distribution,
        accessibility
    )
    
    analysis_duration = (datetime.utcnow() - analysis_start).total_seconds()
    
    # Compile final report
    report = {
        'area_id': area_id,
        'area_name': area_name,
        'area_size_km2': area_size_km2,
        'geometry': area_geometry,
        
        # Analysis Components
        'green_coverage': green_coverage,
        'urban_heat': urban_heat,
        'environmental_quality': environmental_quality,
        'services_distribution': services_distribution,
        'accessibility': accessibility,
        
        # Overall Scores
        'environmental_score': overall_environmental_score,
        'urban_quality_score': overall_urban_quality_score,
        
        # Actionable Outputs
        'recommendations': recommendations,
        'priority_actions': priority_actions,
        
        # Metadata
        'analysis_timestamp': analysis_start.isoformat(),
        'analysis_duration_seconds': round(analysis_duration, 2)
    }
    
    logger.info(f"✅ Urban environmental analysis complete: Env={overall_environmental_score:.1f}, Urban={overall_urban_quality_score:.1f}")
    
    return report


# ============================================================================
# 1. Green Coverage Analysis
# ============================================================================

async def analyze_green_coverage(
    area_geometry: str,
    buffer_meters: float
) -> Dict[str, Any]:
    """
    Analyze green coverage including tree density, vegetation index, and parks.
    """
    if not POOL_AVAILABLE:
        return _create_unavailable_analysis("green_coverage")
    
    try:
        # Calculate area for density metrics
        area_km2 = await _calculate_area_size(area_geometry)
        
        # Query NDVI vegetation data
        ndvi_data = await _query_ndvi_data(area_geometry, buffer_meters)
        
        # Count trees (approximation from high NDVI values)
        tree_count = await _estimate_tree_count(area_geometry, ndvi_data)
        
        # Count parks and green spaces
        parks_count = await _count_facilities(area_geometry, buffer_meters, ['park', 'green_space', 'recreation'])
        
        # Calculate green coverage percentage
        green_coverage_pct = calculate_green_coverage_percentage(ndvi_data, area_km2)
        
        # Tree density (trees per km²)
        tree_density = tree_count / area_km2 if area_km2 > 0 else 0
        
        # Green space ratio (parks per 1000 people - estimate)
        estimated_population = await _estimate_area_population(area_geometry, buffer_meters)
        green_space_ratio = (parks_count / (estimated_population / 1000)) if estimated_population > 0 else 0
        
        # Quality assessment
        vegetation_quality = assess_vegetation_quality(ndvi_data, green_coverage_pct, tree_density)
        
        return {
            'tree_count': tree_count,
            'tree_density_per_km2': round(tree_density, 1),
            'parks_count': parks_count,
            'green_coverage_pct': round(green_coverage_pct, 2),
            'average_ndvi': round(ndvi_data['avg_ndvi'], 3) if ndvi_data else 0.0,
            'vegetation_quality': vegetation_quality,
            'green_space_ratio': round(green_space_ratio, 2),
            'ndvi_observations': ndvi_data['observation_count'] if ndvi_data else 0,
            'confidence': 0.75 if ndvi_data and ndvi_data['observation_count'] > 10 else 0.5
        }
    
    except Exception as e:
        logger.error(f"Green coverage analysis error: {e}")
        return _create_unavailable_analysis("green_coverage")


async def _query_ndvi_data(area_geometry: str, buffer_meters: float) -> Optional[Dict]:
    """Query NDVI vegetation data for area"""
    if not POOL_AVAILABLE:
        return None
    
    try:
        sql_ndvi = """
            SELECT 
                AVG(ndvi_value) as avg_ndvi,
                MIN(ndvi_value) as min_ndvi,
                MAX(ndvi_value) as max_ndvi,
                STDDEV(ndvi_value) as stddev_ndvi,
                COUNT(*) as observation_count,
                COUNT(CASE WHEN ndvi_value > 0.6 THEN 1 END) as high_vegetation_count,
                COUNT(CASE WHEN ndvi_value > 0.4 AND ndvi_value <= 0.6 THEN 1 END) as moderate_vegetation_count,
                COUNT(CASE WHEN ndvi_value <= 0.4 THEN 1 END) as low_vegetation_count
            FROM nasa_ndvi
            WHERE ST_DWithin(
                geometry::geography,
                ST_GeomFromText($1, 4326)::geography,
                $2
            )
            AND observation_date >= NOW() - INTERVAL '90 days'
            AND ndvi_value IS NOT NULL
        """
        
        row = await db_pool.fetchrow(sql_ndvi, area_geometry, buffer_meters)
        
        if not row or row['observation_count'] == 0:
            return None
        
        return {
            'avg_ndvi': float(row['avg_ndvi']),
            'min_ndvi': float(row['min_ndvi']),
            'max_ndvi': float(row['max_ndvi']),
            'stddev_ndvi': float(row['stddev_ndvi']) if row['stddev_ndvi'] else 0.0,
            'observation_count': int(row['observation_count']),
            'high_vegetation_count': int(row['high_vegetation_count']),
            'moderate_vegetation_count': int(row['moderate_vegetation_count']),
            'low_vegetation_count': int(row['low_vegetation_count'])
        }
    
    except Exception as e:
        logger.error(f"NDVI query error: {e}")
        return None


async def _estimate_tree_count(area_geometry: str, ndvi_data: Optional[Dict]) -> int:
    """Estimate tree count from NDVI data"""
    if not ndvi_data:
        return 0
    
    # High NDVI (>0.6) typically indicates dense vegetation/trees
    # Rough approximation: 1 high NDVI observation ≈ 10-20 trees
    # This is a simplified model - real tree detection requires imagery analysis
    
    high_veg_count = ndvi_data.get('high_vegetation_count', 0)
    tree_estimate = high_veg_count * 15  # Middle estimate
    
    return tree_estimate


def calculate_green_coverage_percentage(ndvi_data: Optional[Dict], area_km2: float) -> float:
    """Calculate percentage of area with significant vegetation"""
    if not ndvi_data or ndvi_data['observation_count'] == 0:
        return 0.0
    
    # Calculate percentage of observations with moderate-to-high vegetation
    total_obs = ndvi_data['observation_count']
    green_obs = ndvi_data['high_vegetation_count'] + ndvi_data['moderate_vegetation_count']
    
    green_percentage = (green_obs / total_obs) * 100 if total_obs > 0 else 0.0
    
    return green_percentage


def assess_vegetation_quality(
    ndvi_data: Optional[Dict],
    green_coverage_pct: float,
    tree_density: float
) -> str:
    """Assess overall vegetation quality"""
    if not ndvi_data:
        return QualityLevel.VERY_POOR.value
    
    avg_ndvi = ndvi_data['avg_ndvi']
    
    # Multi-factor assessment
    score = 0
    
    # NDVI component (0-40 points)
    if avg_ndvi > 0.7:
        score += 40
    elif avg_ndvi > 0.5:
        score += 30
    elif avg_ndvi > 0.3:
        score += 20
    else:
        score += 10
    
    # Coverage component (0-35 points)
    if green_coverage_pct > 50:
        score += 35
    elif green_coverage_pct > 30:
        score += 25
    elif green_coverage_pct > 15:
        score += 15
    else:
        score += 5
    
    # Tree density component (0-25 points)
    if tree_density > 500:
        score += 25
    elif tree_density > 200:
        score += 18
    elif tree_density > 100:
        score += 10
    else:
        score += 5
    
    # Convert to quality level
    if score >= 80:
        return QualityLevel.EXCELLENT.value
    elif score >= 65:
        return QualityLevel.GOOD.value
    elif score >= 45:
        return QualityLevel.FAIR.value
    elif score >= 25:
        return QualityLevel.POOR.value
    else:
        return QualityLevel.VERY_POOR.value


# ============================================================================
# 2. Urban Heat Analysis
# ============================================================================

async def analyze_urban_heat(
    area_geometry: str,
    buffer_meters: float
) -> Dict[str, Any]:
    """
    Analyze urban heat including land surface temperature and heat islands.
    """
    if not POOL_AVAILABLE:
        return _create_unavailable_analysis("urban_heat")
    
    try:
        # Query temperature data (from spatial_anomalies or dedicated temperature table)
        temperature_data = await _query_temperature_data(area_geometry, buffer_meters)
        
        # Detect heat islands
        heat_islands = await _detect_heat_islands(area_geometry, buffer_meters)
        
        # Calculate heat metrics
        if temperature_data:
            avg_temperature = temperature_data['avg_temperature']
            max_temperature = temperature_data['max_temperature']
            temperature_variability = temperature_data['stddev_temperature']
        else:
            # Fallback estimates if no direct temperature data
            avg_temperature = 25.0  # Assume moderate climate
            max_temperature = 35.0
            temperature_variability = 5.0
        
        # Heat risk assessment
        heat_risk_level = assess_heat_risk(
            avg_temperature,
            max_temperature,
            heat_islands,
            temperature_variability
        )
        
        # Heat island intensity
        heat_island_intensity = len(heat_islands) if heat_islands else 0
        
        return {
            'average_temperature_celsius': round(avg_temperature, 1),
            'max_temperature_celsius': round(max_temperature, 1),
            'temperature_variability': round(temperature_variability, 1),
            'heat_risk_level': heat_risk_level,
            'heat_islands_detected': heat_island_intensity,
            'heat_island_locations': heat_islands[:5] if heat_islands else [],
            'confidence': 0.65 if temperature_data else 0.3
        }
    
    except Exception as e:
        logger.error(f"Urban heat analysis error: {e}")
        return _create_unavailable_analysis("urban_heat")


async def _query_temperature_data(area_geometry: str, buffer_meters: float) -> Optional[Dict]:
    """Query temperature data for area"""
    if not POOL_AVAILABLE:
        return None
    
    try:
        # Query from spatial_anomalies table for urban heat anomalies
        sql_temp = """
            SELECT 
                AVG((metadata->>'temperature')::NUMERIC) as avg_temperature,
                MAX((metadata->>'temperature')::NUMERIC) as max_temperature,
                STDDEV((metadata->>'temperature')::NUMERIC) as stddev_temperature,
                COUNT(*) as observation_count
            FROM spatial_anomalies
            WHERE ST_DWithin(
                geometry::geography,
                ST_GeomFromText($1, 4326)::geography,
                $2
            )
            AND anomaly_type = 'urban_heat_island'
            AND created_at >= NOW() - INTERVAL '90 days'
            AND metadata->>'temperature' IS NOT NULL
        """
        
        row = await db_pool.fetchrow(sql_temp, area_geometry, buffer_meters)
        
        if not row or row['observation_count'] == 0 or row['avg_temperature'] is None:
            return None
        
        return {
            'avg_temperature': float(row['avg_temperature']),
            'max_temperature': float(row['max_temperature']),
            'stddev_temperature': float(row['stddev_temperature']) if row['stddev_temperature'] else 0.0,
            'observation_count': int(row['observation_count'])
        }
    
    except Exception as e:
        logger.error(f"Temperature query error: {e}")
        return None


async def _detect_heat_islands(area_geometry: str, buffer_meters: float) -> List[Dict]:
    """Detect urban heat island locations"""
    if not POOL_AVAILABLE:
        return []
    
    try:
        sql_heat_islands = """
            SELECT 
                ST_AsText(geometry) as location,
                severity,
                metadata->>'temperature' as temperature,
                confidence_score
            FROM spatial_anomalies
            WHERE ST_DWithin(
                geometry::geography,
                ST_GeomFromText($1, 4326)::geography,
                $2
            )
            AND anomaly_type = 'urban_heat_island'
            AND created_at >= NOW() - INTERVAL '30 days'
            ORDER BY severity DESC, confidence_score DESC
            LIMIT 10
        """
        
        rows = await db_pool.fetch(sql_heat_islands, area_geometry, buffer_meters)
        
        return [
            {
                'location': row['location'],
                'severity': row['severity'],
                'temperature': float(row['temperature']) if row['temperature'] else None,
                'confidence': float(row['confidence_score'])
            }
            for row in rows
        ]
    
    except Exception as e:
        logger.error(f"Heat island detection error: {e}")
        return []


def assess_heat_risk(
    avg_temp: float,
    max_temp: float,
    heat_islands: List,
    temp_variability: float
) -> str:
    """Assess urban heat risk level"""
    risk_score = 0
    
    # Average temperature component
    if avg_temp > 35:
        risk_score += 40
    elif avg_temp > 30:
        risk_score += 30
    elif avg_temp > 25:
        risk_score += 15
    else:
        risk_score += 5
    
    # Max temperature component
    if max_temp > 45:
        risk_score += 30
    elif max_temp > 40:
        risk_score += 20
    elif max_temp > 35:
        risk_score += 10
    else:
        risk_score += 5
    
    # Heat islands component
    heat_island_count = len(heat_islands) if heat_islands else 0
    if heat_island_count > 5:
        risk_score += 20
    elif heat_island_count > 2:
        risk_score += 10
    else:
        risk_score += 5
    
    # Temperature variability
    if temp_variability > 10:
        risk_score += 10
    elif temp_variability > 5:
        risk_score += 5
    
    # Convert to risk level
    if risk_score >= 80:
        return RiskLevel.CRITICAL.value
    elif risk_score >= 60:
        return RiskLevel.HIGH.value
    elif risk_score >= 40:
        return RiskLevel.MODERATE.value
    elif risk_score >= 20:
        return RiskLevel.LOW.value
    else:
        return RiskLevel.NONE.value


# ============================================================================
# 3. Environmental Quality Analysis
# ============================================================================

async def analyze_environmental_quality(
    area_geometry: str,
    buffer_meters: float
) -> Dict[str, Any]:
    """
    Analyze environmental quality including air pollution and waste sites.
    """
    if not POOL_AVAILABLE:
        return _create_unavailable_analysis("environmental_quality")
    
    try:
        # Query environmental anomalies
        env_anomalies = await _query_environmental_anomalies(area_geometry, buffer_meters)
        
        # Count waste sites nearby
        waste_sites = await _count_facilities(
            area_geometry,
            buffer_meters,
            ['waste', 'landfill', 'dump']
        )
        
        # Calculate air quality index (simplified)
        air_quality_index = calculate_air_quality_index(env_anomalies)
        
        # Environmental hazards count
        hazard_count = len([a for a in env_anomalies if a.get('severity') in ['CRITICAL', 'HIGH']])
        
        # Overall quality assessment
        quality_level = assess_environmental_quality_level(
            air_quality_index,
            waste_sites,
            hazard_count,
            env_anomalies
        )
        
        return {
            'air_quality_index': air_quality_index,
            'air_quality_category': air_quality_category(air_quality_index),
            'waste_sites_nearby': waste_sites,
            'environmental_hazards': hazard_count,
            'quality_level': quality_level,
            'anomalies_detected': len(env_anomalies),
            'major_issues': [
                a for a in env_anomalies 
                if a.get('severity') in ['CRITICAL', 'HIGH']
            ][:5],
            'confidence': 0.70
        }
    
    except Exception as e:
        logger.error(f"Environmental quality analysis error: {e}")
        return _create_unavailable_analysis("environmental_quality")


async def _query_environmental_anomalies(
    area_geometry: str,
    buffer_meters: float
) -> List[Dict]:
    """Query environmental anomalies"""
    if not POOL_AVAILABLE:
        return []
    
    try:
        sql_anomalies = """
            SELECT 
                anomaly_type,
                severity,
                confidence_score,
                description,
                ST_AsText(geometry) as location
            FROM spatial_anomalies
            WHERE ST_DWithin(
                geometry::geography,
                ST_GeomFromText($1, 4326)::geography,
                $2
            )
            AND anomaly_type IN (
                'air_pollution', 'water_pollution', 'soil_contamination',
                'environmental_hazard', 'vegetation_stress'
            )
            AND created_at >= NOW() - INTERVAL '90 days'
            ORDER BY severity DESC, confidence_score DESC
            LIMIT 20
        """
        
        rows = await db_pool.fetch(sql_anomalies, area_geometry, buffer_meters)
        
        return [dict(row) for row in rows]
    
    except Exception as e:
        logger.error(f"Environmental anomalies query error: {e}")
        return []


def calculate_air_quality_index(anomalies: List[Dict]) -> float:
    """
    Calculate simplified Air Quality Index (0-500 scale)
    
    0-50: Good
    51-100: Moderate
    101-150: Unhealthy for sensitive groups
    151-200: Unhealthy
    201-300: Very unhealthy
    301+: Hazardous
    """
    # Count pollution anomalies
    pollution_anomalies = [
        a for a in anomalies 
        if a.get('anomaly_type') in ['air_pollution', 'environmental_hazard']
    ]
    
    if not pollution_anomalies:
        return 50.0  # Assume good air quality if no pollution detected
    
    # Calculate based on severity
    critical_count = len([a for a in pollution_anomalies if a.get('severity') == 'CRITICAL'])
    high_count = len([a for a in pollution_anomalies if a.get('severity') == 'HIGH'])
    moderate_count = len([a for a in pollution_anomalies if a.get('severity') == 'MODERATE'])
    
    # Scoring formula
    aqi = 50.0  # Base (good)
    aqi += critical_count * 100  # Each critical adds 100
    aqi += high_count * 50       # Each high adds 50
    aqi += moderate_count * 20   # Each moderate adds 20
    
    return min(500.0, aqi)  # Cap at 500


def air_quality_category(aqi: float) -> str:
    """Convert AQI to category"""
    if aqi <= 50:
        return "GOOD"
    elif aqi <= 100:
        return "MODERATE"
    elif aqi <= 150:
        return "UNHEALTHY_SENSITIVE"
    elif aqi <= 200:
        return "UNHEALTHY"
    elif aqi <= 300:
        return "VERY_UNHEALTHY"
    else:
        return "HAZARDOUS"


def assess_environmental_quality_level(
    aqi: float,
    waste_sites: int,
    hazard_count: int,
    anomalies: List
) -> str:
    """Assess overall environmental quality"""
    score = 100  # Start with perfect score, deduct for issues
    
    # Air quality penalty
    if aqi > 200:
        score -= 40
    elif aqi > 150:
        score -= 30
    elif aqi > 100:
        score -= 20
    elif aqi > 50:
        score -= 10
    
    # Waste sites penalty
    score -= min(20, waste_sites * 5)
    
    # Hazards penalty
    score -= min(30, hazard_count * 10)
    
    # Convert to quality level
    if score >= 80:
        return QualityLevel.EXCELLENT.value
    elif score >= 65:
        return QualityLevel.GOOD.value
    elif score >= 45:
        return QualityLevel.FAIR.value
    elif score >= 25:
        return QualityLevel.POOR.value
    else:
        return QualityLevel.VERY_POOR.value


# ============================================================================
# 4. Urban Services Distribution Analysis
# ============================================================================

async def analyze_urban_services(
    area_geometry: str,
    buffer_meters: float
) -> Dict[str, Any]:
    """
    Analyze distribution of urban services (schools, hospitals, parks, transport).
    """
    if not POOL_AVAILABLE:
        return _create_unavailable_analysis("services")
    
    try:
        # Count facilities by type
        schools = await _count_facilities(area_geometry, buffer_meters, ['school', 'education'])
        hospitals = await _count_facilities(area_geometry, buffer_meters, ['hospital', 'medical', 'health_facility'])
        parks = await _count_facilities(area_geometry, buffer_meters, ['park', 'recreation', 'green_space'])
        water_facilities = await _count_facilities(area_geometry, buffer_meters, ['water_facility', 'water_treatment'])
        sewer_facilities = await _count_facilities(area_geometry, buffer_meters, ['sewer', 'wastewater', 'sewer_facility'])
        public_transport = await _count_facilities(area_geometry, buffer_meters, ['bus_station', 'metro_station', 'transit'])
        
        total_services = schools + hospitals + parks + water_facilities + sewer_facilities + public_transport
        
        # Estimate population for service ratios
        estimated_population = await _estimate_area_population(area_geometry, buffer_meters)
        
        # Calculate service ratios (per 10,000 people)
        service_ratios = calculate_service_ratios(
            schools, hospitals, parks, water_facilities, sewer_facilities,
            estimated_population
        )
        
        # Assess coverage adequacy
        coverage_assessment = assess_service_coverage(
            service_ratios,
            SERVICE_STANDARDS
        )
        
        # Service density (facilities per km²)
        area_km2 = await _calculate_area_size(area_geometry)
        service_density = total_services / area_km2 if area_km2 > 0 else 0
        
        return {
            'schools_count': schools,
            'hospitals_count': hospitals,
            'parks_count': parks,
            'water_facilities_count': water_facilities,
            'sewer_facilities_count': sewer_facilities,
            'public_transport_stations': public_transport,
            'total_services': total_services,
            'service_density_per_km2': round(service_density, 2),
            'estimated_population': estimated_population,
            'service_ratios_per_10k': service_ratios,
            'coverage_assessment': coverage_assessment,
            'confidence': 0.80
        }
    
    except Exception as e:
        logger.error(f"Urban services analysis error: {e}")
        return _create_unavailable_analysis("services")


async def _count_facilities(
    area_geometry: str,
    buffer_meters: float,
    asset_types: List[str]
) -> int:
    """Count facilities of specific types in area"""
    if not POOL_AVAILABLE:
        return 0
    
    try:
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
        
        result = await db_pool.fetchval(sql_count, area_geometry, buffer_meters, asset_types)
        return result if result else 0
    
    except Exception as e:
        logger.error(f"Facility count error: {e}")
        return 0


def calculate_service_ratios(
    schools: int,
    hospitals: int,
    parks: int,
    water: int,
    sewer: int,
    population: int
) -> Dict[str, float]:
    """Calculate service ratios per 10,000 people"""
    pop_factor = (population / 10000) if population > 0 else 1
    
    return {
        'schools_per_10k': round(schools / pop_factor, 2) if pop_factor > 0 else 0,
        'hospitals_per_10k': round(hospitals / pop_factor, 2) if pop_factor > 0 else 0,
        'parks_per_10k': round(parks / pop_factor, 2) if pop_factor > 0 else 0,
        'water_facilities_per_10k': round(water / pop_factor, 2) if pop_factor > 0 else 0,
        'sewer_facilities_per_10k': round(sewer / pop_factor, 2) if pop_factor > 0 else 0
    }


def assess_service_coverage(
    service_ratios: Dict[str, float],
    standards: Dict[str, float]
) -> Dict[str, str]:
    """Assess service coverage adequacy against standards"""
    assessment = {}
    
    # Map ratio keys to standard keys
    ratio_to_standard = {
        'schools_per_10k': 'school',
        'hospitals_per_10k': 'hospital',
        'parks_per_10k': 'park',
        'water_facilities_per_10k': 'water_facility',
        'sewer_facilities_per_10k': 'sewer_facility'
    }
    
    for ratio_key, standard_key in ratio_to_standard.items():
        actual = service_ratios.get(ratio_key, 0)
        standard = standards.get(standard_key, 1.0)
        
        if actual >= standard * 1.2:
            assessment[ratio_key] = ServiceCoverage.EXCELLENT.value
        elif actual >= standard * 0.8:
            assessment[ratio_key] = ServiceCoverage.ADEQUATE.value
        elif actual >= standard * 0.5:
            assessment[ratio_key] = ServiceCoverage.INSUFFICIENT.value
        else:
            assessment[ratio_key] = ServiceCoverage.CRITICAL_GAP.value
    
    return assessment


# ============================================================================
# 5. Accessibility Analysis
# ============================================================================

async def analyze_accessibility(
    area_geometry: str,
    services_distribution: Dict,
    buffer_meters: float
) -> Dict[str, Any]:
    """
    Analyze accessibility including travel time, road connectivity, and service gaps.
    """
    if not POOL_AVAILABLE:
        return _create_unavailable_analysis("accessibility")
    
    try:
        # Analyze road network connectivity
        road_connectivity = await _analyze_road_connectivity(area_geometry, buffer_meters)
        
        # Calculate average distances to services
        service_distances = await _calculate_service_distances(area_geometry, buffer_meters)
        
        # Identify service coverage gaps
        coverage_gaps = identify_service_gaps(
            service_distances,
            services_distribution,
            SERVICE_DISTANCE_STANDARDS
        )
        
        # Calculate overall accessibility score
        accessibility_score = calculate_accessibility_score(
            road_connectivity,
            service_distances,
            coverage_gaps
        )
        
        return {
            'accessibility_score': accessibility_score,
            'accessibility_level': score_to_quality_level(accessibility_score),
            'road_connectivity': road_connectivity,
            'average_distances_to_services': service_distances,
            'service_coverage_gaps': coverage_gaps,
            'confidence': 0.75
        }
    
    except Exception as e:
        logger.error(f"Accessibility analysis error: {e}")
        return _create_unavailable_analysis("accessibility")


async def _analyze_road_connectivity(area_geometry: str, buffer_meters: float) -> Dict:
    """Analyze road network connectivity"""
    if not POOL_AVAILABLE:
        return {'roads_count': 0, 'connectivity_level': 'POOR'}
    
    try:
        # Count roads in area
        roads_count = await _count_facilities(
            area_geometry,
            buffer_meters,
            ['road', 'highway', 'street']
        )
        
        # Calculate road density
        area_km2 = await _calculate_area_size(area_geometry)
        road_density = roads_count / area_km2 if area_km2 > 0 else 0
        
        # Assess connectivity
        if road_density > 20:
            connectivity_level = 'EXCELLENT'
        elif road_density > 10:
            connectivity_level = 'GOOD'
        elif road_density > 5:
            connectivity_level = 'MODERATE'
        else:
            connectivity_level = 'POOR'
        
        return {
            'roads_count': roads_count,
            'road_density_per_km2': round(road_density, 1),
            'connectivity_level': connectivity_level
        }
    
    except Exception as e:
        logger.error(f"Road connectivity error: {e}")
        return {'roads_count': 0, 'connectivity_level': 'POOR'}


async def _calculate_service_distances(area_geometry: str, buffer_meters: float) -> Dict:
    """Calculate average distances to key services"""
    if not POOL_AVAILABLE:
        return {}
    
    try:
        # For simplicity, calculate distance to nearest facility of each type
        service_types = {
            'school': ['school', 'education'],
            'hospital': ['hospital', 'medical'],
            'park': ['park', 'recreation']
        }
        
        distances = {}
        
        for service_name, asset_types in service_types.items():
            sql_distance = """
                SELECT MIN(
                    ST_Distance(
                        geometry::geography,
                        ST_GeomFromText($1, 4326)::geography
                    )
                ) as min_distance
                FROM projects
                WHERE asset_type = ANY($2)
                AND ST_DWithin(
                    geometry::geography,
                    ST_GeomFromText($1, 4326)::geography,
                    $3
                )
            """
            
            min_dist = await db_pool.fetchval(sql_distance, area_geometry, asset_types, buffer_meters)
            distances[f'{service_name}_distance_m'] = round(float(min_dist), 0) if min_dist else 99999
        
        return distances
    
    except Exception as e:
        logger.error(f"Service distance calculation error: {e}")
        return {}


def identify_service_gaps(
    service_distances: Dict,
    services_distribution: Dict,
    standards: Dict
) -> List[str]:
    """Identify service coverage gaps"""
    gaps = []
    
    # Distance-based gaps
    for service_key, distance in service_distances.items():
        service_type = service_key.replace('_distance_m', '')
        standard_distance = standards.get(service_type, 5000)
        
        if distance > standard_distance * 2:
            gaps.append(f"CRITICAL: No {service_type} within {standard_distance*2}m")
        elif distance > standard_distance:
            gaps.append(f"Gap: Nearest {service_type} is {int(distance)}m away (standard: {standard_distance}m)")
    
    # Coverage adequacy gaps
    coverage_assessment = services_distribution.get('coverage_assessment', {})
    for service, level in coverage_assessment.items():
        if level == ServiceCoverage.CRITICAL_GAP.value:
            service_name = service.replace('_per_10k', '')
            gaps.append(f"CRITICAL GAP: Severe shortage of {service_name}")
        elif level == ServiceCoverage.INSUFFICIENT.value:
            service_name = service.replace('_per_10k', '')
            gaps.append(f"Insufficient: {service_name} below recommended levels")
    
    return gaps


def calculate_accessibility_score(
    road_connectivity: Dict,
    service_distances: Dict,
    coverage_gaps: List
) -> float:
    """Calculate overall accessibility score (0-100)"""
    score = 100.0  # Start with perfect score
    
    # Road connectivity penalty
    connectivity_level = road_connectivity.get('connectivity_level', 'POOR')
    if connectivity_level == 'POOR':
        score -= 30
    elif connectivity_level == 'MODERATE':
        score -= 15
    elif connectivity_level == 'GOOD':
        score -= 5
    
    # Service distance penalties
    for service_key, distance in service_distances.items():
        service_type = service_key.replace('_distance_m', '')
        standard = SERVICE_DISTANCE_STANDARDS.get(service_type, 5000)
        
        if distance > standard * 2:
            score -= 15
        elif distance > standard:
            score -= 8
    
    # Coverage gap penalties
    critical_gaps = len([g for g in coverage_gaps if 'CRITICAL' in g])
    score -= critical_gaps * 10
    score -= (len(coverage_gaps) - critical_gaps) * 5
    
    return max(0.0, min(100.0, score))


# ============================================================================
# Overall Scoring and Recommendations
# ============================================================================

def calculate_environmental_score(
    green_coverage: Dict,
    urban_heat: Dict,
    environmental_quality: Dict
) -> float:
    """Calculate overall environmental score (0-100)"""
    score = 0.0
    
    # Green coverage component (0-40 points)
    green_pct = green_coverage.get('green_coverage_pct', 0)
    if green_pct > 40:
        score += 40
    elif green_pct > 25:
        score += 30
    elif green_pct > 15:
        score += 20
    else:
        score += 10
    
    # Heat component (0-30 points) - inverse scoring
    heat_risk = urban_heat.get('heat_risk_level', 'MODERATE')
    if heat_risk == RiskLevel.NONE.value:
        score += 30
    elif heat_risk == RiskLevel.LOW.value:
        score += 22
    elif heat_risk == RiskLevel.MODERATE.value:
        score += 15
    elif heat_risk == RiskLevel.HIGH.value:
        score += 8
    else:  # CRITICAL
        score += 0
    
    # Environmental quality component (0-30 points)
    env_quality = environmental_quality.get('quality_level', 'FAIR')
    if env_quality == QualityLevel.EXCELLENT.value:
        score += 30
    elif env_quality == QualityLevel.GOOD.value:
        score += 22
    elif env_quality == QualityLevel.FAIR.value:
        score += 15
    elif env_quality == QualityLevel.POOR.value:
        score += 8
    else:  # VERY_POOR
        score += 0
    
    return round(score, 1)


def calculate_urban_quality_score(
    services_distribution: Dict,
    accessibility: Dict,
    green_coverage: Dict
) -> float:
    """Calculate overall urban quality score (0-100)"""
    score = 0.0
    
    # Services distribution component (0-40 points)
    coverage_assessment = services_distribution.get('coverage_assessment', {})
    excellent_count = len([v for v in coverage_assessment.values() if v == ServiceCoverage.EXCELLENT.value])
    adequate_count = len([v for v in coverage_assessment.values() if v == ServiceCoverage.ADEQUATE.value])
    
    score += excellent_count * 10
    score += adequate_count * 6
    
    # Accessibility component (0-35 points)
    accessibility_score = accessibility.get('accessibility_score', 50)
    score += (accessibility_score / 100) * 35
    
    # Green space component (0-25 points)
    parks_count = green_coverage.get('parks_count', 0)
    if parks_count > 10:
        score += 25
    elif parks_count > 5:
        score += 18
    elif parks_count > 2:
        score += 10
    else:
        score += 5
    
    return round(score, 1)


def generate_recommendations(
    green_coverage: Dict,
    urban_heat: Dict,
    environmental_quality: Dict,
    services_distribution: Dict,
    accessibility: Dict,
    area_km2: float
) -> List[str]:
    """Generate actionable recommendations"""
    recommendations = []
    
    # Green coverage recommendations
    green_pct = green_coverage.get('green_coverage_pct', 0)
    if green_pct < 20:
        recommendations.append("🌳 CRITICAL: Increase tree planting - area has insufficient green coverage (<20%)")
        trees_needed = int(area_km2 * 200)  # Target 200 trees per km²
        recommendations.append(f"Target: Plant approximately {trees_needed:,} trees to reach minimum standards")
    elif green_pct < 30:
        recommendations.append("🌱 Expand tree planting programs to improve green coverage")
    
    # Urban heat recommendations
    heat_risk = urban_heat.get('heat_risk_level', 'MODERATE')
    if heat_risk in [RiskLevel.CRITICAL.value, RiskLevel.HIGH.value]:
        recommendations.append("🌡️ URGENT: Implement urban heat mitigation strategies")
        recommendations.append("Install green roofs, increase tree canopy, and create cooling corridors")
        heat_islands = urban_heat.get('heat_islands_detected', 0)
        if heat_islands > 0:
            recommendations.append(f"Address {heat_islands} detected urban heat island locations")
    
    # Environmental quality recommendations
    aqi = environmental_quality.get('air_quality_index', 50)
    if aqi > 150:
        recommendations.append("💨 CRITICAL: Air quality is unhealthy - implement pollution reduction measures")
    elif aqi > 100:
        recommendations.append("Monitor and improve air quality through emission controls")
    
    waste_sites = environmental_quality.get('waste_sites_nearby', 0)
    if waste_sites > 2:
        recommendations.append(f"⚠️ {waste_sites} waste sites detected - assess environmental impact and remediation needs")
    
    # Service distribution recommendations
    coverage = services_distribution.get('coverage_assessment', {})
    for service, level in coverage.items():
        service_name = service.replace('_per_10k', '').replace('_', ' ').title()
        if level == ServiceCoverage.CRITICAL_GAP.value:
            recommendations.append(f"🏥 URGENT: Critical shortage of {service_name} - prioritize new construction")
        elif level == ServiceCoverage.INSUFFICIENT.value:
            recommendations.append(f"📍 Improve {service_name} distribution to meet community needs")
    
    # Accessibility recommendations
    accessibility_score = accessibility.get('accessibility_score', 50)
    if accessibility_score < 50:
        recommendations.append("🚗 Poor accessibility detected - improve road network and connectivity")
        gaps = accessibility.get('service_coverage_gaps', [])
        for gap in gaps[:3]:
            if 'CRITICAL' in gap:
                recommendations.append(f"⚠️ {gap}")
    
    # Infrastructure opportunity recommendations
    if len(recommendations) < 3:
        recommendations.append("✅ Area shows good urban environmental conditions - maintain current standards")
    
    return recommendations[:10]  # Top 10 recommendations


def identify_priority_actions(
    green_coverage: Dict,
    urban_heat: Dict,
    environmental_quality: Dict,
    services_distribution: Dict,
    accessibility: Dict
) -> List[Dict]:
    """Identify priority actions with urgency levels"""
    actions = []
    
    # Critical heat islands
    heat_risk = urban_heat.get('heat_risk_level', 'MODERATE')
    if heat_risk in [RiskLevel.CRITICAL.value, RiskLevel.HIGH.value]:
        actions.append({
            'priority': 1,
            'urgency': 'CRITICAL',
            'category': 'Urban Heat',
            'action': 'Implement immediate heat mitigation in identified heat island zones',
            'expected_impact': 'Reduce urban temperatures by 2-5°C'
        })
    
    # Critical service gaps
    coverage = services_distribution.get('coverage_assessment', {})
    critical_services = [k for k, v in coverage.items() if v == ServiceCoverage.CRITICAL_GAP.value]
    if critical_services:
        for service in critical_services[:2]:  # Top 2
            service_name = service.replace('_per_10k', '').replace('_', ' ').title()
            actions.append({
                'priority': 1,
                'urgency': 'HIGH',
                'category': 'Service Distribution',
                'action': f'Construct new {service_name} facilities in underserved areas',
                'expected_impact': 'Improve service coverage to adequate levels'
            })
    
    # Low green coverage
    green_pct = green_coverage.get('green_coverage_pct', 0)
    if green_pct < 15:
        actions.append({
            'priority': 2,
            'urgency': 'HIGH',
            'category': 'Green Coverage',
            'action': 'Launch comprehensive tree planting initiative',
            'expected_impact': 'Increase green coverage from {:.1f}% to 25%+'.format(green_pct)
        })
    
    # Poor air quality
    aqi = environmental_quality.get('air_quality_index', 50)
    if aqi > 150:
        actions.append({
            'priority': 1,
            'urgency': 'CRITICAL',
            'category': 'Air Quality',
            'action': 'Implement emission reduction programs and traffic management',
            'expected_impact': 'Reduce AQI from {:.0f} to below 100'.format(aqi)
        })
    
    # Poor accessibility
    accessibility_score = accessibility.get('accessibility_score', 50)
    if accessibility_score < 40:
        actions.append({
            'priority': 2,
            'urgency': 'MODERATE',
            'category': 'Accessibility',
            'action': 'Improve road network and public transportation infrastructure',
            'expected_impact': 'Enhance accessibility score from {:.1f} to 60+'.format(accessibility_score)
        })
    
    # Sort by priority and urgency
    actions.sort(key=lambda x: x['priority'])
    
    return actions[:5]  # Top 5 priority actions


# ============================================================================
# Helper Functions
# ============================================================================

def score_to_quality_level(score: float) -> str:
    """Convert numeric score to quality level"""
    if score >= 80:
        return QualityLevel.EXCELLENT.value
    elif score >= 65:
        return QualityLevel.GOOD.value
    elif score >= 45:
        return QualityLevel.FAIR.value
    elif score >= 25:
        return QualityLevel.POOR.value
    else:
        return QualityLevel.VERY_POOR.value


async def _get_area_geometry(area_id: str) -> Optional[Dict]:
    """Get area geometry from database"""
    if not POOL_AVAILABLE:
        return None
    
    try:
        # Try querying from projects table or dedicated areas table
        sql_area = """
            SELECT 
                id,
                name,
                ST_AsText(geometry) as geometry
            FROM projects
            WHERE id = $1
            LIMIT 1
        """
        
        row = await db_pool.fetchrow(sql_area, area_id)
        return dict(row) if row else None
    
    except Exception as e:
        logger.error(f"Area geometry query error: {e}")
        return None


async def _calculate_area_size(geometry: str) -> float:
    """Calculate area size in square kilometers"""
    if not POOL_AVAILABLE:
        return 1.0  # Default fallback
    
    try:
        sql_area = """
            SELECT ST_Area(ST_GeomFromText($1, 4326)::geography) / 1000000.0 as area_km2
        """
        
        area_km2 = await db_pool.fetchval(sql_area, geometry)
        return float(area_km2) if area_km2 else 1.0
    
    except Exception as e:
        logger.error(f"Area size calculation error: {e}")
        return 1.0


async def _estimate_area_population(area_geometry: str, buffer_meters: float) -> int:
    """Estimate population in area"""
    if not POOL_AVAILABLE:
        return 10000  # Default estimate
    
    try:
        # Try to get population from project metadata
        sql_pop = """
            SELECT COALESCE(SUM((metadata->>'estimated_population')::INTEGER), 0) as total_pop
            FROM projects
            WHERE ST_DWithin(
                geometry::geography,
                ST_GeomFromText($1, 4326)::geography,
                $2
            )
            AND metadata->>'estimated_population' IS NOT NULL
        """
        
        pop = await db_pool.fetchval(sql_pop, area_geometry, buffer_meters)
        
        if pop and pop > 0:
            return int(pop)
        
        # Fallback: estimate based on area size and typical density
        area_km2 = await _calculate_area_size(area_geometry)
        estimated_pop = int(area_km2 * 2000)  # Assume 2000 people per km²
        
        return max(1000, estimated_pop)  # At least 1000
    
    except Exception as e:
        logger.error(f"Population estimation error: {e}")
        return 10000


def _create_unavailable_analysis(analysis_type: str) -> Dict[str, Any]:
    """Create response for unavailable analysis"""
    defaults = {
        'green_coverage': {
            'tree_count': 0,
            'green_coverage_pct': 0.0,
            'vegetation_quality': 'UNKNOWN',
            'confidence': 0.0,
            'status': 'unavailable'
        },
        'urban_heat': {
            'average_temperature_celsius': 25.0,
            'heat_risk_level': 'UNKNOWN',
            'confidence': 0.0,
            'status': 'unavailable'
        },
        'environmental_quality': {
            'air_quality_index': 50.0,
            'quality_level': 'UNKNOWN',
            'confidence': 0.0,
            'status': 'unavailable'
        },
        'services': {
            'total_services': 0,
            'confidence': 0.0,
            'status': 'unavailable'
        },
        'accessibility': {
            'accessibility_score': 50.0,
            'accessibility_level': 'UNKNOWN',
            'confidence': 0.0,
            'status': 'unavailable'
        }
    }
    
    return defaults.get(analysis_type, {'status': 'unavailable'})


def _create_error_response(message: str) -> Dict[str, Any]:
    """Create error response"""
    return {
        'error': message,
        'environmental_score': 0.0,
        'urban_quality_score': 0.0
    }


# ============================================================================
# Database Persistence
# ============================================================================

async def save_environmental_analysis(report: Dict[str, Any]) -> Optional[str]:
    """Save environmental analysis to database"""
    if not POOL_AVAILABLE:
        return None
    
    try:
        import uuid
        analysis_id = str(uuid.uuid4())
        
        sql_insert = """
            INSERT INTO urban_environment_metrics (
                analysis_id,
                area_id,
                area_size_km2,
                tree_count,
                green_coverage_percentage,
                average_temperature,
                heat_risk_level,
                air_quality_index,
                environmental_score,
                urban_quality_score,
                recommendations,
                created_at
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, NOW())
            RETURNING analysis_id
        """
        
        result = await db_pool.fetchrow(
            sql_insert,
            analysis_id,
            report['area_id'],
            report['area_size_km2'],
            report['green_coverage'].get('tree_count', 0),
            report['green_coverage'].get('green_coverage_pct', 0),
            report['urban_heat'].get('average_temperature_celsius', 0),
            report['urban_heat'].get('heat_risk_level', 'UNKNOWN'),
            report['environmental_quality'].get('air_quality_index', 0),
            report['environmental_score'],
            report['urban_quality_score'],
            json.dumps(report['recommendations'])
        )
        
        logger.info(f"✅ Saved environmental analysis: {analysis_id}")
        return str(result['analysis_id'])
    
    except Exception as e:
        logger.error(f"❌ Failed to save environmental analysis: {e}")
        return None


async def save_services_analysis(area_id: str, services: Dict[str, Any]) -> Optional[str]:
    """Save services distribution analysis"""
    if not POOL_AVAILABLE:
        return None
    
    try:
        import uuid
        analysis_id = str(uuid.uuid4())
        
        sql_insert = """
            INSERT INTO urban_service_distribution (
                analysis_id,
                area_id,
                schools_count,
                hospitals_count,
                parks_count,
                water_facilities_count,
                sewer_facilities_count,
                service_accessibility_score,
                coverage_gaps,
                created_at
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, NOW())
            RETURNING analysis_id
        """
        
        result = await db_pool.fetchrow(
            sql_insert,
            analysis_id,
            area_id,
            services.get('schools_count', 0),
            services.get('hospitals_count', 0),
            services.get('parks_count', 0),
            services.get('water_facilities_count', 0),
            services.get('sewer_facilities_count', 0),
            services.get('service_accessibility_score', 0),
            json.dumps(services.get('coverage_gaps', []))
        )
        
        logger.info(f"✅ Saved services analysis: {analysis_id}")
        return str(result['analysis_id'])
    
    except Exception as e:
        logger.error(f"❌ Failed to save services analysis: {e}")
        return None


# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'analyze_urban_environment',
    'analyze_green_coverage',
    'analyze_urban_heat',
    'analyze_environmental_quality',
    'analyze_urban_services',
    'analyze_accessibility',
    'save_environmental_analysis',
    'save_services_analysis'
]
