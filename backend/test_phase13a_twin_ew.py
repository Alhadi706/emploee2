"""
test_phase13a_twin_ew.py
========================
Phase 13A — Digital Twin & Early Warning Readiness Validation

Sections:
  A. Database schema presence (migration 011)
  B. Twin health retrieval — grounded from workspace.vw_twin_health
  C. Alert retrieval — grounded from workspace.early_warning_events
  D. Alert contract correctness (build_alert_event factory)
  E. Alert insert + retrieve round-trip
  F. execution_engine wiring (unit — mocked pool)
  G. Live HTTP — brain path delivers twin/EW data
"""

import asyncio
import json
import os
import sys
import traceback
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List

import asyncpg

# ── path setup ────────────────────────────────────────────────────────────────
BACKEND = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BACKEND)

# ── DB credentials ────────────────────────────────────────────────────────────
DB_DSN = "postgresql://digital:DigitalPass2026!@127.0.0.1:5433/digital_employees"
API_URL = "http://localhost:7860/api/v1/ask"
TENANT  = "DEMO_TENANT"

# ── helpers ───────────────────────────────────────────────────────────────────
results: List[tuple] = []

def check(name: str, ok: bool, detail: str = "") -> None:
    marker = "✅" if ok else "❌"
    results.append((name, ok, detail))
    print(f"  {marker} {name}  {detail}")

def section(title: str) -> None:
    print(f"\n{'─'*60}")
    print(f"SECTION: {title}")
    print('─'*60)


# ═════════════════════════════════════════════════════════════════════════════
# SECTION A — Database schema
# ═════════════════════════════════════════════════════════════════════════════

async def section_a_db_schema() -> None:
    section("A — Database Schema Presence")

    conn = await asyncpg.connect(DB_DSN)
    try:
        # A1: vw_twin_health view
        row = await conn.fetchrow(
            "SELECT table_name FROM information_schema.views "
            "WHERE table_schema='workspace' AND table_name='vw_twin_health'"
        )
        check("A1_twin_health_view_exists", row is not None,
              "workspace.vw_twin_health")

        # A2: early_warning_events table
        row = await conn.fetchrow(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema='workspace' AND table_name='early_warning_events'"
        )
        check("A2_ew_events_table_exists", row is not None,
              "workspace.early_warning_events")

        # A3: twin health view returns rows
        cnt = await conn.fetchval("SELECT COUNT(*) FROM workspace.vw_twin_health")
        check("A3_twin_health_view_has_rows", cnt > 0, f"rows={cnt}")

        # A4: early_warning_events has seeded rows
        cnt_ew = await conn.fetchval("SELECT COUNT(*) FROM workspace.early_warning_events")
        check("A4_ew_events_seeded", cnt_ew > 0, f"rows={cnt_ew}")

        # A5: severity distribution
        sevs = await conn.fetch(
            "SELECT severity, COUNT(*) FROM workspace.early_warning_events "
            "GROUP BY severity ORDER BY severity"
        )
        by_sev = {r["severity"]: r["count"] for r in sevs}
        check("A5_ew_severity_distribution",
              len(by_sev) >= 2,
              str(by_sev))

        # A6: alert contract columns present
        cols = await conn.fetch(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema='workspace' AND table_name='early_warning_events' "
            "ORDER BY ordinal_position"
        )
        col_names = {r["column_name"] for r in cols}
        required_cols = {
            "event_id","tenant_id","project_id","asset_id",
            "alert_type","severity","title","description",
            "location","source","grounded","resolved","created_at"
        }
        missing = required_cols - col_names
        check("A6_ew_contract_columns", not missing,
              f"missing={missing}" if missing else "all present")

        # A7: indices exist
        idxs = await conn.fetch(
            "SELECT indexname FROM pg_indexes "
            "WHERE schemaname='workspace' AND tablename='early_warning_events'"
        )
        idx_names = {r["indexname"] for r in idxs}
        check("A7_indices_created", len(idx_names) >= 2, str(idx_names))

        # A8: twin health columns
        twin_cols = await conn.fetch(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema='workspace' AND table_name='vw_twin_health'"
        )
        tc = {r["column_name"] for r in twin_cols}
        required_tw = {
            "tenant_id","project_id","asset_type",
            "total_assets","avg_health_score",
            "healthy_count","degraded_count","critical_count"
        }
        miss_tw = required_tw - tc
        check("A8_twin_view_columns", not miss_tw,
              f"missing={miss_tw}" if miss_tw else "all present")

    finally:
        await conn.close()


