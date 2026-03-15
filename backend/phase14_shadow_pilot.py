"""
PHASE 14: SHADOW PILOT EXECUTION ENGINE

30-day shadow-mode pilot with simulated human agents.
NO real financial or irreversible actions.

Purpose:
- Test system with realistic human behaviors
- Identify unused/confusing/ignored features
- Detect friction points before real pilot
- Validate workflow completion rates

Simulated Users:
1. Khalid (System Admin) - Tech-savvy, thorough
2. Fahad (Department Manager) - Busy, approval-focused
3. Sara (Section Manager) - Detail-oriented, delegation
4. Noura (Office Coordinator) - High-volume, speed-focused
5. Fatima (Finance Officer) - Risk-averse, verification
6. Ahmed (Senior Technician) - Experienced, mobile-first
7. Mohammed (Technician) - Less experienced, cautious
8. Abdullah (Technician) - Fast but sometimes careless

Date: February 27, 2026
Duration: 30 days (shadow simulation)
"""

import random
import json
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Any
from dataclasses import dataclass, field
from collections import defaultdict
import numpy as np

# ============================================
# AGENT PERSONALITY PROFILES
# ============================================

@dataclass
class AgentProfile:
    """Simulated user agent with realistic behaviors"""
    name: str
    role: str
    telegram_id: str
    
    # Behavioral traits (0.0 - 1.0)
    tech_comfort: float = 0.5          # How comfortable with technology
    speed_priority: float = 0.5        # Speed vs accuracy preference
    detail_orientation: float = 0.5    # Attention to detail
    risk_aversion: float = 0.5         # Willingness to try new features
    mobile_preference: float = 0.5     # Prefer mobile vs desktop
    
    # Behavioral patterns
    bypass_probability: float = 0.1    # Probability of bypassing system
    error_rate: float = 0.05          # Probability of making mistakes
    hesitation_features: List[str] = field(default_factory=list)  # Features they avoid
    preferred_features: List[str] = field(default_factory=list)   # Features they use often
    
    # Activity patterns
    daily_login_probability: float = 0.9
    peak_hours: List[int] = field(default_factory=lambda: [9, 10, 11, 14, 15])
    avg_session_duration: int = 30  # minutes


