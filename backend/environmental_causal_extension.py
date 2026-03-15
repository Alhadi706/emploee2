#!/usr/bin/env python3
"""
Environmental Causal Intelligence Extension
Phase 16 - Environmental Causal Injection (Connection Pool Version)

Refactored to use db_pool for multiprocess stability.

Key Functions:
- fetch_environmental_anomalies(): Retrieve anomalies from spatial_anomalies table
- map_environmental_to_infrastructure_risk(): Map anomaly types to infrastructure risks
- generate_environmental_causal_nodes(): Create environmental causal chain nodes
- calculate_environmental_confidence(): Compute weighted environmental confidence
"""

import json
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta

# Import connection pool
try:
    import db_pool
    POOL_AVAILABLE = True
except ImportError:
    POOL_AVAILABLE = False
    logging.warning("⚠️ Connection pool not available")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Environmental Signal to Infrastructure Risk Mapping
ENVIRONMENTAL_RISK_MAPPING = {
    'soil_moisture_spike': {
        'causal_impact': 'ground_instability',
        'infrastructure_risks': [
            'pipeline_settlement',
            'foundation_compromise',
            'excavation_hazard'
        ],
        'severity_multiplier': {
            'LOW': 1.1,
            'MODERATE': 1.25,
            'HIGH': 1.45,
            'CRITICAL': 1.75
        },
        'description': 'Elevated soil saturation destabilizes ground conditions, increasing settlement and foundation stress',
        'time_to_impact_months': 2
    },
    'soil_moisture_drop': {
        'causal_impact': 'soil_contraction',
        'infrastructure_risks': [
            'foundation_cracking',
            'subsidence_risk',
            'utility_line_stress'
        ],
        'severity_multiplier': {
            'LOW': 1.05,
            'MODERATE': 1.15,
            'HIGH': 1.3,
            'CRITICAL': 1.5
        },
        'description': 'Soil desiccation causes ground contraction and differential settlement',
        'time_to_impact_months': 4
    },
    'rainfall_excess': {
        'causal_impact': 'flood_pressure',
        'infrastructure_risks': [
            'drainage_overload',
            'flood_damage',
            'erosion_acceleration'
        ],
        'severity_multiplier': {
            'LOW': 1.1,
            'MODERATE': 1.2,
            'HIGH': 1.4,
            'CRITICAL': 1.65
        },
        'description': 'Extreme precipitation overwhelms drainage systems and increases flood risk',
        'time_to_impact_months': 1
    },
    'rainfall_deficit': {
        'causal_impact': 'drought_stress',
        'infrastructure_risks': [
            'soil_shrinkage',
            'vegetation_loss',
            'foundation_settlement'
        ],
        'severity_multiplier': {
            'LOW': 1.05,
            'MODERATE': 1.15,
            'HIGH': 1.25,
            'CRITICAL': 1.4
        },
        'description': 'Prolonged rainfall deficit causes soil moisture depletion and ground shrinkage',
        'time_to_impact_months': 6
    },
    'ndvi_drop': {
        'causal_impact': 'erosion_risk',
        'infrastructure_risks': [
            'slope_instability',
            'soil_erosion',
            'vegetation_loss_impact'
        ],
        'severity_multiplier': {
            'LOW': 1.05,
            'MODERATE': 1.15,
            'HIGH': 1.3,
            'CRITICAL': 1.5
        },
        'description': 'Vegetation health decline removes soil stabilization, increasing erosion potential',
        'time_to_impact_months': 3
    },
    'ndvi_spike': {
        'causal_impact': 'vegetation_overgrowth',
        'infrastructure_risks': [
            'root_intrusion',
            'visibility_obstruction',
            'maintenance_access_issues'
        ],
        'severity_multiplier': {
            'LOW': 1.02,
            'MODERATE': 1.05,
            'HIGH': 1.1,
            'CRITICAL': 1.15
        },
        'description': 'Rapid vegetation growth may obstruct infrastructure or cause root intrusion',
        'time_to_impact_months': 6
    },
    'temperature_extreme': {
        'causal_impact': 'thermal_stress',
        'infrastructure_risks': [
            'material_expansion',
            'thermal_cracking',
            'pavement_degradation'
        ],
        'severity_multiplier': {
            'LOW': 1.05,
            'MODERATE': 1.1,
            'HIGH': 1.2,
            'CRITICAL': 1.35
        },
        'description': 'Extreme temperatures cause material thermal expansion/contraction cycles',
        'time_to_impact_months': 1
    }
}


