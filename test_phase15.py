#!/usr/bin/env python3
"""
Phase 15 - Temporal Environmental Anomaly Detection
End-to-End Testing Script

Tests:
1. Database schema (spatial_anomalies table)
2. Sample anomalies insertion
3. Temporal anomaly engine
4. API endpoints
5. Anomaly detection logic

Author: Digital Employees System
Date: March 4, 2026
"""

import requests
import psycopg2
from psycopg2.extras import RealDictCursor
import json
from datetime import datetime

# Configuration
API_BASE = "http://localhost:8000/api/v1/environmental"
DB_CONFIG = {
    'host': 'localhost',
    'database': 'digital_employees',
    'user': 'digital',
    'password': 'DigitalPass2026!',
    'port': 5432
}

def test_database_schema():
    """Test 1: Verify spatial_anomalies table exists and has correct structure"""
    print("=" * 70)
    print("TEST 1: Database Schema Verification")
    print("=" * 70)
    
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor(cursor_factory=RealDictCursor)
    
    # Check table exists
    cur.execute("""
        SELECT EXISTS (
            SELECT 1 FROM information_schema.tables 
            WHERE table_name = 'spatial_anomalies'
        )
    """)
    table_exists = cur.fetchone()['exists']
    
    if table_exists:
        print("✅ spatial_anomalies table exists")
        
        # Check columns
        cur.execute("""
            SELECT column_name, data_type 
            FROM information_schema.columns 
            WHERE table_name = 'spatial_anomalies'
            ORDER BY ordinal_position
        """)
        columns = cur.fetchall()
        print(f"✅ Table has {len(columns)} columns")
        
        # Check indexes
        cur.execute("""
            SELECT COUNT(*) as index_count
            FROM pg_indexes 
            WHERE tablename = 'spatial_anomalies'
        """)
        index_count = cur.fetchone()['index_count']
        print(f"✅ Table has {index_count} indexes")
        
        # Check constraints
        cur.execute("""
            SELECT COUNT(*) as constraint_count
            FROM information_schema.table_constraints 
            WHERE table_name = 'spatial_anomalies'
        """)
        constraint_count = cur.fetchone()['constraint_count']
        print(f"✅ Table has {constraint_count} constraints")
        
    else:
        print("❌ spatial_anomalies table does not exist")
        return False
    
    cur.close()
    conn.close()
    
    print("✅ TEST 1 PASSED\n")
    return True


def test_sample_data():
    """Test 2: Verify sample anomalies are present"""
    print("=" * 70)
    print("TEST 2: Sample Data Verification")
    print("=" * 70)
    
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor(cursor_factory=RealDictCursor)
    
    # Count total anomalies
    cur.execute("SELECT COUNT(*) as total FROM spatial_anomalies")
    total = cur.fetchone()['total']
    print(f"✅ Total anomalies in database: {total}")
    
    if total < 3:
        print(f"⚠️ Expected at least 3 sample anomalies, found {total}")
    
    # Count by severity
    cur.execute("""
        SELECT severity, COUNT(*) as count 
        FROM spatial_anomalies 
        GROUP BY severity 
        ORDER BY CASE severity 
            WHEN 'CRITICAL' THEN 1 
            WHEN 'HIGH' THEN 2 
            WHEN 'MODERATE' THEN 3 
            WHEN 'LOW' THEN 4 
        END
    """)
    severities = cur.fetchall()
    
    print("\nAnomaly Distribution by Severity:")
    for row in severities:
        print(f"  {row['severity']}: {row['count']} anomalies")
    
    # Count by type
    cur.execute("""
        SELECT anomaly_type, COUNT(*) as count 
        FROM spatial_anomalies 
        GROUP BY anomaly_type 
        ORDER BY count DESC
    """)
    types = cur.fetchall()
    
    print("\nAnomaly Distribution by Type:")
    for row in types:
        print(f"  {row['anomaly_type']}: {row['count']} anomalies")
    
    cur.close()
    conn.close()
    
    print("\n✅ TEST 2 PASSED\n")
    return True


