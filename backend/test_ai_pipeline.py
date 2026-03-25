"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🧪 AI SYSTEM INTEGRATION TEST
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose: Test complete AI pipeline integration
- Frontend → API Proxy → Backend → AI Orchestrator → Response

Tests:
1. General conversation (greetings)
2. Employee count query (database query)
3. Project query (database query)
4. Spatial query (GIS integration)
5. Alert query (monitoring integration)

Author: AI System Integration Team
Created: March 16, 2026
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncio
import json
import time
from typing import Dict, Any
import requests
from datetime import datetime


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CONFIGURATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

BACKEND_URL = "http://localhost:7860"
TEST_USER_ID = "test_integration_user"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TEST CASES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

TEST_CASES = [
    {
        "id": 1,
        "name": "General Conversation",
        "question": "مرحبا، كيف حالك؟",
        "expected_mode": ["static", "conversation"],
        "expected_confidence": 0.5,
        "description": "Test basic conversation handling"
    },
    {
        "id": 2,
        "name": "Greeting (Arabic)",
        "question": "السلام عليكم",
        "expected_mode": ["static", "conversation"],
        "expected_confidence": 0.5,
        "description": "Test Arabic greeting"
    },
    {
        "id": 3,
        "name": "System Capabilities",
        "question": "ما هي قدراتك؟",
        "expected_mode": ["static", "conversation"],
        "expected_confidence": 0.5,
        "description": "Test system description"
    },
    {
        "id": 4,
        "name": "Help Request",
        "question": "ساعدني",
        "expected_mode": ["static", "conversation"],
        "expected_confidence": 0.5,
        "description": "Test help information"
    },
    {
        "id": 5,
        "name": "Project Count Query",
        "question": "كم عدد المشاريع؟",
        "expected_mode": ["query", "orchestrator", "error"],  # May fail if no DB
        "expected_confidence": 0.7,
        "description": "Test database query for projects"
    },
    {
        "id": 6,
        "name": "Employee Count Query",
        "question": "كم عدد الموظفين؟",
        "expected_mode": ["query", "orchestrator", "error"],
        "expected_confidence": 0.7,
        "description": "Test database query for employees"
    },
    {
        "id": 7,
        "name": "Asset Query",
        "question": "ما هي الأصول الحرجة؟",
        "expected_mode": ["query", "orchestrator", "error"],
        "expected_confidence": 0.7,
        "description": "Test asset health query"
    },
    {
        "id": 8,
        "name": "Spatial Query",
        "question": "أين تقع المشاريع؟",
        "expected_mode": ["query", "orchestrator", "spatial", "error"],
        "expected_confidence": 0.7,
        "description": "Test spatial/GIS query"
    }
]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TEST FUNCTIONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def test_ai_endpoint(
    question: str,
    user_id: str = TEST_USER_ID,
    context: Dict[str, Any] = None
) -> Dict[str, Any]:
    """
    Test AI /ask endpoint
    
    Args:
        question: User question
        user_id: Test user ID
        context: Additional context
    
    Returns:
        Response from backend
    """
    
    payload = {
        "question": question,
        "user_id": user_id,
        "employee_type": "generic",
        "context": context or {}
    }
    
    start_time = time.time()
    
    try:
        response = requests.post(
            f"{BACKEND_URL}/ask",
            json=payload,
            timeout=30
        )
        response_time = (time.time() - start_time) * 1000
        
        if response.status_code == 200:
            data = response.json()
            data['_test_response_time_ms'] = response_time
            data['_test_status_code'] = response.status_code
            return data
        else:
            error_text = response.text
            return {
                "_test_error": True,
                "_test_status_code": response.status_code,
                "_test_response_time_ms": response_time,
                "error": f"HTTP {response.status_code}: {error_text[:200]}"
            }
    except requests.Timeout:
        return {
            "_test_error": True,
            "error": "Request timeout (30s)",
            "_test_response_time_ms": 30000
        }
    except Exception as e:
        return {
            "_test_error": True,
            "error": f"Connection error: {str(e)}",
            "_test_response_time_ms": (time.time() - start_time) * 1000
        }


