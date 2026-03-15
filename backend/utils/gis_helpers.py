"""
GIS and Dataset Helper Functions
Extracted from main.py to reduce file size

Contains:
- Coordinate parsing and validation
- Dataset storage and retrieval
- GeoJSON manipulation
- Point records extraction
- Memory mining
"""

from typing import Dict, Any, List, Optional, Tuple
import pandas as pd
import sqlite3
import os
import time
import json


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CONSTANTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

BASE_DATA_DIR = os.getenv("BASE_DATA_DIR", "./data")
UPLOAD_STORAGE_DIR = os.path.join(BASE_DATA_DIR, "uploaded_files")
DATASETS_DB_PATH = os.path.join(BASE_DATA_DIR, "gis_datasets.db")
PDF_REPORTS_DIR = os.path.join(BASE_DATA_DIR, "pdf_reports")

STATUS_COLUMN_KEYWORDS = [
    "status", "state", "condition", "الحالة", "الوضع", "الحاله",
    "maintenance", "repair", "صيانة", "إصلاح", "تصليح"
]

MAINTENANCE_VALUE_KEYWORDS = [
    "maintenance", "repair", "broken", "damaged", "faulty",
    "صيانة", "إصلاح", "تصليح", "خربان", "عطلان", "معطل", "تالف"
]

MAX_POINT_FEATURES = int(os.getenv("MAX_POINT_FEATURES", "400"))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TEXT/STRING HELPERS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def normalize_text(value: Optional[Any]) -> str:
    """Normalize text for comparison"""
    if value is None:
        return ""
    return str(value).strip().lower()


def sanitize_filename(name: str) -> str:
    """Sanitize filename for safe storage"""
    if not name:
        return "upload.bin"
    safe = [c if c.isalnum() or c in ("-", "_", ".", " ") else "_" for c in name]
    cleaned = "".join(safe).strip().replace(" ", "_")
    return cleaned or "upload.bin"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# COORDINATE PARSING
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def parse_combined_coordinate_value(value: Any) -> Optional[Tuple[float, float]]:
    """
    Parse combined coordinate string like "32.5, 13.2" or "(32.5, 13.2)"
    Returns (lat, lon) tuple or None
    """
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.lower() in {"nan", "none"}:
        return None
    text = text.replace("(", "").replace(")", "").replace("،", ",")
    delimiter = "," if "," in text else " "
    parts = [p for p in text.split(delimiter) if p]
    if len(parts) < 2:
        return None
    try:
        lat_val = float(parts[0].strip())
        lon_val = float(parts[1].strip())
    except ValueError:
        return None
    return lat_val, lon_val


def row_hint_from_index(df: pd.DataFrame, idx: Any) -> int:
    """Get user-friendly row number from DataFrame index"""
    try:
        loc = df.index.get_loc(idx)
        if isinstance(loc, slice):
            loc = loc.start or 0
    except Exception:
        loc = 0
    return int(loc) + 2  # +2 for header row


def validate_split_coordinate_columns(df: pd.DataFrame, lat_col: str, lon_col: str) -> None:
    """
    Validate latitude and longitude columns
    Raises ValueError with Arabic error message if invalid
    """
    lat_series = pd.to_numeric(df[lat_col], errors="coerce")
    lon_series = pd.to_numeric(df[lon_col], errors="coerce")
    raw_lat = df[lat_col]
    raw_lon = df[lon_col]
    
    invalid_text_mask = (
        (raw_lat.notna() & raw_lat.astype(str).str.strip().ne("") & lat_series.isna())
        | (raw_lon.notna() & raw_lon.astype(str).str.strip().ne("") & lon_series.isna())
    )
    
    if invalid_text_mask.any():
        first_bad = invalid_text_mask[invalid_text_mask].index[0]
        row_hint = row_hint_from_index(df, first_bad)
        raise ValueError(
            f"تعذر تحويل الإحداثيات النصية إلى أرقام صحيحة في الصف {row_hint}. "
            f"الرجاء استخدام أرقام عشرية."
        )
    
    valid_mask = lat_series.notna() & lon_series.notna()
    if not valid_mask.any():
        raise ValueError(
            f"لم يتم العثور على إحداثيات صحيحة في الأعمدة '{lat_col}' و '{lon_col}'. "
            f"الرجاء استخدام قيم عشرية بالدرجات."
        )
    
    for idx in lat_series.index:
        if not valid_mask.loc[idx]:
            continue
        lat_val = float(lat_series.loc[idx])
        lon_val = float(lon_series.loc[idx])
        if not (-90 <= lat_val <= 90) or not (-180 <= lon_val <= 180):
            row_hint = row_hint_from_index(df, idx)
            raise ValueError(
                f"قيمة الإحداثيات خارج النطاق في الصف {row_hint}. "
                f"يجب أن يكون خط العرض بين -90 و90 وخط الطول بين -180 و180."
            )


