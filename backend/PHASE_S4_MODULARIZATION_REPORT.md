# Phase S4 — Operational Intelligence Orchestration & Modularization
**Date:** 2026-04-07  
**Status:** ✅ Complete — All tests passing, server live

---

## Objective

Split the 827-line monolithic `satellite_indicator_service.py` (6 mixed responsibilities) into a clean, maintainable `sat_intel/` package without breaking any existing S1/S2/S3 APIs.

---

## Problem: What Was Wrong With Phase S3

`satellite_indicator_service.py` (827 lines) contained six distinct responsibilities in one file:

| Responsibility | Lines |
|---|---|
| DB connection helpers (`_get_conn`, `_load_band`) | ~80 |
| Pure spectral math (NDVI, NDWI, EVI, …) | ~150 |
| Band requirement constants | ~40 |
| Interpretation/classification thresholds | ~60 |
| SQL read/write (indicator_results, comparisons, intelligence_outputs) | ~250 |
| Service orchestration (compute, compare, derive) | ~250 |

This violated single-responsibility principles, made unit testing impossible, and created a 827-line "god file."

---

## Solution: `sat_intel/` Modular Package

### New Package Structure

```
backend/sat_intel/
├── __init__.py         (25 lines)  — public exports
├── config.py          (115 lines) — all constants
├── raster_access.py   (100 lines) — PostGIS band loading
├── indicator_math.py  (150 lines) — pure numpy formulas
├── interpretation.py  (110 lines) — deterministic classification
├── repositories.py    (200 lines) — SQL read/write
├── services.py        (220 lines) — business service layer
└── orchestrator.py    (140 lines) — workflow execution engine
```

### Module Responsibilities

#### `config.py` — Single Source of Truth
- `BAND_REQUIREMENTS` — bands needed per indicator
- `MAGNITUDE_THRESHOLDS` — (none/minor/moderate/significant/critical) per indicator
- `INTELLIGENCE_RULES` — domain-specific classification rules for 4 intel output types
- `WORKFLOW_DEFINITIONS` — 6 operational workflows with their indicator + intel combinations

#### `raster_access.py` — Data Access Layer
- `load_band(cur, scene_uid, band_name)` → numpy array
- `available_bands(cur, scene_uid)` → list of band names
- `is_real_scene(cur, scene_uid)` → bool (32BF vs 16BUI)
- `load_required_bands(cur, scene_uid, band_map)` → dict of arrays
- `resolve_scene(cur, scene_uid)` → (si_id, uid) from satellite_intelligence.scenes

#### `indicator_math.py` — Pure Computation Layer
Nine stateless formula functions: `compute_ndvi`, `compute_ndwi`, `compute_mndwi`, `compute_nbr`, `compute_ndbi`, `compute_savi`, `compute_evi`, `compute_bai`, `compute_bsi`  
Each takes `bands: dict` and returns `(result_array, info_dict)`.  
`COMPUTE_FUNCTIONS` dispatch dict + `compute(key, bands)` entry point.

#### `interpretation.py` — Semantic Classification
- `change_magnitude_label(delta, indicator_key)` → none/minor/moderate/significant/critical
- `change_direction(delta)` → increase/decrease/stable
- `intelligence_classification(signal, rule_key)` → domain label using INTELLIGENCE_RULES
- `interpret_indicator(key, mean)` → vegetation/water/burn label

#### `repositories.py` — Persistence Layer
Read/write for all three satellite_intelligence tables:
- `upsert_indicator_result()`, `list_indicator_results()`, `get_latest_results_for_scene()`
- `upsert_scene_comparison()`, `list_scene_comparisons()`
- `insert_intelligence_output()`, `list_intelligence_outputs()`
- `get_or_create_analysis_run()`, `list_indicator_catalog()`

#### `services.py` — Business Service Layer
Three service classes that tie all lower modules together:
- **`IndicatorService`**: `compute(scene_uid, type)`, `compute_available(scene_uid)`, `list_results()`, `list_catalog()`
- **`ComparisonService`**: `compare(before_uid, after_uid, type)`, `list_comparisons()`
- **`IntelligenceService`**: `derive(scene_uid, output_type)`, `list_outputs()`

#### `orchestrator.py` — Operational Workflow Engine
- `list_workflows()` → catalog of 6 defined workflows
- `run_workflow(workflow_key, scene_uid, compare_scene_uid?)` → executes: (1) compute indicators, (2) optional comparison, (3) derive intelligence; returns full summary with status/errors/skipped

---

## Backward Compatibility: Three-Layer Strategy

### Layer 1: `satellite_indicator_service.py` Shim (84 lines)
The original 827-line file is replaced with a thin facade:
```python
class SatelliteIndicatorService:
    "Backward-compatible facade over the modular sat_intel services."
    def __init__(self): 
        self._ind = IndicatorService()
        self._cmp = ComparisonService()
        self._int = IntelligenceService()
    # All 8 original methods delegate to the new services
```
External code that does `from satellite_indicator_service import SatelliteIndicatorService` continues to work unchanged.

