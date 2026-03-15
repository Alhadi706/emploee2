"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🧠 AI DECISION INTELLIGENCE ENGINE - REST API ROUTER
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Phase 27: AI Decision Intelligence for Strategic City Management

Provides REST API endpoints for:
✓ GET /decisions - Retrieve AI recommendations
✓ POST /analyze - Request new decision analysis
✓ GET /recommendations - Get recommendations by criteria
✓ POST /feedback - Submit implementation feedback

Author: Digital Platform Team
Version: 1.0.0
Created: March 7, 2026
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

from fastapi import APIRouter, HTTPException, Depends, Query, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, validator
from typing import List, Dict, Any, Optional
from datetime import datetime
from enum import Enum
import logging

# Import AI Decision Engine
from ai_decision_engine import (
    get_ai_decision_engine,
    DecisionModelType,
    RecommendationPriority,
    RecommendationStatus,
    ImpactCategory,
    DecisionInputs
)

# Configure logging
logger = logging.getLogger(__name__)

# ══════════════════════════════════════════════════════════════════════════════
# ROUTER CONFIGURATION
# ══════════════════════════════════════════════════════════════════════════════

router = APIRouter(
    prefix="/ai-decisions",
    tags=["AI Decision Intelligence"],
    responses={
        404: {"description": "Resource not found"},
        500: {"description": "Internal server error"}
    }
)

# ══════════════════════════════════════════════════════════════════════════════
# PYDANTIC MODELS - REQUEST/RESPONSE SCHEMAS
# ══════════════════════════════════════════════════════════════════════════════

# ──────────────────────────────────────────────────────────────────────────────
# Request Models
# ──────────────────────────────────────────────────────────────────────────────

class DecisionAnalysisRequest(BaseModel):
    """Request for new decision analysis"""
    tenant_id: str = Field(..., description="Tenant identifier", min_length=1, max_length=100)
    model_types: List[str] = Field(..., description="Decision models to run", min_items=1)
    input_data: Optional[Dict[str, Any]] = Field(default={}, description="Custom input data")
    context: Optional[Dict[str, Any]] = Field(default={}, description="Analysis context")
    constraints: Optional[Dict[str, Any]] = Field(default={}, description="Constraints and preferences")
    
    @validator('model_types')
    def validate_model_types(cls, v):
        valid_types = [t.value for t in DecisionModelType]
        for model_type in v:
            if model_type not in valid_types:
                raise ValueError(f"Invalid model type: {model_type}. Valid types: {valid_types}")
        return v
    
    class Config:
        schema_extra = {
            "example": {
                "tenant_id": "riyadh_gov",
                "model_types": ["infrastructure_investment", "service_gap_detection"],
                "input_data": {
                    "focus_area": "transportation",
                    "budget_limit": 50000000
                },
                "context": {
                    "planning_horizon": "2025-2030",
                    "priority": "citizen_satisfaction"
                },
                "constraints": {
                    "max_duration_months": 24,
                    "environmental_impact": "low"
                }
            }
        }


class FeedbackRequest(BaseModel):
    """Feedback on recommendation implementation"""
    recommendation_id: str = Field(..., description="Recommendation identifier")
    tenant_id: str = Field(..., description="Tenant identifier")
    rating: Optional[int] = Field(None, ge=1, le=5, description="Rating from 1-5")
    feedback_text: Optional[str] = Field(None, description="Feedback comments")
    implemented: bool = Field(default=False, description="Whether recommendation was implemented")
    implementation_date: Optional[datetime] = Field(None, description="When implementation started")
    outcome_description: Optional[str] = Field(None, description="Implementation outcome details")
    actual_cost: Optional[float] = Field(None, ge=0, description="Actual implementation cost")
    actual_duration: Optional[int] = Field(None, ge=0, description="Actual duration in days")
    actual_impact: Optional[float] = Field(None, ge=0, le=100, description="Actual impact score")
    lessons_learned: Optional[str] = Field(None, description="Key lessons from implementation")
    would_recommend_again: Optional[bool] = Field(None, description="Would apply similar approach again")
    
    class Config:
        schema_extra = {
            "example": {
                "recommendation_id": "infra_inv_202603_001",
                "tenant_id": "riyadh_gov",
                "rating": 4,
                "feedback_text": "Recommendation was highly accurate and actionable",
                "implemented": True,
                "implementation_date": "2026-02-01T00:00:00Z",
                "outcome_description": "Successfully replaced aging water infrastructure in District 5",
                "actual_cost": 4800000,
                "actual_duration": 90,
                "actual_impact": 82,
                "lessons_learned": "Early stakeholder engagement was critical to success",
                "would_recommend_again": True
            }
        }


