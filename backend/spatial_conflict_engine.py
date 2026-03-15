"""
============================================================================
Spatial Conflict Intelligence Engine
============================================================================
Description: Detects conflicts between projects, infrastructure assets, 
and environmental risk zones using PostGIS spatial operations

Author: Digital Employees System
Date: March 5, 2026

Conflict Types Detected:
- Project vs Project overlap
- Project vs Asset intersection
- Project vs Environmental anomaly zone
- Project vs Historical excavation areas

PostGIS Operations Used:
- ST_Intersects: Detect geometry intersections
- ST_Overlaps: Detect partial overlaps
- ST_DWithin: Detect proximity conflicts
- ST_Area: Calculate conflict area size
============================================================================
"""

import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from enum import Enum
import json

# Database connection
try:
    import db_pool
    POOL_AVAILABLE = True
except ImportError:
    POOL_AVAILABLE = False
    logging.warning("⚠️ Database pool not available")

# Early Warning Engine integration
try:
    from early_warning_engine import save_warning_to_database
    EARLY_WARNING_AVAILABLE = True
except ImportError:
    EARLY_WARNING_AVAILABLE = False
    logging.warning("⚠️ Early warning engine not available")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============================================================================
# Conflict Type Definitions
# ============================================================================

class ConflictType(str, Enum):
    """Spatial conflict categories"""
    PROJECT_PROJECT_OVERLAP = "PROJECT_PROJECT_OVERLAP"
    PROJECT_ASSET_INTERSECTION = "PROJECT_ASSET_INTERSECTION"
    PROJECT_ANOMALY_ZONE = "PROJECT_ANOMALY_ZONE"
    PROJECT_EXCAVATION_CONFLICT = "PROJECT_EXCAVATION_CONFLICT"
    PROJECT_PROXIMITY_RISK = "PROJECT_PROXIMITY_RISK"


class ConflictSeverity(str, Enum):
    """Conflict severity levels"""
    CRITICAL = "CRITICAL"  # Immediate conflict requiring resolution
    HIGH = "HIGH"  # Significant conflict requiring attention
    MODERATE = "MODERATE"  # Minor conflict requiring monitoring
    LOW = "LOW"  # Informational conflict


# ============================================================================
# Main Conflict Detection Function
# ============================================================================

async def detect_project_conflicts(
    project_id: str,
    proximity_threshold_meters: float = 50.0
) -> List[Dict[str, Any]]:
    """
    Detect all spatial conflicts for a given project.
    
    Args:
        project_id: UUID of the project to analyze
        proximity_threshold_meters: Distance threshold for proximity conflicts (default: 50m)
    
    Returns:
        List of detected conflicts with details
    
    Example:
        conflicts = await detect_project_conflicts('0e072ff9-9746-4fd6-9a6c-9ae1a2427011')
    """
    if not POOL_AVAILABLE:
        logger.error("Database pool not available")
        return []
    
    logger.info(f"🔍 Detecting spatial conflicts for project: {project_id}")
    
    all_conflicts = []
    
    # 1. Detect project-project overlaps
    project_conflicts = await detect_project_project_overlaps(project_id)
    all_conflicts.extend(project_conflicts)
    
    # 2. Detect project-asset intersections
    asset_conflicts = await detect_project_asset_intersections(project_id)
    all_conflicts.extend(asset_conflicts)
    
    # 3. Detect project-anomaly zone conflicts
    anomaly_conflicts = await detect_project_anomaly_conflicts(project_id)
    all_conflicts.extend(anomaly_conflicts)
    
    # 4. Detect project-excavation conflicts
    excavation_conflicts = await detect_project_excavation_conflicts(project_id)
    all_conflicts.extend(excavation_conflicts)
    
    # 5. Detect proximity risks
    proximity_conflicts = await detect_proximity_risks(project_id, proximity_threshold_meters)
    all_conflicts.extend(proximity_conflicts)
    
    # Save conflicts to database
    for conflict in all_conflicts:
        await save_conflict_to_database(conflict)
    
    # Generate early warning alerts for severe conflicts
    await generate_conflict_alerts(project_id, all_conflicts)
    
    logger.info(f"✅ Detected {len(all_conflicts)} conflicts for project {project_id}")
    
    return all_conflicts


