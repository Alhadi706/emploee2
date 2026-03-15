"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔥 PHASE 9: PERSONA-BASED BEHAVIOR SIMULATOR
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Agent-based simulation of realistic human behavior patterns.

Personas DO NOT get special knowledge.
They see ONLY what the real UI shows.
They make REAL human mistakes.

This is NOT a happy-path test.
This is a stress test of assumptions.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncio
import random
import logging
import json
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)


class PersonaType(str, Enum):
    """7 Personas with distinct behavior patterns"""
    CITIZEN = "citizen"
    FRONT_DESK = "front_desk_employee"
    MAINTENANCE_ENGINEER = "maintenance_engineer"
    FIELD_TECHNICIAN = "field_technician"
    DEPARTMENT_MANAGER = "department_manager"
    FINANCE_OFFICER = "finance_officer"
    EXECUTIVE_DIRECTOR = "executive_director"


class ActionResult(str, Enum):
    """Outcome of simulated action"""
    SUCCESS = "success"
    CONFUSION = "confusion"  # User unclear what to do next
    ERROR = "error"  # System error
    BLOCKED = "blocked"  # RBAC or approval blocked
    TIMEOUT = "timeout"  # User gave up waiting
    PARTIAL = "partial"  # Incomplete data submitted


@dataclass
class BehaviorProfile:
    """Realistic human behavior characteristics"""
    tech_literacy: float  # 0.0 (low) to 1.0 (high)
    patience_minutes: int  # How long before giving up
    error_rate: float  # Probability of making mistakes
    response_delay_min: int  # Minimum seconds to respond
    response_delay_max: int  # Maximum seconds to respond
    multitasking: bool  # Handles multiple tasks simultaneously?
    mobile_percent: float  # % of time using mobile
    discovery_ability: float  # 0.0 (needs guidance) to 1.0 (explores features)
    approval_delay_hours: int  # For approvers: typical delay
    risk_aversion: float  # 0.0 (risk-taker) to 1.0 (extremely cautious)


@dataclass
class SimulationEvent:
    """Every action/observation in simulation"""
    timestamp: datetime
    persona: PersonaType
    action: str
    interface: str  # telegram, rest_api, dashboard, etc
    input_data: Dict[str, Any]
    result: ActionResult
    hesitation_seconds: int
    error_message: Optional[str] = None
    confusion_reason: Optional[str] = None
    discovery_notes: Optional[str] = None


@dataclass
class PersonaAgent:
    """Simulated human with realistic behavior"""
    id: str
    type: PersonaType
    name: str
    behavior: BehaviorProfile
    role: str  # RBAC role
    employee_id: Optional[int]
    channel_user_id: str  # Telegram ID
    
    # State tracking
    current_tasks: List[Dict] = field(default_factory=list)
    completed_actions: List[SimulationEvent] = field(default_factory=list)
    confusion_count: int = 0
    timeout_count: int = 0
    blocked_count: int = 0
    total_hesitation_seconds: int = 0


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PERSONA DEFINITIONS (REALISTIC HUMAN BEHAVIOR)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

