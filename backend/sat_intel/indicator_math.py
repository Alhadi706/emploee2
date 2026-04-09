"""
sat_intel.indicator_math
========================
Pure spectral index formulas — no database, no side effects, fully testable.

Each function accepts numpy arrays and returns (result_array, formula_info_dict).
The formula_info_dict is for provenance, not for computation.

Naming convention: compute_<indicator>(bands) where bands is Dict[role, ndarray].
"""
from __future__ import annotations

from typing import Any, Dict, Tuple

import numpy as np


def _safe_denom(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Return a+b with zeros replaced by tiny epsilon to avoid division by zero."""
    d = a + b
    return np.where(d == 0, 1e-8, d)


def compute_ndvi(bands: Dict[str, np.ndarray]) -> Tuple[np.ndarray, Dict[str, Any]]:
    """NDVI = (NIR - RED) / (NIR + RED)  — range [-1, 1]"""
    arr = np.clip(
        (bands["nir"] - bands["red"]) / _safe_denom(bands["nir"], bands["red"]),
        -1, 1,
    )
    return arr, {"formula": "(NIR-RED)/(NIR+RED)", "value_range": [-1, 1]}


def compute_ndwi(bands: Dict[str, np.ndarray]) -> Tuple[np.ndarray, Dict[str, Any]]:
    """NDWI = (GREEN - NIR) / (GREEN + NIR)  — range [-1, 1]"""
    arr = np.clip(
        (bands["green"] - bands["nir"]) / _safe_denom(bands["green"], bands["nir"]),
        -1, 1,
    )
    return arr, {"formula": "(GREEN-NIR)/(GREEN+NIR)", "value_range": [-1, 1]}


def compute_mndwi(bands: Dict[str, np.ndarray]) -> Tuple[np.ndarray, Dict[str, Any]]:
    """MNDWI = (GREEN - SWIR1) / (GREEN + SWIR1)  — range [-1, 1]"""
    arr = np.clip(
        (bands["green"] - bands["swir1"]) / _safe_denom(bands["green"], bands["swir1"]),
        -1, 1,
    )
    return arr, {"formula": "(GREEN-SWIR1)/(GREEN+SWIR1)", "value_range": [-1, 1]}


def compute_nbr(bands: Dict[str, np.ndarray]) -> Tuple[np.ndarray, Dict[str, Any]]:
    """NBR = (NIR - SWIR2) / (NIR + SWIR2)  — range [-1, 1]"""
    arr = np.clip(
        (bands["nir"] - bands["swir2"]) / _safe_denom(bands["nir"], bands["swir2"]),
        -1, 1,
    )
    return arr, {"formula": "(NIR-SWIR2)/(NIR+SWIR2)", "value_range": [-1, 1]}


def compute_ndbi(bands: Dict[str, np.ndarray]) -> Tuple[np.ndarray, Dict[str, Any]]:
    """NDBI = (SWIR1 - NIR) / (SWIR1 + NIR)  — range [-1, 1]"""
    arr = np.clip(
        (bands["swir1"] - bands["nir"]) / _safe_denom(bands["swir1"], bands["nir"]),
        -1, 1,
    )
    return arr, {"formula": "(SWIR1-NIR)/(SWIR1+NIR)", "value_range": [-1, 1]}


def compute_savi(
    bands: Dict[str, np.ndarray], L: float = 0.5
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """SAVI = ((NIR-RED) / (NIR+RED+L)) * (1+L)  — soil-adjusted vegetation"""
    denom = np.where(bands["nir"] + bands["red"] + L == 0, 1e-8, bands["nir"] + bands["red"] + L)
    arr = np.clip(((bands["nir"] - bands["red"]) / denom) * (1 + L), -1.5, 1.5)
    return arr, {"formula": f"((NIR-RED)/(NIR+RED+{L}))*(1+{L})", "L": L, "value_range": [-1.5, 1.5]}


def compute_evi(bands: Dict[str, np.ndarray]) -> Tuple[np.ndarray, Dict[str, Any]]:
    """EVI = 2.5*(NIR-RED) / (NIR + 6*RED - 7.5*BLUE + 1)  — enhanced vegetation"""
    denom = bands["nir"] + 6 * bands["red"] - 7.5 * bands["blue"] + 1
    denom = np.where(denom == 0, 1e-8, denom)
    arr = np.clip(2.5 * (bands["nir"] - bands["red"]) / denom, -1, 1)
    return arr, {"formula": "2.5*(NIR-RED)/(NIR+6*RED-7.5*BLUE+1)", "value_range": [-1, 1]}


def compute_bai(bands: Dict[str, np.ndarray]) -> Tuple[np.ndarray, Dict[str, Any]]:
    """BAI = 1 / ((0.1-RED)² + (0.06-NIR)²)  — burn area index"""
    denom = (0.1 - bands["red"]) ** 2 + (0.06 - bands["nir"]) ** 2
    denom = np.where(denom == 0, 1e-8, denom)
    arr = np.clip(1.0 / denom, 0, 1000)
    return arr, {"formula": "1/((0.1-RED)^2+(0.06-NIR)^2)", "value_range": [0, 1000]}


def compute_bsi(bands: Dict[str, np.ndarray]) -> Tuple[np.ndarray, Dict[str, Any]]:
    """BSI = ((SWIR1+RED)-(NIR+BLUE)) / ((SWIR1+RED)+(NIR+BLUE))  — bare soil"""
    num = (bands["swir1"] + bands["red"]) - (bands["nir"] + bands["blue"])
    denom_raw = (bands["swir1"] + bands["red"]) + (bands["nir"] + bands["blue"])
    denom = np.where(denom_raw == 0, 1e-8, denom_raw)
    arr = np.clip(num / denom, -1, 1)
    return arr, {"formula": "((SWIR1+RED)-(NIR+BLUE))/((SWIR1+RED)+(NIR+BLUE))", "value_range": [-1, 1]}


# ── Dispatch table ─────────────────────────────────────────────────────────────
COMPUTE_FUNCTIONS: Dict = {
    "ndvi":  compute_ndvi,
    "ndwi":  compute_ndwi,
    "mndwi": compute_mndwi,
    "nbr":   compute_nbr,
    "ndbi":  compute_ndbi,
    "savi":  compute_savi,
    "evi":   compute_evi,
    "bai":   compute_bai,
    "bsi":   compute_bsi,
}


def compute(indicator_key: str, bands: Dict[str, np.ndarray]) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Dispatch entry point. Raises ValueError for unknown indicators."""
    fn = COMPUTE_FUNCTIONS.get(indicator_key)
    if fn is None:
        raise ValueError(
            f"Unknown indicator '{indicator_key}'. "
            f"Supported: {sorted(COMPUTE_FUNCTIONS)}"
        )
    return fn(bands)


def array_stats(arr: np.ndarray) -> Dict[str, Any]:
    """Compute standard statistics over a numpy array, ignoring non-finite values."""
    flat = arr.flatten()
    valid = flat[np.isfinite(flat)]
    total = int(flat.size)
    if len(valid) == 0:
        return {"mean": 0.0, "std": 0.0, "min": 0.0, "max": 0.0,
                "pixel_count": total, "valid_pixel_pct": 0.0}
    return {
        "mean": float(np.mean(valid)),
        "std":  float(np.std(valid)),
        "min":  float(np.min(valid)),
        "max":  float(np.max(valid)),
        "pixel_count": total,
        "valid_pixel_pct": round(float(len(valid) / total * 100), 2),
    }
