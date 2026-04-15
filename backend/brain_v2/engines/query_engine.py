"""
brain_v2/engines/query_engine.py
محرك الاستعلامات الديناميكي.

تدفق المعالجة:
  1. تحميل schema ديناميكي (cache 10 دقائق)
  2. طبقة rules-based أولاً (سريع، دقيق لـ %80 من الأسئلة)
  3. LLM كـ fallback مع focused schema
  4. تطبيق RBAC (Row-Level Security)
  5. تنفيذ SQL مع retry تلقائي (اكتشاف no_table vs خطأ صياغة)
  6. صياغة الإجابة
"""
from __future__ import annotations

import logging
import re
from typing import Any

from ..utils.groq_client import call_groq
from ..utils.sql_executor import run_select
from ..utils.schema_loader import (
    ensure_loaded, get_schema_text, get_schema_dict, schema_age_seconds,
)
from ..security.role_filter import apply_row_level_security, check_permission

logger = logging.getLogger("brain_v2.query_engine")

# ═══════════════════════════════════════════════════════════════════════
# طبقة Rules-Based SQL (سريع، دقيق، بدون LLM)
# ═══════════════════════════════════════════════════════════════════════

# قاموس: كلمات عربية → اسم الجدول في workspace
_ARABIC_TABLE_MAP: dict[str, list[str]] = {
    "work_orders":  ["أمر عمل", "أوامر عمل", "أمر صيانة", "أوامر صيانة",
                     "أوامر", "صيانة", "تصليح", "work order", "maintenance"],
    "employees":    ["موظف", "موظفين", "موظفة", "موظفات", "عامل", "عاملين",
                     "الموظف", "الموظفين", "employee", "staff"],
    "projects":     ["مشروع", "مشاريع", "المشروع", "project", "projects"],
    "assets":       ["أصل", "أصول", "اصل", "أثاث", "معدة", "معدات", "asset"],
    "departments":  ["قسم", "أقسام", "القسم", "إدارة", "department"],
    "budgets":      ["ميزانية", "ميزانيات", "تمويل", "budget"],
}

_COUNT_WORDS = ["كم", "عدد", "ما عدد", "إجمالي", "مجموع", "how many", "count"]
_LIST_WORDS  = ["اعرض", "اظهر", "أعرض", "أظهر", "اعطني", "قائمة", "أسماء",
                "list", "show", "display"]
_STATUS_MAP  = {
    "مفتوح|مفتوحة|open": "open",
    "مغلق|مغلقة|closed": "closed",
    "معلق|معلقة|pending": "pending",
    "نشط|نشطة|active": "active",
    "مكتمل|مكتملة|completed|done": "completed",
    "عاجل|عاجلة|urgent": "urgent",
    "عالي|عالية|high": "high",
}


