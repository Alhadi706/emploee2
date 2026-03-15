# 📊 PHASE 20A-1: MUNICIPAL & ORGANIZATION EXECUTIVE DASHBOARDS

## تصميم داشبوردات القيادة التنفيذية

**التاريخ:** 27 فبراير 2026  
**النطاق:** Municipality / Authority / Organization Leadership  
**المستخدمون:** Mayor, Chairman, General Manager, Director  

---

## 🎯 الفلسفة الأساسية

### من "مراقبة العمليات" إلى "قرارات استراتيجية"

```
❌ WRONG APPROACH (Operational Monitoring):
   - 500 metric tiles
   - Real-time graphs updating every second
   - Technical jargon everywhere
   - Equal weight to everything
   
✅ RIGHT APPROACH (Strategic Decision):
   - 5-7 key insights
   - "What needs my attention NOW?"
   - Executive language
   - Risk-weighted prioritization
```

### القاعدة الذهبية

> **"If everything is urgent, nothing is urgent"**
> 
> Executive dashboard = Filter noise, amplify signal

---

## 🗺️ التصميم المرئي (GIS-First)

### الشاشة الرئيسية: الخريطة

```
┌─────────────────────────────────────────────────────────────────┐
│  🌍 MAP (70% of screen)                                         │
│  ════════════════════════════════════════════════════════════   │
│                                                                 │
│     [Municipality Boundary]                                     │
│                                                                 │
│      🔴 Fire detected (2 hours ago)                            │
│      🟠 Construction violation (expanding - 3 detections)       │
│      🟡 Maintenance overdue (30 days)                           │
│      🔵 Project on track                                        │
│                                                                 │
│  Color coding:                                                  │
│    🔴 Red    = Tier 1 alert (immediate action)                 │
│    🟠 Orange = Tier 2 escalating (monitor closely)             │
│    🟡 Yellow = Delayed/overdue (schedule action)               │
│    🟢 Green  = On track (no action needed)                     │
│    🔵 Blue   = Informational                                    │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│  📋 EXECUTIVE SUMMARY (30% sidebar - right)                     │
│  ═══════════════════════════════════════════════════════════   │
│                                                                 │
│  🚨 NEEDS ACTION NOW (Today)                                    │
│  ─────────────────────────────────────                         │
│  • 2 Tier 1 environmental alerts                               │
│  • 1 critical budget overrun (95%)                             │
│  • 5 overdue SLA breaches (>30 days)                           │
│                                                                 │
│  📊 OPERATIONAL HEALTH                                          │
│  ─────────────────────────────────────                         │
│  • Work orders: 15 overdue / 45 active                         │
│  • Asset health: 85% operational                               │
│  • Budget: 72% consumed (68% time elapsed) ✓                   │
│                                                                 │
│  🎯 THIS WEEK PRIORITIES                                        │
│  ─────────────────────────────────────                         │
│  1. Respond to fire alert (East District)                      │
│  2. Approve emergency procurement                              │
│  3. Review Q1 budget reallocations                             │
│  4. Sign off on stalled project restart                        │
│  5. Address 3 escalated citizen complaints                     │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### مبدأ التصميم: Glanceable Intelligence

```
Executive opens dashboard at 8:00 AM:

WITHIN 5 SECONDS, they should know:
  ✓ Are there any emergencies? (Red dots on map)
  ✓ What needs my decision today? (Top 3 items)
  ✓ Is the organization healthy? (3 health scores)

WITHIN 30 SECONDS, they should understand:
  ✓ Why something needs attention (drill-down)
  ✓ Who is responsible
  ✓ What are the options

WITHIN 2 MINUTES, they should act:
  ✓ Approve/reject decision
  ✓ Escalate to deputy
  ✓ Schedule meeting
  ✓ Request more details
