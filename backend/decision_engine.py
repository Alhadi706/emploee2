"""
Decision Intelligence Engine - Fully Async Architecture
Generates structured decision options from risk and simulation analysis

This module produces deterministic, explainable decision options based on:
- Project risk state
- Simulation outcomes
- Narrative context

The engine generates 3 structured options:
1. Immediate Action - Act now to reduce risk
2. Monitoring - Continue observation with minimal intervention
3. Delayed Action - Schedule intervention for next maintenance window

These are OPTIONS, not RECOMMENDATIONS. The engine presents factual alternatives
without prescribing which to choose.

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
    logging.warning("⚠️ Connection pool not available")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def generate_decision_options(
    project_id: str,
    db_conn=None  # Ignored - kept for backward compatibility
) -> Dict[str, Any]:
    """
    Generate structured decision options for a project based on analysis (async).
    
    Always generates 3 options:
    1. Immediate Action - High cost, high risk reduction
    2. Monitoring - Low cost, zero risk reduction
    3. Delayed Action - Medium cost, partial risk reduction
    
    Args:
        project_id: UUID of the project
        db_conn: Ignored (kept for backward compatibility)
        
    Returns:
        Dict containing 3 decision options
        
    Raises:
        ValueError: If project_id not found or required data doesn't exist
    """
    logger.info(f"🎯 Generating decision options for project: {project_id}")
    
    if not POOL_AVAILABLE:
        raise RuntimeError("Connection pool not available - async operations require db_pool")
    
    try:
        # Step 1: Fetch risk summary
        logger.info("📊 Fetching risk summary...")
        risk_data = await db_pool.fetchrow("""
            SELECT 
                highest_risk_score,
                highest_risk_category,
                total_high_criticality_assets,
                average_confidence
            FROM project_risk_summary
            WHERE project_id = $1
        """, project_id)
        
        if not risk_data:
            raise ValueError(f"No risk summary found for project {project_id}")
        
        risk_score = float(risk_data['highest_risk_score'])
        risk_category = risk_data['highest_risk_category']
        high_crit_count = risk_data['total_high_criticality_assets']
        avg_confidence = float(risk_data['average_confidence'])
        
        logger.info(f"  ✅ Risk: {risk_score:.2f} ({risk_category}), Confidence: {avg_confidence:.2f}")
        
        # Step 2: Fetch latest simulation
        logger.info("🎯 Fetching simulation data...")
        sim_data = await db_pool.fetchrow("""
            SELECT 
                projected_risk_score,
                risk_reduction_percentage,
                financial_impact_estimate_median,
                confidence_score
            FROM project_simulations
            WHERE project_id = $1
            ORDER BY simulated_at DESC
            LIMIT 1
        """, project_id)
        simulation_available = sim_data is not None
        
        if simulation_available:
            projected_risk = float(sim_data['projected_risk_score'])
            risk_reduction = float(sim_data['risk_reduction_percentage'])
            financial_impact = float(sim_data['financial_impact_estimate_median'])
            sim_confidence = float(sim_data['confidence_score']) / 100.0  # Convert % to 0-1
            logger.info(f"  ✅ Simulation: -{risk_reduction:.1f}% risk reduction, {financial_impact:,.0f} SAR")
        else:
            # Use defaults if no simulation available
            logger.warning("  ⚠ No simulation data, using defaults")
            projected_risk = risk_score * 0.7  # Assume 30% reduction
            risk_reduction = 30.0
            financial_impact = estimate_default_cost(risk_score, high_crit_count)
            sim_confidence = avg_confidence
        
        # Step 3: Fetch latest narrative (optional, for context)
        logger.info("📝 Fetching narrative context...")
        narrative_data = await db_pool.fetchrow("""
            SELECT headline, confidence_level
            FROM project_narratives
            WHERE project_id = $1
            ORDER BY created_at DESC
            LIMIT 1
        """, project_id)
        
        if narrative_data:
            narrative_headline = narrative_data['headline']
            narrative_confidence = float(narrative_data['confidence_level'])
            logger.info(f"  ✅ Narrative: {narrative_headline[:50]}...")
        else:
            narrative_headline = None
            narrative_confidence = avg_confidence
        
        # Calculate overall confidence (use simulation confidence if available, else average)
        overall_confidence = sim_confidence if simulation_available else avg_confidence
        
        # Step 4: Generate 3 decision options
        logger.info("🧠 Generating decision options...")
        
        options = []
        
        # Option 1: Immediate Action
        immediate_option = generate_immediate_action_option(
            risk_score,
            risk_category,
            risk_reduction,
            financial_impact,
            high_crit_count,
            overall_confidence
        )
        options.append(immediate_option)
        
        # Option 2: Monitoring
        monitoring_option = generate_monitoring_option(
            risk_score,
            risk_category,
            overall_confidence
        )
        options.append(monitoring_option)
        
        # Option 3: Delayed Action
        delayed_option = generate_delayed_action_option(
            risk_score,
            risk_category,
            risk_reduction,
            financial_impact,
            overall_confidence
        )
        options.append(delayed_option)
        
        logger.info(f"  ✅ Generated {len(options)} decision options")
        
        # Step 5: Store decision options in database
        logger.info("💾 Storing decision options...")
        
        decision_ids = []
        for option in options:
            decision_id = await db_pool.fetchval("""
                INSERT INTO project_decision_options (
                    project_id,
                    option_type,
                    action_description,
                    expected_risk_reduction,
                    estimated_cost,
                    confidence_level,
                    created_at
                ) VALUES (
                    $1, $2, $3, $4, $5, $6, NOW()
                )
                RETURNING decision_id
            """,
                project_id,
                option['option_type'],
                option['action_description'],
                option['expected_risk_reduction'],
                option['estimated_cost'],
                option['confidence_level']
            )
            
            decision_ids.append(str(decision_id))
            option['decision_id'] = str(decision_id)
        
        logger.info(f"✅ Stored {len(decision_ids)} decision options")
        
        # Step 6: Build response
        result = {
            'project_id': project_id,
            'decision_options': options,
            'generated_at': datetime.now().isoformat()
        }
        
        logger.info(f"✅ Decision options generation complete for project {project_id}")
        return result
        
    except Exception as e:
        logger.error(f"❌ Decision options generation failed: {e}")
        raise


def generate_immediate_action_option(
    risk_score: float,
    risk_category: str,
    risk_reduction: float,
    estimated_cost: float,
    high_crit_count: int,
    confidence: float
) -> Dict[str, Any]:
    """Generate immediate action decision option"""
    
    # Build action description based on risk category
    category_actions = {
        'LOW': 'Perform preventive maintenance to maintain low-risk state',
        'MODERATE': 'Perform maintenance or intervention immediately to reduce current risk exposure',
        'HIGH': 'Execute immediate corrective action to address elevated risk levels',
        'CRITICAL': 'Implement emergency intervention to mitigate critical risk conditions'
    }
    
    base_action = category_actions.get(risk_category, 'Perform maintenance intervention')
    
    if high_crit_count > 0:
        action_desc = f"{base_action}. Focus on {high_crit_count} high-criticality assets requiring urgent attention."
    else:
        action_desc = f"{base_action} to prevent risk escalation."
    
    return {
        'option_type': 'immediate_action',
        'action_description': action_desc,
        'expected_risk_reduction': round(risk_reduction, 2),
        'estimated_cost': round(estimated_cost, 2),
        'confidence_level': round(confidence, 2)
    }


def generate_monitoring_option(
    risk_score: float,
    risk_category: str,
    confidence: float
) -> Dict[str, Any]:
    """Generate monitoring decision option"""
    
    # Monitoring cost is minimal (5-10% of intervention cost)
    monitoring_cost = estimate_monitoring_cost(risk_score)
    
    # Build description based on risk category
    if risk_category in ['LOW', 'MODERATE']:
        action_desc = "Continue monitoring asset condition and reassess risk in future evaluation cycle. Maintain regular inspection schedule."
    else:
        action_desc = "Implement enhanced monitoring protocol with more frequent assessments while deferring major intervention."
    
    return {
        'option_type': 'monitoring',
        'action_description': action_desc,
        'expected_risk_reduction': 0.0,  # Monitoring doesn't reduce risk
        'estimated_cost': round(monitoring_cost, 2),
        'confidence_level': round(confidence, 2)
    }


def generate_delayed_action_option(
    risk_score: float,
    risk_category: str,
    risk_reduction: float,
    estimated_cost: float,
    confidence: float
) -> Dict[str, Any]:
    """Generate delayed action decision option"""
    
    # Delayed action achieves partial risk reduction (50-60% of immediate)
    delayed_risk_reduction = risk_reduction * 0.5
    
    # Delayed action may have 10-20% lower cost due to planning
    delayed_cost = estimated_cost * 0.8
    
    # Build description based on risk category
    if risk_category in ['CRITICAL', 'HIGH']:
        action_desc = "Schedule intervention within next 3-6 months during planned maintenance window. Risk may escalate during delay."
    else:
        action_desc = "Schedule intervention within next maintenance window (6-12 months). Allows for better resource planning and cost optimization."
    
    return {
        'option_type': 'delayed_action',
        'action_description': action_desc,
        'expected_risk_reduction': round(delayed_risk_reduction, 2),
        'estimated_cost': round(delayed_cost, 2),
        'confidence_level': round(confidence * 0.9, 2)  # Slightly lower confidence due to uncertainty
    }


def estimate_default_cost(risk_score: float, high_crit_count: int) -> float:
    """Estimate intervention cost when simulation data not available"""
    
    # Base cost per risk point
    base_cost_per_risk_point = 10000  # SAR
    
    # Calculate base cost
    base_cost = risk_score * base_cost_per_risk_point
    
    # Add cost for high-criticality assets
    if high_crit_count > 0:
        base_cost += high_crit_count * 50000  # SAR per high-crit asset
    
    return base_cost


def estimate_monitoring_cost(risk_score: float) -> float:
    """Estimate monitoring cost (minimal compared to intervention)"""
    
    # Monitoring costs are typically 2-5% of intervention cost
    base_monitoring = 5000  # SAR base cost
    
    # Scale with risk score
    if risk_score > 50:
        return base_monitoring * 2  # 10,000 SAR for high-risk
    elif risk_score > 30:
        return base_monitoring * 1.5  # 7,500 SAR for moderate-risk
    else:
        return base_monitoring  # 5,000 SAR for low-risk


async def fetch_latest_decision_options(project_id: str) -> Optional[Dict[str, Any]]:
    """
    Fetch the most recent set of decision options for a project (async).
    
    Args:
        project_id: UUID of the project
        
    Returns:
        Dict containing decision options, or None if not found
    """
    try:
        if not POOL_AVAILABLE:
            return None
        
        # Get the latest created_at timestamp
        latest_time = await db_pool.fetchval("""
            SELECT MAX(created_at)
            FROM project_decision_options
            WHERE project_id = $1
        """, project_id)
        
        if not latest_time:
            return None
        
        # Get all options from that timestamp (should be 3)
        rows = await db_pool.fetch("""
            SELECT 
                decision_id,
                option_type,
                action_description,
                expected_risk_reduction,
                estimated_cost,
                confidence_level,
                created_at
            FROM project_decision_options
            WHERE project_id = $1 AND created_at = $2
            ORDER BY 
                CASE option_type
                    WHEN 'immediate_action' THEN 1
                    WHEN 'monitoring' THEN 2
                    WHEN 'delayed_action' THEN 3
                END
        """, project_id, latest_time)
        
        if not rows:
            return None
        
        options = []
        for row in rows:
            options.append({
                'decision_id': str(row['decision_id']),
                'option_type': row['option_type'],
                'action_description': row['action_description'],
                'expected_risk_reduction': float(row['expected_risk_reduction']),
                'estimated_cost': float(row['estimated_cost']),
                'confidence_level': float(row['confidence_level'])
            })
        
        result = {
            'project_id': project_id,
            'decision_options': options,
            'generated_at': latest_time.isoformat()
        }
        
        return result
        
    except Exception as e:
        logger.error(f"Failed to fetch decision options: {e}")
        return None


# CLI for testing (async)
if __name__ == "__main__":
    import sys
    import asyncio
    
    if len(sys.argv) < 2:
        print("Usage: python decision_engine.py <project_id>")
        sys.exit(1)
    
    project_id = sys.argv[1]
    
    async def main():
        try:
            result = await generate_decision_options(project_id)
            print("\n✅ DECISION OPTIONS GENERATED:")
            print(f"\nProject: {result['project_id']}")
            print(f"Generated: {result['generated_at']}")
            print(f"\n{'='*80}")
            
            for i, option in enumerate(result['decision_options'], 1):
                print(f"\nOption {i}: {option['option_type'].upper().replace('_', ' ')}")
                print(f"  Description: {option['action_description']}")
                print(f"  Risk Reduction: {option['expected_risk_reduction']:.1f}%")
                print(f"  Estimated Cost: {option['estimated_cost']:,.0f} SAR")
                print(f"  Confidence: {option['confidence_level']:.2f}")
            
            print(f"\n{'='*80}")
        except Exception as e:
            print(f"\n❌ ERROR: {e}")
            sys.exit(1)
    
    asyncio.run(main())
