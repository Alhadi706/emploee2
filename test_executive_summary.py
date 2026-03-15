#!/usr/bin/env python3
"""
Executive Summary Endpoint Test
================================
Purpose: Comprehensive test of Phase 11 Executive Summary API
Date: March 4, 2026
"""

import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:8000"
TEST_PROJECT_ID = "ec2340ff-dc5b-499f-ada4-9e36329ff904"
TEST_AUTHORITY_ID = "00000000-0000-0000-0000-000000000001"

def test_executive_summary():
    """Test the executive summary endpoint"""
    print("=" * 80)
    print("EXECUTIVE SUMMARY ENDPOINT TEST")
    print("=" * 80)
    print()
    
    # Test 1: API Health Check
    print("[1/2] Testing API Health...")
    try:
        health_response = requests.get(f"{BASE_URL}/health", timeout=5)
        if health_response.status_code == 200:
            print(f"  ✓ API Status: {health_response.status_code}")
            print(f"  ✓ Response: {health_response.json()}")
        else:
            print(f"  ✗ API Status: {health_response.status_code}")
            return False
    except Exception as e:
        print(f"  ✗ Health check failed: {e}")
        return False
    
    print()
    
    # Test 2: Executive Summary Endpoint
    print("[2/2] Testing Executive Summary Endpoint...")
    try:
        url = f"{BASE_URL}/api/v1/projects/{TEST_PROJECT_ID}/executive-summary"
        headers = {
            "X-Authority-ID": TEST_AUTHORITY_ID,
            "Content-Type": "application/json"
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        
        print(f"  Status Code: {response.status_code}")
        
        if response.status_code == 200:
            summary = response.json()
            
            print("\n  ✅ SUCCESS! Executive Summary Retrieved")
            print("  " + "-" * 76)
            
            # Basic Info
            print(f"  Project ID:         {summary['project_id']}")
            print(f"  Project Name:       {summary['project_name']}")
            print(f"  Status:             {summary['project_status']}")
            print(f"  Priority:           {summary['priority']}")
            print(f"  Overall Confidence: {summary['confidence']}")
            print()
            
            # Risk
            if summary['risk']['available']:
                print(f"  📊 Risk State:")
                print(f"     Score:    {summary['risk']['score']}")
                print(f"     Category: {summary['risk']['category']}")
                print()
            
            # Cause
            if summary['cause']['available']:
                print(f"  🔍 Root Cause:")
                print(f"     {summary['cause']['root_cause']}")
                print(f"     Impact: {summary['cause']['impact']}")
                print(f"     Chain Depth: {summary['cause']['chain_depth']}")
                print()
            
            # Simulation
            if summary['simulation']['available']:
                print(f"  🎯 Simulation:")
                print(f"     Risk Reduction: {summary['simulation']['risk_reduction']}%")
                print(f"     Estimated Cost: ${summary['simulation']['estimated_cost']:,.0f}")
                print(f"     Type: {summary['simulation']['simulation_type']}")
                print()
            
            # Narrative
            if summary['narrative']['available']:
                print(f"  📰 Narrative:")
                print(f"     Headline: {summary['narrative']['headline']}")
                print(f"     Summary: {summary['narrative']['situation_summary'][:80]}...")
                print()
            
            # Decisions
            if summary['decisions']:
                print(f"  💡 Decision Options ({len(summary['decisions'])}):")
                for i, decision in enumerate(summary['decisions'], 1):
                    print(f"     {i}. {decision['type']}", end="")
                    if decision.get('risk_reduction'):
                        print(f" → {decision['risk_reduction']:.1f}% reduction", end="")
                    if decision.get('estimated_cost'):
                        print(f" (${decision['estimated_cost']:,.0f})", end="")
                    print()
                print()
            
            # Data Completeness
            comp = summary['data_completeness']
            available = sum([
                comp['risk_available'],
                comp['causal_available'],
                comp['simulation_available'],
                comp['narrative_available']
            ])
            print(f"  📈 Data Completeness: {available}/4 modules available")
            print(f"     Decisions: {comp['decisions_count']}")
            
            print("  " + "-" * 76)
            
            # Full JSON (compact)
            print("\n  Full Response (compact):")
            print("  " + json.dumps(summary, indent=2)[:500] + "...")
            
            print("\n" + "=" * 80)
            print("✅ ALL TESTS PASSED - EXECUTIVE SUMMARY ENDPOINT IS OPERATIONAL")
            print("=" * 80)
            return True
            
        else:
            print(f"  ❌ FAILED with status {response.status_code}")
            print(f"  Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"  ❌ Test failed: {e}")
        return False

if __name__ == '__main__':
    success = test_executive_summary()
    exit(0 if success else 1)
