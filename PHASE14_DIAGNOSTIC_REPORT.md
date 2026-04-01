# تقرير التدقيق التشخيصي — المرحلة 14
# Phase 14 — Full Brain, Context, and Data Flow Diagnostic Report

**التاريخ / Date:** Phase 14 Diagnostic  
**الحالة / Status:** تشخيص فقط — لم يتم إجراء أي إصلاح / Diagnostic Only — No Fixes Applied  
**الطلب المختبر / Query Under Test:** `"اعطيني بيانات الطبقة"`

---

## ملخص تنفيذي | Executive Summary

> **المشكلة الجوهرية:** النظام يخزن البيانات بشكل صحيح ويعرضها على الخريطة بشكل صحيح، لكن ردود المساعد لا تعكس محتوى قاعدة البيانات الفعلي.
>
> **Root Issue:** The system stores and displays data correctly on the map, but assistant responses do not reflect actual database contents — the AI says "no data" while the map shows full data.

**السبب الجذري / Root Cause:** عدم تطابق معرّف المستأجر (Tenant ID Mismatch)  
الواجهة الأمامية ترسل `tenant_id='default'`، بينما جميع البيانات في قاعدة البيانات مخزنة تحت `tenant_id='demo_tenant'`.  
Frontend sends `tenant_id='default'`. All 132 DB assets are under `tenant_id='demo_tenant'`. SQL returns **0 rows**.

---

## 1. تتبع مسار الطلب الكامل | Full Request Flow Trace

