#!/usr/bin/env python3
"""
Setup PostgreSQL database for Phase 25
Creates user, database, and PostGIS extension
"""

import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import sys

def setup_database():
    """Setup PostgreSQL database with PostGIS for Phase 25"""
    
    print("=" * 80)
    print("🔧 Phase 25 Database Setup")
    print("=" * 80)
    
    # Try different connection methods
    connection_methods = [
        {'host': 'localhost', 'user': 'postgres', 'password': ''},
        {'host': 'localhost', 'user': 'postgres', 'password': 'postgres'},
        {'host': '/var/run/postgresql', 'user': 'postgres', 'password': ''},
    ]
    
    conn = None
    for method in connection_methods:
        try:
            print(f"\n🔌 Trying connection: {method['host']} as {method['user']}...")
            conn = psycopg2.connect(
                host=method['host'],
                user=method['user'],
                password=method['password'],
                database='postgres'
            )
            print(f"✅ Connected successfully!")
            break
        except Exception as e:
            print(f"❌ Failed: {e}")
            continue
    
    if not conn:
        print("\n❌ Could not connect to PostgreSQL")
        print("Please ensure PostgreSQL is running:")
        print("  sudo service postgresql start")
        sys.exit(1)
    
    try:
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cur = conn.cursor()
        
        # Check PostgreSQL version
        cur.execute("SELECT version();")
        version = cur.fetchone()[0]
        print(f"\n📊 PostgreSQL version: {version.split(',')[0]}")
        
        # Drop and recreate user
        print("\n🔧 Dropping existing user 'digital'...")
        try:
            cur.execute("DROP USER IF EXISTS digital;")
            print("✅ User dropped")
        except Exception as e:
            print(f"⚠️  {e}")
        
        print("👤 Creating user 'digital'...")
        cur.execute("CREATE USER digital WITH PASSWORD 'DigitalPass2026!';")
        print("✅ User created")
        
        # Drop and recreate database
        print("\n🗑️  Dropping existing database 'digital_employees'...")
        try:
            cur.execute("DROP DATABASE IF EXISTS digital_employees;")
            print("✅ Database dropped")
        except Exception as e:
            print(f"⚠️  {e}")
        
        print("🏗️  Creating database 'digital_employees'...")
        cur.execute("CREATE DATABASE digital_employees OWNER digital;")
        print("✅ Database created")
        
        cur.close()
        conn.close()
        
        # Connect to digital_employees to add PostGIS
        print("\n🌍 Setting up PostGIS extension...")
        for method in connection_methods:
            try:
                conn = psycopg2.connect(
                    host=method['host'],
                    user=method['user'],
                    password=method['password'],
                    database='digital_employees'
                )
                break
            except:
                continue
        
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cur = conn.cursor()
        
        cur.execute("CREATE EXTENSION IF NOT EXISTS postgis;")
        print("✅ PostGIS extension created")
        
        cur.execute("GRANT ALL ON SCHEMA public TO digital;")
        cur.execute("GRANT ALL ON ALL TABLES IN SCHEMA public TO digital;")
        cur.execute("GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO digital;")
        print("✅ Permissions granted to 'digital' user")
        
        # Verify PostGIS
        cur.execute("SELECT PostGIS_version();")
        postgis_version = cur.fetchone()[0]
        print(f"✅ PostGIS version: {postgis_version}")
        
        cur.close()
        conn.close()
        
        print("\n" + "=" * 80)
        print("✅ Database setup complete!")
        print("=" * 80)
        print("\nYou can now connect with:")
        print("  psql -h localhost -U digital -d digital_employees")
        print("  Password: DigitalPass2026!")
        
        # Test connection as digital user
        print("\n🧪 Testing connection as 'digital' user...")
        test_conn = psycopg2.connect(
            host='localhost',
            user='digital',
            password='DigitalPass2026!',
            database='digital_employees'
        )
        test_cur = test_conn.cursor()
        test_cur.execute("SELECT current_database(), current_user;")
        db, user = test_cur.fetchone()
        print(f"✅ Connected as '{user}' to database '{db}'")
        test_cur.close()
        test_conn.close()
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error during setup: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = setup_database()
    sys.exit(0 if success else 1)
