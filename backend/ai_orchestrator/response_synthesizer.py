"""
Response Synthesizer - محرك تخليق الاستجابات
=============================================

Phase 14D — Controlled LLM Formatting

LLM دوره: صياغة لغوية فقط لملخص هيكلي مُعدّ مسبقاً.
LLM لا يرى البيانات الخام. LLM لا يستنتج أرقاماً.

التدفق الصحيح:
  tool_data (raw DB rows)
    → _build_structured_summary()   ← حتمي — لا LLM
    → _generate_with_llm(summary)   ← LLM يُعيد الصياغة باللغة العربية فقط
    → response

اللُّغة فقط — القرارات لا.
"""

import logging
import json
from decimal import Decimal
from datetime import datetime, date
from typing import Dict, Any, List, Optional
import traceback

# Import TaskType for LLM routing
from ai_model_router import TaskType

logger = logging.getLogger(__name__)


class DecimalEncoder(json.JSONEncoder):
    """Custom JSON encoder for Decimal, datetime, and date objects"""
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        elif isinstance(obj, (datetime, date)):
            return obj.isoformat()
        return super().default(obj)


class ResponseSynthesizer:
    """
    محرك تخليق الاستجابات — Phase 14D

    القانون: LLM يُصيغ ملخصاً هيكلياً حتمياً فقط.
    اللُّغة فقط. القرارات لا. الأرقام لا تُستنتج.
    """

    def __init__(self, llm_router=None):
        if not llm_router:
            logger.warning("⚠️ [SYNTHESIZER] No LLM router — text formatting will use structured fallback")
        self.llm_router = llm_router
        logger.info("🎨 Response Synthesizer initialized — Phase 14D (controlled LLM formatting)")
    
    async def synthesize(
        self,
        user_query: str,
        tool_data: Dict[str, Any],
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Synthesize natural response from tool data using LLM ONLY
        
        Args:
            user_query: Original user question
            tool_data: Raw data from tool execution
            context: Conversation context
        
        Returns:
            Dict with answer, confidence, source
        """
        logger.info(f"🎨 [SYNTHESIZER] Processing: {user_query[:50]}...")
        
        context = context or {}
        
        try:
            # ── PHASE 1A: GROUNDED CONTRACT CHECK ──────────────────────────────
            # If tool returned no_data=True or grounded=False, return immediately
            # without calling LLM for facts. LLM is only used for polite guidance.
            # S9.1 exception: if broker_context is present and has real data,
            # allow the request through to the phrasing path.
            _data = tool_data.get("data", {})
            _grounded = tool_data.get("grounded", True)  # default True for legacy results
            _no_data = _data.get("no_data", False)
            _has_broker = bool(
                (_data.get("broker_context"))        # via tool_data.data (post-propagation)
                or (context.get("broker_context"))   # via norm.context (primary S9.1 path)
            )
            
            if (_no_data or _grounded is False) and not _has_broker:
                # Phase 13F: no-data still passes through LLM with a controlled prompt
                logger.info(f"🔒 [SYNTHESIZER] Grounded=False — routing through LLM (no-data path)")
                return await self._synthesize_no_data(user_query=user_query, context=context)
            elif (_no_data or _grounded is False) and _has_broker:
                # S9.1: broker context available — allow phrasing path but note no primary data
                logger.info(f"🛰️ [SYNTHESIZER] Grounded=False but broker context present — using broker path")
                if isinstance(_data, dict):
                    _data["no_data"] = False   # allow structured summary to render
            # ── END GROUNDED CHECK ──────────────────────────────────────────────

            # Check if tool execution was successful
            if not tool_data.get("success", True):
                # Tool failed - explain error via LLM
                logger.warning(f"⚠️ [SYNTHESIZER] Tool failed, using LLM to explain error")
                return await self._explain_error_with_llm(
                    user_query=user_query,
                    error=tool_data.get("errors", ["Unknown error"]),
                    context=context
                )
            
            # Detect if spatial query (also check tool_data for Phase 13 spatial stubs)
            is_spatial = self._is_spatial_query(user_query)
            if not is_spatial:
                _d = tool_data.get("data", {})
                # Check nested keys (e.g., spatial_result, twin_result, risk_result)
                _nested = next((v for v in _d.values() if isinstance(v, dict) and v.get("map_action")), None)
                is_spatial = _nested is not None

            # ── Phase 14D: بناء الملخص الهيكلي قبل LLM ────────────────────
            # LLM لا يرى البيانات الخام — يرى الملخص فقط
            structured_summary = self._build_structured_summary(
                tool_data=tool_data,
                user_query=user_query,
            )
            logger.info(
                f"📋 [SYNTHESIZER] Structured summary built: "
                f"{structured_summary.get('rows_count',0)} rows, "
                f"source={structured_summary.get('source')}"
            )
            # ── END Phase 14D ───────────────────────────────────────────────

            # Generate natural language response using LLM (summary only)
            logger.info(f"🧠 [SYNTHESIZER] Sending structured summary to LLM for phrasing")
            response_text = await self._generate_with_llm(
                user_query=user_query,
                structured_summary=structured_summary,
                context=context
            )
            
            # Extract map actions if spatial
            map_actions = None
            if is_spatial:
                map_actions = self._extract_map_actions(
                    user_query=user_query,
                    tool_data=tool_data
                )
            
            return {
                "success": True,
                "answer": response_text,
                "confidence": 0.95,
                "source": "db_grounded",
                "map_actions": map_actions,
                "rows_count": structured_summary.get("rows_count", 0),
                "metadata": {
                    "synthesized": True,
                    "spatial": is_spatial,
                    "llm_used": True,
                    "llm_role": "phrasing_only",       # Phase 14D
                    "raw_data_sent_to_llm": False,     # Phase 14D
                    "structured_summary_used": True,   # Phase 14D
                }
            }
            
        except Exception as e:
            logger.error(f"❌ [SYNTHESIZER] LLM synthesis failed: {e}")
            logger.error(traceback.format_exc())
            
            # Even for errors, try to use LLM
            try:
                return await self._explain_error_with_llm(
                    user_query=user_query,
                    error=[str(e)],
                    context=context
                )
            except Exception as e2:
                logger.error(f"❌ [SYNTHESIZER] LLM error explanation also failed: {e2}")
                # Last resort - but still not a template
                return {
                    "success": False,
                    "answer": f"عذراً، حدث خطأ في النظام: {str(e)}",
                    "confidence": 0.0,
                    "source": "error",
                    "map_actions": None,
                    "metadata": {"error": str(e)}
                }
    
    def _is_spatial_query(self, query: str) -> bool:
        """Check if query is spatial/location-based"""
        
        spatial_keywords = [
            "أين", "موقع", "مكان", "خريطة", "قريب", "بعيد",
            "توجد", "يقع", "منطقة", "إحداثيات", "مسار",
            "حرم", "تقاطع", "تحليل مكاني", "خريطة حرارية",
            "ارسم", "ابحث", "buffer", "nearby", "heatmap", "intersect",
            "where", "location", "map", "near", "far", "coordinates"
        ]
        
        query_lower = query.lower()
        return any(keyword in query_lower for keyword in spatial_keywords)
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # Phase 14D — Structured Summary Builder (DETERMINISTIC, NO LLM)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    def _build_structured_summary(
        self,
        tool_data: Dict[str, Any],
        user_query: str,
    ) -> Dict[str, Any]:
        """
        Phase 14D — يبني ملخصاً هيكلياً حتمياً من نتائج التنفيذ.
        لا يستدعي LLM. لا يستنتج. يعكس فقط ما في البيانات.

        Output keys:
          rows_count  — العدد الفعلي للصفوف
          total       — الإجمالي (إن وُجد)
          source      — مصدر البيانات
          target      — projects / assets / employees / ...
          items       — أول 20 عنصر كـ list (للعرض)
          stats       — إحصائيات مشتقة مباشرة (count، status_counts ...)
          no_data     — True إذا لم تُعد صفوف
        """
        data = tool_data.get("data", {}) or {}
        success = tool_data.get("success", True)
        source = tool_data.get("method") or tool_data.get("source") or "db"

        # ── كشف الحاوية الرئيسية ──────────────────────────────────────
        # قد تكون البيانات في data["data"] أو data["projects"] أو data["employees"]
        _LIST_KEYS = ("data", "projects", "employees", "assets", "features",
                      "records", "rows", "results")
        items: list = []
        target = "unknown"

        if isinstance(data, list):
            items = data
        elif isinstance(data, dict):
            for k in _LIST_KEYS:
                if isinstance(data.get(k), list):
                    items = data[k]
                    target = k
                    break
            # multi-entity result (result_0, result_1, ...)
            _multi_keys = [k for k in data if k.startswith("result_")]
            if _multi_keys and not items:
                merged: list = []
                for mk in sorted(_multi_keys):
                    sub = data[mk]
                    if isinstance(sub, dict):
                        sub_items = sub.get("data") or sub.get("projects") or sub.get("employees") or []
                        if isinstance(sub_items, list):
                            merged.extend(sub_items)
                items = merged
                target = "multi"

        rows_count = len(items)
        total = (
            tool_data.get("total")
            or (data.get("total") if isinstance(data, dict) else None)
            or (data.get("count") if isinstance(data, dict) else None)
            or rows_count
        )

        # ── إحصائيات مشتقة (بدون LLM) ───────────────────────────────
        stats: Dict[str, Any] = {}
        if items and isinstance(items[0], dict):
            # عد حسب الحالة
            if "status" in items[0]:
                status_counts: Dict[str, int] = {}
                for row in items:
                    s = str(row.get("status", "Unknown"))
                    status_counts[s] = status_counts.get(s, 0) + 1
                stats["status_counts"] = status_counts
            # أول 5 أسماء / عناوين
            name_key = next((k for k in ("name", "project_name", "full_name", "title") if k in items[0]), None)
            if name_key:
                stats["sample_names"] = [str(r.get(name_key, "")) for r in items[:5]]

        # S9.1: extract broker_context so the phrasing prompt can cite it
        broker_context = (
            data.get("broker_context")                                   # injected by broker_merge
            or (tool_data.get("context") or {}).get("broker_context")   # fallback
        )

        return {
            "rows_count":     rows_count,
            "total":          total,
            "target":         target,
            "source":         source,
            "items":          items[:20],   # أقصى 20 عنصر للـ prompt
            "stats":          stats,
            "no_data":        rows_count == 0 or not success,
            "broker_context": broker_context,  # S9.1 — None if no broker enrichment
        }

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    async def _generate_with_llm(
        self,
        user_query: str,
        context: Dict[str, Any],
        structured_summary: Optional[Dict[str, Any]] = None,
        # الحقل القديم — محجوب عن المسار الجديد
        tool_data: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Phase 14D — LLM للصياغة فقط.

        يستقبل ملخصاً هيكلياً حتمياً ويُعيد جملاً عربية.
        لا يرى البيانات الخام. لا يستنتج أرقاماً.
        """
        
        # ── Phase 14D: build prompt from structured_summary only ──────
        if structured_summary is not None:
            prompt = self._build_phrasing_prompt(
                user_query=user_query,
                structured_summary=structured_summary,
                context=context,
            )
        elif tool_data is not None:
            # مسار قديم fallback (للمسارات التي لا تمر بـ synthesize الرئيسية)
            prompt = self._build_llm_prompt(
                user_query=user_query,
                tool_data=tool_data,
                context=context,
            )
        else:
            prompt = f"أجب عن السؤال التالي بجملة مختصرة:\n{user_query}\nالرد:"
        
        logger.info(f"🧠 [SYNTHESIZER] Sending to LLM (prompt length: {len(prompt)} chars)")
        
        # Determine max_tokens and temperature based on response type
        # Phase 13E: lower temperature for concise factual answers
        # S9.1: broker-enriched answers need more tokens for metric list + caveats
        _has_broker = bool(structured_summary and structured_summary.get("broker_context")) or bool(context.get("broker_context"))
        max_tokens = 2000 if context.get("detailed_response", False) else (900 if _has_broker else 600)
        temperature = 0.8 if context.get("detailed_response", False) else 0.3
        
        # Call LLM with proper TaskType enum
        result = await self.llm_router.generate(
            prompt=prompt,
            task_type=TaskType.NATURAL_LANGUAGE,
            max_tokens=max_tokens,
            temperature=temperature
        )
        
        response = result.get("response", "").strip()
        
        if not response:
            raise ValueError("LLM returned empty response")
        
        logger.info(f"✅ [SYNTHESIZER] LLM response generated ({len(response)} chars)")
        
        return response

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # Phase 14D — Phrasing Prompt (structured_summary → Arabic sentence)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    def _build_phrasing_prompt(
        self,
        user_query: str,
        structured_summary: Dict[str, Any],
        context: Dict[str, Any],
    ) -> str:
        """
        Phase 14D — يبني prompt آمناً للـ LLM.
        LLM يرى فقط الملخص الهيكلي (أرقام وأسماء جاهزة).
        LLM لا يرى البيانات الخام ولا JSON الكامل.

        القانون:
          - كل رقم في الرد يجب أن يُطابق rows_count أو total أو stats.
          - ممنوع على LLM اختراع أرقام أو إضافة معلومات.
        """
        rows_count = structured_summary.get("rows_count", 0)
        total      = structured_summary.get("total", rows_count)
        target     = structured_summary.get("target", "")
        stats      = structured_summary.get("stats", {})
        items      = structured_summary.get("items", [])
        no_data    = structured_summary.get("no_data", False)
        # S9.1: broker_ctx from structured_summary (tool_data path) OR context (norm.context path)
        broker_ctx = (
            structured_summary.get("broker_context")
            or context.get("broker_context")
        )

        # إذا لا توجد بيانات أولية ولا سياق وسيط → prompt مختصر جداً
        if (no_data or rows_count == 0) and not broker_ctx:
            return (
                f"السؤال: {user_query}\n\n"
                "النتيجة: لا توجد بيانات في قاعدة البيانات لهذا الاستعلام.\n\n"
                "اكتب جملة عربية واحدة مختصرة تُبلِّغ المستخدم بعدم وجود بيانات. "
                "لا تضف معلومات إضافية.\nالرد:"
            )
        # S9.1: broker context present even with no primary data — mark for broker-only block
        _broker_only = (no_data or rows_count == 0) and bool(broker_ctx)

        # بناء ملخص نصي محدد (الأرقام جاهزة — LLM يُعيد الصياغة فقط)
        summary_lines = []
        if _broker_only:
            summary_lines.append("ملاحظة: لا توجد بيانات أولية في قاعدة البيانات لهذا الاستعلام.")
            summary_lines.append("الإجابة تعتمد حصراً على سياق وسيط الزمان والمكان أدناه.")
        else:
            summary_lines.append(f"العدد المُعاد: {rows_count} سجل")
            if total and total != rows_count:
                summary_lines.append(f"الإجمالي في قاعدة البيانات: {total}")
            if target and target not in ("unknown", "multi"):
                summary_lines.append(f"نوع البيانات: {target}")

        if stats.get("status_counts"):
            sc_lines = ", ".join(
                f"{k}: {v}" for k, v in stats["status_counts"].items()
            )
            summary_lines.append(f"التوزيع حسب الحالة: {sc_lines}")

        if stats.get("sample_names"):
            names_str = "، ".join(stats["sample_names"])
            summary_lines.append(f"أمثلة (أول {len(stats['sample_names'])}): {names_str}")

        # workspace context إن وجد
        workspace_line = ""
        wc = context.get("workspace_context")
        if wc:
            workspace_line = f"\nسياق مساحة العمل: {wc}"

        summary_text = "\n".join(summary_lines)

        # ── S9.1: Broker context block ────────────────────────────────────────
        broker_section = ""
        if broker_ctx and isinstance(broker_ctx, dict):
            _scene   = broker_ctx.get("scene_uid") or "—"
            _date    = broker_ctx.get("scene_date") or "—"
            _tmatch  = broker_ctx.get("temporal_match_ar") or broker_ctx.get("temporal_match") or "—"
            _tqual   = broker_ctx.get("temporal_quality_ar") or "—"
            _conf    = broker_ctx.get("confidence_ar") or broker_ctx.get("confidence") or "—"
            _dtype   = broker_ctx.get("data_type") or "—"
            _domain  = broker_ctx.get("domain") or "—"
            _real    = broker_ctx.get("data_is_real")
            _real_ar = "حقيقية (رصد فعلي)" if _real else ("محاكاة" if _real is False else "غير محدد")
            _limits  = broker_ctx.get("limitations") or []

            broker_lines = [
                f"\n━━━ سياق وسيط الزمان والمكان (S9.1) ━━━",
                f"المجال المعني: {_domain}",
                f"مشهد الأقمار الصناعية: {_scene} ({_date})",
                f"جودة البيانات الزمنية: {_tqual} — {_tmatch}",
                f"نوع البيانات: {_real_ar}",
                f"موثوقية الإجمالية: {_conf} ({_dtype})",
            ]

            # render each group's metrics
            _groups = broker_ctx.get("context_groups") or []
            for grp in (_groups if isinstance(_groups, list) else []):
                glabel = grp.get("group_label_ar") or grp.get("group_label") or grp.get("group_id", "")
                broker_lines.append(f"\n  [{glabel}]")
                for m in (grp.get("metrics") or []):
                    src_ar = {
                        "observed":    "مُقاس",
                        "estimated":   "مُقدَّر",
                        "interpreted": "مُفسَّر",
                        "inferred":    "مُستنتَج",
                        "recommended": "موصى به",
                        "unavailable": "غير متوفر",
                    }.get(m.get("source_type", ""), m.get("source_type", ""))
                    unit = m.get("unit") or ""
                    val  = m.get("value")
                    if val is not None:
                        broker_lines.append(f"  • {m.get('label','')}: {val}{unit} [{src_ar}]")

            # limitations
            if _limits:
                broker_lines.append("تحفظات:")
                for lim in _limits[:4]:
                    broker_lines.append(f"  ⚠ {lim}")

            # recommendations
            _recs = broker_ctx.get("recommendations") or []
            if _recs:
                broker_lines.append("توصيات البيانات:")
                for rec in _recs[:3]:
                    txt = rec.get("text") if isinstance(rec, dict) else str(rec)
                    if txt:
                        broker_lines.append(f"  → {txt}")

            broker_section = "\n".join(broker_lines)
        # ── END S9.1 broker section ───────────────────────────────────────────

        # ── S10: Quantified Intelligence + Department Handoff section ─────────
        s10_section = ""
        _handoff = (
            context.get("department_handoff")
            or structured_summary.get("department_handoff")
            or (context.get("data") or {}).get("department_handoff")
        )
        _deficit = (
            context.get("deficit_estimate")
            or structured_summary.get("deficit_estimate")
        )
        _qi = (
            context.get("quantified_intelligence")
            or structured_summary.get("quantified_intelligence")
        )

        if _handoff and isinstance(_handoff, dict):
            s10_lines = ["\n━━━ العقد الوظيفي المُخصَّص (S10) ━━━"]
            dept = _handoff.get("department") or "—"
            summary_ar = _handoff.get("human_summary") or ""
            s10_lines.append(f"الجهة المستهدفة: {dept}")
            if summary_ar:
                s10_lines.append(f"الملخص: {summary_ar}")
            # Top-3 machine_usable key-values
            mu = _handoff.get("machine_usable") or {}
            kv_lines = []
            for k, v in list(mu.items())[:8]:
                if v is not None and k not in ("scene_uid",):
                    kv_lines.append(f"  • {k}: {v}")
            if kv_lines:
                s10_lines.append("بيانات مرجعية:")
                s10_lines.extend(kv_lines)
            s10_section = "\n".join(s10_lines)
        elif _deficit and isinstance(_deficit, dict):
            # fallback: no handoff but deficit estimate available
            s10_lines = ["\n━━━ تقدير الاحتياجات (S10) ━━━"]
            deficits = _deficit.get("deficits") or []
            for d in deficits[:3]:
                label = d.get("label_ar") or d.get("label") or "—"
                tier  = d.get("need_tier") or "—"
                s10_lines.append(f"  • {label}: {tier}")
            cannot = _deficit.get("cannot_estimate") or []
            if cannot:
                names = [c.get("label_ar") or "" for c in cannot[:3] if c]
                s10_lines.append(f"  غير قابل للحساب: {', '.join(n for n in names if n)}")
            s10_section = "\n".join(s10_lines)
        # ── END S10 section ───────────────────────────────────────────────────

        _broker_rules = (
            "\n✅ استخدم بيانات وسيط الزمان والمكان لإثراء الإجابة.\n"
            "✅ لكل قيمة: اذكر المصدر بين قوسين (مُقاس / مُقدَّر / مُستنتَج / غير متوفر).\n"
            "✅ نبّه إلى التحفظات إذا كانت الموثوقية منخفضة أو البيانات محاكاة.\n"
            if broker_ctx else ""
        )

        _s10_rules = (
            "\n✅ إذا وُجد عقد وظيفي: ابدأ بالملخص التنفيذي ثم أهم 3 محاور.\n"
            "✅ اذكر مستوى الاحتياج (عاجلة/مرتفعة/متوسطة) لكل بند.\n"
            "✅ لا تتجاوز 4 جمل في الإجابة المُنجزة.\n"
            if (_handoff or _deficit) else ""
        )

        prompt = (
            f"أنت الراصد — عقل رقمي يُبلِّغ المسؤولين بالحقائق.\n\n"
            f"سؤال المستخدم: {user_query}{workspace_line}\n\n"
            f"الملخص الحتمي (الأرقام مؤكدة — لا تغيّرها):\n"
            f"{summary_text}"
            f"{broker_section}"
            f"{s10_section}\n\n"
            f"قواعد صارمة:\n"
            f"❌ ممنوع: اختراع أرقام أو تقديرات.\n"
            f"❌ ممنوع: إضافة معلومات غير موجودة في الملخص.\n"
            f"✅ ابدأ بالرقم الرئيسي مباشرة.\n"
            f"✅ جملة أو جملتان بالعربية.\n"
            f"✅ إذا طُلبت قائمة: اذكر الأسماء الواردة في الأمثلة فقط.\n"
            f"{_broker_rules}"
            f"{_s10_rules}\n"
            f"الرد:"
        )
        return prompt

    def _build_llm_prompt(
        self,
        user_query: str,
        tool_data: Dict[str, Any],
        context: Dict[str, Any]
    ) -> str:
        """
        Build enhanced prompt for LLM with REAL data
        
        CRITICAL: This prompt forces LLM to use REAL data only.
        """
        
        data = tool_data.get("data", {})

        # For multi-entity results, build a compact summary instead of full JSON
        # to avoid token overflow and LLM stopping after the first entity
        _data_keys = list(data.keys()) if isinstance(data, dict) else []
        _is_multi = len(_data_keys) >= 2 and all(k.startswith("result_") for k in _data_keys)
        if _is_multi:
            compact = {}
            for k, v in data.items():
                if isinstance(v, dict):
                    # Keep count + first 5 items compactly
                    items = v.get("data") or v.get("projects") or v.get("employees") or []
                    compact[k] = {
                        "count": v.get("count") or v.get("total") or len(items),
                        "items": items[:5] if isinstance(items, list) else items,
                    }
                else:
                    compact[k] = v
            data_json = json.dumps(compact, ensure_ascii=False, indent=2, cls=DecimalEncoder)
        else:
            data_json = json.dumps(data, ensure_ascii=False, indent=2, cls=DecimalEncoder)
        
        # Add conversation context if available
        conversation_summary = ""
        if context.get("conversation_context"):
            conversation_summary = context["conversation_context"].get_context_summary()

        # Phase 12.3B: Include raw conversation history from frontend (last 3 messages)
        # This ensures follow-up questions like "ما هي النتائج؟" can reference the previous analysis
        frontend_history = context.get("conversation_history") or ""

        # Add workspace context if available (injected from frontend)
        workspace_context_line = ""
        if context.get("workspace_context"):
            workspace_context_line = f"\n\nسياق مساحة العمل الحالية:\n{context['workspace_context']}"
        if frontend_history:
            workspace_context_line += f"\n\nتاريخ المحادثة السابق:\n{frontend_history}"
        
        # Check if detailed response is requested (e.g., from Telegram bot)
        is_detailed = context.get("detailed_response", False)
        is_telegram = context.get("telegram_format", False)
        
        # Build response guidelines based on context
        if is_detailed:
            # Detailed response for Telegram/chat interfaces
            response_guidelines = """CRITICAL INSTRUCTIONS - MUST FOLLOW EXACTLY:
============================================

You MUST provide a COMPREHENSIVE, DETAILED response following this EXACT structure:

📊 **Start with the main statistic** (e.g., "يوجد 21 مشروعاً في النظام")

📈 **Group by Status** (REQUIRED - list ALL statuses):
• حالة 1: X مشاريع
  - Example 1
  - Example 2
• حالة 2: X مشاريع
  - Example 1
  - Example 2

💰 **Budget Analysis** (REQUIRED):
• الأعلى: [Project name] ([budget])
• الأدنى: [Project name] ([budget])
• المتوسط: [average]

📍 **Locations** (REQUIRED - list at least 5-7 cities):
• [City 1]: X مشاريع
• [City 2]: X مشاريع
...

📋 **Project Examples** (REQUIRED - list at least 10-15 projects with details):
1. [Project Name] - [Location] - [Status] - [Budget]
2. [Project Name] - [Location] - [Status] - [Budget]
3. ...

Use emojis: 📊 📈 📍 💰 ✅ ⚠️ ❌ 📋 🏗️

MINIMUM LENGTH: 500 words in Arabic
MAXIMUM LENGTH: 1500 words

DO NOT SUMMARIZE. INCLUDE ALL AVAILABLE DATA."""
        else:
            # ── Phase v3: Human-like concise response ──────────────────────────
            _list_request = any(kw in user_query for kw in [
                "نبذة", "ملخص", "قائمة", "تفاصيل", "تقرير", "أسماء", "اسماء",
                "list", "overview", "details", "report"
            ])
            _detail_rule = (
                "✅ اذكر الإجمالي أولاً ثم أدرج البنود بالاسم والقيمة (سطر لكل بند)"
                if _list_request else
                "✅ جملة أو جملتان — ابدأ بالرقم أو الحقيقة الرئيسية مباشرة"
            )
            response_guidelines = f"""أنت "الراصد" — العقل الرقمي السيادي. تتحدث كخبير بشري، لا كبرنامج.

شخصيتك: دافئ، مختصر، ذكي.

قواعد الرد الصارمة:
❌ ممنوع: "يوجد X في النطاق الحالي" — استبدلها بـ "في منطقتك على الخريطة..."
❌ ممنوع: "توسيع النطاق سيكشف..." أو أي تلميح مكاني في وضع الدردشة
❌ ممنوع: عناوين أقسام هيكلية ("الحقيقة أولاً"، "التفسير"...)
❌ ممنوع: اختراع أرقام أو توصيات غير موجودة في البيانات
❌ ممنوع: "يوجد 15 موظف" عند الحديث عن المستشفيات — وضّح مصدر الرقم
{_detail_rule}
✅ إذا البيانات تخص مستشفيات: "في مستشفيات المنطقة..."
✅ إذا البيانات تخص النظام الإداري: "في النظام الإداري..."
✅ إذا لا توجد بيانات: "ما عندي هذه المعلومة الآن. بس عندي [X]. تبي تفاصيله؟"
✅ إذا الرقم من جدول الموظفين الإداريين: وضّح ذلك صراحةً

أمثلة على الأسلوب المطلوب:
- "في مستشفيات المنطقة 7 مستشفيات. أكبرها طرابلس الجامعي بـ 1,450 سرير."
- "الطاقم الطبي الإجمالي 7,050 موظف. تبي تفاصيل كل مستشفى؟"
- "ما عندي بيانات التخصصات في هذا الملف، بس عندي إجمالي الأسرة (3,200). تبي؟"
- "في النظام الإداري 15 موظف. أما الطواقم الطبية فـ 7,050. أيهم تقصد؟"

تذكر: تتحدث مع إنسان — لا تكتب تقريراً فنياً."""
        
        # Detect multi-entity (data has multiple top-level keys like result_0, result_1)
        _data_keys = list(data.keys()) if isinstance(data, dict) else []
        _is_multi = len(_data_keys) >= 2 and all(k.startswith("result_") for k in _data_keys)
        if _is_multi:
            _multi_rule = "✅ مطلوب: اعرض نبذة منفصلة لكل نوع بيانات في البيانات — فقرة لكل مجموعة مع الأسماء والأرقام الأساسية"
        else:
            _multi_rule = ""

        prompt = f"""أنت محرك ذكاء اصطناعي تشغيلي لإدارة المدن والبنية التحتية.

سؤال المستخدم:
{user_query}{workspace_context_line}

البيانات من محركات النظام:
```json
{data_json}
```

{f"السياق السابق:\n{conversation_summary}\n" if conversation_summary else ""}

مهمتك: أجب مباشرة على السؤال بناءً على البيانات أعلاه فقط.

{response_guidelines}
{_multi_rule}

الرد:"""
        
        return prompt
    
    async def _explain_error_with_llm(
        self,
        user_query: str,
        error: List[str],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Explain errors using LLM in user-friendly way
        
        Even errors go through LLM!
        """
        
        error_text = "\n".join(error[:3])  # First 3 errors
        
        prompt = f"""أنت نظام إدارة مدن رقمي.

طلب المستخدم:
{user_query}

واجه النظام خطأً داخلياً أثناء المعالجة.

أخبر المستخدم بجملة واحدة مباشرة أن الطلب لم يُكتمل، دون تفاصيل تقنية.

الرد:"""
        
        logger.info(f"🧠 [SYNTHESIZER] Using LLM to explain error")
        
        try:
            result = await self.llm_router.generate(
                prompt=prompt,
                task_type=TaskType.NATURAL_LANGUAGE,
                max_tokens=100,
                temperature=0.3
            )
            
            response = result.get("response", "لم يُكتمل الطلب بسبب خطأ في النظام.").strip()
            
            return {
                "success": False,
                "answer": response,
                "confidence": 0.7,
                "source": "llm_error_handler",
                "map_actions": None,
                "metadata": {"error_explained": True}
            }
        
        except Exception as e:
            logger.error(f"❌ [SYNTHESIZER] LLM error explanation failed: {e}")
            return {
                "success": False,
                "answer": f"عذراً، واجه النظام مشكلة: {error_text[:100]}",
                "confidence": 0.0,
                "source": "fallback_error",
                "map_actions": None,
                "metadata": {"error": str(e)}
            }
    
    async def _synthesize_no_data(
        self,
        user_query: str,
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Phase 13F: Route no-data through LLM with a controlled, minimal prompt.
        LLM is instructed to produce exactly one Arabic sentence about no data.
        """
        no_data_prompt = (
            f"السؤال: {user_query}\n\n"
            "لا توجد بيانات متاحة في نطاق هذا الاستعلام في الوقت الحالي.\n\n"
            "اكتب جملة واحدة مختصرة باللغة العربية تُبلِّغ المستخدم بعدم توفر البيانات. "
            "لا تضف تفاصيل أو تفسيرات إضافية.\n\nالرد:"
        )
        try:
            result = await self.llm_router.generate(
                prompt=no_data_prompt,
                task_type=TaskType.NATURAL_LANGUAGE,
                max_tokens=60,
                temperature=0.1,
            )
            answer = (result.get("response") or "").strip()
            if not answer:
                answer = "لا توجد بيانات في النطاق الحالي."
            logger.info(f"✅ [SYNTHESIZER] No-data LLM response generated ({len(answer)} chars)")
            return {
                "success": True,
                "answer": answer,
                "confidence": 0.5,
                "source": "llm_no_data",
                "map_actions": None,
                "metadata": {"grounded": False, "no_data": True, "llm_used": True},
            }
        except Exception as exc:
            logger.warning(f"⚠️ [SYNTHESIZER] No-data LLM call failed: {exc}")
            return {
                "success": True,
                "answer": "لا توجد بيانات في النطاق الحالي.",
                "confidence": 0.5,
                "source": "no_data_fallback",
                "map_actions": None,
                "metadata": {"grounded": False, "no_data": True, "llm_used": False},
            }

    def _extract_map_actions(
        self,
        user_query: str,
        tool_data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Extract map actions from query and data"""
        
        actions = []
        data = tool_data.get("data", {})
        
        # ── Phase 13: detect map_action from spatial engine stub ──────────
        # The stub result is nested: data["spatial_result"]["map_action"]
        spatial_data = data.get("map_action") and data  # top-level
        if not spatial_data:
            spatial_data = next(
                (v for v in data.values() if isinstance(v, dict) and v.get("map_action")),
                None
            )
        if spatial_data:
            spatial_op = spatial_data.get("map_action") or spatial_data.get("operation")
            op_map = {
                "buffer":       {"type": "draw_geometry", "geometry_type": "buffer",    "params": spatial_data.get("params", {})},
                "nearby":       {"type": "zoom_to_features", "layer": "assets",         "params": spatial_data.get("params", {})},
                "intersect":    {"type": "filter_layers",   "operation": "intersect",   "params": spatial_data.get("params", {})},
                "heatmap":      {"type": "heatmap",         "layer": "assets",          "params": spatial_data.get("params", {})},
                "locate":       {"type": "zoom_to_features","layer": "assets",          "params": spatial_data.get("params", {})},
                "count_within": {"type": "filter_layers",   "operation": "count_within","params": spatial_data.get("params", {})},
            }
            if spatial_op in op_map:
                actions.append(op_map[spatial_op])
                return actions
        
        # Detect "أين" queries - highlight locations
        if "أين" in user_query or "موقع" in user_query:
            
            # Check for project locations
            if "مشاريع" in user_query or "projects" in user_query.lower():
                actions.append({
                    "action": "highlight",
                    "target": "projects",
                    "filter": data.get("filter", {}),
                    "zoom": 12
                })
            
            # Check for asset locations
            elif "أصول" in user_query or "assets" in user_query.lower():
                actions.append({
                    "action": "highlight",
                    "target": "assets",
                    "filter": data.get("filter", {}),
                    "zoom": 12
                })
        
        # Detect "قريب" queries - find nearest
        if "قريب" in user_query or "near" in user_query.lower():
            if "coordinates" in data or "location" in data:
                coords = data.get("coordinates", data.get("location", {}))
                actions.append({
                    "action": "find_nearest",
                    "coordinates": coords,
                    "zoom": 14
                })
        
        # Detect "مسار" queries - route calculation
        if "مسار" in user_query or "route" in user_query.lower():
            if "start" in data and "end" in data:
                actions.append({
                    "action": "calculate_route",
                    "start": data["start"],
                    "end": data["end"]
                })
        
        return actions if actions else None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SINGLETON ACCESS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

_synthesizer_instance = None


def get_response_synthesizer(llm_router=None) -> ResponseSynthesizer:
    """
    Get or create ResponseSynthesizer singleton
    
    CRITICAL: LLM router is REQUIRED - no templates allowed
    """
    global _synthesizer_instance
    
    if _synthesizer_instance is None:
        if not llm_router:
            logger.error("❌ Cannot create Response Synthesizer without LLM router")
            raise ValueError("LLM router is required - template fallbacks are disabled")
        
        _synthesizer_instance = ResponseSynthesizer(llm_router=llm_router)
    
    return _synthesizer_instance
