#!/usr/bin/env python3
"""Simple Phase 16 quick test"""
import requests
import json

API_BASE_URL = "http://localhost:8000"

print("Testing Phase 16 API endpoint...")

# Test with a sample project
url = f"{API_BASE_URL}/api/v1/environmental/projects/0e072ff9-9746-4fd6-9a6c-9ae1a2427011/environmental-causal-analysis?regenerate=true"

try:
    response = requests.get(url, timeout=20)
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print("\n✅ SUCCESS!")
        print(f"Project ID: {data.get('project_id')}")
        print(f"Status: {data.get('status')}")
        print(f"Analysis ID: {data.get('analysis_id')}")
        
        env_signals = data.get('environmental_signals', {})
        print(f"\nEnvironmental Signals: {env_signals.get('anomaly_count')} anomalies")
        print(f"Has Signals: {env_signals.get('has_signals')}")
        
        combined = data.get('combined_intelligence', {})
        print(f"\nCombined Confidence: {combined.get('combined_confidence')}")
        print(f"Formula: {combined.get('confidence_formula')}")
        
        print("\n✅ Phase 16 API working correctly!")
    else:
        print(f"\n❌ FAILED: {response.text[:500]}")
        
except Exception as e:
    print(f"\n❌ ERROR: {e}")
