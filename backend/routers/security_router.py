"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECURITY INTELLIGENCE ROUTER (PHASE 23)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose:
    REST API endpoints for security intelligence and threat management

Endpoints:
    GET    /api/v1/security/events - List security events
    POST   /api/v1/security/event - Report security event
    GET    /api/v1/security/threats - Get active threats
    GET    /api/v1/security/statistics - Security statistics
    GET    /api/v1/security/alerts - Get security alerts
    POST   /api/v1/security/block-ip - Block IP address
    POST   /api/v1/security/lock-account - Lock user account
    POST   /api/v1/security/check-failed-logins - Check failed login patterns
    POST   /api/v1/security/check-api-abuse - Check API abuse
    POST   /api/v1/security/check-user-behavior - Check unusual behavior
    POST   /api/v1/security/check-data-access - Check suspicious data access
    GET    /api/v1/security/risk-score/{user_id} - Get user risk score
    GET    /api/v1/security/ip-status/{ip} - Get IP status
    POST   /api/v1/security/unblock-ip/{ip} - Unblock IP address
    POST   /api/v1/security/unlock-account/{user_id} - Unlock account

Created: March 7, 2026
Version: 1.0.0
Status: Production Ready
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
import logging

from security_intelligence_engine import (
    get_security_intelligence_engine,
    EventType,
    SeverityLevel,
    ThreatType,
    ResponseAction,
    AlertStatus
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ROUTER SETUP
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

router = APIRouter(
    prefix="/api/v1/security",
    tags=["Security Intelligence"],
    responses={
        404: {"description": "Not found"},
        500: {"description": "Internal server error"}
    }
)

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PYDANTIC MODELS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class ReportSecurityEventRequest(BaseModel):
    """Request model for reporting security event"""
    event_type: EventType
    severity: SeverityLevel
    source_ip: str
    user_id: Optional[str] = None
    tenant_id: Optional[int] = None
    description: str = ""
    metadata: Optional[Dict[str, Any]] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "event_type": "failed_login",
                "severity": "medium",
                "source_ip": "192.168.1.100",
                "user_id": "user@example.com",
                "tenant_id": 1,
                "description": "Failed login attempt detected",
                "metadata": {
                    "attempt_count": 3,
                    "location": "Riyadh"
                }
            }
        }


class CheckFailedLoginsRequest(BaseModel):
    """Request model for checking failed login patterns"""
    user_id: str
    source_ip: str
    tenant_id: Optional[int] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "user@example.com",
                "source_ip": "192.168.1.100",
                "tenant_id": 1
            }
        }


class CheckAPIAbuseRequest(BaseModel):
    """Request model for checking API abuse"""
    source_ip: str
    user_id: Optional[str] = None
    endpoint: str = ""
    tenant_id: Optional[int] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "source_ip": "192.168.1.100",
                "user_id": "user@example.com",
                "endpoint": "/api/v1/data/employees",
                "tenant_id": 1
            }
        }


class CheckUserBehaviorRequest(BaseModel):
    """Request model for checking unusual user behavior"""
    user_id: str
    current_activity: Dict[str, Any]
    tenant_id: Optional[int] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "user@example.com",
                "current_activity": {
                    "source_ip": "192.168.1.100",
                    "location": "Jeddah",
                    "action": "access_admin",
                    "data_access_count": 500
                },
                "tenant_id": 1
            }
        }


class CheckDataAccessRequest(BaseModel):
    """Request model for checking suspicious data access"""
    user_id: str
    source_ip: str
    accessed_records: int
    data_type: str
    tenant_id: Optional[int] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "user@example.com",
                "source_ip": "192.168.1.100",
                "accessed_records": 250,
                "data_type": "financial",
                "tenant_id": 1
            }
        }


class BlockIPRequest(BaseModel):
    """Request model for blocking IP"""
    ip_address: str
    event_id: str
    duration_hours: int = Field(24, ge=1, le=720)
    
    class Config:
        json_schema_extra = {
            "example": {
                "ip_address": "192.168.1.100",
                "event_id": "uuid-event-123",
                "duration_hours": 24
            }
        }


