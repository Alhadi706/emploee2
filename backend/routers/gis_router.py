# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 🗺️ COMPREHENSIVE GIS ROUTER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# All GIS endpoints extracted from main.py for clean architecture
# 
# Endpoints (10 total):
#   - POST /gis/upload (CORE - 700+ lines)
#   - POST /api/upload (alias)
#   - GET /api/gis_assets
#   - POST /gis/report
#   - GET /gis/report/{dataset_id}
#   - GET /gis/report/{dataset_id}/download
#   - POST /gis/generate-strategic-report
#   - POST /gis/analyze-drawing
#   - GET /gis/projects
#   - GET /gis/municipalities
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

from fastapi import APIRouter, UploadFile, File, Form, Query, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional, List, Dict, Any, Tuple
import pandas as pd
import io
import os
import json
import logging
import uuid
from datetime import datetime
from pyproj import Transformer
from shapely.geometry import Point, shape, Polygon
from queue import Queue

logger = logging.getLogger(__name__)

# Import spatial processing
from spatial_engine import process_spatial_file

# Import KMZ parser
from brain.kml_kmz_parser import KMLKMZParser

# Import helpers
from utils.gis_helpers import (
    validate_split_coordinate_columns as _validate_split_coordinate_columns,
    prepare_combined_coordinate_cache as _prepare_combined_coordinate_cache,
    detect_status_column_from_list as _detect_status_column_from_list,
    extract_point_records_from_geojson as _extract_point_records_from_geojson,
    geojson_from_point_records as _geojson_from_point_records,
    summarize_point_records as _summarize_point_records,
    detect_status_field_from_features as _detect_status_field_from_features,
    save_uploaded_file as _save_uploaded_file,
    build_memory_mining_insight as _build_memory_mining_insight,
)

# NEW: PostgreSQL database functions (replaces SQLite + in-memory storage)
try:
    from db import (
        store_gis_dataset,
        get_datasets_by_user,
        get_dataset_by_id,
        update_dataset_report_state,
        get_pool
    )
    DB_ENABLED = True
    print("✅ PostgreSQL database functions loaded in GIS router")
except Exception as e:
    print(f"⚠️ Database functions not available: {e}")
    DB_ENABLED = False
    get_pool = None

# NEW: GIS Core database functions (normalized spatial structure)
try:
    from gis_db import (
        create_gis_dataset,
        create_gis_asset,
        bulk_create_features,
        get_assets_by_project,
        get_datasets_by_user as get_gis_datasets_by_user,
        migrate_legacy_datasets
    )
    GIS_CORE_ENABLED = True
    print("✅ GIS Core database functions loaded")
except Exception as e:
    print(f"⚠️ GIS Core functions not available: {e}")
    GIS_CORE_ENABLED = False
    
# Fallback to legacy functions if needed
if not DB_ENABLED:
    try:
        from utils.db_helpers import (
            store_dataset as _store_dataset_legacy,
            get_dataset_by_id as _get_dataset_by_id_legacy,
            update_dataset_report_state as _update_dataset_report_state_legacy,
        )
    except:
        _store_dataset_legacy = None
        _get_dataset_by_id_legacy = None
        _update_dataset_report_state_legacy = None

from utils.prediction_helpers import (
    infer_prediction_domain as _infer_prediction_domain,
    build_prediction_payload as _build_prediction_payload,
    render_prediction_text as _render_prediction_text,
)

from llm import deepseek_real_data_analysis
from pdf_generator import summarize_geojson
from language_utils import resolve_language_preference, select_text_by_language

# Shared in-memory context stores (must be shared with AI router)
from main_helpers import USER_DATA_CONTEXT, DEBUG_LAST_UPLOAD, USER_FEATURE_INDEX, USER_DATASETS

# Import Analysis Manager
try:
    from analysis_manager import analysis_manager
    ANALYSIS_MANAGER_AVAILABLE = True
except:
    ANALYSIS_MANAGER_AVAILABLE = False
    analysis_manager = None

# Import Memory Manager
try:
    from memory_manager import memory_manager
    from memory_models import GlobalMemoryEvent, EventType, EventPriority
    MEMORY_BINDING_AVAILABLE = True
except:
    MEMORY_BINDING_AVAILABLE = False

# Import Data Registry (Phase A)
try:
    from data_registry import data_registry, DatasetStatus, GeometryType
    DATA_REGISTRY_ENABLED = True
except:
    DATA_REGISTRY_ENABLED = False

# Import Inference Engine
try:
    from inference_engine import inference_engine
    INFERENCE_ENABLED = True
except:
    INFERENCE_ENABLED = False

# Import Persistent Memory (Tier 2)
try:
    from memory.persistent import store_dataset_analysis, get_related_datasets
    MEMORY_SYSTEM_ENABLED = True
except:
    MEMORY_SYSTEM_ENABLED = False

# Import ERP Sync Service
try:
    from erp_sync import get_sync_service
except:
    def get_sync_service():
        return None

# Constants
MAX_POINT_FEATURES = int(os.getenv("MAX_POINT_FEATURES", "400"))

router = APIRouter(prefix="/gis", tags=["GIS"])

# Pydantic Models
class ReportRequest(BaseModel):
    dataset_id: int
    user_id: str
    language: Optional[str] = None

class DrawingAnalysisRequest(BaseModel):
    drawing_geojson: Dict[str, Any]
    user_id: Optional[str] = None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# HELPER FUNCTIONS (extracted from main.py)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def _detect_dataset_tags(filename: str, columns: List[str]) -> List[str]:
    """Detect dataset tags from filename and columns"""
    tags = set()
    fname = (filename or "").lower()
    cols = " ".join([str(c).lower() for c in columns])

    if any(k in fname for k in ["school", "مدرس", "مدرسة"]) or any(k in cols for k in ["school", "مدرسة"]):
        tags.add("schools")
    if any(k in fname for k in ["hospital", "مستشفى"]) or any(k in cols for k in ["hospital", "مستشفى"]):
        tags.add("hospitals")
    if any(k in fname for k in ["well", "بئر", "آبار"]) or any(k in cols for k in ["بئر", "الآبار"]):
        tags.add("wells")
    if any(k in fname for k in ["river", "pipeline", "مسار", "kml", "kmz"]) or any(k in cols for k in ["مسار", "خط"]):
        tags.add("routes")
    if any(k in fname for k in ["cad", "gis", "shp"]) or any(k in cols for k in ["x", "y", "latitude", "longitude"]):
        tags.add("spatial")

    return list(tags)


