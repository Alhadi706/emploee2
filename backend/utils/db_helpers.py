"""
Database Helper Functions
Handles dataset storage and retrieval in SQLite

Extracted from main.py to reduce file size
"""

from typing import Dict, Any, List, Optional
import sqlite3
import json
import os


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CONSTANTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

BASE_DATA_DIR = os.getenv("BASE_DATA_DIR", "./data")
DATASETS_DB_PATH = os.path.join(BASE_DATA_DIR, "gis_datasets.db")
UPLOAD_STORAGE_DIR = os.path.join(BASE_DATA_DIR, "uploaded_files")
PDF_REPORTS_DIR = os.path.join(BASE_DATA_DIR, "pdf_reports")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SCHEMA MANAGEMENT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def ensure_dataset_columns(cur: sqlite3.Cursor) -> None:
    """Ensure all required columns exist in datasets table"""
    cur.execute("PRAGMA table_info(datasets)")
    existing = {row[1] for row in cur.fetchall()}
    
    if "file_path" not in existing:
        cur.execute("ALTER TABLE datasets ADD COLUMN file_path TEXT")
    if "metadata_json" not in existing:
        cur.execute("ALTER TABLE datasets ADD COLUMN metadata_json TEXT")
    
    new_columns = {
        "report_status": "TEXT DEFAULT 'idle'",
        "report_task_id": "TEXT",
        "report_path": "TEXT",
        "report_language": "TEXT DEFAULT 'ar'",
        "report_error": "TEXT",
        "report_updated_at": "INTEGER",
    }
    
    for name, ddl in new_columns.items():
        if name not in existing:
            cur.execute(f"ALTER TABLE datasets ADD COLUMN {name} {ddl}")


def init_dataset_store() -> None:
    """Initialize database and directory structure"""
    os.makedirs(BASE_DATA_DIR, exist_ok=True)
    os.makedirs(PDF_REPORTS_DIR, exist_ok=True)
    os.makedirs(UPLOAD_STORAGE_DIR, exist_ok=True)

    conn = sqlite3.connect(DATASETS_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS datasets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            filename TEXT NOT NULL,
            summary TEXT,
            report_ar TEXT,
            tags_json TEXT,
            feature_index_json TEXT,
            feature_names_text TEXT,
            created_at INTEGER,
            file_path TEXT,
            metadata_json TEXT
        )
        """
    )
    ensure_dataset_columns(cur)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_datasets_user ON datasets(user_id)")
    conn.commit()
    conn.close()


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DATASET CRUD OPERATIONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def store_dataset(user_id: str, dataset_info: Dict[str, Any]) -> int:
    """
    Store dataset metadata in SQLite database
    
    Args:
        user_id: User ID
        dataset_info: Dict containing:
            - filename: File name
            - summary: English summary
            - report_ar: Arabic report
            - tags: List of tags
            - feature_index: Dict of feature name -> coordinates
            - metadata: Additional metadata dict
    
    Returns:
        dataset_id: Integer ID of stored dataset
    """
    import time
    
    conn = sqlite3.connect(DATASETS_DB_PATH)
    cur = conn.cursor()
    
    tags = dataset_info.get("tags", [])
    feature_index = dataset_info.get("feature_index", {})
    metadata = dataset_info.get("metadata", {})
    file_path = dataset_info.get("file_path", "")
    
    # Create searchable text from feature names
    feature_names_text = " ".join(feature_index.keys()).lower()
    
    cur.execute(
        """
        INSERT INTO datasets (
            user_id, filename, summary, report_ar, 
            tags_json, feature_index_json, feature_names_text,
            created_at, file_path, metadata_json
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            dataset_info.get("filename", ""),
            dataset_info.get("summary", ""),
            dataset_info.get("report_ar", ""),
            json.dumps(tags, ensure_ascii=False),
            json.dumps(feature_index, ensure_ascii=False),
            feature_names_text,
            int(time.time()),
            file_path,
            json.dumps(metadata, ensure_ascii=False),
        ),
    )
    
    dataset_id = cur.lastrowid
    conn.commit()
    conn.close()
    
    return dataset_id


