"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Phase 13D — Fallback Elimination & Response Standardization
Validation Test Suite

Coverage:
  A — Response contract module (make_success_response / make_error_response)
  B — ErrorCode enum completeness
  C — ai_model_router: _fallback_response raises LLMUnavailableError
  D — ai_assistant_api: AssistantResponse has error field, response is Optional
  E — ai_router: AskResponse has error field, answer is Optional
  F — hybrid_ai_router: AIResponse error is Dict not str
  G — assistant_router: _generate_assistant_response is disabled (raises RuntimeError)
  H — HTTP paths: upload failure, grounded empty, backend error
  I — Frontend fallback text NOT present in backend responses
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncio
import ast
import sys
import os
import importlib
import inspect
import pytest

sys.path.insert(0, '/home/alhadi/digital_employees/backend')

API_URL  = "http://127.0.0.1:7860"
TENANT   = "demo_tenant"
DB_DSN   = "postgresql://digital:DigitalPass2026!@127.0.0.1:5433/digital_employees"

PASS = "✅"
FAIL = "❌"

results = []

def record(name, passed, detail=""):
    symbol = PASS if passed else FAIL
    print(f"  {symbol} {name}" + (f" — {detail}" if detail else ""))
    results.append(passed)
    return passed


# ════════════════════════════════════════════════════════════
# SECTION A — Response contract module
# ════════════════════════════════════════════════════════════

print("\n── Section A: Response Contract Module ───────────────────")

def test_a01_import():
    from ai_orchestrator.response_contract import (
        make_success_response, make_error_response, make_no_data_response,
        extract_brain_response, ErrorCode,
    )
    record("A01 response_contract imports OK", True)

def test_a02_success_response_structure():
    from ai_orchestrator.response_contract import make_success_response
    r = make_success_response("اختبار", confidence=0.9, grounded=True)
    ok = (r["response"] == "اختبار"
          and r["error"] is None
          and r["grounded"] is True
          and isinstance(r["metadata"], dict))
    record("A02 make_success_response structure", ok)

def test_a03_error_response_structure():
    from ai_orchestrator.response_contract import make_error_response, ErrorCode
    r = make_error_response(ErrorCode.SYSTEM_ERROR, "test failure")
    ok = (r["response"] is None
          and isinstance(r["error"], dict)
          and r["error"]["code"] == "system_error"
          and r["error"]["message"] == "test failure"
          and r["grounded"] is False)
    record("A03 make_error_response structure", ok)

def test_a04_no_data_response():
    from ai_orchestrator.response_contract import make_no_data_response, ErrorCode
    r = make_no_data_response("assets in project 99", project_id="99", tenant_id="t1")
    ok = (r["error"]["code"] == ErrorCode.NO_DATA.value
          and r["grounded"] is True
          and r["response"] is None
          and r["confidence"] == 1.0)
    record("A04 make_no_data_response", ok)

def test_a05_extract_brain_response_with_text():
    from ai_orchestrator.response_contract import extract_brain_response
    r = extract_brain_response({"response": "  hello  ", "answer": "ignored"})
    ok = r == "hello"
    record("A05 extract_brain_response strips whitespace", ok)

def test_a06_extract_brain_response_empty():
    from ai_orchestrator.response_contract import extract_brain_response
    r = extract_brain_response({"response": "   "})
    ok = r is None
    record("A06 extract_brain_response returns None on blank", ok)

def test_a07_extract_brain_response_missing():
    from ai_orchestrator.response_contract import extract_brain_response
    r = extract_brain_response({"metadata": {}})
    ok = r is None
    record("A07 extract_brain_response returns None on missing key", ok)

def test_a08_error_code_enum_has_key_codes():
    from ai_orchestrator.response_contract import ErrorCode
    required = {"llm_unavailable", "no_data", "system_error", "tenant_missing",
                "unsupported_query", "persistence_failure", "legacy_disabled"}
    have = {e.value for e in ErrorCode}
    missing = required - have
    record("A08 ErrorCode enum has all required codes", not missing, str(missing) if missing else "")

for fn in [test_a01_import, test_a02_success_response_structure, test_a03_error_response_structure,
           test_a04_no_data_response, test_a05_extract_brain_response_with_text,
           test_a06_extract_brain_response_empty, test_a07_extract_brain_response_missing,
           test_a08_error_code_enum_has_key_codes]:
    try:
        fn()
    except Exception as e:
        record(fn.__name__, False, str(e))


# ════════════════════════════════════════════════════════════
# SECTION B — ai_model_router: LLMUnavailableError
# ════════════════════════════════════════════════════════════

print("\n── Section B: ai_model_router ─────────────────────────────")

def test_b01_llm_unavailable_error_class_exists():
    from ai_model_router import LLMUnavailableError
    record("B01 LLMUnavailableError class exists", True)

def test_b02_fallback_response_raises():
    from ai_model_router import AIModelRouter, LLMUnavailableError, TaskType
    router = AIModelRouter()
    raised = False
    try:
        router._fallback_response("test", TaskType.NATURAL_LANGUAGE)
    except LLMUnavailableError:
        raised = True
    record("B02 _fallback_response raises LLMUnavailableError", raised)

def test_b03_fallback_response_no_arabic_text():
    """_fallback_response must NOT return any hardcoded Arabic string."""
    src = open('/home/alhadi/digital_employees/backend/ai_model_router.py').read()
    # Check the old hardcoded strings are gone
    forbidden = ["عذراً، لا يمكنني معالجة", "يرجى المحاولة لاحقاً", "المساعد الذكي غير متاح"]
    found = [s for s in forbidden if s in src]
    record("B03 hardcoded Arabic fallback strings removed from ai_model_router", not found,
           str(found) if found else "")

for fn in [test_b01_llm_unavailable_error_class_exists, test_b02_fallback_response_raises,
           test_b03_fallback_response_no_arabic_text]:
    try:
        fn()
    except Exception as e:
        record(fn.__name__, False, str(e))


# ════════════════════════════════════════════════════════════
# SECTION C — AssistantResponse model (ai_assistant_api.py)
# ════════════════════════════════════════════════════════════

print("\n── Section C: ai_assistant_api.py ─────────────────────────")

def test_c01_response_is_optional():
    from routers.ai_assistant_api import AssistantResponse
    import inspect, typing
    hints = typing.get_type_hints(AssistantResponse)
    # response should be Optional (i.e. allow None)
    r = AssistantResponse(response=None, model_used="test", latency_ms=0)
    record("C01 AssistantResponse.response accepts None", r.response is None)

def test_c02_error_field_exists():
    from routers.ai_assistant_api import AssistantResponse
    r = AssistantResponse(
        response=None,
        model_used="test",
        latency_ms=0,
        error={"code": "system_error", "message": "test", "details": None},
    )
    record("C02 AssistantResponse has error field", r.error is not None and r.error["code"] == "system_error")

def test_c03_hardcoded_fallback_gone():
    src = open('/home/alhadi/digital_employees/backend/routers/ai_assistant_api.py').read()
    forbidden = ["تم معالجة الطلب بنجاح", "عذراً،", "يرجى المحاولة"]
    found = [s for s in forbidden if s in src]
    record("C03 hardcoded Arabic fallback removed from ai_assistant_api", not found,
           str(found) if found else "")

for fn in [test_c01_response_is_optional, test_c02_error_field_exists, test_c03_hardcoded_fallback_gone]:
    try:
        fn()
    except Exception as e:
        record(fn.__name__, False, str(e))


# ════════════════════════════════════════════════════════════
# SECTION D — AskResponse model (ai_router.py)
# ════════════════════════════════════════════════════════════

print("\n── Section D: ai_router.py ────────────────────────────────")

def test_d01_ask_response_answer_optional():
    from routers.ai_router import AskResponse
    r = AskResponse(answer=None)
    record("D01 AskResponse.answer accepts None", r.answer is None)

def test_d02_ask_response_error_field():
    from routers.ai_router import AskResponse
    r = AskResponse(
        answer=None,
        error={"code": "llm_empty_output", "message": "no text", "details": None},
    )
    record("D02 AskResponse has error field with dict value", isinstance(r.error, dict) and r.error["code"] == "llm_empty_output")

def test_d03_hardcoded_fallback_gone():
    src = open('/home/alhadi/digital_employees/backend/routers/ai_router.py').read()
    forbidden = ["عذراً، لم أتمكن من معالجة السؤال"]
    found = [s for s in forbidden if s in src]
    record("D03 hardcoded Arabic fallback removed from ai_router", not found, str(found) if found else "")

for fn in [test_d01_ask_response_answer_optional, test_d02_ask_response_error_field, test_d03_hardcoded_fallback_gone]:
    try:
        fn()
    except Exception as e:
        record(fn.__name__, False, str(e))


# ════════════════════════════════════════════════════════════
# SECTION E — AIResponse model (hybrid_ai_router.py)
# ════════════════════════════════════════════════════════════

