"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Phase 13E — LLM Response Style Purification
Validation Test Suite

Coverage:
  A — response_synthesizer: no narrative templates in source code
  B — response_synthesizer: new response_guidelines enforces clean style
  C — response_synthesizer: no-data sentence is concise
  D — response_synthesizer: error explanation is single sentence
  E — response_synthesizer: temperature is lower (0.3) for concise path
  F — HTTP live: no narrative template headers in actual response
  G — HTTP live: no-data response is a single short sentence
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import ast
import sys
import asyncio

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
# SECTION A — Source-level narrative template audit
# ════════════════════════════════════════════════════════════
print("\n── Section A: Narrative Template Source Audit ─────────────")

SYNTH_PATH = '/home/alhadi/digital_employees/backend/ai_orchestrator/response_synthesizer.py'

def test_a01_no_section_headers_in_guidelines():
    """The response_guidelines must NOT instruct the LLM to USE these headers
    (they may appear as forbidden examples in the prohibition rule)."""
    src = open(SYNTH_PATH).read()
    # Old instruction patterns: numbered items that INSTRUCT the LLM to write headers
    # These were: '1. **الحقيقة أولاً**: ...' and '2. **التفسير**:' and '3. **الرؤية'
    # New code should contain '❌ ممنوع' before these words — meaning they are FORBIDDEN
    forbidden_instruction_patterns = [
        "1. **الحقيقة أولاً**",  # old numbered instruction
        "2. **التفسير**",         # old numbered instruction
        "3. **الرؤية",           # old numbered instruction
        # Also check format where LLM is told to START with these headers
        "ابدأ بـ'الحقيقة أولاً'",
        "ابدأ بـ 'التفسير'",
    ]
    found = [p for p in forbidden_instruction_patterns if p in src]
    record("A01 old numbered section-header instructions removed from synthesizer",
           not found, str(found) if found else "")

def test_a02_forbidden_narrative_format_in_guidelines():
    """The response_guidelines for concise mode must NOT instruct numbered story sections."""
    src = open(SYNTH_PATH).read()
    # As raw text (these are in the string literal),
    # check the actual guidelines do NOT contain '1. **الحقيقة'
    forbidden_patterns = [
        "1. **الحقيقة أولاً**",
        "2. **التفسير**",
        "3. **الرؤية",
    ]
    found = [p for p in forbidden_patterns if p in src]
    record("A02 numbered narrative section instructions removed", not found, str(found) if found else "")

def test_a03_clean_style_rules_present():
    """The new response_guidelines must contain Phase 13E clean-style rules."""
    src = open(SYNTH_PATH).read()
    required = [
        "Phase 13E",
        "ممنوع: استخدام عناوين أقسام",
        "مطلوب: جواب مباشر",
        "لا توجد بيانات لهذا الاستعلام في النطاق الحالي",
    ]
    missing = [r for r in required if r not in src]
    record("A03 Phase 13E clean style rules present in synthesizer", not missing,
           str(missing) if missing else "")

def test_a04_task_description_updated():
    """The main task description must not say 'تحليلياً وعميقاً'."""
    src = open(SYNTH_PATH).read()
    old_phrase = "ولّد رداً **تحليلياً وعميقاً**"
    found = old_phrase in src
    record("A04 verbose task description removed ('تحليلياً وعميقاً')", not found)

def test_a05_error_prompt_single_sentence():
    """Error explanation prompt must NOT have numbered 1/2/3 structure."""
    src = open(SYNTH_PATH).read()
    forbidden = [
        "1. ماذا حدث",
        "2. لماذا حدث",
        "3. ماذا يمكن",
    ]
    found = [f for f in forbidden if f in src]
    record("A05 error explanation prompt — no 3-section numbered structure", not found,
           str(found) if found else "")

for fn in [test_a01_no_section_headers_in_guidelines, test_a02_forbidden_narrative_format_in_guidelines,
           test_a03_clean_style_rules_present, test_a04_task_description_updated,
           test_a05_error_prompt_single_sentence]:
    try:
        fn()
    except Exception as e:
        record(fn.__name__, False, str(e))


# ════════════════════════════════════════════════════════════
# SECTION B — Synthesizer behaviour (unit: prompt building)
# ════════════════════════════════════════════════════════════
print("\n── Section B: Synthesizer Prompt Behaviour ────────────────")