def load_datasets_for_user(user_id: str) -> List[Dict[str, Any]]:
    """Load all datasets for a user from database"""
    conn = sqlite3.connect(DATASETS_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, filename, summary, report_ar, tags_json, 
               feature_index_json, created_at, file_path, metadata_json,
               report_status, report_path, report_language
        FROM datasets 
        WHERE user_id = ? 
        ORDER BY created_at DESC
        """,
        (user_id,),
    )
    rows = cur.fetchall()
    conn.close()
    
    datasets = []
    for row in rows:
        (
            dataset_id, filename, summary, report_ar, tags_json,
            feature_index_json, created_at, file_path, metadata_json,
            report_status, report_path, report_language
        ) = row
        
        tags = json.loads(tags_json) if tags_json else []
        feature_index = json.loads(feature_index_json) if feature_index_json else {}
        metadata = json.loads(metadata_json) if metadata_json else {}
        
        datasets.append({
            "dataset_id": dataset_id,
            "filename": filename,
            "summary": summary,
            "report_ar": report_ar,
            "tags": tags,
            "feature_index": feature_index,
            "created_at": created_at,
            "file_path": file_path,
            "metadata": metadata,
            "report_status": report_status or "idle",
            "report_path": report_path,
            "report_language": report_language or "ar",
        })
    
    return datasets


def get_dataset_by_id(dataset_id: int) -> Optional[Dict[str, Any]]:
    """Get single dataset by ID"""
    conn = sqlite3.connect(DATASETS_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, user_id, filename, summary, report_ar, tags_json,
               feature_index_json, created_at, file_path, metadata_json,
               report_status, report_task_id, report_path, report_language,
               report_error, report_updated_at
        FROM datasets
        WHERE id = ?
        """,
        (dataset_id,),
    )
    row = cur.fetchone()
    conn.close()
    
    if not row:
        return None
    
    (
        did, user_id, filename, summary, report_ar, tags_json,
        feature_index_json, created_at, file_path, metadata_json,
        report_status, report_task_id, report_path, report_language,
        report_error, report_updated_at
    ) = row
    
    tags = json.loads(tags_json) if tags_json else []
    feature_index = json.loads(feature_index_json) if feature_index_json else {}
    metadata = json.loads(metadata_json) if metadata_json else {}
    
    return {
        "dataset_id": did,
        "user_id": user_id,
        "filename": filename,
        "summary": summary,
        "report_ar": report_ar,
        "tags": tags,
        "feature_index": feature_index,
        "created_at": created_at,
        "file_path": file_path,
        "metadata": metadata,
        "report_status": report_status or "idle",
        "report_task_id": report_task_id,
        "report_path": report_path,
        "report_language": report_language or "ar",
        "report_error": report_error,
        "report_updated_at": report_updated_at,
    }


def update_dataset_report_state(
    dataset_id: int,
    status: str,
    task_id: Optional[str] = None,
    path: Optional[str] = None,
    error: Optional[str] = None,
) -> None:
    """Update report generation status for a dataset"""
    import time
    
    conn = sqlite3.connect(DATASETS_DB_PATH)
    cur = conn.cursor()
    
    fields = ["report_status = ?", "report_updated_at = ?"]
    values = [status, int(time.time())]
    
    if task_id is not None:
        fields.append("report_task_id = ?")
        values.append(task_id)
    if path is not None:
        fields.append("report_path = ?")
        values.append(path)
    if error is not None:
        fields.append("report_error = ?")
        values.append(error)
    
    values.append(dataset_id)
    
    cur.execute(
        f"UPDATE datasets SET {', '.join(fields)} WHERE id = ?",
        values,
    )
    conn.commit()
    conn.close()


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DATASET SEARCH/FILTERING
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def find_dataset_by_tag(datasets: List[Dict[str, Any]], tag: str) -> Optional[Dict[str, Any]]:
    """Find first dataset matching tag"""
    for ds in datasets:
        if tag in ds.get("tags", []):
            return ds
    return None


def find_datasets_by_tag(datasets: List[Dict[str, Any]], tag: str) -> List[Dict[str, Any]]:
    """Find all datasets matching tag"""
    return [ds for ds in datasets if tag in ds.get("tags", [])]


def find_dataset_with_future_outlook(datasets: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Find first dataset with future outlook/predictions"""
    for ds in datasets:
        metadata = ds.get("metadata", {})
        if metadata.get("future_outlook"):
            return ds
    return None


def find_latest_dataset_with_buildings(datasets: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Find most recent dataset with building insights"""
    for ds in datasets:
        metadata = ds.get("metadata", {})
        if metadata.get("building_insights"):
            return ds
    return None
