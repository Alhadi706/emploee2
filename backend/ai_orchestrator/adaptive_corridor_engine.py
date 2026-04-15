"""
S12.5 — Adaptive Corridor Analysis Strategy Planner

Decides HOW to analyse a corridor based on its size, time range, and buffer width.
Produces an CorridorAnalysisPlan that the progressive background task executes.

Strategy types
--------------
single_progressive      — corridor fits in one bbox; analyse year-by-year
segmented_progressive   — long corridor; analyse sector-by-sector
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple

from ai_orchestrator.satellite_corridor_engine import (
    generate_epoch_windows,
    extract_corridor_bbox,
    bbox_area_km2,
    segment_corridor_coords,
)

# Must match _SECTOR_MAX_KM2 in corridors_router.py
SECTOR_MAX_KM2 = 400.0

# Maximum epochs per analysis (keeps total STAC calls reasonable)
MAX_EPOCHS = 6


@dataclass
class CorridorAnalysisPlan:
    strategy:           str          # single_progressive | segmented_progressive
    description_ar:     str          # human-readable Arabic strategy summary
    epoch_windows:      Dict[str, Tuple[str, str]]  # year → (start_date, end_date)
    total_epochs:       int
    needs_segmentation: bool
    estimated_dur_ar:   str          # e.g. "~30 ثانية"
    segments:           List[List[Tuple[float, float]]] = field(default_factory=list)
    sector_count:       int = 1


def plan_analysis(
    coords:     List[Tuple[float, float]],
    buffer_m:   float,
    year_from:  int,
    year_to:    int,
) -> CorridorAnalysisPlan:
    """
    Determine the best analysis strategy for a corridor.

    Rules
    -----
    1. Compute bounding-box area of the fully-buffered corridor.
    2. If area > SECTOR_MAX_KM2 → segmented_progressive (sector-by-sector).
    3. Otherwise → single_progressive (year-by-year).
    4. Epoch count capped at MAX_EPOCHS; generous for short time ranges.
    """
    # ── Area check ────────────────────────────────────────────────────────────
    try:
        bbox     = extract_corridor_bbox(coords, buffer_m)
        area_km2 = bbox_area_km2(bbox)
    except Exception:
        area_km2 = 0.0

    needs_seg = area_km2 > SECTOR_MAX_KM2

    # ── Epoch plan ────────────────────────────────────────────────────────────
    time_span = max(0, year_to - year_from)
    if time_span <= 4:
        max_ep = min(time_span + 1, MAX_EPOCHS)
    else:
        max_ep = MAX_EPOCHS

    windows = generate_epoch_windows(year_from, year_to, max_epochs=max_ep)

    # ── Segmentation ─────────────────────────────────────────────────────────
    if needs_seg:
        segments = segment_corridor_coords(coords, buffer_m, max_area_km2=SECTOR_MAX_KM2)
        sector_count = len(segments)
        strategy = "segmented_progressive"
        desc_ar = (
            f"تحليل مجزَّأ ({sector_count} قطاعات) × "
            f"{len(windows)} حقب زمنية ({year_from}–{year_to})"
        )
        est_s  = sector_count * len(windows) * 4
    else:
        segments     = [coords]
        sector_count = 1
        strategy     = "single_progressive"
        desc_ar = (
            f"تحليل تدريجي — {len(windows)} حقب زمنية "
            f"({year_from}–{year_to})"
        )
        est_s = len(windows) * 4

    # ── Duration label ────────────────────────────────────────────────────────
    if est_s < 60:
        est_ar = f"~{est_s} ثانية"
    elif est_s < 120:
        est_ar = "~دقيقة واحدة"
    else:
        est_ar = f"~{est_s // 60} دقائق"

    return CorridorAnalysisPlan(
        strategy           = strategy,
        description_ar     = desc_ar,
        epoch_windows      = windows,
        total_epochs       = len(windows),
        needs_segmentation = needs_seg,
        estimated_dur_ar   = est_ar,
        segments           = segments,
        sector_count       = sector_count,
    )
