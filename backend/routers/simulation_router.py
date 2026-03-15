"""
Simulation Router - Phase 9 Integration
=========================================
Purpose: Project simulation engine that generates scenario outcomes
         based on project geometry and linked asset risk data

Endpoints:
    POST /api/v1/projects/{project_id}/simulate - Run simulation for project

Features:
    - Uses project geometry for spatial context
    - Integrates linked asset risk data
    - Calculates confidence based on data availability
    - Prevents low-confidence simulations (< 40%)
    - Returns structured scenario outputs

Author: Digital Employees Platform
Date: March 3, 2026
Phase: Phase 9 Simulation Engine Integration
"""

from fastapi import APIRouter, HTTPException, Header, Depends
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID
import asyncpg
import math
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/projects", tags=["Simulation Engine"])

# =====================================================
# DATABASE CONFIGURATION
# =====================================================

MAIN_DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'digital_employees',
    'user': 'admin',
    'password': 'secure_password'
}

ASSET_DB_CONFIG = {
    'host': '127.0.0.1',
    'port': 5433,
    'database': 'digital_employees',
    'user': 'asset_service',
    'password': 'AssetIntel2026!SecurePass#AI'
}

_main_pool: Optional[asyncpg.Pool] = None
_asset_pool: Optional[asyncpg.Pool] = None

async def get_main_db_pool() -> asyncpg.Pool:
    """Get or create main database connection pool"""
    global _main_pool
    if _main_pool is None:
        _main_pool = await asyncpg.create_pool(**MAIN_DB_CONFIG, min_size=2, max_size=10)
    return _main_pool

async def get_asset_db_pool() -> asyncpg.Pool:
    """Get or create asset intelligence database connection pool"""
    global _asset_pool
    if _asset_pool is None:
        _asset_pool = await asyncpg.create_pool(**ASSET_DB_CONFIG, min_size=2, max_size=10)
    return _asset_pool

def get_authority_from_header(x_authority_id: str = Header(..., alias="X-Authority-ID")) -> str:
    """Extract authority ID from request header for multi-tenant isolation"""
    return x_authority_id

# =====================================================
# PYDANTIC MODELS
# =====================================================

class SimulationRequest(BaseModel):
    """Request schema for project simulation"""
    scenario_type: str = Field(
        ...,
        description="Type of scenario to simulate",
        pattern="^(maintenance|upgrade|failure|expansion|optimization)$"
    )
    time_horizon_years: int = Field(
        default=5,
        ge=1,
        le=30,
        description="Simulation time horizon in years"
    )
    intervention_level: Optional[str] = Field(
        default="moderate",
        pattern="^(minimal|moderate|aggressive|complete)$",
        description="Level of intervention in the scenario"
    )
    parameters: Optional[Dict[str, Any]] = Field(
        default={},
        description="Additional scenario-specific parameters"
    )

class ConfidenceRange(BaseModel):
    """Confidence metrics for simulation"""
    overall_confidence: float = Field(..., ge=0, le=100, description="Overall confidence percentage")
    data_completeness: float = Field(..., ge=0, le=100, description="Data completeness percentage")
    geometry_coverage: float = Field(..., ge=0, le=100, description="Geometry coverage percentage")
    asset_data_quality: float = Field(..., ge=0, le=100, description="Asset data quality percentage")
    confidence_factors: List[str] = Field(default=[], description="Factors affecting confidence")

class FinancialImpact(BaseModel):
    """Financial impact estimates"""
    estimated_cost_min: float = Field(..., description="Minimum estimated cost (SAR)")
    estimated_cost_max: float = Field(..., description="Maximum estimated cost (SAR)")
    estimated_cost_median: float = Field(..., description="Median estimated cost (SAR)")
    currency: str = Field(default="SAR", description="Currency code")
    cost_breakdown: Dict[str, float] = Field(default={}, description="Cost breakdown by category")

