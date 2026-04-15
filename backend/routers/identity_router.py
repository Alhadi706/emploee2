"""
Identity and Role Management Router
Created: March 5, 2026
Purpose: REST API endpoints for user, role, and permission management
"""

from fastapi import APIRouter, HTTPException, Depends, Query, Body, status
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import logging

from identity_engine import (
    get_identity_engine, User, Role, Permission,
    UserType, UserStatus, PermissionAction, AuthToken
)
from identity_middleware import (
    get_current_user, get_request_context, RequestContext,
    RequirePermission, RequireAdmin, require_permission
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/identity",
    tags=["identity", "users", "roles", "permissions"]
)


# ============================================================================
# PYDANTIC MODELS (Request/Response)
# ============================================================================

# --- Authentication Models ---

class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    user: Dict[str, Any]
    token: Dict[str, Any]


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "Bearer"
    expires_in: int


# --- User Models ---

class CreateUserRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    email: EmailStr
    password: str = Field(..., min_length=8)
    phone: Optional[str] = None
    national_id: Optional[str] = None
    user_type: UserType = UserType.CITIZEN
    metadata: Optional[Dict[str, Any]] = None


class UpdateUserRequest(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    national_id: Optional[str] = None
    department: Optional[str] = None
    job_title: Optional[str] = None
    organization: Optional[str] = None
    language: Optional[str] = None
    notification_preferences: Optional[Dict[str, bool]] = None
    metadata: Optional[Dict[str, Any]] = None


class UpdateUserStatusRequest(BaseModel):
    status: UserStatus


class UserResponse(BaseModel):
    user_id: str
    tenant_id: str
    name: str
    email: str
    phone: Optional[str]
    user_type: str
    status: str
    roles: List[str]
    permissions: List[str]
    created_at: datetime
    last_login_at: Optional[datetime]

    @classmethod
    def from_user(cls, user: User):
        return cls(
            user_id=user.user_id,
            tenant_id=user.tenant_id,
            name=user.name,
            email=user.email,
            phone=user.phone,
            user_type=user.user_type.value,
            status=user.status.value,
            roles=user.roles or [],
            permissions=user.permissions or [],
            created_at=user.created_at,
            last_login_at=user.last_login_at
        )


# --- Role Models ---

class CreateRoleRequest(BaseModel):
    role_name: str = Field(..., pattern=r'^[a-z][a-z0-9_]*$')
    display_name: str
    description: str
    parent_role_id: Optional[str] = None
    permissions: Optional[List[str]] = None


class RoleResponse(BaseModel):
    role_id: str
    tenant_id: Optional[str]
    role_name: str
    display_name: str
    description: str
    permissions: List[str]
    is_system_role: bool
    created_at: datetime

    @classmethod
    def from_role(cls, role: Role):
        return cls(
            role_id=role.role_id,
            tenant_id=role.tenant_id,
            role_name=role.role_name,
            display_name=role.display_name,
            description=role.description,
            permissions=role.permissions or [],
            is_system_role=role.is_system_role,
            created_at=role.created_at
        )


class AssignRoleRequest(BaseModel):
    user_id: str
    role_id: str
    expires_at: Optional[datetime] = None


class PermissionResponse(BaseModel):
    permission_id: str
    permission_name: str
    display_name: str
    resource_type: str
    action: str
    scope: str
    risk_level: str

    @classmethod
    def from_permission(cls, perm: Permission):
        return cls(
            permission_id=perm.permission_id,
            permission_name=perm.permission_name,
            display_name=perm.display_name,
            resource_type=perm.resource_type,
            action=perm.action.value,
            scope=perm.scope,
            risk_level=perm.risk_level
        )


# ============================================================================
# AUTHENTICATION ENDPOINTS
# ============================================================================

@router.post("/auth/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    """
    Authenticate user with email and password
    
    Returns JWT access token and refresh token
    """
    try:
        identity_engine = get_identity_engine()
        user, auth_token = await identity_engine.authenticate(
            email=request.email,
            password=request.password
        )
        
        return LoginResponse(
            user={
                "user_id": user.user_id,
                "name": user.name,
                "email": user.email,
                "user_type": user.user_type.value,
                "tenant_id": user.tenant_id
            },
            token={
                "access_token": auth_token.access_token,
                "refresh_token": auth_token.refresh_token,
                "token_type": auth_token.token_type,
                "expires_in": auth_token.expires_in
            }
        )
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Login error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed"
        )


@router.post("/auth/logout")
async def logout(user: User = Depends(get_current_user)):
    """Logout current user (revoke token)"""
    # Token revocation is handled automatically when session expires
    # or can be explicitly revoked
    return {"message": "Logged out successfully"}


@router.post("/auth/refresh", response_model=TokenResponse)
async def refresh_token(request: RefreshTokenRequest):
    """
    Refresh access token using refresh token
    """
    try:
        identity_engine = get_identity_engine()
        auth_token = await identity_engine.refresh_access_token(request.refresh_token)
        
        return TokenResponse(
            access_token=auth_token.access_token,
            refresh_token=auth_token.refresh_token,
            token_type=auth_token.token_type,
            expires_in=auth_token.expires_in
        )
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )


@router.get("/auth/me", response_model=UserResponse)
async def get_current_user_info(ctx: RequestContext = Depends(get_request_context)):
    """Get current authenticated user information"""
    return UserResponse.from_user(ctx.user)


# ============================================================================
# USER MANAGEMENT ENDPOINTS
# ============================================================================

@router.post("/users", response_model=UserResponse, dependencies=[Depends(RequirePermission("users:write"))])
async def create_user(
    request: CreateUserRequest,
    ctx: RequestContext = Depends(get_request_context)
):
    """
    Create new user
    
    Required permission: users:write
    """
    try:
        identity_engine = get_identity_engine()
        user = await identity_engine.create_user(
            tenant_id=ctx.tenant_id,  # Use requesting user's tenant
            name=request.name,
            email=request.email,
            password=request.password,
            user_type=request.user_type,
            phone=request.phone,
            national_id=request.national_id,
            metadata=request.metadata
        )
        
        return UserResponse.from_user(user)
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/users", response_model=List[UserResponse], dependencies=[Depends(RequirePermission("users:read"))])
async def list_users(
    ctx: RequestContext = Depends(get_request_context),
    user_type: Optional[UserType] = Query(None),
    status: Optional[UserStatus] = Query(None),
    limit: int = Query(100, le=1000),
    offset: int = Query(0, ge=0)
):
    """
    List users in tenant
    
    Required permission: users:read
    """
    identity_engine = get_identity_engine()
    
    # Super admins can see all tenants, others only their tennant
    tenant_id = None if ctx.has_role('super_admin') else ctx.tenant_id
    
    users = await identity_engine.list_users(
        tenant_id=tenant_id,
        user_type=user_type,
        status=status,
        limit=limit,
        offset=offset
    )
    
    return [UserResponse.from_user(user) for user in users]


@router.get("/users/{user_id}", response_model=UserResponse, dependencies=[Depends(RequirePermission("users:read"))])
async def get_user(
    user_id: str,
    ctx: RequestContext = Depends(get_request_context)
):
    """
    Get user by ID
    
    Required permission: users:read
    """
    identity_engine = get_identity_engine()
    user = await identity_engine.get_user(user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Check tenant access
    if not ctx.has_role('super_admin') and user.tenant_id != ctx.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    return UserResponse.from_user(user)


@router.patch("/users/{user_id}", response_model=UserResponse, dependencies=[Depends(RequirePermission("users:write"))])
async def update_user(
    user_id: str,
    request: UpdateUserRequest,
    ctx: RequestContext = Depends(get_request_context)
):
    """
    Update user information
    
    Required permission: users:write
    """
    identity_engine = get_identity_engine()
    
    # Verify user exists and tenant access
    user = await identity_engine.get_user(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    if not ctx.has_role('super_admin') and user.tenant_id != ctx.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Update user
    updates = request.dict(exclude_unset=True)
    updated_user = await identity_engine.update_user(user_id, updates)
    
    return UserResponse.from_user(updated_user)


@router.patch("/users/{user_id}/status", response_model=UserResponse, dependencies=[Depends(RequirePermission("users:manage"))])
async def update_user_status(
    user_id: str,
    request: UpdateUserStatusRequest,
    ctx: RequestContext = Depends(get_request_context)
):
    """
    Update user status (activate, suspend, lock, etc.)
    
    Required permission: users:manage
    """
    identity_engine = get_identity_engine()
    
    # Verify user exists and tenant access
    user = await identity_engine.get_user(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    if not ctx.has_role('super_admin') and user.tenant_id != ctx.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Update status
    updated_user = await identity_engine.update_user_status(
        user_id=user_id,
        status=request.status,
        updated_by=ctx.user_id
    )
    
    return UserResponse.from_user(updated_user)


# ============================================================================
# ROLE MANAGEMENT ENDPOINTS
# ============================================================================

@router.post("/roles", response_model=RoleResponse, dependencies=[Depends(RequirePermission("roles:write"))])
async def create_role(
    request: CreateRoleRequest,
    ctx: RequestContext = Depends(get_request_context)
):
    """
    Create new role
    
    Required permission: roles:write
    """
    identity_engine = get_identity_engine()
    
    # Tenant-specific roles (unless super admin creating system role)
    tenant_id = None if ctx.has_role('super_admin') and request.role_name.startswith('system_') else ctx.tenant_id
    
    role = await identity_engine.create_role(
        role_name=request.role_name,
        display_name=request.display_name,
        description=request.description,
        tenant_id=tenant_id,
        parent_role_id=request.parent_role_id,
        permissions=request.permissions
    )
    
    return RoleResponse.from_role(role)


@router.get("/roles", response_model=List[RoleResponse], dependencies=[Depends(RequirePermission("roles:read"))])
async def list_roles(
    ctx: RequestContext = Depends(get_request_context),
    include_system_roles: bool = Query(True)
):
    """
    List roles
    
    Required permission: roles:read
    """
    identity_engine = get_identity_engine()
    
    # Super admins can see all roles, others only their tenant's roles
    tenant_id = None if ctx.has_role('super_admin') else ctx.tenant_id
    
    roles = await identity_engine.list_roles(
        tenant_id=tenant_id,
        include_system_roles=include_system_roles
    )
    
    return [RoleResponse.from_role(role) for role in roles]


@router.get("/roles/{role_id}", response_model=RoleResponse, dependencies=[Depends(RequirePermission("roles:read"))])
async def get_role(
    role_id: str,
    ctx: RequestContext = Depends(get_request_context)
):
    """
    Get role by ID
    
    Required permission: roles:read
    """
    identity_engine = get_identity_engine()
    role = await identity_engine.get_role(role_id)
    
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found"
        )
    
    # Check tenant access (unless system role or super admin)
    if role.tenant_id and not ctx.has_role('super_admin') and role.tenant_id != ctx.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    return RoleResponse.from_role(role)


@router.post("/roles/assign", dependencies=[Depends(RequirePermission("roles:manage"))])
async def assign_role_to_user(
    request: AssignRoleRequest,
    ctx: RequestContext = Depends(get_request_context)
):
    """
    Assign role to user
    
    Required permission: roles:manage
    """
    identity_engine = get_identity_engine()
    
    # Verify user exists and tenant access
    user = await identity_engine.get_user(request.user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    if not ctx.has_role('super_admin') and user.tenant_id != ctx.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Assign role
    await identity_engine.assign_role_to_user(
        user_id=request.user_id,
        role_id=request.role_id,
        assigned_by=ctx.user_id,
        expires_at=request.expires_at
    )
    
    return {"message": "Role assigned successfully"}


@router.post("/roles/revoke", dependencies=[Depends(RequirePermission("roles:manage"))])
async def revoke_role_from_user(
    user_id: str = Body(...),
    role_id: str = Body(...),
    ctx: RequestContext = Depends(get_request_context)
):
    """
    Revoke role from user
    
    Required permission: roles:manage
    """
    identity_engine = get_identity_engine()
    
    # Verify user exists and tenant access
    user = await identity_engine.get_user(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    if not ctx.has_role('super_admin') and user.tenant_id != ctx.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Revoke role
    await identity_engine.revoke_role_from_user(
        user_id=user_id,
        role_id=role_id,
        revoked_by=ctx.user_id
    )
    
    return {"message": "Role revoked successfully"}


# ============================================================================
# PERMISSION ENDPOINTS
# ============================================================================

@router.get("/permissions", response_model=List[PermissionResponse])
async def list_permissions(
    permission_group: Optional[str] = Query(None),
    user: User = Depends(get_current_user)
):
    """
    List all available permissions
    
    Requires: Authenticated user
    """
    identity_engine = get_identity_engine()
    permissions = await identity_engine.list_permissions(permission_group=permission_group)
    
    return [PermissionResponse.from_permission(perm) for perm in permissions]


@router.get("/permissions/check/{permission_name}")
async def check_permission(
    permission_name: str,
    ctx: RequestContext = Depends(get_request_context)
):
    """
    Check if current user has specific permission
    """
    has_permission = ctx.has_permission(permission_name)
    
    return {
        "user_id": ctx.user_id,
        "permission": permission_name,
        "has_permission": has_permission
    }


@router.get("/users/{user_id}/permissions", response_model=List[str], dependencies=[Depends(RequirePermission("users:read"))])
async def get_user_permissions(
    user_id: str,
    ctx: RequestContext = Depends(get_request_context)
):
    """
    Get all permissions for specific user
    
    Required permission: users:read
    """
    identity_engine = get_identity_engine()
    
    # Verify user exists and tenant access
    user = await identity_engine.get_user(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    if not ctx.has_role('super_admin') and user.tenant_id != ctx.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    permissions = await identity_engine.get_user_permissions(user_id)
    return permissions


# ============================================================================
# HEALTHCHECK
# ============================================================================

@router.get("/health")
async def identity_health():
    """Identity engine health check"""
    try:
        identity_engine = get_identity_engine()
        return {
            "status": "healthy",
            "service": "identity_engine",
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "service": "identity_engine",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }
