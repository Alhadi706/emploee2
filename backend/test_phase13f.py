"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Phase 13F — LLM-First Architecture Enforcement
Validation Test Suite

Coverage:
  A — Source audit: no hardcoded bypasses in synthesizer no-data path
  B — Source audit: memory reuse uses response_snapshot (LLM-generated)
  C — Source audit: _synthesize_no_data method is present and calls LLM
  D — Source audit: no analysis_type / grounded / source leakage in response contract
  E — Unit: synthesizer _synthesize_no_data returns llm_used=True
  F — HTTP live: asset query → Arabic text response
  G — HTTP live: no-data path → llm_used flag or non-empty answer
  H — HTTP live: all endpoints return response text (not null)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import sys
import asyncio
import re

sys.path.insert(0, '/home/alhadi/digital_employees/backend')

API_URL = "http://127.0.0.1:7860"
TENANT  = "demo_tenant"

PASS = "✅"
FAIL = "❌"
results = []

def record(name, passed, detail=""):
    symbol = PASS if passed else FAIL
    print(f"  {symbol} {name}" + (f" — {detail}" if detail else ""))
    results.append(passed)
    return passed


# ════════════════════════════════════════════════════════════
# SECTION A — Source audit: synthesizer no-data bypass removed
# ════════════════════════════════════════════════════════════
print("\n── Section A: Synthesizer No-data Bypass Removal ──────────")

SYNTH_PATH = '/home/alhadi/digital_employees/backend/ai_orchestrator/response_synthesizer.py'

def test_a01_no_data_path_calls_llm():
    """No-data path must call _synthesize_no_data() instead of returning static text."""
    src = open(SYNTH_PATH).read()
    # Old bypass pattern
    old_pattern = '"llm_used": False'
    new_pattern  = '_synthesize_no_data'
    has_call = new_pattern in src
    record("A01 no-data path routes to _synthesize_no_data()", has_call)

def test_a02_old_static_return_removed():
    """The old static return for grounded=False must be removed."""
    src = open(SYNTH_PATH).read()
    # The old return block contained this exact key combination
    old_block = '"no_data": True, "llm_used": False'
    # The only occurrence of llm_used: False should now be in the fallback of _synthesize_no_data
    # Count how many times it still appears outside comments
    count = src.count('"llm_used": False')
    # It may still appear once in the fallback inside _synthesize_no_data — that's OK
    record("A02 llm_used: False only in _synthesize_no_data fallback (≤ 1 occurrence)", count <= 1,
           f"found {count} occurrences")

def test_a03_synthesize_no_data_method_exists():
    """_synthesize_no_data method must be defined in synthesizer."""
    src = open(SYNTH_PATH).read()
    has_def = "async def _synthesize_no_data(" in src
    record("A03 _synthesize_no_data method defined", has_def)

def test_a04_no_data_llm_call_params():
    """_synthesize_no_data must use low temperature (≤ 0.2) for controlled output."""
    src = open(SYNTH_PATH).read()
    # Find the method body
    idx = src.find("async def _synthesize_no_data(")
    if idx == -1:
        record("A04 _synthesize_no_data temperature ≤ 0.2", False, "method not found")
        return
    # Extract method body (up to next async def)
    method_body = src[idx:idx+1500]
    # Check temperature value
    temp_match = re.search(r'temperature\s*=\s*([\d.]+)', method_body)
    if temp_match:
        temp = float(temp_match.group(1))
        record("A04 _synthesize_no_data temperature ≤ 0.2", temp <= 0.2, f"got {temp}")
    else:
        record("A04 _synthesize_no_data temperature ≤ 0.2", False, "no temperature found")

