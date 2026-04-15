"""
Task Planner - مخطط المهام
===========================

Plans execution strategy based on detected intent and available tools.

Planning Strategies:
    - Single Tool: Direct execution for simple queries
    - Sequential: Multi-step execution in order
    - Parallel: Execute multiple tools simultaneously
    - Conditional: Branch based on intermediate results
"""

import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from enum import Enum

from .intent_engine import Intent, IntentType
from .tool_registry import get_tool_registry, Tool

logger = logging.getLogger(__name__)


class ExecutionStrategy(Enum):
    """استراتيجية التنفيذ"""
    SINGLE = "single"              # أداة واحدة
    SEQUENTIAL = "sequential"      # تتابعي
    PARALLEL = "parallel"          # متوازي
    CONDITIONAL = "conditional"    # شرطي


@dataclass
class TaskStep:
    """خطوة في خطة التنفيذ"""
    tool_name: str
    parameters: Dict[str, Any]
    dependencies: List[str] = None  # أسماء الخطوات التي تعتمد عليها
    condition: Optional[str] = None  # شرط التنفيذ
    output_key: str = None           # مفتاح الإخراج
    
    def __post_init__(self):
        if self.dependencies is None:
            self.dependencies = []
        if self.output_key is None:
            self.output_key = f"step_{self.tool_name}"


@dataclass
class ExecutionPlan:
    """خطة تنفيذ كاملة"""
    strategy: ExecutionStrategy
    steps: List[TaskStep]
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "strategy": self.strategy.value,
            "steps": [
                {
                    "tool_name": step.tool_name,
                    "parameters": step.parameters,
                    "dependencies": step.dependencies,
                    "condition": step.condition,
                    "output_key": step.output_key
                }
                for step in self.steps
            ],
            "metadata": self.metadata
        }


