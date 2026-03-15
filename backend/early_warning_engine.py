"""
============================================================================
Early Warning and Budget Intelligence Engine
============================================================================
Description: Predictive infrastructure risk and cost estimation system
Date: March 4, 2026
Author: Digital Employees System

Features:
- Multi-source risk analysis (assets, environmental, causal, simulation)
- Severity classification (LOW, MODERATE, HIGH, CRITICAL)
- Time-to-impact estimation (3, 6, 12+ months)
- Budget estimation (min, median, max costs)
- GIS integration for spatial visualization
- Confidence scoring with multi-factor weighting
- Recommended action generation

Integration:
- causal_engine: Causal chain analysis
- risk_engine: Asset risk assessment
- temporal_anomaly_engine: Environmental anomalies
- degradation_engine: Asset degradation trends
============================================================================
"""

import logging
from typing import Dict, Any, Optional, List, Tuple
from datetime import datetime, timedelta
from enum import Enum
import math
import json

# Import async connection pool
try:
    import db_pool
    POOL_AVAILABLE = True
except ImportError:
    POOL_AVAILABLE = False
    logging.warning("⚠️ Connection pool not available")

# Import existing engines
try:
    from causal_engine import generate_project_causal_chain
    CAUSAL_ENGINE_AVAILABLE = True
except ImportError:
    CAUSAL_ENGINE_AVAILABLE = False
    logging.warning("⚠️ Causal engine not available")

try:
    from temporal_anomaly_engine import detect_environmental_anomalies
    ENVIRONMENTAL_ENGINE_AVAILABLE = True
except ImportError:
    ENVIRONMENTAL_ENGINE_AVAILABLE = False
    logging.warning("⚠️ Environmental anomaly engine not available")

try:
    from risk_engine import RiskEngine
    RISK_ENGINE_AVAILABLE = True
except ImportError:
    RISK_ENGINE_AVAILABLE = False
    logging.warning("⚠️ Risk engine not available")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============================================================================
# Enums and Constants
# ============================================================================

class WarningSeverity(str, Enum):
    """Warning severity levels"""
    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class WarningType(str, Enum):
    """Infrastructure warning categories"""
    ROAD_SUBSIDENCE = "road_subsidence_risk"
    PIPELINE_RUPTURE = "pipeline_rupture_risk"
    BRIDGE_DEGRADATION = "bridge_structural_degradation"
    WATER_ACCUMULATION = "water_accumulation_risk"
    SOIL_INSTABILITY = "soil_instability_risk"
    ASSET_FAILURE = "asset_failure_risk"
    ENVIRONMENTAL_HAZARD = "environmental_hazard_risk"
    CASCADING_FAILURE = "cascading_failure_risk"
    VEGETATION_LOSS = "vegetation_loss_risk"
    FLOOD_RISK = "flood_risk"


class TimeToImpact(str, Enum):
    """Estimated time until problem occurs"""
    IMMEDIATE = "immediate"  # < 1 month
    SHORT_TERM = "3_months"  # 1-3 months
    MEDIUM_TERM = "6_months"  # 3-6 months
    LONG_TERM = "12_months"  # 6-12 months
    EXTENDED = "12_plus_months"  # > 12 months


# Cost estimation benchmarks (in local currency per unit)
COST_BENCHMARKS = {
    'road': {
        'inspection_per_km': 5000,
        'preventive_maintenance_per_km': 50000,
        'emergency_repair_per_km': 150000,
        'full_replacement_per_km': 500000,
    },
    'pipeline': {
        'inspection_per_km': 8000,
        'preventive_maintenance_per_km': 80000,
        'emergency_repair_per_km': 250000,
        'full_replacement_per_km': 800000,
    },
    'bridge': {
        'inspection_per_unit': 15000,
        'preventive_maintenance_per_unit': 100000,
        'emergency_repair_per_unit': 500000,
        'full_replacement_per_unit': 2000000,
    },
    'water_system': {
        'inspection_per_km': 6000,
        'preventive_maintenance_per_km': 60000,
        'emergency_repair_per_km': 180000,
        'full_replacement_per_km': 600000,
    },
    'default': {
        'inspection_per_km': 5000,
        'preventive_maintenance_per_km': 50000,
        'emergency_repair_per_km': 150000,
        'full_replacement_per_km': 500000,
    }
}

