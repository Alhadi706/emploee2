"""
Risk Analyzer - محلل المخاطر المكانية
====================================

Analyzes spatial risks and hazards.

Risk Types:
    - Environmental risks
    - Infrastructure risks
    - Operational risks
    - Safety zones
"""

import logging
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
from datetime import datetime

logger = logging.getLogger(__name__)


class RiskLevel(Enum):
    """مستوى المخاطر"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RiskType(Enum):
    """نوع المخاطر"""
    ENVIRONMENTAL = "environmental"  # مخاطر بيئية
    INFRASTRUCTURE = "infrastructure"  # مخاطر بنية تحتية
    OPERATIONAL = "operational"  # مخاطر تشغيلية
    SAFETY = "safety"  # مخاطر السلامة
    NATURAL = "natural"  # كوارث طبيعية
    PROXIMITY = "proximity"  # مخاطر القرب


@dataclass
class RiskZone:
    """منطقة خطر"""
    zone_id: str
    risk_type: RiskType
    risk_level: RiskLevel
    center_lat: float
    center_lon: float
    radius_km: float
    description: str
    affected_asset_count: int = 0
    created_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "zone_id": self.zone_id,
            "risk_type": self.risk_type.value,
            "risk_level": self.risk_level.value,
            "center": {
                "lat": self.center_lat,
                "lon": self.center_lon
            },
            "radius_km": self.radius_km,
            "description": self.description,
            "affected_asset_count": self.affected_asset_count,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


@dataclass
class AssetRiskAssessment:
    """تقييم مخاطر أصل"""
    asset_id: str
    asset_name: str
    location: Tuple[float, float]
    overall_risk_level: RiskLevel
    risk_zones: List[RiskZone]
    risk_factors: List[Dict[str, Any]]
    recommendations: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "asset_id": self.asset_id,
            "asset_name": self.asset_name,
            "location": {
                "lat": self.location[0],
                "lon": self.location[1]
            },
            "overall_risk_level": self.overall_risk_level.value,
            "risk_zones": [zone.to_dict() for zone in self.risk_zones],
            "risk_factors": self.risk_factors,
            "recommendations": self.recommendations
        }


class RiskAnalyzer:
    """
    محلل المخاطر المكانية
    
    Analyzes spatial risks for assets and locations.
    """
    
    def __init__(self, spatial_queries=None):
        self.spatial_queries = spatial_queries
        self.risk_zones: Dict[str, RiskZone] = {}
        logger.info("⚠️ Risk Analyzer initialized")
    
    def set_spatial_queries(self, queries):
        """تعيين spatial queries"""
        self.spatial_queries = queries
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # RISK ZONE MANAGEMENT
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def register_risk_zone(
        self,
        risk_type: RiskType,
        risk_level: RiskLevel,
        center_lat: float,
        center_lon: float,
        radius_km: float,
        description: str
    ) -> RiskZone:
        """
        تسجيل منطقة خطر
        
        Args:
            risk_type: نوع المخاطر
            risk_level: مستوى المخاطر
            center_lat, center_lon: مركز المنطقة
            radius_km: نصف القطر
            description: وصف المخاطر
        """
        logger.info(f"⚠️ Registering risk zone: {risk_type.value} ({risk_level.value})")
        
        zone_id = f"risk_{hash(f'{center_lat}{center_lon}{risk_type.value}')}"
        
        zone = RiskZone(
            zone_id=zone_id,
            risk_type=risk_type,
            risk_level=risk_level,
            center_lat=center_lat,
            center_lon=center_lon,
            radius_km=radius_km,
            description=description,
            created_at=datetime.now()
        )
        
        self.risk_zones[zone_id] = zone
        return zone
    
    def get_active_risk_zones(self) -> List[RiskZone]:
        """الحصول على مناطق الخطر النشطة"""
        return list(self.risk_zones.values())
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # ASSET RISK ASSESSMENT
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def assess_asset_risk(
        self,
        asset_id: str,
        asset_name: str,
        lat: float,
        lon: float,
        asset_type: Optional[str] = None
    ) -> AssetRiskAssessment:
        """
        تقييم مخاطر أصل
        
        Args:
            asset_id: معرف الأصل
            asset_name: اسم الأصل
            lat, lon: إحداثيات الأصل
            asset_type: نوع الأصل
        """
        logger.info(f"⚠️ Assessing risk for asset {asset_id}")
        
        # Check which risk zones affect this asset
        affected_zones = []
        risk_factors = []
        
        for zone in self.risk_zones.values():
            distance_km = self._haversine_distance(
                lat, lon,
                zone.center_lat, zone.center_lon
            )
            
            if distance_km <= zone.radius_km:
                affected_zones.append(zone)
                risk_factors.append({
                    "factor": zone.risk_type.value,
                    "level": zone.risk_level.value,
                    "distance_km": round(distance_km, 2),
                    "description": zone.description
                })
        
        # Calculate overall risk level
        overall_risk = self._calculate_overall_risk(affected_zones)
        
        # Generate recommendations
        recommendations = self._generate_risk_recommendations(
            overall_risk,
            affected_zones,
            asset_type
        )
        
        return AssetRiskAssessment(
            asset_id=asset_id,
            asset_name=asset_name,
            location=(lat, lon),
            overall_risk_level=overall_risk,
            risk_zones=affected_zones,
            risk_factors=risk_factors,
            recommendations=recommendations
        )
    
    async def assess_multiple_assets(
        self,
        assets: List[Dict[str, Any]]
    ) -> List[AssetRiskAssessment]:
        """
        تقييم مخاطر عدة أصول
        
        Args:
            assets: [{"asset_id": ..., "asset_name": ..., "lat": ..., "lon": ...}, ...]
        """
        logger.info(f"⚠️ Assessing risk for {len(assets)} assets")
        
        assessments = []
        for asset in assets:
            assessment = await self.assess_asset_risk(
                asset_id=asset["asset_id"],
                asset_name=asset.get("asset_name", asset["asset_id"]),
                lat=asset["lat"],
                lon=asset["lon"],
                asset_type=asset.get("asset_type")
            )
            assessments.append(assessment)
        
        return assessments
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # PROXIMITY RISK DETECTION
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def detect_proximity_risks(
        self,
        asset_id: str,
        lat: float,
        lon: float,
        danger_radius_km: float = 0.5
    ) -> Dict[str, Any]:
        """
        كشف مخاطر القرب
        
        Detects risks due to proximity to:
        - Other critical assets
        - Hazardous areas
        - High-traffic zones
        """
        logger.info(f"⚠️ Detecting proximity risks for {asset_id}")
        
        risks = []
        
        # Check for nearby critical assets
        # (would query database)
        
        # Check for hazardous areas
        for zone in self.risk_zones.values():
            if zone.risk_type in [RiskType.ENVIRONMENTAL, RiskType.SAFETY]:
                distance = self._haversine_distance(
                    lat, lon,
                    zone.center_lat, zone.center_lon
                )
                
                if distance <= danger_radius_km:
                    risks.append({
                        "type": "hazardous_zone",
                        "zone_id": zone.zone_id,
                        "distance_km": round(distance, 2),
                        "risk_level": zone.risk_level.value,
                        "description": zone.description
                    })
        
        return {
            "asset_id": asset_id,
            "proximity_risks": risks,
            "risk_count": len(risks),
            "max_risk_level": max(
                [RiskLevel[r["risk_level"].upper()] for r in risks],
                default=RiskLevel.LOW
            ).value if risks else "low"
        }
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # CLUSTER RISK ANALYSIS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def analyze_cluster_risk(
        self,
        assets: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        تحليل مخاطر التجمع
        
        Analyzes risk of having multiple assets in same area.
        """
        logger.info(f"⚠️ Analyzing cluster risk for {len(assets)} assets")
        
        if len(assets) < 2:
            return {
                "cluster_risk": "low",
                "asset_count": len(assets),
                "message": "عدد الأصول غير كافٍ لتقييم مخاطر التجمع"
            }
        
        # Calculate centroid
        avg_lat = sum(a["lat"] for a in assets) / len(assets)
        avg_lon = sum(a["lon"] for a in assets) / len(assets)
        
        # Calculate max distance from centroid
        max_distance = max([
            self._haversine_distance(a["lat"], a["lon"], avg_lat, avg_lon)
            for a in assets
        ])
        
        # Assess cluster risk
        if max_distance < 0.5:  # Very concentrated
            cluster_risk = RiskLevel.HIGH
            message = "تركيز عالٍ للأصول في منطقة صغيرة - مخاطر تجمع مرتفعة"
        elif max_distance < 2.0:
            cluster_risk = RiskLevel.MEDIUM
            message = "تركيز متوسط للأصول"
        else:
            cluster_risk = RiskLevel.LOW
            message = "الأصول موزعة بشكل جيد"
        
        return {
            "cluster_risk": cluster_risk.value,
            "asset_count": len(assets),
            "centroid": {"lat": avg_lat, "lon": avg_lon},
            "max_distance_km": round(max_distance, 2),
            "message": message,
            "recommendations": self._generate_cluster_recommendations(cluster_risk)
        }
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # ROUTE RISK ANALYSIS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def analyze_route_risk(
        self,
        waypoints: List[Tuple[float, float]]
    ) -> Dict[str, Any]:
        """
        تحليل مخاطر مسار
        
        Analyzes risks along a planned route.
        """
        logger.info(f"⚠️ Analyzing risk for route ({len(waypoints)} points)")
        
        route_risks = []
        high_risk_segments = []
        
        # Check each segment
        for i in range(len(waypoints) - 1):
            segment_risks = self._analyze_segment_risk(
                waypoints[i],
                waypoints[i+1]
            )
            
            route_risks.extend(segment_risks)
            
            if segment_risks:
                high_risk_segments.append({
                    "from": i,
                    "to": i+1,
                    "coordinates": [waypoints[i], waypoints[i+1]],
                    "risks": segment_risks
                })
        
        # Overall assessment
        max_risk = max(
            [RiskLevel[r["risk_level"].upper()] for r in route_risks],
            default=RiskLevel.LOW
        ) if route_risks else RiskLevel.LOW
        
        return {
            "route_risk_level": max_risk.value,
            "risk_count": len(route_risks),
            "high_risk_segments": high_risk_segments,
            "risks": route_risks,
            "recommendations": self._generate_route_recommendations(max_risk)
        }
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # HELPER METHODS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def _calculate_overall_risk(
        self,
        risk_zones: List[RiskZone]
    ) -> RiskLevel:
        """حساب المستوى الإجمالي للمخاطر"""
        if not risk_zones:
            return RiskLevel.LOW
        
        # Get highest risk level
        risk_levels = [zone.risk_level for zone in risk_zones]
        
        if RiskLevel.CRITICAL in risk_levels:
            return RiskLevel.CRITICAL
        elif RiskLevel.HIGH in risk_levels:
            return RiskLevel.HIGH
        elif RiskLevel.MEDIUM in risk_levels:
            return RiskLevel.MEDIUM
        else:
            return RiskLevel.LOW
    
    def _generate_risk_recommendations(
        self,
        risk_level: RiskLevel,
        risk_zones: List[RiskZone],
        asset_type: Optional[str]
    ) -> List[str]:
        """توليد توصيات بناءً على المخاطر"""
        recommendations = []
        
        if risk_level == RiskLevel.CRITICAL:
            recommendations.append("🔴 إجراء فوري مطلوب - منطقة خطر حرجة")
            recommendations.append("إخلاء فوري أو إيقاف العمليات")
            recommendations.append("إخطار الإدارة العليا والجهات المختصة")
        
        elif risk_level == RiskLevel.HIGH:
            recommendations.append("🟠 مخاطر عالية - اتخاذ إجراءات احترازية")
            recommendations.append("زيادة التفتيش والمراقبة")
            recommendations.append("إعداد خطط طوارئ")
        
        elif risk_level == RiskLevel.MEDIUM:
            recommendations.append("🟡 مخاطر متوسطة - مراقبة مستمرة")
            recommendations.append("تنفيذ صيانة وقائية")
        
        # Type-specific recommendations
        for zone in risk_zones:
            if zone.risk_type == RiskType.ENVIRONMENTAL:
                recommendations.append("تقييم التأثير البيئي")
            elif zone.risk_type == RiskType.SAFETY:
                recommendations.append("مراجعة إجراءات السلامة")
        
        return recommendations
    
    def _generate_cluster_recommendations(
        self,
        cluster_risk: RiskLevel
    ) -> List[str]:
        """توصيات لمخاطر التجمع"""
        if cluster_risk == RiskLevel.HIGH:
            return [
                "توزيع الأصول على مناطق أوسع",
                "تقييم أثر فشل واحد على الآخرين",
                "وضع خطة طوارئ للمنطقة"
            ]
        elif cluster_risk == RiskLevel.MEDIUM:
            return [
                "مراقبة دورية لجميع الأصول",
                "تقييم التبعيات بين الأصول"
            ]
        else:
            return ["الوضع الحالي مقبول"]
    
    def _generate_route_recommendations(
        self,
        route_risk: RiskLevel
    ) -> List[str]:
        """توصيات لمخاطر المسار"""
        if route_risk in [RiskLevel.CRITICAL, RiskLevel.HIGH]:
            return [
                "البحث عن مسار بديل",
                "اتخاذ إجراءات سلامة إضافية",
                "تجنب المرور في أوقات الذروة"
            ]
        else:
            return ["المسار آمن نسبياً"]
    
    def _analyze_segment_risk(
        self,
        point1: Tuple[float, float],
        point2: Tuple[float, float]
    ) -> List[Dict[str, Any]]:
        """تحليل مخاطر قطعة من المسار"""
        risks = []
        
        # Check if segment passes through risk zones
        for zone in self.risk_zones.values():
            # Simplified: check if midpoint is in zone
            mid_lat = (point1[0] + point2[0]) / 2
            mid_lon = (point1[1] + point2[1]) / 2
            
            distance = self._haversine_distance(
                mid_lat, mid_lon,
                zone.center_lat, zone.center_lon
            )
            
            if distance <= zone.radius_km:
                risks.append({
                    "zone_id": zone.zone_id,
                    "risk_type": zone.risk_type.value,
                    "risk_level": zone.risk_level.value,
                    "description": zone.description
                })
        
        return risks
    
    def _haversine_distance(
        self,
        lat1: float, lon1: float,
        lat2: float, lon2: float
    ) -> float:
        """حساب المسافة (كم)"""
        from math import radians, sin, cos, sqrt, atan2
        
        R = 6371
        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))
        
        return R * c


# Singleton
_risk_analyzer = None

def get_risk_analyzer() -> RiskAnalyzer:
    """الحصول على نسخة واحدة من risk analyzer"""
    global _risk_analyzer
    if _risk_analyzer is None:
        _risk_analyzer = RiskAnalyzer()
    return _risk_analyzer
