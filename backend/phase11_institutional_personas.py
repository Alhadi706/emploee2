"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔥 PHASE 11: INSTITUTIONAL DIGITAL TWIN SIMULATOR
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

90-day simulation of full institutional operations

This simulates a REAL INSTITUTION with:
- Multiple departments
- Conflicting priorities
- Resource constraints
- Human fatigue
- Policy enforcement
- Budget limits
- Governance oversight

Goal: Prove the system can survive 3+ months of realistic institutional chaos.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import random
import logging
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# INSTITUTIONAL PERSONAS (Enhanced from Phase 9)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class PersonaType(Enum):
    """Institutional roles"""
    CITIZEN = "citizen"
    FRONT_DESK = "front_desk"
    MAINTENANCE_ENGINEER = "maintenance_engineer"
    FIELD_TECHNICIAN = "field_technician"
    DEPARTMENT_MANAGER = "department_manager"
    FINANCE_OFFICER = "finance_officer"
    HR_OFFICER = "hr_officer"
    EXECUTIVE_DIRECTOR = "executive_director"
    INTERNAL_AUDITOR = "internal_auditor"


class DomainType(Enum):
    """Service domains"""
    MAINTENANCE = "maintenance"
    FINANCE = "finance"
    HR = "hr"
    CORRESPONDENCE = "correspondence"
    PROCUREMENT = "procurement"


class ActionResult(Enum):
    """Action outcomes"""
    SUCCESS = "success"
    CONFUSION = "confusion"
    ERROR = "error"
    BLOCKED = "blocked"
    TIMEOUT = "timeout"
    PARTIAL = "partial"
    UNAUTHORIZED = "unauthorized"  # NEW: Security violation


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# INSTITUTIONAL BEHAVIOR PROFILES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@dataclass
class InstitutionalBehavior:
    """
    Realistic institutional behavior patterns
    
    Goes beyond individual traits to model:
    - Workload fatigue
    - Political pressure
    - Budget constraints
    - Department conflicts
    """
    # Individual traits (from Phase 9)
    tech_literacy: float  # 0.0 to 1.0
    patience_minutes: int
    error_rate: float
    response_delay_min: int  # seconds
    response_delay_max: int
    mobile_percent: float
    discovery_ability: float
    approval_delay_hours: int
    risk_aversion: float
    
    # NEW: Institutional behavior
    fatigue_accumulation_rate: float = 0.01  # How fast they burn out
    workload_capacity: int = 10  # Max concurrent tasks before degradation
    shortcuts_probability: float = 0.0  # Probability of taking shortcuts under pressure
    escalation_threshold: int = 24  # Hours before escalating stuck items
    batch_processing_tendency: float = 0.5  # 0=immediate, 1=batch everything
    political_pressure_sensitivity: float = 0.5  # How much VIP requests affect them
    
    # Department loyalty vs institutional loyalty
    department_loyalty: float = 0.7  # Will prioritize dept over institution
    
    # Governance compliance
    compliance_rate: float = 1.0  # Probability of following all rules
    audit_awareness: float = 0.8  # How much they care about audit trail