### الطلب: `"اعطيني بيانات الطبقة"`

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  STEP 1: FRONTEND — RightPanel.tsx                                           │
│                                                                              │
│  المستخدم يكتب السؤال في لوحة AI                                            │
│  User types question in AI panel                                             │
│                                                                              │
│  Context built from Zustand stores:                                          │
│    project_id:           6                                                   │
│    layer_id:             <UUID from active layer>                            │
│    layer_name:           "الطريق"  (or active layer name)                    │
│    visible_layers:       [array of layer UUIDs]                              │
│    feature_count:        23                                                  │
│    selected_feature_id:  null                                                │
│    editing_state:        "idle"                                              │
│    map_bounds:           {north,south,east,west}                             │
│    module:               "gis"                                               │
│    page:                 "workspace"                                         │
│                                                                              │
│  POST → /api/ai/ask (Next.js proxy)                                          │
│                                                                              │
│  ✅ الواجهة تبني السياق بشكل صحيح                                            │
│  ✅ Frontend context assembly is correct at this stage                        │
└──────────────────────────────┬───────────────────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│  STEP 2: NEXT.JS PROXY — frontend/app/api/ai/ask/route.ts                   │
│                                                                              │
│  ❌ BUG HERE — PRIMARY ROOT CAUSE                                            │
│                                                                              │
│  Code:                                                                       │
│    const TENANT_ID = process.env.TENANT_ID || 'default'                      │
│                                                                              │
│  Environment variable TENANT_ID = <NOT SET>                                  │
│  Actual value used = 'default'                                               │
│                                                                              │
│  Headers sent to backend:                                                    │
│    X-Tenant-ID:  'default'          ← BUG: should be 'demo_tenant'          │
│    Content-Type: application/json                                            │
│    Accept-Language: 'ar'                                                     │
│                                                                              │
│  Body forwarded (correct):                                                   │
│    question, language, project_id, layer_id, layer_name,                    │
│    visible_layers, feature_count, selected_feature_id,                       │
│    editing_state, map_bounds, module, page                                   │
│                                                                              │
│  POST → http://localhost:7860/api/v1/ask                                     │
└──────────────────────────────┬───────────────────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│  STEP 3: BACKEND API ROUTER — routers/ai_assistant_api.py                   │
│                                                                              │
│  Receives request at POST /api/v1/ask                                        │
│  Extracts X-Tenant-ID header → tenant_id = 'default'                        │
│                                                                              │
│  Calls: normalize_from_ai_assistant_api()                                    │
│  Builds NormalizedBrainRequest:                                              │
│    .question     = "اعطيني بيانات الطبقة"                                   │
│    .language     = "ar"                                                      │
│    .context = {                                                              │
│        tenant_id:  'default',    ← propagates the bug                       │
│        project_id: 6,            ← correct                                  │
│        layer_id:   <UUID>,       ← correct but will be ignored              │
│        layer_name: "الطريق",     ← correct                                  │
│        ...                                                                   │
│    }                                                                         │
│                                                                              │
│  POSTs to: brain_gateway_internal.process_request()                          │
└──────────────────────────────┬───────────────────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│  STEP 4: BRAIN GATEWAY — brain_gateway_internal.py                          │
│                                                                              │
│  Receives NormalizedBrainRequest                                             │
│  Calls: ai_orchestrator.process(question, context, language)                │
│                                                                              │
│  context at this point:                                                      │
│    tenant_id  = 'default'    ← bug carried here                             │
│    layer_id   = <UUID>       ← correct but unused                           │
│    project_id = 6            ← correct                                       │
└──────────────────────────────┬───────────────────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│  STEP 5: ORCHESTRATOR — ai_orchestrator/ai_orchestrator.py                  │
│                                                                              │
│  Calls: intent_engine.detect("اعطيني بيانات الطبقة", context)              │
│                                                                              │
│  LIVE TEST RESULT:                                                           │
│    intent_type = "unknown"    ← no matching pattern                         │
│    confidence  = 0.3                                                         │
│    entities    = {"question": "اعطيني بيانات الطبقة"}                       │
│    tools       = ["llm_decide"]                                              │
│                                                                              │
│  ❌ No intent pattern matches "بيانات الطبقة"                                │
│  ❌ Falls to LLM to decide — routing is non-deterministic                    │
└──────────────────────────────┬───────────────────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│  STEP 6: EXECUTION ENGINE — ai_orchestrator/execution_engine.py             │
│                                                                              │
│  Tool selected: "llm_decide" (LLM chooses what to query)                    │
│  OR if LLM decides to query assets:                                          │
│                                                                              │
│  _query_assets() called with entities:                                       │
│    tenant_id  = 'default'    ← injected from context                        │
│    project_id = 6            ← injected from context                        │
│    layer_id   = NOT injected ← ❌ execution_engine never adds layer_id      │
│                                                                              │
│  SQL sent to smart_query_router:                                             │
│    WHERE deleted_at IS NULL                                                  │
│      AND project_id = $1      -- value: 6                                   │
│      AND tenant_id = $2       -- value: 'default'  ← BUG                   │
│                                                                              │
│  ──────────────────────────────────────────────                              │
│  LIVE DB RESULT:                                                             │
│    tenant_id='default'     → total: 0, points: 0, routes: 0                │
│    tenant_id='demo_tenant' → total: 132, points: 15, routes: 1              │
│  ──────────────────────────────────────────────                              │
└──────────────────────────────┬───────────────────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│  STEP 7: RESPONSE SYNTHESIZER — ai_orchestrator/response_synthesizer.py     │
│                                                                              │
│  Receives: {count: 0, total: 0, points: 0, routes: 0}                       │
│  grounded = True, rows_count = 0, data_present = False                      │
│                                                                              │
│  Calls: _synthesize_no_data() or _generate_with_llm(data=empty)             │
│  LLM prompt: "البيانات: count=0, total=0 — أجب بإيجاز"                     │
│                                                                              │
│  LLM output (technically correct given 0-row input):                        │
│    "لا توجد بيانات في النطاق الحالي"                                        │
│                                                                              │
│  source = "llm_no_data" | llm_used = True                                  │
│                                                                              │
│  ⚠️  LLM محق تقنياً — لكن المدخلات خاطئة بسبب مشكلة Tenant               │
│  ⚠️  LLM is technically correct — but inputs are wrong due to tenant bug    │
└──────────────────────────────┬───────────────────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│  STEP 8: RETURN TO FRONTEND                                                  │
│                                                                              │
│  Response JSON:                                                              │
│    answer:    "لا توجد بيانات في النطاق الحالي"                             │
│    source:    "llm_no_data"                                                  │
│    llm_used:  true                                                           │
│    grounded:  true                                                           │
│                                                                              │
│  User sees: "لا توجد بيانات"                                                │
│  Map shows: 23-132 features loaded and visible                               │
│                                                                              │
│  ❌ التناقض: الخريطة تُظهر البيانات، المساعد ينكر وجودها                    │
│  ❌ Contradiction: map shows data, assistant denies its existence            │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. قيم السياق في كل مرحلة | Context Values at Each Stage

