#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
استخراج نتائج التحقق الموسع من قاعدة البيانات
Extract Extended Validation Results from Database
"""

import subprocess
import sys

def run_query(query):
    """تنفيذ استعلام SQL وإرجاع النتيجة"""
    cmd = [
        'sudo', '-u', 'postgres',
        'psql', '-p', '5433',
        '-d',  'digital_employees',
        '-c', query,
        '-A', '-t'  # Unaligned, tuples only
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        return result.stdout.strip()
    except Exception as e:
        return f"Error: {e}"

print("="*70)
print("📊 تقرير موجز - نتائج التحقق الموسع من المنصة")
print("    Extended Platform Validation - Summary Report")
print("="*70)
print()

# 1. الملخص العام
print("━━━━━━━━━━━━━━━━━━━━━━━")
print("📊 الملخص العام / General Summary")
print("━━━━━━━━━━━━━━━━━━━━━━━")
result = run_query("""
SELECT 
    COUNT(*) || '|' ||
    COUNT(*) FILTER (WHERE status = 'PASSED') || '|' ||
    COUNT(*) FILTER (WHERE status = 'FAILED') || '|' ||
    COUNT(*) FILTER (WHERE status = 'WARNING') || '|' ||
    ROUND(COUNT(*) FILTER (WHERE status = 'PASSED')::NUMERIC / NULLIF(COUNT(*), 0) * 100, 1)
FROM platform_validation.validation_results;
""")
if result and result != "Error":
    parts = result.split('|')
    if len(parts) >= 5:
        print(f"  إجمالي الاختبارات: {parts[0]}")
        print(f"  ✅ نجح: {parts[1]}")
        print(f"  ❌ فشل: {parts[2]}")
        print(f"  ⚠️  تحذير: {parts[3]}")
        print(f"  📈 نسبة النجاح: {parts[4]}%")
print()

# 2. حسب المرحلة
print("━━━━━━━━━━━━━━━━━━━━━━━")
print("🔍 النتائج حسب المرحلة / Results by Phase")
print("━━━━━━━━━━━━━━━━━━━━━━━")
result = run_query("""
SELECT 
    test_phase || '|' ||
    COUNT(*) || '|' ||
    COUNT(*) FILTER (WHERE status = 'PASSED') || '|' ||
    COUNT(*) FILTER (WHERE status = 'FAILED')
FROM platform_validation.validation_results
GROUP BY test_phase
ORDER BY test_phase;
""")
if result and result != "Error":
    for line in result.split('\n'):
        if line.strip():
            parts = line.split('|')
            if len(parts) >= 4:
                status = "✅" if parts[3] == '0' else "❌"
                print(f"  {status} {parts[0]}: {parts[1]} tests ({parts[2]} passed, {parts[3]} failed)")
print()

# 3. حسب المحرك
print("━━━━━━━━━━━━━━━━━━━━━━━")
print("🚀 النتائج حسب المحرك / Results by Engine")
print("━━━━━━━━━━━━━━━━━━━━━━━")
result = run_query("""
SELECT 
    COALESCE(engine_tested, 'N/A') || '|' || COUNT(*)
FROM platform_validation.validation_results
GROUP BY engine_tested
ORDER BY COUNT(*) DESC
LIMIT 15;
""")
if result and result != "Error":
    for line in result.split('\n'):
        if line.strip():
            parts = line.split('|')
            if len(parts) >= 2:
                print(f"  • {parts[0]}: {parts[1]} tests")
print()

# 4. الاختبارات الفاشلة
print("━━━━━━━━━━━━━━━━━━━━━━━")
print("❌ الاختبارات الفاشلة / Failed Tests")
print("━━━━━━━━━━━━━━━━━━━━━━━")
result = run_query("""
SELECT 
    test_phase || '|' || test_name || '|' || LEFT(COALESCE(error_message, 'No error'), 60)
