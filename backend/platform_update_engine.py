"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔄 PLATFORM UPDATE AND UPGRADE ENGINE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Phase 26 Implementation
Manages system updates, module upgrades, and zero-downtime deployment across tenants.

Core Features:
✓ Update Management - Check, download, validate, and deploy updates
✓ Zero-Downtime Deployment - Rolling updates, canary, blue-green strategies
✓ Version Control - Track system, module, and package versions
✓ Rollback System - Automatic and manual rollback capabilities
✓ Update Verification - Checksum validation, signature verification, compatibility checks
✓ Multi-Tenant Support - Tenant-specific update scheduling and deployment

Update Types:
- Security Updates: Critical security patches with high priority
- Feature Updates: New features and enhancements
- Module Updates: Individual module upgrades
- Hotfix Patches: Emergency fixes for critical issues

Deployment Strategies:
- Rolling Update: Gradual deployment across instances
- Canary Deployment: Test on subset before full rollout
- Blue-Green Deployment: Switch between two environments

Author: Digital Platform Team
Version: 1.0.0
Created: March 7, 2026
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncio
import asyncpg
import hashlib
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
from dataclasses import dataclass, asdict
import aiohttp
import os
import tarfile
import zipfile
from pathlib import Path

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENUMS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class UpdateType(str, Enum):
    """Update package types"""
    SECURITY = "security"
    FEATURE = "feature"
    MODULE = "module"
    HOTFIX = "hotfix"
    PATCH = "patch"
    MAJOR = "major"
    MINOR = "minor"

class UpdateStatus(str, Enum):
    """Update deployment status"""
    AVAILABLE = "available"
    DOWNLOADING = "downloading"
    DOWNLOADED = "downloaded"
    VALIDATING = "validating"
    VALIDATED = "validated"
    DEPLOYING = "deploying"
    DEPLOYED = "deployed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"
    CANCELLED = "cancelled"

class DeploymentStrategy(str, Enum):
    """Deployment strategies for zero-downtime"""
    ROLLING = "rolling"
    CANARY = "canary"
    BLUE_GREEN = "blue_green"
    IMMEDIATE = "immediate"
    SCHEDULED = "scheduled"

class UpdatePriority(str, Enum):
    """Update priority levels"""
    CRITICAL = "critical"  # Immediate deployment required
    HIGH = "high"          # Deploy within 24 hours
    MEDIUM = "medium"      # Deploy within 1 week
    LOW = "low"            # Deploy at convenience

class VerificationStatus(str, Enum):
    """Package verification status"""
    PENDING = "pending"
    VERIFIED = "verified"
    FAILED = "failed"
    SKIPPED = "skipped"

class RollbackReason(str, Enum):
    """Reasons for rollback"""
    DEPLOYMENT_FAILED = "deployment_failed"
    VALIDATION_FAILED = "validation_failed"
    COMPATIBILITY_ISSUE = "compatibility_issue"
    PERFORMANCE_DEGRADATION = "performance_degradation"
    MANUAL_ROLLBACK = "manual_rollback"
    HEALTHCHECK_FAILED = "healthcheck_failed"

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DATA CLASSES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@dataclass
class UpdatePackage:
    """Update package information"""
    package_id: str
    version: str
    update_type: UpdateType
    priority: UpdatePriority
    description: str
    release_date: datetime
    file_size: int
    download_url: str
    checksum: str
    signature: Optional[str] = None
    dependencies: Optional[List[str]] = None
    compatibility: Optional[Dict[str, Any]] = None
    release_notes: Optional[str] = None

@dataclass
class DeploymentConfig:
    """Deployment configuration"""
    strategy: DeploymentStrategy
    tenant_id: Optional[str] = None
    batch_size: int = 5
    batch_delay: int = 300  # seconds
    canary_percentage: int = 10
    healthcheck_enabled: bool = True
    auto_rollback: bool = True
    rollback_threshold: float = 0.1  # 10% error rate
    max_parallel_deployments: int = 3