| المرحلة / Stage | `tenant_id` | `project_id` | `layer_id` | `layer_name` |
|-----------------|-------------|--------------|------------|--------------|
| RightPanel.tsx (frontend) | لا يُرسل / not sent | 6 ✅ | `<UUID>` ✅ | "الطريق" ✅ |
| route.ts (proxy) | `'default'` ❌ | 6 ✅ | `<UUID>` ✅ | "الطريق" ✅ |
| ai_assistant_api normalize | `'default'` ❌ | 6 ✅ | `<UUID>` ✅ | "الطريق" ✅ |
| brain_gateway_internal | `'default'` ❌ | 6 ✅ | `<UUID>` ✅ | "الطريق" ✅ |
| orchestrator.process() | `'default'` ❌ | 6 ✅ | `<UUID>` مُتجاهل | "الطريق" مُتجاهل |
| execution_engine SQL entities | `'default'` ❌ | 6 ✅ | **غائب / absent** ❌ | **غائب / absent** ❌ |
| SQL WHERE clause | `tenant_id='default'` ❌ | `project_id=6` ✅ | **لا يوجد / none** ❌ | **لا يوجد / none** ❌ |

---

## 3. استعلامات SQL الفعلية | Actual SQL Executed

### استعلام الأصول (query_assets) — Smart Query Router

```sql
-- ما يُنفَّذ فعلياً / What actually executes:
SELECT 
    COUNT(*) as total,
    COUNT(*) FILTER (WHERE asset_type = 'ImportedPoint') as points,
    COUNT(*) FILTER (WHERE asset_type IN ('Route','MultiLineString','ImportedLine')) as routes
FROM workspace.assets
WHERE deleted_at IS NULL
  AND project_id = $1     -- value: 6
  AND tenant_id = $2      -- value: 'default'  ← ROOT BUG

-- النتيجة / Result: {total: 0, points: 0, routes: 0}

-- ما كان يجب أن يُنفَّذ / What should execute:
SELECT 
    COUNT(*) as total,
    COUNT(*) FILTER (WHERE asset_type = 'ImportedPoint') as points,
    COUNT(*) FILTER (WHERE asset_type IN ('Route','MultiLineString','ImportedLine')) as routes
FROM workspace.assets
WHERE deleted_at IS NULL
  AND project_id = $1     -- value: 6
  AND tenant_id = $2      -- value: 'demo_tenant'
  AND layer_id = $3       -- value: <active layer UUID>  ← CURRENTLY MISSING

-- النتيجة المتوقعة / Expected result: {total: 23, points: 23, routes: 0}
```

### استعلام طبقة محدد (layer-specific query) — غير موجود / Not implemented

```sql
-- لا يوجد handler لهذا الاستعلام حالياً / No handler exists for this query:
SELECT 
    a.*, 
    l.name as layer_name,
    l.description as layer_description
FROM workspace.assets a
JOIN workspace.layers l ON l.id = a.layer_id
WHERE a.deleted_at IS NULL
  AND a.layer_id = $1      -- <active layer UUID>
  AND a.tenant_id = $2     -- 'demo_tenant'

-- ملاحظة: workspace.layers لا يحتوي على عمود tenant_id
-- Note: workspace.layers has no tenant_id column
```

---

## 4. عدد الصفوف الحقيقي مقابل ما أُعيد | Real DB Row Count vs Returned

| الاستعلام / Query | قيمة `tenant_id` | الصفوف المُعادة / Rows Returned |
|-------------------|-----------------|--------------------------------|
| الفعلي من الواجهة / Actual from frontend | `'default'` | **0 صفوف / 0 rows** |
| مع التصحيح / With correct value | `'demo_tenant'` | **132 أصل / 132 assets** |
| مع فلتر الطبقة / With layer filter (top layer) | `'demo_tenant'` + `layer_id` | **23 أصل / 23 assets** |

**جدول توزيع البيانات الفعلية في قاعدة البيانات:**

| `layer_id` | عدد الأصول / Asset Count |
|-----------|--------------------------|
| `17a44d49-f88d-4dea-8570-a6c5da16a21e` | 23 |
| `cf57f1e9-7834-45ba-87fb-c45d87ece557` | 18 |
| `bf4a1a4d-9536-461e-8b6b-1aa41e9873ec` | 9  |
| `77cac8df-2d87-4ff1-8402-eb9688c6b184` | 8  |
| `35c949e6-453b-408e-94b8-64b78f4454d6` | 7  |

**الإجمالي / Total:** 132 أصل تحت `tenant_id='demo_tenant'`, **0 أصل** تحت `tenant_id='default'`

