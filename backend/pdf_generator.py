"""PDF generation + GeoJSON summarization.

This project expects:
- `generate_pdf_report(payload) -> bytes`
- `summarize_geojson(geojson) -> dict`

The implementation here is dependency-free and produces a minimal valid PDF.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple, Optional
import math


def _iter_positions_from_geometry(geom: Dict[str, Any]) -> List[Tuple[float, float]]:
    """Extract (lon, lat) tuples from a GeoJSON geometry."""
    gtype = (geom or {}).get("type")
    coords = (geom or {}).get("coordinates")
    if not gtype or coords is None:
        return []

    def walk(obj):
        if isinstance(obj, (list, tuple)):
            if len(obj) >= 2 and all(isinstance(x, (int, float)) for x in obj[:2]):
                yield (float(obj[0]), float(obj[1]))
            else:
                for item in obj:
                    yield from walk(item)

    return list(walk(coords))


def _haversine_km(a: Tuple[float, float], b: Tuple[float, float]) -> float:
    lon1, lat1 = a
    lon2, lat2 = b
    r = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    h = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(h)))


def summarize_geojson(geojson: Dict[str, Any]) -> Dict[str, Any]:
    features = (geojson or {}).get("features") or []
    all_pts: List[Tuple[float, float]] = []
    line_length_km = 0.0

    for feat in features:
        geom = (feat or {}).get("geometry") or {}
        gtype = (geom.get("type") or "").lower()
        pts = _iter_positions_from_geometry(geom)
        all_pts.extend(pts)

        if gtype == "linestring" and len(pts) >= 2:
            for i in range(len(pts) - 1):
                line_length_km += _haversine_km(pts[i], pts[i + 1])

    if not all_pts:
        return {
            "feature_count": len(features),
            "line_length_km": round(line_length_km, 2),
            "polygon_area_km2": 0.0,
            "extent_km": 0.0,
            "center_lat": 0.0,
            "center_lon": 0.0,
        }

    lons = [p[0] for p in all_pts]
    lats = [p[1] for p in all_pts]
    min_lon, max_lon = min(lons), max(lons)
    min_lat, max_lat = min(lats), max(lats)
    center_lon = (min_lon + max_lon) / 2
    center_lat = (min_lat + max_lat) / 2

    extent_km = _haversine_km((min_lon, min_lat), (max_lon, max_lat))

    return {
        "feature_count": len(features),
        "line_length_km": round(line_length_km, 2),
        "polygon_area_km2": 0.0,
        "extent_km": round(extent_km, 2),
        "center_lat": round(center_lat, 6),
        "center_lon": round(center_lon, 6),
        "bbox": {"minLon": min_lon, "minLat": min_lat, "maxLon": max_lon, "maxLat": max_lat},
    }


def generate_pdf_report(payload: Dict[str, Any]) -> bytes:
    """Generate a minimal PDF with a text dump of the payload.

    Produces a valid single-page PDF using built-in Helvetica.
    """
    title = str(payload.get("title") or "GIS Report")
    language = str(payload.get("language") or "ar")

    lines: List[str] = []
    lines.append(title)
    lines.append(f"language: {language}")

    for key in ("executive_summary", "report_ar", "report_en", "metrics"):
        if key in payload and payload[key]:
            lines.append("")
            lines.append(f"== {key} ==")
            val = payload[key]
            if isinstance(val, (dict, list)):
                lines.append(str(val))
            else:
                lines.append(str(val))

    # Simple PDF text content stream (ASCII-safe)
    def esc(s: str) -> str:
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    text_lines = [esc(l) for l in lines]

    # Build a basic PDF structure
    objects: List[bytes] = []

    # 1) Catalog
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    # 2) Pages
    objects.append(b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>")
    # 3) Page
    objects.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>")

    # 4) Content stream
    y = 760
    content_ops = ["BT", "/F1 12 Tf", "72 760 Td"]
    for i, line in enumerate(text_lines):
        if i == 0:
            content_ops.append(f"({line}) Tj")
        else:
            y -= 14
            content_ops.append("0 -14 Td")
            content_ops.append(f"({line}) Tj")
        if y < 72:
            break
    content_ops.append("ET")
    content = ("\n".join(content_ops) + "\n").encode("utf-8", errors="replace")
    objects.append(b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n" + content + b"endstream")

    # 5) Font
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    # Write xref
    pdf = bytearray()
    pdf += b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"

    offsets = [0]
    for i, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf += f"{i} 0 obj\n".encode()
        pdf += obj + b"\nendobj\n"

    xref_pos = len(pdf)
    pdf += f"xref\n0 {len(objects)+1}\n".encode()
    pdf += b"0000000000 65535 f \n"
    for off in offsets[1:]:
        pdf += f"{off:010d} 00000 n \n".encode()

    pdf += b"trailer\n"
    pdf += f"<< /Size {len(objects)+1} /Root 1 0 R >>\n".encode()
    pdf += b"startxref\n"
    pdf += f"{xref_pos}\n".encode()
    pdf += b"%%EOF\n"

    return bytes(pdf)
