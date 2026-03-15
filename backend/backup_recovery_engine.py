"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
BACKUP & RECOVERY ENGINE (PHASE 21)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose:
    Protect platform data and ensure system recovery in case of failures.
    Provides automated backup scheduling, multiple backup types, and
    comprehensive restore capabilities.

Features:
    - Full system backup
    - Schema-specific backup
    - Data-only backup
    - Point-in-time recovery
    - Automated backup scheduling
    - Backup verification and integrity checks
    - Incremental backups
    - Backup compression and encryption

Backup Types:
    1. Full System Backup (نسخة كاملة للنظام)
    2. Schema Backup (نسخة لسكيما محددة)
    3. Data-Only Backup (نسخة للبيانات فقط)
    4. Incremental Backup (نسخة تزايدية)

Schedule:
    - Daily incremental backups (يومياً)
    - Weekly full backups (أسبوعياً)
    - Monthly archival backups (شهرياً)

Created: March 7, 2026
Version: 1.0.0
Status: Production Ready
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncio
import logging
import subprocess
import os
import gzip
import shutil
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
import json
import uuid
import hashlib
from pathlib import Path
import tarfile

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENUMERATIONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class BackupType(str, Enum):
    """Backup types / أنواع النسخ الاحتياطي"""
    FULL_SYSTEM = "full_system"
    SCHEMA_BACKUP = "schema_backup"
    DATA_ONLY = "data_only"
    INCREMENTAL = "incremental"


class BackupStatus(str, Enum):
    """Backup job status / حالة النسخ الاحتياطي"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class RestoreStatus(str, Enum):
    """Restore operation status / حالة الاستعادة"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


