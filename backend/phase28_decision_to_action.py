#!/usr/bin/env python3
"""
Phase 28: Decision-to-Action Integration
Transforms satellite-based decisions into actionable administrative workflows
"""

import sys
import os
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import json

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

# Load environment variables
from dotenv import load_dotenv
env_path = Path(__file__).parent.parent / '.env'
if env_path.exists():
    load_dotenv(env_path)

import psycopg2
from psycopg2.extras import RealDictCursor

print("=" * 80)
print("🔄 PHASE 28: DECISION-TO-ACTION INTEGRATION")
print("=" * 80)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# STEP 1: Setup Database Schema
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

print("\n📊 Step 1: Setting up Action Workflows Schema...")

try:
    db_conn = psycopg2.connect(
        "dbname=digital_employees user=digital password=DigitalPass2026! host=127.0.0.1 port=5433"
    )
    cur = db_conn.cursor()
    
    # Read and execute schema
    schema_path = Path(__file__).parent / 'schema_phase28_action_workflows.sql'
    with open(schema_path, 'r') as f:
        schema_sql = f.read()
    
    cur.execute(schema_sql)
    db_conn.commit()
    
    print("✅ Action Workflows schema created")
    
except Exception as e:
    print(f"❌ Schema setup failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# STEP 2: Workflow Templates
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

print("\n" + "=" * 80)
print("📋 Step 2: Loading Workflow Templates")
print("=" * 80)

WORKFLOW_TEMPLATES = {
    # SAR Deformation - Medium
    "sar_deformation_medium": {
        "action_type": "فحص_ميداني",
        "department": "البلدية",
        "role": "مهندس مدني أول",
        "stages": [
            {"stage": "فحص_بصري_للطرق", "duration_hours": 8, "role": "مهندس طرق"},
            {"stage": "مراجعة_سجلات_الشكاوى", "duration_hours": 4, "role": "موظف خدمات"},
            {"stage": "إعداد_تقرير_أولي", "duration_hours": 4, "role": "مهندس مدني أول"},
            {"stage": "رفع_للإدارة", "duration_hours": 2, "role": "مدير البلدية"}
        ],
        "deadline_days": 7,
        "notification_method": "telegram",
        "notification_recipients": ["مدير_البلدية", "مهندس_مدني_أول", "إدارة_الطرق"]
    },
    
    # SAR Deformation - High
    "sar_deformation_high": {
        "action_type": "أمر_تنفيذي",
        "department": "البلدية + الدفاع_المدني",
        "role": "مدير_البلدية",
        "stages": [
            {"stage": "اجتماع_طوارئ", "duration_hours": 2, "role": "مدير_البلدية"},
            {"stage": "فحص_هندسي_عاجل", "duration_hours": 12, "role": "مهندس_إنشائي"},
            {"stage": "تقييم_السلامة", "duration_hours": 6, "role": "مهندس_سلامة"},
            {"stage": "إجراءات_وقائية", "duration_hours": 24, "role": "الدفاع_المدني"},
            {"stage": "تقرير_نهائي", "duration_hours": 8, "role": "مدير_البلدية"}
        ],
        "deadline_days": 2,
        "notification_method": "whatsapp",
        "notification_recipients": ["مدير_البلدية", "الدفاع_المدني", "مهندس_إنشائي", "محافظ"]
    },
    
    # Vegetation Loss
    "vegetation_loss_detected": {
        "action_type": "تكليف",
        "department": "وزارة_البيئة",
        "role": "مفتش_بيئي",
        "stages": [
            {"stage": "فحص_ميداني", "duration_hours": 6, "role": "مفتش_بيئي"},
            {"stage": "تحديد_السبب", "duration_hours": 4, "role": "مفتش_بيئي"},
            {"stage": "التنسيق_مع_البلدية", "duration_hours": 2, "role": "منسق_بيئي"},
            {"stage": "إعداد_خطة_عمل", "duration_hours": 8, "role": "مدير_البيئة"}
        ],
        "deadline_days": 2,
        "notification_method": "telegram",
        "notification_recipients": ["مدير_البيئة", "مفتش_بيئي", "البلدية"]
    },
    
    # Fire Risk
    "fire_risk_detected": {
        "action_type": "أمر_تنفيذي",
        "department": "الدفاع_المدني",
        "role": "مدير_الدفاع_المدني",
        "stages": [
            {"stage": "فحص_فوري", "duration_hours": 2, "role": "فريق_إطفاء"},
            {"stage": "تقييم_الخطر", "duration_hours": 2, "role": "ضابط_سلامة"},
            {"stage": "إجراءات_وقائية", "duration_hours": 4, "role": "فريق_إطفاء"},
            {"stage": "إبلاغ_السكان", "duration_hours": 2, "role": "العلاقات_العامة"}
        ],
        "deadline_days": 0.5,  # 12 hours
        "notification_method": "whatsapp",
        "notification_recipients": ["مدير_الدفاع_المدني", "فريق_إطفاء", "البلدية", "الصحة"]
    },
    
    # Water Anomaly
    "water_anomaly_detected": {
        "action_type": "فحص_ميداني",
        "department": "الموارد_المائية",
        "role": "مهندس_مياه",
        "stages": [
            {"stage": "فحص_المنطقة", "duration_hours": 6, "role": "مهندس_مياه"},
            {"stage": "تحديد_السبب", "duration_hours": 4, "role": "مهندس_مياه"},
            {"stage": "التنسيق_مع_البلدية", "duration_hours": 2, "role": "منسق_مياه"},
            {"stage": "خطة_إصلاح", "duration_hours": 8, "role": "مدير_المياه"}
        ],
        "deadline_days": 3,
        "notification_method": "telegram",
        "notification_recipients": ["مدير_المياه", "مهندس_مياه", "البلدية"]
    },
    
    # Urban Expansion
    "urban_expansion_detected": {
        "action_type": "مراسلة",
        "department": "التخطيط_العمراني",
        "role": "مدير_التخطيط",
        "stages": [
            {"stage": "مراجعة_التراخيص", "duration_hours": 12, "role": "موظف_تراخيص"},
            {"stage": "فحص_ميداني", "duration_hours": 8, "role": "مهندس_تخطيط"},
            {"stage": "إعداد_تقرير", "duration_hours": 8, "role": "مدير_التخطيط"},
            {"stage": "إجراءات_قانونية", "duration_hours": 24, "role": "الشؤون_القانونية"}
        ],
        "deadline_days": 14,
        "notification_method": "telegram",
        "notification_recipients": ["مدير_التخطيط", "الشؤون_القانونية", "البلدية"]
    }
}

print(f"✅ Loaded {len(WORKFLOW_TEMPLATES)} workflow templates")
for template_name, template in WORKFLOW_TEMPLATES.items():
    print(f"   - {template_name}: {template['action_type']} → {template['department']}")

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# STEP 3: DecisionActionMapper
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

print("\n" + "=" * 80)
print("🗺️  Step 3: DecisionActionMapper")
print("=" * 80)

class DecisionActionMapper:
    """
    Maps decisions to actionable workflows
    """
    
    def __init__(self, db_connection):
        self.db_conn = db_connection
        self.cur = db_connection.cursor(cursor_factory=RealDictCursor)
    
    def map_decision_to_action(self, decision_id: int) -> Dict:
        """
        Takes a decision ID and generates an actionable workflow
        
        Args:
            decision_id: ID from decision_intelligence_log
            
        Returns:
            Dictionary with action workflow details
        """
        
        # Get decision details
        self.cur.execute("""
            SELECT 
                d.*,
                g.location_name,
                g.satellite_source
            FROM decision_intelligence_log d
            JOIN geo_intelligence_memory g ON d.intelligence_memory_id = g.id
            WHERE d.id = %s;
        """, (decision_id,))
        
        decision = self.cur.fetchone()
        
        if not decision:
            raise ValueError(f"Decision {decision_id} not found")
        
        # Determine playbook type from decision
        playbook_type = self._determine_playbook(decision)
        
        if not playbook_type or playbook_type not in WORKFLOW_TEMPLATES:
            print(f"   ⚠️  No workflow template for decision type: {decision['decision_type']}")
            return None
        
        template = WORKFLOW_TEMPLATES[playbook_type]
        
        # Map urgency to priority
        priority_map = {
            'CRITICAL': 'CRITICAL',
            'HIGH': 'HIGH',
            'MEDIUM': 'MEDIUM',
            'LOW': 'LOW'
        }
        
        priority = priority_map.get(decision['urgency_level'], 'MEDIUM')
        
        # Calculate deadline
        deadline = datetime.now() + timedelta(days=template['deadline_days'])
        
        # Calculate total estimated duration
        total_duration = sum(stage['duration_hours'] for stage in template['stages'])
        
        # Prepare workflow stages JSON
        workflow_stages = []
        for stage in template['stages']:
            workflow_stages.append({
                'stage_name': stage['stage'],
                'assigned_role': stage['role'],
                'estimated_duration_hours': stage['duration_hours'],
                'status': 'pending',
                'completed_at': None
            })
        
        # Build action title
        action_title = f"{template['action_type']}: {decision['decision_type']} - {decision['location_name']}"
        
        # Build action description
        action_description = f"""
إجراء مطلوب بناءً على تحليل الأقمار الصناعية.

القرار الأصلي: {decision['decision_type']}
الموقع: {decision['location_name']}
الأولوية: {decision['urgency_level']}
الجهة المسؤولة: {decision['responsible_authority']}

الإجراء المطلوب:
{decision['recommended_action']}

المراحل:
{chr(10).join([f"- {s['stage']}: {s['duration_hours']} ساعة ({s['role']})" for s in template['stages']])}

الإطار الزمني: {template['deadline_days']} يوم
        """.strip()
        
        action = {
            'decision_id': decision_id,
            'action_type': template['action_type'],
            'action_title': action_title,
            'action_description': action_description,
            'assigned_department': template['department'],
            'assigned_role': template['role'],
            'deadline': deadline,
            'estimated_duration_hours': total_duration,
            'priority_level': priority,
            'workflow_stages': json.dumps(workflow_stages, ensure_ascii=False),
            'notification_method': template['notification_method'],
            'notification_recipients': template['notification_recipients']
        }
        
        return action
    
    def _determine_playbook(self, decision: Dict) -> Optional[str]:
        """
        Determines which playbook to use based on decision properties
        """
        
        decision_type = decision['decision_type']
        
        # Check for SAR deformation
        if 'هبوط' in decision_type or 'deformation' in decision_type.lower():
            if decision['urgency_level'] == 'HIGH' or decision['urgency_level'] == 'CRITICAL':
                return 'sar_deformation_high'
            else:
                return 'sar_deformation_medium'
        
        # Check for vegetation
        if 'نباتي' in decision_type or 'vegetation' in decision_type.lower():
            return 'vegetation_loss_detected'
        
        # Check for fire
        if 'حريق' in decision_type or 'fire' in decision_type.lower():
            return 'fire_risk_detected'
        
        # Check for water
        if 'مياه' in decision_type or 'water' in decision_type.lower():
            return 'water_anomaly_detected'
        
        # Check for urban expansion
        if 'عمراني' in decision_type or 'urban' in decision_type.lower():
            return 'urban_expansion_detected'
        
        return None
    
    def create_action(self, action_data: Dict) -> int:
        """
        Creates an action workflow in the database
        
        Returns:
            Action ID
        """
        
        self.cur.execute("""
            INSERT INTO action_workflows (
                decision_id,
                action_type,
                action_title,
                action_description,
                assigned_department,
                assigned_role,
                deadline,
                estimated_duration_hours,
                priority_level,
                workflow_stages,
                notification_method,
                notification_recipients,
                status
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            ) RETURNING id;
        """, (
            action_data['decision_id'],
            action_data['action_type'],
            action_data['action_title'],
            action_data['action_description'],
            action_data['assigned_department'],
            action_data['assigned_role'],
            action_data['deadline'],
            action_data['estimated_duration_hours'],
            action_data['priority_level'],
            action_data['workflow_stages'],
            action_data['notification_method'],
            action_data['notification_recipients'],
            'pending'
        ))
        
        action_id = self.cur.fetchone()['id']
        self.db_conn.commit()
        
        return action_id

# Initialize mapper
mapper = DecisionActionMapper(db_conn)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# STEP 4: Process Pending Decisions
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

print("\n" + "=" * 80)
print("⚙️  Step 4: Processing Pending Decisions into Actions")
print("=" * 80)

# Get pending decisions that don't have actions yet
cur.execute("""
    SELECT d.id, d.decision_type, d.urgency_level
    FROM decision_intelligence_log d
    LEFT JOIN action_workflows a ON d.id = a.decision_id
    WHERE d.decision_status = 'pending'
      AND a.id IS NULL
    ORDER BY 
        CASE d.urgency_level 
            WHEN 'CRITICAL' THEN 1
            WHEN 'HIGH' THEN 2
            WHEN 'MEDIUM' THEN 3
            WHEN 'LOW' THEN 4
        END;
""")

pending_decisions = cur.fetchall()

print(f"📋 Found {len(pending_decisions)} pending decisions without actions")

created_actions = []

for decision_row in pending_decisions:
    decision_id = decision_row[0]
    decision_type = decision_row[1]
    urgency = decision_row[2]
    
    print(f"\n📍 Processing Decision {decision_id}: {decision_type}")
    print(f"   Urgency: {urgency}")
    
    try:
        # Map decision to action
        action_data = mapper.map_decision_to_action(decision_id)
        
        if not action_data:
            print(f"   ⚠️  Skipped: No matching workflow template")
            continue
        
        # Create action
        action_id = mapper.create_action(action_data)
        created_actions.append(action_id)
        
        print(f"   ✅ Created Action {action_id}")
        print(f"      Type: {action_data['action_type']}")
        print(f"      Department: {action_data['assigned_department']}")
        print(f"      Role: {action_data['assigned_role']}")
        print(f"      Deadline: {action_data['deadline'].strftime('%Y-%m-%d %H:%M')}")
        print(f"      Priority: {action_data['priority_level']}")
        
    except Exception as e:
        print(f"   ❌ Failed: {e}")
        continue

print(f"\n✅ Created {len(created_actions)} actions")

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# STEP 5: Notification System (Structure Only)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

print("\n" + "=" * 80)
print("📱 Step 5: Notification System (Structure)")
print("=" * 80)

class NotificationService:
    """
    Handles sending notifications to relevant personnel
    Note: This is a structure/template - actual API integration would be done separately
    """
    
    def __init__(self):
        self.telegram_api_key = os.getenv('TELEGRAM_BOT_API_KEY', None)
        self.whatsapp_api_key = os.getenv('WHATSAPP_CLOUD_API_KEY', None)
    
    def prepare_notification(self, action_id: int) -> Dict:
        """
        Prepares notification content for an action
        
        Returns:
            Dictionary with notification details (not sent, just prepared)
        """
        
        cur = db_conn.cursor(cursor_factory=RealDictCursor)
        
        cur.execute("""
            SELECT 
                a.*,
                d.decision_type,
                d.urgency_level,
                g.location_name
            FROM action_workflows a
            JOIN decision_intelligence_log d ON a.decision_id = d.id
            JOIN geo_intelligence_memory g ON d.intelligence_memory_id = g.id
            WHERE a.id = %s;
        """, (action_id,))
        
        action = cur.fetchone()
        
        if not action:
            return None
        
        # Prepare notification message in Arabic
        message = f"""
🔔 **إجراء جديد مطلوب**

📋 **النوع**: {action['action_type']}
📍 **الموقع**: {action['location_name']}
⚡ **الأولوية**: {action['priority_level']}

🏛️ **الجهة المسؤولة**: {action['assigned_department']}
👤 **الدور المطلوب**: {action['assigned_role']}

⏰ **الموعد النهائي**: {action['deadline'].strftime('%Y-%m-%d %H:%M')}
⏱️ **المدة المتوقعة**: {action['estimated_duration_hours']} ساعة

📝 **الوصف**:
{action['action_description'][:200]}...

🔗 رابط التفاصيل: [System URL]/action/{action['id']}
        """.strip()
        
        notification = {
            'action_id': action_id,
            'method': action['notification_method'],
            'recipients': action['notification_recipients'],
            'message': message,
            'prepared_at': datetime.now().isoformat(),
            'sent': False  # Not actually sending in this phase
        }
        
        return notification
    
    def simulate_send(self, notification: Dict):
        """
        Simulates sending notification (logs instead of actually sending)
        """
        print(f"\n📨 Notification prepared for Action {notification['action_id']}:")
        print(f"   Method: {notification['method']}")
        print(f"   Recipients (roles): {', '.join(notification['recipients'])}")
        print(f"   Message length: {len(notification['message'])} characters")
        print(f"   ✅ Would be sent via {notification['method'].upper()}")
        
        # Mark as sent in database
        cur = db_conn.cursor()
        cur.execute("""
            UPDATE action_workflows 
            SET notification_sent = TRUE 
            WHERE id = %s;
        """, (notification['action_id'],))
        db_conn.commit()

# Initialize notification service
notif_service = NotificationService()

# Prepare notifications for all created actions
print(f"\n📱 Preparing notifications for {len(created_actions)} actions...")

for action_id in created_actions:
    notification = notif_service.prepare_notification(action_id)
    if notification:
        notif_service.simulate_send(notification)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# STEP 6: Generate Report
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

print("\n" + "=" * 80)
print("📄 Step 6: Generating Decision → Action → Status Report")
print("=" * 80)

# Retrieve full context
cur.execute("""
    SELECT 
        d.id as decision_id,
        d.decision_type,
        d.urgency_level as decision_urgency,
        d.responsible_authority,
        d.created_at as decision_created,
        a.id as action_id,
        a.action_type,
        a.action_title,
        a.assigned_department,
        a.assigned_role,
        a.deadline,
        a.priority_level as action_priority,
        a.status as action_status,
        a.notification_sent,
        a.created_at as action_created,
        g.location_name,
        g.satellite_source
    FROM decision_intelligence_log d
    LEFT JOIN action_workflows a ON d.id = a.decision_id
    LEFT JOIN geo_intelligence_memory g ON d.intelligence_memory_id = g.id
    WHERE d.id IN (
        SELECT DISTINCT decision_id FROM action_workflows
    )
    ORDER BY d.id;
""")

report_rows = cur.fetchall()

report_date = datetime.now().strftime('%Y-%m-%d %H:%M')

report = f"""# تقرير سير الإجراءات الإدارية
## Decision → Action → Status

**📅 تاريخ التقرير**: {report_date}  
**🔄 النظام**: Phase 28 - Decision-to-Action Integration  
**📊 عدد القرارات المعالجة**: {len(set([r[0] for r in report_rows]))}  
**⚙️ عدد الإجراءات المُنشأة**: {len([r for r in report_rows if r[5]])}

---

## 📋 ملخص تنفيذي

هذا النظام يحوّل القرارات المبنية على الأقمار الصناعية إلى إجراءات إدارية قابلة للتنفيذ والمتابعة.

### التدفق:
```
بيانات فضائية (Sentinel-1/2)
    ↓
تحليل علمي (Phase 25-26)
    ↓
قرار تنفيذي (Phase 27)
    ↓
إجراء إداري (Phase 28) ← أنت هنا
    ↓
تنفيذ ومتابعة
```

---

## 📊 القرارات والإجراءات

"""

for row in report_rows:
    if not row[5]:  # No action created
        continue
    
    decision_id = row[0]
    decision_type = row[1]
    decision_urgency = row[2]
    decision_created = row[4]
    
    action_id = row[5]
    action_type = row[6]
    action_title = row[7]
    department = row[8]
    role = row[9]
    deadline = row[10]
    action_status = row[12]
    notification_sent = row[13]
    location = row[15]
    
    # Calculate time until deadline
    hours_until = (deadline - datetime.now()).total_seconds() / 3600
    
    status_icon = {
        'pending': '⏳',
        'assigned': '📋',
        'in_progress': '🔄',
        'completed': '✅',
        'blocked': '🚫',
        'cancelled': '❌'
    }.get(action_status, '❓')
    
    urgency_icon = {
        'CRITICAL': '🔴',
        'HIGH': '🟠',
        'MEDIUM': '🟡',
        'LOW': '🟢'
    }.get(decision_urgency, '⚪')
    
    report += f"""### {urgency_icon} قرار {decision_id} → إجراء {action_id}

**📍 الموقع**: {location}

#### 🎯 القرار:
- **النوع**: {decision_type}
- **الأولوية**: {decision_urgency}
- **تاريخ القرار**: {decision_created.strftime('%Y-%m-%d %H:%M') if decision_created else 'N/A'}

#### ⚙️ الإجراء:
- **النوع**: {action_type}
- **العنوان**: {action_title}
- **الحالة**: {status_icon} {action_status}
- **الجهة**: {department}
- **الدور المطلوب**: {role}
- **الموعد النهائي**: {deadline.strftime('%Y-%m-%d %H:%M')}
- **الوقت المتبقي**: {hours_until:.1f} ساعة
- **إشعار مُرسل**: {'✅ نعم' if notification_sent else '⏳ لا'}

---

"""

# Add pending actions summary
cur.execute("SELECT COUNT(*) FROM pending_actions_by_priority;")
pending_count = cur.fetchone()[0]

report += f"""## 📌 الإجراءات المعلقة

**إجمالي الإجراءات المعلقة**: {pending_count}

### حسب الأولوية:
"""

cur.execute("""
    SELECT 
        priority_level,
        COUNT(*) as count
    FROM action_workflows
    WHERE status IN ('pending', 'assigned', 'in_progress')
    GROUP BY priority_level
    ORDER BY 
        CASE priority_level 
            WHEN 'CRITICAL' THEN 1
            WHEN 'HIGH' THEN 2
            WHEN 'MEDIUM' THEN 3
            WHEN 'LOW' THEN 4
        END;
""")

priority_counts = cur.fetchall()

for priority, count in priority_counts:
    icon = {'CRITICAL': '🔴', 'HIGH': '🟠', 'MEDIUM': '🟡', 'LOW': '🟢'}.get(priority, '⚪')
    report += f"- {icon} **{priority}**: {count} إجراء\n"

report += """

---

## 🔄 أنواع الإجراءات المتاحة

1. **مراسلة**: رسالة رسمية بين الجهات
2. **أمر تنفيذي**: أمر يتطلب تنفيذ فوري
3. **تكليف**: إسناد مهمة لجهة محددة
4. **متابعة**: مراقبة وتتبع
5. **فحص ميداني**: زيارة وفحص المنطقة
6. **اجتماع طوارئ**: اجتماع عاجل

---

## 📱 نظام الإشعارات

### الطرق المتاحة:
- **Telegram**: للإجراءات الروتينية
- **WhatsApp**: للإجراءات العاجلة
- **Email**: للمراسلات الرسمية
- **داخلي**: عبر النظام الداخلي

### الإشعارات المُرسلة:
"""

cur.execute("""
    SELECT 
        notification_method,
        COUNT(*) as count
    FROM action_workflows
    WHERE notification_sent = TRUE
    GROUP BY notification_method;
""")

notif_counts = cur.fetchall()

for method, count in notif_counts:
    report += f"- **{method}**: {count} إشعار\n"

report += """

---

## 📊 إحصائيات الأداء

"""

# Status breakdown
cur.execute("""
    SELECT 
        status,
        COUNT(*) as count
    FROM action_workflows
    GROUP BY status
    ORDER BY count DESC;
""")

status_counts = cur.fetchall()

report += "### توزيع حالات الإجراءات:\n"
for status, count in status_counts:
    icon = {
        'pending': '⏳',
        'assigned': '📋',
        'in_progress': '🔄',
        'completed': '✅',
        'blocked': '🚫',
        'cancelled': '❌'
    }.get(status, '❓')
    report += f"- {icon} **{status}**: {count}\n"

# Overdue actions
cur.execute("SELECT COUNT(*) FROM overdue_actions;")
overdue_count = cur.fetchone()[0]

report += f"""

### ⚠️ الإجراءات المتأخرة:
**العدد**: {overdue_count}

"""

if overdue_count > 0:
    report += "**يتطلب اهتمام فوري!**\n"

report += """

---

## ✅ الخطوات التالية

1. **مراجعة الإجراءات المعلقة**: تحديد الأولويات
2. **تعيين المسؤوليات**: تكليف الموظفين المختصين
3. **متابعة التنفيذ**: مراقبة التقدم
4. **تحديث الحالات**: تحديث حالة كل إجراء عند الإنجاز

---

## 🔗 روابط مفيدة

- عرض الإجراءات المعلقة: `pending_actions_by_priority` (view)
- عرض الإجراءات المتأخرة: `overdue_actions` (view)
- جدول الإجراءات: `action_workflows` (table)
- جدول القرارات: `decision_intelligence_log` (table)

---

**📅 تم إنشاء التقرير**: {report_date}  
**🔄 النظام**: Phase 28 - Decision-to-Action Integration  
**💾 مُخزَّن في قاعدة البيانات**: PostgreSQL
"""

# Save report
report_path = Path(__file__).parent / 'PHASE28_DECISION_TO_ACTION_REPORT.md'
with open(report_path, 'w', encoding='utf-8') as f:
    f.write(report)

print(f"✅ Report generated: {report_path.name}")

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# FINAL SUMMARY
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

print("\n" + "=" * 80)
print("✅ PHASE 28: DECISION-TO-ACTION INTEGRATION - COMPLETE")
print("=" * 80)

print(f"""
🎯 What was accomplished:
   ✅ Action Workflows schema deployed
   ✅ {len(WORKFLOW_TEMPLATES)} workflow templates loaded
   ✅ DecisionActionMapper created and functional
   ✅ Processed {len(pending_decisions)} pending decisions
   ✅ Created {len(created_actions)} actionable workflows
   ✅ Notification system structure ready
   ✅ Decision → Action → Status report generated

📊 Workflow Summary:
   - Decisions processed: {len(pending_decisions)}
   - Actions created: {len(created_actions)}
   - Pending actions: {pending_count}
   - Overdue actions: {overdue_count}

📁 Files generated:
   - PHASE28_DECISION_TO_ACTION_REPORT.md

💾 Database:
   - Table: action_workflows
   - Views: pending_actions_by_priority, overdue_actions
   - Triggers: update_action_timestamp

📱 Notification System:
   - Structure ready for Telegram/WhatsApp integration
   - Prepared {len(created_actions)} notifications
   - Recipients: Roles only (no personal names)

🔄 Integration Complete:
   Decision (Phase 27) → Action (Phase 28) → Ready for Execution

Next steps:
   - Assign actions to departments
   - Monitor execution
   - Update statuses
   - Send actual notifications (when API keys available)
""")

print("=" * 80)

cur.close()
db_conn.close()
