"""
TENANT ISOLATION MIDDLEWARE
===========================
Ensures every API request is properly scoped to a tenant context.
Provides data isolation, security, and audit logging.

Author: Digital Infrastructure Intelligence Platform
Created: March 5, 2026
"""

import time
import logging
from typing import Optional, Callable
from fastapi import Request, Response, HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
import asyncpg
import json
from datetime import datetime
import re

logger = logging.getLogger(__name__)

# ============================================================
# TENANT CONTEXT
# ============================================================

class TenantContext:
    """
    Holds tenant information for current request
    """
    def __init__(
        self,
        tenant_id: str,
        tenant_code: str,
        tenant_name: str,
        subscription_tier: str,
        features_enabled: dict,
        max_users: int,
        max_projects: int,
        max_assets: int,
        status: str
    ):
        self.tenant_id = tenant_id
        self.tenant_code = tenant_code
        self.tenant_name = tenant_name
        self.subscription_tier = subscription_tier
        self.features_enabled = features_enabled
        self.max_users = max_users
        self.max_projects = max_projects
        self.max_assets = max_assets
        self.status = status
    
    def to_dict(self) -> dict:
        return {
            "tenant_id": self.tenant_id,
            "tenant_code": self.tenant_code,
            "tenant_name": self.tenant_name,
            "subscription_tier": self.subscription_tier,
            "features_enabled": self.features_enabled,
            "max_users": self.max_users,
            "max_projects": self.max_projects,
            "max_assets": self.max_assets,
            "status": self.status
        }
    
    def has_feature(self, feature: str) -> bool:
        """Check if tenant has access to a specific feature"""
        return self.features_enabled.get(feature, False)
    
    def is_active(self) -> bool:
        """Check if tenant is active"""
        return self.status == 'active'


# ============================================================
# TENANT MIDDLEWARE
# ============================================================

