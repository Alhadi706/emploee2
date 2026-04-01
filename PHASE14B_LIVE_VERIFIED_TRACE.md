# تقرير التتبع المباشر الموثق — المرحلة 14B
# Phase 14B — Live Verified Request Trace Report

**التاريخ / Date:** Phase 14B  
**الحالة / Status:** تشخيص موثق بأدلة حية — لا إصلاحات / Live-Verified Diagnostic — No Fixes  
**الطلب / Query:** `"اعطيني بيانات الطبقة"`  
**المنهجية / Method:** HTTP curl مباشر + Python introspection مباشر على كود الإنتاج الحي / Direct HTTP curl + live Python introspection on production code

---

## أ. المُرسِل الفعلي للطلب | A. Actual Live Frontend Caller

**المُرسِل الصحيح / Correct Caller:**  
`frontend/app/dashboard/gis-sovereignty/engineering-workspace/components/RightPanel.tsx`

**دليل الإثبات / Proof:**

هناك **مُرسِلان مختلفان** (لا واحد):

| المُرسِل / Caller | الملف / File | يرسل GIS context؟ | يُستخدم في؟ |
|------------------|-------------|-------------------|------------|
| **RightPanel.tsx** (GIS Workspace) | `engineering-workspace/components/RightPanel.tsx` | ✅ نعم — يرسل layer_id, project_id, layer_name, visible_layers, feature_count... | صفحة خريطة GIS المهندس |
| **ai-assistant/page.tsx** (General) | `app/dashboard/ai-assistant/page.tsx` | ❌ لا — يرسل فقط question + contextMode string | لوحة المساعد العامة |

**قاعدة التمييز / Distinction rule:**
```
سؤال "اعطيني بيانات الطبقة" في سياق GIS  → RightPanel.tsx
نفس السؤال في لوحة المساعد العامة       → ai-assistant/page.tsx (بدون layer_id)
```

**كلاهما يمران عبر نفس الـ proxy:**  
`frontend/app/api/ai/ask/route.ts` → `http://localhost:7860/api/v1/ask`

---

## ب. الحمولة الدقيقة المُرسلة | B. Exact Request Payload

### من RightPanel.tsx (GIS workspace):

```json
// RightPanel builds this and sends to /api/ai/ask:
{
  "question": "اعطيني بيانات الطبقة",
  "user_id": "gis_user",
  "module": "engineering-workspace",
  "page": "gis-sovereignty/engineering-workspace",
  "project_id": "6",
  "project_name": "صيانة محطات الضخ",
  "layer_id": "17a44d49-f88d-4dea-8570-a6c5da16a21e",
  "layer_name": "الطريق",
  "visible_layers": ["17a44d49-f88d-4dea-8570-a6c5da16a21e"],
  "feature_count": 23,
  "editing_state": "idle",
  "map_bounds": { "north": 33.1, "south": 32.9, "east": 13.3, "west": 13.1 }
}
```

**ملاحظة مهمة / Important note:**  
RightPanel لا يُرسل `tenant_id`. يُضاف `tenant_id` لاحقاً من proxy (route.ts).  
RightPanel does NOT send `tenant_id`. It is added by the proxy (route.ts).

### من ai-assistant/page.tsx (general panel):

```json
// aiAPI.ask() sends only:
{
  "question": "اعطيني بيانات الطبقة",
  "user_id": "web_user",
  "employee_type": "generic",
  "context": "{\"mode\":\"generic\"}"
  // ← NO layer_id, NO project_id, NO GIS context
}
```

---

## ج. الترويسات الدقيقة | C. Exact Headers

### ما يرسله Route.ts (proxy) إلى الـ backend:

