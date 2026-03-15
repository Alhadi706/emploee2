"""
gis_decision_views.py

Phase 8.0: GIS Decision Layer
Geospatial intelligence with operational + financial context

Purpose: Transform database records into GeoJSON features with rich analytical attributes.
Connects physical locations to assets, budgets, maintenance, and performance metrics.

GIS Views:
1. Asset Map - Assets with health, maintenance, financial data
2. Maintenance Heatmap - Work order density, overdue hotspots
3. Budget Geographic Distribution - Spending by location
4. Project Location Performance - Project health on map
5. Risk Zones - Areas with high-risk assets/maintenance
"""

import asyncpg
from typing import Dict, List, Optional, Tuple
from datetime import date, datetime
from decimal import Decimal
import json
import logging

logger = logging.getLogger(__name__)


# ============================================================================
# GEOJSON BUILDERS
# ============================================================================

def build_geojson_feature(
    geometry: Dict,
    properties: Dict,
    feature_id: Optional[int] = None
) -> Dict:
    """
    Build a GeoJSON Feature with proper structure.
    
    Args:
        geometry: GeoJSON geometry object (Point, Polygon, etc.)
        properties: Attribute dictionary
        feature_id: Optional feature ID
    
    Returns:
        GeoJSON Feature dict
    """
    feature = {
        "type": "Feature",
        "geometry": geometry,
        "properties": properties
    }
    
    if feature_id is not None:
        feature["id"] = feature_id
    
    return feature


def build_geojson_collection(features: List[Dict]) -> Dict:
    """
    Build a GeoJSON FeatureCollection.
    
    Args:
        features: List of GeoJSON Feature dicts
    
    Returns:
        GeoJSON FeatureCollection dict
    """
    return {
        "type": "FeatureCollection",
        "features": features
    }


# ============================================================================
# COLOR CODING RULES
# ============================================================================

def get_health_color(health_score: int) -> str:
    """Return color hex for asset health score (0-100)."""
    if health_score is None:
        return '#CCCCCC'  # Gray - Unknown
    if health_score >= 80:
        return '#00FF00'  # Green - Excellent
    elif health_score >= 60:
        return '#90EE90'  # Light green - Good
    elif health_score >= 40:
        return '#FFD700'  # Yellow - Fair
    elif health_score >= 20:
        return '#FFA500'  # Orange - Poor
    else:
        return '#FF0000'  # Red - Critical


def get_risk_color(risk_level: str) -> str:
    """Return color hex for risk level."""
    colors = {
        'critical': '#FF0000',  # Red
        'high': '#FF6B00',      # Orange-red
        'medium': '#FFD700',    # Yellow
        'low': '#90EE90'        # Light green
    }
    return colors.get(risk_level.lower(), '#808080')


def get_spending_color(consumption_pct: float, time_elapsed_pct: float) -> str:
    """Return color hex for budget spending health."""
    diff = consumption_pct - time_elapsed_pct
    
    if diff > 20:
        return '#FF0000'  # Red - Critical overspending
    elif diff > 10:
        return '#FFA500'  # Orange - Warning
    elif diff < -20:
        return '#ADD8E6'  # Light blue - Underutilized
    else:
        return '#00FF00'  # Green - On track


def get_maintenance_priority_color(priority: str) -> str:
    """Return color hex for work order priority."""
    colors = {
        'emergency': '#8B0000',  # Dark red
        'urgent': '#FF0000',     # Red
        'high': '#FFA500',       # Orange
        'normal': '#FFD700',     # Yellow
        'low': '#90EE90'         # Light green
    }
    return colors.get(priority.lower(), '#808080')


# ============================================================================
# ASSET MAP VIEW
# ============================================================================

