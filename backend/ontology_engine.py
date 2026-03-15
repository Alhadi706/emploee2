"""
INFRASTRUCTURE ONTOLOGY ENGINE
==============================
Defines relationships between infrastructure entities and enables
system-wide reasoning about dependencies, impacts, and service connections.

Author: Digital Infrastructure Intelligence Platform
Created: March 5, 2026
"""

from typing import List, Dict, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum
from datetime import datetime, timedelta
import asyncpg
import json
from shapely import wkt
from shapely.geometry import Point, LineString, Polygon, shape
import numpy as np

# ============================================================
# ENUMS
# ============================================================

class EntityType(str, Enum):
    """Core infrastructure entity types"""
    CITY = "city"
    DISTRICT = "district"
    ROAD = "road"
    BRIDGE = "bridge"
    TUNNEL = "tunnel"
    PIPELINE = "pipeline"
    POWER_LINE = "power_line"
    BUILDING = "building"
    SCHOOL = "school"
    HOSPITAL = "hospital"
    MOSQUE = "mosque"
    PARK = "park"
    STADIUM = "stadium"
    INFRASTRUCTURE_PROJECT = "infrastructure_project"
    WATER_TREATMENT = "water_treatment"
    SEWAGE_TREATMENT = "sewage_treatment"
    POWER_STATION = "power_station"
    PUMPING_STATION = "pumping_station"
    ENVIRONMENTAL_ZONE = "environmental_zone"
    FLOOD_ZONE = "flood_zone"
    INDUSTRIAL_ZONE = "industrial_zone"

class RelationshipType(str, Enum):
    """Types of relationships between entities"""
    LOCATED_IN = "located_in"
    CONTAINS = "contains"
    SERVES = "serves"
    SERVED_BY = "served_by"
    DEPENDS_ON = "depends_on"
    SUPPORTS = "supports"
    CONNECTED_TO = "connected_to"
    INTERSECTS = "intersects"
    ADJACENT_TO = "adjacent_to"
    AFFECTS = "affects"
    AFFECTED_BY = "affected_by"
    PART_OF = "part_of"
    COMPOSED_OF = "composed_of"
    REPLACES = "replaces"
    REPLACED_BY = "replaced_by"
    SUPPLIES = "supplies"
    SUPPLIED_BY = "supplied_by"

class EntityStatus(str, Enum):
    """Operational status of entity"""
    ACTIVE = "active"
    UNDER_CONSTRUCTION = "under_construction"
    PLANNED = "planned"
    DECOMMISSIONED = "decommissioned"
    MAINTENANCE = "maintenance"

