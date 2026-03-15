"""
Alert Logic and Rules Engine - Phase 16
Evaluates detected changes against monitoring rules and generates proactive alerts
"""

from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime, timedelta
from enum import Enum
import logging
import json
import math

from shapely.geometry import Point, Polygon, shape
from shapely.ops import nearest_points
import pyproj

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DATA MODELS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class AlertSeverity(Enum):
    """Alert severity levels with associated properties"""
    CRITICAL = {
        "level": 1,
        "color": "red",
        "icon": "🚨",
        "response_time_hours": 0,  # Immediate
        "escalation": "automatic_to_director",
        "notification_channels": ["sms", "call", "telegram", "email"]
    }
    HIGH = {
        "level": 2,
        "color": "orange",
        "icon": "⚠️",
        "response_time_hours": 1,
        "escalation": "to_manager_if_no_response",
        "notification_channels": ["telegram", "email", "sms"]
    }
    MEDIUM = {
        "level": 3,
        "color": "yellow",
        "icon": "⚡",
        "response_time_hours": 4,
        "escalation": "none",
        "notification_channels": ["telegram", "email"]
    }
    LOW = {
        "level": 4,
        "color": "blue",
        "icon": "ℹ️",
        "response_time_hours": 24,
        "escalation": "none",
        "notification_channels": ["email"]
    }


class AlertState(Enum):
    """Alert lifecycle states"""
    NEW = "new"
    ACKNOWLEDGED = "acknowledged"
    INVESTIGATING = "investigating"
    RESOLVED = "resolved"
    CLOSED = "closed"
    FALSE_POSITIVE = "false_positive"


class RuleType(Enum):
    """Types of monitoring rules"""
    PROXIMITY = "proximity"           # Event within distance of asset
    THRESHOLD = "threshold"           # Value exceeds/drops below threshold
    PATTERN = "pattern"               # Spatial or temporal pattern detected
    TEMPORAL = "temporal"             # Time-based condition
    COMPOSITE = "composite"           # Combination of multiple conditions


@dataclass
class Asset:
    """Represents a critical asset to monitor"""
    id: int
    name: str
    asset_type: str  # 'oil_pipeline', 'water_reservoir', 'power_substation', etc.
    location: Point
    geometry: Optional[Polygon]  # Asset footprint (if not a point)
    criticality_score: float  # 0-100 (how important is this asset?)
    vulnerability_profile: Dict[str, float]  # {event_type: vulnerability_score}
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def distance_to(self, point: Point) -> float:
        """Calculate distance to a point in meters"""
        return calculate_haversine_distance(
            self.location.y, self.location.x,
            point.y, point.x
        ) * 1000  # Convert km to m


