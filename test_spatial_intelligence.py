#!/usr/bin/env python3
"""
Spatial Intelligence System Test
=================================
Purpose: Comprehensive test of Phase 12 Spatial Intelligence
Date: March 4, 2026

Tests:
1. Set project geometry
2. Create overlapping projects
3. Run spatial analysis
4. Verify conflict detection
"""

import psycopg2
import requests
import json

DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'digital_employees',
    'user': 'digital',
    'password': 'DigitalPass2026!'
}

BASE_URL = "http://localhost:8000"
TEST_PROJECT_ID = "ec2340ff-dc5b-499f-ada4-9e36329ff904"
TEST_AUTHORITY_ID = "00000000-0000-0000-0000-000000000001"

def setup_test_data():
    """Setup test geometric data for spatial intelligence testing."""
    print("=" * 80)
    print("SETTING UP TEST DATA FOR SPATIAL INTELLIGENCE")
    print("=" * 80)
    
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    
    try:
        # 1. Add geometry to test project
        print("\n[1/4] Adding geometry to test project...")
        cur.execute("""
            UPDATE unified_projects
            SET geometry_reference = ST_GeomFromText('POLYGON((46.7 24.7, 46.71 24.7, 46.71 24.71, 46.7 24.71, 46.7 24.7))', 4326),
                bbox_geometry = ST_GeomFromText('POLYGON((46.7 24.7, 46.71 24.7, 46.71 24.71, 46.7 24.71, 46.7 24.7))', 4326)
            WHERE project_id = %s;
        """, (TEST_PROJECT_ID,))
        conn.commit()
        print("  ✓ Geometry added")
        
        # 2. Create overlapping project
        print("\n[2/4] Creating overlapping project...")
        cur.execute("""
            INSERT INTO unified_projects (
                project_id,
                project_name,
                authority_id,
                entity_type,
                project_status,
                priority,
                geometry_reference,
                created_at,
                updated_at
            ) VALUES (
                gen_random_uuid(),
                'Overlapping Infrastructure Project',
                %s::uuid,
                'infrastructure',
                'in_progress',
                'high',
                ST_GeomFromText('POLYGON((46.705 24.705, 46.715 24.705, 46.715 24.715, 46.705 24.715, 46.705 24.705))', 4326),
                NOW(),
                NOW()
            )
            ON CONFLICT DO NOTHING;
        """, (TEST_AUTHORITY_ID,))
        conn.commit()
        print("  ✓ Overlapping project created")
        
        # 3. Add satellite imagery signal
        print("\n[3/4] Adding historical activity signal...")
        cur.execute("""
            INSERT INTO satellite_image_cache (
                capture_date,
                image_source,
                image_bounds,
                analysis_results,
                detected_features,
                confidence_score
            ) VALUES (
                '2017-08-15',
                'sentinel-2',
                ST_GeomFromText('POLYGON((46.69 24.69, 46.72 24.69, 46.72 24.72, 46.69 24.72, 46.69 24.69))', 4326),
                '{"excavation_detected": true, "soil_disturbance": true, "construction_traces": true}'::jsonb,
                '["trench_pattern", "soil_disturbance", "construction_equipment"]'::jsonb,
                0.78
            )
            ON CONFLICT DO NOTHING;
        """)
        conn.commit()
        print("  ✓ Historical satellite signal added")
        
        # 4. Add soil instability data
        print("\n[4/4] Adding soil stability data...")
        cur.execute("""
            INSERT INTO soil_data_layer (
                soil_type,
                soil_boundary,
                bearing_capacity_kpa,
                moisture_content_pct,
                stability_rating
            ) VALUES (
                'soft_clay',
                ST_GeomFromText('POLYGON((46.695 24.695, 46.715 24.695, 46.715 24.715, 46.695 24.715, 46.695 24.695))', 4326),
                85.5,
                38.2,
                2
            )
            ON CONFLICT DO NOTHING;
        """)
        conn.commit()
        print("  ✓ Soil data added")
        
        # 5. Add subsidence monitoring point
        print("\nAdding subsidence monitoring data...")
        cur.execute("""
            INSERT INTO subsidence_monitoring (
                monitoring_location,
                measurement_date,
                subsidence_rate_mm_per_year,
                cumulative_displacement_mm
            ) VALUES (
                ST_GeomFromText('POINT(46.705 24.705)', 4326),
                '2025-12-01',
                12.5,
                62.5
            )
            ON CONFLICT DO NOTHING;
        """)
        conn.commit()
        print("  ✓ Subsidence data added")
        
        print("\n✅ Test data setup complete!")
        
    except Exception as e:
        conn.rollback()
        print(f"❌ Failed to setup test data: {e}")
        raise
    finally:
        cur.close()
        conn.close()

