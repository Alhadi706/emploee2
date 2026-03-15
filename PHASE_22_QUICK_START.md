# 🚀 Phase 22 Frontend - Quick Start Guide

## ⚡ تشغيل سريع (3 دقائق)

### 1. تثبيت Dependencies:
```bash
cd /home/alhadi/digital_employees/frontend
npm install
```
⏱️ **الوقت المتوقع:** 5-10 دقائق (689MB تنزيل)

---

### 2. تشغيل Dev Server:
```bash
npm run dev
```

✅ **سيعمل على:** http://localhost:3000

---

### 3. تسجيل الدخول:

في صفحة Login، اختر أحد الحسابين:

#### 👤 حساب رئيس البلدية:
```
Username: mayor@alkhobar.gov.sa
Password: Demo2026!
```
**الوصول:** Executive Dashboard + Map View

#### 🏛️ حساب الوزارة:
```
Username: ministry@moma.gov.sa
Password: Demo2026!
```
**الوصول:** Ministry Dashboard + Executive + Map

---

## 🎬 سيناريو العرض التوضيحي (15 دقيقة)

### الخطوة 1: الخريطة والتنبيهات (3 دقائق)
1. سجل الدخول بحساب رئيس البلدية
2. ستفتح صفحة Map View تلقائياً
3. انقر على **🔴 Marker الأحمر** (حريق نشط)
4. اقرأ التفاصيل:
   - 🔥 حريق 2 هكتار، ثقة 95%
   - 🏫 مدرسة على بعد 500م (450 طالب)
   - ⚠️ إخلاء فوري موصى به
5. انقر على **"لوحة التحكم التنفيذية ←"** في الأسفل

### الخطوة 2: لوحة التحكم التنفيذية (5 دقائق)
6. شاهد **3 دوائر الصحة:**
   - تشغيلي: 87% (↓ -5%)
   - مالي: 76%
   - مخاطر: 85% (↓ -5%)
7. انتقل إلى **أهم 3 إجراءات:**
   - 🔴 حريق: 500K ريال (15 دقيقة متبقية)
   - انقر على **"الموافقة الفورية (موصى به)"**
   - سيظهر تأكيد: "✅ تم تنفيذ الإجراء"
8. اعرض **ملخص يوم أمس** (أسفل الصفحة)

### الخطوة 3: لوحة الرقابة الوزارية (5 دقائق)
9. سجل خروج → سجل دخول بحساب الوزارة
10. شاهد **Summary Cards:**
    - 12 جهة | 78.2% متوسط | 2 جهة حرجة
11. على **الخريطة:**
    - انقر على **الدائرة الحمراء** (#12 الخبر)
    - Popup: 82.7% (انخفاض بسبب الحريق)
12. في **جدول التصنيفات:**
    - #1: الظهران 90.7% ✅
    - #12: الخبر 82.7% 🔴
13. انقر على **"تخصيص ميزانية طوارئ (35M ريال)"**

### الخطوة 4: الختام (2 دقيقة)
14. ارجع إلى الخريطة (Sidebar → الخريطة والتنبيهات)
15. اشرح **Timeline:**
    - 3:45 PM: قمر صناعي يكتشف
    - 3:47 PM: رئيس بلدية يوافق (2 دقيقة)
    - 6:30 PM: حريق مُطفأ ✅
    - **النتيجة: صفر ضحايا**

---

## 🎯 Value Proposition (15 ثانية)

> **"من القمر الصناعي إلى القرار في 5 دقائق، بدلاً من 5 ساعات.  
> هذا هو الذكاء البلدي الحقيقي المدعوم بالذكاء الاصطناعي."**

**ROI:** 8,733% (52.4M وفرت - 0.6M تكلفة)

**السعر:** 300K - 3.6M ريال سنوياً (4 خطط SaaS)

---

## 🛠️ أوامر مفيدة

### بناء للإنتاج:
```bash
npm run build
```
**الناتج:** `dist/` folder (جاهز للرفع)

### معاينة Build:
```bash
npm run preview
```
**سيعمل على:** http://localhost:4173

### تنظيف Cache:
```bash
rm -rf node_modules package-lock.json
npm install
```

---

## ❗ استكشاف الأخطاء

### خطأ: "Cannot find module 'react'"
**الحل:**
```bash
npm install
```

### خطأ: Port 3000 مستخدم بالفعل
**الحل:**
```bash
# تغيير Port في vite.config.ts (سطر 13):
server: {
  port: 3001,  // بدلاً من 3000
}
```

### خطأ: Leaflet markers لا تظهر
**الحل:** موجود بالفعل في الكود (سطر 8-13 في MapViewPage.tsx)

### خطأ: TypeScript errors في VS Code
**الحل:**
```bash
# في VS Code:
Ctrl+Shift+P → "TypeScript: Restart TS Server"
```

---

## 📁 هيكل المشروع (مبسط)

```
frontend/
├── src/
│   ├── pages/               # 3 Screens + Login
│   │   ├── MapViewPage.tsx          (Screen 1)
│   │   ├── ExecutiveDashboardPage.tsx  (Screen 2)
│   │   └── MinistryDashboardPage.tsx   (Screen 3)
│   │
│   ├── components/          # UI Components
│   ├── data/                # Demo Database (Al-Khobar)
│   └── lib/                 # API client
│
├── package.json
└── vite.config.ts
```

---

## 🔗 ملفات مهمة

- **README.md** (400+ سطر): دليل كامل
- **PHASE_22_COMPLETION_REPORT.md** (300+ سطر): تقرير تفصيلي
- **PHASE_21_DEMO_SCRIPT.md**: سيناريو العرض (20 دقيقة)
- **PHASE_21_PRICING_COMPARISON.md**: جداول الأسعار

---

## ✅ Checklist قبل العرض

- [ ] `npm install` نجح (node_modules موجود)
- [ ] `npm run dev` يعمل (http://localhost:3000)
- [ ] تسجيل دخول Mayor ينجح
- [ ] تسجيل دخول Ministry ينجح
- [ ] الخريطة تظهر مع 3 markers
- [ ] Health scores تظهر (3 دوائر)
- [ ] Ministry map تظهر 12 دوائر
- [ ] لا توجد أخطاء في Console (F12)

---

## 🎉 جاهز للعرض!

**الوقت الإجمالي:** 15 دقيقة  
**النتيجة:** نظام عمل كامل من القمر الصناعي إلى القرار

**أي أسئلة؟** راجع README.md أو PHASE_22_COMPLETION_REPORT.md
