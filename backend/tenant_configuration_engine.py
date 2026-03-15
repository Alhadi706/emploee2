"""
Tenant Configuration Engine
===========================

Purpose: Dynamic module activation and tenant configuration management

Features:
- Module activation/deactivation per tenant
- Organizational hierarchy management (departments, sections)
- User assignment to organizational units
- Module-specific configuration
- Subscription and quota management
- Multi-tenant isolation

Components:
- TenantConfigurationEngine: Core engine for tenant configuration
- Module Management: Activate, deactivate, and configure modules
- Organization Management: Departments, sections, and user assignments
- Integration: Identity, workflow, and knowledge engines

Author: Digital Employees Platform
Version: 1.0.0
"""

import asyncio
import json
from datetime import datetime, date
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


# =====================================================
# DATA MODELS
# =====================================================

@dataclass
class PlatformModule:
    """Platform module definition"""
    module_id: str
    module_name: str
    display_name: str
    description: str
    category: str
    version: str
    status: str
    requires_subscription: bool
    subscription_tier: Optional[str]
    default_enabled: bool
    features: Dict[str, Any]
    depends_on: List[str]
    conflicts_with: List[str]
    api_endpoints: List[str]
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            'module_id': self.module_id,
            'module_name': self.module_name,
            'display_name': self.display_name,
            'description': self.description,
            'category': self.category,
            'version': self.version,
            'status': self.status,
            'requires_subscription': self.requires_subscription,
            'subscription_tier': self.subscription_tier,
            'default_enabled': self.default_enabled,
            'features': self.features,
            'depends_on': self.depends_on,
            'conflicts_with': self.conflicts_with,
            'api_endpoints': self.api_endpoints
        }


@dataclass
class TenantModule:
    """Tenant module activation"""
    tenant_id: str
    module_id: str
    enabled: bool
    activated_at: Optional[datetime]
    activated_by: Optional[str]
    subscription_status: str
    subscription_tier: Optional[str]
    configuration: Dict[str, Any]
    feature_flags: Dict[str, bool]
    usage_count: int
    last_used_at: Optional[datetime]
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            'tenant_id': self.tenant_id,
            'module_id': self.module_id,
            'enabled': self.enabled,
            'activated_at': self.activated_at.isoformat() if self.activated_at else None,
            'activated_by': self.activated_by,
            'subscription_status': self.subscription_status,
            'subscription_tier': self.subscription_tier,
            'configuration': self.configuration,
            'feature_flags': self.feature_flags,
            'usage_count': self.usage_count,
            'last_used_at': self.last_used_at.isoformat() if self.last_used_at else None
        }


@dataclass
class Department:
    """Department definition"""
    department_id: int
    tenant_id: str
    department_code: str
    department_name: str
    department_name_ar: Optional[str]
    parent_department_id: Optional[int]
    manager_user_id: Optional[str]
    level: int
    status: str
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            'department_id': self.department_id,
            'tenant_id': self.tenant_id,
            'department_code': self.department_code,
            'department_name': self.department_name,
            'department_name_ar': self.department_name_ar,
            'parent_department_id': self.parent_department_id,
            'manager_user_id': self.manager_user_id,
            'level': self.level,
            'status': self.status
        }


@dataclass
class Section:
    """Section definition"""
    section_id: int
    department_id: int
    tenant_id: str
    section_code: str
    section_name: str
    section_name_ar: Optional[str]
    supervisor_user_id: Optional[str]
    status: str
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            'section_id': self.section_id,
            'department_id': self.department_id,
            'tenant_id': self.tenant_id,
            'section_code': self.section_code,
            'section_name': self.section_name,
            'section_name_ar': self.section_name_ar,
            'supervisor_user_id': self.supervisor_user_id,
            'status': self.status
        }


# =====================================================
# TENANT CONFIGURATION ENGINE
# =====================================================