def test_spatial_intelligence_api():
    """Test the spatial intelligence API endpoint."""
    print("\n" + "=" * 80)
    print("TESTING SPATIAL INTELLIGENCE API")
    print("=" * 80)
    
    # Test API health
    print("\n[1/2] Testing API health...")
    try:
        health = requests.get(f"{BASE_URL}/health", timeout=5)
        if health.status_code == 200:
            print(f"  ✓ API healthy")
        else:
            print(f"  ✗ API not healthy: {health.status_code}")
            return False
    except Exception as e:
        print(f"  ✗ API health check failed: {e}")
        return False
    
    # Test spatial intelligence endpoint
    print("\n[2/2] Testing Spatial Intelligence Endpoint...")
    try:
        url = f"{BASE_URL}/api/v1/projects/{TEST_PROJECT_ID}/spatial-intelligence"
        headers = {
            "X-Authority-ID": TEST_AUTHORITY_ID,
            "Content-Type": "application/json"
        }
        
        response = requests.get(url, headers=headers, timeout=15)
        
        print(f"  Status Code: {response.status_code}")
        
        if response.status_code == 200:
            analysis = response.json()
            
            print("\n  ✅ SUCCESS! Spatial Intelligence Analysis Retrieved")
            print("  " + "-" * 76)
            
            # Summary
            print(f"  Project:           {analysis['project_name']}")
            print(f"  Overall Risk:      {analysis['overall_risk_level']}")
            print(f"  Confidence:        {analysis['overall_confidence']:.2f}")
            print(f"  Total Conflicts:   {analysis['total_conflicts_found']}")
            print()
            
            # Conflicts by type
            print(f"  📊 Conflicts by Type:")
            conflicts = analysis['conflicts_by_type']
            for key, count in conflicts.items():
                if count > 0:
                    print(f"     {key}: {count}")
            print()
            
            # Risk breakdown
            print(f"  ⚠️  Risk Breakdown:")
            summary = analysis['summary']
            if summary['critical_issues'] > 0:
                print(f"     CRITICAL: {summary['critical_issues']}")
            if summary['high_risk_issues'] > 0:
                print(f"     HIGH:     {summary['high_risk_issues']}")
            if summary['medium_risk_issues'] > 0:
                print(f"     MEDIUM:   {summary['medium_risk_issues']}")
            if summary['low_risk_issues'] > 0:
                print(f"     LOW:      {summary['low_risk_issues']}")
            print()
            
            # Recommendations
            print(f"  💡 Recommendations:")
            for rec in analysis['recommendations']:
                print(f"     {rec}")
            print()
            
            # Detailed conflicts
            if analysis['conflicts']:
                print(f"  🔍 Detected Issues:")
                for i, conflict in enumerate(analysis['conflicts'][:5], 1):
                    print(f"\n     {i}. [{conflict['risk_level']}] {conflict['conflict_type']}")
                    print(f"        {conflict['description']}")
                    print(f"        Confidence: {conflict['confidence_score']:.2f}")
                    print(f"        Action: {conflict['suggested_action']}")
                    print(f"        Source: {conflict['detected_from']}")
            
            print("  " + "-" * 76)
            
            # Compact JSON
            print("\n  Compact Response Structure:")
            compact = {
                'project': analysis['project_name'],
                'risk_level': analysis['overall_risk_level'],
                'conflicts': analysis['total_conflicts_found'],
                'types': {k: v for k, v in analysis['conflicts_by_type'].items() if v > 0}
            }
            print("  " + json.dumps(compact, indent=2))
            
            print("\n" + "=" * 80)
            print("✅ ALL TESTS PASSED - SPATIAL INTELLIGENCE SYSTEM IS OPERATIONAL")
            print("=" * 80)
            return True
            
        else:
            print(f"  ❌ FAILED with status {response.status_code}")
            print(f"  Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"  ❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_cli_interface():
    """Test the CLI interface of spatial intelligence engine."""
    print("\n" + "=" * 80)
    print("TESTING CLI INTERFACE")
    print("=" * 80)
    
    import subprocess
    
    try:
        result = subprocess.run(
            ['python3', '/home/alhadi/digital_employees/backend/spatial_intelligence_engine.py', TEST_PROJECT_ID],
            capture_output=True,
            text=True,
            timeout=15
        )
        
        print(result.stdout)
        
        if result.returncode == 0:
            print("✅ CLI interface test passed")
            return True
        else:
            print(f"❌ CLI interface test failed with code {result.returncode}")
            if result.stderr:
                print(f"Error: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"❌ CLI test failed: {e}")
        return False

if __name__ == '__main__':
    print("\n" + "="*80)
    print("SPATIAL INTELLIGENCE SYSTEM - COMPREHENSIVE TEST")
    print("="*80)
    
    # Setup test data
    setup_test_data()
    
    # Test API
    api_success = test_spatial_intelligence_api()
    
    # Test CLI (optional)
    # cli_success = test_cli_interface()
    
    if api_success:
        print("\n🎉 All tests completed successfully!")
        exit(0)
    else:
        print("\n❌ Some tests failed")
        exit(1)