class Criticality(str, Enum):
    """Criticality level of infrastructure"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

# ============================================================
# DATA CLASSES
# ============================================================

@dataclass
class InfrastructureEntity:
    """Represents a single infrastructure entity"""
    entity_id: str
    tenant_id: str
    entity_type: EntityType
    name: str
    code: Optional[str] = None
    geometry: Optional[Any] = None  # Shapely geometry object
    centroid: Optional[Tuple[float, float]] = None
    description: Optional[str] = None
    metadata: Dict[str, Any] = None
    status: EntityStatus = EntityStatus.ACTIVE
    parent_entity_id: Optional[str] = None
    importance_score: float = 0.5
    criticality: Criticality = Criticality.MEDIUM
    constructed_date: Optional[datetime] = None
    created_at: Optional[datetime] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}

@dataclass
class EntityRelationship:
    """Represents a relationship between two entities"""
    relationship_id: str
    tenant_id: str
    source_entity_id: str
    target_entity_id: str
    relationship_type: RelationshipType
    confidence: float = 1.0
    strength: float = 0.5
    is_inferred: bool = False
    properties: Dict[str, Any] = None
    notes: Optional[str] = None
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    created_at: Optional[datetime] = None
    
    def __post_init__(self):
        if self.properties is None:
            self.properties = {}

@dataclass
class ImpactAnalysisResult:
    """Results of impact analysis"""
    entity_id: str
    entity_name: str
    analysis_type: str
    affected_entities: List[Dict[str, Any]]
    impact_score: float
    affected_population: int
    affected_area_sqm: float
    analysis_depth: int
    critical_entities: List[str]
    recommendations: List[str]
    analysis_timestamp: datetime

@dataclass
class DependencyGraph:
    """Dependency graph structure"""
    root_entity_id: str
    root_entity_name: str
    dependencies: List[Dict[str, Any]]
    max_depth: int
    total_dependencies: int
    critical_dependencies: int

# ============================================================
# ENTITY MANAGEMENT
# ============================================================

async def create_entity(
    db_pool,
    tenant_id: str,
    entity_type: EntityType,
    name: str,
    geometry: Optional[Any] = None,
    description: Optional[str] = None,
    metadata: Optional[Dict] = None,
    code: Optional[str] = None,
    parent_entity_id: Optional[str] = None,
    criticality: Criticality = Criticality.MEDIUM,
    status: EntityStatus = EntityStatus.ACTIVE
) -> str:
    """
    Create a new infrastructure entity.
    
    Returns:
        entity_id: UUID of created entity
    """
    async with db_pool.acquire() as conn:
        # Convert geometry to WKT if provided
        geometry_wkt = None
        centroid_wkt = None
        if geometry:
            if hasattr(geometry, 'wkt'):
                geometry_wkt = geometry.wkt
                centroid_wkt = f"POINT({geometry.centroid.x} {geometry.centroid.y})"
            else:
                geometry_wkt = str(geometry)
        
        entity_id = await conn.fetchval("""
            INSERT INTO infrastructure_entities (
                tenant_id, entity_type, name, code, geometry, centroid,
                description, metadata, status, parent_entity_id,
                criticality
            ) VALUES ($1, $2, $3, $4, ST_GeomFromText($5, 4326), ST_GeomFromText($6, 4326),
                      $7, $8, $9, $10, $11)
            RETURNING entity_id
        """,
            tenant_id, entity_type.value, name, code, geometry_wkt, centroid_wkt,
            description, json.dumps(metadata or {}), status.value, parent_entity_id,
            criticality.value
        )
        
        return str(entity_id)


async def get_entity(db_pool, tenant_id: str, entity_id: str) -> Optional[InfrastructureEntity]:
    """Get entity by ID"""
    async with db_pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT 
                entity_id, tenant_id, entity_type, name, code,
                ST_AsText(geometry) as geometry_wkt,
                ST_X(centroid) as lon, ST_Y(centroid) as lat,
                description, metadata, status, parent_entity_id,
                importance_score, criticality, constructed_date, created_at
            FROM infrastructure_entities
            WHERE tenant_id = $1 AND entity_id = $2
        """, tenant_id, entity_id)
        
        if not row:
            return None
        
        # Parse geometry
        geometry = None
        if row['geometry_wkt']:
            geometry = wkt.loads(row['geometry_wkt'])
        
        centroid = None
        if row['lon'] and row['lat']:
            centroid = (row['lon'], row['lat'])
        
        return InfrastructureEntity(
            entity_id=str(row['entity_id']),
            tenant_id=str(row['tenant_id']),
            entity_type=EntityType(row['entity_type']),
            name=row['name'],
            code=row['code'],
            geometry=geometry,
            centroid=centroid,
            description=row['description'],
            metadata=row['metadata'],
            status=EntityStatus(row['status']),
            parent_entity_id=str(row['parent_entity_id']) if row['parent_entity_id'] else None,
            importance_score=float(row['importance_score']),
            criticality=Criticality(row['criticality']),
            constructed_date=row['constructed_date'],
            created_at=row['created_at']
        )