print("\n── Section E: hybrid_ai_router.py ─────────────────────────")

def test_e01_error_is_dict():
    from routers.hybrid_ai_router import AIResponse
    r = AIResponse(
        success=False,
        error={"code": "system_error", "message": "test", "details": None},
    )
    record("E01 AIResponse.error accepts dict", isinstance(r.error, dict))

def test_e02_error_not_str():
    from routers.hybrid_ai_router import AIResponse
    import pydantic
    rejected = False
    try:
        r = AIResponse(success=False, error="raw string")  # should fail or coerce
        # If pydantic v2 coerces string to dict it would fail — just check field type
        rejected = not isinstance(r.error, str)
    except Exception:
        rejected = True
    record("E02 AIResponse.error rejects/coerces raw string", rejected)

def test_e03_hardcoded_fallback_gone():
    src = open('/home/alhadi/digital_employees/backend/routers/hybrid_ai_router.py').read()
    forbidden = ["تعذّر معالجة الطلب", "عذراً،"]
    found = [s for s in forbidden if s in src]
    record("E03 hardcoded Arabic fallback removed from hybrid_ai_router", not found, str(found) if found else "")

for fn in [test_e01_error_is_dict, test_e02_error_not_str, test_e03_hardcoded_fallback_gone]:
    try:
        fn()
    except Exception as e:
        record(fn.__name__, False, str(e))


# ════════════════════════════════════════════════════════════
# SECTION F — assistant_router: legacy function disabled
# ════════════════════════════════════════════════════════════

print("\n── Section F: assistant_router.py ─────────────────────────")

def test_f01_generate_assistant_response_raises():
    from routers.assistant_router import _generate_assistant_response
    raised = False
    try:
        _generate_assistant_response("hello", {})
    except RuntimeError as e:
        raised = "Phase 13D" in str(e)
    record("F01 _generate_assistant_response raises RuntimeError (Phase 13D)", raised)

def test_f02_no_canned_english_in_router():
    """Check that canned replies are not in executable code (comments are OK)."""
    src = open('/home/alhadi/digital_employees/backend/routers/assistant_router.py').read()
    # Parse only statement nodes — comments don't count
    tree = ast.parse(src)
    code_strings = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            code_strings.add(node.value)
    forbidden = [
        "Hello! I'm your digital assistant",
        "I can help you create a new project",
        "I can help you ingest data",
        "I'm your digital assistant for managing",
    ]
    found = [s for s in forbidden if any(s in cs for cs in code_strings)]
    record("F02 canned English chatbot replies removed from assistant_router (live code only)", not found, str(found) if found else "")

for fn in [test_f01_generate_assistant_response_raises, test_f02_no_canned_english_in_router]:
    try:
        fn()
    except Exception as e:
        record(fn.__name__, False, str(e))


# ════════════════════════════════════════════════════════════
# SECTION G — HTTP path validation (live backend)
# ════════════════════════════════════════════════════════════

print("\n── Section G: HTTP Paths (live) ───────────────────────────")

try:
    import httpx
    HTTP_AVAILABLE = True
except ImportError:
    HTTP_AVAILABLE = False
    print("  ⚠ httpx not available — skipping HTTP tests")

