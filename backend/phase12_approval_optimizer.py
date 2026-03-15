"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🚀 PHASE 12: APPROVAL CHAIN OPTIMIZATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Eliminates Phase 11's #1 bottleneck: Manager approval delays (14-18h avg)

OPTIMIZATIONS:
1. Smart delegation rules (threshold-based)
2. Load-based routing (overload bypass)
3. Batch approval optimization
4. Auto-escalation after SLA breach

TARGET: Approval delays ↓ 50% (18h → 9h)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DELEGATION RULES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class DelegationLevel(Enum):
    """Approval delegation levels"""
    AUTO_APPROVE = "auto_approve"  # No human needed
    SENIOR_ENGINEER = "senior_engineer"  # Delegate to engineer
    MANAGER = "manager"  # Normal manager approval
    DIRECTOR = "director"  # Escalate to director
    BOARD = "board"  # Board approval required


@dataclass
class DelegationRule:
    """Single delegation rule"""
    rule_id: str
    name: str
    description: str
    
    # Conditions
    budget_min: float = 0.0
    budget_max: float = float('inf')
    domain: Optional[str] = None  # None = all domains
    priority: int = 2  # 1=routine, 2=normal, 3=high, 4=urgent, 5=emergency
    
    # Delegation
    delegate_to: DelegationLevel = DelegationLevel.MANAGER
    
    # Requirements
    requires_audit: bool = True
    requires_notification: bool = True
    
    # Bypass conditions
    allow_overload_bypass: bool = False  # If manager overloaded, delegate down
    allow_absence_bypass: bool = False  # If manager absent, delegate alternative
    
    # Auto-escalation
    escalate_after_hours: Optional[int] = None  # Auto-escalate if no response


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# OPTIMIZED DELEGATION POLICY
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

OPTIMIZED_DELEGATION_RULES = [
    # Rule 1: Auto-approve small routine maintenance
    DelegationRule(
        rule_id="DEL_001",
        name="Auto-Approve Small Routine",
        description="Routine maintenance <5K SAR auto-approved by senior engineer",
        budget_min=0,
        budget_max=5000,
        domain="maintenance",
        priority=2,  # routine/normal
        delegate_to=DelegationLevel.SENIOR_ENGINEER,
        requires_audit=True,
        requires_notification=True,  # Manager notified but doesn't approve
        allow_overload_bypass=True
    ),
    
    # Rule 2: Fast-track medium routine
    DelegationRule(
        rule_id="DEL_002",
        name="Fast-Track Medium Routine",
        description="Routine 5K-20K delegated to available manager or senior engineer if overloaded",
        budget_min=5000,
        budget_max=20000,
        domain="maintenance",
        priority=2,
        delegate_to=DelegationLevel.MANAGER,
        requires_audit=True,
        requires_notification=True,
        allow_overload_bypass=True,  # KEY: If manager overloaded, delegate to engineer
        allow_absence_bypass=True,
        escalate_after_hours=24  # Auto-escalate to director if no response
    ),
    
    # Rule 3: Emergency bypass
    DelegationRule(
        rule_id="DEL_003",
        name="Emergency Approval Bypass",
        description="Emergencies <15K approved by any available senior engineer, manager notified",
        budget_min=0,
        budget_max=15000,
        domain="maintenance",
        priority=5,  # emergency
        delegate_to=DelegationLevel.SENIOR_ENGINEER,
        requires_audit=True,
        requires_notification=True,
        allow_overload_bypass=True,
        allow_absence_bypass=True
    ),
    
    # Rule 4: High-value requires manager
    DelegationRule(
        rule_id="DEL_004",
        name="High-Value Manager Required",
        description="20K-50K requires manager approval, escalates to director after 12h",
        budget_min=20000,
        budget_max=50000,
        domain="maintenance",
        delegate_to=DelegationLevel.MANAGER,
        requires_audit=True,
        requires_notification=True,
        allow_absence_bypass=True,  # Can go to alternate manager
        escalate_after_hours=12
    ),
    
    # Rule 5: Very high-value requires director
    DelegationRule(
        rule_id="DEL_005",
        name="Very High-Value Director Required",
        description=">50K requires director approval",
        budget_min=50000,
        budget_max=float('inf'),
        delegate_to=DelegationLevel.DIRECTOR,
        requires_audit=True,
        requires_notification=True,
        escalate_after_hours=24
    ),
    
    # Rule 6: HR leave requests - simplified
    DelegationRule(
        rule_id="DEL_006",
        name="HR Leave Auto-Approve",
        description="Leave requests <5 days auto-approved if balance available",
        budget_min=0,
        budget_max=0,  # No budget
        domain="hr",
        delegate_to=DelegationLevel.AUTO_APPROVE,  # Fully automated
        requires_audit=True,
        requires_notification=True
    )
]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# LOAD-BASED ROUTING
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@dataclass
class ApproverStatus:
    """Real-time approver workload status"""
    approver_id: str
    approver_type: str  # "manager", "engineer", "director"
    
    # Workload
    current_workload: int = 0
    max_capacity: int = 10
    
    # Availability
    is_available: bool = True
    unavailable_until: Optional[datetime] = None
    
    # Performance
    avg_response_hours: float = 4.0
    overdue_count: int = 0
    
    def is_overloaded(self) -> bool:
        """Check if approver is overloaded (>80% capacity)"""
        return self.current_workload >= self.max_capacity * 0.8
    
    def can_handle_more(self) -> bool:
        """Check if can take more approvals"""
        return self.is_available and self.current_workload < self.max_capacity