class RecommendationFilters(BaseModel):
    """Filters for recommendation retrieval"""
    tenant_id: str = Field(..., description="Tenant identifier")
    model_types: Optional[List[str]] = Field(default=None, description="Filter by model types")
    priorities: Optional[List[str]] = Field(default=None, description="Filter by priority levels")
    statuses: Optional[List[str]] = Field(default=None, description="Filter by status")
    min_score: Optional[float] = Field(default=None, ge=0, le=100, description="Minimum overall score")
    max_cost: Optional[float] = Field(default=None, ge=0, description="Maximum estimated cost")
    impact_categories: Optional[List[str]] = Field(default=None, description="Filter by impact category")
    created_after: Optional[datetime] = Field(default=None, description="Created after date")
    created_before: Optional[datetime] = Field(default=None, description="Created before date")
    limit: int = Field(default=50, ge=1, le=500, description="Maximum results to return")
    
    class Config:
        schema_extra = {
            "example": {
                "tenant_id": "riyadh_gov",
                "priorities": ["critical", "high"],
                "statuses": ["pending", "approved"],
                "min_score": 70,
                "max_cost": 10000000,
                "impact_categories": ["infrastructure", "service_delivery"],
                "limit": 20
            }
        }


# ──────────────────────────────────────────────────────────────────────────────
# Response Models
# ──────────────────────────────────────────────────────────────────────────────

class ScoreDetails(BaseModel):
    """Detailed scoring breakdown"""
    impact_score: float
    cost_efficiency: float
    risk_reduction: float
    population_benefit: float
    feasibility: float
    urgency: float
    overall_score: float


class RecommendationResponse(BaseModel):
    """Individual recommendation details"""
    recommendation_id: str
    model_type: str
    title: str
    description: str
    priority: str
    scores: ScoreDetails
    estimated_cost: Optional[float]
    estimated_duration: Optional[int]
    affected_population: Optional[int]
    impact_categories: List[str]
    implementation_steps: List[Dict[str, Any]]
    risks: List[Dict[str, Any]]
    dependencies: List[str]
    alternative_options: List[Dict[str, Any]]
    supporting_data: Dict[str, Any]
    created_at: datetime
    
    class Config:
        orm_mode = True


class DecisionAnalysisResponse(BaseModel):
    """Response from decision analysis"""
    success: bool
    message: str
    timestamp: datetime
    tenant_id: str
    models_executed: List[str]
    total_recommendations: int
    recommendations_by_model: Dict[str, int]
    priority_breakdown: Dict[str, int]
    total_estimated_cost: float
    total_affected_population: int
    average_overall_score: float
    recommendations: Dict[str, List[RecommendationResponse]]


class RecommendationsListResponse(BaseModel):
    """List of recommendations with metadata"""
    success: bool
    total_count: int
    filters_applied: Dict[str, Any]
    recommendations: List[RecommendationResponse]
    aggregates: Dict[str, Any]


class FeedbackResponse(BaseModel):
    """Feedback submission response"""
    success: bool
    message: str
    feedback_id: Optional[str]
    recommendation_id: str
    timestamp: datetime


