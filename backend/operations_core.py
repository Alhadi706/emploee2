"""
OPERATIONS CORE MODULE - PHASE 7.3
====================================

Industrial-grade asset, inventory, and maintenance management for:
- Utilities (water, electricity, telecom)
- Oil & Gas infrastructure
- Large public infrastructure organizations

Provides:
- Asset Management: Equipment, infrastructure lifecycle tracking
- Inventory Management: Materials, spare parts, warehouses, stock movements
- Maintenance Workflows: Work orders, preventive/corrective maintenance, teams

Designed for critical infrastructure with full auditability and GIS integration.
"""

import asyncpg
import logging
import json
from typing import Dict, List, Optional, Any
from datetime import date, datetime, timedelta
from enum import Enum

logger = logging.getLogger(__name__)


# ============================================================================
# ENUMS
# ============================================================================

class AssetStatus(str, Enum):
    """Asset operational status"""
    OPERATIONAL = "operational"
    UNDER_MAINTENANCE = "under_maintenance"
    FAULTY = "faulty"
    DECOMMISSIONED = "decommissioned"
    PLANNED = "planned"
    UNDER_CONSTRUCTION = "under_construction"


class MovementType(str, Enum):
    """Stock movement types"""
    IN = "in"  # Stock received
    OUT = "out"  # Stock consumed/issued
    TRANSFER = "transfer"  # Inter-warehouse transfer
    ADJUSTMENT = "adjustment"  # Inventory correction
    RETURN = "return"  # Return from maintenance/project


class MaintenanceType(str, Enum):
    """Maintenance work order types"""
    PREVENTIVE = "preventive"
    CORRECTIVE = "corrective"
    EMERGENCY = "emergency"
    INSPECTION = "inspection"
    CALIBRATION = "calibration"


