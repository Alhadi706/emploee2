import psycopg2
conn = psycopg2.connect(
    host='localhost',
    database='digital_employees',
    user='digital',
    password='DigitalPass2026!',
    port=5432
)
print('✅ Connected to PostgreSQL on localhost')
conn.close()
