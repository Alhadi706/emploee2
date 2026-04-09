"""
broker_integration.py
=====================
Spatiotemporal Context Broker — Internal Integration Service (Phase S9.1)

Calls the context broker from within the brain.
Uses a direct internal function call (not HTTP) when inside the same process,
falling back to a local HTTP call on port 7860 if the service is separate.

Flow:
  1. Receive a pre-assembled broker request body (from broker_request_builder)
  2. Call the broker's main logic directly (preferred) or via HTTP (fallback)
  3. Return a parsed BrokerResult with temporal/confidence metadata preserved

The return value is intentionally typed so that broker_merge.py can
consume it without caring about the raw broker HTTP response shape.
"""

import logging
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# ─── Result contract ───────────────────────────────────────────────────────────

@dataclass
class BrokerResult:
    """
    Parsed and validated broker response ready for brain merge.
    Preserves all source_type / temporal / confidence signals.
    """
    success:            bool
    request_id:         str = ""
    request_type:       str = ""
    scene_uid:          Optional[str] = None
    scene_date:         Optional[str] = None
    data_is_real:       Optional[bool] = None
    temporal_match:     str = "none"           # exact / near / approximate / historical / none
    temporal_match_ar:  str = "غير محدد"
    temporal_gap_days:  Optional[int] = None
    geometry_summary:   Optional[Dict] = None
    context_groups:     Dict[str, Any] = field(default_factory=dict)
    inferred_needs:     Optional[Dict] = None
    recommendations:    List[Dict] = field(default_factory=list)
    confidence:         str = "none"           # high / medium / low / none
    data_type:          str = "—"
    limitations:        List[str] = field(default_factory=list)
    brain_ready:        Optional[Dict] = None
    error:              Optional[str] = None
    latency_ms:         int = 0
    raw_indicators:     Dict[str, Any] = field(default_factory=dict)  # S10: raw ind dict

    @property
    def has_content(self) -> bool:
        return self.success and (bool(self.context_groups) or bool(self.geometry_summary))

    def temporal_quality_ar(self) -> str:
        return {
            "exact":       "ممتازة — نفس اليوم",
            "near":        "جيدة — أقل من أسبوعين",
            "approximate": "مقبولة — أقل من ثلاثة أشهر",
            "historical":  "ضعيفة — أكثر من ثلاثة أشهر",
            "none":        "غير متوفر",
        }.get(self.temporal_match, "غير محدد")


def _parse_broker_response(raw: Dict[str, Any]) -> BrokerResult:
    """
    Parse the raw broker dict into a typed BrokerResult.
    Preserves all source_type, temporal, and confidence metadata.
    Never raises — on any parsing error, returns a minimal result.
    """
    try:
        status = raw.get("status", "error")
        if status != "ok":
            return BrokerResult(
                success=False,
                error=raw.get("detail") or raw.get("message") or "broker returned non-ok status",
            )

        tc   = raw.get("temporal_context") or {}
        conf = raw.get("confidence_and_limitations") or {}

        return BrokerResult(
            success           = True,
            request_id        = raw.get("request_id", ""),
            request_type      = raw.get("request_type", ""),
            scene_uid         = tc.get("scene_uid"),
            scene_date        = tc.get("scene_date"),
            data_is_real      = tc.get("data_is_real"),
            temporal_match    = tc.get("match_class", "none"),
            temporal_match_ar = tc.get("match_class_ar", "غير محدد"),
            temporal_gap_days = tc.get("temporal_gap_days"),
            geometry_summary  = raw.get("geometry_summary"),
            context_groups    = raw.get("context_groups") or {},
            inferred_needs    = raw.get("inferred_needs"),
            recommendations   = raw.get("recommendations") or [],
            confidence        = conf.get("overall_confidence", "none"),
            data_type         = conf.get("data_type", "—"),
            limitations       = conf.get("limitations") or [],
            brain_ready       = raw.get("brain_ready"),
        )
    except Exception as e:
        logger.error(f"❌ [BROKER_INTEGRATION] parse error: {e}")
        return BrokerResult(success=False, error=str(e))


# ─── Direct internal call ──────────────────────────────────────────────────────

