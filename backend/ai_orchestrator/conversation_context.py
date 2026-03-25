"""
Conversation Context Manager - مدير سياق المحادثة
=================================================

Tracks conversation history and maintains context for follow-up queries.

Features:
    - Multi-turn conversation tracking
    - Previous query/response storage
    - Entity extraction and caching
    - Context-aware query resolution
    - Session management
"""

import logging
import time
from typing import Dict, Any, List, Optional
from collections import deque
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class ConversationTurn:
    """دورة محادثة واحدة"""
    
    query: str
    response: str
    tool_data: Dict[str, Any]
    entities: Dict[str, Any]
    timestamp: float
    intent: str = "unknown"
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "query": self.query,
            "response": self.response,
            "tool_data": self.tool_data,
            "entities": self.entities,
            "timestamp": self.timestamp,
            "intent": self.intent
        }


class ConversationContext:
    """
    مدير سياق المحادثة
    
    Maintains conversation history and context for intelligent follow-ups.
    """
    
    def __init__(self, session_id: str, max_history: int = 10):
        """
        Initialize Conversation Context
        
        Args:
            session_id: Unique session identifier
            max_history: Maximum number of turns to keep
        """
        self.session_id = session_id
        self.max_history = max_history
        self.history: deque[ConversationTurn] = deque(maxlen=max_history)
        self.cached_entities: Dict[str, Any] = {}
        self.created_at = time.time()
        
        logger.info(f"💬 [CONTEXT] Session {session_id} created")
    
    def add_turn(
        self,
        query: str,
        response: str,
        tool_data: Dict[str, Any],
        entities: Dict[str, Any],
        intent: str = "unknown"
    ):
        """Add a conversation turn to history"""
        
        turn = ConversationTurn(
            query=query,
            response=response,
            tool_data=tool_data,
            entities=entities,
            timestamp=time.time(),
            intent=intent
        )
        
        self.history.append(turn)
        
        # Update cached entities
        self._update_cached_entities(entities, tool_data)
        
        logger.info(f"💬 [CONTEXT] Added turn #{len(self.history)} to session {self.session_id}")
    
    def get_last_turn(self) -> Optional[ConversationTurn]:
        """Get the last conversation turn"""
        return self.history[-1] if self.history else None
    
    def get_last_n_turns(self, n: int) -> List[ConversationTurn]:
        """Get last N conversation turns"""
        return list(self.history)[-n:] if self.history else []
    
    def get_cached_entity(self, entity_type: str) -> Optional[Any]:
        """Get cached entity by type"""
        return self.cached_entities.get(entity_type)
    
    def resolve_follow_up(self, query: str) -> Dict[str, Any]:
        """
        Resolve follow-up queries using context
        
        Handles queries like:
        - "أين توجد هذه المشاريع؟" → uses previous projects data
        - "كم عددها؟" → uses previous entity type
        - "أعطني تفاصيل أكثر" → uses previous query results
        """
        
        logger.info(f"💬 [CONTEXT] Resolving follow-up: {query[:50]}...")
        
        resolution = {
            "is_follow_up": False,
            "previous_data": None,
            "entities": {},
            "suggested_intent": None
        }
        
        # Check for follow-up indicators
        follow_up_indicators = [
            "هذه", "هذا", "ذلك", "تلك",  # demonstratives
            "أين", "كم عدد", "ما هي",  # question words with implicit reference
            "أعطني", "أرني", "اعرض",  # commands without object
            "تفاصيل", "معلومات", "بيانات"  # info requests
        ]
        
        query_lower = query.lower()
        is_follow_up = any(indicator in query_lower for indicator in follow_up_indicators)
        
        if not is_follow_up or not self.history:
            return resolution
        
        resolution["is_follow_up"] = True
        last_turn = self.get_last_turn()
        
        # Provide previous data for context
        resolution["previous_data"] = last_turn.tool_data
        resolution["entities"] = last_turn.entities
        
        # Detect follow-up type
        if "أين" in query or "موقع" in query or "location" in query_lower:
            # Location follow-up
            resolution["suggested_intent"] = "query_locations"
            resolution["entities"]["target"] = last_turn.entities.get("target", "projects")
        
        elif "كم" in query or "عدد" in query or "count" in query_lower:
            # Count follow-up
            resolution["suggested_intent"] = "query_count"
            resolution["entities"]["target"] = last_turn.entities.get("target", "projects")
        
        elif "تفاصيل" in query or "details" in query_lower:
            # Details follow-up
            resolution["suggested_intent"] = "query_details"
            
            # If previous data had a list, use it
            if isinstance(last_turn.tool_data.get("data"), list):
                resolution["previous_data"] = last_turn.tool_data
        
        logger.info(f"💬 [CONTEXT] Follow-up resolved: {resolution['suggested_intent']}")
        
        return resolution
    
    def get_context_summary(self) -> str:
        """Get a text summary of conversation context for LLM"""
        
        if not self.history:
            return "لا يوجد سياق سابق."
        
        summary = "السياق السابق:\n"
        
        for i, turn in enumerate(self.get_last_n_turns(3), 1):
            summary += f"{i}. المستخدم: {turn.query}\n"
            summary += f"   الرد: {turn.response[:100]}...\n"
        
        # Add cached entities
        if self.cached_entities:
            summary += "\nالكيانات المخزنة:\n"
            for entity_type, entity_data in self.cached_entities.items():
                if isinstance(entity_data, dict) and "count" in entity_data:
                    summary += f"- {entity_type}: {entity_data['count']} عنصر\n"
        
        return summary
    
    def _update_cached_entities(self, entities: Dict[str, Any], tool_data: Dict[str, Any]):
        """Update cached entities from tool results"""
        
        # Cache entity types (projects, assets, employees, etc.)
        if "target" in entities:
            target = entities["target"]
            self.cached_entities[target] = tool_data.get("data", {})
        
        # Cache specific IDs
        for key in ["project_id", "asset_id", "employee_id"]:
            if key in entities:
                self.cached_entities[key] = entities[key]
        
        # Cache locations
        data = tool_data.get("data", {})
        if isinstance(data, dict):
            if "coordinates" in data or "location" in data:
                self.cached_entities["last_location"] = {
                    "coordinates": data.get("coordinates"),
                    "location": data.get("location")
                }
    
    def clear(self):
        """Clear conversation history"""
        self.history.clear()
        self.cached_entities.clear()
        logger.info(f"💬 [CONTEXT] Session {self.session_id} cleared")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "session_id": self.session_id,
            "created_at": self.created_at,
            "turn_count": len(self.history),
            "history": [turn.to_dict() for turn in self.history],
            "cached_entities": self.cached_entities
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SESSION MANAGER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class ConversationSessionManager:
    """
    مدير جلسات المحادثة
    
    Manages multiple conversation sessions.
    """
    
    def __init__(self, max_sessions: int = 100):
        self.sessions: Dict[str, ConversationContext] = {}
        self.max_sessions = max_sessions
        
        logger.info("💬 [SESSION_MANAGER] Initialized")
    
    def get_or_create_session(self, session_id: str) -> ConversationContext:
        """Get existing session or create new one"""
        
        if session_id not in self.sessions:
            # Clean up old sessions if limit reached
            if len(self.sessions) >= self.max_sessions:
                self._cleanup_old_sessions()
            
            self.sessions[session_id] = ConversationContext(session_id)
        
        return self.sessions[session_id]
    
    def get_session(self, session_id: str) -> Optional[ConversationContext]:
        """Get existing session"""
        return self.sessions.get(session_id)
    
    def delete_session(self, session_id: str):
        """Delete a session"""
        if session_id in self.sessions:
            del self.sessions[session_id]
            logger.info(f"💬 [SESSION_MANAGER] Deleted session {session_id}")
    
    def _cleanup_old_sessions(self):
        """Remove oldest sessions"""
        
        # Sort by creation time
        sorted_sessions = sorted(
            self.sessions.items(),
            key=lambda x: x[1].created_at
        )
        
        # Remove oldest 20%
        to_remove = int(len(sorted_sessions) * 0.2)
        for session_id, _ in sorted_sessions[:to_remove]:
            del self.sessions[session_id]
        
        logger.info(f"💬 [SESSION_MANAGER] Cleaned up {to_remove} old sessions")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get session statistics"""
        return {
            "total_sessions": len(self.sessions),
            "max_sessions": self.max_sessions,
            "active_sessions": [
                {
                    "session_id": sid,
                    "turns": len(ctx.history),
                    "age_seconds": time.time() - ctx.created_at
                }
                for sid, ctx in self.sessions.items()
            ]
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SINGLETON ACCESS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

_session_manager_instance = None


def get_session_manager() -> ConversationSessionManager:
    """Get or create ConversationSessionManager singleton"""
    global _session_manager_instance
    
    if _session_manager_instance is None:
        _session_manager_instance = ConversationSessionManager()
    
    return _session_manager_instance
