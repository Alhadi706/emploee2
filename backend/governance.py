"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🛡️ GOVERNANCE & AUDIT MODULE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Light governance layer for role-based access control and audit logging

DESIGN PRINCIPLES:
  ✅ Minimal overhead - No complex workflows
  ✅ Three roles only - ADMIN, OPERATOR, VIEWER
  ✅ API-level enforcement - Fast and simple
  ✅ Audit everything critical - Write operations + AI queries
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncpg
import logging
from typing import Optional, Dict, List, Any
from enum import Enum
from datetime import datetime
from functools import wraps
from fastapi import HTTPException, Request, status

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ROLE DEFINITIONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class UserRole(str, Enum):
    """System roles with increasing privilege levels"""
    VIEWER = "VIEWER"       # Read-only access (analytics, queries)
    OPERATOR = "OPERATOR"   # Read + Write (create projects, upload data)
    ADMIN = "ADMIN"         # Full access (manage users, system config)


class ActionType(str, Enum):
    """Types of actions for audit logging"""
    READ = "READ"
    WRITE = "WRITE"
    DELETE = "DELETE"
    AI_QUERY = "AI_QUERY"
    AUTH = "AUTH"
    ADMIN = "ADMIN"


# Role hierarchy for permission checks
ROLE_HIERARCHY = {
    UserRole.VIEWER: 1,
    UserRole.OPERATOR: 2,
    UserRole.ADMIN: 3
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# AUDIT LOG SCHEMA INITIALIZATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def init_governance_schema(pool: asyncpg.Pool):
    """Create governance schema and audit_log table"""
    async with pool.acquire() as conn:
        # Create schema
        await conn.execute("""
            CREATE SCHEMA IF NOT EXISTS governance;
        """)
        
        # Create audit_log table
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS governance.audit_log (
                id BIGSERIAL PRIMARY KEY,
                timestamp TIMESTAMP DEFAULT NOW(),
                user_id VARCHAR(255) NOT NULL,
                user_role VARCHAR(50),
                action_type VARCHAR(50) NOT NULL,
                endpoint VARCHAR(500),
                method VARCHAR(10),
                request_body JSONB,
                response_status INTEGER,
                ip_address VARCHAR(100),
                metadata JSONB,
                duration_ms INTEGER,
                created_at TIMESTAMP DEFAULT NOW()
            );
            
            CREATE INDEX IF NOT EXISTS idx_audit_log_timestamp ON governance.audit_log(timestamp DESC);
            CREATE INDEX IF NOT EXISTS idx_audit_log_user_id ON governance.audit_log(user_id);
            CREATE INDEX IF NOT EXISTS idx_audit_log_action_type ON governance.audit_log(action_type);
            CREATE INDEX IF NOT EXISTS idx_audit_log_endpoint ON governance.audit_log(endpoint);
        """)
        
        # Create user_roles table
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS governance.user_roles (
                id SERIAL PRIMARY KEY,
                user_id VARCHAR(255) UNIQUE NOT NULL,
                username VARCHAR(255),
                role VARCHAR(50) NOT NULL DEFAULT 'VIEWER',
                granted_by VARCHAR(255),
                granted_at TIMESTAMP DEFAULT NOW(),
                is_active BOOLEAN DEFAULT TRUE,
                metadata JSONB,
                created_at TIMESTAMP DEFAULT NOW(),
                updated_at TIMESTAMP DEFAULT NOW()
            );
            
            CREATE INDEX IF NOT EXISTS idx_user_roles_user_id ON governance.user_roles(user_id);
            CREATE INDEX IF NOT EXISTS idx_user_roles_role ON governance.user_roles(role);
            CREATE INDEX IF NOT EXISTS idx_user_roles_active ON governance.user_roles(is_active);
        """)
        
        # Create default admin user if not exists
        await conn.execute("""
            INSERT INTO governance.user_roles (user_id, username, role, granted_by)
            VALUES ('admin', 'System Administrator', 'ADMIN', 'SYSTEM')
            ON CONFLICT (user_id) DO NOTHING;
        """)
        
        logger.info("✅ Governance schema initialized successfully")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# USER ROLE MANAGEMENT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def get_user_role(pool: asyncpg.Pool, user_id: str) -> UserRole:
    """Get role for a user (default: VIEWER)"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT role FROM governance.user_roles
            WHERE user_id = $1 AND is_active = TRUE
        """, user_id)
        
        if row:
            return UserRole(row['role'])
        else:
            # Default role for unknown users
            return UserRole.VIEWER


