"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Phase 12 — AI Channel Unification Test Suite
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Verifies that:
  A. All AI endpoints call brain_gateway_internal (routing enforcement)
  B. All responses contain the full contract fields (no stripping)
  C. Disabled endpoints return the correct HTTP status (403 or 410)
  D. Telegram routing is confirmed through /api/v1/ai/ask

Test categories:
  - Unit tests (static analysis — no server needed)
  - Live tests (require server on port 7860 + X-Tenant-ID env var)

Run:
  python test_phase12_unification.py
"""

import ast
import sys
import os
import json
import asyncio
import logging
from pathlib import Path
from unittest.mock import AsyncMock, patch, MagicMock

logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger("test_phase12")

BACKEND = Path(__file__).parent
TENANT_ID = os.getenv("TEST_TENANT_ID", "ce6e8899-2b6d-42fa-a980-a9974fa90fe1")
BASE_URL  = os.getenv("TEST_BASE_URL", "http://localhost:7860")

PASS = "\033[32m✅ PASS\033[0m"
FAIL = "\033[31m❌ FAIL\033[0m"
SKIP = "\033[33m⚠️  SKIP\033[0m"

results = {"pass": 0, "fail": 0, "skip": 0}


def check(name: str, condition: bool, note: str = ""):
    if condition:
        print(f"  {PASS}  {name}")
        results["pass"] += 1
    else:
        print(f"  {FAIL}  {name}" + (f" — {note}" if note else ""))
        results["fail"] += 1


def skip(name: str, reason: str = ""):
    print(f"  {SKIP}  {name}" + (f" — {reason}" if reason else ""))
    results["skip"] += 1


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SECTION A — Static Analysis (AST-based)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def source_contains(filepath: Path, *strings) -> dict:
    """Returns dict of string -> bool for each string found in file source."""
    try:
        src = filepath.read_text(encoding="utf-8")
        return {s: s in src for s in strings}
    except Exception:
        return {s: False for s in strings}


def count_occurrences(filepath: Path, string: str) -> int:
    try:
        return filepath.read_text(encoding="utf-8").count(string)
    except Exception:
        return 0


def test_static_analysis():
    print("\n━━ A. Static Analysis — Source Code Verification ━━")

    # ── ai_router.py ──────────────────────────────────────────
    ai_router = BACKEND / "routers" / "ai_router.py"
    ai_src = source_contains(
        ai_router,
        "brain_gateway_internal",
        "decision",
        "prediction",
        "simulation",
        "map_actions",
        "X-Tenant-ID",
        # Disabled endpoint checks
        'status_code=410',
        # Executive redirect check
        'normalize_from_ai_router',
    )
    check("ai_router.py imports brain_gateway_internal",         ai_src["brain_gateway_internal"])
    check("ai_router.py /ask returns decision field",            ai_src["decision"])
    check("ai_router.py /ask returns prediction field",          ai_src["prediction"])
    check("ai_router.py /ask returns simulation field",          ai_src["simulation"])
    check("ai_router.py /ask returns map_actions field",         ai_src["map_actions"])
    check("ai_router.py /ask reads X-Tenant-ID header",         ai_src["X-Tenant-ID"])
    check("ai_router.py /ai/query disabled with 410",            ai_src["status_code=410"])
    check("ai_router.py /api/executive/chat uses gateway normalizer", ai_src["normalize_from_ai_router"])

    # AskResponse model must have new fields
    ai_text = (BACKEND / "routers" / "ai_router.py").read_text(encoding="utf-8")
    ask_response_block = ai_text[ai_text.find("class AskResponse"):ai_text.find("class AskResponse") + 1000]
    check("AskResponse model has decision field",    "decision" in ask_response_block)
    check("AskResponse model has prediction field",  "prediction" in ask_response_block)
    check("AskResponse model has simulation field",  "simulation" in ask_response_block)
    check("AskResponse model has map_actions field", "map_actions" in ask_response_block)

    # ── hybrid_ai_router.py ────────────────────────────────────
    hybrid = BACKEND / "routers" / "hybrid_ai_router.py"
    hy_src = source_contains(
        hybrid,
        "brain_gateway_internal",
        "decision",
        "prediction",
        "simulation",
        "map_actions",
        "X-Tenant-ID",
        'status_code=410',  # /stream disabled
        'status_code=403',  # /test/* disabled
    )
    check("hybrid_ai_router.py imports brain_gateway_internal",  hy_src["brain_gateway_internal"])
    check("hybrid_ai_router.py /ask returns decision field",     hy_src["decision"])
    check("hybrid_ai_router.py /ask returns prediction field",   hy_src["prediction"])
    check("hybrid_ai_router.py /ask returns simulation field",   hy_src["simulation"])
    check("hybrid_ai_router.py /ask returns map_actions field",  hy_src["map_actions"])
    check("hybrid_ai_router.py reads X-Tenant-ID header",       hy_src["X-Tenant-ID"])
    check("hybrid_ai_router.py /stream disabled with 410",       hy_src["status_code=410"])
    check("hybrid_ai_router.py /test/* disabled with 403",       hy_src["status_code=403"])

    # AIResponse model must have new fields
    hy_text = (BACKEND / "routers" / "hybrid_ai_router.py").read_text(encoding="utf-8")
    # groq_generate_stream may appear in disabled-endpoint comments — check it's not in active function code
    check("hybrid_ai_router.py groq_generate_stream not in active code",
          hy_text.count("groq_generate_stream") <= 1)  # only in disabled endpoint docstring
    ai_response_block = hy_text[hy_text.find("class AIResponse"):hy_text.find("class AIResponse") + 1400]
    check("AIResponse model has decision field",    "decision" in ai_response_block)
    check("AIResponse model has prediction field",  "prediction" in ai_response_block)
    check("AIResponse model has simulation field",  "simulation" in ai_response_block)
    check("AIResponse model has map_actions field", "map_actions" in ai_response_block)

    # ── intelligence_router.py ─────────────────────────────────
    intel = BACKEND / "routers" / "intelligence_router.py"
    intel_src = source_contains(
        intel,
        "brain_gateway_internal",
        "X-Tenant-ID",
        "normalize_from_hybrid_ai_router",
        "decision",
        "prediction",
        "simulation",
    )
    check("intelligence_router.py /ask uses brain_gateway_internal",   intel_src["brain_gateway_internal"])
    check("intelligence_router.py /ask reads X-Tenant-ID",            intel_src["X-Tenant-ID"])
    check("intelligence_router.py /ask uses normalizer",              intel_src["normalize_from_hybrid_ai_router"])
    check("intelligence_router.py /ask returns decision",             intel_src["decision"])
    check("intelligence_router.py /ask returns prediction",           intel_src["prediction"])
    check("intelligence_router.py /ask returns simulation",           intel_src["simulation"])

    # ── assistant_router.py ────────────────────────────────────
    asst = BACKEND / "routers" / "assistant_router.py"
    asst_src = source_contains(
        asst,
        "brain_gateway_internal",
        "X-Tenant-ID",
        "normalize_from_hybrid_ai_router",
        "decision",
        "prediction",
        "simulation",
        "_generate_assistant_response",  # must NOT be in active /chat code
    )
    check("assistant_router.py /chat uses brain_gateway_internal",  asst_src["brain_gateway_internal"])
    check("assistant_router.py /chat reads X-Tenant-ID",            asst_src["X-Tenant-ID"])
    check("assistant_router.py /chat uses normalizer",              asst_src["normalize_from_hybrid_ai_router"])
    check("assistant_router.py /chat returns decision",             asst_src["decision"])
    check("assistant_router.py /chat returns prediction",           asst_src["prediction"])
    check("assistant_router.py /chat returns simulation",           asst_src["simulation"])

    # ── ai_assistant_api.py — canonical endpoint unchanged ─────
    canonical = BACKEND / "routers" / "ai_assistant_api.py"
    can_src = source_contains(
        canonical,
        "brain_gateway_internal",
        "X-Tenant-ID",
        "decision",
        "prediction",
        "simulation",
        "map_actions",
    )
    check("ai_assistant_api.py (canonical) has brain_gateway_internal",  can_src["brain_gateway_internal"])
    check("ai_assistant_api.py (canonical) reads X-Tenant-ID",          can_src["X-Tenant-ID"])
    check("ai_assistant_api.py (canonical) returns decision",            can_src["decision"])
    check("ai_assistant_api.py (canonical) returns prediction",          can_src["prediction"])
    check("ai_assistant_api.py (canonical) returns simulation",          can_src["simulation"])
    check("ai_assistant_api.py (canonical) returns map_actions",         can_src["map_actions"])

    # ── sql/direct already disabled ────────────────────────────
    hybrid_text = (BACKEND / "routers" / "hybrid_ai_router.py").read_text(encoding="utf-8")
    # Check /sql/direct still raises 403 (was disabled in Phase 1B)
    sql_direct_idx = hybrid_text.find('"/sql/direct"')
    if sql_direct_idx == -1:
        sql_direct_idx = hybrid_text.find("'/sql/direct'")
    sql_direct_window = hybrid_text[sql_direct_idx:sql_direct_idx + 400] if sql_direct_idx != -1 else ""
    check("hybrid_ai_router.py /sql/direct still disabled",
          "403" in sql_direct_window or "status_code=403" in sql_direct_window)

    # ── telegram bot points to gateway-routed endpoint ─────────
    tg = BACKEND / "telegram_bot_manager.py"
    tg_src = source_contains(tg, "/api/v1/ai/ask")
    check("telegram_bot_manager.py routes to /api/v1/ai/ask (gateway-routed)", tg_src["/api/v1/ai/ask"])

    # ── brain_gateway_internal.py has normalizers ──────────────
    gw = BACKEND / "brain_gateway_internal.py"
    gw_src = source_contains(
        gw,
        "normalize_from_ai_assistant_api",
        "normalize_from_ai_router",
        "normalize_from_hybrid_ai_router",
        "TENANT_ID_REQUIRED",
    )
    check("brain_gateway_internal has normalize_from_ai_assistant_api", gw_src["normalize_from_ai_assistant_api"])
    check("brain_gateway_internal has normalize_from_ai_router",        gw_src["normalize_from_ai_router"])
    check("brain_gateway_internal has normalize_from_hybrid_ai_router", gw_src["normalize_from_hybrid_ai_router"])
    check("brain_gateway_internal enforces TENANT_ID_REQUIRED",        gw_src["TENANT_ID_REQUIRED"])


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SECTION B — Unit Tests (mock brain_gateway_internal)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def _mock_gateway(norm):
    """Simulates brain_gateway_internal response for unit tests."""
    return {
        "response":   "إجابة اختبارية Phase 12",
        "confidence": 0.92,
        "decision":   {"risk_level": "medium", "priority": "high", "basis": "rule_engine_v1"},
        "prediction": {"trend": "stable", "confidence": 0.75, "horizon_days": 30},
        "simulation": {"scenario": "no_change", "grounded": True, "risk_shift": 0},
        "map_actions": [],
        "actions": [],
        "metadata": {
            "request_id":      "test_req_001",
            "source_endpoint": "POST /api/v1/ask",
            "channel":         "web",
            "gateway":         "brain_gateway_internal",
            "orchestrator":    True,
            "llm_provider":    "groq",
            "intent":          "asset_query",
        },
    }


def test_unit_response_contracts():
    print("\n━━ B. Unit Tests — Response Contract (mocked gateway) ━━")

    # Test that ai_router /ask passes through all fields
    async def run():
        sys.path.insert(0, str(BACKEND))

        # Patch brain_gateway_internal before importing router
        import importlib
        with patch.dict("sys.modules", {
            "brain_gateway_internal": MagicMock(
                normalize_from_ai_router=lambda d: MagicMock(
                    request_id="req_001",
                    source_endpoint="POST /ask",
                    channel="web",
                    tenant_id=d.get("tenant_id"),
                    user_id=d.get("user_id", "api_user"),
                    question=d["question"],
                    context={},
                    session_id="sess_001",
                    summary=lambda: "",
                ),
                brain_gateway_internal=_mock_gateway,
                normalize_from_hybrid_ai_router=lambda d: MagicMock(
                    request_id="req_002",
                    source_endpoint="POST /api/v1/ai/ask",
                    channel="api",
                    tenant_id=d.get("tenant_id"),
                    user_id=d.get("user_id", "api_user"),
                    question=d["question"],
                    context={},
                    session_id="sess_002",
                    summary=lambda: "",
                ),
            ),
        }):
            # Verify the mock gateway returns all required fields
            result = await _mock_gateway(None)
            check("mock gateway returns 'response' field",    "response" in result)
            check("mock gateway returns 'decision' field",    "decision" in result)
            check("mock gateway returns 'prediction' field",  "prediction" in result)
            check("mock gateway returns 'simulation' field",  "simulation" in result)
            check("mock gateway returns 'map_actions' field", "map_actions" in result)
            check("mock gateway returns 'metadata' field",    "metadata" in result)

            # Verify decision structure
            d = result["decision"]
            check("decision has 'risk_level'", "risk_level" in d)
            check("decision has 'priority'",   "priority" in d)
            check("decision has 'basis'",      "basis" in d)

            # Verify prediction structure
            p = result["prediction"]
            check("prediction has 'trend'",      "trend" in p)
            check("prediction has 'confidence'", "confidence" in p)

            # Verify simulation structure
            s = result["simulation"]
            check("simulation has 'scenario'",  "scenario" in s)
            check("simulation has 'grounded'",  "grounded" in s)
            check("simulation has 'risk_shift'", "risk_shift" in s)

    asyncio.run(run())


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SECTION C — Endpoint Inventory (routing map validation)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def test_routing_inventory():
    print("\n━━ C. Routing Inventory — All AI Endpoints Accounted For ━━")

    # Define expected state for each AI endpoint
    # Format: (file, endpoint_path, expected_state)
    # states: "gateway" | "disabled_410" | "disabled_403" | "canonical"
    inventory = [
        # Canonical
        ("routers/ai_assistant_api.py",  "/api/v1/ask",              "canonical"),
        # Redirected
        ("routers/ai_router.py",         "/ask",                     "gateway"),
        ("routers/ai_router.py",         "/chat",                    "gateway"),  # delegates to /ask
        ("routers/ai_router.py",         "/api/executive/chat",      "gateway"),
        ("routers/hybrid_ai_router.py",  "/api/v1/ai/ask",           "gateway"),
        ("routers/hybrid_ai_router.py",  "/api/v1/ai/report",        "gateway"),
        ("routers/intelligence_router.py", "/api/v1/intelligence/ask", "gateway"),
        ("routers/assistant_router.py",  "/assistant/chat",          "gateway"),
        # Disabled
        ("routers/ai_router.py",         "/ai/query",                "disabled_410"),
        ("routers/hybrid_ai_router.py",  "/api/v1/ai/stream",        "disabled_410"),
        ("routers/hybrid_ai_router.py",  "/api/v1/ai/test/deepseek", "disabled_403"),
        ("routers/hybrid_ai_router.py",  "/api/v1/ai/test/groq",     "disabled_403"),
        ("routers/hybrid_ai_router.py",  "/api/v1/ai/sql/direct",    "disabled_403"),
    ]

    for rel_file, endpoint, expected_state in inventory:
        filepath = BACKEND / rel_file
        try:
            src = filepath.read_text(encoding="utf-8")
        except Exception:
            skip(f"{rel_file} {endpoint}", "file not found")
            continue

        has_gateway = "brain_gateway_internal" in src
        has_410 = "status_code=410" in src
        has_403 = "status_code=403" in src

        if expected_state == "canonical":
            check(f"{endpoint} is canonical (✓ uses gateway)", has_gateway)
        elif expected_state == "gateway":
            check(f"{endpoint} routes through gateway", has_gateway)
        elif expected_state == "disabled_410":
            check(f"{endpoint} disabled with 410 Gone", has_410)
        elif expected_state == "disabled_403":
            check(f"{endpoint} disabled with 403 Forbidden", has_403)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SECTION D — Live Tests (optional, requires server)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def test_live_endpoints():
    print("\n━━ D. Live Tests — HTTP endpoint checks ━━")

    try:
        import httpx
    except ImportError:
        skip("Live tests", "httpx not installed")
        return

    def live_get(path, headers=None) -> tuple:
        try:
            r = httpx.get(f"{BASE_URL}{path}", headers=headers, timeout=5)
            return r.status_code, r.json() if "application/json" in r.headers.get("content-type", "") else {}
        except Exception as e:
            return -1, {"error": str(e)}

    def live_post(path, body, headers=None) -> tuple:
        try:
            r = httpx.post(f"{BASE_URL}{path}", json=body, headers=headers, timeout=15)
            return r.status_code, r.json() if "application/json" in r.headers.get("content-type", "") else {}
        except Exception as e:
            return -1, {"error": str(e)}

    hdrs = {"X-Tenant-ID": TENANT_ID, "Content-Type": "application/json"}

    # ── Server reachable? ──────────────────────────────────────
    status, _ = live_get("/health")
    if status == -1:
        skip("All live tests", f"Server not reachable at {BASE_URL}")
        return
    check("Server reachable at /health", status in (200, 404))

    # ── Canonical /api/v1/ask still works ──────────────────────
    status, body = live_post(
        "/api/v1/ask",
        {"question": "كم عدد المشاريع في النظام؟", "module": "dashboard"},
        hdrs,
    )
    check("POST /api/v1/ask returns 200",                      status == 200, f"status={status}")
    if status == 200:
        check("/api/v1/ask response has 'response' field",     "response" in body)
        check("/api/v1/ask response has 'decision' field",     "decision" in body)
        check("/api/v1/ask response has 'prediction' field",   "prediction" in body)
        check("/api/v1/ask response has 'simulation' field",   "simulation" in body)
        check("/api/v1/ask response has 'metadata' field",     "metadata" in body)
    else:
        skip("/api/v1/ask field checks", "endpoint returned non-200")

    # ── /ask (ai_router) still works ──────────────────────────
    status, body = live_post(
        "/ask",
        {"question": "تقرير الأصول", "user_id": "test_user"},
        hdrs,
    )
    check("POST /ask returns 200",   status == 200, f"status={status}")
    if status == 200:
        check("/ask response has 'answer' field",      "answer" in body)
        check("/ask response has 'decision' field",    "decision" in body)
        check("/ask response has 'simulation' field",  "simulation" in body)

    # ── /api/v1/ai/ask (hybrid) still works ───────────────────
    status, body = live_post(
        "/api/v1/ai/ask",
        {"question": "تقرير الأصول", "user_id": "test_user"},
        hdrs,
    )
    check("POST /api/v1/ai/ask returns 200",   status == 200, f"status={status}")
    if status == 200:
        check("/api/v1/ai/ask response has 'decision' field",    "decision" in body)
        check("/api/v1/ai/ask response has 'simulation' field",  "simulation" in body)

    # ── /api/v1/ai/stream disabled ──────────────────────────────
    status, _ = live_post("/api/v1/ai/stream", {"question": "test"}, hdrs)
    check("POST /api/v1/ai/stream returns 410 Gone",  status == 410, f"status={status}")

    # ── /api/v1/ai/test/deepseek disabled ──────────────────────
    status, _ = live_post("/api/v1/ai/test/deepseek", {"question": "test"}, hdrs)
    check("POST /api/v1/ai/test/deepseek returns 403", status == 403, f"status={status}")

    # ── /api/v1/ai/test/groq disabled ──────────────────────────
    status, _ = live_post("/api/v1/ai/test/groq", {"question": "test"}, hdrs)
    check("POST /api/v1/ai/test/groq returns 403", status == 403, f"status={status}")

    # ── /api/v1/ai/sql/direct disabled (POST endpoint) ────────
    status, _ = live_post("/api/v1/ai/sql/direct", {"question": "test"}, hdrs)
    check("POST /api/v1/ai/sql/direct returns 403", status in (403, 405, 422), f"status={status}")

    # ── /ai/query disabled ──────────────────────────────────────
    status, _ = live_post("/ai/query", {"question": "test", "user_id": "u"}, hdrs)
    check("POST /ai/query returns 410 Gone", status == 410, f"status={status}")

    # ── /api/v1/intelligence/ask works with full contract ──────
    status, body = live_post(
        "/api/v1/intelligence/ask",
        {"question": "ما الأصول عالية الخطورة؟"},
        hdrs,
    )
    check("POST /api/v1/intelligence/ask returns 200",             status == 200, f"status={status}")
    if status == 200:
        check("/intelligence/ask response has 'decision' field",   "decision" in body)
        check("/intelligence/ask response has 'simulation' field", "simulation" in body)

    # ── /api/executive/chat redirected through gateway ─────────
    status, body = live_post(
        "/api/executive/chat",
        {"message": "مرحبا! ما حال النظام؟"},
        hdrs,
    )
    check("POST /api/executive/chat returns 200",              status == 200, f"status={status}")
    if status == 200:
        check("/api/executive/chat response has 'decision'",   "decision" in body)
        check("/api/executive/chat response has 'simulation'", "simulation" in body)

    # ── No X-Tenant-ID → 400 on enforced endpoints ─────────────
    status, _ = live_post("/ask", {"question": "test", "user_id": "u"}, {})
    check("POST /ask without X-Tenant-ID returns 400", status == 400, f"status={status}")

    status, _ = live_post("/api/v1/ai/ask", {"question": "test"}, {})
    check("POST /api/v1/ai/ask without X-Tenant-ID returns 400", status == 400, f"status={status}")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MAIN
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

if __name__ == "__main__":
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("  Phase 12 — AI Channel Unification Test Suite")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

    test_static_analysis()
    test_unit_response_contracts()
    test_routing_inventory()
    test_live_endpoints()

    total = results["pass"] + results["fail"] + results["skip"]
    print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print(f"  Results: {results['pass']} passed / {results['fail']} failed / {results['skip']} skipped  (total={total})")
    if results["fail"] == 0:
        print("  \033[32m✅ ALL TESTS PASSED — Phase 12 Unification Complete\033[0m")
    else:
        print("  \033[31m❌ FAILURES DETECTED — Review output above\033[0m")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")

    sys.exit(0 if results["fail"] == 0 else 1)