# ============================================================================
# Conflict Detection Functions
# ============================================================================

async def detect_project_project_overlaps(project_id: str) -> List[Dict[str, Any]]:
    """
    Detect overlaps between this project and other projects.
    
    Uses ST_Overlaps to find partial geometry overlaps.
    """
    if not POOL_AVAILABLE:
        return []
    
    try:
        conflicts = await db_pool.fetch("""
            SELECT 
                p2.id as conflicting_project_id,
                p2.name as conflicting_project_name,
                ST_Area(ST_Intersection(p1.geometry, p2.geometry)) as overlap_area,
                ST_AsGeoJSON(ST_Intersection(p1.geometry, p2.geometry)) as conflict_geometry
            FROM projects p1
            CROSS JOIN projects p2
            WHERE p1.id = $1
            AND p2.id != p1.id
            AND ST_Overlaps(p1.geometry, p2.geometry)
        """, project_id)
        
        return [
            {
                'project_id': project_id,
                'conflicting_object_id': str(row['conflicting_project_id']),
                'conflicting_object_name': row['conflicting_project_name'],
                'conflict_type': ConflictType.PROJECT_PROJECT_OVERLAP.value,
                'severity': determine_overlap_severity(float(row['overlap_area'])),
                'description': f"Project overlaps with '{row['conflicting_project_name']}' (area: {row['overlap_area']:.2f} sq meters)",
                'geometry': json.loads(row['conflict_geometry']) if row['conflict_geometry'] else None,
                'metadata': {
                    'overlap_area': float(row['overlap_area'])
                }
            }
            for row in conflicts
        ]
    
    except Exception as e:
        logger.error(f"❌ Error detecting project-project overlaps: {e}")
        return []


async def detect_project_asset_intersections(project_id: str) -> List[Dict[str, Any]]:
    """
    Detect intersections between project and existing infrastructure assets.
    
    Uses ST_Intersects to find where project geometry crosses assets.
    """
    if not POOL_AVAILABLE:
        return []
    
    try:
        # Check if assets table exists and has geometry
        conflicts = await db_pool.fetch("""
            SELECT 
                a.id as asset_id,
                a.asset_type,
                a.name as asset_name,
                ST_AsGeoJSON(ST_Intersection(p.geometry, a.geometry)) as conflict_geometry,
                ST_Length(ST_Intersection(p.geometry, a.geometry)) as intersection_length
            FROM projects p
            CROSS JOIN LATERAL (
                SELECT * FROM (
                    SELECT id, 'road' as asset_type, name, geometry
                    FROM roads WHERE geometry IS NOT NULL
                    UNION ALL
                    SELECT id, 'pipeline' as asset_type, name, geometry
                    FROM pipelines WHERE geometry IS NOT NULL
                    UNION ALL
                    SELECT id, 'bridge' as asset_type, name, geometry
                    FROM bridges WHERE geometry IS NOT NULL
                ) assets
            ) a
            WHERE p.id = $1
            AND ST_Intersects(p.geometry, a.geometry)
        """, project_id)
        
        return [
            {
                'project_id': project_id,
                'conflicting_object_id': str(row['asset_id']),
                'conflicting_object_name': row['asset_name'] or f"{row['asset_type']} asset",
                'conflict_type': ConflictType.PROJECT_ASSET_INTERSECTION.value,
                'severity': ConflictSeverity.HIGH.value,  # Asset intersections always high priority
                'description': f"Project intersects with {row['asset_type']}: {row['asset_name'] or row['asset_id']}",
                'geometry': json.loads(row['conflict_geometry']) if row['conflict_geometry'] else None,
                'metadata': {
                    'asset_type': row['asset_type'],
                    'intersection_length': float(row['intersection_length'] or 0)
                }
            }
            for row in conflicts
        ]
    
    except Exception as e:
        logger.warning(f"⚠️ Asset tables may not exist or lack geometry: {e}")
        return []