class WorkOrderStatus(str, Enum):
    """Work order lifecycle status"""
    DRAFT = "draft"
    PLANNED = "planned"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    PENDING_PARTS = "pending_parts"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class WorkOrderPriority(str, Enum):
    """Work order priority levels"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"


# ============================================================================
# SCHEMA INITIALIZATION
# ============================================================================

async def init_operations_schema(pool: asyncpg.Pool) -> None:
    """Initialize operations_core schema for asset, inventory, and maintenance management"""
    
    async with pool.acquire() as conn:
        logger.info("🏭 Initializing operations_core schema...")
        
        # Create schema
        await conn.execute("CREATE SCHEMA IF NOT EXISTS operations_core")
        
        # ====================================================================
        # ASSET MANAGEMENT TABLES
        # ====================================================================
        
        # Table 1: asset_types - Classification of assets
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS operations_core.asset_types (
                id SERIAL PRIMARY KEY,
                type_code VARCHAR(50) UNIQUE NOT NULL,
                type_name VARCHAR(200) NOT NULL,
                type_name_ar VARCHAR(200),
                category VARCHAR(100),  -- electrical, mechanical, civil, telecom, etc.
                description TEXT,
                expected_lifetime_years INTEGER,  -- Expected operational lifetime
                requires_certification BOOLEAN DEFAULT FALSE,
                maintenance_interval_days INTEGER,  -- Default preventive maintenance interval
                is_active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by VARCHAR(100),
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_by VARCHAR(100)
            )
        """)
        
        # Table 2: assets - Core asset registry
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS operations_core.assets (
                id SERIAL PRIMARY KEY,
                asset_code VARCHAR(100) UNIQUE NOT NULL,
                asset_name VARCHAR(300) NOT NULL,
                asset_name_ar VARCHAR(300),
                asset_type_id INTEGER REFERENCES operations_core.asset_types(id),
                serial_number VARCHAR(200),
                manufacturer VARCHAR(200),
                model VARCHAR(200),
                manufacture_date DATE,
                installation_date DATE,
                commissioning_date DATE,
                
                -- GIS Integration
                gis_feature_id INTEGER,  -- Link to gis_core.features
                location_description TEXT,
                latitude DECIMAL(10, 8),
                longitude DECIMAL(11, 8),
                
                -- Project Integration
                project_id INTEGER,  -- Link to project management system
                
                -- Operational Data
                status VARCHAR(50) DEFAULT 'planned',
                parent_asset_id INTEGER REFERENCES operations_core.assets(id),  -- For hierarchical assets
                
                -- Financial
                acquisition_cost DECIMAL(15, 2),
                current_value DECIMAL(15, 2),
                depreciation_rate DECIMAL(5, 2),
                
                -- Ownership & Responsibility
                department_id INTEGER,  -- Link to admin_core.departments
                custodian_employee_id INTEGER,  -- Responsible employee
                
                -- Lifecycle
                warranty_expiry_date DATE,
                last_maintenance_date DATE,
                next_maintenance_date DATE,
                decommission_date DATE,
                decommission_reason TEXT,
                
                -- Documentation
                specifications JSONB,  -- Technical specs
                certifications JSONB,  -- Certification records
                documentation_path TEXT,  -- Path to manuals/drawings
                
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by VARCHAR(100),
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_by VARCHAR(100)
            )
        """)
        
        # Table 3: asset_status_history - Asset status change audit trail
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS operations_core.asset_status_history (
                id SERIAL PRIMARY KEY,
                asset_id INTEGER REFERENCES operations_core.assets(id) ON DELETE CASCADE,
                old_status VARCHAR(50),
                new_status VARCHAR(50) NOT NULL,
                change_reason TEXT,
                changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                changed_by VARCHAR(100)
            )
        """)
        
        # ====================================================================
        # INVENTORY MANAGEMENT TABLES
        # ====================================================================
        
        # Table 4: warehouses - Storage locations
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS operations_core.warehouses (
                id SERIAL PRIMARY KEY,
                warehouse_code VARCHAR(50) UNIQUE NOT NULL,
                warehouse_name VARCHAR(200) NOT NULL,
                warehouse_name_ar VARCHAR(200),
                warehouse_type VARCHAR(50),  -- central, site, mobile, virtual
                location_description TEXT,
                latitude DECIMAL(10, 8),
                longitude DECIMAL(11, 8),
                department_id INTEGER,  -- Link to admin_core.departments
                manager_employee_id INTEGER,  -- Warehouse manager
                capacity_sqm DECIMAL(10, 2),
                is_active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by VARCHAR(100),
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_by VARCHAR(100)
            )
        """)
        
        # Table 5: items - Materials and spare parts catalog
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS operations_core.items (
                id SERIAL PRIMARY KEY,
                item_code VARCHAR(100) UNIQUE NOT NULL,
                item_name VARCHAR(300) NOT NULL,
                item_name_ar VARCHAR(300),
                category VARCHAR(100),  -- electrical, mechanical, consumable, chemical, etc.
                subcategory VARCHAR(100),
                unit_of_measure VARCHAR(50),  -- piece, meter, liter, kg, etc.
                
                -- Procurement
                manufacturer VARCHAR(200),
                manufacturer_part_number VARCHAR(200),
                supplier VARCHAR(200),
                unit_cost DECIMAL(12, 2),
                
                -- Inventory Control
                reorder_level INTEGER,  -- Minimum stock level
                reorder_quantity INTEGER,  -- Standard reorder quantity
                lead_time_days INTEGER,  -- Procurement lead time
                
                -- Usage
                compatible_asset_types JSONB,  -- Array of asset_type_ids
                
                -- Storage
                requires_special_storage BOOLEAN DEFAULT FALSE,
                storage_conditions TEXT,
                shelf_life_days INTEGER,
                
                -- Classification
                is_critical BOOLEAN DEFAULT FALSE,
                is_hazardous BOOLEAN DEFAULT FALSE,
                hazard_class VARCHAR(50),
                
                specifications JSONB,
                notes TEXT,
                is_active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by VARCHAR(100),
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_by VARCHAR(100)
            )
        """)
        
        # Table 6: stock_levels - Current inventory by warehouse
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS operations_core.stock_levels (
                id SERIAL PRIMARY KEY,
                warehouse_id INTEGER REFERENCES operations_core.warehouses(id),
                item_id INTEGER REFERENCES operations_core.items(id),
                quantity_on_hand DECIMAL(12, 3) DEFAULT 0,
                quantity_reserved DECIMAL(12, 3) DEFAULT 0,  -- Reserved for work orders
                quantity_available DECIMAL(12, 3) GENERATED ALWAYS AS (quantity_on_hand - quantity_reserved) STORED,
                last_movement_date TIMESTAMP,
                last_stock_check_date TIMESTAMP,
                UNIQUE(warehouse_id, item_id),
                CONSTRAINT positive_quantities CHECK (quantity_on_hand >= 0 AND quantity_reserved >= 0)
            )
        """)
        
        # Table 7: stock_movements - Inventory transaction history
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS operations_core.stock_movements (
                id SERIAL PRIMARY KEY,
                movement_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                movement_type VARCHAR(50) NOT NULL,  -- in/out/transfer/adjustment/return
                
                -- Item & Location
                item_id INTEGER REFERENCES operations_core.items(id),
                warehouse_id INTEGER REFERENCES operations_core.warehouses(id),
                
                -- Quantity
                quantity DECIMAL(12, 3) NOT NULL,
                unit_cost DECIMAL(12, 2),
                total_cost DECIMAL(15, 2),
                
                -- Transfer (if movement_type = 'transfer')
                to_warehouse_id INTEGER REFERENCES operations_core.warehouses(id),
                
                -- Reference Links
                work_order_id INTEGER,  -- Link to work_orders (if consumed in maintenance)
                project_id INTEGER,  -- Link to project (if consumed in project)
                purchase_order_reference VARCHAR(200),  -- External PO reference
                
                -- Audit
                reference_document VARCHAR(200),  -- Delivery note, invoice, etc.
                notes TEXT,
                created_by VARCHAR(100),
                approved_by VARCHAR(100)
            )
        """)
        
        # ====================================================================
        # MAINTENANCE MANAGEMENT TABLES
        # ====================================================================
        
        # Table 8: maintenance_teams - Maintenance crew registry
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS operations_core.maintenance_teams (
                id SERIAL PRIMARY KEY,
                team_code VARCHAR(50) UNIQUE NOT NULL,
                team_name VARCHAR(200) NOT NULL,
                team_name_ar VARCHAR(200),
                specialization VARCHAR(100),  -- electrical, mechanical, civil, multi-discipline
                department_id INTEGER,  -- Link to admin_core.departments
                team_leader_employee_id INTEGER,
                members JSONB,  -- Array of employee IDs
                is_active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by VARCHAR(100),
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_by VARCHAR(100)
            )
        """)
        
        # Table 9: work_orders - Maintenance work orders
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS operations_core.work_orders (
                id SERIAL PRIMARY KEY,
                wo_number VARCHAR(100) UNIQUE NOT NULL,
                wo_type VARCHAR(50) NOT NULL,  -- preventive/corrective/emergency/inspection/calibration
                priority VARCHAR(50) DEFAULT 'normal',  -- low/normal/high/critical
                status VARCHAR(50) DEFAULT 'draft',
                
                -- Asset Link
                asset_id INTEGER REFERENCES operations_core.assets(id),
                asset_location TEXT,
                
                -- Description
                title VARCHAR(300) NOT NULL,
                description TEXT,
                failure_description TEXT,  -- For corrective maintenance
                
                -- Scheduling
                reported_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                scheduled_start_date TIMESTAMP,
                scheduled_end_date TIMESTAMP,
                actual_start_date TIMESTAMP,
                actual_end_date TIMESTAMP,
                
                -- Assignment
                assigned_team_id INTEGER REFERENCES operations_core.maintenance_teams(id),
                assigned_to_employee_id INTEGER,  -- Primary technician
                
                -- Execution
                estimated_hours DECIMAL(6, 2),
                actual_hours DECIMAL(6, 2),
                work_performed TEXT,
                root_cause_analysis TEXT,
                
                -- Spare Parts
                requires_spare_parts BOOLEAN DEFAULT FALSE,
                spare_parts_requested JSONB,  -- Array of {item_id, quantity}
                spare_parts_issued JSONB,  -- Array of {item_id, quantity, stock_movement_id}
                
                -- Cost Tracking
                labor_cost DECIMAL(12, 2),
                parts_cost DECIMAL(12, 2),
                total_cost DECIMAL(12, 2),
                
                -- References
                parent_wo_id INTEGER REFERENCES operations_core.work_orders(id),  -- Follow-up WO
                project_id INTEGER,
                
                -- Closure
                completion_notes TEXT,
                completed_by VARCHAR(100),
                approved_by VARCHAR(100),
                
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by VARCHAR(100),
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_by VARCHAR(100)
            )
        """)
        
        # Table 10: work_order_status_history - Work order lifecycle audit
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS operations_core.work_order_status_history (
                id SERIAL PRIMARY KEY,
                work_order_id INTEGER REFERENCES operations_core.work_orders(id) ON DELETE CASCADE,
                old_status VARCHAR(50),
                new_status VARCHAR(50) NOT NULL,
                change_reason TEXT,
                changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                changed_by VARCHAR(100)
            )
        """)
        
        # Table 11: maintenance_checklists - Preventive maintenance tasks
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS operations_core.maintenance_checklists (
                id SERIAL PRIMARY KEY,
                asset_type_id INTEGER REFERENCES operations_core.asset_types(id),
                checklist_name VARCHAR(200) NOT NULL,
                checklist_name_ar VARCHAR(200),
                maintenance_type VARCHAR(50),
                interval_days INTEGER,
                tasks JSONB,  -- Array of task descriptions
                estimated_hours DECIMAL(6, 2),
                required_skills JSONB,  -- Array of skill requirements
                required_parts JSONB,  -- Array of typical parts needed
                is_active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by VARCHAR(100),
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_by VARCHAR(100)
            )
        """)
        
        # Table 12: asset_meters - Asset usage tracking (hours, kilometers, cycles, etc.)
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS operations_core.asset_meters (
                id SERIAL PRIMARY KEY,
                asset_id INTEGER REFERENCES operations_core.assets(id) ON DELETE CASCADE,
                meter_type VARCHAR(50),  -- operating_hours, kilometers, cycles, etc.
                reading DECIMAL(12, 2) NOT NULL,
                reading_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                recorded_by VARCHAR(100),
                notes TEXT
            )
        """)
        
        # ====================================================================
        # INDEXES FOR PERFORMANCE
        # ====================================================================
        
        logger.info("📊 Creating indexes...")
        
        # Asset indexes
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_assets_code ON operations_core.assets(asset_code)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_assets_type ON operations_core.assets(asset_type_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_assets_status ON operations_core.assets(status)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_assets_gis ON operations_core.assets(gis_feature_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_assets_project ON operations_core.assets(project_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_assets_department ON operations_core.assets(department_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_assets_parent ON operations_core.assets(parent_asset_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_assets_next_maint ON operations_core.assets(next_maintenance_date)")
        
        # Inventory indexes
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_items_code ON operations_core.items(item_code)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_items_category ON operations_core.items(category)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_items_critical ON operations_core.items(is_critical)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_stock_warehouse ON operations_core.stock_levels(warehouse_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_stock_item ON operations_core.stock_levels(item_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_movements_item ON operations_core.stock_movements(item_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_movements_warehouse ON operations_core.stock_movements(warehouse_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_movements_date ON operations_core.stock_movements(movement_date)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_movements_wo ON operations_core.stock_movements(work_order_id)")
        
        # Maintenance indexes
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_wo_number ON operations_core.work_orders(wo_number)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_wo_asset ON operations_core.work_orders(asset_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_wo_status ON operations_core.work_orders(status)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_wo_type ON operations_core.work_orders(wo_type)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_wo_priority ON operations_core.work_orders(priority)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_wo_team ON operations_core.work_orders(assigned_team_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_wo_scheduled ON operations_core.work_orders(scheduled_start_date)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_wo_project ON operations_core.work_orders(project_id)")
        
        logger.info("✅ operations_core schema initialized successfully")


# ============================================================================
# ASSET MANAGEMENT FUNCTIONS
# ============================================================================

async def create_asset_type(pool: asyncpg.Pool, data: Dict, created_by: str) -> int:
    """Create new asset type"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO operations_core.asset_types 
            (type_code, type_name, type_name_ar, category, description,
             expected_lifetime_years, requires_certification, maintenance_interval_days,
             is_active, created_by)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
            RETURNING id
        """, data['type_code'], data['type_name'], data.get('type_name_ar'),
            data.get('category'), data.get('description'),
            data.get('expected_lifetime_years'), data.get('requires_certification', False),
            data.get('maintenance_interval_days'), data.get('is_active', True), created_by)
        
        asset_type_id = row['id']
        logger.info(f"✅ Created asset type {data['type_code']} (ID: {asset_type_id})")
        return asset_type_id


async def create_asset(pool: asyncpg.Pool, data: Dict, created_by: str) -> int:
    """Create new asset"""
    async with pool.acquire() as conn:
        # Convert JSONB fields to JSON strings if provided
        specifications_json = json.dumps(data.get('specifications')) if data.get('specifications') else None
        certifications_json = json.dumps(data.get('certifications')) if data.get('certifications') else None
        
        row = await conn.fetchrow("""
            INSERT INTO operations_core.assets 
            (asset_code, asset_name, asset_name_ar, asset_type_id, serial_number,
             manufacturer, model, manufacture_date, installation_date, commissioning_date,
             gis_feature_id, location_description, latitude, longitude,
             project_id, status, parent_asset_id,
             acquisition_cost, current_value, depreciation_rate,
             department_id, custodian_employee_id,
             warranty_expiry_date, specifications, certifications, notes,
             created_by)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14,
                    $15, $16, $17, $18, $19, $20, $21, $22, $23, $24, $25, $26, $27)
            RETURNING id
        """, data['asset_code'], data['asset_name'], data.get('asset_name_ar'),
            data['asset_type_id'], data.get('serial_number'),
            data.get('manufacturer'), data.get('model'),
            data.get('manufacture_date'), data.get('installation_date'), data.get('commissioning_date'),
            data.get('gis_feature_id'), data.get('location_description'),
            data.get('latitude'), data.get('longitude'),
            data.get('project_id'), data.get('status', 'planned'), data.get('parent_asset_id'),
            data.get('acquisition_cost'), data.get('current_value'), data.get('depreciation_rate'),
            data.get('department_id'), data.get('custodian_employee_id'),
            data.get('warranty_expiry_date'), specifications_json, 
            certifications_json, data.get('notes'), created_by)
        
        asset_id = row['id']
        
        # Log status history
        await conn.execute("""
            INSERT INTO operations_core.asset_status_history 
            (asset_id, old_status, new_status, change_reason, changed_by)
            VALUES ($1, NULL, $2, 'Initial creation', $3)
        """, asset_id, data.get('status', 'planned'), created_by)
        
        logger.info(f"✅ Created asset {data['asset_code']} (ID: {asset_id})")
        return asset_id


async def update_asset_status(
    pool: asyncpg.Pool,
    asset_id: int,
    new_status: str,
    reason: str,
    updated_by: str
) -> bool:
    """Update asset status with audit trail"""
    async with pool.acquire() as conn:
        # Get current status
        old_status = await conn.fetchval("""
            SELECT status FROM operations_core.assets WHERE id = $1
        """, asset_id)
        
        # Update status
        await conn.execute("""
            UPDATE operations_core.assets
            SET status = $1, updated_at = CURRENT_TIMESTAMP, updated_by = $2
            WHERE id = $3
        """, new_status, updated_by, asset_id)
        
        # Log status change
        await conn.execute("""
            INSERT INTO operations_core.asset_status_history 
            (asset_id, old_status, new_status, change_reason, changed_by)
            VALUES ($1, $2, $3, $4, $5)
        """, asset_id, old_status, new_status, reason, updated_by)
        
        logger.info(f"✅ Updated asset {asset_id} status: {old_status} → {new_status}")
        return True


async def get_asset(pool: asyncpg.Pool, asset_id: int) -> Optional[Dict]:
    """Get asset with full details"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT a.*,
                   at.type_name as asset_type_name,
                   at.category as asset_category
            FROM operations_core.assets a
            LEFT JOIN operations_core.asset_types at ON a.asset_type_id = at.id
            WHERE a.id = $1
        """, asset_id)
        
        if row:
            return dict(row)
        return None


async def list_assets(pool: asyncpg.Pool, filters: Optional[Dict] = None) -> List[Dict]:
    """List assets with filters"""
    filters = filters or {}
    conditions = []
    params = []
    
    query = """
        SELECT a.*,
               at.type_name as asset_type_name,
               at.category as asset_category
        FROM operations_core.assets a
        LEFT JOIN operations_core.asset_types at ON a.asset_type_id = at.id
        WHERE 1=1
    """
    
    if 'status' in filters:
        params.append(filters['status'])
        conditions.append(f"a.status = ${len(params)}")
    
    if 'asset_type_id' in filters:
        params.append(filters['asset_type_id'])
        conditions.append(f"a.asset_type_id = ${len(params)}")
    
    if 'department_id' in filters:
        params.append(filters['department_id'])
        conditions.append(f"a.department_id = ${len(params)}")
    
    if 'project_id' in filters:
        params.append(filters['project_id'])
        conditions.append(f"a.project_id = ${len(params)}")
    
    if conditions:
        query += " AND " + " AND ".join(conditions)
    
    query += " ORDER BY a.asset_code"
    
    async with pool.acquire() as conn:
        rows = await conn.fetch(query, *params)
        return [dict(row) for row in rows]


async def get_asset_status_history(pool: asyncpg.Pool, asset_id: int) -> List[Dict]:
    """Get asset status change history"""
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT * FROM operations_core.asset_status_history
            WHERE asset_id = $1
            ORDER BY changed_at DESC
        """, asset_id)
        
        return [dict(row) for row in rows]


