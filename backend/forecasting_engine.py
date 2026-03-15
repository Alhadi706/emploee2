"""
============================================================================
Infrastructure Forecasting Engine
============================================================================
Description: Long-term infrastructure risk prediction (3-10 years)
Date: March 5, 2026
Author: Digital Employees System

Features:
- Asset age analysis with expected lifespan modeling
- Degradation trend analysis with curve fitting
- Environmental anomaly impact assessment
- Repair history pattern analysis
- Operational stress modeling
- Remaining useful life (RUL) estimation
- Projected failure year calculation
- Multi-year risk level forecasting
- Integration with early warning system for strategic alerts

Analysis Signals:
1. Asset Age - Time-based deterioration modeling
2. Degradation Trends - Historical degradation rate analysis
3. Environmental Anomalies - Climate and environmental stress factors
4. Repair History - Maintenance effectiveness analysis
5. Operational Stress - Usage intensity and load factors

Forecasting Horizon: 3-10 years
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

# Import early warning engine for strategic alerts
try:
    from early_warning_engine import save_warning_to_database
    EARLY_WARNING_AVAILABLE = True
except ImportError:
    EARLY_WARNING_AVAILABLE = False
    logging.warning("⚠️ Early warning engine not available")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============================================================================
# Enums and Constants
# ============================================================================

class AssetType(str, Enum):
    """Infrastructure asset types"""
    ROAD = "road"
    BRIDGE = "bridge"
    PIPELINE = "pipeline"
    WATER_SYSTEM = "water_system"
    DRAINAGE = "drainage"
    ELECTRICAL = "electrical"
    BUILDING = "building"
    TUNNEL = "tunnel"


class ConditionLevel(str, Enum):
    """Current asset condition levels"""
    EXCELLENT = "EXCELLENT"  # 90-100%
    GOOD = "GOOD"            # 70-89%
    FAIR = "FAIR"            # 50-69%
    POOR = "POOR"            # 30-49%
    CRITICAL = "CRITICAL"    # 0-29%


class ForecastConfidence(str, Enum):
    """Forecast confidence levels"""
    VERY_HIGH = "VERY_HIGH"  # 0.9-1.0
    HIGH = "HIGH"            # 0.75-0.89
    MEDIUM = "MEDIUM"        # 0.6-0.74
    LOW = "LOW"              # 0.4-0.59
    VERY_LOW = "VERY_LOW"    # 0-0.39


# Expected asset lifespans (years) - industry standards
ASSET_LIFESPAN = {
    AssetType.ROAD: 25,
    AssetType.BRIDGE: 75,
    AssetType.PIPELINE: 50,
    AssetType.WATER_SYSTEM: 40,
    AssetType.DRAINAGE: 35,
    AssetType.ELECTRICAL: 30,
    AssetType.BUILDING: 60,
    AssetType.TUNNEL: 100,
}

# Replacement cost estimates (USD per unit) - regional averages
REPLACEMENT_COST_BASE = {
    AssetType.ROAD: 500000,      # per km
    AssetType.BRIDGE: 2500000,   # per unit
    AssetType.PIPELINE: 800000,  # per km
    AssetType.WATER_SYSTEM: 600000,
    AssetType.DRAINAGE: 400000,
    AssetType.ELECTRICAL: 350000,
    AssetType.BUILDING: 1500000,
    AssetType.TUNNEL: 15000000,
}


# ============================================================================
# Core Forecasting Functions
# ============================================================================

async def analyze_asset_age(asset_id: str, asset_type: str) -> Dict[str, Any]:
    """
    Analyze asset age and calculate age-based degradation.
    
    Args:
        asset_id: UUID of the asset
        asset_type: Type of asset (road, bridge, etc.)
    
    Returns:
        Dict with age analysis:
        - current_age_years
        - expected_lifespan_years
        - age_ratio (0-1, where 1 = end of life)
        - age_based_condition (0-100%)
    """
    try:
        asset_data = await db_pool.fetchrow("""
            SELECT 
                installation_date,
                commissioning_date,
                created_at
            FROM projects
            WHERE id = $1
        """, asset_id)
        
        if not asset_data:
            logger.warning(f"Asset {asset_id} not found")
            return None
        
        # Determine installation date (use oldest available date)
        installation_date = (
            asset_data.get('installation_date') or 
            asset_data.get('commissioning_date') or 
            asset_data.get('created_at')
        )
        
        if not installation_date:
            logger.warning(f"No installation date for asset {asset_id}")
            return None
        
        # Calculate current age
        current_age_years = (datetime.now() - installation_date).days / 365.25
        
        # Get expected lifespan for asset type
        asset_type_enum = AssetType(asset_type) if asset_type in [e.value for e in AssetType] else AssetType.ROAD
        expected_lifespan = ASSET_LIFESPAN.get(asset_type_enum, 25)
        
        # Calculate age ratio (0-1)
        age_ratio = min(current_age_years / expected_lifespan, 1.0)
        
        # Age-based condition using exponential decay model
        # Good assets degrade slowly initially, then accelerate
        age_based_condition = 100 * math.exp(-2.5 * age_ratio)
        
        return {
            'asset_id': asset_id,
            'asset_type': asset_type,
            'installation_date': installation_date.isoformat(),
            'current_age_years': round(current_age_years, 1),
            'expected_lifespan_years': expected_lifespan,
            'age_ratio': round(age_ratio, 3),
            'age_based_condition': round(age_based_condition, 1),
        }
        
    except Exception as e:
        logger.error(f"Error analyzing asset age: {e}")
        return None


async def analyze_degradation_trends(asset_id: str, project_id: str) -> Dict[str, Any]:
    """
    Analyze historical degradation trends and extrapolate future degradation.
    
    Uses linear regression on historical degradation observations to predict future rates.
    
    Args:
        asset_id: UUID of the asset
        project_id: UUID of the project
    
    Returns:
        Dict with degradation trend analysis:
        - observation_count
        - degradation_rate_per_year (% condition per year)
        - trend_direction (improving, stable, degrading)
        - extrapolated_3year_condition
        - extrapolated_10year_condition
    """
    try:
        # Fetch historical degradation observations from project_risk_summary
        observations = await db_pool.fetch("""
            SELECT 
                highest_risk_score,
                created_at
            FROM project_risk_summary
            WHERE project_id = $1
            ORDER BY created_at ASC
        """, project_id)
        
        if not observations or len(observations) < 2:
            logger.info(f"Insufficient degradation data for project {project_id}")
            return {
                'observation_count': len(observations) if observations else 0,
                'degradation_rate_per_year': 0.0,
                'trend_direction': 'unknown',
                'data_quality': 'insufficient',
            }
        
        # Convert risk scores to condition scores (100 - risk_score)
        condition_data = [
            (obs['created_at'], 100 - obs['highest_risk_score']) 
            for obs in observations
        ]
        
        # Calculate degradation rate using linear regression
        n = len(condition_data)
        
        # Convert dates to years since first observation
        first_date = condition_data[0][0]
        x_values = [(d[0] - first_date).days / 365.25 for d in condition_data]
        y_values = [d[1] for d in condition_data]
        
        # Simple linear regression: y = mx + b
        x_mean = sum(x_values) / n
        y_mean = sum(y_values) / n
        
        numerator = sum((x_values[i] - x_mean) * (y_values[i] - y_mean) for i in range(n))
        denominator = sum((x_values[i] - x_mean) ** 2 for i in range(n))
        
        if denominator == 0:
            slope = 0
        else:
            slope = numerator / denominator
        
        intercept = y_mean - slope * x_mean
        
        # Degradation rate (negative slope = degrading)
        degradation_rate_per_year = -slope  # Positive value means degrading
        
        # Determine trend direction
        if abs(slope) < 0.5:
            trend_direction = 'stable'
        elif slope < 0:
            trend_direction = 'degrading'
        else:
            trend_direction = 'improving'
        
        # Current condition (latest observation)
        current_condition = y_values[-1]
        
        # Extrapolate future conditions
        extrapolated_3year = max(0, current_condition + (slope * 3))
        extrapolated_5year = max(0, current_condition + (slope * 5))
        extrapolated_10year = max(0, current_condition + (slope * 10))
        
        return {
            'observation_count': n,
            'degradation_rate_per_year': round(degradation_rate_per_year, 2),
            'trend_direction': trend_direction,
            'current_condition': round(current_condition, 1),
            'extrapolated_3year_condition': round(extrapolated_3year, 1),
            'extrapolated_5year_condition': round(extrapolated_5year, 1),
            'extrapolated_10year_condition': round(extrapolated_10year, 1),
            'data_quality': 'sufficient',
            'regression_slope': round(slope, 3),
            'regression_intercept': round(intercept, 2),
        }
        
    except Exception as e:
        logger.error(f"Error analyzing degradation trends: {e}")
        return {
            'observation_count': 0,
            'degradation_rate_per_year': 0.0,
            'trend_direction': 'unknown',
            'data_quality': 'error',
        }


async def analyze_environmental_impact(project_id: str) -> Dict[str, Any]:
    """
    Analyze environmental anomaly impact on asset degradation.
    
    Environmental factors accelerate degradation:
    - Ground deformation
    - Water accumulation
    - Vegetation loss
    - Temperature extremes
    
    Args:
        project_id: UUID of the project
    
    Returns:
        Dict with environmental impact analysis:
        - anomaly_count
        - critical_anomaly_count
        - high_anomaly_count
        - environmental_stress_factor (1.0-3.0 multiplier)
        - dominant_anomaly_type
    """
    try:
        # Fetch spatial anomalies affecting project
        anomalies = await db_pool.fetch("""
            SELECT 
                anomaly_type,
                severity,
                confidence,
                ST_Area(geometry::geography) / 1000000 AS area_km2
            FROM spatial_anomalies
            WHERE project_id = $1
                AND created_at > NOW() - INTERVAL '2 years'
        """, project_id)
        
        if not anomalies:
            return {
                'anomaly_count': 0,
                'critical_anomaly_count': 0,
                'high_anomaly_count': 0,
                'environmental_stress_factor': 1.0,
                'dominant_anomaly_type': None,
            }
        
        # Count by severity
        critical_count = sum(1 for a in anomalies if a['severity'] == 'CRITICAL')
        high_count = sum(1 for a in anomalies if a['severity'] == 'HIGH')
        moderate_count = sum(1 for a in anomalies if a['severity'] == 'MODERATE')
        
        # Calculate environmental stress factor
        # CRITICAL adds 0.5, HIGH adds 0.3, MODERATE adds 0.1
        stress_factor = 1.0 + (critical_count * 0.5) + (high_count * 0.3) + (moderate_count * 0.1)
        stress_factor = min(stress_factor, 3.0)  # Cap at 3x
        
        # Find dominant anomaly type
        anomaly_types = [a['anomaly_type'] for a in anomalies]
        dominant_type = max(set(anomaly_types), key=anomaly_types.count) if anomaly_types else None
        
        return {
            'anomaly_count': len(anomalies),
            'critical_anomaly_count': critical_count,
            'high_anomaly_count': high_count,
            'moderate_anomaly_count': moderate_count,
            'environmental_stress_factor': round(stress_factor, 2),
            'dominant_anomaly_type': dominant_type,
        }
        
    except Exception as e:
        logger.error(f"Error analyzing environmental impact: {e}")
        return {
            'anomaly_count': 0,
            'environmental_stress_factor': 1.0,
        }


async def analyze_repair_history(project_id: str) -> Dict[str, Any]:
    """
    Analyze repair history and maintenance effectiveness.
    
    Args:
        project_id: UUID of the project
    
    Returns:
        Dict with repair history analysis:
        - total_repairs
        - repairs_last_year
        - repairs_last_5_years
        - average_repair_interval_months
        - maintenance_effectiveness (0-1, where 1 = effective)
        - repair_trend (increasing, stable, decreasing)
    """
    try:
        # Fetch repair records from project simulations or decision options
        repairs = await db_pool.fetch("""
            SELECT 
                created_at,
                decision_type,
                estimated_impact
            FROM project_decision_options
            WHERE project_id = $1
                AND decision_type IN ('repair', 'maintenance', 'upgrade')
            ORDER BY created_at DESC
        """, project_id)
        
        if not repairs:
            return {
                'total_repairs': 0,
                'repairs_last_year': 0,
                'repairs_last_5_years': 0,
                'maintenance_effectiveness': 0.5,  # Neutral
                'repair_trend': 'unknown',
                'data_available': False,
            }
        
        total_repairs = len(repairs)
        
        # Count repairs by time period
        now = datetime.now()
        repairs_last_year = sum(
            1 for r in repairs 
            if (now - r['created_at']).days <= 365
        )
        repairs_last_5_years = sum(
            1 for r in repairs 
            if (now - r['created_at']).days <= 365 * 5
        )
        
        # Calculate average repair interval
        if len(repairs) > 1:
            repair_dates = sorted([r['created_at'] for r in repairs])
            intervals = [
                (repair_dates[i+1] - repair_dates[i]).days 
                for i in range(len(repair_dates) - 1)
            ]
            avg_interval_days = sum(intervals) / len(intervals)
            avg_interval_months = avg_interval_days / 30.44
        else:
            avg_interval_months = None
        
        # Maintenance effectiveness based on repair frequency
        # More frequent repairs = less effective maintenance
        if repairs_last_year == 0:
            effectiveness = 0.9  # No repairs needed = good
        elif repairs_last_year <= 2:
            effectiveness = 0.7  # Occasional repairs = acceptable
        elif repairs_last_year <= 5:
            effectiveness = 0.5  # Frequent repairs = concerning
        else:
            effectiveness = 0.3  # Very frequent repairs = poor
        
        # Repair trend (comparing last year to previous years)
        if total_repairs >= 2:
            repairs_prev_years = repairs_last_5_years - repairs_last_year
            years_considered = min(4, (now - repairs[-1]['created_at']).days / 365)
            if years_considered > 0:
                avg_prev_years = repairs_prev_years / years_considered
                if repairs_last_year > avg_prev_years * 1.5:
                    repair_trend = 'increasing'
                elif repairs_last_year < avg_prev_years * 0.5:
                    repair_trend = 'decreasing'
                else:
                    repair_trend = 'stable'
            else:
                repair_trend = 'unknown'
        else:
            repair_trend = 'insufficient_data'
        
        return {
            'total_repairs': total_repairs,
            'repairs_last_year': repairs_last_year,
            'repairs_last_5_years': repairs_last_5_years,
            'average_repair_interval_months': round(avg_interval_months, 1) if avg_interval_months else None,
            'maintenance_effectiveness': round(effectiveness, 2),
            'repair_trend': repair_trend,
            'data_available': True,
        }
        
    except Exception as e:
        logger.error(f"Error analyzing repair history: {e}")
        return {
            'total_repairs': 0,
            'maintenance_effectiveness': 0.5,
            'data_available': False,
        }


async def analyze_operational_stress(project_id: str, asset_type: str) -> Dict[str, Any]:
    """
    Analyze operational stress factors.
    
    Operational stress includes:
    - Usage intensity (traffic volume, load)
    - Environmental exposure
    - Criticality level
    
    Args:
        project_id: UUID of the project
        asset_type: Type of asset
    
    Returns:
        Dict with operational stress analysis:
        - stress_level (LOW, MODERATE, HIGH, CRITICAL)
        - stress_factor (1.0-2.0 multiplier)
        - criticality_score (0-100)
    """
    try:
        # Fetch project risk data
        risk_data = await db_pool.fetchrow("""
            SELECT 
                highest_risk_score,
                risk_category
            FROM project_risk_summary
            WHERE project_id = $1
            ORDER BY created_at DESC
            LIMIT 1
        """, project_id)
        
        if not risk_data:
            return {
                'stress_level': 'MODERATE',
                'stress_factor': 1.0,
                'criticality_score': 50,
            }
        
        risk_score = risk_data['highest_risk_score']
        
        # Map risk score to stress level
        if risk_score >= 80:
            stress_level = 'CRITICAL'
            stress_factor = 2.0
        elif risk_score >= 60:
            stress_level = 'HIGH'
            stress_factor = 1.5
        elif risk_score >= 40:
            stress_level = 'MODERATE'
            stress_factor = 1.2
        else:
            stress_level = 'LOW'
            stress_factor = 1.0
        
        return {
            'stress_level': stress_level,
            'stress_factor': stress_factor,
            'criticality_score': risk_score,
            'risk_category': risk_data['risk_category'],
        }
        
    except Exception as e:
        logger.error(f"Error analyzing operational stress: {e}")
        return {
            'stress_level': 'MODERATE',
            'stress_factor': 1.0,
            'criticality_score': 50,
        }


# ============================================================================
# Degradation Curve Generation
# ============================================================================

def generate_degradation_curve(
    current_condition: float,
    degradation_rate: float,
    environmental_factor: float,
    operational_factor: float,
    maintenance_effectiveness: float,
    years_ahead: int = 10
) -> List[Dict[str, Any]]:
    """
    Generate multi-year degradation curve.
    
    Uses exponential decay model with environmental and operational multipliers:
    condition(t) = current * exp(-k * t * env_factor * op_factor / maintenance)
    
    Args:
        current_condition: Current condition (0-100%)
        degradation_rate: Base degradation rate per year
        environmental_factor: Environmental stress multiplier (1.0-3.0)
        operational_factor: Operational stress multiplier (1.0-2.0)
        maintenance_effectiveness: Maintenance quality (0-1)
        years_ahead: Number of years to forecast
    
    Returns:
        List of condition forecasts by year
    """
    curve = []
    
    # Adjust degradation rate with factors
    # Higher environmental/operational stress = faster degradation
    # Better maintenance = slower degradation
    maintenance_divisor = max(maintenance_effectiveness, 0.3)  # Prevent division issues
    adjusted_rate = degradation_rate * environmental_factor * operational_factor / maintenance_divisor
    
    # Decay constant (exponential model)
    k = adjusted_rate / 100
    
    for year in range(years_ahead + 1):
        # Exponential decay
        predicted_condition = current_condition * math.exp(-k * year)
        predicted_condition = max(0, min(100, predicted_condition))
        
        # Determine condition level
        if predicted_condition >= 90:
            condition_level = ConditionLevel.EXCELLENT
        elif predicted_condition >= 70:
            condition_level = ConditionLevel.GOOD
        elif predicted_condition >= 50:
            condition_level = ConditionLevel.FAIR
        elif predicted_condition >= 30:
            condition_level = ConditionLevel.POOR
        else:
            condition_level = ConditionLevel.CRITICAL
        
        curve.append({
            'year': datetime.now().year + year,
            'years_from_now': year,
            'predicted_condition': round(predicted_condition, 1),
            'condition_level': condition_level.value,
        })
    
    return curve


# ============================================================================
# Core Forecasting Logic
# ============================================================================

async def generate_infrastructure_forecast(
    project_id: str,
    asset_id: Optional[str] = None,
    asset_type: str = 'road',
    forecast_years: int = 10
) -> Dict[str, Any]:
    """
    Generate comprehensive infrastructure forecast for a project.
    
    This is the main forecasting function that combines all analysis signals:
    1. Asset age analysis
    2. Degradation trend analysis
    3. Environmental impact assessment
    4. Repair history analysis
    5. Operational stress analysis
    
    Then generates:
    - Degradation curve (multi-year forecast)
    - Remaining useful life estimation
    - Projected failure year
    - Risk levels over time
    - Confidence scoring
    
    Args:
        project_id: UUID of the project
        asset_id: Optional UUID of specific asset
        asset_type: Type of asset (road, bridge, etc.)
        forecast_years: Number of years to forecast (3-10)
    
    Returns:
        Complete forecast dictionary
    """
    try:
        logger.info(f"Generating infrastructure forecast for project {project_id}")
        
        # Use project_id as asset_id if not provided
        if not asset_id:
            asset_id = project_id
        
        # Step 1: Analyze all signals in parallel
        age_analysis = await analyze_asset_age(asset_id, asset_type)
        degradation_analysis = await analyze_degradation_trends(asset_id, project_id)
        environmental_analysis = await analyze_environmental_impact(project_id)
        repair_analysis = await analyze_repair_history(project_id)
        stress_analysis = await analyze_operational_stress(project_id, asset_type)
        
        # Step 2: Determine current condition
        # Weight multiple sources: age-based (40%), degradation trend (60%)
        if age_analysis and degradation_analysis and degradation_analysis.get('data_quality') == 'sufficient':
            current_condition = (
                age_analysis['age_based_condition'] * 0.4 +
                degradation_analysis['current_condition'] * 0.6
            )
        elif age_analysis:
            current_condition = age_analysis['age_based_condition']
        elif degradation_analysis and degradation_analysis.get('current_condition'):
            current_condition = degradation_analysis['current_condition']
        else:
            current_condition = 70.0  # Default assumption
        
        # Step 3: Calculate degradation rate
        if degradation_analysis and degradation_analysis.get('degradation_rate_per_year'):
            base_degradation_rate = max(
                degradation_analysis['degradation_rate_per_year'], 
                2.0  # Minimum 2% per year
            )
        else:
            # Fallback: estimate from age if no trend data
            if age_analysis:
                age_ratio = age_analysis['age_ratio']
                # Assets degrade faster as they age
                base_degradation_rate = 2.0 + (age_ratio * 8.0)  # 2-10% per year
            else:
                base_degradation_rate = 5.0  # Default
        
        # Step 4: Get multiplier factors
        environmental_factor = environmental_analysis.get('environmental_stress_factor', 1.0)
        operational_factor = stress_analysis.get('stress_factor', 1.0)
        maintenance_effectiveness = repair_analysis.get('maintenance_effectiveness', 0.5)
        
        # Step 5: Generate degradation curve
        degradation_curve = generate_degradation_curve(
            current_condition=current_condition,
            degradation_rate=base_degradation_rate,
            environmental_factor=environmental_factor,
            operational_factor=operational_factor,
            maintenance_effectiveness=maintenance_effectiveness,
            years_ahead=forecast_years
        )
        
        # Step 6: Calculate remaining useful life
        # Find year when condition drops below 20% (critical threshold)
        critical_threshold = 20.0
        remaining_life_years = None
        projected_failure_year = None
        
        for forecast in degradation_curve:
            if forecast['predicted_condition'] < critical_threshold:
                remaining_life_years = forecast['years_from_now']
                projected_failure_year = forecast['year']
                break
        
        # If never reaches critical within forecast period
        if remaining_life_years is None:
            remaining_life_years = forecast_years
            projected_failure_year = datetime.now().year + forecast_years
        
        # Step 7: Calculate confidence score
        confidence_factors = []
        
        # Age data available
        if age_analysis:
            confidence_factors.append(0.9)
        
        # Degradation trend data quality
        if degradation_analysis.get('data_quality') == 'sufficient':
            confidence_factors.append(0.85)
        elif degradation_analysis.get('data_quality') == 'insufficient':
            confidence_factors.append(0.5)
        
        # Environmental data available
        if environmental_analysis.get('anomaly_count', 0) > 0:
            confidence_factors.append(0.8)
        
        # Repair history available
        if repair_analysis.get('data_available'):
            confidence_factors.append(0.75)
        
        # Operational stress data available
        if stress_analysis:
            confidence_factors.append(0.7)
        
        # Average confidence
        if confidence_factors:
            confidence = sum(confidence_factors) / len(confidence_factors)
        else:
            confidence = 0.5
        
        # Determine confidence level
        if confidence >= 0.9:
            confidence_level = ForecastConfidence.VERY_HIGH
        elif confidence >= 0.75:
            confidence_level = ForecastConfidence.HIGH
        elif confidence >= 0.6:
            confidence_level = ForecastConfidence.MEDIUM
        elif confidence >= 0.4:
            confidence_level = ForecastConfidence.LOW
        else:
            confidence_level = ForecastConfidence.VERY_LOW
        
        # Step 8: Estimate replacement cost
        asset_type_enum = AssetType(asset_type) if asset_type in [e.value for e in AssetType] else AssetType.ROAD
        base_cost = REPLACEMENT_COST_BASE.get(asset_type_enum, 500000)
        
        # Adjust cost for complexity and size
        # TODO: Could integrate with project budget data
        estimated_replacement_cost = base_cost * 1.5  # Conservative estimate
        
        # Step 9: Assemble complete forecast
        forecast = {
            'forecast_id': None,  # Will be set when saved to database
            'project_id': project_id,
            'asset_id': asset_id,
            'asset_type': asset_type,
            'forecast_generated_at': datetime.now().isoformat(),
            
            # Current state
            'current_condition': round(current_condition, 1),
            'current_condition_level': _determine_condition_level(current_condition).value,
            
            # Forecast outputs
            'remaining_life_years': remaining_life_years,
            'projected_failure_year': projected_failure_year,
            'estimated_replacement_cost': estimated_replacement_cost,
            
            # Confidence
            'confidence': round(confidence, 3),
            'confidence_level': confidence_level.value,
            
            # Degradation curve
            'degradation_curve': degradation_curve,
            
            # Analysis components (for transparency)
            'analysis_components': {
                'age_analysis': age_analysis,
                'degradation_analysis': degradation_analysis,
                'environmental_analysis': environmental_analysis,
                'repair_analysis': repair_analysis,
                'stress_analysis': stress_analysis,
            },
            
            # Factors used in calculation
            'forecast_parameters': {
                'base_degradation_rate_per_year': round(base_degradation_rate, 2),
                'environmental_stress_factor': environmental_factor,
                'operational_stress_factor': operational_factor,
                'maintenance_effectiveness': maintenance_effectiveness,
                'forecast_years': forecast_years,
            },
        }
        
        logger.info(f"Forecast generated: {remaining_life_years} years remaining, failure in {projected_failure_year}")
        
        return forecast
        
    except Exception as e:
        logger.error(f"Error generating infrastructure forecast: {e}")
        raise


def _determine_condition_level(condition: float) -> ConditionLevel:
    """Helper to determine condition level from score."""
    if condition >= 90:
        return ConditionLevel.EXCELLENT
    elif condition >= 70:
        return ConditionLevel.GOOD
    elif condition >= 50:
        return ConditionLevel.FAIR
    elif condition >= 30:
        return ConditionLevel.POOR
    else:
        return ConditionLevel.CRITICAL


# ============================================================================
# Database Operations
# ============================================================================

async def save_forecast_to_database(forecast: Dict[str, Any]) -> str:
    """
    Save infrastructure forecast to database.
    
    Args:
        forecast: Forecast dictionary from generate_infrastructure_forecast()
    
    Returns:
        forecast_id (UUID string)
    """
    try:
        forecast_id = await db_pool.fetchval("""
            INSERT INTO infrastructure_forecasts (
                asset_id,
                project_id,
                current_condition,
                remaining_life_years,
                projected_failure_year,
                confidence,
                estimated_replacement_cost,
                metadata,
                created_at
            ) VALUES (
                $1, $2, $3, $4, $5, $6, $7, $8, NOW()
            )
            RETURNING forecast_id
        """,
            forecast['asset_id'],
            forecast['project_id'],
            forecast['current_condition'],
            forecast['remaining_life_years'],
            forecast['projected_failure_year'],
            forecast['confidence'],
            forecast['estimated_replacement_cost'],
            json.dumps({
                'asset_type': forecast['asset_type'],
                'condition_level': forecast['current_condition_level'],
                'confidence_level': forecast['confidence_level'],
                'degradation_curve': forecast['degradation_curve'],
                'analysis_components': forecast['analysis_components'],
                'forecast_parameters': forecast['forecast_parameters'],
            })
        )
        
        logger.info(f"Forecast saved to database: {forecast_id}")
        return str(forecast_id)
        
    except Exception as e:
        logger.error(f"Error saving forecast to database: {e}")
        raise


async def get_project_forecast(project_id: str) -> Optional[Dict[str, Any]]:
    """
    Retrieve the most recent forecast for a project.
    
    Args:
        project_id: UUID of the project
    
    Returns:
        Forecast dictionary or None
    """
    try:
        forecast_row = await db_pool.fetchrow("""
            SELECT 
                forecast_id,
                asset_id,
                project_id,
                current_condition,
                remaining_life_years,
                projected_failure_year,
                confidence,
                estimated_replacement_cost,
                metadata,
                created_at
            FROM infrastructure_forecasts
            WHERE project_id = $1
            ORDER BY created_at DESC
            LIMIT 1
        """, project_id)
        
        if not forecast_row:
            return None
        
        metadata = forecast_row['metadata']
        
        return {
            'forecast_id': str(forecast_row['forecast_id']),
            'asset_id': str(forecast_row['asset_id']),
            'project_id': str(forecast_row['project_id']),
            'current_condition': forecast_row['current_condition'],
            'current_condition_level': metadata.get('condition_level'),
            'remaining_life_years': forecast_row['remaining_life_years'],
            'projected_failure_year': forecast_row['projected_failure_year'],
            'confidence': forecast_row['confidence'],
            'confidence_level': metadata.get('confidence_level'),
            'estimated_replacement_cost': forecast_row['estimated_replacement_cost'],
            'degradation_curve': metadata.get('degradation_curve', []),
            'forecast_generated_at': forecast_row['created_at'].isoformat(),
            'asset_type': metadata.get('asset_type'),
            'analysis_components': metadata.get('analysis_components', {}),
            'forecast_parameters': metadata.get('forecast_parameters', {}),
        }
        
    except Exception as e:
        logger.error(f"Error retrieving project forecast: {e}")
        return None


# ============================================================================
# Early Warning Integration
# ============================================================================

async def generate_strategic_warning_if_needed(forecast: Dict[str, Any]):
    """
    Generate early warning alert if projected failure is within 5 years.
    
    This integrates the forecasting engine with the early warning system
    to provide strategic alerts for long-term infrastructure risks.
    
    Args:
        forecast: Forecast dictionary from generate_infrastructure_forecast()
    """
    if not EARLY_WARNING_AVAILABLE:
        logger.warning("Early warning engine not available, skipping strategic alert")
        return
    
    remaining_life = forecast.get('remaining_life_years')
    
    # Generate strategic warning if failure within 5 years
    if remaining_life and remaining_life <= 5:
        logger.info(f"Projected failure in {remaining_life} years - generating strategic warning")
        
        # Determine severity based on remaining life
        if remaining_life <= 1:
            severity = 'CRITICAL'
        elif remaining_life <= 2:
            severity = 'HIGH'
        elif remaining_life <= 3:
            severity = 'MODERATE'
        else:
            severity = 'LOW'
        
        # Create warning for early warning system
        warning_data = {
            'project_id': forecast['project_id'],
            'asset_id': forecast.get('asset_id'),
            'warning_type': 'long_term_infrastructure_failure_risk',
            'severity': severity,
            'confidence_score': forecast['confidence'],
            'estimated_time_to_impact': f'{remaining_life} years',
            'estimated_budget_min': forecast['estimated_replacement_cost'] * 0.8,
            'estimated_budget_median': forecast['estimated_replacement_cost'],
            'estimated_budget_max': forecast['estimated_replacement_cost'] * 1.3,
            'recommended_action': json.dumps([
                {
                    'action': 'Strategic Planning',
                    'priority': 'high',
                    'description': f'Plan for asset replacement/major rehabilitation by {forecast["projected_failure_year"]}',
                },
                {
                    'action': 'Budget Allocation',
                    'priority': 'high',
                    'description': f'Allocate ${forecast["estimated_replacement_cost"]:,.0f} for replacement',
                },
                {
                    'action': 'Preventive Maintenance',
                    'priority': 'medium',
                    'description': 'Implement enhanced maintenance program to extend asset life',
                },
            ]),
            'geometry': None,  # Could be added if available
            'metadata': {
                'forecast_id': forecast.get('forecast_id'),
                'current_condition': forecast['current_condition'],
                'projected_failure_year': forecast['projected_failure_year'],
                'asset_type': forecast.get('asset_type'),
                'forecast_confidence': forecast['confidence_level'],
            }
        }
        
        try:
            alert_id = await save_warning_to_database(warning_data)
            logger.info(f"Strategic warning saved: {alert_id}")
        except Exception as e:
            logger.error(f"Failed to save strategic warning: {e}")


# ============================================================================
# Batch Forecasting
# ============================================================================

async def generate_forecasts_for_all_projects(
    min_risk_score: int = 40,
    forecast_years: int = 10
) -> List[Dict[str, Any]]:
    """
    Generate forecasts for all high-risk projects.
    
    Args:
        min_risk_score: Minimum risk score to include (default 40)
        forecast_years: Years to forecast (default 10)
    
    Returns:
        List of forecast dictionaries
    """
    try:
        # Get high-risk projects
        projects = await db_pool.fetch("""
            SELECT DISTINCT
                p.id AS project_id,
                p.name AS project_name,
                prs.highest_risk_score
            FROM projects p
            JOIN project_risk_summary prs ON p.id = prs.project_id
            WHERE prs.highest_risk_score >= $1
            ORDER BY prs.highest_risk_score DESC
        """, min_risk_score)
        
        logger.info(f"Generating forecasts for {len(projects)} high-risk projects")
        
        forecasts = []
        
        for project in projects:
            try:
                forecast = await generate_infrastructure_forecast(
                    project_id=str(project['project_id']),
                    asset_id=str(project['project_id']),
                    asset_type='road',  # Default, could be determined from project data
                    forecast_years=forecast_years
                )
                
                # Save to database
                forecast_id = await save_forecast_to_database(forecast)
                forecast['forecast_id'] = forecast_id
                
                # Generate strategic warning if needed
                await generate_strategic_warning_if_needed(forecast)
                
                forecasts.append(forecast)
                
            except Exception as e:
                logger.error(f"Failed to forecast project {project['project_id']}: {e}")
                continue
        
        logger.info(f"Successfully generated {len(forecasts)} forecasts")
        return forecasts
        
    except Exception as e:
        logger.error(f"Error in batch forecasting: {e}")
        return []
