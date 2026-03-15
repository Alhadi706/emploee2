#!/usr/bin/env python3
import psycopg2
from datetime import datetime, timedelta

DB_CONFIG = {
    'host': 'localhost',
    'database': 'digital_employees',
    'user': 'digital',
    'password': 'DigitalPass2026!',
    'port': 5432
}

conn = psycopg2.connect(**DB_CONFIG)
cur = conn.cursor()

# Get a project
cur.execute("SELECT id, authority_id, ST_AsText(ST_Centroid(geometry)) FROM projects LIMIT 1")
project = cur.fetchone()

project_id = project[0]
authority_id = project[1]
project_centroid = project[2]
now = datetime.now()

print(f"Project ID: {project_id}")
print(f"Authority ID: {authority_id}")
print(f"Centroid: {project_centroid}")

# Try to insert anomaly
try:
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
            'Test description',
            'Test impact',
            'Test actions',
            'MODIS_NDVI_250m', 3, 24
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
    
    result = cur.fetchone()
    print(f"Result: {result}")
    
    if result:
        anomaly_id = result[0]
        print(f"✅ Inserted anomaly: {anomaly_id}")
        conn.commit()
    else:
        print("❌ No result returned")
        
except Exception as e:
    print(f"❌ Error: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
    
finally:
    conn.close()
