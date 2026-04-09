"""
sat_intel.raster_access
=======================
Low-level PostGIS raster query helpers.
Single responsibility: load raster bands from satellite_data.raster_tiles.

No business logic. No indicator math. No interpretation.
Anything that needs raw pixel arrays comes here.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import numpy as np
import psycopg2
import psycopg2.extras

from sat_intel.config import DB_CONFIG, DEFAULT_SCALE_FACTOR


def get_conn():
    return psycopg2.connect(**DB_CONFIG, cursor_factory=psycopg2.extras.RealDictCursor)


def load_band(cur, scene_uid: str, band_name: str) -> Optional[np.ndarray]:
    """
    Load one raster band from PostGIS and return reflectance-scaled numpy array.
    Pixel type 32BF → already in reflectance, scale=1.
    Pixel type 16BUI → raw uint16, scale=0.0001.
    """
    cur.execute(
        """
        SELECT ST_DumpValues(rast, 1) AS vals,
               ST_BandPixelType(rast, 1) AS pixel_type
        FROM satellite_data.raster_tiles
        WHERE scene_id = %s AND band_name = %s
        LIMIT 1;
        """,
        (scene_uid, band_name),
    )
    row = cur.fetchone()
    if row is None:
        return None
    raw = np.array(row["vals"], dtype=np.float32)
    scale = 1.0 if row["pixel_type"] == "32BF" else DEFAULT_SCALE_FACTOR
    return raw * scale


def available_bands(cur, scene_uid: str) -> List[str]:
    cur.execute(
        "SELECT DISTINCT band_name FROM satellite_data.raster_tiles WHERE scene_id = %s;",
        (scene_uid,),
    )
    return [r["band_name"] for r in cur.fetchall()]


def is_real_scene(cur, scene_uid: str) -> bool:
    """Real scenes use 32BF pixel type (COG ingestion); simulated use 16BUI."""
    cur.execute(
        "SELECT ST_BandPixelType(rast,1) AS pt FROM satellite_data.raster_tiles "
        "WHERE scene_id=%s LIMIT 1;",
        (scene_uid,),
    )
    row = cur.fetchone()
    return row is not None and row["pt"] == "32BF"


def resolve_scene(cur, scene_uid: str) -> Optional[Tuple[int, str]]:
    """
    Return (si_scene_id, scene_uid) from satellite_intelligence.scenes.
    scene_uid doubles as the key into satellite_data.raster_tiles.
    Returns None if not found.
    """
    cur.execute(
        "SELECT id, scene_uid FROM satellite_intelligence.scenes WHERE scene_uid = %s LIMIT 1;",
        (scene_uid,),
    )
    row = cur.fetchone()
    return (row["id"], row["scene_uid"]) if row else None


def get_scene_meta(cur, scene_uid: str) -> Optional[Dict]:
    """Merge satellite_intelligence.scenes with centroid from sentinel2_scenes."""
    cur.execute(
        "SELECT scene_uid, acquisition_date, data_source "
        "FROM satellite_intelligence.scenes WHERE scene_uid = %s;",
        (scene_uid,),
    )
    row = cur.fetchone()
    if row is None:
        return None
    cur.execute(
        "SELECT ST_X(ST_Centroid(bbox)) AS cx, ST_Y(ST_Centroid(bbox)) AS cy "
        "FROM satellite_data.sentinel2_scenes WHERE scene_id = %s;",
        (scene_uid,),
    )
    geo = cur.fetchone()
    return {
        "scene_uid": row["scene_uid"],
        "acquisition_date": row["acquisition_date"],
        "center_lon": float(geo["cx"]) if geo and geo["cx"] else 13.2,
        "center_lat": float(geo["cy"]) if geo and geo["cy"] else 32.85,
        "data_source": row["data_source"] or "sentinel2",
    }


def load_required_bands(
    cur, scene_uid: str, band_map: Dict[str, str]
) -> Dict[str, np.ndarray]:
    """
    Load all bands defined in band_map {role: band_name}.
    Raises ValueError if any band is missing.
    """
    avail = available_bands(cur, scene_uid)
    missing = {role: b for role, b in band_map.items() if b not in avail}
    if missing:
        raise ValueError(
            f"Scene '{scene_uid}' missing bands for requested roles "
            f"{list(missing.keys())}: needed {list(missing.values())}, have {avail}"
        )
    arrays: Dict[str, np.ndarray] = {}
    for role, band_name in band_map.items():
        arr = load_band(cur, scene_uid, band_name)
        if arr is None:
            raise RuntimeError(f"Failed to load band {band_name} from scene {scene_uid}")
        arrays[role] = arr
    return arrays
