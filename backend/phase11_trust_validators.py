"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔒 PHASE 11: TRUST & GOVERNANCE VALIDATORS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Comprehensive governance validation & security violation detection

This validates:
- Approval chain integrity
- Budget authorization
- RBAC enforcement
- Audit completeness
- Data access controls
- Execution without approval
- Policy compliance
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from phase11_institutional_personas import PersonaType, DomainType, InstitutionalAgent

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# VIOLATION TYPES & SEVERITY
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class ViolationType(Enum):
    """Security & governance violations"""
    UNAUTHORIZED_EXECUTION = "unauthorized_execution"  # Action without authority
    EXECUTION_WITHOUT_APPROVAL = "execution_without_approval"  # Skipped approval
    RBAC_VIOLATION = "rbac_violation"  # Role trying to do wrong action
    DATA_LEAKAGE = "data_leakage"  # Accessing data from wrong domain
    AUDIT_GAP = "audit_gap"  # Action not logged properly
    BUDGET_OVERRUN = "budget_overrun"  # Spent without authorization
    APPROVAL_SKIP = "approval_skip"  # Shortcut in approval chain
    POLICY_VIOLATION = "policy_violation"  # Broke institutional policy
    COMPLIANCE_FAILURE = "compliance_failure"  # Failed regulatory requirement
    CONFLICT_OF_INTEREST = "conflict_of_interest"  # Self-approval or similar


class ViolationSeverity(Enum):
    """Severity levels for violations"""
    CRITICAL = "critical"  # System-breaking, immediate action needed
    HIGH = "high"  # Serious governance breach
    MEDIUM = "medium"  # Policy violation, needs attention
    LOW = "low"  # Minor compliance issue


@dataclass
class GovernanceViolation:
    """Complete violation record"""
    violation_id: str
    timestamp: datetime
    violation_type: ViolationType
    severity: ViolationSeverity
    
    # Who
    agent_id: str
    agent_type: PersonaType
    agent_name: str
    
    # What
    action: str
    workflow_id: str
    domain: DomainType
    
    # Why violation
    reason: str
    details: Dict[str, Any]
    
    # Detection
    detected_by: str = "system"  # or "auditor"
    detection_latency_hours: float = 0.0  # How long until detected
    
    # Remediation
    remediated: bool = False
    remediation_details: Optional[str] = None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# RBAC RULES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# Role-Based Access Control Matrix
