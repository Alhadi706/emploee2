# تقرير الجرد المعماري والتشغيلي للنماذج والرنتايم
# PHASE ARCH-DIAG — Full Model / Runtime / Provider Inventory

**الحالة / Status:** تشخيص فقط — بدون أي إصلاحات  
**المنهجية / Method:** قراءة الكود الحي + فحص التوصيلات في `main.py` + تتبع مسار الطلب الحي + فحص endpoints الحية + probes مباشرة للرنتايم  
**الهدف / Goal:** تحديد الحقيقة التشغيلية الدقيقة لـ Groq / Ollama / DeepSeek / Qwen / routers / orchestrators / frontend callers

---

## الملخص التنفيذي | Executive Truth

### الحقيقة الأساسية | Core Truth

1. **الطلب الحي الحالي من الواجهة الأمامية لا يستخدم أي نموذج إطلاقاً**.  
   **The current live frontend request uses no model at all.**  
   السبب: `frontend/app/api/ai/ask/route.ts` يرسل `X-Tenant-ID: default`، و`TenantIsolationMiddleware` يرفض الطلب قبل أن يصل إلى أي LLM أو SQL.

2. **عندما يصل الطلب فعلياً إلى البرين (بعد تصحيح tenant فقط لأغراض المقارنة)، المسار الحي يستخدم Groq فقط**.  
   **When the request actually reaches the brain (after correcting only the tenant for comparison), the live path uses Groq only.**

3. **لا يوجد استخدام حي فعلي لـ Ollama أو DeepSeek المحلي أو Qwen في المسار الإنتاجي الحالي.**  
   **There is no live production use of Ollama, local DeepSeek, or Qwen in the current production path.**

4. **`LLMManager` موجود وحي داخل subsystem الهجين، لكنه ليس المكوّن الذي يخدم طلبات الواجهة الأمامية الحالية `/api/v1/ask`.**  
   **`LLMManager` is present and active inside the hybrid subsystem, but it is not the component serving the current frontend `/api/v1/ask` flow.**

5. **هناك خلط معماري واضح بين Groq وGrok، وبين النموذج والمزوّد والرنتايم، وبين الكود الحي والكود المتروك.**  
   **There is clear architectural confusion between Groq and Grok, between model/provider/runtime, and between live code and leftover code.**

---

## أدلة التحقق الحية | Live Verification Evidence

### 1. حالة النظام الهجين من الخادم الحي | Hybrid subsystem status from live server

**Probe:** `GET /api/v1/ai/models` مع `X-Tenant-ID: demo_tenant`

```json
{
  "groq": {
    "available": true,
    "model": "llama-3.3-70b-versatile"
  },
  "deepseek_local": {
    "available": false,
    "model": null,
    "url": "http://localhost:11434/api/generate"
  }
}
```

**Probe:** `GET /api/v1/ai/health` مع `X-Tenant-ID: demo_tenant`

```json
{
  "status": "healthy",
  "components": {
    "llm_manager": true,
    "sql_engine": true,
    "report_generator": true,
    "groq": true,
    "deepseek": false
  }
}
```

### 2. حالة Ollama الفعلية | Actual Ollama runtime status

**Probe:** `curl http://127.0.0.1:11434/api/tags`

```text
curl: (7) Failed to connect to 127.0.0.1 port 11434
```

الاستنتاج: **Ollama غير شغال حالياً**.  
Conclusion: **Ollama is not running right now.**

### 3. إثبات مباشر لـ `AIModelRouter` | Direct proof for `AIModelRouter`

**Probe:** تحميل `backend/.env` ثم استدعاء `AIModelRouter.generate()` مباشرة

```text
AIModelRouter configured:
  grok_api_key_present = True
  openai_api_key_present = False
  ollama_available = False
  generate.provider = grok
  generate.model_used = grok
  generate.response = مرحباً.
```

المعنى الحقيقي: الاسم الداخلي `grok` هنا **لا يعني xAI Grok**؛ هذا المسار يضرب `https://api.groq.com/openai/v1` ويستخدم `llama-3.3-70b-versatile`.  
What this really means: the internal label `grok` here **does not mean xAI Grok**; this path calls `https://api.groq.com/openai/v1` and uses `llama-3.3-70b-versatile`.

### 4. إثبات مباشر لـ `LLMManager` | Direct proof for `LLMManager`

