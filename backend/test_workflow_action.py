#!/usr/bin/env python3
"""
Test script for workflow action engine
Creates test decision option and triggers workflow action
"""

import psycopg2
import uuid
from datetime import datetime

# Database configuration - Asset DB
DB_CONFIG = {
    'host': 'host.docker.internal',
    'port': 5433,
    'database': 'digital_employees',
    'user': 'asset_service',
    'password': 'AssetIntel2026!SecurePass#AI'
}

print("\n" + "="*80)
print("Workflow Action Engine - Integration Test")
print("="*80 + "\n")

# Step 1: Connect to database
print("[1/6] Connecting to database (port 5433)...")
conn = psycopg2.connect(**DB_CONFIG)
cur = conn.cursor()
print("  ✓ Connected successfully\n")

# Step 2: Initialize schema
print("[2/6] Initializing workflow schema...")
try:
    from workflow_action_engine import initialize_schema
    initialize_schema(conn)
    print("  ✓ Schema initialized\n")
except Exception as e:
    print(f"  ⚠️  Schema might already exist: {e}\n")

# Step 3: Create test decision option
print("[3/6] Creating test decision option...")
test_project_id = 'ec2340ff-dc5b-499f-ada4-9e36329ff904'
test_decision_id = str(uuid.uuid4())

try:
    # Check if table exists
    cur.execute("SELECT 1 FROM information_schema.tables WHERE table_name = 'project_decision_options'")
    if not cur.fetchone():
        # Create the table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS project_decision_options (
                decision_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                project_id UUID NOT NULL,
                option_type VARCHAR(50) NOT NULL,
                action_description TEXT,
                expected_risk_reduction NUMERIC(5,2),
                estimated_cost NUMERIC(15,2),
                confidence_level NUMERIC(3,2),
                created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
            )
        """)
        conn.commit()
        print("  ✓ Created project_decision_options table")
    
    # Insert test decision
    cur.execute("""
        INSERT INTO project_decision_options (
            decision_id, project_id, option_type, action_description,
            expected_risk_reduction, estimated_cost, confidence_level
        ) VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (decision_id) DO NOTHING
        RETURNING decision_id
    """, (
        test_decision_id,
        test_project_id,
        'immediate_action',
        'Perform immediate maintenance intervention to address high-risk conditions',
        61.2,
        1593000.0,
        0.80
    ))
    
    result = cur.fetchone()
    if result:
        print(f"  ✓ Created decision option: {test_decision_id}")
    else:
        print(f"  ℹ️  Decision option already exists: {test_decision_id}")
    
    conn.commit()
except Exception as e:
    print(f"  ⚠️  Error creating decision: {e}")
    conn.rollback()

print()

# Step 4: Trigger workflow action
print("[4/6] Triggering workflow action...")
try:
    from workflow_action_engine import trigger_decision_action
    
    result = trigger_decision_action(
        project_id=test_project_id,
        decision_id=test_decision_id,
        initiated_by='integration_test',
        db_conn=conn
    )
    
    print(f"  ✓ Action triggered successfully!")
    print(f"    Action ID: {result['action_id']}")
    print(f"    Workflow Instance: {result['workflow_instance_id']}")
    print(f"    Action Type: {result['action_type']}")
    print(f"    Status: {result['action_status']}")
    print(f"    Template: {result['workflow_template']}")
except Exception as e:
    print(f"  ❌ Error triggering action: {e}")
    import traceback
    traceback.print_exc()

print()

# Step 5: Verify database records
print("[5/6] Verifying database records...")

cur.execute("SELECT COUNT(*) FROM workflow_instances WHERE project_id = %s", (test_project_id,))
workflow_count = cur.fetchone()[0]
print(f"  ✓ Workflow instances: {workflow_count}")

cur.execute("SELECT COUNT(*) FROM project_decision_actions WHERE project_id = %s", (test_project_id,))
action_count = cur.fetchone()[0]
print(f"  ✓ Decision actions: {action_count}")

cur.execute("SELECT COUNT(*) FROM decision_intelligence_log WHERE project_id = %s", (test_project_id,))
log_count = cur.fetchone()[0]
print(f"  ✓ Intelligence log entries: {log_count}")

print()

# Step 6: Display recent workflow instance
print("[6/6] Recent workflow instance:")
cur.execute("""
    SELECT instance_id, instance_name, instance_status, current_step, created_at
    FROM workflow_instances
    WHERE project_id = %s
    ORDER BY created_at DESC
    LIMIT 1
""", (test_project_id,))

row = cur.fetchone()
if row:
    print(f"  Instance ID: {row[0]}")
    print(f"  Name: {row[1]}")
    print(f"  Status: {row[2]}")
    print(f"  Current Step: {row[3]}")
    print(f"  Created: {row[4]}")
else:
    print("  No workflow instances found")

# Cleanup
cur.close()
conn.close()

print("\n" + "="*80)
print("✅ Integration Test Complete")
print("="*80 + "\n")
