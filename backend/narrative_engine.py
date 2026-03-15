"""
Narrative Generation Engine - Converts project analysis into human-readable decision narratives

This module generates factual, deterministic narratives that summarize:
- Project risk state
- Causal chain explanation
- Simulation outcomes

WITHOUT adding opinions or recommendations.

The narrative provides decision-makers with a clear, concise summary of what is happening
and what could happen, based solely on data and analysis results.
"""

import logging
import psycopg2
from typing import Dict, Any, Optional
from datetime import datetime
import json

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
    'user': 'admin',
    'password': 'secure_password'
}


def get_db_connection():
    """Get connection to Main DB"""
    return psycopg2.connect(**MAIN_DB_CONFIG)


def generate_project_narrative(
    project_id: str,
    db_conn: Optional[psycopg2.extensions.connection] = None,
    source: str = 'risk_update'
) -> Dict[str, Any]:
    """
    Generate a human-readable narrative summary for a project based on analysis data.
    
    Args:
        project_id: UUID of the project
        db_conn: Optional database connection (creates new if None)
        source: Trigger source ('risk_update', 'simulation', 'manual')
        
    Returns:
        Dict containing the generated narrative
        
    Raises:
        ValueError: If project_id not found or required data doesn't exist
        psycopg2.Error: Database connection/query errors
    """
    logger.info(f"📝 Generating narrative for project: {project_id} (source: {source})")
    
    # Use provided connection or create new one
    conn = db_conn or get_db_connection()
    own_connection = db_conn is None
    
    try:
        cur = conn.cursor()
        
        # Step 1: Fetch risk summary
        logger.info("📊 Fetching risk summary...")
        cur.execute("""
            SELECT 
                highest_risk_score,
                highest_risk_category,
                total_high_criticality_assets,
                average_confidence
            FROM project_risk_summary
            WHERE project_id = %s
        """, (project_id,))
        
        risk_data = cur.fetchone()
        if not risk_data:
            raise ValueError(f"No risk summary found for project {project_id}")
        
        risk_score, risk_category, high_crit_count, avg_confidence = risk_data
        risk_score = float(risk_score)
        avg_confidence = float(avg_confidence)
        
        logger.info(f"  ✅ Risk: {risk_score:.2f} ({risk_category}), Confidence: {avg_confidence:.2f}")
        
        # Step 2: Fetch causal analysis
        logger.info("🔗 Fetching causal analysis...")
        cur.execute("""
            SELECT 
                root_cause,
                final_effect,
                chain_steps,
                overall_confidence
            FROM project_causal_analysis
            WHERE project_id = %s
            ORDER BY analyzed_at DESC
            LIMIT 1
        """, (project_id,))
        
        causal_data = cur.fetchone()
        causal_available = causal_data is not None
        
        if causal_available:
            root_cause, final_effect, chain_steps_json, causal_confidence = causal_data
            # Parse chain steps if it's a JSON string
            if isinstance(chain_steps_json, str):
                chain_steps = json.loads(chain_steps_json)
            else:
                chain_steps = chain_steps_json
            logger.info(f"  ✅ Causal chain: {root_cause} → {final_effect}")
        else:
            logger.warning("  ⚠ No causal analysis found")
            root_cause = "Data insufficient for causal analysis"
            final_effect = "Impact chain not determined"
            chain_steps = []
            causal_confidence = avg_confidence
        
        # Step 3: Fetch latest simulation (optional)
        logger.info("🎯 Fetching simulation data...")
        cur.execute("""
            SELECT 
                projected_risk_score,
                risk_reduction_percentage,
                financial_impact_estimate_median,
                confidence_score
            FROM project_simulations
            WHERE project_id = %s
            ORDER BY simulated_at DESC
            LIMIT 1
        """, (project_id,))
        
        sim_data = cur.fetchone()
        simulation_available = sim_data is not None
        
        if simulation_available:
            projected_risk, risk_reduction, financial_impact, sim_confidence = sim_data
            projected_risk = float(projected_risk)
            risk_reduction = float(risk_reduction)
            financial_impact = float(financial_impact)
            logger.info(f"  ✅ Simulation: -{risk_reduction:.1f}% risk reduction, {financial_impact:,.0f} SAR")
        else:
            logger.info("  ℹ No simulation data available")
            projected_risk = None
            risk_reduction = None
            financial_impact = None
            sim_confidence = None
        
        # Step 4: Generate narrative sections
        logger.info("✍️ Generating narrative...")
        
        # 4.1: Headline
        headline = generate_headline(risk_score, risk_category, high_crit_count)
        
        # 4.2: Situation Summary
        situation_summary = generate_situation_summary(
            risk_score, 
            risk_category, 
            high_crit_count,
            causal_available,
            chain_steps
        )
        
        # 4.3: Main Causes
        main_causes = generate_main_causes(
            root_cause, 
            chain_steps,
            causal_available
        )
        
        # 4.4: Possible Impacts
        possible_impacts = generate_possible_impacts(
            final_effect,
            chain_steps,
            simulation_available,
            projected_risk,
            risk_reduction,
            financial_impact,
            risk_score
        )
        
        # 4.5: Confidence Level
        # Use simulation confidence if available, otherwise use average of risk + causal
        if simulation_available and sim_confidence is not None:
            confidence_level = round(float(sim_confidence) / 100.0, 2)  # Convert % to 0-1
        elif causal_available:
            confidence_level = round((avg_confidence + float(causal_confidence)) / 2.0, 2)
        else:
            confidence_level = avg_confidence
        
        logger.info(f"  ✅ Narrative generated (confidence: {confidence_level:.2f})")
        
        # Step 5: Store narrative in database
        logger.info("💾 Storing narrative...")
        cur.execute("""
            INSERT INTO project_narratives (
                project_id,
                headline,
                situation_summary,
                main_causes,
                possible_impacts,
                confidence_level,
                generated_from,
                created_at
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, NOW()
            )
            RETURNING narrative_id, created_at
        """, (
            project_id,
            headline,
            situation_summary,
            main_causes,
            possible_impacts,
            confidence_level,
            source
        ))
        
        narrative_id, created_at = cur.fetchone()
        
        if own_connection:
            conn.commit()
        
        logger.info(f"✅ Narrative saved: {narrative_id}")
        
        # Step 6: Build response
        result = {
            'narrative_id': str(narrative_id),
            'project_id': project_id,
            'headline': headline,
            'situation_summary': situation_summary,
            'main_causes': main_causes,
            'possible_impacts': possible_impacts,
            'confidence_level': float(confidence_level),
            'generated_from': source,
            'created_at': created_at.isoformat() if created_at else None
        }
        
        logger.info(f"✅ Narrative generation complete for project {project_id}")
        return result
        
    except Exception as e:
        logger.error(f"❌ Narrative generation failed: {e}")
        if own_connection:
            conn.rollback()
        raise
        
    finally:
        if own_connection:
            cur.close()
            conn.close()


