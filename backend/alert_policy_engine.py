"""
PHASE 17: ALERT POLICY ENGINE
===============================================
Intelligent alert filtering and notification management.

Purpose:
- Prevent alert spam (not every change = alert)
- Classify alerts by severity (LOW/MEDIUM/HIGH/CRITICAL)
- Apply quiet hours (suppress non-critical alerts at night)
- De-duplicate alerts (same area, same type within time window)
- Route alerts to appropriate channels and recipients
- Log suppressed alerts for transparency

Author: Digital Employees Project
Date: February 27, 2026
"""

import asyncio
import logging
from datetime import datetime, timedelta, time as dt_time
from typing import List, Dict, Optional, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum
import json

from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============================================================================
# DATA MODELS
# ============================================================================

class AlertSeverity(Enum):
    """Alert severity levels"""
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class NotificationChannel(Enum):
    """Available notification channels"""
    EMAIL = "email"
    TELEGRAM = "telegram"
    SMS = "sms"
    CALL = "call"


class SuppressionReason(Enum):
    """Reasons why an alert was suppressed"""
    BELOW_THRESHOLD = "below_threshold"
    QUIET_HOURS = "quiet_hours"
    DUPLICATE = "duplicate"
    POLICY_DISABLED = "policy_disabled"
    REPORT_ONLY_MODE = "report_only_mode"
    LOW_CONFIDENCE = "low_confidence"
    AREA_TOO_SMALL = "area_too_small"


@dataclass
class AlertPolicy:
    """
    Alert policy defining when and how to send notifications.
    """
    id: int
    org_id: int
    policy_name: str
    
    # Trigger conditions
    change_types: List[str]
    min_severity_score: float = 50.0
    min_area_km2: float = 0.01  # 1 hectare
    min_confidence: float = 0.7
    
    # Severity thresholds
    severity_thresholds: Dict[str, Dict[str, float]] = field(default_factory=lambda: {
        "LOW": {"min_score": 0, "max_score": 40},
        "MEDIUM": {"min_score": 40, "max_score": 70},
        "HIGH": {"min_score": 70, "max_score": 90},
        "CRITICAL": {"min_score": 90, "max_score": 100}
    })
    
    # Notification configuration
    notify_channels: Dict[str, List[str]] = field(default_factory=lambda: {
        "LOW": ["email"],
        "MEDIUM": ["email", "telegram"],
        "HIGH": ["email", "telegram", "sms"],
        "CRITICAL": ["email", "telegram", "sms", "call"]
    })
    
    notify_recipients: Dict[str, List[str]] = field(default_factory=dict)
    
    # Quiet mode
    quiet_mode_enabled: bool = True
    quiet_mode_start: dt_time = dt_time(22, 0)  # 10 PM
    quiet_mode_end: dt_time = dt_time(6, 0)      # 6 AM
    quiet_mode_allow_critical: bool = True
    
    # De-duplication
    dedup_enabled: bool = True
    dedup_time_window_hours: int = 24
    dedup_radius_m: float = 1000  # 1 km
    
    # Other settings
    report_only: bool = False
    active: bool = True
    
    metadata: Dict = field(default_factory=dict)


@dataclass
class ChangeEvent:
    """
    Detected change event from satellite analysis.
    """
    id: Optional[int]
    change_type: str  # 'fire', 'flood', 'construction', etc.
    detection_date: datetime
    location: Point
    geometry: Optional[Polygon]
    
    # Metrics
    severity_score: float  # 0-100
    confidence: float      # 0-1
    area_km2: float
    change_magnitude: float
    
    # Context
    image_before_date: datetime
    image_after_date: datetime
    satellite_source: str
    
    # Evidence
    evidence_images: List[str] = field(default_factory=list)
    metadata: Dict = field(default_factory=dict)


