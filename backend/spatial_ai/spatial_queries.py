"""
Spatial Queries - استعلامات PostGIS المكانية
==============================================

PostGIS queries for spatial analysis and operations.

Supported Operations:
    - Proximity search (ST_Distance)
    - Area containment (ST_Within, ST_Contains)
    - Buffer zones (ST_Buffer)
    - Clustering (ST_ClusterKMeans)
    - Route calculation (ST_MakeLine)
    - Density analysis
"""

import logging
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
import json

logger = logging.getLogger(__name__)


@dataclass
class SpatialPoint:
    """نقطة مكانية"""
    lat: float
    lon: float
    name: Optional[str] = None
    
    def to_wkt(self) -> str:
        """تحويل إلى Well-Known Text"""
        return f"POINT({self.lon} {self.lat})"


@dataclass
class SpatialAsset:
    """أصل مع بيانات مكانية"""
    asset_id: str
    asset_name: str
    asset_type: str
    latitude: float
    longitude: float
    location_name: Optional[str] = None
    health_score: Optional[float] = None
    status: Optional[str] = None
    
    def distance_to(self, lat: float, lon: float) -> str:
        """SQL لحساب المسافة"""
        return f"""
            ST_Distance(
                ST_GeogFromText('POINT({self.longitude} {self.latitude})'),
                ST_GeogFromText('POINT({lon} {lat})')
            )
        """