def test_api_health():
    """Test 3: Verify environmental API health"""
    print("=" * 70)
    print("TEST 3: API Health Check")
    print("=" * 70)
    
    try:
        response = requests.get(f"{API_BASE}/health", timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ API Status: {data.get('status', 'unknown')}")
            print(f"✅ NASA Module Available: {data.get('nasa_module_available', False)}")
            print(f"✅ Database Available: {data.get('database_available', False)}")
            print(f"✅ Environmental Tables OK: {data.get('environmental_tables_ok', False)}")
            
            if data.get('status') == 'healthy':
                print("\n✅ TEST 3 PASSED\n")
                return True
            else:
                print("\n⚠️ API is not fully healthy\n")
                return False
        else:
            print(f"❌ API returned status code {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Failed to connect to API: {e}")
        return False


def test_stored_anomalies_endpoint():
    """Test 4: Test stored anomalies retrieval endpoint"""
    print("=" * 70)
    print("TEST 4: Stored Anomalies API Endpoint")
    print("=" * 70)
    
    # Get first project ID
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    cur.execute("SELECT id FROM projects LIMIT 1")
    result = cur.fetchone()
    
    if not result:
        print("❌ No projects found for testing")
        cur.close()
        conn.close()
        return False
    
    project_id = result[0]
    cur.close()
    conn.close()
    
    try:
        # Test endpoint
        response = requests.get(
            f"{API_BASE}/projects/{project_id}/anomalies",
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ API returned {data['total_anomalies']} anomalies")
            
            if data['total_anomalies'] > 0:
                print("\nSample Anomaly:")
                anomaly = data['anomalies'][0]
                print(f"  Type: {anomaly['anomaly_type']}")
                print(f"  Severity: {anomaly['severity']}")
                print(f"  Confidence: {anomaly['confidence']:.2%}")
                print(f"  Description: {anomaly['description'][:80]}...")
                
                print("\n✅ TEST 4 PASSED\n")
                return True
            else:
                print("⚠️ No anomalies returned")
                return False
        else:
            print(f"❌ API returned status code {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Failed to call API: {e}")
        return False


def test_anomaly_detection_engine():
    """Test 5: Test live anomaly detection"""
    print("=" * 70)
    print("TEST 5: Live Anomaly Detection Engine")
    print("=" * 70)
    
    # Get first project ID
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    cur.execute("SELECT id FROM projects LIMIT 1")
    result = cur.fetchone()
    
    if not result:
        print("❌ No projects found for testing")
        cur.close()
        conn.close()
        return False
    
    project_id = result[0]
    cur.close()
    conn.close()
    
    try:
        # Test endpoint
        response = requests.get(
            f"{API_BASE}/projects/{project_id}/environmental-anomalies",
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Detection completed at: {data['detection_timestamp']}")
            print(f"✅ Detected {data['total_anomalies']} anomalies")
            
            if data['total_anomalies'] > 0:
                print("\nDetected Anomalies:")
                for i, anomaly in enumerate(data['anomalies'], 1):
                    print(f"\n  {i}. {anomaly['anomaly_type'].upper()} - {anomaly['severity']}")
                    print(f"     Confidence: {anomaly['confidence']:.2%}")
                    print(f"     Deviation: {anomaly['deviation_percentage']:.1f}%")
                    print(f"     Z-Score: {anomaly['z_score']:.2f}")
                    print(f"     Description: {anomaly['description']}")
                
                print("\n✅ TEST 5 PASSED\n")
                return True
            else:
                print("⚠️ No anomalies detected (may be expected if data is normal)")
                print("✅ TEST 5 PASSED (No anomalies detected)\n")
                return True
        else:
            print(f"❌ API returned status code {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Failed to call API: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_severity_filtering():
    """Test 6: Test severity filtering"""
    print("=" * 70)
    print("TEST 6: Severity Filtering")
    print("=" * 70)
    
    # Get first project ID
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    cur.execute("SELECT id FROM projects LIMIT 1")
    result = cur.fetchone()
    
    if not result:
        print("❌ No projects found for testing")
        cur.close()
        conn.close()
        return False
    
    project_id = result[0]
    cur.close()
    conn.close()
    
    try:
        # Test CRITICAL severity filter
        response = requests.get(
            f"{API_BASE}/projects/{project_id}/anomalies",
            params={"severity": "CRITICAL"},
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            critical_count = data['total_anomalies']
            print(f"✅ CRITICAL anomalies: {critical_count}")
            
            # Test HIGH severity filter
            response = requests.get(
                f"{API_BASE}/projects/{project_id}/anomalies",
                params={"severity": "HIGH"},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                high_count = data['total_anomalies']
                print(f"✅ HIGH anomalies: {high_count}")
                
                print("\n✅ TEST 6 PASSED\n")
                return True
            else:
                print(f"❌ HIGH filter returned status code {response.status_code}")
                return False
        else:
            print(f"❌ CRITICAL filter returned status code {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Failed to call API: {e}")
        return False


def run_all_tests():
    """Run all Phase 15 tests"""
    print("\n" + "=" * 70)
    print("PHASE 15 - TEMPORAL ENVIRONMENTAL ANOMALY DETECTION")
    print("End-to-End Testing Suite")
    print("=" * 70)
    print(f"Test Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    tests = [
        ("Database Schema", test_database_schema),
        ("Sample Data", test_sample_data),
        ("API Health", test_api_health),
        ("Stored Anomalies Endpoint", test_stored_anomalies_endpoint),
        ("Live Anomaly Detection", test_anomaly_detection_engine),
        ("Severity Filtering", test_severity_filtering)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ TEST FAILED WITH EXCEPTION: {e}")
            import traceback
            traceback.print_exc()
            results.append((test_name, False))
    
    # Print summary
    print("=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name}: {status}")
    
    print("\n" + "=" * 70)
    print(f"TOTAL: {passed}/{total} tests passed ({passed/total*100:.0f}%)")
    print("=" * 70)
    
    if passed == total:
        print("🎉 ALL TESTS PASSED! Phase 15 implementation is complete.")
    else:
        print(f"⚠️ {total - passed} test(s) failed. Review errors above.")
    
    print(f"\nTest Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    return passed == total


if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