```
// Code from frontend/app/api/ai/ask/route.ts:
const TENANT_ID = process.env.TENANT_ID || 'default'
const userId = body.user_id || 'anonymous'

// Headers sent to http://localhost:7860/api/v1/ask:
Content-Type:  application/json
X-Tenant-ID:   'default'         ← process.env.TENANT_ID not set → fallback
X-User-ID:     'gis_user'

// NOTE: 'Accept-Language: ar' header is NOT sent by route.ts
// NOTE: aiAPI.ask() from lib/aiAPI.ts sends ZERO custom headers
//       (only Content-Type: application/json — no X-Tenant-ID at all)
```

**تأكيد مباشر / Direct confirmation:**
```bash
$ echo $TENANT_ID   # → (empty output)
# Environment variable TENANT_ID is NOT SET on this system
```

---

## د. الطلب المُطبَّع الدقيق | D. Exact Normalized Request

**[دليل حي — Python مباشر على كود الإنتاج / Live evidence — Python on production code]**

```python
# normalize_from_ai_assistant_api(request_data) returns NormalizedBrainRequest:

norm.question         = 'اعطيني بيانات الطبقة'
norm.tenant_id        = 'default'     ← raw header value propagated
norm.channel          = 'gis'         ← inferred from module
norm.role             = 'unknown'

norm.context = {
    "tenant_id":        "default",      # ← BUG injected here
    "project_id":       "6",            # ✅ correct
    "project_name":     "صيانة محطات الضخ",  # ✅ correct
    "site_id":          null,
    "layer_id":         "17a44d49-f88d-4dea-8570-a6c5da16a21e",  # ✅ correct but unused
    "layer_name":       "الطريق",       # ✅ correct but unused
    "active_layer":     "الطريق",       # ✅ correct but unused
    "module":           "engineering-workspace",
    "page":             "gis-sovereignty/engineering-workspace",
    "map_bounds":       {"north": 33.1, "south": 32.9, "east": 13.3, "west": 13.1},
    "location":         null,
    "selected_feature_id": null,
    "selected_feature_type": null,
    "editing_state":    "idle",
    "visible_layers":   ["17a44d49-f88d-4dea-8570-a6c5da16a21e"],
    "feature_count":    23,
    "last_user_actions": [],
    "conversation_history": null,
    "session_id":       "sess_a9dde17f8fa4",
    "question":         "اعطيني بيانات الطبقة",
    "workspace_context": "المشروع الحالي: صيانة محطات الضخ\nالطبقة النشطة: الطريق\nعدد العناصر المرئية: 23..."
}
```

---

## هـ. ما يحدث في الـ Middleware قبل الوصول إلى البرين | E. Middleware Intercept

**[اكتشاف جديد غير موجود في تقرير 14 / NEW FINDING not in Phase 14 report]**

```
tenant_middleware.py — TenantIsolationMiddleware.dispatch()

REQUEST PATH: /api/v1/ask
IS EXEMPT?    path.startswith('/ask')     → False
              path.startswith('/api/ai')  → False
              path.startswith('/api/v1/ask') → NOT IN exempt list
→ RESULT: NOT EXEMPT → tenant validation REQUIRED

VALIDATION:
  header X-Tenant-ID = 'default'
  _is_uuid('default') → False (not UUID format)
  SQL: SELECT ... FROM tenants WHERE tenant_code = 'DEFAULT' AND status != 'deleted'
  RESULT: 0 rows ← 'DEFAULT' does not exist in tenants.tenant_code

→ Returns HTTP 404 BEFORE REQUEST REACHES BRAIN GATEWAY:
{
    "error": "tenant_not_found",
    "message": "Tenant 'default' not found in system.",
    "details": "Please verify tenant code or ID."
}
```

**جدول المستأجرين الموجودون فعلاً / Actual valid tenants in DB:**

| `tenant_code` | `tenant_name` | Status |
|---------------|---------------|--------|
| `DEMO_TENANT` | Demo Organization | active |
| `MAIN` | Main Organization | active |
| `TRIPOLI` | بلدية طرابلس | active |

`'DEFAULT'` غير موجود في أي منها.  
`'DEFAULT'` does not exist in any of them.

---