async def set_user_role(
    pool: asyncpg.Pool,
    user_id: str,
    role: UserRole,
    granted_by: str,
    username: str = None,
    metadata: Dict = None
) -> bool:
    """Assign or update a user's role"""
    import json
    async with pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO governance.user_roles (user_id, username, role, granted_by, metadata)
            VALUES ($1, $2, $3, $4, $5)
            ON CONFLICT (user_id) DO UPDATE
            SET role = EXCLUDED.role,
                granted_by = EXCLUDED.granted_by,
                updated_at = NOW()
        """, user_id, username, role.value, granted_by, json.dumps(metadata or {}))
        
        logger.info(f"✅ Assigned role {role.value} to user {user_id}")
        return True


async def list_users_with_roles(pool: asyncpg.Pool) -> List[Dict]:
    """List all users with their roles"""
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT user_id, username, role, granted_by, granted_at, is_active
            FROM governance.user_roles
            ORDER BY granted_at DESC
        """)
        
        return [dict(row) for row in rows]


async def revoke_user_access(pool: asyncpg.Pool, user_id: str, revoked_by: str) -> bool:
    """Deactivate a user's access"""
    async with pool.acquire() as conn:
        await conn.execute("""
            UPDATE governance.user_roles
            SET is_active = FALSE, updated_at = NOW()
            WHERE user_id = $1
        """, user_id)
        
        logger.info(f"✅ Revoked access for user {user_id} by {revoked_by}")
        return True


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PERMISSION CHECKS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def can_read(user_role: UserRole) -> bool:
    """Check if user can read data (all roles can read)"""
    return True


def can_write(user_role: UserRole) -> bool:
    """Check if user can write data (OPERATOR and ADMIN)"""
    return ROLE_HIERARCHY[user_role] >= ROLE_HIERARCHY[UserRole.OPERATOR]


def can_delete(user_role: UserRole) -> bool:
    """Check if user can delete data (OPERATOR and ADMIN)"""
    return ROLE_HIERARCHY[user_role] >= ROLE_HIERARCHY[UserRole.OPERATOR]


def can_manage_users(user_role: UserRole) -> bool:
    """Check if user can manage other users (ADMIN only)"""
    return user_role == UserRole.ADMIN


