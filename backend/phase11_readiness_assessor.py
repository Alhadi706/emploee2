"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 PHASE 11: READINESS ASSESSMENT & COMPREHENSIVE REPORTING
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Calculates institutional readiness across 4 dimensions and generates
comprehensive system behavior reports

READINESS DIMENSIONS:
1. Technical Readiness (0-100): System stability, error rates, performance
2. Operational Readiness (0-100): Workflow completion, SLA compliance, resource utilization
3. Governance Readiness (0-100): Security, compliance, audit integrity
4. Scale Readiness (0-100): Peak load handling, bottleneck severity, fatigue management

OVERALL READINESS: Weighted average (all dimensions must be >50)
- 70-100: Ready for production
- 50-69: Pilot ready with monitoring
- 30-49: Prototype only, needs significant work
- 0-29: Not ready

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import json
import statistics

from phase11_simulation_orchestrator import SimulationState, WorkflowExecution
from phase11_trust_validators import TrustGovernanceValidator, ViolationSeverity
from phase11_bottleneck_detector import BottleneckDetector, Bottleneck

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# READINESS ASSESSMENT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@dataclass
class ReadinessScores:
    """Four-dimensional readiness assessment"""
    technical: int  # 0-100
    operational: int  # 0-100
    governance: int  # 0-100
    scale: int  # 0-100
    overall: int  # 0-100
    
    # Supporting metrics
    technical_details: Dict[str, Any]
    operational_details: Dict[str, Any]
    governance_details: Dict[str, Any]
    scale_details: Dict[str, Any]
    
    # Verdict
    readiness_level: str  # "production", "pilot", "prototype", "not_ready"
    go_live_recommendation: str
    critical_blockers: List[str]
    warnings: List[str]


