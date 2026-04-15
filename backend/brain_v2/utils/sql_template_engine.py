"""
brain_v2/utils/sql_template_engine.py
محرك قوالب SQL — يحول السؤال إلى SQL فوراً بدون LLM.

يغطي الأنماط الأكثر شيوعاً:
- عد السجلات (كم عدد الموظفين/المشاريع/الأصول...)
- قوائم بسيطة (اعطني أسماء الموظفين...)
- تفاصيل حالة (المشاريع النشطة، الموظفين في قسم معين...)

إذا لم يطابق أي قالب → يعيد None → يمر للـ LLM.
"""
from __future__ import annotations
import logging
import re
from typing import Optional

logger = logging.getLogger("brain_v2.sql_template_engine")

# ── جداول النظام ─────────────────────────────────────────────────────────────
_TABLES = {
    # موظفون
    "employees": ["موظف", "موظفين", "موظفة", "العاملين", "العمال", "الموظف",
                  "employee", "employees", "staff", "worker", "personnel",
                  "يعمل", "يعملون", "من يعمل",
                  # رواتب
                  "راتب", "راتبي", "الراتب", "رواتب", "salary", "salaries", "مرتب"],
    # مشاريع
    "projects":  ["مشروع", "مشاريع", "project", "projects", "المشروع"],
    # أصول
    "assets":    ["أصل", "أصول", "اصول", "اصل", "أثاث", "معدات", "آلات",
                  "asset", "assets", "equipment", "furniture"],
    # أقسام
    "departments": ["قسم", "أقسام", "اقسام", "القسم", "department", "departments", "الإدارات"],
    # أوامر عمل
    "work_orders": ["أمر عمل", "أوامر عمل", "صيانة", "work order", "work_orders", "maintenance"],
    # الميزانية
    "budgets":   ["ميزانية", "ميزانيات", "budget", "budgets", "تمويل"],
}

# ── اكتشاف الجدول من السؤال ──────────────────────────────────────────────────
def _detect_table(q: str) -> Optional[str]:
    q_lower = q.lower()
    for table, keywords in _TABLES.items():
        if any(kw in q_lower for kw in keywords):
            return table
    return None

# ── قوالب COUNT ──────────────────────────────────────────────────────────────
_COUNT_TRIGGERS = [
    "كم", "عدد", "how many", "count", "احصاء", "احصائية", "كمية",
    "كو عدد", "كم عدد", "ما عدد", "إجمالي", "مجموع",
]

def _is_count_query(q: str) -> bool:
    q_lower = q.lower()
    return any(t in q_lower for t in _COUNT_TRIGGERS)

# ── قوالب LIST/NAMES ──────────────────────────────────────────────────────────
_LIST_TRIGGERS = [
    "قائمة", "أسماء", "اسماء", "اظهر", "أظهر", "اعطني", "اعرض",
    "list", "show", "show me", "display", "get", "اعطني",
    "من هم", "من يعمل", "من هو", "أسماء",
]

def _is_list_query(q: str) -> bool:
    q_lower = q.lower()
    return any(t in q_lower for t in _LIST_TRIGGERS)

# ── فلاتر الحالة ──────────────────────────────────────────────────────────────
_STATUS_FILTERS = {
    "نشط|نشطة|active|ongoing": "status = 'active'",
    "مكتمل|مكتملة|منتهي|complete|completed|done|finished": "status = 'completed'",
    "معلق|معلقة|pending|on_hold": "status = 'pending'",
    "مفتوح|مفتوحة|open": "status = 'open'",
}

def _detect_status_filter(q: str) -> Optional[str]:
    for pattern, sql_cond in _STATUS_FILTERS.items():
        if re.search(pattern, q, re.IGNORECASE):
            return sql_cond
    return None

# ── توليد SQL ────────────────────────────────────────────────────────────────
_TABLE_COLUMNS = {
    "employees":   ["id", "first_name", "last_name", "email", "department", "position", "status"],
    "projects":    ["id", "name", "status", "budget", "start_date", "end_date"],
    "assets":      ["id", "name", "type", "status", "location"],
    "departments": ["id", "name", "manager_id"],
    "work_orders": ["id", "wo_number", "title", "status", "priority", "assigned_to"],
    "budgets":     ["id", "amount", "fiscal_year", "category"],
}

