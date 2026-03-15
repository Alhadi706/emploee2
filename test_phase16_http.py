#!/usr/bin/env python3
"""
Phase 16 HTTP API Test
Test environmental causal analysis endpoint
"""

import subprocess
import time
import requests
import json

PROJECT_ID = "ec2340ff-dc5b-499f-ada4-9e36329ff904"

print("="*60)
print("🧪 Phase 16 HTTP API Test")
print("="*60)

# Kill existing servers
print("\n1️⃣ Cleaning up existing servers...")
subprocess.run(["killall", "-9", "uvicorn"], stderr=subprocess.DEVNULL)
subprocess.run(["killall", "-9", "python3.11"], stderr=subprocess.DEVNULL)
time.sleep(3)

# Start server
print("\n2️⃣ Starting FastAPI server...")
server_process = subprocess.Popen(
    ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"],
    cwd="/home/alhadi/digital_employees/backend",
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT
)

# Wait for server to start
print("⏳ Waiting 15 seconds for server to initialize...")
time.sleep(15)

# Test health endpoint
print("\n3️⃣ Testing server health...")
try:
    health_response = requests.get("http://localhost:8000/", timeout=5)
    print(f"✅ Server responding: {health_response.status_code}")
except Exception as e:
    print(f"❌ Server not responding: {e}")
    server_process.kill()
    exit(1)

# Test Phase 16 endpoint
print("\n4️⃣ Testing Phase 16 endpoint...")
url = f"http://localhost:8000/api/v1/environmental/projects/{PROJECT_ID}/environmental-causal-analysis"

try:
    response = requests.get(url, timeout=30)
    print(f"📡 Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print("\n" + "="*60)
        print("✅ PHASE 16 HTTP API TEST: SUCCESS")
        print("="*60)
        print(f"Status: {data.get('status')}")
        print(f"Analysis ID: {str(data.get('analysis_id', 'N/A'))[:36]}")
        print(f"Combined Confidence: {data.get('combined_intelligence', {}).get('combined_confidence')}")
        print(f"Asset Confidence: {data.get('asset_causal_chain', {}).get('overall_confidence')}")
        print(f"Environmental Signals: {data.get('environmental_signals', {}).get('anomaly_count', 0)}")
        print(f"Chain Depth: {data.get('asset_causal_chain', {}).get('chain_depth')}")
        print("=" * 60)
        print(f"\n📄 Full response summary:")
        print(json.dumps(data, indent=2)[:1000] + "...")
    else:
        print(f"\n⚠️ Error response:")
        print(response.text[:500])
        
except Exception as e:
    print(f"❌ Request failed: {e}")

# Cleanup
print("\n5️⃣ Cleaning up...")
server_process.kill()
subprocess.run(["killall", "-9", "uvicorn"], stderr=subprocess.DEVNULL)
print("✅ Test complete")