async def list_entities(
    db_pool,
    tenant_id: str,
    entity_type: Optional[EntityType] = None,
    status: Optional[EntityStatus] = None,
    parent_id: Optional[str] = None,
    limit: int = 100,
    offset: int = 0
) -> List[InfrastructureEntity]:
    """List entities with filters"""
    async with db_pool.acquire() as conn:
        conditions = ["tenant_id = $1"]
        params = [tenant_id]
        param_count = 2
        
        if entity_type:
            conditions.append(f"entity_type = ${param_count}")
            params.append(entity_type.value)
            param_count += 1
        
        if status:
            conditions.append(f"status = ${param_count}")
            params.append(status.value)
            param_count += 1
        
        if parent_id:
            conditions.append(f"parent_entity_id = ${param_count}")
            params.append(parent_id)
            param_count += 1
        
        where_clause = " AND ".join(conditions)
        params.extend([limit, offset])
        
        rows = await conn.fetch(f"""
            SELECT 
                entity_id, tenant_id, entity_type, name, code,
                ST_AsText(geometry) as geometry_wkt,
                ST_X(centroid) as lon, ST_Y(centroid) as lat,
                description, metadata, status, parent_entity_id,
                importance_score, criticality, created_at
            FROM infrastructure_entities
            WHERE {where_clause}
            ORDER BY importance_score DESC, name
            LIMIT ${param_count} OFFSET ${param_count + 1}
        """, *params)
        
        entities = []
        for row in rows:
            geometry = None
            if row['geometry_wkt']:
                geometry = wkt.loads(row['geometry_wkt'])
            
            centroid = None
            if row['lon'] and row['lat']:
                centroid = (row['lon'], row['lat'])
            
            entities.append(InfrastructureEntity(
                entity_id=str(row['entity_id']),
                tenant_id=str(row['tenant_id']),
                entity_type=EntityType(row['entity_type']),
                name=row['name'],
                code=row['code'],
                geometry=geometry,
                centroid=centroid,
                description=row['description'],
                metadata=row['metadata'],
                status=EntityStatus(row['status']),
                parent_entity_id=str(row['parent_entity_id']) if row['parent_entity_id'] else None,
                importance_score=float(row['importance_score']),
                criticality=Criticality(row['criticality']),
                created_at=row['created_at']
            ))
        
        return entities

# ============================================================
# RELATIONSHIP MANAGEMENT
# ============================================================

async def create_relationship(
    db_pool,
    tenant_id: str,
    source_entity_id: str,
    target_entity_id: str,
    relationship_type: RelationshipType,
    confidence: float = 1.0,
    strength: float = 0.5,
    is_inferred: bool = False,
    properties: Optional[Dict] = None,
    notes: Optional[str] = None
) -> str:
    """
    Create a relationship between two entities.
    
    Returns:
        relationship_id: UUID of created relationship
    """
    async with db_pool.acquire() as conn:
        relationship_id = await conn.fetchval("""
            INSERT INTO entity_relationships (
                tenant_id, source_entity_id, target_entity_id,
                relationship_type, confidence, strength, is_inferred,
                properties, notes
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            RETURNING relationship_id
        """,
            tenant_id, source_entity_id, target_entity_id,
            relationship_type.value, confidence, strength, is_inferred,
            json.dumps(properties or {}), notes
        )
        
        return str(relationship_id)


async def get_entity_relationships(
    db_pool,
    tenant_id: str,
    entity_id: str,
    direction: str = "both"  # "outgoing", "incoming", "both"
) -> List[EntityRelationship]:
    """Get all relationships for an entity"""
    async with db_pool.acquire() as conn:
        if direction == "outgoing":
            condition = "source_entity_id = $2"
        elif direction == "incoming":
            condition = "target_entity_id = $2"
        else:
            condition = "(source_entity_id = $2 OR target_entity_id = $2)"
        
        rows = await conn.fetch(f"""
            SELECT 
                relationship_id, tenant_id, source_entity_id, target_entity_id,
                relationship_type, confidence, strength, is_inferred,
                properties, notes, valid_from, valid_until, created_at
            FROM entity_relationships
            WHERE tenant_id = $1 AND {condition}
            ORDER BY created_at DESC
        """, tenant_id, entity_id)
        
        relationships = []
        for row in rows:
            relationships.append(EntityRelationship(
                relationship_id=str(row['relationship_id']),
                tenant_id=str(row['tenant_id']),
                source_entity_id=str(row['source_entity_id']),
                target_entity_id=str(row['target_entity_id']),
                relationship_type=RelationshipType(row['relationship_type']),
                confidence=float(row['confidence']),
                strength=float(row['strength']),
                is_inferred=row['is_inferred'],
                properties=row['properties'],
                notes=row['notes'],
                valid_from=row['valid_from'],
                valid_until=row['valid_until'],
                created_at=row['created_at']
            ))
        
        return relationships

# ============================================================
# SPATIAL RELATIONSHIP DETECTION
# ============================================================

