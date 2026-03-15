"""
Anti-Corruption Analytics Engine
Phase 34: Enterprise Platform - Digital Employees System

This engine detects financial irregularities, procurement anomalies, and suspicious
patterns in government projects and contracts to combat corruption.

Created: March 7, 2026
"""

import asyncio
import asyncpg
import json
import logging
import math
import numpy as np
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any, Tuple
from dataclasses import dataclass, field, asdict
from enum import Enum
from collections import defaultdict

logger = logging.getLogger(__name__)


# ============================================================================
# ENUMERATIONS
# ============================================================================

class ContractStatus(Enum):
    """Contract status types"""
    DRAFT = "draft"
    TENDER = "tender"
    AWARDED = "awarded"
    ACTIVE = "active"
    COMPLETED = "completed"
    TERMINATED = "terminated"
    UNDER_INVESTIGATION = "under_investigation"
    SUSPENDED = "suspended"


class ProcurementMethod(Enum):
    """Procurement method types"""
    OPEN_TENDER = "open_tender"
    SELECTIVE_TENDER = "selective_tender"
    DIRECT_AWARD = "direct_award"
    FRAMEWORK_AGREEMENT = "framework_agreement"
    EMERGENCY_PROCUREMENT = "emergency_procurement"


class RiskLevel(Enum):
    """Risk level classifications"""
    VERY_LOW = "very_low"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AlertSeverity(Enum):
    """Alert severity levels"""
    INFO = "info"
    WARNING = "warning"
    HIGH = "high"
    CRITICAL = "critical"
    URGENT = "urgent"


class AlertType(Enum):
    """Types of corruption alerts"""
    BID_COLLUSION = "bid_collusion"
    PRICE_INFLATION = "price_inflation"
    VENDOR_FAVORITISM = "vendor_favoritism"
    CONTRACT_SPLITTING = "contract_splitting"
    TIMELINE_MANIPULATION = "timeline_manipulation"
    BUDGET_OVERRUN = "budget_overrun"
    CONFLICT_OF_INTEREST = "conflict_of_interest"
    DOCUMENT_FORGERY = "document_forgery"
    KICKBACK_PATTERN = "kickback_pattern"


class InvestigationStatus(Enum):
    """Investigation case status"""
    OPEN = "open"
    INVESTIGATING = "investigating"
    EVIDENCE_COLLECTION = "evidence_collection"
    CLOSED_NO_EVIDENCE = "closed_no_evidence"
    CLOSED_WITH_ACTION = "closed_with_action"
    REFERRED_PROSECUTION = "referred_prosecution"


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class ProcurementContract:
    """Procurement contract data"""
    contract_id: int
    tenant_id: int
    contract_number: str
    title: str
    description: str
    procurement_method: ProcurementMethod
    status: ContractStatus
    contracting_authority: str
    contract_value: float
    budget_allocated: float
    award_date: Optional[datetime]
    start_date: Optional[datetime]
    completion_date: Optional[datetime]
    actual_completion: Optional[datetime]
    winning_bidder_id: Optional[int]
    number_of_bidders: int
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class ContractBidder:
    """Bidder information"""
    bidder_id: int
    contract_id: int
    vendor_id: int
    vendor_name: str
    bid_amount: float
    bid_submitted_date: datetime
    technical_score: Optional[float]
    is_winner: bool
    disqualification_reason: Optional[str]
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ProjectExpenditure:
    """Project expenditure tracking"""
    expenditure_id: int
    contract_id: int
    tenant_id: int
    category: str
    amount: float
    expenditure_date: datetime
    description: str
    approved_by: str
    payment_method: str
    invoice_number: Optional[str]
    variance_from_budget: float
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AuditFlag:
    """Audit flag for suspicious activity"""
    flag_id: int
    tenant_id: int
    entity_type: str  # contract, vendor, project
    entity_id: int
    flag_type: AlertType
    severity: AlertSeverity
    description: str
    evidence: Dict[str, Any]
    risk_score: float
    flagged_date: datetime
    reviewed: bool
    review_notes: Optional[str]
    status: str


@dataclass
class CorruptionPattern:
    """Detected corruption pattern"""
    pattern_id: int
    tenant_id: int
    pattern_type: AlertType
    entities_involved: List[int]
    description: str
    confidence_score: float
    risk_score: float
    evidence_summary: Dict[str, Any]
    detected_date: datetime
    occurrences: int


@dataclass
class VendorRiskScore:
    """Vendor risk assessment"""
    vendor_id: int
    vendor_name: str
    risk_score: float
    risk_level: RiskLevel
    risk_factors: Dict[str, float]
    red_flags_count: int
    contracts_awarded: int
    total_contract_value: float
    win_rate: float
    performance_issues: int
    late_deliveries: int
    budget_overruns: int
    conflicts_of_interest: int
    assessment_date: datetime


@dataclass
class ContractAnomalyAnalysis:
    """Contract anomaly analysis result"""
    contract_id: int
    contract_number: str
    overall_risk_score: float
    risk_level: RiskLevel
    anomalies_detected: List[Dict[str, Any]]
    price_analysis: Dict[str, Any]
    timeline_analysis: Dict[str, Any]
    vendor_analysis: Dict[str, Any]
    bid_analysis: Dict[str, Any]
    recommendations: List[str]
    requires_investigation: bool