class DashboardResponse(BaseModel):
    """Dashboard metrics and insights"""
    success: bool
    tenant_id: str
    timestamp: datetime
    metrics: Dict[str, Any]
    top_recommendations: List[RecommendationResponse]
    insights: List[Dict[str, Any]]
    recent_activity: List[Dict[str, Any]]


# ══════════════════════════════════════════════════════════════════════════════
# UTILITY FUNCTIONS
# ══════════════════════════════════════════════════════════════════════════════

def format_recommendation(rec: Any) -> dict:
    """Format recommendation object for API response"""
    return {
        "recommendation_id": rec.recommendation_id,
        "model_type": rec.model_type.value if hasattr(rec.model_type, 'value') else rec.model_type,
        "title": rec.title,
        "description": rec.description,
        "priority": rec.priority.value if hasattr(rec.priority, 'value') else rec.priority,
        "scores": {
            "impact_score": float(rec.scores.impact_score),
            "cost_efficiency": float(rec.scores.cost_efficiency),
            "risk_reduction": float(rec.scores.risk_reduction),
            "population_benefit": float(rec.scores.population_benefit),
            "feasibility": float(rec.scores.feasibility),
            "urgency": float(rec.scores.urgency),
            "overall_score": float(rec.scores.overall_score())
        },
        "estimated_cost": float(rec.estimated_cost) if rec.estimated_cost else None,
        "estimated_duration": rec.estimated_duration,
        "affected_population": rec.affected_population,
        "impact_categories": [cat.value if hasattr(cat, 'value') else cat for cat in rec.impact_categories],
        "implementation_steps": rec.implementation_steps,
        "risks": rec.risks,
        "dependencies": rec.dependencies,
        "alternative_options": rec.alternative_options,
        "supporting_data": rec.supporting_data,
        "created_at": datetime.now()
    }


def calculate_aggregates(recommendations: List[dict]) -> dict:
    """Calculate aggregate metrics from recommendations"""
    if not recommendations:
        return {
            "total_cost": 0,
            "total_population": 0,
            "avg_score": 0,
            "priority_counts": {},
            "category_counts": {}
        }
    
    total_cost = sum(r.get("estimated_cost", 0) or 0 for r in recommendations)
    total_population = sum(r.get("affected_population", 0) or 0 for r in recommendations)
    avg_score = sum(r["scores"]["overall_score"] for r in recommendations) / len(recommendations)
    
    # Priority counts
    priority_counts = {}
    for rec in recommendations:
        priority = rec.get("priority", "unknown")
        priority_counts[priority] = priority_counts.get(priority, 0) + 1
    
    # Category counts
    category_counts = {}
    for rec in recommendations:
        for cat in rec.get("impact_categories", []):
            category_counts[cat] = category_counts.get(cat, 0) + 1
    
    return {
        "total_cost": round(total_cost, 2),
        "total_population": total_population,
        "avg_score": round(avg_score, 2),
        "priority_counts": priority_counts,
        "category_counts": category_counts
    }


# ══════════════════════════════════════════════════════════════════════════════
# API ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════

# ──────────────────────────────────────────────────────────────────────────────
# ENDPOINT 1: POST /analyze - Request New Decision Analysis
# ──────────────────────────────────────────────────────────────────────────────

