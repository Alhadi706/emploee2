"""
INFRASTRUCTURE ONTOLOGY ROUTER
==============================
API endpoints for infrastructure entity management and reasoning.

Author: Digital Infrastructure Intelligence Platform
Created: March 5, 2026
"""

from fastapi import APIRouter, Depends, HTTPException, status, Request, Query
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

from ontology_engine import (
    EntityType, RelationshipType, EntityStatus, Criticality,
    InfrastructureEntity, EntityRelationship, ImpactAnalysisResult, DependencyGraph,
    create_entity, get_entity, list_entities,
    create_relationship, get_entity_relationships,
    detect_spatial_relationships,
    detect_infrastructure_dependencies,
    analyze_project_impact,
    trace_service_dependencies,
    get_cached_impact_analysis
)

from tenant_middleware import get_tenant_id, get_tenant_context

# ============================================================
# ROUTER SETUP
# ============================================================

router = APIRouter(
    prefix="/api/v1/ontology",
    tags=["Infrastructure Ontology"]
)

# ============================================================
# REQUEST MODELS
# ============================================================

class EntityCreateRequest(BaseModel):
    entity_type: EntityType
    name: str = Field(..., min_length=1, max_length=255)
    code: Optional[str] = Field(None, max_length=100)
    geometry_wkt: Optional[str] = Field(None, description="WKT geometry string")
    description: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)
    parent_entity_id: Optional[str] = None
    criticality: Criticality = Criticality.MEDIUM
    status: EntityStatus = EntityStatus.ACTIVE
    constructed_date: Optional[str] = None

class RelationshipCreateRequest(BaseModel):
    source_entity_id: str
    target_entity_id: str
    relationship_type: RelationshipType
    confidence: float = Field(1.0, ge=0.0, le=1.0)
    strength: float = Field(0.5, ge=0.0, le=1.0)
    notes: Optional[str] = None
    properties: Optional[Dict[str, Any]] = Field(default_factory=dict)

class ImpactAnalysisRequest(BaseModel):
    entity_id: str
    analysis_depth: int = Field(3, ge=1, le=10, description="How many relationship hops to analyze")
    use_cache: bool = Field(True, description="Use cached results if available")
    cache_max_age_hours: int = Field(24, ge=1, le=168)

class DependencyAnalysisRequest(BaseModel):
    entity_id: str
    max_depth: int = Field(5, ge=1, le=10)

class ServicePathRequest(BaseModel):
    source_entity_id: str
    target_entity_id: str

# ============================================================
# RESPONSE MODELS
# ============================================================

class EntityResponse(BaseModel):
    entity_id: str
    entity_type: str
    name: str
    code: Optional[str]
    description: Optional[str]
    metadata: Dict[str, Any]
    status: str
    parent_entity_id: Optional[str]
    importance_score: float
    criticality: str
    centroid: Optional[Dict[str, float]]  # {lon: x, lat: y}
    created_at: Optional[datetime]
    relationship_counts: Optional[Dict[str, int]]

class EntityListResponse(BaseModel):
    entities: List[EntityResponse]
    total_count: int
    page: int
    page_size: int

class RelationshipResponse(BaseModel):
    relationship_id: str
    source_entity_id: str
    source_entity_name: Optional[str]
    target_entity_id: str
    target_entity_name: Optional[str]
    relationship_type: str
    confidence: float
    strength: float
    is_inferred: bool
    properties: Dict[str, Any]
    notes: Optional[str]
    created_at: Optional[datetime]

class RelationshipListResponse(BaseModel):
    relationships: List[RelationshipResponse]
    total_count: int

class ImpactAnalysisResponse(BaseModel):
    entity_id: str
    entity_name: str
    analysis_type: str
    impact_score: float
    affected_population: int
    affected_area_sqm: float
    analysis_depth: int
    affected_entities: List[Dict[str, Any]]
    critical_entities: List[str]
    recommendations: List[str]
    analysis_timestamp: datetime
    from_cache: bool = False