def _detect_project_category(filename: str, columns: List[str], geojson: Optional[Dict[str, Any]]) -> str:
    """Detect project category from filename, columns, and geojson"""
    parts = [filename or "", " ".join(str(c) for c in columns or [])]
    geom_counts = {"line": 0, "polygon": 0, "point": 0}
    
    if geojson:
        props_text: List[str] = []
        for feat in geojson.get("features", []):
            geom_type = (feat.get("geometry") or {}).get("type", "").lower()
            if "line" in geom_type:
                geom_counts["line"] += 1
            elif "poly" in geom_type:
                geom_counts["polygon"] += 1
            elif "point" in geom_type:
                geom_counts["point"] += 1
            props = feat.get("properties") or {}
            for val in props.values():
                if isinstance(val, str):
                    props_text.append(val)
        if props_text:
            parts.append(" ".join(props_text))
    
    blob = " ".join(parts).lower()

    def has_any(keywords: List[str]) -> bool:
        return any(k in blob for k in keywords)

    if has_any(["rail", "قطار", "railway"]):
        return "Railways"
    if has_any(["grid", "كهرب", "power"]):
        return "Power Grids"
    if has_any(["agri", "crop", "زراع"]):
        return "Agriculture"
    if has_any(["road", "طريق", "highway", "مسار", "line"]):
        return "Roads"
    if has_any(["school", "مدرسة", "hospital", "مرفق"]):
        return "Schools"

    if geom_counts["line"] > max(geom_counts["polygon"], geom_counts["point"]):
        return "Roads"
    if geom_counts["polygon"] >= 1:
        return "Agriculture"

    return "Schools"


def _compose_infrastructure_analysis(category: str) -> Dict[str, Any]:
    """Compose infrastructure analysis based on category"""
    templates = {
        "Roads": {
            "label_ar": "مشروعات الطرق",
            "label_en": "Roads & Highways",
            "environmental_ar": "تتم مقارنة مسار الطريق مع الحساسية البيئية",
            "environmental_en": "Check corridor overlap with protected habitats",
            "geotechnical_ar": "تحليل الانحدار لتحديد مناطق القطع والردم",
            "geotechnical_en": "Quantify slope percentages for stability",
            "resources_ar": "تقدير احتياجات الردميات والخرسانة",
            "resources_en": "Estimate gravel/asphalt volumes",
        },
        "Schools": {
            "label_ar": "منشآت تعليمية وخدمية",
            "label_en": "Schools & Public Facilities",
            "environmental_ar": "التحقق من التوافق مع المعايير البيئية",
            "environmental_en": "Verify environmental compliance",
            "geotechnical_ar": "تقييم استقرار التربة للمباني",
            "geotechnical_en": "Assess soil stability for structures",
            "resources_ar": "تحديد احتياجات البناء والصيانة",
            "resources_en": "Define construction and maintenance needs",
        },
    }
    return templates.get(category, templates["Schools"])


def _build_report_ar(df: pd.DataFrame, name_col: Optional[str] = None) -> str:
    """Build Arabic report from DataFrame"""
    lines = []
    lines.append("📊 الملخص التنفيذي للمرافق")
    lines.append("")
    
    facility_count = len(df)
    lines.append(f"✅ تم تحليل {facility_count} منشأة بنجاح")
    lines.append("")

    # Identify status column
    status_col = None
    for c in df.columns:
        cl = str(c).lower()
        if "حالة" in str(c) or "status" in cl or "maintenance" in cl:
            status_col = c
            break

    if status_col is not None:
        try:
            counts = df[status_col].astype(str).value_counts().head(5)
            lines.append("📋 الحالة التشغيلية:")
            for k, v in counts.items():
                percentage = (v / facility_count) * 100
                lines.append(f"   • {k}: {v} منشأة ({percentage:.0f}%)")
            lines.append("")
        except:
            pass

    return "\n".join(lines)


def _calculate_line_length(coordinates: List[List[float]]) -> float:
    """Calculate total length of a LineString in kilometers using Haversine"""
    from math import radians, cos, sin, asin, sqrt
    
    def haversine(lon1, lat1, lon2, lat2):
        lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
        dlon = lon2 - lon1
        dlat = lat2 - lat1
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * asin(sqrt(a))
        r = 6371  # Earth radius in km
        return c * r
    
    total_length = 0
    for i in range(len(coordinates) - 1):
        lon1, lat1 = coordinates[i]
        lon2, lat2 = coordinates[i + 1]
        total_length += haversine(lon1, lat1, lon2, lat2)
    
    return total_length


def _generate_fallback_from_analysis(analysis) -> str:
    """Generate Arabic narrative when DeepSeek API is unavailable"""
    if not analysis:
        return ""
    
    narrative = []
    
    # Key findings
    if hasattr(analysis, 'key_findings') and analysis.key_findings:
        narrative.append("🔍 النتائج الرئيسية:")
        for finding in analysis.key_findings[:3]:
            narrative.append(f"• {finding}")
        narrative.append("")
    
    # Statistics
    if hasattr(analysis, 'statistics'):
        stats = analysis.statistics
        narrative.append(f"📊 الإحصائيات:")
        narrative.append(f"• عدد المعالم: {stats.get('feature_count', 0)}")
        if stats.get('line_length_km'):
            narrative.append(f"• الطول الإجمالي: {stats['line_length_km']:.2f} كم")
        narrative.append("")
    
    return "\n".join(narrative) if narrative else "تم تحليل البيانات بنجاح"


def _build_report_status_payload(dataset: Dict[str, Any]) -> Dict[str, Any]:
    """Build report status payload"""
    status = dataset.get("report_status") or "idle"
    report_path = dataset.get("report_path")
    user_id = dataset.get("user_id")
    download_url = None
    
    if status == "ready" and report_path and os.path.exists(report_path) and user_id is not None:
        download_url = f"/gis/report/{dataset['dataset_id']}/download?user_id={user_id}"
    
    return {
        "dataset_id": dataset.get("dataset_id"),
        "task_id": dataset.get("report_task_id"),
        "report_task_id": dataset.get("report_task_id"),
        "report_status": status,
        "report_language": dataset.get("report_language"),
        "report_error": dataset.get("report_error"),
        "report_url": download_url,
        "updated_at": dataset.get("report_updated_at"),
    }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MAIN GIS UPLOAD ENDPOINT (700+ lines - THE CORE)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/upload")
