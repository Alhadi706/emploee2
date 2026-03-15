#!/usr/bin/env python3
"""
Create workflow schema on Main DB (port 5432)
"""

import psycopg2

print("Creating workflow schema on Main DB (port 5432)...")

conn = psycopg2.connect(
    host='localhost',
    port=5432,
    database='digital_employees',
    user='digital',
    password='DigitalPass2026!'
)

cur = conn.cursor()

# Create tables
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

-- Workflow Templates Table
CREATE TABLE IF NOT EXISTS workflow_templates (
    template_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    template_name VARCHAR(100) NOT NULL UNIQUE,
    template_type VARCHAR(50) NOT NULL,
    description TEXT,
    steps JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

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

-- Create test decision option table
CREATE TABLE IF NOT EXISTS project_decision_options (
    decision_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL,
    option_type VARCHAR(50) NOT NULL,
    action_description TEXT,
    expected_risk_reduction NUMERIC(5,2),
    estimated_cost NUMERIC(15,2),
    confidence_level NUMERIC(3,2),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Insert test decision option
INSERT INTO project_decision_options (decision_id, project_id, option_type, action_description, expected_risk_reduction, estimated_cost, confidence_level)
VALUES 
    ('afa2e7ae-184b-4714-be48-d50cccfa928d', 'ec2340ff-dc5b-499f-ada4-9e36329ff904', 'immediate_action', 
     'Perform immediate maintenance intervention', 61.2, 1593000.0, 0.80)
ON CONFLICT (decision_id) DO NOTHING;
"""

try:
    cur.execute(schema_sql)
    conn.commit()
    print("✅ Schema created successfully")
    
    # Verify tables
    cur.execute("""
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_name IN ('workflow_templates', 'workflow_instances', 'project_decision_actions', 'decision_intelligence_log', 'project_decision_options')
        ORDER BY table_name
    """)
    tables = [row[0] for row in cur.fetchall()]
    print(f"✅ Found {len(tables)}/5 tables: {tables}")
    
    # Verify templates
    cur.execute("SELECT template_name FROM workflow_templates")
    templates = [row[0] for row in cur.fetchall()]
    print(f"✅ Workflow templates: {templates}")
    
    # Verify test decision
    cur.execute("SELECT COUNT(*) FROM project_decision_options")
    decision_count = cur.fetchone()[0]
    print(f"✅ Decision options: {decision_count}")
    
except Exception as e:
    print(f"❌ Error: {e}")
    conn.rollback()
    import traceback
    traceback.print_exc()
finally:
    cur.close()
    conn.close()

print("\n✅ Setup complete!")
