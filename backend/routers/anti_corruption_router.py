"""
Anti-Corruption Analytics Router
Phase 34: Enterprise Platform - Digital Employees System

REST API endpoints for corruption detection, risk assessment, and investigation management.

Created: March 7, 2026
"""

from fastapi import APIRouter, HTTPException, Depends, Query, BackgroundTasks
from typing import Optional, List, Dict, Any
from datetime import datetime, date, timedelta
from pydantic import BaseModel, Field, validator
import logging

from anti_corruption_engine import (
    get_anti_corruption_engine,
    AntiCorruptionEngine,
    ProcurementContract,
    ContractBidder,
    ProjectExpenditure,
    AuditFlag,
    CorruptionPattern,
    InvestigationCase,
    VendorRiskScore,
    ContractAnomalyAnalysis,
    ContractStatus,
    ProcurementMethod,
    RiskLevel,
    AlertSeverity,
    AlertType,
    InvestigationStatus
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/anti-corruption",
    tags=["anti-corruption"]
)


# ============================================================================
# REQUEST/RESPONSE MODELS
# ============================================================================

class ContractCreateRequest(BaseModel):
    """Request to create new contract"""
    tenant_id: int
    contract_number: str
    title: str
    description: Optional[str] = None
    procurement_method: str
    contracting_authority: str
    contract_value: float
    budget_allocated: float
    award_date: Optional[datetime] = None
    start_date: Optional[datetime] = None
    completion_date: Optional[datetime] = None
    winning_bidder_id: Optional[int] = None
    number_of_bidders: int = 0
    metadata: Dict[str, Any] = {}


class BidderCreateRequest(BaseModel):
    """Request to add bidder to contract"""
    contract_id: int
    tenant_id: int
    vendor_id: int
    vendor_name: str
    bid_amount: float
    bid_submitted_date: datetime
    technical_score: Optional[float] = None
    is_winner: bool = False
    disqualification_reason: Optional[str] = None


class ExpenditureCreateRequest(BaseModel):
    """Request to record expenditure"""
    contract_id: int
    tenant_id: int
    category: str
    amount: float
    expenditure_date: date
    description: Optional[str] = None
    approved_by: Optional[str] = None
    budgeted_amount: Optional[float] = None


class ContractAnalysisRequest(BaseModel):
    """Request for contract analysis"""
    contract_id: int
    tenant_id: int
    include_recommendations: bool = True


class AlertGenerationRequest(BaseModel):
    """Request to generate alerts"""
    tenant_id: int
    lookback_days: int = Field(default=30, ge=1, le=365)
    severity_threshold: Optional[str] = None


class AlertUpdateRequest(BaseModel):
    """Request to update alert status"""
    status: str
    reviewed_by: Optional[str] = None
    review_notes: Optional[str] = None
    resolution: Optional[str] = None


class InvestigationCreateRequest(BaseModel):
    """Request to create investigation case"""
    tenant_id: int
    title: str
    case_type: str
    priority: str
    entities_under_investigation: List[Dict[str, Any]]
    alleged_amount: Optional[float] = None
    lead_investigator: str
    description: Optional[str] = None


class RiskScoreRequest(BaseModel):
    """Request for risk score calculation"""
    entity_type: str  # contract, vendor, project
    entity_id: int
    tenant_id: int


class ContractResponse(BaseModel):
    """Contract response"""
    contract_id: int
    contract_number: str
    title: str
    contracting_authority: str
    contract_value: float
    status: str
    risk_score: float
    risk_level: str
    flags_count: int
    award_date: Optional[datetime]
    completion_date: Optional[datetime]


class AnalysisResponse(BaseModel):
    """Analysis result response"""
    contract_id: int
    contract_number: str
    overall_risk_score: float
    risk_level: str
    anomalies_detected: List[Dict[str, Any]]
    requires_investigation: bool
    recommendations: List[str]
    analysis_date: datetime = Field(default_factory=datetime.utcnow)


class AlertResponse(BaseModel):
    """Alert response"""
    flag_id: int
    entity_type: str
    entity_id: int
    flag_type: str
    severity: str
    description: str
    risk_score: float
    flagged_date: datetime
    status: str
    reviewed: bool