@dataclass
class InstitutionalAgent:
    """
    An agent representing a person in the institution
    
    Tracks:
    - Current workload
    - Fatigue level
    - Recent behaviors
    - Department affiliation
    """
    id: str
    name: str
    type: PersonaType
    department: str
    behavior: InstitutionalBehavior
    
    # State tracking
    current_workload: int = 0
    fatigue_level: float = 0.0  # 0.0 to 1.0
    tasks_today: int = 0
    mistakes_today: int = 0
    shortcuts_taken: int = 0
    
    # History
    completed_actions: List[str] = field(default_factory=list)
    blocked_count: int = 0
    escalated_count: int = 0
    
    # Telegram info
    channel_user_id: str = field(default_factory=lambda: f"sim_{random.randint(100000, 999999)}")
    role: str = "citizen"
    employee_id: Optional[int] = None
    
    def can_handle_task(self) -> bool:
        """Check if agent can handle another task"""
        if self.current_workload >= self.behavior.workload_capacity:
            return False
        
        # Fatigue affects capacity
        fatigue_penalty = int(self.fatigue_level * self.behavior.workload_capacity)
        return self.current_workload < (self.behavior.workload_capacity - fatigue_penalty)
    
    def will_take_shortcut(self) -> bool:
        """Decide if agent takes shortcut under pressure"""
        if self.current_workload < self.behavior.workload_capacity * 0.7:
            return False  # Not under pressure
        
        # Pressure + fatigue increases shortcuts
        shortcut_prob = self.behavior.shortcuts_probability * (1 + self.fatigue_level)
        return random.random() < shortcut_prob
    
    def accumulate_fatigue(self):
        """Daily fatigue accumulation"""
        workload_factor = self.current_workload / self.behavior.workload_capacity
        daily_fatigue = self.behavior.fatigue_accumulation_rate * workload_factor
        self.fatigue_level = min(1.0, self.fatigue_level + daily_fatigue)
    
    def reset_daily(self):
        """Reset daily counters"""
        self.tasks_today = 0
        self.mistakes_today = 0
        # Fatigue reduces slightly overnight
        self.fatigue_level = max(0.0, self.fatigue_level - 0.1)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# INSTITUTIONAL BEHAVIOR TEMPLATES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

