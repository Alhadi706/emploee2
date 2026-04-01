"""
Spatial Engine - المحرك المكاني الرئيسي
=======================================

Main coordinator for spatial AI operations.

Capabilities:
    - Geographic query understanding
    - PostGIS query execution
    - Route planning
    - Risk analysis
    - Map visualization command generation
"""

import logging
from typing import Dict, Any, List, Optional, Tuple
import re

from .spatial_queries import get_spatial_queries, SpatialQueries
from .map_command_generator import get_map_command_generator, MapCommandGenerator
from .route_planner import get_route_planner, RoutePlanner, RouteOptimizationType
from .risk_analyzer import get_risk_analyzer, RiskAnalyzer, RiskLevel, RiskType

logger = logging.getLogger(__name__)


class SpatialQueryType:
    """أنواع الاستعلامات المكانية"""
    NEAREST = "nearest"
    WITHIN_RADIUS = "within_radius"
    ROUTE = "route"
    RISK = "risk"
    CLUSTER = "cluster"
    DENSITY = "density"


class SpatialEngine:
    """
    المحرك المكاني الرئيسي
    
    Coordinates all spatial AI operations and integrations.
    """
    
    def __init__(self):
        self.spatial_queries: SpatialQueries = get_spatial_queries()
        self.map_commands: MapCommandGenerator = get_map_command_generator()
        self.route_planner: RoutePlanner = get_route_planner()
        self.risk_analyzer: RiskAnalyzer = get_risk_analyzer()
        
        # Connect components
        self.route_planner.set_spatial_queries(self.spatial_queries)
        self.risk_analyzer.set_spatial_queries(self.spatial_queries)
        
        # Query patterns for intent detection
        self._initialize_query_patterns()
        
        logger.info("🗺️ Spatial Engine initialized")
    
    def _initialize_query_patterns(self):
        """تهيئة أنماط الاستعلامات"""
        self.query_patterns = {
            SpatialQueryType.NEAREST: [
                r'أقرب|قرب|nearest|closest|near',
                r'أين.*أقرب|where.*nearest',
            ],
            SpatialQueryType.ROUTE: [
                r'مسار|طريق|route|path|navigate',
                r'كيف.*أصل|how.*get',
            ],
            SpatialQueryType.RISK: [
                r'مخاطر|خطر|risk|danger|hazard',
                r'آمن|أمان|safe|safety',
            ],
            SpatialQueryType.CLUSTER: [
                r'تجمع|تجميع|cluster|group',
                r'توزيع|distribution',
            ]
        }
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # MAIN QUERY PROCESSING
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def process_spatial_query(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        معالجة استعلام مكاني
        
        Args:
            query: الاستعلام (عربي/إنجليزي)
            context: سياق إضافي
        
        Returns:
            {
                "response": "...",
                "map_commands": [...],
                "data": {...}
            }
        """
        logger.info(f"🔍 Processing spatial query: {query[:50]}...")
        
        context = context or {}
        
        # Detect query type
        query_type = self._detect_query_type(query)
        logger.info(f"📊 Query type: {query_type}")
        
        # Route to appropriate handler
        if query_type == SpatialQueryType.NEAREST:
            return await self._handle_nearest_query(query, context)
        
        elif query_type == SpatialQueryType.ROUTE:
            return await self._handle_route_query(query, context)
        
        elif query_type == SpatialQueryType.RISK:
            return await self._handle_risk_query(query, context)
        
        elif query_type == SpatialQueryType.CLUSTER:
            return await self._handle_cluster_query(query, context)
        
        else:
            return await self._handle_general_spatial_query(query, context)
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # QUERY HANDLERS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def _handle_nearest_query(
        self,
        query: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """معالجة استعلام "أقرب"
        
        Examples:
            - "ما هي أقرب محطة ضخ من طرابلس؟"
            - "أين أقرب محول كهربائي؟"
        """
        logger.info("📍 Handling nearest query")
        
        # Extract location — prefer explicit, then derive from map_bounds, then default
        location = context.get("location")
        if not location:
            map_bounds = context.get("map_bounds")
            if map_bounds:
                # Compute viewport center as the search origin
                center_lat = (map_bounds.get("north", 0) + map_bounds.get("south", 0)) / 2
                center_lon = (map_bounds.get("east", 0) + map_bounds.get("west", 0)) / 2
                location = {"lat": center_lat, "lon": center_lon}
                logger.info(f"📍 Derived search origin from map_bounds: {location}")
            else:
                location = {"lat": 32.88, "lon": 13.19}  # Tripoli default
        
        # Extract asset type
        asset_type = self._extract_asset_type(query)

        # Phase 8: تمرير project_id للعزل — يمنع تسريب بيانات بين المشاريع
        project_id = context.get("project_id")
        tenant_id = context.get("tenant_id")

        # Find nearest assets — Phase 8: PostGIS حقيقي (ليس mock)
        results = await self.spatial_queries.find_nearest_assets(
            lat=location["lat"],
            lon=location["lon"],
            asset_type=asset_type,
            limit=5,
            project_id=project_id,
            tenant_id=tenant_id,
        )
        
        if not results:
            return {
                "response": "لم أجد أي أصول قريبة من الموقع المحدد.",
                "map_commands": [],
                "data": {}
            }
        
        # Get closest
        closest = results[0]
        
        # Generate map commands
        commands = []
        
        # 1. Zoom to location
        commands.append(self.map_commands.zoom_to_location(
            lat=location["lat"],
            lon=location["lon"],
            zoom_level=12,
            show_marker=True,
            marker_label="الموقع الحالي"
        ))
        
        # 2. Highlight nearest asset
        commands.append(self.map_commands.highlight_single_asset(
            asset_id=closest["asset_id"],
            asset_name=closest["asset_name"],
            lat=closest["latitude"],
            lon=closest["longitude"]
        ))
        
        # 3. Draw route to nearest
        commands.append(self.map_commands.draw_route(
            waypoints=[
                (location["lat"], location["lon"]),
                (closest["latitude"], closest["longitude"])
            ],
            route_info={
                "distance_km": closest["distance_km"],
                "from": "الموقع الحالي",
                "to": closest["asset_name"]
            }
        ))
        
        # Generate response
        response = self._format_nearest_response(closest, location)
        
        return {
            "response": response,
            "map_commands": self.map_commands.create_command_batch(commands),
            "data": {
                "closest_asset": closest,
                "all_results": results
            }
        }
    
    async def _handle_route_query(
        self,
        query: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """معالجة استعلام مسار
        
        Examples:
            - "ما هو أفضل مسار من طرابلس إلى بنغازي؟"
            - "خطط لي مسار لزيارة 3 محطات ضخ"
        """
        logger.info("🛣️ Handling route query")
        
        # Mock waypoints (would extract from query)
        start = context.get("start", (32.88, 13.19))
        end = context.get("end", (32.12, 20.07))
        
        # Plan route
        route = await self.route_planner.plan_route_from_coords(
            coordinates=[
                (start[0], start[1], "طرابلس"),
                (end[0], end[1], "بنغازي")
            ],
            optimization=RouteOptimizationType.SHORTEST
        )
        
        # Generate map commands
        commands = []
        
        # Draw route
        commands.append(self.map_commands.draw_route(
            waypoints=[(wp.lat, wp.lon) for wp in route.waypoints],
            route_info={
                "distance_km": route.total_distance_km,
                "time_minutes": route.total_time_minutes
            },
            show_markers=True
        ))
        
        # Generate response
        response = f"""
المسار المخطط:
📍 من: طرابلس
📍 إلى: بنغازي

📏 المسافة الإجمالية: {route.total_distance_km} كم
⏱️ الوقت المقدر: {route.total_time_minutes / 60:.1f} سa
عات

يمكنك مشاهدة المسار على الخريطة.
        """.strip()
        
        return {
            "response": response,
            "map_commands": self.map_commands.create_command_batch(commands),
            "data": route.to_dict()
        }
    
    async def _handle_risk_query(
        self,
        query: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """معالجة استعلام مخاطر
        
        Examples:
            - "ما هي المخاطر في منطقة الزاوية؟"
            - "هل هناك مناطق خطرة قرب هذا الأصل؟"
        """
        logger.info("⚠️ Handling risk query")
        
        # Mock location
        location = context.get("location", (32.76, 12.88))  # Zawiya
        
        # Register a mock risk zone
        self.risk_analyzer.register_risk_zone(
            risk_type=RiskType.ENVIRONMENTAL,
            risk_level=RiskLevel.HIGH,
            center_lat=32.76,
            center_lon=12.88,
            radius_km=2.0,
            description="منطقة صناعية - مخاطر بيئية"
        )
        
        # Get active risk zones
        risk_zones = self.risk_analyzer.get_active_risk_zones()
        
        # Generate map commands
        commands = []
        
        # Display risk zones
        for zone in risk_zones:
            commands.append(self.map_commands.display_risk_zone(
                center_lat=zone.center_lat,
                center_lon=zone.center_lon,
                radius_km=zone.radius_km,
                risk_level=zone.risk_level.value,
                label=zone.description
            ))
        
        response = f"""
تحليل المخاطر:

تم العثور على {len(risk_zones)} منطقة خطر نشطة:

"""
        
        for zone in risk_zones:
            response += f"""
⚠️ {zone.description}
   المستوى: {zone.risk_level.value}
   النطاق: {zone.radius_km} كم
"""
        
        return {
            "response": response.strip(),
            "map_commands": self.map_commands.create_command_batch(commands),
            "data": {"risk_zones": [z.to_dict() for z in risk_zones]}
        }
    
    async def _handle_cluster_query(
        self,
        query: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """معالجة استعلام تجميع"""
        logger.info("🎯 Handling cluster query")
        
        # Mock cluster data
        clusters = [
            {
                "cluster_id": 1,
                "centroid_lat": 32.89,
                "centroid_lon": 13.20,
                "asset_count": 8
            },
            {
                "cluster_id": 2,
                "centroid_lat": 32.86,
                "centroid_lon": 13.15,
                "asset_count": 5
            }
        ]
        
        # Generate map commands
        commands = [
            self.map_commands.cluster_assets(clusters, show_centroids=True)
        ]
        
        response = f"تم تجميع الأصول إلى {len(clusters)} مجموعة. يمكنك مشاهدتها على الخريطة."
        
        return {
            "response": response,
            "map_commands": self.map_commands.create_command_batch(commands),
            "data": {"clusters": clusters}
        }
    
    async def _handle_general_spatial_query(
        self,
        query: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """معالجة استعلام مكاني عام"""
        return {
            "response": "استعلام مكاني غير محدد. يرجى توضيح ما تبحث عنه.",
            "map_commands": [],
            "data": {}
        }
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # DIRECT OPERATIONS (للاستخدام من AI Orchestrator)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def find_nearest(
        self,
        lat: float,
        lon: float,
        asset_type: Optional[str] = None,
        limit: int = 5,
        project_id: Optional[str] = None,
        tenant_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        البحث عن أقرب الأصول (API مباشر)
        Phase 8: يمرر project_id للعزل الحقيقي.
        """
        results = await self.spatial_queries.find_nearest_assets(
            lat, lon, asset_type, limit, project_id=project_id, tenant_id=tenant_id
        )
        
        if results:
            # Generate map commands
            commands = [
                self.map_commands.zoom_to_location(lat, lon, zoom_level=12),
                self.map_commands.highlight_assets(
                    asset_ids=[r["asset_id"] for r in results]
                )
            ]
            
            return {
                "results": results,
                "map_commands": self.map_commands.create_command_batch(commands)
            }
        
        return {"results": [], "map_commands": []}
    
    async def calculate_route(
        self,
        start: Tuple[float, float],
        end: Tuple[float, float],
        waypoints: Optional[List[Tuple[float, float]]] = None
    ) -> Dict[str, Any]:
        """حساب مسار (API مباشر)"""
        coords = [start]
        if waypoints:
            coords.extend(waypoints)
        coords.append(end)
        
        coords_with_names = [(lat, lon, None) for lat, lon in coords]
        
        route = await self.route_planner.plan_route_from_coords(coords_with_names)
        
        # Generate map command
        commands = [
            self.map_commands.draw_route(
                waypoints=[(wp.lat, wp.lon) for wp in route.waypoints],
                route_info={
                    "distance_km": route.total_distance_km,
                    "time_minutes": route.total_time_minutes
                }
            )
        ]
        
        return {
            "route": route.to_dict(),
            "map_commands": self.map_commands.create_command_batch(commands)
        }
    
    async def assess_risk(
        self,
        asset_id: str,
        lat: float,
        lon: float
    ) -> Dict[str, Any]:
        """تقييم مخاطر أصل (API مباشر)"""
        assessment = await self.risk_analyzer.assess_asset_risk(
            asset_id=asset_id,
            asset_name=asset_id,
            lat=lat,
            lon=lon
        )
        
        # Generate map commands if risks found
        commands = []
        if assessment.risk_zones:
            for zone in assessment.risk_zones:
                commands.append(self.map_commands.display_risk_zone(
                    center_lat=zone.center_lat,
                    center_lon=zone.center_lon,
                    radius_km=zone.radius_km,
                    risk_level=zone.risk_level.value
                ))
        
        return {
            "assessment": assessment.to_dict(),
            "map_commands": self.map_commands.create_command_batch(commands) if commands else []
        }
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # HELPER METHODS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def _detect_query_type(self, query: str) -> str:
        """كشف نوع الاستعلام"""
        query_lower = query.lower()
        
        for query_type, patterns in self.query_patterns.items():
            for pattern in patterns:
                if re.search(pattern, query_lower, re.IGNORECASE):
                    return query_type
        
        return "general"
    
    def _extract_asset_type(self, query: str) -> Optional[str]:
        """استخراج نوع الأصل من الاستعلام"""
        asset_keywords = {
            "pump": ["مضخة", "ضخ", "pump"],
            "transformer": ["محول", "transformer"],
            "station": ["محطة", "station"],
            "pipe": ["أنبوب", "pipe"]
        }
        
        query_lower = query.lower()
        
        for asset_type, keywords in asset_keywords.items():
            for keyword in keywords:
                if keyword in query_lower:
                    return asset_type
        
        return None
    
    def _format_nearest_response(
        self,
        asset: Dict[str, Any],
        from_location: Dict[str, float]
    ) -> str:
        """تنسيق رد "أقرب"
        """
        return f"""
أقرب أصل:

📍 الاسم: {asset["asset_name"]}
🏷️ النوع: {asset["asset_type"]}
📏 المسافة: {asset["distance_km"]} كم
📌 الموقع: {asset.get("location_name", "غير محدد")}
💚 الصحة: {asset.get("health_score", "N/A")}%

يمكنك مشاهدة الموقع والمسار على الخريطة.
        """.strip()


# Singleton
_spatial_engine = None

def get_spatial_engine() -> SpatialEngine:
    """الحصول على نسخة واحدة من spatial engine"""
    global _spatial_engine
    if _spatial_engine is None:
        _spatial_engine = SpatialEngine()
    return _spatial_engine