async def detect_spatial_relationships(
    db_pool,
    tenant_id: str,
    entity_id: str,
    auto_create: bool = False
) -> List[Dict[str, Any]]:
    """
    Detect spatial relationships between entities based on geometry.
    
    Uses PostGIS spatial functions to identify:
    - Contains/Located in
    - Intersects
    - Adjacent to
    - Near (within distance threshold)
    
    Returns:
        List of detected relationships with confidence scores
    """
    async with db_pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT * FROM detect_spatial_relationships($1, $2)
        """, tenant_id, entity_id)
        
        detected_relationships = []
        
        for row in rows:
            rel_data = {
                "related_entity_id": str(row['related_entity_id']),
                "relationship_type": row['relationship_type'],
                "confidence": float(row['confidence']),
                "is_inferred": True
            }
            detected_relationships.append(rel_data)
            
            # Auto-create relationship if requested
            if auto_create:
                try:
                    await create_relationship(
                        db_pool,
                        tenant_id,
                        entity_id,
                        str(row['related_entity_id']),
                        RelationshipType(row['relationship_type']),
                        confidence=float(row['confidence']),
                        is_inferred=True,
                        properties={"detection_method": "spatial_analysis"}
                    )
                except Exception as e:
                    print(f"⚠️ Failed to create relationship: {e}")
        
        return detected_relationships

# ============================================================
# DEPENDENCY ANALYSIS
# ============================================================

async def detect_infrastructure_dependencies(
    db_pool,
    tenant_id: str,
    entity_id: str,
    max_depth: int = 5
) -> DependencyGraph:
    """
    Detect all infrastructure dependencies for an entity.
    
    Uses recursive SQL to trace dependency chains.
    
    Returns:
        DependencyGraph with all dependencies mapped
    """
    async with db_pool.acquire() as conn:
        # Get root entity info
        entity = await get_entity(db_pool, tenant_id, entity_id)
        if not entity:
            raise ValueError(f"Entity {entity_id} not found")
        
        # Find all dependencies
        rows = await conn.fetch("""
            SELECT * FROM find_dependencies($1, $2)
        """, entity_id, max_depth)
        
        dependencies = []
        critical_count = 0
        
        for row in rows:
            dep = {
                "entity_id": str(row['entity_id']),
                "entity_name": row['entity_name'],
                "entity_type": row['entity_type'],
                "dependency_level": row['dependency_level'],
                "relationship_path": row['relationship_path']
            }
            dependencies.append(dep)
            
            # Check if critical
            entity_info = await get_entity(db_pool, tenant_id, str(row['entity_id']))
            if entity_info and entity_info.criticality in [Criticality.CRITICAL, Criticality.HIGH]:
                critical_count += 1
                dep["is_critical"] = True
        
        return DependencyGraph(
            root_entity_id=entity_id,
            root_entity_name=entity.name,
            dependencies=dependencies,
            max_depth=max_depth,
            total_dependencies=len(dependencies),
            critical_dependencies=critical_count
        )

# ============================================================
# IMPACT ANALYSIS
# ============================================================

async def analyze_project_impact(
    db_pool,
    tenant_id: str,
    project_entity_id: str,
    analysis_depth: int = 3
) -> ImpactAnalysisResult:
    """
    Analyze the impact of an infrastructure project on surrounding entities.
    
    Considers:
    - Spatial overlaps and proximity
    - Service disruptions
    - Dependency cascades
    - Population affected
    
    Returns:
        ImpactAnalysisResult with detailed impact assessment
    """
    async with db_pool.acquire() as conn:
        # Get project entity
        project = await get_entity(db_pool, tenant_id, project_entity_id)
        if not project:
            raise ValueError(f"Project entity {project_entity_id} not found")
        
        # Analyze cascading impact
        impact_rows = await conn.fetch("""
            SELECT * FROM analyze_cascading_impact($1, $2)
        """, project_entity_id, analysis_depth)
        
        affected_entities = []
        critical_entities = []
        total_population = 0
        
        for row in impact_rows:
            entity_data = {
                "entity_id": str(row['affected_entity_id']),
                "entity_name": row['affected_entity_name'],
                "entity_type": row['affected_entity_type'],
                "impact_level": row['impact_level'],
                "impact_path": row['impact_path'],
                "criticality": row['criticality']
            }
            affected_entities.append(entity_data)
            
            if row['criticality'] in ['critical', 'high']:
                critical_entities.append(str(row['affected_entity_id']))
            
            # Check for population_served in metadata
            entity = await get_entity(db_pool, tenant_id, str(row['affected_entity_id']))
            if entity and 'population_served' in entity.metadata:
                total_population += entity.metadata['population_served']
        
        # Calculate impact score (0-100)
        impact_score = calculate_impact_score(
            affected_count=len(affected_entities),
            critical_count=len(critical_entities),
            population=total_population,
            max_depth=analysis_depth
        )
        
        # Generate recommendations
        recommendations = generate_impact_recommendations(
            affected_entities,
            critical_entities,
            impact_score
        )
        
        # Calculate affected area
        affected_area = 0.0
        if project.geometry:
            # Buffer project geometry by 500m to estimate impact zone
            affected_area = project.geometry.buffer(0.005).area * 111320 * 111320  # Rough conversion to square meters
        
        # Cache results
        await cache_impact_analysis(
            db_pool,
            tenant_id,
            project_entity_id,
            "project_impact",
            [e["entity_id"] for e in affected_entities],
            impact_score,
            total_population,
            affected_area,
            analysis_depth
        )
        
        return ImpactAnalysisResult(
            entity_id=project_entity_id,
            entity_name=project.name,
            analysis_type="project_impact",
            affected_entities=affected_entities,
            impact_score=impact_score,
            affected_population=total_population,
            affected_area_sqm=affected_area,
            analysis_depth=analysis_depth,
            critical_entities=critical_entities,
            recommendations=recommendations,
            analysis_timestamp=datetime.utcnow()
        )


def calculate_impact_score(
    affected_count: int,
    critical_count: int,
    population: int,
    max_depth: int
) -> float:
    """
    Calculate overall impact score (0-100).
    
    Factors:
    - Number of affected entities
    - Number of critical entities
    - Population affected
    - Depth of impact cascade
    """
    # Normalize factors
    entity_score = min(affected_count / 50.0, 1.0) * 25  # Max 25 points
    critical_score = min(critical_count / 10.0, 1.0) * 35  # Max 35 points
    population_score = min(population / 100000.0, 1.0) * 30  # Max 30 points
    depth_score = min(max_depth / 5.0, 1.0) * 10  # Max 10 points
    
    total_score = entity_score + critical_score + population_score + depth_score
    
    return round(total_score, 2)


def generate_impact_recommendations(
    affected_entities: List[Dict],
    critical_entities: List[str],
    impact_score: float
) -> List[str]:
    """Generate recommendations based on impact analysis"""
    recommendations = []
    
    if impact_score > 80:
        recommendations.append("⚠️ HIGH IMPACT: Immediate stakeholder consultation required")
        recommendations.append("Develop comprehensive mitigation plan before proceeding")
    elif impact_score > 60:
        recommendations.append("🟡 SIGNIFICANT IMPACT: Detailed impact assessment recommended")
        recommendations.append("Schedule coordination meetings with affected departments")
    else:
        recommendations.append("✅ MODERATE IMPACT: Standard project procedures apply")
    
    if len(critical_entities) > 0:
        recommendations.append(f"🔴 {len(critical_entities)} critical infrastructure entities affected")
        recommendations.append("Implement redundancy plans and backup systems")
    
    if len(affected_entities) > 20:
        recommendations.append(f"📊 {len(affected_entities)} entities impacted - prioritize communication plan")
    
    # Entity type specific recommendations
    entity_types = {e["entity_type"] for e in affected_entities}
    if "hospital" in entity_types:
        recommendations.append("🏥 Healthcare facilities affected - ensure emergency access maintained")
    if "school" in entity_types:
        recommendations.append("🏫 Educational facilities affected - coordinate with academic calendar")
    if "pipeline" in entity_types or "power_line" in entity_types:
        recommendations.append("⚡ Utility infrastructure affected - notify service providers")
    
    return recommendations


async def trace_service_dependencies(
    db_pool,
    tenant_id: str,
    source_entity_id: str,
    target_entity_id: str
) -> Optional[Dict[str, Any]]:
    """
    Trace the service dependency path between two entities.
    
    Finds shortest path through service/supply relationships.
    
    Returns:
        Path information or None if no path exists
    """
    async with db_pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT * FROM trace_service_path($1, $2)
        """, source_entity_id, target_entity_id)
        
        if not row:
            return None
        
        return {
            "source_entity_id": source_entity_id,
            "target_entity_id": target_entity_id,
            "path_entities": row['path_entities'],
            "path_names": row['path_names'],
            "path_length": row['path_length'],
            "total_confidence": float(row['total_confidence']),
            "exists": True
        }

