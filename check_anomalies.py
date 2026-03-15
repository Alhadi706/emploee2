#!/usr/bin/env python3
import psycopg2

conn = psycopg2.connect(
    host='localhost',
    database='digital_employees',
    user='digital',
    password='DigitalPass2026!',
    port=5432
)
cur = conn.cursor()

cur.execute('SELECT COUNT(*) FROM spatial_anomalies')
total = cur.fetchone()[0]
print(f'Total anomalies in DB: {total}')

if total > 0:
    cur.execute("""
        SELECT anomaly_id, anomaly_type, severity, description
        FROM spatial_anomalies
        ORDER BY detected_at DESC
        LIMIT 5
    """)
    print("\nRecent anomalies:")
    for row in cur.fetchall():
        print(f"  - {row[1]} ({row[2]}): {row[3][:60]}...")

conn.close()