def generate_headline(risk_score: float, risk_category: str, high_crit_count: int) -> str:
    """Generate a concise headline describing the project state"""
    
    category_actions = {
        'LOW': 'requiring routine monitoring',
        'MODERATE': 'requiring monitoring',
        'HIGH': 'requiring attention',
        'CRITICAL': 'requiring immediate action'
    }
    
    action = category_actions.get(risk_category, 'requiring assessment')
    
    if high_crit_count > 0:
        return f"{risk_category.capitalize()} infrastructure risk detected with {high_crit_count} high-criticality assets {action}."
    else:
        return f"{risk_category.capitalize()} infrastructure risk detected {action}."


def generate_situation_summary(
    risk_score: float, 
    risk_category: str, 
    high_crit_count: int,
    causal_available: bool,
    chain_steps: list
) -> str:
    """Generate situation summary describing current state"""
    
    summary_parts = [
        f"Current project risk score is {risk_score:.2f} categorized as {risk_category}."
    ]
    
    if high_crit_count > 0:
        summary_parts.append(f"{high_crit_count} high-criticality assets identified within project scope.")
    
    if causal_available and len(chain_steps) > 0:
        # Extract first chain step description
        first_step = chain_steps[0]
        if isinstance(first_step, dict):
            description = first_step.get('description', '') or first_step.get('effect', '')
            if description:
                summary_parts.append(description)
    else:
        summary_parts.append("Degradation indicators suggest increased probability of asset failure over time.")
    
    return " ".join(summary_parts)