async def upload_gis_file(file: UploadFile = File(...), user_id: str = Form("1")):
    """
    Parses an uploaded file (Excel/CSV or Spatial files) and converts it to GeoJSON.
    
    Supports:
    - Excel/CSV (with coordinates)
    - KML/KMZ (via KMLKMZParser)
    - Shapefiles (via spatial_engine)
    - DXF/ZIP
    
    Returns comprehensive analysis with AI insights.
    """
    print("\n" + "="*60)
    print(f"DEBUG: [UPLOAD START] File={file.filename}, User={user_id}")
    print("="*60)
    
    uid_str = str(user_id)
    original_filename = file.filename or "upload.bin"
    filename = original_filename.lower()
    
    print(f"DEBUG: [STEP 1] Reading file content...")
    content = await file.read()
    print(f"DEBUG: [STEP 1 DONE] File size: {len(content)} bytes")
    
    # Save uploaded file
    try:
        stored_file_path = _save_uploaded_file(uid_str, original_filename, content)
    except Exception:
        stored_file_path = ""
    
    # Initialize variables
    geojson = None
    summary = ""
    count = 0
    coord_mode: str = "unknown"
    coord_columns: List[str] = []
    parsed_rows: int = 0
    report_ar: str = ""
    feature_index: Dict[str, List[float]] = {}
    columns_for_category: List[str] = []
    dataset_metadata: Dict[str, Any] = {}
    
    if stored_file_path:
        dataset_metadata["file_path"] = stored_file_path
    
    spatial_point_records: List[Dict[str, Any]] = []
    spatial_status_field: Optional[str] = None
    combined_coord_cache: Dict[Any, Tuple[float, float]] = {}

    try:
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # PATH 1: Excel / CSV
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        if filename.endswith((".csv", ".xlsx", ".xls")):
            df = None
            try:
                if filename.endswith(".csv"):
                    df = pd.read_csv(io.BytesIO(content))
                else:
                    df = pd.read_excel(io.BytesIO(content))
            except Exception as parse_err:
                if "no columns" in str(parse_err).lower() or "empty" in str(parse_err).lower():
                    return {"status": "error", "message": "الملف المرفوع فارغ أو تالف"}
                raise
            
            if df is None or df.empty:
                return {"status": "error", "message": "الملف المرفوع فارغ"}

            # Normalize columns
            df.columns = [str(c).strip() for c in df.columns]
            columns_for_category = df.columns.tolist()
            dataset_metadata["tabular_columns"] = columns_for_category

            # Summary for LLM
            summary = f"User uploaded file: {file.filename}\n" \
                      f"Type: Tabular Data\n" \
                      f"Row Count: {len(df)}\n" \
                      f"Columns: {', '.join(df.columns)}\n" \
                      f"Data Preview:\n{df.head(5).to_string(index=False)}"

            # Find Coordinates + Name Column
            lat_col = None
            lon_col = None
            combined_col = None
            name_col = None
            
            candidates_lat = ["lat", "latitude", "y", "northing", "خط العرض", "شماليات"]
            candidates_lon = ["lon", "lng", "longitude", "x", "easting", "خط الطول", "شرقيات"]
            candidates_name = [
                "name", "الاسم", "اسم", "اسم المشروع", "اسم المنشأة", "اسم المرفق",
                "facility", "school", "مدرسة", "hospital", "مستشفى"
            ]
            
            # Search for split columns
            for c in df.columns:
                cl = c.lower()
                if any(x == cl for x in candidates_lat) or "latitude" in cl:
                    lat_col = c
                if any(x == cl for x in candidates_lon) or "longitude" in cl:
                    lon_col = c
                if not name_col and any(n in cl for n in candidates_name):
                    name_col = c
            
            # Search for combined columns
            if not lat_col or not lon_col:
                for c in df.columns:
                    cl = c.lower()
                    if ("coordinates" in cl) or ("coord" in cl) or ("موقع" in c):
                        combined_col = c
                        break
                    
                    # Check first row
                    try:
                        val = str(df.iloc[0][c])
                        val_norm = val.replace("،", ",")
                        if "," in val_norm and len(val_norm.split(",")) == 2:
                            parts = val_norm.split(",")
                            float(parts[0])
                            float(parts[1])
                            combined_col = c
                            break
                    except:
                        continue

            # Debug column detection
            print("\n" + "="*80)
            print("🔍 [GIS_ROUTER] COLUMN DETECTION:")
            print("="*80)
            print(f"Columns: {df.columns.tolist()}")
            print(f"Name: {name_col}, Lat: {lat_col}, Lon: {lon_col}, Combined: {combined_col}")
            print("="*80 + "\n")

            # Non-spatial table
            if not lat_col and not lon_col and not combined_col:
                report_ar = _build_report_ar(df, name_col=name_col)
                geojson = None
                count = int(len(df))
                coord_mode = "none"
                coord_columns = []
                raise StopIteration

            # Validate coordinates
            if lat_col and lon_col:
                _validate_split_coordinate_columns(df, lat_col, lon_col)
            if combined_col:
                combined_coord_cache = _prepare_combined_coordinate_cache(df, combined_col)

            # Metadata
            if name_col:
                dataset_metadata["name_column"] = name_col

            status_col = _detect_status_column_from_list(df.columns.tolist())
            if status_col:
                dataset_metadata["status_column"] = status_col

            # Build GeoJSON features
            transformer = None
            features = []
            point_records: List[Dict[str, Any]] = []
            
            for row_idx, row in df.iterrows():
                try:
                    lat = 0.0
                    lon = 0.0
                    
                    if combined_col:
                        cached = combined_coord_cache.get(row_idx)
                        if not cached:
                            continue
                        lat, lon = cached
                        coord_mode = "combined"
                        coord_columns = [combined_col]
                    else:
                        if pd.isna(row[lat_col]) or pd.isna(row[lon_col]):
                            continue
                        lat = float(row[lat_col])
                        lon = float(row[lon_col])
                        coord_mode = "split"
                        coord_columns = [lat_col, lon_col]
                    
                    # Auto-detect UTM
                    if abs(lat) > 90 and not transformer:
                        transformer = Transformer.from_crs("EPSG:32633", "EPSG:4326", always_xy=True)

                    if transformer:
                        lon, lat = transformer.transform(lon, lat)
                    
                    # Libya bounds check
                    if row_idx < 3:
                        if not (9.3 <= lon <= 25.2 and 19.5 <= lat <= 33.2):
                            print(f"⚠️ WARNING: Point {row_idx+1} outside Libya bounds!")
                            print(f"   Coordinates: lon={lon:.4f}, lat={lat:.4f}")

                    # Build properties
                    props = row.to_dict()
                    if lat_col: del props[lat_col]
                    if lon_col: del props[lon_col]
                    if combined_col: del props[combined_col]
                    
                    props = {k: (v if pd.notna(v) else None) for k, v in props.items()}
                    props["_original_lat"] = lat
                    props["_original_lon"] = lon

                    status_val = None
                    if status_col and status_col in row and pd.notna(row[status_col]):
                        status_val = str(row[status_col]).strip()

                    record_name = None
                    if name_col and name_col in row and pd.notna(row[name_col]):
                        record_name = str(row[name_col]).strip()
                    
                    # Debug first feature
                    if row_idx == 0:
                        print("\n" + "="*80)
                        print("🗺️ [GIS_ROUTER] FIRST FEATURE:")
                        print(f"Coordinates: [{lon}, {lat}]")
                        print(f"Name: {record_name}")
                        print("="*80 + "\n")

                    features.append({
                        "type": "Feature",
                        "geometry": {"type": "Point", "coordinates": [lon, lat]},
                        "properties": props
                    })
                    parsed_rows += 1
                    
                    if record_name:
                        try:
                            feature_index[record_name] = [lon, lat]
                        except:
                            pass

                    if len(point_records) < MAX_POINT_FEATURES:
                        point_record = {
                            "name": record_name or f"نقطة-{len(point_records)+1}",
                            "lon": lon,
                            "lat": lat,
                        }
                        if status_val:
                            point_record["status"] = status_val
                        point_records.append(point_record)
                        
                except Exception as e:
                    continue
            
            if len(features) == 0:
                return {"status": "error", "message": "تعذر تحليل الإحداثيات"}

            print(f"✅ [GIS_ROUTER] GeoJSON created: {len(features)} features\n")
            
            geojson = {"type": "FeatureCollection", "features": features}
            count = len(features)
            
            if not report_ar:
                report_ar = _build_report_ar(df, name_col=name_col)
            
            if point_records:
                dataset_metadata["point_features"] = point_records
                dataset_metadata["point_feature_source"] = "tabular"
                dataset_metadata["point_feature_count"] = len(point_records)
                dataset_metadata["maintenance_summary"] = _summarize_point_records(point_records)

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # PATH 2: KML/KMZ (Using Brain Parser)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        elif filename.endswith((".kml", ".kmz")):
            print("🧠 [GIS_ROUTER] Using KML/KMZ Parser from brain/")
            parser = KMLKMZParser()
            
            # Call parser with content and filename (correct signature)
            result = parser.process_file(content, original_filename)
            
            if not result.get("success"):
                error_msg = result.get("message_ar", "فشل معالجة ملف KML/KMZ")
                return {"status": "error", "message": error_msg}
            
            geojson = result.get("geojson")
            count = len(geojson.get("features", [])) if geojson else 0
            metadata_kml = result.get("metadata", {})

            if count == 0:
                debug_msg = ""
                try:
                    debug_obj = result.get("debug") or {}
                    if debug_obj:
                        debug_msg = f"\nتفاصيل تقنية: {json.dumps(debug_obj, ensure_ascii=False)}"
                except Exception:
                    debug_msg = ""
                return {
                    "status": "error",
                    "message": "لم يتم العثور على أي معالم صالحة داخل ملف KMZ/KML. تأكد أن الملف يحتوي LineString/Point/Polygon أو gx:Track." + debug_msg,
                }
            
            # Build detailed summary for AI context
            total_length_km = metadata_kml.get("total_length_km", 0)
            placemark_names = metadata_kml.get("placemark_names", [])
            feature_types = metadata_kml.get("feature_types", {})
            
            summary_parts = [f"User uploaded KML/KMZ file: {original_filename}"]
            
            if total_length_km > 0:
                summary_parts.append(f"Total line length: {total_length_km:.2f} km")
            
            if placemark_names:
                summary_parts.append(f"Placemark names: {', '.join(placemark_names[:5])}")
            
            if feature_types:
                type_summary = ", ".join([f"{k}: {v}" for k, v in feature_types.items()])
                summary_parts.append(f"Feature types: {type_summary}")
            
            summary = "\n".join(summary_parts)
            
            # Build Arabic report
            report_ar = result.get("ai_summary", "")
            if not report_ar and metadata_kml:
                report_ar = f"📝 تحليل ملف KML/KMZ:\n"
                report_ar += f"📍 عدد العناصر: {count}\n"
                if total_length_km > 0:
                    report_ar += f"📏 إجمالي الطول: {total_length_km:.2f} كم\n"
                if placemark_names:
                    report_ar += f"🏷️ العناصر: {', '.join(placemark_names[:3])}\n"
            
            coord_mode = "kml_parser"
            coord_columns = ["geometry"]
            
            # Extract metadata for context
            if metadata_kml:
                dataset_metadata.update({
                    "kml_metadata": metadata_kml,
                    "total_length_km": total_length_km,
                    "feature_types": feature_types,
                    "placemark_names": placemark_names
                })
            
            print(f"✅ [KML_PARSER] Processed: {count} features")
            print(f"📊 [KML_PARSER] Summary: {summary}")
            print(f"📊 [KML_PARSER] Metadata: {json.dumps(dataset_metadata, ensure_ascii=False, indent=2)}")
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # PATH 3: Spatial Engine (SHP/DXF/ZIP)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        elif filename.endswith((".shp", ".dxf", ".zip")):
            print("🛰️ [GIS_ROUTER] Using Spatial Engine")
            engine = process_spatial_file(content, file.filename)
            geojson = engine.get("geojson")
            count = len(geojson.get("features", [])) if geojson else 0
            summary = engine.get("summary", "")
            report_ar = engine.get("report_ar", "")
            coord_mode = "spatial_engine"
            coord_columns = ["geometry"]
            
            building_insights = engine.get("building_insights")
            if building_insights:
                dataset_metadata["building_insights"] = building_insights
            
            if geojson:
                spatial_status_field = _detect_status_field_from_features(geojson.get("features", []))
                if spatial_status_field:
                    dataset_metadata["status_column"] = spatial_status_field
                spatial_point_records = _extract_point_records_from_geojson(geojson, spatial_status_field)

        else:
            return {"status": "error", "message": "صيغة الملف غير مدعومة"}

    except StopIteration:
        pass
    except Exception as e:
        import traceback
        error_detail = str(e) if "coordinate" in str(e).lower() else "خطأ غير متوقع"
        print(f"DEBUG: Processing error: {traceback.format_exc()}")
        return {"status": "error", "message": f"تعذرت معالجة الملف: {error_detail}"}

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # POST-PROCESSING: Analysis, Reports, Memory
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    if geojson is not None or report_ar:
        project_category = _detect_project_category(file.filename, columns_for_category, geojson)
        infra_analysis = _compose_infrastructure_analysis(project_category)

        # Build report
        base_report = (
            f"📋 الملخص التنفيذي\n\n"
            f"✅ تم تحليل ملف '{file.filename}' بنجاح\n"
            f"📍 تم رصد وتحليل {count} عنصر جغرافي\n"
        )
        
        sections = [base_report]
        if report_ar:
            sections.append(report_ar)
        report_ar = "\n".join([s for s in sections if s]).strip()

        dataset_metadata["project_category"] = project_category
        if infra_analysis:
            dataset_metadata["infra_analysis"] = infra_analysis

        if geojson:
            dataset_metadata["geojson_metrics"] = summarize_geojson(geojson)

        # Save context
        USER_DATA_CONTEXT[uid_str] = summary
        DEBUG_LAST_UPLOAD[uid_str] = {"filename": file.filename, "count": count}
        USER_FEATURE_INDEX[uid_str] = feature_index

        detected_tags = _detect_dataset_tags(file.filename, columns_for_category)

        # Prediction
        prediction_domain = _infer_prediction_domain(project_category, detected_tags, file.filename, columns_for_category)
        future_payload = _build_prediction_payload(
            prediction_domain,
            project_category,
            detected_tags,
            dataset_metadata,
            infra_analysis,
            count,
        )
        if future_payload:
            dataset_metadata["future_outlook"] = future_payload
            prediction_ar = _render_prediction_text(future_payload, "ar")
            if prediction_ar:
                sections.append("🔮 التطلعات المستقبلية\n" + prediction_ar)
        
        # Inference Engine
        inference_analysis = {}
        smart_capsule = ""
        ai_enhanced = False
        
        if INFERENCE_ENABLED and geojson:
            try:
                inference_analysis = inference_engine.analyze_dataset(
                    data=geojson,
                    category=project_category
                )
                ai_enhanced = inference_analysis.get("ai_enhanced", False)
                smart_capsule = inference_engine.build_smart_capsule(inference_analysis)
                
                if ai_enhanced:
                    smart_capsule = "🧠 **تحليل معزز بالذكاء الاصطناعي**\n\n" + smart_capsule
                
                dataset_metadata["inference_analysis"] = inference_analysis
                dataset_metadata["smart_capsule"] = smart_capsule
                dataset_metadata["ai_enhanced"] = ai_enhanced
                
                print(f"✅ [INFERENCE] Success! AI Enhanced: {ai_enhanced}")
            except Exception as e:
                print(f"⚠️ [INFERENCE] Failed: {e}")

        # Persistent Memory
        persistent_dataset_id = None
        memory_mining_insight = ""
        
        if MEMORY_SYSTEM_ENABLED and geojson:
            try:
                client_code = "GENERAL"
                if "MOH" in file.filename.upper() or "صحة" in file.filename:
                    client_code = "MOH"
                elif "MED" in file.filename.upper() or "تعليم" in file.filename:
                    client_code = "MED"
                
                persistent_dataset_id = store_dataset_analysis(
                    client_code=client_code,
                    user_id=uid_str,
                    dataset_name=file.filename,
                    category=project_category,
                    geojson=geojson,
                    inference_analysis=inference_analysis,
                    smart_capsule=smart_capsule,
                    ai_enhanced=ai_enhanced
                )
                
                if persistent_dataset_id:
                    print(f"✅ [MEMORY] Dataset stored: ID={persistent_dataset_id}")
                    
                    related_datasets = get_related_datasets(persistent_dataset_id, min_overlap=10.0)
                    if related_datasets:
                        memory_mining_insight = _build_memory_mining_insight(related_datasets, project_category)
                        dataset_metadata["memory_mining"] = {
                            "related_count": len(related_datasets),
                            "insight": memory_mining_insight
                        }
            except Exception as e:
                print(f"⚠️ [MEMORY] Failed: {e}")

        # Data Registry (Phase A)
        registry_dataset_id = None
        if DATA_REGISTRY_ENABLED and geojson:
            try:
                bounds = {"minx": 180, "miny": 90, "maxx": -180, "maxy": -90}
                geometry_type_detected = GeometryType.UNKNOWN
                
                if geojson.get("features"):
                    for feature in geojson["features"]:
                        geom = feature.get("geometry")
                        if geom and geom.get("coordinates"):
                            geom_type = geom.get("type", "Unknown")
                            if geom_type == "Point":
                                geometry_type_detected = GeometryType.POINT
                                lon, lat = geom["coordinates"]
                                bounds["minx"] = min(bounds["minx"], lon)
                                bounds["maxx"] = max(bounds["maxx"], lon)
                                bounds["miny"] = min(bounds["miny"], lat)
                                bounds["maxy"] = max(bounds["maxy"], lat)
                
                registry_dataset_id = data_registry.register_dataset(
                    user_id=uid_str,
                    source_file=file.filename,
                    geometry_type=geometry_type_detected.value,
                    feature_count=count,
                    bounds=bounds,
                    linked_schemas=["gis", "memory"],
                    status=DatasetStatus.VALID,
                    metadata={
                        "project_category": project_category,
                        "tags": detected_tags,
                        "ai_enhanced": ai_enhanced
                    }
                )
                print(f"✅ [DATA_REGISTRY] Dataset registered: {registry_dataset_id}")
            except Exception as e:
                print(f"⚠️ [DATA_REGISTRY] Failed: {e}")

        # Store dataset
        dataset_info = {
            "filename": file.filename,
            "summary": summary,
            "report_ar": report_ar,
            "feature_index": feature_index,
            "count": count,
            "coord_mode": coord_mode,
            "coord_columns": coord_columns,
            "tags": detected_tags,
            "project_category": project_category,
            "infra_analysis": infra_analysis,
            "file_path": stored_file_path,
            "metadata": dataset_metadata,
        }
        
        preferred_lang = resolve_language_preference(report_ar or "ar")
        dataset_info["preferred_language"] = preferred_lang
        dataset_metadata["preferred_language"] = preferred_lang
        dataset_info["user_id"] = uid_str
        
        print(f"DEBUG: Storing dataset to GIS Core...")
        
        # Store to GIS Core (normalized spatial structure)
        dataset_id = None
        asset_id = None
        
        if GIS_CORE_ENABLED and get_pool:
            try:
                pool = get_pool()
                
                # Extract project_id from query params if available
                project_id = None  # TODO: Get from request context or create auto-project
                
                # Calculate bounds from GeoJSON
                bounds = {}
                if geojson and geojson.get('features'):
                    lats = []
                    lons = []
                    for feature in geojson['features']:
                        geom = feature.get('geometry', {})
                        coords = geom.get('coordinates', [])
                        if geom.get('type') == 'Point' and len(coords) >= 2:
                            lons.append(coords[0])
                            lats.append(coords[1])
                    
                    if lats and lons:
                        bounds = {
                            "minLat": min(lats),
                            "maxLat": max(lats),
                            "minLon": min(lons),
                            "maxLon": max(lons)
                        }
                
                # 1. Create dataset record
                dataset_id = await create_gis_dataset(
                    pool=pool,
                    user_id=uid_str,
                    dataset_name=file.filename,
                    filename=file.filename,
                    file_type=file.content_type or "unknown",
                    file_path=stored_file_path,
                    feature_count=count,
                    bounds=bounds,
                    metadata=dataset_metadata,
                    tags=detected_tags,
                    project_id=project_id
                )
                print(f"✅ Dataset created in gis_core.datasets: ID={dataset_id}")
                
                # 2. Create asset record
                if geojson and geojson.get('features'):
                    # Calculate centroid
                    centroid_lat = sum(lats) / len(lats) if lats else None
                    centroid_lon = sum(lons) / len(lons) if lons else None
                    
                    asset_id = await create_gis_asset(
                        pool=pool,
                        dataset_id=dataset_id,
                        project_id=project_id,
                        asset_name=file.filename,
                        asset_type=project_category or 'general',
                        asset_category=project_category,
                        description=f"Uploaded file: {file.filename}",
                        feature_count=count,
                        bounds=bounds,
                        centroid_lat=centroid_lat,
                        centroid_lon=centroid_lon,
                        metadata=dataset_metadata
                    )
                    print(f"✅ Asset created in gis_core.assets: ID={asset_id}")
                    
                    # 3. Bulk insert features
                    features_inserted = await bulk_create_features(
                        pool=pool,
                        asset_id=asset_id,
                        geojson_features=geojson['features']
                    )
                    print(f"✅ Inserted {features_inserted} features into gis_core.asset_features")
                
                print(f"✅ Full GIS Core storage complete: Dataset={dataset_id}, Asset={asset_id}")
                
            except Exception as e:
                print(f"❌ Failed to store in GIS Core: {e}")
                import traceback
                traceback.print_exc()
                # Fallback to legacy storage
                dataset_id = None
        
        # Fallback: Store to legacy erp_core.gis_datasets if GIS Core failed
        if dataset_id is None and DB_ENABLED:
            try:
                dataset_id = await store_gis_dataset(
                    user_id=uid_str,
                    dataset_name=file.filename,
                    filename=file.filename,
                    file_type=file.content_type or "unknown",
                    feature_count=count,
                    geojson=geojson,
                    metadata=dataset_metadata,
                    tags=detected_tags
                )
                print(f"⚠️ Fallback: Stored in erp_core.gis_datasets with ID={dataset_id}")
            except Exception as e:
                print(f"❌ Legacy storage also failed: {e}")
        
        dataset_info["dataset_id"] = dataset_id
        dataset_info["asset_id"] = asset_id
        dataset_info["report_status"] = "idle"
        dataset_info["report_task_id"] = None
        dataset_info["report_language"] = preferred_lang
        dataset_info["report_path"] = ""
        
        # DEPRECATED: No longer storing in RAM (USER_DATASETS)
        # All data now persists in PostgreSQL database
        # existing = USER_DATASETS.get(uid_str, [])
        # existing.append(dataset_info)
        # USER_DATASETS[uid_str] = existing[-8:]
        
        # Comprehensive Analysis
        comprehensive_analysis = None
        ai_narrative = None
        
        if geojson and ANALYSIS_MANAGER_AVAILABLE:
            try:
                domain = "general"
                filename_lower = file.filename.lower()
                if any(word in filename_lower for word in ["hospital", "مستشفى", "health", "صحة"]):
                    domain = "healthcare"
                elif any(word in filename_lower for word in ["school", "مدرسة", "education"]):
                    domain = "education"
                elif any(word in filename_lower for word in ["road", "طريق", "line"]):
                    domain = "infrastructure"
                
                parsed_data_for_analysis = []
                for feature in geojson.get("features", []):
                    props = feature.get("properties", {}) or {}
                    geom = feature.get("geometry", {})
                    
                    feature_record = dict(props)
                    feature_record["_geometry_type"] = geom.get("type", "Unknown")
                    
                    coords = geom.get("coordinates", [])
                    if geom.get("type") == "Point" and len(coords) >= 2:
                        feature_record["longitude"] = coords[0]
                        feature_record["latitude"] = coords[1]
                    elif geom.get("type") == "LineString" and len(coords) > 0:
                        feature_record["longitude"] = coords[0][0]
                        feature_record["latitude"] = coords[0][1]
                        feature_record["_line_length_km"] = _calculate_line_length(coords)
                    
                    parsed_data_for_analysis.append(feature_record)
                
                comprehensive_analysis = analysis_manager.analyze_uploaded_dataset(
                    dataset_id=dataset_id,
                    user_id=int(uid_str),
                    filename=file.filename,
                    geojson=geojson,
                    parsed_data=parsed_data_for_analysis,
                    domain=domain
                )
                
                if comprehensive_analysis:
                    ai_narrative = deepseek_real_data_analysis(
                        file_name=file.filename,
                        data_preview=comprehensive_analysis.narrative_prompt,
                        stats=comprehensive_analysis.to_dict()
                    )
                    
                    if not ai_narrative:
                        ai_narrative = _generate_fallback_from_analysis(comprehensive_analysis)
                
            except Exception as e:
                print(f"❌ [ANALYSIS_MANAGER] Failed: {e}")
        
        # Memory Binding
        if MEMORY_BINDING_AVAILABLE and comprehensive_analysis:
            try:
                centroid = None
                if comprehensive_analysis.bounds:
                    bounds = comprehensive_analysis.bounds
                    centroid = {
                        "lat": (bounds["minLat"] + bounds["maxLat"]) / 2,
                        "lon": (bounds["minLon"] + bounds["maxLon"]) / 2
                    }
                
                memory_event = GlobalMemoryEvent(
                    event_type=EventType.DATA_UPLOAD,
                    priority=EventPriority.MEDIUM,
                    title=f"رفع بيانات GIS: {file.filename}",
                    description=ai_narrative[:500] if ai_narrative else f"تم رفع {count} معلم جغرافي",
                    department="GIS",
                    user_id=int(uid_str) if uid_str else 1,
                    related_entity_type="gis_dataset",
                    related_entity_id=dataset_id,
                    location=centroid,
                    metadata={
                        "filename": file.filename,
                        "feature_count": count,
                        "timestamp": datetime.now().isoformat()
                    }
                )
                
                await memory_manager.store_event(memory_event)
                print(f"✅ [MEMORY_BINDING] Event created for dataset {dataset_id}")
            except Exception as mem_err:
                print(f"⚠️ [MEMORY_BINDING] Failed: {mem_err}")
        
        status_payload = _build_report_status_payload(dataset_info)
        status_payload.setdefault("dataset_id", dataset_id)

        response = {
            "status": "success",
            "filename": file.filename,
            "count": count,
            "geojson": geojson,
            "report_ar": report_ar,
            "feature_index": feature_index,
            "project_category": project_category,
            "infra_analysis": infra_analysis,
            "dataset_id": dataset_id,
            "smart_capsule": smart_capsule,
            "inference_analysis": inference_analysis,
            "ai_enhanced": ai_enhanced,
            "comprehensive_analysis": comprehensive_analysis.to_dict() if comprehensive_analysis else None,
            "ai_narrative": ai_narrative,
            "key_findings": comprehensive_analysis.key_findings if comprehensive_analysis else [],
            "recommendations": comprehensive_analysis.recommendations if comprehensive_analysis else [],
            "bounds": comprehensive_analysis.bounds if comprehensive_analysis else None,
            "auto_zoom": True if comprehensive_analysis else False,
            **status_payload,
        }
        
        print(f"DEBUG: [UPLOAD COMPLETE] Returning response for dataset {dataset_id}")
        print("="*60 + "\n")
        return response
    else:
        return {"status": "error", "message": "لم يتم العثور على بيانات قابلة للمعالجة"}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# OTHER GIS ENDPOINTS (Extracted from main.py)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/report")