class RiskChangeProjection(BaseModel):
    """Projected risk changes"""
    current_risk_score: float = Field(..., ge=0, le=100, description="Current aggregated risk score")
    projected_risk_score: float = Field(..., ge=0, le=100, description="Projected risk score after intervention")
    risk_reduction_percentage: float = Field(..., description="Percentage risk reduction")
    critical_assets_affected: int = Field(..., description="Number of critical assets affected")
    time_to_impact_months: int = Field(..., description="Months until projected impact")

class SimulationResponse(BaseModel):
    """Response schema for simulation results"""
    simulation_id: str = Field(..., description="Unique simulation execution ID")
    project_id: str = Field(..., description="Project UUID")
    project_name: str = Field(..., description="Project name")
    scenario_type: str = Field(..., description="Type of scenario simulated")
    scenario_description: str = Field(..., description="Human-readable scenario description")
    
    # Core simulation outputs
    projected_risk_change: RiskChangeProjection = Field(..., description="Risk change projections")
    financial_impact_estimate: FinancialImpact = Field(..., description="Financial impact estimates")
    confidence_range: ConfidenceRange = Field(..., description="Confidence metrics")
    
    # Metadata
    simulated_at: datetime = Field(..., description="Simulation execution timestamp")
    time_horizon_years: int = Field(..., description="Simulation time horizon")
    
    # Optional detailed outputs
    affected_assets: List[Dict[str, Any]] = Field(default=[], description="Assets affected by scenario")
    alternative_scenarios: List[str] = Field(default=[], description="Suggested alternative scenarios")

# =====================================================
# SIMULATION LOGIC
# =====================================================

async def calculate_confidence(
    project_data: Dict,
    asset_count: int,
    risk_data: Optional[Dict],
    asset_risk_records: List[Dict]
) -> ConfidenceRange:
    """
    Calculate confidence score based on data availability and quality
    
    Confidence factors:
    - Geometry availability (25%)
    - Asset linkage (25%)
    - Risk data availability (30%)
    - Asset data quality (20%)
    """
    confidence_factors = []
    
    # Factor 1: Geometry coverage (25%)
    if project_data.get('geometry_reference'):
        geometry_score = 100.0
        confidence_factors.append("Project geometry available")
    elif project_data.get('bbox_geometry'):
        geometry_score = 60.0
        confidence_factors.append("Bounding box available (no detailed geometry)")
    else:
        geometry_score = 0.0
        confidence_factors.append("No geometry data available")
    
    # Factor 2: Asset linkage (25%)
    if asset_count >= 5:
        asset_linkage_score = 100.0
        confidence_factors.append(f"{asset_count} assets linked")
    elif asset_count >= 2:
        asset_linkage_score = 60.0
        confidence_factors.append(f"Only {asset_count} assets linked (limited scope)")
    elif asset_count == 1:
        asset_linkage_score = 30.0
        confidence_factors.append("Single asset linked (very limited scope)")
    else:
        asset_linkage_score = 0.0
        confidence_factors.append("No assets linked to project")
    
    # Factor 3: Risk data availability (30%)
    if risk_data and risk_data.get('highest_risk_score') is not None:
        risk_score_value = risk_data.get('highest_risk_score', 0)
        if risk_score_value > 0:
            risk_availability_score = 100.0
            confidence_factors.append(f"Risk data available (score: {risk_score_value:.1f})")
        else:
            risk_availability_score = 50.0
            confidence_factors.append("Risk calculated but zero score")
    else:
        risk_availability_score = 0.0
        confidence_factors.append("No risk summary available")
    
    # Factor 4: Asset data quality (20%)
    if asset_risk_records:
        avg_confidence = sum(
            r.get('confidence_level_score', 0) for r in asset_risk_records
        ) / len(asset_risk_records)
        asset_quality_score = avg_confidence
        confidence_factors.append(f"Asset risk confidence: {avg_confidence:.1f}%")
    else:
        asset_quality_score = 0.0
        confidence_factors.append("No detailed asset risk assessments")
    
    # Calculate weighted overall confidence
    overall_confidence = (
        geometry_score * 0.25 +
        asset_linkage_score * 0.25 +
        risk_availability_score * 0.30 +
        asset_quality_score * 0.20
    )
    
    return ConfidenceRange(
        overall_confidence=round(overall_confidence, 2),
        data_completeness=round((asset_linkage_score + risk_availability_score) / 2, 2),
        geometry_coverage=round(geometry_score, 2),
        asset_data_quality=round(asset_quality_score, 2),
        confidence_factors=confidence_factors
    )

