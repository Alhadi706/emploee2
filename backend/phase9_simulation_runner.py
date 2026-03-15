"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔥 PHASE 9: 30-DAY SIMULATION RUNNER
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Executes realistic persona-based simulation over 30 virtual days.

This is NOT a demo. This is a STRESS TEST.

The goal is to break assumptions, find hidden complexity,
and identify every place where users will struggle.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncio
import asyncpg
import random
import logging
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict, Counter
import json

from phase9_persona_simulator import (
    PersonaAgent, PersonaType, PersonaActionExecutor,
    ActionResult, SimulationEvent, create_persona_agents,
    BehaviorSimulator, PERSONA_BEHAVIORS
)
from phase9_workflow_scenarios import (
    WorkflowScenario, WorkflowStep, ALL_SCENARIOS,
    WorkflowType
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SIMULATION METRICS COLLECTOR
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class SimulationMetrics:
    """Collects all metrics during 30-day simulation"""
    
    def __init__(self):
        # Event tracking
        self.all_events: List[SimulationEvent] = []
        
        # UX Friction
        self.confusion_events: List[Dict] = []
        self.timeout_events: List[Dict] = []
        self.feature_discovery_failures: List[Dict] = []
        self.unclear_next_steps: List[Dict] = []
        
        # Workflow Bottlenecks
        self.approval_delays: List[Dict] = []
        self.role_overload: Dict[PersonaType, int] = defaultdict(int)
        self.cascade_delays: List[Dict] = []
        
        # Feature Visibility
        self.discovered_features: Dict[str, int] = defaultdict(int)
        self.attempted_but_not_found: Dict[str, int] = defaultdict(int)
        self.used_features: Dict[str, int] = defaultdict(int)
        
        # Safety & Errors
        self.rbac_blocks: List[Dict] = []
        self.duplicate_attempts: List[Dict] = []
        self.partial_submissions: List[Dict] = []
 
        # Performance KPIs
        self.response_times: List[float] = []
        self.approval_cycle_times: List[float] = []
        self.citizen_satisfaction_proxy: List[int] = []  # 1-5 based on delays
        
        # Workflow completion
        self.completed_workflows: int = 0
        self.abandoned_workflows: int = 0
        self.errored_workflows: int = 0
    
    def record_event(self, event: SimulationEvent):
        """Record event and categorize"""
        self.all_events.append(event)
        
        if event.result == ActionResult.CONFUSION:
            self.confusion_events.append({
                'persona': event.persona.value,
                'action': event.action,
                'reason': event.confusion_reason,
                'timestamp': event.timestamp,
                'hesitation': event.hesitation_seconds
            })
        
        if event.result == ActionResult.TIMEOUT:
            self.timeout_events.append({
                'persona': event.persona.value,
                'action': event.action,
                'timestamp': event.timestamp,
                'wait_time': event.hesitation_seconds
            })
        
        if event.result == ActionResult.BLOCKED:
            self.rbac_blocks.append({
                'persona': event.persona.value,
                'action': event.action,
                'error': event.error_message,
                'timestamp': event.timestamp
            })
    
    def record_workflow_completion(self, scenario: WorkflowScenario, outcome: str, duration_hours: float):
        """Track workflow outcome"""
        if outcome == "completed":
            self.completed_workflows += 1
            self.approval_cycle_times.append(duration_hours)
        elif outcome == "abandoned":
            self.abandoned_workflows += 1
        elif outcome == "error":
            self.errored_workflows += 1
    
    def get_summary(self) -> Dict[str, Any]:
        """Generate metrics summary"""
        return {
            'total_events': len(self.all_events),
            'confusion_count': len(self.confusion_events),
            'timeout_count': len(self.timeout_events),
            'rbac_block_count': len(self.rbac_blocks),
            'completed_workflows': self.completed_workflows,
            'abandoned_workflows': self.abandoned_workflows,
            'avg_approval_time_hours': sum(self.approval_cycle_times) / len(self.approval_cycle_times) if self.approval_cycle_times else 0,
            'feature_discovery_rate': len(self.discovered_features) / (len(self.discovered_features) + len(self.attempted_but_not_found)) if self.discovered_features or self.attempted_but_not_found else 0
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SIMULATION ORCHESTRATOR
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class Phase9Simulator:
    """Main simulation orchestrator"""
    
    def __init__(self, db_pool: asyncpg.Pool):
        self.pool = db_pool
        self.agents = create_persona_agents()
        self.metrics = SimulationMetrics()
        self.simulation_start = datetime(2026, 3, 1, 0, 0, 0)  # March 1, 2026
        self.current_time = self.simulation_start
        self.simulation_days = 30
        
        logger.info(f"🔥 Initialized Phase 9 Simulator with {len(self.agents)} agents")
    
    async def setup_test_environment(self):
        """Prepare database with conversational users"""
        logger.info("🔧 Setting up simulation environment...")
        
        # Create conversational users for all agents
        async with self.pool.acquire() as conn:
            for agent in self.agents:
                # Check if user exists
                existing = await conn.fetchrow("""
                    SELECT id FROM conversational_core.users
                    WHERE channel = 'telegram' AND channel_user_id = $1
                """, agent.channel_user_id)
                
                if not existing:
                    # Create user
                    await conn.execute("""
                        INSERT INTO conversational_core.users (
                            channel, channel_user_id, username, first_name, last_name,
                            role, employee_id, is_active, created_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                    """, 
                    'telegram', agent.channel_user_id, agent.id, agent.name, '',
                    agent.role, agent.employee_id, True, self.current_time)
                    
                    logger.info(f"  ✓ Created user: {agent.name} ({agent.type.value})")
        
        logger.info(f"✅ Environment ready with {len(self.agents)} personas")
    
    async def simulate_workflow(self, scenario: WorkflowScenario) -> Tuple[str, float]:
        """
        Execute one workflow scenario with realistic persona behavior
        
        Returns: (outcome, duration_hours)
        """
        logger.info(f"\n{'='*60}")
        logger.info(f"🎬 Simulating: [{scenario.workflow_id}] {scenario.name}")
        logger.info(f"{'='*60}")
        
        workflow_start = self.current_time
        workflow_events = []
        
        # Find agents for this workflow
        persona_agents = {
            step.persona_type: next((a for a in self.agents if a.type == step.persona_type), None)
            for step in scenario.steps
        }
        
        # Check if all required personas available
        missing_personas = [ptype for ptype, agent in persona_agents.items() if agent is None]
        if missing_personas:
            logger.error(f"  ❌ Missing personas: {missing_personas}")
            return ("error", 0)
        
        # Execute each step
        for step_num, step in enumerate(scenario.steps, 1):
            agent = persona_agents[step.persona_type]
            executor = PersonaActionExecutor(agent, self.current_time)
            
            logger.info(f"\n  Step {step_num}/{len(scenario.steps)}: {step.step_name}")
            logger.info(f"    Persona: {step.persona_type.value}")
            logger.info(f"    Action: {step.action_type}")
            
            # Execute action based on type
            if step.action_type == "send_telegram_message":
                event = await executor.send_telegram_message(
                    message=step.action_params.get('message', ''),
                    has_location=step.action_params.get('has_location', False),
                    ui_clarity=step.ui_clarity
                )
            
            elif step.action_type == "execute_telegram_command":
                event = await executor.execute_telegram_command(
                    command=step.action_params.get('command', ''),
                    args=step.action_params.get('args', []),
                    feature_visibility=step.feature_visibility
                )
            
            elif step.action_type == "wait_for_response":
                event = await executor.wait_for_response(
                    wait_minutes=step.action_params.get('wait_minutes', 0)
                )
            
            elif step.action_type == "attempt_approval":
                event = await executor.attempt_approval(
                    proposal_id=step.action_params.get('proposal_id', 0),
                    requires_permission=step.action_params.get('required_permission', 'employee')
                )
            
            else:
                # Generic action (receive notification, etc)
                event = SimulationEvent(
                    timestamp=self.current_time,
                    persona=agent.type,
                    action=step.action_type,
                    interface="system",
                    input_data=step.action_params,
                    result=step.expected_outcome,
                    hesitation_seconds=0
                )
            
            # Log outcome
            logger.info(f"    Result: {event.result.value}")
            if event.result == ActionResult.CONFUSION:
                logger.warning(f"    ⚠️ CONFUSION: {event.confusion_reason}")
            if event.result == ActionResult.TIMEOUT:
                logger.warning(f"    ⏱️ TIMEOUT: Agent gave up")
            if event.result == ActionResult.BLOCKED:
                logger.warning(f"    🚫 BLOCKED: {event.error_message}")
            
            # Record metrics
            self.metrics.record_event(event)
            workflow_events.append(event)
            
            # Advance simulation time
            self.current_time = event.timestamp
            
            # Check if workflow should abort
            if event.result == ActionResult.TIMEOUT:
                logger.error(f"  ❌ Workflow ABANDONED (timeout)")
                duration = (self.current_time - workflow_start).total_seconds() / 3600
                self.metrics.record_workflow_completion(scenario, "abandoned", duration)
                return ("abandoned", duration)
            
            if step.confusion_risk and event.result == ActionResult.CONFUSION:
                # 50% chance of abandoning on confusion
                if random.random() < 0.5:
                    logger.error(f"  ❌ Workflow ABANDONED (confusion)")
                    duration = (self.current_time - workflow_start).total_seconds() / 3600
                    self.metrics.record_workflow_completion(scenario, "abandoned", duration)
                    return ("abandoned", duration)
        
        # Workflow completed
        duration = (self.current_time - workflow_start).total_seconds() / 3600
        logger.info(f"\n  ✅ Workflow COMPLETED in {duration:.1f} hours")
        self.metrics.record_workflow_completion(scenario, "completed", duration)
        
        return ("completed", duration)
    
    async def run_simulation(self):
        """Run full 30-day simulation"""
        logger.info("\n" + "━" * 70)
        logger.info("🔥 STARTING PHASE 9: 30-DAY SIMULATION")
        logger.info("━" * 70)
        
        # Setup
        await self.setup_test_environment()
        
        # Simulation loop
        for day in range(1, self.simulation_days + 1):
            logger.info(f"\n{'━' * 70}")
            logger.info(f"📅 DAY {day}/{self.simulation_days} - {self.current_time.strftime('%Y-%m-%d')}")
            logger.info(f"{'━' * 70}")
            
            # Run random scenarios throughout day
            scenarios_today = random.sample(ALL_SCENARIOS, min(3, len(ALL_SCENARIOS)))
            
            for scenario in scenarios_today:
                outcome, duration = await self.simulate_workflow(scenario)
                
                # Advance time by duration + random delay
                self.current_time += timedelta(hours=duration + random.uniform(1, 4))
            
            # End of day - advance to next morning
            next_day = self.current_time.replace(hour=8, minute=0, second=0) + timedelta(days=1)
            self.current_time = next_day
            
            # Daily summary
            summary = self.metrics.get_summary()
            logger.info(f"\n📊 Day {day} Summary:")
            logger.info(f"  Total Events: {summary['total_events']}")
            logger.info(f"  Confusions: {summary['confusion_count']}")
            logger.info(f"  Timeouts: {summary['timeout_count']}")
            logger.info(f"  Completed Workflows: {summary['completed_workflows']}")
            logger.info(f"  Abandoned Workflows: {summary['abandoned_workflows']}")
        
        logger.info("\n" + "━" * 70)
        logger.info("✅ SIMULATION COMPLETE")
        logger.info("━" * 70)
        
        return self.metrics
    
    async def generate_reports(self):
        """Generate all required reports"""
        logger.info("\n🔧 Generating reports...")
        
        from phase9_report_generator import ReportGenerator
        generator = ReportGenerator(self.metrics, self.agents)
        
        await generator.generate_ux_friction_report()
        await generator.generate_workflow_bottlenecks_report()
        await generator.generate_feature_visibility_matrix()
        await generator.generate_kpi_dashboard()
        await generator.generate_ux_redesign_recommendations()
        
        logger.info("✅ All reports generated")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MAIN ENTRY POINT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def main():
    """Run Phase 9 simulation"""
    print("\n" + "🔥" * 35)
    print("  PHASE 9: SIMULATED REALITY PILOT")
    print("  30-Day Agent-Based Stress Test")
    print("🔥" * 35 + "\n")
    
    # Connect to database
    pool = await asyncpg.create_pool(
        host='localhost',
        database='digital_employees',
        user='admin',
        password='',  # Add your password
        min_size=2,
        max_size=10
    )
    
    try:
        # Run simulation
        simulator = Phase9Simulator(pool)
        metrics = await simulator.run_simulation()
        
        # Generate reports
        await simulator.generate_reports()
        
        # Print final summary
        print("\n" + "━" * 70)
        print("📊 FINAL SIMULATION METRICS")
        print("━" * 70)
        
        summary = metrics.get_summary()
        for key, value in summary.items():
            print(f"  {key:30} {value}")
        
        print("\n✅ Phase 9 simulation complete!")
        print("📄 Check generated reports for detailed findings.")
        
    finally:
        await pool.close()


if __name__ == "__main__":
    asyncio.run(main())