@dataclass
class InvestigationCase:
    """Investigation case"""
    case_id: int
    tenant_id: int
    case_number: str
    title: str
    case_type: AlertType
    status: InvestigationStatus
    priority: AlertSeverity
    entities_under_investigation: List[int]
    alleged_amount: float
    evidence_collected: Dict[str, Any]
    findings: Optional[str]
    opened_date: datetime
    closed_date: Optional[datetime]
    investigator: str
    outcome: Optional[str]


# ============================================================================
# ANOMALY DETECTION MODELS
# ============================================================================

class BidCollusionDetector:
    """Detects bid rigging and collusion patterns"""
    
    def __init__(self):
        self.collusion_threshold = 0.75
        
    async def detect_collusion(
        self,
        contract_id: int,
        bids: List[ContractBidder],
        historical_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Detect bid collusion using multiple signals:
        - Bid rotation patterns
        - Suspiciously similar bid amounts
        - Repeated vendor combinations
        - Complementary bidding
        """
        
        if len(bids) < 2:
            return {
                "collusion_detected": False,
                "confidence": 0.0,
                "signals": []
            }
        
        signals = []
        signal_weights = []
        
        # 1. Bid rotation pattern detection
        rotation_score = self._detect_rotation_pattern(bids, historical_data)
        if rotation_score > 0.6:
            signals.append({
                "type": "rotation_pattern",
                "score": rotation_score,
                "description": "Vendors appear to be taking turns winning contracts"
            })
            signal_weights.append(rotation_score * 0.35)
        
        # 2. Suspiciously similar bids
        similarity_score = self._detect_bid_similarity(bids)
        if similarity_score > 0.7:
            signals.append({
                "type": "bid_similarity",
                "score": similarity_score,
                "description": "Multiple bids are suspiciously similar"
            })
            signal_weights.append(similarity_score * 0.30)
        
        # 3. Complementary bidding (cover bidding)
        complementary_score = self._detect_complementary_bidding(bids)
        if complementary_score > 0.6:
            signals.append({
                "type": "complementary_bidding",
                "score": complementary_score,
                "description": "Evidence of cover bidding detected"
            })
            signal_weights.append(complementary_score * 0.25)
        
        # 4. Repeated vendor combinations
        combination_score = self._detect_vendor_combinations(bids, historical_data)
        if combination_score > 0.65:
            signals.append({
                "type": "repeated_combinations",
                "score": combination_score,
                "description": "Same vendors repeatedly bid together"
            })
            signal_weights.append(combination_score * 0.10)
        
        # Calculate overall collusion confidence
        if signal_weights:
            confidence = sum(signal_weights) / sum([0.35, 0.30, 0.25, 0.10])
        else:
            confidence = 0.0
        
        collusion_detected = confidence >= self.collusion_threshold
        
        if collusion_detected:
            logger.warning(f"Bid collusion detected for contract {contract_id} (confidence: {confidence:.2f})")
        
        return {
            "collusion_detected": collusion_detected,
            "confidence": round(confidence, 3),
            "signals": signals,
            "vendors_involved": [b.vendor_id for b in bids]
        }
    
    def _detect_rotation_pattern(
        self,
        bids: List[ContractBidder],
        historical_data: Dict[str, Any]
    ) -> float:
        """Detect if vendors are rotating contract wins"""
        
        vendor_ids = [b.vendor_id for b in bids]
        win_history = historical_data.get('vendor_win_history', {})
        
        # Check if these vendors have won contracts in rotation
        rotation_count = 0
        total_checks = 0
        
        for vendor_id in vendor_ids:
            if vendor_id in win_history:
                wins = win_history[vendor_id]
                # Check if vendor won after other vendors in this group
                for other_vendor in vendor_ids:
                    if other_vendor != vendor_id and other_vendor in win_history:
                        # Check alternating pattern
                        total_checks += 1
                        if self._check_alternating_pattern(wins, win_history[other_vendor]):
                            rotation_count += 1
        
        if total_checks == 0:
            return 0.0
        
        return rotation_count / total_checks
    
    def _check_alternating_pattern(self, wins1: List[datetime], wins2: List[datetime]) -> bool:
        """Check if two vendors won contracts in alternating pattern"""
        # Simplified check: if they never won consecutively, it's suspicious
        all_wins = sorted(wins1 + wins2, key=lambda x: x)
        
        if len(all_wins) < 4:
            return False
        
        alternating = 0
        for i in range(len(all_wins) - 1):
            win1_current = all_wins[i] in wins1
            win1_next = all_wins[i + 1] in wins1
            
            if win1_current != win1_next:
                alternating += 1
        
        return alternating / (len(all_wins) - 1) > 0.7
    
    def _detect_bid_similarity(self, bids: List[ContractBidder]) -> float:
        """Detect suspiciously similar bid amounts"""
        
        if len(bids) < 2:
            return 0.0
        
        bid_amounts = [b.bid_amount for b in bids]
        bid_amounts.sort()
        
        # Calculate percentage differences between consecutive bids
        differences = []
        for i in range(len(bid_amounts) - 1):
            diff_pct = abs(bid_amounts[i+1] - bid_amounts[i]) / bid_amounts[i]
            differences.append(diff_pct)
        
        # Bids within 1-3% of each other are suspicious
        suspicious_count = sum(1 for d in differences if 0.01 <= d <= 0.03)
        
        if len(differences) == 0:
            return 0.0
        
        similarity_score = suspicious_count / len(differences)
        
        return similarity_score
    
    def _detect_complementary_bidding(self, bids: List[ContractBidder]) -> float:
        """Detect cover bidding (intentionally high bids)"""
        
        if len(bids) < 3:
            return 0.0
        
        bid_amounts = sorted([b.bid_amount for b in bids])
        winning_bid = bid_amounts[0]
        
        # Cover bids are typically just above winning bid with regular increments
        cover_count = 0
        
        for i in range(1, len(bid_amounts)):
            # Check if bid is suspiciously higher (5-15% more than previous)
            diff_from_previous = (bid_amounts[i] - bid_amounts[i-1]) / bid_amounts[i-1]
            
            if 0.05 <= diff_from_previous <= 0.15:
                cover_count += 1
        
        if len(bid_amounts) <= 1:
            return 0.0
        
        return cover_count / (len(bid_amounts) - 1)
    
    def _detect_vendor_combinations(
        self,
        bids: List[ContractBidder],
        historical_data: Dict[str, Any]
    ) -> float:
        """Detect if same vendors repeatedly bid together"""
        
        vendor_ids = set(b.vendor_id for b in bids)
        past_combinations = historical_data.get('vendor_combinations', [])
        
        if not past_combinations:
            return 0.0
        
        # Check how often this vendor combination has appeared
        match_count = 0
        for past_combo in past_combinations:
            past_set = set(past_combo)
            overlap = len(vendor_ids.intersection(past_set))
            
            if overlap >= len(vendor_ids) * 0.7:  # 70% overlap
                match_count += 1
        
        # If this combination appears too frequently, it's suspicious
        frequency = match_count / len(past_combinations)
        
        return min(frequency * 2, 1.0)  # Scale up to 1.0


class PriceInflationDetector:
    """Detects inflated pricing and budget manipulation"""
    
    def __init__(self):
        self.inflation_threshold = 1.20  # 20% above market rate
        
    async def detect_price_inflation(
        self,
        contract: ProcurementContract,
        market_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Detect price inflation using:
        - Market comparison
        - Historical price trends
        - Similar contract analysis
        - Cost breakdown validation
        """
        
        signals = []
        
        # 1. Market rate comparison
        market_score = self._compare_to_market_rate(contract, market_data)
        if market_score > 0.6:
            signals.append({
                "type": "market_deviation",
                "score": market_score,
                "description": f"Contract price {market_score*100:.0f}% above market rate"
            })
        
        # 2. Historical price trend analysis
        historical_score = self._analyze_price_trend(contract, market_data)
        if historical_score > 0.6:
            signals.append({
                "type": "historical_deviation",
                "score": historical_score,
                "description": "Price significantly exceeds historical trend"
            })
        
        # 3. Similar contract comparison
        similar_score = self._compare_similar_contracts(contract, market_data)
        if similar_score > 0.6:
            signals.append({
                "type": "peer_comparison",
                "score": similar_score,
                "description": "Price higher than similar contracts"
            })
        
        # 4. Unit cost analysis
        unit_cost_score = self._analyze_unit_costs(contract, market_data)
        if unit_cost_score > 0.6:
            signals.append({
                "type": "unit_cost_anomaly",
                "score": unit_cost_score,
                "description": "Unit costs appear inflated"
            })
        
        # Calculate overall inflation score
        if signals:
            avg_score = sum(s['score'] for s in signals) / len(signals)
        else:
            avg_score = 0.0
        
        inflation_detected = avg_score > 0.6
        
        return {
            "inflation_detected": inflation_detected,
            "inflation_score": round(avg_score, 3),
            "estimated_fair_value": self._estimate_fair_value(contract, market_data),
            "potential_overcharge": contract.contract_value - self._estimate_fair_value(contract, market_data),
            "signals": signals
        }
    
    def _compare_to_market_rate(
        self,
        contract: ProcurementContract,
        market_data: Dict[str, Any]
    ) -> float:
        """Compare contract price to market rates"""
        
        market_rate = market_data.get('average_market_price', 0)
        
        if market_rate == 0:
            return 0.0
        
        price_ratio = contract.contract_value / market_rate
        
        if price_ratio > self.inflation_threshold:
            deviation = (price_ratio - 1.0)
            return min(deviation, 1.0)
        
        return 0.0
    
    def _analyze_price_trend(
        self,
        contract: ProcurementContract,
        market_data: Dict[str, Any]
    ) -> float:
        """Analyze if price deviates from historical trend"""
        
        historical_prices = market_data.get('historical_prices', [])
        
        if len(historical_prices) < 3:
            return 0.0
        
        # Calculate average historical price and trend
        avg_historical = np.mean(historical_prices)
        
        if avg_historical == 0:
            return 0.0
        
        # Expected price based on trend
        trend_factor = market_data.get('inflation_rate', 0.03)  # 3% default
        expected_price = avg_historical * (1 + trend_factor)
        
        deviation = (contract.contract_value - expected_price) / expected_price
        
        return max(0.0, min(deviation, 1.0))
    
    def _compare_similar_contracts(
        self,
        contract: ProcurementContract,
        market_data: Dict[str, Any]
    ) -> float:
        """Compare to similar contracts"""
        
        similar_contracts = market_data.get('similar_contracts', [])
        
        if not similar_contracts:
            return 0.0
        
        avg_similar = np.mean(similar_contracts)
        
        if avg_similar == 0:
            return 0.0
        
        deviation = (contract.contract_value - avg_similar) / avg_similar
        
        return max(0.0, min(deviation, 1.0))
    
    def _analyze_unit_costs(
        self,
        contract: ProcurementContract,
        market_data: Dict[str, Any]
    ) -> float:
        """Analyze unit cost breakdown"""
        
        unit_costs = contract.metadata.get('unit_costs', {})
        market_unit_costs = market_data.get('market_unit_costs', {})
        
        if not unit_costs or not market_unit_costs:
            return 0.0
        
        deviations = []
        
        for item, cost in unit_costs.items():
            market_cost = market_unit_costs.get(item, 0)
            
            if market_cost > 0:
                deviation = (cost - market_cost) / market_cost
                if deviation > 0.15:  # 15% above market
                    deviations.append(deviation)
        
        if not deviations:
            return 0.0
        
        avg_deviation = np.mean(deviations)
        
        return min(avg_deviation, 1.0)
    
    def _estimate_fair_value(
        self,
        contract: ProcurementContract,
        market_data: Dict[str, Any]
    ) -> float:
        """Estimate fair market value for contract"""
        
        market_rate = market_data.get('average_market_price', 0)
        similar_avg = np.mean(market_data.get('similar_contracts', [0]))
        
        if market_rate > 0 and similar_avg > 0:
            return (market_rate + similar_avg) / 2
        elif market_rate > 0:
            return market_rate
        elif similar_avg > 0:
            return similar_avg
        else:
            return contract.contract_value * 0.85  # Assume 15% potential savings


class ProjectDelayAnalyzer:
    """Analyzes project delays and timeline manipulation"""
    
    def __init__(self):
        self.delay_threshold_days = 30
        
    async def analyze_project_delays(
        self,
        contract: ProcurementContract,
        expenditures: List[ProjectExpenditure]
    ) -> Dict[str, Any]:
        """
        Analyze project delays using:
        - Timeline deviation analysis
        - Milestone achievement tracking
        - Budget burn rate analysis
        - Extension pattern detection
        """
        
        if not contract.actual_completion and not contract.completion_date:
            return {"insufficient_data": True}
        
        signals = []
        
        # 1. Calculate delay
        delay_days = self._calculate_delay_days(contract)
        
        if delay_days > self.delay_threshold_days:
            signals.append({
                "type": "significant_delay",
                "delay_days": delay_days,
                "description": f"Project delayed by {delay_days} days"
            })
        
        # 2. Analyze extension patterns
        extension_score = self._analyze_extensions(contract)
        if extension_score > 0.6:
            signals.append({
                "type": "suspicious_extensions",
                "score": extension_score,
                "description": "Multiple extensions without clear justification"
            })
        
        # 3. Budget burn rate analysis
        burn_rate_score = self._analyze_burn_rate(contract, expenditures)
        if burn_rate_score > 0.6:
            signals.append({
                "type": "abnormal_burn_rate",
                "score": burn_rate_score,
                "description": "Unusual spending pattern detected"
            })
        
        # 4. Timeline manipulation detection
        manipulation_score = self._detect_timeline_manipulation(contract)
        if manipulation_score > 0.6:
            signals.append({
                "type": "timeline_manipulation",
                "score": manipulation_score,
                "description": "Evidence of timeline manipulation"
            })
        
        return {
            "delay_detected": delay_days > self.delay_threshold_days,
            "delay_days": delay_days,
            "delay_percentage": self._calculate_delay_percentage(contract),
            "signals": signals,
            "requires_investigation": len(signals) >= 2
        }
    
    def _calculate_delay_days(self, contract: ProcurementContract) -> int:
        """Calculate number of days delayed"""
        
        if not contract.completion_date:
            return 0
        
        actual = contract.actual_completion or datetime.utcnow()
        planned = contract.completion_date
        
        delay = (actual - planned).days
        
        return max(0, delay)
    
    def _calculate_delay_percentage(self, contract: ProcurementContract) -> float:
        """Calculate delay as percentage of original timeline"""
        
        if not contract.start_date or not contract.completion_date:
            return 0.0
        
        original_duration = (contract.completion_date - contract.start_date).days
        delay_days = self._calculate_delay_days(contract)
        
        if original_duration == 0:
            return 0.0
        
        return (delay_days / original_duration) * 100
    
    def _analyze_extensions(self, contract: ProcurementContract) -> float:
        """Analyze contract extension patterns"""
        
        extensions = contract.metadata.get('extensions', [])
        
        if not extensions:
            return 0.0
        
        # Multiple extensions without justification are suspicious
        unjustified_count = sum(1 for ext in extensions if not ext.get('justification'))
        
        if len(extensions) == 0:
            return 0.0
        
        score = unjustified_count / len(extensions)
        
        # More extensions = higher suspicion
        if len(extensions) > 3:
            score = min(score * 1.5, 1.0)
        
        return score
    
    def _analyze_burn_rate(
        self,
        contract: ProcurementContract,
        expenditures: List[ProjectExpenditure]
    ) -> float:
        """Analyze budget burn rate patterns"""
        
        if not expenditures:
            return 0.0
        
        # Calculate expected vs actual burn rate
        total_spent = sum(e.amount for e in expenditures)
        budget = contract.budget_allocated
        
        if budget == 0:
            return 0.0
        
        # Calculate time elapsed
        if not contract.start_date:
            return 0.0
        
        days_elapsed = (datetime.utcnow() - contract.start_date).days
        total_days = (contract.completion_date - contract.start_date).days if contract.completion_date else 365
        
        if total_days == 0:
            return 0.0
        
        expected_spent = budget * (days_elapsed / total_days)
        
        # Abnormal if significantly different from expected
        deviation = abs(total_spent - expected_spent) / expected_spent if expected_spent > 0 else 0
        
        return min(deviation, 1.0)
    
    def _detect_timeline_manipulation(self, contract: ProcurementContract) -> float:
        """Detect timeline manipulation attempts"""
        
        manipulation_indicators = 0
        
        # Check for backdating
        if contract.metadata.get('backdated_documents', False):
            manipulation_indicators += 1
        
        # Check for frequent timeline revisions
        revisions = contract.metadata.get('timeline_revisions', [])
        if len(revisions) > 5:
            manipulation_indicators += 1
        
        # Check for completion date changes near deadline
        if contract.metadata.get('last_minute_changes', False):
            manipulation_indicators += 1
        
        # Check for missing milestone documentation
        milestones = contract.metadata.get('milestones', [])
        documented = sum(1 for m in milestones if m.get('documentation'))
        
        if milestones and documented / len(milestones) < 0.5:
            manipulation_indicators += 1
        
        return min(manipulation_indicators / 4, 1.0)


class VendorRiskScorer:
    """Scores vendor corruption risk"""
    
    def __init__(self):
        self.risk_weights = {
            'win_rate': 0.20,
            'performance_issues': 0.20,
            'budget_overruns': 0.15,
            'conflicts_of_interest': 0.15,
            'late_deliveries': 0.10,
            'contract_concentration': 0.10,
            'political_connections': 0.10
        }
        
    async def calculate_vendor_risk(
        self,
        vendor_id: int,
        vendor_data: Dict[str, Any],
        market_context: Dict[str, Any]
    ) -> VendorRiskScore:
        """
        Calculate comprehensive vendor risk score
        """
        
        risk_factors = {}
        
        # 1. Abnormally high win rate
        win_rate_risk = self._calculate_win_rate_risk(vendor_data, market_context)
        risk_factors['win_rate'] = win_rate_risk
        
        # 2. Performance issues
        performance_risk = self._calculate_performance_risk(vendor_data)
        risk_factors['performance_issues'] = performance_risk
        
        # 3. Budget overrun frequency
        budget_risk = self._calculate_budget_overrun_risk(vendor_data)
        risk_factors['budget_overruns'] = budget_risk
        
        # 4. Conflicts of interest
        conflict_risk = self._detect_conflicts_of_interest(vendor_data)
        risk_factors['conflicts_of_interest'] = conflict_risk
        
        # 5. Late delivery patterns
        delivery_risk = self._calculate_delivery_risk(vendor_data)
        risk_factors['late_deliveries'] = delivery_risk
        
        # 6. Contract concentration (too many contracts from single authority)
        concentration_risk = self._calculate_concentration_risk(vendor_data)
        risk_factors['contract_concentration'] = concentration_risk
        
        # 7. Political connections
        political_risk = self._assess_political_connections(vendor_data)
        risk_factors['political_connections'] = political_risk
        
        # Calculate overall risk score
        overall_risk = sum(
            risk_factors[factor] * self.risk_weights[factor]
            for factor in risk_factors
        )
        
        # Count red flags
        red_flags = sum(1 for score in risk_factors.values() if score > 0.7)
        
        # Determine risk level
        risk_level = self._determine_risk_level(overall_risk)
        
        return VendorRiskScore(
            vendor_id=vendor_id,
            vendor_name=vendor_data['vendor_name'],
            risk_score=round(overall_risk, 3),
            risk_level=risk_level,
            risk_factors=risk_factors,
            red_flags_count=red_flags,
            contracts_awarded=vendor_data.get('contracts_awarded', 0),
            total_contract_value=vendor_data.get('total_contract_value', 0.0),
            win_rate=vendor_data.get('win_rate', 0.0),
            performance_issues=vendor_data.get('performance_issues', 0),
            late_deliveries=vendor_data.get('late_deliveries', 0),
            budget_overruns=vendor_data.get('budget_overruns', 0),
            conflicts_of_interest=vendor_data.get('conflicts_of_interest', 0),
            assessment_date=datetime.utcnow()
        )
    
    def _calculate_win_rate_risk(
        self,
        vendor_data: Dict[str, Any],
        market_context: Dict[str, Any]
    ) -> float:
        """Calculate risk based on win rate"""
        
        win_rate = vendor_data.get('win_rate', 0.0)
        market_avg = market_context.get('average_win_rate', 0.15)
        
        # Win rate significantly above market average is suspicious
        if win_rate > market_avg * 2:
            excess = (win_rate - market_avg) / market_avg
            return min(excess, 1.0)
        
        return 0.0
    
    def _calculate_performance_risk(self, vendor_data: Dict[str, Any]) -> float:
        """Calculate risk based on performance issues"""
        
        issues = vendor_data.get('performance_issues', 0)
        total_contracts = vendor_data.get('contracts_awarded', 1)
        
        issue_rate = issues / total_contracts
        
        return min(issue_rate, 1.0)
    
    def _calculate_budget_overrun_risk(self, vendor_data: Dict[str, Any]) -> float:
        """Calculate risk based on budget overruns"""
        
        overruns = vendor_data.get('budget_overruns', 0)
        total_contracts = vendor_data.get('contracts_awarded', 1)
        
        overrun_rate = overruns / total_contracts
        
        return min(overrun_rate, 1.0)
    
    def _detect_conflicts_of_interest(self, vendor_data: Dict[str, Any]) -> float:
        """Detect conflicts of interest"""
        
        conflicts = vendor_data.get('conflicts_of_interest', 0)
        
        if conflicts > 0:
            return min(conflicts / 3, 1.0)
        
        return 0.0
    
    def _calculate_delivery_risk(self, vendor_data: Dict[str, Any]) -> float:
        """Calculate risk based on late deliveries"""
        
        late = vendor_data.get('late_deliveries', 0)
        total = vendor_data.get('contracts_awarded', 1)
        
        late_rate = late / total
        
        return min(late_rate, 1.0)
    
    def _calculate_concentration_risk(self, vendor_data: Dict[str, Any]) -> float:
        """Calculate risk based on contract concentration"""
        
        contracts = vendor_data.get('contracts_by_authority', {})
        
        if not contracts:
            return 0.0
        
        total = sum(contracts.values())
        
        if total == 0:
            return 0.0
        
        # Calculate Herfindahl index
        hhi = sum((count/total)**2 for count in contracts.values())
        
        # High concentration (HHI > 0.25) is risky
        if hhi > 0.25:
            return min((hhi - 0.25) / 0.75, 1.0)
        
        return 0.0
    
    def _assess_political_connections(self, vendor_data: Dict[str, Any]) -> float:
        """Assess risk from political connections"""
        
        connections = vendor_data.get('political_connections', [])
        
        if not connections:
            return 0.0
        
        # More connections = higher risk
        return min(len(connections) / 5, 1.0)
    
    def _determine_risk_level(self, risk_score: float) -> RiskLevel:
        """Determine risk level from score"""
        
        if risk_score >= 0.80:
            return RiskLevel.CRITICAL
        elif risk_score >= 0.60:
            return RiskLevel.HIGH
        elif risk_score >= 0.40:
            return RiskLevel.MEDIUM
        elif risk_score >= 0.20:
            return RiskLevel.LOW
        else:
            return RiskLevel.VERY_LOW


# ============================================================================
# MAIN ENGINE CLASS
# ============================================================================

class AntiCorruptionEngine:
    """Main Anti-Corruption Analytics Engine"""
    
    def __init__(self, db_pool: asyncpg.Pool):
        self.db_pool = db_pool
        
        # Initialize detectors
        self.collusion_detector = BidCollusionDetector()
        self.price_detector = PriceInflationDetector()
        self.delay_analyzer = ProjectDelayAnalyzer()
        self.vendor_scorer = VendorRiskScorer()
        
        logger.info("Anti-Corruption Engine initialized")
    
    async def analyze_contract(
        self,
        contract_id: int,
        tenant_id: int
    ) -> ContractAnomalyAnalysis:
        """
        Perform comprehensive contract analysis
        """
        
        # Fetch contract data
        contract = await self._fetch_contract(contract_id)
        bids = await self._fetch_contract_bids(contract_id)
        expenditures = await self._fetch_expenditures(contract_id)
        
        # Fetch market context
        market_data = await self._fetch_market_data(contract)
        historical_data = await self._fetch_historical_data(tenant_id)
        
        anomalies = []
        
        # 1. Bid collusion detection
        if bids:
            collusion_result = await self.collusion_detector.detect_collusion(
                contract_id, bids, historical_data
            )
            
            if collusion_result['collusion_detected']:
                anomalies.append({
                    "type": "bid_collusion",
                    "severity": "critical",
                    "confidence": collusion_result['confidence'],
                    "details": collusion_result
                })
        
        # 2. Price inflation detection
        price_result = await self.price_detector.detect_price_inflation(
            contract, market_data
        )
        
        if price_result['inflation_detected']:
            anomalies.append({
                "type": "price_inflation",
                "severity": "high",
                "confidence": price_result['inflation_score'],
                "details": price_result
            })
        
        # 3. Project delay analysis
        delay_result = await self.delay_analyzer.analyze_project_delays(
            contract, expenditures
        )
        
        if delay_result.get('delay_detected'):
            anomalies.append({
                "type": "project_delay",
                "severity": "medium",
                "details": delay_result
            })
        
        # 4. Vendor risk analysis
        if contract.winning_bidder_id:
            vendor_data = await self._fetch_vendor_data(contract.winning_bidder_id)
            vendor_risk = await self.vendor_scorer.calculate_vendor_risk(
                contract.winning_bidder_id, vendor_data, market_data
            )
            
            if vendor_risk.risk_score > 0.6:
                anomalies.append({
                    "type": "vendor_risk",
                    "severity": "high" if vendor_risk.risk_score > 0.75 else "medium",
                    "details": asdict(vendor_risk)
                })
        
        # Calculate overall risk score
        if anomalies:
            severity_weights = {'critical': 1.0, 'high': 0.75, 'medium': 0.5, 'low': 0.25}
            overall_risk = sum(
                anomaly.get('confidence', 0.5) * severity_weights[anomaly['severity']]
                for anomaly in anomalies
            ) / len(anomalies)
        else:
            overall_risk = 0.0
        
        # Determine risk level
        risk_level = self._determine_risk_level(overall_risk)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(anomalies)
        
        return ContractAnomalyAnalysis(
            contract_id=contract_id,
            contract_number=contract.contract_number,
            overall_risk_score=round(overall_risk, 3),
            risk_level=risk_level,
            anomalies_detected=anomalies,
            price_analysis=price_result,
            timeline_analysis=delay_result,
            vendor_analysis=asdict(vendor_risk) if contract.winning_bidder_id else {},
            bid_analysis=collusion_result if bids else {},
            recommendations=recommendations,
            requires_investigation=overall_risk > 0.7
        )
    
    async def generate_alerts(
        self,
        tenant_id: int,
        lookback_days: int = 30
    ) -> List[AuditFlag]:
        """
        Generate corruption alerts for recent activity
        """
        
        alerts = []
        
        # Analyze recent contracts
        recent_contracts = await self._fetch_recent_contracts(tenant_id, lookback_days)
        
        for contract in recent_contracts:
            analysis = await self.analyze_contract(contract['contract_id'], tenant_id)
            
            if analysis.requires_investigation:
                for anomaly in analysis.anomalies_detected:
                    alert = await self._create_audit_flag(
                        tenant_id=tenant_id,
                        entity_type='contract',
                        entity_id=contract['contract_id'],
                        flag_type=AlertType[anomaly['type'].upper()],
                        severity=AlertSeverity[anomaly['severity'].upper()],
                        description=f"{anomaly['type']} detected in contract {analysis.contract_number}",
                        evidence=anomaly,
                        risk_score=anomaly.get('confidence', analysis.overall_risk_score)
                    )
                    alerts.append(alert)
        
        return alerts
    
    async def calculate_corruption_index(
        self,
        entity_type: str,
        entity_id: int,
        tenant_id: int
    ) -> float:
        """
        Calculate corruption risk index for entity
        """
        
        if entity_type == 'vendor':
            vendor_data = await self._fetch_vendor_data(entity_id)
            market_data = await self._fetch_market_data(None)
            vendor_risk = await self.vendor_scorer.calculate_vendor_risk(
                entity_id, vendor_data, market_data
            )
            return vendor_risk.risk_score
        
        elif entity_type == 'contract':
            analysis = await self.analyze_contract(entity_id, tenant_id)
            return analysis.overall_risk_score
        
        elif entity_type == 'project':
            # Aggregate risk from all project contracts
            contracts = await self._fetch_project_contracts(entity_id)
            risks = []
            for contract in contracts:
                analysis = await self.analyze_contract(contract['contract_id'], tenant_id)
                risks.append(analysis.overall_risk_score)
            
            return np.mean(risks) if risks else 0.0
        
        return 0.0
    
    # Helper methods
    
    async def _fetch_contract(self, contract_id: int) -> ProcurementContract:
        """Fetch contract from database"""
        row = await self.db_pool.fetchrow("""
            SELECT * FROM procurement_contracts WHERE contract_id = $1
        """, contract_id)
        
        return ProcurementContract(
            contract_id=row['contract_id'],
            tenant_id=row['tenant_id'],
            contract_number=row['contract_number'],
            title=row['title'],
            description=row['description'],
            procurement_method=ProcurementMethod[row['procurement_method'].upper()],
            status=ContractStatus[row['status'].upper()],
            contracting_authority=row['contracting_authority'],
            contract_value=float(row['contract_value']),
            budget_allocated=float(row['budget_allocated']),
            award_date=row['award_date'],
            start_date=row['start_date'],
            completion_date=row['completion_date'],
            actual_completion=row['actual_completion'],
            winning_bidder_id=row['winning_bidder_id'],
            number_of_bidders=row['number_of_bidders'],
            metadata=row['metadata'],
            created_at=row['created_at']
        )
    
    async def _fetch_contract_bids(self, contract_id: int) -> List[ContractBidder]:
        """Fetch all bids for a contract"""
        rows = await self.db_pool.fetch("""
            SELECT * FROM contract_bidders WHERE contract_id = $1
        """, contract_id)
        
        return [
            ContractBidder(
                bidder_id=row['bidder_id'],
                contract_id=row['contract_id'],
                vendor_id=row['vendor_id'],
                vendor_name=row['vendor_name'],
                bid_amount=float(row['bid_amount']),
                bid_submitted_date=row['bid_submitted_date'],
                technical_score=row['technical_score'],
                is_winner=row['is_winner'],
                disqualification_reason=row['disqualification_reason'],
                metadata=row['metadata']
            )
            for row in rows
        ]
    
    async def _fetch_expenditures(self, contract_id: int) -> List[ProjectExpenditure]:
        """Fetch project expenditures"""
        rows = await self.db_pool.fetch("""
            SELECT * FROM project_expenditures WHERE contract_id = $1
        """, contract_id)
        
        return [
            ProjectExpenditure(
                expenditure_id=row['expenditure_id'],
                contract_id=row['contract_id'],
                tenant_id=row['tenant_id'],
                category=row['category'],
                amount=float(row['amount']),
                expenditure_date=row['expenditure_date'],
                description=row['description'],
                approved_by=row['approved_by'],
                payment_method=row['payment_method'],
                invoice_number=row['invoice_number'],
                variance_from_budget=float(row['variance_from_budget']),
                metadata=row['metadata']
            )
            for row in rows
        ]
    
    async def _fetch_market_data(self, contract: Optional[ProcurementContract]) -> Dict[str, Any]:
        """Fetch market data for comparison"""
        # Simplified - would integrate with city economy engine
        return {
            'average_market_price': 1000000,
            'historical_prices': [950000, 980000, 1020000],
            'similar_contracts': [990000, 1010000, 1030000],
            'market_unit_costs': {},
            'inflation_rate': 0.03,
            'average_win_rate': 0.15
        }
    
    async def _fetch_historical_data(self, tenant_id: int) -> Dict[str, Any]:
        """Fetch historical patterns"""
        return {
            'vendor_win_history': {},
            'vendor_combinations': []
        }
    
    async def _fetch_vendor_data(self, vendor_id: int) -> Dict[str, Any]:
        """Fetch vendor data"""
        row = await self.db_pool.fetchrow("""
            SELECT 
                vendor_id,
                vendor_name,
                (SELECT COUNT(*) FROM procurement_contracts WHERE winning_bidder_id = $1) as contracts_awarded,
                (SELECT COALESCE(SUM(contract_value), 0) FROM procurement_contracts WHERE winning_bidder_id = $1) as total_contract_value,
                metadata
            FROM contract_bidders
            WHERE vendor_id = $1
            LIMIT 1
        """, vendor_id)
        
        if not row:
            return {'vendor_name': f'Vendor {vendor_id}', 'contracts_awarded': 0}
        
        total_bids = await self.db_pool.fetchval("""
            SELECT COUNT(*) FROM contract_bidders WHERE vendor_id = $1
        """, vendor_id)
        
        return {
            'vendor_name': row['vendor_name'],
            'contracts_awarded': row['contracts_awarded'],
            'total_contract_value': float(row['total_contract_value']),
            'win_rate': row['contracts_awarded'] / total_bids if total_bids > 0 else 0,
            'performance_issues': 0,
            'late_deliveries': 0,
            'budget_overruns': 0,
            'conflicts_of_interest': 0,
            'contracts_by_authority': {},
            'political_connections': []
        }
    
    async def _fetch_recent_contracts(
        self,
        tenant_id: int,
        lookback_days: int
    ) -> List[Dict[str, Any]]:
        """Fetch recent contracts"""
        rows = await self.db_pool.fetch("""
            SELECT contract_id, contract_number
            FROM procurement_contracts
            WHERE tenant_id = $1
              AND created_at > NOW() - INTERVAL '%s days'
            ORDER BY created_at DESC
        """, tenant_id, lookback_days)
        
        return [dict(row) for row in rows]
    
    async def _fetch_project_contracts(self, project_id: int) -> List[Dict[str, Any]]:
        """Fetch all contracts for a project"""
        rows = await self.db_pool.fetch("""
            SELECT contract_id FROM procurement_contracts
            WHERE metadata->>'project_id' = $1
        """, str(project_id))
        
        return [dict(row) for row in rows]
    
    async def _create_audit_flag(
        self,
        tenant_id: int,
        entity_type: str,
        entity_id: int,
        flag_type: AlertType,
        severity: AlertSeverity,
        description: str,
        evidence: Dict[str, Any],
        risk_score: float
    ) -> AuditFlag:
        """Create audit flag in database"""
        
        row = await self.db_pool.fetchrow("""
            INSERT INTO audit_flags (
                tenant_id, entity_type, entity_id, flag_type,
                severity, description, evidence, risk_score,
                flagged_date, reviewed, status
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, NOW(), FALSE, 'open')
            RETURNING flag_id, flagged_date
        """, tenant_id, entity_type, entity_id, flag_type.value,
            severity.value, description, json.dumps(evidence), risk_score)
        
        return AuditFlag(
            flag_id=row['flag_id'],
            tenant_id=tenant_id,
            entity_type=entity_type,
            entity_id=entity_id,
            flag_type=flag_type,
            severity=severity,
            description=description,
            evidence=evidence,
            risk_score=risk_score,
            flagged_date=row['flagged_date'],
            reviewed=False,
            review_notes=None,
            status='open'
        )
    
    def _determine_risk_level(self, risk_score: float) -> RiskLevel:
        """Determine risk level from score"""
        if risk_score >= 0.80:
            return RiskLevel.CRITICAL
        elif risk_score >= 0.60:
            return RiskLevel.HIGH
        elif risk_score >= 0.40:
            return RiskLevel.MEDIUM
        elif risk_score >= 0.20:
            return RiskLevel.LOW
        else:
            return RiskLevel.VERY_LOW
    
    def _generate_recommendations(self, anomalies: List[Dict[str, Any]]) -> List[str]:
        """Generate recommendations based on detected anomalies"""
        recommendations = []
        
        for anomaly in anomalies:
            if anomaly['type'] == 'bid_collusion':
                recommendations.append("Conduct detailed investigation of bidding process")
                recommendations.append("Review vendor relationships and connections")
                recommendations.append("Consider rebidding with enhanced oversight")
            
            elif anomaly['type'] == 'price_inflation':
                recommendations.append("Request detailed cost breakdown and justification")
                recommendations.append("Conduct independent price assessment")
                recommendations.append("Review procurement authority approval process")
            
            elif anomaly['type'] == 'project_delay':
                recommendations.append("Review project timeline and extension justifications")
                recommendations.append("Assess contractor performance and penalties")
                recommendations.append("Investigate potential timeline manipulation")
            
            elif anomaly['type'] == 'vendor_risk':
                recommendations.append("Conduct enhanced due diligence on vendor")
                recommendations.append("Review past contract performance")
                recommendations.append("Assess conflicts of interest")
        
        # Generic recommendations for high-risk cases
        if len(anomalies) >= 3:
            recommendations.append("Consider full forensic audit")
            recommendations.append("Escalate to anti-corruption authority")
        
        return list(set(recommendations))  # Remove duplicates


# ============================================================================
# ENGINE INITIALIZATION
# ============================================================================

_engine_instance: Optional[AntiCorruptionEngine] = None

async def initialize_anti_corruption_engine(db_pool: asyncpg.Pool):
    """Initialize the anti-corruption engine"""
    global _engine_instance
    
    _engine_instance = AntiCorruptionEngine(db_pool)
    logger.info("✅ Anti-Corruption Engine initialized")
    
    return _engine_instance

def get_anti_corruption_engine() -> Optional[AntiCorruptionEngine]:
    """Get the anti-corruption engine instance"""
    return _engine_instance
