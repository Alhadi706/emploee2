"""
NASA Environmental Data Integration Module
Phase 14 - Digital Employees Spatial Intelligence System

This module handles ingestion and processing of NASA environmental datasets:
- MODIS NDVI (vegetation health)
- SMAP Soil Moisture
- GPM Rainfall Data

Key features:
- Lightweight cached tile processing
- Spatial linking to project geometries
- Environmental risk assessment
- Temporal analysis

Author: Digital Employees System
Date: March 4, 2026
"""

import psycopg2
from psycopg2.extras import RealDictCursor
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
import uuid
import math
import json
import os

# Database configuration — reads from environment (set in .env / START_BACKEND.sh)
# Previously hardcoded as 'postgres' (Docker service name); now uses DB_HOST env var.
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'database': os.getenv('DB_NAME', 'digital_employees'),
    'user': os.getenv('DB_USER', 'digital'),
    'password': os.getenv('DB_PASSWORD', 'DigitalPass2026!'),
    'port': int(os.getenv('DB_PORT', '5433')),
}

# NASA Dataset configurations
NASA_DATASETS = {
    'NDVI': {
        'source': 'MODIS_NDVI_250m',
        'spatial_resolution': 250,  # meters
        'temporal_resolution': '16-day',
        'url_template': 'https://e4ftl01.cr.usgs.gov/MOLT/MOD13Q1.061/',
        'cache_ttl_hours': 384,  # 16 days
        'description': 'MODIS Normalized Difference Vegetation Index'
    },
    'SOIL_MOISTURE': {
        'source': 'SMAP_L3_9km',
        'spatial_resolution': 9000,  # meters
        'temporal_resolution': 'daily',
        'url_template': 'https://n5eil01u.ecs.nsidc.org/SMAP/SPL3SMP.008/',
        'cache_ttl_hours': 24,
        'description': 'SMAP Level-3 Soil Moisture (0-5cm depth)'
    },
    'RAINFALL': {
        'source': 'GPM_IMERG_30min',
        'spatial_resolution': 10000,  # meters
        'temporal_resolution': '30-min',
        'url_template': 'https://gpm1.gesdisc.eosdis.nasa.gov/data/GPM_L3/GPM_3IMERGHH.06/',
        'cache_ttl_hours': 3,
        'description': 'GPM IMERG Half-Hourly Precipitation'
    }
}

# Environmental thresholds and risk indicators
RISK_THRESHOLDS = {
    'NDVI': {
        'healthy': 0.6,     # > 0.6 = healthy vegetation
        'stressed': 0.3,    # 0.3-0.6 = stressed
        'degraded': 0.1,    # 0.1-0.3 = degraded
        # < 0.1 = barren/water
    },
    'SOIL_MOISTURE': {
        'saturated': 0.5,   # > 0.5 = saturated (risk)
        'optimal': 0.3,     # 0.2-0.4 = optimal
        'dry': 0.15,        # < 0.15 = very dry
    },
    'RAINFALL': {
        'heavy_daily': 50,     # mm/day
        'extreme_daily': 100,  # mm/day
        'heavy_event': 25,     # mm in single event
    }
}