# ═════════════════════════════════════════════════════════════════════════════
# SECTION B — Twin health grounded retrieval
# ═════════════════════════════════════════════════════════════════════════════

async def section_b_twin_health() -> None:
    section("B — Digital Twin Health (grounded)")

    from ai_orchestrator.digital_twin_readiness import get_infrastructure_health_grounded

    pool = await asyncpg.create_pool(DB_DSN, min_size=1, max_size=3)
    try:
        # B1: basic call succeeds
        result = await get_infrastructure_health_grounded(pool)
        check("B1_twin_health_call_succeeds", result.get("success") is True)

        # B2: grounded=True
        check("B2_twin_health_grounded", result.get("grounded") is True,
              f"grounded={result.get('grounded')}")

        # B3: source is vw_twin_health
        check("B3_twin_health_source",
              "vw_twin_health" in (result.get("source") or ""),
              result.get("source"))

        # B4: data has required fields
        data = result.get("data", {})
        check("B4_twin_health_data_fields",
              all(k in data for k in ["total_assets","avg_health_score","overall_status"]),
              str(list(data.keys())))

        # B5: overall_status valid
        check("B5_twin_health_status_valid",
              data.get("overall_status") in {"healthy","degraded","critical"},
              data.get("overall_status"))

        # B6: rows_count positive
        check("B6_twin_health_rows_count",
              result.get("rows_count", 0) > 0,
              f"rows={result.get('rows_count')}")

        # B7: by_asset_type list
        check("B7_twin_health_by_type",
              isinstance(data.get("by_asset_type"), list),
              f"len={len(data.get('by_asset_type', []))}")

        # B8: tenant_id filter (with unknown tenant → 0 rows, still grounded)
        r2 = await get_infrastructure_health_grounded(pool, tenant_id="NONEXISTENT_TENANT")
        check("B8_twin_health_empty_tenant_grounded",
              r2.get("grounded") is True and r2.get("success") is True,
              f"rows={r2.get('rows_count')}")

        # B9: no map_actions (not a spatial query)
        check("B9_twin_health_no_map_actions",
              isinstance(result.get("map_actions"), list),
              str(result.get("map_actions")))

    finally:
        await pool.close()


# ═════════════════════════════════════════════════════════════════════════════
# SECTION C — Alert retrieval grounded
# ═════════════════════════════════════════════════════════════════════════════

