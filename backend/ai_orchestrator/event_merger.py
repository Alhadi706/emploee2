"""
S12.3 — Corridor Event-Merging Engine

Merges per-epoch detections into persistent, tracked corridor events with:
- temporal lifecycle  (first_seen → last_seen, trend)
- honest geometry placement (corridor-fraction or sector centre)
- multi-signal confidence  (weak / moderate / strong — never 'confirmed')
- backward-compat detection fields so existing UI still renders

No ML. No hallucination. All claims grounded in Sentinel-2 SCL evidence.
"""
from __future__ import annotations

import math
import uuid
from typing import Dict, List, Optional, Tuple

# ─── Issue type labels ────────────────────────────────────────────────────────

_LABEL_AR: Dict[str, str] = {
    "leak":         "تسرب محتمل — توسع مائي غير مبرر",
    "encroachment": "تعدٍّ محتمل — اضطراب أرضي / نشاط بشري",
    "stress":       "إجهاد بيئي — فقدان غطاء نباتي مستمر",
}

_RECOMMENDED_ACTIONS: Dict[str, Dict[str, str]] = {
    "strong":   {
        "leak":         "فحص ميداني عاجل — مؤشرات قوية على تسرب محتمل",
        "encroachment": "توثيق قانوني عاجل وإجراءات ميدانية",
        "stress":       "تحقيق بيئي عاجل — تراجع نباتي حاد",
    },
    "moderate": {
        "leak":         "فحص ميداني موصى به خلال 30 يوماً",
        "encroachment": "توثيق ميداني وتقييم قانوني",
        "stress":       "متابعة وقائية دورية وتحليل أسباب التراجع",
    },
    "weak":     {
        "leak":         "مراقبة دورية — مؤشر ضعيف، لا يُجزم بوجود تسرب",
        "encroachment": "مراقبة — قد يكون نشاطاً طبيعياً أو موسمياً",
        "stress":       "مراقبة موسمية — قد يكون تغيراً طبيعياً",
    },
}


# ─── Geometry helpers ─────────────────────────────────────────────────────────

def _interpolate_corridor(
    coords: List[Tuple[float, float]],
    fraction: float,
) -> Tuple[float, float]:
    """
    Return a (lon, lat) point along the corridor polyline at the given
    fractional position (0 = start, 1 = end).
    Only used when STAC cannot provide sub-corridor placement.
    """
    if len(coords) == 1:
        return coords[0]

    lengths = [0.0]
    for i in range(len(coords) - 1):
        dx = coords[i + 1][0] - coords[i][0]
        dy = coords[i + 1][1] - coords[i][1]
        lengths.append(lengths[-1] + math.sqrt(dx * dx + dy * dy))

    total = lengths[-1]
    if total == 0:
        return coords[0]

    target = max(0.0, min(float(fraction), 1.0)) * total
    for i in range(len(lengths) - 1):
        if lengths[i + 1] >= target:
            seg_len = lengths[i + 1] - lengths[i]
            t = (target - lengths[i]) / seg_len if seg_len > 1e-12 else 0.0
            lon = coords[i][0] + t * (coords[i + 1][0] - coords[i][0])
            lat = coords[i][1] + t * (coords[i + 1][1] - coords[i][1])
            return (round(lon, 6), round(lat, 6))

    return coords[-1]


# ─── Temporal helpers ─────────────────────────────────────────────────────────

def _trend_from_magnitudes(mags: List[float]) -> str:
    """Classify trend from a time-ordered list of magnitudes."""
    if len(mags) < 2:
        return "stable"
    first, last = mags[0], mags[-1]
    if last > first * 1.4:
        return "increasing"
    if last < first * 0.6:
        return "declining"
    # check for alternating (intermittent)
    sign_changes = sum(
        1 for i in range(len(mags) - 1)
        if (mags[i + 1] - mags[i]) * (mags[1] - mags[0] + 1e-9) < 0
    )
    if sign_changes >= 2:
        return "intermittent"
    return "stable"


def _trend_ar(trend: str) -> str:
    return {
        "increasing":   "في تزايد",
        "stable":       "مستقر نسبياً",
        "declining":    "في تراجع",
        "intermittent": "متقطع / غير منتظم",
    }.get(trend, trend)


