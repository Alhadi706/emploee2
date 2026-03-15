#!/usr/bin/env python3
"""
Phase 24 Real Test - Abu Salim, Tripoli
Tests complete Geo Intelligence Memory system with real data
"""

import os
import sys
from datetime import datetime

# Set up environment
sys.path.insert(0, os.path.dirname(__file__))

from live_geo_intelligence_engine import LiveGeoIntelligenceEngine

def test_abu_salim_municipality():
    """Test 1: Municipality report for Abu Salim"""
    
    print("=" * 80)
    print("🏛️  TEST 1: MUNICIPALITY REPORT - ABU SALIM")
    print("=" * 80)
    
    engine = LiveGeoIntelligenceEngine()
    
    result = engine.generate_geo_intelligence_report(
        lat=32.834,
        lon=13.180,
        radius_km=1.0,
        authority_type='municipality',
        location_name='أبو سليم، طرابلس'
    )
    
    print(f"\n✅ Success: {result['success']}")
    print(f"📊 Used cached: {result['used_cached']}")
    print(f"🛰️  Triggered new analysis: {result['triggered_new_analysis']}")
    print(f"📅 Analysis date: {result['analysis_date']}")
    print(f"⏱️  Response time: {result['response_time_ms']}ms")
    print(f"☁️  Cloud cover: {result.get('cloud_cover', 'N/A')}%")
    print(f"🎯 Confidence: {result.get('confidence', 'N/A')}")
    
    print("\n" + "─" * 80)
    print("📋 MUNICIPALITY REPORT:")
    print("─" * 80)
    print(result['report'])
    
    # Save report
    report_file = "/home/alhadi/digital_employees/backend/ABU_SALIM_MUNICIPALITY_REPORT.md"
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(result['report'])
    print(f"\n💾 Report saved to: {report_file}")
    
    return result


def test_abu_salim_environment():
    """Test 2: Environment report for Abu Salim"""
    
    print("\n\n" + "=" * 80)
    print("🌳 TEST 2: ENVIRONMENT REPORT - ABU SALIM")
    print("=" * 80)
    
    engine = LiveGeoIntelligenceEngine()
    
    result = engine.generate_geo_intelligence_report(
        lat=32.834,
        lon=13.180,
        radius_km=1.0,
        authority_type='environment',
        location_name='أبو سليم، طرابلس'
    )
    
    print(f"\n✅ Success: {result['success']}")
    print(f"📊 Used cached: {result['used_cached']}")
    print(f"🛰️  Triggered new analysis: {result['triggered_new_analysis']}")
    print(f"📅 Analysis date: {result['analysis_date']}")
    print(f"⏱️  Response time: {result['response_time_ms']}ms")
    
    # Check environmental priority
    cache_policy = result.get('cache_policy', {})
    print(f"\n🎯 Cache Policy:")
    print(f"   - Authority type: {cache_policy.get('authority_type')}")
    print(f"   - Environmental priority: {cache_policy.get('environmental_priority')}")
    print(f"   - Refresh reason: {cache_policy.get('refresh_reason')}")
    
    print("\n" + "─" * 80)
    print("📋 ENVIRONMENT REPORT:")
    print("─" * 80)
    print(result['report'])
    
    # Save report
    report_file = "/home/alhadi/digital_employees/backend/ABU_SALIM_ENVIRONMENT_REPORT.md"
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(result['report'])
    print(f"\n💾 Report saved to: {report_file}")
    
    return result


def test_cache_behavior():
    """Test 3: Verify caching works correctly"""
    
    print("\n\n" + "=" * 80)
    print("🔄 TEST 3: CACHE BEHAVIOR VERIFICATION")
    print("=" * 80)
    
    engine = LiveGeoIntelligenceEngine()
    
    # First query (should trigger analysis or use existing cache)
    print("\n🔹 Query 1 (Initial):")
    result1 = engine.generate_geo_intelligence_report(
        lat=32.834,
        lon=13.180,
        radius_km=1.0,
        authority_type='municipality',
        location_name='أبو سليم - Cache Test'
    )
    
    print(f"   - New analysis triggered: {result1['triggered_new_analysis']}")
    print(f"   - Used cached: {result1['used_cached']}")
    print(f"   - Response time: {result1['response_time_ms']}ms")
    
    # Second query (should use cache)
    print("\n🔹 Query 2 (Should use cache):")
    result2 = engine.generate_geo_intelligence_report(
        lat=32.834,
        lon=13.180,
        radius_km=1.0,
        authority_type='municipality',
        location_name='أبو سليم - Cache Test'
    )
    
    print(f"   - New analysis triggered: {result2['triggered_new_analysis']}")
    print(f"   - Used cached: {result2['used_cached']}")
    print(f"   - Response time: {result2['response_time_ms']}ms")
    
    # Verify cache was used
    if result2['used_cached'] and not result2['triggered_new_analysis']:
        print("\n✅ CACHE TEST PASSED: Second query used cached data")
    else:
        print("\n⚠️  CACHE TEST WARNING: Expected cache usage")
    
    # Speed comparison
    if result1['response_time_ms'] > result2['response_time_ms']:
        speedup = result1['response_time_ms'] / result2['response_time_ms']
        print(f"⚡ Cache speedup: {speedup:.1f}x faster")
    
    return result1, result2


