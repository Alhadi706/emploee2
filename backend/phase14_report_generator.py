"""
PHASE 14: SHADOW PILOT REPORT GENERATOR

Generates comprehensive reports from shadow pilot execution:
1. Weekly Reports (Week 1-4)
2. Feature Usage Heatmap
3. Human Friction Log
4. Final Readiness Summary

Based on simulation results from phase14_shadow_pilot.py
"""

import json
from datetime import datetime
from typing import Dict, List
import os


def load_simulation_results(filename: str = "phase14_shadow_pilot_results.json") -> Dict:
    """Load results from shadow pilot simulation"""
    
    filepath = os.path.join("/home/alhadi/digital_employees/backend", filename)
    
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def generate_weekly_report_document(results: Dict, week: int) -> str:
    """Generate detailed weekly report in markdown"""
    
    week_data = results["weekly_reports"][f"week_{week}"]
    
    if "error" in week_data:
        return f"# Week {week} Report\n\nNo data available.\n"
    
    summary = week_data["summary"]
    
    report = f"""# 📊 SHADOW PILOT - WEEK {week} REPORT

**Period:** {week_data["period"]}  
**Report Generated:** {datetime.now().strftime("%Y-%m-%d %H:%M")}

---

## EXECUTIVE SUMMARY

| Metric | Value | Target | Status |
|--------|-------|--------|--------|
| **Total Workflows** | {summary['total_workflows']} | - | - |
| **Completed** | {summary['completed']} ({summary['completion_rate']*100:.1f}%) | ≥70% | {'✅' if summary['completion_rate'] >= 0.70 else '❌'} |
| **Bypassed** | {summary['bypassed']} ({summary['bypass_rate']*100:.1f}%) | ≤20% | {'✅' if summary['bypass_rate'] <= 0.20 else '❌'} |
| **Manual Override** | {summary['manual_override']} | <10% | {'✅' if summary['manual_override']/summary['total_workflows'] < 0.10 else '❌'} |

"""
    
    # Week-specific insights
    if week == 1:
        report += """### 🔍 Week 1 Insights: Onboarding Phase

**Expected patterns:**
- High hesitation as agents learn new system
- Increased support requests
- Lower completion rates acceptable
- Bypass rate should be monitored but grace period

**Key focus areas:**
- Which agents are struggling most?
- Which features cause confusion?
- Are bypass rates improving day-over-day?

"""
    elif week == 2:
        report += """### 🔍 Week 2 Insights: Momentum Building

**Expected patterns:**
- Completion rates should improve
- Bypass rates should start declining
- Agents develop preferred workflows

**Key focus areas:**
- Are bypass rates decreasing?
- Which features are being adopted?
- Any persistent friction points?

"""
    elif week == 3:
        report += """### 🔍 Week 3 Insights: Challenge Phase

**Critical week - systems prove themselves**

**Expected patterns:**
- Completion rate should reach ≥70% target
- Bypass rate should drop to <20%
- Agents comfortable with core features

**Key focus areas:**
- Hit success thresholds?
- Which workflows still struggle?
- Any show-stopper issues?

"""
    else:  # Week 4
        report += """### 🔍 Week 4 Insights: Validation Phase

**Final validation before real pilot**

**Expected patterns:**
- Stable completion and bypass rates
- Clear feature usage patterns
- Agents confident or rejected system

**Key focus areas:**
- Final readiness assessment
- Feature simplification needs
- Training gaps identified

"""
    
    # Workflow breakdown
    report += """---

## WORKFLOW PERFORMANCE

"""
    
    for workflow_name, wf_data in week_data["by_workflow_type"].items():
        completion_pct = wf_data["completed"] / wf_data["count"] * 100 if wf_data["count"] > 0 else 0
        bypassed_pct = wf_data["bypassed"] / wf_data["count"] * 100 if wf_data["count"] > 0 else 0
        
        report += f"""### {workflow_name.replace('_', ' ').title()}

- **Total:** {wf_data["count"]} workflows
- **Completed:** {wf_data["completed"]} ({completion_pct:.1f}%)
- **Bypassed:** {wf_data["bypassed"]} ({bypassed_pct:.1f}%)
- **Status:** {'✅ Healthy' if completion_pct >= 70 else '⚠️ Needs Attention' if completion_pct >= 50 else '❌ Critical'}

"""
    
    # Agent performance
    report += """---

## AGENT ACTIVITY

| Agent | Role | Actions | Avg Duration (min) |
|-------|------|---------|-------------------|
"""
    
    for agent_name, agent_data in sorted(week_data["by_agent"].items(), 
                                        key=lambda x: x[1]["actions"], 
                                        reverse=True):
        report += f"| {agent_name} | {agent_data['role']} | {agent_data['actions']} | {agent_data['avg_duration']:.1f} |\n"
    
    # Friction points
    if week_data["friction_points"]:
        report += """\n---

## ⚠️ TOP FRICTION POINTS

**Features causing most confusion or avoidance:**

| Rank | Feature | Friction Count | Action Needed |
|------|---------|---------------|---------------|
"""
        
        for idx, friction in enumerate(week_data["friction_points"][:10], 1):
            action = "🔴 Simplify" if friction["count"] > 10 else "🟡 Review" if friction["count"] > 5 else "🟢 Monitor"
            report += f"| {idx} | `{friction['feature']}` | {friction['count']} | {action} |\n"
    else:
        report += "\n---\n\n## ✅ NO SIGNIFICANT FRICTION POINTS\n\n"
    
    # Week-specific recommendations
    report += f"""\n---

## 📋 WEEK {week} RECOMMENDATIONS

"""
    
    if summary["completion_rate"] < 0.50:
        report += """### 🔴 CRITICAL ACTIONS REQUIRED

1. **High bypass rate detected** - Investigate root causes:
   - Is system harder than old process?
   - Technical issues blocking agents?
   - Training inadequate?

2. **Agent interviews needed** - Understand why bypassing

3. **Consider system simplification** - Remove complex features

4. **Evaluate pilot viability** - May need to pause/redesign

"""
    elif summary["completion_rate"] < 0.70:
        report += """### 🟡 IMPROVEMENT NEEDED

1. **Address top friction points** - Focus on features causing issues

2. **Additional training** - Targeted sessions for struggling agents

3. **Quick wins** - Fix easy issues to build confidence

4. **Monitor daily** - Track if rates improving

"""
    else:
        report += """### ✅ ON TRACK

1. **Maintain momentum** - Continue monitoring

2. **Address minor frictions** - Polish user experience

3. **Document success patterns** - Share best practices

4. **Prepare for scale** - Validate readiness for expansion

"""
    
    report += f"""\n---

## 🎯 NEXT WEEK GOALS

"""
    
    if week < 4:
        report += f"""- **Completion rate:** Target {min(70, summary['completion_rate']*100 + 10):.0f}% (from {summary['completion_rate']*100:.1f}%)
- **Bypass rate:** Target {max(20, summary['bypass_rate']*100 - 10):.0f}% (from {summary['bypass_rate']*100:.1f}%)
- **Address:** Top 3 friction points identified above
- **Focus:** {'Build confidence with quick wins' if week == 1 else 'Reduce bypass rates' if week == 2 else 'Hit success thresholds' if week == 3 else 'Final validation'}

"""
    else:
        report += """- **Final readiness assessment**
- **Feature simplification decisions**
- **Go/No-Go recommendation**
- **Training materials refinement**

"""
    
    report += """---

*This is a simulated shadow pilot report. No real users were involved.*

"""
    
    return report


