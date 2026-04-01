#!/usr/bin/env python3
"""
PHASE CANONICAL-RESET
=====================
Delete all test/business data and seed one coherent
Infrastructure Operations & Maintenance Company (شركة تشغيل وصيانة البنية التحتية).

Run: python3 canonical_seed.py
"""

import asyncio
import asyncpg
import uuid
import json
from datetime import date, timedelta, datetime

DB = dict(
    host='localhost', port=5433,
    user='digital', password='DigitalPass2026!',
    database='digital_employees'
)

# ──────────────────────────────────────────────
# Canonical IDs (deterministic for repeatability)
# ──────────────────────────────────────────────
TENANT_CODE   = 'INFRA_OPS'
TENANT_NAME   = 'شركة تشغيل وصيانة البنية التحتية'
TENANT_ID_STR = 'aaaaaaaa-0000-4000-a000-000000000001'

# project IDs (integer — auto-generated, stored after insert)
PROJECT_IDS = {}   # filled during seeding

# layer UUIDs (deterministic)
LAYER_PUMP   = uuid.UUID('bbbbbbbb-0001-4000-b000-000000000001')
LAYER_PIPE   = uuid.UUID('bbbbbbbb-0002-4000-b000-000000000002')
LAYER_SCHOOL = uuid.UUID('bbbbbbbb-0003-4000-b000-000000000003')
LAYER_VALVE  = uuid.UUID('bbbbbbbb-0004-4000-b000-000000000004')
LAYER_DEPOT  = uuid.UUID('bbbbbbbb-0005-4000-b000-000000000005')
LAYER_SENSOR = uuid.UUID('bbbbbbbb-0006-4000-b000-000000000006')


# ──────────────────────────────────────────────
# STEP 1 — Clean all disposable data
# ──────────────────────────────────────────────
async def clean_data(conn):
    print("\n── STEP 1: Cleaning disposable data ─────────────────────")

    # Ordered deletion respecting FK constraints
    steps = [
        # AI / brain memory (non-schema)
        ("workspace.early_warning_events",   "DELETE FROM workspace.early_warning_events"),
        ("workspace.derived_warnings",        "DELETE FROM workspace.derived_warnings"),
        ("workspace.risk_alerts",             "DELETE FROM workspace.risk_alerts"),
        ("workspace.work_orders",             "DELETE FROM workspace.work_orders"),
        ("workspace.maintenance_records",     "DELETE FROM workspace.maintenance_records"),
        ("workspace.operational_memory_trace","DELETE FROM workspace.operational_memory_trace"),
        ("workspace.conversation_history",    "DELETE FROM workspace.conversation_history"),
        ("workspace.audit_log",               "DELETE FROM workspace.audit_log"),
        ("workspace.ingestion_audit",         "DELETE FROM workspace.ingestion_audit"),
        ("workspace.uploaded_data",           "DELETE FROM workspace.uploaded_data"),
        ("workspace.asset_temporal_analysis", "DELETE FROM workspace.asset_temporal_analysis"),
        ("workspace.asset_events",            "DELETE FROM workspace.asset_events"),
        ("workspace.spatial_risk_scores",     "DELETE FROM workspace.spatial_risk_scores"),
        ("workspace.policy_usage_log",        "DELETE FROM workspace.policy_usage_log"),
        ("workspace.policy_usage_daily_summary","DELETE FROM workspace.policy_usage_daily_summary"),
        ("workspace.policy_version_history",  "DELETE FROM workspace.policy_version_history"),
        ("workspace.institutional_policy",    "DELETE FROM workspace.institutional_policy"),
        ("workspace.layer_features",          "DELETE FROM workspace.layer_features"),
        ("workspace.site_memberships",        "DELETE FROM workspace.site_memberships"),
        ("workspace.project_memberships",     "DELETE FROM workspace.project_memberships"),
        ("workspace.project_layers",          "DELETE FROM workspace.project_layers"),
        ("workspace.layer_permissions",       "DELETE FROM workspace.layer_permissions"),
        # assets + layers + projects (main data)
        ("workspace.assets",                  "DELETE FROM workspace.assets"),
        ("workspace.layers",                  "DELETE FROM workspace.layers"),
        ("workspace.project_sites",           "DELETE FROM workspace.project_sites"),
        ("workspace.employees",               "DELETE FROM workspace.employees"),
        ("workspace.departments",             "DELETE FROM workspace.departments"),
        ("workspace.projects",                "DELETE FROM workspace.projects WHERE tenant_id IS NOT NULL OR tenant_id IS NULL"),
        # public brain/AI tables
        ("public.ai_alerts",                  "DELETE FROM public.ai_alerts"),
        ("public.environmental_alerts",       "DELETE FROM public.environmental_alerts"),
        ("public.geo_intelligence_memory",    "DELETE FROM public.geo_intelligence_memory"),
        ("public.incident_patterns",          "DELETE FROM public.incident_patterns"),
        ("public.learning_events",            "DELETE FROM public.learning_events"),
        ("public.conversation_knowledge",     "DELETE FROM public.conversation_knowledge"),
        ("public.conversation_messages",      "DELETE FROM public.conversation_messages"),
        ("public.conversation_sessions",      "DELETE FROM public.conversation_sessions"),
        ("public.conversations",              "DELETE FROM public.conversations"),
        ("public.decision_intelligence_log",  "DELETE FROM public.decision_intelligence_log"),
        ("public.response_improvements",      "DELETE FROM public.response_improvements"),
        ("public.approval_log",               "DELETE FROM public.approval_log"),
        ("public.tenant_access_logs",         "DELETE FROM public.tenant_access_logs"),
        # tenants — keep schema, remove all rows
        ("public.tenants",                    "DELETE FROM public.tenants"),
    ]

    for label, sql in steps:
        try:
            result = await conn.execute(sql)
            rows = result.split()[-1] if result else '?'
            print(f"  ✅ {label:50s} deleted={rows}")
        except Exception as e:
            print(f"  ⚠️  {label:50s} SKIP: {e}")

    print("── Data cleaned ✅")