def generate_main_causes(root_cause: str, chain_steps: list, causal_available: bool) -> str:
    """Generate main causes section from causal chain"""
    
    if not causal_available:
        return "Primary causes are under analysis. Initial assessment suggests asset degradation as main contributor."
    
    causes_text = f"Primary cause identified as {root_cause.lower()}."
    
    # Add secondary causes if available from chain
    if len(chain_steps) >= 2:
        second_step = chain_steps[1]
        if isinstance(second_step, dict):
            second_cause = second_step.get('title', '') or second_step.get('cause', '')
            if second_cause:
                causes_text += f" This leads to {second_cause.lower()}."
    
    return causes_text


def generate_possible_impacts(
    final_effect: str,
    chain_steps: list,
    simulation_available: bool,
    projected_risk: Optional[float],
    risk_reduction: Optional[float],
    financial_impact: Optional[float],
    current_risk: float
) -> str:
    """Generate possible impacts section with simulation data if available"""
    
    impact_parts = []
    
    # Base impact from causal chain
    if final_effect and "not determined" not in final_effect.lower():
        impact_parts.append(f"If unmanaged, the situation may lead to {final_effect.lower()}.")
    else:
        impact_parts.append("If unmanaged, progressive escalation of risk factors may occur.")
    
    # Add intermediate impacts from chain
    if len(chain_steps) >= 3:
        for i in range(2, min(4, len(chain_steps))):  # Take steps 3-4
            step = chain_steps[i]
            if isinstance(step, dict):
                effect = step.get('title', '') or step.get('effect', '')
                if effect:
                    impact_parts.append(f"Intermediate effects include {effect.lower()}.")
                    break  # Only add one intermediate impact to keep narrative concise
    
    # Add simulation insights if available
    if simulation_available and projected_risk is not None and risk_reduction is not None:
        if risk_reduction > 0:
            impact_parts.append(
                f"Scenario analysis indicates potential risk reduction of {risk_reduction:.1f}% "
                f"from {current_risk:.2f} to {projected_risk:.2f}."
            )
        
        if financial_impact is not None and financial_impact > 0:
            impact_parts.append(f"Estimated financial impact: {financial_impact:,.0f} SAR.")
    
    return " ".join(impact_parts)


def fetch_latest_narrative(project_id: str) -> Optional[Dict[str, Any]]:
    """
    Fetch the most recent narrative for a project.
    
    Args:
        project_id: UUID of the project
        
    Returns:
        Dict containing the narrative, or None if not found
    """
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        cur.execute("""
            SELECT 
                narrative_id,
                project_id,
                headline,
                situation_summary,
                main_causes,
                possible_impacts,
                confidence_level,
                generated_from,
                created_at
            FROM project_narratives
            WHERE project_id = %s
            ORDER BY created_at DESC
            LIMIT 1
        """, (project_id,))
        
        row = cur.fetchone()
        if not row:
            return None
        
        result = {
            'narrative_id': str(row[0]),
            'project_id': str(row[1]),
            'headline': row[2],
            'situation_summary': row[3],
            'main_causes': row[4],
            'possible_impacts': row[5],
            'confidence_level': float(row[6]),
            'generated_from': row[7],
            'created_at': row[8].isoformat() if row[8] else None
        }
        
        cur.close()
        conn.close()
        
        return result
        
    except Exception as e:
        logger.error(f"Failed to fetch narrative: {e}")
        return None


# CLI for testing
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python narrative_engine.py <project_id> [source]")
        sys.exit(1)
    
    project_id = sys.argv[1]
    source = sys.argv[2] if len(sys.argv) > 2 else 'manual'
    
    try:
        result = generate_project_narrative(project_id, source=source)
        print("\n✅ NARRATIVE GENERATED:")
        print(f"\nHeadline: {result['headline']}")
        print(f"\nSituation: {result['situation_summary']}")
        print(f"\nCauses: {result['main_causes']}")
        print(f"\nImpacts: {result['possible_impacts']}")
        print(f"\nConfidence: {result['confidence_level']:.2f}")
        print(f"\nSource: {result['generated_from']}")
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        sys.exit(1)
