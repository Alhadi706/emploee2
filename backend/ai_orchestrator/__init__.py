"""
AI Orchestrator Module
======================

Centralized AI orchestration layer for Digital Employees System.

Architecture:
    User Request → Intent Detection → Task Planning → Tool Selection → Execution → Response Synthesis

Modules:
    - intent_engine: Detects user intent from natural language
    - task_planner: Plans execution strategy
    - tool_registry: Registry of available system tools
    - execution_engine: Executes planned tasks
    - response_synthesizer: Transforms raw data into natural responses (NEW)
    - conversation_context: Tracks conversation history for context-aware responses (NEW)
    - ai_orchestrator: Main orchestration coordinator
"""

from .ai_orchestrator import AIOrchestrator, get_orchestrator
from .intent_engine import IntentEngine, get_intent_engine
from .task_planner import TaskPlanner, get_task_planner
from .execution_engine import ExecutionEngine, get_execution_engine
from .tool_registry import ToolRegistry, get_tool_registry
from .response_synthesizer import ResponseSynthesizer, get_response_synthesizer
from .conversation_context import ConversationContext, ConversationSessionManager, get_session_manager

__all__ = [
    'AIOrchestrator',
    'get_orchestrator',
    'IntentEngine',
    'get_intent_engine',
    'TaskPlanner',
    'get_task_planner',
    'ExecutionEngine',
    'get_execution_engine',
    'ToolRegistry',
    'get_tool_registry',
    'ResponseSynthesizer',
    'get_response_synthesizer',
    'ConversationContext',
    'ConversationSessionManager',
    'get_session_manager'
]
