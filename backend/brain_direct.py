"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⛔ DEPRECATED — brain_direct.py  [تم الإيقاف: 2026-04-14]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

هذا الملف تم إيقافه رسمياً ولا يُحمَّل في التشغيل الاعتيادي.
نسخة محفوظة موجودة في: backend/legacy/brain_direct.py

للرجوع للطوارئ فقط: USE_LEGACY_BRAIN=true في .env

السبب:
  - يعتمد على _INTENT_MAP (كلمات مفتاحية ثابتة) — محدود الدقة
  - لا يدعم أسئلة اللغة الطبيعية المعقدة
  - تم استبداله بـ brain_v2/ + ai_orchestrator/

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🧠 BRAIN DIRECT — محرك ذكاء اصطناعي مباشر [LEGACY]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

معمارية بسيطة: 3 طبقات فقط
  1. DirectIntentRouter  — يعرف ماذا يُسأل (بدون LLM)
  2. DirectSQLExecutor   — يسأل قاعدة البيانات مباشرة
  3. DirectFormatter     — يُصيغ الإجابة بالعربية (Groq فقط للصياغة)

القواعد الصارمة:
  - لا هلوسة: LLM لا يُولّد بيانات أبداً — يُصيغ فقط
  - لا بيانات بدون tenant_id
  - إذا 0 نتائج → "لا توجد بيانات" وليس اختراع
  - إذا لم يُفهم السؤال → "لم أفهم السؤال" وليس تخمين

Endpoint: POST /api/v1/brain
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import os
import json
import logging
import time
from typing import Optional, List, Dict, Any

import httpx
from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel, Field

logger = logging.getLogger("brain.direct")

# ─────────────────────────────────────────────────────────────
# Auth (اختياري — يتطابق مع نمط ai_assistant_api.py)
# ─────────────────────────────────────────────────────────────
try:
    from core.api_key_auth import require_staff_api_key
    _AUTH_DEP = [Depends(require_staff_api_key)]
except ImportError:
    _AUTH_DEP = []
    logger.warning("⚠️ [BRAIN_DIRECT] api_key_auth not found — endpoint is unprotected")

# ─────────────────────────────────────────────────────────────
# Router
# ─────────────────────────────────────────────────────────────
router = APIRouter(prefix="/api/v1", tags=["Brain Direct"])

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# LAYER 1: DirectIntentRouter
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def _normalize(text: str) -> str:
    """
    تطبيع النص العربي قبل المقارنة:
    - توحيد أشكال الألف (أ إ آ ا → ا)
    - حذف التشكيل
    - توحيد التاء المربوطة (ة → ه)
    - توحيد الياء (ى → ي)
    - تصغير الحروف الإنجليزية
    """
    import re
    # توحيد أشكال الألف
    text = re.sub(r'[أإآ]', 'ا', text)
    # حذف التشكيل (harakat)
    text = re.sub(r'[\u064B-\u065F\u0670]', '', text)
    # توحيد التاء المربوطة
    text = text.replace('ة', 'ه')
    # توحيد الياء
    text = text.replace('ى', 'ي')
    # تصغير
    return text.lower().strip()


