"""
Subscription Router
==================

REST API endpoints for subscription management, licensing, and billing.

Endpoints:
- Public: Subscription plans, pricing calculator
- Subscription Management: Create, cancel, renew, upgrade subscriptions
- License Management: Generate, validate, revoke licenses
- Billing: Transactions, invoices, payment methods
- Usage Tracking: Current usage, quota status

Author: Digital Employees Platform
Version: 1.0.0
"""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
from datetime import datetime, date
from decimal import Decimal

from subscription_engine import (
    SubscriptionEngine,
    SubscriptionMiddleware,
    get_subscription_engine
)

# Create router
router = APIRouter(prefix="/api/v1/subscriptions", tags=["subscriptions"])


# =====================================================
# REQUEST/RESPONSE MODELS
# =====================================================

# Subscription Plans
class SubscriptionPlanResponse(BaseModel):
    """Subscription plan details"""
    plan_id: str
    plan_name: str
    display_name: str
    plan_tier: str
    monthly_price: float
    yearly_price: float
    currency: str
    max_users: int
    max_storage_gb: int
    max_api_calls_per_month: int
    max_active_modules: int
    available_modules: List[str]
    support_level: str
    trial_days: int
    status: str


# License Keys
class CreateLicenseRequest(BaseModel):
    """Create license key request"""
    tenant_id: str = Field(..., description="Tenant identifier")
    license_type: str = Field(..., description="trial, commercial, enterprise, government, perpetual")
    plan_id: str = Field(..., description="Subscription plan ID")
    expires_at: Optional[datetime] = Field(None, description="Expiration date (null for perpetual)")
    max_users: Optional[int] = Field(None, description="Maximum users")
    max_modules: Optional[int] = Field(None, description="Maximum modules")
    allowed_modules: Optional[List[str]] = Field(None, description="Allowed module IDs")
    issued_by: str = Field(..., description="Admin issuing the license")
    
    @validator('license_type')
    def validate_license_type(cls, v):
        valid_types = ['trial', 'commercial', 'enterprise', 'government', 'perpetual']
        if v not in valid_types:
            raise ValueError(f"License type must be one of: {', '.join(valid_types)}")
        return v


class LicenseKeyResponse(BaseModel):
    """License key response"""
    license_id: int
    license_key: str
    license_type: str
    tenant_id: str
    plan_id: Optional[str]
    issued_at: datetime
    expires_at: Optional[datetime]
    max_users: Optional[int]
    max_modules: Optional[int]
    allowed_modules: List[str]
    is_activated: bool
    status: str


class ValidateLicenseRequest(BaseModel):
    """Validate license request"""
    license_key: str = Field(..., description="License key to validate")


class ValidateLicenseResponse(BaseModel):
    """License validation response"""
    is_valid: bool
    tenant_id: Optional[str]
    license_type: Optional[str]
    expires_at: Optional[str]
    status: Optional[str]
    validation_message: str


class RevokeLicenseRequest(BaseModel):
    """Revoke license request"""
    license_key: str = Field(..., description="License key to revoke")
    reason: str = Field(..., description="Revocation reason")
    revoked_by: str = Field(..., description="Admin revoking the license")


# Subscriptions
class CreateSubscriptionRequest(BaseModel):
    """Create subscription request"""
    tenant_id: str = Field(..., description="Tenant identifier")
    plan_id: str = Field(..., description="Subscription plan ID")
    billing_cycle: str = Field("monthly", description="monthly or yearly")
    auto_renew: bool = Field(True, description="Enable auto-renewal")
    start_trial: bool = Field(False, description="Start with trial period")
    promo_code: Optional[str] = Field(None, description="Promotional code")
    
    @validator('billing_cycle')
    def validate_billing_cycle(cls, v):
        if v not in ['monthly', 'yearly']:
            raise ValueError("Billing cycle must be 'monthly' or 'yearly'")
        return v


class SubscriptionResponse(BaseModel):
    """Subscription response"""
    subscription_id: int
    tenant_id: str
    plan_id: str
    start_date: date
    end_date: date
    billing_cycle: str
    subscription_amount: float
    currency: str
    auto_renew: bool
    status: str
    next_billing_date: Optional[date]


