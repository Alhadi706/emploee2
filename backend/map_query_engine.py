#!/usr/bin/env python3
"""
Map Query Engine
Processes natural language queries for map interactions and spatial analysis

Phase 13: Intelligent GIS Assistant Engine
"""

import re
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import psycopg2
from psycopg2.extras import RealDictCursor

# Database configuration
DB_CONFIG = {
    'host': 'postgres',
    'port': 5432,
    'database': 'digital_employees',
    'user': 'digital',
    'password': 'DigitalPass2026!'
}

# Query intent patterns
INTENT_PATTERNS = {
    'show_objects_in_zone': {
        'patterns': [
            r'show\s+(\w+)\s+in\s+(\w+(?:\s+\w+)?)\s+(?:zones?|areas?)',
            r'find\s+(\w+)\s+in\s+(\w+(?:\s+\w+)?)\s+(?:zones?|areas?)',
            r'list\s+(\w+)\s+in\s+(\w+(?:\s+\w+)?)\s+(?:zones?|areas?)',
        ],
        'entities': ['object_type', 'zone_type'],
        'operation': 'intersect',
        'action': 'highlight'
    },
    'show_nearby': {
        'patterns': [
            r'(?:show|find)\s+(\w+)\s+near\s+(.+)',
            r'(\w+)\s+within\s+(\d+)\s*(?:meters?|m)\s+of\s+(.+)',
        ],
        'entities': ['object_type', 'reference_location', 'distance'],
        'operation': 'buffer',
        'action': 'highlight'
    },
    'overlapping_objects': {
        'patterns': [
            r'(?:show|find)\s+overlapping\s+(\w+)',
            r'(?:show|find)\s+(\w+)\s+(?:that\s+)?overlaps?',
            r'(\w+)\s+conflicts?',
        ],
        'entities': ['object_type'],
        'operation': 'intersect',
        'action': 'highlight'
    },
    'high_risk_objects': {
        'patterns': [
            r'(show|find)\s+high[\s-]risk\s+(\w+)',
            r'(\w+)\s+(?:at|in)\s+high[\s-]risk',
            r'(\w+)\s+(?:with|having)\s+high\s+risk',
        ],
        'entities': ['object_type'],
        'operation': 'filter',
        'action': 'highlight'
    },
    'objects_requiring_maintenance': {
        'patterns': [
            r'(?:show|find)\s+(\w+)\s+(?:that\s+)?(?:require|need)\s+maintenance',
            r'(\w+)\s+(?:to\s+)?(?:maintain|repair|fix)',
        ],
        'entities': ['object_type'],
        'operation': 'filter',
        'action': 'highlight'
    },
    'zoom_to_object': {
        'patterns': [
            r'zoom\s+(?:to|on)\s+(?:the\s+)?(.+)',
            r'show\s+me\s+(?:the\s+)?(.+)',
            r'focus\s+on\s+(?:the\s+)?(.+)',
        ],
        'entities': ['object_name'],
        'operation': 'locate',
        'action': 'zoom_to'
    },
    'center_on_location': {
        'patterns': [
            r'(?:go|move|navigate)\s+to\s+(.+)',
            r'center\s+(?:on|at)\s+(.+)',
        ],
        'entities': ['location'],
        'operation': 'geocode',
        'action': 'center_on'
    },
    'objects_in_district': {
        'patterns': [
            r'(?:show|find|list)\s+(\w+)\s+in\s+(.+?)(?:\s+district)?$',
        ],
        'entities': ['object_type', 'district'],
        'operation': 'filter',
        'action': 'highlight'
    },
    'count_objects': {
        'patterns': [
            r'(?:how\s+many|count)\s+(\w+)',
            r'(?:number\s+of)\s+(\w+)',
        ],
        'entities': ['object_type'],
        'operation': 'count',
        'action': 'show_summary'
    },
    'infrastructure_near': {
        'patterns': [
            r'what\s+(?:infrastructure|assets?)\s+(?:is|are)\s+near\s+(.+)',
            r'infrastructure\s+around\s+(.+)',
        ],
        'entities': ['location'],
        'operation': 'buffer',
        'action': 'highlight'
    }
}

# Object type aliases
OBJECT_TYPE_ALIASES = {
    'schools': ['school', 'schools', 'education', 'educational'],
    'roads': ['road', 'roads', 'street', 'streets', 'highway', 'highways'],
    'buildings': ['building', 'buildings', 'structure', 'structures'],
    'projects': ['project', 'projects'],
    'assets': ['asset', 'assets', 'infrastructure'],
    'pipelines': ['pipeline', 'pipelines', 'pipe', 'pipes'],
    'facilities': ['facility', 'facilities']
}

