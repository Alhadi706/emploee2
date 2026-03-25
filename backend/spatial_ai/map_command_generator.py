"""
Map Command Generator - مولد أوامر الخريطة
==========================================

Generates standardized commands for frontend map visualization.

Command Types:
    - highlight_assets: تمييز أصول
    - zoom_to_location: تكبير إلى موقع
    - draw_route: رسم مسار
    - show_heatmap: عرض خريطة حرارية
    - cluster_assets: تجميع أصول
    - display_risk_zone: عرض منطقة خطر
    - show_markers: عرض علامات
    - draw_polygon: رسم مضلع
"""

import logging
from typing import Dict, Any, List, Optional, Tuple
from enum import Enum
from dataclasses import dataclass, asdict

logger = logging.getLogger(__name__)


class MapCommandType(Enum):
    """أنواع أوامر الخريطة"""
    HIGHLIGHT_ASSETS = "highlight_assets"
    ZOOM_TO_LOCATION = "zoom_to_location"
    DRAW_ROUTE = "draw_route"
    SHOW_HEATMAP = "show_heatmap"
    CLUSTER_ASSETS = "cluster_assets"
    DISPLAY_RISK_ZONE = "display_risk_zone"
    SHOW_MARKERS = "show_markers"
    DRAW_POLYGON = "draw_polygon"
    CLEAR_LAYERS = "clear_layers"
    FIT_BOUNDS = "fit_bounds"


@dataclass
class MapCommand:
    """أمر خريطة"""
    type: str
    data: Dict[str, Any]
    priority: int = 1  # 1=highest, 5=lowest
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.type,
            **self.data
        }


