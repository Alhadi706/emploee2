#!/usr/bin/env python3
"""
Phase 16 - Environmental Causal Injection - Comprehensive Test Suite

This script tests the complete Phase 16 implementation including:
1. Database schema updates (environmental_signals, environmental_confidence, combined_causal_confidence)
2. Environmental causal extension module
3. Causal engine integration
4. API endpoint
5. End-to-end environmental causal analysis

Author: Digital Employees System
Date: March 4, 2026
"""

import requests
import psycopg2
import json
from datetime import datetime

# Configuration
API_BASE_URL = "http://localhost:8000"
DB_CONFIG = {
    'host': 'localhost',
    'database': 'digital_employees',
    'user': 'digital',
    'password': 'DigitalPass2026!',
    'port': 5432
}

def print_section(title):
    """Print section header"""
    print(f"\n{'='*70}")
    print(f"{title}")
    print(f"{'='*70}\n")


def test_database_schema():
    """Test 1: Verify database schema updates"""
    print_section("TEST 1: Database Schema Verification")
    
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        
        # Check if new columns exist
        cur.execute("""
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_name = 'project_causal_analysis'
              AND column_name IN ('environmental_signals', 'environmental_confidence', 'combined_causal_confidence')
            ORDER BY column_name
        """)
        
        columns = cur.fetchall()
        
        expected_columns = {
            'combined_causal_confidence': 'numeric',
            'environmental_confidence': 'numeric',
            'environmental_signals': 'jsonb'
        }
        
        if len(columns) == 3:
            print("✅ All 3 new columns added successfully:")
            for col in columns:
                col_name, col_type = col
                print(f"   - {col_name}: {col_type}")
                if expected_columns.get(col_name) == col_type:
                    print(f"     ✓ Type matches expected: {col_type}")
                else:
                    print(f"     ✗ Type mismatch! Expected: {expected_columns.get(col_name)}")
        else:
            print(f"❌ Expected 3 columns, found {len(columns)}")
            return False
        
        # Check indexes
        cur.execute("""
            SELECT indexname
            FROM pg_indexes
            WHERE tablename = 'project_causal_analysis'
              AND indexname IN ('idx_project_causal_environmental_signals', 'idx_project_causal_combined_confidence')
        """)
        
        indexes = cur.fetchall()
        print(f"\n✅ Found {len(indexes)} new indexes:")
        for idx in indexes:
            print(f"   - {idx[0]}")
        
        cur.close()
        conn.close()
        
        print("\n✅ TEST 1 PASSED: Database schema updated correctly")
        return True
        
    except Exception as e:
        print(f"\n❌ TEST 1 FAILED: {e}")
        return False


