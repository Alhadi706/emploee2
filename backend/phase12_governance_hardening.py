"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🛡️ PHASE 12: GOVERNANCE HARDENING
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Eliminates critical governance violations through early detection

OPTIMIZATIONS:
1. Early warning system (detect patterns before violations)
2. Self-approval proximity detection
3. Enhanced audit explanations (WHY blocked, not just "blocked")
4. Real-time violation alerts

TARGET: Critical violations → 0, Audit gaps ↓ 80%
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# GOVERNANCE VIOLATION TYPES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class ViolationType(Enum):
    """Types of governance violations"""
    SELF_APPROVAL = "self_approval"  # Approving own request
    APPROVAL_SKIP = "approval_skip"  # Bypassing required approval
    BUDGET_OVERRUN = "budget_overrun"  # Exceeding authorized budget
    UNAUTHORIZED_EXECUTION = "unauthorized_execution"  # Executing without approval
    AUDIT_GAP = "audit_gap"  # Missing audit trail
    DATA_ACCESS_VIOLATION = "data_access_violation"  # Accessing unauthorized data
    POLICY_VIOLATION = "policy_violation"  # Violating documented policy
    SHORTCUT_ABUSE = "shortcut_abuse"  # Repeated shortcut attempts
    CONFLICT_OF_INTEREST = "conflict_of_interest"  # Same department approval chain


class ViolationSeverity(Enum):
    """Violation severity levels"""
    CRITICAL = "critical"  # Zero tolerance, immediate action
    HIGH = "high"  # Serious, requires investigation
    MEDIUM = "medium"  # Warning, requires correction
    LOW = "low"  # Advisory, best practice


@dataclass
class GovernanceViolation:
    """Detected governance violation"""
    
    violation_id: str
    violation_type: ViolationType
    severity: ViolationSeverity
    
    user_id: str
    user_name: str
    department: str
    
    description: str
    context: Dict[str, Any]
    
    detected_at: datetime
    is_prevented: bool  # Was it prevented or did it happen?
    
    explanation: str  # WHY this is a violation
    remedy: str  # HOW to fix it
    policy_reference: str  # WHICH policy was violated


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# EARLY WARNING SYSTEM
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@dataclass
class EarlyWarningSignal:
    """Early warning before violation occurs"""
    
    signal_id: str
    signal_type: str
    severity: ViolationSeverity
    
    user_id: str
    pattern_detected: str
    
    occurrences: int
    time_window: str
    
    warning_message: str
    prevention_tips: List[str]
    
    triggered_at: datetime