**Probe:** تحميل `backend/.env` ثم استدعاء `LLMManager.groq_generate()` مباشرة

```text
LLMManager configured:
  groq_client_present = True
  deepseek_available = False
  groq_generate.response = مرحباً.
```

### 5. إثبات لـ `llm_grok_client` في سياق backend الحقيقي | `llm_grok_client` in actual backend env context

**Probe:** تحميل `backend/.env` ثم إنشاء `LLMClient`

```text
LLMClient with backend/.env:
  provider = none
  base_url = None
  model = None
  is_available = False
```

الاستنتاج: هذا العميل **ليس مفعّلاً في سياق backend الحي**.  
Conclusion: this client is **not configured in the live backend context**.

### 6. إثبات إضافي على الخلط Groq/Grok في ملف `.env` الجذري | Extra proof of Groq/Grok confusion in repo-root `.env`

**Probe:** تحميل `.env` الجذري ثم استدعاء `llm_grok_client`

```text
LLMClient configured:
  provider = grok
  base_url = https://api.x.ai/v1
  model = grok-beta
  api_key_prefix = gsk_
LLM API error 400: Model not found: grok-beta
response_model = fallback
```

هذا لا يمثّل الـ backend الحي، لكنه يثبت وجود **مسار قديم/مربك** يستعمل اسم Grok مع مفتاح Groq.  
This is not the live backend context, but it proves there is an **old/confusing path** that mixes a Grok client with a Groq key.

---

## A. الجرد الكامل للمكوّنات | A. Complete Component Inventory

### 1. السلسلة الحية الفعلية للواجهة الأمامية | Actual live frontend chain

| المكوّن | الدور | الحالة | الملف / الوظيفة | كيف يُستدعى | ماذا يستقبل | ماذا ينتج |
|---|---|---|---|---|---|---|
| GIS frontend caller | FRONTEND CALLER | FULLY LIVE | `frontend/app/dashboard/gis-sovereignty/engineering-workspace/components/RightPanel.tsx` → fetch(`/api/ai/ask`) | من واجهة GIS | `question`, `project_id`, `layer_id`, `layer_name`, `visible_layers`, `feature_count`, `map_bounds` | JSON response ثم عرض نص للمستخدم |
| General assistant caller | FRONTEND CALLER | FULLY LIVE | `frontend/app/dashboard/ai-assistant/page.tsx` → `aiAPI.ask()` | من صفحة المساعد العامة | `question`, `user_id`, `employee_type`, `context` string | JSON response ثم عرض نص للمستخدم |
| Frontend proxy | FRONTEND CALLER | FULLY LIVE | `frontend/app/api/ai/ask/route.ts` → `POST ${BACKEND_URL}/api/v1/ask` | كل استدعاءات الواجهة | payload من الفرونتند + `X-Tenant-ID` + `X-User-ID` | يطبع response إلى شكل frontend contract |
| API entrypoint | BRAIN ORCHESTRATION LAYER | FULLY LIVE | `backend/routers/ai_assistant_api.py` → `ask_assistant()` | `/api/v1/ask` | `AskRequest` + `X-Tenant-ID` | `AssistantResponse` |
| Gateway normalizer | BRAIN ORCHESTRATION LAYER | FULLY LIVE | `backend/brain_gateway_internal.py` → `normalize_from_ai_assistant_api()` | من `ask_assistant()` | request fields + tenant header | `NormalizedBrainRequest` |
| Brain gateway | BRAIN ORCHESTRATION LAYER | FULLY LIVE | `backend/brain_gateway_internal.py` → `brain_gateway_internal()` | من routers | normalized request | orchestrator result + metadata |
| Core orchestrator | BRAIN ORCHESTRATION LAYER | FULLY LIVE | `backend/ai_orchestrator/ai_orchestrator.py` → `AIOrchestrator.process()` | من gateway | `question`, `context`, `user_id` | unified result |
| Execution engine | BRAIN ORCHESTRATION LAYER | FULLY LIVE | `backend/ai_orchestrator/execution_engine.py` → `execute_with_synthesis()` | من orchestrator | execution plan + context | tool result + synthesized answer |
| Response synthesizer | RESPONSE SYNTHESIS LAYER | FULLY LIVE | `backend/ai_orchestrator/response_synthesizer.py` → `synthesize()`, `_generate_with_llm()`, `_synthesize_no_data()` | من execution engine | user query + tool data + context | final natural-language answer |
| Model selector for live brain path | ROUTER / SELECTOR | FULLY LIVE | `backend/ai_model_router.py` → `AIModelRouter.select_model()`, `generate()` | من `brain_gateway_internal` via `get_ai_router()` | prompt + `TaskType` | `{response, model_used, provider, latency_ms}` |

