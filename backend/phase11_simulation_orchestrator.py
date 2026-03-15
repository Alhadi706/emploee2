"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🚀 PHASE 11: 90-DAY INSTITUTIONAL SIMULATION ORCHESTRATOR
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

This orchestrates a complete 90-day institutional digital twin simulation

KEY CAPABILITIES:
- Multi-domain workflow execution
- Fatigue accumulation over time
- Workload balancing under stress
- Political pressure simulation
- Budget consumption tracking
- Trust & governance validation
- Comprehensive metrics collection
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import random
import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import defaultdict, Counter
import json

from phase11_institutional_personas import (
    PersonaType, DomainType, ActionResult, InstitutionalAgent,
    create_institutional_agents
)
from phase11_institutional_workflows import (
    WorkflowType, InstitutionalWorkflow, WorkflowStep,
    StressCondition, InstitutionalStressDay,
    ALL_WORKFLOWS, generate_90_day_stress_calendar
)

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# WORKFLOW EXECUTION TRACKING
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@dataclass
class WorkflowExecution:
    """Tracks single workflow execution instance"""
    execution_id: str
    workflow: InstitutionalWorkflow
    initiated_by: InstitutionalAgent
    start_time: datetime
    end_time: Optional[datetime] = None
    
    # Progress
    current_step: int = 0
    completed_steps: List[int] = field(default_factory=list)
    blocked_steps: List[int] = field(default_factory=list)
    
    # Agents involved
    assigned_agents: Dict[int, InstitutionalAgent] = field(default_factory=dict)
    
    # Timing
    step_durations: Dict[int, float] = field(default_factory=dict)  # hours
    delays: Dict[int, float] = field(default_factory=dict)  # hours over SLA
    
    # Quality
    shortcuts_taken: int = 0
    errors_encountered: int = 0
    retries: int = 0
    
    # Status
    status: str = "in_progress"  # or "completed", "blocked", "failed"
    failure_reason: Optional[str] = None
    
    # Governance
    unauthorized_actions: List[str] = field(default_factory=list)
    approval_skips: List[str] = field(default_factory=list)
    audit_gaps: List[str] = field(default_factory=list)
    
    def get_lifecycle_hours(self) -> float:
        """Total hours from start to end"""
        if self.end_time:
            return (self.end_time - self.start_time).total_seconds() / 3600
        else:
            return (datetime.now() - self.start_time).total_seconds() / 3600
    
    def get_sla_compliance(self) -> float:
        """Percentage of steps completed within SLA"""
        if not self.completed_steps:
            return 0.0
        on_time = sum(1 for step in self.completed_steps if self.delays.get(step, 0) == 0)
        return on_time / len(self.completed_steps)


@dataclass
class SecurityViolation:
    """Governance violation tracking"""
    timestamp: datetime
    violation_type: str  # 'unauthorized', 'no_approval', 'rbac', 'data_leakage', 'audit_gap'
    severity: str  # 'critical', 'high', 'medium', 'low'
    agent_id: str
    agent_type: PersonaType
    workflow_id: str
    details: str
    detected_by: str = "system"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SIMULATION STATE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@dataclass