---

## 5. مكان حدوث عدم التطابق | Where the Mismatch Occurs

```
frontend/app/api/ai/ask/route.ts
Line: const TENANT_ID = process.env.TENANT_ID || 'default'

┌────────────────────────────────────────────────────────────┐
│  TENANT_ID env var = <NOT SET>                             │
│  Fallback value    = 'default'                             │
│  All DB data under = 'demo_tenant'                         │
│                                                            │
│  GAP: 'default' ≠ 'demo_tenant'                           │
│  RESULT: All SQL queries return 0 rows                     │
│  USER SEES: "لا توجد بيانات" for all queries              │
└────────────────────────────────────────────────────────────┘
```

---

## 6. الاكتشافات الكاملة | All Findings

---

### الاكتشاف الأول: عدم تطابق Tenant (السبب الجذري الأساسي)
### FINDING 1: Tenant Mismatch — PRIMARY ROOT CAUSE

**الخطورة / Severity: ❌ CRITICAL**

| المعلومة | القيمة |
|---------|--------|
| متغير البيئة `TENANT_ID` | **غير مُعيَّن / NOT SET** |
| القيمة الفعلية التي يرسلها الوكيل | `'default'` |
| `tenant_id` لجميع بيانات قاعدة البيانات | `'demo_tenant'` |
| الأصول تحت `'default'` | **0** |
| الأصول تحت `'demo_tenant'` | **132** |

**ملف المشكلة / Problem file:** `frontend/app/api/ai/ask/route.ts`  
**السطر / Line:** `const TENANT_ID = process.env.TENANT_ID || 'default'`

**الأثر الكامل / Full impact:**  
100% من الاستعلامات من الواجهة الأمامية تُعيد صفراً من السجلات. المساعد يُخبر المستخدم دائماً بـ "لا توجد بيانات" بغض النظر عن الطبقة أو المشروع أو نوع الأصول.  
100% of queries from the frontend return zero records. The assistant always tells the user "no data" regardless of layer, project, or asset type.

---

### الاكتشاف الثاني: `layer_id` لا يُستخدم أبداً في SQL
### FINDING 2: `layer_id` Never Used in SQL Queries

**الخطورة / Severity: ❌ HIGH**

`layer_id` يسافر عبر خمس طبقات:
> frontend → proxy → api_router → brain_gateway → orchestrator → execution_engine

لكنه **يختفي** عند بناء entities للاستعلام:

```python
# execution_engine.py — _query_assets()
tenant_id = parameters.get("tenant_id") or context.get("tenant_id")
if tenant_id:
    ent["tenant_id"] = str(tenant_id)   # ✅ يُضاف
# project_id أيضاً يُضاف
# layer_id — لا يوجد كود يضيفه ❌
```

`workspace.assets` يحتوي على عمود `layer_id` وفيه 94 سجل بقيم غير null.  
المستخدم يرى طبقة على الخريطة، لكن الاستعلام لا يُفلتر بها أبداً.

`layer_id` travels across five layers but disappears when query entities are built. `workspace.assets` has a `layer_id` column with 94 non-null values — but SQL never uses it.

---

### الاكتشاف الثالث: لا نمط نية لـ "بيانات الطبقة"
### FINDING 3: No Intent Pattern for "بيانات الطبقة"

**الخطورة / Severity: ❌ HIGH**

```
query: "اعطيني بيانات الطبقة"

[LIVE TEST RESULT]
  intent_type = "unknown"  ← لم يتعرف النظام على القصد
  confidence  = 0.3
  entities    = {"question": "اعطيني بيانات الطبقة"}
  tools       = ["llm_decide"]
```

لا يوجد نمط في `intent_engine.py` يتعرف على:  
- "بيانات الطبقة" — layer data  
- "أصول الطبقة" — layer assets  
- "محتوى الطبقة" — layer contents  
- "تفاصيل الطبقة" — layer details  

النظام يقع في حالة `unknown` ويعتمد على LLM لتقرير الأداة. هذا يجعل التوجيه غير حتمي.

No pattern in `intent_engine.py` recognizes layer-data queries. Falls to `unknown` → `llm_decide` → non-deterministic routing.

---

### الاكتشاف الرابع: جدول `workspace.layers` لا يحتوي على `tenant_id`
### FINDING 4: `workspace.layers` Missing `tenant_id` Column