# ============================================================================
# INVENTORY MANAGEMENT FUNCTIONS
# ============================================================================

async def create_warehouse(pool: asyncpg.Pool, data: Dict, created_by: str) -> int:
    """Create new warehouse"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO operations_core.warehouses 
            (warehouse_code, warehouse_name, warehouse_name_ar, warehouse_type,
             location_description, latitude, longitude, department_id, manager_employee_id,
             capacity_sqm, is_active, created_by)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
            RETURNING id
        """, data['warehouse_code'], data['warehouse_name'], data.get('warehouse_name_ar'),
            data.get('warehouse_type', 'central'), data.get('location_description'),
            data.get('latitude'), data.get('longitude'), data.get('department_id'),
            data.get('manager_employee_id'), data.get('capacity_sqm'),
            data.get('is_active', True), created_by)
        
        warehouse_id = row['id']
        logger.info(f"✅ Created warehouse {data['warehouse_code']} (ID: {warehouse_id})")
        return warehouse_id


async def create_item(pool: asyncpg.Pool, data: Dict, created_by: str) -> int:
    """Create new inventory item"""
    async with pool.acquire() as conn:
        # Convert JSONB fields to JSON strings if provided
        compatible_asset_types_json = json.dumps(data.get('compatible_asset_types')) if data.get('compatible_asset_types') else None
        specifications_json = json.dumps(data.get('specifications')) if data.get('specifications') else None
        
        row = await conn.fetchrow("""
            INSERT INTO operations_core.items 
            (item_code, item_name, item_name_ar, category, subcategory, unit_of_measure,
             manufacturer, manufacturer_part_number, supplier, unit_cost,
             reorder_level, reorder_quantity, lead_time_days,
             compatible_asset_types, requires_special_storage, storage_conditions, shelf_life_days,
             is_critical, is_hazardous, hazard_class, specifications, notes, is_active, created_by)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17, $18, $19, $20, $21, $22, $23, $24)
            RETURNING id
        """, data['item_code'], data['item_name'], data.get('item_name_ar'),
            data.get('category'), data.get('subcategory'), data['unit_of_measure'],
            data.get('manufacturer'), data.get('manufacturer_part_number'), data.get('supplier'),
            data.get('unit_cost'), data.get('reorder_level'), data.get('reorder_quantity'),
            data.get('lead_time_days'), compatible_asset_types_json,
            data.get('requires_special_storage', False), data.get('storage_conditions'),
            data.get('shelf_life_days'), data.get('is_critical', False),
            data.get('is_hazardous', False), data.get('hazard_class'),
            specifications_json, data.get('notes'), data.get('is_active', True), created_by)
        
        item_id = row['id']
        logger.info(f"✅ Created item {data['item_code']} (ID: {item_id})")
        return item_id


