#!/usr/bin/env python3
"""
Executive Summary Engine
=========================
Purpose: Aggregate project intelligence pipeline into unified executive summary
Date: March 4, 2026
Phase: Phase 11 - Executive Summary Integration

Combines data from:
- Risk Analysis (project_risk_summary)
- Causal Analysis (project_causal_analysis)
- Simulation Results (project_simulations)
- Narrative Generation (project_narratives)
- Decision Options (project_decision_options)
"""

import psycopg2
import psycopg2.extras
from typing import Optional, Dict, Any, List
from datetime import datetime
import json

# =====================================================
# DATABASE CONFIGURATION
# =====================================================

DB_CONFIG = {
    'host': 'postgres',
    'port': 5432,
    'database': 'digital_employees',
    'user': 'digital',
    'password': 'DigitalPass2026!'
}


# =====================================================
# DATA COLLECTION FUNCTIONS
# =====================================================

def get_risk_summary(conn, project_id: str) -> Optional[Dict[str, Any]]:
    """
    Fetch risk summary for the project.
    
    Returns:
        {
            "score": float,
            "category": str,
            "confidence": float
        }
    """
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    
    cur.execute("""
        SELECT 
            highest_risk_score,
            highest_risk_category,
            average_confidence,
            created_at
        FROM project_risk_summary
        WHERE project_id = %s
        ORDER BY created_at DESC
        LIMIT 1;
    """, (project_id,))
    
    result = cur.fetchone()
    cur.close()
    
    if not result:
        return None
    
    return {
        "score": float(result['highest_risk_score']) if result['highest_risk_score'] else 0.0,
        "category": result['highest_risk_category'] or "UNKNOWN",
        "confidence": float(result['average_confidence']) if result['average_confidence'] else 0.0
    }


def get_causal_analysis(conn, project_id: str) -> Optional[Dict[str, Any]]:
    """
    Fetch causal analysis for the project.
    
    Returns:
        {
            "root_cause": str,
            "final_effect": str,
            "chain_depth": int
        }
    """
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    
    cur.execute("""
        SELECT 
            root_cause,
            final_effect,
            chain_depth,
            created_at
        FROM project_causal_analysis
        WHERE project_id = %s
        ORDER BY created_at DESC
        LIMIT 1;
    """, (project_id,))
    
    result = cur.fetchone()
    cur.close()
    
    if not result:
        return None
    
    return {
        "root_cause": result['root_cause'] or "Unknown root cause",
        "final_effect": result['final_effect'] or "Unknown impact",
        "chain_depth": result['chain_depth'] or 0
    }


def get_simulation_results(conn, project_id: str) -> Optional[Dict[str, Any]]:
    """
    Fetch latest simulation results for the project.
    
    Returns:
        {
            "risk_reduction": float,
            "estimated_cost": float,
            "simulation_type": str
        }
    """
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    
    cur.execute("""
        SELECT 
            simulation_type,
            projected_risk_score,
            risk_reduction_percentage,
            financial_impact_estimate_median,
            created_at
        FROM project_simulations
        WHERE project_id = %s
        ORDER BY created_at DESC
        LIMIT 1;
    """, (project_id,))
    
    result = cur.fetchone()
    cur.close()
    
    if not result:
        return None
    
    return {
        "risk_reduction": float(result['risk_reduction_percentage']) if result['risk_reduction_percentage'] else 0.0,
        "estimated_cost": float(result['financial_impact_estimate_median']) if result['financial_impact_estimate_median'] else 0.0,
        "simulation_type": result['simulation_type'] or "standard",
        "projected_risk": float(result['projected_risk_score']) if result['projected_risk_score'] else 0.0
    }


def get_narrative(conn, project_id: str) -> Optional[Dict[str, Any]]:
    """
    Fetch narrative for the project.
    
    Returns:
        {
            "headline": str,
            "situation_summary": str
        }
    """
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    
    cur.execute("""
        SELECT 
            headline,
            situation_summary,
            created_at
        FROM project_narratives
        WHERE project_id = %s
        ORDER BY created_at DESC
        LIMIT 1;
    """, (project_id,))
    
    result = cur.fetchone()
    cur.close()
    
    if not result:
        return None
    
    return {
        "headline": result['headline'] or "",
        "situation_summary": result['situation_summary'] or ""
    }


