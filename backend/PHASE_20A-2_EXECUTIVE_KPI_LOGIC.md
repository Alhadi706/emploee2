# 📊 PHASE 20A-2: EXECUTIVE KPI LOGIC & DECISION RULES

## منطق المؤشرات التنفيذية

**التاريخ:** 27 فبراير 2026  
**الهدف:** تفصيل منطق حساب المؤشرات الثلاثة الرئيسية  
**التركيز:** المنطق وليس الكود، القرار وليس التقنية

---

## 🎯 الفلسفة: من البيانات إلى القرار

```
RAW DATA                  COMPONENTS              KPI              DECISION
════════                  ══════════              ═══              ════════

Work orders (500)    →   Asset Availability  →                →  "Operations
Assets (2000)             SLA Compliance         Operational      healthy,
Service logs             Service Continuity      Health: 85%      no action"
Downtime events                                      🟢
                              ↓
                         Weighted Average
                         (40% + 30% + 30%)


Budget records       →   Budget Discipline   →                →  "Some budget
Expenses (5000)           Payment Timeliness     Financial        concerns,
Invoices                  Reserve Adequacy       Health: 78%      monitor
Allocations                                          🟡           closely"
                              ↓
                         Weighted Average
                         (40% + 30% + 30%)


Tier 1 alerts        →   Environmental       →                →  "Low risk,
Violations                Compliance             Risk             continue
Asset failures            Operational Fail.      Exposure: 92%   monitoring"
Legal issues                                         🟢
                              ↓
                         Inverse Score
                         (fewer issues = higher score)
```

---

## 📊 المؤشر الأول: OPERATIONAL HEALTH (صحة العمليات)

### السؤال الأساسي

> **"هل المؤسسة تقدم خدماتها بكفاءة؟"**

### المكونات (Components)

```
OPERATIONAL HEALTH = 
    Asset Availability      × 30% +
    SLA Compliance          × 30% +
    Service Continuity      × 40%
    
Total weight = 100%
Range: 0-100 (higher = better)
```

---

### Component 1: Asset Availability (توفر الأصول)

**Definition:** نسبة الأصول التشغيلية من إجمالي الأصول الحرجة

**Data Sources:**
- `operations_core.assets` table
- Filter: `status IN ('operational', 'standby')`
- Exclude: `status = 'decommissioned'`

**Calculation Logic:**

```
Step 1: Count critical assets
  Total assets = COUNT(*) WHERE status != 'decommissioned'
  Operational = COUNT(*) WHERE status IN ('operational', 'standby')

Step 2: Calculate percentage
  Availability % = (Operational / Total) × 100

Step 3: Adjust for criticality
  If asset.criticality = 'critical':
    Weight × 3  (critical assets count 3×)
  
  If asset.criticality = 'high':
    Weight × 2
  
  If asset.criticality = 'medium':
    Weight × 1
  
  If asset.criticality = 'low':
    Weight × 0.5

Example:
  10 critical pumps operational / 12 total = 83% basic
  → Weighted: (10×3) / (12×3) = 30/36 = 83%
  
  But if 2 offline pumps are "critical":
  → Impact is 3× worse than losing "low" criticality asset
```

**Thresholds:**

| Score | Color | Meaning | Action |
|-------|-------|---------|--------|
| 95-100% | 🟢 Green | Excellent | Continue monitoring |
| 85-94% | 🟡 Yellow | Acceptable | Schedule preventive maintenance |
| 70-84% | 🟠 Orange | Concerning | Review maintenance backlog |
| <70% | 🔴 Red | Critical | Emergency resource allocation |

**Entity-Specific Adjustments:**

```
MUNICIPALITY:
  - Focus: Roads, streetlights, parks, public buildings
  - Critical assets: Water network, traffic signals, emergency vehicles
  - Threshold relaxed: 90% acceptable (many non-critical assets)

WATER AUTHORITY:
  - Focus: Pumps, pipelines, treatment plants, reservoirs
  - Critical assets: ALL (water is essential service)
  - Threshold strict: 98% expected (high redundancy)

OIL/GAS COMPANY:
  - Focus: Pipelines, stations, storage, safety systems
  - Critical assets: Safety equipment, leak detection, fire suppression
  - Threshold strict: 99% expected (safety-critical)
```

---

### Component 2: SLA Compliance (الالتزام بمستوى الخدمة)

**Definition:** نسبة Work Orders المنجزة في الوقت المحدد

**Data Sources:**
- `operations_core.work_orders`
- `scheduled_start_date` vs `actual_completion_date`