# ============================================================
# CACHING
# ============================================================

async def cache_impact_analysis(
    db_pool,
    tenant_id: str,
    entity_id: str,
    analysis_type: str,
    affected_entities: List[str],
    impact_score: float,
    affected_population: int,
    affected_area_sqm: float,
    analysis_depth: int
):
    """Cache impact analysis results for performance"""
    async with db_pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO impact_analysis_cache (
                tenant_id, entity_id, analysis_type, affected_entities,
                impact_score, affected_population, affected_area_sqm,
                analysis_depth
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
        """,
            tenant_id, entity_id, analysis_type, affected_entities,
            impact_score, affected_population, affected_area_sqm, analysis_depth
        )


async def get_cached_impact_analysis(
    db_pool,
    tenant_id: str,
    entity_id: str,
    analysis_type: str,
    max_age_hours: int = 24
) -> Optional[Dict[str, Any]]:
    """Retrieve cached impact analysis if still valid"""
    async with db_pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT 
                affected_entities, impact_score, affected_population,
                affected_area_sqm, analysis_depth, analyzed_at
            FROM impact_analysis_cache
            WHERE tenant_id = $1 
              AND entity_id = $2 
              AND analysis_type = $3
              AND analyzed_at > NOW() - INTERVAL '%s hours'
            ORDER BY analyzed_at DESC
            LIMIT 1
        """ % max_age_hours, tenant_id, entity_id, analysis_type)
        
        if not row:
            return None
        
        return {
            "affected_entities": row['affected_entities'],
            "impact_score": float(row['impact_score']),
            "affected_population": row['affected_population'],
            "affected_area_sqm": float(row['affected_area_sqm']),
            "analysis_depth": row['analysis_depth'],
            "analyzed_at": row['analyzed_at'],
            "from_cache": True
        }