## و. النتيجة الدقيقة للطلب الحقيقي | F. Exact Request Result (Production Reality)

### المسار الفعلي — Trace A (الإنتاج الحالي / Current Production):

```
Step 1: RightPanel.tsx
        sends → POST /api/ai/ask
        body: { question, project_id, layer_id, layer_name, ... }   ✅

Step 2: route.ts (proxy)
        adds → X-Tenant-ID: 'default'                                ❌ BUG
        sends → POST http://localhost:7860/api/v1/ask

Step 3: TenantIsolationMiddleware
        extracts X-Tenant-ID = 'default'
        query: WHERE tenant_code = 'DEFAULT' → 0 rows
        → RETURNS HTTP 404 (immediately, no further processing)       ❌ FATAL

Step 4: route.ts (proxy) receives 404
        response.ok = false
        → returns { error: '...', status: 404, backend_url: '...' }  ❌

Step 5: RightPanel.tsx — catch block triggered
        throw new Error(`Backend error: 404`)
        → addMessage({ sender: 'ai', text: 'عذراً، حدث خطأ في الاتصال بالنظام. تحقق من اتصال الشبكة أو حالة الخادم.' })
                                                                      ❌ HARDCODED

Step 6: User sees: "عذراً، حدث خطأ في الاتصال بالنظام."
        (Not an LLM response — a hardcoded catch block message)
```

**[دليل حي مباشر / Live direct proof]:**
```bash
# Sent with X-Tenant-ID: default (production scenario):
$ curl -X POST http://localhost:7860/api/v1/ask \
    -H "X-Tenant-ID: default" \
    -d '{"question":"اعطيني بيانات الطبقة", "project_id":"6", "layer_id":"17a44d49-..."}'

RESPONSE: {
    "error": "tenant_not_found",
    "message": "Tenant 'default' not found in system.",
    "details": "Please verify tenant code or ID."
}
HTTP STATUS: 404
```

---

## ز. الـ SQL المُنفَّث الفعلي | G. Actual SQL Executed

### في مسار الإنتاج الحالي (tenant=default):

```
NO SQL IS EXECUTED.

The request is rejected by TenantIsolationMiddleware at HTTP layer before
reaching brain_gateway_internal, before reaching the orchestrator,
before reaching smart_query_router, before any SQL query runs.
```

### لو تم إصلاح مشكلة الـ Tenant (لأغراض المقارنة / for comparison):

**[دليل حي — Trace B: tenant=demo_tenant / Live proof]**

```bash
# With correct tenant code:
$ curl -X POST http://localhost:7860/api/v1/ask \
    -H "X-Tenant-ID: demo_tenant" \
    -d '{"question":"اعطيني بيانات الطبقة", "project_id":"6", "layer_id":"17a44d..."}'

RESPONSE:
{
    "response": "لا توجد بيانات متاحة في الوقت الحالي.",
    "metadata": {
        "intent":    "unknown",
        "grounded":  false,
        "source":    "llm_only"
    }
}
```

**لماذا still no data حتى مع demo_tenant؟**  
Because the intent engine (live test) returns:
```python
intent_type  = 'unknown'   # no pattern matches "بيانات الطبقة"
confidence   = 0.3
entities     = {"question": "اعطيني بيانات الطبقة"}  # no structured extraction
tools        = ['llm_decide']
```

Task plan:
```
ExecutionPlan(strategy=SINGLE,
  steps=[TaskStep(tool_name='llm_decide',
    parameters={'question': 'اعطيني بيانات الطبقة'},
    output_key='llm_decision')])
```

→ `llm_decide` calls LLM directly for routing — **LLM decides to answer conversationally, does NOT issue a SQL query**.  
→ `grounded=false` → no DB rows × no SQL → LLM generates: "لا توجد بيانات متاحة في الوقت الحالي."

