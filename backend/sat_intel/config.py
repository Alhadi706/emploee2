"""
sat_intel.config
================
Central configuration for the satellite intelligence domain.
All domain constants live here so every module imports from one place.
No business logic. No DB access. Pure declarations.
"""
from typing import Dict, List, Tuple

# ── Database connection defaults ───────────────────────────────────────────────
import os

DB_CONFIG: Dict = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5433")),
    "database": os.getenv("DB_NAME", "digital_employees"),
    "user": os.getenv("DB_USER", "digital"),
    "password": os.getenv("DB_PASSWORD", "DigitalPass2026!"),
}

DEFAULT_SCALE_FACTOR = 0.0001   # 16BUI Sentinel-2 L2A → reflectance

# ── Spectral band requirements per indicator ───────────────────────────────────
BAND_REQUIREMENTS: Dict[str, Dict[str, str]] = {
    "ndvi":  {"red": "B04", "nir": "B08"},
    "ndwi":  {"green": "B03", "nir": "B08"},
    "mndwi": {"green": "B03", "swir1": "B11"},
    "nbr":   {"nir": "B08", "swir2": "B12"},
    "dnbr":  {"nir": "B08", "swir2": "B12"},   # needs two scenes
    "ndbi":  {"nir": "B08", "swir1": "B11"},
    "savi":  {"red": "B04", "nir": "B08"},
    "evi":   {"blue": "B02", "red": "B04", "nir": "B08"},
    "bai":   {"red": "B04", "nir": "B08"},
    "bsi":   {"blue": "B02", "red": "B04", "nir": "B08", "swir1": "B11"},
}

# Single-scene computable indicators (multi-scene excluded here)
SINGLE_SCENE_INDICATORS = [k for k in BAND_REQUIREMENTS if k != "dnbr"]

# ── Change-magnitude thresholds (none, minor, moderate, significant) ───────────
# Tuple: (none_upper, minor_upper, moderate_upper, significant_upper)
MAGNITUDE_THRESHOLDS: Dict[str, Tuple[float, float, float, float]] = {
    "ndvi":  (0.0,  0.10, 0.20, 0.35),
    "ndwi":  (0.0,  0.05, 0.15, 0.25),
    "mndwi": (0.0,  0.05, 0.15, 0.25),
    "nbr":   (0.0,  0.10, 0.27, 0.44),
    "ndbi":  (0.0,  0.10, 0.20, 0.35),
    "savi":  (0.0,  0.10, 0.20, 0.35),
    "evi":   (0.0,  0.10, 0.20, 0.35),
    "bai":   (0.0,  10,   50,   100),
    "bsi":   (0.0,  0.10, 0.20, 0.35),
}

# ── Intelligence derivation rules ─────────────────────────────────────────────
INTELLIGENCE_RULES: Dict[str, Dict] = {
    "vegetation_stress": {
        "sources": ["ndvi", "evi", "savi"],
        "low_threshold": 0.20,
        "high_threshold": 0.40,
        "description": "Vegetation health deterioration (drought, disease, clearing)",
    },
    "flood_exposure": {
        "sources": ["ndwi", "mndwi"],
        "low_threshold": 0.10,
        "high_threshold": 0.25,
        "description": "Surface water anomaly — potential flooding",
    },
    "fire_risk": {
        "sources": ["nbr", "bai"],
        "low_threshold": 0.15,
        "high_threshold": 0.35,
        "description": "Fire scar or active burn signature",
    },
    "urban_expansion": {
        "sources": ["ndbi", "bsi"],
        "low_threshold": 0.15,
        "high_threshold": 0.30,
        "description": "Increase in built-up or bare surface area",
    },
}

# ── Canonical operational workflows ───────────────────────────────────────────
# Each workflow declares:
#  - indicators  : indicators to compute
#  - intel_output: intelligence outputs to derive (must be keys in INTELLIGENCE_RULES)
#  - needs_compare: whether a second (baseline) scene is needed
#  - description : human-readable purpose
WORKFLOW_DEFINITIONS: Dict[str, Dict] = {
    "vegetation_monitoring": {
        "indicators": ["ndvi", "evi", "savi"],
        "intel_outputs": ["vegetation_stress"],
        "needs_compare": False,
        "description": "Assess vegetation health and stress levels",
    },
    "water_detection": {
        "indicators": ["ndwi", "mndwi"],
        "intel_outputs": ["flood_exposure"],
        "needs_compare": False,
        "description": "Detect surface water and moisture anomalies",
    },
    "fire_burn_monitoring": {
        "indicators": ["nbr", "bai"],
        "intel_outputs": ["fire_risk"],
        "needs_compare": False,
        "description": "Detect burn scars and active fire signatures",
    },
    "land_buildup": {
        "indicators": ["ndbi", "bsi"],
        "intel_outputs": ["urban_expansion"],
        "needs_compare": False,
        "description": "Monitor built-up area and land surface changes",
    },
    "scene_comparison": {
        "indicators": ["ndvi", "ndwi", "nbr"],
        "intel_outputs": [],
        "needs_compare": True,
        "description": "Compare two scenes across key indicators",
    },
    "environment_summary": {
        "indicators": ["ndvi", "ndwi", "nbr", "ndbi"],
        "intel_outputs": ["vegetation_stress", "flood_exposure", "fire_risk", "urban_expansion"],
        "needs_compare": False,
        "description": "Full multi-domain environmental snapshot",
    },
}
