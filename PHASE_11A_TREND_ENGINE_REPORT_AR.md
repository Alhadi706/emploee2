# تقرير المرحلة 11أ — محرك الاتجاهات الأدنى والأساس التنبؤي

**الإصدار**: 1.0  
**التاريخ**: 2026-03-30  
**المرحلة**: 11أ — استعداد الاتجاهات التاريخية والأساس التنبؤي الأدنى  
**الحالة**: ✅ مكتملة — 45/45 اختباراً ناجحاً

---

## أ) الملفات المضافة والمُعدَّلة

| الملف | الحالة | الوصف |
|---|---|---|
| `backend/ai_orchestrator/trend_engine.py` | **جديد** | محرك الاتجاهات — القلب الأساسي للمرحلة 11أ |
| `backend/brain_gateway_internal.py` | مُعدَّل | استدعاء TrendEngine على كلا المسارين (إعادة الاستخدام والمسار العادي) |
| `backend/routers/ai_assistant_api.py` | مُعدَّل | إضافة حقل `prediction` في نموذج `AssistantResponse` |
| `backend/ai_orchestrator/response_synthesizer.py` | مُعدَّل | إضافة القاعدة رقم 9 لمنع LLM من اختراع الاتجاهات |
| `backend/test_trend_engine_phase11a.py` | **جديد** | حزمة اختبارات الوحدة (45 اختباراً) |

---

## ب) نتيجة فحص استعداد السجلات التاريخية

### جدول التتبع: `workspace.operational_memory_trace`

تم فحص مخطط الجدول عبر ملف الترحيل `migrations/010_phase9_operational_memory.sql`:

| الحقل | النوع | الاستخدام في محرك الاتجاهات |
|---|---|---|
| `tenant_id` | `text NOT NULL` | **العزل الهيكلي** — معلمة ربط إلزامية `$1` |
| `project_id` | `text NOT NULL` | نطاق المشروع |
| `intent_type` | `text NOT NULL` | تصنيف نوع الاتجاه |
| `grounded` | `boolean NOT NULL` | فلتر أساسي — يُقرأ من السجلات المؤرَّضة فقط |
| `grounded_result_summary` | `jsonb NOT NULL DEFAULT '{}'` | الحقل المصدر: `->>'rows_count'` |
| `created_at` | `timestamptz NOT NULL DEFAULT now()` | نافذة الوقت `TREND_WINDOW_DAYS = 7` |
| `asset_type` | `text` | تضييق اختياري للنطاق |

**الفهارس المتاحة** (مثالية لاستعلامات الاتجاه):
```sql
CREATE INDEX ... ON workspace.operational_memory_trace
    (tenant_id, project_id, intent_type, created_at DESC);
```

**الخلاصة**: جدول التتبع جاهز تماماً — يحتوي على جميع الحقول اللازمة لاشتقاق الاتجاهات التاريخية بكفاءة عالية وعزل آمن.

---

## ج) فئات الاتجاه القابلة للتحليل

### النوايا المؤهَّلة (`TREND_ELIGIBLE_INTENTS`)
هي النوايا التي تُنتج `rows_count` رقمياً موثوقاً يُمثِّل حجم بيانات حقيقياً:

| النية | السبب |
|---|---|
| `query` | استعلام بيانات مباشر — rows_count موثوق |
| `spatial_query` | استعلام GIS — يُعيد عدد الأصول في منطقة |
| `admin_request` | طلب إداري على كيانات — عدد النتائج قابل للمقارنة |
| `report` | تقرير مُجمَّع — يُنتج عدداً ثابت البنية |
| `alert_investigation` | تحقيق في تنبيهات — عدد التنبيهات النشطة |

### النوايا غير المؤهَّلة (`TREND_INELIGIBLE_INTENTS`)
لا تُنتج rows_count ذو معنى تسلسلي:

| النية | السبب |
|---|---|
| `action` | تنفيذ أمر — لا يُعيد عدداً |
| `simulation` | محاكاة افتراضية — لا سجلات حقيقية |
| `prediction` | تنبؤ — لا معنى لاتجاه التنبؤات السابقة |
| `memory_query` | استعلام ذاكرة نظام — عدد مختلف البنية |
| `unknown` | نية غير معروفة — لا نتيجة موثوقة |

---

## د) قواعد الاتجاه الأدنى المُحدَّدة

جميع القواعد **حتمية** — لا ML، لا LLM، لا نمذجة. مرتَّبة من الأكثر تحديداً إلى الأقل:

### T0 — تاريخ غير كافٍ
```
الشرط : len(counts) < MIN_TRACES_FOR_TREND (= 3)
النتيجة: trend="unknown", confidence غير محدد
السبب  : لا يمكن استنتاج اتجاه من أقل من 3 نقاط بيانات
```

### T1 — جميع القيم صفرية
```
الشرط : all(c == 0 for c in counts)
النتيجة: trend="stable", pattern="persistent_no_data"
السبب  : نمط ثابت حتى لو كانت القيمة صفراً — البيانات غائبة باستمرار
```

### T4 — تباين منخفض (مُحقَّق قبل T2/T3)
```
الشرط : variance_ratio (= std/mean) ≤ LOW_VARIANCE_THRESHOLD (= 0.10)
النتيجة: trend="stable"
السبب  : التقلبات الصغيرة لا تُمثِّل اتجاهاً — الاستقرار له الأولوية على الاتجاه الخطي
ملاحظة: يُنفَّذ قبل T2/T3 لمنع تصنيف سلاسل مستقرة كـ "تصاعد" بسبب التسامح
```

### T2 — تصاعد رتيب
```
الشرط : كل قيمة ≥ السابقة (بتسامح 5%) وهناك زيادة فعلية
النتيجة: trend="increasing"
التسامح: max(1, round(prev * 0.05)) — يسمح بانخفاض طفيف ضمن الضوضاء
```

### T3 — تراجع رتيب
```
الشرط : كل قيمة ≤ السابقة (بتسامح 5%) وهناك نقصان فعلي
النتيجة: trend="decreasing"
```

### T5 — نمط مختلط
```
الشرط : لم تنجح أي قاعدة سابقة
النتيجة: trend="unknown"
السبب  : لا نتيجة واضحة — نفضِّل "مجهول" على ادعاء خاطئ
```

### نطاقات الثقة
| عدد السجلات | مستوى الثقة |
|---|---|
| 3 – 4 | `low` |
| 5 – 9 | `medium` |
| ≥ 10 | `high` |

---

## هـ) كيفية تطبيق عزل المؤجر

العزل **هيكلي** — يُطبَّق على مستوى SQL وليس برمجياً فقط.

### الاستعلام الأساسي في `_fetch_row_counts()`:

```sql
SELECT
    (grounded_result_summary->>'rows_count')::integer AS rows_count
FROM workspace.operational_memory_trace
WHERE tenant_id   = $1      -- ← دائماً مُرتبط بمتغير — مستحيل اختراعه
  AND project_id  = $2
  AND intent_type = $3
  AND grounded    = TRUE
  AND created_at  >= $4     -- نافذة 7 أيام
  AND grounded_result_summary->>'rows_count' IS NOT NULL
  AND ($5::text IS NULL OR asset_type = $5)
ORDER BY created_at ASC
LIMIT $6
```

**ضمانات العزل**:
1. `tenant_id = $1` — مُرتبط دائماً كمعلمة إلزامية، لا يمكن أن يكون NULL
2. المحرك يتحقق من `if not tenant_id` قبل أي استعلام → يُعيد `unknown` فوراً
3. لا استعلام `CROSS JOIN` ولا `UNION` أو أي بنية تُمزج البيانات عبر المؤجرين
4. التضييق بـ `asset_type` اختياري — إذا لم يكفِ التاريخ، يُوسِّع النطاق داخل **نفس المؤجر فقط**

---

## و) كيفية تقييد LLM من اختراع الاتجاهات

### القاعدة رقم 9 في `response_synthesizer.py`:

```
9. لا تخترع اتجاهاً أو تنبؤاً — الاتجاهات والتنبؤات تُشتق من محرك الاتجاهات
   (trend_engine) المنفصل وليس منك — إذا وُجد اتجاه مُحدد في البيانات أعلاه
   فيمكنك صياغته بلغة طبيعية فقط، أما اختراعه فمحظور تماماً
```

### دور LLM المسموح به حصراً:
- **مسموح**: صياغة `prediction.insight` المُعدَّة مسبقاً في `trend_engine.py` ضمن سياق الإجابة
- **محظور**: اشتقاق أي رقم أو اتجاه أو تنبؤ من تلقاء نفسه

### آلية التمييز في حقل الاستجابة:
```json
{
    "answer":     "... (LLM يُصيغ هذا الحقل فقط)",
    "decision":   {"engine": "rule_engine_v1", ...},
    "prediction": {"engine": "trend_engine_v1", "grounded": true, ...}
}
```
حقل `engine="trend_engine_v1"` يُثبت مصدر التنبؤ — وليس LLM.

---

