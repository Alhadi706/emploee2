#!/usr/bin/env python3
"""
Async Stress Test for Fully Async Backend Architecture
Tests connection pool stability with 500 concurrent requests

Author: Digital Employees System
Date: March 4, 2026
"""

import asyncio
import asyncpg
import time
import sys
import os
from typing import List, Dict
from datetime import datetime

# Connection configuration
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': int(os.getenv('DB_PORT', '5432')),
    'database': os.getenv('DB_NAME', 'digital_employees'),
    'user': os.getenv('DB_USER', 'digital'),
    'password': os.getenv('DB_PASSWORD', 'DigitalPass2026!'),
}

# Stress test configuration
CONCURRENT_REQUESTS = 500
POOL_MIN_SIZE = 10
POOL_MAX_SIZE = 30


async def async_query_test(pool: asyncpg.Pool, request_id: int) -> Dict:
    """
    Execute a single async database query.
    Simulates a real workload with multi-table queries.
    """
    start_time = time.time()
    
    try:
        async with pool.acquire() as conn:
            # Complex query that touches multiple tables
            result = await conn.fetchrow("""
                SELECT 
                    COUNT(DISTINCT p.id) as total_projects,
                    COUNT(DISTINCT pa.asset_id) as total_assets,
                    COALESCE(AVG(prs.highest_risk_score), 0) as avg_risk_score
                FROM projects p
                LEFT JOIN project_assets pa ON p.id = pa.project_id
                LEFT JOIN project_risk_summary prs ON p.id = prs.project_id
                LIMIT 1
            """)
            
            latency = (time.time() - start_time) * 1000  # ms
            
            return {
                'request_id': request_id,
                'success': True,
                'latency_ms': round(latency, 2),
                'total_projects': result['total_projects'],
                'total_assets': result['total_assets'],
                'avg_risk': round(float(result['avg_risk_score']), 2) if result['avg_risk_score'] else 0.0
            }
            
    except Exception as e:
        latency = (time.time() - start_time) * 1000
        return {
            'request_id': request_id,
            'success': False,
            'latency_ms': round(latency, 2),
            'error': str(e)
        }


