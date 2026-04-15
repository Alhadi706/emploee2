"""
brain_v2/security/role_filter.py
نظام صلاحيات RBAC + Row-Level Security (RLS) للعقل الرقمي.

هيكل الأدوار:
  employee   — يرى بياناته الشخصية فقط (راتبه، إجازاته، ملفه)
  supervisor — يرى بيانات فريقه في نفس القسم (بدون رواتبهم)
  dept_head  — يرى كل بيانات قسمه بما فيها الرواتب
  director   — يرى كل بيانات الإدارة والأقسام التابعة له
  gm         — يرى كل شيء في المستأجر (tenant_admin مكافئ)
  planning   — يرى بيانات المشاريع والميزانيات فقط (لا رواتب)
  tenant_admin / admin — وصول كامل
"""
from __future__ import annotations

import logging
import re
from typing import Optional

logger = logging.getLogger("brain_v2.role_filter")

# ── تعريف هيكل الأدوار ───────────────────────────────────────────────────────

# الأدوار التي لا ترى بيانات الرواتب إطلاقاً
_SALARY_DENY_ROLES = {"employee", "supervisor", "staff", "viewer", "planning"}

# الأدوار التي ترى بياناتها الشخصية فقط (في جدول employees)
_SELF_ONLY_ROLES = {"employee", "staff"}

# الأدوار التي ترى بيانات قسمها فقط
_DEPT_SCOPE_ROLES = {"supervisor", "dept_head"}

# الأدوار ذات الوصول الكامل
_FULL_ACCESS_ROLES = {"gm", "tenant_admin", "admin", "director", "director_general"}

# جداول تحتوي على بيانات حساسة
_SENSITIVE_TABLES = {"employees"}
_SALARY_COLUMN_PATTERN = re.compile(r"\bsalary\b", re.IGNORECASE)


# ── الدالة الرئيسية (الموجودة مسبقاً — المتوافقة مع الكود القديم) ────────────

def apply_role_filter(
    sql: str,
    *,
    role: str,
    tenant_id: str,
    department: Optional[str] = None,
    user_id: Optional[str] = None,
) -> str:
    """
    يعيد SQL معدَّلاً بإضافة شروط أمنية حسب الدور.
    يستدعي apply_row_level_security داخلياً للـ RBAC الكامل.
    """
    return apply_row_level_security(
        sql,
        user_id=user_id or "",
        user_role=role,
        department_id=department,
        tenant_id=tenant_id,
    )


# ── الدالة الجديدة: Row-Level Security ───────────────────────────────────────

def apply_row_level_security(
    sql: str,
    *,
    user_id: str,
    user_role: str,
    department_id: Optional[str] = None,
    tenant_id: str = "",
    employee_db_id: Optional[int] = None,
) -> str:
    """
    يطبق Row-Level Security على SQL وفق دور المستخدم.

    المعاملات:
        sql           — الاستعلام الخام المُولَّد
        user_id       — معرف المستخدم (للـ employee: employee.id)
        user_role     — دور المستخدم (employee/supervisor/dept_head/director/gm/...)
        department_id — معرف/كود القسم (للتقييد بالقسم)
        tenant_id     — معرف المستأجر
        employee_db_id— رقم الموظف في جدول employees (للـ self-only)

    يعيد SQL بعد:
        1. إخفاء salary لمن لا يملك صلاحية
        2. تقييد employee بسجله الشخصي فقط
        3. تقييد supervisor/dept_head بقسمهم
        4. لا تعديل لدور gm/tenant_admin/director
    """
    role = (user_role or "viewer").lower().strip()

    logger.debug(
        f"[role_filter] user={user_id} role={role} dept={department_id} "
        f"emp_db_id={employee_db_id}"
    )

    # ── 1. وصول كامل بدون قيود ───────────────────────────────────────────
    if role in _FULL_ACCESS_ROLES:
        logger.debug(f"[role_filter] full access granted for role={role}")
        return sql

    # ── 3. employee — يرى سجله الشخصي فقط في جداول الموظفين ─────────────
    # نفعل هذا قبل إخفاء الراتب حتى نسمح للموظف برؤية راتبه الشخصي
    if role in _SELF_ONLY_ROLES and employee_db_id:
        if _touches_employees_table(sql):
            sql = _inject_condition(sql, f"id = {int(employee_db_id)}")
            logger.info(
                f"[role_filter] self-only: employee_id={employee_db_id} applied to SQL — salary visible for self"
            )
            return sql  # لا نُخفي الراتب لأن الاستعلام مقيد بسجله الشخصي

    # ── 2. إخفاء الرواتب (للحالات التي لم تُحسم بالـ self-only أعلاه) ───
    sql = _mask_salary(sql, role)

    # ── 4. supervisor/dept_head — تقييد بالقسم ───────────────────────────
    if role in _DEPT_SCOPE_ROLES and department_id:
        dept_clean = str(department_id).replace("'", "''")
        sql = _inject_condition(sql, f"department = '{dept_clean}'")
        logger.info(f"[role_filter] dept scope: dept={department_id} role={role}")

    # ── 5. director — تقييد بالإدارة / متعدد الأقسام (لا تقييد إضافي الآن) ─
    # يمكن توسيعه مستقبلاً لتقييد بإدارة بعينها

    return sql