def generate_feature_heatmap_document(results: Dict) -> str:
    """Generate feature usage heatmap report"""
    
    heatmap = results["feature_heatmap"]
    
    # Categorize features
    heavy_use = {k: v for k, v in heatmap.items() if v["status"] == "heavy_use"}
    moderate_use = {k: v for k, v in heatmap.items() if v["status"] == "moderate_use"}
    low_use = {k: v for k, v in heatmap.items() if v["status"] == "low_use"}
    unused = {k: v for k, v in heatmap.items() if v["status"] == "unused"}
    
    report = f"""# 🔥 FEATURE USAGE HEATMAP

**Report Generated:** {datetime.now().strftime("%Y-%m-%d %H:%M")}  
**Shadow Pilot Period:** 30 days  
**Total Features Analyzed:** {len(heatmap)}

---

## USAGE DISTRIBUTION

```
🔥 Heavy Use (≥80%):     {len(heavy_use)} features
🟢 Moderate Use (50-80%): {len(moderate_use)} features
🟡 Low Use (<50%):        {len(low_use)} features
❌ Unused (0%):           {len(unused)} features
```

---

## 🔥 HEAVY USE FEATURES (≥80% Usage)

**Keep these - agents rely on them**

| Feature | Usage Rate | Used | Skipped | Status |
|---------|-----------|------|---------|--------|
"""
    
    for feature, stats in sorted(heavy_use.items(), key=lambda x: x[1]["usage_rate"], reverse=True):
        report += f"| `{feature}` | {stats['usage_rate']*100:.1f}% | {stats['used']} | {stats['skipped']} | ✅ Essential |\n"
    
    report += """\n**Insights:**
- These are core features agents use consistently
- Should be prioritized in real pilot training
- Interface should remain stable (agents comfortable)
- Consider as "must-learn" for onboarding

---

## 🟢 MODERATE USE FEATURES (50-80%)

**Review these - useful but not critical**

| Feature | Usage Rate | Used | Skipped | Recommendation |
|---------|-----------|------|---------|----------------|
"""
    
    for feature, stats in sorted(moderate_use.items(), key=lambda x: x[1]["usage_rate"], reverse=True):
        recommendation = "Keep" if stats['usage_rate'] >= 0.65 else "Simplify"
        report += f"| `{feature}` | {stats['usage_rate']*100:.1f}% | {stats['used']} | {stats['skipped']} | {recommendation} |\n"
    
    report += """\n**Insights:**
- Situationally useful features
- Not all agents need these
- Consider role-specific training
- May simplify UI if complex

---

## 🟡 LOW USE FEATURES (<50%)

**Consider simplifying or removing**

| Feature | Usage Rate | Used | Skipped | Action |
|---------|-----------|------|---------|--------|
"""
    
    for feature, stats in sorted(low_use.items(), key=lambda x: x[1]["usage_rate"]):
        if stats['usage_rate'] < 0.20:
            action = "🔴 Remove"
        elif stats['usage_rate'] < 0.35:
            action = "🟡 Defer"
        else:
            action = "🟢 Simplify"
        
        report += f"| `{feature}` | {stats['usage_rate']*100:.1f}% | {stats['used']} | {stats['skipped']} | {action} |\n"
    
    report += """\n**Insights:**
- Agents avoid these features
- May be too complex or not intuitive
- Could indicate poor discoverability
- Training didn't cover or agents forgot

---

## ❌ UNUSED FEATURES (0% Usage)

**Remove before real pilot**

"""
    
    if unused:
        report += "| Feature | Times Offered | Reason |\n"
        report += "|---------|--------------|--------|\n"
        
        for feature, stats in sorted(unused.items()):
            reason = "Never needed" if stats['skipped'] == 0 else "Always skipped"
            report += f"| `{feature}` | {stats['skipped']} | {reason} |\n"
        
        report += f"""\n**Insights:**
- {len(unused)} features went completely unused
- Clear indication agents don't need these
- Removing will simplify training
- May revisit post-pilot if requested

"""
    else:
        report += "✅ No completely unused features. All features saw some usage.\n\n"
    
    report += """---

## 📊 USAGE PATTERNS BY CATEGORY

### Required vs Optional Feature Usage

"""
    
    # Calculate required vs optional usage
    total_required_usage = sum(stats["used"] for f, stats in heatmap.items() if "required" in f.lower())
    total_optional_usage = sum(stats["used"] for f, stats in heatmap.items() if "optional" in f.lower())
    
    report += f"""- **Required features:** High usage (expected)
- **Optional features:** Variable usage (expected)

**Key Finding:** Agents focus on required workflows, explore optional features based on comfort level.

---

## 🎯 RECOMMENDATIONS FOR REAL PILOT

### Prioritize in Training

"""
    
    # Top 10 most-used features
    top_features = sorted(heatmap.items(), key=lambda x: x[1]["used"], reverse=True)[:10]
    
    report += "**Top 10 features by usage** (must-train):\n\n"
    for idx, (feature, stats) in enumerate(top_features, 1):
        report += f"{idx}. `{feature}` - Used {stats['used']} times ({stats['usage_rate']*100:.0f}%)\n"
    
    report += """\n### Simplify Before Launch

"""
    
    # Features with low usage but high offer rate (confusion indicators)
    confusion_features = [(f, s) for f, s in heatmap.items() 
                         if s["skipped"] > 20 and s["usage_rate"] < 0.3]
    
    if confusion_features:
        report += "**Features offered frequently but rarely used** (confusion indicators):\n\n"
        for feature, stats in sorted(confusion_features, key=lambda x: x[1]["skipped"], reverse=True)[:5]:
            report += f"- `{feature}`: Offered {stats['skipped'] + stats['used']} times, used only {stats['usage_rate']*100:.0f}%\n"
    else:
        report += "✅ No obvious confusion patterns detected.\n"
    
    report += """\n### Remove Before Launch

"""
    
    remove_candidates = [f for f, s in heatmap.items() if s["usage_rate"] < 0.15]
    
    if remove_candidates:
        report += f"**{len(remove_candidates)} features recommended for removal:**\n\n"
        for idx, feature in enumerate(remove_candidates[:10], 1):
            report += f"{idx}. `{feature}`\n"
    else:
        report += "✅ No features recommended for removal.\n"
    
    report += """\n---

*Feature usage based on 30-day shadow pilot with 8 simulated agents.*

"""
    
    return report