**Calculation Logic:**

```
Step 1: Filter work orders (last 90 days)
  Completed = WHERE status = 'completed'
  
Step 2: Calculate delay
  For each work order:
    Delay = actual_completion_date - scheduled_start_date
    
    If delay <= 0: On time ✓
    If delay 1-7 days: Minor delay (0.5 penalty)
    If delay 8-30 days: Major delay (1.0 penalty)
    If delay >30 days: Critical delay (2.0 penalty)

Step 3: Calculate compliance
  On-time count = COUNT(delay <= 0)
  SLA Compliance % = (On-time / Total completed) × 100
  
Step 4: Adjust for priority
  Emergency work orders:
    Target: <4 hours → Weight × 5
  
  Urgent:
    Target: <24 hours → Weight × 3
  
  High:
    Target: <7 days → Weight × 2
  
  Normal:
    Target: <30 days → Weight × 1

Example:
  100 work orders completed:
    - 20 emergency (18 on-time) = 90% × 5 weight = 450 points
    - 30 urgent (25 on-time) = 83% × 3 weight = 250 points
    - 50 normal (40 on-time) = 80% × 1 weight = 40 points
  
  Weighted average = (450 + 250 + 40) / (100 + 90 + 50) = 740/240 = ~86%
```

**Thresholds:**

| Score | Color | Meaning | Action |
|-------|-------|---------|--------|
| 90-100% | 🟢 Green | Excellent delivery | Continue current practices |
| 75-89% | 🟡 Yellow | Some delays | Review resource allocation |
| 60-74% | 🟠 Orange | Consistent delays | Increase staffing/budget |
| <60% | 🔴 Red | Service failure | Process audit required |

**Entity-Specific Adjustments:**

```
MUNICIPALITY:
  - Citizen-facing SLAs (visible performance)
  - Minor delays acceptable (bureaucracy, approvals)
  - Threshold: 80% green (realistic for public sector)
  - Priority: Emergency response (fire, water breaks)

WATER AUTHORITY:
  - Service continuity is critical (health/safety)
  - No tolerance for water supply interruption
  - Threshold: 95% green (essential service)
  - Priority: Emergency repairs (leaks, contamination)

OIL/GAS COMPANY:
  - Production downtime = revenue loss
  - Safety incidents have zero tolerance
  - Threshold: 98% green (commercial operation)
  - Priority: Safety-critical maintenance
```

---

### Component 3: Service Continuity (استمرارية الخدمة)

**Definition:** مدة توفر الخدمة الحرجة (uptime)

**Data Sources:**
- `operations_core.service_logs` (if exists)
- `operations_core.work_orders` (downtime from maintenance)
- `intelligence_execution_log` (environmental disruptions)

**Calculation Logic:**

```
Step 1: Define critical services (per entity type)

MUNICIPALITY:
  - Water supply
  - Electricity distribution (if managed)
  - Waste collection
  - Emergency services (ambulance, fire)

WATER AUTHORITY:
  - Water supply to consumers
  - Treatment plant operation
  - Pressure maintenance

OIL/GAS:
  - Pipeline flow
  - Production facility operation
  - Safety systems

Step 2: Calculate uptime per service

For each critical service:
  Total hours in period = 24 × 30 = 720 hours (monthly)
  
  Downtime hours = SUM of:
    - Planned maintenance (scheduled downtime)
    - Unplanned failures (emergency repairs)
    - External disruptions (power outage, fire, etc.)
  
  Uptime % = ((720 - Downtime) / 720) × 100

Step 3: Weight by service importance

Water supply downtime:
  Weight × 10 (most critical)

Electricity downtime:
  Weight × 8

Waste collection delay:
  Weight × 3 (less critical, can accumulate)

Step 4: Calculate overall continuity

Service Continuity = Weighted average of all critical services

Example:
  Water supply: 99.5% uptime (3.6 hrs downtime) × 10 = 995 points
  Electricity: 97% uptime (21.6 hrs) × 8 = 776 points
  Waste: 95% uptime (36 hrs) × 3 = 285 points
  
  Total = (995 + 776 + 285) / (10 + 8 + 3) = 2056/21 = 97.9%
```

**Thresholds:**

| Score | Color | Meaning | Action |
|-------|-------|---------|--------|
| 99-100% | 🟢 Green | Excellent reliability | Maintain current standards |
| 95-98.9% | 🟡 Yellow | Acceptable | Monitor failure patterns |
| 90-94.9% | 🟠 Orange | Frequent disruptions | Infrastructure investment needed |
| <90% | 🔴 Red | Unreliable service | Emergency intervention |

