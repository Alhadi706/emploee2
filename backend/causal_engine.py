"""
Causal Chain Engine - Fully Async Architecture
Migrated to use asyncpg connection pool with full async/await patterns

This version leverages asyncpg for high-performance asynchronous database operations,
ensuring optimal throughput and connection management in production environments.

Author: Digital Employees System
Date: March 4, 2026
Last Updated: Async migration complete
"""

import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
import json

# Import async connection pool
try:
    import db_pool
    POOL_AVAILABLE = True
except ImportError:
    POOL_AVAILABLE = False
    logging.warning("⚠️ Connection pool not available, using fallback")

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


async def generate_project_causal_chain(
    project_id: str,
    db_conn=None,  # Ignored - using pool
    trigger_source: str = 'MANUAL'
) -> Dict[str, Any]:
    """
    Generate a deterministic causal chain for a project based on its risk profile.
    
    Args:
        project_id: UUID of the project
        db_conn: Ignored (kept for backward compatibility)
        trigger_source: Source that triggered this analysis
        
    Returns:
        Dict containing the causal chain analysis results
    """
    logger.info(f"🔗 Generating causal chain for project: {project_id} (trigger: {trigger_source})")
    
    # Check if pool is initialized (not just imported)
    if not POOL_AVAILABLE or db_pool.get_pool() is None:
        raise RuntimeError("Connection pool not initialized. Call db_pool.create_pool() first.")
    
    # Step 1: Fetch project risk summary
    logger.info("📊 Fetching project risk summary...")
    risk_data = await db_pool.fetchrow("""
        SELECT 
            highest_risk_score,
            highest_risk_category,
            average_confidence
        FROM project_risk_summary
        WHERE project_id = $1
    """, project_id)
    
    if not risk_data:
        raise ValueError(f"No risk summary found for project {project_id}")
    
    highest_risk_score = risk_data['highest_risk_score']
    highest_risk_category = risk_data['highest_risk_category']
    average_confidence = risk_data['average_confidence']
    
    logger.info(f"  ✅ Risk Score: {highest_risk_score}, Category: {highest_risk_category}, Confidence: {average_confidence}")
    
    # Step 2: Build asset-based causal chain (5 steps)
    logger.info("🔗 Building asset-based causal chain...")
    
    root_cause = "asset_degradation"
    final_effect = "financial_infrastructure_impact"
    
    causal_chain = [
        {
            'step': 1,
            'event': 'asset_degradation',
            'description': 'Asset degradation accelerating',
            'confidence': round(average_confidence, 2)
        },
        {
            'step': 2,
            'event': 'failure_probability_increase',
            'description': 'Asset failure probability increased',
            'confidence': round(average_confidence * 0.95, 2)
        },
        {
            'step': 3,
            'event': 'service_disruption_risk',
            'description': 'Service reliability decreases',
            'confidence': round(average_confidence * 0.90, 2)
        },
        {
            'step': 4,
            'event': 'operational_impact',
            'description': 'Operational disruption risk increases',
            'confidence': round(average_confidence * 0.85, 2)
        },
        {
            'step': 5,
            'event': 'financial_infrastructure_impact',
            'description': 'Financial and infrastructure impact materializes',
            'confidence': round(average_confidence * 0.80, 2)
        }
    ]
    
    confidence_propagation = round(average_confidence * 0.80, 2)
    
    # Step 3: Fetch environmental anomalies (Phase 16)
    environmental_signals = []
    environmental_confidence = 0.0
    environmental_summary = {}
    
    if ENVIRONMENTAL_MODULE_AVAILABLE:
        logger.info("🛰️ Fetching environmental anomalies (Phase 16)...")
        try:
            anomalies = fetch_environmental_anomalies(
                project_id=project_id,
                lookback_days=90,
                min_severity='LOW',
                db_conn=None  # Will use pool internally
            )
            
            if anomalies and len(anomalies) > 0:
                logger.info(f"  ✅ Found {len(anomalies)} environmental anomalies")
                
                # Generate environmental causal nodes
                env_nodes = generate_environmental_causal_nodes(anomalies)
                environmental_signals = env_nodes
                
                # Calculate environmental confidence
                environmental_confidence = calculate_environmental_confidence(anomalies)
                
                # Build summary
                environmental_summary = build_environmental_causal_summary(
                    anomalies, env_nodes, environmental_confidence
                )
                
                logger.info(f"  ✅ Environmental confidence: {environmental_confidence:.3f}")
            else:
                logger.info("  ℹ️ No significant environmental anomalies detected")
        except Exception as e:
            logger.warning(f"  ⚠️ Environmental analysis failed: {e}")
    
    # Step 4: Combine asset and environmental confidence (Phase 16)
    if environmental_confidence > 0:
        combined_confidence = combine_asset_and_environmental_confidence(
            average_confidence,
            environmental_confidence,
            weights=[0.6, 0.4]
        )
        logger.info(f"  ✅ Combined confidence: {combined_confidence:.3f} (0.6*{average_confidence:.2f} + 0.4*{environmental_confidence:.3f})")
    else:
        combined_confidence = average_confidence
        logger.info(f"  ℹ️ Using asset-only confidence: {combined_confidence:.3f}")
    
    logger.info(f"  ✅ Chain depth: {len(causal_chain)}, Confidence propagation: {confidence_propagation}")
    
    # Step 5: Store results in database
    logger.info("💾 Storing causal analysis...")
    
    # Build confidence propagation array
    confidence_prop_array = []
    for i, step_data in enumerate(causal_chain, 1):
        propagated = average_confidence * (0.95 ** (i-1))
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
    
    result = await db_pool.fetchrow("""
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
            $1, $2, $3, $4, $5, $6, $7, $8, $9, NULL
        )
        RETURNING causal_analysis_id, created_at
    """,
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
    )
    
    analysis_id = result['causal_analysis_id']
    created_at = result['created_at']
    
    logger.info(f"✅ Causal analysis saved: {analysis_id}")
    
    # Step 6: Build response
    response = {
        'analysis_id': str(analysis_id),
        'project_id': project_id,
        'root_cause': root_cause,
        'final_effect': final_effect,
        'chain_depth': len(causal_chain),
        'chain_steps': causal_chain,
        'overall_confidence': confidence_propagation,
        'confidence_propagation': confidence_prop_array,
        'time_lags': time_lags_array,
        'trigger_source': trigger_source,
        'analyzed_at': created_at.isoformat() if created_at else datetime.utcnow().isoformat(),
        
        # Phase 16 additions
        'environmental_signals': environmental_signals,
        'environmental_confidence': environmental_confidence,
        'combined_causal_confidence': combined_confidence,
        'environmental_summary': environmental_summary
    }
    
    logger.info(f"✅ Causal chain generation complete for project {project_id}")
    
    return response