@dataclass
class ProcessedAlert:
    """
    Alert that has been processed through policy engine.
    """
    change_event: ChangeEvent
    severity: AlertSeverity
    should_send: bool
    suppression_reason: Optional[SuppressionReason]
    
    # Notification details
    channels: List[NotificationChannel]
    recipients: List[str]
    
    # Policy applied
    policy_id: int
    policy_name: str
    
    # Timing
    processed_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for logging"""
        return {
            "change_type": self.change_event.change_type,
            "severity": self.severity.value,
            "should_send": self.should_send,
            "suppression_reason": self.suppression_reason.value if self.suppression_reason else None,
            "channels": [c.value for c in self.channels],
            "recipients_count": len(self.recipients),
            "policy_name": self.policy_name,
            "severity_score": self.change_event.severity_score,
            "confidence": self.change_event.confidence,
            "area_km2": self.change_event.area_km2,
            "location": f"({self.change_event.location.y:.4f}, {self.change_event.location.x:.4f})",
            "processed_at": self.processed_at.isoformat()
        }


@dataclass
class AlertStatistics:
    """
    Statistics for alert processing.
    """
    total_events_processed: int = 0
    alerts_sent: int = 0
    alerts_suppressed: int = 0
    suppression_reasons: Dict[str, int] = field(default_factory=dict)
    alerts_by_severity: Dict[str, int] = field(default_factory=dict)
    
    def add_processed_alert(self, alert: ProcessedAlert):
        """Update statistics with processed alert"""
        self.total_events_processed += 1
        
        if alert.should_send:
            self.alerts_sent += 1
            severity = alert.severity.value
            self.alerts_by_severity[severity] = self.alerts_by_severity.get(severity, 0) + 1
        else:
            self.alerts_suppressed += 1
            if alert.suppression_reason:
                reason = alert.suppression_reason.value
                self.suppression_reasons[reason] = self.suppression_reasons.get(reason, 0) + 1
    
    def get_summary(self) -> Dict:
        """Get summary statistics"""
        return {
            "total_events_processed": self.total_events_processed,
            "alerts_sent": self.alerts_sent,
            "alerts_suppressed": self.alerts_suppressed,
            "suppression_rate": f"{(self.alerts_suppressed / self.total_events_processed * 100):.1f}%" if self.total_events_processed > 0 else "0%",
            "suppression_reasons": self.suppression_reasons,
            "alerts_by_severity": self.alerts_by_severity
        }


# ============================================================================
# ALERT POLICY ENGINE
# ============================================================================

class AlertPolicyEngine:
    """
    Intelligent alert filtering and notification management.
    
    Core responsibilities:
    1. Evaluate if detected change should trigger alert
    2. Classify alert severity
    3. Apply quiet hours
    4. De-duplicate alerts
    5. Route to appropriate channels
    6. Log all decisions for transparency
    """
    
    def __init__(self):
        """Initialize alert policy engine"""
        self.policies: Dict[int, AlertPolicy] = {}
        self.recent_alerts: List[Tuple[datetime, Point, str]] = []  # For deduplication
        self.statistics = AlertStatistics()
        
        logger.info("🚨 Alert Policy Engine initialized")
    
    # ========================================================================
    # POLICY MANAGEMENT
    # ========================================================================
    
    def load_policy(self, policy: AlertPolicy):
        """Load a policy into the engine"""
        self.policies[policy.id] = policy
        logger.info(f"✅ Loaded policy: {policy.policy_name} (ID: {policy.id})")
    
    def load_policies(self, policies: List[AlertPolicy]):
        """Load multiple policies"""
        for policy in policies:
            self.load_policy(policy)
        logger.info(f"✅ Loaded {len(policies)} policies")
    
    def get_active_policies(self, org_id: int) -> List[AlertPolicy]:
        """Get all active policies for an organization"""
        return [
            p for p in self.policies.values()
            if p.org_id == org_id and p.active
        ]
    
    # ========================================================================
    # ALERT EVALUATION
    # ========================================================================
    
    async def evaluate_change_event(
        self,
        change_event: ChangeEvent,
        org_id: int,
        policy_id: Optional[int] = None
    ) -> ProcessedAlert:
        """
        Evaluate if a change event should trigger an alert.
        
        Args:
            change_event: Detected change event
            org_id: Organization ID
            policy_id: Optional specific policy ID (otherwise use first matching)
        
        Returns:
            ProcessedAlert with decision and routing info
        """
        
        # Get applicable policy
        if policy_id:
            policy = self.policies.get(policy_id)
            if not policy:
                raise ValueError(f"Policy {policy_id} not found")
        else:
            policies = self.get_active_policies(org_id)
            # Find first policy that matches this change type
            policy = next(
                (p for p in policies if change_event.change_type in p.change_types),
                None
            )
            if not policy:
                # No matching policy - create default suppressed alert
                return ProcessedAlert(
                    change_event=change_event,
                    severity=AlertSeverity.LOW,
                    should_send=False,
                    suppression_reason=SuppressionReason.POLICY_DISABLED,
                    channels=[],
                    recipients=[],
                    policy_id=0,
                    policy_name="No matching policy"
                )
        
        # Evaluate through policy rules
        severity = self._classify_severity(change_event, policy)
        should_send, suppression_reason = await self._should_send_alert(
            change_event, policy, severity
        )
        
        # Determine notification channels and recipients
        channels = []
        recipients = []
        if should_send:
            channels = self._get_channels_for_severity(severity, policy)
            recipients = self._get_recipients_for_severity(severity, policy)
        
        # Create processed alert
        alert = ProcessedAlert(
            change_event=change_event,
            severity=severity,
            should_send=should_send,
            suppression_reason=suppression_reason,
            channels=channels,
            recipients=recipients,
            policy_id=policy.id,
            policy_name=policy.policy_name
        )
        
        # Update statistics
        self.statistics.add_processed_alert(alert)
        
        # Record for deduplication
        if should_send:
            self.recent_alerts.append((
                datetime.now(),
                change_event.location,
                change_event.change_type
            ))
            self._cleanup_old_alerts(policy.dedup_time_window_hours)
        
        # Log decision
        if should_send:
            logger.info(f"✅ ALERT APPROVED: {change_event.change_type} | "
                       f"Severity: {severity.value} | "
                       f"Score: {change_event.severity_score:.1f} | "
                       f"Channels: {[c.value for c in channels]}")
        else:
            logger.info(f"🔕 ALERT SUPPRESSED: {change_event.change_type} | "
                       f"Reason: {suppression_reason.value if suppression_reason else 'unknown'} | "
                       f"Score: {change_event.severity_score:.1f}")
        
        return alert
    
    # ========================================================================
    # SEVERITY CLASSIFICATION
    # ========================================================================
    
    def _classify_severity(
        self,
        change_event: ChangeEvent,
        policy: AlertPolicy
    ) -> AlertSeverity:
        """
        Classify alert severity based on event metrics.
        
        Uses policy's severity thresholds to map severity score to category.
        """
        score = change_event.severity_score
        
        for severity_name in ["CRITICAL", "HIGH", "MEDIUM", "LOW"]:
            threshold = policy.severity_thresholds.get(severity_name, {})
            min_score = threshold.get("min_score", 0)
            max_score = threshold.get("max_score", 100)
            
            if min_score <= score <= max_score:
                return AlertSeverity[severity_name]
        
        # Default to LOW if no match
        return AlertSeverity.LOW
    
    # ========================================================================
    # ALERT FILTERING
    # ========================================================================
    
    async def _should_send_alert(
        self,
        change_event: ChangeEvent,
        policy: AlertPolicy,
        severity: AlertSeverity
    ) -> Tuple[bool, Optional[SuppressionReason]]:
        """
        Determine if alert should be sent based on policy rules.
        
        Returns:
            (should_send, suppression_reason)
        """
        
        # Check 1: Report-only mode
        if policy.report_only:
            return False, SuppressionReason.REPORT_ONLY_MODE
        
        # Check 2: Minimum thresholds
        if change_event.severity_score < policy.min_severity_score:
            return False, SuppressionReason.BELOW_THRESHOLD
        
        if change_event.confidence < policy.min_confidence:
            return False, SuppressionReason.LOW_CONFIDENCE
        
        if change_event.area_km2 < policy.min_area_km2:
            return False, SuppressionReason.AREA_TOO_SMALL
        
        # Check 3: Quiet hours (allow CRITICAL alerts to pass through)
        if policy.quiet_mode_enabled:
            if self._is_quiet_hours(policy):
                if severity != AlertSeverity.CRITICAL or not policy.quiet_mode_allow_critical:
                    return False, SuppressionReason.QUIET_HOURS
        
        # Check 4: De-duplication
        if policy.dedup_enabled:
            if self._is_duplicate_alert(
                change_event,
                policy.dedup_radius_m,
                policy.dedup_time_window_hours
            ):
                return False, SuppressionReason.DUPLICATE
        
        # All checks passed - send alert
        return True, None
    
    def _is_quiet_hours(self, policy: AlertPolicy) -> bool:
        """Check if current time is within quiet hours"""
        now = datetime.now().time()
        start = policy.quiet_mode_start
        end = policy.quiet_mode_end
        
        # Handle quiet hours that span midnight
        if start < end:
            return start <= now <= end
        else:
            return now >= start or now <= end
    
    def _is_duplicate_alert(
        self,
        change_event: ChangeEvent,
        dedup_radius_m: float,
        dedup_time_window_hours: int
    ) -> bool:
        """
        Check if this alert is a duplicate of a recent alert.
        
        Duplicate = same change type within radius and time window.
        """
        cutoff_time = datetime.now() - timedelta(hours=dedup_time_window_hours)
        
        for alert_time, alert_location, alert_type in self.recent_alerts:
            # Check time window
            if alert_time < cutoff_time:
                continue
            
            # Check change type
            if alert_type != change_event.change_type:
                continue
            
            # Check proximity
            distance_m = self._calculate_distance(
                change_event.location,
                alert_location
            )
            
            if distance_m <= dedup_radius_m:
                logger.debug(f"Duplicate found: {alert_type} at {distance_m:.0f}m "
                           f"within {dedup_time_window_hours}h window")
                return True
        
        return False
    
    def _calculate_distance(self, point1: Point, point2: Point) -> float:
        """
        Calculate approximate distance between two points in meters.
        
        Uses simple Euclidean distance with lat/lon to meter conversion.
        For accurate distance, use PostGIS ST_Distance.
        """
        # Approximate conversion: 1 degree latitude ≈ 111,000 meters
        # 1 degree longitude ≈ 111,000 * cos(latitude) meters
        
        lat_diff = abs(point1.y - point2.y)
        lon_diff = abs(point1.x - point2.x)
        
        lat_meters = lat_diff * 111000
        lon_meters = lon_diff * 111000 * abs(point1.y / 90)  # Rough correction for latitude
        
        # Euclidean distance
        distance = (lat_meters ** 2 + lon_meters ** 2) ** 0.5
        return distance
    
    def _cleanup_old_alerts(self, time_window_hours: int):
        """Remove alerts older than time window from memory"""
        cutoff_time = datetime.now() - timedelta(hours=time_window_hours * 2)  # Keep 2x window
        self.recent_alerts = [
            (t, loc, typ) for t, loc, typ in self.recent_alerts
            if t >= cutoff_time
        ]
    
    # ========================================================================
    # NOTIFICATION ROUTING
    # ========================================================================
    
    def _get_channels_for_severity(
        self,
        severity: AlertSeverity,
        policy: AlertPolicy
    ) -> List[NotificationChannel]:
        """Get notification channels for given severity"""
        channel_names = policy.notify_channels.get(severity.value, ["email"])
        return [NotificationChannel(name) for name in channel_names]
    
    def _get_recipients_for_severity(
        self,
        severity: AlertSeverity,
        policy: AlertPolicy
    ) -> List[str]:
        """Get recipient list for given severity"""
        return policy.notify_recipients.get(severity.value, [])
    
    # ========================================================================
    # BATCH PROCESSING
    # ========================================================================
    
    async def evaluate_multiple_events(
        self,
        change_events: List[ChangeEvent],
        org_id: int
    ) -> List[ProcessedAlert]:
        """
        Evaluate multiple change events in batch.
        
        Returns list of processed alerts.
        """
        alerts = []
        for event in change_events:
            alert = await self.evaluate_change_event(event, org_id)
            alerts.append(alert)
        
        logger.info(f"📊 Batch processed {len(change_events)} events: "
                   f"{self.statistics.alerts_sent} sent, "
                   f"{self.statistics.alerts_suppressed} suppressed")
        
        return alerts
    
    # ========================================================================
    # REPORTING
    # ========================================================================
    
    def get_statistics(self) -> AlertStatistics:
        """Get current alert statistics"""
        return self.statistics
    
    def reset_statistics(self):
        """Reset statistics (e.g., at start of new day)"""
        self.statistics = AlertStatistics()
        logger.info("📊 Statistics reset")
    
    def generate_summary_report(self) -> str:
        """Generate human-readable summary report"""
        stats = self.statistics.get_summary()
        
        report = f"""