async def detect_project_anomaly_conflicts(project_id: str) -> List[Dict[str, Any]]:
    """
    Detect conflicts between project and environmental anomaly zones.
    
    Uses ST_Intersects to find where project overlaps with detected anomalies.
    """
    if not POOL_AVAILABLE:
        return []
    
    try:
        conflicts = await db_pool.fetch("""
            SELECT 
                sa.id as anomaly_id,
                sa.anomaly_type,
                sa.severity,
                sa.confidence,
                sa.description,
                ST_AsGeoJSON(ST_Intersection(p.geometry, sa.geometry)) as conflict_geometry,
                ST_Area(ST_Intersection(p.geometry, sa.geometry)) as conflict_area
            FROM projects p
            JOIN spatial_anomalies sa ON ST_Intersects(p.geometry, sa.geometry)
            WHERE p.id = $1
            AND sa.geometry IS NOT NULL
        """, project_id)
        
        return [
            {
                'project_id': project_id,
                'conflicting_object_id': str(row['anomaly_id']),
                'conflicting_object_name': f"{row['anomaly_type']} anomaly",
                'conflict_type': ConflictType.PROJECT_ANOMALY_ZONE.value,
                'severity': map_anomaly_severity_to_conflict(row['severity']),
                'description': f"Project intersects with {row['severity']} {row['anomaly_type']}: {row['description'] or 'No description'}",
                'geometry': json.loads(row['conflict_geometry']) if row['conflict_geometry'] else None,
                'metadata': {
                    'anomaly_type': row['anomaly_type'],
                    'anomaly_severity': row['severity'],
                    'confidence': float(row['confidence']),
                    'conflict_area': float(row['conflict_area'] or 0)
                }
            }
            for row in conflicts
        ]
    
    except Exception as e:
        logger.error(f"❌ Error detecting project-anomaly conflicts: {e}")
        return []


async def detect_project_excavation_conflicts(project_id: str) -> List[Dict[str, Any]]:
    """
    Detect conflicts with historical excavation areas.
    
    Uses ST_Intersects to find where project overlaps with past excavation zones.
    """
    if not POOL_AVAILABLE:
        return []
    
    try:
        # Check if excavation history table exists
        conflicts = await db_pool.fetch("""
            SELECT 
                ex.id as excavation_id,
                ex.excavation_type,
                ex.excavation_date,
                ex.depth_meters,
                ST_AsGeoJSON(ST_Intersection(p.geometry, ex.geometry)) as conflict_geometry
            FROM projects p
            JOIN excavation_history ex ON ST_Intersects(p.geometry, ex.geometry)
            WHERE p.id = $1
            AND ex.geometry IS NOT NULL
        """, project_id)
        
        return [
            {
                'project_id': project_id,
                'conflicting_object_id': str(row['excavation_id']),
                'conflicting_object_name': f"{row['excavation_type']} excavation",
                'conflict_type': ConflictType.PROJECT_EXCAVATION_CONFLICT.value,
                'severity': ConflictSeverity.MODERATE.value,
                'description': f"Project overlaps with historical {row['excavation_type']} excavation from {row['excavation_date']}",
                'geometry': json.loads(row['conflict_geometry']) if row['conflict_geometry'] else None,
                'metadata': {
                    'excavation_type': row['excavation_type'],
                    'excavation_date': row['excavation_date'].isoformat() if row['excavation_date'] else None,
                    'depth_meters': float(row['depth_meters'] or 0)
                }
            }
            for row in conflicts
        ]
    
    except Exception as e:
        logger.warning(f"⚠️ Excavation history table may not exist: {e}")
        return []