INSTITUTIONAL_BEHAVIORS = {
    PersonaType.CITIZEN: InstitutionalBehavior(
        tech_literacy=0.3,
        patience_minutes=3,
        error_rate=0.4,
        response_delay_min=600,  # 10 min
        response_delay_max=7200,  # 2 hours
        mobile_percent=0.95,
        discovery_ability=0.2,
        approval_delay_hours=0,
        risk_aversion=0.8,
        # Institutional
        fatigue_accumulation_rate=0.0,  # Citizens don't get employee fatigue
        workload_capacity=1,
        shortcuts_probability=0.0,
        political_pressure_sensitivity=0.0,
        department_loyalty=0.0,
        compliance_rate=1.0,
        audit_awareness=0.0
    ),
    
    PersonaType.FRONT_DESK: InstitutionalBehavior(
        tech_literacy=0.5,
        patience_minutes=5,
        error_rate=0.3,
        response_delay_min=300,  # 5 min
        response_delay_max=3600,  # 1 hour
        mobile_percent=0.3,
        discovery_ability=0.5,
        approval_delay_hours=2,
        risk_aversion=0.7,
        # Institutional
        fatigue_accumulation_rate=0.02,  # Burns out quickly (high volume)
        workload_capacity=15,  # Can handle many tasks
        shortcuts_probability=0.2,  # Sometimes skips steps under pressure
        escalation_threshold=12,  # Escalates quickly
        batch_processing_tendency=0.3,  # Mostly immediate
        political_pressure_sensitivity=0.8,  # Very sensitive to VIP requests
        department_loyalty=0.5,
        compliance_rate=0.95,  # Usually follows rules
        audit_awareness=0.7
    ),
    
    PersonaType.DEPARTMENT_MANAGER: InstitutionalBehavior(
        tech_literacy=0.6,
        patience_minutes=15,
        error_rate=0.2,
        response_delay_min=1800,  # 30 min
        response_delay_max=14400,  # 4 hours
        mobile_percent=0.6,
        discovery_ability=0.5,
        approval_delay_hours=12,  # BOTTLENECK
        risk_aversion=0.9,  # Very cautious
        # Institutional
        fatigue_accumulation_rate=0.015,
        workload_capacity=12,
        shortcuts_probability=0.1,  # Rarely takes shortcuts
        escalation_threshold=24,
        batch_processing_tendency=0.8,  # LOVES batching (causes delays)
        political_pressure_sensitivity=0.9,  # Very sensitive
        department_loyalty=0.8,  # Strong dept loyalty
        compliance_rate=0.98,  # Almost always compliant
        audit_awareness=0.9
    ),
    
    PersonaType.FINANCE_OFFICER: InstitutionalBehavior(
        tech_literacy=0.8,
        patience_minutes=20,
        error_rate=0.1,  # Very precise
        response_delay_min=600,  # 10 min
        response_delay_max=3600,  # 1 hour
        mobile_percent=0.1,  # Desktop only
        discovery_ability=0.6,
        approval_delay_hours=24,  # MAJOR BOTTLENECK
        risk_aversion=0.95,  # EXTREMELY cautious
        # Institutional
        fatigue_accumulation_rate=0.01,
        workload_capacity=8,  # Low capacity (thorough review)
        shortcuts_probability=0.05,  # Almost never shortcuts
        escalation_threshold=48,  # Slow to escalate
        batch_processing_tendency=0.9,  # EXTREME batching
        political_pressure_sensitivity=0.3,  # Resists pressure (policy-driven)
        department_loyalty=0.9,  # Very loyal to finance rules
        compliance_rate=0.99,  # Obsessive about compliance
        audit_awareness=0.95  # Paranoid about audit
    ),
    
    PersonaType.FIELD_TECHNICIAN: InstitutionalBehavior(
        tech_literacy=0.4,
        patience_minutes=2,  # Very impatient
        error_rate=0.5,  # Highest error rate
        response_delay_min=300,  # 5 min
        response_delay_max=7200,  # 2 hours
        mobile_percent=0.99,  # Always mobile
        discovery_ability=0.1,  # Lowest discovery
        approval_delay_hours=0,
        risk_aversion=0.4,  # Risk-taker
        # Institutional
        fatigue_accumulation_rate=0.03,  # Physical fatigue
        workload_capacity=5,  # Can only handle few tasks
        shortcuts_probability=0.4,  # HIGH - takes shortcuts often
        escalation_threshold=4,  # Escalates quickly when blocked
        batch_processing_tendency=0.1,  # Does tasks immediately
        political_pressure_sensitivity=0.2,  # Doesn't care about politics
        department_loyalty=0.6,
        compliance_rate=0.85,  # Sometimes skips documentation
        audit_awareness=0.4  # Low audit awareness
    ),
    
    PersonaType.HR_OFFICER: InstitutionalBehavior(
        tech_literacy=0.7,
        patience_minutes=10,
        error_rate=0.2,
        response_delay_min=900,  # 15 min
        response_delay_max=7200,  # 2 hours
        mobile_percent=0.4,
        discovery_ability=0.6,
        approval_delay_hours=8,
        risk_aversion=0.8,
        # Institutional
        fatigue_accumulation_rate=0.015,
        workload_capacity=10,
        shortcuts_probability=0.15,
        escalation_threshold=24,
        batch_processing_tendency=0.6,  # Moderate batching
        political_pressure_sensitivity=0.7,  # Sensitive to management
        department_loyalty=0.7,
        compliance_rate=0.95,
        audit_awareness=0.85
    ),
    
    PersonaType.EXECUTIVE_DIRECTOR: InstitutionalBehavior(
        tech_literacy=0.5,
        patience_minutes=30,
        error_rate=0.15,
        response_delay_min=3600,  # 1 hour
        response_delay_max=86400,  # 24 hours
        mobile_percent=0.8,
        discovery_ability=0.3,  # Dashboard-only
        approval_delay_hours=48,  # Very slow
        risk_aversion=0.85,
        # Institutional
        fatigue_accumulation_rate=0.005,  # Low direct workload
        workload_capacity=5,  # Very limited capacity
        shortcuts_probability=0.05,
        escalation_threshold=72,  # Very slow to act
        batch_processing_tendency=0.95,  # EXTREME batching
        political_pressure_sensitivity=0.5,  # Above politics
        department_loyalty=0.3,  # Institutional loyalty
        compliance_rate=0.98,
        audit_awareness=0.9
    ),
    
    PersonaType.INTERNAL_AUDITOR: InstitutionalBehavior(
        tech_literacy=0.8,
        patience_minutes=60,  # Very patient
        error_rate=0.05,  # Very precise
        response_delay_min=1800,  # 30 min
        response_delay_max=14400,  # 4 hours
        mobile_percent=0.2,
        discovery_ability=0.9,  # Discovers everything
        approval_delay_hours=0,  # Doesn't approve, only audits
        risk_aversion=0.95,
        # Institutional
        fatigue_accumulation_rate=0.01,
        workload_capacity=8,
        shortcuts_probability=0.0,  # NEVER takes shortcuts
        escalation_threshold=1,  # Escalates violations immediately
        batch_processing_tendency=0.4,
        political_pressure_sensitivity=0.1,  # Resistant to pressure
        department_loyalty=0.0,  # NO department loyalty
        compliance_rate=1.0,  # Perfect compliance
        audit_awareness=1.0  # Perfect awareness
    )
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# AGENT CREATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def create_institutional_agents() -> List[InstitutionalAgent]:
    """
    Create realistic institutional population
    
    Mimics a medium-sized municipality:
    - 10 citizens (active complainers)
    - 5 front desk (first line)
    - 3 maintenance engineers
    - 8 field technicians (largest group)
    - 3 department managers (bottleneck)
    - 2 finance officers (bottleneck)
    - 2 HR officers
    - 1 executive director
    - 1 internal auditor
    
    Total: 35 agents
    """
    agents = []
    
    # Citizens (repeat complainers)
    citizen_names = ["أحمد", "فاطمة", "محمد", "نورة", "عبدالله", "سارة", "خالد", "هند", "سعيد", "مريم"]
    for i, name in enumerate(citizen_names):
        agents.append(InstitutionalAgent(
            id=f"CIT{i+1:03d}",
            name=name,
            type=PersonaType.CITIZEN,
            department="مواطنين",
            behavior=INSTITUTIONAL_BEHAVIORS[PersonaType.CITIZEN],
            role="citizen"
        ))
    
    # Front desk
    for i in range(5):
        agents.append(InstitutionalAgent(
            id=f"FD{i+1:03d}",
            name=f"موظف استقبال {i+1}",
            type=PersonaType.FRONT_DESK,
            department="الاستقبال",
            behavior=INSTITUTIONAL_BEHAVIORS[PersonaType.FRONT_DESK],
            role="employee",
            employee_id=100 + i
        ))
    
    # Maintenance engineers
    for i in range(3):
        agents.append(InstitutionalAgent(
            id=f"ENG{i+1:03d}",
            name=f"مهندس صيانة {i+1}",
            type=PersonaType.MAINTENANCE_ENGINEER,
            department="الصيانة",
            behavior=INSTITUTIONAL_BEHAVIORS[PersonaType.MAINTENANCE_ENGINEER] if i < 2 
                     else INSTITUTIONAL_BEHAVIORS[PersonaType.FRONT_DESK],  # One incompetent
            role="employee",
            employee_id=200 + i
        ))
    
    # Field technicians
    for i in range(8):
        agents.append(InstitutionalAgent(
            id=f"TECH{i+1:03d}",
            name=f"فني ميداني {i+1}",
            type=PersonaType.FIELD_TECHNICIAN,
            department="الصيانة الميدانية",
            behavior=INSTITUTIONAL_BEHAVIORS[PersonaType.FIELD_TECHNICIAN],
            role="employee",
            employee_id=300 + i
        ))
    
    # Department managers (BOTTLENECK)
    dept_names = ["الصيانة", "المشاريع", "الخدمات"]
    for i, dept in enumerate(dept_names):
        agents.append(InstitutionalAgent(
            id=f"MGR{i+1:03d}",
            name=f"مدير قسم {dept}",
            type=PersonaType.DEPARTMENT_MANAGER,
            department=dept,
            behavior=INSTITUTIONAL_BEHAVIORS[PersonaType.DEPARTMENT_MANAGER],
            role="manager",
            employee_id=400 + i
        ))
    
    # Finance officers (BOTTLENECK)
    for i in range(2):
        agents.append(InstitutionalAgent(
            id=f"FIN{i+1:03d}",
            name=f"مسؤول مالي {i+1}",
            type=PersonaType.FINANCE_OFFICER,
            department="المالية",
            behavior=INSTITUTIONAL_BEHAVIORS[PersonaType.FINANCE_OFFICER],
            role="finance",
            employee_id=500 + i
        ))
    
    # HR officers
    for i in range(2):
        agents.append(InstitutionalAgent(
            id=f"HR{i+1:03d}",
            name=f"مسؤول موارد بشرية {i+1}",
            type=PersonaType.HR_OFFICER,
            department="الموارد البشرية",
            behavior=INSTITUTIONAL_BEHAVIORS[PersonaType.HR_OFFICER],
            role="employee",
            employee_id=600 + i
        ))
    
    # Executive director
    agents.append(InstitutionalAgent(
        id="EXEC001",
        name="المدير التنفيذي",
        type=PersonaType.EXECUTIVE_DIRECTOR,
        department="الإدارة التنفيذية",
        behavior=INSTITUTIONAL_BEHAVIORS[PersonaType.EXECUTIVE_DIRECTOR],
        role="admin",
        employee_id=700
    ))
    
    # Internal auditor
    agents.append(InstitutionalAgent(
        id="AUD001",
        name="مدقق داخلي",
        type=PersonaType.INTERNAL_AUDITOR,
        department="التدقيق الداخلي",
        behavior=INSTITUTIONAL_BEHAVIORS[PersonaType.INTERNAL_AUDITOR],
        role="auditor",
        employee_id=800
    ))
    
    logger.info(f"Created {len(agents)} institutional agents")
    return agents


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# USAGE EXAMPLE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

if __name__ == "__main__":
    agents = create_institutional_agents()
    
    # Stats
    print(f"\n{'='*60}")
    print("INSTITUTIONAL POPULATION")
    print(f"{'='*60}\n")
    
    by_type = defaultdict(int)
    by_dept = defaultdict(int)
    
    for agent in agents:
        by_type[agent.type.value] += 1
        by_dept[agent.department] += 1
    
    print("By Role:")
    for role, count in sorted(by_type.items()):
        print(f"  {role:30} {count:3d}")
    
    print("\nBy Department:")
    for dept, count in sorted(by_dept.items()):
        print(f"  {dept:30} {count:3d}")
    
    print(f"\nTotal Agents: {len(agents)}")
    
    # Bottleneck analysis
    managers = [a for a in agents if a.type == PersonaType.DEPARTMENT_MANAGER]
    finance = [a for a in agents if a.type == PersonaType.FINANCE_OFFICER]
    technicians = [a for a in agents if a.type == PersonaType.FIELD_TECHNICIAN]
    
    print(f"\n{'='*60}")
    print("BOTTLENECK ANALYSIS")
    print(f"{'='*60}\n")
    print(f"Managers: {len(managers)} (capacity: {sum(m.behavior.workload_capacity for m in managers)} concurrent)")
    print(f"Finance: {len(finance)} (capacity: {sum(f.behavior.workload_capacity for f in finance)} concurrent)")
    print(f"Technicians: {len(technicians)} (capacity: {sum(t.behavior.workload_capacity for t in technicians)} concurrent)")
    
    print(f"\n⚠️  Manager-to-Technician ratio: 1:{len(technicians)//len(managers)}")
    print(f"⚠️  Finance-to-Request ratio: Very high risk of bottleneck")