# خريطة Intent — جميع الكلمات ستُطبَّق عليها _normalize أثناء البحث
# الترتيب مهم: الأكثر تحديداً أولاً
# ⛔ DEPRECATED: هذا النهج (الكلمات المفتاحية الثابتة) تم استبداله بـ brain_v2/
_INTENT_MAP: List[Dict[str, Any]] = [
    {
        "intent": "employees",
        "keywords": [
            # صيغ مباشرة
            "موظف", "موظفين", "الموظف", "الموظفين",
            "كادر", "عمال", "العمال", "عامل", "العامل",
            "طاقم", "الطاقم", "العاملين", "عامله",
            "الموارد البشريه", "موارد بشريه",
            # صيغ بدون همزة (كما يكتبها المستخدمون)
            "موظفون", "الموظفون",
            # إنجليزي
            "staff", "employee", "employees", "workers",
            # أسئلة شخصية
            "من يعمل", "من هو المدير", "من المدير",
        ],
    },
    {
        "intent": "projects",
        "keywords": [
            "مشروع", "مشاريع", "المشروع", "المشاريع",
            "مشاريع نشطه", "مشاريع قائمه", "المشاريع النشطه",
            "project", "projects",
        ],
    },
    {
        "intent": "assets",
        "keywords": [
            # صيغ مع همزة وبدونها
            "اصل", "اصول", "الاصول",
            "منشاه", "منشات",
            "بنيه", "بنيه تحتيه",
            # أنواع الأصول
            "مبنى", "مبنا", "مباني", "المباني",
            "مستشفى", "مستشفا", "مستشفيات", "المستشفيات",
            "مدرسه", "مدارس", "المدارس",
            "طريق", "طرق", "الطرق",
            "محطه", "محطات", "المحطات",
            "جسر", "جسور",
            "خزان", "خزانات",
            "مضخه", "مضخات",
            "صمام", "صمامات",
            "asset", "assets", "infrastructure",
        ],
    },
    {
        "intent": "maintenance",
        "keywords": [
            "صيانه", "صيانة الاصول",
            "امر صيانه", "اوامر صيانه", "اوامر الصيانه",
            "اصلاح", "تصليح",
            "عطل", "اعطال", "العطل",
            "بلاغ", "بلاغات", "البلاغات",
            "ورشه", "ورش عمل",
            "maintenance", "work order", "repair",
        ],
    },
    {
        "intent": "departments",
        "keywords": [
            "قسم", "اقسام", "القسم", "الاقسام",
            "اداره", "الادارات", "الادارة", "ادارات",
            "وحده", "وحدات",
            "department", "departments", "division",
        ],
    },
    {
        "intent": "summary",
        "keywords": [
            "احصاء", "احصائيات", "ملخص", "نبذه",
            "كل شيء", "كل شي", "الكل",
            "نظره عامه", "نظره عامة",
            "تقرير سريع", "حاله النظام", "حالة النظام",
            "الكل", "اجمالي", "اجماليا",
            "summary", "statistics", "overview", "all",
            "ما الذي لدينا", "ماذا لدينا", "ماذا يوجد",
        ],
    },
]

# كلمات تحديد نوع الاستعلام — أيضاً ستُطبَّق عليها normalize
_COUNT_WORDS = {
    "كم", "عدد", "كم عدد", "عد",  # "عد" بدون تضعيف
    "how many", "count", "كميه", "مجموع",
    "احصاء", "اجمالي", "كم يوجد", "كم هناك",
    "كو",   # خطأ إملائي شائع لـ "كم"
    "عدد ال",
}
_LIST_WORDS = {
    "اعطيني", "اعطني", "اعطيني", "اعطنا",
    "سرد", "قائمه", "اذكر", "اذكري",
    "list", "show", "اسماء", "اسم",
    "اريد", "ارى", "اشوف", "شوفلي",
    "ما هي", "ما هو", "ما اسماء",
    "الموجوده", "الموجود", "الموجودين",
}
_DETAIL_WORDS = {
    "تفاصيل", "معلومات", "detail", "info",
    "من هو", "من هي", "اخبرني عن",
}


def detect_intent(question: str) -> Dict[str, str]:
    """
    يُحدد intent و query_type من السؤال بدون LLM.
    يُطبِّق تطبيع النص قبل المقارنة لمعالجة الأخطاء الإملائية وفروق الهمزة.
    Returns: {intent, query_type}
    """
    q_norm = _normalize(question)

    # ─────────────────────────────────────────────
    # 1. تحديد الـ intent
    # ─────────────────────────────────────────────
    matched_intent = "unknown"
    for item in _INTENT_MAP:
        for kw in item["keywords"]:
            if _normalize(kw) in q_norm:
                matched_intent = item["intent"]
                break
        if matched_intent != "unknown":
            break

    # ─────────────────────────────────────────────
    # 2. تحديد نوع الاستعلام
    # ─────────────────────────────────────────────
    query_type = "list"  # default

    # count له الأولوية الأقل — يُضبَط أولاً ثم يمكن تجاوزه بـ list
    for w in _COUNT_WORDS:
        if _normalize(w) in q_norm:
            query_type = "count"
            break

    for w in _DETAIL_WORDS:
        if _normalize(w) in q_norm:
            query_type = "detail"
            break

    # list يتجاوز count إذا طلب المستخدم أسماء/قائمة
    for w in _LIST_WORDS:
        if _normalize(w) in q_norm:
            query_type = "list"
            break

    # حالة خاصة: السؤال يبدأ بـ "كم" فقط → count حتى لو لم تُطابق count_words
    if q_norm.startswith("كم") or q_norm.startswith("كو"):
        query_type = "count"

    logger.info(f"🎯 [INTENT/kw] q_norm='{q_norm[:60]}' → intent={matched_intent} type={query_type}")
    return {"intent": matched_intent, "query_type": query_type}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# GROQ AS TRANSLATOR — يترجم السؤال إلى intent هيكلي
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