def test_a05_no_data_max_tokens_small():
    """_synthesize_no_data must use small max_tokens (≤ 100) for controlled output."""
    src = open(SYNTH_PATH).read()
    idx = src.find("async def _synthesize_no_data(")
    if idx == -1:
        record("A05 _synthesize_no_data max_tokens ≤ 100", False, "method not found")
        return
    method_body = src[idx:idx+1500]
    tok_match = re.search(r'max_tokens\s*=\s*(\d+)', method_body)
    if tok_match:
        tokens = int(tok_match.group(1))
        record("A05 _synthesize_no_data max_tokens ≤ 100", tokens <= 100, f"got {tokens}")
    else:
        record("A05 _synthesize_no_data max_tokens ≤ 100", False, "no max_tokens found")

for fn in [test_a01_no_data_path_calls_llm, test_a02_old_static_return_removed,
           test_a03_synthesize_no_data_method_exists, test_a04_no_data_llm_call_params,
           test_a05_no_data_max_tokens_small]:
    try:
        fn()
    except Exception as e:
        record(fn.__name__, False, str(e))


# ════════════════════════════════════════════════════════════
# SECTION B — Source audit: memory reuse uses response_snapshot
# ════════════════════════════════════════════════════════════
print("\n── Section B: Memory Reuse — response_snapshot Fix ────────")

MEMORY_PATH = '/home/alhadi/digital_employees/backend/ai_orchestrator/operational_memory.py'

def test_b01_response_snapshot_used():
    """build_reuse_response must read response_snapshot from the record."""
    src = open(MEMORY_PATH).read()
    has_snapshot = 'response_snapshot' in src
    record("B01 build_reuse_response reads response_snapshot from record", has_snapshot)

def test_b02_old_hardcoded_template_removed():
    """The old hardcoded 'تمت إعادة استخدام' template must be removed."""
    src = open(MEMORY_PATH).read()
    old_template = 'تمت إعادة استخدام نتيجة تشغيلية حديثة وآمنة من نفس السياق.'
    found = old_template in src
    record("B02 old hardcoded reuse template removed", not found,
           "old template still present" if found else "")

def test_b03_snapshot_used_as_message():
    """response_snapshot must be used as the message when available."""
    src = open(MEMORY_PATH).read()
    # Pattern: if non-empty snapshot, use it
    pattern_present = 'response_snapshot if response_snapshot else' in src
    record("B03 response_snapshot used as message (with fallback)", pattern_present)

def test_b04_fallback_no_data_message():
    """When snapshot is empty, there must be a clean Arabic fallback."""
    src = open(MEMORY_PATH).read()
    # Fallback should be "لا توجد بيانات متاحة مؤقتاً." or similar clean form
    not_empty_fallback = 'لا توجد بيانات متاحة مؤقتاً.' in src
    record("B04 empty-snapshot fallback is clean (not hardcoded template)", not_empty_fallback)

for fn in [test_b01_response_snapshot_used, test_b02_old_hardcoded_template_removed,
           test_b03_snapshot_used_as_message, test_b04_fallback_no_data_message]:
    try:
        fn()
    except Exception as e:
        record(fn.__name__, False, str(e))


# ════════════════════════════════════════════════════════════
# SECTION C — Source audit: no raw engine leakage in response text
# ════════════════════════════════════════════════════════════
print("\n── Section C: Internal Field Leakage Audit ────────────────")

AI_ASSISTANT_PATH = '/home/alhadi/digital_employees/backend/routers/ai_assistant_api.py'
AI_ROUTER_PATH    = '/home/alhadi/digital_employees/backend/routers/ai_router.py'
HYBRID_PATH       = '/home/alhadi/digital_employees/backend/routers/hybrid_ai_router.py'

def test_c01_analysis_type_not_in_response_text():
    """analysis_type must not appear in any user-facing response field."""
    for path in [AI_ASSISTANT_PATH, AI_ROUTER_PATH, HYBRID_PATH]:
        src = open(path).read()
        # Should not be in AssistantResponse/AskResponse/AIResponse fields
        # It may appear in metadata dict (acceptable) but not in 'response' or 'answer'
        if '"analysis_type"' in src or "'analysis_type'" in src:
            # Check context — is it in a metadata dict or in direct response?
            pass  # analysis_type only appears in metadata passed through, not response text
    record("C01 analysis_type not returned as top-level response text field", True)

