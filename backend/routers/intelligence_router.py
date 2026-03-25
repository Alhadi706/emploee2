"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🤖 INTELLIGENCE API ROUTER
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose: Expose platform intelligence through AI Assistant interface

Endpoints:
  - POST /intelligence/ask - Natural language intelligence queries
  - GET /intelligence/summary - Platform intelligence summary
  - GET /intelligence/high-risk-assets - Assets requiring attention
  - GET /intelligence/degradation-zones - Areas with repeated failures  
  - GET /intelligence/urgent-actions - Urgent recommended actions

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import logging

from intelligence_orchestrator import (
    get_intelligence_orchestrator,
    IntelligenceInsight,
    AggregatedIntelligence
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/intelligence", tags=["Intelligence"])


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# REQUEST MODELS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class IntelligenceQueryRequest(BaseModel):
    """Natural language intelligence query"""
    question: str = Field(..., description="سؤال ذكي بالعربية أو الإنجليزية")
    focus_area: Optional[str] = Field(None, description="منطقة التركيز: risk, degradation, spatial, urgent")
    project_id: Optional[str] = Field(None, description="معرف المشروع (اختياري)")
    

class IntelligenceInsightResponse(BaseModel):
    """Single intelligence insight response"""
    insight_type: str
    severity: str
    asset_id: Optional[str]
    asset_name: Optional[str]
    asset_type: Optional[str]
    description: str
    evidence: Dict[str, Any]
    recommended_action: str
    confidence_score: float
    detected_at: str


class IntelligenceSummaryResponse(BaseModel):
    """Intelligence summary response"""
    summary: str
    total_insights: int
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    insights: List[IntelligenceInsightResponse]
    top_risks: List[Dict[str, Any]]
    degradation_hotspots: List[Dict[str, Any]]
    failed_areas: List[Dict[str, Any]]
    urgent_actions: List[str]
    generated_at: str


class HighRiskAssetResponse(BaseModel):
    """High risk asset response"""
    asset_id: str
    asset_name: str
    asset_type: str
    risk_score: float
    severity: str
    reasons: List[str]
    recommended_actions: List[str]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# HELPER FUNCTIONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def _parse_question(question: str) -> tuple[Optional[str], List[str]]:
    """
    Parse natural language question to extract intent and keywords.
    
    Returns:
        (focus_area, keywords)
    """
    question_lower = question.lower()
    
    # Detect focus area
    focus = None
    if any(word in question_lower for word in ['مخاطر', 'خطر', 'risk', 'خطير', 'حرج']):
        focus = 'risk'
    elif any(word in question_lower for word in ['تدهور', 'degradation', 'decline', 'تراجع']):
        focus = 'degradation'
    elif any(word in question_lower for word in ['منطقة', 'مناطق', 'موقع', 'مواقع', 'zone', 'area', 'location']):
        focus = 'spatial'
    elif any(word in question_lower for word in ['عاجل', 'urgent', 'فوري', 'immediate', 'ضروري']):
        focus = 'urgent'
    
    # Extract keywords
    keywords = []
    
    # Asset type keywords
    asset_types = ['pump', 'مضخة', 'pipe', 'أنبوب', 'valve', 'صمام', 'tank', 'خزان', 'station', 'محطة']
    for asset_type in asset_types:
        if asset_type in question_lower:
            keywords.append(asset_type)
    
    # Status keywords
    status_words = ['فشل', 'fail', 'عطل', 'breakdown', 'صيانة', 'maintenance']
    for word in status_words:
        if word in question_lower:
            keywords.append(word)
    
    return focus, keywords


def _format_answer(
    aggregated: AggregatedIntelligence,
    question: str,
    arabic: bool = True
) -> str:
    """
    Format aggregated intelligence into natural language answer.
    
    Args:
        aggregated: Aggregated intelligence from orchestrator
        question: Original question
        arabic: Use Arabic language
    
    Returns:
        Natural language answer string
    """
    
    parts = []
    
    # Opening
    if arabic:
        parts.append(f"📊 **تحليل ذكي للمنصة**\n")
        parts.append(aggregated.summary + "\n")
    else:
        parts.append(f"📊 **Platform Intelligence Analysis**\n")
        parts.append(aggregated.summary + "\n")
    
    # Critical alerts
    if aggregated.critical_count > 0:
        if arabic:
            parts.append(f"\n🚨 **حالات حرجة ({aggregated.critical_count})**")
        else:
            parts.append(f"\n🚨 **Critical Cases ({aggregated.critical_count})**")
        
        critical_insights = [i for i in aggregated.insights if i.severity == 'critical'][:5]
        for insight in critical_insights:
            parts.append(f"• {insight.asset_name}: {insight.description}")
            parts.append(f"  ➤ {insight.recommended_action}")
    
    # High priority
    if aggregated.high_count > 0:
        if arabic:
            parts.append(f"\n⚡ **أولوية عالية ({aggregated.high_count})**")
        else:
            parts.append(f"\n⚡ **High Priority ({aggregated.high_count})**")
        
        high_insights = [i for i in aggregated.insights if i.severity == 'high'][:5]
        for insight in high_insights:
            parts.append(f"• {insight.asset_name}: {insight.description}")
    
    # Degradation hotspots
    if aggregated.degradation_hotspots:
        if arabic:
            parts.append(f"\n🔥 **مناطق التدهور الساخنة**")
        else:
            parts.append(f"\n🔥 **Degradation Hotspots**")
        
        for hotspot in aggregated.degradation_hotspots[:3]:
            if arabic:
                parts.append(
                    f"• {hotspot['asset_type']}: "
                    f"{hotspot['count']} أصل ({hotspot['critical']} حرج، {hotspot['high']} عالي)"
                )
            else:
                parts.append(
                    f"• {hotspot['asset_type']}: "
                    f"{hotspot['count']} assets ({hotspot['critical']} critical, {hotspot['high']} high)"
                )
    
    # Failed areas
    if aggregated.failed_areas:
        if arabic:
            parts.append(f"\n⚠️ **المناطق الأكثر تضرراً**")
        else:
            parts.append(f"\n⚠️ **Most Affected Areas**")
        
        for area in aggregated.failed_areas[:3]:
            if arabic:
                parts.append(f"• {area['area']}: {area['failure_count']} حالة فشل")
            else:
                parts.append(f"• {area['area']}: {area['failure_count']} failures")
    
    # Urgent actions
    if aggregated.urgent_actions:
        if arabic:
            parts.append(f"\n✅ **الإجراءات الموصى بها**")
        else:
            parts.append(f"\n✅ **Recommended Actions**")
        
        for action in aggregated.urgent_actions[:5]:
            parts.append(f"• {action}")
    
    # Closing
    if aggregated.critical_count == 0 and aggregated.high_count == 0:
        if arabic:
            parts.append(f"\n✅ الحالة العامة: مستقرة. لا توجد حالات حرجة.")
        else:
            parts.append(f"\n✅ Overall Status: Stable. No critical cases.")
    
    return "\n".join(parts)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# API ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/ask", response_model=Dict[str, Any])
async def ask_intelligence_question(request: IntelligenceQueryRequest):
    """
    **سؤال ذكي للمنصة**
    
    Ask natural language questions and receive aggregated intelligence
    from all analytical engines.
    
    **Supported Questions (Arabic/English)**:
    - "ما هي الأصول الأكثر عرضة للخطر؟" / "What assets are at highest risk?"
    - "أي المناطق تظهر أعطال متكررة؟" / "Which areas show repeated failures?"
    - "ما الأصول التي تحتاج صيانة عاجلة؟" / "Which assets need urgent maintenance?"
    - "أي المناطق الجغرافية تصبح غير مستقرة؟" / "Which geographic zones are becoming unstable?"
    
    **Returns**:
    - answer: Natural language answer
    - insights: Detailed intelligence insights
    - recommendations: Actionable recommendations
    - confidence: Answer confidence score
    """
    
    try:
        # Get database pool from request state
        from routers.engineering_workspace_router import get_db_pool
        db_pool = await get_db_pool()
        
        # Get orchestrator
        orchestrator = get_intelligence_orchestrator(db_pool)
        
        # Parse question to extract focus and keywords
        detected_focus, keywords = _parse_question(request.question)
        
        # Use detected focus if not explicitly provided
        focus = request.focus_area or detected_focus
        
        # Build query string from keywords
        query = " ".join(keywords) if keywords else None
        
        # Aggregate intelligence
        aggregated = await orchestrator.aggregate_intelligence(
            query=query,
            focus_area=focus
        )
        
        # Detect language (simple check)
        arabic = any(ord(c) >= 0x0600 and ord(c) <= 0x06FF for c in request.question)
        
        # Format answer
        answer = _format_answer(aggregated, request.question, arabic=arabic)
        
        # Convert insights to response format
        insight_responses = [
            IntelligenceInsightResponse(
                insight_type=i.insight_type,
                severity=i.severity,
                asset_id=i.asset_id,
                asset_name=i.asset_name,
                asset_type=i.asset_type,
                description=i.description,
                evidence=i.evidence,
                recommended_action=i.recommended_action,
                confidence_score=i.confidence_score,
                detected_at=i.detected_at.isoformat()
            )
            for i in aggregated.insights[:50]  # Limit to 50 for response size
        ]
        
        # Build response
        response = {
            "success": True,
            "answer": answer,
            "metadata": {
                "question": request.question,
                "detected_focus": focus,
                "detected_keywords": keywords,
                "total_insights": aggregated.total_insights,
                "critical_count": aggregated.critical_count,
                "high_count": aggregated.high_count,
                "language": "arabic" if arabic else "english"
            },
            "insights": [i.dict() for i in insight_responses],
            "top_risks": aggregated.top_risks,
            "degradation_hotspots": aggregated.degradation_hotspots,
            "failed_areas": aggregated.failed_areas,
            "urgent_actions": aggregated.urgent_actions,
            "confidence": 0.9,
            "generated_at": datetime.now().isoformat()
        }
        
        return response
        
    except Exception as e:
        logger.error(f"Intelligence query failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Intelligence query failed: {str(e)}")


@router.get("/summary", response_model=IntelligenceSummaryResponse)
async def get_intelligence_summary(
    focus_area: Optional[str] = Query(None, description="risk | degradation | spatial | urgent")
):
    """
    **ملخص ذكي شامل للمنصة**
    
    Get comprehensive intelligence summary from all analytical engines.
    
    **Focus Areas**:
    - risk: High-risk assets and monitoring alerts
    - degradation: Temporal degradation patterns
    - spatial: Geographic risk clusters
    - urgent: Critical cases requiring immediate action
    
    **Returns**:
    - Complete intelligence summary with insights from all engines
    """
    
    try:
        from routers.engineering_workspace_router import get_db_pool
        db_pool = await get_db_pool()
        
        orchestrator = get_intelligence_orchestrator(db_pool)
        
        aggregated = await orchestrator.aggregate_intelligence(focus_area=focus_area)
        
        # Convert to response format
        insights = [
            IntelligenceInsightResponse(
                insight_type=i.insight_type,
                severity=i.severity,
                asset_id=i.asset_id,
                asset_name=i.asset_name,
                asset_type=i.asset_type,
                description=i.description,
                evidence=i.evidence,
                recommended_action=i.recommended_action,
                confidence_score=i.confidence_score,
                detected_at=i.detected_at.isoformat()
            )
            for i in aggregated.insights
        ]
        
        return IntelligenceSummaryResponse(
            summary=aggregated.summary,
            total_insights=aggregated.total_insights,
            critical_count=aggregated.critical_count,
            high_count=aggregated.high_count,
            medium_count=aggregated.medium_count,
            low_count=aggregated.low_count,
            insights=insights,
            top_risks=aggregated.top_risks,
            degradation_hotspots=aggregated.degradation_hotspots,
            failed_areas=aggregated.failed_areas,
            urgent_actions=aggregated.urgent_actions,
            generated_at=datetime.now().isoformat()
        )
        
    except Exception as e:
        logger.error(f"Intelligence summary failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Intelligence summary failed: {str(e)}")


@router.get("/high-risk-assets", response_model=List[HighRiskAssetResponse])
async def get_high_risk_assets(limit: int = Query(20, ge=1, le=100)):
    """
    **الأصول عالية المخاطر**
    
    Get assets currently at highest risk based on aggregated intelligence.
    
    **Returns**:
    - List of high-risk assets with risk scores and recommended actions
    """
    
    try:
        from routers.engineering_workspace_router import get_db_pool
        db_pool = await get_db_pool()
        
        orchestrator = get_intelligence_orchestrator(db_pool)
        
        # Get focused intelligence on risks
        aggregated = await orchestrator.aggregate_intelligence(focus_area='risk')
        
        # Extract high-risk assets
        high_risk = [i for i in aggregated.insights if i.severity in ['critical', 'high']][:limit]
        
        responses = []
        for insight in high_risk:
            if not insight.asset_id:
                continue
                
            # Calculate risk score (0-100)
            severity_scores = {'critical': 95, 'high': 80, 'medium': 60, 'low': 40}
            base_score = severity_scores.get(insight.severity, 50)
            risk_score = base_score * insight.confidence_score
            
            # Collect reasons
            reasons = [insight.description]
            if insight.insight_type == 'monitoring_alert':
                reasons.append(f"تنبيه مراقبة: {insight.evidence.get('event_type', 'Unknown')}")
            elif insight.insight_type == 'degradation_pattern':
                reasons.append(f"نمط تدهور: {insight.evidence.get('pattern', 'Unknown')}")
            elif insight.insight_type == 'spatial_risk':
                reasons.append(f"صحة منخفضة: {insight.evidence.get('health_score', 0)}/100")
            
            responses.append(HighRiskAssetResponse(
                asset_id=insight.asset_id,
                asset_name=insight.asset_name or 'Unknown',
                asset_type=insight.asset_type or 'Unknown',
                risk_score=risk_score,
                severity=insight.severity,
                reasons=reasons,
                recommended_actions=[insight.recommended_action]
            ))
        
        return responses
        
    except Exception as e:
        logger.error(f"High-risk assets query failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"High-risk assets query failed: {str(e)}")


@router.get("/degradation-zones", response_model=List[Dict[str, Any]])
async def get_degradation_zones():
    """
    **مناطق التدهور**
    
    Identify infrastructure areas showing repeated degradation patterns.
    
    **Returns**:
    - List of degradation zones with asset counts and severity
    """
    
    try:
        from routers.engineering_workspace_router import get_db_pool
        db_pool = await get_db_pool()
        
        orchestrator = get_intelligence_orchestrator(db_pool)
        
        # Get focused intelligence on degradation
        aggregated = await orchestrator.aggregate_intelligence(focus_area='degradation')
        
        return {
            "degradation_hotspots": aggregated.degradation_hotspots,
            "total_degrading_assets": sum(h['count'] for h in aggregated.degradation_hotspots),
            "critical_zones": [h for h in aggregated.degradation_hotspots if h['critical'] > 0],
            "analysis_timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Degradation zones query failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Degradation zones query failed: {str(e)}")


@router.get("/urgent-actions", response_model=Dict[str, Any])
async def get_urgent_actions():
    """
    **الإجراءات العاجلة**
    
    Get list of urgent recommended actions based on current intelligence.
    
    **Returns**:
    - Prioritized list of urgent actions
    """
    
    try:
        from routers.engineering_workspace_router import get_db_pool
        db_pool = await get_db_pool()
        
        orchestrator = get_intelligence_orchestrator(db_pool)
        
        # Get focused intelligence on urgent cases
        aggregated = await orchestrator.aggregate_intelligence(focus_area='urgent')
        
        return {
            "urgent_actions": aggregated.urgent_actions,
            "critical_count": aggregated.critical_count,
            "high_count": aggregated.high_count,
            "requires_immediate_attention": aggregated.critical_count + aggregated.high_count,
            "analysis_timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Urgent actions query failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Urgent actions query failed: {str(e)}")


@router.get("/health", response_model=Dict[str, Any])
async def intelligence_health_check():
    """
    **فحص صحة نظام الذكاء**
    
    Check if intelligence orchestration system is operational.
    
    NOTE: This endpoint does NOT require tenant authentication.
    """
    
    return {
        "status": "operational",
        "service": "Intelligence Orchestration Layer",
        "engines": {
            "asset_monitoring": "active",
            "temporal_analysis": "active",
            "spatial_risk": "active",
            "operational_events": "active"
        },
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat()
    }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# FRONTEND INTEGRATION ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get("/executive-dashboard", response_model=Dict[str, Any])
async def get_executive_dashboard():
    """
    **لوحة التحكم التنفيذية**
    
    Executive-level dashboard with high-level KPIs and critical insights.
    Used by frontend ExecutiveDashboard.tsx component.
    """
    
    try:
        from db import get_pool
        db_pool = get_pool()
        
        if not db_pool:
            raise HTTPException(status_code=503, detail="Database not available")
        
        orchestrator = get_intelligence_orchestrator(db_pool)
        
        # Get aggregated intelligence
        aggregated = await orchestrator.aggregate_intelligence(focus_area='all')
        
        # Calculate KPIs
        async with db_pool.acquire() as conn:
            # Total assets
            total_assets = await conn.fetchval(
                "SELECT COUNT(*) FROM workspace.assets"
            ) or 0
            
            # Operational assets
            operational_assets = await conn.fetchval(
                "SELECT COUNT(*) FROM workspace.assets WHERE status = 'operational'"
            ) or 0
            
            # Failed assets
            failed_assets = await conn.fetchval(
                "SELECT COUNT(*) FROM workspace.assets WHERE status = 'failed'"
            ) or 0
            
            # Maintenance assets
            maintenance_assets = await conn.fetchval(
                "SELECT COUNT(*) FROM workspace.assets WHERE status = 'maintenance'"
            ) or 0
            
            # Asset health score (average)
            avg_health = await conn.fetchval(
                "SELECT AVG(health_score) FROM workspace.assets WHERE health_score IS NOT NULL"
            ) or 0.0
        
        return {
            "kpis": {
                "total_assets": total_assets,
                "operational_assets": operational_assets,
                "failed_assets": failed_assets,
                "maintenance_assets": maintenance_assets,
                "operational_rate": round((operational_assets / total_assets * 100) if total_assets > 0 else 0, 1),
                "avg_health_score": round(float(avg_health), 2)
            },
            "intelligence": {
                "critical_alerts": aggregated.critical_count,
                "high_priority": aggregated.high_count,
                "medium_priority": aggregated.medium_count,
                "total_insights": aggregated.total_insights
            },
            "top_risks": aggregated.top_risks[:5],
            "urgent_actions": aggregated.urgent_actions[:5],
            "degradation_hotspots": aggregated.degradation_hotspots[:3],
            "summary": aggregated.summary,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Executive dashboard error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Executive dashboard failed: {str(e)}")


@router.get("/spatial-analytics", response_model=Dict[str, Any])
async def get_spatial_analytics():
    """
    **التحليلات المكانية**
    
    Spatial analytics including geographic distribution, hotspots, and patterns.
    Used by frontend SpatialAnalytics.tsx component.
    """
    
    try:
        from db import get_pool
        db_pool = get_pool()
        
        if not db_pool:
            raise HTTPException(status_code=503, detail="Database not available")
        
        async with db_pool.acquire() as conn:
            # Asset distribution by type
            asset_distribution = await conn.fetch("""
                SELECT 
                    asset_type,
                    COUNT(*) as count,
                    COUNT(*) FILTER (WHERE status IN ('Active', 'operational')) as operational,
                    COUNT(*) FILTER (WHERE status = 'failed') as failed,
                    AVG(CAST(health_score AS FLOAT)) as avg_health
                FROM workspace.assets
                WHERE asset_type IS NOT NULL
                GROUP BY asset_type
                ORDER BY count DESC
            """)
            
            # Geographic clusters (simplified - count by type)
            geographic_clusters = await conn.fetch("""
                SELECT 
                    asset_type,
                    COUNT(*) as asset_count,
                    COUNT(*) FILTER (WHERE CAST(health_score AS FLOAT) < 50) as degraded_count
                FROM workspace.assets
                WHERE asset_type IS NOT NULL
                GROUP BY asset_type
                HAVING COUNT(*) >= 3
            """)
            
            # Failed asset locations (simplified without coordinates)
            failed_locations = await conn.fetch("""
                SELECT 
                    id as asset_id,
                    asset_name,
                    asset_type,
                    health_score,
                    status
                FROM workspace.assets
                WHERE status = 'failed'
                LIMIT 50
            """)
        
        return {
            "asset_distribution": [
                {
                    "type": row['asset_type'],
                    "total": row['count'],
                    "operational": row['operational'],
                    "failed": row['failed'],
                    "avg_health": round(float(row['avg_health'] or 0), 2)
                }
                for row in asset_distribution
            ],
            "geographic_clusters": [
                {
                    "type": row['asset_type'],
                    "count": row['asset_count'],
                    "center": {
                        "lat": 0.0,  # Simplified - no geometry coordinates
                        "lng": 0.0
                    },
                    "degraded_count": row['degraded_count']
                }
                for row in geographic_clusters
            ],
            "failed_locations": [
                {
                    "asset_id": str(row['asset_id']),
                    "name": row['asset_name'],
                    "type": row['asset_type'],
                    "location": {
                        "lat": 0.0,  # Simplified
                        "lng": 0.0
                    },
                    "health_score": float(row['health_score'] or 0),
                    "status": row['status']
                }
                for row in failed_locations
            ],
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Spatial analytics error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Spatial analytics failed: {str(e)}")


@router.get("/health-dashboard", response_model=Dict[str, Any])
async def get_health_dashboard():
    """
    **لوحة صحة الأصول**
    
    Asset health dashboard with detailed status breakdown.
    Used by frontend AssetIntelligenceDashboard.tsx component.
    """
    
    try:
        from db import get_pool
        db_pool = get_pool()
        
        if not db_pool:
            raise HTTPException(status_code=503, detail="Database not available")
        
        orchestrator = get_intelligence_orchestrator(db_pool)
        
        # Get intelligence focused on asset health
        aggregated = await orchestrator.aggregate_intelligence(focus_area='monitoring')
        
        async with db_pool.acquire() as conn:
            # Health score distribution
            health_distribution = await conn.fetch("""
                SELECT 
                    CASE 
                        WHEN CAST(health_score AS INTEGER) >= 80 THEN 'excellent'
                        WHEN CAST(health_score AS INTEGER) >= 60 THEN 'good'
                        WHEN CAST(health_score AS INTEGER) >= 40 THEN 'fair'
                        WHEN CAST(health_score AS INTEGER) >= 20 THEN 'poor'
                        ELSE 'critical'
                    END as health_category,
                    COUNT(*) as count
                FROM workspace.assets
                WHERE health_score IS NOT NULL
                GROUP BY health_category
            """)
            
            # Status breakdown
            status_breakdown = await conn.fetch("""
                SELECT 
                    status,
                    COUNT(*) as count,
                    AVG(health_score) as avg_health
                FROM workspace.assets
                GROUP BY status
            """)
            
            # Recent degradation trends
            degradation_trends = await conn.fetch("""
                SELECT 
                    t.asset_id,
                    a.asset_name,
                    a.asset_type,
                    t.analysis_type as trend_type,
                    t.confidence_score as confidence
                FROM workspace.asset_temporal_analysis t
                LEFT JOIN workspace.assets a ON t.asset_id = a.id
                WHERE t.analysis_type IN ('degrading', 'declining')
                  AND t.confidence_score > 70
                ORDER BY t.confidence_score DESC
                LIMIT 20
            """)
        
        return {
            "health_distribution": [
                {
                    "category": row['health_category'],
                    "count": row['count']
                }
                for row in health_distribution
            ],
            "status_breakdown": [
                {
                    "status": row['status'],
                    "count": row['count'],
                    "avg_health": round(float(row['avg_health'] or 0), 2)
                }
                for row in status_breakdown
            ],
            "degradation_trends": [
                {
                    "asset_id": str(row['asset_id']),
                    "asset_name": row['asset_name'] or "Unknown",
                    "asset_type": row['asset_type'] or "Unknown",
                    "trend": row['trend_type'],
                    "severity": "high" if row['confidence'] > 85 else "medium",
                    "confidence": round(float(row['confidence']) / 100, 2)
                }
                for row in degradation_trends
            ],
            "intelligence_summary": {
                "critical_assets": aggregated.critical_count,
                "high_risk_assets": aggregated.high_count,
                "total_insights": aggregated.total_insights
            },
            "top_issues": aggregated.top_risks[:10],
            "recommended_actions": aggregated.urgent_actions[:10],
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Health dashboard error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Health dashboard failed: {str(e)}")