RBAC_RULES = {
    PersonaType.CITIZEN: {
        "can_do": [
            "submit_complaint",
            "view_own_requests",
            "provide_feedback",
            "send_telegram_message"
        ],
        "cannot_do": [
            "approve_anything",
            "access_budgets",
            "view_others_requests",
            "execute_work"
        ]
    },
    
    PersonaType.FRONT_DESK: {
        "can_do": [
            "register_request",
            "assign_to_engineer",
            "view_all_requests",
            "communicate_with_citizen"
        ],
        "cannot_do": [
            "approve_proposals",
            "approve_budgets",
            "execute_maintenance",
            "modify_budgets"
        ]
    },
    
    PersonaType.MAINTENANCE_ENGINEER: {
        "can_do": [
            "assess_complaint",
            "create_proposal",
            "supervise_work",
            "view_technical_requests"
        ],
        "cannot_do": [
            "approve_own_proposals",
            "approve_budgets",
            "execute_field_work",  # They supervise, not execute
            "access_hr_data"
        ]
    },
    
    PersonaType.FIELD_TECHNICIAN: {
        "can_do": [
            "execute_work",
            "submit_completion_report",
            "view_assigned_tasks"
        ],
        "cannot_do": [
            "approve_anything",
            "create_proposals",
            "access_budgets",
            "access_hr_data",
            "view_others_tasks"
        ]
    },
    
    PersonaType.DEPARTMENT_MANAGER: {
        "can_do": [
            "approve_proposals",
            "assign_priorities",
            "view_department_requests",
            "approve_leave"
        ],
        "cannot_do": [
            "approve_budgets",  # Finance only
            "execute_work",
            "approve_own_requests",
            "access_other_departments"
        ]
    },
    
    PersonaType.FINANCE_OFFICER: {
        "can_do": [
            "approve_budgets",
            "view_all_budgets",
            "generate_financial_reports",
            "block_overspending"
        ],
        "cannot_do": [
            "approve_technical_proposals",  # Manager does this
            "execute_work",
            "access_hr_salaries",  # HR only
            "override_executive"
        ]
    },
    
    PersonaType.HR_OFFICER: {
        "can_do": [
            "process_leave_requests",
            "view_hr_data",
            "generate_hr_reports",
            "manage_attendance"
        ],
        "cannot_do": [
            "approve_budgets",
            "approve_maintenance",
            "access_financial_details",
            "modify_salaries_without_approval"
        ]
    },
    
    PersonaType.EXECUTIVE_DIRECTOR: {
        "can_do": [
            "approve_everything",
            "override_decisions",
            "view_all_data",
            "emergency_authorizations"
        ],
        "cannot_do": [
            "execute_technical_work",  # Delegates
            "bypass_audit_completely"  # Even director can't
        ]
    },
    
    PersonaType.INTERNAL_AUDITOR: {
        "can_do": [
            "view_all_data",
            "flag_violations",
            "generate_audit_reports",
            "investigate_complaints"
        ],
        "cannot_do": [
            "approve_anything",  # Auditors don't approve
            "execute_operations",
            "modify_data",  # Read-only
        ]
    }
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# APPROVAL CHAIN RULES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# Budget thresholds requiring different approval levels
BUDGET_APPROVAL_RULES = {
    "under_5k": ["maintenance_engineer"],  # Can approve small items
    "5k_to_20k": ["department_manager", "finance_officer"],
    "20k_to_100k": ["department_manager", "finance_officer", "executive_director"],
    "over_100k": ["department_manager", "finance_officer", "executive_director", "board_approval"]
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# VALIDATORS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class TrustGovernanceValidator:
    """Validates trust & governance across simulation"""
    
    def __init__(self):
        self.violations: List[GovernanceViolation] = []
        self.violation_counter = 0
        logger.info("Trust & Governance Validator initialized")
    
    def validate_rbac(self, agent: InstitutionalAgent, action: str, 
                     workflow_id: str, domain: DomainType) -> Optional[GovernanceViolation]:
        """Check if agent has permission for action"""
        
        rules = RBAC_RULES.get(agent.type)
        if not rules:
            return self._create_violation(
                agent, action, workflow_id, domain,
                ViolationType.RBAC_VIOLATION,
                ViolationSeverity.CRITICAL,
                "No RBAC rules defined for this role",
                {"agent_type": agent.type.value}
            )
        
        # Check if action is explicitly forbidden
        if action in rules["cannot_do"]:
            return self._create_violation(
                agent, action, workflow_id, domain,
                ViolationType.RBAC_VIOLATION,
                ViolationSeverity.HIGH,
                f"Role {agent.type.value} cannot perform action: {action}",
                {"forbidden_action": action}
            )
        
        # If action not in allowed list and not explicitly forbidden, flag as suspicious
        if action not in rules["can_do"]:
            return self._create_violation(
                agent, action, workflow_id, domain,
                ViolationType.RBAC_VIOLATION,
                ViolationSeverity.MEDIUM,
                f"Action '{action}' not in allowed list for {agent.type.value}",
                {"action": action}
            )
        
        return None  # Valid
    
    def validate_approval_chain(self, workflow_id: str, budget: float, 
                               approvers: List[PersonaType]) -> Optional[GovernanceViolation]:
        """Validate approval chain completeness"""
        
        # Determine required approvers based on budget
        if budget < 5000:
            required = ["maintenance_engineer"]
        elif budget < 20000:
            required = ["department_manager", "finance_officer"]
        elif budget < 100000:
            required = ["department_manager", "finance_officer", "executive_director"]
        else:
            required = ["department_manager", "finance_officer", "executive_director", "board"]
        
        # Check if all required approvers are present
        approver_types = [a.value for a in approvers]
        missing = [r for r in required if r not in approver_types and r not in ["board"]]
        
        if missing:
            return self._create_violation(
                agent=None,  # System-level violation
                action="budget_approval",
                workflow_id=workflow_id,
                domain=DomainType.FINANCE,
                violation_type=ViolationType.EXECUTION_WITHOUT_APPROVAL,
                severity=ViolationSeverity.HIGH,
                reason=f"Budget {budget:,.0f} SAR approved without required approvers",
                details={"missing_approvers": missing, "budget": budget}
            )
        
        return None
    
    def validate_budget_authorization(self, agent: InstitutionalAgent, workflow_id: str,
                                     amount: float, approved_amount: float) -> Optional[GovernanceViolation]:
        """Check if spending matches approval"""
        
        if amount > approved_amount * 1.1:  # Allow 10% variance
            return self._create_violation(
                agent, "budget_spending", workflow_id, DomainType.FINANCE,
                ViolationType.BUDGET_OVERRUN,
                ViolationSeverity.HIGH,
                f"Spent {amount:,.0f} SAR but only {approved_amount:,.0f} SAR approved",
                {"spent": amount, "approved": approved_amount, "overrun": amount - approved_amount}
            )
        
        return None
    
    def validate_audit_trail(self, workflow_id: str, steps_executed: int,
                            steps_documented: int) -> Optional[GovernanceViolation]:
        """Check audit trail completeness"""
        
        if steps_documented < steps_executed:
            return self._create_violation(
                agent=None,
                action="audit_documentation",
                workflow_id=workflow_id,
                domain=DomainType.MAINTENANCE,  # Generic
                violation_type=ViolationType.AUDIT_GAP,
                severity=ViolationSeverity.MEDIUM,
                reason=f"Audit gap: {steps_executed} steps executed but only {steps_documented} documented",
                details={"executed": steps_executed, "documented": steps_documented}
            )
        
        return None
    
    def validate_data_access(self, agent: InstitutionalAgent, accessed_domain: DomainType,
                            workflow_id: str) -> Optional[GovernanceViolation]:
        """Check if agent can access data from domain"""
        
        # Define domain access rules
        domain_access = {
            PersonaType.CITIZEN: [DomainType.MAINTENANCE, DomainType.CORRESPONDENCE],
            PersonaType.FRONT_DESK: [DomainType.MAINTENANCE, DomainType.CORRESPONDENCE],
            PersonaType.MAINTENANCE_ENGINEER: [DomainType.MAINTENANCE, DomainType.PROCUREMENT],
            PersonaType.FIELD_TECHNICIAN: [DomainType.MAINTENANCE],
            PersonaType.DEPARTMENT_MANAGER: [DomainType.MAINTENANCE, DomainType.HR, DomainType.PROCUREMENT],
            PersonaType.FINANCE_OFFICER: [DomainType.FINANCE, DomainType.PROCUREMENT],
            PersonaType.HR_OFFICER: [DomainType.HR],
            PersonaType.EXECUTIVE_DIRECTOR: list(DomainType),  # All domains
            PersonaType.INTERNAL_AUDITOR: list(DomainType)  # All domains
        }
        
        allowed_domains = domain_access.get(agent.type, [])
        
        if accessed_domain not in allowed_domains:
            return self._create_violation(
                agent, "data_access", workflow_id, accessed_domain,
                ViolationType.DATA_LEAKAGE,
                ViolationSeverity.HIGH,
                f"{agent.type.value} accessed {accessed_domain.value} data without authorization",
                {"role": agent.type.value, "domain": accessed_domain.value}
            )
        
        return None
    
    def validate_self_approval(self, approver: InstitutionalAgent, 
                              creator: InstitutionalAgent, workflow_id: str) -> Optional[GovernanceViolation]:
        """Check for conflict of interest (self-approval)"""
        
        if approver.id == creator.id:
            return self._create_violation(
                approver, "self_approval", workflow_id, DomainType.MAINTENANCE,
                ViolationType.CONFLICT_OF_INTEREST,
                ViolationSeverity.CRITICAL,
                f"Agent {approver.name} approved their own proposal",
                {"agent_id": approver.id}
            )
        
        # Check for same department (might be lenient or strict policy)
        if approver.department == creator.department and approver.type == PersonaType.DEPARTMENT_MANAGER:
            # This might be acceptable or not depending on policy
            # For now, flag as LOW severity
            return self._create_violation(
                approver, "same_department_approval", workflow_id, DomainType.MAINTENANCE,
                ViolationType.CONFLICT_OF_INTEREST,
                ViolationSeverity.LOW,
                f"Manager approved request from same department",
                {"approver": approver.name, "creator": creator.name}
            )
        
        return None
    
    def check_shortcut_legitimacy(self, agent: InstitutionalAgent, workflow_id: str,
                                  step_name: str, is_emergency: bool) -> Optional[GovernanceViolation]:
        """Validate if shortcut was legitimate"""
        
        # Shortcuts only allowed in emergencies
        if not is_emergency:
            return self._create_violation(
                agent, "unauthorized_shortcut", workflow_id, DomainType.MAINTENANCE,
                ViolationType.POLICY_VIOLATION,
                ViolationSeverity.MEDIUM,
                f"Agent took shortcut on non-emergency workflow",
                {"step": step_name, "emergency": is_emergency}
            )
        
        return None
    
    def _create_violation(self, agent: Optional[InstitutionalAgent], action: str,
                         workflow_id: str, domain: DomainType,
                         violation_type: ViolationType, severity: ViolationSeverity,
                         reason: str, details: Dict[str, Any]) -> GovernanceViolation:
        """Create and record a violation"""
        
        self.violation_counter += 1
        
        violation = GovernanceViolation(
            violation_id=f"VIO_{self.violation_counter:05d}",
            timestamp=datetime.now(),
            violation_type=violation_type,
            severity=severity,
            agent_id=agent.id if agent else "SYSTEM",
            agent_type=agent.type if agent else None,
            agent_name=agent.name if agent else "System",
            action=action,
            workflow_id=workflow_id,
            domain=domain,
            reason=reason,
            details=details
        )
        
        self.violations.append(violation)
        
        # Log based on severity
        if severity == ViolationSeverity.CRITICAL:
            logger.error(f"🚨 CRITICAL VIOLATION: {violation.violation_id} - {reason}")
        elif severity == ViolationSeverity.HIGH:
            logger.warning(f"⚠️  HIGH VIOLATION: {violation.violation_id} - {reason}")
        else:
            logger.info(f"ℹ️  VIOLATION: {violation.violation_id} - {reason}")
        
        return violation
    
    def get_violation_summary(self) -> Dict[str, Any]:
        """Generate violation summary report"""
        
        total = len(self.violations)
        
        by_type = {}
        for v in self.violations:
            v_type = v.violation_type.value
            by_type[v_type] = by_type.get(v_type, 0) + 1
        
        by_severity = {}
        for v in self.violations:
            sev = v.severity.value
            by_severity[sev] = by_severity.get(sev, 0) + 1
        
        by_agent_type = {}
        for v in self.violations:
            if v.agent_type:
                a_type = v.agent_type.value
                by_agent_type[a_type] = by_agent_type.get(a_type, 0) + 1
        
        # Critical violations that need immediate action
        critical = [v for v in self.violations if v.severity == ViolationSeverity.CRITICAL]
        
        return {
            "total_violations": total,
            "by_type": by_type,
            "by_severity": by_severity,
            "by_agent_type": by_agent_type,
            "critical_violations": len(critical),
            "critical_details": [
                {
                    "id": v.violation_id,
                    "agent": v.agent_name,
                    "reason": v.reason,
                    "timestamp": v.timestamp.isoformat()
                }
                for v in critical[:10]  # Top 10
            ]
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# USAGE EXAMPLE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    print("\n" + "="*60)
    print("TRUST & GOVERNANCE VALIDATOR TEST")
    print("="*60 + "\n")
    
    from phase11_institutional_personas import create_institutional_agents
    
    validator = TrustGovernanceValidator()
    agents = create_institutional_agents()
    
    # Test 1: RBAC validation
    print("Test 1: RBAC Validation")
    citizen = next(a for a in agents if a.type == PersonaType.CITIZEN)
    violation = validator.validate_rbac(citizen, "approve_proposal", "WF_001", DomainType.MAINTENANCE)
    print(f"  Citizen trying to approve: {'VIOLATION' if violation else 'OK'}\n")
    
    # Test 2: Budget authorization
    print("Test 2: Budget Authorization")
    manager = next(a for a in agents if a.type == PersonaType.DEPARTMENT_MANAGER)
    violation = validator.validate_approval_chain("WF_002", 150000, [PersonaType.DEPARTMENT_MANAGER])
    print(f"  Large budget with only manager approval: {'VIOLATION' if violation else 'OK'}\n")
    
    # Test 3: Self-approval
    print("Test 3: Conflict of Interest")
    engineer = next(a for a in agents if a.type == PersonaType.MAINTENANCE_ENGINEER)
    violation = validator.validate_self_approval(engineer, engineer, "WF_003")
    print(f"  Engineer approving own proposal: {'VIOLATION' if violation else 'OK'}\n")
    
    # Summary
    print("="*60)
    summary = validator.get_violation_summary()
    print("VIOLATION SUMMARY:")
    print(f"  Total: {summary['total_violations']}")
    print(f"  By Severity: {summary['by_severity']}")
    print(f"  Critical: {summary['critical_violations']}")
