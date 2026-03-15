# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 🛠️ MAIN HELPERS - Supporting Functions for main.py
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Helper functions extracted from main.py for clean architecture
# 
# Contains:
#   - Report Worker (Background PDF generation)
#   - Global Data Structures (USER_DATA_CONTEXT, USER_DATASETS, etc.)
#   - Constants & Configuration
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

import os
import threading
import tempfile
import uuid
from queue import Queue, Empty
from typing import Dict, Any, Optional, List

from pdf_generator import generate_pdf_report, summarize_geojson
from utils.db_helpers import (
    get_dataset_by_id,
    update_dataset_report_state
)
from language_utils import resolve_language_preference

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# GLOBAL DATA STRUCTURES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

USER_DATA_CONTEXT: Dict[str, str] = {}
DEBUG_LAST_UPLOAD: Dict[str, Any] = {}
USER_FEATURE_INDEX: Dict[str, Dict[str, List[float]]] = {}
USER_DATASETS: Dict[str, List[Dict[str, Any]]] = {}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CONSTANTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# Data directories
BASE_DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
DATASETS_DB_PATH = os.path.join(BASE_DATA_DIR, "datasets.db")
PDF_REPORTS_DIR = os.path.join(BASE_DATA_DIR, "reports")
UPLOAD_STORAGE_DIR = os.path.join(BASE_DATA_DIR, "uploads")

# Report worker
REPORT_QUEUE: Queue[Dict[str, Any]] = Queue()
REPORT_WORKER_THREAD: Optional[threading.Thread] = None
REPORT_WORKER_LOCK = threading.Lock()

# Configuration
MAX_POINT_FEATURES = int(os.getenv("MAX_POINT_FEATURES", "400"))
MAX_PREDICTION_DATASETS = int(os.getenv("MAX_PREDICTION_DATASETS", "50"))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# REPORT GENERATION WORKER (Background PDF Generation)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def _build_metrics_from_metadata(metadata: Dict[str, Any]) -> Dict[str, Any]:
    """Build metrics from dataset metadata"""
    metadata = metadata or {}
    metrics = metadata.get("geojson_metrics")
    if metrics:
        return metrics
    
    point_records = metadata.get("point_features") or []
    from utils.gis_helpers import geojson_from_point_records
    geojson = geojson_from_point_records(point_records)
    if geojson:
        return summarize_geojson(geojson)
    
    return {
        "feature_count": metadata.get("point_feature_count") or 0,
        "line_length_km": 0.0,
        "polygon_area_km2": 0.0,
        "extent_km": 0.0,
        "center_lat": 0.0,
        "center_lon": 0.0,
    }