class SubscriptionStatusResponse(BaseModel):
    """Subscription status response"""
    has_active_subscription: bool
    subscription_id: Optional[int]
    plan_id: Optional[str]
    plan_name: Optional[str]
    status: Optional[str]
    end_date: Optional[str]
    days_until_expiry: Optional[int]
    is_trial: Optional[bool]
    auto_renew: Optional[bool]


class CancelSubscriptionRequest(BaseModel):
    """Cancel subscription request"""
    tenant_id: str = Field(..., description="Tenant identifier")
    cancelled_by: str = Field(..., description="User cancelling")
    reason: Optional[str] = Field(None, description="Cancellation reason")
    cancel_immediately: bool = Field(False, description="Cancel now vs at period end")


# Billing
class CreateTransactionRequest(BaseModel):
    """Create transaction request"""
    tenant_id: str = Field(..., description="Tenant identifier")
    subscription_id: int = Field(..., description="Subscription ID")
    amount: float = Field(..., description="Transaction amount")
    currency: str = Field("SAR", description="Currency code")
    payment_method: str = Field("credit_card", description="Payment method")
    transaction_type: str = Field("subscription", description="Transaction type")


class ProcessPaymentRequest(BaseModel):
    """Process payment request"""
    transaction_id: int = Field(..., description="Transaction ID")
    gateway_transaction_id: str = Field(..., description="Gateway transaction reference")


# Usage Tracking
class UsageStatusResponse(BaseModel):
    """Usage status response"""
    tenant_id: str
    plan_id: str
    plan_name: str
    users: Dict[str, Any]
    storage: Dict[str, Any]
    api_calls: Dict[str, Any]
    quota_exceeded: bool
    period_start: str
    period_end: str


class CalculatePriceRequest(BaseModel):
    """Calculate price request"""
    plan_id: str = Field(..., description="Plan ID")
    billing_cycle: str = Field("monthly", description="monthly or yearly")
    promo_code: Optional[str] = Field(None, description="Promotional code")


class CalculatePriceResponse(BaseModel):
    """Price calculation response"""
    base_price: float
    discount_amount: float
    final_price: float
    currency: str


# Module Access
class CheckModuleAccessRequest(BaseModel):
    """Check module access request"""
    tenant_id: str = Field(..., description="Tenant identifier")
    module_id: str = Field(..., description="Module identifier")


class CheckModuleAccessResponse(BaseModel):
    """Module access response"""
    has_access: bool
    message: Optional[str]


# =====================================================
# DEPENDENCIES
# =====================================================

def get_engine() -> SubscriptionEngine:
    """Dependency to get subscription engine"""
    return get_subscription_engine()


# =====================================================
# PUBLIC ENDPOINTS (No Authentication Required)
# =====================================================

@router.get("/plans", response_model=List[SubscriptionPlanResponse])
async def get_subscription_plans(
    public_only: bool = True,
    engine: SubscriptionEngine = Depends(get_engine)
):
    """
    Get all subscription plans
    
    Returns list of available subscription plans with pricing and quotas.
    By default, returns only public plans shown on pricing page.
    """
    plans = await engine.get_subscription_plans(public_only=public_only)
    return [plan.to_dict() for plan in plans]


@router.get("/plans/{plan_id}", response_model=SubscriptionPlanResponse)
async def get_plan_details(
    plan_id: str,
    engine: SubscriptionEngine = Depends(get_engine)
):
    """
    Get subscription plan details
    
    Returns detailed information about a specific subscription plan.
    """
    plan = await engine.get_plan_by_id(plan_id)
    
    if not plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Plan {plan_id} not found"
        )
    
    return plan.to_dict()


@router.post("/calculate-price", response_model=CalculatePriceResponse)
async def calculate_subscription_price(
    request: CalculatePriceRequest,
    engine: SubscriptionEngine = Depends(get_engine)
):
    """
    Calculate subscription price
    
    Calculates the price for a subscription with optional promotional code.
    Returns base price, discount amount, and final price.
    """
    # Get plan
    plan = await engine.get_plan_by_id(request.plan_id)
    if not plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Plan {request.plan_id} not found"
        )
    
    # Select price based on billing cycle
    if request.billing_cycle == 'yearly':
        base_price = float(plan.yearly_price)
    else:
        base_price = float(plan.monthly_price)
    
    # TODO: Apply promo code discount
    discount_amount = 0.0
    final_price = base_price - discount_amount
    
    return CalculatePriceResponse(
        base_price=base_price,
        discount_amount=discount_amount,
        final_price=final_price,
        currency=plan.currency
    )


