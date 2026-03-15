"""
Geo Intelligence Memory Manager - Phase 24
Persistent storage and retrieval of satellite analysis results
Priority: Environment first, never re-analyze unnecessarily
"""

import psycopg2
from psycopg2.extras import RealDictCursor, execute_values
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from shapely.geometry import Point, Polygon
from shapely import wkt
import logging
import os

logger = logging.getLogger(__name__)


class GeoIntelligenceMemory:
    """
    Manages persistent storage of satellite analysis results
    Implements caching, cost control, and environmental priority
    """
    
    def __init__(self, db_connection_string: str = None):
        """Initialize connection to Geo Intelligence Memory"""
        if not db_connection_string:
            db_connection_string = (
                f"dbname={os.getenv('POSTGRES_DB', 'digital_employees')} "
                f"user={os.getenv('POSTGRES_USER', 'alhadi')} "
                f"password={os.getenv('POSTGRES_PASSWORD', '')} "
                f"host={os.getenv('POSTGRES_HOST', 'localhost')} "
                f"port={os.getenv('POSTGRES_PORT', '5433')}"
            )
        
        self.conn_string = db_connection_string
        logger.info("GeoIntelligenceMemory initialized")
    
    def _get_connection(self):
        """Get database connection"""
        return psycopg2.connect(self.conn_string)
    
    def store_analysis(
        self,
        location_name: str,
        center_lat: float,
        center_lon: float,
        radius_km: float,
        satellite_source: str,
        image_id: str,
        acquisition_date: datetime,
        cloud_cover_pct: float,
        ndvi_stats: Dict[str, float] = None,
        ndwi_stats: Dict[str, float] = None,
        nbr_stats: Dict[str, float] = None,
        change_detection: Dict[str, any] = None,
        confidence: float = 1.0,
        analysis_metadata: Dict = None
    ) -> int:
        """
        Store satellite analysis results in memory
        Returns: analysis record ID
        """
        conn = self._get_connection()
        try:
            with conn.cursor() as cur:
                # Create polygon geometry
                # Simple circle approximation (for real use, use proper buffer)
                geom_wkt = f"POLYGON(({center_lon} {center_lat}, {center_lon+0.01} {center_lat}, {center_lon} {center_lat+0.01}, {center_lon} {center_lat}))"
                
                # Environmental alerts detection
                env_alert_veg_loss = False
                env_alert_fire = False
                env_alert_water = False
                priority = 'normal'
                
                if ndvi_stats:
                    # Vegetation loss alert if mean < 0.3 or significant decrease
                    if ndvi_stats.get('mean', 0) < 0.3:
                        env_alert_veg_loss = True
                        priority = 'high'
                    
                    if change_detection and change_detection.get('vegetation_change_pct', 0) < -20:
                        env_alert_veg_loss = True
                        priority = 'critical'
                
                if nbr_stats:
                    # Fire risk if NBR is low (burned areas)
                    if nbr_stats.get('mean', 0) < -0.1:
                        env_alert_fire = True
                        priority = 'critical'
                
                if ndwi_stats:
                    # Water stress if NDWI drops significantly
                    if change_detection and change_detection.get('water_change_detected'):
                        env_alert_water = True
                        priority = 'high'
                
                # Insert analysis
                query = """
                    INSERT INTO geo_intelligence_memory (
                        location_name, center_lat, center_lon, radius_km, geometry,
                        satellite_source, image_id, acquisition_date, cloud_cover_pct,
                        ndvi_min, ndvi_max, ndvi_mean, ndvi_std,
                        ndwi_min, ndwi_max, ndwi_mean,
                        nbr_min, nbr_max, nbr_mean,
                        has_change_detection, vegetation_change_pct,
                        urban_change_detected, water_change_detected,
                        analysis_confidence, spatial_resolution_m,
                        analysis_type, priority_level,
                        env_alert_vegetation_loss, env_alert_fire_risk, env_alert_water_stress
                    ) VALUES (
                        %s, %s, %s, %s, ST_GeomFromText(%s, 4326),
                        %s, %s, %s, %s,
                        %s, %s, %s, %s,
                        %s, %s, %s,
                        %s, %s, %s,
                        %s, %s, %s, %s,
                        %s, %s,
                        %s, %s,
                        %s, %s, %s
                    )
                    ON CONFLICT (center_lat, center_lon, radius_km, image_id) 
                    DO UPDATE SET analyzed_at = CURRENT_TIMESTAMP
                    RETURNING id
                """
                
                values = (
                    location_name, center_lat, center_lon, radius_km, geom_wkt,
                    satellite_source, image_id, acquisition_date, cloud_cover_pct,
                    ndvi_stats.get('min') if ndvi_stats else None,
                    ndvi_stats.get('max') if ndvi_stats else None,
                    ndvi_stats.get('mean') if ndvi_stats else None,
                    ndvi_stats.get('std') if ndvi_stats else None,
                    ndwi_stats.get('min') if ndwi_stats else None,
                    ndwi_stats.get('max') if ndwi_stats else None,
                    ndwi_stats.get('mean') if ndwi_stats else None,
                    nbr_stats.get('min') if nbr_stats else None,
                    nbr_stats.get('max') if nbr_stats else None,
                    nbr_stats.get('mean') if nbr_stats else None,
                    change_detection is not None,
                    change_detection.get('vegetation_change_pct') if change_detection else None,
                    change_detection.get('urban_change_detected', False) if change_detection else False,
                    change_detection.get('water_change_detected', False) if change_detection else False,
                    confidence,
                    10.0,  # Sentinel-2 resolution
                    'full',
                    priority,
                    env_alert_veg_loss, env_alert_fire, env_alert_water
                )
                
                cur.execute(query, values)
                analysis_id = cur.fetchone()[0]
                
                # Raise environmental alerts if needed
                if env_alert_veg_loss or env_alert_fire or env_alert_water:
                    self._raise_environmental_alert(
                        cur, analysis_id, location_name, center_lat, center_lon,
                        env_alert_veg_loss, env_alert_fire, env_alert_water,
                        change_detection, ndvi_stats, nbr_stats
                    )
                
                conn.commit()
                logger.info(f"Stored analysis {analysis_id} for {location_name} (priority: {priority})")
                return analysis_id
                
        except Exception as e:
            conn.rollback()
            logger.error(f"Failed to store analysis: {e}")
            raise
        finally:
            conn.close()
    
    def _raise_environmental_alert(
        self, cur, intelligence_memory_id, location_name, lat, lon,
        veg_loss, fire_risk, water_stress, change_detection, ndvi_stats, nbr_stats
    ):
        """Create environmental alert record"""
        alert_type = None
        severity = 'medium'
        description = ""
        
        if fire_risk:
            alert_type = 'fire_detected'
            severity = 'critical'
            description = "تم اكتشاف مؤشرات حريق أو منطقة محترقة من صور الأقمار الصناعية"
        elif veg_loss:
            alert_type = 'vegetation_loss'
            veg_change = change_detection.get('vegetation_change_pct', 0) if change_detection else 0
            if veg_change < -30:
                severity = 'critical'
                description = f"فقدان نباتي حاد: {abs(veg_change):.1f}% من المساحة"
            else:
                severity = 'high'
                description = "تراجع في الغطاء النباتي يتطلب مراقبة"
        elif water_stress:
            alert_type = 'water_stress'
            severity = 'high'
            description = "تغيرات في المسطحات المائية تشير إلى إجهاد مائي"
        
        if alert_type:
            query = """
                INSERT INTO environmental_alerts (
                    intelligence_memory_id, alert_type, severity,
                    location_name, center_lat, center_lon,
                    vegetation_loss_pct, fire_risk_score,
                    description_ar, require_immediate_action
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            veg_loss_pct = change_detection.get('vegetation_change_pct') if change_detection else 0
            fire_score = abs(nbr_stats.get('mean', 0)) * 100 if nbr_stats else 0
            
            cur.execute(query, (
                intelligence_memory_id, alert_type, severity,
                location_name, lat, lon,
                veg_loss_pct, fire_score,
                description,
                severity == 'critical'
            ))
            
            logger.warning(f"🚨 Environmental Alert: {alert_type} ({severity}) at {location_name}")
    
    def get_latest_analysis(
        self,
        center_lat: float,
        center_lon: float,
        radius_km: float,
        max_age_days: int = 14
    ) -> Optional[Dict]:
        """
        Retrieve latest analysis for a location
        Returns None if no recent analysis exists
        """
        conn = self._get_connection()
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                query = """
                    SELECT *
                    FROM geo_intelligence_memory
                    WHERE center_lat = %s
                      AND center_lon = %s
                      AND radius_km = %s
                      AND acquisition_date >= CURRENT_TIMESTAMP - INTERVAL '%s days'
                    ORDER BY acquisition_date DESC
                    LIMIT 1
                """
                
                cur.execute(query, (center_lat, center_lon, radius_km, max_age_days))
                result = cur.fetchone()
                
                if result:
                    return dict(result)
                return None
                
        finally:
            conn.close()
    
    def needs_refresh(
        self,
        center_lat: float,
        center_lon: float,
        radius_km: float,
        authority_type: str = 'default'
    ) -> Tuple[bool, str]:
        """
        Determine if new analysis is required
        Returns: (needs_refresh: bool, reason: str)
        """
        conn = self._get_connection()
        try:
            with conn.cursor() as cur:
                # Use PostgreSQL function
                cur.execute(
                    "SELECT needs_refresh(%s, %s, %s, %s)",
                    (center_lat, center_lon, radius_km, authority_type)
                )
                needs_refresh = cur.fetchone()[0]
                
                if needs_refresh:
                    # Determine reason
                    cur.execute("""
                        SELECT acquisition_date
                        FROM geo_intelligence_memory
                        WHERE center_lat = %s AND center_lon = %s AND radius_km = %s
                        ORDER BY acquisition_date DESC
                        LIMIT 1
                    """, (center_lat, center_lon, radius_km))
                    
                    result = cur.fetchone()
                    if result is None:
                        return True, "No analysis exists"
                    
                    last_date = result[0]
                    age_days = (datetime.now() - last_date.replace(tzinfo=None)).days
                    
                    # Check for environmental alerts
                    cur.execute("""
                        SELECT COUNT(*)
                        FROM environmental_alerts
                        WHERE center_lat = %s AND center_lon = %s
                          AND resolved_at IS NULL
                          AND severity IN ('critical', 'high')
                    """, (center_lat, center_lon))
                    
                    alert_count = cur.fetchone()[0]
                    
                    if alert_count > 0 and authority_type == 'environment':
                        return True, f"Environmental alert active (last analysis: {age_days} days ago)"
                    
                    return True, f"Analysis too old ({age_days} days)"
                else:
                    return False, "Recent analysis available"
                    
        finally:
            conn.close()
    
    def log_authority_query(
        self,
        authority_type: str,
        location_name: str,
        center_lat: float,
        center_lon: float,
        radius_km: float,
        records_returned: int,
        used_cached: bool,
        triggered_new_analysis: bool,
        response_time_ms: int = 0
    ) -> int:
        """Log authority query for analytics"""
        conn = self._get_connection()
        try:
            with conn.cursor() as cur:
                query = """
                    INSERT INTO authority_query_log (
                        authority_type, location_name,
                        center_lat, center_lon, radius_km,
                        analysis_records_returned, report_generated,
                        used_cached_data, triggered_new_analysis,
                        response_time_ms
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id
                """
                
                cur.execute(query, (
                    authority_type, location_name,
                    center_lat, center_lon, radius_km,
                    records_returned, True,
                    used_cached, triggered_new_analysis,
                    response_time_ms
                ))
                
                log_id = cur.fetchone()[0]
                conn.commit()
                return log_id
        finally:
            conn.close()
    
    def get_active_environmental_alerts(
        self,
        center_lat: float = None,
        center_lon: float = None,
        severity: str = None
    ) -> List[Dict]:
        """Get active environmental alerts (optionally filtered)"""
        conn = self._get_connection()
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                query = "SELECT * FROM active_environmental_alerts WHERE 1=1"
                params = []
                
                if center_lat and center_lon:
                    query += " AND center_lat = %s AND center_lon = %s"
                    params.extend([center_lat, center_lon])
                
                if severity:
                    query += " AND severity = %s"
                    params.append(severity)
                
                query += " ORDER BY severity DESC, alert_raised_at DESC"
                
                cur.execute(query, params)
                return [dict(row) for row in cur.fetchall()]
        finally:
            conn.close()
    
    def get_analysis_history(
        self,
        center_lat: float,
        center_lon: float,
        radius_km: float,
        limit: int = 10
    ) -> List[Dict]:
        """Get analysis history for a location (for change detection)"""
        conn = self._get_connection()
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                query = """
                    SELECT *
                    FROM geo_intelligence_memory
                    WHERE center_lat = %s
                      AND center_lon = %s
                      AND radius_km = %s
                    ORDER BY acquisition_date DESC
                    LIMIT %s
                """
                
                cur.execute(query, (center_lat, center_lon, radius_km, limit))
                return [dict(row) for row in cur.fetchall()]
        finally:
            conn.close()
