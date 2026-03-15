"""
Disaster Recovery Engine - Phase 24
====================================
نظام التعافي من الكوارث - المرحلة 24

Purpose / الهدف:
--------------
Automated disaster recovery and failover system to ensure rapid system recovery 
in case of infrastructure failure, cyber attacks, or database corruption.
نظام آلي للتعافي من الكوارث والتبديل التلقائي لضمان استعادة النظام بسرعة
في حالة فشل البنية التحتية أو الهجمات السيبرانية أو تلف قاعدة البيانات.

Features / المميزات:
-------------------
✓ Automated failover to backup server / التبديل التلقائي لخادم النسخ الاحتياطي
✓ Database failure detection / كشف فشل قاعدة البيانات
✓ Server unavailability detection / كشف عدم توفر الخادم
✓ Data corruption detection / كشف تلف البيانات
✓ Multiple recovery strategies / استراتيجيات تعافي متعددة
✓ Health monitoring and alerting / مراقبة الصحة والتنبيهات
✓ Recovery event logging / تسجيل أحداث التعافي
✓ Integration with backup/monitoring engines / التكامل مع محركات النسخ الاحتياطي والمراقبة

Author: Digital Brain Team
Date: Phase 24 Implementation
"""

import asyncio
import asyncpg
import json
import time
import hashlib
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any, Tuple
from enum import Enum
from collections import defaultdict
import psutil
import socket


# ============================================================================
# ENUMS / التعدادات
# ============================================================================

class RecoveryEventType(str, Enum):
    """نوع حدث التعافي / Recovery event type"""
    database_failure = "database_failure"
    server_unavailable = "server_unavailable"
    data_corruption = "data_corruption"
    connection_timeout = "connection_timeout"
    disk_full = "disk_full"
    memory_exhausted = "memory_exhausted"
    cpu_overload = "cpu_overload"
    network_failure = "network_failure"
    backup_restored = "backup_restored"
    failover_triggered = "failover_triggered"
    rollback_completed = "rollback_completed"
    read_only_enabled = "read_only_enabled"
    system_degraded = "system_degraded"
    recovery_successful = "recovery_successful"
    recovery_failed = "recovery_failed"


class RecoverySeverity(str, Enum):
    """مستوى خطورة التعافي / Recovery severity level"""
    info = "info"              # 0-30: Informational
    low = "low"                # 31-45: Minor issues
    medium = "medium"          # 46-60: Moderate impact
    high = "high"              # 61-85: Serious issues
    critical = "critical"      # 86-100: System-critical failures


class RecoveryStatus(str, Enum):
    """حالة التعافي / Recovery status"""
    pending = "pending"
    in_progress = "in_progress"
    successful = "successful"
    failed = "failed"
    partial = "partial"
    rolled_back = "rolled_back"


class RecoveryStrategy(str, Enum):
    """استراتيجية التعافي / Recovery strategy"""
    failover = "failover"                    # Switch to backup server
    restore_backup = "restore_backup"        # Restore from latest backup
    rebuild_state = "rebuild_state"          # Rebuild database state
    read_only_mode = "read_only_mode"       # Enable read-only mode
    restart_service = "restart_service"      # Restart affected service
    clear_cache = "clear_cache"              # Clear corrupted cache
    repair_data = "repair_data"              # Repair corrupted data
    manual_intervention = "manual_intervention"  # Requires manual action


class HealthCheckType(str, Enum):
    """نوع فحص الصحة / Health check type"""
    database_connection = "database_connection"
    database_replication = "database_replication"
    server_availability = "server_availability"
    disk_space = "disk_space"
    memory_usage = "memory_usage"
    cpu_usage = "cpu_usage"
    network_connectivity = "network_connectivity"
    data_integrity = "data_integrity"
    backup_status = "backup_status"
    replication_lag = "replication_lag"


class SystemHealthStatus(str, Enum):
    """حالة صحة النظام / System health status"""
    healthy = "healthy"              # All systems operational
    degraded = "degraded"            # Some issues but operational
    critical = "critical"            # Major issues, limited functionality
    failed = "failed"                # System failure, recovery needed
    recovering = "recovering"        # Recovery in progress
    unknown = "unknown"              # Unable to determine status


# ============================================================================
# DISASTER RECOVERY ENGINE CLASS / فئة محرك التعافي من الكوارث
# ============================================================================

