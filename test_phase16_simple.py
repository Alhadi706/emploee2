#!/usr/bin/env python3
"""
Simple Phase 16 Test - No async/sync mixing
Tests the environmental causal chain generation using the connection pool
"""

import sys
import asyncio

# Setup path
sys.path.insert(0, '/home/alhadi/digital_employees/backend')

import db_pool
from causal_engine import generate_project_causal_chain

# Test project ID
project_id = 'ec2340ff-dc5b-499f-ada4-9e36329ff904'

print('🧪 Testing Phase 16 Causal Chain with Connection Pool...')
print(f'Project ID: {project_id}')
print('=' * 60)

# Initialize pool
print('\n1️⃣ Initializing connection pool...')
asyncio.run(db_pool.create_pool())
pool_stats = asyncio.run(db_pool.get_pool_stats())
print(f'   ✅ Pool created: {pool_stats["min_size"]}-{pool_stats["max_size"]} connections')

# Generate causal chain (synchronous)
try:
    print('\n2️⃣ Generating environmental causal chain...')
    result = generate_project_causal_chain(project_id)
    
    print(f'\n✅ Causal chain generated successfully!')
    print(f'Analysis ID: {result.get("analysis_id")}')
    print(f'Root Cause: {result.get("root_cause")}')
    print(f'Confidence: {result.get("confidence_score", 0):.3f}')
    
    # Environmental analysis
    env_analysis = result.get('environmental_analysis', {})
    has_env_signals = env_analysis.get('has_environmental_signals', False)
    env_confidence = env_analysis.get('environmental_confidence', 0.0)
    anomaly_count = env_analysis.get('anomaly_count', 0)
    
    print(f'\n🌍 Environmental Analysis:')
    print(f'   Environmental Signals: {has_env_signals}')
    print(f'   Environmental Confidence: {env_confidence:.3f}')
    print(f'   Anomaly Count: {anomaly_count}')
    
    if has_env_signals:
        severity_dist = env_analysis.get('severity_distribution', {})
        print(f'   Severity Distribution: {severity_dist}')
        primary_risks = env_analysis.get('primary_risks', [])
        print(f'   Primary Risks: {primary_risks[:3]}')
    
    # Show causal chain summary
    chain = result.get('causal_chain', [])
    print(f'\n📊 Causal Chain ({len(chain)} nodes):')
    for i, node in enumerate(chain[:5], 1):
        node_type = node.get('node_type', 'unknown')
        title = node.get('title', 'Unknown')
        print(f'   {i}. [{node_type}] {title}')
    if len(chain) > 5:
        print(f'   ... and {len(chain) - 5} more nodes')
    
    # Check pool health
    print('\n3️⃣ Checking pool health...')
    final_pool_stats = asyncio.run(db_pool.get_pool_stats())
    print(f'   Pool Size: {final_pool_stats["size"]}')
    print(f'   Free Connections: {final_pool_stats["free"]}')
    print(f'   Active Connections: {final_pool_stats["active"]}')
    
    print('\n' + '=' * 60)
    print('✅ Phase 16 test PASSED with connection pool!')
    print('=' * 60)
    
    exit_code = 0
    
except Exception as e:
    print(f'\n❌ Phase 16 test FAILED: {e}')
    import traceback
    traceback.print_exc()
    exit_code = 1

# Cleanup
print('\n4️⃣ Closing connection pool...')
asyncio.run(db_pool.close_pool())
print('   ✅ Pool closed')

sys.exit(exit_code)
