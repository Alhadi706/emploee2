#!/usr/bin/env python3
"""
Insert 3 sample environmental anomalies for testing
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

def insert_sample_anomalies():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    
    print("🔍 Inserting sample environmental anomalies...")
    print("=" * 60)
    
    # Get a test project
    cur.execute("SELECT id, authority_id, ST_AsText(ST_Centroid(geometry)) FROM projects LIMIT 1")
    project = cur.fetchone()
    
    if not project:
        print("⚠️ No projects found - cannot insert sample data")
        conn.close()
        return
    
    project_id = project[0]
    authority_id = project[1]
    project_centroid = project[2] if project[2] else "POINT(13.2 32.9)"
    now = datetime.now()
    
    # Pre-compute date ranges
    detection_start = now - timedelta(days=30)
    detection_end = now
    baseline_start = now - timedelta(days=365*3)
    baseline_end = now - timedelta(days=30)
    
    print(f"Using project: {project_id}")
    print(f"Authority: {authority_id}\n")
    
    # Clear existing sample anomalies for this project
    cur.execute("DELETE FROM spatial_anomalies WHERE project_id = %s", (project_id,))
    print(f"Cleared existing anomalies for project\n")
    
    # Anomaly 1: NDVI drop (vegetation stress)
    sql1 = """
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
            %s, %s, %s, %s,
            %s, %s, %s,
            %s, %s,
            %s, %s, %s, %s,
            %s, %s, %s,
            %s, %s, %s
        )
        RETURNING anomaly_id;
    """
    params1 = (
        project_id, authority_id, project_centroid,
        'ndvi_drop', 'vegetation', 'HIGH', 0.87,
        0.29, 0.55, 0.08,
        -47.3, -3.25,
        detection_start, detection_end, baseline_start, baseline_end,
        'Significant vegetation health decline detected. NDVI dropped from 0.55 to 0.29 (-47.3%).',
        'Vegetation stress may indicate soil degradation, water stress, or environmental damage.',
        'Conduct field investigation. Consider erosion control measures. Assess soil stability.',
        'MODIS_NDVI_250m', 3, 24
    )
    cur.execute(sql1, params1)
    anomaly_id_1 = cur.fetchone()[0]
    print(f"✅ Inserted NDVI drop anomaly: {anomaly_id_1}")
    
    # Anomaly 2: Soil moisture spike (saturation)
    sql2 = """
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
            %s, %s, %s, %s,
            %s, %s, %s,
            %s, %s,
            %s, %s, %s, %s,
            %s, %s, %s,
            %s, %s, %s
        )
        RETURNING anomaly_id;
    """
    params2 = (
        project_id, authority_id, project_centroid,
        'soil_moisture_spike', 'hydrology', 'CRITICAL', 0.91,
        0.66, 0.34, 0.09,
        94.1, 3.56,
        detection_start, detection_end, baseline_start, baseline_end,
        'Abnormally high soil moisture detected. Current: 0.66, baseline: 0.34 (+94.1%).',
        'Elevated soil saturation presents critical risk to ground stability. Foundation integrity may be compromised.',
        'Immediate geotechnical assessment required. Postpone excavation. Install drainage systems.',
        'SMAP_L3_9km', 28, 1080
    )
    cur.execute(sql2, params2)
    anomaly_id_2 = cur.fetchone()[0]
    print(f"✅ Inserted soil moisture spike anomaly: {anomaly_id_2}")
    
    # Anomaly 3: Rainfall excess (extreme event)
    sql3 = """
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
            %s, %s, %s, %s,
            %s, %s, %s,
            %s, %s,
            %s, %s, %s, %s,
            %s, %s, %s,
            %s, %s, %s,
            %s
        )
        RETURNING anomaly_id;
    """
    params3 = (
        project_id, authority_id, project_centroid,
        'rainfall_excess', 'meteorology', 'HIGH', 0.82,
        142.5, 48.3, 18.7,
        195.0, 5.03,
        detection_start, detection_end, baseline_start, baseline_end,
        'Extreme rainfall event detected. 30-day accumulation: 142.5mm vs baseline 48.3mm (+195%).',
        'Heavy rainfall increases flood risk, erosion potential, and infrastructure stress.',
        'Inspect drainage infrastructure. Check for erosion. Monitor water accumulation.',
        'GPM_IMERG_30min', 30, 1080,
        'acknowledged'
    )
    cur.execute(sql3, params3)
    anomaly_id_3 = cur.fetchone()[0]
    print(f"✅ Inserted rainfall excess anomaly: {anomaly_id_3}")
    
    conn.commit()
    
    print(f"\n✅ Inserted 3 sample anomalies successfully")
    print("=" * 60)
    
    # Show summary
    cur.execute("SELECT COUNT(*) FROM spatial_anomalies")
    total = cur.fetchone()[0]
    print(f"Total anomalies in database: {total}")
    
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
    print("\nAnomaly Distribution by Severity:")
    for row in cur.fetchall():
        print(f"  {row[0]}: {row[1]} anomalies")
    
    cur.close()
    conn.close()
    print("\n✅ Sample anomaly insertion complete!")

if __name__ == "__main__":
    try:
        insert_sample_anomalies()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