def fetch_environmental_anomalies(
    project_id: str,
    lookback_days: int = 90,
    min_severity: str = 'LOW',
    db_conn=None  # Ignored - using connection pool
) -> List[Dict[str, Any]]:
    """
    Fetch environmental anomalies for a project from the spatial_anomalies table.
    
    Uses connection pool for stability in multiprocess environments.
    
    Args:
        project_id: UUID of the project
        lookback_days: Number of days to look back (default: 90)
        min_severity: Minimum severity to include (LOW, MODERATE, HIGH, CRITICAL)
        db_conn: Ignored (maintained for API compatibility)
        
    Returns:
        List of anomaly dictionaries with relevant fields
    """
    logger.info(f"🔍 Fetching environmental anomalies for project {project_id}...")
    
    if not POOL_AVAILABLE:
        logger.error("❌ Connection pool not available")
        return []
    
    try:
        # Severity hierarchy
        severity_order = ['LOW', 'MODERATE', 'HIGH', 'CRITICAL']
        min_severity_index = severity_order.index(min_severity) if min_severity in severity_order else 0
        severity_filter = severity_order[min_severity_index:]
        
        # Fetch anomalies using connection pool
        anomalies = db_pool.fetch_sync("""
            SELECT 
                anomaly_id,
                project_id,
                anomaly_type,
                anomaly_category,
                severity,
                confidence,
                detected_value,
                baseline_value,
                deviation_percentage,
                z_score,
                detection_period_start,
                detection_period_end,
                status,
                description,
                impact_assessment,
                recommended_actions,
                data_source,
                detected_at
            FROM spatial_anomalies
            WHERE project_id = %s
              AND status IN ('active', 'acknowledged')
              AND severity = ANY(%s)
              AND detected_at >= NOW() - INTERVAL '%s days'
            ORDER BY severity DESC, confidence DESC, detected_at DESC
        """, project_id, severity_filter, lookback_days)
        
        # Convert to list of dicts with proper type conversions
        result = []
        for row in anomalies:
            result.append({
                'anomaly_id': str(row['anomaly_id']),
                'anomaly_type': row['anomaly_type'],
                'anomaly_category': row['anomaly_category'],
                'severity': row['severity'],
                'confidence': float(row['confidence']) if row['confidence'] else 0.0,
                'detected_value': float(row['detected_value']) if row['detected_value'] else None,
                'baseline_value': float(row['baseline_value']) if row['baseline_value'] else None,
                'deviation_percentage': float(row['deviation_percentage']) if row['deviation_percentage'] else None,
                'z_score': float(row['z_score']) if row['z_score'] else None,
                'status': row['status'],
                'description': row['description'],
                'impact_assessment': row['impact_assessment'],
                'recommended_actions': row['recommended_actions'],
                'data_source': row['data_source'],
                'detected_at': row['detected_at'].isoformat() if row['detected_at'] else None
            })
        
        logger.info(f"  ✅ Found {len(result)} environmental anomalies")
        return result
        
    except Exception as e:
        logger.error(f"❌ Failed to fetch environmental anomalies: {e}")
        raise


