"""
============================================================================
Site Suitability Intelligence Engine
============================================================================
Description: Evaluates whether a location is suitable for infrastructure
projects before construction by analyzing multiple risk factors

Author: Digital Employees System
Date: March 5, 2026

Analysis Factors:
1. Soil Stability - Ground conditions and soil moisture risks
2. Environmental Anomalies - Vegetation stress and ecological risks
3. Flood Risk - Historical flooding and water accumulation
4. Spatial Conflicts - Conflicts with existing infrastructure
5. Nearby Infrastructure - Accessibility and connectivity
6. Population Density - Service accessibility and impact

Suitability Score:
- 0: Unsuitable - Critical risks present, project not recommended
- 1: Partially Suitable - Moderate risks, mitigation required
- 2: Suitable - Low risks, ideal for construction

Integrations:
- temporal_anomaly_engine: Environmental and soil analysis
- spatial_conflict_engine: Spatial conflict detection
- forecasting_engine: Long-term infrastructure viability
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
    from temporal_anomaly_engine import (
        detect_environmental_anomalies_for_project
    )
    ANOMALY_ENGINE_AVAILABLE = True
except ImportError:
    ANOMALY_ENGINE_AVAILABLE = False
    logging.warning("⚠️ Temporal anomaly engine not available")

try:
    from spatial_conflict_engine import (
        detect_project_conflicts,
        ConflictSeverity as SpatialConflictSeverity
    )
    CONFLICT_ENGINE_AVAILABLE = True
except ImportError:
    CONFLICT_ENGINE_AVAILABLE = False
    logging.warning("⚠️ Spatial conflict engine not available")

try:
    from forecasting_engine import generate_infrastructure_forecast
    FORECAST_ENGINE_AVAILABLE = True
except ImportError:
    FORECAST_ENGINE_AVAILABLE = False
    logging.warning("⚠️ Forecasting engine not available")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============================================================================
# Suitability Score Definitions
# ============================================================================

class SuitabilityScore(int, Enum):
    """Site suitability classification"""
    UNSUITABLE = 0  # Critical risks, do not proceed
    PARTIALLY_SUITABLE = 1  # Moderate risks, mitigation required
    SUITABLE = 2  # Low risks, ideal for construction


class RiskCategory(str, Enum):
    """Risk categories for site suitability"""
    SOIL_STABILITY = "SOIL_STABILITY"
    ENVIRONMENTAL = "ENVIRONMENTAL"
    FLOOD = "FLOOD"
    SPATIAL_CONFLICT = "SPATIAL_CONFLICT"
    INFRASTRUCTURE_ACCESS = "INFRASTRUCTURE_ACCESS"
    POPULATION_IMPACT = "POPULATION_IMPACT"


class RiskLevel(str, Enum):
    """Risk level classification"""
    NONE = "NONE"  # No risk detected
    LOW = "LOW"  # Minor risk, manageable
    MODERATE = "MODERATE"  # Moderate risk, requires mitigation
    HIGH = "HIGH"  # High risk, significant mitigation needed
    CRITICAL = "CRITICAL"  # Critical risk, project not recommended


# ============================================================================
# Main Site Suitability Analysis Function
# ============================================================================

async def analyze_site_suitability(
    geometry: str,
    project_id: Optional[str] = None,
    asset_type: str = 'road',
    analysis_radius_meters: float = 500.0,
    min_infrastructure_distance: float = 100.0
) -> Dict[str, Any]:
    """
    Comprehensive site suitability analysis for infrastructure projects.
    
    Args:
        geometry: WKT geometry (POINT, LINESTRING, or POLYGON)
        project_id: Optional UUID of existing project
        asset_type: Type of infrastructure ('road', 'bridge', 'pipeline', etc.)
        analysis_radius_meters: Radius for environmental analysis (default 500m)
        min_infrastructure_distance: Minimum safe distance to existing infrastructure (default 100m)
    
    Returns:
        Dictionary containing:
        - suitability_score: 0 (unsuitable), 1 (partially suitable), 2 (suitable)
        - risk_scores: Individual risk scores by category
        - identified_risks: List of specific risks found
        - recommendations: Actionable recommendations
        - confidence: Analysis confidence (0.0-1.0)
        - analysis_timestamp: When analysis was performed
    
    Example:
        result = await analyze_site_suitability(
            geometry='POINT(46.7356 24.6736)',
            asset_type='road'
        )
    """
    if not POOL_AVAILABLE:
        logger.error("Database pool not available")
        return _create_error_response("Database not available")
    
    logger.info(f"🔍 Analyzing site suitability for geometry: {geometry[:50]}...")
    
    analysis_start = datetime.utcnow()
    
    # Initialize risk analysis results
    risk_analysis = {
        'soil_stability': None,
        'environmental': None,
        'flood': None,
        'spatial_conflicts': None,
        'infrastructure_access': None,
        'population_impact': None
    }
    
    confidence_scores = []
    
    # ========================================================================
    # 1. SOIL STABILITY ANALYSIS
    # ========================================================================
    try:
        soil_risk = await analyze_soil_stability(geometry, analysis_radius_meters)
        risk_analysis['soil_stability'] = soil_risk
        confidence_scores.append(soil_risk['confidence'])
        logger.info(f"✅ Soil stability: {soil_risk['risk_level']}")
    except Exception as e:
        logger.error(f"❌ Soil stability analysis failed: {e}")
        risk_analysis['soil_stability'] = _create_unavailable_risk("SOIL_STABILITY")
    
    # ========================================================================
    # 2. ENVIRONMENTAL ANOMALY ANALYSIS
    # ========================================================================
    try:
        env_risk = await analyze_environmental_risks(geometry, analysis_radius_meters, project_id)
        risk_analysis['environmental'] = env_risk
        confidence_scores.append(env_risk['confidence'])
        logger.info(f"✅ Environmental risk: {env_risk['risk_level']}")
    except Exception as e:
        logger.error(f"❌ Environmental analysis failed: {e}")
        risk_analysis['environmental'] = _create_unavailable_risk("ENVIRONMENTAL")
    
    # ========================================================================
    # 3. FLOOD RISK ANALYSIS
    # ========================================================================
    try:
        flood_risk = await analyze_flood_risk(geometry, analysis_radius_meters)
        risk_analysis['flood'] = flood_risk
        confidence_scores.append(flood_risk['confidence'])
        logger.info(f"✅ Flood risk: {flood_risk['risk_level']}")
    except Exception as e:
        logger.error(f"❌ Flood risk analysis failed: {e}")
        risk_analysis['flood'] = _create_unavailable_risk("FLOOD")
    
    # ========================================================================
    # 4. SPATIAL CONFLICT ANALYSIS
    # ========================================================================
    try:
        conflict_risk = await analyze_spatial_conflicts(geometry, project_id)
        risk_analysis['spatial_conflicts'] = conflict_risk
        confidence_scores.append(conflict_risk['confidence'])
        logger.info(f"✅ Spatial conflicts: {conflict_risk['risk_level']}")
    except Exception as e:
        logger.error(f"❌ Spatial conflict analysis failed: {e}")
        risk_analysis['spatial_conflicts'] = _create_unavailable_risk("SPATIAL_CONFLICT")
    
    # ========================================================================
    # 5. NEARBY INFRASTRUCTURE ANALYSIS
    # ========================================================================
    try:
        infra_access = await analyze_infrastructure_proximity(geometry, min_infrastructure_distance)
        risk_analysis['infrastructure_access'] = infra_access
        confidence_scores.append(infra_access['confidence'])
        logger.info(f"✅ Infrastructure accessibility: {infra_access['risk_level']}")
    except Exception as e:
        logger.error(f"❌ Infrastructure analysis failed: {e}")
        risk_analysis['infrastructure_access'] = _create_unavailable_risk("INFRASTRUCTURE_ACCESS")
    
    # ========================================================================
    # 6. POPULATION DENSITY ANALYSIS
    # ========================================================================
    try:
        pop_impact = await analyze_population_accessibility(geometry, analysis_radius_meters)
        risk_analysis['population_impact'] = pop_impact
        confidence_scores.append(pop_impact['confidence'])
        logger.info(f"✅ Population accessibility: {pop_impact['risk_level']}")
    except Exception as e:
        logger.error(f"❌ Population analysis failed: {e}")
        risk_analysis['population_impact'] = _create_unavailable_risk("POPULATION_IMPACT")
    
    # ========================================================================
    # CALCULATE OVERALL SUITABILITY SCORE
    # ========================================================================
    suitability_score, suitability_level = calculate_suitability_score(risk_analysis)
    
    # ========================================================================
    # GENERATE RECOMMENDATIONS
    # ========================================================================
    recommendations = generate_recommendations(risk_analysis, suitability_score)
    
    # ========================================================================
    # COMPILE IDENTIFIED RISKS
    # ========================================================================
    identified_risks = compile_identified_risks(risk_analysis)
    
    # Calculate overall confidence
    overall_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0.0
    
    analysis_duration = (datetime.utcnow() - analysis_start).total_seconds()
    
    result = {
        'suitability_score': suitability_score,
        'suitability_level': suitability_level,
        'risk_scores': {
            'soil_risk': risk_analysis['soil_stability']['risk_level'],
            'flood_risk': risk_analysis['flood']['risk_level'],
            'infrastructure_conflicts': risk_analysis['spatial_conflicts']['conflicts_count'],
            'environmental_risk': risk_analysis['environmental']['risk_level'],
            'population_accessibility': risk_analysis['population_impact']['accessibility_level']
        },
        'detailed_risks': risk_analysis,
        'identified_risks': identified_risks,
        'recommendations': recommendations,
        'confidence': round(overall_confidence, 3),
        'analysis_timestamp': analysis_start.isoformat(),
        'analysis_duration_seconds': round(analysis_duration, 2),
        'geometry': geometry,
        'asset_type': asset_type
    }
    
    logger.info(f"✅ Site suitability analysis complete: Score={suitability_score}/2, Confidence={overall_confidence:.2f}")
    
    return result


# ============================================================================
# Individual Risk Analysis Functions
# ============================================================================

async def analyze_soil_stability(
    geometry: str,
    radius_meters: float
) -> Dict[str, Any]:
    """
    Analyze soil stability by checking soil moisture anomalies and ground conditions.
    
    High soil moisture = unstable ground
    Low soil moisture (drought) = ground subsidence risk
    """
    if not POOL_AVAILABLE:
        return _create_unavailable_risk("SOIL_STABILITY")
    
    try:
        # Query recent soil moisture data (last 30 days)
        recent_start = datetime.utcnow() - timedelta(days=30)
        recent_end = datetime.utcnow()
        
        sql_soil = """
            SELECT 
                AVG(soil_moisture) as avg_moisture,
                STDDEV(soil_moisture) as stddev_moisture,
                MAX(soil_moisture) as max_moisture,
                MIN(soil_moisture) as min_moisture,
                COUNT(*) as observation_count
            FROM nasa_soil_moisture
            WHERE ST_DWithin(
                geometry::geography,
                ST_GeomFromText($1, 4326)::geography,
                $2
            )
            AND observation_date >= $3
            AND observation_date <= $4
            AND soil_moisture IS NOT NULL
        """
        
        soil_data = await db_pool.fetchrow(sql_soil, geometry, radius_meters, recent_start, recent_end)
        
        if not soil_data or soil_data['observation_count'] == 0:
            return {
                'risk_level': RiskLevel.LOW.value,
                'risk_score': 0.2,
                'confidence': 0.3,
                'description': 'Insufficient soil moisture data available',
                'details': {'data_points': 0},
                'recommendations': ['Conduct on-site geotechnical survey']
            }
        
        avg_moisture = float(soil_data['avg_moisture'])
        max_moisture = float(soil_data['max_moisture'])
        stddev = float(soil_data['stddev_moisture']) if soil_data['stddev_moisture'] else 0.0
        
        # Risk scoring based on soil moisture levels
        # Optimal range: 0.2 - 0.4 (20-40% volumetric water content)
        risk_level = RiskLevel.LOW
        risk_score = 0.0
        
        if avg_moisture > 0.5:  # Very high moisture - unstable ground
            risk_level = RiskLevel.CRITICAL
            risk_score = 0.9
            description = f"Critical: Extremely high soil saturation ({avg_moisture:.2f}). Ground instability risk."
        elif avg_moisture > 0.4:  # High moisture
            risk_level = RiskLevel.HIGH
            risk_score = 0.7
            description = f"High: Elevated soil moisture ({avg_moisture:.2f}). Foundation stability concerns."
        elif avg_moisture < 0.15:  # Very low moisture - subsidence risk
            risk_level = RiskLevel.HIGH
            risk_score = 0.65
            description = f"High: Very low soil moisture ({avg_moisture:.2f}). Ground subsidence risk."
        elif avg_moisture < 0.2 or avg_moisture > 0.35:  # Moderate risk
            risk_level = RiskLevel.MODERATE
            risk_score = 0.4
            description = f"Moderate: Soil moisture outside optimal range ({avg_moisture:.2f})."
        else:  # Optimal range
            risk_level = RiskLevel.LOW
            risk_score = 0.15
            description = f"Low: Soil moisture within acceptable range ({avg_moisture:.2f})."
        
        # Increase risk if high variability (unstable conditions)
        if stddev > 0.1:
            risk_score = min(1.0, risk_score + 0.15)
            if risk_level == RiskLevel.LOW:
                risk_level = RiskLevel.MODERATE
        
        confidence = min(0.95, 0.5 + (soil_data['observation_count'] / 20.0))
        
        recommendations = []
        if risk_level in [RiskLevel.CRITICAL, RiskLevel.HIGH]:
            recommendations.extend([
                'Mandatory geotechnical soil investigation required',
                'Consider deep foundation systems',
                'Install drainage systems before construction',
                'Monitor soil moisture during construction'
            ])
        elif risk_level == RiskLevel.MODERATE:
            recommendations.extend([
                'Geotechnical assessment recommended',
                'Consider soil stabilization measures',
                'Monitor ground conditions'
            ])
        else:
            recommendations.append('Standard foundation design acceptable')
        
        return {
            'risk_level': risk_level.value,
            'risk_score': round(risk_score, 2),
            'confidence': round(confidence, 2),
            'description': description,
            'details': {
                'avg_moisture': round(avg_moisture, 3),
                'max_moisture': round(max_moisture, 3),
                'min_moisture': round(float(soil_data['min_moisture']), 3),
                'stddev': round(stddev, 3),
                'data_points': soil_data['observation_count']
            },
            'recommendations': recommendations
        }
    
    except Exception as e:
        logger.error(f"Soil stability analysis error: {e}")
        return _create_unavailable_risk("SOIL_STABILITY")


async def analyze_environmental_risks(
    geometry: str,
    radius_meters: float,
    project_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Analyze environmental risks using temporal anomaly detection.
    
    Checks for:
    - Vegetation stress (NDVI anomalies)
    - Ecological disturbances
    - Environmental protected zones
    """
    if not ANOMALY_ENGINE_AVAILABLE or not POOL_AVAILABLE:
        return _create_unavailable_risk("ENVIRONMENTAL")
    
    try:
        # If project_id provided, use anomaly engine
        if project_id:
            anomalies = await detect_environmental_anomalies_for_project(project_id)
        else:
            # Query spatial_anomalies directly for geometry
            sql_anomalies = """
                SELECT 
                    anomaly_type,
                    severity,
                    confidence_score,
                    description,
                    created_at
                FROM spatial_anomalies
                WHERE ST_DWithin(
                    geometry::geography,
                    ST_GeomFromText($1, 4326)::geography,
                    $2
                )
                AND created_at >= NOW() - INTERVAL '90 days'
                ORDER BY severity DESC, confidence_score DESC
                LIMIT 20
            """
            
            anomaly_rows = await db_pool.fetch(sql_anomalies, geometry, radius_meters)
            anomalies = [dict(row) for row in anomaly_rows]
        
        if not anomalies:
            return {
                'risk_level': RiskLevel.NONE.value,
                'risk_score': 0.0,
                'confidence': 0.7,
                'description': 'No environmental anomalies detected in area',
                'details': {'anomaly_count': 0},
                'recommendations': ['Proceed with standard environmental assessment']
            }
        
        # Analyze anomaly severity
        critical_count = sum(1 for a in anomalies if a.get('severity') == 'CRITICAL')
        high_count = sum(1 for a in anomalies if a.get('severity') == 'HIGH')
        total_count = len(anomalies)
        
        # Calculate risk
        risk_level = RiskLevel.LOW
        risk_score = 0.0
        
        if critical_count > 0:
            risk_level = RiskLevel.CRITICAL
            risk_score = 0.85
            description = f"Critical: {critical_count} critical environmental anomalies detected"
        elif high_count >= 3:
            risk_level = RiskLevel.HIGH
            risk_score = 0.7
            description = f"High: {high_count} high-severity environmental anomalies detected"
        elif high_count > 0 or total_count >= 5:
            risk_level = RiskLevel.MODERATE
            risk_score = 0.45
            description = f"Moderate: {total_count} environmental anomalies detected"
        else:
            risk_level = RiskLevel.LOW
            risk_score = 0.2
            description = f"Low: {total_count} minor environmental anomalies detected"
        
        # Extract anomaly types
        anomaly_types = list(set(a.get('anomaly_type', 'unknown') for a in anomalies))
        
        recommendations = []
        if risk_level in [RiskLevel.CRITICAL, RiskLevel.HIGH]:
            recommendations.extend([
                'Comprehensive environmental impact assessment required',
                'Consult environmental regulatory authorities',
                'Consider alternative site location',
                'Implement environmental monitoring program'
            ])
        elif risk_level == RiskLevel.MODERATE:
            recommendations.extend([
                'Environmental assessment recommended',
                'Monitor vegetation and ecological indicators',
                'Plan erosion control measures'
            ])
        else:
            recommendations.append('Standard environmental precautions sufficient')
        
        avg_confidence = sum(a.get('confidence_score', 0.5) for a in anomalies) / total_count if total_count > 0 else 0.5
        
        return {
            'risk_level': risk_level.value,
            'risk_score': round(risk_score, 2),
            'confidence': round(avg_confidence, 2),
            'description': description,
            'details': {
                'total_anomalies': total_count,
                'critical_anomalies': critical_count,
                'high_anomalies': high_count,
                'anomaly_types': anomaly_types
            },
            'recommendations': recommendations
        }
    
    except Exception as e:
        logger.error(f"Environmental risk analysis error: {e}")
        return _create_unavailable_risk("ENVIRONMENTAL")