@router.post(
    "/analyze",
    response_model=DecisionAnalysisResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate AI Decision Recommendations",
    description="""
    Request AI-powered decision analysis using specified models.
    
    **Available Models:**
    - infrastructure_investment: Analyze infrastructure needs and investment priorities
    - service_gap_detection: Identify underserved areas and populations
    - risk_mitigation: Prioritize risk reduction initiatives
    - urban_growth: Plan for future city growth and capacity needs
    - resource_optimization: Find efficiency improvements and cost savings
    
    **Returns:**
    - Strategic recommendations with multi-factor scoring
    - Implementation plans with steps, risks, and dependencies
    - Cost and timeline estimates
    - Population impact analysis
    """
)
async def analyze_decisions(
    request: DecisionAnalysisRequest
) -> DecisionAnalysisResponse:
    """
    Generate AI-powered decision recommendations.
    
    Args:
        request: Decision analysis request with tenant, models, and inputs
        
    Returns:
        Comprehensive decision analysis with recommendations
        
    Raises:
        HTTPException: If analysis fails or engine not initialized
    """
    try:
        logger.info(f"Starting decision analysis for tenant {request.tenant_id} with models {request.model_types}")
        
        # Get AI Decision Engine
        engine = get_ai_decision_engine()
        if not engine:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI Decision Engine not initialized"
            )
        
        # Convert model types to enum
        model_types = [DecisionModelType(mt) for mt in request.model_types]
        
        # Prepare inputs
        inputs = DecisionInputs(
            tenant_id=request.tenant_id,
            model_type=model_types[0],  # Will be overridden per model
            input_data=request.input_data,
            context=request.context,
            constraints=request.constraints
        )
        
        # Generate recommendations
        recommendations = await engine.generate_recommendations(
            tenant_id=request.tenant_id,
            model_types=model_types,
            inputs=inputs
        )
        
        # Format response
        formatted_recs = {}
        total_recs = 0
        recs_by_model = {}
        priority_counts = {}
        total_cost = 0
        total_population = 0
        total_score = 0
        
        for model_type, recs in recommendations.items():
            formatted_list = []
            for rec in recs:
                formatted_rec = format_recommendation(rec)
                formatted_list.append(formatted_rec)
                
                # Aggregate stats
                total_recs += 1
                recs_by_model[model_type] = recs_by_model.get(model_type, 0) + 1
                
                priority = formatted_rec["priority"]
                priority_counts[priority] = priority_counts.get(priority, 0) + 1
                
                if formatted_rec.get("estimated_cost"):
                    total_cost += formatted_rec["estimated_cost"]
                
                if formatted_rec.get("affected_population"):
                    total_population += formatted_rec["affected_population"]
                
                total_score += formatted_rec["scores"]["overall_score"]
            
            formatted_recs[model_type] = formatted_list
        
        avg_score = total_score / total_recs if total_recs > 0 else 0
        
        response = DecisionAnalysisResponse(
            success=True,
            message=f"Successfully generated {total_recs} recommendations from {len(model_types)} models",
            timestamp=datetime.now(),
            tenant_id=request.tenant_id,
            models_executed=[mt.value for mt in model_types],
            total_recommendations=total_recs,
            recommendations_by_model=recs_by_model,
            priority_breakdown=priority_counts,
            total_estimated_cost=round(total_cost, 2),
            total_affected_population=total_population,
            average_overall_score=round(avg_score, 2),
            recommendations=formatted_recs
        )
        
        logger.info(f"Decision analysis completed: {total_recs} recommendations generated")
        return response
        
    except ValueError as e:
        logger.error(f"Validation error in decision analysis: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid request: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Error in decision analysis: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate decision analysis: {str(e)}"
        )


# ──────────────────────────────────────────────────────────────────────────────
# ENDPOINT 2: GET /recommendations - Retrieve Recommendations
# ──────────────────────────────────────────────────────────────────────────────

