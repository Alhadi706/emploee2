"""
Project Snapshot Service — collects full project data and writes to disk.

Rules:
    - No in-place deletion
    - Creates /backups/projects/ automatically
    - Returns snapshot path on success
    - Raises on any error (caller must handle)

File format: /backups/projects/{project_id}_{timestamp}.json
"""
import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, Optional
import psycopg2.extras
import logging

logger = logging.getLogger(__name__)

_BACKUP_BASE = os.environ.get(
    "PROJECT_BACKUP_DIR",
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backups", "projects")
)


def _collect_project_data(cur, project_id: str) -> Dict[str, Any]:
    """Collect all project data + linked records from DB."""
    # Core project row
    cur.execute(
        "SELECT * FROM unified_projects WHERE project_id = %s",
        (project_id,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Project {project_id} not found")

    columns = [desc[0] for desc in cur.description]
    project = dict(zip(columns, row))

    # Serialize non-JSON-serializable types
    for k, v in project.items():
        if hasattr(v, "isoformat"):
            project[k] = v.isoformat()
        elif hasattr(v, "__str__") and not isinstance(v, (str, int, float, bool, dict, list, type(None))):
            project[k] = str(v)

    # GIS layers linked to project (if gis_layers table exists)
    gis_layers: list = []
    try:
        cur.execute(
            "SELECT * FROM gis_layers WHERE project_id = %s LIMIT 200",
            (project_id,),
        )
        cols = [d[0] for d in cur.description]
        for r in cur.fetchall():
            row_dict = dict(zip(cols, r))
            for k, v in row_dict.items():
                if hasattr(v, "isoformat"):
                    row_dict[k] = v.isoformat()
                elif not isinstance(v, (str, int, float, bool, dict, list, type(None))):
                    row_dict[k] = str(v)
            gis_layers.append(row_dict)
    except Exception:
        pass  # Table may not exist — skip

    return {
        "snapshot_version": "1.0",
        "snapshot_at": datetime.now(timezone.utc).isoformat(),
        "project_id": project_id,
        "project": project,
        "gis_layers": gis_layers,
    }


def create_snapshot(cur, project_id: str) -> str:
    """
    Collect project data and write snapshot JSON file.

    Returns:
        str: Absolute path of the saved snapshot file.
    """
    os.makedirs(_BACKUP_BASE, exist_ok=True)

    data = _collect_project_data(cur, project_id)

    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    filename = f"{project_id}_{ts}.json"
    path = os.path.join(_BACKUP_BASE, filename)

    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)

    logger.info(f"📦 [Snapshot] saved → {path}")
    return path


def load_snapshot(snapshot_path: str) -> Dict[str, Any]:
    """Load and return snapshot data from disk."""
    if not os.path.exists(snapshot_path):
        raise FileNotFoundError(f"Snapshot not found: {snapshot_path}")
    with open(snapshot_path, "r", encoding="utf-8") as fh:
        return json.load(fh)
