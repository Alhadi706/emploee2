"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔄 PLATFORM UPDATE AND UPGRADE ENGINE - REST API
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Phase 26: Platform Update Management REST API
Endpoints for checking, downloading, deploying, and rolling back system updates.

API Routes:
- GET    /api/v1/system/updates          - List available updates
- POST   /api/v1/system/updates/check    - Check for new updates
- POST   /api/v1/system/updates/install  - Install update package
- POST   /api/v1/system/updates/rollback - Rollback deployed update
- GET    /api/v1/system/updates/{id}     - Get update details
- GET    /api/v1/system/version          - Get current system version
- GET    /api/v1/system/health           - Get system health status
- GET    /api/v1/deployments             - Get deployment history
- GET    /api/v1/deployments/{id}        - Get deployment details
- GET    /api/v1/modules                 - List installed modules

Author: Digital Platform Team
Version: 1.0.0
Created: March 7, 2026
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks, Query
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum
import logging

from platform_update_engine import (
    get_platform_update_engine,
    UpdateType, UpdatePriority, DeploymentStrategy,
    RollbackReason, DeploymentConfig
)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ROUTER CONFIGURATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

router = APIRouter(
    prefix="/api/v1",
    tags=["Platform Update Management"],
    responses={
        404: {"description": "Not found"},
        500: {"description": "Internal server error"}
    }
)

logger = logging.getLogger(__name__)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PYDANTIC MODELS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class CheckUpdatesRequest(BaseModel):
    """Request model for checking updates"""
    current_version: str = Field(..., description="Current system version")
    include_types: Optional[List[str]] = Field(
        None,
        description="Filter by update types (security, feature, module, hotfix, patch)"
    )
    
    @validator('include_types')
    def validate_types(cls, v):
        if v:
            valid_types = [t.value for t in UpdateType]
            for type_val in v:
                if type_val not in valid_types:
                    raise ValueError(f"Invalid update type: {type_val}. Must be one of {valid_types}")
        return v


class InstallUpdateRequest(BaseModel):
    """Request model for installing update"""
    package_id: str = Field(..., description="Update package identifier")
    strategy: str = Field(
        default="rolling",
        description="Deployment strategy (rolling, canary, blue_green, immediate, scheduled)"
    )
    tenant_id: Optional[str] = Field(None, description="Tenant ID for multi-tenant deployments")
    batch_size: int = Field(default=5, ge=1, le=50, description="Batch size for rolling deployments")
    batch_delay: int = Field(default=300, ge=0, le=3600, description="Delay between batches (seconds)")
    canary_percentage: int = Field(default=10, ge=1, le=50, description="Canary deployment percentage")
    auto_rollback: bool = Field(default=True, description="Enable automatic rollback on failures")
    healthcheck_enabled: bool = Field(default=True, description="Enable health checks during deployment")
    
    @validator('strategy')
    def validate_strategy(cls, v):
        valid_strategies = [s.value for s in DeploymentStrategy]
        if v not in valid_strategies:
            raise ValueError(f"Invalid strategy: {v}. Must be one of {valid_strategies}")
        return v


class RollbackUpdateRequest(BaseModel):
    """Request model for rolling back update"""
    package_id: str = Field(..., description="Package ID to rollback")
    reason: str = Field(..., description="Reason for rollback")
    rollback_to_version: Optional[str] = Field(
        None,
        description="Specific version to rollback to (None = previous version)"
    )
    
    @validator('reason')
    def validate_reason(cls, v):
        valid_reasons = [r.value for r in RollbackReason]
        if v not in valid_reasons:
            raise ValueError(f"Invalid reason: {v}. Must be one of {valid_reasons}")
        return v


class DownloadUpdateRequest(BaseModel):
    """Request model for downloading update"""
    package_id: str = Field(..., description="Update package identifier to download")


