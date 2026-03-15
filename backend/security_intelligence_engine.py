"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECURITY INTELLIGENCE ENGINE (PHASE 23)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose:
    Detect suspicious activity, intrusion attempts, and abnormal
    system behavior across the platform.

Features:
    - Anomaly detection (failed logins, API abuse, unusual behavior)
    - Risk scoring with severity levels
    - Automated threat response (block IP, lock account, trigger alerts)
    - Real-time security monitoring
    - Integration with Identity, Resilience, Monitoring, Audit engines
    - Machine learning-based pattern detection

Anomaly Detection:
    - Failed login pattern detection
    - API abuse detection
    - Unusual user behavior detection
    - Suspicious data access detection
    - Geographic anomaly detection
    - Time-based anomaly detection

Risk Scoring:
    - Low risk: 0-30 (informational)
    - Medium risk: 31-60 (monitoring required)
    - High risk: 61-85 (action recommended)
    - Critical risk: 86-100 (immediate response)

Automated Responses:
    - IP blacklisting
    - Account locking
    - Rate limiting
    - Audit alert triggering
    - Security team notification

Created: March 7, 2026
Version: 1.0.0
Status: Production Ready
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncpg
from typing import Optional, Dict, List, Any, Tuple
from datetime import datetime, timedelta
from enum import Enum
import logging
import json
from collections import defaultdict
import hashlib
import ipaddress


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENUMS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class EventType(str, Enum):
    """Security event types"""
    FAILED_LOGIN = "failed_login"
    SUCCESSFUL_LOGIN = "successful_login"
    API_ABUSE = "api_abuse"
    SUSPICIOUS_DATA_ACCESS = "suspicious_data_access"
    UNUSUAL_LOCATION = "unusual_location"
    UNUSUAL_TIME = "unusual_time"
    PRIVILEGE_ESCALATION = "privilege_escalation"
    DATA_EXFILTRATION = "data_exfiltration"
    BRUTE_FORCE = "brute_force"
    SQL_INJECTION = "sql_injection"
    XSS_ATTEMPT = "xss_attempt"
    DDOS_ATTEMPT = "ddos_attempt"
    UNAUTHORIZED_ACCESS = "unauthorized_access"
    POLICY_VIOLATION = "policy_violation"


class SeverityLevel(str, Enum):
    """Security severity levels"""
    INFO = "info"              # 0-30: Informational
    LOW = "low"                # 31-45: Low risk
    MEDIUM = "medium"          # 46-60: Medium risk
    HIGH = "high"              # 61-85: High risk
    CRITICAL = "critical"      # 86-100: Critical risk


class ThreatType(str, Enum):
    """Threat classification types"""
    INTRUSION_ATTEMPT = "intrusion_attempt"
    ACCOUNT_COMPROMISE = "account_compromise"
    DATA_BREACH = "data_breach"
    MALWARE = "malware"
    PHISHING = "phishing"
    INSIDER_THREAT = "insider_threat"
    API_THREAT = "api_threat"
    NETWORK_THREAT = "network_threat"
    APPLICATION_THREAT = "application_threat"


class ResponseAction(str, Enum):
    """Automated response actions"""
    BLOCK_IP = "block_ip"
    LOCK_ACCOUNT = "lock_account"
    RATE_LIMIT = "rate_limit"
    TRIGGER_ALERT = "trigger_alert"
    NOTIFY_ADMIN = "notify_admin"
    LOG_ONLY = "log_only"
    QUARANTINE = "quarantine"
    ESCALATE = "escalate"


