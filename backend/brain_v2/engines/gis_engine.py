"""
brain_v2/engines/gis_engine.py
يستخرج الإحداثيات من السؤال ويستعلم عن أقرب الأصول جغرافياً عبر PostGIS.
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any

from ..utils.groq_client import call_groq
from ..utils.sql_executor import run_select

logger = logging.getLogger("brain_v2.gis_engine")

_COORD_SYSTEM = """\
استخرج الإحداثيات الجغرافية من النص.
أعد JSON فقط بهذا الشكل:
{"lat": float_or_null, "lon": float_or_null, "asset_type_hint": "pump|pipe|station|asset"}
إذا لم تجد إحداثيات واضحة، أعد {"lat": null, "lon": null, "asset_type_hint": "asset"}
لا تضف أي نص خارج JSON.
"""

_GIS_SYSTEM = """\
أنت محلل بيانات جغرافية. لديك نتائج بحث عن أقرب الأصول لموقع معين.
اشرح النتيجة بالعربية بإيجاز:
- اذكر اسم الأصل الأقرب ونوعه.
- اذكر المسافة بالكيلومتر (مقرّبة لـ 3 أرقام عشرية).
- إذا كانت هناك عدة نتائج، رتّبها من الأقرب للأبعد.
"""


async def run(
    question: str,
    *,
    tenant_id: str,
    role: str,
) -> dict[str, Any]:
    """يعيد: {answer, assets, sql, count, source}"""

    # ─── 1. استخراج الإحداثيات ───
    coord: dict = {}
    try:
        raw = await call_groq(question, system=_COORD_SYSTEM, temperature=0.0, max_tokens=128)
        match = re.search(r"\{.*?\}", raw, re.DOTALL)
        if match:
            coord = json.loads(match.group())
    except Exception as e:
        logger.debug(f"[gis_engine] coord extraction failed: {e}")

    lat = coord.get("lat")
    lon = coord.get("lon")
    asset_hint = coord.get("asset_type_hint", "asset")

    # ─── 2. بناء SQL ───
    if lat is not None and lon is not None:
        # فلتر نوع الأصل إن وُجد
        filter_clause = ""
        if asset_hint and asset_hint not in ("asset", ""):
            # نهرب القيمة يدوياً (asset_hint يأتي من Groq، محدود بكلمات مفتاحية)
            safe_hint = re.sub(r"[^a-zA-Z]", "", asset_hint.lower())[:20]
            filter_clause = f"AND LOWER(asset_type) LIKE '%{safe_hint}%'"

        sql = f"""
SELECT
  asset_name,
  asset_type,
  asset_id,
  status,
  ROUND(
    ST_Distance(
      geography(geometry),
      geography(ST_SetSRID(ST_MakePoint({float(lon)}, {float(lat)}), 4326))
    )::numeric / 1000,
    3
  ) AS distance_km
FROM workspace.assets
WHERE geometry IS NOT NULL
  AND deleted_at IS NULL
  {filter_clause}
ORDER BY
  ST_Distance(
    geography(geometry),
    geography(ST_SetSRID(ST_MakePoint({float(lon)}, {float(lat)}), 4326))
  ) ASC
LIMIT 5
""".strip()
    else:
        # لا إحداثيات — أعد قائمة الأصول ذات الإحداثيات
        sql = """
SELECT asset_name, asset_type, asset_id, status,
       ST_AsText(geometry) AS location
FROM workspace.assets
WHERE geometry IS NOT NULL AND deleted_at IS NULL
LIMIT 10
""".strip()

    # ─── 3. تنفيذ الاستعلام ───
    try:
        rows = await run_select(sql, tenant_id=tenant_id)
    except Exception as e:
        logger.warning(f"[gis_engine] spatial query failed: {e}")
        return {
            "answer": f"فشل الاستعلام الجغرافي: {e}",
            "assets": [],
            "sql":    sql,
            "count":  0,
            "source": "gis",
        }

    if not rows:
        return {
            "answer": "لم أجد أصولاً جغرافية مطابقة في قاعدة البيانات.",
            "assets": [],
            "sql":    sql,
            "count":  0,
            "source": "gis",
        }

    # ─── 4. تلخيص عبر Groq ───
    try:
        summary_prompt = (
            f"السؤال: {question}\n\n"
            f"الموقع المرجعي: ({lat}, {lon})\n\n"
            f"النتائج:\n{json.dumps(rows, ensure_ascii=False, default=str)}"
        )
        answer = await call_groq(summary_prompt, system=_GIS_SYSTEM, max_tokens=512)
    except Exception:
        if lat is not None and rows:
            top = rows[0]
            dist = top.get("distance_km", "؟")
            answer = (
                f"أقرب أصل للموقع ({lat}, {lon}):\n"
                f"• الاسم: {top.get('asset_name', '؟')}\n"
                f"• النوع: {top.get('asset_type', '؟')}\n"
                f"• المسافة: {dist} كم"
            )
        else:
            answer = f"تم إيجاد {len(rows)} أصل جغرافي."

    return {
        "answer": answer,
        "assets": rows,
        "sql":    sql,
        "count":  len(rows),
        "source": "gis",
    }
