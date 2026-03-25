# 📋 دليل رفع الملفات المكانية - File Upload Guide

## ✅ الأنواع المدعومة / Supported File Types

### 1. ملفات جدولية / Tabular Files
- **Excel**: `.xlsx`, `.xls`
- **CSV**: `.csv`

**المتطلبات:**
- يجب أن يحتوي على أعمدة الإحداثيات:
  - أعمدة منفصلة: `lat`, `latitude`, `lon`, `longitude`, `x`, `y`
  - عمود مدمج: `coordinates`, `coord`, `موقع` (تنسيق: `lat,lon`)
  - أسماء عربية: `خط العرض`, `خط الطول`, `شماليات`, `شرقيات`

**مثال Excel/CSV:**
```
name,lat,lon,status
مدرسة النور,32.8872,13.1913,نشط
مستشفى الوحدة,32.1234,20.5678,صيانة
```

### 2. ملفات KML/KMZ
- **KML**: `.kml` (Google Earth format)
- **KMZ**: `.kmz` (KML مضغوط)

**المميزات:**
- ✅ استخراج تلقائي من ZIP
- ✅ حساب المسافات (Haversine)
- ✅ دعم LineString, Polygon, Point
- ✅ استخراج Properties
- ✅ تحليل جغرافي متقدم

**استخدامات شائعة:**
- خطوط الأنابيب
- الطرق
- الحدود الإدارية
- مسارات GPS

### 3. Shapefile
- **Shapefile**: `.shp` (داخل `.zip`)

**المتطلبات:**
- يجب أن يكون داخل ZIP يحتوي:
  - `.shp` (الأشكال)
  - `.shx` (الفهرس)
  - `.dbf` (البيانات)
  - `.prj` (نظام الإحداثيات - اختياري)

### 4. GeoJSON
- **GeoJSON**: `.geojson`, `.json`

**المميزات:**
- تنسيق قياسي لـ GIS
- يعمل مباشرة بدون معالجة

### 5. ملفات CAD
- **DXF**: `.dxf` (AutoCAD)

**الحالة:** قيد التطوير

### 6. ملفات GPS
- **GPX**: `.gpx` (GPS Exchange Format)

**استخدامات:**
- مسارات تتبع GPS
- نقاط الطريق
- المسارات

---

## 🔧 المحركات المستخدمة / Processing Engines

### 1. Tabular Engine (Excel/CSV)
**الملف:** `/backend/routers/gis_router.py`

**المعالجة:**
- قراءة Excel/CSV باستخدام Pandas
- اكتشاف تلقائي لأعمدة الإحداثيات
- دعم الأعمدة المدمجة
- تحويل UTM → WGS84 تلقائياً
- فحص حدود ليبيا

**التحقق من البيانات:**
- Libya Bounds: Lon(9.3-25.2°), Lat(19.5-33.2°)
- تحذيرات تلقائية للإحداثيات الخاطئة

### 2. KML/KMZ Parser
**الملف:** `/backend/brain/kml_kmz_parser.py`

**المميزات:**
- ✅ استخراج doc.kml من KMZ
- ✅ دعم namespaces متعددة
- ✅ حساب مسافات Haversine
- ✅ تحليل LineString lengths
- ✅ استخراج Placemarks مع Properties
- ✅ تحويل إلى GeoJSON

**الحسابات:**
- Total path length (km)
- Feature counts by type
- Bounding box
- Geographic center

### 3. Spatial Engine
**الملف:** `/backend/spatial_engine.py`

**المهام:**
- Shapefile processing (قريباً)
- DXF processing (قريباً)
- Libya coordinates validation

---

## 🚀 كيفية الاستخدام / How to Use

### من الواجهة (Frontend):
1. انقر على زر "رفع ملفات مكانية"
2. اختر ملف (Excel, CSV, KML, KMZ, etc.)
3. انتظر المعالجة
4. سيظهر الملف تلقائياً على الخريطة

### من API:
```bash
curl -X POST http://localhost:7860/gis/upload \
  -H "X-Tenant-ID: demo_tenant" \
  -F "file=@your_file.kmz" \
  -F "user_id=web_user" \
  -F "project_id=your_project_id"
```

**Response:**
```json
{
  "status": "success",
  "dataset_id": 123,
  "geojson": {...},
  "feature_count": 150,
  "summary": "...",
  "report_ar": "تحليل عربي...",
  "metadata": {...}
}
```

---

## ❌ الأخطاء الشائعة / Common Errors

### 1. "No valid features extracted"
**السبب:**
- KMZ لا يحتوي على أشكال صالحة
- الملف تالف

**الحل:**
- افتح الملف في Google Earth للتحقق
- تأكد من وجود Placemarks/LineStrings

### 2. "تعذر تحليل الإحداثيات"
**السبب:**
- أعمدة الإحداثيات مفقودة
- قيم غير صحيحة (نص بدلاً من أرقام)

**الحل:**
- تأكد من أسماء الأعمدة: `lat`, `lon`
- تحقق من القيم: يجب أن تكون أرقام

### 3. "Server returned non-JSON response"
**السبب:**
- خطأ في Backend
- الملف كبير جداً

**الحل:**
- تحقق من logs: `/backend/logs/`
- قلل حجم الملف

---

## 📊 التحليلات المتاحة / Available Analysis

### Backend يقوم تلقائياً بـ:
1. ✅ **حساب إحصائيات** (عدد المعالم، الطول الكلي)
2. ✅ **اكتشاف الفئات** (طرق، مدارس، مستشفيات)
3. ✅ **تحليل البنية التحتية**
4. ✅ **تقارير عربية + إنجليزية**
5. ✅ **حفظ في قاعدة البيانات** (PostgreSQL)
6. ✅ **فهرسة للبحث السريع**

---

## 🔒 الأمان / Security

- ✅ التحقق من نوع الملف
- ✅ حد أقصى لحجم الملف: 50 MB
- ✅ Sanitization لأسماء الملفات
- ✅ Tenant isolation

---

## 🛠️ التطوير المستقبلي / Future Development

### قيد التطوير:
- [ ] دعم كامل لـ Shapefile
- [ ] معالجة DXF (AutoCAD)
- [ ] استيراد من PostGIS
- [ ] تحويلات إحداثيات متقدمة
- [ ] دعم ملفات 3D (CityGML, 3D Tiles)

---

## 📞 الدعم / Support

إذا واجهتك مشكلة:
1. تحقق من Console في المتصفح (F12)
2. راجع Backend logs: `docker logs backend-container`
3. تأكد من صحة البيانات في الملف

---

**آخر تحديث:** 2026-03-19  
**الإصدار:** v2.0.0