```

---

## 📊 المؤشرات الرئيسية (Executive KPIs)

### المستوى 1: صحة المؤسسة (3 مؤشرات فقط)

```python
EXECUTIVE_HEALTH_SCORE = {
    # 1. OPERATIONAL HEALTH (0-100)
    "operational": {
        "weight": 40,
        "components": {
            "asset_availability": 0.3,      # % assets operational
            "sla_compliance": 0.3,          # % work orders on time
            "service_continuity": 0.4,      # Uptime of critical services
        },
        "thresholds": {
            "excellent": 90,  # Green
            "good": 75,       # Light green
            "warning": 60,    # Yellow
            "critical": 50,   # Red
        }
    },
    
    # 2. FINANCIAL HEALTH (0-100)
    "financial": {
        "weight": 35,
        "components": {
            "budget_discipline": 0.4,       # Consumption aligned with time
            "payment_timeliness": 0.3,      # Invoices paid on time
            "reserve_adequacy": 0.3,        # Available budget buffer
        },
        "thresholds": {
            "excellent": 85,
            "good": 70,
            "warning": 55,
            "critical": 40,
        }
    },
    
    # 3. RISK EXPOSURE (0-100, higher = lower risk)
    "risk": {
        "weight": 25,
        "components": {
            "environmental_alerts": 0.4,    # Tier 1/2 active alerts
            "compliance_issues": 0.3,       # Violations, legal issues
            "operational_failures": 0.3,    # Critical asset breakdowns
        },
        "thresholds": {
            "low_risk": 80,       # Green (few issues)
            "moderate_risk": 60,  # Yellow
            "high_risk": 40,      # Orange
            "critical_risk": 20,  # Red
        }
    },
}

# OVERALL SCORE = weighted average of 3 components
overall_health = (
    operational * 0.40 +
    financial * 0.35 +
    risk * 0.25
)
```

### المستوى 2: مؤشرات القرار (Decision KPIs)

| KPI | What It Tells | Good Range | Action Trigger |
|-----|---------------|------------|----------------|
| **Tier 1 Alerts (active)** | Environmental crimes in progress | 0 | > 0 (immediate action) |
| **Tier 2 Escalations (this week)** | Growing threats | 0-2 | > 3 (review priorities) |
| **Critical Budget Overruns** | Financial discipline breakdown | 0 | > 0 (freeze spending) |
| **Overdue Work Orders (>30 days)** | Service delivery failure | 0-5 | > 10 (resource review) |
| **SLA Breaches (this month)** | Citizen service quality | <5% | >15% (process audit) |
| **Assets in Critical Condition** | Infrastructure collapse risk | 0-2% | >5% (capital injection) |
| **Project Delays (>3 months)** | Execution capacity | 0-10% | >25% (PMO intervention) |
| **Stalled Approvals (>7 days)** | Bureaucracy bottleneck | 0 | > 5 (delegation review) |

### المستوى 3: مؤشرات الأداء (Performance Tracking)

```
QUARTERLY TRENDS (Line charts, not real-time):

1. Budget Execution Rate
   - Target: 25% / 50% / 75% / 100% per quarter
   - Actual: Track vs target
   - Alert if deviation > 10%

2. Service Response Time (Average)
   - Emergency: <2 hours target
   - Urgent: <24 hours target
   - Normal: <7 days target

3. Asset Utilization
   - % time operational vs downtime
   - Benchmark: 95% target

4. Environmental Incidents
   - Count per quarter
   - Target trend: Decreasing