async def get_asset_map_geojson(
    pool: asyncpg.Pool,
    filters: Optional[Dict] = None
) -> Dict:
    """
    Generate GeoJSON of assets with health, maintenance, and financial attributes.
    
    Filters:
    - location_id: int
    - asset_type: str
    - min_health_score: int
    - max_health_score: int
    - status: operational/maintenance/repair_needed
    - risk_level: critical/high/medium/low
    
    Returns:
        GeoJSON FeatureCollection
    """
    filters = filters or {}
    
    # Query assets with location geometry + dashboard data
    query = """
        SELECT 
            a.id as asset_id,
            a.asset_code,
            a.asset_name,
            COALESCE(at.type_name, 'Unknown') as asset_type,
            at.category,
            a.status,
            a.health_score,
            a.acquisition_cost,
            a.location_id,
            l.location_name,
            l.location_type,
            l.geometry,
            
            -- From asset health overview
            ah.current_book_value,
            ah.total_maintenance_cost,
            ah.pending_work_orders,
            ah.preventive_count,
            ah.corrective_count,
            ah.last_maintenance_date,
            ah.health_category,
            ah.risk_level,
            ah.lifecycle_progress_pct
            
        FROM operations_core.assets a
        LEFT JOIN operations_core.asset_types at ON a.asset_type_id = at.id
        LEFT JOIN gis_core.locations l ON a.location_id = l.id
        LEFT JOIN mv_asset_health_overview ah ON a.id = ah.asset_id
        WHERE a.status != 'decommissioned'
    """
    
    params = []
    param_count = 1
    
    if filters.get('location_id'):
        query += f" AND a.location_id = ${param_count}"
        params.append(filters['location_id'])
        param_count += 1
    
    if filters.get('asset_type'):
        query += f" AND at.type_name = ${param_count}"
        params.append(filters['asset_type'])
        param_count += 1
    
    if filters.get('min_health_score') is not None:
        query += f" AND a.health_score >= ${param_count}"
        params.append(filters['min_health_score'])
        param_count += 1
    
    if filters.get('max_health_score') is not None:
        query += f" AND a.health_score <= ${param_count}"
        params.append(filters['max_health_score'])
        param_count += 1
    
    if filters.get('status'):
        query += f" AND a.status = ${param_count}"
        params.append(filters['status'])
        param_count += 1
    
    if filters.get('risk_level'):
        query += f" AND ah.risk_level = ${param_count}"
        params.append(filters['risk_level'])
        param_count += 1
    
    query += " ORDER BY a.health_score ASC;"
    
    async with pool.acquire() as conn:
        rows = await conn.fetch(query, *params)
    
    features = []
    for row in rows:
        # Parse geometry (stored as GeoJSON text or WKT)
        geometry = None
        if row['geometry']:
            try:
                geometry = json.loads(row['geometry']) if isinstance(row['geometry'], str) else row['geometry']
            except:
                # If WKT or other format, create Point at [0,0] as fallback
                geometry = {"type": "Point", "coordinates": [0, 0]}
        else:
            # No geometry - skip or use default
            geometry = {"type": "Point", "coordinates": [0, 0]}
        
        # Build properties
        properties = {
            'asset_id': row['asset_id'],
            'asset_code': row['asset_code'],
            'asset_name': row['asset_name'],
            'asset_type': row['asset_type'],
            'category': row['category'],
            'status': row['status'],
            'health_score': row['health_score'],
            'health_category': row['health_category'],
            'risk_level': row['risk_level'],
            
            # Location
            'location_id': row['location_id'],
            'location_name': row['location_name'],
            'location_type': row['location_type'],
            
            # Financial
            'acquisition_cost': float(row['acquisition_cost']) if row['acquisition_cost'] else 0,
            'current_book_value': float(row['current_book_value']) if row['current_book_value'] else 0,
            'total_maintenance_cost': float(row['total_maintenance_cost']) if row['total_maintenance_cost'] else 0,
            
            # Maintenance
            'pending_work_orders': row['pending_work_orders'] or 0,
            'preventive_count': row['preventive_count'] or 0,
            'corrective_count': row['corrective_count'] or 0,
            'last_maintenance_date': row['last_maintenance_date'].isoformat() if row['last_maintenance_date'] else None,
            
            # Lifecycle
            'lifecycle_progress_pct': float(row['lifecycle_progress_pct']) if row['lifecycle_progress_pct'] else 0,
            
            # Visual styling
            'marker_color': get_health_color(row['health_score']),
            'risk_color': get_risk_color(row['risk_level'] or 'low'),
            'icon': 'industry' if row['asset_type'] in ['transformer', 'generator'] else 'wrench'
        }
        
        feature = build_geojson_feature(geometry, properties, row['asset_id'])
        features.append(feature)
    
    return build_geojson_collection(features)


