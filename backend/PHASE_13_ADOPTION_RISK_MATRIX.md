# 📊 PHASE 13: ADOPTION RISK MATRIX

**Date:** February 26, 2026  
**Project:** Digital Employees Pilot - Change Management  
**Purpose:** Identify, assess, and mitigate adoption risks

---

## RISK ASSESSMENT FRAMEWORK

### Risk Scoring

**Likelihood:** 1 (Very Unlikely) → 5 (Almost Certain)  
**Impact:** 1 (Minimal) → 5 (Critical)  
**Risk Score:** Likelihood × Impact (1-25)

**Risk Levels:**
- 🟢 **LOW (1-5):** Monitor only
- 🟡 **MEDIUM (6-11):** Active mitigation
- 🟠 **HIGH (12-16):** Priority mitigation + contingency
- 🔴 **CRITICAL (17-25):** Immediate action + executive escalation

---

## ADOPTION RISK MATRIX

### CATEGORY 1: USER RESISTANCE RISKS

#### Risk 1.1: Manager Passive Resistance

| Attribute | Value |
|-----------|-------|
| **Risk ID** | ADO-001 |
| **Description** | Manager logs in but doesn't actively use system, continues WhatsApp/email coordination |
| **Likelihood** | 3 (Possible) |
| **Impact** | 5 (Critical - cascades to entire team) |
| **Risk Score** | **15** 🟠 **HIGH** |
| **Category** | Behavioral |

**Early Warning Signs:**
- ✓ Manager has account but <3 actions/week
- ✓ WhatsApp group activity unchanged from baseline
- ✓ Team reports: "Manager asked approval via message, not system"
- ✓ Dashboard shows: No dashboard logins in 3+ days

**Root Causes:**
- Fear of losing control ("System decides, not me")
- Comfort with known process (WhatsApp works)
- Distrust of automation ("What if it fails?")
- Status threat ("My role diminished")

**Mitigation Strategy:**

**Week -1 (Pre-Launch):**
- ✅ 1-on-1 with Director: Position manager as champion, not victim
- ✅ Show dashboard: "More control, not less - see everything real-time"
- ✅ Emphasize: Manager has veto power, system recommends, you decide

**Week 1-2 (Monitoring):**
- ✅ Daily check: Monitor manager actions in system logs
- ✅ If <3 actions/day: Personal check-in (non-accusatory)
- ✅ Ask: "What's blocking you? Technical or process?"

**Week 3 (Intervention if needed):**
- ✅ Director involvement: "This is institutional priority"
- ✅ Show data: Team faster by 50% when manager uses system
- ✅ Ultimatum (gentle): Week 4 requires system usage

**Contingency Plan:**
- Replace manager as pilot champion (Sara becomes interim)
- Extend pilot 30 days with new champion
- Escalate to Director for organizational support

**Success Criteria:**
- Manager uses system ≥5 times/day by Week 2
- WhatsApp group usage drops 50% by Week 3
- Manager publicly endorses system in team meeting

---

#### Risk 1.2: Field Technician Technical Rejection

| Attribute | Value |
|-----------|-------|
| **Risk ID** | ADO-002 |
| **Description** | Technicians want to use system but mobile app fails (crashes, no signal, photo upload issues) |
| **Likelihood** | 4 (Likely - field conditions unpredictable) |
| **Impact** | 4 (High - blocks field operations) |
| **Risk Score** | **16** 🟠 **HIGH** |
| **Category** | Technical |

**Early Warning Signs:**
- ✓ Support tickets: "App crashed", "Can't upload photo"
- ✓ Technician reports: "Tried but failed, used paper instead"
- ✓ Low field report submission rate (<50% of jobs)
- ✓ High technician frustration in surveys

**Root Causes:**
- Older phones (Android 8, low memory)
- Poor field connectivity (desert areas, underground)
- Large photo files (4G upload slow)
- App bugs (edge cases not tested)

**Mitigation Strategy:**

**Week -1 (Pre-Launch):**
- ✅ Test app on each technician's actual phone (not dev phones!)
- ✅ Provide 4G hotspots if phone tethering insufficient
- ✅ Enable offline mode (cache data, sync when connected)
- ✅ Compress photos automatically (reduce upload size 80%)

**Week 1 (Monitoring):**
- ✅ Real-time error monitoring: Admin gets alert on crashes
- ✅ Daily check-in: "Any tech issues today?"
- ✅ Priority support: Technical issues fixed within 24h

**Week 2-3 (Optimization):**
- ✅ Hotfix critical bugs (crash on photo upload, etc.)
- ✅ Provide backup phones (1-2 newer Android devices)
- ✅ Simplify UI if confusion (A/B test with 1 technician)

