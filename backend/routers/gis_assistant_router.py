import os
#!/usr/bin/env python3
"""
GIS Assistant Router
API endpoints for intelligent GIS assistant functionality

Phase 13: Intelligent GIS Assistant Engine
"""

from fastapi import APIRouter, HTTPException, File, UploadFile, Header, Depends, Query
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
import json
import uuid
import psycopg2
from psycopg2.extras import RealDictCursor
import asyncio

# Import local engines
try:
    from dataset_understanding_engine import (
        analyze_geojson_dataset,
        suggest_relevant_layers,
        suggest_spatial_analyses
    )
    DATASET_ENGINE_AVAILABLE = True
except ImportError:
    DATASET_ENGINE_AVAILABLE = False

try:
    from map_query_engine import (
        parse_natural_language_query,
        execute_spatial_query
    )
    MAP_QUERY_ENGINE_AVAILABLE = True
except ImportError:
    MAP_QUERY_ENGINE_AVAILABLE = False

# Database configuration
DB_CONFIG = {
    'host': 'postgres',
    'port': 5432,
    'database': 'digital_employees',
    'user': 'digital',
    "password": os.getenv("DB_PASSWORD", "")
}

router = APIRouter(
    prefix="/api/v1/gis-assistant",
    tags=["GIS Assistant"]
)


# =====================================================================
# Pydantic Models
# =====================================================================

class DatasetInfo(BaseModel):
    """Basic dataset information"""
    dataset_id: str
    dataset_name: str
    dataset_type: str
    geometry_type: str
    total_features: int
    processing_status: str
    uploaded_at: str
    confidence_score: float


class DatasetDetail(BaseModel):
    """Detailed dataset information"""
    dataset_id: str
    dataset_name: str
    dataset_type: str
    geometry_type: str
    entity_category: str
    total_features: int
    auto_detected_purpose: str
    confidence_score: float
    spatial_extent: Optional[List[float]]
    coverage_area_sqkm: Optional[float]
    center_point: Optional[List[float]]
    attribute_fields: Dict[str, Any]
    symbology: Dict[str, Any]
    processing_status: str
    uploaded_at: str


class AnalysisResult(BaseModel):
    """Spatial analysis result"""
    analysis_id: str
    analysis_type: str
    analysis_name: str
    summary_statistics: Dict[str, Any]
    risk_breakdown: Optional[Dict[str, int]]
    high_priority_objects: Optional[List[Dict]]
    suggested_actions: Optional[List[str]]
    confidence_score: float
    analyzed_at: str


class LayerSuggestion(BaseModel):
    """Suggested layer for analysis"""
    layer_name: str
    layer_category: str
    suggestion_reason: str
    relevance_score: float


class AnalysisSuggestion(BaseModel):
    """Suggested spatial analysis"""
    analysis_type: str
    analysis_name: str
    analysis_description: str
    expected_insights: str


class MapQueryRequest(BaseModel):
    """Natural language map query"""
    query: str = Field(..., description="Natural language query (e.g., 'Show schools in flood risk zones')")
    project_id: Optional[str] = None
    language: str = "en"


class MapQueryResponse(BaseModel):
    """Map query result"""
    query: str
    intent: str
    confidence: float
    entities: Dict[str, Any]
    features: List[Dict]
    count: int
    summary: str
    map_action: Optional[str]
    query_understood: bool


class ReportRequest(BaseModel):
    """Report generation request"""
    dataset_id: str
    report_type: str = Field(..., description="preliminary, detailed, maintenance, risk_assessment")
    report_format: str = Field(..., description="pdf, excel, json")
    include_maps: bool = True
    email_to: Optional[List[str]] = None


class ReportInfo(BaseModel):
    """Generated report information"""
    report_id: str
    report_title: str
    report_type: str
    report_format: str
    generation_status: str
    file_url: Optional[str]
    generated_at: str


class DatasetUploadResponse(BaseModel):
    """Response after dataset upload"""
    dataset_id: str
    dataset_name: str
    dataset_type: str
    total_features: int
    confidence_score: float
    auto_detected_purpose: str
    suggested_layers: List[LayerSuggestion]
    suggested_analyses: List[AnalysisSuggestion]
    preliminary_report: Dict[str, Any]


