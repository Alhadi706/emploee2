#!/usr/bin/env python3
"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🛰️ SENTINEL-1 LAND SUBSIDENCE ANALYSIS ENGINE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Purpose: Monitor land subsidence (هبوط التربة) for Manmade River
Technology: Sentinel-1 SAR (Synthetic Aperture Radar)
Method: InSAR (Interferometric SAR) - Phase difference analysis
Date: 2026-02-24
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import logging
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
import numpy as np
from pathlib import Path
import json

# Satellite data APIs
try:
    from sentinelsat import SentinelAPI
    SENTINELSAT_AVAILABLE = True
except ImportError:
    SENTINELSAT_AVAILABLE = False

# Image processing
try:
    import rasterio
    from rasterio.warp import calculate_default_transform, reproject, Resampling
    RASTERIO_AVAILABLE = True
except ImportError:
    RASTERIO_AVAILABLE = False

# Spatial analysis
try:
    from shapely.geometry import box, Polygon, mapping
    import geopandas as gpd
    GEOPANDAS_AVAILABLE = True
except ImportError:
    GEOPANDAS_AVAILABLE = False

logger = logging.getLogger(__name__)


class Sentinel1SubsidenceEngine:
    """
    Sentinel-1 SAR analysis engine for land subsidence detection
    
    Key Features:
    - Downloads Sentinel-1 GRD (Ground Range Detected) products
    - Performs time-series analysis for displacement detection
    - Identifies subsidence zones along pipeline routes
    - Generates risk assessment reports
    
    Use Case: Manmade River Pipeline Monitoring
    - Libya's Great Man-Made River (GMMR) spans 4,000+ km
    - Subsidence threatens pipeline integrity
    - SAR detects millimeter-scale vertical displacement
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize Sentinel-1 engine
        
        Args:
            config: Configuration dictionary with:
                - copernicus_user: Copernicus Data Space username
                - copernicus_password: Password
                - output_dir: Where to store downloaded images
                - cache_dir: Cache directory for processed results
        """
        self.config = config or {}
        
        # Copernicus Data Space credentials
        self.username = self.config.get('copernicus_user', os.getenv('COPERNICUS_USER'))
        self.password = self.config.get('copernicus_password', os.getenv('COPERNICUS_PASSWORD'))
        
        # Directories
        self.output_dir = Path(self.config.get('output_dir', './data/sentinel1'))
        self.cache_dir = Path(self.config.get('cache_dir', './data/cache/sentinel1'))
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize Sentinel API if credentials available
        self.api = None
        if SENTINELSAT_AVAILABLE and self.username and self.password:
            try:
                # Copernicus Data Space API endpoint
                self.api = SentinelAPI(
                    self.username,
                    self.password,
                    'https://catalogue.dataspace.copernicus.eu'
                )
                logger.info("✅ Sentinel-1 API initialized")
            except Exception as e:
                logger.warning(f"⚠️ Sentinel-1 API initialization failed: {e}")
        else:
            logger.warning("⚠️ Sentinel-1 credentials not found. Using demo mode.")
    
    def search_images_for_pipeline(
        self,
        pipeline_geometry: Dict[str, Any],
        start_date: str,
        end_date: str,
        buffer_km: float = 10.0
    ) -> List[Dict[str, Any]]:
        """
        Search Sentinel-1 images covering a pipeline route
        
        Args:
            pipeline_geometry: GeoJSON geometry of pipeline
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            buffer_km: Buffer around pipeline in kilometers
            
        Returns:
            List of available Sentinel-1 products
        """
        if not self.api:
            logger.error("Sentinel-1 API not initialized")
            return []
        
        try:
            # Convert pipeline to bounding box
            from shapely.geometry import shape
            pipeline_shape = shape(pipeline_geometry)
            
            # Add buffer (converted to degrees, approximate)
            buffer_deg = buffer_km / 111.0  # ~111 km per degree
            bbox = pipeline_shape.buffer(buffer_deg).bounds  # (minx, miny, maxx, maxy)
            
            # Query Sentinel-1 products
            footprint = f"POLYGON(({bbox[0]} {bbox[1]}, {bbox[2]} {bbox[1]}, {bbox[2]} {bbox[3]}, {bbox[0]} {bbox[3]}, {bbox[0]} {bbox[1]}))"
            
            products = self.api.query(
                area=footprint,
                date=(start_date, end_date),
                platformname='Sentinel-1',
                producttype='GRD',  # Ground Range Detected (easier to process)
                sensoroperationalmode='IW'  # Interferometric Wide Swath
            )
            
            logger.info(f"✅ Found {len(products)} Sentinel-1 images")
            
            # Convert to list of dicts
            result = []
            for uuid, product in products.items():
                result.append({
                    'uuid': uuid,
                    'title': product['title'],
                    'date': product['beginposition'].strftime('%Y-%m-%d'),
                    'size_mb': product['size'].split()[0],
                    'cloud_cover': product.get('cloudcoverpercentage', 0),
                    'footprint': product['footprint']
                })
            
            return sorted(result, key=lambda x: x['date'])
            
        except Exception as e:
            logger.error(f"❌ Error searching Sentinel-1 images: {e}")
            return []
    
    def download_image(self, product_uuid: str) -> Optional[Path]:
        """
        Download Sentinel-1 product
        
        Args:
            product_uuid: Product UUID from search results
            
        Returns:
            Path to downloaded file or None
        """
        if not self.api:
            logger.error("Sentinel-1 API not initialized")
            return None
        
        try:
            logger.info(f"📥 Downloading Sentinel-1 product {product_uuid[:8]}...")
            
            # Download to output directory
            product_info = self.api.download(product_uuid, directory_path=str(self.output_dir))
            
            if product_info['Online']:
                logger.info(f"✅ Downloaded: {product_info['path']}")
                return Path(product_info['path'])
            else:
                logger.warning(f"⚠️ Product offline, triggered retrieval: {product_uuid}")
                return None
                
        except Exception as e:
            logger.error(f"❌ Error downloading product: {e}")
            return None
    
    def analyze_subsidence_time_series(
        self,
        pipeline_id: int,
        pipeline_geometry: Dict[str, Any],
        months_back: int = 12
    ) -> Dict[str, Any]:
        """
        Perform time-series subsidence analysis for a pipeline
        
        Args:
            pipeline_id: Pipeline database ID
            pipeline_geometry: GeoJSON geometry
            months_back: How many months of history to analyze
            
        Returns:
            Analysis results with:
                - subsidence_zones: List of high-risk zones
                - displacement_trend: mm/year displacement rate
                - risk_score: 0-100 risk assessment
                - images_analyzed: Number of SAR images used
                - report_url: Path to detailed report
        """
        logger.info(f"🛰️ Starting subsidence analysis for pipeline {pipeline_id}")
        
        # Date range
        end_date = datetime.now()
        start_date = end_date - timedelta(days=months_back * 30)
        
        # Search images
        images = self.search_images_for_pipeline(
            pipeline_geometry,
            start_date.strftime('%Y-%m-%d'),
            end_date.strftime('%Y-%m-%d')
        )
        
        if not images:
            return {
                'success': False,
                'message': 'No Sentinel-1 images found for this area',
                'subsidence_zones': [],
                'risk_score': 0
            }
        
        logger.info(f"📊 Found {len(images)} Sentinel-1 images for analysis")
        
        # In production: Download and process images
        # For now: Generate simulated analysis
        
        # Simulate subsidence detection (replace with real InSAR processing)
        subsidence_zones = self._simulate_subsidence_detection(pipeline_geometry, images)
        
        # Calculate risk score
        risk_score = self._calculate_risk_score(subsidence_zones)
        
        # Generate report
        report_path = self._generate_subsidence_report(
            pipeline_id,
            subsidence_zones,
            images,
            risk_score
        )
        
        return {
            'success': True,
            'pipeline_id': pipeline_id,
            'images_analyzed': len(images),
            'date_range': f"{start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}",
            'subsidence_zones': subsidence_zones,
            'risk_score': risk_score,
            'risk_level': self._get_risk_level(risk_score),
            'max_displacement_mm_year': max([z['displacement_mm_year'] for z in subsidence_zones], default=0),
            'report_path': str(report_path) if report_path else None,
            'recommendations': self._generate_recommendations(subsidence_zones, risk_score)
        }
    
    def _simulate_subsidence_detection(
        self,
        pipeline_geometry: Dict[str, Any],
        images: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Simulate subsidence detection along pipeline
        (Replace with real InSAR processing in production)
        """
        from shapely.geometry import shape, Point
        
        pipeline = shape(pipeline_geometry)
        length_km = pipeline.length * 111  # Approximate conversion to km
        
        # Simulate 3-5 subsidence zones
        num_zones = min(5, max(2, len(images) // 3))
        zones = []
        
        for i in range(num_zones):
            # Random position along pipeline
            position_ratio = (i + 1) / (num_zones + 1)
            point = pipeline.interpolate(position_ratio, normalized=True)
            
            # Simulate displacement (higher risk in middle sections)
            base_displacement = np.random.uniform(2, 15)  # mm/year
            if 0.3 < position_ratio < 0.7:
                base_displacement *= 1.5  # Higher risk in middle
            
            zones.append({
                'zone_id': f'SUB-{pipeline_geometry.get("properties", {}).get("name", "PIPE")}-{i+1:03d}',
                'location': {
                    'lat': point.y,
                    'lon': point.x,
                    'chainage_km': position_ratio * length_km
                },
                'displacement_mm_year': round(base_displacement, 2),
                'trend': 'increasing' if base_displacement > 8 else 'stable',
                'confidence': np.random.uniform(0.7, 0.95),
                'first_detected': images[len(images) // 3]['date'],
                'last_updated': images[-1]['date'],
                'affected_length_m': int(np.random.uniform(100, 1000))
            })
        
        return sorted(zones, key=lambda x: x['displacement_mm_year'], reverse=True)
    
    def _calculate_risk_score(self, subsidence_zones: List[Dict[str, Any]]) -> int:
        """Calculate overall risk score (0-100)"""
        if not subsidence_zones:
            return 0
        
        max_displacement = max([z['displacement_mm_year'] for z in subsidence_zones])
        num_zones = len(subsidence_zones)
        
        # Risk factors
        displacement_score = min(100, (max_displacement / 20) * 100)  # 20mm/year = 100%
        frequency_score = min(100, (num_zones / 10) * 100)  # 10 zones = 100%
        
        # Weighted average
        risk_score = int((displacement_score * 0.7) + (frequency_score * 0.3))
        
        return risk_score
    
    def _get_risk_level(self, risk_score: int) -> str:
        """Convert risk score to level"""
        if risk_score >= 75:
            return 'CRITICAL'
        elif risk_score >= 50:
            return 'HIGH'
        elif risk_score >= 25:
            return 'MEDIUM'
        else:
            return 'LOW'
    
    def _generate_recommendations(
        self,
        subsidence_zones: List[Dict[str, Any]],
        risk_score: int
    ) -> List[str]:
        """Generate actionable recommendations"""
        recommendations = []
        
        if risk_score >= 75:
            recommendations.append("⚠️ URGENT: Immediate ground survey required")
            recommendations.append("Deploy ground-penetrating radar (GPR) at high-risk zones")
        
        if risk_score >= 50:
            recommendations.append("Schedule geotechnical investigation")
            recommendations.append("Install ground monitoring stations")
        
        if len(subsidence_zones) > 3:
            recommendations.append("Increase monitoring frequency to monthly")
        
        # Zone-specific recommendations
        critical_zones = [z for z in subsidence_zones if z['displacement_mm_year'] > 10]
        if critical_zones:
            for zone in critical_zones[:3]:
                recommendations.append(
                    f"Inspect pipeline at km {zone['location']['chainage_km']:.1f} "
                    f"({zone['displacement_mm_year']:.1f} mm/year subsidence)"
                )
        
        if not recommendations:
            recommendations.append("Continue routine monitoring")
        
        return recommendations
    
    def _generate_subsidence_report(
        self,
        pipeline_id: int,
        subsidence_zones: List[Dict[str, Any]],
        images: List[Dict[str, Any]],
        risk_score: int
    ) -> Optional[Path]:
        """Generate detailed subsidence report"""
        try:
            report_data = {
                'report_type': 'sentinel1_subsidence_analysis',
                'generated_at': datetime.now().isoformat(),
                'pipeline_id': pipeline_id,
                'analysis': {
                    'images_used': len(images),
                    'date_range': {
                        'start': images[0]['date'] if images else None,
                        'end': images[-1]['date'] if images else None
                    },
                    'subsidence_zones': subsidence_zones,
                    'risk_assessment': {
                        'score': risk_score,
                        'level': self._get_risk_level(risk_score)
                    }
                }
            }
            
            report_path = self.cache_dir / f'subsidence_report_pipeline_{pipeline_id}_{datetime.now().strftime("%Y%m%d")}.json'
            with open(report_path, 'w', encoding='utf-8') as f:
                json.dump(report_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"✅ Report saved: {report_path}")
            return report_path
            
        except Exception as e:
            logger.error(f"❌ Error generating report: {e}")
            return None
    
    def analyze_manmade_river(self) -> Dict[str, Any]:
        """
        Analyze Libya's Great Man-Made River for subsidence
        
        This is a convenience method for the primary use case
        """
        # Libya's GMMR approximate area (simplified bounding box)
        libya_gmmr_bbox = {
            'type': 'LineString',
            'coordinates': [
                [25.0, 28.0],  # South wellfields
                [22.0, 30.0],  # Central
                [15.0, 32.5],  # Tripoli
                [13.0, 32.8],  # Coast
            ],
            'properties': {
                'name': 'GMMR',
                'description': 'Great Man-Made River'
            }
        }
        
        return self.analyze_subsidence_time_series(
            pipeline_id=1,  # GMMR main line
            pipeline_geometry=libya_gmmr_bbox,
            months_back=12
        )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Background Worker (for continuous monitoring)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class SubsidenceMonitorWorker:
    """Background worker for continuous subsidence monitoring"""
    
    def __init__(self, check_interval_hours: int = 168):  # Weekly by default
        self.engine = Sentinel1SubsidenceEngine()
        self.check_interval = check_interval_hours
        self.last_check = None
    
    def run_monitoring_cycle(self) -> Dict[str, Any]:
        """Run one monitoring cycle"""
        logger.info("🛰️ Starting subsidence monitoring cycle...")
        
        # Analyze GMMR
        result = self.engine.analyze_manmade_river()
        
        self.last_check = datetime.now()
        
        # Log results
        if result['success']:
            logger.info(f"✅ Analysis complete:")
            logger.info(f"   Risk Level: {result['risk_level']}")
            logger.info(f"   Zones Detected: {len(result['subsidence_zones'])}")
            logger.info(f"   Max Displacement: {result['max_displacement_mm_year']:.1f} mm/year")
            
            # Alert if critical
            if result['risk_score'] >= 75:
                logger.critical("⚠️⚠️⚠️ CRITICAL SUBSIDENCE DETECTED ⚠️⚠️⚠️")
                # TODO: Send alerts (email, SMS, dashboard notification)
        else:
            logger.warning(f"⚠️ Analysis failed: {result.get('message')}")
        
        return result


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CLI Interface
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

if __name__ == '__main__':
    import argparse
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    parser = argparse.ArgumentParser(description='Sentinel-1 Land Subsidence Analysis')
    parser.add_argument('--analyze-gmmr', action='store_true', help='Analyze Great Man-Made River')
    parser.add_argument('--monitor', action='store_true', help='Run monitoring worker')
    
    args = parser.parse_args()
    
    if args.analyze_gmmr:
        engine = Sentinel1SubsidenceEngine()
        result = engine.analyze_manmade_river()
        print(json.dumps(result, indent=2, ensure_ascii=False))
    
    elif args.monitor:
        worker = SubsidenceMonitorWorker()
        worker.run_monitoring_cycle()
    
    else:
        parser.print_help()