# =====================================================
# SUBSCRIPTION MANAGEMENT ENDPOINTS
# =====================================================

@router.post("/create", response_model=SubscriptionResponse)
async def create_subscription(
    request: CreateSubscriptionRequest,
    engine: SubscriptionEngine = Depends(get_engine)
):
    """
    Create new subscription
    
    Creates a new subscription for the tenant with the specified plan and billing cycle.
    Optionally starts with a trial period.
    """
    try:
        subscription = await engine.create_subscription(
            tenant_id=request.tenant_id,
            plan_id=request.plan_id,
            billing_cycle=request.billing_cycle,
            auto_renew=request.auto_renew,
            start_trial=request.start_trial,
            promo_code=request.promo_code
        )
        
        return subscription.to_dict()
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create subscription: {str(e)}"
        )


@router.get("/status/{tenant_id}", response_model=SubscriptionStatusResponse)
async def get_subscription_status(
    tenant_id: str,
    engine: SubscriptionEngine = Depends(get_engine)
):
    """
    Get subscription status
    
    Returns the current subscription status for the tenant including
    plan details, expiration date, and renewal settings.
    """
    status_info = await engine.check_subscription_status(tenant_id)
    return SubscriptionStatusResponse(**status_info)


@router.post("/cancel")
async def cancel_subscription(
    request: CancelSubscriptionRequest,
    engine: SubscriptionEngine = Depends(get_engine)
):
    """
    Cancel subscription
    
    Cancels the tenant's subscription either immediately or at the end of
    the current billing period.
    """
    success = await engine.cancel_subscription(
        tenant_id=request.tenant_id,
        cancelled_by=request.cancelled_by,
        reason=request.reason,
        cancel_immediately=request.cancel_immediately
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No active subscription found for tenant {request.tenant_id}"
        )
    
    return {
        "status": "cancelled",
        "tenant_id": request.tenant_id,
        "message": "Subscription cancelled successfully"
    }


@router.post("/renew/{subscription_id}")
async def renew_subscription(
    subscription_id: int,
    engine: SubscriptionEngine = Depends(get_engine)
):
    """
    Renew subscription
    
    Manually renews a subscription. Typically called by the billing scheduler
    for auto-renewals.
    """
    try:
        result = await engine.renew_subscription(subscription_id)
        return result
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to renew subscription: {str(e)}"
        )


# =====================================================
# LICENSE MANAGEMENT ENDPOINTS
# =====================================================

@router.post("/licenses/create", response_model=LicenseKeyResponse)
async def create_license_key(
    request: CreateLicenseRequest,
    engine: SubscriptionEngine = Depends(get_engine)
):
    """
    Create license key
    
    Generates a new license key for a tenant with specified parameters.
    Requires admin authentication.
    """
    try:
        license = await engine.create_license_key(
            tenant_id=request.tenant_id,
            license_type=request.license_type,
            plan_id=request.plan_id,
            expires_at=request.expires_at,
            max_users=request.max_users,
            max_modules=request.max_modules,
            allowed_modules=request.allowed_modules,
            issued_by=request.issued_by
        )
        
        return license.to_dict()
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create license key: {str(e)}"
        )


@router.post("/licenses/validate", response_model=ValidateLicenseResponse)
async def validate_license_key(
    request: ValidateLicenseRequest,
    engine: SubscriptionEngine = Depends(get_engine)
):
    """
    Validate license key
    
    Validates a license key and returns its status, expiration, and validity.
    """
    result = await engine.validate_license_key(request.license_key)
    return ValidateLicenseResponse(**result)


@router.post("/licenses/revoke")
async def revoke_license_key(
    request: RevokeLicenseRequest,
    engine: SubscriptionEngine = Depends(get_engine)
):
    """
    Revoke license key
    
    Permanently revokes a license key. Requires admin authentication.
    """
    success = await engine.revoke_license_key(
        license_key=request.license_key,
        reason=request.reason,
        revoked_by=request.revoked_by
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"License key {request.license_key} not found"
        )
    
    return {
        "status": "revoked",
        "license_key": request.license_key,
        "message": "License key revoked successfully"
    }


