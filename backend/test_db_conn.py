#!/usr/bin/env python3
import psycopg2

# Test Unix socket
try:
    conn = psycopg2.connect(
        database='digital_employees',
        user='asset_service',
        password='AssetIntel2026!SecurePass#AI'
    )
    cur = conn.cursor()
    cur.execute('SELECT 1')
    print('SUCCESS via Unix socket:', cur.fetchone())
    conn.close()
except Exception as e:
    print('UNIX SOCKET FAILED:', e)

# Test TCP 127.0.0.1:5433
try:
    conn = psycopg2.connect(
        host='127.0.0.1',
        port=5433,
        database='digital_employees',
        user='asset_service',
        password='AssetIntel2026!SecurePass#AI'
    )
    cur = conn.cursor()
    cur.execute('SELECT 1')
    print('SUCCESS via TCP 127.0.0.1:5433:', cur.fetchone())
    conn.close()
except Exception as e:
    print('TCP 127.0.0.1:5433 FAILED:', e)