# ============================================================================
# MAINTENANCE HEATMAP VIEW
# ============================================================================

async def get_maintenance_heatmap_geojson(
    pool: asyncpg.Pool,
    filters: Optional[Dict] = None
) -> Dict:
    """
    Generate GeoJSON of work orders with priority, delay, and criticality.
    
    Filters:
    - location_id: int
    - backlog_category: critical_overdue/overdue/due_soon
    - priority: emergency/urgent/high/normal/low
    - risk_level: critical/high/medium/low
    - min_criticality_score: int
    
    Returns:
        GeoJSON FeatureCollection
    """
    filters = filters or {}
    
    query = """
        SELECT 
            mb.work_order_id,
            mb.work_order_code,
            mb.asset_id,
            mb.asset_code,
            mb.asset_name,
            mb.asset_type,
            mb.priority,
            mb.work_type,
            mb.work_order_status,
            mb.scheduled_start_date as scheduled_date,
            mb.estimated_duration_hours,
            mb.estimated_cost,
            mb.description,
            mb.days_overdue,
            mb.criticality_score,
            mb.backlog_category,
            mb.risk_level,
            mb.location_id,
            l.location_name,
            l.location_type,
            l.geometry
            
        FROM mv_maintenance_backlog mb
        LEFT JOIN gis_core.locations l ON mb.location_id = l.id
        WHERE 1=1
    """
    
    params = []
    param_count = 1
    
    if filters.get('location_id'):
        query += f" AND mb.location_id = ${param_count}"
        params.append(filters['location_id'])
        param_count += 1
    
    if filters.get('backlog_category'):
        query += f" AND mb.backlog_category = ${param_count}"
        params.append(filters['backlog_category'])
        param_count += 1
    
    if filters.get('priority'):
        query += f" AND mb.priority = ${param_count}"
        params.append(filters['priority'])
        param_count += 1
    
    if filters.get('risk_level'):
        query += f" AND mb.risk_level = ${param_count}"
        params.append(filters['risk_level'])
        param_count += 1
    
    if filters.get('min_criticality_score'):
        query += f" AND mb.criticality_score >= ${param_count}"
        params.append(filters['min_criticality_score'])
        param_count += 1
    
    query += " ORDER BY mb.criticality_score DESC;"
    
    async with pool.acquire() as conn:
        rows = await conn.fetch(query, *params)
    
    features = []
    for row in rows:
        # Parse geometry
        geometry = None
        if row['geometry']:
            try:
                geometry = json.loads(row['geometry']) if isinstance(row['geometry'], str) else row['geometry']
            except:
                geometry = {"type": "Point", "coordinates": [0, 0]}
        else:
            geometry = {"type": "Point", "coordinates": [0, 0]}
        
        properties = {
            'work_order_id': row['work_order_id'],
            'work_order_code': row['work_order_code'],
            'asset_id': row['asset_id'],
            'asset_code': row['asset_code'],
            'asset_name': row['asset_name'],
            'asset_type': row['asset_type'],
            
            # Priority
            'priority': row['priority'],
            'work_type': row['work_type'],
            'status': row['work_order_status'],
            
            # Timing
            'scheduled_date': row['scheduled_date'].isoformat() if row['scheduled_date'] else None,
            'days_overdue': row['days_overdue'],
            'estimated_duration_hours': float(row['estimated_duration_hours']) if row['estimated_duration_hours'] else 0,
            
            # Cost
            'estimated_cost': float(row['estimated_cost']) if row['estimated_cost'] else 0,
            
            # Risk
            'criticality_score': row['criticality_score'],
            'backlog_category': row['backlog_category'],
            'risk_level': row['risk_level'],
            
            # Location
            'location_id': row['location_id'],
            'location_name': row['location_name'],
            'location_type': row['location_type'],
            
            # Description
            'description': row['description'],
            
            # Visual styling
            'marker_color': get_maintenance_priority_color(row['priority']),
            'risk_color': get_risk_color(row['risk_level']),
            'heat_intensity': row['criticality_score'] / 100.0,  # Normalize to 0-1
            'icon': 'alert-triangle' if row['days_overdue'] > 0 else 'tool'
        }
        
        feature = build_geojson_feature(geometry, properties, row['work_order_id'])
        features.append(feature)
    
    return build_geojson_collection(features)