@router.get(
    "/recommendations",
    response_model=RecommendationsListResponse,
    status_code=status.HTTP_200_OK,
    summary="Get Recommendations with Filters",
    description="""
    Retrieve strategic recommendations with flexible filtering.
    
    **Filter Options:**
    - Model types (infrastructure_investment, service_gap_detection, etc.)
    - Priority levels (critical, high, medium, low, optional)
    - Status (pending, approved, in_progress, completed, etc.)
    - Score thresholds (minimum overall score)
    - Cost limits (maximum estimated cost)
    - Impact categories (infrastructure, service_delivery, financial, etc.)
    - Date ranges (created after/before)
    
    **Returns:**
    - Filtered list of recommendations
    - Aggregate statistics
    - Priority and category breakdowns
    """
)
async def get_recommendations(
    tenant_id: str = Query(..., description="Tenant identifier"),
    model_types: Optional[str] = Query(None, description="Comma-separated model types"),
    priorities: Optional[str] = Query(None, description="Comma-separated priorities"),
    statuses: Optional[str] = Query(None, description="Comma-separated statuses"),
    min_score: Optional[float] = Query(None, ge=0, le=100, description="Minimum overall score"),
    max_cost: Optional[float] = Query(None, ge=0, description="Maximum estimated cost"),
    impact_categories: Optional[str] = Query(None, description="Comma-separated impact categories"),
    created_after: Optional[datetime] = Query(None, description="Created after timestamp"),
    created_before: Optional[datetime] = Query(None, description="Created before timestamp"),
    limit: int = Query(50, ge=1, le=500, description="Maximum results")
) -> RecommendationsListResponse:
    """
    Retrieve recommendations with comprehensive filtering.
    
    Args:
        tenant_id: Tenant identifier
        model_types: Filter by model types (comma-separated)
        priorities: Filter by priorities (comma-separated)
        statuses: Filter by statuses (comma-separated)
        min_score: Minimum overall score threshold
        max_cost: Maximum estimated cost
        impact_categories: Filter by impact categories (comma-separated)
        created_after: Filter by creation date (after)
        created_before: Filter by creation date (before)
        limit: Maximum number of results
        
    Returns:
        Filtered recommendations with aggregates
        
    Raises:
        HTTPException: If retrieval fails
    """
    try:
        logger.info(f"Retrieving recommendations for tenant {tenant_id}")
        
        # Get AI Decision Engine
        engine = get_ai_decision_engine()
        if not engine:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI Decision Engine not initialized"
            )
        
        # Parse filters
        filters = {"limit": limit}
        
        if model_types:
            filters["model_types"] = [mt.strip() for mt in model_types.split(",")]
        
        if priorities:
            filters["priorities"] = [p.strip() for p in priorities.split(",")]
        
        if statuses:
            filters["statuses"] = [s.strip() for s in statuses.split(",")]
        
        if min_score is not None:
            filters["min_score"] = min_score
        
        if max_cost is not None:
            filters["max_cost"] = max_cost
        
        if impact_categories:
            filters["impact_categories"] = [ic.strip() for ic in impact_categories.split(",")]
        
        if created_after:
            filters["created_after"] = created_after
        
        if created_before:
            filters["created_before"] = created_before
        
        # Get recommendations
        recommendations = await engine.get_recommendations(
            tenant_id=tenant_id,
            filters=filters
        )
        
        # Format recommendations
        formatted_recs = [format_recommendation(rec) for rec in recommendations]
        
        # Calculate aggregates
        aggregates = calculate_aggregates(formatted_recs)
        
        response = RecommendationsListResponse(
            success=True,
            total_count=len(formatted_recs),
            filters_applied=filters,
            recommendations=formatted_recs,
            aggregates=aggregates
        )
        
        logger.info(f"Retrieved {len(formatted_recs)} recommendations")
        return response
        
    except Exception as e:
        logger.error(f"Error retrieving recommendations: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve recommendations: {str(e)}"
        )


# ──────────────────────────────────────────────────────────────────────────────
# ENDPOINT 3: POST /feedback - Submit Implementation Feedback
# ──────────────────────────────────────────────────────────────────────────────