async def analyze_flood_risk(
    geometry: str,
    radius_meters: float
) -> Dict[str, Any]:
    """
    Analyze flood risk by examining historical rainfall patterns and soil saturation.
    
    High rainfall + high soil moisture = flood risk
    """
    if not POOL_AVAILABLE:
        return _create_unavailable_risk("FLOOD")
    
    try:
        # Query rainfall data (last 90 days)
        recent_start = datetime.utcnow() - timedelta(days=90)
        recent_end = datetime.utcnow()
        
        sql_rainfall = """
            SELECT 
                AVG(rainfall_mm) as avg_rainfall,
                MAX(rainfall_mm) as max_rainfall,
                SUM(CASE WHEN rainfall_mm > 50 THEN 1 ELSE 0 END) as heavy_rain_days,
                COUNT(*) as observation_count
            FROM nasa_rainfall
            WHERE ST_DWithin(
                geometry::geography,
                ST_GeomFromText($1, 4326)::geography,
                $2
            )
            AND observation_date >= $3
            AND observation_date <= $4
            AND rainfall_mm IS NOT NULL
        """
        
        rainfall_data = await db_pool.fetchrow(sql_rainfall, geometry, radius_meters, recent_start, recent_end)
        
        # Query soil moisture (recent)
        sql_soil = """
            SELECT AVG(soil_moisture) as avg_moisture
            FROM nasa_soil_moisture
            WHERE ST_DWithin(
                geometry::geography,
                ST_GeomFromText($1, 4326)::geography,
                $2
            )
            AND observation_date >= $3
            AND soil_moisture IS NOT NULL
        """
        
        soil_data = await db_pool.fetchrow(sql_soil, geometry, radius_meters, 
                                           datetime.utcnow() - timedelta(days=30))
        
        if not rainfall_data or rainfall_data['observation_count'] == 0:
            return {
                'risk_level': RiskLevel.LOW.value,
                'risk_score': 0.3,
                'confidence': 0.3,
                'description': 'Insufficient rainfall data for flood risk assessment',
                'details': {'data_points': 0},
                'recommendations': ['Review local flood zone maps', 'Consult hydrological studies']
            }
        
        avg_rainfall = float(rainfall_data['avg_rainfall']) if rainfall_data['avg_rainfall'] else 0.0
        max_rainfall = float(rainfall_data['max_rainfall']) if rainfall_data['max_rainfall'] else 0.0
        heavy_rain_days = rainfall_data['heavy_rain_days']
        
        avg_moisture = float(soil_data['avg_moisture']) if soil_data and soil_data['avg_moisture'] else 0.3
        
        # Flood risk scoring
        risk_level = RiskLevel.LOW
        risk_score = 0.0
        
        # Combined risk: high rainfall + high soil saturation = flood risk
        flood_indicator = (avg_rainfall / 10.0) + (avg_moisture * 2.0) + (heavy_rain_days / 5.0)
        
        if flood_indicator > 2.5 or heavy_rain_days >= 10:
            risk_level = RiskLevel.CRITICAL
            risk_score = 0.9
            description = f"Critical: High flood risk detected. {heavy_rain_days} heavy rain days, avg rainfall {avg_rainfall:.1f}mm"
        elif flood_indicator > 1.8 or heavy_rain_days >= 5:
            risk_level = RiskLevel.HIGH
            risk_score = 0.7
            description = f"High: Elevated flood risk. {heavy_rain_days} heavy rain days detected"
        elif flood_indicator > 1.0 or heavy_rain_days >= 2:
            risk_level = RiskLevel.MODERATE
            risk_score = 0.45
            description = f"Moderate: Some flood risk indicators present"
        else:
            risk_level = RiskLevel.LOW
            risk_score = 0.2
            description = f"Low: Minimal flood risk based on recent patterns"
        
        confidence = min(0.9, 0.4 + (rainfall_data['observation_count'] / 50.0))
        
        recommendations = []
        if risk_level in [RiskLevel.CRITICAL, RiskLevel.HIGH]:
            recommendations.extend([
                'Mandatory hydrological assessment required',
                'Design elevated foundation or flood protection systems',
                'Install comprehensive drainage infrastructure',
                'Avoid construction during rainy season',
                'Consider alternative location in lower flood risk zone'
            ])
        elif risk_level == RiskLevel.MODERATE:
            recommendations.extend([
                'Hydrological assessment recommended',
                'Design adequate drainage systems',
                'Plan flood mitigation measures'
            ])
        else:
            recommendations.extend([
                'Standard drainage design acceptable',
                'Monitor rainfall during construction'
            ])
        
        return {
            'risk_level': risk_level.value,
            'risk_score': round(risk_score, 2),
            'confidence': round(confidence, 2),
            'description': description,
            'details': {
                'avg_rainfall_mm': round(avg_rainfall, 1),
                'max_rainfall_mm': round(max_rainfall, 1),
                'heavy_rain_days': heavy_rain_days,
                'avg_soil_moisture': round(avg_moisture, 2),
                'flood_indicator': round(flood_indicator, 2),
                'data_points': rainfall_data['observation_count']
            },
            'recommendations': recommendations
        }
    
    except Exception as e:
        logger.error(f"Flood risk analysis error: {e}")
        return _create_unavailable_risk("FLOOD")