async def record_stock_movement(pool: asyncpg.Pool, data: Dict, created_by: str) -> int:
    """Record stock movement and update stock levels"""
    async with pool.acquire() as conn:
        # Start transaction
        async with conn.transaction():
            # Record movement
            row = await conn.fetchrow("""
                INSERT INTO operations_core.stock_movements 
                (movement_type, item_id, warehouse_id, quantity, unit_cost, total_cost,
                 to_warehouse_id, work_order_id, project_id, purchase_order_reference,
                 reference_document, notes, created_by, approved_by)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
                RETURNING id
            """, data['movement_type'], data['item_id'], data['warehouse_id'],
                data['quantity'], data.get('unit_cost'), data.get('total_cost'),
                data.get('to_warehouse_id'), data.get('work_order_id'), data.get('project_id'),
                data.get('purchase_order_reference'), data.get('reference_document'),
                data.get('notes'), created_by, data.get('approved_by'))
            
            movement_id = row['id']
            
            # Update stock levels based on movement type
            movement_type = data['movement_type']
            warehouse_id = data['warehouse_id']
            item_id = data['item_id']
            quantity = data['quantity']
            
            # Ensure stock_level record exists
            await conn.execute("""
                INSERT INTO operations_core.stock_levels (warehouse_id, item_id, quantity_on_hand)
                VALUES ($1, $2, 0)
                ON CONFLICT (warehouse_id, item_id) DO NOTHING
            """, warehouse_id, item_id)
            
            if movement_type == 'in' or movement_type == 'return':
                # Increase stock
                await conn.execute("""
                    UPDATE operations_core.stock_levels
                    SET quantity_on_hand = quantity_on_hand + $1,
                        last_movement_date = CURRENT_TIMESTAMP
                    WHERE warehouse_id = $2 AND item_id = $3
                """, quantity, warehouse_id, item_id)
            
            elif movement_type == 'out':
                # Decrease stock
                await conn.execute("""
                    UPDATE operations_core.stock_levels
                    SET quantity_on_hand = quantity_on_hand - $1,
                        last_movement_date = CURRENT_TIMESTAMP
                    WHERE warehouse_id = $2 AND item_id = $3
                """, quantity, warehouse_id, item_id)
            
            elif movement_type == 'transfer':
                # Decrease from source warehouse
                await conn.execute("""
                    UPDATE operations_core.stock_levels
                    SET quantity_on_hand = quantity_on_hand - $1,
                        last_movement_date = CURRENT_TIMESTAMP
                    WHERE warehouse_id = $2 AND item_id = $3
                """, quantity, warehouse_id, item_id)
                
                # Increase to destination warehouse
                to_warehouse_id = data['to_warehouse_id']
                await conn.execute("""
                    INSERT INTO operations_core.stock_levels (warehouse_id, item_id, quantity_on_hand)
                    VALUES ($1, $2, $3)
                    ON CONFLICT (warehouse_id, item_id) 
                    DO UPDATE SET quantity_on_hand = operations_core.stock_levels.quantity_on_hand + $3,
                                  last_movement_date = CURRENT_TIMESTAMP
                """, to_warehouse_id, item_id, quantity)
            
            elif movement_type == 'adjustment':
                # Set to exact quantity (can be + or -)
                await conn.execute("""
                    UPDATE operations_core.stock_levels
                    SET quantity_on_hand = quantity_on_hand + $1,
                        last_movement_date = CURRENT_TIMESTAMP
                    WHERE warehouse_id = $2 AND item_id = $3
                """, quantity, warehouse_id, item_id)
            
            logger.info(f"✅ Recorded stock movement {movement_id}: {movement_type} - {quantity} units")
            return movement_id


