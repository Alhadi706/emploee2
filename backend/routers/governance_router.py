"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🛡️ GOVERNANCE ROUTER
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
API endpoints for role management and audit log access
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Request, status, Depends
from pydantic import BaseModel
import logging

from db import get_pool
from governance import (
    UserRole,
    ActionType,
    get_user_role,
    set_user_role,
    list_users_with_roles,
    revoke_user_access,
    get_audit_logs,
    get_audit_statistics,
    require_admin,
    require_role,
    extract_user_id_from_request,
    log_action
)

logger = logging.getLogger(__name__)
router = APIRouter()


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# REQUEST/RESPONSE MODELS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class RoleAssignmentRequest(BaseModel):
    """Request to assign a role to a user"""
    user_id: str
    role: str  # "ADMIN", "OPERATOR", or "VIEWER"
    username: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class RoleAssignmentResponse(BaseModel):
    """Response after role assignment"""
    success: bool
    user_id: str
    role: str
    message: str


class UserRoleInfo(BaseModel):
    """User role information"""
    user_id: str
    username: Optional[str]
    role: str
    granted_by: Optional[str]
    granted_at: str
    is_active: bool


class AuditLogEntry(BaseModel):
    """Audit log entry"""
    id: int
    timestamp: str
    user_id: str
    user_role: Optional[str]
    action_type: str
    endpoint: Optional[str]
    method: Optional[str]
    response_status: Optional[int]
    ip_address: Optional[str]
    duration_ms: Optional[int]


class AuditStatsResponse(BaseModel):
    """Audit statistics response"""
    by_action_type: Dict[str, int]
    top_users: List[Dict[str, Any]]
    write_operations: int
    ai_queries: int


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ROLE MANAGEMENT ENDPOINTS (ADMIN ONLY)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/governance/roles/assign", response_model=RoleAssignmentResponse)
@require_admin()
async def assign_role(request: Request, assignment: RoleAssignmentRequest):
    """
    🛡️ Assign a role to a user (ADMIN only)
    
    Roles:
    - VIEWER: Read-only access
    - OPERATOR: Can create and modify data
    - ADMIN: Full system access
    """
    pool = get_pool()
    admin_user_id = extract_user_id_from_request(request)
    
    try:
        # Validate role
        try:
            role_enum = UserRole(assignment.role.upper())
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid role: {assignment.role}. Must be ADMIN, OPERATOR, or VIEWER"
            )
        
        # Assign the role
        success = await set_user_role(
            pool=pool,
            user_id=assignment.user_id,
            role=role_enum,
            granted_by=admin_user_id,
            username=assignment.username,
            metadata=assignment.metadata
        )
        
        # Log the action
        await log_action(
            pool=pool,
            user_id=admin_user_id,
            action_type=ActionType.ADMIN,
            endpoint="/governance/roles/assign",
            method="POST",
            metadata={
                "target_user": assignment.user_id,
                "assigned_role": assignment.role,
                "action": "role_assignment"
            }
        )
        
        return RoleAssignmentResponse(
            success=success,
            user_id=assignment.user_id,
            role=assignment.role.upper(),
            message=f"Successfully assigned {assignment.role.upper()} role to {assignment.user_id}"
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error assigning role: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to assign role: {str(e)}"
        )


@router.get("/governance/roles/list")
@require_admin()
async def list_all_user_roles(request: Request):
    """
    📋 List all users with their roles (ADMIN only)
    """
    pool = get_pool()
    
    try:
        users = await list_users_with_roles(pool)
        return {
            "success": True,
            "count": len(users),
            "users": users
        }
    except Exception as e:
        logger.error(f"❌ Error listing users: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list users: {str(e)}"
        )


@router.get("/governance/roles/check/{user_id}")
async def check_user_role(request: Request, user_id: str):
    """
    🔍 Check a user's role (any authenticated user can check)
    """
    pool = get_pool()
    
    try:
        role = await get_user_role(pool, user_id)
        return {
            "success": True,
            "user_id": user_id,
            "role": role.value
        }
    except Exception as e:
        logger.error(f"❌ Error checking role: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to check role: {str(e)}"
        )