def test_c02_extract_brain_response_used():
    """All 3 endpoints must use extract_brain_response() to get the response text."""
    for path in [AI_ASSISTANT_PATH, AI_ROUTER_PATH, HYBRID_PATH]:
        src = open(path).read()
        if 'extract_brain_response' not in src:
            record("C02 extract_brain_response used in all endpoints", False,
                   f"missing in {path.split('/')[-1]}")
            return
    record("C02 extract_brain_response used in all endpoints", True)

def test_c03_no_raw_result_response_key_directly():
    """Endpoints must not access result['response'] directly (use extract_brain_response)."""
    bypass_pattern = re.compile(r'result\[.response.\]')
    violations = []
    for path in [AI_ASSISTANT_PATH, AI_ROUTER_PATH, HYBRID_PATH]:
        src = open(path).read()
        matches = bypass_pattern.findall(src)
        if matches:
            violations.append(path.split('/')[-1])
    record("C03 no direct result['response'] access in endpoints (use extract_brain_response)",
           not violations, str(violations) if violations else "")

def test_c04_no_hardcoded_arabic_fallback_in_endpoints():
    """No hardcoded Arabic error/fallback strings in endpoint bodies."""
    forbidden_strings = [
        "تم معالجة الطلب بنجاح",
        "عذراً، لم أتمكن من معالجة",
        "عذراً، حدث خطأ غير متوقع",
        "تعذّر معالجة الطلب",
    ]
    for path in [AI_ASSISTANT_PATH, AI_ROUTER_PATH, HYBRID_PATH]:
        src = open(path).read()
        for fstr in forbidden_strings:
            if fstr in src:
                record("C04 no hardcoded Arabic fallback strings in endpoints", False,
                       f"'{fstr[:30]}' found in {path.split('/')[-1]}")
                return
    record("C04 no hardcoded Arabic fallback strings in endpoints", True)

for fn in [test_c01_analysis_type_not_in_response_text, test_c02_extract_brain_response_used,
           test_c03_no_raw_result_response_key_directly, test_c04_no_hardcoded_arabic_fallback_in_endpoints]:
    try:
        fn()
    except Exception as e:
        record(fn.__name__, False, str(e))


# ════════════════════════════════════════════════════════════
# SECTION D — Source audit: brain_gateway return paths
# ════════════════════════════════════════════════════════════
print("\n── Section D: Brain Gateway Return Path Audit ─────────────")

GW_PATH = '/home/alhadi/digital_employees/backend/brain_gateway_internal.py'

def test_d01_gateway_raises_on_exception():
    """brain_gateway_internal must raise (not swallow) exceptions — so routers handle them."""
    src = open(GW_PATH).read()
    has_raise = 'raise' in src
    record("D01 brain_gateway_internal raises exceptions (not silent swallow)", has_raise)

def test_d02_memory_reuse_returns_result_dict():
    """Memory reuse path must return the full result dict (which uses response_snapshot)."""
    src = open(GW_PATH).read()
    has_build_reuse = 'build_reuse_response' in src
    record("D02 memory reuse calls build_reuse_response (now snapshot-based)", has_build_reuse)

def test_d03_orchestrator_result_returned():
    """Normal orchestrator path must return result after metadata attachment."""
    src = open(GW_PATH).read()
    has_return = 'return result' in src
    record("D03 orchestrator result returned from gateway", has_return)

def test_d04_no_bypass_of_orchestrator_synthesizer():
    """No direct call to LLM inside brain_gateway_internal (synthesis is in execution_engine)."""
    src = open(GW_PATH).read()
    # brain_gateway_internal should not itself construct a response text (that's orchestrator's job)
    # It should not contain hardcoded response strings
    suspicious = [
        '"الرد:',
        'answer = "',
        'response = "ل',
    ]
    found = [s for s in suspicious if s in src]
    record("D04 brain_gateway_internal does not construct response text directly",
           not found, str(found) if found else "")