class TaskPlanner:
    """
    مخطط المهام
    
    Converts detected intent into executable task plan.
    """
    
    def __init__(self):
        self.tool_registry = get_tool_registry()
        logger.info("📋 Task Planner initialized")
    
    def plan(self, intent: Intent, context: Dict[str, Any] = None) -> ExecutionPlan:
        """
        إنشاء خطة تنفيذ من النية
        
        Args:
            intent: النية المكتشفة
            context: سياق إضافي
        
        Returns:
            ExecutionPlan: خطة التنفيذ
        """
        logger.info(f"📋 Planning execution for intent: {intent.intent_type.value}")
        
        context = context or {}
        
        # Handle different intent types
        if intent.intent_type == IntentType.GREETING:
            return self._plan_greeting()
        
        elif intent.intent_type == IntentType.HELP:
            return self._plan_help()
        
        elif intent.intent_type == IntentType.QUERY:
            return self._plan_query(intent, context)
        
        elif intent.intent_type == IntentType.REPORT:
            return self._plan_report(intent, context)
        
        elif intent.intent_type == IntentType.ANALYSIS:
            return self._plan_analysis(intent, context)
        
        elif intent.intent_type == IntentType.ACTION:
            return self._plan_action(intent, context)
        
        # ── PHASE 13: New intent types ──────────────────────────────
        elif intent.intent_type == IntentType.SPATIAL:
            return self._plan_spatial(intent, context)
        
        elif intent.intent_type == IntentType.TWIN:
            return self._plan_twin(intent, context)
        
        elif intent.intent_type == IntentType.ANOMALY:
            return self._plan_anomaly(intent, context)

        # Phase SAT-1: satellite corridor intelligence
        elif intent.intent_type.value == "satellite":
            return self._plan_satellite(intent, context)

        else:
            # Phase 14D: UNKNOWN → not_understood (LLM does NOT decide execution)
            return self._plan_not_understood(intent)
    
    def _plan_greeting(self) -> ExecutionPlan:
        """خطة للرد على التحيات"""
        return ExecutionPlan(
            strategy=ExecutionStrategy.SINGLE,
            steps=[],
            metadata={
                "response_type": "greeting",
                "requires_execution": False,
                "static_response": True
            }
        )
    
    def _plan_help(self) -> ExecutionPlan:
        """خطة لطلب المساعدة"""
        return ExecutionPlan(
            strategy=ExecutionStrategy.SINGLE,
            steps=[
                TaskStep(
                    tool_name="system_stats",
                    parameters={},
                    output_key="capabilities"
                )
            ],
            metadata={
                "response_type": "help",
                "show_capabilities": True
            }
        )
    
    def _plan_query(self, intent: Intent, context: Dict[str, Any]) -> ExecutionPlan:
        """خطة لاستعلام البيانات"""

        # ── Phase 3: inject context-enriched asset_type into parameters ────
        # execution_engine._query_assets merges parameters["entities"] into
        # the ent dict it sends to smart_router — this is the zero-touch bridge.
        def _inject_asset_type(params: Dict[str, Any]) -> Dict[str, Any]:
            asset_type = intent.entities.get("asset_type")
            if asset_type:
                if "entities" not in params:
                    params["entities"] = {}
                params["entities"]["asset_type_semantic"] = asset_type
                logger.info(f"📋 [PLANNER] Injected asset_type_semantic={asset_type}")
            return params

        # Simple single-tool query
        if len(intent.suggested_tools) == 1:
            tool_name = intent.suggested_tools[0]
            tool = self.tool_registry.get_tool(tool_name)

            if not tool:
                logger.error(f"❌ Tool not found: {tool_name}")
                return self._plan_unknown(intent)

            # Extract parameters from entities
            parameters = self._extract_parameters(intent.entities, tool)
            # Phase 3: carry context-enriched asset_type downstream
            parameters = _inject_asset_type(parameters)

            return ExecutionPlan(
                strategy=ExecutionStrategy.SINGLE,
                steps=[
                    TaskStep(
                        tool_name=tool_name,
                        parameters=parameters,
                        output_key="query_result"
                    )
                ],
                metadata={
                    "response_type": "query",
                    "target": intent.entities.get("target", "data"),
                    "asset_type": intent.entities.get("asset_type"),
                    "context_enriched": intent.metadata.get("context_enriched", False),
                }
            )

        # Multiple tools - sequential execution
        elif len(intent.suggested_tools) > 1:
            steps = []
            for i, tool_name in enumerate(intent.suggested_tools):
                tool = self.tool_registry.get_tool(tool_name)
                if tool:
                    parameters = self._extract_parameters(intent.entities, tool)
                    # Phase 3: carry context-enriched asset_type for each step
                    parameters = _inject_asset_type(parameters)
                    steps.append(TaskStep(
                        tool_name=tool_name,
                        parameters=parameters,
                        output_key=f"result_{i}"
                    ))

            return ExecutionPlan(
                strategy=ExecutionStrategy.SEQUENTIAL,
                steps=steps,
                metadata={
                    "response_type": "query",
                    "multi_tool": True,
                    "asset_type": intent.entities.get("asset_type"),
                }
            )
        
        # No specific tools - use system stats as fallback
        return ExecutionPlan(
            strategy=ExecutionStrategy.SINGLE,
            steps=[
                TaskStep(
                    tool_name="system_stats",
                    parameters={},
                    output_key="stats"
                )
            ],
            metadata={
                "response_type": "query",
                "fallback": True
            }
        )
    
    def _plan_report(self, intent: Intent, context: Dict[str, Any]) -> ExecutionPlan:
        """خطة لتوليد التقارير"""
        
        # Determine report type from entities
        report_type = "project"  # default
        if "target" in intent.entities:
            target = intent.entities["target"]
            if "asset" in target.lower():
                report_type = "asset"
            elif "maintenance" in target.lower():
                report_type = "maintenance"
        
        return ExecutionPlan(
            strategy=ExecutionStrategy.SINGLE,
            steps=[
                TaskStep(
                    tool_name="generate_report",
                    parameters={
                        "report_type": report_type,
                        "format": "json"
                    },
                    output_key="report"
                )
            ],
            metadata={
                "response_type": "report",
                "report_type": report_type
            }
        )
    
    def _plan_analysis(self, intent: Intent, context: Dict[str, Any]) -> ExecutionPlan:
        """خطة للتحليل"""
        
        analysis_type = intent.entities.get("analysis_type", "general")
        tools = intent.suggested_tools or ["analytics_dashboard"]
        
        return ExecutionPlan(
            strategy=ExecutionStrategy.SINGLE,
            steps=[
                TaskStep(
                    tool_name=tools[0],
                    parameters=self._extract_parameters(intent.entities, 
                                                       self.tool_registry.get_tool(tools[0])),
                    output_key="analysis_result"
                )
            ],
            metadata={
                "response_type": "analysis",
                "analysis_type": analysis_type
            }
        )
    
    def _plan_action(self, intent: Intent, context: Dict[str, Any]) -> ExecutionPlan:
        """خطة لتنفيذ إجراء"""
        
        if not intent.suggested_tools:
            return self._plan_unknown(intent)
        
        tool_name = intent.suggested_tools[0]
        tool = self.tool_registry.get_tool(tool_name)
        
        if not tool:
            return self._plan_unknown(intent)
        
        parameters = self._extract_parameters(intent.entities, tool)
        
        return ExecutionPlan(
            strategy=ExecutionStrategy.SINGLE,
            steps=[
                TaskStep(
                    tool_name=tool_name,
                    parameters=parameters,
                    output_key="action_result"
                )
            ],
            metadata={
                "response_type": "action",
                "action": intent.entities.get("action", "execute")
            }
        )
    
    def _plan_unknown(self, intent: Intent) -> ExecutionPlan:
        """Phase 14D: غير معروف — يُعيد not_understood بدلاً من تفويض LLM"""
        return self._plan_not_understood(intent)

    def _plan_not_understood(
        self, intent: Intent
    ) -> ExecutionPlan:
        """
        Phase 14D — القانون: UNKNOWN intent = not_understood.
        LLM لا يقرر مسار التنفيذ أبداً.

        التدفق: execution_engine تلتقي هذه الخطة وتُعيد
        grounded=False للـ synthesizer ليصيغ رسالة "not_understood" بالعربية.
        """
        return ExecutionPlan(
            strategy=ExecutionStrategy.SINGLE,
            steps=[],   # لا أدوات — لا ړبرنامج تنفيذ
            metadata={
                "response_type":  "not_understood",
                "requires_execution": False,
                "grounded":       False,
                "no_data":        True,
                "original_question": (intent.entities or {}).get("question", ""),
                "original_intent":   intent.to_dict(),
                "unmapped_domain":   (intent.metadata or {}).get("unmapped_domain"),
            }
        )

    def _plan_llm_decision(self, intent: Intent) -> ExecutionPlan:
        """
        Phase 14D — محجوب في مسار التنفيذ.
        محجوظ كمرجع تاريخي فقط — لا يُستدعى بعد الآن.
        """
        logger.warning(
            "⚠️ [PLANNER] _plan_llm_decision called — redirecting to _plan_not_understood (Phase 14D)"
        )
        return self._plan_not_understood(intent)
    
    def _plan_spatial(self, intent: Intent, context: Dict[str, Any]) -> ExecutionPlan:
        """PHASE 13: Plan for spatial GIS operations"""
        tools = intent.suggested_tools or ["spatial_buffer"]
        tool_name = tools[0]
        entities = intent.entities or {}
        return ExecutionPlan(
            strategy=ExecutionStrategy.SINGLE,
            steps=[
                TaskStep(
                    tool_name=tool_name,
                    parameters={**entities, "question": entities.get("question", "")},
                    output_key="spatial_result"
                )
            ],
            metadata={
                "response_type": "spatial",
                "operation": entities.get("operation", "spatial"),
                "map_action": entities.get("action", "spatial")
            }
        )
    
    def _plan_twin(self, intent: Intent, context: Dict[str, Any]) -> ExecutionPlan:
        """PHASE 13: Plan for Digital Twin operations"""
        tools = intent.suggested_tools or ["digital_twin_health"]
        entities = intent.entities or {}
        return ExecutionPlan(
            strategy=ExecutionStrategy.SINGLE,
            steps=[
                TaskStep(
                    tool_name=tools[0],
                    parameters={**entities, "question": entities.get("question", "")},
                    output_key="twin_result"
                )
            ],
            metadata={
                "response_type": "digital_twin",
                "operation": entities.get("operation", "health_check")
            }
        )
    
    def _plan_anomaly(self, intent: Intent, context: Dict[str, Any]) -> ExecutionPlan:
        """PHASE 13: Plan for Anomaly/Risk detection"""
        tools = intent.suggested_tools or ["risk_assessment"]
        entities = intent.entities or {}
        # Run risk + early warning together
        steps = [
            TaskStep(
                tool_name=tools[0],
                parameters={**entities, "question": entities.get("question", "")},
                output_key="risk_result"
            )
        ]
        if len(tools) > 1:
            steps.append(TaskStep(
                tool_name=tools[1],
                parameters={**entities, "question": entities.get("question", "")},
                output_key="warning_result"
            ))
        return ExecutionPlan(
            strategy=ExecutionStrategy.SEQUENTIAL if len(steps) > 1 else ExecutionStrategy.SINGLE,
            steps=steps,
            metadata={
                "response_type": "anomaly_risk",
                "operation": entities.get("operation", "risk_analysis")
            }
        )

    def _plan_satellite(self, intent: Intent, context: Dict[str, Any]) -> ExecutionPlan:
        """Phase SAT-1: Plan for satellite corridor intelligence."""
        entities = intent.entities or {}
        # Corridor coords come from context (drawn path from GIS frontend)
        corridor_params: Dict[str, Any] = {
            "question":  entities.get("question", ""),
            "operation": entities.get("operation", "corridor_analysis"),
        }
        if context.get("corridor_coords"):
            corridor_params["coords"] = context["corridor_coords"]
        if context.get("bbox"):
            corridor_params["bbox"] = context["bbox"]
        if context.get("buffer_m"):
            corridor_params["buffer_m"] = context["buffer_m"]
        if context.get("years"):
            corridor_params["years"] = context["years"]
        return ExecutionPlan(
            strategy=ExecutionStrategy.SINGLE,
            steps=[
                TaskStep(
                    tool_name="satellite_corridor",
                    parameters=corridor_params,
                    output_key="satellite_result"
                )
            ],
            metadata={
                "response_type": "satellite_corridor",
                "operation": entities.get("operation", "corridor_analysis"),
            }
        )

    def _extract_parameters(self, entities: Dict[str, Any], tool: Optional[Tool]) -> Dict[str, Any]:
        """استخراج معاملات الأداة من الكيانات المستخرجة"""
        if not tool:
            return dict(entities) if entities else {}

        parameters = {}

        # Map entities to tool parameters
        for param_name, param_spec in tool.parameters.items():
            if param_name in entities:
                parameters[param_name] = entities[param_name]
            elif "default" in param_spec:
                parameters[param_name] = param_spec["default"]

        # Always carry key context fields that tools may not declare explicitly
        for key in ("question", "query_type", "asset_type", "condition", "status", "target"):
            if key in entities and key not in parameters:
                parameters[key] = entities[key]

        return parameters


# Singleton
_planner = None

def get_task_planner() -> TaskPlanner:
    """الحصول على نسخة واحدة من مخطط المهام"""
    global _planner
    if _planner is None:
        _planner = TaskPlanner()
    return _planner
