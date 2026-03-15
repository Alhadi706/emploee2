#!/usr/bin/env python3
"""
Workflow Action Engine
======================

Purpose:
--------
Converts decision options into executable workflow instances.
Bridges the gap between AI-generated decision intelligence and 
administrative workflow execution.

Key Features:
-------------
- Maps decision types to workflow templates
- Creates workflow instances from decision options
- Logs all decision executions for audit trail
- Tracks action status through lifecycle

Decision Type → Workflow Template Mapping:
-----------------------------------------
immediate_action  → maintenance_workflow (4-step immediate intervention)
monitoring        → monitoring_workflow (3-step continuous monitoring)
delayed_action    → scheduled_maintenance_workflow (4-step planned maintenance)

Database Tables:
----------------
Input:  project_decision_options (decision_id, option_type, project_id)
Output: workflow_instances (instance_id, template_id, status)
        project_decision_actions (action_id, workflow_instance_id, status)
        decision_intelligence_log (audit trail)

Author: AI Assistant (Workflow Integration Layer)
Date: 2026-03-04
"""

import sys
import psycopg2
import logging
import json
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
import uuid

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('workflow_action_engine')

# Database configuration (Main DB - Port 5432)
DB_CONFIG = {
    'host': 'postgres',
    'port': 5432,
    'database': 'digital_employees',
    'user': 'digital',
    'password': 'DigitalPass2026!'
}

# Decision type to workflow template mapping
WORKFLOW_MAPPING = {
    'immediate_action': 'maintenance_workflow',
    'monitoring': 'monitoring_workflow',
    'delayed_action': 'scheduled_maintenance_workflow'
}


def get_db_connection():
    """
    Establish connection to Asset DB (port 5433).
    Using Asset DB as temporary solution while Main DB (5432) is corrupted.
    
    Returns:
        psycopg2 connection object
    """
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        return conn
    except Exception as e:
        logger.error(f"Database connection error: {e}")
        raise


def initialize_schema(db_conn=None):
    """
    Initialize workflow action schema if tables don't exist.
    Creates all required tables and inserts default workflow templates.
    
    Args:
        db_conn: Optional database connection (creates new if None)
    """
    should_close = db_conn is None
    if db_conn is None:
        db_conn = get_db_connection()
    
    cursor = db_conn.cursor()
    
    schema_sql = """
    -- Project Decision Actions Table
    CREATE TABLE IF NOT EXISTS project_decision_actions (
        action_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        project_id UUID NOT NULL,
        decision_id UUID NOT NULL,
        workflow_instance_id UUID,
        action_type VARCHAR(50) NOT NULL,
        initiated_by TEXT NOT NULL,
        action_status VARCHAR(50) NOT NULL DEFAULT 'initiated',
        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
        updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
    );

    CREATE INDEX IF NOT EXISTS idx_action_project ON project_decision_actions(project_id);
    CREATE INDEX IF NOT EXISTS idx_action_decision ON project_decision_actions(decision_id);
    CREATE INDEX IF NOT EXISTS idx_action_workflow ON project_decision_actions(workflow_instance_id);
    CREATE INDEX IF NOT EXISTS idx_action_status ON project_decision_actions(action_status);

    -- Decision Intelligence Log Table
    CREATE TABLE IF NOT EXISTS decision_intelligence_log (
        log_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        project_id UUID NOT NULL,
        decision_id UUID,
        workflow_instance_id UUID,
        action_type VARCHAR(50),
        event_type VARCHAR(50) NOT NULL,
        event_description TEXT,
        metadata JSONB,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
    );

    CREATE INDEX IF NOT EXISTS idx_log_project ON decision_intelligence_log(project_id);
    CREATE INDEX IF NOT EXISTS idx_log_decision ON decision_intelligence_log(decision_id);
    CREATE INDEX IF NOT EXISTS idx_log_workflow ON decision_intelligence_log(workflow_instance_id);
    CREATE INDEX IF NOT EXISTS idx_log_timestamp ON decision_intelligence_log(created_at DESC);

    -- Workflow Templates Table
    CREATE TABLE IF NOT EXISTS workflow_templates (
        template_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        template_name VARCHAR(100) NOT NULL UNIQUE,
        template_type VARCHAR(50) NOT NULL,
        description TEXT,
        steps JSONB,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
    );

    CREATE INDEX IF NOT EXISTS idx_template_name ON workflow_templates(template_name);
    CREATE INDEX IF NOT EXISTS idx_template_type ON workflow_templates(template_type);

    -- Workflow Instances Table
    CREATE TABLE IF NOT EXISTS workflow_instances (
        instance_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        template_id UUID,
        project_id UUID,
        instance_name VARCHAR(200),
        instance_status VARCHAR(50) DEFAULT 'pending',
        current_step INTEGER DEFAULT 0,
        initiated_by TEXT,
        metadata JSONB,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
        updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
    );

    CREATE INDEX IF NOT EXISTS idx_instance_project ON workflow_instances(project_id);
    CREATE INDEX IF NOT EXISTS idx_instance_template ON workflow_instances(template_id);
    CREATE INDEX IF NOT EXISTS idx_instance_status ON workflow_instances(instance_status);

    -- Insert default workflow templates
    INSERT INTO workflow_templates (template_name, template_type, description, steps)
    VALUES 
        ('maintenance_workflow', 'immediate_action', 'Immediate maintenance intervention workflow', 
         '[{"step": 1, "name": "Risk Assessment"}, {"step": 2, "name": "Resource Allocation"}, {"step": 3, "name": "Execute Maintenance"}, {"step": 4, "name": "Verification"}]'::jsonb),
        ('monitoring_workflow', 'monitoring', 'Continuous monitoring workflow', 
         '[{"step": 1, "name": "Setup Monitoring"}, {"step": 2, "name": "Regular Checks"}, {"step": 3, "name": "Report Generation"}]'::jsonb),
        ('scheduled_maintenance_workflow', 'delayed_action', 'Scheduled maintenance workflow', 
         '[{"step": 1, "name": "Schedule Planning"}, {"step": 2, "name": "Resource Preparation"}, {"step": 3, "name": "Execute Scheduled Work"}, {"step": 4, "name": "Post-Work Verification"}]'::jsonb)
    ON CONFLICT (template_name) DO NOTHING;
    """
    
    try:
        cursor.execute(schema_sql)
        db_conn.commit()
        logger.info("✓ Schema initialized successfully")
    except Exception as e:
        logger.error(f"Schema initialization error: {e}")
        db_conn.rollback()
        raise
    finally:
        cursor.close()
        if should_close:
            db_conn.close()