class ValidateUpdateRequest(BaseModel):
    """Request model for validating update"""
    package_id: str = Field(..., description="Update package identifier to validate")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# UPDATE MANAGEMENT ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/system/updates",
    summary="📦 List Available Updates | قائمة التحديثات المتاحة",
    description="""
    Get list of available system updates filtered by type and priority.
    
    الحصول على قائمة تحديثات النظام المتاحة مع التصفية حسب النوع والأولوية
    
    **Features:**
    - Filter by update type (security, feature, module, hotfix)
    - Filter by priority (critical, high, medium, low)
    - Sorted by priority and release date
    
    **Use Cases:**
    - Update dashboard display
    - Proactive system maintenance
    - Security compliance checking
    """
)
async def list_available_updates(
    update_type: Optional[str] = Query(None, description="Filter by update type"),
    priority: Optional[str] = Query(None, description="Filter by priority"),
):
    """List available updates with optional filters."""
    try:
        engine = get_platform_update_engine()
        if not engine:
            raise HTTPException(status_code=503, detail="Update engine not initialized")
        
        # Convert string parameters to enums
        type_filter = UpdateType(update_type) if update_type else None
        priority_filter = UpdatePriority(priority) if priority else None
        
        updates = await engine.list_available_updates(
            update_type=type_filter,
            priority=priority_filter
        )
        
        return {
            "success": True,
            "updates": updates,
            "total": len(updates),
            "filters": {
                "update_type": update_type,
                "priority": priority
            }
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error listing updates: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list updates: {str(e)}")


@router.post(
    "/system/updates/check",
    summary="🔍 Check For New Updates | التحقق من التحديثات الجديدة",
    description="""
    Check update server for new available updates.
    
    التحقق من خادم التحديثات للحصول على التحديثات الجديدة المتاحة
    
    **Features:**
    - Query remote update server
    - Filter by update types
    - Check compatibility with current system
    - Store available updates in database
    
    **Returns:**
    - List of new available updates
    - Compatibility information
    - Priority levels
    """
)
async def check_for_updates(request: CheckUpdatesRequest):
    """Check for new updates from update server."""
    try:
        engine = get_platform_update_engine()
        if not engine:
            raise HTTPException(status_code=503, detail="Update engine not initialized")
        
        # Convert string types to enums if provided
        include_types = None
        if request.include_types:
            include_types = [UpdateType(t) for t in request.include_types]
        
        updates = await engine.check_for_updates(
            current_version=request.current_version,
            include_types=include_types
        )
        
        # Categorize updates by priority
        critical = [u for u in updates if u.priority == UpdatePriority.CRITICAL]
        high = [u for u in updates if u.priority == UpdatePriority.HIGH]
        medium = [u for u in updates if u.priority == UpdatePriority.MEDIUM]
        low = [u for u in updates if u.priority == UpdatePriority.LOW]
        
        return {
            "success": True,
            "current_version": request.current_version,
            "updates_found": len(updates),
            "updates": [
                {
                    "package_id": u.package_id,
                    "version": u.version,
                    "update_type": u.update_type.value,
                    "priority": u.priority.value,
                    "description": u.description,
                    "release_date": u.release_date.isoformat(),
                    "file_size": u.file_size,
                    "requires_downtime": False,  # Could be from metadata
                    "breaking_changes": False    # Could be from metadata
                }
                for u in updates
            ],
            "summary": {
                "critical": len(critical),
                "high": len(high),
                "medium": len(medium),
                "low": len(low)
            },
            "recommendations": {
                "install_immediately": len(critical) > 0,
                "schedule_maintenance": len(high) > 0
            }
        }
        
    except Exception as e:
        logger.error(f"Error checking for updates: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to check for updates: {str(e)}")


@router.post(
    "/system/updates/download",
    summary="⬇️ Download Update Package | تنزيل حزمة التحديث",
    description="""
    Download update package from server.
    
    تنزيل حزمة التحديث من الخادم
    
    **Process:**
    1. Download package file
    2. Verify file integrity
    3. Store in local cache
    4. Update download status
    
    **Features:**
    - Resume interrupted downloads
    - Progress tracking
    - Checksum verification
    """
)
async def download_update(
    request: DownloadUpdateRequest,
    background_tasks: BackgroundTasks
):
    """Download update package."""
    try:
        engine = get_platform_update_engine()
        if not engine:
            raise HTTPException(status_code=503, detail="Update engine not initialized")
        
        # Check if package exists
        package_status = await engine.get_update_status(request.package_id)
        if not package_status:
            raise HTTPException(status_code=404, detail="Package not found")
        
        # Start download in background
        async def download_task():
            success, result = await engine.download_update_package(request.package_id)
            if success:
                logger.info(f"Package {request.package_id} downloaded successfully: {result}")
            else:
                logger.error(f"Package {request.package_id} download failed: {result}")
        
        background_tasks.add_task(download_task)
        
        return {
            "success": True,
            "message": "Download started",
            "package_id": request.package_id,
            "status": "downloading"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting download: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to start download: {str(e)}")


@router.post(
    "/system/updates/validate",
    summary="✅ Validate Update Package | التحقق من صحة حزمة التحديث",
    description="""
    Validate update package integrity and compatibility.
    
    التحقق من سلامة حزمة التحديث والتوافق
    
    **Validation Steps:**
    1. Checksum verification
    2. Digital signature verification
    3. Version compatibility check
    4. Dependency verification
    
    **Returns:**
    - Validation status
    - Detailed results for each check
    """
)
async def validate_update(request: ValidateUpdateRequest):
    """Validate downloaded update package."""
    try:
        engine = get_platform_update_engine()
        if not engine:
            raise HTTPException(status_code=503, detail="Update engine not initialized")
        
        is_valid, validation_results = await engine.validate_update_integrity(
            request.package_id
        )
        
        return {
            "success": True,
            "package_id": request.package_id,
            "is_valid": is_valid,
            "validation_results": validation_results,
            "can_proceed": is_valid,
            "message": "Package validation successful" if is_valid else "Package validation failed"
        }
        
    except Exception as e:
        logger.error(f"Error validating update: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to validate update: {str(e)}")


@router.post(
    "/system/updates/install",
    summary="🚀 Install Update | تثبيت التحديث",
    description="""
    Install update package using specified deployment strategy.
    
    تثبيت حزمة التحديث باستخدام استراتيجية النشر المحددة
    
    **Deployment Strategies:**
    - **Rolling**: Gradual deployment in batches (zero-downtime)
    - **Canary**: Test on subset before full rollout (safest)
    - **Blue-Green**: Deploy to inactive environment then switch (instant rollback)
    - **Immediate**: Deploy to all instances at once (fastest, risky)
    - **Scheduled**: Schedule deployment for specific time
    
    **Features:**
    - Zero-downtime deployment
    - Automatic health checks
    - Auto-rollback on failures
    - Per-tenant deployment
    
    **Process:**
    1. Validate package
    2. Execute deployment strategy
    3. Monitor deployment health
    4. Automatic rollback if needed
    """
)
async def install_update(
    request: InstallUpdateRequest,
    background_tasks: BackgroundTasks
):
    """Install update package with specified configuration."""
    try:
        engine = get_platform_update_engine()
        if not engine:
            raise HTTPException(status_code=503, detail="Update engine not initialized")
        
        # Validate package exists and is ready
        package_status = await engine.get_update_status(request.package_id)
        if not package_status:
            raise HTTPException(status_code=404, detail="Package not found")
        
        if package_status["status"] not in ["validated", "downloaded"]:
            raise HTTPException(
                status_code=400,
                detail=f"Package not ready for installation. Current status: {package_status['status']}"
            )
        
        # Create deployment configuration
        config = DeploymentConfig(
            strategy=DeploymentStrategy(request.strategy),
            tenant_id=request.tenant_id,
            batch_size=request.batch_size,
            batch_delay=request.batch_delay,
            canary_percentage=request.canary_percentage,
            healthcheck_enabled=request.healthcheck_enabled,
            auto_rollback=request.auto_rollback
        )
        
        # Start deployment in background
        async def deployment_task():
            result = await engine.deploy_update(request.package_id, config)
            if result.success:
                logger.info(
                    f"Deployment completed successfully: "
                    f"{result.deployed_instances} instances deployed"
                )
            else:
                logger.error(
                    f"Deployment failed: {result.error_message}"
                )
        
        background_tasks.add_task(deployment_task)
        
        return {
            "success": True,
            "message": "Deployment started",
            "package_id": request.package_id,
            "strategy": request.strategy,
            "configuration": {
                "batch_size": request.batch_size,
                "batch_delay": request.batch_delay,
                "auto_rollback": request.auto_rollback,
                "healthcheck_enabled": request.healthcheck_enabled
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting installation: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to start installation: {str(e)}")


@router.post(
    "/system/updates/rollback",
    summary="⏮️ Rollback Update | التراجع عن التحديث",
    description="""
    Rollback a deployed update to previous version.
    
    التراجع عن تحديث تم نشره إلى الإصدار السابق
    
    **Rollback Reasons:**
    - deployment_failed: Deployment process failed
    - validation_failed: Post-deployment validation failed
    - compatibility_issue: Compatibility problems detected
    - performance_degradation: Performance issues after update
    - manual_rollback: Manual intervention required
    - healthcheck_failed: Health checks failing
    - user_reported_issues: User-reported problems
    
    **Process:**
    1. Verify rollback eligibility
    2. Identify target version
    3. Execute rollback procedure
    4. Verify system health
    5. Update version tracking
    
    **Features:**
    - Automatic and manual rollback
    - Rollback to specific version
    - Data integrity preservation
    - Service continuity
    """
)
async def rollback_update(request: RollbackUpdateRequest):
    """Rollback deployed update."""
    try:
        engine = get_platform_update_engine()
        if not engine:
            raise HTTPException(status_code=503, detail="Update engine not initialized")
        
        success, message = await engine.rollback_update(
            package_id=request.package_id,
            reason=RollbackReason(request.reason),
            rollback_to_version=request.rollback_to_version
        )
        
        if not success:
            raise HTTPException(status_code=400, detail=message)
        
        return {
            "success": True,
            "message": message,
            "package_id": request.package_id,
            "reason": request.reason,
            "rollback_to_version": request.rollback_to_version
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error rolling back update: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to rollback update: {str(e)}")


@router.get(
    "/system/updates/{package_id}",
    summary="📄 Get Update Details | تفاصيل التحديث",
    description="""
    Get detailed information about specific update package.
    
    الحصول على معلومات تفصيلية حول حزمة تحديث محددة
    
    **Information Includes:**
    - Package metadata
    - Version information
    - Compatibility requirements
    - Download and deployment status
    - Release notes
    """
)
async def get_update_details(package_id: str):
    """Get update package details."""
    try:
        engine = get_platform_update_engine()
        if not engine:
            raise HTTPException(status_code=503, detail="Update engine not initialized")
        
        package = await engine.get_update_status(package_id)
        
        if not package:
            raise HTTPException(status_code=404, detail="Package not found")
        
        return {
            "success": True,
            "package": package
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting update details: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get update details: {str(e)}")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SYSTEM STATUS ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/system/version",
    summary="🏷️ Get System Version | إصدار النظام",
    description="""
    Get current system version and version history.
    
    الحصول على إصدار النظام الحالي وسجل الإصدارات
    
    **Information Includes:**
    - Current active version
    - Version history
    - Installation dates
    - Support status
    """
)
async def get_system_version():
    """Get current system version."""
    try:
        engine = get_platform_update_engine()
        if not engine:
            raise HTTPException(status_code=503, detail="Update engine not initialized")
        
        versions = await engine.get_system_version_history()
        
        current_version = next((v for v in versions if v.get("is_current")), None)
        
        return {
            "success": True,
            "current_version": current_version,
            "version_history": versions[:10]  # Last 10 versions
        }
        
    except Exception as e:
        logger.error(f"Error getting system version: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get system version: {str(e)}")


@router.get(
    "/system/health",
    summary="🏥 System Health Status | حالة صحة النظام",
    description="""
    Get comprehensive system health and update status.
    
    الحصول على حالة صحة النظام الشاملة وحالة التحديث
    
    **Health Indicators:**
    - Current version status
    - Critical updates available
    - Security update status
    - Recent rollback frequency
    - Support status
    - Module health
    
    **Health States:**
    - healthy: System up-to-date, no issues
    - warning: Non-critical updates available
    - critical: Critical updates needed
    - unstable: Frequent rollbacks detected
    """
)
async def get_system_health():
    """Get system health status."""
    try:
        engine = get_platform_update_engine()
        if not engine:
            raise HTTPException(status_code=503, detail="Update engine not initialized")
        
        # Get available updates
        all_updates = await engine.list_available_updates()
        critical_updates = [u for u in all_updates if u.get("priority") == "critical"]
        security_updates = [u for u in all_updates if u.get("update_type") == "security"]
        
        # Get current version
        versions = await engine.get_system_version_history()
        current_version = next((v for v in versions if v.get("is_current")), None)
        
        # Determine health status
        if critical_updates:
            health_status = "critical"
            health_message = f"{len(critical_updates)} critical updates available"
        elif security_updates:
            health_status = "warning"
            health_message = f"{len(security_updates)} security updates available"
        elif all_updates:
            health_status = "info"
            health_message = f"{len(all_updates)} updates available"
        else:
            health_status = "healthy"
            health_message = "System up-to-date"
        
        return {
            "success": True,
            "health_status": health_status,
            "health_message": health_message,
            "current_version": current_version.get("version") if current_version else "unknown",
            "metrics": {
                "total_updates_available": len(all_updates),
                "critical_updates": len(critical_updates),
                "security_updates": len(security_updates),
                "last_update_check": datetime.now().isoformat()
            },
            "recommendations": []
        }
        
    except Exception as e:
        logger.error(f"Error getting system health: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get system health: {str(e)}")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DEPLOYMENT HISTORY ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/deployments",
    summary="📊 Deployment History | سجل عمليات النشر",
    description="""
    Get deployment history with filters.
    
    الحصول على سجل عمليات النشر مع التصفية
    
    **Information Includes:**
    - Deployment status and outcomes
    - Timing and duration
    - Success rates
    - Rollback information
    """
)
async def get_deployment_history(
    limit: int = Query(50, ge=1, le=500, description="Maximum number of records")
):
    """Get deployment history."""
    try:
        engine = get_platform_update_engine()
        if not engine:
            raise HTTPException(status_code=503, detail="Update engine not initialized")
        
        history = await engine.get_deployment_history(limit=limit)
        
        return {
            "success": True,
            "deployments": history,
            "total": len(history)
        }
        
    except Exception as e:
        logger.error(f"Error getting deployment history: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get deployment history: {str(e)}")


@router.get(
    "/deployments/{deployment_id}",
    summary="📝 Deployment Details | تفاصيل عملية النشر",
    description="""
    Get detailed information about specific deployment.
    
    الحصول على معلومات تفصيلية حول عملية نشر محددة
    """
)
async def get_deployment_details(deployment_id: str):
    """Get deployment details."""
    try:
        engine = get_platform_update_engine()
        if not engine:
            raise HTTPException(status_code=503, detail="Update engine not initialized")
        
        # Query deployment logs from database
        async with engine.db_pool.acquire() as conn:
            deployment = await conn.fetchrow("""
                SELECT 
                    dlog.*,
                    pkg.package_name,
                    pkg.version,
                    pkg.description
                FROM deployment_logs dlog
                LEFT JOIN update_packages pkg ON dlog.package_id = pkg.package_id
                WHERE dlog.deployment_id = $1
                LIMIT 1
            """, deployment_id)
            
            if not deployment:
                raise HTTPException(status_code=404, detail="Deployment not found")
            
            # Get all instance logs for this deployment
            instance_logs = await conn.fetch("""
                SELECT * FROM deployment_logs
                WHERE deployment_id = $1
                ORDER BY started_at
            """, deployment_id)
            
            return {
                "success": True,
                "deployment": dict(deployment),
                "instance_logs": [dict(log) for log in instance_logs]
            }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting deployment details: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get deployment details: {str(e)}")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MODULE MANAGEMENT ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/modules",
    summary="🧩 Installed Modules | الوحدات المثبتة",
    description="""
    Get list of installed and active modules.
    
    الحصول على قائمة الوحدات المثبتة والنشطة
    
    **Information Includes:**
    - Module name and version
    - Active status
    - Update availability
    - Dependencies
    """
)
async def list_modules(
    active_only: bool = Query(True, description="Show only active modules")
):
    """List installed modules."""
    try:
        engine = get_platform_update_engine()
        if not engine:
            raise HTTPException(status_code=503, detail="Update engine not initialized")
        
        async with engine.db_pool.acquire() as conn:
            query = "SELECT * FROM module_versions"
            if active_only:
                query += " WHERE is_active = true"
            query += " ORDER BY module_name, installed_at DESC"
            
            modules = await conn.fetch(query)
            
            return {
                "success": True,
                "modules": [dict(m) for m in modules],
                "total": len(modules)
            }
        
    except Exception as e:
        logger.error(f"Error listing modules: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list modules: {str(e)}")


@router.get(
    "/modules/{module_name}",
    summary="🔍 Module Details | تفاصيل الوحدة",
    description="""
    Get detailed information about specific module.
    
    الحصول على معلومات تفصيلية حول وحدة محددة
    """
)
async def get_module_details(module_name: str):
    """Get module details."""
    try:
        engine = get_platform_update_engine()
        if not engine:
            raise HTTPException(status_code=503, detail="Update engine not initialized")
        
        async with engine.db_pool.acquire() as conn:
            module = await conn.fetchrow("""
                SELECT * FROM module_versions
                WHERE module_name = $1 AND is_active = true
                ORDER BY installed_at DESC
                LIMIT 1
            """, module_name)
            
            if not module:
                raise HTTPException(status_code=404, detail="Module not found")
            
            return {
                "success": True,
                "module": dict(module)
            }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting module details: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get module details: {str(e)}")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DASHBOARD ENDPOINT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/updates/dashboard",
    summary="📈 Updates Dashboard | لوحة معلومات التحديثات",
    description="""
    Get comprehensive update management dashboard data.
    
    الحصول على بيانات لوحة معلومات إدارة التحديثات الشاملة
    
    **Dashboard Includes:**
    - Available updates summary
    - Active deployments
    - Success metrics
    - Rollback statistics
    - System health overview
    - Performance metrics
    """
)
async def get_updates_dashboard():
    """Get update management dashboard data."""
    try:
        engine = get_platform_update_engine()
        if not engine:
            raise HTTPException(status_code=503, detail="Update engine not initialized")
        
        async with engine.db_pool.acquire() as conn:
            # Get dashboard metrics from view
            dashboard = await conn.fetchrow("SELECT * FROM v_updates_dashboard")
            
            # Get recent deployments
            recent_deployments = await conn.fetch("""
                SELECT * FROM v_recent_deployments
                LIMIT 10
            """)
            
            # Get success rate stats
            success_stats = await conn.fetch("""
                SELECT * FROM v_deployment_success_rate
                LIMIT 10
            """)
            
            # Get system health
            system_health = await conn.fetchrow("SELECT * FROM v_system_health")
            
            return {
                "success": True,
                "dashboard": dict(dashboard) if dashboard else {},
                "recent_deployments": [dict(d) for d in recent_deployments],
                "success_statistics": [dict(s) for s in success_stats],
                "system_health": dict(system_health) if system_health else {},
                "timestamp": datetime.now().isoformat()
            }
        
    except Exception as e:
        logger.error(f"Error getting dashboard data: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get dashboard data: {str(e)}")
