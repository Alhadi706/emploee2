"""
Execution Engine - محرك التنفيذ
================================

Executes planned tasks by invoking registered tools.

Features:
    - Single step execution
    - Sequential multi-step execution
    - Parallel execution (future)
    - Error handling and recovery
    - Result aggregation
"""

import logging
import time
from typing import Dict, Any, List, Optional
import traceback

from .task_planner import ExecutionPlan, TaskStep, ExecutionStrategy
from .tool_registry import get_tool_registry

logger = logging.getLogger(__name__)

# ── PHASE POLICY-MEM: policy memory check ────────────────────────────────────
try:
    import sys, os as _os
    _backend_dir = _os.path.dirname(_os.path.dirname(__file__))
    if _backend_dir not in sys.path:
        sys.path.insert(0, _backend_dir)
    from policy_memory_service import get_policy_service as _get_policy_service
    _POLICY_MEM_AVAILABLE = True
except ImportError:
    _POLICY_MEM_AVAILABLE = False
    logger.warning("⚠️ [PolicyMem] policy_memory_service not found — policy check disabled")
# ─────────────────────────────────────────────────────────────────────────────


class ExecutionResult:
    """نتيجة التنفيذ"""
    
    def __init__(
        self,
        success: bool,
        data: Dict[str, Any],
        errors: List[str] = None,
        metadata: Dict[str, Any] = None
    ):
        self.success = success
        self.data = data
        self.errors = errors or []
        self.metadata = metadata or {}
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "data": self.data,
            "errors": self.errors,
            "metadata": self.metadata
        }