# Severity multipliers for cost estimation
SEVERITY_COST_MULTIPLIERS = {
    WarningSeverity.LOW: 0.5,
    WarningSeverity.MODERATE: 1.0,
    WarningSeverity.HIGH: 1.5,
    WarningSeverity.CRITICAL: 2.5,
}


# ============================================================================
# Core Warning Generation
# ============================================================================

async def generate_early_warnings(
    project_id: str,
    confidence_threshold: float = 0.5
) -> List[Dict[str, Any]]:
    """
    Generate early warning alerts for a project by analyzing multiple risk sources.
    
    Args:
        project_id: UUID of the project to analyze
        confidence_threshold: Minimum confidence score to generate warning (0.0-1.0)
    
    Returns:
        List of early warning alerts with severity, budget, and recommendations
    """
    logger.info(f"🚨 Generating early warnings for project: {project_id}")
    
    if not POOL_AVAILABLE or db_pool.get_pool() is None:
        raise RuntimeError("Connection pool not initialized")
    
    warnings = []
    
    # Step 1: Gather data from all sources
    logger.info("📊 Gathering multi-source risk data...")
    risk_data = await gather_risk_data(project_id)
    
    if not risk_data:
        logger.warning(f"No risk data available for project {project_id}")
        return []
    
    # Step 2: Analyze asset-based risks
    logger.info("🔧 Analyzing asset degradation risks...")
    asset_warnings = await analyze_asset_risks(project_id, risk_data)
    warnings.extend(asset_warnings)
    
    # Step 3: Analyze environmental risks
    if ENVIRONMENTAL_ENGINE_AVAILABLE:
        logger.info("🌍 Analyzing environmental anomalies...")
        env_warnings = await analyze_environmental_risks(project_id, risk_data)
        warnings.extend(env_warnings)
    
    # Step 4: Analyze causal chain risks
    if CAUSAL_ENGINE_AVAILABLE:
        logger.info("🔗 Analyzing causal chain signals...")
        causal_warnings = await analyze_causal_risks(project_id, risk_data)
        warnings.extend(causal_warnings)
    
    # Step 5: Filter by confidence threshold
    filtered_warnings = [w for w in warnings if w['confidence_score'] >= confidence_threshold]
    
    logger.info(f"✅ Generated {len(filtered_warnings)} warnings (from {len(warnings)} candidates)")
    
    return filtered_warnings


async def gather_risk_data(project_id: str) -> Dict[str, Any]:
    """
    Gather all available risk data for a project from multiple sources.
    
    Returns:
        Dictionary containing project details, risk scores, and anomalies
    """
    # Get project details with risk summary
    project = await db_pool.fetchrow("""
        SELECT 
            p.id,
            p.authority_id,
            p.name,
            p.geometry,
            ST_AsGeoJSON(p.geometry) as geojson,
            ST_AsText(p.geometry) as wkt,
            prs.highest_risk_score,
            prs.highest_risk_category,
            prs.average_confidence,
            prs.risk_details
        FROM projects p
        LEFT JOIN project_risk_summary prs ON p.id = prs.project_id
        WHERE p.id = $1
    """, project_id)
    
    if not project:
        return {}
    
    # Parse risk details for asset information
    risk_details = project.get('risk_details', {})
    if isinstance(risk_details, str):
        try:
            import json
            risk_details = json.loads(risk_details)
        except:
            risk_details = {}
    
    # Get spatial anomalies
    anomalies = []
    try:
        anomalies = await db_pool.fetch("""
            SELECT 
                anomaly_type,
                severity,
                confidence,
                ST_AsGeoJSON(geometry) as anomaly_geojson,
                impact_assessment,
                recommended_actions
            FROM spatial_anomalies
            WHERE project_id = $1
            ORDER BY detected_at DESC
            LIMIT 20
        """, project_id)
    except Exception as e:
        logger.warning(f"Could not fetch spatial anomalies: {e}")
    
    # Get causal analysis data
    causal_data = None
    try:
        causal_data = await db_pool.fetchrow("""
            SELECT 
                combined_causal_confidence as confidence,
                chain_depth,
                causal_chain,
                environmental_signals
            FROM project_causal_analysis
            WHERE project_id = $1
            ORDER BY created_at DESC
            LIMIT 1
        """, project_id)
    except Exception as e:
        logger.warning(f"Could not fetch causal analysis: {e}")
    
    # Get simulation data
    simulation_data = None
    try:
        simulation_data = await db_pool.fetchrow("""
            SELECT 
                simulation_type,
                projected_risk_score,
                risk_reduction_percentage,
                simulation_results
            FROM project_simulations
            WHERE project_id = $1
            ORDER BY created_at DESC
            LIMIT 1
        """, project_id)
    except Exception as e:
        logger.warning(f"Could not fetch simulations: {e}")
    
    # Extract asset-level information from risk_details if available
    assets_info = []
    if risk_details and isinstance(risk_details, dict):
        # Risk details might contain asset breakdowns
        # This is a simplified extraction
        assets_info = risk_details.get('assets', [])
    
    return {
        'project': dict(project),
        'assets': assets_info,
        'anomalies': [dict(a) for a in anomalies],
        'causal': dict(causal_data) if causal_data else None,
        'simulation': dict(simulation_data) if simulation_data else None,
    }


