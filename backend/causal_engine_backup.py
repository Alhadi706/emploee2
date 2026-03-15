"""
Causal Chain Engine - Generates deterministic causal chains explaining project risk origins and impacts

PHASE 16 ENHANCED - Environmental Signal Integration

This module implements a deterministic causal chain generator that:
1. Reads project-level risk data from project_risk_summary
2. Fetches environmental anomalies from spatial_anomalies (Phase 15)
3. Generates a 5-step asset-based causal chain
4. Incorporates environmental signals into the causal reasoning
5. Calculates combined confidence (0.6 * asset + 0.4 * environmental)
6. Stores enhanced results in project_causal_analysis table

The causal chain follows this structure:
Step 1: asset_degradation → Asset degradation accelerating
Step 2: failure_probability_increase → Asset failure probability increased
Step 3: service_disruption_risk → Service reliability decreases
Step 4: operational_impact → Operational disruption risk
Step 5: financial_impact → Financial/infrastructure impact

Environmental signals add parallel triggers:
- soil_moisture_spike → ground_instability → infrastructure_settlement_risk
- rainfall_excess → flood_pressure → drainage_overload
- ndvi_drop → erosion_risk → slope_instability
"""

import logging
import psycopg2
from typing import Dict, Any, Optional, List
from datetime import datetime
import json

# Import Phase 16 environmental causal extension
try:
    from backend.environmental_causal_extension import (
        fetch_environmental_anomalies,
        generate_environmental_causal_nodes,
        calculate_environmental_confidence,
        combine_asset_and_environmental_confidence,
        build_environmental_causal_summary
    )
    ENVIRONMENTAL_MODULE_AVAILABLE = True
except ImportError:
    logger = logging.getLogger(__name__)
    logger.warning("⚠️ Environmental causal extension not available, running in asset-only mode")
    ENVIRONMENTAL_MODULE_AVAILABLE = False

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Database connection parameters for Main DB
MAIN_DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'dbname': 'digital_employees',
    'user': 'digital',
    'password': 'DigitalPass2026!'
}


def get_db_connection():
    """Get connection to Main DB"""
    return psycopg2.connect(**MAIN_DB_CONFIG)