### 2. المكوّنات الحية الثانوية داخل النظام | Secondary live components in the system

| المكوّن | الدور | الحالة | الملف / الوظيفة | الحقيقة التشغيلية |
|---|---|---|---|---|
| Hybrid API router | BRAIN ORCHESTRATION LAYER | PARTIALLY WIRED | `backend/routers/hybrid_ai_router.py` → `ai_ask()` | endpoint mounted and live, but `/api/v1/ai/ask` now forwards to `brain_gateway_internal`; it does **not** use `LLMManager` directly for chat flow |
| Hybrid startup manager | ROUTER / SELECTOR | FULLY LIVE | `backend/routers/hybrid_ai_router.py` → `initialize_hybrid_ai()` | runs at startup and initializes `LLMManager`, `SQLEngine`, `ReportGenerator` |
| LLMManager | ROUTER / SELECTOR | PARTIALLY WIRED | `backend/ai_orchestrator/llm_manager.py` → `groq_generate()`, `deepseek_generate()`, `smart_generate()` | live and healthy in hybrid subsystem; **not** the current frontend assistant path |
| SQL engine | ROUTER / SELECTOR | PARTIALLY WIRED | `backend/ai_orchestrator/sql_engine.py` → `text_to_sql()` | available in hybrid subsystem; uses `LLMManager.smart_generate(task_type="sql")`; not in current `/api/v1/ask` flow |
| Report generator | RESPONSE SYNTHESIS LAYER | PARTIALLY WIRED | `backend/ai_orchestrator/report_generator.py` → `generate()` | available in hybrid subsystem; reports/summaries use `LLMManager.smart_generate()` |
| Smart Query Router | ROUTER / SELECTOR | FULLY LIVE | `backend/ai_orchestrator/smart_query_router.py` → `route_query()`, `_query_assets()`, `_query_projects()` | direct SQL path for grounded data queries when the request reaches brain |

### 3. البدائل / المسارات القديمة / المتروكة | Legacy, fallback, or misleading paths

| المكوّن | الدور | الحالة | الملف / الوظيفة | الحقيقة |
|---|---|---|---|---|
| `llm.py` DeepSeek-named stub | UNUSED / DEAD CODE | PARTIALLY WIRED | `backend/llm.py` → `deepseek_real_data_analysis()` | function name says DeepSeek, but implementation is a **deterministic local stub** returning “تحليل أولي (بدون نموذج خارجي)” |
| GIS router LLM path | ROUTER / SELECTOR | PARTIALLY WIRED | `backend/routers/gis_router.py` → imports `deepseek_real_data_analysis` | mounted route path exists, but it does **not** call a real model/provider |
| Legacy Grok/OpenAI client | ROUTER / SELECTOR | UNUSED / DEAD CODE | `backend/llm_grok_client.py` → `LLMClient`, `get_llm_client()` | not configured in live backend env; not part of current `/api/v1/ask` path |
| LLM intelligent router | ROUTER / SELECTOR | UNUSED / DEAD CODE | `backend/llm_intelligent_router.py` → `LLMIntelligentRouter.route_with_llm_reasoning()` | no mounted route; legacy alternate orchestration path |
| Pattern fallback query router | ROUTER / SELECTOR | PARTIALLY WIRED | `backend/intelligent_query_router.py` → `IntentDetector`, `IntelligentQueryRouter`, `route_intelligent_query()` | reachable only as fallback from `ExecutionEngine` when smart SQL router fails |
| Disabled direct test endpoints | UNUSED / DEAD CODE | UNUSED / DEAD CODE | `backend/routers/hybrid_ai_router.py` → `/test/deepseek`, `/test/groq`, `/sql/direct`, `/stream` | all intentionally disabled |
| Legacy helper inside active router | UNUSED / DEAD CODE | UNUSED / DEAD CODE | `backend/routers/ai_assistant_api.py` → `_build_enhanced_prompt()` | present in file, not used by `ask_assistant()` live path |
| Old synthesis branches inside active orchestrator | UNUSED / DEAD CODE | UNUSED / DEAD CODE | `backend/ai_orchestrator/ai_orchestrator.py` → `_synthesize_response()`, `_template_synthesis()`, `_llm_synthesis()`, `_llm_general_query()` | present, but `process()` now uses `execution_engine.execute_with_synthesis()` instead |
| Qwen backup path | UNUSED / DEAD CODE | UNUSED / DEAD CODE | `backend/main_backup_20260224_063835.py` | only place where `MODEL_QWEN` / `qwen2.5:7b-instruct` appears |