# ──────────────────────────────────────────────
# STEP 2 — Seed tenant
# ──────────────────────────────────────────────
async def seed_tenant(conn):
    print("\n── STEP 2: Seeding canonical tenant ─────────────────────")
    tid = await conn.fetchval("""
        INSERT INTO public.tenants (
            tenant_id, tenant_code, tenant_name,
            subscription_tier, features_enabled,
            max_users, max_projects, max_assets, status
        ) VALUES ($1, $2, $3, $4, $5::jsonb, $6, $7, $8, $9)
        ON CONFLICT (tenant_code) DO UPDATE SET
            tenant_name = EXCLUDED.tenant_name,
            status = 'active'
        RETURNING tenant_id::text
    """,
        uuid.UUID(TENANT_ID_STR),
        TENANT_CODE,
        TENANT_NAME,
        'enterprise',
        json.dumps({
            'ai_assistant': True, 'gis_analysis': True,
            'risk_management': True, 'maintenance': True,
            'hr_module': True, 'finance_module': True
        }),
        500, 50, 5000, 'active'
    )
    print(f"  ✅ Tenant created: {TENANT_CODE} ({TENANT_NAME}) → {tid[:8]}...")
    return tid


# ──────────────────────────────────────────────
# STEP 3 — Seed departments
# ──────────────────────────────────────────────
async def seed_departments(conn):
    print("\n── STEP 3: Seeding departments ──────────────────────────")
    depts = [
        (1, 'Operations',      'قسم التشغيل',              'OPS',  None),
        (2, 'Maintenance',     'قسم الصيانة',              'MNT',  1),
        (3, 'GIS & Survey',    'قسم نظم المعلومات الجغرافية','GIS', 1),
        (4, 'Finance',         'قسم المالية',              'FIN',  None),
        (5, 'HR',              'قسم الموارد البشرية',       'HR',   None),
        (6, 'Field Services',  'الخدمات الميدانية',         'FLD',  2),
    ]
    for did, name, name_ar, code, parent in depts:
        await conn.execute("""
            INSERT INTO workspace.departments (id, name, name_ar, code, parent_id, status)
            VALUES ($1, $2, $3, $4, $5, 'active')
            ON CONFLICT (id) DO UPDATE SET name=EXCLUDED.name
        """, did, name, name_ar, code, parent)
        print(f"  ✅ Department: {name_ar}")

    # reset sequence
    await conn.execute("SELECT setval(pg_get_serial_sequence('workspace.departments','id'), 10, true)")
    return {d[2]: d[0] for d in depts}


# ──────────────────────────────────────────────
# STEP 4 — Seed employees
# ──────────────────────────────────────────────
async def seed_employees(conn):
    print("\n── STEP 4: Seeding employees ────────────────────────────")
    employees = [
        # (id, name, role, department, salary, hire_date)
        (1,  'أحمد محمد الزهراني',   'مدير مشروع',          'قسم التشغيل',                    18000, '2019-03-01'),
        (2,  'فاطمة علي السالم',     'مهندسة نظم معلومات',   'قسم نظم المعلومات الجغرافية',    14000, '2020-06-15'),
        (3,  'خالد عبدالله النجدي',  'مشرف صيانة',          'قسم الصيانة',                    12000, '2018-09-01'),
        (4,  'نورة سعد المطيري',     'محاسبة مالية',         'قسم المالية',                    11000, '2021-01-10'),
        (5,  'عمر يوسف الغامدي',     'فني ميداني أول',       'الخدمات الميدانية',               8500, '2020-04-20'),
        (6,  'سارة إبراهيم الحربي',  'أخصائية موارد بشرية',  'قسم الموارد البشرية',             10000, '2021-07-01'),
        (7,  'محمد ناصر العتيبي',    'فني ميداني',           'الخدمات الميدانية',               7500, '2022-02-14'),
        (8,  'ريم عبدالعزيز القحطاني','مشغلة GIS',           'قسم نظم المعلومات الجغرافية',    10500, '2022-05-01'),
        (9,  'يوسف طلال الشمري',     'مهندس تشغيل',          'قسم التشغيل',                    13000, '2019-11-20'),
        (10, 'منى حسن العمري',       'فنية صيانة',           'قسم الصيانة',                     8000, '2023-01-15'),
        (11, 'بندر سليمان الدوسري',  'فني ميداني',           'الخدمات الميدانية',               7500, '2022-08-01'),
        (12, 'هند جابر الرشيدي',     'محللة مالية',          'قسم المالية',                    12500, '2020-03-10'),
        (13, 'تركي عبدالرحمن العجلان','مدير صيانة',          'قسم الصيانة',                    16000, '2017-06-01'),
        (14, 'ليلى محمد السبيعي',    'مهندسة ميدانية',       'الخدمات الميدانية',              11000, '2021-09-01'),
        (15, 'وليد حمد البقمي',      'فني أجهزة استشعار',    'قسم التشغيل',                     9000, '2022-11-01'),
    ]
    for emp in employees:
        eid, name, role, dept, salary, hdate = emp
        await conn.execute("""
            INSERT INTO workspace.employees (id, name, role, department, salary, hire_date)
            VALUES ($1, $2, $3, $4, $5, $6)
            ON CONFLICT (id) DO UPDATE SET name=EXCLUDED.name
        """, eid, name, role, dept, salary, date.fromisoformat(hdate))
        print(f"  ✅ {role:25s} → {name}")

    await conn.execute("SELECT setval(pg_get_serial_sequence('workspace.employees','id'), 20, true)")
    return {e[2]: e[0] for e in employees}


