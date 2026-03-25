"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 REPORT GENERATOR - مولد التقارير الاحترافية
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose: توليد تقارير احترافية منظمة باستخدام AI
  - تقارير شاملة مع بيانات حقيقية
  - ملخصات تنفيذية
  - تنسيق احترافي بالعربية

Author: Digital Employees System
Created: 2026-03-17
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import logging
import json
from datetime import datetime
from typing import Optional, Dict, Any
from .llm_manager import LLMManager

logger = logging.getLogger(__name__)


class ReportGenerator:
    """مولد تقارير احترافية بالذكاء الاصطناعي"""
    
    def __init__(self, llm_manager: LLMManager):
        self.llm = llm_manager
        logger.info("✅ Report Generator جاهز")
    
    async def generate(
        self, 
        topic: str, 
        data: Optional[Dict[str, Any]] = None,
        report_type: str = "comprehensive"
    ) -> str:
        """
        توليد تقرير احترافي
        
        Args:
            topic: موضوع التقرير
            data: البيانات المتاحة (اختياري)
            report_type: نوع التقرير (comprehensive, executive, analytical)
        
        Returns:
            نص التقرير الكامل
        """
        
        if report_type == "comprehensive":
            return await self._generate_comprehensive_report(topic, data)
        elif report_type == "executive":
            return await self._generate_executive_summary(topic, data)
        elif report_type == "analytical":
            return await self._generate_analytical_report(topic, data)
        else:
            return await self._generate_comprehensive_report(topic, data)
    
    async def _generate_comprehensive_report(
        self, 
        topic: str, 
        data: Optional[Dict[str, Any]]
    ) -> str:
        """تقرير شامل ومفصل"""
        
        system_prompt = """أنت خبير تقارير محترف متخصص في كتابة التقارير الإدارية والتحليلية بالعربية الفصحى.

📋 هيكل التقرير المطلوب:
━━━━━━━━━━━━━━━━━━━━━━━━━━
# 📊 [عنوان التقرير]

**التاريخ:** [التاريخ الحالي]
**الجهة:** نظام الموظفين الرقميين

━━━━━━━━━━━━━━━━━━━━━━━━━━

## 📌 المقدمة
[نبذة مختصرة عن الموضوع والهدف من التقرير]

## 📊 التحليل والبيانات
[تحليل مفصل للبيانات المتوفرة]
- استخدم نقاط واضحة
- أضف أرقام محددة
- استخدم إيموجي مناسب

## 💡 الملاحظات الرئيسية
[أهم النقاط والاكتشافات]

## 🎯 التوصيات
[توصيات عملية قابلة للتنفيذ]

## 📝 الخاتمة
[ملخص نهائي وتوقعات]

━━━━━━━━━━━━━━━━━━━━━━━━━━

⚠️ مهم:
- استخدم الأرقام الحقيقية من البيانات المتوفرة
- اكتب بأسلوب احترافي وواضح
- استخدم تنسيق Markdown
- أضف إيموجي مناسب للسياق
"""
        
        if data:
            prompt = f"""
الموضوع: {topic}

البيانات المتاحة:
{json.dumps(data, ensure_ascii=False, indent=2)}

اكتب تقريراً شاملاً واحترافياً بناءً على هذه البيانات.
"""
        else:
            prompt = f"""
الموضوع: {topic}

اكتب تقريراً شاملاً واحترافياً عن هذا الموضوع.
(ملاحظة: لا توجد بيانات محددة متاحة، اكتب تقريراً عاماً)
"""
        
        try:
            report = await self.llm.smart_generate(
                prompt, 
                task_type="report", 
                system_prompt=system_prompt
            )
            
            # إضافة معلومات إضافية
            header = f"📅 **تم الإنشاء:** {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n"
            return header + report
            
        except Exception as e:
            logger.error(f"❌ خطأ في توليد التقرير: {e}")
            return f"❌ حدث خطأ في توليد التقرير: {str(e)}"
    
    async def _generate_executive_summary(
        self, 
        topic: str, 
        data: Optional[Dict[str, Any]]
    ) -> str:
        """ملخص تنفيذي مختصر"""
        
        system_prompt = """أنت خبير في كتابة الملخصات التنفيذية القصيرة والمركزة.

📋 الملخص التنفيذي يجب أن يتضمن:
1. **الهدف** (سطر واحد)
2. **النتائج الرئيسية** (3-5 نقاط)
3. **التوصيات الفورية** (2-3 نقاط)

⚠️ قواعد:
- لا تتجاوز 150 كلمة
- استخدم نقاط واضحة ومباشرة
- أضف أرقام محددة
- كن مختصراً ومفيداً
"""
        
        if data:
            prompt = f"""
الموضوع: {topic}
البيانات: {json.dumps(data, ensure_ascii=False, indent=2)}

اكتب ملخصاً تنفيذياً قصيراً ومركزاً (لا يزيد عن 150 كلمة).
"""
        else:
            prompt = f"اكتب ملخصاً تنفيذياً قصيراً عن: {topic}"
        
        try:
            summary = await self.llm.smart_generate(
                prompt, 
                task_type="polish", 
                system_prompt=system_prompt
            )
            
            return f"## 📌 ملخص تنفيذي\n\n{summary}"
            
        except Exception as e:
            logger.error(f"❌ خطأ في توليد الملخص: {e}")
            return f"❌ حدث خطأ في توليد الملخص: {str(e)}"
    
    async def _generate_analytical_report(
        self, 
        topic: str, 
        data: Optional[Dict[str, Any]]
    ) -> str:
        """تقرير تحليلي متعمق"""
        
        system_prompt = """أنت محلل بيانات خبير. اكتب تقارير تحليلية متعمقة.

📊 هيكل التقرير التحليلي:
1. **نظرة عامة على البيانات**
2. **الاتجاهات والأنماط**
3. **الانحرافات والشذوذات**
4. **التحليل المقارن**
5. **التوقعات والتطلعات**

⚠️ استخدم:
- مصطلحات تحليلية دقيقة
- أرقام ونسب مئوية
- مقارنات واضحة
- رسوم بيانية نصية إن أمكن
"""
        
        if data:
            prompt = f"""
الموضوع: {topic}

البيانات للتحليل:
{json.dumps(data, ensure_ascii=False, indent=2)}

قم بتحليل متعمق لهذه البيانات واستخراج الرؤى المهمة.
"""
        else:
            prompt = f"قم بتحليل متعمق لموضوع: {topic}"
        
        try:
            analysis = await self.llm.smart_generate(
                prompt, 
                task_type="report", 
                system_prompt=system_prompt
            )
            
            return f"## 🔍 تقرير تحليلي\n\n{analysis}"
            
        except Exception as e:
            logger.error(f"❌ خطأ في التحليل: {e}")
            return f"❌ حدث خطأ في التحليل: {str(e)}"
    
    async def generate_comparison(
        self, 
        topic: str, 
        data_a: Dict[str, Any], 
        data_b: Dict[str, Any],
        labels: tuple = ("المجموعة أ", "المجموعة ب")
    ) -> str:
        """تقرير مقارنة بين مجموعتين من البيانات"""
        
        system_prompt = f"""أنت خبير في التقارير المقارنة.

اكتب تقريراً يقارن بين {labels[0]} و {labels[1]}.

📊 يجب أن يتضمن التقرير:
1. جدول مقارنة واضح
2. نقاط القوة والضعف لكل مجموعة
3. الفروقات الرئيسية
4. التوصيات بناءً على المقارنة

استخدم تنسيق Markdown للجداول.
"""
        
        prompt = f"""
الموضوع: {topic}

{labels[0]}:
{json.dumps(data_a, ensure_ascii=False, indent=2)}

{labels[1]}:
{json.dumps(data_b, ensure_ascii=False, indent=2)}

اكتب تقرير مقارنة شامل.
"""
        
        try:
            comparison = await self.llm.smart_generate(
                prompt, 
                task_type="report", 
                system_prompt=system_prompt
            )
            
            return f"## ⚖️ تقرير مقارنة\n\n{comparison}"
            
        except Exception as e:
            logger.error(f"❌ خطأ في المقارنة: {e}")
            return f"❌ حدث خطأ في المقارنة: {str(e)}"
    
    async def generate_kpi_dashboard(self, data: Dict[str, Any]) -> str:
        """توليد لوحة مؤشرات أداء نصية"""
        
        system_prompt = """أنت خبير KPIs (مؤشرات الأداء الرئيسية).

اصنع لوحة مؤشرات نصية احترافية بتنسيق:

━━━━━━━━━━━━━━━━━━━━━━━━━━
## 📊 مؤشرات الأداء الرئيسية

### 🎯 المؤشر الأول
📈 **القيمة:** [رقم]
🎯 **الهدف:** [رقم]
✅ **الحالة:** [ممتاز/جيد/يحتاج تحسين]

[كرر للمؤشرات الأخرى]
━━━━━━━━━━━━━━━━━━━━━━━━━━

استخدم ألوان إيموجي:
- 🟢 ممتاز (فوق 90%)
- 🟡 جيد (70-90%)
- 🔴 يحتاج تحسين (أقل من 70%)
"""
        
        prompt = f"""
البيانات:
{json.dumps(data, ensure_ascii=False, indent=2)}

اصنع لوحة KPIs احترافية.
"""
        
        try:
            dashboard = await self.llm.smart_generate(
                prompt, 
                task_type="polish", 
                system_prompt=system_prompt
            )
            
            return dashboard
            
        except Exception as e:
            logger.error(f"❌ خطأ في KPI Dashboard: {e}")
            return f"❌ حدث خطأ في توليد لوحة المؤشرات: {str(e)}"
