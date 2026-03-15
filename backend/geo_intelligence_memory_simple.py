"""
Geo Intelligence Memory - Simplified In-Memory Version
Phase 25: Real end-to-end test without PostgreSQL dependency
Stores analysis in JSON files for testing purposes
"""

import json
import os
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class GeoIntelligenceMemorySimple:
    """
    Simplified in-memory storage for geo intelligence
    Uses JSON files instead of PostgreSQL for testing
    """
    
    def __init__(self, storage_dir: str = None):
        """Initialize simple file-based storage"""
        if storage_dir is None:
            storage_dir = "/home/alhadi/digital_employees/backend/geo_memory_data"
        
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        self.analyses_file = self.storage_dir / "analyses.json"
        self.alerts_file = self.storage_dir / "environmental_alerts.json"
        self.queries_file = self.storage_dir / "authority_queries.json"
        
        # Initialize files if they don't exist
        for file in [self.analyses_file, self.alerts_file, self.queries_file]:
            if not file.exists():
                with open(file, 'w') as f:
                    json.dump([], f)
        
        logger.info(f"GeoIntelligenceMemorySimple initialized: {storage_dir}")
    
    def _load_analyses(self) -> List[Dict]:
        """Load all analyses from JSON"""
        with open(self.analyses_file, 'r') as f:
            return json.load(f)
    
    def _save_analyses(self, analyses: List[Dict]):
        """Save analyses to JSON"""
        with open(self.analyses_file, 'w') as f:
            json.dump(analyses, f, indent=2, default=str)
    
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
        change_detection: Dict = None,
        confidence: float = 1.0,
        analysis_metadata: Dict = None
    ) -> int:
        """Store satellite analysis results"""
        
        analyses = self._load_analyses()
        
        # Generate ID
        analysis_id = len(analyses) + 1
        
        # Environmental alerts detection
        env_alert_veg_loss = False
        env_alert_fire = False
        priority = 'normal'
        
        if ndvi_stats and ndvi_stats.get('mean', 0) < 0.3:
            env_alert_veg_loss = True
            priority = 'high'
        
        if nbr_stats and nbr_stats.get('mean', 0) < -0.1:
            env_alert_fire = True
            priority = 'critical'
        
        # Create record
        record = {
            'id': analysis_id,
            'location_name': location_name,
            'center_lat': center_lat,
            'center_lon': center_lon,
            'radius_km': radius_km,
            'satellite_source': satellite_source,
            'image_id': image_id,
            'acquisition_date': acquisition_date.isoformat() if isinstance(acquisition_date, datetime) else acquisition_date,
            'cloud_cover_pct': cloud_cover_pct,
            'ndvi_stats': ndvi_stats or {},
            'ndwi_stats': ndwi_stats or {},
            'nbr_stats': nbr_stats or {},
            'change_detection': change_detection or {},
            'analysis_confidence': confidence,
            'env_alert_vegetation_loss': env_alert_veg_loss,
           'env_alert_fire_risk': env_alert_fire,
            'priority_level': priority,
            'created_at': datetime.now().isoformat(),
            'metadata': analysis_metadata or {}
        }
        
        analyses.append(record)
        self._save_analyses(analyses)
        
        logger.info(f"Stored analysis #{analysis_id} for {location_name}")
        
        # Store environmental alert if needed
        if env_alert_veg_loss or env_alert_fire:
            self._store_environmental_alert(
                analysis_id, center_lat, center_lon,
                'vegetation_loss' if env_alert_veg_loss else 'fire_risk',
                priority
            )
        
        return analysis_id
    
    def _store_environmental_alert(
        self, analysis_id: int, lat: float, lon: float,
        alert_type: str, severity: str
    ):
        """Store environmental alert"""
        with open(self.alerts_file, 'r') as f:
            alerts = json.load(f)
        
        alert = {
            'id': len(alerts) + 1,
            'analysis_id': analysis_id,
            'alert_type': alert_type,
            'severity': severity,
            'center_lat': lat,
            'center_lon': lon,
            'description_ar': f'تنبيه {alert_type}',
            'require_immediate_action': severity == 'critical',
            'alert_raised_at': datetime.now().isoformat(),
            'resolved_at': None
        }
        
        alerts.append(alert)
        
        with open(self.alerts_file, 'w') as f:
            json.dump(alerts, f, indent=2)
    
    def get_latest_analysis(
        self,
        center_lat: float,
        center_lon: float,
        radius_km: float,
        max_age_days: int = 30
    ) -> Optional[Dict]:
        """Get most recent analysis for location"""
        
        analyses = self._load_analyses()
        
        # Filter by location
        matches = [
            a for a in analyses
            if abs(a['center_lat'] - center_lat) < 0.01
            and abs(a['center_lon'] - center_lon) < 0.01
            and abs(a['radius_km'] - radius_km) < 0.1
        ]
        
        if not matches:
            return None
        
        # Sort by date, newest first
        matches.sort(
            key=lambda x: x['acquisition_date'],
            reverse=True
        )
        
        latest = matches[0]
        
        # Check age
        acq_date = datetime.fromisoformat(latest['acquisition_date'].replace('Z', '+00:00'))
        age_days = (datetime.now() - acq_date.replace(tzinfo=None)).days
        
        if age_days > max_age_days:
            return None
        
        return latest
    
    def needs_refresh(
        self,
        center_lat: float,
        center_lon: float,
        radius_km: float,
        authority_type: str = 'default'
    ) -> Tuple[bool, str]:
        """Determine if new analysis is required"""
        
        # Set refresh policy based on authority type
        if authority_type == 'environment':
            max_age_days = 5
        elif authority_type == 'agriculture':
            max_age_days = 7
        elif authority_type == 'municipality':
            max_age_days = 14
        elif authority_type == 'housing':
            max_age_days = 30
        else:
            max_age_days = 14
        
        # Check for existing analysis
        latest = self.get_latest_analysis(
            center_lat, center_lon, radius_km, max_age_days=max_age_days
        )
        
        if latest is None:
            return True, "No recent analysis found"
        
        # Check if there are active environmental alerts
        if authority_type == 'environment':
            with open(self.alerts_file, 'r') as f:
                alerts = json.load(f)
            
            active_alerts = [
                a for a in alerts
                if abs(a['center_lat'] - center_lat) < 0.01
                and abs(a['center_lon'] - center_lon) < 0.01
                and a['resolved_at'] is None
                and a['severity'] in ['critical', 'high']
            ]
            
            if active_alerts:
                acq_date = datetime.fromisoformat(latest['acquisition_date'].replace('Z', '+00:00'))
                age_days = (datetime.now() - acq_date.replace(tzinfo=None)).days
                return True, f"Environmental alert active (last analysis: {age_days} days ago)"
        
        return False, "Recent analysis available"
    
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
        """Log authority query"""
        
        with open(self.queries_file, 'r') as f:
            queries = json.load(f)
        
        query_id = len(queries) + 1
        
        query = {
            'id': query_id,
            'authority_type': authority_type,
            'location_name': location_name,
            'center_lat': center_lat,
            'center_lon': center_lon,
            'radius_km': radius_km,
            'query_timestamp': datetime.now().isoformat(),
            'records_returned': records_returned,
            'report_generated': True,
            'used_cached': used_cached,
            'triggered_new_analysis': triggered_new_analysis,
            'response_time_ms': response_time_ms
        }
        
        queries.append(query)
        
        with open(self.queries_file, 'w') as f:
            json.dump(queries, f, indent=2)
        
        return query_id
    
    def get_environmental_alerts(
        self, center_lat: float, center_lon: float, active_only: bool = True
    ) -> List[Dict]:
        """Get environmental alerts for location"""
        
        with open(self.alerts_file, 'r') as f:
            alerts = json.load(f)
        
        matches = [
            a for a in alerts
            if abs(a['center_lat'] - center_lat) < 0.01
            and abs(a['center_lon'] - center_lon) < 0.01
        ]
        
        if active_only:
            matches = [a for a in matches if a['resolved_at'] is None]
        
        return matches
    
    def get_all_analyses(self) -> List[Dict]:
        """Get all stored analyses"""
        return self._load_analyses()
    
    def get_stats(self) -> Dict:
        """Get memory statistics"""
        analyses = self._load_analyses()
        
        with open(self.alerts_file, 'r') as f:
            alerts = json.load(f)
        
        with open(self.queries_file, 'r') as f:
            queries = json.load(f)
        
        return {
            'total_analyses': len(analyses),
            'total_alerts': len(alerts),
            'active_alerts': len([a for a in alerts if a['resolved_at'] is None]),
            'total_queries': len(queries),
            'locations_covered': len(set(
                (a['center_lat'], a['center_lon']) for a in analyses
            ))
        }