class DependencyGraphResponse(BaseModel):
    root_entity_id: str
    root_entity_name: str
    total_dependencies: int
    critical_dependencies: int
    max_depth: int
    dependencies: List[Dict[str, Any]]

class ServicePathResponse(BaseModel):
    source_entity_id: str
    target_entity_id: str
    path_exists: bool
    path_entities: Optional[List[str]]
    path_names: Optional[List[str]]
    path_length: Optional[int]
    total_confidence: Optional[float]

# ============================================================
# ENDPOINTS
# ============================================================

@router.post("/entities", response_model=EntityResponse, status_code=status.HTTP_201_CREATED)
async def create_infrastructure_entity(
    entity: EntityCreateRequest,
    tenant_id: str = Depends(get_tenant_id),
    request: Request = None
):
    """
    Create a new infrastructure entity.
    
    **Entity Types**: city, district, road, bridge, pipeline, hospital, school, etc.
    **Criticality**: critical, high, medium, low
    **Status**: active, under_construction, planned, decommissioned
    """
    db_pool = request.app.state.db_pool
    
    try:
        # Parse geometry if provided
        geometry = None
        if entity.geometry_wkt:
            from shapely import wkt
            geometry = wkt.loads(entity.geometry_wkt)
        
        entity_id = await create_entity(
            db_pool,
            tenant_id,
            entity.entity_type,
            entity.name,
            geometry=geometry,
            description=entity.description,
            metadata=entity.metadata,
            code=entity.code,
            parent_entity_id=entity.parent_entity_id,
            criticality=entity.criticality,
            status=entity.status
        )
        
        # Retrieve created entity
        created_entity = await get_entity(db_pool, tenant_id, entity_id)
        
        centroid = None
        if created_entity.centroid:
            centroid = {"lon": created_entity.centroid[0], "lat": created_entity.centroid[1]}
        
        return EntityResponse(
            entity_id=created_entity.entity_id,
            entity_type=created_entity.entity_type.value,
            name=created_entity.name,
            code=created_entity.code,
            description=created_entity.description,
            metadata=created_entity.metadata,
            status=created_entity.status.value,
            parent_entity_id=created_entity.parent_entity_id,
            importance_score=created_entity.importance_score,
            criticality=created_entity.criticality.value,
            centroid=centroid,
            created_at=created_entity.created_at,
            relationship_counts=None
        )
    
    except Exception as e:
        print(f"❌ Error creating entity: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create entity: {str(e)}"
        )


@router.get("/entities", response_model=EntityListResponse)
async def get_entities(
    tenant_id: str = Depends(get_tenant_id),
    request: Request = None,
    entity_type: Optional[EntityType] = Query(None, description="Filter by entity type"),
    status_filter: Optional[EntityStatus] = Query(None, description="Filter by status"),
    parent_id: Optional[str] = Query(None, description="Filter by parent entity"),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200)
):
    """
    List all infrastructure entities for the tenant.
    
    **Filters**:
    - entity_type: Filter by type (city, road, hospital, etc.)
    - status: Filter by status (active, under_construction, etc.)
    - parent_id: Filter by parent entity
    """
    db_pool = request.app.state.db_pool
    
    try:
        offset = (page - 1) * page_size
        
        entities = await list_entities(
            db_pool,
            tenant_id,
            entity_type=entity_type,
            status=status_filter,
            parent_id=parent_id,
            limit=page_size,
            offset=offset
        )
        
        # Get total count
        async with db_pool.acquire() as conn:
            conditions = ["tenant_id = $1"]
            params = [tenant_id]
            param_count = 2
            
            if entity_type:
                conditions.append(f"entity_type = ${param_count}")
                params.append(entity_type.value)
                param_count += 1
            
            if status_filter:
                conditions.append(f"status = ${param_count}")
                params.append(status_filter.value)
                param_count += 1
            
            if parent_id:
                conditions.append(f"parent_entity_id = ${param_count}")
                params.append(parent_id)
                param_count += 1
            
            where_clause = " AND ".join(conditions)
            total_count = await conn.fetchval(
                f"SELECT COUNT(*) FROM infrastructure_entities WHERE {where_clause}",
                *params
            )
        
        entity_responses = []
        for e in entities:
            centroid = None
            if e.centroid:
                centroid = {"lon": e.centroid[0], "lat": e.centroid[1]}
            
            entity_responses.append(EntityResponse(
                entity_id=e.entity_id,
                entity_type=e.entity_type.value,
                name=e.name,
                code=e.code,
                description=e.description,
                metadata=e.metadata,
                status=e.status.value,
                parent_entity_id=e.parent_entity_id,
                importance_score=e.importance_score,
                criticality=e.criticality.value,
                centroid=centroid,
                created_at=e.created_at,
                relationship_counts=None
            ))
        
        return EntityListResponse(
            entities=entity_responses,
            total_count=total_count,
            page=page,
            page_size=page_size
        )
    
    except Exception as e:
        print(f"❌ Error listing entities: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list entities: {str(e)}"
        )


