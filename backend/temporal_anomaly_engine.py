#!/usr/bin/env python3
"""
Temporal Environmental Anomaly Detection Engine - Fully Async Architecture
Phase 15 - Detect environmental anomalies by comparing recent vs historical NASA data

This module analyzes NASA satellite data (NDVI, soil moisture, rainfall) to detect
statistically significant environmental anomalies that may impact infrastructure projects.

Author: Digital Employees System
Date: March 4, 2026
Last Updated: Async migration complete
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import statistics
import math
import logging

# Import async connection pool
try:
    import db_pool
    POOL_AVAILABLE = True
except ImportError:
    POOL_AVAILABLE = False
    logging.warning("⚠️ Connection pool not available")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def detect_environmental_anomalies(project_id: str, buffer_meters: int = 5000) -> List[Dict]:
    """
    Detect environmental anomalies for a project by comparing recent (30 days)
    vs historical baseline (3 years) NASA environmental data (async).
    
    Args:
        project_id: UUID of the project to analyze
        buffer_meters: Buffer radius around project for spatial analysis (default 5000m)
    
    Returns:
        List of detected anomalies with severity, confidence, and recommendations
    """
    if not POOL_AVAILABLE:
        raise RuntimeError("Connection pool not available - async operations require db_pool")
    
    detected_anomalies = []
    
    try:
        # Get project details
        project = await db_pool.fetchrow("""
            SELECT id, authority_id, geometry, ST_AsText(geometry) as geom_text
            FROM projects
            WHERE id = $1
        """, project_id)
        
        if not project:
            return []
        
        project_geom = project['geom_text']
        authority_id = project['authority_id']
        
        now = datetime.now()
        recent_start = now - timedelta(days=30)
        baseline_start = now - timedelta(days=365*3)
        baseline_end = recent_start
        
        # 1. Detect NDVI Anomalies (Vegetation Health)
        ndvi_anomaly = await detect_ndvi_anomaly(
            project_geom, buffer_meters,
            recent_start, now, baseline_start, baseline_end
        )
        if ndvi_anomaly:
            anomaly_record = {
                'project_id': project_id,
                'authority_id': authority_id,
                'geometry': project_geom,
                'buffer_meters': buffer_meters,
                **ndvi_anomaly,
                'detection_period_start': recent_start,
                'detection_period_end': now,
                'baseline_period_start': baseline_start,
                'baseline_period_end': baseline_end
            }
            detected_anomalies.append(anomaly_record)
        
        # 2. Detect Soil Moisture Anomalies
        soil_anomaly = await detect_soil_moisture_anomaly(
            project_geom, buffer_meters,
            recent_start, now, baseline_start, baseline_end
        )
        if soil_anomaly:
            anomaly_record = {
                'project_id': project_id,
                'authority_id': authority_id,
                'geometry': project_geom,
                'buffer_meters': buffer_meters,
                **soil_anomaly,
                'detection_period_start': recent_start,
                'detection_period_end': now,
                'baseline_period_start': baseline_start,
                'baseline_period_end': baseline_end
            }
            detected_anomalies.append(anomaly_record)
        
        # 3. Detect Rainfall Anomalies
        rainfall_anomaly = await detect_rainfall_anomaly(
            project_geom, buffer_meters,
            recent_start, now, baseline_start, baseline_end
        )
        if rainfall_anomaly:
            anomaly_record = {
                'project_id': project_id,
                'authority_id': authority_id,
                'geometry': project_geom,
                'buffer_meters': buffer_meters,
                **rainfall_anomaly,
                'detection_period_start': recent_start,
                'detection_period_end': now,
                'baseline_period_start': baseline_start,
                'baseline_period_end': baseline_end
            }
            detected_anomalies.append(anomaly_record)
        
        # Insert detected anomalies into database
        for anomaly in detected_anomalies:
            await insert_anomaly(anomaly)
        
    except Exception as e:
        logger.error(f"Error detecting environmental anomalies: {e}")
        raise
    
    return detected_anomalies


async def detect_ndvi_anomaly(project_geom: str, buffer_meters: int,
                        recent_start: datetime, recent_end: datetime,
                        baseline_start: datetime, baseline_end: datetime) -> Optional[Dict]:
    """Detect NDVI (vegetation health) anomalies (async)"""
    
    # Get recent NDVI values
    sql_recent = """
        SELECT AVG(ndvi_value) as avg_ndvi, COUNT(*) as count
        FROM nasa_ndvi
        WHERE ST_DWithin(
            geometry::geography,
            ST_GeomFromText($1, 4326)::geography,
            $2
        )
        AND observation_date >= $3
        AND observation_date <= $4
        AND ndvi_value IS NOT NULL
    """
    recent_data = await db_pool.fetchrow(sql_recent, project_geom, buffer_meters, recent_start, recent_end)
    
    # Get baseline NDVI values
    sql_baseline = """
        SELECT AVG(ndvi_value) as avg_ndvi, STDDEV(ndvi_value) as stddev_ndvi, COUNT(*) as count
        FROM nasa_ndvi
        WHERE ST_DWithin(
            geometry::geography,
            ST_GeomFromText($1, 4326)::geography,
            $2
        )
        AND observation_date >= $3
        AND observation_date <= $4
        AND ndvi_value IS NOT NULL
    """
    baseline_data = await db_pool.fetchrow(sql_baseline, project_geom, buffer_meters, baseline_start, baseline_end)
    
    if not recent_data or not baseline_data:
        return None
    
    if recent_data['count'] < 1 or baseline_data['count'] < 3:
        return None
    
    recent_ndvi = float(recent_data['avg_ndvi'])
    baseline_ndvi = float(baseline_data['avg_ndvi'])
    baseline_stddev = float(baseline_data['stddev_ndvi']) if baseline_data['stddev_ndvi'] else 0.1
    
    # Calculate deviation
    deviation_pct = ((recent_ndvi - baseline_ndvi) / baseline_ndvi) * 100
    z_score = (recent_ndvi - baseline_ndvi) / baseline_stddev if baseline_stddev > 0 else 0
    
    # Detect significant NDVI drop (vegetation stress)
    if deviation_pct < -30 and z_score < -2.0:
        severity = 'CRITICAL' if deviation_pct < -50 else ('HIGH' if deviation_pct < -40 else 'MODERATE')
        confidence = min(0.95, abs(z_score) / 5.0)
        
        return {
            'anomaly_type': 'ndvi_drop',
            'anomaly_category': 'vegetation',
            'severity': severity,
            'confidence': confidence,
            'detected_value': recent_ndvi,
            'baseline_value': baseline_ndvi,
            'baseline_stddev': baseline_stddev,
            'deviation_percentage': deviation_pct,
            'z_score': z_score,
            'description': f'Vegetation health decline detected. NDVI dropped from {baseline_ndvi:.3f} to {recent_ndvi:.3f} ({deviation_pct:.1f}%).',
            'impact_assessment': 'Vegetation stress may indicate soil degradation, water stress, or environmental damage. Infrastructure stability could be affected.',
            'recommended_actions': 'Conduct field investigation. Consider erosion control measures. Assess soil stability before ground-disturbing activities.',
            'data_source': 'MODIS_NDVI_250m',
            'data_points_recent': recent_data['count'],
            'data_points_baseline': baseline_data['count']
        }
    
    # Detect significant NDVI increase (unusual growth)
    elif deviation_pct > 40 and z_score > 2.5:
        severity = 'MODERATE'
        confidence = min(0.85, abs(z_score) / 5.0)
        
        return {
            'anomaly_type': 'ndvi_spike',
            'anomaly_category': 'vegetation',
            'severity': severity,
            'confidence': confidence,
            'detected_value': recent_ndvi,
            'baseline_value': baseline_ndvi,
            'baseline_stddev': baseline_stddev,
            'deviation_percentage': deviation_pct,
            'z_score': z_score,
            'description': f'Unusual vegetation growth detected. NDVI increased from {baseline_ndvi:.3f} to {recent_ndvi:.3f} (+{deviation_pct:.1f}%).',
            'impact_assessment': 'Rapid vegetation growth may indicate changed water availability or land use.',
            'recommended_actions': 'Verify land use changes. Check for unauthorized irrigation or water accumulation.',
            'data_source': 'MODIS_NDVI_250m',
            'data_points_recent': recent_data['count'],
            'data_points_baseline': baseline_data['count']
        }
    
    return None


async def detect_soil_moisture_anomaly(project_geom: str, buffer_meters: int,
                                  recent_start: datetime, recent_end: datetime,
                                  baseline_start: datetime, baseline_end: datetime) -> Optional[Dict]:
    """Detect soil moisture anomalies (async)"""
    
    # Get recent soil moisture values
    sql_recent = """
        SELECT AVG(soil_moisture) as avg_moisture, COUNT(*) as count
        FROM nasa_soil_moisture
        WHERE ST_DWithin(
            geometry::geography,
            ST_GeomFromText($1, 4326)::geography,
            $2
        )
        AND observation_date >= $3
        AND observation_date <= $4
        AND soil_moisture IS NOT NULL
    """
    recent_data = await db_pool.fetchrow(sql_recent, project_geom, buffer_meters, recent_start, recent_end)
    
    # Get baseline soil moisture values
    sql_baseline = """
        SELECT AVG(soil_moisture) as avg_moisture, STDDEV(soil_moisture) as stddev_moisture, COUNT(*) as count
        FROM nasa_soil_moisture
        WHERE ST_DWithin(
            geometry::geography,
            ST_GeomFromText($1, 4326)::geography,
            $2
        )
        AND observation_date >= $3
        AND observation_date <= $4
        AND soil_moisture IS NOT NULL
    """
    baseline_data = await db_pool.fetchrow(sql_baseline, project_geom, buffer_meters, baseline_start, baseline_end)
    
    if not recent_data or not baseline_data:
        return None
    
    if recent_data['count'] < 1 or baseline_data['count'] < 3:
        return None
    
    recent_moisture = float(recent_data['avg_moisture'])
    baseline_moisture = float(baseline_data['avg_moisture'])
    baseline_stddev = float(baseline_data['stddev_moisture']) if baseline_data['stddev_moisture'] else 0.05
    
    # Calculate deviation
    deviation_pct = ((recent_moisture - baseline_moisture) / baseline_moisture) * 100
    z_score = (recent_moisture - baseline_moisture) / baseline_stddev if baseline_stddev > 0 else 0
    
    # Detect soil saturation (high moisture spike)
    if deviation_pct > 50 and z_score > 2.5:
        severity = 'CRITICAL' if deviation_pct > 80 else ('HIGH' if deviation_pct > 60 else 'MODERATE')
        confidence = min(0.95, abs(z_score) / 5.0)
        
        return {
            'anomaly_type': 'soil_moisture_spike',
            'anomaly_category': 'hydrology',
            'severity': severity,
            'confidence': confidence,
            'detected_value': recent_moisture,
            'baseline_value': baseline_moisture,
            'baseline_stddev': baseline_stddev,
            'deviation_percentage': deviation_pct,
            'z_score': z_score,
            'description': f'Abnormally high soil moisture detected. Current: {recent_moisture:.3f}, baseline: {baseline_moisture:.3f} (+{deviation_pct:.1f}%).',
            'impact_assessment': 'Elevated soil saturation presents critical risk to ground stability. Foundation integrity may be compromised.',
            'recommended_actions': 'Immediate geotechnical assessment required. Postpone excavation activities. Install drainage systems. Monitor ground settlement.',
            'data_source': 'SMAP_L3_9km',
            'data_points_recent': recent_data['count'],
            'data_points_baseline': baseline_data['count']
        }
    
    # Detect soil dryness (low moisture)
    elif deviation_pct < -40 and z_score < -2.5:
        severity = 'MODERATE'
        confidence = min(0.85, abs(z_score) / 5.0)
        
        return {
            'anomaly_type': 'soil_moisture_drop',
            'anomaly_category': 'hydrology',
            'severity': severity,
            'confidence': confidence,
            'detected_value': recent_moisture,
            'baseline_value': baseline_moisture,
            'baseline_stddev': baseline_stddev,
            'deviation_percentage': deviation_pct,
            'z_score': z_score,
            'description': f'Abnormally low soil moisture detected. Current: {recent_moisture:.3f}, baseline: {baseline_moisture:.3f} ({deviation_pct:.1f}%).',
            'impact_assessment': 'Severe dryness may cause soil subsidence and dust generation.',
            'recommended_actions': 'Monitor for ground settling. Consider dust suppression measures.',
            'data_source': 'SMAP_L3_9km',
            'data_points_recent': recent_data['count'],
            'data_points_baseline': baseline_data['count']
        }
    
    return None


async def detect_rainfall_anomaly(project_geom: str, buffer_meters: int,
                            recent_start: datetime, recent_end: datetime,
                            baseline_start: datetime, baseline_end: datetime) -> Optional[Dict]:
    """Detect rainfall anomalies (async)"""
    
    # Get recent rainfall (30-day accumulation)
    sql_recent = """
        SELECT SUM(precipitation_mm) as total_rainfall, COUNT(*) as count
        FROM nasa_rainfall
        WHERE ST_DWithin(
            geometry::geography,
            ST_GeomFromText($1, 4326)::geography,
            $2
        )
        AND observation_date >= $3
        AND observation_date <= $4
        AND precipitation_mm IS NOT NULL
    """
    recent_data = await db_pool.fetchrow(sql_recent, project_geom, buffer_meters, recent_start, recent_end)
    
    # Get baseline rainfall (average 30-day periods over 3 years)
    sql_baseline = """
        SELECT AVG(rainfall_30day) as avg_rainfall, STDDEV(rainfall_30day) as stddev_rainfall, COUNT(*) as count
        FROM (
            SELECT 
                DATE_TRUNC('month', observation_date) as month_start,
                SUM(precipitation_mm) as rainfall_30day
            FROM nasa_rainfall
            WHERE ST_DWithin(
                geometry::geography,
                ST_GeomFromText($1, 4326)::geography,
                $2
            )
            AND observation_date >= $3
            AND observation_date <= $4
            AND precipitation_mm IS NOT NULL
            GROUP BY DATE_TRUNC('month', observation_date)
        ) baseline_periods
    """
    baseline_data = await db_pool.fetchrow(sql_baseline, project_geom, buffer_meters, baseline_start, baseline_end)
    
    if not recent_data or not baseline_data:
        return None
    
    if recent_data['count'] < 1 or baseline_data['count'] < 3:
        return None
    
    recent_rainfall = float(recent_data['total_rainfall']) if recent_data['total_rainfall'] else 0.0
    baseline_rainfall = float(baseline_data['avg_rainfall']) if baseline_data['avg_rainfall'] else 0.0
    baseline_stddev = float(baseline_data['stddev_rainfall']) if baseline_data['stddev_rainfall'] else 10.0
    
    # Avoid division by zero
    if baseline_rainfall < 0.1:
        baseline_rainfall = 10.0
    
    # Calculate deviation
    deviation_pct = ((recent_rainfall - baseline_rainfall) / baseline_rainfall) * 100
    z_score = (recent_rainfall - baseline_rainfall) / baseline_stddev if baseline_stddev > 0 else 0
    
    # Detect excessive rainfall
    if deviation_pct > 100 and z_score > 2.5:
        severity = 'CRITICAL' if deviation_pct > 200 else ('HIGH' if deviation_pct > 150 else 'MODERATE')
        confidence = min(0.90, abs(z_score) / 5.0)
        
        return {
            'anomaly_type': 'rainfall_excess',
            'anomaly_category': 'meteorology',
            'severity': severity,
            'confidence': confidence,
            'detected_value': recent_rainfall,
            'baseline_value': baseline_rainfall,
            'baseline_stddev': baseline_stddev,
            'deviation_percentage': deviation_pct,
            'z_score': z_score,
            'description': f'Extreme rainfall event detected. 30-day accumulation: {recent_rainfall:.1f}mm vs baseline {baseline_rainfall:.1f}mm (+{deviation_pct:.0f}%).',
            'impact_assessment': 'Heavy rainfall increases flood risk, erosion potential, and infrastructure stress. Drainage systems may be overwhelmed.',
            'recommended_actions': 'Inspect drainage infrastructure. Check for erosion or washout. Monitor water accumulation. Assess structural integrity.',
            'data_source': 'GPM_IMERG_30min',
            'data_points_recent': recent_data['count'],
            'data_points_baseline': baseline_data['count']
        }
    
    # Detect rainfall deficit (drought)
    elif deviation_pct < -60 and z_score < -2.0:
        severity = 'MODERATE'
        confidence = min(0.85, abs(z_score) / 5.0)
        
        return {
            'anomaly_type': 'rainfall_deficit',
            'anomaly_category': 'meteorology',
            'severity': severity,
            'confidence': confidence,
            'detected_value': recent_rainfall,
            'baseline_value': baseline_rainfall,
            'baseline_stddev': baseline_stddev,
            'deviation_percentage': deviation_pct,
            'z_score': z_score,
            'description': f'Rainfall deficit detected. 30-day accumulation: {recent_rainfall:.1f}mm vs baseline {baseline_rainfall:.1f}mm ({deviation_pct:.0f}%).',
            'impact_assessment': 'Prolonged dry conditions may affect soil stability and dust generation.',
            'recommended_actions': 'Monitor soil moisture levels. Implement dust control measures if needed.',
            'data_source': 'GPM_IMERG_30min',
            'data_points_recent': recent_data['count'],
            'data_points_baseline': baseline_data['count']
        }
    
    return None


async def insert_anomaly(anomaly: Dict):
    """Insert detected anomaly into spatial_anomalies table (async)"""
    
    sql = """
        INSERT INTO spatial_anomalies (
            project_id, authority_id, geometry, buffer_meters,
            anomaly_type, anomaly_category, severity, confidence,
            detected_value, baseline_value, baseline_stddev,
            deviation_percentage, z_score,
            detection_period_start, detection_period_end,
            baseline_period_start, baseline_period_end,
            description, impact_assessment, recommended_actions,
            data_source, data_points_recent, data_points_baseline
        )
        VALUES (
            $1::uuid, $2::uuid, ST_GeomFromText($3, 4326), $4,
            $5, $6, $7, $8,
            $9, $10, $11,
            $12, $13,
            $14, $15, $16, $17,
            $18, $19, $20,
            $21, $22, $23
        )
        RETURNING anomaly_id
    """
    
    result = await db_pool.fetchval(sql,
        anomaly['project_id'],
        anomaly['authority_id'],
        anomaly['geometry'],
        anomaly['buffer_meters'],
        anomaly['anomaly_type'],
        anomaly['anomaly_category'],
        anomaly['severity'],
        anomaly['confidence'],
        anomaly['detected_value'],
        anomaly['baseline_value'],
        anomaly['baseline_stddev'],
        anomaly['deviation_percentage'],
        anomaly['z_score'],
        anomaly['detection_period_start'],
        anomaly['detection_period_end'],
        anomaly['baseline_period_start'],
        anomaly['baseline_period_end'],
        anomaly['description'],
        anomaly['impact_assessment'],
        anomaly['recommended_actions'],
        anomaly['data_source'],
        anomaly['data_points_recent'],
        anomaly['data_points_baseline']
    )
    
    return result


if __name__ == "__main__":
    # Test the anomaly detection (async)
    import sys
    import asyncio
    
    async def main():
        if len(sys.argv) > 1:
            test_project_id = sys.argv[1]
        else:
            # Use first available project
            test_project_id = await db_pool.fetchval("SELECT id FROM projects LIMIT 1")
        
        if test_project_id:
            print(f"🔍 Detecting environmental anomalies for project: {test_project_id}")
            print("=" * 70)
            
            anomalies = await detect_environmental_anomalies(test_project_id)
            
            print(f"\n✅ Detected {len(anomalies)} anomalies:")
            for i, anomaly in enumerate(anomalies, 1):
                print(f"\n{i}. {anomaly['anomaly_type'].upper()} - {anomaly['severity']}")
                print(f"   Confidence: {anomaly['confidence']:.2%}")
                print(f"   {anomaly['description']}")
                print(f"   Impact: {anomaly['impact_assessment']}")
        else:
            print("❌ No projects found for testing")
    
    asyncio.run(main())
