#!/usr/bin/env python3
import psycopg2

conn = psycopg2.connect(
    host='localhost',
    port=5432,
    database='digital_employees',
    user='digital',
    password='DigitalPass2026!'
)
cur = conn.cursor()
cur.execute('SELECT id, authority_id, ST_AsText(ST_Centroid(geometry)) as centroid FROM projects LIMIT 1')
result = cur.fetchone()
print(f'Result: {result}')
if result:
    print(f'Length: {len(result)}')
    print(f'Element 0 (id): {result[0]}')
    print(f'Element 1 (authority_id): {result[1]}')
    print(f'Element 2 (centroid): {result[2]}')
else:
    print('No projects found')
conn.close()
