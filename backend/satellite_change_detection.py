"""
Satellite Change Detection Engine - Phase 16
Analyzes satellite imagery to detect changes over time (fires, construction, vegetation loss, water changes)
"""

from dataclasses import dataclass
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from enum import Enum
import math
import logging

import numpy as np
from shapely.geometry import Point, Polygon, shape, mapping
from shapely.ops import transform
import pyproj

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DATA MODELS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class ChangeType(Enum):
    """Types of changes that can be detected"""
    FIRE = "fire"
    FLOOD = "flood"
    CONSTRUCTION = "construction"
    DEFORESTATION = "deforestation"
    VEGETATION_LOSS = "vegetation_loss"
    VEGETATION_GAIN = "vegetation_gain"
    WATER_LOSS = "water_loss"
    WATER_GAIN = "water_gain"
    BURNED_AREA = "burned_area"
    URBAN_EXPANSION = "urban_expansion"
    SOIL_EROSION = "soil_erosion"
    UNKNOWN = "unknown"


class SatelliteSource(Enum):
    """Satellite data sources"""
    SENTINEL2 = "sentinel2"
    SENTINEL3 = "sentinel3"
    LANDSAT8 = "landsat8"
    LANDSAT9 = "landsat9"
    NASA_FIRMS = "nasa_firms"
    PLANET = "planet"
    MAXAR = "maxar"
    MODIS = "modis"