---

## B. التصنيف الدقيق للمزوّد / النموذج / الرنتايم | B. Exact Provider / Model / Runtime Classification

### Groq / Llama 3.3

| الحقل | القيمة |
|---|---|
| Role | `REMOTE API PROVIDER` + `MODEL` |
| Provider | Groq OpenAI-compatible API |
| Model | `llama-3.3-70b-versatile` |
| Live files | `backend/ai_model_router.py`, `backend/ai_orchestrator/llm_manager.py` |
| Key functions | `AIModelRouter._call_grok()`, `LLMManager.groq_generate()` |
| Status | `FULLY LIVE` |
| Inputs | natural-language prompt + `TaskType` / prompt + system prompt |
| Outputs | plain text response or `{response, provider, model_used}` |
| Used for | intent fallback guidance, no-data synthesis, response synthesis, SQL generation (hybrid), reports (hybrid) |

### DeepSeek local

| الحقل | القيمة |
|---|---|
| Role | `MODEL` |
| Runtime dependency | Ollama |
| Model names in code | `deepseek-r1:latest`, `deepseek-r1:7b` |
| Live files | `backend/ai_orchestrator/llm_manager.py`, `backend/ai_model_router.py` |
| Key functions | `LLMManager.deepseek_generate()`, `AIModelRouter._call_ollama()` |
| Status | `PARTIALLY WIRED` |
| Reality | code exists, defaults exist, but runtime unavailable (`deepseek=false`, port 11434 refused) |
| Used for | intended for local reasoning / polish / report polishing; not used now |

### Ollama

| الحقل | القيمة |
|---|---|
| Role | `RUNTIME / SERVING TOOL` |
| URLs in code | `OLLAMA_BASE_URL=http://127.0.0.1:11434`, `OLLAMA_URL=http://localhost:11434/api/generate` |
| Live files | `backend/ai_model_router.py`, `backend/ai_orchestrator/llm_manager.py` |
| Status | `PARTIALLY WIRED` |
| Reality | not running; connection refused; therefore no local model service is live |

### Qwen

| الحقل | القيمة |
|---|---|
| Role | `MODEL` |
| File presence | backup only |
| Live file | none |
| Only reference | `backend/main_backup_20260224_063835.py` → `MODEL_QWEN`, `qwen2.5:7b-instruct` |
| Status | `UNUSED / DEAD CODE` |
| Reality | not in live mounted stack, not configured, not reachable, not used |

### xAI Grok path

| الحقل | القيمة |
|---|---|
| Role | `REMOTE API PROVIDER` |
| File | `backend/llm_grok_client.py` |
| Functions | `LLMClient.chat_completion()`, `analyze_intent()`, `generate_answer_with_data()` |
| Runtime truth | not configured in `backend/.env`; in root `.env` it becomes a confusing `gsk_` → `api.x.ai/v1` path |
| Status | `UNUSED / DEAD CODE` in live backend context |

### OpenAI fallback

| الحقل | القيمة |
|---|---|
| Role | `REMOTE API PROVIDER` |
| Files | `backend/ai_model_router.py`, `backend/llm_grok_client.py` |
| Functions | `_call_openai()`, `LLMClient` OpenAI fallback |
| Config | no `OPENAI_API_KEY` found in live backend env |
| Status | `UNUSED / DEAD CODE` |

---

## C. مسار الطلب الحي الحقيقي | C. Real Live Request Flow

## المسار الإنتاجي الحالي كما هو | Current production path as-is

### الطلب: `"اعطيني بيانات الطبقة"`

