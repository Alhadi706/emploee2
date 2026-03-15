#!/usr/bin/env python3
"""
Dataset Understanding Engine
Automatically analyzes uploaded spatial datasets and infers their purpose, structure, and characteristics

Phase 13: Intelligent GIS Assistant Engine
"""

import json
import re
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import math

# Dataset type patterns and keywords
DATASET_TYPE_PATTERNS = {
    'schools': {
        'keywords': ['school', 'education', 'مدرسة', 'تعليم', 'university', 'college', 'academy'],
        'attributes': ['name', 'students', 'capacity', 'grade', 'type', 'condition'],
        'category': 'education',
        'icon': 'school',
        'color': '#FFA500'
    },
    'roads': {
        'keywords': ['road', 'street', 'highway', 'طريق', 'شارع', 'route', 'path', 'lane'],
        'attributes': ['length', 'width', 'surface', 'lanes', 'speed', 'condition'],
        'category': 'transportation',
        'icon': 'road',
        'color': '#808080'
    },
    'water_network': {
        'keywords': ['water', 'pipe', 'مياه', 'أنبوب', 'pipeline', 'network', 'supply', 'distribution'],
        'attributes': ['diameter', 'material', 'pressure', 'capacity', 'age'],
        'category': 'utilities',
        'icon': 'water',
        'color': '#0066CC'
    },
    'buildings': {
        'keywords': ['building', 'مبنى', 'structure', 'facility', 'construction', 'property'],
        'attributes': ['height', 'floors', 'area', 'usage', 'condition', 'age'],
        'category': 'infrastructure',
        'icon': 'building',
        'color': '#8B4513'
    },
    'parcels': {
        'keywords': ['parcel', 'plot', 'land', 'قطعة', 'أرض', 'property', 'lot'],
        'attributes': ['area', 'owner', 'zone', 'usage', 'value'],
        'category': 'cadastral',
        'icon': 'square',
        'color': '#90EE90'
    },
    'health_facilities': {
        'keywords': ['hospital', 'clinic', 'health', 'مستشفى', 'عيادة', 'medical', 'pharmacy'],
        'attributes': ['name', 'capacity', 'beds', 'services', 'type'],
        'category': 'health',
        'icon': 'hospital',
        'color': '#DC143C'
    },
    'power_network': {
        'keywords': ['power', 'electric', 'كهرباء', 'grid', 'substation', 'transformer'],
        'attributes': ['voltage', 'capacity', 'type', 'condition'],
        'category': 'utilities',
        'icon': 'bolt',
        'color': '#FFD700'
    },
    'gas_network': {
        'keywords': ['gas', 'غاز', 'fuel', 'pipeline'],
        'attributes': ['diameter', 'pressure', 'material', 'capacity'],
        'category': 'utilities',
        'icon': 'fire',
        'color': '#FF6347'
    },
    'sewage': {
        'keywords': ['sewer', 'صرف', 'wastewater', 'drainage', 'sewage'],
        'attributes': ['diameter', 'depth', 'capacity', 'material'],
        'category': 'utilities',
        'icon': 'water-drop',
        'color': '#8B4513'
    },
    'bridges': {
        'keywords': ['bridge', 'جسر', 'overpass', 'crossing'],
        'attributes': ['length', 'width', 'capacity', 'condition', 'type'],
        'category': 'transportation',
        'icon': 'bridge',
        'color': '#696969'
    }
}


def detect_dataset_type(dataset_name: str, attributes: List[str]) -> Tuple[str, float, str]:
    """
    Automatically detect dataset type based on name and attributes
    
    Returns:
        (dataset_type, confidence_score, category)
    """
    dataset_name_lower = dataset_name.lower()
    attributes_lower = [attr.lower() for attr in attributes]
    
    best_match = None
    best_score = 0.0
    best_category = 'unknown'
    
    for dataset_type, patterns in DATASET_TYPE_PATTERNS.items():
        score = 0.0
        matches = 0
        
        # Check keywords in dataset name
        for keyword in patterns['keywords']:
            if keyword in dataset_name_lower:
                score += 0.4
                matches += 1
                break
        
        # Check attribute names
        for pattern_attr in patterns['attributes']:
            for actual_attr in attributes_lower:
                if pattern_attr in actual_attr or actual_attr in pattern_attr:
                    score += 0.1
                    matches += 1
                    break
        
        # Normalize score
        if matches > 0:
            confidence = min(score, 1.0)
            if confidence > best_score:
                best_score = confidence
                best_match = dataset_type
                best_category = patterns['category']
    
    if best_match is None:
        return 'unknown', 0.0, 'general'
    
    return best_match, best_score, best_category