# ============================================================================
# BUDGET GEOGRAPHIC DISTRIBUTION
# ============================================================================

async def get_budget_location_distribution_geojson(
    pool: asyncpg.Pool,
    filters: Optional[Dict] = None
) -> Dict:
    """
    Generate GeoJSON showing budget consumption by location (aggregated from assets).
    
    Filters:
    - location_id: int
    - budget_year: int
    - min_consumption_pct: float
    
    Returns:
        GeoJSON FeatureCollection with location-level budget aggregations
    """
    filters = filters or {}
    
    # Aggregate budgets by location via projects/assets
    query = """
        WITH location_budgets AS (
            SELECT 
                a.location_id,
                COUNT(DISTINCT b.id) as budget_count,
                SUM(b.total_amount) as total_budget,
                SUM(b.consumed_amount) as total_consumed,
                SUM(b.available_amount) as total_available,
                ROUND(AVG(CASE 
                    WHEN b.total_amount > 0 
                    THEN (b.consumed_amount::NUMERIC / b.total_amount::NUMERIC) * 100 
                    ELSE 0 
                END), 2) as avg_consumption_pct
            FROM operations_core.assets a
            JOIN finance_core.budgets b ON b.entity_type = 'project' AND b.entity_id = a.project_id
            WHERE a.location_id IS NOT NULL
              AND b.status IN ('active', 'approved')
    """
    
    params = []
    param_count = 1
    
    if filters.get('budget_year'):
        query += f" AND b.budget_year = ${param_count}"
        params.append(filters['budget_year'])
        param_count += 1
    
    query += """
            GROUP BY a.location_id
        )
        SELECT 
            lb.location_id,
            l.location_name,
            l.location_type,
            l.geometry,
            lb.budget_count,
            lb.total_budget,
            lb.total_consumed,
            lb.total_available,
            lb.avg_consumption_pct
        FROM location_budgets lb
        JOIN gis_core.locations l ON lb.location_id = l.id
        WHERE 1=1
    """
    
    if filters.get('location_id'):
        query += f" AND lb.location_id = ${param_count}"
        params.append(filters['location_id'])
        param_count += 1
    
    if filters.get('min_consumption_pct'):
        query += f" AND lb.avg_consumption_pct >= ${param_count}"
        params.append(filters['min_consumption_pct'])
        param_count += 1
    
    query += " ORDER BY lb.total_budget DESC;"
    
    async with pool.acquire() as conn:
        rows = await conn.fetch(query, *params)
    
    features = []
    for row in rows:
        # Parse geometry
        geometry = None
        if row['geometry']:
            try:
                geometry = json.loads(row['geometry']) if isinstance(row['geometry'], str) else row['geometry']
            except:
                geometry = {"type": "Point", "coordinates": [0, 0]}
        else:
            geometry = {"type": "Point", "coordinates": [0, 0]}
        
        # Calculate time-based spending health (simplified - assume current year)
        time_elapsed_pct = (datetime.now().month / 12.0) * 100
        
        properties = {
            'location_id': row['location_id'],
            'location_name': row['location_name'],
            'location_type': row['location_type'],
            
            # Budget metrics
            'budget_count': row['budget_count'],
            'total_budget': float(row['total_budget']) if row['total_budget'] else 0,
            'total_consumed': float(row['total_consumed']) if row['total_consumed'] else 0,
            'total_available': float(row['total_available']) if row['total_available'] else 0,
            'avg_consumption_pct': float(row['avg_consumption_pct']) if row['avg_consumption_pct'] else 0,
            
            # Visual styling
            'fill_color': get_spending_color(
                float(row['avg_consumption_pct'] or 0),
                time_elapsed_pct
            ),
            'fill_opacity': min(1.0, (float(row['total_budget'] or 0) / 10000000) * 0.7),  # Scale by budget size
            'stroke_color': '#000000',
            'stroke_width': 2
        }
        
        feature = build_geojson_feature(geometry, properties, row['location_id'])
        features.append(feature)
    
    return build_geojson_collection(features)