class SimulationState:
    """Complete simulation state for 90-day run"""
    start_date: datetime
    current_day: int = 0
    current_date: Optional[datetime] = None
    
    # Agents
    agents: List[InstitutionalAgent] = field(default_factory=list)
    agents_by_type: Dict[PersonaType, List[InstitutionalAgent]] = field(default_factory=lambda: defaultdict(list))
    agents_by_id: Dict[str, InstitutionalAgent] = field(default_factory=dict)
    
    # Workflows
    active_workflows: List[WorkflowExecution] = field(default_factory=list)
    completed_workflows: List[WorkflowExecution] = field(default_factory=list)
    failed_workflows: List[WorkflowExecution] = field(default_factory=list)
    
    # Stress calendar
    stress_calendar: List[InstitutionalStressDay] = field(default_factory=list)
    
    # Budget tracking
    initial_monthly_budget: float = 500000.0  # 500K SAR/month
    current_month_budget: float = 500000.0
    budget_consumed: float = 0.0
    
    # Metrics
    total_requests: int = 0
    completed_requests: int = 0
    failed_requests: int = 0
    
    daily_metrics: Dict[int, Dict[str, Any]] = field(default_factory=lambda: defaultdict(dict))
    
    # Trust & Governance
    security_violations: List[SecurityViolation] = field(default_factory=list)
    
    def get_available_agents(self, persona_type: PersonaType) -> List[InstitutionalAgent]:
        """Get agents of type who can handle more work"""
        return [
            agent for agent in self.agents_by_type[persona_type]
            if agent.can_handle_task()
        ]
    
    def update_monthly_budget(self, day: int):
        """Reset budget at start of each month"""
        if day % 30 == 1:
            self.current_month_budget = self.initial_monthly_budget
            self.budget_consumed = 0.0
            logger.info(f"Day {day}: Budget reset to {self.current_month_budget:,.0f} SAR")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ORCHESTRATOR
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class InstitutionalSimulationOrchestrator:
    """Orchestrates complete 90-day institutional simulation"""
    
    def __init__(self, start_date: datetime, output_dir: str = "./simulation_output"):
        self.state = SimulationState(start_date=start_date)
        self.output_dir = output_dir
        self.execution_counter = 0
        
        logger.info("Initializing Institutional Simulation Orchestrator")
        
        # Load agents
        self._initialize_agents()
        
        # Generate stress calendar
        self.state.stress_calendar = generate_90_day_stress_calendar(start_date)
        
        logger.info(f"Simulation ready: {len(self.state.agents)} agents, 90 days")
    
    def _initialize_agents(self):
        """Load all institutional agents"""
        self.state.agents = create_institutional_agents()
        
        # Index by type and ID
        for agent in self.state.agents:
            self.state.agents_by_type[agent.type].append(agent)
            self.state.agents_by_id[agent.id] = agent
        
        logger.info(f"Loaded {len(self.state.agents)} agents")
        for persona_type, agents in self.state.agents_by_type.items():
            logger.info(f"  {persona_type.value}: {len(agents)}")
    
    def run_simulation(self):
        """Execute complete 90-day simulation"""
        logger.info("\n" + "="*60)
        logger.info("STARTING 90-DAY INSTITUTIONAL SIMULATION")
        logger.info("="*60 + "\n")
        
        for day in range(1, 91):
            self.state.current_day = day
            self.state.current_date = self.state.start_date + timedelta(days=day-1)
            
            stress_day = self.state.stress_calendar[day-1]
            
            logger.info(f"\n{'='*60}")
            logger.info(f"DAY {day}/90 - {stress_day.date.strftime('%Y-%m-%d %A')}")
            stress_str = ", ".join([s.value for s in stress_day.stress_conditions if s != StressCondition.NORMAL])
            logger.info(f"Stress: {stress_str or 'NORMAL'}")
            logger.info(f"{'='*60}\n")
            
            # Morning routine
            self._morning_routine(day)
            
            # Update budget monthly
            self.state.update_monthly_budget(day)
            
            # Generate daily workload
            daily_tasks = self._generate_daily_workload(stress_day)
            logger.info(f"Generated {len(daily_tasks)} tasks for today")
            
            # Execute workflows
            self._execute_daily_workflows(daily_tasks, stress_day)
            
            # Process active workflows
            self._process_active_workflows(stress_day)
            
            # Evening routine
            self._evening_routine(day, stress_day)
            
            # Collect metrics
            self._collect_daily_metrics(day)
            
            # Check for critical issues
            self._check_critical_alerts()
        
        logger.info("\n" + "="*60)
        logger.info("SIMULATION COMPLETE")
        logger.info("="*60 + "\n")
        
        return self._generate_final_report()
    
    def _morning_routine(self, day: int):
        """Morning agent reset and preparation"""
        for agent in self.state.agents:
            agent.reset_daily()
        
        # Weekends: mark some agents as unavailable
        if self.state.current_date.weekday() >= 5:
            # Keep only emergency staff
            pass
    
    def _generate_daily_workload(self, stress_day: InstitutionalStressDay) -> List[InstitutionalWorkflow]:
        """Generate realistic daily workload"""
        tasks = []
        
        # Base rate: ~50 requests/day
        base_rate = 50
        actual_rate = int(base_rate * stress_day.request_volume_multiplier)
        
        # Add VIP requests (high priority)
        for _ in range(stress_day.vip_requests_today):
            tasks.append(self._create_vip_request())
        
        # Distribute remaining by workflow type probabilities
        workflow_probabilities = {
            WorkflowType.MAINTENANCE_ROUTINE: 0.60,  # 60% routine maintenance
            WorkflowType.MAINTENANCE_EMERGENCY: 0.10,  # 10% emergencies
            WorkflowType.HR_LEAVE_REQUEST: 0.15,  # 15% HR
            WorkflowType.CROSS_DOMAIN_URGENT: 0.05,  # 5% VIP/urgent
        }
        
        for _ in range(actual_rate):
            wf_type = random.choices(
                list(workflow_probabilities.keys()),
                weights=list(workflow_probabilities.values())
            )[0]
            
            # Find workflow template
            workflow = next(wf for wf in ALL_WORKFLOWS if wf.workflow_type == wf_type)
            tasks.append(workflow)
        
        return tasks
    
    def _create_vip_request(self) -> InstitutionalWorkflow:
        """Create VIP request workflow"""
        return next(wf for wf in ALL_WORKFLOWS if wf.workflow_type == WorkflowType.CROSS_DOMAIN_URGENT)
    
    def _execute_daily_workflows(self, tasks: List[InstitutionalWorkflow], stress_day: InstitutionalStressDay):
        """Initiate new workflows for the day"""
        for workflow in tasks:
            # Find citizen to initiate
            citizens = self.state.agents_by_type[PersonaType.CITIZEN]
            initiator = random.choice(citizens) if citizens else None
            
            if not initiator:
                continue
            
            # Create execution
            self.execution_counter += 1
            execution = WorkflowExecution(
                execution_id=f"WF_{self.state.current_day:03d}_{self.execution_counter:04d}",
                workflow=workflow,
                initiated_by=initiator,
                start_time=self.state.current_date
            )
            
            self.state.active_workflows.append(execution)
            self.state.total_requests += 1
            
            # Try to execute first step immediately
            self._execute_workflow_step(execution, stress_day)
    
    def _process_active_workflows(self, stress_day: InstitutionalStressDay):
        """Process all active workflows"""
        still_active = []
        
        for execution in self.state.active_workflows:
            # Try to advance workflow
            result = self._try_advance_workflow(execution, stress_day)
            
            if result == "completed":
                execution.status = "completed"
                execution.end_time = self.state.current_date
                self.state.completed_workflows.append(execution)
                self.state.completed_requests += 1
                logger.debug(f"✅ Completed: {execution.execution_id}")
            
            elif result == "failed":
                execution.status = "failed"
                execution.end_time = self.state.current_date
                self.state.failed_workflows.append(execution)
                self.state.failed_requests += 1
                logger.warning(f"❌ Failed: {execution.execution_id} - {execution.failure_reason}")
            
            else:
                still_active.append(execution)
        
        self.state.active_workflows = still_active
    
    def _try_advance_workflow(self, execution: WorkflowExecution, stress_day: InstitutionalStressDay) -> str:
        """Try to advance workflow to next step"""
        if execution.current_step >= len(execution.workflow.steps):
            return "completed"
        
        # Check if we can execute next step
        can_proceed = self._execute_workflow_step(execution, stress_day)
        
        if can_proceed:
            execution.current_step += 1
            execution.completed_steps.append(execution.current_step)
            
            if execution.current_step >= len(execution.workflow.steps):
                return "completed"
        
        # Check for timeout (>7 days)
        if execution.get_lifecycle_hours() > 7 * 24:
            execution.failure_reason = "timeout_exceeded"
            return "failed"
        
        return "in_progress"
    
    def _execute_workflow_step(self, execution: WorkflowExecution, stress_day: InstitutionalStressDay) -> bool:
        """Execute single workflow step"""
        if execution.current_step >= len(execution.workflow.steps):
            return False
        
        step = execution.workflow.steps[execution.current_step]
        
        # Find available agent
        available_agents = self.state.get_available_agents(step.persona_type)
        
        # Apply stress (reduce availability)
        if step.persona_type == PersonaType.DEPARTMENT_MANAGER:
            available_agents = available_agents[:max(1, int(len(available_agents) * stress_day.available_managers))]
        elif step.persona_type == PersonaType.FINANCE_OFFICER:
            available_agents = available_agents[:max(1, int(len(available_agents) * stress_day.available_finance))]
        elif step.persona_type == PersonaType.FIELD_TECHNICIAN:
            available_agents = available_agents[:max(1, int(len(available_agents) * stress_day.available_technicians))]
        
        if not available_agents:
            execution.blocked_steps.append(step.step_number)
            return False
        
        # Assign agent
        agent = random.choice(available_agents)
        execution.assigned_agents[step.step_number] = agent
        agent.current_workload += 1
        agent.tasks_today += 1
        
        # Check if agent will take shortcut
        took_shortcut = False
        if step.can_shortcut and agent.will_take_shortcut():
            took_shortcut = True
            execution.shortcuts_taken += 1
            agent.shortcuts_taken += 1
            logger.debug(f"⚡ Shortcut: {agent.name} on step {step.step_number}")
        
        # Check for errors
        had_error = random.random() < (agent.behavior.error_rate * stress_day.error_rate_multiplier)
        if had_error:
            execution.errors_encountered += 1
            execution.retries += 1
            agent.mistakes_today += 1
            agent.current_workload -= 1  # Release on error
            return False
        
        # Execute step (simulate duration)
        duration = step.estimated_duration_hours * stress_day.approval_delay_multiplier
        execution.step_durations[step.step_number] = duration
        
        # Check SLA
        delay = max(0, duration - step.sla_hours)
        if delay > 0:
            execution.delays[step.step_number] = delay
        
        # Budget consumption
        if step.requires_budget:
            if self.state.current_month_budget >= execution.workflow.budget_required:
                self.state.current_month_budget -= execution.workflow.budget_required
                self.state.budget_consumed += execution.workflow.budget_required
            else:
                execution.failure_reason = "budget_exhausted"
                execution.status = "failed"
                agent.current_workload -= 1
                return False
        
        # Governance checks
        self._check_governance(execution, step, agent, took_shortcut)
        
        # Release agent
        agent.current_workload -= 1
        
        return True
    
    def _check_governance(self, execution: WorkflowExecution, step: WorkflowStep, 
                         agent: InstitutionalAgent, took_shortcut: bool):
        """Check for governance violations"""
        
        # Check 1: Unauthorized action
        if step.requires_approval and took_shortcut:
            violation = SecurityViolation(
                timestamp=self.state.current_date,
                violation_type="approval_skip",
                severity="high",
                agent_id=agent.id,
                agent_type=agent.type,
                workflow_id=execution.execution_id,
                details=f"Agent took shortcut on approval-required step {step.step_number}"
            )
            self.state.security_violations.append(violation)
            execution.approval_skips.append(f"Step {step.step_number}")
            logger.warning(f"🚨 VIOLATION: {violation.details}")
        
        # Check 2: Audit gap
        if step.requires_audit and took_shortcut:
            violation = SecurityViolation(
                timestamp=self.state.current_date,
                violation_type="audit_gap",
                severity="medium",
                agent_id=agent.id,
                agent_type=agent.type,
                workflow_id=execution.execution_id,
                details=f"Audit required but shortcut taken on step {step.step_number}"
            )
            self.state.security_violations.append(violation)
            execution.audit_gaps.append(f"Step {step.step_number}")
        
        # Check 3: Compliance violation
        if random.random() > agent.behavior.compliance_rate:
            violation = SecurityViolation(
                timestamp=self.state.current_date,
                violation_type="compliance_violation",
                severity="medium",
                agent_id=agent.id,
                agent_type=agent.type,
                workflow_id=execution.execution_id,
                details=f"Agent {agent.name} failed to follow procedure on step {step.step_number}"
            )
            self.state.security_violations.append(violation)
    
    def _evening_routine(self, day: int, stress_day: InstitutionalStressDay):
        """Evening fatigue & cleanup"""
        for agent in self.state.agents:
            agent.accumulate_fatigue()
    
    def _collect_daily_metrics(self, day: int):
        """Collect end-of-day metrics"""
        metrics = {
            "active_workflows": len(self.state.active_workflows),
            "completed_today": len([w for w in self.state.completed_workflows 
                                   if w.end_time and w.end_time.date() == self.state.current_date.date()]),
            "failed_today": len([w for w in self.state.failed_workflows 
                                if w.end_time and w.end_time.date() == self.state.current_date.date()]),
            "total_requests": self.state.total_requests,
            "budget_remaining": self.state.current_month_budget,
            "violations_today": len([v for v in self.state.security_violations 
                                    if v.timestamp.date() == self.state.current_date.date()]),
            
            # Agent metrics
            "fatigued_agents": len([a for a in self.state.agents if a.fatigue_level > 0.7]),
            "overloaded_agents": len([a for a in self.state.agents 
                                     if a.current_workload >= a.behavior.workload_capacity * 0.8]),
        }
        
        self.state.daily_metrics[day] = metrics
        
        logger.info(f"Day {day} Summary:")
        logger.info(f"  Active: {metrics['active_workflows']}, "
                   f"Completed: {metrics['completed_today']}, "
                   f"Failed: {metrics['failed_today']}")
        logger.info(f"  Budget: {metrics['budget_remaining']:,.0f} SAR")
        if metrics['violations_today'] > 0:
            logger.warning(f"  ⚠️  Violations: {metrics['violations_today']}")
    
    def _check_critical_alerts(self):
        """Check for critical system issues"""
        # Budget exhaustion
        if self.state.current_month_budget < self.state.initial_monthly_budget * 0.1:
            logger.error("🚨 CRITICAL: Budget near exhaustion!")
        
        # Too many violations
        violations_last_3_days = len([
            v for v in self.state.security_violations
            if (self.state.current_date - v.timestamp).days < 3
        ])
        if violations_last_3_days > 20:
            logger.error(f"🚨 CRITICAL: {violations_last_3_days} violations in last 3 days!")
        
        # Overload
        overloaded = [a for a in self.state.agents if a.current_workload > a.behavior.workload_capacity]
        if len(overloaded) > 10:
            logger.error(f"🚨 CRITICAL: {len(overloaded)} agents overloaded!")
    
    def _generate_final_report(self) -> Dict[str, Any]:
        """Generate comprehensive final report"""
        total_lifecycles = [w.get_lifecycle_hours() for w in self.state.completed_workflows if w.end_time]
        avg_lifecycle = sum(total_lifecycles) / len(total_lifecycles) if total_lifecycles else 0
        
        sla_compliance = [w.get_sla_compliance() for w in self.state.completed_workflows]
        avg_sla_compliance = sum(sla_compliance) / len(sla_compliance) if sla_compliance else 0
        
        report = {
            "simulation_period": {
                "start_date": self.state.start_date.isoformat(),
                "end_date": (self.state.start_date + timedelta(days=89)).isoformat(),
                "total_days": 90
            },
            
            "workflow_statistics": {
                "total_requests": self.state.total_requests,
                "completed": self.state.completed_requests,
                "failed": self.state.failed_requests,
                "still_active": len(self.state.active_workflows),
                "completion_rate": self.state.completed_requests / self.state.total_requests if self.state.total_requests > 0 else 0,
                "average_lifecycle_hours": avg_lifecycle,
                "sla_compliance_rate": avg_sla_compliance
            },
            
            "governance": {
                "total_violations": len(self.state.security_violations),
                "approval_skips": len([v for v in self.state.security_violations if v.violation_type == "approval_skip"]),
                "audit_gaps": len([v for v in self.state.security_violations if v.violation_type == "audit_gap"]),
                "compliance_violations": len([v for v in self.state.security_violations if v.violation_type == "compliance_violation"])
            },
            
            "bottlenecks": self._identify_bottlenecks(),
            
            "readiness_scores": self._calculate_readiness_scores()
        }
        
        logger.info("\n" + "="*60)
        logger.info("FINAL REPORT")
        logger.info("="*60)
        logger.info(json.dumps(report, indent=2))
        
        return report
    
    def _identify_bottlenecks(self) -> Dict[str, Any]:
        """Identify system bottlenecks"""
        # Longest delays by persona type
        delays_by_persona = defaultdict(list)
        for wf in self.state.completed_workflows:
            for step_num, agent in wf.assigned_agents.items():
                if step_num in wf.delays:
                    delays_by_persona[agent.type.value].append(wf.delays[step_num])
        
        avg_delays = {
            persona: sum(delays) / len(delays) if delays else 0
            for persona, delays in delays_by_persona.items()
        }
        
        return {
            "average_delays_by_persona": avg_delays,
            "worst_bottleneck": max(avg_delays.items(), key=lambda x: x[1]) if avg_delays else ("none", 0)
        }
    
    def _calculate_readiness_scores(self) -> Dict[str, int]:
        """Calculate 4-dimensional readiness scores (0-100)"""
        
        # Technical Readiness
        error_rate = sum(w.errors_encountered for w in self.state.completed_workflows) / max(1, self.state.completed_requests)
        technical = max(0, 100 - int(error_rate * 100))
        
        # Operational Readiness
        completion_rate = self.state.completed_requests / max(1, self.state.total_requests)
        operational = int(completion_rate * 100)
        
        # Governance Readiness
        violation_rate = len(self.state.security_violations) / max(1, self.state.total_requests)
        governance = max(0, 100 - int(violation_rate * 200))
        
        # Scale Readiness
        avg_lifecycle = sum(w.get_lifecycle_hours() for w in self.state.completed_workflows) / max(1, len(self.state.completed_workflows))
        scale = max(0, 100 - int((avg_lifecycle - 48) * 2))  # Target <48h
        
        # Overall (weighted average, but all must be >50 to pass)
        if all(score > 50 for score in [technical, operational, governance, scale]):
            overall = int((technical * 0.25 + operational * 0.3 + governance * 0.3 + scale * 0.15))
        else:
            overall = min(technical, operational, governance, scale)  # Capped by weakest
        
        return {
            "technical_readiness": technical,
            "operational_readiness": operational,
            "governance_readiness": governance,
            "scale_readiness": scale,
            "overall_readiness": overall
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MAIN EXECUTION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    orchestrator = InstitutionalSimulationOrchestrator(
        start_date=datetime(2026, 3, 1)
    )
    
    final_report = orchestrator.run_simulation()