async def request_gis_report(payload: ReportRequest):
    """Request PDF report generation for a dataset"""
    if DB_ENABLED:
        dataset = await get_dataset_by_id(payload.dataset_id)
    else:
        dataset = _get_dataset_by_id_legacy(payload.dataset_id) if _get_dataset_by_id_legacy else None
    
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    if str(dataset.get("user_id")) != str(payload.user_id):
        raise HTTPException(status_code=403, detail="Forbidden")
    
    # Enqueue report task (implementation would be in main or separate module)
    return {
        "status": "pending",
        "message": "Report generation started",
        "dataset_id": payload.dataset_id
    }


@router.get("/report/{dataset_id}")
async def get_report_status(dataset_id: int, user_id: str = Query(...)):
    """Get report generation status"""
    if DB_ENABLED:
        dataset = await get_dataset_by_id(dataset_id)
    else:
        dataset = _get_dataset_by_id_legacy(dataset_id) if _get_dataset_by_id_legacy else None
    
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    if str(dataset.get("user_id")) != str(user_id):
        raise HTTPException(status_code=403, detail="Forbidden")
    
    return _build_report_status_payload(dataset)


@router.get("/report/{dataset_id}/download")
async def download_report(dataset_id: int, user_id: str = Query(...)):
    """Download generated PDF report"""
    if DB_ENABLED:
        dataset = await get_dataset_by_id(dataset_id)
    else:
        dataset = _get_dataset_by_id_legacy(dataset_id) if _get_dataset_by_id_legacy else None
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    if str(dataset.get("user_id")) != str(user_id):
        raise HTTPException(status_code=403, detail="Forbidden")
    
    report_path = dataset.get("report_path")
    if not report_path or not os.path.exists(report_path):
        raise HTTPException(status_code=404, detail="Report file not found")
    
    return FileResponse(
        report_path,
        media_type="application/pdf",
        filename=f"report_{dataset_id}.pdf"
    )