# ============================================================================
# PROJECT LOCATION PERFORMANCE
# ============================================================================

async def get_project_performance_geojson(
    pool: asyncpg.Pool,
    filters: Optional[Dict] = None
) -> Dict:
    """
    Generate GeoJSON showing project performance at project locations.
    
    Filters:
    - project_id: int
    - project_health: critical/warning/healthy/underperforming
    
    Returns:
        GeoJSON FeatureCollection with project metrics
    """
    filters = filters or {}
    
    # Get projects with their primary location (aggregated from assets)
    query = """
        WITH project_locations AS (
            SELECT 
                a.project_id,
                a.location_id,
                COUNT(*) as asset_count,
                ROW_NUMBER() OVER (PARTITION BY a.project_id ORDER BY COUNT(*) DESC) as rn
            FROM operations_core.assets a
            WHERE a.project_id IS NOT NULL
            GROUP BY a.project_id, a.location_id
        )
        SELECT 
            pp.project_id,
            pl.location_id,
            l.location_name,
            l.location_type,
            l.geometry,
            pp.budget_count,
            pp.total_budget,
            pp.total_consumed,
            pp.total_available,
            pp.avg_consumption_pct,
            pp.time_elapsed_pct,
            pp.days_remaining,
            pp.asset_count,
            pp.operational_assets,
            pp.assets_at_risk,
            pp.avg_asset_health,
            pp.work_order_count,
            pp.completed_work_orders,
            pp.overdue_work_orders,
            pp.work_order_completion_rate,
            pp.asset_availability_rate,
            pp.project_health
        FROM mv_project_performance pp
        LEFT JOIN project_locations pl ON pp.project_id = pl.project_id AND pl.rn = 1
        LEFT JOIN gis_core.locations l ON pl.location_id = l.id
        WHERE 1=1
    """
    
    params = []
    param_count = 1
    
    if filters.get('project_id'):
        query += f" AND pp.project_id = ${param_count}"
        params.append(filters['project_id'])
        param_count += 1
    
    if filters.get('project_health'):
        query += f" AND pp.project_health = ${param_count}"
        params.append(filters['project_health'])
        param_count += 1
    
    query += " ORDER BY pp.avg_consumption_pct DESC;"
    
    async with pool.acquire() as conn:
        rows = await conn.fetch(query, *params)
    
    features = []
    for row in rows:
        # Parse geometry
        geometry = None
        if row['geometry']:
            try:
                geometry = json.loads(row['geometry']) if isinstance(row['geometry'], str) else row['geometry']
            except:
                geometry = {"type": "Point", "coordinates": [0, 0]}
        else:
            # No location - skip this project
            continue
        
        properties = {
            'project_id': row['project_id'],
            'location_id': row['location_id'],
            'location_name': row['location_name'],
            'location_type': row['location_type'],
            
            # Budget
            'budget_count': row['budget_count'],
            'total_budget': float(row['total_budget']) if row['total_budget'] else 0,
            'total_consumed': float(row['total_consumed']) if row['total_consumed'] else 0,
            'total_available': float(row['total_available']) if row['total_available'] else 0,
            'avg_consumption_pct': float(row['avg_consumption_pct']) if row['avg_consumption_pct'] else 0,
            'time_elapsed_pct': float(row['time_elapsed_pct']) if row['time_elapsed_pct'] else 0,
            'days_remaining': row['days_remaining'],
            
            # Assets
            'asset_count': row['asset_count'],
            'operational_assets': row['operational_assets'],
            'assets_at_risk': row['assets_at_risk'],
            'avg_asset_health': float(row['avg_asset_health']) if row['avg_asset_health'] else 0,
            
            # Work orders
            'work_order_count': row['work_order_count'],
            'completed_work_orders': row['completed_work_orders'],
            'overdue_work_orders': row['overdue_work_orders'],
            'work_order_completion_rate': float(row['work_order_completion_rate']) if row['work_order_completion_rate'] else 0,
            
            # Performance
            'asset_availability_rate': float(row['asset_availability_rate']) if row['asset_availability_rate'] else 0,
            'project_health': row['project_health'],
            
            # Visual styling
            'marker_color': {
                'critical': '#FF0000',
                'warning': '#FFA500',
                'healthy': '#00FF00',
                'underperforming': '#ADD8E6'
            }.get(row['project_health'], '#808080'),
            'marker_size': min(50, max(10, (float(row['total_budget'] or 0) / 1000000) * 5)),  # Scale by budget
            'icon': 'map-pin'
        }
        
        feature = build_geojson_feature(geometry, properties, row['project_id'])
        features.append(feature)
    
    return build_geojson_collection(features)


