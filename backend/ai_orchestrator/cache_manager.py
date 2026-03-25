"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
💾 CACHE MANAGER - إدارة التخزين المؤقت الذكي
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose: تخزين مؤقت ذكي للأسئلة والأجوبة:
  - توفير تكلفة API (نفس السؤال = نفس الجواب من الذاكرة)
  - تسريع الردود (من milliseconds بدلاً من ثوانٍ)
  - دعم TTL (انتهاء صلاحية المحتوى)

Author: Digital Employees System
Created: 2026-03-17
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import hashlib
import json
import logging
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
from collections import OrderedDict

logger = logging.getLogger(__name__)


class CacheManager:
    """
    مدير التخزين المؤقت مع TTL و LRU eviction
    
    الميزات:
    - 🔑 Hash-based caching (MD5)
    - ⏰ TTL (Time To Live) - انتهاء صلاحية تلقائي
    - 🗑️ LRU eviction (الأقدم استخداماً يُحذف أولاً)
    - 📊 إحصائيات (hits, misses, hit_rate)
    """
    
    def __init__(self, max_size: int = 1000, ttl_seconds: int = 3600):
        """
        Args:
            max_size: الحد الأقصى لعدد العناصر في الذاكرة
            ttl_seconds: مدة صلاحية العنصر بالثواني (افتراضي: 1 ساعة)
        """
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        
        # استخدام OrderedDict للـ LRU eviction
        self.cache: OrderedDict[str, Dict[str, Any]] = OrderedDict()
        
        # إحصائيات
        self.hits = 0
        self.misses = 0
        
        logger.info(f"✅ Cache Manager initialized: max_size={max_size}, ttl={ttl_seconds}s")
    
    def _generate_key(self, question: str, mode: str = "auto", context: Optional[Dict] = None) -> str:
        """
        توليد مفتاح hash فريد للسؤال
        
        Args:
            question: السؤال
            mode: الوضع (auto, sql, chat, report)
            context: سياق إضافي
        
        Returns:
            MD5 hash string
        """
        # دمج جميع العوامل المؤثرة في مفتاح واحد
        key_data = {
            "question": question.strip().lower(),  # تجاهل الحالة والمسافات الزائدة
            "mode": mode,
            "context": context or {}
        }
        
        key_string = json.dumps(key_data, ensure_ascii=False, sort_keys=True)
        hash_key = hashlib.md5(key_string.encode('utf-8')).hexdigest()
        
        return hash_key
    
    def _is_expired(self, cached_item: Dict[str, Any]) -> bool:
        """
        التحقق من انتهاء صلاحية العنصر
        
        Args:
            cached_item: العنصر المخزن
        
        Returns:
            True إذا انتهت صلاحيته
        """
        cached_time = datetime.fromisoformat(cached_item["cached_at"])
        expiry_time = cached_time + timedelta(seconds=self.ttl_seconds)
        
        return datetime.now() > expiry_time
    
    def get(self, question: str, mode: str = "auto", context: Optional[Dict] = None) -> Optional[Dict[str, Any]]:
        """
        جلب نتيجة من الذاكرة المؤقتة
        
        Args:
            question: السؤال
            mode: الوضع
            context: سياق إضافي
        
        Returns:
            النتيجة المخزنة أو None إذا لم توجد/انتهت صلاحيتها
        """
        key = self._generate_key(question, mode, context)
        
        # التحقق من وجود العنصر
        if key not in self.cache:
            self.misses += 1
            logger.debug(f"❌ Cache MISS: {question[:50]}...")
            return None
        
        cached_item = self.cache[key]
        
        # التحقق من انتهاء الصلاحية
        if self._is_expired(cached_item):
            logger.debug(f"⏰ Cache EXPIRED: {question[:50]}...")
            del self.cache[key]
            self.misses += 1
            return None
        
        # نقل العنصر إلى النهاية (LRU - آخر استخدام)
        self.cache.move_to_end(key)
        
        self.hits += 1
        logger.info(f"✅ Cache HIT: {question[:50]}... (saved API call!)")
        
        return cached_item["data"]
    
    def set(self, question: str, data: Dict[str, Any], mode: str = "auto", context: Optional[Dict] = None):
        """
        تخزين نتيجة في الذاكرة المؤقتة
        
        Args:
            question: السؤال
            data: البيانات المراد تخزينها
            mode: الوضع
            context: سياق إضافي
        """
        key = self._generate_key(question, mode, context)
        
        # إزالة الأقدم إذا تجاوزنا الحد الأقصى (LRU eviction)
        if len(self.cache) >= self.max_size:
            oldest_key = next(iter(self.cache))
            logger.debug(f"🗑️ Cache EVICT (max size reached): {oldest_key}")
            del self.cache[oldest_key]
        
        # تخزين العنصر مع الوقت
        self.cache[key] = {
            "data": data,
            "cached_at": datetime.now().isoformat(),
            "question": question[:100]  # للتوثيق فقط
        }
        
        logger.debug(f"💾 Cache SET: {question[:50]}...")
    
    def clear(self):
        """مسح جميع المحتويات من الذاكرة المؤقتة"""
        size = len(self.cache)
        self.cache.clear()
        logger.info(f"🗑️ Cache CLEARED: {size} items removed")
    
    def get_stats(self) -> Dict[str, Any]:
        """
        الحصول على إحصائيات الذاكرة المؤقتة
        
        Returns:
            {
                "size": عدد العناصر,
                "hits": عدد الـ hits,
                "misses": عدد الـ misses,
                "hit_rate": نسبة الـ hit (0-1),
                "max_size": الحد الأقصى
            }
        """
        total_requests = self.hits + self.misses
        hit_rate = self.hits / total_requests if total_requests > 0 else 0.0
        
        return {
            "size": len(self.cache),
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate": round(hit_rate, 3),
            "max_size": self.max_size,
            "ttl_seconds": self.ttl_seconds
        }
    
    def remove_expired(self):
        """
        إزالة جميع العناصر منتهية الصلاحية
        
        Returns:
            عدد العناصر المحذوفة
        """
        expired_keys = []
        
        for key, item in self.cache.items():
            if self._is_expired(item):
                expired_keys.append(key)
        
        for key in expired_keys:
            del self.cache[key]
        
        if expired_keys:
            logger.info(f"🗑️ Removed {len(expired_keys)} expired items")
        
        return len(expired_keys)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Global instance
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# Instance عالمية (يمكن استبدالها بـ Redis لاحقاً)
cache_manager = CacheManager(max_size=1000, ttl_seconds=3600)
