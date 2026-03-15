"""
Satellite STAC Integration Layer
يربط Copernicus STAC API مع خوارزميات Change Detection الموجودة
"""

import os
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from pathlib import Path

from copernicus_stac_client import CopernicusDataSpaceClient
from satellite_change_detection import (
    SatelliteImage,
    NDVIChangeDetector,
    NDWIChangeDetector,
    NBRChangeDetector,
    ChangeDetectionEngine
)

logger = logging.getLogger(__name__)


class STACIntegrationEngine:
    """
    محرك التكامل بين STAC API وخوارزميات Change Detection
    """
    
    def __init__(self, username: str = None, password: str = None):
        """
        تهيئة المحرك
        """
        # اعتمادات من .env إذا لم تُمرَّر
        self.username = username or os.getenv('COPERNICUS_USERNAME')
        self.password = password or os.getenv('COPERNICUS_PASSWORD')
        
        if not self.username or not self.password:
            raise ValueError("Copernicus credentials not found")
        
        # إنشاء STAC client
        self.stac_client = CopernicusDataSpaceClient(self.username, self.password)
        
        # إنشاء change detectors
        self.ndvi_detector = NDVIChangeDetector()
        self.ndwi_detector = NDWIChangeDetector()
        self.nbr_detector = NBRChangeDetector()
        self.change_engine = ChangeDetectionEngine()
        
        logger.info("STAC Integration Engine initialized")
    
    def search_images_for_area(
        self,
        lat: float,
        lon: float,
        radius_km: float,
        start_date: str,
        end_date: str,
        max_cloud_cover: float = 20.0
    ) -> List[Dict]:
        """
        البحث عن صور لمنطقة محددة
        
        Args:
            lat: خط العرض
            lon: خط الطول
            radius_km: نصف قطر المنطقة (كم)
            start_date: تاريخ البداية "YYYY-MM-DD"
            end_date: تاريخ النهاية "YYYY-MM-DD"
            max_cloud_cover: نسبة السحب القصوى
            
        Returns:
            قائمة features من STAC
        """
        # حساب bbox من نقطة ونصف قطر
        # تقريب: 1 درجة ≈ 111 كم
        km_per_degree = 111.0
        degrees_offset = radius_km / km_per_degree
        
        bbox = (
            lon - degrees_offset,  # min_lon
            lat - degrees_offset,  # min_lat
            lon + degrees_offset,  # max_lon
            lat + degrees_offset   # max_lat
        )
        
        logger.info(f"Searching for images: {lat}, {lon} ±{radius_km}km")
        logger.info(f"Date range: {start_date} to {end_date}")
        
        # المصادقة
        if not self.stac_client.authenticate():
            logger.error("Authentication failed")
            return []
        
        # البحث
        features = self.stac_client.search_sentinel2(
            bbox=bbox,
            start_date=start_date,
            end_date=end_date,
            max_cloud_cover=max_cloud_cover,
            limit=100
        )
        
        logger.info(f"Found {len(features)} images")
        return features
    
    def convert_stac_to_satellite_image(self, feature: Dict) -> SatelliteImage:
        """
        تحويل STAC feature إلى SatelliteImage object
        """
        from satellite_change_detection import SatelliteSource
        from shapely.geometry import shape
        
        props = feature.get('properties', {})
        
        # استخراج التاريخ
        datetime_str = props.get('datetime', '')
        if datetime_str:
            acquisition_date = datetime.fromisoformat(datetime_str.replace('Z', '+00:00'))
        else:
            acquisition_date = datetime.now()
        
        # تحويل geometry إلى Polygon
        geom = feature.get('geometry')
        if geom:
            polygon = shape(geom)
        else:
            # polygon افتراضي صغير
            from shapely.geometry import Polygon as ShapelyPolygon
            polygon = ShapelyPolygon([(0, 0), (0, 0.01), (0.01, 0.01), (0.01, 0)])
        
        # إنشاء SatelliteImage بالمعاملات الصحيحة
        img = SatelliteImage(
            id=None,  # سنضيفه لاحقاً من قاعدة البيانات
            source=SatelliteSource.SENTINEL2,
            acquisition_date=acquisition_date,
            cloud_coverage=props.get('eo:cloud_cover', 0.0),
            geometry=polygon,
            bands={'B02': 'Blue', 'B03': 'Green', 'B04': 'Red', 'B08': 'NIR'},
            resolution_m=10.0,
            download_url=feature.get('assets', {}).get('B04_10m', {}).get('href'),
            local_path=None,
            metadata={
                'stac_id': feature.get('id'),
                'platform': props.get('platform'),
                'instruments': props.get('instruments', [])
            }
        )
        
        return img
    
    def analyze_area_change(
        self,
        lat: float,
        lon: float,
        radius_km: float = 1.0,
        days_lookback: int = 30,
        analysis_type: str = "ndvi"
    ) -> Dict:
        """
        تحليل التغييرات لمنطقة محددة
        
        Args:
            lat, lon: الإحداثيات
            radius_km: نصف قطر المنطقة
            days_lookback: عدد الأيام للبحث في الماضي
            analysis_type: نوع التحليل (ndvi, ndwi, nbr)
            
        Returns:
            نتائج التحليل
        """
        # تحديد الفترة الزمنية
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days_lookback)
        
        # البحث عن صور
        features = self.search_images_for_area(
            lat=lat,
            lon=lon,
            radius_km=radius_km,
            start_date=start_date.strftime('%Y-%m-%d'),
            end_date=end_date.strftime('%Y-%m-%d'),
            max_cloud_cover=20.0
        )
        
        if len(features) < 2:
            return {
                'success': False,
                'error': f'Need at least 2 images, found {len(features)}',
                'images_found': len(features)
            }
        
        # ترتيب حسب التاريخ
        features_sorted = sorted(
            features,
            key=lambda f: f['properties'].get('datetime', '')
        )
        
        # اختيار أول وآخر صورة
        feature_before = features_sorted[0]
        feature_after = features_sorted[-1]
        
        # تحويل إلى SatelliteImage
        img_before = self.convert_stac_to_satellite_image(feature_before)
        img_after = self.convert_stac_to_satellite_image(feature_after)
        
        # ملاحظة: في بيئة الإنتاج الكاملة، نحتاج تحميل bands الفعلية
        # هنا نستخدم metadata فقط
        
        result = {
            'success': True,
            'analysis_type': analysis_type,
            'location': {'lat': lat, 'lon': lon, 'radius_km': radius_km},
            'images_found': len(features),
            'image_before': {
                'id': img_before.metadata.get('stac_id', 'N/A'),
                'date': img_before.acquisition_date.strftime('%Y-%m-%d'),
                'cloud_cover': img_before.cloud_coverage
            },
            'image_after': {
                'id': img_after.metadata.get('stac_id', 'N/A'),
                'date': img_after.acquisition_date.strftime('%Y-%m-%d'),
                'cloud_cover': img_after.cloud_coverage
            },
            'days_between': (img_after.acquisition_date - img_before.acquisition_date).days,
            'note': 'Full NDVI calculation requires downloading and processing bands with rasterio'
        }
        
        return result
    
    def generate_intelligence_report(
        self,
        lat: float,
        lon: float,
        location_name: str,
        radius_km: float = 1.0,
        days_lookback: int = 30
    ) -> str:
        """
        توليد تقرير ذكاءمنطقة شامل
        
        Returns:
            تقرير بصيغة Markdown
        """
        logger.info(f"Generating intelligence report for {location_name}")
        
        # تحليل NDVI
        ndvi_result = self.analyze_area_change(
            lat=lat,
            lon=lon,
            radius_km=radius_km,
            days_lookback=days_lookback,
            analysis_type='ndvi'
        )
        
        if not ndvi_result.get('success'):
            return f"# فشل التحليل\n\n{ndvi_result.get('error', 'Unknown error')}"
        
        # بناء التقرير
        report = f"""# تقرير ذكاء المنطقة - {location_name}

**التاريخ**: {datetime.now().strftime('%Y-%m-%d %H:%M')}  
**الموقع**: {lat}°N, {lon}°E  
**منطقة التحليل**: {radius_km} كم  
**المصدر**: Copernicus Sentinel-2

---

## 📊 ملخص البيانات

- **عدد الصور المتاحة**: {ndvi_result['images_found']}
- **الفترة الزمنية**: {days_lookback} يوم

### الصورة الأولى:
- **التاريخ**: {ndvi_result['image_before']['date']}
- **السحب**: {ndvi_result['image_before']['cloud_cover']:.1f}%
- **ID**: `{ndvi_result['image_before']['id']}`

### الصورة الأخيرة:
- **التاريخ**: {ndvi_result['image_after']['date']}
- **السحب**: {ndvi_result['image_after']['cloud_cover']:.1f}%
- **ID**: `{ndvi_result['image_after']['id']}`

### الفترة بين الصورتين:
- **{ndvi_result['days_between']} يوم**

---

## ✅ حالة النظام

- ✅ **الاتصال بـ STAC API**: نشط
- ✅ **البحث عن الصور**: ناجح
- ✅ **بيانات وصفية**: كاملة
- ⏳ **معالجة الصور الكاملة**: تحتاج rasterio

---

## 📋 ملاحظات

{ndvi_result.get('note', '')}

**لتفعيل التحليل الكامل**:
```bash
pip install rasterio GDAL
```

---

*تم التوليد تلقائياً من نظام Digital Employees Intelligence*
"""
        
        return report


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# EXAMPLE USAGE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

if __name__ == "__main__":
    # اختبار
    print("🚀 اختبار STAC Integration Engine\n")
    
    engine = STACIntegrationEngine()
    
    # تحليل منطقة أبو سليم
    report = engine.generate_intelligence_report(
        lat=32.834,
        lon=13.180,
        location_name="أبو سليم، طرابلس",
        radius_km=1.0,
        days_lookback=60
    )
    
    print(report)
    
    # حفظ التقرير
    output_file = "/home/alhadi/digital_employees/backend/STAC_INTEGRATION_TEST_REPORT.md"
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"\n✅ تم حفظ التقرير: {output_file}")