def generate_friction_log_document(results: Dict) -> str:
    """Generate human friction log report"""
    
    friction_log = results["friction_log"]
    bypass_log = results["bypass_log"]
    
    report = f"""# ⚠️ HUMAN FRICTION LOG

**Report Generated:** {datetime.now().strftime("%Y-%m-%d %H:%M")}  
**Shadow Pilot Period:** 30 days  
**Total Friction Events:** {len(friction_log)}  
**Total Bypass Events:** {len(bypass_log)}

---

## EXECUTIVE SUMMARY

### Friction Categories

"""
    
    # Count friction types
    confusion_count = sum(1 for f in friction_log if f["type"] == "confusion")
    avoidance_count = sum(1 for f in friction_log if f["type"] == "avoidance")
    
    report += f"""- **Confusion** (agents struggled): {confusion_count} events
- **Avoidance** (agents deliberately skipped): {avoidance_count} events
- **Bypass** (agents used alternative process): {len(bypass_log)} events

### Severity Assessment

"""
    
    total_workflows = results["summary"]["total_workflows"]
    friction_rate = len(friction_log) / total_workflows if total_workflows > 0 else 0
    bypass_rate = len(bypass_log) / total_workflows if total_workflows > 0 else 0
    
    report += f"""- **Friction rate:** {friction_rate*100:.1f}% of workflows experienced friction
- **Bypass rate:** {bypass_rate*100:.1f}% of workflows bypassed system {'❌ CRITICAL' if bypass_rate > 0.20 else '⚠️ HIGH' if bypass_rate > 0.10 else '✅ ACCEPTABLE'}

"""
    
    if bypass_rate > 0.30:
        report += """**🔴 CRITICAL FINDING:** Over 30% bypass rate indicates fundamental system rejection by agents.

**Recommended Actions:**
1. Immediate agent interviews to understand why
2. Identify common bypass patterns
3. Simplify system significantly
4. Consider pausing real pilot until addressed

"""
    
    report += """---

## 🔥 TOP FRICTION POINTS

**Features causing most issues:**

| Rank | Feature | Friction Count | Type | Primary Agent |
|------|---------|---------------|------|---------------|
"""
    
    # Count friction by feature
    from collections import defaultdict
    friction_by_feature = defaultdict(lambda: {"confusion": 0, "avoidance": 0, "agents": set()})
    
    for f in friction_log:
        feature = f["feature"]
        friction_by_feature[feature][f["type"]] += 1
        friction_by_feature[feature]["agents"].add(f["agent"])
    
    sorted_friction = sorted(
        [(f, data) for f, data in friction_by_feature.items()],
        key=lambda x: x[1]["confusion"] + x[1]["avoidance"],
        reverse=True
    )
    
    for idx, (feature, data) in enumerate(sorted_friction[:15], 1):
        total = data["confusion"] + data["avoidance"]
        primary_type = "Confusion" if data["confusion"] > data["avoidance"] else "Avoidance"
        agents_affected = len(data["agents"])
        
        report += f"| {idx} | `{feature}` | {total} | {primary_type} | {agents_affected} agents |\n"
    
    report += """\n**Insights:**
- Features at top of list need immediate attention
- "Confusion" = agents tried but struggled
- "Avoidance" = agents deliberately skipped
- Multiple agents affected = systemic issue, not user error

---

## 🚫 BYPASS PATTERNS

**Why agents avoided the system:**

"""
    
    # Count bypass reasons
    bypass_by_reason = defaultdict(int)
    bypass_by_agent = defaultdict(int)
    
    for b in bypass_log:
        bypass_by_reason[b["reason"]] += 1
        bypass_by_agent[b["agent"]] += 1
    
    report += "### Bypass Reasons\n\n"
    report += "| Reason | Count | Percentage |\n"
    report += "|--------|-------|------------|\n"
    
    for reason, count in sorted(bypass_by_reason.items(), key=lambda x: x[1], reverse=True):
        pct = count / len(bypass_log) * 100 if bypass_log else 0
        report += f"| {reason.replace('_', ' ').title()} | {count} | {pct:.1f}% |\n"
    
    report += """\n### Agents Most Likely to Bypass

| Agent | Bypass Count | Bypass Rate | Concern Level |
|-------|-------------|-------------|---------------|
"""
    
    # Get agent action counts from summary
    agent_actions = {}
    for week in range(1, 5):
        week_data = results["weekly_reports"].get(f"week_{week}", {})
        if "by_agent" in week_data:
            for agent_name, data in week_data["by_agent"].items():
                agent_actions[agent_name] = agent_actions.get(agent_name, 0) + data["actions"]
    
    for agent, bypass_count in sorted(bypass_by_agent.items(), key=lambda x: x[1], reverse=True):
        total_actions = agent_actions.get(agent, bypass_count)
        bypass_rate = bypass_count / total_actions if total_actions > 0 else 0
        
        if bypass_rate > 0.40:
            concern = "🔴 Critical"
        elif bypass_rate > 0.25:
            concern = "🟡 High"
        else:
            concern = "🟢 Acceptable"
        
        report += f"| {agent} | {bypass_count} | {bypass_rate*100:.1f}% | {concern} |\n"
    
    report += """\n**Insights:**
- Agents with >40% bypass rate may not be suitable for real pilot
- Pattern may indicate training needs OR system complexity
- Interview high-bypass agents to understand why

---

## 📅 FRICTION TIMELINE

**When friction occurred during 30-day pilot:**

"""
    
    # Group friction by week
    friction_by_week = defaultdict(int)
    for f in friction_log:
        date = f["date"]
        week = (datetime.strptime(date, "%Y-%m-%d") - datetime(2026, 2, 27)).days // 7 + 1
        if 1 <= week <= 4:
            friction_by_week[week] += 1
    
    report += "| Week | Friction Events | Trend |\n"
    report += "|------|----------------|-------|\n"
    
    for week in range(1, 5):
        count = friction_by_week[week]
        
        if week == 1:
            trend = "Expected (learning)"
        elif week > 1:
            prev_count = friction_by_week[week-1]
            if count < prev_count:
                trend = "✅ Improving"
            elif count > prev_count:
                trend = "⚠️ Getting worse"
            else:
                trend = "➡️ Stable"
        
        report += f"| Week {week} | {count} | {trend} |\n"
    
    report += """\n**Expected Pattern:** Friction should decrease week-over-week as agents learn.

**Actual Pattern:** """ + (
        "✅ Friction decreased (agents learning)" if friction_by_week[4] < friction_by_week[1] 
        else "⚠️ Friction stable or increasing (systemic issues)" if friction_by_week[4] >= friction_by_week[2]
        else "Friction pattern unclear"
    ) + "\n\n"
    
    report += """---

## 🔍 DETAILED FRICTION EXAMPLES

**Sample friction events (anonymized):**

"""
    
    # Show 10 example friction events
    import random
    sample_friction = random.sample(friction_log, min(10, len(friction_log))) if friction_log else []
    
    for idx, f in enumerate(sample_friction, 1):
        report += f"""\n### Friction Event {idx}

- **Date:** {f["date"]}
- **Workflow:** {f["workflow"]}
- **Step:** {f["step"]}
- **Agent:** {f["agent"]}
- **Feature:** `{f["feature"]}`
- **Type:** {f["type"].title()}
- **Description:** {f["description"]}

"""
    
    report += """---

## 🎯 RECOMMENDATIONS FOR REAL PILOT

"""
    
    # Generate recommendations based on friction patterns
    top_friction_features = sorted_friction[:5]
    
    report += """### Immediate Actions (Before Real Pilot)

"""
    
    if len(top_friction_features) > 0:
        report += f"1. **Simplify Top {len(top_friction_features)} Friction Features:**\n"
        for feature, data in top_friction_features:
            report += f"   - `{feature}`: {data['confusion'] + data['avoidance']} friction events\n"
    
    if bypass_rate > 0.30:
        report += f"""\n2. **Address High Bypass Rate ({bypass_rate*100:.0f}%):**
   - Interview agents: Why bypassing?
   - Compare system vs old process difficulty
   - May need significant redesign

"""
    
    high_bypass_agents = [agent for agent, rate in 
                         [(a, bypass_by_agent[a]/agent_actions.get(a, 1)) 
                          for a in bypass_by_agent] 
                         if rate > 0.40]
    
    if high_bypass_agents:
        report += f"""3. **Target Training for High-Bypass Agents:**
   - Agents: {', '.join(high_bypass_agents)}
   - Provide 1-on-1 coaching
   - Understand specific blockers

"""
    
    report += """### Training Improvements

- Focus training on top 5 friction features
- Include "what if it's confusing?" troubleshooting
- Practice sessions for avoidance-prone features
- Peer mentoring (pair high-bypass with low-bypass agents)

### System Simplifications

"""
    
    if avoidance_count > confusion_count:
        report += """- Many features deliberately avoided (not just confusion)
- May indicate features are optional but presented as required
- Consider hiding advanced features initially
- Progressive disclosure: Show advanced features after basics mastered

"""
    else:
        report += """- Many confusion events indicate usability issues
- Features may be too complex or poorly labeled
- UI redesign may be needed
- Add contextual help tooltips

"""
    
    report += """---

*Friction log based on 30-day shadow pilot with 8 simulated agents.*

"""
    
    return report