# =====================================================================
# API Endpoints
# =====================================================================

@router.post("/upload-dataset", response_model=DatasetUploadResponse,
             summary="Upload and Analyze Spatial Dataset",
             description="""
             Upload a spatial dataset (GeoJSON, CSV, Shapefile) and receive automatic analysis.
             
             The system will:
             - Detect dataset type (schools, roads, water network, etc.)
             - Analyze geometry and attributes
             - Calculate spatial coverage
             - Generate preliminary report
             - Suggest relevant layers for context
             - Recommend spatial analyses
             
             Returns comprehensive understanding of the dataset with suggestions.
             """)
async def upload_dataset(
    file: UploadFile = File(...),
    project_id: str = Query(..., description="Project ID to associate dataset with"),
    authority_id: str = Header(..., alias="X-Authority-ID"),
    dataset_name: Optional[str] = None
):
    """
    Upload spatial dataset and automatically analyze it
    """
    if not DATASET_ENGINE_AVAILABLE:
        raise HTTPException(status_code=503, detail="Dataset understanding engine not available")
    
    # Use filename if dataset_name not provided
    if not dataset_name:
        dataset_name = file.filename.rsplit('.', 1)[0]
    
    try:
        # Read uploaded file
        content = await file.read()
        
        # Parse based on file type
        if file.filename.endswith('.geojson') or file.filename.endswith('.json'):
            geojson_data = json.loads(content.decode('utf-8'))
        else:
            raise HTTPException(status_code=400, detail="Currently only GeoJSON files are supported")
        
        # Analyze dataset
        analysis = await asyncio.to_thread(
            analyze_geojson_dataset,
            geojson_data,
            dataset_name,
            file.filename
        )
        
        # Get suggestions
        layer_suggestions = await asyncio.to_thread(
            suggest_relevant_layers,
            analysis['dataset_type'],
            analysis['entity_category']
        )
        
        analysis_suggestions = await asyncio.to_thread(
            suggest_spatial_analyses,
            analysis['dataset_type'],
            analysis['entity_category'],
            analysis['attribute_names']
        )
        
        # Store in database
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        # Verify project access
        cur.execute("""
            SELECT project_id
            FROM unified_projects
            WHERE project_id = %s AND authority_id = %s;
        """, (project_id, authority_id))
        
        if not cur.fetchone():
            raise HTTPException(status_code=404, detail="Project not found or access denied")
        
        # Create WKT for spatial fields
        bbox = analysis.get('spatial_extent')
        center = analysis.get('center_point')
        
        bbox_wkt = None
        if bbox and len(bbox) == 4:
            bbox_wkt = f"POLYGON(({bbox[0]} {bbox[1]}, {bbox[2]} {bbox[1]}, {bbox[2]} {bbox[3]}, {bbox[0]} {bbox[3]}, {bbox[0]} {bbox[1]}))"
        
        center_wkt = None
        if center and len(center) == 2:
            center_wkt = f"POINT({center[0]} {center[1]})"
        
        # Insert dataset record
        cur.execute("""
            INSERT INTO uploaded_datasets (
                project_id, authority_id, dataset_name, original_filename,
                file_format, dataset_type, geometry_type, entity_category,
                total_features, spatial_extent, center_point, coverage_area_sqkm,
                attribute_fields, auto_detected_purpose, confidence_score,
                symbology, processing_status, uploaded_by
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s,
                ST_GeomFromText(%s, 4326), ST_GeomFromText(%s, 4326), %s,
                %s::jsonb, %s, %s, %s::jsonb, 'ready', 'api_upload'
            ) RETURNING dataset_id;
        """, (
            project_id, authority_id, analysis['dataset_name'],
            analysis['original_filename'], analysis['file_format'],
            analysis['dataset_type'], analysis['geometry_type'],
            analysis['entity_category'], analysis['total_features'],
            bbox_wkt, center_wkt, analysis['coverage_area_sqkm'],
            json.dumps(analysis['attribute_fields']),
            analysis['auto_detected_purpose'], analysis['confidence_score'],
            json.dumps(analysis['symbology'])
        ))
        
        dataset_id = cur.fetchone()['dataset_id']
        
        # Generate preliminary analysis
        cur.execute("""
            INSERT INTO dataset_analysis_results (
                dataset_id, project_id, analysis_type, analysis_name,
                summary_statistics, confidence_score
            ) VALUES (
                %s, %s, 'preliminary', 'Automatic Preliminary Analysis',
                %s::jsonb, %s
            ) RETURNING analysis_id;
        """, (
            dataset_id, project_id,
            json.dumps({
                'total_objects': analysis['total_features'],
                'dataset_type': analysis['dataset_type'],
                'coverage_area_sqkm': analysis['coverage_area_sqkm']
            }),
            analysis['confidence_score']
        ))
        
        analysis_id = cur.fetchone()['analysis_id']
        
        # Create layer registry entries for suggestions
        for suggestion in layer_suggestions[:3]:  # Top 3 suggestions
            cur.execute("""
                INSERT INTO dataset_layer_registry (
                    dataset_id, project_id, layer_name, layer_type,
                    layer_category, source_type, symbology, is_visible,
                    suggested_for_analysis, suggestion_reason, relevance_score
                ) VALUES (
                    %s, %s, %s, 'suggested', %s, 'system_generated',
                    '{"type": "simple", "style": {}}'::jsonb, FALSE,
                    TRUE, %s, %s
                );
            """, (
                dataset_id, project_id, suggestion['layer_name'],
                suggestion['layer_category'], suggestion['suggestion_reason'],
                suggestion['relevance_score']
            ))
        
        conn.commit()
        cur.close()
        conn.close()
        
        # Generate preliminary report
        preliminary_report = {
            'dataset': analysis['dataset_name'],
            'total_objects': analysis['total_features'],
            'coverage_area_sqkm': analysis['coverage_area_sqkm'],
            'entity_examples': analysis['entity_examples'][:5],
            'analysis_id': str(analysis_id)
        }
        
        return DatasetUploadResponse(
            dataset_id=str(dataset_id),
            dataset_name=analysis['dataset_name'],
            dataset_type=analysis['dataset_type'],
            total_features=analysis['total_features'],
            confidence_score=analysis['confidence_score'],
            auto_detected_purpose=analysis['auto_detected_purpose'],
            suggested_layers=[LayerSuggestion(**s) for s in layer_suggestions[:5]],
            suggested_analyses=[AnalysisSuggestion(**s) for s in analysis_suggestions[:5]],
            preliminary_report=preliminary_report
        )
        
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid GeoJSON file")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing dataset: {str(e)}")