def can_access_admin(user_role: UserRole) -> bool:
    """Check if user can access admin functions (ADMIN only)"""
    return user_role == UserRole.ADMIN


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# AUDIT LOGGING
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def log_action(
    pool: asyncpg.Pool,
    user_id: str,
    action_type: ActionType,
    endpoint: str = None,
    method: str = None,
    user_role: UserRole = None,
    request_body: Dict = None,
    response_status: int = None,
    ip_address: str = None,
    metadata: Dict = None,
    duration_ms: int = None
):
    """Log an action to the audit log"""
    import json
    try:
        async with pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO governance.audit_log 
                (user_id, user_role, action_type, endpoint, method, request_body, 
                 response_status, ip_address, metadata, duration_ms)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
            """, 
            user_id, 
            user_role.value if user_role else None,
            action_type.value,
            endpoint,
            method,
            json.dumps(request_body) if request_body else None,
            response_status,
            ip_address,
            json.dumps(metadata) if metadata else None,
            duration_ms)
    except Exception as e:
        # Don't fail the request if logging fails
        logger.error(f"❌ Failed to log action: {e}")


async def get_audit_logs(
    pool: asyncpg.Pool,
    user_id: str = None,
    action_type: ActionType = None,
    limit: int = 100,
    offset: int = 0
) -> List[Dict]:
    """Query audit logs with optional filters"""
    import json
    async with pool.acquire() as conn:
        query = """
            SELECT id, timestamp, user_id, user_role, action_type, endpoint, method,
                   request_body, response_status, ip_address, metadata, duration_ms
            FROM governance.audit_log
            WHERE 1=1
        """
        params = []
        param_idx = 1
        
        if user_id:
            query += f" AND user_id = ${param_idx}"
            params.append(user_id)
            param_idx += 1
        
        if action_type:
            query += f" AND action_type = ${param_idx}"
            params.append(action_type.value)
            param_idx += 1
        
        query += f" ORDER BY timestamp DESC LIMIT ${param_idx} OFFSET ${param_idx + 1}"
        params.extend([limit, offset])
        
        rows = await conn.fetch(query, *params)
        
        # Parse JSON fields back to dicts
        result = []
        for row in rows:
            log = dict(row)
            if log.get('request_body'):
                log['request_body'] = json.loads(log['request_body']) if isinstance(log['request_body'], str) else log['request_body']
            if log.get('metadata'):
                log['metadata'] = json.loads(log['metadata']) if isinstance(log['metadata'], str) else log['metadata']
            result.append(log)
        
        return result


async def get_audit_statistics(pool: asyncpg.Pool, days: int = 7) -> Dict[str, Any]:
    """Get audit statistics for the last N days"""
    async with pool.acquire() as conn:
        stats = {}
        
        # Total actions by type
        rows = await conn.fetch("""
            SELECT action_type, COUNT(*) as count
            FROM governance.audit_log
            WHERE timestamp > NOW() - INTERVAL '%s days'
            GROUP BY action_type
            ORDER BY count DESC
        """ % days)
        stats['by_action_type'] = {row['action_type']: row['count'] for row in rows}
        
        # Most active users
        rows = await conn.fetch("""
            SELECT user_id, user_role, COUNT(*) as action_count
            FROM governance.audit_log
            WHERE timestamp > NOW() - INTERVAL '%s days'
            GROUP BY user_id, user_role
            ORDER BY action_count DESC
            LIMIT 10
        """ % days)
        stats['top_users'] = [dict(row) for row in rows]
        
        # Write operations count
        write_count = await conn.fetchval("""
            SELECT COUNT(*) FROM governance.audit_log
            WHERE action_type IN ('WRITE', 'DELETE')
            AND timestamp > NOW() - INTERVAL '%s days'
        """ % days)
        stats['write_operations'] = write_count
        
        # AI query count
        ai_count = await conn.fetchval("""
            SELECT COUNT(*) FROM governance.audit_log
            WHERE action_type = 'AI_QUERY'
            AND timestamp > NOW() - INTERVAL '%s days'
        """ % days)
        stats['ai_queries'] = ai_count
        
        return stats


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# HELPER FUNCTIONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def extract_user_id_from_request(request: Request) -> str:
    """Extract user_id from request (query param, header, or body)"""
    # Try query parameter
    user_id = request.query_params.get('user_id')
    if user_id:
        return user_id
    
    # Try header
    user_id = request.headers.get('X-User-ID')
    if user_id:
        return user_id
    
    # Default to anonymous
    return "anonymous"


def get_client_ip(request: Request) -> str:
    """Get client IP address from request"""
    # Check for forwarded IP first (if behind proxy)
    forwarded = request.headers.get('X-Forwarded-For')
    if forwarded:
        return forwarded.split(',')[0].strip()
    
    # Fall back to direct client IP
    if request.client:
        return request.client.host
    
    return "unknown"


def _normalize_role_name(raw_role: Optional[str]) -> str:
    """Normalize incoming role labels to a stable uppercase form."""
    role = str(raw_role or "").strip().upper()
    if not role:
        return UserRole.VIEWER.value

    # Keep governance roles + common HR/API labels used by existing routers.
    if role in {"ADMIN", "OPERATOR", "VIEWER", "HR", "EMPLOYEE", "EXECUTIVE"}:
        return role
    return UserRole.VIEWER.value


async def get_current_user(request: Request) -> Dict[str, str]:
    """
    FastAPI dependency for current user context.

    This is a minimal compatibility layer required by routers importing
    get_current_user from governance.py.
    """
    user_id = extract_user_id_from_request(request)
    header_role = request.headers.get("X-User-Role") or request.headers.get("X-Role")
    tenant_id = request.headers.get("X-Tenant-ID") or "aaaaaaaa-0000-4000-a000-000000000001"

    if header_role:
        role = _normalize_role_name(header_role)
        return {"user_id": user_id, "role": role, "tenant_id": tenant_id}

    role = UserRole.VIEWER.value
    try:
        from db import get_pool
        pool = get_pool()
        if pool is not None:
            db_role = await get_user_role(pool, user_id)
            role = _normalize_role_name(getattr(db_role, "value", db_role))
    except Exception as e:
        # Keep auth compatibility path non-blocking.
        logger.debug(f"get_current_user fallback to VIEWER for {user_id}: {e}")

    return {"user_id": user_id, "role": role, "tenant_id": tenant_id}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ROLE-BASED ACCESS DECORATORS (for FastAPI endpoints)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def require_role(minimum_role: UserRole):
    """
    Decorator to enforce minimum role requirement for an endpoint
    
    Usage:
        @router.post("/projects")
        @require_role(UserRole.OPERATOR)
        async def create_project(...):
            pass
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract request from kwargs or args
            request = kwargs.get('request') or next((arg for arg in args if isinstance(arg, Request)), None)
            
            if not request:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Request object not found"
                )
            
            # Get user_id from request
            user_id = extract_user_id_from_request(request)
            
            # Get user role from database
            from db import get_pool
            pool = get_pool()
            user_role = await get_user_role(pool, user_id)
            
            # Check if user has sufficient permissions
            if ROLE_HIERARCHY[user_role] < ROLE_HIERARCHY[minimum_role]:
                await log_action(
                    pool,
                    user_id=user_id,
                    action_type=ActionType.AUTH,
                    endpoint=str(request.url.path),
                    method=request.method,
                    user_role=user_role,
                    response_status=403,
                    ip_address=get_client_ip(request),
                    metadata={"reason": "insufficient_permissions", "required_role": minimum_role.value}
                )
                
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Access denied. Requires {minimum_role.value} role or higher. Your role: {user_role.value}"
                )
            
            # Store user info in request state for later use
            request.state.user_id = user_id
            request.state.user_role = user_role
            
            return await func(*args, **kwargs)
        
        return wrapper
    return decorator


def require_write_access():
    """Shortcut decorator for write operations (OPERATOR or ADMIN)"""
    return require_role(UserRole.OPERATOR)


def require_admin():
    """Shortcut decorator for admin operations (ADMIN only)"""
    return require_role(UserRole.ADMIN)
