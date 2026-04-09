"""
sat_intel.services
==================
Business service layer.

Ties together: raster_access → indicator_math → interpretation → repositories.
Three focused service classes in one file because they share the exact same
pattern (load → compute → persist → return) and would be trivially thin alone.

Classes:
  IndicatorService    — compute indicators and persist results
  ComparisonService   — compare two scenes on an indicator
  IntelligenceService — derive intelligence outputs from indicator results
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import numpy as np

from sat_intel import config, indicator_math, interpretation, raster_access, repositories
from sat_intel.quality import assess_scene_quality, assess_comparison_quality
from sat_intel.validity import gate_indicator, gate_comparison, gate_intelligence_output
from sat_intel.semantics import resolve_semantic_level

logger = logging.getLogger(__name__)


def _conn():
    return raster_access.get_conn()


# ──────────────────────────────────────────────────────────────────────────────


class IndicatorService:
    """Compute a spectral indicator for a scene and persist the result."""

    def compute(self, scene_uid: str, indicator_type: str) -> Dict[str, Any]:
        if indicator_type not in indicator_math.COMPUTE_FUNCTIONS:
            raise ValueError(
                f"Unsupported indicator '{indicator_type}'. "
                f"Supported: {sorted(indicator_math.COMPUTE_FUNCTIONS)}"
            )
        bmap = config.BAND_REQUIREMENTS[indicator_type]

        with _conn() as conn:
            with conn.cursor() as cur:
                ids = raster_access.resolve_scene(cur, scene_uid)
                if ids is None:
                    raise ValueError(f"Scene not found in satellite_intelligence: '{scene_uid}'")
                si_scene_id, sid = ids

                bands = raster_access.load_required_bands(cur, sid, bmap)
                is_real = raster_access.is_real_scene(cur, sid)
                meta = raster_access.get_scene_meta(cur, sid)
                avail_bands = raster_access.available_bands(cur, sid)

                arr, formula_info = indicator_math.compute(indicator_type, bands)
                stats = indicator_math.array_stats(arr)

                run_id = repositories.get_or_create_analysis_run(cur, si_scene_id, indicator_type, is_real)
                result_id = repositories.upsert_indicator_result(
                    cur,
                    si_scene_id=si_scene_id,
                    analysis_run_id=run_id,
                    indicator_type=indicator_type,
                    stats=stats,
                    band_map=bmap,
                    is_real=is_real,
                    center_lat=meta["center_lat"] if meta else 32.85,
                    center_lon=meta["center_lon"] if meta else 13.2,
                )
                conn.commit()

        interp = interpretation.interpret_indicator(indicator_type, stats["mean"])
        quality = assess_scene_quality(
            is_real=is_real,
            valid_pixel_pct=stats["valid_pixel_pct"],
            acquisition_date=meta.get("acquisition_date") if meta else None,
            available_bands=avail_bands,
            required_bands=list(bmap.values()),
        )
        validity = gate_indicator(
            mean_value=stats["mean"],
            valid_pixel_pct=stats["valid_pixel_pct"],
            indicator_type=indicator_type,
            quality=quality,
        )
        logger.info(
            "Computed %s for %s: mean=%.4f result_id=%d confidence=%s verdict=%s",
            indicator_type, scene_uid, stats["mean"], result_id,
            quality["confidence_class"], validity["verdict"],
        )

        return {
            "result_id": result_id,
            "scene_uid": scene_uid,
            "indicator_type": indicator_type,
            "mean": stats["mean"],
            "std": stats["std"],
            "min": stats["min"],
            "max": stats["max"],
            "pixel_count": stats["pixel_count"],
            "valid_pixel_pct": stats["valid_pixel_pct"],
            "band_map": bmap,
            "data_is_real": is_real,
            "interpretation": interp,
            "quality": quality,
            "validity": validity,
            "computed_at": datetime.now(timezone.utc).isoformat(),
        }

    def compute_available(self, scene_uid: str) -> List[Dict]:
        """Compute every indicator for which the scene has the required bands."""
        results = []
        with _conn() as conn:
            with conn.cursor() as cur:
                ids = raster_access.resolve_scene(cur, scene_uid)
                if ids is None:
                    raise ValueError(f"Scene not found: '{scene_uid}'")
                _, sid = ids
                avail = raster_access.available_bands(cur, sid)

        for key in config.SINGLE_SCENE_INDICATORS:
            bmap = config.BAND_REQUIREMENTS[key]
            if all(b in avail for b in bmap.values()):
                try:
                    results.append(self.compute(scene_uid, key))
                except Exception as exc:
                    logger.debug("Skipped %s/%s: %s", scene_uid, key, exc)
        return results

    def list_results(
        self,
        scene_uid: Optional[str] = None,
        indicator_type: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict]:
        with _conn() as conn:
            with conn.cursor() as cur:
                return repositories.list_indicator_results(cur, scene_uid, indicator_type, limit)

    def list_catalog(self) -> List[Dict]:
        with _conn() as conn:
            with conn.cursor() as cur:
                return repositories.list_indicator_catalog(cur)


# ──────────────────────────────────────────────────────────────────────────────


class ComparisonService:
    """Compare two scenes on a spectral indicator."""

    def compare(
        self, before_uid: str, after_uid: str, indicator_type: str
    ) -> Dict[str, Any]:
        if indicator_type not in indicator_math.COMPUTE_FUNCTIONS:
            raise ValueError(f"Unsupported indicator: '{indicator_type}'")
        bmap = config.BAND_REQUIREMENTS[indicator_type]

        with _conn() as conn:
            with conn.cursor() as cur:
                ids_b = raster_access.resolve_scene(cur, before_uid)
                ids_a = raster_access.resolve_scene(cur, after_uid)
                if ids_b is None:
                    raise ValueError(f"Scene not found: '{before_uid}'")
                if ids_a is None:
                    raise ValueError(f"Scene not found: '{after_uid}'")

                si_before_id, sid_b = ids_b
                si_after_id, sid_a = ids_a

                bands_b = raster_access.load_required_bands(cur, sid_b, bmap)
                bands_a = raster_access.load_required_bands(cur, sid_a, bmap)
                is_real_b = raster_access.is_real_scene(cur, sid_b)
                is_real = raster_access.is_real_scene(cur, sid_a)
                meta_b = raster_access.get_scene_meta(cur, sid_b)
                meta_a = raster_access.get_scene_meta(cur, sid_a)
                avail_b = raster_access.available_bands(cur, sid_b)
                avail_a = raster_access.available_bands(cur, sid_a)

                arr_b, _ = indicator_math.compute(indicator_type, bands_b)
                arr_a, _ = indicator_math.compute(indicator_type, bands_a)

                # Trim to common shape
                r = min(arr_b.shape[0], arr_a.shape[0])
                c = min(arr_b.shape[1], arr_a.shape[1])
                delta_arr = arr_a[:r, :c] - arr_b[:r, :c]
                flat = delta_arr.flatten()

                delta_mean = float(np.nanmean(flat))
                delta_std  = float(np.nanstd(flat))
                threshold  = 0.05
                pct_inc = float(np.sum(flat > threshold) / flat.size * 100)
                pct_dec = float(np.sum(flat < -threshold) / flat.size * 100)
                magnitude = interpretation.change_magnitude_label(delta_mean, indicator_type)
                direction = interpretation.change_direction(delta_mean)

                comp_id = repositories.upsert_scene_comparison(
                    cur,
                    si_before_id=si_before_id,
                    si_after_id=si_after_id,
                    indicator_type=indicator_type,
                    delta_mean=delta_mean,
                    delta_std=delta_std,
                    pct_inc=pct_inc,
                    pct_dec=pct_dec,
                    magnitude=magnitude,
                    is_real=is_real,
                    details={
                        "before": before_uid,
                        "after": after_uid,
                        "pixel_count": int(flat.size),
                        "direction": direction,
                    },
                )
                conn.commit()

        # Assess comparability quality
        q_b = assess_scene_quality(
            is_real=is_real_b, valid_pixel_pct=95.0,
            acquisition_date=meta_b.get("acquisition_date") if meta_b else None,
            available_bands=avail_b, required_bands=list(bmap.values()),
        )
        q_a = assess_scene_quality(
            is_real=is_real, valid_pixel_pct=95.0,
            acquisition_date=meta_a.get("acquisition_date") if meta_a else None,
            available_bands=avail_a, required_bands=list(bmap.values()),
        )
        comparability = assess_comparison_quality(q_b, q_a, meta_b, meta_a)
        comp_validity = gate_comparison(magnitude, direction, comparability)

        return {
            "comparison_id": comp_id,
            "before_uid": before_uid,
            "after_uid": after_uid,
            "indicator_type": indicator_type,
            "delta_mean": round(delta_mean, 6),
            "delta_std": round(delta_std, 6),
            "pct_pixels_increased": round(pct_inc, 2),
            "pct_pixels_decreased": round(pct_dec, 2),
            "change_magnitude": magnitude,
            "effective_magnitude": comp_validity["effective_magnitude"],
            "change_direction": direction,
            "data_is_real": is_real,
            "comparability": comparability,
            "comparison_validity": comp_validity,
            "computed_at": datetime.now(timezone.utc).isoformat(),
        }

    def list_comparisons(
        self, indicator_type: Optional[str] = None, limit: int = 50
    ) -> List[Dict]:
        with _conn() as conn:
            with conn.cursor() as cur:
                return repositories.list_scene_comparisons(cur, indicator_type, limit)


# ──────────────────────────────────────────────────────────────────────────────


class IntelligenceService:
    """Derive high-level intelligence outputs from previously computed indicators."""

    def derive(self, scene_uid: str, output_type: str) -> Dict[str, Any]:
        rule = config.INTELLIGENCE_RULES.get(output_type)
        if rule is None:
            raise ValueError(
                f"Unknown intelligence type '{output_type}'. "
                f"Valid: {list(config.INTELLIGENCE_RULES)}"
            )

        with _conn() as conn:
            with conn.cursor() as cur:
                ids = raster_access.resolve_scene(cur, scene_uid)
                if ids is None:
                    raise ValueError(f"Scene not found: '{scene_uid}'")
                si_scene_id, _ = ids

                rows = repositories.get_latest_results_for_scene(
                    cur, si_scene_id, rule["sources"]
                )
                if not rows:
                    raise RuntimeError(
                        f"No indicator results found for scene '{scene_uid}'. "
                        f"Compute {rule['sources']} first."
                    )

                source_run_ids = [r["id"] for r in rows]
                source_types   = [r["indicator_type"] for r in rows]
                mean_values    = [float(r["mean_value"] or 0) for r in rows]
                is_real        = any(r["data_is_real"] for r in rows)

                signal = interpretation.combine_signals(mean_values)
                cls    = interpretation.intelligence_classification(signal, output_type)

                details = {
                    "rule": output_type,
                    "description": rule["description"],
                    "sources_used": source_types,
                    "mean_values": {
                        r["indicator_type"]: round(float(r["mean_value"] or 0), 6)
                        for r in rows
                    },
                    "combined_signal": round(signal, 6),
                }

                # Use actual valid_pixel_pct from source indicator results
                # (min across sources — conservative: quality is as weak as weakest source)
                source_vpct_values = [
                    float(r.get("valid_pixel_pct") or 95.0) for r in rows
                ]
                min_valid_pct = min(source_vpct_values)
                source_quality = assess_scene_quality(
                    is_real=is_real,
                    valid_pixel_pct=min_valid_pct,
                    acquisition_date=None,
                    available_bands=None,
                    required_bands=None,
                )

                output_id = repositories.insert_intelligence_output(
                    cur,
                    output_type=output_type,
                    si_scene_id=si_scene_id,
                    source_run_ids=source_run_ids,
                    source_types=source_types,
                    classification=cls,
                    is_real=is_real,
                    scene_date=None,
                    details=details,
                )
                conn.commit()

        intel_validity = gate_intelligence_output(
            classification=cls,
            output_type=output_type,
            source_quality=source_quality,
        )
        sem_level = resolve_semantic_level(
            output_type=output_type,
            effective_classification=intel_validity["effective_classification"],
            is_real=is_real,
            confidence_class=source_quality["confidence_class"],
        )

        return {
            "output_id": output_id,
            "scene_uid": scene_uid,
            "output_type": output_type,
            "classification": cls,
            "effective_classification": intel_validity["effective_classification"],
            "semantic_level": sem_level,
            "combined_signal": round(signal, 6),
            "sources": source_types,
            "data_is_real": is_real,
            "quality": source_quality,
            "validity": intel_validity,
            "details": details,
            "computed_at": datetime.now(timezone.utc).isoformat(),
        }

    def list_outputs(
        self, output_type: Optional[str] = None, limit: int = 50
    ) -> List[Dict]:
        with _conn() as conn:
            with conn.cursor() as cur:
                return repositories.list_intelligence_outputs(cur, output_type, limit)
