# 🎯 Phase 20: Unified Dashboard System - Quick Start

## نظام الداشبوردات الموحد: تنفيذ عملي

**التاريخ:** 27 فبراير 2026  
**الحالة:** ✅ جاهز للتنفيذ  

---

## 📦 الملفات المُنشأة

```
digital_employees/backend/
├── PHASE_20A-1_EXECUTIVE_DASHBOARD_DESIGN.md        # تصميم Executive (20A-1)
├── PHASE_20A-2_EXECUTIVE_KPI_LOGIC.md               # منطق KPIs (20A-2)
├── PHASE_20A-3_DAILY_EXECUTIVE_BRIEFING.md          # Daily Briefing (20A-3)
├── PHASE_20B_MINISTRY_OVERSIGHT_DASHBOARD.md        # تصميم Ministry (20B)
├── PHASE_20_IMPLEMENTATION_UNIFIED_DASHBOARDS.md    # تفاصيل التطبيق الكاملة
├── sql/
│   └── phase20_unified_dashboards.sql               # SQL جاهز للتنفيذ ✅
└── routers/
    └── dashboard_router_phase20.py                  # FastAPI Router ✅
```

---

## 🚀 التنفيذ السريع (5 خطوات)

### الخطوة 1: تنفيذ SQL Script

```bash
# في terminal
psql -U digital -d digital_employees -f digital_employees/backend/sql/phase20_unified_dashboards.sql
```

**ماذا يفعل؟**
- ✅ يضيف أعمدة جديدة لجدول `organizations` (hierarchy support)
- ✅ ينشئ جداول `admin_roles`, `service_continuity_log`, إلخ
- ✅ ينشئ Functions للـ KPIs (Operational, Financial, Risk)
- ✅ ينشئ 3 Materialized Views (health scores, rankings, budget)
- ✅ يجدول Refresh يومي الساعة 6 صباحاً

---

### الخطوة 2: إعداد التسلسل الهرمي (Hierarchy)

```sql
-- مثال: وزارة الشؤون البلدية تشرف على 3 بلديات

-- 1. إنشاء الوزارة (إذا لم تكن موجودة)
INSERT INTO organizations (name, entity_type, supervision_level, parent_org_id) 
VALUES ('Ministry of Municipal Affairs', 'ministry', 2, NULL);

-- 2. ربط البلديات بالوزارة
UPDATE organizations 
SET 
    entity_type = 'municipality',
    supervision_level = 1,
    parent_org_id = (SELECT id FROM organizations WHERE name = 'Ministry of Municipal Affairs')
WHERE name IN ('Municipality of Al-Khobar', 'Municipality of Dammam', 'Municipality of Qatif');
```

**التسلسل الهرمي:**
```
National (level 3)
    └── Ministry (level 2)
            ├── Municipality A (level 1)
            ├── Municipality B (level 1)
            └── Municipality C (level 1)
```

---

### الخطوة 3: إعداد الأدوار (Roles)

```sql
-- مثال: تعيين أدوار لـ 3 مستخدمين

-- 1. مدير تنفيذي (Executive) - بلدية الخبر
INSERT INTO admin_roles (user_id, org_id, role_type, can_edit_data, can_view_supervised)
VALUES (
    101,  -- user_id للمدير
    (SELECT id FROM organizations WHERE name = 'Municipality of Al-Khobar'),
    'executive',
    true,   -- can_edit_data
    false   -- can_view_supervised
);

-- 2. موظف وزارة (Ministry) - وزارة الشؤون البلدية
INSERT INTO admin_roles (user_id, org_id, role_type, can_edit_data, can_view_supervised)
VALUES (
    201,  -- user_id لموظف الوزارة
    (SELECT id FROM organizations WHERE name = 'Ministry of Municipal Affairs'),
    'ministry',
    false,  -- view only
    true    -- can view supervised entities
);

-- 3. مستوى وطني (National)
INSERT INTO admin_roles (user_id, org_id, role_type, can_edit_data, can_view_supervised)
VALUES (
    301,  -- user_id للمستوى الوطني
    1,  -- root organization
    'national',
    false,  -- view only
    true    -- can view all entities
);
```

---

### الخطوة 4: دمج FastAPI Router

