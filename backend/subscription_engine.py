"""
Subscription, Licensing and Billing Engine
===========================================

Purpose: Commercial platform distribution with subscription management,
         license validation, billing, and usage enforcement

Features:
- Multi-tier subscription plans (Free, Starter, Professional, Enterprise, Government)
- License key generation and validation
- Subscription lifecycle management
- Billing and invoice tracking
- Usage quota enforcement
- Auto-renewal and grace periods
- Payment method management

Components:
- SubscriptionEngine: Core engine for subscription management
- License Management: Generate, validate, revoke licenses
- Subscription Management: Create, upgrade, cancel subscriptions
- Billing Operations: Process payments, generate invoices
- Usage Tracking: Monitor usage against quotas
- Integration: Tenant configuration, identity, module activation

Author: Digital Employees Platform
Version: 1.0.0
"""

import asyncio
import hashlib
import secrets
import string
from datetime import datetime, date, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from decimal import Decimal
import logging

logger = logging.getLogger(__name__)


# =====================================================
# DATA MODELS
# =====================================================

@dataclass
class SubscriptionPlan:
    """Subscription plan definition"""
    plan_id: str
    plan_name: str
    display_name: str
    plan_tier: str
    monthly_price: Decimal
    yearly_price: Decimal
    currency: str
    max_users: int
    max_storage_gb: int
    max_api_calls_per_month: int
    max_active_modules: int
    available_modules: List[str]
    support_level: str
    trial_days: int
    status: str
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            'plan_id': self.plan_id,
            'plan_name': self.plan_name,
            'display_name': self.display_name,
            'plan_tier': self.plan_tier,
            'monthly_price': float(self.monthly_price),
            'yearly_price': float(self.yearly_price),
            'currency': self.currency,
            'max_users': self.max_users,
            'max_storage_gb': self.max_storage_gb,
            'max_api_calls_per_month': self.max_api_calls_per_month,
            'max_active_modules': self.max_active_modules,
            'available_modules': self.available_modules,
            'support_level': self.support_level,
            'trial_days': self.trial_days,
            'status': self.status
        }


@dataclass
class LicenseKey:
    """License key definition"""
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
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            'license_id': self.license_id,
            'license_key': self.license_key,
            'license_type': self.license_type,
            'tenant_id': self.tenant_id,
            'plan_id': self.plan_id,
            'issued_at': self.issued_at.isoformat() if self.issued_at else None,
            'expires_at': self.expires_at.isoformat() if self.expires_at else None,
            'max_users': self.max_users,
            'max_modules': self.max_modules,
            'allowed_modules': self.allowed_modules,
            'is_activated': self.is_activated,
            'status': self.status
        }


@dataclass
class TenantSubscription:
    """Tenant subscription"""
    subscription_id: int
    tenant_id: str
    plan_id: str
    start_date: date
    end_date: date
    billing_cycle: str
    subscription_amount: Decimal
    currency: str
    auto_renew: bool
    status: str
    next_billing_date: Optional[date]
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            'subscription_id': self.subscription_id,
            'tenant_id': self.tenant_id,
            'plan_id': self.plan_id,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'billing_cycle': self.billing_cycle,
            'subscription_amount': float(self.subscription_amount),
            'currency': self.currency,
            'auto_renew': self.auto_renew,
            'status': self.status,
            'next_billing_date': self.next_billing_date.isoformat() if self.next_billing_date else None
        }


# =====================================================
# SUBSCRIPTION ENGINE
# =====================================================