# ============================================================================
# RISK ZONES
# ============================================================================

async def get_risk_zones_geojson(
    pool: asyncpg.Pool,
    filters: Optional[Dict] = None
) -> Dict:
    """
    Generate GeoJSON showing risk zones based on asset health + maintenance backlog.
    Areas with multiple high-risk assets or critical maintenance are highlighted.
    
    Filters:
    - min_risk_score: int (0-100)
    
    Returns:
        GeoJSON FeatureCollection with location risk aggregations
    """
    filters = filters or {}
    
    # Aggregate risk by location
    query = """
        WITH location_risk AS (
            SELECT 
                a.location_id,
                COUNT(*) as total_assets,
                COUNT(*) FILTER (WHERE ah.risk_level = 'critical') as critical_assets,
                COUNT(*) FILTER (WHERE ah.risk_level = 'high') as high_risk_assets,
                COUNT(*) FILTER (WHERE ah.health_score < 40) as poor_health_assets,
                ROUND(AVG(a.health_score), 2) as avg_health_score,
                
                -- Maintenance risk
                COUNT(mb.work_order_id) FILTER (WHERE mb.risk_level = 'critical') as critical_work_orders,
                COUNT(mb.work_order_id) FILTER (WHERE mb.days_overdue > 7) as overdue_orders,
                
                -- Calculate composite risk score (0-100)
                LEAST(100, 
                    (COUNT(*) FILTER (WHERE ah.risk_level = 'critical') * 25) +
                    (COUNT(*) FILTER (WHERE ah.risk_level = 'high') * 15) +
                    (COUNT(mb.work_order_id) FILTER (WHERE mb.risk_level = 'critical') * 20) +
                    (COUNT(mb.work_order_id) FILTER (WHERE mb.days_overdue > 7) * 10) +
                    CASE 
                        WHEN AVG(a.health_score) < 40 THEN 30
                        WHEN AVG(a.health_score) < 60 THEN 15
                        ELSE 0
                    END
                ) as risk_score
                
            FROM operations_core.assets a
            LEFT JOIN mv_asset_health_overview ah ON a.id = ah.asset_id
            LEFT JOIN mv_maintenance_backlog mb ON a.id = mb.asset_id
            WHERE a.location_id IS NOT NULL
              AND a.status != 'decommissioned'
            GROUP BY a.location_id
        )
        SELECT 
            lr.location_id,
            l.location_name,
            l.location_type,
            l.geometry,
            lr.total_assets,
            lr.critical_assets,
            lr.high_risk_assets,
            lr.poor_health_assets,
            lr.avg_health_score,
            lr.critical_work_orders,
            lr.overdue_orders,
            lr.risk_score
        FROM location_risk lr
        JOIN gis_core.locations l ON lr.location_id = l.id
        WHERE lr.risk_score > 0
    """
    
    params = []
    param_count = 1
    
    if filters.get('min_risk_score'):
        query += f" AND lr.risk_score >= ${param_count}"
        params.append(filters['min_risk_score'])
        param_count += 1
    
    query += " ORDER BY lr.risk_score DESC;"
    
    async with pool.acquire() as conn:
        rows = await conn.fetch(query, *params)
    
    features = []
    for row in rows:
        # Parse geometry
        geometry = None
        if row['geometry']:
            try:
                geometry = json.loads(row['geometry']) if isinstance(row['geometry'], str) else row['geometry']
            except:
                geometry = {"type": "Point", "coordinates": [0, 0]}
        else:
            geometry = {"type": "Point", "coordinates": [0, 0]}
        
        # Determine risk level
        risk_score = row['risk_score']
        if risk_score >= 75:
            risk_level = 'critical'
        elif risk_score >= 50:
            risk_level = 'high'
        elif risk_score >= 25:
            risk_level = 'medium'
        else:
            risk_level = 'low'
        
        properties = {
            'location_id': row['location_id'],
            'location_name': row['location_name'],
            'location_type': row['location_type'],
            
            # Asset metrics
            'total_assets': row['total_assets'],
            'critical_assets': row['critical_assets'],
            'high_risk_assets': row['high_risk_assets'],
            'poor_health_assets': row['poor_health_assets'],
            'avg_health_score': float(row['avg_health_score']) if row['avg_health_score'] else 0,
            
            # Maintenance metrics
            'critical_work_orders': row['critical_work_orders'],
            'overdue_orders': row['overdue_orders'],
            
            # Risk
            'risk_score': risk_score,
            'risk_level': risk_level,
            
            # Visual styling
            'fill_color': get_risk_color(risk_level),
            'fill_opacity': min(1.0, risk_score / 100.0),
            'stroke_color': '#000000',
            'stroke_width': 2,
            'icon': 'alert-triangle'
        }
        
        feature = build_geojson_feature(geometry, properties, row['location_id'])
        features.append(feature)
    
    return build_geojson_collection(features)


