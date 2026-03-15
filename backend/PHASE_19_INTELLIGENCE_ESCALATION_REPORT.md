# 🚨 PHASE 19: INTELLIGENCE PRIORITIZATION & ESCALATION LOGIC

## تقرير منطق التصعيد والأولويات للاستخبارات البيئية

**التاريخ:** 27 فبراير 2026  
**الحالة:** ✅ مكتمل  
**الأولوية:** 🔴 CRITICAL - Environmental Crime Prevention  
**المطورون:** فريق مشروع الموظفين الرقميين

---

## 📋 جدول المحتويات

1. [ملخص تنفيذي](#ملخص-تنفيذي)
2. [المبادئ الأساسية](#المبادئ-الأساسية)
3. [تصنيف الأولويات الثلاثي](#تصنيف-الأولويات-الثلاثي)
4. [منطق التصعيد](#منطق-التصعيد)
5. [السياسات البيئية المتخصصة](#السياسات-البيئية-المتخصصة)
6. [مصفوفة مخاطر التصعيد](#مصفوفة-مخاطر-التصعيد)
7. [سيناريوهات حقيقية](#سيناريوهات-حقيقية)
8. [Pseudocode التطبيق](#pseudocode-التطبيق)
9. [التكامل مع Phase 17](#التكامل-مع-phase-17)
10. [قائمة التحقق للتنفيذ](#قائمة-التحقق-للتنفيذ)

---

## 📊 ملخص تنفيذي

### المشكلة الحرجة

**Phase 17 Problem**: النظام الحالي يعامل جميع التغييرات بشكل متساوٍ

```
❌ CURRENT STATE (Phase 17):
   Fire detection     → Evaluated → 50% suppressed (generic rules)
   Construction       → Evaluated → 50% suppressed (generic rules)
   Seasonal changes   → Evaluated → 50% suppressed (generic rules)

📉 CONSEQUENCE:
   Critical environmental crimes treated like routine monitoring
   Detection delay = Irreversible damage completed
   No distinction between "analyze later" vs "alert NOW"
```

### الحل: Phase 19

**3-Tier Priority System + Escalation Logic**

```
✅ NEW STATE (Phase 19):

Tier 1 (CRITICAL):
   Fire, deforestation, pollution → 0 delay, NO suppression, 24/7

Tier 2 (HIGH):
   Repeated expansions → Escalate based on growth rate

Tier 3 (ANALYTICAL):
   Seasonal trends → Schedule for analysis

🎯 RESULT:
   Environmental crimes = instant response
   Analytical monitoring = scheduled efficiency
   False positives minimized, critical signals amplified
```

### الفرق الأساسي

| Aspect | Phase 17 | Phase 19 |
|--------|----------|----------|
| **Philosophy** | Resource optimization | Damage prevention |
| **Priority** | Reduce spam | Zero-delay for crimes |
| **Suppression** | 50% generic | 0% for Tier 1 |
| **Quiet Hours** | All non-CRITICAL | Never for environmental crimes |
| **Escalation** | None | Growth-based + time-based |
| **Recipients** | Static | Dynamic escalation |

---

## 🎯 المبادئ الأساسية (Non-Negotiable)

### Principle 1: Environmental Crimes Are Time-Critical

```
┌─────────────────────────────────────────────────┐
│  🔥 FIRE TIMELINE (Real Data)                   │
├─────────────────────────────────────────────────┤
│  Hour 0:    Fire starts (1 hectare)            │
│  Hour 1:    5 hectares (exponential growth)    │
│  Hour 3:    25 hectares                        │
│  Hour 6:    100+ hectares (out of control)     │
│                                                 │
│  ⚠️ Detection delay of 6 hours = 100× damage   │
└─────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────┐
│  🌲 ILLEGAL LOGGING TIMELINE                    │
├─────────────────────────────────────────────────┤
│  Day 1:     50 trees cut (test zone)           │
│  Day 3:     200 trees (operation scales)       │
│  Day 7:     1000+ trees (massive operation)    │
│                                                 │
│  ⚠️ Detection delay of 7 days = 20× damage     │
└─────────────────────────────────────────────────┘

CONCLUSION: Detection delay = damage multiplier
```

### Principle 2: Free Satellites Allow Frequent Checks

```
Available Free Sources:

1. Sentinel-2 (ESA):
   - Revisit: every 5 days
   - Resolution: 10m
   - Cost: FREE
   → Can check every forest area weekly

2. Landsat 8/9 (USGS):
   - Revisit: every 8 days
   - Resolution: 30m
   - Cost: FREE
   → Complementary coverage

3. NASA FIRMS (Fire):
   - Revisit: daily (MODIS/VIIRS)
   - Resolution: 375m-1km
   - Cost: FREE
   - Latency: 3-6 hours
   → Near real-time fire detection

4. Sentinel-1 (Radar):
   - Revisit: every 6 days
   - All-weather
   - Cost: FREE
   → Flood monitoring 24/7

STRATEGY: Use sentinel satellites aggressively
```

### Principle 3: The Cost of False Negatives >> False Positives

```
False Positive Cost (Alert when no crime):
   - 5 minutes investigation time
   - Confirm false positive
   - No action taken
   COST: 5 minutes × salary = ~50 SAR

False Negative Cost (Miss a crime):
   - Forest destroyed (irreversible)
   - Pollution cleanup (millions SAR)
   - Legal liability
   - Environmental fine
   - Reputation damage
   COST: 500,000 - 50,000,000 SAR

RATIO: False negative is 10,000× - 1,000,000× more expensive

CONCLUSION: Bias toward sending alerts for Tier 1
```

### Principle 4: Speed Over Perfection for Environmental Crimes

```
Phase 17 Approach (Wrong for Tier 1):
   1. Detect change
   2. Analyze confidence
   3. Check thresholds
   4. Apply quiet hours
   5. Check duplicates
   6. Send alert
   → TOTAL DELAY: 6-24 hours

Phase 19 Approach (Correct for Tier 1):
   1. Detect fire/deforestation
   2. Send alert IMMEDIATELY
   3. Log everything
   4. Human verifies later
   → TOTAL DELAY: 0-15 minutes

RULE: For irreversible damage, alert first, verify later
```

---

## 🎚️ تصنيف الأولويات الثلاثي

### Tier 1: CRITICAL (Environmental Crimes) - IMMEDIATE

**Definition**: Irreversible damage in progress, zero tolerance for delay

**Signal Types**:

| Signal Type | Why Critical | Detection Source | Max Acceptable Delay |
|-------------|--------------|------------------|----------------------|
| **Active Fire** | Exponential spread | NASA FIRMS, Sentinel-2 | 15 minutes |
| **Deforestation** | Cannot regrow quickly | Sentinel-2 NDVI drop | 24 hours |
| **Illegal Excavation** | Destroys topography | Sentinel-2 change detection | 48 hours |
| **Water Pollution** | Spreads rapidly | Sentinel-2 turbidity | 3 hours |
| **Oil Spill** | Environmental disaster | Sentinel-1 radar | 1 hour |
| **Protected Area Intrusion** | Wildlife disruption | Sentinel-2 NDVI | 24 hours |

**Override Rules**:

```python
TIER_1_OVERRIDES = {
    "suppression": False,              # NEVER suppress Tier 1
    "quiet_hours": False,              # Alert 24/7
    "min_confidence": 0.5,             # Lower threshold (bias toward alerting)
    "min_area_km2": 0.001,             # 0.1 hectare (100m × 100m)
    "dedup_window_hours": 1,           # Only suppress if alerted within 1 hour
    "notification_channels": ["email", "telegram", "sms", "call"],  # All channels
    "recipient_escalation": True,      # Enable escalation to leadership
    "response_sla": "15_minutes",      # Expected human response time
    "auto_dispatch": True,             # Optional: Auto-notify fire dept
}
```

**Examples**:

```
✅ Tier 1 Event: Fire detected 500m from oil pipeline
   → INSTANT alert to:
      - Operations manager (SMS + Call)
      - Fire department (auto-dispatch)
      - Regional director (Telegram)
   → NO suppression, NO quiet hours, NO confidence filtering

✅ Tier 1 Event: NDVI drop >30% in protected forest (50 hectares)
   → INSTANT alert to:
      - Environmental officer (SMS + Email)
      - Forestry department (Email + Telegram)
      - Legal team (Email)
   → NO suppression, NO area threshold filtering
```

---

### Tier 2: HIGH (Escalating Changes) - MONITORED

**Definition**: Changes that worsen over time, require tracking and escalation

**Signal Types**:

| Signal Type | Why High Priority | Escalation Trigger | Response Time |
|-------------|-------------------|---------------------|---------------|
| **Repeated Construction** | Unauthorized expansion | Area grows >10% per week | 4 hours |
| **Progressive Encroachment** | Gradual illegal occupation | 3+ detections in 30 days | 12 hours |
| **Expanding Waste Dump** | Growing environmental hazard | Area doubles in 14 days | 8 hours |
| **Vegetation Loss Pattern** | Systematic deforestation | Consecutive 3 detections | 24 hours |
| **Water Level Decrease** | Reservoir/aquifer depletion | >5% drop per month | 48 hours |

**Escalation Logic**:

```python
TIER_2_ESCALATION_RULES = {
    # Area-based escalation
    "area_growth": {
        "initial_detection": ["field_officer"],           # Manager only
        "area_doubled": ["field_officer", "manager"],     # Add manager
        "area_3x": ["field_officer", "manager", "director"],  # Add director
    },
    
    # Repetition-based escalation
    "repetition": {
        "1st_detection": ["field_officer"],
        "2nd_detection": ["field_officer", "manager"],    # Escalate after 2nd
        "3rd_detection": ["field_officer", "manager", "director"],
        "4th+_detection": ["field_officer", "manager", "director", "legal"],
    },
    
    # Time-based escalation
    "time_persistence": {
        "day_1-7": ["field_officer"],
        "day_8-14": ["field_officer", "manager"],
        "day_15-30": ["field_officer", "manager", "director"],
        "day_31+": ["field_officer", "manager", "director", "executive"],
    },
    
    # Velocity-based escalation
    "growth_rate": {
        "slow": {  # <5% per week
            "recipients": ["field_officer"],
            "frequency": "weekly_summary",
        },
        "moderate": {  # 5-20% per week
            "recipients": ["field_officer", "manager"],
            "frequency": "every_detection",
        },
        "fast": {  # >20% per week
            "recipients": ["field_officer", "manager", "director"],
            "frequency": "immediate",
            "upgrade_to_tier1": True,  # If >50% per week, treat as Tier 1
        },
    },
}
```

**Example Timeline**:

```
Day 1: Construction detected (1 hectare)
   → Alert: Field officer only
   → Action: Site visit scheduled

Day 7: Construction expanded to 1.5 hectares (+50%)
   → Alert: Field officer + Manager
   → Action: Legal notice issued

Day 14: Construction expanded to 2.5 hectares (+67%)
   → Alert: Field officer + Manager + Director
   → Action: Enforcement action initiated

Day 21: Construction expanded to 4 hectares (+60%)
   → Alert: Field officer + Manager + Director + Legal
   → Action: Court injunction filed
```

---

### Tier 3: ANALYTICAL (Scheduled Monitoring) - ROUTINE

**Definition**: Environmental trends and seasonal patterns, analyzed on schedule

**Signal Types**:

| Signal Type | Why Analytical | Monitoring Frequency | Analysis Depth |
|-------------|----------------|----------------------|----------------|
| **Seasonal Vegetation Change** | Expected pattern | Monthly | Statistical trends |
| **Agricultural Cycles** | Planned cultivation | Biweekly | Crop health |
| **Water Reservoir Levels** | Gradual change | Weekly | Capacity tracking |
| **Urban Heat Island** | Long-term trend | Monthly | Climate analysis |
| **Beach Erosion** | Slow process | Monthly | Coastal mapping |
| **Snow/Ice Coverage** | Seasonal | Weekly in winter | Climate monitoring |

**Scheduling Strategy**:

```python
TIER_3_SCHEDULING = {
    # Not urgent - optimize for cost/efficiency
    "approach": "scheduled_batch_analysis",
    
    "frequency": {
        "seasonal_vegetation": "monthly",
        "agricultural": "biweekly",
        "water_bodies": "weekly",
        "urban_heat": "monthly",
        "coastal": "monthly",
    },
    
    "batch_processing": True,        # Analyze multiple areas together
    "cloud_tolerance": 30,           # Accept 30% cloud cover (vs 15% for Tier 1)
    "notification": "summary_report", # Weekly email digest, not instant alerts
    "recipients": ["analyst", "planner"],  # Not field staff
    "quiet_hours": True,             # Respect quiet hours (not urgent)
    "suppression_ok": True,          # Can apply Phase 17 rules
    
    # Report format
    "report_type": "trend_analysis",
    "include_graphs": True,
    "compare_previous": 3,           # Compare with last 3 months
    "deliverable": "monthly_environmental_report.pdf",
}
```

**Example**:

```
Tier 3 Workflow: Monthly Urban Heat Island Analysis

Week 1: Queue data download (Landsat LST)
Week 2: Process thermal imagery for 10 cities
Week 3: Generate trend graphs + statistical analysis
Week 4: Compile report + send to urban planning dept

→ NO instant alerts
→ NO field officer notifications
→ Delivered as: "Urban Heat Trends Q1 2026.pdf"
→ Used for: Long-term planning, policy decisions
```

---

## ⚡ منطق التصعيد (Escalation Logic)

### Escalation Axis 1: Area Growth

```
┌─────────────────────────────────────────────────────────────┐
│  AREA-BASED ESCALATION                                      │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Initial Area: 1 hectare                                    │
│                                                             │
│  If area grows to 2 hectares (+100%):                       │
│     → Add Manager to recipients                            │
│     → Increase check frequency (weekly → daily)            │
│                                                             │
│  If area grows to 5 hectares (+400%):                       │
│     → Add Director to recipients                           │
│     → SMS instead of email                                 │
│     → Site visit mandatory within 24h                      │
│                                                             │
│  If area grows to 10+ hectares (+900%):                     │
│     → Add Executive + Legal to recipients                  │
│     → Escalate to Tier 1 (immediate response)              │
│     → Auto-dispatch field team                             │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Pseudocode**:

```python
def calculate_area_escalation(current_area_km2, initial_area_km2, recipients):
    """
    Escalate based on area growth.
    """
    growth_factor = current_area_km2 / initial_area_km2
    
    if growth_factor >= 10:  # 900%+ growth
        recipients.extend(["director", "executive", "legal"])
        upgrade_to_tier1 = True
        notification_channels = ["sms", "call", "telegram", "email"]
        sla_hours = 1
        
    elif growth_factor >= 5:  # 400%+ growth
        recipients.extend(["director"])
        notification_channels = ["sms", "telegram", "email"]
        sla_hours = 4
        
    elif growth_factor >= 2:  # 100%+ growth
        recipients.extend(["manager"])
        notification_channels = ["telegram", "email"]
        sla_hours = 12
        
    else:  # <100% growth
        # No escalation
        notification_channels = ["email"]
        sla_hours = 24
    
    return {
        "recipients": list(set(recipients)),  # Remove duplicates
        "channels": notification_channels,
        "sla_hours": sla_hours,
        "upgrade_to_tier1": upgrade_to_tier1 if growth_factor >= 10 else False
    }
```

---

### Escalation Axis 2: Repetition Frequency

```
┌─────────────────────────────────────────────────────────────┐
│  REPETITION-BASED ESCALATION                                │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  1st Detection:                                             │
│     → Field officer only                                   │
│     → Email notification                                   │
│     → "FYI: Possible activity detected"                    │
│                                                             │
│  2nd Detection (within 30 days):                            │
│     → Field officer + Manager                              │
│     → Telegram notification                                │
│     → "Pattern confirmed, investigation needed"            │
│                                                             │
│  3rd Detection (within 30 days):                            │
│     → Field officer + Manager + Director                   │
│     → SMS + Telegram                                       │
│     → "Persistent violation, action required"              │
│                                                             │
│  4th+ Detection (within 30 days):                           │
│     → All above + Legal + Executive                        │
│     → SMS + Call + Telegram                                │
│     → "Urgent: Systematic violation, legal action"         │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Pseudocode**:

```python
def calculate_repetition_escalation(detection_count_30days, recipients):
    """
    Escalate based on detection frequency.
    """
    escalation = {
        "recipients": recipients.copy(),
        "channels": ["email"],
        "message_tone": "informational",
        "legal_action": False
    }
    
    if detection_count_30days >= 4:
        escalation["recipients"].extend(["manager", "director", "legal", "executive"])
        escalation["channels"] = ["sms", "call", "telegram", "email"]
        escalation["message_tone"] = "urgent_systematic_violation"
        escalation["legal_action"] = True
        escalation["auto_actions"] = [
            "generate_legal_evidence_package",
            "schedule_court_hearing",
            "notify_regulatory_authority"
        ]
        
    elif detection_count_30days >= 3:
        escalation["recipients"].extend(["manager", "director"])
        escalation["channels"] = ["sms", "telegram", "email"]
        escalation["message_tone"] = "persistent_violation"
        escalation["legal_action"] = "under_review"
        
    elif detection_count_30days >= 2:
        escalation["recipients"].extend(["manager"])
        escalation["channels"] = ["telegram", "email"]
        escalation["message_tone"] = "pattern_confirmed"
        
    else:  # 1st detection
        escalation["message_tone"] = "possible_activity"
    
    return escalation
```

---

### Escalation Axis 3: Time Persistence

```
┌─────────────────────────────────────────────────────────────┐
│  TIME-BASED ESCALATION                                      │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Days 1-7 (First Week):                                     │
│     → Field officer                                        │
│     → "New activity detected, monitoring"                  │
│     → No escalation yet                                    │
│                                                             │
│  Days 8-14 (Second Week):                                   │
│     → Field officer + Manager                              │
│     → "Activity persists after 1 week"                     │
│     → Request for enforcement action                       │
│                                                             │
│  Days 15-30 (Third-Fourth Week):                            │
│     → Field officer + Manager + Director                   │
│     → "Activity ongoing for 2+ weeks"                      │
│     → Mandatory status update to director                  │
│                                                             │
│  Days 31+ (One Month+):                                     │
│     → All above + Executive                                │
│     → "Critical: Activity ongoing for 1+ month"            │
│     → Executive review + public accountability             │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Rationale**: If an illegal activity persists for 30+ days, it indicates:
1. Enforcement failure
2. Resource insufficiency
3. Potential corruption
4. Political protection

→ Requires executive-level intervention

**Pseudocode**:

```python
def calculate_time_persistence_escalation(days_active, recipients):
    """
    Escalate based on how long the activity has persisted.
    """
    if days_active >= 31:
        recipients.extend(["manager", "director", "executive"])
        escalation_level = "EXECUTIVE_REVIEW"
        message = f"CRITICAL: Activity ongoing for {days_active} days. Executive review required."
        auto_actions = [
            "generate_accountability_report",
            "notify_media_relations",
            "prepare_public_statement"
        ]
        
    elif days_active >= 15:
        recipients.extend(["manager", "director"])
        escalation_level = "DIRECTOR_UPDATE"
        message = f"Activity ongoing for {days_active} days. Director status update required."
        auto_actions = [
            "request_status_report_from_field",
            "review_enforcement_obstacles"
        ]
        
    elif days_active >= 8:
        recipients.extend(["manager"])
        escalation_level = "MANAGER_ENFORCEMENT"
        message = f"Activity persists after {days_active} days. Enforcement action needed."
        auto_actions = [
            "schedule_enforcement_meeting",
            "review_legal_options"
        ]
        
    else:  # Days 1-7
        escalation_level = "FIELD_MONITORING"
        message = f"New activity detected {days_active} days ago. Monitoring continues."
        auto_actions = []
    
    return {
        "recipients": list(set(recipients)),
        "escalation_level": escalation_level,
        "message": message,
        "auto_actions": auto_actions,
        "days_active": days_active
    }
```

---

### Escalation Axis 4: Growth Velocity

```
┌─────────────────────────────────────────────────────────────┐
│  VELOCITY-BASED ESCALATION                                  │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  SLOW Growth (<5% per week):                                │
│     → Weekly summary report                                │
│     → Email to analyst                                     │
│     → "Gradual change, routine monitoring"                 │
│                                                             │
│  MODERATE Growth (5-20% per week):                          │
│     → Daily updates                                        │
│     → Telegram to field officer + manager                  │
│     → "Significant growth detected"                        │
│                                                             │
│  FAST Growth (20-50% per week):                             │
│     → Immediate alert on each detection                    │
│     → SMS to field officer + manager + director            │
│     → "Rapid expansion, urgent action needed"              │
│                                                             │
│  EXPLOSIVE Growth (>50% per week):                          │
│     → UPGRADE TO TIER 1                                    │
│     → All channels to all levels                           │
│     → "Emergency: Explosive growth, treat as crisis"       │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Pseudocode**:

```python
def calculate_velocity_escalation(growth_percent_per_week, current_tier):
    """
    Escalate based on how fast the change is occurring.
    """
    if growth_percent_per_week > 50:
        # Explosive growth - upgrade to Tier 1
        return {
            "upgrade_to_tier": 1,
            "reason": "explosive_growth_rate",
            "notification_frequency": "immediate",
            "recipients": ["field_officer", "manager", "director", "executive"],
            "channels": ["sms", "call", "telegram", "email"],
            "message": f"EMERGENCY: Explosive growth ({growth_percent_per_week:.1f}% per week). Upgraded to Tier 1.",
        }
        
    elif growth_percent_per_week > 20:
        # Fast growth - escalate within Tier 2
        return {
            "upgrade_to_tier": current_tier,
            "notification_frequency": "immediate",
            "recipients": ["field_officer", "manager", "director"],
            "channels": ["sms", "telegram", "email"],
            "message": f"URGENT: Rapid expansion ({growth_percent_per_week:.1f}% per week).",
        }
        
    elif growth_percent_per_week > 5:
        # Moderate growth
        return {
            "upgrade_to_tier": current_tier,
            "notification_frequency": "daily",
            "recipients": ["field_officer", "manager"],
            "channels": ["telegram", "email"],
            "message": f"Significant growth ({growth_percent_per_week:.1f}% per week).",
        }
        
    else:
        # Slow growth
        return {
            "upgrade_to_tier": current_tier,
            "notification_frequency": "weekly_summary",
            "recipients": ["analyst"],
            "channels": ["email"],
            "message": f"Gradual change ({growth_percent_per_week:.1f}% per week).",
        }
```

---

## 🌲 السياسات البيئية المتخصصة

### Policy 1: Forestry Protection

```python
FORESTRY_PROTECTION_POLICY = {
    "policy_name": "Protected Forest Monitoring",
    "priority_tier": 1,  # CRITICAL
    
    # Detection thresholds
    "ndvi_drop_threshold": 0.3,        # 30% NDVI decrease
    "min_area_km2": 0.001,              # 100m × 100m = 0.01 km²
    "min_confidence": 0.5,              # Lower threshold for forests
    
    # Alert configuration
    "suppress_quiet_hours": False,      # Alert 24/7
    "suppress_duplicates": False,       # Every detection is alerted
    "dedup_window_hours": 1,            # Only if alerted within 1 hour
    
    # Recipients
    "tier1_recipients": [
        "forestry_officer@ministry.sa",
        "environmental_police@security.sa",
        "regional_director@ministry.sa"
    ],
    
    # Channels
    "notification_channels": ["sms", "call", "telegram", "email"],
    
    # Escalation
    "escalate_if": {
        "area_exceeds_km2": 0.1,        # 10 hectares
        "repetition_count": 2,           # 2nd detection in 7 days
        "near_protected_area": True,     # Within 1km of protected area
    },
    
    "escalated_recipients": [
        "minister_office@ministry.sa",
        "media_relations@ministry.sa",
        "legal_team@ministry.sa"
    ],
    
    # Automatic actions
    "auto_actions": [
        "dispatch_field_inspection_team",
        "generate_evidence_package",
        "notify_local_authorities",
        "activate_satellite_monitoring_every_3_days"
    ],
    
    # Legal evidence
    "evidence_retention_years": 7,
    "generate_court_ready_report": True,
    "include_before_after_imagery": True,
    "calculate_economic_damage": True,
}
```

---

### Policy 2: Water Body Protection

```python
WATER_PROTECTION_POLICY = {
    "policy_name": "Water Quality & Quantity Monitoring",
    "priority_tier": 1,  # CRITICAL (pollution) or 2 (gradual depletion)
    
    # Signal types
    "critical_signals": [
        "turbidity_increase",      # Pollution indicator
        "color_change",            # Chemical contamination
        "oil_slick",               # Hydrocarbon spill
        "algae_bloom",             # Eutrophication
    ],
    
    "high_priority_signals": [
        "water_level_drop_rapid",  # >10% in 7 days
        "shoreline_retreat",       # Drying reservoir
        "sediment_accumulation",   # Dam siltation
    ],
    
    # Tier 1: Pollution events
    "pollution_detection": {
        "tier": 1,
        "suppress": False,
        "alert_within_minutes": 15,
        "recipients": [
            "water_quality_officer@authority.sa",
            "health_department@health.sa",
            "environmental_emergency@ministry.sa"
        ],
        "channels": ["sms", "call", "telegram"],
        "auto_actions": [
            "dispatch_sampling_team",
            "notify_downstream_communities",
            "activate_water_treatment_alerts",
            "generate_public_health_advisory"
        ]
    },
    
    # Tier 2: Gradual depletion
    "depletion_monitoring": {
        "tier": 2,
        "check_frequency": "weekly",
        "alert_if_drop_exceeds": "5%_per_month",
        "recipients": ["water_resource_planner@authority.sa"],
        "channels": ["email", "telegram"],
        "escalate_if": {
            "critical_level_reached": True,  # <20% capacity
            "rate_accelerating": True,       # Drop rate increasing
        }
    },
    
    # Thresholds
    "turbidity_threshold_ntu": 50,     # Nephelometric Turbidity Units
    "chlorophyll_threshold": 30,       # µg/L (algae bloom indicator)
    "water_level_critical": 0.2,       # 20% of capacity
}
```

---

### Policy 3: Protected Area Integrity

```python
PROTECTED_AREA_POLICY = {
    "policy_name": "National Parks & Reserves Protection",
    "priority_tier": 1,  # CRITICAL
    
    # Protected areas (example coordinates)
    "protected_zones": [
        {
            "name": "Asir National Park",
            "geometry": "POLYGON((42.0 18.0, 43.0 18.0, ...))",
            "area_km2": 4500,
            "protection_level": "national_park",
            "monitoring_frequency": "weekly"
        },
        {
            "name": "Farasan Islands Reserve",
            "geometry": "POLYGON((41.9 16.7, 42.1 16.7, ...))",
            "area_km2": 800,
            "protection_level": "marine_reserve",
            "monitoring_frequency": "weekly"
        }
    ],
    
    # Intrusion detection
    "intrusion_signals": [
        "construction_detected",       # Buildings/roads
        "vegetation_clearance",        # Deforestation
        "fire_detected",               # Arson/campfires
        "boat_activity",               # Illegal fishing (marine reserves)
        "mining_disturbance",          # Illegal extraction
    ],
    
    # Alert configuration
    "zero_tolerance": True,            # Any intrusion = immediate alert
    "buffer_zone_km": 1,               # Also monitor 1km outside boundary
    "min_area_m2": 100,                # 10m × 10m minimum detection
    
    # Escalation (VERY AGGRESSIVE)
    "immediate_recipients": [
        "park_ranger_on_duty@parks.sa",
        "environmental_police@security.sa",
        "regional_office@parks.sa"
    ],
    
    "escalate_immediately_to_minister_if": [
        "area_exceeds_1_hectare",
        "repeated_intrusion_same_location",
        "near_sensitive_wildlife_habitat",
        "heritage_site_affected"
    ],
    
    "channels": ["sms", "call", "telegram", "email"],
    
    # Automatic actions
    "auto_actions": [
        "dispatch_ranger_patrol",
        "activate_drone_surveillance",
        "notify_border_guard_if_near_border",
        "generate_legal_violation_report",
        "capture_high_res_satellite_imagery"  # Escalate to commercial satellite
    ],
    
    # Legal
    "criminal_penalties": True,
    "evidence_package": "court_ready",
    "notify_prosecutor": True,
}
```

---

### Policy 4: Oil & Gas Infrastructure Safety

```python
OIL_GAS_INFRASTRUCTURE_POLICY = {
    "policy_name": "Pipeline & Facility Safety Zone Monitoring",
    "priority_tier": 1,  # CRITICAL
    
    # Infrastructure inventory
    "critical_infrastructure": [
        {
            "type": "pipeline",
            "name": "East-West Pipeline",
            "geometry": "LINESTRING(...)",  # 1200 km
            "buffer_zone_m": 500,           # 500m safety zone each side
        },
        {
            "type": "facility",
            "name": "Shaybah Oil Field",
            "geometry": "POINT(55.5 22.5)",
            "buffer_zone_m": 5000,          # 5km zone
        }
    ],
    
    # Threat signals
    "threat_detection": [
        {
            "signal": "fire_detected",
            "buffer_distance_km": 2,        # Fire within 2km of pipeline
            "tier": 1,
            "alert_within_minutes": 5,
            "recipients": [
                "pipeline_control_center@aramco.sa",
                "fire_brigade@aramco.sa",
                "operations_manager_24_7@aramco.sa",
                "civil_defense@990.sa"
            ],
            "auto_actions": [
                "shutdown_pipeline_section_if_within_500m",
                "dispatch_emergency_response_team",
                "notify_nearby_communities",
                "activate_aerial_surveillance"
            ]
        },
        {
            "signal": "excavation_detected",
            "buffer_distance_m": 100,       # Digging within 100m
            "tier": 1,
            "alert_within_minutes": 10,
            "recipients": [
                "pipeline_security@aramco.sa",
                "operations_manager@aramco.sa"
            ],
            "auto_actions": [
                "verify_authorized_work_permit",
                "dispatch_security_patrol",
                "mark_pipeline_location_on_map_for_worker"
            ]
        },
        {
            "signal": "unauthorized_vehicle",  # From Sentinel-1 radar
            "buffer_distance_m": 200,
            "tier": 2,
            "alert_frequency": "daily_summary"
        }
    ],
    
    # Escalation
    "escalate_to_executive_if": [
        "fire_within_500m",
        "repeated_security_breaches",
        "sabotage_suspected"
    ],
    
    # Channels (ALL for Tier 1)
    "channels": ["sms", "call", "telegram", "email", "control_room_alarm"],
}
```

---

## 📊 مصفوفة مخاطر التصعيد (Risk Escalation Matrix)

### Matrix Structure

```
┌─────────────────────────────────────────────────────────────────────┐
│  RISK ESCALATION MATRIX                                             │
│  (Area Growth × Detection Frequency × Time Persistence)             │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  AXIS 1: Area Growth Factor                                         │
│  • <2× (Stable)                                                     │
│  • 2-5× (Growing)                                                   │
│  • 5-10× (Expanding)                                                │
│  • >10× (Explosive)                                                 │
│                                                                     │
│  AXIS 2: Detection Frequency (30 days)                              │
│  • 1 detection (Isolated)                                           │
│  • 2-3 detections (Pattern)                                         │
│  • 4-6 detections (Persistent)                                      │
│  • 7+ detections (Systematic)                                       │
│                                                                     │
│  AXIS 3: Time Since First Detection                                 │
│  • 1-7 days (New)                                                   │
│  • 8-14 days (Ongoing)                                              │
│  • 15-30 days (Prolonged)                                           │
│  • 31+ days (Chronic)                                               │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Escalation Decision Table

| Area Growth | Frequency | Time | Priority | Recipients | Channels | SLA |
|-------------|-----------|------|----------|-----------|----------|-----|
| **<2×** | 1 detect | 1-7d | **Low** | Field officer | Email | 48h |
| **<2×** | 2-3 detect | 1-7d | **Medium** | Officer + Manager | Email + Telegram | 24h |
| **2-5×** | 1 detect | 1-7d | **Medium** | Officer + Manager | Email + Telegram | 24h |
| **2-5×** | 2-3 detect | 8-14d | **High** | Officer + Manager + Director | SMS + Telegram | 12h |
| **5-10×** | Any | Any | **High** | Officer + Manager + Director | SMS + Call + Telegram | 4h |
| **>10×** | Any | Any | **CRITICAL** | All + Executive + Legal | All channels | 1h |
| Any | **4+ detect** | 15-30d | **High** | Officer + Manager + Director + Legal | SMS + Call | 8h |
| Any | Any | **31+ days** | **High** | All + Executive | SMS + Call + Telegram | 4h |

### Example Scenarios

**Scenario A: Small, Isolated, Recent**
- Area: 0.5 hectares (stable, no growth)
- Frequency: 1st detection
- Time: 3 days ago
- **Result**: Low priority, field officer email, 48h SLA

**Scenario B: Growing, Repeated, Ongoing**
- Area: 2 hectares (4× growth from 0.5 ha)
- Frequency: 3rd detection in 20 days
- Time: 12 days since first detection
- **Result**: High priority, SMS to officer + manager + director, 12h SLA

**Scenario C: Explosive, Systematic, Chronic**
- Area: 15 hectares (30× growth from 0.5 ha)
- Frequency: 8 detections in 40 days
- Time: 35 days since first detection
- **Result**: CRITICAL, all channels to everyone including executive + legal, 1h SLA

---

## 🔥 سيناريوهات حقيقية (Real-World Scenarios)

### Scenario 1: Illegal Logging in Protected Forest

```
┌─────────────────────────────────────────────────────────────┐
│  SCENARIO: SYSTEMATIC DEFORESTATION                         │
│  Location: Asir National Park (Protected Area)              │
│  Signal Type: NDVI Drop (Vegetation Loss)                   │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Day 1 (Detection #1):                                      │
│     Satellite: Sentinel-2                                  │
│     Detection: NDVI drop 35% in 5 hectare area             │
│     Classification: Tier 1 (Protected area + deforestation)│
│                                                             │
│     → IMMEDIATE ALERT (0 minutes delay):                   │
│        • Forestry officer: SMS + Call                      │
│        • Environmental police: SMS + Telegram              │
│        • Regional director: Telegram                       │
│                                                             │
│     → Auto Actions:                                         │
│        • Dispatch ranger patrol (ETA 2 hours)              │
│        • Schedule drone flyover (ETA 4 hours)              │
│        • Generate evidence package (Court-ready)           │
│                                                             │
│  Day 3 (Detection #2):                                      │
│     Satellite: Landsat 8 (complementary pass)              │
│     Detection: Same area, NDVI now 50% drop                │
│     Area Growth: 5 ha → 12 ha (2.4× growth)                │
│     Classification: Tier 1 + Escalation (Repetition)      │
│                                                             │
│     → ESCALATED ALERT:                                      │
│        • All previous recipients +                         │
│        • Minister's office: Email + SMS                    │
│        • Media relations: Email (prepare response)         │
│        • Legal team: Email + evidence package              │
│                                                             │
│     → Auto Actions:                                         │
│        • Field team confirms: Active logging operation     │
│        • Criminal investigation opened                     │
│        • Equipment seizure order issued                    │
│                                                             │
│  Day 7 (Detection #3):                                      │
│     Satellite: Sentinel-2 (return pass)                    │
│     Detection: Area expanded to 25 hectares (5× growth)    │
│     Status: 3rd detection, ongoing for 7 days              │
│     Classification: Tier 1 + CRITICAL Escalation          │
│                                                             │
│     → CRITICAL ALERT:                                       │
│        • All previous recipients +                         │
│        • Executive leadership: Call + SMS                  │
│        • Public accountability: Prepare statement          │
│                                                             │
│     → Auto Actions:                                         │
│        • Enforcement team deployed (10 officers)           │
│        • Aerial surveillance activated                     │
│        • Road checkpoints established                      │
│        • Suspects detained (3 people)                      │
│        • Equipment confiscated (2 trucks, 4 chainsaws)     │
│                                                             │
│  Day 10 (Resolution):                                       │
│     • Logging stopped                                      │
│     • Suspects prosecuted                                  │
│     • Reforestation plan initiated                         │
│     • Press release issued                                 │
│                                                             │
│  OUTCOME:                                                   │
│     ✅ 25 hectares damaged (vs 100+ if not detected)       │
│     ✅ Criminals caught and prosecuted                     │
│     ✅ Deterrence effect established                       │
│     ❌ 7 days delay (could be improved to 3 days)          │
│                                                             │
│  LESSONS:                                                   │
│     • Tier 1 classification worked (no delay, no suppress) │
│     • Escalation prompted executive action                 │
│     • Evidence package enabled prosecution                 │
│     • Need faster field response (Day 1 → Day 3)           │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

### Scenario 2: Fire Near Oil Pipeline

```
┌─────────────────────────────────────────────────────────────┐
│  SCENARIO: WILDFIRE NEAR CRITICAL INFRASTRUCTURE            │
│  Location: 800m from East-West Pipeline                     │
│  Signal Type: Active Fire (NASA FIRMS)                      │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Hour 0 (T+15 min after satellite detection):               │
│     Satellite: NASA FIRMS (VIIRS)                          │
│     Detection: Fire hotspot (confidence 95%)               │
│     Location: 800m from pipeline (within 2km safety zone)  │
│     Fire Size: Estimated 2 hectares                        │
│     Classification: Tier 1 CRITICAL                        │
│                                                             │
│     → INSTANT ALERT (NO SUPPRESSION):                      │
│        • Pipeline control center: ALARM + SMS + Call       │
│        • Fire brigade: SMS + Call                          │
│        • Operations manager (24/7): Call + SMS             │
│        • Civil defense (990): Auto-dispatch                │
│                                                             │
│     → Auto Actions (IMMEDIATE):                             │
│        • Pipeline flow rate reduced (precaution)           │
│        • Emergency response team activated                 │
│        • Aerial surveillance requested                     │
│        • Nearby communities notified                       │
│        • Regional traffic diverted                         │
│                                                             │
│  Hour 2 (Fire spreading):                                   │
│     Satellite: Sentinel-2 (emergency tasking)              │
│     Detection: Fire expanded to 8 hectares (4× growth)     │
│     Distance: 600m from pipeline (closing in)              │
│     Wind: 25 km/h toward pipeline                          │
│     Classification: CRITICAL + ESCALATION                  │
│                                                             │
│     → ESCALATED ALERT:                                      │
│        • All previous recipients +                         │
│        • Executive VP Operations: Call                     │
│        • Minister of Energy: SMS (briefing prepared)       │
│                                                             │
│     → Auto Actions:                                         │
│        • Pipeline section SHUTDOWN (500m-wide zone)        │
│        • Fire suppression aircraft deployed (3 planes)     │
│        • Ground crew: 50 firefighters + equipment          │
│        • Media blackout (security)                         │
│                                                             │
│  Hour 6 (Fire controlled):                                  │
│     • Fire contained at 15 hectares                        │
│     • Distance from pipeline: 400m (held)                  │
│     • No pipeline damage                                   │
│     • Operations resumed after inspection                  │
│                                                             │
│  Day 2 (Post-incident):                                     │
│     • Fire fully extinguished                              │
│     • Investigation: Lightning strike (natural)            │
│     • Pipeline safety zone cleared                         │
│     • Vegetation firebreaks established                    │
│                                                             │
│  OUTCOME:                                                   │
│     ✅ Pipeline protected (zero damage)                    │
│     ✅ Fire contained in 6 hours                           │
│     ✅ Zero injuries                                       │
│     ✅ Response time: 15 minutes (satellite → alert)       │
│     💰 Production loss: ~$2M (6hr shutdown)                │
│     💰 Fire suppression cost: ~$500K                       │
│     💰 Pipeline damage avoided: ~$50M+                     │
│     📊 ROI: 20:1 (early detection vs damage cost)          │
│                                                             │
│  LESSONS:                                                   │
│     • Tier 1 + infrastructure policy worked perfectly      │
│     • 15-minute alert delay acceptable (vs hours)          │
│     • Auto-dispatch critical (saved 30+ minutes)           │
│     • Executive escalation enabled rapid decisions         │
│     • Economic case for satellite monitoring: compelling   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

### Scenario 3: Progressive Unauthorized Construction

```
┌─────────────────────────────────────────────────────────────┐
│  SCENARIO: SYSTEMATIC LAND ENCROACHMENT                     │
│  Location: Public land near city boundary                   │
│  Signal Type: Construction + Land clearance                 │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Week 1 (Detection #1):                                     │
│     Satellite: Sentinel-2                                  │
│     Detection: Land clearance (1 hectare)                  │
│     Classification: Tier 2 (Moderate priority)             │
│                                                             │
│     → ALERT:                                                │
│        • Field officer: Email                              │
│        • Message: "Possible unauthorized activity"         │
│                                                             │
│     → Actions:                                              │
│        • Site visit scheduled (48h SLA)                    │
│        • Building permits checked (none found)             │
│        • Warning notice posted on site                     │
│                                                             │
│  Week 2 (Detection #2):                                     │
│     Satellite: Landsat 8                                   │
│     Detection: Construction started (1.2 ha, +20% growth)  │
│     Frequency: 2nd detection in 7 days                     │
│     Classification: Tier 2 + Escalation (Repetition)      │
│                                                             │
│     → ESCALATED ALERT:                                      │
│        • Field officer + Manager: Telegram                 │
│        • Message: "Pattern confirmed, enforcement needed"  │
│                                                             │
│     → Actions:                                              │
│        • Legal notice issued (stop work order)             │
│        • Court hearing scheduled                           │
│        • Daily monitoring activated                        │
│                                                             │
│  Week 3 (Detection #3):                                     │
│     Satellite: Sentinel-2                                  │
│     Detection: Construction accelerated (2.5 ha, 2× growth)│
│     Frequency: 3rd detection in 14 days                    │
│     Status: Stop work order ignored                        │
│     Classification: Tier 2 + ESCALATION (Persistence)     │
│                                                             │
│     → ESCALATED ALERT:                                      │
│        • Officer + Manager + Director: SMS                 │
│        • Message: "Stop order defied, urgent action"       │
│                                                             │
│     → Actions:                                              │
│        • Enforcement team deployed                         │
│        • Construction equipment confiscated                │
│        • Perpetrators detained                             │
│        • Demolition order issued                           │
│                                                             │
│  Week 5 (Detection #4):                                     │
│     Satellite: Sentinel-2                                  │
│     Detection: Construction CONTINUES (4 ha, 4× growth)    │
│     Frequency: 4th detection in 28 days                    │
│     Status: 31 days since first detection (CHRONIC)        │
│     Classification: Tier 2 → UPGRADE TO TIER 1             │
│         (Systematic violation + 31+ days persistence)      │
│                                                             │
│     → CRITICAL ALERT:                                       │
│        • All above + Executive + Legal: Call               │
│        • Message: "Systematic violation, corruption risk"  │
│                                                             │
│     → Actions:                                              │
│        • Executive review ordered                          │
│        • Corruption investigation initiated                │
│        • Political connections investigated                │
│        • Public accountability statement                   │
│        • Forced demolition executed                        │
│        • Criminal charges filed                            │
│                                                             │
│  Week 6 (Resolution):                                       │
│     • Site cleared                                         │
│     • 2 officials suspended (corruption)                   │
│     • 3 perpetrators prosecuted                            │
│     • Land restored to public domain                       │
│                                                             │
│  OUTCOME:                                                   │
│     ✅ 4 hectares encroachment stopped                     │
│     ⚠️ 35 days delay (unacceptable)                        │
│     ✅ Corruption uncovered and addressed                  │
│     ❌ Demolition cost: $200K (could be avoided)           │
│                                                             │
│  LESSONS:                                                   │
│     • Week 1-3: Tier 2 appropriate (non-emergency)         │
│     • Week 5: Upgrade to Tier 1 critical (31+ days)        │
│     • Escalation logic worked (exposed corruption)         │
│     • Need stronger Week 1 enforcement (prevent growth)    │
│     • Executive review at 31 days: effective policy        │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 💻 Pseudocode التطبيق (Implementation Pseudocode)

### Main Evaluation Function

```python
"""
PHASE 19: INTELLIGENCE PRIORITIZATION & ESCALATION
Core evaluation function with 3-tier classification
"""

async def evaluate_change_event_phase19(
    change_event: ChangeEvent,
    org_id: int,
    historical_detections: List[ChangeEvent]  # Past detections for escalation
) -> ProcessedAlertPhase19:
    """
    Enhanced alert evaluation with Tier 1/2/3 classification and escalation logic.
    
    Overrides Phase 17 suppression rules for environmental crimes (Tier 1).
    """
    
    # ========================================================================
    # STEP 1: CLASSIFY PRIORITY TIER
    # ========================================================================
    
    priority_tier = classify_priority_tier(change_event)
    
    if priority_tier == 1:
        # TIER 1: CRITICAL - Environmental crime
        # NO SUPPRESSION, NO QUIET HOURS, INSTANT ALERT
        
        return await handle_tier1_critical(
            change_event=change_event,
            org_id=org_id,
            historical_detections=historical_detections
        )
    
    elif priority_tier == 2:
        # TIER 2: HIGH - Escalating threat
        # Apply escalation logic based on growth/repetition/time
        
        return await handle_tier2_escalating(
            change_event=change_event,
            org_id=org_id,
            historical_detections=historical_detections
        )
    
    else:
        # TIER 3: ANALYTICAL - Scheduled monitoring
        # Use Phase 17 rules (suppression, quiet hours, dedup)
        
        return await handle_tier3_analytical(
            change_event=change_event,
            org_id=org_id
        )


def classify_priority_tier(change_event: ChangeEvent) -> int:
    """
    Classify event into Tier 1/2/3 based on signal type and context.
    
    Returns:
        1 = CRITICAL (environmental crime, instant response)
        2 = HIGH (escalating threat, monitored)
        3 = ANALYTICAL (routine monitoring, scheduled)
    """
    
    # TIER 1 SIGNALS (Critical environmental crimes)
    TIER_1_SIGNALS = [
        "fire",                      # Active fire
        "burned_area",               # Post-fire damage
        "deforestation",             # Forest clearance
        "illegal_excavation",        # Mining/digging
        "water_pollution",           # Contamination
        "oil_spill",                 # Hydrocarbon release
        "protected_area_intrusion",  # National park violation
    ]
    
    # TIER 2 SIGNALS (Escalating changes)
    TIER_2_SIGNALS = [
        "construction_expansion",    # Building growing
        "land_encroachment",         # Illegal occupation
        "waste_dump_growth",         # Expanding landfill
        "vegetation_loss_pattern",   # Progressive clearing
        "shoreline_retreat",         # Water depletion
    ]
    
    # TIER 3 SIGNALS (Analytical monitoring)
    TIER_3_SIGNALS = [
        "seasonal_vegetation",       # Expected NDVI change
        "agricultural_cycle",        # Crop rotation
        "snow_coverage",             # Winter patterns
        "urban_heat_island",         # Temperature trends
        "beach_erosion",             # Geological process
    ]
    
    change_type = change_event.change_type
    
    # Check Tier 1 (Critical)
    if change_type in TIER_1_SIGNALS:
        return 1
    
    # Check if near critical infrastructure
    if is_near_critical_infrastructure(change_event.location):
        # Fire within 2km of pipeline = Tier 1
        if change_type in ["fire", "smoke", "heat_anomaly"]:
            return 1
    
    # Check if in protected area
    if is_in_protected_area(change_event.location):
        # Any significant change in protected area = Tier 1
        if change_event.severity_score > 50:
            return 1
    
    # Check Tier 2 (High)
    if change_type in TIER_2_SIGNALS:
        return 2
    
    # Default: Tier 3 (Analytical)
    return 3


async def handle_tier1_critical(
    change_event: ChangeEvent,
    org_id: int,
    historical_detections: List[ChangeEvent]
) -> ProcessedAlertPhase19:
    """
    Handle Tier 1 (CRITICAL) events: Environmental crimes.
    
    RULES:
    - NO suppression (every detection = alert)
    - NO quiet hours (alert 24/7)
    - NO deduplication (alert every time)
    - ALL notification channels
    - INSTANT delivery (0 delay)
    - Lower confidence threshold (0.5 instead of 0.7)
    - Smaller area threshold (0.001 km² instead of 0.01 km²)
    """
    
    # Override Phase 17 suppression rules
    policy_override = {
        "suppress": False,
        "quiet_hours": False,
        "dedup_enabled": False,
        "min_confidence": 0.5,      # Lower (bias toward alerting)
        "min_area_km2": 0.001,      # Smaller (100m × 100m)
    }
    
    # Get environmental-specific policy
    env_policy = get_environmental_policy(change_event.change_type, org_id)
    
    # Classify severity (use Phase 17 logic, but with lower thresholds)
    severity = classify_severity(change_event, env_policy)
    
    # Determine recipients (base + escalation)
    recipients = env_policy["tier1_recipients"]
    
    # Check if escalation needed (area, repetition, infrastructure proximity)
    escalation = calculate_tier1_escalation(
        change_event=change_event,
        historical_detections=historical_detections,
        env_policy=env_policy
    )
    
    if escalation["escalate"]:
        recipients.extend(escalation["additional_recipients"])
    
    # All notification channels for Tier 1
    channels = ["email", "telegram", "sms", "call"]
    
    # Create alert (will NOT be suppressed)
    alert = ProcessedAlertPhase19(
        change_event=change_event,
        priority_tier=1,
        severity=severity,
        should_send=True,               # ALWAYS True for Tier 1
        suppression_reason=None,        # NEVER suppressed
        channels=channels,
        recipients=recipients,
        escalation=escalation,
        policy_override=policy_override,
        sla_minutes=15,                 # 15 minute response requirement
        response_urgency="IMMEDIATE"
    )
    
    # Log as CRITICAL
    logger.critical(
        f"🚨 TIER 1 CRITICAL ALERT: {change_event.change_type} | "
        f"Location: {change_event.location} | "
        f"Severity: {severity.value} | "
        f"Recipients: {len(recipients)} | "
        f"Escalated: {escalation['escalate']}"
    )
    
    # Trigger automatic actions
    await execute_tier1_auto_actions(change_event, env_policy, escalation)
    
    return alert


async def handle_tier2_escalating(
    change_event: ChangeEvent,
    org_id: int,
    historical_detections: List[ChangeEvent]
) -> ProcessedAlertPhase19:
    """
    Handle Tier 2 (HIGH) events: Escalating threats.
    
    RULES:
    - Apply escalation logic (area, repetition, time, velocity)
    - Suppression allowed (but less aggressive than Tier 3)
    - Quiet hours respected (but critical alerts still sent)
    - Deduplication within 3 hours (vs 24 hours in Tier 3)
    - Recipients escalate based on threat growth
    """
    
    # Get policy
    policy = get_alert_policy(org_id, change_event.change_type)
    
    # Classify severity
    severity = classify_severity(change_event, policy)
    
    # Calculate escalation across 4 axes
    escalation = calculate_tier2_escalation(
        change_event=change_event,
        historical_detections=historical_detections,
        policy=policy
    )
    
    # Check if should upgrade to Tier 1
    if escalation["upgrade_to_tier1"]:
        logger.warning(f"⬆️ UPGRADING TO TIER 1: {escalation['reason']}")
        return await handle_tier1_critical(
            change_event=change_event,
            org_id=org_id,
            historical_detections=historical_detections
        )
    
    # Determine recipients (base + escalation)
    recipients = policy["base_recipients"]
    recipients.extend(escalation["additional_recipients"])
    
    # Determine channels based on escalation level
    channels = escalation["notification_channels"]
    
    # Apply RELAXED suppression rules (less strict than Tier 3)
    should_send, suppression_reason = await should_send_tier2_alert(
        change_event=change_event,
        policy=policy,
        severity=severity,
        escalation=escalation
    )
    
    alert = ProcessedAlertPhase19(
        change_event=change_event,
        priority_tier=2,
        severity=severity,
        should_send=should_send,
        suppression_reason=suppression_reason,
        channels=channels,
        recipients=recipients,
        escalation=escalation,
        sla_hours=escalation["sla_hours"],
        response_urgency="HIGH"
    )
    
    if should_send:
        logger.warning(
            f"⚠️ TIER 2 HIGH ALERT: {change_event.change_type} | "
            f"Escalation: {escalation['escalation_level']} | "
            f"Recipients: {len(recipients)} | "
            f"SLA: {escalation['sla_hours']}h"
        )
    else:
        logger.info(
            f"🔕 TIER 2 SUPPRESSED: {change_event.change_type} | "
            f"Reason: {suppression_reason.value}"
        )
    
    return alert


async def handle_tier3_analytical(
    change_event: ChangeEvent,
    org_id: int
) -> ProcessedAlertPhase19:
    """
    Handle Tier 3 (ANALYTICAL) events: Routine monitoring.
    
    RULES:
    - Full Phase 17 suppression rules apply
    - Quiet hours enforced
    - Deduplication within 24 hours
    - Recipients: analysts/planners (not field staff)
    - Batch processing acceptable
    - Weekly/monthly summary reports preferred over instant alerts
    """
    
    # Use standard Phase 17 evaluation
    policy = get_alert_policy(org_id, change_event.change_type)
    severity = classify_severity(change_event, policy)
    
    should_send, suppression_reason = await should_send_alert_phase17(
        change_event=change_event,
        policy=policy,
        severity=severity
    )
    
    # Tier 3: Send to analysts, not field staff
    recipients = ["analyst", "planner"]
    channels = ["email"]  # Email only for Tier 3
    
    alert = ProcessedAlertPhase19(
        change_event=change_event,
        priority_tier=3,
        severity=severity,
        should_send=should_send,
        suppression_reason=suppression_reason,
        channels=channels,
        recipients=recipients,
        escalation=None,  # No escalation for Tier 3
        sla_days=7,       # 7 day SLA (not urgent)
        response_urgency="ROUTINE",
        batch_processing=True
    )
    
    if should_send:
        logger.info(f"📊 TIER 3 ANALYTICAL: {change_event.change_type} (Email summary)")
    else:
        logger.debug(f"🔕 TIER 3 SUPPRESSED: {suppression_reason.value}")
    
    return alert


def calculate_tier2_escalation(
    change_event: ChangeEvent,
    historical_detections: List[ChangeEvent],
    policy: Dict
) -> Dict:
    """
    Calculate Tier 2 escalation based on 4 axes.
    """
    
    # Filter historical detections for same location (within 1 km)
    relevant_history = [
        event for event in historical_detections
        if event.change_type == change_event.change_type
        and calculate_distance(event.location, change_event.location) < 1000  # meters
    ]
    
    if not relevant_history:
        # First detection - no escalation
        return {
            "escalate": False,
            "escalation_level": "NONE",
            "additional_recipients": [],
            "notification_channels": ["email"],
            "sla_hours": 24,
            "upgrade_to_tier1": False
        }
    
    # Sort by date
    relevant_history.sort(key=lambda x: x.detection_date)
    
    # Get first detection date
    first_detection_date = relevant_history[0].detection_date
    days_active = (change_event.detection_date - first_detection_date).days
    
    # Get initial area
    initial_area_km2 = relevant_history[0].area_km2
    current_area_km2 = change_event.area_km2
    area_growth_factor = current_area_km2 / initial_area_km2 if initial_area_km2 > 0 else 1
    
    # Count detections in last 30 days
    cutoff_date = change_event.detection_date - timedelta(days=30)
    detection_count_30days = len([
        e for e in relevant_history
        if e.detection_date >= cutoff_date
    ]) + 1  # +1 for current detection
    
    # Calculate growth velocity (% per week)
    weeks_elapsed = days_active / 7 if days_active > 0 else 1
    growth_percent_per_week = ((area_growth_factor - 1) * 100) / weeks_elapsed if weeks_elapsed > 0 else 0
    
    # === AXIS 1: Area Growth ===
    area_escalation = calculate_area_escalation(
        current_area_km2=current_area_km2,
        initial_area_km2=initial_area_km2,
        recipients=policy["base_recipients"]
    )
    
    # === AXIS 2: Repetition Frequency ===
    repetition_escalation = calculate_repetition_escalation(
        detection_count_30days=detection_count_30days,
        recipients=policy["base_recipients"]
    )
    
    # === AXIS 3: Time Persistence ===
    time_escalation = calculate_time_persistence_escalation(
        days_active=days_active,
        recipients=policy["base_recipients"]
    )
    
    # === AXIS 4: Growth Velocity ===
    velocity_escalation = calculate_velocity_escalation(
        growth_percent_per_week=growth_percent_per_week,
        current_tier=2
    )
    
    # Merge escalations (take MAX across all axes)
    escalation = merge_escalations([
        area_escalation,
        repetition_escalation,
        time_escalation,
        velocity_escalation
    ])
    
    return escalation


def merge_escalations(escalations: List[Dict]) -> Dict:
    """
    Merge multiple escalation decisions into one final decision.
    Takes the MOST SEVERE across all axes.
    """
    
    # Get all unique recipients
    all_recipients = set()
    for esc in escalations:
        all_recipients.update(esc.get("recipients", []))
    
    # Get all channels (union)
    all_channels = set()
    for esc in escalations:
        all_channels.update(esc.get("channels", []))
    
    # Get minimum SLA (most urgent)
    min_sla = min([esc.get("sla_hours", 24) for esc in escalations])
    
    # Check if any axis recommends upgrade to Tier 1
    upgrade_to_tier1 = any([esc.get("upgrade_to_tier1", False) for esc in escalations])
    
    # Determine escalation level (based on minimum SLA)
    if min_sla <= 1:
        escalation_level = "CRITICAL"
    elif min_sla <= 4:
        escalation_level = "HIGH"
    elif min_sla <= 12:
        escalation_level = "MEDIUM"
    else:
        escalation_level = "LOW"
    
    return {
        "escalate": True,
        "escalation_level": escalation_level,
        "additional_recipients": list(all_recipients),
        "notification_channels": list(all_channels),
        "sla_hours": min_sla,
        "upgrade_to_tier1": upgrade_to_tier1
    }


async def execute_tier1_auto_actions(
    change_event: ChangeEvent,
    env_policy: Dict,
    escalation: Dict
):
    """
    Execute automatic actions for Tier 1 events.
    """
    
    auto_actions = env_policy.get("auto_actions", [])
    
    for action in auto_actions:
        try:
            if action == "dispatch_field_inspection_team":
                await dispatch_field_team(change_event.location)
                
            elif action == "generate_evidence_package":
                await generate_legal_evidence(change_event)
                
            elif action == "notify_local_authorities":
                await notify_authorities(change_event)
                
            elif action == "activate_satellite_monitoring_every_3_days":
                await schedule_frequent_monitoring(change_event.location, days=3)
                
            elif action == "shutdown_pipeline_section_if_within_500m":
                if is_near_pipeline(change_event.location, distance_m=500):
                    await shutdown_pipeline_section(change_event.location)
                    
            elif action == "dispatch_emergency_response_team":
                await dispatch_emergency_team(change_event)
                
            # ... more actions
            
        except Exception as e:
            logger.error(f"Auto-action failed: {action} | Error: {e}")


# ============================================================================
# DATA MODEL
# ============================================================================

@dataclass
class ProcessedAlertPhase19:
    """
    Enhanced alert with Phase 19 priority tier and escalation.
    """
    # Phase 17 fields
    change_event: ChangeEvent
    severity: AlertSeverity
    should_send: bool
    suppression_reason: Optional[SuppressionReason]
    channels: List[NotificationChannel]
    recipients: List[str]
    
    # Phase 19 additions
    priority_tier: int  # 1 = CRITICAL, 2 = HIGH, 3 = ANALYTICAL
    escalation: Optional[Dict]  # Escalation details (Tier 2 only)
    policy_override: Optional[Dict]  # Overrides for Tier 1
    
    # SLA tracking
    sla_minutes: Optional[int] = None  # For Tier 1
    sla_hours: Optional[int] = None    # For Tier 2
    sla_days: Optional[int] = None     # For Tier 3
    
    response_urgency: str = "ROUTINE"  # IMMEDIATE | HIGH | ROUTINE
    batch_processing: bool = False     # True for Tier 3
    
    processed_at: datetime = field(default_factory=datetime.now)
```

---

## 🔗 التكامل مع Phase 17

### Override Points

Phase 19 **extends** Phase 17, not replaces it. Integration points:

```python
# In alert_policy_engine.py (Phase 17)

async def evaluate_change_event(
    change_event: ChangeEvent,
    org_id: int,
    policy_id: Optional[int] = None
) -> ProcessedAlert:
    """
    Original Phase 17 function.
    
    MODIFICATION FOR PHASE 19:
    Add classification check before applying Phase 17 rules.
    """
    
    # === PHASE 19 ADDITION: Check priority tier ===
    from phase19_escalation import classify_priority_tier, handle_tier1_critical
    
    priority_tier = classify_priority_tier(change_event)
    
    if priority_tier == 1:
        # Tier 1: Bypass Phase 17 suppression completely
        alert_phase19 = await handle_tier1_critical(
            change_event=change_event,
            org_id=org_id,
            historical_detections=[]  # TODO: Fetch from DB
        )
        
        # Convert Phase 19 alert → Phase 17 alert (for compatibility)
        return ProcessedAlert(
            change_event=change_event,
            severity=alert_phase19.severity,
            should_send=True,  # ALWAYS True for Tier 1
            suppression_reason=None,
            channels=alert_phase19.channels,
            recipients=alert_phase19.recipients,
            policy_id=policy_id,
            policy_name=f"[TIER 1 CRITICAL] {change_event.change_type}"
        )
    
    # === PHASE 17 ORIGINAL CODE (for Tier 2/3) ===
    # Get applicable policy
    if policy_id:
        policy = self.policies.get(policy_id)
        # ... rest of Phase 17 logic
```

### Configuration Flag

```python
# config.py

PHASE_19_ENABLED = os.getenv("PHASE_19_ENABLED", "true").lower() == "true"

if PHASE_19_ENABLED:
    logger.info("✅ Phase 19: Intelligence Prioritization & Escalation ENABLED")
    logger.info("   → Tier 1 events bypass Phase 17 suppression")
    logger.info("   → Tier 2 events use escalation logic")
    logger.info("   → Tier 3 events use Phase 17 rules")
else:
    logger.info("⚠️ Phase 19 DISABLED - using Phase 17 rules only")
```

### Database Schema Extension

```sql
-- Add priority_tier to intelligence_execution_log

ALTER TABLE intelligence_execution_log
ADD COLUMN priority_tier INTEGER,  -- 1 = CRITICAL, 2 = HIGH, 3 = ANALYTICAL
ADD COLUMN escalation_level VARCHAR(50),  -- NONE, LOW, MEDIUM, HIGH, CRITICAL
ADD COLUMN escalation_reason TEXT,
ADD COLUMN sla_minutes INTEGER,
ADD COLUMN sla_hours INTEGER,
ADD COLUMN response_urgency VARCHAR(20),  -- IMMEDIATE, HIGH, ROUTINE
ADD COLUMN auto_actions_executed TEXT[];  -- Array of actions executed

-- Add index for fast Tier 1 queries
CREATE INDEX idx_priority_tier ON intelligence_execution_log(priority_tier);
CREATE INDEX idx_response_urgency ON intelligence_execution_log(response_urgency);

-- Add escalation tracking table
CREATE TABLE intelligence_escalation_log (
    id SERIAL PRIMARY KEY,
    execution_log_id INTEGER REFERENCES intelligence_execution_log(id),
    escalation_axis VARCHAR(50),  -- 'area', 'repetition', 'time', 'velocity'
    previous_value FLOAT,
    current_value FLOAT,
    growth_factor FLOAT,
    escalation_level VARCHAR(50),
    additional_recipients TEXT[],
    escalated_at TIMESTAMP DEFAULT NOW()
);

-- Add Tier 1 response tracking
CREATE TABLE tier1_response_log (
    id SERIAL PRIMARY KEY,
    alert_id INTEGER REFERENCES intelligence_execution_log(id),
    alert_sent_at TIMESTAMP,
    first_response_at TIMESTAMP,
    response_time_minutes INTEGER,
    responder_name VARCHAR(255),
    action_taken TEXT,
    outcome VARCHAR(100),  -- 'verified_true', 'verified_false', 'in_progress'
    notes TEXT
);
```

---

## ✅ قائمة التحقق للتنفيذ

### Development Tasks

| Task | Priority | Effort | Status |
|------|----------|--------|--------|
| **1. Core Classification Logic** | 🔴 P0 | 2 days | ⏸️ Next |
| - Implement `classify_priority_tier()` | 🔴 P0 | 4h | ⏸️ |
| - Define Tier 1/2/3 signal lists | 🔴 P0 | 2h | ⏸️ |
| - Add protected area checking | 🔴 P0 | 3h | ⏸️ |
| - Add infrastructure proximity checking | 🔴 P0 | 3h | ⏸️ |
| **2. Tier 1 Critical Handler** | 🔴 P0 | 3 days | ⏸️ |
| - Implement `handle_tier1_critical()` | 🔴 P0 | 4h | ⏸️ |
| - Override Phase 17 suppression rules | 🔴 P0 | 2h | ⏸️ |
| - Environmental policy loader | 🔴 P0 | 3h | ⏸️ |
| - Auto-action executor | 🟠 P1 | 6h | ⏸️ |
| **3. Tier 2 Escalation Logic** | 🟠 P1 | 4 days | ⏸️ |
| - Implement 4-axis escalation | 🟠 P1 | 8h | ⏸️ |
| - Area growth calculator | 🟠 P1 | 3h | ⏸️ |
| - Repetition frequency calculator | 🟠 P1 | 3h | ⏸️ |
| - Time persistence calculator | 🟠 P1 | 3h | ⏸️ |
| - Growth velocity calculator | 🟠 P1 | 3h | ⏸️ |
| - Escalation merger | 🟠 P1 | 2h | ⏸️ |
| - Upgrade to Tier 1 logic | 🟠 P1 | 2h | ⏸️ |
| **4. Environmental Policies** | 🟠 P1 | 2 days | ⏸️ |
| - Forestry protection policy | 🟠 P1 | 3h | ⏸️ |
| - Water body protection policy | 🟠 P1 | 3h | ⏸️ |
| - Protected area policy | 🟠 P1 | 3h | ⏸️ |
| - Oil/gas infrastructure policy | 🟠 P1 | 3h | ⏸️ |
| **5. Database Extensions** | 🟡 P2 | 1 day | ⏸️ |
| - Alter `intelligence_execution_log` | 🟡 P2 | 1h | ⏸️ |
| - Create `intelligence_escalation_log` | 🟡 P2 | 1h | ⏸️ |
| - Create `tier1_response_log` | 🟡 P2 | 1h | ⏸️ |
| - Add indexes | 🟡 P2 | 30min | ⏸️ |
| **6. Phase 17 Integration** | 🔴 P0 | 1 day | ⏸️ |
| - Add Phase 19 check in `evaluate_change_event()` | 🔴 P0 | 2h | ⏸️ |
| - Add configuration flag | 🔴 P0 | 30min | ⏸️ |
| - Backward compatibility testing | 🔴 P0 | 3h | ⏸️ |
| **7. Testing** | 🔴 P0 | 3 days | ⏸️ |
| - Tier 1 test scenarios (5 scenarios) | 🔴 P0 | 6h | ⏸️ |
| - Tier 2 escalation test scenarios (8 scenarios) | 🔴 P0 | 8h | ⏸️ |
| - End-to-end integration tests | 🔴 P0 | 4h | ⏸️ |
| **8. Documentation** | 🟡 P2 | 1 day | ✅ Done |
| - Phase 19 report (this document) | 🟡 P2 | 6h | ✅ |
| - Update Phase 17 documentation | 🟡 P2 | 2h | ⏸️ |
| - API documentation update | 🟡 P2 | 2h | ⏸️ |

---

## 📊 متريكات النجاح (Success Metrics)

### Tier 1 Metrics

```python
TIER_1_SUCCESS_METRICS = {
    # Response time
    "alert_latency_minutes": {
        "target": 15,     # Alert within 15 minutes of detection
        "critical": 30,   # Must be under 30 minutes
    },
    
    # False negatives (missed environmental crimes)
    "false_negative_rate": {
        "target": 0.01,   # <1% miss rate
        "critical": 0.05, # Must be under 5%
    },
    
    # Response effectiveness
    "response_time_minutes": {
        "target": 120,    # Human responds within 2 hours
        "critical": 240,  # Must respond within 4 hours
    },
    
    # Suppression (should be ZERO for Tier 1)
    "suppression_rate": {
        "target": 0.0,    # 0% suppression for Tier 1
        "critical": 0.05, # Must be under 5%
    },
    
    # False positives (acceptable for Tier 1)
    "false_positive_rate": {
        "acceptable": 0.30,  # 30% false positives OK (better safe than sorry)
        "warning": 0.50,     # >50% needs investigation
    },
}
```

### Tier 2 Metrics

```python
TIER_2_SUCCESS_METRICS = {
    # Escalation effectiveness
    "escalation_triggered_rate": {
        "target": 0.20,   # 20% of Tier 2 events escalate
        "warning": 0.50,  # >50% might indicate over-escalation
    },
    
    # Upgrade to Tier 1 rate
    "upgrade_to_tier1_rate": {
        "target": 0.05,   # 5% of Tier 2 → Tier 1
        "warning": 0.20,  # >20% might indicate misclassification
    },
    
    # Executive escalation (31+ days persistence)
    "executive_escalation_rate": {
        "target": 0.02,   # 2% reach executive level
        "warning": 0.10,  # >10% indicates systemic enforcement failure
    },
    
    # Resolution time
    "median_resolution_days": {
        "target": 14,     # Resolved within 2 weeks
        "critical": 30,   # Must resolve within 1 month
    },
}
```

### Tier 3 Metrics

```python
TIER_3_SUCCESS_METRICS = {
    # Continue using Phase 17 metrics
    "suppression_rate": {
        "target": 0.50,   # 50% suppression (spam prevention)
    },
    
    "false_positive_rate": {
        "target": 0.10,   # <10% false positives
    },
    
    # Batch efficiency
    "batch_processing_rate": {
        "target": 0.80,   # 80% processed in batches
    },
}
```

---

## 🎯 الخلاصة (Summary)

### Phase 19 في جملة واحدة:

**"فصل الجرائم البيئية (تنبيه فوري) عن التحليل الروتيني (تقارير دورية)"**

### التحسينات الرئيسية على Phase 17:

```
Phase 17 (Before):
   All changes → Generic 50% suppression → Alerts

Phase 19 (After):
   Tier 1 (Crimes)  → 0% suppression, 24/7, ALL channels → INSTANT
   Tier 2 (Threats) → Escalation logic → Dynamic response
   Tier 3 (Analysis)→ Phase 17 rules → Weekly reports
```

### الأثر المتوقع:

| Metric | Phase 17 | Phase 19 | Improvement |
|--------|----------|----------|-------------|
| **Tier 1 Detection-to-Alert** | 6-24 hours | 15 minutes | -96% |
| **Environmental Crime Miss Rate** | 10-20% | <1% | -95% |
| **False Alert Fatigue** | High | Low | ✅ |
| **Executive Visibility** | None | Automatic (31+ days) | ✅ |
| **Economic Damage Prevented** | Unknown | Measurable | ✅ |

### رسالة ختامية:

Phase 19 ≠ New features  
Phase 19 = **Responsibility & Speed**

الفرق بين "نظام مراقبة" و "نظام منع الجرائم"

---

**تم بحمد الله**  
**فريق مشروع الموظفين الرقميين**  
**27 فبراير 2026**

**Document Version**: 1.0  
**Classification**: Internal - Environmental Protection  
**Next Phase**: Implementation & Testing (2 weeks)