def fetch_decision_option(project_id: str, decision_id: str, db_conn) -> Optional[Dict[str, Any]]:
    """
    Fetch decision option details from database.
    
    Args:
        project_id: Project UUID
        decision_id: Decision UUID
        db_conn: Database connection
        
    Returns:
        Dict with decision option data or None if not found
    """
    cursor = db_conn.cursor()
    
    query = """
        SELECT 
            decision_id,
            project_id,
            option_type,
            action_description,
            expected_risk_reduction,
            estimated_cost,
            confidence_level
        FROM project_decision_options
        WHERE project_id = %s AND decision_id = %s
        LIMIT 1
    """
    
    cursor.execute(query, (project_id, decision_id))
    row = cursor.fetchone()
    cursor.close()
    
    if not row:
        return None
    
    return {
        'decision_id': row[0],
        'project_id': row[1],
        'option_type': row[2],
        'action_description': row[3],
        'expected_risk_reduction': float(row[4]) if row[4] is not None else 0.0,
        'estimated_cost': float(row[5]) if row[5] is not None else 0.0,
        'confidence_level': float(row[6]) if row[6] is not None else 0.0
    }


def get_workflow_template(template_name: str, db_conn) -> Optional[Dict[str, Any]]:
    """
    Fetch workflow template by name.
    
    Args:
        template_name: Name of workflow template
        db_conn: Database connection
        
    Returns:
        Dict with template data or None if not found
    """
    cursor = db_conn.cursor()
    
    query = """
        SELECT 
            template_id,
            template_name,
            template_type,
            description,
            steps
        FROM workflow_templates
        WHERE template_name = %s
        LIMIT 1
    """
    
    cursor.execute(query, (template_name,))
    row = cursor.fetchone()
    cursor.close()
    
    if not row:
        return None
    
    return {
        'template_id': row[0],
        'template_name': row[1],
        'template_type': row[2],
        'description': row[3],
        'steps': row[4]
    }


