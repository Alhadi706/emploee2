#!/usr/bin/env python3
"""
استعلام عن STAC collections المتاحة
"""

import os
import requests

def list_stac_collections():
    # المصادقة أولاً
    username = os.getenv('COPERNICUS_USERNAME')
    password = os.getenv('COPERNICUS_PASSWORD')
    
    auth_url = "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
    
    print("🔐 المصادقة...")
    auth_data = {
        "client_id": "cdse-public",
        "username": username,
        "password": password,
        "grant_type": "password",
    }
    
    auth_response = requests.post(auth_url, data=auth_data, timeout=30)
    if auth_response.status_code != 200:
        print(f"❌ فشلت المصادقة: {auth_response.status_code}")
        return
    
    token = auth_response.json().get("access_token")
    print(f"✅ نجحت المصادقة\n")
    
    # الحصول على collections
    stac_url = "https://catalogue.dataspace.copernicus.eu/stac"
    collections_url = f"{stac_url}/collections"
    
    print(f"📋 استعلام عن Collections المتاحة...")
    print(f"URL: {collections_url}\n")
    
    response = requests.get(collections_url, timeout=30)
    
    if response.status_code == 200:
        data = response.json()
        collections = data.get("collections", [])
        
        print(f"✅ عدد Collections: {len(collections)}\n")
        print("=" * 70)
        
        sentinel_collections = []
        for col in collections:
            col_id = col.get("id", "N/A")
            title = col.get("title", "N/A")
            description = col.get("description", "")[:100]
            
            if "SENTINEL" in col_id.upper() or "sentinel" in title.lower():
                sentinel_collections.append(col)
                print(f"\n🛰️  {col_id}")
                print(f"   📝 {title}")
                if description:
                    print(f"   📄 {description}...")
        
        print("\n" + "=" * 70)
        print(f"\n✅ Sentinel Collections: {len(sentinel_collections)}")
        
        if sentinel_collections:
            print("\n🎯 استخدم أحد هذه IDs:")
            for col in sentinel_collections:
                print(f"   - {col.get('id')}")
    else:
        print(f"❌ فشل الاستعلام: {response.status_code}")
        print(f"الرد: {response.text[:500]}")

if __name__ == "__main__":
    list_stac_collections()
