#!/usr/bin/env python3
"""
Spatial Anomalies Database Schema Setup
Phase 15 - Temporal Environmental Anomaly Detection
"""

import psycopg2
from datetime import datetime, timedelta

DB_CONFIG = {
    'host': 'localhost',
    'database': 'digital_employees',
    'user': 'digital',
    'password': 'DigitalPass2026!',
    'port': 5432
}

def create_spatial_anomalies_table():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    
    print("🔍 Setting up Temporal Environmental Anomaly Detection...")
    print("=" * 60)
    
    # Enable PostGIS
    cur.execute("CREATE EXTENSION IF NOT EXISTS postgis;")
    print("✅ PostGIS extension verified\n")
    
    print("[1/1] Creating spatial_anomalies table...")
    
    # Drop existing table
    cur.execute("DROP TABLE IF EXISTS spatial_anomalies CASCADE;")
    
    # Create spatial_anomalies table
    cur.execute("""
        CREATE TABLE spatial_anomalies (
            anomaly_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            project_id UUID NOT NULL,
            authority_id UUID,
            geometry GEOMETRY(POINT, 4326) NOT NULL,
            buffer_meters INT DEFAULT 1000,
            anomaly_type VARCHAR(100) NOT NULL,
            anomaly_category VARCHAR(50) NOT NULL,
            severity VARCHAR(20) NOT NULL CHECK (severity IN ('LOW', 'MODERATE', 'HIGH', 'CRITICAL')),
            confidence FLOAT NOT NULL CHECK (confidence >= 0 AND confidence <= 1.0),
            detected_value FLOAT,
            baseline_value FLOAT,
            baseline_stddev FLOAT,
            deviation_percentage FLOAT,
            z_score FLOAT,
            detection_period_start TIMESTAMP NOT NULL,
            detection_period_end TIMESTAMP NOT NULL,
            baseline_period_start TIMESTAMP NOT NULL,
            baseline_period_end TIMESTAMP NOT NULL,
            description TEXT,
            impact_assessment TEXT,
            recommended_actions TEXT,
            data_source VARCHAR(100),
            data_points_recent INT,
            data_points_baseline INT,
            status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'acknowledged', 'resolved', 'false_positive')),
            resolution_notes TEXT,
            alert_sent BOOLEAN DEFAULT FALSE,
            alert_sent_at TIMESTAMP,
            alert_recipients JSONB,
            detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT valid_anomaly_type CHECK (anomaly_type IN ('ndvi_drop', 'ndvi_spike', 'soil_moisture_spike', 'soil_moisture_drop', 'rainfall_excess', 'rainfall_deficit', 'temperature_spike', 'multi_factor')),
            CONSTRAINT valid_category CHECK (anomaly_category IN ('vegetation', 'hydrology', 'meteorology', 'multi_domain'))
        );
    """)
    
    # Create indexes
    cur.execute("CREATE INDEX idx_spatial_anomalies_project ON spatial_anomalies(project_id);")
    cur.execute("CREATE INDEX idx_spatial_anomalies_authority ON spatial_anomalies(authority_id);")
    cur.execute("CREATE INDEX idx_spatial_anomalies_type ON spatial_anomalies(anomaly_type);")
    cur.execute("CREATE INDEX idx_spatial_anomalies_severity ON spatial_anomalies(severity);")
    cur.execute("CREATE INDEX idx_spatial_anomalies_status ON spatial_anomalies(status);")
    cur.execute("CREATE INDEX idx_spatial_anomalies_detected ON spatial_anomalies(detected_at DESC);")
    cur.execute("CREATE INDEX idx_spatial_anomalies_confidence ON spatial_anomalies(confidence DESC);")
    cur.execute("CREATE INDEX idx_spatial_anomalies_geom ON spatial_anomalies USING GIST(geometry);")
    cur.execute("CREATE INDEX idx_spatial_anomalies_active ON spatial_anomalies(project_id, status, severity) WHERE status = 'active';")
    cur.execute("CREATE INDEX idx_spatial_anomalies_recipients ON spatial_anomalies USING GIN(alert_recipients);")
    
    conn.commit()
    print("✅ Table 'spatial_anomalies' created successfully\n")
    
    # Verify table
    print("=" * 60)
    print("Verifying table creation...")
    cur.execute("SELECT table_name FROM information_schema.tables WHERE table_name = 'spatial_anomalies';")
    if cur.fetchone():
        print("✅ Table 'spatial_anomalies': Found\n")
    
    # Insert sample anomalies
    print("=" * 60)
    print("Inserting sample test anomalies...\n")
    
    #  Get a test project
    cur.execute("SELECT id, authority_id, ST_AsText(ST_Centroid(geometry)) FROM projects LIMIT 1")
    project = cur.fetchone()
    
    print(f"DEBUG: project = {project}")
    print(f"DEBUG: project type = {type(project)}")
    if project:
        print(f"DEBUG: project length = {len(project)}")
        print(f"DEBUG: project[0] = {project[0]}")
        print(f"DEBUG: project[1] = {project[1]}")
        print(f"DEBUG: project[2] = {project[2] if len(project) > 2 else 'N/A'}")
    
    if project:
        project_id = project[0]
        authority_id = project[1]
        project_centroid = project[2] if project[2] else "POINT(13.2 32.9)"
        now = datetime.now()
        
        print(f"DEBUG: About to insert anomaly 1")
        print(f"DEBUG: project_id = {project_id}, type = {type(project_id)}")
        print(f"DEBUG: authority_id = {authority_id}, type = {type(authority_id)}")
        print(f"DEBUG: project_centroid = {project_centroid}, type = {type(project_centroid)}")
        print(f"DEBUG: now = {now}")
        
       # Pre-compute date values
        detection_start = now - timedelta(days=30)
        detection_end = now
        baseline_start = now - timedelta(days=365*3)
        baseline_end = now - timedelta(days=30)
        
        print(f"DEBUG: detection_start = {detection_start}")
        print(f"DEBUG: detection_end = {detection_end}")
        print(f"DEBUG: baseline_start = {baseline_start}")
        print(f"DEBUG: baseline_end = {baseline_end}")
        
        # Anomaly 1: NDVI drop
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
                'Vegetation stress may indicate soil degradation or water stress.',
                'Conduct field investigation. Consider erosion control measures.',
                'MODIS_NDVI_250m', 3, 24
            )
            RETURNING anomaly_id;
        """, (project_id, authority_id, project_centroid, detection_start, detection_end, baseline_start, baseline_end))
        
        print("DEBUG: cur.execute completed")
        result = cur.fetchone()
        print(f"DEBUG: fetchone result = {result}")
        anomaly_id_1 = result[0]
        print(f"✅ Inserted NDVI drop anomaly: {anomaly_id_1}")
        
        # Anomaly 2: Soil moisture spike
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
                'Elevated soil saturation presents critical risk to ground stability.',
                'Immediate geotechnical assessment required. Install drainage systems.',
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
        
        # Anomaly 3: Rainfall excess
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
                'Extreme rainfall event detected. 30-day accumulation: 142.5mm vs baseline 48.3mm (+195%).',
                'Heavy rainfall increases flood risk and erosion potential.',
                'Inspect drainage infrastructure. Monitor water accumulation.',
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
    
    # Statistics
    print("\n" + "=" * 60)
    print("Table Statistics:")
    cur.execute("SELECT COUNT(*) FROM spatial_anomalies")
    count = cur.fetchone()[0]
    print(f"  spatial_anomalies: {count} records")
    
    cur.execute("""
        SELECT severity, COUNT(*) as count
        FROM spatial_anomalies
        GROUP BY severity
        ORDER BY CASE severity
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
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