def create_workflow_instance(
    project_id: str,
    template_id: str,
    instance_name: str,
    initiated_by: str,
    metadata: Dict[str, Any],
    db_conn
) -> str:
    """
    Create a new workflow instance.
    
    Args:
        project_id: Project UUID
        template_id: Workflow template UUID
        instance_name: Human-readable instance name
        initiated_by: User/system initiating workflow
        metadata: Additional metadata (decision_id, costs, etc.)
        db_conn: Database connection
        
    Returns:
        workflow_instance_id: UUID of created instance
    """
    cursor = db_conn.cursor()
    instance_id = str(uuid.uuid4())
    
    insert_query = """
        INSERT INTO workflow_instances (
            instance_id,
            template_id,
            project_id,
            instance_name,
            instance_status,
            current_step,
            initiated_by,
            metadata,
            created_at
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW())
        RETURNING instance_id
    """
    
    cursor.execute(insert_query, (
        instance_id,
        template_id,
        project_id,
        instance_name,
        'pending',
        0,
        initiated_by,
        json.dumps(metadata)
    ))
    
    result = cursor.fetchone()
    db_conn.commit()
    cursor.close()
    
    logger.info(f"✓ Created workflow instance {instance_id} for project {project_id}")
    
    return result[0] if result else instance_id


def log_decision_event(
    project_id: str,
    decision_id: str,
    workflow_instance_id: str,
    action_type: str,
    event_type: str,
    event_description: str,
    metadata: Dict[str, Any],
    db_conn
):
    """
    Log decision intelligence event for audit trail.
    
    Args:
        project_id: Project UUID
        decision_id: Decision UUID
        workflow_instance_id: Workflow instance UUID
        action_type: Type of action (immediate_action, monitoring, delayed_action)
        event_type: Event type (action_initiated, workflow_created, etc.)
        event_description: Human-readable description
        metadata: Additional event metadata
        db_conn: Database connection
    """
    cursor = db_conn.cursor()
    log_id = str(uuid.uuid4())
    
    insert_query = """
        INSERT INTO decision_intelligence_log (
            log_id,
            project_id,
            decision_id,
            workflow_instance_id,
            action_type,
            event_type,
            event_description,
            metadata,
            created_at
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW())
    """
    
    cursor.execute(insert_query, (
        log_id,
        project_id,
        decision_id,
        workflow_instance_id,
        action_type,
        event_type,
        event_description,
        json.dumps(metadata)
    ))
    
    db_conn.commit()
    cursor.close()
    
    logger.info(f"✓ Logged decision event: {event_type} for project {project_id}")