**Contingency Plan:**
- SMS fallback: If app truly broken, SMS bot (text-only reports)
- Phone call backup: Admin takes report over phone, enters manually
- Extend pilot 2 weeks while fixing technical issues

**Success Criteria:**
- ≥90% field reports submitted via app (not paper)
- <5 technical support tickets per week
- Technician satisfaction ≥3.5/5 on mobile UX

---

#### Risk 1.3: Office Coordinator Overwhelm

| Attribute | Value |
|-----------|-------|
| **Risk ID** | ADO-003 |
| **Description** | Coordinator struggles to learn system while managing high citizen volume |
| **Likelihood** | 2 (Unlikely - simple workflow) |
| **Impact** | 3 (Medium - delays citizen intake) |
| **Risk Score** | **6** 🟡 **MEDIUM** |
| **Category** | Training |

**Early Warning Signs:**
- ✓ Coordinator takes >5 min per request (target: 2 min)
- ✓ Requests created with errors (wrong location, wrong priority)
- ✓ Coordinator stress signals: "Too much to learn"
- ✓ Citizens complain: "Office slow now"

**Root Causes:**
- Learning curve during high-volume period
- Fear of making mistakes in new system
- No muscle memory yet (week 1)
- Citizens asking questions coordinator can't answer

**Mitigation Strategy:**

**Week -1:**
- ✅ Training with real scenarios (not abstract)
- ✅ Cheat sheet laminated card (on desk, quick reference)
- ✅ Practice 20 test requests (builds confidence)

**Week 1:**
- ✅ Admin shadowing (sits next to coordinator first 2 days)
- ✅ Reduce citizen walk-ins (phone/Telegram only for Week 1)
- ✅ Template responses: Pre-written citizen updates

**Week 2+:**
- ✅ Peer learning: Coordinator teaches 1 new person (reinforces learning)
- ✅ Celebrate speed: "Now 2 min per request! Down from 10 min!"

**Contingency Plan:**
- Assign backup coordinator (Sara helps during peak hours)
- Extend training 2-3 days if needed
- Reduce pilot scope temporarily (maintenance only, no finance)

**Success Criteria:**
- Request creation time: <3 min average by Week 2
- Error rate: <10% (wrong data)
- Coordinator confidence: ≥4/5 by Week 3

---

### CATEGORY 2: SHADOW WORKFLOW RISKS

#### Risk 2.1: Parallel WhatsApp Process Persists

| Attribute | Value |
|-----------|-------|
| **Risk ID** | SHA-001 |
| **Description** | Team uses system for logging only, real coordination stays in WhatsApp groups |
| **Likelihood** | 4 (Likely - strong habit) |
| **Impact** | 5 (Critical - audit trail lost, defeats purpose) |
| **Risk Score** | **20** 🔴 **CRITICAL** |
| **Category** | Behavioral |

**Early Warning Signs:**
- ✓ System shows all requests "approved" in <1h (suspiciously fast)
- ✓ WhatsApp group message volume unchanged
- ✓ Field reports generic/copy-paste (not real data)
- ✓ Citizen complaints: "You said fixed, but status shows pending"

**Root Causes:**
- WhatsApp more familiar, faster (perceived)
- Team trust each other, not system
- Fear system will "catch mistakes"
- Social dynamics (group chat builds team cohesion)

**Mitigation Strategy:**

**Week 1-2 (Detect):**
- ✅ Monitor WhatsApp group (with permission): Compare to system logs
- ✅ Random audits: Call citizens, verify status matches system
- ✅ Cross-reference: Technician reports "completed" but citizen says "not started"

**Week 2 (Confront - Non-Accusatory):**
- ✅ Team meeting: "We noticed some inconsistencies..."
- ✅ Ask: "WHY using WhatsApp still? What's system not doing?"
- ✅ Address root cause: If system truly slower, fix it

**Week 3 (Enforce):**
- ✅ Director announcement: "System is official record, WhatsApp social only"
- ✅ Audit trail emphasis: "For your protection (disputes, accusations)"
- ✅ Consequences (gentle): "Continued bypass may affect expansion decision"

**Week 4 (Validate):**
- ✅ WhatsApp should drop to social only (<5 messages/day)
- ✅ System data should match reality (citizen validation)

**Contingency Plan:**
- If bypass rate >40%: Pause pilot, root cause analysis
- Address friction: If system truly harder, simplify further
- Manager mandate: "Use system or explain why in writing"

**Success Criteria:**
- WhatsApp work messages: ≤5/day (down from 50+)
- System bypass rate: <20% by Week 3
- Audit trail complete: 100% of requests have full history