class MapCommandGenerator:
    """
    مولد أوامر الخريطة
    
    Generates standardized map commands for frontend visualization.
    """
    
    def __init__(self):
        logger.info("🗺️ Map Command Generator initialized")
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # ASSET HIGHLIGHTING (تمييز الأصول)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def highlight_assets(
        self,
        asset_ids: List[str],
        color: str = "#FF5722",
        zoom: bool = True
    ) -> MapCommand:
        """
        تمييز أصول على الخريطة
        
        Args:
            asset_ids: معرفات الأصول
            color: لون التمييز
            zoom: تكبير تلقائي
        """
        logger.info(f"📍 Generating highlight command for {len(asset_ids)} assets")
        
        return MapCommand(
            type=MapCommandType.HIGHLIGHT_ASSETS.value,
            data={
                "asset_ids": asset_ids,
                "color": color,
                "zoom": zoom,
                "animation": "pulse"
            },
            priority=1
        )
    
    def highlight_single_asset(
        self,
        asset_id: str,
        asset_name: str,
        lat: float,
        lon: float,
        color: str = "#FF5722"
    ) -> MapCommand:
        """تمييز أصل واحد"""
        return MapCommand(
            type=MapCommandType.HIGHLIGHT_ASSETS.value,
            data={
                "asset_ids": [asset_id],
                "asset_names": [asset_name],
                "coordinates": [[lat, lon]],
                "color": color,
                "zoom": True,
                "show_popup": True
            },
            priority=1
        )
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # LOCATION & ZOOM (الموقع والتكبير)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def zoom_to_location(
        self,
        lat: float,
        lon: float,
        zoom_level: int = 13,
        show_marker: bool = True,
        marker_label: Optional[str] = None
    ) -> MapCommand:
        """
        التكبير إلى موقع
        
        Args:
            lat, lon: إحداثيات
            zoom_level: مستوى التكبير (1-20)
            show_marker: إظهار علامة
            marker_label: نص العلامة
        """
        logger.info(f"📍 Zoom to location: ({lat}, {lon})")
        
        return MapCommand(
            type=MapCommandType.ZOOM_TO_LOCATION.value,
            data={
                "lat": lat,
                "lng": lon,
                "zoom": zoom_level,
                "show_marker": show_marker,
                "marker_label": marker_label,
                "animation": "smooth"
            },
            priority=2
        )
    
    def fit_bounds(
        self,
        bounds: Dict[str, float]
    ) -> MapCommand:
        """
        ضبط العرض لحدود معينة
        
        Args:
            bounds: {min_lat, max_lat, min_lon, max_lon}
        """
        return MapCommand(
            type=MapCommandType.FIT_BOUNDS.value,
            data={
                "bounds": [
                    [bounds["min_lat"], bounds["min_lon"]],
                    [bounds["max_lat"], bounds["max_lon"]]
                ],
                "padding": 50
            },
            priority=2
        )
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # ROUTES (المسارات)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def draw_route(
        self,
        waypoints: List[Tuple[float, float]],
        route_info: Optional[Dict[str, Any]] = None,
        color: str = "#2196F3",
        show_markers: bool = True
    ) -> MapCommand:
        """
        رسم مسار
        
        Args:
            waypoints: [(lat, lon), ...]
            route_info: معلومات إضافية (مسافة، وقت)
            color: لون الخط
            show_markers: إظهار علامات البداية والنهاية
        """
        logger.info(f"🛣️ Drawing route with {len(waypoints)} waypoints")
        
        return MapCommand(
            type=MapCommandType.DRAW_ROUTE.value,
            data={
                "waypoints": [[lat, lon] for lat, lon in waypoints],
                "color": color,
                "weight": 4,
                "show_markers": show_markers,
                "route_info": route_info or {},
                "fit_bounds": True
            },
            priority=1
        )
    
    def draw_route_with_stops(
        self,
        stops: List[Dict[str, Any]],
        color: str = "#2196F3"
    ) -> MapCommand:
        """
        رسم مسار مع محطات توقف
        
        Args:
            stops: [{"lat": ..., "lon": ..., "name": ...}, ...]
        """
        waypoints = [(stop["lat"], stop["lon"]) for stop in stops]
        
        return MapCommand(
            type=MapCommandType.DRAW_ROUTE.value,
            data={
                "waypoints": [[stop["lat"], stop["lon"]] for stop in stops],
                "stops": stops,
                "color": color,
                "weight": 4,
                "show_markers": True,
                "show_stop_labels": True,
                "fit_bounds": True
            },
            priority=1
        )
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # HEATMAPS (الخرائط الحرارية)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def show_heatmap(
        self,
        points: List[Dict[str, Any]],
        intensity_field: str = "value",
        radius: int = 25,
        max_zoom: int = 18
    ) -> MapCommand:
        """
        عرض خريطة حرارية
        
        Args:
            points: [{"lat": ..., "lon": ..., "value": ...}, ...]
            intensity_field: حقل الشدة
            radius: نصف قطر التأثير
            max_zoom: أقصى تكبير
        """
        logger.info(f"🔥 Generating heatmap with {len(points)} points")
        
        return MapCommand(
            type=MapCommandType.SHOW_HEATMAP.value,
            data={
                "points": [
                    [p["lat"], p["lon"], p.get(intensity_field, 1.0)]
                    for p in points
                ],
                "radius": radius,
                "max_zoom": max_zoom,
                "gradient": {
                    0.4: "blue",
                    0.6: "cyan",
                    0.7: "lime",
                    0.8: "yellow",
                    1.0: "red"
                }
            },
            priority=2
        )
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # CLUSTERS (التجمعات)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def cluster_assets(
        self,
        clusters: List[Dict[str, Any]],
        show_centroids: bool = True
    ) -> MapCommand:
        """
        تجميع أصول
        
        Args:
            clusters: [
                {
                    "cluster_id": 1,
                    "centroid_lat": ...,
                    "centroid_lon": ...,
                    "asset_count": 10,
                    "assets": [...]
                },
                ...
            ]
        """
        logger.info(f"🎯 Clustering {len(clusters)} groups")
        
        return MapCommand(
            type=MapCommandType.CLUSTER_ASSETS.value,
            data={
                "clusters": clusters,
                "show_centroids": show_centroids,
                "colors": self._get_cluster_colors(len(clusters)),
                "fit_bounds": True
            },
            priority=2
        )
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # RISK ZONES (مناطق المخاطر)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def display_risk_zone(
        self,
        center_lat: float,
        center_lon: float,
        radius_km: float,
        risk_level: str = "high",
        label: Optional[str] = None
    ) -> MapCommand:
        """
        عرض منطقة خطر
        
        Args:
            center_lat, center_lon: مركز المنطقة
            radius_km: نصف القطر (كم)
            risk_level: مستوى الخطر (low/medium/high/critical)
        """
        logger.info(f"⚠️ Displaying risk zone ({risk_level})")
        
        colors = {
            "low": "#FFC107",
            "medium": "#FF9800",
            "high": "#FF5722",
            "critical": "#F44336"
        }
        
        return MapCommand(
            type=MapCommandType.DISPLAY_RISK_ZONE.value,
            data={
                "center": [center_lat, center_lon],
                "radius_km": radius_km,
                "radius_meters": radius_km * 1000,
                "risk_level": risk_level,
                "color": colors.get(risk_level, "#FF5722"),
                "opacity": 0.3,
                "label": label or f"منطقة خطر {risk_level}",
                "show_center_marker": True
            },
            priority=1
        )
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # MARKERS (العلامات)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def show_markers(
        self,
        markers: List[Dict[str, Any]],
        fit_bounds: bool = True
    ) -> MapCommand:
        """
        عرض علامات
        
        Args:
            markers: [
                {
                    "lat": ...,
                    "lon": ...,
                    "label": "...",
                    "icon": "...",
                    "color": "..."
                },
                ...
            ]
        """
        logger.info(f"📍 Showing {len(markers)} markers")
        
        return MapCommand(
            type=MapCommandType.SHOW_MARKERS.value,
            data={
                "markers": markers,
                "fit_bounds": fit_bounds
            },
            priority=2
        )
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # POLYGONS (المضلعات)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def draw_polygon(
        self,
        coordinates: List[Tuple[float, float]],
        label: Optional[str] = None,
        color: str = "#2196F3",
        fill_opacity: float = 0.3
    ) -> MapCommand:
        """
        رسم مضلع
        
        Args:
            coordinates: [(lat, lon), ...]
            label: نص توضيحي
            color: لون الحدود
            fill_opacity: شفافية التعبئة
        """
        logger.info(f"🔷 Drawing polygon with {len(coordinates)} points")
        
        return MapCommand(
            type=MapCommandType.DRAW_POLYGON.value,
            data={
                "coordinates": [[lat, lon] for lat, lon in coordinates],
                "label": label,
                "color": color,
                "fill_opacity": fill_opacity,
                "weight": 2
            },
            priority=2
        )
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # UTILITY
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def clear_all_layers(self) -> MapCommand:
        """مسح جميع الطبقات"""
        return MapCommand(
            type=MapCommandType.CLEAR_LAYERS.value,
            data={},
            priority=1
        )
    
    def _get_cluster_colors(self, count: int) -> List[str]:
        """توليد ألوان للمجموعات"""
        colors = [
            "#F44336", "#E91E63", "#9C27B0", "#673AB7",
            "#3F51B5", "#2196F3", "#03A9F4", "#00BCD4",
            "#009688", "#4CAF50", "#8BC34A", "#CDDC39",
            "#FFEB3B", "#FFC107", "#FF9800", "#FF5722"
        ]
        return colors[:count] if count <= len(colors) else colors * (count // len(colors) + 1)
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # BATCH COMMANDS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def create_command_batch(
        self,
        commands: List[MapCommand]
    ) -> Dict[str, Any]:
        """
        إنشاء مجموعة أوامر
        
        Args:
            commands: قائمة الأوامر
        
        Returns:
            {
                "map_commands": [...],
                "command_count": N
            }
        """
        # Sort by priority
        sorted_commands = sorted(commands, key=lambda c: c.priority)
        
        return {
            "map_commands": [cmd.to_dict() for cmd in sorted_commands],
            "command_count": len(commands)
        }


# Singleton
_map_command_generator = None

def get_map_command_generator() -> MapCommandGenerator:
    """الحصول على نسخة واحدة من map command generator"""
    global _map_command_generator
    if _map_command_generator is None:
        _map_command_generator = MapCommandGenerator()
    return _map_command_generator
