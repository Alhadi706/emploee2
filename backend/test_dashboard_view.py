#!/usr/bin/env python3
"""Test dashboard view creation"""
import psycopg2

DB_CONFIG = {
    'host': '127.0.0.1',
    'port': 5433,
    'database': 'digital_employees',
    'user': 'digital',
    'password': 'DigitalPass2026!'
}

print("Connecting to database...")
conn = psycopg2.connect(**DB_CONFIG)
cur = conn.cursor()

print("Creating dashboard_kpis table...")
cur.execute("""
CREATE TABLE IF NOT EXISTS dashboard_kpis (
    id SERIAL PRIMARY KEY,
    kpi_code VARCHAR(50) UNIQUE NOT NULL,
    kpi_name_ar TEXT NOT NULL,
    kpi_name_en TEXT NOT NULL,
    dashboard_level VARCHAR(20) NOT NULL CHECK (dashboard_level IN ('executive', 'department', 'ministry')),
    category VARCHAR(50) NOT NULL,
    description_ar TEXT,
    calculation_logic TEXT,
    target_value NUMERIC,
    threshold_warning NUMERIC,
    threshold_critical NUMERIC,
    unit VARCHAR(20),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
""")
conn.commit()
print("✅ dashboard_kpis table created")

print("\nCreating executive_risk_map view...")
cur.execute("""
CREATE OR REPLACE VIEW executive_risk_map AS
SELECT 
    gm.id AS memory_id,
    gm.location_name,
    gm.center_lat AS location_lat,
    gm.center_lon AS location_lon,
    gm.geometry AS location_geometry,
    gm.satellite_source AS analysis_type,
    GREATEST(
        COALESCE(100 - gm.vegetation_health_score, 0) / 100.0,
        COALESCE(gm.burn_severity_score, 0) / 100.0,
        COALESCE(ABS(gm.vegetation_change_pct), 0) / 100.0
    ) AS risk_score,
    CASE 
        WHEN GREATEST(COALESCE(100 - gm.vegetation_health_score, 0), COALESCE(gm.burn_severity_score, 0), COALESCE(ABS(gm.vegetation_change_pct), 0)) > 70 THEN 'high'
        WHEN GREATEST(COALESCE(100 - gm.vegetation_health_score, 0), COALESCE(gm.burn_severity_score, 0), COALESCE(ABS(gm.vegetation_change_pct), 0)) > 50 THEN 'medium'
        ELSE 'low'
    END AS risk_category,
    gm.acquisition_date AS processed_at,
    d.id AS decision_id,
    d.recommended_action AS decision_title,
    d.decision_type,
    d.urgency_level AS decision_urgency,
    d.decision_status
FROM geo_intelligence_memory gm
LEFT JOIN decision_intelligence_log d ON gm.id = d.intelligence_memory_id
LEFT JOIN action_workflows a ON d.id = a.related_decision_id
ORDER BY risk_score DESC
LIMIT 100;
""")
conn.commit()
print("✅ executive_risk_map view created")

print("\nQuerying executive_risk_map...")
cur.execute("SELECT COUNT(*) FROM executive_risk_map")
count = cur.fetchone()[0]
print(f"✅ Found {count} risk entries in executive_risk_map")

if count > 0:
    cur.execute("SELECT memory_id, location_name, risk_score, risk_category FROM executive_risk_map LIMIT 3")
    for row in cur.fetchall():
        print(f"   - ID:{row[0]} | {row[1]} | Risk: {row[2]:.3f} | Level: {row[3]}")

cur.close()
conn.close()
print("\n✅ Test completed successfully")