def detect_geometry_type(features: List[Dict]) -> str:
    """
    Detect the primary geometry type from GeoJSON features
    """
    if not features:
        return 'Unknown'
    
    geometry_types = {}
    
    for feature in features[:100]:  # Sample first 100 features
        if 'geometry' in feature and feature['geometry']:
            geom_type = feature['geometry'].get('type', 'Unknown')
            geometry_types[geom_type] = geometry_types.get(geom_type, 0) + 1
    
    if not geometry_types:
        return 'Unknown'
    
    # Return most common geometry type
    return max(geometry_types.items(), key=lambda x: x[1])[0]


def extract_attribute_metadata(features: List[Dict]) -> Dict[str, Any]:
    """
    Extract metadata about attributes from features
    
    Returns:
        {
            field_name: {
                'type': 'string'|'number'|'boolean',
                'sample_values': [values],
                'null_count': int,
                'unique_values': int
            }
        }
    """
    if not features:
        return {}
    
    attribute_info = {}
    sample_size = min(len(features), 100)
    
    # Collect attribute names
    for feature in features[:sample_size]:
        if 'properties' in feature:
            for key, value in feature['properties'].items():
                if key not in attribute_info:
                    attribute_info[key] = {
                        'type': None,
                        'sample_values': [],
                        'null_count': 0,
                        'unique_values': set()
                    }
                
                if value is None:
                    attribute_info[key]['null_count'] += 1
                else:
                    # Detect type
                    if isinstance(value, bool):
                        attr_type = 'boolean'
                    elif isinstance(value, (int, float)):
                        attr_type = 'number'
                    else:
                        attr_type = 'string'
                    
                    if attribute_info[key]['type'] is None:
                        attribute_info[key]['type'] = attr_type
                    
                    # Collect sample values
                    if len(attribute_info[key]['sample_values']) < 5:
                        attribute_info[key]['sample_values'].append(value)
                    
                    # Track unique values
                    if len(attribute_info[key]['unique_values']) < 1000:
                        attribute_info[key]['unique_values'].add(str(value))
    
    # Convert sets to counts
    for key in attribute_info:
        attribute_info[key]['unique_values'] = len(attribute_info[key]['unique_values'])
    
    return attribute_info