# Simulated pilot team (8 users)
PILOT_AGENTS = {
    "khalid": AgentProfile(
        name="Khalid Al-Shehri",
        role="System Admin",
        telegram_id="@khalid_admin",
        tech_comfort=0.95,
        speed_priority=0.6,
        detail_orientation=0.9,
        risk_aversion=0.2,
        mobile_preference=0.4,
        bypass_probability=0.05,
        error_rate=0.02,
        hesitation_features=[],  # Comfortable with all features
        preferred_features=["advanced_search", "bulk_operations", "system_monitoring", "user_management"],
        daily_login_probability=0.99,
        avg_session_duration=120
    ),
    
    "fahad": AgentProfile(
        name="Fahad Al-Mutairi",
        role="Department Manager",
        telegram_id="@fahad_manager",
        tech_comfort=0.6,
        speed_priority=0.8,  # Very busy, wants speed
        detail_orientation=0.7,
        risk_aversion=0.5,
        mobile_preference=0.7,  # Often on mobile
        bypass_probability=0.15,  # May use WhatsApp if faster
        error_rate=0.08,
        hesitation_features=["complex_filters", "advanced_reports", "bulk_edit"],  # Too complex
        preferred_features=["quick_approve", "dashboard", "notifications", "batch_approve"],
        daily_login_probability=0.85,
        peak_hours=[9, 10, 16, 17],  # Early morning, late afternoon
        avg_session_duration=15  # Short bursts
    ),
    
    "sara": AgentProfile(
        name="Sara Al-Dosari",
        role="Section Manager",
        telegram_id="@sara_section",
        tech_comfort=0.75,
        speed_priority=0.5,
        detail_orientation=0.85,  # Very detail-oriented
        risk_aversion=0.4,
        mobile_preference=0.6,
        bypass_probability=0.08,
        error_rate=0.04,
        hesitation_features=["shortcuts", "quick_actions"],  # Prefers full forms
        preferred_features=["task_assignment", "team_monitoring", "detailed_reports", "notes"],
        daily_login_probability=0.95,
        avg_session_duration=60
    ),
    
    "noura": AgentProfile(
        name="Noura Al-Qahtani",
        role="Office Coordinator",
        telegram_id="@noura_coord",
        tech_comfort=0.7,
        speed_priority=0.9,  # High volume, needs speed
        detail_orientation=0.6,
        risk_aversion=0.3,
        mobile_preference=0.5,
        bypass_probability=0.12,
        error_rate=0.10,  # Speed over accuracy
        hesitation_features=["advanced_fields", "optional_fields", "file_attachments"],
        preferred_features=["quick_create", "templates", "copy_previous", "status_check"],
        daily_login_probability=0.98,
        peak_hours=[9, 10, 11, 13, 14],  # Morning and early afternoon
        avg_session_duration=45
    ),
    
    "fatima": AgentProfile(
        name="Fatima Al-Ghamdi",
        role="Finance Officer",
        telegram_id="@fatima_finance",
        tech_comfort=0.5,
        speed_priority=0.3,  # Accuracy over speed
        detail_orientation=0.95,  # Extremely careful
        risk_aversion=0.8,  # Very risk-averse
        mobile_preference=0.3,  # Prefers desktop
        bypass_probability=0.20,  # May verify in Excel
        error_rate=0.03,
        hesitation_features=["quick_approve", "batch_operations", "auto_calculate"],  # Doesn't trust automation
        preferred_features=["manual_verification", "audit_trail", "detailed_view", "export_excel"],
        daily_login_probability=0.90,
        peak_hours=[10, 11, 14, 15],
        avg_session_duration=90
    ),
    
    "ahmed": AgentProfile(
        name="Ahmed",
        role="Senior Technician",
        telegram_id="@ahmed_tech",
        tech_comfort=0.8,  # Experienced with mobile
        speed_priority=0.7,
        detail_orientation=0.75,
        risk_aversion=0.3,
        mobile_preference=0.95,  # Almost always mobile
        bypass_probability=0.10,
        error_rate=0.05,
        hesitation_features=["desktop_features", "complex_forms"],
        preferred_features=["mobile_report", "photo_upload", "voice_notes", "quick_status"],
        daily_login_probability=0.92,
        peak_hours=[8, 9, 13, 14, 15],  # Field hours
        avg_session_duration=20
    ),
    
    "mohammed": AgentProfile(
        name="Mohammed",
        role="Technician",
        telegram_id="@mohammed_tech",
        tech_comfort=0.4,  # Less comfortable
        speed_priority=0.5,
        detail_orientation=0.6,
        risk_aversion=0.7,  # Cautious
        mobile_preference=0.85,
        bypass_probability=0.25,  # May use paper if confused
        error_rate=0.15,
        hesitation_features=["optional_fields", "advanced_features", "attachments", "location_sharing"],
        preferred_features=["simple_forms", "help_tooltips", "examples"],
        daily_login_probability=0.85,
        avg_session_duration=25
    ),
    
    "abdullah": AgentProfile(
        name="Abdullah",
        role="Technician",
        telegram_id="@abdullah_tech",
        tech_comfort=0.65,
        speed_priority=0.85,  # Fast but sometimes careless
        detail_orientation=0.5,  # Lower attention to detail
        risk_aversion=0.4,
        mobile_preference=0.9,
        bypass_probability=0.18,
        error_rate=0.20,  # Highest error rate
        hesitation_features=["verification_steps", "double_checks"],  # Skips validation
        preferred_features=["quick_submit", "skip_optional", "auto_fill"],
        daily_login_probability=0.88,
        avg_session_duration=18
    )
}


# ============================================
# WORKFLOW SIMULATIONS
# ============================================

@dataclass
class WorkflowStep:
    """Single step in a workflow"""
    step_name: str
    agent_role: str
    required_features: List[str]
    optional_features: List[str]
    expected_duration: int  # minutes
    complexity: float  # 0.0 - 1.0
    
    
