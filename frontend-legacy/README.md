# Digital Employees Frontend - Phase 22 MVP

نظام الذكاء البلدي المدعوم بالذكاء الاصطناعي - واجهة المستخدم الرسومية

## 🎯 المميزات

- **3 شاشات رئيسية:**
  - 🗺️ **الخريطة والتنبيهات**: عرض التنبيهات الحية على الخريطة (Tier 1/2/3)
  - 📊 **لوحة التحكم التنفيذية**: مؤشرات الصحة + أهم 3 إجراءات تحتاج موافقة
  - 🏛️ **لوحة الرقابة الوزارية**: تصنيف 12 جهة + خريطة إقليمية

- **تقنيات حديثة:**
  - React 18.3 + TypeScript 5.4 (Type-safe)
  - Vite 5.2 (⚡ Fast HMR)
  - Tailwind CSS 3.4 (Utility-first styling)
  - Leaflet 1.9 (Open-source maps)
  - Zustand 4.5 (Simple state management)
  - React Query 5.28 (Server state caching)

- **سيناريو العرض التوضيحي:**
  - حريق نشط في بلدية الخبر (27 فبراير 2026، 3:45 مساءً)
  - مدرسة 500م على بعد منطقة الريح (450 طالب)
  - قرارات فورية: ميزانية طوارئ 500K، إخلاء، مراكز إيواء
  - عرض 15 دقيقة: "من القمر الصناعي إلى القرار في 5 دقائق"

## 🚀 التثبيت والتشغيل

### المتطلبات:
```bash
Node.js >= 18.0.0
npm >= 9.0.0
```

### 1. تثبيت Dependencies:
```bash
cd /home/alhadi/digital_employees/frontend
npm install
```

### 2. تشغيل Dev Server:
```bash
npm run dev
```
سيعمل على: **http://localhost:3000**

### 3. بناء للإنتاج:
```bash
npm run build
npm run preview  # معاينة build
```

## 🔐 بيانات الدخول التجريبية

### رئيس البلدية (Executive Dashboard):
```
Username: mayor@alkhobar.gov.sa
Password: Demo2026!
الدور: تنفيذي (يصل إلى Executive + Map)
```

### الوزارة (Ministry Dashboard):
```
Username: ministry@moma.gov.sa
Password: Demo2026!
الدور: وزاري (يصل إلى Ministry + Map + Executive)
```

## 📁 هيكل المشروع

```
frontend/
├── src/
│   ├── components/           # React Components
│   │   ├── Layout.tsx        # Sidebar + Header
│   │   ├── HealthScoreCard.tsx
│   │   ├── ActionCard.tsx
│   │   └── EntityRankingTable.tsx
│   │
│   ├── pages/                # 3 Screens + Login
│   │   ├── LoginPage.tsx
│   │   ├── MapViewPage.tsx          # Screen 1: Map + Alerts
│   │   ├── ExecutiveDashboardPage.tsx  # Screen 2: Health + Actions
│   │   └── MinistryDashboardPage.tsx   # Screen 3: Regional + Rankings
│   │
│   ├── stores/               # Zustand State Management
│   │   └── authStore.ts      # Authentication state
│   │
│   ├── lib/                  # Utilities
│   │   ├── api.ts            # Axios client + API endpoints
│   │   └── utils.ts          # Helper functions
│   │
│   ├── data/                 # Demo Database
│   │   └── demoData.ts       # Al-Khobar fire scenario
│   │
│   ├── types/                # TypeScript Interfaces
│   │   └── index.ts
│   │
│   ├── App.tsx               # React Router setup
│   ├── main.tsx              # React entry point
│   ├── index.css             # Tailwind + global styles
│   └── vite-env.d.ts
│
├── public/                   # Static assets
├── index.html                # HTML entry (RTL)
├── package.json              # Dependencies
├── vite.config.ts            # Vite config (port 3000, API proxy)
├── tsconfig.json             # TypeScript config
├── tailwind.config.js        # Tailwind config (custom colors)
└── README.md
```

## 🔌 API Integration (Phase 20 Backend)

Frontend يتصل بـ **FastAPI Backend** على `http://localhost:8000` عبر Vite proxy:

```typescript
// vite.config.ts
server: {
  port: 3000,
  proxy: {
    '/api': {
      target: 'http://localhost:8000',
      changeOrigin: true,
    }
  }
}
```

### API Endpoints المستخدمة:

#### Executive Dashboard:
```
GET /api/dashboards/executive/health
GET /api/dashboards/executive/briefing?date=2026-02-27
POST /api/dashboards/executive/actions/{actionId}/approve
```

#### Ministry Dashboard:
```
GET /api/dashboards/ministry/overview
GET /api/dashboards/ministry/budget-comparison
POST /api/dashboards/ministry/allocate-budget
```

