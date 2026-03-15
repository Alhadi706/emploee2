#!/usr/bin/env python3
"""
Spatial Intelligence Database Schema Setup
===========================================
Purpose: Create tables for Phase 12 Spatial Intelligence system
Date: March 4, 2026

Tables:
- project_spatial_analyses: Main analysis records
- project_spatial_conflicts: Individual conflict records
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
-- PROJECT SPATIAL ANALYSES TABLE
-- =====================================================
-- Stores overall spatial intelligence analysis results

CREATE TABLE IF NOT EXISTS project_spatial_analyses (
    analysis_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES unified_projects(project_id) ON DELETE CASCADE,
    
    -- Overall assessment
    overall_risk_level VARCHAR(20) NOT NULL CHECK (overall_risk_level IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    overall_confidence DECIMAL(3,2) CHECK (overall_confidence >= 0 AND overall_confidence <= 1),
    total_conflicts INTEGER DEFAULT 0,
    
    -- Full analysis results (JSON)
    analysis_results JSONB DEFAULT '{}',
    
    -- Metadata
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID
);

CREATE INDEX IF NOT EXISTS idx_spatial_analyses_project ON project_spatial_analyses(project_id);
CREATE INDEX IF NOT EXISTS idx_spatial_analyses_created ON project_spatial_analyses(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_spatial_analyses_risk ON project_spatial_analyses(overall_risk_level);

-- =====================================================
-- PROJECT SPATIAL CONFLICTS TABLE
-- =====================================================
-- Individual conflicts and risks detected

CREATE TABLE IF NOT EXISTS project_spatial_conflicts (
    conflict_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES unified_projects(project_id) ON DELETE CASCADE,
    analysis_id UUID REFERENCES project_spatial_analyses(analysis_id) ON DELETE CASCADE,
    
    -- Conflict classification
    conflict_type VARCHAR(100) NOT NULL CHECK (conflict_type IN (
        'project_overlap',
        'infrastructure_conflict',
        'ownership_conflict',
        'geological_risk',
        'historical_activity'
    )),
    
    -- Conflicting object details
    conflicting_object_id UUID,
    conflicting_object_name VARCHAR(500),
    conflicting_object_type VARCHAR(100),
    
    -- Spatial data (optional)
    conflict_geometry GEOMETRY(Geometry, 4326),
    conflict_bounds GEOMETRY(Polygon, 4326),
    
    -- Risk assessment
    risk_level VARCHAR(20) NOT NULL CHECK (risk_level IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    confidence_score DECIMAL(3,2) CHECK (confidence_score >= 0 AND confidence_score <= 1),
    
    -- Details
    description TEXT,
    suggested_action TEXT,
    
    -- Metrics (JSON for flexibility)
    conflict_metrics JSONB DEFAULT '{}',  -- distance, overlap_area, etc.
    
    -- Detection source
    detected_from VARCHAR(200),  -- 'postgis_spatial_analysis', 'satellite_imagery', etc.
    
    -- Status
    conflict_status VARCHAR(50) DEFAULT 'detected' CHECK (conflict_status IN (
        'detected', 'investigating', 'resolved', 'accepted_risk', 'mitigated'
    )),
    
    -- Resolution
    resolution_notes TEXT,
    resolved_at TIMESTAMP WITH TIME ZONE,
    resolved_by UUID,
    
    -- Metadata
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_spatial_conflicts_project ON project_spatial_conflicts(project_id);
CREATE INDEX IF NOT EXISTS idx_spatial_conflicts_analysis ON project_spatial_conflicts(analysis_id);
CREATE INDEX IF NOT EXISTS idx_spatial_conflicts_type ON project_spatial_conflicts(conflict_type);
CREATE INDEX IF NOT EXISTS idx_spatial_conflicts_risk ON project_spatial_conflicts(risk_level);
CREATE INDEX IF NOT EXISTS idx_spatial_conflicts_status ON project_spatial_conflicts(conflict_status);
CREATE INDEX IF NOT EXISTS idx_spatial_conflicts_created ON project_spatial_conflicts(created_at DESC);

-- Spatial index for conflict geometries
CREATE INDEX IF NOT EXISTS idx_spatial_conflicts_geometry 
ON project_spatial_conflicts USING GIST(conflict_geometry);

-- =====================================================
-- SUPPORTING TABLES (OPTIONAL - FOR ADVANCED FEATURES)
-- =====================================================

-- Satellite Image Cache (for historical analysis)
CREATE TABLE IF NOT EXISTS satellite_image_cache (
    image_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    capture_date DATE NOT NULL,
    image_source VARCHAR(100),
    image_bounds GEOMETRY(Polygon, 4326),
    resolution_meters DECIMAL(10,2),
    
    -- Analysis results
    analysis_results JSONB DEFAULT '{}',
    detected_features JSONB DEFAULT '[]',
    confidence_score DECIMAL(3,2),
    
    -- Storage
    image_url TEXT,
    thumbnail_url TEXT,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_satellite_images_bounds 
ON satellite_image_cache USING GIST(image_bounds);
CREATE INDEX IF NOT EXISTS idx_satellite_images_date 
ON satellite_image_cache(capture_date DESC);

-- Geo-Intelligence Memory (historical events)
CREATE TABLE IF NOT EXISTS geo_intelligence_memory (
    memory_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    event_type VARCHAR(100) NOT NULL,
    event_date DATE,
    event_location GEOMETRY(Point, 4326),
    event_description TEXT,
    confidence_level DECIMAL(3,2),
    
    event_data JSONB DEFAULT '{}',
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_geo_memory_location 
ON geo_intelligence_memory USING GIST(event_location);
CREATE INDEX IF NOT EXISTS idx_geo_memory_type 
ON geo_intelligence_memory(event_type);
CREATE INDEX IF NOT EXISTS idx_geo_memory_date 
ON geo_intelligence_memory(event_date DESC);

-- Soil Data Layer (geological analysis)
CREATE TABLE IF NOT EXISTS soil_data_layer (
    soil_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    soil_type VARCHAR(100),
    soil_boundary GEOMETRY(Polygon, 4326),
    
    -- Physical properties
    bearing_capacity_kpa DECIMAL(10,2),
    moisture_content_pct DECIMAL(5,2),
    permeability_m_per_day DECIMAL(10,6),
    stability_rating INTEGER CHECK (stability_rating BETWEEN 1 AND 5),
    
    -- Additional data
    soil_properties JSONB DEFAULT '{}',
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_soil_boundary 
ON soil_data_layer USING GIST(soil_boundary);
CREATE INDEX IF NOT EXISTS idx_soil_type 
ON soil_data_layer(soil_type);

-- Subsidence Monitoring
CREATE TABLE IF NOT EXISTS subsidence_monitoring (
    monitoring_point_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    monitoring_location GEOMETRY(Point, 4326) NOT NULL,
    
    -- Measurements
    measurement_date DATE NOT NULL,
    subsidence_rate_mm_per_year DECIMAL(10,2),
    cumulative_displacement_mm DECIMAL(10,2),
    
    -- Monitoring data
    monitoring_data JSONB DEFAULT '{}',
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_subsidence_location 
ON subsidence_monitoring USING GIST(monitoring_location);
CREATE INDEX IF NOT EXISTS idx_subsidence_date 
ON subsidence_monitoring(measurement_date DESC);

-- =====================================================
-- UPDATE TRIGGER FOR CONFLICT UPDATED_AT
-- =====================================================
CREATE OR REPLACE FUNCTION update_conflict_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_update_conflict_timestamp
    BEFORE UPDATE ON project_spatial_conflicts
    FOR EACH ROW
    EXECUTE FUNCTION update_conflict_updated_at();

-- =====================================================
-- INSERT TEST DATA (for testing)
-- =====================================================

-- Test spatial analysis for test project
DO $$
DECLARE
    test_project_id UUID := 'ec2340ff-dc5b-499f-ada4-9e36329ff904'::uuid;
    test_analysis_id UUID;
BEGIN
    -- Check if project exists
    IF EXISTS (SELECT 1 FROM unified_projects WHERE project_id = test_project_id) THEN
        
        -- Insert test analysis
        INSERT INTO project_spatial_analyses (
            analysis_id,
            project_id,
            overall_risk_level,
            overall_confidence,
            total_conflicts,
            analysis_results
        ) VALUES (
            gen_random_uuid(),
            test_project_id,
            'MEDIUM',
            0.78,
            2,
            '{"summary": "Test spatial analysis"}'::jsonb
        )
        RETURNING analysis_id INTO test_analysis_id;
        
        -- Insert test conflicts
        INSERT INTO project_spatial_conflicts (
            project_id,
            analysis_id,
            conflict_type,
            risk_level,
            confidence_score,
            description,
            suggested_action,
            detected_from
        ) VALUES 
        (
            test_project_id,
            test_analysis_id,
            'historical_activity',
            'MEDIUM',
            0.72,
            'Possible historical excavation activity detected in 2017',
            'Verification recommended before excavation',
            'pattern_analysis'
        ),
        (
            test_project_id,
            test_analysis_id,
            'geological_risk',
            'MEDIUM',
            0.75,
            'Sandy soil detected. Verify bearing capacity',
            'Standard geotechnical investigation recommended',
            'soil_pattern_analysis'
        );
        
        RAISE NOTICE 'Test data inserted successfully';
    ELSE
        RAISE NOTICE 'Test project not found - skipping test data';
    END IF;
END $$;
"""