def map_environmental_to_infrastructure_risk(
    anomaly_type: str,
    severity: str
) -> Dict[str, Any]:
    """
    Map an environmental anomaly to its infrastructure risk implications.
    
    Args:
        anomaly_type: Type of anomaly (e.g., 'soil_moisture_spike')
        severity: Severity level (LOW, MODERATE, HIGH, CRITICAL)
        
    Returns:
        Dictionary with causal_impact, infrastructure_risks, severity_multiplier, etc.
    """
    # Get mapping or return default
    mapping = ENVIRONMENTAL_RISK_MAPPING.get(
        anomaly_type,
        {
            'causal_impact': 'environmental_pressure',
            'infrastructure_risks': ['general_infrastructure_stress'],
            'severity_multiplier': {'LOW': 1.05, 'MODERATE': 1.1, 'HIGH': 1.2, 'CRITICAL': 1.35},
            'description': f'Environmental anomaly {anomaly_type} may impact infrastructure',
            'time_to_impact_months': 3
        }
    )
    
    # Get severity-specific multiplier
    multiplier = mapping['severity_multiplier'].get(severity, 1.0)
    
    return {
        'causal_impact': mapping['causal_impact'],
        'infrastructure_risks': mapping['infrastructure_risks'],
        'severity_multiplier': multiplier,
        'description': mapping['description'],
        'time_to_impact_months': mapping['time_to_impact_months']
    }


