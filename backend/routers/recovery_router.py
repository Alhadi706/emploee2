"""
Disaster Recovery Router - Phase 24
====================================
موجه التعافي من الكوارث - المرحلة 24

Purpose / الهدف:
--------------
REST API endpoints for disaster recovery operations, health monitoring, and failover management
نقاط نهاية API REST لعمليات التعافي من الكوارث ومراقبة الصحة وإدارة التبديل

Endpoints / نقاط النهاية:
------------------------
✓ GET  /status              - Get current recovery status / الحصول على حالة التعافي الحالية  
✓ POST /trigger             - Manually trigger recovery / تشغيل التعافي يدوياً
✓ GET  /history             - Get recovery event history / الحصول على سجل أحداث التعافي
✓ GET  /health              - Perform health check / إجراء فحص الصحة
✓ POST /failover            - Manual failover to backup / تبديل يدوي للنسخ الاحتياطي
✓ POST /rollback            - Rollback to primary server / التراجع للخادم الأساسي  
✓ GET  /strategies          - Get recovery strategies / الحصول على استراتيجيات التعافي
✓ GET  /statistics          - Get recovery statistics / الحصول على إحصائيات التعافي
✓ POST /read-only/enable    - Enable read-only mode / تفعيل وضع القراءة فقط
✓ POST /read-only/disable   - Disable read-only mode / تعطيل وضع القراءة فقط
✓ GET  /uptime              - Get system uptime / الحصول على وقت تشغيل النظام
✓ GET  /rto                 - Get RTO metrics / الحصول على مقاييس هدف وقت التعافي

Author: Digital Brain Team
Date: Phase 24 Implementation
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
import asyncpg

from disaster_recovery_engine import (
    get_disaster_recovery_engine,
    RecoveryEventType,
    RecoverySeverity,
    RecoveryStatus,
    RecoveryStrategy,
    HealthCheckType,
    SystemHealthStatus
)


# ============================================================================
# ROUTER CONFIGURATION / تكوين الموجه
# ============================================================================

router = APIRouter(
    prefix="/api/v1/recovery",
    tags=["Disaster Recovery"],
    responses={
        404: {"description": "Resource not found / المورد غير موجود"},
        500: {"description": "Internal server error / خطأ داخلي في الخادم"}
    }
)


# ============================================================================
# PYDANTIC MODELS / نماذج Pydantic
# ============================================================================

class TriggerRecoveryRequest(BaseModel):
    """طلب تشغيل التعافي / Trigger recovery request"""
    event_type: str = Field(..., description="Recovery event type / نوع حدث التعافي")
    affected_system: str = Field(..., description="Affected system component / مكون النظام المتأثر")
    description: str = Field(..., description="Event description / وصف الحدث")
    severity: Optional[str] = Field("high", description="Event severity / خطورة الحدث")
    recovery_strategy: Optional[str] = Field(None, description="Preferred recovery strategy / استراتيجية التعافي المفضلة")
    tenant_id: Optional[str] = Field(None, description="Tenant identifier / معرف المستأجر")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional metadata / بيانات إضافية")
    
    @validator('event_type')
    def validate_event_type(cls, v):
        valid_types = [e.value for e in RecoveryEventType]
        if v not in valid_types:
            raise ValueError(f"Invalid event_type. Must be one of: {', '.join(valid_types)}")
        return v
    
    @validator('severity')
    def validate_severity(cls, v):
        if v:
            valid_severities = [s.value for s in RecoverySeverity]
            if v not in valid_severities:
                raise ValueError(f"Invalid severity. Must be one of: {', '.join(valid_severities)}")
        return v
    
    @validator('recovery_strategy')
    def validate_strategy(cls, v):
        if v:
            valid_strategies = [s.value for s in RecoveryStrategy]
            if v not in valid_strategies:
                raise ValueError(f"Invalid recovery_strategy. Must be one of: {', '.join(valid_strategies)}")
        return v


class FailoverRequest(BaseModel):
    """طلب التبديل / Failover request"""
    reason: str = Field(..., description="Reason for failover / سبب التبديل")
    force: Optional[bool] = Field(False, description="Force failover even if backup unhealthy / فرض التبديل حتى لو كان الاحتياطي غير صحي")
    tenant_id: Optional[str] = Field(None, description="Tenant identifier / معرف المستأجر")


class RollbackRequest(BaseModel):
    """طلب التراجع / Rollback request"""
    reason: str = Field(..., description="Reason for rollback / سبب التراجع")
    verify_primary_health: Optional[bool] = Field(True, description="Verify primary server health before rollback / التحقق من صحة الخادم الأساسي قبل التراجع")


# ============================================================================
# ENDPOINTS / نقاط النهاية
# ============================================================================

@router.get(
    "/status",
    summary="Get Recovery Status | الحصول على حالة التعافي",
    description="""
    Get current disaster recovery status including system health, active recoveries, and failover state.
    الحصول على حالة التعافي من الكوارث الحالية بما في ذلك صحة النظام والتعافيات النشطة وحالة التبديل.
    
    Returns:
    - Current system status / حالة النظام الحالية
    - Active recovery events / أحداث التعافي النشطة
    - Failover status / حالة التبديل
    - Last health check / آخر فحص صحة
    """
)
async def get_recovery_status():
    """
    Get current recovery status / الحصول على حالة التعافي الحالية
    """
    try:
        engine = get_disaster_recovery_engine()
        
        # Get latest health check from cache
        health_status = engine.health_check_cache if engine.health_check_cache else None
        
        # Get active recovery events
        active_events = []
        for event_id, event_data in engine.active_recovery_events.items():
            active_events.append({
                'event_id': event_id,
                'event_type': event_data['event_type'].value,
                'severity': event_data['severity'].value,
                'affected_system': event_data['affected_system'],
                'created_at': event_data['created_at'].isoformat()
            })
        
        status = {
            'current_server': engine.current_server,
            'is_failover_active': engine.is_failover_active,
            'is_read_only_mode': engine.is_read_only_mode,
            'active_recovery_events': active_events,
            'active_recovery_count': len(active_events),
            'last_health_check': {
                'timestamp': engine.last_health_check.get('timestamp').isoformat() if engine.last_health_check.get('timestamp') else None,
                'status': engine.last_health_check.get('status')
            } if engine.last_health_check else None,
            'recent_health_status': health_status['overall_status'] if health_status else 'unknown',
            'configuration': {
                'primary_db_host': engine.primary_db_host,
                'backup_db_host': engine.backup_db_host,
                'health_check_interval_seconds': engine.health_check_interval,
                'failover_threshold': engine.failover_threshold
            }
        }
        
        return {
            'status': 'success',
            'data': status,
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get recovery status: {str(e)}")


@router.post(
    "/trigger",
    summary="Trigger Recovery | تشغيل التعافي",
    description="""
    Manually trigger a disaster recovery procedure.
    تشغيل إجراء التعافي من الكوارث يدوياً.
    
    Use cases:
    - Manual failover initiation / بدء التبديل اليدوي
    - Forced backup restore / استعادة النسخة الاحتياطية القسرية
    - Database state rebuild / إعادة بناء حالة قاعدة البيانات
    - Emergency mode activation / تفعيل الوضع الطارئ
    """
)
async def trigger_recovery(request: TriggerRecoveryRequest):
    """
    Trigger disaster recovery procedure / تشغيل إجراء التعافي من الكوارث
    """
    try:
        engine = get_disaster_recovery_engine()
        
        # Log recovery event
        event_id = await engine.log_recovery_event(
            RecoveryEventType(request.event_type),
            RecoverySeverity(request.severity),
            request.affected_system,
            request.description,
            request.metadata,
            request.tenant_id
        )
        
        # Execute recovery based on strategy
        recovery_result = None
        
        if request.recovery_strategy:
            strategy = RecoveryStrategy(request.recovery_strategy)
            
            if strategy == RecoveryStrategy.failover:
                recovery_result = await engine.failover_to_backup_server(event_id)
            elif strategy == RecoveryStrategy.restore_backup:
                recovery_result = await engine.restore_from_latest_backup(event_id)
            elif strategy == RecoveryStrategy.rebuild_state:
                recovery_result = await engine.rebuild_database_state(event_id)
            elif strategy == RecoveryStrategy.read_only_mode:
                recovery_result = await engine.switch_to_read_only_mode(event_id)
            else:
                recovery_result = {
                    'status': 'pending',
                    'message': f'Strategy {strategy.value} requires manual execution'
                }
        else:
            # Auto-select strategy based on event type
            if request.event_type in ['database_failure', 'server_unavailable']:
                recovery_result = await engine.failover_to_backup_server(event_id)
            elif request.event_type == 'data_corruption':
                recovery_result = await engine.rebuild_database_state(event_id)
            else:
                recovery_result = {
                    'status': 'logged',
                    'message': 'Event logged, awaiting automated recovery assessment'
                }
        
        return {
            'status': 'success',
            'event_id': event_id,
            'recovery_result': recovery_result,
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to trigger recovery: {str(e)}")


@router.get(
    "/history",
    summary="Get Recovery History | الحصول على سجل التعافي",
    description="""
    Get historical recovery events with filtering options.
    الحصول على أحداث التعافي التاريخية مع خيارات التصفية.
    
    Useful for:
    - Incident analysis / تحليل الحوادث
    - Recovery performance evaluation / تقييم أداء التعافي
    - Compliance reporting / تقارير الامتثال
    - Trend identification / تحديد الاتجاهات
    """
)
async def get_recovery_history(
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of events / الحد الأقصى للأحداث"),
    event_type: Optional[str] = Query(None, description="Filter by event type / تصفية حسب نوع الحدث"),
    severity: Optional[str] = Query(None, description="Filter by severity / تصفية حسب الخطورة")
):
    """
    Get recovery event history / الحصول على سجل أحداث التعافي
    """
    try:
        engine = get_disaster_recovery_engine()
        
        # Validate filters
        event_type_enum = RecoveryEventType(event_type) if event_type else None
        severity_enum = RecoverySeverity(severity) if severity else None
        
        # Get history
        events = await engine.get_recovery_history(
            limit=limit,
            event_type=event_type_enum,
            severity=severity_enum
        )
        
        return {
            'status': 'success',
            'data': {
                'events': events,
                'total_count': len(events),
                'filters': {
                    'limit': limit,
                    'event_type': event_type,
                    'severity': severity
                }
            },
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get recovery history: {str(e)}")


@router.get(
    "/health",
    summary="Perform Health Check | إجراء فحص الصحة",
    description="""
    Perform comprehensive system health check.
    إجراء فحص صحة شامل للنظام.
    
    Checks:
    - Database connectivity / اتصال قاعدة البيانات
    - Server availability / توفر الخادم
    - Data integrity / سلامة البيانات
    - Replication lag / تأخير النسخ المتماثل
    - Resource utilization / استخدام الموارد
    """
)
async def perform_health_check():
    """
    Perform comprehensive health check / إجراء فحص صحة شامل
    """
    try:
        engine = get_disaster_recovery_engine()
        
        # Perform health check
        health_report = await engine.perform_health_check()
        
        return {
            'status': 'success',
            'data': health_report,
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Health check failed: {str(e)}")


@router.post(
    "/failover",
    summary="Manual Failover | التبديل اليدوي",
    description="""
    Manually trigger failover to backup database server.
    تشغيل التبديل يدوياً إلى خادم قاعدة البيانات الاحتياطي.
    
    Use when:
    - Primary server requires maintenance / الخادم الأساسي يحتاج صيانة
    - Performance issues detected / اكتشاف مشاكل في الأداء
    - Proactive disaster prevention / الوقاية الاستباقية من الكوارث
    
    Warning: This will switch all database operations to the backup server.
    تحذير: سيتم تبديل جميع عمليات قاعدة البيانات إلى الخادم الاحتياطي.
    """
)
async def manual_failover(request: FailoverRequest):
    """
    Manually trigger failover / تشغيل التبديل يدوياً
    """
    try:
        engine = get_disaster_recovery_engine()
        
        # Check if already failed over
        if engine.is_failover_active:
            return {
                'status': 'warning',
                'message': 'System is already in failover mode',
                'current_server': engine.current_server,
                'timestamp': datetime.utcnow().isoformat()
            }
        
        # Check backup server health (unless force=true)
        if not request.force:
            backup_unavailable, backup_details = await engine.detect_server_unavailability(engine.backup_db_host)
            
            if backup_unavailable:
                raise HTTPException(
                    status_code=400,
                    detail={
                        'error': 'Backup server is unavailable',
                        'backup_status': backup_details,
                        'suggestion': 'Use force=true to override this check (not recommended)'
                    }
                )
        
        # Log manual failover event
        event_id = await engine.log_recovery_event(
            RecoveryEventType.failover_triggered,
            RecoverySeverity.high,
            "database_server",
            f"Manual failover: {request.reason}",
            metadata={'trigger': 'manual', 'force': request.force},
            tenant_id=request.tenant_id
        )
        
        # Execute failover
        failover_result = await engine.failover_to_backup_server(event_id)
        
        return {
            'status': 'success',
            'event_id': event_id,
            'failover_result': failover_result,
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failover failed: {str(e)}")


@router.post(
    "/rollback",
    summary="Rollback to Primary | التراجع للخادم الأساسي",
    description="""
    Rollback from backup server to primary server.
    التراجع من الخادم الاحتياطي إلى الخادم الأساسي.
    
    Use when:
    - Primary server is restored / تم استعادة الخادم الأساسي
    - Maintenance completed / اكتمال الصيانة
    - Primary performance is better / أداء الأساسي أفضل
    
    Note: Will verify primary server health before rollback.
    ملاحظة: سيتم التحقق من صحة الخادم الأساسي قبل التراجع.
    """
)
async def rollback_to_primary(request: RollbackRequest):
    """
    Rollback to primary server / التراجع إلى الخادم الأساسي
    """
    try:
        engine = get_disaster_recovery_engine()
        
        # Check if currently in failover mode
        if not engine.is_failover_active:
            return {
                'status': 'warning',
                'message': 'System is not in failover mode, already using primary server',
                'current_server': engine.current_server,
                'timestamp': datetime.utcnow().isoformat()
            }
        
        # Verify primary server health
        if request.verify_primary_health:
            primary_unavailable, primary_details = await engine.detect_server_unavailability(engine.primary_db_host)
            
            if primary_unavailable:
                raise HTTPException(
                    status_code=400,
                    detail={
                        'error': 'Primary server is not healthy',
                        'primary_status': primary_details,
                        'suggestion': 'Fix primary server issues before rollback or use verify_primary_health=false'
                    }
                )
        
        # Execute rollback
        engine.current_server = 'primary'
        engine.is_failover_active = False
        
        # Update failover history
        async with engine.db_pool.acquire() as conn:
            await conn.execute("""
                UPDATE failover_history
                SET rollback_time = NOW(),
                    rollback_reason = $1
                WHERE rollback_time IS NULL
                ORDER BY failover_time DESC
                LIMIT 1
            """, request.reason)
        
        # Log rollback event
        event_id = await engine.log_recovery_event(
            RecoveryEventType.rollback_completed,
            RecoverySeverity.medium,
            "database_server",
            f"Rollback to primary: {request.reason}",
            metadata={'trigger': 'manual'}
        )
        
        await engine.update_recovery_status(event_id, RecoveryStatus.successful)
        
        return {
            'status': 'success',
            'event_id': event_id,
            'current_server': engine.current_server,
            'is_failover_active': engine.is_failover_active,
            'message': 'Successfully rolled back to primary server',
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Rollback failed: {str(e)}")


@router.get(
    "/strategies",
    summary="Get Recovery Strategies | الحصول على استراتيجيات التعافي",
    description="""
    Get available recovery strategies with performance metrics.
    الحصول على استراتيجيات التعافي المتاحة مع مقاييس الأداء.
    
    Returns:
    - Strategy details / تفاصيل الاستراتيجيات
    - Success rates / معدلات النجاح
    - Average execution times / أوقات التنفيذ المتوسطة
    - Applicability / القابلية للتطبيق
    """
)
async def get_recovery_strategies():
    """
    Get available recovery strategies / الحصول على استراتيجيات التعافي المتاحة
    """
    try:
        engine = get_disaster_recovery_engine()
        
        async with engine.db_pool.acquire() as conn:
            strategies = await conn.fetch("""
                SELECT 
                    strategy_id,
                    strategy_name,
                    strategy_description,
                    priority,
                    enabled,
                    auto_execute,
                    applicable_event_types,
                    min_severity,
                    total_executions,
                    successful_executions,
                    failed_executions,
                    CASE
                        WHEN total_executions > 0 THEN 
                            ROUND((successful_executions::DECIMAL / total_executions * 100), 2)
                        ELSE 0
                    END as success_rate_percent,
                    avg_execution_time_seconds,
                    last_executed_at,
                    configuration
                FROM recovery_strategies
                ORDER BY priority, success_rate_percent DESC
            """)
        
        strategies_list = [dict(row) for row in strategies]
        
        return {
            'status': 'success',
            'data': {
                'strategies': strategies_list,
                'total_count': len(strategies_list)
            },
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get recovery strategies: {str(e)}")


@router.get(
    "/statistics",
    summary="Get Recovery Statistics | الحصول على إحصائيات التعافي",
    description="""
    Get comprehensive disaster recovery statistics.
    الحصول على إحصائيات شاملة للتعافي من الكوارث.
    
    Includes:
    - Events by type / الأحداث حسب النوع
    - Recovery success rates / معدلات نجاح التعافي
    - Failover statistics / إحصائيات التبديل
    - Current system state / حالة النظام الحالية
    """
)
async def get_recovery_statistics(
    tenant_id: Optional[str] = Query(None, description="Filter by tenant / تصفية حسب المستأجر"),
    days: int = Query(30, ge=1, le=365, description="Number of days to analyze / عدد الأيام للتحليل")
):
    """
    Get recovery statistics / الحصول على إحصائيات التعافي
    """
    try:
        engine = get_disaster_recovery_engine()
        
        # Get statistics
        statistics = await engine.get_recovery_statistics(tenant_id=tenant_id, days=days)
        
        return {
            'status': 'success',
            'data': statistics,
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get statistics: {str(e)}")


@router.post(
    "/read-only/enable",
    summary="Enable Read-Only Mode | تفعيل وضع القراءة فقط",
    description="""
    Enable read-only mode for graceful degradation.
    تفعيل وضع القراءة فقط للتدهور التدريجي.
    
    Use when:
    - Database issues detected / اكتشاف مشاكل في قاعدة البيانات
    - Preventing data corruption / منع تلف البيانات
    - Maintenance operations / عمليات الصيانة
    
    Note: Write operations will be blocked.
    ملاحظة: سيتم حظر عمليات الكتابة.
    """
)
async def enable_read_only_mode(
    reason: str = Query(..., description="Reason for enabling read-only mode / سبب تفعيل وضع القراءة فقط")
):
    """
    Enable read-only mode / تفعيل وضع القراءة فقط
    """
    try:
        engine = get_disaster_recovery_engine()
        
        if engine.is_read_only_mode:
            return {
                'status': 'warning',
                'message': 'System is already in read-only mode',
                'is_read_only_mode': True,
                'timestamp': datetime.utcnow().isoformat()
            }
        
        # Log event
        event_id = await engine.log_recovery_event(
            RecoveryEventType.read_only_enabled,
            RecoverySeverity.medium,
            "database",
            f"Manual read-only mode activation: {reason}",
            metadata={'trigger': 'manual'}
        )
        
        # Enable read-only mode
        result = await engine.switch_to_read_only_mode(event_id)
        
        return {
            'status': 'success',
            'event_id': event_id,
            'result': result,
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to enable read-only mode: {str(e)}")


@router.post(
    "/read-only/disable",
    summary="Disable Read-Only Mode | تعطيل وضع القراءة فقط",
    description="""
    Disable read-only mode and restore write operations.
    تعطيل وضع القراءة فقط واستعادة عمليات الكتابة.
    
    Note: System health will be verified before enabling writes.
    ملاحظة: سيتم التحقق من صحة النظام قبل تفعيل الكتابة.
    """
)
async def disable_read_only_mode():
    """
    Disable read-only mode / تعطيل وضع القراءة فقط
    """
    try:
        engine = get_disaster_recovery_engine()
        
        # Disable read-only mode (with health check)
        result = await engine.disable_read_only_mode()
        
        return {
            'status': 'success',
            'result': result,
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to disable read-only mode: {str(e)}")


@router.get(
    "/uptime",
    summary="Get System Uptime | الحصول على وقت تشغيل النظام",
    description="""
    Get system uptime and availability metrics.
    الحصول على وقت تشغيل النظام ومقاييس التوفر.
    
    Returns:
    - Uptime percentage / نسبة وقت التشغيل
    - Time in each status / الوقت في كل حالة
    - Availability statistics / إحصائيات التوفر
    """
)
async def get_system_uptime(
    days: int = Query(30, ge=1, le=365, description="Number of days to analyze / عدد الأيام للتحليل")
):
    """
    Get system uptime metrics / الحصول على مقاييس وقت تشغيل النظام
    """
    try:
        engine = get_disaster_recovery_engine()
        
        async with engine.db_pool.acquire() as conn:
            uptime_data = await conn.fetchrow(
                "SELECT * FROM get_system_uptime($1)",
                days
            )
        
        return {
            'status': 'success',
            'data': {
                'timeframe_days': days,
                'total_time_seconds': uptime_data['total_time_seconds'],
                'total_time_hours': round(uptime_data['total_time_seconds'] / 3600, 2) if uptime_data['total_time_seconds'] else 0,
                'healthy_time_seconds': uptime_data['healthy_time_seconds'],
                'degraded_time_seconds': uptime_data['degraded_time_seconds'],
                'failed_time_seconds': uptime_data['failed_time_seconds'],
                'uptime_percentage': round(uptime_data['uptime_percentage'], 2) if uptime_data['uptime_percentage'] else 0,
                'availability_sla': {
                    '99.9%': uptime_data['uptime_percentage'] >= 99.9 if uptime_data['uptime_percentage'] else False,
                    '99.5%': uptime_data['uptime_percentage'] >= 99.5 if uptime_data['uptime_percentage'] else False,
                    '99.0%': uptime_data['uptime_percentage'] >= 99.0 if uptime_data['uptime_percentage'] else False
                }
            },
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get uptime: {str(e)}")


@router.get(
    "/rto",
    summary="Get RTO Metrics | الحصول على مقاييس هدف وقت التعافي",
    description="""
    Get Recovery Time Objective (RTO) metrics.
    الحصول على مقاييس هدف وقت التعافي (RTO).
    
    Shows:
    - Average recovery times / أوقات التعافي المتوسطة
    - RTO compliance rates / معدلات الامتثال لـ RTO
    - Recovery performance by event type / أداء التعافي حسب نوع الحدث
    """
)
async def get_rto_metrics(
    event_type: Optional[str] = Query(None, description="Filter by event type / تصفية حسب نوع الحدث"),
    days: int = Query(30, ge=1, le=365, description="Number of days to analyze / عدد الأيام للتحليل")
):
    """
    Get RTO metrics / الحصول على مقاييس RTO
    """
    try:
        engine = get_disaster_recovery_engine()
        
        # Validate event type
        if event_type:
            try:
                RecoveryEventType(event_type)
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Invalid event_type: {event_type}")
        
        async with engine.db_pool.acquire() as conn:
            rto_data = await conn.fetch(
                "SELECT * FROM get_recovery_time_objective($1, $2)",
                event_type,
                days
            )
        
        rto_list = [dict(row) for row in rto_data]
        
        return {
            'status': 'success',
            'data': {
                'timeframe_days': days,
                'event_type_filter': event_type,
                'rto_target_seconds': 300,  # 5 minutes
                'metrics': rto_list
            },
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get RTO metrics: {str(e)}")


@router.get(
    "/dashboard",
    summary="Get Recovery Dashboard | الحصول على لوحة معلومات التعافي",
    description="""
    Get comprehensive recovery dashboard data.
    الحصول على بيانات لوحة معلومات التعافي الشاملة.
    
    Real-time overview of:
    - System health / صحة النظام
    - Active recoveries / التعافيات النشطة
    - Recent failures / الأعطال الحديثة
    - Failover status / حالة التبديل
    - Pending notifications / الإشعارات المعلقة
    """
)
async def get_recovery_dashboard():
    """
    Get recovery dashboard data / الحصول على بيانات لوحة معلومات التعافي
    """
    try:
        engine = get_disaster_recovery_engine()
        
        async with engine.db_pool.acquire() as conn:
            dashboard_data = await conn.fetchrow("SELECT * FROM v_recovery_dashboard")
        
        return {
            'status': 'success',
            'data': dict(dashboard_data),
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get dashboard: {str(e)}")


# ============================================================================
# HEALTH CHECK FOR ROUTER / فحص صحة الموجه
# ============================================================================

@router.get(
    "/ping",
    summary="Ping Recovery Engine | فحص محرك التعافي",
    description="Quick health check for disaster recovery engine / فحص سريع لمحرك التعافي من الكوارث"
)
async def ping_recovery_engine():
    """
    Quick health check / فحص سريع
    """
    try:
        engine = get_disaster_recovery_engine()
        
        return {
            'status': 'healthy',
            'message': 'Disaster Recovery Engine is operational',
            'engine_initialized': True,
            'current_server': engine.current_server,
            'is_failover_active': engine.is_failover_active,
            'is_read_only_mode': engine.is_read_only_mode,
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except RuntimeError as e:
        return {
            'status': 'not_initialized',
            'message': str(e),
            'engine_initialized': False,
            'timestamp': datetime.utcnow().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Health check failed: {str(e)}")