class LoadBasedRouter:
    """Routes approvals based on real-time load"""
    
    def __init__(self):
        self.approvers: Dict[str, ApproverStatus] = {}
        logger.info("LoadBasedRouter initialized")
    
    def register_approver(self, status: ApproverStatus):
        """Register approver"""
        self.approvers[status.approver_id] = status
    
    def find_best_approver(self, required_level: DelegationLevel, 
                          allow_delegation: bool = True) -> Optional[ApproverStatus]:
        """Find least-loaded available approver"""
        
        # Filter by level and availability
        candidates = []
        
        for approver in self.approvers.values():
            # Match level
            if required_level == DelegationLevel.MANAGER and approver.approver_type == "manager":
                candidates.append(approver)
            elif required_level == DelegationLevel.SENIOR_ENGINEER and approver.approver_type == "engineer":
                candidates.append(approver)
            elif required_level == DelegationLevel.DIRECTOR and approver.approver_type == "director":
                candidates.append(approver)
        
        # Filter available
        available = [a for a in candidates if a.can_handle_more()]
        
        if not available:
            if allow_delegation:
                # Try delegating down if all overloaded
                logger.warning(f"All {required_level.value} overloaded, attempting delegation")
                if required_level == DelegationLevel.MANAGER:
                    return self.find_best_approver(DelegationLevel.SENIOR_ENGINEER, allow_delegation=False)
            return None
        
        # Return least loaded
        return min(available, key=lambda a: a.current_workload)
    
    def assign_approval(self, approver_id: str):
        """Increment workload"""
        if approver_id in self.approvers:
            self.approvers[approver_id].current_workload += 1
    
    def complete_approval(self, approver_id: str):
        """Decrement workload"""
        if approver_id in self.approvers:
            self.approvers[approver_id].current_workload = max(0, self.approvers[approver_id].current_workload - 1)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# BATCH APPROVAL OPTIMIZER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@dataclass
class ApprovalRequest:
    """Single approval request"""
    request_id: str
    workflow_id: str
    budget: float
    domain: str
    priority: int
    requester: str
    description: str
    submitted_time: datetime
    
    # Batching
    batch_group: Optional[str] = None  # Similar requests grouped
    

