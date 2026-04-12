"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
File Management Router - Document & GIS File Upload
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Handles file uploads for ERP modules and GIS layers
"""

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends
from fastapi.responses import FileResponse
from typing import Optional, List
import shutil
import os
from pathlib import Path
from datetime import datetime
import uuid
import psycopg2
from psycopg2.extras import RealDictCursor

router = APIRouter(prefix="/api/v1/files", tags=["File Management"])

# Storage configuration
UPLOAD_BASE_DIR = Path("/home/alhadi/uploads")
UPLOAD_BASE_DIR.mkdir(exist_ok=True, parents=True)

# Create subdirectories for different file types
(UPLOAD_BASE_DIR / "assets").mkdir(exist_ok=True)
(UPLOAD_BASE_DIR / "projects").mkdir(exist_ok=True)
(UPLOAD_BASE_DIR / "correspondence").mkdir(exist_ok=True)
(UPLOAD_BASE_DIR / "maintenance").mkdir(exist_ok=True)
(UPLOAD_BASE_DIR / "gis_layers").mkdir(exist_ok=True)
(UPLOAD_BASE_DIR / "reports").mkdir(exist_ok=True)

# Allowed file types
ALLOWED_EXTENSIONS = {
    'documents': {'.pdf', '.doc', '.docx', '.xls', '.xlsx', '.txt'},
    'images': {'.jpg', '.jpeg', '.png', '.gif', '.bmp'},
    'gis': {'.kmz', '.kml', '.geojson', '.shp', '.dbf', '.shx'},
    'archives': {'.zip', '.rar', '.7z'}
}

ALL_ALLOWED = set().union(*ALLOWED_EXTENSIONS.values())

# Database config
DB_CONFIG = {
    'host': 'localhost',
    'port': 5433,
    'database': 'digital_employees',
    'user': 'digital',
    "password": os.getenv("DB_PASSWORD", "")
}

def get_db_connection():
    """Get database connection"""
    return psycopg2.connect(**DB_CONFIG)

def get_file_category(filename: str) -> str:
    """Determine file category based on extension"""
    ext = Path(filename).suffix.lower()
    for category, extensions in ALLOWED_EXTENSIONS.items():
        if ext in extensions:
            return category
    return 'other'

def create_file_record(conn, file_info: dict):
    """Create file metadata record in database"""
    cur = conn.cursor()
    try:
        # Create attachments table if not exists
        cur.execute("""
            CREATE TABLE IF NOT EXISTS workspace.file_attachments (
                id SERIAL PRIMARY KEY,
                file_id VARCHAR(100) UNIQUE NOT NULL,
                entity_type VARCHAR(50) NOT NULL,
                entity_id VARCHAR(100) NOT NULL,
                original_filename VARCHAR(255) NOT NULL,
                stored_filename VARCHAR(255) NOT NULL,
                file_path TEXT NOT NULL,
                file_size BIGINT NOT NULL,
                file_type VARCHAR(50),
                mime_type VARCHAR(100),
                uploaded_by VARCHAR(100),
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                metadata JSONB,
                INDEX idx_entity (entity_type, entity_id),
                INDEX idx_file_id (file_id)
            )
        """)
        
        cur.execute("""
            INSERT INTO workspace.file_attachments 
            (file_id, entity_type, entity_id, original_filename, stored_filename, 
             file_path, file_size, file_type, mime_type, uploaded_by, metadata)
            VALUES (%(file_id)s, %(entity_type)s, %(entity_id)s, %(original_filename)s, 
                    %(stored_filename)s, %(file_path)s, %(file_size)s, %(file_type)s, 
                    %(mime_type)s, %(uploaded_by)s, %(metadata)s)
            RETURNING id, file_id
        """, file_info)
        
        result = cur.fetchone()
        conn.commit()
        return result
        
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cur.close()

@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    entity_type: str = Form(...),  # 'asset', 'project', 'work_order', 'correspondence'
    entity_id: str = Form(...),
    uploaded_by: Optional[str] = Form(None),
    description: Optional[str] = Form(None)
):
    """
    Upload a file and associate it with an entity
    
    Supported entity types:
    - asset: Asset documentation (manuals, photos, reports)
    - project: Project documents (plans, designs, contracts)
    - work_order: Maintenance documentation (reports, photos)
    - correspondence: Letter attachments (scanned documents)
    - gis_layer: GIS data files (KMZ, KML, GeoJSON)
    """
    
    # Validate file extension
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in ALL_ALLOWED:
        raise HTTPException(
            status_code=400, 
            detail=f"File type {file_ext} not allowed. Allowed: {', '.join(ALL_ALLOWED)}"
        )
    
    # Validate file size (max 50MB)
    file.file.seek(0, 2)  # Seek to end
    file_size = file.file.tell()
    file.file.seek(0)  # Reset to start
    
    if file_size > 50 * 1024 * 1024:  # 50MB
        raise HTTPException(status_code=400, detail="File size exceeds 50MB limit")
    
    # Generate unique file ID
    file_id = str(uuid.uuid4())
    
    # Create filename: {entity_type}_{entity_id}_{file_id}{ext}
    stored_filename = f"{entity_type}_{entity_id}_{file_id}{file_ext}"
    
    # Determine storage directory
    if entity_type == "gis_layer":
        storage_dir = UPLOAD_BASE_DIR / "gis_layers"
    elif entity_type in ["asset", "project", "correspondence", "work_order"]:
        storage_dir = UPLOAD_BASE_DIR / entity_type.replace("_", "")
    else:
        storage_dir = UPLOAD_BASE_DIR / "other"
        storage_dir.mkdir(exist_ok=True)
    
    file_path = storage_dir / stored_filename
    
    # Save file
    try:
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")
    
    # Create database record
    file_info = {
        'file_id': file_id,
        'entity_type': entity_type,
        'entity_id': entity_id,
        'original_filename': file.filename,
        'stored_filename': stored_filename,
        'file_path': str(file_path),
        'file_size': file_size,
        'file_type': get_file_category(file.filename),
        'mime_type': file.content_type,
        'uploaded_by': uploaded_by or 'system',
        'metadata': {
            'description': description,
            'original_name': file.filename,
            'upload_date': datetime.now().isoformat()
        }
    }
    
    try:
        conn = get_db_connection()
        db_result = create_file_record(conn, file_info)
        conn.close()
        
        return {
            "success": True,
            "file_id": file_id,
            "filename": file.filename,
            "stored_filename": stored_filename,
            "file_size": file_size,
            "file_type": get_file_category(file.filename),
            "url": f"/api/v1/files/download/{file_id}",
            "entity": {
                "type": entity_type,
                "id": entity_id
            }
        }
        
    except Exception as e:
        # Cleanup file if database insert fails
        if file_path.exists():
            file_path.unlink()
        raise HTTPException(status_code=500, detail=f"Failed to create file record: {str(e)}")

@router.post("/upload-multiple")
async def upload_multiple_files(
    files: List[UploadFile] = File(...),
    entity_type: str = Form(...),
    entity_id: str = Form(...),
    uploaded_by: Optional[str] = Form(None)
):
    """Upload multiple files for a single entity"""
    
    if len(files) > 20:
        raise HTTPException(status_code=400, detail="Maximum 20 files per upload")
    
    results = []
    errors = []
    
    for file in files:
        try:
            result = await upload_file(
                file=file,
                entity_type=entity_type,
                entity_id=entity_id,
                uploaded_by=uploaded_by
            )
            results.append(result)
        except Exception as e:
            errors.append({
                "filename": file.filename,
                "error": str(e)
            })
    
    return {
        "success": len(errors) == 0,
        "uploaded": len(results),
        "failed": len(errors),
        "files": results,
        "errors": errors if errors else None
    }

@router.get("/download/{file_id}")
async def download_file(file_id: str):
    """Download a file by its ID"""
    
    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        cur.execute("""
            SELECT file_path, original_filename, mime_type
            FROM workspace.file_attachments
            WHERE file_id = %s
        """, (file_id,))
        
        result = cur.fetchone()
        cur.close()
        conn.close()
        
        if not result:
            raise HTTPException(status_code=404, detail="File not found")
        
        file_path = Path(result['file_path'])
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="File no longer exists on disk")
        
        return FileResponse(
            path=file_path,
            filename=result['original_filename'],
            media_type=result['mime_type']
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/list/{entity_type}/{entity_id}")
async def list_entity_files(entity_type: str, entity_id: str):
    """List all files attached to an entity"""
    
    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        cur.execute("""
            SELECT file_id, original_filename, file_size, file_type, 
                   mime_type, uploaded_by, uploaded_at, metadata
            FROM workspace.file_attachments
            WHERE entity_type = %s AND entity_id = %s
            ORDER BY uploaded_at DESC
        """, (entity_type, entity_id))
        
        files = cur.fetchall()
        cur.close()
        conn.close()
        
        return {
            "entity_type": entity_type,
            "entity_id": entity_id,
            "file_count": len(files),
            "files": [
                {
                    **dict(f),
                    "download_url": f"/api/v1/files/download/{f['file_id']}"
                }
                for f in files
            ]
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{file_id}")
async def delete_file(file_id: str):
    """Delete a file by its ID"""
    
    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        # Get file path before deletion
        cur.execute("""
            SELECT file_path FROM workspace.file_attachments
            WHERE file_id = %s
        """, (file_id,))
        
        result = cur.fetchone()
        if not result:
            raise HTTPException(status_code=404, detail="File not found")
        
        file_path = Path(result['file_path'])
        
        # Delete from database
        cur.execute("""
            DELETE FROM workspace.file_attachments
            WHERE file_id = %s
        """, (file_id,))
        
        conn.commit()
        cur.close()
        conn.close()
        
        # Delete physical file
        if file_path.exists():
            file_path.unlink()
        
        return {"success": True, "message": "File deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/storage-stats")
async def get_storage_stats():
    """Get storage statistics"""
    
    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        cur.execute("""
            SELECT 
                entity_type,
                COUNT(*) as file_count,
                SUM(file_size) as total_size,
                file_type
            FROM workspace.file_attachments
            GROUP BY entity_type, file_type
            ORDER BY entity_type, file_type
        """)
        
        stats = cur.fetchall()
        cur.close()
        conn.close()
        
        # Calculate disk usage
        total_disk_usage = sum(
            sum(f.stat().st_size for f in subdir.rglob('*') if f.is_file())
            for subdir in UPLOAD_BASE_DIR.iterdir() if subdir.is_dir()
        )
        
        return {
            "by_entity": [dict(s) for s in stats],
            "total_disk_usage_bytes": total_disk_usage,
            "total_disk_usage_mb": round(total_disk_usage / (1024 * 1024), 2),
            "storage_path": str(UPLOAD_BASE_DIR)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