def generate_project_causal_chain(
    project_id: str,
    db_conn: Optional[psycopg2.extensions.connection] = None,
    trigger_source: str = 'MANUAL'
) -> Dict[str, Any]:
    """
    Generate a deterministic causal chain for a project based on its risk profile.
    
    Args:
        project_id: UUID of the project
        db_conn: Optional database connection (creates new if None)
        trigger_source: Source that triggered this analysis ('MANUAL', 'risk_update', 'simulation')
        
    Returns:
        Dict containing the causal chain analysis results
        
    Raises:
        ValueError: If project_id not found or risk summary doesn't exist
        psycopg2.Error: Database connection/query errors
    """
    logger.info(f"🔗 Generating causal chain for project: {project_id} (trigger: {trigger_source})")
    
    # Use provided connection or create new one
    conn = db_conn or get_db_connection()
    own_connection = db_conn is None
    
    try:
        cur = conn.cursor()
        
        # Step 1: Fetch project risk summary
        logger.info("📊 Fetching project risk summary...")
        cur.execute("""
            SELECT 
                highest_risk_score,
                highest_risk_category,
                average_confidence
            FROM project_risk_summary
            WHERE project_id = %s
        """, (project_id,))
        
        risk_data = cur.fetchone()
        if not risk_data:
            raise ValueError(f"No risk summary found for project {project_id}")
        
        highest_risk_score, highest_risk_category, average_confidence = risk_data
        
        # Default high criticality count (can be enhanced later)
        total_high_criticality_assets = 0
        
        logger.info(f"  ✅ Risk Score: {highest_risk_score}, Category: {highest_risk_category}, Confidence: {average_confidence}")
        
        # Convert Decimal values to float for calculations
        highest_risk_score = float(highest_risk_score)
        average_confidence = float(average_confidence)
        
        # Step 2: Build deterministic 5-step causal chain
        logger.info("🔗 Building asset-based causal chain...")
        causal_chain = build_causal_chain_steps(
            risk_score=highest_risk_score,
            risk_category=highest_risk_category,
            high_criticality_count=total_high_criticality_assets
        )
        
        # PHASE 16: Fetch and integrate environmental signals
        environmental_signals = []
        environmental_confidence = 0.0
        environmental_summary = {}
        
        if ENVIRONMENTAL_MODULE_AVAILABLE:
            try:
                logger.info("🛰️ Fetching environmental anomalies (Phase 16)...")
                anomalies = fetch_environmental_anomalies(
                    project_id=project_id,
                    lookback_days=90,
                    min_severity='LOW',
                    db_conn=conn
                )
                
                if anomalies:
                    logger.info(f"  ✅ Found {len(anomalies)} environmental anomalies")
                    
                    # Generate environmental causal nodes
                    env_nodes = generate_environmental_causal_nodes(anomalies)
                    
                    # Calculate environmental confidence
                    environmental_confidence = calculate_environmental_confidence(anomalies)
                    
                    # Build environmental summary
                    environmental_summary = build_environmental_causal_summary(
                        anomalies, env_nodes, environmental_confidence
                    )
                    
                    # Store environmental signals for database
                    environmental_signals = [
                        {
                            'anomaly_id': anomaly['anomaly_id'],
                            'anomaly_type': anomaly['anomaly_type'],
                            'severity': anomaly['severity'],
                            'confidence': anomaly['confidence'],
                            'causal_impact': env_nodes[idx]['causal_impact'] if idx < len(env_nodes) else 'unknown',
                            'infrastructure_risks': env_nodes[idx]['infrastructure_risks'] if idx < len(env_nodes) else [],
                            'description': anomaly['description']
                        }
                        for idx, anomaly in enumerate(anomalies)
                    ]
                    
                    logger.info(f"  ✅ Environmental confidence: {environmental_confidence:.3f}")
                else:
                    logger.info("  ℹ️ No significant environmental anomalies detected")
                    
            except Exception as env_error:
                logger.warning(f"⚠️ Environmental signal integration failed: {env_error}")
                # Continue with asset-only analysis
        else:
            logger.info("  ℹ️ Environmental module not available, using asset-only analysis")
        
        # Calculate combined confidence (Phase 16)
        if environmental_confidence > 0:
            combined_confidence = combine_asset_and_environmental_confidence(
                asset_confidence=average_confidence,
                environmental_confidence=environmental_confidence,
                asset_weight=0.6,
                environmental_weight=0.4
            )
            logger.info(f"  ✅ Combined confidence: {combined_confidence:.3f} (asset: {average_confidence:.3f}, env: {environmental_confidence:.3f})")
        else:
            combined_confidence = average_confidence
            logger.info(f"  ℹ️ Using asset-only confidence: {combined_confidence:.3f}")
        
        # Step 3: Calculate time lags between steps
        time_lags = {
            "step_1_to_2": "3 months",
            "step_2_to_3": "6 months",
            "step_3_to_4": "12 months",
            "step_4_to_5": "6 months"
        }
        total_time_lag_months = 3 + 6 + 12 + 6  # 27 months
        
        # Step 4: Calculate confidence propagation (degrades through chain)
        confidence_propagation = round(average_confidence * 0.9, 2)
        
        logger.info(f"  ✅ Chain depth: {len(causal_chain)}, Confidence propagation: {confidence_propagation}")
        
        # Step 5: Store in database
        logger.info("💾 Storing causal analysis...")
        
        # Extract root cause and final effect from chain
        root_cause = causal_chain[0]['title'] if len(causal_chain) > 0 else "Unknown"
        final_effect = causal_chain[-1]['title'] if len(causal_chain) > 0 else "Unknown"
        
        # Build confidence propagation array
        confidence_prop_array = []
        for i, step_data in enumerate(causal_chain, 1):
            propagated = average_confidence * (0.95 ** (i-1))  # Decay confidence through chain
            confidence_prop_array.append({
                'step': i,
                'initial_confidence': round(average_confidence, 2),
                'propagated_confidence': round(propagated, 2)
            })
        
        # Build time lags array
        time_lags_array = [
            {'from_step': 1, 'to_step': 2, 'estimated_lag_months': 3, 'lag_confidence': 0.75},
            {'from_step': 2, 'to_step': 3, 'estimated_lag_months': 6, 'lag_confidence': 0.75},
            {'from_step': 3, 'to_step': 4, 'estimated_lag_months': 12, 'lag_confidence': 0.75},
            {'from_step': 4, 'to_step': 5, 'estimated_lag_months': 6, 'lag_confidence': 0.75}
        ]
        
        cur.execute("""
            INSERT INTO project_causal_analysis (
                project_id,
                root_cause,
                final_effect,
                chain_depth,
                causal_chain,
                confidence_metrics,
                environmental_signals,
                environmental_confidence,
                combined_causal_confidence,
                created_by
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, NULL
            )
            RETURNING causal_analysis_id, created_at
        """, (
            project_id,
            root_cause,
            final_effect,
            len(causal_chain),
            json.dumps(causal_chain),
            json.dumps({
                'overall_confidence': confidence_propagation,
                'confidence_propagation': confidence_prop_array,
                'time_lags': time_lags_array
            }),
            json.dumps(environmental_signals) if environmental_signals else '[]',
            environmental_confidence if environmental_confidence > 0 else None,
            combined_confidence
        ))
        
        analysis_id, created_at = cur.fetchone()
        
        if own_connection:
            conn.commit()
        
        logger.info(f"✅ Causal analysis saved: {analysis_id}")
        
        # Step 6: Build response
        result = {
            'analysis_id': str(analysis_id),
            'project_id': project_id,
            'chain_steps': causal_chain,
            'time_lags': time_lags_array,
            'confidence_propagation': confidence_prop_array,
            'chain_depth': len(causal_chain),
            'root_cause': root_cause,
            'final_effect': final_effect,
            'overall_confidence': float(confidence_propagation),
            # Phase 16: Environmental fields
            'environmental_signals': environmental_signals,
            'environmental_confidence': float(environmental_confidence) if environmental_confidence > 0 else None,
            'combined_causal_confidence': float(combined_confidence),
            'has_environmental_signals': len(environmental_signals) > 0,
            'environmental_summary': environmental_summary if environmental_summary else None,
            # Metadata
            'analyzed_at': created_at.isoformat() if created_at else None
        }
        
        logger.info(f"✅ Causal chain generation complete for project {project_id}")
        if len(environmental_signals) > 0:
            logger.info(f"   🛰️ Environmental signals: {len(environmental_signals)} anomalies integrated")
            logger.info(f"   🎯 Combined confidence: {combined_confidence:.3f}")
        
        return result
        
    except Exception as e:
        logger.error(f"❌ Causal chain generation failed: {e}")
        if own_connection:
            conn.rollback()
        raise
        
    finally:
        if own_connection:
            cur.close()
            conn.close()