@dataclass
class SatelliteImage:
    """Represents a satellite image with metadata"""
    id: Optional[int]
    source: SatelliteSource
    acquisition_date: datetime
    cloud_coverage: float  # 0-100%
    geometry: Polygon  # Coverage area
    bands: Dict[str, Any]  # Band metadata
    resolution_m: float  # Spatial resolution in meters
    download_url: Optional[str]
    local_path: Optional[str]
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage"""
        return {
            'id': self.id,
            'source': self.source.value,
            'acquisition_date': self.acquisition_date.isoformat(),
            'cloud_coverage': self.cloud_coverage,
            'geometry': mapping(self.geometry),
            'bands': self.bands,
            'resolution_m': self.resolution_m,
            'download_url': self.download_url,
            'local_path': self.local_path,
            'metadata': self.metadata
        }


@dataclass
class ChangeDetection:
    """Represents a detected change"""
    id: Optional[int]
    change_type: ChangeType
    confidence: float  # 0-1
    geometry: Polygon  # Changed area
    area_km2: float
    change_magnitude: float  # e.g., NDVI drop = -0.4
    severity_score: float  # 0-100
    image_before: SatelliteImage
    image_after: SatelliteImage
    detection_date: datetime
    evidence_images: List[str]  # URLs to before/after/diff images
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage"""
        return {
            'id': self.id,
            'change_type': self.change_type.value,
            'confidence': self.confidence,
            'geometry': mapping(self.geometry),
            'area_km2': self.area_km2,
            'change_magnitude': self.change_magnitude,
            'severity_score': self.severity_score,
            'image_before_id': self.image_before.id,
            'image_after_id': self.image_after.id,
            'detection_date': self.detection_date.isoformat(),
            'evidence_images': self.evidence_images,
            'metadata': self.metadata
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CHANGE DETECTION ALGORITHMS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class NDVIChangeDetector:
    """
    Normalized Difference Vegetation Index (NDVI) Change Detection
    
    Detects vegetation changes: deforestation, forest fires, drought impact
    
    NDVI = (NIR - Red) / (NIR + Red)
    Range: -1 to +1
    < 0: Water, snow
    0-0.3: Bare soil, sand, rock
    0.3-0.6: Shrub, grassland
    0.6-1.0: Dense forest
    """
    
    def __init__(self, threshold: float = 0.2):
        """
        Args:
            threshold: Minimum NDVI change to consider significant (default: 0.2 = 20% change)
        """
        self.threshold = threshold
    
    def calculate_ndvi(self, nir_band: np.ndarray, red_band: np.ndarray) -> np.ndarray:
        """
        Calculate NDVI from NIR and Red bands
        
        Args:
            nir_band: Near-infrared band (Sentinel-2 Band 8, Landsat Band 5)
            red_band: Red band (Sentinel-2 Band 4, Landsat Band 4)
        
        Returns:
            NDVI array (-1 to 1)
        """
        # Avoid division by zero
        denominator = nir_band + red_band
        denominator = np.where(denominator == 0, 1e-8, denominator)
        
        ndvi = (nir_band - red_band) / denominator
        
        # Clip to valid range
        ndvi = np.clip(ndvi, -1, 1)
        
        return ndvi
    
    def detect_changes(
        self,
        image_before: Dict[str, np.ndarray],
        image_after: Dict[str, np.ndarray],
        mask: Optional[np.ndarray] = None
    ) -> Dict[str, Any]:
        """
        Detect NDVI changes between two images
        
        Args:
            image_before: Dictionary with 'nir' and 'red' bands (before)
            image_after: Dictionary with 'nir' and 'red' bands (after)
            mask: Optional mask to exclude certain areas (e.g., clouds)
        
        Returns:
            Dictionary with change detection results
        """
        # Calculate NDVI for both images
        ndvi_before = self.calculate_ndvi(
            image_before['nir'],
            image_before['red']
        )
        
        ndvi_after = self.calculate_ndvi(
            image_after['nir'],
            image_after['red']
        )
        
        # Calculate difference
        ndvi_diff = ndvi_after - ndvi_before
        
        # Apply mask if provided
        if mask is not None:
            ndvi_diff = np.where(mask, ndvi_diff, 0)
        
        # Detect significant decreases (vegetation loss)
        vegetation_loss_mask = ndvi_diff < -self.threshold
        
        # Detect significant increases (vegetation gain)
        vegetation_gain_mask = ndvi_diff > self.threshold
        
        # Calculate statistics
        total_pixels = ndvi_diff.size
        changed_pixels = np.sum(np.abs(ndvi_diff) > self.threshold)
        loss_pixels = np.sum(vegetation_loss_mask)
        gain_pixels = np.sum(vegetation_gain_mask)
        
        mean_change = float(np.mean(ndvi_diff))
        max_loss = float(np.min(ndvi_diff))
        max_gain = float(np.max(ndvi_diff))
        
        return {
            'ndvi_before': ndvi_before,
            'ndvi_after': ndvi_after,
            'ndvi_diff': ndvi_diff,
            'vegetation_loss_mask': vegetation_loss_mask,
            'vegetation_gain_mask': vegetation_gain_mask,
            'statistics': {
                'total_pixels': total_pixels,
                'changed_pixels': int(changed_pixels),
                'change_percentage': float(changed_pixels / total_pixels * 100),
                'loss_pixels': int(loss_pixels),
                'gain_pixels': int(gain_pixels),
                'mean_change': mean_change,
                'max_loss': max_loss,
                'max_gain': max_gain
            }
        }
    
    def classify_change_type(self, ndvi_change: float, ndvi_before: float) -> ChangeType:
        """
        Classify the type of change based on NDVI values
        
        Args:
            ndvi_change: NDVI difference (after - before)
            ndvi_before: NDVI value before change
        
        Returns:
            Classified change type
        """
        if ndvi_change < -0.4 and ndvi_before > 0.5:
            # Severe drop from healthy vegetation
            return ChangeType.DEFORESTATION
        elif ndvi_change < -0.3 and ndvi_before > 0.4:
            # Moderate drop, could be fire
            return ChangeType.BURNED_AREA
        elif ndvi_change < -0.2:
            # General vegetation loss
            return ChangeType.VEGETATION_LOSS
        elif ndvi_change > 0.2:
            # Vegetation growth
            return ChangeType.VEGETATION_GAIN
        else:
            return ChangeType.UNKNOWN


class NDWIChangeDetector:
    """
    Normalized Difference Water Index (NDWI) Change Detection
    
    Detects water body changes: floods, droughts, reservoir levels
    
    NDWI = (Green - NIR) / (Green + NIR)
    Positive values = water
    Negative values = land
    """
    
    def __init__(self, threshold: float = 0.2):
        """
        Args:
            threshold: Minimum NDWI change to consider significant
        """
        self.threshold = threshold
    
    def calculate_ndwi(self, green_band: np.ndarray, nir_band: np.ndarray) -> np.ndarray:
        """
        Calculate NDWI from Green and NIR bands
        
        Args:
            green_band: Green band (Sentinel-2 Band 3, Landsat Band 3)
            nir_band: Near-infrared band (Sentinel-2 Band 8, Landsat Band 5)
        
        Returns:
            NDWI array (-1 to 1)
        """
        denominator = green_band + nir_band
        denominator = np.where(denominator == 0, 1e-8, denominator)
        
        ndwi = (green_band - nir_band) / denominator
        ndwi = np.clip(ndwi, -1, 1)
        
        return ndwi
    
    def detect_changes(
        self,
        image_before: Dict[str, np.ndarray],
        image_after: Dict[str, np.ndarray],
        mask: Optional[np.ndarray] = None
    ) -> Dict[str, Any]:
        """
        Detect water body changes between two images
        
        Args:
            image_before: Dictionary with 'green' and 'nir' bands (before)
            image_after: Dictionary with 'green' and 'nir' bands (after)
            mask: Optional mask
        
        Returns:
            Dictionary with change detection results
        """
        # Calculate NDWI for both images
        ndwi_before = self.calculate_ndwi(
            image_before['green'],
            image_before['nir']
        )
        
        ndwi_after = self.calculate_ndwi(
            image_after['green'],
            image_after['nir']
        )
        
        # Calculate difference
        ndwi_diff = ndwi_after - ndwi_before
        
        # Apply mask if provided
        if mask is not None:
            ndwi_diff = np.where(mask, ndwi_diff, 0)
        
        # Detect water gain (flooding)
        water_gain_mask = ndwi_diff > self.threshold
        
        # Detect water loss (drought)
        water_loss_mask = ndwi_diff < -self.threshold
        
        # Calculate statistics
        total_pixels = ndwi_diff.size
        changed_pixels = np.sum(np.abs(ndwi_diff) > self.threshold)
        gain_pixels = np.sum(water_gain_mask)
        loss_pixels = np.sum(water_loss_mask)
        
        # Estimate water surface area (pixels with NDWI > 0)
        water_before_pixels = np.sum(ndwi_before > 0)
        water_after_pixels = np.sum(ndwi_after > 0)
        water_change_pixels = water_after_pixels - water_before_pixels
        
        return {
            'ndwi_before': ndwi_before,
            'ndwi_after': ndwi_after,
            'ndwi_diff': ndwi_diff,
            'water_gain_mask': water_gain_mask,
            'water_loss_mask': water_loss_mask,
            'statistics': {
                'total_pixels': total_pixels,
                'changed_pixels': int(changed_pixels),
                'gain_pixels': int(gain_pixels),
                'loss_pixels': int(loss_pixels),
                'water_before_pixels': int(water_before_pixels),
                'water_after_pixels': int(water_after_pixels),
                'water_change_pixels': int(water_change_pixels),
                'water_change_percentage': float(water_change_pixels / max(water_before_pixels, 1) * 100)
            }
        }
    
    def classify_change_type(self, ndwi_change: float, water_before_pixels: int, water_after_pixels: int) -> ChangeType:
        """Classify the type of water change"""
        
        if water_change_pixels := water_after_pixels - water_before_pixels:
            change_pct = abs(water_change_pixels / max(water_before_pixels, 1) * 100)
            
            if water_after_pixels > water_before_pixels and change_pct > 30:
                return ChangeType.FLOOD
            elif water_after_pixels < water_before_pixels and change_pct > 30:
                return ChangeType.WATER_LOSS
            elif water_after_pixels > water_before_pixels:
                return ChangeType.WATER_GAIN
            elif water_after_pixels < water_before_pixels:
                return ChangeType.WATER_LOSS
        
        return ChangeType.UNKNOWN


class NBRChangeDetector:
    """
    Normalized Burn Ratio (NBR) Change Detection
    
    Detects burned areas and fire scars
    
    NBR = (NIR - SWIR) / (NIR + SWIR)
    dNBR = NBR_before - NBR_after
    
    Burn Severity (dNBR):
    < -0.1: Enhanced regrowth
    -0.1 to 0.1: Unburned
    0.1 to 0.27: Low severity
    0.27 to 0.44: Moderate-low severity
    0.44 to 0.66: Moderate-high severity
    > 0.66: High severity
    """
    
    def __init__(self):
        pass
    
    def calculate_nbr(self, nir_band: np.ndarray, swir_band: np.ndarray) -> np.ndarray:
        """
        Calculate NBR from NIR and SWIR bands
        
        Args:
            nir_band: Near-infrared band (Sentinel-2 Band 8, Landsat Band 5)
            swir_band: Shortwave infrared band (Sentinel-2 Band 12, Landsat Band 7)
        
        Returns:
            NBR array (-1 to 1)
        """
        denominator = nir_band + swir_band
        denominator = np.where(denominator == 0, 1e-8, denominator)
        
        nbr = (nir_band - swir_band) / denominator
        nbr = np.clip(nbr, -1, 1)
        
        return nbr
    
    def detect_burns(
        self,
        image_before: Dict[str, np.ndarray],
        image_after: Dict[str, np.ndarray],
        mask: Optional[np.ndarray] = None
    ) -> Dict[str, Any]:
        """
        Detect burned areas between two images
        
        Args:
            image_before: Dictionary with 'nir' and 'swir' bands (before fire)
            image_after: Dictionary with 'nir' and 'swir' bands (after fire)
            mask: Optional mask
        
        Returns:
            Dictionary with burn detection results
        """
        # Calculate NBR for both images
        nbr_before = self.calculate_nbr(
            image_before['nir'],
            image_before['swir']
        )
        
        nbr_after = self.calculate_nbr(
            image_after['nir'],
            image_after['swir']
        )
        
        # Calculate dNBR (difference)
        # Note: dNBR = NBR_before - NBR_after (opposite of other indices)
        dnbr = nbr_before - nbr_after
        
        # Apply mask if provided
        if mask is not None:
            dnbr = np.where(mask, dnbr, 0)
        
        # Classify burn severity
        unburned_mask = dnbr < 0.1
        low_severity_mask = (dnbr >= 0.1) & (dnbr < 0.27)
        moderate_low_mask = (dnbr >= 0.27) & (dnbr < 0.44)
        moderate_high_mask = (dnbr >= 0.44) & (dnbr < 0.66)
        high_severity_mask = dnbr >= 0.66
        
        # Calculate statistics
        total_pixels = dnbr.size
        burned_pixels = np.sum(dnbr >= 0.1)
        
        return {
            'nbr_before': nbr_before,
            'nbr_after': nbr_after,
            'dnbr': dnbr,
            'unburned_mask': unburned_mask,
            'low_severity_mask': low_severity_mask,
            'moderate_low_mask': moderate_low_mask,
            'moderate_high_mask': moderate_high_mask,
            'high_severity_mask': high_severity_mask,
            'statistics': {
                'total_pixels': total_pixels,
                'burned_pixels': int(burned_pixels),
                'burn_percentage': float(burned_pixels / total_pixels * 100),
                'unburned_pixels': int(np.sum(unburned_mask)),
                'low_severity_pixels': int(np.sum(low_severity_mask)),
                'moderate_low_pixels': int(np.sum(moderate_low_mask)),
                'moderate_high_pixels': int(np.sum(moderate_high_mask)),
                'high_severity_pixels': int(np.sum(high_severity_mask)),
                'mean_dnbr': float(np.mean(dnbr)),
                'max_dnbr': float(np.max(dnbr))
            }
        }


class ImageDifferenceDetector:
    """
    Simple pixel-by-pixel image differencing
    
    Good for detecting dramatic changes like new construction
    """
    
    def __init__(self, threshold_std_multiplier: float = 2.0):
        """
        Args:
            threshold_std_multiplier: Number of standard deviations to consider significant change
        """
        self.threshold_std_multiplier = threshold_std_multiplier
    
    def detect_changes(
        self,
        image_before: np.ndarray,
        image_after: np.ndarray,
        mask: Optional[np.ndarray] = None
    ) -> Dict[str, Any]:
        """
        Detect changes using simple image differencing
        
        Args:
            image_before: Image before (grayscale or single band)
            image_after: Image after
            mask: Optional mask
        
        Returns:
            Dictionary with change detection results
        """
        # Calculate difference
        diff = image_after - image_before
        
        # Apply mask if provided
        if mask is not None:
            diff = np.where(mask, diff, 0)
        
        # Calculate statistics
        mean_diff = np.mean(diff)
        std_diff = np.std(diff)
        
        # Threshold: changes beyond mean ± N*std
        threshold = self.threshold_std_multiplier * std_diff
        
        # Detect significant changes
        increase_mask = diff > (mean_diff + threshold)
        decrease_mask = diff < (mean_diff - threshold)
        change_mask = np.abs(diff - mean_diff) > threshold
        
        # Calculate statistics
        total_pixels = diff.size
        changed_pixels = np.sum(change_mask)
        increase_pixels = np.sum(increase_mask)
        decrease_pixels = np.sum(decrease_mask)
        
        return {
            'difference': diff,
            'change_mask': change_mask,
            'increase_mask': increase_mask,
            'decrease_mask': decrease_mask,
            'statistics': {
                'total_pixels': total_pixels,
                'changed_pixels': int(changed_pixels),
                'change_percentage': float(changed_pixels / total_pixels * 100),
                'increase_pixels': int(increase_pixels),
                'decrease_pixels': int(decrease_pixels),
                'mean_difference': float(mean_diff),
                'std_difference': float(std_diff),
                'threshold': float(threshold)
            }
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CHANGE DETECTION ENGINE (ORCHESTRATOR)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class ChangeDetectionEngine:
    """
    Main orchestrator for satellite change detection
    
    Runs multiple algorithms and aggregates results
    """
    
    def __init__(self):
        self.ndvi_detector = NDVIChangeDetector(threshold=0.2)
        self.ndwi_detector = NDWIChangeDetector(threshold=0.2)
        self.nbr_detector = NBRChangeDetector()
        self.diff_detector = ImageDifferenceDetector(threshold_std_multiplier=2.0)
        
        logger.info("✅ ChangeDetectionEngine initialized")
    
    async def analyze_change(
        self,
        image_before: SatelliteImage,
        image_after: SatelliteImage,
        algorithms: List[str] = ['ndvi', 'ndwi', 'nbr'],
        roi: Optional[Polygon] = None
    ) -> List[ChangeDetection]:
        """
        Analyze changes between two satellite images
        
        Args:
            image_before: Satellite image before
            image_after: Satellite image after
            algorithms: List of algorithms to run ['ndvi', 'ndwi', 'nbr', 'diff']
            roi: Optional region of interest polygon
        
        Returns:
            List of detected changes
        """
        logger.info(f"🔍 Analyzing change: {image_before.acquisition_date} → {image_after.acquisition_date}")
        logger.info(f"📊 Algorithms: {algorithms}")
        
        detections = []
        
        # Note: In production, you would load actual raster data here
        # For now, this is a skeleton that shows the workflow
        
        # Load image data (example - would use rasterio in production)
        # bands_before = self._load_image_bands(image_before)
        # bands_after = self._load_image_bands(image_after)
        
        # For demonstration, create synthetic results
        # In production, replace with actual algorithm calls
        
        if 'ndvi' in algorithms:
            logger.info("Running NDVI change detection...")
            # results = self.ndvi_detector.detect_changes(bands_before, bands_after)
            # detections.extend(self._extract_changes_from_ndvi(results, image_before, image_after))
            pass
        
        if 'ndwi' in algorithms:
            logger.info("Running NDWI change detection...")
            # results = self.ndwi_detector.detect_changes(bands_before, bands_after)
            # detections.extend(self._extract_changes_from_ndwi(results, image_before, image_after))
            pass
        
        if 'nbr' in algorithms:
            logger.info("Running NBR burn detection...")
            # results = self.nbr_detector.detect_burns(bands_before, bands_after)
            # detections.extend(self._extract_changes_from_nbr(results, image_before, image_after))
            pass
        
        if 'diff' in algorithms:
            logger.info("Running image differencing...")
            # results = self.diff_detector.detect_changes(bands_before['red'], bands_after['red'])
            # detections.extend(self._extract_changes_from_diff(results, image_before, image_after))
            pass
        
        logger.info(f"✅ Change detection complete: {len(detections)} changes found")
        
        return detections
    
    def calculate_severity_score(
        self,
        change_type: ChangeType,
        magnitude: float,
        area_km2: float
    ) -> float:
        """
        Calculate severity score for a change (0-100)
        
        Args:
            change_type: Type of change
            magnitude: Change magnitude (e.g., NDVI drop = -0.4)
            area_km2: Affected area in km²
        
        Returns:
            Severity score (0-100)
        """
        # Base severity by change type
        type_severity = {
            ChangeType.FIRE: 90,
            ChangeType.DEFORESTATION: 80,
            ChangeType.FLOOD: 85,
            ChangeType.BURNED_AREA: 75,
            ChangeType.CONSTRUCTION: 50,
            ChangeType.URBAN_EXPANSION: 40,
            ChangeType.VEGETATION_LOSS: 60,
            ChangeType.WATER_LOSS: 70,
            ChangeType.VEGETATION_GAIN: 20,
            ChangeType.WATER_GAIN: 30,
            ChangeType.SOIL_EROSION: 65,
            ChangeType.UNKNOWN: 30
        }
        
        base_score = type_severity.get(change_type, 50)
        
        # Magnitude factor (higher magnitude = more severe)
        magnitude_factor = min(abs(magnitude) * 2, 2.0)  # Cap at 2x
        
        # Area factor (larger area = more severe)
        if area_km2 < 0.1:
            area_factor = 0.5  # Small area
        elif area_km2 < 1:
            area_factor = 1.0  # Medium area
        elif area_km2 < 10:
            area_factor = 1.5  # Large area
        else:
            area_factor = 2.0  # Very large area
        
        # Calculate final score
        severity = base_score * magnitude_factor * area_factor
        severity = min(severity, 100)  # Cap at 100
        
        return float(severity)
    
    def _load_image_bands(self, image: SatelliteImage) -> Dict[str, np.ndarray]:
        """
        Load image bands from file
        
        In production, this would use rasterio to load GeoTIFF files
        """
        # Placeholder - in production, load actual raster data
        # Example:
        # with rasterio.open(image.local_path) as src:
        #     red = src.read(3)  # Band 3 = Red
        #     nir = src.read(4)  # Band 4 = NIR
        #     swir = src.read(5) # Band 5 = SWIR
        #     return {'red': red, 'nir': nir, 'swir': swir, ...}
        
        return {}
    
    def _extract_changes_from_ndvi(
        self,
        results: Dict[str, Any],
        image_before: SatelliteImage,
        image_after: SatelliteImage
    ) -> List[ChangeDetection]:
        """
        Extract ChangeDetection objects from NDVI results
        
        In production, this would vectorize the change masks and create polygons
        """
        # Placeholder - would use rasterio.features.shapes() to vectorize masks
        return []


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# UTILITY FUNCTIONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


def calculate_polygon_area_km2(polygon: Polygon) -> float:
    """
    Calculate area of a polygon in km²
    
    Handles geographic coordinates (lat/lon) properly using equal-area projection
    """
    # Project to equal-area projection (Mollweide)
    try:
        wgs84 = pyproj.CRS('EPSG:4326')
        mollweide = pyproj.CRS('+proj=moll +lon_0=0 +x_0=0 +y_0=0 +datum=WGS84 +units=m +no_defs')
        project = pyproj.Transformer.from_crs(wgs84, mollweide, always_xy=True).transform
        
        polygon_projected = transform(project, polygon)
        area_m2 = polygon_projected.area
        area_km2 = area_m2 / 1_000_000
        
        return area_km2
    except Exception as e:
        logger.warning(f"Failed to calculate area with projection: {e}, using simple calculation")
        # Fallback to simple calculation (less accurate)
        return polygon.area * 111 * 111  # Rough approximation


def meters_to_pixels(distance_m: float, resolution_m: float) -> int:
    """Convert distance in meters to pixel count"""
    return int(distance_m / resolution_m)


def pixels_to_km2(pixel_count: int, resolution_m: float) -> float:
    """Convert pixel count to area in km²"""
    pixel_area_m2 = resolution_m * resolution_m
    total_area_m2 = pixel_count * pixel_area_m2
    return total_area_m2 / 1_000_000


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# EXAMPLE USAGE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


if __name__ == "__main__":
    """
    Example usage of change detection engine
    """
    
    logging.basicConfig(level=logging.INFO)
    
    print("=" * 60)
    print("🛰️  SATELLITE CHANGE DETECTION ENGINE - DEMO")
    print("=" * 60)
    
    # Create mock satellite images
    image_before = SatelliteImage(
        id=1,
        source=SatelliteSource.SENTINEL2,
        acquisition_date=datetime(2026, 1, 1),
        cloud_coverage=5.0,
        geometry=Polygon([
            (50.0, 26.0),
            (50.1, 26.0),
            (50.1, 26.1),
            (50.0, 26.1),
            (50.0, 26.0)
        ]),
        bands={'red': 4, 'green': 3, 'nir': 8, 'swir': 12},
        resolution_m=10.0,
        download_url="https://example.com/image1.tif",
        local_path="/data/sentinel2_20260101.tif",
        metadata={}
    )
    
    image_after = SatelliteImage(
        id=2,
        source=SatelliteSource.SENTINEL2,
        acquisition_date=datetime(2026, 2, 1),
        cloud_coverage=8.0,
        geometry=image_before.geometry,
        bands={'red': 4, 'green': 3, 'nir': 8, 'swir': 12},
        resolution_m=10.0,
        download_url="https://example.com/image2.tif",
        local_path="/data/sentinel2_20260201.tif",
        metadata={}
    )
    
    print(f"\n📅 Image Before: {image_before.acquisition_date.strftime('%Y-%m-%d')}")
    print(f"📅 Image After:  {image_after.acquisition_date.strftime('%Y-%m-%d')}")
    print(f"☁️  Cloud Coverage: {image_before.cloud_coverage}% → {image_after.cloud_coverage}%")
    print(f"🎯 Resolution: {image_before.resolution_m}m")
    
    # Create engine
    engine = ChangeDetectionEngine()
    
    # Example 1: NDVI calculation
    print("\n" + "─" * 60)
    print("Example 1: NDVI Change Detection")
    print("─" * 60)
    
    # Create synthetic bands for demo
    nir_before = np.random.rand(100, 100) * 0.5 + 0.3  # Healthy vegetation
    red_before = np.random.rand(100, 100) * 0.2
    nir_after = np.random.rand(100, 100) * 0.3 + 0.1   # Degraded vegetation
    red_after = np.random.rand(100, 100) * 0.3
    
    ndvi_results = engine.ndvi_detector.detect_changes(
        {'nir': nir_before, 'red': red_before},
        {'nir': nir_after, 'red': red_after}
    )
    
    print(f"✅ NDVI Analysis Complete")
    print(f"   Changed Pixels: {ndvi_results['statistics']['changed_pixels']:,}")
    print(f"   Change %: {ndvi_results['statistics']['change_percentage']:.2f}%")
    print(f"   Mean Change: {ndvi_results['statistics']['mean_change']:.3f}")
    print(f"   Max Loss: {ndvi_results['statistics']['max_loss']:.3f}")
    print(f"   Max Gain: {ndvi_results['statistics']['max_gain']:.3f}")
    
    # Example 2: NDWI calculation
    print("\n" + "─" * 60)
    print("Example 2: NDWI Water Change Detection")
    print("─" * 60)
    
    green_before = np.random.rand(100, 100) * 0.4
    nir_before = np.random.rand(100, 100) * 0.3
    green_after = np.random.rand(100, 100) * 0.3  # Water decreased
    nir_after = np.random.rand(100, 100) * 0.4
    
    ndwi_results = engine.ndwi_detector.detect_changes(
        {'green': green_before, 'nir': nir_before},
        {'green': green_after, 'nir': nir_after}
    )
    
    print(f"✅ NDWI Analysis Complete")
    print(f"   Water Before: {ndwi_results['statistics']['water_before_pixels']:,} pixels")
    print(f"   Water After: {ndwi_results['statistics']['water_after_pixels']:,} pixels")
    print(f"   Water Change: {ndwi_results['statistics']['water_change_percentage']:.2f}%")
    
    # Example 3: NBR burn detection
    print("\n" + "─" * 60)
    print("Example 3: NBR Burn Detection")
    print("─" * 60)
    
    nir_before = np.random.rand(100, 100) * 0.6 + 0.2  # Healthy forest
    swir_before = np.random.rand(100, 100) * 0.2
    nir_after = np.random.rand(100, 100) * 0.2        # Burned forest
    swir_after = np.random.rand(100, 100) * 0.5
    
    nbr_results = engine.nbr_detector.detect_burns(
        {'nir': nir_before, 'swir': swir_before},
        {'nir': nir_after, 'swir': swir_after}
    )
    
    print(f"✅ NBR Burn Analysis Complete")
    print(f"   Burned Area: {nbr_results['statistics']['burn_percentage']:.2f}%")
    print(f"   High Severity: {nbr_results['statistics']['high_severity_pixels']:,} pixels")
    print(f"   Moderate-High: {nbr_results['statistics']['moderate_high_pixels']:,} pixels")
    print(f"   Moderate-Low: {nbr_results['statistics']['moderate_low_pixels']:,} pixels")
    print(f"   Low Severity: {nbr_results['statistics']['low_severity_pixels']:,} pixels")
    
    # Example 4: Severity scoring
    print("\n" + "─" * 60)
    print("Example 4: Severity Scoring")
    print("─" * 60)
    
    test_changes = [
        (ChangeType.FIRE, -0.6, 5.0),
        (ChangeType.CONSTRUCTION, -0.3, 0.5),
        (ChangeType.VEGETATION_LOSS, -0.4, 2.0),
        (ChangeType.WATER_LOSS, -0.5, 10.0),
    ]
    
    for change_type, magnitude, area in test_changes:
        severity = engine.calculate_severity_score(change_type, magnitude, area)
        print(f"   {change_type.value:20s} | Mag: {magnitude:.2f} | Area: {area:5.1f}km² | Severity: {severity:5.1f}/100")
    
    print("\n" + "=" * 60)
    print("✅ Demo Complete!")
    print("=" * 60)
    print("\n💡 Next Steps:")
    print("   1. Integrate with satellite data connector")
    print("   2. Add rasterio for real image loading")
    print("   3. Vectorize change masks to polygons")
    print("   4. Store results in PostGIS database")
    print("   5. Connect to alert rules engine")