---

#### Risk 2.2: Excel Tracking Continues

| Attribute | Value |
|-----------|-------|
| **Risk ID** | SHA-002 |
| **Description** | Coordinator or manager maintains parallel Excel tracker "just in case" |
| **Likelihood** | 3 (Possible - security blanket behavior) |
| **Impact** | 3 (Medium - duplicate effort, but not blocking) |
| **Risk Score** | **9** 🟡 **MEDIUM** |
| **Category** | Behavioral |

**Early Warning Signs:**
- ✓ Coordinator seen updating Excel during work hours
- ✓ Manager references Excel in meetings, not dashboard
- ✓ Team asks: "What's the Excel say?" instead of checking system

**Root Causes:**
- Distrust: "What if system loses data?"
- Habit: Excel comfortable, 10 years of muscle memory
- Control: "I know where everything is in MY spreadsheet"

**Mitigation Strategy:**

**Week 1-2 (Allow):**
- ✅ "Week 1-2: Both OK for validation. Week 3+: System only."
- ✅ Show data integrity: Daily backup logs, zero data loss

**Week 2 (Comparison):**
- ✅ Admin generates report: Excel vs System accuracy
- ✅ Show: System has MORE data (time stamps, photos, audit trail)
- ✅ Highlight: Excel takes 30 min/day to update, system auto-updates

**Week 3 (Phase Out):**
- ✅ Gentle nudge: "Excel still needed? System has everything."
- ✅ Offer: "Export system data to Excel if you want backup"

**Week 4 (Enforce):**
- ✅ Excel should be read-only archive (historical reference only)
- ✅ New requests: System only

**Contingency Plan:**
- If absolutely needed: Allow Excel export (read-only)
- Address root cause: If data loss fear, show backup strategy

**Success Criteria:**
- Excel update frequency: 0 times/week by Week 4
- All status checks: Dashboard, not Excel

---

### CATEGORY 3: SYSTEM FAILURE RISKS

#### Risk 3.1: Critical System Downtime

| Attribute | Value |
|-----------|-------|
| **Risk ID** | SYS-001 |
| **Description** | System crashes/unavailable for >4 hours during business hours |
| **Likelihood** | 2 (Unlikely - tested infrastructure) |
| **Impact** | 5 (Critical - operations halt, trust destroyed) |
| **Risk Score** | **10** 🟡 **MEDIUM** |
| **Category** | Technical |

**Early Warning Signs:**
- ✓ System health checks fail
- ✓ Users report: "Can't log in", "Bot not responding"
- ✓ Error logs spike (database timeout, server overload)

**Root Causes:**
- Infrastructure: Server crash, database corruption
- Load: More users than expected (scaling issue)
- Configuration: Pilot-specific setting breaks production
- External: Internet outage, cloud provider issue

**Mitigation Strategy:**

**Prevention:**
- ✅ 24/7 monitoring: Auto-alerts on degraded performance
- ✅ Load testing: Simulate 3× expected pilot load
- ✅ Redundancy: Backup server, hot failover
- ✅ Health checks: Every 5 minutes, alert if 2 consecutive fails

**Response (0-1 hour):**
- ✅ Admin notified immediately (SMS + Telegram)
- ✅ Activate backup communication: Phone tree, WhatsApp broadcast
- ✅ Status page: "System under maintenance, back in X hours"

**Response (1-4 hours):**
- ✅ IT hotfix OR rollback to last known good state
- ✅ Parallel process: Paper forms + phone calls (temporary)
- ✅ Stakeholder update: Honest communication (what happened, ETA)

**Response (4+ hours):**
- ✅ Pause pilot: Return to old process completely
- ✅ Root cause analysis: Full post-mortem
- ✅ Go/No-Go decision: Fix and re-launch OR abort pilot

**Contingency Plan:**
- Backup process documented (poster in office: "If system down, call...")
- Phone tree activated (manager → technicians → coordinator)
- Paper forms available (in drawer, emergency use only)

**Success Criteria:**
- System uptime: ≥99% (7.2 hours downtime allowed over 30 days)
- If downtime occurs: Recovery <2 hours
- User confidence maintained (transparent communication)

---

#### Risk 3.2: Data Loss or Corruption

| Attribute | Value |
|-----------|-------|
| **Risk ID** | SYS-002 |
| **Description** | Request data lost, photos corrupted, or approval records incorrect |
| **Likelihood** | 1 (Very Unlikely - multiple backups) |
| **Impact** | 5 (Critical - audit trail lost, trust destroyed) |
| **Risk Score** | **5** 🟢 **LOW** |
| **Category** | Technical |

