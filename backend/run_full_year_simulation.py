#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
محاكاة تشغيل لمدة سنة كاملة
Full Year Operational Simulation Executor
"""

import subprocess
import sys
from pathlib import Path

def main():
    print("=" * 80)
    print("محاكاة تشغيلية لمدة سنة كاملة مع إغلاق السنة المالية")
    print("Full Year Operational Simulation with Fiscal Year Closing")
    print("=" * 80)
    print()
    
    sql_file = "/tmp/simulation_full_year.sql"
    output_file = "/tmp/simulation_final_results.txt"
    
    # التحقق من وجود الملف
    if not Path(sql_file).exists():
        print(f"❌ خطأ: الملف غير موجود: {sql_file}")
        return 1
    
    print(f"📄 ملف المحاكاة: {sql_file}")
    print(f"📊 ملف النتائج: {output_file}")
    print()
    print("⏳ جاري تشغيل المحاكاة...")
    print("   - إنشاء المنظمة...")
    print("   - إنشاء 120 بئر، 40 خزان، 25 محطة ضخ، 640 أنبوب...")
    print("   - إنشاء 120 مشروع...")
    print("   - توليد 12,000عينة مياه، 1M قراءة مستشعر...")
    print("   - توليد 5,000 صيانة، 8,000 معاملة مالية...")
    print("   - إغلاق السنة المالية...")
    print()
    
    # تنفيذ المحاكاة
    cmd = [
        'sudo', '-u', 'postgres',
        'psql', '-p', '5433', '-d', 'digital_employees',
        '-f', sql_file
    ]
    
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            result = subprocess.run(
                cmd,
                stdout=f,
                stderr=subprocess.STDOUT,
                timeout=300  # 5 minutes timeout
            )
        
        print("✅ اكتملت المحاكاة!")
        print()
        print("=" * 80)
        print("📊 النتائج:")
        print("=" * 80)
        print()
        
        # قراءة وعرض النتائج
        with open(output_file, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
            
        # عرض آخر 100 سطر (التقرير النهائي)
        print("".join(lines[-100:]))
        
        print()
        print("=" * 80)
        print(f"✓ تم حفظ التقرير الكامل في: {output_file}")
        print(f"✓ عدد الأسطر: {len(lines)}")
        print("=" * 80)
        
        return result.returncode
        
    except subprocess.TimeoutExpired:
        print("❌ خطأ: انتهت مهلة التنفيذ (5 دقائق)")
        return 1
    except Exception as e:
        print(f"❌ خطأ: {e}")
        return 1

if __name__ == '__main__':
    sys.exit(main())