@router.post("/governance/roles/revoke/{user_id}")
@require_admin()
async def revoke_access(request: Request, user_id: str):
    """
    🚫 Revoke a user's access (ADMIN only)
    """
    pool = get_pool()
    admin_user_id = extract_user_id_from_request(request)
    
    # Prevent self-revocation
    if user_id == admin_user_id:
        raise HTTPException(
            status_code=400,
            detail="Cannot revoke your own access"
        )
    
    try:
        success = await revoke_user_access(pool, user_id, admin_user_id)
        
        # Log the action
        await log_action(
            pool=pool,
            user_id=admin_user_id,
            action_type=ActionType.ADMIN,
            endpoint=f"/governance/roles/revoke/{user_id}",
            method="POST",
            metadata={
                "target_user": user_id,
                "action": "access_revocation"
            }
        )
        
        return {
            "success": success,
            "message": f"Access revoked for user {user_id}"
        }
    except Exception as e:
        logger.error(f"❌ Error revoking access: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to revoke access: {str(e)}"
        )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# AUDIT LOG ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get("/governance/audit/logs")
@require_admin()
async def get_audit_log(
    request: Request,
    user_id: Optional[str] = None,
    action_type: Optional[str] = None,
    limit: int = 100,
    offset: int = 0
):
    """
    📜 Get audit logs (ADMIN only)
    
    Query parameters:
    - user_id: Filter by specific user
    - action_type: Filter by action type (READ, WRITE, DELETE, AI_QUERY, etc.)
    - limit: Max number of results (default 100)
    - offset: Pagination offset (default 0)
    """
    pool = get_pool()
    
    try:
        # Validate action_type if provided
        action_type_enum = None
        if action_type:
            try:
                action_type_enum = ActionType(action_type.upper())
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid action_type: {action_type}"
                )
        
        logs = await get_audit_logs(
            pool=pool,
            user_id=user_id,
            action_type=action_type_enum,
            limit=limit,
            offset=offset
        )
        
        return {
            "success": True,
            "count": len(logs),
            "limit": limit,
            "offset": offset,
            "logs": logs
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error fetching audit logs: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch audit logs: {str(e)}"
        )


@router.get("/governance/audit/stats")
@require_admin()
async def get_audit_stats(request: Request, days: int = 7):
    """
    📊 Get audit statistics (ADMIN only)
    
    Query parameters:
    - days: Number of days to analyze (default 7)
    """
    pool = get_pool()
    
    try:
        stats = await get_audit_statistics(pool, days=days)
        
        return {
            "success": True,
            "period_days": days,
            "statistics": stats
        }
    except Exception as e:
        logger.error(f"❌ Error fetching audit stats: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch audit statistics: {str(e)}"
        )


@router.get("/governance/audit/my-activity")
async def get_my_activity(request: Request, limit: int = 50):
    """
    👤 Get your own activity history (any authenticated user)
    """
    pool = get_pool()
    user_id = extract_user_id_from_request(request)
    
    try:
        logs = await get_audit_logs(
            pool=pool,
            user_id=user_id,
            limit=limit
        )
        
        return {
            "success": True,
            "user_id": user_id,
            "count": len(logs),
            "activity": logs
        }
    except Exception as e:
        logger.error(f"❌ Error fetching user activity: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch activity: {str(e)}"
        )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SYSTEM INFO ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get("/governance/info")
async def get_governance_info(request: Request):
    """
    ℹ️ Get governance system information (public)
    """
    return {
        "system": "Digital Employees GIS Platform",
        "governance_version": "1.0.0",
        "roles": [
            {
                "role": "VIEWER",
                "level": 1,
                "permissions": ["read", "analytics", "ai_query"]
            },
            {
                "role": "OPERATOR",
                "level": 2,
                "permissions": ["read", "write", "upload", "create_projects", "analytics", "ai_query"]
            },
            {
                "role": "ADMIN",
                "level": 3,
                "permissions": ["all", "manage_users", "view_audit_logs", "system_config"]
            }
        ],
        "audit_enabled": True,
        "features": [
            "role_based_access_control",
            "audit_logging",
            "ai_query_tracking",
            "write_protection"
        ]
    }