def _rules_based_sql(question: str, tenant_id: str, schema_dict: dict) -> str | None:
    """
    يحاول توليد SQL بقواعد ثابتة بدون LLM.
    يعيد SQL نظيف أو None إذا لم يتطابق.
    """
    q = question.strip()
    q_lower = q.lower()

    # ── اكتشاف الجدول ────────────────────────────────────────────────
    table = None
    for tbl, keywords in _ARABIC_TABLE_MAP.items():
        if any(kw in q_lower for kw in keywords):
            if tbl in schema_dict:
                table = tbl
                break
    if not table:
        return None

    info = schema_dict.get(table, {})
    has_tid = info.get("has_tenant_id", False)
    t_cond = f"tenant_id = '{tenant_id}'" if has_tid else ""

    # ── اكتشاف فلتر الحالة ───────────────────────────────────────────
    status_cond = None
    for pattern, val in _STATUS_MAP.items():
        if re.search(pattern, q, re.IGNORECASE):
            # work_orders يُفلتر بـ status أو priority
            if table == "work_orders":
                if val in ("open", "closed", "pending", "completed"):
                    status_cond = f"status = '{val}'"
                elif val in ("urgent", "high"):
                    status_cond = f"priority = '{val}'"
            elif table in ("projects", "assets"):
                status_cond = f"status = '{val}'"
            break

    # ── بحث بالاسم (تبدأ بـ / يحتوي على) ────────────────────────────
    name_cond = None
    # أسماء تبدأ بـ
    m = re.search(r"(?:أسما[ءئ]هم?\s+)?تبدأ\s+بـ?\s*[\"']?([ا-ي\w]+)[\"']?", q)
    if not m:
        m = re.search(r"(?:name\s+)?starts?\s+with\s+[\"']?(\w+)[\"']?", q, re.IGNORECASE)
    if m:
        val = m.group(1).strip("'\" ")
        name_col = "name" if "name" in info.get("columns", []) else None
        if name_col:
            name_cond = f"{name_col} LIKE '{val}%'"

    # بحث "كم راتب فلان" / "راتب فلان" — اسم الشخص المذكور بعد "راتب"
    salary_name_match = re.search(
        r"(?:راتب|مرتب|salary)\s+(?:of\s+)?([ا-يA-Za-z][ا-يA-Za-z\s]{2,30}?)(?:\?|؟|\s*$)",
        q
    ) or re.search(
        r"(?:كم|ما)\s+(?:راتب|مرتب)\s+([ا-يA-Za-z][ا-يA-Za-z\s]{2,30}?)(?:\?|؟|\s*$)",
        q
    )

    # ── فئة السؤال ───────────────────────────────────────────────────
    is_salary = any(w in q_lower for w in ["راتب", "مرتب", "salary"])
    is_count = any(w in q_lower for w in _COUNT_WORDS) and not salary_name_match
    is_list  = any(w in q_lower for w in _LIST_WORDS)

    # ── بناء WHERE ───────────────────────────────────────────────────
    where_parts = []
    if t_cond:
        where_parts.append(t_cond)
    if status_cond:
        where_parts.append(status_cond)
    if name_cond:
        where_parts.append(name_cond)

    where = ("WHERE " + " AND ".join(where_parts)) if where_parts else ""

    # ── بناء SQL ─────────────────────────────────────────────────────
    if is_salary and table == "employees":
        # "كم راتب عمر البشتي" → fetch salary by name
        if salary_name_match:
            person = salary_name_match.group(1).strip()
            name_filter = f"name LIKE '%{person}%'"
            tid_filter  = f"tenant_id = '{tenant_id}'" if has_tid else ""
            conds = " AND ".join(filter(None, [tid_filter, name_filter]))
            where_clause = f"WHERE {conds}" if conds else ""
            return f"SELECT name, salary FROM workspace.employees {where_clause} LIMIT 5;"
        # "كم راتبي" → يُعالَج بـ RBAC في run()
        return f"SELECT id, name, salary FROM workspace.employees {where} LIMIT 50;"

    if is_count:
        return f"SELECT COUNT(*) AS total FROM workspace.{table} {where};".strip()

    if is_list or (not is_count and not name_cond):
        cols = _list_columns(table, info)
        return f"SELECT {cols} FROM workspace.{table} {where} LIMIT 50;".strip()

    return None


def _list_columns(table: str, info: dict) -> str:
    """يختار أهم أعمدة العرض للجدول."""
    _PREFERRED = {
        "employees":   "id, name, role, department",
        "work_orders": "id, wo_number, title, status, priority",
        "projects":    "id, name, status, start_date",
        "assets":      "id, name, type, status, location",
        "departments": "id, name, code",
        "budgets":     "id, amount, fiscal_year, category",
    }
    if table in _PREFERRED:
        return _PREFERRED[table]
    cols = info.get("columns", [])
    return ", ".join(cols[:6]) if cols else "*"

_SQL_SYSTEM = """\
أنت محرك SQL لقاعدة بيانات PostgreSQL. قواعد صارمة:
1. أنتج SQL نظيف فقط — لا شرح، لا markdown، لا ```sql.
2. استخدم schema 'workspace' دائماً: workspace.table_name
3. إذا لم يوجد جدول مناسب في الـ schema اكتب: NO_TABLE
4. اكتب SELECT فقط — لا UPDATE/DELETE/DROP/INSERT.
5. أضف LIMIT 50 في استعلامات القوائم.
6. أضف WHERE tenant_id = 'TENANT' فقط إذا كان العمود tenant_id موجوداً في الجدول (مُعلَّم بـ [has tenant_id]).
7. إذا طُلب عدد، استخدم COUNT(*) AS total.
8. إذا طُلب بحث باسم أو قيمة، استخدم WHERE column LIKE '%value%'.

أمثلة (TENANT هو رمز placeholder فقط — استبدله بالقيمة الحقيقية):
السؤال: كم موظف لدينا؟
SQL: SELECT COUNT(*) AS total FROM workspace.employees WHERE tenant_id = 'TENANT';

السؤال: الموظفون الذين أسماؤهم تبدأ بـ أحمد
SQL: SELECT id, name, role FROM workspace.employees WHERE name LIKE 'أحمد%' AND tenant_id = 'TENANT' LIMIT 50;

السؤال: كم راتب عمر البشتي؟
SQL: SELECT name, salary FROM workspace.employees WHERE name LIKE '%عمر البشتي%' AND tenant_id = 'TENANT' LIMIT 5;

السؤال: كم أمر صيانة مفتوح؟
SQL: SELECT COUNT(*) AS total FROM workspace.work_orders WHERE status = 'open';
"""