**Entity-Specific Adjustments:**

```
MUNICIPALITY:
  - Multiple services (water, waste, roads)
  - Some services can tolerate delays (waste)
  - Threshold: 96% green (reasonable for public services)
  - Focus: Water + emergency services uptime

WATER AUTHORITY:
  - Single critical service (water)
  - Backup systems expected (redundancy)
  - Threshold: 99.5% green (essential utility)
  - Any outage >4 hours = major incident

OIL/GAS COMPANY:
  - Production uptime = revenue
  - Safety systems must be 100%
  - Threshold: 99% green for production
  - Threshold: 99.9% green for safety systems
  - Planned shutdowns excluded from calculation
```

---

### Operational Health: Combined Score

**Formula:**

```
Operational Health = 
    (Asset Availability × 0.30) +
    (SLA Compliance × 0.30) +
    (Service Continuity × 0.40)

Example:
  Municipality:
    Asset Availability = 88% × 0.30 = 26.4
    SLA Compliance = 82% × 0.30 = 24.6
    Service Continuity = 96% × 0.40 = 38.4
    
    Operational Health = 26.4 + 24.6 + 38.4 = 89.4%
    Color: 🟢 Green (85-94% range)
    Message: "Operations healthy, minor maintenance backlog"
```

**Overall Thresholds:**

| Score | Color | Executive Message |
|-------|-------|-------------------|
| 90-100% | 🟢 Green | "Operations excellent. Continue monitoring." |
| 75-89% | 🟡 Yellow | "Operations acceptable. Some areas need attention." |
| 60-74% | 🟠 Orange | "Operations concerning. Review resource allocation." |
| <60% | 🔴 Red | "Operations critical. Immediate intervention required." |

---

## 💰 المؤشر الثاني: FINANCIAL HEALTH (الصحة المالية)

### السؤال الأساسي

> **"هل المؤسسة تدير أموالها بمسؤولية؟"**

### المكونات (Components)

```
FINANCIAL HEALTH = 
    Budget Discipline       × 40% +
    Payment Timeliness      × 30% +
    Reserve Adequacy        × 30%
    
Total weight = 100%
Range: 0-100 (higher = better)
```

---

### Component 1: Budget Discipline (الانضباط المالي)

**Definition:** هل الإنفاق متسق مع الوقت المنقضي؟

**Data Sources:**
- `finance_core.budgets`
- `budget_year`, `start_date`, `end_date`
- `total_amount`, `consumed_amount`, `available_amount`

**Calculation Logic:**

```
The Golden Rule:
  "Spending should align with time elapsed"
  
  If 50% of year passed → should consume ~50% of budget
  If 75% of year passed → should consume ~75% of budget

Step 1: Calculate time elapsed %
  Days elapsed = CURRENT_DATE - start_date
  Days total = end_date - start_date
  Time elapsed % = (Days elapsed / Days total) × 100

Step 2: Calculate budget consumed %
  Consumed % = (consumed_amount / total_amount) × 100

Step 3: Calculate deviation
  Deviation = Consumed % - Time elapsed %
  
  Example:
    Time elapsed: 60% of year
    Consumed: 72% of budget
    Deviation: +12% (overspending)

Step 4: Score the discipline

  Deviation range        Score    Meaning
  ──────────────────────────────────────────────
  -15% to +5%            100      Perfect alignment
  -20% to -15% or +5-10% 85       Minor deviation
  -30% to -20% or +10-20% 60      Concerning
  < -30% or > +20%       30       Critical issue

Rationale:
  Overspending (+20%):
    Will run out of money before year end
    → Budget overrun risk
  
  Underspending (-30%):
    Not delivering planned services
    → Execution failure (also bad!)
```

**Thresholds:**

| Score | Color | Meaning | Action |
|-------|-------|---------|--------|
| 90-100 | 🟢 Green | On track | Continue monitoring |
| 70-89 | 🟡 Yellow | Minor deviation | Review spending pace |
| 50-69 | 🟠 Orange | Significant deviation | Reallocation needed |
| <50 | 🔴 Red | Critical misalignment | Freeze spending OR accelerate execution |

**Real-World Examples:**

