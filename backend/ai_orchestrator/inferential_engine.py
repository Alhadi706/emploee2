"""
S12.5 — Inferential Analysis Engine

Applies rule-based second-order reasoning on top of Sentinel-2 SCL detections
to surface three classes of hidden patterns:

  1. hidden_leak_candidates    — water expansion persisting across ≥2 epochs
  2. encroachment_growth       — ground disturbance that is expanding over time
  3. stress_severity_summary   — multi-epoch vegetation trend classification

HONESTY CONSTRAINT
------------------
All outputs are CANDIDATES or SUSPECTS — never CONFIRMED.
Every finding includes an explicit evidence trail and uncertainty disclaimer.
The word "تأكيد" (confirmed) is never used.
"""

from __future__ import annotations

from typing import Any, Dict, List

MIN_EPOCHS = 2       # minimum epoch count for reliable inference


# ─────────────────────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────────────────────

def apply_inference(
    detections:  List[Dict],
    epochs_data: List[Dict],   # SatelliteEpoch.to_dict() list
) -> Dict[str, Any]:
    """
    Run all inference rules and return a structured findings dict.

    Args:
        detections:  flat detection dicts from _changes_to_detections()
        epochs_data: per-epoch statistics dicts from SatelliteEpoch.to_dict()

    Returns:
        {
          "hidden_leak_candidates":  [...],
          "encroachment_growth":     [...],
          "stress_severity_summary": {...},
          "inference_quality":       "adequate" | "sparse" | "insufficient",
          "note_ar":                 str,
        }
    """
    if len(epochs_data) < MIN_EPOCHS:
        return _insufficient()

    return {
        "hidden_leak_candidates":  _infer_hidden_leaks(detections, epochs_data),
        "encroachment_growth":     _infer_encroachment_growth(detections),
        "stress_severity_summary": _infer_stress_severity(detections, epochs_data),
        "inference_quality":       "adequate" if len(epochs_data) >= 3 else "sparse",
        "note_ar": (
            "جميع الاستنتاجات ناتجة عن قواعد آلية وتُصنَّف كمؤشرات محتملة — "
            "لا يُجزم بأيٍّ منها دون تحقق ميداني مستقل."
        ),
    }


# ─────────────────────────────────────────────────────────────────────────────
# Rule 1: Hidden leak candidates
# ─────────────────────────────────────────────────────────────────────────────

def _infer_hidden_leaks(
    detections:  List[Dict],
    epochs_data: List[Dict],
) -> List[Dict]:
    """
    Suspect a hidden subsurface leak when:
      - water_expansion type detections appear in ≥2 independent epochs
      - and the raw epoch statistics show sustained or growing water percentage

    Confidence:
      moderate  → water expansion in ≥2 epochs, max magnitude > 4 pp
      weak      → only 1 epoch or magnitude ≤ 4 pp
    """
    water_dets = [d for d in detections if d.get("type") == "leak"]
    if not water_dets:
        return []

    # Group by epoch
    by_epoch: Dict[str, List[Dict]] = {}
    for d in water_dets:
        yr = str(d.get("year_range", "?")).split("–")[0]
        by_epoch.setdefault(yr, []).append(d)

    mags    = [float(d.get("magnitude") or 0) for d in water_dets]
    max_mag = max(mags) if mags else 0.0

    # Check raw water % trend across epochs
    water_series = [
        (e.get("year", "?"), e.get("statistics", {}).get("water", 0.0))
        for e in epochs_data
        if e.get("statistics")
    ]
    water_rising = (
        len(water_series) >= 2
        and water_series[-1][1] > water_series[0][1] * 1.2
    )

    if len(by_epoch) >= 2 or (len(by_epoch) == 1 and water_rising):
        confidence = "moderate" if max_mag > 4.0 or water_rising else "weak"
        return [{
            "candidate_type":      "hidden_leak",
            "label_ar":            "تسرب مخفي مشتبه به — توسع مائي متكرر",
            "confidence":          confidence,
            "epochs_observed":     sorted(by_epoch.keys()),
            "max_magnitude_pp":    round(max_mag, 1),
            "water_trend_rising":  water_rising,
            "evidence_ar": (
                f"رُصد توسع مائي في {len(by_epoch)} حقبة مستقلة "
                f"(أقصى تغيير تقريبي: {max_mag:.1f} نقطة مئوية). "
                + ("تُظهر سلسلة الرصد ارتفاعاً في نسبة الماء. " if water_rising else "")
                + "قد يُشير إلى تسرب تحت السطح — يستوجب فحصاً ميدانياً."
            ),
            "recommended_action_ar": "فحص ميداني خلال 30 يوماً",
            "certainty_note_ar":     "مؤشر آلي من SCL — لا يُعدّ تأكيداً",
        }]

    return []


# ─────────────────────────────────────────────────────────────────────────────
# Rule 2: Expanding encroachment
# ─────────────────────────────────────────────────────────────────────────────