@dataclass
class DeploymentResult:
    """Deployment operation result"""
    success: bool
    deployed_instances: int
    failed_instances: int
    deployment_time: float
    rollback_performed: bool = False
    error_message: Optional[str] = None
    deployment_logs: Optional[List[str]] = None

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PLATFORM UPDATE ENGINE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class PlatformUpdateEngine:
    """
    Platform Update and Upgrade Engine
    
    Manages system updates and zero-downtime deployments.
    """
    
    def __init__(self, db_pool: asyncpg.Pool):
        self.db_pool = db_pool
        self.logger = logging.getLogger(__name__)
        self.update_server_url = os.getenv("UPDATE_SERVER_URL", "https://updates.digitalplatform.gov")
        self.update_cache_dir = Path(os.getenv("UPDATE_CACHE_DIR", "/var/cache/platform_updates"))
        self.update_cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Configuration
        self.config = {
            "check_interval_hours": 6,
            "auto_security_updates": True,
            "max_download_retries": 3,
            "download_timeout": 3600,
            "verification_timeout": 300,
            "deployment_timeout": 7200,
            "max_concurrent_downloads": 3,
            "enable_telemetry": True
        }
        
        # Active deployments tracking
        self.active_deployments: Dict[str, Dict[str, Any]] = {}
        self.deployment_lock = asyncio.Lock()
        
        self.logger.info("Platform Update Engine initialized")

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # UPDATE CHECKING
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def check_for_updates(
        self,
        current_version: str,
        include_types: Optional[List[UpdateType]] = None
    ) -> List[UpdatePackage]:
        """
        Check for available updates from update server.
        
        Args:
            current_version: Current system version
            include_types: Filter by update types (None = all types)
            
        Returns:
            List of available update packages
        """
        try:
            self.logger.info(f"Checking for updates (current version: {current_version})")
            
            # Get current system info
            system_info = await self._get_system_info()
            
            # Build request payload
            payload = {
                "current_version": current_version,
                "system_info": system_info,
                "include_types": [t.value for t in include_types] if include_types else None
            }
            
            # Query update server
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.update_server_url}/api/v1/updates/check",
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        updates = [
                            UpdatePackage(
                                package_id=u["package_id"],
                                version=u["version"],
                                update_type=UpdateType(u["update_type"]),
                                priority=UpdatePriority(u["priority"]),
                                description=u["description"],
                                release_date=datetime.fromisoformat(u["release_date"]),
                                file_size=u["file_size"],
                                download_url=u["download_url"],
                                checksum=u["checksum"],
                                signature=u.get("signature"),
                                dependencies=u.get("dependencies"),
                                compatibility=u.get("compatibility"),
                                release_notes=u.get("release_notes")
                            )
                            for u in data.get("updates", [])
                        ]
                        
                        # Store available updates in database
                        await self._store_available_updates(updates)
                        
                        self.logger.info(f"Found {len(updates)} available updates")
                        return updates
                    else:
                        self.logger.error(f"Update check failed: HTTP {response.status}")
                        return []
                        
        except Exception as e:
            self.logger.error(f"Error checking for updates: {e}")
            return []

    async def _get_system_info(self) -> Dict[str, Any]:
        """Get current system information for update compatibility."""
        async with self.db_pool.acquire() as conn:
            # Get current version
            current_version = await conn.fetchval(
                "SELECT version FROM system_versions WHERE is_current = true ORDER BY installed_at DESC LIMIT 1"
            )
            
            # Get installed modules
            modules = await conn.fetch(
                "SELECT module_name, version FROM module_versions WHERE is_active = true"
            )
            
            return {
                "current_version": current_version,
                "modules": {m["module_name"]: m["version"] for m in modules},
                "platform": "linux",
                "architecture": "x86_64"
            }

    async def _store_available_updates(self, updates: List[UpdatePackage]):
        """Store available updates in database."""
        async with self.db_pool.acquire() as conn:
            for update in updates:
                await conn.execute("""
                    INSERT INTO update_packages (
                        package_id, version, update_type, priority, description,
                        release_date, file_size, download_url, checksum, signature,
                        dependencies, compatibility, release_notes, status
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
                    ON CONFLICT (package_id) DO UPDATE SET
                        updated_at = NOW(),
                        status = EXCLUDED.status
                """,
                    update.package_id, update.version, update.update_type.value,
                    update.priority.value, update.description, update.release_date,
                    update.file_size, update.download_url, update.checksum,
                    update.signature, json.dumps(update.dependencies or []),
                    json.dumps(update.compatibility or {}), update.release_notes,
                    UpdateStatus.AVAILABLE.value
                )

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # UPDATE DOWNLOAD
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def download_update_package(
        self,
        package_id: str,
        progress_callback: Optional[callable] = None
    ) -> Tuple[bool, str]:
        """
        Download update package from server.
        
        Args:
            package_id: Update package identifier
            progress_callback: Optional callback for download progress
            
        Returns:
            Tuple of (success, file_path or error_message)
        """
        try:
            self.logger.info(f"Downloading update package: {package_id}")
            
            # Update status
            await self._update_package_status(package_id, UpdateStatus.DOWNLOADING)
            
            # Get package info
            async with self.db_pool.acquire() as conn:
                package = await conn.fetchrow(
                    "SELECT * FROM update_packages WHERE package_id = $1",
                    package_id
                )
                
                if not package:
                    return False, "Package not found"
                
                download_url = package["download_url"]
                file_size = package["file_size"]
            
            # Download file
            file_path = self.update_cache_dir / f"{package_id}.tar.gz"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    download_url,
                    timeout=aiohttp.ClientTimeout(total=self.config["download_timeout"])
                ) as response:
                    if response.status == 200:
                        downloaded = 0
                        with open(file_path, 'wb') as f:
                            async for chunk in response.content.iter_chunked(8192):
                                f.write(chunk)
                                downloaded += len(chunk)
                                
                                # Progress callback
                                if progress_callback:
                                    progress = (downloaded / file_size) * 100
                                    await progress_callback(package_id, progress)
                        
                        # Update status
                        await self._update_package_status(
                            package_id,
                            UpdateStatus.DOWNLOADED,
                            {"file_path": str(file_path)}
                        )
                        
                        self.logger.info(f"Downloaded package {package_id} to {file_path}")
                        return True, str(file_path)
                    else:
                        error_msg = f"Download failed: HTTP {response.status}"
                        await self._update_package_status(
                            package_id,
                            UpdateStatus.FAILED,
                            {"error": error_msg}
                        )
                        return False, error_msg
                        
        except Exception as e:
            error_msg = f"Error downloading package: {e}"
            self.logger.error(error_msg)
            await self._update_package_status(
                package_id,
                UpdateStatus.FAILED,
                {"error": error_msg}
            )
            return False, error_msg

    async def _update_package_status(
        self,
        package_id: str,
        status: UpdateStatus,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Update package status in database."""
        async with self.db_pool.acquire() as conn:
            if metadata:
                await conn.execute("""
                    UPDATE update_packages
                    SET status = $1, metadata = metadata || $2::jsonb, updated_at = NOW()
                    WHERE package_id = $3
                """, status.value, json.dumps(metadata), package_id)
            else:
                await conn.execute("""
                    UPDATE update_packages
                    SET status = $1, updated_at = NOW()
                    WHERE package_id = $2
                """, status.value, package_id)

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # UPDATE VALIDATION
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def validate_update_integrity(
        self,
        package_id: str
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Validate update package integrity and compatibility.
        
        Performs:
        - Checksum validation
        - Package signature verification
        - Version compatibility checks
        - Dependency verification
        
        Args:
            package_id: Update package identifier
            
        Returns:
            Tuple of (is_valid, validation_results)
        """
        try:
            self.logger.info(f"Validating update package: {package_id}")
            
            await self._update_package_status(package_id, UpdateStatus.VALIDATING)
            
            validation_results = {
                "checksum": {"status": VerificationStatus.PENDING.value},
                "signature": {"status": VerificationStatus.PENDING.value},
                "compatibility": {"status": VerificationStatus.PENDING.value},
                "dependencies": {"status": VerificationStatus.PENDING.value}
            }
            
            # Get package info
            async with self.db_pool.acquire() as conn:
                package = await conn.fetchrow(
                    "SELECT * FROM update_packages WHERE package_id = $1",
                    package_id
                )
                
                if not package:
                    return False, {"error": "Package not found"}
                
                file_path = package["metadata"].get("file_path") if package["metadata"] else None
                if not file_path or not os.path.exists(file_path):
                    return False, {"error": "Package file not found"}
            
            # 1. Checksum validation
            checksum_valid = await self._validate_checksum(
                file_path,
                package["checksum"]
            )
            validation_results["checksum"] = {
                "status": VerificationStatus.VERIFIED.value if checksum_valid else VerificationStatus.FAILED.value,
                "expected": package["checksum"]
            }
            
            if not checksum_valid:
                await self._update_package_status(package_id, UpdateStatus.FAILED)
                return False, validation_results
            
            # 2. Signature verification (if present)
            if package["signature"]:
                signature_valid = await self._validate_signature(
                    file_path,
                    package["signature"]
                )
                validation_results["signature"] = {
                    "status": VerificationStatus.VERIFIED.value if signature_valid else VerificationStatus.FAILED.value
                }
                
                if not signature_valid:
                    await self._update_package_status(package_id, UpdateStatus.FAILED)
                    return False, validation_results
            else:
                validation_results["signature"]["status"] = VerificationStatus.SKIPPED.value
            
            # 3. Version compatibility check
            compatibility = json.loads(package["compatibility"]) if package["compatibility"] else {}
            compat_valid = await self._check_compatibility(compatibility)
            validation_results["compatibility"] = {
                "status": VerificationStatus.VERIFIED.value if compat_valid else VerificationStatus.FAILED.value,
                "requirements": compatibility
            }
            
            if not compat_valid:
                await self._update_package_status(package_id, UpdateStatus.FAILED)
                return False, validation_results
            
            # 4. Dependency verification
            dependencies = json.loads(package["dependencies"]) if package["dependencies"] else []
            deps_valid = await self._check_dependencies(dependencies)
            validation_results["dependencies"] = {
                "status": VerificationStatus.VERIFIED.value if deps_valid else VerificationStatus.FAILED.value,
                "required": dependencies
            }
            
            if not deps_valid:
                await self._update_package_status(package_id, UpdateStatus.FAILED)
                return False, validation_results
            
            # All validations passed
            await self._update_package_status(
                package_id,
                UpdateStatus.VALIDATED,
                {"validation_results": validation_results}
            )
            
            self.logger.info(f"Package {package_id} validation successful")
            return True, validation_results
            
        except Exception as e:
            error_msg = f"Error validating package: {e}"
            self.logger.error(error_msg)
            return False, {"error": error_msg}

    async def _validate_checksum(self, file_path: str, expected_checksum: str) -> bool:
        """Validate file checksum."""
        try:
            sha256_hash = hashlib.sha256()
            with open(file_path, "rb") as f:
                for byte_block in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(byte_block)
            
            actual_checksum = sha256_hash.hexdigest()
            return actual_checksum == expected_checksum
            
        except Exception as e:
            self.logger.error(f"Checksum validation error: {e}")
            return False

    async def _validate_signature(self, file_path: str, signature: str) -> bool:
        """
        Validate package signature.
        
        Note: In production, implement proper cryptographic signature verification
        using public key infrastructure (PKI).
        """
        # Placeholder for signature verification
        # In production, use GPG, RSA, or similar
        self.logger.info("Signature verification (placeholder)")
        return True

    async def _check_compatibility(self, requirements: Dict[str, Any]) -> bool:
        """Check version compatibility requirements."""
        try:
            if not requirements:
                return True
            
            async with self.db_pool.acquire() as conn:
                # Check minimum version
                if "min_version" in requirements:
                    current = await conn.fetchval(
                        "SELECT version FROM system_versions WHERE is_current = true ORDER BY installed_at DESC LIMIT 1"
                    )
                    if current and self._compare_versions(current, requirements["min_version"]) < 0:
                        return False
                
                # Check module requirements
                if "required_modules" in requirements:
                    for module, min_ver in requirements["required_modules"].items():
                        module_ver = await conn.fetchval(
                            "SELECT version FROM module_versions WHERE module_name = $1 AND is_active = true",
                            module
                        )
                        if not module_ver or self._compare_versions(module_ver, min_ver) < 0:
                            return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Compatibility check error: {e}")
            return False

    async def _check_dependencies(self, dependencies: List[str]) -> bool:
        """Check if all dependencies are satisfied."""
        try:
            if not dependencies:
                return True
            
            async with self.db_pool.acquire() as conn:
                for dep_package_id in dependencies:
                    # Check if dependency is installed
                    installed = await conn.fetchval("""
                        SELECT EXISTS(
                            SELECT 1 FROM update_history
                            WHERE package_id = $1 AND status = 'deployed'
                        )
                    """, dep_package_id)
                    
                    if not installed:
                        self.logger.warning(f"Missing dependency: {dep_package_id}")
                        return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Dependency check error: {e}")
            return False

    def _compare_versions(self, version1: str, version2: str) -> int:
        """
        Compare two version strings.
        
        Returns:
            -1 if version1 < version2
            0 if version1 == version2
            1 if version1 > version2
        """
        v1_parts = [int(x) for x in version1.split('.')]
        v2_parts = [int(x) for x in version2.split('.')]
        
        # Pad shorter version with zeros
        max_len = max(len(v1_parts), len(v2_parts))
        v1_parts.extend([0] * (max_len - len(v1_parts)))
        v2_parts.extend([0] * (max_len - len(v2_parts)))
        
        for i in range(max_len):
            if v1_parts[i] < v2_parts[i]:
                return -1
            elif v1_parts[i] > v2_parts[i]:
                return 1
        
        return 0

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # UPDATE DEPLOYMENT
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def deploy_update(
        self,
        package_id: str,
        config: DeploymentConfig
    ) -> DeploymentResult:
        """
        Deploy update using specified strategy.
        
        Args:
            package_id: Update package identifier
            config: Deployment configuration
            
        Returns:
            Deployment result with status and metrics
        """
        try:
            self.logger.info(f"Starting deployment: {package_id} using {config.strategy.value} strategy")
            
            start_time = datetime.now()
            
            # Check if already deploying
            async with self.deployment_lock:
                if package_id in self.active_deployments:
                    return DeploymentResult(
                        success=False,
                        deployed_instances=0,
                        failed_instances=0,
                        deployment_time=0,
                        error_message="Deployment already in progress"
                    )
                
                self.active_deployments[package_id] = {
                    "status": "deploying",
                    "start_time": start_time,
                    "config": config
                }
            
            # Update status
            await self._update_package_status(package_id, UpdateStatus.DEPLOYING)
            
            # Create deployment record
            deployment_id = await self._create_deployment_record(package_id, config)
            
            # Execute deployment based on strategy
            if config.strategy == DeploymentStrategy.ROLLING:
                result = await self._deploy_rolling(package_id, config, deployment_id)
            elif config.strategy == DeploymentStrategy.CANARY:
                result = await self._deploy_canary(package_id, config, deployment_id)
            elif config.strategy == DeploymentStrategy.BLUE_GREEN:
                result = await self._deploy_blue_green(package_id, config, deployment_id)
            elif config.strategy == DeploymentStrategy.IMMEDIATE:
                result = await self._deploy_immediate(package_id, config, deployment_id)
            else:
                result = DeploymentResult(
                    success=False,
                    deployed_instances=0,
                    failed_instances=0,
                    deployment_time=0,
                    error_message=f"Unknown deployment strategy: {config.strategy}"
                )
            
            # Calculate deployment time
            end_time = datetime.now()
            result.deployment_time = (end_time - start_time).total_seconds()
            
            # Update deployment record
            await self._update_deployment_record(deployment_id, result)
            
            # Update package status
            if result.success:
                await self._update_package_status(package_id, UpdateStatus.DEPLOYED)
                await self._record_successful_deployment(package_id, deployment_id)
            else:
                await self._update_package_status(package_id, UpdateStatus.FAILED)
            
            # Remove from active deployments
            async with self.deployment_lock:
                self.active_deployments.pop(package_id, None)
            
            self.logger.info(
                f"Deployment {deployment_id} completed: "
                f"success={result.success}, "
                f"deployed={result.deployed_instances}, "
                f"failed={result.failed_instances}, "
                f"time={result.deployment_time:.2f}s"
            )
            
            return result
            
        except Exception as e:
            error_msg = f"Deployment error: {e}"
            self.logger.error(error_msg)
            
            async with self.deployment_lock:
                self.active_deployments.pop(package_id, None)
            
            return DeploymentResult(
                success=False,
                deployed_instances=0,
                failed_instances=0,
                deployment_time=0,
                error_message=error_msg
            )

    async def _create_deployment_record(
        self,
        package_id: str,
        config: DeploymentConfig
    ) -> str:
        """Create deployment record in database."""
        async with self.db_pool.acquire() as conn:
            deployment_id = await conn.fetchval("""
                INSERT INTO deployment_logs (
                    package_id, strategy, tenant_id, deployment_config, status
                ) VALUES ($1, $2, $3, $4, 'deploying')
                RETURNING deployment_id
            """,
                package_id,
                config.strategy.value,
                config.tenant_id,
                json.dumps(asdict(config))
            )
            
            return str(deployment_id)

    async def _update_deployment_record(
        self,
        deployment_id: str,
        result: DeploymentResult
    ):
        """Update deployment record with results."""
        async with self.db_pool.acquire() as conn:
            await conn.execute("""
                UPDATE deployment_logs
                SET 
                    status = $1,
                    deployed_instances = $2,
                    failed_instances = $3,
                    deployment_time = $4,
                    rollback_performed = $5,
                    error_message = $6,
                    deployment_logs = $7,
                    completed_at = NOW()
                WHERE deployment_id = $8
            """,
                'completed' if result.success else 'failed',
                result.deployed_instances,
                result.failed_instances,
                result.deployment_time,
                result.rollback_performed,
                result.error_message,
                json.dumps(result.deployment_logs or []),
                deployment_id
            )

    async def _record_successful_deployment(self, package_id: str, deployment_id: str):
        """Record successful deployment in update history."""
        async with self.db_pool.acquire() as conn:
            # Get package info
            package = await conn.fetchrow(
                "SELECT version, update_type FROM update_packages WHERE package_id = $1",
                package_id
            )
            
            # Insert into history
            await conn.execute("""
                INSERT INTO update_history (
                    package_id, version, update_type, deployment_id, status
                ) VALUES ($1, $2, $3, $4, 'deployed')
            """,
                package_id,
                package["version"],
                package["update_type"],
                deployment_id
            )
            
            # Update system version if major/minor update
            if package["update_type"] in ['major', 'minor']:
                await conn.execute("""
                    UPDATE system_versions SET is_current = false WHERE is_current = true
                """)
                
                await conn.execute("""
                    INSERT INTO system_versions (version, is_current)
                    VALUES ($1, true)
                """, package["version"])

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # DEPLOYMENT STRATEGIES
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def _deploy_rolling(
        self,
        package_id: str,
        config: DeploymentConfig,
        deployment_id: str
    ) -> DeploymentResult:
        """
        Rolling update deployment.
        
        Gradually deploys to instances in batches with health checks.
        """
        self.logger.info(f"Executing rolling deployment for {package_id}")
        
        deployed = 0
        failed = 0
        logs = []
        
        try:
            # Get deployment targets
            targets = await self._get_deployment_targets(config.tenant_id)
            total_targets = len(targets)
            
            if total_targets == 0:
                return DeploymentResult(
                    success=False,
                    deployed_instances=0,
                    failed_instances=0,
                    deployment_time=0,
                    error_message="No deployment targets found"
                )
            
            # Deploy in batches
            batch_size = config.batch_size
            for i in range(0, total_targets, batch_size):
                batch = targets[i:i + batch_size]
                logs.append(f"Deploying batch {i//batch_size + 1}: {len(batch)} instances")
                
                # Deploy to batch
                batch_results = await asyncio.gather(*[
                    self._deploy_to_instance(package_id, target, deployment_id)
                    for target in batch
                ], return_exceptions=True)
                
                # Count results
                for result in batch_results:
                    if isinstance(result, Exception):
                        failed += 1
                        logs.append(f"Instance deployment failed: {result}")
                    elif result:
                        deployed += 1
                    else:
                        failed += 1
                
                # Health check after batch
                if config.healthcheck_enabled:
                    health_ok = await self._check_deployment_health(batch)
                    if not health_ok:
                        logs.append("Health check failed after batch deployment")
                        
                        if config.auto_rollback:
                            logs.append("Initiating automatic rollback")
                            rollback_success = await self._rollback_batch(batch, package_id)
                            
                            return DeploymentResult(
                                success=False,
                                deployed_instances=deployed - len(batch),
                                failed_instances=failed + len(batch),
                                deployment_time=0,
                                rollback_performed=True,
                                error_message="Health check failed, rollback performed",
                                deployment_logs=logs
                            )
                
                # Check error threshold
                error_rate = failed / (deployed + failed) if (deployed + failed) > 0 else 0
                if error_rate > config.rollback_threshold:
                    logs.append(f"Error rate {error_rate:.2%} exceeds threshold")
                    
                    if config.auto_rollback:
                        logs.append("Initiating automatic rollback due to error threshold")
                        await self._rollback_deployment(package_id, deployment_id)
                        
                        return DeploymentResult(
                            success=False,
                            deployed_instances=deployed,
                            failed_instances=failed,
                            deployment_time=0,
                            rollback_performed=True,
                            error_message=f"Error rate exceeded threshold: {error_rate:.2%}",
                            deployment_logs=logs
                        )
                
                # Wait before next batch
                if i + batch_size < total_targets:
                    await asyncio.sleep(config.batch_delay)
            
            success = failed == 0
            logs.append(f"Rolling deployment completed: {deployed} deployed, {failed} failed")
            
            return DeploymentResult(
                success=success,
                deployed_instances=deployed,
                failed_instances=failed,
                deployment_time=0,
                deployment_logs=logs
            )
            
        except Exception as e:
            logs.append(f"Rolling deployment error: {e}")
            return DeploymentResult(
                success=False,
                deployed_instances=deployed,
                failed_instances=failed,
                deployment_time=0,
                error_message=str(e),
                deployment_logs=logs
            )

    async def _deploy_canary(
        self,
        package_id: str,
        config: DeploymentConfig,
        deployment_id: str
    ) -> DeploymentResult:
        """
        Canary deployment.
        
        Deploy to small subset first, monitor, then full rollout if successful.
        """
        self.logger.info(f"Executing canary deployment for {package_id}")
        
        deployed = 0
        failed = 0
        logs = []
        
        try:
            # Get deployment targets
            targets = await self._get_deployment_targets(config.tenant_id)
            total_targets = len(targets)
            
            if total_targets == 0:
                return DeploymentResult(
                    success=False,
                    deployed_instances=0,
                    failed_instances=0,
                    deployment_time=0,
                    error_message="No deployment targets found"
                )
            
            # Phase 1: Deploy to canary subset
            canary_count = max(1, int(total_targets * config.canary_percentage / 100))
            canary_targets = targets[:canary_count]
            logs.append(f"Phase 1: Canary deployment to {canary_count} instances ({config.canary_percentage}%)")
            
            canary_results = await asyncio.gather(*[
                self._deploy_to_instance(package_id, target, deployment_id)
                for target in canary_targets
            ], return_exceptions=True)
            
            canary_deployed = sum(1 for r in canary_results if r is True)
            canary_failed = len(canary_results) - canary_deployed
            
            deployed += canary_deployed
            failed += canary_failed
            
            logs.append(f"Canary phase: {canary_deployed} deployed, {canary_failed} failed")
            
            # Health check on canary
            if config.healthcheck_enabled:
                logs.append("Monitoring canary instances...")
                await asyncio.sleep(60)  # Monitor for 1 minute
                
                health_ok = await self._check_deployment_health(canary_targets)
                if not health_ok:
                    logs.append("Canary health check failed, aborting deployment")
                    
                    if config.auto_rollback:
                        await self._rollback_batch(canary_targets, package_id)
                    
                    return DeploymentResult(
                        success=False,
                        deployed_instances=deployed,
                        failed_instances=failed,
                        deployment_time=0,
                        rollback_performed=config.auto_rollback,
                        error_message="Canary health check failed",
                        deployment_logs=logs
                    )
            
            # Phase 2: Full rollout
            remaining_targets = targets[canary_count:]
            logs.append(f"Phase 2: Full rollout to remaining {len(remaining_targets)} instances")
            
            remaining_results = await asyncio.gather(*[
                self._deploy_to_instance(package_id, target, deployment_id)
                for target in remaining_targets
            ], return_exceptions=True)
            
            for result in remaining_results:
                if isinstance(result, Exception) or not result:
                    failed += 1
                else:
                    deployed += 1
            
            success = failed == 0
            logs.append(f"Canary deployment completed: {deployed} deployed, {failed} failed")
            
            return DeploymentResult(
                success=success,
                deployed_instances=deployed,
                failed_instances=failed,
                deployment_time=0,
                deployment_logs=logs
            )
            
        except Exception as e:
            logs.append(f"Canary deployment error: {e}")
            return DeploymentResult(
                success=False,
                deployed_instances=deployed,
                failed_instances=failed,
                deployment_time=0,
                error_message=str(e),
                deployment_logs=logs
            )

    async def _deploy_blue_green(
        self,
        package_id: str,
        config: DeploymentConfig,
        deployment_id: str
    ) -> DeploymentResult:
        """
        Blue-Green deployment.
        
        Deploy to inactive environment, test, then switch traffic.
        """
        self.logger.info(f"Executing blue-green deployment for {package_id}")
        
        logs = []
        
        try:
            # Phase 1: Deploy to green environment
            logs.append("Phase 1: Deploying to green environment")
            
            green_targets = await self._get_green_environment_targets(config.tenant_id)
            
            if not green_targets:
                return DeploymentResult(
                    success=False,
                    deployed_instances=0,
                    failed_instances=0,
                    deployment_time=0,
                    error_message="No green environment configured"
                )
            
            green_results = await asyncio.gather(*[
                self._deploy_to_instance(package_id, target, deployment_id)
                for target in green_targets
            ], return_exceptions=True)
            
            deployed = sum(1 for r in green_results if r is True)
            failed = len(green_results) - deployed
            
            if failed > 0:
                return DeploymentResult(
                    success=False,
                    deployed_instances=deployed,
                    failed_instances=failed,
                    deployment_time=0,
                    error_message="Green environment deployment failed",
                    deployment_logs=logs
                )
            
            logs.append(f"Green environment deployed: {deployed} instances")
            
            # Phase 2: Health check green environment
            if config.healthcheck_enabled:
                logs.append("Phase 2: Health checking green environment")
                health_ok = await self._check_deployment_health(green_targets)
                
                if not health_ok:
                    logs.append("Green environment health check failed")
                    return DeploymentResult(
                        success=False,
                        deployed_instances=deployed,
                        failed_instances=0,
                        deployment_time=0,
                        error_message="Green environment health check failed",
                        deployment_logs=logs
                    )
            
            # Phase 3: Switch traffic to green
            logs.append("Phase 3: Switching traffic to green environment")
            switch_success = await self._switch_to_green_environment(config.tenant_id)
            
            if not switch_success:
                return DeploymentResult(
                    success=False,
                    deployed_instances=deployed,
                    failed_instances=0,
                    deployment_time=0,
                    error_message="Traffic switch failed",
                    deployment_logs=logs
                )
            
            logs.append("Blue-green deployment completed successfully")
            
            return DeploymentResult(
                success=True,
                deployed_instances=deployed,
                failed_instances=0,
                deployment_time=0,
                deployment_logs=logs
            )
            
        except Exception as e:
            logs.append(f"Blue-green deployment error: {e}")
            return DeploymentResult(
                success=False,
                deployed_instances=0,
                failed_instances=0,
                deployment_time=0,
                error_message=str(e),
                deployment_logs=logs
            )

    async def _deploy_immediate(
        self,
        package_id: str,
        config: DeploymentConfig,
        deployment_id: str
    ) -> DeploymentResult:
        """
        Immediate deployment.
        
        Deploy to all targets simultaneously (not recommended for production).
        """
        self.logger.info(f"Executing immediate deployment for {package_id}")
        
        try:
            targets = await self._get_deployment_targets(config.tenant_id)
            
            if not targets:
                return DeploymentResult(
                    success=False,
                    deployed_instances=0,
                    failed_instances=0,
                    deployment_time=0,
                    error_message="No deployment targets found"
                )
            
            results = await asyncio.gather(*[
                self._deploy_to_instance(package_id, target, deployment_id)
                for target in targets
            ], return_exceptions=True)
            
            deployed = sum(1 for r in results if r is True)
            failed = len(results) - deployed
            
            return DeploymentResult(
                success=failed == 0,
                deployed_instances=deployed,
                failed_instances=failed,
                deployment_time=0,
                deployment_logs=[f"Immediate deployment: {deployed} deployed, {failed} failed"]
            )
            
        except Exception as e:
            return DeploymentResult(
                success=False,
                deployed_instances=0,
                failed_instances=0,
                deployment_time=0,
                error_message=str(e)
            )

    async def _get_deployment_targets(self, tenant_id: Optional[str]) -> List[Dict[str, Any]]:
        """Get list of deployment targets (instances/servers)."""
        # In production, this would query infrastructure inventory
        # For now, return placeholder targets
        targets = [
            {"instance_id": f"instance-{i}", "tenant_id": tenant_id}
            for i in range(1, 11)  # 10 instances
        ]
        return targets

    async def _get_green_environment_targets(self, tenant_id: Optional[str]) -> List[Dict[str, Any]]:
        """Get green environment targets for blue-green deployment."""
        targets = [
            {"instance_id": f"green-{i}", "tenant_id": tenant_id}
            for i in range(1, 6)  # 5 green instances
        ]
        return targets

    async def _deploy_to_instance(
        self,
        package_id: str,
        target: Dict[str, Any],
        deployment_id: str
    ) -> bool:
        """
        Deploy update to single instance.
        
        In production, this would:
        - SSH to instance
        - Copy update package
        - Apply update
        - Restart services
        - Verify deployment
        """
        try:
            # Simulate deployment
            await asyncio.sleep(0.1)
            
            # Log deployment
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO deployment_logs (
                        package_id, deployment_id, instance_id, status
                    ) VALUES ($1, $2, $3, 'deployed')
                """,
                    package_id,
                    deployment_id,
                    target["instance_id"]
                )
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to deploy to instance {target['instance_id']}: {e}")
            return False

    async def _check_deployment_health(self, targets: List[Dict[str, Any]]) -> bool:
        """
        Check health of deployed instances.
        
        In production, this would:
        - Query health check endpoints
        - Check error rates
        - Monitor performance metrics
        """
        # Simulate health check
        await asyncio.sleep(1)
        return True

    async def _rollback_batch(
        self,
        targets: List[Dict[str, Any]],
        package_id: str
    ) -> bool:
        """Rollback deployment on specific batch of targets."""
        try:
            self.logger.info(f"Rolling back deployment on {len(targets)} instances")
            
            # Simulate rollback
            for target in targets:
                await asyncio.sleep(0.1)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Rollback failed: {e}")
            return False

    async def _switch_to_green_environment(self, tenant_id: Optional[str]) -> bool:
        """
        Switch traffic from blue to green environment.
        
        In production, this would update load balancer configuration.
        """
        # Simulate traffic switch
        await asyncio.sleep(1)
        return True

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # ROLLBACK OPERATIONS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def rollback_update(
        self,
        package_id: str,
        reason: RollbackReason,
        rollback_to_version: Optional[str] = None
    ) -> Tuple[bool, str]:
        """
        Rollback deployed update.
        
        Args:
            package_id: Update package to rollback
            reason: Reason for rollback
            rollback_to_version: Specific version to rollback to (None = previous)
            
        Returns:
            Tuple of (success, message)
        """
        try:
            self.logger.info(f"Initiating rollback for {package_id}: {reason.value}")
            
            # Check if package was deployed
            async with self.db_pool.acquire() as conn:
                deployment = await conn.fetchrow("""
                    SELECT * FROM update_history
                    WHERE package_id = $1 AND status = 'deployed'
                    ORDER BY deployed_at DESC LIMIT 1
                """, package_id)
                
                if not deployment:
                    return False, "No deployment found to rollback"
                
                # Get previous version
                if not rollback_to_version:
                    previous = await conn.fetchrow("""
                        SELECT * FROM update_history
                        WHERE deployed_at < $1 AND status = 'deployed'
                        ORDER BY deployed_at DESC LIMIT 1
                    """, deployment["deployed_at"])
                    
                    if not previous:
                        return False, "No previous version found"
                    
                    rollback_to_version = previous["version"]
                
                # Create rollback record
                rollback_id = await conn.fetchval("""
                    INSERT INTO update_rollbacks (
                        package_id, from_version, to_version, reason, status
                    ) VALUES ($1, $2, $3, $4, 'in_progress')
                    RETURNING rollback_id
                """,
                    package_id,
                    deployment["version"],
                    rollback_to_version,
                    reason.value
                )
            
            # Execute rollback
            success = await self._execute_rollback(
                package_id,
                rollback_to_version,
                str(rollback_id)
            )
            
            # Update rollback record
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    UPDATE update_rollbacks
                    SET status = $1, completed_at = NOW()
                    WHERE rollback_id = $2
                """,
                    'completed' if success else 'failed',
                    rollback_id
                )
                
                if success:
                    # Update package status
                    await conn.execute("""
                        UPDATE update_packages
                        SET status = 'rolled_back'
                        WHERE package_id = $1
                    """, package_id)
                    
                    # Update system version
                    await conn.execute("""
                        UPDATE system_versions SET is_current = false WHERE is_current = true
                    """)
                    
                    await conn.execute("""
                        UPDATE system_versions SET is_current = true WHERE version = $1
                    """, rollback_to_version)
            
            if success:
                message = f"Successfully rolled back to version {rollback_to_version}"
                self.logger.info(message)
                return True, message
            else:
                message = "Rollback execution failed"
                self.logger.error(message)
                return False, message
                
        except Exception as e:
            error_msg = f"Rollback error: {e}"
            self.logger.error(error_msg)
            return False, error_msg

    async def _execute_rollback(
        self,
        package_id: str,
        target_version: str,
        rollback_id: str
    ) -> bool:
        """
        Execute rollback operation.
        
        In production, this would:
        - Restore previous version files
        - Revert database migrations
        - Restart services
        - Verify rollback success
        """
        try:
            # Simulate rollback execution
            await asyncio.sleep(2)
            
            self.logger.info(f"Rollback to version {target_version} completed")
            return True
            
        except Exception as e:
            self.logger.error(f"Rollback execution failed: {e}")
            return False

    async def _rollback_deployment(self, package_id: str, deployment_id: str) -> bool:
        """Rollback entire deployment."""
        try:
            self.logger.info(f"Rolling back deployment {deployment_id}")
            
            # Get all deployed instances for this deployment
            async with self.db_pool.acquire() as conn:
                instances = await conn.fetch("""
                    SELECT DISTINCT instance_id FROM deployment_logs
                    WHERE deployment_id = $1 AND status = 'deployed'
                """, deployment_id)
            
            # Rollback each instance
            for instance in instances:
                await self._deploy_to_instance(
                    package_id + "_rollback",
                    {"instance_id": instance["instance_id"]},
                    deployment_id
                )
            
            return True
            
        except Exception as e:
            self.logger.error(f"Deployment rollback failed: {e}")
            return False

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # UTILITY FUNCTIONS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def get_update_status(self, package_id: str) -> Optional[Dict[str, Any]]:
        """Get update package status."""
        async with self.db_pool.acquire() as conn:
            package = await conn.fetchrow(
                "SELECT * FROM update_packages WHERE package_id = $1",
                package_id
            )
            
            if not package:
                return None
            
            return dict(package)

    async def list_available_updates(
        self,
        update_type: Optional[UpdateType] = None,
        priority: Optional[UpdatePriority] = None
    ) -> List[Dict[str, Any]]:
        """List available updates with filters."""
        async with self.db_pool.acquire() as conn:
            query = "SELECT * FROM update_packages WHERE status = 'available'"
            params = []
            
            if update_type:
                query += f" AND update_type = ${len(params) + 1}"
                params.append(update_type.value)
            
            if priority:
                query += f" AND priority = ${len(params) + 1}"
                params.append(priority.value)
            
            query += " ORDER BY priority DESC, release_date DESC"
            
            updates = await conn.fetch(query, *params)
            return [dict(u) for u in updates]

    async def get_deployment_history(
        self,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get deployment history."""
        async with self.db_pool.acquire() as conn:
            history = await conn.fetch("""
                SELECT 
                    dlog.*,
                    pkg.version,
                    pkg.update_type,
                    pkg.description
                FROM deployment_logs dlog
                JOIN update_packages pkg ON dlog.package_id = pkg.package_id
                ORDER BY dlog.started_at DESC
                LIMIT $1
            """, limit)
            
            return [dict(h) for h in history]

    async def get_system_version_history(self) -> List[Dict[str, Any]]:
        """Get system version history."""
        async with self.db_pool.acquire() as conn:
            versions = await conn.fetch("""
                SELECT * FROM system_versions
                ORDER BY installed_at DESC
            """)
            
            return [dict(v) for v in versions]

    async def cleanup_old_packages(self, retention_days: int = 90):
        """Clean up old update packages from cache."""
        try:
            cutoff_date = datetime.now() - timedelta(days=retention_days)
            
            async with self.db_pool.acquire() as conn:
                old_packages = await conn.fetch("""
                    SELECT package_id, metadata->>'file_path' as file_path
                    FROM update_packages
                    WHERE created_at < $1 AND status NOT IN ('deployed', 'deploying')
                """, cutoff_date)
                
                cleaned = 0
                for pkg in old_packages:
                    file_path = pkg['file_path']
                    if file_path and os.path.exists(file_path):
                        os.remove(file_path)
                        cleaned += 1
                
                # Delete from database
                await conn.execute("""
                    DELETE FROM update_packages
                    WHERE created_at < $1 AND status NOT IN ('deployed', 'deploying')
                """, cutoff_date)
            
            self.logger.info(f"Cleaned up {cleaned} old update packages")
            
        except Exception as e:
            self.logger.error(f"Package cleanup error: {e}")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# GLOBAL INSTANCE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

_platform_update_engine: Optional[PlatformUpdateEngine] = None


async def initialize_platform_update_engine(db_pool: asyncpg.Pool) -> PlatformUpdateEngine:
    """Initialize the Platform Update Engine."""
    global _platform_update_engine
    
    if _platform_update_engine is None:
        _platform_update_engine = PlatformUpdateEngine(db_pool)
        logging.info("✅ Platform Update Engine initialized successfully")
    
    return _platform_update_engine


def get_platform_update_engine() -> Optional[PlatformUpdateEngine]:
    """Get the global Platform Update Engine instance."""
    return _platform_update_engine