async def generate_scenario_description(
    scenario_type: str,
    intervention_level: str,
    project_name: str,
    asset_count: int,
    time_horizon_years: int
) -> str:
    """Generate human-readable scenario description"""
    
    intervention_labels = {
        "minimal": "minimal intervention",
        "moderate": "moderate intervention",
        "aggressive": "aggressive intervention",
        "complete": "complete overhaul"
    }
    
    scenario_descriptions = {
        "maintenance": f"Preventive maintenance scenario with {intervention_labels[intervention_level]} on {asset_count} assets over {time_horizon_years} years for project '{project_name}'",
        "upgrade": f"Asset upgrade scenario with {intervention_labels[intervention_level]}, modernizing {asset_count} assets over {time_horizon_years} years for project '{project_name}'",
        "failure": f"Asset failure impact scenario simulating {intervention_labels[intervention_level]} response across {asset_count} assets over {time_horizon_years} years for project '{project_name}'",
        "expansion": f"Project expansion scenario with {intervention_labels[intervention_level]}, extending coverage across {asset_count} assets over {time_horizon_years} years for project '{project_name}'",
        "optimization": f"Asset optimization scenario applying {intervention_labels[intervention_level]} efficiency improvements to {asset_count} assets over {time_horizon_years} years for project '{project_name}'"
    }
    
    return scenario_descriptions.get(scenario_type, f"Custom scenario for project '{project_name}'")

async def simulate_risk_change(
    current_risk_score: float,
    scenario_type: str,
    intervention_level: str,
    time_horizon_years: int,
    asset_count: int,
    critical_assets_count: int
) -> RiskChangeProjection:
    """
    Simulate risk change based on scenario parameters
    
    Note: This is a simplified simulation model. Production implementation
    would integrate with advanced risk models and historical data.
    """
    
    # Base risk reduction factors by intervention level
    intervention_factors = {
        "minimal": 0.10,      # 10% risk reduction
        "moderate": 0.30,     # 30% risk reduction
        "aggressive": 0.60,   # 60% risk reduction
        "complete": 0.85      # 85% risk reduction
    }
    
    # Scenario type multipliers
    scenario_multipliers = {
        "maintenance": 1.0,
        "upgrade": 1.2,
        "failure": 0.5,       # Failure scenario shows risk without intervention
        "expansion": 0.8,
        "optimization": 1.1
    }
    
    base_reduction = intervention_factors.get(intervention_level, 0.30)
    scenario_mult = scenario_multipliers.get(scenario_type, 1.0)
    
    # Calculate time decay factor (longer horizons = more uncertainty)
    time_factor = 1.0 - (0.05 * min(time_horizon_years, 10))
    
    # Calculate projected risk reduction
    risk_reduction = base_reduction * scenario_mult * time_factor
    projected_risk_score = current_risk_score * (1 - risk_reduction)
    
    # Ensure projected risk stays within bounds
    projected_risk_score = max(5.0, min(projected_risk_score, 100.0))
    
    # Calculate time to impact (more aggressive = faster impact)
    time_to_impact_factors = {
        "minimal": 24,
        "moderate": 12,
        "aggressive": 6,
        "complete": 3
    }
    time_to_impact = time_to_impact_factors.get(intervention_level, 12)
    
    return RiskChangeProjection(
        current_risk_score=round(current_risk_score, 2),
        projected_risk_score=round(projected_risk_score, 2),
        risk_reduction_percentage=round(risk_reduction * 100, 2),
        critical_assets_affected=critical_assets_count,
        time_to_impact_months=time_to_impact
    )