**Early Warning Signs:**
- ✓ User reports: "Request disappeared"
- ✓ Audit trail has gaps (missing timestamps)
- ✓ Photos show broken links
- ✓ Budget calculations don't match manual check

**Root Causes:**
- Database bugs (delete cascade error)
- Storage failure (photo server disk full)
- Sync issues (offline mode data lost)
- Human error (admin accidentally deletes)

**Mitigation Strategy:**

**Prevention:**
- ✅ Hourly backups (full snapshot)
- ✅ Transaction logs (every action logged immutably)
- ✅ Soft deletes (data marked deleted, not actually removed)
- ✅ Integrity checks (daily automated validation)

**Detection:**
- ✅ Daily report: Request count, photo count, approval count
- ✅ Anomaly alerts: "50 requests yesterday, 10 today - investigate!"

**Response:**
- ✅ Restore from backup (last hourly snapshot)
- ✅ Transaction log replay (rebuild from logs)
- ✅ Manual data recovery (contact users, reconstruct)

**Contingency Plan:**
- If major data loss: Pause pilot, recover data, compensate users
- Transparency: Full disclosure of what was lost, how recovered
- Trust rebuild: Additional safeguards, external audit

**Success Criteria:**
- Zero data loss incidents
- If data issue: Recovery <4 hours, 100% data restored

---

### CATEGORY 4: SOCIAL & POLITICAL RISKS

#### Risk 4.1: Champion Departure or Loss of Support

| Attribute | Value |
|-----------|-------|
| **Risk ID** | POL-001 |
| **Description** | Key champion (Manager Fahad or Director) leaves, loses interest, or actively opposes |
| **Likelihood** | 2 (Unlikely but possible) |
| **Impact** | 5 (Critical - pilot loses institutional backing) |
| **Risk Score** | **10** 🟡 **MEDIUM** |
| **Category** | Political |

**Early Warning Signs:**
- ✓ Champion misses pilot meetings (was always present before)
- ✓ Reduced system usage (champion not modeling behavior)
- ✓ Negative comments: "Maybe this isn't working..."
- ✓ Organizational rumors: Director moving to new role

**Root Causes:**
- Personal: Health issue, family emergency, job change
- Professional: Pressures from other departments, director overruled
- Political: Lost faith in pilot (results not meeting expectations)

**Mitigation Strategy:**

**Prevention:**
- ✅ Multiple champions: Manager + Section Manager + IT Lead
- ✅ Document early wins (so new champion sees value)
- ✅ Stakeholder map: Identify backup supporters

**Detection:**
- ✅ Weekly 1-on-1 with champion: Gauge commitment level
- ✅ Monitor actions: If champion stops using system, red flag

**Response:**
- ✅ If departure: Smooth transition to backup champion (Sara)
- ✅ If loss of faith: Deep dive - address root concerns
- ✅ Executive brief: Show data to new leader if changeover

**Contingency Plan:**
- Escalate to Director: Institutional commitment beyond individuals
- Pause pilot if absolutely no champion available
- Re-launch with new champion + fresh mandate

**Success Criteria:**
- Champion active throughout pilot (≥3 visible actions/week)
- Backup champion identified and ready (Sara)
- If changeover: Smooth transition, no momentum loss

---

### CATEGORY 5: EXTERNAL RISKS

#### Risk 5.1: Citizen Backlash

| Attribute | Value |
|-----------|-------|
| **Risk ID** | EXT-001 |
| **Description** | Citizens complain: "Old way was faster", "I don't have Telegram", "Too complicated" |
| **Likelihood** | 3 (Possible - change always has critics) |
| **Impact** | 3 (Medium - bad PR, but not blocking) |
| **Risk Score** | **9** 🟡 **MEDIUM** |
| **Category** | External |

**Early Warning Signs:**
- ✓ Citizen satisfaction drops (from 3.2/5 to <3.0/5)
- ✓ Social media complaints
- ✓ Walk-ins to office: "The old way was better"
- ✓ Director receives citizen complaints

**Root Causes:**
- Genuine: System slower for some citizens (elderly, no Telegram)
- Perception: Change = bad (even if objectively better)
- Communication failure: Citizens don't understand benefits

**Mitigation Strategy:**

**Prevention:**
- ✅ Citizen communication: "Faster updates, track anytime"
- ✅ Multiple channels: Telegram, SMS, phone (not Telegram-only)
- ✅ Pilot messaging: "We're testing, your feedback welcome"

**Monitoring:**
- ✅ Post-completion survey: "How was your experience?"
- ✅ Social media monitoring: Track mentions
- ✅ Office feedback: Coordinator notes citizen comments