```text
RightPanel.tsx
  → POST /api/ai/ask
  → route.ts adds X-Tenant-ID: default
  → POST /api/v1/ask
  → TenantIsolationMiddleware rejects request (404 tenant_not_found)
  → request never reaches ai_assistant_api.ask_assistant()
  → request never reaches brain_gateway_internal()
  → request never reaches AIOrchestrator.process()
  → request never reaches AIModelRouter / LLMManager / Groq / Ollama / DeepSeek
  → RightPanel catch block shows hardcoded connection error
```

### الإجابة الدقيقة | Exact answer

| السؤال | الجواب |
|---|---|
| هل الطلب الحي الحالي يستخدم Groq؟ | **لا** |
| هل يستخدم DeepSeek المحلي؟ | **لا** |
| هل يستخدم Qwen؟ | **لا** |
| هل يستخدم Ollama؟ | **لا** |
| من يختار النموذج؟ | **لا أحد** — الطلب يموت قبل طبقة النماذج |
| أول نموذج؟ | **لا يوجد** |
| آخر نموذج؟ | **لا يوجد** |

## مسار المقارنة بعد تصحيح tenant فقط | Comparison path after correcting tenant only

هذا ليس مسار الإنتاج الحالي، لكنه يبيّن ما سيحدث إذا وصل الطلب فعلياً إلى البرين.  
This is not the current production path, but it shows what happens if the request actually reaches the brain.

```text
route.ts (same payload, tenant fixed to demo_tenant)
  → /api/v1/ask
  → ai_assistant_api.ask_assistant()
  → normalize_from_ai_assistant_api()
  → brain_gateway_internal()
  → get_ai_router()   # AIModelRouter singleton
  → AIOrchestrator.process()
  → IntentEngine.detect()        => unknown
  → TaskPlanner.plan()           => one step: llm_decide
  → ExecutionEngine._llm_decide_engines()
  → AIModelRouter.generate(TaskType.NATURAL_LANGUAGE)
  → select_model() => GROK/Groq path
  → Groq API / model llama-3.3-70b-versatile   # first LLM call
  → result grounded=False, source=llm_only
  → ResponseSynthesizer._synthesize_no_data()
  → AIModelRouter.generate(TaskType.NATURAL_LANGUAGE)
  → Groq API / model llama-3.3-70b-versatile   # last LLM call
  → final response: "لا توجد بيانات متاحة في الوقت الحالي."
```

### النتيجة الدقيقة | Exact answer for reachable brain path

| السؤال | الجواب |
|---|---|
| هل يصل الطلب إلى Groq؟ | **نعم** |
| هل يصل إلى DeepSeek المحلي؟ | **لا** |
| هل يصل إلى Qwen؟ | **لا** |
| هل يصل إلى Ollama؟ | **لا** |
| من يختار النموذج؟ | `AIModelRouter.select_model()` |
| أول نموذج؟ | `llama-3.3-70b-versatile` عبر Groq |
| آخر نموذج؟ | `llama-3.3-70b-versatile` عبر Groq |
| كم عدد استدعاءات LLM في هذا المسار؟ | **مرتان**: `llm_decide` ثم `no_data synthesis` |

---

## D. مصفوفة النموذج / الرنتايم / المزوّد | D. Model / Runtime / Provider Matrix

| الخيار | موجود في الكود؟ | مهيأ؟ | قابل للوصول الآن؟ | مستخدم في المسار الحي الحالي؟ | مستخدم في مسار البرين المقارن؟ | الاستخدام الفعلي | الحالة الحالية |
|---|---|---|---|---|---|---|---|
| Groq + `llama-3.3-70b-versatile` | نعم | نعم (`backend/.env` → `GROQ_API_KEY`) | نعم | لا (الطلب يموت قبل البرين) | نعم | response synthesis / unknown-intent guidance / hybrid SQL & reports | **active** |
| DeepSeek local | نعم | جزئياً (defaults فقط) | لا | لا | لا | intended local reasoning/polish only | **inactive / fallback-only** |
| Ollama | نعم | جزئياً | لا (`11434 refused`) | لا | لا | local serving runtime only | **inactive / not running** |
| Qwen | فقط في backup | لا | لا | لا | لا | none in live stack | **dead / backup-only** |
| xAI Grok path (`grok-beta`) | نعم | لا في backend live env | غير مستخدم في live process | لا | لا | legacy alt client only | **dead / legacy** |
| OpenAI fallback | نعم | لا | غير مثبت | لا | لا | fallback branch only | **inactive** |