@dataclass
class MonitoringRule:
    """Defines a monitoring rule"""
    id: int
    rule_name: str
    rule_type: RuleType
    trigger_event_types: List[str]  # Which change types trigger this rule
    condition: str  # Human-readable condition
    condition_func: Optional[Callable] = None  # Programmatic condition check
    severity: AlertSeverity = AlertSeverity.MEDIUM
    target_asset_types: List[str] = field(default_factory=list)  # Which assets to check
    proximity_threshold_m: Optional[float] = None  # For proximity rules
    value_threshold: Optional[float] = None  # For threshold rules
    notification_config: Dict[str, Any] = field(default_factory=dict)
    active: bool = True
    created_at: datetime = field(default_factory=datetime.utcnow)
    last_triggered: Optional[datetime] = None
    trigger_count: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage"""
        return {
            'id': self.id,
            'rule_name': self.rule_name,
            'rule_type': self.rule_type.value,
            'trigger_event_types': self.trigger_event_types,
            'condition': self.condition,
            'severity': self.severity.name,
            'target_asset_types': self.target_asset_types,
            'proximity_threshold_m': self.proximity_threshold_m,
            'value_threshold': self.value_threshold,
            'notification_config': self.notification_config,
            'active': self.active,
            'created_at': self.created_at.isoformat(),
            'last_triggered': self.last_triggered.isoformat() if self.last_triggered else None,
            'trigger_count': self.trigger_count
        }


@dataclass
class AssetRisk:
    """Represents risk to an asset from a detected change"""
    asset: Asset
    change_event: Any  # ChangeDetection from satellite_change_detection.py
    distance_m: float
    risk_score: float  # 0-100
    severity_component: float  # 0-1
    proximity_component: float  # 0-1
    vulnerability_component: float  # 0-1
    exposure_component: float  # 0-1
    recommendation: str
    estimated_impact: str
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'asset_id': self.asset.id,
            'asset_name': self.asset.name,
            'asset_type': self.asset.asset_type,
            'distance_m': self.distance_m,
            'distance_km': self.distance_m / 1000,
            'risk_score': self.risk_score,
            'components': {
                'severity': self.severity_component,
                'proximity': self.proximity_component,
                'vulnerability': self.vulnerability_component,
                'exposure': self.exposure_component
            },
            'recommendation': self.recommendation,
            'estimated_impact': self.estimated_impact
        }


@dataclass
class GeospatialAlert:
    """Represents a triggered alert"""
    alert_id: str
    rule: MonitoringRule
    change_event: Any  # ChangeDetection
    severity: AlertSeverity
    state: AlertState
    location: Point
    location_name: str
    affected_assets: List[Asset]
    asset_risks: List[AssetRisk]
    max_risk_score: float
    title_en: str
    title_ar: str
    description_en: str
    description_ar: str
    evidence_urls: List[str]
    created_at: datetime = field(default_factory=datetime.utcnow)
    acknowledged_at: Optional[datetime] = None
    acknowledged_by: Optional[str] = None
    resolved_at: Optional[datetime] = None
    resolution: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'alert_id': self.alert_id,
            'rule_id': self.rule.id,
            'rule_name': self.rule.rule_name,
            'severity': self.severity.name,
            'state': self.state.value,
            'location': {'lat': self.location.y, 'lon': self.location.x},
            'location_name': self.location_name,
            'affected_assets_count': len(self.affected_assets),
            'affected_assets': [a.name for a in self.affected_assets],
            'max_risk_score': self.max_risk_score,
            'title_en': self.title_en,
            'title_ar': self.title_ar,
            'description_en': self.description_en,
            'description_ar': self.description_ar,
            'evidence_urls': self.evidence_urls,
            'created_at': self.created_at.isoformat(),
            'acknowledged_at': self.acknowledged_at.isoformat() if self.acknowledged_at else None,
            'acknowledged_by': self.acknowledged_by,
            'resolved_at': self.resolved_at.isoformat() if self.resolved_at else None,
            'resolution': self.resolution,
            'metadata': self.metadata
        }
    
    def acknowledge(self, user_id: str):
        """Mark alert as acknowledged"""
        self.state = AlertState.ACKNOWLEDGED
        self.acknowledged_at = datetime.utcnow()
        self.acknowledged_by = user_id
        logger.info(f"Alert {self.alert_id} acknowledged by {user_id}")
    
    def resolve(self, resolution: str, user_id: str):
        """Mark alert as resolved"""
        self.state = AlertState.RESOLVED
        self.resolved_at = datetime.utcnow()
        self.resolution = resolution
        self.metadata['resolved_by'] = user_id
        logger.info(f"Alert {self.alert_id} resolved by {user_id}")
    
    def mark_false_positive(self, reason: str, user_id: str):
        """Mark alert as false positive"""
        self.state = AlertState.FALSE_POSITIVE
        self.resolution = f"False positive: {reason}"
        self.metadata['marked_false_by'] = user_id
        logger.info(f"Alert {self.alert_id} marked false positive by {user_id}")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# VULNERABILITY PROFILES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


VULNERABILITY_PROFILES = {
    "oil_pipeline": {
        "fire": 0.95,
        "flood": 0.60,
        "earthquake": 0.80,
        "landslide": 0.75,
        "construction": 0.70,
        "vegetation": 0.20,
        "deforestation": 0.10,
        "burned_area": 0.85,
        "urban_expansion": 0.50
    },
    "water_reservoir": {
        "fire": 0.10,
        "flood": 0.40,
        "drought": 0.90,
        "construction": 0.85,
        "pollution": 0.95,
        "sedimentation": 0.70,
        "deforestation": 0.60,
        "water_loss": 0.95,
        "vegetation_loss": 0.50
    },
    "power_substation": {
        "fire": 0.90,
        "flood": 0.95,
        "vegetation": 0.60,
        "dust_storm": 0.50,
        "construction": 0.40,
        "vegetation_gain": 0.65
    },
    "residential_area": {
        "fire": 0.85,
        "flood": 0.90,
        "landslide": 0.95,
        "pollution": 0.70,
        "infrastructure_failure": 0.75,
        "burned_area": 0.80,
        "water_gain": 0.85
    },
    "agricultural_land": {
        "drought": 0.95,
        "flood": 0.80,
        "fire": 0.70,
        "pest_outbreak": 0.85,
        "soil_erosion": 0.75,
        "water_loss": 0.90,
        "vegetation_loss": 0.85
    },
    "forest": {
        "fire": 0.90,
        "drought": 0.80,
        "deforestation": 0.95,
        "disease": 0.70,
        "climate_change": 0.75,
        "burned_area": 0.95,
        "vegetation_loss": 0.90
    },
    "road": {
        "flood": 0.85,
        "landslide": 0.90,
        "fire": 0.40,
        "soil_erosion": 0.70,
        "construction": 0.30,
        "water_gain": 0.80
    },
    "bridge": {
        "flood": 0.95,
        "earthquake": 0.85,
        "soil_erosion": 0.80,
        "fire": 0.30,
        "water_gain": 0.90
    },
    "industrial_facility": {
        "fire": 0.95,
        "flood": 0.85,
        "earthquake": 0.70,
        "pollution": 0.60,
        "construction": 0.50
    }
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# RISK CALCULATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


def calculate_proximity_factor(distance_m: float, event_type: str) -> float:
    """
    Calculate how proximity affects risk (0.0-1.0)
    
    Different events have different impact radii
    """
    # Impact radii in meters
    IMPACT_RADII = {
        "fire": {"critical": 2000, "high": 5000, "medium": 10000, "low": 20000},
        "flood": {"critical": 1000, "high": 3000, "medium": 5000, "low": 10000},
        "construction": {"critical": 500, "high": 1000, "medium": 2000, "low": 5000},
        "pollution": {"critical": 200, "high": 1000, "medium": 5000, "low": 10000},
        "burned_area": {"critical": 1000, "high": 3000, "medium": 8000, "low": 15000},
        "deforestation": {"critical": 500, "high": 2000, "medium": 5000, "low": 10000},
        "water_loss": {"critical": 500, "high": 2000, "medium": 5000, "low": 10000},
        "vegetation_loss": {"critical": 1000, "high": 3000, "medium": 8000, "low": 15000}
    }
    
    radii = IMPACT_RADII.get(event_type, IMPACT_RADII["fire"])  # Default to fire
    
    if distance_m < radii["critical"]:
        return 1.0  # Maximum proximity factor
    elif distance_m < radii["high"]:
        return 0.8
    elif distance_m < radii["medium"]:
        return 0.5
    elif distance_m < radii["low"]:
        return 0.2
    else:
        return 0.0  # Too far to matter


def calculate_asset_risk(
    asset: Asset,
    change_event: Any,
    distance_m: float
) -> AssetRisk:
    """
    Calculate comprehensive risk score for an asset
    
    Risk = Severity × Proximity × Vulnerability × Exposure
    
    Returns: AssetRisk object with components and final score
    """
    # Component 1: Event severity (from change_event.severity_score, 0-100)
    severity_component = change_event.severity_score / 100  # Normalize to 0-1
    
    # Component 2: Proximity factor (0-1)
    proximity_component = calculate_proximity_factor(distance_m, change_event.change_type.value)
    
    # Component 3: Vulnerability (from asset profile, 0-1)
    vulnerability = VULNERABILITY_PROFILES.get(asset.asset_type, {}).get(
        change_event.change_type.value,
        0.5  # Default if not defined
    )
    vulnerability_component = vulnerability
    
    # Component 4: Exposure (asset criticality, 0-1)
    exposure_component = asset.criticality_score / 100  # Normalize to 0-1
    
    # Calculate final risk score (0-100)
    risk_score = (
        severity_component *
        proximity_component *
        vulnerability_component *
        exposure_component *
        100
    )
    
    # Generate recommendation
    recommendation = generate_risk_recommendation(
        asset, change_event, risk_score, distance_m
    )
    
    # Estimate impact
    estimated_impact = estimate_asset_impact(
        asset, change_event, risk_score
    )
    
    return AssetRisk(
        asset=asset,
        change_event=change_event,
        distance_m=distance_m,
        risk_score=risk_score,
        severity_component=severity_component,
        proximity_component=proximity_component,
        vulnerability_component=vulnerability_component,
        exposure_component=exposure_component,
        recommendation=recommendation,
        estimated_impact=estimated_impact
    )


def generate_risk_recommendation(
    asset: Asset,
    change_event: Any,
    risk_score: float,
    distance_m: float
) -> str:
    """Generate action recommendation based on risk level"""
    
    distance_km = distance_m / 1000
    
    if risk_score > 80:
        return (
            f"🚨 CRITICAL: Immediate action required for {asset.name}. "
            f"{change_event.change_type.value} at {distance_km:.1f}km poses severe risk. "
            f"Recommend: Evacuate/shutdown, deploy emergency teams, monitor continuously."
        )
    elif risk_score > 60:
        return (
            f"⚠️ HIGH PRIORITY: Deploy inspection team to {asset.name} within 2 hours. "
            f"{change_event.change_type.value} at {distance_km:.1f}km requires immediate attention. "
            f"Prepare emergency response."
        )
    elif risk_score > 40:
        return (
            f"⚡ MEDIUM PRIORITY: Schedule inspection of {asset.name} within 24 hours. "
            f"Continue monitoring {change_event.change_type.value} at {distance_km:.1f}km. "
            f"Update emergency contacts."
        )
    elif risk_score > 20:
        return (
            f"ℹ️ LOW PRIORITY: Add {asset.name} to next routine inspection. "
            f"No immediate action required for {change_event.change_type.value} at {distance_km:.1f}km."
        )
    else:
        return (
            f"✅ INFORMATIONAL: {asset.name} is outside significant risk zone. "
            f"Continue routine monitoring."
        )


def estimate_asset_impact(
    asset: Asset,
    change_event: Any,
    risk_score: float
) -> str:
    """Estimate potential impact to asset"""
    
    if risk_score > 80:
        impacts = [
            "Total asset loss possible",
            "Service disruption 100%",
            "Safety risk to personnel",
            "Environmental damage likely",
            "Financial impact: > $1M"
        ]
    elif risk_score > 60:
        impacts = [
            "Partial damage possible",
            "Service disruption 50-80%",
            "Moderate safety risk",
            "Financial impact: $100K-$1M"
        ]
    elif risk_score > 40:
        impacts = [
            "Minor damage possible",
            "Service disruption 10-30%",
            "Low safety risk",
            "Financial impact: $10K-$100K"
        ]
    else:
        impacts = [
            "Minimal impact expected",
            "Service disruption < 5%",
            "Negligible safety risk",
            "Financial impact: < $10K"
        ]
    
    return " | ".join(impacts)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# RULES ENGINE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class AlertRulesEngine:
    """
    Main rules engine that evaluates detected changes and generates alerts
    """
    
    def __init__(self, db_pool=None):
        """
        Args:
            db_pool: Database connection pool (optional, for loading/storing rules)
        """
        self.db = db_pool
        self.rules: List[MonitoringRule] = []
        self.assets: List[Asset] = []
        
        logger.info("✅ AlertRulesEngine initialized")
    
    def load_default_rules(self):
        """Load default monitoring rules"""
        
        self.rules = [
            # Rule 1: Fire Near Oil Pipeline
            MonitoringRule(
                id=1,
                rule_name="Fire Near Oil Pipeline",
                rule_type=RuleType.PROXIMITY,
                trigger_event_types=["fire", "burned_area"],
                condition="distance_to_asset < 5000m",
                severity=AlertSeverity.CRITICAL,
                target_asset_types=["oil_pipeline"],
                proximity_threshold_m=5000,
                notification_config={
                    "ar": "⚠️ حريق على بعد {distance}م من خط أنابيب النفط #{asset_id}",
                    "en": "⚠️ Fire detected {distance}m from oil pipeline #{asset_id}"
                }
            ),
            
            # Rule 2: Construction Near Water Reservoir
            MonitoringRule(
                id=2,
                rule_name="Construction Near Water Reservoir",
                rule_type=RuleType.PROXIMITY,
                trigger_event_types=["construction", "urban_expansion"],
                condition="distance_to_asset < 1000m",
                severity=AlertSeverity.HIGH,
                target_asset_types=["water_reservoir"],
                proximity_threshold_m=1000,
                notification_config={
                    "ar": "🚧 بناء جديد على بعد {distance}م من خزان المياه #{asset_id}",
                    "en": "🚧 New construction {distance}m from water reservoir #{asset_id}"
                }
            ),
            
            # Rule 3: Vegetation Encroachment on Power Line
            MonitoringRule(
                id=3,
                rule_name="Vegetation Encroachment on Power Line",
                rule_type=RuleType.PROXIMITY,
                trigger_event_types=["vegetation_gain"],
                condition="distance_to_asset < 50m",
                severity=AlertSeverity.MEDIUM,
                target_asset_types=["power_line", "power_substation"],
                proximity_threshold_m=50,
                notification_config={
                    "ar": "🌳 نمو نباتي قرب خط الكهرباء #{asset_id} - تحتاج تنظيف",
                    "en": "🌳 Vegetation encroachment near power line #{asset_id} - clearing needed"
                }
            ),
            
            # Rule 4: Severe Vegetation Loss
            MonitoringRule(
                id=4,
                rule_name="Severe Vegetation Loss",
                rule_type=RuleType.THRESHOLD,
                trigger_event_types=["vegetation_loss", "deforestation"],
                condition="change_magnitude < -0.4",
                severity=AlertSeverity.HIGH,
                value_threshold=-0.4,
                notification_config={
                    "ar": "⚠️ انخفاض حاد في الغطاء النباتي في منطقة {location}",
                    "en": "⚠️ Severe vegetation loss in {location}"
                }
            ),
            
            # Rule 5: Reservoir Water Level Critical
            MonitoringRule(
                id=5,
                rule_name="Reservoir Water Level Critical",
                rule_type=RuleType.THRESHOLD,
                trigger_event_types=["water_loss"],
                condition="water_change > -50%",
                severity=AlertSeverity.CRITICAL,
                target_asset_types=["water_reservoir"],
                value_threshold=-0.5,
                notification_config={
                    "ar": "🚨 مستوى الخزان حرج: انخفض {change}%",
                    "en": "🚨 Critical reservoir level: dropped {change}%"
                }
            ),
            
            # Rule 6: Flood Near Residential Area
            MonitoringRule(
                id=6,
                rule_name="Flood Near Residential Area",
                rule_type=RuleType.PROXIMITY,
                trigger_event_types=["flood", "water_gain"],
                condition="distance_to_asset < 2000m",
                severity=AlertSeverity.CRITICAL,
                target_asset_types=["residential_area"],
                proximity_threshold_m=2000,
                notification_config={
                    "ar": "🌊 فيضان على بعد {distance}م من منطقة سكنية",
                    "en": "🌊 Flood {distance}m from residential area"
                }
            )
        ]
        
        logger.info(f"✅ Loaded {len(self.rules)} default monitoring rules")
    
    def add_asset(self, asset: Asset):
        """Add an asset to monitor"""
        self.assets.append(asset)
    
    def load_assets_from_db(self):
        """Load assets from database (placeholder)"""
        # In production, query PostGIS database for assets
        # SELECT * FROM gis_assets WHERE active = TRUE
        pass
    
    async def evaluate_change(
        self,
        change_event: Any,
        max_distance_m: float = 50000  # Don't check assets > 50km away
    ) -> List[GeospatialAlert]:
        """
        Evaluate a detected change against all active rules
        
        Args:
            change_event: ChangeDetection object from satellite_change_detection.py
            max_distance_m: Maximum distance to check for assets
        
        Returns:
            List of triggered alerts
        """
        logger.info(f"🔍 Evaluating change: {change_event.change_type.value}")
        
        triggered_alerts = []
        
        # Get change location (use centroid if polygon)
        if hasattr(change_event.geometry, 'centroid'):
            change_location = change_event.geometry.centroid
        else:
            change_location = change_event.geometry
        
        # Iterate through active rules
        for rule in self.rules:
            if not rule.active:
                continue
            
            # Check if this rule applies to this change type
            if change_event.change_type.value not in rule.trigger_event_types:
                continue
            
            logger.info(f"   Checking rule: {rule.rule_name}")
            
            # Find affected assets based on rule type
            if rule.rule_type == RuleType.PROXIMITY:
                # Proximity rule: Find assets within threshold distance
                affected_assets = self._find_assets_within_distance(
                    change_location,
                    rule.proximity_threshold_m,
                    rule.target_asset_types
                )
                
                if affected_assets:
                    # Calculate risks for each asset
                    asset_risks = []
                    for asset in affected_assets:
                        distance_m = asset.distance_to(change_location)
                        risk = calculate_asset_risk(asset, change_event, distance_m)
                        asset_risks.append(risk)
                    
                    # Sort by risk score
                    asset_risks.sort(key=lambda r: r.risk_score, reverse=True)
                    
                    # Create alert
                    alert = self._create_alert(
                        rule,
                        change_event,
                        change_location,
                        affected_assets,
                        asset_risks
                    )
                    
                    triggered_alerts.append(alert)
                    
                    # Update rule statistics
                    rule.last_triggered = datetime.utcnow()
                    rule.trigger_count += 1
            
            elif rule.rule_type == RuleType.THRESHOLD:
                # Threshold rule: Check if change magnitude exceeds threshold
                if change_event.change_magnitude < rule.value_threshold:
                    # Find all assets of target type (if specified)
                    if rule.target_asset_types:
                        affected_assets = self._find_assets_within_distance(
                            change_location,
                            max_distance_m,
                            rule.target_asset_types
                        )
                    else:
                        affected_assets = []
                    
                    # Calculate risks
                    asset_risks = []
                    for asset in affected_assets[:10]:  # Limit to top 10 closest
                        distance_m = asset.distance_to(change_location)
                        risk = calculate_asset_risk(asset, change_event, distance_m)
                        asset_risks.append(risk)
                    
                    asset_risks.sort(key=lambda r: r.risk_score, reverse=True)
                    
                    # Create alert
                    alert = self._create_alert(
                        rule,
                        change_event,
                        change_location,
                        affected_assets,
                        asset_risks
                    )
                    
                    triggered_alerts.append(alert)
                    
                    rule.last_triggered = datetime.utcnow()
                    rule.trigger_count += 1
        
        logger.info(f"✅ Evaluation complete: {len(triggered_alerts)} alerts triggered")
        
        return triggered_alerts
    
    def _find_assets_within_distance(
        self,
        location: Point,
        distance_m: float,
        asset_types: List[str]
    ) -> List[Asset]:
        """Find assets within distance of location"""
        
        nearby_assets = []
        
        for asset in self.assets:
            # Filter by type if specified
            if asset_types and asset.asset_type not in asset_types:
                continue
            
            # Calculate distance
            dist = asset.distance_to(location)
            
            if dist <= distance_m:
                nearby_assets.append(asset)
        
        return nearby_assets
    
    def _create_alert(
        self,
        rule: MonitoringRule,
        change_event: Any,
        location: Point,
        affected_assets: List[Asset],
        asset_risks: List[AssetRisk]
    ) -> GeospatialAlert:
        """Create a GeospatialAlert from rule and change"""
        
        # Generate alert ID
        alert_id = f"ALERT-{datetime.utcnow().strftime('%Y%m%d')}-{rule.id:03d}-{id(change_event) % 1000:03d}"
        
        # Get max risk score
        max_risk = max([r.risk_score for r in asset_risks]) if asset_risks else 0
        
        # Generate titles
        title_en = f"{rule.severity.value['icon']} {rule.rule_name}"
        title_ar = rule.notification_config.get('ar', title_en)
        
        # Generate descriptions
        description_en = (
            f"{change_event.change_type.value.replace('_', ' ').title()} detected. "
            f"Area affected: {change_event.area_km2:.2f}km². "
            f"{len(affected_assets)} asset(s) at risk."
        )
        
        description_ar = (
            f"تم رصد {change_event.change_type.value}. "
            f"المساحة المتأثرة: {change_event.area_km2:.2f} كم². "
            f"عدد الأصول المهددة: {len(affected_assets)}"
        )
        
        # Create alert
        alert = GeospatialAlert(
            alert_id=alert_id,
            rule=rule,
            change_event=change_event,
            severity=rule.severity,
            state=AlertState.NEW,
            location=location,
            location_name=f"Location ({location.y:.4f}, {location.x:.4f})",
            affected_assets=affected_assets,
            asset_risks=asset_risks,
            max_risk_score=max_risk,
            title_en=title_en,
            title_ar=title_ar,
            description_en=description_en,
            description_ar=description_ar,
            evidence_urls=change_event.evidence_images if hasattr(change_event, 'evidence_images') else []
        )
        
        return alert


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# UTILITY FUNCTIONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


def calculate_haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate great-circle distance between two points on Earth
    
    Returns: Distance in kilometers
    """
    # Radius of Earth in kilometers
    R = 6371.0
    
    # Convert to radians
    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)
    
    # Haversine formula
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    
    a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    
    distance = R * c
    
    return distance


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# EXAMPLE USAGE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