def calculate_spatial_extent(features: List[Dict]) -> Tuple[List[float], float, List[float]]:
    """
    Calculate bounding box, area, and center point from features
    
    Returns:
        (bbox [minx, miny, maxx, maxy], area_sqkm, center [lon, lat])
    """
    if not features:
        return None, 0.0, None
    
    all_coords = []
    
    for feature in features:
        if 'geometry' not in feature or not feature['geometry']:
            continue
        
        geom = feature['geometry']
        coords = extract_coordinates(geom)
        all_coords.extend(coords)
    
    if not all_coords:
        return None, 0.0, None
    
    # Calculate bounding box
    lons = [c[0] for c in all_coords]
    lats = [c[1] for c in all_coords]
    
    bbox = [min(lons), min(lats), max(lons), max(lats)]
    
    # Calculate center
    center = [(bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2]
    
    # Estimate area (rough approximation)
    width_deg = bbox[2] - bbox[0]
    height_deg = bbox[3] - bbox[1]
    
    # Convert to km (approximate at mid-latitude)
    mid_lat = (bbox[1] + bbox[3]) / 2
    width_km = width_deg * 111.32 * math.cos(math.radians(mid_lat))
    height_km = height_deg * 110.574
    
    area_sqkm = width_km * height_km
    
    return bbox, area_sqkm, center


def extract_coordinates(geometry: Dict) -> List[List[float]]:
    """
    Recursively extract all coordinates from a geometry
    """
    coords = []
    geom_type = geometry.get('type', '')
    geom_coords = geometry.get('coordinates', [])
    
    if geom_type == 'Point':
        coords.append(geom_coords)
    elif geom_type in ['LineString', 'MultiPoint']:
        coords.extend(geom_coords)
    elif geom_type in ['Polygon']:
        for ring in geom_coords:
            coords.extend(ring)
    elif geom_type in ['MultiLineString', 'MultiPolygon']:
        for part in geom_coords:
            if geom_type == 'MultiLineString':
                coords.extend(part)
            else:  # MultiPolygon
                for ring in part:
                    coords.extend(ring)
    elif geom_type == 'GeometryCollection':
        for geom in geometry.get('geometries', []):
            coords.extend(extract_coordinates(geom))
    
    return coords


def generate_symbology(dataset_type: str, geometry_type: str) -> Dict[str, Any]:
    """
    Generate appropriate symbology based on dataset type and geometry
    """
    default_symbology = {
        'type': 'simple',
        'style': {}
    }
    
    # Get type-specific defaults
    if dataset_type in DATASET_TYPE_PATTERNS:
        pattern = DATASET_TYPE_PATTERNS[dataset_type]
        default_symbology['style'] = {
            'color': pattern['color'],
            'icon': pattern['icon']
        }
    else:
        default_symbology['style'] = {
            'color': '#4169E1',
            'icon': 'circle'
        }
    
    # Adjust based on geometry type
    if geometry_type == 'Point':
        default_symbology['style'].update({
            'size': 10,
            'shape': 'circle'
        })
    elif geometry_type == 'LineString' or geometry_type == 'MultiLineString':
        default_symbology['style'].update({
            'weight': 3,
            'opacity': 0.8
        })
    elif geometry_type == 'Polygon' or geometry_type == 'MultiPolygon':
        default_symbology['style'].update({
            'fillOpacity': 0.4,
            'weight': 2,
            'opacity': 0.8
        })
    
    return default_symbology


def generate_dataset_purpose(dataset_type: str, dataset_name: str, total_features: int) -> str:
    """
    Generate human-readable description of dataset purpose
    """
    purposes = {
        'schools': f'Educational facilities dataset with {total_features} schools, including location and condition data',
        'roads': f'Transportation network dataset with {total_features} road segments and infrastructure details',
        'water_network': f'Water supply infrastructure dataset covering {total_features} pipeline segments',
        'buildings': f'Building inventory dataset containing {total_features} structures with condition assessments',
        'parcels': f'Land parcel dataset with {total_features} properties including ownership and zoning information',
        'health_facilities': f'Healthcare infrastructure dataset mapping {total_features} medical facilities',
        'power_network': f'Electrical grid dataset with {total_features} power infrastructure components',
        'gas_network': f'Gas distribution network dataset covering {total_features} pipeline segments',
        'sewage': f'Wastewater infrastructure dataset with {total_features} drainage components',
        'bridges': f'Bridge infrastructure dataset containing {total_features} crossing structures'
    }
    
    if dataset_type in purposes:
        return purposes[dataset_type]
    else:
        return f'Spatial dataset "{dataset_name}" containing {total_features} geographic features'


def extract_entity_examples(features: List[Dict], name_fields: List[str] = None) -> List[str]:
    """
    Extract sample entity names from features for reference
    """
    if name_fields is None:
        name_fields = ['name', 'Name', 'NAME', 'title', 'label', 'id', 'ID']
    
    examples = []
    
    for feature in features[:10]:  # First 10 features
        if 'properties' not in feature:
            continue
        
        for field in name_fields:
            if field in feature['properties'] and feature['properties'][field]:
                example = str(feature['properties'][field])
                if example and example not in examples:
                    examples.append(example)
                    break
        
        if len(examples) >= 5:
            break
    
    return examples


def analyze_geojson_dataset(geojson_data: Dict, dataset_name: str, filename: str) -> Dict[str, Any]:
    """
    Comprehensive analysis of a GeoJSON dataset
    
    Returns complete understanding of the dataset including:
    - Dataset type and category
    - Geometry characteristics
    - Attribute structure
    - Spatial coverage
    - Suggested visualization
    - Auto-detected purpose
    """
    features = geojson_data.get('features', [])
    total_features = len(features)
    
    # Extract attribute names
    attribute_names = []
    if features and 'properties' in features[0]:
        attribute_names = list(features[0]['properties'].keys())
    
    # Detect dataset type
    dataset_type, confidence, category = detect_dataset_type(dataset_name, attribute_names)
    
    # Detect geometry type
    geometry_type = detect_geometry_type(features)
    
    # Extract attribute metadata
    attribute_metadata = extract_attribute_metadata(features)
    
    # Calculate spatial extent
    bbox, area_sqkm, center = calculate_spatial_extent(features)
    
    # Generate symbology
    symbology = generate_symbology(dataset_type, geometry_type)
    
    # Generate purpose description
    purpose = generate_dataset_purpose(dataset_type, dataset_name, total_features)
    
    # Extract entity examples
    examples = extract_entity_examples(features)
    
    # Compile analysis results
    analysis = {
        'dataset_name': dataset_name,
        'original_filename': filename,
        'file_format': 'geojson',
        
        # Dataset characteristics
        'dataset_type': dataset_type,
        'geometry_type': geometry_type,
        'entity_category': category,
        'total_features': total_features,
        
        # Spatial coverage
        'spatial_extent': bbox,
        'coverage_area_sqkm': round(area_sqkm, 4) if area_sqkm else 0,
        'center_point': center,
        
        # Attributes
        'attribute_fields': attribute_metadata,
        'attribute_names': attribute_names,
        
        # Understanding results
        'auto_detected_purpose': purpose,
        'entity_examples': examples,
        'confidence_score': round(confidence, 4),
        
        # Visualization
        'symbology': symbology,
        
        # Status
        'processing_status': 'ready',
        'analyzed_at': datetime.now().isoformat()
    }
    
    return analysis


def suggest_relevant_layers(dataset_type: str, category: str) -> List[Dict[str, Any]]:
    """
    Suggest relevant layers based on dataset type and category
    
    Returns list of suggested layers with:
    - layer_name
    - layer_category
    - suggestion_reason
    - relevance_score
    """
    suggestions = []
    
    # Base suggestions for all datasets
    base_suggestions = [
        {
            'layer_name': 'Administrative Boundaries',
            'layer_category': 'reference',
            'suggestion_reason': 'Provides geographic context and district boundaries',
            'relevance_score': 0.7
        }
    ]
    
    # Type-specific suggestions
    type_specific = {
        'schools': [
            {
                'layer_name': 'Population Density',
                'layer_category': 'demographics',
                'suggestion_reason': 'Analyze school coverage relative to population distribution',
                'relevance_score': 0.95
            },
            {
                'layer_name': 'Flood Risk Zones',
                'layer_category': 'risk',
                'suggestion_reason': 'Identify schools in flood-prone areas requiring evacuation planning',
                'relevance_score': 0.85
            },
            {
                'layer_name': 'Road Network',
                'layer_category': 'transportation',
                'suggestion_reason': 'Assess accessibility and student transportation routes',
                'relevance_score': 0.80
            },
            {
                'layer_name': 'Subsidence Zones',
                'layer_category': 'risk',
                'suggestion_reason': 'Detect structural risks from ground movement',
                'relevance_score': 0.75
            }
        ],
        'roads': [
            {
                'layer_name': 'Traffic Volume',
                'layer_category': 'transportation',
                'suggestion_reason': 'Analyze road usage and capacity planning',
                'relevance_score': 0.90
            },
            {
                'layer_name': 'Accident Hotspots',
                'layer_category': 'safety',
                'suggestion_reason': 'Identify high-risk segments requiring safety improvements',
                'relevance_score': 0.85
            },
            {
                'layer_name': 'Subsidence Monitoring',
                'layer_category': 'risk',
                'suggestion_reason': 'Detect road damage from ground movement',
                'relevance_score': 0.80
            }
        ],
        'water_network': [
            {
                'layer_name': 'Leak Detection Points',
                'layer_category': 'maintenance',
                'suggestion_reason': 'Track water loss and maintenance priorities',
                'relevance_score': 0.95
            },
            {
                'layer_name': 'Soil Type',
                'layer_category': 'geological',
                'suggestion_reason': 'Assess corrosion risk and pipeline stability',
                'relevance_score': 0.85
            },
            {
                'layer_name': 'Population Density',
                'layer_category': 'demographics',
                'suggestion_reason': 'Evaluate service coverage and demand',
                'relevance_score': 0.80
            }
        ],
        'buildings': [
            {
                'layer_name': 'Seismic Risk Zones',
                'layer_category': 'risk',
                'suggestion_reason': 'Assess earthquake vulnerability of structures',
                'relevance_score': 0.90
            },
            {
                'layer_name': 'Flood Risk Zones',
                'layer_category': 'risk',
                'suggestion_reason': 'Identify buildings requiring flood protection',
                'relevance_score': 0.85
            },
            {
                'layer_name': 'Infrastructure Conflicts',
                'layer_category': 'planning',
                'suggestion_reason': 'Detect proximity to utilities and infrastructure',
                'relevance_score': 0.75
            }
        ],
        'health_facilities': [
            {
                'layer_name': 'Population Distribution',
                'layer_category': 'demographics',
                'suggestion_reason': 'Evaluate healthcare coverage and accessibility',
                'relevance_score': 0.95
            },
            {
                'layer_name': 'Emergency Vehicle Routes',
                'layer_category': 'transportation',
                'suggestion_reason': 'Plan ambulance and emergency response paths',
                'relevance_score': 0.90
            },
            {
                'layer_name': 'Disaster Risk Zones',
                'layer_category': 'risk',
                'suggestion_reason': 'Ensure facility safety and emergency preparedness',
                'relevance_score': 0.85
            }
        ]
    }
    
    # Category-based suggestions
    category_suggestions = {
        'education': type_specific.get('schools', []),
        'transportation': type_specific.get('roads', []),
        'utilities': [
            {
                'layer_name': 'Excavation History',
                'layer_category': 'maintenance',
                'suggestion_reason': 'Track infrastructure work and potential conflicts',
                'relevance_score': 0.85
            }
        ],
        'health': type_specific.get('health_facilities', [])
    }
    
    # Add type-specific suggestions
    if dataset_type in type_specific:
        suggestions.extend(type_specific[dataset_type])
    elif category in category_suggestions:
        suggestions.extend(category_suggestions[category])
    
    # Add base suggestions
    suggestions.extend(base_suggestions)
    
    return suggestions


def suggest_spatial_analyses(dataset_type: str, category: str, attribute_names: List[str]) -> List[Dict[str, Any]]:
    """
    Suggest relevant spatial analyses based on dataset characteristics
    
    Returns list of suggested analyses with:
    - analysis_type
    - analysis_name
    - analysis_description
    - expected_insights
    """
    suggestions = []
    
    # Type-specific analysis suggestions
    if dataset_type == 'schools':
        suggestions = [
            {
                'analysis_type': 'maintenance_priority',
                'analysis_name': 'Building Condition Assessment',
                'analysis_description': 'Rank schools by maintenance urgency based on condition scores and age',
                'expected_insights': 'Priority list of schools requiring immediate maintenance'
            },
            {
                'analysis_type': 'accessibility_analysis',
                'analysis_name': 'Student Access Analysis',
                'analysis_description': 'Evaluate accessibility via road network and walking distances',
                'expected_insights': 'Underserved areas and transportation gaps'
            },
            {
                'analysis_type': 'risk_assessment',
                'analysis_name': 'Multi-Hazard Risk Assessment',
                'analysis_description': 'Assess exposure to flood, subsidence, and other risks',
                'expected_insights': 'High-risk facilities requiring protective measures'
            },
            {
                'analysis_type': 'coverage_analysis',
                'analysis_name': 'Population Coverage Analysis',
                'analysis_description': 'Analyze service area coverage relative to student population',
                'expected_insights': 'Areas needing new schools or capacity expansion'
            }
        ]
    
    elif dataset_type == 'roads':
        suggestions = [
            {
                'analysis_type': 'condition_assessment',
                'analysis_name': 'Pavement Condition Analysis',
                'analysis_description': 'Evaluate road surface quality and maintenance needs',
                'expected_insights': 'Road segments requiring repair or reconstruction'
            },
            {
                'analysis_type': 'connectivity_analysis',
                'analysis_name': 'Network Connectivity Analysis',
                'analysis_description': 'Assess road network connectivity and redundancy',
                'expected_insights': 'Critical links and bottlenecks'
            },
            {
                'analysis_type': 'safety_analysis',
                'analysis_name': 'Road Safety Assessment',
                'analysis_description': 'Identify accident-prone segments and safety issues',
                'expected_insights': 'Priority locations for safety improvements'
            }
        ]
    
    elif dataset_type == 'water_network':
        suggestions = [
            {
                'analysis_type': 'leak_detection',
                'analysis_name': 'Water Loss Analysis',
                'analysis_description': 'Identify pipeline segments with suspected leaks',
                'expected_insights': 'Priority areas for leak repair and water conservation'
            },
            {
                'analysis_type': 'pressure_analysis',
                'analysis_name': 'Network Pressure Analysis',
                'analysis_description': 'Assess water pressure distribution across network',
                'expected_insights': 'Low-pressure zones requiring upgrades'
            },
            {
                'analysis_type': 'age_risk_analysis',
                'analysis_name': 'Pipeline Age Risk Assessment',
                'analysis_description': 'Evaluate failure risk based on pipeline age and material',
                'expected_insights': 'Pipeline segments at high risk of failure'
            }
        ]
    
    elif dataset_type == 'buildings':
        suggestions = [
            {
                'analysis_type': 'structural_risk',
                'analysis_name': 'Structural Vulnerability Assessment',
                'analysis_description': 'Assess building vulnerability to natural hazards',
                'expected_insights': 'High-risk buildings requiring reinforcement'
            },
            {
                'analysis_type': 'density_analysis',
                'analysis_name': 'Building Density Analysis',
                'analysis_description': 'Analyze building density and urban growth patterns',
                'expected_insights': 'High-density areas and development trends'
            }
        ]
    
    # Generic analyses for all types
    generic_analyses = [
        {
            'analysis_type': 'spatial_distribution',
            'analysis_name': 'Spatial Distribution Analysis',
            'analysis_description': 'Analyze geographic distribution patterns and clustering',
            'expected_insights': 'Spatial patterns and concentration areas'
        },
        {
            'analysis_type': 'proximity_analysis',
            'analysis_name': 'Proximity Analysis',
            'analysis_description': 'Calculate distances to key infrastructure and services',
            'expected_insights': 'Proximity relationships and service gaps'
        }
    ]
    
    if not suggestions:
        suggestions = generic_analyses
    else:
        suggestions.extend(generic_analyses[:1])  # Add one generic analysis
    
    return suggestions


if __name__ == "__main__":
    # Test with sample GeoJSON
    sample_geojson = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [13.15, 32.88]
                },
                "properties": {
                    "name": "Central Primary School",
                    "students": 450,
                    "condition": "good",
                    "grade_levels": "1-6"
                }
            },
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [13.16, 32.89]
                },
                "properties": {
                    "name": "North Secondary School",
                    "students": 620,
                    "condition": "fair",
                    "grade_levels": "7-12"
                }
            }
        ]
    }
    
    print("="*80)
    print("Dataset Understanding Engine - Test")
    print("="*80)
    
    analysis = analyze_geojson_dataset(sample_geojson, "Tripoli Schools", "tripoli_schools.geojson")
    
    print(f"\nDataset Type: {analysis['dataset_type']}")
    print(f"Confidence: {analysis['confidence_score']}")
    print(f"Category: {analysis['entity_category']}")
    print(f"Geometry Type: {analysis['geometry_type']}")
    print(f"Total Features: {analysis['total_features']}")
    print(f"Purpose: {analysis['auto_detected_purpose']}")
    print(f"\nEntity Examples: {', '.join(analysis['entity_examples'])}")
    
    print(f"\nSuggested Layers:")
    layers = suggest_relevant_layers(analysis['dataset_type'], analysis['entity_category'])
    for i, layer in enumerate(layers[:3], 1):
        print(f"  {i}. {layer['layer_name']} (relevance: {layer['relevance_score']})")
        print(f"     {layer['suggestion_reason']}")
    
    print(f"\nSuggested Analyses:")
    analyses = suggest_spatial_analyses(
        analysis['dataset_type'], 
        analysis['entity_category'],
        analysis['attribute_names']
    )
    for i, anal in enumerate(analyses[:3], 1):
        print(f"  {i}. {anal['analysis_name']}")
        print(f"     {anal['analysis_description']}")