**حتى لو عمل الـ intent بشكل صحيح:**  
SQL التي تُنفَّذ للمشروع 6 مع demo_tenant:
```sql
SELECT COUNT(*) as total,
       COUNT(*) FILTER (WHERE asset_type='ImportedPoint') as points
FROM workspace.assets
WHERE deleted_at IS NULL
  AND tenant_id = 'demo_tenant'
  AND project_id = '6'
-- Result: {total: 43, points: 1}  ← 43 REAL ASSETS EXIST!

-- Layer-specific query (if layer_id was in SQL):
SELECT COUNT(*) FROM workspace.assets
WHERE deleted_at IS NULL
  AND tenant_id = 'demo_tenant'
  AND layer_id = '17a44d49-f88d-4dea-8570-a6c5da16a21e'
-- Result: {total: 23}  ← 23 REAL ASSETS ON THIS LAYER!
```

---

## ح. تصنيف مصادر الردود | H. Response Source Classification

| المسار / Path | الرد الذي يراه المستخدم / User sees | المصدر / Source | نوعه / Type |
|--------------|--------------------------------------|----------------|-------------|
| **Trace A** — tenant=`default` (الإنتاج الحالي) | "عذراً، حدث خطأ في الاتصال بالنظام. تحقق من اتصال الشبكة أو حالة الخادم." | RightPanel.tsx catch block (line ~113) | **Hardcoded** — لا علاقة للـ LLM بهذا |
| **Trace B** — tenant=`demo_tenant`, intent=unknown | "لا توجد بيانات متاحة في الوقت الحالي." | `llm_decide` → LLM (ungrounded) | **LLM** (conversational, no DB) |
| **Trace C** — tenant=`demo_tenant`, intent=query_assets (if fixed) | "يوجد في المشروع 43 أصلاً..." | smart_query_router → LLM synthesis | **LLM + DB** (grounded) |
| **Trace D** — No X-Tenant-ID header | `{"error":"missing_tenant","message":"..."}` | tenant_middleware guard | **Hardcoded** — HTTP middleware |

---

## ط. السبب الجذري المُثبَت | I. Proven Root Cause

التحليل يكشف **عن بُعدَيْن مستقلَّيْن** — كلاهما يمنع الرد الصحيح:

---

### البُعد الأول: رفض الطلب في الـ Middleware (100% من حالات الإنتاج)
### Dimension 1: Request Rejected at Middleware (100% of production requests)

```
CAUSE:    route.ts → TENANT_ID = process.env.TENANT_ID || 'default'
                   → 'default' not in tenants.tenant_code
EFFECT:   HTTP 404 at TenantIsolationMiddleware
RESULT:   Request never reaches brain — SQL never runs
USER:     Sees hardcoded: "عذراً، حدث خطأ في الاتصال بالنظام..."
SEVERITY: CRITICAL — 100% failure rate from production frontend
```

**ما يحدث إذا تم إصلاح الـ tenant فقط:** → الطلب يصل للبرين، لكن لا يزال يفشل (البُعد الثاني).

---

### البُعد الثاني: عدم التعرف على النية (حتى مع tenant صحيح)
### Dimension 2: Intent Not Recognized (even with correct tenant)

```
CAUSE:    intent_engine has NO pattern for "بيانات الطبقة"
EFFECT:   intent_type = 'unknown' (0.3 confidence)
          task_plan   → llm_decide (no DB tool)
RESULT:   LLM generates ungrounded response, no SQL runs
USER:     Sees: "لا توجد بيانات متاحة في الوقت الحالي." (LLM-generated)
SEVERITY: HIGH — even with correct tenant, query gets no DB data
```

---

### البُعد الثالث: layer_id لا يُستخدم في SQL (حتى لو تم إصلاح 1+2)
### Dimension 3: layer_id Dropped from SQL (even if 1+2 fixed)