**الخطورة / Severity: ⚠️ MEDIUM**

```sql
-- CONFIRMED by live schema query:
SELECT column_name FROM information_schema.columns 
WHERE table_schema='workspace' AND table_name='layers'

-- Result columns:
-- id, project_id, name, layer_type, description, status, created_by,
-- owner_name, department, color, visible, created_at, owner_email,
-- owner_phone, responsible_employee_id, responsible_role, department_id,
-- updated_at, parent_layer_id, managing_department_id, site_id,
-- deleted_at, deleted_by
--
-- ❌ tenant_id column does NOT exist
```

أي استعلام مستقبلي يحاول فلترة الطبقات بالمستأجر سيفشل بخطأ SQL.  
Any future query attempting to filter layers by tenant will fail with a SQL error.

---

### الاكتشاف الخامس: مصادر الردود (LLM مقابل Hardcoded)
### FINDING 5: Response Sources — LLM vs Hardcoded

**الخطورة / Severity: ℹ️ INFORMATIONAL**

| الرسالة / Message | المصدر / Source | النوع / Type |
|------------------|----------------|-------------|
| `"لا توجد بيانات في النطاق الحالي"` | `_synthesize_no_data()` → LLM | **LLM** (صحيح تقنياً على البيانات الفارغة) |
| `"يوجد 0 أصل في المشروع"` | LLM على نتيجة count=0 | **LLM** (صحيح على مدخلات خاطئة) |
| `"عذراً، واجه النظام مشكلة..."` | `_explain_error_with_llm()` | **LLM** |
| `"يبدو أن البيانات المطلوبة..."` | `_llm_tool_fallback()` | **LLM** |
| `"لا توجد بيانات متاحة مؤقتاً."` | `build_reuse_response()` fallback | **Hardcoded** (Phase 13F fallback) |
| `"TENANT_ID_REQUIRED: لا يمكن..."` | `smart_query_router` validation | **Hardcoded** (guard string) |

**الاستنتاج / Conclusion:**  
اللغة الطبيعية للردود تأتي من LLM في معظمها. المشكلة ليست في مصدر الرد، بل في **صحة البيانات المُدخلة للـ LLM**. LLM يستجيب بـ "لا بيانات" لأن البيانات المُرسلة إليه فعلاً count=0 — وهذا صحيح تقنياً، لكن البيانات فارغة بسبب خطأ Tenant.

Natural language responses are LLM-generated in most cases. The issue is not the response *source* but the *accuracy of data fed to the LLM*. LLM correctly says "no data" because it receives count=0 — which is accurate for `tenant_id='default'`, but factually wrong because the real tenant has 132 assets.

---

### الاكتشاف السادس: ربط الواجهة الأمامية (صحيح جزئياً)
### FINDING 6: Frontend Binding (Partially Correct)

**الخطورة / Severity: ✅ OK with caveats**

`RightPanel.tsx` يبني السياق بشكل صحيح من مخازن Zustand:

```typescript
// ✅ الحقول المُرسلة بشكل صحيح / Fields sent correctly:
project_id, layer_id, layer_name, visible_layers, feature_count,
selected_feature_id, selected_feature_type, editing_state, map_bounds,
module, page

// ❌ لا يُرسل tenant_id مباشرة / Does NOT send tenant_id directly
// الـ tenant_id يُضاف من proxy (route.ts) — وهو مصدر البق
// tenant_id is added by proxy (route.ts) — which is the bug source
```

الواجهة الأمامية تؤدي دورها بشكل صحيح. الخلل في الوكيل (proxy).  
Frontend performs its role correctly. The defect is in the proxy layer.

---

## 7. خريطة مسار البيانات الكاملة | Complete Data Flow Map