_INTENT_PARSE_SYSTEM = """\
أنت محرك تحليل نية للنظام. مهمتك الوحيدة: اقرأ السؤال وأرجع JSON فقط بهذا الشكل:
{"intent": "...", "query_type": "..."}

القيم المسموح بها:
- intent: employees | projects | assets | maintenance | departments | summary | unknown
- query_type: count | list | detail

التعريفات:
- employees: أي سؤال عن الموظفين، الكادر، العمال، الموارد البشرية، من يعمل
- projects: أي سؤال عن المشاريع، المشروع
- assets: أي سؤال عن الأصول، البنية التحتية، المباني، المستشفيات، المدارس، الطرق، المحطات، المضخات، الصمامات، المنشآت
- maintenance: أي سؤال عن الصيانة، أوامر الصيانة، الإصلاح، الأعطال، البلاغات
- departments: أي سؤال عن الأقسام، الإدارات
- summary: أي سؤال يطلب نظرة عامة أو ملخص عن كل شيء
- unknown: إذا لم يكن السؤال عن أي مما سبق

- count: يريد عدداً فقط (كم، عدد، كم عدد، how many)
- list: يريد قائمة بالأسماء (اعطيني، قائمة، اذكر، الموجود، أسماء)
- detail: يريد تفاصيل عن شيء بعينه (من هو، تفاصيل، معلومات عن)

أجب بـ JSON فقط. لا نص إضافي.\
"""

_VALID_INTENTS = {"employees", "projects", "assets", "maintenance", "departments", "summary", "unknown"}
_VALID_QTYPES  = {"count", "list", "detail"}