@router.post(
    "/feedback",
    response_model=FeedbackResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit Recommendation Feedback",
    description="""
    Submit feedback on recommendation implementation for continuous learning.
    
    **Feedback Types:**
    - Rating: Overall satisfaction (1-5)
    - Implementation: Whether recommendation was implemented
    - Outcomes: Actual results vs predictions
    - Accuracy: Cost, timeline, and impact accuracy assessment
    - Lessons: Key insights for future recommendations
    
    **Benefits:**
    - Improves future recommendation accuracy
    - Validates model predictions
    - Identifies successful patterns
    - Informs model retraining
    """
)
async def submit_feedback(
    feedback: FeedbackRequest
) -> FeedbackResponse:
    """
    Submit feedback on recommendation implementation.
    
    Args:
        feedback: Feedback data including rating, outcomes, and lessons
        
    Returns:
        Feedback submission confirmation
        
    Raises:
        HTTPException: If submission fails
    """
    try:
        logger.info(f"Submitting feedback for recommendation {feedback.recommendation_id}")
        
        # Get AI Decision Engine
        engine = get_ai_decision_engine()
        if not engine:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI Decision Engine not initialized"
            )
        
        # Prepare feedback data
        feedback_data = {
            "rating": feedback.rating,
            "feedback_text": feedback.feedback_text,
            "implemented": feedback.implemented,
            "implementation_date": feedback.implementation_date,
            "outcome_description": feedback.outcome_description,
            "actual_cost": feedback.actual_cost,
            "actual_duration": feedback.actual_duration,
            "actual_impact": feedback.actual_impact,
            "lessons_learned": feedback.lessons_learned,
            "would_recommend_again": feedback.would_recommend_again
        }
        
        # Submit feedback
        feedback_id = await engine.submit_feedback(
            recommendation_id=feedback.recommendation_id,
            tenant_id=feedback.tenant_id,
            feedback=feedback_data
        )
        
        response = FeedbackResponse(
            success=True,
            message="Feedback submitted successfully",
            feedback_id=feedback_id,
            recommendation_id=feedback.recommendation_id,
            timestamp=datetime.now()
        )
        
        logger.info(f"Feedback submitted successfully: {feedback_id}")
        return response
        
    except ValueError as e:
        logger.error(f"Validation error in feedback submission: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid feedback: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Error submitting feedback: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to submit feedback: {str(e)}"
        )


# ──────────────────────────────────────────────────────────────────────────────
# ENDPOINT 4: GET /decisions - Get Dashboard with Insights
# ──────────────────────────────────────────────────────────────────────────────

