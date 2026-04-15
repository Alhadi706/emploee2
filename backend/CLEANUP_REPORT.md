# 🧹 CLEANUP REPORT — تقرير التنظيف الجذري للعقل القديم
**التاريخ:** 2026-04-14  
**النطاق:** `backend/` — إزالة كل منطق "القوالب الثابتة" و"الكلمات المفتاحية المُسبقة" من المسار النشط

---

## 1. تحليل الكود القديم

### ما وجدناه
| الملف | نوع المشكلة | الحالة |
|-------|------------|--------|
| `brain_direct.py` | `_INTENT_MAP` + `_COUNT_WORDS` + `_LIST_WORDS` + `_DETAIL_WORDS` — كلمات مفتاحية ثابتة | ⛔ مؤرشَف |
| `BOT_RESPONSE_TEMPLATES.py` | قوالب إجابات ثابتة (Phase 10 legacy) | ⛔ مؤرشَف |
| `routers/ai_router.py` → `/ask` | endpoint ميت (رفع 410 مباشرة) | 🚩 تحت feature flag |
| `routers/ai_router.py` → `/chat` | يستدعي `/ask` الميت | 🚩 تحت feature flag |
| `routers/ai_router.py` → `/ai/query` | bypass لـ brain_gateway — خطر أمني | 🚩 تحت feature flag |

### ما فحصناه ولم نحركه (سليم وجزء من المعمارية الجديدة)
| الملف | السبب |
|-------|--------|
| `brain_gateway_internal.py` | بوابة التنسيق المركزية — يستخدمها 6 روترات نشطة |
| `sovereign_brain.py` | wrapper صغير يُوجِّه إلى AIOrchestrator — ليس legacy |
| `routers/ai_assistant_api.py` | يحتوي `/api/v1/ask` النشط الوحيد |
| `routers/intelligence_router.py` | endpoints نشطة لتحليل المخاطر والبيانات |
| `routers/assistant_router.py` | endpoints نشطة للمساعد التشغيلي |
| `ai_orchestrator/sql_engine.py` | `text_to_sql()` الجديد — يُستخدم في المعمارية الحديثة |

---

## 2. الملفات المنقولة إلى `backend/legacy/deprecated_brains/`

### `brain_direct.py.deprecated`
- **المصدر:** `backend/brain_direct.py` (-> `legacy/brain_direct.py` -> هنا)
- **لماذا قديم:**
  - `_INTENT_MAP`: قائمة ثابتة 6 intents × ~10 كلمات مفتاحية لكل منها
  - `_COUNT_WORDS`, `_LIST_WORDS`, `_DETAIL_WORDS`: قوائم كلمات لتصنيف الاستعلام يدوياً
  - `detect_intent()`: مطابقة نصية بسيطة بدون LLM
  - لا يفهم الجمل المركبة أو السياق
- **Endpoint المرتبط:** `POST /api/v1/brain` — كان يُحمَّل في main.py ويعطي إجابات محدودة الدقة
- **الآن:** لا يُحمَّل → 404 Not Found على `/api/v1/brain`

### `BOT_RESPONSE_TEMPLATES.py.deprecated`
- **المصدر:** `backend/BOT_RESPONSE_TEMPLATES.py`
- **لماذا قديم:** قوالب إجابات Phase 10 ثابتة للبوت (نصوص عربية مُسبقة الكتابة) 
- **مستخدَم في الإنتاج:** لا — فقط في `PHASE10_CODE_IMPLEMENTATION_GUIDE.py` وملفات اختبار قديمة

---

## 3. جداول قاعدة البيانات

### فُحصت ولم تُحذَف
| الجدول | الصفوف | الحالة |
|--------|--------|--------|
| `public.knowledge_faqs` | **0 صفوف** | موجود لكن فارغ — يستخدمه `knowledge_memory_engine.py` كنظام تعلم (ليس FAQ ثابتة) |
| `conversation_history` | - | محفوظ — للتعلم المستقبلي |

**لم يُحذَف أي جدول** — `knowledge_faqs` نظام تعلم ديناميكي وليس إجابات مُسبقة.

---

## 4. Feature Flags المضافة

### في `backend/.env`

```env
# Legacy Brain Flag — set to true ONLY for emergency fallback
USE_LEGACY_BRAIN=false

# Legacy Endpoints Flag — guards dead /chat and /ask in ai_router.py
USE_LEGACY_ENDPOINTS=false
```

### التأثير

| Flag | القيمة | التأثير |
|------|--------|---------|
| `USE_LEGACY_BRAIN=false` | افتراضي | `brain_direct.py` لا يُحمَّل — `/api/v1/brain` يعطي 404 |
| `USE_LEGACY_BRAIN=true` | للطوارئ فقط | يُحمِّل المحرك القديم مؤقتاً |
| `USE_LEGACY_ENDPOINTS=false` | افتراضي | `/chat`, `/ask`, `/ai/query` في ai_router.py يعطون 410 |
| `USE_LEGACY_ENDPOINTS=true` | للطوارئ فقط | يُتيح الـ endpoints القديمة |

---

## 5. الروترات المُعطَّلة أو المُقيَّدة

| Endpoint | الملف | الحالة قبل | الحالة بعد |
|----------|-------|-----------|-----------|
| `POST /api/v1/brain` | `brain_direct.py` | نشط (keyword-based) | 404 (لا يُحمَّل) |
| `POST /ask` (بدون prefix) | `routers/ai_router.py` | يرفع 410 hardcoded | يرفع 410 عبر `USE_LEGACY_ENDPOINTS=false` |
| `POST /chat` | `routers/ai_router.py` | يستدعي /ask الميت | يرفع 410 مباشرة عبر flag |
| `POST /ai/query` | `routers/ai_router.py` | يرفع 410 hardcoded | يرفع 410 عبر `USE_LEGACY_ENDPOINTS=false` |

**الـ endpoint النشط الوحيد للذكاء الاصطناعي الآن:**
```
POST /api/v1/ask   ← routers/ai_assistant_api.py → brain_gateway_internal → AIOrchestrator
```

---

## 6. بنية الكود النظيف بعد التنظيف

```
backend/
├── ai_orchestrator/          ← المعمارية الجديدة (sql_engine, intent_engine, ...)
├── brain_v2/
│   └── __init__.py           ← نقطة البداية للعقل الجديد (قيد البناء)
├── brain_gateway_internal.py ← بوابة التوجيه المركزية (نشط ✅)
├── brain_direct.py           ← ⛔ DEPRECATED (موجود لكن مُعلَّم، لا يُحمَّل)
├── legacy/
│   ├── README.md
│   └── deprecated_brains/
│       ├── brain_direct.py.deprecated       ← أرشيف brain_direct
│       └── BOT_RESPONSE_TEMPLATES.py.deprecated ← أرشيف قوالب البوت القديمة
└── routers/
    ├── ai_assistant_api.py   ← /api/v1/ask — النشط الوحيد ✅
    └── ai_router.py          ← endpoints قديمة تحت USE_LEGACY_ENDPOINTS=false 🚩
```

---

## 7. ما يبقى للبناء

- `brain_v2/` لا يزال فارغاً — جاهزاً لاستقبال محرك الذكاء الجديد
- اعتماد `ai_orchestrator/sql_engine.py` هو القاعدة الصحيحة للـ text_to_sql
- `brain_gateway_internal.py` هو المدخل الموحد ويمكن إعادة كتابته تدريجياً داخل `brain_v2/`