### Layer 2: Module-level constant re-exports
```python
from sat_intel.config import BAND_REQUIREMENTS, INTELLIGENCE_RULES, MAGNITUDE_THRESHOLDS, ...
```
Any code that imported constants directly from the old module still works.

### Layer 3: `intelligence_api.py` Shim
`gis_satellite/intelligence_api.py` uses a `_Shim` class so all S3 endpoint handler code is untouched.

---

## New Phase S4 API Endpoints

**Router:** `gis_satellite/ops_api.py` | Prefix: `/api/v1/satellite/ops`

| Method | URL | Description |
|---|---|---|
| GET | `/satellite/ops/workflows` | List all 6 defined operational workflows |
| POST | `/satellite/ops/run` | Execute a workflow for a given scene |

### Workflow Catalog (6 defined)

| Workflow Key | Indicators | Intel Output |
|---|---|---|
| `vegetation_monitoring` | ndvi, evi, savi | vegetation_stress |
| `water_detection` | ndwi, mndwi | flood_exposure |
| `fire_burn_monitoring` | nbr, bai | fire_risk |
| `land_buildup` | ndbi, bsi | urban_expansion |
| `scene_comparison` | ndvi, ndwi, nbr | (comparison only) |
| `environment_summary` | ndvi, ndwi, nbr, ndbi | all 4 intel types |

### Example: Run vegetation_monitoring workflow
```bash
POST /api/v1/satellite/ops/run
{
  "workflow_key": "vegetation_monitoring",
  "scene_uid": "S2B_MSIL2A_20260310_T33SUU_TRIPOLI_CURRENT"
}
```
**Response summary:**
```json
{
  "status": "ok",
  "run": {
    "indicators_computed": [
      {"indicator_type": "ndvi", "mean": 0.511, "interpretation": {"label": "moderate_vegetation"}},
      {"indicator_type": "evi", "mean": 0.723, ...},
      {"indicator_type": "savi", "mean": 0.466, ...}
    ],
    "intelligence_outputs": [
      {"output_type": "vegetation_stress", "classification": "high"}
    ],
    "status": "success"
  }
}
```

### Example: Run scene_comparison workflow
```bash
POST /api/v1/satellite/ops/run
{
  "workflow_key": "scene_comparison",
  "scene_uid": "S2A_MSIL2A_20260115_T33SUU_TRIPOLI_BASELINE",
  "compare_scene_uid": "S2B_MSIL2A_20260310_T33SUU_TRIPOLI_CURRENT"
}
```
**Comparison results (Tripoli Jan→Mar 2026):**
- NDVI: +0.029 (minor increase — vegetation recovering)
- NDWI: -0.087 (moderate decrease — drying trend)
- NBR: -0.274 (significant decrease — fire/burn activity increase)

---

## Before/After Line Counts

| File | Before | After | Change |
|---|---|---|---|
| `satellite_indicator_service.py` | 827 | 84 | -743 lines (shim) |
| `sat_intel/config.py` | — | 115 | NEW |
| `sat_intel/raster_access.py` | — | 100 | NEW |
| `sat_intel/indicator_math.py` | — | 150 | NEW |
| `sat_intel/interpretation.py` | — | 110 | NEW |
| `sat_intel/repositories.py` | — | 200 | NEW |
| `sat_intel/services.py` | — | 220 | NEW |
| `sat_intel/orchestrator.py` | — | 140 | NEW |
| `sat_intel/__init__.py` | — | 25 | NEW |

Total code distributed across 9 focused files; largest is 220 lines.

---

## API Backward Compatibility Test Results

```
S1 legacy  /satellite/status          → operational ✅
S2 domain  /satellite/domain/scenes   → 3 scenes ✅  
S3 generic /satellite/intelligence/   → 10 indicators ✅
S4 new     /satellite/ops/workflows   → 6 workflows ✅
S4 new     /satellite/ops/run         → success (189ms) ✅
```

All 31 satellite routes registered and responding correctly.

---

## Files Changed

**New:**
- `sat_intel/__init__.py`
- `sat_intel/config.py`
- `sat_intel/raster_access.py`
- `sat_intel/indicator_math.py`
- `sat_intel/interpretation.py`
- `sat_intel/repositories.py`
- `sat_intel/services.py`
- `sat_intel/orchestrator.py`
- `gis_satellite/ops_api.py`

**Modified:**
- `satellite_indicator_service.py` → replaced with 84-line compatibility shim
- `gis_satellite/intelligence_api.py` → imports updated to use sat_intel + shim class
- `core/router_loader.py` → S4 ops_router registered

**Preserved (untouched):**
- `satellite_change_detection.py` (925 lines — algorithmic library)
- `satellite_real_ingestor.py` (482 lines — focused ingestion)
- `satellite_domain_pipeline.py` (402 lines — S2 orchestration)
- `satellite_ndvi_service.py` (390 lines — S1 legacy)
- `satellite_domain_service.py` (530 lines — S2 domain CRUD)
- `gis_satellite/api.py` (S1.5)
- `gis_satellite/domain_api.py` (S2)
