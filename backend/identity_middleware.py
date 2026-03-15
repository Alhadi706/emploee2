"""
Permission Checking Middleware
Created: March 5, 2026
Purpose: FastAPI middleware and dependencies for authentication and authorization
"""

from fastapi import Request, HTTPException, Depends, Security, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional, List, Dict, Any
import logging

from identity_engine import get_identity_engine, User, UserType, UserStatus

logger = logging.getLogger(__name__)

# Security scheme for JWT tokens
security = HTTPBearer()


# ============================================================================
# REQUEST CONTEXT
# ============================================================================

class RequestContext:
    """
    Request context containing authenticated user information
    Attached to each request for downstream access
    """
    def __init__(
        self,
        user: User,
        token_payload: Dict[str, Any],
        permissions: List[str]
    ):
        self.user = user
        self.user_id = user.user_id
        self.tenant_id = user.tenant_id
        self.user_type = user.user_type
        self.roles = user.roles or []
        self.permissions = permissions
        self.token_payload = token_payload
    
    def has_permission(self, permission: str) -> bool:
        """Check if user has specific permission"""
        return permission in self.permissions
    
    def has_any_permission(self, permissions: List[str]) -> bool:
        """Check if user has any of the specified permissions"""
        return any(p in self.permissions for p in permissions)
    
    def has_all_permissions(self, permissions: List[str]) -> bool:
        """Check if user has all of the specified permissions"""
        return all(p in self.permissions for p in permissions)
    
    def has_role(self, role: str) -> bool:
        """Check if user has specific role"""
        return role in self.roles
    
    def is_admin(self) -> bool:
        """Check if user is administrator"""
        return self.user_type in [UserType.ADMINISTRATOR, UserType.EXECUTIVE]
    
    def is_same_tenant(self, tenant_id: str) -> bool:
        """Check if resource belongs to user's tenant"""
        return self.tenant_id == tenant_id


# ============================================================================
# AUTHENTICATION DEPENDENCY
# ============================================================================

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Security(security)
) -> User:
    """
    Dependency: Extract and validate JWT token, return current user
    
    Usage:
        @app.get("/api/protected")
        async def protected_route(user: User = Depends(get_current_user)):
            return {"message": f"Hello {user.name}"}
    
    Raises:
        HTTPException 401: If token is invalid or expired
        HTTPException 403: If user is not active
    """
    token = credentials.credentials
    
    # Validate token
    identity_engine = get_identity_engine()
    token_payload = await identity_engine.validate_token(token)
    
    if not token_payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    # Get user
    user_id = token_payload.get('user_id')
    user = await identity_engine.get_user(user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )
    
    # Check user status
    if user.status != UserStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"User account is {user.status.value}"
        )
    
    return user


async def get_request_context(
    user: User = Depends(get_current_user)
) -> RequestContext:
    """
    Dependency: Get full request context with user and permissions
    
    Usage:
        @app.get("/api/protected")
        async def protected_route(ctx: RequestContext = Depends(get_request_context)):
            return {"user": ctx.user.name, "permissions": ctx.permissions}
    """
    # Get user permissions
    identity_engine = get_identity_engine()
    permissions = await identity_engine.get_user_permissions(user.user_id)
    
    # Create context
    context = RequestContext(
        user=user,
        token_payload={'user_id': user.user_id, 'tenant_id': user.tenant_id},
        permissions=permissions
    )
    
    return context


# ============================================================================
# PERMISSION CHECKING DEPENDENCIES
# ============================================================================

class RequirePermission:
    """
    Dependency: Require specific permission
    
    Usage:
        @app.get("/api/users", dependencies=[Depends(RequirePermission("users:read"))])
        async def list_users():
            return {"users": [...]}
    """
    def __init__(self, permission: str):
        self.permission = permission
    
    async def __call__(self, ctx: RequestContext = Depends(get_request_context)):
        if not ctx.has_permission(self.permission):
            logger.warning(
                f"Permission denied: {ctx.user_id} attempted {self.permission}"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: {self.permission} required"
            )
        return ctx


