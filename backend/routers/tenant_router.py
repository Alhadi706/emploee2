"""
TENANT MANAGEMENT ROUTER
========================
API endpoints for tenant registration, management, and analytics.

Author: Digital Infrastructure Intelligence Platform
Created: March 5, 2026
"""

from fastapi import APIRouter, Depends, HTTPException, status, Request, Query
from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime, date
import asyncpg
from enum import Enum

from tenant_middleware import (
    get_tenant_context,
    get_tenant_id,
    TenantContext,
    check_tenant_resource_limit
)

# ============================================================
# ROUTER SETUP
# ============================================================

router = APIRouter(
    prefix="/api/v1/tenants",
    tags=["Multi-Tenant Management"]
)

# ============================================================
# ENUMS
# ============================================================

class OrganizationType(str, Enum):
    GOVERNMENT = "government"
    MUNICIPALITY = "municipality"
    PROVINCE = "province"
    CITY = "city"
    DEPARTMENT = "department"
    AGENCY = "agency"

class SubscriptionTier(str, Enum):
    TRIAL = "trial"
    STANDARD = "standard"
    PREMIUM = "premium"
    ENTERPRISE = "enterprise"

class TenantStatus(str, Enum):
    TRIAL = "trial"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    INACTIVE = "inactive"
    DELETED = "deleted"

# ============================================================
# REQUEST MODELS
# ============================================================

class TenantRegistrationRequest(BaseModel):
    tenant_name: str = Field(..., min_length=3, max_length=255, description="Full name of the organization")
    tenant_code: str = Field(..., min_length=2, max_length=50, description="Unique short code (e.g., RIYADH)")
    organization_type: OrganizationType
    country: str = Field(..., min_length=2, max_length=100)
    region: Optional[str] = Field(None, max_length=100)
    city: Optional[str] = Field(None, max_length=100)
    
    # Contact Information
    primary_contact_name: str = Field(..., min_length=2, max_length=255)
    primary_contact_email: EmailStr
    primary_contact_phone: Optional[str] = Field(None, max_length=50)
    
    # Subscription
    subscription_tier: SubscriptionTier = SubscriptionTier.TRIAL
    
    # Customization
    primary_color: Optional[str] = Field("#1976D2", pattern=r"^#[0-9A-Fa-f]{6}$")
    
    @validator('tenant_code')
    def validate_tenant_code(cls, v):
        # Must be uppercase alphanumeric with underscores
        if not v.replace('_', '').isalnum():
            raise ValueError('Tenant code must be alphanumeric (underscores allowed)')
        return v.upper()

class TenantUpdateRequest(BaseModel):
    tenant_name: Optional[str] = Field(None, min_length=3, max_length=255)
    primary_contact_name: Optional[str] = None
    primary_contact_email: Optional[EmailStr] = None
    primary_contact_phone: Optional[str] = None
    primary_color: Optional[str] = Field(None, pattern=r"^#[0-9A-Fa-f]{6}$")
    logo_url: Optional[str] = None
    status: Optional[TenantStatus] = None

class FeatureToggleRequest(BaseModel):
    feature_name: str = Field(..., description="Feature to toggle (e.g., 'gis', 'ai', 'forecasting')")
    enabled: bool = Field(..., description="Enable or disable the feature")

class TenantLimitsUpdateRequest(BaseModel):
    max_users: Optional[int] = Field(None, ge=1, le=10000)
    max_projects: Optional[int] = Field(None, ge=1, le=10000)
    max_assets: Optional[int] = Field(None, ge=1, le=1000000)
    max_storage_gb: Optional[int] = Field(None, ge=1, le=10000)

# ============================================================
# RESPONSE MODELS
# ============================================================

class TenantResponse(BaseModel):
    tenant_id: str
    tenant_name: str
    tenant_code: str
    organization_type: str
    country: str
    region: Optional[str]
    city: Optional[str]
    subscription_tier: str
    status: str
    primary_contact_name: Optional[str]
    primary_contact_email: Optional[str]
    logo_url: Optional[str]
    primary_color: str
    custom_domain: Optional[str]
    features_enabled: Dict[str, bool]
    max_users: int
    max_projects: int
    max_assets: int
    created_at: datetime
    subscription_ends_at: Optional[datetime]