# ──────────────────────────────────────────────
# STEP 5 — Seed projects
# ──────────────────────────────────────────────
async def seed_projects(conn):
    print("\n── STEP 5: Seeding projects ─────────────────────────────")
    projects = [
        # (name, code, status, budget, lat, lon, desc)
        ('مشروع صيانة شبكة المياه الرئيسية',
         'WTR-001', 'active', 2_500_000,
         24.6877, 46.7219,
         'صيانة وتشغيل خط المياه الرئيسي ومحطات الضخ في المنطقة الشمالية'),
        ('مشروع تشغيل محطات الضخ',
         'PMP-002', 'active', 1_800_000,
         24.7100, 46.6750,
         'تشغيل ومراقبة 4 محطات ضخ رئيسية وأنظمة التحكم الآلي'),
        ('ممر تفتيش خط الأنابيب الجنوبي',
         'PIPE-003', 'active', 950_000,
         24.6200, 46.7800,
         'فحص وصيانة خط الأنابيب الرئيسي الجنوبي على امتداد 12 كم'),
        ('منطقة صيانة مرافق المدارس',
         'SCH-004', 'active', 750_000,
         24.7400, 46.7500,
         'صيانة دورية لمباني المدارس والمرافق التعليمية في القطاع الشرقي'),
        ('مشروع تطوير البنية التحتية الكهربائية',
         'ELEC-005', 'on_hold', 3_200_000,
         24.6600, 46.6900,
         'تحديث محطات التحويل الكهربائي وشبكات التوزيع'),
    ]
    pids = {}
    for proj in projects:
        name, code, status, budget, lat, lon, desc = proj
        pid = await conn.fetchval("""
            INSERT INTO workspace.projects
              (name, code, status, budget, start_date, end_date,
               description, organization, latitude, longitude,
               location_name, tenant_id)
            VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12)
            RETURNING id
        """,
            name, code, status, budget,
            date(2024, 1, 1), date(2026, 12, 31),
            desc,
            TENANT_NAME, lat, lon,
            f'موقع {name}',
            TENANT_ID_STR
        )
        pids[code] = pid
        print(f"  ✅ Project [{pid}] {name}")
    return pids


# ──────────────────────────────────────────────
# STEP 6 — Seed project sites
# ──────────────────────────────────────────────
async def seed_sites(conn, pids):
    print("\n── STEP 6: Seeding project sites ────────────────────────")
    sites = [
        (pids['WTR-001'], 'موقع المحطة الشمالية',     24.6950, 46.7100),
        (pids['WTR-001'], 'موقع خزان الرياض الغربي',  24.6750, 46.6800),
        (pids['PMP-002'], 'موقع محطة الضخ المركزية',  24.7150, 46.6720),
        (pids['PIPE-003'],'نقطة البداية — خط J12',    24.6250, 46.7750),
        (pids['SCH-004'], 'منطقة المدارس الشرقية',    24.7420, 46.7480),
        (pids['ELEC-005'],'محطة التحويل الرئيسية',    24.6620, 46.6870),
    ]
    site_ids = []
    for project_id, name, lat, lon in sites:
        sid = await conn.fetchval("""
            INSERT INTO workspace.project_sites
              (project_id, name, latitude, longitude, status)
            VALUES ($1,$2,$3,$4,'active')
            RETURNING id
        """, project_id, name, lat, lon)
        site_ids.append(sid)
        print(f"  ✅ Site [{sid}] {name}")
    return site_ids