# Risk keywords
RISK_KEYWORDS = {
    'high': ['high', 'critical', 'severe', 'urgent'],
    'medium': ['medium', 'moderate'],
    'low': ['low', 'minor']
}


def normalize_object_type(raw_type: str) -> str:
    """
    Normalize object type from user query to standard type
    """
    raw_lower = raw_type.lower()
    
    for standard_type, aliases in OBJECT_TYPE_ALIASES.items():
        if raw_lower in aliases:
            return standard_type
    
    return raw_type


def parse_natural_language_query(query_text: str) -> Dict[str, Any]:
    """
    Parse natural language query and extract intent and entities
    
    Returns:
        {
            'intent': str,
            'entities': Dict[str, Any],
            'confidence': float,
            'spatial_operation': str,
            'map_action': str
        }
    """
    query_lower = query_text.lower().strip()
    
    best_match = None
    best_confidence = 0.0
    best_entities = {}
    best_intent = None
    
    for intent_name, intent_config in INTENT_PATTERNS.items():
        for pattern in intent_config['patterns']:
            match = re.search(pattern, query_lower, re.IGNORECASE)
            if match:
                confidence = 0.8  # Base confidence for pattern match
                entities = {}
                
                # Extract entities
                groups = match.groups()
                entity_keys = intent_config['entities']
                
                for i, group in enumerate(groups):
                    if i < len(entity_keys):
                        key = entity_keys[i]
                        value = group.strip()
                        
                        # Normalize object types
                        if key == 'object_type':
                            value = normalize_object_type(value)
                        
                        entities[key] = value
                
                confidence += len(entities) * 0.05  # Boost for each entity
                
                if confidence > best_confidence:
                    best_confidence = confidence
                    best_match = intent_config
                    best_intent = intent_name
                    best_entities = entities
    
    if best_match:
        return {
            'intent': best_intent,
            'entities': best_entities,
            'confidence': min(best_confidence, 1.0),
            'spatial_operation': best_match['operation'],
            'map_action': best_match['action'],
            'query_understood': True
        }
    else:
        return {
            'intent': 'unknown',
            'entities': {},
            'confidence': 0.0,
            'spatial_operation': None,
            'map_action': None,
            'query_understood': False
        }


def execute_spatial_query(parsed_query: Dict[str, Any], project_id: str) -> Dict[str, Any]:
    """
    Execute spatial query based on parsed intent
    
    Returns result with:
        - features: List of matching features
        - count: Number of results
        - bounds: Bounding box for map zoom
        - summary: Text summary of results
    """
    intent = parsed_query['intent']
    entities = parsed_query['entities']
    
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        result = {
            'features': [],
            'count': 0,
            'bounds': None,
            'summary': '',
            'map_action': parsed_query['map_action']
        }
        
        # Handle different query intents
        if intent == 'show_objects_in_zone':
            result = handle_objects_in_zone(cur, project_id, entities)
        
        elif intent == 'high_risk_objects':
            result = handle_high_risk_objects(cur, project_id, entities)
        
        elif intent == 'objects_requiring_maintenance':
            result = handle_maintenance_objects(cur, project_id, entities)
        
        elif intent == 'overlapping_objects':
            result = handle_overlapping_objects(cur, project_id, entities)
        
        elif intent == 'zoom_to_object':
            result = handle_zoom_to_object(cur, project_id, entities)
        
        elif intent == 'count_objects':
            result = handle_count_objects(cur, project_id, entities)
        
        elif intent == 'objects_in_district':
            result = handle_objects_in_district(cur, project_id, entities)
        
        elif intent == 'infrastructure_near':
            result = handle_infrastructure_near(cur, project_id, entities)
        
        else:
            result['summary'] = "I couldn't understand that query. Try queries like 'show schools in flood risk zones' or 'find high-risk assets'."
        
        cur.close()
        conn.close()
        
        return result
        
    except Exception as e:
        return {
            'features': [],
            'count': 0,
            'bounds': None,
            'summary': f'Error executing query: {str(e)}',
            'map_action': None,
            'error': str(e)
        }


def handle_objects_in_zone(cur, project_id: str, entities: Dict) -> Dict[str, Any]:
    """
    Handle queries like "show schools in flood risk zones"
    """
    object_type = entities.get('object_type', '')
    zone_type = entities.get('zone_type', 'risk')
    
    # Query spatial conflicts/analysis for the project
    cur.execute("""
        SELECT 
            c.conflict_type,
            c.description,
            c.risk_level,
            ST_AsGeoJSON(c.conflict_geometry) as geometry
        FROM project_spatial_conflicts c
        WHERE c.project_id = %s
        AND c.conflict_type LIKE %s
        ORDER BY 
            CASE c.risk_level
                WHEN 'CRITICAL' THEN 1
                WHEN 'HIGH' THEN 2
                WHEN 'MEDIUM' THEN 3
                ELSE 4
            END
        LIMIT 50;
    """, (project_id, f'%{zone_type}%'))
    
    conflicts = cur.fetchall()
    
    return {
        'features': [dict(c) for c in conflicts],
        'count': len(conflicts),
        'bounds': None,
        'summary': f'Found {len(conflicts)} {object_type} in {zone_type} zones',
        'map_action': 'highlight'
    }


