"""
Professional KMZ/KML Parser for GIS Module
Handles extraction, parsing, and GeoJSON conversion with AI integration
"""

import zipfile
import io
import logging
from typing import Dict, Any, List, Optional, Tuple
from lxml import etree
from fastkml import kml
from shapely.geometry import Point, LineString, Polygon, mapping
import math

logger = logging.getLogger(__name__)


class KMLKMZParser:
    """
    Professional KMZ/KML Parser with full feature extraction
    
    Features:
    - Extracts doc.kml from KMZ archives
    - Parses Placemarks, LineStrings, Polygons
    - Calculates distances using Haversine formula
    - Converts to GeoJSON with metadata
    - AI-ready structured data output
    """
    
    def __init__(self):
        # Default namespaces (KML 2.2 standard)
        self.namespaces = {
            'kml': 'http://www.opengis.net/kml/2.2',
            'gx': 'http://www.google.com/kml/ext/2.2'
        }
        # Alternative namespaces for compatibility
        self.alt_namespaces = [
            {'kml': 'http://earth.google.com/kml/2.0'},  # Google Earth KML 2.0
            {'kml': 'http://earth.google.com/kml/2.1'},  # Google Earth KML 2.1
            {'kml': 'http://www.opengis.net/kml/2.1'},   # OGC KML 2.1
        ]

        # Debug info for the most recent KMZ extraction (parser is instantiated per request)
        self._last_kmz_kml_path: Optional[str] = None
        self._last_kmz_kml_candidates: List[str] = []
    
    def process_file(self, content: bytes, filename: str) -> Dict[str, Any]:
        """
        Main entry point: Process KML or KMZ file
        
        Args:
            content: File binary content
            filename: Original filename
        
        Returns:
            {
                'success': bool,
                'geojson': dict,
                'metadata': dict (for AI),
                'error': str (if any)
            }
        """
        try:
            # Step 1: Extract KML content
            if filename.lower().endswith('.kmz'):
                kml_content = self._extract_from_kmz(content)
            else:
                kml_content = content
            
            # Step 2: Parse KML
            features, metadata = self._parse_kml(kml_content)
            
            # Step 3: Convert to GeoJSON
            geojson = self._to_geojson(features)

            # Defensive: treat empty output as failure (common with KMZs containing gx:Track
            # or non-standard structures that previously parsed as 0 features).
            if not geojson or not geojson.get('features'):
                debug_meta = {
                    'extracted_kml_path': self._last_kmz_kml_path,
                    'kml_candidates': (self._last_kmz_kml_candidates or [])[:20],
                }
                return {
                    'success': False,
                    'error': 'No valid features extracted from KML/KMZ',
                    'message_ar': 'لم يتم العثور على أي معالم صالحة داخل ملف KML/KMZ',
                    'debug': debug_meta,
                }
            
            # Step 4: Calculate statistics for AI
            stats = self._calculate_statistics(features, geojson)
            metadata.update(stats)

            if filename.lower().endswith('.kmz'):
                metadata.setdefault('kmz', {})
                metadata['kmz'].update({
                    'kml_path': self._last_kmz_kml_path,
                    'kml_candidates': (self._last_kmz_kml_candidates or [])[:20],
                })
            
            return {
                'success': True,
                'geojson': geojson,
                'metadata': metadata,
                'feature_count': len(features),
                'ai_summary': self._generate_ai_summary(metadata)
            }
            
        except Exception as e:
            logger.error(f"KML/KMZ processing error: {e}")
            return {
                'success': False,
                'error': str(e),
                'message_ar': f'فشل معالجة ملف KML/KMZ: {str(e)}'
            }
    
    def _extract_from_kmz(self, content: bytes) -> bytes:
        """
        Extract doc.kml from KMZ (ZIP) archive
        
        KMZ Structure:
        - doc.kml (main file)
        - images/ (optional)
        - models/ (optional)
        """
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as kmz:
                # Try to find doc.kml or any .kml file (case-insensitive)
                names = kmz.namelist()
                kml_files = [f for f in names if f.lower().endswith('.kml')]
                self._last_kmz_kml_candidates = list(kml_files)
                
                if not kml_files:
                    raise ValueError("No KML file found in KMZ archive")
                
                # Prefer doc.kml (any path, any case). Otherwise choose a stable best candidate.
                def _base(path: str) -> str:
                    return path.rsplit('/', 1)[-1]

                doc_candidates = [f for f in kml_files if _base(f).lower() == 'doc.kml']
                if doc_candidates:
                    # If multiple, prefer the shortest (usually root doc.kml)
                    kml_filename = sorted(doc_candidates, key=lambda p: (p.count('/'), len(p)))[0]
                else:
                    # Prefer root-level KMLs, then shortest path
                    root_level = [f for f in kml_files if '/' not in f]
                    pick_from = root_level or kml_files
                    kml_filename = sorted(pick_from, key=lambda p: (p.count('/'), len(p)))[0]

                self._last_kmz_kml_path = kml_filename
                
                logger.info(f"Extracting {kml_filename} from KMZ")
                return kmz.read(kml_filename)
                
        except zipfile.BadZipFile:
            raise ValueError("Invalid KMZ file (not a valid ZIP archive)")
    
    def _parse_kml(self, content: bytes) -> Tuple[List[Dict], Dict]:
        """
        Parse KML content using fastkml
        
        Returns:
            features: List of parsed features
            metadata: Global metadata (bounds, counts, etc.)
        """
        features = []
        metadata = {
            'bounds': {'minLat': 90, 'maxLat': -90, 'minLon': 180, 'maxLon': -180},
            'feature_types': {},
            'placemark_names': [],
            'total_length_km': 0,
            'areas_crossed': []
        }
        
        try:
            # Parse KML using fastkml
            k = kml.KML()
            k.from_string(content)
            
            # Iterate through all features
            # fastkml API differs across versions: features can be a list property or a method.
            for feature in self._iter_fastkml_features(k):
                self._extract_features_recursive(feature, features, metadata)
            
            # Calculate bounds
            if features:
                metadata['bounds'] = self._calculate_bounds(features)
            
            # If fastkml returned no features, try manual parsing
            # (fastkml may succeed but return empty list for older KML versions)
            if not features:
                logger.warning("fastkml returned 0 features, falling back to manual XML parsing")
                return self._parse_kml_manual(content)
            
            return features, metadata
            
        except Exception as e:
            logger.error(f"KML parsing error: {e}")
            # Fallback to manual XML parsing
            return self._parse_kml_manual(content)
    
    def _extract_features_recursive(self, feature, features: List, metadata: Dict):
        """
        Recursively extract features from KML structure
        Handles nested Folders and Documents
        """
        # If feature is a container (Document/Folder), recurse
        child_features = getattr(feature, 'features', None)
        if child_features is not None:
            for child in self._iter_fastkml_features(feature):
                self._extract_features_recursive(child, features, metadata)
        
        # If feature is a Placemark, extract geometry
        elif hasattr(feature, 'geometry') and feature.geometry:
            geom = feature.geometry
            name = getattr(feature, 'name', 'Unnamed')
            description = getattr(feature, 'description', '')
            
            # Extract coordinates and type
            feature_data = {
                'name': name,
                'description': description,
                'geometry': geom,
                'geometry_type': geom.geom_type,
                'coordinates': list(geom.coords) if hasattr(geom, 'coords') else []
            }
            
            # Track metadata
            geom_type = geom.geom_type
            metadata['feature_types'][geom_type] = metadata['feature_types'].get(geom_type, 0) + 1
            metadata['placemark_names'].append(name)
            
            # Calculate length for LineStrings
            if geom_type == 'LineString':
                length_km = self._calculate_haversine_length(list(geom.coords))
                feature_data['length_km'] = length_km
                metadata['total_length_km'] += length_km
            
            features.append(feature_data)

    def _iter_fastkml_features(self, obj):
        """Yield children from fastkml objects across versions."""
        feats = getattr(obj, 'features', None)
        if feats is None:
            return []
        try:
            if callable(feats):
                return list(feats())
            # property that is iterable (list, generator, etc.)
            return list(feats)
        except TypeError:
            return []
    
    def _detect_namespace(self, root) -> Optional[str]:
        """
        Detect the KML namespace from the root element
        Returns the namespace URI or None
        """
        # Try to get namespace from root tag
        if hasattr(root, 'nsmap') and root.nsmap:
            # lxml stores namespaces in nsmap
            # Default namespace is stored with None key
            if None in root.nsmap:
                return root.nsmap[None]
            elif 'kml' in root.nsmap:
                return root.nsmap['kml']
        
        # Try to extract from tag directly
        if hasattr(root, 'tag') and '{' in str(root.tag):
            # Tag format: {namespace}localname
            return str(root.tag).split('}')[0][1:]
        
        # Fallback: try known namespaces
        for ns_dict in self.alt_namespaces:
            if root.find('.//{%s}Document' % ns_dict['kml']) is not None:
                return ns_dict['kml']
        
        return None
    
    def _parse_kml_manual(self, content: bytes) -> Tuple[List[Dict], Dict]:
        """
        Manual XML parsing fallback for complex KML files
        Supports multiple KML namespace versions
        """
        features = []
        metadata = {'bounds': {}, 'feature_types': {}}
        
        try:
            root = etree.fromstring(content)
            
            # Detect actual namespace from the KML root element
            actual_ns = self._detect_namespace(root)
            if actual_ns:
                logger.info(f"Detected KML namespace: {actual_ns}")
                namespaces = {'kml': actual_ns}
            else:
                namespaces = self.namespaces
            
            # Try with detected namespace first
            placemarks = root.xpath('//kml:Placemark', namespaces=namespaces)
            
            # If no placemarks found, try namespace-agnostic search
            if not placemarks:
                logger.warning("No placemarks found with namespace, trying namespace-agnostic search")
                placemarks = root.xpath('//*[local-name()="Placemark"]')
            
            logger.info(f"Found {len(placemarks)} placemarks")
            
            for pm in placemarks:
                # Namespace-agnostic name extraction using xpath
                name_elem_list = pm.xpath('./*[local-name()="name"]')
                name = name_elem_list[0].text if name_elem_list and name_elem_list[0].text else 'Unnamed'
                
                # Extract Point (namespace-agnostic)
                point_list = pm.xpath('.//*[local-name()="Point"]/*[local-name()="coordinates"]')
                if point_list:
                    point = point_list[0]
                    coords = self._parse_coordinates(point.text)
                    if coords:
                        features.append({
                            'name': name,
                            'geometry_type': 'Point',
                            'coordinates': coords[0],
                            'geometry': Point(coords[0])
                        })
                
                # Extract LineString (namespace-agnostic) - including inside MultiGeometry
                linestring_list = pm.xpath('.//*[local-name()="LineString"]/*[local-name()="coordinates"]')
                for linestring in linestring_list:
                    coords = self._parse_coordinates(linestring.text)
                    if coords:
                        length_km = self._calculate_haversine_length(coords)
                        features.append({
                            'name': name,
                            'geometry_type': 'LineString',
                            'coordinates': coords,
                            'geometry': LineString(coords),
                            'length_km': length_km
                        })
                        metadata['total_length_km'] = metadata.get('total_length_km', 0) + length_km
                        
                        # Track in metadata
                        if 'linestrings' not in metadata:
                            metadata['linestrings'] = []
                        metadata['linestrings'].append({'name': name, 'length_km': length_km})

                # Extract gx:Track / Track (common in KMZ exports for center lines)
                track_list = pm.xpath('.//*[local-name()="Track"]')
                for track in track_list:
                    coord_elems = track.xpath('.//*[local-name()="coord"]')
                    track_coords: List[Tuple[float, float]] = []
                    for ce in coord_elems:
                        if not ce.text:
                            continue
                        parts = ce.text.strip().split()
                        if len(parts) >= 2:
                            try:
                                lon = float(parts[0])
                                lat = float(parts[1])
                                track_coords.append((lon, lat))
                            except ValueError:
                                continue
                    if len(track_coords) >= 2:
                        length_km = self._calculate_haversine_length(track_coords)
                        features.append({
                            'name': name,
                            'geometry_type': 'LineString',
                            'coordinates': track_coords,
                            'geometry': LineString(track_coords),
                            'length_km': length_km
                        })
                        metadata['total_length_km'] = metadata.get('total_length_km', 0) + length_km
                
                # Extract Polygon (namespace-agnostic)
                polygon_list = pm.xpath('.//*[local-name()="Polygon"]//*[local-name()="coordinates"]')
                for polygon in polygon_list:
                    coords = self._parse_coordinates(polygon.text)
                    if coords:
                        features.append({
                            'name': name,
                            'geometry_type': 'Polygon',
                            'coordinates': [coords],
                            'geometry': Polygon(coords)
                        })
            
            return features, metadata
            
        except Exception as e:
            logger.error(f"Manual KML parsing failed: {e}")
            raise
    
    def _parse_coordinates(self, coord_text: str) -> List[Tuple[float, float]]:
        """
        Parse KML coordinate string: 'lon,lat,alt lon,lat,alt ...'
        Returns: [(lon, lat), (lon, lat), ...]
        """
        coords = []
        for coord in coord_text.strip().split():
            parts = coord.split(',')
            if len(parts) >= 2:
                try:
                    lon, lat = float(parts[0]), float(parts[1])
                    coords.append((lon, lat))
                except ValueError:
                    continue
        return coords
    
    def _calculate_haversine_length(self, coordinates: List[Tuple[float, float]]) -> float:
        """
        Calculate total length of a LineString using Haversine formula
        
        Formula:
        a = sin²(Δφ/2) + cos φ1 ⋅ cos φ2 ⋅ sin²(Δλ/2)
        c = 2 ⋅ atan2(√a, √(1−a))
        d = R ⋅ c
        
        Returns: length in kilometers
        """
        if len(coordinates) < 2:
            return 0
        
        R = 6371  # Earth radius in km
        total_length = 0
        
        for i in range(len(coordinates) - 1):
            lon1, lat1 = coordinates[i]
            lon2, lat2 = coordinates[i + 1]
            
            # Convert to radians
            φ1 = math.radians(lat1)
            φ2 = math.radians(lat2)
            Δφ = math.radians(lat2 - lat1)
            Δλ = math.radians(lon2 - lon1)
            
            # Haversine formula
            a = math.sin(Δφ/2)**2 + math.cos(φ1) * math.cos(φ2) * math.sin(Δλ/2)**2
            c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
            distance = R * c
            
            total_length += distance
        
        return round(total_length, 2)
    
    def _to_geojson(self, features: List[Dict]) -> Dict:
        """
        Convert parsed features to GeoJSON FeatureCollection
        """
        geojson_features = []
        
        for feat in features:
            geom = feat.get('geometry')
            if not geom:
                continue
            
            # Convert shapely geometry to GeoJSON
            geometry_json = mapping(geom)
            
            # Build properties
            properties = {
                'name': feat.get('name', 'Unnamed'),
                'description': feat.get('description', ''),
                'geometry_type': feat.get('geometry_type')
            }
            
            # Add length for LineStrings
            if 'length_km' in feat:
                properties['length_km'] = feat['length_km']
                properties['length_display'] = f"{feat['length_km']:.2f} كم"
            
            geojson_features.append({
                'type': 'Feature',
                'geometry': geometry_json,
                'properties': properties
            })
        
        return {
            'type': 'FeatureCollection',
            'features': geojson_features
        }
    
    def _calculate_bounds(self, features: List[Dict]) -> Dict:
        """Calculate geographic bounds of all features"""
        bounds = {'minLat': 90, 'maxLat': -90, 'minLon': 180, 'maxLon': -180}
        
        for feat in features:
            coords = feat.get('coordinates', [])
            if not coords:
                continue
            
            # Handle different geometry types
            if feat['geometry_type'] == 'Point':
                coords = [coords]
            elif feat['geometry_type'] == 'Polygon':
                coords = coords[0] if coords else []
            
            for coord in coords:
                lon, lat = coord[0], coord[1]
                bounds['minLon'] = min(bounds['minLon'], lon)
                bounds['maxLon'] = max(bounds['maxLon'], lon)
                bounds['minLat'] = min(bounds['minLat'], lat)
                bounds['maxLat'] = max(bounds['maxLat'], lat)
        
        return bounds
    
    def _calculate_statistics(self, features: List[Dict], geojson: Dict) -> Dict:
        """
        Calculate comprehensive statistics for AI analysis
        """
        stats = {
            'total_features': len(features),
            'feature_types_count': {},
            'total_distance_km': 0,
            'linestrings': [],
            'points': [],
            'polygons': []
        }
        
        for feat in features:
            geom_type = feat.get('geometry_type')
            stats['feature_types_count'][geom_type] = stats['feature_types_count'].get(geom_type, 0) + 1
            
            if geom_type == 'LineString':
                length = feat.get('length_km', 0)
                stats['total_distance_km'] += length
                stats['linestrings'].append({
                    'name': feat.get('name'),
                    'length_km': length
                })
            elif geom_type == 'Point':
                stats['points'].append(feat.get('name'))
            elif geom_type == 'Polygon':
                stats['polygons'].append(feat.get('name'))
        
        return stats
    
    def _generate_ai_summary(self, metadata: Dict) -> str:
        """
        Generate Arabic summary for AI integration
        """
        total = metadata.get('total_features', 0)
        types = metadata.get('feature_types_count', {})
        total_length = metadata.get('total_distance_km', 0)
        
        summary_parts = [f"الملف يحتوي على {total} عنصر جغرافي"]
        
        # Feature types
        if types.get('Point', 0) > 0:
            summary_parts.append(f"{types['Point']} نقطة")
        if types.get('LineString', 0) > 0:
            summary_parts.append(f"{types['LineString']} خط")
        if types.get('Polygon', 0) > 0:
            summary_parts.append(f"{types['Polygon']} مضلع")
        
        # Total distance
        if total_length > 0:
            summary_parts.append(f"المسافة الإجمالية: {total_length:.2f} كم")
        
        # Bounds
        bounds = metadata.get('bounds', {})
        if bounds and 'minLat' in bounds:
            summary_parts.append(
                f"النطاق الجغرافي: "
                f"({bounds['minLon']:.4f}, {bounds['minLat']:.4f}) إلى "
                f"({bounds['maxLon']:.4f}, {bounds['maxLat']:.4f})"
            )
        
        return " | ".join(summary_parts)


# Convenience function for integration
def parse_kml_kmz_file(content: bytes, filename: str) -> Dict[str, Any]:
    """
    Quick parse function for integration with main.py
    
    Usage:
        result = parse_kml_kmz_file(content, 'centerline.kmz')
        if result['success']:
            geojson = result['geojson']
            ai_summary = result['ai_summary']
    """
    parser = KMLKMZParser()
    return parser.process_file(content, filename)