# ──────────────────────────────────────────────
# STEP 7 — Seed layers
# ──────────────────────────────────────────────
async def seed_layers(conn, pids):
    print("\n── STEP 7: Seeding GIS layers ───────────────────────────")
    layers = [
        (LAYER_PUMP,   pids['PMP-002'],  'محطات الضخ',       'point',   '#0077CC', 'طبقة محطات الضخ الرئيسية والفرعية'),
        (LAYER_PIPE,   pids['PIPE-003'], 'خطوط الأنابيب',    'line',    '#FF6600', 'شبكة خطوط الأنابيب ومسارات الانتقال'),
        (LAYER_SCHOOL, pids['SCH-004'],  'المدارس',          'point',   '#009933', 'مواقع المدارس والمرافق التعليمية'),
        (LAYER_VALVE,  pids['WTR-001'],  'الصمامات والنقاط', 'point',   '#CC3300', 'صمامات التحكم ونقاط العزل في شبكة المياه'),
        (LAYER_DEPOT,  pids['WTR-001'],  'مستودعات الصيانة', 'polygon', '#996633', 'مناطق التخزين والمستودعات الميدانية'),
        (LAYER_SENSOR, pids['WTR-001'],  'أجهزة الاستشعار',  'point',   '#7700CC', 'شبكة أجهزة استشعار ضغط وتدفق المياه'),
    ]
    for lid, pid, name, ltype, color, desc in layers:
        await conn.execute("""
            INSERT INTO workspace.layers
              (id, project_id, name, layer_type, description,
               status, color, visible, created_by)
            VALUES ($1,$2,$3,$4,$5,'active',$6,true,'canonical_seed')
            ON CONFLICT (id) DO UPDATE SET name=EXCLUDED.name
        """, lid, pid, name, ltype, desc, color)
        print(f"  ✅ Layer [{str(lid)[:8]}] {name} ({ltype})")
    return layers


