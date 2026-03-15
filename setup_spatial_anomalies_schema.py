#!/usr/bin/env python3
"""
Spatial Anomalies Database Schema Setup
Phase 15 - Temporal Environmental Anomaly Detection

Creates table for storing detected environmental anomalies:
- spatial_anomalies (anomaly records with severity and confidence)

Author: Digital Employees System
Date: March 4, 2026
"""

import psycopg2
from psycopg2.extras import RealDictCursor
import uuid
from datetime import datetime, timedelta

# Database connection parameters
DB_CONFIG = {
    'host': 'localhost',
    'database': 'digital_employees',
    'user': 'digital',
    'password': 'DigitalPass2026!',
    'port': 5432
}

def create_spatial_anomalies_table():
    """Create spatial_anomalies table for temporal anomaly detection"""
    
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    
    print("🔍 Setting up Temporal Environmental Anomaly Detection...")
    print("=" * 60)
    
    # Enable PostGIS if not already enabled
    try:
        cur.execute("CREATE EXTENSION IF NOT EXISTS postgis;")
        conn.commit()
        print("✅ PostGIS extension verified")
    except Exception as e:
        print(f"⚠️ PostGIS extension: {e}")
        conn.rollback()
    
    # Create spatial_anomalies table
    print("\n[1/1] Creating spatial_anomalies table...")
    cur.execute("""
        DROP TABLE IF EXISTS spatial_anomalies CASCADE;
        CREATE TABLE spatial_anomalies (
            anomaly_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
            project_id UUID NOT NULL,
            authority_id UUID NOT NULL,
            
            -- Spatial reference
            geometry GEOMETRY(POINT, 4326),
            buffer_meters INT DEFAULT 1000,
            
            -- Anomaly classification
            anomaly_type VARCHAR(50) NOT NULL,
            anomaly_category VARCHAR(30),
            severity VARCHAR(20) NOT NULL DEFAULT 'MODERATE',
            confidence FLOAT NOT NULL CHECK (confidence BETWEEN 0.0 AND 1.0),
            
            -- Data comparison
            detected_value FLOAT NOT NULL,
            baseline_value FLOAT NOT NULL,
            baseline_stddev FLOAT,
            deviation_percentage FLOAT,
            z_score FLOAT,
            
            -- Temporal context
            detection_period_start TIMESTAMP WITH TIME ZONE NOT NULL,
            detection_period_end TIMESTAMP WITH TIME ZONE NOT NULL,
            baseline_period_start TIMESTAMP WITH TIME ZONE NOT NULL,
            baseline_period_end TIMESTAMP WITH TIME ZONE NOT NULL,
            
            -- Analysis metadata
            description TEXT,
            impact_assessment TEXT,
            recommended_actions TEXT,
            data_source VARCHAR(100),
            data_points_recent INT DEFAULT 0,
            data_points_baseline INT DEFAULT 0,
            
            -- Status tracking
            status VARCHAR(20) DEFAULT 'active',
            resolution_notes TEXT,
            resolved_at TIMESTAMP WITH TIME ZONE,
            
            -- Alert metadata
            alert_sent BOOLEAN DEFAULT FALSE,
            alert_sent_at TIMESTAMP WITH TIME ZONE,
            alert_recipients JSONB,
            
            -- Timestamps
            detected_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
            last_updated TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
            
            -- Constraints
            CONSTRAINT valid_severity CHECK (severity IN ('LOW', 'MODERATE', 'HIGH', 'CRITICAL')),
            CONSTRAINT valid_status CHECK (status IN ('active', 'acknowledged', 'resolved', 'false_positive')),
            CONSTRAINT valid_anomaly_type CHECK (anomaly_type IN (
                'ndvi_drop', 'ndvi_spike', 'soil_moisture_spike', 'soil_moisture_drop',
                'rainfall_excess', 'rainfall_deficit', 'temperature_spike', 'multi_factor'
            )),
            CONSTRAINT valid_category CHECK (anomaly_category IN (
                'vegetation', 'hydrology', 'meteorology', 'multi_domain', NULL
            ))
        );
        
        -- Indexes for efficient queries
        CREATE INDEX idx_spatial_anomalies_project 
        ON spatial_anomalies (project_id);
        
        CREATE INDEX idx_spatial_anomalies_authority 
        ON spatial_anomalies (authority_id);
        
        CREATE INDEX idx_spatial_anomalies_type 
        ON spatial_anomalies (anomaly_type);
        
        CREATE INDEX idx_spatial_anomalies_severity 
        ON spatial_anomalies (severity);
        
        CREATE INDEX idx_spatial_anomalies_status 
        ON spatial_anomalies (status);
        
        CREATE INDEX idx_spatial_anomalies_detected 
        ON spatial_anomalies (detected_at DESC);
        
        CREATE INDEX idx_spatial_anomalies_confidence 
        ON spatial_anomalies (confidence DESC);
        
        -- Spatial index for geometry queries
        CREATE INDEX idx_spatial_anomalies_geometry 
        ON spatial_anomalies USING GIST(geometry);
        
        -- Composite index for active anomalies
        CREATE INDEX idx_spatial_anomalies_active 
        ON spatial_anomalies (project_id, status, severity) 
        WHERE status = 'active';
        
        -- GIN index for JSONB alert recipients
        CREATE INDEX idx_spatial_anomalies_recipients 
        ON spatial_anomalies USING GIN(alert_recipients);
        
        COMMENT ON TABLE spatial_anomalies IS 'Detected temporal environmental anomalies from satellite data analysis';
        COMMENT ON COLUMN spatial_anomalies.anomaly_type IS 'Type of anomaly detected (ndvi_drop, soil_moisture_spike, etc.)';
        COMMENT ON COLUMN spatial_anomalies.severity IS 'Risk severity: LOW, MODERATE, HIGH, CRITICAL';
        COMMENT ON COLUMN spatial_anomalies.confidence IS 'Statistical confidence in anomaly detection (0.0 to 1.0)';
        COMMENT ON COLUMN spatial_anomalies.z_score IS 'Standard deviations from baseline mean';
        COMMENT ON COLUMN spatial_anomalies.deviation_percentage IS 'Percentage deviation from baseline';
    """)
    conn.commit()
    print("✅ Table 'spatial_anomalies' created successfully")
    
    # Verify table creation
    print("\n" + "=" * 60)
    print("Verifying table creation...")
    
    cur.execute("""
        SELECT COUNT(*) FROM information_schema.tables 
        WHERE table_name = 'spatial_anomalies' AND table_schema = 'public'
    """)
    exists = cur.fetchone()[0] > 0
    print(f"{'✅' if exists else '❌'} Table 'spatial_anomalies': {'Found' if exists else 'Missing'}")
    
    # Insert sample test data
    print("\n" + "=" * 60)
    print("Inserting sample test anomalies...")
    
    # Check if projects table exists
    cur.execute("""
        SELECT EXISTS (
            SELECT 1 FROM information_schema.tables 
            WHERE table_name = 'projects'
        )
    """)
    projects_table_exists = cur.fetchone()[0]
    
    if not projects_table_exists:
        print("⚠️ Projects table doesn't exist - skipping sample data")
    else:
        # Get a test project if available
        try:
            cur.execute("""
                SELECT id, authority_id, ST_AsText(ST_Centroid(geometry)) as centroid_text
                FROM projects 
                LIMIT 1
            """)
            project = cur.fetchone()
        except Exception as e:
            print(f"⚠️ Could not fetch project: {e}")
            project = None
        
        if project and len(project) >= 2:
            project_id = project[0]
            authority_id = project[1]
            project_centroid = project[2] if len(project) > 2 and project[2] else "POINT(13.2 32.9)"
            
            now = datetime.now()
            
            # Sample anomaly 1: NDVI drop (vegetation stress)
            cur.execute("""
                INSERT INTO spatial_anomalies (
                    project_id, authority_id, geometry,
                    anomaly_type, anomaly_category, severity, confidence,
                    detected_value, baseline_value, baseline_stddev,
                    deviation_percentage, z_score,
                    detection_period_start, detection_period_end,
                    baseline_period_start, baseline_period_end,
                    description, impact_assessment, recommended_actions,
                    data_source, data_points_recent, data_points_baseline
                )
                VALUES (
                    %s::uuid, %s::uuid, ST_GeomFromText(%s, 4326),
                    'ndvi_drop', 'vegetation', 'HIGH', 0.87,
                    0.29, 0.55, 0.08,
                    -47.3, -3.25,
                    %s, %s, %s, %s,
                    'Significant vegetation health decline detected. NDVI dropped from 0.55 to 0.29 (-47.3%).',
                    'Vegetation stress may indicate soil degradation, water stress, or environmental damage.',
                    'Conduct field investigation. Consider erosion control measures.',
                    'MOD IS_NDVI_250m', 3, 24
                )
                RETURNING anomaly_id;
            """, (
                project_id,
                authority_id,
                project_centroid,
                now - timedelta(days=30),
                now,
                now - timedelta(days=365*3),
                now - timedelta(days=30)
            ))
            anomaly_id_1 = cur.fetchone()[0]
            print(f"✅ Inserted NDVI drop anomaly: {anomaly_id_1}")
            
            # Sample anomaly 2: Soil moisture spike (saturation)
            cur.execute("""
                INSERT INTO spatial_anomalies (
                    project_id, authority_id, geometry,
                    anomaly_type, anomaly_category, severity, confidence,
                    detected_value, baseline_value, baseline_stddev,
                    deviation_percentage, z_score,
                    detection_period_start, detection_period_end,
                    baseline_period_start, baseline_period_end,
                    description, impact_assessment, recommended_actions,
                    data_source, data_points_recent, data_points_baseline
                )
                VALUES (
                    %s::uuid, %s::uuid, ST_GeomFromText(%s, 4326),
                    'soil_moisture_spike', 'hydrology', 'CRITICAL', 0.91,
                    0.66, 0.34, 0.09,
                    94.1, 3.56,
                    %s, %s, %s, %s,
                    'Abnormally high soil moisture detected. Current: 0.66, baseline: 0.34 (+94.1%).',
                    'Elevated soil saturation presents critical risk to ground stability. Foundation integrity may be compromised.',
                    'Immediate geotechnical assessment required. Postpone excavation activities. Install drainage systems. Monitor ground settlement.',
                    'SMAP_L3_9km', 28, 1080
                )
                RETURNING anomaly_id;
            """, (
                project_id, authority_id, project_centroid,
                now - timedelta(days=30), now,
                now - timedelta(days=365*3), now - timedelta(days=30)
            ))
            anomaly_id_2 = cur.fetchone()[0]
            print(f"✅ Inserted soil moisture spike anomaly: {anomaly_id_2}")
            
            # Sample anomaly 3: Rainfall excess (extreme event)
            cur.execute("""
                INSERT INTO spatial_anomalies (
                    project_id, authority_id, geometry,
                    anomaly_type, anomaly_category, severity, confidence,
                    detected_value, baseline_value, baseline_stddev,
                    deviation_percentage, z_score,
                    detection_period_start, detection_period_end,
                    baseline_period_start, baseline_period_end,
                    description, impact_assessment, recommended_actions,
                    data_source, data_points_recent, data_points_baseline,
                    status
                )
                VALUES (
                    %s::uuid, %s::uuid, ST_GeomFromText(%s, 4326),
                    'rainfall_excess', 'meteorology', 'HIGH', 0.82,
                    142.5, 48.3, 18.7,
                    195.0, 5.03,
                    %s, %s, %s, %s,
                    'Extreme rainfall event detected. Current 30-day accumulation: 142.5mm vs baseline 48.3mm (+195%).',
                    'Heavy rainfall increases flood risk, erosion potential, and infrastructure stress. Drainage systems may be overwhelmed.',
                    'Inspect drainage infrastructure. Check for erosion or washout. Monitor water accumulation. Assess structural integrity after storm.',
                    'GPM_IMERG_30min', 30, 1080,
                    'acknowledged'
                )
                RETURNING anomaly_id;
            """, (
                project_id, authority_id, project_centroid,
                now - timedelta(days=30), now,
                now - timedelta(days=365*3), now - timedelta(days=30)
            ))
            anomaly_id_3 = cur.fetchone()[0]
            print(f"✅ Inserted rainfall excess anomaly: {anomaly_id_3}")
            
            conn.commit()
            print(f"\n✅ Inserted 3 sample anomalies for project: {project_id}")
        else:
            print("⚠️ No projects found - skipping sample data")
    
    # Table statistics
    print("\n" + "=" * 60)
    print("Table Statistics:")
    
    cur.execute("SELECT COUNT(*) FROM spatial_anomalies")
    count = cur.fetchone()[0]
    print(f"  spatial_anomalies: {count} records")
    
    # Anomaly distribution
    cur.execute("""
        SELECT severity, COUNT(*) as count
        FROM spatial_anomalies
        GROUP BY severity
        ORDER BY 
            CASE severity
                WHEN 'CRITICAL' THEN 1
                WHEN 'HIGH' THEN 2
                WHEN 'MODERATE' THEN 3
                WHEN 'LOW' THEN 4
            END
    """)
    
    print("\n  Anomaly Distribution by Severity:")
    for row in cur.fetchall():
        print(f"    {row[0]}: {row[1]} anomalies")
    
    cur.close()
    conn.close()
    
    print("\n" + "=" * 60)
    print("✅ Spatial Anomalies schema setup complete!")
    print("=" * 60)

if __name__ == "__main__":
    try:
        create_spatial_anomalies_table()
    except Exception as e:
        print(f"\n❌ Error during setup: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
