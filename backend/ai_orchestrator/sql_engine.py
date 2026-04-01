"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔍 SQL ENGINE - محرك SQL ذكي مع تكامل LLM
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose: تحويل الأسئلة الطبيعية إلى SQL وتنفيذها بأمان
  - تحويل نص → SQL باستخدام Groq
  - التحقق من الأمان
  - تنفيذ وتنسيق النتائج

Author: Digital Employees System
Created: 2026-03-17
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import os
import logging
import asyncpg
import re
import json
import asyncio
from datetime import date, datetime
from decimal import Decimal
from typing import Optional, Dict, List, Any
from .llm_manager import LLMManager

logger = logging.getLogger(__name__)


class DateTimeEncoder(json.JSONEncoder):
    """Custom JSON encoder لمعالجة التواريخ والأرقام العشرية"""
    def default(self, obj):
        if isinstance(obj, (date, datetime)):
            return obj.isoformat()
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)


class SQLEngine:
    """محرك SQL ذكي مع تكامل LLM"""
    
    def __init__(self, llm_manager: LLMManager):
        self.llm = llm_manager
        
        # اتصال قاعدة البيانات
        self.db_config = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'port': int(os.getenv('DB_PORT', '5433')),
            'database': os.getenv('DB_NAME', 'digital_employees'),
            'user': os.getenv('DB_USER', 'digital'),
            'password': os.getenv('DB_PASSWORD', 'DigitalPass2026!')
        }
        
        # كلمات ممنوعة (مع word boundaries)
        self.blocked_keywords = [
            'drop', 'delete', 'update', 'insert', 'alter', 
            'create', 'truncate', 'grant', 'revoke', 'execute'
        ]
        
        # وصف قاعدة البيانات (سيتم تحديثه ديناميكياً)
        self.db_schema_description = None
        
        logger.info(f"✅ SQL Engine جاهز: {self.db_config['host']}:{self.db_config['port']}")
    
    async def introspect_schema(self) -> str:
        """
        🔍 فحص Schema ديناميكياً من قاعدة البيانات
        
        Returns:
            وصف Schema بالعربية للـ LLM
        """
        try:
            conn = await self.connect()
            
            # استعلام الجداول والأعمدة من information_schema
            query = """
                SELECT 
                    table_name,
                    column_name,
                    data_type,
                    is_nullable
                FROM information_schema.columns
                WHERE table_schema = 'workspace'
                ORDER BY table_name, ordinal_position
            """
            
            rows = await conn.fetch(query)
            
            if not rows:
                logger.warning("⚠️ لم يتم العثور على جداول في workspace schema")
                await conn.close()
                return self._get_fallback_schema()
            
            # تنظيم البيانات حسب الجدول
            tables = {}
            for row in rows:
                table_name = row['table_name']
                if table_name not in tables:
                    tables[table_name] = []
                
                tables[table_name].append({
                    'column': row['column_name'],
                    'type': row['data_type'],
                    'nullable': row['is_nullable'] == 'YES'
                })
            
            # Phase 12.4B: Sample JSONB keys from assets.properties to teach LLM about Excel fields
            asset_props_keys = []
            try:
                props_rows = await conn.fetch("""
                    SELECT DISTINCT jsonb_object_keys(properties) as key
                    FROM workspace.assets
                    WHERE properties IS NOT NULL
                      AND deleted_at IS NULL
                      AND jsonb_typeof(properties) = 'object'
                    LIMIT 60
                """)
                asset_props_keys = [r['key'] for r in props_rows
                                    if r['key'] not in ('layerId', 'source', '_original_lat', '_original_lon',
                                                        'asset_type', 'asset_id', 'asset_name', 'status',
                                                        'health_score', 'installation_date', 'department_owner', 'site_id')]
                logger.info(f"✅ JSONB properties keys sampled: {asset_props_keys}")
            except Exception as e:
                logger.warning(f"⚠️ Failed to sample JSONB keys: {e}")
            finally:
                await conn.close()
            
            # توليد وصف Schema بالعربية
            schema_desc = f"""Database: digital_employees
Schema: workspace

📋 الجداول المتاحة ({len(tables)} جداول):

"""
            
            for idx, (table_name, columns) in enumerate(tables.items(), 1):
                schema_desc += f"{idx}. workspace.{table_name}\n"
                for col in columns:
                    nullable_info = " (nullable)" if col['nullable'] else ""
                    schema_desc += f"   - {col['column']}: {col['type']}{nullable_info}\n"
                schema_desc += "\n"
            
            # Phase 12.4B: Append JSONB property keys discovered from assets.properties
            if asset_props_keys:
                schema_desc += f"""\n⚠️ ملاحظة هامة جداً — workspace.assets:
- عمود 'properties' هو JSONB يحتوي على بيانات المزيد مرفوعة من Excel/CSV
- للوصول إلى حقل داخل properties: properties->>'field_name'
- للمقارنة الرقمية: (properties->>'field_name')::numeric
- الحقول المتوفرة حالياً في properties: {', '.join(asset_props_keys)}
- مثال: SELECT asset_name, (properties->>'Capacity_Beds')::int as beds FROM workspace.assets WHERE asset_type='ImportedPoint'
"""
            
            logger.info(f"✅ Schema تم فحصه ديناميكياً: {len(tables)} جداول، {len(rows)} أعمدة")
            
            return schema_desc
            
        except Exception as e:
            logger.error(f"❌ خطأ في فحص Schema: {e}")
            return self._get_fallback_schema()
    
    def _get_fallback_schema(self) -> str:
        """
        Schema احتياطي (محدّث بالأعمدة الحقيقية فقط)
        
        ⚠️ تحذير: استخدم فقط الأعمدة المذكورة هنا. لا تفترض وجود created_at أو updated_at.
        """
        return """
Database: digital_employees
Schema: workspace

📋 الجداول المتاحة (الأعمدة الحقيقية فقط):

1. workspace.projects
   - id (integer): معرف المشروع
   - name (text): اسم المشروع
   - description (text): وصف المشروع
   - status (text): الحالة (active, completed, delayed, planning)
   - budget (numeric): الميزانية
   - organization (text): المؤسسة
   - start_date (date): تاريخ البداية
   - end_date (date): تاريخ النهاية
   - latitude (numeric): خط العرض GPS
   - longitude (numeric): خط الطول GPS
   - location_name (text): اسم الموقع
   
   ⚠️ ملاحظة: لا يوجد created_at في هذا الجدول! استخدم start_date للترتيب الزمني.

2. workspace.employees
   - id (integer): معرف الموظف
   - name (text): الاسم
   - email (text): البريد الإلكتروني
   - phone (text): رقم الهاتف
   - salary (numeric): الراتب
   - department (text): القسم
   - role (text): المسمى الوظيفي
   - hire_date (date): تاريخ التوظيف
   - status (text): الحالة (active, inactive)

3. workspace.assets  ← ⚠️ هذا الجدول الجغرافي GIS (ليس جدول الأصول القديم)
   - id (uuid): معرف الأصل
   - project_id (text): معرف المشروع (نص وليس integer)
   - layer_id (uuid): معرف الطبقة
   - asset_type (text): نوع الأصل (ImportedPoint, Route, Sensor, Reservoir, Pipeline, Uploaded)
   - asset_name (text): اسم الأصل
   - status (text): الحالة (active, inactive)
   - geometry (geometry): شكل هندسي PostGIS — استخدم ST_AsText() للعرض
   - properties (jsonb): ⭐ بيانات Excel المرفوعة (مستشفيات، مدارس، إلخ)
   ⚠️ للوصول لحقول Excel داخل properties: properties->>'ColumnName'
   ⚠️ للمقارنة الرقمية: (properties->>'ColumnName')::numeric أو ::int
   ⚠️ لا يوجد: name, type, condition, latitude, longitude, purchase_date هذه الأعمدة غير موجودة!
   ✅ أمثلة صحيحة:
     SELECT asset_name, properties->>'Name' as hospital_name, (properties->>'Capacity_Beds')::int as beds FROM workspace.assets WHERE asset_type='ImportedPoint';
     SELECT SUM((properties->>'Capacity_Beds')::int) as total_beds FROM workspace.assets WHERE asset_type='ImportedPoint' AND deleted_at IS NULL;
     SELECT COUNT(*) FROM workspace.assets WHERE deleted_at IS NULL;

4. workspace.maintenance_records
   - id (integer): معرف السجل
   - asset_id (integer): معرف الأصل
   - maintenance_type (text): نوع الصيانة (preventive, corrective, emergency)
   - description (text): الوصف
   - performed_by (text): المسؤول عن التنفيذ
   - scheduled_date (date): التاريخ المجدول
   - completed_date (date): تاريخ الإنجاز
   - cost (numeric): التكلفة
   - status (text): الحالة (scheduled, completed, cancelled)

5. workspace.work_orders
   - id (integer): معرف أمر العمل
   - title (text): العنوان
   - description (text): الوصف
   - asset_id (text): معرف الأصل (⚠️ VARCHAR ليس integer)
   - assigned_to (text): المكلف به
   - priority (text): الأولوية (low, medium, high, critical)
   - status (text): الحالة (open, in_progress, completed)
   - due_date (date): تاريخ الاستحقاق
   - completion_date (date): تاريخ الإنجاز

⚠️ قواعد هامة:
- لا تفترض وجود created_at أو updated_at في أي جدول
- للترتيب الزمني: استخدم start_date (projects), hire_date (employees), scheduled_date (maintenance)
- للبحث عن "أول" أو "آخر": استخدم ORDER BY id ASC/DESC أو التواريخ المناسبة
- asset_id في work_orders هو VARCHAR ليس integer (استخدم CAST إذا لزم)
"""
        
        logger.info(f"✅ SQL Engine جاهز: {self.db_config['host']}:{self.db_config['port']}")
    
    async def connect(self):
        """إنشاء اتصال بقاعدة البيانات"""
        return await asyncpg.connect(**self.db_config)
    
    async def text_to_sql(self, question: str) -> str:
        """تحويل النص إلى SQL باستخدام Groq (دقة عالية)"""
        
        # 🔍 تحديث Schema ديناميكياً (إذا لم يكن موجوداً)
        if self.db_schema_description is None:
            logger.info("🔄 جاري فحص Schema ديناميكياً...")
            self.db_schema_description = await self.introspect_schema()
        
        system_prompt = f"""أنت خبير PostgreSQL محترف. مهمتك تحويل أسئلة المستخدم بالعربية إلى استعلامات SQL دقيقة.

📋 قواعد صارمة:
1. استخدم فقط SELECT (ممنوع INSERT, UPDATE, DELETE, DROP)
2. استخدم دائماً: workspace.table_name
3. أضف LIMIT 50 إذا لم يحدد المستخدم
4. ⚠️ لا تفترض وجود created_at أو updated_at! استخدم فقط الأعمدة المذكورة في Schema
5. للترتيب الزمني:
   - workspace.projects: استخدم ORDER BY start_date أو ORDER BY id
   - workspace.employees: استخدم ORDER BY hire_date أو ORDER BY id
   - workspace.maintenance_records: استخدم ORDER BY scheduled_date
   - إذا لم يكن هناك تاريخ مناسب، استخدم ORDER BY id
6. استخدم COUNT(*) لـ "كم عدد"
7. استخدم AVG() لـ "متوسط"
8. استخدم SUM() لـ "مجموع" أو "إجمالي"
9. استخدم WHERE status = 'active' لـ "نشط"
10. استخدم ILIKE '%keyword%' للبحث بالعربية
11. لـ "أول" أو "أقدم": استخدم ORDER BY id ASC أو ORDER BY start_date ASC
12. لـ "آخر" أو "أحدث": استخدم ORDER BY id DESC أو ORDER BY start_date DESC
13. ⚠️ workspace.assets يحتوي على عمود 'properties' من نوع JSONB يخزن بيانات Excel:
    - للوصول لحقل داخل properties: properties->>'ColumnName'
    - للمقارنة الرقمية: (properties->>'ColumnName')::int أو ::numeric
    - للبحث النصي: properties->>'ColumnName' ILIKE '%keyword%'
    - الأعمدة الحقيقية في assets: asset_name, asset_type, status, geometry, properties
    - ❌ لا يوجد في assets: name, type, condition, latitude, longitude, purchase_date

📊 بنية قاعدة البيانات:
{self.db_schema_description}

✅ أمثلة صحيحة:
- "كم عدد المشاريع؟" → SELECT COUNT(*) as total FROM workspace.projects;
- "أول مشروع" → SELECT * FROM workspace.projects ORDER BY id ASC LIMIT 1;
- "آخر 5 موظفين" → SELECT * FROM workspace.employees ORDER BY hire_date DESC LIMIT 5;
- "المشاريع في طرابلس" → SELECT * FROM workspace.projects WHERE location_name ILIKE '%طرابلس%';
- "المشاريع النشطة" → SELECT * FROM workspace.projects WHERE status = 'active';
- "متوسط رواتب الموظفين" → SELECT AVG(salary) as avg_salary FROM workspace.employees;
- "اعطيني الاصول" → SELECT asset_name, asset_type, status, properties->>'Name' as name FROM workspace.assets WHERE deleted_at IS NULL ORDER BY created_at DESC LIMIT 50;
- "ما هي المستشفيات" → SELECT asset_name, properties->>'Name' as hospital_name, (properties->>'Capacity_Beds')::int as beds FROM workspace.assets WHERE asset_type='ImportedPoint' AND deleted_at IS NULL;
- "كم عدد الأسرّة في المستشفيات" → SELECT SUM((properties->>'Capacity_Beds')::int) as total_beds, COUNT(*) as hospital_count FROM workspace.assets WHERE asset_type='ImportedPoint' AND deleted_at IS NULL AND properties->>'Capacity_Beds' IS NOT NULL;
- "ما هي الاصول واين موقعها" → SELECT asset_name, asset_type, ST_AsText(geometry) as location FROM workspace.assets WHERE deleted_at IS NULL LIMIT 50;
- "أحدث المشاريع" → SELECT * FROM workspace.projects ORDER BY start_date DESC LIMIT 10;

❌ أخطاء شائعة يجب تجنبها:
- ORDER BY created_at ← خطأ! لا يوجد هذا العمود في projects
- ORDER BY updated_at ← خطأ! غير موجود
- SELECT created_at FROM... ← خطأ! استخدم start_date أو id

🏢 ملاحظة: "الأصول" في سياق الأعمال = Assets (معدات، مباني، طرق، جسور) في workspace.assets

⚠️ مهم: أعد فقط استعلام SQL بدون شرح أو علامات markdown."""

        prompt = f"السؤال: {question}\n\nSQL:"
        
        try:
            sql = await self.llm.smart_generate(prompt, task_type="sql", system_prompt=system_prompt)
            
            # تنظيف SQL
            sql = re.sub(r'```sql\n|```\n|```', '', sql).strip()
            sql = sql.replace('SQL:', '').strip()
            
            # إزالة أي نص بعد الفاصلة المنقوطة
            if ';' in sql:
                sql = sql.split(';')[0] + ';'
            
            logger.info(f"📝 SQL تم إنشاؤه: {sql}")
            return sql
            
        except Exception as e:
            logger.error(f"❌ خطأ في توليد SQL: {e}")
            raise
    
    def validate_sql(self, sql: str) -> tuple[bool, Optional[str]]:
        """التحقق من أمان SQL"""
        sql_lower = sql.lower()
        
        # يجب أن يبدأ بـ SELECT
        if not sql_lower.strip().startswith('select'):
            return False, "يجب أن يبدأ الاستعلام بـ SELECT"
        
        # التحقق من الكلمات الممنوعة (مع word boundaries)
        import re
        for keyword in self.blocked_keywords:
            if re.search(r'\b' + keyword + r'\b', sql_lower):
                return False, f"كلمة ممنوعة: {keyword.upper()}"
        
        # يجب أن يحتوي على workspace.
        if 'workspace.' not in sql_lower:
            return False, "يجب استخدام workspace.table_name"
        
        # التحقق من SQL injection patterns
        dangerous_patterns = ['--', '/*', '*/', 'xp_', 'sp_', 'pg_sleep', 'pg_read_file']
        for pattern in dangerous_patterns:
            if pattern in sql_lower:
                return False, f"نمط خطير: {pattern}"
        
        return True, None
    
    async def execute(self, sql: str, timeout_seconds: int = 30) -> List[Dict[str, Any]]:
        """
        تنفيذ SQL مع حماية Timeout
        
        Args:
            sql: استعلام SQL
            timeout_seconds: الحد الأقصى للوقت بالثواني (افتراضي: 30 ثانية)
        
        Returns:
            قائمة بالنتائج
        
        Raises:
            asyncio.TimeoutError: إذا تجاوز الوقت المحدد
        """
        conn = None
        try:
            # ⏱️ Timeout Protection
            async def run_query():
                nonlocal conn
                conn = await self.connect()
                rows = await conn.fetch(sql)
                
                # تحويل Decimal, date, datetime إلى أنواع قابلة للتسلسل JSON
                result = []
                for row in rows:
                    row_dict = dict(row)
                    for key, value in row_dict.items():
                        if hasattr(value, '__class__') and value.__class__.__name__ == 'Decimal':
                            row_dict[key] = float(value)
                        elif isinstance(value, (date, datetime)):
                            row_dict[key] = value.isoformat()
                    result.append(row_dict)
                
                return result
            
            # تنفيذ مع timeout
            return await asyncio.wait_for(run_query(), timeout=timeout_seconds)
            
        except asyncio.TimeoutError:
            logger.error(f"⏱️ Timeout ({timeout_seconds}s): {sql[:100]}...")
            raise Exception(f"الاستعلام تجاوز الوقت المحدد ({timeout_seconds} ثانية)")
        finally:
            if conn:
                await conn.close()
    
    async def ask(self, question: str) -> Dict[str, Any]:
        """
        الواجهة الرئيسية: سؤال → SQL → تنفيذ → رد عربي
        """
        try:
            logger.info(f"❓ سؤال: {question}")
            
            # 1. توليد SQL
            sql = await self.text_to_sql(question)
            
            # 2. التحقق من الأمان
            is_valid, error = self.validate_sql(sql)
            if not is_valid:
                logger.error(f"❌ SQL غير آمن: {error}")
                return {
                    "success": False,
                    "error": f"⚠️ لا يمكن تنفيذ هذا الاستعلام لأسباب أمنية.",
                    "sql": sql
                }
            
            # 3. تنفيذ SQL
            try:
                data = await self.execute(sql)
                logger.info(f"✅ تم جلب {len(data)} صف")
            except Exception as db_error:
                error_str = str(db_error).lower()
                
                # 🔍 معالجة خاصة لأخطاء الأعمدة غير الموجودة
                if 'column' in error_str and 'does not exist' in error_str:
                    # استخراج اسم العمود من رسالة الخطأ
                    import re
                    col_match = re.search(r'column "(\w+)"', str(db_error))
                    col_name = col_match.group(1) if col_match else 'unknown'
                    
                    logger.warning(f"⚠️ عمود غير موجود: {col_name}")
                    
                    return {
                        "success": False,
                        "error": f"❌ لا يمكن تنفيذ الاستعلام: العمود '{col_name}' غير موجود في قاعدة البيانات.",
                        "hint": "💡 الحل: تأكد من استخدام الأعمدة الموجودة فعلياً في Schema.",
                        "sql": sql
                    }
                
                # أخطاء أخرى في قاعدة البيانات
                logger.error(f"❌ خطأ في قاعدة البيانات: {db_error}")
                return {
                    "success": False,
                    "error": "❌ حدث خطأ أثناء تنفيذ الاستعلام.",
                    "technical_error": str(db_error),
                    "sql": sql
                }
            
            # 4. تحويل النتيجة إلى نص عربي
            if data:
                result_text = await self._format_result(question, sql, data)
            else:
                result_text = "لا توجد نتائج لهذا الاستعلام. 📭"
            
            return {
                "success": True,
                "sql": sql,
                "data": data,
                "count": len(data),
                "answer": result_text,
                "source": "sql_engine"
            }
            
        except Exception as e:
            logger.error(f"❌ خطأ في SQL Engine: {e}", exc_info=True)
            return {
                "success": False,
                "error": "❌ حدث خطأ غير متوقع أثناء معالجة السؤال.",
                "technical_error": str(e)
            }
    
    async def _format_result(self, question: str, sql: str, data: List[Dict]) -> str:
        """تهذيب النتيجة باستخدام LLM"""
        
        # إذا كانت النتيجة رقم واحد فقط (COUNT, AVG, SUM)
        if len(data) == 1 and len(data[0]) == 1:
            key = list(data[0].keys())[0]
            value = data[0][key]
            
            # صياغة بسيطة للأرقام
            if 'count' in key.lower() or 'total' in key.lower():
                return f"العدد الإجمالي: **{value}** 📊"
            elif 'avg' in key.lower() or 'average' in key.lower():
                return f"المتوسط: **{value:.2f}** 📈"
            elif 'sum' in key.lower():
                return f"الإجمالي: **{value:,.2f}** 💰"
            else:
                return f"النتيجة: **{value}** ✅"
        
        # للنتائج المتعددة: استخدم LLM للتهذيب
        # حدد عدد النتائج المرسلة بناءً على الحجم
        results_to_show = min(len(data), 20)  # أقصى 20 نتيجة للعرض
        
        # اكتشف نوع السؤال
        question_lower = question.lower()
        is_listing = any(word in question_lower for word in ['اعطيني', 'أسماء', 'قائمة', 'اخر', 'أول', 'آخر'])
        
        prompt = f"""
السؤال: {question}
استعلام SQL: {sql}
عدد النتائج الكلي: {len(data)}

{"جميع" if len(data) <= 20 else f"أول {results_to_show}"} النتائج:
{json.dumps(data[:results_to_show], ensure_ascii=False, indent=2, cls=DateTimeEncoder)}

اكتب رداً عربياً طبيعياً وإنسانياً {"يسرد" if is_listing else "يشرح"} هذه النتائج:

📋 قواعد الرد:
- {"اذكر جميع الأسماء/البيانات بالترتيب بشكل واضح ومنظم" if is_listing else "استخدم أرقاماً حقيقية من البيانات"}
- إذا كان السؤال يطلب معلومات محددة (أسماء، مرتبات، إلخ) - اعرضها كلها
- استخدم قوائم نقطية (•) أو ترقيم للوضوح
- اذكر أمثلة محددة مع أرقام حقيقية
- استخدم إيموجي مناسب
"""
        
        try:
            return await self.llm.smart_generate(prompt, task_type="polish")
        except:
            # Fallback: رد بسيط مع عرض البيانات
            result_str = f"تم العثور على **{len(data)}** نتيجة. ✅\n\n"
            for i, row in enumerate(data[:10], 1):
                result_str += f"{i}. {json.dumps(row, ensure_ascii=False, cls=DateTimeEncoder)}\n"
            return result_str
    
    async def execute_raw(self, sql: str) -> Dict[str, Any]:
        """تنفيذ SQL مباشرة بدون LLM (للاستخدام الداخلي)"""
        try:
            # التحقق من الأمان
            is_valid, error = self.validate_sql(sql)
            if not is_valid:
                return {
                    "success": False,
                    "error": f"SQL غير آمن: {error}"
                }
            
            # تنفيذ
            data = await self.execute(sql)
            
            return {
                "success": True,
                "data": data,
                "count": len(data)
            }
        except Exception as e:
            logger.error(f"❌ خطأ في execute_raw: {e}")
            return {
                "success": False,
                "error": str(e)
            }