class SubscriptionEngine:
    """
    Subscription Engine
    
    Manages:
    - License key validation
    - Subscription lifecycle
    - Billing operations
    - Usage tracking and quota enforcement
    - Module access control
    """
    
    def __init__(self, db_pool):
        """Initialize subscription engine"""
        self.db_pool = db_pool
        
        # Integration references
        self.tenant_config_engine = None
        self.identity_engine = None
        self.event_bus = None
        
        logger.info("Subscription Engine initialized")
    
    
    # =====================================================
    # INTEGRATION METHODS
    # =====================================================
    
    def integrate_with_tenant_config_engine(self, tenant_config_engine):
        """Integrate with Tenant Configuration Engine"""
        self.tenant_config_engine = tenant_config_engine
        logger.info("✓ Integrated with Tenant Configuration Engine")
    
    def integrate_with_identity_engine(self, identity_engine):
        """Integrate with Identity Engine"""
        self.identity_engine = identity_engine
        logger.info("✓ Integrated with Identity Engine")
    
    def integrate_with_event_bus(self, event_bus):
        """Integrate with Event Bus"""
        self.event_bus = event_bus
        logger.info("✓ Integrated with Event Bus")
    
    
    # =====================================================
    # LICENSE KEY MANAGEMENT
    # =====================================================
    
    def generate_license_key(self, prefix: str = "DGEM") -> str:
        """
        Generate unique license key
        
        Format: PREFIX-YEAR-PLAN-XXXX-XXXX
        Example: DGEM-2026-PROF-A1B2-C3D4
        
        Args:
            prefix: License key prefix (default: DGEM for Digital Employees)
        
        Returns:
            Generated license key
        """
        year = datetime.now().year
        
        # Generate random segments
        chars = string.ascii_uppercase + string.digits
        segment1 = ''.join(secrets.choice(chars) for _ in range(4))
        segment2 = ''.join(secrets.choice(chars) for _ in range(4))
        
        license_key = f"{prefix}-{year}-{segment1}-{segment2}"
        
        return license_key
    
    
    async def create_license_key(self,
                                  tenant_id: str,
                                  license_type: str,
                                  plan_id: str,
                                  expires_at: Optional[datetime] = None,
                                  max_users: Optional[int] = None,
                                  max_modules: Optional[int] = None,
                                  allowed_modules: Optional[List[str]] = None,
                                  issued_by: str = 'system') -> LicenseKey:
        """
        Create new license key
        
        Args:
            tenant_id: Tenant identifier
            license_type: trial, commercial, enterprise, government, perpetual
            plan_id: Subscription plan ID
            expires_at: Expiration date (None for perpetual)
            max_users: Maximum users allowed
            max_modules: Maximum modules allowed
            allowed_modules: List of allowed module IDs
            issued_by: Admin who issued the license
        
        Returns:
            LicenseKey object
        """
        async with self.db_pool.acquire() as conn:
            # Generate unique license key
            license_key = self.generate_license_key()
            
            # Ensure uniqueness
            while await conn.fetchval("SELECT COUNT(*) FROM license_keys WHERE license_key = $1", license_key) > 0:
                license_key = self.generate_license_key()
            
            # Insert license
            row = await conn.fetchrow("""
                INSERT INTO license_keys (
                    license_key, license_type, tenant_id, plan_id,
                    expires_at, max_users, max_modules, allowed_modules,
                    issued_by, status
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, 'active')
                RETURNING *
            """, license_key, license_type, tenant_id, plan_id,
            expires_at, max_users, max_modules, allowed_modules or [], issued_by)
            
            license = LicenseKey(
                license_id=row['license_id'],
                license_key=row['license_key'],
                license_type=row['license_type'],
                tenant_id=row['tenant_id'],
                plan_id=row['plan_id'],
                issued_at=row['issued_at'],
                expires_at=row['expires_at'],
                max_users=row['max_users'],
                max_modules=row['max_modules'],
                allowed_modules=row['allowed_modules'] or [],
                is_activated=row['is_activated'],
                status=row['status']
            )
            
            logger.info(f"Created license key {license_key} for tenant {tenant_id}")
            
            return license
    
    
    async def validate_license_key(self, license_key: str) -> Dict:
        """
        Validate license key
        
        Args:
            license_key: License key to validate
        
        Returns:
            Validation result with status and details
        """
        async with self.db_pool.acquire() as conn:
            result = await conn.fetchrow(
                "SELECT * FROM validate_license_key($1)",
                license_key
            )
            
            return {
                'is_valid': result['is_valid'],
                'tenant_id': result['tenant_id'],
                'license_type': result['license_type'],
                'expires_at': result['expires_at'].isoformat() if result['expires_at'] else None,
                'status': result['status'],
                'validation_message': result['validation_message']
            }
    
    
    async def revoke_license_key(self, license_key: str, reason: str, revoked_by: str) -> bool:
        """
        Revoke license key
        
        Args:
            license_key: License key to revoke
            reason: Reason for revocation
            revoked_by: Admin who revoked the license
        
        Returns:
            True if revoked successfully
        """
        async with self.db_pool.acquire() as conn:
            result = await conn.execute("""
                UPDATE license_keys
                SET status = 'revoked',
                    revoked_at = NOW(),
                    revoked_reason = $2
                WHERE license_key = $1
            """, license_key, reason)
            
            if result == 'UPDATE 1':
                logger.info(f"Revoked license key {license_key} by {revoked_by}: {reason}")
                return True
            
            return False
    
    
    # =====================================================
    # SUBSCRIPTION PLAN MANAGEMENT
    # =====================================================
    
    async def get_subscription_plans(self, public_only: bool = True) -> List[SubscriptionPlan]:
        """
        Get all subscription plans
        
        Args:
            public_only: Return only public plans (shown on pricing page)
        
        Returns:
            List of SubscriptionPlan objects
        """
        async with self.db_pool.acquire() as conn:
            query = """
                SELECT 
                    plan_id, plan_name, display_name, plan_tier,
                    monthly_price, yearly_price, currency,
                    max_users, max_storage_gb, max_api_calls_per_month, max_active_modules,
                    available_modules, support_level, trial_days, status
                FROM subscription_plans
                WHERE status = 'active'
            """
            
            if public_only:
                query += " AND is_public = TRUE"
            
            query += " ORDER BY display_order, plan_tier"
            
            rows = await conn.fetch(query)
            
            plans = []
            for row in rows:
                plan = SubscriptionPlan(
                    plan_id=row['plan_id'],
                    plan_name=row['plan_name'],
                    display_name=row['display_name'],
                    plan_tier=row['plan_tier'],
                    monthly_price=row['monthly_price'],
                    yearly_price=row['yearly_price'],
                    currency=row['currency'],
                    max_users=row['max_users'],
                    max_storage_gb=row['max_storage_gb'],
                    max_api_calls_per_month=row['max_api_calls_per_month'],
                    max_active_modules=row['max_active_modules'],
                    available_modules=row['available_modules'] or [],
                    support_level=row['support_level'],
                    trial_days=row['trial_days'],
                    status=row['status']
                )
                plans.append(plan)
            
            logger.info(f"Retrieved {len(plans)} subscription plans")
            return plans
    
    
    async def get_plan_by_id(self, plan_id: str) -> Optional[SubscriptionPlan]:
        """Get subscription plan by ID"""
        async with self.db_pool.acquire() as conn:
            row = await conn.fetchrow("""
                SELECT 
                    plan_id, plan_name, display_name, plan_tier,
                    monthly_price, yearly_price, currency,
                    max_users, max_storage_gb, max_api_calls_per_month, max_active_modules,
                    available_modules, support_level, trial_days, status
                FROM subscription_plans
                WHERE plan_id = $1
            """, plan_id)
            
            if not row:
                return None
            
            return SubscriptionPlan(
                plan_id=row['plan_id'],
                plan_name=row['plan_name'],
                display_name=row['display_name'],
                plan_tier=row['plan_tier'],
                monthly_price=row['monthly_price'],
                yearly_price=row['yearly_price'],
                currency=row['currency'],
                max_users=row['max_users'],
                max_storage_gb=row['max_storage_gb'],
                max_api_calls_per_month=row['max_api_calls_per_month'],
                max_active_modules=row['max_active_modules'],
                available_modules=row['available_modules'] or [],
                support_level=row['support_level'],
                trial_days=row['trial_days'],
                status=row['status']
            )
    
    
    # =====================================================
    # SUBSCRIPTION MANAGEMENT
    # =====================================================
    
    async def create_subscription(self,
                                   tenant_id: str,
                                   plan_id: str,
                                   billing_cycle: str = 'monthly',
                                   auto_renew: bool = True,
                                   start_trial: bool = False,
                                   promo_code: Optional[str] = None) -> TenantSubscription:
        """
        Create new subscription for tenant
        
        Args:
            tenant_id: Tenant identifier
            plan_id: Subscription plan ID
            billing_cycle: monthly or yearly
            auto_renew: Enable auto-renewal
            start_trial: Start with trial period
            promo_code: Promotional code for discount
        
        Returns:
            TenantSubscription object
        """
        async with self.db_pool.acquire() as conn:
            # Get plan
            plan = await self.get_plan_by_id(plan_id)
            if not plan:
                raise ValueError(f"Plan {plan_id} not found")
            
            # Calculate pricing
            price_result = await conn.fetchrow(
                "SELECT * FROM calculate_subscription_price($1, $2, $3)",
                plan_id, billing_cycle, promo_code
            )
            
            base_price = price_result['base_price']
            discount = price_result['discount_amount']
            final_price = price_result['final_price']
            
            # Calculate dates
            start_date = date.today()
            
            if start_trial:
                trial_end_date = start_date + timedelta(days=plan.trial_days)
                end_date = trial_end_date + timedelta(days=365 if billing_cycle == 'yearly' else 30)
                status = 'trial'
            else:
                trial_end_date = None
                if billing_cycle == 'yearly':
                    end_date = start_date + timedelta(days=365)
                else:
                    end_date = start_date + timedelta(days=30)
                status = 'active'
            
            next_billing_date = end_date
            
            # Create subscription
            row = await conn.fetchrow("""
                INSERT INTO tenant_subscriptions (
                    tenant_id, plan_id, start_date, end_date, trial_end_date,
                    billing_cycle, next_billing_date, subscription_amount, currency,
                    discount_amount, auto_renew, status, subscription_source
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, 'api')
                RETURNING *
            """, tenant_id, plan_id, start_date, end_date, trial_end_date,
            billing_cycle, next_billing_date, final_price, plan.currency,
            discount, auto_renew, status)
            
            subscription = TenantSubscription(
                subscription_id=row['subscription_id'],
                tenant_id=row['tenant_id'],
                plan_id=row['plan_id'],
                start_date=row['start_date'],
                end_date=row['end_date'],
                billing_cycle=row['billing_cycle'],
                subscription_amount=row['subscription_amount'],
                currency=row['currency'],
                auto_renew=row['auto_renew'],
                status=row['status'],
                next_billing_date=row['next_billing_date']
            )
            
            # Publish event
            if self.event_bus:
                try:
                    await self.event_bus.publish(
                        tenant_id=tenant_id,
                        event_type='subscription_created',
                        payload={
                            'subscription_id': subscription.subscription_id,
                            'plan_id': plan_id,
                            'billing_cycle': billing_cycle,
                            'status': status
                        },
                        source_system='subscription_engine'
                    )
                except Exception as e:
                    logger.warning(f"Failed to publish subscription creation event: {e}")
            
            logger.info(f"Created {status} subscription for tenant {tenant_id} on plan {plan_id}")
            
            return subscription
    
    
    async def check_subscription_status(self, tenant_id: str) -> Dict:
        """
        Check subscription status for tenant
        
        Args:
            tenant_id: Tenant identifier
        
        Returns:
            Subscription status details
        """
        async with self.db_pool.acquire() as conn:
            result = await conn.fetchrow(
                "SELECT * FROM check_subscription_status($1)",
                tenant_id
            )
            
            return {
                'has_active_subscription': result['has_active_subscription'],
                'subscription_id': result['subscription_id'],
                'plan_id': result['plan_id'],
                'plan_name': result['plan_name'],
                'status': result['status'],
                'end_date': result['end_date'].isoformat() if result['end_date'] else None,
                'days_until_expiry': result['days_until_expiry'],
                'is_trial': result['is_trial'],
                'auto_renew': result['auto_renew']
            }
    
    
    async def cancel_subscription(self,
                                    tenant_id: str,
                                    cancelled_by: str,
                                    reason: Optional[str] = None,
                                    cancel_immediately: bool = False) -> bool:
        """
        Cancel subscription
        
        Args:
            tenant_id: Tenant identifier
            cancelled_by: User cancelling the subscription
            reason: Cancellation reason
            cancel_immediately: Cancel now vs at period end
        
        Returns:
            True if cancelled successfully
        """
        async with self.db_pool.acquire() as conn:
            if cancel_immediately:
                result = await conn.execute("""
                    UPDATE tenant_subscriptions
                    SET status = 'cancelled',
                        cancelled_at = NOW(),
                        cancelled_by = $2,
                        cancellation_reason = $3,
                        auto_renew = FALSE
                    WHERE tenant_id = $1 AND status IN ('trial', 'active')
                """, tenant_id, cancelled_by, reason)
            else:
                result = await conn.execute("""
                    UPDATE tenant_subscriptions
                    SET cancel_at_period_end = TRUE,
                        cancelled_by = $2,
                        cancellation_reason = $3,
                        auto_renew = FALSE
                    WHERE tenant_id = $1 AND status IN ('trial', 'active')
                """, tenant_id, cancelled_by, reason)
            
            if 'UPDATE 1' in result:
                logger.info(f"Cancelled subscription for tenant {tenant_id} by {cancelled_by}")
                return True
            
            return False
    
    
    async def renew_subscription(self, subscription_id: int) -> Dict:
        """
        Renew subscription (called by billing scheduler)
        
        Args:
            subscription_id: Subscription ID to renew
        
        Returns:
            Renewal result
        """
        async with self.db_pool.acquire() as conn:
            # Get subscription
            sub = await conn.fetchrow("""
                SELECT * FROM tenant_subscriptions WHERE subscription_id = $1
            """, subscription_id)
            
            if not sub:
                raise ValueError(f"Subscription {subscription_id} not found")
            
            # Calculate new period
            if sub['billing_cycle'] == 'yearly':
                new_end_date = sub['end_date'] + timedelta(days=365)
            else:
                new_end_date = sub['end_date'] + timedelta(days=30)
            
            # Update subscription
            await conn.execute("""
                UPDATE tenant_subscriptions
                SET end_date = $2,
                    next_billing_date = $2,
                    status = 'active',
                    updated_at = NOW()
                WHERE subscription_id = $1
            """, subscription_id, new_end_date)
            
            logger.info(f"Renewed subscription {subscription_id} until {new_end_date}")
            
            return {
                'status': 'renewed',
                'subscription_id': subscription_id,
                'new_end_date': new_end_date.isoformat()
            }
    
    
    # =====================================================
    # MODULE ACCESS CONTROL
    # =====================================================
    
    async def check_module_access(self, tenant_id: str, module_id: str) -> bool:
        """
        Check if tenant has access to module based on subscription
        
        Args:
            tenant_id: Tenant identifier
            module_id: Module identifier
        
        Returns:
            True if tenant can access module
        """
        async with self.db_pool.acquire() as conn:
            has_access = await conn.fetchval(
                "SELECT check_module_access($1, $2)",
                tenant_id, module_id
            )
            
            return has_access or False
    
    
    async def get_accessible_modules(self, tenant_id: str) -> List[str]:
        """
        Get list of modules accessible to tenant based on subscription
        
        Args:
            tenant_id: Tenant identifier
        
        Returns:
            List of module IDs
        """
        async with self.db_pool.acquire() as conn:
            row = await conn.fetchrow("""
                SELECT sp.available_modules
                FROM tenant_subscriptions ts
                INNER JOIN subscription_plans sp ON ts.plan_id = sp.plan_id
                WHERE ts.tenant_id = $1
                  AND ts.status IN ('trial', 'active')
                ORDER BY ts.created_at DESC
                LIMIT 1
            """, tenant_id)
            
            if not row:
                return []
            
            return row['available_modules'] or []
    
    
    # =====================================================
    # USAGE TRACKING
    # =====================================================
    
    async def track_usage(self, tenant_id: str, metric: str, value: int):
        """
        Track usage metric
        
        Args:
            tenant_id: Tenant identifier
            metric: Metric name (users, api_calls, storage)
            value: Metric value
        """
        async with self.db_pool.acquire() as conn:
            await conn.execute(
                "SELECT update_usage_tracking($1, $2, $3)",
                tenant_id, metric, value
            )
    
    
    async def get_usage_status(self, tenant_id: str) -> Dict:
        """
        Get current usage status against quotas
        
        Args:
            tenant_id: Tenant identifier
        
        Returns:
            Usage status with quotas and percentages
        """
        async with self.db_pool.acquire() as conn:
            row = await conn.fetchrow("""
                SELECT * FROM v_quota_status
                WHERE tenant_id = $1
                ORDER BY period_start DESC
                LIMIT 1
            """, tenant_id)
            
            if not row:
                return {'status': 'no_subscription'}
            
            return {
                'tenant_id': row['tenant_id'],
                'plan_id': row['plan_id'],
                'plan_name': row['plan_name'],
                'users': {
                    'current': row['current_users'],
                    'quota': row['quota_users'],
                    'usage_percent': float(row['users_usage_percent'] or 0)
                },
                'storage': {
                    'current_gb': float(row['current_storage_gb'] or 0),
                    'quota_gb': row['quota_storage_gb'],
                    'usage_percent': float(row['storage_usage_percent'] or 0)
                },
                'api_calls': {
                    'current': row['api_calls_this_period'],
                    'quota': row['quota_api_calls'],
                    'usage_percent': float(row['api_calls_usage_percent'] or 0)
                },
                'quota_exceeded': row['quota_exceeded'],
                'period_start': row['period_start'].isoformat(),
                'period_end': row['period_end'].isoformat()
            }
    
    
    async def check_quota_exceeded(self, tenant_id: str, metric: str) -> Tuple[bool, Optional[str]]:
        """
        Check if quota is exceeded for specific metric
        
        Args:
            tenant_id: Tenant identifier
            metric: Metric to check (users, storage, api_calls)
        
        Returns:
            (is_exceeded, message)
        """
        usage = await self.get_usage_status(tenant_id)
        
        if usage.get('status') == 'no_subscription':
            return True, "No active subscription"
        
        if metric == 'users':
            if usage['users']['usage_percent'] >= 100:
                return True, f"User quota exceeded: {usage['users']['current']}/{usage['users']['quota']}"
        elif metric == 'storage':
            if usage['storage']['usage_percent'] >= 100:
                return True, f"Storage quota exceeded: {usage['storage']['current_gb']:.2f}/{usage['storage']['quota_gb']} GB"
        elif metric == 'api_calls':
            if usage['api_calls']['usage_percent'] >= 100:
                return True, f"API calls quota exceeded: {usage['api_calls']['current']}/{usage['api_calls']['quota']}"
        
        return False, None
    
    
    # =====================================================
    # BILLING OPERATIONS
    # =====================================================
    
    async def create_billing_transaction(self,
                                          tenant_id: str,
                                          subscription_id: int,
                                          amount: Decimal,
                                          currency: str = 'SAR',
                                          payment_method: str = 'credit_card',
                                          transaction_type: str = 'subscription') -> int:
        """
        Create billing transaction
        
        Args:
            tenant_id: Tenant identifier
            subscription_id: Subscription ID
            amount: Transaction amount
            currency: Currency code
            payment_method: Payment method
            transaction_type: Transaction type
        
        Returns:
            Transaction ID
        """
        async with self.db_pool.acquire() as conn:
            # Generate invoice number
            invoice_number = f"INV-{datetime.now().strftime('%Y%m%d')}-{secrets.token_hex(4).upper()}"
            
            # Calculate tax (15% VAT in Saudi Arabia)
            tax_amount = amount * Decimal('0.15')
            total_amount = amount + tax_amount
            
            transaction_id = await conn.fetchval("""
                INSERT INTO billing_transactions (
                    tenant_id, subscription_id, transaction_type, description,
                    amount, currency, tax_amount, total_amount,
                    payment_method, status, invoice_number
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, 'pending', $10)
                RETURNING transaction_id
            """, tenant_id, subscription_id, transaction_type, f"{transaction_type.title()} Payment",
            amount, currency, tax_amount, total_amount, payment_method, invoice_number)
            
            logger.info(f"Created billing transaction {transaction_id} for tenant {tenant_id}")
            
            return transaction_id
    
    
    async def process_payment(self, transaction_id: int, gateway_transaction_id: str) -> bool:
        """
        Mark payment as completed
        
        Args:
            transaction_id: Transaction ID
            gateway_transaction_id: Gateway transaction reference
        
        Returns:
            True if processed successfully
        """
        async with self.db_pool.acquire() as conn:
            result = await conn.execute("""
                UPDATE billing_transactions
                SET status = 'completed',
                    payment_date = NOW(),
                    gateway_transaction_id = $2
                WHERE transaction_id = $1
            """, transaction_id, gateway_transaction_id)
            
            if 'UPDATE 1' in result:
                logger.info(f"Processed payment for transaction {transaction_id}")
                return True
            
            return False