FROM platform_validation.validation_results
WHERE status = 'FAILED'
ORDER BY tested_at DESC
LIMIT 10;
""")
if result and result != "Error":
    if result.strip():
        for line in result.split('\n'):
            if line.strip():
                parts = line.split('|')
                if len(parts) >= 3:
                    print(f"  ❌ {parts[0]} - {parts[1]}")
                    print(f"     Error: {parts[2]}")
    else:
        print("  ✅ لا توجد اختبارات فاشلة! / No failed tests!")
print()

# 5. بيانات الأقمار
print("━━━━━━━━━━━━━━━━━━━━━━━")
print("🛰️  بيانات الأقمار الصناعية / Satellite Data")
print("━━━━━━━━━━━━━━━━━━━━━━━")
result = run_query("SELECT COUNT(*) FROM satellite_data.sentinel2_scenes;")
print(f"  عدد المشاهد المستوردة: {result}")

result = run_query("""
SELECT scene_id || '|' || acquisition_date || '|' || cloud_coverage
FROM satellite_data.sentinel2_scenes
ORDER BY acquisition_date DESC
LIMIT 3;
""")
if result and result != "Error":
    for line in result.split('\n'):
        if line.strip():
            parts = line.split('|')
            if len(parts) >= 3:
                print(f"  📡 {parts[0][:40]}")
                print(f"     Date: {parts[1]}, Cloud: {parts[2]}%")
print()

# 6. اختبار الإجهاد
print("━━━━━━━━━━━━━━━━━━━━━━━")
print("🏋️  نتائج اختبار الإجهاد / Stress Test Results")
print("━━━━━━━━━━━━━━━━━━━━━━━")
result = run_query("""
SELECT 
    session_name || '|' || 
    COALESCE(total_operations::TEXT, '0') || '|' ||
    COALESCE(successful_operations::TEXT, '0') || '|' ||
    COALESCE(ROUND(avg_response_time_ms, 2)::TEXT, '0')
FROM stress_testing.test_sessions
WHERE total_operations IS NOT NULL
ORDER BY start_time DESC
LIMIT 8;
""")
if result and result != "Error":
    for line in result.split('\n'):
        if line.strip():
            parts = line.split('|')
            if len(parts) >= 4:
                success_rate = (float(parts[2]) / float(parts[1]) * 100) if float(parts[1]) > 0 else 0
                print(f"  🔹 {parts[0]}")
                print(f"     Operations: {parts[1]}, Success: {success_rate:.1f}%, Avg: {parts[3]}ms")
print()

# 7. تقارير الذكاء الاصطناعي
print("━━━━━━━━━━━━━━━━━━━━━━━")
print("🧠 تقارير الذكاء الاصطناعي / AI Reports")
print("━━━━━━━━━━━━━━━━━━━━━━━")
result = run_query("""
SELECT report_type || '|' || confidence_score
FROM ai_reports.brain_responses
ORDER BY generated_at DESC;
""")
if result and result != "Error":
    for line in result.split('\n'):
        if line.strip():
            parts = line.split('|')
            if len(parts) >= 2:
                print(f"  ✅ {parts[0]}: Confidence {parts[1]}%")
print()

# 8. درجة الاستعداد النهائية
print("━━━━━━━━━━━━━━━━━━━━━━━")
print("🎯 درجة الاستعداد النهائية / Final Readiness Score")
print("━━━━━━━━━━━━━━━━━━━━━━━")
result = run_query("""
SELECT 
    test_output->>'readiness_score' || '|' ||
    test_output->>'recommendation' || '|' ||
    status
FROM platform_validation.validation_results
WHERE test_name LIKE '%Readiness%'
ORDER BY tested_at DESC
LIMIT 1;
""")
if result and result != "Error":
    parts = result.split('|')
    if len(parts) >= 3:
        score = float(parts[0]) if parts[0] else 0
        print(f"  📊 الدرجة: {score}/100")
        print(f"  💡 التوصية: {parts[1]}")
        print(f"  📌 الحالة: {parts[2]}")
        print()
        if score >= 85:
            print("  ✅ النظام جاهز لتطوير الواجهات!")
            print("  ✅ System Ready for UI Development!")
        elif score >= 75:
            print("  ⚠️  النظام جاهز مع بعض الملاحظات")
            print("  ⚠️  System Ready with Some Notes")
        else:
            print("  ❌ يحتاج تحسينات قبل تطوير الواجهات")
            print("  ❌ Needs Improvements Before UI Development")

print()
print("="*70)
print("انتهى التقرير / Report Complete")
print("="*70)