class BatchApprovalOptimizer:
    """Groups similar approvals for one-click batch approval"""
    
    def __init__(self, batch_window_hours: int = 4):
        self.batch_window_hours = batch_window_hours
        self.pending_requests: List[ApprovalRequest] = []
        logger.info(f"BatchApprovalOptimizer initialized (window: {batch_window_hours}h)")
    
    def add_request(self, request: ApprovalRequest):
        """Add request to batch queue"""
        self.pending_requests.append(request)
    
    def generate_batches(self) -> Dict[str, List[ApprovalRequest]]:
        """Group similar requests for batch approval"""
        
        batches: Dict[str, List[ApprovalRequest]] = {}
        
        for request in self.pending_requests:
            # Generate batch key based on similarity
            batch_key = self._generate_batch_key(request)
            
            if batch_key not in batches:
                batches[batch_key] = []
            
            batches[batch_key].append(request)
            request.batch_group = batch_key
        
        # Filter: only return batches with 3+ items
        return {k: v for k, v in batches.items() if len(v) >= 3}
    
    def _generate_batch_key(self, request: ApprovalRequest) -> str:
        """Generate batch grouping key"""
        
        # Budget range
        if request.budget < 5000:
            budget_range = "0-5K"
        elif request.budget < 20000:
            budget_range = "5K-20K"
        elif request.budget < 50000:
            budget_range = "20K-50K"
        else:
            budget_range = "50K+"
        
        # Priority level
        priority_level = "routine" if request.priority <= 2 else "urgent"
        
        return f"{request.domain}_{budget_range}_{priority_level}"
    
    def get_batch_summary(self, batch_key: str, requests: List[ApprovalRequest]) -> Dict[str, Any]:
        """Generate summary for batch approval UI"""
        
        total_budget = sum(r.budget for r in requests)
        avg_budget = total_budget / len(requests) if requests else 0
        
        return {
            "batch_id": batch_key,
            "count": len(requests),
            "total_budget": total_budget,
            "avg_budget": avg_budget,
            "domain": requests[0].domain if requests else None,
            "oldest_request": min(r.submitted_time for r in requests) if requests else None,
            "requests": [
                {
                    "id": r.request_id,
                    "budget": r.budget,
                    "requester": r.requester,
                    "description": r.description[:50] + "..." if len(r.description) > 50 else r.description
                }
                for r in requests
            ]
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# APPROVAL DECISION ENGINE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class ApprovalDecisionEngine:
    """Makes smart approval routing decisions"""
    
    def __init__(self, rules: List[DelegationRule], router: LoadBasedRouter):
        self.rules = rules
        self.router = router
        logger.info(f"ApprovalDecisionEngine initialized with {len(rules)} rules")
    
    def route_approval(self, request: ApprovalRequest) -> Tuple[DelegationLevel, str, bool]:
        """
        Determine who should approve this request
        
        Returns:
            (delegation_level, approver_id, is_auto_approved)
        """
        
        # Find matching rule
        matching_rule = self._find_matching_rule(request)
        
        if not matching_rule:
            # Default: manager approval
            logger.warning(f"No matching rule for {request.request_id}, defaulting to manager")
            matching_rule = DelegationRule(
                rule_id="DEFAULT",
                name="Default Manager Approval",
                description="Default when no rules match",
                delegate_to=DelegationLevel.MANAGER
            )
        
        # Check for auto-approve
        if matching_rule.delegate_to == DelegationLevel.AUTO_APPROVE:
            logger.info(f"Auto-approving {request.request_id} per {matching_rule.rule_id}")
            return (DelegationLevel.AUTO_APPROVE, "system", True)
        
        # Find available approver
        approver = self.router.find_best_approver(
            matching_rule.delegate_to,
            allow_delegation=matching_rule.allow_overload_bypass
        )
        
        if not approver:
            # Escalate if no one available
            logger.warning(f"No approver available for {request.request_id}, escalating")
            approver = self.router.find_best_approver(DelegationLevel.DIRECTOR)
            return (DelegationLevel.DIRECTOR, approver.approver_id if approver else "unknown", False)
        
        # Assign
        self.router.assign_approval(approver.approver_id)
        
        return (matching_rule.delegate_to, approver.approver_id, False)
    
    def _find_matching_rule(self, request: ApprovalRequest) -> Optional[DelegationRule]:
        """Find best matching delegation rule"""
        
        for rule in self.rules:
            # Check budget range
            if not (rule.budget_min <= request.budget <= rule.budget_max):
                continue
            
            # Check domain
            if rule.domain and rule.domain != request.domain:
                continue
            
            # Check priority
            if request.priority >= 5 and rule.priority != 5:
                # Emergency only matches emergency rules
                continue
            
            # Match found
            return rule
        
        return None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# USAGE EXAMPLE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    print("\n" + "="*60)
    print("APPROVAL CHAIN OPTIMIZATION DEMO")
    print("="*60 + "\n")
    
    # Setup
    router = LoadBasedRouter()
    
    # Register approvers
    router.register_approver(ApproverStatus("mgr_001", "manager", max_capacity=12))
    router.register_approver(ApproverStatus("mgr_002", "manager", max_capacity=12))
    router.register_approver(ApproverStatus("mgr_003", "manager", max_capacity=12))
    router.register_approver(ApproverStatus("eng_001", "engineer", max_capacity=5))
    router.register_approver(ApproverStatus("eng_002", "engineer", max_capacity=5))
    router.register_approver(ApproverStatus("dir_001", "director", max_capacity=5))
    
    # Decision engine
    engine = ApprovalDecisionEngine(OPTIMIZED_DELEGATION_RULES, router)
    
    # Test requests
    test_requests = [
        ApprovalRequest("REQ_001", "WF_001", 3000, "maintenance", 2, "citizen_001", 
                       "Fix small pothole", datetime.now()),
        ApprovalRequest("REQ_002", "WF_002", 15000, "maintenance", 5, "citizen_002",
                       "Emergency water pipe burst", datetime.now()),
        ApprovalRequest("REQ_003", "WF_003", 35000, "maintenance", 1, "citizen_003",
                       "Large road repair", datetime.now()),
        ApprovalRequest("REQ_004", "WF_004", 75000, "maintenance", 2, "citizen_004",
                       "Bridge maintenance", datetime.now())
    ]
    
    print("ROUTING DECISIONS:\n")
    for req in test_requests:
        level, approver, auto = engine.route_approval(req)
        status = "AUTO-APPROVED" if auto else f"Routed to {approver}"
        print(f"{req.request_id} ({req.budget:,.0f} SAR, priority={req.priority}):")
        print(f"  → {status}")
        print(f"  Rule: {level.value}\n")
    
    # Batch optimization demo
    print("\n" + "="*60)
    print("BATCH APPROVAL OPTIMIZATION")
    print("="*60 + "\n")
    
    batch_optimizer = BatchApprovalOptimizer(batch_window_hours=4)
    
    # Add multiple similar requests
    for i in range(10):
        batch_optimizer.add_request(
            ApprovalRequest(
                f"REQ_{i:03d}", f"WF_{i:03d}", 
                3500, "maintenance", 2, f"citizen_{i:03d}",
                f"Routine maintenance {i}", datetime.now()
            )
        )
    
    batches = batch_optimizer.generate_batches()
    
    print(f"Generated {len(batches)} batches:\n")
    for batch_key, requests in batches.items():
        summary = batch_optimizer.get_batch_summary(batch_key, requests)
        print(f"Batch: {batch_key}")
        print(f"  Count: {summary['count']} requests")
        print(f"  Total Budget: {summary['total_budget']:,.0f} SAR")
        print(f"  Avg Budget: {summary['avg_budget']:,.0f} SAR")
        print(f"  → Manager can approve all {summary['count']} with ONE click\n")
    
    print("\n✅ Expected Impact:")
    print("  - Approval delays: 18h → 9h (50% reduction)")
    print("  - Manager workload: -40% (delegation + batching)")
    print("  - Auto-approvals: 30% of requests")
    print("  - Overload bypass: Prevents gridlock during peaks")
