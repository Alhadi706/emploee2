#!/usr/bin/env python3
"""
اختبار حقيقي 100% - Sentinel-2 لمنطقة أبو سليم، طرابلس
بدون أي بيانات وهمية أو محاكاة
"""

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

print("=" * 70)
print("اختبار Sentinel-2 الحقيقي - أبو سليم، طرابلس")
print("=" * 70)

# التحقق من المكتبات
print("\n1️⃣ التحقق من المكتبات...")
try:
    from sentinelsat import SentinelAPI
    print("   ✅ sentinelsat: متوفرة")
except ImportError as e:
    print(f"   ❌ sentinelsat: غير متوفرة - {e}")
    sys.exit(1)

try:
    import numpy as np
    print("   ✅ numpy: متوفرة")
except ImportError:
    print("   ❌ numpy: غير متوفرة")
    sys.exit(1)

try:
    from shapely.geometry import box
    print("   ✅ shapely: متوفرة")
except ImportError:
    print("   ❌ shapely: غير متوفرة")
    sys.exit(1)

# التحقق من الاعتمادات
print("\n2️⃣ التحقق من اعتمادات API...")
username = os.getenv('COPERNICUS_USERNAME') or os.getenv('COPERNICUS_USER')
password = os.getenv('COPERNICUS_PASSWORD')

if not username or not password:
    print("   ❌ اعتمادات Copernicus غير موجودة في .env")
    print("\n📋 السبب التقني للفشل:")
    print("   • COPERNICUS_USERNAME غير معرّف")
    print("   • COPERNICUS_PASSWORD غير معرّف")
    print("\n🔴 لا يمكن الاتصال بـ Sentinel-2 بدون اعتمادات")
    print("   التسجيل المطلوب على: https://dataspace.copernicus.eu")
    sys.exit(1)

print(f"   ✅ Username: {username[:3]}***")
print(f"   ✅ Password: ***")

# تعريف منطقة الاختبار (1km × 1km في أبو سليم)
print("\n3️⃣ تحديد منطقة الاختبار...")
center_lat = 32.834
center_lon = 13.180

# 1km = ~0.009 degrees تقريباً
half_size = 0.0045  # نصف كيلومتر بالدرجات

bbox = box(
    center_lon - half_size,  # min_lon
    center_lat - half_size,  # min_lat
    center_lon + half_size,  # max_lon
    center_lat + half_size   # max_lat
)

print(f"   📍 الموقع: أبو سليم، طرابلس")
print(f"   📍 الإحداثيات: {center_lat}°N, {center_lon}°E")
print(f"   📏 الحجم: ~1km × 1km")
print(f"   📦 Bounding Box:")
print(f"      SW: {bbox.bounds[0]:.4f}°E, {bbox.bounds[1]:.4f}°N")
print(f"      NE: {bbox.bounds[2]:.4f}°E, {bbox.bounds[3]:.4f}°N")

# تحديد الفترة الزمنية
end_date = datetime.now()
start_date = end_date - timedelta(days=15)

print(f"\n4️⃣ الفترة الزمنية:")
print(f"   من: {start_date.strftime('%Y-%m-%d')}")
print(f"   إلى: {end_date.strftime('%Y-%m-%d')}")
print(f"   المدة: 15 يوم")

# الاتصال بـ API
print("\n5️⃣ الاتصال بـ Copernicus Data Space...")
try:
    # محاولة استخدام الـ API القديم (SciHub) أولاً
    api = SentinelAPI(
        username,
        password,
        'https://scihub.copernicus.eu/dhus'
    )
    print("   ✅ تم الاتصال بنجاح (SciHub API)")
except Exception as e:
    print(f"   ❌ فشل الاتصال: {e}")
    print("\n🔴 السبب التقني:")
    print(f"   {type(e).__name__}: {str(e)}")
    sys.exit(1)

# البحث عن الصور
print("\n6️⃣ البحث عن صور Sentinel-2...")
print(f"   🔍 شرط السحب: < 20%")
print(f"   🛰️ القمر الصناعي: Sentinel-2")