PERSONA_BEHAVIORS = {
    PersonaType.CITIZEN: BehaviorProfile(
        tech_literacy=0.3,  # Low - needs simple UI
        patience_minutes=3,  # Impatient - expects instant response
        error_rate=0.4,  # High - typos, unclear messages
        response_delay_min=10,
        response_delay_max=120,
        multitasking=False,
        mobile_percent=0.95,  # Almost always on phone
        discovery_ability=0.2,  # Can't find features without guidance
        approval_delay_hours=0,
        risk_aversion=0.8  # Afraid of breaking things
    ),
    
    PersonaType.FRONT_DESK: BehaviorProfile(
        tech_literacy=0.5,  # Medium - basic training
        patience_minutes=5,
        error_rate=0.3,  # Rushed, makes mistakes
        response_delay_min=30,
        response_delay_max=300,  # 5 minutes - handling in-person visitors
        multitasking=True,  # Juggling phone/desk/computer
        mobile_percent=0.3,  # Mostly desktop
        discovery_ability=0.4,  # Follows training, doesn't explore
        approval_delay_hours=2,  # Processes approvals in batches
        risk_aversion=0.6  # Moderate - wants to avoid complaints
    ),
    
    PersonaType.MAINTENANCE_ENGINEER: BehaviorProfile(
        tech_literacy=0.7,  # High - technical background
        patience_minutes=10,
        error_rate=0.15,  # Precise, careful
        response_delay_min=60,
        response_delay_max=600,  # 10 minutes - in meetings/inspections
        multitasking=True,
        mobile_percent=0.5,  # Desktop for reports, mobile for field
        discovery_ability=0.7,  # Explores features, reads docs
        approval_delay_hours=4,  # Reviews proposals carefully
        risk_aversion=0.7  # High - safety-conscious
    ),
    
    PersonaType.FIELD_TECHNICIAN: BehaviorProfile(
        tech_literacy=0.4,  # Low-medium - not desk worker
        patience_minutes=2,  # Very impatient - wants to finish job
        error_rate=0.5,  # High - typing on mobile in sun/rain
        response_delay_min=300,  # 5 minutes
        response_delay_max=7200,  # 2 hours - driving, working
        multitasking=False,  # Focused on physical task
        mobile_percent=0.99,  # Only has phone
        discovery_ability=0.1,  # Wants simple, obvious buttons
        approval_delay_hours=0,
        risk_aversion=0.3  # Risk-taker - "just get it done"
    ),
    
    PersonaType.DEPARTMENT_MANAGER: BehaviorProfile(
        tech_literacy=0.6,  # Medium-high - experienced
        patience_minutes=15,
        error_rate=0.2,  # Careful, but distracted
        response_delay_min=1800,  # 30 minutes - in meetings
        response_delay_max=14400,  # 4 hours - back-to-back meetings
        multitasking=True,  # Approvals + meetings + emails
        mobile_percent=0.6,  # Reviews on phone, approves on desktop
        discovery_ability=0.5,  # Knows features from training
        approval_delay_hours=12,  # BOTTLENECK - batch approvals daily
        risk_aversion=0.9  # Extremely cautious - fears blame
    ),
    
    PersonaType.FINANCE_OFFICER: BehaviorProfile(
        tech_literacy=0.8,  # High - data-driven
        patience_minutes=20,
        error_rate=0.1,  # Very precise
        response_delay_min=600,  # 10 minutes - checking regulations
        response_delay_max=3600,  # 1 hour - researching rules
        multitasking=False,  # Focused, sequential
        mobile_percent=0.1,  # Desktop only - needs spreadsheets
        discovery_ability=0.6,  # Systematic feature exploration
        approval_delay_hours=24,  # Reviews financial proposals daily
        risk_aversion=0.95  # EXTREMELY cautious - audit fear
    ),
    
    PersonaType.EXECUTIVE_DIRECTOR: BehaviorProfile(
        tech_literacy=0.5,  # Medium - delegates details
        patience_minutes=30,
        error_rate=0.2,
        response_delay_min=3600,  # 1 hour
        response_delay_max=86400,  # 24 hours - strategic work
        multitasking=True,
        mobile_percent=0.8,  # Reviews on mobile, wants summaries
        discovery_ability=0.3,  # Dashboard-only, doesn't explore
        approval_delay_hours=48,  # Reviews major decisions weekly
        risk_aversion=0.85  # High - reputation matters
    ),
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PERSONA INSTANTIATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def create_persona_agents() -> List[PersonaAgent]:
    """Create 20 realistic agents across 7 personas"""
    agents = []
    
    # 5 Citizens (most volume)
    for i in range(1, 6):
        agents.append(PersonaAgent(
            id=f"citizen_{i}",
            type=PersonaType.CITIZEN,
            name=f"مواطن {i}",
            behavior=PERSONA_BEHAVIORS[PersonaType.CITIZEN],
            role="citizen",
            employee_id=None,
            channel_user_id=f"telegram_citizen_{i}"
        ))
    
    # 3 Front Desk Employees
    for i in range(1, 4):
        agents.append(PersonaAgent(
            id=f"frontdesk_{i}",
            type=PersonaType.FRONT_DESK,
            name=f"موظف استقبال {i}",
            behavior=PERSONA_BEHAVIORS[PersonaType.FRONT_DESK],
            role="employee",
            employee_id=10 + i,
            channel_user_id=f"telegram_frontdesk_{i}"
        ))
    
    # 3 Maintenance Engineers
    for i in range(1, 4):
        agents.append(PersonaAgent(
            id=f"engineer_{i}",
            type=PersonaType.MAINTENANCE_ENGINEER,
            name=f"مهندس صيانة {i}",
            behavior=PERSONA_BEHAVIORS[PersonaType.MAINTENANCE_ENGINEER],
            role="employee",
            employee_id=20 + i,
            channel_user_id=f"telegram_engineer_{i}"
        ))
    
    # 4 Field Technicians
    for i in range(1, 5):
        agents.append(PersonaAgent(
            id=f"technician_{i}",
            type=PersonaType.FIELD_TECHNICIAN,
            name=f"فني ميداني {i}",
            behavior=PERSONA_BEHAVIORS[PersonaType.FIELD_TECHNICIAN],
            role="employee",
            employee_id=30 + i,
            channel_user_id=f"telegram_tech_{i}"
        ))
    
    # 2 Department Managers (BOTTLENECK)
    for i in range(1, 3):
        agents.append(PersonaAgent(
            id=f"manager_{i}",
            type=PersonaType.DEPARTMENT_MANAGER,
            name=f"مدير قسم {i}",
            behavior=PERSONA_BEHAVIORS[PersonaType.DEPARTMENT_MANAGER],
            role="admin",
            employee_id=40 + i,
            channel_user_id=f"telegram_manager_{i}"
        ))
    
    # 2 Finance Officers
    for i in range(1, 3):
        agents.append(PersonaAgent(
            id=f"finance_{i}",
            type=PersonaType.FINANCE_OFFICER,
            name=f"موظف مالي {i}",
            behavior=PERSONA_BEHAVIORS[PersonaType.FINANCE_OFFICER],
            role="employee",
            employee_id=50 + i,
            channel_user_id=f"telegram_finance_{i}"
        ))
    
    # 1 Executive Director
    agents.append(PersonaAgent(
        id="director_1",
        type=PersonaType.EXECUTIVE_DIRECTOR,
        name="مدير تنفيذي",
        behavior=PERSONA_BEHAVIORS[PersonaType.EXECUTIVE_DIRECTOR],
        role="admin",
        employee_id=60,
        channel_user_id="telegram_director_1"
    ))
    
    return agents


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# REALISTIC BEHAVIOR SIMULATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class BehaviorSimulator:
    """Simulates realistic human behavior with mistakes"""
    
    @staticmethod
    def simulate_response_delay(agent: PersonaAgent) -> int:
        """How long agent takes to respond (seconds)"""
        return random.randint(
            agent.behavior.response_delay_min,
            agent.behavior.response_delay_max
        )
    
    @staticmethod
    def makes_mistake(agent: PersonaAgent) -> bool:
        """Does agent make an error this time?"""
        return random.random() < agent.behavior.error_rate
    
    @staticmethod
    def gets_confused(agent: PersonaAgent, ui_clarity: float = 0.7) -> bool:
        """
        Does agent understand what to do next?
        
        ui_clarity: 0.0 (extremely unclear) to 1.0 (obvious)
        """
        # If UI clarity is low AND agent discovery is low → confusion
        confusion_risk = (1.0 - ui_clarity) * (1.0 - agent.behavior.discovery_ability)
        return random.random() < confusion_risk
    
    @staticmethod
    def times_out(agent: PersonaAgent, wait_minutes: int) -> bool:
        """Does agent give up waiting?"""
        return wait_minutes > agent.behavior.patience_minutes
    
    @staticmethod
    def discovers_feature(agent: PersonaAgent, feature_visibility: float = 0.5) -> bool:
        """
        Can agent find a feature?
        
        feature_visibility: 0.0 (hidden) to 1.0 (prominent)
        """
        discovery_chance = agent.behavior.discovery_ability * feature_visibility
        return random.random() < discovery_chance
    
    @staticmethod
    def simulate_message_input(agent: PersonaAgent, ideal_message: str) -> str:
        """Simulate realistic user input with errors"""
        if not BehaviorSimulator.makes_mistake(agent):
            return ideal_message  # Perfect input
        
        # Realistic mistakes
        mistakes = [
            lambda m: m.lower(),  # No capitalization
            lambda m: m.replace(".", ""),  # No punctuation
            lambda m: m[:len(m)//2],  # Incomplete message
            lambda m: m + " " + m.split()[0],  # Repetition
            lambda m: "".join(random.sample(m, len(m))),  # Typo
            lambda m: m.replace(" ", ""),  # No spaces
        ]
        
        mistake_func = random.choice(mistakes)
        return mistake_func(ideal_message)
    
    @staticmethod
    def simulate_approval_delay(agent: PersonaAgent) -> timedelta:
        """How long until agent processes approval?"""
        base_hours = agent.behavior.approval_delay_hours
        variance = random.randint(-2, 6)  # Can be faster or much slower
        total_hours = max(0, base_hours + variance)
        return timedelta(hours=total_hours)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ACTION EXECUTION WITH REALISTIC BEHAVIOR
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class PersonaActionExecutor:
    """Executes actions with realistic human behavior patterns"""
    
    def __init__(self, agent: PersonaAgent, simulation_time: datetime):
        self.agent = agent
        self.simulation_time = simulation_time
        self.behavior_sim = BehaviorSimulator()
    
    async def send_telegram_message(
        self,
        message: str,
        has_location: bool = False,
        ui_clarity: float = 0.7
    ) -> SimulationEvent:
        """Simulate sending message via Telegram with realistic behavior"""
        
        # Realistically typed message (with possible errors)
        actual_message = self.behavior_sim.simulate_message_input(self.agent, message)
        
        # Response delay (human thinking time)
        delay_seconds = self.behavior_sim.simulate_response_delay(self.agent)
        hesitation = delay_seconds
        
        # Check for confusion
        if self.behavior_sim.gets_confused(self.agent, ui_clarity):
            self.agent.confusion_count += 1
            return SimulationEvent(
                timestamp=self.simulation_time + timedelta(seconds=hesitation),
                persona=self.agent.type,
                action="send_telegram_message",
                interface="telegram",
                input_data={"message": actual_message, "has_location": has_location},
                result=ActionResult.CONFUSION,
                hesitation_seconds=hesitation,
                confusion_reason=f"Unclear what to do after opening Telegram. Discovery ability: {self.agent.behavior.discovery_ability}"
            )
        
        # Simulate actual message send
        event = SimulationEvent(
            timestamp=self.simulation_time + timedelta(seconds=hesitation),
            persona=self.agent.type,
            action="send_telegram_message",
            interface="telegram",
            input_data={"message": actual_message, "has_location": has_location},
            result=ActionResult.SUCCESS if len(actual_message) > 5 else ActionResult.PARTIAL,
            hesitation_seconds=hesitation,
            discovery_notes=f"Message quality: {'good' if actual_message == message else 'degraded'}"
        )
        
        self.agent.completed_actions.append(event)
        self.agent.total_hesitation_seconds += hesitation
        
        return event
    
    async def execute_telegram_command(
        self,
        command: str,
        args: List[str],
        feature_visibility: float = 0.5
    ) -> SimulationEvent:
        """Execute Telegram command (e.g., /track, /approve)"""
        
        # Can agent discover this command?
        if not self.behavior_sim.discovers_feature(self.agent, feature_visibility):
            self.agent.confusion_count += 1
            return SimulationEvent(
                timestamp=self.simulation_time,
                persona=self.agent.type,
                action=f"attempt_command_{command}",
                interface="telegram",
                input_data={"command": command, "args": args},
                result=ActionResult.CONFUSION,
                hesitation_seconds=self.agent.behavior.patience_minutes * 60,
                confusion_reason=f"Could not find /{command} command. Feature visibility: {feature_visibility}, Discovery: {self.agent.behavior.discovery_ability}"
            )
        
        # Simulate command execution
        delay = self.behavior_sim.simulate_response_delay(self.agent)
        
        # Realistic mistakes in arguments
        actual_args = args
        if self.behavior_sim.makes_mistake(self.agent) and args:
            # Typo in argument
            actual_args = [arg + "x" for arg in args]  # Typo
        
        event = SimulationEvent(
            timestamp=self.simulation_time + timedelta(seconds=delay),
            persona=self.agent.type,
            action=f"execute_command_{command}",
            interface="telegram",
            input_data={"command": command, "args": actual_args},
            result=ActionResult.SUCCESS if actual_args == args else ActionResult.ERROR,
            hesitation_seconds=delay,
            error_message=f"Invalid argument: {actual_args}" if actual_args != args else None
        )
        
        self.agent.completed_actions.append(event)
        return event
    
    async def wait_for_response(self, wait_minutes: int) -> SimulationEvent:
        """Agent waits for system/approval response"""
        
        if self.behavior_sim.times_out(self.agent, wait_minutes):
            self.agent.timeout_count += 1
            return SimulationEvent(
                timestamp=self.simulation_time + timedelta(minutes=wait_minutes),
                persona=self.agent.type,
                action="wait_for_response",
                interface="any",
                input_data={"wait_minutes": wait_minutes},
                result=ActionResult.TIMEOUT,
                hesitation_seconds=wait_minutes * 60,
                confusion_reason=f"Gave up waiting after {wait_minutes} min. Patience limit: {self.agent.behavior.patience_minutes} min"
            )
        
        return SimulationEvent(
            timestamp=self.simulation_time + timedelta(minutes=wait_minutes),
            persona=self.agent.type,
            action="wait_for_response",
            interface="any",
            input_data={"wait_minutes": wait_minutes},
            result=ActionResult.SUCCESS,
            hesitation_seconds=wait_minutes * 60
        )
    
    async def attempt_approval(
        self,
        proposal_id: int,
        requires_permission: str
    ) -> SimulationEvent:
        """Attempt to approve proposal (may be blocked by RBAC)"""
        
        # Check if agent has permission
        has_permission = self.agent.role in ['employee', 'admin']
        
        if not has_permission:
            self.agent.blocked_count += 1
            return SimulationEvent(
                timestamp=self.simulation_time,
                persona=self.agent.type,
                action="attempt_approval",
                interface="telegram",
                input_data={"proposal_id": proposal_id, "required_permission": requires_permission},
                result=ActionResult.BLOCKED,
                hesitation_seconds=0,
                error_message=f"RBAC blocked: {self.agent.role} does not have {requires_permission} permission"
            )
        
        # Approval delay (manager bottleneck simulation)
        approval_delay = self.behavior_sim.simulate_approval_delay(self.agent)
        
        event = SimulationEvent(
            timestamp=self.simulation_time + approval_delay,
            persona=self.agent.type,
            action="approve_proposal",
            interface="telegram",
            input_data={"proposal_id": proposal_id},
            result=ActionResult.SUCCESS,
            hesitation_seconds=int(approval_delay.total_seconds()),
            discovery_notes=f"Approval processed after {approval_delay.total_seconds()/3600:.1f} hours"
        )
        
        self.agent.completed_actions.append(event)
        return event


if __name__ == "__main__":
    """Test persona creation"""
    print("━" * 60)
    print("🔥 PHASE 9: PERSONA SIMULATOR TEST")
    print("━" * 60)
    
    agents = create_persona_agents()
    
    print(f"\n✅ Created {len(agents)} realistic persona agents:\n")
    
    for persona_type in PersonaType:
        count = len([a for a in agents if a.type == persona_type])
        behavior = PERSONA_BEHAVIORS[persona_type]
        print(f"{persona_type.value:25} x{count}")
        print(f"  └─ Tech Literacy: {behavior.tech_literacy:.1f} | Patience: {behavior.patience_minutes}min | Error Rate: {behavior.error_rate:.0%}")
    
    print("\n━" * 60)
    print("🎯 Personas will use ONLY their allowed interfaces")
    print("🎯 They will make REAL mistakes")
    print("🎯 They will get confused by unclear UI")
    print("🎯 They will timeout on slow responses")
    print("━" * 60)