```
SCENARIO A: Municipality - Overspending
  Budget: 100M SAR
  Time elapsed: 50% (6 months)
  Consumed: 75M SAR (75%)
  
  Deviation: +25% (consumed 75% but only 50% time passed)
  Score: 30 🔴 Red
  Message: "Critical overspending. Will run out in 2 months."
  Action: Freeze non-essential spending

SCENARIO B: Water Authority - Perfect
  Budget: 50M SAR
  Time elapsed: 75% (9 months)
  Consumed: 38M SAR (76%)
  
  Deviation: +1% (almost perfect alignment)
  Score: 100 🟢 Green
  Message: "Budget execution on track."
  Action: Continue

SCENARIO C: Project - Underspending
  Budget: 200M SAR
  Time elapsed: 80% (project near end)
  Consumed: 110M SAR (55%)
  
  Deviation: -25% (should be 80%, only 55%)
  Score: 40 🔴 Red
  Message: "Critical underspending. Project delays evident."
  Action: Accelerate execution or drop scope
```

**Entity-Specific Adjustments:**

```
MUNICIPALITY:
  - Seasonal spending (e.g., summer road maintenance)
  - Approval delays common (council meetings)
  - Tolerance: ±10% acceptable
  - Focus: Year-end balance (no deficit allowed)

WATER AUTHORITY:
  - Predictable operational costs (steady)
  - Emergency repairs cause spikes
  - Tolerance: ±8% acceptable
  - Focus: Maintain service without overrun

OIL/GAS COMPANY:
  - Revenue-linked (oil price fluctuations)
  - CAPEX vs OPEX separate discipline
  - Tolerance: ±5% (commercial rigor)
  - Focus: ROI and profit margins
```

---

### Component 2: Payment Timeliness (الالتزام بالمدفوعات)

**Definition:** نسبة الفواتير المدفوعة في الوقت المحدد

**Data Sources:**
- `finance_core.expenses`
- `expense_date`, `due_date`, `payment_date`
- `status IN ('posted', 'paid')`

**Calculation Logic:**

```
Step 1: Filter invoices (last 90 days)
  All expenses WHERE status IN ('posted', 'paid')

Step 2: Calculate delay per invoice
  For each expense:
    If payment_date is NULL: Still unpaid
      Days overdue = CURRENT_DATE - due_date
    
    Else:
      Delay = payment_date - due_date
      
      If delay <= 0: On time ✓
      If delay 1-7: Minor delay
      If delay 8-30: Major delay
      If delay >30: Critical delay

Step 3: Calculate timeliness %
  On-time count = COUNT(delay <= 0)
  Payment Timeliness % = (On-time / Total) × 100

Step 4: Penalty for critical delays
  Each payment >30 days late:
    Deduct 5 points from score
    
  Reason: Late payments damage reputation,
          may incur penalties, hurt supplier relations

Example:
  100 invoices processed:
    - 80 paid on time (0 delay) = 80%
    - 15 paid 5-10 days late = minor
    - 5 paid 35+ days late = critical
  
  Base score: 80%
  Penalty: 5 × 5 points = -25 points
  
  Final: 80 - 25 = 55% 🟠 Orange
```

**Thresholds:**

| Score | Color | Meaning | Action |
|-------|-------|---------|--------|
| 95-100% | 🟢 Green | Excellent payment record | Maintain standards |
| 85-94% | 🟡 Yellow | Some delays | Review approval process |
| 70-84% | 🟠 Orange | Frequent delays | Cashflow review needed |
| <70% | 🔴 Red | Payment crisis | Liquidity issue, urgent |

**Entity-Specific Adjustments:**

```
MUNICIPALITY:
  - Government bureaucracy (approval chains)
  - Tolerance: 90% on-time acceptable
  - Focus: Avoid supplier complaints
  - Critical: Employee salaries (must be 100% on-time)

WATER AUTHORITY:
  - Operational necessity (parts, chemicals)
  - Tolerance: 95% on-time expected
  - Focus: Maintain supply chain reliability
  - Critical: Utility bills (electricity for pumps)

OIL/GAS COMPANY:
  - Commercial contracts (penalties apply)
  - Tolerance: 98% on-time expected
  - Focus: Reputation and credit rating
  - Critical: Safety equipment suppliers
```

---

### Component 3: Reserve Adequacy (كفاية الاحتياطي)

**Definition:** هل المؤسسة لديها احتياطي مالي كافٍ للطوارئ؟

**Data Sources:**
- `finance_core.budgets.available_amount`
- `finance_core.budget_allocations`

**Calculation Logic:**