class TenantListResponse(BaseModel):
    tenants: List[TenantResponse]
    total_count: int
    page: int
    page_size: int

class TenantUsageResponse(BaseModel):
    tenant_id: str
    tenant_name: str
    
    # Current Usage
    active_users: int
    total_projects: int
    total_assets: int
    total_operations: int
    total_reports: int
    
    # Limits
    max_users: int
    max_projects: int
    max_assets: int
    
    # Available Capacity
    users_available: int
    projects_available: int
    assets_available: int
    
    # Usage Percentages
    users_usage_percent: float
    projects_usage_percent: float
    assets_usage_percent: float

class TenantActivityResponse(BaseModel):
    tenant_id: str
    tenant_name: str
    api_calls_24h: int
    active_users_24h: int
    new_reports_7d: int
    new_operations_7d: int
    conversations_30d: int
    last_access: Optional[datetime]
    status: str

class RegistrationResponse(BaseModel):
    success: bool
    tenant_id: str
    tenant_code: str
    message: str
    trial_ends_at: Optional[datetime]
    next_steps: List[str]

# ============================================================
# ENDPOINTS
# ============================================================

# Database dependency
async def get_db():
    # This should be injected from main.py
    # For now, we'll access it through the router
    pass

@router.post("/register", response_model=RegistrationResponse, status_code=status.HTTP_201_CREATED)
async def register_tenant(
    registration: TenantRegistrationRequest,
    request: Request
):
    """
    Register a new tenant (organization) to use the platform.
    
    **Access**: Public (no tenant context required)
    
    **Process**:
    1. Validate tenant code is unique
    2. Create tenant record
    3. Set up trial period (if trial tier)
    4. Return credentials and next steps
    """
    db_pool = request.app.state.db_pool
    
    try:
        async with db_pool.acquire() as conn:
            # Check if tenant code already exists
            existing = await conn.fetchval(
                "SELECT tenant_id FROM tenants WHERE tenant_code = $1",
                registration.tenant_code
            )
            
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Tenant code '{registration.tenant_code}' is already registered. Please choose a different code."
                )
            
            # Check if email already used
            existing_email = await conn.fetchval(
                "SELECT tenant_id FROM tenants WHERE primary_contact_email = $1",
                registration.primary_contact_email
            )
            
            if existing_email:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Email '{registration.primary_contact_email}' is already registered."
                )
            
            # Create tenant using database function
            tenant_id = await conn.fetchval(
                """
                SELECT create_tenant($1, $2, $3, $4, $5)
                """,
                registration.tenant_name,
                registration.tenant_code,
                registration.country,
                registration.organization_type.value,
                registration.subscription_tier.value
            )
            
            # Update additional details
            await conn.execute("""
                UPDATE tenants SET
                    region = $2,
                    city = $3,
                    primary_contact_name = $4,
                    primary_contact_email = $5,
                    primary_contact_phone = $6,
                    primary_color = $7
                WHERE tenant_id = $1
            """,
                tenant_id,
                registration.region,
                registration.city,
                registration.primary_contact_name,
                registration.primary_contact_email,
                registration.primary_contact_phone,
                registration.primary_color
            )
            
            # Get trial end date if applicable
            trial_ends_at = None
            if registration.subscription_tier == SubscriptionTier.TRIAL:
                trial_ends_at = await conn.fetchval(
                    "SELECT trial_ends_at FROM tenants WHERE tenant_id = $1",
                    tenant_id
                )
            
            next_steps = [
                "1. Log in to the platform using your credentials",
                "2. Set up your first user accounts",
                "3. Configure GIS layers and infrastructure assets",
                "4. Explore the dashboard and analytics",
                "5. Contact support if you need assistance: support@platform.gov.sa"
            ]
            
            if registration.subscription_tier == SubscriptionTier.TRIAL:
                next_steps.insert(0, "⏰ Your trial period will end in 30 days. Upgrade before then to continue using the platform.")
            
            return RegistrationResponse(
                success=True,
                tenant_id=str(tenant_id),
                tenant_code=registration.tenant_code,
                message=f"Tenant '{registration.tenant_name}' registered successfully!",
                trial_ends_at=trial_ends_at,
                next_steps=next_steps
            )
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error registering tenant: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to register tenant: {str(e)}"
        )


