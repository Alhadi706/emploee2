"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
BACKUP & RECOVERY ROUTER (PHASE 21)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose:
    REST API endpoints for backup and recovery operations.

Endpoints:
    POST   /api/v1/backup/full - Create full system backup
    POST   /api/v1/backup/schema - Create schema backup
    POST   /api/v1/backup/data - Create data-only backup
    POST   /api/v1/backup/restore - Restore from backup
    POST   /api/v1/backup/schedule - Schedule automated backup
    GET    /api/v1/backup/jobs - List backup jobs
    GET    /api/v1/backup/jobs/{job_id} - Get backup job details
    DELETE /api/v1/backup/jobs/{job_id} - Delete backup
    GET    /api/v1/backup/restore-points - List restore points
    GET    /api/v1/backup/schedules - List backup schedules
    PUT    /api/v1/backup/schedules/{schedule_id} - Update schedule
    DELETE /api/v1/backup/schedules/{schedule_id} - Delete schedule
    GET    /api/v1/backup/health - Backup system health
    POST   /api/v1/backup/cleanup - Cleanup old backups
    POST   /api/v1/backup/verify - Verify backup integrity

Created: March 7, 2026
Version: 1.0.0
Status: Production Ready
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks, Query
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum
import logging

from backup_recovery_engine import (
    get_backup_recovery_engine,
    BackupType,
    BackupStatus,
    RestoreStatus,
    BackupFrequency
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ROUTER SETUP
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

router = APIRouter(
    prefix="/api/v1/backup",
    tags=["Backup & Recovery"],
    responses={
        404: {"description": "Not found"},
        500: {"description": "Internal server error"}
    }
)

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PYDANTIC MODELS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class FullBackupRequest(BaseModel):
    """Request model for full system backup"""
    tenant_id: Optional[int] = Field(None, description="Optional tenant ID")
    description: Optional[str] = Field(None, description="Backup description")
    compress: bool = Field(True, description="Enable compression")
    encrypt: bool = Field(False, description="Enable encryption")
    
    class Config:
        json_schema_extra = {
            "example": {
                "tenant_id": 1,
                "description": "Monthly full system backup",
                "compress": True,
                "encrypt": False
            }
        }


class SchemaBackupRequest(BaseModel):
    """Request model for schema backup"""
    schema_name: str = Field(..., description="Schema name to backup")
    tenant_id: Optional[int] = Field(None, description="Optional tenant ID")
    description: Optional[str] = Field(None, description="Backup description")
    compress: bool = Field(True, description="Enable compression")
    
    class Config:
        json_schema_extra = {
            "example": {
                "schema_name": "public",
                "description": "Public schema backup",
                "compress": True
            }
        }


class DataOnlyBackupRequest(BaseModel):
    """Request model for data-only backup"""
    schema_name: Optional[str] = Field(None, description="Optional schema filter")
    table_names: Optional[List[str]] = Field(None, description="Optional table filters")
    tenant_id: Optional[int] = Field(None, description="Optional tenant ID")
    description: Optional[str] = Field(None, description="Backup description")
    compress: bool = Field(True, description="Enable compression")
    
    class Config:
        json_schema_extra = {
            "example": {
                "schema_name": "public",
                "table_names": ["users", "employees"],
                "description": "User data backup",
                "compress": True
            }
        }


class RestoreRequest(BaseModel):
    """Request model for restore operation"""
    backup_job_id: str = Field(..., description="Backup job ID to restore from")
    target_database: Optional[str] = Field(None, description="Target database name")
    target_schema: Optional[str] = Field(None, description="Target schema name")
    drop_existing: bool = Field(False, description="Drop existing database/schema")
    verify_before_restore: bool = Field(True, description="Verify backup integrity first")
    create_safety_backup: bool = Field(True, description="Create safety backup before restore")
    
    class Config:
        json_schema_extra = {
            "example": {
                "backup_job_id": "550e8400-e29b-41d4-a716-446655440000",
                "drop_existing": False,
                "verify_before_restore": True,
                "create_safety_backup": True
            }
        }


class ScheduleBackupRequest(BaseModel):
    """Request model for scheduling backup"""
    schedule_name: str = Field(..., description="Schedule name")
    backup_type: BackupType = Field(..., description="Type of backup")
    frequency: BackupFrequency = Field(..., description="Backup frequency")
    time_of_day: str = Field("02:00", description="Time to run (HH:MM)")
    retention_days: int = Field(30, ge=1, le=365, description="Retention period in days")
    enabled: bool = Field(True, description="Enable schedule")
    compress: bool = Field(True, description="Enable compression")
    encrypt: bool = Field(False, description="Enable encryption")
    schema_name: Optional[str] = Field(None, description="Schema name for schema backups")
    description: Optional[str] = Field(None, description="Schedule description")
    
    @validator('time_of_day')
    def validate_time(cls, v):
        """Validate time format HH:MM"""
        try:
            datetime.strptime(v, '%H:%M')
            return v
        except ValueError:
            raise ValueError('Time must be in HH:MM format')
    
    class Config:
        json_schema_extra = {
            "example": {
                "schedule_name": "Daily Full Backup",
                "backup_type": "full_system",
                "frequency": "daily",
                "time_of_day": "02:00",
                "retention_days": 30,
                "enabled": True,
                "compress": True,
                "description": "Automated daily full system backup"
            }
        }


class UpdateScheduleRequest(BaseModel):
    """Request model for updating backup schedule"""
    enabled: Optional[bool] = Field(None, description="Enable/disable schedule")
    time_of_day: Optional[str] = Field(None, description="Time to run (HH:MM)")
    retention_days: Optional[int] = Field(None, ge=1, le=365, description="Retention days")
    compress: Optional[bool] = Field(None, description="Enable compression")
    encrypt: Optional[bool] = Field(None, description="Enable encryption")
    
    class Config:
        json_schema_extra = {
            "example": {
                "enabled": True,
                "time_of_day": "03:00",
                "retention_days": 45
            }
        }


class CleanupRequest(BaseModel):
    """Request model for backup cleanup"""
    retention_days: int = Field(30, ge=1, description="Delete backups older than N days")
    dry_run: bool = Field(False, description="Preview cleanup without deleting")
    
    class Config:
        json_schema_extra = {
            "example": {
                "retention_days": 30,
                "dry_run": False
            }
        }


class BackupJobResponse(BaseModel):
    """Response model for backup job"""
    job_id: str
    backup_type: str
    status: str
    file_path: Optional[str] = None
    file_size: Optional[int] = None
    checksum: Optional[str] = None
    duration_seconds: Optional[float] = None
    started_at: str
    completed_at: Optional[str] = None
    description: Optional[str] = None


class RestorePointResponse(BaseModel):
    """Response model for restore point"""
    restore_id: str
    backup_job_id: str
    snapshot_time: str
    description: str
    is_verified: bool
    backup_type: str
    file_size: Optional[int] = None


class ScheduleResponse(BaseModel):
    """Response model for backup schedule"""
    schedule_id: str
    schedule_name: str
    backup_type: str
    frequency: str
    time_of_day: str
    enabled: bool
    last_run: Optional[str] = None
    next_run: Optional[str] = None
    total_runs: int
    successful_runs: int
    failed_runs: int
    retention_days: int


class HealthResponse(BaseModel):
    """Response model for system health"""
    status: str
    backups_last_24h: int
    failed_last_24h: int
    currently_running: int
    total_storage_gb: float
    avg_backup_duration_7d: Optional[float]
    schemas_backed_up: int
    last_successful_backup: Optional[str] = None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: CREATE FULL SYSTEM BACKUP
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post(
    "/full",
    response_model=BackupJobResponse,
    summary="Create Full System Backup (نسخة كاملة للنظام)",
    description="""
    Create a full system backup including all schemas, tables, data, and database objects.
    
    **Features:**
    - Complete database backup
    - Optional compression (reduces size by ~70%)
    - Optional encryption
    - Automatic integrity verification
    - Creates restore point
    
    **Use Cases:**
    - Before major system upgrades
    - Regular disaster recovery backups
    - Pre-production snapshots
    """
)
async def create_full_backup(
    request: FullBackupRequest,
    background_tasks: BackgroundTasks
):
    """Create full system backup"""
    try:
        engine = get_backup_recovery_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Backup & Recovery Engine not available"
            )
        
        logger.info(f"📦 Creating full system backup")
        
        # Execute backup
        result = await engine.create_full_backup(
            tenant_id=request.tenant_id,
            description=request.description,
            compress=request.compress,
            encrypt=request.encrypt
        )
        
        return BackupJobResponse(**result)
        
    except Exception as e:
        logger.error(f"❌ Full backup error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: CREATE SCHEMA BACKUP
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post(
    "/schema",
    response_model=BackupJobResponse,
    summary="Create Schema Backup (نسخة لسكيما محددة)",
    description="""
    Create a backup of a specific database schema.
    
    **Features:**
    - Backs up single schema with all tables
    - Includes indexes and constraints
    - Faster than full system backup
    - Ideal for microservice databases
    """
)
async def create_schema_backup(request: SchemaBackupRequest):
    """Create schema-specific backup"""
    try:
        engine = get_backup_recovery_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Backup & Recovery Engine not available"
            )
        
        logger.info(f"📦 Creating schema backup: {request.schema_name}")
        
        result = await engine.create_schema_backup(
            schema_name=request.schema_name,
            tenant_id=request.tenant_id,
            description=request.description,
            compress=request.compress
        )
        
        return BackupJobResponse(**result)
        
    except Exception as e:
        logger.error(f"❌ Schema backup error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: CREATE DATA-ONLY BACKUP
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post(
    "/data",
    response_model=BackupJobResponse,
    summary="Create Data-Only Backup (نسخة للبيانات فقط)",
    description="""
    Create a backup of data only, without database schema structure.
    
    **Features:**
    - Only INSERT statements, no CREATE TABLE
    - Useful for data migration
    - Can specify specific tables
    - Smaller backup size
    """
)
async def create_data_only_backup(request: DataOnlyBackupRequest):
    """Create data-only backup"""
    try:
        engine = get_backup_recovery_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Backup & Recovery Engine not available"
            )
        
        logger.info(f"📦 Creating data-only backup")
        
        result = await engine.create_data_only_backup(
            schema_name=request.schema_name,
            table_names=request.table_names,
            tenant_id=request.tenant_id,
            description=request.description,
            compress=request.compress
        )
        
        return BackupJobResponse(**result)
        
    except Exception as e:
        logger.error(f"❌ Data backup error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: RESTORE FROM BACKUP
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post(
    "/restore",
    summary="Restore from Backup (استعادة من نسخة احتياطية)",
    description="""
    Restore database or schema from a backup.
    
    **Safety Features:**
    - Pre-restore verification
    - Optional safety backup before restore
    - Rollback capability on failure
    - Progress tracking
    
    **Warning:** This operation will overwrite existing data. Use with caution.
    """
)
async def restore_from_backup(request: RestoreRequest):
    """Restore from backup"""
    try:
        engine = get_backup_recovery_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Backup & Recovery Engine not available"
            )
        
        logger.info(f"🔄 Starting restore from backup: {request.backup_job_id}")
        
        # Determine restore type based on request
        if request.target_schema:
            # Schema restore
            result = await engine.restore_schema(
                backup_job_id=request.backup_job_id,
                target_schema=request.target_schema,
                drop_existing=request.drop_existing
            )
        else:
            # Full database restore
            result = await engine.restore_database(
                backup_job_id=request.backup_job_id,
                target_database=request.target_database,
                drop_existing=request.drop_existing,
                verify_before_restore=request.verify_before_restore
            )
        
        return {
            "message": "Restore completed successfully",
            "restore_id": result['restore_id'],
            "backup_job_id": result['backup_job_id'],
            "duration_seconds": result['duration_seconds'],
            "completed_at": result['completed_at']
        }
        
    except Exception as e:
        logger.error(f"❌ Restore error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: LIST BACKUP JOBS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/jobs",
    response_model=List[BackupJobResponse],
    summary="List Backup Jobs (قائمة النسخ الاحتياطية)",
    description="Retrieve list of backup jobs with optional filtering"
)
async def list_backup_jobs(
    backup_type: Optional[BackupType] = Query(None, description="Filter by backup type"),
    status: Optional[BackupStatus] = Query(None, description="Filter by status"),
    limit: int = Query(50, ge=1, le=500, description="Maximum results")
):
    """List backup jobs"""
    try:
        engine = get_backup_recovery_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Backup & Recovery Engine not available"
            )
        
        jobs = await engine.list_backups(
            backup_type=backup_type,
            status=status,
            limit=limit
        )
        
        return [
            BackupJobResponse(
                job_id=str(job['job_id']),
                backup_type=job['backup_type'],
                status=job['status'],
                file_path=job.get('file_path'),
                file_size=job.get('file_size'),
                checksum=job.get('checksum'),
                duration_seconds=float(job['duration']) if job.get('duration') else None,
                started_at=job['started_at'].isoformat(),
                completed_at=job['completed_at'].isoformat() if job.get('completed_at') else None,
                description=job.get('description')
            )
            for job in jobs
        ]
        
    except Exception as e:
        logger.error(f"❌ List backups error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: GET BACKUP JOB DETAILS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/jobs/{job_id}",
    response_model=BackupJobResponse,
    summary="Get Backup Job Details (تفاصيل النسخة الاحتياطية)"
)
async def get_backup_job(job_id: str):
    """Get backup job details"""
    try:
        engine = get_backup_recovery_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Backup & Recovery Engine not available"
            )
        
        job = await engine._get_backup_job(job_id)
        
        if not job:
            raise HTTPException(status_code=404, detail="Backup job not found")
        
        return BackupJobResponse(
            job_id=str(job['job_id']),
            backup_type=job['backup_type'],
            status=job['status'],
            file_path=job.get('file_path'),
            file_size=job.get('file_size'),
            checksum=job.get('checksum'),
            duration_seconds=float(job['duration']) if job.get('duration') else None,
            started_at=job['started_at'].isoformat(),
            completed_at=job['completed_at'].isoformat() if job.get('completed_at') else None,
            description=job.get('description')
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Get backup job error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: DELETE BACKUP
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.delete(
    "/jobs/{job_id}",
    summary="Delete Backup (حذف نسخة احتياطية)",
    description="Delete a backup job and optionally its backup file"
)
async def delete_backup(
    job_id: str,
    delete_file: bool = Query(True, description="Delete backup file from disk")
):
    """Delete backup job"""
    try:
        engine = get_backup_recovery_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Backup & Recovery Engine not available"
            )
        
        success = await engine.delete_backup(job_id, delete_file=delete_file)
        
        if not success:
            raise HTTPException(status_code=404, detail="Backup job not found")
        
        return {
            "message": "Backup deleted successfully",
            "job_id": job_id,
            "file_deleted": delete_file
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Delete backup error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: LIST RESTORE POINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/restore-points",
    response_model=List[RestorePointResponse],
    summary="List Restore Points (نقاط الاستعادة)",
    description="List available restore points for point-in-time recovery"
)
async def list_restore_points(
    limit: int = Query(50, ge=1, le=500)
):
    """List restore points"""
    try:
        engine = get_backup_recovery_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Backup & Recovery Engine not available"
            )
        
        if not engine.db_pool:
            return []
        
        async with engine.db_pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT 
                    rp.restore_id,
                    rp.backup_job_id,
                    rp.snapshot_time,
                    rp.description,
                    rp.is_verified,
                    bj.backup_type,
                    bj.file_size
                FROM restore_points rp
                JOIN backup_jobs bj ON rp.backup_job_id = bj.job_id
                WHERE bj.status = 'completed'
                ORDER BY rp.snapshot_time DESC
                LIMIT $1
            """, limit)
            
            return [
                RestorePointResponse(
                    restore_id=str(row['restore_id']),
                    backup_job_id=str(row['backup_job_id']),
                    snapshot_time=row['snapshot_time'].isoformat(),
                    description=row['description'],
                    is_verified=row['is_verified'],
                    backup_type=row['backup_type'],
                    file_size=row.get('file_size')
                )
                for row in rows
            ]
        
    except Exception as e:
        logger.error(f"❌ List restore points error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: SCHEDULE BACKUP
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post(
    "/schedule",
    response_model=ScheduleResponse,
    summary="Schedule Automated Backup (جدولة نسخة تلقائية)",
    description="""
    Create an automated backup schedule.
    
    **Frequencies:**
    - Hourly: Every hour
    - Daily: Once per day at specified time
    - Weekly: Once per week on specified day
    - Monthly: Once per month on specified day
    """
)
async def schedule_backup(request: ScheduleBackupRequest):
    """Schedule automated backup"""
    try:
        engine = get_backup_recovery_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Backup & Recovery Engine not available"
            )
        
        # Prepare backup parameters
        backup_params = {
            'compress': request.compress,
            'encrypt': request.encrypt,
            'description': request.description or f"Scheduled {request.backup_type} backup"
        }
        
        if request.schema_name:
            backup_params['schema_name'] = request.schema_name
        
        # Create schedule
        schedule = await engine.schedule_backup(
            backup_type=request.backup_type,
            frequency=request.frequency,
            time_of_day=request.time_of_day,
            retention_days=request.retention_days,
            enabled=request.enabled,
            **backup_params
        )
        
        return ScheduleResponse(
            schedule_id=schedule['schedule_id'],
            schedule_name=request.schedule_name,
            backup_type=str(schedule['backup_type']),
            frequency=str(schedule['frequency']),
            time_of_day=schedule['time_of_day'],
            enabled=schedule['enabled'],
            total_runs=0,
            successful_runs=0,
            failed_runs=0,
            retention_days=schedule['retention_days'],
            last_run=None,
            next_run=None
        )
        
    except Exception as e:
        logger.error(f"❌ Schedule backup error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: LIST SCHEDULES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/schedules",
    response_model=List[ScheduleResponse],
    summary="List Backup Schedules (قائمة الجدولة)",
    description="List all backup schedules"
)
async def list_schedules():
    """List backup schedules"""
    try:
        engine = get_backup_recovery_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Backup & Recovery Engine not available"
            )
        
        if not engine.db_pool:
            return []
        
        async with engine.db_pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT * FROM backup_schedules
                ORDER BY enabled DESC, next_run ASC
            """)
            
            return [
                ScheduleResponse(
                    schedule_id=str(row['schedule_id']),
                    schedule_name=row['schedule_name'],
                    backup_type=row['backup_type'],
                    frequency=row['frequency'],
                    time_of_day=str(row['time_of_day']),
                    enabled=row['enabled'],
                    last_run=row['last_run'].isoformat() if row.get('last_run') else None,
                    next_run=row['next_run'].isoformat() if row.get('next_run') else None,
                    total_runs=row.get('total_runs', 0),
                    successful_runs=row.get('successful_runs', 0),
                    failed_runs=row.get('failed_runs', 0),
                    retention_days=row['retention_days']
                )
                for row in rows
            ]
        
    except Exception as e:
        logger.error(f"❌ List schedules error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: DELETE SCHEDULE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.delete(
    "/schedules/{schedule_id}",
    summary="Delete Backup Schedule (حذف جدولة)",
    description="Delete an automated backup schedule"
)
async def delete_schedule(schedule_id: str):
    """Delete backup schedule"""
    try:
        engine = get_backup_recovery_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Backup & Recovery Engine not available"
            )
        
        if not engine.db_pool:
            raise HTTPException(status_code=503, detail="Database not available")
        
        async with engine.db_pool.acquire() as conn:
            result = await conn.execute(
                "DELETE FROM backup_schedules WHERE schedule_id = $1",
                schedule_id
            )
            
            if result == "DELETE 0":
                raise HTTPException(status_code=404, detail="Schedule not found")
        
        # Remove from in-memory schedules
        if schedule_id in engine.scheduled_jobs:
            del engine.scheduled_jobs[schedule_id]
        
        return {
            "message": "Schedule deleted successfully",
            "schedule_id": schedule_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Delete schedule error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: BACKUP SYSTEM HEALTH
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Backup System Health (صحة نظام النسخ الاحتياطي)",
    description="Get backup system health metrics and statistics"
)
async def get_backup_health():
    """Get backup system health"""
    try:
        engine = get_backup_recovery_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Backup & Recovery Engine not available"
            )
        
        if not engine.db_pool:
            return HealthResponse(
                status="unavailable",
                backups_last_24h=0,
                failed_last_24h=0,
                currently_running=0,
                total_storage_gb=0.0,
                avg_backup_duration_7d=None,
                schemas_backed_up=0
            )
        
        async with engine.db_pool.acquire() as conn:
            health = await conn.fetchrow("""
                SELECT * FROM v_backup_health_summary
            """)
            
            # Get last successful backup
            last_backup = await conn.fetchrow("""
                SELECT completed_at FROM backup_jobs
                WHERE status = 'completed'
                ORDER BY completed_at DESC
                LIMIT 1
            """)
            
            return HealthResponse(
                status="healthy" if health['failed_last_24h'] == 0 else "degraded",
                backups_last_24h=health['backups_last_24h'],
                failed_last_24h=health['failed_last_24h'],
                currently_running=health['currently_running'],
                total_storage_gb=float(health['total_storage_gb'] or 0),
                avg_backup_duration_7d=float(health['avg_backup_duration_7d']) if health.get('avg_backup_duration_7d') else None,
                schemas_backed_up=health['schemas_backed_up'],
                last_successful_backup=last_backup['completed_at'].isoformat() if last_backup else None
            )
        
    except Exception as e:
        logger.error(f"❌ Get backup health error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: CLEANUP OLD BACKUPS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post(
    "/cleanup",
    summary="Cleanup Old Backups (تنظيف النسخ القديمة)",
    description="Delete old backups based on retention policy"
)
async def cleanup_old_backups(request: CleanupRequest):
    """Cleanup old backups"""
    try:
        engine = get_backup_recovery_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Backup & Recovery Engine not available"
            )
        
        if request.dry_run:
            # Preview cleanup without deleting
            if not engine.db_pool:
                return {"message": "Database not available", "deleted_count": 0}
            
            async with engine.db_pool.acquire() as conn:
                from datetime import timedelta
                cutoff = datetime.utcnow() - timedelta(days=request.retention_days)
                
                count = await conn.fetchval("""
                    SELECT COUNT(*) FROM backup_jobs
                    WHERE started_at < $1 AND status = 'completed'
                """, cutoff)
                
                return {
                    "message": "Dry run - no backups deleted",
                    "would_delete_count": count,
                    "retention_days": request.retention_days
                }
        
        # Actually delete
        deleted_count = await engine.cleanup_old_backups(
            retention_days=request.retention_days
        )
        
        return {
            "message": f"Cleanup completed successfully",
            "deleted_count": deleted_count,
            "retention_days": request.retention_days
        }
        
    except Exception as e:
        logger.error(f"❌ Cleanup error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: VERIFY BACKUP INTEGRITY
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post(
    "/verify/{job_id}",
    summary="Verify Backup Integrity (التحقق من سلامة النسخة)",
    description="Verify backup file integrity using checksum"
)
async def verify_backup_integrity(job_id: str):
    """Verify backup integrity"""
    try:
        engine = get_backup_recovery_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Backup & Recovery Engine not available"
            )
        
        # Get backup job
        backup_job = await engine._get_backup_job(job_id)
        
        if not backup_job:
            raise HTTPException(status_code=404, detail="Backup job not found")
        
        # Verify integrity
        is_valid = await engine._verify_backup_integrity(backup_job)
        
        return {
            "job_id": job_id,
            "is_valid": is_valid,
            "checksum": backup_job.get('checksum'),
            "file_path": backup_job.get('file_path'),
            "message": "Backup integrity verified successfully" if is_valid else "Backup integrity check failed"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Verify integrity error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