def _lifecycle_status(i: int, n: int, mag: float, prev_mag: Optional[float]) -> str:
    if i == 0:
        return "first_observed"
    if i == n - 1:
        if prev_mag and mag < prev_mag * 0.7:
            return "weakening"
        return "latest"
    if prev_mag is not None:
        if mag > prev_mag * 1.3:
            return "intensified"
        if mag < prev_mag * 0.7:
            return "declining"
    return "continued"


def _status_ar(status: str) -> str:
    return {
        "first_observed": "أُرصد للمرة الأولى",
        "intensified":    "ازداد حدةً",
        "declining":      "بدأ في التراجع",
        "weakening":      "ضعف ملحوظ",
        "continued":      "استمر",
        "latest":         "آخر رصد متاح",
    }.get(status, status)


# ─── Confidence (multi-signal) ────────────────────────────────────────────────

def _compute_confidence(evidence_count: int, magnitudes: List[float]) -> str:
    """
    Multi-signal confidence for any corridor issue type.
    Returns: 'weak' | 'moderate' | 'strong'  — NEVER 'confirmed'.

    logic:
      strong   → 3+ independent epoch signals OR max magnitude > 10pp
      moderate → 2 signals OR max magnitude > 4pp
      weak     → 1 signal, low magnitude
    """
    max_mag = max(magnitudes) if magnitudes else 0.0
    if evidence_count >= 3 or max_mag > 10.0:
        return "strong"
    if evidence_count >= 2 or max_mag > 4.0:
        return "moderate"
    return "weak"


# ─── Main public API ──────────────────────────────────────────────────────────