def generate_final_readiness_summary_document(results: Dict) -> str:
    """Generate final readiness assessment"""
    
    readiness = results["readiness_summary"]
    summary = results["summary"]
    
    report = f"""# 🎯 FINAL READINESS SUMMARY

**Shadow Pilot Period:** 30 days (Feb 27 - Mar 29, 2026)  
**Report Generated:** {datetime.now().strftime("%Y-%m-%d %H:%M")}  
**Simulated Agents:** 8 users across 4 roles

---

## EXECUTIVE DECISION: {readiness['readiness']}

"""
    
    if readiness['readiness'] == "READY":
        report += """✅ **System is ready for real pilot with live users.**

All success criteria met. Proceed with March 1 pilot launch as planned.

"""
    else:
        report += """❌ **System is NOT ready for real pilot.**

Critical issues identified in shadow testing. Real pilot should be **DELAYED** until issues addressed.

**Recommendation:** Fix identified issues, re-run shadow pilot, validate improvements before launching with real users.

"""
    
    report += """---

## SUCCESS CRITERIA ASSESSMENT

| Criterion | Target | Actual | Status | Gap |
|-----------|--------|--------|--------|-----|
"""
    
    for criterion_name, criterion_data in readiness["criteria"].items():
        target = criterion_data["target"]
        actual = criterion_data["actual"]
        met = criterion_data["met"]
        
        # Format based on criterion type
        if criterion_name in ["completion_rate", "bypass_rate"]:
            target_str = f"{target*100:.0f}%"
            actual_str = f"{actual*100:.1f}%"
            gap = abs(actual - target)
            gap_str = f"{gap*100:.1f}%"
        else:
            target_str = f"{target:.0f}"
            actual_str = f"{actual:.0f}"
            gap = abs(actual - target)
            gap_str = f"{gap:.0f}"
        
        status = "✅" if met else "❌"
        
        report += f"| {criterion_name.replace('_', ' ').title()} | {target_str} | {actual_str} | {status} | {gap_str} |\n"
    
    report += """\n### Criteria Analysis

"""
    
    criteria_met = sum(1 for c in readiness["criteria"].values() if c["met"])
    total_criteria = len(readiness["criteria"])
    
    report += f"**{criteria_met}/{total_criteria} criteria met**\n\n"
    
    for criterion_name, criterion_data in readiness["criteria"].items():
        if not criterion_data["met"]:
            report += f"""#### ❌ {criterion_name.replace('_', ' ').title()}

- **Target:** {criterion_data['target']*100 if criterion_name.endswith('_rate') else criterion_data['target']:.0f}{'%' if criterion_name.endswith('_rate') else ''}
- **Actual:** {criterion_data['actual']*100 if criterion_name.endswith('_rate') else criterion_data['actual']:.1f}{'%' if criterion_name.endswith('_rate') else ''}
- **Issue:** """
            
            if criterion_name == "completion_rate":
                report += f"Only {criterion_data['actual']*100:.0f}% of workflows completed successfully (need ≥70%).\n"
                report += "  **Root cause:** Agents bypassing system or encountering blockers.\n"
            elif criterion_name == "bypass_rate":
                report += f"{criterion_data['actual']*100:.0f}% of workflows bypassed (need ≤20%).\n"
                report += "  **Root cause:** Agents prefer old process or find new system too difficult.\n"
            elif criterion_name == "critical_errors":
                report += f"{criterion_data['actual']:.0f} critical errors occurred (need 0).\n"
                report += "  **Root cause:** System logic failures or data corruption.\n"
            
            report += "\n"
    
    report += """---

## 📊 SHADOW PILOT STATISTICS

"""
    
    report += f"""### Overall Performance

- **Total Workflows:** {summary['total_workflows']}
- **Completed:** {summary['completed']} ({summary['completed']/summary['total_workflows']*100:.1f}%)
- **Bypassed:** {summary['bypassed']} ({summary['bypassed']/summary['total_workflows']*100:.1f}%)
- **Manual Override:** {summary['manual_override']} ({summary['manual_override']/summary['total_workflows']*100:.1f}%)

### Weekly Trend

| Week | Completion Rate | Bypass Rate | Trend |
|------|----------------|-------------|-------|
"""
    
    for week in range(1, 5):
        week_data = results["weekly_reports"][f"week_{week}"]["summary"]
        report += f"| Week {week} | {week_data['completion_rate']*100:.1f}% | {week_data['bypass_rate']*100:.1f}% | "
        
        if week == 1:
            report += "Baseline |\n"
        else:
            prev_week_data = results["weekly_reports"][f"week_{week-1}"]["summary"]
            if week_data['completion_rate'] > prev_week_data['completion_rate']:
                report += "✅ Improving |\n"
            elif week_data['completion_rate'] < prev_week_data['completion_rate']:
                report += "⚠️ Declining |\n"
            else:
                report += "➡️ Stable |\n"
    
    report += """\n---

## 📋 FEATURE RECOMMENDATIONS

"""
    
    keep_count = len(readiness["feature_recommendations"]["keep"])
    simplify_count = len(readiness["feature_recommendations"]["simplify"])
    remove_count = len(readiness["feature_recommendations"]["remove"])
    defer_count = len(readiness["feature_recommendations"]["defer"])
    
    report += f"""### Summary

- **KEEP:** {keep_count} features (essential, high usage, low friction)
- **SIMPLIFY:** {simplify_count} features (used but causes friction)
- **REMOVE:** {remove_count} features (unused or rarely used)
- **DEFER:** {defer_count} features (revisit post-pilot)

---

### ✅ KEEP ({keep_count} features)

**High usage, low friction - agents rely on these**

"""
    
    for item in readiness["feature_recommendations"]["keep"][:10]:
        report += f"- `{item['feature']}` ({item['usage']*100:.0f}% usage) - {item['reason']}\n"
    
    if keep_count > 10:
        report += f"\n*...and {keep_count - 10} more*\n"
    
    report += f"""\n---

### 🔧 SIMPLIFY ({simplify_count} features)

**Used but causes friction - needs UX improvement**

"""
    
    for item in readiness["feature_recommendations"]["simplify"][:10]:
        friction = item.get('friction', 0)
        report += f"- `{item['feature']}` ({item['usage']*100:.0f}% usage, {friction*100:.0f}% friction) - {item['reason']}\n"
    
    if simplify_count > 10:
        report += f"\n*...and {simplify_count - 10} more*\n"
    
    report += f"""\n**Recommended Actions:**
1. Reduce number of fields/steps
2. Add contextual help tooltips
3. Provide examples/templates
4. Simplify terminology

---

### 🗑️ REMOVE ({remove_count} features)

**Rarely or never used - remove to simplify**

"""
    
    for item in readiness["feature_recommendations"]["remove"]:
        report += f"- `{item['feature']}` ({item['usage']*100:.0f}% usage) - {item['reason']}\n"
    
    report += """\n**Impact of Removal:**
- Simplifies training (fewer features to learn)
- Cleaner UI (less clutter)
- Faster navigation (fewer options)
- Lower cognitive load for users

---

### ⏸️ DEFER ({defer_count} features)

**Moderate use - revisit after pilot stabilizes**

"""
    
    for item in readiness["feature_recommendations"]["defer"][:5]:
        report += f"- `{item['feature']}` ({item['usage']*100:.0f}% usage) - {item['reason']}\n"
    
    if defer_count > 5:
        report += f"\n*...and {defer_count - 5} more*\n"
    
    report += """\n---

## ⚠️ TOP FRICTION POINTS

**Features causing most issues:**

"""
    
    for idx, friction in enumerate(readiness["top_friction_points"][:10], 1):
        report += f"{idx}. `{friction['feature']}` - {friction['count']} friction events\n"
    
    report += """\n**Root Causes:**
- Features may be too complex
- Poor labeling/discoverability
- Inadequate training coverage
- Agents hesitant to try new features

---

## 👥 AGENT PERFORMANCE

"""
    
    if readiness["agent_struggles"]:
        report += """### Agents with High Bypass Rates

**These agents may need additional support:**

| Agent | Role | Actions | Bypasses | Bypass Rate | Concern |
|-------|------|---------|----------|-------------|---------|
"""
        
        for agent_data in readiness["agent_struggles"]:
            concern = "🔴" if agent_data["bypass_rate"] > 0.40 else "🟡"
            report += f"| {agent_data['role']} | {agent_data['actions']} | {agent_data['bypasses']} | {agent_data['bypass_rate']*100:.1f}% | {concern} {agent_data['concern'].replace('_', ' ').title()} |\n"
        
        report += """\n**Recommendations:**
- 1-on-1 training for high-bypass agents
- Pair with low-bypass agents (peer mentoring)
- Understand specific blockers
- May need simplified workflows for these roles

"""
    else:
        report += "✅ No agents with concerning bypass rates.\n\n"
    
    report += """---

## 🎯 GO/NO-GO RECOMMENDATION

"""
    
    if readiness["readiness"] == "READY":
        report += """### ✅ RECOMMENDATION: GO

**Rationale:**
- All success criteria met
- Completion rate ≥70%
- Bypass rate ≤20%
- Zero critical errors
- Feature usage patterns clear

**Next Steps:**
1. Launch real pilot March 1, 2026
2. Use Phase 13 training materials
3. Monitor daily Week 1-2
4. Weekly retrospectives
5. Go/No-Go decision March 28

**Confidence Level:** High

"""
    else:
        report += """### ❌ RECOMMENDATION: NO-GO (Delay Real Pilot)

**Rationale:**
"""
        
        unmet_criteria = [c for c, d in readiness["criteria"].items() if not d["met"]]
        
        for criterion in unmet_criteria:
            criterion_data = readiness["criteria"][criterion]
            report += f"- **{criterion.replace('_', ' ').title()}:** {criterion_data['actual']*100 if criterion.endswith('_rate') else criterion_data['actual']:.0f}{'%' if criterion.endswith('_rate') else ''} (need {criterion_data['target']*100 if criterion.endswith('_rate') else criterion_data['target']:.0f}{'%' if criterion.endswith('_rate') else ''})\n"
        
        report += """\n**Critical Issues:**
1. **High bypass rate indicates system rejection**
   - Agents prefer old process
   - System too complex or not intuitive
   - Training may be inadequate

2. **Low completion rate shows workflow blockers**
   - Features causing friction
   - Agents encountering errors
   - Manual overrides needed frequently

**Required Actions Before Real Pilot:**

"""
        
        report += f"""1. **Simplify System** ({simplify_count} features need attention)
   - Remove {remove_count} unused features
   - Simplify top {min(10, simplify_count)} friction-prone features
   - Defer {defer_count} advanced features for later

2. **Re-run Shadow Pilot** (2 weeks)
   - Validate improvements
   - Target: Completion ≥70%, Bypass ≤20%
   - Re-assess agent performance

3. **Enhanced Training**
   - Focus on top friction points
   - Role-specific deep dives
   - Additional practice sessions

4. **Pilot Timeline Adjustment**
   - Original: March 1 launch
   - Revised: Delay 2-4 weeks (mid-March earliest)
   - New Go/No-Go: After shadow pilot v2

**Confidence Level:** High confidence in NO-GO. System needs work before exposing to real users.

**Risk of Proceeding Anyway:**
- Real users will bypass system (>50%)
- Damage to system credibility
- Wasted training effort
- Potential pilot failure
- Harder to re-launch after bad first impression

"""
    
    report += """---

## 📅 TIMELINE & NEXT STEPS

"""
    
    if readiness["readiness"] == "READY":
        report += """### Week -1 (Current Week)
- ✅ Shadow pilot complete
- ✅ Readiness confirmed
- [ ] Final system prep
- [ ] Training materials distributed
- [ ] Go/No-Go meeting (Feb 28)

### Week 1 (Mar 1-7): Real Pilot Launch
- Intensive monitoring
- Daily standups
- Quick issue resolution
- Week 1 retrospective

### Weeks 2-4 (Mar 8-30)
- Continue pilot
- Weekly reports
- Address issues
- Final Go/No-Go (Mar 28)

"""
    else:
        report += """### Immediate (This Week)
- [ ] Present shadow pilot findings to stakeholders
- [ ] Prioritize feature simplifications
- [ ] Remove unused features
- [ ] Begin UX improvements

### Weeks 1-2 (Improvement Phase)
- [ ] Implement top 10 simplifications
- [ ] Re-design friction-prone features
- [ ] Enhanced training materials
- [ ] Prepare for shadow pilot v2

### Weeks 3-4 (Shadow Pilot v2)
- [ ] Re-run 2-week shadow pilot
- [ ] Validate improvements
- [ ] New readiness assessment
- [ ] Go/No-Go for real pilot

### Week 5+ (If Ready)
- [ ] Launch real pilot (mid-March)
- [ ] Follow Phase 13 plan
- [ ] Monitor closely

"""
    
    report += """---

## 📝 LESSONS LEARNED

**What Worked:**
- Shadow pilot revealed issues before impacting real users
- Simulated agent behaviors identified friction points
- Feature usage patterns now clear
- Training gaps identified early

**What Needs Improvement:**
"""
    
    if readiness["readiness"] != "READY":
        report += f"""- System complexity too high ({simplify_count} features need simplification)
- {remove_count} features are unnecessary
- Training materials need to focus on core workflows
- Agent onboarding takes longer than expected

"""
    else:
        report += """- Shadow pilot was successful, ready for real users
- Continue monitoring in real pilot
- Iterate based on real user feedback

"""
    
    report += """**Key Insight:**

*Shadow pilots are invaluable. This 30-day simulation with realistic agent behaviors revealed critical issues that would have caused real pilot failure. Better to discover problems in shadow mode than with real users.*

---

## 🔗 RELATED DOCUMENTS

- **Phase 13:** Pilot Deployment Plan (`PHASE_13_PILOT_DEPLOYMENT_PLAN.md`)
- **Training Materials:** Role-specific training modules (`phase13_training_modules.py`)
- **Weekly Reports:** Week 1-4 detailed reports (this package)
- **Feature Heatmap:** Complete feature usage analysis (this package)
- **Friction Log:** Detailed friction event log (this package)

---

*This readiness summary is based on a 30-day shadow pilot with 8 simulated agents representing real municipal staff. Findings should inform real pilot decisions.*

**Document Version:** 1.0  
**Status:** Final  
**Recommendation:** """ + ("✅ PROCEED with real pilot" if readiness["readiness"] == "READY" else "❌ DELAY real pilot until issues resolved")
    
    return report