class TenantConfigurationEngine:
    """
    Tenant Configuration Engine
    
    Manages:
    - Module activation and deactivation
    - Module configuration per tenant
    - Organizational hierarchy (departments, sections)
    - User assignments to organizational units
    - Subscription and quota management
    """
    
    def __init__(self, db_pool):
        """Initialize tenant configuration engine"""
        self.db_pool = db_pool
        
        # Integration references
        self.identity_engine = None       # For RBAC and user management
        self.workflow_engine = None       # For workflow templates
        self.knowledge_engine = None      # For learning and analytics
        self.event_bus = None            # For event publishing
        
        logger.info("Tenant Configuration Engine initialized")
    
    
    # =====================================================
    # INTEGRATION METHODS
    # =====================================================
    
    def integrate_with_identity_engine(self, identity_engine):
        """Integrate with Identity & Access Management Engine"""
        self.identity_engine = identity_engine
        logger.info("✓ Integrated with Identity Engine")
    
    def integrate_with_workflow_engine(self, workflow_engine):
        """Integrate with Workflow Engine"""
        self.workflow_engine = workflow_engine
        logger.info("✓ Integrated with Workflow Engine")
    
    def integrate_with_knowledge_engine(self, knowledge_engine):
        """Integrate with Knowledge & Memory Engine"""
        self.knowledge_engine = knowledge_engine
        logger.info("✓ Integrated with Knowledge Engine")
    
    def integrate_with_event_bus(self, event_bus):
        """Integrate with Event Bus"""
        self.event_bus = event_bus
        logger.info("✓ Integrated with Event Bus")
    
    
    # =====================================================
    # MODULE MANAGEMENT
    # =====================================================
    
    async def get_available_modules(self, 
                                     category: Optional[str] = None,
                                     requires_subscription: Optional[bool] = None) -> List[PlatformModule]:
        """
        Get all available platform modules
        
        Args:
            category: Filter by category (infrastructure, operations, hr, finance, etc.)
            requires_subscription: Filter by subscription requirement
        
        Returns:
            List of PlatformModule objects
        """
        async with self.db_pool.acquire() as conn:
            query = """
                SELECT 
                    module_id, module_name, display_name, description, category,
                    version, status, requires_subscription, subscription_tier,
                    default_enabled, features, depends_on, conflicts_with, api_endpoints
                FROM platform_modules
                WHERE status = 'stable'
            """
            params = []
            
            if category:
                query += " AND category = $1"
                params.append(category)
            
            if requires_subscription is not None:
                param_num = len(params) + 1
                query += f" AND requires_subscription = ${param_num}"
                params.append(requires_subscription)
            
            query += " ORDER BY category, display_name"
            
            rows = await conn.fetch(query, *params)
            
            modules = []
            for row in rows:
                module = PlatformModule(
                    module_id=row['module_id'],
                    module_name=row['module_name'],
                    display_name=row['display_name'],
                    description=row['description'],
                    category=row['category'],
                    version=row['version'],
                    status=row['status'],
                    requires_subscription=row['requires_subscription'],
                    subscription_tier=row['subscription_tier'],
                    default_enabled=row['default_enabled'],
                    features=row['features'] or {},
                    depends_on=row['depends_on'] or [],
                    conflicts_with=row['conflicts_with'] or [],
                    api_endpoints=row['api_endpoints'] or []
                )
                modules.append(module)
            
            logger.info(f"Retrieved {len(modules)} available modules")
            return modules
    
    
    async def get_tenant_modules(self, tenant_id: str, enabled_only: bool = False) -> List[Dict]:
        """
        Get modules for specific tenant with activation status
        
        Args:
            tenant_id: Tenant identifier
            enabled_only: Return only enabled modules
        
        Returns:
            List of module dictionaries with activation status
        """
        async with self.db_pool.acquire() as conn:
            query = """
                SELECT 
                    pm.module_id,
                    pm.module_name,
                    pm.display_name,
                    pm.description,
                    pm.category,
                    pm.version,
                    pm.requires_subscription,
                    pm.subscription_tier as required_tier,
                    pm.features,
                    pm.api_endpoints,
                    COALESCE(tm.enabled, FALSE) as enabled,
                    tm.subscription_status,
                    tm.subscription_tier as current_tier,
                    tm.activated_at,
                    tm.activated_by,
                    tm.configuration,
                    tm.feature_flags,
                    tm.usage_count,
                    tm.last_used_at
                FROM platform_modules pm
                LEFT JOIN tenant_modules tm ON pm.module_id = tm.module_id AND tm.tenant_id = $1
                WHERE pm.status = 'stable'
            """
            
            if enabled_only:
                query += " AND tm.enabled = TRUE"
            
            query += " ORDER BY pm.category, pm.display_name"
            
            rows = await conn.fetch(query, tenant_id)
            
            modules = []
            for row in rows:
                module = {
                    'module_id': row['module_id'],
                    'module_name': row['module_name'],
                    'display_name': row['display_name'],
                    'description': row['description'],
                    'category': row['category'],
                    'version': row['version'],
                    'requires_subscription': row['requires_subscription'],
                    'required_tier': row['required_tier'],
                    'features': row['features'] or {},
                    'api_endpoints': row['api_endpoints'] or [],
                    'enabled': row['enabled'],
                    'subscription_status': row['subscription_status'],
                    'current_tier': row['current_tier'],
                    'activated_at': row['activated_at'].isoformat() if row['activated_at'] else None,
                    'activated_by': row['activated_by'],
                    'configuration': row['configuration'] or {},
                    'feature_flags': row['feature_flags'] or {},
                    'usage_count': row['usage_count'] or 0,
                    'last_used_at': row['last_used_at'].isoformat() if row['last_used_at'] else None
                }
                modules.append(module)
            
            logger.info(f"Retrieved {len(modules)} modules for tenant {tenant_id}")
            return modules
    
    
    async def is_module_enabled(self, tenant_id: str, module_id: str) -> bool:
        """
        Check if module is enabled for tenant
        
        Args:
            tenant_id: Tenant identifier
            module_id: Module identifier
        
        Returns:
            True if module is enabled, False otherwise
        """
        async with self.db_pool.acquire() as conn:
            result = await conn.fetchval(
                "SELECT is_module_enabled($1, $2)",
                tenant_id, module_id
            )
            return result or False
    
    
    async def activate_module(self, 
                              tenant_id: str, 
                              module_id: str, 
                              activated_by: str,
                              subscription_tier: str = 'standard',
                              configuration: Optional[Dict] = None) -> Dict:
        """
        Activate module for tenant
        
        Args:
            tenant_id: Tenant identifier
            module_id: Module identifier
            activated_by: User who activated the module
            subscription_tier: Subscription tier (free, standard, professional, enterprise)
            configuration: Initial module configuration
        
        Returns:
            Activation result with module details
        """
        async with self.db_pool.acquire() as conn:
            # Check if module exists
            module = await conn.fetchrow(
                "SELECT * FROM platform_modules WHERE module_id = $1",
                module_id
            )
            
            if not module:
                raise ValueError(f"Module {module_id} not found")
            
            # Check dependencies
            depends_on = module['depends_on'] or []
            for dep_module_id in depends_on:
                is_enabled = await self.is_module_enabled(tenant_id, dep_module_id)
                if not is_enabled:
                    raise ValueError(f"Module {module_id} requires {dep_module_id} to be enabled first")
            
            # Check conflicts
            conflicts_with = module['conflicts_with'] or []
            for conflict_module_id in conflicts_with:
                is_enabled = await self.is_module_enabled(tenant_id, conflict_module_id)
                if is_enabled:
                    raise ValueError(f"Module {module_id} conflicts with {conflict_module_id} (must be disabled first)")
            
            # Check if already activated
            existing = await conn.fetchrow(
                "SELECT * FROM tenant_modules WHERE tenant_id = $1 AND module_id = $2",
                tenant_id, module_id
            )
            
            if existing and existing['enabled']:
                return {
                    'status': 'already_activated',
                    'module_id': module_id,
                    'activated_at': existing['activated_at'].isoformat()
                }
            
            # Activate module
            if existing:
                # Re-activate
                await conn.execute("""
                    UPDATE tenant_modules
                    SET enabled = TRUE,
                        activated_at = NOW(),
                        activated_by = $3,
                        subscription_status = 'active',
                        subscription_tier = $4,
                        configuration = COALESCE($5, configuration),
                        updated_at = NOW()
                    WHERE tenant_id = $1 AND module_id = $2
                """, tenant_id, module_id, activated_by, subscription_tier, 
                json.dumps(configuration) if configuration else None)
            else:
                # First activation
                await conn.execute("""
                    INSERT INTO tenant_modules (
                        tenant_id, module_id, enabled, activated_by,
                        subscription_status, subscription_tier, configuration
                    ) VALUES ($1, $2, TRUE, $3, 'active', $4, $5)
                """, tenant_id, module_id, activated_by, subscription_tier,
                json.dumps(configuration or {}))
            
            # Publish event
            if self.event_bus:
                try:
                    await self.event_bus.publish(
                        tenant_id=tenant_id,
                        event_type='module_activated',
                        payload={
                            'module_id': module_id,
                            'module_name': module['module_name'],
                            'activated_by': activated_by,
                            'subscription_tier': subscription_tier
                        },
                        source_system='tenant_configuration_engine'
                    )
                except Exception as e:
                    logger.warning(f"Failed to publish module activation event: {e}")
            
            # Load workflow templates if workflow engine integrated
            if self.workflow_engine and module_id == 'workflow_automation':
                try:
                    await self._load_workflow_templates(tenant_id)
                except Exception as e:
                    logger.warning(f"Failed to load workflow templates: {e}")
            
            logger.info(f"Module {module_id} activated for tenant {tenant_id} by {activated_by}")
            
            return {
                'status': 'activated',
                'module_id': module_id,
                'module_name': module['module_name'],
                'display_name': module['display_name'],
                'activated_at': datetime.now().isoformat(),
                'subscription_tier': subscription_tier
            }
    
    
    async def deactivate_module(self, 
                                 tenant_id: str, 
                                 module_id: str, 
                                 deactivated_by: str) -> Dict:
        """
        Deactivate module for tenant
        
        Args:
            tenant_id: Tenant identifier
            module_id: Module identifier
            deactivated_by: User who deactivated the module
        
        Returns:
            Deactivation result
        """
        async with self.db_pool.acquire() as conn:
            # Check if module is activated
            existing = await conn.fetchrow(
                "SELECT * FROM tenant_modules WHERE tenant_id = $1 AND module_id = $2",
                tenant_id, module_id
            )
            
            if not existing or not existing['enabled']:
                return {
                    'status': 'not_activated',
                    'module_id': module_id
                }
            
            # Check if other modules depend on this
            dependent_modules = await conn.fetch("""
                SELECT pm.module_id, pm.display_name
                FROM platform_modules pm
                INNER JOIN tenant_modules tm ON pm.module_id = tm.module_id
                WHERE tm.tenant_id = $1
                  AND tm.enabled = TRUE
                  AND pm.depends_on @> $2::jsonb
            """, tenant_id, json.dumps([module_id]))
            
            if dependent_modules:
                dependent_names = [m['display_name'] for m in dependent_modules]
                raise ValueError(f"Cannot deactivate {module_id}: Required by {', '.join(dependent_names)}")
            
            # Deactivate module
            await conn.execute("""
                UPDATE tenant_modules
                SET enabled = FALSE,
                    deactivated_at = NOW(),
                    deactivated_by = $3,
                    updated_at = NOW()
                WHERE tenant_id = $1 AND module_id = $2
            """, tenant_id, module_id, deactivated_by)
            
            # Publish event
            if self.event_bus:
                try:
                    await self.event_bus.publish(
                        tenant_id=tenant_id,
                        event_type='module_deactivated',
                        payload={
                            'module_id': module_id,
                            'deactivated_by': deactivated_by
                        },
                        source_system='tenant_configuration_engine'
                    )
                except Exception as e:
                    logger.warning(f"Failed to publish module deactivation event: {e}")
            
            logger.info(f"Module {module_id} deactivated for tenant {tenant_id} by {deactivated_by}")
            
            return {
                'status': 'deactivated',
                'module_id': module_id,
                'deactivated_at': datetime.now().isoformat()
            }
    
    
    async def _load_workflow_templates(self, tenant_id: str):
        """Load workflow templates when workflow module is activated"""
        if not self.workflow_engine:
            return
        
        # TODO: Load default workflow templates for tenant
        logger.info(f"Loading workflow templates for tenant {tenant_id}")
    
    
    # =====================================================
    # MODULE CONFIGURATION
    # =====================================================
    
    async def get_module_configuration(self, tenant_id: str, module_id: str) -> Dict:
        """
        Get module configuration for tenant
        
        Args:
            tenant_id: Tenant identifier
            module_id: Module identifier
        
        Returns:
            Module configuration dictionary
        """
        async with self.db_pool.acquire() as conn:
            result = await conn.fetchrow("""
                SELECT configuration, feature_flags
                FROM tenant_modules
                WHERE tenant_id = $1 AND module_id = $2
            """, tenant_id, module_id)
            
            if not result:
                return {'configuration': {}, 'feature_flags': {}}
            
            return {
                'configuration': result['configuration'] or {},
                'feature_flags': result['feature_flags'] or {}
            }
    
    
    async def update_module_configuration(self, 
                                           tenant_id: str, 
                                           module_id: str, 
                                           configuration: Dict,
                                           updated_by: str) -> Dict:
        """
        Update module configuration for tenant
        
        Args:
            tenant_id: Tenant identifier
            module_id: Module identifier
            configuration: New configuration dictionary
            updated_by: User who updated the configuration
        
        Returns:
            Update result
        """
        async with self.db_pool.acquire() as conn:
            # Check if module is activated
            existing = await conn.fetchrow(
                "SELECT * FROM tenant_modules WHERE tenant_id = $1 AND module_id = $2",
                tenant_id, module_id
            )
            
            if not existing:
                raise ValueError(f"Module {module_id} not activated for tenant {tenant_id}")
            
            # Update configuration
            await conn.execute("""
                UPDATE tenant_modules
                SET configuration = $3,
                    updated_at = NOW()
                WHERE tenant_id = $1 AND module_id = $2
            """, tenant_id, module_id, json.dumps(configuration))
            
            logger.info(f"Updated configuration for module {module_id}, tenant {tenant_id}")
            
            return {
                'status': 'updated',
                'module_id': module_id,
                'configuration': configuration,
                'updated_at': datetime.now().isoformat()
            }
    
    
    # =====================================================
    # ORGANIZATION HIERARCHY
    # =====================================================
    
    async def create_department(self, 
                                 tenant_id: str, 
                                 department_code: str,
                                 department_name: str,
                                 department_name_ar: Optional[str] = None,
                                 manager_user_id: Optional[str] = None,
                                 parent_department_id: Optional[int] = None,
                                 created_by: str = 'system') -> Department:
        """
        Create new department
        
        Args:
            tenant_id: Tenant identifier
            department_code: Department code (unique within tenant)
            department_name: Department name
            department_name_ar: Arabic name (optional)
            manager_user_id: Department manager user ID
            parent_department_id: Parent department (for sub-departments)
            created_by: User who created the department
        
        Returns:
            Department object
        """
        async with self.db_pool.acquire() as conn:
            # Determine level
            level = 1
            if parent_department_id:
                parent_level = await conn.fetchval(
                    "SELECT level FROM departments WHERE department_id = $1",
                    parent_department_id
                )
                level = (parent_level or 0) + 1
            
            # Insert department
            row = await conn.fetchrow("""
                INSERT INTO departments (
                    tenant_id, department_code, department_name, department_name_ar,
                    manager_user_id, parent_department_id, level, created_by
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                RETURNING *
            """, tenant_id, department_code, department_name, department_name_ar,
            manager_user_id, parent_department_id, level, created_by)
            
            department = Department(
                department_id=row['department_id'],
                tenant_id=row['tenant_id'],
                department_code=row['department_code'],
                department_name=row['department_name'],
                department_name_ar=row['department_name_ar'],
                parent_department_id=row['parent_department_id'],
                manager_user_id=row['manager_user_id'],
                level=row['level'],
                status=row['status']
            )
            
            logger.info(f"Created department {department_code} for tenant {tenant_id}")
            return department
    
    
    async def create_section(self, 
                              department_id: int,
                              tenant_id: str,
                              section_code: str,
                              section_name: str,
                              section_name_ar: Optional[str] = None,
                              supervisor_user_id: Optional[str] = None,
                              created_by: str = 'system') -> Section:
        """
        Create new section within department
        
        Args:
            department_id: Department ID
            tenant_id: Tenant identifier
            section_code: Section code (unique within department)
            section_name: Section name
            section_name_ar: Arabic name (optional)
            supervisor_user_id: Section supervisor user ID
            created_by: User who created the section
        
        Returns:
            Section object
        """
        async with self.db_pool.acquire() as conn:
            row = await conn.fetchrow("""
                INSERT INTO sections (
                    department_id, tenant_id, section_code, section_name, section_name_ar,
                    supervisor_user_id, created_by
                ) VALUES ($1, $2, $3, $4, $5, $6, $7)
                RETURNING *
            """, department_id, tenant_id, section_code, section_name, section_name_ar,
            supervisor_user_id, created_by)
            
            section = Section(
                section_id=row['section_id'],
                department_id=row['department_id'],
                tenant_id=row['tenant_id'],
                section_code=row['section_code'],
                section_name=row['section_name'],
                section_name_ar=row['section_name_ar'],
                supervisor_user_id=row['supervisor_user_id'],
                status=row['status']
            )
            
            logger.info(f"Created section {section_code} in department {department_id}")
            return section
    
    
    async def get_department_hierarchy(self, tenant_id: str) -> List[Dict]:
        """
        Get department hierarchy for tenant
        
        Args:
            tenant_id: Tenant identifier
        
        Returns:
            List of departments in hierarchical order
        """
        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT * FROM get_department_hierarchy($1)",
                tenant_id
            )
            
            departments = []
            for row in rows:
                dept = {
                    'department_id': row['department_id'],
                    'department_code': row['department_code'],
                    'department_name': row['department_name'],
                    'parent_department_id': row['parent_department_id'],
                    'level': row['level'],
                    'manager_user_id': row['manager_user_id'],
                    'children_count': row['children_count']
                }
                departments.append(dept)
            
            return departments
    
    
    async def assign_user_to_department(self, 
                                         tenant_id: str,
                                         user_id: str,
                                         department_id: int,
                                         role: str,
                                         section_id: Optional[int] = None,
                                         is_primary: bool = True,
                                         assigned_by: str = 'system') -> Dict:
        """
        Assign user to department/section
        
        Args:
            tenant_id: Tenant identifier
            user_id: User identifier
            department_id: Department ID
            role: Role (tenant_admin, department_manager, section_head, employee)
            section_id: Section ID (optional)
            is_primary: Primary assignment
            assigned_by: User who made the assignment
        
        Returns:
            Assignment details
        """
        async with self.db_pool.acquire() as conn:
            # Check if primary assignment exists
            if is_primary:
                await conn.execute("""
                    UPDATE user_department_assignments
                    SET is_primary = FALSE
                    WHERE tenant_id = $1 AND user_id = $2
                """, tenant_id, user_id)
            
            # Create assignment
            row = await conn.fetchrow("""
                INSERT INTO user_department_assignments (
                    tenant_id, user_id, department_id, section_id,
                    role, is_primary, assigned_by
                ) VALUES ($1, $2, $3, $4, $5, $6, $7)
                RETURNING *
            """, tenant_id, user_id, department_id, section_id, role, is_primary, assigned_by)
            
            assignment = {
                'assignment_id': row['assignment_id'],
                'tenant_id': row['tenant_id'],
                'user_id': row['user_id'],
                'department_id': row['department_id'],
                'section_id': row['section_id'],
                'role': row['role'],
                'is_primary': row['is_primary'],
                'created_at': row['created_at'].isoformat()
            }
            
            logger.info(f"Assigned user {user_id} to department {department_id} with role {role}")
            return assignment
    
    
    async def get_user_assignments(self, tenant_id: str, user_id: str) -> List[Dict]:
        """
        Get user's organizational assignments
        
        Args:
            tenant_id: Tenant identifier
            user_id: User identifier
        
        Returns:
            List of assignments with department/section details
        """
        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT * FROM get_user_org_hierarchy($1, $2)",
                tenant_id, user_id
            )
            
            assignments = []
            for row in rows:
                assignment = {
                    'department_id': row['department_id'],
                    'department_name': row['department_name'],
                    'section_id': row['section_id'],
                    'section_name': row['section_name'],
                    'role': row['role'],
                    'is_primary': row['is_primary']
                }
                assignments.append(assignment)
            
            return assignments
    
    
    # =====================================================
    # TENANT CONFIGURATION
    # =====================================================
    
    async def get_tenant_configuration(self, tenant_id: str) -> Optional[Dict]:
        """
        Get tenant configuration
        
        Args:
            tenant_id: Tenant identifier
        
        Returns:
            Tenant configuration dictionary
        """
        async with self.db_pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT * FROM tenant_configurations WHERE tenant_id = $1",
                tenant_id
            )
            
            if not row:
                return None
            
            config = {
                'tenant_id': row['tenant_id'],
                'organization_name': row['organization_name'],
                'organization_name_ar': row['organization_name_ar'],
                'organization_type': row['organization_type'],
                'country': row['country'],
                'city': row['city'],
                'timezone': row['timezone'],
                'locale': row['locale'],
                'subscription_plan': row['subscription_plan'],
                'subscription_status': row['subscription_status'],
                'settings': row['settings'] or {},
                'feature_flags': row['feature_flags'] or {},
                'max_users': row['max_users'],
                'max_storage_gb': row['max_storage_gb'],
                'current_users': row['current_users'],
                'current_storage_gb': float(row['current_storage_gb'] or 0),
                'status': row['status'],
                'onboarding_completed': row['onboarding_completed']
            }
            
            return config
    
    
    async def update_tenant_settings(self, 
                                      tenant_id: str, 
                                      settings: Dict) -> Dict:
        """
        Update tenant settings
        
        Args:
            tenant_id: Tenant identifier
            settings: Settings dictionary
        
        Returns:
            Update result
        """
        async with self.db_pool.acquire() as conn:
            await conn.execute("""
                UPDATE tenant_configurations
                SET settings = $2,
                    updated_at = NOW()
                WHERE tenant_id = $1
            """, tenant_id, json.dumps(settings))
            
            logger.info(f"Updated settings for tenant {tenant_id}")
            
            return {
                'status': 'updated',
                'tenant_id': tenant_id,
                'settings': settings,
                'updated_at': datetime.now().isoformat()
            }


# =====================================================
# GLOBAL ACCESSORS
# =====================================================

_tenant_configuration_engine: Optional[TenantConfigurationEngine] = None

def initialize_tenant_configuration_engine(db_pool) -> TenantConfigurationEngine:
    """Initialize global tenant configuration engine instance"""
    global _tenant_configuration_engine
    _tenant_configuration_engine = TenantConfigurationEngine(db_pool)
    return _tenant_configuration_engine

def get_tenant_configuration_engine() -> TenantConfigurationEngine:
    """Get global tenant configuration engine instance"""
    if _tenant_configuration_engine is None:
        raise RuntimeError("Tenant configuration engine not initialized")
    return _tenant_configuration_engine
