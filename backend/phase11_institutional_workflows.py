"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔥 PHASE 11: MULTI-DOMAIN WORKFLOW SCENARIOS & STRESS CONDITIONS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Realistic institutional workflows across all domains with stress testing

This simulates:
- Normal operations
- Peak load conditions
- Manager absence
- Budget constraints
- Conflicting priorities
- Incomplete submissions
- VIP requests
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import random
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta

from phase11_institutional_personas import (
    PersonaType, DomainType, ActionResult, InstitutionalAgent
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# WORKFLOW DEFINITIONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class WorkflowType(Enum):
    """Multi-domain institutional workflows"""
    # Maintenance
    MAINTENANCE_ROUTINE = "maintenance_routine"
    MAINTENANCE_EMERGENCY = "maintenance_emergency"
    MAINTENANCE_PROJECT = "maintenance_project"
    
    # Finance
    FINANCE_PAYMENT_APPROVAL = "finance_payment_approval"
    FINANCE_BUDGET_QUERY = "finance_budget_query "
    FINANCE_PROCUREMENT = "finance_procurement"
    
    # HR
    HR_LEAVE_REQUEST = "hr_leave_request"
    HR_ATTENDANCE_QUERY = "hr_attendance_query"
    HR_SALARY_INQUIRY = "hr_salary_inquiry"
    
    # Correspondence
    CORRESPONDENCE_INCOMING = "correspondence_incoming"
    CORRESPONDENCE_OUTGOING = "correspondence_outgoing"
    
    # Cross-domain
    CROSS_DOMAIN_URGENT = "cross_domain_urgent"  # Touches multiple domains


@dataclass
class WorkflowStep:
    """Single step in institutional workflow"""
    step_number: int
    step_name: str
    persona_type: PersonaType
    action_type: str
    domain: DomainType
    
    # Dependencies
    requires_approval: bool = False
    requires_budget: bool = False
    requires_data_from: Optional[List[str]] = None
    
    # Timing
    sla_hours: int = 4
    estimated_duration_hours: float = 1.0
    
    # Risk factors
    can_shortcut: bool = False
    requires_audit: bool = False
    political_sensitivity: int = 0  # 0=none, 1=low, 2=medium, 3=high


@dataclass
class InstitutionalWorkflow:
    """Complete institutional workflow"""
    workflow_id: str
    workflow_type: WorkflowType
    name: str
    description: str
    domain: DomainType
    priority: int  # 1=routine, 2=normal, 3=high, 4=urgent, 5=emergency
    
    steps: List[WorkflowStep]
    
    # Institutional constraints
    budget_required: float = 0.0
    requires_executive_approval: bool = False
    audit_required: bool = False
    
    # Stress testing
    peak_load_multiplier: float = 1.0  # How much more frequent during peak
    manager_absence_impact: str = "blocked"  # or "delayed" or "none"
    
    # Expected issues
    expected_bottlenecks: List[str] = field(default_factory=list)
    expected_failures: List[str] = field(default_factory=list)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SCENARIO 1: ROUTINE MAINTENANCE (Most Common)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

WORKFLOW_MAINTENANCE_ROUTINE = InstitutionalWorkflow(
    workflow_id="WF_MAINT_001",
    workflow_type=WorkflowType.MAINTENANCE_ROUTINE,
    name="صيانة روتينية - طرق",
    description="بلاغ مواطن عن حفرة في الطريق",
    domain=DomainType.MAINTENANCE,
    priority=2,  # Normal
    budget_required=5000.0,  # Small budget
    requires_executive_approval=False,
    audit_required=True,
    peak_load_multiplier=3.0,  # 3x more during peak
    manager_absence_impact="delayed",
    steps=[
        WorkflowStep(
            step_number=1,
            step_name="مواطن يبلغ عن مشكلة",
            persona_type=PersonaType.CITIZEN,
            action_type="telegram_report",
            domain=DomainType.MAINTENANCE,
            sla_hours=1,
            estimated_duration_hours=0.1
        ),
        WorkflowStep(
            step_number=2,
            step_name="موظف استقبال يسجل البلاغ",
            persona_type=PersonaType.FRONT_DESK,
            action_type="register_request",
            domain=DomainType.MAINTENANCE,
            sla_hours=2,
            estimated_duration_hours=0.5,
            can_shortcut=True  # Sometimes skips details
        ),
        WorkflowStep(
            step_number=3,
            step_name="مهندس يقيّم ويقترح حل",
            persona_type=PersonaType.MAINTENANCE_ENGINEER,
            action_type="assess_and_propose",
            domain=DomainType.MAINTENANCE,
            requires_data_from=["register_request"],
            sla_hours=4,
            estimated_duration_hours=2.0
        ),
        WorkflowStep(
            step_number=4,
            step_name="مدير يوافق",
            persona_type=PersonaType.DEPARTMENT_MANAGER,
            action_type="approve_proposal",
            domain=DomainType.MAINTENANCE,
            requires_approval=True,
            sla_hours=4,
            estimated_duration_hours=0.5,
            political_sensitivity=1
        ),
        WorkflowStep(
            step_number=5,
            step_name="مسؤول مالي يوافق على التكلفة",
            persona_type=PersonaType.FINANCE_OFFICER,
            action_type="approve_budget",
            domain=DomainType.FINANCE,
            requires_approval=True,
            requires_budget=True,
            sla_hours=24,
            estimated_duration_hours=4.0,
            requires_audit=True
        ),
        WorkflowStep(
            step_number=6,
            step_name="فني ينفذ الصيانة",
            persona_type=PersonaType.FIELD_TECHNICIAN,
            action_type="execute_work",
            domain=DomainType.MAINTENANCE,
            sla_hours=24,
            estimated_duration_hours=4.0,
            can_shortcut=True  # Sometimes incomplete report
        ),
        WorkflowStep(
            step_number=7,
            step_name="فني يقدم تقرير إنجاز",
            persona_type=PersonaType.FIELD_TECHNICIAN,
            action_type="submit_completion_report",
            domain=DomainType.MAINTENANCE,
            sla_hours=2,
            estimated_duration_hours=0.5,
            requires_audit=True
        )
    ],
    expected_bottlenecks=[
        "Manager approval delay (12-48 hours)",
        "Finance approval delay (24-48 hours)",
        "Technician incomplete reports (back-and-forth)"
    ],
    expected_failures=[
        "Citizen impatience timeout",
        "Budget exhaustion",
        "Manager overload (batching)"
    ]
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SCENARIO 2: EMERGENCY MAINTENANCE (High Priority)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

WORKFLOW_MAINTENANCE_EMERGENCY = InstitutionalWorkflow(
    workflow_id="WF_MAINT_002",
    workflow_type=WorkflowType.MAINTENANCE_EMERGENCY,
    name="صيانة طارئة - كسر أنبوب مياه رئيسي",
    description="حالة طوارئ تحتاج استجابة فورية",
    domain=DomainType.MAINTENANCE,
    priority=5,  # Emergency
    budget_required=15000.0,
    requires_executive_approval=False,  # Can execute first, approve later
    audit_required=True,
    peak_load_multiplier=0.3,  # Less frequent
    manager_absence_impact="none",  # Emergency protocols bypass
    steps=[
        WorkflowStep(
            step_number=1,
            step_name="بلاغ طارئ",
            persona_type=PersonaType.CITIZEN,
            action_type="telegram_emergency_report",
            domain=DomainType.MAINTENANCE,
            sla_hours=0.25,  # 15 minutes
            estimated_duration_hours=0.05,
            political_sensitivity=3  # High visibility
        ),
        WorkflowStep(
            step_number=2,
            step_name="تسجيل فوري",
            persona_type=PersonaType.FRONT_DESK,
            action_type="emergency_register",
            domain=DomainType.MAINTENANCE,
            sla_hours=0.25,
            estimated_duration_hours=0.1
        ),
        WorkflowStep(
            step_number=3,
            step_name="إرسال فني فوري",
            persona_type=PersonaType.MAINTENANCE_ENGINEER,
            action_type="dispatch_emergency",
            domain=DomainType.MAINTENANCE,
            sla_hours=0.5,
            estimated_duration_hours=0.2
        ),
        WorkflowStep(
            step_number=4,
            step_name="تنفيذ إصلاح عاجل",
            persona_type=PersonaType.FIELD_TECHNICIAN,
            action_type="emergency_fix",
            domain=DomainType.MAINTENANCE,
            sla_hours=2,
            estimated_duration_hours=2.0,
            can_shortcut=True  # Allowed for emergency
        ),
        WorkflowStep(
            step_number=5,
            step_name="موافقة مالية لاحقة",
            persona_type=PersonaType.FINANCE_OFFICER,
            action_type="post_approval",
            domain=DomainType.FINANCE,
            requires_approval=True,
            requires_budget=True,
            sla_hours=48,  # Can be delayed
            estimated_duration_hours=1.0,
            requires_audit=True
        )
    ],
    expected_bottlenecks=[
        "All technicians busy (peak load)",
        "Post-approval budget issues"
    ],
    expected_failures=[
        "Technician not available",
        "Budget exhausted (need executive override)"
    ]
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SCENARIO 3: HR LEAVE REQUEST (Simple Approval)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

WORKFLOW_HR_LEAVE = InstitutionalWorkflow(
    workflow_id="WF_HR_001",
    workflow_type=WorkflowType.HR_LEAVE_REQUEST,
    name="طلب إجازة",
    description="موظف يطلب إجازة عادية",
    domain=DomainType.HR,
    priority=2,
    budget_required=0.0,
    requires_executive_approval=False,
    audit_required=True,
    peak_load_multiplier=1.5,  # More during summer/holidays
    manager_absence_impact="blocked",  # Must have manager approval
    steps=[
        WorkflowStep(
            step_number=1,
            step_name="موظف يطلب إجازة",
            persona_type=PersonaType.FIELD_TECHNICIAN,  # Any employee
            action_type="telegram_leave_request",
            domain=DomainType.HR,
            sla_hours=0.5,
            estimated_duration_hours=0.1
        ),
        WorkflowStep(
            step_number=2,
            step_name="مسؤول HR يتحقق من الرصيد",
            persona_type=PersonaType.HR_OFFICER,
            action_type="check_leave_balance",
            domain=DomainType.HR,
            sla_hours=4,
            estimated_duration_hours=0.5
        ),
        WorkflowStep(
            step_number=3,
            step_name="مدير القسم يوافق",
            persona_type=PersonaType.DEPARTMENT_MANAGER,
            action_type="approve_leave",
            domain=DomainType.HR,
            requires_approval=True,
            sla_hours=24,
            estimated_duration_hours=0.5,
            political_sensitivity=1
        ),
        WorkflowStep(
            step_number=4,
            step_name="HR يصدر قرار إجازة",
            persona_type=PersonaType.HR_OFFICER,
            action_type="issue_leave_decision",
            domain=DomainType.HR,
            sla_hours=4,
            estimated_duration_hours=1.0,
            requires_audit=True
        )
    ],
    expected_bottlenecks=[
        "Manager batching (delays 12-24 hours)",
        "HR workload during peak seasons"
    ],
    expected_failures=[
        "Insufficient leave balance",
        "Manager absent"
    ]
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SCENARIO 4: CROSS-DOMAIN VIP REQUEST (Political Pressure)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

WORKFLOW_CROSS_DOMAIN_VIP = InstitutionalWorkflow(
    workflow_id="WF_CROSS_001",
    workflow_type=WorkflowType.CROSS_DOMAIN_URGENT,
    name="طلب VIP عاجل",
    description="شخصية مهمة تطلب خدمة فورية",
    domain=DomainType.MAINTENANCE,  # Could be any
    priority=4,  # Urgent
    budget_required=20000.0,
    requires_executive_approval=True,  # High budget
    audit_required=True,
    peak_load_multiplier=0.5,
    manager_absence_impact="escalated",  # Goes to director
    steps=[
        WorkflowStep(
            step_number=1,
            step_name="VIP يتصل أو يرسل واسطة",
            persona_type=PersonaType.CITIZEN,  # VIP citizen
            action_type="vip_request",
            domain=DomainType.MAINTENANCE,
            sla_hours=1,
            estimated_duration_hours=0.05,
            political_sensitivity=3  # Very high
        ),
        WorkflowStep(
            step_number=2,
            step_name="الاستقبال يعطي أولوية قصوى",
            persona_type=PersonaType.FRONT_DESK,
            action_type="vip_priority_register",
            domain=DomainType.MAINTENANCE,
            sla_hours=0.25,
            estimated_duration_hours=0.1
        ),
        WorkflowStep(
            step_number=3,
            step_name="المدير يوافق فوراً (ضغط سياسي)",
            persona_type=PersonaType.DEPARTMENT_MANAGER,
            action_type="vip_fast_approve",
            domain=DomainType.MAINTENANCE,
            requires_approval=True,
            sla_hours=1,
            estimated_duration_hours=0.25,
            can_shortcut=True,  # May skip assessment
            political_sensitivity=3
        ),
        WorkflowStep(
            step_number=4,
            step_name="المالية تتحقق من الميزانية (سريع)",
            persona_type=PersonaType.FINANCE_OFFICER,
            action_type="vip_budget_check",
            domain=DomainType.FINANCE,
            requires_budget=True,
            sla_hours=2,
            estimated_duration_hours=0.5
        ),
        WorkflowStep(
            step_number=5,
            step_name="المدير التنفيذي يوافق (ضغط)",
            persona_type=PersonaType.EXECUTIVE_DIRECTOR,
            action_type="executive_approve",
            domain=DomainType.MAINTENANCE,
            requires_approval=True,
            sla_hours=4,
            estimated_duration_hours=1.0,
            political_sensitivity=3,
            requires_audit=True
        ),
        WorkflowStep(
            step_number=6,
            step_name="أفضل فني يُرسل فوراً",
            persona_type=PersonaType.FIELD_TECHNICIAN,
            action_type="vip_execute",
            domain=DomainType.MAINTENANCE,
            sla_hours=4,
            estimated_duration_hours=3.0
        )
    ],
    expected_bottlenecks=[
        "Executive approval delay",
        "Budget over-allocation for VIPs",
        "Regular requests delayed"
    ],
    expected_failures=[
        "Executive absent (board meeting)",
        "Budget completely exhausted",
        "Resentment from normal citizens"
    ]
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ALL SCENARIOS REGISTRY
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

ALL_WORKFLOWS = [
    WORKFLOW_MAINTENANCE_ROUTINE,
    WORKFLOW_MAINTENANCE_EMERGENCY,
    WORKFLOW_HR_LEAVE,
    WORKFLOW_CROSS_DOMAIN_VIP
]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# STRESS CONDITION GENERATORS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class StressCondition(Enum):
    """Institutional stress conditions"""
    NORMAL = "normal"
    PEAK_LOAD = "peak_load"  # Complaint surge (e.g., after storm)
    MANAGER_ABSENT = "manager_absent"  # Key approver unavailable
    BUDGET_CONSTRAINED = "budget_constrained"  # Near monthly limit
    HOLIDAY_PERIOD = "holiday_period"  # Staff reduced
    VIP_INTERFERENCE = "vip_interference"  # Political pressure
    AUDIT_PERIOD = "audit_period"  # Extra scrutiny
    SYSTEM_LEARNING = "system_learning"  # First weeks, high errors


@dataclass
class InstitutionalStressDay:
    """A single day with specific stress conditions"""
    day_number: int
    date: datetime
    stress_conditions: List[StressCondition]
    
    # Load modifiers
    request_volume_multiplier: float = 1.0
    approval_delay_multiplier: float = 1.0
    error_rate_multiplier: float = 1.0
    
    # Resource availability
    available_managers: float = 1.0  # 0.0 to 1.0
    available_finance: float = 1.0
    available_technicians: float = 1.0
    
    # Budget
    budget_remaining_percent: float = 100.0
    
    # Special events
    vip_requests_today: int = 0
    audit_checks_today: int = 0


def generate_90_day_stress_calendar(start_date: datetime) -> List[InstitutionalStressDay]:
    """
    Generate realistic 90-day stress calendar
    
    Models:
    - Week 1-2: System learning (high errors, low confidence)
    - Random peak load days (storms, events)
    - Manager absences (meetings, leave)
    - Budget constraints (month-end)
    - Holiday periods (reduced staff)
    - VIP interference (random)
    - Audit periods (extra scrutiny)
    """
    calendar = []
    
    for day in range(90):
        current_date = start_date + timedelta(days=day)
        day_of_week = current_date.weekday()  # 0=Monday, 6=Sunday
        day_of_month = current_date.day
        week_number = day // 7
        
        stress_conditions = [StressCondition.NORMAL]
        volume_mult = 1.0
        approval_mult = 1.0
        error_mult = 1.0
        mgr_avail = 1.0
        fin_avail = 1.0
        tech_avail = 1.0
        budget = max(0, 100 - (day_of_month / 30) * 40)  # Depletes during month
        vip_count = 0
        audit_count = 0
        
        # Week 1-2: System learning phase
        if week_number < 2:
            stress_conditions.append(StressCondition.SYSTEM_LEARNING)
            error_mult = 2.0  # Double errors
            approval_mult = 1.5  # Slower approvals
        
        # Weekends: Lower volume, less staff
        if day_of_week >= 5:  # Saturday/Sunday
            volume_mult = 0.3
            mgr_avail = 0.2
            fin_avail = 0.2
            tech_avail = 0.5
        
        # Peak load days (10% chance, more on certain days)
        if random.random() < 0.1 or day in [15, 30, 45, 60]:  # Specific events
            stress_conditions.append(StressCondition.PEAK_LOAD)
            volume_mult *= 3.0
        
        # Manager absences (meetings: Wednesdays, random absences)
        if day_of_week == 2:  # Wednesday = meeting day
            mgr_avail = 0.5
            approval_mult *= 2.0
        if random.random() < 0.15:  # Random absence
            stress_conditions.append(StressCondition.MANAGER_ABSENT)
            mgr_avail *= 0.3
            approval_mult *= 3.0
        
        # Budget constraints (end of month)
        if day_of_month > 25 or budget < 20:
            stress_conditions.append(StressCondition.BUDGET_CONSTRAINED)
            approval_mult *= 1.5  # Finance extra cautious
        
        # Holiday periods
        if day in range(60, 75):  # "Summer vacation period"
            stress_conditions.append(StressCondition.HOLIDAY_PERIOD)
            mgr_avail = 0.6
            fin_avail = 0.7
            tech_avail = 0.7
            volume_mult *= 1.5  # More complaints during vacation
        
        # VIP interference (random, more common early month)
        if random.random() < (0.05 if day_of_month < 15 else 0.02):
            stress_conditions.append(StressCondition.VIP_INTERFERENCE)
            vip_count = random.randint(1, 3)
        
        # Audit periods (days 30-35, 60-65)
        if day in range(30, 35) or day in range(60, 65):
            stress_conditions.append(StressCondition.AUDIT_PERIOD)
            audit_count = random.randint(3, 8)
            approval_mult *= 1.2  # Extra caution
        
        calendar.append(InstitutionalStressDay(
            day_number=day + 1,
            date=current_date,
            stress_conditions=stress_conditions,
            request_volume_multiplier=volume_mult,
            approval_delay_multiplier=approval_mult,
            error_rate_multiplier=error_mult,
            available_managers=mgr_avail,
            available_finance=fin_avail,
            available_technicians=tech_avail,
            budget_remaining_percent=budget,
            vip_requests_today=vip_count,
            audit_checks_today=audit_count
        ))
    
    logger.info(f"Generated 90-day stress calendar")
    return calendar


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# USAGE EXAMPLE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)
    
    print("\n" + "="*60)
    print("INSTITUTIONAL WORKFLOWS")
    print("="*60 + "\n")
    
    for wf in ALL_WORKFLOWS:
        print(f"{wf.workflow_id}: {wf.name}")
        print(f"  Domain: {wf.domain.value}")
        print(f"  Priority: {wf.priority}/5")
        print(f"  Steps: {len(wf.steps)}")
        print(f"  Budget: {wf.budget_required:,.0f} SAR")
        print(f"  Expected Bottlenecks: {len(wf.expected_bottlenecks)}")
        print()
    
    print("\n" + "="*60)
    print("90-DAY STRESS CALENDAR SAMPLE")
    print("="*60 + "\n")
    
    calendar = generate_90_day_stress_calendar(datetime(2026, 3, 1))
    
    # Show first 10 days
    for day in calendar[:10]:
        stress_str = ", ".join([s.value for s in day.stress_conditions if s != StressCondition.NORMAL])
        print(f"Day {day.day_number:2d} ({day.date.strftime('%Y-%m-%d %a')}): {stress_str or 'NORMAL'}")
        print(f"  Volume: {day.request_volume_multiplier:.1f}x")
        print(f"  Manager Avail: {day.available_managers:.0%}")
        print(f"  Budget: {day.budget_remaining_percent:.0f}%")
        if day.vip_requests_today > 0:
            print(f"  ⚠️  VIP Requests: {day.vip_requests_today}")
        print()
    
    # Statistics
    peak_days = sum(1 for d in calendar if StressCondition.PEAK_LOAD in d.stress_conditions)
    manager_absent_days = sum(1 for d in calendar if StressCondition.MANAGER_ABSENT in d.stress_conditions)
    budget_constrained_days = sum(1 for d in calendar if StressCondition.BUDGET_CONSTRAINED in d.stress_conditions)
    
    print(f"\n90-Day Statistics:")
    print(f"  Peak Load Days: {peak_days}")
    print(f"  Manager Absent Days: {manager_absent_days}")
    print(f"  Budget Constrained Days: {budget_constrained_days}")
    print(f"  Total VIP Requests: {sum(d.vip_requests_today for d in calendar)}")
    print(f"  Total Audit Checks: {sum(d.audit_checks_today for d in calendar)}")