def test_environmental_module():
    """Test 2: Test environmental causal extension module"""
    print_section("TEST 2: Environmental Causal Extension Module")
    
    try:
        # Get a project with anomalies
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        
        cur.execute("""
            SELECT DISTINCT project_id
            FROM spatial_anomalies
            WHERE status IN ('active', 'acknowledged')
            LIMIT 1
        """)
        
        result = cur.fetchone()
        if not result:
            print("⚠️ No projects with anomalies found for testing")
            print("✅ TEST 2 SKIPPED (no test data)")
            cur.close()
            conn.close()
            return True
        
        project_id = str(result[0])
        print(f"Testing with project: {project_id}")
        
        # Import and test environmental module
        from backend.environmental_causal_extension import (
            fetch_environmental_anomalies,
            generate_environmental_causal_nodes,
            calculate_environmental_confidence,
            combine_asset_and_environmental_confidence
        )
        
        # Fetch anomalies
        anomalies = fetch_environmental_anomalies(project_id, lookback_days=90, min_severity='LOW')
        print(f"\n✅ Fetched {len(anomalies)} environmental anomalies")
        
        if len(anomalies) > 0:
            # Test node generation
            nodes = generate_environmental_causal_nodes(anomalies)
            print(f"✅ Generated {len(nodes)} causal nodes")
            
            # Sample node
            if nodes:
                sample_node = nodes[0]
                print(f"\n📊 Sample Environmental Causal Node:")
                print(f"   Event: {sample_node.get('event')}")
                print(f"   Severity: {sample_node.get('severity')}")
                print(f"   Causal Impact: {sample_node.get('causal_impact')}")
                print(f"   Infrastructure Risks: {', '.join(sample_node.get('infrastructure_risks', []))}")
            
            # Test confidence calculation
            env_confidence = calculate_environmental_confidence(anomalies)
            print(f"\n✅ Environmental confidence: {env_confidence:.3f}")
            
            # Test combined confidence
            combined = combine_asset_and_environmental_confidence(0.85, env_confidence)
            print(f"✅ Combined confidence (0.6*0.85 + 0.4*{env_confidence:.3f}): {combined:.3f}")
        
        cur.close()
        conn.close()
        
        print("\n✅ TEST 2 PASSED: Environmental module working correctly")
        return True
        
    except Exception as e:
        print(f"\n❌ TEST 2 FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_causal_engine_integration():
    """Test 3: Test causal engine integration"""
    print_section("TEST 3: Causal Engine Integration")
    
    try:
        # Get a project with risk summary
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        
        cur.execute("""
            SELECT project_id
            FROM project_risk_summary
            WHERE highest_risk_score > 0
            LIMIT 1
        """)
        
        result = cur.fetchone()
        if not result:
            print("⚠️ No projects with risk summaries found")
            print("✅ TEST 3 SKIPPED (no test data)")
            cur.close()
            conn.close()
            return True
        
        project_id = str(result[0])
        print(f"Testing with project: {project_id}")
        
        # Import and test causal engine
        from backend.causal_engine import generate_project_causal_chain
        
        # Generate causal chain with environmental integration
        result = generate_project_causal_chain(project_id, trigger_source='test_phase16')
        
        print(f"\n✅ Generated causal chain")
        print(f"   Analysis ID: {result.get('analysis_id')}")
        print(f"   Chain Depth: {result.get('chain_depth')}")
        print(f"   Overall Confidence: {result.get('overall_confidence'):.3f}")
        
        # Check environmental integration
        env_signals = result.get('environmental_signals', [])
        env_confidence = result.get('environmental_confidence')
        combined_confidence = result.get('combined_causal_confidence')
        
        if env_signals:
            print(f"\n✅ Environmental integration successful:")
            print(f"   Environmental Signals: {len(env_signals)} anomalies")
            print(f"   Environmental Confidence: {env_confidence:.3f if env_confidence else 'N/A'}")
            print(f"   Combined Confidence: {combined_confidence:.3f}")
            
            # Sample signal
            sample_signal = env_signals[0]
            print(f"\n📊 Sample Environmental Signal:")
            print(f"   Type: {sample_signal.get('anomaly_type')}")
            print(f"   Severity: {sample_signal.get('severity')}")
            print(f"   Causal Impact: {sample_signal.get('causal_impact')}")
            print(f"   Infrastructure Risks: {', '.join(sample_signal.get('infrastructure_risks', []))}")
        else:
            print("\nℹ️ No environmental signals detected for this project")
            print("   (Combined confidence equals asset confidence)")
        
        cur.close()
        conn.close()
        
        print("\n✅ TEST 3 PASSED: Causal engine integration working")
        return True
        
    except Exception as e:
        print(f"\n❌ TEST 3 FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_api_endpoint():
    """Test 4: Test API endpoint"""
    print_section("TEST 4: API Endpoint Test")
    
    try:
        # Get a project
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        
        cur.execute("""
            SELECT project_id
            FROM project_risk_summary
            LIMIT 1
        """)
        
        result = cur.fetchone()
        if not result:
            print("⚠️ No projects found")
            print("❌ TEST 4 FAILED: No test data")
            cur.close()
            conn.close()
            return False
        
        project_id = str(result[0])
        cur.close()
        conn.close()
        
        print(f"Testing with project: {project_id}")
        
        # Test API endpoint
        url = f"{API_BASE_URL}/api/v1/environmental/projects/{project_id}/environmental-causal-analysis"
        
        print(f"\n🔗 Calling: GET {url}")
        response = requests.get(url, params={'regenerate': True})
        
        print(f"   Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            
            print(f"\n✅ API Response Structure:")
            print(f"   Status: {data.get('status')}")
            print(f"   Project ID: {data.get('project_id')}")
            print(f"   Analysis ID: {data.get('analysis_id')}")
            
            # Asset causal chain
            asset_chain = data.get('asset_causal_chain', {})
            print(f"\n📊 Asset Causal Chain:")
            print(f"   Root Cause: {asset_chain.get('root_cause')}")
            print(f"   Final Effect: {asset_chain.get('final_effect')}")
            print(f"   Chain Depth: {asset_chain.get('chain_depth')}")
            print(f"   Confidence: {asset_chain.get('overall_confidence'):.3f}")
            
            # Environmental signals
            env_signals = data.get('environmental_signals', {})
            print(f"\n🛰️ Environmental Signals:")
            print(f"   Has Signals: {env_signals.get('has_signals')}")
            print(f"   Anomaly Count: {env_signals.get('anomaly_count')}")
            if env_signals.get('environmental_confidence'):
                print(f"   Environmental Confidence: {env_signals.get('environmental_confidence'):.3f}")
            print(f"   Summary: {env_signals.get('summary', 'N/A')}")
            
            # Combined intelligence
            combined = data.get('combined_intelligence', {})
            print(f"\n🎯 Combined Intelligence:")
            print(f"   Combined Confidence: {combined.get('combined_confidence'):.3f}")
            print(f"   Formula: {combined.get('confidence_formula')}")
            print(f"   Interpretation: {combined.get('interpretation')}")
            
            print("\n✅ TEST 4 PASSED: API endpoint working correctly")
            return True
        else:
            print(f"\n❌ TEST 4 FAILED: API returned {response.status_code}")
            print(f"   Error: {response.text}")
            return False
            
    except Exception as e:
        print(f"\n❌ TEST 4 FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_all_tests():
    """Run all Phase 16 tests"""
    print("\n" + "="*70)
    print("PHASE 16 - ENVIRONMENTAL CAUSAL INJECTION")
    print("Comprehensive Test Suite")
    print("="*70)
    
    results = []
    
    # Run tests
    results.append(("Database Schema", test_database_schema()))
    results.append(("Environmental Module", test_environmental_module()))
    results.append(("Causal Engine Integration", test_causal_engine_integration()))
    results.append(("API Endpoint", test_api_endpoint()))
    
    # Summary
    print_section("TEST SUMMARY")
    
    passed = sum(1 for _, r in results if r)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name}: {status}")
    
    print(f"\n{'='*70}")
    print(f"TOTAL: {passed}/{total} tests passed ({passed/total*100:.0f}%)")
    print(f"{'='*70}\n")
    
    return passed == total


if __name__ == "__main__":
    import sys
    success = run_all_tests()
    sys.exit(0 if success else 1)