# ──────────────────────────────────────────────
# STEP 8 — Seed assets
# ──────────────────────────────────────────────
async def seed_assets(conn, pids):
    print("\n── STEP 8: Seeding assets ───────────────────────────────")
    tid = TENANT_ID_STR

    # Helper: ST_GeomFromText for points
    def pt(lon, lat): return f'SRID=4326;POINT({lon} {lat})'
    def line(coords): return f'SRID=4326;LINESTRING({", ".join(f"{lo} {la}" for lo,la in coords)})'

    assets = []
    # ── Pump stations (6) ──────────────────────────
    pump_data = [
        ('محطة الضخ الرئيسية — الشمال',   'PumpStation', 85, 24.7100, 46.6720, {'capacity_m3h': 2500, 'motor_kw': 450, 'status_detail': 'تعمل بكفاءة'}),
        ('محطة الضخ الثانوية — الغرب',    'PumpStation', 72, 24.7050, 46.6650, {'capacity_m3h': 1200, 'motor_kw': 220, 'status_detail': 'تحتاج صيانة دورية'}),
        ('محطة الضخ الرئيسية — المركز',   'PumpStation', 91, 24.7150, 46.6800, {'capacity_m3h': 3000, 'motor_kw': 560, 'status_detail': 'تعمل بكفاءة'}),
        ('محطة الضخ الاحتياطية — الشرق',  'PumpStation', 60, 24.7200, 46.6900, {'capacity_m3h': 800,  'motor_kw': 150, 'status_detail': 'تدهور في الأداء'}),
        ('محطة الرفع — منطقة J',          'PumpStation', 78, 24.7080, 46.7000, {'capacity_m3h': 1500, 'motor_kw': 280, 'status_detail': 'تعمل بشكل جيد'}),
        ('محطة التقوية — الجنوب الغربي',  'PumpStation', 55, 24.7020, 46.6600, {'capacity_m3h': 600,  'motor_kw': 110, 'status_detail': 'يحتاج استبدال مضخة'}),
    ]
    for name, atype, health, lat, lon, props in pump_data:
        assets.append(dict(
            project_id=str(pids['PMP-002']), layer_id=LAYER_PUMP,
            asset_type=atype, asset_name=name, health_score=health,
            status='operational' if health >= 70 else 'degraded',
            geometry=pt(lon, lat), properties=props, tenant_id=tid
        ))

    # ── Schools (5) ────────────────────────────────
    school_data = [
        ('مدرسة الأمل الابتدائية',    'School', 88, 24.7380, 46.7460, {'capacity_students': 600, 'floors': 2, 'Status': 'جيد'}),
        ('مدرسة النور المتوسطة',     'School', 75, 24.7420, 46.7500, {'capacity_students': 500, 'floors': 2, 'Status': 'يحتاج صيانة'}),
        ('مدرسة الفجر الثانوية',     'School', 92, 24.7450, 46.7530, {'capacity_students': 800, 'floors': 3, 'Status': 'ممتاز'}),
        ('مدرسة المستقبل الابتدائية','School', 65, 24.7350, 46.7420, {'capacity_students': 450, 'floors': 1, 'Status': 'يحتاج إصلاح عاجل'}),
        ('مركز التدريب المهني',       'School', 80, 24.7400, 46.7480, {'capacity_students': 300, 'floors': 2, 'Status': 'جيد'}),
    ]
    for name, atype, health, lat, lon, props in school_data:
        assets.append(dict(
            project_id=str(pids['SCH-004']), layer_id=LAYER_SCHOOL,
            asset_type=atype, asset_name=name, health_score=health,
            status='operational' if health >= 70 else 'degraded',
            geometry=pt(lon, lat), properties=props, tenant_id=tid
        ))

    # ── Valves / Water Network points (8) ──────────
    valve_data = [
        ('صمام العزل الرئيسي — V01',  'Valve', 95, 24.6900, 46.7150, {'diameter_mm': 400, 'type': 'gate', 'last_operated': '2025-12-01'}),
        ('صمام العزل الفرعي — V02',   'Valve', 88, 24.6920, 46.7200, {'diameter_mm': 200, 'type': 'butterfly', 'last_operated': '2025-11-15'}),
        ('صمام التحكم — V03',         'Valve', 70, 24.6880, 46.7100, {'diameter_mm': 300, 'type': 'gate', 'last_operated': '2025-09-01'}),
        ('صمام مانع الارتداد — V04',   'Valve', 82, 24.6860, 46.7080, {'diameter_mm': 250, 'type': 'check', 'last_operated': '2025-10-10'}),
        ('خزان توزيع — T01',          'Reservoir', 91, 24.6950, 46.7050, {'capacity_m3': 5000, 'material': 'concrete', 'level_pct': 78}),
        ('خزان احتياطي — T02',        'Reservoir', 77, 24.6930, 46.6980, {'capacity_m3': 3000, 'material': 'steel',    'level_pct': 55}),
        ('نقطة قياس ضغط — P01',       'Meter',     96, 24.6910, 46.7120, {'pressure_bar': 4.2, 'type': 'pressure_gauge'}),
        ('نقطة قياس تدفق — F01',      'Meter',     93, 24.6940, 46.7160, {'flow_rate_m3h': 180, 'type': 'flow_meter'}),
    ]
    for name, atype, health, lat, lon, props in valve_data:
        assets.append(dict(
            project_id=str(pids['WTR-001']), layer_id=LAYER_VALVE,
            asset_type=atype, asset_name=name, health_score=health,
            status='operational' if health >= 70 else 'degraded',
            geometry=pt(lon, lat), properties=props, tenant_id=tid
        ))

    # ── Sensors (6) ────────────────────────────────
    sensor_data = [
        ('مستشعر ضغط — S01', 'Sensor', 98, 24.6870, 46.7050, {'parameter': 'pressure', 'unit': 'bar', 'last_reading': 4.1}),
        ('مستشعر تدفق — S02', 'Sensor', 95, 24.6890, 46.7070, {'parameter': 'flow',     'unit': 'm3/h', 'last_reading': 175}),
        ('مستشعر جودة — S03', 'Sensor', 88, 24.6910, 46.7090, {'parameter': 'turbidity','unit': 'NTU',  'last_reading': 0.8}),
        ('مستشعر مستوى — S04','Sensor', 92, 24.6930, 46.7110, {'parameter': 'level',    'unit': 'm',    'last_reading': 3.8}),
        ('مستشعر تسرب — S05', 'Sensor', 71, 24.6950, 46.7130, {'parameter': 'leak',     'unit': 'binary','last_reading': 0}),
        ('مستشعر كيميائي — S06','Sensor',65, 24.6970, 46.7150, {'parameter': 'chlorine', 'unit': 'mg/L', 'last_reading': 0.4}),
    ]
    for name, atype, health, lat, lon, props in sensor_data:
        assets.append(dict(
            project_id=str(pids['WTR-001']), layer_id=LAYER_SENSOR,
            asset_type=atype, asset_name=name, health_score=health,
            status='operational' if health >= 70 else 'degraded',
            geometry=pt(lon, lat), properties=props, tenant_id=tid
        ))

    # ── Maintenance depots / polygons (3) ──────────
    depot_data = [
        ('مستودع المعدات الرئيسي',    'Depot', 90, 24.6800, 46.7000, {'area_m2': 2000, 'storage_type': 'equipment', 'staff_count': 8}),
        ('مستودع قطع الغيار — فرعي',  'Depot', 85, 24.6820, 46.7020, {'area_m2': 800,  'storage_type': 'spare_parts','staff_count': 4}),
        ('مخزن المواد الكيميائية',    'Depot', 78, 24.6840, 46.7040, {'area_m2': 400,  'storage_type': 'chemicals',  'staff_count': 2}),
    ]
    for name, atype, health, lat, lon, props in depot_data:
        assets.append(dict(
            project_id=str(pids['WTR-001']), layer_id=LAYER_DEPOT,
            asset_type=atype, asset_name=name, health_score=health,
            status='operational',
            geometry=pt(lon, lat), properties=props, tenant_id=tid
        ))

    # Insert all assets
    asset_ids = []
    for a in assets:
        aid = await conn.fetchval("""
            INSERT INTO workspace.assets
              (project_id, layer_id, asset_type, asset_name, health_score, status,
               geometry, properties, tenant_id, created_by, created_at)
            VALUES ($1, $2, $3, $4, $5, $6,
                    ST_GeomFromEWKT($7), $8::jsonb, $9, 'canonical_seed', NOW())
            RETURNING id::text
        """,
            a['project_id'], a['layer_id'], a['asset_type'],
            a['asset_name'], a['health_score'], a['status'],
            a['geometry'], json.dumps(a['properties']),
            a['tenant_id']
        )
        asset_ids.append((aid, a['asset_type'], a['asset_name']))
        print(f"  ✅ {a['asset_type']:15s} → {a['asset_name']}")

    return asset_ids