async def _http_tests():
    async with httpx.AsyncClient(timeout=15.0) as client:

        # G01: /ask — missing tenant → structured 400
        res = await client.post(f"{API_URL}/ask",
            json={"question": "test", "user_id": "test"},
            headers={"Content-Type": "application/json"})
        ok = (res.status_code == 400)
        record("G01 /ask without X-Tenant-ID → 400", ok, f"got {res.status_code}")

        # G02: /api/v1/ask — missing tenant → structured error (middleware may return 400 or 404)
        res = await client.post(f"{API_URL}/api/v1/ask",
            json={"question": "test"},
            headers={"Content-Type": "application/json"})
        ok = res.status_code in (400, 404)  # middleware rejects unknown tenant
        body2 = {}
        try:
            body2 = res.json()
        except Exception:
            pass
        # Must NOT be HTML or unstructured — must be JSON
        is_json = isinstance(body2, dict)
        record("G02 /api/v1/ask without X-Tenant-ID → structured error (4xx)", ok and is_json, f"got {res.status_code}")

        # G03: /api/v1/ai/ask — missing tenant → structured error
        res = await client.post(f"{API_URL}/api/v1/ai/ask",
            json={"question": "test", "user_id": "test"},
            headers={"Content-Type": "application/json"})
        ok = res.status_code in (400, 404)  # middleware rejects unknown tenant
        body3 = {}
        try:
            body3 = res.json()
        except Exception:
            pass
        is_json3 = isinstance(body3, dict)
        record("G03 /api/v1/ai/ask without X-Tenant-ID → structured error (4xx)", ok and is_json3, f"got {res.status_code}")

        # G04: /ask with tenant — response is structured (has 'answer' or 'error' key)
        res = await client.post(f"{API_URL}/ask",
            json={"question": "كم عدد المشاريع؟", "user_id": "test"},
            headers={"Content-Type": "application/json", "X-Tenant-ID": TENANT})
        ok = res.status_code in (200, 422)
        body = {}
        try:
            body = res.json()
        except Exception:
            pass
        # Structured: must have 'answer' or 'error' key — not raw text
        has_struct = isinstance(body, dict) and ("answer" in body or "error" in body)
        # Must NOT contain hardcoded Arabic fallback as the 'answer' value
        ans = body.get("answer", "") or ""
        forbidden_answers = ["عذراً، لم أتمكن", "يرجى المحاولة", "حدثت مشكلة"]
        leaked = [s for s in forbidden_answers if s in ans]
        record("G04 /ask with tenant → structured key (answer|error) + no hardcoded fallback",
               ok and has_struct and not leaked,
               f"status={res.status_code} struct={has_struct} leaked={leaked}")

        # G05: /api/v1/ask with tenant
        res = await client.post(f"{API_URL}/api/v1/ask",
            json={"question": "كم عدد المشاريع؟"},
            headers={"Content-Type": "application/json", "X-Tenant-ID": TENANT})
        ok = res.status_code in (200, 422, 500)
        body = {}
        try:
            body = res.json()
        except Exception:
            pass
        # Check response field (can be null on error, but not an exact hardcoded template string)
        resp_val = body.get("response") if isinstance(body, dict) else None
        # Check EXACT hardcoded template strings that were removed in Phase 13D
        # NOTE: LLM-generated prose may legitimately contain Arabic words — only flag exact old templates
        forbidden_responses = [
            "تم معالجة الطلب بنجاح.",   # removed from ai_assistant_api.py
            "عذراً، لم أتمكن من معالجة السؤال",  # removed from ai_router.py
            "تعذّر معالجة الطلب",        # removed from hybrid_ai_router.py
        ]
        leaked = [s for s in forbidden_responses if resp_val and s in str(resp_val)]
        record("G05 /api/v1/ask → no hardcoded legacy template in response", ok and not leaked,
               f"status={res.status_code} leaked={leaked}")

        # G06: /api/v1/ai/stream → 410 GONE (disabled)
        res = await client.post(f"{API_URL}/api/v1/ai/stream",
            json={"question": "test", "user_id": "test"},
            headers={"Content-Type": "application/json", "X-Tenant-ID": TENANT})
        ok = res.status_code == 410
        record("G06 /api/v1/ai/stream → 410 GONE (correctly disabled)", ok, f"got {res.status_code}")

        # G07: /api/v1/ai/ask with tenant → response has 'response' field (grounded contract)
        res = await client.post(f"{API_URL}/api/v1/ai/ask",
            json={"question": "كم عدد المشاريع في النظام؟", "user_id": "test"},
            headers={"Content-Type": "application/json", "X-Tenant-ID": TENANT})
        ok = res.status_code in (200, 422, 500)
        body7 = {}
        try:
            body7 = res.json()
        except Exception:
            pass
        # Structured: must have 'response' or 'error' key
        has_struct7 = isinstance(body7, dict) and ("response" in body7 or "error" in body7)
        # Must NOT leak hardcoded Arabic fallback
        resp7 = body7.get("response", "") or ""
        leaked7 = [s for s in ["عذراً", "تعذّر معالجة الطلب"] if s in str(resp7)]
        record("G07 /api/v1/ai/ask with tenant → structured response, no hardcoded fallback",
               ok and has_struct7 and not leaked7,
               f"status={res.status_code} struct={has_struct7} leaked={leaked7}")

if HTTP_AVAILABLE:
    try:
        asyncio.run(_http_tests())
    except Exception as e:
        record("G_HTTP_TESTS", False, str(e))


# ════════════════════════════════════════════════════════════
# SECTION H — Frontend fallback text audit
# ════════════════════════════════════════════════════════════

print("\n── Section H: Frontend Fallback Audit ─────────────────────")

