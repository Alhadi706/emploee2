#!/usr/bin/env python3
"""
اختبار حقيقي لمنطقة أبو سليم باستخدام STAC API
بيانات فعلية من 2024-2025 فقط
"""

import os
import sys
from datetime import datetime, timedelta
from copernicus_stac_client import CopernicusDataSpaceClient

def main():
    print("=" * 70)
    print("🛰️  اختبار حقيقي - منطقة أبو سليم، طرابلس")
    print("=" * 70)
    
    # الاعتمادات
    username = os.getenv('COPERNICUS_USERNAME')
    password = os.getenv('COPERNICUS_PASSWORD')
    
    if not username or not password:
        print("\n❌ الاعتمادات غير موجودة في .env")
        return False
    
    print(f"\n✅ الاعتمادات: {username[:3]}***")
    
    # إنشاء العميل
    client = CopernicusDataSpaceClient(username, password)
    
    # المصادقة
    print("\n🔐 المصادقة...")
    if not client.authenticate():
        print("   ❌ فشلت المصادقة")
        return False
    
    print("   ✅ نجحت المصادقة")
    
    # تحديد المنطقة: أبو سليم (1km × 1km)
    center_lat = 32.834
    center_lon = 13.180
    half_size = 0.0045  # ~1km
    
    bbox = (
        center_lon - half_size,  # min_lon
        center_lat - half_size,  # min_lat
        center_lon + half_size,  # max_lon
        center_lat + half_size   # max_lat
    )
    
    print(f"\n📍 المنطقة: أبو سليم، طرابلس")
    print(f"   الإحداثيات: {center_lat}°N, {center_lon}°E")
    print(f"   الحجم: ~1km × 1km")
    print(f"   BBox: {bbox}")
    
    # البحث عن صور (آخر 60 يوم من ديسمبر 2024)
    # استخدام تواريخ حقيقية من الماضي حيث البيانات متاحة
    end_date = "2024-12-31"
    start_date = "2024-11-01"
    
    print(f"\n🔍 البحث في الفترة: {start_date} إلى {end_date}")
    print(f"   السحب: < 20%")
    
    features = client.search_sentinel2(
        bbox=bbox,
        start_date=start_date,
        end_date=end_date,
        max_cloud_cover=20.0,
        limit=50
    )
    
    print(f"\n📊 النتيجة: {len(features)} صورة")
    
    if len(features) == 0:
        # نجرب بمنطقة أكبر
        print("\n⚠️  لم نجد صور بهذه المنطقة الصغيرة")
        print("   نجرب منطقة أكبر (5km × 5km)...")
        
        half_size_large = 0.0225  # ~5km
        bbox_large = (
            center_lon - half_size_large,
            center_lat - half_size_large,
            center_lon + half_size_large,
            center_lat + half_size_large
        )
        
        features = client.search_sentinel2(
            bbox=bbox_large,
            start_date=start_date,
            end_date=end_date,
            max_cloud_cover=30.0,  # نسمح بسحب أكثر
            limit=50
        )
        
        print(f"   📊 النتيجة: {len(features)} صورة")
    
    if len(features) > 0:
        print("\n" + "=" * 70)
        print("✅ تفاصيل الصور المتاحة")
        print("=" * 70)
        
        for i, feature in enumerate(features[:10], 1):
            meta = client.get_image_metadata(feature)
            print(f"\nصورة {i}:")
            print(f"  🆔 ID: {meta['id']}")
            print(f"  📅 التاريخ: {meta['datetime']}")
            print(f"  ☁️  السحب: {meta['cloud_cover']:.1f}%")
            print(f"  🛰️  المنصة: {meta['platform']}")
            print(f"  📦 Assets: {len(meta['assets'])}")
            
            # عرض أهم assets
            if meta['assets']:
                print(f"  📸 Bands متاحة:")
                for asset_name in list(meta['assets'].keys())[:5]:
                    print(f"     - {asset_name}")
        
        # حفظ النتائج
        print(f"\n💾 حفظ تفاصيل {len(features)} صورة...")
        import json
        output_file = "/home/alhadi/digital_employees/backend/abu_salim_images.json"
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(features, f, indent=2, ensure_ascii=False)
        
        print(f"   ✅ تم الحفظ: {output_file}")
        
        return True
    else:
        print("\n❌ لم نجد أي صور!")
        print("\nالأسباب المحتملة:")
        print("  1. البيانات لهذه المنطقة قد لا تكون متاحة بعد")
        print("  2. STAC API قد يحتاج collection ID مختلف")
        print("  3. المنطقة خارج تغطية Sentinel-2")
        
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