# ──────────────────────────────────────────────
# STEP 9 — Seed project memberships
# ──────────────────────────────────────────────
async def seed_memberships(conn, pids):
    print("\n── STEP 9: Seeding project memberships ─────────────────")
    memberships = [
        (pids['WTR-001'], 1,  'project_manager'),
        (pids['WTR-001'], 3,  'maintenance_supervisor'),
        (pids['WTR-001'], 5,  'field_technician'),
        (pids['WTR-001'], 7,  'field_technician'),
        (pids['WTR-001'], 15, 'sensor_technician'),
        (pids['PMP-002'], 9,  'operations_engineer'),
        (pids['PMP-002'], 3,  'maintenance_supervisor'),
        (pids['PMP-002'], 11, 'field_technician'),
        (pids['PIPE-003'],1,  'project_manager'),
        (pids['PIPE-003'],14, 'field_engineer'),
        (pids['SCH-004'], 1,  'project_manager'),
        (pids['SCH-004'], 13, 'maintenance_manager'),
        (pids['SCH-004'], 10, 'maintenance_technician'),
    ]
    for pid, eid, role in memberships:
        try:
            await conn.execute("""
                INSERT INTO workspace.project_memberships (project_id, employee_id, role)
                VALUES ($1, $2, $3) ON CONFLICT DO NOTHING
            """, pid, eid, role)
            print(f"  ✅ Project {pid} ← Employee {eid} ({role})")
        except Exception as e:
            print(f"  ⚠️  skip: {e}")


# ──────────────────────────────────────────────
# STEP 10 — Seed maintenance records + work orders
# ──────────────────────────────────────────────
async def seed_maintenance(conn, asset_ids):
    print("\n── STEP 10: Seeding maintenance records + work orders ───")

    # maintenance_records: asset_id is integer — use row order
    # asset_ids contains (uuid_str, type, name)
    # maintenance_records.asset_id = integer — use sequential id
    maint = [
        (1, 'preventive',  'completed', date(2025, 10, 1),  'صيانة دورية ربع سنوية للمضخة الرئيسية',    4500, 3),
        (1, 'corrective',  'completed', date(2025, 12, 15), 'استبدال حشية مضخة رئيسية',                1200, 5),
        (2, 'preventive',  'completed', date(2025, 11, 1),  'تنظيف فلاتر محطة الضخ الثانوية',           800, 7),
        (2, 'corrective',  'in_progress',date(2026, 3, 20), 'إصلاح تسرب في خط الشفط',                 2200, 5),
        (3, 'preventive',  'completed', date(2025, 9, 1),   'فحص وتشحيم محطة الضخ المركزية',            600, 10),
        (7, 'corrective',  'completed', date(2025, 8, 10),  'إصلاح تسرب في صمام العزل V01',             950, 5),
        (8, 'preventive',  'scheduled', date(2026, 4, 10),  'اختبار صمام مانع الارتداد V02',             350, 7),
        (12,'corrective',  'completed', date(2025, 7, 5),   'إصلاح سقف مدرسة الفجر الثانوية',          18000, 13),
        (13,'preventive',  'completed', date(2025, 10, 20), 'طلاء خارجي وصيانة مظهرية — مدرسة الأمل',   7500, 13),
        (14,'corrective',  'in_progress',date(2026, 3, 15), 'إصلاح نظام الصرف الصحي — مدرسة المستقبل', 12000, 14),
        (17,'preventive',  'completed', date(2025, 12, 1),  'معايرة مستشعر الضغط S01',                  300, 15),
        (18,'corrective',  'completed', date(2026, 1, 5),   'استبدال مستشعر التدفق S02',               1800, 15),
    ]
    mr_ids = []
    for (asset_seq, mtype, status, mdate, desc, cost, tech_id) in maint:
        try:
            mid = await conn.fetchval("""
                INSERT INTO workspace.maintenance_records
                  (asset_id, type, status, date, description, cost, technician_id)
                VALUES ($1,$2,$3,$4,$5,$6,$7)
                RETURNING id
            """, asset_seq, mtype, status, mdate, desc, cost, tech_id)
            mr_ids.append(mid)
            print(f"  ✅ Maintenance [{mid}] {mtype:12s} → {desc[:45]}")
        except Exception as e:
            print(f"  ⚠️  {e}")

    # Work orders
    wo_data = [
        ('WO-2026-001', 'pump-001', 'محطة الضخ الرئيسية — الشمال',
         'صيانة دورية شاملة لمحطة الضخ الرئيسية', 'صيانة وقائية', 'high',
         'open', date(2026, 4, 5), 8, 5500, 3, 'فريق الصيانة أ'),
        ('WO-2026-002', 'pump-002', 'محطة الضخ الثانوية — الغرب',
         'إصلاح تسرب حاد في خط الشفط', 'صيانة تصحيحية', 'critical',
         'in_progress', date(2026, 3, 28), 12, 8000, 5, 'فريق الطوارئ'),
        ('WO-2026-003', 'valve-001', 'صمام العزل الرئيسي — V01',
         'اختبار وتشغيل دوري لصمام العزل', 'فحص دوري', 'medium',
         'completed', date(2026, 3, 10), 3, 1200, 7, 'فريق الصمامات'),
        ('WO-2026-004', 'school-001', 'مدرسة المستقبل الابتدائية',
         'إصلاح عاجل لنظام الصرف الصحي', 'صيانة تصحيحية', 'high',
         'in_progress', date(2026, 3, 20), 16, 12000, 14, 'فريق الإصلاح ب'),
        ('WO-2026-005', 'sensor-001', 'مستشعر التسرب — S05',
         'استبدال مستشعر تسرب معطوب', 'استبدال', 'medium',
         'open', date(2026, 4, 8), 4, 2500, 15, 'فريق الأجهزة'),
        ('WO-2026-006', 'pump-006', 'محطة التقوية — الجنوب الغربي',
         'استبدال مضخة رئيسية متدهورة', 'استبدال', 'critical',
         'open', date(2026, 4, 2), 20, 45000, 3, 'فريق المضخات'),
        ('WO-2026-007', 'depot-001', 'مستودع المعدات الرئيسي',
         'جرد سنوي وتنظيم المستودع', 'إداري', 'low',
         'completed', date(2026, 2, 15), 8, 800, 11, 'فريق الجرد'),
    ]
    for wo in wo_data:
        wo_num, aid, aname, desc, wtype, priority, status, sdate, est_h, est_cost, assigned, team = wo
        try:
            await conn.execute("""
                INSERT INTO workspace.work_orders
                  (work_order_number, asset_id, asset_name, title, title_ar,
                   description, work_type, priority, status,
                   scheduled_date, estimated_hours, estimated_cost,
                   assigned_to, assigned_team, created_by, created_at)
                VALUES ($1,$2,$3,$4,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,'canonical_seed',NOW())
            """, wo_num, aid, aname, desc, desc, wtype, priority, status,
                 sdate, est_h, est_cost, assigned, team)
            print(f"  ✅ WO [{wo_num}] {priority:8s} → {desc[:45]}")
        except Exception as e:
            print(f"  ⚠️  {e}")

    return mr_ids


