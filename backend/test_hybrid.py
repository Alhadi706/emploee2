#!/usr/bin/env python3
"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🧪 TEST HYBRID AI SYSTEM - اختبار النظام الهجين المتكامل
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose: اختبار شامل لجميع مكونات النظام الهجين
  - LLM Manager (Groq + DeepSeek)
  - SQL Engine
  - Report Generator
  - API Endpoints

Author: Digital Employees System
Created: 2026-03-17
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncio
import json
import sys
import os
from datetime import datetime

# إضافة المسار للمشروع
sys.path.append('/home/alhadi/digital_employees/backend')

# تحميل المتغيرات البيئية
from dotenv import load_dotenv
load_dotenv()

from ai_orchestrator.llm_manager import LLMManager
from ai_orchestrator.sql_engine import SQLEngine
from ai_orchestrator.report_generator import ReportGenerator


async def test_llm_manager():
    """اختبار مدير النماذج"""
    print("\n" + "="*60)
    print("📌 1. اختبار LLM Manager")
    print("="*60)
    
    llm = LLMManager()
    
    # عرض الحالة
    status = llm.get_status()
    print(f"\n🔍 حالة النماذج:")
    print(f"  • Groq: {status['groq']['available']} - {status['groq']['model']}")
    print(f"  • DeepSeek: {status['deepseek_local']['available']} - {status['deepseek_local']['model']}")
    
    # اختبار Groq
    try:
        print(f"\n🧪 اختبار Groq...")
        response = await llm.groq_generate("قل مرحباً بالعربية في جملة واحدة")
        print(f"  ✅ Groq: {response[:100]}...")
    except Exception as e:
        print(f"  ❌ Groq خطأ: {e}")
    
    # اختبار DeepSeek
    if llm.deepseek_available:
        try:
            print(f"\n🧪 اختبار DeepSeek المحلي...")
            response = await llm.deepseek_generate("قل مرحباً بالعربية في جملة واحدة")
            print(f"  ✅ DeepSeek: {response[:100]}...")
        except Exception as e:
            print(f"  ❌ DeepSeek خطأ: {e}")
    else:
        print(f"\n  ⚠️ DeepSeek غير متوفر (استخدم: ollama pull deepseek-r1)")


async def test_sql_engine():
    """اختبار محرك SQL"""
    print("\n" + "="*60)
    print("📌 2. اختبار SQL Engine")
    print("="*60)
    
    llm = LLMManager()
    sql = SQLEngine(llm)
    
    questions = [
        "كم عدد المشاريع؟",
        "أعطني أسماء آخر 3 مشاريع",
        "ما هو متوسط رواتب الموظفين؟",
        "كم موظف في قسم الموارد البشرية؟"
    ]
    
    for i, q in enumerate(questions, 1):
        print(f"\n🔹 سؤال {i}: {q}")
        try:
            result = await sql.ask(q)
            
            if result["success"]:
                print(f"  ✅ SQL: {result['sql'][:80]}...")
                print(f"  ✅ الرد: {result['answer'][:150]}...")
                print(f"  📊 عدد النتائج: {result['count']}")
            else:
                print(f"  ❌ خطأ: {result.get('error')}")
        except Exception as e:
            print(f"  ❌ استثناء: {e}")
        
        print("-" * 40)
        await asyncio.sleep(2)  # انتظار بين الطلبات


async def test_report_generator():
    """اختبار مولد التقارير"""
    print("\n" + "="*60)
    print("📌 3. اختبار Report Generator")
    print("="*60)
    
    llm = LLMManager()
    report_gen = ReportGenerator(llm)
    
    # اختبار 1: تقرير شامل
    print(f"\n🔹 اختبار 1: تقرير شامل")
    try:
        report = await report_gen.generate(
            topic="المشاريع النشطة في النظام",
            report_type="comprehensive"
        )
        print(f"  ✅ التقرير ({len(report)} حرف):")
        print(f"{report[:300]}...")
    except Exception as e:
        print(f"  ❌ خطأ: {e}")
    
    await asyncio.sleep(2)
    
    # اختبار 2: ملخص تنفيذي
    print(f"\n🔹 اختبار 2: ملخص تنفيذي")
    try:
        summary = await report_gen.generate(
            topic="أداء الموظفين",
            report_type="executive"
        )
        print(f"  ✅ الملخص ({len(summary)} حرف):")
        print(f"{summary}")
    except Exception as e:
        print(f"  ❌ خطأ: {e}")


async def test_api_endpoints():
    """اختبار API endpoints (يستدعي curl)"""
    print("\n" + "="*60)
    print("📌 4. اختبار API Endpoints")
    print("="*60)
    
    import subprocess
    
    base_url = "http://localhost:7860/api/v1/ai"
    
    # اختبار 1: Health Check
    print(f"\n🔹 اختبار 1: Health Check")
    try:
        result = subprocess.run(
            ["curl", "-s", f"{base_url}/health"],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            data = json.loads(result.stdout)
            print(f"  ✅ Status: {data.get('status')}")
            print(f"  ✅ Components: {data.get('components')}")
        else:
            print(f"  ❌ فشل الطلب")
    except Exception as e:
        print(f"  ❌ خطأ: {e}")
    
    # اختبار 2: /ask endpoint
    print(f"\n🔹 اختبار 2: /ask endpoint (SQL mode)")
    try:
        result = subprocess.run([
            "curl", "-s", "-X", "POST", f"{base_url}/ask",
            "-H", "Content-Type: application/json",
            "-d", json.dumps({"question": "كم عدد المشاريع؟", "mode": "sql"})
        ], capture_output=True, text=True, timeout=20)
        
        if result.returncode == 0:
            data = json.loads(result.stdout)
            print(f"  ✅ Success: {data.get('success')}")
            print(f"  ✅ Answer: {data.get('answer', '')[:150]}...")
            print(f"  ✅ Mode: {data.get('mode_used')}")
        else:
            print(f"  ❌ فشل الطلب")
    except Exception as e:
        print(f"  ❌ خطأ: {e}")
    
    # اختبار 3: /models endpoint
    print(f"\n🔹 اختبار 3: /models endpoint")
    try:
        result = subprocess.run(
            ["curl", "-s", f"{base_url}/models"],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            data = json.loads(result.stdout)
            print(f"  ✅ Models:")
            print(json.dumps(data, indent=2, ensure_ascii=False))
        else:
            print(f"  ❌ فشل الطلب")
    except Exception as e:
        print(f"  ❌ خطأ: {e}")


async def test_all():
    """تشغيل جميع الاختبارات"""
    print("\n" + "━"*60)
    print("🧪 بدء اختبار النظام الهجين المتكامل")
    print(f"📅 التاريخ: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("━"*60)
    
    # 1. اختبار LLM Manager
    await test_llm_manager()
    
    # 2. اختبار SQL Engine
    await test_sql_engine()
    
    # 3. اختبار Report Generator
    await test_report_generator()
    
    # 4. اختبار API Endpoints
    await test_api_endpoints()
    
    print("\n" + "━"*60)
    print("✅ اكتمل الاختبار!")
    print("━"*60)


if __name__ == "__main__":
    try:
        asyncio.run(test_all())
    except KeyboardInterrupt:
        print("\n⚠️ تم إيقاف الاختبار بواسطة المستخدم")
    except Exception as e:
        print(f"\n❌ خطأ عام: {e}")
        import traceback
        traceback.print_exc()