@dataclass
class WorkflowExecution:
    """Results of executing a workflow"""
    workflow_name: str
    start_time: datetime
    end_time: datetime
    
    # Completion status
    completed: bool
    manual_override: bool
    bypassed: bool
    
    # Feature usage
    features_used: List[str]
    features_skipped: List[str]
    features_misunderstood: List[str]
    
    # Friction points
    friction_points: List[Dict[str, Any]]
    errors_encountered: List[Dict[str, Any]]
    
    # Agent actions
    agent_actions: List[Dict[str, Any]]


# Standard municipal workflows
WORKFLOWS = {
    "maintenance_request": [
        WorkflowStep(
            step_name="Create Request",
            agent_role="Office Coordinator",
            required_features=["request_form", "location_field", "issue_type", "priority"],
            optional_features=["photo_upload", "citizen_contact", "notes", "tags"],
            expected_duration=5,
            complexity=0.3
        ),
        WorkflowStep(
            step_name="Manager Approval",
            agent_role="Department Manager",
            required_features=["approval_interface", "review_details"],
            optional_features=["batch_approve", "request_info", "reassign", "budget_check"],
            expected_duration=2,
            complexity=0.4
        ),
        WorkflowStep(
            step_name="Technician Assignment",
            agent_role="Section Manager",
            required_features=["assign_task", "technician_list"],
            optional_features=["workload_view", "skill_match", "location_proximity", "auto_assign"],
            expected_duration=3,
            complexity=0.5
        ),
        WorkflowStep(
            step_name="Field Work",
            agent_role="Technician",
            required_features=["accept_task", "navigation", "work_report"],
            optional_features=["photo_before_after", "time_tracking", "material_used", "notes"],
            expected_duration=120,
            complexity=0.6
        ),
        WorkflowStep(
            step_name="Report Submission",
            agent_role="Technician",
            required_features=["report_form", "status", "time_spent", "photos"],
            optional_features=["materials", "issues_found", "followup_needed", "quality_check"],
            expected_duration=10,
            complexity=0.5
        )
    ],
    
    "finance_approval": [
        WorkflowStep(
            step_name="Budget Request",
            agent_role="Department Manager",
            required_features=["budget_form", "amount", "justification"],
            optional_features=["attachments", "breakdown", "quotes"],
            expected_duration=15,
            complexity=0.6
        ),
        WorkflowStep(
            step_name="Finance Review",
            agent_role="Finance Officer",
            required_features=["review_interface", "budget_available", "approval_decision"],
            optional_features=["request_clarification", "partial_approve", "conditional_approve", "excel_export"],
            expected_duration=30,
            complexity=0.7
        )
    ],
    
    "correspondence": [
        WorkflowStep(
            step_name="Draft Letter",
            agent_role="Office Coordinator",
            required_features=["letter_form", "recipient", "subject", "body"],
            optional_features=["templates", "attachments", "cc_fields", "priority"],
            expected_duration=20,
            complexity=0.5
        ),
        WorkflowStep(
            step_name="Manager Review",
            agent_role="Department Manager",
            required_features=["review_interface", "edit", "approve"],
            optional_features=["suggest_changes", "return_for_revision", "delegate"],
            expected_duration=10,
            complexity=0.4
        )
    ],
    
    "inventory_movement": [
        WorkflowStep(
            step_name="Request Materials",
            agent_role="Technician",
            required_features=["material_request", "item_selection", "quantity"],
            optional_features=["job_reference", "urgency", "alternative_items"],
            expected_duration=8,
            complexity=0.4
        ),
        WorkflowStep(
            step_name="Inventory Check",
            agent_role="System Admin",
            required_features=["inventory_view", "availability_check"],
            optional_features=["reorder_alert", "alternative_suggest", "cost_view"],
            expected_duration=5,
            complexity=0.5
        ),
        WorkflowStep(
            step_name="Issue Materials",
            agent_role="System Admin",
            required_features=["issue_form", "update_inventory"],
            optional_features=["barcode_scan", "batch_issue", "notes"],
            expected_duration=10,
            complexity=0.5
        )
    ]
}


# ============================================
# SHADOW PILOT EXECUTION ENGINE
# ============================================