# ──────────────────────────────────────────────
# STEP 11 — Seed alerts & early warnings
# ──────────────────────────────────────────────
async def seed_alerts(conn, pids):
    print("\n── STEP 11: Seeding alerts / risk data ─────────────────")
    tid = TENANT_ID_STR

    # risk_alerts (asset_id = integer row sequence)
    risk_data = [
        (4,  'critical', 'محطة الضخ الثانوية تُظهر تدهوراً حاداً في الكفاءة — يُوصى بالإيقاف الفوري للصيانة',         date(2026, 3, 25), False),
        (6,  'high',     'محطة التقوية الجنوبية الغربية: المضخة الرئيسية تعمل بكفاءة 40%، تحتاج استبدالاً عاجلاً',     date(2026, 3, 20), False),
        (11, 'medium',   'مدرسة المستقبل: تدهور في حالة الصرف الصحي — مطلوب تدخل خلال 7 أيام',                         date(2026, 3, 18), False),
        (20, 'high',     'مستشعر الكلور S06: قراءة منخفضة 0.4 mg/L — أقل من الحد الأدنى المسموح به 0.5 mg/L',          date(2026, 3, 28), False),
        (19, 'medium',   'مستشعر التسرب S05 أبلغ عن إشارة غير طبيعية — يُنصح بالفحص الميداني',                        date(2026, 3, 22), False),
        (7,  'low',      'صمام التحكم V03: آخر تشغيل قبل 7 أشهر — مطلوب اختبار دوري',                                  date(2026, 3, 15), True),
        (1,  'low',      'محطة الضخ الرئيسية: موعد المعايرة السنوية اقترب — خلال 30 يوماً',                             date(2026, 3, 10), True),
    ]
    risk_ids = []
    for asset_seq, severity, desc, ddate, resolved in risk_data:
        try:
            rid = await conn.fetchval("""
                INSERT INTO workspace.risk_alerts
                  (asset_id, severity, description, detected_date, resolved)
                VALUES ($1,$2,$3,$4,$5)
                RETURNING id
            """, asset_seq, severity, desc, ddate, resolved)
            risk_ids.append(rid)
            print(f"  ✅ RiskAlert [{rid}] {severity:8s} → {desc[:50]}")
        except Exception as e:
            print(f"  ⚠️  {e}")

    # early_warning_events (tenant-aware, project-linked)
    ewe_data = [
        (str(pids['PMP-002']), 'pump-002', 'performance_degradation', 'critical',
         'تدهور في أداء محطة الضخ الثانوية',
         'الضخ انخفض من 1200 م³/ساعة إلى 680 م³/ساعة خلال أسبوعين. يُشتبه في انسداد جزئي في خط الشفط.'),
        (str(pids['PMP-002']), 'pump-006', 'asset_failure_imminent', 'critical',
         'خطر فشل محطة التقوية الجنوبية الغربية',
         'مستوى الاهتزاز تجاوز الحدود المقبولة. المضخة الرئيسية تعمل بكفاءة 40% فقط.'),
        (str(pids['WTR-001']), 'sensor-006', 'water_quality_alert', 'high',
         'تنبيه جودة المياه — مستوى الكلور منخفض',
         'مستشعر S06 يقيس 0.4 mg/L. الحد الأدنى الصحي 0.5 mg/L. مطلوب تدخل فوري.'),
        (str(pids['SCH-004']), 'school-004', 'maintenance_overdue', 'high',
         'صيانة متأخرة — مدرسة المستقبل الابتدائية',
         'مرت 18 شهراً دون صيانة للصرف الصحي. الوضع يزداد تدهوراً ويؤثر على الطلاب.'),
        (str(pids['WTR-001']), 'sensor-005', 'sensor_anomaly', 'medium',
         'شذوذ في مستشعر التسرب S05',
         'إشارة متقطعة غير متسقة مع بيانات الضغط المجاورة. يُشتبه في عطل جهاز الاستشعار.'),
    ]
    for proj_id, asset_aid, alert_type, severity, title, desc in ewe_data:
        try:
            await conn.execute("""
                INSERT INTO workspace.early_warning_events
                  (event_id, tenant_id, project_id, asset_id,
                   alert_type, severity, title, description,
                   source, grounded, resolved,
                   location, metadata, created_at)
                VALUES ($1,$2,$3,$4,$5,$6,$7,$8,
                        'canonical_seed', true, false,
                        '{}', '{}', NOW())
            """, uuid.uuid4(), tid, proj_id, asset_aid,
                 alert_type, severity, title, desc)
            print(f"  ✅ EWE [{severity:8s}] {title[:55]}")
        except Exception as e:
            print(f"  ⚠️  {e}")

    return risk_ids


