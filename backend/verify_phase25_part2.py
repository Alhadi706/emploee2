#!/usr/bin/env python3
"""Quick verification script for Phase 25 Part 2"""
import psycopg2

conn = psycopg2.connect(
    'dbname=digital_employees user=digital password=DigitalPass2026! host=127.0.0.1 port=5433'
)
cur = conn.cursor()

print("=" * 80)
print("📊 PHASE 25 PART 2 - DATABASE VERIFICATION")
print("=" * 80)

# Count records
cur.execute('SELECT COUNT(*) FROM geo_intelligence_memory;')
count = cur.fetchone()[0]
print(f"\n✅ Total records in geo_intelligence_memory: {count}")

# Show records
print(f"\n📋 Stored Analysis:")
cur.execute('''
    SELECT id, location_name, satellite_source, 
           TO_CHAR(acquisition_date, 'YYYY-MM-DD') as date,
           ndvi_mean, ndwi_mean, nbr_mean,
           TO_CHAR(analyzed_at, 'YYYY-MM-DD HH24:MI') as analyzed
    FROM geo_intelligence_memory 
    ORDER BY id DESC LIMIT 5;
''')

for row in cur.fetchall():
    print(f"\n  Record ID: {row[0]}")
    print(f"  Location: {row[1]}")
    print(f"  Satellite: {row[2]}")
    print(f"  Date: {row[3]}")
    print(f"  NDVI: {row[4]:.2f}, NDWI: {row[5]:.2f}, NBR: {row[6]:.2f}")
    print(f"  Analyzed: {row[7]}")

# Tables
cur.execute("""
    SELECT table_name 
    FROM information_schema.tables 
    WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
    ORDER BY table_name;
""")
tables = [row[0] for row in cur.fetchall()]
print(f"\n✅ Database Tables ({len(tables)}):")
for t in tables:
    print(f"   - {t}")

cur.close()
conn.close()

print("\n" + "=" * 80)
print("✅ VERIFICATION COMPLETE - PostgreSQL IS WORKING!")
print("=" * 80)