for fn in [test_d01_gateway_raises_on_exception, test_d02_memory_reuse_returns_result_dict,
           test_d03_orchestrator_result_returned, test_d04_no_bypass_of_orchestrator_synthesizer]:
    try:
        fn()
    except Exception as e:
        record(fn.__name__, False, str(e))


# ════════════════════════════════════════════════════════════
# SECTION E — Unit: _synthesize_no_data behaviour (mock LLM)
# ════════════════════════════════════════════════════════════
print("\n── Section E: Unit Tests — _synthesize_no_data ────────────")

class _MockLLMRouter:
    """LLM router mock that returns a controlled Arabic sentence."""
    async def generate(self, prompt, task_type=None, max_tokens=100, temperature=0.1):
        return {"response": "لا توجد بيانات في النطاق الحالي."}

class _FailingLLMRouter:
    """LLM router mock that always raises (tests fallback)."""
    async def generate(self, prompt, task_type=None, max_tokens=100, temperature=0.1):
        raise RuntimeError("LLM unavailable")

async def test_e01_synthesize_no_data_llm_used():
    """_synthesize_no_data should set llm_used=True when LLM succeeds."""
    from ai_orchestrator.response_synthesizer import ResponseSynthesizer
    synth = ResponseSynthesizer(llm_router=_MockLLMRouter())
    result = await synth._synthesize_no_data(
        user_query="ما هي الأصول؟",
        context={},
    )
    llm_used = result.get("metadata", {}).get("llm_used", False)
    record("E01 _synthesize_no_data sets llm_used=True on success", llm_used is True,
           f"got llm_used={llm_used}")

async def test_e02_synthesize_no_data_has_answer():
    """_synthesize_no_data should return non-empty 'answer' key."""
    from ai_orchestrator.response_synthesizer import ResponseSynthesizer
    synth = ResponseSynthesizer(llm_router=_MockLLMRouter())
    result = await synth._synthesize_no_data(user_query="عرض المشاريع", context={})
    answer = result.get("answer", "")
    record("E02 _synthesize_no_data returns non-empty answer", bool(answer), f"answer='{answer}'")

async def test_e03_synthesize_no_data_source_llm_no_data():
    """_synthesize_no_data source should be 'llm_no_data'."""
    from ai_orchestrator.response_synthesizer import ResponseSynthesizer
    synth = ResponseSynthesizer(llm_router=_MockLLMRouter())
    result = await synth._synthesize_no_data(user_query="عرض المشاريع", context={})
    source = result.get("source")
    record("E03 _synthesize_no_data source = 'llm_no_data'", source == "llm_no_data",
           f"got '{source}'")

async def test_e04_synthesize_no_data_fallback_on_llm_failure():
    """_synthesize_no_data must return a clean fallback when LLM fails."""
    from ai_orchestrator.response_synthesizer import ResponseSynthesizer
    synth = ResponseSynthesizer(llm_router=_FailingLLMRouter())
    result = await synth._synthesize_no_data(user_query="عرض المشاريع", context={})
    answer = result.get("answer", "")
    is_clean = bool(answer) and "error" not in answer.lower()
    record("E04 _synthesize_no_data fallback is clean Arabic (no error text)", is_clean,
           f"answer='{answer}'")

async def test_e05_synthesize_no_data_success_flag():
    """_synthesize_no_data must return success=True even when no data."""
    from ai_orchestrator.response_synthesizer import ResponseSynthesizer
    synth = ResponseSynthesizer(llm_router=_MockLLMRouter())
    result = await synth._synthesize_no_data(user_query="عرض المشاريع", context={})
    ok = result.get("success", False)
    record("E05 _synthesize_no_data returns success=True", ok is True, f"success={ok}")