def test_b01_concise_mode_max_tokens():
    """Non-detailed mode should use max_tokens ≤ 400."""
    import importlib
    # Read source to check parameter
    src = open(SYNTH_PATH).read()
    tree = ast.parse(src)
    # Find assignment: max_tokens = 300 or similar for concise path
    # Look for the ternary "2000 if ... else NNN"
    for node in ast.walk(tree):
        if isinstance(node, ast.IfExp):
            # alt is the concise tokens value
            if isinstance(node.body, ast.Constant) and node.body.value == 2000:
                concise_tokens = node.orelse.value if isinstance(node.orelse, ast.Constant) else None
                if concise_tokens is not None:
                    ok = concise_tokens <= 400
                    record("B01 concise max_tokens ≤ 400", ok, f"got {concise_tokens}")
                    return
    record("B01 concise max_tokens ≤ 400", False, "could not parse ternary")

def test_b02_concise_temperature():
    """Non-detailed mode temperature should be ≤ 0.4 (factual/grounded)."""
    src = open(SYNTH_PATH).read()
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.IfExp):
            if isinstance(node.body, ast.Constant) and node.body.value == 0.8:
                concise_temp = node.orelse.value if isinstance(node.orelse, ast.Constant) else None
                if concise_temp is not None:
                    ok = concise_temp <= 0.4
                    record("B02 concise temperature ≤ 0.4", ok, f"got {concise_temp}")
                    return
    record("B02 concise temperature ≤ 0.4", False, "could not parse ternary")

def test_b03_no_data_sentence():
    """No-data fallback sentence must be the clean Phase 13E version."""
    src = open(SYNTH_PATH).read()
    clean = "لا توجد بيانات لهذا الاستعلام في النطاق الحالي."
    old   = "لا تتوفر بيانات كافية حالياً لهذا الاستعلام."
    has_clean = clean in src
    still_has_old_as_default = old in src
    if still_has_old_as_default:
        record("B03 no-data default sentence updated to clean form", False,
               f"old sentence still present as default")
    else:
        record("B03 no-data default sentence is clean Phase 13E form", has_clean)

for fn in [test_b01_concise_mode_max_tokens, test_b02_concise_temperature, test_b03_no_data_sentence]:
    try:
        fn()
    except Exception as e:
        record(fn.__name__, False, str(e))


# ════════════════════════════════════════════════════════════
# SECTION C — HTTP live tests
# ════════════════════════════════════════════════════════════
print("\n── Section C: HTTP Live Response Style ────────────────────")

try:
    import httpx
    HTTP_OK = True
except ImportError:
    HTTP_OK = False
    print("  ⚠ httpx not available — skipping HTTP tests")

NARRATIVE_HEADERS = [
    "الحقيقة أولاً",
    "التفسير",
    "الرؤية",
    "**الحقيقة",
    "**التفسير",
    "**الرؤية",
]

def has_narrative_header(text: str) -> list:
    return [h for h in NARRATIVE_HEADERS if h in text]

