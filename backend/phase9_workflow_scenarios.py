"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔥 PHASE 9: WORKFLOW SCENARIO DEFINITIONS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Complete end-to-end workflows with realistic variations and failure modes.

These are NOT unit tests. These are stress tests of:
- UX clarity
- Workflow discoverable
- Error handling
- Approval bottlenecks
- Role confusion

Each scenario simulates REAL human behavior under REAL stress.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncio
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum

from phase9_persona_simulator import (
    PersonaAgent, PersonaType, PersonaActionExecutor,
    ActionResult, SimulationEvent, create_persona_agents
)


class WorkflowType(str, Enum):
    """Critical workflows to simulate"""
    CITIZEN_REPORT_INFRASTRUCTURE = "citizen_report_infrastructure"
    MANAGER_APPROVE_MAINTENANCE = "manager_approve_maintenance"
    TECHNICIAN_SUBMIT_REPORT = "technician_submit_report"
    FINANCE_RECORD_COST = "finance_record_cost"
    EXECUTIVE_REVIEW_KPI = "executive_review_kpi"
    EMERGENCY_ESCALATION = "emergency_escalation"
    DUPLICATE_APPROVAL_ATTEMPT = "duplicate_approval_attempt"
    WRONG_ROLE_COMMAND = "wrong_role_command"
    PARTIAL_DATA_SUBMISSION = "partial_data_submission"
    LATE_RESPONSE_CASCADE = "late_response_cascade"


@dataclass
class WorkflowStep:
    """Single step in workflow"""
    step_number: int
    step_name: str
    persona_type: PersonaType
    action_type: str  # send_message, execute_command, wait, approve, etc
    action_params: Dict[str, Any]
    expected_outcome: ActionResult
    ui_clarity: float = 0.7  # How clear is the next action?
    feature_visibility: float = 0.5  # How discoverable is the feature?
    timeout_risk: bool = False  # Can this step timeout?
    confusion_risk: bool = False  # Can user get confused here?