@router.get(
    "/decisions",
    response_model=DashboardResponse,
    status_code=status.HTTP_200_OK,
    summary="Get Decision Intelligence Dashboard",
    description="""
    Retrieve comprehensive decision intelligence dashboard.
    
    **Dashboard Components:**
    - Key metrics (pending, approved, completed recommendations)
    - Top recommendations by priority and score
    - Action insights and alerts
    - Recent activity and trends
    - Performance statistics
    
    **Use Cases:**
    - Executive overview of strategic recommendations
    - Monitor implementation progress
    - Identify critical pending decisions
    - Track recommendation effectiveness
    """
)
async def get_decisions_dashboard(
    tenant_id: str = Query(..., description="Tenant identifier"),
    include_top: int = Query(10, ge=1, le=50, description="Number of top recommendations to include")
) -> DashboardResponse:
    """
    Get comprehensive decision intelligence dashboard.
    
    Args:
        tenant_id: Tenant identifier
        include_top: Number of top recommendations to include
        
    Returns:
        Dashboard with metrics, insights, and top recommendations
        
    Raises:
        HTTPException: If dashboard retrieval fails
    """
    try:
        logger.info(f"Retrieving decision dashboard for tenant {tenant_id}")
        
        # Get AI Decision Engine
        engine = get_ai_decision_engine()
        if not engine:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI Decision Engine not initialized"
            )
        
        # Get top recommendations
        top_recs = await engine.get_recommendations(
            tenant_id=tenant_id,
            filters={
                "statuses": ["pending", "approved"],
                "limit": include_top
            }
        )
        
        formatted_top = [format_recommendation(rec) for rec in top_recs]
        
        # Calculate metrics
        all_recs = await engine.get_recommendations(
            tenant_id=tenant_id,
            filters={"limit": 500}
        )
        
        metrics = {
            "total_recommendations": len(all_recs),
            "pending_count": len([r for r in all_recs if r.status == RecommendationStatus.PENDING]),
            "approved_count": len([r for r in all_recs if r.status == RecommendationStatus.APPROVED]),
            "in_progress_count": len([r for r in all_recs if r.status == RecommendationStatus.IN_PROGRESS]),
            "completed_count": len([r for r in all_recs if r.status == RecommendationStatus.COMPLETED]),
            "critical_pending": len([r for r in all_recs 
                                    if r.status == RecommendationStatus.PENDING 
                                    and r.priority == RecommendationPriority.CRITICAL]),
            "avg_overall_score": round(sum(r.scores.overall_score() for r in all_recs) / len(all_recs), 2) if all_recs else 0,
            "total_estimated_cost": sum(r.estimated_cost or 0 for r in all_recs),
            "total_affected_population": sum(r.affected_population or 0 for r in all_recs)
        }
        
        # Generate insights
        insights = []
        
        if metrics["critical_pending"] > 0:
            insights.append({
                "type": "alert",
                "category": "critical_pending",
                "message": f"{metrics['critical_pending']} critical recommendations require immediate attention",
                "priority": 1
            })
        
        high_value = len([r for r in all_recs 
                         if r.status == RecommendationStatus.PENDING 
                         and r.scores.overall_score() > 80])
        if high_value > 0:
            insights.append({
                "type": "opportunity",
                "category": "high_value",
                "message": f"{high_value} high-value opportunities (score > 80) available",
                "priority": 2
            })
        
        recent_completed = len([r for r in all_recs 
                               if r.status == RecommendationStatus.COMPLETED])
        if recent_completed > 0:
            insights.append({
                "type": "info",
                "category": "progress",
                "message": f"{recent_completed} recommendations completed",
                "priority": 3
            })
        
        # Recent activity
        recent_activity = [
            {
                "type": "recommendation",
                "title": rec.title,
                "model_type": rec.model_type.value if hasattr(rec.model_type, 'value') else rec.model_type,
                "priority": rec.priority.value if hasattr(rec.priority, 'value') else rec.priority,
                "score": rec.scores.overall_score(),
                "timestamp": datetime.now()
            }
            for rec in sorted(all_recs, key=lambda x: datetime.now(), reverse=True)[:5]
        ]
        
        response = DashboardResponse(
            success=True,
            tenant_id=tenant_id,
            timestamp=datetime.now(),
            metrics=metrics,
            top_recommendations=formatted_top,
            insights=insights,
            recent_activity=recent_activity
        )
        
        logger.info(f"Dashboard retrieved successfully for tenant {tenant_id}")
        return response
        
    except Exception as e:
        logger.error(f"Error retrieving dashboard: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve dashboard: {str(e)}"
        )


# ══════════════════════════════════════════════════════════════════════════════
# HEALTH CHECK
# ══════════════════════════════════════════════════════════════════════════════

@router.get(
    "/health",
    status_code=status.HTTP_200_OK,
    summary="Health Check",
    description="Check AI Decision Engine health status"
)
async def health_check():
    """
    Check engine health and readiness.
    
    Returns:
        Health status with engine availability
    """
    try:
        engine = get_ai_decision_engine()
        
        return {
            "status": "healthy" if engine else "unavailable",
            "service": "AI Decision Intelligence Engine",
            "timestamp": datetime.now(),
            "version": "1.0.0"
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "service": "AI Decision Intelligence Engine",
            "error": str(e),
            "timestamp": datetime.now()
        }


# ══════════════════════════════════════════════════════════════════════════════
# EXPORT
# ══════════════════════════════════════════════════════════════════════════════

__all__ = ["router"]