```
Step 1: Calculate available funds
  Total budget = SUM(budgets.total_amount)
  Consumed = SUM(budgets.consumed_amount)
  Available = Total - Consumed

Step 2: Calculate months of runway
  Monthly burn rate = Total consumed / Months elapsed
  
  Months remaining = end_date - CURRENT_DATE (in months)
  
  Runway = Available / Monthly burn rate
  
  Example:
    Available: 30M SAR
    Monthly burn: 6M SAR
    Runway: 30 / 6 = 5 months
    
    If only 3 months left in year:
      → 5 months runway > 3 months needed
      → Reserve adequate ✓

Step 3: Calculate reserve ratio
  Minimum reserve = 2 months × Monthly burn
  
  Reserve Adequacy = (Available / Minimum reserve) × 100%
  
  If ratio > 100%: Adequate reserve
  If ratio < 100%: Insufficient reserve

Step 4: Score the adequacy
  Ratio          Score    Meaning
  ───────────────────────────────────
  >150%          100      Excellent buffer
  100-150%       85       Adequate
  50-100%        60       Concerning
  <50%           30       Critical shortage
```

**Thresholds:**

| Score | Color | Meaning | Action |
|-------|-------|---------|--------|
| 90-100 | 🟢 Green | Strong reserves | Consider strategic investments |
| 70-89 | 🟡 Yellow | Moderate buffer | Monitor spending closely |
| 50-69 | 🟠 Orange | Thin reserves | Defer non-essential spending |
| <50 | 🔴 Red | Reserve crisis | Emergency cost cuts |

**Entity-Specific Adjustments:**

```
MUNICIPALITY:
  - Government funding (annual budget cycle)
  - Cannot borrow easily (legal restrictions)
  - Minimum reserve: 3 months operational costs
  - Focus: Avoid mid-year service cuts

WATER AUTHORITY:
  - Utility tariffs (predictable revenue)
  - Emergency repairs can be costly
  - Minimum reserve: 20% of annual OPEX
  - Focus: Maintain service without rate hikes

OIL/GAS COMPANY:
  - Volatile revenue (oil price swings)
  - Large CAPEX requirements
  - Minimum reserve: 6 months OPEX
  - Focus: Maintain dividends and credit rating
```

---

### Financial Health: Combined Score

**Formula:**

```
Financial Health = 
    (Budget Discipline × 0.40) +
    (Payment Timeliness × 0.30) +
    (Reserve Adequacy × 0.30)

Example:
  Water Authority:
    Budget Discipline = 95 (perfect alignment) × 0.40 = 38.0
    Payment Timeliness = 92 (few delays) × 0.30 = 27.6
    Reserve Adequacy = 75 (thin buffer) × 0.30 = 22.5
    
    Financial Health = 38.0 + 27.6 + 22.5 = 88.1%
    Color: 🟡 Yellow (70-89% range)
    Message: "Financial health good, but reserve buffer low. Monitor closely."
```

**Overall Thresholds:**

| Score | Color | Executive Message |
|-------|-------|-------------------|
| 85-100% | 🟢 Green | "Financial health excellent. Continue prudent management." |
| 70-84% | 🟡 Yellow | "Financial health acceptable. Some concerns to address." |
| 55-69% | 🟠 Orange | "Financial health concerning. Review spending controls." |
| <55% | 🔴 Red | "Financial crisis. Immediate intervention required." |

---

## ⚠️ المؤشر الثالث: RISK EXPOSURE (التعرض للمخاطر)

### السؤال الأساسي

> **"ما مدى تعرض المؤسسة للمخاطر الحرجة؟"**

### ملاحظة مهمة: Inverse Scoring

```
Risk Exposure uses INVERSE logic:
  High score (90-100) = LOW risk = Good 🟢
  Low score (0-30) = HIGH risk = Bad 🔴

This allows consistency with other KPIs (higher = better)
```

### المكونات (Components)

```
RISK EXPOSURE = 100 - (
    Environmental Alerts     × 40% +
    Compliance Issues        × 30% +
    Operational Failures     × 30%
)

Inverted: Fewer issues = Higher score
Range: 0-100 (higher = lower risk = better)
```

---

### Component 1: Environmental Alerts (التنبيهات البيئية)

**Definition:** عدد التنبيهات البيئية النشطة (Tier 1 + Tier 2)

**Data Sources:**
- `intelligence_execution_log` (Phase 17-19)
- Filter: `priority_tier IN (1, 2)` AND `status = 'active'`
- Phase 19 escalation data

**Calculation Logic:**