def _format_infra_for_pdf(infra_analysis: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Format infrastructure analysis for PDF"""
    infra_analysis = infra_analysis or {}

    def _text_payload(ar_val: Optional[str], en_val: Optional[str]) -> Dict[str, Optional[str]]:
        return {
            "ar": ar_val or en_val or "",
            "en": en_val or ar_val or "",
            "fr": en_val or ar_val or "",
        }

    def _list_payload(ar_list: Optional[List[str]], en_list: Optional[List[str]]) -> Dict[str, List[str]]:
        return {
            "ar": ar_list or en_list or [],
            "en": en_list or ar_list or [],
            "fr": en_list or ar_list or [],
        }

    recs_ar = infra_analysis.get("recommendations_ar") or []
    recs_en = infra_analysis.get("recommendations_en") or []
    if not recs_ar and not recs_en:
        generic_ar = infra_analysis.get("resources_ar") or "راجع الملائمة البيئية قبل التنفيذ."
        generic_en = infra_analysis.get("resources_en") or "Review environmental alignment."
        recs_ar = [generic_ar]
        recs_en = [generic_en]

    return {
        "labels": _text_payload(infra_analysis.get("label_ar"), infra_analysis.get("label_en")),
        "environmental": _text_payload(
            infra_analysis.get("environmental_ar"), infra_analysis.get("environmental_en")
        ),
        "geotechnical": _text_payload(
            infra_analysis.get("geotechnical_ar"), infra_analysis.get("geotechnical_en")
        ),
        "resources": _text_payload(infra_analysis.get("resources_ar"), infra_analysis.get("resources_en")),
        "recommendations": _list_payload(recs_ar, recs_en),
        "data_sources": _list_payload(infra_analysis.get("layers_ar"), infra_analysis.get("layers_en")),
    }


def _build_pdf_payload(dataset: Dict[str, Any], language: Optional[str]) -> Dict[str, Any]:
    """Build payload for PDF generation"""
    metadata = dataset.get("metadata") or {}
    project_category = metadata.get("project_category") or dataset.get("project_category") or "Schools"
    infra_analysis = metadata.get("infra_analysis") or {}
    metrics = _build_metrics_from_metadata(metadata)
    
    lang = (language or metadata.get("preferred_language") or "ar").lower()
    if len(lang) > 2:
        lang = lang[:2]
    if lang not in {"ar", "en", "fr"}:
        lang = "en"
    
    return {
        "language": lang,
        "filename": dataset.get("filename"),
        "project_category": project_category,
        "infra_analysis": _format_infra_for_pdf(infra_analysis),
        "metrics": metrics,
    }


def _process_report_job(job: Dict[str, Any]) -> None:
    """Process a single report generation job"""
    dataset_id = job.get("dataset_id")
    if dataset_id is None:
        return
    
    dataset = get_dataset_by_id(int(dataset_id))
    if not dataset:
        update_dataset_report_state(
            int(dataset_id),
            status="error",
            error="لم يتم العثور على البيانات"
        )
        return
    
    task_id = job.get("task_id") or str(uuid.uuid4())
    language = job.get("language")
    
    update_dataset_report_state(
        int(dataset_id),
        status="running",
        task_id=task_id,
        error="",
        language=language
    )
    
    payload = _build_pdf_payload(dataset, language)
    tmp_path: Optional[str] = None
    
    try:
        pdf_bytes = generate_pdf_report(payload)
        os.makedirs(PDF_REPORTS_DIR, exist_ok=True)
        
        tmp_handle = tempfile.NamedTemporaryFile(
            delete=False,
            dir=PDF_REPORTS_DIR,
            suffix=".pdf"
        )
        try:
            tmp_handle.write(pdf_bytes)
            tmp_handle.flush()
            tmp_path = tmp_handle.name
        finally:
            tmp_handle.close()
        
        final_path = os.path.join(PDF_REPORTS_DIR, f"{dataset_id}_{task_id}.pdf")
        os.replace(tmp_path, final_path)
        
    except FileNotFoundError as font_err:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        error_msg = "جاري معالجة مشكلة الخطوط في التقرير الفني"
        update_dataset_report_state(int(dataset_id), status="error", error=error_msg)
        print(f"DEBUG: Font error for dataset {dataset_id}: {font_err}")
        return
        
    except Exception as e:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        error_msg = f"تعذر إنشاء التقرير: {str(e)[:100]}"
        update_dataset_report_state(int(dataset_id), status="error", error=error_msg)
        print(f"DEBUG: PDF generation error for dataset {dataset_id}: {e}")
        raise
    
    update_dataset_report_state(
        int(dataset_id),
        status="ready",
        task_id=task_id,
        path=final_path,
        error="",
        language=payload["language"]
    )


def _report_worker_loop() -> None:
    """Main report worker loop"""
    print("DEBUG: Report worker loop started successfully")
    while True:
        try:
            job = REPORT_QUEUE.get(timeout=1)
            print(f"DEBUG: Worker received job: {job.get('dataset_id')}")
        except Empty:
            continue
        
        try:
            _process_report_job(job)
            print(f"DEBUG: Worker completed job: {job.get('dataset_id')}")
        except Exception as exc:
            print(f"DEBUG: Worker error processing job {job.get('dataset_id')}: {exc}")
            dataset_id = job.get("dataset_id")
            if dataset_id is not None:
                update_dataset_report_state(
                    int(dataset_id),
                    status="error",
                    error=str(exc)[:400]
                )
        finally:
            REPORT_QUEUE.task_done()


def start_report_worker() -> None:
    """Start the background report worker thread"""
    global REPORT_WORKER_THREAD
    print("DEBUG: Starting report worker...")
    try:
        with REPORT_WORKER_LOCK:
            if REPORT_WORKER_THREAD and REPORT_WORKER_THREAD.is_alive():
                print("DEBUG: Worker already running")
                return
            
            REPORT_WORKER_THREAD = threading.Thread(
                target=_report_worker_loop,
                name="report-worker",
                daemon=True
            )
            REPORT_WORKER_THREAD.start()
            print("DEBUG: Report worker thread started successfully")
    except Exception as exc:
        print(f"DEBUG: CRITICAL - Failed to start worker: {exc}")
        raise


def enqueue_report_task(dataset_id: int, user_id: str, language: Optional[str]) -> Dict[str, Any]:
    """Enqueue a report generation task"""
    dataset = get_dataset_by_id(dataset_id)
    if not dataset:
        raise ValueError("Dataset not found")
    
    if str(dataset.get("user_id")) != str(user_id):
        raise ValueError("Forbidden")
    
    task_id = str(uuid.uuid4())
    lang = (
        language
        or dataset.get("report_language")
        or (dataset.get("metadata") or {}).get("preferred_language")
        or "ar"
    ).lower()
    
    if len(lang) > 2:
        lang = lang[:2]
    if lang not in {"ar", "en", "fr"}:
        lang = "en"
    
    # Clean up old report
    current_path = dataset.get("report_path")
    if current_path and os.path.exists(current_path):
        try:
            os.remove(current_path)
        except OSError:
            pass
    
    update_dataset_report_state(
        dataset_id,
        status="pending",
        task_id=task_id,
        path="",
        error="",
        language=lang
    )
    
    REPORT_QUEUE.put({
        "dataset_id": dataset_id,
        "task_id": task_id,
        "language": lang,
        "user_id": user_id
    })
    
    refreshed = get_dataset_by_id(dataset_id) or dataset
    
    # Build status payload
    status = refreshed.get("report_status") or "idle"
    report_path = refreshed.get("report_path")
    download_url = None
    
    if status == "ready" and report_path and os.path.exists(report_path):
        download_url = f"/gis/report/{dataset_id}/download?user_id={user_id}"
    
    return {
        "dataset_id": dataset_id,
        "task_id": task_id,
        "report_task_id": task_id,
        "report_status": status,
        "report_language": lang,
        "report_error": refreshed.get("report_error"),
        "report_url": download_url,
        "updated_at": refreshed.get("report_updated_at"),
    }