async def get_stock_level(pool: asyncpg.Pool, warehouse_id: int, item_id: int) -> Optional[Dict]:
    """Get current stock level for item in warehouse"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT sl.*,
                   i.item_code, i.item_name, i.unit_of_measure, i.reorder_level,
                   w.warehouse_code, w.warehouse_name
            FROM operations_core.stock_levels sl
            JOIN operations_core.items i ON sl.item_id = i.id
            JOIN operations_core.warehouses w ON sl.warehouse_id = w.id
            WHERE sl.warehouse_id = $1 AND sl.item_id = $2
        """, warehouse_id, item_id)
        
        if row:
            return dict(row)
        return None


async def list_stock_levels(pool: asyncpg.Pool, filters: Optional[Dict] = None) -> List[Dict]:
    """List stock levels with filters"""
    filters = filters or {}
    conditions = []
    params = []
    
    query = """
        SELECT sl.*,
               i.item_code, i.item_name, i.unit_of_measure, i.reorder_level, i.is_critical,
               w.warehouse_code, w.warehouse_name
        FROM operations_core.stock_levels sl
        JOIN operations_core.items i ON sl.item_id = i.id
        JOIN operations_core.warehouses w ON sl.warehouse_id = w.id
        WHERE 1=1
    """
    
    if 'warehouse_id' in filters:
        params.append(filters['warehouse_id'])
        conditions.append(f"sl.warehouse_id = ${len(params)}")
    
    if 'item_id' in filters:
        params.append(filters['item_id'])
        conditions.append(f"sl.item_id = ${len(params)}")
    
    if 'below_reorder' in filters and filters['below_reorder']:
        conditions.append("sl.quantity_available < i.reorder_level")
    
    if 'critical_only' in filters and filters['critical_only']:
        conditions.append("i.is_critical = TRUE")
    
    if conditions:
        query += " AND " + " AND ".join(conditions)
    
    query += " ORDER BY w.warehouse_code, i.item_code"
    
    async with pool.acquire() as conn:
        rows = await conn.fetch(query, *params)
        return [dict(row) for row in rows]


