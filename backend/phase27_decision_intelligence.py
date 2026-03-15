#!/usr/bin/env python3
"""
Phase 27: Decision Intelligence Layer
Transforms satellite analysis into actionable decisions
"""

import sys
import os
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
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
print("🧠 PHASE 27: DECISION INTELLIGENCE LAYER")
print("=" * 80)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# STEP 1: Setup Database Schema
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

print("\n📊 Step 1: Setting up Decision Intelligence Schema...")

try:
    db_conn = psycopg2.connect(
        "dbname=digital_employees user=digital password=DigitalPass2026! host=127.0.0.1 port=5433"
    )
    cur = db_conn.cursor()
    
    # Read and execute schema
    schema_path = Path(__file__).parent / 'schema_phase27_decision_intelligence.sql'
    with open(schema_path, 'r') as f:
        schema_sql = f.read()
    
    cur.execute(schema_sql)
    db_conn.commit()
    
    print("✅ Decision Intelligence schema created")
    
    # Verify
    cur.execute("""
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_name = 'decision_intelligence_log';
    """)
    
    if cur.fetchone():
        print("✅ Table 'decision_intelligence_log' ready")
    
except Exception as e:
    print(f"❌ Schema setup failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# STEP 2: Decision Playbooks
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

print("\n" + "=" * 80)
print("📋 Step 2: Loading Decision Playbooks")
print("=" * 80)

DECISION_PLAYBOOKS = {
    # Scenario 1: Vegetation loss detected
    "vegetation_loss_detected": {
        "decision_type": "حماية الغطاء النباتي - فقدان أخضر",
        "triggers": {
            "ndvi_drop": 0.15,  # NDVI dropped by 0.15 or more
            "satellite": ["sentinel-2"]
        },
        "urgency_mapping": {
            "ndvi_drop_critical": (0.3, "CRITICAL"),  # >30% drop
            "ndvi_drop_high": (0.2, "HIGH"),
            "ndvi_drop_medium": (0.15, "MEDIUM")
        },
        "responsible_authority": "وزارة البيئة + البلدية",
        "short_term_action": "فحص ميداني فوري للمنطقة لتحديد سبب الفقدان (بناء غير مرخص، حريق، جفاف)",
        "mid_term_action": "إيقاف أي نشاط بناء غير مرخص، تقييم إمكانية إعادة التشجير",
        "long_term_action": "وضع المنطقة تحت الحماية، تطوير خطة تشجير مستدامة",
        "consequences_if_ignored": "فقدان دائم للمساحات الخضراء، زيادة درجة الحرارة المحلية، تدهور بيئي",
        "time_window": "24-48 ساعة للفحص الميداني"
    },
    
    # Scenario 2: SAR deformation risk - Medium
    "sar_deformation_medium": {
        "decision_type": "مراقبة هبوط أرضي محتمل",
        "triggers": {
            "risk_score": (0.3, 0.6),  # Medium risk
            "satellite": ["sentinel-1"]
        },
        "urgency_mapping": {
            "default": "MEDIUM"
        },
        "responsible_authority": "البلدية + إدارة الطرق",
        "short_term_action": "فحص بصري للطرق والمباني، مراجعة سجلات الشكاوى من السكان",
        "mid_term_action": "تركيب نقاط مراقبة جيوديسية (GPS benchmarks)، إعادة التحليل بعد 3 أشهر",
        "long_term_action": "تطوير نظام مراقبة دائم باستخدام SAR، دراسة جيوتقنية تفصيلية",
        "consequences_if_ignored": "احتمال تشقق الطرق، تلف البنية التحتية تدريجياً، تكاليف إصلاح مرتفعة لاحقاً",
        "time_window": "أسبوع واحد للفحص الأولي"
    },
    
    # Scenario 3: SAR deformation risk - High
    "sar_deformation_high": {
        "decision_type": "خطر هبوط أرضي عالي - تدخل عاجل",
        "triggers": {
            "risk_score": (0.6, 1.0),  # High risk
            "satellite": ["sentinel-1"]
        },
        "urgency_mapping": {
            "default": "HIGH"
        },
        "responsible_authority": "البلدية + إدارة الطرق + الدفاع المدني",
        "short_term_action": "فحص هندسي عاجل، إغلاق الطرق/المباني المتضررة إذا لزم الأمر",
        "mid_term_action": "مسح جيوديسي دقيق (GPS/Total Station)، تحليل InSAR كامل، تقييم هندسي شامل",
        "long_term_action": "تنفيذ حلول هندسية (حقن التربة، تعزيز الأساسات)، إعادة تخطيط المنطقة",
        "consequences_if_ignored": "انهيارات محتملة، خطر على الأرواح، أضرار مادية كبيرة، مسؤولية قانونية",
        "time_window": "48 ساعة للفحص الهندسي"
    },
    
    # Scenario 4: Fire risk or burn scar detected
    "fire_risk_detected": {
        "decision_type": "آثار حريق أو خطر حريق",
        "triggers": {
            "nbr_low": -0.1,  # NBR indicating burn or high fire risk
            "satellite": ["sentinel-2"]
        },
        "urgency_mapping": {
            "nbr_critical": (-0.3, "HIGH"),
            "nbr_medium": (-0.1, "MEDIUM")
        },
        "responsible_authority": "الدفاع المدني + وزارة البيئة",
        "short_term_action": "فحص ميداني للتأكد من وجود آثار حريق، تقييم انتشار الضرر",
        "mid_term_action": "تحليل أسباب الحريق، تطهير المنطقة من المخلفات القابلة للاشتعال",
        "long_term_action": "تطوير خطة وقاية من الحرائق، تركيب أبراج مراقبة، حملات توعية",
        "consequences_if_ignored": "انتشار الحرائق، خطر على الأرواح والممتلكات، تلوث هوائي",
        "time_window": "فوري - خلال 12 ساعة"
    },
    
    # Scenario 5: Water stress or flooding risk
    "water_anomaly_detected": {
        "decision_type": "تغير في المسطحات المائية",
        "triggers": {
            "ndwi_change": 0.2,  # Significant NDWI change
            "satellite": ["sentinel-2"]
        },
        "urgency_mapping": {
            "ndwi_high": (0.3, "MEDIUM"),
            "ndwi_medium": (0.2, "LOW")
        },
        "responsible_authority": "وزارة الموارد المائية + البلدية",
        "short_term_action": "فحص المنطقة لتحديد سبب التغير (فيضان، تسرب، تبخر)",
        "mid_term_action": "تقييم البنية التحتية للصرف، إصلاح أي تسربات، مراقبة مستمرة",
        "long_term_action": "تحسين أنظمة الصرف، تطوير خطة إدارة مياه الأمطار",
        "consequences_if_ignored": "فيضانات، أضرار للطرق والمباني، انتشار أمراض",
        "time_window": "3-5 أيام للفحص"
    },
    
    # Scenario 6: Urban expansion detected
    "urban_expansion_detected": {
        "decision_type": "توسع عمراني غير مخطط",
        "triggers": {
            "ndvi_drop": 0.2,
            "urban_change": True,
            "satellite": ["sentinel-2"]
        },
        "urgency_mapping": {
            "rapid_expansion": "MEDIUM",
            "moderate_expansion": "LOW"
        },
        "responsible_authority": "البلدية + التخطيط العمراني",
        "short_term_action": "مراجعة تراخيص البناء في المنطقة، فحص ميداني للتأكد من الالتزام بالمخططات",
        "mid_term_action": "إيقاف البناء غير المرخص، تحديث المخططات العمرانية",
        "long_term_action": "تطوير سياسات تخطيط عمراني مستدام، تخصيص مناطق للتوسع المخطط",
        "consequences_if_ignored": "فوضى عمرانية، ضغط على البنية التحتية، فقدان المساحات الخضراء",
        "time_window": "أسبوعين للمراجعة"
    }
}

print(f"✅ Loaded {len(DECISION_PLAYBOOKS)} decision playbooks")
for pb_name, pb_data in DECISION_PLAYBOOKS.items():
    print(f"   - {pb_name}: {pb_data['decision_type']}")

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# STEP 3: Decision Engine
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

print("\n" + "=" * 80)
print("🧠 Step 3: Decision Engine - Evaluating Context")
print("=" * 80)

def evaluate_decision_context(analysis_record: Dict) -> Dict:
    """
    Evaluates a satellite analysis record and determines appropriate decisions
    
    Args:
        analysis_record: Row from geo_intelligence_memory table
        
    Returns:
        Dictionary with decision details
    """
    
    satellite_source = analysis_record.get('satellite_source', '')
    ndvi_mean = analysis_record.get('ndvi_mean')
    ndwi_mean = analysis_record.get('ndwi_mean')
    nbr_mean = analysis_record.get('nbr_mean')
    analysis_type = analysis_record.get('analysis_type', '')
    analysis_confidence = analysis_record.get('analysis_confidence', 0.5)
    
    decisions = []
    
    # Check SAR deformation risk
    if satellite_source == 'sentinel-1' and 'sar' in analysis_type:
        # Extract risk info from analysis_algorithm_version (stored as JSON)
        algorithm_version = analysis_record.get('analysis_algorithm_version', '{}')
        try:
            metadata = json.loads(algorithm_version) if algorithm_version else {}
            risk_score = metadata.get('risk_score', 0.35)
            risk_level = metadata.get('risk_level', 'متوسط (Medium)')
            risk_factors = metadata.get('risk_factors', [])
            
            # Determine playbook based on risk score
            if risk_score >= 0.6:
                playbook = DECISION_PLAYBOOKS['sar_deformation_high']
                urgency = 'HIGH'
            elif risk_score >= 0.3:
                playbook = DECISION_PLAYBOOKS['sar_deformation_medium']
                urgency = 'MEDIUM'
            else:
                playbook = None  # Low risk, no immediate decision needed
            
            if playbook:
                decisions.append({
                    'playbook_name': 'sar_deformation_high' if risk_score >= 0.6 else 'sar_deformation_medium',
                    'decision_type': playbook['decision_type'],
                    'urgency_level': urgency,
                    'responsible_authority': playbook['responsible_authority'],
                    'recommended_action': playbook['short_term_action'],
                    'short_term_action': playbook['short_term_action'],
                    'mid_term_action': playbook['mid_term_action'],
                    'long_term_action': playbook['long_term_action'],
                    'consequences_if_ignored': playbook['consequences_if_ignored'],
                    'time_window': playbook['time_window'],
                    'decision_confidence': analysis_confidence,
                    'supporting_indicators': {
                        'risk_score': risk_score,
                        'risk_level': risk_level,
                        'sar_images_count': metadata.get('images_count', 0),
                        'time_span_days': metadata.get('time_span_days', 0)
                    },
                    'risk_factors': risk_factors,
                    'key_limitations': f"تحليل مبني على metadata. للدقة العالية: يتطلب InSAR كامل. مستوى الثقة: {analysis_confidence:.1%}"
                })
        except:
            pass
    
    # Check Sentinel-2 optical indicators
    if satellite_source == 'sentinel-2':
        # NDVI check - vegetation loss
        if ndvi_mean is not None and ndvi_mean < 0.25:
            # Potential vegetation loss (urban area typically 0.2-0.4)
            playbook = DECISION_PLAYBOOKS['vegetation_loss_detected']
            
            if ndvi_mean < 0.15:
                urgency = 'MEDIUM'
            else:
                urgency = 'LOW'
            
            decisions.append({
                'playbook_name': 'vegetation_loss_detected',
                'decision_type': playbook['decision_type'],
                'urgency_level': urgency,
                'responsible_authority': playbook['responsible_authority'],
                'recommended_action': playbook['short_term_action'],
                'short_term_action': playbook['short_term_action'],
                'mid_term_action': playbook['mid_term_action'],
                'long_term_action': playbook['long_term_action'],
                'consequences_if_ignored': playbook['consequences_if_ignored'],
                'time_window': playbook['time_window'],
                'decision_confidence': analysis_confidence,
                'supporting_indicators': {
                    'ndvi_mean': ndvi_mean,
                    'ndvi_status': 'منخفض' if ndvi_mean < 0.2 else 'متوسط-منخفض'
                },
                'risk_factors': ['غطاء نباتي منخفض', 'منطقة حضرية'],
                'key_limitations': f"تحليل مبني على metadata. NDVI مُقدَّر. مستوى الثقة: {analysis_confidence:.1%}"
            })
        
        # NBR check - fire risk
        if nbr_mean is not None and nbr_mean < 0.1:
            playbook = DECISION_PLAYBOOKS['fire_risk_detected']
            
            if nbr_mean < -0.1:
                urgency = 'HIGH'
            else:
                urgency = 'MEDIUM'
            
            decisions.append({
                'playbook_name': 'fire_risk_detected',
                'decision_type': playbook['decision_type'],
                'urgency_level': urgency,
                'responsible_authority': playbook['responsible_authority'],
                'recommended_action': playbook['short_term_action'],
                'short_term_action': playbook['short_term_action'],
                'mid_term_action': playbook['mid_term_action'],
                'long_term_action': playbook['long_term_action'],
                'consequences_if_ignored': playbook['consequences_if_ignored'],
                'time_window': playbook['time_window'],
                'decision_confidence': analysis_confidence,
                'supporting_indicators': {
                    'nbr_mean': nbr_mean,
                    'nbr_status': 'خطر حريق' if nbr_mean < -0.1 else 'منطقة مراقبة'
                },
                'risk_factors': ['نباتات جافة محتملة', 'منطقة حضرية'],
                'key_limitations': f"تحليل مبني على metadata. NBR مُقدَّر. مستوى الثقة: {analysis_confidence:.1%}"
            })
    
    return decisions

# Retrieve analysis records from database
print("\n📊 Retrieving analysis records from database...")

cur.execute("""
    SELECT * FROM geo_intelligence_memory 
    WHERE analyzed_at >= NOW() - INTERVAL '7 days'
    ORDER BY analyzed_at DESC;
""")

columns = [desc[0] for desc in cur.description]
records = []
for row in cur.fetchall():
    record_dict = dict(zip(columns, row))
    records.append(record_dict)

print(f"✅ Found {len(records)} recent analysis records")

# Evaluate each record
all_decisions = []

for record in records:
    print(f"\n📍 Evaluating: {record['location_name']} ({record['satellite_source']})")
    
    decisions = evaluate_decision_context(record)
    
    if decisions:
        for decision in decisions:
            decision['intelligence_memory_id'] = record['id']
            all_decisions.append(decision)
            print(f"   ✅ Decision: {decision['decision_type']}")
            print(f"      Urgency: {decision['urgency_level']}")
            print(f"      Authority: {decision['responsible_authority']}")
    else:
        print(f"   ℹ️  No actionable decisions required (status: nominal)")

print(f"\n✅ Generated {len(all_decisions)} decisions total")

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# STEP 4: Store Decisions in Database
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

print("\n" + "=" * 80)
print("💾 Step 4: Storing Decisions in Database")
print("=" * 80)

stored_decision_ids = []

for decision in all_decisions:
    try:
        cur.execute("""
            INSERT INTO decision_intelligence_log (
                intelligence_memory_id,
                decision_type,
                urgency_level,
                responsible_authority,
                recommended_action,
                short_term_action,
                mid_term_action,
                long_term_action,
                consequences_if_ignored,
                time_window,
                decision_confidence,
                key_limitations,
                supporting_indicators,
                risk_factors,
                decision_status,
                decision_made_by
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            ) RETURNING id;
        """, (
            decision['intelligence_memory_id'],
            decision['decision_type'],
            decision['urgency_level'],
            decision['responsible_authority'],
            decision['recommended_action'],
            decision['short_term_action'],
            decision['mid_term_action'],
            decision['long_term_action'],
            decision['consequences_if_ignored'],
            decision['time_window'],
            decision['decision_confidence'],
            decision['key_limitations'],
            json.dumps(decision['supporting_indicators']),
            decision['risk_factors'],
            'pending',
            'Phase27_DecisionEngine'
        ))
        
        decision_id = cur.fetchone()[0]
        stored_decision_ids.append(decision_id)
        db_conn.commit()
        
        print(f"✅ Stored decision ID: {decision_id} - {decision['decision_type']}")
        
    except Exception as e:
        print(f"❌ Failed to store decision: {e}")
        db_conn.rollback()

print(f"\n✅ Stored {len(stored_decision_ids)} decisions in database")

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# STEP 5: Generate Executive Report
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

print("\n" + "=" * 80)
print("📄 Step 5: Generating Executive Decision Report")
print("=" * 80)

# Retrieve decisions with full context
cur.execute("""
    SELECT 
        d.*,
        g.location_name,
        g.satellite_source,
        g.acquisition_date,
        g.analyzed_at
    FROM decision_intelligence_log d
    JOIN geo_intelligence_memory g ON d.intelligence_memory_id = g.id
    WHERE d.id = ANY(%s)
    ORDER BY 
        CASE d.urgency_level 
            WHEN 'CRITICAL' THEN 1
            WHEN 'HIGH' THEN 2
            WHEN 'MEDIUM' THEN 3
            WHEN 'LOW' THEN 4
        END,
        d.created_at DESC;
""", (stored_decision_ids,))

decision_rows = cur.fetchall()
decision_columns = [desc[0] for desc in cur.description]
decisions_full = [dict(zip(decision_columns, row)) for row in decision_rows]

# Generate report
report_date = datetime.now().strftime('%Y-%m-%d %H:%M')

report = f"""# تقرير قرارات تنفيذية مُوصى بها
## مبني على تحليل الأقمار الصناعية - أبو سليم، طرابلس

**📅 تاريخ التقرير**: {report_date}  
**🎯 الجهة المستهدفة**: الإدارة التنفيذية للبلدية  
**📊 عدد القرارات**: {len(decisions_full)} قرار  
**🗂️ المصدر**: تحليل Sentinel-2 (بصري) + Sentinel-1 (رادار)

---

## 📌 ملخص تنفيذي

هذا التقرير يحوّل البيانات الفضائية المعقدة إلى قرارات إدارية واضحة وقابلة للتنفيذ.  
تم تحليل بيانات الأقمار الصناعية للأيام الأخيرة واستخلاص القرارات التالية:

### التوزيع حسب الأولوية:
"""

# Count by urgency
urgency_counts = {}
for d in decisions_full:
    urgency = d['urgency_level']
    urgency_counts[urgency] = urgency_counts.get(urgency, 0) + 1

urgency_icons = {
    'CRITICAL': '🔴',
    'HIGH': '🟠',
    'MEDIUM': '🟡',
    'LOW': '🟢'
}

for urgency in ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW']:
    count = urgency_counts.get(urgency, 0)
    icon = urgency_icons.get(urgency, '⚪')
    report += f"- {icon} **{urgency}**: {count} قرار\n"

report += "\n---\n\n"

# Detail each decision
report += "## 📋 القرارات التنفيذية المطلوبة\n\n"

for idx, decision in enumerate(decisions_full, 1):
    urgency_icon = urgency_icons.get(decision['urgency_level'], '⚪')
    
    report += f"""### {urgency_icon} قرار {idx}: {decision['decision_type']}

**الأولوية**: {urgency_icon} {decision['urgency_level']}  
**الموقع**: {decision['location_name']}  
**الجهة المسؤولة**: {decision['responsible_authority']}  
**الإطار الزمني**: {decision['time_window']}

#### 📍 الإجراء المطلوب:
{decision['recommended_action']}

#### 🎯 خطة العمل بالمراحل:

**المرحلة الأولى (فوري - أسبوع)**:
{decision['short_term_action']}

**المرحلة الثانية (شهر - 3 أشهر)**:
{decision['mid_term_action']}

**المرحلة الثالثة (طويل الأمد)**:
{decision['long_term_action']}

#### ⚠️ العواقب في حالة التجاهل:
{decision['consequences_if_ignored']}

#### 📊 أساس القرار:
- **مصدر البيانات**: {decision['satellite_source'].upper()}
- **تاريخ التحليل**: {decision['analyzed_at'].strftime('%Y-%m-%d') if decision['analyzed_at'] else 'N/A'}
- **مستوى الثقة**: {decision['decision_confidence']:.0%}

#### ⚠️ القيود والملاحظات:
{decision['key_limitations']}

---

"""

# Add final notes
report += """## 📝 ملاحظات مهمة

### 🎯 كيفية التعامل مع هذا التقرير:

1. **القرارات الحمراء (CRITICAL) والبرتقالية (HIGH)**:  
   تتطلب اهتمام فوري وتخصيص ميزانية عاجلة.

2. **القرارات الصفراء (MEDIUM)**:  
   يجب إدراجها في خطة العمل للشهر القادم.

3. **القرارات الخضراء (LOW)**:  
   للمراقبة والتخطيط طويل الأمد.

### 🔬 مستوى الدقة والثقة:

- ✅ **البيانات حقيقية 100%**: من أقمار صناعية تابعة للاتحاد الأوروبي (Copernicus)
- ⚠️ **التحليل الحالي**: مبني على بيانات وصفية (metadata)
- 🔄 **للدقة العليا**: يتطلب تحليل متقدم أو فحص ميداني

### 💡 التوصيات العامة:

1. **إنشاء فريق متابعة**: لتنفيذ القرارات حسب الأولوية
2. **تخصيص ميزانية**: لكل قرار حسب مرحلته
3. **مراقبة دورية**: إعادة التحليل كل 3 أشهر
4. **توثيق النتائج**: لبناء قاعدة معرفة تاريخية

---

## 📊 ملحق: البيانات الداعمة

### الأقمار الصناعية المستخدمة:

**Sentinel-2 (بصري)**:
- الاستخدام: مراقبة النباتات، المياه، الحرائق
- الدقة: 10 متر/بكسل
- التكرار: كل 5 أيام

**Sentinel-1 (رادار SAR)**:
- الاستخدام: كشف هبوط الأرض، تشققات
- الدقة: 10 متر/بكسل
- التكرار: كل 6-12 يوم
- الميزة: يعمل في أي طقس (لا يتأثر بالسحب)

### الجهات المُوصى بإشراكها:

- 🏛️ **البلدية**: التخطيط العمراني والبنية التحتية
- 🌱 **وزارة البيئة**: حماية الغطاء النباتي
- 🚧 **إدارة الطرق**: صيانة ومراقبة الطرق
- 🚒 **الدفاع المدني**: الحرائق والطوارئ
- 💧 **الموارد المائية**: إدارة المياه والصرف

---

## ✅ الخطوة التالية

**قرار إداري مطلوب**:
1. مراجعة هذا التقرير من الإدارة العليا
2. اعتماد القرارات وتكليف الجهات المسؤولة
3. تحديد الميزانيات المطلوبة
4. البدء بالتنفيذ حسب الأولويات

**للاستفسارات أو التوضيحات**:  
فريق الذكاء الجغرافي - Digital Employees  
البريد الإلكتروني: geointel@digital-employees.ly

---

**🔒 هذا التقرير مُخزّن في قاعدة البيانات**  
**📅 يمكن تحديثه تلقائياً عند توفر بيانات جديدة**

**تم إنشاء التقرير بواسطة**: نظام الذكاء الجغرافي - Phase 27  
**التاريخ**: {report_date}
"""

# Save report
report_path = Path(__file__).parent / 'PHASE27_EXECUTIVE_DECISION_REPORT.md'
with open(report_path, 'w', encoding='utf-8') as f:
    f.write(report)

print(f"✅ Executive report generated: {report_path.name}")
print(f"   Total decisions: {len(decisions_full)}")
print(f"   Report size: {len(report)} characters")

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# FINAL SUMMARY
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

print("\n" + "=" * 80)
print("✅ PHASE 27: DECISION INTELLIGENCE LAYER - COMPLETE")
print("=" * 80)

print(f"""
🎯 What was accomplished:
   ✅ Decision Intelligence schema deployed
   ✅ {len(DECISION_PLAYBOOKS)} decision playbooks loaded
   ✅ Evaluated {len(records)} satellite analysis records
   ✅ Generated {len(all_decisions)} actionable decisions
   ✅ Stored {len(stored_decision_ids)} decisions in database
   ✅ Generated executive report for municipality

📊 Decision breakdown:
""")

for urgency in ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW']:
    count = urgency_counts.get(urgency, 0)
    icon = urgency_icons.get(urgency, '⚪')
    print(f"   {icon} {urgency}: {count} decisions")

print(f"""
📁 Files generated:
   - PHASE27_EXECUTIVE_DECISION_REPORT.md

💾 Database:
   - Table: decision_intelligence_log
   - Records: {len(stored_decision_ids)}
   - View: pending_critical_decisions

🔄 Next steps:
   - Review decisions with management
   - Assign responsibilities to authorities
   - Allocate budgets
   - Monitor execution
""")

print("=" * 80)

cur.close()
db_conn.close()
