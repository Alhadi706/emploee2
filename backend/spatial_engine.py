"""
Professional Spatial Engine for GIS Module
Replaces missing process_spatial_file with comprehensive KMZ/KML/Shapefile support
"""

from brain.kml_kmz_parser import parse_kml_kmz_file
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)


def process_spatial_file(content: bytes, filename: str) -> Dict[str, Any]:
    """
    Enhanced spatial file processor
    
    Supports:
    - KML/KMZ: Professional parsing with distance calculation
    - Shapefile: Coming soon
    - DXF: Coming soon
    - GeoJSON: Direct pass-through
    
    Returns:
        {
            'geojson': dict,
            'summary': str (English),
            'report_ar': str (Arabic),
            'building_insights': dict (optional),
            'ai_metadata': dict (for SovereignBrain)
        }
    """
    
    filename_lower = filename.lower()
    
    # ═══════════════════════════════════════════════════════════
    # PATH 1: KML/KMZ Files - Professional Processing
    # ═══════════════════════════════════════════════════════════
    if filename_lower.endswith(('.kml', '.kmz')):
        logger.info(f"🗺️ Processing KML/KMZ file: {filename}")
        
        result = parse_kml_kmz_file(content, filename)
        
        if not result['success']:
            return {
                'geojson': {"type": "FeatureCollection", "features": []},
                'summary': f"Error: {result.get('error', 'Unknown error')}",
                'report_ar': result.get('message_ar', 'فشل معالجة الملف'),
                'error': result.get('error')
            }
        
        # Extract AI-ready metadata
        metadata = result.get('metadata', {})
        geojson = result.get('geojson', {})
        feature_count = result.get('feature_count', 0)
        
        # Build English summary
        summary = f"KML/KMZ File: {filename}\n"
        summary += f"Total Features: {feature_count}\n"
        
        feature_types = metadata.get('feature_types_count', {})
        if feature_types:
            summary += f"Feature Types:\n"
            for ftype, count in feature_types.items():
                summary += f"  - {ftype}: {count}\n"
        
        total_distance = metadata.get('total_distance_km', 0)
        if total_distance > 0:
            summary += f"Total Path Length: {total_distance:.2f} km\n"
        
        linestrings = metadata.get('linestrings', [])
        if linestrings:
            summary += "LineString Details:\n"
            for ls in linestrings[:5]:  # Show first 5
                summary += f"  - {ls['name']}: {ls['length_km']:.2f} km\n"
        
        bounds = metadata.get('bounds', {})
        if bounds and 'minLat' in bounds:
            summary += f"Geographic Bounds:\n"
            summary += f"  Latitude: {bounds['minLat']:.4f} to {bounds['maxLat']:.4f}\n"
            summary += f"  Longitude: {bounds['minLon']:.4f} to {bounds['maxLon']:.4f}\n"
        
        # Build Arabic report
        report_ar = result.get('ai_summary', '')
        
        # CRITICAL: Validate coordinates for Libya
        if bounds and 'minLat' in bounds:
            libya_warning = _validate_libya_coordinates(bounds)
            if libya_warning:
                summary += f"\n⚠️ {libya_warning}"
                report_ar += f"\n\n⚠️ {libya_warning}"
        
        return {
            'geojson': geojson,
            'summary': summary,
            'report_ar': report_ar,
            'ai_metadata': metadata,
            'file_type': 'KML/KMZ',
            'feature_count': feature_count,
            'coordinate_system': 'WGS84'
        }
    
    # ═══════════════════════════════════════════════════════════
    # PATH 2: Shapefile (.shp in .zip)
    # ═══════════════════════════════════════════════════════════
    elif filename_lower.endswith('.zip'):
        logger.info(f"🗺️ Processing Shapefile ZIP: {filename}")
        
        try:
            from shapefile_processor import process_shapefile_zip
            return process_shapefile_zip(content, filename)
        except ImportError:
            logger.warning("Shapefile processor not available, using fallback")
            return _shapefile_fallback(content, filename)
    
    # ═══════════════════════════════════════════════════════════
    # PATH 3: DXF Files (AutoCAD)
    # ═══════════════════════════════════════════════════════════
    elif filename_lower.endswith('.dxf'):
        logger.info(f"🗺️ Processing DXF file: {filename}")
        
        return {
            'geojson': {"type": "FeatureCollection", "features": []},
            'summary': "DXF support coming soon",
            'report_ar': "دعم ملفات DXF قريباً",
            'error': 'DXF_NOT_IMPLEMENTED'
        }
    
    # ═══════════════════════════════════════════════════════════
    # PATH 4: Unknown format
    # ═══════════════════════════════════════════════════════════
    else:
        return {
            'geojson': {"type": "FeatureCollection", "features": []},
            'summary': f"Unsupported file format: {filename}",
            'report_ar': f"صيغة ملف غير مدعومة: {filename}",
            'error': 'UNSUPPORTED_FORMAT'
        }