def handle_high_risk_objects(cur, project_id: str, entities: Dict) -> Dict[str, Any]:
    """
    Handle queries like "show high-risk schools"
    """
    object_type = entities.get('object_type', 'objects')
    
    # Query high-risk spatial conflicts
    cur.execute("""
        SELECT 
            c.conflict_type,
            c.conflicting_object_name,
            c.description,
            c.risk_level,
            c.confidence_score,
            c.suggested_action,
            ST_AsGeoJSON(c.conflict_geometry) as geometry
        FROM project_spatial_conflicts c
        WHERE c.project_id = %s
        AND c.risk_level IN ('CRITICAL', 'HIGH')
        ORDER BY 
            CASE c.risk_level
                WHEN 'CRITICAL' THEN 1
                WHEN 'HIGH' THEN 2
                ELSE 3
            END DESC
        LIMIT 50;
    """, (project_id,))
    
    conflicts = cur.fetchall()
    
    critical_count = sum(1 for c in conflicts if c['risk_level'] == 'CRITICAL')
    high_count = sum(1 for c in conflicts if c['risk_level'] == 'HIGH')
    
    summary = f'Found {len(conflicts)} high-risk {object_type}'
    if critical_count > 0:
        summary += f' ({critical_count} critical, {high_count} high)'
    
    return {
        'features': [dict(c) for c in conflicts],
        'count': len(conflicts),
        'bounds': None,
        'summary': summary,
        'map_action': 'highlight'
    }


def handle_maintenance_objects(cur, project_id: str, entities: Dict) -> Dict[str, Any]:
    """
    Handle queries like "show assets that require maintenance"
    """
    object_type = entities.get('object_type', 'assets')
    
    # Look for maintenance-related conflicts
    cur.execute("""
        SELECT 
            c.conflict_type,
            c.conflicting_object_name,
            c.description,
            c.risk_level,
            c.suggested_action,
            ST_AsGeoJSON(c.conflict_geometry) as geometry
        FROM project_spatial_conflicts c
        WHERE c.project_id = %s
        AND (
            c.suggested_action LIKE '%maintenance%'
            OR c.description LIKE '%maintenance%'
            OR c.conflict_type LIKE '%condition%'
        )
        ORDER BY 
            CASE c.risk_level
                WHEN 'CRITICAL' THEN 1
                WHEN 'HIGH' THEN 2
                WHEN 'MEDIUM' THEN 3
                ELSE 4
            END
        LIMIT 50;
    """, (project_id,))
    
    results = cur.fetchall()
    
    return {
        'features': [dict(r) for r in results],
        'count': len(results),
        'bounds': None,
        'summary': f'Found {len(results)} {object_type} requiring maintenance',
        'map_action': 'highlight'
    }


def handle_overlapping_objects(cur, project_id: str, entities: Dict) -> Dict[str, Any]:
    """
    Handle queries like "show overlapping projects"
    """
    object_type = entities.get('object_type', 'projects')
    
    # Query project overlaps
    cur.execute("""
        SELECT 
            c.conflict_type,
            c.conflicting_object_name,
            c.description,
            c.risk_level,
            c.overlap_area_sqm,
            ST_AsGeoJSON(c.conflict_geometry) as geometry
        FROM project_spatial_conflicts c
        WHERE c.project_id = %s
        AND c.conflict_type LIKE '%overlap%'
        ORDER BY c.overlap_area_sqm DESC NULLS LAST
        LIMIT 50;
    """, (project_id,))
    
    overlaps = cur.fetchall()
    
    total_area = sum(o.get('overlap_area_sqm', 0) or 0 for o in overlaps)
    
    return {
        'features': [dict(o) for o in overlaps],
        'count': len(overlaps),
        'bounds': None,
        'summary': f'Found {len(overlaps)} overlapping {object_type} (total overlap: {total_area:.1f} sqm)',
        'map_action': 'highlight'
    }