```python
# في ملف main.py

from routers import dashboard_router_phase20

# أضف Router للـ app
app.include_router(dashboard_router_phase20.router)

print("✅ Dashboard Phase 20 routes registered:")
print("   - GET  /dashboards/executive/health")
print("   - GET  /dashboards/executive/briefing")
print("   - GET  /dashboards/ministry/overview")
print("   - GET  /dashboards/ministry/budget-comparison")
```

**ملاحظة هامة:** تأكد من تحديث functions في `dashboard_router_phase20.py`:
- `get_db_pool()` - حسب إعدادات قاعدة البيانات
- `get_current_user()` - حسب نظام المصادقة المستخدم

---

### الخطوة 5: تعبئة البيانات الأولية (Optional)

```sql
-- إضافة بيانات Service Continuity (لحساب Operational Health KPI)
INSERT INTO operations_core.service_continuity_log (org_id, service_type, total_hours, downtime_hours, log_date)
VALUES 
    (5, 'water_supply', 720, 2, CURRENT_DATE),      -- Municipality A: 99.7% uptime
    (5, 'electricity', 720, 5, CURRENT_DATE),        -- 99.3% uptime
    (5, 'waste_collection', 720, 10, CURRENT_DATE),  -- 98.6% uptime
    (6, 'water_supply', 720, 0, CURRENT_DATE),       -- Municipality B: 100% uptime
    (6, 'electricity', 720, 0, CURRENT_DATE);

-- إضافة Compliance Violations (لحساب Risk Exposure KPI)
INSERT INTO compliance_violations_log (org_id, severity, violation_type, violation_date, resolved)
VALUES 
    (5, 'major', 'Construction without permit', '2026-02-15', false),
    (5, 'minor', 'Late report submission', '2026-02-20', false),
    (7, 'critical', 'Environmental violation', '2026-02-10', false);

-- ملء جدول Asset Failures (optional)
INSERT INTO operations_core.asset_failure_log (asset_id, failure_date, downtime_hours, safety_incident)
SELECT 
    a.id,
    CURRENT_DATE - 5,
    8.5,
    false
FROM operations_core.assets a
WHERE a.org_id = 5 AND a.status = 'needs_repair'
LIMIT 3;
```

---

## 🧪 الاختبار

### اختبر الـ KPI Calculation مباشرة:

```sql
-- اختبر حساب Operational Health لبلدية الخبر (org_id = 5)
SELECT calculate_operational_health(5, CURRENT_DATE) as operational_health;

-- اختبر Financial Health
SELECT calculate_financial_health(5, CURRENT_DATE) as financial_health;

-- اختبر Risk Exposure
SELECT calculate_risk_exposure(5, CURRENT_DATE) as risk_exposure;

-- اختبر Overall Health (الثلاثة معاً)
SELECT * FROM calculate_overall_health(5, CURRENT_DATE);
```

### اختبر Materialized Views:

```sql
-- عرض صحة جميع المؤسسات
SELECT org_id, org_name, operational_health, financial_health, risk_exposure, overall_health, overall_status
FROM mv_organization_health_scores
ORDER BY overall_health DESC;

-- عرض التصنيفات داخل الوزارة
SELECT ministry_id, org_name, overall_rank, overall_health, intervention_level
FROM mv_ministry_comparative_rankings
WHERE ministry_id = 1
ORDER BY overall_rank;

-- مقارنة تنفيذ الميزانية
SELECT org_name, consumed_percent, time_elapsed_percent, deviation_percent, budget_status
FROM mv_budget_execution_comparison
ORDER BY ABS(deviation_percent) DESC;
```

### اختبر API Endpoints:

```bash
# Executive Dashboard
curl -X GET "http://localhost:8000/dashboards/executive/health" \
     -H "Authorization: Bearer YOUR_TOKEN"

# Ministry Dashboard
curl -X GET "http://localhost:8000/dashboards/ministry/overview" \
     -H "Authorization: Bearer YOUR_TOKEN"

# Budget Comparison
curl -X GET "http://localhost:8000/dashboards/ministry/budget-comparison" \
     -H "Authorization: Bearer YOUR_TOKEN"

# Check user scope (admin)
curl -X GET "http://localhost:8000/dashboards/admin/user-scope/101" \
     -H "Authorization: Bearer ADMIN_TOKEN"
```