def merge_to_events(
    detections: List[Dict],
    corridor_coords: List[Tuple[float, float]],
) -> List[Dict]:
    """
    S12.3 — Merge per-epoch flat detections into persistent corridor events.

    Algorithm:
      1. Group detections by issue_type (leak / encroachment / stress)
      2. Sort each group by start-year
      3. Merge temporally adjacent detections (gap ≤ 3 years) → one event
      4. Each merged group gets:
           - lifecycle[] — ordered period steps with status labels
           - trend from magnitude sequence
           - multi-signal confidence  (evidence_count × magnitude)
           - geometry placed at corridor fractional position (or sector centre)
           - backward-compat detection fields

    Returns: list of CorridorEvent dicts, sorted by confidence then first_seen.
    """
    if not detections:
        return []

    # Group by type
    groups: Dict[str, List[Dict]] = {}
    for d in detections:
        groups.setdefault(d.get("type", "stress"), []).append(d)

    events: List[Dict] = []

    for issue_type, group in groups.items():
        # Sort by start epoch
        group_sorted = sorted(
            group,
            key=lambda d: str(d.get("year_range", "0000")).split("–")[0],
        )

        # Merge temporally adjacent detections (gap ≤ 3 years = likely same event)
        merged: List[List[Dict]] = []
        cur: List[Dict] = [group_sorted[0]]

        for det in group_sorted[1:]:
            prev_end   = str(cur[-1].get("year_range", "")).split("–")[-1]
            curr_start = str(det.get("year_range", "")).split("–")[0]
            try:
                gap = abs(int(curr_start) - int(prev_end))
            except ValueError:
                gap = 99
            if gap <= 3:
                cur.append(det)
            else:
                merged.append(cur)
                cur = [det]
        merged.append(cur)

        total_type = len(merged)
        for type_idx, group_dets in enumerate(merged):
            magnitudes = [float(d.get("magnitude") or 0) for d in group_dets]
            peak_idx   = magnitudes.index(max(magnitudes))
            peak_det   = group_dets[peak_idx]

            years_from = [str(d.get("year_range", "")).split("–")[0] for d in group_dets]
            years_to   = [str(d.get("year_range", "")).split("–")[-1] for d in group_dets]
            first_seen = min((y for y in years_from if y.isdigit()), default="?")
            last_seen  = max((y for y in years_to   if y.isdigit()), default="?")

            trend      = _trend_from_magnitudes(magnitudes)
            confidence = _compute_confidence(len(group_dets), magnitudes)
            severity   = peak_det.get("severity", "medium")

            # ── Geometry placement ──────────────────────────────────────────
            # Fraction position: spread events of same type along the corridor
            fraction = (type_idx + 0.5) / max(total_type, 1)
            fraction = max(0.1, min(0.9, fraction))

            all_lons = [d.get("lon") or 0.0 for d in group_dets]
            all_lats = [d.get("lat") or 0.0 for d in group_dets]
            at_same_point = (
                len(set(round(v, 3) for v in all_lons)) == 1
                and len(set(round(v, 3) for v in all_lats)) == 1
            )

            if at_same_point and len(corridor_coords) > 1:
                # All at identical location → interpolate along corridor
                geo_lon, geo_lat = _interpolate_corridor(corridor_coords, fraction)
                precision = "corridor-fraction estimate"
            elif not at_same_point:
                # Different sector centres → use peak detection's location
                geo_lon = float(peak_det.get("lon") or 0.0)
                geo_lat = float(peak_det.get("lat") or 0.0)
                precision = "sector-level approximate"
            else:
                geo_lon = float(peak_det.get("lon") or 0.0)
                geo_lat = float(peak_det.get("lat") or 0.0)
                precision = "corridor-level approximate"

            # ── Lifecycle steps ─────────────────────────────────────────────
            lifecycle: List[Dict] = []
            prev_mag: Optional[float] = None
            for i, det in enumerate(group_dets):
                status = _lifecycle_status(i, len(group_dets), magnitudes[i], prev_mag)
                lifecycle.append({
                    "period":     det.get("year_range", "?"),
                    "status":     status,
                    "status_ar":  _status_ar(status),
                    "magnitude":  round(magnitudes[i], 1),
                    "confidence": det.get("confidence", "medium"),
                    "detail_ar": (
                        f"{_status_ar(status)} في الفترة {det.get('year_range','?')} "
                        f"(تغيّر تقريبي {magnitudes[i]:.1f} نقطة مئوية، "
                        f"ثقة: {det.get('confidence','?')})"
                    ),
                })
                prev_mag = magnitudes[i]

            # ── Assemble event ──────────────────────────────────────────────
            event_id    = f"evt-{issue_type[:3]}-{uuid.uuid4().hex[:8]}"
            recommended = (
                _RECOMMENDED_ACTIONS
                .get(confidence, _RECOMMENDED_ACTIONS["weak"])
                .get(issue_type, "مراقبة دورية")
            )

            event: Dict = {
                # ── Event fields ──────────────────────────────────────────
                "event_id":           event_id,
                "issue_type":         issue_type,
                "label_ar":           _LABEL_AR.get(issue_type, issue_type),
                "first_seen":         first_seen,
                "last_seen":          last_seen,
                "peak_period":        peak_det.get("year_range", "?"),
                "trend":              trend,
                "trend_ar":           _trend_ar(trend),
                "confidence":         confidence,
                "severity":           severity,
                "evidence_count":     len(group_dets),
                "geometry": {
                    "lon":       round(geo_lon, 6),
                    "lat":       round(geo_lat, 6),
                    "precision": precision,
                },
                "lifecycle":          lifecycle,
                "recommended_action": recommended,
                # ── Backward-compat detection fields ──────────────────────
                "id":          event_id,
                "type":        issue_type,
                "label":       _LABEL_AR.get(issue_type, issue_type),
                "lon":         round(geo_lon, 6),
                "lat":         round(geo_lat, 6),
                "source_type": "observed",
                "data_source": "Sentinel-2 L2A SCL",
                "year_range":  f"{first_seen}–{last_seen}",
                "magnitude":   round(max(magnitudes), 1),
                "corridor_id": peak_det.get("corridor_id", ""),
                "details": {
                    "change_type":        peak_det.get("details", {}).get("change_type", ""),
                    "year_range":         f"{first_seen}–{last_seen}",
                    "magnitude":          f"{round(max(magnitudes), 1)} نقطة مئوية (ذروة الحدث)",
                    "confidence":         confidence,
                    "trend":              trend,
                    "geometry_precision": precision,
                    "basis":              peak_det.get("details", {}).get("basis", []),
                    "lifecycle":          lifecycle,
                },
            }
            events.append(event)

    # Sort: strong first, then by first_seen
    events.sort(key=lambda e: (
        {"strong": 0, "moderate": 1, "weak": 2}.get(e["confidence"], 3),
        str(e.get("first_seen", "")),
    ))
    return events