_SQL_RETRY_SYSTEM = """\
أنت محرك SQL لقاعدة بيانات PostgreSQL. SQL أنتجتَها سابقاً أحدثت خطأ، صحِّحها:
- لا تستخدم أعمدة أو جداول غير موجودة في الـ schema.
- أنتج SQL صحيح فقط — لا شرح.
- استخدم workspace.table_name دائماً.
- إذا تبيّن أن الجدول غير موجود اكتب: NO_TABLE
"""

_ANSWER_SYSTEM = """\
أنت مساعد ذكاء اصطناعي لنظام إدارة حكومي. مهمتك:
1. اقرأ بيانات قاعدة البيانات وأجب بالعربية بأسلوب طبيعي واضح.
2. إذا كانت النتيجة عدداً، قل العدد مباشرة.
3. إذا كانت قائمة، اذكرها مرقَّمة.
4. لا تُهلوس — استند فقط على البيانات المُعطاة.
5. إذا كانت النتيجة فارغة، قل "لا توجد بيانات مطابقة".
"""


# ── الدالة الرئيسية ───────────────────────────────────────────────────────────

async def run(
    question: str,
    *,
    tenant_id: str,
    role: str,
    department: str | None = None,
    few_shot_context: str = "",
    user_id: str = "",
    employee_db_id: int | None = None,
) -> dict[str, Any]:
    """يعيد: {answer, sql, rows, count, source, schema_age}"""

    # ── تأكد من تحميل الـ schema ──────────────────────────────────────────
    try:
        await ensure_loaded()
    except Exception as e:
        logger.warning(f"[query_engine] schema load failed: {e}")

    schema_text = get_schema_text()
    schema_dict = get_schema_dict()

    # ── فحص صلاحية الرواتب قبل التوليد ──────────────────────────────────
    q_lower = question.lower()
    is_salary_q = "راتب" in q_lower or "salary" in q_lower or "مرتب" in q_lower
    if is_salary_q:
        allowed, reason = check_permission(user_role=role, action="view_salary")
        is_self_salary = any(w in q_lower for w in ["راتبي", "مرتبي", "my salary"])
        if not allowed and employee_db_id and is_self_salary:
            allowed = True
        if not allowed:
            return {
                "answer": f"🔒 {reason}",
                "sql": "", "rows": [], "count": 0, "source": "denied",
            }

    # ── 1. طبقة Rules-Based أولاً (سريعة، دقيقة، بدون LLM) ──────────────
    raw_sql = _rules_based_sql(question, tenant_id, schema_dict)
    sql_source = "rules"
    if raw_sql:
        logger.info(f"[query_engine] rules SQL → {raw_sql[:100]}")
    else:
        # ── 2. LLM كـ fallback للأسئلة خارج نطاق الـ rules ──────────────
        raw_sql = await _generate_sql(question, schema_text, tenant_id, schema_dict)
        sql_source = "llm_sql"

    if raw_sql == "NO_TABLE":
        return {
            "answer": f"لا توجد معلومات في النظام تخص: {question.strip()}",
            "sql": "", "rows": [], "count": 0, "source": "no_table",
        }

    if not raw_sql:
        return {
            "answer": "لا توجد معلومات كافية للإجابة على هذا السؤال.",
            "sql": "", "rows": [], "count": 0, "source": "error",
        }

    # ── 3. تطبيق RBAC (Row-Level Security) ──────────────────────────────
    filtered_sql = apply_row_level_security(
        raw_sql,
        user_id=user_id,
        user_role=role,
        department_id=department,
        tenant_id=tenant_id,
        employee_db_id=employee_db_id,
    )

    # ── 4. تنفيذ SQL مع retry تلقائي ────────────────────────────────────
    rows, exec_error = await _execute_with_retry(
        filtered_sql, raw_sql, question, schema_text, tenant_id
    )

    if exec_error == "no_table":
        return {
            "answer": f"لا توجد معلومات في النظام تخص: {question.strip()}",
            "sql": filtered_sql, "rows": [], "count": 0, "source": "no_table",
        }
    if exec_error:
        return {
            "answer": "لا توجد معلومات كافية للإجابة على هذا السؤال.",
            "sql": filtered_sql, "rows": [], "count": 0, "source": "error",
        }

    # ── 4. صياغة الإجابة ────────────────────────────────────────────────
    count = _extract_count(rows)
    answer = _format_answer_direct(question, rows, count)
    if answer is None:
        answer = await _synthesize_answer(question, rows, few_shot_context)

    return {
        "answer":     answer,
        "sql":        filtered_sql,
        "rows":       rows[:50],
        "count":      count,
        "source":     sql_source,
        "schema_age": int(schema_age_seconds()),
    }