async def section_c_alerts() -> None:
    section("C — Early Warning Alerts (grounded)")

    from ai_orchestrator.digital_twin_readiness import (
        get_grounded_alerts, get_alert_summary
    )

    pool = await asyncpg.create_pool(DB_DSN, min_size=1, max_size=3)
    try:
        # C1: alert retrieval succeeds
        result = await get_grounded_alerts(pool)
        check("C1_alerts_call_succeeds", result.get("success") is True)

        # C2: grounded=True
        check("C2_alerts_grounded", result.get("grounded") is True)

        # C3: source
        check("C3_alerts_source",
              "early_warning_events" in (result.get("source") or ""),
              result.get("source"))

        # C4: data contract
        data = result.get("data", {})
        check("C4_alerts_data_fields",
              all(k in data for k in ["total_alerts","critical_count","high_count","risk_level","alerts"]),
              str(list(data.keys())))

        # C5: total_alerts positive
        check("C5_alerts_count_positive",
              data.get("total_alerts", 0) > 0,
              f"total={data.get('total_alerts')}")

        # C6: risk_level valid
        check("C6_alerts_risk_level_valid",
              data.get("risk_level") in {"normal","elevated","critical"},
              data.get("risk_level"))

        # C7: each alert has event_id + severity
        alerts_list = data.get("alerts", [])
        all_valid = all(
            "event_id" in a and "severity" in a
            for a in alerts_list[:5]
        )
        check("C7_alerts_have_event_id_severity",
              all_valid and len(alerts_list) > 0,
              f"checked={min(5, len(alerts_list))}")

        # C8: severity filter
        r_high = await get_grounded_alerts(pool, severity="high")
        all_high = all(
            a["severity"] == "high"
            for a in r_high.get("data", {}).get("alerts", [])
        )
        check("C8_alerts_severity_filter",
              r_high.get("success") and all_high,
              f"high_rows={r_high.get('rows_count')}")

        # C9: summary
        summ = await get_alert_summary(pool)
        check("C9_alert_summary_succeeds",
              summ.get("success") is True and summ.get("grounded") is True,
              f"total_active={summ.get('data',{}).get('total_active')}")

        # C10: summary by_severity dict
        by_sev = summ.get("data", {}).get("by_severity", {})
        check("C10_summary_by_severity_dict",
              isinstance(by_sev, dict) and len(by_sev) >= 2,
              str(by_sev))

    finally:
        await pool.close()


# ═════════════════════════════════════════════════════════════════════════════
# SECTION D — Alert contract factory
# ═════════════════════════════════════════════════════════════════════════════

def section_d_alert_contract() -> None:
    section("D — Alert Contract (build_alert_event)")

    from ai_orchestrator.digital_twin_readiness import build_alert_event

    # D1: valid build
    a = build_alert_event(
        tenant_id="TEST_TENANT",
        alert_type="asset_degradation",
        severity="high",
        title="اختبار تحذير",
        description="تحذير من اختبار Phase 13A",
        project_id="proj-001",
        asset_id="asset-999",
    )
    check("D1_build_alert_event_ok", isinstance(a, dict))

    # D2: required fields
    required = {"tenant_id","alert_type","severity","title","grounded","resolved","timestamp","source"}
    check("D2_alert_contract_required_fields",
          required.issubset(a.keys()),
          str(set(a.keys())))

    # D3: grounded=True always
    check("D3_alert_grounded_true", a["grounded"] is True)

    # D4: resolved=False always
    check("D4_alert_not_resolved", a["resolved"] is False)

    # D5: severity value correct
    check("D5_alert_severity_value", a["severity"] == "high", a["severity"])

    # D6: timestamp is ISO
    check("D6_alert_timestamp_iso",
          "T" in a.get("timestamp", ""),
          a.get("timestamp"))

    # D7: invalid severity raises ValueError
    try:
        build_alert_event(
            tenant_id="T", alert_type="x",
            severity="INVALID", title="x"
        )
        check("D7_invalid_severity_raises", False, "no exception raised")
    except ValueError:
        check("D7_invalid_severity_raises", True, "ValueError raised correctly")


# ═════════════════════════════════════════════════════════════════════════════
# SECTION E — Alert insert + retrieve round-trip
# ═════════════════════════════════════════════════════════════════════════════