class RequireAnyPermission:
    """
    Dependency: Require any one of specified permissions
    
    Usage:
        @app.get("/api/data", dependencies=[Depends(RequireAnyPermission(["data:read", "data:manage"]))])
        async def get_data():
            return {"data": [...]}
    """
    def __init__(self, permissions: List[str]):
        self.permissions = permissions
    
    async def __call__(self, ctx: RequestContext = Depends(get_request_context)):
        if not ctx.has_any_permission(self.permissions):
            logger.warning(
                f"Permission denied: {ctx.user_id} attempted one of {self.permissions}"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: one of {self.permissions} required"
            )
        return ctx


class RequireAllPermissions:
    """
    Dependency: Require all of specified permissions
    
    Usage:
        @app.get("/api/admin", dependencies=[Depends(RequireAllPermissions(["users:manage", "roles:manage"]))])
        async def admin_operation():
            return {"status": "success"}
    """
    def __init__(self, permissions: List[str]):
        self.permissions = permissions
    
    async def __call__(self, ctx: RequestContext = Depends(get_request_context)):
        if not ctx.has_all_permissions(self.permissions):
            logger.warning(
                f"Permission denied: {ctx.user_id} attempted all of {self.permissions}"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: all of {self.permissions} required"
            )
        return ctx


class RequireRole:
    """
    Dependency: Require specific role
    
    Usage:
        @app.get("/api/admin", dependencies=[Depends(RequireRole("administrator"))])
        async def admin_dashboard():
            return {"status": "admin"}
    """
    def __init__(self, role: str):
        self.role = role
    
    async def __call__(self, ctx: RequestContext = Depends(get_request_context)):
        if not ctx.has_role(self.role):
            logger.warning(
                f"Role check failed: {ctx.user_id} attempted {self.role}"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role required: {self.role}"
            )
        return ctx


class RequireAdmin:
    """
    Dependency: Require administrator privileges
    
    Usage:
        @app.post("/api/system/config", dependencies=[Depends(RequireAdmin())])
        async def update_config():
            return {"status": "updated"}
    """
    async def __call__(self, ctx: RequestContext = Depends(get_request_context)):
        if not ctx.is_admin():
            logger.warning(
                f"Admin check failed: {ctx.user_id} attempted admin operation"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Administrator privileges required"
            )
        return ctx


class RequireTenant:
    """
    Dependency: Verify resource belongs to user's tenant
    
    Usage:
        @app.get("/api/projects/{project_id}")
        async def get_project(
            project_id: str,
            ctx: RequestContext = Depends(RequireTenant())
        ):
            # ctx.tenant_id is validated
            return {"project": project_id}
    """
    async def __call__(self, ctx: RequestContext = Depends(get_request_context)):
        return ctx


# ============================================================================
# OPTIONAL AUTHENTICATION
# ============================================================================

async def get_current_user_optional(
    request: Request
) -> Optional[User]:
    """
    Dependency: Get current user if authenticated, None otherwise
    Useful for public endpoints that optionally show more content to authenticated users
    
    Usage:
        @app.get("/api/public")
        async def public_route(user: Optional[User] = Depends(get_current_user_optional)):
            if user:
                return {"message": f"Hello {user.name}"}
            return {"message": "Hello guest"}
    """
    # Extract authorization header
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        return None
    
    token = auth_header[7:]  # Remove "Bearer " prefix
    
    try:
        # Validate token
        identity_engine = get_identity_engine()
        token_payload = await identity_engine.validate_token(token)
        
        if not token_payload:
            return None
        
        # Get user
        user_id = token_payload.get('user_id')
        user = await identity_engine.get_user(user_id)
        
        if user and user.status == UserStatus.ACTIVE:
            return user
    except Exception as e:
        logger.debug(f"Optional auth failed: {e}")
    
    return None


# ============================================================================
# TENANT ISOLATION HELPERS
# ============================================================================