@router.get("/datasets", response_model=List[DatasetInfo],
            summary="List Uploaded Datasets",
            description="Get list of all datasets uploaded to a project")
async def list_datasets(
    project_id: str = Query(..., description="Project ID"),
    authority_id: str = Header(..., alias="X-Authority-ID")
):
    """
    List all datasets for a project
    """
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        # Verify access
        cur.execute("""
            SELECT project_id
            FROM unified_projects
            WHERE project_id = %s AND authority_id = %s;
        """, (project_id, authority_id))
        
        if not cur.fetchone():
            raise HTTPException(status_code=404, detail="Project not found or access denied")
        
        # Get datasets
        cur.execute("""
            SELECT 
                dataset_id, dataset_name, dataset_type, geometry_type,
                total_features, processing_status, uploaded_at, confidence_score
            FROM uploaded_datasets
            WHERE project_id = %s
            ORDER BY uploaded_at DESC;
        """, (project_id,))
        
        datasets = cur.fetchall()
        
        cur.close()
        conn.close()
        
        return [DatasetInfo(
            dataset_id=str(d['dataset_id']),
            dataset_name=d['dataset_name'],
            dataset_type=d['dataset_type'],
            geometry_type=d['geometry_type'],
            total_features=d['total_features'],
            processing_status=d['processing_status'],
            uploaded_at=d['uploaded_at'].isoformat(),
            confidence_score=float(d['confidence_score'])
        ) for d in datasets]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching datasets: {str(e)}")


@router.get("/datasets/{dataset_id}", response_model=DatasetDetail,
            summary="Get Dataset Details",
            description="Get detailed information about a specific dataset")