```

---

## 🎭 الأدوار والصلاحيات

### Mayor / Municipal Chairman

**View Scope:** Entire municipality boundary

**Key Questions:**
- Are citizens safe? (Environmental alerts, service failures)
- Are we financially sound? (Budget health)
- Are projects delivering? (On time, on budget)
- What will the media ask about? (Reputation risks)

**Actions Available:**
- Approve emergency spending
- Prioritize resource allocation
- Escalate to ministry (if needed)
- Publish public statement

**Data Filters:**
```python
MAYOR_VIEW = {
    "geographic_scope": "municipality_boundary",
    "time_horizon": "today + this_week + this_month",
    "alert_filter": ["tier_1", "tier_2"],  # No Tier 3 noise
    "financial_threshold": "critical_only",  # >90% consumed
    "aggregation_level": "district",  # Not individual assets
}
```

---

### Water Authority Director / Utility Manager

**View Scope:** Authority jurisdiction + assets

**Key Questions:**
- Is water supply secure? (Reservoir levels, pipeline integrity)
- Are there contamination risks? (Water quality alerts)
- Is distribution reliable? (Pump stations, network pressure)
- Are we meeting service standards? (SLA compliance)

**Actions Available:**
- Dispatch emergency repair teams
- Activate backup systems
- Issue water quality advisories
- Request capital budget for replacements

**Data Filters:**
```python
WATER_AUTHORITY_VIEW = {
    "geographic_scope": "service_area",
    "asset_filter": ["water_network", "pumps", "reservoirs", "treatment_plants"],
    "alert_filter": ["water_pollution", "water_loss", "infrastructure_failure"],
    "time_horizon": "today + this_week",
}
```

---

### Oil/Gas Company Director

**View Scope:** Pipeline routes + facilities + safety zones

**Key Questions:**
- Are pipelines safe? (Fire proximity, excavation alerts)
- Is production on target? (Facility uptime)
- Are we compliant? (Environmental regulations, safety audits)
- What's the financial performance? (Budget vs target)

**Actions Available:**
- Shutdown pipeline sections (emergency)
- Deploy security patrols
- Approve maintenance expenditures
- Report to regulator (if incident)

**Data Filters:**
```python
OIL_GAS_VIEW = {
    "geographic_scope": "infrastructure_corridor",
    "buffer_zones": ["2km_around_pipelines", "5km_around_facilities"],
    "alert_filter": ["fire", "excavation", "intrusion"],
    "asset_filter": ["pipelines", "stations", "storage"],
    "time_horizon": "real_time + this_week",  # More urgent
}
```

---

## 🔄 الفرق عن الداشبوردات الأخرى

### Executive vs Ministry Dashboard

| Aspect | Executive (Municipality) | Ministry (Sector Oversight) |
|--------|-------------------------|---------------------------|
| **Geographic Scope** | Single municipality | All municipalities in region |
| **Mindset** | "Fix my problems" | "Which municipality needs help?" |
| **Time Horizon** | Today + This week | This month + This quarter |
| **Aggregation** | District level | Municipality comparison |
| **Action Authority** | Direct execution | Policy + resource allocation |
| **Alert Filter** | Tier 1 + Tier 2 only | All tiers (pattern analysis) |
| **Financial View** | My budget health | Cross-municipality budget comparison |
| **Success Metric** | Operational uptime | Development progress across region |

**Example Difference:**

```
SAME DATA SOURCE: Fire detected in Municipality A

Executive Dashboard (Mayor of A):
  🔴 TIER 1 ALERT: Fire 800m from residential area
  📍 Location: District 3, Grid X34Y56
  ⏱️ Detected: 45 minutes ago
  👤 Action: Fire brigade dispatched, evacuate 200 residents
  📞 Call: Civil Defense (990)
  
Ministry Dashboard (Regional Governor):
  🟠 Municipality A: 1 active fire alert (45 min old)
  📊 Comparison: A=1, B=0, C=0, D=2 fires this month
  📈 Trend: Municipality D has recurring fire pattern (investigate)
  💡 Action: Allocate fire trucks from B to D (preventive)
```

---

### Executive vs Operational Dashboard

| Aspect | Executive | Operational (Field Staff) |
|--------|-----------|------------------------|
| **User** | Mayor, Director | Engineer, Technician |
| **Question** | "What needs my decision?" | "What's my task today?" |
| **Update Frequency** | Hourly / Daily | Real-time / Every 5 min |
| **Detail Level** | Summary + drill-down | Full technical details |
| **Metrics** | 5-10 KPIs | 50+ technical parameters |
| **Map Style** | Strategic overview | Work order locations |
| **Notifications** | Critical only (SMS/Call) | All assignments (App/Email) |

**Example:**

```
OPERATIONAL VIEW (Maintenance Supervisor):
  Work Order #WO-2024-1234
  Asset: Water Pump #P-456
  Problem: Motor overheating (87°C, normal 60°C)
  Priority: Urgent
  Parts needed: Motor bearing, coolant
  Estimated time: 4 hours
  Assigned to: Technician Ahmed
  