# ── توليد SQL عبر LLM ────────────────────────────────────────────────────────

async def _generate_sql(question: str, schema_text: str, tenant_id: str, schema_dict: dict) -> str:
    """يولد SQL عبر LLM مع schema مُختصر ذكي. يعيد SQL أو 'NO_TABLE' أو ''."""
    focused_schema = _build_focused_schema(question, schema_dict, tenant_id)

    # اكتشف الجدول المحتمل لإعطاء مثال للـ LLM
    example_table = _detect_likely_table(question, schema_dict)
    example_hint = ""
    if example_table:
        has_tid = schema_dict.get(example_table, {}).get("has_tenant_id", False)
        if has_tid:
            example_hint = f"\nمثال SQL صحيح: SELECT COUNT(*) AS total FROM workspace.{example_table} WHERE tenant_id = '{tenant_id}';"
        else:
            example_hint = f"\nمثال SQL صحيح: SELECT COUNT(*) AS total FROM workspace.{example_table};"

    prompt = (
        f"{focused_schema}\n"
        f"{example_hint}\n\n"
        f"tenant_id الحالي (استخدمه بدلاً من 'TENANT' في الأمثلة): '{tenant_id}'\n\n"
        f"السؤال: {question}\n\n"
        f"أنتج SQL واحد فقط يجيب على السؤال (بدون شرح):"
    )
    try:
        raw = await call_groq(prompt, system=_SQL_SYSTEM, max_tokens=2048, temperature=0.0)
        sql = _clean_sql(raw)
        if not sql:
            raise RuntimeError("LLM returned empty response")
        logger.info(f"[query_engine] LLM SQL → {sql[:120]}")
        return sql
    except Exception as e:
        logger.error(f"[query_engine] LLM SQL generation failed: {e}")
        return ""


def _detect_likely_table(question: str, schema_dict: dict) -> str | None:
    """
    يكتشف اسم الجدول الأرجح من السؤال باستخدام نفس منطق _build_focused_schema.
    يُعيد أول جدول مطابق أو None.
    """
    q_lower = question.lower()
    _ARABIC_MAP = {
        "work_orders":    ["أمر", "صيانة", "أوامر", "تصليح", "work order", "maintenance"],
        "employees":      ["موظف", "موظفين", "عامل", "عاملين", "راتب", "salary", "employee"],
        "projects":       ["مشروع", "مشاريع", "project"],
        "assets":         ["أصل", "أصول", "اصل", "معدة", "معدات", "asset"],
        "departments":    ["قسم", "أقسام", "إدارة", "department"],
        "budgets":        ["ميزانية", "تمويل", "budget"],
    }
    for tbl, synonyms in _ARABIC_MAP.items():
        if tbl in schema_dict and any(s in q_lower for s in synonyms):
            return tbl
    for tbl in schema_dict:
        if tbl.lower().replace("_", " ") in q_lower:
            return tbl
    return None


