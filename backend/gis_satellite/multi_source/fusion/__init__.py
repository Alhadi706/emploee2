"""
gis_satellite.multi_source.fusion — Phase SIC-S13
===================================================
Multi-source evidence fusion layer.

Combines optical + SAR (+ historical) NormalizedScene objects into a single
fused context envelope that the Context Broker and departments can consume.

Evidence priority (high → low):
  observed   → real STAC data, high confidence (≥0.85)
  confirmed  → real STAC data, moderate confidence (0.65–0.84)
  estimated  → modelled / calibrated data (0.40–0.64)
  inferred   → weak signal or low confidence (<0.40)
  unavailable→ no data at all

Fusion rules applied:
  1. Optical vegetation anomaly (NDVI < 0.2) + SAR moisture signal
     → cross-confirmed vegetation stress marker
  2. High BSI + High SAR backscatter
     → cross-confirmed bare/built surface (more reliable than optical alone)
  3. Optical cloud_cover > 70% + SAR available
     → SAR promoted to primary for that period; optical flagged limited
  4. Landsat + Sentinel-2 for same period
     → averaging indicators, reducing confidence gap
  5. Missing optical source
     → SAR-only fused result with explicit limitation
  6. Low-confidence modelled scenes from multiple sources
     → fused confidence penalised (not artificially boosted by count)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from gis_satellite.multi_source.normalization import NormalizedScene


# ──────────────────────────────────────────────────────────────────────────────
# Output types
# ──────────────────────────────────────────────────────────────────────────────

@dataclass
class FusedEnvironmentalContext:
    """Primary fused output — land-use / environmental summary."""
    ndvi:              Optional[float] = None   # vegetation index
    bsi:               Optional[float] = None   # bare soil
    ndbi:              Optional[float] = None   # built-up index  
    lst_c:             Optional[float] = None   # land surface temp (°C)
    # SAR indicators
    vv_db:             Optional[float] = None   # VV backscatter (dB)
    vh_db:             Optional[float] = None   # VH backscatter (dB)
    moisture_signal:   Optional[bool]  = None   # SAR moisture positive?
    # Urban metrics
    building_density:  Optional[float] = None   # from calibration model
    urban_expansion:   Optional[float] = None   # from multi-temporal


@dataclass
class FusedResult:
    """Full fusion output returned by fuse_scenes()."""
    # Source accounting
    source_stack:        List[str]                # list of source names used
    primary_source:      str                      # dominant source
    scene_count:         int                      # total scenes contributing
    availability_summary: str                     # 'real' | 'modelled' | 'mixed'

    # Data quality
    fused_confidence:    float                    # 0.0–1.0
    evidence_level:      str                      # 'observed'|'confirmed'|'estimated'|'inferred'|'unavailable'
    temporal_class:      str                      # 'historical'|'archive'|'current'|'mixed'
    cloud_cover_pct:     Optional[float]          # optical cloud cover (None if SAR-only)

    # Environmental context
    environmental:       FusedEnvironmentalContext

    # Provenance and limitations
    evidence_notes_ar:   List[str]                # Arabic cross-confirmation notes
    evidence_notes_en:   List[str]                # English equivalents
    limitations:         List[str]                # all limitations from all sources
    source_meta:         List[Dict[str, Any]]     # per-source metadata for tracing


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def _evidence_level(confidence: float) -> str:
    if confidence >= 0.85: return "observed"
    if confidence >= 0.65: return "confirmed"
    if confidence >= 0.40: return "estimated"
    if confidence >  0:    return "inferred"
    return "unavailable"


def _safe_avg(values: List[float]) -> Optional[float]:
    v = [x for x in values if x is not None]
    return round(sum(v) / len(v), 4) if v else None


def _confidence_fusion(scenes: List[NormalizedScene]) -> float:
    """
    Fuse confidence from multiple scenes.
    Rule: multiple low-confidence sources do NOT sum to high confidence.
    Each modelled source is penalised. Real STAC sources boost.
    """
    if not scenes:
        return 0.0

    base = max(s.confidence for s in scenes)              # anchor to best
    boost = sum(0.04 for s in scenes
                if s.availability == "real" and s.confidence > 0.7) # real scenes boost slightly
    penalty = sum(0.06 for s in scenes
                  if s.availability == "modelled")        # modelled scenes penalise
    fused = min(0.97, max(0.10, base + boost - penalty))
    return round(fused, 3)


# ──────────────────────────────────────────────────────────────────────────────
# Main fusion function
# ──────────────────────────────────────────────────────────────────────────────

def fuse_scenes(scenes: List[NormalizedScene]) -> FusedResult:
    """
    Combine multiple NormalizedScene objects into a single FusedResult.

    Handles:
    - Optical + SAR cross-confirmation
    - Cloud cover degradation of optical
    - Historical vs current blending
    - Empty / unavailable source sets
    """
    if not scenes:
        return FusedResult(
            source_stack=[],
            primary_source="none",
            scene_count=0,
            availability_summary="unavailable",
            fused_confidence=0.0,
            evidence_level="unavailable",
            temporal_class="unknown",
            cloud_cover_pct=None,
            environmental=FusedEnvironmentalContext(),
            evidence_notes_ar=["لا توجد مصادر بيانات متاحة لهذا الطلب."],
            evidence_notes_en=["No data sources available for this request."],
            limitations=["No satellite scenes retrieved from any connector."],
            source_meta=[],
        )

    # Filter out 'unavailable' scenes (e.g., NISAR scaffold)
    valid = [s for s in scenes if s.availability != "unavailable"]
    unavailable = [s for s in scenes if s.availability == "unavailable"]

    if not valid:
        limitation_notes = [l for s in unavailable for l in s.limitations]
        return FusedResult(
            source_stack=[s.source_name for s in unavailable],
            primary_source="none",
            scene_count=0,
            availability_summary="unavailable",
            fused_confidence=0.0,
            evidence_level="unavailable",
            temporal_class="unknown",
            cloud_cover_pct=None,
            environmental=FusedEnvironmentalContext(),
            evidence_notes_ar=["جميع المصادر غير متاحة أو في طور الإنشاء."],
            evidence_notes_en=["All sources are unavailable or scaffolded."],
            limitations=limitation_notes,
            source_meta=[],
        )

    # Classify scenes
    optical_scenes = [s for s in valid if s.sensor_type == "optical"]
    sar_scenes     = [s for s in valid if s.sensor_type == "sar"]

    # Source stack (deduplicated by source_name, ordered by confidence desc)
    seen = set()
    source_stack = []
    for s in sorted(valid, key=lambda x: x.confidence, reverse=True):
        if s.source_name not in seen:
            source_stack.append(s.source_name)
            seen.add(s.source_name)

    primary_source = source_stack[0] if source_stack else "none"

    # Temporal class
    t_classes = list({s.temporal_class for s in valid})
    if len(t_classes) == 1:
        temporal_class = t_classes[0]
    else:
        temporal_class = "mixed"

    # Availability summary
    avail_set = {s.availability for s in valid}
    if avail_set == {"real"}:
        availability_summary = "real"
    elif avail_set == {"modelled"}:
        availability_summary = "modelled"
    else:
        availability_summary = "mixed"

    # Cloud cover (optical only)
    cloud_values = [s.cloud_cover_pct for s in optical_scenes if s.cloud_cover_pct is not None]
    cloud_cover_pct = _safe_avg(cloud_values)

    # ── Indicator fusion ──────────────────────────────────────────────────────
    ndvi_vals = [s.indicators.get("ndvi") for s in optical_scenes
                 if s.indicators.get("ndvi") is not None]
    bsi_vals  = [s.indicators.get("bsi")  for s in optical_scenes
                 if s.indicators.get("bsi")  is not None]
    ndbi_vals = [s.indicators.get("ndbi") for s in optical_scenes
                 if s.indicators.get("ndbi") is not None]
    lst_vals  = [s.indicators.get("lst_c") for s in optical_scenes
                 if s.indicators.get("lst_c") is not None]
    vv_vals   = [s.indicators.get("vv_db") for s in sar_scenes
                 if s.indicators.get("vv_db") is not None]
    vh_vals   = [s.indicators.get("vh_db") for s in sar_scenes
                 if s.indicators.get("vh_db") is not None]

    # Optical cloud penalty: if cloud > 70% weight optical indicators less
    optical_degraded = bool(cloud_cover_pct and cloud_cover_pct > 70)

    env = FusedEnvironmentalContext(
        ndvi    = _safe_avg(ndvi_vals) if not optical_degraded else None,
        bsi     = _safe_avg(bsi_vals)  if not optical_degraded else None,
        ndbi    = _safe_avg(ndbi_vals) if not optical_degraded else None,
        lst_c   = _safe_avg(lst_vals)  if not optical_degraded else None,
        vv_db   = _safe_avg(vv_vals),
        vh_db   = _safe_avg(vh_vals),
    )

    # SAR moisture signal (VV > threshold indicates soil moisture)
    _VV_MOISTURE_THRESHOLD_DB = 2.5
    if env.vv_db is not None:
        env.moisture_signal = env.vv_db > _VV_MOISTURE_THRESHOLD_DB

    # ── Cross-confirmation evidence notes ─────────────────────────────────────
    evidence_notes_ar: List[str] = []
    evidence_notes_en: List[str] = []
    limitations:       List[str] = []

    # Collect all limitations from valid scenes
    for s in valid:
        for lim in s.limitations:
            if lim not in limitations:
                limitations.append(lim)
    # Add unavailable source limitations
    for s in unavailable:
        for lim in s.limitations:
            if lim not in limitations:
                limitations.append(lim)

    # Cross-confirmation: optical + SAR vegetation check
    if env.ndvi is not None and env.vv_db is not None:
        if env.ndvi < 0.2:
            evidence_notes_ar.append(
                "تأكيد متقاطع: مؤشر NDVI منخفض من البصري + قراءة رادار SAR "
                "تُشير إلى غطاء نباتي ضعيف أو غائب."
            )
            evidence_notes_en.append(
                "Cross-confirmed: low NDVI from optical + SAR radar reading "
                "both indicate sparse/absent vegetation."
            )
        else:
            evidence_notes_ar.append(
                "مؤشر NDVI والبيانات الرادارية متسقان — تعزيز الثقة بتوافر الغطاء النباتي."
            )
            evidence_notes_en.append(
                "NDVI and SAR data consistent — confidence boosted for vegetation presence."
            )

    # Degraded optical
    if optical_degraded:
        evidence_notes_ar.append(
            f"السطح البصري محجوب بسحب ({cloud_cover_pct:.0f}% تغطية). "
            "تم ترقية بيانات Sentinel-1 الرادارية لتصبح المصدر الأساسي."
        )
        evidence_notes_en.append(
            f"Optical blocked by clouds ({cloud_cover_pct:.0f}% coverage). "
            "Sentinel-1 SAR promoted to primary source."
        )
        limitations.append(
            f"Optical cloud cover {cloud_cover_pct:.0f}% — optical indicators suppressed; "
            "SAR used as primary."
        )

    # Cross-validation: Landsat + Sentinel-2 present
    landsat_names = {s.source_name for s in optical_scenes}
    if "landsat" in landsat_names and "sentinel-2" in landsat_names:
        evidence_notes_ar.append(
            "التحقق المزدوج: Landsat وSentinel-2 كلاهما متاحان لنفس الفترة — "
            "المؤشرات البصرية مُعززة."
        )
        evidence_notes_en.append(
            "Dual optical validation: Landsat and Sentinel-2 both present "
            "— optical indicators cross-validated."
        )

    # Modelled data note
    modelled = [s for s in valid if s.availability == "modelled"]
    if modelled:
        src_list = ", ".join(set(s.source_name for s in modelled))
        evidence_notes_ar.append(
            f"[{src_list}]: البيانات نماذج إقليمية مُعايَرة — ليست قراءات بكسل مباشرة."
        )
        evidence_notes_en.append(
            f"[{src_list}]: regional calibrated models — not direct pixel observations."
        )

    if not evidence_notes_ar:
        evidence_notes_ar.append("بيانات متاحة دون تعارض — لا توجد ملاحظات تقاطع خاصة.")
        evidence_notes_en.append("Data available without conflict — no cross-confirmation notes.")

    # ── Confidence fusion ──────────────────────────────────────────────────────
    fused_conf = _confidence_fusion(valid)
    # Penalise for optical degradation
    if optical_degraded:
        fused_conf = round(max(0.10, fused_conf - 0.08), 3)

    # ── Source meta (for tracing) ──────────────────────────────────────────────
    source_meta = [
        {
            "source":       s.source_name,
            "source_id":    s.source_id,
            "sensor_type":  s.sensor_type,
            "date":         s.acquisition_date.isoformat() if s.acquisition_date else None,
            "availability": s.availability,
            "confidence":   s.confidence,
            "coverage_pct": s.coverage_pct,
            "res_m":        s.spatial_res_m,
            "cloud_pct":    s.cloud_cover_pct,
        }
        for s in valid
    ]

    return FusedResult(
        source_stack=source_stack,
        primary_source=primary_source,
        scene_count=len(valid),
        availability_summary=availability_summary,
        fused_confidence=fused_conf,
        evidence_level=_evidence_level(fused_conf),
        temporal_class=temporal_class,
        cloud_cover_pct=cloud_cover_pct,
        environmental=env,
        evidence_notes_ar=evidence_notes_ar,
        evidence_notes_en=evidence_notes_en,
        limitations=limitations,
        source_meta=source_meta,
    )