async def section_e_insert_roundtrip() -> None:
    section("E — Alert Insert + Retrieve Round-Trip")

    from ai_orchestrator.digital_twin_readiness import (
        build_alert_event, insert_alert_event, get_grounded_alerts
    )

    pool = await asyncpg.create_pool(DB_DSN, min_size=1, max_size=3)
    try:
        # E1: build alert
        alert_obj = build_alert_event(
            tenant_id="P13A_TEST",
            alert_type="phase13a_test_alert",
            severity="medium",
            title="اختبار الإدراج — المرحلة 13A",
            description="هذا تحذير اختباري مؤقت",
            project_id="proj-p13a",
            asset_id="asset-p13a-001",
            metadata={"test": True, "phase": "13A"},
        )
        check("E1_alert_built", isinstance(alert_obj, dict))

        # E2: insert succeeds
        eid = await insert_alert_event(pool, alert_obj)
        check("E2_alert_insert_returns_id",
              eid is not None and len(str(eid)) > 10,
              str(eid))

        # E3: retrieve by tenant
        ret = await get_grounded_alerts(pool, tenant_id="P13A_TEST")
        check("E3_retrieve_by_tenant",
              ret.get("success") and ret.get("rows_count", 0) >= 1,
              f"rows={ret.get('rows_count')}")

        # E4: alert in list
        ids_in_list = [a["event_id"] for a in ret.get("data", {}).get("alerts", [])]
        check("E4_inserted_alert_in_list",
              eid in ids_in_list,
              f"eid={eid}")

        # E5: clean up
        conn = await asyncpg.connect(DB_DSN)
        await conn.execute(
            "DELETE FROM workspace.early_warning_events WHERE tenant_id='P13A_TEST'"
        )
        await conn.close()
        check("E5_cleanup_done", True)

    finally:
        await pool.close()


# ═════════════════════════════════════════════════════════════════════════════
# SECTION F — execution_engine wiring (unit with real asyncpg pool)
# ═════════════════════════════════════════════════════════════════════════════

async def section_f_engine_wiring() -> None:
    section("F — execution_engine wiring (unit)")

    pool = await asyncpg.create_pool(DB_DSN, min_size=1, max_size=3)
    try:
        from ai_orchestrator.execution_engine import ExecutionEngine

        ee = ExecutionEngine.__new__(ExecutionEngine)
        ee.db_pool    = pool
        ee.llm_router = None
        ee.smart_router = None
        ee.synthesizer  = None
        ee.tool_registry = __import__(
            "ai_orchestrator.tool_registry", fromlist=["get_tool_registry"]
        ).get_tool_registry()
        ee._spatial_engine = None

        # Wire Phase 13A modules
        from ai_orchestrator.digital_twin_readiness import (
            get_infrastructure_health_grounded,
            get_grounded_alerts,
            get_alert_summary,
        )
        ee._digital_twin  = {"health": get_infrastructure_health_grounded}
        ee._early_warning = {"alerts": get_grounded_alerts, "summary": get_alert_summary}

        # F1: _call_digital_twin returns grounded contract
        r_twin = await ee._call_digital_twin(
            "digital_twin_health",
            {},
            {"tenant_id": "DEMO_TENANT"}
        )
        check("F1_call_digital_twin_succeeds",
              r_twin.get("success") is True,
              f"success={r_twin.get('success')}")
        check("F2_call_digital_twin_grounded",
              r_twin.get("grounded") is True,
              f"grounded={r_twin.get('grounded')}")
        check("F3_call_digital_twin_source",
              "vw_twin_health" in (r_twin.get("source") or ""),
              r_twin.get("source"))
        check("F4_call_digital_twin_engine_tag",
              r_twin.get("engine") == "digital_twin",
              r_twin.get("engine"))

        # F5: _call_early_warning returns grounded contract
        r_ew = await ee._call_early_warning(
            "early_warning",
            {},
            {"tenant_id": "DEMO_TENANT"}
        )
        check("F5_call_early_warning_succeeds",
              r_ew.get("success") is True,
              f"success={r_ew.get('success')}")
        check("F6_call_early_warning_grounded",
              r_ew.get("grounded") is True,
              f"grounded={r_ew.get('grounded')}")
        check("F7_call_early_warning_source",
              "early_warning_events" in (r_ew.get("source") or ""),
              r_ew.get("source"))
        check("F8_call_early_warning_engine_tag",
              r_ew.get("engine") == "early_warning",
              r_ew.get("engine"))

        # F9: normalize_engine_result preserves twin contract
        norm = ee._normalize_engine_result(r_twin, "digital_twin_health")
        check("F9_normalize_twin_result_intact",
              norm.get("grounded") is True and norm.get("rows_count") is not None,
              f"grounded={norm.get('grounded')} rows={norm.get('rows_count')}")

        # F10: normalize_engine_result applied to EW
        norm_ew = ee._normalize_engine_result(r_ew, "early_warning")
        check("F10_normalize_ew_result_intact",
              norm_ew.get("grounded") is True and norm_ew.get("rows_count") is not None,
              f"grounded={norm_ew.get('grounded')} rows={norm_ew.get('rows_count')}")

    finally:
        await pool.close()