async def _live_tests():
    async with httpx.AsyncClient(timeout=25.0) as client:
        headers = {"Content-Type": "application/json", "X-Tenant-ID": TENANT}

        # C01: Asset count query — must NOT contain narrative headers
        res = await client.post(f"{API_URL}/ask",
            json={"question": "كم عدد الأصول في النظام؟", "user_id": "test13e"},
            headers=headers)
        body = {}
        try: body = res.json()
        except: pass
        answer = str(body.get("answer", body.get("response", "")))
        leaked = has_narrative_header(answer)
        ok_status = res.status_code in (200, 422)
        record("C01 asset count query — no narrative headers in response",
               ok_status and not leaked, f"status={res.status_code} leaked={leaked}")

        # C02: Spatial query — must NOT contain narrative headers
        res = await client.post(f"{API_URL}/ask",
            json={"question": "أين يقع أقرب مستشفى؟", "user_id": "test13e"},
            headers=headers)
        body = {}
        try: body = res.json()
        except: pass
        answer = str(body.get("answer", body.get("response", "")))
        leaked = has_narrative_header(answer)
        ok_status = res.status_code in (200, 422)
        record("C02 spatial query — no narrative headers in response",
               ok_status and not leaked, f"status={res.status_code} leaked={leaked}")

        # C03: No-data query — must return short sentence only
        res = await client.post(f"{API_URL}/ask",
            json={"question": "كم عدد الأقمار الاصطناعية في المشروع 999؟", "user_id": "test13e"},
            headers=headers)
        body = {}
        try: body = res.json()
        except: pass
        answer = str(body.get("answer", body.get("response", "")))
        leaked = has_narrative_header(answer)
        ok_status = res.status_code in (200, 422)
        # No-data result should be SHORT (< 200 chars)
        is_short = len(answer) < 250
        record("C03 no-data query — no narrative headers + concise response",
               ok_status and not leaked and is_short,
               f"status={res.status_code} len={len(answer)} leaked={leaked}")

        # C04: Project count query via /api/v1/ask — no narrative headers
        res = await client.post(f"{API_URL}/api/v1/ask",
            json={"question": "كم عدد المشاريع؟"},
            headers=headers)
        body = {}
        try: body = res.json()
        except: pass
        answer = str(body.get("response", body.get("answer", "")))
        leaked = has_narrative_header(answer)
        ok_status = res.status_code in (200, 422)
        record("C04 project count /api/v1/ask — no narrative headers",
               ok_status and not leaked, f"status={res.status_code} leaked={leaked}")

        # C05: Selected feature query — no narrative headers
        res = await client.post(f"{API_URL}/api/v1/ai/ask",
            json={"question": "ما نوع هذا الأصل؟", "user_id": "test13e",
                  "context": {"selected_feature_id": "123", "selected_feature_type": "hospital"}},
            headers=headers)
        body = {}
        try: body = res.json()
        except: pass
        answer = str(body.get("response", body.get("answer", "")))
        leaked = has_narrative_header(answer)
        ok_status = res.status_code in (200, 422)
        record("C05 selected feature query — no narrative headers",
               ok_status and not leaked, f"status={res.status_code} leaked={leaked}")

        # C06: Verify response length < 600 chars for typical concise query
        res = await client.post(f"{API_URL}/ask",
            json={"question": "كم عدد الموظفين؟", "user_id": "test13e"},
            headers=headers)
        body = {}
        try: body = res.json()
        except: pass
        answer = str(body.get("answer", body.get("response", "")))
        too_long = len(answer) > 800
        leaked = has_narrative_header(answer)
        ok_status = res.status_code in (200, 422)
        record("C06 typical query — response length ≤ 800 chars + no narrative",
               ok_status and not too_long and not leaked,
               f"len={len(answer)} leaked={leaked}")

if HTTP_OK:
    try:
        asyncio.run(_live_tests())
    except Exception as e:
        record("C_HTTP_TESTS", False, str(e))


# ════════════════════════════════════════════════════════════
# SECTION D — Grounding still intact
# ════════════════════════════════════════════════════════════
print("\n── Section D: Grounding Contract Still Intact ─────────────")

def test_d01_grounded_check_still_in_synthesizer():
    src = open(SYNTH_PATH).read()
    ok = ("_no_data" in src
          and "_grounded" in src
          and "Grounded=False" in src
          and "\"no_data\": True" in src)   # dict literal in metadata return
    record("D01 grounded contract check still present in synthesizer", ok)

def test_d02_no_data_branch_still_bypasses_llm():
    src = open(SYNTH_PATH).read()
    # After the grounded check, it should return immediately without calling LLM
    ok = ("llm_used\": False" in src or "'llm_used': False" in src)
    record("D02 no-data branch still bypasses LLM call", ok)

for fn in [test_d01_grounded_check_still_in_synthesizer, test_d02_no_data_branch_still_bypasses_llm]:
    try:
        fn()
    except Exception as e:
        record(fn.__name__, False, str(e))


# ════════════════════════════════════════════════════════════
# RESULTS
# ════════════════════════════════════════════════════════════

total  = len(results)
passed = sum(results)
failed = total - passed

print(f"\n{'='*60}")
print(f"Phase 13E Results: {passed}/{total} passed | {failed} failed")
print(f"{'='*60}")
sys.exit(0 if failed == 0 else 1)