async def groq_parse_intent(question: str) -> Dict[str, str]:
    """
    يرسل السؤال لـ Groq ليُرجع intent+query_type كـ JSON.
    سريع جداً: max_tokens=50, temperature=0 → استجابة < 500ms عادةً.
    يُرجع None إذا فشل (الـ fallback يأخذ دوره).
    """
    if not _GROQ_KEY:
        return None

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(
                _GROQ_URL,
                headers={"Authorization": f"Bearer {_GROQ_KEY}", "Content-Type": "application/json"},
                json={
                    "model": _GROQ_MODEL,
                    "messages": [
                        {"role": "system", "content": _INTENT_PARSE_SYSTEM},
                        {"role": "user",   "content": question},
                    ],
                    "max_tokens": 60,
                    "temperature": 0.0,
                    "response_format": {"type": "json_object"},
                },
            )
        if resp.status_code != 200:
            logger.warning(f"⚠️ [GROQ_INTENT] HTTP {resp.status_code}")
            return None

        raw = resp.json()["choices"][0]["message"]["content"].strip()
        parsed = json.loads(raw)

        intent     = parsed.get("intent", "unknown")
        query_type = parsed.get("query_type", "list")

        # تحقق من القيم المسموحة
        if intent not in _VALID_INTENTS:
            intent = "unknown"
        if query_type not in _VALID_QTYPES:
            query_type = "list"

        logger.info(f"🤖 [GROQ_INTENT] '{question[:50]}' → intent={intent} type={query_type}")
        return {"intent": intent, "query_type": query_type}

    except Exception as exc:
        logger.warning(f"⚠️ [GROQ_INTENT] failed: {exc}")
        return None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# LAYER 2: DirectSQLExecutor
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def execute_query(
    intent: str,
    query_type: str,
    tenant_id: str,
    pool,
    context: Dict[str, Any],
) -> Dict[str, Any]:
    """
    ينفّذ SQL مباشرة بناءً على intent.
    tenant_id مطلوب في كل WHERE.
    يُرجع: {success, rows, count, table, empty, sql}
    """

    async def _fetch(sql: str, *args) -> List[Dict]:
        async with pool.acquire() as conn:
            rows = await conn.fetch(sql, *args)
            return [dict(r) for r in rows]

    async def _fetchval(sql: str, *args):
        async with pool.acquire() as conn:
            return await conn.fetchval(sql, *args)

    # قاموس project_id من الـ context
    project_id = context.get("project_id")

    try:
        # ── EMPLOYEES ────────────────────────────────────────────
        if intent == "employees":
            if query_type == "count":
                sql = "SELECT COUNT(*) FROM workspace.employees WHERE tenant_id = $1"
                count = int(await _fetchval(sql, tenant_id))
                return {"success": True, "count": count, "rows": [], "empty": count == 0,
                        "table": "workspace.employees", "sql": sql}
            else:
                sql = """
                    SELECT id, name, department, role, email
                    FROM workspace.employees
                    WHERE tenant_id = $1
                    ORDER BY name LIMIT 50
                """
                rows = await _fetch(sql, tenant_id)
                return {"success": True, "count": len(rows), "rows": rows,
                        "empty": len(rows) == 0, "table": "workspace.employees", "sql": sql}

        # ── PROJECTS ─────────────────────────────────────────────
        elif intent == "projects":
            if query_type == "count":
                sql = "SELECT COUNT(*) FROM workspace.projects WHERE tenant_id = $1"
                count = int(await _fetchval(sql, tenant_id))
                return {"success": True, "count": count, "rows": [], "empty": count == 0,
                        "table": "workspace.projects", "sql": sql}
            else:
                sql = """
                    SELECT id, name, status, start_date, end_date, description
                    FROM workspace.projects
                    WHERE tenant_id = $1
                    ORDER BY created_at DESC LIMIT 20
                """
                rows = await _fetch(sql, tenant_id)
                return {"success": True, "count": len(rows), "rows": rows,
                        "empty": len(rows) == 0, "table": "workspace.projects", "sql": sql}

        # ── ASSETS ───────────────────────────────────────────────
        elif intent == "assets":
            if query_type == "count":
                sql = """
                    SELECT COUNT(*) FROM workspace.assets
                    WHERE tenant_id = $1 AND deleted_at IS NULL
                """
                count = int(await _fetchval(sql, tenant_id))
                return {"success": True, "count": count, "rows": [], "empty": count == 0,
                        "table": "workspace.assets", "sql": sql}
            else:
                if project_id:
                    sql = """
                        SELECT id, asset_name, asset_type, status,
                               COALESCE(properties->>'Name', asset_name) AS display_name
                        FROM workspace.assets
                        WHERE tenant_id = $1 AND deleted_at IS NULL AND project_id = $2
                        ORDER BY created_at DESC LIMIT 50
                    """
                    rows = await _fetch(sql, tenant_id, project_id)
                else:
                    sql = """
                        SELECT id, asset_name, asset_type, status,
                               COALESCE(properties->>'Name', asset_name) AS display_name
                        FROM workspace.assets
                        WHERE tenant_id = $1 AND deleted_at IS NULL
                        ORDER BY created_at DESC LIMIT 50
                    """
                    rows = await _fetch(sql, tenant_id)
                return {"success": True, "count": len(rows), "rows": rows,
                        "empty": len(rows) == 0, "table": "workspace.assets", "sql": sql}

        # ── MAINTENANCE ──────────────────────────────────────────
        elif intent == "maintenance":
            if query_type == "count":
                # maintenance_records has no tenant_id column — count all
                sql = "SELECT COUNT(*) FROM workspace.maintenance_records"
                count = int(await _fetchval(sql))
                return {"success": True, "count": count, "rows": [], "empty": count == 0,
                        "table": "workspace.maintenance_records", "sql": sql}
            else:
                sql = """
                    SELECT id, type, status, date, description, cost
                    FROM workspace.maintenance_records
                    ORDER BY created_at DESC LIMIT 20
                """
                rows = await _fetch(sql)
                return {"success": True, "count": len(rows), "rows": rows,
                        "empty": len(rows) == 0, "table": "workspace.maintenance_records", "sql": sql}

        # ── DEPARTMENTS ──────────────────────────────────────────
        elif intent == "departments":
            if query_type == "count":
                sql = "SELECT COUNT(*) FROM workspace.departments WHERE status = 'active'"
                count = int(await _fetchval(sql))
                return {"success": True, "count": count, "rows": [], "empty": count == 0,
                        "table": "workspace.departments", "sql": sql}
            else:
                sql = """
                    SELECT id, name, status, description
                    FROM workspace.departments
                    WHERE status = 'active'
                    ORDER BY name LIMIT 30
                """
                rows = await _fetch(sql)
                return {"success": True, "count": len(rows), "rows": rows,
                        "empty": len(rows) == 0, "table": "workspace.departments", "sql": sql}

        # ── SUMMARY ──────────────────────────────────────────────
        elif intent == "summary":
            counts = {}
            async with pool.acquire() as conn:
                counts["projects"]    = int(await conn.fetchval(
                    "SELECT COUNT(*) FROM workspace.projects WHERE tenant_id = $1", tenant_id))
                counts["projects_active"] = int(await conn.fetchval(
                    "SELECT COUNT(*) FROM workspace.projects WHERE tenant_id = $1 AND status = 'active'", tenant_id))
                counts["employees"]   = int(await conn.fetchval(
                    "SELECT COUNT(*) FROM workspace.employees WHERE tenant_id = $1", tenant_id))
                counts["assets"]      = int(await conn.fetchval(
                    "SELECT COUNT(*) FROM workspace.assets WHERE tenant_id = $1 AND deleted_at IS NULL", tenant_id))
                counts["maintenance"] = int(await conn.fetchval(
                    "SELECT COUNT(*) FROM workspace.maintenance_records"))
            total = sum(counts.values())
            return {
                "success": True, "count": total,
                "rows": [counts], "empty": total == 0,
                "table": "MULTI", "sql": "MULTI-COUNT",
            }

        else:
            return {"success": False, "count": 0, "rows": [], "empty": True,
                    "table": None, "sql": None, "error": "unknown_intent"}

    except Exception as exc:
        logger.error(f"❌ [SQL] intent={intent} error: {exc}")
        return {"success": False, "count": 0, "rows": [], "empty": True,
                "table": None, "sql": None, "error": str(exc)}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# LAYER 3: DirectFormatter
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

_GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
_GROQ_KEY  = os.getenv("GROQ_API_KEY", "")
_GROQ_MODEL = "llama-3.3-70b-versatile"

_SYSTEM_PROMPT = """أنت مساعد بيانات. قواعدك:
1. البيانات المُعطاة لك حقيقية من قاعدة البيانات — استخدمها وأجب عنها مباشرة
2. إذا قيل لك "يوجد N سجل" فهذا صحيح — اذكرها بوضوح
3. أجب بالعربية باختصار ووضوح
4. لا تقل "لا توجد بيانات" إلا إذا كانت قائمة البيانات فارغة تماماً []
5. لا تخترع أي معلومة غير موجودة في البيانات المُعطاة"""


async def format_answer(
    question: str,
    db_result: Dict[str, Any],
    intent: str,
) -> str:
    """
    يُصيغ الإجابة باستخدام Groq.
    إذا كانت النتائج فارغة → يُرجع نصاً مباشراً بدون Groq.
    إذا Groq غير متاح → يُرجع ملخصاً بسيطاً.
    """

    # حالة: 0 نتائج — لا نُرسل للـ LLM
    if db_result.get("empty"):
        table_name = db_result.get("table", "")
        return f"لا توجد بيانات مطابقة لسؤالك في قاعدة البيانات ({table_name})."

    # حالة: خطأ في الاستعلام
    if not db_result.get("success"):
        err = db_result.get("error", "")
        if "TENANT_REQUIRED" in err or "tenant" in err.lower():
            return "لم أستطع تنفيذ الاستعلام: معرّف المؤسسة غير محدد."
        return "حدث خطأ في الاستعلام. يرجى المحاولة مجدداً."

    count = db_result["count"]
    rows  = db_result["rows"]

    # ملخص سريع بدون Groq (للـ count queries)
    if not rows and count > 0:
        intent_ar = {
            "employees":   "موظف",
            "projects":    "مشروع",
            "assets":      "أصل",
            "maintenance": "سجل صيانة",
            "departments": "قسم",
        }.get(intent, "سجل")
        return f"يوجد {count} {intent_ar} في النظام."

    # للـ summary
    if intent == "summary" and rows:
        s = rows[0]
        return (
            f"نظرة عامة على النظام:\n"
            f"• المشاريع: {s.get('projects', 0)} (منها {s.get('projects_active', 0)} نشط)\n"
            f"• الموظفون: {s.get('employees', 0)}\n"
            f"• الأصول: {s.get('assets', 0)}\n"
            f"• سجلات الصيانة: {s.get('maintenance', 0)}"
        )

    # إرسال للـ Groq للصياغة
    if not _GROQ_KEY:
        # fallback بدون Groq
        return _simple_format(intent, count, rows)

    # نُحضّر البيانات — أول 15 سجل فقط، نُحذف الحقول الكبيرة
    trimmed_rows = []
    for r in rows[:15]:
        trimmed = {k: v for k, v in r.items()
                   if v is not None and k not in ("id", "tenant_id", "created_at", "updated_at")}
        trimmed_rows.append(trimmed)

    user_prompt = (
        f"السؤال: {question}\n\n"
        f"⚠️ يوجد {count} سجل حقيقي في قاعدة البيانات. هذه البيانات الحقيقية:\n"
        f"{json.dumps(trimmed_rows, ensure_ascii=False, default=str)}\n\n"
        f"اذكر هذه البيانات بوضوح. لا تقل 'لا توجد بيانات' لأن البيانات موجودة أعلاه."
    )

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                _GROQ_URL,
                headers={"Authorization": f"Bearer {_GROQ_KEY}", "Content-Type": "application/json"},
                json={
                    "model": _GROQ_MODEL,
                    "messages": [
                        {"role": "system", "content": _SYSTEM_PROMPT},
                        {"role": "user",   "content": user_prompt},
                    ],
                    "max_tokens": 500,
                    "temperature": 0.1,
                },
            )
        if resp.status_code == 200:
            return resp.json()["choices"][0]["message"]["content"].strip()
        else:
            logger.warning(f"⚠️ [GROQ] HTTP {resp.status_code} — using fallback")
            return _simple_format(intent, count, rows)
    except Exception as exc:
        logger.warning(f"⚠️ [GROQ] error: {exc} — using fallback")
        return _simple_format(intent, count, rows)


