"""
Spatial AI Tests - اختبارات الذكاء الاصطناعي المكاني
===================================================

Test suite for spatial AI module.
"""

import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from backend.spatial_ai import get_spatial_engine


async def test_find_nearest_assets():
    """Test finding nearest assets"""
    print("\n" + "="*60)
    print("TEST 1: Find Nearest Assets")
    print("="*60)
    
    engine = get_spatial_engine()
    
    # Test from Tripoli center
    result = await engine.find_nearest(
        lat=32.88,
        lon=13.19,
        asset_type="pump",
        limit=3
    )
    
    print(f"\n✅ Found {len(result.get('results', []))} assets")
    print(f"📍 Map commands generated: {len(result.get('map_commands', []))}")
    
    if result['results']:
        closest = result['results'][0]
        print(f"\n🎯 Closest Asset:")
        print(f"   Name: {closest.get('asset_name')}")
        print(f"   Distance: {closest.get('distance_km')} km")
        print(f"   Location: ({closest.get('latitude')}, {closest.get('longitude')})")
    
    return result


async def test_calculate_route():
    """Test route calculation"""
    print("\n" + "="*60)
    print("TEST 2: Calculate Route")
    print("="*60)
    
    engine = get_spatial_engine()
    
    # Route from Tripoli to Benghazi
    result = await engine.calculate_route(
        start=(32.88, 13.19),  # Tripoli
        end=(32.12, 20.07)     # Benghazi
    )
    
    print(f"\n✅ Route calculated")
    print(f"📏 Total distance: {result['route']['total_distance_km']} km")
    print(f"⏱️ Total time: {result['route']['total_time_minutes']/60:.1f} hours")
    print(f"📍 Waypoints: {len(result['route']['waypoints'])}")
    print(f"🗺️ Map commands: {len(result.get('map_commands', []))}")
    
    return result


async def test_assess_risk():
    """Test risk assessment"""
    print("\n" + "="*60)
    print("TEST 3: Risk Assessment")
    print("="*60)
    
    engine = get_spatial_engine()
    
    # Assess risk for an asset in Zawiya (industrial area)
    result = await engine.assess_risk(
        asset_id="TEST_PUMP_001",
        lat=32.76,  # Zawiya
        lon=12.88
    )
    
    assessment = result.get('assessment', {})
    print(f"\n✅ Risk assessment completed")
    print(f"⚠️ Overall risk: {assessment.get('overall_risk_level')}")
    print(f"📊 Risk zones detected: {len(assessment.get('risk_zones', []))}")
    print(f"💡 Recommendations: {len(assessment.get('recommendations', []))}")
    
    if assessment.get('recommendations'):
        print(f"\n🔔 Top Recommendation:")
        print(f"   {assessment['recommendations'][0]}")
    
    return result


async def test_spatial_query():
    """Test spatial query processing"""
    print("\n" + "="*60)
    print("TEST 4: Natural Language Spatial Query")
    print("="*60)
    
    engine = get_spatial_engine()
    
    # Arabic query
    query = "ما هي أقرب محطة ضخ من طرابلس؟"
    print(f"\n📝 Query: {query}")
    
    result = await engine.process_spatial_query(
        query=query,
        context={"location": {"lat": 32.88, "lon": 13.19}}
    )
    
    print(f"\n✅ Query processed")
    print(f"💬 Response:\n{result.get('response', '')[:200]}...")
    print(f"🗺️ Map commands: {len(result.get('map_commands', []))}")
    
    # Show map command types
    if result.get('map_commands'):
        cmd_types = [cmd['type'] for cmd in result['map_commands']]
        print(f"📍 Command types: {', '.join(cmd_types)}")
    
    return result


async def run_all_tests():
    """Run all spatial AI tests"""
    print("\n" + "="*70)
    print("🧪 SPATIAL AI TEST SUITE")
    print("="*70)
    
    tests = [
        ("Find Nearest Assets", test_find_nearest_assets),
        ("Calculate Route", test_calculate_route),
        ("Risk Assessment", test_assess_risk),
        ("Natural Language Query", test_spatial_query)
    ]
    
    results = {}
    passed = 0
    failed = 0
    
    for test_name, test_func in tests:
        try:
            result = await test_func()
            results[test_name] = {"status": "✅ PASSED", "data": result}
            passed += 1
        except Exception as e:
            results[test_name] = {"status": "❌ FAILED", "error": str(e)}
            failed += 1
            print(f"\n❌ Test failed: {e}")
    
    # Summary
    print("\n" + "="*70)
    print("📊 TEST SUMMARY")
    print("="*70)
    print(f"\n✅ Passed: {passed}")
    print(f"❌ Failed: {failed}")
    print(f"📈 Success Rate: {(passed/(passed+failed)*100):.1f}%")
    
    print("\n" + "="*70)
    print("🎯 SPATIAL AI MODULE STATUS: {'OPERATIONAL ✅' if failed == 0 else 'NEEDS ATTENTION ⚠️'}")
    print("="*70 + "\n")
    
    return results


if __name__ == "__main__":
    # Run tests
    asyncio.run(run_all_tests())