async def list_stock_movements(pool: asyncpg.Pool, filters: Optional[Dict] = None) -> List[Dict]:
    """List stock movements with filters"""
    filters = filters or {}
    conditions = []
    params = []
    
    query = """
        SELECT sm.*,
               i.item_code, i.item_name, i.unit_of_measure,
               w.warehouse_code as from_warehouse,
               w2.warehouse_code as to_warehouse
        FROM operations_core.stock_movements sm
        JOIN operations_core.items i ON sm.item_id = i.id
        JOIN operations_core.warehouses w ON sm.warehouse_id = w.id
        LEFT JOIN operations_core.warehouses w2 ON sm.to_warehouse_id = w2.id
        WHERE 1=1
    """
    
    if 'item_id' in filters:
        params.append(filters['item_id'])
        conditions.append(f"sm.item_id = ${len(params)}")
    
    if 'warehouse_id' in filters:
        params.append(filters['warehouse_id'])
        conditions.append(f"sm.warehouse_id = ${len(params)}")
    
    if 'movement_type' in filters:
        params.append(filters['movement_type'])
        conditions.append(f"sm.movement_type = ${len(params)}")
    
    if 'work_order_id' in filters:
        params.append(filters['work_order_id'])
        conditions.append(f"sm.work_order_id = ${len(params)}")
    
    if conditions:
        query += " AND " + " AND ".join(conditions)
    
    query += " ORDER BY sm.movement_date DESC LIMIT 1000"
    
    async with pool.acquire() as conn:
        rows = await conn.fetch(query, *params)
        return [dict(row) for row in rows]


# ============================================================================
# MAINTENANCE MANAGEMENT FUNCTIONS
# ============================================================================