async def _call_broker_direct(
    body: Dict[str, Any],
    tenant_id: str,
) -> BrokerResult:
    """
    Call the broker directly using its own internal logic.
    This avoids the HTTP round-trip when both live in the same process.
    """
    t0 = time.time()
    try:
        # Import the router's core logic directly
        from routers.context_broker_router import (
            _conn, _find_best_scene, _get_indicators_for_scene,
            _ind_map, _build_vegetation_context, _build_water_context,
            _build_built_env_context, _build_thermal_context,
            _build_inferred_needs, _build_recommendations,
            _confidence_and_limitations, _geometry_summary,
            _assemble_brain_ready, _parse_date, _temporal_match_class,
            _temporal_match_ar, _centroid,
        )
        import uuid

        req_type  = body.get("request_type", "get_area_context")
        date_from = _parse_date(body.get("date_from"))
        date_to   = _parse_date(body.get("date_to"))
        fixed_uid = body.get("scene_uid")
        groups    = body.get("context_groups")

        # Geometry
        raw_geom = body.get("geometry")
        coords = None
        if raw_geom and isinstance(raw_geom, list):
            if raw_geom and isinstance(raw_geom[0], (list, tuple)):
                coords = [(float(p[0]), float(p[1])) for p in raw_geom]

        geom_summary = _geometry_summary(coords) if coords else None

        conn = await _conn()
        try:
            from datetime import date as date_cls
            if fixed_uid:
                scene_row = await conn.fetchrow(
                    "SELECT scene_uid, acquisition_date, is_simulated, cloud_cover_pct AS cloud_coverage "
                    "FROM satellite_intelligence.scenes WHERE scene_uid=$1",
                    fixed_uid,
                )
                scene = dict(scene_row) if scene_row else None
            else:
                scene = await _find_best_scene(conn, date_from, date_to)

            from datetime import date as _date
            acq = scene["acquisition_date"] if scene else None
            if acq and (date_from or date_to):
                ref = date_from or date_to
                gap = abs((acq - ref).days)
                match_cls = _temporal_match_class(gap)
            else:
                gap = None
                match_cls = "exact" if fixed_uid else "none"

            temporal_context = {
                "scene_uid":           scene["scene_uid"] if scene else None,
                "scene_date":          acq.isoformat() if acq else None,
                "requested_date_from": date_from.isoformat() if date_from else None,
                "requested_date_to":   date_to.isoformat()   if date_to   else None,
                "temporal_gap_days":   gap,
                "match_class":         match_cls,
                "match_class_ar":      _temporal_match_ar(match_cls),
                "data_is_real":        not scene.get("is_simulated", True) if scene else None,
                "source_type":         "observed",
                "note":                "مُحدَّد داخلياً من الدماغ",
            }

            ind_rows = await _get_indicators_for_scene(conn, scene["scene_uid"]) if scene else []
            ind      = _ind_map(ind_rows)

            want  = set(groups) if groups else None
            ctx_groups: Dict[str, Any] = {}

            def want_group(gid: str) -> bool:
                return want is None or gid in want

            if want_group("vegetation"):
                ctx_groups["vegetation"]        = _build_vegetation_context(ind)
            if want_group("water"):
                ctx_groups["water"]             = _build_water_context(ind)
            if want_group("built_environment"):
                ctx_groups["built_environment"] = _build_built_env_context(ind)
            if want_group("thermal"):
                ctx_groups["thermal"]           = _build_thermal_context(ind)

            area_km2 = geom_summary["area_km2"] if geom_summary else 0.0
            needs    = _build_inferred_needs(ind, area_km2, has_scene=bool(scene))
            recs     = _build_recommendations(
                ind, area_km2,
                "simulated" if scene and scene.get("is_simulated") else "real"
            )
            conf_obj = _confidence_and_limitations(scene, ind, coords)
            req_id   = str(uuid.uuid4())[:8]

            brain    = _assemble_brain_ready(
                req_id, req_type, geom_summary,
                temporal_context, ctx_groups, needs, recs, conf_obj
            )

            raw_response = {
                "request_id":               req_id,
                "status":                   "ok",
                "request_type":             req_type,
                "geometry_summary":         geom_summary,
                "temporal_context":         temporal_context,
                "context_groups":           ctx_groups,
                "inferred_needs":           needs,
                "recommendations":          recs,
                "confidence_and_limitations": conf_obj,
                "brain_ready":              brain,
            }

        finally:
            await conn.close()

        result = _parse_broker_response(raw_response)
        result.latency_ms = int((time.time() - t0) * 1000)
        result.raw_indicators = ind  # S10: expose raw ind dict for QI/deficit computation
        return result

    except Exception as e:
        logger.error(f"❌ [BROKER_INTEGRATION] direct call failed: {e}")
        return BrokerResult(success=False, error=str(e), latency_ms=int((time.time()-t0)*1000))


async def _call_broker_http(
    body: Dict[str, Any],
    tenant_id: str,
) -> BrokerResult:
    """HTTP fallback call to the broker at localhost:7860."""
    t0 = time.time()
    try:
        import aiohttp
        url = "http://localhost:7860/api/v1/context-broker/request"
        headers = {
            "Content-Type":  "application/json",
            "X-Tenant-ID":   tenant_id,
        }
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=body, headers=headers, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                raw = await resp.json()
        result = _parse_broker_response(raw)
        result.latency_ms = int((time.time() - t0) * 1000)
        return result
    except Exception as e:
        logger.error(f"❌ [BROKER_INTEGRATION] HTTP call failed: {e}")
        return BrokerResult(success=False, error=str(e), latency_ms=int((time.time()-t0)*1000))


# ─── Public entry point ────────────────────────────────────────────────────────

async def call_broker(
    body: Dict[str, Any],
    tenant_id: str,
    prefer_direct: bool = True,
) -> BrokerResult:
    """
    Call the context broker with the assembled request body.

    prefer_direct=True (default): uses direct function call (same process, fastest)
    prefer_direct=False: uses HTTP call (for testing or cross-process deployment)
    """
    if prefer_direct:
        result = await _call_broker_direct(body, tenant_id)
        if result.success:
            logger.info(
                f"✅ [BROKER_INTEGRATION] direct call OK "
                f"scene={result.scene_uid} match={result.temporal_match} "
                f"groups={list(result.context_groups.keys())} "
                f"latency={result.latency_ms}ms"
            )
            return result
        logger.warning(f"⚠️ [BROKER_INTEGRATION] direct call failed, trying HTTP fallback: {result.error}")

    result = await _call_broker_http(body, tenant_id)
    if result.success:
        logger.info(f"✅ [BROKER_INTEGRATION] HTTP fallback OK latency={result.latency_ms}ms")
    else:
        logger.error(f"❌ [BROKER_INTEGRATION] both direct+HTTP failed: {result.error}")
    return result