def prepare_combined_coordinate_cache(df: pd.DataFrame, column: str) -> Dict[Any, Tuple[float, float]]:
    """
    Prepare cache of parsed coordinates from combined column
    Returns dict mapping row index to (lat, lon)
    """
    cache: Dict[Any, Tuple[float, float]] = {}
    for idx, raw in df[column].items():
        if pd.isna(raw):
            continue
        text_value = str(raw).strip()
        if not text_value or text_value.lower() in {"nan", "none"}:
            continue
        coords = parse_combined_coordinate_value(text_value)
        if coords is None:
            row_hint = row_hint_from_index(df, idx)
            raise ValueError(
                f"تعذر قراءة الإحداثيات من العمود '{column}' بالقرب من الصف {row_hint}. "
                f"الرجاء استخدام صيغة 'lat, lon'."
            )
        lat_val, lon_val = coords
        if not (-90 <= lat_val <= 90) or not (-180 <= lon_val <= 180):
            row_hint = row_hint_from_index(df, idx)
            raise ValueError(
                f"الإحداثيات في العمود '{column}' خارج النطاق المسموح به بالقرب من الصف {row_hint}."
            )
        cache[idx] = (lat_val, lon_val)
    return cache


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# STATUS/MAINTENANCE DETECTION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def detect_status_column_from_list(columns: List[str]) -> Optional[str]:
    """Detect status/maintenance column from list of column names"""
    for col in columns:
        norm = normalize_text(col)
        if any(keyword in norm for keyword in STATUS_COLUMN_KEYWORDS):
            return col
    return None


def value_indicates_maintenance(value: Optional[Any]) -> bool:
    """Check if value indicates maintenance/repair needed"""
    if value is None:
        return False
    norm = normalize_text(value)
    if not norm:
        return False
    return any(keyword in norm for keyword in MAINTENANCE_VALUE_KEYWORDS)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# GEOJSON MANIPULATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def extract_point_records_from_geojson(
    geojson: Optional[Dict[str, Any]], 
    status_field: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Extract point records from GeoJSON for maintenance analysis"""
    if not geojson or not geojson.get("features"):
        return []
    
    records = []
    for feat in geojson["features"]:
        if feat.get("geometry", {}).get("type") != "Point":
            continue
        coords = feat.get("geometry", {}).get("coordinates", [])
        if len(coords) < 2:
            continue
        
        lon, lat = coords[0], coords[1]
        props = feat.get("properties", {}) or {}
        
        name = None
        for key in ["name", "الاسم", "اسم", "Name", "NAME"]:
            if key in props and props[key]:
                name = str(props[key])
                break
        
        status = None
        if status_field and status_field in props:
            status = str(props[status_field])
        
        record = {
            "name": name or f"نقطة-{len(records)+1}",
            "lon": lon,
            "lat": lat,
        }
        
        if status:
            record["status"] = status
        
        records.append(record)
        
        if len(records) >= MAX_POINT_FEATURES:
            break
    
    return records


def geojson_from_point_records(records: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Convert point records back to GeoJSON"""
    if not records:
        return None
    
    features = []
    for rec in records:
        lon = rec.get("lon")
        lat = rec.get("lat")
        if lon is None or lat is None:
            continue
        
        props = {
            "name": rec.get("name", ""),
        }
        if "status" in rec:
            props["status"] = rec["status"]
        
        features.append({
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [lon, lat]
            },
            "properties": props
        })
    
    return {
        "type": "FeatureCollection",
        "features": features
    }