```
Step 1: Count active alerts by tier

Tier 1 (Critical - Environmental crimes):
  Active alerts = COUNT(*) WHERE priority_tier = 1 AND resolved = FALSE
  Weight = 10 points per alert
  
  Rationale: Each Tier 1 = major risk (fire, deforestation, pollution)

Tier 2 (High - Escalating threats):
  Active alerts = COUNT(*) WHERE priority_tier = 2 AND resolved = FALSE
  Weight = 5 points per alert
  
  Rationale: Each Tier 2 = growing concern, may become Tier 1

Step 2: Calculate risk points
  Risk Points = (Tier 1 count × 10) + (Tier 2 count × 5)
  
  Example:
    2 Tier 1 alerts (fire + deforestation) = 20 points
    5 Tier 2 alerts (construction violations) = 25 points
    Total risk = 45 points

Step 3: Convert to risk score (0-100, lower = worse)
  Risk Score = MAX(0, 100 - Risk Points)
  
  Example:
    45 risk points → Score = 100 - 45 = 55
    
    This means medium-high risk exposure

Step 4: Context adjustment
  If alert is in protected area:
    Weight × 2 (double the risk)
  
  If alert is near critical infrastructure:
    Weight × 1.5 (50% more risky)
  
  If alert has been active >7 days:
    Weight × 1.5 (persistence = higher risk)
```

**Thresholds (Inverse):**

| Score | Risk Level | Color | Meaning |
|-------|------------|-------|---------|
| 80-100 | Very Low | 🟢 Green | 0-2 minor alerts |
| 60-79 | Low | 🟡 Yellow | 3-5 alerts OR 1 Tier 1 |
| 40-59 | Moderate | 🟠 Orange | 6-10 alerts OR 2-3 Tier 1 |
| 0-39 | High | 🔴 Red | 10+ alerts OR 4+ Tier 1 |

**Real-World Examples:**

```
SCENARIO A: Municipality - Fire Alert
  Tier 1: 1 fire (near residential) = 10 points
  Tier 2: 2 construction violations = 10 points
  
  Risk score = 100 - 20 = 80 🟢 Green
  Message: "Low environmental risk. 1 critical alert managed."

SCENARIO B: Water Authority - No Alerts
  Tier 1: 0 alerts = 0 points
  Tier 2: 0 alerts = 0 points
  
  Risk score = 100 - 0 = 100 🟢 Green
  Message: "Zero environmental risk. Excellent."

SCENARIO C: Oil/Gas - Multiple Fires
  Tier 1: 3 fires near pipelines = 30 points (× 1.5 infrastructure) = 45
  Tier 2: 1 excavation alert = 5 points
  
  Risk score = 100 - 50 = 50 🟠 Orange
  Message: "Moderate-high risk. Multiple fire threats near infrastructure."
```

**Entity-Specific Adjustments:**

```
MUNICIPALITY:
  - Broad jurisdiction (many alert types)
  - Tolerance: 1-2 Tier 1 alerts manageable
  - Focus: Fires, floods, illegal construction
  - Threshold: >70 = green

WATER AUTHORITY:
  - Narrow focus (water-related only)
  - Zero tolerance for water pollution
  - Focus: Contamination, leaks, encroachment
  - Threshold: >90 = green (expect zero alerts)

OIL/GAS COMPANY:
  - Safety-critical environment
  - Zero tolerance for fire near infrastructure
  - Focus: Fire, excavation, intrusion, sabotage
  - Threshold: >95 = green (near-zero risk expected)
```

---

### Component 2: Compliance Issues (مشاكل الامتثال)

**Definition:** عدد الانتهاكات والقضايا القانونية المفتوحة

**Data Sources:**
- Legal violations (if tracked)
- Audit findings (if tracked)
- Regulatory fines/warnings
- (Future: `compliance_log` table)

**Calculation Logic:**

```
Step 1: Count open compliance issues

Categories:
  - Legal violations (court cases)
  - Regulatory fines (unpaid)
  - Safety violations (OSHA-equivalent)
  - Environmental violations (EPA-equivalent)
  - Internal audit findings (unresolved)

Step 2: Weight by severity
  Critical violation (potential license suspension):
    Weight = 15 points
  
  Major violation (fine >100K SAR):
    Weight = 10 points
  
  Minor violation (warning only):
    Weight = 3 points

Step 3: Calculate risk points
  Risk Points = SUM(all violations × weights)

Step 4: Convert to score (inverse)
  Compliance Score = MAX(0, 100 - Risk Points)

Example:
  1 critical violation (license issue) = 15 points
  2 major violations (fines) = 20 points
  5 minor violations (warnings) = 15 points
  
  Total risk = 50 points
  Score = 100 - 50 = 50 🟠 Orange
```

**Thresholds (Inverse):**