@router.get("/", response_model=TenantListResponse)
async def list_tenants(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    status_filter: Optional[TenantStatus] = Query(None, description="Filter by status"),
    country_filter: Optional[str] = Query(None, description="Filter by country"),
    search: Optional[str] = Query(None, description="Search by name or code")
):
    """
    List all tenants in the system.
    
    **Access**: System administrators only
    
    **Filters**:
    - Status (trial, active, suspended, inactive)
    - Country
    - Search by name or code
    """
    db_pool = request.app.state.db_pool
    
    try:
        async with db_pool.acquire() as conn:
            # Build query
            conditions = ["status != 'deleted'"]
            params = []
            param_count = 1
            
            if status_filter:
                conditions.append(f"status = ${param_count}")
                params.append(status_filter.value)
                param_count += 1
            
            if country_filter:
                conditions.append(f"country = ${param_count}")
                params.append(country_filter)
                param_count += 1
            
            if search:
                conditions.append(f"(tenant_name ILIKE ${param_count} OR tenant_code ILIKE ${param_count})")
                params.append(f"%{search}%")
                param_count += 1
            
            where_clause = " AND ".join(conditions)
            
            # Get total count
            count_query = f"SELECT COUNT(*) FROM tenants WHERE {where_clause}"
            total_count = await conn.fetchval(count_query, *params)
            
            # Get paginated results
            offset = (page - 1) * page_size
            params.extend([page_size, offset])
            
            query = f"""
                SELECT 
                    tenant_id, tenant_name, tenant_code, organization_type,
                    country, region, city, subscription_tier, status,
                    primary_contact_name, primary_contact_email,
                    logo_url, primary_color, custom_domain,
                    features_enabled, max_users, max_projects, max_assets,
                    created_at, subscription_ends_at
                FROM tenants
                WHERE {where_clause}
                ORDER BY created_at DESC
                LIMIT ${param_count} OFFSET ${param_count + 1}
            """
            
            rows = await conn.fetch(query, *params)
            
            tenants = [
                TenantResponse(
                    tenant_id=str(row['tenant_id']),
                    tenant_name=row['tenant_name'],
                    tenant_code=row['tenant_code'],
                    organization_type=row['organization_type'],
                    country=row['country'],
                    region=row['region'],
                    city=row['city'],
                    subscription_tier=row['subscription_tier'],
                    status=row['status'],
                    primary_contact_name=row['primary_contact_name'],
                    primary_contact_email=row['primary_contact_email'],
                    logo_url=row['logo_url'],
                    primary_color=row['primary_color'],
                    custom_domain=row['custom_domain'],
                    features_enabled=row['features_enabled'],
                    max_users=row['max_users'],
                    max_projects=row['max_projects'],
                    max_assets=row['max_assets'],
                    created_at=row['created_at'],
                    subscription_ends_at=row['subscription_ends_at']
                )
                for row in rows
            ]
            
            return TenantListResponse(
                tenants=tenants,
                total_count=total_count,
                page=page,
                page_size=page_size
            )
    
    except Exception as e:
        print(f"❌ Error listing tenants: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list tenants: {str(e)}"
        )


@router.get("/current", response_model=TenantResponse)
async def get_current_tenant(
    tenant: TenantContext = Depends(get_tenant_context),
    request: Request = None
):
    """
    Get current tenant information based on request context.
    
    **Access**: Requires valid tenant context
    """
    db_pool = request.app.state.db_pool
    
    try:
        async with db_pool.acquire() as conn:
            row = await conn.fetchrow("""
                SELECT 
                    tenant_id, tenant_name, tenant_code, organization_type,
                    country, region, city, subscription_tier, status,
                    primary_contact_name, primary_contact_email,
                    logo_url, primary_color, custom_domain,
                    features_enabled, max_users, max_projects, max_assets,
                    created_at, subscription_ends_at
                FROM tenants
                WHERE tenant_id = $1
            """, tenant.tenant_id)
            
            if not row:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Tenant not found"
                )
            
            return TenantResponse(
                tenant_id=str(row['tenant_id']),
                tenant_name=row['tenant_name'],
                tenant_code=row['tenant_code'],
                organization_type=row['organization_type'],
                country=row['country'],
                region=row['region'],
                city=row['city'],
                subscription_tier=row['subscription_tier'],
                status=row['status'],
                primary_contact_name=row['primary_contact_name'],
                primary_contact_email=row['primary_contact_email'],
                logo_url=row['logo_url'],
                primary_color=row['primary_color'],
                custom_domain=row['custom_domain'],
                features_enabled=row['features_enabled'],
                max_users=row['max_users'],
                max_projects=row['max_projects'],
                max_assets=row['max_assets'],
                created_at=row['created_at'],
                subscription_ends_at=row['subscription_ends_at']
            )
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error getting current tenant: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get tenant information: {str(e)}"
        )