def build_causal_chain_steps(
    risk_score: float,
    risk_category: str,
    high_criticality_count: int
) -> List[Dict[str, Any]]:
    """
    Build a deterministic 5-step causal chain based on project risk profile.
    
    The chain explains how asset degradation cascades into financial impact:
    1. Asset Degradation → 2. Failure Probability → 3. Service Disruption → 
    4. Operational Impact → 5. Financial Impact
    
    Args:
        risk_score: Project's highest risk score
        risk_category: Project's risk category (LOW, MODERATE, HIGH, CRITICAL)
        high_criticality_count: Number of high-criticality assets
        
    Returns:
        List of 5 causal chain steps as dictionaries
    """
    
    # Determine severity descriptors based on risk category
    severity_map = {
        'LOW': {
            'degradation': 'minor wear accumulation',
            'failure': 'slightly elevated',
            'service': 'minimal service quality impact',
            'operational': 'limited operational delays',
            'financial': 'minor maintenance cost increases'
        },
        'MODERATE': {
            'degradation': 'accelerating wear patterns',
            'failure': 'moderately increased',
            'service': 'noticeable service reliability decline',
            'operational': 'moderate operational disruptions',
            'financial': 'significant maintenance and downtime costs'
        },
        'HIGH': {
            'degradation': 'rapid deterioration',
            'failure': 'substantially elevated',
            'service': 'serious service disruption risk',
            'operational': 'major operational interruptions',
            'financial': 'major financial losses and emergency costs'
        },
        'CRITICAL': {
            'degradation': 'critical condition decline',
            'failure': 'imminent failure risk',
            'service': 'severe service outages likely',
            'operational': 'critical operational failures',
            'financial': 'severe financial impact and safety risks'
        }
    }
    
    severity = severity_map.get(risk_category, severity_map['MODERATE'])
    
    # Build the 5-step causal chain
    chain = [
        {
            'step': 1,
            'event': 'asset_degradation',
            'title': 'Asset Degradation Accelerating',
            'description': f"Infrastructure assets showing {severity['degradation']} with {high_criticality_count} high-criticality assets affected. Current risk score: {risk_score:.2f}",
            'impact_level': risk_category,
            'confidence': 0.95  # High confidence in asset data
        },
        {
            'step': 2,
            'event': 'failure_probability_increase',
            'title': 'Failure Probability Increased',
            'description': f"Probability of asset failure {severity['failure']} due to ongoing degradation, particularly for critical infrastructure components",
            'impact_level': risk_category,
            'confidence': 0.90  # High confidence based on PoF calculations
        },
        {
            'step': 3,
            'event': 'service_disruption_risk',
            'title': 'Service Reliability Decreases',
            'description': f"Increased failure probability leads to {severity['service']}, affecting operational continuity and service delivery",
            'impact_level': risk_category,
            'confidence': 0.85  # Moderate-high confidence
        },
        {
            'step': 4,
            'event': 'operational_impact',
            'title': 'Operational Disruption Risk',
            'description': f"Service disruptions cascade into {severity['operational']}, affecting project timelines and resource allocation",
            'impact_level': risk_category,
            'confidence': 0.75  # Moderate confidence (more variables at play)
        },
        {
            'step': 5,
            'event': 'financial_impact',
            'title': 'Financial and Infrastructure Impact',
            'description': f"Operational disruptions result in {severity['financial']}, with long-term infrastructure sustainability concerns",
            'impact_level': risk_category,
            'confidence': 0.70  # Moderate confidence (financial estimates more uncertain)
        }
    ]
    
    return chain


