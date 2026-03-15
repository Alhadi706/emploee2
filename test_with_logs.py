#!/usr/bin/env python3
"""
Start server and check startup logs
"""
import subprocess
import time

# Kill existing servers
print("Killing existing servers...")
subprocess.run(["killall", "-9", "uvicorn", "python3.11"], stderr=subprocess.DEVNULL)
time.sleep(2)

# Start server and capture output
print("Starting server...")
proc = subprocess.Popen(
    ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"],
    cwd="/home/alhadi/digital_employees/backend",
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1
)

# Read first 100 lines
print("\n" + "="*60)
print("Server Startup Log:")
print("="*60)
for i in range(100):
    line = proc.stdout.readline()
    if not line:
        break
    print(line.rstrip())
    if "Application startup complete" in line:
        print("\n✅ Server started successfully")
        break

# Let it run for a bit
print("\n⏳ Waiting 5 seconds...")
time.sleep(5)

# Test endpoint
print("\n🧪 Testing Phase 16 endpoint...")
import requests
try:
    url = "http://localhost:8000/api/v1/environmental/projects/ec2340ff-dc5b-499f-ada4-9e36329ff904/environmental-causal-analysis"
    response = requests.get(url, timeout=30)
    print(f"📡 Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Status: {data.get('status')}")
        print(f"✅ Analysis ID: {str(data.get('analysis_id'))[:36]}")
        print(f"✅ Combined Conf: {data.get('combined_intelligence', {}).get('combined_confidence')}")
    else:
        print(f"⚠️  Error: {response.text[:200]}")
except Exception as e:
    print(f"❌ Request failed: {e}")

# Cleanup
print("\n🧹 Cleaning up...")
proc.kill()
subprocess.run(["killall", "-9", "uvicorn"], stderr=subprocess.DEVNULL)