| Score | Compliance | Color | Meaning |
|-------|------------|-------|---------|
| 90-100 | Excellent | 🟢 Green | 0-1 minor issues |
| 70-89 | Acceptable | 🟡 Yellow | 2-3 minor OR 1 major |
| 50-69 | Concerning | 🟠 Orange | Multiple major issues |
| 0-49 | Critical | 🔴 Red | Critical violations |

**Entity-Specific Adjustments:**

```
MUNICIPALITY:
  - Public sector (high scrutiny)
  - Audit findings common (governance)
  - Tolerance: Minor issues acceptable
  - Focus: Major violations (corruption, misuse)

WATER AUTHORITY:
  - Regulated utility (EPA-equivalent oversight)
  - Water quality violations = serious
  - Tolerance: Zero major violations
  - Focus: Health and safety compliance

OIL/GAS COMPANY:
  - Highly regulated (HSE laws)
  - Safety violations = criminal liability
  - Tolerance: Zero critical violations
  - Focus: Environmental and safety compliance
```

---

### Component 3: Operational Failures (الأعطال التشغيلية)

**Definition:** عدد الأعطال الحرجة في الأصول الأساسية

**Data Sources:**
- `operations_core.assets` WHERE `status = 'failed'`
- `operations_core.work_orders` WHERE `priority = 'emergency'`

**Calculation Logic:**

```
Step 1: Count recent failures (last 30 days)
  Critical asset failures = COUNT(*) WHERE:
    - Asset criticality = 'critical'
    - Status changed to 'failed' OR 'repair_needed'
    - Emergency work orders created

Step 2: Weight by impact
  Asset serves >10,000 people:
    Weight = 10 points (major impact)
  
  Asset serves 1,000-10,000:
    Weight = 5 points
  
  Asset serves <1,000:
    Weight = 2 points

Step 3: Additional weighting
  If failure caused service outage >4 hours:
    Weight × 1.5
  
  If failure caused safety incident:
    Weight × 2

Step 4: Calculate risk points
  Failure Risk = SUM(all failures × weights)

Step 5: Convert to score (inverse)
  Operational Score = MAX(0, 100 - Failure Risk)

Example:
  1 water pump failure (serves 15,000) = 10 points × 1.5 (6hr outage) = 15
  2 transformer failures (serve 3,000 each) = 10 points
  1 minor equipment failure = 2 points
  
  Total risk = 27 points
  Score = 100 - 27 = 73 🟡 Yellow
```

**Thresholds (Inverse):**

| Score | Reliability | Color | Meaning |
|-------|-------------|-------|---------|
| 90-100 | Excellent | 🟢 Green | 0-1 minor failures |
| 75-89 | Good | 🟡 Yellow | 1-2 failures |
| 60-74 | Concerning | 🟠 Orange | 3-4 failures |
| 0-59 | Critical | 🔴 Red | 5+ failures OR major incident |

**Entity-Specific Adjustments:**

```
MUNICIPALITY:
  - Diverse assets (roads, lights, parks)
  - Some failures tolerable (redundancy)
  - Focus: Critical infrastructure (water, power)
  - Threshold: >80 = green

WATER AUTHORITY:
  - Single-purpose (water supply)
  - Any failure = service impact
  - Focus: Pump failures, pipe bursts
  - Threshold: >90 = green

OIL/GAS COMPANY:
  - Production-critical assets
  - Safety systems cannot fail
  - Focus: Pipeline integrity, safety equipment
  - Threshold: >95 = green
```

---

### Risk Exposure: Combined Score

**Formula:**

```
Risk Exposure = 100 - [
    (Environmental Alert Risk × 0.40) +
    (Compliance Issue Risk × 0.30) +
    (Operational Failure Risk × 0.30)
]

Or equivalently (after inversions):

Risk Exposure = 
    (Environmental Score × 0.40) +
    (Compliance Score × 0.30) +
    (Operational Score × 0.30)

Example:
  Municipality:
    Environmental: 80 (low risk) × 0.40 = 32.0
    Compliance: 85 (few issues) × 0.30 = 25.5
    Operational: 73 (some failures) × 0.30 = 21.9
    
    Risk Exposure = 32.0 + 25.5 + 21.9 = 79.4%
    Color: 🟡 Yellow (60-79% range)
    Message: "Low-moderate risk. Monitor operational failures."
```

**Overall Thresholds:**

