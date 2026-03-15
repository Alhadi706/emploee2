"""
============================================================================
Conversational Operations Engine
============================================================================
Description: Natural language interface for infrastructure intelligence platform
Enables users to interact with the system using plain language queries

Author: Digital Employees System
Date: March 5, 2026

Capabilities:
- Intent detection from natural language
- Query mapping to system operations
- Integration with Early Warning, Risk, Simulation, Decision engines
- Map location queries
- Report generation
- Budget estimation
============================================================================
"""

import re
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from enum import Enum
import json

# Database connection
try:
    import db_pool
    POOL_AVAILABLE = True
except ImportError:
    POOL_AVAILABLE = False
    logging.warning("⚠️ Database pool not available")

# Integration with existing engines
try:
    from early_warning_engine import generate_early_warnings
    EARLY_WARNING_AVAILABLE = True
except ImportError:
    EARLY_WARNING_AVAILABLE = False
    logging.warning("⚠️ Early warning engine not available")

try:
    from risk_engine import RiskEngine
    RISK_ENGINE_AVAILABLE = True
except ImportError:
    RISK_ENGINE_AVAILABLE = False
    logging.warning("⚠️ Risk engine not available")

try:
    from decision_engine import generate_decision_options
    DECISION_ENGINE_AVAILABLE = True
except ImportError:
    DECISION_ENGINE_AVAILABLE = False
    logging.warning("⚠️ Decision engine not available")

try:
    from sovereign_brain import generate_executive_summary
    EXECUTIVE_SUMMARY_AVAILABLE = True
except ImportError:
    EXECUTIVE_SUMMARY_AVAILABLE = False
    logging.warning("⚠️ Executive summary engine not available")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============================================================================
# Intent Definitions
# ============================================================================

class QueryIntent(str, Enum):
    """Supported conversational intents"""
    ANALYZE_PROJECT = "analyze_project"
    DETECT_RISKS = "detect_risks"
    GENERATE_REPORT = "generate_report"
    SHOW_MAP_LOCATION = "show_map_location"
    ESTIMATE_BUDGET = "estimate_budget"
    LIST_ALERTS = "list_alerts"
    GET_DECISION_OPTIONS = "get_decision_options"
    RUN_SIMULATION = "run_simulation"
    GET_PROJECT_STATUS = "get_project_status"
    UNKNOWN = "unknown"


# ============================================================================
# Intent Detection Patterns
# ============================================================================

INTENT_PATTERNS = {
    QueryIntent.ANALYZE_PROJECT: [
        r'\b(analyze|analysis|assess|evaluate|examine|inspect)\b.*\b(project|area|site|location)\b',
        r'\b(what|how).*\b(status|condition|state)\b.*\b(project|area)\b',
        r'\b(give|show|provide).*\b(overview|summary)\b.*\b(project)\b',
        r'\btell me about\b.*\b(project|area)\b',
    ],
    
    QueryIntent.DETECT_RISKS: [
        r'\b(risk|risks|danger|hazard|threat|problem|issue)\b',
        r'\b(any|are there|show|find|detect|identify)\b.*\b(risk|problem|issue)\b',
        r'\b(what).*\b(wrong|risky|dangerous)\b',
        r'\b(vulnerability|vulnerabilities|weakness)\b',
        r'\bhow (safe|dangerous|risky)\b',
    ],
    
    QueryIntent.GENERATE_REPORT: [
        r'\b(generate|create|make|produce|export)\b.*\b(report|document|summary)\b',
        r'\b(report)\b.*\b(for|about|on)\b',
        r'\b(need|want|give me|show me)\b.*\b(report)\b',
        r'\b(pdf|document|export)\b',
    ],
    
    QueryIntent.SHOW_MAP_LOCATION: [
        r'\b(show|display|view|locate|find|where)\b.*\b(map|location|position|place)\b',
        r'\b(where is|where are)\b',
        r'\b(on the map|map view)\b',
        r'\b(coordinates|geometry|spatial)\b',
    ],
    
    QueryIntent.ESTIMATE_BUDGET: [
        r'\b(cost|budget|price|estimate|expense|financial|money)\b',
        r'\b(how much|what.*cost)\b',
        r'\b(calculate|compute).*\b(cost|budget|price)\b',
        r'\b(intervention|repair|maintenance).*\b(cost|budget)\b',
    ],
    
    QueryIntent.LIST_ALERTS: [
        r'\b(alert|alerts|warning|warnings|notification)\b',
        r'\b(show|list|display|get).*\b(alert|warning)\b',
        r'\b(any|are there).*\b(alert|warning|notification)\b',
        r'\bearly warning\b',
    ],
    
    QueryIntent.GET_DECISION_OPTIONS: [
        r'\b(decision|option|options|choice|recommendation|suggestion)\b',
        r'\b(what should|what can|how can).*\b(do|fix|solve|address)\b',
        r'\b(recommend|suggest|advise)\b',
        r'\b(action plan|course of action)\b',
    ],
    
    QueryIntent.RUN_SIMULATION: [
        r'\b(simulate|simulation|model|predict|forecast|project)\b',
        r'\b(what if|scenario)\b',
        r'\b(future|impact|effect|consequence)\b.*\b(of|from)\b',
    ],
    
    QueryIntent.GET_PROJECT_STATUS: [
        r'\b(status|progress|update|state|condition)\b.*\b(project)\b',
        r'\bhow is\b.*\b(project|work|progress)\b',
        r'\b(project).*\b(doing|going|status)\b',
    ],
}