def _simple_format(intent: str, count: int, rows: List[Dict]) -> str:
    """ملخص بسيط بدون LLM — fallback آمن."""
    intent_ar = {
        "employees":   "موظف",
        "projects":    "مشروع",
        "assets":      "أصل",
        "maintenance": "سجل صيانة",
        "departments": "قسم",
    }.get(intent, "سجل")

    if count == 0:
        return f"لا توجد بيانات ({intent_ar})."

    name_keys = ["name", "title", "asset_name", "display_name", "description"]
    names = []
    for r in rows[:10]:
        for k in name_keys:
            if r.get(k):
                names.append(str(r[k]))
                break

    if names:
        names_str = "، ".join(names[:10])
        suffix = f" وآخرون..." if count > 10 else ""
        return f"يوجد {count} {intent_ar}: {names_str}{suffix}."
    return f"يوجد {count} {intent_ar} في النظام."


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# REQUEST / RESPONSE MODELS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class BrainDirectRequest(BaseModel):
    question: str = Field(..., description="السؤال بالعربية أو الإنجليزية")
    context:  Optional[Dict[str, Any]] = Field(default={}, description="سياق إضافي (project_id, ...)")


class BrainDirectResponse(BaseModel):
    answer:    str
    source:    str          # "sql" | "empty" | "no_intent" | "error"
    intent:    str
    count:     int
    evidence:  List[Dict[str, Any]]
    tenant_id: str
    latency_ms: int


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/brain", response_model=BrainDirectResponse, dependencies=_AUTH_DEP)
async def brain_direct(req: BrainDirectRequest, http_request: Request):
    """
    محرك الذكاء المباشر — يقرأ من DB ويُصيغ بـ Groq.

    Headers المطلوبة:
      X-Tenant-ID   : معرّف المؤسسة (إجباري)
      X-User-Role   : دور المستخدم
      X-Staff-Api-Key: مفتاح API

    Body:
      question (str) — السؤال
      context  (obj) — اختياري: {project_id, site_id, ...}
    """
    t0 = time.time()

    # ── Tenant ID إجباري ──────────────────────────────────────
    tenant_id = http_request.headers.get("X-Tenant-ID", "").strip()
    if not tenant_id:
        raise HTTPException(
            status_code=400,
            detail={"code": "TENANT_REQUIRED", "message": "X-Tenant-ID header is required"},
        )

    role = http_request.headers.get("X-User-Role", "unknown")
    context = req.context or {}
    context["role"] = role

    logger.info(f"🧠 [BRAIN_DIRECT] q='{req.question[:60]}' tenant={tenant_id} role={role}")

    # ── Layer 1: Intent Detection (Groq أولاً → كلمات مفتاحية كـ fallback) ──
    # Groq يفهم أي صياغة، وأي لغة، وأي أخطاء إملائية
    intent_result = await groq_parse_intent(req.question)
    intent_source = "groq"

    if intent_result is None or intent_result.get("intent") == "unknown":
        # fallback: كلمات مفتاحية محلية (سريعة + لا تحتاج API)
        kw_result = detect_intent(req.question)
        if intent_result is None:
            intent_result = kw_result
            intent_source = "keywords"
        elif kw_result["intent"] != "unknown":
            # الكلمات المفتاحية عرفت — استخدمها (Groq قال unknown)
            intent_result = kw_result
            intent_source = "keywords_fallback"

    intent     = intent_result["intent"]
    query_type = intent_result["query_type"]

    logger.info(f"🧭 [BRAIN_DIRECT] intent_source={intent_source} intent={intent} type={query_type}")

    if intent == "unknown":
        elapsed = int((time.time() - t0) * 1000)
        logger.info(f"❓ [BRAIN_DIRECT] unknown intent (source={intent_source}) in {elapsed}ms")
        return BrainDirectResponse(
            answer=(
                "لم أتمكن من فهم سؤالك. يمكنني الإجابة عن:\n"
                "• الموظفين (كم عددهم، قائمتهم)\n"
                "• المشاريع (كم عددها، قائمتها)\n"
                "• الأصول والبنية التحتية\n"
                "• الصيانة والأعطال\n"
                "• الأقسام والإدارات\n"
                "• ملخص عام للنظام"
            ),
            source="no_intent",
            intent="unknown",
            count=0,
            evidence=[],
            tenant_id=tenant_id,
            latency_ms=elapsed,
        )

    # ── Layer 2: SQL Execution ────────────────────────────────
    from db import get_pool
    pool = get_pool()
    if pool is None:
        raise HTTPException(status_code=503, detail={"code": "DB_UNAVAILABLE", "message": "Database pool not ready"})

    db_result = await execute_query(intent, query_type, tenant_id, pool, context)

    if not db_result["success"] and not db_result["empty"]:
        elapsed = int((time.time() - t0) * 1000)
        return BrainDirectResponse(
            answer=f"حدث خطأ في الاستعلام: {db_result.get('error', 'خطأ غير معروف')}",
            source="error",
            intent=intent,
            count=0,
            evidence=[],
            tenant_id=tenant_id,
            latency_ms=elapsed,
        )

    # ── Layer 3: Format Answer ────────────────────────────────
    answer = await format_answer(req.question, db_result, intent)

    elapsed = int((time.time() - t0) * 1000)
    source = "empty" if db_result["empty"] else "sql"

    logger.info(
        f"✅ [BRAIN_DIRECT] intent={intent} count={db_result['count']} "
        f"source={source} in {elapsed}ms"
    )

    return BrainDirectResponse(
        answer=answer,
        source=source,
        intent=intent,
        count=db_result["count"],
        evidence=db_result["rows"][:10],
        tenant_id=tenant_id,
        latency_ms=elapsed,
    )