EXECUTIVE VIEW (Water Authority Director):
  District 5: 1 critical pump offline (affects 5,000 residents)
  Backup: Activated (service continuity maintained)
  Repair: In progress (ETA 4 hours)
  Risk: Low (backup operational)
  ✅ No action needed (team handling)
```

---

## 📱 واجهة المستخدم (UI Wireframe)

### Desktop View (Primary)

```
┌────────────────────────────────────────────────────────────────────┐
│ 🏛️ Municipality Dashboard          👤 Mayor Abdullah    🔔 3 alerts│
├────────────────────────────────────────────────────────────────────┤
│                                                                    │
│  🗺️ MAP VIEW (Clickable)                     │  📊 RIGHT PANEL   │
│  ═══════════════════════════                 │  ═══════════════   │
│                                               │                    │
│    [Zoom controls]                            │  🚨 ACTION TODAY   │
│    [Layer toggles]                            │  ──────────────   │
│      ☑ Tier 1 Alerts                         │  • Fire (2hr ago)  │
│      ☑ Tier 2 Alerts                         │  • Budget overrun  │
│      ☐ Tier 3 (hidden)                       │  • 5 SLA breaches  │
│      ☑ Critical Assets                       │                    │
│      ☑ Projects                              │  [View All] button │
│                                               │                    │
│    🔴 [Fire marker]                          │  ────────────────  │
│    🟠 [Construction marker]                  │                    │
│    🟡 [Overdue maintenance]                  │  📈 HEALTH SCORES  │
│    🔵 [Active project]                       │  ──────────────   │
│                                               │  Operational  85%  │
│    [Click any marker → Detail card]          │  ████████░░ 🟢     │
│                                               │                    │
│                                               │  Financial    78%  │
│                                               │  ███████░░░ 🟡     │
│                                               │                    │
│                                               │  Risk         92%  │
│                                               │  █████████░ 🟢     │
│                                               │                    │
│                                               │  ────────────────  │
│                                               │                    │
│                                               │  🎯 THIS WEEK      │
│                                               │  ──────────────   │
│                                               │  1. Fire response  │
│                                               │  2. Emergency buy  │
│                                               │  3. Budget review  │
│                                               │  4. Project sign   │
│                                               │  5. Complaints     │
│                                               │                    │
├────────────────────────────────────────────────────────────────────┤
│  📊 BOTTOM METRICS BAR                                             │
│  ═══════════════════════════════════════════════════════════════   │
│                                                                    │
│  Work Orders: 15 ⚠️ | Budget: 72% ✓ | Projects: 8 active | SLA: 92%│
│                                                                    │
└────────────────────────────────────────────────────────────────────┘
```

### Mobile View (Secondary)

```
┌──────────────────────────┐
│ 🏛️ Dashboard     🔔 3    │
├──────────────────────────┤
│                          │
│  🚨 URGENT (swipe →)     │
│  ═══════════════════════ │
│                          │
│  🔴 Fire Alert           │
│  East District, 2hr ago  │
│  [Details] [Call FD]     │
│  ─────────────────────── │
│                          │
│  🟠 Budget Overrun       │
│  Road Dept (95%)         │
│  [Details] [Freeze]      │
│  ─────────────────────── │
│                          │
│  🟡 SLA Breaches         │
│  5 overdue >30 days      │
│  [Details] [Assign]      │
│                          │
├──────────────────────────┤
│                          │
│  📈 HEALTH               │
│  ═══════                 │
│  Operational    85% 🟢   │
│  Financial      78% 🟡   │
│  Risk           92% 🟢   │
│                          │
├──────────────────────────┤
│                          │
│  [🗺️ Map] [📊 Reports]  │
│                          │
└──────────────────────────┘
```

---

## 🔔 نظام التنبيهات (Alert Routing)

### Tier 1 → Executive (Always)

```python
TIER_1_ROUTING = {
    "channels": ["sms", "call", "mobile_push", "dashboard_badge"],
    "recipients": [
        "mayor",
        "deputy_mayor",
        "operations_director",
    ],
    "escalation": {
        "if_no_response_15min": "call_again",
        "if_no_response_30min": "escalate_to_ministry",
    },
    "dashboard_behavior": {
        "popup_modal": True,     # Force attention
        "sound_alert": True,
        "bypass_quiet_mode": True,
    }
}
```

### Tier 2 → Executive (Conditional)

```python
TIER_2_ROUTING = {
    "channels": ["dashboard_badge", "mobile_push", "email"],
    "recipients": [
        "operations_director",   # Always
        "mayor",                 # Only if escalation_level >= 2
    ],
    "dashboard_behavior": {
        "highlight_on_map": True,
        "add_to_action_list": True,
        "no_popup": True,        # Don't interrupt
    },
    "daily_digest": True,        # Include in morning briefing
}
```

### Tier 3 → Analysts (Not Executive)

```python
TIER_3_ROUTING = {
    "channels": ["email_weekly_digest"],
    "recipients": ["analysts", "planners"],
    "dashboard_behavior": {
        "hidden_by_default": True,  # Executive doesn't see
        "available_on_demand": True, # Can toggle layer on
    }
}
```

---

## 🎨 لوحة الألوان (Color Palette)

### الأولوية (Priority Colors)

```css
:root {
  --tier-1-critical: #FF0000;      /* Red - Environmental crime */
  --tier-2-high: #FF8C00;          /* Dark orange - Escalating */
  --tier-3-analytical: #4682B4;    /* Steel blue - Routine */
  
  --overdue-critical: #DC143C;     /* Crimson - >30 days */
  --overdue-warning: #FFA500;      /* Orange - 7-30 days */
  --due-soon: #FFD700;             /* Gold - Next 7 days */
  
  --on-track: #32CD32;             /* Lime green */
  --completed: #228B22;            /* Forest green */
}
```

### الصحة (Health Colors)

```css
:root {
  --health-excellent: #00C851;     /* Green - 90-100% */
  --health-good: #7CB342;          /* Light green - 75-89% */
  --health-warning: #FFC107;       /* Amber - 60-74% */
  --health-poor: #FF5722;          /* Deep orange - 40-59% */
  --health-critical: #F44336;      /* Red - <40% */
}
```

---

## 📄 ملخص التصميم

### 5 مبادئ أساسية

1. **Map First, Metrics Second**
   - الخريطة هي الشاشة الرئيسية
   - المؤشرات في sidebar (لا تحجب الخريطة)

2. **Signal, Not Noise**
   - Tier 1/2 only (hide Tier 3 by default)
   - Top 5 priorities (not top 500)

3. **Glanceable Decision Support**
   - 5 seconds → know if emergency
   - 30 seconds → understand context
   - 2 minutes → take action

4. **Role-Appropriate Authority**
   - Mayor → municipality-wide
   - Authority Director → sector-specific
   - No access to irrelevant data

5. **Mobile-Ready**
   - Critical alerts on phone
   - Full dashboard on desktop
   - Responsive design

---

## ✅ قائمة التحقق

- [x] تعريف الفلسفة (strategic vs operational)
- [x] تصميم الشاشة الرئيسية (map + sidebar)
- [x] تحديد KPIs الأساسية (3 health scores)
- [x] تعريف الأدوار (Mayor, Authority Director, etc.)
- [x] الفرق عن dashboards أخرى (Ministry, Operational)
- [x] واجهة المستخدم (Desktop + Mobile)
- [x] نظام التنبيهات (Tier 1/2/3 routing)
- [x] لوحة الألوان (Priority + Health)

---

**Next Steps:**
- Phase 20A-2: KPIs & Data Queries (SQL implementation)
- Phase 20A-3: Daily Briefing Example (1-page report)

**Document Version**: 1.0  
**Status**: ✅ Design Complete