# Entity extraction patterns
ENTITY_PATTERNS = {
    'asset_type': r'\b(road|pipeline|bridge|tunnel|railway|infrastructure|asset)\b',
    'location': r'\b(near|around|at|in|on)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b',
    'severity': r'\b(critical|high|moderate|low|severe|urgent)\b',
    'timeframe': r'\b(\d+)\s*(day|week|month|year)s?\b',
    'project_ref': r'\b(project|proj)\s*[:#]?\s*([A-Za-z0-9-]+)\b',
}


# ============================================================================
# Intent Detection
# ============================================================================

async def detect_intent(query_text: str) -> Tuple[QueryIntent, float, Dict[str, Any]]:
    """
    Detect the intent from natural language query.
    
    Args:
        query_text: Natural language query string
    
    Returns:
        Tuple of (intent, confidence_score, extracted_entities)
    """
    query_lower = query_text.lower()
    
    # Score each intent based on pattern matches
    intent_scores = {}
    
    for intent, patterns in INTENT_PATTERNS.items():
        score = 0.0
        matches = 0
        
        for pattern in patterns:
            if re.search(pattern, query_lower, re.IGNORECASE):
                matches += 1
                score += 1.0 / len(patterns)
        
        if matches > 0:
            # Boost score if multiple patterns match
            intent_scores[intent] = min(score * (1 + matches * 0.1), 1.0)
    
    # Extract entities
    entities = extract_entities(query_text)
    
    # Get best intent
    if intent_scores:
        best_intent = max(intent_scores, key=intent_scores.get)
        confidence = intent_scores[best_intent]
        
        # Boost confidence based on entity extraction
        if entities:
            confidence = min(confidence + 0.1, 1.0)
        
        logger.info(f"💬 Intent detected: {best_intent.value} (confidence: {confidence:.2f})")
        return best_intent, confidence, entities
    else:
        logger.warning(f"⚠️ Could not detect intent for query: {query_text[:50]}...")
        return QueryIntent.UNKNOWN, 0.0, entities


def extract_entities(query_text: str) -> Dict[str, Any]:
    """
    Extract entities from natural language query.
    
    Args:
        query_text: Natural language query string
    
    Returns:
        Dictionary of extracted entities
    """
    entities = {}
    
    for entity_type, pattern in ENTITY_PATTERNS.items():
        match = re.search(pattern, query_text, re.IGNORECASE)
        if match:
            if entity_type == 'location':
                entities[entity_type] = match.group(2)
            elif entity_type == 'timeframe':
                entities[entity_type] = {
                    'value': int(match.group(1)),
                    'unit': match.group(2)
                }
            elif entity_type == 'project_ref':
                entities[entity_type] = match.group(2)
            else:
                entities[entity_type] = match.group(1).lower()
    
    return entities