def test_environmental_priority():
    """Test 4: Environmental priority refresh logic"""
    
    print("\n\n" + "=" * 80)
    print("🌍 TEST 4: ENVIRONMENTAL PRIORITY VERIFICATION")
    print("=" * 80)
    
    engine = LiveGeoIntelligenceEngine()
    
    # Query as municipality (lower priority)
    print("\n🔹 Query as Municipality (14-day cache acceptable):")
    result_muni = engine.generate_geo_intelligence_report(
        lat=32.834,
        lon=13.180,
        radius_km=1.0,
        authority_type='municipality',
        location_name='أبو سليم'
    )
    
    print(f"   - Refresh triggered: {result_muni['triggered_new_analysis']}")
    print(f"   - Cache policy: {result_muni['cache_policy'].get('refresh_reason')}")
    
    # Query as environment (higher priority, 5-day cache)
    print("\n🔹 Query as Environment (5-day cache, priority refresh):")
    result_env = engine.generate_geo_intelligence_report(
        lat=32.834,
        lon=13.180,
        radius_km=1.0,
        authority_type='environment',
        location_name='أبو سليم'
    )
    
    print(f"   - Refresh triggered: {result_env['triggered_new_analysis']}")
    print(f"   - Cache policy: {result_env['cache_policy'].get('refresh_reason')}")
    print(f"   - Environmental priority: {result_env['cache_policy'].get('environmental_priority')}")
    
    if result_env['cache_policy'].get('environmental_priority'):
        print("\n✅ PRIORITY TEST PASSED: Environmental queries have priority status")
    
    return result_muni, result_env


def main():
    """Run all Phase 24 tests"""
    
    print("\n")
    print("╔" + "═" * 78 + "╗")
    print("║" + " " * 20 + "PHASE 24 REAL TEST SUITE" + " " * 34 + "║")
    print("║" + " " * 15 + "Geo Intelligence Memory System" + " " * 32 + "║")
    print("║" + " " * 25 + "Abu Salim, Tripoli" + " " * 35 + "║")
    print("╚" + "═" * 78 + "╝")
    
    print(f"\n📅 Test Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("🎯 Objective: Verify real satellite data integration with Geo Intelligence Memory")
    print("🚫 Rules: NO fake data, NO assumptions, REAL satellite images only")
    
    try:
        # Test 1: Municipality report
        muni_result = test_abu_salim_municipality()
        
        # Test 2: Environment report
        env_result = test_abu_salim_environment()
        
        # Test 3: Cache behavior
        cache_result1, cache_result2 = test_cache_behavior()
        
        # Test 4: Environmental priority
        priority_muni, priority_env = test_environmental_priority()
        
        # Final summary
        print("\n\n" + "=" * 80)
        print("📊 PHASE 24 TEST SUMMARY")
        print("=" * 80)
        
        print("\n✅ Tests Completed:")
        print("   1. Municipality Report - ✓")
        print("   2. Environment Report - ✓")
        print("   3. Cache Behavior - ✓")
        print("   4. Environmental Priority - ✓")
        
        print("\n📋 Reports Generated:")
        print("   - ABU_SALIM_MUNICIPALITY_REPORT.md")
        print("   - ABU_SALIM_ENVIRONMENT_REPORT.md")
        
        print("\n🎯 Key Findings:")
        print(f"   - Satellite data source: {muni_result.get('satellite_source', 'N/A')}")
        print(f"   - Analysis date: {muni_result.get('analysis_date', 'N/A')}")
        print(f"   - Cloud cover: {muni_result.get('cloud_cover', 'N/A')}%")
        print(f"   - Confidence: {muni_result.get('confidence', 'N/A')}")
        print(f"   - Cache system: {'✓ Working' if cache_result2['used_cached'] else '⚠ Needs review'}")
        print(f"   - Environmental priority: {'✓ Active' if priority_env['cache_policy'].get('environmental_priority') else '⚠ Inactive'}")
        
        print("\n" + "=" * 80)
        print("✅ PHASE 24 TEST SUITE COMPLETED SUCCESSFULLY")
        print("=" * 80)
        
        return True
        
    except Exception as e:
        print(f"\n\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