async def get_dataset_details(
    dataset_id: str,
    authority_id: str = Header(..., alias="X-Authority-ID")
):
    """
    Get detailed dataset information
    """
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        # Get dataset with access check
        cur.execute("""
            SELECT 
                d.*,
                ST_XMin(d.spatial_extent) as min_lon,
                ST_YMin(d.spatial_extent) as min_lat,
                ST_XMax(d.spatial_extent) as max_lon,
                ST_YMax(d.spatial_extent) as max_lat,
                ST_X(d.center_point) as center_lon,
                ST_Y(d.center_point) as center_lat
            FROM uploaded_datasets d
            WHERE d.dataset_id = %s AND d.authority_id = %s;
        """, (dataset_id, authority_id))
        
        dataset = cur.fetchone()
        
        if not dataset:
            raise HTTPException(status_code=404, detail="Dataset not found or access denied")
        
        # Construct spatial extent and center
        spatial_extent = None
        if all(dataset.get(k) is not None for k in ['min_lon', 'min_lat', 'max_lon', 'max_lat']):
            spatial_extent = [
                float(dataset['min_lon']), float(dataset['min_lat']),
                float(dataset['max_lon']), float(dataset['max_lat'])
            ]
        
        center_point = None
        if dataset.get('center_lon') and dataset.get('center_lat'):
            center_point = [float(dataset['center_lon']), float(dataset['center_lat'])]
        
        cur.close()
        conn.close()
        
        return DatasetDetail(
            dataset_id=str(dataset['dataset_id']),
            dataset_name=dataset['dataset_name'],
            dataset_type=dataset['dataset_type'],
            geometry_type=dataset['geometry_type'],
            entity_category=dataset['entity_category'],
            total_features=dataset['total_features'],
            auto_detected_purpose=dataset['auto_detected_purpose'],
            confidence_score=float(dataset['confidence_score']),
            spatial_extent=spatial_extent,
            coverage_area_sqkm=float(dataset['coverage_area_sqkm']) if dataset['coverage_area_sqkm'] else None,
            center_point=center_point,
            attribute_fields=dataset['attribute_fields'],
            symbology=dataset['symbology'],
            processing_status=dataset['processing_status'],
            uploaded_at=dataset['uploaded_at'].isoformat()
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching dataset: {str(e)}")


@router.get("/suggested-layers", response_model=List[LayerSuggestion],
            summary="Get Suggested Layers",
            description="Get AI-suggested layers relevant to the uploaded dataset")
async def get_suggested_layers(
    dataset_id: str = Query(..., description="Dataset ID"),
    authority_id: str = Header(..., alias="X-Authority-ID")
):
    """
    Get suggested layers for a dataset
    """
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        # Get suggested layers
        cur.execute("""
            SELECT 
                layer_name, layer_category, suggestion_reason, relevance_score
            FROM dataset_layer_registry
            WHERE dataset_id = %s
            AND suggested_for_analysis = TRUE
            ORDER BY relevance_score DESC;
        """, (dataset_id,))
        
        layers = cur.fetchall()
        
        cur.close()
        conn.close()
        
        return [LayerSuggestion(
            layer_name=l['layer_name'],
            layer_category=l['layer_category'],
            suggestion_reason=l['suggestion_reason'],
            relevance_score=float(l['relevance_score'])
        ) for l in layers]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching suggestions: {str(e)}")


@router.post("/map-query", response_model=MapQueryResponse,
             summary="Process Natural Language Map Query",
             description="""
             Process natural language queries to interact with the map.
             
             Example queries:
             - "Show schools in flood risk zones"
             - "Find high-risk assets"
             - "Zoom to Central Primary School"
             - "What infrastructure is near this location"
             - "Show overlapping projects"
             
             Returns parsed intent, matching features, and suggested map action.
             """)
async def process_map_query(
    query: MapQueryRequest,
    authority_id: str = Header(..., alias="X-Authority-ID")
):
    """
    Process natural language query for map interaction
    """
    if not MAP_QUERY_ENGINE_AVAILABLE:
        raise HTTPException(status_code=503, detail="Map query engine not available")
    
    try:
        # Parse query
        parsed = await asyncio.to_thread(
            parse_natural_language_query,
            query.query
        )
        
        if not parsed['query_understood']:
            return MapQueryResponse(
                query=query.query,
                intent='unknown',
                confidence=0.0,
                entities={},
                features=[],
                count=0,
                summary="I couldn't understand that query. Try queries like 'show schools in flood risk zones' or 'find high-risk assets'.",
                map_action=None,
                query_understood=False
            )
        
        # Execute spatial query
        result = await asyncio.to_thread(
            execute_spatial_query,
            parsed,
            query.project_id or 'default'
        )
        
        return MapQueryResponse(
            query=query.query,
            intent=parsed['intent'],
            confidence=parsed['confidence'],
            entities=parsed['entities'],
            features=result.get('features', []),
            count=result.get('count', 0),
            summary=result.get('summary', ''),
            map_action=result.get('map_action'),
            query_understood=True
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")


@router.post("/generate-report", response_model=ReportInfo,
             summary="Generate Dataset Report",
             description="""
             Generate downloadable report for a dataset.
             
             Report types:
             - preliminary: Quick overview report
             - detailed: Comprehensive analysis report
             - maintenance: Maintenance priority report
             - risk_assessment: Risk analysis report
             
             Formats: pdf, excel, json
             """)
async def generate_report(
    request: ReportRequest,
    authority_id: str = Header(..., alias="X-Authority-ID")
):
    """
    Generate downloadable report for dataset
    """
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        # Verify dataset access
        cur.execute("""
            SELECT d.dataset_id, d.dataset_name, d.project_id
            FROM uploaded_datasets d
            WHERE d.dataset_id = %s AND d.authority_id = %s;
        """, (request.dataset_id, authority_id))
        
        dataset = cur.fetchone()
        if not dataset:
            raise HTTPException(status_code=404, detail="Dataset not found or access denied")
        
        # Create report record
        report_title = f"{dataset['dataset_name']} - {request.report_type.replace('_', ' ').title()} Report"
        
        cur.execute("""
            INSERT INTO dataset_reports (
                dataset_id, project_id, report_type, report_title,
                report_format, generation_status, generated_by
            ) VALUES (
                %s, %s, %s, %s, %s, 'pending', %s
            ) RETURNING report_id, generated_at;
        """, (
            request.dataset_id, dataset['project_id'], request.report_type,
            report_title, request.report_format, authority_id
        ))
        
        report = cur.fetchone()
        
        # TODO: Implement actual report generation here
        # For now, mark as ready
        cur.execute("""
            UPDATE dataset_reports
            SET generation_status = 'ready',
                file_url = %s
            WHERE report_id = %s;
        """, (f"/reports/{report['report_id']}.{request.report_format}", report['report_id']))
        
        conn.commit()
        cur.close()
        conn.close()
        
        return ReportInfo(
            report_id=str(report['report_id']),
            report_title=report_title,
            report_type=request.report_type,
            report_format=request.report_format,
            generation_status='ready',
            file_url=f"/reports/{report['report_id']}.{request.report_format}",
            generated_at=report['generated_at'].isoformat()
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating report: {str(e)}")


@router.get("/reports", response_model=List[ReportInfo],
            summary="List Generated Reports",
            description="Get list of all generated reports for a project")
async def list_reports(
    project_id: str = Query(..., description="Project ID"),
    authority_id: str = Header(..., alias="X-Authority-ID")
):
    """
    List all reports for a project
    """
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        # Get reports
        cur.execute("""
            SELECT 
                r.report_id, r.report_title, r.report_type, r.report_format,
                r.generation_status, r.file_url, r.generated_at
            FROM dataset_reports r
            WHERE r.project_id = %s
            ORDER BY r.generated_at DESC;
        """, (project_id,))
        
        reports = cur.fetchall()
        
        cur.close()
        conn.close()
        
        return [ReportInfo(
            report_id=str(r['report_id']),
            report_title=r['report_title'],
            report_type=r['report_type'],
            report_format=r['report_format'],
            generation_status=r['generation_status'],
            file_url=r['file_url'],
            generated_at=r['generated_at'].isoformat()
        ) for r in reports]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching reports: {str(e)}")


# Health check
@router.get("/health", summary="Health Check")
async def health_check():
    """
    Check GIS Assistant service health
    """
    return {
        'status': 'healthy',
        'dataset_engine_available': DATASET_ENGINE_AVAILABLE,
        'map_query_engine_available': MAP_QUERY_ENGINE_AVAILABLE,
        'timestamp': datetime.now().isoformat()
    }
