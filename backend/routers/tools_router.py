"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🛠️ AI ASSISTANT TOOLS ROUTER
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Real operational tools for the AI Assistant:
- KMZ file upload and parsing
- PDF report generation
- System analysis execution
- Intelligence report export

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
import logging
import tempfile
import os
from io import BytesIO

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/tools", tags=["AI Tools"])


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# REQUEST/RESPONSE MODELS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class ReportGenerationRequest(BaseModel):
    """Request model for report generation"""
    report_type: str = "intelligence_summary"  # intelligence_summary, asset_analysis, system_status
    include_sections: Optional[List[str]] = None
    project_id: Optional[str] = None
    format: str = "pdf"  # pdf or html


class KMZParseResponse(BaseModel):
    """Response after KMZ upload and parsing"""
    success: bool
    filename: str
    features_count: int
    geometries: Dict[str, int]  # Point: 10, Polygon: 5, etc
    layers: List[str]
    bounds: Optional[Dict[str, float]]  # min_lat, max_lat, min_lon, max_lon
    message: str


class ReportGenerationResponse(BaseModel):
    """Response after report generation"""
    success: bool
    report_id: str
    download_url: str
    generated_at: str
    file_size_kb: int
    message: str


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TOOL 1: KMZ FILE UPLOAD
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/upload-kmz", response_model=KMZParseResponse)
async def upload_kmz_file(
    file: UploadFile = File(...),
    project_id: Optional[str] = "demo_tenant",
    background_tasks: BackgroundTasks = None
):
    """
    📤 Upload and Parse KMZ File
    
    Uploads a KMZ file, extracts geometries, and stores them as GIS layers.
    
    **Process:**
    1. Upload KMZ/KML file
    2. Parse geometries (Points, Lines, Polygons)
    3. Extract attributes
    4. Store in workspace.assets table
    5. Return summary
    
    **Usage:**
    ```bash
    curl -X POST http://localhost:8000/api/v1/tools/upload-kmz \
      -F "file=@network.kmz" \
      -F "project_id=demo_tenant"
    ```
    """
    try:
        # Validate file type
        if not file.filename.lower().endswith(('.kmz', '.kml')):
            raise HTTPException(
                status_code=400,
                detail="Only KMZ and KML files are supported"
            )
        
        # Import KMZ parser
        try:
            from brain.kml_kmz_parser import parse_kmz
        except ImportError:
            raise HTTPException(
                status_code=503,
                detail="KMZ parser not available. Check kml_kmz_parser module."
            )
        
        # Save uploaded file temporarily
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.kmz')
        content = await file.read()
        temp_file.write(content)
        temp_file.close()
        
        logger.info(f"📤 [TOOLS] Uploaded KMZ file: {file.filename} ({len(content)} bytes)")
        
        # Parse KMZ file
        result = await parse_kmz(temp_file.name, project_id=project_id)
        
        # Clean up temp file
        os.unlink(temp_file.name)
        
        # Extract summary
        geometries = result.get('geometries', {})
        features_count = sum(geometries.values())
        layers = result.get('layers', [])
        bounds = result.get('bounds')
        
        logger.info(f"✅ [TOOLS] Parsed {features_count} features from {file.filename}")
        
        return KMZParseResponse(
            success=True,
            filename=file.filename,
            features_count=features_count,
            geometries=geometries,
            layers=layers,
            bounds=bounds,
            message=f"تم رفع وتحليل {features_count} عناصر جغرافية بنجاح"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ [TOOLS] KMZ upload error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error processing KMZ file: {str(e)}"
        )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TOOL 2: PDF REPORT GENERATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/generate-report", response_model=ReportGenerationResponse)
async def generate_pdf_report(request: ReportGenerationRequest):
    """
    📄 Generate Intelligence PDF Report
    
    Generates a comprehensive PDF report with system intelligence.
    
    **Report Types:**
    - `intelligence_summary`: Platform intelligence summary
    - `asset_analysis`: Asset health and risk analysis
    - `system_status`: Overall system status and statistics
    
    **Usage:**
    ```bash
    curl -X POST http://localhost:8000/api/v1/tools/generate-report \
      -H "Content-Type: application/json" \
      -d '{"report_type":"intelligence_summary","project_id":"demo_tenant"}'
    ```
    """
    try:
        # Import report generator
        try:
            from pdf_generator import generate_intelligence_report
        except ImportError:
            raise HTTPException(
                status_code=503,
                detail="PDF generator not available. Check pdf_generator module."
            )
        
        from db import get_pool
        
        pool = get_pool()
        
        logger.info(f"📄 [TOOLS] Generating {request.report_type} report...")
        
        # Gather data based on report type
        report_data = await _gather_report_data(
            pool,
            request.report_type,
            request.project_id
        )
        
        # Generate PDF
        report_id = f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        pdf_path = f"/tmp/{report_id}.pdf"
        
        await generate_intelligence_report(
            output_path=pdf_path,
            report_type=request.report_type,
            data=report_data,
            title=_get_report_title(request.report_type)
        )
        
        # Get file size
        file_size = os.path.getsize(pdf_path) // 1024  # KB
        
        logger.info(f"✅ [TOOLS] Report generated: {report_id}.pdf ({file_size} KB)")
        
        return ReportGenerationResponse(
            success=True,
            report_id=report_id,
            download_url=f"/api/v1/tools/download-report/{report_id}",
            generated_at=datetime.now().isoformat(),
            file_size_kb=file_size,
            message=f"تم إنشاء التقرير بنجاح ({file_size} كيلوبايت)"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ [TOOLS] Report generation error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error generating report: {str(e)}"
        )


