#!/usr/bin/env python3
"""
GIS Assistant System - Comprehensive Test Suite
Tests all endpoints and functionality

Phase 13: Intelligent GIS Assistant Engine
"""

import requests
import json
import sys
from datetime import datetime

# API Configuration
API_BASE = "http://localhost:8000"
PROJECT_ID = None  # Will be fetched from database
AUTHORITY_ID = "00000000-0000-0000-0000-000000000001"  # System authority

# Test counters
tests_passed = 0
tests_failed = 0


def print_header(text):
    """Print formatted header"""
    print("\n" + "="*80)
    print(f"  {text}")
    print("="*80)


def print_test(test_name):
    """Print test name"""
    print(f"\n[TEST] {test_name}")


def print_result(success, message=""):
    """Print test result"""
    global tests_passed, tests_failed
    if success:
        tests_passed += 1
        print(f"  ✅ PASS {message}")
    else:
        tests_failed += 1
        print(f"  ❌ FAIL {message}")


def get_test_project():
    """Get first available project for testing"""
    global PROJECT_ID
    
    try:
        response = requests.post(
            f"{API_BASE}/api/v1/projects/",
            headers={
                "Content-Type": "application/json",
                "X-Authority-ID": AUTHORITY_ID
            },
            json={
                "project_name": "GIS Assistant Test Project",
                "location": "Test Location",
                "start_date": "2026-03-01",
                "estimated_end_date": "2026-12-31"
            }
        )
        
        if response.status_code == 200 or response.status_code == 201:
            PROJECT_ID = response.json().get("project_id")
            return True
        else:
            # Try to get existing project
            response = requests.get(
                f"{API_BASE}/api/v1/projects/",
                headers={"X-Authority-ID": AUTHORITY_ID}
            )
            if response.status_code == 200:
                projects = response.json()
                if projects and len(projects) > 0:
                    PROJECT_ID = projects[0].get("project_id")
                    return True
        
        return False
    except Exception as e:
        print(f"  ⚠️ Error getting test project: {e}")
        return False


def test_health_check():
    """Test health check endpoint"""
    print_test("Health Check")
    
    try:
        response = requests.get(f"{API_BASE}/api/v1/gis-assistant/health")
        
        if response.status_code == 200:
            data = response.json()
            print(f"  Status: {data.get('status')}")
            print(f"  Dataset Engine: {data.get('dataset_engine_available')}")
            print(f"  Map Query Engine: {data.get('map_query_engine_available')}")
            print_result(True, "Health check passed")
            return True
        else:
            print_result(False, f"Status code: {response.status_code}")
            return False
    except Exception as e:
        print_result(False, f"Exception: {str(e)}")
        return False


def test_upload_dataset():
    """Test dataset upload and analysis"""
    print_test("Upload Dataset")
    
    # Create sample GeoJSON
    geojson_data = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [13.15, 32.88]
                },
                "properties": {
                    "name": "Central Primary School",
                    "students": 450,
                    "condition": "good",
                    "grade_levels": "1-6"
                }
            },
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [13.16, 32.89]
                },
                "properties": {
                    "name": "North Secondary School",
                    "students": 620,
                    "condition": "fair",
                    "grade_levels": "7-12"
                }
            },
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [13.14, 32.87]
                },
                "properties": {
                    "name": "South Elementary School",
                    "students": 380,
                    "condition": "poor",
                    "grade_levels": "1-5"
                }
            }
        ]
    }
    
    try:
        # Create temporary file
        import tempfile
        import os
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.geojson', delete=False) as f:
            json.dump(geojson_data, f)
            temp_file = f.name
        
        # Upload file
        with open(temp_file, 'rb') as f:
            files = {'file': ('test_schools.geojson', f, 'application/json')}
            response = requests.post(
                f"{API_BASE}/api/v1/gis-assistant/upload-dataset",
                files=files,
                params={'project_id': PROJECT_ID},
                headers={'X-Authority-ID': AUTHORITY_ID}
            )
        
        # Clean up
        os.unlink(temp_file)
        
        if response.status_code == 200:
            data = response.json()
            print(f"  Dataset ID: {data.get('dataset_id')}")
            print(f"  Dataset Type: {data.get('dataset_type')}")
            print(f"  Total Features: {data.get('total_features')}")
            print(f"  Confidence: {data.get('confidence_score')}")
            print(f"  Purpose: {data.get('auto_detected_purpose')}")
            print(f"  Suggested Layers: {len(data.get('suggested_layers', []))}")
            print(f"  Suggested Analyses: {len(data.get('suggested_analyses', []))}")
            print_result(True, f"Dataset uploaded successfully")
            return data.get('dataset_id')
        else:
            print_result(False, f"Status code: {response.status_code}, Response: {response.text}")
            return None
    except Exception as e:
        print_result(False, f"Exception: {str(e)}")
        return None