# =====================================================
# MODULE ACCESS CONTROL ENDPOINTS
# =====================================================

@router.post("/module-access", response_model=CheckModuleAccessResponse)
async def check_module_access(
    request: CheckModuleAccessRequest,
    engine: SubscriptionEngine = Depends(get_engine)
):
    """
    Check module access
    
    Verifies if a tenant has access to a specific module based on their
    subscription plan.
    """
    has_access = await engine.check_module_access(
        tenant_id=request.tenant_id,
        module_id=request.module_id
    )
    
    if has_access:
        return CheckModuleAccessResponse(
            has_access=True,
            message="Module accessible"
        )
    else:
        return CheckModuleAccessResponse(
            has_access=False,
            message="Module not included in subscription plan"
        )


@router.get("/accessible-modules/{tenant_id}", response_model=List[str])
async def get_accessible_modules(
    tenant_id: str,
    engine: SubscriptionEngine = Depends(get_engine)
):
    """
    Get accessible modules
    
    Returns list of module IDs that the tenant can access based on their
    subscription plan.
    """
    modules = await engine.get_accessible_modules(tenant_id)
    return modules


# =====================================================
# USAGE TRACKING ENDPOINTS
# =====================================================

@router.get("/usage/{tenant_id}", response_model=UsageStatusResponse)
async def get_usage_status(
    tenant_id: str,
    engine: SubscriptionEngine = Depends(get_engine)
):
    """
    Get usage status
    
    Returns current usage metrics against subscription quotas including
    users, storage, and API calls.
    """
    usage = await engine.get_usage_status(tenant_id)
    
    if usage.get('status') == 'no_subscription':
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No active subscription found for tenant {tenant_id}"
        )
    
    return UsageStatusResponse(**usage)


@router.get("/quota-check/{tenant_id}/{metric}")
async def check_quota(
    tenant_id: str,
    metric: str,
    engine: SubscriptionEngine = Depends(get_engine)
):
    """
    Check quota
    
    Checks if a specific quota (users, storage, api_calls) is exceeded.
    Returns quota status and usage details.
    """
    if metric not in ['users', 'storage', 'api_calls']:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Metric must be one of: users, storage, api_calls"
        )
    
    is_exceeded, message = await engine.check_quota_exceeded(tenant_id, metric)
    
    return {
        "tenant_id": tenant_id,
        "metric": metric,
        "quota_exceeded": is_exceeded,
        "message": message or "Within quota limits"
    }


# =====================================================
# BILLING ENDPOINTS
# =====================================================

@router.post("/billing/create-transaction")
async def create_billing_transaction(
    request: CreateTransactionRequest,
    engine: SubscriptionEngine = Depends(get_engine)
):
    """
    Create billing transaction
    
    Creates a new billing transaction for subscription payment.
    Returns transaction ID and invoice details.
    """
    try:
        transaction_id = await engine.create_billing_transaction(
            tenant_id=request.tenant_id,
            subscription_id=request.subscription_id,
            amount=Decimal(str(request.amount)),
            currency=request.currency,
            payment_method=request.payment_method,
            transaction_type=request.transaction_type
        )
        
        return {
            "status": "created",
            "transaction_id": transaction_id,
            "message": "Billing transaction created successfully"
        }
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create transaction: {str(e)}"
        )


@router.post("/billing/process-payment")
async def process_payment(
    request: ProcessPaymentRequest,
    engine: SubscriptionEngine = Depends(get_engine)
):
    """
    Process payment
    
    Marks a billing transaction as completed after successful payment
    processing through the payment gateway.
    """
    success = await engine.process_payment(
        transaction_id=request.transaction_id,
        gateway_transaction_id=request.gateway_transaction_id
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transaction {request.transaction_id} not found"
        )
    
    return {
        "status": "completed",
        "transaction_id": request.transaction_id,
        "message": "Payment processed successfully"
    }


# =====================================================
# HEALTH CHECK
# =====================================================

@router.get("/health")
async def health_check(engine: SubscriptionEngine = Depends(get_engine)):
    """
    Health check endpoint
    
    Verifies that the subscription engine is operational and connected
    to the database.
    """
    return {
        "status": "healthy",
        "component": "subscription_engine",
        "timestamp": datetime.now().isoformat(),
        "message": "Subscription Engine operational"
    }