@router.get("/entities/{entity_id}", response_model=EntityResponse)
async def get_entity_by_id(
    entity_id: str,
    tenant_id: str = Depends(get_tenant_id),
    request: Request = None,
    include_relationships: bool = Query(False, description="Include relationship counts")
):
    """
    Get a specific infrastructure entity by ID.
    """
    db_pool = request.app.state.db_pool
    
    try:
        entity = await get_entity(db_pool, tenant_id, entity_id)
        
        if not entity:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Entity {entity_id} not found"
            )
        
        centroid = None
        if entity.centroid:
            centroid = {"lon": entity.centroid[0], "lat": entity.centroid[1]}
        
        relationship_counts = None
        if include_relationships:
            async with db_pool.acquire() as conn:
                outgoing = await conn.fetchval(
                    "SELECT COUNT(*) FROM entity_relationships WHERE source_entity_id = $1",
                    entity_id
                )
                incoming = await conn.fetchval(
                    "SELECT COUNT(*) FROM entity_relationships WHERE target_entity_id = $1",
                    entity_id
                )
                relationship_counts = {
                    "outgoing": outgoing,
                    "incoming": incoming,
                    "total": outgoing + incoming
                }
        
        return EntityResponse(
            entity_id=entity.entity_id,
            entity_type=entity.entity_type.value,
            name=entity.name,
            code=entity.code,
            description=entity.description,
            metadata=entity.metadata,
            status=entity.status.value,
            parent_entity_id=entity.parent_entity_id,
            importance_score=entity.importance_score,
            criticality=entity.criticality.value,
            centroid=centroid,
            created_at=entity.created_at,
            relationship_counts=relationship_counts
        )
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error getting entity: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get entity: {str(e)}"
        )


@router.post("/relationships", response_model=RelationshipResponse, status_code=status.HTTP_201_CREATED)
async def create_entity_relationship(
    relationship: RelationshipCreateRequest,
    tenant_id: str = Depends(get_tenant_id),
    request: Request = None
):
    """
    Create a relationship between two entities.
    
    **Relationship Types**:
    - located_in, contains
    - serves, served_by
    - depends_on, supports
    - connected_to, intersects
    - affects, affected_by
    - supplies, supplied_by
    """
    db_pool = request.app.state.db_pool
    
    try:
        # Verify both entities exist
        source = await get_entity(db_pool, tenant_id, relationship.source_entity_id)
        target = await get_entity(db_pool, tenant_id, relationship.target_entity_id)
        
        if not source or not target:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="One or both entities not found"
            )
        
        relationship_id = await create_relationship(
            db_pool,
            tenant_id,
            relationship.source_entity_id,
            relationship.target_entity_id,
            relationship.relationship_type,
            confidence=relationship.confidence,
            strength=relationship.strength,
            is_inferred=False,
            properties=relationship.properties,
            notes=relationship.notes
        )
        
        return RelationshipResponse(
            relationship_id=relationship_id,
            source_entity_id=relationship.source_entity_id,
            source_entity_name=source.name,
            target_entity_id=relationship.target_entity_id,
            target_entity_name=target.name,
            relationship_type=relationship.relationship_type.value,
            confidence=relationship.confidence,
            strength=relationship.strength,
            is_inferred=False,
            properties=relationship.properties,
            notes=relationship.notes,
            created_at=datetime.utcnow()
        )
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error creating relationship: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create relationship: {str(e)}"
        )