class VendorRiskResponse(BaseModel):
    """Vendor risk response"""
    vendor_id: int
    vendor_name: str
    risk_score: float
    risk_level: str
    red_flags_count: int
    contracts_awarded: int
    total_contract_value: float
    win_rate: float
    assessment_date: datetime


class InvestigationResponse(BaseModel):
    """Investigation case response"""
    case_id: int
    case_number: str
    title: str
    case_type: str
    status: str
    priority: str
    alleged_amount: Optional[float]
    lead_investigator: str
    opened_date: datetime
    days_open: int


class DashboardResponse(BaseModel):
    """Dashboard summary response"""
    high_risk_contracts: int
    open_flags: int
    active_patterns: int
    active_investigations: int
    blacklisted_vendors: int
    high_risk_vendors: int
    total_value_at_risk: float
    total_alleged_amount: float
    total_recovered_amount: float
    period_start: Optional[date] = None
    period_end: Optional[date] = None


class HealthResponse(BaseModel):
    """Engine health response"""
    status: str
    engine_available: bool
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# ============================================================================
# DEPENDENCY INJECTION
# ============================================================================

def get_engine() -> AntiCorruptionEngine:
    """Get anti-corruption engine instance"""
    engine = get_anti_corruption_engine()
    if not engine:
        raise HTTPException(status_code=503, detail="Anti-Corruption Engine not available")
    return engine


# ============================================================================
# CONTRACT MANAGEMENT ENDPOINTS
# ============================================================================