_LIST_SELECT = {
    "employees":   "id, name, role, department, email",
    "projects":    "id, name, status, start_date, end_date",
    "assets":      "id, name, type, status, location",
    "departments": "id, name, name_ar, code",
    "work_orders": "id, wo_number, title, status, priority",
    "budgets":     "amount, fiscal_year, category",
}


_SALARY_TRIGGERS = [
    "راتبي", "مرتبي", "راتب", "الراتب", "رواتب",
    "salary", "salaries", "my salary",
]


def _is_salary_query(q: str) -> bool:
    q_lower = q.lower()
    return any(t in q_lower for t in _SALARY_TRIGGERS)


def generate_sql(question: str, tenant_id: str) -> Optional[str]:
    """
    يحاول توليد SQL مباشرة بدون LLM.
    يعيد None إذا لم يستطع التعامل مع السؤال.
    """
    table = _detect_table(question)
    if not table:
        return None

    status_filter = _detect_status_filter(question)
    # جدول departments ليس به tenant_id — بقية الجداول فيها tenant_id
    has_tenant = table not in ("departments",)
    where_parts = [f"tenant_id = '{tenant_id}'"] if has_tenant else []
    if status_filter:
        where_parts.append(status_filter)
    where_clause = f"WHERE {' AND '.join(where_parts)}" if where_parts else ""

    # ── SALARY query ───────────────────────────────────────────────────────
    if _is_salary_query(question) and table == "employees":
        return (
            f"SELECT id, name, salary FROM workspace.{table} {where_clause}".strip() + ";"
        )

    # ── COUNT query ────────────────────────────────────────────────────────
    if _is_count_query(question):
        return f"SELECT COUNT(*) AS total FROM workspace.{table} {where_clause}".strip() + ";"

    # ── LIST query ─────────────────────────────────────────────────────────
    if _is_list_query(question):
        cols = _LIST_SELECT.get(table, "*")
        return f"SELECT {cols} FROM workspace.{table} {where_clause} LIMIT 20;".strip()

    # ── سؤال عام عن الجدول بدون فلتر موضح → Count افتراضي ─────────────
    if any(kw in question.lower() for kw in ["اعطني", "ما", "ما هو", "ما هي", "ما هم"]):
        return f"SELECT COUNT(*) AS total FROM workspace.{table} {where_clause}".strip() + ";"

    return None


# ─────────────────────────────────────────────────────────────────────────────
# كشف ديناميكي للجدول من schema المحمَّل
# ─────────────────────────────────────────────────────────────────────────────

def detect_table_dynamic(question: str, known_tables: list[str]) -> str | None:
    """
    يحاول مطابقة السؤال مع أسماء الجداول المعروفة ديناميكياً.
    يُستخدم عندما لا يجد _detect_table() نتيجة في الـ _TABLES الثابت.

    المنطق:
    - تحويل اسم الجدول إلى كلمات (فصل _ → كلمات)
    - البحث عن اسم الجدول أو أجزائه في السؤال
    - الأولوية للتطابق الكامل قبل الجزئي
    """
    if not known_tables:
        return None

    # تجاهل الجداول المعالَجة بالفعل بـ _TABLES الثابتة
    static_tables = set(_TABLES.keys())

    q_lower = question.lower().replace("_", " ")

    best: str | None = None
    best_score = 0

    for tbl in known_tables:
        if tbl in static_tables:
            continue  # غطاه البحث الثابت

        tbl_lower = tbl.lower().replace("_", " ")
        # تطابق كامل
        if tbl_lower in q_lower:
            score = len(tbl_lower)
            if score > best_score:
                best_score = score
                best = tbl
            continue

        # تطابق جزئي: كل كلمة في اسم الجدول موجودة في السؤال
        words = [w for w in tbl_lower.split() if len(w) > 2]
        if words and all(w in q_lower for w in words):
            score = sum(len(w) for w in words)
            if score > best_score:
                best_score = score
                best = tbl

    if best:
        logger.debug(f"[sql_template_engine] dynamic table detected: '{best}' (score={best_score})")
    return best

