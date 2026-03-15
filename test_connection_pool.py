#!/usr/bin/env python3
"""
PostgreSQL Connection Pool Stress Test
Tests connection pool under concurrent load

Author: Digital Employees System
Date: March 4, 2026
"""

import asyncio
import time
import statistics
from typing import List
import sys
import os

# Add backend to path
sys.path.insert(0, '/home/alhadi/digital_employees/backend')

import db_pool


# ============================================================================
# Test Configuration
# ============================================================================

TEST_CONFIG = {
    'concurrent_requests': 100,
    'query_repetitions': 5,
    'timeout': 60,  # seconds
}


# ============================================================================
# Test Functions
# ============================================================================

async def simple_query():
    """Execute a simple query and measure time"""
    start_time = time.time()
    try:
        result = await db_pool.fetchval('SELECT 1')
        elapsed = (time.time() - start_time) * 1000  # ms
        return {'success': True, 'elapsed_ms': elapsed, 'result': result}
    except Exception as e:
        elapsed = (time.time() - start_time) * 1000
        return {'success': False, 'elapsed_ms': elapsed, 'error': str(e)}


async def complex_query():
    """Execute a more complex query"""
    start_time = time.time()
    try:
        query = """
        SELECT 
            COUNT(*) as total_projects,
            AVG(EXTRACT(EPOCH FROM (CURRENT_TIMESTAMP - created_at))) as avg_age_seconds
        FROM projects
        WHERE created_at IS NOT NULL
        """
        result = await db_pool.fetchrow(query)
        elapsed = (time.time() - start_time) * 1000
        return {'success': True, 'elapsed_ms': elapsed, 'result': dict(result) if result else None}
    except Exception as e:
        elapsed = (time.time() - start_time) * 1000
        return {'success': False, 'elapsed_ms': elapsed, 'error': str(e)}


async def concurrent_test(num_requests: int, query_func):
    """Run multiple queries concurrently"""
    tasks = [query_func() for _ in range(num_requests)]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # Process results
    successes = [r for r in results if isinstance(r, dict) and r.get('success')]
    failures = [r for r in results if isinstance(r, dict) and not r.get('success')]
    errors = [r for r in results if isinstance(r, Exception)]
    
    return successes, failures, errors


def print_statistics(name: str, successes: List[dict], failures: List[dict], errors: List, elapsed_total: float):
    """Print test statistics"""
    total = len(successes) + len(failures) + len(errors)
    success_rate = (len(successes) / total * 100) if total > 0 else 0
    
    print(f"\n{'='*60}")
    print(f"📊 {name} - Results")
    print(f"{'='*60}")
    print(f"✅ Successful: {len(successes)}/{total} ({success_rate:.1f}%)")
    print(f"❌ Failed: {len(failures)}")
    print(f"⚠️  Errors: {len(errors)}")
    print(f"⏱️  Total Time: {elapsed_total:.2f}s")
    
    if successes:
        latencies = [r['elapsed_ms'] for r in successes]
        print(f"\n📈 Latency Statistics (ms):")
        print(f"   Min: {min(latencies):.2f}")
        print(f"   Max: {max(latencies):.2f}")
        print(f"   Mean: {statistics.mean(latencies):.2f}")
        print(f"   Median: {statistics.median(latencies):.2f}")
        if len(latencies) > 1:
            print(f"   Std Dev: {statistics.stdev(latencies):.2f}")
    
    if failures:
        print(f"\n❌ Failure Reasons:")
        for i, f in enumerate(failures[:5], 1):  # Show first 5
            print(f"   {i}. {f.get('error', 'Unknown')[:80]}")
    
    if errors:
        print(f"\n⚠️  Exception Types:")
        error_types = {}
        for e in errors:
            error_type = type(e).__name__
            error_types[error_type] = error_types.get(error_type, 0) + 1
        for error_type, count in error_types.items():
            print(f"   {error_type}: {count}")


# ============================================================================
# Main Test Execution
# ============================================================================