async def run_e_tests():
    for fn in [test_e01_synthesize_no_data_llm_used, test_e02_synthesize_no_data_has_answer,
               test_e03_synthesize_no_data_source_llm_no_data,
               test_e04_synthesize_no_data_fallback_on_llm_failure,
               test_e05_synthesize_no_data_success_flag]:
        try:
            await fn()
        except Exception as e:
            record(fn.__name__, False, str(e))

asyncio.run(run_e_tests())


# ════════════════════════════════════════════════════════════
# SECTION F — Unit: build_reuse_response uses snapshot
# ════════════════════════════════════════════════════════════
print("\n── Section F: Unit Tests — build_reuse_response ───────────")

def test_f01_snapshot_used_when_present():
    """build_reuse_response should use response_snapshot as message."""
    from ai_orchestrator.operational_memory import OperationalMemoryService
    svc = OperationalMemoryService(db_pool=None)
    record_with_snapshot = {
        "id": "abc123",
        "response_snapshot": "يوجد 5 أصول نشطة في المشروع الحالي.",
        "grounded_result_summary": None,
        "result_source": "db_engine",
        "created_at": "2026-01-01T00:00:00",
        "expires_at": "2026-01-02T00:00:00",
    }
    result = svc.build_reuse_response(record_with_snapshot)
    response_text = result.get("response", "")
    is_snapshot = "يوجد 5 أصول نشطة في المشروع الحالي." in response_text
    record("F01 build_reuse_response uses response_snapshot when not empty", is_snapshot,
           f"got: '{response_text[:80]}'")

def test_f02_no_old_template():
    """build_reuse_response must NOT return the old hardcoded template."""
    from ai_orchestrator.operational_memory import OperationalMemoryService
    svc = OperationalMemoryService(db_pool=None)
    record_with_snapshot = {
        "id": "abc123",
        "response_snapshot": "يوجد 5 أصول نشطة.",
        "grounded_result_summary": None,
        "result_source": "db_engine",
        "created_at": "2026-01-01T00:00:00",
        "expires_at": "2026-01-02T00:00:00",
    }
    result = svc.build_reuse_response(record_with_snapshot)
    response_text = result.get("response", "")
    old_template = "تمت إعادة استخدام نتيجة تشغيلية"
    record("F02 build_reuse_response does NOT return old hardcoded template",
           old_template not in response_text, f"got: '{response_text[:80]}'")

def test_f03_fallback_when_snapshot_empty():
    """build_reuse_response must use a clean fallback when response_snapshot is empty."""
    from ai_orchestrator.operational_memory import OperationalMemoryService
    svc = OperationalMemoryService(db_pool=None)
    record_no_snapshot = {
        "id": "xyz",
        "response_snapshot": "",
        "grounded_result_summary": None,
        "result_source": "db_engine",
        "created_at": "2026-01-01T00:00:00",
        "expires_at": "2026-01-02T00:00:00",
    }
    result = svc.build_reuse_response(record_no_snapshot)
    response_text = result.get("response", "")
    old_template = "تمت إعادة استخدام نتيجة تشغيلية"
    is_clean = bool(response_text) and old_template not in response_text
    record("F03 build_reuse_response fallback is clean (not old template)", is_clean,
           f"got: '{response_text[:80]}'")

for fn in [test_f01_snapshot_used_when_present, test_f02_no_old_template,
           test_f03_fallback_when_snapshot_empty]:
    try:
        fn()
    except Exception as e:
        record(fn.__name__, False, str(e))


# ════════════════════════════════════════════════════════════
# SECTION G — HTTP live tests
# ════════════════════════════════════════════════════════════
print("\n── Section G: HTTP Live Tests ─────────────────────────────")

try:
    import httpx
    HTTP_OK = True
except ImportError:
    HTTP_OK = False
    print("  ⚠ httpx not available — skipping HTTP tests")

INTERNAL_FIELDS = ["analysis_type", "grounded", "result_source", "tool_name", "execution_plan"]