async def fetch_latest_causal_analysis(project_id: str) -> Optional[Dict[str, Any]]:
    """
    Fetch the most recent causal analysis for a project.
    
    Args:
        project_id: UUID of the project
        
    Returns:
        Dict with analysis data or None if not found
    """
    if not POOL_AVAILABLE:
        return None
    
    result = await db_pool.fetchrow("""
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
        WHERE project_id = $1
        ORDER BY created_at DESC
        LIMIT 1
    """, project_id)
    
    if not result:
        return None
    
    # Parse JSONB fields
    causal_chain = result['causal_chain']
    confidence_metrics = result['confidence_metrics']
    environmental_signals = result['environmental_signals']
    
    return {
        'analysis_id': str(result['causal_analysis_id']),
        'project_id': result['project_id'],
        'root_cause': result['root_cause'],
        'final_effect': result['final_effect'],
        'chain_depth': result['chain_depth'],
        'chain_steps': causal_chain,
        'overall_confidence': confidence_metrics.get('overall_confidence'),
        'confidence_propagation': confidence_metrics.get('confidence_propagation', []),
        'time_lags': confidence_metrics.get('time_lags', []),
        'environmental_signals': environmental_signals or [],
        'environmental_confidence': result['environmental_confidence'],
        'combined_causal_confidence': result['combined_causal_confidence'],
        'analyzed_at': result['created_at'].isoformat() if result['created_at'] else None
    }


# Backward compatibility
def get_db_connection():
    """Legacy function - now uses connection pool"""
    logger.warning("⚠️ get_db_connection() is deprecated, using connection pool")
    return None
