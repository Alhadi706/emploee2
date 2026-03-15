#!/usr/bin/env python3
"""
Setup Intelligence Pipeline Tables
===================================
Purpose: Create tables for Phase 11 Executive Summary system
Date: March 4, 2026

Creates tables for:
- Risk Summary (project_risk_summary)
- Causal Analysis (project_causal_analysis)
- Simulations (project_simulations)
- Narratives (project_narratives)
"""

import psycopg2

DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'digital_employees',
    'user': 'digital',
    'password': 'DigitalPass2026!'
}

SCHEMA_SQL = """
-- =====================================================
-- PROJECT RISK SUMMARY TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS project_risk_summary (
    risk_summary_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES unified_projects(project_id) ON DELETE CASCADE,
    
    highest_risk_score DECIMAL(5,2) NOT NULL,
    highest_risk_category VARCHAR(50) NOT NULL,
    average_confidence DECIMAL(5,2),
    
    risk_details JSONB DEFAULT '{}',
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID
);

CREATE INDEX IF NOT EXISTS idx_risk_summary_project ON project_risk_summary(project_id);
CREATE INDEX IF NOT EXISTS idx_risk_summary_created ON project_risk_summary(created_at DESC);

-- =====================================================
-- PROJECT CAUSAL ANALYSIS TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS project_causal_analysis (
    causal_analysis_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES unified_projects(project_id) ON DELETE CASCADE,
    
    root_cause TEXT NOT NULL,
    final_effect TEXT NOT NULL,
    chain_depth INTEGER DEFAULT 0,
    
    causal_chain JSONB DEFAULT '[]',
    confidence_metrics JSONB DEFAULT '{}',
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID
);

CREATE INDEX IF NOT EXISTS idx_causal_project ON project_causal_analysis(project_id);
CREATE INDEX IF NOT EXISTS idx_causal_created ON project_causal_analysis(created_at DESC);

-- =====================================================
-- PROJECT SIMULATIONS TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS project_simulations (
    simulation_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES unified_projects(project_id) ON DELETE CASCADE,
    
    simulation_type VARCHAR(100) DEFAULT 'standard',
    projected_risk_score DECIMAL(5,2),
    risk_reduction_percentage DECIMAL(5,2),
    financial_impact_estimate_median DECIMAL(15,2),
    
    simulation_results JSONB DEFAULT '{}',
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID
);

CREATE INDEX IF NOT EXISTS idx_simulation_project ON project_simulations(project_id);
CREATE INDEX IF NOT EXISTS idx_simulation_created ON project_simulations(created_at DESC);

-- =====================================================
-- PROJECT NARRATIVES TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS project_narratives (
    narrative_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES unified_projects(project_id) ON DELETE CASCADE,
    
    headline TEXT,
    situation_summary TEXT,
    narrative_type VARCHAR(50) DEFAULT 'standard',
    
    full_narrative JSONB DEFAULT '{}',
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID
);

CREATE INDEX IF NOT EXISTS idx_narrative_project ON project_narratives(project_id);
CREATE INDEX IF NOT EXISTS idx_narrative_created ON project_narratives(created_at DESC);

-- =====================================================
-- INSERT TEST DATA
-- =====================================================
-- Risk Summary
INSERT INTO project_risk_summary (
    project_id,
    highest_risk_score,
    highest_risk_category,
    average_confidence
) VALUES (
    'ec2340ff-dc5b-499f-ada4-9e36329ff904'::uuid,
    32.75,
    'MODERATE',
    0.81
) ON CONFLICT DO NOTHING;

-- Causal Analysis
INSERT INTO project_causal_analysis (
    project_id,
    root_cause,
    final_effect,
    chain_depth
) VALUES (
    'ec2340ff-dc5b-499f-ada4-9e36329ff904'::uuid,
    'Asset degradation accelerating',
    'Financial and infrastructure disruption',
    3
) ON CONFLICT DO NOTHING;

-- Simulation
INSERT INTO project_simulations (
    project_id,
    simulation_type,
    projected_risk_score,
    risk_reduction_percentage,
    financial_impact_estimate_median
) VALUES (
    'ec2340ff-dc5b-499f-ada4-9e36329ff904'::uuid,
    'preventive_maintenance',
    10.25,
    22.5,
    331875
) ON CONFLICT DO NOTHING;

-- Narrative
INSERT INTO project_narratives (
    project_id,
    headline,
    situation_summary,
    narrative_type
) VALUES (
    'ec2340ff-dc5b-499f-ada4-9e36329ff904'::uuid,
    'Urgent: Asset Deterioration Requires Immediate Action',
    'Critical infrastructure showing signs of accelerated degradation with projected financial impact of $331K. Immediate preventive maintenance recommended to reduce risk by 22.5%.',
    'executive'
) ON CONFLICT DO NOTHING;
"""

def setup_intelligence_tables():
    """Create intelligence pipeline tables and insert test data."""
    print("Setting up Intelligence Pipeline Tables...")
    print("=" * 80)
    
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    
    try:
        # Execute schema creation
        cur.execute(SCHEMA_SQL)
        conn.commit()
        print("✅ Schema created successfully")
        
        # Verify tables
        cur.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND table_name IN (
                'project_risk_summary',
                'project_causal_analysis',
                'project_simulations',
                'project_narratives'
            )
            ORDER BY table_name;
        """)
        tables = [row[0] for row in cur.fetchall()]
        print(f"✅ Found {len(tables)}/4 tables: {tables}")
        
        # Count test data
        test_project = 'ec2340ff-dc5b-499f-ada4-9e36329ff904'
        
        cur.execute("SELECT COUNT(*) FROM project_risk_summary WHERE project_id = %s", (test_project,))
        risk_count = cur.fetchone()[0]
        
        cur.execute("SELECT COUNT(*) FROM project_causal_analysis WHERE project_id = %s", (test_project,))
        causal_count = cur.fetchone()[0]
        
        cur.execute("SELECT COUNT(*) FROM project_simulations WHERE project_id = %s", (test_project,))
        sim_count = cur.fetchone()[0]
        
        cur.execute("SELECT COUNT(*) FROM project_narratives WHERE project_id = %s", (test_project,))
        narrative_count = cur.fetchone()[0]
        
        print(f"✅ Test data for project {test_project}:")
        print(f"   Risk summaries: {risk_count}")
        print(f"   Causal analyses: {causal_count}")
        print(f"   Simulations: {sim_count}")
        print(f"   Narratives: {narrative_count}")
        
        print("\n✅ Setup complete!")
        
    except Exception as e:
        conn.rollback()
        print(f"❌ Error: {e}")
        raise
    finally:
        cur.close()
        conn.close()

if __name__ == '__main__':
    setup_intelligence_tables()