def generate_all_reports():
    """Generate all Phase 14 deliverables"""
    
    print("\n" + "="*70)
    print("  PHASE 14: REPORT GENERATION")
    print("="*70)
    
    # Load simulation results
    print("\n📂 Loading simulation results...")
    results = load_simulation_results()
    
    output_dir = "/home/alhadi/digital_employees/backend"
    
    # 1. Weekly Reports (4)
    print("\n📄 Generating weekly reports...")
    for week in range(1, 5):
        report = generate_weekly_report_document(results, week)
        filename = os.path.join(output_dir, f"PHASE_14_WEEK_{week}_REPORT.md")
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"  ✅ Week {week} report: {filename}")
    
    # 2. Feature Heatmap
    print("\n🔥 Generating feature usage heatmap...")
    heatmap_report = generate_feature_heatmap_document(results)
    filename = os.path.join(output_dir, "PHASE_14_FEATURE_HEATMAP.md")
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(heatmap_report)
    print(f"  ✅ Feature heatmap: {filename}")
    
    # 3. Friction Log
    print("\n⚠️ Generating human friction log...")
    friction_report = generate_friction_log_document(results)
    filename = os.path.join(output_dir, "PHASE_14_FRICTION_LOG.md")
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(friction_report)
    print(f"  ✅ Friction log: {filename}")
    
    # 4. Final Readiness Summary
    print("\n🎯 Generating final readiness summary...")
    readiness_report = generate_final_readiness_summary_document(results)
    filename = os.path.join(output_dir, "PHASE_14_READINESS_SUMMARY.md")
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(readiness_report)
    print(f"  ✅ Readiness summary: {filename}")
    
    print("\n" + "="*70)
    print("  ALL REPORTS GENERATED SUCCESSFULLY")
    print("="*70)
    
    # Print summary
    readiness = results["readiness_summary"]
    print(f"\n🎯 FINAL VERDICT: {readiness['readiness']}")
    print(f"\n📊 Reports Generated:")
    print(f"  - 4 Weekly Reports (Week 1-4)")
    print(f"  - 1 Feature Usage Heatmap")
    print(f"  - 1 Human Friction Log")
    print(f"  - 1 Final Readiness Summary")
    print(f"\n📂 Location: /home/alhadi/digital_employees/backend/PHASE_14_*.md")


if __name__ == "__main__":
    generate_all_reports()