async def run_stress_test():
    """Run comprehensive stress test"""
    print("\n" + "="*60)
    print("🧪 PostgreSQL Connection Pool Stress Test")
    print("="*60)
    
    # Initialize pool
    print("\n🔌 Initializing connection pool...")
    try:
        await db_pool.create_pool()
        print("✅ Pool created successfully")
    except Exception as e:
        print(f"❌ Failed to create pool: {e}")
        return
    
    # Get initial stats
    initial_stats = await db_pool.get_pool_stats()
    print(f"\n📊 Initial Pool Stats:")
    print(f"   Size: {initial_stats['size']}")
    print(f"   Free: {initial_stats['free']}")
    print(f"   Active: {initial_stats['active']}")
    print(f"   Min/Max: {initial_stats['min_size']}/{initial_stats['max_size']}")
    
    # Test 1: Simple queries
    print(f"\n{'='*60}")
    print(f"🔬 Test 1: {TEST_CONFIG['concurrent_requests']} Concurrent Simple Queries")
    print(f"{'='*60}")
    
    start_time = time.time()
    successes, failures, errors = await concurrent_test(
        TEST_CONFIG['concurrent_requests'],
        simple_query
    )
    elapsed = time.time() - start_time
    
    print_statistics("Simple Queries", successes, failures, errors, elapsed)
    
    # Check pool stats after test 1
    stats_after_1 = await db_pool.get_pool_stats()
    print(f"\n📊 Pool Stats After Test 1:")
    print(f"   Size: {stats_after_1['size']}")
    print(f"   Free: {stats_after_1['free']}")
    print(f"   Active: {stats_after_1['active']}")
    
    # Wait a bit
    print(f"\n⏳ Waiting 2 seconds...")
    await asyncio.sleep(2)
    
    # Test 2: Complex queries
    print(f"\n{'='*60}")
    print(f"🔬 Test 2: {TEST_CONFIG['concurrent_requests']} Concurrent Complex Queries")
    print(f"{'='*60}")
    
    start_time = time.time()
    successes, failures, errors = await concurrent_test(
        TEST_CONFIG['concurrent_requests'],
        complex_query
    )
    elapsed = time.time() - start_time
    
    print_statistics("Complex Queries", successes, failures, errors, elapsed)
    
    # Check pool stats after test 2
    stats_after_2 = await db_pool.get_pool_stats()
    print(f"\n📊 Pool Stats After Test 2:")
    print(f"   Size: {stats_after_2['size']}")
    print(f"   Free: {stats_after_2['free']}")
    print(f"   Active: {stats_after_2['active']}")
    
    # Test 3: Sustained load
    print(f"\n{'='*60}")
    print(f"🔬 Test 3: Sustained Load ({TEST_CONFIG['query_repetitions']} rounds)")
    print(f"{'='*60}")
    
    all_successes = []
    all_failures = []
    all_errors = []
    
    for round_num in range(1, TEST_CONFIG['query_repetitions'] + 1):
        print(f"\n  Round {round_num}/{TEST_CONFIG['query_repetitions']}...", end=" ")
        start_time = time.time()
        
        successes, failures, errors = await concurrent_test(50, simple_query)
        all_successes.extend(successes)
        all_failures.extend(failures)
        all_errors.extend(errors)
        
        elapsed = time.time() - start_time
        print(f"✅ {len(successes)}/50 ({elapsed:.2f}s)")
        
        await asyncio.sleep(0.5)  # Brief pause between rounds
    
    print_statistics("Sustained Load", all_successes, all_failures, all_errors, 
                     sum(r['elapsed_ms'] for r in all_successes) / 1000 if all_successes else 0)
    
    # Final pool stats
    final_stats = await db_pool.get_pool_stats()
    print(f"\n{'='*60}")
    print(f"📊 Final Pool Stats")
    print(f"{'='*60}")
    print(f"   Size: {final_stats['size']}")
    print(f"   Free: {final_stats['free']}")
    print(f"   Active: {final_stats['active']}")
    print(f"   Pool Status: {final_stats['status']}")
    
    # Database health check
    print(f"\n{'='*60}")
    print(f"🏥 Database Health Check")
    print(f"{'='*60}")
    
    health = await db_pool.get_database_health()
    print(f"   Healthy: {health['healthy']}")
    print(f"   Latency: {health.get('latency_ms', 'N/A')} ms")
    print(f"   Database: {health.get('database', 'N/A')}")
    
    # Cleanup
    print(f"\n🧹 Closing connection pool...")
    await db_pool.close_pool()
    print("✅ Pool closed")
    
    # Summary
    total_requests = len(all_successes) + len(all_failures) + len(all_errors)
    total_successes = len(all_successes)
    success_rate = (total_successes / total_requests * 100) if total_requests > 0 else 0
    
    print(f"\n{'='*60}")
    print(f"✅ Stress Test Complete")
    print(f"{'='*60}")
    print(f"Total Requests: {total_requests}")
    print(f"Success Rate: {success_rate:.1f}%")
    
    if success_rate >= 99:
        print(f"\n🎉 EXCELLENT: Pool handled load successfully!")
    elif success_rate >= 95:
        print(f"\n✅ GOOD: Pool performed well under load")
    elif success_rate >= 90:
        print(f"\n⚠️  WARNING: Some connection issues detected")
    else:
        print(f"\n❌ CRITICAL: Significant connection failures")
    
    print(f"{'='*60}\n")


# ============================================================================
# Entry Point
# ============================================================================

if __name__ == "__main__":
    try:
        asyncio.run(run_stress_test())
    except KeyboardInterrupt:
        print("\n\n⚠️  Test interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