# ──────────────────────────────────────────────
# STEP 12 — Validate end-to-end
# ──────────────────────────────────────────────
async def validate(conn, pids):
    print("\n── STEP 12: Validation ──────────────────────────────────")

    checks = [
        ('Tenants',            "SELECT COUNT(*) FROM public.tenants WHERE tenant_code='INFRA_OPS'"),
        ('Projects',           f"SELECT COUNT(*) FROM workspace.projects WHERE tenant_id='{TENANT_ID_STR}'"),
        ('Layers',             f"SELECT COUNT(*) FROM workspace.layers"),
        ('Assets total',       f"SELECT COUNT(*) FROM workspace.assets WHERE tenant_id='{TENANT_ID_STR}'"),
        ('Assets: PumpStation',f"SELECT COUNT(*) FROM workspace.assets WHERE asset_type='PumpStation' AND tenant_id='{TENANT_ID_STR}'"),
        ('Assets: School',     f"SELECT COUNT(*) FROM workspace.assets WHERE asset_type='School' AND tenant_id='{TENANT_ID_STR}'"),
        ('Assets: Sensor',     f"SELECT COUNT(*) FROM workspace.assets WHERE asset_type='Sensor' AND tenant_id='{TENANT_ID_STR}'"),
        ('Assets: Valve/Res',  f"SELECT COUNT(*) FROM workspace.assets WHERE asset_type IN ('Valve','Reservoir','Meter') AND tenant_id='{TENANT_ID_STR}'"),
        ('Assets: Depot',      f"SELECT COUNT(*) FROM workspace.assets WHERE asset_type='Depot' AND tenant_id='{TENANT_ID_STR}'"),
        ('Employees',          "SELECT COUNT(*) FROM workspace.employees"),
        ('Departments',        "SELECT COUNT(*) FROM workspace.departments"),
        ('Maintenance records',"SELECT COUNT(*) FROM workspace.maintenance_records"),
        ('Work orders',        "SELECT COUNT(*) FROM workspace.work_orders"),
        ('Risk alerts',        "SELECT COUNT(*) FROM workspace.risk_alerts"),
        ('EW events',          f"SELECT COUNT(*) FROM workspace.early_warning_events WHERE tenant_id='{TENANT_ID_STR}'"),
        ('Assets layer PUMP',  f"SELECT COUNT(*) FROM workspace.assets WHERE layer_id='{LAYER_PUMP}' AND tenant_id='{TENANT_ID_STR}'"),
        ('Assets layer SCHOOL',f"SELECT COUNT(*) FROM workspace.assets WHERE layer_id='{LAYER_SCHOOL}' AND tenant_id='{TENANT_ID_STR}'"),
    ]
    print(f"\n  {'Check':35s} Count")
    print(f"  {'-'*42}")
    for label, sql in checks:
        cnt = await conn.fetchval(sql)
        ok = '✅' if cnt and cnt > 0 else '❌'
        print(f"  {ok} {label:35s} {cnt}")


# ──────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────
async def main():
    print("═" * 60)
    print(" PHASE CANONICAL-RESET — Infrastructure Operations Co.")
    print("═" * 60)

    conn = await asyncpg.connect(**DB)

    try:
        await clean_data(conn)
        await seed_tenant(conn)
        dept_ids  = await seed_departments(conn)
        emp_ids   = await seed_employees(conn)
        pids      = await seed_projects(conn)
        site_ids  = await seed_sites(conn, pids)
        layers    = await seed_layers(conn, pids)
        asset_ids = await seed_assets(conn, pids)
        await seed_memberships(conn, pids)
        await seed_maintenance(conn, asset_ids)
        await seed_alerts(conn, pids)
        await validate(conn, pids)

        print("\n═" * 30)
        print(" ✅ CANONICAL SEED COMPLETE")
        print(f" Tenant  : {TENANT_CODE} — {TENANT_NAME}")
        print(f" Projects: {len(pids)}")
        print(f" Layers  : 6")
        print(f" Assets  : {len(asset_ids)}")
        print(f" Employees: 15")
        print("═" * 60)

    finally:
        await conn.close()


if __name__ == '__main__':
    asyncio.run(main())