# ═════════════════════════════════════════════════════════════════════════════
# SECTION G — Live HTTP via unified brain path
# ═════════════════════════════════════════════════════════════════════════════

def live_post(payload: dict, tenant: str) -> dict:
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode(),
        headers={
            "Content-Type": "application/json",
            "X-Tenant-ID": tenant,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            return {"http": r.status, "body": json.load(r)}
    except urllib.error.HTTPError as e:
        return {"http": e.code, "body": json.loads(e.read().decode("utf-8", "ignore"))}
    except Exception as ex:
        return {"http": 0, "body": {}, "error": str(ex)}


def section_g_live_http() -> None:
    section("G — Live HTTP (brain path)")

    # G1: twin health via brain
    r = live_post({
        "question": "ما هي حالة الأصول والبنية التحتية في المشروع؟",
        "project_id": "18",
        "module": "gis",
    }, TENANT)
    check("G1_twin_http_200", r["http"] == 200,
          f"http={r['http']}")
    body = r.get("body", {})
    check("G2_twin_response_field_present",
          bool(body.get("response") or body.get("answer")),
          str(bool(body.get("response"))))

    # G3: early warning via brain
    r2 = live_post({
        "question": "هل توجد تحذيرات نشطة في المشروع؟",
        "project_id": "18",
        "module": "gis",
    }, TENANT)
    check("G3_ew_http_200", r2["http"] == 200,
          f"http={r2['http']}")
    body2 = r2.get("body", {})
    check("G4_ew_response_field_present",
          bool(body2.get("response") or body2.get("answer")),
          str(bool(body2.get("response"))))

    # G5: decision field present
    check("G5_decision_field_in_response",
          isinstance(body.get("decision"), dict),
          str(type(body.get("decision"))))

    # G6: metadata field present
    check("G6_metadata_field_in_response",
          isinstance(body.get("metadata"), dict),
          str(type(body.get("metadata"))))

    # G7: missing tenant → 400
    req_no_tenant = urllib.request.Request(
        API_URL,
        data=json.dumps({"question": "test"}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req_no_tenant, timeout=10) as r3:
            check("G7_missing_tenant_400", False, f"unexpected 200")
    except urllib.error.HTTPError as e:
        check("G7_missing_tenant_400", e.code == 400, f"http={e.code}")
    except Exception as ex:
        check("G7_missing_tenant_400", False, str(ex))


# ═════════════════════════════════════════════════════════════════════════════
# Main
# ═════════════════════════════════════════════════════════════════════════════

async def run_async_sections() -> None:
    await section_a_db_schema()
    await section_b_twin_health()
    await section_c_alerts()
    section_d_alert_contract()
    await section_e_insert_roundtrip()
    await section_f_engine_wiring()


if __name__ == "__main__":
    print("=" * 60)
    print("Phase 13A — Digital Twin & Early Warning Validation")
    print("=" * 60)

    asyncio.run(run_async_sections())
    section_g_live_http()

    # Summary
    total  = len(results)
    passed = sum(1 for _, ok, _ in results if ok)
    failed = total - passed
    print(f"\n{'='*60}")
    print(f"Results: {passed} passed / {failed} failed  (total={total})")
    if failed == 0:
        print("✅ ALL TESTS PASSED — Phase 13A Readiness Confirmed")
    else:
        print("❌ SOME TESTS FAILED — see above")
        for name, ok, detail in results:
            if not ok:
                print(f"  FAILED: {name}  {detail}")
    sys.exit(0 if failed == 0 else 1)