## ز) نتائج التحقق والاختبار

### نتائج حزمة الاختبارات: **45/45 ✅**

```
[OK] T0_empty: trend=unknown
[OK] T0_two_traces: trend=unknown
[OK] T1_zeros: trend=stable
[OK] T1_zeros: basis has persistent_no_data
[OK] T2_increasing: trend=increasing
[OK] T2_increasing: confidence=medium
[OK] T3_decreasing: trend=decreasing
[OK] T4_stable: trend=stable  ← variance_ratio=0.0102 < 0.10
[OK] T4_stable: basis has mean
[OK] T5_mixed: trend=unknown
[OK] T6_high_conf: confidence=high
[OK] T7_ineligible_action: trend=unknown
[OK] T7_ineligible_simulation: trend=unknown
[OK] T7_no_pool: trend=unknown  ← تدهور سلس بدون DB
[OK] T8: intent eligibility sets correct
[OK] T9: confidence bands (3=low, 5=medium, 10=high)
[OK] T10: math helpers (_is_monotone_increasing, _is_monotone_decreasing, _variance_ratio)
[OK] T11: monotone tolerance (high-variance sequence with minor dip → increasing)
[OK] T12: output structure has all required keys {insight, trend, confidence, basis, engine, grounded}
[OK] T13: Arabic insight — non-empty, contains Arabic characters
```

**انعدام الأخطاء الساكنة**: `get_errors()` على جميع الملفات الأربعة المُعدَّلة → 0 أخطاء.

---

## ح) القيود والحدود المعروفة

| القيد | التأثير | القرار |
|---|---|---|
| **نافذة 7 أيام فقط** | اتجاهات أطول أمداً غير مرئية | مقصود — المرحلة 11أ للأمد القصير فقط |
| **لا ML** | لا يمكن كشف أنماط غير خطية | مقصود — نتائج حتمية قابلة للتفسير |
| **لا تحليل عبر النوايا** | سجلات `query` لا تُقارَن بـ `spatial_query` | مقصود — كل نية في نطاقها |
| **السجلات المنتهية الصلاحية (TTL)** | تُدرَج في تحليل الاتجاه حتى لو انتهى صلاحيتها للإعادة | مقصود — TTL يحكم الإعادة لا التحليل |
| **لا تنبؤ بأرقام مستقبلية** | المحرك يصف الماضي فقط | مقصود — لا اختراع |
| **`derive_sync` لا يتحقق من النية** | للاختبار فقط — `derive_async` هو المسار الإنتاجي | موثَّق |
| **حد 50 سجلاً في الاستعلام** | الاتجاهات كثيفة الاستخدام قد تُقتَطع | مناسب لنافذة 7 أيام |

---

## ط) قرار قبول المرحلة 11أ

### معايير القبول الأصلية والتحقق منها:

| المعيار | النتيجة |
|---|---|
| ✅ التحقق من استعداد سجلات التتبع التاريخية | مكتمل — الجدول جاهز، الفهارس مثالية |
| ✅ اشتقاق إشارات اتجاه قصيرة الأمد من سجلات حقيقية | مكتمل — T0-T5 حتمية بالكامل |
| ✅ إعادة "مجهول" عند عدم كفاية التاريخ | مكتمل — T0 + T5 |
| ✅ بسيطة وقابلة للتفسير ومستندة إلى السجلات | مكتمل — لا ML، لا LLM، قواعد صريحة |
| ✅ التنبؤ يستخدم سجلات تتبع المؤجر فقط | مكتمل — عزل هيكلي بـ `tenant_id = $1` |
| ✅ لا اختراع لأرقام مستقبلية | مكتمل — المحرك يصف الماضي فقط |
| ✅ LLM لا يشتق الاتجاه | مكتمل — القاعدة 9، حقل `engine` كشاهد |
| ✅ مخرجات منظمة: {insight, trend, confidence, basis} | مكتمل — T12 اختبار البنية |
| ✅ اختبارات التحقق | مكتمل — 45/45 ✅ |
| ✅ تقرير بالعربية | هذا التقرير |

### **الحكم: المرحلة 11أ مقبولة ومكتملة** ✅

المرحلة 11أ تُضيف أساساً تنبؤياً حتمياً، محافظاً، ومستنداً بالكامل إلى السجلات التاريخية الحقيقية. النظام جاهز للمرحلة 11ب (المحاكاة الافتراضية والتحليل السببي التنبؤي) عند الطلب.

---

*أُعِدَّ هذا التقرير تلقائياً بواسطة وكيل GitHub Copilot — المرحلة 11أ*
