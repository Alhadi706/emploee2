#!/usr/bin/env python3
"""
Test causal_engine directly while server is running
"""
import sys
sys.path.insert(0, '/home/alhadi/digital_employees/backend')

from causal_engine import generate_project_causal_chain

PROJECT_ID = "ec2340ff-dc5b-499f-ada4-9e36329ff904"

print("Testing causal_engine directly...")
print("="*60)

try:
    result = generate_project_causal_chain(PROJECT_ID, trigger_source='direct_module_test')
    print("✅ Causal chain generated successfully!")
    print(f"Analysis ID: {result.get('analysis_id')}")
    print(f"Chain Depth: {result.get('chain_depth')}")
    print(f"Overall Confidence: {result.get('overall_confidence')}")
    print(f"Environmental Signals: {len(result.get('environmental_signals', []))}")
    print(f"Combined Confidence: {result.get('combined_causal_confidence')}")
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
