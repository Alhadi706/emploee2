#!/usr/bin/env python3
"""Insert test project for workflow action testing."""
import psycopg2

DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'digital_employees',
    'user': 'digital',
    'password': 'DigitalPass2026!'
}

def insert_test_project():
    """Insert test project with specific ID for testing."""
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    
    # Check if project already exists
    cur.execute("""
        SELECT project_id, project_name 
        FROM unified_projects 
        WHERE project_id = 'ec2340ff-dc5b-499f-ada4-9e36329ff904'::uuid;
    """)
    existing = cur.fetchone()
    
    if existing:
        print(f"✅ Project already exists: {existing[0]} - {existing[1]}")
    else:
        # Insert test project
        cur.execute("""
            INSERT INTO unified_projects (
                project_id,
                project_name,
                authority_id,
                entity_type,
                project_status,
                priority,
                created_at,
                updated_at
            ) VALUES (
                'ec2340ff-dc5b-499f-ada4-9e36329ff904'::uuid,
                'Test Project for Workflow Actions',
                '00000000-0000-0000-0000-000000000001'::uuid,
                'maintenance',
                'in_progress',
                'high',
                NOW(),
                NOW()
            );
        """)
        conn.commit()
        print("✅ Test project inserted successfully")
    
    # Verify
    cur.execute("SELECT COUNT(*) FROM unified_projects;")
    count = cur.fetchone()[0]
    print(f"✅ Total projects in unified_projects: {count}")
    
    cur.close()
    conn.close()

if __name__ == '__main__':
    insert_test_project()