async def generate_wo_number(pool: asyncpg.Pool, wo_type: str) -> str:
    """Generate unique work order number"""
    year = datetime.now().year
    
    prefix_map = {
        'preventive': 'PM',
        'corrective': 'CM',
        'emergency': 'EM',
        'inspection': 'IN',
        'calibration': 'CAL'
    }
    
    prefix = prefix_map.get(wo_type, 'WO')
    
    async with pool.acquire() as conn:
        count = await conn.fetchval("""
            SELECT COUNT(*) FROM operations_core.work_orders
            WHERE wo_number LIKE $1
        """, f"{prefix}-{year}-%")
        
        sequence = count + 1
        return f"{prefix}-{year}-{sequence:05d}"


async def create_maintenance_team(pool: asyncpg.Pool, data: Dict, created_by: str) -> int:
    """Create maintenance team"""
    async with pool.acquire() as conn:
        # Convert members list to JSON string if provided
        members_json = json.dumps(data.get('members')) if data.get('members') else None
        
        row = await conn.fetchrow("""
            INSERT INTO operations_core.maintenance_teams 
            (team_code, team_name, team_name_ar, specialization, department_id,
             team_leader_employee_id, members, is_active, created_by)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            RETURNING id
        """, data['team_code'], data['team_name'], data.get('team_name_ar'),
            data.get('specialization'), data.get('department_id'),
            data.get('team_leader_employee_id'), members_json,
            data.get('is_active', True), created_by)
        
        team_id = row['id']
        logger.info(f"✅ Created maintenance team {data['team_code']} (ID: {team_id})")
        return team_id


async def create_work_order(pool: asyncpg.Pool, data: Dict, created_by: str) -> int:
    """Create maintenance work order"""
    async with pool.acquire() as conn:
        # Generate WO number
        wo_number = await generate_wo_number(pool, data['wo_type'])
        
        # Convert spare_parts_requested list to JSON string if provided
        spare_parts_json = json.dumps(data.get('spare_parts_requested')) if data.get('spare_parts_requested') else None
        
        row = await conn.fetchrow("""
            INSERT INTO operations_core.work_orders 
            (wo_number, wo_type, priority, status, asset_id, asset_location,
             title, description, failure_description,
             scheduled_start_date, scheduled_end_date, assigned_team_id, assigned_to_employee_id,
             estimated_hours, requires_spare_parts, spare_parts_requested,
             project_id, parent_wo_id, created_by)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17, $18, $19)
            RETURNING id
        """, wo_number, data['wo_type'], data.get('priority', 'normal'),
            data.get('status', 'draft'), data['asset_id'], data.get('asset_location'),
            data['title'], data.get('description'), data.get('failure_description'),
            data.get('scheduled_start_date'), data.get('scheduled_end_date'),
            data.get('assigned_team_id'), data.get('assigned_to_employee_id'),
            data.get('estimated_hours'), data.get('requires_spare_parts', False),
            spare_parts_json, data.get('project_id'),
            data.get('parent_wo_id'), created_by)
        
        wo_id = row['id']
        
        # Log status history
        await conn.execute("""
            INSERT INTO operations_core.work_order_status_history 
            (work_order_id, old_status, new_status, change_reason, changed_by)
            VALUES ($1, NULL, $2, 'Work order created', $3)
        """, wo_id, data.get('status', 'draft'), created_by)
        
        logger.info(f"✅ Created work order {wo_number} (ID: {wo_id})")
        return wo_id


async def update_work_order_status(
    pool: asyncpg.Pool,
    wo_id: int,
    new_status: str,
    reason: str,
    updated_by: str
) -> bool:
    """Update work order status with audit trail"""
    async with pool.acquire() as conn:
        # Get current status
        old_status = await conn.fetchval("""
            SELECT status FROM operations_core.work_orders WHERE id = $1
        """, wo_id)
        
        # Update status
        await conn.execute("""
            UPDATE operations_core.work_orders
            SET status = $1, updated_at = CURRENT_TIMESTAMP, updated_by = $2
            WHERE id = $3
        """, new_status, updated_by, wo_id)
        
        # Log status change
        await conn.execute("""
            INSERT INTO operations_core.work_order_status_history 
            (work_order_id, old_status, new_status, change_reason, changed_by)
            VALUES ($1, $2, $3, $4, $5)
        """, wo_id, old_status, new_status, reason, updated_by)
        
        logger.info(f"✅ Updated work order {wo_id} status: {old_status} → {new_status}")
        return True


async def complete_work_order(
    pool: asyncpg.Pool,
    wo_id: int,
    completion_data: Dict,
    completed_by: str
) -> bool:
    """Complete work order with execution details"""
    async with pool.acquire() as conn:
        await conn.execute("""
            UPDATE operations_core.work_orders
            SET status = 'completed',
                actual_start_date = $1,
                actual_end_date = $2,
                actual_hours = $3,
                work_performed = $4,
                root_cause_analysis = $5,
                labor_cost = $6,
                parts_cost = $7,
                total_cost = $8,
                completion_notes = $9,
                completed_by = $10,
                updated_at = CURRENT_TIMESTAMP,
                updated_by = $10
            WHERE id = $11
        """, completion_data.get('actual_start_date'),
            completion_data.get('actual_end_date', datetime.now()),
            completion_data.get('actual_hours'),
            completion_data.get('work_performed'),
            completion_data.get('root_cause_analysis'),
            completion_data.get('labor_cost'),
            completion_data.get('parts_cost'),
            completion_data.get('total_cost'),
            completion_data.get('completion_notes'),
            completed_by, wo_id)
        
        # Log status change
        await conn.execute("""
            INSERT INTO operations_core.work_order_status_history 
            (work_order_id, old_status, new_status, change_reason, changed_by)
            VALUES ($1, 'in_progress', 'completed', 'Work order completed', $2)
        """, wo_id, completed_by)
        
        # Update asset last maintenance date
        asset_id = await conn.fetchval("""
            SELECT asset_id FROM operations_core.work_orders WHERE id = $1
        """, wo_id)
        
        if asset_id:
            await conn.execute("""
                UPDATE operations_core.assets
                SET last_maintenance_date = $1
                WHERE id = $2
            """, completion_data.get('actual_end_date', date.today()), asset_id)
        
        logger.info(f"✅ Completed work order {wo_id}")
        return True