async def detect_proximity_risks(
    project_id: str,
    threshold_meters: float = 50.0
) -> List[Dict[str, Any]]:
    """
    Detect proximity risks using ST_DWithin.
    
    Finds objects within threshold distance that may pose risks.
    """
    if not POOL_AVAILABLE:
        return []
    
    try:
        # Find nearby high-risk anomalies
        conflicts = await db_pool.fetch("""
            SELECT 
                sa.id as anomaly_id,
                sa.anomaly_type,
                sa.severity,
                ST_Distance(p.geometry, sa.geometry) as distance_meters,
                ST_AsGeoJSON(sa.geometry) as anomaly_geometry
            FROM projects p
            CROSS JOIN spatial_anomalies sa
            WHERE p.id = $1
            AND sa.severity IN ('HIGH', 'CRITICAL')
            AND ST_DWithin(p.geometry, sa.geometry, $2)
            AND NOT ST_Intersects(p.geometry, sa.geometry)  -- Exclude direct intersections
        """, project_id, threshold_meters)
        
        return [
            {
                'project_id': project_id,
                'conflicting_object_id': str(row['anomaly_id']),
                'conflicting_object_name': f"Nearby {row['anomaly_type']}",
                'conflict_type': ConflictType.PROJECT_PROXIMITY_RISK.value,
                'severity': ConflictSeverity.LOW.value if row['severity'] == 'MODERATE' else ConflictSeverity.MODERATE.value,
                'description': f"Project is {row['distance_meters']:.1f}m from {row['severity']} {row['anomaly_type']}",
                'geometry': json.loads(row['anomaly_geometry']) if row['anomaly_geometry'] else None,
                'metadata': {
                    'distance_meters': float(row['distance_meters']),
                    'anomaly_type': row['anomaly_type'],
                    'anomaly_severity': row['severity']
                }
            }
            for row in conflicts
        ]
    
    except Exception as e:
        logger.error(f"❌ Error detecting proximity risks: {e}")
        return []


# ============================================================================
# Conflict Persistence
# ============================================================================

async def save_conflict_to_database(conflict: Dict[str, Any]) -> Optional[str]:
    """
    Save a detected conflict to the spatial_conflicts table.
    
    Args:
        conflict: Conflict data dictionary
    
    Returns:
        Conflict ID if saved successfully, None otherwise
    """
    if not POOL_AVAILABLE:
        return None
    
    try:
        # Convert geometry dict to WKT for PostGIS
        geometry_wkt = None
        if conflict.get('geometry'):
            geometry_wkt = f"SRID=4326;{json.dumps(conflict['geometry'])}"
        
        conflict_id = await db_pool.fetchval("""
            INSERT INTO spatial_conflicts (
                project_id,
                conflicting_object_id,
                conflict_type,
                severity,
                description,
                geometry,
                metadata,
                created_at
            ) VALUES ($1, $2, $3, $4, $5, ST_GeomFromGeoJSON($6), $7, NOW())
            ON CONFLICT (project_id, conflicting_object_id, conflict_type) 
            DO UPDATE SET
                severity = EXCLUDED.severity,
                description = EXCLUDED.description,
                metadata = EXCLUDED.metadata,
                created_at = NOW()
            RETURNING conflict_id
        """,
            conflict['project_id'],
            conflict['conflicting_object_id'],
            conflict['conflict_type'],
            conflict['severity'],
            conflict['description'],
            json.dumps(conflict['geometry']) if conflict.get('geometry') else None,
            json.dumps(conflict.get('metadata', {}))
        )
        
        return str(conflict_id)
    
    except Exception as e:
        logger.error(f"❌ Error saving conflict to database: {e}")
        return None