def fetch_latest_causal_analysis(project_id: str) -> Optional[Dict[str, Any]]:
    """
    Fetch the most recent causal analysis for a project.
    
    Args:
        project_id: UUID of the project
        
    Returns:
        Dict containing the causal analysis, or None if not found
    """
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        cur.execute("""
            SELECT 
                causal_analysis_id,
                project_id,
                root_cause,
                final_effect,
                chain_depth,
                causal_chain,
                confidence_metrics,
                environmental_signals,
                environmental_confidence,
                combined_causal_confidence,
                created_at
            FROM project_causal_analysis
            WHERE project_id = %s
            ORDER BY created_at DESC
            LIMIT 1
        """, (project_id,))
        
        row = cur.fetchone()
        if not row:
            return None
        
        # Parse confidence metrics
        confidence_metrics = row[6] if isinstance(row[6], dict) else json.loads(row[6]) if row[6] else {}
        
        result = {
            'analysis_id': str(row[0]),
            'project_id': str(row[1]),
            'root_cause': row[2],
            'final_effect': row[3],
            'chain_depth': row[4],
            'chain_steps': row[5] if isinstance(row[5], list) else json.loads(row[5]) if row[5] else [],
            'overall_confidence': confidence_metrics.get('overall_confidence', 0.0),
            'confidence_propagation': confidence_metrics.get('confidence_propagation', []),
            'time_lags': confidence_metrics.get('time_lags', []),
            'environmental_signals': row[7] if isinstance(row[7], list) else json.loads(row[7]) if row[7] else [],
            'environmental_confidence': float(row[8]) if row[8] else None,
            'combined_causal_confidence': float(row[9]) if row[9] else None,
            'analyzed_at': row[10].isoformat() if row[10] else None
        }
        
        cur.close()
        conn.close()
        
        return result
        
    except Exception as e:
        logger.error(f"Failed to fetch causal analysis: {e}")
        return None


# CLI for testing
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python causal_engine.py <project_id> [trigger_source]")
        sys.exit(1)
    
    project_id = sys.argv[1]
    trigger_source = sys.argv[2] if len(sys.argv) > 2 else 'MANUAL'
    
    try:
        result = generate_project_causal_chain(project_id, trigger_source=trigger_source)
        print("\n✅ CAUSAL CHAIN GENERATED:")
        print(json.dumps(result, indent=2, default=str))
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        sys.exit(1)