@router.post("/generate-strategic-report")
async def generate_strategic_report(payload: dict):
    """Generate strategic report from uploaded data"""
    # Placeholder for strategic report generation
    return {
        "success": True,
        "message": "Strategic report generation initiated",
        "report_id": "strategic_001"
    }


@router.post("/analyze-drawing")
async def analyze_drawing(request: DrawingAnalysisRequest):
    """
    Analyze drawn geometry against existing datasets
    
    - Check intersections with buildings, roads, utilities
    - Calculate terrain profile
    - Estimate costs
    - Generate warnings
    """
    try:
        drawing_geojson = request.drawing_geojson
        drawing_geom = shape(drawing_geojson["geometry"])
        
        # Placeholder analysis
        intersections = {
            "buildings": 0,
            "roads": 0,
            "utilities": 0,
            "trees": 0,
            "water_bodies": 0
        }
        
        warnings = []
        affected_features = []
        
        # Calculate costs
        estimated_cost_factors = {
            "building_demolition": intersections["buildings"] * 500000,
            "tree_removal": intersections["trees"] * 1500,
            "utility_relocation": intersections["utilities"] * 200000,
        }
        total_cost = sum(estimated_cost_factors.values())
        
        # Terrain analysis
        terrain = {
            "minElevation": 245,
            "maxElevation": 312,
            "elevationChange": 67,
            "averageSlope": 7.2,
            "maxSlope": 14.5,
        }
        
        return {
            "success": True,
            "intersections": intersections,
            "warnings": warnings,
            "affected_features": affected_features,
            "estimated_cost": total_cost,
            "cost_breakdown": estimated_cost_factors,
            "terrain": terrain,
            "recommendations": [
                "مراجعة المسار لتقليل التقاطعات مع المباني",
                "التنسيق مع شركات المرافق قبل البدء",
                "إجراء مسح تفصيلي للتضاريس"
            ]
        }
        
    except Exception as e:
        print(f"❌ Error analyzing drawing: {e}")
        return {
            "success": False,
            "error": str(e)
        }


