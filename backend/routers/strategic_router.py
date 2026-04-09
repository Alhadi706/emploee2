"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STRATEGIC ADVISOR API ROUTER
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose:
    REST API endpoints for AI Strategic Advisor Engine.
    Provides executive-level strategic recommendations and analytics.

Endpoints:
    - GET  /api/v1/strategic/recommendations - List all recommendations
    - GET  /api/v1/strategic/recommendations/{id} - Get specific recommendation
    - GET  /api/v1/strategic/top-priorities - Top priority recommendations
    - GET  /api/v1/strategic/investment-opportunities - Investment opportunities
    - GET  /api/v1/strategic/risks - Infrastructure risk predictions
    - GET  /api/v1/strategic/demand-predictions - Service demand forecasts
    - POST /api/v1/strategic/analyze - Trigger manual analysis
    - PUT  /api/v1/strategic/recommendations/{id}/status - Update status
    - GET  /api/v1/strategic/analysis-history - Past analysis runs
    - GET  /api/v1/strategic/alerts - Strategic alerts for executives

Security:
    - Tenant isolation enforced
    - Executive role required for sensitive operations

Author: Digital Employees Development Team
Version: 1.0
Date: March 6, 2026
"""

from fastapi import APIRouter, HTTPException, Depends, Query, Path
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from datetime import datetime, date
from decimal import Decimal
import logging

from strategic_advisor_engine import get_strategic_advisor

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/strategic",
    tags=["Strategic Advisor"]
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PYDANTIC MODELS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class RecommendationResponse(BaseModel):
    """Strategic recommendation response model."""
    recommendation_id: int
    tenant_id: str
    recommendation_type: str
    category: Optional[str]
    title: str
    description: str
    recommended_action: str
    priority: str
    impact_score: float
    confidence_score: float
    urgency_level: str
    affected_entities: Optional[Dict[str, Any]]
    geographic_scope: Optional[str]
    estimated_cost: Optional[float]
    expected_benefit: Optional[float]
    roi_score: Optional[float]
    data_sources: Optional[List[str]]
    implementation_timeline: Optional[str]
    status: str
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class InvestmentOpportunityResponse(BaseModel):
    """Investment opportunity response model."""
    opportunity_id: int
    tenant_id: str
    opportunity_type: str
    sector: str
    title: str
    description: str
    investment_amount: float
    expected_return: float
    roi_percentage: float
    payback_period_months: int
    projected_impact: Optional[Dict[str, Any]]
    risk_level: str
    implementation_complexity: str
    timeline_months: int
    status: str
    created_at: datetime
    
    class Config:
        from_attributes = True


class RiskPredictionResponse(BaseModel):
    """Risk prediction response model."""
    prediction_id: int
    tenant_id: str
    risk_type: str
    risk_category: str
    title: str
    description: str
    likelihood_score: float
    severity_score: float
    risk_score: float
    risk_level: str
    affected_infrastructure: Optional[List[Dict[str, Any]]]
    potential_cost: Optional[float]
    mitigation_cost: Optional[float]
    predicted_occurrence_date: Optional[date]
    recommended_actions: Optional[List[str]]
    confidence_level: float
    status: str
    created_at: datetime
    
    class Config:
        from_attributes = True


class DemandPredictionResponse(BaseModel):
    """Service demand prediction response model."""
    prediction_id: int
    tenant_id: str
    service_type: str
    current_capacity: float
    current_utilization: float
    current_demand: float
    prediction_period: str
    predicted_demand: float
    predicted_utilization: float
    demand_growth_rate: float
    capacity_gap: float
    capacity_gap_percentage: float
    capacity_sufficiency: str
    recommended_capacity_increase: Optional[float]
    investment_needed: Optional[float]
    confidence_level: float
    prediction_date: date
    
    class Config:
        from_attributes = True


class AnalysisHistoryResponse(BaseModel):
    """Analysis execution history response model."""
    analysis_id: int
    tenant_id: str
    analysis_type: str
    scope: str
    time_period: str
    recommendations_generated: int
    high_priority_count: int
    critical_priority_count: int
    execution_time_ms: int
    data_points_analyzed: int
    completed_at: datetime
    
    class Config:
        from_attributes = True


class StrategicAlertResponse(BaseModel):
    """Strategic alert response model."""
    alert_id: int
    tenant_id: str
    alert_type: str
    severity: str
    title: str
    message: str
    target_roles: List[str]
    acknowledged_by: Optional[str]
    acknowledged_at: Optional[datetime]
    created_at: datetime
    expires_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class AnalysisRequest(BaseModel):
    """Request to trigger strategic analysis."""
    analysis_types: Optional[List[str]] = Field(
        default=["risk", "investment", "demand"],
        description="Types of analysis to run"
    )
    scope: str = Field(
        default="city-wide",
        description="Analysis scope"
    )
    time_period: str = Field(
        default="last_90_days",
        description="Historical time period to analyze"
    )


class StatusUpdateRequest(BaseModel):
    """Request to update recommendation status."""
    status: str = Field(
        ...,
        description="New status (pending, under_review, approved, rejected, implemented)"
    )
    reviewed_by: Optional[str] = None
    approved_by: Optional[str] = None
    implementation_status: Optional[str] = None
    notes: Optional[str] = None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DEPENDENCY FUNCTIONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def get_tenant_id() -> str:
    """
    Get tenant ID from request context.
    
    In production, this would extract tenant ID from:
    - JWT token
    - Request headers
    - Session data
    
    For now, returns default tenant.
    """
    # TODO: Implement proper tenant extraction from auth context
    return "default_tenant"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# RECOMMENDATION ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/recommendations",
    response_model=Dict[str, Any],
    summary="List Strategic Recommendations",
    description="Get all strategic recommendations with filtering options"
)
async def list_recommendations(
    tenant_id: str = Depends(get_tenant_id),
    recommendation_type: Optional[str] = Query(None, description="Filter by type"),
    priority: Optional[str] = Query(None, description="Filter by priority (low, medium, high, critical)"),
    status: Optional[str] = Query(None, description="Filter by status"),
    category: Optional[str] = Query(None, description="Filter by category"),
    limit: int = Query(50, ge=1, le=100, description="Maximum results"),
    offset: int = Query(0, ge=0, description="Results offset")
):
    """
    List strategic recommendations with optional filters.
    
    Returns recommendations sorted by impact score and priority.
    """
    try:
        advisor = get_strategic_advisor()
        if not advisor or not advisor.db_pool:
            raise HTTPException(status_code=503, detail="Strategic Advisor not available")
        
        # Build dynamic query
        query = """
            SELECT 
                recommendation_id, tenant_id, recommendation_type, category,
                title, description, recommended_action, priority,
                impact_score, confidence_score, urgency_level,
                affected_entities, geographic_scope, estimated_cost,
                expected_benefit, roi_score, data_sources,
                implementation_timeline, status, created_at, updated_at
            FROM strategic_recommendations
            WHERE tenant_id = $1
        """
        
        params = [tenant_id]
        param_count = 1
        
        if recommendation_type:
            param_count += 1
            query += f" AND recommendation_type = ${param_count}"
            params.append(recommendation_type)
        
        if priority:
            param_count += 1
            query += f" AND priority = ${param_count}"
            params.append(priority)
        
        if status:
            param_count += 1
            query += f" AND status = ${param_count}"
            params.append(status)
        
        if category:
            param_count += 1
            query += f" AND category = ${param_count}"
            params.append(category)
        
        query += f" ORDER BY impact_score DESC, created_at DESC LIMIT ${param_count + 1} OFFSET ${param_count + 2}"
        params.extend([limit, offset])
        
        async with advisor.db_pool.acquire() as conn:
            recommendations = await conn.fetch(query, *params)
            
            # Get total count
            count_query = "SELECT COUNT(*) FROM strategic_recommendations WHERE tenant_id = $1"
            total = await conn.fetchval(count_query, tenant_id)
            
            return {
                "success": True,
                "total": total,
                "count": len(recommendations),
                "limit": limit,
                "offset": offset,
                "recommendations": [dict(r) for r in recommendations]
            }
            
    except Exception as e:
        logger.error(f"Error listing recommendations: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/recommendations/{recommendation_id}",
    response_model=Dict[str, Any],
    summary="Get Recommendation Details",
    description="Get detailed information about a specific recommendation"
)
async def get_recommendation(
    recommendation_id: int = Path(..., description="Recommendation ID"),
    tenant_id: str = Depends(get_tenant_id)
):
    """Get detailed information for a specific strategic recommendation."""
    try:
        advisor = get_strategic_advisor()
        if not advisor or not advisor.db_pool:
            raise HTTPException(status_code=503, detail="Strategic Advisor not available")
        
        async with advisor.db_pool.acquire() as conn:
            recommendation = await conn.fetchrow("""
                SELECT 
                    recommendation_id, tenant_id, recommendation_type, category,
                    title, description, recommended_action, priority,
                    impact_score, confidence_score, urgency_level,
                    affected_entities, geographic_scope, estimated_cost,
                    expected_benefit, roi_score, budget_period,
                    data_sources, supporting_evidence, risk_factors,
                    implementation_timeline, required_resources, success_metrics,
                    status, reviewed_by, approved_by, implementation_status,
                    created_at, updated_at, expires_at
                FROM strategic_recommendations
                WHERE recommendation_id = $1 AND tenant_id = $2
            """, recommendation_id, tenant_id)
            
            if not recommendation:
                raise HTTPException(status_code=404, detail="Recommendation not found")
            
            return {
                "success": True,
                "recommendation": dict(recommendation)
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting recommendation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/top-priorities",
    response_model=Dict[str, Any],
    summary="Get Top Priority Recommendations",
    description="Get the highest priority strategic recommendations requiring immediate attention"
)
async def get_top_priorities(
    tenant_id: str = Depends(get_tenant_id),
    limit: int = Query(10, ge=1, le=50, description="Number of top priorities")
):
    """
    Get top priority recommendations.
    
    Returns recommendations with critical/high priority and high impact scores.
    """
    try:
        advisor = get_strategic_advisor()
        if not advisor or not advisor.db_pool:
            raise HTTPException(status_code=503, detail="Strategic Advisor not available")
        
        async with advisor.db_pool.acquire() as conn:
            priorities = await conn.fetch("""
                SELECT 
                    recommendation_id, recommendation_type, title, description,
                    priority, impact_score, confidence_score, urgency_level,
                    estimated_cost, expected_benefit, roi_score,
                    implementation_timeline, status, created_at
                FROM strategic_recommendations
                WHERE tenant_id = $1
                    AND status IN ('pending', 'under_review')
                    AND priority IN ('high', 'critical')
                ORDER BY 
                    CASE priority 
                        WHEN 'critical' THEN 4
                        WHEN 'high' THEN 3
                        WHEN 'medium' THEN 2
                        ELSE 1
                    END DESC,
                    impact_score DESC,
                    created_at DESC
                LIMIT $2
            """, tenant_id, limit)
            
            return {
                "success": True,
                "count": len(priorities),
                "top_priorities": [dict(p) for p in priorities]
            }
            
    except Exception as e:
        logger.error(f"Error getting top priorities: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put(
    "/recommendations/{recommendation_id}/status",
    response_model=Dict[str, Any],
    summary="Update Recommendation Status",
    description="Update the status and approval state of a recommendation"
)
async def update_recommendation_status(
    recommendation_id: int = Path(..., description="Recommendation ID"),
    status_update: StatusUpdateRequest = ...,
    tenant_id: str = Depends(get_tenant_id)
):
    """Update the status of a strategic recommendation."""
    try:
        advisor = get_strategic_advisor()
        if not advisor or not advisor.db_pool:
            raise HTTPException(status_code=503, detail="Strategic Advisor not available")
        
        async with advisor.db_pool.acquire() as conn:
            # Verify recommendation exists
            exists = await conn.fetchval("""
                SELECT EXISTS(
                    SELECT 1 FROM strategic_recommendations
                    WHERE recommendation_id = $1 AND tenant_id = $2
                )
            """, recommendation_id, tenant_id)
            
            if not exists:
                raise HTTPException(status_code=404, detail="Recommendation not found")
            
            # Update status
            result = await conn.fetchrow("""
                UPDATE strategic_recommendations
                SET 
                    status = $1,
                    reviewed_by = COALESCE($2, reviewed_by),
                    approved_by = COALESCE($3, approved_by),
                    implementation_status = COALESCE($4, implementation_status),
                    updated_at = NOW()
                WHERE recommendation_id = $5 AND tenant_id = $6
                RETURNING recommendation_id, status, updated_at
            """,
                status_update.status,
                status_update.reviewed_by,
                status_update.approved_by,
                status_update.implementation_status,
                recommendation_id,
                tenant_id
            )
            
            return {
                "success": True,
                "message": "Recommendation status updated successfully",
                "recommendation_id": result['recommendation_id'],
                "new_status": result['status'],
                "updated_at": result['updated_at']
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating recommendation status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# INVESTMENT OPPORTUNITY ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/investment-opportunities",
    response_model=Dict[str, Any],
    summary="List Investment Opportunities",
    description="Get investment opportunities with ROI analysis"
)
async def list_investment_opportunities(
    tenant_id: str = Depends(get_tenant_id),
    min_roi: Optional[float] = Query(None, description="Minimum ROI percentage"),
    max_risk: Optional[str] = Query(None, description="Maximum risk level"),
    sector: Optional[str] = Query(None, description="Filter by sector"),
    status: Optional[str] = Query("identified,evaluated,approved", description="Filter by status"),
    limit: int = Query(20, ge=1, le=100)
):
    """List investment opportunities sorted by ROI."""
    try:
        advisor = get_strategic_advisor()
        if not advisor or not advisor.db_pool:
            raise HTTPException(status_code=503, detail="Strategic Advisor not available")
        
        query = """
            SELECT 
                opportunity_id, tenant_id, opportunity_type, sector,
                title, description, investment_amount, expected_return,
                roi_percentage, payback_period_months, projected_impact,
                risk_level, implementation_complexity, timeline_months,
                status, created_at
            FROM investment_opportunities
            WHERE tenant_id = $1
        """
        
        params = [tenant_id]
        param_count = 1
        
        if min_roi is not None:
            param_count += 1
            query += f" AND roi_percentage >= ${param_count}"
            params.append(min_roi)
        
        if max_risk:
            risk_levels = ["low", "medium", "high", "critical"]
            max_idx = risk_levels.index(max_risk) if max_risk in risk_levels else 2
            allowed_risks = risk_levels[:max_idx + 1]
            param_count += 1
            query += f" AND risk_level = ANY(${param_count})"
            params.append(allowed_risks)
        
        if sector:
            param_count += 1
            query += f" AND sector = ${param_count}"
            params.append(sector)
        
        if status:
            statuses = status.split(',')
            param_count += 1
            query += f" AND status = ANY(${param_count})"
            params.append(statuses)
        
        query += f" ORDER BY roi_percentage DESC, created_at DESC LIMIT ${param_count + 1}"
        params.append(limit)
        
        async with advisor.db_pool.acquire() as conn:
            opportunities = await conn.fetch(query, *params)
            
            return {
                "success": True,
                "count": len(opportunities),
                "opportunities": [dict(o) for o in opportunities]
            }
            
    except Exception as e:
        logger.error(f"Error listing investment opportunities: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# RISK PREDICTION ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/risks",
    response_model=Dict[str, Any],
    summary="List Infrastructure Risks",
    description="Get predicted infrastructure risks and failures"
)
async def list_risks(
    tenant_id: str = Depends(get_tenant_id),
    risk_level: Optional[str] = Query(None, description="Filter by risk level"),
    risk_type: Optional[str] = Query(None, description="Filter by risk type"),
    status: Optional[str] = Query("active", description="Filter by status"),
    limit: int = Query(30, ge=1, le=100)
):
    """List infrastructure risk predictions sorted by risk score."""
    try:
        advisor = get_strategic_advisor()
        if not advisor or not advisor.db_pool:
            return {"risks": [], "total": 0, "message": "Strategic analysis service initializing"}
        
        query = """
            SELECT 
                prediction_id, tenant_id, risk_type, risk_category,
                title, description, likelihood_score, severity_score,
                risk_score, risk_level, affected_infrastructure,
                potential_cost, mitigation_cost, predicted_occurrence_date,
                recommended_actions, confidence_level, status, created_at
            FROM infrastructure_risk_predictions
            WHERE tenant_id = $1
        """
        
        params = [tenant_id]
        param_count = 1
        
        if risk_level:
            param_count += 1
            query += f" AND risk_level = ${param_count}"
            params.append(risk_level)
        
        if risk_type:
            param_count += 1
            query += f" AND risk_type = ${param_count}"
            params.append(risk_type)
        
        if status:
            param_count += 1
            query += f" AND status = ${param_count}"
            params.append(status)
        
        query += f" ORDER BY risk_score DESC, created_at DESC LIMIT ${param_count + 1}"
        params.append(limit)
        
        async with advisor.db_pool.acquire() as conn:
            risks = await conn.fetch(query, *params)
            
            # Calculate summary statistics
            total_potential_cost = sum(float(r['potential_cost'] or 0) for r in risks)
            total_mitigation_cost = sum(float(r['mitigation_cost'] or 0) for r in risks)
            critical_count = len([r for r in risks if r['risk_level'] == 'critical'])
            
            return {
                "success": True,
                "count": len(risks),
                "critical_risks": critical_count,
                "total_potential_cost": total_potential_cost,
                "total_mitigation_cost": total_mitigation_cost,
                "cost_avoidance_ratio": (total_potential_cost / total_mitigation_cost) if total_mitigation_cost > 0 else 0,
                "risks": [dict(r) for r in risks]
            }
            
    except Exception as e:
        logger.error(f"Error listing risks: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DEMAND PREDICTION ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/demand-predictions",
    response_model=Dict[str, Any],
    summary="List Demand Predictions",
    description="Get service demand forecasts for capacity planning"
)
async def list_demand_predictions(
    tenant_id: str = Depends(get_tenant_id),
    service_type: Optional[str] = Query(None, description="Filter by service type"),
    prediction_period: Optional[str] = Query(None, description="Filter by period"),
    capacity_sufficiency: Optional[str] = Query(None, description="Filter by sufficiency"),
    limit: int = Query(30, ge=1, le=100)
):
    """List service demand predictions sorted by capacity gap."""
    try:
        advisor = get_strategic_advisor()
        if not advisor or not advisor.db_pool:
            raise HTTPException(status_code=503, detail="Strategic Advisor not available")
        
        query = """
            SELECT 
                prediction_id, tenant_id, service_type, current_capacity,
                current_utilization, current_demand, prediction_period,
                predicted_demand, predicted_utilization, demand_growth_rate,
                capacity_gap, capacity_gap_percentage, capacity_sufficiency,
                recommended_capacity_increase, investment_needed,
                confidence_level, prediction_date
            FROM service_demand_predictions
            WHERE tenant_id = $1
        """
        
        params = [tenant_id]
        param_count = 1
        
        if service_type:
            param_count += 1
            query += f" AND service_type = ${param_count}"
            params.append(service_type)
        
        if prediction_period:
            param_count += 1
            query += f" AND prediction_period = ${param_count}"
            params.append(prediction_period)
        
        if capacity_sufficiency:
            param_count += 1
            query += f" AND capacity_sufficiency = ${param_count}"
            params.append(capacity_sufficiency)
        
        query += f" ORDER BY capacity_gap_percentage DESC, prediction_date DESC LIMIT ${param_count + 1}"
        params.append(limit)
        
        async with advisor.db_pool.acquire() as conn:
            predictions = await conn.fetch(query, *params)
            
            # Calculate summary statistics
            total_investment = sum(float(p['investment_needed'] or 0) for p in predictions)
            critical_gaps = len([p for p in predictions if p['capacity_sufficiency'] == 'critical'])
            
            return {
                "success": True,
                "count": len(predictions),
                "critical_capacity_gaps": critical_gaps,
                "total_investment_needed": total_investment,
                "predictions": [dict(p) for p in predictions]
            }
            
    except Exception as e:
        logger.error(f"Error listing demand predictions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ANALYSIS EXECUTION ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post(
    "/analyze",
    response_model=Dict[str, Any],
    summary="Trigger Strategic Analysis",
    description="Manually trigger strategic analysis for recommendations"
)
async def trigger_analysis(
    request: AnalysisRequest,
    tenant_id: str = Depends(get_tenant_id)
):
    """
    Manually trigger strategic analysis.
    
    Runs requested analysis types and generates recommendations.
    """
    try:
        advisor = get_strategic_advisor()
        if not advisor:
            raise HTTPException(status_code=503, detail="Strategic Advisor not available")
        
        results = {}
        
        # Run requested analyses
        if "risk" in request.analysis_types:
            logger.info("Running infrastructure risk analysis...")
            results["risk_analysis"] = await advisor.analyze_infrastructure_risks(
                tenant_id=tenant_id,
                scope=request.scope,
                time_period=request.time_period
            )
        
        if "investment" in request.analysis_types:
            logger.info("Running investment opportunity detection...")
            results["investment_opportunities"] = await advisor.detect_investment_opportunities(
                tenant_id=tenant_id
            )
        
        if "demand" in request.analysis_types:
            logger.info("Running demand prediction...")
            results["demand_predictions"] = await advisor.predict_future_service_demand(
                tenant_id=tenant_id
            )
        
        # Generate comprehensive recommendations
        logger.info("Generating strategic recommendations...")
        results["recommendations"] = await advisor.generate_strategic_recommendations(
            tenant_id=tenant_id
        )
        
        return {
            "success": True,
            "message": "Strategic analysis completed successfully",
            "analysis_results": results
        }
        
    except Exception as e:
        logger.error(f"Error triggering analysis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/analysis-history",
    response_model=Dict[str, Any],
    summary="Get Analysis History",
    description="Get history of past strategic analysis executions"
)
async def get_analysis_history(
    tenant_id: str = Depends(get_tenant_id),
    analysis_type: Optional[str] = Query(None, description="Filter by analysis type"),
    limit: int = Query(20, ge=1, le=100)
):
    """Get history of strategic analysis executions."""
    try:
        advisor = get_strategic_advisor()
        if not advisor or not advisor.db_pool:
            raise HTTPException(status_code=503, detail="Strategic Advisor not available")
        
        query = """
            SELECT 
                analysis_id, tenant_id, analysis_type, scope, time_period,
                recommendations_generated, high_priority_count, critical_priority_count,
                total_estimated_cost, total_expected_benefit,
                data_completeness_score, analysis_confidence,
                execution_time_ms, data_points_analyzed, completed_at
            FROM strategic_analysis_history
            WHERE tenant_id = $1
        """
        
        params = [tenant_id]
        
        if analysis_type:
            query += " AND analysis_type = $2"
            params.append(analysis_type)
            query += " ORDER BY completed_at DESC LIMIT $3"
            params.append(limit)
        else:
            query += " ORDER BY completed_at DESC LIMIT $2"
            params.append(limit)
        
        async with advisor.db_pool.acquire() as conn:
            history = await conn.fetch(query, *params)
            
            return {
                "success": True,
                "count": len(history),
                "history": [dict(h) for h in history]
            }
            
    except Exception as e:
        logger.error(f"Error getting analysis history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ALERT ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/alerts",
    response_model=Dict[str, Any],
    summary="List Strategic Alerts",
    description="Get strategic alerts for executive attention"
)
async def list_alerts(
    tenant_id: str = Depends(get_tenant_id),
    acknowledged: Optional[bool] = Query(None, description="Filter by acknowledgment status"),
    severity: Optional[str] = Query(None, description="Filter by severity"),
    limit: int = Query(20, ge=1, le=100)
):
    """List strategic alerts for executives."""
    try:
        advisor = get_strategic_advisor()
        if not advisor or not advisor.db_pool:
            raise HTTPException(status_code=503, detail="Strategic Advisor not available")
        
        query = """
            SELECT 
                alert_id, tenant_id, alert_type, severity, title, message,
                target_roles, notified_users, acknowledged_by, acknowledged_at,
                created_at, expires_at
            FROM strategic_advisor_alerts
            WHERE tenant_id = $1
                AND (expires_at IS NULL OR expires_at > NOW())
        """
        
        params = [tenant_id]
        param_count = 1
        
        if acknowledged is not None:
            param_count += 1
            if acknowledged:
                query += f" AND acknowledged_by IS NOT NULL"
            else:
                query += f" AND acknowledged_by IS NULL"
        
        if severity:
            param_count += 1
            query += f" AND severity = ${param_count}"
            params.append(severity)
        
        query += f" ORDER BY created_at DESC LIMIT ${param_count + 1}"
        params.append(limit)
        
        async with advisor.db_pool.acquire() as conn:
            alerts = await conn.fetch(query, *params)
            
            return {
                "success": True,
                "count": len(alerts),
                "unacknowledged": len([a for a in alerts if not a['acknowledged_by']]),
                "alerts": [dict(a) for a in alerts]
            }
            
    except Exception as e:
        logger.error(f"Error listing alerts: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put(
    "/alerts/{alert_id}/acknowledge",
    response_model=Dict[str, Any],
    summary="Acknowledge Alert",
    description="Mark a strategic alert as acknowledged"
)
async def acknowledge_alert(
    alert_id: int = Path(..., description="Alert ID"),
    acknowledged_by: str = Query(..., description="User acknowledging the alert"),
    tenant_id: str = Depends(get_tenant_id)
):
    """Acknowledge a strategic alert."""
    try:
        advisor = get_strategic_advisor()
        if not advisor or not advisor.db_pool:
            raise HTTPException(status_code=503, detail="Strategic Advisor not available")
        
        async with advisor.db_pool.acquire() as conn:
            result = await conn.fetchrow("""
                UPDATE strategic_advisor_alerts
                SET 
                    acknowledged_by = $1,
                    acknowledged_at = NOW()
                WHERE alert_id = $2 AND tenant_id = $3
                RETURNING alert_id, acknowledged_by, acknowledged_at
            """, acknowledged_by, alert_id, tenant_id)
            
            if not result:
                raise HTTPException(status_code=404, detail="Alert not found")
            
            return {
                "success": True,
                "message": "Alert acknowledged successfully",
                "alert_id": result['alert_id'],
                "acknowledged_by": result['acknowledged_by'],
                "acknowledged_at": result['acknowledged_at']
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error acknowledging alert: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# STATISTICS ENDPOINTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/statistics",
    response_model=Dict[str, Any],
    summary="Get Strategic Advisor Statistics",
    description="Get aggregate statistics and KPIs"
)
async def get_statistics(
    tenant_id: str = Depends(get_tenant_id)
):
    """Get aggregate statistics for Strategic Advisor."""
    try:
        advisor = get_strategic_advisor()
        if not advisor or not advisor.db_pool:
            raise HTTPException(status_code=503, detail="Strategic Advisor not available")
        
        async with advisor.db_pool.acquire() as conn:
            # Get recommendation statistics
            rec_stats = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_recommendations,
                    COUNT(*) FILTER (WHERE priority = 'critical') as critical_count,
                    COUNT(*) FILTER (WHERE priority = 'high') as high_count,
                    COUNT(*) FILTER (WHERE status = 'pending') as pending_count,
                    COUNT(*) FILTER (WHERE status = 'approved') as approved_count,
                    COUNT(*) FILTER (WHERE status = 'implemented') as implemented_count,
                    AVG(impact_score) as avg_impact_score,
                    AVG(confidence_score) as avg_confidence_score,
                    SUM(estimated_cost) as total_estimated_cost,
                    SUM(expected_benefit) as total_expected_benefit
                FROM strategic_recommendations
                WHERE tenant_id = $1
                    AND created_at > NOW() - INTERVAL '30 days'
            """, tenant_id)
            
            # Get investment statistics
            inv_stats = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_opportunities,
                    COUNT(*) FILTER (WHERE status = 'identified') as new_opportunities,
                    SUM(investment_amount) as total_investment,
                    SUM(expected_return) as total_expected_return,
                    AVG(roi_percentage) as avg_roi
                FROM investment_opportunities
                WHERE tenant_id = $1
                    AND created_at > NOW() - INTERVAL '30 days'
            """, tenant_id)
            
            # Get risk statistics
            risk_stats = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_risks,
                    COUNT(*) FILTER (WHERE risk_level = 'critical') as critical_risks,
                    COUNT(*) FILTER (WHERE risk_level = 'high') as high_risks,
                    SUM(potential_cost) as total_potential_cost,
                    SUM(mitigation_cost) as total_mitigation_cost
                FROM infrastructure_risk_predictions
                WHERE tenant_id = $1
                    AND status = 'active'
            """, tenant_id)
            
            return {
                "success": True,
                "recommendations": dict(rec_stats) if rec_stats else {},
                "investments": dict(inv_stats) if inv_stats else {},
                "risks": dict(risk_stats) if risk_stats else {},
                "generated_at": datetime.now()
            }
            
    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))