@router.get("/download-report/{report_id}")
async def download_report(report_id: str):
    """
    ⬇️ Download Generated Report
    
    Downloads a previously generated PDF report.
    """
    try:
        pdf_path = f"/tmp/{report_id}.pdf"
        
        if not os.path.exists(pdf_path):
            raise HTTPException(
                status_code=404,
                detail="Report not found or expired"
            )
        
        return FileResponse(
            path=pdf_path,
            media_type="application/pdf",
            filename=f"{report_id}.pdf"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ [TOOLS] Download error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error downloading report: {str(e)}"
        )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TOOL 3: SYSTEM ANALYSIS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/run-system-analysis")
async def run_system_analysis(project_id: Optional[str] = "demo_tenant"):
    """
    🔍 Run Complete System Analysis
    
    Executes a comprehensive system analysis including:
    - Asset health assessment
    - Risk detection
    - Spatial analysis
    - Temporal degradation analysis
    
    Returns aggregated intelligence summary.
    """
    try:
        from intelligence_orchestrator import get_intelligence_orchestrator
        from db import get_pool
        
        pool = get_pool()
        orchestrator = get_intelligence_orchestrator()
        
        logger.info(f"🔍 [TOOLS] Running system analysis for {project_id}...")
        
        # Get aggregated intelligence
        intelligence = await orchestrator.get_platform_intelligence()
        
        logger.info("✅ [TOOLS] System analysis complete")
        
        return {
            "success": True,
            "summary": intelligence.summary,
            "total_insights": intelligence.total_insights,
            "critical_count": intelligence.critical_count,
            "high_count": intelligence.high_count,
            "top_risks": intelligence.top_risks[:5],
            "urgent_actions": intelligence.urgent_actions,
            "message": "تم تحليل النظام بنجاح"
        }
        
    except Exception as e:
        logger.error(f"❌ [TOOLS] Analysis error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error running system analysis: {str(e)}"
        )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# HELPER FUNCTIONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def _gather_report_data(pool, report_type: str, project_id: Optional[str]) -> Dict:
    """Gather data for report based on type"""
    
    if report_type == "intelligence_summary":
        from intelligence_orchestrator import get_intelligence_orchestrator
        
        orchestrator = get_intelligence_orchestrator()
        intelligence = await orchestrator.get_platform_intelligence()
        
        return {
            "summary": intelligence.summary,
            "total_insights": intelligence.total_insights,
            "critical_count": intelligence.critical_count,
            "insights": [
                {
                    "type": i.insight_type,
                    "severity": i.severity,
                    "description": i.description,
                    "asset_name": i.asset_name
                }
                for i in intelligence.insights[:20]
            ],
            "top_risks": intelligence.top_risks[:10],
            "urgent_actions": intelligence.urgent_actions
        }
    
    elif report_type == "asset_analysis":
        async with pool.acquire() as conn:
            assets = await conn.fetch("""
                SELECT asset_name, asset_type, health_score, status
                FROM workspace.assets
                ORDER BY health_score ASC
                LIMIT 50
            """)
            
            return {
                "total_assets": len(assets),
                "assets": [dict(a) for a in assets],
                "critical_count": sum(1 for a in assets if (a['health_score'] or 100) < 50)
            }
    
    elif report_type == "system_status":
        async with pool.acquire() as conn:
            projects = await conn.fetchval("SELECT COUNT(*) FROM projects")
            assets = await conn.fetchval("SELECT COUNT(*) FROM workspace.assets")
            critical = await conn.fetchval(
                "SELECT COUNT(*) FROM workspace.assets WHERE health_score < 50 OR status = 'critical'"
            )
            
            return {
                "projects": projects,
                "assets": assets,
                "critical_assets": critical,
                "health_percentage": ((assets - critical) / assets * 100) if assets > 0 else 0
            }
    
    return {}


def _get_report_title(report_type: str) -> str:
    """Get report title based on type"""
    titles = {
        "intelligence_summary": "تقرير الذكاء الرقمي - ملخص المنصة",
        "asset_analysis": "تقرير تحليل الأصول والمعدات",
        "system_status": "تقرير حالة النظام"
    }
    return titles.get(report_type, "تقرير المنصة الرقمية")