def handle_zoom_to_object(cur, project_id: str, entities: Dict) -> Dict[str, Any]:
    """
    Handle queries like "zoom to Central Primary School"
    """
    object_name = entities.get('object_name', '')
    
    # Search in conflicts first
    cur.execute("""
        SELECT 
            c.conflicting_object_name as name,
            c.description,
            ST_AsGeoJSON(c.conflict_geometry) as geometry,
            ST_Extent(c.conflict_geometry) as bounds
        FROM project_spatial_conflicts c
        WHERE c.project_id = %s
        AND c.conflicting_object_name ILIKE %s
        LIMIT 1;
    """, (project_id, f'%{object_name}%'))
    
    result = cur.fetchone()
    
    if result:
        return {
            'features': [dict(result)],
            'count': 1,
            'bounds': result['bounds'] if result['bounds'] else None,
            'summary': f'Zoomed to {result["name"]}',
            'map_action': 'zoom_to',
            'target': {
                'name': result['name'],
                'description': result['description']
            }
        }
    else:
        return {
            'features': [],
            'count': 0,
            'bounds': None,
            'summary': f'Could not find "{object_name}"',
            'map_action': None
        }


def handle_count_objects(cur, project_id: str, entities: Dict) -> Dict[str, Any]:
    """
    Handle queries like "how many schools"
    """
    object_type = entities.get('object_type', 'objects')
    
    # Count from uploaded datasets
    cur.execute("""
        SELECT 
            dataset_type,
            SUM(total_features) as total
        FROM uploaded_datasets
        WHERE project_id = %s
        AND dataset_type = %s
        GROUP BY dataset_type;
    """, (project_id, object_type))
    
    result = cur.fetchone()
    
    if result:
        count = result['total']
        return {
            'features': [],
            'count': count,
            'bounds': None,
            'summary': f'There are {count} {object_type} in this project',
            'map_action': 'show_summary'
        }
    else:
        # Fallback: count conflicts
        cur.execute("""
            SELECT COUNT(*) as count
            FROM project_spatial_conflicts
            WHERE project_id = %s;
        """, (project_id,))
        
        count = cur.fetchone()['count']
        return {
            'features': [],
            'count': count,
            'bounds': None,
            'summary': f'Found {count} spatial features in this project',
            'map_action': 'show_summary'
        }


def handle_objects_in_district(cur, project_id: str, entities: Dict) -> Dict[str, Any]:
    """
    Handle queries like "show schools in Tripoli"
    """
    object_type = entities.get('object_type', 'objects')
    district = entities.get('district', '')
    
    # This would require district boundaries in the database
    # For now, return a simulated result
    return {
        'features': [],
        'count': 0,
        'bounds': None,
        'summary': f'Searching for {object_type} in {district} district (district boundaries not available)',
        'map_action': 'show_summary'
    }


def handle_infrastructure_near(cur, project_id: str, entities: Dict) -> Dict[str, Any]:
    """
    Handle queries like "what infrastructure is near this location"
    """
    location = entities.get('location', '')
    
    # Query infrastructure conflicts within proximity
    cur.execute("""
        SELECT 
            c.conflict_type,
            c.conflicting_object_name,
            c.description,
            c.distance_meters,
            ST_AsGeoJSON(c.conflict_geometry) as geometry
        FROM project_spatial_conflicts c
        WHERE c.project_id = %s
        AND c.conflict_type = 'infrastructure_conflict'
        ORDER BY c.distance_meters ASC NULLS LAST
        LIMIT 50;
    """, (project_id,))
    
    infrastructure = cur.fetchall()
    
    return {
        'features': [dict(i) for i in infrastructure],
        'count': len(infrastructure),
        'bounds': None,
        'summary': f'Found {len(infrastructure)} infrastructure assets nearby',
        'map_action': 'highlight'
    }


def generate_response_summary(parsed_query: Dict, result: Dict) -> str:
    """
    Generate human-readable summary of query results
    """
    if result.get('summary'):
        return result['summary']
    
    count = result.get('count', 0)
    intent = parsed_query.get('intent', '')
    
    if count == 0:
        return "No results found for your query."
    elif count == 1:
        return f"Found 1 matching result."
    else:
        return f"Found {count} matching results."


if __name__ == "__main__":
    # Test queries
    test_queries = [
        "Show schools in flood risk zones",
        "Find high-risk assets",
        "Show assets that require maintenance",
        "Find overlapping projects",
        "Zoom to Central Primary School",
        "How many schools",
        "What infrastructure is near this location"
    ]
    
    print("="*80)
    print("Map Query Engine - Test")
    print("="*80)
    
    for query in test_queries:
        print(f"\nQuery: {query}")
        parsed = parse_natural_language_query(query)
        print(f"  Intent: {parsed['intent']}")
        print(f"  Confidence: {parsed['confidence']:.2f}")
        print(f"  Entities: {parsed['entities']}")
        print(f"  Operation: {parsed['spatial_operation']}")
        print(f"  Action: {parsed['map_action']}")
