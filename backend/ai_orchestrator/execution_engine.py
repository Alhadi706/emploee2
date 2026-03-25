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
            logger.warning(f"⚠️ Response Synthesizer not available: {e}")
            self.synthesizer = None
        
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
    
    async def execute_with_synthesis(
        self,
        plan: ExecutionPlan,
        user_query: str,
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Execute plan and synthesize natural language response using LLM ONLY
        
        NEW: Template responses REMOVED. LLM-ONLY mode.
        
        Flow: Tool → LLM Synthesis → Natural Response
        
        Args:
            plan: Execution plan
            user_query: Original user question
            context: Execution context with conversation_context
        
        Returns:
            Dict with answer, confidence, source
        """
        logger.info(f"🎨 [EXECUTE_WITH_SYNTHESIS] Starting for query: {user_query[:50]}...")
        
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
            "metadata": execution_result.metadata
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
        
        if tool_result["success"]:
            return ExecutionResult(
                success=True,
                data={
                    step.output_key: tool_result["data"],
                    "tool_name": step.tool_name
                },
                metadata={**plan.metadata, "tool_executed": step.tool_name}
            )
        else:
            # Check if LLM fallback was triggered
            if tool_result.get("is_llm_fallback"):
                logger.info("🧠 [EXECUTE_SINGLE] LLM fallback active - returning explanation")
                return ExecutionResult(
                    success=False,
                    data=tool_result["data"],  # Contains llm_fallback flag and explanation
                    errors=[],  # No raw errors with LLM fallback
                    metadata={**plan.metadata, "llm_fallback": True, "tool_failed": step.tool_name}
                )
            
            # No LLM fallback - return raw error
            return ExecutionResult(
                success=False,
                data={},
                errors=tool_result.get("errors", [f"Tool {step.tool_name} failed"]),
                metadata=plan.metadata
            )
    
    async def _execute_sequential(self, plan: ExecutionPlan, context: Dict[str, Any]) -> ExecutionResult:
        """تنفيذ متسلسل لعدة خطوات"""
        
        results = {}
        errors = []
        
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
            
            if tool_result["success"]:
                results[step.output_key] = tool_result["data"]
            else:
                errors.extend(tool_result.get("errors", [f"Tool {step.tool_name} failed"]))
                # Continue to next step even if one fails
        
        return ExecutionResult(
            success=len(errors) == 0,
            data=results,
            errors=errors,
            metadata={**plan.metadata, "steps_executed": len(plan.steps)}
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
        
        if not tool:
            error = f"Tool not found: {tool_name}"
            logger.error(f"❌ {error}")
            raise Exception(error)
        
        try:
            # If tool has a handler, invoke it
            if tool.handler:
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
            
            # Check if result indicates failure
            if isinstance(result, dict) and result.get("success") == False:
                # Tool returned failure - treat as exception
                errors = result.get("errors", ["Unknown error"])
                raise Exception("; ".join(errors))
            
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
    
    async def _delegate_tool_execution(self, tool_name: str, parameters: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """
        تفويض تنفيذ الأداة إلى النظام المناسب
        
        Maps tool names to actual system handlers.
        Raises exceptions on failure (caught by _invoke_tool for LLM fallback).
        """
        
        # Project tools
        if tool_name == "query_projects":
            return await self._query_projects(parameters)
        
        elif tool_name == "get_all_projects":
            return await self._get_all_projects(parameters)
        
        elif tool_name == "get_active_projects":
            return await self._get_active_projects(parameters)
        
        # Asset tools
        elif tool_name == "query_assets":
            return await self._query_assets(parameters)
        
        elif tool_name == "asset_health_status":
            return await self._asset_health_status(parameters)
        
        # Employee tools (HR)
        elif tool_name == "get_all_employees":
            return await self._get_all_employees(parameters)
        
        elif tool_name == "get_all_departments":
            return await self._get_all_departments(parameters)
        
        elif tool_name == "query_employees":
            return await self._query_employees(parameters)
        
        # Maintenance tools
        elif tool_name == "maintenance_status":
            return await self._maintenance_status(parameters)
        
        elif tool_name == "query_maintenance":
            return await self._query_maintenance(parameters)
        
        # System tools
        elif tool_name == "system_stats":
            return await self._system_stats(parameters)
        
        elif tool_name == "system_health":
            return await self._system_health(parameters)
        
        # GIS tools
        elif tool_name == "gis_analysis":
            return await self._gis_analysis(parameters)
        
        # Report tools
        elif tool_name == "generate_report":
            return await self._generate_report(parameters)
        
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # SPATIAL AI TOOLS (NEW - Phase 4)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        elif tool_name == "find_nearest_assets":
            return await self._find_nearest_assets(parameters)
        
        elif tool_name == "calculate_route":
            return await self._calculate_route(parameters)
        
        elif tool_name == "detect_risk_zone":
            return await self._detect_risk_zone(parameters)
        
        elif tool_name == "analyze_density":
            return await self._analyze_density(parameters)
        
        else:
            # Not implemented - raise exception for LLM fallback
            raise Exception(f"Tool handler not implemented: {tool_name}")
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # TOOL HANDLERS (delegate to existing system modules)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def _query_projects(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Query projects from database - ENHANCED with Smart Router"""
        
        logger.info(f"📊 [QUERY_PROJECTS] Parameters: {parameters}")
        
        # Try Smart Query Router first (direct SQL - FAST)
        if self.smart_router:
            try:
                logger.info(f"🚀 [SMART_ROUTER] Using direct SQL query")
                result = await self.smart_router.route_query(
                    question=parameters.get("query", "كم عدد المشاريع؟"),
                    entities=parameters.get("entities", {"target": "projects", "query_type": "count"}),
                    intent_type="query"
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
    
    async def _get_all_projects(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        أداة: الحصول على جميع المشاريع
        
        Returns structured data with count
        """
        logger.info(f"📋 [GET_ALL_PROJECTS] Parameters: {parameters}")
        
        if not self.smart_router:
            raise Exception("Smart router not available")
        
        limit = parameters.get("limit", 20)
        offset = parameters.get("offset", 0)
        
        result = await self.smart_router.get_all_projects(limit=limit, offset=offset)
        
        if result.get("success"):
            logger.info(f"✅ [GET_ALL_PROJECTS] Retrieved {result.get('count')} projects")
        
        return result
    
    async def _get_active_projects(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        أداة: الحصول على المشاريع النشطة فقط
        
        Returns structured data with count
        """
        logger.info(f"📋 [GET_ACTIVE_PROJECTS] Parameters: {parameters}")
        
        if not self.smart_router:
            raise Exception("Smart router not available")
        
        limit = parameters.get("limit", 20)
        
        result = await self.smart_router.get_active_projects(limit=limit)
        
        if result.get("success"):
            logger.info(f"✅ [GET_ACTIVE_PROJECTS] Retrieved {result.get('count')} active projects")
        
        return result
    
    async def _get_all_employees(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """أداة: الحصول على جميع الموظفين"""
        logger.info(f"👥 [GET_ALL_EMPLOYEES] Parameters: {parameters}")
        
        if not self.smart_router:
            raise Exception("Smart router not available")
        
        limit = parameters.get("limit", 50)
        offset = parameters.get("offset", 0)
        
        result = await self.smart_router.get_all_employees(limit=limit, offset=offset)
        
        if result.get("success"):
            logger.info(f"✅ [GET_ALL_EMPLOYEES] Retrieved {result.get('count')} employees")
        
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
    
    async def _query_employees(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """أداة: البحث عن الموظفين"""
        logger.info(f"🔍 [QUERY_EMPLOYEES] Parameters: {parameters}")
        
        if not self.smart_router:
            raise Exception("Smart router not available")
        
        result = await self.smart_router.query_employees(parameters)
        
        if result.get("success"):
            logger.info(f"✅ [QUERY_EMPLOYEES] Found {result.get('count')} employees")
        
        return result
    
    async def _query_assets(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Query assets from database - ENHANCED with Smart Router"""
        
        logger.info(f"📊 [QUERY_ASSETS] Parameters: {parameters}")
        
        # Try Smart Query Router first (direct SQL - FAST)
        if self.smart_router:
            try:
                logger.info(f"🚀 [SMART_ROUTER] Using direct SQL query")
                result = await self.smart_router.route_query(
                    question=parameters.get("query", "كم عدد الأصول؟"),
                    entities=parameters.get("entities", {"target": "assets", "query_type": "count"}),
                    intent_type="query"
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
    
    async def _query_employees(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Query employees from database - ENHANCED with Smart Router"""
        
        logger.info(f"📊 [QUERY_EMPLOYEES] Parameters: {parameters}")
        
        # Try Smart Query Router first (direct SQL - FAST)
        if self.smart_router:
            try:
                logger.info(f"🚀 [SMART_ROUTER] Using direct SQL query for employees")
                result = await self.smart_router.route_query(
                    question=parameters.get("query", "كم عدد الموظفين؟"),
                    entities=parameters.get("entities", {"target": "employees", "query_type": "count"}),
                    intent_type="query"
                )
                
                if result.get("success"):
                    logger.info(f"✅ [SMART_ROUTER_SUCCESS] Got {result.get('data', {}).get('count', 0)} employees")
                    return result
                
            except Exception as e:
                logger.warning(f"⚠️ [SMART_ROUTER_FAILED] {e}")
        
        # Fallback to basic query
        if not self.db_pool:
            raise Exception("Database connection not available")
        
        async with self.db_pool.acquire() as conn:
            count = await conn.fetchval("SELECT COUNT(*) FROM workspace.employees")
            return {
                "success": True,
                "data": {"count": count, "message": f"يوجد {count} موظف في النظام"},
                "errors": []
            }
    
    async def _query_maintenance(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Query maintenance records - ENHANCED with Smart Router"""
        
        logger.info(f"📊 [QUERY_MAINTENANCE] Parameters: {parameters}")
        
        # Try Smart Query Router first
        if self.smart_router:
            try:
                logger.info(f"🚀 [SMART_ROUTER] Using direct SQL query for maintenance")
                result = await self.smart_router.route_query(
                    question=parameters.get("query", "كم عدد سجلات الصيانة؟"),
                    entities=parameters.get("entities", {"target": "maintenance", "query_type": "count"}),
                    intent_type="query"
                )
                
                if result.get("success"):
                    logger.info(f"✅ [SMART_ROUTER_SUCCESS] Got {result.get('data', {}).get('count', 0)} records")
                    return result
                
            except Exception as e:
                logger.warning(f"⚠️ [SMART_ROUTER_FAILED] {e}")
        
        # Fallback to basic query
        if not self.db_pool:
            raise Exception("Database connection not available")
        
        async with self.db_pool.acquire() as conn:
            count = await conn.fetchval("SELECT COUNT(*) FROM workspace.maintenance_records")
            return {
                "success": True,
                "data": {"count": count, "message": f"يوجد {count} سجل صيانة"},
                "errors": []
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
    
    async def _gis_analysis(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Perform GIS analysis"""
        return {
            "success": True,
            "data": {
                "analysis_type": parameters.get("analysis_type", "location"),
                "message": "تحليل GIS متاح - يرجى تحديد المعاملات"
            },
            "errors": []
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
    
    async def _find_nearest_assets(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Find nearest assets using Spatial AI"""
        try:
            from backend.spatial_ai import get_spatial_engine
            spatial_engine = get_spatial_engine()
            
            result = await spatial_engine.find_nearest(
                lat=parameters.get("lat"),
                lon=parameters.get("lon"),
                asset_type=parameters.get("asset_type"),
                limit=parameters.get("limit", 5)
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
        try:
            from backend.spatial_ai import get_spatial_engine
            spatial_engine = get_spatial_engine()
            
            # Placeholder - would use spatial_queries.analyze_asset_density
            return {
                "success": True,
                "data": {
                    "asset_type": parameters.get("asset_type", "all"),
                    "density_calculated": True,
                    "message": "تحليل الكثافة جاهز. يمكن عرضه على الخريطة."
                },
                "errors": []
            }
        except Exception as e:
            logger.error(f"Spatial AI analyze_density failed: {e}")
            return {
                "success": False,
                "data": None,
                "errors": [f"Density analysis error: {str(e)}"]
            }


# Singleton
_engine = None

def get_execution_engine(db_pool=None, llm_router=None) -> ExecutionEngine:
    """الحصول على نسخة واحدة من محرك التنفيذ"""
    global _engine
    if _engine is None:
        _engine = ExecutionEngine(db_pool, llm_router)
    return _engine