```
CAUSE:    execution_engine._query_assets() injects tenant_id + project_id
          but NEVER adds layer_id to SQL entities
EFFECT:   Layer-specific query returns all project assets (not layer-filtered)
RESULT:   User asks about "الطبقة" → gets project-wide count, not layer count
          Example: project=6 has 43 assets; layer has 23, but SQL returns 43
SEVERITY: HIGH — wrong granularity even when data is returned
```

---

## ي. هل تقرير 14 صحيح؟ | J. Was Phase 14 Report Correct?

| النقطة | حالة تقرير 14 | الحقيقة المُثبَتة |
|--------|--------------|------------------|
| السبب الجذري = Tenant Mismatch | ✅ **صحيح** | `demo_tenant` ≠ `default` — confirmed |
| ملف المشكلة = `route.ts` | ✅ **صحيح** | `TENANT_ID = process.env.TENANT_ID \|\| 'default'` confirmed |
| آلية الفشل: "SQL تُعيد 0 صفوف" | ❌ **خطأ** | الفشل يحدث في **Middleware** قبل أي SQL. لا يوجد SQL على الإطلاق |
| مصدر الرد عند tenant=default: "LLM يقول لا بيانات" | ❌ **خطأ** | الرد hardcoded في RightPanel.tsx catch block. LLM لا يُستدعى أبداً |
| الاكتشاف 2: layer_id غير مُستخدم | ✅ **صحيح** | confirmed — لا يُضاف لـ SQL entities |
| الاكتشاف 3: لا نمط للـ intent | ✅ **صحيح** | intent=unknown, confidence=0.3 — confirmed live |
| الاكتشاف 4: workspace.layers بلا tenant_id | ✅ **صحيح** | confirmed by schema query |
| المُرسِل: RightPanel.tsx | ✅ **صحيح** | confirmed — for GIS workspace queries |
| عدد المُرسِلين: واحد | ⚠️ **جزئياً خاطئ** | هناك مُرسِلان مستقلان — RightPanel + ai-assistant/page |

**الحكم الإجمالي / Overall verdict:**  
✅ تقرير 14 **صحيح جزئياً** — أصاب في تشخيص الأسباب الجذرية، لكن أخطأ في وصف آلية الفشل الفعلية (توقف عن SQL بدلاً من Middleware).

---

## مسار البيانات الكامل الموثق | Complete Verified Data Flow

```
المستخدم / User
  │  "اعطيني بيانات الطبقة"
  │  [in GIS engineering workspace]
  ▼
RightPanel.tsx
  │  POST /api/ai/ask
  │  body = {question, project_id:6, layer_id:"17a44d49-...", layer_name:"الطريق", ...}
  │  headers = {Content-Type: application/json}   (no tenant header)
  ▼
route.ts (Next.js proxy)
  │  TENANT_ID = process.env.TENANT_ID || 'default'  → 'default'
  │  POST http://localhost:7860/api/v1/ask
  │  X-Tenant-ID: 'default'    ← ❌ BUG
  │  X-User-ID:  'gis_user'
  ▼
TenantIsolationMiddleware (tenant_middleware.py)
  │  path = /api/v1/ask → NOT EXEMPT
  │  extract X-Tenant-ID = 'default'
  │  _is_uuid('default') = False
  │  SQL: WHERE tenant_code = 'DEFAULT' → 0 rows
  │  → HTTP 404 ← ❌ FATAL STOP HERE
  X  Request terminated. Brain never reached. SQL never runs.
  ▼
route.ts receives 404
  │  response.ok = false
  │  returns: {error: 'Tenant \'default\' not found in system.', status: 404}
  ▼
RightPanel.tsx — fetch('/api/ai/ask') throws
  │  catch (err) { addMessage({sender:'ai', text:'عذراً، حدث خطأ...'}) }
  ▼
User sees: "عذراً، حدث خطأ في الاتصال بالنظام. تحقق من اتصال الشبكة أو حالة الخادم."
  ← HARDCODED STRING — NOT LLM — NOT FROM DATABASE

Map shows: 23 features loaded and visible on "الطريق" layer  ← CORRECT (separate flow)
```