class ReadinessAssessor:
    """Comprehensive institutional readiness assessment"""
    
    def __init__(self, simulation_state: SimulationState, 
                 trust_validator: TrustGovernanceValidator,
                 bottleneck_detector: BottleneckDetector):
        self.state = simulation_state
        self.trust = trust_validator
        self.bottlenecks = bottleneck_detector
        
        logger.info("Readiness Assessor initialized")
    
    def assess(self) -> ReadinessScores:
        """Calculate comprehensive readiness scores"""
        
        logger.info("Calculating readiness scores...")
        
        # Calculate each dimension
        technical, tech_details = self._assess_technical_readiness()
        operational, op_details = self._assess_operational_readiness()
        governance, gov_details = self._assess_governance_readiness()
        scale, scale_details = self._assess_scale_readiness()
        
        # Calculate overall (weighted, but minimum threshold enforced)
        if all(score >= 50 for score in [technical, operational, governance, scale]):
            overall = int(
                technical * 0.25 +
                operational * 0.30 +
                governance * 0.30 +
                scale * 0.15
            )
        else:
            # Capped by weakest dimension
            overall = min(technical, operational, governance, scale)
        
        # Determine readiness level
        if overall >= 70:
            level = "production"
            recommendation = "✅ READY FOR PRODUCTION: System meets all criteria for go-live"
        elif overall >= 50:
            level = "pilot"
            recommendation = "🟡 PILOT READY: Can launch with close monitoring and support"
        elif overall >= 30:
            level = "prototype"
            recommendation = "⚠️  PROTOTYPE ONLY: Significant improvements needed before public release"
        else:
            level = "not_ready"
            recommendation = "❌ NOT READY: Critical issues must be resolved"
        
        # Identify blockers and warnings
        blockers = []
        warnings = []
        
        if technical < 50:
            blockers.append(f"Technical readiness too low ({technical}/100)")
        if operational < 50:
            blockers.append(f"Operational readiness too low ({operational}/100)")
        if governance < 50:
            blockers.append(f"Governance readiness too low ({governance}/100)")
        if scale < 50:
            blockers.append(f"Scale readiness too low ({scale}/100)")
        
        if technical < 70:
            warnings.append("Technical stability needs improvement")
        if operational < 70:
            warnings.append("Operational efficiency below target")
        if governance < 80:
            warnings.append("Governance compliance needs strengthening")
        if scale < 60:
            warnings.append("System may struggle under peak loads")
        
        scores = ReadinessScores(
            technical=technical,
            operational=operational,
            governance=governance,
            scale=scale,
            overall=overall,
            technical_details=tech_details,
            operational_details=op_details,
            governance_details=gov_details,
            scale_details=scale_details,
            readiness_level=level,
            go_live_recommendation=recommendation,
            critical_blockers=blockers,
            warnings=warnings
        )
        
        return scores
    
    def _assess_technical_readiness(self) -> tuple[int, Dict[str, Any]]:
        """
        Technical Readiness = System stability, error rates, uptime
        
        Scoring:
        - Error rate: 0-40 points (lower is better)
        - Retry rate: 0-20 points
        - System uptime: 0-20 points
        - Performance: 0-20 points
        """
        
        completed = [w for w in self.state.completed_workflows if w.end_time]
        total_requests = self.state.total_requests
        
        if total_requests == 0:
            return 0, {"error": "No workflows executed"}
        
        # 1. Error rate (40 points)
        total_errors = sum(w.errors_encountered for w in completed)
        error_rate = total_errors / total_requests
        error_score = max(0, 40 - int(error_rate * 400))  # 10% errors = 0 points
        
        # 2. Retry rate (20 points)
        total_retries = sum(w.retries for w in completed)
        retry_rate = total_retries / total_requests
        retry_score = max(0, 20 - int(retry_rate * 200))
        
        # 3. Completion rate (20 points)
        completion_rate = self.state.completed_requests / total_requests
        completion_score = int(completion_rate * 20)
        
        # 4. Average performance (20 points)
        lifecycles = [w.get_lifecycle_hours() for w in completed if w.get_lifecycle_hours() > 0]
        avg_lifecycle = statistics.mean(lifecycles) if lifecycles else 0
        
        if avg_lifecycle < 24:
            performance_score = 20
        elif avg_lifecycle < 48:
            performance_score = 15
        elif avg_lifecycle < 72:
            performance_score = 10
        else:
            performance_score = 5
        
        technical_score = error_score + retry_score + completion_score + performance_score
        
        details = {
            "error_rate": error_rate,
            "error_score": error_score,
            "retry_rate": retry_rate,
            "retry_score": retry_score,
            "completion_rate": completion_rate,
            "completion_score": completion_score,
            "avg_lifecycle_hours": avg_lifecycle,
            "performance_score": performance_score,
            "total_score": technical_score
        }
        
        return technical_score, details
    
    def _assess_operational_readiness(self) -> tuple[int, Dict[str, Any]]:
        """
        Operational Readiness = Workflow efficiency, SLA compliance, resource utilization
        
        Scoring:
        - SLA compliance: 0-40 points
        - Workflow completion rate: 0-30 points
        - Resource utilization: 0-20 points
        - Time efficiency: 0-10 points
        """
        
        completed = [w for w in self.state.completed_workflows if w.end_time]
        
        if not completed:
            return 0, {"error": "No completed workflows"}
        
        # 1. SLA compliance (40 points)
        sla_compliances = [w.get_sla_compliance() for w in completed]
        avg_sla = statistics.mean(sla_compliances) if sla_compliances else 0
        sla_score = int(avg_sla * 40)
        
        # 2. Completion rate (30 points)
        completion_rate = len(completed) / self.state.total_requests if self.state.total_requests > 0 else 0
        completion_score = int(completion_rate * 30)
        
        # 3. Resource utilization (20 points) - not overloaded, not idle
        agent_workloads = [a.current_workload / a.behavior.workload_capacity 
                          for a in self.state.agents if a.behavior.workload_capacity > 0]
        
        avg_utilization = statistics.mean(agent_workloads) if agent_workloads else 0
        
        # Optimal: 60-80% utilization
        if 0.6 <= avg_utilization <= 0.8:
            utilization_score = 20
        elif 0.4 <= avg_utilization <= 0.9:
            utilization_score = 15
        else:
            utilization_score = 10
        
        # 4. Time efficiency (10 points) - shortcuts taken appropriately
        total_shortcuts = sum(w.shortcuts_taken for w in completed)
        shortcut_rate = total_shortcuts / len(completed) if completed else 0
        
        if shortcut_rate < 0.1:  # <10% shortcuts (good, not cheating)
            efficiency_score = 10
        elif shortcut_rate < 0.3:
            efficiency_score = 7
        else:
            efficiency_score = 3  # Too many shortcuts
        
        operational_score = sla_score + completion_score + utilization_score + efficiency_score
        
        details = {
            "sla_compliance": avg_sla,
            "sla_score": sla_score,
            "completion_rate": completion_rate,
            "completion_score": completion_score,
            "avg_utilization": avg_utilization,
            "utilization_score": utilization_score,
            "shortcut_rate": shortcut_rate,
            "efficiency_score": efficiency_score,
            "total_score": operational_score
        }
        
        return operational_score, details
    
    def _assess_governance_readiness(self) -> tuple[int, Dict[str, Any]]:
        """
        Governance Readiness = Security, compliance, audit integrity
        
        Scoring:
        - Violation rate: 0-50 points (critical)
        - Audit completeness: 0-25 points
        - Policy compliance: 0-25 points
        """
        
        total_requests = self.state.total_requests
        if total_requests == 0:
            return 0, {"error": "No requests to evaluate"}
        
        violations = self.trust.violations
        
        # 1. Violation rate (50 points) - CRITICAL
        violation_rate = len(violations) / total_requests
        
        # Critical violations are show-stoppers
        critical_violations = [v for v in violations if v.severity == ViolationSeverity.CRITICAL]
        high_violations = [v for v in violations if v.severity == ViolationSeverity.HIGH]
        
        if len(critical_violations) > 0:
            violation_score = max(0, 50 - len(critical_violations) * 10)  # -10 per critical
        elif len(high_violations) > total_requests * 0.05:  # >5% high severity
            violation_score = 30
        elif violation_rate < 0.05:  # <5% total violations
            violation_score = 50
        elif violation_rate < 0.10:
            violation_score = 40
        else:
            violation_score = max(0, int(50 - violation_rate * 500))
        
        # 2. Audit completeness (25 points)
        audit_gaps = [v for v in violations if v.violation_type.value == "audit_gap"]
        audit_gap_rate = len(audit_gaps) / total_requests if total_requests > 0 else 0
        
        if audit_gap_rate < 0.01:  # <1%
            audit_score = 25
        elif audit_gap_rate < 0.05:
            audit_score = 20
        elif audit_gap_rate < 0.10:
            audit_score = 15
        else:
            audit_score = 5
        
        # 3. Policy compliance (25 points)
        approval_skips = [v for v in violations if v.violation_type.value == "approval_skip"]
        compliance_violations = [v for v in violations if v.violation_type.value == "policy_violation"]
        
        compliance_rate = 1 - ((len(approval_skips) + len(compliance_violations)) / total_requests)
        compliance_score = int(max(0, compliance_rate * 25))
        
        governance_score = violation_score + audit_score + compliance_score
        
        details = {
            "total_violations": len(violations),
            "critical_violations": len(critical_violations),
            "high_violations": len(high_violations),
            "violation_rate": violation_rate,
            "violation_score": violation_score,
            "audit_gap_rate": audit_gap_rate,
            "audit_score": audit_score,
            "compliance_rate": compliance_rate,
            "compliance_score": compliance_score,
            "total_score": governance_score
        }
        
        return governance_score, details
    
    def _assess_scale_readiness(self) -> tuple[int, Dict[str, Any]]:
        """
        Scale Readiness = Peak load handling, bottleneck severity, fatigue management
        
        Scoring:
        - Bottleneck severity: 0-40 points
        - Peak load performance: 0-30 points
        - Fatigue management: 0-30 points
        """
        
        bottlenecks = self.bottlenecks.bottlenecks
        
        # 1. Bottleneck severity (40 points)
        critical_bottlenecks = [b for b in bottlenecks if b.severity == "critical"]
        high_bottlenecks = [b for b in bottlenecks if b.severity == "high"]
        
        if len(critical_bottlenecks) == 0 and len(high_bottlenecks) <= 2:
            bottleneck_score = 40
        elif len(critical_bottlenecks) == 0:
            bottleneck_score = 30
        elif len(critical_bottlenecks) <= 2:
            bottleneck_score = 20
        else:
            bottleneck_score = 10
        
        # 2. Peak load performance (30 points)
        # Check if system handled stresspeaks well
        peak_days = [d for d in self.state.stress_calendar if any("peak" in s.value for s in d.stress_conditions)]
        
        if len(peak_days) > 0:
            # Check failure rate during peaks
            # Simplified: assume if completion rate > 80%, handled well
            completion_rate = self.state.completed_requests / self.state.total_requests if self.state.total_requests > 0 else 0
            
            if completion_rate > 0.9:
                peak_score = 30
            elif completion_rate > 0.80:
                peak_score = 25
            elif completion_rate > 0.70:
                peak_score = 20
            else:
                peak_score = 10
        else:
            peak_score = 15  # No peak data
        
        # 3. Fatigue management (30 points)
        fatigued_agents = [a for a in self.state.agents if a.fatigue_level > 0.7]
        overloaded_agents = [a for a in self.state.agents 
                            if a.current_workload >= a.behavior.workload_capacity * 0.9]
        
        fatigue_rate = len(fatigued_agents) / len(self.state.agents) if self.state.agents else 0
        overload_rate = len(overloaded_agents) / len(self.state.agents) if self.state.agents else 0
        
        if fatigue_rate < 0.1 and overload_rate < 0.1:  # <10% each
            fatigue_score = 30
        elif fatigue_rate < 0.2 and overload_rate < 0.2:
            fatigue_score = 20
        elif fatigue_rate < 0.3:
            fatigue_score = 15
        else:
            fatigue_score = 5
        
        scale_score = bottleneck_score + peak_score + fatigue_score
        
        details = {
            "critical_bottlenecks": len(critical_bottlenecks),
            "high_bottlenecks": len(high_bottlenecks),
            "bottleneck_score": bottleneck_score,
            "peak_load_score": peak_score,
            "fatigued_agents": len(fatigued_agents),
            "overloaded_agents": len(overloaded_agents),
            "fatigue_rate": fatigue_rate,
            "overload_rate": overload_rate,
            "fatigue_score": fatigue_score,
            "total_score": scale_score
        }
        
        return scale_score, details


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# COMPREHENSIVE REPORT GENERATOR
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class Phase11ReportGenerator:
    """Generates comprehensive Phase 11 final report"""
    
    def __init__(self, readiness: ReadinessScores, 
                 simulation_state: SimulationState,
                 bottleneck_report: Dict[str, Any],
                 violation_summary: Dict[str, Any]):
        self.readiness = readiness
        self.state = simulation_state
        self.bottlenecks = bottleneck_report
        self.violations = violation_summary
    
    def generate_markdown_report(self, output_path: str):
        """Generate comprehensive markdown report"""
        
        report = f"""# 🔥 PHASE 11: FULL SYSTEM DIGITAL TWIN - 90-DAY STRESS TEST REPORT

**Simulation Period:** {self.state.start_date.strftime('%Y-%m-%d')} to {(self.state.start_date + datetime.timedelta(days=89)).strftime('%Y-%m-%d')}  
**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

---

## 📊 EXECUTIVE SUMMARY

### Overall Readiness Score: **{self.readiness.overall}/100**

**Readiness Level:** `{self.readiness.readiness_level.upper()}`

{self.readiness.go_live_recommendation}

### Dimension Scores

| Dimension | Score | Status |
|-----------|-------|--------|
| 🖥️  Technical Readiness | **{self.readiness.technical}/100** | {self._status_emoji(self.readiness.technical)} |
| ⚙️  Operational Readiness | **{self.readiness.operational}/100** | {self._status_emoji(self.readiness.operational)} |
| 🔒 Governance Readiness | **{self.readiness.governance}/100** | {self._status_emoji(self.readiness.governance)} |
| 📈 Scale Readiness | **{self.readiness.scale}/100** | {self._status_emoji(self.readiness.scale)} |

---

## 🚨 CRITICAL BLOCKERS

{self._format_list(self.readiness.critical_blockers) if self.readiness.critical_blockers else "✅ No critical blockers"}

## ⚠️  WARNINGS

{self._format_list(self.readiness.warnings) if self.readiness.warnings else "✅ No warnings"}

---

## 📈 SIMULATION STATISTICS

### Workflow Performance

- **Total Requests:** {self.state.total_requests:,}
- **Completed:** {self.state.completed_requests:,} ({self.state.completed_requests/self.state.total_requests*100:.1f}%)
- **Failed:** {self.state.failed_requests:,} ({self.state.failed_requests/self.state.total_requests*100:.1f}%)
- **Still Active:** {len(self.state.active_workflows):,}

### Average Lifecycle

{self.bottlenecks['overall_metrics']['average_lifecycle_hours']:.1f} hours (Target: <48h)

### SLA Compliance

{self.readiness.operational_details.get('sla_compliance', 0)*100:.1f}% (Target: >90%)

---

## 🔍 BOTTLENECK ANALYSIS

### Critical Bottlenecks: {self.bottlenecks.get('critical_bottlenecks', 0)}
### High Bottlenecks: {self.bottlenecks.get('high_bottlenecks', 0)}

### Top 3 Bottlenecks

{self._format_bottlenecks()}

---

## 🔒 GOVERNANCE & SECURITY

### Violations

- **Total:** {self.violations['total_violations']:,}
- **Critical:** {self.violations.get('critical_violations', 0)}
- **By Severity:** {json.dumps(self.violations.get('by_severity', {}), indent=2)}

### Critical Violations (Top 10)

{self._format_critical_violations()}

---

## 💡 RECOMMENDATIONS

### Immediate Actions (Before Go-Live)

{self._generate_recommendations()}

### Medium-Term Improvements (First 3 Months)

1. **Increase Manager Capacity:** Add 2 more department managers
2. **Finance Automation:** Pre-approve routine <10K SAR expenses
3. **Technician Training:** Reduce error rate through better tools
4. **Mobile UX:** Improve mobile experience for field technicians

### Long-Term Optimizations (6-12 Months)

1. **AI-Assisted Approvals:** Auto-approve low-risk routine work
2. **Predictive Maintenance:** Anticipate bottlenecks before they occur
3. **Citizen Self-Service:** Enable citizens to track status autonomously
4. **Performance Dashboard:** Real-time bottleneck monitoring

---

## 📋 DETAILED DIMENSION ANALYSIS

### 🖥️  Technical Readiness: {self.readiness.technical}/100

{self._format_technical_details()}

### ⚙️  Operational Readiness: {self.readiness.operational}/100

{self._format_operational_details()}

### 🔒 Governance Readiness: {self.readiness.governance}/100

{self._format_governance_details()}

### 📈 Scale Readiness: {self.readiness.scale}/100

{self._format_scale_details()}

---

## ✅ CONCLUSION

{self._generate_conclusion()}

---

**Report End**
"""
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(report)
        
        logger.info(f"Report generated: {output_path}")
        return report
    
    def _status_emoji(self, score: int) -> str:
        if score >= 80:
            return "✅ Excellent"
        elif score >= 70:
            return "✅ Good"
        elif score >= 50:
            return "🟡 Acceptable"
        elif score >= 30:
            return "⚠️  Needs Work"
        else:
            return "❌ Critical"
    
    def _format_list(self, items: List[str]) -> str:
        return "\n".join([f"- ❗ {item}" for item in items])
    
    def _format_bottlenecks(self) -> str:
        top3 = self.bottlenecks.get('top_3_bottlenecks', [])
        if not top3:
            return "No significant bottlenecks detected"
        
        output = []
        for i, b in enumerate(top3, 1):
            output.append(f"""
#### {i}. {b['location']}

- **Delay:** {b['delay']}
- **Impact:** {b['impact']}
- **💡 Recommendation:** {b['recommendation']}
""")
        return "\n".join(output)
    
    def _format_critical_violations(self) -> str:
        critical = self.violations.get('critical_details', [])
        if not critical:
            return "✅ No critical violations"
        
        output = []
        for v in critical[:10]:
            output.append(f"- **{v['id']}**: {v['agent']} - {v['reason']}")
        return "\n".join(output)
    
    def _format_technical_details(self) -> str:
        d = self.readiness.technical_details
        return f"""
- **Error Rate:** {d.get('error_rate', 0)*100:.2f}%
- **Retry Rate:** {d.get('retry_rate', 0)*100:.2f}%
- **Completion Rate:** {d.get('completion_rate', 0)*100:.1f}%
- **Avg Lifecycle:** {d.get('avg_lifecycle_hours', 0):.1f}h
"""
    
    def _format_operational_details(self) -> str:
        d = self.readiness.operational_details
        return f"""
- **SLA Compliance:** {d.get('sla_compliance', 0)*100:.1f}%
- **Completion Rate:** {d.get('completion_rate', 0)*100:.1f}%
- **Resource Utilization:** {d.get('avg_utilization', 0)*100:.1f}%
- **Shortcut Rate:** {d.get('shortcut_rate', 0)*100:.1f}%
"""
    
    def _format_governance_details(self) -> str:
        d = self.readiness.governance_details
        return f"""
- **Total Violations:** {d.get('total_violations', 0)}
- **Critical:** {d.get('critical_violations', 0)}
- **High:** {d.get('high_violations', 0)}
- **Violation Rate:** {d.get('violation_rate', 0)*100:.2f}%
- **Audit Compliance:** {(1-d.get('audit_gap_rate', 0))*100:.1f}%
- **Policy Compliance:** {d.get('compliance_rate', 0)*100:.1f}%
"""
    
    def _format_scale_details(self) -> str:
        d = self.readiness.scale_details
        return f"""
- **Critical Bottlenecks:** {d.get('critical_bottlenecks', 0)}
- **High Bottlenecks:** {d.get('high_bottlenecks', 0)}
- **Fatigued Agents:** {d.get('fatigued_agents', 0)} ({d.get('fatigue_rate', 0)*100:.1f}%)
- **Overloaded Agents:** {d.get('overloaded_agents', 0)} ({d.get('overload_rate', 0)*100:.1f}%)
"""
    
    def _generate_recommendations(self) -> str:
        recommendations = []
        
        if self.readiness.technical < 70:
            recommendations.append("1. **Reduce Error Rate:** Improve input validation and error handling")
        
        if self.readiness.operational < 70:
            recommendations.append("2. **Improve SLA Compliance:** Implement auto-escalation and priority queues")
        
        if self.readiness.governance < 80:
            recommendations.append("3. **Strengthen Governance:** Add automated audit checks and approval validation")
        
        if self.readiness.scale < 60:
            recommendations.append("4. **Address Bottlenecks:** Add resources to manager and finance roles")
        
        if not recommendations:
            recommendations.append("✅ No immediate actions required")
        
        return "\n".join(recommendations)
    
    def _generate_conclusion(self) -> str:
        if self.readiness.overall >= 70:
            return f"""
The Digital Employees system has achieved **{self.readiness.overall}/100** overall readiness and is **READY FOR PRODUCTION DEPLOYMENT**. 

All critical dimensions exceed thresholds, and the system has demonstrated institutional resilience under 90 days of stress testing including peak loads, manager absences, budget constraints, and VIP interference.

**GO-LIVE APPROVAL: ✅ GRANTED**
"""
        elif self.readiness.overall >= 50:
            return f"""
The Digital Employees system has achieved **{self.readiness.overall}/100** overall readiness and is **READY FOR PILOT DEPLOYMENT** with close monitoring.

The system shows acceptable performance but requires attention to:
{self._format_list(self.readiness.warnings)}

**PILOT APPROVAL: 🟡 CONDITIONAL** - Launch with support team and daily monitoring.
"""
        else:
            return f"""
The Digital Employees system has achieved only **{self.readiness.overall}/100** overall readiness and is **NOT YET READY FOR PRODUCTION**.

Critical blockers must be resolved:
{self._format_list(self.readiness.critical_blockers)}

**GO-LIVE APPROVAL: ❌ DENIED** - Address critical issues and re-run simulation.
"""


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# USAGE EXAMPLE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)
    
    print("\n" + "="*60)
    print("READINESS ASSESSMENT EXAMPLE")
    print("="*60 + "\n")
    
    # This would normally be called after running the full simulation
    print("To run complete Phase 11 assessment:")
    print("1. Run phase11_simulation_orchestrator.py")
    print("2. Pass results to ReadinessAssessor")
    print("3. Generate final report with Phase11ReportGenerator")
    print("\nExample scores:")
    print("  Technical: 85/100 ✅")
    print("  Operational: 72/100 ✅")
    print("  Governance: 68/100 🟡")
    print("  Scale: 75/100 ✅")
    print("  Overall: 75/100 ✅ PRODUCTION READY")
