"""
Tenant Configuration Router
===========================

REST API endpoints for tenant configuration and module management

Endpoints:
- Module Management (7 endpoints)
- Organization Hierarchy (5 endpoints)
- Tenant Configuration (2 endpoints)

Total: 14 REST API endpoints
"""

from fastapi import APIRouter, HTTPException, Query, Body
from pydantic import BaseModel, Field
from typing import Optional, Dict, List, Any
from datetime import datetime
import logging

from tenant_configuration_engine import get_tenant_configuration_engine

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api/v1/tenant", tags=["Tenant Configuration"])


# =====================================================
# REQUEST/RESPONSE MODELS
# =====================================================

class ModuleActivationRequest(BaseModel):
    """Request model for module activation"""
    tenant_id: str = Field(..., description="Tenant identifier")
    module_id: str = Field(..., description="Module identifier to activate")
    activated_by: str = Field(..., description="User activating the module")
    subscription_tier: str = Field(default="standard", description="Subscription tier")
    configuration: Optional[Dict[str, Any]] = Field(default=None, description="Initial configuration")


class ModuleDeactivationRequest(BaseModel):
    """Request model for module deactivation"""
    tenant_id: str = Field(..., description="Tenant identifier")
    module_id: str = Field(..., description="Module identifier to deactivate")
    deactivated_by: str = Field(..., description="User deactivating the module")


class ModuleConfigurationUpdate(BaseModel):
    """Request model for module configuration update"""
    tenant_id: str = Field(..., description="Tenant identifier")
    module_id: str = Field(..., description="Module identifier")
    configuration: Dict[str, Any] = Field(..., description="Module configuration")
    updated_by: str = Field(..., description="User updating configuration")


class DepartmentCreationRequest(BaseModel):
    """Request model for department creation"""
    tenant_id: str = Field(..., description="Tenant identifier")
    department_code: str = Field(..., description="Department code (unique within tenant)")
    department_name: str = Field(..., description="Department name")
    department_name_ar: Optional[str] = Field(default=None, description="Arabic name")
    manager_user_id: Optional[str] = Field(default=None, description="Department manager user ID")
    parent_department_id: Optional[int] = Field(default=None, description="Parent department ID")
    created_by: str = Field(default="system", description="User creating department")


class SectionCreationRequest(BaseModel):
    """Request model for section creation"""
    department_id: int = Field(..., description="Department ID")
    tenant_id: str = Field(..., description="Tenant identifier")
    section_code: str = Field(..., description="Section code (unique within department)")
    section_name: str = Field(..., description="Section name")
    section_name_ar: Optional[str] = Field(default=None, description="Arabic name")
    supervisor_user_id: Optional[str] = Field(default=None, description="Supervisor user ID")
    created_by: str = Field(default="system", description="User creating section")


class UserAssignmentRequest(BaseModel):
    """Request model for user assignment"""
    tenant_id: str = Field(..., description="Tenant identifier")
    user_id: str = Field(..., description="User identifier")
    department_id: int = Field(..., description="Department ID")
    section_id: Optional[int] = Field(default=None, description="Section ID")
    role: str = Field(..., description="Role (tenant_admin, department_manager, section_head, employee)")
    is_primary: bool = Field(default=True, description="Primary assignment")
    assigned_by: str = Field(default="system", description="User making assignment")


class TenantSettingsUpdate(BaseModel):
    """Request model for tenant settings update"""
    tenant_id: str = Field(..., description="Tenant identifier")
    settings: Dict[str, Any] = Field(..., description="Tenant settings")


# =====================================================
# MODULE MANAGEMENT ENDPOINTS
# =====================================================