@router.get("/relationships/{entity_id}", response_model=RelationshipListResponse)
async def get_relationships_for_entity(
    entity_id: str,
    tenant_id: str = Depends(get_tenant_id),
    request: Request = None,
    direction: str = Query("both", regex="^(outgoing|incoming|both)$")
):
    """
    Get all relationships for an entity.
    
    **Direction**:
    - outgoing: Relationships where entity is the source
    - incoming: Relationships where entity is the target
    - both: All relationships
    """
    db_pool = request.app.state.db_pool
    
    try:
        relationships = await get_entity_relationships(
            db_pool,
            tenant_id,
            entity_id,
            direction=direction
        )
        
        # Enrich with entity names
        relationship_responses = []
        for r in relationships:
            source = await get_entity(db_pool, tenant_id, r.source_entity_id)
            target = await get_entity(db_pool, tenant_id, r.target_entity_id)
            
            relationship_responses.append(RelationshipResponse(
                relationship_id=r.relationship_id,
                source_entity_id=r.source_entity_id,
                source_entity_name=source.name if source else None,
                target_entity_id=r.target_entity_id,
                target_entity_name=target.name if target else None,
                relationship_type=r.relationship_type.value,
                confidence=r.confidence,
                strength=r.strength,
                is_inferred=r.is_inferred,
                properties=r.properties,
                notes=r.notes,
                created_at=r.created_at
            ))
        
        return RelationshipListResponse(
            relationships=relationship_responses,
            total_count=len(relationship_responses)
        )
    
    except Exception as e:
        print(f"❌ Error getting relationships: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get relationships: {str(e)}"
        )


@router.post("/detect-spatial-relationships/{entity_id}")
async def detect_spatial_relationships_for_entity(
    entity_id: str,
    tenant_id: str = Depends(get_tenant_id),
    request: Request = None,
    auto_create: bool = Query(False, description="Automatically create detected relationships")
):
    """
    Detect spatial relationships for an entity based on geometry.
    
    Uses PostGIS to detect:
    - Contains/Located in
    - Intersects
    - Adjacent to
    - Nearby entities
    """
    db_pool = request.app.state.db_pool
    
    try:
        detected = await detect_spatial_relationships(
            db_pool,
            tenant_id,
            entity_id,
            auto_create=auto_create
        )
        
        return {
            "entity_id": entity_id,
            "detected_relationships": detected,
            "count": len(detected),
            "auto_created": auto_create
        }
    
    except Exception as e:
        print(f"❌ Error detecting spatial relationships: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to detect relationships: {str(e)}"
        )


@router.post("/analyze-dependencies", response_model=DependencyGraphResponse)
async def analyze_entity_dependencies(
    analysis: DependencyAnalysisRequest,
    tenant_id: str = Depends(get_tenant_id),
    request: Request = None
):
    """
    Analyze infrastructure dependencies for an entity.
    
    Traces dependency chains recursively up to max_depth levels.
    Identifies critical dependencies.
    """
    db_pool = request.app.state.db_pool
    
    try:
        dep_graph = await detect_infrastructure_dependencies(
            db_pool,
            tenant_id,
            analysis.entity_id,
            max_depth=analysis.max_depth
        )
        
        return DependencyGraphResponse(
            root_entity_id=dep_graph.root_entity_id,
            root_entity_name=dep_graph.root_entity_name,
            total_dependencies=dep_graph.total_dependencies,
            critical_dependencies=dep_graph.critical_dependencies,
            max_depth=dep_graph.max_depth,
            dependencies=dep_graph.dependencies
        )
    
    except Exception as e:
        print(f"❌ Error analyzing dependencies: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to analyze dependencies: {str(e)}"
        )