---

## 📊 الاستخدام اليومي

### Refresh Schedule (Automatic)

```sql
-- تم جدولة Refresh تلقائي يومياً الساعة 6:00 صباحاً
-- الترتيب:
--   6:00 AM → mv_organization_health_scores
--   6:30 AM → mv_ministry_comparative_rankings
--   6:45 AM → mv_budget_execution_comparison

-- يمكنك التحقق من الجدولة:
SELECT * FROM cron.job WHERE jobname LIKE 'refresh%';
```

### Manual Refresh (عند الحاجة)

```sql
-- Refresh يدوي لجميع Views
SELECT refresh_all_dashboard_views();

-- أو Refresh فردي
REFRESH MATERIALIZED VIEW CONCURRENTLY mv_organization_health_scores;
```

### عبر API:

```bash
curl -X POST "http://localhost:8000/dashboards/admin/refresh-views" \
     -H "Authorization: Bearer ADMIN_TOKEN"
```

---

## 🔐 صلاحيات الوصول

| Role | View Own Org | View Supervised | Edit Data | Dashboard Type |
|------|-------------|-----------------|-----------|----------------|
| **Executive** | ✅ | ❌ | ✅ | Executive (operational detail) |
| **Ministry** | ✅ | ✅ | ❌ | Ministry (comparative rankings) |
| **National** | ✅ | ✅ (all) | ❌ | National (strategic aggregates) |

### التحقق من صلاحيات مستخدم:

```sql
-- ماذا يمكن للمستخدم 101 الوصول إليه؟
SELECT * FROM get_user_dashboard_scope(101);

-- النتيجة:
-- dashboard_type | org_ids | can_edit
-- executive      | {5}     | true
--
-- المعنى: مستخدم تنفيذي (executive) يمكنه الوصول لمؤسسة واحدة (org_id=5) والتعديل

-- ماذا عن المستخدم 201 (وزارة)؟
SELECT * FROM get_user_dashboard_scope(201);

-- النتيجة:
-- dashboard_type | org_ids      | can_edit
-- ministry       | {1,5,6,7}    | false
--
-- المعنى: موظف وزارة يمكنه رؤية 4 مؤسسات (الوزارة + 3 بلديات) بدون تعديل
```

---

## 🎨 التخصيص

### تخصيص العتبات (Thresholds)

```sql
-- في calculate_operational_health()
-- يمكنك تعديل:
--   - Asset criticality weights (critical=3, high=2, medium=1)
--   - SLA priority weights (emergency=5, urgent=3)
--   - Service weights (water=10, electricity=8)

-- في calculate_financial_health()
-- يمكنك تعديل:
--   - Budget deviation ranges (-15 to +5 = perfect)
--   - Reserve adequacy minimums (municipality=25%, oil_gas=50%)

-- في calculate_risk_exposure()
-- يمكنك تعديل:
--   - Alert tier points (Tier 1=10, Tier 2=5)
--   - Compliance severity points (critical=15, major=10)
```

### إضافة Entity Types جديدة:

```sql
-- مثال: إضافة "School District"
ALTER TABLE organizations 
    ADD CONSTRAINT entity_type_check 
    CHECK (entity_type IN ('municipality', 'ministry', 'water_authority', 
                           'oil_gas_company', 'regulator', 'school_district'));

-- تعديل Reserve Adequacy في calculate_financial_health():
-- WHEN 'school_district' THEN ba.total_budget * 0.15  -- 1.5 months
```

---

## 📈 مؤشرات الأداء

### مراقبة استعلامات Dashboard:

```sql
-- أكثر Endpoints استخداماً
SELECT 
    query,
    calls,
    mean_exec_time,
    total_exec_time
FROM pg_stat_statements
WHERE query LIKE '%mv_organization_health_scores%'
   OR query LIKE '%mv_ministry_comparative_rankings%'
ORDER BY calls DESC
LIMIT 10;

-- حجم Materialized Views
SELECT 
    schemaname,
    matviewname,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||matviewname)) as size
FROM pg_matviews
WHERE matviewname LIKE 'mv_%'
ORDER BY pg_total_relation_size(schemaname||'.'||matviewname) DESC;
```