def _validate_libya_coordinates(bounds: Dict[str, float]) -> str:
    """
    Validate that coordinates fall within Libya's bounding box
    
    Libya bounds (approximate):
    - Longitude: 9.3° E to 25.2° E
    - Latitude: 19.5° N to 33.2° N
    
    Returns warning message if coordinates are outside Libya
    """
    libya_lon_min, libya_lon_max = 9.3, 25.2
    libya_lat_min, libya_lat_max = 19.5, 33.2
    
    min_lon = bounds.get('minLon', 0)
    max_lon = bounds.get('maxLon', 0)
    min_lat = bounds.get('minLat', 0)
    max_lat = bounds.get('maxLat', 0)
    
    # Check if completely outside Libya
    if (max_lon < libya_lon_min or min_lon > libya_lon_max or 
        max_lat < libya_lat_min or min_lat > libya_lat_max):
        
        # Determine where it actually is
        if max_lon < libya_lon_min:
            location = "غرب ليبيا (ربما تونس أو الجزائر)"
        elif min_lon > libya_lon_max:
            location = "شرق ليبيا (ربما مصر)"
        elif max_lat < libya_lat_min:
            location = "جنوب ليبيا (ربما تشاد أو النيجر)"
        elif min_lat > libya_lat_max:
            location = "شمال ليبيا (في البحر المتوسط)"
        else:
            location = "غير معروف"
        
        return (f"تحذير: الإحداثيات تقع خارج ليبيا! "
                f"الموقع الفعلي: {location}\n"
                f"إحداثيات الملف: ({min_lon:.2f}, {min_lat:.2f}) إلى ({max_lon:.2f}, {max_lat:.2f})\n"
                f"قد يكون هناك خطأ في ترتيب الإحداثيات (lat/lon مقلوب) أو نظام الإسقاط.")
    
    # Partially overlaps
    elif (min_lon < libya_lon_min or max_lon > libya_lon_max or
          min_lat < libya_lat_min or max_lat > libya_lat_max):
        return ("ملاحظة: بعض الإحداثيات قد تكون خارج حدود ليبيا. "
                "يرجى التحقق من صحة البيانات.")
    
    # All good!
    return ""


def _shapefile_fallback(content: bytes, filename: str) -> Dict[str, Any]:
    """
    Fallback shapefile processor using pyshp
    """
    try:
        import zipfile
        import io
        import shapefile
        
        features = []
        
        with zipfile.ZipFile(io.BytesIO(content)) as zf:
            # Find .shp file
            shp_files = [f for f in zf.namelist() if f.endswith('.shp')]
            if not shp_files:
                raise ValueError("No .shp file found in ZIP")
            
            # Extract all related files
            shp_name = shp_files[0].replace('.shp', '')
            shp_data = zf.read(f"{shp_name}.shp")
            
            # Try to read
            with shapefile.Reader(shp=io.BytesIO(shp_data)) as sf:
                for shape_record in sf.shapeRecords():
                    geom = shape_record.shape.__geo_interface__
                    props = shape_record.record.as_dict()
                    
                    features.append({
                        "type": "Feature",
                        "geometry": geom,
                        "properties": props
                    })
        
        geojson = {"type": "FeatureCollection", "features": features}
        
        return {
            'geojson': geojson,
            'summary': f"Shapefile: {filename}\nFeatures: {len(features)}",
            'report_ar': f"ملف Shapefile: {filename}\nالعناصر: {len(features)}",
            'feature_count': len(features),
            'file_type': 'Shapefile'
        }
        
    except Exception as e:
        logger.error(f"Shapefile fallback failed: {e}")
        return {
            'geojson': {"type": "FeatureCollection", "features": []},
            'summary': f"Shapefile error: {str(e)}",
            'report_ar': f"خطأ في معالجة Shapefile: {str(e)}",
            'error': str(e)
        }