def get_decision_options(conn, project_id: str) -> List[Dict[str, Any]]:
    """
    Fetch decision options for the project.
    
    Returns:
        [
            {
                "type": str,
                "risk_reduction": float,
                "estimated_cost": float
            },
            ...
        ]
    """
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    
    cur.execute("""
        SELECT 
            decision_id,
            option_type,
            expected_risk_reduction,
            estimated_cost,
            confidence_level,
            created_at
        FROM project_decision_options
        WHERE project_id = %s
        ORDER BY created_at DESC, confidence_level DESC;
    """, (project_id,))
    
    results = cur.fetchall()
    cur.close()
    
    if not results:
        return []
    
    decisions = []
    for row in results:
        decisions.append({
            "decision_id": str(row['decision_id']),
            "type": row['option_type'] or "unknown",
            "risk_reduction": float(row['expected_risk_reduction']) if row['expected_risk_reduction'] else None,
            "estimated_cost": float(row['estimated_cost']) if row['estimated_cost'] else None,
            "confidence": float(row['confidence_level']) if row['confidence_level'] else None
        })
    
    return decisions


def get_project_basic_info(conn, project_id: str) -> Optional[Dict[str, Any]]:
    """
    Fetch basic project information.
    
    Returns:
        {
            "project_name": str,
            "project_status": str,
            "priority": str
        }
    """
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    
    cur.execute("""
        SELECT 
            project_name,
            project_status,
            priority,
            authority_id
        FROM unified_projects
        WHERE project_id = %s
        AND deleted_at IS NULL;
    """, (project_id,))
    
    result = cur.fetchone()
    cur.close()
    
    if not result:
        return None
    
    return {
        "project_name": result['project_name'] or "Unnamed Project",
        "project_status": result['project_status'] or "unknown",
        "priority": result['priority'] or "medium",
        "authority_id": str(result['authority_id']) if result['authority_id'] else None
    }


# =====================================================
# MAIN AGGREGATION FUNCTION
# =====================================================

def generate_executive_summary(project_id: str) -> Dict[str, Any]:
    """
    Generate executive summary by aggregating all project intelligence data.
    
    Args:
        project_id: UUID of the project
        
    Returns:
        Structured executive summary object
        
    Raises:
        ValueError: If project not found
        Exception: Database or processing errors
    """
    conn = psycopg2.connect(**DB_CONFIG)
    
    try:
        # 1. Get basic project info (validates project exists)
        project_info = get_project_basic_info(conn, project_id)
        if not project_info:
            raise ValueError(f"Project {project_id} not found")
        
        # 2. Collect data from all sources
        risk_data = get_risk_summary(conn, project_id)
        causal_data = get_causal_analysis(conn, project_id)
        simulation_data = get_simulation_results(conn, project_id)
        narrative_data = get_narrative(conn, project_id)
        decision_data = get_decision_options(conn, project_id)
        
        # 3. Calculate overall confidence
        confidence_scores = []
        if risk_data and risk_data.get('confidence'):
            confidence_scores.append(risk_data['confidence'])
        if decision_data:
            for decision in decision_data:
                if decision.get('confidence'):
                    confidence_scores.append(decision['confidence'])
        
        overall_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0.0
        
        # 4. Build structured summary
        summary = {
            "project_id": project_id,
            "project_name": project_info['project_name'],
            "project_status": project_info['project_status'],
            "priority": project_info['priority'],
            "generated_at": datetime.utcnow().isoformat() + "Z",
            
            # Risk state
            "risk": {
                "score": risk_data['score'] if risk_data else None,
                "category": risk_data['category'] if risk_data else None,
                "available": risk_data is not None
            },
            
            # Causal analysis
            "cause": {
                "root_cause": causal_data['root_cause'] if causal_data else None,
                "impact": causal_data['final_effect'] if causal_data else None,
                "chain_depth": causal_data['chain_depth'] if causal_data else None,
                "available": causal_data is not None
            },
            
            # Simulation results
            "simulation": {
                "risk_reduction": simulation_data['risk_reduction'] if simulation_data else None,
                "estimated_cost": simulation_data['estimated_cost'] if simulation_data else None,
                "simulation_type": simulation_data['simulation_type'] if simulation_data else None,
                "projected_risk": simulation_data['projected_risk'] if simulation_data else None,
                "available": simulation_data is not None
            },
            
            # Narrative
            "narrative": {
                "headline": narrative_data['headline'] if narrative_data else None,
                "situation_summary": narrative_data['situation_summary'] if narrative_data else None,
                "available": narrative_data is not None
            },
            
            # Decision options
            "decisions": decision_data,
            
            # Overall confidence
            "confidence": round(overall_confidence, 2),
            
            # Data completeness metrics
            "data_completeness": {
                "risk_available": risk_data is not None,
                "causal_available": causal_data is not None,
                "simulation_available": simulation_data is not None,
                "narrative_available": narrative_data is not None,
                "decisions_count": len(decision_data)
            }
        }
        
        return summary
        
    finally:
        conn.close()