def setup_spatial_intelligence_schema():
    """Create spatial intelligence tables and insert test data."""
    print("Setting up Spatial Intelligence Database Schema...")
    print("=" * 80)
    
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    
    try:
        # Execute schema creation
        cur.execute(SCHEMA_SQL)
        conn.commit()
        print("✅ Schema created successfully")
        
        # Verify main tables
        cur.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND table_name IN (
                'project_spatial_analyses',
                'project_spatial_conflicts',
                'satellite_image_cache',
                'geo_intelligence_memory',
                'soil_data_layer',
                'subsidence_monitoring'
            )
            ORDER BY table_name;
        """)
        tables = [row[0] for row in cur.fetchall()]
        print(f"✅ Found {len(tables)}/6 tables: {tables}")
        
        # Count test data
        test_project = 'ec2340ff-dc5b-499f-ada4-9e36329ff904'
        
        cur.execute("""
            SELECT COUNT(*) FROM project_spatial_analyses WHERE project_id = %s
        """, (test_project,))
        analyses_count = cur.fetchone()[0]
        
        cur.execute("""
            SELECT COUNT(*) FROM project_spatial_conflicts WHERE project_id = %s
        """, (test_project,))
        conflicts_count = cur.fetchone()[0]
        
        print(f"✅ Test data for project {test_project}:")
        print(f"   Spatial analyses: {analyses_count}")
        print(f"   Detected conflicts: {conflicts_count}")
        
        # Show table statistics
        print("\n📊 Table Statistics:")
        for table in ['project_spatial_analyses', 'project_spatial_conflicts']:
            cur.execute(f"SELECT COUNT(*) FROM {table};")
            count = cur.fetchone()[0]
            print(f"   {table}: {count} records")
        
        print("\n✅ Setup complete!")
        
    except Exception as e:
        conn.rollback()
        print(f"❌ Error: {e}")
        raise
    finally:
        cur.close()
        conn.close()

if __name__ == '__main__':
    setup_spatial_intelligence_schema()
