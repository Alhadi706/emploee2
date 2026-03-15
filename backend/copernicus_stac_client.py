#!/usr/bin/env python3
"""
Copernicus Data Space STAC API Client
يستخدم OAuth2 + STAC لجلب صور Sentinel-2
"""

import os
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import json

class CopernicusDataSpaceClient:
    """
    عميل للاتصال بـ Copernicus Data Space الجديد
    يستخدم OAuth2 + STAC API
    """
    
    def __init__(self, username: str, password: str):
        self.username = username
        self.password = password
        self.access_token = None
        self.token_expiry = None
        
        # Copernicus Data Space endpoints
        self.auth_url = "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
        self.stac_url = "https://catalogue.dataspace.copernicus.eu/stac"
        
    def authenticate(self) -> bool:
        """
        الحصول على OAuth2 access token
        Returns: True إذا نجح، False إذا فشل
        """
        try:
            data = {
                "client_id": "cdse-public",
                "username": self.username,
                "password": self.password,
                "grant_type": "password",
            }
            
            response = requests.post(self.auth_url, data=data, timeout=30)
            
            if response.status_code == 200:
                token_data = response.json()
                self.access_token = token_data.get("access_token")
                expires_in = token_data.get("expires_in", 3600)
                self.token_expiry = datetime.now() + timedelta(seconds=expires_in)
                return True
            else:
                print(f"   ❌ فشل المصادقة: {response.status_code}")
                print(f"   الرد: {response.text[:200]}")
                return False
                
        except Exception as e:
            print(f"   ❌ خطأ في المصادقة: {e}")
            return False
    
    def _ensure_authenticated(self) -> bool:
        """التأكد من وجود token صالح"""
        if not self.access_token or not self.token_expiry:
            return self.authenticate()
        
        if datetime.now() >= self.token_expiry:
            return self.authenticate()
        
        return True
    
    def search_sentinel2(
        self,
        bbox: Tuple[float, float, float, float],
        start_date: str,
        end_date: str,
        max_cloud_cover: float = 20.0,
        limit: int = 100
    ) -> List[Dict]:
        """
        البحث عن صور Sentinel-2 باستخدام STAC
        
        Args:
            bbox: (min_lon, min_lat, max_lon, max_lat)
            start_date: "YYYY-MM-DD"
            end_date: "YYYY-MM-DD"
            max_cloud_cover: نسبة السحب القصوى (0-100)
            limit: عدد النتائج الأقصى
            
        Returns:
            قائمة بالصور المتاحة
        """
        try:
            # STAC search endpoint
            search_url = f"{self.stac_url}/search"
            
            # تجهيز الاستعلام
            query = {
                "collections": ["sentinel-2-l2a"],  # ✅ اسم collection الصحيح
                "bbox": list(bbox),
                "datetime": f"{start_date}T00:00:00Z/{end_date}T23:59:59Z",
                "limit": limit,
                "query": {
                    "eo:cloud_cover": {
                        "lte": max_cloud_cover
                    }
                }
            }
            
            headers = {"Content-Type": "application/json"}
            
            response = requests.post(
                search_url,
                json=query,
                headers=headers,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                features = result.get("features", [])
                return features
            else:
                print(f"   ❌ فشل البحث: {response.status_code}")
                print(f"   الرد: {response.text[:300]}")
                return []
                
        except Exception as e:
            print(f"   ❌ خطأ في البحث: {e}")
            return []
    
    def search_stac(
        self,
        collection: str,
        bbox: Tuple[float, float, float, float],
        datetime: str,
        limit: int = 100,
        additional_query: Dict = None
    ) -> List[Dict]:
        """
        بحث عام في STAC API (يدعم جميع المجموعات)
        
        Args:
            collection: اسم المجموعة (e.g., 'sentinel-1-grd')
            bbox: (min_lon, min_lat, max_lon, max_lat)
            datetime: نطاق زمني (ISO 8601)
            limit: عدد النتائج الأقصى
            additional_query: استعلامات إضافية
            
        Returns:
            قائمة بالصور المتاحة
        """
        try:
            search_url = f"{self.stac_url}/search"
            
            query_body = {
                "collections": [collection],
                "bbox": list(bbox),
                "datetime": datetime,
                "limit": limit
            }
            
            if additional_query:
                query_body["query"] = additional_query
            
            headers = {"Content-Type": "application/json"}
            
            response = requests.post(
                search_url,
                json=query_body,
                headers=headers,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                features = result.get("features", [])
                return features
            else:
                return []
                
        except Exception as e:
            return []
    
    def list_collections(self) -> List[str]:
        """
        الحصول على قائمة بجميع المجموعات المتاحة في STAC
        
        Returns:
            قائمة بأسماء المجموعات
        """
        try:
            collections_url = f"{self.stac_url}/collections"
            
            response = requests.get(collections_url, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                collections = result.get("collections", [])
                collection_ids = [c.get("id") for c in collections]
                return collection_ids
            else:
                return []
                
        except Exception as e:
            return []
    
    def get_image_metadata(self, feature: Dict) -> Dict:
        """
        استخراج معلومات الصورة من STAC feature
        """
        properties = feature.get("properties", {})
        
        return {
            "id": feature.get("id"),
            "datetime": properties.get("datetime"),
            "cloud_cover": properties.get("eo:cloud_cover", 0),
            "platform": properties.get("platform", "sentinel-2"),
            "instrument": properties.get("instruments", ["MSI"])[0],
            "bbox": feature.get("bbox"),
            "assets": feature.get("assets", {}),
            "geometry": feature.get("geometry")
        }
    
    def download_asset(
        self,
        asset_url: str,
        output_path: str,
        chunk_size: int = 8192
    ) -> bool:
        """
        تحميل ملف من STAC asset
        
        Args:
            asset_url: رابط الملف
            output_path: مسار الحفظ
            chunk_size: حجم القراءة
            
        Returns:
            True إذا نجح التحميل
        """
        if not self._ensure_authenticated():
            print("   ❌ فشلت المصادقة")
            return False
        
        try:
            headers = {
                "Authorization": f"Bearer {self.access_token}"
            }
            
            response = requests.get(
                asset_url,
                headers=headers,
                stream=True,
                timeout=300
            )
            
            if response.status_code == 200:
                os.makedirs(os.path.dirname(output_path), exist_ok=True)
                
                with open(output_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=chunk_size):
                        if chunk:
                            f.write(chunk)
                
                return True
            else:
                print(f"   ❌ فشل التحميل: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"   ❌ خطأ في التحميل: {e}")
            return False


def test_stac_api():
    """
    اختبار STAC API
    """
    print("=" * 70)
    print("اختبار Copernicus Data Space STAC API")
    print("=" * 70)
    
    # الحصول على الاعتمادات
    username = os.getenv('COPERNICUS_USERNAME')
    password = os.getenv('COPERNICUS_PASSWORD')
    
    if not username or not password:
        print("\n❌ الاعتمادات غير موجودة")
        return
    
    print(f"\n✅ الاعتمادات موجودة (username: {username[:3]}***)")
    
    # إنشاء العميل
    client = CopernicusDataSpaceClient(username, password)
    
    # المصادقة
    print("\n🔐 المصادقة...")
    if client.authenticate():
        print("   ✅ نجحت المصادقة")
        print(f"   Token expires: {client.token_expiry}")
    else:
        print("   ❌ فشلت المصادقة")
        return
    
    # البحث عن صور (أبو سليم، طرابلس)
    print("\n🔍 البحث عن صور Sentinel-2...")
    bbox = (13.1755, 32.8295, 13.1845, 32.8385)  # 1km x 1km
    end_date = datetime.now()
    start_date = end_date - timedelta(days=30)
    
    print(f"   المنطقة: أبو سليم، طرابلس")
    print(f"   الفترة: {start_date.strftime('%Y-%m-%d')} إلى {end_date.strftime('%Y-%m-%d')}")
    print(f"   السحب: < 20%")
    
    features = client.search_sentinel2(
        bbox=bbox,
        start_date=start_date.strftime('%Y-%m-%d'),
        end_date=end_date.strftime('%Y-%m-%d'),
        max_cloud_cover=20.0
    )
    
    print(f"\n✅ تم العثور على {len(features)} صورة")
    
    if len(features) > 0:
        print("\n📊 تفاصيل الصور:")
        for i, feature in enumerate(features[:5], 1):
            meta = client.get_image_metadata(feature)
            print(f"\n   صورة {i}:")
            print(f"      ID: {meta['id']}")
            print(f"      التاريخ: {meta['datetime']}")
            print(f"      السحب: {meta['cloud_cover']:.1f}%")
            print(f"      عدد Assets: {len(meta['assets'])}")
    
    return features


if __name__ == "__main__":
    test_stac_api()