def _infer_encroachment_growth(detections: List[Dict]) -> List[Dict]:
    """
    Suspect expanding encroachment when ground_disturbance magnitude
    increases by ≥30% from earliest to latest observed epoch.

    Confidence:
      moderate  → magnitude grew ≥30%, latest magnitude > 5 pp
      weak      → moderate growth or small magnitude
    """
    enc_dets = [d for d in detections if d.get("type") == "encroachment"]
    if len(enc_dets) < 2:
        return []

    sorted_enc = sorted(
        enc_dets,
        key=lambda d: str(d.get("year_range", "?")).split("–")[0],
    )
    mags   = [float(d.get("magnitude") or 0) for d in sorted_enc]
    growing = len(mags) >= 2 and mags[-1] > mags[0] * 1.3
    trend   = "expanding" if growing else "stable"

    confidence = "moderate" if (growing and mags[-1] > 5) else "weak"

    return [{
        "candidate_type":  "encroachment_growth",
        "label_ar":        "تمدد تعدٍّ مشتبه به" if growing else "تعدٍّ مستقر",
        "trend":           trend,
        "confidence":      confidence,
        "magnitude_range": [round(min(mags), 1), round(max(mags), 1)],
        "evidence_ar": (
            f"رُصد اضطراب أرضي في {len(sorted_enc)} حقبة. "
            + (
                f"المقدار تصاعد من {mags[0]:.1f} إلى {mags[-1]:.1f} نقطة مئوية "
                "(تمدد محتمل للتعدي)."
                if growing
                else f"المقدار مستقر بين {min(mags):.1f} و{max(mags):.1f} نقطة مئوية."
            )
        ),
        "recommended_action_ar": (
            "توثيق ميداني عاجل وتقييم قانوني" if growing else "مراقبة دورية"
        ),
        "certainty_note_ar": "مؤشر آلي من SCL — لا يُعدّ تأكيداً",
    }]


# ─────────────────────────────────────────────────────────────────────────────
# Rule 3: Environmental stress severity
# ─────────────────────────────────────────────────────────────────────────────

def _infer_stress_severity(
    detections:  List[Dict],
    epochs_data: List[Dict],
) -> Dict:
    """
    Classify environmental stress severity from multi-epoch vegetation trend.

    Severity levels (based on total vegetation delta across full time range):
      severe   → delta < -10 pp
      moderate → delta -5 to -10 pp
      mild     → delta -1 to -5 pp
      none     → delta >= -1 pp (or improving)
    """
    veg_series = [
        (e.get("year", "?"), float(e.get("statistics", {}).get("vegetation", 0)))
        for e in epochs_data
        if e.get("statistics")
    ]

    if len(veg_series) < 2:
        return {
            "severity":  "unknown",
            "note_ar":   "بيانات غير كافية للتقييم — يلزم ≥2 حقبة صالحة",
        }

    first_veg  = veg_series[0][1]
    last_veg   = veg_series[-1][1]
    delta_veg  = last_veg - first_veg
    stress_cnt = sum(1 for d in detections if d.get("type") == "stress")

    if delta_veg < -10:
        severity = "severe"
        label_ar = "إجهاد بيئي حاد — فقدان غطاء نباتي شديد على طول الممر"
    elif delta_veg < -5:
        severity = "moderate"
        label_ar = "إجهاد بيئي متوسط — تراجع ملحوظ في الغطاء النباتي"
    elif delta_veg < -1:
        severity = "mild"
        label_ar = "إجهاد بيئي خفيف — تراجع طفيف، قد يكون موسمياً"
    else:
        severity = "none"
        label_ar = "لا إجهاد بيئي ملحوظ — الغطاء النباتي مستقر أو في تحسّن"

    return {
        "severity":                 severity,
        "label_ar":                 label_ar,
        "delta_vegetation_pp":      round(delta_veg, 1),
        "first_year":               veg_series[0][0],
        "last_year":                veg_series[-1][0],
        "stress_detections_count":  stress_cnt,
        "evidence_ar": (
            f"تغيّر الغطاء النباتي من {first_veg:.1f}٪ إلى {last_veg:.1f}٪ "
            f"خلال الفترة الكاملة ({delta_veg:+.1f} نقطة مئوية)."
        ),
        "certainty_note_ar": "مؤشر آلي من SCL — لا يُعدّ تأكيداً",
    }


# ─────────────────────────────────────────────────────────────────────────────
# Fallback
# ─────────────────────────────────────────────────────────────────────────────

def _insufficient() -> Dict:
    return {
        "hidden_leak_candidates":  [],
        "encroachment_growth":     [],
        "stress_severity_summary": {
            "severity": "unknown",
            "note_ar":  "بيانات غير كافية — يلزم ≥2 حقبة",
        },
        "inference_quality": "insufficient",
        "note_ar": (
            "يتطلب الاستدلال ≥2 حقبة زمنية ذات إحصاءات SCL صالحة."
        ),
    }