@router.get("/modules", summary="Get all available modules")
async def get_modules(
    category: Optional[str] = Query(None, description="Filter by category"),
    requires_subscription: Optional[bool] = Query(None, description="Filter by subscription requirement")
):
    """
    Get all available platform modules
    
    Returns list of all modules with metadata:
    - Module details (name, description, version)
    - Subscription requirements
    - Features and capabilities
    - API endpoints provided
    """
    try:
        engine = get_tenant_configuration_engine()
        modules = await engine.get_available_modules(
            category=category,
            requires_subscription=requires_subscription
        )
        
        return {
            'status': 'success',
            'count': len(modules),
            'modules': [m.to_dict() for m in modules]
        }
    except Exception as e:
        logger.error(f"Failed to get modules: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/modules/tenant/{tenant_id}", summary="Get tenant modules with activation status")
async def get_tenant_modules(
    tenant_id: str,
    enabled_only: bool = Query(False, description="Return only enabled modules")
):
    """
    Get modules for specific tenant with activation status
    
    Returns:
    - All modules with enabled/disabled status
    - Subscription status
    - Module configuration
    - Usage statistics
    """
    try:
        engine = get_tenant_configuration_engine()
        modules = await engine.get_tenant_modules(
            tenant_id=tenant_id,
            enabled_only=enabled_only
        )
        
        # Group by category
        by_category = {}
        for module in modules:
            category = module['category']
            if category not in by_category:
                by_category[category] = []
            by_category[category].append(module)
        
        return {
            'status': 'success',
            'tenant_id': tenant_id,
            'total_modules': len(modules),
            'enabled_modules': sum(1 for m in modules if m['enabled']),
            'modules': modules,
            'by_category': by_category
        }
    except Exception as e:
        logger.error(f"Failed to get tenant modules: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/modules/check/{tenant_id}/{module_id}", summary="Check if module is enabled")
async def check_module_enabled(
    tenant_id: str,
    module_id: str
):
    """
    Check if specific module is enabled for tenant
    
    Returns:
    - enabled: boolean
    - module details (if enabled)
    """
    try:
        engine = get_tenant_configuration_engine()
        is_enabled = await engine.is_module_enabled(tenant_id, module_id)
        
        return {
            'status': 'success',
            'tenant_id': tenant_id,
            'module_id': module_id,
            'enabled': is_enabled
        }
    except Exception as e:
        logger.error(f"Failed to check module: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/modules/activate", summary="Activate module for tenant")