if __name__ == "__main__":
    """
    Example usage of alert rules engine
    """
    
    logging.basicConfig(level=logging.INFO)
    
    print("=" * 70)
    print("🚨 ALERT LOGIC AND RULES ENGINE - DEMO")
    print("=" * 70)
    
    # Create mock change detection (importing would cause circular dependency in demo)
    from dataclasses import dataclass as mock_dataclass, field as mock_field
    from datetime import datetime as mock_datetime
    
    @mock_dataclass
    class MockChangeType:
        value: str = "fire"
    
    @mock_dataclass
    class MockChangeDetection:
        change_type: MockChangeType = mock_field(default_factory=lambda: MockChangeType("fire"))
        severity_score: float = 85.0
        area_km2: float = 2.5
        change_magnitude: float = -0.6
        geometry: Point = mock_field(default_factory=lambda: Point(50.05, 26.05))
        evidence_images: list = mock_field(default_factory=list)
    
    # Create engine
    engine = AlertRulesEngine()
    engine.load_default_rules()
    
    print(f"\n✅ Loaded {len(engine.rules)} monitoring rules")
    
    # Add some test assets
    test_assets = [
        Asset(
            id=1,
            name="Oil Pipeline Section A",
            asset_type="oil_pipeline",
            location=Point(50.06, 26.06),  # ~11km from change
            geometry=None,
            criticality_score=95,
            vulnerability_profile=VULNERABILITY_PROFILES["oil_pipeline"]
        ),
        Asset(
            id=2,
            name="Oil Pipeline Section B",
            asset_type="oil_pipeline",
            location=Point(50.07, 26.05),  # ~2km from change
            geometry=None,
            criticality_score=95,
            vulnerability_profile=VULNERABILITY_PROFILES["oil_pipeline"]
        ),
        Asset(
            id=3,
            name="Water Reservoir Main",
            asset_type="water_reservoir",
            location=Point(50.10, 26.10),  # ~7km from change
            geometry=None,
            criticality_score=90,
            vulnerability_profile=VULNERABILITY_PROFILES["water_reservoir"]
        ),
    ]
    
    for asset in test_assets:
        engine.add_asset(asset)
    
    print(f"✅ Added {len(test_assets)} test assets")
    
    # Simulate change detection (async wrapped for demo)
    import asyncio
    
    async def test_evaluation():
        change_event = MockChangeDetection()
        
        print(f"\n📍 Simulated Change Event:")
        print(f"   Type: {change_event.change_type.value}")
        print(f"   Location: ({change_event.geometry.y:.4f}, {change_event.geometry.x:.4f})")
        print(f"   Severity: {change_event.severity_score}/100")
        print(f"   Area: {change_event.area_km2:.2f} km²")
        
        # Evaluate
        print(f"\n{'─' * 70}")
        alerts = await engine.evaluate_change(change_event)
        print(f"{'─' * 70}")
        
        print(f"\n🔔 Generated {len(alerts)} Alerts:\n")
        
        for i, alert in enumerate(alerts, 1):
            print(f"{i}. {alert.title_en}")
            print(f"   Alert ID: {alert.alert_id}")
            print(f"   Severity: {alert.severity.name} ({alert.severity.value['icon']})")
            print(f"   Max Risk Score: {alert.max_risk_score:.1f}/100")
            print(f"   Affected Assets: {len(alert.affected_assets)}")
            
            if alert.asset_risks:
                print(f"   Top Risks:")
                for j, risk in enumerate(alert.asset_risks[:3], 1):
                    print(f"      {j}. {risk.asset.name}")
                    print(f"         Distance: {risk.distance_m/1000:.1f}km")
                    print(f"         Risk Score: {risk.risk_score:.1f}/100")
                    print(f"         Recommendation: {risk.recommendation[:80]}...")
            print()
    
    asyncio.run(test_evaluation())
    
    print("=" * 70)
    print("✅ Demo Complete!")
    print("=" * 70)
    print("\n💡 Next Steps:")
    print("   1. Connect to PostGIS database for asset loading")
    print("   2. Integrate with notification system (Telegram, SMS, email)")
    print("   3. Store alerts in database")
    print("   4. Build alert management UI")
    print("   5. Add escalation logic for unacknowledged alerts")