@dataclass
class WorkflowScenario:
    """Complete workflow with expected UX issues"""
    workflow_id: str
    workflow_type: WorkflowType
    name: str
    description: str
    steps: List[WorkflowStep]
    expected_ux_issues: List[str]  # What we expect to find
    expected_bottlenecks: List[str]
    expected_hidden_features: List[str]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SCENARIO 1: CITIZEN INFRASTRUCTURE REPORT (HAPPY PATH)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SCENARIO_CITIZEN_REPORT = WorkflowScenario(
    workflow_id="WF001",
    workflow_type=WorkflowType.CITIZEN_REPORT_INFRASTRUCTURE,
    name="Citizen Reports Water Leak via Telegram",
    description="Low tech literacy citizen reports infrastructure issue. Tests: Message clarity, confirmation feedback, tracking discoverability.",
    steps=[
        WorkflowStep(
            step_number=1,
            step_name="Citizen opens Telegram bot",
            persona_type=PersonaType.CITIZEN,
            action_type="discover_bot",
            action_params={},
            expected_outcome=ActionResult.SUCCESS,
            ui_clarity=0.5,  # Is /start obvious?
            confusion_risk=True  # Citizens might not know to /start
        ),
        WorkflowStep(
            step_number=2,
            step_name="Citizen sends location + text report",
            persona_type=PersonaType.CITIZEN,
            action_type="send_telegram_message",
            action_params={
                "message": "يوجد تسرب مياه كبير في شارع الملك فهد بالقرب من الحديقة",
                "has_location": True
            },
            expected_outcome=ActionResult.SUCCESS,
            ui_clarity=0.8,  # Text input is obvious
            feature_visibility=0.3  # Location attachment NOT obvious
        ),
        WorkflowStep(
            step_number=3,
            step_name="System confirms with request number",
            persona_type=PersonaType.CITIZEN,
            action_type="receive_confirmation",
            action_params={"expected_format": "REQ-2026-XXXX"},
            expected_outcome=ActionResult.SUCCESS,
            ui_clarity=0.9,  # Confirmation is clear
            confusion_risk=False
        ),
        WorkflowStep(
            step_number=4,
            step_name="Citizen tries to track request",
            persona_type=PersonaType.CITIZEN,
            action_type="execute_telegram_command",
            action_params={"command": "track", "args": ["REQ-2026-0001"]},
            expected_outcome=ActionResult.CONFUSION,  # EXPECTED FAILURE
            ui_clarity=0.3,  # /track NOT mentioned in confirmation!
            feature_visibility=0.2,  # Commands not discoverable
            confusion_risk=True  # WHERE IS /track EXPLAINED?
        ),
    ],
    expected_ux_issues=[
        "/start command not explained (new users confused)",
        "Location attachment icon not discoverable",
        "/track command not mentioned in confirmation message",
        "No list of available commands shown proactively",
        "Request number format (REQ-YYYY-NNNN) not explained"
    ],
    expected_bottlenecks=[],
    expected_hidden_features=[
        "/track command (hidden until discovered)",
        "Location attachment (many users won't use)",
        "/help command (not advertised)"
    ]
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SCENARIO 2: MANAGER APPROVAL BOTTLENECK
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SCENARIO_MANAGER_APPROVAL = WorkflowScenario(
    workflow_id="WF002",
    workflow_type=WorkflowType.MANAGER_APPROVE_MAINTENANCE,
    name="Manager Approval Bottleneck (12-hour delay)",
    description="Department manager receives notification but delays approval. Tests: Notification clarity, approval urgency, batch processing.",
    steps=[
        WorkflowStep(
            step_number=1,
            step_name="Manager receives approval notification",
            persona_type=PersonaType.DEPARTMENT_MANAGER,
            action_type="receive_notification",
            action_params={"notification_type": "approval_needed"},
            expected_outcome=ActionResult.SUCCESS,
            ui_clarity=0.6,  # Notification clear but NOT urgent
            timeout_risk=True  # Manager ignores for hours
        ),
        WorkflowStep(
            step_number=2,
            step_name="Manager waits 12 hours (in meetings)",
            persona_type=PersonaType.DEPARTMENT_MANAGER,
            action_type="wait_for_response",
            action_params={"wait_minutes": 720},  # 12 hours
            expected_outcome=ActionResult.SUCCESS,
            ui_clarity=1.0,
            confusion_risk=False
        ),
        WorkflowStep(
            step_number=3,
            step_name="Manager tries to find pending approvals",
            persona_type=PersonaType.DEPARTMENT_MANAGER,
            action_type="execute_telegram_command",
            action_params={"command": "my_tasks", "args": []},
            expected_outcome=ActionResult.CONFUSION,  # MIGHT NOT KNOW COMMAND
            ui_clarity=0.4,  # /my_tasks not obvious
            feature_visibility=0.3,
            confusion_risk=True
        ),
        WorkflowStep(
            step_number=4,
            step_name="Manager approves proposal",
            persona_type=PersonaType.DEPARTMENT_MANAGER,
            action_type="execute_telegram_command",
            action_params={"command": "approve", "args": ["123"]},
            expected_outcome=ActionResult.SUCCESS,
            ui_clarity=0.8,  # /approve is clear IF discovered
            feature_visibility=0.5
        ),
    ],
    expected_ux_issues=[
        "Notification lacks urgency indicator (no SLA countdown)",
        "/my_tasks command not prominent",
        "No way to batch-approve multiple proposals",
        "Proposal details not shown in notification (requires separate query)",
        "No reminder after X hours of inaction"
    ],
    expected_bottlenecks=[
        "Manager batches approvals → 12-48 hour delays",
        "No escalation if manager doesn't respond",
        "Single point of failure (only 2 managers for all departments)"
    ],
    expected_hidden_features=[
        "/my_tasks command",
        "Proposal ID format",
        "Inline keyboard buttons (if implemented)"
    ]
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SCENARIO 3: FIELD TECHNICIAN MOBILE STRUGGLE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SCENARIO_TECHNICIAN_REPORT = WorkflowScenario(
    workflow_id="WF003",
    workflow_type=WorkflowType.TECHNICIAN_SUBMIT_REPORT,
    name="Field Technician Submits Report (Mobile, Rushed)",
    description="Technician in field tries to submit report via mobile. Tests: Mobile UX, partial data handling, error recovery.",
    steps=[
        WorkflowStep(
            step_number=1,
            step_name="Technician receives work order notification",
            persona_type=PersonaType.FIELD_TECHNICIAN,
            action_type="receive_notification",
            action_params={"notification_type": "work_order_assigned"},
            expected_outcome=ActionResult.SUCCESS,
            ui_clarity=0.7
        ),
        WorkflowStep(
            step_number=2,
            step_name="Technician completes work (2 hours)",
            persona_type=PersonaType.FIELD_TECHNICIAN,
            action_type="wait_for_response",
            action_params={"wait_minutes": 120},
            expected_outcome=ActionResult.SUCCESS,
            ui_clarity=1.0
        ),
        WorkflowStep(
            step_number=3,
            step_name="Technician tries to report completion",
            persona_type=PersonaType.FIELD_TECHNICIAN,
            action_type="send_telegram_message",
            action_params={
                "message": "تم الانتهاء من الصيانة",  # No details!
                "has_location": False
            },
            expected_outcome=ActionResult.PARTIAL,  # MISSING DATA
            ui_clarity=0.3,  # What format does system expect?
            confusion_risk=True  # No form/template!
        ),
        WorkflowStep(
            step_number=4,
            step_name="System asks for missing details",
            persona_type=PersonaType.FIELD_TECHNICIAN,
            action_type="receive_prompt",
            action_params={"prompt": "Please provide work order ID and cost"},
            expected_outcome=ActionResult.CONFUSION,  # Technician frustrated
            ui_clarity=0.5,
            timeout_risk=True  # Technician gives up
        ),
    ],
    expected_ux_issues=[
        "No structured form for report submission",
        "Required data fields not explained upfront",
        "Multi-step data collection is tedious on mobile",
        "No template or example shown",
        "Error message not helpful (what format?)"
    ],
    expected_bottlenecks=[
        "Technicians submit incomplete reports → back-and-forth delays",
        "No offline capability (field has poor signal)",
        "Typing on mobile in sun → high error rate"
    ],
    expected_hidden_features=[
        "Structured report command (if exists)",
        "Photo attachment (many won't use)",
        "Voice message option (if exists)"
    ]
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SCENARIO 4: FINANCE OFFICER AUDIT ANXIETY
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SCENARIO_FINANCE_RECORDING = WorkflowScenario(
    workflow_id="WF004",
    workflow_type=WorkflowType.FINANCE_RECORD_COST,
    name="Finance Officer Records Cost (Extreme Caution)",
    description="Finance officer needs to record maintenance cost. Tests: Data validation, audit trail, reversal capability.",
    steps=[
        WorkflowStep(
            step_number=1,
            step_name="Finance officer receives cost proposal",
            persona_type=PersonaType.FINANCE_OFFICER,
            action_type="receive_notification",
            action_params={"notification_type": "financial_approval_needed"},
            expected_outcome=ActionResult.SUCCESS,
            ui_clarity=0.7
        ),
        WorkflowStep(
            step_number=2,
            step_name="Finance officer looks for validation rules",
            persona_type=PersonaType.FINANCE_OFFICER,
            action_type="search_documentation",
            action_params={"seeking": "budget_limits"},
            expected_outcome=ActionResult.CONFUSION,  # WHERE ARE RULES?
            ui_clarity=0.2,  # No embedded rules!
            feature_visibility=0.1,
            confusion_risk=True
        ),
        WorkflowStep(
            step_number=3,
            step_name="Finance officer delays 24 hours (researching)",
            persona_type=PersonaType.FINANCE_OFFICER,
            action_type="wait_for_response",
            action_params={"wait_minutes": 1440},  # 24 hours
            expected_outcome=ActionResult.SUCCESS,
            ui_clarity=1.0
        ),
        WorkflowStep(
            step_number=4,
            step_name="Finance officer approves with notes",
            persona_type=PersonaType.FINANCE_OFFICER,
            action_type="execute_telegram_command",
            action_params={"command": "approve", "args": ["456"]},
            expected_outcome=ActionResult.SUCCESS,
            ui_clarity=0.6  # Can they add notes?
        ),
    ],
    expected_ux_issues=[
        "Financial rules/limits not shown in proposal",
        "No budget balance check visible",
        "Cannot add approval notes via Telegram",
        "No reversal mechanism explained",
        "Audit trail not visible to approver"
    ],
    expected_bottlenecks=[
        "Finance officer researches rules offline → 24-48 hour delays",
        "Fear of audit → excessive caution",
        "No pre-approval validation"
    ],
    expected_hidden_features=[
        "Budget dashboard (if exists)",
        "Approval notes field",
        "Audit log viewer"
    ]
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SCENARIO 5: EXECUTIVE DASHBOARD-ONLY
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SCENARIO_EXECUTIVE_KPI = WorkflowScenario(
    workflow_id="WF005",
    workflow_type=WorkflowType.EXECUTIVE_REVIEW_KPI,
    name="Executive Reviews KPIs (Dashboard Only)",
    description="Executive director reviews performance metrics. Tests: Dashboard clarity, drill-down capability, mobile summary.",
    steps=[
        WorkflowStep(
            step_number=1,
            step_name="Executive opens dashboard",
            persona_type=PersonaType.EXECUTIVE_DIRECTOR,
            action_type="open_dashboard",
            action_params={"interface": "mobile"},
            expected_outcome=ActionResult.SUCCESS,
            ui_clarity=0.6,  # Too many metrics?
            confusion_risk=True
        ),
        WorkflowStep(
            step_number=2,
            step_name="Executive looks for SLA compliance",
            persona_type=PersonaType.EXECUTIVE_DIRECTOR,
            action_type="search_metric",
            action_params={"metric_name": "sla_compliance"},
            expected_outcome=ActionResult.CONFUSION,  # WHERE IS IT?
            ui_clarity=0.3,  # Metric buried or missing
            feature_visibility=0.2
        ),
        WorkflowStep(
            step_number=3,
            step_name="Executive tries to drill down on delays",
            persona_type=PersonaType.EXECUTIVE_DIRECTOR,
            action_type="click_drill_down",
            action_params={"metric": "average_response_time"},
            expected_outcome=ActionResult.CONFUSION,  # No drill-down?
            ui_clarity=0.4,
            feature_visibility=0.3,
            confusion_risk=True
        ),
    ],
    expected_ux_issues=[
        "Too many metrics shown (overwhelming)",
        "No prioritization (what's critical?)",
        "SLA compliance not prominent",
        "No drill-down to root causes",
        "Mobile view not optimized (too much scrolling)"
    ],
    expected_bottlenecks=[
        "Executive cannot diagnose issues → escalates to managers → delays",
        "No alerts for critical degradation"
    ],
    expected_hidden_features=[
        "Drill-down functionality (if exists)",
        "Export to PDF",
        "Historical comparison"
    ]
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# FAILURE SCENARIO 1: DUPLICATE APPROVAL
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SCENARIO_DUPLICATE_APPROVAL = WorkflowScenario(
    workflow_id="FAIL001",
    workflow_type=WorkflowType.DUPLICATE_APPROVAL_ATTEMPT,
    name="Manager Tries to Approve Twice (Safety Guard Test)",
    description="Manager accidentally tries to approve same proposal twice. Tests: Idempotency, clear error messages.",
    steps=[
        WorkflowStep(
            step_number=1,
            step_name="Manager approves proposal",
            persona_type=PersonaType.DEPARTMENT_MANAGER,
            action_type="execute_telegram_command",
            action_params={"command": "approve", "args": ["789"]},
            expected_outcome=ActionResult.SUCCESS,
            ui_clarity=0.8
        ),
        WorkflowStep(
            step_number=2,
            step_name="Manager clicks approve again (confusion)",
            persona_type=PersonaType.DEPARTMENT_MANAGER,
            action_type="execute_telegram_command",
            action_params={"command": "approve", "args": ["789"]},
            expected_outcome=ActionResult.BLOCKED,  # Safety guard!
            ui_clarity=0.9,  # Error message should be VERY clear
            confusion_risk=False
        ),
    ],
    expected_ux_issues=[
        "Confirmation message doesn't make it obvious proposal is approved",
        "No visual indicator that approval is final"
    ],
    expected_bottlenecks=[],
    expected_hidden_features=[]
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# FAILURE SCENARIO 2: WRONG ROLE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SCENARIO_WRONG_ROLE = WorkflowScenario(
    workflow_id="FAIL002",
    workflow_type=WorkflowType.WRONG_ROLE_COMMAND,
    name="Citizen Tries Employee Command (RBAC Test)",
    description="Citizen attempts /approve command. Tests: RBAC clarity, helpful error messages.",
    steps=[
        WorkflowStep(
            step_number=1,
            step_name="Citizen tries /approve",
            persona_type=PersonaType.CITIZEN,
            action_type="execute_telegram_command",
            action_params={"command": "approve", "args": ["999"]},
            expected_outcome=ActionResult.BLOCKED,  # RBAC blocks
            ui_clarity=0.7,  # Error message should explain WHY
            confusion_risk=True  # Citizen confused why command exists
        ),
    ],
    expected_ux_issues=[
        "/help shows commands user cannot execute (confusing)",
        "Error message doesn't explain role requirements clearly",
        "No guidance on how to escalate if citizen thinks they need approval"
    ],
    expected_bottlenecks=[],
    expected_hidden_features=[]
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# FAILURE SCENARIO 3: LATE RESPONSE CASCADE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SCENARIO_LATE_CASCADE = WorkflowScenario(
    workflow_id="FAIL003",
    workflow_type=WorkflowType.LATE_RESPONSE_CASCADE,
    name="Late Responses Create 72-Hour Delay Cascade",
    description="Each actor delays → cascading impact on citizen. Tests: SLA tracking, escalation, visibility of delays.",
    steps=[
        WorkflowStep(
            step_number=1,
            step_name="Citizen reports urgent issue",
            persona_type=PersonaType.CITIZEN,
            action_type="send_telegram_message",
            action_params={"message": "عطل خطير - طريق مغلق بالكامل"},
            expected_outcome=ActionResult.SUCCESS,
            ui_clarity=0.8
        ),
        WorkflowStep(
            step_number=2,
            step_name="Front desk delays routing (4 hours)",
            persona_type=PersonaType.FRONT_DESK,
            action_type="wait_for_response",
            action_params={"wait_minutes": 240},
            expected_outcome=ActionResult.SUCCESS,
            ui_clarity=1.0,
            timeout_risk=True
        ),
        WorkflowStep(
            step_number=3,
            step_name="Manager delays approval (24 hours)",
            persona_type=PersonaType.DEPARTMENT_MANAGER,
            action_type="wait_for_response",
            action_params={"wait_minutes": 1440},
            expected_outcome=ActionResult.SUCCESS,
            ui_clarity=1.0,
            timeout_risk=True
        ),
        WorkflowStep(
            step_number=4,
            step_name="Technician delayed by other tasks (24 hours)",
            persona_type=PersonaType.FIELD_TECHNICIAN,
            action_type="wait_for_response",
            action_params={"wait_minutes": 1440},
            expected_outcome=ActionResult.SUCCESS,
            ui_clarity=1.0,
            timeout_risk=True
        ),
        WorkflowStep(
            step_number=5,
            step_name="Finance delays approval (24 hours)",
            persona_type=PersonaType.FINANCE_OFFICER,
            action_type="wait_for_response",
            action_params={"wait_minutes": 1440},
            expected_outcome=ActionResult.SUCCESS,
            ui_clarity=1.0,
            timeout_risk=True
        ),
        WorkflowStep(
            step_number=6,
            step_name="Citizen checks status after 72 hours",
            persona_type=PersonaType.CITIZEN,
            action_type="execute_telegram_command",
            action_params={"command": "track", "args": ["REQ-2026-0042"]},
            expected_outcome=ActionResult.TIMEOUT,  # Citizen gave up!
            ui_clarity=0.5,
            timeout_risk=True
        ),
    ],
    expected_ux_issues=[
        "No SLA countdown shown to citizen",
        "No escalation after X hours",
        "No bottleneck alerts to management",
        "Citizen has zero visibility into delays",
        "No urgency indicator passed through workflow"
    ],
    expected_bottlenecks=[
        "Multi-stage approvals → exponential delays",
        "No parallel processing",
        "No auto-escalation"
    ],
    expected_hidden_features=[]
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ALL SCENARIOS REGISTRY
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

ALL_SCENARIOS = [
    SCENARIO_CITIZEN_REPORT,
    SCENARIO_MANAGER_APPROVAL,
    SCENARIO_TECHNICIAN_REPORT,
    SCENARIO_FINANCE_RECORDING,
    SCENARIO_EXECUTIVE_KPI,
    SCENARIO_DUPLICATE_APPROVAL,
    SCENARIO_WRONG_ROLE,
    SCENARIO_LATE_CASCADE,
]


if __name__ == "__main__":
    """Print workflow scenario summary"""
    print("━" * 60)
    print("🔥 PHASE 9: WORKFLOW SCENARIOS")
    print("━" * 60)
    
    print(f"\n✅ Defined {len(ALL_SCENARIOS)} stress-test workflows:\n")
    
    for scenario in ALL_SCENARIOS:
        print(f"[{scenario.workflow_id}] {scenario.name}")
        print(f"  Type: {scenario.workflow_type.value}")
        print(f"  Steps: {len(scenario.steps)}")
        print(f"  Expected UX Issues: {len(scenario.expected_ux_issues)}")
        print(f"  Expected Bottlenecks: {len(scenario.expected_bottlenecks)}")
        print(f"  Expected Hidden Features: {len(scenario.expected_hidden_features)}")
        print()
    
    print("━" * 60)
    print("🎯 These workflows will discover:")
    print("   - Hidden features users cannot find")
    print("   - Approval bottlenecks causing delays")
    print("   - Confusing UI/UX patterns")
    print("   - Edge cases in error handling")
    print("━" * 60)