async def get_project_conflicts(
    project_id: str,
    severity_filter: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Retrieve all stored conflicts for a project.
    
    Args:
        project_id: UUID of the project
        severity_filter: Optional severity level to filter by
    
    Returns:
        List of conflicts
    """
    if not POOL_AVAILABLE:
        return []
    
    try:
        query = """
            SELECT 
                conflict_id,
                project_id,
                conflicting_object_id,
                conflict_type,
                severity,
                description,
                ST_AsGeoJSON(geometry) as geometry,
                metadata,
                created_at
            FROM spatial_conflicts
            WHERE project_id = $1
        """
        
        params = [project_id]
        
        if severity_filter:
            query += " AND severity = $2"
            params.append(severity_filter.upper())
        
        query += " ORDER BY severity DESC, created_at DESC"
        
        conflicts = await db_pool.fetch(query, *params)
        
        return [
            {
                'conflict_id': str(row['conflict_id']),
                'project_id': str(row['project_id']),
                'conflicting_object_id': str(row['conflicting_object_id']),
                'conflict_type': row['conflict_type'],
                'severity': row['severity'],
                'description': row['description'],
                'geometry': json.loads(row['geometry']) if row['geometry'] else None,
                'metadata': row['metadata'],
                'created_at': row['created_at'].isoformat()
            }
            for row in conflicts
        ]
    
    except Exception as e:
        logger.error(f"❌ Error retrieving project conflicts: {e}")
        return []


# ============================================================================
# Early Warning Integration
# ============================================================================

async def generate_conflict_alerts(
    project_id: str,
    conflicts: List[Dict[str, Any]]
) -> None:
    """
    Generate early warning alerts for severe spatial conflicts.
    
    Args:
        project_id: UUID of the project
        conflicts: List of detected conflicts
    """
    if not EARLY_WARNING_AVAILABLE:
        logger.warning("Early warning engine not available - skipping alert generation")
        return
    
    # Filter for severe conflicts
    severe_conflicts = [
        c for c in conflicts
        if c['severity'] in [ConflictSeverity.CRITICAL.value, ConflictSeverity.HIGH.value]
    ]
    
    if not severe_conflicts:
        return
    
    # Group conflicts by type
    conflict_summary = {}
    for conflict in severe_conflicts:
        ctype = conflict['conflict_type']
        if ctype not in conflict_summary:
            conflict_summary[ctype] = []
        conflict_summary[ctype].append(conflict)
    
    # Generate alerts for each conflict type
    for conflict_type, type_conflicts in conflict_summary.items():
        try:
            # Determine overall severity
            has_critical = any(c['severity'] == ConflictSeverity.CRITICAL.value for c in type_conflicts)
            alert_severity = 'CRITICAL' if has_critical else 'HIGH'
            
            # Create warning
            warning_data = {
                'project_id': project_id,
                'warning_type': f'SPATIAL_CONFLICT_{conflict_type}',
                'severity': alert_severity,
                'confidence_score': 0.95,  # High confidence for spatial conflicts
                'estimated_time_to_impact': '0 days',  # Conflicts are immediate
                'description': f"Detected {len(type_conflicts)} {conflict_type} conflict(s)",
                'recommended_action': {
                    'action': 'REVIEW_SPATIAL_CONFLICTS',
                    'priority': 'IMMEDIATE' if has_critical else 'HIGH',
                    'description': f"Review and resolve {conflict_type} conflicts before proceeding"
                },
                'metadata': {
                    'conflict_count': len(type_conflicts),
                    'conflict_ids': [c.get('conflict_id', 'unknown') for c in type_conflicts]
                }
            }
            
            # Save to early warning system
            await save_warning_to_database(warning_data)
            logger.info(f"✅ Generated early warning alert for {conflict_type}")
        
        except Exception as e:
            logger.error(f"❌ Error generating conflict alert: {e}")


# ============================================================================
# Helper Functions
# ============================================================================

def determine_overlap_severity(overlap_area: float) -> str:
    """Determine conflict severity based on overlap area."""
    if overlap_area >= 10000:  # >= 10,000 sq meters
        return ConflictSeverity.CRITICAL.value
    elif overlap_area >= 1000:  # >= 1,000 sq meters
        return ConflictSeverity.HIGH.value
    elif overlap_area >= 100:  # >= 100 sq meters
        return ConflictSeverity.MODERATE.value
    else:
        return ConflictSeverity.LOW.value


def map_anomaly_severity_to_conflict(anomaly_severity: str) -> str:
    """Map anomaly severity to conflict severity."""
    severity_map = {
        'CRITICAL': ConflictSeverity.CRITICAL.value,
        'HIGH': ConflictSeverity.HIGH.value,
        'MODERATE': ConflictSeverity.MODERATE.value,
        'LOW': ConflictSeverity.LOW.value
    }
    return severity_map.get(anomaly_severity, ConflictSeverity.MODERATE.value)


# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'detect_project_conflicts',
    'get_project_conflicts',
    'ConflictType',
    'ConflictSeverity',
]