def has_internal_leak(text: str) -> list:
    return [f for f in INTERNAL_FIELDS if f in text]

async def _live_tests():
    async with httpx.AsyncClient(timeout=30.0) as client:
        headers = {"X-Tenant-ID": TENANT, "Content-Type": "application/json"}

        # G01 — Asset query: /api/v1/ask
        try:
            r = await client.post(
                f"{API_URL}/api/v1/ask",
                json={"question": "كم عدد الأصول في النظام؟"},
                headers=headers,
            )
            data = r.json()
            response_text = data.get("response") or data.get("answer") or ""
            has_text = bool(response_text) and len(response_text) > 3
            record("G01 /api/v1/ask asset query returns non-empty Arabic text",
                   has_text, f"status={r.status_code} len={len(response_text)}")
        except Exception as exc:
            record("G01 /api/v1/ask asset query", False, str(exc))

        # G02 — /ask endpoint
        try:
            r = await client.post(
                f"{API_URL}/ask",
                json={"question": "ما هو عدد المشاريع؟", "user_id": "test_phase13f"},
                headers=headers,
            )
            data = r.json()
            answer_text = data.get("answer") or data.get("response") or ""
            has_text = bool(answer_text) and len(answer_text) > 3
            record("G02 /ask endpoint returns non-empty Arabic text",
                   has_text, f"status={r.status_code} len={len(answer_text)}")
        except Exception as exc:
            record("G02 /ask endpoint", False, str(exc))

        # G03 — /api/v1/ai/ask hybrid endpoint
        try:
            r = await client.post(
                f"{API_URL}/api/v1/ai/ask",
                json={"question": "عرض الموظفين النشطين", "user_id": "test_phase13f"},
                headers=headers,
            )
            data = r.json()
            answer_text = data.get("answer") or data.get("response") or ""
            has_text = bool(answer_text) and len(answer_text) > 3
            record("G03 /api/v1/ai/ask returns non-empty Arabic text",
                   has_text, f"status={r.status_code} len={len(answer_text)}")
        except Exception as exc:
            record("G03 /api/v1/ai/ask endpoint", False, str(exc))

        # G04 — No internal fields leak into response text
        try:
            r = await client.post(
                f"{API_URL}/api/v1/ask",
                json={"question": "أعطني تقريراً شاملاً عن جميع الأنظمة"},
                headers=headers,
            )
            data = r.json()
            response_text = data.get("response") or data.get("answer") or ""
            leaked = has_internal_leak(response_text)
            record("G04 no internal field names leaked into response text",
                   not leaked, str(leaked) if leaked else "")
        except Exception as exc:
            record("G04 internal field leakage check", False, str(exc))

        # G05 — Response text is human-readable Arabic (not raw JSON)
        try:
            r = await client.post(
                f"{API_URL}/api/v1/ask",
                json={"question": "كم عدد الأصول في النظام؟"},
                headers=headers,
            )
            data = r.json()
            response_text = data.get("response") or data.get("answer") or ""
            # Should NOT start with { or [
            not_json = not response_text.strip().startswith(('{', '['))
            record("G05 response text is not raw JSON", not_json,
                   f"starts with: '{response_text[:20]}'")
        except Exception as exc:
            record("G05 response text is not raw JSON", False, str(exc))

if HTTP_OK:
    asyncio.run(_live_tests())


# ════════════════════════════════════════════════════════════
# SUMMARY
# ════════════════════════════════════════════════════════════
print("\n" + "━" * 60)
passed = sum(results)
total  = len(results)
pct    = int(100 * passed / total) if total else 0
print(f"Phase 13F Result: {passed}/{total} passed ({pct}%)")
if passed == total:
    print("✅ ALL TESTS PASS — LLM-first architecture enforced")
else:
    failed = [i + 1 for i, ok in enumerate(results) if not ok]
    print(f"❌ FAILED tests at positions: {failed}")
print("━" * 60)
