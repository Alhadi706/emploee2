#!/usr/bin/env python3
"""
Phase 14 - NASA Environmental Data Integration Test
Tests ingestion, computation, and API endpoints
"""

import requests
import json
import uuid
from datetime import datetime

BASE_URL = "http://localhost:8000"
TEST_AUTHORITY_ID = "00000000-0000-0000-0000-000000000001"

def print_section(title):
    """Print section header"""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)

def test_health():
    """Test environmental service health"""
    print_section("1/7 - Testing Environmental Service Health")
    
    response = requests.get(f"{BASE_URL}/api/v1/environmental/health")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Status: {data['status']}")
        print(f"✅ NASA Module: {data['nasa_module_available']}")
        print(f"✅ Database: {data['database_available']}")
        print(f"✅ Tables: {data['environmental_tables_ok']}")
        return True
    else:
        print(f"❌ Health check failed: {response.status_code}")
        return False

def test_list_datasets():
    """Test listing available NASA datasets"""
    print_section("2/7 - Listing Available NASA Datasets")
    
    response = requests.get(f"{BASE_URL}/api/v1/environmental/datasets")
    
    if response.status_code == 200:
        datasets = response.json()
        print(f"✅ Found {len(datasets)} datasets:")
        for ds in datasets:
            print(f"  • {ds['dataset_id']}: {ds['description']}")
            print(f"    Resolution: {ds['spatial_resolution']}m, {ds['temporal_resolution']}")
        return True
    else:
        print(f"❌ Failed to list datasets: {response.status_code}")
        return False

def test_risk_thresholds():
    """Test getting risk thresholds"""
    print_section("3/7 - Getting Risk Thresholds")
    
    response = requests.get(f"{BASE_URL}/api/v1/environmental/thresholds")
    
    if response.status_code == 200:
        data = response.json()
        print("✅ Risk thresholds configured:")
        print(f"  • NDVI healthy: > {data['ndvi']['healthy']}")
        print(f"  • Soil saturated: > {data['soil_moisture']['saturated']}")
        print(f"  • Heavy rainfall: > {data['rainfall']['heavy_daily']} mm/day")
        return True
    else:
        print(f"❌ Failed to get thresholds: {response.status_code}")
        return False