class TenantIsolationMiddleware(BaseHTTPMiddleware):
    """
    Middleware to enforce tenant isolation on every request.
    
    Tenant identification methods (in order of precedence):
    1. X-Tenant-ID header
    2. X-Tenant-Code header  
    3. Subdomain (e.g., riyadh.platform.gov.sa)
    4. Query parameter: ?tenant_code=RIYADH
    """
    
    def __init__(self, app, db_pool):
        super().__init__(app)
        self.db_pool = db_pool
        
        # Endpoints that don't require tenant context
        self.exempt_paths = [
            "/docs",
            "/redoc",
            "/openapi.json",
            "/health",
            "/api/v1/workspace",
            "/api/v1/intelligence",  # All Intelligence API endpoints (workspace-based isolation)
            "/api/v1/tenants/register",  # Tenant registration endpoint
            "/api/v1/hr",  # HR module (ERP)
            "/api/v1/finance",  # Finance module (ERP)
            "/api/v1/correspondence",  # Correspondence module (ERP)
            "/api/v1/maintenance",  # Maintenance module (ERP)
            "/api/v1/auth/login",
            "/api/v1/auth/logout",
            "/ask",  # AI Assistant endpoint (public access)
            "/chat",  # Legacy AI chat endpoint (backward compatibility)
            "/api/ai",  # All AI endpoints (public access for assistant)
            "/gis",  # GIS endpoints (spatial data access)
            "/api/v1/gis",  # GIS API endpoints (spatial data access)
            "/api/v1/erp-spatial",  # ERP-GIS integration (tenant-scoped via query param)
            "/api/v1/gis/governance",  # GIS Layer Governance (tenant-scoped via query param)
            "/admin-control",  # Admin Control Center (system-level admin) - NO /api prefix
            "/api/v1/procurement",  # Procurement module (ERP)
            "/api/v1/inventory",  # Inventory module (ERP)
            "/api/v1/accounting",  # Accounting module (ERP)
            "/api/v1/approval",  # Workflow approvals (ERP)
            "/api/v1/contracts",  # Contracts & contractors (ERP)
            "/api/v1/project-control",  # Project execution & progress tracking (ERP)
            "/api/v1/corrosion",        # Corrosion management (dedicated DB connection)
            "/api/v1/map",              # Map layers (unified map - public spatial data)
        ]
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process each request and attach tenant context
        """
        request_start_time = time.time()
        
        # Check if path is exempt from tenant requirements
        if self._is_exempt_path(request.url.path):
            return await call_next(request)
        
        try:
            # Extract tenant identifier from request
            tenant_identifier = self._extract_tenant_identifier(request)
            
            if not tenant_identifier:
                return JSONResponse(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    content={
                        "error": "missing_tenant",
                        "message": "Tenant identification required. Provide X-Tenant-ID, X-Tenant-Code header, or tenant_code parameter.",
                        "details": "Every API request must include tenant context for data isolation."
                    }
                )
            
            # Load tenant from database
            tenant = await self._load_tenant(tenant_identifier)
            
            if not tenant:
                return JSONResponse(
                    status_code=status.HTTP_404_NOT_FOUND,
                    content={
                        "error": "tenant_not_found",
                        "message": f"Tenant '{tenant_identifier}' not found in system.",
                        "details": "Please verify tenant code or ID."
                    }
                )
            
            # Validate tenant status
            if tenant.status == 'suspended':
                return JSONResponse(
                    status_code=status.HTTP_403_FORBIDDEN,
                    content={
                        "error": "tenant_suspended",
                        "message": f"Tenant '{tenant.tenant_name}' is currently suspended.",
                        "details": "Please contact support to reactivate your account.",
                        "support_email": "support@platform.gov.sa"
                    }
                )
            
            if tenant.status == 'deleted':
                return JSONResponse(
                    status_code=status.HTTP_410_GONE,
                    content={
                        "error": "tenant_deleted",
                        "message": f"Tenant '{tenant.tenant_name}' has been deleted.",
                        "details": "This tenant no longer exists in the system."
                    }
                )
            
            if tenant.status == 'trial' and not tenant.is_active():
                return JSONResponse(
                    status_code=status.HTTP_402_PAYMENT_REQUIRED,
                    content={
                        "error": "trial_expired",
                        "message": f"Trial period for '{tenant.tenant_name}' has expired.",
                        "details": "Please upgrade to a paid subscription to continue using the platform.",
                        "upgrade_url": "/api/v1/tenants/upgrade"
                    }
                )
            
            # Attach tenant context to request state
            request.state.tenant = tenant
            request.state.tenant_id = tenant.tenant_id
            
            # Process request
            response = await call_next(request)
            
            # Calculate response time
            response_time_ms = int((time.time() - request_start_time) * 1000)
            
            # Log access (async, non-blocking)
            await self._log_access(
                tenant_id=tenant.tenant_id,
                user_id=getattr(request.state, 'user_id', None),
                endpoint=request.url.path,
                method=request.method,
                ip_address=request.client.host if request.client else None,
                response_status=response.status_code,
                response_time_ms=response_time_ms
            )
            
            # Add tenant info to response headers
            response.headers["X-Tenant-ID"] = tenant.tenant_id
            response.headers["X-Tenant-Code"] = tenant.tenant_code
            response.headers["X-Response-Time"] = f"{response_time_ms}ms"
            
            return response
            
        except Exception as e:
            print(f"❌ Tenant middleware error: {e}")
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "error": "tenant_middleware_error",
                    "message": "An error occurred while processing tenant context.",
                    "details": str(e)
                }
            )
    
    def _is_exempt_path(self, path: str) -> bool:
        """Check if path is exempt from tenant requirements"""
        return any(path.startswith(exempt) for exempt in self.exempt_paths)
    
    def _extract_tenant_identifier(self, request: Request) -> Optional[str]:
        """
        Extract tenant identifier from request.
        Priority: Header (ID) > Header (Code) > Subdomain > Query param
        """
        # Method 1: X-Tenant-ID header (UUID)
        tenant_id = request.headers.get("X-Tenant-ID")
        if tenant_id:
            return tenant_id
        
        # Method 2: X-Tenant-Code header (e.g., "RIYADH")
        tenant_code = request.headers.get("X-Tenant-Code")
        if tenant_code:
            return tenant_code
        
        # Method 3: Subdomain extraction (e.g., riyadh.platform.gov.sa)
        host = request.headers.get("host", "")
        subdomain = self._extract_subdomain(host)
        if subdomain and subdomain not in ['www', 'api', 'admin']:
            return subdomain.upper()
        
        # Method 4: Query parameter
        tenant_code_param = request.query_params.get("tenant_code")
        if tenant_code_param:
            return tenant_code_param
        
        return None
    
    def _extract_subdomain(self, host: str) -> Optional[str]:
        """
        Extract subdomain from host header.
        Example: riyadh.platform.gov.sa -> riyadh
        """
        parts = host.split('.')
        if len(parts) >= 3:
            return parts[0]
        return None
    
    async def _load_tenant(self, identifier: str) -> Optional[TenantContext]:
        """
        Load tenant from database by ID or code
        """
        try:
            async with self.db_pool.acquire() as conn:
                # Check if identifier is UUID or code
                is_uuid = self._is_uuid(identifier)
                
                if is_uuid:
                    query = """
                        SELECT tenant_id, tenant_code, tenant_name, subscription_tier,
                               features_enabled, max_users, max_projects, max_assets, status
                        FROM tenants
                        WHERE tenant_id = $1 AND status != 'deleted'
                    """
                    row = await conn.fetchrow(query, identifier)
                else:
                    query = """
                        SELECT tenant_id, tenant_code, tenant_name, subscription_tier,
                               features_enabled, max_users, max_projects, max_assets, status
                        FROM tenants
                        WHERE tenant_code = $1 AND status != 'deleted'
                    """
                    row = await conn.fetchrow(query, identifier.upper())
                
                if not row:
                    return None
                
                return TenantContext(
                    tenant_id=str(row['tenant_id']),
                    tenant_code=row['tenant_code'],
                    tenant_name=row['tenant_name'],
                    subscription_tier=row['subscription_tier'],
                    features_enabled=row['features_enabled'],
                    max_users=row['max_users'],
                    max_projects=row['max_projects'],
                    max_assets=row['max_assets'],
                    status=row['status']
                )
        except Exception as e:
            print(f"❌ Error loading tenant: {e}")
            return None
    
    def _is_uuid(self, value: str) -> bool:
        """Check if string is a valid UUID"""
        uuid_pattern = re.compile(
            r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$',
            re.IGNORECASE
        )
        return bool(uuid_pattern.match(value))
    
    async def _log_access(
        self,
        tenant_id: str,
        user_id: Optional[str],
        endpoint: str,
        method: str,
        ip_address: Optional[str],
        response_status: int,
        response_time_ms: int
    ):
        """
        Log tenant access for audit trail
        """
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO tenant_access_logs (
                        tenant_id, user_id, endpoint, method,
                        ip_address, response_status, response_time_ms
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7)
                """, tenant_id, user_id, endpoint, method, ip_address, response_status, response_time_ms)
        except Exception as e:
            # Don't fail request if logging fails
            print(f"⚠️ Failed to log tenant access: {e}")