def test_list_datasets():
    """Test listing datasets"""
    print_test("List Datasets")
    
    try:
        response = requests.get(
            f"{API_BASE}/api/v1/gis-assistant/datasets",
            params={'project_id': PROJECT_ID},
            headers={'X-Authority-ID': AUTHORITY_ID}
        )
        
        if response.status_code == 200:
            datasets = response.json()
            print(f"  Found {len(datasets)} datasets")
            for ds in datasets:
                print(f"    - {ds.get('dataset_name')} ({ds.get('dataset_type')})")
            print_result(True, f"Retrieved {len(datasets)} datasets")
            return True
        else:
            print_result(False, f"Status code: {response.status_code}")
            return False
    except Exception as e:
        print_result(False, f"Exception: {str(e)}")
        return False


def test_get_dataset_details(dataset_id):
    """Test getting dataset details"""
    print_test("Get Dataset Details")
    
    try:
        response = requests.get(
            f"{API_BASE}/api/v1/gis-assistant/datasets/{dataset_id}",
            headers={'X-Authority-ID': AUTHORITY_ID}
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"  Dataset Name: {data.get('dataset_name')}")
            print(f"  Dataset Type: {data.get('dataset_type')}")
            print(f"  Geometry Type: {data.get('geometry_type')}")
            print(f"  Total Features: {data.get('total_features')}")
            print(f"  Coverage Area: {data.get('coverage_area_sqkm')} sq km")
            print_result(True, "Dataset details retrieved")
            return True
        else:
            print_result(False, f"Status code: {response.status_code}")
            return False
    except Exception as e:
        print_result(False, f"Exception: {str(e)}")
        return False


def test_suggested_layers(dataset_id):
    """Test getting suggested layers"""
    print_test("Get Suggested Layers")
    
    try:
        response = requests.get(
            f"{API_BASE}/api/v1/gis-assistant/suggested-layers",
            params={'dataset_id': dataset_id},
            headers={'X-Authority-ID': AUTHORITY_ID}
        )
        
        if response.status_code == 200:
            layers = response.json()
            print(f"  Found {len(layers)} suggested layers")
            for layer in layers[:3]:
                print(f"    - {layer.get('layer_name')} (relevance: {layer.get('relevance_score')})")
                print(f"      {layer.get('suggestion_reason')}")
            print_result(True, f"Retrieved {len(layers)} suggested layers")
            return True
        else:
            print_result(False, f"Status code: {response.status_code}")
            return False
    except Exception as e:
        print_result(False, f"Exception: {str(e)}")
        return False


def test_map_query(query_text):
    """Test natural language map query"""
    print_test(f"Map Query: '{query_text}'")
    
    try:
        response = requests.post(
            f"{API_BASE}/api/v1/gis-assistant/map-query",
            headers={
                'X-Authority-ID': AUTHORITY_ID,
                'Content-Type': 'application/json'
            },
            json={
                'query': query_text,
                'project_id': PROJECT_ID
            }
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"  Intent: {data.get('intent')}")
            print(f"  Confidence: {data.get('confidence')}")
            print(f"  Entities: {data.get('entities')}")
            print(f"  Results: {data.get('count')} features")
            print(f"  Summary: {data.get('summary')}")
            print(f"  Map Action: {data.get('map_action')}")
            print_result(True, f"Query '{data.get('intent')}' executed")
            return True
        else:
            print_result(False, f"Status code: {response.status_code}, Response: {response.text}")
            return False
    except Exception as e:
        print_result(False, f"Exception: {str(e)}")
        return False