# =====================================================
# SUBSCRIPTION VALIDATION MIDDLEWARE
# =====================================================

class SubscriptionMiddleware:
    """
    Middleware for subscription validation
    
    Checks:
    - Active subscription
    - Module access
    - Quota limits
    """
    
    def __init__(self, subscription_engine: SubscriptionEngine):
        self.engine = subscription_engine
    
    async def validate_subscription(self, tenant_id: str) -> Dict:
        """Validate that tenant has active subscription"""
        status = await self.engine.check_subscription_status(tenant_id)
        
        if not status['has_active_subscription']:
            return {
                'valid': False,
                'reason': 'no_active_subscription',
                'message': 'No active subscription found. Please subscribe to continue.'
            }
        
        if status['status'] == 'past_due':
            return {
                'valid': False,
                'reason': 'subscription_past_due',
                'message': 'Subscription payment is past due. Please update payment method.'
            }
        
        if status['days_until_expiry'] is not None and status['days_until_expiry'] <= 0:
            return {
                'valid': False,
                'reason': 'subscription_expired',
                'message': 'Subscription has expired. Please renew to continue.'
            }
        
        return {'valid': True}
    
    async def validate_module_access(self, tenant_id: str, module_id: str) -> Dict:
        """Validate module access based on subscription"""
        has_access = await self.engine.check_module_access(tenant_id, module_id)
        
        if not has_access:
            return {
                'valid': False,
                'reason': 'module_not_in_plan',
                'message': f'Module {module_id} not included in your subscription plan. Please upgrade.'
            }
        
        return {'valid': True}
    
    async def validate_quota(self, tenant_id: str, metric: str) -> Dict:
        """Validate quota not exceeded"""
        is_exceeded, message = await self.engine.check_quota_exceeded(tenant_id, metric)
        
        if is_exceeded:
            return {
                'valid': False,
                'reason': 'quota_exceeded',
                'message': message
            }
        
        return {'valid': True}


# =====================================================
# GLOBAL ACCESSORS
# =====================================================

_subscription_engine: Optional[SubscriptionEngine] = None

def initialize_subscription_engine(db_pool) -> SubscriptionEngine:
    """Initialize global subscription engine instance"""
    global _subscription_engine
    _subscription_engine = SubscriptionEngine(db_pool)
    return _subscription_engine

def get_subscription_engine() -> SubscriptionEngine:
    """Get global subscription engine instance"""
    if _subscription_engine is None:
        raise RuntimeError("Subscription engine not initialized")
    return _subscription_engine