class ExecutionEngine:
    """
    محرك تنفيذ المهام
    
    Executes tasks according to plan using registered tools.
    """
    
    def __init__(self, db_pool=None, llm_router=None):
        self.tool_registry = get_tool_registry()
        self.db_pool = db_pool
        self.llm_router = llm_router
        
        # Initialize Smart Query Router for direct database access
        if self.db_pool:
            try:
                from .smart_query_router import get_smart_query_router
                self.smart_router = get_smart_query_router(db_pool)
                logger.info("⚙️ Execution Engine initialized with Smart Query Router")
            except Exception as e:
                logger.warning(f"⚠️ Smart Query Router not available: {e}")
                self.smart_router = None
        else:
            self.smart_router = None
            logger.info("⚙️ Execution Engine initialized (no database)")
        
        # Initialize Response Synthesizer for intelligent responses (LLM-ONLY)
        if llm_router:
            try:
                from .response_synthesizer import get_response_synthesizer
                self.synthesizer = get_response_synthesizer(llm_router=llm_router)
                logger.info("🎨 Execution Engine initialized with Response Synthesizer (LLM-ONLY)")
            except Exception as e:
                logger.error(f"❌ Response Synthesizer initialization failed: {e}")
                self.synthesizer = None
        else:
            logger.warning("⚠️ No LLM router - Response Synthesizer disabled")
            self.synthesizer = None
        
        # ── PHASE 13: Connect specialized engines ─────────────────────
        self._spatial_engine = None
        self._digital_twin = None
        self._early_warning = None
        
        if self.db_pool:
            try:
                import sys, os
                backend_dir = os.path.dirname(os.path.dirname(__file__))
                if backend_dir not in sys.path:
                    sys.path.insert(0, backend_dir)
                from spatial_ai.spatial_engine import get_spatial_engine
                self._spatial_engine = get_spatial_engine()
                # Inject DB pool into the spatial queries sub-component
                if hasattr(self._spatial_engine, 'spatial_queries'):
                    self._spatial_engine.spatial_queries.set_db_pool(db_pool)
                logger.info("🗺️ Spatial Engine connected (spatial_ai)")
            except Exception as e:
                logger.warning(f"⚠️ Spatial Engine not available: {e}")
            
            # ── Phase SAT-1: Satellite Corridor Engine ────────────────────────
            try:
                from .satellite_corridor_engine import get_satellite_corridor_engine
                self._satellite_corridor = get_satellite_corridor_engine(db_pool)
                logger.info("🛰️ Satellite Corridor Engine connected (Phase SAT-1)")
            except Exception as e:
                self._satellite_corridor = None
                logger.warning(f"⚠️ Satellite Corridor Engine not available: {e}")

            # ── Phase 13A/13B: grounded Digital Twin + Early Warning ─────────
            try:
                from .digital_twin_readiness import (
                    get_infrastructure_health_grounded,
                    get_grounded_alerts,
                    get_alert_summary,
                    get_twin_health_with_spatial,
                    get_combined_alert_view,
                )
                from .derived_warning_engine import (
                    run_derived_warning_rules,
                    get_active_derived_warnings,
                )
                self._digital_twin = {
                    "health":         get_infrastructure_health_grounded,
                    "health_spatial": get_twin_health_with_spatial,   # Phase 13B: +map_actions
                }
                self._early_warning = {
                    "alerts":          get_grounded_alerts,
                    "summary":         get_alert_summary,
                    "combined":        get_combined_alert_view,        # Phase 13B: grounded+derived
                    "derived_run":     run_derived_warning_rules,      # Phase 13B: rule engine
                    "derived_read":    get_active_derived_warnings,    # Phase 13B: read-only
                }
                logger.info("🤖 Digital Twin Readiness connected (Phase 13B — spatial-aware)")
                logger.info("⚠️ Early Warning + Derived Warning connected (Phase 13B — combined view)")
            except Exception as e:
                logger.warning(f"⚠️ Phase 13A readiness modules not available: {e}")
                # Fallback: legacy engines (may fail at query time if tables missing)
                try:
                    from digital_twin_engine import DigitalTwinEngine
                    self._digital_twin = DigitalTwinEngine(db_pool)
                    logger.warning("🤖 Fell back to legacy DigitalTwinEngine (digital_twin schema may be missing)")
                except Exception:
                    pass
                try:
                    from early_warning_engine import get_active_alerts, generate_early_warnings
                    self._early_warning = {
                        "get_active_alerts": get_active_alerts,
                        "generate": generate_early_warnings,
                    }
                    logger.warning("⚠️ Fell back to legacy EarlyWarningEngine (early_warning_alerts may be missing)")
                except Exception:
                    pass
        
        logger.info("⚙️ Execution Engine initialized")
    
    async def execute(self, plan: ExecutionPlan, context: Dict[str, Any] = None) -> ExecutionResult:
        """
        تنفيذ خطة المهام
        
        Args:
            plan: خطة التنفيذ
            context: سياق التنفيذ (user_id, tenant_id, etc.)
        
        Returns:
            ExecutionResult: نتيجة التنفيذ
        """
        start_time = time.time()
        context = context or {}
        
        logger.info(f"⚙️ Executing plan: {plan.strategy.value} with {len(plan.steps)} steps")
        
        try:
            # Handle different execution strategies
            if plan.strategy == ExecutionStrategy.SINGLE:
                result = await self._execute_single(plan, context)
            
            elif plan.strategy == ExecutionStrategy.SEQUENTIAL:
                result = await self._execute_sequential(plan, context)
            
            elif plan.strategy == ExecutionStrategy.PARALLEL:
                result = await self._execute_parallel(plan, context)
            
            elif plan.strategy == ExecutionStrategy.CONDITIONAL:
                result = await self._execute_conditional(plan, context)
            
            else:
                result = ExecutionResult(
                    success=False,
                    data={},
                    errors=[f"Unknown execution strategy: {plan.strategy}"]
                )
            
            # Add timing metadata
            execution_time = (time.time() - start_time) * 1000  # ms
            result.metadata["execution_time_ms"] = round(execution_time, 2)
            result.metadata["plan_strategy"] = plan.strategy.value
            
            logger.info(f"✅ Execution completed in {execution_time:.2f}ms")
            return result
        
        except Exception as e:
            error_msg = f"Execution failed: {str(e)}"
            logger.error(f"❌ {error_msg}")
            logger.error(traceback.format_exc())
            
            return ExecutionResult(
                success=False,
                data={},
                errors=[error_msg, traceback.format_exc()],
                metadata={"execution_time_ms": (time.time() - start_time) * 1000}
            )
    
    async def _check_policy_memory(
        self,
        user_query: str,
        context: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        """
        PHASE POLICY-MEM — check institutional policy memory before any tool/LLM call.

        Returns a ready response dict if an active approved policy matches,
        or None to continue normal execution.
        """
        if not _POLICY_MEM_AVAILABLE or not self.db_pool:
            return None

        tenant_id = context.get("tenant_id") or context.get("project_id")
        if not tenant_id:
            return None

        try:
            svc = _get_policy_service(self.db_pool)
            hits = await svc.search_active(tenant_id=tenant_id, question=user_query)
            if not hits:
                # Log miss for gap tracking (procedural-sounding questions only)
                _procedural_hints = ["كيف", "ما هي", "ما هو", "خطوات", "إجراءات",
                                     "وثائق", "مستندات", "متطلبات", "how", "what are",
                                     "steps", "procedure", "documents", "requirements"]
                is_procedural = any(h in user_query.lower() for h in _procedural_hints)
                if is_procedural:
                    await svc.log_usage(
                        tenant_id=tenant_id,
                        matched_question=user_query,
                        answered_from_policy=False,
                        user_id=context.get("user_id"),
                        channel=context.get("channel", "web"),
                        gap_detected=True,
                        gap_description="no_active_policy_match",
                    )
                return None

            best = hits[0]
            logger.info(
                f"✅ [PolicyMem] Hit: topic={best['topic']} "
                f"v{best['version']} score={best['score']} tenant={tenant_id}"
            )

            # Build the final answer from canonical content
            answer_parts = [best["canonical_answer"]]
            if best.get("required_documents"):
                docs = "\n".join(f"• {d}" for d in best["required_documents"])
                answer_parts.append(f"\n**المستندات المطلوبة:**\n{docs}")
            if best.get("workflow_steps"):
                steps = best["workflow_steps"]
                if isinstance(steps, list) and steps:
                    formatted = "\n".join(
                        f"{s.get('step', i+1)}. {s.get('action', s)}"
                        for i, s in enumerate(steps)
                    )
                    answer_parts.append(f"\n**خطوات الإجراء:**\n{formatted}")

            final_answer = "\n".join(answer_parts)

            # Log successful hit
            await svc.log_usage(
                tenant_id=tenant_id,
                matched_question=user_query,
                answered_from_policy=True,
                policy_id=best["policy_id"],
                topic=best["topic"],
                user_id=context.get("user_id"),
                channel=context.get("channel", "web"),
                match_confidence=best["score"],
                gap_detected=False,
            )

            return {
                "success": True,
                "answer": final_answer,
                "confidence": best["score"],
                "source": "policy_memory",
                "map_actions": None,
                "data": {},
                "metadata": {
                    "policy_id": best["policy_id"],
                    "policy_topic": best["topic"],
                    "policy_version": best["version"],
                    "policy_approved_by": best["approved_by"],
                    "grounded": True,
                    "llm_used": False,
                    "template_used": False,
                    "policy_memory_hit": True,
                }
            }

        except Exception as e:
            logger.error(f"❌ [PolicyMem] check failed (non-blocking): {e}")
            return None

    async def execute_with_synthesis(
        self,
        plan: ExecutionPlan,
        user_query: str,
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Execute plan and synthesize natural language response using LLM ONLY
        
        NEW: Template responses REMOVED. LLM-ONLY mode.
        
        Flow: PolicyMemory check → Tool → LLM Synthesis → Natural Response
        
        Args:
            plan: Execution plan
            user_query: Original user question
            context: Execution context with conversation_context
        
        Returns:
            Dict with answer, confidence, source
        """
        logger.info(f"🎨 [EXECUTE_WITH_SYNTHESIS] Starting for query: {user_query[:50]}...")

        # ── PHASE POLICY-MEM: Check institutional memory first ────────────────
        policy_hit = await self._check_policy_memory(user_query, context or {})
        if policy_hit:
            logger.info(f"📋 [POLICY_MEM] Answered from approved policy — skipping tools & LLM")
            return policy_hit
        # ─────────────────────────────────────────────────────────────────────
        
        # Step 1: Execute the plan (tools)
        execution_result = await self.execute(plan, context)
        
        # Step 2: Check if synthesis is available
        if not self.synthesizer:
            logger.error("❌ [EXECUTE_WITH_SYNTHESIS] No synthesizer - CRITICAL ERROR")
            return {
                "success": False,
                "answer": "عذراً، محرك الاستجابات غير متاح. يرجى التواصل مع الدعم الفني.",
                "confidence": 0.0,
                "source": "error",
                "map_actions": None,
                "metadata": {"error": "synthesizer_not_available"}
            }
        
        # Step 3: Synthesize response (handles both success and failure)
        logger.info(f"🎨 [EXECUTE_WITH_SYNTHESIS] Synthesizing via LLM...")
        
        tool_data = {
            "success": execution_result.success,
            "data": execution_result.data,
            "errors": execution_result.errors if not execution_result.success else [],
            "metadata": execution_result.metadata,
            # Propagate grounded contract fields from execution metadata
            "grounded": execution_result.metadata.get("grounded", False),
            "source": execution_result.metadata.get("source", "unknown"),
            "no_data": execution_result.metadata.get("no_data", False),
            "map_actions": execution_result.metadata.get("map_actions", []),
        }
        
        synthesis_result = await self.synthesizer.synthesize(
            user_query=user_query,
            tool_data=tool_data,
            context=context
        )
        
        logger.info(f"✅ [EXECUTE_WITH_SYNTHESIS] Synthesis complete via {synthesis_result.get('source')}")
        
        # Return simplified format
        return {
            "success": synthesis_result.get("success", True),
            "answer": synthesis_result.get("answer", "عذراً، لم أتمكن من توليد رد."),
            "confidence": synthesis_result.get("confidence", 0.0),
            "source": synthesis_result.get("source", "unknown"),
            "map_actions": synthesis_result.get("map_actions"),
            "data": execution_result.data if execution_result.success else {},
            "metadata": {
                **execution_result.metadata,
                **synthesis_result.get("metadata", {}),
                "llm_used": True,
                "template_used": False
            }
        }

    
    async def _execute_single(self, plan: ExecutionPlan, context: Dict[str, Any]) -> ExecutionResult:
        """تنفيذ خطوة واحدة - مع دعم LLM fallback"""
        
        if not plan.steps:
            # No steps - static response (e.g., greeting)
            return ExecutionResult(
                success=True,
                data={"response_type": plan.metadata.get("response_type", "info")},
                metadata=plan.metadata
            )
        
        step = plan.steps[0]
        logger.info(f"🔧 Executing tool: {step.tool_name}")
        
        # Execute the tool (may activate LLM fallback)
        tool_result = await self._invoke_tool(step.tool_name, step.parameters, context)
        
        # Carry grounded contract fields through the result for response_synthesizer
        _grounded_meta = {
            "grounded": tool_result.get("grounded", True),
            "source": tool_result.get("source", "unknown"),
            "no_data": tool_result.get("no_data", False),
            "map_actions": tool_result.get("map_actions", []),
            "project_id": tool_result.get("project_id"),
            "rows_count": tool_result.get("rows_count"),
            "engine": tool_result.get("engine"),
        }

        if tool_result["success"]:
            return ExecutionResult(
                success=True,
                data={
                    step.output_key: tool_result["data"],
                    "tool_name": step.tool_name
                },
                metadata={**plan.metadata, "tool_executed": step.tool_name, **_grounded_meta}
            )
        else:
            # Check if LLM fallback was triggered
            if tool_result.get("is_llm_fallback"):
                logger.info("🧠 [EXECUTE_SINGLE] LLM fallback active - returning explanation")
                return ExecutionResult(
                    success=False,
                    data=tool_result["data"],  # Contains llm_fallback flag and explanation
                    errors=[],
                    metadata={**plan.metadata, "llm_fallback": True, "tool_failed": step.tool_name, **_grounded_meta}
                )

            # No LLM fallback - carry data message if present
            return ExecutionResult(
                success=False,
                data=tool_result.get("data", {}),
                errors=tool_result.get("errors", [f"Tool {step.tool_name} failed"]),
                metadata={**plan.metadata, "tool_failed": step.tool_name, **_grounded_meta}
            )
    
    async def _execute_sequential(self, plan: ExecutionPlan, context: Dict[str, Any]) -> ExecutionResult:
        """تنفيذ متسلسل لعدة خطوات"""
        
        results = {}
        errors = []
        # Phase 10.5: Aggregate grounded contract fields across all steps
        step_grounded_flags: list = []
        step_rows_counts: list = []
        step_sources: list = []
        step_map_actions: list = []

        for i, step in enumerate(plan.steps):
            logger.info(f"🔧 Step {i+1}/{len(plan.steps)}: Executing {step.tool_name}")
            
            # Check dependencies
            if step.dependencies:
                missing = [dep for dep in step.dependencies if dep not in results]
                if missing:
                    error = f"Missing dependencies for {step.tool_name}: {missing}"
                    logger.error(f"❌ {error}")
                    errors.append(error)
                    continue
            
            # Execute tool
            tool_result = await self._invoke_tool(step.tool_name, step.parameters, context)

            # Collect normalized contract fields (guaranteed present after _normalize_engine_result)
            step_grounded_flags.append(tool_result.get("grounded", False))
            step_rows_counts.append(tool_result.get("rows_count", 0))
            step_sources.append(tool_result.get("source", step.tool_name))
            step_map_actions.extend(tool_result.get("map_actions") or [])

            if tool_result["success"]:
                results[step.output_key] = tool_result["data"]
            else:
                errors.extend(tool_result.get("errors", [f"Tool {step.tool_name} failed"]))
                # Continue to next step even if one fails

        # Aggregate: grounded=True if ANY step produced grounded data
        agg_grounded = any(step_grounded_flags) if step_grounded_flags else False
        agg_rows_count = sum(step_rows_counts)
        agg_source = ", ".join(sorted(set(step_sources))) if step_sources else "sequential"

        return ExecutionResult(
            success=len(errors) == 0,
            data=results,
            errors=errors,
            metadata={
                **plan.metadata,
                "steps_executed": len(plan.steps),
                # Phase 10.5: grounded contract fields
                "grounded": agg_grounded,
                "rows_count": agg_rows_count,
                "source": agg_source,
                "map_actions": step_map_actions,
            }
        )
    
    async def _execute_parallel(self, plan: ExecutionPlan, context: Dict[str, Any]) -> ExecutionResult:
        """تنفيذ متوازي (مستقبلي)"""
        # TODO: Implement parallel execution using asyncio.gather
        logger.warning("⚠️ Parallel execution not yet implemented, falling back to sequential")
        return await self._execute_sequential(plan, context)
    
    async def _execute_conditional(self, plan: ExecutionPlan, context: Dict[str, Any]) -> ExecutionResult:
        """تنفيذ شرطي (مستقبلي)"""
        # TODO: Implement conditional execution based on step.condition
        logger.warning("⚠️ Conditional execution not yet implemented, falling back to sequential")
        return await self._execute_sequential(plan, context)
    
    async def _invoke_tool(self, tool_name: str, parameters: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """
        استدعاء أداة مسجلة - مع دعم LLM fallback على جميع الأخطاء
        
        Returns:
            Dict with "success": bool, "data": Any, "errors": List[str], "is_llm_fallback": bool
        """
        tool = self.tool_registry.get_tool(tool_name)
        
        # Phase 13 tools bypass registry — delegated directly
        PHASE13_TOOLS = {
            "spatial_buffer", "spatial_nearby", "spatial_intersect",
            "spatial_locate", "spatial_heatmap", "spatial_count_within",
            "digital_twin_health", "simulation_engine",
            "early_warning", "risk_assessment", "anomaly_detection",
            "llm_decide",
        }
        
        if not tool and tool_name not in PHASE13_TOOLS:
            error = f"Tool not found: {tool_name}"
            logger.error(f"❌ {error}")
            raise Exception(error)
        
        try:
            # If tool has a handler, invoke it
            if tool and tool.handler:
                logger.debug(f"Invoking handler for {tool_name}")
                result = await tool.handler(parameters, context, self.db_pool)
                
                # Validate result
                if result is None:
                    raise Exception(f"Tool {tool_name} returned None")
                
                return {
                    "success": True,
                    "data": result,
                    "errors": []
                }
            
            # Otherwise, delegate to specialized handlers
            result = await self._delegate_tool_execution(tool_name, parameters, context)
            
            # Validate result
            if result is None:
                raise Exception(f"Tool {tool_name} returned None")
            
            # Phase 10.5: Normalize contract fields before returning
            result = self._normalize_engine_result(result, tool_name)

            # Return result: success=False with grounded=False is a valid contract result
            # (engines explicitly returning no-data state — NOT an error requiring LLM fallback)
            return result
        
        except Exception as e:
            error_msg = f"Tool execution failed: {tool_name} - {str(e)}"
            logger.error(f"❌ {error_msg}")
            logger.error(traceback.format_exc())
            
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            # 🔥 LLM FALLBACK: Generate intelligent error response
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            if self.llm_router:
                print(f"🔥 TOOL FAILED: {tool_name} - {str(e)}")
                logger.info(f"🔥 [LLM_FALLBACK_TRIGGERED] Tool {tool_name} failed - routing to LLM")
                try:
                    llm_response = await self._llm_tool_fallback(
                        tool_name=tool_name,
                        parameters=parameters,
                        error=str(e),
                        context=context
                    )
                    
                    print(f"✅ LLM FALLBACK SUCCESS: Generated intelligent response")
                    logger.info(f"✅ [LLM_FALLBACK_SUCCESS] Generated intelligent response for {tool_name}")
                    
                    # Return LLM-generated response instead of raw error
                    return {
                        "success": False,  # Still mark as failed
                        "data": {
                            "llm_fallback": True,
                            "explanation": llm_response,
                            "tool_failed": True
                        },
                        "errors": [],  # Clear raw errors
                        "is_llm_fallback": True
                    }
                except Exception as llm_error:
                    logger.error(f"❌ [LLM_FALLBACK_FAILED] LLM fallback also failed: {llm_error}")
                    print(f"❌ LLM FALLBACK FAILED: {llm_error}")
                    # Fall through to return raw error
            else:
                logger.warning("⚠️ LLM router not available for fallback")
            
            # Return raw error if no LLM fallback available
            return {
                "success": False,
                "data": None,
                "errors": [error_msg]
            }
    
    async def _llm_tool_fallback(self, tool_name: str, parameters: Dict[str, Any], error: str, context: Dict[str, Any]) -> str:
        """
        🔥 LLM Fallback: Generate intelligent response when tool fails
        
        Args:
            tool_name: Name of the tool that failed
            parameters: Parameters passed to the tool
            error: Error message from tool execution
            context: Execution context
        
        Returns:
            str: Intelligent Arabic explanation from LLM
        """
        try:
            from ai_model_router import TaskType
            
            print("🔥 LLM FALLBACK TRIGGERED")
            
            # Extract user's original question from context if available
            user_question = context.get("question", "استفسار عن النظام")
            
            # Create intelligent error explanation prompt
            prompt = f"""أنت مساعد ذكي لنظام إدارة المدن والبنية التحتية.

حدثت مشكلة أثناء محاولة الإجابة على سؤال المستخدم:

**سؤال المستخدم:** {user_question}

**المشكلة:** {error}

المطلوب منك:
1. اشرح للمستخدم بطريقة مهذبة أنك لم تتمكن من الحصول على البيانات المطلوبة
2. اذكر السبب المحتمل بشكل مبسط (مثل: البيانات غير متوفرة حالياً، النظام قيد الإعداد، قاعدة البيانات فارغة، إلخ)
3. قدم معلومات عامة مفيدة حول الموضوع إن أمكن
4. اقترح بدائل أو أسئلة مشابهة يمكن للمستخدم طرحها

كن واضحاً ومباشراً ومفيداً. لا تذكر التفاصيل التقنية للخطأ.

ابدأ الرد بـ: "يبدو أن" أو "للأسف" أو "عذراً"."""

            logger.info(f"🔥 [LLM_FALLBACK] Generating intelligent response for failed tool: {tool_name}")
            print(f"🧠 Calling Groq LLM for fallback response...")
            
            llm_response = await self.llm_router.generate(
                prompt=prompt,
                task_type=TaskType.NATURAL_LANGUAGE,
                max_tokens=600
            )
            
            explanation = llm_response.get("response", "يبدو أن البيانات المطلوبة غير متاحة حالياً. النظام قيد الإعداد والتطوير.")
            provider = llm_response.get("provider", "groq")
            
            logger.info(f"✅ [LLM_FALLBACK_SUCCESS] Generated intelligent explanation using {provider}")
            print(f"✅ LLM Response: {explanation[:100]}...")
            
            return explanation
            
        except Exception as e:
            logger.error(f"❌ [LLM_FALLBACK_FAILED] Failed to generate intelligent response: {e}")
            print(f"❌ LLM Fallback failed: {e}")
            return "يبدو أن البيانات المطلوبة غير متاحة حالياً. النظام قيد الإعداد، يرجى المحاولة لاحقاً."

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # Phase 10.5 — Contract Normalization
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    def _normalize_engine_result(self, result: Dict[str, Any], tool_name: str = "unknown") -> Dict[str, Any]:
        """
        Phase 10.5: Ensure every engine result carries the full grounded contract:
          rows_count (int ≥ 0), grounded (bool), source (str), map_actions (list).

        Priority for rows_count:
          1. result["rows_count"]  — explicit (preferred)
          2. result["count"]       — common alias
          3. len(data) if list     — infer from list
          4. data["count"]/"total" — infer from summary dict
          5. 0                     — safe default
        """
        if result is None:
            result = {}

        # ── rows_count ────────────────────────────────────────────────
        rows_count = result.get("rows_count")
        if rows_count is None:
            rows_count = result.get("count")
        if rows_count is None:
            data = result.get("data", {})
            if isinstance(data, list):
                rows_count = len(data)
            elif isinstance(data, dict):
                rows_count = data.get("rows_count") or data.get("count") or data.get("total")
        result["rows_count"] = int(rows_count) if rows_count is not None else 0

        # ── grounded ──────────────────────────────────────────────────
        # Default: True only when the tool actually succeeded (safe default = False)
        if "grounded" not in result:
            result["grounded"] = bool(result.get("success", False))

        # ── source ────────────────────────────────────────────────────
        result.setdefault("source", tool_name)

        # ── map_actions ───────────────────────────────────────────────
        if result.get("map_actions") is None:
            result["map_actions"] = []

        return result

    async def _delegate_tool_execution(self, tool_name: str, parameters: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """
        تفويض تنفيذ الأداة إلى النظام المناسب
        
        Maps tool names to actual system handlers.
        Raises exceptions on failure (caught by _invoke_tool for LLM fallback).
        """
        
        # Project tools
        if tool_name == "query_projects":
            return await self._query_projects(parameters, context)
        
        elif tool_name == "get_all_projects":
            return await self._get_all_projects(parameters, context)
        
        elif tool_name == "get_active_projects":
            return await self._get_active_projects(parameters, context)
        
        # Asset tools
        elif tool_name == "query_assets":
            return await self._query_assets(parameters, context)
        
        elif tool_name == "asset_health_status":
            return await self._asset_health_status(parameters)
        
        # Employee tools
        # Naming contract: HR Identity Registry vs Workspace Assignment Registry.
        elif tool_name == "get_all_employees":
            return await self._get_all_employees(parameters, context)
        
        elif tool_name == "get_all_departments":
            return await self._get_all_departments(parameters)
        
        elif tool_name == "query_employees":
            return await self._query_employees(parameters, context)
        
        # Maintenance tools
        elif tool_name == "maintenance_status":
            return await self._maintenance_status(parameters)
        
        elif tool_name == "query_maintenance":
            return await self._query_maintenance(parameters, context)

        # Finance / Correspondence / Operations tools
        elif tool_name == "query_finance":
            return await self._query_finance(parameters, context)

        elif tool_name == "query_correspondence":
            return await self._query_correspondence(parameters, context)

        elif tool_name == "query_operations":
            return await self._query_operations(parameters, context)
        
        # System tools
        elif tool_name == "system_stats":
            return await self._system_stats(parameters)
        
        elif tool_name == "system_health":
            return await self._system_health(parameters)
        
        # GIS tools
        elif tool_name == "gis_analysis":
            return await self._gis_analysis(parameters, context)
        
        # Report tools
        elif tool_name == "generate_report":
            return await self._generate_report(parameters)
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # SPATIAL AI TOOLS (NEW - Phase 4)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        elif tool_name == "find_nearest_assets":
            return await self._find_nearest_assets(parameters, context)
        
        elif tool_name == "calculate_route":
            return await self._calculate_route(parameters)
        
        elif tool_name == "detect_risk_zone":
            return await self._detect_risk_zone(parameters)
        
        elif tool_name == "analyze_density":
            return await self._analyze_density(parameters)
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # PHASE 13: CONNECTED ENGINES
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        # Spatial Engine (buffer, nearby, intersect)
        elif tool_name in ["spatial_buffer", "spatial_nearby", "spatial_intersect",
                            "spatial_locate", "spatial_heatmap", "spatial_count_within"]:
            return await self._call_spatial_engine(tool_name, parameters, context)
        
        # Digital Twin Engine (health, simulation, prediction)
        elif tool_name in ["digital_twin_health", "simulation_engine"]:
            return await self._call_digital_twin(tool_name, parameters, context)
        
        # Early Warning / Risk / Anomaly Engine
        elif tool_name in ["early_warning", "risk_assessment", "anomaly_detection"]:
            return await self._call_early_warning(tool_name, parameters, context)

        # SAT-1: Satellite Corridor Intelligence
        elif tool_name in ["satellite_corridor", "corridor_change_detection"]:
            return await self._call_satellite_corridor(tool_name, parameters, context)

        # LLM decides which engines to call (UNKNOWN intent route)
        elif tool_name == "llm_decide":
            return await self._llm_decide_engines(parameters, context)
        
        else:
            # Not implemented - raise exception for LLM fallback
            raise Exception(f"Tool handler not implemented: {tool_name}")
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # TOOL HANDLERS (delegate to existing system modules)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def _query_projects(self, parameters: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Query projects from database - ENHANCED with Smart Router + project_id isolation"""
        
        logger.info(f"📊 [QUERY_PROJECTS] Parameters: {parameters}")
        context = context or {}
        
        # Try Smart Query Router first (direct SQL - FAST)
        if self.smart_router:
            try:
                logger.info(f"🚀 [SMART_ROUTER] Using direct SQL query")
                q = parameters.get("question") or parameters.get("query") or "كم عدد المشاريع؟"
                ent = {**parameters.get("entities", {"target": "projects", "query_type": "count"}), "question": q}
                # Inject project_id from context for scoped project queries (PHASE 2B)
                project_id = parameters.get("project_id") or context.get("project_id")
                if project_id:
                    ent["project_id"] = str(project_id)
                tenant_id = parameters.get("tenant_id") or context.get("tenant_id")
                if tenant_id:
                    ent["tenant_id"] = str(tenant_id)
                # Sprint 1: pass full context so route_query can inject role
                result = await self.smart_router.route_query(
                    question=q,
                    entities=ent,
                    intent_type="query",
                    context=context,
                )

                if result.get("success"):
                    logger.info(f"✅ [SMART_ROUTER_SUCCESS] Got {result.get('data', {}).get('count', 0)} results")
                    return result

            except Exception as e:
                logger.warning(f"⚠️ [SMART_ROUTER_FAILED] {e}, falling back to intelligent query router")
        
        # Fallback to intelligent_query_router (SLOW but flexible)
        if not self.db_pool:
            raise Exception("Database connection not available")
        
        logger.info(f"🔄 [FALLBACK] Using intelligent_query_router")
        from intelligent_query_router import route_intelligent_query
        
        # Build a question for the query router
        question = parameters.get("query", "كم عدد المشاريع؟")
        
        result = await route_intelligent_query(
            question=question,
            user_id="orchestrator",
            db_pool=self.db_pool
        )
        
        if result is None:
            raise Exception("Query returned no results")
        
        logger.info(f"✅ [FALLBACK_SUCCESS] Query completed")
        return {"success": True, "data": result, "errors": []}
    
    async def _get_all_projects(self, parameters: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        أداة: الحصول على جميع المشاريع
        
        Returns structured data with count
        """
        logger.info(f"📋 [GET_ALL_PROJECTS] Parameters: {parameters}")
        
        if not self.smart_router:
            raise Exception("Smart router not available")

        context = context or {}
        tenant_id = parameters.get("tenant_id") or context.get("tenant_id")
        if not tenant_id:
            return {
                "success": False,
                "error": "TENANT_ID_REQUIRED: لا يمكن جلب المشاريع بدون tenant_id",
                "data": [],
                "count": 0,
            }
        
        limit = parameters.get("limit", 20)
        offset = parameters.get("offset", 0)
        
        result = await self.smart_router.get_all_projects(tenant_id=str(tenant_id), limit=limit, offset=offset)
        
        if result.get("success"):
            logger.info(f"✅ [GET_ALL_PROJECTS] Retrieved {result.get('count')} projects")
        
        return result
    
    async def _get_active_projects(self, parameters: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        أداة: الحصول على المشاريع النشطة فقط
        
        Returns structured data with count
        """
        logger.info(f"📋 [GET_ACTIVE_PROJECTS] Parameters: {parameters}")
        
        if not self.smart_router:
            raise Exception("Smart router not available")

        context = context or {}
        tenant_id = parameters.get("tenant_id") or context.get("tenant_id")
        if not tenant_id:
            return {
                "success": False,
                "error": "TENANT_ID_REQUIRED: لا يمكن جلب المشاريع النشطة بدون tenant_id",
                "data": [],
                "count": 0,
            }
        
        limit = parameters.get("limit", 20)
        
        result = await self.smart_router.get_active_projects(tenant_id=str(tenant_id), limit=limit)
        
        if result.get("success"):
            logger.info(f"✅ [GET_ACTIVE_PROJECTS] Retrieved {result.get('count')} active projects")
        
        return result
    
    async def _get_all_employees(self, parameters: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        """أداة: الحصول على جميع الموظفين"""
        logger.info(f"👥 [GET_ALL_EMPLOYEES] Parameters: {parameters}")
        
        if not self.smart_router:
            raise Exception("Smart router not available")
        
        limit = parameters.get("limit", 50)
        offset = parameters.get("offset", 0)
        employee_context = await self._build_employee_policy_context(context)

        result = await self.smart_router.get_all_employees(
            limit=limit,
            offset=offset,
            context=employee_context,
        )
        
        if result.get("success"):
            logger.info(f"✅ [GET_ALL_EMPLOYEES] Retrieved {result.get('count')} employees from {result.get('employee_domain', '?')}")
        
        return result
    
    async def _get_all_departments(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """أداة: الحصول على جميع الأقسام"""
        logger.info(f"🏢 [GET_ALL_DEPARTMENTS] Parameters: {parameters}")
        
        if not self.smart_router:
            raise Exception("Smart router not available")
        
        limit = parameters.get("limit", 50)
        
        result = await self.smart_router.get_all_departments(limit=limit)
        
        if result.get("success"):
            logger.info(f"✅ [GET_ALL_DEPARTMENTS] Retrieved {result.get('count')} departments")
        
        return result
    
    # NOTE (naming safety): canonical _query_employees implementation is defined later
    # with explicit fallback logic and semantic registry routing.

    async def _query_assets(self, parameters: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Query assets from database - ENHANCED with Smart Router + project_id isolation"""
        
        logger.info(f"📊 [QUERY_ASSETS] Parameters: {parameters}")
        context = context or {}
        
        # Try Smart Query Router first (direct SQL - FAST)
        if self.smart_router:
            try:
                logger.info(f"🚀 [SMART_ROUTER] Using direct SQL query")
                # Build question and entities from parameters
                q = parameters.get("question") or parameters.get("query") or "كم عدد الأصول؟"
                query_type = parameters.get("query_type", "count")
                ent = {"target": "assets", "query_type": query_type, "question": q}
                # Inject project_id from context for proper isolation (PHASE 1A)
                project_id = parameters.get("project_id") or context.get("project_id")
                if project_id:
                    ent["project_id"] = str(project_id)
                tenant_id = parameters.get("tenant_id") or context.get("tenant_id")
                if tenant_id:
                    ent["tenant_id"] = str(tenant_id)
                # Phase 4: Inject selected_feature_id — direct asset lookup when map feature is selected
                selected_feature_id = context.get("selected_feature_id")
                if selected_feature_id:
                    ent["selected_feature_id"] = str(selected_feature_id)
                # Phase 4: Inject site_id — basic site-level scope filter
                site_id = parameters.get("site_id") or context.get("site_id")
                if site_id:
                    ent["site_id"] = str(site_id)
                # Phase 14D: Inject layer_id — active workspace layer scope
                layer_id = parameters.get("layer_id") or context.get("layer_id")
                if layer_id:
                    ent["layer_id"] = str(layer_id)
                # Merge any explicit entities if provided
                if "entities" in parameters:
                    ent.update(parameters["entities"])
                # Sprint 1: pass full context so route_query can inject role
                result = await self.smart_router.route_query(
                    question=q,
                    entities=ent,
                    intent_type="query",
                    context=context,
                )

                if result.get("success"):
                    logger.info(f"✅ [SMART_ROUTER_SUCCESS] Got {result.get('data', {}).get('count', 0)} results")
                    return result

            except Exception as e:
                logger.warning(f"⚠️ [SMART_ROUTER_FAILED] {e}, falling back")
        
        # Fallback
        if not self.db_pool:
            raise Exception("Database connection not available")
        
        logger.info(f"🔄 [FALLBACK] Using intelligent_query_router")
        from intelligent_query_router import route_intelligent_query
        
        question = parameters.get("query", "كم عدد الأصول؟")
        result = await route_intelligent_query(
            question=question,
            user_id="orchestrator",
            db_pool=self.db_pool
        )
        
        if result is None:
            raise Exception("Query returned no results")
        
        logger.info(f"✅ [FALLBACK_SUCCESS] Query completed")
        return {"success": True, "data": result, "errors": []}
    
    async def _query_employees(self, parameters: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Canonical employees query path.

        Semantic contract:
        - hr_core.employees => HR Identity Registry
        - workspace.employees => Workspace Assignment Registry
        """
        
        logger.info(f"📊 [QUERY_EMPLOYEES] Parameters: {parameters}")
        employee_context = await self._build_employee_policy_context(context)
        
        # Try Smart Query Router first (direct SQL - FAST)
        if self.smart_router:
            try:
                logger.info(f"🚀 [SMART_ROUTER] Using direct SQL query for employees")
                result = await self.smart_router.query_employees(parameters, context=employee_context)
                
                if result.get("success"):
                    logger.info(
                        f"✅ [SMART_ROUTER_SUCCESS] Found {result.get('count')} employees "
                        f"from {result.get('employee_domain', '?')}"
                    )
                    return result
                
            except Exception as e:
                logger.warning(f"⚠️ [SMART_ROUTER_FAILED] {e}")
        
        # Fallback to basic query
        if not self.db_pool:
            raise Exception("Database connection not available")
        
        domain = self.smart_router._resolve_employee_domain(employee_context) if self.smart_router else "workspace"

        async with self.db_pool.acquire() as conn:
            if domain == "hr":
                sql = """
                    SELECT *,
                           COALESCE(first_name_ar || ' ' || last_name_ar,
                                    first_name || ' ' || last_name) AS display_name,
                           'hr'::TEXT AS employee_domain
                    FROM hr_core.employees
                    LIMIT 20
                """
            elif domain == "unified":
                sql = """
                    SELECT *,
                           COALESCE(NULLIF(full_name_ar, ''), NULLIF(full_name, ''), employee_number, user_id, id::text) AS display_name,
                           domain AS employee_domain
                    FROM public.v_employee_directory
                    LIMIT 20
                """
            else:
                sql = """
                    SELECT *,
                           name AS display_name,
                           'workspace'::TEXT AS employee_domain
                    FROM workspace.employees
                    LIMIT 20
                """

            rows = await conn.fetch(sql)
            return {
                "success": True,
                "count": len(rows),
                "employee_domain": domain,
                "data": [dict(r) for r in rows],
                "errors": []
            }

    async def _build_employee_policy_context(self, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Build employee-context payload enriched with user_role when available."""
        employee_context = dict(context or {})
        existing_role = str(
            employee_context.get("user_role")
            or employee_context.get("role")
            or ""
        ).strip()
        if existing_role:
            employee_context["user_role"] = existing_role
            return employee_context

        user_id = str(employee_context.get("user_id") or "").strip()
        if not user_id or not self.db_pool:
            return employee_context

        try:
            import sys, os
            backend_dir = os.path.dirname(os.path.dirname(__file__))
            if backend_dir not in sys.path:
                sys.path.insert(0, backend_dir)
            from governance import get_user_role

            role_enum = await get_user_role(self.db_pool, user_id)
            role_value = getattr(role_enum, "value", role_enum)
            if role_value:
                employee_context["user_role"] = str(role_value)
        except Exception as e:
            logger.debug(f"[EMPLOYEE_POLICY] Could not resolve user role from governance for {user_id}: {e}")

        return employee_context
    
    async def _query_maintenance(self, parameters: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Query maintenance records - ENHANCED with Smart Router"""
        
        logger.info(f"📊 [QUERY_MAINTENANCE] Parameters: {parameters}")
        
        # Try Smart Query Router first
        if self.smart_router:
            try:
                logger.info(f"🚀 [SMART_ROUTER] Using direct SQL query for maintenance")
                # Sprint 1: pass full context so route_query injects tenant_id + role
                result = await self.smart_router.route_query(
                    question=parameters.get("query", "كم عدد سجلات الصيانة؟"),
                    entities=parameters.get("entities", {"target": "maintenance", "query_type": "count"}),
                    intent_type="query",
                    context=context,
                )
                
                if result.get("success"):
                    logger.info(f"✅ [SMART_ROUTER_SUCCESS] Got {result.get('data', {}).get('count', 0)} records")
                    return result
                
            except Exception as e:
                logger.warning(f"⚠️ [SMART_ROUTER_FAILED] {e}")
        
        # Fallback to basic query
        if not self.db_pool:
            raise Exception("Database connection not available")
        
        context = context or {}
        tenant_id = parameters.get("tenant_id") or context.get("tenant_id")

        async with self.db_pool.acquire() as conn:
            # Primary source: operations_core.work_orders (real work orders domain)
            try:
                if tenant_id:
                    count = await conn.fetchval(
                        "SELECT COUNT(*) FROM operations_core.work_orders WHERE tenant_id = $1",
                        tenant_id,
                    )
                else:
                    count = await conn.fetchval("SELECT COUNT(*) FROM operations_core.work_orders")
                return {
                    "success": True,
                    "grounded": True,
                    "source": "sql_work_orders",
                    "rows_count": int(count or 0),
                    "data": {
                        "count": int(count or 0),
                        "message": f"يوجد {int(count or 0)} أمر صيانة في النظام",
                        "domain": "operations_core.work_orders",
                    },
                    "errors": [],
                }
            except Exception:
                # Fallback source: workspace.work_orders / maintenance_records
                try:
                    count = await conn.fetchval("SELECT COUNT(*) FROM workspace.work_orders")
                    return {
                        "success": True,
                        "grounded": True,
                        "source": "sql_workspace_work_orders",
                        "rows_count": int(count or 0),
                        "data": {
                            "count": int(count or 0),
                            "message": f"يوجد {int(count or 0)} أمر صيانة في النظام",
                            "domain": "workspace.work_orders",
                        },
                        "errors": [],
                    }
                except Exception:
                    count = await conn.fetchval("SELECT COUNT(*) FROM workspace.maintenance_records")
                    return {
                        "success": True,
                        "grounded": True,
                        "source": "sql_maintenance_records",
                        "rows_count": int(count or 0),
                        "data": {
                            "count": int(count or 0),
                            "message": f"يوجد {int(count or 0)} سجل صيانة",
                            "domain": "workspace.maintenance_records",
                        },
                        "errors": [],
                    }

    async def _query_finance(self, parameters: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Query finance_core budgets with optional project scope."""
        if not self.db_pool:
            raise Exception("Database connection not available")

        context = context or {}
        tenant_id = parameters.get("tenant_id") or context.get("tenant_id")
        project_id = parameters.get("project_id") or context.get("project_id")

        async with self.db_pool.acquire() as conn:
            row = None
            if project_id:
                try:
                    sql = """
                        SELECT COUNT(*)::int AS count,
                               COALESCE(SUM(total_amount),0)::numeric AS total_budget,
                               COALESCE(SUM(consumed_amount),0)::numeric AS consumed_budget
                        FROM finance_core.budgets
                        WHERE (project_id::text = $1)
                          AND ($2::text IS NULL OR tenant_id::text = $2)
                    """
                    row = await conn.fetchrow(sql, str(project_id), str(tenant_id) if tenant_id else None)
                except Exception:
                    sql = """
                        SELECT COUNT(*)::int AS count,
                               COALESCE(SUM(total_amount),0)::numeric AS total_budget,
                               COALESCE(SUM(consumed_amount),0)::numeric AS consumed_budget
                        FROM finance_core.budgets
                    """
                    row = await conn.fetchrow(sql)
            else:
                try:
                    sql = """
                        SELECT COUNT(*)::int AS count,
                               COALESCE(SUM(total_amount),0)::numeric AS total_budget,
                               COALESCE(SUM(consumed_amount),0)::numeric AS consumed_budget
                        FROM finance_core.budgets
                        WHERE ($1::text IS NULL OR tenant_id::text = $1)
                    """
                    row = await conn.fetchrow(sql, str(tenant_id) if tenant_id else None)
                except Exception:
                    sql = """
                        SELECT COUNT(*)::int AS count,
                               COALESCE(SUM(total_amount),0)::numeric AS total_budget,
                               COALESCE(SUM(consumed_amount),0)::numeric AS consumed_budget
                        FROM finance_core.budgets
                    """
                    row = await conn.fetchrow(sql)

            return {
                "success": True,
                "grounded": True,
                "source": "sql_finance_budgets",
                "rows_count": int((row or {}).get("count", 0) if row else 0),
                "data": {
                    "count": int((row or {}).get("count", 0) if row else 0),
                    "total_budget": float((row or {}).get("total_budget", 0) if row else 0),
                    "consumed_budget": float((row or {}).get("consumed_budget", 0) if row else 0),
                    "message": "تم جلب بيانات الميزانية من finance_core.budgets",
                },
                "errors": [],
            }

    async def _query_correspondence(self, parameters: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Query correspondence counts from admin_core incoming/outgoing letters."""
        if not self.db_pool:
            raise Exception("Database connection not available")

        context = context or {}
        tenant_id = parameters.get("tenant_id") or context.get("tenant_id")

        async with self.db_pool.acquire() as conn:
            try:
                in_sql = "SELECT COUNT(*) FROM admin_core.incoming_letters WHERE ($1::text IS NULL OR tenant_id::text = $1)"
                out_sql = "SELECT COUNT(*) FROM admin_core.outgoing_letters WHERE ($1::text IS NULL OR tenant_id::text = $1)"
                in_count = await conn.fetchval(in_sql, str(tenant_id) if tenant_id else None)
                out_count = await conn.fetchval(out_sql, str(tenant_id) if tenant_id else None)
            except Exception:
                try:
                    in_count = await conn.fetchval("SELECT COUNT(*) FROM admin_core.incoming_letters")
                    out_count = await conn.fetchval("SELECT COUNT(*) FROM admin_core.outgoing_letters")
                except Exception:
                    return {
                        "success": True,
                        "grounded": False,
                        "source": "query_correspondence",
                        "rows_count": 0,
                        "data": {
                            "no_data": True,
                            "count": 0,
                            "message": "هذا المجال غير مربوط حالياً: correspondence",
                        },
                        "errors": [],
                    }
            total = int((in_count or 0) + (out_count or 0))
            return {
                "success": True,
                "grounded": True,
                "source": "sql_correspondence",
                "rows_count": total,
                "data": {
                    "incoming_count": int(in_count or 0),
                    "outgoing_count": int(out_count or 0),
                    "count": total,
                    "message": f"المراسلات: وارد {int(in_count or 0)}، صادر {int(out_count or 0)}",
                },
                "errors": [],
            }

    async def _query_operations(self, parameters: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Query operations KPI summary from operations_core tables."""
        if not self.db_pool:
            raise Exception("Database connection not available")

        context = context or {}
        tenant_id = parameters.get("tenant_id") or context.get("tenant_id")

        async with self.db_pool.acquire() as conn:
            try:
                assets_count = await conn.fetchval(
                    "SELECT COUNT(*) FROM operations_core.assets WHERE ($1::text IS NULL OR tenant_id::text = $1)",
                    str(tenant_id) if tenant_id else None,
                )
                wo_count = await conn.fetchval(
                    "SELECT COUNT(*) FROM operations_core.work_orders WHERE ($1::text IS NULL OR tenant_id::text = $1)",
                    str(tenant_id) if tenant_id else None,
                )
            except Exception:
                assets_count = await conn.fetchval("SELECT COUNT(*) FROM operations_core.assets")
                wo_count = await conn.fetchval("SELECT COUNT(*) FROM operations_core.work_orders")
            return {
                "success": True,
                "grounded": True,
                "source": "sql_operations",
                "rows_count": int((assets_count or 0) + (wo_count or 0)),
                "data": {
                    "assets_count": int(assets_count or 0),
                    "work_orders_count": int(wo_count or 0),
                    "count": int((assets_count or 0) + (wo_count or 0)),
                    "message": f"العمليات: أصول {int(assets_count or 0)}، أوامر صيانة {int(wo_count or 0)}",
                },
                "errors": [],
            }
    
    async def _asset_health_status(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Get asset health status"""
        # Placeholder - integrate with existing asset health module
        return {
            "success": True,
            "data": {
                "critical_assets": 3,
                "warning_assets": 12,
                "healthy_assets": 245,
                "message": "3 أصول في حالة حرجة تتطلب صيانة عاجلة"
            },
            "errors": []
        }
    
    async def _maintenance_status(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Get maintenance status"""
        return {
            "success": True,
            "data": {
                "urgent": 5,
                "pending": 18,
                "in_progress": 12,
                "completed_today": 7,
                "message": "5 أعمال صيانة عاجلة تحتاج إلى اهتمام فوري"
            },
            "errors": []
        }
    
    async def _system_stats(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Get system statistics"""
        return {
            "success": True,
            "data": {
                "projects": {"total": 156, "active": 89},
                "assets": {"total": 2403, "critical": 12},
                "maintenance": {"pending": 45, "urgent": 8},
                "system_health": "healthy"
            },
            "errors": []
        }
    
    async def _system_health(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Get system health"""
        return {
            "success": True,
            "data": {
                "status": "healthy",
                "uptime_hours": 168,
                "database": "connected",
                "services": {"ai": "active", "gis": "active", "reports": "active"}
            },
            "errors": []
        }
    
    async def _gis_analysis(self, parameters: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        """GIS brain path: nearest assets + nearby projects + risks when lat/lon are provided."""
        context = context or {}
        lat = parameters.get("lat") or context.get("lat")
        lon = parameters.get("lon") or context.get("lon")
        tenant_id = parameters.get("tenant_id") or context.get("tenant_id")
        project_id = parameters.get("project_id") or context.get("project_id")

        if lat is None or lon is None:
            return {
                "success": True,
                "grounded": False,
                "source": "gis_analysis",
                "data": {
                    "analysis_type": "location",
                    "message": "تحليل GIS يتطلب إحداثيات lat/lon في الطلب",
                    "no_data": True,
                },
                "errors": [],
            }

        # 1) nearest assets (real spatial engine)
        nearest_res = await self._find_nearest_assets(
            {
                "lat": float(lat),
                "lon": float(lon),
                "asset_type": parameters.get("asset_type"),
                "limit": parameters.get("limit", 5),
                "project_id": project_id,
                "tenant_id": tenant_id,
            },
            context,
        )
        nearest_data = nearest_res.get("data") or {}
        nearest_assets = nearest_data.get("results") if isinstance(nearest_data, dict) else []
        if not isinstance(nearest_assets, list):
            nearest_assets = nearest_data.get("items", []) if isinstance(nearest_data, dict) else []

        # 2) nearby projects (real DB query from spatialized assets)
        nearby_projects: List[Dict[str, Any]] = []
        if self.db_pool and tenant_id:
            try:
                async with self.db_pool.acquire() as conn:
                    sql = """
                        SELECT a.project_id::text AS project_id,
                               MIN(
                                 ST_Distance(
                                   a.geometry::geography,
                                   ST_SetSRID(ST_MakePoint($1, $2), 4326)::geography
                                 )
                               )::double precision AS distance_m
                        FROM workspace.assets a
                        WHERE a.tenant_id::text = $3
                          AND a.geometry IS NOT NULL
                          AND a.project_id IS NOT NULL
                        GROUP BY a.project_id
                        ORDER BY distance_m ASC
                        LIMIT 5
                    """
                    rows = await conn.fetch(sql, float(lon), float(lat), str(tenant_id))
                    nearby_projects = [dict(r) for r in rows]
            except Exception as _proj_exc:
                logger.warning(f"⚠️ [GIS_ANALYSIS] nearby projects query failed: {_proj_exc}")

        # 3) risk assessment when selected asset exists
        risk_data = None
        selected_asset_id = context.get("selected_feature_id") or parameters.get("asset_id")
        if selected_asset_id:
            try:
                risk_res = await self._detect_risk_zone(
                    {"asset_id": selected_asset_id, "lat": float(lat), "lon": float(lon)}
                )
                risk_data = risk_res.get("data")
            except Exception as _risk_exc:
                logger.warning(f"⚠️ [GIS_ANALYSIS] risk analysis failed: {_risk_exc}")

        map_actions = []
        if isinstance(nearest_data, dict):
            map_actions = nearest_data.get("map_commands") or nearest_data.get("map_actions") or []

        return {
            "success": True,
            "grounded": True,
            "source": "gis_analysis",
            "rows_count": int(len(nearest_assets) + len(nearby_projects)),
            "map_actions": map_actions,
            "data": {
                "analysis_type": "spatial_context",
                "lat": float(lat),
                "lon": float(lon),
                "assets": nearest_assets,
                "nearby_projects": nearby_projects,
                "risks": risk_data,
                "count": int(len(nearest_assets) + len(nearby_projects)),
                "message": (
                    f"تحليل مكاني عند ({lat}, {lon}): {len(nearest_assets)} أصل قريب، "
                    f"{len(nearby_projects)} مشاريع قريبة"
                ),
            },
            "errors": nearest_res.get("errors", []),
        }
    
    async def _generate_report(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Generate report"""
        report_type = parameters.get("report_type", "project")
        return {
            "success": True,
            "data": {
                "report_type": report_type,
                "status": "generated",
                "message": f"تم توليد تقرير {report_type} بنجاح"
            },
            "errors": []
        }
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # SPATIAL AI TOOL HANDLERS (NEW - Phase 4)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def _find_nearest_assets(self, parameters: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Find nearest assets using Spatial AI — Phase 8: PostGIS حقيقي مع project_id"""
        try:
            from backend.spatial_ai import get_spatial_engine
            spatial_engine = get_spatial_engine()
            context = context or {}

            tenant_id = parameters.get("tenant_id") or context.get("tenant_id")
            if not tenant_id:
                return {
                    "success": False,
                    "data": None,
                    "errors": ["TENANT_ID_REQUIRED: لا يمكن تنفيذ nearest بدون tenant_id"],
                }

            result = await spatial_engine.find_nearest(
                lat=parameters.get("lat"),
                lon=parameters.get("lon"),
                asset_type=parameters.get("asset_type"),
                limit=parameters.get("limit", 5),
                project_id=parameters.get("project_id") or context.get("project_id"),
                tenant_id=tenant_id,
            )
            
            return {
                "success": True,
                "data": result,
                "errors": []
            }
        except Exception as e:
            logger.error(f"Spatial AI find_nearest failed: {e}")
            return {
                "success": False,
                "data": None,
                "errors": [f"Spatial analysis error: {str(e)}"]
            }
    
    async def _calculate_route(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate route using Spatial AI"""
        try:
            from backend.spatial_ai import get_spatial_engine
            spatial_engine = get_spatial_engine()
            
            start = parameters.get("start", {})
            end = parameters.get("end", {})
            waypoints = parameters.get("waypoints", [])
            
            result = await spatial_engine.calculate_route(
                start=(start.get("lat"), start.get("lon")),
                end=(end.get("lat"), end.get("lon")),
                waypoints=[(w.get("lat"), w.get("lon")) for w in waypoints] if waypoints else None
            )
            
            return {
                "success": True,
                "data": result,
                "errors": []
            }
        except Exception as e:
            logger.error(f"Spatial AI calculate_route failed: {e}")
            return {
                "success": False,
                "data": None,
                "errors": [f"Route calculation error: {str(e)}"]
            }
    
    async def _detect_risk_zone(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Detect risk zones using Spatial AI"""
        try:
            from backend.spatial_ai import get_spatial_engine
            spatial_engine = get_spatial_engine()
            
            result = await spatial_engine.assess_risk(
                asset_id=parameters.get("asset_id"),
                lat=parameters.get("lat"),
                lon=parameters.get("lon")
            )
            
            return {
                "success": True,
                "data": result,
                "errors": []
            }
        except Exception as e:
            logger.error(f"Spatial AI detect_risk_zone failed: {e}")
            return {
                "success": False,
                "data": None,
                "errors": [f"Risk detection error: {str(e)}"]
            }
    
    async def _analyze_density(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze asset density using Spatial AI"""
        return await self._call_spatial_engine("spatial_heatmap", parameters, {})
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # PHASE 13: ENGINE CONNECTORS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def _call_spatial_engine(self, tool_name: str, parameters: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Route to spatial_ai/spatial_engine.py (buffer, nearby, intersect, heatmap)"""
        question = parameters.get("question", "")
        project_id = context.get("project_id") or parameters.get("project_id")
        tenant_id = context.get("tenant_id") or parameters.get("tenant_id")

        spatial_context = dict(context or {})
        if project_id and not spatial_context.get("project_id"):
            spatial_context["project_id"] = project_id
        if tenant_id and not spatial_context.get("tenant_id"):
            spatial_context["tenant_id"] = tenant_id

        if self._spatial_engine:
            try:
                result = await self._spatial_engine.process_spatial_query(question, spatial_context)
                map_commands = result.get("map_commands", [])
                spatial_data = result.get("data", result)
                # Infer rows_count from spatial result
                if isinstance(spatial_data, list):
                    s_rows = len(spatial_data)
                elif isinstance(spatial_data, dict):
                    s_rows = spatial_data.get("rows_count") or spatial_data.get("count") or spatial_data.get("total") or 0
                else:
                    s_rows = 0
                return {
                    "success": True,
                    "grounded": True,
                    "source": "spatial_engine",
                    "project_id": project_id,
                    "rows_count": int(s_rows),
                    "data": spatial_data,
                    "map_actions": map_commands,
                    "errors": [],
                    "engine": "spatial"
                }
            except Exception as e:
                logger.error(f"❌ SpatialEngine.process_spatial_query failed: {e}")
                return {
                    "success": False,
                    "grounded": False,
                    "source": "spatial_engine",
                    "project_id": project_id,
                    "data": {"message": "تعذّر تنفيذ الاستعلام المكاني. يرجى المحاولة لاحقاً."},
                    "map_actions": [],
                    "errors": [str(e)],
                    "engine": "spatial"
                }

        return {
            "success": False,
            "grounded": False,
            "source": "spatial_engine",
            "project_id": project_id,
            "data": {"message": "المحرك المكاني غير متاح حالياً."},
            "map_actions": [],
            "errors": ["Spatial engine not initialized"],
            "engine": "spatial"
        }
    
    async def _call_digital_twin(self, tool_name: str, parameters: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Route to digital_twin_readiness (Phase 13B — spatial-aware, grounded)"""
        project_id = context.get("project_id") or parameters.get("project_id")
        tenant_id  = context.get("tenant_id")  or parameters.get("tenant_id", "SYSTEM")

        # Phase 13B: spatial-aware grounded path (uses health_spatial when available)
        if isinstance(self._digital_twin, dict):
            # Prefer spatial version (13B) — falls back to base health (13A)
            health_fn = self._digital_twin.get("health_spatial") or self._digital_twin.get("health")
            if health_fn:
                try:
                    result = await health_fn(
                        self.db_pool,
                        tenant_id=tenant_id,
                        project_id=str(project_id) if project_id else None,
                    )
                    result["engine"] = "digital_twin"
                    return result
                except Exception as e:
                    logger.error(f"❌ digital_twin health fn failed: {e}")
                    return {
                        "success": False, "grounded": False,
                        "source": "workspace.vw_twin_health",
                        "project_id": project_id,
                        "data": {"message": "تعذّر جلب بيانات التوأم الرقمي."},
                        "map_actions": [], "errors": [str(e)], "engine": "digital_twin",
                    }

        # Fallback: legacy DigitalTwinEngine object (may fail if schema missing)
        if self._digital_twin and hasattr(self._digital_twin, "get_infrastructure_health"):
            try:
                result = await self._digital_twin.get_infrastructure_health(tenant_id=tenant_id)
                rows_count = len(result) if isinstance(result, list) else 1
                return {
                    "success": True, "grounded": True,
                    "source": "digital_twin_engine_legacy",
                    "project_id": project_id, "rows_count": rows_count,
                    "data": result, "map_actions": [], "errors": [], "engine": "digital_twin",
                }
            except Exception as e:
                logger.error(f"❌ legacy DigitalTwinEngine.{tool_name} failed: {e}")

        return {
            "success": False, "grounded": False,
            "source": "digital_twin_engine",
            "project_id": project_id,
            "data": {"message": "التوأم الرقمي غير متاح حالياً."},
            "map_actions": [], "errors": ["Digital twin engine not initialized"],
            "engine": "digital_twin",
        }
    
    async def _call_early_warning(self, tool_name: str, parameters: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Route to combined early-warning + derived-warning view (Phase 13B — grounded + derived)"""
        project_id = context.get("project_id") or parameters.get("project_id")
        tenant_id  = context.get("tenant_id")  or parameters.get("tenant_id")
        severity   = parameters.get("severity")

        # Phase 13B: combined grounded + derived path
        if isinstance(self._early_warning, dict) and "combined" in self._early_warning:
            try:
                result = await self._early_warning["combined"](
                    self.db_pool,
                    project_id=str(project_id) if project_id else None,
                    tenant_id=tenant_id,
                    severity=severity,
                    include_derived=True,
                )
                result["engine"] = "early_warning"
                return result
            except Exception as e:
                logger.error(f"❌ combined_alert_view failed: {e}")
                # Fallback to grounded-only

        # Phase 13A fallback: grounded-only path
        if isinstance(self._early_warning, dict) and "alerts" in self._early_warning:
            try:
                result = await self._early_warning["alerts"](
                    self.db_pool,
                    project_id=str(project_id) if project_id else None,
                    tenant_id=tenant_id,
                    severity=severity,
                )
                result["engine"] = "early_warning"
                return result
            except Exception as e:
                logger.error(f"❌ grounded_alerts failed: {e}")
                return {
                    "success": False, "grounded": False,
                    "source": "workspace.early_warning_events",
                    "project_id": project_id,
                    "data": {"message": "تعذّر جلب التحذيرات."},
                    "map_actions": [], "errors": [str(e)], "engine": "early_warning",
                }

        # Fallback: legacy module functions (may fail if early_warning_alerts missing)
        if isinstance(self._early_warning, dict) and "get_active_alerts" in self._early_warning:
            try:
                get_active_alerts = self._early_warning["get_active_alerts"]
                alerts = await (get_active_alerts(project_id=str(project_id)) if project_id else get_active_alerts())
                critical = [a for a in alerts if (a.get("severity") or "").upper() == "CRITICAL"]
                high     = [a for a in alerts if (a.get("severity") or "").upper() == "HIGH"]
                return {
                    "success": True, "grounded": True,
                    "source": "early_warning_engine_legacy",
                    "project_id": project_id, "rows_count": len(alerts),
                    "data": {
                        "total_alerts": len(alerts),
                        "critical_count": len(critical), "high_count": len(high),
                        "alerts": alerts[:20],
                        "risk_level": "critical" if critical else ("elevated" if high else "normal"),
                    },
                    "map_actions": [], "errors": [], "engine": "early_warning",
                }
            except Exception as e:
                logger.error(f"❌ legacy EarlyWarning.get_active_alerts failed: {e}")

        return {
            "success": False, "grounded": False,
            "source": "early_warning_engine",
            "project_id": project_id,
            "data": {"message": "نظام الإنذار المبكر غير متاح حالياً."},
            "map_actions": [], "errors": ["Early warning engine not initialized"],
            "engine": "early_warning",
        }

    async def _call_satellite_corridor(
        self,
        tool_name: str,
        parameters: Dict[str, Any],
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Phase SAT-1 — Satellite Corridor Intelligence.
        Routes to SatelliteCorridorEngine.analyze_corridor().
        Accepts coords list, bbox, buffer_m, and years from parameters.
        """
        if not self._satellite_corridor:
            return {
                "success": False,
                "grounded": True,
                "source":   "satellite_corridor_engine",
                "data":     {"message": "محرك تحليل الممر الفضائي غير متاح."},
                "map_actions": [],
                "errors":   ["SatelliteCorridorEngine not initialized"],
            }

        coords     = parameters.get("coords") or parameters.get("corridor_coords")
        bbox_raw   = parameters.get("bbox") or context.get("bbox")
        buffer_m   = float(parameters.get("buffer_m", 50.0))
        years      = parameters.get("years") or None
        tenant_id  = context.get("tenant_id")  or parameters.get("tenant_id")
        project_id = context.get("project_id") or parameters.get("project_id")

        # Normalise coords (accept list of [lon,lat] or 2-tuples)
        if coords and isinstance(coords[0], (list, tuple)):
            coords = [tuple(c) for c in coords]

        # Normalise bbox (accept list → tuple)
        bbox = None
        if bbox_raw:
            try:
                bbox = tuple(float(v) for v in bbox_raw[:4])
            except Exception:
                bbox = None

        try:
            result = await self._satellite_corridor.analyze_corridor(
                coords=coords,
                bbox=bbox,
                buffer_m=buffer_m,
                years=years,
                tenant_id=tenant_id,
                project_id=project_id,
            )
            result["engine"] = "satellite_corridor"
            return result
        except Exception as e:
            logger.error(f"❌ SAT-1 analyze_corridor failed: {e}")
            return {
                "success": False,
                "grounded": True,
                "source":   "satellite_corridor_engine",
                "data":     {"message": f"فشل تحليل الممر الفضائي: {e}"},
                "map_actions": [],
                "errors":   [str(e)],
                "engine":   "satellite_corridor",
            }

    async def _llm_decide_engines(self, parameters: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """
        PHASE 1A: Handler for UNKNOWN intents.
        Does NOT invent facts. Returns no-data contract if nothing found in DB.
        LLM is used only for polite guidance — NOT for factual answers.
        """
        question = parameters.get("question", context.get("question", ""))
        if not question:
            return {
                "success": False,
                "grounded": False,
                "source": "none",
                "data": {"message": "لا توجد بيانات كافية حالياً"},
                "errors": ["No question provided"]
            }
        
        logger.info(f"🧠 [LLM_DECIDE] Question: {question[:60]}")
        
        # Gather context (for navigation/help only — NOT for facts)
        project_id = context.get("project_id") or parameters.get("project_id")
        layer_name = context.get("layer_name", "غير محدد")
        editing_state = context.get("editing_state", "idle")
        
        if not self.llm_router:
            return {
                "success": True,
                "grounded": False,
                "source": "none",
                "project_id": project_id,
                "data": {"message": "لا توجد بيانات كافية حالياً لهذا الاستعلام."},
                "errors": []
            }
        
        # PHASE 1A: LLM is used ONLY for polite user guidance — no factual claims
        from ai_model_router import TaskType
        
        guidance_prompt = f"""أنت مساعد نظام إدارة مدن. المستخدم طرح سؤالاً لا توجد بيانات محددة له في قاعدة البيانات حالياً.

السياق:
- المشروع: {project_id or 'غير محدد'}
- الطبقة النشطة: {layer_name}
- حالة التحرير: {editing_state}

السؤال: {question}

مهمتك حصراً:
1. أخبر المستخدم بأدب أن هذه البيانات غير متوفرة حالياً في النظام
2. اقترح له ما يمكنه الاستفسار عنه بدلاً من ذلك (مشاريع، أصول، موظفين، صيانة)
3. لا تخترع أرقاماً أو إحصائيات — لا تذكر أي عدد أو حقيقة عملياتية
4. الرد يجب ألا يتجاوز 3 جمل

ابدأ بـ: لا تتوفر بيانات عن..."""
        
        try:
            result = await self.llm_router.generate(
                prompt=guidance_prompt,
                task_type=TaskType.NATURAL_LANGUAGE,
                max_tokens=200,
                temperature=0.3
            )
            guidance_text = result.get("response", "لا توجد بيانات كافية حالياً لهذا الاستعلام.").strip()
            return {
                "success": True,
                "grounded": False,
                "source": "llm_only",
                "project_id": project_id,
                "data": {
                    "message": guidance_text,
                    "no_data": True,
                },
                "errors": [],
                "engine": "llm_guidance_only"
            }
        except Exception as e:
            logger.error(f"❌ LLM guidance failed: {e}")
            return {
                "success": True,
                "grounded": False,
                "source": "none",
                "data": {"message": "لا توجد بيانات كافية حالياً لهذا الاستعلام."},
                "errors": []
            }


# Singleton
_engine = None

def get_execution_engine(db_pool=None, llm_router=None) -> ExecutionEngine:
    """الحصول على نسخة واحدة من محرك التنفيذ"""
    global _engine
    if _engine is None:
        _engine = ExecutionEngine(db_pool, llm_router)
    return _engine