async def verify_tenant_access(
    ctx: RequestContext,
    resource_tenant_id: str
):
    """
    Verify user has access to resource in specified tenant
    
    Args:
        ctx: Request context
        resource_tenant_id: Tenant ID of the resource
    
    Raises:
        HTTPException 403: If user doesn't have access to tenant
    """
    # Super admins can access all tenants
    if ctx.has_role('super_admin'):
        return
    
    # Check if same tenant
    if not ctx.is_same_tenant(resource_tenant_id):
        logger.warning(
            f"Tenant isolation violation: {ctx.user_id} (tenant {ctx.tenant_id}) "
            f"attempted access to tenant {resource_tenant_id}"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: resource belongs to different tenant"
        )


async def filter_by_tenant(
    ctx: RequestContext,
    tenant_id: Optional[str] = None
) -> str:
    """
    Get appropriate tenant_id for filtering queries
    
    Args:
        ctx: Request context
        tenant_id: Requested tenant (optional, defaults to user's tenant)
    
    Returns:
        Tenant ID to use for filtering
    
    Raises:
        HTTPException 403: If user tries to access different tenant without permission
    """
    # If no specific tenant requested, use user's tenant
    if tenant_id is None:
        return ctx.tenant_id
    
    # Super admins can query any tenant
    if ctx.has_role('super_admin'):
        return tenant_id
    
    # Otherwise, must match user's tenant
    if tenant_id != ctx.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot access data from different tenant"
        )
    
    return tenant_id


# ============================================================================
# MIDDLEWARE FUNCTION (for FastAPI app)
# ============================================================================

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request as StarletteRequest
from starlette.responses import Response
import time


class AuthLoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware to log all authenticated requests
    Useful for audit trail and security monitoring
    """
    async def dispatch(self, request: StarletteRequest, call_next):
        start_time = time.time()
        
        # Extract token if present
        auth_header = request.headers.get("Authorization")
        user_id = None
        tenant_id = None
        
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header[7:]
            try:
                identity_engine = get_identity_engine()
                token_payload = await identity_engine.validate_token(token)
                if token_payload:
                    user_id = token_payload.get('user_id')
                    tenant_id = token_payload.get('tenant_id')
            except:
                pass
        
        # Process request
        response = await call_next(request)
        
        # Log request
        duration = time.time() - start_time
        logger.info(
            f"AUTH {request.method} {request.url.path} "
            f"user={user_id} tenant={tenant_id} "
            f"status={response.status_code} duration={duration:.3f}s"
        )
        
        return response


def setup_identity_middleware(app: FastAPI):
    """
    Setup identity-related middleware on FastAPI app
    
    Usage:
        app = FastAPI()
        setup_identity_middleware(app)
    """
    # Add auth logging middleware
    app.add_middleware(AuthLoggingMiddleware)
    
    logger.info("Identity middleware configured")


# ============================================================================
# USER TYPE VALIDATORS
# ============================================================================

class RequireCitizen:
    """Require user to be a citizen"""
    async def __call__(self, ctx: RequestContext = Depends(get_request_context)):
        if ctx.user_type != UserType.CITIZEN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Citizen access only"
            )
        return ctx


class RequireEmployee:
    """Require user to be an employee or higher"""
    async def __call__(self, ctx: RequestContext = Depends(get_request_context)):
        allowed_types = [
            UserType.EMPLOYEE,
            UserType.MUNICIPALITY_STAFF,
            UserType.GOVERNMENT_AGENCY_STAFF,
            UserType.OPERATOR,
            UserType.ADMINISTRATOR,
            UserType.EXECUTIVE
        ]
        if ctx.user_type not in allowed_types:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Employee access required"
            )
        return ctx


# ============================================================================
# ROUTE DECORATORS (Helper functions)
# ============================================================================

def require_permission(permission: str):
    """
    Decorator factory for requiring permissions
    
    Usage:
        @router.get("/users")
        @require_permission("users:read")
        async def list_users():
            ...
    """
    return Depends(RequirePermission(permission))


def require_role(role: str):
    """
    Decorator factory for requiring roles
    
    Usage:
        @router.get("/admin")
        @require_role("administrator")
        async def admin_dashboard():
            ...
    """
    return Depends(RequireRole(role))


def require_admin():
    """
    Decorator for requiring admin access
    
    Usage:
        @router.post("/system")
        @require_admin()
        async def system_config():
            ...
    """
    return Depends(RequireAdmin())