FE_FILES = [
    "/home/alhadi/digital-dashboard/app/dashboard/gis-sovereignty/engineering-workspace/components/CognitiveSidebar.tsx",
    "/home/alhadi/digital-dashboard/app/dashboard/ai-assistant/page.tsx",
    "/home/alhadi/digital_employees/frontend/app/dashboard/ai-assistant/page.tsx",
]

FORBIDDEN_FE = [
    "عذراً، حدث خطأ في الاتصال",
    "تعذّر تنفيذ الأمر. تحقق من الاتصال",
    "عذراً، حدث خطأ أثناء",
    "يرجى المحاولة مرة أخرى",
]

for fpath in FE_FILES:
    fname = fpath.split("/")[-1]
    try:
        src = open(fpath).read()
        found = [s for s in FORBIDDEN_FE if s in src]
        record(f"H_{fname} — no hardcoded Arabic assistant text", not found, str(found) if found else "")
    except FileNotFoundError:
        record(f"H_{fname}", False, "file not found")


# ════════════════════════════════════════════════════════════
# SECTION I — Legacy template audit
# ════════════════════════════════════════════════════════════

print("\n── Section I: Legacy Template Audit ───────────────────────")

def test_i01_bot_templates_flagged():
    """BOT_RESPONSE_TEMPLATES.py exists but is not imported by active AI paths."""
    # Check that none of the active routers import it
    active_routers = [
        '/home/alhadi/digital_employees/backend/routers/ai_router.py',
        '/home/alhadi/digital_employees/backend/routers/ai_assistant_api.py',
        '/home/alhadi/digital_employees/backend/routers/hybrid_ai_router.py',
        '/home/alhadi/digital_employees/backend/brain_gateway_internal.py',
    ]
    leaked = []
    for path in active_routers:
        try:
            src = open(path).read()
            if 'BOT_RESPONSE_TEMPLATES' in src:
                leaked.append(path.split('/')[-1])
        except FileNotFoundError:
            pass
    record("I01 BOT_RESPONSE_TEMPLATES not imported by active AI paths", not leaked, str(leaked) if leaked else "")

def test_i02_conversation_engine_not_in_brain_path():
    """The old conversation_engine.py should not be imported by brain_gateway_internal."""
    src = open('/home/alhadi/digital_employees/backend/brain_gateway_internal.py').read()
    imported = 'conversation_engine' in src
    record("I02 conversation_engine NOT imported in brain_gateway_internal", not imported)

def test_i03_response_contract_has_no_hardcoded_arabic():
    """Check executable string literals only — comments and docstrings are OK."""
    src = open('/home/alhadi/digital_employees/backend/ai_orchestrator/response_contract.py').read()
    tree = ast.parse(src)
    # Collect only non-docstring string constants
    code_strings = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            code_strings.add(node.value)
    forbidden = ["عذراً، لم أتمكن", "يرجى المحاولة لاحقاً", "حدثت مشكلة", "Hello! I'm", "I can help you"]
    found = [s for s in forbidden if any(s in cs for cs in code_strings)]
    record("I03 response_contract.py — no hardcoded assistant text in live code", not found, str(found) if found else "")

def test_i04_no_legacy_greeting_in_routers():
    """Check active routers have no canned greeting/apology text."""
    active_files = [
        '/home/alhadi/digital_employees/backend/routers/ai_router.py',
        '/home/alhadi/digital_employees/backend/routers/ai_assistant_api.py',
        '/home/alhadi/digital_employees/backend/routers/hybrid_ai_router.py',
    ]
    forbidden = ["Hello! I'm your", "I can help you with", "I'm your digital assistant"]
    for path in active_files:
        fname = path.split('/')[-1]
        try:
            src = open(path).read()
            found = [s for s in forbidden if s in src]
            record(f"I04_{fname} — no canned English greeting", not found, str(found) if found else "")
        except FileNotFoundError:
            record(f"I04_{fname}", False, "not found")

for fn in [test_i01_bot_templates_flagged, test_i02_conversation_engine_not_in_brain_path,
           test_i03_response_contract_has_no_hardcoded_arabic, test_i04_no_legacy_greeting_in_routers]:
    try:
        fn()
    except Exception as e:
        record(fn.__name__, False, str(e))


# ════════════════════════════════════════════════════════════
# RESULTS
# ════════════════════════════════════════════════════════════

total   = len(results)
passed  = sum(results)
failed  = total - passed

print(f"\n{'='*60}")
print(f"Phase 13D Results: {passed}/{total} passed | {failed} failed")
print(f"{'='*60}")
sys.exit(0 if failed == 0 else 1)
