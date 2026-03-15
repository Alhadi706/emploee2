"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔍 PHASE 11: BOTTLENECK DETECTION & PERFORMANCE ANALYSIS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Identifies system bottlenecks, delays, and performance issues

Analyzes:
- Request lifecycle times
- Approval delay distributions
- Role overload patterns
- Domain bottlenecks
- Time-of-day patterns
- Generates heatmaps & visualizations
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from collections import defaultdict, Counter
import statistics

from phase11_institutional_personas import PersonaType, DomainType

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# BOTTLENECK TYPES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@dataclass
class Bottleneck:
    """Identified system bottleneck"""
    severity: str  # "critical", "high", "medium", "low"
    category: str  # "role_overload", "approval_delay", "resource_shortage", etc.
    location: str  # Where: persona type, domain, workflow step
    
    # Metrics
    average_delay_hours: float
    p95_delay_hours: float
    p99_delay_hours: float
    affected_workflows: int
    
    # Impact
    estimated_requests_blocked: int
    estimated_time_wasted_hours: float
    
    # Description
    description: str
    recommendation: str


@dataclass
class WorkflowMetrics:
    """Performance metrics for workflow execution"""
    workflow_id: str
    workflow_type: str
    
    # Timing
    start_time: datetime
    end_time: Optional[datetime]
    total_lifecycle_hours: float
    
    # Step metrics
    step_times: Dict[int, float] = field(default_factory=dict)  # step_num -> hours
    step_delays: Dict[int, float] = field(default_factory=dict)  # step_num -> hours over SLA
    step_agents: Dict[int, str] = field(default_factory=dict)  # step_num -> agent_type
    
    # Quality
    errors: int = 0
    retries: int = 0
    shortcuts: int = 0
    
    # Status
    completed: bool = False
    failed: bool = False
    failure_reason: Optional[str] = None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# BOTTLENECK DETECTOR
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class BottleneckDetector:
    """Analyzes workflow executions to identify bottlenecks"""
    
    def __init__(self):
        self.workflow_metrics: List[WorkflowMetrics] = []
        self.bottlenecks: List[Bottleneck] = []
        
        logger.info("Bottleneck Detector initialized")
    
    def add_workflow_metrics(self, metrics: WorkflowMetrics):
        """Add workflow execution metrics"""
        self.workflow_metrics.append(metrics)
    
    def analyze(self) -> List[Bottleneck]:
        """Run complete bottleneck analysis"""
        logger.info("Starting bottleneck analysis...")
        
        self.bottlenecks = []
        
        # Analysis 1: Role overload analysis
        self._analyze_role_delays()
        
        # Analysis 2: Approval bottlenecks
        self._analyze_approval_delays()
        
        # Analysis 3: Domain bottlenecks
        self._analyze_domain_performance()
        
        # Analysis 4: Failure analysis
        self._analyze_failures()
        
        # Analysis 5: SLA compliance by step type
        self._analyze_sla_compliance()
        
        logger.info(f"Detected {len(self.bottlenecks)} bottlenecks")
        
        # Sort by severity
        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        self.bottlenecks.sort(key=lambda b: (severity_order[b.severity], -b.average_delay_hours))
        
        return self.bottlenecks
    
    def _analyze_role_delays(self):
        """Identify roles causing longest delays"""
        
        # Collect delays by agent type
        delays_by_role: Dict[str, List[float]] = defaultdict(list)
        workflows_by_role: Dict[str, int] = defaultdict(int)
        
        for wf in self.workflow_metrics:
            for step_num, delay in wf.step_delays.items():
                if delay > 0:
                    agent_type = wf.step_agents.get(step_num, "unknown")
                    delays_by_role[agent_type].append(delay)
            
            for agent_type in wf.step_agents.values():
                workflows_by_role[agent_type] += 1
        
        # Analyze each role
        for role, delays in delays_by_role.items():
            if len(delays) < 3:  # Need sufficient data
                continue
            
            avg_delay = statistics.mean(delays)
            p95 = self._percentile(delays, 0.95)
            p99 = self._percentile(delays, 0.99)
            
            # Determine severity
            if avg_delay > 24:  # >24h average delay
                severity = "critical"
            elif avg_delay > 12:
                severity = "high"
            elif avg_delay > 4:
                severity = "medium"
            else:
                severity = "low"
            
            if severity in ["critical", "high"]:
                bottleneck = Bottleneck(
                    severity=severity,
                    category="role_overload",
                    location=f"persona:{role}",
                    average_delay_hours=avg_delay,
                    p95_delay_hours=p95,
                    p99_delay_hours=p99,
                    affected_workflows=workflows_by_role[role],
                    estimated_requests_blocked=int(len(delays) * 0.3),  # Estimate
                    estimated_time_wasted_hours=sum(delays),
                    description=f"{role} causing average delay of {avg_delay:.1f} hours (P95: {p95:.1f}h)",
                    recommendation=self._get_role_recommendation(role, avg_delay)
                )
                self.bottlenecks.append(bottleneck)
    
    def _analyze_approval_delays(self):
        """Identify approval step bottlenecks"""
        
        approval_delays = []
        approval_count = 0
        
        for wf in self.workflow_metrics:
            for step_num, agent_type in wf.step_agents.items():
                # Approval steps are typically manager, finance, director
                if any(approval in agent_type.lower() for approval in ["manager", "finance", "director"]):
                    if step_num in wf.step_delays:
                        approval_delays.append(wf.step_delays[step_num])
                    approval_count += 1
        
        if approval_count > 10:
            avg_approval_delay = statistics.mean(approval_delays) if approval_delays else 0
            p95 = self._percentile(approval_delays, 0.95) if approval_delays else 0
            
            if avg_approval_delay > 8:  # >8h average for approvals
                bottleneck = Bottleneck(
                    severity="critical" if avg_approval_delay > 24 else "high",
                    category="approval_delay",
                    location="approval_steps",
                    average_delay_hours=avg_approval_delay,
                    p95_delay_hours=p95,
                    p99_delay_hours=self._percentile(approval_delays, 0.99) if approval_delays else 0,
                    affected_workflows=approval_count,
                    estimated_requests_blocked=int(approval_count * 0.4),
                    estimated_time_wasted_hours=sum(approval_delays),
                    description=f"Approval steps averaging {avg_approval_delay:.1f}h delay",
                    recommendation="Implement: 1) SLA countdown in notifications, 2) Escalation after 24h, 3) Delegate approval authority for <20K SAR"
                )
                self.bottlenecks.append(bottleneck)
    
    def _analyze_domain_performance(self):
        """Identify domain-level bottlenecks"""
        
        lifecycle_by_domain: Dict[str, List[float]] = defaultdict(list)
        
        for wf in self.workflow_metrics:
            if wf.completed and wf.total_lifecycle_hours > 0:
                # Extract domain from workflow type (simplified)
                domain = wf.workflow_type.split("_")[0] if "_" in wf.workflow_type else "unknown"
                lifecycle_by_domain[domain].append(wf.total_lifecycle_hours)
        
        for domain, lifecycles in lifecycle_by_domain.items():
            if len(lifecycles) < 5:
                continue
            
            avg_lifecycle = statistics.mean(lifecycles)
            p95 = self._percentile(lifecycles, 0.95)
            
            # Target: <48h for routine, <72h for complex
            if avg_lifecycle > 72:
                severity = "critical"
            elif avg_lifecycle > 48:
                severity = "high"
            elif avg_lifecycle > 24:
                severity = "medium"
            else:
                continue  # Performing well
            
            bottleneck = Bottleneck(
                severity=severity,
                category="domain_bottleneck",
                location=f"domain:{domain}",
                average_delay_hours=avg_lifecycle,
                p95_delay_hours=p95,
                p99_delay_hours=self._percentile(lifecycles, 0.99),
                affected_workflows=len(lifecycles),
                estimated_requests_blocked=0,
                estimated_time_wasted_hours=sum(l - 48 for l in lifecycles if l > 48),
                description=f"{domain} domain: {avg_lifecycle:.1f}h average lifecycle (target: <48h)",
                recommendation=f"Review {domain} workflow: identify unnecessary steps, parallelize approvals, automate routine decisions"
            )
            self.bottlenecks.append(bottleneck)
    
    def _analyze_failures(self):
        """Analyze workflow failures"""
        
        failed = [wf for wf in self.workflow_metrics if wf.failed]
        total = len(self.workflow_metrics)
        
        if len(failed) > total * 0.05:  # >5% failure rate
            failure_reasons = Counter([wf.failure_reason for wf in failed if wf.failure_reason])
            top_reason = failure_reasons.most_common(1)[0] if failure_reasons else ("unknown", 0)
            
            bottleneck = Bottleneck(
                severity="critical" if len(failed) > total * 0.15 else "high",
                category="high_failure_rate",
                location="system_wide",
                average_delay_hours=0,
                p95_delay_hours=0,
                p99_delay_hours=0,
                affected_workflows=len(failed),
                estimated_requests_blocked=len(failed),
                estimated_time_wasted_hours=len(failed) * 8,  # Estimate 8h wasted per failure
                description=f"{len(failed)}/{total} workflows failed ({len(failed)/total*100:.1f}%). Top reason: {top_reason[0]}",
                recommendation=f"Address root cause: {top_reason[0]}. Implement retry logic and better error handling."
            )
            self.bottlenecks.append(bottleneck)
    
    def _analyze_sla_compliance(self):
        """Analyze SLA compliance rates"""
        
        total_steps = 0
        sla_violations = 0
        
        for wf in self.workflow_metrics:
            total_steps += len(wf.step_times)
            sla_violations += len(wf.step_delays)
        
        if total_steps > 0:
            sla_compliance_rate = 1 - (sla_violations / total_steps)
            
            if sla_compliance_rate < 0.5:  # <50% compliance
                bottleneck = Bottleneck(
                    severity="critical",
                    category="sla_noncompliance",
                    location="system_wide",
                    average_delay_hours=0,
                    p95_delay_hours=0,
                    p99_delay_hours=0,
                    affected_workflows=len(self.workflow_metrics),
                    estimated_requests_blocked=0,
                    estimated_time_wasted_hours=0,
                    description=f"SLA compliance: {sla_compliance_rate*100:.1f}% (target: >90%)",
                    recommendation="Critical: Review SLA targets, increase staffing, implement priority queues, add escalation automation"
                )
                self.bottlenecks.append(bottleneck)
    
    def _get_role_recommendation(self, role: str, avg_delay: float) -> str:
        """Get specific recommendation for role bottleneck"""
        
        if "manager" in role.lower():
            return "Solutions: 1) Increase manager count, 2) Delegate <20K approvals, 3) Implement batch approval UI, 4) Add auto-escalation after 24h"
        
        elif "finance" in role.lower():
            return "Solutions: 1) Add finance officer, 2) Pre-approve routine expenses, 3) Embed budget rules in UI, 4) Allow parallel review"
        
        elif "technician" in role.lower():
            return "Solutions: 1) Hire more technicians, 2) Improve mobile app UX, 3) Pre-fill reports, 4) Reduce documentation burden"
        
        elif "engineer" in role.lower():
            return "Solutions: 1) Template library for proposals, 2) Auto-estimate costs, 3) Delegate simple assessments"
        
        else:
            return f"Review {role} workload capacity and consider additional resources"
    
    def _percentile(self, data: List[float], p: float) -> float:
        """Calculate percentile"""
        if not data:
            return 0.0
        sorted_data = sorted(data)
        index = int(len(sorted_data) * p)
        return sorted_data[min(index, len(sorted_data) - 1)]
    
    def generate_report(self) -> Dict[str, Any]:
        """Generate bottleneck analysis report"""
        
        # Overall metrics
        completed = [wf for wf in self.workflow_metrics if wf.completed]
        failed = [wf for wf in self.workflow_metrics if wf.failed]
        in_progress = len(self.workflow_metrics) - len(completed) - len(failed)
        
        lifecycles = [wf.total_lifecycle_hours for wf in completed if wf.total_lifecycle_hours > 0]
        avg_lifecycle = statistics.mean(lifecycles) if lifecycles else 0
        
        all_delays = []
        for wf in self.workflow_metrics:
            all_delays.extend(wf.step_delays.values())
        avg_delay = statistics.mean(all_delays) if all_delays else 0
        
        # Total time wasted
        total_wasted = sum(all_delays)
        
        report = {
            "overall_metrics": {
                "total_workflows": len(self.workflow_metrics),
                "completed": len(completed),
                "failed": len(failed),
                "in_progress": in_progress,
                "completion_rate": len(completed) / len(self.workflow_metrics) if self.workflow_metrics else 0,
                "average_lifecycle_hours": avg_lifecycle,
                "average_delay_hours": avg_delay,
                "total_time_wasted_hours": total_wasted,
                "total_time_wasted_days": total_wasted / 24
            },
            
            "bottlenecks": [
                {
                    "severity": b.severity,
                    "category": b.category,
                    "location": b.location,
                    "average_delay_hours": b.average_delay_hours,
                    "p95_delay_hours": b.p95_delay_hours,
                    "affected_workflows": b.affected_workflows,
                    "description": b.description,
                    "recommendation": b.recommendation
                }
                for b in self.bottlenecks
            ],
            
            "critical_bottlenecks": len([b for b in self.bottlenecks if b.severity == "critical"]),
            "high_bottlenecks": len([b for b in self.bottlenecks if b.severity == "high"]),
            
            "top_3_bottlenecks": [
                {
                    "location": b.location,
                    "delay": f"{b.average_delay_hours:.1f}h",
                    "impact": f"{b.affected_workflows} workflows",
                    "recommendation": b.recommendation
                }
                for b in self.bottlenecks[:3]
            ]
        }
        
        return report
    
    def generate_heatmap_data(self) -> Dict[str, Any]:
        """Generate data for heatmap visualization"""
        
        # Delay heatmap by role and time
        heatmap = defaultdict(lambda: defaultdict(list))
        
        for wf in self.workflow_metrics:
            day_of_week = wf.start_time.strftime("%A") if wf.start_time else "Unknown"
            hour = wf.start_time.hour if wf.start_time else 0
            
            for step_num, delay in wf.step_delays.items():
                agent_type = wf.step_agents.get(step_num, "unknown")
                heatmap[agent_type][f"{day_of_week}_{hour}"].append(delay)
        
        # Average delays
        heatmap_avg = {}
        for agent_type, time_delays in heatmap.items():
            heatmap_avg[agent_type] = {
                time: statistics.mean(delays)
                for time, delays in time_delays.items()
            }
        
        return {
            "heatmap": heatmap_avg,
            "description": "Average delay (hours) by role and time"
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# USAGE EXAMPLE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

if __name__ == "__main__":
    import logging
    import random
    logging.basicConfig(level=logging.INFO)
    
    print("\n" + "="*60)
    print("BOTTLENECK DETECTION TEST")
    print("="*60 + "\n")
    
    detector = BottleneckDetector()
    
    # Generate sample metrics
    for i in range(100):
        wf = WorkflowMetrics(
            workflow_id=f"WF_{i:03d}",
            workflow_type="maintenance_routine",
            start_time=datetime(2026, 3, 1, random.randint(8, 16)),
            end_time=datetime(2026, 3, 2),
            total_lifecycle_hours=random.uniform(24, 120),
            completed=random.random() > 0.1,
            failed=random.random() < 0.05
        )
        
        # Add step metrics
        wf.step_times = {
            1: 0.5,
            2: 1.0,
            3: 2.0,
            4: random.uniform(4, 48),  # Manager approval (bottleneck)
            5: random.uniform(12, 72),  # Finance approval (major bottleneck)
            6: 4.0
        }
        
        wf.step_agents = {
            1: "citizen",
            2: "front_desk",
            3: "maintenance_engineer",
            4: "department_manager",
            5: "finance_officer",
            6: "field_technician"
        }
        
        wf.step_delays = {
            4: max(0, wf.step_times[4] - 4),
            5: max(0, wf.step_times[5] - 24)
        }
        
        detector.add_workflow_metrics(wf)
    
    # Analyze
    bottlenecks = detector.analyze()
    
    print(f"\n{'='*60}")
    print(f"DETECTED {len(bottlenecks)} BOTTLENECKS")
    print(f"{'='*60}\n")
    
    for b in bottlenecks[:5]:  # Top 5
        print(f"[{b.severity.upper()}] {b.category}")
        print(f"  Location: {b.location}")
        print(f"  Avg Delay: {b.average_delay_hours:.1f}h (P95: {b.p95_delay_hours:.1f}h)")
        print(f"  Impact: {b.affected_workflows} workflows")
        print(f"  Description: {b.description}")
        print(f"  💡 Recommendation: {b.recommendation}")
        print()
    
    # Generate report
    report = detector.generate_report()
    print("\n" + "="*60)
    print("PERFORMANCE SUMMARY")
    print("="*60)
    print(f"Total Workflows: {report['overall_metrics']['total_workflows']}")
    print(f"Completion Rate: {report['overall_metrics']['completion_rate']*100:.1f}%")
    print(f"Avg Lifecycle: {report['overall_metrics']['average_lifecycle_hours']:.1f}h")
    print(f"Time Wasted: {report['overall_metrics']['total_time_wasted_days']:.1f} days")
    print(f"\nCritical Bottlenecks: {report['critical_bottlenecks']}")
    print(f"High Bottlenecks: {report['high_bottlenecks']}")