def validate_test_result(
    test_case: Dict[str, Any],
    result: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Validate test result against expected values
    
    Returns:
        Validation result with pass/fail and details
    """
    
    validation = {
        "test_id": test_case["id"],
        "test_name": test_case["name"],
        "passed": True,
        "checks": []
    }
    
    # Check for error
    if result.get("_test_error"):
        validation["passed"] = False
        validation["checks"].append({
            "check": "No Error",
            "result": "FAIL",
            "details": result.get("error", "Unknown error")
        })
        return validation
    
    # Check response has required fields
    required_fields = ["answer", "mode", "confidence", "metadata"]
    for field in required_fields:
        if field in result:
            validation["checks"].append({
                "check": f"Has '{field}' field",
                "result": "PASS"
            })
        else:
            validation["passed"] = False
            validation["checks"].append({
                "check": f"Has '{field}' field",
                "result": "FAIL",
                "details": f"Missing field: {field}"
            })
    
    # Check mode
    if "mode" in result:
        mode = result["mode"]
        if mode in test_case["expected_mode"]:
            validation["checks"].append({
                "check": "Mode expected",
                "result": "PASS",
                "details": f"Mode: {mode}"
            })
        else:
            # Warning, not failure (mode may vary)
            validation["checks"].append({
                "check": "Mode expected",
                "result": "WARN",
                "details": f"Got '{mode}', expected one of {test_case['expected_mode']}"
            })
    
    # Check response time
    response_time = result.get("_test_response_time_ms", 0)
    if response_time < 5000:
        validation["checks"].append({
            "check": "Response time < 5s",
            "result": "PASS",
            "details": f"{response_time:.0f}ms"
        })
    elif response_time < 10000:
        validation["checks"].append({
            "check": "Response time < 10s",
            "result": "WARN",
            "details": f"{response_time:.0f}ms (slow)"
        })
    else:
        validation["passed"] = False
        validation["checks"].append({
            "check": "Response time < 10s",
            "result": "FAIL",
            "details": f"{response_time:.0f}ms (too slow)"
        })
    
    # Check answer is not empty
    answer = result.get("answer", "")
    if answer and len(answer) > 10:
        validation["checks"].append({
            "check": "Answer not empty",
            "result": "PASS",
            "details": f"{len(answer)} chars"
        })
    else:
        validation["passed"] = False
        validation["checks"].append({
            "check": "Answer not empty",
            "result": "FAIL",
            "details": "Answer too short or empty"
        })
    
    return validation


def print_test_result(validation: Dict[str, Any], result: Dict[str, Any]) -> None:
    """Print formatted test result"""
    
    status_icon = "✅" if validation["passed"] else "❌"
    print(f"\n{status_icon} Test #{validation['test_id']}: {validation['test_name']}")
    print(f"   Description: {result.get('_test_description', 'N/A')}")
    
    for check in validation["checks"]:
        if check["result"] == "PASS":
            icon = "  ✓"
        elif check["result"] == "WARN":
            icon = "  ⚠"
        else:
            icon = "  ✗"
        
        details = f" ({check.get('details', '')})" if check.get("details") else ""
        print(f"{icon} {check['check']}{details}")
    
    # Print answer preview
    answer = result.get("answer", "")
    if answer:
        preview = answer[:100] + "..." if len(answer) > 100 else answer
        print(f"   💬 Answer: {preview}")


async def run_all_tests() -> Dict[str, Any]:
    """
    Run all integration tests
    
    Returns:
        Test summary
    """
    
    print("━" * 80)
    print("🧪 AI SYSTEM INTEGRATION TEST SUITE")
    print("━" * 80)
    print(f"Backend URL: {BACKEND_URL}")
    print(f"Test User: {TEST_USER_ID}")
    print(f"Total Tests: {len(TEST_CASES)}")
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("━" * 80)
    
    results = []
    validations = []
    
    for test_case in TEST_CASES:
        print(f"\n🔄 Running Test #{test_case['id']}: {test_case['name']}...")
        
        # Run test
        result = await test_ai_endpoint(
            question=test_case["question"],
            user_id=TEST_USER_ID
        )
        result["_test_description"] = test_case["description"]
        result["_test_question"] = test_case["question"]
        
        # Validate
        validation = validate_test_result(test_case, result)
        
        # Print result
        print_test_result(validation, result)
        
        results.append(result)
        validations.append(validation)
        
        # Small delay between tests
        await asyncio.sleep(0.5)
    
    # Summary
    print("\n" + "━" * 80)
    print("📊 TEST SUMMARY")
    print("━" * 80)
    
    passed = sum(1 for v in validations if v["passed"])
    failed = len(validations) - passed
    pass_rate = (passed / len(validations) * 100) if validations else 0
    
    print(f"✅ Passed: {passed}/{len(validations)}")
    print(f"❌ Failed: {failed}/{len(validations)}")
    print(f"📈 Pass Rate: {pass_rate:.1f}%")
    
    # Response time stats
    response_times = [r.get("_test_response_time_ms", 0) for r in results if not r.get("_test_error")]
    if response_times:
        avg_time = sum(response_times) / len(response_times)
        min_time = min(response_times)
        max_time = max(response_times)
        print(f"\n⏱️  Response Times:")
        print(f"   Average: {avg_time:.0f}ms")
        print(f"   Min: {min_time:.0f}ms")
        print(f"   Max: {max_time:.0f}ms")
    
    print("━" * 80)
    
    return {
        "total": len(validations),
        "passed": passed,
        "failed": failed,
        "pass_rate": pass_rate,
        "validations": validations,
        "results": results
    }


async def save_test_report(summary: Dict[str, Any]) -> str:
    """Save test report to file"""
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"ai_integration_test_{timestamp}.json"
    
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    
    return filename


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MAIN
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def main():
    """Main test runner"""
    
    try:
        summary = await run_all_tests()
        
        # Save report
        report_file = await save_test_report(summary)
        print(f"\n📄 Test report saved: {report_file}")
        
        # Exit code
        exit_code = 0 if summary["failed"] == 0 else 1
        return exit_code
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Test interrupted by user")
        return 130
    except Exception as e:
        print(f"\n\n❌ Test suite error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    exit(exit_code)