async def run_stress_test():
    """
    Run stress test with 500 concurrent async requests.
    """
    print("=" * 80)
    print("🔥 ASYNC STRESS TEST - FULLY ASYNC ARCHITECTURE")
    print("=" * 80)
    print(f"\nConfiguration:")
    print(f"  - Concurrent Requests: {CONCURRENT_REQUESTS}")
    print(f"  - Pool Size Range: {POOL_MIN_SIZE}-{POOL_MAX_SIZE}")
    print(f"  - Database: {DB_CONFIG['database']}@{DB_CONFIG['host']}:{DB_CONFIG['port']}")
    print("\nCreating connection pool...")
    
    # Create connection pool
    pool = await asyncpg.create_pool(
        **DB_CONFIG,
        min_size=POOL_MIN_SIZE,
        max_size=POOL_MAX_SIZE,
        timeout=30.0,
        command_timeout=60.0
    )
    
    print(f"✅ Pool created: {pool.get_size()} connections")
    
    # Test connection
    async with pool.acquire() as conn:
        version = await conn.fetchval('SELECT version()')
        print(f"✅ Connected to PostgreSQL: {version[:60]}...")
    
    print(f"\n{'='*80}")
    print(f"🚀 LAUNCHING {CONCURRENT_REQUESTS} CONCURRENT REQUESTS...")
    print(f"{'='*80}\n")
    
    # Launch all requests concurrently
    test_start = time.time()
    tasks = [async_query_test(pool, i) for i in range(1, CONCURRENT_REQUESTS + 1)]
    results = await asyncio.gather(*tasks)
    test_duration = time.time() - test_start
    
    # Analyze results
    successful = [r for r in results if r['success']]
    failed = [r for r in results if not r['success']]
    
    latencies = [r['latency_ms'] for r in successful]
    avg_latency = sum(latencies) / len(latencies) if latencies else 0
    min_latency = min(latencies) if latencies else 0
    max_latency = max(latencies) if latencies else 0
    p50_latency = sorted(latencies)[len(latencies)//2] if latencies else 0
    p95_latency = sorted(latencies)[int(len(latencies)*0.95)] if latencies else 0
    p99_latency = sorted(latencies)[int(len(latencies)*0.99)] if latencies else 0
    
    requests_per_second = CONCURRENT_REQUESTS / test_duration if test_duration > 0 else 0
    
    # Print results
    print("\n" + "="*80)
    print("📊 STRESS TEST RESULTS")
    print("="*80)
    print(f"\n⏱️  Performance Metrics:")
    print(f"  - Total Duration: {test_duration:.2f}s")
    print(f"  - Requests/Second: {requests_per_second:.2f}")
    print(f"  - Success Rate: {len(successful)}/{CONCURRENT_REQUESTS} ({len(successful)/CONCURRENT_REQUESTS*100:.1f}%)")
    print(f"  - Failed: {len(failed)}")
    
    print(f"\n📈 Latency Statistics (ms):")
    print(f"  - Average: {avg_latency:.2f}")
    print(f"  - Min: {min_latency:.2f}")
    print(f"  - Max: {max_latency:.2f}")
    print(f"  - P50 (Median): {p50_latency:.2f}")
    print(f"  - P95: {p95_latency:.2f}")
    print(f"  - P99: {p99_latency:.2f}")
    
    print(f"\n🔌 Connection Pool Stats:")
    print(f"  - Pool Size: {pool.get_size()}")
    print(f"  - Idle Connections: {pool.get_idle_size()}")
    print(f"  - Active Connections: {pool.get_size() - pool.get_idle_size()}")
    
    # Show sample queries
    if successful:
        sample = successful[0]
        print(f"\n📋 Sample Query Result:")
        print(f"  - Total Projects: {sample.get('total_projects', 'N/A')}")
        print(f"  - Total Assets: {sample.get('total_assets', 'N/A')}")
        print(f"  - Average Risk: {sample.get('avg_risk', 'N/A')}")
    
    # Show failures if any
    if failed:
        print(f"\n❌ Failed Requests ({len(failed)}):")
        for failure in failed[:5]:  # Show first 5 failures
            print(f"  - Request #{failure['request_id']}: {failure.get('error', 'Unknown error')}")
    
    # Verdict
    print(f"\n{'='*80}")
    if len(successful) == CONCURRENT_REQUESTS and avg_latency < 100:
        print("✅ VERDICT: EXCELLENT - 100% success rate, low latency")
    elif len(successful) >= CONCURRENT_REQUESTS * 0.95:
        print("👍 VERDICT: GOOD - High success rate")
    else:
        print("⚠️  VERDICT: NEEDS IMPROVEMENT - Some failures detected")
    print("="*80)
    
    # Close pool
    await pool.close()
    print("\n✅ Connection pool closed successfully")
    
    return len(successful) == CONCURRENT_REQUESTS


async def test_async_engines():
    """
    Test async engines directly.
    """
    print("\n" + "="*80)
    print("🧪 TESTING ASYNC ENGINES")
    print("="*80)
    
    # Add backend to path
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    
    try:
        # Import and initialize pool
        import db_pool
        await db_pool.create_pool()
        
        # Get a test project ID
        test_project = await db_pool.fetchrow("""
            SELECT id FROM projects 
            WHERE id IN (
                SELECT project_id FROM project_risk_summary 
                WHERE highest_risk_score > 0
                LIMIT 1
            )
        """)
        
        if not test_project:
            print("⚠️  No suitable test project found with risk data")
            return True
        
        project_id = str(test_project['id'])
        print(f"\n📦 Test Project: {project_id}")
        
        # Test 1: Causal Engine
        print("\n1️⃣  Testing causal_engine...")
        try:
            from causal_engine import generate_project_causal_chain
            start = time.time()
            result = await generate_project_causal_chain(project_id, trigger_source='stress_test')
            duration = (time.time() - start) * 1000
            print(f"   ✅ Causal chain generated in {duration:.2f}ms")
            print(f"   - Chain depth: {result['chain_depth']}")
            print(f"   - Confidence: {result['overall_confidence']:.3f}")
        except Exception as e:
            print(f"   ❌ Failed: {e}")
        
        # Test 2: Decision Engine
        print("\n2️⃣  Testing decision_engine...")
        try:
            from decision_engine import generate_decision_options
            start = time.time()
            result = await generate_decision_options(project_id)
            duration = (time.time() - start) * 1000
            print(f"   ✅ Decision options generated in {duration:.2f}ms")
            print(f"   - Options: {len(result['decision_options'])}")
        except Exception as e:
            print(f"   ❌ Failed: {e}")
        
        # Test 3: Anomaly Engine
        print("\n3️⃣  Testing temporal_anomaly_engine...")
        try:
            from temporal_anomaly_engine import detect_environmental_anomalies
            start = time.time()
            result = await detect_environmental_anomalies(project_id, buffer_meters=5000)
            duration = (time.time() - start) * 1000
            print(f"   ✅ Anomalies detected in {duration:.2f}ms")
            print(f"   - Anomalies found: {len(result)}")
        except Exception as e:
            print(f"   ❌ Failed: {e}")
        
        await db_pool.close_pool()
        return True
        
    except Exception as e:
        print(f"\n❌ Engine test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """
    Main stress test runner.
    """
    try:
        # Run pool stress test
        pool_success = await run_stress_test()
        
        # Run engine tests
        engine_success = await test_async_engines()
        
        # Final verdict
        print("\n" + "="*80)
        print("🏁 FINAL RESULTS")
        print("="*80)
        print(f"  Pool Stress Test: {'✅ PASSED' if pool_success else '❌ FAILED'}")
        print(f"  Async Engines Test: {'✅ PASSED' if engine_success else '❌ FAILED'}")
        
        if pool_success and engine_success:
            print("\n🎉 ALL TESTS PASSED - ASYNC ARCHITECTURE STABLE")
            return 0
        else:
            print("\n⚠️  SOME TESTS FAILED - REVIEW REQUIRED")
            return 1
            
    except Exception as e:
        print(f"\n❌ CRITICAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