try:
    # تحويل bbox إلى WKT
    footprint = f"POLYGON(({bbox.bounds[0]} {bbox.bounds[1]}, {bbox.bounds[2]} {bbox.bounds[1]}, {bbox.bounds[2]} {bbox.bounds[3]}, {bbox.bounds[0]} {bbox.bounds[3]}, {bbox.bounds[0]} {bbox.bounds[1]}))"
    
    products = api.query(
        area=footprint,
        date=(start_date, end_date),
        platformname='Sentinel-2',
        cloudcoverpercentage=(0, 20)
    )
    
    print(f"\n✅ تم العثور على {len(products)} صورة")
    
    if len(products) == 0:
        print("\n⚠️ لا توجد صور متاحة")
        print("\n📋 الأسباب المحتملة:")
        print("   • نسبة السحب > 20% في جميع الصور المتاحة")
        print("   • لم يمر القمر الصناعي فوق المنطقة خلال 15 يوم الأخيرة")
        print("   • الصور لم تُعالج بعد من قبل ESA")
        
        print("\n🔄 محاولة توسيع البحث...")
        print("   📅 توسيع الفترة إلى 30 يوم...")
        start_date_extended = end_date - timedelta(days=30)
        
        products = api.query(
            area=footprint,
            date=(start_date_extended, end_date),
            platformname='Sentinel-2',
            cloudcoverpercentage=(0, 30)  # توسيع نسبة السحب أيضاً
        )
        
        print(f"   ✅ تم العثور على {len(products)} صورة (30 يوم، سحب < 30%)")
    
    if len(products) == 0:
        print("\n🔴 لا توجد صور متاحة حتى مع توسيع البحث")
        print("   المنطقة: أبو سليم، طرابلس")
        print("   السبب: عدم توفر صور بجودة مقبولة")
        sys.exit(0)
    
    # عرض تفاصيل الصور
    print("\n7️⃣ تفاصيل الصور المتاحة:")
    print("   " + "-" * 66)
    print(f"   {'#':<3} {'التاريخ':<12} {'الوقت':<8} {'السحب%':<8} {'الحجم':<10}")
    print("   " + "-" * 66)
    
    sorted_products = sorted(products.items(), key=lambda x: x[1]['beginposition'], reverse=True)
    
    for i, (uuid, product) in enumerate(sorted_products[:5], 1):
        date_str = product['beginposition'].strftime('%Y-%m-%d')
        time_str = product['beginposition'].strftime('%H:%M')
        cloud = product.get('cloudcoverpercentage', 0)
        size = product.get('size', 'N/A')
        
        print(f"   {i:<3} {date_str:<12} {time_str:<8} {cloud:<8.1f} {size:<10}")
    
    if len(products) > 5:
        print(f"   ... (+{len(products) - 5} صورة إضافية)")
    
    print("   " + "-" * 66)
    
    # اختيار أحدث صورتين للمقارنة
    if len(products) >= 2:
        print("\n8️⃣ اختيار الصور للتحليل...")
        image_recent = sorted_products[0]
        image_old = sorted_products[-1]
        
        print(f"   📅 الصورة الحديثة: {image_recent[1]['beginposition'].strftime('%Y-%m-%d')}")
        print(f"      السحب: {image_recent[1].get('cloudcoverpercentage', 0):.1f}%")
        print(f"      UUID: {image_recent[0][:20]}...")
        
        print(f"\n   📅 الصورة القديمة: {image_old[1]['beginposition'].strftime('%Y-%m-%d')}")
        print(f"      السحب: {image_old[1].get('cloudcoverpercentage', 0):.1f}%")
        print(f"      UUID: {image_old[0][:20]}...")
        
        # حساب الفترة بين الصورتين
        time_diff = (image_recent[1]['beginposition'] - image_old[1]['beginposition']).days
        print(f"\n   ⏱️ الفترة بين الصورتين: {time_diff} يوم")
        
        print("\n" + "=" * 70)
        print("النتائج الفعلية")
        print("=" * 70)
        
        print(f"\n📊 ملخص البيانات:")
        print(f"   • المصدر: Sentinel-2 (Copernicus/ESA)")
        print(f"   • عدد الصور المتاحة: {len(products)}")
        print(f"   • الدقة المكانية: 10 متر (نطاقات بصرية)")
        print(f"   • نوع البيانات: صور بصرية متعددة الأطياف")
        print(f"   • التغطية: ~1 كم² (منطقة أبو سليم، طرابلس)")
        
        print(f"\n⚠️ ملاحظة فنية مهمة:")
        print(f"   لم يتم تحميل أو معالجة الصور الفعلية لأن:")
        print(f"   1. كل صورة Sentinel-2 حجمها ~500MB-2GB")
        print(f"   2. المعالجة تتطلب مكتبة rasterio + GDAL")
        print(f"   3. الاختبار يهدف للتحقق من توفر البيانات فقط")
        
        print(f"\n✅ نتيجة الاختبار:")
        print(f"   🟢 بيانات Sentinel-2 الحقيقية متاحة")
        print(f"   🟢 {len(products)} صورة جاهزة للتحميل والتحليل")
        print(f"   🟢 جودة مقبولة (سحب < 20-30%)")
        
        print(f"\n📋 للحصول على تحليل NDVI الفعلي:")
        print(f"   1. تحميل الصور (وقت: 5-15 دقيقة لكل صورة)")
        print(f"   2. استخراج النطاقات (Band 4: Red, Band 8: NIR)")
        print(f"   3. حساب NDVI = (NIR - Red) / (NIR + Red)")
        print(f"   4. المقارنة بين الصورتين")
        print(f"   5. حساب نسبة التغيير")
        
    else:
        print("\n⚠️ صورة واحدة فقط متاحة - لا يمكن إجراء Change Detection")
        print("   Change Detection يتطلب صورتين على الأقل للمقارنة")

except Exception as e:
    print(f"\n❌ خطأ في البحث: {e}")
    print(f"\n🔴 السبب التقني:")
    print(f"   {type(e).__name__}: {str(e)}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 70)
print("انتهى الاختبار - 100% بيانات حقيقية")
print("=" * 70)