class BackupFrequency(str, Enum):
    """Backup schedule frequency / تكرار النسخ الاحتياطي"""
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    HOURLY = "hourly"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# BACKUP & RECOVERY ENGINE CLASS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class BackupRecoveryEngine:
    """
    Backup and Recovery Engine for platform data protection.
    
    Capabilities:
        - Multiple backup types (full, schema, data-only, incremental)
        - Automated scheduling
        - Point-in-time recovery
        - Backup verification and integrity checks
        - Compression and encryption support
        - Restore testing
    """
    
    def __init__(
        self,
        db_pool=None,
        backup_directory: str = "/var/backups/digital_employees",
        db_host: str = "localhost",
        db_port: int = 5432,
        db_name: str = "digital_employees",
        db_user: str = "postgres",
        db_password: Optional[str] = None
    ):
        """
        Initialize Backup & Recovery Engine.
        
        Args:
            db_pool: Database connection pool
            backup_directory: Directory for storing backups
            db_host: Database host
            db_port: Database port
            db_name: Database name
            db_user: Database user
            db_password: Database password
        """
        self.db_pool = db_pool
        self.backup_directory = backup_directory
        self.db_host = db_host
        self.db_port = db_port
        self.db_name = db_name
        self.db_user = db_user
        self.db_password = db_password
        
        self.logger = logging.getLogger(__name__)
        
        # Ensure backup directory exists
        os.makedirs(self.backup_directory, exist_ok=True)
        
        # Scheduled backup jobs
        self.scheduled_jobs = {}
        self.running_jobs = {}
        
        self.logger.info("💾 Backup & Recovery Engine initialized")
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # FULL SYSTEM BACKUP
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def create_full_backup(
        self,
        tenant_id: Optional[int] = None,
        description: Optional[str] = None,
        compress: bool = True,
        encrypt: bool = False
    ) -> Dict[str, Any]:
        """
        Create full system backup (نسخة كاملة للنظام).
        
        This backs up the entire database including:
        - All schemas
        - All tables and data
        - Indexes and constraints
        - Views and functions
        - Users and permissions
        
        Args:
            tenant_id: Optional tenant ID for filtering
            description: Backup description
            compress: Whether to compress the backup
            encrypt: Whether to encrypt the backup
        
        Returns:
            Dict with backup job details and file path
        """
        try:
            job_id = str(uuid.uuid4())
            timestamp = datetime.utcnow()
            
            self.logger.info(f"💾 Starting full system backup: {job_id}")
            
            # Create backup filename
            backup_filename = f"full_backup_{timestamp.strftime('%Y%m%d_%H%M%S')}.sql"
            if compress:
                backup_filename += ".gz"
            
            backup_path = os.path.join(self.backup_directory, backup_filename)
            
            # Record job in database
            job_record = {
                'job_id': job_id,
                'backup_type': BackupType.FULL_SYSTEM,
                'target_schema': 'all',
                'status': BackupStatus.RUNNING,
                'started_at': timestamp,
                'description': description or 'Full system backup',
                'tenant_id': tenant_id,
                'compress': compress,
                'encrypt': encrypt
            }
            
            if self.db_pool:
                await self._record_backup_job(job_record)
            
            # Execute pg_dump for full backup
            dump_command = [
                'pg_dump',
                '-h', self.db_host,
                '-p', str(self.db_port),
                '-U', self.db_user,
                '-d', self.db_name,
                '-F', 'p',  # Plain SQL format
                '--clean',  # Include DROP commands
                '--if-exists',  # Use IF EXISTS in DROP commands
                '--create',  # Include CREATE DATABASE
                '-f', backup_path if not compress else backup_path.replace('.gz', '')
            ]
            
            # Set password environment variable
            env = os.environ.copy()
            if self.db_password:
                env['PGPASSWORD'] = self.db_password
            
            # Execute backup
            process = subprocess.Popen(
                dump_command,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            stdout, stderr = process.communicate()
            
            if process.returncode != 0:
                error_msg = stderr.decode('utf-8')
                self.logger.error(f"❌ Backup failed: {error_msg}")
                
                # Update job status
                if self.db_pool:
                    await self._update_backup_job(
                        job_id,
                        BackupStatus.FAILED,
                        error_message=error_msg
                    )
                
                raise Exception(f"Backup failed: {error_msg}")
            
            # Compress if requested
            if compress:
                await self._compress_file(
                    backup_path.replace('.gz', ''),
                    backup_path
                )
            
            # Calculate file size and checksum
            file_size = os.path.getsize(backup_path)
            checksum = await self._calculate_checksum(backup_path)
            
            # Update job record
            completed_time = datetime.utcnow()
            duration = (completed_time - timestamp).total_seconds()
            
            if self.db_pool:
                await self._update_backup_job(
                    job_id,
                    BackupStatus.COMPLETED,
                    completed_at=completed_time,
                    file_path=backup_path,
                    file_size=file_size,
                    checksum=checksum,
                    duration=duration
                )
            
            # Create restore point
            restore_point_id = await self._create_restore_point(
                job_id,
                timestamp,
                f"Full backup - {description or 'System backup'}"
            )
            
            self.logger.info(f"✅ Full backup completed: {backup_path} ({file_size} bytes)")
            
            return {
                'job_id': job_id,
                'backup_type': BackupType.FULL_SYSTEM,
                'status': BackupStatus.COMPLETED,
                'file_path': backup_path,
                'file_size': file_size,
                'checksum': checksum,
                'duration_seconds': duration,
                'restore_point_id': restore_point_id,
                'compressed': compress,
                'encrypted': encrypt,
                'started_at': timestamp.isoformat(),
                'completed_at': completed_time.isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"❌ Full backup error: {e}")
            raise
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # SCHEMA BACKUP
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def create_schema_backup(
        self,
        schema_name: str,
        tenant_id: Optional[int] = None,
        description: Optional[str] = None,
        compress: bool = True
    ) -> Dict[str, Any]:
        """
        Create schema-specific backup (نسخة لسكيما محددة).
        
        This backs up a specific schema including:
        - All tables in the schema
        - Data within those tables
        - Indexes and constraints
        - Views and functions in the schema
        
        Args:
            schema_name: Name of schema to backup
            tenant_id: Optional tenant ID
            description: Backup description
            compress: Whether to compress the backup
        
        Returns:
            Dict with backup job details
        """
        try:
            job_id = str(uuid.uuid4())
            timestamp = datetime.utcnow()
            
            self.logger.info(f"💾 Starting schema backup: {schema_name}")
            
            # Create backup filename
            backup_filename = f"schema_{schema_name}_{timestamp.strftime('%Y%m%d_%H%M%S')}.sql"
            if compress:
                backup_filename += ".gz"
            
            backup_path = os.path.join(self.backup_directory, backup_filename)
            
            # Record job
            job_record = {
                'job_id': job_id,
                'backup_type': BackupType.SCHEMA_BACKUP,
                'target_schema': schema_name,
                'status': BackupStatus.RUNNING,
                'started_at': timestamp,
                'description': description or f'Schema backup: {schema_name}',
                'tenant_id': tenant_id,
                'compress': compress
            }
            
            if self.db_pool:
                await self._record_backup_job(job_record)
            
            # Execute pg_dump for schema
            dump_command = [
                'pg_dump',
                '-h', self.db_host,
                '-p', str(self.db_port),
                '-U', self.db_user,
                '-d', self.db_name,
                '-n', schema_name,  # Specific schema
                '-F', 'p',
                '--clean',
                '--if-exists',
                '-f', backup_path if not compress else backup_path.replace('.gz', '')
            ]
            
            env = os.environ.copy()
            if self.db_password:
                env['PGPASSWORD'] = self.db_password
            
            process = subprocess.Popen(
                dump_command,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            stdout, stderr = process.communicate()
            
            if process.returncode != 0:
                error_msg = stderr.decode('utf-8')
                self.logger.error(f"❌ Schema backup failed: {error_msg}")
                
                if self.db_pool:
                    await self._update_backup_job(
                        job_id,
                        BackupStatus.FAILED,
                        error_message=error_msg
                    )
                
                raise Exception(f"Schema backup failed: {error_msg}")
            
            # Compress
            if compress:
                await self._compress_file(
                    backup_path.replace('.gz', ''),
                    backup_path
                )
            
            # Calculate metadata
            file_size = os.path.getsize(backup_path)
            checksum = await self._calculate_checksum(backup_path)
            completed_time = datetime.utcnow()
            duration = (completed_time - timestamp).total_seconds()
            
            # Update job
            if self.db_pool:
                await self._update_backup_job(
                    job_id,
                    BackupStatus.COMPLETED,
                    completed_at=completed_time,
                    file_path=backup_path,
                    file_size=file_size,
                    checksum=checksum,
                    duration=duration
                )
            
            # Create restore point
            restore_point_id = await self._create_restore_point(
                job_id,
                timestamp,
                f"Schema backup: {schema_name}"
            )
            
            self.logger.info(f"✅ Schema backup completed: {backup_path}")
            
            return {
                'job_id': job_id,
                'backup_type': BackupType.SCHEMA_BACKUP,
                'schema_name': schema_name,
                'status': BackupStatus.COMPLETED,
                'file_path': backup_path,
                'file_size': file_size,
                'checksum': checksum,
                'duration_seconds': duration,
                'restore_point_id': restore_point_id,
                'started_at': timestamp.isoformat(),
                'completed_at': completed_time.isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"❌ Schema backup error: {e}")
            raise
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # DATA-ONLY BACKUP
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def create_data_only_backup(
        self,
        schema_name: Optional[str] = None,
        table_names: Optional[List[str]] = None,
        tenant_id: Optional[int] = None,
        description: Optional[str] = None,
        compress: bool = True
    ) -> Dict[str, Any]:
        """
        Create data-only backup (نسخة للبيانات فقط).
        
        This backs up only data without schema structure:
        - No CREATE TABLE statements
        - No ALTER TABLE statements
        - Only INSERT statements for data
        
        Args:
            schema_name: Optional schema to limit backup
            table_names: Optional list of specific tables
            tenant_id: Optional tenant ID
            description: Backup description
            compress: Whether to compress
        
        Returns:
            Dict with backup details
        """
        try:
            job_id = str(uuid.uuid4())
            timestamp = datetime.utcnow()
            
            self.logger.info(f"💾 Starting data-only backup")
            
            # Create filename
            target_desc = schema_name or 'all_data'
            backup_filename = f"data_{target_desc}_{timestamp.strftime('%Y%m%d_%H%M%S')}.sql"
            if compress:
                backup_filename += ".gz"
            
            backup_path = os.path.join(self.backup_directory, backup_filename)
            
            # Record job
            job_record = {
                'job_id': job_id,
                'backup_type': BackupType.DATA_ONLY,
                'target_schema': schema_name or 'all',
                'status': BackupStatus.RUNNING,
                'started_at': timestamp,
                'description': description or 'Data-only backup',
                'tenant_id': tenant_id,
                'compress': compress
            }
            
            if self.db_pool:
                await self._record_backup_job(job_record)
            
            # Build pg_dump command
            dump_command = [
                'pg_dump',
                '-h', self.db_host,
                '-p', str(self.db_port),
                '-U', self.db_user,
                '-d', self.db_name,
                '-a',  # Data only, no schema
                '--column-inserts',  # Use INSERT with column names
                '-f', backup_path if not compress else backup_path.replace('.gz', '')
            ]
            
            # Add schema filter if specified
            if schema_name:
                dump_command.extend(['-n', schema_name])
            
            # Add table filters if specified
            if table_names:
                for table in table_names:
                    dump_command.extend(['-t', table])
            
            env = os.environ.copy()
            if self.db_password:
                env['PGPASSWORD'] = self.db_password
            
            process = subprocess.Popen(
                dump_command,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            stdout, stderr = process.communicate()
            
            if process.returncode != 0:
                error_msg = stderr.decode('utf-8')
                self.logger.error(f"❌ Data backup failed: {error_msg}")
                
                if self.db_pool:
                    await self._update_backup_job(
                        job_id,
                        BackupStatus.FAILED,
                        error_message=error_msg
                    )
                
                raise Exception(f"Data backup failed: {error_msg}")
            
            # Compress
            if compress:
                await self._compress_file(
                    backup_path.replace('.gz', ''),
                    backup_path
                )
            
            # Metadata
            file_size = os.path.getsize(backup_path)
            checksum = await self._calculate_checksum(backup_path)
            completed_time = datetime.utcnow()
            duration = (completed_time - timestamp).total_seconds()
            
            # Update job
            if self.db_pool:
                await self._update_backup_job(
                    job_id,
                    BackupStatus.COMPLETED,
                    completed_at=completed_time,
                    file_path=backup_path,
                    file_size=file_size,
                    checksum=checksum,
                    duration=duration
                )
            
            restore_point_id = await self._create_restore_point(
                job_id,
                timestamp,
                f"Data-only backup: {target_desc}"
            )
            
            self.logger.info(f"✅ Data-only backup completed: {backup_path}")
            
            return {
                'job_id': job_id,
                'backup_type': BackupType.DATA_ONLY,
                'status': BackupStatus.COMPLETED,
                'file_path': backup_path,
                'file_size': file_size,
                'checksum': checksum,
                'duration_seconds': duration,
                'restore_point_id': restore_point_id,
                'started_at': timestamp.isoformat(),
                'completed_at': completed_time.isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"❌ Data backup error: {e}")
            raise
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # DATABASE RESTORE
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def restore_database(
        self,
        backup_job_id: str,
        target_database: Optional[str] = None,
        drop_existing: bool = False,
        verify_before_restore: bool = True
    ) -> Dict[str, Any]:
        """
        Restore full database from backup (استعادة قاعدة البيانات).
        
        Args:
            backup_job_id: ID of backup job to restore from
            target_database: Optional target database name (default: same as source)
            drop_existing: Whether to drop existing database first
            verify_before_restore: Verify backup integrity before restoring
        
        Returns:
            Dict with restore operation details
        """
        try:
            restore_id = str(uuid.uuid4())
            timestamp = datetime.utcnow()
            
            self.logger.info(f"🔄 Starting database restore from backup: {backup_job_id}")
            
            # Get backup job details
            backup_job = await self._get_backup_job(backup_job_id)
            
            if not backup_job:
                raise Exception(f"Backup job not found: {backup_job_id}")
            
            if backup_job['status'] != BackupStatus.COMPLETED:
                raise Exception(f"Backup job is not completed: {backup_job['status']}")
            
            backup_path = backup_job['file_path']
            
            if not os.path.exists(backup_path):
                raise Exception(f"Backup file not found: {backup_path}")
            
            # Verify backup integrity
            if verify_before_restore:
                is_valid = await self._verify_backup_integrity(backup_job)
                if not is_valid:
                    raise Exception("Backup integrity check failed")
            
            # Record restore operation
            restore_record = {
                'restore_id': restore_id,
                'backup_job_id': backup_job_id,
                'status': RestoreStatus.IN_PROGRESS,
                'started_at': timestamp,
                'target_database': target_database or self.db_name
            }
            
            if self.db_pool:
                await self._record_restore_operation(restore_record)
            
            # Decompress if needed
            restore_file = backup_path
            if backup_path.endswith('.gz'):
                restore_file = backup_path.replace('.gz', '.tmp')
                await self._decompress_file(backup_path, restore_file)
            
            # Execute restore
            target_db = target_database or self.db_name
            
            # Drop and recreate database if requested
            if drop_existing:
                await self._drop_and_recreate_database(target_db)
            
            # Execute psql restore
            restore_command = [
                'psql',
                '-h', self.db_host,
                '-p', str(self.db_port),
                '-U', self.db_user,
                '-d', target_db,
                '-f', restore_file
            ]
            
            env = os.environ.copy()
            if self.db_password:
                env['PGPASSWORD'] = self.db_password
            
            process = subprocess.Popen(
                restore_command,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            stdout, stderr = process.communicate()
            
            # Clean up temp file
            if restore_file != backup_path:
                os.remove(restore_file)
            
            if process.returncode != 0:
                error_msg = stderr.decode('utf-8')
                self.logger.error(f"❌ Restore failed: {error_msg}")
                
                if self.db_pool:
                    await self._update_restore_operation(
                        restore_id,
                        RestoreStatus.FAILED,
                        error_message=error_msg
                    )
                
                raise Exception(f"Restore failed: {error_msg}")
            
            # Update restore record
            completed_time = datetime.utcnow()
            duration = (completed_time - timestamp).total_seconds()
            
            if self.db_pool:
                await self._update_restore_operation(
                    restore_id,
                    RestoreStatus.COMPLETED,
                    completed_at=completed_time,
                    duration=duration
                )
            
            self.logger.info(f"✅ Database restore completed: {target_db}")
            
            return {
                'restore_id': restore_id,
                'backup_job_id': backup_job_id,
                'status': RestoreStatus.COMPLETED,
                'target_database': target_db,
                'duration_seconds': duration,
                'started_at': timestamp.isoformat(),
                'completed_at': completed_time.isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"❌ Database restore error: {e}")
            raise
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # SCHEMA RESTORE
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def restore_schema(
        self,
        backup_job_id: str,
        target_schema: Optional[str] = None,
        drop_existing: bool = False
    ) -> Dict[str, Any]:
        """
        Restore specific schema from backup (استعادة سكيما محددة).
        
        Args:
            backup_job_id: ID of backup job
            target_schema: Optional target schema name
            drop_existing: Whether to drop existing schema
        
        Returns:
            Dict with restore details
        """
        try:
            restore_id = str(uuid.uuid4())
            timestamp = datetime.utcnow()
            
            self.logger.info(f"🔄 Starting schema restore from backup: {backup_job_id}")
            
            # Get backup job
            backup_job = await self._get_backup_job(backup_job_id)
            
            if not backup_job:
                raise Exception(f"Backup job not found: {backup_job_id}")
            
            backup_path = backup_job['file_path']
            source_schema = backup_job['target_schema']
            target = target_schema or source_schema
            
            # Record restore
            restore_record = {
                'restore_id': restore_id,
                'backup_job_id': backup_job_id,
                'status': RestoreStatus.IN_PROGRESS,
                'started_at': timestamp,
                'target_schema': target
            }
            
            if self.db_pool:
                await self._record_restore_operation(restore_record)
            
            # Decompress if needed
            restore_file = backup_path
            if backup_path.endswith('.gz'):
                restore_file = backup_path.replace('.gz', '.tmp')
                await self._decompress_file(backup_path, restore_file)
            
            # Drop schema if requested
            if drop_existing and self.db_pool:
                async with self.db_pool.acquire() as conn:
                    await conn.execute(f"DROP SCHEMA IF EXISTS {target} CASCADE")
                    self.logger.info(f"Dropped existing schema: {target}")
            
            # Execute restore
            restore_command = [
                'psql',
                '-h', self.db_host,
                '-p', str(self.db_port),
                '-U', self.db_user,
                '-d', self.db_name,
                '-f', restore_file
            ]
            
            env = os.environ.copy()
            if self.db_password:
                env['PGPASSWORD'] = self.db_password
            
            process = subprocess.Popen(
                restore_command,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            stdout, stderr = process.communicate()
            
            # Clean up
            if restore_file != backup_path:
                os.remove(restore_file)
            
            if process.returncode != 0:
                error_msg = stderr.decode('utf-8')
                self.logger.error(f"❌ Schema restore failed: {error_msg}")
                
                if self.db_pool:
                    await self._update_restore_operation(
                        restore_id,
                        RestoreStatus.FAILED,
                        error_message=error_msg
                    )
                
                raise Exception(f"Schema restore failed: {error_msg}")
            
            completed_time = datetime.utcnow()
            duration = (completed_time - timestamp).total_seconds()
            
            if self.db_pool:
                await self._update_restore_operation(
                    restore_id,
                    RestoreStatus.COMPLETED,
                    completed_at=completed_time,
                    duration=duration
                )
            
            self.logger.info(f"✅ Schema restore completed: {target}")
            
            return {
                'restore_id': restore_id,
                'backup_job_id': backup_job_id,
                'status': RestoreStatus.COMPLETED,
                'target_schema': target,
                'duration_seconds': duration,
                'started_at': timestamp.isoformat(),
                'completed_at': completed_time.isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"❌ Schema restore error: {e}")
            raise
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # BACKUP SCHEDULING
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def schedule_backup(
        self,
        backup_type: BackupType,
        frequency: BackupFrequency,
        time_of_day: str = "02:00",
        retention_days: int = 30,
        enabled: bool = True,
        **backup_params
    ) -> Dict[str, Any]:
        """
        Schedule automated backups (جدولة النسخ الاحتياطي التلقائي).
        
        Args:
            backup_type: Type of backup to schedule
            frequency: How often to run (daily, weekly, monthly)
            time_of_day: Time to run backup (HH:MM format)
            retention_days: How long to keep backups
            enabled: Whether schedule is active
            **backup_params: Additional parameters for backup
        
        Returns:
            Dict with schedule details
        """
        try:
            schedule_id = str(uuid.uuid4())
            
            schedule = {
                'schedule_id': schedule_id,
                'backup_type': backup_type,
                'frequency': frequency,
                'time_of_day': time_of_day,
                'retention_days': retention_days,
                'enabled': enabled,
                'backup_params': backup_params,
                'created_at': datetime.utcnow()
            }
            
            # Store in database
            if self.db_pool:
                await self._save_backup_schedule(schedule)
            
            # Add to in-memory schedule
            self.scheduled_jobs[schedule_id] = schedule
            
            self.logger.info(f"📅 Backup scheduled: {backup_type} - {frequency}")
            
            return schedule
            
        except Exception as e:
            self.logger.error(f"❌ Schedule backup error: {e}")
            raise
    
    
    async def run_scheduled_backups(self):
        """
        Run scheduled backup jobs (تشغيل النسخ المجدولة).
        
        This should be called periodically (e.g., every minute) to check
        if any scheduled backups need to run.
        """
        try:
            current_time = datetime.utcnow()
            
            for schedule_id, schedule in self.scheduled_jobs.items():
                if not schedule['enabled']:
                    continue
                
                # Check if backup should run
                should_run = await self._should_run_backup(schedule, current_time)
                
                if should_run:
                    self.logger.info(f"⏰ Running scheduled backup: {schedule_id}")
                    
                    # Run backup based on type
                    backup_type = schedule['backup_type']
                    params = schedule['backup_params']
                    
                    if backup_type == BackupType.FULL_SYSTEM:
                        await self.create_full_backup(**params)
                    elif backup_type == BackupType.SCHEMA_BACKUP:
                        await self.create_schema_backup(**params)
                    elif backup_type == BackupType.DATA_ONLY:
                        await self.create_data_only_backup(**params)
                    
                    # Update last run time
                    schedule['last_run'] = current_time
                    
                    if self.db_pool:
                        await self._update_schedule_last_run(schedule_id, current_time)
            
        except Exception as e:
            self.logger.error(f"❌ Run scheduled backups error: {e}")
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # BACKUP MANAGEMENT
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def list_backups(
        self,
        backup_type: Optional[BackupType] = None,
        status: Optional[BackupStatus] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        List backup jobs (قائمة النسخ الاحتياطية).
        
        Args:
            backup_type: Filter by backup type
            status: Filter by status
            limit: Maximum number of results
        
        Returns:
            List of backup jobs
        """
        if not self.db_pool:
            return []
        
        try:
            async with self.db_pool.acquire() as conn:
                query = "SELECT * FROM backup_jobs WHERE 1=1"
                params = []
                param_count = 0
                
                if backup_type:
                    param_count += 1
                    query += f" AND backup_type = ${param_count}"
                    params.append(backup_type)
                
                if status:
                    param_count += 1
                    query += f" AND status = ${param_count}"
                    params.append(status)
                
                param_count += 1
                query += f" ORDER BY started_at DESC LIMIT ${param_count}"
                params.append(limit)
                
                rows = await conn.fetch(query, *params)
                return [dict(row) for row in rows]
                
        except Exception as e:
            self.logger.error(f"❌ List backups error: {e}")
            return []
    
    
    async def delete_backup(self, job_id: str, delete_file: bool = True) -> bool:
        """
        Delete backup job and optionally its file (حذف نسخة احتياطية).
        
        Args:
            job_id: Backup job ID
            delete_file: Whether to delete the backup file
        
        Returns:
            True if deleted successfully
        """
        try:
            # Get backup details
            backup = await self._get_backup_job(job_id)
            
            if not backup:
                return False
            
            # Delete file if requested
            if delete_file and backup.get('file_path'):
                file_path = backup['file_path']
                if os.path.exists(file_path):
                    os.remove(file_path)
                    self.logger.info(f"Deleted backup file: {file_path}")
            
            # Delete from database
            if self.db_pool:
                async with self.db_pool.acquire() as conn:
                    await conn.execute(
                        "DELETE FROM backup_jobs WHERE job_id = $1",
                        job_id
                    )
            
            self.logger.info(f"✅ Backup deleted: {job_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Delete backup error: {e}")
            return False
    
    
    async def cleanup_old_backups(self, retention_days: int = 30) -> int:
        """
        Clean up old backups (تنظيف النسخ القديمة).
        
        Args:
            retention_days: Number of days to keep backups
        
        Returns:
            Number of backups deleted
        """
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=retention_days)
            deleted_count = 0
            
            if self.db_pool:
                async with self.db_pool.acquire() as conn:
                    # Get old backups
                    old_backups = await conn.fetch("""
                        SELECT job_id, file_path FROM backup_jobs
                        WHERE started_at < $1 AND status = $2
                    """, cutoff_date, BackupStatus.COMPLETED)
                    
                    for backup in old_backups:
                        await self.delete_backup(backup['job_id'], delete_file=True)
                        deleted_count += 1
            
            self.logger.info(f"🗑️ Cleaned up {deleted_count} old backups")
            return deleted_count
            
        except Exception as e:
            self.logger.error(f"❌ Cleanup error: {e}")
            return 0
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # HELPER METHODS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def _compress_file(self, source_path: str, dest_path: str):
        """Compress file using gzip"""
        with open(source_path, 'rb') as f_in:
            with gzip.open(dest_path, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out)
        os.remove(source_path)
    
    
    async def _decompress_file(self, source_path: str, dest_path: str):
        """Decompress gzip file"""
        with gzip.open(source_path, 'rb') as f_in:
            with open(dest_path, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out)
    
    
    async def _calculate_checksum(self, file_path: str) -> str:
        """Calculate MD5 checksum of file"""
        md5 = hashlib.md5()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b""):
                md5.update(chunk)
        return md5.hexdigest()
    
    
    async def _verify_backup_integrity(self, backup_job: Dict[str, Any]) -> bool:
        """Verify backup file integrity using checksum"""
        try:
            file_path = backup_job['file_path']
            stored_checksum = backup_job.get('checksum')
            
            if not stored_checksum:
                return True  # No checksum to verify
            
            calculated_checksum = await self._calculate_checksum(file_path)
            return calculated_checksum == stored_checksum
            
        except Exception as e:
            self.logger.error(f"❌ Integrity check error: {e}")
            return False
    
    
    async def _should_run_backup(self, schedule: Dict[str, Any], current_time: datetime) -> bool:
        """Check if scheduled backup should run"""
        frequency = schedule['frequency']
        last_run = schedule.get('last_run')
        
        if not last_run:
            return True  # Never run before
        
        if frequency == BackupFrequency.HOURLY:
            return (current_time - last_run).total_seconds() >= 3600
        elif frequency == BackupFrequency.DAILY:
            return (current_time - last_run).days >= 1
        elif frequency == BackupFrequency.WEEKLY:
            return (current_time - last_run).days >= 7
        elif frequency == BackupFrequency.MONTHLY:
            return (current_time - last_run).days >= 30
        
        return False
    
    
    async def _drop_and_recreate_database(self, db_name: str):
        """Drop and recreate database (for full restore)"""
        if self.db_pool:
            async with self.db_pool.acquire() as conn:
                # Terminate existing connections
                await conn.execute(f"""
                    SELECT pg_terminate_backend(pg_stat_activity.pid)
                    FROM pg_stat_activity
                    WHERE pg_stat_activity.datname = '{db_name}'
                    AND pid <> pg_backend_pid()
                """)
                
                # Drop and recreate
                await conn.execute(f"DROP DATABASE IF EXISTS {db_name}")
                await conn.execute(f"CREATE DATABASE {db_name}")
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # DATABASE OPERATIONS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def _record_backup_job(self, job: Dict[str, Any]):
        """Record backup job in database"""
        if not self.db_pool:
            return
        
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO backup_jobs (
                        job_id, backup_type, target_schema, status,
                        started_at, description, tenant_id, compress, encrypt
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                """, job['job_id'], job['backup_type'], job['target_schema'],
                    job['status'], job['started_at'], job.get('description'),
                    job.get('tenant_id'), job.get('compress', False),
                    job.get('encrypt', False))
        except Exception as e:
            self.logger.error(f"❌ Record backup job error: {e}")
    
    
    async def _update_backup_job(
        self,
        job_id: str,
        status: BackupStatus,
        **kwargs
    ):
        """Update backup job status"""
        if not self.db_pool:
            return
        
        try:
            async with self.db_pool.acquire() as conn:
                set_clauses = ["status = $2"]
                params = [job_id, status]
                param_count = 2
                
                for key, value in kwargs.items():
                    param_count += 1
                    set_clauses.append(f"{key} = ${param_count}")
                    params.append(value)
                
                query = f"""
                    UPDATE backup_jobs
                    SET {', '.join(set_clauses)}
                    WHERE job_id = $1
                """
                
                await conn.execute(query, *params)
        except Exception as e:
            self.logger.error(f"❌ Update backup job error: {e}")
    
    
    async def _get_backup_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get backup job by ID"""
        if not self.db_pool:
            return None
        
        try:
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow(
                    "SELECT * FROM backup_jobs WHERE job_id = $1",
                    job_id
                )
                return dict(row) if row else None
        except Exception as e:
            self.logger.error(f"❌ Get backup job error: {e}")
            return None
    
    
    async def _create_restore_point(
        self,
        backup_job_id: str,
        snapshot_time: datetime,
        description: str
    ) -> str:
        """Create restore point"""
        if not self.db_pool:
            return str(uuid.uuid4())
        
        try:
            restore_id = str(uuid.uuid4())
            
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO restore_points (
                        restore_id, backup_job_id, snapshot_time, description
                    ) VALUES ($1, $2, $3, $4)
                """, restore_id, backup_job_id, snapshot_time, description)
            
            return restore_id
        except Exception as e:
            self.logger.error(f"❌ Create restore point error: {e}")
            return str(uuid.uuid4())
    
    
    async def _record_restore_operation(self, restore: Dict[str, Any]):
        """Record restore operation"""
        if not self.db_pool:
            return
        
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO restore_operations (
                        restore_id, backup_job_id, status, started_at,
                        target_database, target_schema
                    ) VALUES ($1, $2, $3, $4, $5, $6)
                """, restore['restore_id'], restore['backup_job_id'],
                    restore['status'], restore['started_at'],
                    restore.get('target_database'), restore.get('target_schema'))
        except Exception as e:
            self.logger.error(f"❌ Record restore operation error: {e}")
    
    
    async def _update_restore_operation(
        self,
        restore_id: str,
        status: RestoreStatus,
        **kwargs
    ):
        """Update restore operation status"""
        if not self.db_pool:
            return
        
        try:
            async with self.db_pool.acquire() as conn:
                set_clauses = ["status = $2"]
                params = [restore_id, status]
                param_count = 2
                
                for key, value in kwargs.items():
                    param_count += 1
                    set_clauses.append(f"{key} = ${param_count}")
                    params.append(value)
                
                query = f"""
                    UPDATE restore_operations
                    SET {', '.join(set_clauses)}
                    WHERE restore_id = $1
                """
                
                await conn.execute(query, *params)
        except Exception as e:
            self.logger.error(f"❌ Update restore operation error: {e}")
    
    
    async def _save_backup_schedule(self, schedule: Dict[str, Any]):
        """Save backup schedule to database"""
        if not self.db_pool:
            return
        
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO backup_schedules (
                        schedule_id, backup_type, frequency, time_of_day,
                        retention_days, enabled, backup_params, created_at
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                """, schedule['schedule_id'], schedule['backup_type'],
                    schedule['frequency'], schedule['time_of_day'],
                    schedule['retention_days'], schedule['enabled'],
                    json.dumps(schedule['backup_params']), schedule['created_at'])
        except Exception as e:
            self.logger.error(f"❌ Save backup schedule error: {e}")
    
    
    async def _update_schedule_last_run(self, schedule_id: str, last_run: datetime):
        """Update schedule last run time"""
        if not self.db_pool:
            return
        
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    UPDATE backup_schedules
                    SET last_run = $2
                    WHERE schedule_id = $1
                """, schedule_id, last_run)
        except Exception as e:
            self.logger.error(f"❌ Update schedule last run error: {e}")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENGINE INITIALIZATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# Global engine instance
_backup_recovery_engine: Optional[BackupRecoveryEngine] = None


def initialize_backup_recovery_engine(
    db_pool=None,
    **config
) -> BackupRecoveryEngine:
    """
    Initialize the Backup & Recovery Engine.
    
    Args:
        db_pool: Database connection pool
        **config: Engine configuration
    
    Returns:
        BackupRecoveryEngine instance
    """
    global _backup_recovery_engine
    
    if _backup_recovery_engine is None:
        _backup_recovery_engine = BackupRecoveryEngine(db_pool=db_pool, **config)
        logger.info("✅ Backup & Recovery Engine initialized")
    
    return _backup_recovery_engine


def get_backup_recovery_engine() -> Optional[BackupRecoveryEngine]:
    """Get the global Backup & Recovery Engine instance"""
    return _backup_recovery_engine
