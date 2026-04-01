"""Phase 11A — TrendEngine unit tests (no DB required, uses derive_sync)."""
import sys, asyncio
sys.path.insert(0, '.')

from ai_orchestrator.trend_engine import (
    TrendEngine,
    MIN_TRACES_FOR_TREND,
    TREND_WINDOW_DAYS,
    TREND_ELIGIBLE_INTENTS,
    TREND_INELIGIBLE_INTENTS,
)

e = TrendEngine()
results = []


def check(name, cond, detail=""):
    marker = "OK" if cond else "FAIL"
    results.append((name, cond))
    print(f"[{marker}] {name}  {detail}", flush=True)


# ─── T0: Insufficient history ───────────────────────────────────────────────
r = e.derive_sync([], "query")
check("T0_empty: trend=unknown", r["trend"] == "unknown", r["trend"])
check("T0_empty: engine=trend_engine_v1", r["engine"] == "trend_engine_v1", r["engine"])
check("T0_empty: grounded=True", r["grounded"] is True, str(r["grounded"]))

r = e.derive_sync([5, 5], "query")  # only 2 traces — still insufficient
check("T0_two_traces: trend=unknown", r["trend"] == "unknown", r["trend"])

# ─── T1: All zeros — persistent no-data ─────────────────────────────────────
r = e.derive_sync([0, 0, 0, 0], "query", "hospital")
check("T1_zeros: trend=stable", r["trend"] == "stable", r["trend"])
check("T1_zeros: basis has persistent_no_data", any("persistent_no_data" in b for b in r["basis"]), str(r["basis"]))

# ─── T2: Monotonically increasing ───────────────────────────────────────────
r = e.derive_sync([10, 15, 22, 30, 45], "query")
check("T2_increasing: trend=increasing", r["trend"] == "increasing", r["trend"])
check("T2_increasing: confidence=medium", r["confidence"] == "medium", r["confidence"])

# ─── T3: Monotonically decreasing ───────────────────────────────────────────
r = e.derive_sync([50, 40, 30, 20, 12], "query")
check("T3_decreasing: trend=decreasing", r["trend"] == "decreasing", r["trend"])

# ─── T4: Low variance → stable ──────────────────────────────────────────────
r = e.derive_sync([100, 102, 99, 101, 100], "query")
check("T4_stable: trend=stable", r["trend"] == "stable", r["trend"])
check("T4_stable: basis has mean", any("mean=" in b for b in r["basis"]), str(r["basis"]))

# ─── T5: Mixed pattern → unknown ────────────────────────────────────────────
r = e.derive_sync([10, 50, 5, 80, 2, 100], "query")
check("T5_mixed: trend=unknown", r["trend"] == "unknown", r["trend"])

# ─── T6: High confidence (>=10 traces) ──────────────────────────────────────
r = e.derive_sync([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], "query")
check("T6_high_conf: confidence=high", r["confidence"] == "high", r["confidence"])

# ─── T7: Ineligible intent guard (via derive_async — no DB) ─────────────────
async def test_ineligible():
    te = TrendEngine(db_pool=None)

    r = await te.derive_async("t1", "p1", "action", None)
    check("T7_ineligible_action: trend=unknown", r["trend"] == "unknown", r["trend"])
    check("T7_ineligible_action: engine=trend_engine_v1", r["engine"] == "trend_engine_v1", r["engine"])

    r = await te.derive_async("t1", "p1", "simulation", None)
    check("T7_ineligible_simulation: trend=unknown", r["trend"] == "unknown", r["trend"])

    # Eligible intent but no DB pool → unknown (graceful degradation)
    r = await te.derive_async("t1", "p1", "query", None)
    check("T7_no_pool: trend=unknown", r["trend"] == "unknown", r["trend"])

asyncio.run(test_ineligible())

# ─── T8: Intent set membership ──────────────────────────────────────────────
check("T8: query in ELIGIBLE", "query" in TREND_ELIGIBLE_INTENTS, str(TREND_ELIGIBLE_INTENTS))
check("T8: spatial_query in ELIGIBLE", "spatial_query" in TREND_ELIGIBLE_INTENTS)
check("T8: action in INELIGIBLE", "action" in TREND_INELIGIBLE_INTENTS)
check("T8: simulation in INELIGIBLE", "simulation" in TREND_INELIGIBLE_INTENTS)
check("T8: prediction in INELIGIBLE", "prediction" in TREND_INELIGIBLE_INTENTS)

# ─── T9: Confidence bands ────────────────────────────────────────────────────
check("T9: 3 traces → low", e._confidence(3) == "low", e._confidence(3))
check("T9: 4 traces → low", e._confidence(4) == "low", e._confidence(4))
check("T9: 5 traces → medium", e._confidence(5) == "medium", e._confidence(5))
check("T9: 9 traces → medium", e._confidence(9) == "medium", e._confidence(9))
check("T9: 10 traces → high", e._confidence(10) == "high", e._confidence(10))
check("T9: 50 traces → high", e._confidence(50) == "high", e._confidence(50))

# ─── T10: Math helpers ───────────────────────────────────────────────────────
check("T10_incr [1,2,3]", e._is_monotone_increasing([1, 2, 3]))
check("T10_incr [3,2,1] → False", not e._is_monotone_increasing([3, 2, 1]))
# [1,1,1] has no actual increase so helper returns False; full derive_sync returns "stable" via T4
check("T10_incr [1,1,1] (equal) → False (no net increase)", not e._is_monotone_increasing([1, 1, 1]))
check("T10_decr [3,2,1]", e._is_monotone_decreasing([3, 2, 1]))
check("T10_decr [1,2,3] → False", not e._is_monotone_decreasing([1, 2, 3]))
check("T10_variance_ratio zero → None", e._variance_ratio([0, 0, 0]) is None)
check("T10_variance_ratio stable", (e._variance_ratio([100, 101, 99, 100, 100]) or 1) < 0.05)
check("T10_variance_ratio volatile", (e._variance_ratio([10, 50, 5, 80]) or 0) > 0.10)

# ─── T11: Monotone tolerance (5%) ────────────────────────────────────────────
# A sequence with one small dip but clear upward direction — T4 won't fire because
# variance is high (wide spread), so T2 monotone check applies with ±5% tolerance.
# [10, 9, 50, 100]: 9 is 10% below 10 → naturally <tolerance for abs(tol)=max(1,0.5)=1
r = e.derive_sync([10, 9, 50, 100], "query")   # 9 is just 1 below 10 — within int tolerance=1
check("T11_tolerance: still increasing (high variance, dip within tolerance)", r["trend"] == "increasing", r["trend"])

# ─── T12: Output structure has all required keys ─────────────────────────────
r = e.derive_sync([5, 10, 15], "query")
for key in ("insight", "trend", "confidence", "basis", "engine", "grounded"):
    check(f"T12_keys: '{key}' present", key in r, str(list(r.keys())))

# ─── T13: Arabic insight sanity ──────────────────────────────────────────────
r = e.derive_sync([10, 20, 30], "query")
check("T13_arabic_insight: non-empty", bool(r["insight"].strip()), r["insight"])
# Should contain Arabic characters
has_arabic = any('\u0600' <= c <= '\u06ff' for c in r["insight"])
check("T13_arabic_insight: contains Arabic", has_arabic, r["insight"])

# ─── Summary ─────────────────────────────────────────────────────────────────
print()
passed = sum(1 for _, ok in results if ok)
total = len(results)
print("=" * 55)
print(f"  Phase 11A TrendEngine tests: {passed}/{total} passed")
print("=" * 55)

sys.exit(0 if passed == total else 1)
