#!/usr/bin/env python3
"""
Test PostgreSQL connection from Python
"""

import psycopg2

DB_CONFIGS = [
    {
        'name': 'localhost format 1',
        'host': 'localhost',
        'port': 5432,
        'dbname': 'digital_employees',
        'user': 'digital',
        'password': 'DigitalPass2026!'
    },
    {
        'name': 'localhost format 2',
        'host': '127.0.0.1',
        'port': 5432,
        'database': 'digital_employees',
        'user': 'digital',
        'password': 'DigitalPass2026!'
    },
]

for config in DB_CONFIGS:
    name = config.pop('name')
    try:
        conn = psycopg2.connect(**config)
        cur = conn.cursor()
        cur.execute("SELECT version()")
        version = cur.fetchone()[0]
        print(f"✅ {name}: SUCCESS")
        print(f"   PostgreSQL version: {version[:50]}...")
        cur.close()
        conn.close()
    except Exception as e:
        print(f"❌ {name}: FAILED")
        print(f"   Error: {str(e)[:100]}")
    print()