class NASADataIngestion:
    """Handles NASA environmental data ingestion and processing"""
    
    def __init__(self, db_config: Dict = None):
        """Initialize with database configuration"""
        self.db_config = db_config or DB_CONFIG
        self.conn = None
    
    def connect(self):
        """Establish database connection"""
        if not self.conn or self.conn.closed:
            self.conn = psycopg2.connect(**self.db_config)
        return self.conn
    
    def close(self):
        """Close database connection"""
        if self.conn and not self.conn.closed:
            self.conn.close()
    
    # ========================================================================
    # DATA INGESTION - Simulated (replace with actual NASA API calls)
    # ========================================================================
    
    def ingest_ndvi_data(
        self, 
        bbox: Tuple[float, float, float, float],
        start_date: datetime,
        end_date: datetime
    ) -> int:
        """
        Ingest NDVI data for a bounding box and time range
        
        Args:
            bbox: (min_lon, min_lat, max_lon, max_lat)
            start_date: Start of time range
            end_date: End of time range
        
        Returns:
            Number of records ingested
        
        NOTE: This is a simulation. For production, implement:
        1. NASA Earthdata login authentication
        2. MODIS data download via HTTP or OPeNDAP
        3. HDF file parsing (using pyhdf or h5py)
        4. Tile subset extraction
        """
        conn = self.connect()
        cur = conn.cursor()
        
        min_lon, min_lat, max_lon, max_lat = bbox
        
        # Simulate NDVI data with realistic values
        # In production: download actual MODIS tiles, extract NDVI layer
        grid_points = self._generate_spatial_grid(bbox, 0.01)  # ~1km resolution
        
        records_inserted = 0
        current_date = start_date
        
        while current_date <= end_date:
            for lon, lat in grid_points:
                # Simulate realistic NDVI value based on location
                ndvi_value = self._simulate_ndvi_value(lat, lon, current_date)
                
                cur.execute("""
                    INSERT INTO nasa_ndvi 
                    (geometry, timestamp, ndvi_value, data_quality, source_dataset, spatial_resolution_meters)
                    VALUES (ST_SetSRID(ST_MakePoint(%s, %s), 4326), %s, %s, %s, %s, %s)
                    ON CONFLICT DO NOTHING
                """, (lon, lat, current_date, ndvi_value, 'good', 'MODIS_NDVI_250m', 250))
                
                records_inserted += cur.rowcount
            
            current_date += timedelta(days=16)  # MODIS 16-day product
        
        conn.commit()
        cur.close()
        return records_inserted
    
    def ingest_soil_moisture_data(
        self,
        bbox: Tuple[float, float, float, float],
        start_date: datetime,
        end_date: datetime
    ) -> int:
        """
        Ingest SMAP soil moisture data
        
        NOTE: For production, implement:
        1. NASA Earthdata login
        2. SMAP data download via HTTPS
        3. HDF5 file parsing
        4. Grid extraction and interpolation
        """
        conn = self.connect()
        cur = conn.cursor()
        
        grid_points = self._generate_spatial_grid(bbox, 0.09)  # ~9km resolution
        
        records_inserted = 0
        current_date = start_date
        
        while current_date <= end_date:
            for lon, lat in grid_points:
                moisture_value = self._simulate_soil_moisture_value(lat, lon, current_date)
                
                cur.execute("""
                    INSERT INTO nasa_soil_moisture 
                    (geometry, timestamp, soil_moisture_value, depth_cm, data_quality, source_dataset, spatial_resolution_meters)
                    VALUES (ST_SetSRID(ST_MakePoint(%s, %s), 4326), %s, %s, %s, %s, %s, %s)
                    ON CONFLICT DO NOTHING
                """, (lon, lat, current_date, moisture_value, 5, 'good', 'SMAP_L3_9km', 9000))
                
                records_inserted += cur.rowcount
            
            current_date += timedelta(days=1)  # Daily SMAP data
        
        conn.commit()
        cur.close()
        return records_inserted
    
    def ingest_rainfall_data(
        self,
        bbox: Tuple[float, float, float, float],
        start_date: datetime,
        end_date: datetime
    ) -> int:
        """
        Ingest GPM rainfall data
        
        NOTE: For production, implement:
        1. NASA GES DISC account
        2. GPM IMERG data download
        3. HDF5/NetCDF parsing
        4. Grid extraction
        """
        conn = self.connect()
        cur = conn.cursor()
        
        grid_points = self._generate_spatial_grid(bbox, 0.1)  # ~10km resolution
        
        records_inserted = 0
        current_date = start_date
        
        while current_date <= end_date:
            for lon, lat in grid_points:
                rainfall_mm = self._simulate_rainfall_value(lat, lon, current_date)
                
                if rainfall_mm > 0:  # Only store when there's rainfall
                    cur.execute("""
                        INSERT INTO nasa_rainfall 
                        (geometry, timestamp, rainfall_mm, accumulation_hours, data_quality, source_dataset, spatial_resolution_meters)
                        VALUES (ST_SetSRID(ST_MakePoint(%s, %s), 4326), %s, %s, %s, %s, %s, %s)
                        ON CONFLICT DO NOTHING
                    """, (lon, lat, current_date, rainfall_mm, 24, 'good', 'GPM_IMERG_30min', 10000))
                    
                    records_inserted += cur.rowcount
            
            current_date += timedelta(days=1)
        
        conn.commit()
        cur.close()
        return records_inserted
    
    # ========================================================================
    # PROJECT ENVIRONMENTAL CONTEXT COMPUTATION
    # ========================================================================
    
    def compute_project_environmental_context(
        self,
        project_id: str,
        authority_id: str,
        project_geometry: str,  # WKT format
        buffer_meters: int = 1000,
        days_back: int = 30
    ) -> Dict[str, Any]:
        """
        Compute comprehensive environmental context for a project
        
        Args:
            project_id: Project UUID
            authority_id: Authority UUID
            project_geometry: Project geometry in WKT format
            buffer_meters: Buffer distance for analysis
            days_back: Number of days to analyze
        
        Returns:
            Dictionary with environmental metrics and risk assessment
        """
        conn = self.connect()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days_back)
        
        # Compute NDVI metrics
        ndvi_metrics = self._compute_ndvi_metrics(
            cur, project_geometry, buffer_meters, start_date, end_date
        )
        
        # Compute soil moisture metrics
        soil_metrics = self._compute_soil_moisture_metrics(
            cur, project_geometry, buffer_meters, start_date, end_date
        )
        
        # Compute rainfall metrics
        rainfall_metrics = self._compute_rainfall_metrics(
            cur, project_geometry, buffer_meters, start_date, end_date
        )
        
        # Assess environmental risk
        risk_assessment = self._assess_environmental_risk(
            ndvi_metrics, soil_metrics, rainfall_metrics
        )
        
        # Generate recommendations
        recommendations = self._generate_recommendations(
            ndvi_metrics, soil_metrics, rainfall_metrics, risk_assessment
        )
        
        # Build complete context
        context = {
            'project_id': project_id,
            'authority_id': authority_id,
            'analysis_period': {
                'start': start_date.isoformat(),
                'end': end_date.isoformat(),
                'days': days_back
            },
            'vegetation_index': ndvi_metrics['avg_ndvi'],
            'vegetation_status': ndvi_metrics['status'],
            'vegetation_trend': ndvi_metrics['trend'],
            'soil_moisture': soil_metrics['avg_moisture'],
            'soil_saturation_days': soil_metrics['saturation_days'],
            'soil_moisture_trend': soil_metrics['trend'],
            'rainfall_last_30_days': rainfall_metrics['total_mm'],
            'heavy_rainfall_events': rainfall_metrics['heavy_events'],
            'environmental_risk': risk_assessment['level'],
            'risk_score': risk_assessment['score'],
            'risk_factors': risk_assessment['factors'],
            'active_alerts': risk_assessment['alerts'],
            'recommendations': recommendations,
            'notes': self._generate_context_notes(risk_assessment),
            'data_quality': self._compute_data_quality(
                ndvi_metrics['data_points'],
                soil_metrics['data_points'],
                rainfall_metrics['data_points']
            ),
            'buffer_distance_meters': buffer_meters
        }
        
        # Store in database
        self._store_environmental_context(cur, context, ndvi_metrics, soil_metrics, rainfall_metrics)
        conn.commit()
        
        cur.close()
        return context
    
    def _compute_ndvi_metrics(
        self,
        cur,
        project_geometry: str,
        buffer_meters: int,
        start_date: datetime,
        end_date: datetime
    ) -> Dict:
        """Compute NDVI statistics for project area"""
        
        cur.execute("""
            WITH buffered_area AS (
                SELECT ST_Buffer(ST_GeomFromText(%s, 4326)::geography, %s)::geometry AS geom
            ),
            ndvi_data AS (
                SELECT 
                    ndvi_value,
                    timestamp,
                    data_quality
                FROM nasa_ndvi, buffered_area
                WHERE ST_Intersects(geometry, buffered_area.geom)
                AND timestamp BETWEEN %s AND %s
                ORDER BY timestamp
            )
            SELECT 
                AVG(ndvi_value) as avg_ndvi,
                MIN(ndvi_value) as min_ndvi,
                MAX(ndvi_value) as max_ndvi,
                STDDEV(ndvi_value) as stddev_ndvi,
                COUNT(*) as data_points,
                ARRAY_AGG(ndvi_value ORDER BY timestamp) as time_series
            FROM ndvi_data
        """, (project_geometry, buffer_meters, start_date, end_date))
        
        result = cur.fetchone()
        
        if not result or result['data_points'] == 0:
            return {
                'avg_ndvi': None,
                'min_ndvi': None,
                'max_ndvi': None,
                'trend': 'insufficient_data',
                'status': 'insufficient_data',
                'data_points': 0
            }
        
        avg_ndvi = float(result['avg_ndvi']) if result['avg_ndvi'] else 0
        
        # Determine vegetation status
        if avg_ndvi > RISK_THRESHOLDS['NDVI']['healthy']:
            status = 'healthy'
        elif avg_ndvi > RISK_THRESHOLDS['NDVI']['stressed']:
            status = 'stressed'
        elif avg_ndvi > RISK_THRESHOLDS['NDVI']['degraded']:
            status = 'degraded'
        elif avg_ndvi > 0:
            status = 'barren'
        else:
            status = 'water'
        
        # Determine trend
        time_series = result['time_series']
        trend = self._compute_trend(time_series) if time_series and len(time_series) > 2 else 'stable'
        
        return {
            'avg_ndvi': round(avg_ndvi, 3) if avg_ndvi else None,
            'min_ndvi': round(float(result['min_ndvi']), 3) if result['min_ndvi'] else None,
            'max_ndvi': round(float(result['max_ndvi']), 3) if result['max_ndvi'] else None,
            'trend': trend,
            'status': status,
            'data_points': result['data_points']
        }
    
    def _compute_soil_moisture_metrics(
        self,
        cur,
        project_geometry: str,
        buffer_meters: int,
        start_date: datetime,
        end_date: datetime
    ) -> Dict:
        """Compute soil moisture statistics for project area"""
        
        cur.execute("""
            WITH buffered_area AS (
                SELECT ST_Buffer(ST_GeomFromText(%s, 4326)::geography, %s)::geometry AS geom
            ),
            moisture_data AS (
                SELECT 
                    soil_moisture_value,
                    timestamp,
                    data_quality
                FROM nasa_soil_moisture, buffered_area
                WHERE ST_Intersects(geometry, buffered_area.geom)
                AND timestamp BETWEEN %s AND %s
                ORDER BY timestamp
            )
            SELECT 
                AVG(soil_moisture_value) as avg_moisture,
                MIN(soil_moisture_value) as min_moisture,
                MAX(soil_moisture_value) as max_moisture,
                COUNT(*) as data_points,
                COUNT(*) FILTER (WHERE soil_moisture_value > %s) as saturated_days,
                ARRAY_AGG(soil_moisture_value ORDER BY timestamp) as time_series
            FROM moisture_data
        """, (project_geometry, buffer_meters, start_date, end_date, RISK_THRESHOLDS['SOIL_MOISTURE']['saturated']))
        
        result = cur.fetchone()
        
        if not result or result['data_points'] == 0:
            return {
                'avg_moisture': None,
                'min_moisture': None,
                'max_moisture': None,
                'trend': 'insufficient_data',
                'saturation_days': 0,
                'data_points': 0
            }
        
        # Determine trend
        time_series = result['time_series']
        trend = self._compute_trend(time_series) if time_series and len(time_series) > 2 else 'stable'
        
        return {
            'avg_moisture': round(float(result['avg_moisture']), 3) if result['avg_moisture'] else None,
            'min_moisture': round(float(result['min_moisture']), 3) if result['min_moisture'] else None,
            'max_moisture': round(float(result['max_moisture']), 3) if result['max_moisture'] else None,
            'trend': trend,
            'saturation_days': result['saturated_days'] or 0,
            'data_points': result['data_points']
        }
    
    def _compute_rainfall_metrics(
        self,
        cur,
        project_geometry: str,
        buffer_meters: int,
        start_date: datetime,
        end_date: datetime
    ) -> Dict:
        """Compute rainfall statistics for project area"""
        
        cur.execute("""
            WITH buffered_area AS (
                SELECT ST_Buffer(ST_GeomFromText(%s, 4326)::geography, %s)::geometry AS geom
            ),
            rainfall_data AS (
                SELECT 
                    rainfall_mm,
                    timestamp,
                    data_quality
                FROM nasa_rainfall, buffered_area
                WHERE ST_Intersects(geometry, buffered_area.geom)
                AND timestamp BETWEEN %s AND %s
                ORDER BY timestamp
            )
            SELECT 
                SUM(rainfall_mm) as total_rainfall,
                AVG(rainfall_mm) as avg_daily_rainfall,
                MAX(rainfall_mm) as max_daily_rainfall,
                COUNT(*) as data_points,
                COUNT(*) FILTER (WHERE rainfall_mm > %s) as heavy_events
            FROM rainfall_data
        """, (project_geometry, buffer_meters, start_date, end_date, RISK_THRESHOLDS['RAINFALL']['heavy_event']))
        
        result = cur.fetchone()
        
        if not result or result['data_points'] == 0:
            return {
                'total_mm': 0,
                'avg_daily_mm': 0,
                'max_daily_mm': 0,
                'heavy_events': 0,
                'data_points': 0
            }
        
        return {
            'total_mm': round(float(result['total_rainfall']) if result['total_rainfall'] else 0, 1),
            'avg_daily_mm': round(float(result['avg_daily_rainfall']) if result['avg_daily_rainfall'] else 0, 1),
            'max_daily_mm': round(float(result['max_daily_rainfall']) if result['max_daily_rainfall'] else 0, 1),
            'heavy_events': result['heavy_events'] or 0,
            'data_points': result['data_points']
        }
    
    def _assess_environmental_risk(
        self,
        ndvi_metrics: Dict,
        soil_metrics: Dict,
        rainfall_metrics: Dict
    ) -> Dict:
        """Assess overall environmental risk level"""
        
        risk_score = 0.0
        risk_factors = []
        alerts = []
        
        # NDVI risk assessment
        if ndvi_metrics['avg_ndvi'] is not None:
            if ndvi_metrics['avg_ndvi'] < RISK_THRESHOLDS['NDVI']['degraded']:
                risk_score += 0.25
                risk_factors.append('degraded_vegetation')
                if ndvi_metrics['trend'] == 'declining':
                    risk_score += 0.1
                    alerts.append({
                        'type': 'vegetation_decline',
                        'severity': 'moderate',
                        'message': 'Vegetation health is declining - potential soil instability'
                    })
        
        # Soil moisture risk assessment
        if soil_metrics['avg_moisture'] is not None:
            if soil_metrics['avg_moisture'] > RISK_THRESHOLDS['SOIL_MOISTURE']['saturated']:
                risk_score += 0.3
                risk_factors.append('saturated_soil')
                alerts.append({
                    'type': 'high_soil_moisture',
                    'severity': 'high',
                    'message': 'Elevated soil moisture detected - ground stability monitoring recommended'
                })
            
            if soil_metrics['saturation_days'] > 10:
                risk_score += 0.15
                risk_factors.append('prolonged_saturation')
        
        # Rainfall risk assessment
        if rainfall_metrics['heavy_events'] > 0:
            risk_score += min(0.2, rainfall_metrics['heavy_events'] * 0.05)
            risk_factors.append('heavy_rainfall_events')
            
            if rainfall_metrics['heavy_events'] >= 3:
                alerts.append({
                    'type': 'heavy_rainfall',
                    'severity': 'moderate',
                    'message': f'{rainfall_metrics["heavy_events"]} heavy rainfall events detected - infrastructure stress likely'
                })
        
        # Compute risk level
        if risk_score >= 0.7:
            level = 'critical'
        elif risk_score >= 0.5:
            level = 'high'
        elif risk_score >= 0.3:
            level = 'moderate'
        else:
            level = 'low'
        
        return {
            'level': level,
            'score': round(risk_score, 2),
            'factors': risk_factors,
            'alerts': alerts
        }
    
    def _generate_recommendations(
        self,
        ndvi_metrics: Dict,
        soil_metrics: Dict,
        rainfall_metrics: Dict,
        risk_assessment: Dict
    ) -> str:
        """Generate actionable recommendations"""
        
        recommendations = []
        
        # Vegetation recommendations
        if ndvi_metrics['avg_ndvi'] is not None and ndvi_metrics['avg_ndvi'] < 0.3:
            recommendations.append("• Monitor vegetation health - consider erosion control measures")
        
        # Soil moisture recommendations
        if soil_metrics['avg_moisture'] is not None and soil_metrics['avg_moisture'] > 0.5:
            recommendations.append("• Implement drainage systems - soil saturation detected")
            recommendations.append("• Conduct geotechnical surveys before construction")
        
        # Rainfall recommendations
        if rainfall_metrics['heavy_events'] >= 2:
            recommendations.append("• Enhance stormwater management infrastructure")
            recommendations.append("• Inspect vulnerable infrastructure after heavy rainfall")
        
        # Risk-based recommendations
        if risk_assessment['level'] in ['high', 'critical']:
            recommendations.append("• Increase monitoring frequency to weekly")
            recommendations.append("• Consider postponing ground-disturbing activities")
        
        if not recommendations:
            recommendations.append("• Environmental conditions are stable - continue routine monitoring")
        
        return "\n".join(recommendations)
    
    def _generate_context_notes(self, risk_assessment: Dict) -> str:
        """Generate contextual notes"""
        
        if risk_assessment['level'] == 'critical':
            return "CRITICAL: Multiple environmental risk factors detected. Immediate assessment required."
        elif risk_assessment['level'] == 'high':
            return "High environmental risk detected. Enhanced monitoring and mitigation measures recommended."
        elif risk_assessment['level'] == 'moderate':
            return "Moderate environmental concerns identified. Continue monitoring and implement recommended measures."
        else:
            return "Environmental conditions within normal parameters. Maintain routine monitoring."
    
    def _store_environmental_context(
        self,
        cur,
        context: Dict,
        ndvi_metrics: Dict,
        soil_metrics: Dict,
        rainfall_metrics: Dict
    ):
        """Store environmental context in database"""
        
        cur.execute("""
            INSERT INTO project_environmental_context (
                project_id, authority_id,
                analysis_start_date, analysis_end_date,
                avg_ndvi, min_ndvi, max_ndvi, ndvi_trend, ndvi_data_points, vegetation_status,
                avg_soil_moisture, min_soil_moisture, max_soil_moisture, 
                soil_moisture_trend, soil_moisture_data_points, soil_saturation_days,
                total_rainfall_mm, avg_daily_rainfall_mm, max_daily_rainfall_mm,
                heavy_rainfall_events, rainfall_data_points,
                environmental_risk_level, risk_score, risk_factors, active_alerts,
                recommendations, notes, buffer_distance_meters, data_quality_score
            )
            VALUES (
                %s::uuid, %s::uuid,
                %s, %s,
                %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s::jsonb, %s::jsonb,
                %s, %s, %s, %s
            )
            ON CONFLICT (project_id) 
            DO UPDATE SET
                analysis_end_date = EXCLUDED.analysis_end_date,
                avg_ndvi = EXCLUDED.avg_ndvi,
                vegetation_status = EXCLUDED.vegetation_status,
                avg_soil_moisture = EXCLUDED.avg_soil_moisture,
                total_rainfall_mm = EXCLUDED.total_rainfall_mm,
                environmental_risk_level = EXCLUDED.environmental_risk_level,
                risk_score = EXCLUDED.risk_score,
                risk_factors = EXCLUDED.risk_factors,
                active_alerts = EXCLUDED.active_alerts,
                recommendations = EXCLUDED.recommendations,
                notes = EXCLUDED.notes,
                last_updated = NOW()
        """, (
            context['project_id'], context['authority_id'],
            datetime.fromisoformat(context['analysis_period']['start']),
            datetime.fromisoformat(context['analysis_period']['end']),
            ndvi_metrics['avg_ndvi'], ndvi_metrics['min_ndvi'], ndvi_metrics['max_ndvi'],
            ndvi_metrics['trend'], ndvi_metrics['data_points'], ndvi_metrics['status'],
            soil_metrics['avg_moisture'], soil_metrics['min_moisture'], soil_metrics['max_moisture'],
            soil_metrics['trend'], soil_metrics['data_points'], soil_metrics['saturation_days'],
            rainfall_metrics['total_mm'], rainfall_metrics['avg_daily_mm'], rainfall_metrics['max_daily_mm'],
            rainfall_metrics['heavy_events'], rainfall_metrics['data_points'],
            context['environmental_risk'], context['risk_score'],
            json.dumps(context['risk_factors']), json.dumps(context['active_alerts']),
            context['recommendations'], context['notes'],
            context['buffer_distance_meters'], context['data_quality']
        ))
    
    # ========================================================================
    # UTILITY METHODS
    # ========================================================================
    
    def _generate_spatial_grid(
        self,
        bbox: Tuple[float, float, float, float],
        resolution_degrees: float
    ) -> List[Tuple[float, float]]:
        """Generate spatial grid points within bounding box"""
        
        min_lon, min_lat, max_lon, max_lat = bbox
        
        points = []
        lon = min_lon
        while lon <= max_lon:
            lat = min_lat
            while lat <= max_lat:
                points.append((lon, lat))
                lat += resolution_degrees
            lon += resolution_degrees
        
        return points
    
    def _simulate_ndvi_value(self, lat: float, lon: float, date: datetime) -> float:
        """Simulate realistic NDVI value (for testing)"""
        # Base NDVI on latitude (vegetation increases away from desert)
        base = 0.3 + (abs(lat - 32.0) * 0.05)  # Libya baseline
        
        # Seasonal variation
        season_factor = math.sin((date.month - 3) * math.pi / 6) * 0.15
        
        # Spatial variation (pseudo-random based on location)
        spatial_var = (math.sin(lon * 10) * math.cos(lat * 10)) * 0.1
        
        ndvi = max(-0.1, min(0.9, base + season_factor + spatial_var))
        return round(ndvi, 3)
    
    def _simulate_soil_moisture_value(self, lat: float, lon: float, date: datetime) -> float:
        """Simulate realistic soil moisture value"""
        # Base moisture
        base = 0.25
        
        # Seasonal variation (wet in winter)
        season_factor = math.cos((date.month - 1) * math.pi / 6) * 0.15
        
        # Spatial variation
        spatial_var = (math.sin(lon * 13) * math.cos(lat * 13)) * 0.1
        
        moisture = max(0.05, min(0.8, base + season_factor + spatial_var))
        return round(moisture, 3)
    
    def _simulate_rainfall_value(self, lat: float, lon: float, date: datetime) -> float:
        """Simulate realistic rainfall value"""
        # More rain in winter months (Nov-Mar in Libya)
        if date.month in [11, 12, 1, 2, 3]:
            base_prob = 0.3
            base_amount = 8
        else:
            base_prob = 0.05
            base_amount = 2
        
        # Random event
        if (hash(f"{lat}{lon}{date}") % 100) / 100.0 < base_prob:
            # Rainfall occurred
            amount = base_amount * (1 + (hash(f"{date}{lon}") % 100) / 100.0)
            return round(amount, 1)
        
        return 0.0
    
    def _compute_trend(self, time_series: List[float]) -> str:
        """Compute trend from time series"""
        if not time_series or len(time_series) < 3:
            return 'stable'
        
        # Simple linear trend
        first_half = sum(time_series[:len(time_series)//2]) / (len(time_series)//2)
        second_half = sum(time_series[len(time_series)//2:]) / (len(time_series) - len(time_series)//2)
        
        diff = second_half - first_half
        threshold = 0.05
        
        if diff > threshold:
            return 'increasing'
        elif diff < -threshold:
            return 'decreasing'
        else:
            return 'stable'
    
    def _compute_data_quality(
        self,
        ndvi_points: int,
        moisture_points: int,
        rainfall_points: int
    ) -> float:
        """Compute overall data quality score"""
        
        # Minimum expected data points for 30 days
        expected_ndvi = 2  # 16-day product
        expected_moisture = 30  # Daily
        expected_rainfall = 30  # Daily
        
        quality_scores = []
        
        if ndvi_points > 0:
            quality_scores.append(min(1.0, ndvi_points / expected_ndvi))
        if moisture_points > 0:
            quality_scores.append(min(1.0, moisture_points / expected_moisture))
        if rainfall_points > 0:
            quality_scores.append(min(1.0, rainfall_points / expected_rainfall))
        
        if not quality_scores:
            return 0.0
        
        return round(sum(quality_scores) / len(quality_scores), 2)


# Convenience functions
def get_project_environmental_context(
    project_id: str,
    authority_id: str,
    project_geometry: str,
    buffer_meters: int = 1000,
    days_back: int = 30
) -> Dict[str, Any]:
    """
    Main entry point for getting project environmental context
    
    Args:
        project_id: Project UUID
        authority_id: Authority UUID  
        project_geometry: Project geometry in WKT format
        buffer_meters: Buffer distance for analysis (default: 1000m)
        days_back: Days back to analyze (default: 30)
    
    Returns:
        Environmental context dictionary
    """
    ingestion = NASADataIngestion()
    try:
        context = ingestion.compute_project_environmental_context(
            project_id, authority_id, project_geometry, buffer_meters, days_back
        )
        return context
    finally:
        ingestion.close()


def ingest_all_nasa_data(
    bbox: Tuple[float, float, float, float],
    days_back: int = 30
) -> Dict[str, int]:
    """
    Ingest all NASA datasets for a region
    
    Args:
        bbox: Bounding box (min_lon, min_lat, max_lon, max_lat)
        days_back: Days back to ingest
    
    Returns:
        Dictionary with ingestion counts per dataset
    """
    ingestion = NASADataIngestion()
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days_back)
    
    try:
        results = {
            'ndvi': ingestion.ingest_ndvi_data(bbox, start_date, end_date),
            'soil_moisture': ingestion.ingest_soil_moisture_data(bbox, start_date, end_date),
            'rainfall': ingestion.ingest_rainfall_data(bbox, start_date, end_date)
        }
        return results
    finally:
        ingestion.close()