@router.post("/analyze-impact", response_model=ImpactAnalysisResponse)
async def analyze_infrastructure_impact(
    analysis: ImpactAnalysisRequest,
    tenant_id: str = Depends(get_tenant_id),
    request: Request = None
):
    """
    Analyze the impact of an infrastructure project or disruption.
    
    **Analysis includes**:
    - Cascade effects through dependency chains
    - Affected population estimation
    - Critical infrastructure identification
    - Impact score calculation (0-100)
    - Actionable recommendations
    
    **Caching**: Results are cached for 24 hours by default.
    """
    db_pool = request.app.state.db_pool
    
    try:
        # Check cache first
        if analysis.use_cache:
            cached = await get_cached_impact_analysis(
                db_pool,
                tenant_id,
                analysis.entity_id,
                "project_impact",
                max_age_hours=analysis.cache_max_age_hours
            )
            
            if cached:
                # Return cached result
                entity = await get_entity(db_pool, tenant_id, analysis.entity_id)
                return ImpactAnalysisResponse(
                    entity_id=analysis.entity_id,
                    entity_name=entity.name if entity else "Unknown",
                    analysis_type="project_impact",
                    impact_score=cached['impact_score'],
                    affected_population=cached['affected_population'],
                    affected_area_sqm=cached['affected_area_sqm'],
                    analysis_depth=cached['analysis_depth'],
                    affected_entities=[],  # Not stored in cache
                    critical_entities=[],
                    recommendations=[],
                    analysis_timestamp=cached['analyzed_at'],
                    from_cache=True
                )
        
        # Perform fresh analysis
        impact = await analyze_project_impact(
            db_pool,
            tenant_id,
            analysis.entity_id,
            analysis_depth=analysis.analysis_depth
        )
        
        return ImpactAnalysisResponse(
            entity_id=impact.entity_id,
            entity_name=impact.entity_name,
            analysis_type=impact.analysis_type,
            impact_score=impact.impact_score,
            affected_population=impact.affected_population,
            affected_area_sqm=impact.affected_area_sqm,
            analysis_depth=impact.analysis_depth,
            affected_entities=impact.affected_entities,
            critical_entities=impact.critical_entities,
            recommendations=impact.recommendations,
            analysis_timestamp=impact.analysis_timestamp,
            from_cache=False
        )
    
    except Exception as e:
        print(f"❌ Error analyzing impact: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to analyze impact: {str(e)}"
        )


@router.post("/trace-service-path", response_model=ServicePathResponse)
async def trace_service_dependency_path(
    path_request: ServicePathRequest,
    tenant_id: str = Depends(get_tenant_id),
    request: Request = None
):
    """
    Trace the service dependency path between two entities.
    
    Finds the shortest path through service/supply relationships.
    Useful for understanding how services flow from source to destination.
    """
    db_pool = request.app.state.db_pool
    
    try:
        path = await trace_service_dependencies(
            db_pool,
            tenant_id,
            path_request.source_entity_id,
            path_request.target_entity_id
        )
        
        if not path:
            return ServicePathResponse(
                source_entity_id=path_request.source_entity_id,
                target_entity_id=path_request.target_entity_id,
                path_exists=False,
                path_entities=None,
                path_names=None,
                path_length=None,
                total_confidence=None
            )
        
        return ServicePathResponse(
            source_entity_id=path['source_entity_id'],
            target_entity_id=path['target_entity_id'],
            path_exists=True,
            path_entities=path['path_entities'],
            path_names=path['path_names'],
            path_length=path['path_length'],
            total_confidence=path['total_confidence']
        )
    
    except Exception as e:
        print(f"❌ Error tracing service path: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to trace service path: {str(e)}"
        )


@router.get("/health")
async def ontology_health():
    """Health check for ontology engine"""
    return {
        "status": "healthy",
        "service": "infrastructure_ontology",
        "timestamp": datetime.utcnow().isoformat()
    }