# ============================================================
# TENANT DEPENDENCY
# ============================================================

def get_tenant_context(request: Request) -> TenantContext:
    """
    Dependency to get tenant context in route handlers.
    
    Usage:
        @app.get("/api/v1/projects")
        async def get_projects(tenant: TenantContext = Depends(get_tenant_context)):
            # tenant.tenant_id is available
            pass
    """
    if not hasattr(request.state, 'tenant'):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tenant context not found. Ensure tenant middleware is enabled."
        )
    return request.state.tenant


def get_tenant_id(request: Request) -> str:
    """
    Dependency to get tenant_id directly.
    
    Usage:
        @app.get("/api/v1/projects")
        async def get_projects(tenant_id: str = Depends(get_tenant_id)):
            # tenant_id is available as string
            pass
    """
    if not hasattr(request.state, 'tenant_id'):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tenant context not found."
        )
    return request.state.tenant_id


# ============================================================
# TENANT LIMIT CHECKING
# ============================================================

async def check_tenant_resource_limit(
    db_pool,
    tenant_id: str,
    resource_type: str  # 'users', 'projects', 'assets'
) -> tuple[bool, dict]:
    """
    Check if tenant has reached resource limit.
    
    Returns:
        (has_capacity, stats)
        
    Example:
        has_capacity, stats = await check_tenant_resource_limit(db_pool, tenant_id, 'users')
        if not has_capacity:
            raise HTTPException(status_code=400, detail=f"User limit reached: {stats['current']}/{stats['limit']}")
    """
    try:
        async with db_pool.acquire() as conn:
            result = await conn.fetchrow("""
                SELECT * FROM get_tenant_usage_stats($1)
            """, tenant_id)
            
            if resource_type == 'users':
                current = result['active_users']
                limit = result['users_limit']
                available = result['users_available']
            elif resource_type == 'projects':
                current = result['total_projects']
                limit = result['projects_limit']
                available = result['projects_available']
            elif resource_type == 'assets':
                current = result['total_assets']
                limit = result['assets_limit']
                available = result['assets_available']
            else:
                raise ValueError(f"Invalid resource type: {resource_type}")
            
            stats = {
                'current': current,
                'limit': limit,
                'available': available,
                'usage_percent': round((current / limit * 100) if limit > 0 else 0, 2)
            }
            
            has_capacity = available > 0
            
            return has_capacity, stats
    except Exception as e:
        print(f"❌ Error checking tenant limit: {e}")
        # Fail open (allow) to prevent blocking operations due to check errors
        return True, {'error': str(e)}