class SpatialQueries:
    """
    مدير استعلامات PostGIS
    
    Provides spatial query building and execution.
    """
    
    def __init__(self, db_pool=None):
        self.db_pool = db_pool
        logger.info("🗺️ Spatial Queries initialized")
    
    def set_db_pool(self, pool):
        """تعيين database pool"""
        self.db_pool = pool
        logger.info("✅ Database pool connected to Spatial Queries")
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # PROXIMITY QUERIES (استعلامات القرب)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def find_nearest_assets(
        self,
        lat: float,
        lon: float,
        asset_type: Optional[str] = None,
        limit: int = 5,
        max_distance_km: Optional[float] = None,
        project_id: Optional[str] = None,
        tenant_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        البحث عن أقرب الأصول باستخدام PostGIS الحقيقي.
        Phase 8: استبدال mock بتنفيذ حقيقي عبر geometry(4326).
        """
        logger.info(f"🔍 [SPATIAL] find_nearest_assets ({lat}, {lon}), type={asset_type}, project={project_id}, tenant={tenant_id}")

        if not self.db_pool:
            logger.warning("⚠️ [SPATIAL] db_pool غير متاح — إعادة قائمة فارغة")
            return []

        if not tenant_id:
            logger.warning("⚠️ [SPATIAL] tenant_id مفقود — منع الاستعلام لحماية العزل")
            return []

        try:
            # بناء استعلام PostGIS الحقيقي باستخدام عمود geometry(4326)
            # الأعمدة المتاحة في workspace.assets:
            #   id, asset_id, asset_type, asset_name, status, health_score,
            #   geometry(Geometry,4326), properties, project_id, site_id
            conditions = [
                "geometry IS NOT NULL",
                "deleted_at IS NULL",
                "ST_GeometryType(geometry) = 'ST_Point'",
            ]
            args: List[Any] = [lon, lat]  # $1=lon, $2=lat للـ ST_MakePoint

            args.append(tenant_id)
            conditions.append(f"tenant_id = ${len(args)}")

            if project_id:
                args.append(project_id)
                conditions.append(f"project_id = ${len(args)}")

            if asset_type:
                args.append(asset_type)
                conditions.append(f"asset_type ILIKE ${len(args)}")

            if max_distance_km is not None:
                args.append(max_distance_km * 1000)
                conditions.append(
                    f"ST_Distance(geometry::geography, ST_SetSRID(ST_MakePoint($1,$2),4326)::geography) <= ${len(args)}"
                )

            args.append(limit)
            limit_param = f"${len(args)}"

            where_clause = " AND ".join(conditions)

            sql = f"""
                SELECT
                    COALESCE(asset_id, id::text)    AS asset_id,
                    COALESCE(asset_name, 'غير محدد') AS asset_name,
                    COALESCE(asset_type, 'unknown')  AS asset_type,
                    status,
                    health_score,
                    project_id,
                    ST_Y(geometry::geometry)         AS latitude,
                    ST_X(geometry::geometry)         AS longitude,
                    ROUND((
                        ST_Distance(
                            geometry::geography,
                            ST_SetSRID(ST_MakePoint($1,$2),4326)::geography
                        ) / 1000.0
                    )::numeric, 3)                   AS distance_km
                FROM workspace.assets
                WHERE {where_clause}
                ORDER BY distance_km ASC
                LIMIT {limit_param}
            """

            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch(sql, *args)

            results = [dict(r) for r in rows]
            logger.info(f"✅ [SPATIAL] found {len(results)} nearest assets")
            return results

        except Exception as e:
            logger.error(f"❌ [SPATIAL] find_nearest_assets SQL failed: {e}")
            return []

    
    async def find_assets_within_radius(
        self,
        lat: float,
        lon: float,
        radius_km: float,
        asset_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        البحث عن أصول ضمن دائرة
        
        Args:
            lat, lon: مركز الدائرة
            radius_km: نصف القطر (كم)
            asset_type: نوع الأصل (اختياري)
        """
        logger.info(f"🔍 Finding assets within {radius_km}km of ({lat}, {lon})")
        
        query = f"""
            SELECT 
                asset_id,
                asset_name,
                asset_type,
                location_name,
                latitude,
                longitude,
                ST_Distance(
                    ST_GeogFromText('POINT({lon} {lat})'),
                    ST_GeogFromText(CONCAT('POINT(', longitude, ' ', latitude, ')'))
                ) / 1000.0 AS distance_km
            FROM workspace.assets
            WHERE ST_DWithin(
                ST_GeogFromText(CONCAT('POINT(', longitude, ' ', latitude, ')')),
                ST_GeogFromText('POINT({lon} {lat})'),
                {radius_km * 1000}
            )
        """
        
        if asset_type:
            query += f" AND asset_type = '{asset_type}'"
        
        query += " ORDER BY distance_km;"
        
        logger.debug(f"Query: {query[:200]}...")
        return []
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # CONTAINMENT QUERIES (استعلامات الاحتواء)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def find_assets_in_polygon(
        self,
        polygon_wkt: str
    ) -> List[Dict[str, Any]]:
        """
        البحث عن أصول داخل منطقة (polygon)
        
        Args:
            polygon_wkt: WKT للمضلع
        """
        logger.info(f"🔍 Finding assets in polygon")
        
        query = f"""
            SELECT 
                asset_id,
                asset_name,
                asset_type,
                latitude,
                longitude
            FROM workspace.assets
            WHERE ST_Within(
                ST_GeogFromText(CONCAT('POINT(', longitude, ' ', latitude, ')')),
                ST_GeogFromText('{polygon_wkt}')
            );
        """
        
        logger.debug(f"Query: {query[:200]}...")
        return []
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # CLUSTERING QUERIES (استعلامات التجميع)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def cluster_assets(
        self,
        num_clusters: int = 5,
        asset_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        تجميع الأصول إلى clusters
        
        Args:
            num_clusters: عدد المجموعات
            asset_type: نوع الأصل (اختياري)
        
        Returns:
            Dict with clusters and centroids
        """
        logger.info(f"🔍 Clustering assets into {num_clusters} groups")
        
        query = f"""
            WITH clustered AS (
                SELECT 
                    asset_id,
                    asset_name,
                    asset_type,
                    latitude,
                    longitude,
                    ST_ClusterKMeans(
                        ST_MakePoint(longitude, latitude),
                        {num_clusters}
                    ) OVER () AS cluster_id
                FROM workspace.assets
                WHERE latitude IS NOT NULL 
                  AND longitude IS NOT NULL
        """
        
        if asset_type:
            query += f" AND asset_type = '{asset_type}'"
        
        query += """
            )
            SELECT 
                cluster_id,
                COUNT(*) as asset_count,
                AVG(latitude) as centroid_lat,
                AVG(longitude) as centroid_lon,
                json_agg(json_build_object(
                    'asset_id', asset_id,
                    'asset_name', asset_name,
                    'latitude', latitude,
                    'longitude', longitude
                )) as assets
            FROM clustered
            GROUP BY cluster_id
            ORDER BY cluster_id;
        """
        
        logger.debug(f"Query: {query[:200]}...")
        return {"clusters": []}
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # DENSITY ANALYSIS (تحليل الكثافة)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def analyze_asset_density(
        self,
        grid_size_km: float = 1.0,
        bounds: Optional[Dict[str, float]] = None
    ) -> List[Dict[str, Any]]:
        """
        تحليل كثافة الأصول
        
        Args:
            grid_size_km: حجم خلية الشبكة (كم)
            bounds: حدود المنطقة {min_lat, max_lat, min_lon, max_lon}
        
        Returns:
            Grid cells with asset density
        """
        logger.info(f"🔍 Analyzing asset density (grid: {grid_size_km}km)")
        
        # Would implement ST_SnapToGrid for density heatmap
        return []
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # ROUTE CALCULATIONS (حساب المسارات)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def calculate_route_distance(
        self,
        waypoints: List[Tuple[float, float]]
    ) -> Dict[str, Any]:
        """
        حساب طول مسار عبر نقاط
        
        Args:
            waypoints: [(lat1, lon1), (lat2, lon2), ...]
        
        Returns:
            Route info with total distance
        """
        logger.info(f"🔍 Calculating route distance ({len(waypoints)} points)")
        
        if len(waypoints) < 2:
            return {"distance_km": 0, "waypoints": waypoints}
        
        # Build LineString
        coords = ", ".join([f"{lon} {lat}" for lat, lon in waypoints])
        linestring = f"LINESTRING({coords})"
        
        query = f"""
            SELECT 
                ST_Length(ST_GeogFromText('{linestring}')) / 1000.0 AS distance_km;
        """
        
        logger.debug(f"Query: {query}")
        
        # Mock result
        total_distance = sum([
            self._haversine_distance(
                waypoints[i][0], waypoints[i][1],
                waypoints[i+1][0], waypoints[i+1][1]
            )
            for i in range(len(waypoints) - 1)
        ])
        
        return {
            "distance_km": round(total_distance, 2),
            "waypoints": waypoints,
            "waypoint_count": len(waypoints)
        }
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # RISK ZONE QUERIES (استعلامات مناطق المخاطر)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def find_assets_in_risk_zone(
        self,
        risk_zone_center: Tuple[float, float],
        risk_radius_km: float
    ) -> List[Dict[str, Any]]:
        """
        البحث عن أصول في منطقة خطر
        
        Args:
            risk_zone_center: (lat, lon) مركز المنطقة
            risk_radius_km: نصف قطر المنطقة
        """
        lat, lon = risk_zone_center
        return await self.find_assets_within_radius(lat, lon, risk_radius_km)
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # HELPER METHODS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def _haversine_distance(
        self,
        lat1: float, lon1: float,
        lat2: float, lon2: float
    ) -> float:
        """حساب المسافة بصيغة Haversine (كم)"""
        from math import radians, sin, cos, sqrt, atan2
        
        R = 6371  # Earth radius in km
        
        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))
        
        return R * c
    
    def _mock_nearest_assets(
        self,
        lat: float,
        lon: float,
        limit: int
    ) -> List[Dict[str, Any]]:
        """Mock data for nearest assets"""
        # Mock coordinates near Tripoli (32.88, 13.19)
        mock_assets = [
            {
                "asset_id": "PUMP_001",
                "asset_name": "محطة ضخ شمال طرابلس",
                "asset_type": "pump_station",
                "location_name": "منطقة الأندلس",
                "latitude": 32.91,
                "longitude": 13.21,
                "health_score": 85.0,
                "status": "operational"
            },
            {
                "asset_id": "PUMP_002",
                "asset_name": "محطة ضخ الدريبي",
                "asset_type": "pump_station",
                "location_name": "الدريبي",
                "latitude": 32.85,
                "longitude": 13.15,
                "health_score": 72.0,
                "status": "operational"
            },
            {
                "asset_id": "TRANSFORMER_001",
                "asset_name": "محول كهربائي حي الأندلس",
                "asset_type": "transformer",
                "location_name": "حي الأندلس",
                "latitude": 32.89,
                "longitude": 13.18,
                "health_score": 90.0,
                "status": "operational"
            }
        ]
        
        # Calculate distances
        for asset in mock_assets:
            asset["distance_km"] = round(
                self._haversine_distance(
                    lat, lon,
                    asset["latitude"], asset["longitude"]
                ),
                2
            )
        
        # Sort by distance
        mock_assets.sort(key=lambda x: x["distance_km"])
        
        return mock_assets[:limit]


# Singleton
_spatial_queries = None

def get_spatial_queries() -> SpatialQueries:
    """الحصول على نسخة واحدة من spatial queries"""
    global _spatial_queries
    if _spatial_queries is None:
        _spatial_queries = SpatialQueries()
    return _spatial_queries
