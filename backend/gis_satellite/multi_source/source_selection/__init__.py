"""
gis_satellite.multi_source.source_selection.strategy — Phase SIC-S13
======================================================================
Source selection strategy engine.

Answers: "Which source(s) should I use for this request?"

Selection rules:

  HISTORICAL (year < 2015):
    → Primary: Landsat archive (only option for optical pre-2015)
    → Supplement: Sentinel-1 if year >= 2014 (launched Oct 2014)
    → Note: No Sentinel-2 before June 2015

  ARCHIVE (2015 – 2022):
    → Primary: Sentinel-2 (optical, 10m)
    → Supplement: Sentinel-1 (radar, all-weather, change support)
    → Supplement: Landsat (cross-validation at 30m)

  CURRENT (2022 – present):
    → Primary: Sentinel-2 (optical, most current)
    → Supplement: Sentinel-1 (radar, anomaly support)
    → Monitor: NISAR scaffold (unavailable, disclosed)

  ALL-WEATHER / ANOMALY REQUEST:
    → Sentinel-1 promoted to primary
    → Sentinel-2 as optical context
    → Landsat for historical baseline

  CORRIDOR REQUEST:
    → Sentinel-1 is critical (road/pipe change, ground disturbance)
    → Sentinel-2 for vegetation/land-cover context
    → Landsat for historical corridor baseline

  LONG-TERM / 20-YEAR RANGE:
    → Landsat for pre-2015 baseline
    → Sentinel-2 for 2015+ optical
    → Sentinel-1 for radar continuity
    → Result: multi-source arc from ~1999 to present

No source is silently dropped — every exclusion is documented in the output.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import List, Optional


class UseCase(str, Enum):
    AREA           = "area"           # standard AOI analysis/report
    CORRIDOR       = "corridor"       # linear infrastructure
    ANOMALY        = "anomaly"        # focus on change/disturbance detection
    TEMPORAL       = "temporal"       # year-over-year comparison
    HISTORICAL     = "historical"     # pre-2015 deep archive
    LONG_TERM      = "long_term"      # multi-decade trend


@dataclass
class SourceSelectionPlan:
    primary_sources:     List[str]   # ordered by preference
    secondary_sources:   List[str]   # supplementary
    excluded_sources:    List[str]   # with reason
    exclusion_reasons:   dict        # source → reason string
    strategy_note_ar:    str         # Arabic explanation for broker output
    strategy_note_en:    str         # English equivalent
    requires_radar:      bool
    requires_optical:    bool
    temporal_class:      str         # 'historical' | 'archive' | 'current' | 'mixed'


_SOURCES_ALL = ["sentinel-2", "sentinel-1", "landsat", "nisar"]


def select_sources(
    year_from: Optional[int] = None,
    year_to:   Optional[int] = None,
    use_case:  UseCase = UseCase.AREA,
) -> SourceSelectionPlan:
    """
    Determine which satellite sources to activate for a given request.

    Parameters
    ----------
    year_from : earliest year of interest
    year_to   : latest year of interest (defaults to current if None)
    use_case  : what the request is for

    Returns
    -------
    SourceSelectionPlan with ranked sources and documentation.
    """
    from datetime import datetime
    current_year = datetime.now().year
    y_from = year_from or current_year
    y_to   = year_to   or current_year

    primary:   List[str] = []
    secondary: List[str] = []
    excluded:  List[str] = []
    reasons:   dict      = {}

    # ── NISAR: always excluded until operational ──────────────────────────────
    excluded.append("nisar")
    reasons["nisar"] = (
        "NISAR data not publicly accessible as of April 2026. "
        "Connector scaffolded — will activate when NASA distributes data."
    )

    # ── Source availability by era ────────────────────────────────────────────
    has_s2   = y_to >= 2015       # Sentinel-2A launched June 2015
    has_s1   = y_to >= 2014       # Sentinel-1A launched April 2014
    has_ls   = True               # Landsat 7/8/9 covers 1999-present

    # Historical-only requests (y_to < 2015)
    if use_case == UseCase.HISTORICAL or y_to < 2015:
        primary   = ["landsat"]
        secondary = ["sentinel-1"] if has_s1 else []
        if not has_s2:
            excluded.append("sentinel-2")
            reasons["sentinel-2"] = (
                f"Sentinel-2 launched June 2015 — not available for {y_to} request."
            )
        temporal_class = "historical"
        ar_note = (
            f"الفترة المطلوبة ({y_from}–{y_to}) تقع قبل Sentinel-2. "
            "المصدر الأساسي: أرشيف Landsat. "
            + ("دعم رادار من Sentinel-1." if has_s1 else "")
        )
        en_note = (
            f"Period {y_from}–{y_to} predates Sentinel-2. "
            "Primary: Landsat archive. "
            + ("SAR support from Sentinel-1." if has_s1 else "No SAR available.")
        )

    # Long-term spans crossing the S2 era
    elif use_case == UseCase.LONG_TERM or (y_from < 2015 and y_to >= 2015):
        primary   = ["landsat", "sentinel-2"]
        secondary = ["sentinel-1"]
        temporal_class = "mixed"
        ar_note = (
            f"فترة طويلة ({y_from}–{y_to}). Landsat للأرشيف التاريخي (قبل 2015). "
            "Sentinel-2 للفترة الحديثة (2015+). Sentinel-1 دعم رادار."
        )
        en_note = (
            f"Long-term {y_from}–{y_to}. Landsat for pre-2015 baseline. "
            "Sentinel-2 for 2015+ optical. Sentinel-1 SAR support."
        )

    # Corridor requests — radar is critical
    elif use_case == UseCase.CORRIDOR:
        primary   = ["sentinel-1", "sentinel-2"] if has_s2 else ["sentinel-1", "landsat"]
        secondary = ["landsat"] if has_s2 else []
        temporal_class = "current" if y_to >= 2022 else "archive"
        ar_note = (
            "طلب ممر بنية تحتية: Sentinel-1 أساسي لكشف الاضطرابات السطحية. "
            + ("Sentinel-2 للسياق البصري." if has_s2 else "Landsat للسياق البصري (30م).")
        )
        en_note = (
            "Corridor request: Sentinel-1 primary for surface disturbance. "
            + ("Sentinel-2 for optical context." if has_s2 else "Landsat optical (30m).")
        )

    # Anomaly/change detection — radar leads
    elif use_case == UseCase.ANOMALY:
        primary   = ["sentinel-1"]
        secondary = ["sentinel-2"] if has_s2 else ["landsat"]
        temporal_class = "current" if y_to >= 2022 else "archive"
        ar_note = (
            "طلب كشف الشذوذ/التغيير: Sentinel-1 (رادار) أساسي لأنه لا يتأثر بالغيوم. "
            + ("Sentinel-2 دعم بصري." if has_s2 else "Landsat دعم بصري.")
        )
        en_note = (
            "Anomaly/change request: Sentinel-1 (SAR) primary — all-weather. "
            + ("Sentinel-2 optical support." if has_s2 else "Landsat optical support.")
        )

    # Archive period (2015-2022)
    elif y_from >= 2015 and y_to < 2022:
        primary   = ["sentinel-2", "sentinel-1"]
        secondary = ["landsat"]
        temporal_class = "archive"
        ar_note = (
            f"فترة ({y_from}–{y_to}): Sentinel-2 بصري أساسي. "
            "Sentinel-1 رادار داعم. Landsat للتحقق الإضافي."
        )
        en_note = (
            f"Archive period {y_from}–{y_to}: Sentinel-2 primary optical. "
            "Sentinel-1 SAR support. Landsat cross-validation."
        )

    # Current / standard area analysis
    else:
        primary   = ["sentinel-2", "sentinel-1"] if has_s2 and has_s1 else ["landsat"]
        secondary = ["landsat"]
        temporal_class = "current"
        ar_note = (
            "تحليل حالي: Sentinel-2 بصري أساسي (10م). "
            "Sentinel-1 رادار داعم لكشف التغييرات بغض النظر عن الغيوم."
        )
        en_note = (
            "Current analysis: Sentinel-2 primary optical (10m). "
            "Sentinel-1 SAR for all-weather change support."
        )

    return SourceSelectionPlan(
        primary_sources=primary,
        secondary_sources=secondary,
        excluded_sources=excluded,
        exclusion_reasons=reasons,
        strategy_note_ar=ar_note,
        strategy_note_en=en_note,
        requires_radar=("sentinel-1" in primary or "sentinel-1" in secondary),
        requires_optical=any(s in (primary + secondary) for s in ["sentinel-2", "landsat"]),
        temporal_class=temporal_class,
    )