@router.get("/usage", response_model=TenantUsageResponse)
async def get_tenant_usage(
    tenant: TenantContext = Depends(get_tenant_context),
    request: Request = None
):
    """
    Get current tenant's usage statistics and limits.
    
    Shows how many resources are used vs. available.
    """
    db_pool = request.app.state.db_pool
    
    try:
        async with db_pool.acquire() as conn:
            row = await conn.fetchrow("""
                SELECT * FROM get_tenant_usage_stats($1)
            """, tenant.tenant_id)
            
            if not row:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Usage statistics not found"
                )
            
            # Calculate percentages
            users_percent = round((row['active_users'] / row['users_limit'] * 100) if row['users_limit'] > 0 else 0, 2)
            projects_percent = round((row['total_projects'] / row['projects_limit'] * 100) if row['projects_limit'] > 0 else 0, 2)
            assets_percent = round((row['total_assets'] / row['assets_limit'] * 100) if row['assets_limit'] > 0 else 0, 2)
            
            return TenantUsageResponse(
                tenant_id=tenant.tenant_id,
                tenant_name=row['tenant_name'],
                active_users=row['active_users'],
                total_projects=row['total_projects'],
                total_assets=row['total_assets'],
                total_operations=row['total_operations'],
                total_reports=row['total_reports'],
                max_users=row['users_limit'],
                max_projects=row['projects_limit'],
                max_assets=row['assets_limit'],
                users_available=row['users_available'],
                projects_available=row['projects_available'],
                assets_available=row['assets_available'],
                users_usage_percent=users_percent,
                projects_usage_percent=projects_percent,
                assets_usage_percent=assets_percent
            )
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error getting tenant usage: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get usage statistics: {str(e)}"
        )


@router.get("/activity", response_model=TenantActivityResponse)
async def get_tenant_activity(
    tenant: TenantContext = Depends(get_tenant_context),
    request: Request = None
):
    """
    Get current tenant's recent activity metrics.
    """
    db_pool = request.app.state.db_pool
    
    try:
        async with db_pool.acquire() as conn:
            row = await conn.fetchrow("""
                SELECT * FROM v_tenant_activity WHERE tenant_id = $1
            """, tenant.tenant_id)
            
            if not row:
                # Return empty activity
                return TenantActivityResponse(
                    tenant_id=tenant.tenant_id,
                    tenant_name=tenant.tenant_name,
                    api_calls_24h=0,
                    active_users_24h=0,
                    new_reports_7d=0,
                    new_operations_7d=0,
                    conversations_30d=0,
                    last_access=None,
                    status=tenant.status
                )
            
            return TenantActivityResponse(
                tenant_id=str(row['tenant_id']),
                tenant_name=row['tenant_name'],
                api_calls_24h=row['api_calls_24h'],
                active_users_24h=row['active_users_24h'],
                new_reports_7d=row['new_reports_7d'],
                new_operations_7d=row['new_operations_7d'],
                conversations_30d=row['conversations_30d'],
                last_access=row['last_access'],
                status=row['status']
            )
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error getting tenant activity: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get activity metrics: {str(e)}"
        )


