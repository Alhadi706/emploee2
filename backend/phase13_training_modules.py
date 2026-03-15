"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🎓 PHASE 13: ROLE-SPECIFIC TRAINING MODULES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Complete training scripts for each pilot role (15 minutes each)

ROLES COVERED:
1. Office Coordinator (Request intake)
2. Department Manager (Approvals)
3. Section Manager (Operations)
4. Field Technician (Field work + reports)
5. System Admin (Support)

FORMAT: Interactive, hands-on, practical
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

from dataclasses import dataclass
from typing import List, Dict, Any
from datetime import datetime


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TRAINING MODULE FRAMEWORK
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@dataclass
class TrainingModule:
    """Training module structure"""
    role: str
    duration_minutes: int
    trainer: str
    format: str
    
    sections: List[Dict[str, Any]]
    survival_guide: str
    practice_exercises: List[str]
    common_mistakes: List[Dict[str, str]]
    
    success_criteria: List[str]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MODULE 1: OFFICE COORDINATOR TRAINING
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

OFFICE_COORDINATOR_TRAINING = TrainingModule(
    role="Office Coordinator",
    duration_minutes=15,
    trainer="System Admin (Khalid Al-Shehri)",
    format="Live demo + Hands-on practice",
    
    sections=[
        {
            "minute_range": "0-3",
            "title": "Context: Why This Matters",
            "content": """
            
📊 CURRENT SITUATION:
- Citizens call/visit for pothole, streetlight, etc.
- You write on paper, call manager, track in Excel
- Citizens call back: "Any update?"
- Takes 18 hours average to even START work

💡 NEW SITUATION:
- Citizen contacts you (any way: Telegram, phone, visit)
- You create request in system (4 fields, 2 minutes)
- System auto-assigns technician
- Citizen gets automatic updates (no more "any update?" calls)
- Manager approves in background (you don't wait)

🎯 YOUR BENEFIT:
- Less phone calls (system updates citizens)
- No lost requests (everything tracked)
- No Excel maintenance (system is the record)
            """,
            "demo": None,
            "practice": None
        },
        
        {
            "minute_range": "3-7",
            "title": "Core Workflow: Create Request",
            "content": """
            
Let's create your first request together (LIVE DEMO)
            """,
            "demo": """
TRAINER DEMONSTRATES (Screenshare + Phone):

Step 1: Open Telegram, find bot
- Already in your contacts: @municipality_bot
- Or search: "Al-Khobar Municipality Bot"

Step 2: Create request
- Type: /create_request
- Bot asks 4 questions (answer each):

Bot: "Where is the issue? (Send location or describe)"
You: [Share current location] OR type "Main Street, near park"

Bot: "What's the issue? (Select from menu)"
You: Press: "🕳️ Pothole"

Bot: "Priority? (Select)"
You: Press: "⚠️ Urgent" (if dangerous) OR "📋 Routine"

Bot: "Citizen contact? (Phone or name)"
You: Type: "Ahmed Al-Qarni 0501234567"

Bot confirms: "✅ Request REQ_001 created! Citizen will receive updates."

DONE! That's it. 4 questions, 2 minutes.
            """,
            "practice": """
NOW YOUR TURN (Hands-on):

Trainer creates test scenario:
"Citizen Ahmed reports broken streetlight on King Fahd Road"

Each trainee:
1. Opens Telegram
2. Types /create_request
3. Answers 4 questions
4. Confirms request created

Trainer checks: Everyone see "Request created" message?
            """
        },
        
        {
            "minute_range": "7-10",
            "title": "Common Scenarios",
            "content": """
            
SCENARIO 1: Citizen Doesn't Have Telegram
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Q: "Elderly citizen called, doesn't use Telegram. What do I do?"

A: You create request on their behalf:
   1. /create_request (like normal)
   2. Fill details from phone call
   3. Enter their phone number
   4. They get SMS updates instead of Telegram

System handles this automatically!


SCENARIO 2: Urgent Emergency
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Q: "Water main burst! Flooding street! What do?"

A: Same process but select priority="🚨 Emergency"
   - System alerts manager IMMEDIATELY
   - Skips normal approvals
   - Notifies nearest technician
   
Tip: Don't overuse "Emergency" - only real emergencies


SCENARIO 3: Citizen Asks for Update
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Q: "Citizen calls: 'Any progress on my pothole?'"

A: Two options:

Option 1 (Quick): Check system yourself
   - Type: /status REQ_001
   - Tell citizen: "Technician is on site now, work started 1 hour ago"

Option 2 (Better): Teach citizen
   - Tell them: "You can check anytime! Text me your request number"
   - When they text "REQ_001", you reply: "Type this in Telegram: /status REQ_001"
   - They see real-time status!


SCENARIO 4: Request Stuck
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Q: "Request created 2 days ago, still shows 'pending approval'. Manager forgot?"

A: Don't WhatsApp manager! Use system:
   - Type: /status REQ_001
   - System shows: "Waiting approval from @fahad_manager (48h overdue)"
   - System ALREADY auto-reminded manager at 12h and 24h
   - If still stuck after 3 days, system auto-escalates to director
   
Your job: Just check status. System handles reminders.
            """,
            "demo": "Trainer demonstrates each scenario live",
            "practice": "Each trainee practices 1 scenario"
        },
        
        {
            "minute_range": "10-12",
            "title": "What If? (Troubleshooting)",
            "content": """

WHAT IF: I make a mistake?
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- Request created with wrong location?
  → Type: /edit REQ_001 location "Correct address"

- Wrong priority (said urgent, meant routine)?
  → Type: /edit REQ_001 priority routine

- Need to cancel request?
  → Type: /cancel REQ_001 "Duplicate" (only if not started)


WHAT IF: System doesn't respond?
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- Wait 30 seconds (sometimes network delay)
- Still nothing? Check internet connection
- Still stuck? Text @khalid_admin (system admin)
- Emergency? Call office phone as backup


WHAT IF: Citizen very angry?
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- Create request as high priority
- Add note: "Citizen very upset, needs fast attention"
- System flags this for manager
- Follow up personally after 2 hours


WHAT IF: Telegram down?
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- Use backup: Phone call to manager (old way)
- Write details on paper temporarily
- When Telegram back, create request from notes
- During pilot: We have backup phone tree (see poster)
            """,
            "demo": "Quick walkthrough of each scenario",
            "practice": None
        },
        
        {
            "minute_range": "12-15",
            "title": "Practice + Q&A",
            "content": """

PRACTICE EXERCISE (3 minutes):
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Trainer creates 3 test scenarios:

Scenario A: "Broken traffic light at King Abdullah intersection"
- Priority: Urgent
- Citizen: Sara Al-Dosari, 0501111111

Scenario B: "Tree needs trimming on Prince Mohammed Street"
- Priority: Routine  
- Citizen: Khalid, no phone (citizen present)

Scenario C: "Check status of request REQ_042"

Each trainee:
1. Creates Scenario A request (live)
2. Creates Scenario B request (live)
3. Checks Scenario C status (live)

Trainer verifies: All 3 completed successfully?


Q&A (2 minutes):
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Open floor for questions. Common questions:

Q: "What if I forget the commands?"
A: Type /help anytime. Also, cheat sheet on your desk (laminated card)

Q: "Can I still use Excel/phone during pilot?"
A: First 2 weeks: Yes (parallel run). After that: System only.

Q: "What if citizens complain about Telegram?"
A: They don't need it! You create requests for them. They get SMS.

Q: "How long does this really take?"
A: 2 minutes per request. You'll create 5-10 per day. 20 minutes total vs 2 hours now.
            """,
            "demo": None,
            "practice": "All trainees complete exercise"
        }
    ],
    
    survival_guide="""
📱 OFFICE COORDINATOR - DAY 1 SURVIVAL GUIDE

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅ TO CREATE REQUEST (Most important!):
   /create_request
   → Answer 4 questions
   → Done! (2 minutes)

✅ TO CHECK STATUS:
   /status REQ_XXX
   (Shows: who's working on it, estimated completion)

✅ TO NOTIFY CITIZEN:
   /notify REQ_XXX "Work completed, you can check now"
   (Sends them Telegram message + SMS)

✅ TO EDIT REQUEST:
   /edit REQ_XXX field "new value"
   Example: /edit REQ_001 priority urgent

✅ TO SEE YOUR REQUESTS TODAY:
   /my_requests today

✅ HELP ANYTIME:
   /help
   OR ask @khalid_admin
   OR ask @sara_manager

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

❌ DON'T DO THESE:

❌ Create requests in Excel (system only!)
❌ Use WhatsApp groups for tracking (system handles it)
❌ Wait for manager approval (system auto-routes)
❌ Call manager about every request (system notifies them)
❌ Stress if citizens ask for updates (system updates them!)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🎯 YOUR SUCCESS METRICS:

✅ All citizen requests in system (not paper)
✅ Citizens receive automatic updates
✅ You spend LESS time on phone (system handles updates)
✅ No lost requests (everything tracked)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

💡 PRO TIPS:

1. Keep Telegram open during work hours
2. Check /my_requests every morning (10 seconds)
3. For elderly citizens: Create request for them, they get SMS
4. For VIP requests: Add note "VIP - needs attention"
5. If unsure about priority: Choose "routine" (system upgrades if urgent)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📞 EMERGENCY CONTACTS:

System Admin: @khalid_admin (Telegram) or 050-xxx-xxxx
Section Manager: @sara_manager (Telegram)
Backup (if Telegram down): Office phone tree (see poster)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

You've got this! 💪 It's easier than it sounds. After Day 1, you'll wonder why we didn't do this sooner.
    """,
    
    practice_exercises=[
        "Create 3 test requests (different priorities)",
        "Check status of existing request",
        "Edit a request (change priority)",
        "Notify citizen about completion",
        "Handle 'What if?' scenarios"
    ],
    
    common_mistakes=[
        {
            "mistake": "Creating requests in Excel 'just in case'",
            "why_wrong": "Defeats purpose, creates dual system, confuses everyone",
            "fix": "Trust the system. Week 1-2 parallel run for validation, then system only"
        },
        {
            "mistake": "Calling manager about every request",
            "why_wrong": "System auto-routes to manager, your call is duplicate notification",
            "fix": "Create request, system handles routing. Only call if request stuck >3 days"
        },
        {
            "mistake": "Setting everything as 'urgent'",
            "why_wrong": "Cries wolf, reduces actual urgent response",
            "fix": "Urgent = immediate danger (flooding, traffic hazard). Routine = everything else"
        },
        {
            "mistake": "Manually texting citizens for updates",
            "why_wrong": "System does this automatically",
            "fix": "Use /notify command instead, or let system auto-update"
        },
        {
            "mistake": "Not using /status before calling manager",
            "why_wrong": "Status shows if manager approved, who's assigned, current progress",
            "fix": "Always /status first, then decide if manual intervention needed"
        }
    ],
    
    success_criteria=[
        "Can create request in <3 minutes",
        "Knows all 4 required fields",
        "Can check request status",
        "Understands priority levels",
        "Knows who to ask for help",
        "Comfortable with Telegram interface"
    ]
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MODULE 2: MANAGER TRAINING
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

MANAGER_TRAINING = TrainingModule(
    role="Department Manager",
    duration_minutes=15,
    trainer="System Admin (Khalid Al-Shehri)",
    format="Live demo + Dashboard walkthrough",
    
    sections=[
        {
            "minute_range": "0-3",
            "title": "Why You'll Love This",
            "content": """

📊 CURRENT PAIN POINTS:
- WhatsApp groups: 50+ messages/day, can't track
- Email approvals: Lost in inbox, delayed
- Excel tracking: Manually updated, always outdated
- No visibility: "Where are we on that pothole?"
- Your time: 2-3 hours/day on approval coordination

💡 NEW REALITY:
- Telegram notifications: Only what needs YOUR approval
- One-tap approval: 30 seconds (vs 15 minutes)
- Real-time dashboard: See everything, anytime
- Smart routing: System delegates if you're overloaded
- Your time: 30 minutes/day on approvals (90% less!)

🎯 YOUR SUPERPOWERS:
1. Full visibility: Know every request status (dashboard)
2. Batch approvals: Approve 10 similar requests with one command
3. Smart delegation: System auto-delegates small stuff
4. Never miss: System auto-reminds if delayed
5. Audit trail: Everything logged, no disputes
            """,
            "demo": None,
            "practice": None
        },
        
        {
            "minute_range": "3-7",
            "title": "Approval Workflow (Hands-on)",
            "content": """

APPROVAL WORKFLOW DEMO:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Step 1: Receive notification
- Telegram message: "New approval needed: REQ_015"
- Tap notification to see details

Step 2: Review request
Bot shows:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📋 REQUEST REQ_015
Location: King Fahd Road, Km 5
Issue: Large pothole
Budget: 5,000 SAR
Priority: Urgent
Requested by: Noura (coordinator)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Current assignments:
- Ahmed: 2 active jobs
- Mohammed: 1 active job ← Best choice
- Abdullah: 3 active jobs

Budget status:
- Monthly limit: 50,000 SAR
- Spent: 32,000 SAR
- This request: 5,000 SAR
- After approval: 37,000 SAR (74% used) ✅

Recommendation: ✅ APPROVE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


Step 3: Decide (3 options)

Option A: APPROVE
- Type: /approve REQ_015
- System assigns Mohammed automatically
- Citizen notified: "Work starting today"
- Done! (30 seconds total)

Option B: REJECT
- Type: /reject REQ_015 "Budget exhausted, wait until next month"
- System notifies requester + citizen
- Audit trail logs reason

Option C: REQUEST MORE INFO
- Type: /request_info REQ_015 "Need 3 quotes for cost comparison"
- System asks coordinator to provide
- Request pauses until info received
            """,
            "demo": "Trainer demonstrates all 3 options live",
            "practice": "Each manager approves 1 test request"
        },
        
        {
            "minute_range": "7-10",
            "title": "Dashboard & Smart Features",
            "content": """

DASHBOARD TOUR (Live screenshare):
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

URL: https://pilot.municipality.sa/dashboard/manager

Section 1: YOUR QUEUE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- 3 requests waiting YOUR approval
- Color-coded priority (red=urgent, gray=routine)
- Time waiting: "2h" (green) vs "16h" (yellow, needs attention)
- Batch approve button: "Approve all 3 routine requests" (one click!)


Section 2: TEAM PERFORMANCE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- Technician workload (Ahmed: 2 jobs, Mohammed: 1, Abdullah: 3)
- Avg response time: 3.2 hours (target: <4h) ✅
- Completion rate: 92% (target: >90%) ✅
- Quality scores: Ahmed 88, Mohammed 91, Abdullah 76 (needs coaching)


Section 3: BUDGET TRACKING
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- Monthly limit: 50,000 SAR
- Spent: 37,000 SAR (74%)
- Pending approvals: 8,000 SAR
- After pending: 45,000 SAR (90%) ⚠️ Approaching limit


Section 4: BOTTLENECK ALERTS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- ⚠️ REQ_008 delayed 18h (no technician assigned yet)
- ⚠️ Budget 90% consumed (plan carefully for rest of month)
- ✅ All other metrics healthy


SMART FEATURES:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Feature 1: BATCH APPROVAL
- Type: /my_approvals
- System groups similar requests
- Example: "5 routine pothole repairs, 3K-5K range"
- Type: /approve_batch BATCH_01
- All 5 approved instantly!

Feature 2: AUTO-DELEGATION
- Request <5K SAR + routine → System auto-delegates to senior technician
- You don't even see it (unless they need help)
- Dashboard shows: "12 requests auto-delegated this week"
- Your inbox: 50% less noise

Feature 3: LOAD BALANCING
- System suggests least-busy technician
- You override if needed: /assign REQ_015 @ahmed_tech
- System tracks: "Ahmed overloaded" → Stops auto-assigning to him

Feature 4: AUTO-ESCALATION
- If you don't respond in 12h → System reminds you
- If no response in 24h → Auto-escalates to director
- Prevents bottlenecks (but rarely needed if you use Telegram actively)
            """,
            "demo": "Live dashboard tour, click through each section",
            "practice": "Each manager logs into their own dashboard"
        },
        
        {
            "minute_range": "10-12",
            "title": "Power User Tips",
            "content": """

🚀 POWER USER TIPS:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

TIP 1: Morning Routine (5 minutes)
- Open dashboard first thing
- Check: Any red (urgent) requests? → Approve immediately
- Check: Team workload balanced? → Reassign if needed
- Check: Budget status? → Plan accordingly
- Approve batch of routine requests
- Done! Inbox zero for the day.


TIP 2: Use Telegram Shortcuts
- /my_approvals → See your queue instantly
- /team_status → Technician availability
- /budget → Quick budget check
- /urgent → Show only urgent requests


TIP 3: Delegate Smartly
- Trust the system's auto-delegation for <5K
- For complex jobs: Manually assign your best technician
- If going on vacation: /delegate_all @sara_manager (deputy)


TIP 4: Avoid Micromanaging
- System updates you automatically
- Don't need to ask "Any progress?" → Dashboard shows it
- Technician submits report → You get notification
- Only intervene if request stuck >24h


TIP 5: Use Dashboard for 1-on-1s
- Weekly meeting with each technician
- Show their quality scores, completion times
- Praise high performers (Ahmed: 91 quality)
- Coach low performers (Abdullah: 76 quality, what's blocking you?)
            """,
            "demo": None,
            "practice": None
        },
        
        {
            "minute_range": "12-15",
            "title": "Q&A + Practice",
            "content": """

PRACTICE EXERCISE:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Trainer creates 3 test approval requests:

Request A: 3,000 SAR pothole (routine)
Request B: 15,000 SAR streetlight (urgent)  
Request C: 45,000 SAR road resurfacing (high value)

Each manager:
1. Receives notifications
2. Reviews details
3. Approves A & B
4. Requests more info for C ("Need 3 quotes")

Trainer verifies: All actions completed?


Q&A:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Q: "What if I'm in a meeting and miss notification?"
A: System waits 12h, then reminds you. Dashboard shows red badge.

Q: "What if I disagree with system's recommendation?"
A: You're always in control. System recommends, you decide. Override anytime.

Q: "What if technician does poor work?"
A: Dashboard shows quality scores. Address in 1-on-1. System tracks pattern.

Q: "Can I still approve via WhatsApp/email?"
A: Week 1-2: Yes (parallel). After: Telegram only. Builds audit trail.

Q: "What if I'm on vacation?"
A: /delegate_all @sara_manager → She approves on your behalf. You see audit trail when back.
            """,
            "demo": None,
            "practice": "All managers complete exercise"
        }
    ],
    
    survival_guide="""
📱 MANAGER - DAY 1 SURVIVAL GUIDE

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅ TO APPROVE REQUEST:
   /approve REQ_XXX

✅ TO REJECT REQUEST:
   /reject REQ_XXX "Reason here"

✅ TO REQUEST MORE INFO:
   /request_info REQ_XXX "What you need"

✅ TO SEE YOUR APPROVAL QUEUE:
   /my_approvals
   (Shows all requests waiting for you)

✅ TO BATCH APPROVE:
   /approve_batch BATCH_01
   (Approves all similar requests at once)

✅ TO DELEGATE REQUEST:
   /delegate REQ_XXX @sara_manager

✅ TO CHECK TEAM STATUS:
   /team_status
   (Shows technician workload, availability)

✅ TO CHECK BUDGET:
   /budget
   (Shows spent, remaining, pending)

✅ DASHBOARD (SEE EVERYTHING):
   https://pilot.municipality.sa/dashboard/manager

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

❌ DON'T DO THESE:

❌ Approve via WhatsApp (Telegram only for audit trail)
❌ Delay >12h (system auto-escalates, looks bad)
❌ Approve your own requests (system blocks anyway)
❌ Micromanage technicians (system tracks automatically)
❌ Ignore dashboard alerts (red flags need attention)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🎯 YOUR SUCCESS METRICS:

✅ Avg approval time: <10h (Phase 12 target: down from 18h)
✅ No bottlenecks (no requests waiting >24h)
✅ Team workload balanced
✅ Budget on track (<90% consumed by month end)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

💡 DAILY ROUTINE (5 minutes):

Morning (9 AM):
1. Open dashboard → Check urgent requests (red) → Approve
2. /my_approvals → Batch approve routine requests
3. Check team workload → Rebalance if needed
4. Done! Enjoy your day.

Evening (optional):
- Quick dashboard check (ensure nothing stuck)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📞 WHO TO CONTACT:

System Admin: @khalid_admin (technical issues)
Section Manager: @sara_manager (operational questions)
Finance: @fatima_finance (budget questions)
Director: (escalations only)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🚀 TRUST THE SYSTEM:
- It routes smartly
- It reminds you if delayed
- It balances workload
- It tracks everything
- You focus on decisions, not coordination

You'll approve 10 requests in the time it used to take for 1. 💪
    """,
    
    practice_exercises=[
        "Approve 1 routine request",
        "Reject 1 request with reason",
        "Request more info for complex request",
        "Navigate dashboard (all 4 sections)",
        "Check team status and budget"
    ],
    
    common_mistakes=[
        {
            "mistake": "Approving everything to 'be nice'",
            "why_wrong": "Bypasses governance, exhausts budget, creates precedent",
            "fix": "System shows budget impact. Reject if no budget or not justified."
        },
        {
            "mistake": "Manually coordinating via WhatsApp despite system",
            "why_wrong": "Creates shadow workflow, no audit trail, defeats purpose",
            "fix": "Week 1-2 parallel OK. After: System only. Trust it."
        },
        {
            "mistake": "Not checking dashboard regularly",
            "why_wrong": "Miss bottlenecks, team imbalances, budget issues",
            "fix": "5 minutes each morning. Becomes habit fast."
        },
        {
            "mistake": "Ignoring system recommendations",
            "why_wrong": "System analyzes workload, budget, priority. Usually correct.",
            "fix": "Override if needed, but explain why (for learning)."
        },
        {
            "mistake": "Approving own department's requests",
            "why_wrong": "Conflict of interest, governance violation",
            "fix": "System blocks this. Forward to external approver."
        }
    ],
    
    success_criteria=[
        "Can approve request in <1 minute",
        "Understands all dashboard sections",
        "Knows when to approve vs reject vs request-info",
        "Can check team status and budget",
        "Comfortable with batch approvals",
        "Knows escalation path"
    ]
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MODULE 3: FIELD TECHNICIAN TRAINING
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

TECHNICIAN_TRAINING = TrainingModule(
    role="Field Technician",
    duration_minutes=15,
    trainer="Section Manager (Sara Al-Dosari) + Senior Technician (Ahmed)",
    format="Mobile-first demo (on their phones)",
    
    sections=[
        {
            "minute_range": "0-3",
            "title": "Why This Helps YOU",
            "content": """

📊 CURRENT PAIN (We know!):
- Paper forms: 20 fields, handwriting messy, lost sometimes
- Photos: Email to office (pain!), or forget
- Reporting: 30+ minutes at computer after long day
- Updates: Manager calls you 5 times: "Any progress?"

💡 NEW REALITY (Promise!):
- Phone-based: No paper, no computer needed
- 5 fields only: Location, Status, Time, Issues, Photos
- 5 minutes total: Take 3 photos, answer 5 questions, done!
- Auto-updates: Manager sees progress, no more calls
- Quality feedback: System tells you if report good or needs improvement

🎯 YOUR BENEFITS:
1. Less paperwork (5 min vs 30 min)
2. Less manager interruptions (system updates him)
3. Less computer time (all on phone)
4. Quality scores (like video game! Get rewarded for high scores)
5. Respect (data shows your hard work clearly)
            """,
            "demo": None,
            "practice": None
        },
        
        {
            "minute_range": "3-7",
            "title": "Field Workflow (Live Demo on Phone)",
            "content": """

FULL WORKFLOW DEMO (Trainer shows on own phone):
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Step 1: RECEIVE ASSIGNMENT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- Telegram notification: "New work assigned: REQ_023"
- Tap to see details:

━━━━━━━━━━━━━━━━━━━━━━━
📋 WORK ORDER REQ_023
Location: King Fahd Rd Km 5
Issue: Large pothole
Priority: Urgent
Budget: 5,000 SAR
Materials: Asphalt, gravel
Estimated time: 2 hours

📍 [Tap for GPS navigation]
━━━━━━━━━━━━━━━━━━━━━━━


Step 2: ACCEPT OR DECLINE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- Type: /accept REQ_023 → "On my way!"
- OR Type: /decline REQ_023 "Vehicle broken, need backup"
  (System reassigns to someone else)


Step 3: NAVIGATE TO SITE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- Tap GPS link → Opens Google Maps
- Drive there
- Optional: /arrived REQ_023 (tells manager you're there)


Step 4: DO THE WORK
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- Fix the pothole (this part you already know!)
- Take photos during work:
  * BEFORE (shows problem)
  * DURING (shows work in progress)
  * AFTER (shows completed work)


Step 5: SUBMIT REPORT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- Type: /report REQ_023
- Bot asks 5 questions:

Bot: "Status? (Choose one)"
You: Press: ✅ Completed

Bot: "Time spent? (hours)"
You: Type: 2.5

Bot: "Issues encountered? (Choose)"
You: Press: "None" (or "Minor" or "Major")

Bot: "Upload photos (minimum 3)"
You: [Tap camera icon, take/select 3 photos]

Bot: "Any notes? (Optional)"
You: Type: "Used extra asphalt, larger hole than expected" OR press Skip

Bot confirms: "✅ Report submitted! Quality score: 92/100. Great work!"

DONE! 5 minutes total.
            """,
            "demo": "Trainer demonstrates full workflow live on phone",
            "practice": "Each technician follows along on their phone"
        },
        
        {
            "minute_range": "7-10",
            "title": "Photo Upload & Offline Mode",
            "content": """

PHOTO UPLOAD TIPS:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅ GOOD PHOTOS:
- Clear, in focus
- Shows context (not just close-up)
- Before/During/After sequence tells story
- Taken in daylight if possible

❌ BAD PHOTOS:
- Blurry, out of focus
- Too dark (night without flash)
- Doesn't show the work clearly


PHOTO DEMO:
Trainer shows examples:

Good Before: Wide shot of large pothole with tape measure
Good During: Technician applying asphalt (shows work being done)
Good After: Smooth road surface, clean edges

Bad Example: Blurry close-up of asphalt bucket (doesn't show anything useful)


OFFLINE MODE (Very Important!):
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

What if no signal in field?

DON'T WORRY! It still works:

Step 1: Submit report as normal
- Type: /report REQ_023
- Answer questions
- Upload photos
- System says: "⚠️ No internet. Report saved locally."

Step 2: Keep working
- Report is safe on your phone
- Continue to next job

Step 3: When back in city (signal returns)
- System auto-syncs: "✅ REQ_023 report uploaded!"
- Manager gets it automatically

DEMO: Turn on airplane mode → Submit test report → Turn off → Watch it upload!
            """,
            "demo": "Live demo of offline mode (airplane mode on/off)",
            "practice": "Each technician tests offline mode"
        },
        
        {
            "minute_range": "10-12",
            "title": "Quality Scores & Tips",
            "content": """

QUALITY SCORING SYSTEM:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

After each report, system gives you score: 0-100

90-100: ⭐⭐⭐ EXCELLENT
- All 5 fields complete
- 3+ clear photos
- Reasonable time
- Detailed notes
- YOU GET: Recognition in team meeting, bonus eligibility

75-89: ✅ GOOD
- All required fields
- 2-3 photos
- Time reasonable
- YOU GET: Normal approval, no issues

60-74: 🟡 ACCEPTABLE
- Missing some optional fields
- Only 1-2 photos
- Time seems off
- YOU GET: Report accepted but feedback: "Improve photos next time"

<60: ⚠️ NEEDS IMPROVEMENT
- Missing required fields
- No photos or blurry
- Time way off (2 min or 20 hours)
- YOU GET: Report returned, must resubmit


HOW TO GET HIGH SCORES (Easy!):
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. Always take 3 photos (before/during/after)
2. Be honest about time (don't say 30 min if took 3 hours)
3. If problems, write them ("Hole deeper than expected")
4. If no problems, say "None" (don't leave blank)
5. Review report before submit (30 seconds, catch mistakes)


LEADERBOARD (Fun!):
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Weekly team meeting shows top performers:

Week 1 Leaderboard:
1st: Ahmed - Avg quality 91, 12 jobs completed
2nd: Mohammed - Avg quality 88, 10 jobs
3rd: Abdullah - Avg quality 76, 8 jobs

High scores → Recognized publicly, bonus eligible, first pick of new equipment
            """,
            "demo": "Show example quality scores, explain each factor",
            "practice": None
        },
        
        {
            "minute_range": "12-15",
            "title": "Practice + Q&A",
            "content": """

HANDS-ON PRACTICE:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Trainer creates test work order for each technician:

Test Job: "Fix fake pothole in training room"

Each technician:
1. Receives assignment notification
2. Accepts: /accept REQ_TEST_X
3. Takes 3 photos (before/during/after of "fake pothole")
4. Submits report: /report REQ_TEST_X
   - Status: Completed
   - Time: 0.5 hours
   - Issues: None
   - Upload 3 photos
   - Notes: "Training exercise"
5. Receives quality score

Trainer checks: Everyone completed successfully? Everyone got 80+ score?


Q&A:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Q: "What if photo doesn't upload (file too big)?"
A: System compresses automatically. If still fails, take photo at lower resolution in camera settings.

Q: "What if I forget to submit report end of day?"
A: System reminds you: "REQ_023 work started but no report yet?" Next morning, submit when you remember.

Q: "What if I make mistake in report (said 2 hours, meant 3)?"
A: Type: /edit REQ_023 time 3.0 (can edit within 24h)

Q: "What if written report better than 5 fields?"
A: Use "Notes" field for details. But 5 fields are minimum.

Q: "What if manager doesn't like my photos?"
A: He'll see them in dashboard. If blurry, he'll ask resubmit. Quality score helps you improve.

Q: "Can I still use paper backup?"
A: Week 1-2: Yes (parallel). After: Phone only. Keep paper in truck for true emergencies only (system down).
            """,
            "demo": None,
            "practice": "All technicians complete full practice exercise"
        }
    ],
    
    survival_guide="""
📱 FIELD TECHNICIAN - DAY 1 SURVIVAL GUIDE

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅ TO ACCEPT WORK:
   /accept REQ_XXX
   (Tells system you're on it)

✅ TO ARRIVE AT SITE:
   /arrived REQ_XXX
   (Optional, lets manager know you're there)

✅ TO SUBMIT REPORT:
   /report REQ_XXX
   → Answer 5 quick questions:
     1. Status (Completed/Partial/Blocked)
     2. Time spent (hours)
     3. Issues (None/Minor/Major)
     4. Photos (upload 3)
     5. Notes (optional)
   → Done!

✅ TO DECLINE WORK:
   /decline REQ_XXX "Reason"
   (If can't do it, system assigns someone else)

✅ TO CHECK YOUR JOBS:
   /my_jobs
   (Shows active assignments)

✅ TO EDIT REPORT:
   /edit REQ_XXX field value
   Example: /edit REQ_023 time 3.5

✅ HELP:
   Ask @sara_manager or @ahmed_tech (senior)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

❌ DON'T DO THESE:

❌ Skip photos (system requires 3 minimum)
❌ Lie about time (system tracks, manager sees)
❌ Fill paper forms (phone only!)
❌ Email reports (Telegram only!)
❌ Ignore quality feedback (it helps you improve)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🎯 YOUR SUCCESS:

✅ Report in 5 minutes (down from 30!)
✅ Quality score 80+ (shows good work)
✅ Manager happy (no more calls asking "Progress?")
✅ Citizens happy (see your good work in photos)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

💡 PRO TIPS:

1. Take photos BEFORE you start (don't forget!)
2. Take "during" photo mid-work (proves you did it)
3. Take "after" photo when done (shows quality)
4. If no signal, still submit (syncs later automatically)
5. End of day: Check /my_jobs (anything not reported?)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📞 EMERGENCY:

System down: Call office (050-xxx-xxxx)
Phone broken: Use coworker's phone temporarily
Lost job details: @sara_manager resends

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📸 PHOTO CHECKLIST:

Photo 1 - BEFORE:
□ Shows problem clearly
□ Includes context (street, landmark)
□ In focus, good lighting

Photo 2 - DURING:
□ Shows you working
□ Shows process (tools, materials)
□ Proves activity

Photo 3 - AFTER:
□ Shows completed work
□ Clean, professional result
□ Same angle as "before" (easy comparison)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

You've done this job for years. Only difference: Report on phone instead of paper. Easier, faster, better. 💪
    """,
    
    practice_exercises=[
        "Accept test work assignment",
        "Take 3 photos (before/during/after)",
        "Submit complete report",
        "Test offline mode (airplane mode)",
        "Check quality score"
    ],
    
    common_mistakes=[
        {
            "mistake": "Taking only 1 photo (usually 'after')",
            "why_wrong": "Doesn't show before/during, hard to validate work",
            "fix": "Take 3 photos: before (shows problem), during (shows work), after (shows result)"
        },
        {
            "mistake": "Reporting time as very short (looks good?)",
            "why_wrong": "Manager needs accurate data, suspicious if too fast",
            "fix": "Be honest about time. System expects 2-3 hours for typical job."
        },
        {
            "mistake": "Leaving fields blank ('I'll fill later')",
            "why_wrong": "Report incomplete, system rejects, delays approval",
            "fix": "Fill all 5 fields before submitting. Takes 1 minute."
        },
        {
            "mistake": "Using paper as primary, phone as backup",
            "why_wrong": "Defeats purpose, creates dual system",
            "fix": "Week 1-2: Both OK. Week 3+: Phone only. Paper only if system truly down."
        },
        {
            "mistake": "Ignoring quality feedback",
            "why_wrong": "Repeat mistakes, score stays low, miss bonuses",
            "fix": "Read feedback. If says 'photos blurry', take clearer ones next time."
        }
    ],
    
    success_criteria=[
        "Can accept assignment via Telegram",
        "Can take 3 clear photos",
        "Can submit complete report in <5 minutes",
        "Understands quality scoring",
        "Knows how offline mode works",
        "Comfortable with phone interface"
    ]
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TRAINING DELIVERY SYSTEM
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def generate_training_schedule(pilot_start_date: str) -> Dict[str, Any]:
    """Generate training schedule for pilot team"""
    
    # Training happens Week -1 (before pilot)
    from datetime import datetime, timedelta
    
    start = datetime.strptime(pilot_start_date, "%Y-%m-%d")
    training_week = start - timedelta(days=7)
    
    schedule = {
        "training_week_start": training_week.strftime("%Y-%m-%d"),
        "sessions": [
            {
                "date": (training_week + timedelta(days=0)).strftime("%Y-%m-%d %H:%M"),
                "time": "10:00 AM",
                "duration": "30 min",
                "session": "Kickoff Meeting (All team)",
                "attendees": "All pilot users + Director",
                "trainer": "Project Lead",
                "location": "Conference Room A"
            },
            {
                "date": (training_week + timedelta(days=1)).strftime("%Y-%m-%d %H:%M"),
                "time": "9:00 AM",
                "duration": "15 min",
                "session": "Office Coordinator Training",
                "attendees": "Noura Al-Qahtani",
                "trainer": "System Admin (Khalid)",
                "location": "Office (hands-on)"
            },
            {
                "date": (training_week + timedelta(days=1)).strftime("%Y-%m-%d %H:%M"),
                "time": "11:00 AM",
                "duration": "15 min",
                "session": "Manager Training",
                "attendees": "Fahad Al-Mutairi, Sara Al-Dosari",
                "trainer": "System Admin (Khalid)",
                "location": "Manager's office (dashboard)"
            },
            {
                "date": (training_week + timedelta(days=2)).strftime("%Y-%m-%d %H:%M"),
                "time": "9:00 AM",
                "duration": "15 min",
                "session": "Field Technician Training (Group 1)",
                "attendees": "Ahmed, Mohammed",
                "trainer": "Section Manager (Sara) + Ahmed (peer)",
                "location": "Field (mobile training)"
            },
            {
                "date": (training_week + timedelta(days=2)).strftime("%Y-%m-%d %H:%M"),
                "time": "11:00 AM",
                "duration": "15 min",
                "session": "Field Technician Training (Group 2)",
                "attendees": "Abdullah",
                "trainer": "Section Manager (Sara) + Ahmed (peer)",
                "location": "Field (mobile training)"
            },
            {
                "date": (training_week + timedelta(days=3)).strftime("%Y-%m-%d %H:%M"),
                "time": "10:00 AM",
                "duration": "30 min",
                "session": "Admin Deep Dive",
                "attendees": "Khalid Al-Shehri",
                "trainer": "Project Team",
                "location": "IT Office"
            },
            {
                "date": (training_week + timedelta(days=4)).strftime("%Y-%m-%d %H:%M"),
                "time": "2:00 PM",
                "duration": "30 min",
                "session": "Full Team Rehearsal",
                "attendees": "All pilot users",
                "trainer": "System Admin (Khalid)",
                "location": "Conference Room A"
            },
            {
                "date": (training_week + timedelta(days=4)).strftime("%Y-%m-%d %H:%M"),
                "time": "4:00 PM",
                "duration": "10 min",
                "session": "Go/No-Go Decision",
                "attendees": "Manager + Admin + Director",
                "trainer": "N/A (decision meeting)",
                "location": "Director's office"
            }
        ]
    }
    
    return schedule


def print_training_materials():
    """Print all training modules"""
    
    modules = [
        OFFICE_COORDINATOR_TRAINING,
        MANAGER_TRAINING,
        TECHNICIAN_TRAINING
    ]
    
    print("\n" + "="*80)
    print("PHASE 13: TRAINING MATERIALS SUMMARY")
    print("="*80 + "\n")
    
    for module in modules:
        print(f"\n{'━'*80}")
        print(f"ROLE: {module.role}")
        print(f"Duration: {module.duration_minutes} minutes")
        print(f"Trainer: {module.trainer}")
        print(f"Format: {module.format}")
        print(f"{'━'*80}\n")
        
        print("SECTIONS:")
        for i, section in enumerate(module.sections, 1):
            print(f"\n{i}. {section['title']} ({section['minute_range']})")
        
        print(f"\n\nSUCCESS CRITERIA:")
        for criterion in module.success_criteria:
            print(f"  ✅ {criterion}")
        
        print(f"\n\nCOMMON MISTAKES TO AVOID:")
        for mistake in module.common_mistakes[:3]:  # Top 3
            print(f"  ❌ {mistake['mistake']}")
            print(f"     → Fix: {mistake['fix']}")
    
    print(f"\n\n{'='*80}")
    print("TRAINING SCHEDULE")
    print("="*80 + "\n")
    
    schedule = generate_training_schedule("2026-03-01")
    print(f"Training Week: {schedule['training_week_start']}\n")
    
    for session in schedule['sessions']:
        print(f"📅 {session['date']}")
        print(f"   {session['session']}")
        print(f"   Attendees: {session['attendees']}")
        print(f"   Trainer: {session['trainer']}")
        print(f"   Duration: {session['duration']}\n")


# Export for use in pilot
TRAINING_MODULES = {
    "office_coordinator": OFFICE_COORDINATOR_TRAINING,
    "manager": MANAGER_TRAINING,
    "technician": TECHNICIAN_TRAINING
}

if __name__ == "__main__":
    print_training_materials()
    
    print("\n" + "="*80)
    print("DELIVERABLES SUMMARY")
    print("="*80 + "\n")
    
    print("✅ 3 Complete Training Modules:")
    print("   1. Office Coordinator (15 min)")
    print("   2. Department Manager (15 min)")
    print("   3. Field Technician (15 min)")
    
    print("\n✅ Each Module Includes:")
    print("   - Minute-by-minute script")
    print("   - Live demos")
    print("   - Hands-on practice exercises")
    print("   - Day 1 survival guide (laminated card)")
    print("   - Common mistakes + fixes")
    print("   - Success criteria")
    
    print("\n✅ Training Schedule:")
    print("   - 8 sessions over 5 days (Week -1)")
    print("   - Mix of individual + group training")
    print("   - Real devices (phones for techs, computers for managers)")
    print("   - Test environment (safe to make mistakes)")
    
    print("\n✅ Support Materials:")
    print("   - Laminated survival guide cards (pocket-sized)")
    print("   - In-app help commands")
    print("   - Video walkthroughs (30 sec each)")
    print("   - Peer champions (Ahmed for technicians, Sara for operations)")
    
    print("\n" + "="*80)
    print("Ready for pilot training!")
    print("="*80)