```
المستخدم / User
    │  "اعطيني بيانات الطبقة"
    │  [layer_id=<UUID>, project_id=6]
    ▼
RightPanel.tsx ──────────── context: {project_id:6, layer_id:<UUID>, layer_name:"الطريق"}
    │  POST /api/ai/ask
    ▼
route.ts (proxy) ─────────── TENANT_ID = process.env.TENANT_ID || 'default'
    │  X-Tenant-ID: 'default'    ← ❌ BUG INJECTED HERE
    │  POST /api/v1/ask
    ▼
ai_assistant_api.py ──────── normalize_from_ai_assistant_api()
    │  NormalizedBrainRequest{tenant_id:'default', layer_id:<UUID>}
    ▼
brain_gateway_internal.py ── orchestrator.process(question, context)
    ▼
intent_engine.detect() ───── "اعطيني بيانات الطبقة"
    │  intent="unknown", confidence=0.3, tools=["llm_decide"]   ← ❌ NO PATTERN
    ▼
execution_engine ─────────── entities={tenant_id:'default', project_id:6}
    │  layer_id NOT added to entities                            ← ❌ DROPPED
    ▼
smart_query_router ───────── SELECT COUNT(*) ... WHERE tenant_id='default'
    │  Result: {total:0, points:0, routes:0}                     ← ❌ 0 ROWS (BUG)
    ▼
response_synthesizer ─────── LLM receives count=0
    │  LLM: "لا توجد بيانات في النطاق الحالي"                   ← technically correct
    ▼
Frontend ─────────────────── displays "لا توجد بيانات"           ← ❌ WRONG FOR USER
Map ──────────────────────── displays 23 features on layer        ← ✅ CORRECT
```

---

## 8. ملخص الأسباب الجذرية | Root Cause Summary

| الترتيب | الموقع | المشكلة | الأثر |
|--------|--------|---------|-------|
| 1 ❌ **الأهم** | `frontend/app/api/ai/ask/route.ts` | `TENANT_ID` env var غير مُعيَّن → يُرسل `'default'` | **100% من الاستعلامات تُعيد 0 صفوف** |
| 2 ❌ | `ai_orchestrator/execution_engine.py` | `layer_id` لا يُضاف إلى SQL entities | استعلامات الطبقة لا تُفلتر بالطبقة |
| 3 ❌ | `ai_orchestrator/intent_engine.py` | لا نمط لـ "بيانات الطبقة" | يقع على `llm_decide` (غير حتمي) |
| 4 ⚠️ | `workspace.layers` (DB) | لا يوجد عمود `tenant_id` | يمنع أي استعلام مستقبلي مُؤطَّر بالمستأجر على الطبقات |
| 5 ℹ️ | `smart_query_router.py` | لا handler لاستعلامات الطبقة | لو صحّ التحديد، لا يوجد query handler لتفاصيل طبقة |

---

## 9. التوصيات للمرحلة التالية | Recommendations for Next Phase

> **تنبيه: هذا القسم للمعلومات فقط — هذا التقرير تشخيص لا إصلاح**  
> **Note: This section is informational only — this report is diagnostic, not a fix phase**

### الإصلاح الأول والأهم / Fix #1 (Critical)
**الملف:** `frontend/app/api/ai/ask/route.ts`  
**الإجراء:** تعيين `TENANT_ID='demo_tenant'` في بيئة Next.js أو قراءة tenant من الجلسة/token  
**الأثر المتوقع:** جميع الاستعلامات تُعيد البيانات الحقيقية (132 أصل)

### الإصلاح الثاني / Fix #2 (High)
**الملف:** `ai_orchestrator/execution_engine.py`  
**الإجراء:** إضافة `layer_id` من context إلى SQL entities في `_query_assets()`

### الإصلاح الثالث / Fix #3 (High)
**الملف:** `ai_orchestrator/intent_engine.py`  
**الإجراء:** إضافة أنماط عربية لـ "بيانات الطبقة"، "أصول الطبقة"، "محتوى الطبقة"

### الإصلاح الرابع / Fix #4 (Medium)
**قاعدة البيانات / DB:** `workspace.layers`  
**الإجراء:** `ALTER TABLE workspace.layers ADD COLUMN tenant_id VARCHAR(100)`

---

## 10. بيانات التحقق | Validation Data

```
تاريخ التشخيص / Diagnostic Date:    Phase 14
قاعدة البيانات / Database:           digital_employees @ 127.0.0.1:5433
المشغّل / Backend Port:              :7860
مجموع الأصول في DB / Total assets:   132
مستأجر البيانات / Data tenant:       demo_tenant
مستأجر الواجهة / Frontend tenant:    default (wrong)
نتيجة SQL الفعلية / Actual SQL:      0 rows
استعلام Intent التشخيصي / Test:      "اعطيني بيانات الطبقة" → unknown (0.3 confidence)
```

---

*تقرير تشخيصي — المرحلة 14 | Diagnostic Report — Phase 14*  
*لم يُجرَ أي تعديل على الكود خلال هذه المرحلة | No code changes were made during this phase*