class ShadowPilotEngine:
    """Simulates 30-day pilot with realistic agent behaviors"""
    
    def __init__(self, start_date: str = "2026-02-27"):
        self.start_date = datetime.strptime(start_date, "%Y-%m-%d")
        self.current_date = self.start_date
        self.end_date = self.start_date + timedelta(days=30)
        
        self.agents = PILOT_AGENTS
        self.workflows = WORKFLOWS
        
        # Tracking
        self.executions: List[WorkflowExecution] = []
        self.feature_usage: Dict[str, int] = defaultdict(int)
        self.feature_skipped: Dict[str, int] = defaultdict(int)
        self.feature_misunderstood: Dict[str, int] = defaultdict(int)
        self.friction_log: List[Dict] = []
        self.bypass_log: List[Dict] = []
        
        # Daily activity
        self.daily_stats: Dict[str, Dict] = {}
        
        print(f"🚀 Shadow Pilot Engine Initialized")
        print(f"📅 Duration: {self.start_date.date()} to {self.end_date.date()} (30 days)")
        print(f"👥 Agents: {len(self.agents)}")
        print(f"📋 Workflow types: {len(self.workflows)}")
    
    
    def simulate_agent_decision(self, agent: AgentProfile, feature: str, 
                               required: bool) -> Tuple[bool, str]:
        """
        Simulate whether agent uses a feature
        
        Returns: (use_feature, reason)
        """
        # Required features: must use (but may struggle)
        if required:
            if feature in agent.hesitation_features:
                # Use but with friction
                if random.random() < 0.3:  # 30% chance of friction
                    return (True, "used_with_friction")
                return (True, "used_required")
            return (True, "used_required")
        
        # Optional features
        else:
            # Skip if in hesitation list
            if feature in agent.hesitation_features:
                if random.random() < 0.8:  # 80% skip if hesitant
                    return (False, "hesitation")
            
            # Use if in preferred list
            if feature in agent.preferred_features:
                if random.random() < 0.9:  # 90% use if preferred
                    return (True, "preferred")
            
            # Random based on risk aversion
            if random.random() < (1 - agent.risk_aversion):
                return (True, "explored")
            else:
                return (False, "ignored_optional")
    
    
    def simulate_workflow_execution(self, workflow_name: str, day: int) -> WorkflowExecution:
        """Simulate single workflow execution"""
        
        workflow_steps = self.workflows[workflow_name]
        execution = WorkflowExecution(
            workflow_name=workflow_name,
            start_time=self.current_date + timedelta(hours=random.choice([9, 10, 11, 14, 15])),
            end_time=None,
            completed=True,
            manual_override=False,
            bypassed=False,
            features_used=[],
            features_skipped=[],
            features_misunderstood=[],
            friction_points=[],
            errors_encountered=[],
            agent_actions=[]
        )
        
        total_duration = 0
        
        for step_idx, step in enumerate(workflow_steps):
            # Find agent for this role
            agent = None
            for agent_key, agent_profile in self.agents.items():
                if agent_profile.role == step.agent_role:
                    agent = agent_profile
                    break
            
            if not agent:
                execution.completed = False
                execution.errors_encountered.append({
                    "step": step.step_name,
                    "error": f"No agent found for role {step.agent_role}"
                })
                continue
            
            # Check if agent is active today
            if random.random() > agent.daily_login_probability:
                execution.completed = False
                execution.bypassed = True
                self.bypass_log.append({
                    "date": self.current_date.date().isoformat(),
                    "workflow": workflow_name,
                    "step": step.step_name,
                    "agent": agent.name,
                    "reason": "agent_not_logged_in"
                })
                break
            
            # Check bypass probability
            if random.random() < agent.bypass_probability:
                execution.bypassed = True
                self.bypass_log.append({
                    "date": self.current_date.date().isoformat(),
                    "workflow": workflow_name,
                    "step": step.step_name,
                    "agent": agent.name,
                    "reason": "agent_chose_alternative_process"
                })
                execution.completed = False
                break
            
            # Process required features
            for feature in step.required_features:
                used, reason = self.simulate_agent_decision(agent, feature, required=True)
                
                if used:
                    self.feature_usage[feature] += 1
                    execution.features_used.append(feature)
                    
                    if reason == "used_with_friction":
                        # Log friction
                        friction = {
                            "date": self.current_date.date().isoformat(),
                            "workflow": workflow_name,
                            "step": step.step_name,
                            "agent": agent.name,
                            "feature": feature,
                            "type": "confusion",
                            "description": f"{agent.name} struggled with {feature}"
                        }
                        execution.friction_points.append(friction)
                        self.friction_log.append(friction)
                        
                        # Extra time for friction
                        total_duration += random.randint(2, 5)
                else:
                    # Required but not used = error or manual override
                    execution.manual_override = True
                    execution.errors_encountered.append({
                        "step": step.step_name,
                        "feature": feature,
                        "error": f"Required feature not used by {agent.name}"
                    })
            
            # Process optional features
            for feature in step.optional_features:
                used, reason = self.simulate_agent_decision(agent, feature, required=False)
                
                if used:
                    self.feature_usage[feature] += 1
                    execution.features_used.append(feature)
                else:
                    self.feature_skipped[feature] += 1
                    execution.features_skipped.append(feature)
                    
                    if reason == "hesitation":
                        # Avoided due to hesitation
                        friction = {
                            "date": self.current_date.date().isoformat(),
                            "workflow": workflow_name,
                            "step": step.step_name,
                            "agent": agent.name,
                            "feature": feature,
                            "type": "avoidance",
                            "description": f"{agent.name} avoided optional feature {feature}"
                        }
                        self.friction_log.append(friction)
            
            # Simulate errors based on agent error rate
            if random.random() < agent.error_rate:
                error = {
                    "step": step.step_name,
                    "agent": agent.name,
                    "error_type": random.choice(["wrong_data", "missing_field", "validation_error"]),
                    "description": f"{agent.name} made input error"
                }
                execution.errors_encountered.append(error)
                
                # Some errors cause manual override
                if random.random() < 0.3:
                    execution.manual_override = True
            
            # Step duration
            duration_variance = step.complexity * agent.detail_orientation
            actual_duration = step.expected_duration * (1 + random.uniform(-0.3, 0.5) * duration_variance)
            total_duration += actual_duration
            
            # Log agent action
            execution.agent_actions.append({
                "step": step.step_name,
                "agent": agent.name,
                "duration": round(actual_duration, 1),
                "features_used": len([f for f in step.required_features + step.optional_features 
                                     if f in execution.features_used])
            })
        
        execution.end_time = execution.start_time + timedelta(minutes=int(total_duration))
        
        return execution
    
    
    def simulate_day(self, day: int):
        """Simulate one day of pilot activities"""
        
        self.current_date = self.start_date + timedelta(days=day-1)
        
        # Determine daily workflow volume (realistic variation)
        base_volume = {
            "maintenance_request": 7,
            "finance_approval": 2,
            "correspondence": 3,
            "inventory_movement": 4
        }
        
        # Day-of-week variation
        if self.current_date.weekday() in [4, 5]:  # Friday, Saturday (Saudi weekend)
            volume_multiplier = 0.3
        elif self.current_date.weekday() == 0:  # Sunday (start of week)
            volume_multiplier = 1.2
        else:
            volume_multiplier = 1.0
        
        daily_executions = []
        
        for workflow_name, base_count in base_volume.items():
            count = int(base_count * volume_multiplier * random.uniform(0.8, 1.2))
            
            for _ in range(count):
                execution = self.simulate_workflow_execution(workflow_name, day)
                self.executions.append(execution)
                daily_executions.append(execution)
        
        # Daily stats
        completed = sum(1 for e in daily_executions if e.completed and not e.manual_override)
        manual_override = sum(1 for e in daily_executions if e.manual_override)
        bypassed = sum(1 for e in daily_executions if e.bypassed)
        
        self.daily_stats[self.current_date.date().isoformat()] = {
            "total_workflows": len(daily_executions),
            "completed": completed,
            "manual_override": manual_override,
            "bypassed": bypassed,
            "completion_rate": completed / len(daily_executions) if daily_executions else 0,
            "bypass_rate": bypassed / len(daily_executions) if daily_executions else 0
        }
    
    
    def run_30_days(self):
        """Execute full 30-day shadow pilot"""
        
        print("\n" + "="*60)
        print("🎬 STARTING 30-DAY SHADOW PILOT SIMULATION")
        print("="*60)
        
        for day in range(1, 31):
            self.simulate_day(day)
            
            if day % 5 == 0:
                print(f"✅ Day {day}/30 complete")
        
        print("\n" + "="*60)
        print("🎉 30-DAY SHADOW PILOT COMPLETE")
        print("="*60)
        
        self.print_summary()
    
    
    def print_summary(self):
        """Print high-level summary"""
        
        total_workflows = len(self.executions)
        completed = sum(1 for e in self.executions if e.completed and not e.manual_override)
        manual_override = sum(1 for e in self.executions if e.manual_override)
        bypassed = sum(1 for e in self.executions if e.bypassed)
        
        completion_rate = completed / total_workflows if total_workflows else 0
        bypass_rate = bypassed / total_workflows if total_workflows else 0
        
        print(f"\n📊 SHADOW PILOT SUMMARY")
        print(f"  Total workflows: {total_workflows}")
        print(f"  ✅ Completed: {completed} ({completion_rate*100:.1f}%)")
        print(f"  ⚙️ Manual override: {manual_override}")
        print(f"  🚫 Bypassed: {bypassed} ({bypass_rate*100:.1f}%)")
        print(f"\n🎯 SUCCESS CRITERIA:")
        print(f"  Completion rate: {completion_rate*100:.1f}% (Target: ≥70%) {'✅' if completion_rate >= 0.70 else '❌'}")
        print(f"  Bypass rate: {bypass_rate*100:.1f}% (Target: ≤20%) {'✅' if bypass_rate <= 0.20 else '❌'}")
        except_errors = sum(len(e.errors_encountered) for e in self.executions)
        critical_errors = sum(1 for e in self.executions if any("critical" in str(err).lower() for err in e.errors_encountered))
        print(f"  Critical errors: {critical_errors} (Target: 0) {'✅' if critical_errors == 0 else '❌'}")
    
    
    def generate_weekly_report(self, week: int) -> Dict:
        """Generate report for specific week"""
        
        week_start = self.start_date + timedelta(days=(week-1)*7)
        week_end = week_start + timedelta(days=7)
        
        week_executions = [e for e in self.executions 
                          if week_start <= e.start_time < week_end]
        
        if not week_executions:
            return {"week": week, "error": "No data"}
        
        completed = sum(1 for e in week_executions if e.completed and not e.manual_override)
        manual = sum(1 for e in week_executions if e.manual_override)
        bypassed = sum(1 for e in week_executions if e.bypassed)
        
        report = {
            "week": week,
            "period": f"{week_start.date()} to {week_end.date()}",
            "summary": {
                "total_workflows": len(week_executions),
                "completed": completed,
                "manual_override": manual,
                "bypassed": bypassed,
                "completion_rate": completed / len(week_executions),
                "bypass_rate": bypassed / len(week_executions)
            },
            "by_workflow_type": {},
            "by_agent": {},
            "friction_points": [],
            "top_bypassed_features": []
        }
        
        # By workflow type
        for workflow_name in self.workflows.keys():
            wf_execs = [e for e in week_executions if e.workflow_name == workflow_name]
            if wf_execs:
                report["by_workflow_type"][workflow_name] = {
                    "count": len(wf_execs),
                    "completed": sum(1 for e in wf_execs if e.completed),
                    "bypassed": sum(1 for e in wf_execs if e.bypassed)
                }
        
        # By agent
        for agent_key, agent in self.agents.items():
            agent_actions = []
            for exec in week_executions:
                agent_actions.extend([a for a in exec.agent_actions if a["agent"] == agent.name])
            
            if agent_actions:
                report["by_agent"][agent.name] = {
                    "role": agent.role,
                    "actions": len(agent_actions),
                    "avg_duration": np.mean([a["duration"] for a in agent_actions])
                }
        
        # Friction points
        week_friction = [f for f in self.friction_log 
                        if week_start.date().isoformat() <= f["date"] < week_end.date().isoformat()]
        
        friction_by_feature = defaultdict(int)
        for f in week_friction:
            friction_by_feature[f["feature"]] += 1
        
        report["friction_points"] = sorted(
            [{"feature": k, "count": v} for k, v in friction_by_feature.items()],
            key=lambda x: x["count"],
            reverse=True
        )[:10]
        
        return report
    
    
    def generate_feature_heatmap(self) -> Dict:
        """Generate feature usage heatmap"""
        
        all_features = set()
        for workflow_steps in self.workflows.values():
            for step in workflow_steps:
                all_features.update(step.required_features)
                all_features.update(step.optional_features)
        
        heatmap = {}
        
        for feature in sorted(all_features):
            used_count = self.feature_usage.get(feature, 0)
            skipped_count = self.feature_skipped.get(feature, 0)
            total_opportunities = used_count + skipped_count
            
            if total_opportunities == 0:
                status = "never_offered"
            elif used_count == 0:
                status = "unused"
            elif used_count / total_opportunities >= 0.8:
                status = "heavy_use"
            elif used_count / total_opportunities >= 0.5:
                status = "moderate_use"
            else:
                status = "low_use"
            
            heatmap[feature] = {
                "used": used_count,
                "skipped": skipped_count,
                "usage_rate": used_count / total_opportunities if total_opportunities > 0 else 0,
                "status": status
            }
        
        return heatmap
    
    
    def generate_readiness_summary(self) -> Dict:
        """Final readiness assessment with recommendations"""
        
        total_workflows = len(self.executions)
        completed = sum(1 for e in self.executions if e.completed and not e.manual_override)
        bypassed = sum(1 for e in self.executions if e.bypassed)
        
        completion_rate = completed / total_workflows if total_workflows else 0
        bypass_rate = bypassed / total_workflows if total_workflows else 0
        
        # Feature categorization
        heatmap = self.generate_feature_heatmap()
        
        keep = []
        simplify = []
        remove = []
        defer = []
        
        for feature, stats in heatmap.items():
            usage_rate = stats["usage_rate"]
            
            # Check if feature caused friction
            friction_count = sum(1 for f in self.friction_log if f["feature"] == feature)
            friction_rate = friction_count / stats["used"] if stats["used"] > 0 else 0
            
            if usage_rate >= 0.7 and friction_rate < 0.2:
                keep.append({"feature": feature, "usage": usage_rate, "reason": "High usage, low friction"})
            elif usage_rate >= 0.5 and friction_rate >= 0.3:
                simplify.append({"feature": feature, "usage": usage_rate, "friction": friction_rate, 
                               "reason": "Used but causes friction"})
            elif usage_rate < 0.2 and friction_rate < 0.1:
                remove.append({"feature": feature, "usage": usage_rate, "reason": "Rarely used, not needed"})
            elif 0.2 <= usage_rate < 0.5:
                defer.append({"feature": feature, "usage": usage_rate, 
                            "reason": "Moderate use, revisit post-pilot"})
            else:
                simplify.append({"feature": feature, "usage": usage_rate, "friction": friction_rate,
                               "reason": "Unclear pattern, needs review"})
        
        # Overall readiness
        criteria_met = 0
        if completion_rate >= 0.70:
            criteria_met += 1
        if bypass_rate <= 0.20:
            criteria_met += 1
        
        critical_errors = sum(1 for e in self.executions 
                            if any("critical" in str(err).lower() for err in e.errors_encountered))
        if critical_errors == 0:
            criteria_met += 1
        
        readiness = "READY" if criteria_met == 3 else "NOT READY"
        
        return {
            "readiness": readiness,
            "criteria": {
                "completion_rate": {
                    "actual": completion_rate,
                    "target": 0.70,
                    "met": completion_rate >= 0.70
                },
                "bypass_rate": {
                    "actual": bypass_rate,
                    "target": 0.20,
                    "met": bypass_rate <= 0.20
                },
                "critical_errors": {
                    "actual": critical_errors,
                    "target": 0,
                    "met": critical_errors == 0
                }
            },
            "feature_recommendations": {
                "keep": sorted(keep, key=lambda x: x["usage"], reverse=True),
                "simplify": sorted(simplify, key=lambda x: x.get("friction", 0), reverse=True),
                "remove": sorted(remove, key=lambda x: x["usage"]),
                "defer": sorted(defer, key=lambda x: x["usage"])
            },
            "top_friction_points": sorted(
                [{"feature": f["feature"], "count": sum(1 for x in self.friction_log if x["feature"] == f["feature"])}
                 for f in self.friction_log],
                key=lambda x: x["count"],
                reverse=True
            )[:10],
            "agent_struggles": self._identify_struggling_agents()
        }
    
    
    def _identify_struggling_agents(self) -> List[Dict]:
        """Identify agents with high bypass/error rates"""
        
        agent_stats = {}
        
        for agent_key, agent in self.agents.items():
            agent_bypasses = sum(1 for b in self.bypass_log if b["agent"] == agent.name)
            agent_actions = sum(1 for e in self.executions 
                              for a in e.agent_actions if a["agent"] == agent.name)
            
            if agent_actions > 0:
                bypass_rate = agent_bypasses / agent_actions
                
                if bypass_rate > 0.25:
                    agent_stats[agent.name] = {
                        "role": agent.role,
                        "actions": agent_actions,
                        "bypasses": agent_bypasses,
                        "bypass_rate": bypass_rate,
                        "concern": "high_bypass"
                    }
        
        return sorted(agent_stats.values(), key=lambda x: x["bypass_rate"], reverse=True)
    
    
    def export_results(self, filename: str = "phase14_shadow_pilot_results.json"):
        """Export all results to JSON"""
        
        results = {
            "metadata": {
                "start_date": self.start_date.date().isoformat(),
                "end_date": self.end_date.date().isoformat(),
                "total_days": 30,
                "agents": len(self.agents)
            },
            "summary": {
                "total_workflows": len(self.executions),
                "completed": sum(1 for e in self.executions if e.completed and not e.manual_override),
                "bypassed": sum(1 for e in self.executions if e.bypassed),
                "manual_override": sum(1 for e in self.executions if e.manual_override)
            },
            "weekly_reports": {
                f"week_{w}": self.generate_weekly_report(w) for w in range(1, 5)
            },
            "feature_heatmap": self.generate_feature_heatmap(),
            "friction_log": self.friction_log,
            "bypass_log": self.bypass_log,
            "readiness_summary": self.generate_readiness_summary()
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        print(f"\n💾 Results exported to: {filename}")
        
        return results


# ============================================
# MAIN EXECUTION
# ============================================

if __name__ == "__main__":
    print("\n" + "="*70)
    print("  PHASE 14: SHADOW PILOT EXECUTION ENGINE")
    print("  30-Day Shadow Mode Pilot with Simulated Agents")
    print("="*70)
    
    # Initialize and run
    engine = ShadowPilotEngine(start_date="2026-02-27")
    engine.run_30_days()
    
    # Generate all reports
    print("\n📄 Generating comprehensive reports...")
    results = engine.export_results()
    
    print("\n" + "="*70)
    print("  SHADOW PILOT COMPLETE")
    print("="*70)
    
    # Print readiness summary
    readiness = results["readiness_summary"]
    print(f"\n🎯 FINAL READINESS: {readiness['readiness']}")
    print(f"\n✅ Criteria Met:")
    for criterion, data in readiness["criteria"].items():
        status = "✅" if data["met"] else "❌"
        print(f"  {status} {criterion}: {data['actual']:.1%} (target: {data['target']:.1%})")
    
    print(f"\n📊 Feature Recommendations:")
    print(f"  KEEP: {len(readiness['feature_recommendations']['keep'])} features")
    print(f"  SIMPLIFY: {len(readiness['feature_recommendations']['simplify'])} features")
    print(f"  REMOVE: {len(readiness['feature_recommendations']['remove'])} features")
    print(f"  DEFER: {len(readiness['feature_recommendations']['defer'])} features")