---

## E. ما هو حي فعلاً وما هو مجرد وجود في الكود | E. Truly Active vs Merely Present

### حي فعلاً الآن | Truly active now

1. `frontend/app/api/ai/ask/route.ts`  
   proxy حي ويخدم جميع طلبات الواجهة.

2. `backend/routers/ai_assistant_api.py::ask_assistant()`  
   entrypoint الحي لـ `/api/v1/ask`.

3. `backend/brain_gateway_internal.py::brain_gateway_internal()`  
   البوابة الموحدة الفعلية.

4. `backend/ai_orchestrator/ai_orchestrator.py::AIOrchestrator.process()`  
   orchestrator الحي.

5. `backend/ai_model_router.py::AIModelRouter`  
   selector الحي للمسار الذي يصل إلى البرين.

6. `backend/ai_orchestrator/response_synthesizer.py::ResponseSynthesizer`  
   طبقة التخليق الحية.

7. `backend/ai_orchestrator/llm_manager.py::LLMManager`  
   حي داخل subsystem الهجين (`/api/v1/ai/models`, `/health`, SQL/report internals).

8. Groq provider + model `llama-3.3-70b-versatile`  
   active and reachable.

### موجود لكنه ليس في المسار الحي الحالي | Present but not in the current live path

1. `LLMManager` داخل chat frontend flow  
   ليس هو المستخدم في `/api/v1/ask` الحالي.

2. `SQLEngine` و`ReportGenerator`  
   initialized and healthy, but not serving the current frontend assistant request path.

3. `intelligent_query_router.py`  
   fallback-only path.

4. `smart_query_router.py::_handle_generic_sql_query()`  
   secondary generic-SQL fallback path.

### موجود لكنه غير عامل / مضلل | Present but inactive or misleading

1. Ollama / DeepSeek local branches  
   code exists, runtime absent.

2. `llm.py::deepseek_real_data_analysis()`  
   name implies DeepSeek, implementation is stub only.

3. `llm_grok_client.py`  
   not configured in live backend env; legacy path.

4. Qwen branch in `main_backup_20260224_063835.py`  
   backup only.

---

## F. الاختلالات المعمارية والالتباسات | F. Architectural Mismatches and Confusions

### 1. خلط Groq vs Grok

`backend/ai_model_router.py` يسمّي المزوّد `GROK` لكنه يضرب `https://api.groq.com/openai/v1` ويستخدم `llama-3.3-70b-versatile`.  
`backend/llm_grok_client.py` يعرّف عميل Grok/xAI حقيقي على `https://api.x.ai/v1` مع `grok-beta`.

**النتيجة:** الاسم في logs / metadata لا يطابق المزوّد الحقيقي دائماً.  
**Result:** the name in logs/metadata does not always match the real provider.

### 2. خلط النموذج vs المزوّد vs الرنتايم

- `llama-3.3-70b-versatile` = **MODEL**
- Groq = **REMOTE API PROVIDER**
- Ollama = **RUNTIME / SERVING TOOL**
- DeepSeek / Qwen = **MODELS** تُخدَم محلياً عبر Ollama إذا كان موجوداً

في الكود الحالي هذه الطبقات ليست مفصولة نظرياً بشكل ثابت.  
In the current code these layers are not consistently separated conceptually.

### 3. خلط بين subsystem الهجين والمسار الحي للواجهة

`hybrid_ai_router.py` يهيّئ `LLMManager + SQLEngine + ReportGenerator`, لكن `/api/v1/ai/ask` نفسه تم تحويله إلى `brain_gateway_internal`.  
So the hybrid subsystem is real, but **it is not the thing serving the current frontend chat flow**.

### 4. Ollama detection غير متسقة

- `LLMManager` يستدعي `_check_deepseek()` داخل `__init__` → detection فعلي.
- `AIModelRouter` يملك `_check_ollama_availability()` لكن **لا يستدعيها داخل `__init__`**، ولا يوجد call site حي وجدناه.

**النتيجة:** حتى لو اشتغل Ollama لاحقاً، مسار `AIModelRouter` في `/api/v1/ask` قد يبقى يعتبره غير متوفر.  
**Result:** even if Ollama came up later, the `/api/v1/ask` path may still never select it.