# ============================================================
# FEATURE FLAG CHECKING
# ============================================================

def require_feature(feature_name: str):
    """
    Decorator to require tenant to have specific feature enabled.
    
    Usage:
        @app.get("/api/v1/ai/analyze")
        @require_feature("ai")
        async def analyze(tenant: TenantContext = Depends(get_tenant_context)):
            # This endpoint only accessible if tenant has 'ai' feature
            pass
    """
    def decorator(func):
        async def wrapper(*args, **kwargs):
            # Extract tenant from kwargs (injected by Depends)
            tenant = kwargs.get('tenant')
            if not tenant:
                # Try to get from request
                request = kwargs.get('request')
                if request and hasattr(request.state, 'tenant'):
                    tenant = request.state.tenant
            
            if not tenant:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Tenant context not available"
                )
            
            if not tenant.has_feature(feature_name):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Feature '{feature_name}' not enabled for tenant '{tenant.tenant_name}'",
                    headers={
                        "X-Feature-Required": feature_name,
                        "X-Subscription-Tier": tenant.subscription_tier
                    }
                )
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator


# ============================================================
# USAGE EXAMPLE
# ============================================================

"""
Example usage in main.py:

from tenant_middleware import TenantIsolationMiddleware, get_tenant_context, require_feature

# Add middleware
app.add_middleware(TenantIsolationMiddleware, db_pool=db_pool)

# Use in routes
@app.get("/api/v1/projects")
async def get_projects(
    tenant: TenantContext = Depends(get_tenant_context),
    db: asyncpg.Connection = Depends(get_db)
):
    # Automatically filtered by tenant
    projects = await db.fetch(
        "SELECT * FROM projects WHERE tenant_id = $1",
        tenant.tenant_id
    )
    return projects

# Feature-gated endpoint
@app.get("/api/v1/ai/predict")
@require_feature("ai")
async def ai_prediction(tenant: TenantContext = Depends(get_tenant_context)):
    # Only accessible if tenant has 'ai' feature enabled
    return {"prediction": "..."}
"""