def trigger_decision_action(
    project_id: str,
    decision_id: str,
    initiated_by: str,
    db_conn=None
) -> Dict[str, Any]:
    """
    Main function: Trigger workflow action from decision option.
    
    This function orchestrates the entire flow:
    1. Fetch decision option details
    2. Determine appropriate workflow template
    3. Create workflow instance
    4. Create action record
    5. Log event for audit trail
    
    Args:
        project_id: Project UUID (string)
        decision_id: Decision UUID (string)
        initiated_by: User/authority initiating action (string)
        db_conn: Optional database connection (creates new if None)
        
    Returns:
        Dict containing:
            - action_id: UUID of created action
            - project_id: Project UUID
            - decision_id: Decision UUID
            - workflow_instance_id: Created workflow instance UUID
            - action_type: Type of decision action
            - action_status: Status of action (initiated)
            - workflow_template: Name of workflow template used
            - created_at: Timestamp
            
    Raises:
        ValueError: If decision option not found or invalid template mapping
        Exception: For database errors
    """
    # Establish database connection
    should_close_conn = False
    if db_conn is None:
        db_conn = get_db_connection()
        should_close_conn = True
    
    try:
        logger.info(f"🎯 Triggering decision action for project {project_id}, decision {decision_id}")
        
        # Step 1: Fetch decision option
        decision = fetch_decision_option(project_id, decision_id, db_conn)
        if not decision:
            raise ValueError(f"Decision option {decision_id} not found for project {project_id}")
        
        action_type = decision['option_type']
        logger.info(f"  ✓ Found decision option: {action_type}")
        
        # Step 2: Determine workflow template
        if action_type not in WORKFLOW_MAPPING:
            raise ValueError(f"Invalid action type: {action_type}. Must be one of: {list(WORKFLOW_MAPPING.keys())}")
        
        template_name = WORKFLOW_MAPPING[action_type]
        template = get_workflow_template(template_name, db_conn)
        
        if not template:
            raise ValueError(f"Workflow template '{template_name}' not found")
        
        logger.info(f"  ✓ Selected workflow template: {template_name}")
        
        # Step 3: Create workflow instance
        instance_name = f"{action_type.replace('_', ' ').title()} - Project {project_id[:8]}"
        metadata = {
            'decision_id': decision_id,
            'action_description': decision['action_description'],
            'expected_risk_reduction': decision['expected_risk_reduction'],
            'estimated_cost': decision['estimated_cost'],
            'confidence_level': decision['confidence_level'],
            'initiated_by': initiated_by
        }
        
        workflow_instance_id = create_workflow_instance(
            project_id,
            template['template_id'],
            instance_name,
            initiated_by,
            metadata,
            db_conn
        )
        
        logger.info(f"  ✓ Created workflow instance: {workflow_instance_id}")
        
        # Step 4: Create action record
        cursor = db_conn.cursor()
        action_id = str(uuid.uuid4())
        
        action_insert = """
            INSERT INTO project_decision_actions (
                action_id,
                project_id,
                decision_id,
                workflow_instance_id,
                action_type,
                initiated_by,
                action_status,
                created_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())
            RETURNING action_id, created_at
        """
        
        cursor.execute(action_insert, (
            action_id,
            project_id,
            decision_id,
            workflow_instance_id,
            action_type,
            initiated_by,
            'initiated'
        ))
        
        result = cursor.fetchone()
        db_conn.commit()
        cursor.close()
        
        logger.info(f"  ✓ Created action record: {action_id}")
        
        # Step 5: Log decision execution
        log_decision_event(
            project_id,
            decision_id,
            workflow_instance_id,
            action_type,
            'action_initiated',
            f"Decision action '{action_type}' initiated by {initiated_by}. Workflow instance {workflow_instance_id} created.",
            {
                'action_id': action_id,
                'template_name': template_name,
                'instance_name': instance_name,
                'expected_risk_reduction': decision['expected_risk_reduction'],
                'estimated_cost': decision['estimated_cost']
            },
            db_conn
        )
        
        logger.info(f"  ✓ Logged decision event")
        
        # Build response
        response = {
            'action_id': action_id,
            'project_id': project_id,
            'decision_id': decision_id,
            'workflow_instance_id': workflow_instance_id,
            'action_type': action_type,
            'action_status': 'initiated',
            'workflow_template': template_name,
            'created_at': result[1].isoformat() if result else datetime.now().isoformat()
        }
        
        logger.info(f"✅ Successfully triggered decision action for project {project_id}")
        
        return response
        
    except Exception as e:
        logger.error(f"❌ Error triggering decision action: {e}")
        raise
        
    finally:
        if should_close_conn and db_conn:
            db_conn.close()


# =============================================================================
# CLI Interface (for testing)
# =============================================================================

def main():
    """
    CLI interface for testing workflow action triggering.
    
    Usage:
        python3 workflow_action_engine.py <project_id> <decision_id> <initiated_by>
    """
    if len(sys.argv) < 3:
        print("Usage: python3 workflow_action_engine.py <project_id> <decision_id> [initiated_by]")
        print("\nExample:")
        print("  python3 workflow_action_engine.py ec2340ff-dc5b-499f-ada4-9e36329ff904 afa2e7ae-184b-4714-be48-d50cccfa928d authority_user")
        sys.exit(1)
    
    project_id = sys.argv[1]
    decision_id = sys.argv[2]
    initiated_by = sys.argv[3] if len(sys.argv) > 3 else 'cli_user'
    
    print(f"\n{'='*80}")
    print(f"Workflow Action Engine - CLI Test")
    print(f"{'='*80}")
    print(f"Project ID: {project_id}")
    print(f"Decision ID: {decision_id}")
    print(f"Initiated By: {initiated_by}")
    print(f"{'='*80}\n")
    
    try:
        # Initialize schema first
        print("Initializing schema...")
        initialize_schema()
        print()
        
        # Trigger action
        result = trigger_decision_action(project_id, decision_id, initiated_by)
        
        print(f"\n✅ Action Triggered Successfully!")
        print(f"{'='*80}\n")
        print(f"  Action ID: {result['action_id']}")
        print(f"  Workflow Instance: {result['workflow_instance_id']}")
        print(f"  Action Type: {result['action_type']}")
        print(f"  Workflow Template: {result['workflow_template']}")
        print(f"  Status: {result['action_status']}")
        print(f"  Created: {result['created_at']}")
        print(f"\n{'='*80}\n")
        
    except Exception as e:
        print(f"\n❌ Error: {e}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
