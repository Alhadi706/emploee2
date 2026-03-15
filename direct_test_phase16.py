#!/usr/bin/env python3
"""Direct test of Phase 16 causal engine"""
import sys
sys.path.insert(0, '/home/alhadi/digital_employees/backend')

print("Testing Phase 16 directly...")

try:
    # Test environmental module
    print("\n1. Testing environmental_causal_extension module...")
    from environmental_causal_extension import (
        fetch_environmental_anomalies,
        calculate_environmental_confidence,
        generate_environmental_causal_nodes
    )
    print("✅ Environmental module imported successfully")
    
    # Test causal engine  
    print("\n2. Testing causal_engine module...")
    from causal_engine import generate_project_causal_chain
    print("✅ Causal engine imported successfully")
    
    # Test with a project that has risk summary
    print("\n3. Testing causal chain generation...")
    project_id = "ec2340ff-dc5b-499f-ada4-9e36329ff904"  # Project with risk summary
    
    try:
        result = generate_project_causal_chain(project_id, trigger_source='direct_test')
        
        print(f"✅ Generated causal chain successfully!")
        print(f"   Analysis ID: {result.get('analysis_id')}")
        print(f"   Chain Depth: {result.get('chain_depth')}")
        print(f"   Overall Confidence: {result.get('overall_confidence'):.3f}")
        
        env_signals = result.get('environmental_signals', [])
        env_conf = result.get('environmental_confidence')
        combined_conf = result.get('combined_causal_confidence')
        
        print(f"\n   Environmental Signals: {len(env_signals)} anomalies")
        if env_conf:
            print(f"   Environmental Confidence: {env_conf:.3f}")
        print(f"   Combined Confidence: {combined_conf:.3f}")
        
        if env_signals:
            print(f"\n   Sample Environmental Signal:")
            sample = env_signals[0]
            print(f"     - Type: {sample.get('anomaly_type')}")
            print(f"     - Severity: {sample.get('severity')}")
            print(f"     - Causal Impact: {sample.get('causal_impact')}")
        
        print("\n✅ PHASE 16 WORKING CORRECTLY!")
        sys.exit(0)
        
    except Exception as chain_error:
        print(f"❌ Causal chain generation failed: {chain_error}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
        
except Exception as e:
    print(f"❌ Module import failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