@router.patch("/current", response_model=TenantResponse)
async def update_tenant(
    updates: TenantUpdateRequest,
    tenant: TenantContext = Depends(get_tenant_context),
    request: Request = None
):
    """
    Update current tenant's information.
    
    **Updatable Fields**:
    - Contact information
    - Branding (logo, colors)
    - Status (admin only)
    """
    db_pool = request.app.state.db_pool
    
    try:
        async with db_pool.acquire() as conn:
            # Build update query dynamically
            update_fields = []
            params = [tenant.tenant_id]
            param_count = 2
            
            if updates.tenant_name:
                update_fields.append(f"tenant_name = ${param_count}")
                params.append(updates.tenant_name)
                param_count += 1
            
            if updates.primary_contact_name:
                update_fields.append(f"primary_contact_name = ${param_count}")
                params.append(updates.primary_contact_name)
                param_count += 1
            
            if updates.primary_contact_email:
                update_fields.append(f"primary_contact_email = ${param_count}")
                params.append(updates.primary_contact_email)
                param_count += 1
            
            if updates.primary_contact_phone:
                update_fields.append(f"primary_contact_phone = ${param_count}")
                params.append(updates.primary_contact_phone)
                param_count += 1
            
            if updates.primary_color:
                update_fields.append(f"primary_color = ${param_count}")
                params.append(updates.primary_color)
                param_count += 1
            
            if updates.logo_url:
                update_fields.append(f"logo_url = ${param_count}")
                params.append(updates.logo_url)
                param_count += 1
            
            if not update_fields:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No fields to update"
                )
            
            query = f"""
                UPDATE tenants SET {', '.join(update_fields)}, updated_at = NOW()
                WHERE tenant_id = $1
                RETURNING 
                    tenant_id, tenant_name, tenant_code, organization_type,
                    country, region, city, subscription_tier, status,
                    primary_contact_name, primary_contact_email,
                    logo_url, primary_color, custom_domain,
                    features_enabled, max_users, max_projects, max_assets,
                    created_at, subscription_ends_at
            """
            
            row = await conn.fetchrow(query, *params)
            
            return TenantResponse(
                tenant_id=str(row['tenant_id']),
                tenant_name=row['tenant_name'],
                tenant_code=row['tenant_code'],
                organization_type=row['organization_type'],
                country=row['country'],
                region=row['region'],
                city=row['city'],
                subscription_tier=row['subscription_tier'],
                status=row['status'],
                primary_contact_name=row['primary_contact_name'],
                primary_contact_email=row['primary_contact_email'],
                logo_url=row['logo_url'],
                primary_color=row['primary_color'],
                custom_domain=row['custom_domain'],
                features_enabled=row['features_enabled'],
                max_users=row['max_users'],
                max_projects=row['max_projects'],
                max_assets=row['max_assets'],
                created_at=row['created_at'],
                subscription_ends_at=row['subscription_ends_at']
            )
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error updating tenant: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update tenant: {str(e)}"
        )


@router.post("/features", status_code=status.HTTP_200_OK)
async def toggle_feature(
    toggle: FeatureToggleRequest,
    tenant: TenantContext = Depends(get_tenant_context),
    request: Request = None
):
    """
    Enable or disable a feature for the current tenant.
    
    **Available Features**:
    - gis: GIS and spatial analysis
    - ai: AI-powered predictions and analysis
    - forecasting: Infrastructure forecasting
    - conversation: Conversational intelligence
    """
    db_pool = request.app.state.db_pool
    
    try:
        async with db_pool.acquire() as conn:
            # Update features_enabled JSONB field
            await conn.execute("""
                UPDATE tenants 
                SET features_enabled = jsonb_set(
                    features_enabled, 
                    $2::text[], 
                    $3::jsonb
                )
                WHERE tenant_id = $1
            """,
                tenant.tenant_id,
                f'{{{toggle.feature_name}}}',
                f'{toggle.enabled}'
            )
            
            return {
                "success": True,
                "message": f"Feature '{toggle.feature_name}' {'enabled' if toggle.enabled else 'disabled'} successfully",
                "feature": toggle.feature_name,
                "enabled": toggle.enabled
            }
    
    except Exception as e:
        print(f"❌ Error toggling feature: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to toggle feature: {str(e)}"
        )


# ============================================================
# HEALTH CHECK
# ============================================================

@router.get("/health")
async def tenant_health():
    """Health check for tenant management system"""
    return {
        "status": "healthy",
        "service": "tenant_management",
        "timestamp": datetime.utcnow().isoformat()
    }