def _build_focused_schema(question: str, schema_dict: dict, tenant_id: str) -> str:
    """
    يبني schema مُختصر يحتوي على الجداول الأكثر صلة بالسؤال فقط.
    يحدّ من حجم الـ prompt لنماذج 1.5b التي تُفشل مع schemas كبيرة.
    """
    if not schema_dict:
        return "Schema not loaded."

    q_lower = question.lower().replace("_", " ")

    # ── قاموس مرادفات عربي-إنجليزي لأسماء الجداول الشائعة ───────────────
    _ARABIC_MAP = {
        "work_orders":    ["أمر", "صيانة", "أوامر", "تصليح", "work order", "maintenance"],
        "employees":      ["موظف", "موظفين", "عامل", "عاملين", "راتب", "salary", "employee"],
        "projects":       ["مشروع", "مشاريع", "project"],
        "assets":         ["أصل", "أصول", "اصل", "معدة", "معدات", "asset"],
        "departments":    ["قسم", "أقسام", "إدارة", "department"],
        "budgets":        ["ميزانية", "تمويل", "budget"],
        "notifications":  ["إشعار", "notification"],
        "telegram_users": ["تيليجرام", "telegram"],
        "smart_sensors":  ["حساس", "sensor"],
    }

    # ابحث عن الجداول ذات الصلة بالسؤال
    relevant: list[str] = []
    for tbl in schema_dict:
        tbl_lower = tbl.lower().replace("_", " ")
        # مطابقة مباشرة باسم الجدول
        if tbl_lower in q_lower or any(part in q_lower for part in tbl_lower.split() if len(part) > 3):
            relevant.append(tbl)
            continue
        # مطابقة من قاموس المرادفات
        synonyms = _ARABIC_MAP.get(tbl, [])
        if any(s in q_lower for s in synonyms):
            relevant.append(tbl)

    # إذا لم نجد جدولاً ذا صلة → أخبر LLM صراحةً أنه لا يوجد جدول مناسب
    if not relevant:
        return (
            "# لا يوجد في schema 'workspace' جدول مرتبط بهذا السؤال.\n"
            "أعد: NO_TABLE"
        )

    # بناء schema مُختصر للجداول ذات الصلة فقط (بحد أقصى 6 جداول)
    lines = [
        f"# Database Schema — schema اسمه 'workspace' في PostgreSQL\n",
        "# مهم جداً: اكتب اسم الجدول دائماً بشكل: workspace.اسم_الجدول\n",
    ]
    for tbl in relevant[:6]:
        info = schema_dict.get(tbl, {})
        tenant_note = " [has tenant_id]" if info.get("has_tenant_id") else ""
        cols = info.get("columns", [])
        lines.append(f"## workspace.{tbl}{tenant_note}")
        for col in cols[:15]:  # حد 15 عمود
            dtype = info.get("column_types", {}).get(col, "text")
            lines.append(f"  - {col}: {dtype}")
        lines.append("")

    return "\n".join(lines)


# ── تنفيذ مع retry ────────────────────────────────────────────────────────────

async def _execute_with_retry(
    filtered_sql: str,
    raw_sql: str,
    question: str,
    schema_text: str,
    tenant_id: str,
) -> tuple[list, str | None]:
    """ينفذ SQL. إذا فشل، يُرسل الخطأ لـ LLM للتصحيح ويُعيد المحاولة."""
    if not filtered_sql:
        return [], "empty_sql"

    # محاولة أولى
    try:
        rows = await run_select(filtered_sql, tenant_id=tenant_id)
        return rows, None
    except Exception as e:
        err_msg = str(e)
        logger.warning(f"[query_engine] SQL failed (attempt 1): {err_msg[:150]}")

        # الجدول غير موجود: نُحاول retry أولاً (قد سقط workspace. prefix)
        # فقط نتجاوز إذا فشل retry أيضاً
        logger.info("[query_engine] relation error — will retry for schema prefix fix")

        # خطأ آخر (عمود مفقود، صياغة خاطئة) → retry مع LLM
        logger.info("[query_engine] retrying with LLM correction…")
        focused_schema = _build_focused_schema(question, get_schema_dict(), tenant_id)
        retry_prompt = (
            f"{focused_schema}\n\n"
            f"tenant_id: '{tenant_id}'\n\n"
            f"السؤال: {question}\n\n"
            f"SQL الذي فشل:\n{raw_sql}\n\n"
            f"الخطأ: {err_msg[:300]}\n\n"
            "أنتج SQL صحيح مُصحَّح:"
        )
        try:
            corrected_raw = await call_groq(
                retry_prompt, system=_SQL_RETRY_SYSTEM,
                max_tokens=2048, temperature=0.0,
            )
            corrected_sql = _clean_sql(corrected_raw)
            if corrected_sql == "NO_TABLE":
                return [], "no_table"
            if not corrected_sql:
                return [], "empty_retry"
            try:
                rows = await run_select(corrected_sql, tenant_id=tenant_id)
                logger.info(f"[query_engine] retry succeeded → {corrected_sql[:80]}")
                return rows, None
            except Exception as e3:
                err3 = str(e3)
                # بعد retry: إذا لا يزال الجدول غير موجود → no_table
                if "relation" in err3 and "does not exist" in err3:
                    return [], "no_table"
                return [], err3
        except Exception as e2:
            logger.error(f"[query_engine] retry failed: {e2}")
            return [], str(e2)