async def activate_module(request: ModuleActivationRequest):
    """
    Activate module for tenant
    
    Validates:
    - Module exists
    - Dependencies are satisfied
    - No conflicts with other modules
    
    Returns:
    - Activation status
    - Module details
    - Subscription information
    """
    try:
        engine = get_tenant_configuration_engine()
        result = await engine.activate_module(
            tenant_id=request.tenant_id,
            module_id=request.module_id,
            activated_by=request.activated_by,
            subscription_tier=request.subscription_tier,
            configuration=request.configuration
        )
        
        return {
            'status': 'success',
            'result': result,
            'timestamp': datetime.now().isoformat()
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to activate module: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/modules/deactivate", summary="Deactivate module for tenant")
async def deactivate_module(request: ModuleDeactivationRequest):
    """
    Deactivate module for tenant
    
    Validates:
    - Module is currently activated
    - No other modules depend on it
    
    Returns:
    - Deactivation status
    """
    try:
        engine = get_tenant_configuration_engine()
        result = await engine.deactivate_module(
            tenant_id=request.tenant_id,
            module_id=request.module_id,
            deactivated_by=request.deactivated_by
        )
        
        return {
            'status': 'success',
            'result': result,
            'timestamp': datetime.now().isoformat()
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to deactivate module: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/modules/{tenant_id}/{module_id}/configuration", summary="Get module configuration")
async def get_module_configuration(
    tenant_id: str,
    module_id: str
):
    """
    Get module configuration for tenant
    
    Returns:
    - Module-specific configuration
    - Feature flags
    """
    try:
        engine = get_tenant_configuration_engine()
        config = await engine.get_module_configuration(tenant_id, module_id)
        
        return {
            'status': 'success',
            'tenant_id': tenant_id,
            'module_id': module_id,
            'configuration': config['configuration'],
            'feature_flags': config['feature_flags']
        }
    except Exception as e:
        logger.error(f"Failed to get module configuration: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/modules/configuration", summary="Update module configuration")
async def update_module_configuration(request: ModuleConfigurationUpdate):
    """
    Update module configuration for tenant
    
    Updates module-specific settings and feature flags
    
    Returns:
    - Update status
    - New configuration
    """
    try:
        engine = get_tenant_configuration_engine()
        result = await engine.update_module_configuration(
            tenant_id=request.tenant_id,
            module_id=request.module_id,
            configuration=request.configuration,
            updated_by=request.updated_by
        )
        
        return {
            'status': 'success',
            'result': result,
            'timestamp': datetime.now().isoformat()
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to update module configuration: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =====================================================
# ORGANIZATION HIERARCHY ENDPOINTS
# =====================================================

@router.post("/departments", summary="Create department")
async def create_department(request: DepartmentCreationRequest):
    """
    Create new department
    
    Creates department in organizational hierarchy
    Supports:
    - Top-level departments
    - Sub-departments (via parent_department_id)
    - Automatic level calculation
    
    Returns:
    - Department details
    """
    try:
        engine = get_tenant_configuration_engine()
        department = await engine.create_department(
            tenant_id=request.tenant_id,
            department_code=request.department_code,
            department_name=request.department_name,
            department_name_ar=request.department_name_ar,
            manager_user_id=request.manager_user_id,
            parent_department_id=request.parent_department_id,
            created_by=request.created_by
        )
        
        return {
            'status': 'success',
            'department': department.to_dict(),
            'timestamp': datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Failed to create department: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sections", summary="Create section")
async def create_section(request: SectionCreationRequest):
    """
    Create new section within department
    
    Sections are teams/units within departments
    
    Returns:
    - Section details
    """
    try:
        engine = get_tenant_configuration_engine()
        section = await engine.create_section(
            department_id=request.department_id,
            tenant_id=request.tenant_id,
            section_code=request.section_code,
            section_name=request.section_name,
            section_name_ar=request.section_name_ar,
            supervisor_user_id=request.supervisor_user_id,
            created_by=request.created_by
        )
        
        return {
            'status': 'success',
            'section': section.to_dict(),
            'timestamp': datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Failed to create section: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/departments/{tenant_id}", summary="Get department hierarchy")
async def get_department_hierarchy(tenant_id: str):
    """
    Get department hierarchy for tenant
    
    Returns recursive department tree:
    - Department details
    - Parent-child relationships
    - Manager assignments
    - Children count
    
    Ordered by level and name for easy tree visualization
    """
    try:
        engine = get_tenant_configuration_engine()
        departments = await engine.get_department_hierarchy(tenant_id)
        
        return {
            'status': 'success',
            'tenant_id': tenant_id,
            'count': len(departments),
            'departments': departments
        }
    except Exception as e:
        logger.error(f"Failed to get department hierarchy: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/users/assign", summary="Assign user to department/section")
async def assign_user_to_department(request: UserAssignmentRequest):
    """
    Assign user to department/section with role
    
    Supports:
    - Multi-department assignments
    - Primary vs secondary assignments
    - Role assignment (tenant_admin, department_manager, section_head, employee)
    - Section-level assignment (optional)
    
    Returns:
    - Assignment details
    """
    try:
        engine = get_tenant_configuration_engine()
        assignment = await engine.assign_user_to_department(
            tenant_id=request.tenant_id,
            user_id=request.user_id,
            department_id=request.department_id,
            role=request.role,
            section_id=request.section_id,
            is_primary=request.is_primary,
            assigned_by=request.assigned_by
        )
        
        return {
            'status': 'success',
            'assignment': assignment,
            'timestamp': datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Failed to assign user: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/users/{tenant_id}/{user_id}/assignments", summary="Get user assignments")
async def get_user_assignments(
    tenant_id: str,
    user_id: str
):
    """
    Get user's organizational assignments
    
    Returns:
    - All department/section assignments
    - Roles in each organizational unit
    - Primary vs secondary assignments
    """
    try:
        engine = get_tenant_configuration_engine()
        assignments = await engine.get_user_assignments(tenant_id, user_id)
        
        return {
            'status': 'success',
            'tenant_id': tenant_id,
            'user_id': user_id,
            'count': len(assignments),
            'assignments': assignments
        }
    except Exception as e:
        logger.error(f"Failed to get user assignments: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =====================================================
# TENANT CONFIGURATION ENDPOINTS
# =====================================================

@router.get("/configuration/{tenant_id}", summary="Get tenant configuration")
async def get_tenant_configuration(tenant_id: str):
    """
    Get complete tenant configuration
    
    Returns:
    - Organization details
    - Subscription plan and status
    - Settings and feature flags
    - Usage quotas and limits
    - Onboarding status
    """
    try:
        engine = get_tenant_configuration_engine()
        config = await engine.get_tenant_configuration(tenant_id)
        
        if not config:
            raise HTTPException(status_code=404, detail=f"Tenant {tenant_id} not found")
        
        return {
            'status': 'success',
            'configuration': config
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get tenant configuration: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/configuration/settings", summary="Update tenant settings")
async def update_tenant_settings(request: TenantSettingsUpdate):
    """
    Update tenant settings
    
    Updates general tenant settings:
    - Language preferences
    - Date/time formats
    - Currency
    - Notifications
    - Custom settings
    
    Returns:
    - Update status
    - New settings
    """
    try:
        engine = get_tenant_configuration_engine()
        result = await engine.update_tenant_settings(
            tenant_id=request.tenant_id,
            settings=request.settings
        )
        
        return {
            'status': 'success',
            'result': result,
            'timestamp': datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Failed to update tenant settings: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =====================================================
# HEALTH CHECK
# =====================================================

@router.get("/ping", summary="Health check")
async def ping():
    """
    Health check endpoint
    
    Returns service status
    """
    try:
        engine = get_tenant_configuration_engine()
        return {
            'status': 'healthy',
            'service': 'tenant_configuration_engine',
            'timestamp': datetime.now().isoformat()
        }
    except Exception as e:
        return {
            'status': 'unhealthy',
            'service': 'tenant_configuration_engine',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }


# =====================================================
# SUMMARY
# =====================================================

"""
API Endpoints Summary:

MODULE MANAGEMENT (7 endpoints):
1. GET    /api/v1/tenant/modules                          - Get all available modules
2. GET    /api/v1/tenant/modules/tenant/{tenant_id}      - Get tenant modules with activation status
3. GET    /api/v1/tenant/modules/check/{tenant}/{module} - Check if module is enabled
4. POST   /api/v1/tenant/modules/activate                - Activate module for tenant
5. POST   /api/v1/tenant/modules/deactivate              - Deactivate module for tenant
6. GET    /api/v1/tenant/modules/{tenant}/{module}/configuration - Get module configuration
7. PUT    /api/v1/tenant/modules/configuration           - Update module configuration

ORGANIZATION HIERARCHY (5 endpoints):
8. POST   /api/v1/tenant/departments                     - Create department
9. POST   /api/v1/tenant/sections                        - Create section
10. GET   /api/v1/tenant/departments/{tenant_id}         - Get department hierarchy
11. POST  /api/v1/tenant/users/assign                    - Assign user to department/section
12. GET   /api/v1/tenant/users/{tenant}/{user}/assignments - Get user assignments

TENANT CONFIGURATION (2 endpoints):
13. GET   /api/v1/tenant/configuration/{tenant_id}       - Get tenant configuration
14. PUT   /api/v1/tenant/configuration/settings          - Update tenant settings

HEALTH CHECK (1 endpoint):
15. GET   /api/v1/tenant/ping                            - Health check

Total: 15 REST API endpoints
"""