def summarize_point_records(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Generate summary statistics from point records"""
    if not records:
        return {}
    
    total = len(records)
    with_status = [r for r in records if "status" in r]
    status_count = len(with_status)
    
    maintenance_needed = 0
    if with_status:
        maintenance_needed = sum(
            1 for r in with_status 
            if value_indicates_maintenance(r.get("status"))
        )
    
    return {
        "total_points": total,
        "with_status": status_count,
        "maintenance_needed": maintenance_needed,
        "maintenance_percentage": (maintenance_needed / status_count * 100) if status_count > 0 else 0
    }


def detect_status_field_from_features(features: List[Dict[str, Any]]) -> Optional[str]:
    """Detect status field from GeoJSON features"""
    if not features:
        return None
    
    sample_props = features[0].get("properties", {})
    if not sample_props:
        return None
    
    return detect_status_column_from_list(list(sample_props.keys()))


def detect_name_value(props: Dict[str, Any]) -> Optional[str]:
    """Extract name value from feature properties"""
    for key in ["name", "الاسم", "اسم", "Name", "NAME", "title", "العنوان"]:
        if key in props and props[key]:
            return str(props[key])
    return None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# FILE STORAGE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def save_uploaded_file(user_id: str, filename: str, content: bytes) -> str:
    """Save uploaded file to disk and return path"""
    user_dir = os.path.join(UPLOAD_STORAGE_DIR, str(user_id or "default"))
    os.makedirs(user_dir, exist_ok=True)
    timestamp = int(time.time())
    safe_name = sanitize_filename(filename)
    path = os.path.join(user_dir, f"{timestamp}_{safe_name}")
    with open(path, "wb") as handle:
        handle.write(content)
    return path


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MEMORY MINING
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def build_memory_mining_insight(
    related_datasets: List[Dict[str, Any]], 
    current_category: str
) -> str:
    """
    Generate contextual insight from Memory Mining (spatial overlaps).
    
    Example output:
    "⚠️ لاحظتُ أن هذا المشروع يتقاطع مكانياً بنسبة 65% مع تحليل **مستشفى الجمهورية** 
     الذي قمنا به قبل شهرين. التوصية: مراجعة التنسيق لتجنب تعارض الأنشطة."
    """
    if not related_datasets:
        return ""
    
    insights = []
    for dataset in related_datasets[:3]:  # Top 3 most related
        name = dataset.get('dataset_name', 'مشروع سابق')
        overlap = dataset.get('overlap_percentage', 0)
        category = dataset.get('category', 'غير محدد')
        uploaded_at = dataset.get('uploaded_at', '')
        
        # Calculate time difference
        time_ref = "مؤخراً"
        if uploaded_at:
            try:
                from datetime import datetime
                upload_date = datetime.fromisoformat(uploaded_at.replace('Z', '+00:00'))
                now = datetime.now(upload_date.tzinfo)
                days_ago = (now - upload_date).days
                
                if days_ago < 7:
                    time_ref = "قبل أيام"
                elif days_ago < 30:
                    time_ref = f"قبل {days_ago // 7} أسابيع"
                elif days_ago < 365:
                    time_ref = f"قبل {days_ago // 30} شهر"
                else:
                    time_ref = f"قبل {days_ago // 365} سنة"
            except:
                pass
        
        # Build insight
        if overlap >= 50:
            severity = "⚠️ تداخل كبير"
            action = "التنسيق الفوري ضروري لتجنب تعارض المشروعين"
        elif overlap >= 20:
            severity = "🔍 تداخل ملحوظ"
            action = "يُنصح بمراجعة الخطط لتحديد نقاط التقاطع"
        else:
            severity = "📍 قرب مكاني"
            action = "قد يكون هناك فرصة للتكامل أو مشاركة الموارد"
        
        insight = (
            f"{severity}: يتقاطع هذا المشروع بنسبة **{overlap:.0f}%** مع مشروع "
            f"**{name}** ({category}) الذي قمنا بتحليله {time_ref}. {action}."
        )
        insights.append(insight)
    
    return "\n\n".join(insights)