# =====================================================
# UTILITY FUNCTIONS
# =====================================================

def summarize_for_display(summary: Dict[str, Any]) -> Dict[str, Any]:
    """
    Create a compact version suitable for UI display.
    """
    compact = {
        "project_id": summary['project_id'],
        "project_name": summary['project_name'],
        "priority": summary['priority']
    }
    
    # Add risk if available
    if summary['risk']['available']:
        compact['risk'] = {
            "score": summary['risk']['score'],
            "category": summary['risk']['category']
        }
    
    # Add cause if available
    if summary['cause']['available']:
        compact['cause'] = {
            "root_cause": summary['cause']['root_cause'],
            "impact": summary['cause']['impact']
        }
    
    # Add simulation if available
    if summary['simulation']['available']:
        compact['simulation'] = {
            "risk_reduction": summary['simulation']['risk_reduction'],
            "estimated_cost": summary['simulation']['estimated_cost']
        }
    
    # Add decision options (simplified)
    if summary['decisions']:
        compact['decisions'] = [
            {
                "type": d['type'],
                "risk_reduction": d.get('risk_reduction')
            }
            for d in summary['decisions']
        ]
    
    # Add confidence
    compact['confidence'] = summary['confidence']
    
    return compact


# =====================================================
# CLI TESTING
# =====================================================

if __name__ == '__main__':
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python3 executive_summary_engine.py <project_id>")
        sys.exit(1)
    
    project_id = sys.argv[1]
    
    print(f"\n{'='*80}")
    print(f"EXECUTIVE SUMMARY - Project {project_id}")
    print(f"{'='*80}\n")
    
    try:
        summary = generate_executive_summary(project_id)
        
        print(f"Project: {summary['project_name']}")
        print(f"Status: {summary['project_status']} | Priority: {summary['priority']}")
        print(f"Overall Confidence: {summary['confidence']:.2f}")
        print()
        
        # Risk
        if summary['risk']['available']:
            print(f"📊 Risk State:")
            print(f"   Score: {summary['risk']['score']:.2f}")
            print(f"   Category: {summary['risk']['category']}")
            print()
        
        # Cause
        if summary['cause']['available']:
            print(f"🔍 Root Cause Analysis:")
            print(f"   Root Cause: {summary['cause']['root_cause']}")
            print(f"   Impact: {summary['cause']['impact']}")
            print()
        
        # Simulation
        if summary['simulation']['available']:
            print(f"🎯 Simulation Results:")
            print(f"   Risk Reduction: {summary['simulation']['risk_reduction']:.1f}%")
            print(f"   Estimated Cost: ${summary['simulation']['estimated_cost']:,.0f}")
            print()
        
        # Decisions
        if summary['decisions']:
            print(f"💡 Decision Options ({len(summary['decisions'])}):")
            for i, decision in enumerate(summary['decisions'], 1):
                print(f"   {i}. {decision['type']}", end="")
                if decision.get('risk_reduction'):
                    print(f" → {decision['risk_reduction']:.1f}% reduction", end="")
                if decision.get('estimated_cost'):
                    print(f" (${decision['estimated_cost']:,.0f})", end="")
                print()
            print()
        
        # Data completeness
        comp = summary['data_completeness']
        available_count = sum([
            comp['risk_available'],
            comp['causal_available'],
            comp['simulation_available'],
            comp['narrative_available']
        ])
        print(f"📈 Data Completeness: {available_count}/4 modules")
        
        # Full JSON output
        print(f"\n{'='*80}")
        print("FULL JSON OUTPUT:")
        print(f"{'='*80}")
        print(json.dumps(summary, indent=2, default=str))
        
    except ValueError as e:
        print(f"❌ Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