---

## 🐛 استكشاف الأخطاء

### مشكلة: Materialized View فارغ

```sql
-- تحقق من وجود بيانات في organizations
SELECT COUNT(*) FROM organizations WHERE supervision_level = 1;

-- إذا كان الناتج 0، أضف بيانات:
UPDATE organizations SET supervision_level = 1 WHERE entity_type = 'municipality';

-- Refresh مرة أخرى
SELECT refresh_all_dashboard_views();
```

### مشكلة: KPI يعطي 0 أو NULL

```sql
-- تحقق من وجود بيانات في الجداول المصدر:

-- لـ Operational Health:
SELECT COUNT(*) FROM operations_core.assets WHERE org_id = 5;
SELECT COUNT(*) FROM operations_core.work_orders WHERE org_id = 5;
SELECT COUNT(*) FROM operations_core.service_continuity_log WHERE org_id = 5;

-- لـ Financial Health:
SELECT COUNT(*) FROM finance_core.budget_allocations WHERE org_id = 5;
SELECT COUNT(*) FROM finance_core.expenses WHERE org_id = 5;

-- لـ Risk Exposure:
SELECT COUNT(*) FROM intelligence_execution_log WHERE org_id = 5 AND resolved = false;
SELECT COUNT(*) FROM compliance_violations_log WHERE org_id = 5 AND resolved = false;
```

### مشكلة: User لا يمكنه الوصول للـ Dashboard

```sql
-- تحقق من وجود Role للمستخدم:
SELECT * FROM admin_roles WHERE user_id = 101;

-- إذا لم يكن موجوداً، أضفه:
INSERT INTO admin_roles (user_id, org_id, role_type, can_edit_data)
VALUES (101, 5, 'executive', true);

-- تحقق من Scope:
SELECT * FROM get_user_dashboard_scope(101);
```

---

## 📚 الوثائق الكاملة

- **[PHASE_20A-1](PHASE_20A-1_EXECUTIVE_DASHBOARD_DESIGN.md)** - تصميم Executive Dashboard
- **[PHASE_20A-2](PHASE_20A-2_EXECUTIVE_KPI_LOGIC.md)** - منطق حساب KPIs
- **[PHASE_20A-3](PHASE_20A-3_DAILY_EXECUTIVE_BRIEFING.md)** - Daily Briefing Template
- **[PHASE_20B](PHASE_20B_MINISTRY_OVERSIGHT_DASHBOARD.md)** - تصميم Ministry Dashboard
- **[Implementation Guide](PHASE_20_IMPLEMENTATION_UNIFIED_DASHBOARDS.md)** - دليل التطبيق الكامل

---

## ✅ Checklist

قبل الإطلاق، تحقق من:

- [ ] تنفيذ SQL script بنجاح (`phase20_unified_dashboards.sql`)
- [ ] إعداد التسلسل الهرمي (`parent_org_id`, `supervision_level`)
- [ ] إنشاء أدوار للمستخدمين (`admin_roles`)
- [ ] دمج FastAPI router في `main.py`
- [ ] تحديث `get_db_pool()` و `get_current_user()`
- [ ] تعبئة بيانات Service Continuity (optional)
- [ ] اختبار KPI calculations
- [ ] اختبار Materialized Views
- [ ] اختبار API endpoints
- [ ] جدولة Refresh يومي (pg_cron)
- [ ] مراجعة الصلاحيات (Role-based access)

---

## 🎉 الخلاصة

**النظام الآن:**
- ✅ موحّد: نفس البيانات، نفس الحسابات، أرقام متطابقة
- ✅ هرمي: Executive → Ministry → National
- ✅ آمن: Role-based access control
- ✅ فعّال: Materialized views (refresh مرة يومياً)
- ✅ مرن: يدعم أي عدد من المؤسسات والمستويات

**الاستخدام:**
- Executive: "ماذا أفعل اليوم؟" → تفاصيل عملياتية
- Ministry: "من يحتاج مساعدة؟" → مقارنات وتخصيص موارد
- National: "أين نسير؟" → اتجاهات استراتيجية

**تم بحمد الله** 🎯