def test_generate_report(dataset_id):
    """Test report generation"""
    print_test("Generate Report")
    
    try:
        response = requests.post(
            f"{API_BASE}/api/v1/gis-assistant/generate-report",
            headers={
                'X-Authority-ID': AUTHORITY_ID,
                'Content-Type': 'application/json'
            },
            json={
                'dataset_id': dataset_id,
                'report_type': 'preliminary',
                'report_format': 'json'
            }
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"  Report ID: {data.get('report_id')}")
            print(f"  Report Title: {data.get('report_title')}")
            print(f"  Report Type: {data.get('report_type')}")
            print(f"  Status: {data.get('generation_status')}")
            print(f"  File URL: {data.get('file_url')}")
            print_result(True, "Report generated")
            return True
        else:
            print_result(False, f"Status code: {response.status_code}")
            return False
    except Exception as e:
        print_result(False, f"Exception: {str(e)}")
        return False


def test_list_reports():
    """Test listing reports"""
    print_test("List Reports")
    
    try:
        response = requests.get(
            f"{API_BASE}/api/v1/gis-assistant/reports",
            params={'project_id': PROJECT_ID},
            headers={'X-Authority-ID': AUTHORITY_ID}
        )
        
        if response.status_code == 200:
            reports = response.json()
            print(f"  Found {len(reports)} reports")
            for report in reports:
                print(f"    - {report.get('report_title')} ({report.get('report_format')})")
            print_result(True, f"Retrieved {len(reports)} reports")
            return True
        else:
            print_result(False, f"Status code: {response.status_code}")
            return False
    except Exception as e:
        print_result(False, f"Exception: {str(e)}")
        return False


def run_all_tests():
    """Run complete test suite"""
    print_header("🧪 GIS Assistant System - Comprehensive Test Suite")
    print(f"API Base: {API_BASE}")
    print(f"Authority ID: {AUTHORITY_ID}")
    print(f"Test Started: {datetime.now().isoformat()}")
    
    # Get test project
    print_header("Setup: Test Project")
    if not get_test_project():
        print("❌ Failed to get test project")
        return
    print(f"✅ Test Project ID: {PROJECT_ID}")
    
    # Run tests
    print_header("Test Suite Execution")
    
    # 1. Health check
    test_health_check()
    
    # 2. Upload dataset
    dataset_id = test_upload_dataset()
    
    if dataset_id:
        # 3. List datasets
        test_list_datasets()
        
        # 4. Get dataset details
        test_get_dataset_details(dataset_id)
        
        # 5. Get suggested layers
        test_suggested_layers(dataset_id)
        
        # 6. Test map queries
        test_queries = [
            "Show schools in flood risk zones",
            "Find high-risk assets",
            "Show overlapping projects",
            "How many schools",
            "Zoom to Central Primary School"
        ]
        
        for query in test_queries:
            test_map_query(query)
        
        # 7. Generate report
        test_generate_report(dataset_id)
        
        # 8. List reports
        test_list_reports()
    else:
        print("\n⚠️ Skipping remaining tests due to dataset upload failure")
    
    # Print results
    print_header("Test Results Summary")
    total_tests = tests_passed + tests_failed
    success_rate = (tests_passed / total_tests * 100) if total_tests > 0 else 0
    
    print(f"\nTotal Tests: {total_tests}")
    print(f"✅ Passed: {tests_passed}")
    print(f"❌ Failed: {tests_failed}")
    print(f"Success Rate: {success_rate:.1f}%")
    
    if tests_failed == 0:
        print("\n🎉 ALL TESTS PASSED - GIS ASSISTANT SYSTEM IS OPERATIONAL")
        return 0
    else:
        print(f"\n⚠️ {tests_failed} TEST(S) FAILED")
        return 1


if __name__ == "__main__":
    exit_code = run_all_tests()
    sys.exit(exit_code)