def test_data_ingestion():
    """Test NASA data ingestion for Tripoli region"""
    print_section("4/7 - Ingesting NASA Data for Tripoli Region")
    
    # Tripoli bounding box (Libya)
    params = {
        "min_lon": 13.0,
        "min_lat": 32.7,
        "max_lon": 13.4,
        "max_lat": 33.0,
        "days_back": 30
    }
    
    headers = {"X-Authority-ID": TEST_AUTHORITY_ID}
    
    print(f"Ingesting data for bbox: {params['min_lon']}, {params['min_lat']} to {params['max_lon']}, {params['max_lat']}")
    print("(This may take 10-15 seconds...)")
    
    response = requests.post(
        f"{BASE_URL}/api/v1/environmental/ingest",
        params=params,
        headers=headers,
        timeout=30
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ {data['message']}")
        print(f"  • NDVI records: {data['records_ingested']['ndvi']}")
        print(f"  • Soil moisture records: {data['records_ingested']['soil_moisture']}")
        print(f"  • Rainfall records: {data['records_ingested']['rainfall']}")
        return True
    else:
        print(f"❌ Ingestion failed: {response.status_code}")
        try:
            print(f"   Error: {response.json()}")
        except:
            print(f"   Response: {response.text[:200]}")
        return False

def create_test_project():
    """Create a test project in Tripoli for environmental analysis"""
    print_section("5/7 - Creating Test Project")
    
    import psycopg2
    
    try:
        conn = psycopg2.connect(
            host='localhost',
            database='digital_employees',
            user='digital',
            password='DigitalPass2026!',
            port=5432
        )
        cur = conn.cursor()
        
        # Create projects table if it doesn't exist
        cur.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                authority_id UUID NOT NULL,
                name VARCHAR(255) NOT NULL,
                geometry GEOMETRY(POLYGON, 4326) NOT NULL,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
            );
        """)
        
        # Create test project in Tripoli
        project_id = str(uuid.uuid4())
        tripoli_polygon = "POLYGON((13.15 32.85, 13.25 32.85, 13.25 32.95, 13.15 32.95, 13.15 32.85))"
        
        cur.execute("""
            INSERT INTO projects (id, authority_id, name, geometry)
            VALUES (%s::uuid, %s::uuid, %s, ST_GeomFromText(%s, 4326))
            ON CONFLICT (id) DO NOTHING
            RETURNING id;
        """, (project_id, TEST_AUTHORITY_ID, "Tripoli Infrastructure Project", tripoli_polygon))
        
        result = cur.fetchone()
        
        if result:
            print(f"✅ Test project created: {project_id}")
            print(f"   Name: Tripoli Infrastructure Project")
            print(f"   Location: Tripoli, Libya")
        else:
            print(f"✅ Test project already exists: {project_id}")
        
        conn.commit()
        cur.close()
        conn.close()
        
        return project_id
        
    except Exception as e:
        print(f"❌ Failed to create project: {e}")
        return None

def test_environmental_context(project_id):
    """Test getting environmental context for project"""
    print_section("6/7 - Getting Environmental Context")
    
    if not project_id:
        print("⚠️ No project ID available, skipping")
        return False
    
    headers = {"X-Authority-ID": TEST_AUTHORITY_ID}
    params = {
        "buffer_meters": 1000,
        "days_back": 30
    }
    
    print(f"Requesting environmental context for project: {project_id}")
    print("(This may take 5-10 seconds...)")
    
    response = requests.get(
        f"{BASE_URL}/api/v1/environmental/projects/{project_id}/environmental-context",
        headers=headers,
        params=params,
        timeout=30
    )
    
    if response.status_code == 200:
        data = response.json()
        
        print("✅ Environmental Context Retrieved:")
        print(f"\n📊 Vegetation Health (NDVI):")
        print(f"  • Index: {data['vegetation_index']}")
        print(f"  • Status: {data['vegetation_status']}")
        print(f"  • Trend: {data['vegetation_trend']}")
        
        print(f"\n💧 Soil Moisture:")
        print(f"  • Average: {data['soil_moisture']}")
        print(f"  • Saturation days: {data['soil_saturation_days']}")
        print(f"  • Trend: {data['soil_moisture_trend']}")
        
        print(f"\n🌧️ Rainfall (Last 30 days):")
        print(f"  • Total: {data['rainfall_last_30_days']} mm")
        print(f"  • Heavy events: {data['heavy_rainfall_events']}")
        
        print(f"\n⚠️ Risk Assessment:")
        print(f"  • Risk Level: {data['environmental_risk'].upper()}")
        print(f"  • Risk Score: {data['risk_score']}")
        if data['risk_factors']:
            print(f"  • Risk Factors: {', '.join(data['risk_factors'])}")
        
        if data['active_alerts']:
            print(f"\n🚨 Active Alerts:")
            for alert in data['active_alerts']:
                print(f"  • [{alert['severity'].upper()}] {alert['message']}")
        
        print(f"\n📝 Recommendations:")
        for line in data['recommendations'].split('\n'):
            if line.strip():
                print(f"  {line}")
        
        print(f"\n📌 Notes:")
        print(f"  {data['notes']}")
        
        print(f"\n📈 Data Quality: {data['data_quality'] * 100:.0f}%")
        
        return True
        
    else:
        print(f"❌ Failed to get environmental context: {response.status_code}")
        try:
            print(f"   Error: {response.json()}")
        except:
            print(f"   Response: {response.text[:200]}")
        return False

def test_environmental_history(project_id):
    """Test getting environmental history"""
    print_section("7/7 - Getting Environmental History")
    
    if not project_id:
        print("⚠️ No project ID available, skipping")
        return False
    
    headers = {"X-Authority-ID": TEST_AUTHORITY_ID}
    
    response = requests.get(
        f"{BASE_URL}/api/v1/environmental/projects/{project_id}/environmental-history",
        headers=headers,
        params={"limit": 5}
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Found {data['count']} historical records")
        
        if data['count'] > 0:
            for i, record in enumerate(data['history'][:3], 1):
                print(f"\n  Record {i}:")
                print(f"    Date: {record['computed_at']}")
                print(f"    Risk: {record['environmental_risk_level']}")
                print(f"    NDVI: {record['vegetation_index']}")
                print(f"    Soil: {record['soil_moisture']}")
        
        return True
    else:
        print(f"❌ Failed to get history: {response.status_code}")
        return False

def run_all_tests():
    """Run complete test suite"""
    print("\n")
    print("🛰️" * 30)
    print("  Phase 14 - NASA Environmental Data Integration Test")
    print("🛰️" * 30)
    
    results = []
    
    # Test 1: Health check
    results.append(("Health Check", test_health()))
    
    # Test 2: List datasets
    results.append(("List Datasets", test_list_datasets()))
    
    # Test 3: Risk thresholds
    results.append(("Risk Thresholds", test_risk_thresholds()))
    
    # Test 4: Data ingestion
    results.append(("Data Ingestion", test_data_ingestion()))
    
    # Test 5: Create test project
    project_id = create_test_project()
    results.append(("Create Project", project_id is not None))
    
    # Test 6: Environmental context
    results.append(("Environmental Context", test_environmental_context(project_id)))
    
    # Test 7: Environmental history
    results.append(("Environmental History", test_environmental_history(project_id)))
    
    # Summary
    print_section("TEST SUMMARY")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print(f"\nResults: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n✅ ALL TESTS PASSED - Phase 14 is fully operational!")
    else:
        print(f"\n⚠️ {total - passed} test(s) failed")
    
    print("=" * 60)

if __name__ == "__main__":
    try:
        run_all_tests()
    except KeyboardInterrupt:
        print("\n\n⚠️ Tests interrupted by user")
    except Exception as e:
        print(f"\n❌ Test suite error: {e}")
        import traceback
        traceback.print_exc()