**Response:**
- ✅ If valid complaints: Fix quickly (add phone option, simplify)
- ✅ If perception: Show data ("Average resolution time: 12h vs 32h before")
- ✅ Testimonials: Share positive citizen experiences

**Contingency Plan:**
- Public statement: "Pilot phase, learning from feedback"
- Add more traditional channels if needed (phone, walk-in preserved)
- Emphasize: Citizens don't need Telegram (coordinator can create for them)

**Success Criteria:**
- Citizen satisfaction: ≥4.0/5 (up from 3.2/5)
- Complaints: <5% of citizens (acceptable for change)
- Net Promoter Score: Positive (more promoters than detractors)

---

## RISK MITIGATION TIMELINE

### Week -1 (Pre-Launch)
- ✅ Mitigate ADO-001: Manager champion alignment
- ✅ Mitigate ADO-002: Test technician phones, provide hotspots
- ✅ Mitigate SYS-001: Load testing, backup procedures tested

### Week 1 (Monitoring)
- 🔍 Monitor ADO-001, ADO-002, ADO-003: Early warning signs
- 🔍 Monitor SHA-001: WhatsApp activity vs system usage
- ✅ Support: Admin available 24/7, quick response to techs

### Week 2 (Intervention if Needed)
- 🚨 If ADO-001 triggered: Manager intervention
- 🚨 If ADO-002 triggered: Technical hotfixes
- 🔍 Monitor SHA-001: Detect shadow workflows

### Week 3 (Enforcement)
- 🚨 If SHA-001 >20%: Confront and enforce
- 🔍 Validate: All risks reduced or contained
- ✅ Celebrate wins: Risks that didn't materialize

### Week 4 (Validation)
- 📊 Final risk assessment: Which risks were real?
- 📋 Lessons learned: Update risk matrix for future rollouts
- ✅ Go/No-Go: Risk level acceptable for expansion?

---

## RISK DASHBOARD (Live Monitoring)

**Week-by-Week Risk Tracking:**

| Risk ID | Risk Name | Week 1 Status | Week 2 Status | Week 3 Status | Week 4 Status |
|---------|-----------|---------------|---------------|---------------|---------------|
| ADO-001 | Manager resistance | 🟡 Monitor | 🟢 Low threat | 🟢 Resolved | ✅ Closed |
| ADO-002 | Tech failures | 🟠 High alert | 🟡 Mitigating | 🟢 Stabilized | ✅ Closed |
| ADO-003 | Coordinator overwhelm | 🟡 Monitor | 🟢 No issue | 🟢 No issue | ✅ Closed |
| SHA-001 | WhatsApp persist | 🟠 Detecting | 🟠 Confronting | 🟡 Reducing | 🟢 Acceptable |
| SHA-002 | Excel continues | 🟢 Allowed | 🟡 Encouraging system | 🟢 Phased out | ✅ Closed |
| SYS-001 | System downtime | 🟢 Stable | 🟢 Stable | 🟢 Stable | ✅ No incidents |
| SYS-002 | Data loss | 🟢 Stable | 🟢 Stable | 🟢 Stable | ✅ No incidents |
| POL-001 | Champion departure | 🟢 Strong | 🟢 Strong | 🟢 Strong | ✅ Champion active |
| EXT-001 | Citizen backlash | 🟡 Monitoring | 🟢 Positive | 🟢 Very positive | ✅ Net positive |

---

## SUMMARY & RECOMMENDATIONS

### Critical Risks (Require Immediate Attention)
1. **SHA-001:** WhatsApp persistence (Score: 20) 🔴
   - Action: Week 2 detection, Week 3 enforcement
   - Owner: Department Manager

### High Risks (Priority Mitigation)
2. **ADO-001:** Manager passive resistance (Score: 15) 🟠
   - Action: Daily monitoring, personal check-ins
   - Owner: Project Lead

3. **ADO-002:** Technical failures (Score: 16) 🟠
   - Action: 24h technical support, hotfixes
   - Owner: System Admin

### Medium Risks (Active Monitoring)
4. **SYS-001:** System downtime (Score: 10) 🟡
5. **POL-001:** Champion departure (Score: 10) 🟡

### Overall Risk Level: 🟡 **MEDIUM**
- **Assessment:** Manageable with active mitigation
- **Recommendation:** **PROCEED** with pilot, vigilant monitoring
- **Condition:** Daily risk review meetings Week 1-2

---

**Risk Matrix Last Updated:** February 26, 2026  
**Next Review:** Daily (Week 1-2), Weekly (Week 3-4)  
**Risk Owner:** Project Lead + System Admin