def generate_environmental_causal_nodes(
    anomalies: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """
    Generate causal chain nodes from environmental anomalies.
    
    Args:
        anomalies: List of anomaly dictionaries
        
    Returns:
        List of causal node dictionaries
    """
    if not anomalies:
        return []
    
    logger.info(f"🔗 Generating environmental causal nodes from {len(anomalies)} anomalies...")
    
    nodes = []
    
    # Group anomalies by severity (process CRITICAL/HIGH first)
    severity_order = {'CRITICAL': 0, 'HIGH': 1, 'MODERATE': 2, 'LOW': 3}
    sorted_anomalies = sorted(
        anomalies,
        key=lambda x: (severity_order.get(x['severity'], 4), -x['confidence'])
    )
    
    for idx, anomaly in enumerate(sorted_anomalies, 1):
        anomaly_type = anomaly['anomaly_type']
        severity = anomaly['severity']
        confidence = anomaly['confidence']
        
        # Map to infrastructure risk
        risk_mapping = map_environmental_to_infrastructure_risk(anomaly_type, severity)
        
        # Create environmental trigger node
        node = {
            'step': idx,
            'node_type': 'environmental_trigger',
            'event': anomaly_type,
            'title': f"Environmental Trigger: {anomaly_type.replace('_', ' ').title()}",
            'description': (
                f"{anomaly['description']} "
                f"Detected deviation: {anomaly['deviation_percentage']:.1f}% from baseline. "
                f"Z-score: {anomaly['z_score']:.2f}."
            ),
            'severity': severity,
            'confidence': confidence,
            'causal_impact': risk_mapping['causal_impact'],
            'infrastructure_risks': risk_mapping['infrastructure_risks'],
            'severity_multiplier': risk_mapping['severity_multiplier'],
            'time_to_impact_months': risk_mapping['time_to_impact_months'],
            'anomaly_id': anomaly['anomaly_id'],
            'data_source': anomaly['data_source']
        }
        
        nodes.append(node)
    
    logger.info(f"  ✅ Generated {len(nodes)} environmental causal nodes")
    return nodes


def calculate_environmental_confidence(
    anomalies: List[Dict[str, Any]]
) -> float:
    """
    Calculate overall environmental confidence from multiple anomalies.
    
    Uses weighted average based on severity and individual confidence scores.
    
    Args:
        anomalies: List of anomaly dictionaries
        
    Returns:
        Overall environmental confidence (0.0-1.0)
    """
    if not anomalies:
        return 0.0
    
    # Severity weights
    severity_weights = {
        'CRITICAL': 1.5,
        'HIGH': 1.2,
        'MODERATE': 1.0,
        'LOW': 0.8
    }
    
    weighted_sum = 0.0
    total_weight = 0.0
    
    for anomaly in anomalies:
        severity = anomaly.get('severity', 'LOW')
        confidence = anomaly.get('confidence', 0.0)
        weight = severity_weights.get(severity, 1.0)
        
        weighted_sum += confidence * weight
        total_weight += weight
    
    if total_weight == 0:
        return 0.0
    
    env_confidence = weighted_sum / total_weight
    
    # Cap at 0.95 to maintain some uncertainty
    env_confidence = min(env_confidence, 0.95)
    
    return round(env_confidence, 3)


def combine_asset_and_environmental_confidence(
    asset_confidence: float,
    environmental_confidence: float,
    asset_weight: float = 0.6,
    environmental_weight: float = 0.4
) -> float:
    """
    Combine asset-based and environmental confidence scores.
    
    Default formula: 0.6 * asset_confidence + 0.4 * environmental_confidence
    
    Args:
        asset_confidence: Confidence from asset degradation analysis (0.0-1.0)
        environmental_confidence: Confidence from environmental signals (0.0-1.0)
        asset_weight: Weight for asset confidence (default: 0.6)
        environmental_weight: Weight for environmental confidence (default: 0.4)
        
    Returns:
        Combined confidence score (0.0-1.0)
    """
    combined = (asset_weight * asset_confidence) + (environmental_weight * environmental_confidence)
    return round(combined, 3)


def build_environmental_causal_summary(
    anomalies: List[Dict[str, Any]],
    nodes: List[Dict[str, Any]],
    environmental_confidence: float
) -> Dict[str, Any]:
    """
    Build a summary of environmental causal analysis.
    
    Args:
        anomalies: List of detected anomalies
        nodes: List of generated causal nodes
        environmental_confidence: Overall environmental confidence
        
    Returns:
        Dictionary summarizing environmental causal intelligence
    """
    if not anomalies:
        return {
            'has_environmental_signals': False,
            'environmental_confidence': 0.0,
            'anomaly_count': 0,
            'severity_distribution': {},
            'primary_risks': [],
            'summary': 'No significant environmental anomalies detected'
        }
    
    # Count severity distribution
    severity_counts = {}
    for anomaly in anomalies:
        severity = anomaly['severity']
        severity_counts[severity] = severity_counts.get(severity, 0) + 1
    
    # Extract primary risks
    primary_risks = []
    risk_set = set()
    for node in nodes:
        for risk in node.get('infrastructure_risks', []):
            if risk not in risk_set:
                primary_risks.append(risk)
                risk_set.add(risk)
    
    # Generate summary text
    critical_count = severity_counts.get('CRITICAL', 0)
    high_count = severity_counts.get('HIGH', 0)
    
    if critical_count > 0:
        summary = f"{critical_count} CRITICAL environmental anomalies detected, posing imminent infrastructure risks"
    elif high_count > 0:
        summary = f"{high_count} HIGH-severity environmental anomalies detected, requiring proactive mitigation"
    else:
        summary = f"{len(anomalies)} environmental anomalies detected, monitor and assess impact"
    
    return {
        'has_environmental_signals': True,
        'environmental_confidence': environmental_confidence,
        'anomaly_count': len(anomalies),
        'severity_distribution': severity_counts,
        'primary_risks': primary_risks[:5],  # Top 5 risks
        'summary': summary
    }


# Testing
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python environmental_causal_extension.py <project_id>")
        sys.exit(1)
    
    project_id = sys.argv[1]
    
    try:
        # Fetch anomalies
        anomalies = fetch_environmental_anomalies(project_id, lookback_days=90, min_severity='LOW')
        print(f"\n✅ Fetched {len(anomalies)} anomalies")
        
        # Generate causal nodes
        nodes = generate_environmental_causal_nodes(anomalies)
        print(f"✅ Generated {len(nodes)} causal nodes")
        
        # Calculate confidence
        env_confidence = calculate_environmental_confidence(anomalies)
        print(f"✅ Environmental confidence: {env_confidence:.3f}")
        
        # Build summary
        summary = build_environmental_causal_summary(anomalies, nodes, env_confidence)
        print(f"\n📊 Environmental Causal Summary:")
        print(json.dumps(summary, indent=2))
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        sys.exit(1)