#### Alerts (Map View):
```
GET /api/alerts/active?org_id=2
GET /api/alerts/{alertId}
POST /api/alerts/{alertId}/acknowledge
```

**ملاحظة:** في النسخة التجريبية (Phase 22)، البيانات تأتي من `src/data/demoData.ts` (offline mode). لاستخدام Backend الحقيقي، قم بتبديل `demoData` بـ `apiClient` في الـ Pages.

## 🎨 نظام الألوان (Tailwind)

```javascript
// tailwind.config.js
colors: {
  primary: {     // Green (Healthy)
    50: '#F0FDF4',
    600: '#16A34A',
    700: '#15803D',
  },
  danger: {      // Red (Critical)
    50: '#FEF2F2',
    600: '#DC2626',
    700: '#B91C1C',
  },
  warning: {     // Yellow (Warning)
    50: '#FFFBEB',
    600: '#D97706',
    700: '#B45309',
  },
}
```

## 📊 سيناريو العرض التوضيحي (Demo Script)

### الخطوة 1: تسجيل الدخول (30 ثانية)
1. افتح **http://localhost:3000**
2. انقر على "👤 رئيس البلدية"
3. سجل الدخول (تلقائي)

### الخطوة 2: الخريطة + التنبيهات (3 دقائق)
1. شاشة Map View (افتراضية بعد Login)
2. أشر إلى **🔴 Marker الأحمر النابض** (حريق نشط)
3. انقر على Marker → Panel ينزلق من اليسار
4. اقرأ:
   - **الثقة: 95%** (من Sentinel-2 satellite)
   - **المنشآت المتأثرة:**
     - مدرسة الخليج (450 طالب، 500م)
     - حي سكني (200 شخص، 300م)
     - خزان مياه (5000 شخص، 1000م)
   - **الإجراءات الموصى بها:** 4 نقاط (إخلاء، دفاع مدني، ميزانية، مراكز إيواء)
5. أشر إلى **Bottom Bar:** 1 حرج، 1 عالي، 1 متوسط، 1 مكتمل

### الخطوة 3: لوحة التحكم التنفيذية (5 دقائق)
6. انقر على "لوحة التحكم التنفيذية ←" (أسفل الخريطة)
7. **مؤشرات الصحة (3 دوائر كبيرة):**
   - تشغيلي: 87% (أخضر) ↓ -5% بسبب الطوارئ
   - مالي: 76% (أصفر) - تحت الضغط
   - مخاطر: 85% (أخضر) ↓ -5% بسبب الحريق
   - **الإجمالي: 82.7%** (تحت الهدف 85%)
8. **أهم 3 إجراءات:**
   - **🔴 عاجل جداً:** طوارئ حريق (500K ريال، 15 دقيقة متبقية)
     - انقر على "الموافقة الفورية (موصى به)" → تأكيد
   - **🟠 عاجل:** مخالفة بناء (إصدار مذكرة، اليوم 5 مساءً)
   - **🟡 متوسط:** إعادة توزيع ميزانية (2.5M، غداً)
9. **ملخص يوم أمس:**
   - ✅ 12 أمر عمل مكتمل (67%)
   - ✅ 850K إيرادات (+12%)
   - ⚠️ 5 مشاريع متأخرة

### الخطوة 4: لوحة الرقابة الوزارية (5 دقائق)
10. سجل الخروج → Login بحساب الوزارة (`ministry@moma.gov.sa`)
11. **Summary Cards (أعلى):**
    - 12 جهة | المتوسط 78.2% (↓ تحت الهدف 85%)
    - 2 جهة حرجة
    - 68.7% استهلاك ميزانية (520M ريال)