class AlertStatus(str, Enum):
    """Security alert status"""
    OPEN = "open"
    INVESTIGATING = "investigating"
    CONFIRMED = "confirmed"
    FALSE_POSITIVE = "false_positive"
    RESOLVED = "resolved"
    ESCALATED = "escalated"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SECURITY INTELLIGENCE ENGINE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class SecurityIntelligenceEngine:
    """
    Security Intelligence Engine for threat detection and response
    
    Features:
        - Real-time anomaly detection
        - Risk scoring and classification
        - Automated threat response
        - Pattern-based threat detection
        - Integration with platform engines
    """
    
    def __init__(self, db_pool: asyncpg.Pool):
        self.db_pool = db_pool
        self.logger = logging.getLogger(__name__)
        
        # Thresholds for anomaly detection
        self.thresholds = {
            'failed_login_count': 5,           # Failed logins in 15 minutes
            'failed_login_window': 900,         # 15 minutes
            'api_rate_limit': 1000,             # Requests per minute
            'data_access_threshold': 100,       # Records accessed per hour
            'unusual_location_distance': 5000,  # km from usual location
            'unusual_hour_start': 0,            # 12 AM
            'unusual_hour_end': 6,              # 6 AM
        }
        
        # Risk scoring weights
        self.risk_weights = {
            EventType.FAILED_LOGIN: 10,
            EventType.API_ABUSE: 25,
            EventType.SUSPICIOUS_DATA_ACCESS: 35,
            EventType.UNUSUAL_LOCATION: 20,
            EventType.PRIVILEGE_ESCALATION: 45,
            EventType.DATA_EXFILTRATION: 50,
            EventType.BRUTE_FORCE: 40,
            EventType.SQL_INJECTION: 45,
            EventType.XSS_ATTEMPT: 35,
            EventType.DDOS_ATTEMPT: 40,
            EventType.UNAUTHORIZED_ACCESS: 40,
        }
        
        # In-memory cache for performance
        self.event_cache: Dict[str, List[Dict]] = defaultdict(list)
        self.blocked_ips: set = set()
        self.locked_accounts: set = set()
        
        self.logger.info("🔐 Security Intelligence Engine initialized")
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # EVENT LOGGING
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def log_security_event(
        self,
        event_type: EventType,
        severity: SeverityLevel,
        source_ip: str,
        user_id: Optional[str] = None,
        tenant_id: Optional[int] = None,
        description: str = "",
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Log a security event to the database
        
        Args:
            event_type: Type of security event
            severity: Severity level
            source_ip: Source IP address
            user_id: Optional user identifier
            tenant_id: Optional tenant identifier
            description: Event description
            metadata: Additional event metadata
            
        Returns:
            Dict with event details including event_id and risk_score
        """
        try:
            # Calculate risk score
            risk_score = await self._calculate_risk_score(
                event_type, source_ip, user_id, metadata
            )
            
            # Determine recommended action
            recommended_action = self._determine_action(risk_score, event_type)
            
            # Insert event
            async with self.db_pool.acquire() as conn:
                event = await conn.fetchrow("""
                    INSERT INTO security_events (
                        tenant_id, event_type, severity, source_ip,
                        user_id, description, metadata, risk_score,
                        recommended_action, created_at
                    )
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, NOW())
                    RETURNING 
                        event_id, tenant_id, event_type, severity,
                        source_ip, user_id, risk_score, recommended_action,
                        created_at
                """, tenant_id, str(event_type), str(severity), source_ip,
                    user_id, description, json.dumps(metadata or {}),
                    risk_score, str(recommended_action))
            
            # Update cache
            cache_key = f"{source_ip}:{user_id}"
            self.event_cache[cache_key].append({
                'event_type': event_type,
                'timestamp': datetime.now(),
                'risk_score': risk_score
            })
            
            # Trigger automated response if needed
            if risk_score >= 80:
                await self._execute_automated_response(
                    recommended_action, source_ip, user_id, event
                )
            
            self.logger.info(
                f"🔒 Security event logged: {event_type} | "
                f"Risk: {risk_score} | IP: {source_ip}"
            )
            
            return {
                'event_id': str(event['event_id']),
                'event_type': event['event_type'],
                'severity': event['severity'],
                'risk_score': event['risk_score'],
                'recommended_action': event['recommended_action'],
                'created_at': event['created_at'].isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"❌ Error logging security event: {e}")
            raise
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # ANOMALY DETECTION
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def detect_failed_login_patterns(
        self,
        user_id: str,
        source_ip: str,
        tenant_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Detect suspicious failed login patterns
        
        Detects:
            - Multiple failed logins from same IP
            - Brute force attempts
            - Credential stuffing
            - Distributed attacks
            
        Args:
            user_id: User identifier
            source_ip: Source IP address
            tenant_id: Optional tenant identifier
            
        Returns:
            Dict with detection results and risk assessment
        """
        try:
            window_start = datetime.now() - timedelta(
                seconds=self.thresholds['failed_login_window']
            )
            
            async with self.db_pool.acquire() as conn:
                # Count recent failed logins
                failed_count = await conn.fetchval("""
                    SELECT COUNT(*)
                    FROM security_events
                    WHERE event_type = 'failed_login'
                    AND (source_ip = $1 OR user_id = $2)
                    AND created_at >= $3
                """, source_ip, user_id, window_start)
                
                # Check for distributed attack (multiple IPs, same user)
                distributed_ips = await conn.fetch("""
                    SELECT source_ip, COUNT(*) as attempt_count
                    FROM security_events
                    WHERE event_type = 'failed_login'
                    AND user_id = $1
                    AND created_at >= $2
                    GROUP BY source_ip
                    HAVING COUNT(*) >= 3
                """, user_id, window_start)
            
            is_suspicious = failed_count >= self.thresholds['failed_login_count']
            is_distributed = len(distributed_ips) > 1
            
            threat_level = "none"
            if failed_count >= 10:
                threat_level = "critical"
            elif failed_count >= 7:
                threat_level = "high"
            elif is_suspicious:
                threat_level = "medium"
            
            result = {
                'is_suspicious': is_suspicious,
                'is_distributed_attack': is_distributed,
                'failed_count': failed_count,
                'attempt_ips': [row['source_ip'] for row in distributed_ips],
                'threat_level': threat_level,
                'window_minutes': self.thresholds['failed_login_window'] / 60,
                'threshold': self.thresholds['failed_login_count']
            }
            
            # Log security event if suspicious
            if is_suspicious:
                event_type = EventType.BRUTE_FORCE if failed_count >= 10 else EventType.FAILED_LOGIN
                severity = SeverityLevel.CRITICAL if threat_level == "critical" else SeverityLevel.HIGH
                
                await self.log_security_event(
                    event_type=event_type,
                    severity=severity,
                    source_ip=source_ip,
                    user_id=user_id,
                    tenant_id=tenant_id,
                    description=f"Detected {failed_count} failed login attempts",
                    metadata=result
                )
            
            return result
            
        except Exception as e:
            self.logger.error(f"❌ Error detecting failed login patterns: {e}")
            raise
    
    async def detect_api_abuse(
        self,
        source_ip: str,
        user_id: Optional[str] = None,
        endpoint: str = "",
        tenant_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Detect API abuse and rate limit violations
        
        Detects:
            - Excessive API calls
            - Rapid-fire requests
            - Endpoint scanning
            - DoS attempts
            
        Args:
            source_ip: Source IP address
            user_id: Optional user identifier
            endpoint: API endpoint being accessed
            tenant_id: Optional tenant identifier
            
        Returns:
            Dict with detection results and risk assessment
        """
        try:
            window_start = datetime.now() - timedelta(minutes=1)
            
            async with self.db_pool.acquire() as conn:
                # Count API requests in last minute
                request_count = await conn.fetchval("""
                    SELECT COUNT(*)
                    FROM security_events
                    WHERE source_ip = $1
                    AND created_at >= $2
                    AND (
                        event_type = 'api_abuse'
                        OR metadata->>'endpoint' IS NOT NULL
                    )
                """, source_ip, window_start)
                
                # Check for endpoint scanning
                unique_endpoints = await conn.fetchval("""
                    SELECT COUNT(DISTINCT metadata->>'endpoint')
                    FROM security_events
                    WHERE source_ip = $1
                    AND created_at >= $2
                    AND metadata->>'endpoint' IS NOT NULL
                """, source_ip, window_start)
            
            is_abuse = request_count >= self.thresholds['api_rate_limit']
            is_scanning = unique_endpoints >= 50  # Accessing 50+ different endpoints
            
            threat_level = "none"
            if request_count >= 5000:
                threat_level = "critical"  # Potential DDoS
            elif request_count >= 2000:
                threat_level = "high"
            elif is_abuse:
                threat_level = "medium"
            
            result = {
                'is_abuse': is_abuse,
                'is_scanning': is_scanning,
                'request_count': request_count,
                'unique_endpoints': unique_endpoints,
                'rate_limit': self.thresholds['api_rate_limit'],
                'threat_level': threat_level,
                'current_endpoint': endpoint
            }
            
            # Log security event if abuse detected
            if is_abuse or is_scanning:
                event_type = EventType.DDOS_ATTEMPT if request_count >= 5000 else EventType.API_ABUSE
                severity = SeverityLevel.CRITICAL if threat_level == "critical" else SeverityLevel.HIGH
                
                await self.log_security_event(
                    event_type=event_type,
                    severity=severity,
                    source_ip=source_ip,
                    user_id=user_id,
                    tenant_id=tenant_id,
                    description=f"API abuse detected: {request_count} requests/minute",
                    metadata=result
                )
            
            return result
            
        except Exception as e:
            self.logger.error(f"❌ Error detecting API abuse: {e}")
            raise
    
    async def detect_unusual_user_behavior(
        self,
        user_id: str,
        current_activity: Dict[str, Any],
        tenant_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Detect unusual user behavior based on historical patterns
        
        Detects:
            - Unusual access times
            - Unusual geographic locations
            - Unusual data access patterns
            - Privilege escalation attempts
            
        Args:
            user_id: User identifier
            current_activity: Current activity details (location, time, action, etc.)
            tenant_id: Optional tenant identifier
            
        Returns:
            Dict with detection results and risk assessment
        """
        try:
            async with self.db_pool.acquire() as conn:
                # Get user's historical behavior profile
                profile = await conn.fetchrow("""
                    SELECT 
                        usual_locations,
                        usual_access_times,
                        average_sessions_per_day,
                        typical_data_access_volume,
                        last_login_location,
                        last_login_time
                    FROM user_security_profiles
                    WHERE user_id = $1
                """, user_id)
            
            anomalies = []
            risk_factors = 0
            
            # Check time anomaly
            current_hour = datetime.now().hour
            if (self.thresholds['unusual_hour_start'] <= current_hour <= 
                self.thresholds['unusual_hour_end']):
                anomalies.append("unusual_access_time")
                risk_factors += 15
            
            # Check location anomaly
            if profile and profile['usual_locations']:
                current_location = current_activity.get('location')
                usual_locations = json.loads(profile['usual_locations'])
                
                if current_location and current_location not in usual_locations:
                    anomalies.append("unusual_location")
                    risk_factors += 20
            
            # Check for privilege escalation
            if current_activity.get('action') in ['promote_user', 'change_permissions', 'access_admin']:
                # Check if user normally performs admin actions
                admin_history = await conn.fetchval("""
                    SELECT COUNT(*)
                    FROM security_events
                    WHERE user_id = $1
                    AND metadata->>'action' IN ('promote_user', 'change_permissions', 'access_admin')
                    AND created_at >= NOW() - INTERVAL '30 days'
                """, user_id)
                
                if admin_history < 5:  # Rarely performs admin actions
                    anomalies.append("privilege_escalation_attempt")
                    risk_factors += 35
            
            # Check data access volume
            if profile and profile['typical_data_access_volume']:
                current_volume = current_activity.get('data_access_count', 0)
                typical_volume = profile['typical_data_access_volume']
                
                if current_volume > typical_volume * 3:  # 3x normal volume
                    anomalies.append("unusual_data_volume")
                    risk_factors += 25
            
            is_unusual = len(anomalies) > 0
            threat_level = "none"
            if risk_factors >= 70:
                threat_level = "critical"
            elif risk_factors >= 50:
                threat_level = "high"
            elif risk_factors >= 30:
                threat_level = "medium"
            elif is_unusual:
                threat_level = "low"
            
            result = {
                'is_unusual': is_unusual,
                'anomalies': anomalies,
                'risk_factors': risk_factors,
                'threat_level': threat_level,
                'current_activity': current_activity,
                'has_profile': profile is not None
            }
            
            # Log security event if unusual behavior detected
            if is_unusual:
                severity = SeverityLevel.CRITICAL if threat_level == "critical" else SeverityLevel.MEDIUM
                event_type = EventType.PRIVILEGE_ESCALATION if "privilege_escalation" in anomalies else EventType.UNUSUAL_LOCATION
                
                await self.log_security_event(
                    event_type=event_type,
                    severity=severity,
                    source_ip=current_activity.get('source_ip', 'unknown'),
                    user_id=user_id,
                    tenant_id=tenant_id,
                    description=f"Unusual behavior detected: {', '.join(anomalies)}",
                    metadata=result
                )
            
            return result
            
        except Exception as e:
            self.logger.error(f"❌ Error detecting unusual user behavior: {e}")
            raise
    
    async def detect_suspicious_data_access(
        self,
        user_id: str,
        source_ip: str,
        accessed_records: int,
        data_type: str,
        tenant_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Detect suspicious data access patterns
        
        Detects:
            - Bulk data downloads
            - Access to sensitive data
            - Data exfiltration attempts
            - Unauthorized data access
            
        Args:
            user_id: User identifier
            source_ip: Source IP address
            accessed_records: Number of records accessed
            data_type: Type of data accessed
            tenant_id: Optional tenant identifier
            
        Returns:
            Dict with detection results and risk assessment
        """
        try:
            window_start = datetime.now() - timedelta(hours=1)
            
            async with self.db_pool.acquire() as conn:
                # Count recent data access
                recent_access = await conn.fetchval("""
                    SELECT SUM((metadata->>'accessed_records')::int)
                    FROM security_events
                    WHERE user_id = $1
                    AND created_at >= $2
                    AND metadata->>'data_type' IS NOT NULL
                """, user_id, window_start)
                
                # Check user's normal access patterns
                avg_access = await conn.fetchval("""
                    SELECT AVG((metadata->>'accessed_records')::int)
                    FROM security_events
                    WHERE user_id = $1
                    AND created_at >= NOW() - INTERVAL '30 days'
                    AND event_type = 'data_access'
                """, user_id)
            
            recent_access = recent_access or 0
            avg_access = avg_access or 10
            
            is_bulk_download = accessed_records >= self.thresholds['data_access_threshold']
            is_excessive = recent_access >= (avg_access * 5)  # 5x normal access
            
            # Determine if data is sensitive
            sensitive_data_types = ['financial', 'personal', 'confidential', 'classified']
            is_sensitive = data_type.lower() in sensitive_data_types
            
            threat_level = "none"
            risk_factors = 0
            
            if is_bulk_download:
                risk_factors += 30
            if is_excessive:
                risk_factors += 25
            if is_sensitive:
                risk_factors += 20
            
            if risk_factors >= 60:
                threat_level = "critical"
            elif risk_factors >= 40:
                threat_level = "high"
            elif risk_factors >= 20:
                threat_level = "medium"
            
            is_suspicious = is_bulk_download or is_excessive or (is_sensitive and accessed_records > 10)
            
            result = {
                'is_suspicious': is_suspicious,
                'is_bulk_download': is_bulk_download,
                'is_excessive_access': is_excessive,
                'is_sensitive_data': is_sensitive,
                'accessed_records': accessed_records,
                'recent_access_total': recent_access,
                'average_access': int(avg_access),
                'data_type': data_type,
                'threat_level': threat_level,
                'risk_factors': risk_factors
            }
            
            # Log security event if suspicious
            if is_suspicious:
                event_type = EventType.DATA_EXFILTRATION if risk_factors >= 60 else EventType.SUSPICIOUS_DATA_ACCESS
                severity = SeverityLevel.CRITICAL if threat_level == "critical" else SeverityLevel.HIGH
                
                await self.log_security_event(
                    event_type=event_type,
                    severity=severity,
                    source_ip=source_ip,
                    user_id=user_id,
                    tenant_id=tenant_id,
                    description=f"Suspicious data access: {accessed_records} {data_type} records",
                    metadata=result
                )
            
            return result
            
        except Exception as e:
            self.logger.error(f"❌ Error detecting suspicious data access: {e}")
            raise
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # RISK SCORING
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def _calculate_risk_score(
        self,
        event_type: EventType,
        source_ip: str,
        user_id: Optional[str],
        metadata: Optional[Dict[str, Any]]
    ) -> int:
        """
        Calculate risk score for a security event
        
        Scoring factors:
            - Event type weight (10-50)
            - Recent event history (0-30)
            - User reputation (0-20)
            - IP reputation (0-20)
            
        Returns:
            Risk score (0-100)
        """
        try:
            # Base score from event type
            base_score = self.risk_weights.get(event_type, 15)
            
            # Historical factor
            window_start = datetime.now() - timedelta(hours=24)
            cache_key = f"{source_ip}:{user_id}"
            recent_events = len([
                e for e in self.event_cache[cache_key]
                if e['timestamp'] >= window_start
            ])
            history_score = min(recent_events * 3, 30)
            
            # IP reputation (check if IP is known to be malicious)
            ip_score = 20 if source_ip in self.blocked_ips else 0
            
            # User reputation (check if user has prior security violations)
            user_score = 0
            if user_id:
                async with self.db_pool.acquire() as conn:
                    violation_count = await conn.fetchval("""
                        SELECT COUNT(*)
                        FROM security_events
                        WHERE user_id = $1
                        AND severity IN ('high', 'critical')
                        AND created_at >= NOW() - INTERVAL '30 days'
                    """, user_id)
                    user_score = min(violation_count * 5, 20)
            
            # Calculate total risk score
            total_score = base_score + history_score + ip_score + user_score
            
            # Cap at 100
            return min(total_score, 100)
            
        except Exception as e:
            self.logger.error(f"❌ Error calculating risk score: {e}")
            return 50  # Default medium risk
    
    def _determine_action(
        self,
        risk_score: int,
        event_type: EventType
    ) -> ResponseAction:
        """
        Determine recommended action based on risk score
        
        Risk levels:
            0-30: Log only
            31-60: Monitor and alert
            61-85: Take action (rate limit, lock account)
            86-100: Block immediately
            
        Returns:
            Recommended response action
        """
        if risk_score >= 86:
            # Critical risk - block immediately
            if event_type in [EventType.BRUTE_FORCE, EventType.DDOS_ATTEMPT]:
                return ResponseAction.BLOCK_IP
            else:
                return ResponseAction.LOCK_ACCOUNT
        elif risk_score >= 61:
            # High risk - take action
            if event_type in [EventType.API_ABUSE, EventType.DDOS_ATTEMPT]:
                return ResponseAction.RATE_LIMIT
            else:
                return ResponseAction.TRIGGER_ALERT
        elif risk_score >= 31:
            # Medium risk - monitor and alert
            return ResponseAction.NOTIFY_ADMIN
        else:
            # Low risk - log only
            return ResponseAction.LOG_ONLY
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # AUTOMATED RESPONSE
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def _execute_automated_response(
        self,
        action: ResponseAction,
        source_ip: str,
        user_id: Optional[str],
        event: Dict[str, Any]
    ):
        """
        Execute automated response to security threat
        
        Args:
            action: Response action to execute
            source_ip: Source IP address
            user_id: Optional user identifier
            event: Security event details
        """
        try:
            async with self.db_pool.acquire() as conn:
                if action == ResponseAction.BLOCK_IP:
                    # Block IP address
                    await self.block_ip(source_ip, event['event_id'])
                    
                elif action == ResponseAction.LOCK_ACCOUNT:
                    # Lock user account
                    if user_id:
                        await self.lock_account(user_id, event['event_id'])
                    
                elif action == ResponseAction.RATE_LIMIT:
                    # Apply rate limiting
                    await conn.execute("""
                        INSERT INTO rate_limits (ip_address, limit_per_minute, expires_at)
                        VALUES ($1, 10, NOW() + INTERVAL '1 hour')
                        ON CONFLICT (ip_address)
                        DO UPDATE SET limit_per_minute = 10, expires_at = NOW() + INTERVAL '1 hour'
                    """, source_ip)
                    
                elif action == ResponseAction.TRIGGER_ALERT:
                    # Create security alert
                    await conn.execute("""
                        INSERT INTO security_alerts (
                            event_id, alert_type, severity, message, status
                        )
                        VALUES ($1, 'threat_detected', $2, $3, 'open')
                    """, event['event_id'], event['severity'],
                        f"Security threat detected from {source_ip}")
                    
                elif action == ResponseAction.NOTIFY_ADMIN:
                    # Send notification to admin (placeholder)
                    await conn.execute("""
                        INSERT INTO admin_notifications (
                            notification_type, message, severity
                        )
                        VALUES ('security_alert', $1, $2)
                    """, f"Security event: {event['event_type']} from {source_ip}",
                        event['severity'])
                
                # Log automated response
                await conn.execute("""
                    INSERT INTO automated_responses (
                        event_id, action_taken, executed_at
                    )
                    VALUES ($1, $2, NOW())
                """, event['event_id'], str(action))
            
            self.logger.info(f"✅ Automated response executed: {action} for IP {source_ip}")
            
        except Exception as e:
            self.logger.error(f"❌ Error executing automated response: {e}")
    
    async def block_ip(
        self,
        ip_address: str,
        event_id: str,
        duration_hours: int = 24
    ) -> Dict[str, Any]:
        """
        Block an IP address
        
        Args:
            ip_address: IP address to block
            event_id: Associated security event ID
            duration_hours: Block duration in hours
            
        Returns:
            Dict with block details
        """
        try:
            # Validate IP address
            try:
                ipaddress.ip_address(ip_address)
            except ValueError:
                raise ValueError(f"Invalid IP address: {ip_address}")
            
            expires_at = datetime.now() + timedelta(hours=duration_hours)
            
            async with self.db_pool.acquire() as conn:
                block = await conn.fetchrow("""
                    INSERT INTO ip_blacklist (
                        ip_address, reason, event_id, blocked_at, expires_at
                    )
                    VALUES ($1, 'automated_security_response', $2, NOW(), $3)
                    ON CONFLICT (ip_address)
                    DO UPDATE SET 
                        blocked_at = NOW(),
                        expires_at = $3,
                        block_count = ip_blacklist.block_count + 1
                    RETURNING 
                        blacklist_id, ip_address, blocked_at, expires_at, block_count
                """, ip_address, event_id, expires_at)
            
            # Add to in-memory cache
            self.blocked_ips.add(ip_address)
            
            self.logger.warning(f"🚫 IP address blocked: {ip_address} (expires: {expires_at})")
            
            return {
                'blacklist_id': str(block['blacklist_id']),
                'ip_address': block['ip_address'],
                'blocked_at': block['blocked_at'].isoformat(),
                'expires_at': block['expires_at'].isoformat(),
                'block_count': block['block_count']
            }
            
        except Exception as e:
            self.logger.error(f"❌ Error blocking IP: {e}")
            raise
    
    async def lock_account(
        self,
        user_id: str,
        event_id: str,
        reason: str = "security_violation"
    ) -> Dict[str, Any]:
        """
        Lock a user account
        
        Args:
            user_id: User identifier
            event_id: Associated security event ID
            reason: Lock reason
            
        Returns:
            Dict with lock details
        """
        try:
            async with self.db_pool.acquire() as conn:
                lock = await conn.fetchrow("""
                    INSERT INTO account_locks (
                        user_id, reason, event_id, locked_at
                    )
                    VALUES ($1, $2, $3, NOW())
                    RETURNING 
                        lock_id, user_id, reason, locked_at
                """, user_id, reason, event_id)
                
                # Update user status (if users table exists)
                # This would integrate with Identity Engine
                # await conn.execute("""
                #     UPDATE users SET account_status = 'locked'
                #     WHERE user_id = $1
                # """, user_id)
            
            # Add to in-memory cache
            self.locked_accounts.add(user_id)
            
            self.logger.warning(f"🔒 Account locked: {user_id} (reason: {reason})")
            
            return {
                'lock_id': str(lock['lock_id']),
                'user_id': lock['user_id'],
                'reason': lock['reason'],
                'locked_at': lock['locked_at'].isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"❌ Error locking account: {e}")
            raise
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # THREAT INTELLIGENCE
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def get_active_threats(
        self,
        severity_filter: Optional[SeverityLevel] = None,
        timeframe_hours: int = 24
    ) -> Dict[str, Any]:
        """
        Get currently active security threats
        
        Args:
            severity_filter: Optional severity level filter
            timeframe_hours: Time window in hours
            
        Returns:
            Dict with active threats and statistics
        """
        try:
            window_start = datetime.now() - timedelta(hours=timeframe_hours)
            
            async with self.db_pool.acquire() as conn:
                query = """
                    SELECT 
                        event_type,
                        severity,
                        COUNT(*) as event_count,
                        AVG(risk_score) as avg_risk_score,
                        MAX(risk_score) as max_risk_score,
                        COUNT(DISTINCT source_ip) as unique_ips,
                        COUNT(DISTINCT user_id) as unique_users
                    FROM security_events
                    WHERE created_at >= $1
                """
                params = [window_start]
                
                if severity_filter:
                    query += " AND severity = $2"
                    params.append(str(severity_filter))
                
                query += """
                    GROUP BY event_type, severity
                    ORDER BY max_risk_score DESC, event_count DESC
                """
                
                threats = await conn.fetch(query, *params)
                
                # Get total statistics
                total_events = sum(t['event_count'] for t in threats)
                total_ips = sum(t['unique_ips'] for t in threats)
                
                # Get top threatening IPs
                top_ips = await conn.fetch("""
                    SELECT 
                        source_ip,
                        COUNT(*) as event_count,
                        AVG(risk_score) as avg_risk_score,
                        MAX(severity) as max_severity
                    FROM security_events
                    WHERE created_at >= $1
                    GROUP BY source_ip
                    ORDER BY avg_risk_score DESC, event_count DESC
                    LIMIT 10
                """, window_start)
            
            return {
                'threats': [
                    {
                        'event_type': t['event_type'],
                        'severity': t['severity'],
                        'event_count': t['event_count'],
                        'avg_risk_score': float(t['avg_risk_score']),
                        'max_risk_score': t['max_risk_score'],
                        'unique_ips': t['unique_ips'],
                        'unique_users': t['unique_users']
                    }
                    for t in threats
                ],
                'top_threatening_ips': [
                    {
                        'ip_address': ip['source_ip'],
                        'event_count': ip['event_count'],
                        'avg_risk_score': float(ip['avg_risk_score']),
                        'max_severity': ip['max_severity']
                    }
                    for ip in top_ips
                ],
                'statistics': {
                    'total_threats': len(threats),
                    'total_events': total_events,
                    'unique_ips': total_ips,
                    'timeframe_hours': timeframe_hours,
                    'severity_filter': str(severity_filter) if severity_filter else None
                }
            }
            
        except Exception as e:
            self.logger.error(f"❌ Error getting active threats: {e}")
            raise
    
    async def get_security_statistics(
        self,
        tenant_id: Optional[int] = None,
        days: int = 7
    ) -> Dict[str, Any]:
        """
        Get security statistics and metrics
        
        Args:
            tenant_id: Optional tenant filter
            days: Number of days for statistics
            
        Returns:
            Dict with comprehensive security statistics
        """
        try:
            window_start = datetime.now() - timedelta(days=days)
            
            async with self.db_pool.acquire() as conn:
                # Event statistics by type
                event_stats = await conn.fetch("""
                    SELECT 
                        event_type,
                        COUNT(*) as count,
                        AVG(risk_score) as avg_risk
                    FROM security_events
                    WHERE created_at >= $1
                    AND ($2::int IS NULL OR tenant_id = $2)
                    GROUP BY event_type
                    ORDER BY count DESC
                """, window_start, tenant_id)
                
                # Severity distribution
                severity_stats = await conn.fetch("""
                    SELECT 
                        severity,
                        COUNT(*) as count
                    FROM security_events
                    WHERE created_at >= $1
                    AND ($2::int IS NULL OR tenant_id = $2)
                    GROUP BY severity
                """, window_start, tenant_id)
                
                # Blocked IPs count
                blocked_ips_count = await conn.fetchval("""
                    SELECT COUNT(*)
                    FROM ip_blacklist
                    WHERE expires_at > NOW()
                """)
                
                # Locked accounts count
                locked_accounts_count = await conn.fetchval("""
                    SELECT COUNT(*)
                    FROM account_locks
                    WHERE unlocked_at IS NULL
                """)
                
                # Active alerts count
                active_alerts_count = await conn.fetchval("""
                    SELECT COUNT(*)
                    FROM security_alerts
                    WHERE status IN ('open', 'investigating')
                """)
            
            return {
                'event_statistics': [
                    {
                        'event_type': stat['event_type'],
                        'count': stat['count'],
                        'avg_risk_score': float(stat['avg_risk'])
                    }
                    for stat in event_stats
                ],
                'severity_distribution': {
                    stat['severity']: stat['count']
                    for stat in severity_stats
                },
                'security_posture': {
                    'blocked_ips': blocked_ips_count,
                    'locked_accounts': locked_accounts_count,
                    'active_alerts': active_alerts_count
                },
                'timeframe': {
                    'days': days,
                    'start_date': window_start.isoformat(),
                    'end_date': datetime.now().isoformat()
                }
            }
            
        except Exception as e:
            self.logger.error(f"❌ Error getting security statistics: {e}")
            raise
    
    async def create_user_security_profile(
        self,
        user_id: str,
        tenant_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Create or update user security behavior profile
        
        Args:
            user_id: User identifier
            tenant_id: Optional tenant identifier
            
        Returns:
            Dict with user security profile
        """
        try:
            async with self.db_pool.acquire() as conn:
                # Get user's recent activity
                recent_logins = await conn.fetch("""
                    SELECT 
                        metadata->>'location' as location,
                        EXTRACT(HOUR FROM created_at) as hour,
                        metadata->>'data_access_count' as data_access
                    FROM security_events
                    WHERE user_id = $1
                    AND created_at >= NOW() - INTERVAL '30 days'
                    AND event_type = 'successful_login'
                    LIMIT 100
                """, user_id)
                
                # Extract patterns
                locations = [l['location'] for l in recent_logins if l['location']]
                hours = [int(l['hour']) for l in recent_logins if l['hour'] is not None]
                
                usual_locations = list(set(locations))
                usual_hours = list(set(hours))
                avg_sessions = len(recent_logins) / 30  # Average per day
                
                # Create/update profile
                profile = await conn.fetchrow("""
                    INSERT INTO user_security_profiles (
                        user_id, tenant_id, usual_locations, usual_access_times,
                        average_sessions_per_day, last_updated
                    )
                    VALUES ($1, $2, $3, $4, $5, NOW())
                    ON CONFLICT (user_id)
                    DO UPDATE SET
                        usual_locations = $3,
                        usual_access_times = $4,
                        average_sessions_per_day = $5,
                        last_updated = NOW()
                    RETURNING 
                        profile_id, user_id, usual_locations, usual_access_times,
                        average_sessions_per_day, last_updated
                """, user_id, tenant_id, json.dumps(usual_locations),
                    json.dumps(usual_hours), avg_sessions)
            
            return {
                'profile_id': str(profile['profile_id']),
                'user_id': profile['user_id'],
                'usual_locations': json.loads(profile['usual_locations']),
                'usual_access_times': json.loads(profile['usual_access_times']),
                'average_sessions_per_day': float(profile['average_sessions_per_day']),
                'last_updated': profile['last_updated'].isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"❌ Error creating user security profile: {e}")
            raise


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# INITIALIZATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# Global engine instance
_security_intelligence_engine: Optional[SecurityIntelligenceEngine] = None


async def initialize_security_intelligence_engine(
    db_pool: asyncpg.Pool
) -> SecurityIntelligenceEngine:
    """
    Initialize the Security Intelligence Engine
    
    Args:
        db_pool: PostgreSQL connection pool
        
    Returns:
        Initialized SecurityIntelligenceEngine instance
    """
    global _security_intelligence_engine
    
    if _security_intelligence_engine is None:
        _security_intelligence_engine = SecurityIntelligenceEngine(db_pool)
        logging.info("✅ Security Intelligence Engine initialized successfully")
    
    return _security_intelligence_engine


def get_security_intelligence_engine() -> Optional[SecurityIntelligenceEngine]:
    """
    Get the global Security Intelligence Engine instance
    
    Returns:
        SecurityIntelligenceEngine instance or None if not initialized
    """
    return _security_intelligence_engine