async def issue_spare_parts_to_work_order(
    pool: asyncpg.Pool,
    wo_id: int,
    parts: List[Dict],  # [{item_id, quantity, warehouse_id}]
    issued_by: str
) -> List[int]:
    """Issue spare parts to work order and update stock"""
    movement_ids = []
    
    async with pool.acquire() as conn:
        for part in parts:
            # Record stock movement
            movement_data = {
                'movement_type': 'out',
                'item_id': part['item_id'],
                'warehouse_id': part['warehouse_id'],
                'quantity': part['quantity'],
                'work_order_id': wo_id,
                'notes': f"Issued to work order"
            }
            
            movement_id = await record_stock_movement(pool, movement_data, issued_by)
            movement_ids.append(movement_id)
        
        # Update work order spare_parts_issued
        spare_parts_issued = [
            {'item_id': p['item_id'], 'quantity': p['quantity'], 'stock_movement_id': mid}
            for p, mid in zip(parts, movement_ids)
        ]
        spare_parts_issued_json = json.dumps(spare_parts_issued)
        
        await conn.execute("""
            UPDATE operations_core.work_orders
            SET spare_parts_issued = $1,
                updated_at = CURRENT_TIMESTAMP,
                updated_by = $2
            WHERE id = $3
        """, spare_parts_issued_json, issued_by, wo_id)
        
        logger.info(f"✅ Issued {len(parts)} parts to work order {wo_id}")
        return movement_ids


async def get_work_order(pool: asyncpg.Pool, wo_id: int) -> Optional[Dict]:
    """Get work order with full details"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT wo.*,
                   a.asset_code, a.asset_name,
                   at.type_name as asset_type_name,
                   mt.team_name, mt.specialization
            FROM operations_core.work_orders wo
            LEFT JOIN operations_core.assets a ON wo.asset_id = a.id
            LEFT JOIN operations_core.asset_types at ON a.asset_type_id = at.id
            LEFT JOIN operations_core.maintenance_teams mt ON wo.assigned_team_id = mt.id
            WHERE wo.id = $1
        """, wo_id)
        
        if row:
            return dict(row)
        return None


async def list_work_orders(pool: asyncpg.Pool, filters: Optional[Dict] = None) -> List[Dict]:
    """List work orders with filters"""
    filters = filters or {}
    conditions = []
    params = []
    
    query = """
        SELECT wo.*,
               a.asset_code, a.asset_name,
               mt.team_name
        FROM operations_core.work_orders wo
        LEFT JOIN operations_core.assets a ON wo.asset_id = a.id
        LEFT JOIN operations_core.maintenance_teams mt ON wo.assigned_team_id = mt.id
        WHERE 1=1
    """
    
    if 'status' in filters:
        params.append(filters['status'])
        conditions.append(f"wo.status = ${len(params)}")
    
    if 'wo_type' in filters:
        params.append(filters['wo_type'])
        conditions.append(f"wo.wo_type = ${len(params)}")
    
    if 'asset_id' in filters:
        params.append(filters['asset_id'])
        conditions.append(f"wo.asset_id = ${len(params)}")
    
    if 'assigned_team_id' in filters:
        params.append(filters['assigned_team_id'])
        conditions.append(f"wo.assigned_team_id = ${len(params)}")
    
    if 'priority' in filters:
        params.append(filters['priority'])
        conditions.append(f"wo.priority = ${len(params)}")
    
    if conditions:
        query += " AND " + " AND ".join(conditions)
    
    query += " ORDER BY wo.priority DESC, wo.scheduled_start_date ASC"
    
    async with pool.acquire() as conn:
        rows = await conn.fetch(query, *params)
        return [dict(row) for row in rows]


async def get_work_order_status_history(pool: asyncpg.Pool, wo_id: int) -> List[Dict]:
    """Get work order status change history"""
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT * FROM operations_core.work_order_status_history
            WHERE work_order_id = $1
            ORDER BY changed_at DESC
        """, wo_id)
        
        return [dict(row) for row in rows]


async def get_asset_maintenance_history(pool: asyncpg.Pool, asset_id: int) -> List[Dict]:
    """Get maintenance history for asset"""
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT wo.*,
                   mt.team_name, mt.specialization
            FROM operations_core.work_orders wo
            LEFT JOIN operations_core.maintenance_teams mt ON wo.assigned_team_id = mt.id
            WHERE wo.asset_id = $1
            ORDER BY wo.reported_date DESC
        """, asset_id)
        
        return [dict(row) for row in rows]