# ============================================================
# USAGE EXAMPLE
# ============================================================

"""
Example usage:

# Create entities
city_id = await create_entity(
    db_pool, tenant_id, EntityType.CITY, "Riyadh",
    geometry=Polygon([...]), criticality=Criticality.CRITICAL
)

power_station_id = await create_entity(
    db_pool, tenant_id, EntityType.POWER_STATION, "Central Power Station",
    geometry=Point(46.7, 24.7), criticality=Criticality.CRITICAL,
    metadata={"capacity_mw": 2000, "population_served": 500000}
)

hospital_id = await create_entity(
    db_pool, tenant_id, EntityType.HOSPITAL, "King Fahd Hospital",
    geometry=Point(46.71, 24.71), criticality=Criticality.HIGH,
    metadata={"beds": 500, "emergency": True}
)

# Create relationships
await create_relationship(
    db_pool, tenant_id, hospital_id, power_station_id,
    RelationshipType.DEPENDS_ON, strength=0.9
)

await create_relationship(
    db_pool, tenant_id, power_station_id, hospital_id,
    RelationshipType.SERVES, strength=0.9
)

# Detect dependencies
dep_graph = await detect_infrastructure_dependencies(
    db_pool, tenant_id, hospital_id, max_depth=5
)
print(f"Hospital depends on {dep_graph.total_dependencies} entities")
print(f"Critical dependencies: {dep_graph.critical_dependencies}")

# Analyze project impact
project_id = await create_entity(
    db_pool, tenant_id, EntityType.INFRASTRUCTURE_PROJECT,
    "Power Grid Upgrade", geometry=Polygon([...])
)

impact = await analyze_project_impact(db_pool, tenant_id, project_id, analysis_depth=3)
print(f"Impact Score: {impact.impact_score}/100")
print(f"Affected Population: {impact.affected_population}")
print(f"Critical Entities: {len(impact.critical_entities)}")
print("Recommendations:")
for rec in impact.recommendations:
    print(f"  - {rec}")

# Trace service path
path = await trace_service_dependencies(
    db_pool, tenant_id, power_station_id, hospital_id
)
if path:
    print(f"Service path: {' -> '.join(path['path_names'])}")
    print(f"Confidence: {path['total_confidence']}")
"""