class LockAccountRequest(BaseModel):
    """Request model for locking account"""
    user_id: str
    event_id: str
    reason: str = "security_violation"
    
    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "user@example.com",
                "event_id": "uuid-event-123",
                "reason": "multiple_failed_logins"
            }
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: GET SECURITY EVENTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/events",
    summary="Get Security Events (الحصول على أحداث الأمان)",
    description="""
    Retrieve security events with filtering options.
    
    **Filters:**
    - Event type (failed_login, api_abuse, etc.)
    - Severity level (info, low, medium, high, critical)
    - Source IP
    - User ID
    - Tenant ID
    - Date range
    
    **Use Cases:**
    - Security monitoring
    - Incident investigation
    - Audit reporting
    - Threat analysis
    """
)
async def get_security_events(
    event_type: Optional[EventType] = Query(None, description="Filter by event type"),
    severity: Optional[SeverityLevel] = Query(None, description="Filter by severity"),
    source_ip: Optional[str] = Query(None, description="Filter by source IP"),
    user_id: Optional[str] = Query(None, description="Filter by user ID"),
    tenant_id: Optional[int] = Query(None, description="Filter by tenant"),
    hours: int = Query(24, ge=1, le=720, description="Time window in hours"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum results")
):
    """Get security events with filters"""
    try:
        engine = get_security_intelligence_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Security Intelligence Engine not available"
            )
        
        if not engine.db_pool:
            return {"events": [], "total": 0}
        
        # Build query
        query = """
            SELECT 
                event_id, tenant_id, event_type, severity,
                source_ip, user_id, description, risk_score,
                recommended_action, created_at
            FROM security_events
            WHERE created_at >= NOW() - INTERVAL '%s hours'
        """ % hours
        
        params = []
        param_count = 0
        
        if event_type:
            param_count += 1
            query += f" AND event_type = ${param_count}"
            params.append(str(event_type))
        
        if severity:
            param_count += 1
            query += f" AND severity = ${param_count}"
            params.append(str(severity))
        
        if source_ip:
            param_count += 1
            query += f" AND source_ip = ${param_count}"
            params.append(source_ip)
        
        if user_id:
            param_count += 1
            query += f" AND user_id = ${param_count}"
            params.append(user_id)
        
        if tenant_id is not None:
            param_count += 1
            query += f" AND tenant_id = ${param_count}"
            params.append(tenant_id)
        
        param_count += 1
        query += f" ORDER BY created_at DESC LIMIT ${param_count}"
        params.append(limit)
        
        # Execute query
        async with engine.db_pool.acquire() as conn:
            rows = await conn.fetch(query, *params)
        
        events = [
            {
                'event_id': str(row['event_id']),
                'tenant_id': row['tenant_id'],
                'event_type': row['event_type'],
                'severity': row['severity'],
                'source_ip': row['source_ip'],
                'user_id': row['user_id'],
                'description': row['description'],
                'risk_score': row['risk_score'],
                'recommended_action': row['recommended_action'],
                'created_at': row['created_at'].isoformat()
            }
            for row in rows
        ]
        
        return {
            "events": events,
            "total": len(events),
            "filters": {
                "event_type": str(event_type) if event_type else None,
                "severity": str(severity) if severity else None,
                "source_ip": source_ip,
                "user_id": user_id,
                "tenant_id": tenant_id,
                "hours": hours
            }
        }
        
    except Exception as e:
        logger.error(f"❌ Get security events error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: REPORT SECURITY EVENT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post(
    "/event",
    summary="Report Security Event (الإبلاغ عن حدث أمان)",
    description="""
    Report a security event for monitoring and analysis.
    
    **Event Types:**
    - failed_login, successful_login
    - api_abuse, suspicious_data_access
    - unusual_location, unusual_time
    - privilege_escalation, data_exfiltration
    - brute_force, sql_injection, xss_attempt
    - ddos_attempt, unauthorized_access, policy_violation
    
    **Automated Actions:**
    - Risk score calculation
    - Threat pattern detection
    - Automated response (block IP, lock account)
    - Alert generation
    """
)
async def report_security_event(request: ReportSecurityEventRequest):
    """Report a security event"""
    try:
        engine = get_security_intelligence_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Security Intelligence Engine not available"
            )
        
        logger.info(f"🔒 Reporting security event: {request.event_type} from {request.source_ip}")
        
        # Log event
        result = await engine.log_security_event(
            event_type=request.event_type,
            severity=request.severity,
            source_ip=request.source_ip,
            user_id=request.user_id,
            tenant_id=request.tenant_id,
            description=request.description,
            metadata=request.metadata
        )
        
        return {
            "message": "Security event reported successfully",
            **result
        }
        
    except Exception as e:
        logger.error(f"❌ Report security event error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: GET ACTIVE THREATS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/threats",
    summary="Get Active Threats (الحصول على التهديدات النشطة)",
    description="""
    Get currently active security threats and attack patterns.
    
    **Threat Information:**
    - Event types and frequencies
    - Risk scores and severity levels
    - Unique IPs and users involved
    - Top threatening sources
    
    **Use Cases:**
    - Real-time threat monitoring
    - Security dashboard
    - Incident response
    - Threat intelligence
    """
)
async def get_active_threats(
    severity_filter: Optional[SeverityLevel] = Query(None, description="Filter by severity"),
    timeframe_hours: int = Query(24, ge=1, le=168, description="Time window in hours")
):
    """Get active security threats"""
    try:
        engine = get_security_intelligence_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Security Intelligence Engine not available"
            )
        
        logger.info(f"📊 Getting active threats (timeframe: {timeframe_hours}h)")
        
        # Get threats
        threats = await engine.get_active_threats(
            severity_filter=severity_filter,
            timeframe_hours=timeframe_hours
        )
        
        return threats
        
    except Exception as e:
        logger.error(f"❌ Get active threats error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: GET SECURITY STATISTICS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/statistics",
    summary="Get Security Statistics (إحصائيات الأمان)",
    description="""
    Get comprehensive security statistics and metrics.
    
    **Statistics Include:**
    - Event distribution by type
    - Severity distribution
    - Blocked IPs count
    - Locked accounts count
    - Active alerts count
    
    **Use Cases:**
    - Security reporting
    - Compliance audits
    - Trend analysis
    - Executive dashboards
    """
)
async def get_security_statistics(
    tenant_id: Optional[int] = Query(None, description="Filter by tenant"),
    days: int = Query(7, ge=1, le=90, description="Number of days for statistics")
):
    """Get security statistics"""
    try:
        engine = get_security_intelligence_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Security Intelligence Engine not available"
            )
        
        logger.info(f"📈 Getting security statistics (days: {days})")
        
        # Get statistics
        stats = await engine.get_security_statistics(
            tenant_id=tenant_id,
            days=days
        )
        
        return stats
        
    except Exception as e:
        logger.error(f"❌ Get security statistics error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: GET SECURITY ALERTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/alerts",
    summary="Get Security Alerts (تنبيهات الأمان)",
    description="Get security alerts with filtering options"
)
async def get_security_alerts(
    status: Optional[AlertStatus] = Query(None, description="Filter by status"),
    severity: Optional[SeverityLevel] = Query(None, description="Filter by severity"),
    limit: int = Query(100, ge=1, le=500, description="Maximum results")
):
    """Get security alerts"""
    try:
        engine = get_security_intelligence_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Security Intelligence Engine not available"
            )
        
        if not engine.db_pool:
            return {"alerts": [], "total": 0}
        
        # Build query
        query = "SELECT * FROM security_alerts WHERE 1=1"
        params = []
        param_count = 0
        
        if status:
            param_count += 1
            query += f" AND status = ${param_count}"
            params.append(str(status))
        
        if severity:
            param_count += 1
            query += f" AND severity = ${param_count}"
            params.append(str(severity))
        
        param_count += 1
        query += f" ORDER BY created_at DESC LIMIT ${param_count}"
        params.append(limit)
        
        # Execute query
        async with engine.db_pool.acquire() as conn:
            rows = await conn.fetch(query, *params)
        
        alerts = [
            {
                'alert_id': str(row['alert_id']),
                'event_id': str(row['event_id']),
                'alert_type': row['alert_type'],
                'severity': row['severity'],
                'message': row['message'],
                'status': row['status'],
                'created_at': row['created_at'].isoformat(),
                'updated_at': row['updated_at'].isoformat()
            }
            for row in rows
        ]
        
        return {
            "alerts": alerts,
            "total": len(alerts)
        }
        
    except Exception as e:
        logger.error(f"❌ Get security alerts error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: CHECK FAILED LOGIN PATTERNS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post(
    "/check-failed-logins",
    summary="Check Failed Login Patterns (فحص محاولات تسجيل الدخول الفاشلة)",
    description="""
    Detect suspicious failed login patterns.
    
    **Detects:**
    - Multiple failed logins from same IP
    - Brute force attempts
    - Credential stuffing
    - Distributed attacks
    """
)
async def check_failed_login_patterns(request: CheckFailedLoginsRequest):
    """Check for failed login patterns"""
    try:
        engine = get_security_intelligence_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Security Intelligence Engine not available"
            )
        
        result = await engine.detect_failed_login_patterns(
            user_id=request.user_id,
            source_ip=request.source_ip,
            tenant_id=request.tenant_id
        )
        
        return result
        
    except Exception as e:
        logger.error(f"❌ Check failed logins error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: CHECK API ABUSE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post(
    "/check-api-abuse",
    summary="Check API Abuse (فحص إساءة استخدام واجهة برمجة التطبيقات)",
    description="""
    Detect API abuse and rate limit violations.
    
    **Detects:**
    - Excessive API calls
    - Rapid-fire requests
    - Endpoint scanning
    - DoS attempts
    """
)
async def check_api_abuse(request: CheckAPIAbuseRequest):
    """Check for API abuse"""
    try:
        engine = get_security_intelligence_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Security Intelligence Engine not available"
            )
        
        result = await engine.detect_api_abuse(
            source_ip=request.source_ip,
            user_id=request.user_id,
            endpoint=request.endpoint,
            tenant_id=request.tenant_id
        )
        
        return result
        
    except Exception as e:
        logger.error(f"❌ Check API abuse error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: CHECK USER BEHAVIOR
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post(
    "/check-user-behavior",
    summary="Check Unusual User Behavior (فحص سلوك المستخدم غير المعتاد)",
    description="""
    Detect unusual user behavior based on historical patterns.
    
    **Detects:**
    - Unusual access times
    - Unusual geographic locations
    - Unusual data access patterns
    - Privilege escalation attempts
    """
)
async def check_user_behavior(request: CheckUserBehaviorRequest):
    """Check for unusual user behavior"""
    try:
        engine = get_security_intelligence_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Security Intelligence Engine not available"
            )
        
        result = await engine.detect_unusual_user_behavior(
            user_id=request.user_id,
            current_activity=request.current_activity,
            tenant_id=request.tenant_id
        )
        
        return result
        
    except Exception as e:
        logger.error(f"❌ Check user behavior error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: CHECK DATA ACCESS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post(
    "/check-data-access",
    summary="Check Suspicious Data Access (فحص الوصول المشبوه للبيانات)",
    description="""
    Detect suspicious data access patterns.
    
    **Detects:**
    - Bulk data downloads
    - Access to sensitive data
    - Data exfiltration attempts
    - Unauthorized data access
    """
)
async def check_data_access(request: CheckDataAccessRequest):
    """Check for suspicious data access"""
    try:
        engine = get_security_intelligence_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Security Intelligence Engine not available"
            )
        
        result = await engine.detect_suspicious_data_access(
            user_id=request.user_id,
            source_ip=request.source_ip,
            accessed_records=request.accessed_records,
            data_type=request.data_type,
            tenant_id=request.tenant_id
        )
        
        return result
        
    except Exception as e:
        logger.error(f"❌ Check data access error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: BLOCK IP ADDRESS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post(
    "/block-ip",
    summary="Block IP Address (حظر عنوان IP)",
    description="Block an IP address due to security threat"
)
async def block_ip_address(request: BlockIPRequest):
    """Block an IP address"""
    try:
        engine = get_security_intelligence_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Security Intelligence Engine not available"
            )
        
        logger.warning(f"🚫 Blocking IP: {request.ip_address}")
        
        result = await engine.block_ip(
            ip_address=request.ip_address,
            event_id=request.event_id,
            duration_hours=request.duration_hours
        )
        
        return {
            "message": "IP address blocked successfully",
            **result
        }
        
    except Exception as e:
        logger.error(f"❌ Block IP error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: LOCK ACCOUNT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post(
    "/lock-account",
    summary="Lock User Account (قفل حساب المستخدم)",
    description="Lock a user account due to security violation"
)
async def lock_user_account(request: LockAccountRequest):
    """Lock a user account"""
    try:
        engine = get_security_intelligence_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Security Intelligence Engine not available"
            )
        
        logger.warning(f"🔒 Locking account: {request.user_id}")
        
        result = await engine.lock_account(
            user_id=request.user_id,
            event_id=request.event_id,
            reason=request.reason
        )
        
        return {
            "message": "Account locked successfully",
            **result
        }
        
    except Exception as e:
        logger.error(f"❌ Lock account error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: GET USER RISK SCORE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/risk-score/{user_id}",
    summary="Get User Risk Score (الحصول على درجة مخاطر المستخدم)",
    description="Get current risk score for a user"
)
async def get_user_risk_score(user_id: str):
    """Get user risk score"""
    try:
        engine = get_security_intelligence_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Security Intelligence Engine not available"
            )
        
        if not engine.db_pool:
            return {"user_id": user_id, "risk_score": 0, "risk_level": "unknown"}
        
        async with engine.db_pool.acquire() as conn:
            # Call stored function
            risk_score = await conn.fetchval(
                "SELECT calculate_user_risk_score($1)",
                user_id
            )
            
            # Get user profile
            profile = await conn.fetchrow("""
                SELECT risk_level, total_violations, last_violation_date
                FROM user_security_profiles
                WHERE user_id = $1
            """, user_id)
        
        risk_level = "unknown"
        if risk_score >= 86:
            risk_level = "critical"
        elif risk_score >= 61:
            risk_level = "high"
        elif risk_score >= 31:
            risk_level = "medium"
        else:
            risk_level = "low"
        
        return {
            "user_id": user_id,
            "risk_score": risk_score,
            "risk_level": risk_level,
            "has_profile": profile is not None,
            "total_violations": profile['total_violations'] if profile else 0,
            "last_violation_date": profile['last_violation_date'].isoformat() if profile and profile['last_violation_date'] else None
        }
        
    except Exception as e:
        logger.error(f"❌ Get user risk score error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: GET IP STATUS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/ip-status/{ip}",
    summary="Get IP Status (حالة عنوان IP)",
    description="Get status of an IP address (blocked, threat level, etc.)"
)
async def get_ip_status(ip: str):
    """Get IP address status"""
    try:
        engine = get_security_intelligence_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Security Intelligence Engine not available"
            )
        
        if not engine.db_pool:
            return {"ip_address": ip, "is_blocked": False}
        
        async with engine.db_pool.acquire() as conn:
            # Check if blocked
            block_info = await conn.fetchrow("""
                SELECT blacklist_id, reason, blocked_at, expires_at, block_count
                FROM ip_blacklist
                WHERE ip_address = $1
                AND (expires_at IS NULL OR expires_at > NOW())
                AND unblocked_at IS NULL
            """, ip)
            
            # Get threat intelligence
            threats = await conn.fetch(
                "SELECT * FROM get_threat_intel_for_ip($1)",
                ip
            )
            
            # Get recent events
            recent_events = await conn.fetchval("""
                SELECT COUNT(*)
                FROM security_events
                WHERE source_ip = $1
                AND created_at >= NOW() - INTERVAL '24 hours'
            """, ip)
            
            # Get avg risk score
            avg_risk = await conn.fetchval("""
                SELECT AVG(risk_score)
                FROM security_events
                WHERE source_ip = $1
                AND created_at >= NOW() - INTERVAL '7 days'
            """, ip)
        
        return {
            "ip_address": ip,
            "is_blocked": block_info is not None,
            "block_info": {
                "blacklist_id": str(block_info['blacklist_id']),
                "reason": block_info['reason'],
                "blocked_at": block_info['blocked_at'].isoformat(),
                "expires_at": block_info['expires_at'].isoformat() if block_info['expires_at'] else None,
                "block_count": block_info['block_count']
            } if block_info else None,
            "threat_intelligence": [
                {
                    "threat_id": str(t['threat_id']),
                    "threat_type": t['threat_type'],
                    "threat_name": t['threat_name'],
                    "severity": t['severity'],
                    "confidence_level": t['confidence_level']
                }
                for t in threats
            ],
            "recent_activity": {
                "events_24h": recent_events,
                "avg_risk_score_7d": float(avg_risk) if avg_risk else 0
            }
        }
        
    except Exception as e:
        logger.error(f"❌ Get IP status error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: UNBLOCK IP
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post(
    "/unblock-ip/{ip}",
    summary="Unblock IP Address (إلغاء حظر عنوان IP)",
    description="Unblock a previously blocked IP address"
)
async def unblock_ip_address(ip: str):
    """Unblock an IP address"""
    try:
        engine = get_security_intelligence_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Security Intelligence Engine not available"
            )
        
        if not engine.db_pool:
            raise HTTPException(status_code=503, detail="Database not available")
        
        async with engine.db_pool.acquire() as conn:
            result = await conn.execute("""
                UPDATE ip_blacklist
                SET unblocked_at = NOW()
                WHERE ip_address = $1
                AND unblocked_at IS NULL
            """, ip)
        
        # Remove from in-memory cache
        if ip in engine.blocked_ips:
            engine.blocked_ips.remove(ip)
        
        logger.info(f"✅ IP unblocked: {ip}")
        
        return {
            "message": "IP address unblocked successfully",
            "ip_address": ip,
            "unblocked_at": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"❌ Unblock IP error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: UNLOCK ACCOUNT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post(
    "/unlock-account/{user_id}",
    summary="Unlock User Account (إلغاء قفل حساب المستخدم)",
    description="Unlock a previously locked user account"
)
async def unlock_user_account(
    user_id: str,
    unlocked_by: str = Query(..., description="User who is unlocking the account"),
    unlock_reason: str = Query("manual_unlock", description="Reason for unlocking")
):
    """Unlock a user account"""
    try:
        engine = get_security_intelligence_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Security Intelligence Engine not available"
            )
        
        if not engine.db_pool:
            raise HTTPException(status_code=503, detail="Database not available")
        
        async with engine.db_pool.acquire() as conn:
            result = await conn.execute("""
                UPDATE account_locks
                SET unlocked_at = NOW(),
                    unlocked_by = $2,
                    unlock_reason = $3
                WHERE user_id = $1
                AND unlocked_at IS NULL
            """, user_id, unlocked_by, unlock_reason)
        
        # Remove from in-memory cache
        if user_id in engine.locked_accounts:
            engine.locked_accounts.remove(user_id)
        
        logger.info(f"✅ Account unlocked: {user_id} by {unlocked_by}")
        
        return {
            "message": "Account unlocked successfully",
            "user_id": user_id,
            "unlocked_by": unlocked_by,
            "unlocked_at": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"❌ Unlock account error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
