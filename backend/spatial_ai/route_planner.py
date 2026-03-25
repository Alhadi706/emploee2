"""
Route Planner - مخطط المسارات
==============================

Plans optimal routes between locations.

Features:
    - Multi-stop route planning
    - Distance calculation
    - Route optimization
    - Service area routing
"""

import logging
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class RouteOptimizationType(Enum):
    """نوع تحسين المسار"""
    SHORTEST = "shortest"  # أقصر مسافة
    FASTEST = "fastest"    # أسرع وقت
    SEQUENTIAL = "sequential"  # تسلسلي (حسب الترتيب المعطى)


@dataclass
class RouteWaypoint:
    """نقطة في المسار"""
    lat: float
    lon: float
    name: Optional[str] = None
    stop_duration_minutes: int = 0
    asset_id: Optional[str] = None


@dataclass
class RouteSegment:
    """قطعة من المسار"""
    from_waypoint: RouteWaypoint
    to_waypoint: RouteWaypoint
    distance_km: float
    estimated_time_minutes: float
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "from": {
                "lat": self.from_waypoint.lat,
                "lon": self.from_waypoint.lon,
                "name": self.from_waypoint.name
            },
            "to": {
                "lat": self.to_waypoint.lat,
                "lon": self.to_waypoint.lon,
                "name": self.to_waypoint.name
            },
            "distance_km": round(self.distance_km, 2),
            "estimated_time_minutes": round(self.estimated_time_minutes, 1)
        }


@dataclass
class PlannedRoute:
    """مسار مخطط"""
    waypoints: List[RouteWaypoint]
    segments: List[RouteSegment]
    total_distance_km: float
    total_time_minutes: float
    optimization_type: RouteOptimizationType
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "waypoints": [
                {
                    "lat": wp.lat,
                    "lon": wp.lon,
                    "name": wp.name,
                    "stop_duration_minutes": wp.stop_duration_minutes
                }
                for wp in self.waypoints
            ],
            "segments": [seg.to_dict() for seg in self.segments],
            "total_distance_km": round(self.total_distance_km, 2),
            "total_time_minutes": round(self.total_time_minutes, 1),
            "optimization_type": self.optimization_type.value,
            "waypoint_count": len(self.waypoints)
        }