🚨 ALERT POLICY ENGINE - SUMMARY REPORT
{'='*70}

📊 Processing Statistics:
   Total Events: {stats['total_events_processed']}
   Alerts Sent: {stats['alerts_sent']}
   Alerts Suppressed: {stats['alerts_suppressed']}
   Suppression Rate: {stats['suppression_rate']}

🔕 Suppression Reasons:
"""
        for reason, count in stats['suppression_reasons'].items():
            report += f"   - {reason}: {count}\n"
        
        report += f"\n⚠️ Alerts by Severity:\n"
        for severity, count in stats['alerts_by_severity'].items():
            report += f"   - {severity}: {count}\n"
        
        report += f"\n{'='*70}\n"
        
        return report


# ============================================================================
# DATABASE INTEGRATION (PLACEHOLDER)
# ============================================================================

class PolicyDatabase:
    """
    Interface for loading policies from PostgreSQL.
    
    In production, connect to database and load policies.
    """
    
    @staticmethod
    async def load_policies_for_org(org_id: int) -> List[AlertPolicy]:
        """Load all policies for an organization from database"""
        # TODO: Implement database query
        # Example:
        # async with asyncpg.create_pool(DATABASE_URL) as pool:
        #     rows = await pool.fetch(
        #         "SELECT * FROM alert_policies WHERE org_id = $1 AND active = TRUE",
        #         org_id
        #     )
        #     return [AlertPolicy(**row) for row in rows]
        
        logger.warning("PolicyDatabase.load_policies_for_org not implemented - using mock")
        return []
    
    @staticmethod
    async def log_suppressed_alert(
        execution_log_id: int,
        change_event: ChangeEvent,
        suppression_reason: SuppressionReason,
        policy: AlertPolicy
    ):
        """Log suppressed alert to database for transparency"""
        # TODO: Implement database insert
        # INSERT INTO alert_suppression_log (...)
        logger.debug(f"Logged suppressed alert: {change_event.change_type} - {suppression_reason.value}")


# ============================================================================
# DEMO & TESTING
# ============================================================================

async def demo():
    """Demonstrate alert policy engine"""
    
    print("="*70)
    print("🚨 ALERT POLICY ENGINE - DEMO")
    print("="*70)
    
    # Initialize engine
    engine = AlertPolicyEngine()
    
    # Create sample policy
    policy = AlertPolicy(
        id=1,
        org_id=1,
        policy_name="Fire Alert Policy - High Sensitivity",
        change_types=["fire", "burned_area"],
        min_severity_score=50.0,
        min_area_km2=0.01,  # 1 hectare
        min_confidence=0.7,
        quiet_mode_enabled=True,
        quiet_mode_start=dt_time(22, 0),
        quiet_mode_end=dt_time(6, 0),
        quiet_mode_allow_critical=True,
        dedup_enabled=True,
        dedup_time_window_hours=24,
        dedup_radius_m=1000,
        notify_recipients={
            "LOW": ["analyst@example.com"],
            "MEDIUM": ["operations@example.com"],
            "HIGH": ["operations@example.com", "director@example.com"],
            "CRITICAL": ["emergency@example.com", "director@example.com"]
        }
    )
    
    engine.load_policy(policy)
    print(f"\n✅ Loaded policy: {policy.policy_name}")
    
    # Test Case 1: CRITICAL alert (should send)
    print("\n" + "="*70)
    print("TEST CASE 1: CRITICAL Fire Alert (severity=95)")
    print("="*70)
    
    event1 = ChangeEvent(
        id=1,
        change_type="fire",
        detection_date=datetime.now(),
        location=Point(50.20, 26.30),
        geometry=None,
        severity_score=95.0,
        confidence=0.9,
        area_km2=2.5,
        change_magnitude=-0.8,
        image_before_date=datetime.now() - timedelta(days=1),
        image_after_date=datetime.now(),
        satellite_source="sentinel2"
    )
    
    alert1 = await engine.evaluate_change_event(event1, org_id=1)
    print(f"\n   Result: {'✅ SENT' if alert1.should_send else '🔕 SUPPRESSED'}")
    print(f"   Severity: {alert1.severity.value}")
    print(f"   Channels: {[c.value for c in alert1.channels]}")
    print(f"   Recipients: {len(alert1.recipients)} people")
    
    # Test Case 2: Low severity (should suppress)
    print("\n" + "="*70)
    print("TEST CASE 2: Low Severity Change (severity=30)")
    print("="*70)
    
    event2 = ChangeEvent(
        id=2,
        change_type="fire",
        detection_date=datetime.now(),
        location=Point(50.21, 26.31),
        geometry=None,
        severity_score=30.0,  # Below threshold
        confidence=0.8,
        area_km2=0.5,
        change_magnitude=-0.2,
        image_before_date=datetime.now() - timedelta(days=1),
        image_after_date=datetime.now(),
        satellite_source="sentinel2"
    )
    
    alert2 = await engine.evaluate_change_event(event2, org_id=1)
    print(f"\n   Result: {'✅ SENT' if alert2.should_send else '🔕 SUPPRESSED'}")
    print(f"   Suppression Reason: {alert2.suppression_reason.value if alert2.suppression_reason else 'N/A'}")
    
    # Test Case 3: Duplicate alert (should suppress)
    print("\n" + "="*70)
    print("TEST CASE 3: Duplicate Alert (same location within 1km)")
    print("="*70)
    
    event3 = ChangeEvent(
        id=3,
        change_type="fire",
        detection_date=datetime.now(),
        location=Point(50.205, 26.305),  # Very close to event1
        geometry=None,
        severity_score=90.0,
        confidence=0.85,
        area_km2=1.8,
        change_magnitude=-0.7,
        image_before_date=datetime.now() - timedelta(days=1),
        image_after_date=datetime.now(),
        satellite_source="sentinel2"
    )
    
    alert3 = await engine.evaluate_change_event(event3, org_id=1)
    print(f"\n   Result: {'✅ SENT' if alert3.should_send else '🔕 SUPPRESSED'}")
    print(f"   Suppression Reason: {alert3.suppression_reason.value if alert3.suppression_reason else 'N/A'}")
    
    # Test Case 4: Quiet hours (simulate night time)
    print("\n" + "="*70)
    print("TEST CASE 4: MEDIUM Alert During Quiet Hours")
    print("="*70)
    print("   Note: Would be suppressed if current time is between 22:00-06:00")
    print(f"   Current time: {datetime.now().strftime('%H:%M')}")
    print(f"   Quiet hours: {policy.quiet_mode_start.strftime('%H:%M')} - {policy.quiet_mode_end.strftime('%H:%M')}")
    
    event4 = ChangeEvent(
        id=4,
        change_type="fire",
        detection_date=datetime.now(),
        location=Point(50.25, 26.28),
        geometry=None,
        severity_score=65.0,  # MEDIUM
        confidence=0.75,
        area_km2=1.2,
        change_magnitude=-0.5,
        image_before_date=datetime.now() - timedelta(days=1),
        image_after_date=datetime.now(),
        satellite_source="sentinel2"
    )
    
    alert4 = await engine.evaluate_change_event(event4, org_id=1)
    print(f"\n   Result: {'✅ SENT' if alert4.should_send else '🔕 SUPPRESSED'}")
    if alert4.suppression_reason:
        print(f"   Suppression Reason: {alert4.suppression_reason.value}")
    
    # Summary
    print("\n" + "="*70)
    print("📊 SUMMARY REPORT")
    print("="*70)
    print(engine.generate_summary_report())
    
    print("\n" + "="*70)
    print("✅ Demo Complete!")
    print("="*70)
    
    print("\n💡 Key Features Demonstrated:")
    print("   ✅ Severity classification (LOW/MEDIUM/HIGH/CRITICAL)")
    print("   ✅ Threshold filtering (severity, confidence, area)")
    print("   ✅ Duplicate detection (same area within time window)")
    print("   ✅ Quiet hours (suppress non-critical alerts at night)")
    print("   ✅ Channel routing (email/telegram/sms based on severity)")
    print("   ✅ Statistics tracking (sent/suppressed counts)")
    print("\n🎯 Production Ready: Connect to PostgreSQL and integrate with Phase 16")


if __name__ == "__main__":
    asyncio.run(demo())