12. **الخريطة الإقليمية (يسار):**
    - 12 دائرة ملونة (green/yellow/orange/red)
    - انقر على **الدائرة الحمراء** (#12 الخبر)
    - Popup: الخبر 82.7% (انخفاض بسبب الحريق)
13. **جدول التصنيفات (يمين):**
    - #1: الظهران 90.7% (✅ صحي)
    - #12: الخبر 82.7% (🔴 حرج) ← تأثر بالحريق
14. **تنبيه الجهات الحرجة:**
    - الدمام: 61.7%
    - الخبر: 82.7%
    - انقر على **"تخصيص ميزانية طوارئ (35M ريال)"**

### الخطوة 5: الختام (2 دقيقة)
15. أشر إلى **Timeline الكامل:**
    - 3:45 PM: قمر صناعي يكتشف حريق (99 ثانية)
    - 3:47 PM: رئيس البلدية يوافق على الميزانية (2 دقيقة)
    - 4:00 PM: الدفاع المدني في الموقع
    - 6:30 PM: الحريق مُطفأ ✅
    - **النتيجة: صفر ضحايا، 3 قرارات رئيسية في 5 دقائق**

16. **Value Proposition:**
    > "من القمر الصناعي إلى القرار في 5 دقائق، بدلاً من 5 ساعات. هذا هو الذكاء البلدي الحقيقي."

## 🧪 الاختبارات

### اختبار يدوي (Manual Testing):
```bash
# 1. User Flows
- ✅ Login (mayor + ministry)
- ✅ Navigation (Sidebar: Map → Executive → Ministry)
- ✅ Logout

# 2. Map View
- ✅ Markers appear (3 alerts)
- ✅ Click marker → Panel slides in
- ✅ Panel shows correct data
- ✅ Close panel (X button)

# 3. Executive Dashboard
- ✅ Health scores render (3 circular charts)
- ✅ Action cards show correct priority (red/orange/yellow)
- ✅ Approve button works (alert dialog)

# 4. Ministry Dashboard
- ✅ Map shows 12 municipalities
- ✅ Click circle → Popup with details
- ✅ Rankings table (12 rows)
- ✅ Critical entities alert (2 items)

# 5. Responsive
- ✅ Desktop (1920x1080) - optimal
- ⚠️ Tablet (1024x768) - usable
- ❌ Mobile (<768px) - not optimized (Phase 23)
```

## 🔧 استكشاف الأخطاء (Troubleshooting)

### مشكلة: `npm install` فشل
```bash
# حل: تأكد من Node.js >= 18
node --version  # يجب أن يكون 18.x أو أعلى
npm --version   # يجب أن يكون 9.x أو أعلى

# إذا قديم، قم بالتحديث:
nvm install 18
nvm use 18
```

### مشكلة: Leaflet markers لا تظهر
```bash
# حل: تأكد من تحميل Leaflet CSS في index.html
# (موجود بالفعل في السطر 7)
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
```

### مشكلة: TypeScript errors في IDE
```bash
# حل: Restart TypeScript Server في VS Code
Ctrl+Shift+P → "TypeScript: Restart TS Server"
```

### مشكلة: 401 Unauthorized عند استدعاء API
```bash
# سبب: Backend غير مشغّل أو Authentication مطلوبة
# حل 1: تأكد من Backend على localhost:8000
# حل 2: استخدم Demo Data (لا يحتاج Backend)
# في src/pages/*.tsx استبدل:
#   await executiveAPI.getHealth()
# بـ:
#   import { DEMO_HEALTH_SCORES } from '../data/demoData'
```

## 📦 التوزيع (Deployment)

### Option 1: Static Hosting (Vercel / Netlify)
```bash
npm run build
# dist/ folder → رفع إلى Vercel

# .env.production
VITE_API_URL=https://api.production.com
```

### Option 2: Docker
```dockerfile
FROM node:18-alpine
WORKDIR /app
COPY package*.json ./
RUN npm ci --production
COPY . .
RUN npm run build
RUN npm install -g serve
CMD ["serve", "-s", "dist", "-l", "3000"]
EXPOSE 3000
```

```bash
docker build -t digital-employees-frontend .
docker run -p 3000:3000 digital-employees-frontend
```

### Option 3: مع Backend (nginx)
```nginx
server {
  listen 80;
  server_name demo.digitalemployees.sa;

  # Frontend
  location / {
    root /var/www/frontend/dist;
    try_files $uri $uri/ /index.html;
  }

  # Backend (Phase 20 FastAPI)
  location /api {
    proxy_pass http://localhost:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
  }
}
```

## 🌍 دعم اللغة العربية (RTL)

- **HTML:** `<html lang="ar" dir="rtl">`
- **Tailwind:** Automatic RTL support (margin-right → margin-left)
- **Leaflet:** Custom CSS for RTL controls (في `index.css`)
- **Date Formatting:** `date-fns` مع `ar` locale

## 📜 الترخيص

هذا المشروع جزء من **Phase 22 Frontend MVP** لنظام الموظفون الرقميون.

## 🔗 روابط ذات صلة

- **Phase 20 Backend:** `/home/alhadi/digital_employees/backend/`
- **Phase 21 Strategy:** `PHASE_21_PRODUCTIZATION_DEMO_READINESS.md`
- **Demo Script:** `PHASE_21_DEMO_SCRIPT.md`
- **Pricing:** `PHASE_21_PRICING_COMPARISON.md`

## 🤝 المساهمة

للإبلاغ عن مشاكل أو اقتراحات تحسينات:
1. افتح issue في الـ repository
2. أو راسل الفريق الفني

---

**النسخة:** 1.0.0 (Phase 22)  
**آخر تحديث:** فبراير 2026  
**الحالة:** ✅ جاهز للعرض التوضيحي