class RoutePlanner:
    """
    مخطط المسارات
    
    Plans optimal routes between multiple locations.
    """
    
    def __init__(self, spatial_queries=None):
        self.spatial_queries = spatial_queries
        self.avg_speed_kmh = 50  # متوسط السرعة (كم/ساعة)
        logger.info("🛣️ Route Planner initialized")
    
    def set_spatial_queries(self, queries):
        """تعيين spatial queries"""
        self.spatial_queries = queries
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # ROUTE PLANNING
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def plan_route(
        self,
        waypoints: List[RouteWaypoint],
        optimization: RouteOptimizationType = RouteOptimizationType.SHORTEST
    ) -> PlannedRoute:
        """
        تخطيط مسار
        
        Args:
            waypoints: نقاط المسار
            optimization: نوع التحسين
        
        Returns:
            PlannedRoute
        """
        logger.info(f"🛣️ Planning route with {len(waypoints)} waypoints ({optimization.value})")
        
        if len(waypoints) < 2:
            raise ValueError("يجب تحديد نقطتين على الأقل")
        
        # Optimize waypoint order if needed
        if optimization == RouteOptimizationType.SHORTEST and len(waypoints) > 2:
            waypoints = self._optimize_waypoint_order(waypoints)
        
        # Calculate segments
        segments = []
        total_distance = 0.0
        total_time = 0.0
        
        for i in range(len(waypoints) - 1):
            segment = self._calculate_segment(waypoints[i], waypoints[i+1])
            segments.append(segment)
            total_distance += segment.distance_km
            total_time += segment.estimated_time_minutes
            
            # Add stop duration
            if i < len(waypoints) - 1:  # Not the last waypoint
                total_time += waypoints[i+1].stop_duration_minutes
        
        return PlannedRoute(
            waypoints=waypoints,
            segments=segments,
            total_distance_km=total_distance,
            total_time_minutes=total_time,
            optimization_type=optimization
        )
    
    async def plan_route_from_coords(
        self,
        coordinates: List[Tuple[float, float, Optional[str]]],
        optimization: RouteOptimizationType = RouteOptimizationType.SHORTEST
    ) -> PlannedRoute:
        """
        تخطيط مسار من إحداثيات
        
        Args:
            coordinates: [(lat, lon, name), ...]
        """
        waypoints = [
            RouteWaypoint(lat=lat, lon=lon, name=name)
            for lat, lon, name in coordinates
        ]
        return await self.plan_route(waypoints, optimization)
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # ASSET ROUTING
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def plan_asset_visit_route(
        self,
        start_location: Tuple[float, float],
        asset_ids: List[str],
        return_to_start: bool = False
    ) -> PlannedRoute:
        """
        تخطيط مسار زيارة أصول
        
        Args:
            start_location: (lat, lon) نقطة البداية
            asset_ids: معرفات الأصول للزيارة
            return_to_start: العودة لنقطة البداية
        """
        logger.info(f"🛣️ Planning asset visit route ({len(asset_ids)} assets)")
        
        # Create waypoints
        waypoints = [
            RouteWaypoint(
                lat=start_location[0],
                lon=start_location[1],
                name="نقطة البداية"
            )
        ]
        
        # Mock asset locations (would query from database)
        for asset_id in asset_ids:
            # Mock coordinates
            asset_wp = RouteWaypoint(
                lat=start_location[0] + (hash(asset_id) % 100) * 0.001,
                lon=start_location[1] + (hash(asset_id) % 100) * 0.001,
                name=f"Asset {asset_id}",
                asset_id=asset_id,
                stop_duration_minutes=15  # 15 minutes per asset
            )
            waypoints.append(asset_wp)
        
        # Return to start if needed
        if return_to_start:
            waypoints.append(waypoints[0])
        
        return await self.plan_route(waypoints, RouteOptimizationType.SHORTEST)
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # SERVICE AREA
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def calculate_service_area(
        self,
        center: Tuple[float, float],
        max_travel_time_minutes: int
    ) -> Dict[str, Any]:
        """
        حساب منطقة الخدمة
        
        Args:
            center: (lat, lon) مركز المنطقة
            max_travel_time_minutes: أقصى وقت سفر
        
        Returns:
            Service area polygon
        """
        logger.info(f"🗺️ Calculating service area ({max_travel_time_minutes} min)")
        
        # Calculate radius based on time
        max_distance_km = (max_travel_time_minutes / 60.0) * self.avg_speed_kmh
        
        return {
            "center": {
                "lat": center[0],
                "lon": center[1]
            },
            "max_travel_time_minutes": max_travel_time_minutes,
            "max_distance_km": round(max_distance_km, 2),
            "radius_km": round(max_distance_km, 2)
        }
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # NEAREST FACILITY ROUTING
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def route_to_nearest_facility(
        self,
        start_location: Tuple[float, float],
        facility_type: str,
        top_n: int = 3
    ) -> List[PlannedRoute]:
        """
        مسار لأقرب منشأة
        
        Args:
            start_location: (lat, lon) نقطة البداية
            facility_type: نوع المنشأة
            top_n: عدد أقرب المنشآت
        
        Returns:
            List of routes to n nearest facilities
        """
        logger.info(f"🛣️ Finding routes to nearest {facility_type}")
        
        # Mock: would query nearest facilities
        routes = []
        
        for i in range(top_n):
            # Mock destination
            dest = RouteWaypoint(
                lat=start_location[0] + (i+1) * 0.01,
                lon=start_location[1] + (i+1) * 0.01,
                name=f"{facility_type} #{i+1}"
            )
            
            route = await self.plan_route([
                RouteWaypoint(start_location[0], start_location[1], "البداية"),
                dest
            ])
            
            routes.append(route)
        
        return routes
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # HELPER METHODS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def _calculate_segment(
        self,
        from_wp: RouteWaypoint,
        to_wp: RouteWaypoint
    ) -> RouteSegment:
        """حساب قطعة مسار"""
        distance_km = self._haversine_distance(
            from_wp.lat, from_wp.lon,
            to_wp.lat, to_wp.lon
        )
        
        # Estimate time based on average speed
        time_minutes = (distance_km / self.avg_speed_kmh) * 60
        
        return RouteSegment(
            from_waypoint=from_wp,
            to_waypoint=to_wp,
            distance_km=distance_km,
            estimated_time_minutes=time_minutes
        )
    
    def _optimize_waypoint_order(
        self,
        waypoints: List[RouteWaypoint]
    ) -> List[RouteWaypoint]:
        """
        تحسين ترتيب النقاط (Nearest Neighbor)
        
        Simple greedy algorithm - not optimal but fast.
        """
        if len(waypoints) <= 2:
            return waypoints
        
        # Keep first and last fixed
        start = waypoints[0]
        end = waypoints[-1]
        middle = waypoints[1:-1]
        
        if not middle:
            return waypoints
        
        # Optimize middle points using nearest neighbor
        optimized = [start]
        remaining = middle.copy()
        current = start
        
        while remaining:
            # Find nearest to current
            nearest_idx = 0
            min_dist = float('inf')
            
            for i, wp in enumerate(remaining):
                dist = self._haversine_distance(
                    current.lat, current.lon,
                    wp.lat, wp.lon
                )
                if dist < min_dist:
                    min_dist = dist
                    nearest_idx = i
            
            # Add nearest
            nearest = remaining.pop(nearest_idx)
            optimized.append(nearest)
            current = nearest
        
        optimized.append(end)
        return optimized
    
    def _haversine_distance(
        self,
        lat1: float, lon1: float,
        lat2: float, lon2: float
    ) -> float:
        """حساب المسافة (كم)"""
        from math import radians, sin, cos, sqrt, atan2
        
        R = 6371  # Earth radius in km
        
        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))
        
        return R * c


# Singleton
_route_planner = None

def get_route_planner() -> RoutePlanner:
    """الحصول على نسخة واحدة من route planner"""
    global _route_planner
    if _route_planner is None:
        _route_planner = RoutePlanner()
    return _route_planner