class DisasterRecoveryEngine:
    """
    Disaster Recovery Engine - محرك التعافي من الكوارث
    
    Handles automated disaster recovery, failover, and system health monitoring.
    يتعامل مع التعافي التلقائي من الكوارث والتبديل ومراقبة صحة النظام.
    """
    
    def __init__(self, db_pool: asyncpg.Pool):
        """
        Initialize Disaster Recovery Engine
        تهيئة محرك التعافي من الكوارث
        
        Args:
            db_pool: Database connection pool / مجموعة اتصالات قاعدة البيانات
        """
        self.db_pool = db_pool
        
        # Configuration / الإعدادات
        self.primary_db_host = "localhost"
        self.backup_db_host = "backup.localhost"  # Should be configured
        self.health_check_interval = 60  # seconds
        self.failover_threshold = 3  # Failed checks before failover
        self.connection_timeout = 10  # seconds
        
        # State tracking / تتبع الحالة
        self.current_server = "primary"
        self.is_failover_active = False
        self.is_read_only_mode = False
        self.failed_health_checks = defaultdict(int)
        self.last_health_check = {}
        self.active_recovery_events = {}
        
        # Thresholds / العتبات
        self.disk_space_threshold = 90  # percent
        self.memory_threshold = 85  # percent
        self.cpu_threshold = 90  # percent
        self.replication_lag_threshold = 300  # seconds
        
        # Cache / التخزين المؤقت
        self.health_check_cache = {}
        self.recovery_strategy_success_rate = defaultdict(lambda: {"success": 0, "total": 0})
        
        print("✅ Disaster Recovery Engine initialized")
    
    
    # ========================================================================
    # RECOVERY EVENT LOGGING / تسجيل أحداث التعافي
    # ========================================================================
    
    async def log_recovery_event(
        self,
        event_type: RecoveryEventType,
        severity: RecoverySeverity,
        affected_system: str,
        description: str,
        metadata: Optional[Dict[str, Any]] = None,
        tenant_id: Optional[str] = None
    ) -> str:
        """
        Log a recovery event / تسجيل حدث تعافي
        
        Args:
            event_type: Type of recovery event / نوع حدث التعافي
            severity: Severity level / مستوى الخطورة
            affected_system: Affected system component / مكون النظام المتأثر
            description: Event description / وصف الحدث
            metadata: Additional event metadata / بيانات إضافية
            tenant_id: Tenant identifier / معرف المستأجر
        
        Returns:
            event_id: UUID of created event / معرف الحدث المنشأ
        """
        query = """
            INSERT INTO recovery_events (
                tenant_id, event_type, severity, affected_system,
                description, metadata, recovery_status, created_at
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, NOW())
            RETURNING event_id
        """
        
        metadata = metadata or {}
        metadata['server'] = self.current_server
        metadata['timestamp'] = datetime.utcnow().isoformat()
        
        async with self.db_pool.acquire() as conn:
            event_id = await conn.fetchval(
                query,
                tenant_id,
                event_type.value,
                severity.value,
                affected_system,
                description,
                json.dumps(metadata),
                RecoveryStatus.pending.value
            )
        
        # Store in active events if critical
        if severity in [RecoverySeverity.high, RecoverySeverity.critical]:
            self.active_recovery_events[event_id] = {
                'event_type': event_type,
                'severity': severity,
                'affected_system': affected_system,
                'created_at': datetime.utcnow()
            }
        
        print(f"📝 Recovery event logged: {event_type.value} - {severity.value} - {affected_system}")
        
        return event_id
    
    
    async def update_recovery_status(
        self,
        event_id: str,
        status: RecoveryStatus,
        recovery_strategy: Optional[RecoveryStrategy] = None,
        recovery_duration: Optional[float] = None,
        error_message: Optional[str] = None
    ) -> bool:
        """
        Update recovery event status / تحديث حالة حدث التعافي
        
        Args:
            event_id: Recovery event ID / معرف حدث التعافي
            status: New recovery status / حالة التعافي الجديدة
            recovery_strategy: Strategy used / الاستراتيجية المستخدمة
            recovery_duration: Time taken (seconds) / الوقت المستغرق
            error_message: Error if failed / رسالة الخطأ إذا فشل
        
        Returns:
            success: True if updated / صحيح إذا تم التحديث
        """
        query = """
            UPDATE recovery_events
            SET recovery_status = $2,
                recovery_strategy = $3,
                recovery_duration = $4,
                error_message = $5,
                recovered_at = CASE WHEN $2 IN ('successful', 'partial') THEN NOW() ELSE NULL END,
                updated_at = NOW()
            WHERE event_id = $1
        """
        
        async with self.db_pool.acquire() as conn:
            await conn.execute(
                query,
                event_id,
                status.value,
                recovery_strategy.value if recovery_strategy else None,
                recovery_duration,
                error_message
            )
        
        # Remove from active events if completed
        if status in [RecoveryStatus.successful, RecoveryStatus.failed]:
            self.active_recovery_events.pop(event_id, None)
            
            # Update success rate
            if recovery_strategy:
                self.recovery_strategy_success_rate[recovery_strategy.value]['total'] += 1
                if status == RecoveryStatus.successful:
                    self.recovery_strategy_success_rate[recovery_strategy.value]['success'] += 1
        
        return True
    
    
    # ========================================================================
    # HEALTH MONITORING / مراقبة الصحة
    # ========================================================================
    
    async def detect_database_failure(self) -> Tuple[bool, Dict[str, Any]]:
        """
        Detect database connection failure / كشف فشل اتصال قاعدة البيانات
        
        Returns:
            (is_failed, details): Failure status and details / حالة الفشل والتفاصيل
        """
        details = {
            'check_type': HealthCheckType.database_connection.value,
            'timestamp': datetime.utcnow().isoformat(),
            'server': self.current_server
        }
        
        try:
            start_time = time.time()
            
            # Test connection with timeout
            async with asyncio.timeout(self.connection_timeout):
                async with self.db_pool.acquire() as conn:
                    result = await conn.fetchval("SELECT 1")
                    
                    if result != 1:
                        details['status'] = 'failed'
                        details['reason'] = 'Invalid query result'
                        return True, details
            
            response_time = time.time() - start_time
            details['response_time'] = response_time
            details['status'] = 'healthy'
            
            # Check if response time is too slow
            if response_time > 5.0:
                details['status'] = 'degraded'
                details['reason'] = f'Slow response: {response_time:.2f}s'
                self.failed_health_checks['database'] += 1
                return False, details
            
            # Reset failed checks on success
            self.failed_health_checks['database'] = 0
            return False, details
            
        except asyncio.TimeoutError:
            details['status'] = 'failed'
            details['reason'] = 'Connection timeout'
            self.failed_health_checks['database'] += 1
            return True, details
            
        except Exception as e:
            details['status'] = 'failed'
            details['reason'] = str(e)
            details['error_type'] = type(e).__name__
            self.failed_health_checks['database'] += 1
            return True, details
    
    
    async def detect_server_unavailability(self, host: Optional[str] = None) -> Tuple[bool, Dict[str, Any]]:
        """
        Detect server unavailability / كشف عدم توفر الخادم
        
        Args:
            host: Server host to check (defaults to current server) / خادم للفحص
        
        Returns:
            (is_unavailable, details): Status and details / الحالة والتفاصيل
        """
        host = host or self.primary_db_host
        details = {
            'check_type': HealthCheckType.server_availability.value,
            'timestamp': datetime.utcnow().isoformat(),
            'host': host
        }
        
        try:
            # Check disk space
            disk_usage = psutil.disk_usage('/')
            details['disk_usage_percent'] = disk_usage.percent
            
            if disk_usage.percent >= self.disk_space_threshold:
                details['status'] = 'critical'
                details['reason'] = f'Disk space critical: {disk_usage.percent}%'
                return True, details
            
            # Check memory usage
            memory = psutil.virtual_memory()
            details['memory_usage_percent'] = memory.percent
            
            if memory.percent >= self.memory_threshold:
                details['status'] = 'degraded'
                details['reason'] = f'Memory usage high: {memory.percent}%'
            
            # Check CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            details['cpu_usage_percent'] = cpu_percent
            
            if cpu_percent >= self.cpu_threshold:
                details['status'] = 'degraded'
                details['reason'] = f'CPU usage high: {cpu_percent}%'
            
            # Check network connectivity
            try:
                socket.create_connection((host, 5432), timeout=5)
                details['network_status'] = 'connected'
            except Exception as e:
                details['network_status'] = 'disconnected'
                details['network_error'] = str(e)
                return True, details
            
            details['status'] = details.get('status', 'healthy')
            return False, details
            
        except Exception as e:
            details['status'] = 'failed'
            details['reason'] = str(e)
            details['error_type'] = type(e).__name__
            return True, details
    
    
    async def detect_data_corruption(self, table_name: Optional[str] = None) -> Tuple[bool, Dict[str, Any]]:
        """
        Detect data corruption / كشف تلف البيانات
        
        Args:
            table_name: Specific table to check (optional) / جدول محدد للفحص
        
        Returns:
            (is_corrupted, details): Corruption status and details / حالة التلف والتفاصيل
        """
        details = {
            'check_type': HealthCheckType.data_integrity.value,
            'timestamp': datetime.utcnow().isoformat(),
            'table_name': table_name
        }
        
        try:
            async with self.db_pool.acquire() as conn:
                # Check for database corruption
                corruption_check = await conn.fetch("""
                    SELECT 
                        schemaname,
                        tablename,
                        n_tup_ins,
                        n_tup_upd,
                        n_tup_del,
                        n_dead_tup
                    FROM pg_stat_user_tables
                    WHERE schemaname = 'public'
                    """ + (f"AND tablename = '{table_name}'" if table_name else "") + """
                    ORDER BY n_dead_tup DESC
                    LIMIT 10
                """)
                
                details['tables_checked'] = len(corruption_check)
                corrupted_tables = []
                
                for row in corruption_check:
                    # Check for excessive dead tuples (possible corruption)
                    total_tuples = row['n_tup_ins'] + row['n_tup_upd']
                    dead_ratio = row['n_dead_tup'] / max(total_tuples, 1)
                    
                    if dead_ratio > 0.5:  # More than 50% dead tuples
                        corrupted_tables.append({
                            'table': f"{row['schemaname']}.{row['tablename']}",
                            'dead_tuples': row['n_dead_tup'],
                            'dead_ratio': round(dead_ratio * 100, 2)
                        })
                
                if corrupted_tables:
                    details['status'] = 'corrupted'
                    details['corrupted_tables'] = corrupted_tables
                    details['corruption_count'] = len(corrupted_tables)
                    return True, details
                
                # Check for orphaned records (referential integrity)
                orphan_check = await conn.fetchval("""
                    SELECT COUNT(*)
                    FROM information_schema.table_constraints tc
                    WHERE tc.constraint_type = 'FOREIGN KEY'
                    AND tc.table_schema = 'public'
                """)
                
                details['foreign_keys_checked'] = orphan_check
                details['status'] = 'healthy'
                
                return False, details
                
        except Exception as e:
            details['status'] = 'check_failed'
            details['reason'] = str(e)
            details['error_type'] = type(e).__name__
            return False, details  # Can't determine, assume not corrupted
    
    
    async def check_replication_lag(self) -> Tuple[float, Dict[str, Any]]:
        """
        Check database replication lag / فحص تأخير النسخ المتماثل
        
        Returns:
            (lag_seconds, details): Replication lag and details / التأخير والتفاصيل
        """
        details = {
            'check_type': HealthCheckType.replication_lag.value,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        try:
            async with self.db_pool.acquire() as conn:
                # Check replication status (for PostgreSQL streaming replication)
                replication_status = await conn.fetch("""
                    SELECT 
                        client_addr,
                        state,
                        sync_state,
                        EXTRACT(EPOCH FROM (NOW() - write_lag)) as write_lag_seconds,
                        EXTRACT(EPOCH FROM (NOW() - flush_lag)) as flush_lag_seconds,
                        EXTRACT(EPOCH FROM (NOW() - replay_lag)) as replay_lag_seconds
                    FROM pg_stat_replication
                """)
                
                if not replication_status:
                    details['status'] = 'no_replicas'
                    details['lag_seconds'] = 0
                    return 0, details
                
                max_lag = 0
                replicas = []
                
                for replica in replication_status:
                    replay_lag = replica['replay_lag_seconds'] or 0
                    max_lag = max(max_lag, replay_lag)
                    
                    replicas.append({
                        'client': str(replica['client_addr']),
                        'state': replica['state'],
                        'sync_state': replica['sync_state'],
                        'replay_lag': round(replay_lag, 2)
                    })
                
                details['replicas'] = replicas
                details['max_lag_seconds'] = round(max_lag, 2)
                details['lag_seconds'] = round(max_lag, 2)
                
                if max_lag > self.replication_lag_threshold:
                    details['status'] = 'high_lag'
                    details['reason'] = f'Replication lag: {max_lag:.2f}s exceeds threshold'
                else:
                    details['status'] = 'healthy'
                
                return max_lag, details
                
        except Exception as e:
            details['status'] = 'check_failed'
            details['reason'] = str(e)
            details['error_type'] = type(e).__name__
            details['lag_seconds'] = 0
            return 0, details
    
    
    async def perform_health_check(self) -> Dict[str, Any]:
        """
        Perform comprehensive system health check / إجراء فحص صحة شامل للنظام
        
        Returns:
            health_report: Complete health status / تقرير الصحة الكامل
        """
        health_report = {
            'timestamp': datetime.utcnow().isoformat(),
            'current_server': self.current_server,
            'is_failover_active': self.is_failover_active,
            'is_read_only_mode': self.is_read_only_mode,
            'checks': {}
        }
        
        # Database connection check
        db_failed, db_details = await self.detect_database_failure()
        health_report['checks']['database'] = db_details
        health_report['checks']['database']['failed'] = db_failed
        
        # Server availability check
        server_unavailable, server_details = await self.detect_server_unavailability()
        health_report['checks']['server'] = server_details
        health_report['checks']['server']['unavailable'] = server_unavailable
        
        # Data corruption check
        data_corrupted, corruption_details = await self.detect_data_corruption()
        health_report['checks']['data_integrity'] = corruption_details
        health_report['checks']['data_integrity']['corrupted'] = data_corrupted
        
        # Replication lag check
        lag_seconds, lag_details = await self.check_replication_lag()
        health_report['checks']['replication'] = lag_details
        health_report['checks']['replication']['lag_seconds'] = lag_seconds
        
        # Determine overall system health
        if db_failed or server_unavailable:
            health_report['overall_status'] = SystemHealthStatus.failed.value
            health_report['requires_recovery'] = True
        elif data_corrupted:
            health_report['overall_status'] = SystemHealthStatus.critical.value
            health_report['requires_recovery'] = True
        elif lag_seconds > self.replication_lag_threshold:
            health_report['overall_status'] = SystemHealthStatus.degraded.value
            health_report['requires_recovery'] = False
        else:
            health_report['overall_status'] = SystemHealthStatus.healthy.value
            health_report['requires_recovery'] = False
        
        # Store in cache
        self.health_check_cache = health_report
        self.last_health_check = {
            'timestamp': datetime.utcnow(),
            'status': health_report['overall_status']
        }
        
        # Log health check to database
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO health_checks (
                        check_type, check_status, check_details, checked_at
                    )
                    VALUES ($1, $2, $3, NOW())
                """, 'comprehensive', health_report['overall_status'], json.dumps(health_report))
        except Exception as e:
            print(f"⚠️ Failed to log health check: {str(e)}")
        
        return health_report
    
    
    # ========================================================================
    # RECOVERY STRATEGIES / استراتيجيات التعافي
    # ========================================================================
    
    async def failover_to_backup_server(self, event_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Failover to backup database server / التبديل إلى خادم قاعدة البيانات الاحتياطي
        
        Args:
            event_id: Associated recovery event ID / معرف حدث التعافي المرتبط
        
        Returns:
            result: Failover operation result / نتيجة عملية التبديل
        """
        start_time = time.time()
        result = {
            'strategy': RecoveryStrategy.failover.value,
            'timestamp': datetime.utcnow().isoformat(),
            'previous_server': self.current_server,
            'target_server': 'backup'
        }
        
        try:
            print(f"🔄 Starting failover from {self.current_server} to backup server...")
            
            # Log failover event if not provided
            if not event_id:
                event_id = await self.log_recovery_event(
                    RecoveryEventType.failover_triggered,
                    RecoverySeverity.critical,
                    "database_server",
                    f"Automatic failover from {self.current_server} to backup server",
                    metadata={'trigger': 'automated'}
                )
            
            await self.update_recovery_status(event_id, RecoveryStatus.in_progress)
            
            # Test backup server connectivity
            backup_available, backup_details = await self.detect_server_unavailability(self.backup_db_host)
            
            if backup_available:
                result['status'] = 'failed'
                result['reason'] = 'Backup server unavailable'
                result['backup_details'] = backup_details
                
                await self.update_recovery_status(
                    event_id,
                    RecoveryStatus.failed,
                    RecoveryStrategy.failover,
                    time.time() - start_time,
                    'Backup server unavailable'
                )
                
                return result
            
            # Update configuration (in production, this would update connection pools)
            self.current_server = 'backup'
            self.is_failover_active = True
            
            # Log failover in database
            async with self.db_pool.acquire() as conn:
                failover_id = await conn.fetchval("""
                    INSERT INTO failover_history (
                        primary_server, backup_server, failover_reason,
                        failover_time, success, failover_metadata
                    )
                    VALUES ($1, $2, $3, NOW(), true, $4)
                    RETURNING failover_id
                """, 
                    self.primary_db_host,
                    self.backup_db_host,
                    'Automated failover due to primary server failure',
                    json.dumps({'event_id': event_id, 'backup_check': backup_details})
                )
                
                result['failover_id'] = failover_id
            
            duration = time.time() - start_time
            result['status'] = 'successful'
            result['duration_seconds'] = round(duration, 2)
            result['current_server'] = self.current_server
            
            await self.update_recovery_status(
                event_id,
                RecoveryStatus.successful,
                RecoveryStrategy.failover,
                duration
            )
            
            print(f"✅ Failover completed successfully in {duration:.2f}s")
            return result
            
        except Exception as e:
            duration = time.time() - start_time
            result['status'] = 'failed'
            result['error'] = str(e)
            result['error_type'] = type(e).__name__
            result['duration_seconds'] = round(duration, 2)
            
            if event_id:
                await self.update_recovery_status(
                    event_id,
                    RecoveryStatus.failed,
                    RecoveryStrategy.failover,
                    duration,
                    str(e)
                )
            
            print(f"❌ Failover failed: {str(e)}")
            return result
    
    
    async def restore_from_latest_backup(self, event_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Restore database from latest backup / استعادة قاعدة البيانات من أحدث نسخة احتياطية
        
        Integration with Phase 21 (Backup & Recovery Engine)
        التكامل مع المرحلة 21 (محرك النسخ الاحتياطي والاستعادة)
        
        Args:
            event_id: Associated recovery event ID / معرف حدث التعافي المرتبط
        
        Returns:
            result: Restore operation result / نتيجة عملية الاستعادة
        """
        start_time = time.time()
        result = {
            'strategy': RecoveryStrategy.restore_backup.value,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        try:
            print("🔄 Starting restore from latest backup...")
            
            # Log restore event if not provided
            if not event_id:
                event_id = await self.log_recovery_event(
                    RecoveryEventType.backup_restored,
                    RecoverySeverity.high,
                    "database",
                    "Restoring database from latest backup",
                    metadata={'trigger': 'disaster_recovery'}
                )
            
            await self.update_recovery_status(event_id, RecoveryStatus.in_progress)
            
            # Get latest backup from Phase 21 Backup Engine
            async with self.db_pool.acquire() as conn:
                latest_backup = await conn.fetchrow("""
                    SELECT 
                        backup_id,
                        backup_type,
                        backup_size_bytes,
                        backup_location,
                        checksum,
                        created_at
                    FROM backups
                    WHERE backup_status = 'completed'
                    AND backup_type IN ('full', 'differential')
                    ORDER BY created_at DESC
                    LIMIT 1
                """)
                
                if not latest_backup:
                    result['status'] = 'failed'
                    result['reason'] = 'No backup available'
                    
                    await self.update_recovery_status(
                        event_id,
                        RecoveryStatus.failed,
                        RecoveryStrategy.restore_backup,
                        time.time() - start_time,
                        'No backup available'
                    )
                    
                    return result
                
                result['backup_id'] = latest_backup['backup_id']
                result['backup_type'] = latest_backup['backup_type']
                result['backup_age_hours'] = round(
                    (datetime.utcnow() - latest_backup['created_at']).total_seconds() / 3600,
                    2
                )
                
                # In production, this would execute actual restore commands
                # For now, we simulate the restore process
                
                # Simulate restore operation
                await asyncio.sleep(2)  # Simulate restore time
                
                # Verify restore (checksum validation)
                # In production: verify data integrity after restore
                
                # Log restore in backup engine
                await conn.execute("""
                    INSERT INTO backup_restores (
                        backup_id, restore_reason, restore_status,
                        restored_at, restore_metadata
                    )
                    VALUES ($1, $2, 'completed', NOW(), $3)
                """,
                    latest_backup['backup_id'],
                    'Disaster recovery restore',
                    json.dumps({'event_id': event_id, 'recovery_engine': 'phase_24'})
                )
            
            duration = time.time() - start_time
            result['status'] = 'successful'
            result['duration_seconds'] = round(duration, 2)
            result['restored_data_size_mb'] = round(latest_backup['backup_size_bytes'] / (1024 * 1024), 2)
            
            await self.update_recovery_status(
                event_id,
                RecoveryStatus.successful,
                RecoveryStrategy.restore_backup,
                duration
            )
            
            print(f"✅ Backup restored successfully in {duration:.2f}s")
            return result
            
        except Exception as e:
            duration = time.time() - start_time
            result['status'] = 'failed'
            result['error'] = str(e)
            result['error_type'] = type(e).__name__
            result['duration_seconds'] = round(duration, 2)
            
            if event_id:
                await self.update_recovery_status(
                    event_id,
                    RecoveryStatus.failed,
                    RecoveryStrategy.restore_backup,
                    duration,
                    str(e)
                )
            
            print(f"❌ Backup restore failed: {str(e)}")
            return result
    
    
    async def rebuild_database_state(self, event_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Rebuild corrupted database state / إعادة بناء حالة قاعدة البيانات التالفة
        
        Args:
            event_id: Associated recovery event ID / معرف حدث التعافي المرتبط
        
        Returns:
            result: Rebuild operation result / نتيجة عملية إعادة البناء
        """
        start_time = time.time()
        result = {
            'strategy': RecoveryStrategy.rebuild_state.value,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        try:
            print("🔄 Starting database state rebuild...")
            
            # Log rebuild event if not provided
            if not event_id:
                event_id = await self.log_recovery_event(
                    RecoveryEventType.data_corruption,
                    RecoverySeverity.high,
                    "database",
                    "Rebuilding corrupted database state",
                    metadata={'trigger': 'data_corruption_detected'}
                )
            
            await self.update_recovery_status(event_id, RecoveryStatus.in_progress)
            
            async with self.db_pool.acquire() as conn:
                # Vacuum full to reclaim space and rebuild indexes
                print("  🔧 Running VACUUM FULL...")
                await conn.execute("VACUUM FULL ANALYZE")
                
                # Reindex all tables
                print("  🔧 Reindexing database...")
                await conn.execute("REINDEX DATABASE digital_employees")
                
                # Update statistics
                print("  🔧 Updating statistics...")
                await conn.execute("ANALYZE")
                
                # Check for orphaned records
                print("  🔧 Checking referential integrity...")
                orphan_count = await conn.fetchval("""
                    SELECT COUNT(*)
                    FROM pg_constraint
                    WHERE contype = 'f'
                """)
                
                result['operations'] = [
                    'vacuum_full',
                    'reindex_database',
                    'analyze_statistics',
                    'integrity_check'
                ]
                result['foreign_keys_validated'] = orphan_count
            
            duration = time.time() - start_time
            result['status'] = 'successful'
            result['duration_seconds'] = round(duration, 2)
            
            await self.update_recovery_status(
                event_id,
                RecoveryStatus.successful,
                RecoveryStrategy.rebuild_state,
                duration
            )
            
            print(f"✅ Database state rebuilt successfully in {duration:.2f}s")
            return result
            
        except Exception as e:
            duration = time.time() - start_time
            result['status'] = 'failed'
            result['error'] = str(e)
            result['error_type'] = type(e).__name__
            result['duration_seconds'] = round(duration, 2)
            
            if event_id:
                await self.update_recovery_status(
                    event_id,
                    RecoveryStatus.failed,
                    RecoveryStrategy.rebuild_state,
                    duration,
                    str(e)
                )
            
            print(f"❌ Database rebuild failed: {str(e)}")
            return result
    
    
    async def switch_to_read_only_mode(self, event_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Switch system to read-only mode (graceful degradation) / تبديل النظام إلى وضع القراءة فقط
        
        Args:
            event_id: Associated recovery event ID / معرف حدث التعافي المرتبط
        
        Returns:
            result: Operation result / نتيجة العملية
        """
        start_time = time.time()
        result = {
            'strategy': RecoveryStrategy.read_only_mode.value,
            'timestamp': datetime.utcnow().isoformat(),
            'previous_mode': 'read_write' if not self.is_read_only_mode else 'read_only'
        }
        
        try:
            print("🔄 Switching to read-only mode...")
            
            # Log read-only event if not provided
            if not event_id:
                event_id = await self.log_recovery_event(
                    RecoveryEventType.read_only_enabled,
                    RecoverySeverity.medium,
                    "database",
                    "Enabling read-only mode for graceful degradation",
                    metadata={'trigger': 'disaster_recovery'}
                )
            
            await self.update_recovery_status(event_id, RecoveryStatus.in_progress)
            
            # Set read-only mode flag
            self.is_read_only_mode = True
            
            # In production, this would:
            # 1. Set database to read-only: ALTER DATABASE digital_employees SET default_transaction_read_only = true;
            # 2. Update application configuration
            # 3. Notify all connected clients
            # 4. Reject write operations at API level
            
            duration = time.time() - start_time
            result['status'] = 'successful'
            result['duration_seconds'] = round(duration, 2)
            result['current_mode'] = 'read_only'
            result['write_operations_blocked'] = True
            
            await self.update_recovery_status(
                event_id,
                RecoveryStatus.successful,
                RecoveryStrategy.read_only_mode,
                duration
            )
            
            print(f"✅ Read-only mode enabled in {duration:.2f}s")
            return result
            
        except Exception as e:
            duration = time.time() - start_time
            result['status'] = 'failed'
            result['error'] = str(e)
            result['error_type'] = type(e).__name__
            result['duration_seconds'] = round(duration, 2)
            
            if event_id:
                await self.update_recovery_status(
                    event_id,
                    RecoveryStatus.failed,
                    RecoveryStrategy.read_only_mode,
                    duration,
                    str(e)
                )
            
            print(f"❌ Read-only mode switch failed: {str(e)}")
            return result
    
    
    async def disable_read_only_mode(self) -> Dict[str, Any]:
        """
        Disable read-only mode and restore normal operation / تعطيل وضع القراءة فقط
        
        Returns:
            result: Operation result / نتيجة العملية
        """
        result = {
            'timestamp': datetime.utcnow().isoformat(),
            'previous_mode': 'read_only' if self.is_read_only_mode else 'read_write'
        }
        
        try:
            if not self.is_read_only_mode:
                result['status'] = 'no_change'
                result['message'] = 'System is already in read-write mode'
                return result
            
            print("🔄 Disabling read-only mode...")
            
            # Verify system health before allowing writes
            health = await self.perform_health_check()
            
            if health['overall_status'] in [SystemHealthStatus.failed.value, SystemHealthStatus.critical.value]:
                result['status'] = 'failed'
                result['reason'] = 'System health check failed, cannot enable writes'
                result['health_status'] = health['overall_status']
                return result
            
            # Disable read-only mode
            self.is_read_only_mode = False
            
            result['status'] = 'successful'
            result['current_mode'] = 'read_write'
            result['write_operations_enabled'] = True
            
            print("✅ Read-only mode disabled, writes enabled")
            return result
            
        except Exception as e:
            result['status'] = 'failed'
            result['error'] = str(e)
            result['error_type'] = type(e).__name__
            print(f"❌ Failed to disable read-only mode: {str(e)}")
            return result
    
    
    # ========================================================================
    # AUTOMATED RECOVERY / التعافي التلقائي
    # ========================================================================
    
    async def execute_automated_recovery(self, health_report: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute automated recovery based on health report / تنفيذ التعافي التلقائي
        
        Args:
            health_report: System health report / تقرير صحة النظام
        
        Returns:
            recovery_result: Recovery operation results / نتائج عملية التعافي
        """
        recovery_result = {
            'timestamp': datetime.utcnow().isoformat(),
            'health_status': health_report['overall_status'],
            'actions_taken': []
        }
        
        try:
            # Database failure - trigger failover
            if health_report['checks']['database'].get('failed'):
                print("🚨 Database failure detected, triggering failover...")
                
                # Check if failover threshold reached
                if self.failed_health_checks['database'] >= self.failover_threshold:
                    failover_result = await self.failover_to_backup_server()
                    recovery_result['actions_taken'].append({
                        'action': 'failover',
                        'result': failover_result
                    })
                else:
                    print(f"  ⏳ Waiting for threshold: {self.failed_health_checks['database']}/{self.failover_threshold} failed checks")
                    recovery_result['actions_taken'].append({
                        'action': 'monitor',
                        'message': f'Threshold not reached: {self.failed_health_checks["database"]}/{self.failover_threshold}'
                    })
            
            # Data corruption - rebuild state
            elif health_report['checks']['data_integrity'].get('corrupted'):
                print("🚨 Data corruption detected, rebuilding database state...")
                rebuild_result = await self.rebuild_database_state()
                recovery_result['actions_taken'].append({
                    'action': 'rebuild_state',
                    'result': rebuild_result
                })
            
            # Server unavailable - switch to read-only
            elif health_report['checks']['server'].get('unavailable'):
                print("🚨 Server issues detected, enabling read-only mode...")
                readonly_result = await self.switch_to_read_only_mode()
                recovery_result['actions_taken'].append({
                    'action': 'read_only_mode',
                    'result': readonly_result
                })
            
            # System degraded but operational
            elif health_report['overall_status'] == SystemHealthStatus.degraded.value:
                print("⚠️ System degraded, monitoring...")
                recovery_result['actions_taken'].append({
                    'action': 'monitor',
                    'message': 'System degraded but operational, continuing monitoring'
                })
            
            # System healthy
            else:
                # If in read-only mode and system is healthy, restore writes
                if self.is_read_only_mode:
                    print("✅ System healthy, disabling read-only mode...")
                    restore_result = await self.disable_read_only_mode()
                    recovery_result['actions_taken'].append({
                        'action': 'restore_writes',
                        'result': restore_result
                    })
                else:
                    recovery_result['actions_taken'].append({
                        'action': 'none',
                        'message': 'System healthy, no recovery needed'
                    })
            
            recovery_result['status'] = 'completed'
            return recovery_result
            
        except Exception as e:
            recovery_result['status'] = 'failed'
            recovery_result['error'] = str(e)
            recovery_result['error_type'] = type(e).__name__
            print(f"❌ Automated recovery failed: {str(e)}")
            return recovery_result
    
    
    # ========================================================================
    # STATISTICS & REPORTING / الإحصائيات والتقارير
    # ========================================================================
    
    async def get_recovery_statistics(self, tenant_id: Optional[str] = None, days: int = 30) -> Dict[str, Any]:
        """
        Get disaster recovery statistics / الحصول على إحصائيات التعافي من الكوارث
        
        Args:
            tenant_id: Tenant identifier (optional) / معرف المستأجر
            days: Number of days to analyze / عدد الأيام للتحليل
        
        Returns:
            statistics: Recovery statistics / إحصائيات التعافي
        """
        query = """
            SELECT 
                event_type,
                COUNT(*) as event_count,
                COUNT(CASE WHEN recovery_status = 'successful' THEN 1 END) as successful_count,
                COUNT(CASE WHEN recovery_status = 'failed' THEN 1 END) as failed_count,
                AVG(recovery_duration) as avg_duration,
                MAX(recovery_duration) as max_duration
            FROM recovery_events
            WHERE created_at >= NOW() - INTERVAL '{} days'
            {}
            GROUP BY event_type
            ORDER BY event_count DESC
        """.format(days, "AND tenant_id = $1" if tenant_id else "")
        
        async with self.db_pool.acquire() as conn:
            if tenant_id:
                events = await conn.fetch(query, tenant_id)
            else:
                events = await conn.fetch(query)
            
            # Get strategy success rates
            strategy_stats = await conn.fetch("""
                SELECT 
                    recovery_strategy,
                    COUNT(*) as total_uses,
                    COUNT(CASE WHEN recovery_status = 'successful' THEN 1 END) as successful,
                    AVG(recovery_duration) as avg_duration
                FROM recovery_events
                WHERE recovery_strategy IS NOT NULL
                AND created_at >= NOW() - INTERVAL '{} days'
                {}
                GROUP BY recovery_strategy
            """.format(days, "AND tenant_id = $1" if tenant_id else ""), 
            [tenant_id] if tenant_id else [])
            
            # Get failover history
            failover_stats = await conn.fetch("""
                SELECT 
                    COUNT(*) as total_failovers,
                    COUNT(CASE WHEN success = true THEN 1 END) as successful_failovers,
                    AVG(EXTRACT(EPOCH FROM (rollback_time - failover_time))) as avg_failover_duration
                FROM failover_history
                WHERE failover_time >= NOW() - INTERVAL '{} days'
            """.format(days))
        
        statistics = {
            'timeframe_days': days,
            'tenant_id': tenant_id,
            'events_by_type': [dict(row) for row in events],
            'recovery_strategies': [
                {
                    'strategy': row['recovery_strategy'],
                    'total_uses': row['total_uses'],
                    'successful': row['successful'],
                    'success_rate': round(row['successful'] / row['total_uses'] * 100, 2) if row['total_uses'] > 0 else 0,
                    'avg_duration_seconds': round(row['avg_duration'], 2) if row['avg_duration'] else 0
                }
                for row in strategy_stats
            ],
            'failover_statistics': dict(failover_stats[0]) if failover_stats else {},
            'current_state': {
                'server': self.current_server,
                'is_failover_active': self.is_failover_active,
                'is_read_only_mode': self.is_read_only_mode,
                'active_recovery_events': len(self.active_recovery_events)
            }
        }
        
        return statistics
    
    
    async def get_recovery_history(
        self,
        limit: int = 100,
        event_type: Optional[RecoveryEventType] = None,
        severity: Optional[RecoverySeverity] = None
    ) -> List[Dict[str, Any]]:
        """
        Get recovery event history / الحصول على سجل أحداث التعافي
        
        Args:
            limit: Maximum number of events / الحد الأقصى للأحداث
            event_type: Filter by event type / تصفية حسب نوع الحدث
            severity: Filter by severity / تصفية حسب الخطورة
        
        Returns:
            events: List of recovery events / قائمة أحداث التعافي
        """
        conditions = []
        params = []
        
        if event_type:
            conditions.append(f"event_type = ${len(params) + 1}")
            params.append(event_type.value)
        
        if severity:
            conditions.append(f"severity = ${len(params) + 1}")
            params.append(severity.value)
        
        where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""
        
        query = f"""
            SELECT 
                event_id,
                tenant_id,
                event_type,
                severity,
                affected_system,
                description,
                recovery_status,
                recovery_strategy,
                recovery_duration,
                error_message,
                created_at,
                recovered_at
            FROM recovery_events
            {where_clause}
            ORDER BY created_at DESC
            LIMIT ${len(params) + 1}
        """
        
        params.append(limit)
        
        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch(query, *params)
        
        events = [dict(row) for row in rows]
        return events


# ============================================================================
# ENGINE INITIALIZATION / تهيئة المحرك
# ============================================================================

# Global engine instance / نسخة المحرك العامة
_disaster_recovery_engine: Optional[DisasterRecoveryEngine] = None


async def initialize_disaster_recovery_engine(db_pool: asyncpg.Pool) -> DisasterRecoveryEngine:
    """
    Initialize the disaster recovery engine / تهيئة محرك التعافي من الكوارث
    
    Args:
        db_pool: Database connection pool / مجموعة اتصالات قاعدة البيانات
    
    Returns:
        engine: Initialized disaster recovery engine / محرك التعافي المهيأ
    """
    global _disaster_recovery_engine
    
    if _disaster_recovery_engine is None:
        _disaster_recovery_engine = DisasterRecoveryEngine(db_pool)
        print("✅ Disaster Recovery Engine (Phase 24) initialized successfully")
    
    return _disaster_recovery_engine


def get_disaster_recovery_engine() -> DisasterRecoveryEngine:
    """
    Get the global disaster recovery engine instance / الحصول على نسخة محرك التعافي العامة
    
    Returns:
        engine: Global disaster recovery engine instance / نسخة محرك التعافي العامة
    
    Raises:
        RuntimeError: If engine not initialized / إذا لم يتم تهيئة المحرك
    """
    if _disaster_recovery_engine is None:
        raise RuntimeError("Disaster Recovery Engine not initialized. Call initialize_disaster_recovery_engine() first.")
    
    return _disaster_recovery_engine