async def estimate_financial_impact(
    scenario_type: str,
    intervention_level: str,
    asset_count: int,
    current_risk_score: float,
    time_horizon_years: int
) -> FinancialImpact:
    """
    Estimate financial impact based on scenario parameters
    
    Note: Uses simplified cost models. Production would integrate
    with actual cost databases and historical project data.
    """
    
    # Base cost per asset (SAR) by scenario type
    base_costs = {
        "maintenance": 50000,    # 50K SAR per asset
        "upgrade": 200000,       # 200K SAR per asset
        "failure": 500000,       # 500K SAR per asset (emergency response)
        "expansion": 300000,     # 300K SAR per asset
        "optimization": 100000   # 100K SAR per asset
    }
    
    # Intervention level multipliers
    intervention_multipliers = {
        "minimal": 0.5,
        "moderate": 1.0,
        "aggressive": 2.0,
        "complete": 4.0
    }
    
    base_cost = base_costs.get(scenario_type, 100000)
    intervention_mult = intervention_multipliers.get(intervention_level, 1.0)
    
    # Calculate total cost
    median_cost = base_cost * intervention_mult * asset_count * time_horizon_years
    
    # Apply risk-based adjustment (higher risk = higher costs)
    risk_multiplier = 1.0 + (current_risk_score / 100.0)
    median_cost *= risk_multiplier
    
    # Calculate range (±30% uncertainty)
    min_cost = median_cost * 0.70
    max_cost = median_cost * 1.30
    
    # Cost breakdown
    cost_breakdown = {
        "labor": round(median_cost * 0.40, 2),
        "materials": round(median_cost * 0.35, 2),
        "equipment": round(median_cost * 0.15, 2),
        "contingency": round(median_cost * 0.10, 2)
    }
    
    return FinancialImpact(
        estimated_cost_min=round(min_cost, 2),
        estimated_cost_max=round(max_cost, 2),
        estimated_cost_median=round(median_cost, 2),
        currency="SAR",
        cost_breakdown=cost_breakdown
    )

# =====================================================
# API ENDPOINT
# =====================================================