---

## ملخص مرجعي سريع | Quick Reference Summary

```
┌─────────────────────────────────────────────────────────────────┐
│  A. Frontend Caller:  RightPanel.tsx (GIS workspace)            │
│                       ai-assistant/page.tsx (general — no GIS)  │
├─────────────────────────────────────────────────────────────────┤
│  B. Payload:          ✅ correct — includes layer_id, project_id │
├─────────────────────────────────────────────────────────────────┤
│  C. Fatal Header:     X-Tenant-ID: 'default'  (bug in proxy)    │
│                       Should be 'demo_tenant' or tenant code     │
├─────────────────────────────────────────────────────────────────┤
│  D. Normalized req:   tenant_id='default' propagated to context  │
├─────────────────────────────────────────────────────────────────┤
│  E. SQL executed:     NONE — middleware rejects at HTTP layer     │
│                       (with demo_tenant: NONE — llm_decide only) │
├─────────────────────────────────────────────────────────────────┤
│  F. DB row count:     Not queried — middleware stops it first     │
│                       (demo_tenant+correct intent → 43 assets)   │
├─────────────────────────────────────────────────────────────────┤
│  G. Response source:  HARDCODED (RightPanel catch block)         │
│                       NOT LLM. NOT engine. NOT DB.               │
├─────────────────────────────────────────────────────────────────┤
│  H. Root causes:                                                 │
│     1. CRITICAL: TENANT_ID env not set → 'default' → 404        │
│     2. HIGH:     Intent "بيانات الطبقة" → unknown → llm_decide   │
│     3. HIGH:     layer_id dropped from SQL entities              │
├─────────────────────────────────────────────────────────────────┤
│  I. Phase 14 report:  PARTIALLY CORRECT                          │
│     ✅ Root causes identified                                     │
│     ❌ Wrong mechanism: said "SQL returns 0" — actually "404 MW" │
│     ❌ Wrong response: said "LLM says no data" — actually hardcoded│
└─────────────────────────────────────────────────────────────────┘
```

---

## بيانات الإثبات الحية | Live Evidence Record

```
الوقت / Timestamp:         Phase 14B
Backend:                   http://localhost:7860  (PID 3540069, port 7860, healthy)
Database:                  digital_employees @ 127.0.0.1:5433

LIVE CURL — Trace A (production):
  curl -H "X-Tenant-ID: default" POST /api/v1/ask {question: "اعطيني بيانات الطبقة"...}
  → HTTP 404: {"error":"tenant_not_found","message":"Tenant 'default' not found in system."}

LIVE CURL — Trace B (correct tenant):
  curl -H "X-Tenant-ID: demo_tenant" POST /api/v1/ask {...}
  → HTTP 200: {response:"لا توجد بيانات متاحة في الوقت الحالي.", grounded:false, source:"llm_only", intent:"unknown"}

LIVE PYTHON — Intent detection:
  IntentEngine().detect("اعطيني بيانات الطبقة", ctx)
  → intent_type="unknown", confidence=0.3, tools=["llm_decide"]

LIVE PYTHON — Task plan:
  TaskPlanner().plan(intent, ctx)
  → ExecutionPlan(strategy=SINGLE, steps=[TaskStep(tool_name="llm_decide")])

LIVE DB — SQL (for reference):
  WHERE tenant_id='default'     → 0 assets  (no tenant 'default' in workspace.assets)
  WHERE tenant_id='demo_tenant' → 132 assets (all real data)
  WHERE tenant_id='demo_tenant' AND project_id='6' → 43 assets
  WHERE tenant_id='demo_tenant' AND layer_id='17a44d49-...' → 23 assets

VALID TENANT CODES: DEMO_TENANT, MAIN, TRIPOLI
```

---

*تقرير مُتحقَّق منه بأدلة حية — المرحلة 14B | Live-Verified Report — Phase 14B*  
*لم يُجرَ أي تعديل على الكود | No code changes were made*
