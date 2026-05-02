"""
Identity and Role Engine
Created: March 5, 2026
Purpose: User management, role-based access control, JWT authentication, multi-tenant isolation
"""

import asyncio
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any, Tuple
from enum import Enum
import hashlib
import secrets
import re
from dataclasses import dataclass
import jwt
import bcrypt
import logging

logger = logging.getLogger(__name__)


# ============================================================================
# ENUMS
# ============================================================================

class UserType(Enum):
    """User type classifications"""
    CITIZEN = "citizen"
    EMPLOYEE = "employee"
    MUNICIPALITY_STAFF = "municipality_staff"
    GOVERNMENT_AGENCY_STAFF = "government_agency_staff"
    OPERATOR = "operator"
    ADMINISTRATOR = "administrator"
    EXECUTIVE = "executive"


class UserStatus(Enum):
    """User account status"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
    PENDING_VERIFICATION = "pending_verification"
    LOCKED = "locked"


class PermissionAction(Enum):
    """Permission action types"""
    READ = "read"
    WRITE = "write"
    DELETE = "delete"
    MANAGE = "manage"
    EXECUTE = "execute"
    APPROVE = "approve"


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class User:
    """User entity"""
    user_id: str
    tenant_id: str
    name: str
    email: str
    phone: Optional[str]
    user_type: UserType
    status: UserStatus
    roles: List[str] = None
    permissions: List[str] = None
    created_at: datetime = None
    last_login_at: datetime = None
    metadata: Dict[str, Any] = None


@dataclass
class Role:
    """Role entity"""
    role_id: str
    tenant_id: Optional[str]
    role_name: str
    display_name: str
    description: str
    permissions: List[str] = None
    is_system_role: bool = False
    created_at: datetime = None


@dataclass
class Permission:
    """Permission entity"""
    permission_id: str
    permission_name: str
    display_name: str
    resource_type: str
    action: PermissionAction
    scope: str
    risk_level: str


@dataclass
class AuthToken:
    """Authentication token"""
    access_token: str
    refresh_token: str
    token_type: str = "Bearer"
    expires_in: int = 3600


# ============================================================================
# IDENTITY ENGINE CLASS
# ============================================================================

class IdentityEngine:
    """
    Core identity and role management engine
    
    Features:
    - User CRUD operations
    - Role and permission management
    - JWT token generation and validation
    - Password hashing and verification
    - Multi-tenant isolation
    - Session management
    """
    
    def __init__(self, db_pool, jwt_secret: str, jwt_algorithm: str = "HS256"):
        """
        Initialize identity engine
        
        Args:
            db_pool: PostgreSQL connection pool
            jwt_secret: Secret key for JWT token signing
            jwt_algorithm: JWT signing algorithm (default: HS256)
        """
        self.db_pool = db_pool
        self.jwt_secret = jwt_secret
        self.jwt_algorithm = jwt_algorithm
        self.token_expiry_minutes = 60  # 1 hour
        self.refresh_token_expiry_days = 30  # 30 days
        
        logger.info("Identity Engine initialized")
    
    
    # ========================================================================
    # USER MANAGEMENT
    # ========================================================================
    
    async def create_user(
        self,
        tenant_id: str,
        name: str,
        email: str,
        password: str,
        user_type: UserType = UserType.CITIZEN,
        phone: Optional[str] = None,
        national_id: Optional[str] = None,
        metadata: Optional[Dict] = None
    ) -> User:
        """
        Create new user
        
        Args:
            tenant_id: Tenant identifier
            name: User full name
            email: User email address
            password: Plain text password (will be hashed)
            user_type: User classification
            phone: Phone number (optional)
            national_id: National ID/Iqama (optional)
            metadata: Additional user metadata (optional)
        
        Returns:
            User: Created user object
        
        Raises:
            ValueError: If email already exists or validation fails
        """
        # Validate email
        if not self._validate_email(email):
            raise ValueError(f"Invalid email format: {email}")
        
        # Validate phone (if provided)
        if phone and not self._validate_phone(phone):
            raise ValueError(f"Invalid phone format: {phone}")
        
        # Hash password
        password_hash, password_salt = self._hash_password(password)
        
        async with self.db_pool.acquire() as conn:
            # Check if email already exists
            existing = await conn.fetchval(
                "SELECT user_id FROM users WHERE email = $1",
                email
            )
            if existing:
                raise ValueError(f"User with email {email} already exists")
            
            # Insert user
            user_id = await conn.fetchval("""
                INSERT INTO users (
                    tenant_id, name, email, phone, national_id,
                    user_type, password_hash, password_salt,
                    status, metadata
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
                RETURNING user_id
            """, tenant_id, name, email, phone, national_id,
                user_type.value, password_hash, password_salt,
                UserStatus.PENDING_VERIFICATION.value, metadata or {})
            
            # Assign default role
            await self._assign_default_role(user_id, tenant_id, user_type)
            
            # Audit log
            await self._log_audit(
                user_id=None,
                action='user_created',
                entity_type='user',
                entity_id=user_id,
                tenant_id=tenant_id,
                metadata={'email': email, 'user_type': user_type.value}
            )
            
            logger.info(f"User created: {email} (ID: {user_id})")
            
            # Fetch and return complete user
            return await self.get_user(user_id)
    
    
    async def get_user(self, user_id: str, include_roles: bool = True) -> Optional[User]:
        """
        Get user by ID
        
        Args:
            user_id: User identifier
            include_roles: Include user's roles and permissions
        
        Returns:
            User object or None if not found
        """
        async with self.db_pool.acquire() as conn:
            # Get user
            row = await conn.fetchrow("""
                SELECT 
                    user_id, tenant_id,
                    COALESCE(full_name, username, email) AS name,
                    email, phone,
                    is_active, created_at, last_login,
                    metadata
                FROM users
                WHERE user_id = $1
            """, user_id)
            
            if not row:
                return None
            
            # Get roles and permissions
            roles = []
            permissions = []
            
            if include_roles:
                role_rows = await conn.fetch("""
                    SELECT DISTINCT r.role_name
                    FROM user_roles ur
                    JOIN roles r ON ur.role_id = r.role_id
                    WHERE ur.user_id = $1 AND ur.is_active = TRUE
                    AND (ur.expires_at IS NULL OR ur.expires_at > NOW())
                """, user_id)
                roles = [r['role_name'] for r in role_rows]

                try:
                    perm_rows = await conn.fetch("""
                        SELECT permission_name
                        FROM get_user_permissions($1)
                    """, user_id)
                    permissions = [p['permission_name'] for p in perm_rows]
                except Exception as e:
                    # Fallback for deployments missing get_user_permissions() DB function.
                    logger.warning(f"get_user_permissions() unavailable, using roles.permissions fallback: {e}")
                    perm_rows = await conn.fetch("""
                        SELECT DISTINCT p.permission_name
                        FROM user_roles ur
                        JOIN roles r ON ur.role_id = r.role_id
                        LEFT JOIN LATERAL jsonb_array_elements_text(COALESCE(r.permissions, '[]'::jsonb)) rp(permission_code) ON TRUE
                        LEFT JOIN permissions p ON p.permission_code = rp.permission_code
                        WHERE ur.user_id = $1
                          AND ur.is_active = TRUE
                          AND (ur.expires_at IS NULL OR ur.expires_at > NOW())
                          AND p.permission_name IS NOT NULL
                    """, user_id)
                    permissions = [p['permission_name'] for p in perm_rows]
            
            return User(
                user_id=str(row['user_id']),
                tenant_id=str(row['tenant_id']),
                name=row['name'],
                email=row['email'],
                phone=row['phone'],
                user_type=UserType.OPERATOR,
                status=UserStatus.ACTIVE if row['is_active'] else UserStatus.INACTIVE,
                roles=roles,
                permissions=permissions,
                created_at=row['created_at'],
                last_login_at=row['last_login'],
                metadata=row['metadata']
            )
    
    
    async def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email address"""
        async with self.db_pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT user_id FROM users WHERE email = $1",
                email
            )
            if row:
                return await self.get_user(str(row['user_id']))
            return None
    
    
    async def update_user(
        self,
        user_id: str,
        updates: Dict[str, Any]
    ) -> User:
        """
        Update user information
        
        Args:
            user_id: User identifier
            updates: Dictionary of fields to update
        
        Returns:
            Updated user object
        """
        allowed_fields = {
            'name', 'phone', 'national_id', 'department',
            'job_title', 'organization', 'language',
            'notification_preferences', 'metadata'
        }
        
        # Filter to allowed fields
        updates = {k: v for k, v in updates.items() if k in allowed_fields}
        
        if not updates:
            return await self.get_user(user_id)
        
        # Build UPDATE query
        set_clause = ", ".join([f"{k} = ${i+2}" for i, k in enumerate(updates.keys())])
        query = f"UPDATE users SET {set_clause}, updated_at = NOW() WHERE user_id = $1"
        
        async with self.db_pool.acquire() as conn:
            await conn.execute(query, user_id, *updates.values())
            
            # Audit log
            await self._log_audit(
                user_id=user_id,
                action='user_updated',
                entity_type='user',
                entity_id=user_id,
                metadata={'fields_updated': list(updates.keys())}
            )
            
            logger.info(f"User updated: {user_id}")
            
            return await self.get_user(user_id)
    
    
    async def update_user_status(
        self,
        user_id: str,
        status: UserStatus,
        updated_by: Optional[str] = None
    ) -> User:
        """Update user status (active, suspended, locked, etc.)"""
        async with self.db_pool.acquire() as conn:
            await conn.execute("""
                UPDATE users
                SET status = $1, updated_at = NOW(), updated_by = $2
                WHERE user_id = $3
            """, status.value, updated_by, user_id)
            
            # Audit log
            await self._log_audit(
                user_id=updated_by,
                action='user_status_changed',
                entity_type='user',
                entity_id=user_id,
                metadata={'new_status': status.value}
            )
            
            logger.info(f"User status updated: {user_id} -> {status.value}")
            
            return await self.get_user(user_id)
    
    
    async def list_users(
        self,
        tenant_id: Optional[str] = None,
        user_type: Optional[UserType] = None,
        status: Optional[UserStatus] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[User]:
        """
        List users with filters
        
        Args:
            tenant_id: Filter by tenant (optional)
            user_type: Filter by user type (optional)
            status: Filter by status (optional)
            limit: Maximum results to return
            offset: Results offset for pagination
        
        Returns:
            List of users
        """
        conditions = []
        params = []
        param_count = 1
        
        if tenant_id:
            conditions.append(f"tenant_id = ${param_count}")
            params.append(tenant_id)
            param_count += 1
        
        if user_type:
            conditions.append(f"user_type = ${param_count}")
            params.append(user_type.value)
            param_count += 1
        
        if status:
            conditions.append(f"status = ${param_count}")
            params.append(status.value)
            param_count += 1
        
        where_clause = " AND ".join(conditions) if conditions else "TRUE"
        
        query = f"""
            SELECT user_id FROM users
            WHERE {where_clause}
            ORDER BY created_at DESC
            LIMIT ${param_count} OFFSET ${param_count + 1}
        """
        params.extend([limit, offset])
        
        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch(query, *params)
            users = []
            for row in rows:
                user = await self.get_user(str(row['user_id']))
                if user:
                    users.append(user)
            return users
    
    
    # ========================================================================
    # AUTHENTICATION
    # ========================================================================
    
    async def authenticate(
        self,
        email: str,
        password: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> Tuple[User, AuthToken]:
        """
        Authenticate user with email and password
        
        Args:
            email: User email
            password: Plain text password
            ip_address: Client IP address (optional)
            user_agent: Client user agent (optional)
        
        Returns:
            Tuple of (User, AuthToken)
        
        Raises:
            ValueError: If authentication fails
        """
        async with self.db_pool.acquire() as conn:
            # Get user
            row = await conn.fetchrow("""
                SELECT 
                    user_id, tenant_id, password_hash, password_salt,
                    is_active, failed_login_attempts, locked_until
                FROM users
                WHERE email = $1
            """, email)
            
            if not row:
                logger.warning(f"Authentication failed: user not found ({email})")
                raise ValueError("Invalid email or password")
            
            user_id = str(row['user_id'])
            tenant_id = str(row['tenant_id'])

            # Check temporary lock
            if row['locked_until'] and row['locked_until'] > datetime.now():
                logger.warning(f"Authentication failed: account locked ({email})")
                raise ValueError("Account is temporarily locked. Please try again later.")

            # Check if account is active
            if not row['is_active']:
                logger.warning(f"Authentication failed: inactive account ({email})")
                raise ValueError("Account is inactive")
            
            # Verify password
            if not self._verify_password(password, row['password_hash'], row['password_salt']):
                # Increment failed attempts
                failed_attempts = row['failed_login_attempts'] + 1
                
                if failed_attempts >= 5:
                    # Lock account for 30 minutes
                    locked_until = datetime.now() + timedelta(minutes=30)
                    await conn.execute("""
                        UPDATE users
                        SET 
                            failed_login_attempts = $1,
                            locked_until = $2
                        WHERE user_id = $3
                    """, failed_attempts, locked_until, user_id)
                    
                    logger.warning(f"Account locked due to failed attempts: {email}")
                    raise ValueError("Too many failed attempts. Account locked for 30 minutes.")
                else:
                    await conn.execute("""
                        UPDATE users
                        SET failed_login_attempts = $1
                        WHERE user_id = $2
                    """, failed_attempts, user_id)
                
                logger.warning(f"Authentication failed: invalid password ({email})")
                raise ValueError("Invalid email or password")

            # Successful login: clear lock counters and update last login
            await conn.execute("""
                UPDATE users
                SET failed_login_attempts = 0,
                    locked_until = NULL,
                    last_login = NOW()
                WHERE user_id = $1
            """, user_id)
            
            # Generate tokens
            access_token = self._generate_jwt_token(user_id, tenant_id)
            refresh_token = self._generate_refresh_token()
            
            # Create session
            session_id = await self._create_session(
                user_id=user_id,
                tenant_id=tenant_id,
                access_token=access_token,
                refresh_token=refresh_token,
                ip_address=ip_address,
                user_agent=user_agent
            )
            
            # Get user
            user = await self.get_user(user_id)
            
            # Create auth token
            auth_token = AuthToken(
                access_token=access_token,
                refresh_token=refresh_token,
                expires_in=self.token_expiry_minutes * 60
            )
            
            logger.info(f"User authenticated: {email} (Session: {session_id})")
            
            return user, auth_token
    
    
    async def validate_token(self, token: str) -> Optional[Dict[str, Any]]:
        """
        Validate JWT token
        
        Args:
            token: JWT access token
        
        Returns:
            Token payload if valid, None if invalid
        """
        try:
            payload = jwt.decode(
                token,
                self.jwt_secret,
                algorithms=[self.jwt_algorithm]
            )
            
            # Check expiration
            exp = payload.get('exp', 0)
            if exp < datetime.now().timestamp():
                logger.debug(f"Token expired: {token[:20]}...")
                return None
            
            # Verify session is still active
            user_id = payload.get('user_id')
            token_hash = self._hash_token(token)
            
            async with self.db_pool.acquire() as conn:
                session = await conn.fetchrow("""
                    SELECT session_id FROM user_sessions
                    WHERE token_hash = $1
                      AND user_id = $2
                      AND is_active = TRUE
                      AND expires_at > NOW()
                """, token_hash, user_id)
                
                if not session:
                    logger.debug(f"Token session not found or expired: {user_id}")
                    return None
                
                # Update last activity
                await conn.execute("""
                    UPDATE user_sessions
                    SET last_activity_at = NOW()
                    WHERE session_id = $1
                """, session['session_id'])
            
            return payload
        
        except jwt.InvalidTokenError as e:
            logger.debug(f"Invalid token: {e}")
            return None
    
    
    async def refresh_access_token(self, refresh_token: str) -> AuthToken:
        """
        Refresh access token using refresh token
        
        Args:
            refresh_token: Refresh token
        
        Returns:
            New AuthToken
        
        Raises:
            ValueError: If refresh token is invalid
        """
        refresh_token_hash = self._hash_token(refresh_token)
        
        async with self.db_pool.acquire() as conn:
            session = await conn.fetchrow("""
                SELECT user_id, tenant_id, session_id
                FROM user_sessions
                WHERE refresh_token_hash = $1
                  AND is_active = TRUE
                  AND expires_at > NOW()
            """, refresh_token_hash)
            
            if not session:
                raise ValueError("Invalid or expired refresh token")
            
            user_id = str(session['user_id'])
            tenant_id = str(session['tenant_id'])
            
            # Generate new tokens
            new_access_token = self._generate_jwt_token(user_id, tenant_id)
            new_refresh_token = self._generate_refresh_token()
            
            # Update session
            await conn.execute("""
                UPDATE user_sessions
                SET 
                    token_hash = $1,
                    refresh_token_hash = $2,
                    expires_at = NOW() + INTERVAL '24 hours',
                    last_activity_at = NOW()
                WHERE session_id = $3
            """, self._hash_token(new_access_token),
                self._hash_token(new_refresh_token),
                session['session_id'])
            
            logger.info(f"Access token refreshed: {user_id}")
            
            return AuthToken(
                access_token=new_access_token,
                refresh_token=new_refresh_token,
                expires_in=self.token_expiry_minutes * 60
            )
    
    
    async def revoke_token(self, token: str, revoked_by: Optional[str] = None):
        """Revoke access token (logout)"""
        token_hash = self._hash_token(token)
        
        async with self.db_pool.acquire() as conn:
            await conn.execute("""
                UPDATE user_sessions
                SET 
                    is_active = FALSE,
                    revoked_at = NOW(),
                    revoked_by = $1
                WHERE token_hash = $2
            """, revoked_by, token_hash)
            
            logger.info(f"Token revoked: {token[:20]}...")
    
    
    # ========================================================================
    # ROLE MANAGEMENT
    # ========================================================================
    
    async def create_role(
        self,
        role_name: str,
        display_name: str,
        description: str,
        tenant_id: Optional[str] = None,
        parent_role_id: Optional[str] = None,
        permissions: Optional[List[str]] = None
    ) -> Role:
        """
        Create new role
        
        Args:
            role_name: Unique role identifier (snake_case)
            display_name: Human-readable role name
            description: Role description
            tenant_id: Tenant ID (None for system-wide roles)
            parent_role_id: Parent role for hierarchy (optional)
            permissions: List of permission names to assign (optional)
        
        Returns:
            Created Role object
        """
        # Validate role name format
        if not re.match(r'^[a-z][a-z0-9_]*$', role_name):
            raise ValueError(f"Invalid role name format: {role_name}")
        
        async with self.db_pool.acquire() as conn:
            # Check if role exists
            existing = await conn.fetchval("""
                SELECT role_id FROM roles
                WHERE role_name = $1 AND (tenant_id = $2 OR (tenant_id IS NULL AND $2 IS NULL))
            """, role_name, tenant_id)
            
            if existing:
                raise ValueError(f"Role {role_name} already exists")
            
            # Insert role
            role_id = await conn.fetchval("""
                INSERT INTO roles (
                    tenant_id, role_name, display_name, description, parent_role_id
                ) VALUES ($1, $2, $3, $4, $5)
                RETURNING role_id
            """, tenant_id, role_name, display_name, description, parent_role_id)
            
            # Assign permissions
            if permissions:
                await self.assign_permissions_to_role(str(role_id), permissions)
            
            logger.info(f"Role created: {role_name} (ID: {role_id})")
            
            return await self.get_role(str(role_id))
    
    
    async def get_role(self, role_id: str) -> Optional[Role]:
        """Get role by ID"""
        async with self.db_pool.acquire() as conn:
            row = await conn.fetchrow("""
                SELECT 
                    r.role_id, r.tenant_id, r.role_name, r.display_name,
                    r.description, r.is_system_role, r.created_at,
                    array_agg(p.permission_name) FILTER (WHERE p.permission_name IS NOT NULL) as permissions
                FROM roles r
                LEFT JOIN role_permissions rp ON r.role_id = rp.role_id AND rp.is_granted = TRUE
                LEFT JOIN permissions p ON rp.permission_id = p.permission_id
                WHERE r.role_id = $1
                GROUP BY r.role_id, r.tenant_id, r.role_name, r.display_name,
                         r.description, r.is_system_role, r.created_at
            """, role_id)
            
            if not row:
                return None
            
            return Role(
                role_id=str(row['role_id']),
                tenant_id=str(row['tenant_id']) if row['tenant_id'] else None,
                role_name=row['role_name'],
                display_name=row['display_name'],
                description=row['description'],
                permissions=row['permissions'] or [],
                is_system_role=row['is_system_role'],
                created_at=row['created_at']
            )
    
    
    async def list_roles(
        self,
        tenant_id: Optional[str] = None,
        include_system_roles: bool = True
    ) -> List[Role]:
        """List roles"""
        async with self.db_pool.acquire() as conn:
            if tenant_id:
                if include_system_roles:
                    condition = "(tenant_id = $1 OR tenant_id IS NULL)"
                    params = [tenant_id]
                else:
                    condition = "tenant_id = $1"
                    params = [tenant_id]
            else:
                condition = "tenant_id IS NULL"
                params = []
            
            query = f"""
                SELECT role_id FROM roles
                WHERE {condition}
                ORDER BY role_level, role_name
            """
            
            rows = await conn.fetch(query, *params)
            roles = []
            for row in rows:
                role = await self.get_role(str(row['role_id']))
                if role:
                    roles.append(role)
            return roles
    
    
    async def assign_role_to_user(
        self,
        user_id: str,
        role_id: str,
        assigned_by: Optional[str] = None,
        expires_at: Optional[datetime] = None
    ):
        """Assign role to user"""
        async with self.db_pool.acquire() as conn:
            await conn.execute(
                "SELECT assign_role_to_user($1, $2, $3, $4)",
                user_id, role_id, assigned_by, expires_at
            )
            
            logger.info(f"Role assigned: {role_id} -> User {user_id}")
    
    
    async def revoke_role_from_user(
        self,
        user_id: str,
        role_id: str,
        revoked_by: Optional[str] = None
    ):
        """Revoke role from user"""
        async with self.db_pool.acquire() as conn:
            await conn.execute(
                "SELECT revoke_role_from_user($1, $2, $3)",
                user_id, role_id, revoked_by
            )
            
            logger.info(f"Role revoked: {role_id} from User {user_id}")
    
    
    # ========================================================================
    # PERMISSION MANAGEMENT
    # ========================================================================
    
    async def assign_permissions_to_role(
        self,
        role_id: str,
        permission_names: List[str]
    ):
        """Assign multiple permissions to role"""
        async with self.db_pool.acquire() as conn:
            for perm_name in permission_names:
                # Get permission ID
                perm_id = await conn.fetchval(
                    "SELECT permission_id FROM permissions WHERE permission_name = $1",
                    perm_name
                )
                
                if not perm_id:
                    logger.warning(f"Permission not found: {perm_name}")
                    continue
                
                # Assign permission
                await conn.execute("""
                    INSERT INTO role_permissions (role_id, permission_id, is_granted)
                    VALUES ($1, $2, TRUE)
                    ON CONFLICT (role_id, permission_id) DO NOTHING
                """, role_id, perm_id)
            
            logger.info(f"Permissions assigned to role {role_id}: {permission_names}")
    
    
    async def check_permission(
        self,
        user_id: str,
        permission_name: str,
        tenant_id: Optional[str] = None
    ) -> bool:
        """
        Check if user has specific permission
        
        Args:
            user_id: User identifier
            permission_name: Permission to check (e.g., 'projects:read')
            tenant_id: Tenant context (optional)
        
        Returns:
            True if user has permission, False otherwise
        """
        async with self.db_pool.acquire() as conn:
            result = await conn.fetchval(
                "SELECT user_has_permission($1, $2, $3)",
                user_id, permission_name, tenant_id
            )
            return result or False
    
    
    async def get_user_permissions(self, user_id: str) -> List[str]:
        """Get all permissions for user"""
        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT permission_name FROM get_user_permissions($1)",
                user_id
            )
            return [row['permission_name'] for row in rows]
    
    
    async def list_permissions(
        self,
        permission_group: Optional[str] = None
    ) -> List[Permission]:
        """List all available permissions"""
        async with self.db_pool.acquire() as conn:
            if permission_group:
                query = """
                    SELECT * FROM permissions
                    WHERE permission_group = $1
                    ORDER BY resource_type, action
                """
                params = [permission_group]
            else:
                query = """
                    SELECT * FROM permissions
                    ORDER BY resource_type, action
                """
                params = []
            
            rows = await conn.fetch(query, *params)
            
            return [
                Permission(
                    permission_id=str(row['permission_id']),
                    permission_name=row['permission_name'],
                    display_name=row['display_name'],
                    resource_type=row['resource_type'],
                    action=PermissionAction(row['action']),
                    scope=row['scope'],
                    risk_level=row['risk_level']
                )
                for row in rows
            ]
    
    
    # ========================================================================
    # PRIVATE HELPERS
    # ========================================================================
    
    def _hash_password(self, password: str) -> Tuple[str, str]:
        """Hash password with PBKDF2-SHA256 (Government Standard)"""
        import hashlib, secrets
        salt = secrets.token_hex(16)
        password_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000).hex()
        return password_hash, salt
    
    
    def _verify_password(self, password: str, password_hash: str, salt: str) -> bool:
        """Verify password against hash using PBKDF2-SHA256 (Primary) or Bcrypt (Legacy)"""
        try:
            import hashlib
            # Try PBKDF2-SHA256 first (New standard)
            computed = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000).hex()
            if computed == password_hash:
                return True
            
            # Fallback for Bcrypt (Old accounts)
            if password_hash.startswith('$2b$') or password_hash.startswith('$2a$'):
                return bcrypt.checkpw(
                    password.encode('utf-8'),
                    password_hash.encode('utf-8')
                )
            
            return False
            
        except Exception as e:
            logger.error(f"Password verification error: {e}")
            return False
    
    
    def _generate_jwt_token(self, user_id: str, tenant_id: str) -> str:
        """Generate JWT access token"""
        now = datetime.now()
        exp = now + timedelta(minutes=self.token_expiry_minutes)
        
        payload = {
            'user_id': user_id,
            'tenant_id': tenant_id,
            'iat': int(now.timestamp()),
            'exp': int(exp.timestamp()),
            'type': 'access'
        }
        
        token = jwt.encode(payload, self.jwt_secret, algorithm=self.jwt_algorithm)
        return token
    
    
    def _generate_refresh_token(self) -> str:
        """Generate refresh token"""
        return secrets.token_urlsafe(32)
    
    
    def _hash_token(self, token: str) -> str:
        """Hash token for storage"""
        return hashlib.sha256(token.encode()).hexdigest()
    
    
    async def _create_session(
        self,
        user_id: str,
        tenant_id: str,
        access_token: str,
        refresh_token: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> str:
        """Create user session"""
        token_hash = self._hash_token(access_token)
        refresh_token_hash = self._hash_token(refresh_token)
        
        async with self.db_pool.acquire() as conn:
            try:
                session_id = await conn.fetchval(
                    "SELECT create_user_session($1, $2, $3, $4, $5, NOW() + INTERVAL '24 hours')",
                    user_id, token_hash, refresh_token_hash, ip_address, user_agent
                )
                return str(session_id)
            except Exception as e:
                # Some deployments do not include create_user_session() helper.
                # Fallback to direct insert in user_sessions.
                logger.warning(f"create_user_session() unavailable, using direct insert fallback: {e}")
                session_id = await conn.fetchval(
                    """
                    INSERT INTO user_sessions (
                        user_id,
                        tenant_id,
                        token_hash,
                        refresh_token_hash,
                        ip_address,
                        user_agent,
                        expires_at,
                        is_active
                    ) VALUES (
                        $1::uuid,
                        $2::uuid,
                        $3,
                        $4,
                        $5::inet,
                        $6,
                        NOW() + INTERVAL '24 hours',
                        TRUE
                    )
                    RETURNING session_id
                    """,
                    user_id,
                    tenant_id,
                    token_hash,
                    refresh_token_hash,
                    ip_address,
                    user_agent,
                )
                return str(session_id)
    
    
    async def _assign_default_role(
        self,
        user_id: str,
        tenant_id: str,
        user_type: UserType
    ):
        """Assign default role based on user type"""
        role_mapping = {
            UserType.CITIZEN: 'citizen',
            UserType.EMPLOYEE: 'employee',
            UserType.MUNICIPALITY_STAFF: 'employee',
            UserType.GOVERNMENT_AGENCY_STAFF: 'employee',
            UserType.OPERATOR: 'operator',
            UserType.ADMINISTRATOR: 'system_admin',
            UserType.EXECUTIVE: 'analyst'
        }
        
        role_name = role_mapping.get(user_type, 'citizen')
        
        async with self.db_pool.acquire() as conn:
            role_id = await conn.fetchval(
                "SELECT role_id FROM roles WHERE role_name = $1 AND is_default_role = TRUE LIMIT 1",
                role_name
            )
            
            if role_id:
                await self.assign_role_to_user(user_id, str(role_id))
    
    
    async def _log_audit(
        self,
        action: str,
        entity_type: str,
        entity_id: str,
        user_id: Optional[str] = None,
        tenant_id: Optional[str] = None,
        metadata: Optional[Dict] = None,
        ip_address: Optional[str] = None
    ):
        """Log audit event"""
        async with self.db_pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO identity_audit_log (
                    user_id, action, entity_type, entity_id,
                    tenant_id, metadata, ip_address
                ) VALUES ($1, $2, $3, $4, $5, $6, $7)
            """, user_id, action, entity_type, entity_id,
                tenant_id, metadata, ip_address)
    
    
    def _validate_email(self, email: str) -> bool:
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    
    def _validate_phone(self, phone: str) -> bool:
        """Validate phone format"""
        pattern = r'^\+?[0-9]{10,15}$'
        return re.match(pattern, phone) is not None


# ============================================================================
# GLOBAL INSTANCE
# ============================================================================

_identity_engine_instance = None


def initialize_identity_engine(db_pool, jwt_secret: str) -> IdentityEngine:
    """Initialize global identity engine instance"""
    global _identity_engine_instance
    _identity_engine_instance = IdentityEngine(db_pool, jwt_secret)
    logger.info("Global identity engine initialized")
    return _identity_engine_instance


def get_identity_engine() -> IdentityEngine:
    """Get global identity engine instance"""
    if _identity_engine_instance is None:
        raise RuntimeError("Identity engine not initialized. Call initialize_identity_engine() first.")
    return _identity_engine_instance
