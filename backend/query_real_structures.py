#!/usr/bin/env python3
"""
Query actual table structures from PostgreSQL to fix validation scripts
"""

import subprocess
import sys

def run_query(query, description):
    """Execute a PostgreSQL query and return results"""
    print(f"\n{'='*60}")
    print(f"{description}")
    print(f"{'='*60}")
    
    cmd = [
        'sudo', '-u', 'postgres', 'psql',
        '-p', '5433',
        '-d', 'digital_employees',
        '-A', '-t',
        '-c', query
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            print(result.stdout)
            return result.stdout
        else:
            print(f"ERROR: {result.stderr}")
            return None
    except Exception as e:
        print(f"Exception: {e}")
        return None

# Query 1: demo_water_wells structure
query1 = """
SELECT column_name || '|' || data_type as column_info
FROM information_schema.columns
WHERE table_schema = 'demo_environment'
  AND table_name = 'demo_water_wells'
ORDER BY ordinal_position;
"""
run_query(query1, "DEMO_WATER_WELLS TABLE STRUCTURE")

# Query 2: demo_pipelines structure
query2 = """
SELECT column_name || '|' || data_type as column_info
FROM information_schema.columns
WHERE table_schema = 'demo_environment'
  AND table_name = 'demo_pipelines'
ORDER BY ordinal_position;
"""
run_query(query2, "DEMO_PIPELINES TABLE STRUCTURE")

# Query 3: demo_water_samples structure
query3 = """
SELECT column_name || '|' || data_type as column_info
FROM information_schema.columns
WHERE table_schema = 'demo_environment'
  AND table_name = 'demo_water_samples'
ORDER BY ordinal_position;
"""
run_query(query3, "DEMO_WATER_SAMPLES TABLE STRUCTURE")

# Query 4: All demo_environment tables
query4 = """
SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'demo_environment'
ORDER BY table_name;
"""
run_query(query4, "ALL DEMO_ENVIRONMENT TABLES")

# Query 5: Financial/Administrative tables
query5 = """
SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'demo_environment'
  AND (table_name LIKE '%financial%'
    OR table_name LIKE '%budget%'
    OR table_name LIKE '%procurement%'
    OR table_name LIKE '%contract%'
    OR table_name LIKE '%project%'
    OR table_name LIKE '%maintenance%'
    OR table_name LIKE '%cost%'
    OR table_name LIKE '%transaction%')
ORDER BY table_name;
"""
run_query(query5, "FINANCIAL/ADMINISTRATIVE TABLES")

print("\n" + "="*60)
print("SCHEMA QUERY COMPLETE")
print("="*60)
