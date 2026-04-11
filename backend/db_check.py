import psycopg2
conn=psycopg2.connect(host='localhost',port=5433,user='digital',password='DigitalPass2026!',database='digital_employees')
cur=conn.cursor()
cur.execute("SELECT schemaname,tablename FROM pg_tables WHERE schemaname NOT IN ('pg_catalog','information_schema') ORDER BY 1,2 LIMIT 60")
for r in cur.fetchall():
    print(r[0], r[1])
conn.close()