| Score | Risk Level | Color | Executive Message |
|-------|------------|-------|-------------------|
| 80-100 | Very Low | 🟢 Green | "Risk exposure minimal. Continue monitoring." |
| 60-79 | Low | 🟡 Yellow | "Risk exposure low. Some areas to watch." |
| 40-59 | Moderate | 🟠 Orange | "Risk exposure moderate. Address key issues." |
| 0-39 | High | 🔴 Red | "Risk exposure critical. Immediate action required." |

---

## 📋 مقارنة الكيانات: نفس المؤشرات، معايير مختلفة

### Summary Table

| KPI Component | Municipality | Water Authority | Oil/Gas Company |
|---------------|--------------|-----------------|-----------------|
| **Asset Availability** | 90% green | 98% green | 99% green |
| **SLA Compliance** | 80% green | 95% green | 98% green |
| **Service Continuity** | 96% green | 99.5% green | 99% green |
| **Budget Discipline** | ±10% ok | ±8% ok | ±5% ok |
| **Payment Timeliness** | 90% green | 95% green | 98% green |
| **Reserve Adequacy** | 3 months | 20% annual | 6 months |
| **Environmental Alerts** | 1-2 ok | 0 expected | 0 expected |
| **Compliance Issues** | Minor ok | Zero major | Zero critical |
| **Operational Failures** | >80% green | >90% green | >95% green |

### Why Different Standards?

```
MUNICIPALITY:
  - Public sector (slower processes)
  - Budget = taxpayer money (no profit motive)
  - Service = citizens (democratic accountability)
  - Tolerance: Realistic for bureaucracy

WATER AUTHORITY:
  - Essential utility (health & safety)
  - Revenue = tariffs (predictable)
  - Service = continuous (24/7 requirement)
  - Tolerance: High reliability expected

OIL/GAS COMPANY:
  - Commercial operation (profit-driven)
  - Revenue = volatile (oil prices)
  - Safety = paramount (lives at stake)
  - Tolerance: Near-perfection expected
```

---

## 🎯 قواعد القرار (Decision Rules)

### Rule 1: Red in Any KPI = Executive Alert

```
If ANY of the 3 KPIs is RED (<50-60%):
  → Pop-up alert on dashboard
  → SMS to executive
  → Add to "Action Today" list
  → Cannot be dismissed without action
```

### Rule 2: Trend Matters More Than Snapshot

```
If KPI dropping for 3 consecutive months:
  → Escalate even if still in green range
  → Example: 95% → 92% → 88% (all green individually)
  → But trend = concerning, needs intervention
```

### Rule 3: Composite Risk

```
If 2+ KPIs in Orange simultaneously:
  → Overall status = Red (executive intervention)
  
Example:
  Operational: 🟡 75% (yellow)
  Financial: 🟡 72% (yellow)
  Risk: 🟢 85% (green)
  
  → Status: 🔴 Executive Review Needed
  → Reason: "Multiple areas showing strain"
```

### Rule 4: Context Overrides Score

```
If score is GREEN but external event occurs:
  → Manual override to YELLOW or RED
  
Example:
  All KPIs green, but:
    - National audit announced
    - Media investigation started
    - VIP visit scheduled
  
  → Executive dashboard shows caution flag
  → "Prepare briefing materials"
```

---

## ✅ ملخص المنطق

### المؤشرات الثلاثة

```
1. OPERATIONAL HEALTH (صحة العمليات)
   Question: "Are services being delivered effectively?"
   Components: Asset availability + SLA compliance + Service continuity
   Weight: 30% + 30% + 40%
   Range: 0-100 (higher = better)

2. FINANCIAL HEALTH (الصحة المالية)
   Question: "Is money being managed responsibly?"
   Components: Budget discipline + Payment timeliness + Reserve adequacy
   Weight: 40% + 30% + 30%
   Range: 0-100 (higher = better)

3. RISK EXPOSURE (التعرض للمخاطر)
   Question: "How exposed are we to critical risks?"
   Components: Environmental alerts + Compliance issues + Operational failures
   Weight: 40% + 30% + 30%
   Range: 0-100 (higher = LOWER risk = better) [INVERSE]
```

### العتبات الموحدة

| Color | Score Range | Meaning |
|-------|-------------|---------|
| 🟢 Green | 85-100 | Excellent - Continue monitoring |
| 🟡 Yellow | 70-84 | Acceptable - Watch closely |
| 🟠 Orange | 55-69 | Concerning - Plan intervention |
| 🔴 Red | 0-54 | Critical - Immediate action |

*(Individual KPIs may have adjusted thresholds based on entity type)*

---

**Next Steps:**
- Phase 20A-3: Daily Executive Briefing (1-page example)

**Document Version**: 1.0  
**Status**: ✅ Logic Complete