@router.post("/{project_id}/simulate", response_model=SimulationResponse)
async def simulate_project(
    project_id: str,
    request: SimulationRequest,
    authority_id: str = Depends(get_authority_from_header)
):
    """
    Run simulation for a project based on geometry and linked asset risk
    
    **Authority Context**: Only simulates projects belonging to requesting authority
    
    **Path Parameters**:
    - project_id: UUID of the project to simulate
    
    **Request Body**:
    - scenario_type: Type of scenario (maintenance, upgrade, failure, expansion, optimization)
    - time_horizon_years: Simulation time horizon (1-30 years, default 5)
    - intervention_level: Level of intervention (minimal, moderate, aggressive, complete)
    - parameters: Additional scenario-specific parameters
    
    **Confidence Threshold**: Simulations with confidence < 40% are rejected
    
    **Returns**: Structured simulation results with risk projections, financial impacts, and confidence metrics
    
    **Example Request**:
    ```json
    {
        "scenario_type": "maintenance",
        "time_horizon_years": 5,
        "intervention_level": "moderate"
    }
    ```
    """
    
    main_pool = await get_main_db_pool()
    asset_pool = await get_asset_db_pool()
    
    try:
        async with main_pool.acquire() as main_conn:
            # Step 1: Fetch project data with geometry
            project_query = """
                SELECT 
                    project_id, project_name, project_code, project_status,
                    geometry_reference, bbox_geometry,
                    ST_AsGeoJSON(geometry_reference) as geometry_json,
                    ST_AsGeoJSON(bbox_geometry) as bbox_json
                FROM unified_projects
                WHERE project_id = $1::UUID 
                  AND authority_id = $2::UUID 
                  AND deleted_at IS NULL
            """
            project = await main_conn.fetchrow(project_query, project_id, authority_id)
            
            if not project:
                raise HTTPException(status_code=404, detail="Project not found or access denied")
            
            project_data = dict(project)
            
            # Step 2: Fetch linked assets
            asset_query = """
                SELECT asset_id, relationship_type, asset_type
                FROM project_assets
                WHERE project_id = $1::UUID
            """
            linked_assets = await main_conn.fetch(asset_query, project_id)
            asset_count = len(linked_assets)
            
            # Step 3: Fetch project risk summary
            risk_query = """
                SELECT 
                    highest_risk_score,
                    total_high_criticality_assets,
                    highest_risk_category,
                    average_confidence,
                    last_calculated_at
                FROM project_risk_summary
                WHERE project_id = $1::UUID
            """
            risk_summary = await main_conn.fetchrow(risk_query, project_id)
            risk_data = dict(risk_summary) if risk_summary else None
            
            # Step 4: Prepare asset risk data from project summary
            # Note: We use project-level risk summary, not individual asset queries
            asset_risk_records = []
            if risk_data and risk_data.get('average_confidence'):
                # Simulate asset-level data from project summary for confidence calculation
                avg_conf = float(risk_data['average_confidence']) * 100
                asset_risk_records = [{'confidence_level_score': avg_conf} for _ in range(asset_count)]
            
            # Step 5: Calculate confidence
            confidence = await calculate_confidence(
                project_data=project_data,
                asset_count=asset_count,
                risk_data=risk_data,
                asset_risk_records=asset_risk_records
            )
            
            # Step 6: Confidence threshold check (< 40% rejected)
            if confidence.overall_confidence < 40.0:
                raise HTTPException(
                    status_code=400,
                    detail={
                        "error": "Insufficient data confidence for simulation",
                        "confidence": confidence.overall_confidence,
                        "threshold": 40.0,
                        "factors": confidence.confidence_factors,
                        "message": "Simulation requires at least 40% confidence. Please ensure project has geometry, linked assets, and risk data."
                    }
                )
            
            # Step 7: Generate scenario description
            scenario_description = await generate_scenario_description(
                scenario_type=request.scenario_type,
                intervention_level=request.intervention_level,
                project_name=project_data['project_name'],
                asset_count=asset_count,
                time_horizon_years=request.time_horizon_years
            )
            
            # Step 8: Simulate risk change
            current_risk = float(risk_data.get('highest_risk_score', 50.0)) if risk_data else 50.0
            critical_count = int(risk_data.get('total_high_criticality_assets', 0)) if risk_data else 0
            
            risk_projection = await simulate_risk_change(
                current_risk_score=current_risk,
                scenario_type=request.scenario_type,
                intervention_level=request.intervention_level,
                time_horizon_years=request.time_horizon_years,
                asset_count=asset_count,
                critical_assets_count=critical_count
            )
            
            # Step 9: Estimate financial impact
            financial_impact = await estimate_financial_impact(
                scenario_type=request.scenario_type,
                intervention_level=request.intervention_level,
                asset_count=asset_count,
                current_risk_score=current_risk,
                time_horizon_years=request.time_horizon_years
            )
            
            # Step 10: Build affected assets list (simplified - no individual risk scores)
            affected_assets = []
            for asset in linked_assets:
                affected_assets.append({
                    "asset_id": str(asset['asset_id']),
                    "asset_type": asset['asset_type'],
                    "relationship_type": asset['relationship_type'],
                    "current_risk_score": current_risk,  # Use project-level risk
                    "risk_classification": risk_data.get('highest_risk_category', 'UNKNOWN') if risk_data else "UNKNOWN"
                })
            
            # Step 11: Generate simulation ID
            from uuid import uuid4
            simulation_id = str(uuid4())
            
            # Step 12: Suggest alternative scenarios
            alternative_scenarios = []
            if request.scenario_type != "maintenance":
                alternative_scenarios.append("maintenance - Preventive maintenance approach")
            if request.scenario_type != "upgrade":
                alternative_scenarios.append("upgrade - Asset modernization approach")
            if request.intervention_level != "moderate":
                alternative_scenarios.append(f"{request.scenario_type} with moderate intervention")
            
            # Step 13: Store simulation result in database
            insert_query = """
                INSERT INTO project_simulations (
                    simulation_id, project_id, scenario_type, scenario_description,
                    time_horizon_years, intervention_level,
                    current_risk_score, projected_risk_score, risk_reduction_percentage,
                    projected_risk_change,
                    financial_impact_estimate_min, financial_impact_estimate_median,
                    financial_impact_estimate_max,
                    confidence_score, overall_confidence,
                    critical_assets_affected, total_assets_count,
                    time_to_impact_months,
                    simulation_parameters, affected_assets,
                    simulated_at
                ) VALUES (
                    $1::UUID, $2::UUID, $3, $4, $5, $6,
                    $7, $8, $9, $10,
                    $11, $12, $13,
                    $14, $15,
                    $16, $17, $18,
                    $19::JSONB, $20::JSONB,
                    $21
                )
            """
            
            import json
            await main_conn.execute(
                insert_query,
                simulation_id, project_id, request.scenario_type, scenario_description,
                request.time_horizon_years, request.intervention_level,
                risk_projection.current_risk_score, risk_projection.projected_risk_score,
                risk_projection.risk_reduction_percentage,
                risk_projection.current_risk_score - risk_projection.projected_risk_score,
                financial_impact.estimated_cost_min, financial_impact.estimated_cost_median,
                financial_impact.estimated_cost_max,
                confidence.overall_confidence, confidence.overall_confidence,
                risk_projection.critical_assets_affected, asset_count,
                risk_projection.time_to_impact_months,
                json.dumps(request.parameters), json.dumps(affected_assets),
                datetime.utcnow()
            )
            
            # Auto-trigger causal chain analysis after simulation
            try:
                from causal_engine import generate_project_causal_chain
                await generate_project_causal_chain(str(project_id), trigger_source='simulation')
                logger.info(f"✓ Generated causal chain for project {project_id} after simulation")
            except Exception as e:
                logger.warning(f"⚠ Causal chain generation failed for project {project_id}: {e}")
            
            # Auto-trigger narrative generation after simulation
            try:
                from narrative_engine import generate_project_narrative
                # Check if async first, if not call directly
                narrative_result = generate_project_narrative(str(project_id), source='simulation')
                if hasattr(narrative_result, '__await__'):
                    await narrative_result
                logger.info(f"✓ Generated narrative for project {project_id} after simulation")
            except Exception as e:
                logger.warning(f"⚠ Narrative generation failed for project {project_id}: {e}")
            
            # Auto-trigger decision options generation after simulation
            try:
                from decision_engine import generate_decision_options
                await generate_decision_options(str(project_id))
                logger.info(f"✓ Generated decision options for project {project_id} after simulation")
            except Exception as e:
                logger.warning(f"⚠ Decision options generation failed for project {project_id}: {e}")
            
            # Step 14: Build response
            response = SimulationResponse(
                simulation_id=simulation_id,
                project_id=str(project_id),
                project_name=project_data['project_name'],
                scenario_type=request.scenario_type,
                scenario_description=scenario_description,
                projected_risk_change=risk_projection,
                financial_impact_estimate=financial_impact,
                confidence_range=confidence,
                simulated_at=datetime.utcnow(),
                time_horizon_years=request.time_horizon_years,
                affected_assets=affected_assets,
                alternative_scenarios=alternative_scenarios
            )
            
            logger.info(f"✓ Simulation completed and stored for project {project_id}: {request.scenario_type} scenario, confidence {confidence.overall_confidence:.1f}%")
            
            return response
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Simulation failed for project {project_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Simulation engine error: {str(e)}")

# =====================================================
# HEALTH CHECK
# =====================================================

@router.get("/simulate/health", tags=["Health"])
async def simulation_health_check():
    """Health check endpoint for simulation engine"""
    return {
        "status": "healthy",
        "service": "Phase 9 Simulation Engine",
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat()
    }