async def analyze_asset_risks(
    project_id: str,
    risk_data: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """
    Analyze asset degradation and failure risks.
    
    Returns:
        List of asset-based warning alerts
    """
    warnings = []
    assets = risk_data.get('assets', [])
    project = risk_data.get('project', {})
    
    for asset in assets:
        # Determine warning type based on asset type and risk
        warning_type = map_asset_to_warning_type(
            asset.get('asset_type', 'unknown'),
            asset.get('risk_classification', 'LOW')
        )
        
        # Calculate severity based on risk score and criticality
        severity = calculate_severity(
            risk_score=asset.get('risk_score', 0),
            criticality=asset.get('criticality_score', 0),
            confidence=asset.get('confidence', 0)
        )
        
        # Estimate time to impact based on remaining life
        time_to_impact = estimate_time_to_impact(
            remaining_life_years=asset.get('remaining_life_years', 10),
            degradation_rate=asset.get('degradation_rate', 0.1),
            probability_of_failure=asset.get('probability_of_failure', 0.1)
        )
        
        # Estimate budget
        budget = estimate_intervention_budget(
            asset_type=asset.get('asset_type', 'default'),
            asset_length_km=asset.get('length_meters', 1000) / 1000,
            severity=severity,
            asset_age=asset.get('current_age_years', 10)
        )
        
        # Calculate confidence score
        confidence = calculate_combined_confidence(
            asset_confidence=asset.get('confidence', 0.5),
            environmental_confidence=0.0,  # Not applicable for asset-only warnings
            causal_confidence=0.0
        )
        
        # Generate recommended actions
        actions = generate_recommended_actions(
            warning_type=warning_type,
            severity=severity,
            time_to_impact=time_to_impact,
            asset_type=asset.get('asset_type', 'unknown')
        )
        
        warning = {
            'project_id': project_id,
            'asset_id': asset.get('asset_id'),
            'warning_type': warning_type,
            'severity': severity.value,
            'confidence_score': round(confidence, 3),
            'estimated_time_to_impact': time_to_impact.value,
            'estimated_budget_min': budget['min'],
            'estimated_budget_median': budget['median'],
            'estimated_budget_max': budget['max'],
            'recommended_action': json.dumps(actions),
            'geometry': asset.get('asset_geojson'),
            'location': {
                'asset_type': asset.get('asset_type'),
                'asset_id': asset.get('asset_id'),
            },
            'affected_area': f"Asset length: {asset.get('length_meters', 0):.0f}m",
            'risk_details': {
                'risk_score': asset.get('risk_score'),
                'criticality_score': asset.get('criticality_score'),
                'probability_of_failure': asset.get('probability_of_failure'),
                'remaining_life_years': asset.get('remaining_life_years'),
                'degradation_rate': asset.get('degradation_rate'),
            }
        }
        
        warnings.append(warning)
    
    return warnings


async def analyze_environmental_risks(
    project_id: str,
    risk_data: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """
    Analyze environmental anomalies and hazards.
    
    Returns:
        List of environment-based warning alerts
    """
    warnings = []
    anomalies = risk_data.get('anomalies', [])
    project = risk_data.get('project', {})
    
    for anomaly in anomalies:
        # Map anomaly type to warning type
        warning_type = map_anomaly_to_warning_type(
            anomaly.get('anomaly_type', 'unknown')
        )
        
        # Map severity
        severity = map_anomaly_severity(
            anomaly.get('severity', 'LOW'),
            anomaly.get('z_score', 0)
        )
        
        # Environmental impacts are typically short to medium term
        time_to_impact = estimate_environmental_impact_time(
            anomaly_type=anomaly.get('anomaly_type'),
            severity=anomaly.get('severity'),
            percent_change=anomaly.get('percent_change', 0)
        )
        
        # Estimate environmental mitigation budget
        budget = estimate_environmental_mitigation_budget(
            anomaly_type=anomaly.get('anomaly_type'),
            severity=severity,
            project_area_km2=1.0  # Simplified
        )
        
        # Confidence from anomaly detection
        confidence = calculate_combined_confidence(
            asset_confidence=0.0,
            environmental_confidence=anomaly.get('confidence_score', 0.5),
            causal_confidence=0.0
        )
        
        # Generate environmental actions
        actions = generate_environmental_actions(
            anomaly_type=anomaly.get('anomaly_type'),
            severity=severity,
            recommended=anomaly.get('recommended_action', '')
        )
        
        warning = {
            'project_id': project_id,
            'asset_id': None,  # Environmental warnings are project-level
            'warning_type': warning_type,
            'severity': severity.value,
            'confidence_score': round(confidence, 3),
            'estimated_time_to_impact': time_to_impact.value,
            'estimated_budget_min': budget['min'],
            'estimated_budget_median': budget['median'],
            'estimated_budget_max': budget['max'],
            'recommended_action': json.dumps(actions),
            'geometry': project.get('geojson'),
            'location': {
                'type': 'project-wide',
                'anomaly_type': anomaly.get('anomaly_type'),
            },
            'affected_area': 'Entire project area',
            'environmental_details': {
                'anomaly_type': anomaly.get('anomaly_type'),
                'z_score': anomaly.get('z_score'),
                'percent_change': anomaly.get('percent_change'),
                'recent_value': anomaly.get('recent_avg_value'),
                'baseline_value': anomaly.get('baseline_avg_value'),
            }
        }
        
        warnings.append(warning)
    
    return warnings


async def analyze_causal_risks(
    project_id: str,
    risk_data: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """
    Analyze causal chain signals for cascading failure risks.
    
    Returns:
        List of causal-chain-based warning alerts
    """
    warnings = []
    causal = risk_data.get('causal')
    project = risk_data.get('project', {})
    
    if not causal:
        return []
    
    # If causal chain shows high confidence of cascading failure
    if causal.get('overall_confidence', 0) >= 0.6:
        severity = WarningSeverity.HIGH if causal.get('overall_confidence') >= 0.8 else WarningSeverity.MODERATE
        
        # Cascading failures are often medium-term
        time_to_impact = TimeToImpact.MEDIUM_TERM
        
        # Budget for cascading failures is typically higher
        budget = estimate_cascading_failure_budget(
            project_risk_score=project.get('highest_risk_score', 50),
            causal_confidence=causal.get('overall_confidence', 0.7)
        )
        
        confidence = calculate_combined_confidence(
            asset_confidence=project.get('average_confidence', 0.5),
            environmental_confidence=0.0,
            causal_confidence=causal.get('overall_confidence', 0.5)
        )
        
        actions = [
            {
                'action': 'conduct_comprehensive_assessment',
                'priority': 'high',
                'description': 'Perform comprehensive multi-asset assessment to identify cascade path'
            },
            {
                'action': 'implement_monitoring',
                'priority': 'high',
                'description': 'Deploy continuous monitoring on critical cascade points'
            },
            {
                'action': 'develop_mitigation_plan',
                'priority': 'medium',
                'description': 'Create detailed mitigation plan for identified cascade risks'
            }
        ]
        
        warning = {
            'project_id': project_id,
            'asset_id': None,
            'warning_type': WarningType.CASCADING_FAILURE.value,
            'severity': severity.value,
            'confidence_score': round(confidence, 3),
            'estimated_time_to_impact': time_to_impact.value,
            'estimated_budget_min': budget['min'],
            'estimated_budget_median': budget['median'],
            'estimated_budget_max': budget['max'],
            'recommended_action': json.dumps(actions),
            'geometry': project.get('geojson'),
            'location': {
                'type': 'project-wide',
                'chain_depth': causal.get('chain_depth'),
            },
            'affected_area': 'Multiple interconnected assets',
            'causal_details': {
                'root_cause': causal.get('root_cause'),
                'final_effect': causal.get('final_effect'),
                'chain_depth': causal.get('chain_depth'),
                'confidence': causal.get('overall_confidence'),
            }
        }
        
        warnings.append(warning)
    
    return warnings


# ============================================================================
# Severity and Classification
# ============================================================================

def calculate_severity(
    risk_score: float,
    criticality: float,
    confidence: float
) -> WarningSeverity:
    """
    Calculate warning severity based on risk score, criticality, and confidence.
    
    Risk Score Scale: 0-100
    Criticality Scale: 0-100
    Confidence Scale: 0.0-1.0
    """
    # Combine factors with weights
    combined_score = (
        risk_score * 0.5 +
        criticality * 0.3 +
        confidence * 20  # Scale confidence to ~0-20 range
    )
    
    if combined_score >= 75:
        return WarningSeverity.CRITICAL
    elif combined_score >= 55:
        return WarningSeverity.HIGH
    elif combined_score >= 35:
        return WarningSeverity.MODERATE
    else:
        return WarningSeverity.LOW


def map_anomaly_severity(anomaly_severity: str, z_score: float) -> WarningSeverity:
    """Map anomaly severity string to warning severity enum."""
    severity_map = {
        'CRITICAL': WarningSeverity.CRITICAL,
        'SEVERE': WarningSeverity.HIGH,
        'MODERATE': WarningSeverity.MODERATE,
        'MINOR': WarningSeverity.LOW,
    }
    
    # Use z-score as fallback
    if anomaly_severity not in severity_map:
        if abs(z_score) >= 3.0:
            return WarningSeverity.CRITICAL
        elif abs(z_score) >= 2.0:
            return WarningSeverity.HIGH
        elif abs(z_score) >= 1.5:
            return WarningSeverity.MODERATE
        else:
            return WarningSeverity.LOW
    
    return severity_map.get(anomaly_severity, WarningSeverity.MODERATE)


# ============================================================================
# Time-to-Impact Estimation
# ============================================================================

def estimate_time_to_impact(
    remaining_life_years: float,
    degradation_rate: float,
    probability_of_failure: float
) -> TimeToImpact:
    """
    Estimate time until infrastructure problem occurs.
    
    Based on remaining life, degradation rate, and probability of failure.
    """
    # Adjust remaining life by degradation rate and PoF
    adjusted_months = remaining_life_years * 12 * (1 - probability_of_failure)
    
    if adjusted_months <= 1:
        return TimeToImpact.IMMEDIATE
    elif adjusted_months <= 3:
        return TimeToImpact.SHORT_TERM
    elif adjusted_months <= 6:
        return TimeToImpact.MEDIUM_TERM
    elif adjusted_months <= 12:
        return TimeToImpact.LONG_TERM
    else:
        return TimeToImpact.EXTENDED


def estimate_environmental_impact_time(
    anomaly_type: str,
    severity: str,
    percent_change: float
) -> TimeToImpact:
    """Estimate time to impact for environmental anomalies."""
    # Environmental impacts are typically faster
    if severity == 'CRITICAL' or abs(percent_change) > 100:
        return TimeToImpact.IMMEDIATE
    elif severity == 'SEVERE' or abs(percent_change) > 50:
        return TimeToImpact.SHORT_TERM
    elif severity == 'MODERATE':
        return TimeToImpact.MEDIUM_TERM
    else:
        return TimeToImpact.LONG_TERM


# ============================================================================
# Budget Estimation
# ============================================================================

def estimate_intervention_budget(
    asset_type: str,
    asset_length_km: float,
    severity: WarningSeverity,
    asset_age: float
) -> Dict[str, float]:
    """
    Estimate intervention budget for asset-based warnings.
    
    Returns dictionary with min, median, max cost estimates.
    """
    # Get cost benchmarks for asset type
    asset_type_lower = asset_type.lower()
    benchmarks = COST_BENCHMARKS.get('default')
    
    for key in COST_BENCHMARKS.keys():
        if key in asset_type_lower:
            benchmarks = COST_BENCHMARKS[key]
            break
    
    # Determine cost type based on severity
    severity_multiplier = SEVERITY_COST_MULTIPLIERS[severity]
    
    # Age multiplier (older assets cost more to fix)
    age_multiplier = 1.0 + (asset_age / 100)  # +1% per year of age
    
    # Calculate base costs
    if 'per_km' in str(benchmarks):
        inspection = benchmarks.get('inspection_per_km', 5000) * asset_length_km
        preventive = benchmarks.get('preventive_maintenance_per_km', 50000) * asset_length_km
        emergency = benchmarks.get('emergency_repair_per_km', 150000) * asset_length_km
        replacement = benchmarks.get('full_replacement_per_km', 500000) * asset_length_km
    else:
        # Per-unit costs (bridges, etc.)
        units = max(1, int(asset_length_km))  # At least 1 unit
        inspection = benchmarks.get('inspection_per_unit', 15000) * units
        preventive = benchmarks.get('preventive_maintenance_per_unit', 100000) * units
        emergency = benchmarks.get('emergency_repair_per_unit', 500000) * units
        replacement = benchmarks.get('full_replacement_per_unit', 2000000) * units
    
    # Apply multipliers
    inspection *= age_multiplier
    preventive *= severity_multiplier * age_multiplier
    emergency *= severity_multiplier * age_multiplier
    replacement *= age_multiplier
    
    # Return range based on severity
    if severity == WarningSeverity.CRITICAL:
        return {
            'min': round(emergency, 2),
            'median': round((emergency + replacement) / 2, 2),
            'max': round(replacement, 2)
        }
    elif severity == WarningSeverity.HIGH:
        return {
            'min': round(preventive, 2),
            'median': round((preventive + emergency) / 2, 2),
            'max': round(emergency, 2)
        }
    elif severity == WarningSeverity.MODERATE:
        return {
            'min': round(inspection, 2),
            'median': round(preventive, 2),
            'max': round(emergency, 2)
        }
    else:  # LOW
        return {
            'min': round(inspection, 2),
            'median': round((inspection + preventive) / 2, 2),
            'max': round(preventive, 2)
        }


def estimate_environmental_mitigation_budget(
    anomaly_type: str,
    severity: WarningSeverity,
    project_area_km2: float
) -> Dict[str, float]:
    """Estimate budget for environmental mitigation measures."""
    # Base costs for environmental interventions (per km²)
    base_inspection = 10000
    base_mitigation = 100000
    base_emergency = 300000
    
    area_cost = project_area_km2 * base_mitigation
    severity_multiplier = SEVERITY_COST_MULTIPLIERS[severity]
    
    if severity == WarningSeverity.CRITICAL:
        return {
            'min': round(area_cost * severity_multiplier * 0.5, 2),
            'median': round(area_cost * severity_multiplier, 2),
            'max': round(area_cost * severity_multiplier * 2.0, 2)
        }
    elif severity == WarningSeverity.HIGH:
        return {
            'min': round(area_cost * 0.3, 2),
            'median': round(area_cost * 0.7, 2),
            'max': round(area_cost * 1.5, 2)
        }
    else:
        return {
            'min': round(base_inspection * project_area_km2, 2),
            'median': round(area_cost * 0.3, 2),
            'max': round(area_cost * 0.8, 2)
        }


def estimate_cascading_failure_budget(
    project_risk_score: float,
    causal_confidence: float
) -> Dict[str, float]:
    """Estimate budget for preventing cascading failures."""
    # Cascading failures are expensive - multiple assets affected
    base_assessment = 50000
    base_mitigation = 500000
    base_comprehensive = 2000000
    
    # Scale by risk and confidence
    scale_factor = (project_risk_score / 50) * causal_confidence
    
    return {
        'min': round(base_assessment * scale_factor, 2),
        'median': round(base_mitigation * scale_factor, 2),
        'max': round(base_comprehensive * scale_factor, 2)
    }


# ============================================================================
# Confidence Scoring
# ============================================================================

def calculate_combined_confidence(
    asset_confidence: float,
    environmental_confidence: float,
    causal_confidence: float
) -> float:
    """
    Combine confidence scores from multiple sources.
    
    Formula: 0.5 * asset + 0.3 * environmental + 0.2 * causal
    """
    combined = (
        0.5 * asset_confidence +
        0.3 * environmental_confidence +
        0.2 * causal_confidence
    )
    
    return max(0.0, min(1.0, combined))  # Clamp to 0-1 range


# ============================================================================
# Warning Type Mapping
# ============================================================================

def map_asset_to_warning_type(asset_type: str, risk_classification: str) -> str:
    """Map asset type and risk to specific warning type."""
    asset_type_lower = asset_type.lower()
    
    if 'road' in asset_type_lower or 'highway' in asset_type_lower:
        return WarningType.ROAD_SUBSIDENCE.value
    elif 'pipeline' in asset_type_lower or 'pipe' in asset_type_lower:
        return WarningType.PIPELINE_RUPTURE.value
    elif 'bridge' in asset_type_lower:
        return WarningType.BRIDGE_DEGRADATION.value
    elif 'water' in asset_type_lower or 'drainage' in asset_type_lower:
        return WarningType.WATER_ACCUMULATION.value
    else:
        return WarningType.ASSET_FAILURE.value


def map_anomaly_to_warning_type(anomaly_type: str) -> str:
    """Map environmental anomaly to warning type."""
    anomaly_lower = anomaly_type.lower()
    
    if 'soil' in anomaly_lower or 'moisture' in anomaly_lower:
        return WarningType.SOIL_INSTABILITY.value
    elif 'ndvi' in anomaly_lower or 'vegetation' in anomaly_lower:
        return WarningType.VEGETATION_LOSS.value
    elif 'rainfall' in anomaly_lower or 'precipitation' in anomaly_lower:
        return WarningType.FLOOD_RISK.value
    else:
        return WarningType.ENVIRONMENTAL_HAZARD.value


# ============================================================================
# Recommended Actions
# ============================================================================

def generate_recommended_actions(
    warning_type: str,
    severity: WarningSeverity,
    time_to_impact: TimeToImpact,
    asset_type: str
) -> List[Dict[str, str]]:
    """Generate specific recommended actions based on warning context."""
    actions = []
    
    # Immediate inspection for high severity or immediate impact
    if severity in [WarningSeverity.CRITICAL, WarningSeverity.HIGH] or time_to_impact == TimeToImpact.IMMEDIATE:
        actions.append({
            'action': 'urgent_inspection',
            'priority': 'critical',
            'description': f'Conduct urgent inspection of {asset_type} within 48 hours',
            'estimated_duration': '2-3 days'
        })
    else:
        actions.append({
            'action': 'schedule_inspection',
            'priority': 'high',
            'description': f'Schedule routine inspection of {asset_type}',
            'estimated_duration': '1-2 weeks'
        })
    
    # Monitoring for medium to high severity
    if severity in [WarningSeverity.HIGH, WarningSeverity.MODERATE]:
        actions.append({
            'action': 'deploy_sensors',
            'priority': 'high',
            'description': 'Deploy continuous monitoring sensors to track degradation',
            'estimated_duration': '1 week'
        })
    
    # Preventive maintenance for moderate severity
    if severity == WarningSeverity.MODERATE:
        actions.append({
            'action': 'preventive_maintenance',
            'priority': 'medium',
            'description': 'Schedule preventive maintenance to extend asset life',
            'estimated_duration': '2-4 weeks'
        })
    
    # Emergency repair for critical severity
    if severity == WarningSeverity.CRITICAL:
        actions.append({
            'action': 'emergency_repair',
            'priority': 'critical',
            'description': 'Mobilize emergency repair team immediately',
            'estimated_duration': '1-2 days'
        })
        actions.append({
            'action': 'coordinate_authorities',
            'priority': 'critical',
            'description': 'Coordinate with adjacent authorities and emergency services',
            'estimated_duration': 'immediate'
        })
    
    # Long-term planning for extended timeframes
    if time_to_impact in [TimeToImpact.LONG_TERM, TimeToImpact.EXTENDED]:
        actions.append({
            'action': 'budget_planning',
            'priority': 'medium',
            'description': 'Include in next budget cycle for planned intervention',
            'estimated_duration': '6-12 months'
        })
    
    return actions


def generate_environmental_actions(
    anomaly_type: str,
    severity: WarningSeverity,
    recommended: str
) -> List[Dict[str, str]]:
    """Generate environmental-specific actions."""
    actions = []
    
    if severity == WarningSeverity.CRITICAL:
        actions.append({
            'action': 'environmental_assessment',
            'priority': 'critical',
            'description': 'Conduct immediate environmental impact assessment',
            'estimated_duration': '3-5 days'
        })
    
    actions.append({
        'action': 'monitor_environmental',
        'priority': 'high',
        'description': f'Deploy environmental monitoring for {anomaly_type}',
        'estimated_duration': '1-2 weeks'
    })
    
    if recommended:
        actions.append({
            'action': 'implement_mitigation',
            'priority': 'medium',
            'description': recommended,
            'estimated_duration': 'varies'
        })
    
    return actions


# ============================================================================
# Database Persistence
# ============================================================================

async def save_warning_to_database(warning: Dict[str, Any]) -> str:
    """
    Save early warning alert to database.
    
    Returns:
        alert_id (UUID string)
    """
    alert_id = await db_pool.fetchval("""
        INSERT INTO early_warning_alerts (
            project_id,
            asset_id,
            warning_type,
            severity,
            confidence_score,
            estimated_time_to_impact,
            estimated_budget_min,
            estimated_budget_median,
            estimated_budget_max,
            recommended_action,
            geometry,
            metadata,
            created_at
        ) VALUES (
            $1, $2, $3, $4, $5, $6, $7, $8, $9, $10, 
            ST_GeomFromGeoJSON($11), $12, NOW()
        )
        RETURNING alert_id
    """,
        warning['project_id'],
        warning.get('asset_id'),
        warning['warning_type'],
        warning['severity'],
        warning['confidence_score'],
        warning['estimated_time_to_impact'],
        warning['estimated_budget_min'],
        warning['estimated_budget_median'],
        warning['estimated_budget_max'],
        warning['recommended_action'],
        warning.get('geometry'),
        json.dumps({
            'location': warning.get('location'),
            'affected_area': warning.get('affected_area'),
            'risk_details': warning.get('risk_details'),
            'environmental_details': warning.get('environmental_details'),
            'causal_details': warning.get('causal_details'),
        })
    )
    
    return str(alert_id)


async def get_active_alerts(
    severity: Optional[str] = None,
    authority_id: Optional[str] = None,
    project_id: Optional[str] = None,
    limit: int = 100
) -> List[Dict[str, Any]]:
    """
    Retrieve active early warning alerts with optional filtering.
    
    Args:
        severity: Filter by severity level (LOW, MODERATE, HIGH, CRITICAL)
        authority_id: Filter by authority
        project_id: Filter by specific project
        limit: Maximum number of alerts to return
    
    Returns:
        List of active alert dictionaries
    """
    # Build dynamic query
    conditions = ["ewa.resolved_at IS NULL"]
    params = []
    param_count = 0
    
    if severity:
        param_count += 1
        conditions.append(f"ewa.severity = ${param_count}")
        params.append(severity)
    
    if project_id:
        param_count += 1
        conditions.append(f"ewa.project_id = ${param_count}")
        params.append(project_id)
    
    if authority_id:
        param_count += 1
        conditions.append(f"p.authority_id = ${param_count}")
        params.append(authority_id)
    
    param_count += 1
    params.append(limit)
    
    where_clause = " AND ".join(conditions)
    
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
            p.name as project_name,
            p.authority_id
        FROM early_warning_alerts ewa
        JOIN projects p ON ewa.project_id = p.id
        WHERE {where_clause}
        ORDER BY 
            CASE ewa.severity
                WHEN 'CRITICAL' THEN 1
                WHEN 'HIGH' THEN 2
                WHEN 'MODERATE' THEN 3
                WHEN 'LOW' THEN 4
            END,
            ewa.created_at DESC
        LIMIT ${param_count}
    """
    
    alerts = await db_pool.fetch(query, *params)
    
    return [dict(alert) for alert in alerts]


# ============================================================================
# Main Entry Point for Testing
# ============================================================================

async def main():
    """Test the early warning engine."""
    import db_pool as pool
    
    print("="*80)
    print("Early Warning and Budget Intelligence Engine - Test")
    print("="*80)
    
    try:
        # Initialize pool
        await pool.create_pool()
        
        # Get a test project
        project = await pool.fetchrow("""
            SELECT id FROM projects 
            WHERE id IN (
                SELECT project_id FROM project_risk_summary
                WHERE highest_risk_score > 30
                LIMIT 1
            )
        """)
        
        if not project:
            print("❌ No suitable test project found")
            return
        
        project_id = str(project['id'])
        print(f"\n📦 Test Project: {project_id}")
        
        # Generate warnings
        print("\n🚨 Generating early warnings...")
        warnings = await generate_early_warnings(project_id, confidence_threshold=0.4)
        
        print(f"\n✅ Generated {len(warnings)} warnings")
        
        # Display summary
        for i, warning in enumerate(warnings[:3], 1):
            print(f"\n{'─'*80}")
            print(f"Warning #{i}")
            print(f"  Type: {warning['warning_type']}")
            print(f"  Severity: {warning['severity']}")
            print(f"  Confidence: {warning['confidence_score']:.1%}")
            print(f"  Time to Impact: {warning['estimated_time_to_impact']}")
            print(f"  Budget Range: ${warning['estimated_budget_min']:,.0f} - ${warning['estimated_budget_max']:,.0f}")
            
            if warning.get('asset_id'):
                print(f"  Asset ID: {warning['asset_id']}")
        
        await pool.close_pool()
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