### 5. اختلاف أسماء متغيرات البيئة

- `AIModelRouter` يستخدم `OLLAMA_BASE_URL`
- `LLMManager` يستخدم `OLLAMA_URL`

هذا يزيد احتمال سوء الضبط والتشخيص الخاطئ.  
This increases the chance of misconfiguration and misleading diagnostics.

### 6. `deepseek_real_data_analysis` ليس DeepSeek

`backend/llm.py` يعيد نصاً deterministic محلياً بدون أي provider خارجي.  
That function name is architecturally misleading.

### 7. فرق بين `backend/.env` و`.env` الجذري

- `backend/main.py` يحمّل `.env` الأقرب داخل backend
- الـ root `.env` يحتوي `GROK_API_KEY` و`GROQ_API_KEY`
- `backend/.env` يحتوي فقط `GROQ_API_KEY`

**النتيجة:** بعض المسارات القديمة تتصرف بشكل مختلف عند تشغيلها من shell مقابل الخادم الحي.  
**Result:** some legacy paths behave differently in a shell than in the live server.

---

## G. هل كان الفهم السابق ناقصاً أو خاطئاً؟ | G. Was the previous understanding incomplete or incorrect?

**نعم — كان ناقصاً في عدة نقاط مهمة.**  
**Yes — the previous understanding was incomplete in several important ways.**

### ما كان ناقصاً | What was incomplete

1. الاعتقاد أن “النظام يستخدم Groq + DeepSeek hybrid” لكل طلب frontend.  
   الحقيقة: المسار الحي الحالي لا يستخدم أي نموذج بسبب middleware rejection. وعندما يصل للبرين فهو يستخدم `AIModelRouter` + Groq فقط.

2. الاعتقاد أن `LLMManager` هو محرّك كل الردود الحية.  
   الحقيقة: `LLMManager` حي داخل subsystem الهجين، لكن frontend `/api/v1/ask` يمر عبر `AIModelRouter` داخل brain gateway.

3. الاعتقاد أن DeepSeek المحلي أو Ollama أو Qwen جزء من التشغيل الحالي.  
   الحقيقة: لا يوجد runtime محلي شغال الآن، وQwen ليس جزءاً من الكود الحي أصلاً.

4. اعتبار `llm_grok_client.py` هو العميل الحي لـ Groq/Grok.  
   الحقيقة: ليس جزءاً من live backend context الحالي.

5. اعتبار `deepseek_real_data_analysis()` دليلاً على وجود DeepSeek حي.  
   الحقيقة: هذا stub محلي وليس LLM.

### الحكم النهائي | Final verdict

```text
CURRENT LIVE PRODUCTION FRONTEND REQUEST:
  uses no LLM at all (blocked by tenant middleware)

LIVE BRAIN PATH WHEN REACHABLE:
  uses AIModelRouter
  selects Groq-hosted llama-3.3-70b-versatile
  does not use Ollama / DeepSeek / Qwen

SECONDARY HYBRID SUBSYSTEM:
  LLMManager is active
  Groq is available
  DeepSeek local is unavailable

QWEN:
  backup-only, dead for current architecture
```

---

## خلاصة نهائية قصيرة | Final Short Conclusion

**العربية:**  
المكدس الحي الحقيقي اليوم هو: **Frontend caller → Next.js proxy → tenant middleware → brain gateway → AIOrchestrator → ExecutionEngine → ResponseSynthesizer → AIModelRouter → Groq / llama-3.3-70b-versatile**، لكن هذا لا يحدث فعلياً في الإنتاج الحالي لأن الطلب يتوقف عند `tenant_middleware` بسبب `X-Tenant-ID: default`. لا يوجد استخدام حي لـ Ollama أو DeepSeek المحلي أو Qwen في هذا المسار.

**English:**  
The real live stack today is: **Frontend caller → Next.js proxy → tenant middleware → brain gateway → AIOrchestrator → ExecutionEngine → ResponseSynthesizer → AIModelRouter → Groq / llama-3.3-70b-versatile**, but that path is currently not reached in production because the request is stopped by `tenant_middleware` due to `X-Tenant-ID: default`. There is no live use of Ollama, local DeepSeek, or Qwen in this path.

---

*تقرير معماري وتشغيلي موثّق — بدون إصلاحات | Verified architectural/runtime report — no fixes applied*