@router.get("/contracts", response_model=List[ContractResponse])
async def list_contracts(
    tenant_id: int = Query(..., description="Tenant ID"),
    status: Optional[str] = Query(None, description="Filter by status"),
    risk_level: Optional[str] = Query(None, description="Filter by risk level"),
    authority: Optional[str] = Query(None, description="Filter by contracting authority"),
    min_value: Optional[float] = Query(None, description="Minimum contract value"),
    max_value: Optional[float] = Query(None, description="Maximum contract value"),
    from_date: Optional[date] = Query(None, description="From award date"),
    to_date: Optional[date] = Query(None, description="To award date"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    engine: AntiCorruptionEngine = Depends(get_engine)
):
    """
    List procurement contracts with filtering and pagination
    """
    try:
        query = """
            SELECT 
                contract_id, contract_number, title, contracting_authority,
                contract_value, status, risk_score, risk_level, flags_count,
                award_date, completion_date
            FROM procurement_contracts
            WHERE tenant_id = $1
        """
        params = [tenant_id]
        param_count = 1
        
        # Apply filters
        if status:
            param_count += 1
            query += f" AND status = ${param_count}"
            params.append(status)
        
        if risk_level:
            param_count += 1
            query += f" AND risk_level = ${param_count}"
            params.append(risk_level)
        
        if authority:
            param_count += 1
            query += f" AND contracting_authority ILIKE ${param_count}"
            params.append(f"%{authority}%")
        
        if min_value is not None:
            param_count += 1
            query += f" AND contract_value >= ${param_count}"
            params.append(min_value)
        
        if max_value is not None:
            param_count += 1
            query += f" AND contract_value <= ${param_count}"
            params.append(max_value)
        
        if from_date:
            param_count += 1
            query += f" AND award_date >= ${param_count}"
            params.append(from_date)
        
        if to_date:
            param_count += 1
            query += f" AND award_date <= ${param_count}"
            params.append(to_date)
        
        query += f" ORDER BY risk_score DESC, contract_value DESC LIMIT ${param_count + 1} OFFSET ${param_count + 2}"
        params.extend([limit, offset])
        
        rows = await engine.db_pool.fetch(query, *params)
        
        return [
            ContractResponse(
                contract_id=row['contract_id'],
                contract_number=row['contract_number'],
                title=row['title'],
                contracting_authority=row['contracting_authority'],
                contract_value=float(row['contract_value']),
                status=row['status'],
                risk_score=float(row['risk_score']),
                risk_level=row['risk_level'],
                flags_count=row['flags_count'],
                award_date=row['award_date'],
                completion_date=row['completion_date']
            )
            for row in rows
        ]
    
    except Exception as e:
        logger.error(f"Error listing contracts: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to list contracts: {str(e)}")


@router.get("/contracts/{contract_id}", response_model=Dict[str, Any])
async def get_contract(
    contract_id: int,
    tenant_id: int = Query(..., description="Tenant ID"),
    engine: AntiCorruptionEngine = Depends(get_engine)
):
    """
    Get detailed contract information
    """
    try:
        contract = await engine._fetch_contract(contract_id)
        
        if contract.tenant_id != tenant_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Fetch related data
        bids = await engine._fetch_contract_bids(contract_id)
        expenditures = await engine._fetch_expenditures(contract_id)
        
        flags = await engine.db_pool.fetch("""
            SELECT flag_id, flag_type, severity, description, risk_score, flagged_date, status
            FROM audit_flags
            WHERE entity_type = 'contract' AND entity_id = $1
            ORDER BY flagged_date DESC
        """, contract_id)
        
        return {
            "contract": {
                "contract_id": contract.contract_id,
                "contract_number": contract.contract_number,
                "title": contract.title,
                "description": contract.description,
                "procurement_method": contract.procurement_method.value,
                "status": contract.status.value,
                "contracting_authority": contract.contracting_authority,
                "contract_value": contract.contract_value,
                "budget_allocated": contract.budget_allocated,
                "award_date": contract.award_date,
                "start_date": contract.start_date,
                "completion_date": contract.completion_date,
                "actual_completion": contract.actual_completion,
                "winning_bidder_id": contract.winning_bidder_id,
                "number_of_bidders": contract.number_of_bidders,
                "risk_score": contract.metadata.get('risk_score', 0.0),
                "metadata": contract.metadata
            },
            "bids": [
                {
                    "vendor_id": b.vendor_id,
                    "vendor_name": b.vendor_name,
                    "bid_amount": b.bid_amount,
                    "is_winner": b.is_winner,
                    "technical_score": b.technical_score
                }
                for b in bids
            ],
            "expenditures_summary": {
                "total_spent": sum(e.amount for e in expenditures),
                "count": len(expenditures)
            },
            "flags": [dict(f) for f in flags]
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching contract {contract_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch contract: {str(e)}")


@router.post("/contracts", response_model=Dict[str, Any])
async def create_contract(
    request: ContractCreateRequest,
    engine: AntiCorruptionEngine = Depends(get_engine)
):
    """
    Register new procurement contract
    """
    try:
        row = await engine.db_pool.fetchrow("""
            INSERT INTO procurement_contracts (
                tenant_id, contract_number, title, description,
                procurement_method, status, contracting_authority,
                contract_value, budget_allocated, award_date,
                start_date, completion_date, winning_bidder_id,
                number_of_bidders, metadata
            )
            VALUES ($1, $2, $3, $4, $5, 'draft', $6, $7, $8, $9, $10, $11, $12, $13, $14)
            RETURNING contract_id, created_at
        """, request.tenant_id, request.contract_number, request.title,
            request.description, request.procurement_method,
            request.contracting_authority, request.contract_value,
            request.budget_allocated, request.award_date, request.start_date,
            request.completion_date, request.winning_bidder_id,
            request.number_of_bidders, request.metadata)
        
        return {
            "contract_id": row['contract_id'],
            "contract_number": request.contract_number,
            "created_at": row['created_at'],
            "message": "Contract created successfully"
        }
    
    except Exception as e:
        logger.error(f"Error creating contract: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to create contract: {str(e)}")


# ============================================================================
# ANALYSIS ENDPOINTS
# ============================================================================

@router.post("/analyze", response_model=AnalysisResponse)
async def analyze_contract(
    request: ContractAnalysisRequest,
    background_tasks: BackgroundTasks,
    engine: AntiCorruptionEngine = Depends(get_engine)
):
    """
    Perform comprehensive corruption analysis on a contract
    """
    try:
        # Run analysis
        analysis = await engine.analyze_contract(
            contract_id=request.contract_id,
            tenant_id=request.tenant_id
        )
        
        # If high risk, create investigation case in background
        if analysis.requires_investigation:
            background_tasks.add_task(
                _auto_create_investigation_case,
                engine,
                request.tenant_id,
                request.contract_id,
                analysis
            )
        
        return AnalysisResponse(
            contract_id=analysis.contract_id,
            contract_number=analysis.contract_number,
            overall_risk_score=analysis.overall_risk_score,
            risk_level=analysis.risk_level.value,
            anomalies_detected=analysis.anomalies_detected,
            requires_investigation=analysis.requires_investigation,
            recommendations=analysis.recommendations
        )
    
    except Exception as e:
        logger.error(f"Error analyzing contract {request.contract_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@router.post("/analyze/batch")
async def analyze_contracts_batch(
    tenant_id: int,
    contract_ids: List[int],
    background_tasks: BackgroundTasks,
    engine: AntiCorruptionEngine = Depends(get_engine)
):
    """
    Analyze multiple contracts in batch
    """
    try:
        results = []
        
        for contract_id in contract_ids[:10]:  # Limit to 10 at a time
            try:
                analysis = await engine.analyze_contract(contract_id, tenant_id)
                results.append({
                    "contract_id": contract_id,
                    "status": "completed",
                    "risk_score": analysis.overall_risk_score,
                    "requires_investigation": analysis.requires_investigation
                })
            except Exception as e:
                results.append({
                    "contract_id": contract_id,
                    "status": "failed",
                    "error": str(e)
                })
        
        return {
            "analyzed": len([r for r in results if r['status'] == 'completed']),
            "failed": len([r for r in results if r['status'] == 'failed']),
            "results": results
        }
    
    except Exception as e:
        logger.error(f"Batch analysis error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Batch analysis failed: {str(e)}")


# ============================================================================
# ALERT MANAGEMENT ENDPOINTS
# ============================================================================

@router.get("/alerts", response_model=List[AlertResponse])
async def list_alerts(
    tenant_id: int = Query(..., description="Tenant ID"),
    status: Optional[str] = Query(None, description="Filter by status"),
    severity: Optional[str] = Query(None, description="Filter by severity"),
    flag_type: Optional[str] = Query(None, description="Filter by flag type"),
    from_date: Optional[date] = Query(None, description="From date"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    engine: AntiCorruptionEngine = Depends(get_engine)
):
    """
    List corruption alerts with filtering
    """
    try:
        query = """
            SELECT 
                flag_id, entity_type, entity_id, flag_type,
                severity, description, risk_score, flagged_date,
                status, reviewed
            FROM audit_flags
            WHERE tenant_id = $1
        """
        params = [tenant_id]
        param_count = 1
        
        if status:
            param_count += 1
            query += f" AND status = ${param_count}"
            params.append(status)
        
        if severity:
            param_count += 1
            query += f" AND severity = ${param_count}"
            params.append(severity)
        
        if flag_type:
            param_count += 1
            query += f" AND flag_type = ${param_count}"
            params.append(flag_type)
        
        if from_date:
            param_count += 1
            query += f" AND flagged_date >= ${param_count}"
            params.append(from_date)
        
        query += f"""
            ORDER BY 
                CASE severity 
                    WHEN 'urgent' THEN 1
                    WHEN 'critical' THEN 2
                    WHEN 'high' THEN 3
                    WHEN 'warning' THEN 4
                    ELSE 5
                END,
                flagged_date DESC
            LIMIT ${param_count + 1} OFFSET ${param_count + 2}
        """
        params.extend([limit, offset])
        
        rows = await engine.db_pool.fetch(query, *params)
        
        return [
            AlertResponse(
                flag_id=row['flag_id'],
                entity_type=row['entity_type'],
                entity_id=row['entity_id'],
                flag_type=row['flag_type'],
                severity=row['severity'],
                description=row['description'],
                risk_score=float(row['risk_score']),
                flagged_date=row['flagged_date'],
                status=row['status'],
                reviewed=row['reviewed']
            )
            for row in rows
        ]
    
    except Exception as e:
        logger.error(f"Error listing alerts: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to list alerts: {str(e)}")


@router.get("/alerts/{flag_id}", response_model=Dict[str, Any])
async def get_alert(
    flag_id: int,
    tenant_id: int = Query(..., description="Tenant ID"),
    engine: AntiCorruptionEngine = Depends(get_engine)
):
    """
    Get detailed alert information
    """
    try:
        row = await engine.db_pool.fetchrow("""
            SELECT *
            FROM audit_flags
            WHERE flag_id = $1 AND tenant_id = $2
        """, flag_id, tenant_id)
        
        if not row:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        return dict(row)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching alert {flag_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch alert: {str(e)}")


@router.put("/alerts/{flag_id}/status")
async def update_alert_status(
    flag_id: int,
    request: AlertUpdateRequest,
    tenant_id: int = Query(..., description="Tenant ID"),
    engine: AntiCorruptionEngine = Depends(get_engine)
):
    """
    Update alert status and review information
    """
    try:
        await engine.db_pool.execute("""
            UPDATE audit_flags
            SET status = $1,
                reviewed = TRUE,
                reviewed_by = $2,
                reviewed_date = NOW(),
                review_notes = $3,
                resolution = $4,
                updated_at = NOW()
            WHERE flag_id = $5 AND tenant_id = $6
        """, request.status, request.reviewed_by, request.review_notes,
            request.resolution, flag_id, tenant_id)
        
        return {"message": "Alert updated successfully"}
    
    except Exception as e:
        logger.error(f"Error updating alert {flag_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to update alert: {str(e)}")


@router.post("/alerts/generate")
async def generate_alerts(
    request: AlertGenerationRequest,
    background_tasks: BackgroundTasks,
    engine: AntiCorruptionEngine = Depends(get_engine)
):
    """
    Generate corruption alerts for recent activity
    """
    try:
        # Run alert generation in background
        background_tasks.add_task(
            _generate_alerts_background,
            engine,
            request.tenant_id,
            request.lookback_days
        )
        
        return {
            "message": "Alert generation started",
            "tenant_id": request.tenant_id,
            "lookback_days": request.lookback_days
        }
    
    except Exception as e:
        logger.error(f"Error generating alerts: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate alerts: {str(e)}")


# ============================================================================
# RISK SCORE ENDPOINTS
# ============================================================================

@router.get("/risk-scores", response_model=Dict[str, Any])
async def get_risk_scores_dashboard(
    tenant_id: int = Query(..., description="Tenant ID"),
    entity_type: Optional[str] = Query(None, description="Filter by entity type"),
    engine: AntiCorruptionEngine = Depends(get_engine)
):
    """
    Get risk scores dashboard
    """
    try:
        result = {
            "tenant_id": tenant_id,
            "timestamp": datetime.utcnow()
        }
        
        # High risk contracts
        contracts = await engine.db_pool.fetch("""
            SELECT contract_id, contract_number, title, contract_value, risk_score, risk_level
            FROM procurement_contracts
            WHERE tenant_id = $1 AND risk_score >= 0.60
            ORDER BY risk_score DESC
            LIMIT 10
        """, tenant_id)
        
        result['high_risk_contracts'] = [dict(c) for c in contracts]
        
        # High risk vendors
        vendors = await engine.db_pool.fetch("""
            SELECT vendor_id, vendor_name, risk_score, risk_level, contracts_awarded, red_flags_count
            FROM vendor_risk_profiles
            WHERE tenant_id = $1 AND risk_score >= 0.60
            ORDER BY risk_score DESC
            LIMIT 10
        """, tenant_id)
        
        result['high_risk_vendors'] = [dict(v) for v in vendors]
        
        # Risk distribution
        distribution = await engine.db_pool.fetch("""
            SELECT risk_level, COUNT(*) as count, SUM(contract_value) as total_value
            FROM procurement_contracts
            WHERE tenant_id = $1
            GROUP BY risk_level
        """, tenant_id)
        
        result['risk_distribution'] = [dict(d) for d in distribution]
        
        return result
    
    except Exception as e:
        logger.error(f"Error getting risk scores: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get risk scores: {str(e)}")


@router.post("/risk-scores/calculate", response_model=Dict[str, Any])
async def calculate_risk_score(
    request: RiskScoreRequest,
    engine: AntiCorruptionEngine = Depends(get_engine)
):
    """
    Calculate corruption risk score for an entity
    """
    try:
        risk_score = await engine.calculate_corruption_index(
            entity_type=request.entity_type,
            entity_id=request.entity_id,
            tenant_id=request.tenant_id
        )
        
        return {
            "entity_type": request.entity_type,
            "entity_id": request.entity_id,
            "risk_score": round(risk_score, 3),
            "calculated_at": datetime.utcnow()
        }
    
    except Exception as e:
        logger.error(f"Error calculating risk score: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Risk calculation failed: {str(e)}")


@router.get("/risk-scores/vendors/{vendor_id}", response_model=VendorRiskResponse)
async def get_vendor_risk_score(
    vendor_id: int,
    tenant_id: int = Query(..., description="Tenant ID"),
    engine: AntiCorruptionEngine = Depends(get_engine)
):
    """
    Get vendor risk profile
    """
    try:
        row = await engine.db_pool.fetchrow("""
            SELECT *
            FROM vendor_risk_profiles
            WHERE vendor_id = $1 AND tenant_id = $2
            ORDER BY assessment_date DESC
            LIMIT 1
        """, vendor_id, tenant_id)
        
        if not row:
            # Calculate new risk score
            vendor_data = await engine._fetch_vendor_data(vendor_id)
            market_data = await engine._fetch_market_data(None)
            vendor_risk = await engine.vendor_scorer.calculate_vendor_risk(
                vendor_id, vendor_data, market_data
            )
            
            return VendorRiskResponse(
                vendor_id=vendor_risk.vendor_id,
                vendor_name=vendor_risk.vendor_name,
                risk_score=vendor_risk.risk_score,
                risk_level=vendor_risk.risk_level.value,
                red_flags_count=vendor_risk.red_flags_count,
                contracts_awarded=vendor_risk.contracts_awarded,
                total_contract_value=vendor_risk.total_contract_value,
                win_rate=vendor_risk.win_rate,
                assessment_date=vendor_risk.assessment_date
            )
        
        return VendorRiskResponse(
            vendor_id=row['vendor_id'],
            vendor_name=row['vendor_name'],
            risk_score=float(row['risk_score']),
            risk_level=row['risk_level'],
            red_flags_count=row['red_flags_count'],
            contracts_awarded=row['contracts_awarded'],
            total_contract_value=float(row['total_contract_value']),
            win_rate=float(row['win_rate']),
            assessment_date=row['assessment_date']
        )
    
    except Exception as e:
        logger.error(f"Error fetching vendor risk: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch vendor risk: {str(e)}")


# ============================================================================
# INVESTIGATION ENDPOINTS
# ============================================================================

@router.get("/investigations", response_model=List[InvestigationResponse])
async def list_investigations(
    tenant_id: int = Query(..., description="Tenant ID"),
    status: Optional[str] = Query(None, description="Filter by status"),
    priority: Optional[str] = Query(None, description="Filter by priority"),
    limit: int = Query(100, ge=1, le=500),
    engine: AntiCorruptionEngine = Depends(get_engine)
):
    """
    List investigation cases
    """
    try:
        query = """
            SELECT 
                case_id, case_number, title, case_type, status,
                priority, alleged_amount, lead_investigator, opened_date,
                EXTRACT(DAY FROM NOW() - opened_date)::INTEGER as days_open
            FROM investigation_cases
            WHERE tenant_id = $1
        """
        params = [tenant_id]
        
        if status:
            params.append(status)
            query += f" AND status = ${len(params)}"
        
        if priority:
            params.append(priority)
            query += f" AND priority = ${len(params)}"
        
        query += f"""
            ORDER BY 
                CASE priority
                    WHEN 'urgent' THEN 1
                    WHEN 'critical' THEN 2
                    WHEN 'high' THEN 3
                    ELSE 4
                END,
                opened_date DESC
            LIMIT ${len(params) + 1}
        """
        params.append(limit)
        
        rows = await engine.db_pool.fetch(query, *params)
        
        return [
            InvestigationResponse(
                case_id=row['case_id'],
                case_number=row['case_number'],
                title=row['title'],
                case_type=row['case_type'],
                status=row['status'],
                priority=row['priority'],
                alleged_amount=float(row['alleged_amount']) if row['alleged_amount'] else None,
                lead_investigator=row['lead_investigator'],
                opened_date=row['opened_date'],
                days_open=row['days_open']
            )
            for row in rows
        ]
    
    except Exception as e:
        logger.error(f"Error listing investigations: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to list investigations: {str(e)}")


@router.post("/investigations", response_model=Dict[str, Any])
async def create_investigation(
    request: InvestigationCreateRequest,
    engine: AntiCorruptionEngine = Depends(get_engine)
):
    """
    Create new investigation case
    """
    try:
        # Generate case number
        case_number = f"INV-{datetime.utcnow().strftime('%Y%m%d')}-{await _get_next_case_sequence(engine, request.tenant_id)}"
        
        row = await engine.db_pool.fetchrow("""
            INSERT INTO investigation_cases (
                tenant_id, case_number, title, case_type, status,
                priority, entities_under_investigation, alleged_amount,
                lead_investigator
            )
            VALUES ($1, $2, $3, $4, 'open', $5, $6, $7, $8)
            RETURNING case_id, opened_date
        """, request.tenant_id, case_number, request.title, request.case_type,
            request.priority, request.entities_under_investigation,
            request.alleged_amount, request.lead_investigator)
        
        return {
            "case_id": row['case_id'],
            "case_number": case_number,
            "opened_date": row['opened_date'],
            "message": "Investigation case created successfully"
        }
    
    except Exception as e:
        logger.error(f"Error creating investigation: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to create investigation: {str(e)}")


# ============================================================================
# DASHBOARD ENDPOINT
# ============================================================================

@router.get("/dashboard", response_model=DashboardResponse)
async def get_dashboard(
    tenant_id: int = Query(..., description="Tenant ID"),
    from_date: Optional[date] = Query(None, description="From date"),
    to_date: Optional[date] = Query(None, description="To date"),
    engine: AntiCorruptionEngine = Depends(get_engine)
):
    """
    Get comprehensive anti-corruption dashboard
    """
    try:
        row = await engine.db_pool.fetchrow("""
            SELECT * FROM v_anti_corruption_dashboard
        """)
        
        return DashboardResponse(
            high_risk_contracts=row['high_risk_contracts'],
            open_flags=row['open_flags'],
            active_patterns=row['active_patterns'],
            active_investigations=row['active_investigations'],
            blacklisted_vendors=row['blacklisted_vendors'],
            high_risk_vendors=row['high_risk_vendors'],
            total_value_at_risk=float(row['total_value_at_risk']),
            total_alleged_amount=float(row['total_alleged_amount']),
            total_recovered_amount=float(row['total_recovered_amount']),
            period_start=from_date,
            period_end=to_date
        )
    
    except Exception as e:
        logger.error(f"Error getting dashboard: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get dashboard: {str(e)}")


# ============================================================================
# HEALTH CHECK
# ============================================================================

@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Check engine health status
    """
    engine = get_anti_corruption_engine()
    
    return HealthResponse(
        status="healthy" if engine else "unavailable",
        engine_available=engine is not None
    )


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

async def _generate_alerts_background(
    engine: AntiCorruptionEngine,
    tenant_id: int,
    lookback_days: int
):
    """Generate alerts in background"""
    try:
        alerts = await engine.generate_alerts(tenant_id, lookback_days)
        logger.info(f"Generated {len(alerts)} alerts for tenant {tenant_id}")
    except Exception as e:
        logger.error(f"Background alert generation failed: {str(e)}")


async def _auto_create_investigation_case(
    engine: AntiCorruptionEngine,
    tenant_id: int,
    contract_id: int,
    analysis: ContractAnomalyAnalysis
):
    """Auto-create investigation case for high-risk contracts"""
    try:
        case_number = f"AUTO-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
        
        await engine.db_pool.execute("""
            INSERT INTO investigation_cases (
                tenant_id, case_number, title, case_type, status,
                priority, entities_under_investigation, alleged_amount,
                lead_investigator
            )
            VALUES ($1, $2, $3, 'corruption', 'open', 'high', $4, $5, 'System')
        """, tenant_id, case_number,
            f"Auto-Investigation: Contract {analysis.contract_number}",
            [{"type": "contract", "id": contract_id}],
            analysis.price_analysis.get('potential_overcharge', 0))
        
        logger.info(f"Auto-created investigation case {case_number} for contract {contract_id}")
    
    except Exception as e:
        logger.error(f"Failed to auto-create investigation case: {str(e)}")


async def _get_next_case_sequence(engine: AntiCorruptionEngine, tenant_id: int) -> int:
    """Get next case sequence number"""
    row = await engine.db_pool.fetchrow("""
        SELECT COUNT(*) + 1 as next_seq
        FROM investigation_cases
        WHERE tenant_id = $1
    """, tenant_id)
    
    return row['next_seq']