# ── دالة مستقلة للتحقق من الصلاحية (غير SQL) ────────────────────────────────

def check_permission(
    *,
    user_role: str,
    action: str,
    target_user_id: Optional[str] = None,
    requester_user_id: Optional[str] = None,
    department_id: Optional[str] = None,
) -> tuple[bool, str]:
    """
    يتحقق من أن المستخدم يملك صلاحية تنفيذ action.
    يعيد (allowed: bool, reason: str).

    الأفعال المدعومة:
        view_salary   — رؤية الراتب
        view_others   — رؤية بيانات موظف آخر
        view_team     — رؤية بيانات الفريق
        create_wo     — إنشاء أمر عمل
    """
    role = (user_role or "viewer").lower().strip()

    if action == "view_salary":
        if role in _SALARY_DENY_ROLES:
            return False, f"دور '{role}' لا يملك صلاحية رؤية الرواتب."
        return True, "مسموح"

    if action == "view_others":
        if role in _SELF_ONLY_ROLES:
            if target_user_id and target_user_id != requester_user_id:
                return False, "لا تملك صلاحية رؤية بيانات موظفين آخرين."
        return True, "مسموح"

    if action == "view_team":
        if role in _DEPT_SCOPE_ROLES or role in _FULL_ACCESS_ROLES:
            return True, "مسموح"
        return False, f"دور '{role}' لا يملك صلاحية رؤية بيانات الفريق."

    if action == "create_wo":
        # كل الأدوار تستطيع إنشاء أوامر عمل
        return True, "مسموح"

    # افتراضي: اسمح
    return True, "مسموح (افتراضي)"


# ── helpers خاصة ─────────────────────────────────────────────────────────────

def _mask_salary(sql: str, role: str) -> str:
    """يستبدل عمود salary بـ NULL لمن لا يملك صلاحية."""
    if role not in _SALARY_DENY_ROLES:
        return sql
    masked = _SALARY_COLUMN_PATTERN.sub("NULL::numeric AS salary", sql)
    if masked != sql:
        logger.info(f"[role_filter] salary masked for role={role}")
    return masked


def _touches_employees_table(sql: str) -> bool:
    """يتحقق أن SQL يستعلم من جدول employees."""
    return bool(re.search(r"\bemployees\b", sql, re.IGNORECASE))


def _inject_condition(sql: str, condition: str) -> str:
    """يحقن شرط WHERE في SQL بشكل آمن."""
    base = sql.rstrip(";").rstrip()
    lower = base.lower()

    # هل هناك WHERE بالفعل؟
    where_match = re.search(r"\bwhere\b", lower)
    if where_match:
        idx = where_match.end()
        return base[:idx] + f" {condition} AND " + base[idx:] + ";"

    # أضف WHERE قبل GROUP BY / ORDER BY / LIMIT
    for kw in ("group by", "order by", "limit", "having"):
        m = re.search(r"\b" + re.escape(kw) + r"\b", lower)
        if m:
            return (
                base[: m.start()].rstrip()
                + f" WHERE {condition} "
                + base[m.start():]
                + ";"
            )

    # أضف WHERE في النهاية
    return base + f" WHERE {condition};"


def _inject_department(sql: str, department: str) -> str:
    """متوافق مع الكود القديم — يُوجِّه لـ _inject_condition."""
    dept_clean = department.replace("'", "''")
    return _inject_condition(sql, f"department ILIKE '%{dept_clean}%'")

