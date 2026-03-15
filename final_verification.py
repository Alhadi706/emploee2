#!/usr/bin/env python3
"""
Final verification test for Workflow Action Engine
Tests the API endpoint and prints results
"""

import requests
import json
import sys

print("\n" + "="*80)
print("WORKFLOW ACTION ENGINE - FINAL VERIFICATION TEST")
print("="*80 + "\n")

# Test 1: Health Check
print("[1/2] Testing API Health...")
try:
    response = requests.get("http://localhost:8000/health", timeout=5)
    print(f"  ✓ API Status: {response.status_code}")
    print(f"  ✓ Response: {response.json()}")
except Exception as e:
    print(f"  ❌ Health check failed: {e}")
    sys.exit(1)

print()

# Test 2: Trigger Workflow Action
print("[2/2] Testing Workflow Action Trigger...")
project_id = "ec2340ff-dc5b-499f-ada4-9e36329ff904"
authority_id = "00000000-0000-0000-0000-000000000001"
decision_id = "afa2e7ae-184b-4714-be48-d50cccfa928d"

url = f"http://localhost:8000/api/v1/projects/{project_id}/start-action"
headers = {
    "X-Authority-ID": authority_id,
    "Content-Type": "application/json"
}
data = {
    "decision_id": decision_id,
    "initiated_by": "python_verification_test"
}

try:
    response = requests.post(url, headers=headers, json=data, timeout=10)
    print(f"  Status Code: {response.status_code}")
    print(f"  Response Headers: {dict(response.headers)}")
    print()
    
    if response.status_code == 200:
        result = response.json()
        print("  ✅ SUCCESS! Workflow Action Triggered")
        print("  " + "-"*76)
        print(f"  Action ID:          {result.get('action_id', 'N/A')}")
        print(f"  Project ID:         {result.get('project_id', 'N/A')}")
        print(f"  Decision ID:        {result.get('decision_id', 'N/A')}")
        print(f"  Workflow Instance:  {result.get('workflow_instance_id', 'N/A')}")
        print(f"  Action Type:        {result.get('action_type', 'N/A')}")
        print(f"  Action Status:      {result.get('action_status', 'N/A')}")
        print(f"  Workflow Template:  {result.get('workflow_template', 'N/A')}")
        print(f"  Created At:         {result.get('created_at', 'N/A')}")
        print("  " + "-"*76)
    else:
        print(f"  ❌ FAILED with status {response.status_code}")
        print(f"  Response: {response.text}")
        sys.exit(1)
        
except requests.exceptions.Timeout:
    print("  ❌ Request timed out")
    sys.exit(1)
except Exception as e:
    print(f"  ❌ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "="*80)
print("✅ ALL TESTS PASSED - WORKFLOW ACTION ENGINE IS OPERATIONAL")
print("="*80 + "\n")