async def analyze_spatial_conflicts(
    geometry: str,
    project_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Analyze spatial conflicts with existing infrastructure and projects.
    
    Uses spatial_conflict_engine to detect:
    - Project overlaps
    - Asset intersections
    - Environmental zone conflicts
    """
    if not CONFLICT_ENGINE_AVAILABLE or not POOL_AVAILABLE:
        # Fallback to direct database query
        return await _analyze_conflicts_direct(geometry)
    
    try:
        if not project_id:
            # Create temporary project entry for conflict detection
            temp_id = await _create_temp_analysis_record(geometry)
            conflicts = await detect_project_conflicts(temp_id, proximity_threshold_meters=100.0)
            # Clean up temp record
            await _delete_temp_analysis_record(temp_id)
        else:
            conflicts = await detect_project_conflicts(project_id, proximity_threshold_meters=100.0)
        
        if not conflicts:
            return {
                'risk_level': RiskLevel.NONE.value,
                'risk_score': 0.0,
                'confidence': 0.9,
                'description': 'No spatial conflicts detected',
                'details': {
                    'conflicts_count': 0,
                    'critical_conflicts': 0
                },
                'recommendations': ['Proceed with standard spatial planning']
            }
        
        # Analyze conflict severity
        critical_conflicts = [c for c in conflicts if c.get('severity') == 'CRITICAL']
        high_conflicts = [c for c in conflicts if c.get('severity') == 'HIGH']
        total_conflicts = len(conflicts)
        
        risk_level = RiskLevel.LOW
        risk_score = 0.0
        
        if len(critical_conflicts) > 0:
            risk_level = RiskLevel.CRITICAL
            risk_score = 0.9
            description = f"Critical: {len(critical_conflicts)} critical spatial conflicts detected"
        elif len(high_conflicts) >= 3:
            risk_level = RiskLevel.HIGH
            risk_score = 0.75
            description = f"High: {len(high_conflicts)} high-severity conflicts detected"
        elif len(high_conflicts) > 0 or total_conflicts >= 5:
            risk_level = RiskLevel.MODERATE
            risk_score = 0.5
            description = f"Moderate: {total_conflicts} spatial conflicts detected"
        else:
            risk_level = RiskLevel.LOW
            risk_score = 0.25
            description = f"Low: {total_conflicts} minor spatial conflicts"
        
        # Extract conflict types
        conflict_types = list(set(c.get('conflict_type', 'unknown') for c in conflicts))
        
        recommendations = []
        if risk_level in [RiskLevel.CRITICAL, RiskLevel.HIGH]:
            recommendations.extend([
                'Resolve critical spatial conflicts before proceeding',
                'Coordinate with existing infrastructure owners',
                'Consider alternative alignment or location',
                'Conduct detailed spatial conflict resolution planning'
            ])
        elif risk_level == RiskLevel.MODERATE:
            recommendations.extend([
                'Address spatial conflicts during design phase',
                'Coordinate with affected stakeholders',
                'Plan conflict mitigation measures'
            ])
        else:
            recommendations.append('Monitor spatial conflicts during construction')
        
        return {
            'risk_level': risk_level.value,
            'risk_score': round(risk_score, 2),
            'confidence': 0.95,
            'description': description,
            'details': {
                'conflicts_count': total_conflicts,
                'critical_conflicts': len(critical_conflicts),
                'high_conflicts': len(high_conflicts),
                'conflict_types': conflict_types
            },
            'conflicts': conflicts[:5],  # Include top 5 conflicts
            'recommendations': recommendations
        }
    
    except Exception as e:
        logger.error(f"Spatial conflict analysis error: {e}")
        return _create_unavailable_risk("SPATIAL_CONFLICT")


async def _analyze_conflicts_direct(geometry: str) -> Dict[str, Any]:
    """Fallback direct database query for conflicts when engine unavailable"""
    if not POOL_AVAILABLE:
        return _create_unavailable_risk("SPATIAL_CONFLICT")
    
    try:
        # Check for nearby projects
        sql_projects = """
            SELECT COUNT(*) as count
            FROM projects
            WHERE ST_DWithin(
                geometry::geography,
                ST_GeomFromText($1, 4326)::geography,
                100.0
            )
        """
        
        nearby_projects = await db_pool.fetchval(sql_projects, geometry)
        
        # Check for nearby infrastructure (if table exists)
        try:
            sql_assets = """
                SELECT COUNT(*) as count
                FROM infrastructure_assets
                WHERE ST_DWithin(
                    geometry::geography,
                    ST_GeomFromText($1, 4326)::geography,
                    50.0
                )
            """
            nearby_assets = await db_pool.fetchval(sql_assets, geometry)
        except:
            nearby_assets = 0
        
        total_conflicts = nearby_projects + nearby_assets
        
        if total_conflicts == 0:
            risk_level = RiskLevel.NONE
            risk_score = 0.0
            description = "No nearby infrastructure detected"
        elif total_conflicts <= 2:
            risk_level = RiskLevel.LOW
            risk_score = 0.3
            description = f"Low: {total_conflicts} nearby infrastructure elements"
        elif total_conflicts <= 5:
            risk_level = RiskLevel.MODERATE
            risk_score = 0.5
            description = f"Moderate: {total_conflicts} nearby infrastructure elements"
        else:
            risk_level = RiskLevel.HIGH
            risk_score = 0.7
            description = f"High: {total_conflicts} nearby infrastructure elements"
        
        return {
            'risk_level': risk_level.value,
            'risk_score': round(risk_score, 2),
            'confidence': 0.6,
            'description': description,
            'details': {
                'conflicts_count': total_conflicts,
                'nearby_projects': nearby_projects,
                'nearby_assets': nearby_assets
            },
            'recommendations': ['Detailed spatial conflict analysis recommended']
        }
    
    except Exception as e:
        logger.error(f"Direct conflict analysis error: {e}")
        return _create_unavailable_risk("SPATIAL_CONFLICT")


async def analyze_infrastructure_proximity(
    geometry: str,
    min_distance_meters: float
) -> Dict[str, Any]:
    """
    Analyze proximity to existing infrastructure for accessibility.
    
    Too close = conflict risk
    Too far = poor accessibility
    Optimal = good connectivity without conflicts
    """
    if not POOL_AVAILABLE:
        return _create_unavailable_risk("INFRASTRUCTURE_ACCESS")
    
    try:
        # Check distance to nearest roads
        sql_roads = """
            SELECT 
                MIN(ST_Distance(
                    geometry::geography,
                    ST_GeomFromText($1, 4326)::geography
                )) as min_distance
            FROM projects
            WHERE asset_type IN ('road', 'highway', 'street')
            AND geometry IS NOT NULL
        """
        
        roads_data = await db_pool.fetchrow(sql_roads, geometry)
        min_road_distance = float(roads_data['min_distance']) if roads_data and roads_data['min_distance'] else 999999.0
        
        # Check distance to utilities (pipelines, power lines)
        sql_utilities = """
            SELECT 
                COUNT(*) as nearby_utilities
            FROM projects
            WHERE asset_type IN ('pipeline', 'power_line', 'sewer', 'water_main')
            AND ST_DWithin(
                geometry::geography,
                ST_GeomFromText($1, 4326)::geography,
                $2
            )
        """
        
        utilities_data = await db_pool.fetchrow(sql_utilities, geometry, min_distance_meters * 2)
        nearby_utilities = utilities_data['nearby_utilities'] if utilities_data else 0
        
        # Accessibility scoring
        # Optimal: 100-500m from roads, some utilities within 200m
        risk_level = RiskLevel.LOW
        risk_score = 0.0
        
        if min_road_distance < min_distance_meters:
            risk_level = RiskLevel.MODERATE
            risk_score = 0.5
            description = f"Moderate: Very close to existing road ({min_road_distance:.0f}m). Conflict risk."
        elif min_road_distance > 2000:
            risk_level = RiskLevel.HIGH
            risk_score = 0.65
            description = f"High: Far from existing roads ({min_road_distance:.0f}m). Poor accessibility."
        elif min_road_distance > 1000:
            risk_level = RiskLevel.MODERATE
            risk_score = 0.4
            description = f"Moderate: Moderate distance to roads ({min_road_distance:.0f}m)."
        else:
            risk_level = RiskLevel.LOW
            risk_score = 0.15
            description = f"Low: Good proximity to existing roads ({min_road_distance:.0f}m)."
        
        # Adjust based on utilities
        if nearby_utilities > 5:
            risk_score = min(1.0, risk_score + 0.2)
            if risk_level == RiskLevel.LOW:
                risk_level = RiskLevel.MODERATE
        
        accessibility_level = "EXCELLENT" if min_road_distance < 300 and nearby_utilities > 0 else \
                             "GOOD" if min_road_distance < 800 else \
                             "MODERATE" if min_road_distance < 1500 else \
                             "POOR"
        
        recommendations = []
        if min_road_distance > 1000:
            recommendations.extend([
                'Plan access road construction',
                'Increase budget for site access development',
                'Consider logistics for materials transport'
            ])
        elif min_road_distance < min_distance_meters:
            recommendations.extend([
                'Coordinate with road authorities',
                'Plan traffic management during construction',
                'Ensure minimum clearance from existing roads'
            ])
        else:
            recommendations.append('Existing road access adequate')
        
        if nearby_utilities > 3:
            recommendations.append('Coordinate utility relocations if needed')
        
        confidence = 0.8 if min_road_distance < 999999 else 0.4
        
        return {
            'risk_level': risk_level.value,
            'risk_score': round(risk_score, 2),
            'confidence': confidence,
            'description': description,
            'accessibility_level': accessibility_level,
            'details': {
                'min_road_distance_meters': round(min_road_distance, 0),
                'nearby_utilities': nearby_utilities
            },
            'recommendations': recommendations
        }
    
    except Exception as e:
        logger.error(f"Infrastructure proximity analysis error: {e}")
        return _create_unavailable_risk("INFRASTRUCTURE_ACCESS")


async def analyze_population_accessibility(
    geometry: str,
    radius_meters: float
) -> Dict[str, Any]:
    """
    Analyze population density and service accessibility.
    
    High density = good for service infrastructure (water, sewer)
    Low density = may not justify investment
    """
    if not POOL_AVAILABLE:
        return _create_unavailable_risk("POPULATION_IMPACT")
    
    try:
        # Check nearby projects for population indicators
        sql_population = """
            SELECT 
                COALESCE(SUM((metadata->>'estimated_population')::INTEGER), 0) as total_population,
                COUNT(*) as nearby_projects
            FROM projects
            WHERE ST_DWithin(
                geometry::geography,
                ST_GeomFromText($1, 4326)::geography,
                $2
            )
            AND metadata->>'estimated_population' IS NOT NULL
        """
        
        pop_data = await db_pool.fetchrow(sql_population, geometry, radius_meters)
        
        estimated_population = pop_data['total_population'] if pop_data else 0
        nearby_projects = pop_data['nearby_projects'] if pop_data else 0
        
        # If no data, estimate from nearby_projects as proxy
        if estimated_population == 0 and nearby_projects > 0:
            # Rough estimate: more projects = higher activity = higher population
            estimated_population = nearby_projects * 500
        elif estimated_population == 0:
            estimated_population = 1000  # Default assumption
        
        # Accessibility scoring based on population density
        # population_density = population per sq km
        area_sq_km = (math.pi * radius_meters * radius_meters) / 1_000_000
        population_density = estimated_population / area_sq_km if area_sq_km > 0 else 0
        
        risk_level = RiskLevel.LOW
        risk_score = 0.0
        accessibility_level = "MODERATE"
        
        if population_density > 5000:  # High density
            risk_level = RiskLevel.LOW
            risk_score = 0.1
            accessibility_level = "EXCELLENT"
            description = f"Excellent: High population density ({population_density:.0f}/km²). High service demand."
        elif population_density > 1000:  # Medium density
            risk_level = RiskLevel.LOW
            risk_score = 0.2
            accessibility_level = "GOOD"
            description = f"Good: Moderate population density ({population_density:.0f}/km²)."
        elif population_density > 100:  # Low density
            risk_level = RiskLevel.MODERATE
            risk_score = 0.4
            accessibility_level = "MODERATE"
            description = f"Moderate: Low population density ({population_density:.0f}/km²). Limited service demand."
        else:  # Very low density
            risk_level = RiskLevel.HIGH
            risk_score = 0.6
            accessibility_level = "POOR"
            description = f"Poor: Very low population density ({population_density:.0f}/km²). Minimal service demand."
        
        recommendations = []
        if population_density < 100:
            recommendations.extend([
                'Reevaluate project economic viability',
                'Consider phased implementation',
                'Explore regional connectivity benefits'
            ])
        elif population_density < 1000:
            recommendations.extend([
                'Design for future population growth',
                'Consider scalability in design'
            ])
        else:
            recommendations.extend([
                'High service demand justifies investment',
                'Plan for high capacity infrastructure'
            ])
        
        confidence = 0.5  # Population data is estimated, medium confidence
        
        return {
            'risk_level': risk_level.value,
            'risk_score': round(risk_score, 2),
            'confidence': confidence,
            'description': description,
            'accessibility_level': accessibility_level,
            'details': {
                'estimated_population': estimated_population,
                'population_density_per_km2': round(population_density, 0),
                'analysis_radius_km': round(radius_meters / 1000, 1),
                'nearby_projects': nearby_projects
            },
            'recommendations': recommendations
        }
    
    except Exception as e:
        logger.error(f"Population accessibility analysis error: {e}")
        return _create_unavailable_risk("POPULATION_IMPACT")


# ============================================================================
# Suitability Score Calculation
# ============================================================================

def calculate_suitability_score(
    risk_analysis: Dict[str, Dict[str, Any]]
) -> Tuple[int, str]:
    """
    Calculate overall suitability score based on all risk factors.
    
    Scoring Logic:
    - If ANY risk is CRITICAL → UNSUITABLE (0)
    - If 2+ HIGH risks OR 1 HIGH + 3+ MODERATE → PARTIALLY SUITABLE (1)
    - Otherwise → SUITABLE (2)
    
    Returns:
        Tuple of (score, level_name)
    """
    risk_levels = []
    for category, risk_data in risk_analysis.items():
        if risk_data and isinstance(risk_data, dict):
            risk_level = risk_data.get('risk_level', 'LOW')
            risk_levels.append(risk_level)
    
    # Count risk levels
    critical_count = risk_levels.count('CRITICAL')
    high_count = risk_levels.count('HIGH')
    moderate_count = risk_levels.count('MODERATE')
    
    # Determine suitability
    if critical_count > 0:
        return (SuitabilityScore.UNSUITABLE.value, "UNSUITABLE")
    elif high_count >= 2 or (high_count >= 1 and moderate_count >= 3):
        return (SuitabilityScore.PARTIALLY_SUITABLE.value, "PARTIALLY_SUITABLE")
    else:
        return (SuitabilityScore.SUITABLE.value, "SUITABLE")


def generate_recommendations(
    risk_analysis: Dict[str, Dict[str, Any]],
    suitability_score: int
) -> List[str]:
    """
    Generate actionable recommendations based on suitability analysis.
    """
    recommendations = []
    
    # Overall recommendation based on score
    if suitability_score == SuitabilityScore.UNSUITABLE.value:
        recommendations.append("⚠️ SITE NOT RECOMMENDED: Critical risks identified. Consider alternative location.")
    elif suitability_score == SuitabilityScore.PARTIALLY_SUITABLE.value:
        recommendations.append("⚡ SITE REQUIRES MITIGATION: Moderate to high risks present. Comprehensive risk mitigation required.")
    else:
        recommendations.append("✅ SITE SUITABLE: Low risks identified. Standard construction practices applicable.")
    
    # Collect specific recommendations from each risk category
    for category, risk_data in risk_analysis.items():
        if risk_data and isinstance(risk_data, dict):
            category_recommendations = risk_data.get('recommendations', [])
            if category_recommendations and risk_data.get('risk_level') in ['CRITICAL', 'HIGH', 'MODERATE']:
                recommendations.extend(category_recommendations)
    
    # Remove duplicates while preserving order
    seen = set()
    unique_recommendations = []
    for rec in recommendations:
        if rec not in seen:
            seen.add(rec)
            unique_recommendations.append(rec)
    
    return unique_recommendations


def compile_identified_risks(
    risk_analysis: Dict[str, Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """
    Compile list of identified risks with details.
    """
    identified_risks = []
    
    for category, risk_data in risk_analysis.items():
        if risk_data and isinstance(risk_data, dict):
            risk_level = risk_data.get('risk_level', 'NONE')
            
            # Only include risks that are MODERATE or higher
            if risk_level in ['CRITICAL', 'HIGH', 'MODERATE']:
                identified_risks.append({
                    'category': category,
                    'risk_level': risk_level,
                    'risk_score': risk_data.get('risk_score', 0.0),
                    'description': risk_data.get('description', ''),
                    'confidence': risk_data.get('confidence', 0.0)
                })
    
    # Sort by risk score (highest first)
    identified_risks.sort(key=lambda x: x['risk_score'], reverse=True)
    
    return identified_risks


# ============================================================================
# Database Persistence
# ============================================================================

async def save_suitability_analysis(
    analysis_result: Dict[str, Any],
    project_id: Optional[str] = None
) -> Optional[str]:
    """
    Save suitability analysis results to database.
    
    Returns:
        analysis_id if successful, None otherwise
    """
    if not POOL_AVAILABLE:
        return None
    
    try:
        import uuid
        analysis_id = str(uuid.uuid4())
        
        # Extract key fields
        geometry_wkt = analysis_result.get('geometry')
        suitability_score = analysis_result.get('suitability_score')
        risk_scores = analysis_result.get('risk_scores', {})
        confidence = analysis_result.get('confidence')
        
        sql_insert = """
            INSERT INTO site_suitability_analysis (
                analysis_id,
                project_id,
                geometry,
                soil_risk,
                flood_risk,
                infrastructure_conflicts,
                environmental_risk,
                population_accessibility,
                suitability_score,
                recommendations,
                confidence,
                created_at
            ) VALUES ($1, $2, ST_GeomFromText($3, 4326), $4, $5, $6, $7, $8, $9, $10, $11, NOW())
            RETURNING analysis_id
        """
        
        recommendations_json = json.dumps(analysis_result.get('recommendations', []))
        
        result = await db_pool.fetchrow(
            sql_insert,
            analysis_id,
            project_id,
            geometry_wkt,
            risk_scores.get('soil_risk', 'UNKNOWN'),
            risk_scores.get('flood_risk', 'UNKNOWN'),
            risk_scores.get('infrastructure_conflicts', 0),
            risk_scores.get('environmental_risk', 'UNKNOWN'),
            risk_scores.get('population_accessibility', 'UNKNOWN'),
            suitability_score,
            recommendations_json,
            confidence
        )
        
        logger.info(f"✅ Saved suitability analysis: {analysis_id}")
        return str(result['analysis_id'])
    
    except Exception as e:
        logger.error(f"❌ Failed to save suitability analysis: {e}")
        return None


async def get_project_suitability_analysis(
    project_id: str
) -> Optional[Dict[str, Any]]:
    """
    Retrieve latest suitability analysis for a project.
    """
    if not POOL_AVAILABLE:
        return None
    
    try:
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
                recommendations,
                confidence,
                created_at
            FROM site_suitability_analysis
            WHERE project_id = $1
            ORDER BY created_at DESC
            LIMIT 1
        """
        
        row = await db_pool.fetchrow(sql_query, project_id)
        
        if not row:
            return None
        
        return dict(row)
    
    except Exception as e:
        logger.error(f"❌ Failed to retrieve suitability analysis: {e}")
        return None


# ============================================================================
# Helper Functions
# ============================================================================

def _create_unavailable_risk(category: str) -> Dict[str, Any]:
    """Create risk response when analysis is unavailable"""
    return {
        'risk_level': RiskLevel.LOW.value,
        'risk_score': 0.3,
        'confidence': 0.1,
        'description': f'{category} analysis unavailable',
        'details': {'status': 'unavailable'},
        'recommendations': [f'{category} analysis recommended']
    }


def _create_error_response(message: str) -> Dict[str, Any]:
    """Create error response"""
    return {
        'suitability_score': 1,  # Partially suitable by default
        'suitability_level': 'PARTIALLY_SUITABLE',
        'risk_scores': {},
        'identified_risks': [],
        'recommendations': [f'Error: {message}'],
        'confidence': 0.0,
        'analysis_timestamp': datetime.utcnow().isoformat(),
        'error': message
    }


async def _create_temp_analysis_record(geometry: str) -> str:
    """Create temporary project record for conflict analysis"""
    import uuid
    temp_id = str(uuid.uuid4())
    
    if not POOL_AVAILABLE:
        return temp_id
    
    try:
        await db_pool.execute("""
            INSERT INTO projects (id, name, geometry, asset_type, status)
            VALUES ($1, $2, ST_GeomFromText($3, 4326), $4, $5)
        """, temp_id, '_temp_suitability_analysis', geometry, 'unknown', 'analysis')
        
        return temp_id
    except Exception as e:
        logger.error(f"Failed to create temp record: {e}")
        return temp_id


async def _delete_temp_analysis_record(temp_id: str) -> None:
    """Delete temporary project record"""
    if not POOL_AVAILABLE:
        return
    
    try:
        await db_pool.execute("DELETE FROM projects WHERE id = $1", temp_id)
    except Exception as e:
        logger.error(f"Failed to delete temp record: {e}")


# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'analyze_site_suitability',
    'save_suitability_analysis',
    'get_project_suitability_analysis',
    'SuitabilityScore',
    'RiskLevel',
    'RiskCategory'
]