@router.get("/projects")
async def get_gis_projects():
    """
    Get all projects with geographic locations for GIS map display
    
    Returns projects from PostgreSQL database, ERP cache, or demo data
    """
    projects = []
    
    # Priority 1: Get projects from PostgreSQL database (erp_core.projects)
    if DB_ENABLED:
        try:
            from db import get_projects_by_user
            db_projects = await get_projects_by_user()  # Get all projects
            
            for p in db_projects:
                if p.get("location_lat") and p.get("location_lon"):
                    projects.append({
                        "id": f"db-{p['id']}",
                        "name": p.get("name", "Unnamed Project"),
                        "description": p.get("description", ""),
                        "status": p.get("status", "active"),
                        "location": {
                            "lat": float(p["location_lat"]),
                            "lon": float(p["location_lon"])
                        },
                        "created_at": p["created_at"].isoformat() if p.get("created_at") else None,
                        "metadata": p.get("metadata", {}),
                        "category": "gis_project",
                        "source": "postgresql"
                    })
            
            if projects:
                print(f"✅ Loaded {len(projects)} projects from PostgreSQL")
                return {
                    "success": True,
                    "projects": projects,
                    "count": len(projects),
                    "source": "postgresql"
                }
        except Exception as e:
            print(f"⚠️ Error fetching projects from PostgreSQL: {e}")
    
    # Priority 2: Get from ERP sync cache
    sync_service = get_sync_service()
    
    if sync_service:
        try:
            cached_projects = sync_service.get_cached_projects(with_location=True)
            
            if cached_projects:
                for p in cached_projects:
                    budget = float(p.get("estimated_costing", 0))
                    spent = float(p.get("total_costing_amount", 0))
                    progress = (spent / budget * 100) if budget > 0 else 0
                    
                    projects.append({
                        "id": p.get("geo_project_id") or p.get("erp_project_name"),
                        "name": p.get("project_name", "Unnamed Project"),
                        "status": p.get("status", "Open"),
                        "budget": budget,
                        "spent": spent,
                        "progress": round(progress, 1),
                        "location": {
                            "lat": float(p["location_latitude"]),
                            "lon": float(p["location_longitude"])
                        },
                        "category": "infrastructure"
                    })
                
                return {
                    "success": True,
                    "projects": projects,
                    "count": len(projects),
                    "source": "cached"
                }
        except Exception as e:
            print(f"⚠️ Error fetching GIS projects: {e}")
    
    # Fallback to demo data
    return {
        "success": True,
        "projects": [
            {
                "id": "demo-1",
                "name": "مشروع البنية التحتية - طرابلس",
                "status": "Open",
                "budget": 500000,
                "spent": 320000,
                "progress": 64,
                "location": {"lat": 32.8872, "lon": 13.1913},
                "category": "infrastructure"
            },
            {
                "id": "demo-2",
                "name": "تطوير نظام المياه - بنغازي",
                "status": "Open",
                "budget": 400000,
                "spent": 280000,
                "progress": 70,
                "location": {"lat": 32.1195, "lon": 20.0686},
                "category": "water"
            }
        ],
        "count": 2,
        "source": "demo"
    }