# ============================================================================
# Query Execution
# ============================================================================

async def execute_query(
    query_text: str,
    project_id: Optional[str] = None,
    user_id: Optional[str] = None,
    context: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Execute a conversational query by detecting intent and calling appropriate engine.
    
    Args:
        query_text: Natural language query
        project_id: Optional project UUID
        user_id: Optional user UUID
        context: Optional additional context
    
    Returns:
        Structured response with intent, confidence, and result
    """
    logger.info(f"🗣️ Processing conversational query: {query_text[:60]}...")
    
    # Detect intent
    intent, confidence, entities = await detect_intent(query_text)
    
    # Log query to database
    query_id = await log_query(
        user_id=user_id,
        query_text=query_text,
        intent=intent.value,
        confidence=confidence,
        project_id=project_id
    )
    
    # Execute based on intent
    result = None
    error = None
    
    try:
        if intent == QueryIntent.ANALYZE_PROJECT:
            result = await handle_analyze_project(project_id, entities)
        
        elif intent == QueryIntent.DETECT_RISKS:
            result = await handle_detect_risks(project_id, entities)
        
        elif intent == QueryIntent.GENERATE_REPORT:
            result = await handle_generate_report(project_id, entities)
        
        elif intent == QueryIntent.SHOW_MAP_LOCATION:
            result = await handle_show_map_location(project_id, entities)
        
        elif intent == QueryIntent.ESTIMATE_BUDGET:
            result = await handle_estimate_budget(project_id, entities)
        
        elif intent == QueryIntent.LIST_ALERTS:
            result = await handle_list_alerts(project_id, entities)
        
        elif intent == QueryIntent.GET_DECISION_OPTIONS:
            result = await handle_get_decisions(project_id, entities)
        
        elif intent == QueryIntent.RUN_SIMULATION:
            result = await handle_run_simulation(project_id, entities)
        
        elif intent == QueryIntent.GET_PROJECT_STATUS:
            result = await handle_get_status(project_id, entities)
        
        else:
            error = "Could not understand the query"
            result = {
                'message': 'Please try rephrasing your question. I can help with:\n'
                          '- Analyzing projects\n'
                          '- Detecting risks\n'
                          '- Generating reports\n'
                          '- Showing map locations\n'
                          '- Estimating budgets\n'
                          '- Listing alerts'
            }
    
    except Exception as e:
        logger.error(f"❌ Error executing query: {e}")
        error = str(e)
        result = {'error': error}
    
    # Build response
    response = {
        'query_id': query_id,
        'query': query_text,
        'intent': intent.value,
        'confidence': round(confidence, 2),
        'entities': entities,
        'result': result,
        'success': error is None,
        'timestamp': datetime.utcnow().isoformat()
    }
    
    if error:
        response['error'] = error
    
    logger.info(f"✅ Query processed: {intent.value} (confidence: {confidence:.2f})")
    
    return response


# ============================================================================
# Intent Handlers
# ============================================================================

async def handle_analyze_project(
    project_id: Optional[str],
    entities: Dict[str, Any]
) -> Dict[str, Any]:
    """Handle project analysis request"""
    if not project_id:
        return {'error': 'Project ID required for analysis'}
    
    if not POOL_AVAILABLE:
        return {'error': 'Database not available'}
    
    # Get project details
    project = await db_pool.fetchrow("""
        SELECT 
            id,
            name,
            ST_AsGeoJSON(geometry) as geometry,
            created_at
        FROM projects
        WHERE id = $1
    """, project_id)
    
    if not project:
        return {'error': f'Project not found: {project_id}'}
    
    # Get risk summary
    risk_summary = await db_pool.fetchrow("""
        SELECT 
            highest_risk_score,
            highest_risk_category,
            average_confidence
        FROM project_risk_summary
        WHERE project_id = $1
    """, project_id)
    
    # Get alert count
    alert_count = await db_pool.fetchval("""
        SELECT COUNT(*)
        FROM early_warning_alerts
        WHERE project_id = $1
        AND resolved_at IS NULL
    """, project_id)
    
    # Get anomaly count
    anomaly_count = await db_pool.fetchval("""
        SELECT COUNT(*)
        FROM spatial_anomalies
        WHERE project_id = $1
    """, project_id)
    
    return {
        'project': {
            'id': str(project['id']),
            'name': project['name'],
            'geometry': json.loads(project['geometry']) if project['geometry'] else None,
        },
        'risk_summary': {
            'highest_risk_score': float(risk_summary['highest_risk_score']) if risk_summary else 0,
            'risk_category': risk_summary['highest_risk_category'] if risk_summary else 'UNKNOWN',
            'confidence': float(risk_summary['average_confidence']) if risk_summary else 0,
        },
        'active_alerts': alert_count or 0,
        'detected_anomalies': anomaly_count or 0,
        'analysis_summary': generate_analysis_summary(risk_summary, alert_count, anomaly_count)
    }


async def handle_detect_risks(
    project_id: Optional[str],
    entities: Dict[str, Any]
) -> Dict[str, Any]:
    """Handle risk detection request"""
    if not project_id:
        return {'error': 'Project ID required for risk detection'}
    
    if not POOL_AVAILABLE:
        return {'error': 'Database not available'}
    
    # Get risk summary
    risks = await db_pool.fetch("""
        SELECT 
            highest_risk_score,
            highest_risk_category,
            average_confidence,
            risk_details
        FROM project_risk_summary
        WHERE project_id = $1
    """, project_id)
    
    # Get spatial anomalies
    anomalies = await db_pool.fetch("""
        SELECT 
            anomaly_type,
            severity,
            confidence,
            description
        FROM spatial_anomalies
        WHERE project_id = $1
        ORDER BY severity DESC, confidence DESC
        LIMIT 10
    """, project_id)
    
    return {
        'project_id': project_id,
        'risks_detected': len(risks) > 0,
        'risk_summary': {
            'highest_score': float(risks[0]['highest_risk_score']) if risks else 0,
            'category': risks[0]['highest_risk_category'] if risks else 'NONE',
            'confidence': float(risks[0]['average_confidence']) if risks else 0,
        } if risks else None,
        'anomalies': [
            {
                'type': a['anomaly_type'],
                'severity': a['severity'],
                'confidence': float(a['confidence']),
                'description': a['description']
            }
            for a in anomalies
        ],
        'recommendation': generate_risk_recommendation(risks, anomalies)
    }


async def handle_generate_report(
    project_id: Optional[str],
    entities: Dict[str, Any]
) -> Dict[str, Any]:
    """Handle report generation request"""
    if not project_id:
        return {'error': 'Project ID required for report generation'}
    
    # Generate executive summary if available
    if EXECUTIVE_SUMMARY_AVAILABLE:
        try:
            summary = await generate_executive_summary(project_id)
            return {
                'report_type': 'executive_summary',
                'project_id': project_id,
                'summary': summary,
                'format': 'json',
                'generated_at': datetime.utcnow().isoformat()
            }
        except Exception as e:
            logger.warning(f"Could not generate executive summary: {e}")
    
    # Fallback: basic report
    return await handle_analyze_project(project_id, entities)


async def handle_show_map_location(
    project_id: Optional[str],
    entities: Dict[str, Any]
) -> Dict[str, Any]:
    """Handle map location request"""
    if not project_id:
        return {'error': 'Project ID required for map location'}
    
    if not POOL_AVAILABLE:
        return {'error': 'Database not available'}
    
    # Get project geometry
    project = await db_pool.fetchrow("""
        SELECT 
            id,
            name,
            ST_AsGeoJSON(geometry) as geometry,
            ST_X(ST_Centroid(geometry)) as center_lon,
            ST_Y(ST_Centroid(geometry)) as center_lat
        FROM projects
        WHERE id = $1
    """, project_id)
    
    if not project:
        return {'error': f'Project not found: {project_id}'}
    
    return {
        'project_id': str(project['id']),
        'project_name': project['name'],
        'geometry': json.loads(project['geometry']) if project['geometry'] else None,
        'map_center': {
            'longitude': float(project['center_lon']),
            'latitude': float(project['center_lat'])
        },
        'zoom_level': 14,
        'map_instructions': 'Center map on these coordinates and display project geometry'
    }


async def handle_estimate_budget(
    project_id: Optional[str],
    entities: Dict[str, Any]
) -> Dict[str, Any]:
    """Handle budget estimation request"""
    if not project_id:
        return {'error': 'Project ID required for budget estimation'}
    
    if not EARLY_WARNING_AVAILABLE:
        return {'error': 'Early warning engine not available'}
    
    # Get alerts with budget estimates
    alerts = await db_pool.fetch("""
        SELECT 
            warning_type,
            severity,
            estimated_budget_min,
            estimated_budget_median,
            estimated_budget_max
        FROM early_warning_alerts
        WHERE project_id = $1
        AND resolved_at IS NULL
    """, project_id)
    
    if not alerts:
        return {
            'project_id': project_id,
            'message': 'No budget estimates available. Generate early warnings first.',
            'estimated_cost': None
        }
    
    # Aggregate budgets
    total_min = sum(float(a['estimated_budget_min']) for a in alerts if a['estimated_budget_min'])
    total_median = sum(float(a['estimated_budget_median']) for a in alerts if a['estimated_budget_median'])
    total_max = sum(float(a['estimated_budget_max']) for a in alerts if a['estimated_budget_max'])
    
    return {
        'project_id': project_id,
        'total_alerts': len(alerts),
        'estimated_cost': {
            'min': round(total_min, 2),
            'median': round(total_median, 2),
            'max': round(total_max, 2),
            'currency': 'USD'
        },
        'breakdown_by_severity': aggregate_by_severity(alerts),
        'recommendation': 'Budget estimates based on early warning alerts'
    }


async def handle_list_alerts(
    project_id: Optional[str],
    entities: Dict[str, Any]
) -> Dict[str, Any]:
    """Handle alert listing request"""
    if not POOL_AVAILABLE:
        return {'error': 'Database not available'}
    
    # Build query
    query = """
        SELECT 
            alert_id,
            project_id,
            warning_type,
            severity,
            confidence_score,
            estimated_time_to_impact,
            created_at
        FROM early_warning_alerts
        WHERE resolved_at IS NULL
    """
    
    params = []
    if project_id:
        query += " AND project_id = $1"
        params.append(project_id)
    
    if 'severity' in entities:
        severity = entities['severity'].upper()
        if project_id:
            query += f" AND severity = ${len(params) + 1}"
        else:
            query += f" WHERE severity = ${len(params) + 1}"
        params.append(severity)
    
    query += " ORDER BY severity DESC, created_at DESC LIMIT 20"
    
    alerts = await db_pool.fetch(query, *params)
    
    return {
        'project_id': project_id,
        'total_alerts': len(alerts),
        'alerts': [
            {
                'alert_id': str(a['alert_id']),
                'warning_type': a['warning_type'],
                'severity': a['severity'],
                'confidence': float(a['confidence_score']),
                'time_to_impact': a['estimated_time_to_impact'],
                'created_at': a['created_at'].isoformat()
            }
            for a in alerts
        ]
    }


async def handle_get_decisions(
    project_id: Optional[str],
    entities: Dict[str, Any]
) -> Dict[str, Any]:
    """Handle decision options request"""
    if not project_id:
        return {'error': 'Project ID required for decision options'}
    
    if not DECISION_ENGINE_AVAILABLE:
        return {'error': 'Decision engine not available'}
    
    try:
        decisions = await generate_decision_options(project_id)
        return decisions
    except Exception as e:
        logger.error(f"Error generating decisions: {e}")
        return {'error': f'Could not generate decision options: {str(e)}'}


async def handle_run_simulation(
    project_id: Optional[str],
    entities: Dict[str, Any]
) -> Dict[str, Any]:
    """Handle simulation request"""
    if not project_id:
        return {'error': 'Project ID required for simulation'}
    
    # Get existing simulations
    simulations = await db_pool.fetch("""
        SELECT 
            simulation_type,
            projected_risk_score,
            risk_reduction_percentage,
            created_at
        FROM project_simulations
        WHERE project_id = $1
        ORDER BY created_at DESC
        LIMIT 5
    """, project_id)
    
    return {
        'project_id': project_id,
        'simulations': [
            {
                'type': s['simulation_type'],
                'projected_risk': float(s['projected_risk_score']) if s['projected_risk_score'] else None,
                'risk_reduction': float(s['risk_reduction_percentage']) if s['risk_reduction_percentage'] else None,
                'created_at': s['created_at'].isoformat()
            }
            for s in simulations
        ],
        'message': 'Showing existing simulations. To run new simulation, use the simulation API endpoint.'
    }


async def handle_get_status(
    project_id: Optional[str],
    entities: Dict[str, Any]
) -> Dict[str, Any]:
    """Handle project status request"""
    if not project_id:
        return {'error': 'Project ID required for status check'}
    
    # Reuse analyze_project logic
    return await handle_analyze_project(project_id, entities)


# ============================================================================
# Helper Functions
# ============================================================================

def generate_analysis_summary(risk_summary, alert_count, anomaly_count) -> str:
    """Generate human-readable analysis summary"""
    if not risk_summary:
        return "No risk data available for this project."
    
    risk_score = float(risk_summary['highest_risk_score']) if risk_summary else 0
    
    if risk_score >= 80:
        risk_level = "critical risk level"
    elif risk_score >= 60:
        risk_level = "high risk level"
    elif risk_score >= 40:
        risk_level = "moderate risk level"
    else:
        risk_level = "low risk level"
    
    summary = f"Project shows {risk_level} (score: {risk_score:.1f}). "
    
    if alert_count > 0:
        summary += f"{alert_count} active alert(s) require attention. "
    
    if anomaly_count > 0:
        summary += f"{anomaly_count} spatial anomalies detected. "
    
    return summary


def generate_risk_recommendation(risks, anomalies) -> str:
    """Generate risk-based recommendation"""
    if not risks and not anomalies:
        return "No immediate risks detected. Continue routine monitoring."
    
    if risks and float(risks[0]['highest_risk_score']) >= 80:
        return "URGENT: Critical risks detected. Immediate inspection and intervention recommended."
    elif risks and float(risks[0]['highest_risk_score']) >= 60:
        return "High risks identified. Schedule detailed assessment within 30 days."
    else:
        return "Moderate risks present. Monitor situation and plan preventive maintenance."


def aggregate_by_severity(alerts) -> Dict[str, Dict[str, float]]:
    """Aggregate budget estimates by severity"""
    by_severity = {}
    
    for alert in alerts:
        severity = alert['severity']
        if severity not in by_severity:
            by_severity[severity] = {'min': 0, 'median': 0, 'max': 0, 'count': 0}
        
        by_severity[severity]['min'] += float(alert['estimated_budget_min'] or 0)
        by_severity[severity]['median'] += float(alert['estimated_budget_median'] or 0)
        by_severity[severity]['max'] += float(alert['estimated_budget_max'] or 0)
        by_severity[severity]['count'] += 1
    
    return by_severity


async def log_query(
    user_id: Optional[str],
    query_text: str,
    intent: str,
    confidence: float,
    project_id: Optional[str]
) -> str:
    """
    Log conversational query to database.
    
    Returns:
        Query ID (UUID)
    """
    if not POOL_AVAILABLE:
        return "no-db-" + str(hash(query_text))[:8]
    
    try:
        query_id = await db_pool.fetchval("""
            INSERT INTO conversational_queries (
                user_id,
                query_text,
                intent_detected,
                confidence,
                project_id,
                created_at
            ) VALUES ($1, $2, $3, $4, $5, NOW())
            RETURNING query_id
        """, user_id, query_text, intent, confidence, project_id)
        
        return str(query_id)
    except Exception as e:
        logger.warning(f"Could not log query: {e}")
        return "error-" + str(hash(query_text))[:8]


# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'execute_query',
    'detect_intent',
    'QueryIntent',
]
