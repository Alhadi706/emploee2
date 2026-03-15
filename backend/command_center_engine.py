"""
============================================================================
Command Center Engine
============================================================================
Description: Dashboard data aggregation layer for infrastructure intelligence
Aggregates information from all system engines for executive dashboards

Author: Digital Employees System
Date: March 5, 2026

Data Sources:
- early_warning_alerts
- project_risk_summary
- project_simulations
- project_decision_options
- spatial_anomalies
- projects
============================================================================
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import json

# Database connection
try:
    import db_pool
    POOL_AVAILABLE = True
except ImportError:
    POOL_AVAILABLE = False
    logging.warning("⚠️ Database pool not available")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============================================================================
# Alert Aggregations
# ============================================================================

async def get_alerts_by_severity() -> Dict[str, Any]:
    """
    Get count of alerts grouped by severity level.
    
    Returns:
        Dictionary with counts by severity and total
    """
    if not POOL_AVAILABLE:
        return {'error': 'Database not available'}
    
    try:
        # Get alert counts by severity
        results = await db_pool.fetch("""
            SELECT 
                severity,
                COUNT(*) as count
            FROM early_warning_alerts
            WHERE resolved_at IS NULL
            GROUP BY severity
            ORDER BY 
                CASE severity
                    WHEN 'CRITICAL' THEN 1
                    WHEN 'HIGH' THEN 2
                    WHEN 'MODERATE' THEN 3
                    WHEN 'LOW' THEN 4
                END
        """)
        
        # Format response
        by_severity = {row['severity']: row['count'] for row in results}
        total = sum(by_severity.values())
        
        return {
            'total': total,
            'by_severity': by_severity,
            'critical': by_severity.get('CRITICAL', 0),
            'high': by_severity.get('HIGH', 0),
            'moderate': by_severity.get('MODERATE', 0),
            'low': by_severity.get('LOW', 0),
            'timestamp': datetime.utcnow().isoformat()
        }
    
    except Exception as e:
        logger.error(f"❌ Error fetching alerts by severity: {e}")
        return {'error': str(e)}


async def get_risk_map_data() -> Dict[str, Any]:
    """
    Get all active alerts with geometry for map visualization.
    Optimized for fast rendering with minimal data.
    
    Returns:
        GeoJSON FeatureCollection with alert properties
    """
    if not POOL_AVAILABLE:
        return {'error': 'Database not available'}
    
    try:
        # Get active alerts with geometry
        alerts = await db_pool.fetch("""
            SELECT 
                alert_id,
                project_id,
                asset_id,
                warning_type,
                severity,
                confidence_score,
                estimated_time_to_impact,
                ST_AsGeoJSON(geometry) as geometry,
                created_at
            FROM early_warning_alerts
            WHERE resolved_at IS NULL
            AND geometry IS NOT NULL
            ORDER BY 
                CASE severity
                    WHEN 'CRITICAL' THEN 1
                    WHEN 'HIGH' THEN 2
                    WHEN 'MODERATE' THEN 3
                    WHEN 'LOW' THEN 4
                END,
                created_at DESC
            LIMIT 500
        """)
        
        # Convert to GeoJSON FeatureCollection
        features = []
        for alert in alerts:
            features.append({
                'type': 'Feature',
                'id': str(alert['alert_id']),
                'geometry': json.loads(alert['geometry']) if alert['geometry'] else None,
                'properties': {
                    'alert_id': str(alert['alert_id']),
                    'project_id': str(alert['project_id']) if alert['project_id'] else None,
                    'asset_id': str(alert['asset_id']) if alert['asset_id'] else None,
                    'warning_type': alert['warning_type'],
                    'severity': alert['severity'],
                    'confidence': float(alert['confidence_score']),
                    'time_to_impact': alert['estimated_time_to_impact'],
                    'created_at': alert['created_at'].isoformat()
                }
            })
        
        return {
            'type': 'FeatureCollection',
            'features': features,
            'metadata': {
                'total_alerts': len(features),
                'generated_at': datetime.utcnow().isoformat()
            }
        }
    
    except Exception as e:
        logger.error(f"❌ Error fetching risk map data: {e}")
        return {'error': str(e)}


# ============================================================================
# Budget Forecasting
# ============================================================================

async def get_budget_forecast() -> Dict[str, Any]:
    """
    Aggregate estimated infrastructure repair costs from early warnings.
    
    Returns:
        Budget forecast with min/median/max scenarios
    """
    if not POOL_AVAILABLE:
        return {'error': 'Database not available'}
    
    try:
        # Get budget aggregates
        result = await db_pool.fetchrow("""
            SELECT 
                COUNT(*) as total_alerts,
                SUM(estimated_budget_min) as total_min,
                SUM(estimated_budget_median) as total_median,
                SUM(estimated_budget_max) as total_max,
                SUM(CASE WHEN severity = 'CRITICAL' THEN estimated_budget_median ELSE 0 END) as critical_budget,
                SUM(CASE WHEN severity = 'HIGH' THEN estimated_budget_median ELSE 0 END) as high_budget,
                SUM(CASE WHEN severity = 'MODERATE' THEN estimated_budget_median ELSE 0 END) as moderate_budget,
                SUM(CASE WHEN severity = 'LOW' THEN estimated_budget_median ELSE 0 END) as low_budget
            FROM early_warning_alerts
            WHERE resolved_at IS NULL
            AND estimated_budget_median IS NOT NULL
        """)
        
        # Get breakdown by warning type
        by_type = await db_pool.fetch("""
            SELECT 
                warning_type,
                COUNT(*) as count,
                SUM(estimated_budget_min) as min_cost,
                SUM(estimated_budget_median) as median_cost,
                SUM(estimated_budget_max) as max_cost
            FROM early_warning_alerts
            WHERE resolved_at IS NULL
            AND estimated_budget_median IS NOT NULL
            GROUP BY warning_type
            ORDER BY median_cost DESC
            LIMIT 10
        """)
        
        return {
            'total_estimate': {
                'min': float(result['total_min']) if result['total_min'] else 0,
                'median': float(result['total_median']) if result['total_median'] else 0,
                'max': float(result['total_max']) if result['total_max'] else 0,
                'currency': 'USD'
            },
            'by_severity': {
                'critical': float(result['critical_budget']) if result['critical_budget'] else 0,
                'high': float(result['high_budget']) if result['high_budget'] else 0,
                'moderate': float(result['moderate_budget']) if result['moderate_budget'] else 0,
                'low': float(result['low_budget']) if result['low_budget'] else 0
            },
            'by_warning_type': [
                {
                    'warning_type': row['warning_type'],
                    'count': row['count'],
                    'min_cost': float(row['min_cost']) if row['min_cost'] else 0,
                    'median_cost': float(row['median_cost']) if row['median_cost'] else 0,
                    'max_cost': float(row['max_cost']) if row['max_cost'] else 0
                }
                for row in by_type
            ],
            'total_alerts': result['total_alerts'],
            'timestamp': datetime.utcnow().isoformat()
        }
    
    except Exception as e:
        logger.error(f"❌ Error fetching budget forecast: {e}")
        return {'error': str(e)}


# ============================================================================
# Project Status Aggregations
# ============================================================================

async def get_projects_status() -> Dict[str, Any]:
    """
    Get summary of projects grouped by status and risk level.
    
    Returns:
        Project counts by status and risk category
    """
    if not POOL_AVAILABLE:
        return {'error': 'Database not available'}
    
    try:
        # Get total projects
        total_projects = await db_pool.fetchval("""
            SELECT COUNT(*) FROM projects
        """)
        
        # Get projects by risk level
        by_risk = await db_pool.fetch("""
            SELECT 
                CASE 
                    WHEN prs.highest_risk_score >= 80 THEN 'CRITICAL'
                    WHEN prs.highest_risk_score >= 60 THEN 'HIGH'
                    WHEN prs.highest_risk_score >= 40 THEN 'MODERATE'
                    ELSE 'LOW'
                END as risk_level,
                COUNT(DISTINCT p.id) as count
            FROM projects p
            LEFT JOIN project_risk_summary prs ON p.id = prs.project_id
            GROUP BY risk_level
        """)
        
        # Get projects with active alerts
        projects_with_alerts = await db_pool.fetchval("""
            SELECT COUNT(DISTINCT project_id)
            FROM early_warning_alerts
            WHERE resolved_at IS NULL
        """)
        
        # Get projects with anomalies
        projects_with_anomalies = await db_pool.fetchval("""
            SELECT COUNT(DISTINCT project_id)
            FROM spatial_anomalies
        """)
        
        # Format risk breakdown
        risk_breakdown = {row['risk_level']: row['count'] for row in by_risk if row['risk_level']}
        
        return {
            'total_projects': total_projects or 0,
            'by_risk_level': {
                'critical': risk_breakdown.get('CRITICAL', 0),
                'high': risk_breakdown.get('HIGH', 0),
                'moderate': risk_breakdown.get('MODERATE', 0),
                'low': risk_breakdown.get('LOW', 0)
            },
            'projects_with_alerts': projects_with_alerts or 0,
            'projects_with_anomalies': projects_with_anomalies or 0,
            'timestamp': datetime.utcnow().isoformat()
        }
    
    except Exception as e:
        logger.error(f"❌ Error fetching projects status: {e}")
        return {'error': str(e)}


# ============================================================================
# Executive Summary
# ============================================================================

async def get_executive_summary() -> Dict[str, Any]:
    """
    Get executive overview dashboard with key metrics.
    
    Returns:
        High-level summary of entire infrastructure intelligence system
    """
    if not POOL_AVAILABLE:
        return {'error': 'Database not available'}
    
    try:
        # Get all metrics in parallel for speed
        import asyncio
        
        alerts_task = get_alerts_by_severity()
        budget_task = get_budget_forecast()
        projects_task = get_projects_status()
        
        alerts_data, budget_data, projects_data = await asyncio.gather(
            alerts_task,
            budget_task,
            projects_task
        )
        
        # Get additional metrics
        recent_alerts = await db_pool.fetchval("""
            SELECT COUNT(*)
            FROM early_warning_alerts
            WHERE created_at >= NOW() - INTERVAL '7 days'
        """)
        
        resolved_alerts_7d = await db_pool.fetchval("""
            SELECT COUNT(*)
            FROM early_warning_alerts
            WHERE resolved_at >= NOW() - INTERVAL '7 days'
        """)
        
        total_anomalies = await db_pool.fetchval("""
            SELECT COUNT(*) FROM spatial_anomalies
        """)
        
        high_confidence_risks = await db_pool.fetchval("""
            SELECT COUNT(*)
            FROM early_warning_alerts
            WHERE confidence_score >= 0.8
            AND resolved_at IS NULL
        """)
        
        # Get average time to impact for critical alerts
        avg_time_to_impact = await db_pool.fetchrow("""
            SELECT 
                AVG(CAST(REGEXP_REPLACE(estimated_time_to_impact, '[^0-9]', '', 'g') AS INTEGER)) as avg_days
            FROM early_warning_alerts
            WHERE severity = 'CRITICAL'
            AND resolved_at IS NULL
            AND estimated_time_to_impact ~ '^[0-9]+'
        """)
        
        return {
            'overview': {
                'total_projects': projects_data.get('total_projects', 0),
                'total_active_alerts': alerts_data.get('total', 0),
                'critical_alerts': alerts_data.get('critical', 0),
                'high_alerts': alerts_data.get('high', 0),
                'total_anomalies': total_anomalies or 0,
                'high_confidence_risks': high_confidence_risks or 0
            },
            'budget_exposure': {
                'min': budget_data.get('total_estimate', {}).get('min', 0),
                'median': budget_data.get('total_estimate', {}).get('median', 0),
                'max': budget_data.get('total_estimate', {}).get('max', 0),
                'currency': 'USD'
            },
            'risk_distribution': projects_data.get('by_risk_level', {}),
            'alert_trends': {
                'new_alerts_7d': recent_alerts or 0,
                'resolved_alerts_7d': resolved_alerts_7d or 0,
                'resolution_rate': round((resolved_alerts_7d / max(recent_alerts, 1)) * 100, 1) if recent_alerts else 0
            },
            'critical_metrics': {
                'projects_with_active_alerts': projects_data.get('projects_with_alerts', 0),
                'avg_time_to_impact_critical': avg_time_to_impact['avg_days'] if avg_time_to_impact and avg_time_to_impact['avg_days'] else None,
                'critical_budget_exposure': budget_data.get('by_severity', {}).get('critical', 0)
            },
            'timestamp': datetime.utcnow().isoformat(),
            'refresh_interval': 60  # seconds
        }
    
    except Exception as e:
        logger.error(f"❌ Error fetching executive summary: {e}")
        return {'error': str(e)}


# ============================================================================
# Performance Optimization
# ============================================================================

async def get_dashboard_metrics_cached(cache_duration: int = 60) -> Dict[str, Any]:
    """
    Get dashboard metrics with caching for performance.
    
    Args:
        cache_duration: Cache duration in seconds (default: 60)
    
    Returns:
        Cached dashboard metrics
    
    Note: In production, implement Redis or in-memory cache
    """
    # For now, just call get_executive_summary
    # TODO: Implement actual caching layer (Redis/Memcached)
    return await get_executive_summary()


# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'get_alerts_by_severity',
    'get_risk_map_data',
    'get_budget_forecast',
    'get_projects_status',
    'get_executive_summary',
    'get_dashboard_metrics_cached'
]