@router.get("/municipalities")
async def get_libya_municipalities():
    """
    Get Libya administrative boundaries (municipalities) as GeoJSON
    """
    try:
        geojson_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "libya_municipalities.geojson")
        
        if os.path.exists(geojson_path):
            with open(geojson_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        else:
            return {
                "type": "FeatureCollection",
                "name": "Libya Administrative Boundaries",
                "features": []
            }
    except Exception as e:
        print(f"❌ Error loading municipalities: {e}")
        return {
            "type": "FeatureCollection",
            "name": "Libya Administrative Boundaries",
            "features": []
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# GIS CORE ENDPOINTS (NEW - Phase 2)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/migrate-legacy-data")
async def migrate_legacy_gis_data():
    """
    Migrate GIS data from erp_core.gis_datasets to gis_core structure
    
    This endpoint:
    1. Reads from erp_core.gis_datasets
    2. Creates records in gis_core.datasets
    3. Creates assets in gis_core.assets
    4. Inserts features in gis_core.asset_features
    """
    if not GIS_CORE_ENABLED:
        return {
            "success": False,
            "error": "GIS Core is not enabled"
        }
    
    try:
        pool = get_pool()
        result = await migrate_legacy_datasets(pool)
        
        return {
            "success": True,
            "migrated": result.get("migrated", 0),
            "total": result.get("total", 0),
            "message": f"Successfully migrated {result['migrated']} datasets to GIS Core"
        }
    except Exception as e:
        logger.error(f"❌ Migration failed: {e}")
        import traceback
        traceback.print_exc()
        return {
            "success": False,
            "error": str(e)
        }


@router.get("/projects/{project_id}/assets")
async def get_project_assets(project_id: int):
    """
    Get all GIS assets for a specific project
    
    Returns assets from gis_core with their metadata
    """
    if not GIS_CORE_ENABLED:
        return {
            "success": False,
            "error": "GIS Core is not enabled",
            "assets": []
        }
    
    try:
        pool = get_pool()
        assets = await get_assets_by_project(pool, project_id)
        
        return {
            "success": True,
            "project_id": project_id,
            "assets": assets,
            "count": len(assets)
        }
    except Exception as e:
        logger.error(f"❌ Failed to get assets for project {project_id}: {e}")
        return {
            "success": False,
            "error": str(e),
            "assets": []
        }


@router.get("/datasets")
async def list_gis_datasets(user_id: str = Query(None), limit: int = Query(50)):
    """
    List GIS datasets from gis_core.datasets
    
    Optionally filter by user_id
    """
    if not GIS_CORE_ENABLED:
        return {
            "success": False,
            "error": "GIS Core is not enabled",
            "datasets": []
        }
    
    try:
        pool = get_pool()
        
        if user_id:
            datasets = await get_gis_datasets_by_user(pool, user_id)
        else:
            # Get all datasets (admin view)
            async with pool.acquire() as conn:
                rows = await conn.fetch("""
                    SELECT id, user_id, project_id, dataset_name, filename, 
                           feature_count, tags, status, created_at
                    FROM gis_core.datasets
                    WHERE status = 'active'
                    ORDER BY created_at DESC
                    LIMIT $1
                """, limit)
                datasets = [dict(row) for row in rows]
        
        return {
            "success": True,
            "datasets": datasets,
            "count": len(datasets)
        }
    except Exception as e:
        logger.error(f"❌ Failed to list datasets: {e}")
        return {
            "success": False,
            "error": str(e),
            "datasets": []
        }


@router.get("/datasets/{dataset_id}/features")
async def get_dataset_features(dataset_id: int):
    """
    Get all features (GeoJSON) for a specific dataset
    
    Returns features from gis_core.asset_features joined with assets
    """
    if not GIS_CORE_ENABLED:
        return {
            "success": False,
            "error": "GIS Core is not enabled",
            "geojson": None
        }
    
    try:
        pool = get_pool()
        
        async with pool.acquire() as conn:
            # Get dataset info
            dataset = await conn.fetchrow("""
                SELECT id, dataset_name, feature_count
                FROM gis_core.datasets
                WHERE id = $1 AND status = 'active'
            """, dataset_id)
            
            if not dataset:
                raise HTTPException(status_code=404, detail="Dataset not found")
            
            # Get asset for this dataset
            asset = await conn.fetchrow("""
                SELECT id FROM gis_core.assets
                WHERE dataset_id = $1
                LIMIT 1
            """, dataset_id)
            
            if not asset:
                return {
                    "success": True,
                    "geojson": {
                        "type": "FeatureCollection",
                        "features": []
                    },
                    "dataset_name": dataset['dataset_name'],
                    "feature_count": 0
                }
            
            # Get all features for this asset
            features_rows = await conn.fetch("""
                SELECT 
                    ST_AsGeoJSON(geometry)::jsonb AS geometry_geojson,
                    properties
                FROM gis_core.asset_features
                WHERE asset_id = $1
                ORDER BY feature_index
            """, asset['id'])
            
            # Build GeoJSON FeatureCollection
            features = []
            for row in features_rows:
                geometry_geojson = row['geometry_geojson']
                properties = row['properties'] if isinstance(row['properties'], dict) else {}
                
                feature = {
                    "type": "Feature",
                    "geometry": geometry_geojson,
                    "properties": properties
                }
                features.append(feature)
            
            geojson = {
                "type": "FeatureCollection",
                "features": features
            }
            
            logger.info(f"✅ Retrieved {len(features)} features from dataset {dataset_id}")
            
            return {
                "success": True,
                "geojson": geojson,
                "dataset_name": dataset['dataset_name'],
                "feature_count": len(features)
            }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Failed to get dataset features: {e}")
        return {
            "success": False,
            "error": str(e),
            "geojson": None
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# API ALIASES (for backward compatibility)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# Mount alias endpoints at root level
@router.post("/api/upload", include_in_schema=False)
async def api_upload_alias(file: UploadFile = File(...), user_id: str = Form("1")):
    """Alias for /gis/upload - backward compatibility"""
    return await upload_gis_file(file, user_id)


@router.get("/api/gis_assets", include_in_schema=False)
async def get_gis_assets(user_id: str = Query("1")):
    """Return all GIS layers/projects for a user"""
    return {
        "success": True,
        "projects": [],
        "layers": [],
        "total_projects": 0,
        "total_layers": 0,
        "message": "GIS assets API ready"
    }


# ─────────────────────────────────────────────────────────────────────────────
# MAP DRAWING → PENDING REVIEW
# ─────────────────────────────────────────────────────────────────────────────

class DrawAddRequest(BaseModel):
    asset_name: str
    asset_type: str = "ManualPoint"
    lat: float
    lng: float
    properties: Dict[str, Any] = {}
    tenant_id: str
    project_id: Optional[str] = None
    site_id: Optional[str] = None
    user_id: Optional[str] = "system"


def _gis_pool():
    try:
        from main import app
        return app.state.db_pool
    except Exception:
        try:
            from db_pool import get_pool
            return get_pool()
        except Exception as exc:
            raise RuntimeError(f"Cannot get DB pool: {exc}")


@router.post("/draw/add", tags=["GIS Drawing"])
async def add_asset_from_map_drawing(body: DrawAddRequest):
    """
    إضافة نقطة من رسم الخريطة → تُسجَّل بحالة pending_review
    وتُرسَل إشعارًا لفريق GIS للمراجعة.
    """
    asset_label = f"DRW-{uuid.uuid4().hex[:8].upper()}"
    try:
        pool = _gis_pool()
        async with pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO workspace.assets (
                    id, asset_id, asset_name, asset_type,
                    status, review_status, review_level,
                    source_type, tenant_id, project_id, site_id,
                    geometry, properties
                ) VALUES (
                    gen_random_uuid(), $1, $2, $3,
                    'pending_review', 'pending_review', 'gis',
                    'map_drawing', $4, $5, $6,
                    ST_SetSRID(ST_MakePoint($7, $8), 4326),
                    $9::jsonb
                )
                """,
                asset_label,
                body.asset_name,
                body.asset_type,
                body.tenant_id,
                body.project_id,
                body.site_id,
                body.lng,
                body.lat,
                json.dumps(body.properties),
            )
    except Exception as exc:
        logger.error(f"/draw/add DB error: {exc}")
        raise HTTPException(status_code=500, detail=str(exc))

    # إشعار لفريق GIS
    try:
        from notifications.notify import notify_department
        await notify_department("gis", asset_label, "new_pending_review", body.tenant_id)
    except Exception as exc:
        logger.warning(f"/draw/add notify failed: {exc}")

    return {
        "status": "pending_review",
        "asset_id": asset_label,
        "message": "تمت الإضافة بنجاح. في انتظار مراجعة فريق GIS.",
    }