# ============================================================================
# LOCATION DETAIL VIEW
# ============================================================================

async def get_location_detail(
    pool: asyncpg.Pool,
    location_id: int
) -> Dict:
    """
    Get comprehensive detail for a specific location.
    Includes all assets, work orders, budgets, and risk metrics.
    
    Returns:
        {
            'location': {...},
            'assets': [...],
            'work_orders': [...],
            'budgets': {...},
            'risk_metrics': {...}
        }
    """
    async with pool.acquire() as conn:
        # Location info
        location = await conn.fetchrow("""
            SELECT * FROM gis_core.locations WHERE id = $1
        """, location_id)
        
        if not location:
            return {}
        
        # Assets at location
        assets = await conn.fetch("""
            SELECT * FROM mv_asset_health_overview
            WHERE location_id = $1
            ORDER BY health_score ASC
        """, location_id)
        
        # Work orders at location
        work_orders = await conn.fetch("""
            SELECT * FROM mv_maintenance_backlog
            WHERE location_id = $1
            ORDER BY criticality_score DESC
        """, location_id)
        
        # Budget aggregation
        budget_agg = await conn.fetchrow("""
            SELECT 
                COUNT(DISTINCT b.id) as budget_count,
                COALESCE(SUM(b.total_amount), 0) as total_budget,
                COALESCE(SUM(b.consumed_amount), 0) as total_consumed,
                COALESCE(SUM(b.available_amount), 0) as total_available
            FROM operations_core.assets a
            JOIN finance_core.budgets b ON b.entity_type = 'project' AND b.entity_id = a.project_id
            WHERE a.location_id = $1
              AND b.status IN ('active', 'approved')
        """, location_id)
        
        # Risk metrics
        risk_metrics = await conn.fetchrow("""
            SELECT 
                COUNT(*) as total_assets,
                COUNT(*) FILTER (WHERE health_score < 50) as critical_assets,
                COUNT(*) FILTER (WHERE health_score BETWEEN 50 AND 69) as at_risk_assets,
                ROUND(AVG(health_score), 2) as avg_health_score
            FROM operations_core.assets
            WHERE location_id = $1
              AND status != 'decommissioned'
        """, location_id)
    
    return {
        'location': dict(location),
        'assets': [dict(a) for a in assets],
        'work_orders': [dict(wo) for wo in work_orders],
        'budgets': dict(budget_agg) if budget_agg else {},
        'risk_metrics': dict(risk_metrics) if risk_metrics else {}
    }