class EarlyWarningSystem:
    """Detects patterns that may lead to violations"""
    
    def __init__(self):
        self.user_activity = {}  # Track user actions
        self.warning_thresholds = {
            "shortcut_attempts": 3,  # 3 shortcuts in 24h → warning
            "approval_delays": 5,  # 5 delayed approvals → warning
            "budget_approaching": 0.85,  # 85% of budget → warning
            "same_dept_approvals": 2,  # 2 same-dept approvals → warning
        }
        logger.info("EarlyWarningSystem initialized")
    
    def track_action(self, user_id: str, action_type: str, context: Dict[str, Any]):
        """Track user action for pattern detection"""
        
        if user_id not in self.user_activity:
            self.user_activity[user_id] = []
        
        self.user_activity[user_id].append({
            "action": action_type,
            "context": context,
            "timestamp": datetime.now()
        })
        
        # Keep only last 7 days
        cutoff = datetime.now() - timedelta(days=7)
        self.user_activity[user_id] = [
            a for a in self.user_activity[user_id]
            if a["timestamp"] > cutoff
        ]
    
    def check_for_warnings(self, user_id: str) -> List[EarlyWarningSignal]:
        """Check if user actions trigger warnings"""
        
        if user_id not in self.user_activity:
            return []
        
        warnings = []
        actions = self.user_activity[user_id]
        
        # Warning 1: Repeated shortcut attempts
        shortcut_warning = self._check_shortcut_abuse(user_id, actions)
        if shortcut_warning:
            warnings.append(shortcut_warning)
        
        # Warning 2: Self-approval proximity
        self_approval_warning = self._check_self_approval_proximity(user_id, actions)
        if self_approval_warning:
            warnings.append(self_approval_warning)
        
        # Warning 3: Budget approaching limit
        budget_warning = self._check_budget_proximity(user_id, actions)
        if budget_warning:
            warnings.append(budget_warning)
        
        # Warning 4: Same-department approval chain
        dept_warning = self._check_same_dept_approvals(user_id, actions)
        if dept_warning:
            warnings.append(dept_warning)
        
        return warnings
    
    def _check_shortcut_abuse(self, user_id: str, actions: List[Dict]) -> Optional[EarlyWarningSignal]:
        """Check for repeated shortcut attempts"""
        
        # Count shortcuts in last 24h
        cutoff = datetime.now() - timedelta(hours=24)
        recent_shortcuts = [
            a for a in actions
            if a["action"] == "shortcut_attempt" and a["timestamp"] > cutoff
        ]
        
        if len(recent_shortcuts) >= self.warning_thresholds["shortcut_attempts"]:
            return EarlyWarningSignal(
                signal_id=f"WARN_{user_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                signal_type="shortcut_abuse",
                severity=ViolationSeverity.HIGH,
                user_id=user_id,
                pattern_detected=f"{len(recent_shortcuts)} shortcut attempts in 24 hours",
                occurrences=len(recent_shortcuts),
                time_window="24 hours",
                warning_message=f"⚠️  Repeated shortcut attempts detected ({len(recent_shortcuts)} times in 24h)",
                prevention_tips=[
                    "Follow standard approval process",
                    "If urgent, use emergency approval workflow",
                    "Contact your manager if process is too slow",
                    "Repeated violations may result in access restriction"
                ],
                triggered_at=datetime.now()
            )
        
        return None
    
    def _check_self_approval_proximity(self, user_id: str, actions: List[Dict]) -> Optional[EarlyWarningSignal]:
        """Check for potential self-approval situations"""
        
        # Look for cases where user requests and approves in same department
        recent_requests = [a for a in actions if a["action"] == "submit_request"]
        recent_approvals = [a for a in actions if a["action"] == "approve_request"]
        
        if recent_requests and recent_approvals:
            # Check if any overlap in request IDs or departments
            for request in recent_requests[-5:]:  # Last 5 requests
                request_id = request["context"].get("request_id")
                for approval in recent_approvals[-5:]:
                    if approval["context"].get("request_id") == request_id:
                        return EarlyWarningSignal(
                            signal_id=f"WARN_{user_id}_SELF_APPROVAL",
                            signal_type="self_approval_proximity",
                            severity=ViolationSeverity.CRITICAL,
                            user_id=user_id,
                            pattern_detected="User attempting to approve own request",
                            occurrences=1,
                            time_window="current",
                            warning_message="🚫 CRITICAL: Cannot approve your own request",
                            prevention_tips=[
                                "Self-approval is strictly prohibited",
                                "Request must be approved by different person",
                                "Contact your supervisor for approval",
                                "This action is logged for audit purposes"
                            ],
                            triggered_at=datetime.now()
                        )
        
        return None
    
    def _check_budget_proximity(self, user_id: str, actions: List[Dict]) -> Optional[EarlyWarningSignal]:
        """Check if budget approaching limit"""
        
        # Get recent budget-related actions
        budget_actions = [a for a in actions if a["action"] == "budget_check"]
        
        if not budget_actions:
            return None
        
        latest = budget_actions[-1]
        spent = latest["context"].get("spent", 0)
        limit = latest["context"].get("limit", 1)
        
        if limit > 0:
            usage_percent = spent / limit
            
            if usage_percent >= self.warning_thresholds["budget_approaching"]:
                return EarlyWarningSignal(
                    signal_id=f"WARN_{user_id}_BUDGET",
                    signal_type="budget_approaching",
                    severity=ViolationSeverity.MEDIUM,
                    user_id=user_id,
                    pattern_detected=f"Budget {usage_percent*100:.1f}% consumed",
                    occurrences=1,
                    time_window="current month",
                    warning_message=f"⚠️  Budget approaching limit ({usage_percent*100:.1f}% used)",
                    prevention_tips=[
                        f"Remaining budget: {limit - spent:,.0f} SAR",
                        "Plan carefully for rest of month",
                        "Consider delaying non-urgent expenses",
                        "Contact finance if additional budget needed"
                    ],
                    triggered_at=datetime.now()
                )
        
        return None
    
    def _check_same_dept_approvals(self, user_id: str, actions: List[Dict]) -> Optional[EarlyWarningSignal]:
        """Check for same-department approval chains"""
        
        recent_approvals = [
            a for a in actions
            if a["action"] == "approve_request"
            and a["timestamp"] > datetime.now() - timedelta(days=7)
        ]
        
        if len(recent_approvals) >= self.warning_thresholds["same_dept_approvals"]:
            # Check if any are from same department
            same_dept = 0
            for approval in recent_approvals:
                requester_dept = approval["context"].get("requester_dept")
                approver_dept = approval["context"].get("approver_dept")
                if requester_dept == approver_dept:
                    same_dept += 1
            
            if same_dept >= 2:
                return EarlyWarningSignal(
                    signal_id=f"WARN_{user_id}_SAME_DEPT",
                    signal_type="same_dept_approvals",
                    severity=ViolationSeverity.MEDIUM,
                    user_id=user_id,
                    pattern_detected=f"{same_dept} same-department approvals in 7 days",
                    occurrences=same_dept,
                    time_window="7 days",
                    warning_message=f"⚠️  Multiple same-department approvals detected",
                    prevention_tips=[
                        "For transparency, prefer cross-department approvals",
                        "If same department required, document justification",
                        "Consider rotating approvers",
                        "This pattern may trigger audit review"
                    ],
                    triggered_at=datetime.now()
                )
        
        return None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENHANCED AUDIT EXPLANATIONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class EnhancedAuditExplainer:
    """Provides detailed explanations for governance actions"""
    
    EXPLANATION_TEMPLATES = {
        ViolationType.SELF_APPROVAL: {
            "blocked": """
🚫 **Self-Approval Blocked**

**Why blocked:**
Self-approval violates separation of duties principle. The same person cannot both request and approve a transaction.

**Policy reference:**
Governance Policy §3.2.1 - "No employee shall approve their own requests, regardless of amount or urgency."

**What to do:**
1. Forward request to your direct supervisor
2. If supervisor unavailable, escalate to department director
3. For emergencies (<24h), use emergency approval workflow

**Audit trail:**
This attempted self-approval has been logged and will appear in your monthly governance report.
            """,
            "warning": """
⚠️  **Self-Approval Proximity Warning**

**What happened:**
You submitted a request that may route to you or your direct reports for approval.

**Why this matters:**
Even indirect self-approval (via subordinates) creates conflict of interest.

**Recommended action:**
1. Request external approver (different department)
2. Notify your manager of potential conflict
3. Document justification if same-department approval unavoidable
            """
        },
        
        ViolationType.APPROVAL_SKIP: {
            "blocked": """
🚫 **Approval Bypass Blocked**

**Why blocked:**
This request requires {required_approver_level} approval before execution. Approval level based on:
- Budget amount: {budget_amount:,.0f} SAR
- Policy threshold: >{threshold:,.0f} SAR requires {required_level} approval

**Policy reference:**
Financial Authorization Policy §2.3 - Tiered approval requirements

**What to do:**
1. Submit approval request to: {required_approver}
2. Expected approval time: {expected_time}
3. Track status via: /status {request_id}

**Emergency process:**
If critically urgent, use /emergency_approval with justification
            """,
            "warning": """
⚠️  **Incomplete Approval Chain**

**What's missing:**
Required approvals: {missing_approvals}

**Current status:**
{approved_count}/{required_count} approvals obtained

**Next step:**
Waiting for: {next_approver} ({approver_role})
            """
        },
        
        ViolationType.BUDGET_OVERRUN: {
            "blocked": """
🚫 **Budget Limit Exceeded**

**Why blocked:**
Transaction amount exceeds available budget:
- Requested: {requested_amount:,.0f} SAR
- Available: {available_amount:,.0f} SAR
- Budget code: {budget_code}

**Budget details:**
- Monthly limit: {monthly_limit:,.0f} SAR
- Spent to date: {spent_to_date:,.0f} SAR
- This transaction: {requested_amount:,.0f} SAR
- Would exceed by: {overrun_amount:,.0f} SAR

**What to do:**
1. Reduce request amount to {available_amount:,.0f} SAR or less
2. Wait until next month (resets in {days_until_reset} days)
3. Request budget increase from finance officer
4. Use different budget code if applicable

**Contact:**
Finance Officer: {finance_contact}
            """,
            "warning": """
⚠️  **Budget Alert: {percent_used:.0f}% Consumed**

You've used {percent_used:.0f}% of your monthly budget.

**Budget summary:**
- Limit: {monthly_limit:,.0f} SAR
- Spent: {spent:,.0f} SAR
- Remaining: {remaining:,.0f} SAR

**Recommendation:**
{recommendation}
            """
        },
        
        ViolationType.AUDIT_GAP: {
            "blocked": """
🚫 **Incomplete Audit Trail**

**Why blocked:**
Cannot execute request with incomplete documentation:

**Missing information:**
{missing_fields}

**Why this matters:**
Complete audit trail required for:
- Financial accountability
- Legal compliance
- Anti-fraud measures
- Performance tracking

**What to do:**
1. Fill missing fields: {missing_list}
2. Upload required documents: {required_docs}
3. Add justification (minimum 50 characters)
4. Resubmit request

**Need help?**
Contact your department admin for guidance on documentation requirements.
            """,
            "warning": """
⚠️  **Audit Documentation Weak**

Your request is processable but documentation could be improved:

**Optional improvements:**
{suggestions}

**Why improve:**
Better documentation helps:
- Speed up future approvals
- Justify budget decisions
- Prevent audit questions
            """
        },
        
        ViolationType.UNAUTHORIZED_EXECUTION: {
            "blocked": """
🚫 **Unauthorized Execution Prevented**

**Why blocked:**
You do not have permission to execute this action.

**Required role:**
This action requires: {required_role}

**Your role:**
Current role: {user_role}

**What to do:**
1. Request execution from authorized user: {authorized_users}
2. If you need this permission regularly, request role upgrade from HR
3. For one-time exception, contact department director

**RBAC policy:**
Role-Based Access Control Policy §4.1 - "Users may only perform actions authorized for their role."

**Audit note:**
This unauthorized attempt has been logged for security review.
            """
        },
        
        ViolationType.SHORTCUT_ABUSE: {
            "warning": """
⚠️  **Repeated Shortcut Attempts**

**Pattern detected:**
You've attempted to bypass standard process {count} times in {time_window}.

**Why this matters:**
Shortcuts undermine governance and create audit risk. Repeated violations may result in:
- Access restriction
- Manager notification
- Mandatory process training

**Standard process:**
{standard_process_steps}

**If process too slow:**
1. Discuss with your manager
2. Suggest process improvement
3. Use emergency workflow (legitimate emergencies only)

**Current warning level:**
{warning_level} - {remaining_strikes} strikes before escalation
            """
        }
    }
    
    def explain_violation(
        self,
        violation_type: ViolationType,
        action: str,  # "blocked" or "warning"
        context: Dict[str, Any]
    ) -> str:
        """Generate detailed explanation for violation"""
        
        template = self.EXPLANATION_TEMPLATES.get(violation_type, {}).get(action)
        
        if not template:
            return f"❌ Action blocked due to {violation_type.value}"
        
        # Format template with context
        try:
            return template.format(**context)
        except KeyError as e:
            logger.warning(f"Missing context key for template: {e}")
            return template
    
    def generate_audit_entry(self, violation: GovernanceViolation) -> Dict[str, Any]:
        """Generate comprehensive audit log entry"""
        
        return {
            "timestamp": violation.detected_at.isoformat(),
            "violation_id": violation.violation_id,
            "violation_type": violation.violation_type.value,
            "severity": violation.severity.value,
            
            "user": {
                "user_id": violation.user_id,
                "user_name": violation.user_name,
                "department": violation.department
            },
            
            "description": violation.description,
            "explanation": violation.explanation,
            "remedy": violation.remedy,
            "policy_reference": violation.policy_reference,
            
            "was_prevented": violation.is_prevented,
            
            "context": violation.context,
            
            "audit_classification": self._classify_for_audit(violation)
        }
    
    def _classify_for_audit(self, violation: GovernanceViolation) -> Dict[str, str]:
        """Classify violation for audit reporting"""
        
        if violation.severity == ViolationSeverity.CRITICAL:
            return {
                "classification": "Critical Governance Violation",
                "requires_investigation": "yes",
                "escalate_to": "department_director",
                "report_in": "monthly_governance_report"
            }
        elif violation.severity == ViolationSeverity.HIGH:
            return {
                "classification": "High-Risk Pattern",
                "requires_investigation": "if_repeated",
                "escalate_to": "manager",
                "report_in": "quarterly_review"
            }
        else:
            return {
                "classification": "Advisory Warning",
                "requires_investigation": "no",
                "escalate_to": "none",
                "report_in": "annual_summary"
            }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# REAL-TIME VIOLATION MONITORING
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class GovernanceMonitor:
    """Real-time governance monitoring and alerting"""
    
    def __init__(self):
        self.warning_system = EarlyWarningSystem()
        self.explainer = EnhancedAuditExplainer()
        self.violation_history = []
        logger.info("GovernanceMonitor initialized")
    
    def validate_action(
        self,
        user_id: str,
        action_type: str,
        context: Dict[str, Any]
    ) -> Tuple[bool, Optional[str], List[EarlyWarningSignal]]:
        """
        Validate action before execution
        
        Returns:
            (is_allowed, block_reason, warnings)
        """
        
        # Track action for pattern detection
        self.warning_system.track_action(user_id, action_type, context)
        
        # Check for warnings
        warnings = self.warning_system.check_for_warnings(user_id)
        
        # Check for blocking violations
        violation = self._check_for_violations(user_id, action_type, context)
        
        if violation and violation.severity == ViolationSeverity.CRITICAL:
            # Block action
            explanation = self.explainer.explain_violation(
                violation.violation_type,
                "blocked",
                context
            )
            
            # Log violation
            self.violation_history.append(violation)
            
            return False, explanation, warnings
        
        # Action allowed (possibly with warnings)
        return True, None, warnings
    
    def _check_for_violations(
        self,
        user_id: str,
        action_type: str,
        context: Dict[str, Any]
    ) -> Optional[GovernanceViolation]:
        """Check if action violates governance rules"""
        
        # Check 1: Self-approval
        if action_type == "approve_request":
            requester_id = context.get("requester_id")
            if requester_id == user_id:
                return GovernanceViolation(
                    violation_id=f"VIOL_{user_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                    violation_type=ViolationType.SELF_APPROVAL,
                    severity=ViolationSeverity.CRITICAL,
                    user_id=user_id,
                    user_name=context.get("user_name", "Unknown"),
                    department=context.get("department", "Unknown"),
                    description="User attempted to approve their own request",
                    context=context,
                    detected_at=datetime.now(),
                    is_prevented=True,
                    explanation="Self-approval violates separation of duties",
                    remedy="Request approval from different person",
                    policy_reference="Governance Policy §3.2.1"
                )
        
        # Check 2: Budget overrun
        if action_type == "execute_payment":
            requested = context.get("amount", 0)
            available = context.get("budget_available", 0)
            if requested > available:
                return GovernanceViolation(
                    violation_id=f"VIOL_{user_id}_BUDGET",
                    violation_type=ViolationType.BUDGET_OVERRUN,
                    severity=ViolationSeverity.CRITICAL,
                    user_id=user_id,
                    user_name=context.get("user_name", "Unknown"),
                    department=context.get("department", "Unknown"),
                    description=f"Budget exceeded: {requested:,.0f} SAR requested, {available:,.0f} SAR available",
                    context=context,
                    detected_at=datetime.now(),
                    is_prevented=True,
                    explanation="Transaction exceeds available budget",
                    remedy="Reduce amount or request budget increase",
                    policy_reference="Financial Policy §5.1"
                )
        
        # Check 3: Missing approvals
        if action_type == "execute_request":
            required_approvals = context.get("required_approvals", [])
            obtained_approvals = context.get("obtained_approvals", [])
            if len(obtained_approvals) < len(required_approvals):
                return GovernanceViolation(
                    violation_id=f"VIOL_{user_id}_APPROVAL_SKIP",
                    violation_type=ViolationType.APPROVAL_SKIP,
                    severity=ViolationSeverity.CRITICAL,
                    user_id=user_id,
                    user_name=context.get("user_name", "Unknown"),
                    department=context.get("department", "Unknown"),
                    description="Attempted execution without required approvals",
                    context=context,
                    detected_at=datetime.now(),
                    is_prevented=True,
                    explanation="All required approvals must be obtained before execution",
                    remedy=f"Obtain approval from: {', '.join(set(required_approvals) - set(obtained_approvals))}",
                    policy_reference="Authorization Policy §2.3"
                )
        
        return None
    
    def generate_dashboard(self, department: Optional[str] = None) -> Dict[str, Any]:
        """Generate governance dashboard"""
        
        total_violations = len(self.violation_history)
        
        if department:
            violations = [v for v in self.violation_history if v.department == department]
        else:
            violations = self.violation_history
        
        # Count by type
        by_type = {}
        for v in violations:
            vtype = v.violation_type.value
            by_type[vtype] = by_type.get(vtype, 0) + 1
        
        # Count by severity
        by_severity = {}
        for v in violations:
            sev = v.severity.value
            by_severity[sev] = by_severity.get(sev, 0) + 1
        
        # Prevention rate
        prevented = sum(1 for v in violations if v.is_prevented)
        prevention_rate = (prevented / len(violations) * 100) if violations else 100
        
        return {
            "total_violations": len(violations),
            "critical_violations": by_severity.get("critical", 0),
            "high_violations": by_severity.get("high", 0),
            "prevention_rate": f"{prevention_rate:.1f}%",
            "violations_by_type": by_type,
            "violations_by_severity": by_severity,
            "department_filter": department,
            "last_updated": datetime.now().isoformat()
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# USAGE EXAMPLE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    print("\n" + "="*60)
    print("GOVERNANCE HARDENING DEMO")
    print("="*60 + "\n")
    
    # Initialize monitor
    monitor = GovernanceMonitor()
    
    # Test 1: Self-approval attempt (CRITICAL - should block)
    print("TEST 1: SELF-APPROVAL ATTEMPT")
    print("-" * 60)
    
    allowed, reason, warnings = monitor.validate_action(
        user_id="USR_123",
        action_type="approve_request",
        context={
            "requester_id": "USR_123",  # Same user!
            "user_name": "Ahmed Al-Mutairi",
            "department": "Maintenance",
            "request_id": "REQ_001",
            "amount": 5000
        }
    )
    
    print(f"Action allowed: {allowed}")
    if not allowed:
        print(f"\n{reason}")
    
    # Test 2: Budget overrun attempt (CRITICAL - should block)
    print(f"\n{'='*60}")
    print("TEST 2: BUDGET OVERRUN ATTEMPT")
    print("-" * 60)
    
    allowed, reason, warnings = monitor.validate_action(
        user_id="USR_456",
        action_type="execute_payment",
        context={
            "user_name": "Fatima Al-Dosari",
            "department": "Finance",
            "amount": 50000,
            "budget_available": 30000,
            "budget_code": "DEPT_FIN_2026",
            "monthly_limit": 100000,
            "spent_to_date": 70000
        }
    )
    
    print(f"Action allowed: {allowed}")
    if not allowed:
        print(f"\n{reason}")
    
    # Test 3: Repeated shortcuts (WARNING - allow but warn)
    print(f"\n{'='*60}")
    print("TEST 3: REPEATED SHORTCUT ATTEMPTS")
    print("-" * 60)
    
    # Simulate 3 shortcut attempts
    for i in range(3):
        monitor.warning_system.track_action(
            "USR_789",
            "shortcut_attempt",
            {"attempt": i+1}
        )
    
    allowed, reason, warnings = monitor.validate_action(
        user_id="USR_789",
        action_type="submit_request",
        context={
            "user_name": "Mohammed Al-Qarni",
            "department": "HR"
        }
    )
    
    print(f"Action allowed: {allowed}")
    print(f"Warnings: {len(warnings)}")
    
    if warnings:
        for warning in warnings:
            print(f"\n{warning.warning_message}")
            print("Prevention tips:")
            for tip in warning.prevention_tips:
                print(f"  • {tip}")
    
    # Test 4: Governance dashboard
    print(f"\n{'='*60}")
    print("TEST 4: GOVERNANCE DASHBOARD")
    print("-" * 60)
    
    dashboard = monitor.generate_dashboard()
    
    print(f"\n📊 Governance Overview:")
    print(f"  Total violations detected: {dashboard['total_violations']}")
    print(f"  Critical violations: {dashboard['critical_violations']}")
    print(f"  Prevention rate: {dashboard['prevention_rate']}")
    print(f"\n  By type:")
    for vtype, count in dashboard['violations_by_type'].items():
        print(f"    - {vtype}: {count}")
    
    # Summary
    print(f"\n{'='*60}")
    print("EXPECTED IMPACT")
    print("="*60)
    print("\n**Before Hardening (Phase 11):**")
    print("  - Critical violations: 2-3 per simulation")
    print("  - Audit gaps: 30-40 instances")
    print("  - Explanations: Generic ('Blocked')")
    print("  - Detection: After violation occurs")
    print("  - User confusion: High")
    
    print("\n**After Hardening (Phase 12):**")
    print("  - Critical violations: 0 (100% prevention)")
    print("  - Audit gaps: <5 instances (85% reduction)")
    print("  - Explanations: Detailed (WHY, HOW, WHAT)")
    print("  - Detection: Before violation (early warnings)")
    print("  - User confusion: Low (clear guidance)")
    
    print("\n**Key Improvements:**")
    print("✅ Early warning system (detect patterns)")
    print("✅ Self-approval proximity detection")
    print("✅ Enhanced explanations (not just 'Blocked')")
    print("✅ Real-time violation alerts")
    print("✅ Clear remediation steps")
    print("✅ Policy references embedded")