# ── تنظيف مخرجات LLM ─────────────────────────────────────────────────────────

def _clean_sql(raw: str) -> str:
    """
    يزيل <think> (DeepSeek-R1) و markdown ويستخرج SQL كاملاً
    من أول SELECT حتى أول ';' أو نهاية النص.
    """
    # إزالة think tags (DeepSeek-R1)
    raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL)
    # إزالة code fences
    raw = re.sub(r"```(?:sql)?\s*", "", raw, flags=re.IGNORECASE)
    raw = raw.replace("```", "").strip()

    # فحص NO_TABLE
    if "NO_TABLE" in raw.upper():
        return "NO_TABLE"

    # ابحث عن موضع أول SELECT
    upper = raw.upper()
    sel_idx = upper.find("SELECT")
    if sel_idx == -1:
        return raw.strip()  # أعد كل النص إذا لم تجد SELECT

    sql_part = raw[sel_idx:]

    # أبقِ حتى أول ';' أو نهاية النص
    if ";" in sql_part:
        sql_part = sql_part[:sql_part.index(";") + 1]

    # تطبيع المسافات (سطور متعددة → سطر واحد)
    sql_part = " ".join(sql_part.split())
    return sql_part


# ── دوال مساعدة ──────────────────────────────────────────────────────────────

def _extract_count(rows: list) -> int:
    count = len(rows)
    if count == 1 and len(rows[0]) == 1:
        val = list(rows[0].values())[0]
        if isinstance(val, (int, float)):
            count = int(val)
    return count


async def _synthesize_answer(question: str, rows: list, few_shot_context: str) -> str:
    rows_preview = rows[:20]
    data_text = (
        f"# السؤال\n{question}\n\n"
        f"# بيانات من قاعدة البيانات\n{rows_preview}"
    )
    if few_shot_context:
        data_text = few_shot_context + "\n\n" + data_text
    try:
        return await call_groq(data_text, system=_ANSWER_SYSTEM, max_tokens=512)
    except Exception as e:
        logger.warning(f"[query_engine] LLM synthesis failed: {e}")
        return _format_answer_fallback(rows, len(rows))


def _format_answer_direct(question: str, rows: list, count: int) -> str | None:
    """
    يولد إجابة عربية مباشرة بدون LLM للحالات البسيطة.
    يعيد None للنتائج التي تحتاج تحليل من LLM.
    """
    if not rows:
        return "لا توجد بيانات مطابقة لهذا الاستعلام."

    # نتيجة واحدة بقيمة عددية (COUNT, SUM, …)
    if len(rows) == 1 and len(rows[0]) == 1:
        val = list(rows[0].values())[0]
        if isinstance(val, (int, float)):
            n = int(val)
            q_lower = question.lower()
            if any(w in q_lower for w in ["موظف", "employee", "يعمل", "عامل"]):
                return f"يوجد في النظام **{n}** موظف."
            if any(w in q_lower for w in ["مشروع", "project"]):
                return f"يوجد في النظام **{n}** مشروع."
            if any(w in q_lower for w in ["أصل", "asset", "اصل", "أثاث", "معدة"]):
                return f"يوجد في النظام **{n}** أصل."
            if any(w in q_lower for w in ["قسم", "department", "إدارة"]):
                return f"يوجد في النظام **{n}** قسم."
            if any(w in q_lower for w in ["أمر", "صيانة", "work order"]):
                return f"يوجد في النظام **{n}** أمر عمل."
            return f"الإجمالي: **{n}**"

    # قوائم حتى 20 صف → عرض مباشر
    if len(rows) <= 20:
        lines = []
        for i, r in enumerate(rows, 1):
            items = [(k, v) for k, v in r.items() if v is not None][:4]
            parts = [str(v) for k, v in items]
            lines.append(f"{i}. " + " | ".join(parts))
        header = f"تم العثور على **{count}** نتيجة:\n" if count > 1 else ""
        return header + "\n".join(lines)

    # بيانات كثيرة → LLM
    return None


def _format_answer_fallback(rows: list, count: int) -> str:
    """إجابة طارئة عند فشل LLM."""
    if not rows:
        return "لا توجد بيانات مطابقة."
    return f"تم العثور على {count} نتيجة."
