"""
💬 CONVERSATIONAL DIALOGUE MANAGER

Phase 15 - Multi-Turn Conversation Management
Handles clarification flows, context management, and progressive understanding

Author: Digital Employees Team
Date: February 27, 2026
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from enum import Enum
import json

from conversational_intent_engine import (
    IntentExtraction,
    ConversationContext,
    IntentType,
    ConfidenceLevel,
    ClarificationGenerator,
    ConversationalIntentEngine
)


# ============================================================================
# DIALOGUE STATE MANAGEMENT
# ============================================================================

class DialogueState(Enum):
    """Current state of the dialogue"""
    INITIAL = "initial"  # First interaction
    LISTENING = "listening"  # Waiting for user message
    EXTRACTING = "extracting"  # Processing intent
    CLARIFYING = "clarifying"  # Asking clarifying question
    CONFIRMING = "confirming"  # Confirming understanding
    ACTING = "acting"  # Taking action
    COMPLETED = "completed"  # Action completed
    STUCK = "stuck"  # Unable to proceed after multiple attempts
    ESCALATED = "escalated"  # Escalated to human


@dataclass
class DialogueTurn:
    """Single turn in the conversation"""
    turn_number: int
    timestamp: datetime
    
    # User input
    user_message: str
    user_message_type: str  # text, voice, location, image
    
    # System processing
    intent_extraction: Optional[IntentExtraction]
    dialogue_state: DialogueState
    
    # System response
    bot_response: str
    bot_action: Optional[str]  # create_request, send_notification, etc.
    bot_action_data: Optional[Dict]
    
    # Metadata
    processing_time: float
    confidence: float


@dataclass
class DialogueSession:
    """Complete conversation session"""
    session_id: str
    user_id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    
    # Session state
    current_state: DialogueState = DialogueState.INITIAL
    current_intent: Optional[IntentType] = None
    collected_data: Dict[str, Any] = field(default_factory=dict)
    
    # Conversation history
    turns: List[DialogueTurn] = field(default_factory=list)
    
    # Context
    context: ConversationContext = None
    
    # Metrics
    total_turns: int = 0
    clarification_turns: int = 0
    stuck_count: int = 0
    
    def add_turn(self, turn: DialogueTurn):
        """Add turn to session"""
        self.turns.append(turn)
        self.total_turns += 1
        
        if turn.dialogue_state == DialogueState.CLARIFYING:
            self.clarification_turns += 1
        
        if turn.dialogue_state == DialogueState.STUCK:
            self.stuck_count += 1
    
    def is_active(self) -> bool:
        """Check if session is still active"""
        return self.end_time is None
    
    def get_duration(self) -> float:
        """Get session duration in seconds"""
        end = self.end_time or datetime.now()
        return (end - self.start_time).total_seconds()


# ============================================================================
# RESPONSE GENERATION
# ============================================================================

class ResponseGenerator:
    """Generates bot responses based on dialogue state and extraction"""
    
    def __init__(self, language: str = "ar"):
        self.language = language
        self.clarifier = ClarificationGenerator(language)
    
    def generate_greeting(
        self,
        user_name: str,
        user_role: str,
        context: Dict = None
    ) -> str:
        """Generate personalized greeting"""
        
        if self.language == "ar":
            time_greeting = self._get_time_greeting_ar()
            
            # Role-based suggestions
            if user_role == "citizen":
                suggestions = [
                    "• الإبلاغ عن مشكلة صيانة (إنارة، صرف، نظافة...)",
                    "• متابعة معاملة سابقة",
                    "• الاستفسار عن خدمة"
                ]
            elif user_role == "technician":
                suggestions = [
                    "• عرض مهامي اليوم 📋",
                    "• تحديث حالة مهمة ⚙️",
                    "• طلب مواد من المستودع 📦"
                ]
            elif user_role == "manager":
                suggestions = [
                    "• الموافقات المعلقة ✅",
                    "• التقرير اليومي 📊",
                    "• إرسال مراسلة رسمية 📄"
                ]
            else:
                suggestions = [
                    "• الإبلاغ عن مشكلة",
                    "• متابعة معاملة",
                    "• طلب خدمة"
                ]
            
            # Add context-specific suggestions
            if context:
                if context.get("pending_approvals"):
                    count = len(context["pending_approvals"])
                    suggestions.insert(0, f"• ✅ لديك {count} موافقة معلقة")
                
                if context.get("active_tasks"):
                    count = len(context["active_tasks"])
                    suggestions.insert(0, f"• 📋 لديك {count} مهمة نشطة")
            
            greeting = f"""{time_greeting} {user_name}! 👋

أنا المساعد الذكي لبلدية الخبر.

💡 يمكنني مساعدتك في:
{chr(10).join(suggestions)}

🎤 يمكنك الكتابة أو إرسال رسالة صوتية

كيف يمكنني مساعدتك؟"""
            
        else:  # English
            suggestions = [
                "• Report a maintenance issue",
                "• Track a previous request",
                "• Inquire about a service"
            ]
            
            greeting = f"""Hello {user_name}! 👋

I'm the Al-Khobar Municipality Digital Assistant.

💡 I can help you with:
{chr(10).join(suggestions)}

🎤 You can type or send a voice message

How can I help you?"""
        
        return greeting
    
    def _get_time_greeting_ar(self) -> str:
        """Get time-appropriate Arabic greeting"""
        hour = datetime.now().hour
        
        if 5 <= hour < 12:
            return "صباح الخير"
        elif 12 <= hour < 17:
            return "مساء الخير"
        elif 17 <= hour < 21:
            return "مساء الخير"
        else:
            return "مرحباً"
    
    def generate_response(
        self,
        extraction: IntentExtraction,
        session: DialogueSession
    ) -> Tuple[str, DialogueState, Optional[Dict]]:
        """
        Generate bot response based on intent extraction
        
        Returns:
            (response_text, new_state, action_data)
        """
        
        # Handle very low confidence - unclear intent
        if extraction.confidence_level == ConfidenceLevel.VERY_LOW:
            return self._handle_unclear(extraction, session)
        
        # Handle stuck session (too many clarifications)
        if session.clarification_turns >= 5:
            return self._handle_stuck(session)
        
        # Handle clarification needed
        if extraction.needs_clarification():
            clarification = self.clarifier.generate_clarification(extraction, session.context)
            return (clarification, DialogueState.CLARIFYING, None)
        
        # Handle actionable extraction
        if extraction.is_actionable():
            # Check confidence level
            if extraction.confidence_level in [ConfidenceLevel.VERY_HIGH, ConfidenceLevel.HIGH]:
                # Act immediately
                return self._generate_action_response(extraction, session)
            else:  # MEDIUM confidence
                # Confirm first
                return self._generate_confirmation_request(extraction, session)
        
        # Fallback - shouldn't reach here
        return self._handle_unclear(extraction, session)
    
    def _handle_unclear(
        self,
        extraction: IntentExtraction,
        session: DialogueSession
    ) -> Tuple[str, DialogueState, None]:
        """Handle unclear intent"""
        
        if self.language == "ar":
            if session.clarification_turns == 0:
                response = """ممكن توضح أكثر؟ 💡

أمثلة لما يمكنني مساعدتك فيه:
• "الإنارة في شارع الملك فهد معطلة"
• "وين وصل بلاغي رقم #MNT-0847؟"
• "محتاج أسمنت للمشروع"
• "عرض مهامي اليوم"

أو فقط اكتب سؤالك بطريقتك"""
            else:
                response = """عذراً، لم أفهم بالضبط 🙏

هل يمكنك:
• شرح الموضوع بطريقة أخرى؟
• أو اختيار من الخيارات:
  1️⃣ بلاغ صيانة
  2️⃣ متابعة معاملة
  3️⃣ طلب مواد
  4️⃣ عرض مهامي
  5️⃣ التحدث مع موظف 👤"""
        else:
            response = """I didn't quite understand. Can you please clarify?

Examples:
• "Street light on King Fahd Road is broken"
• "Track request #MNT-0847"
• "I need cement"

Or just ask your question"""
        
        return (response, DialogueState.CLARIFYING, None)
    
    def _handle_stuck(
        self,
        session: DialogueSession
    ) -> Tuple[str, DialogueState, None]:
        """Handle stuck conversation (too many failed attempts)"""
        
        if self.language == "ar":
            response = """أعتذر بشدة 🙏

يبدو أنني لا أستطيع فهم طلبك بشكل صحيح.

هل تفضل:
1️⃣ نبدأ من جديد (سأساعدك خطوة بخطوة)
2️⃣ التحدث مع موظف بشري 👤
3️⃣ إرسال طلبك بالبريد الإلكتروني 📧
4️⃣ الاتصال بالرقم: 013-XXX-XXXX 📞

أو يمكنك شرح الموضوع بالتفصيل وسأبذل قصارى جهدي لفهمه."""
        else:
            response = """I sincerely apologize 🙏

I'm having difficulty understanding your request.

Would you prefer to:
1️⃣ Start over (I'll guide you step by step)
2️⃣ Speak with a human staff member 👤
3️⃣ Send your request by email 📧
4️⃣ Call: 013-XXX-XXXX 📞"""
        
        return (response, DialogueState.STUCK, None)
    
    def _generate_action_response(
        self,
        extraction: IntentExtraction,
        session: DialogueSession
    ) -> Tuple[str, DialogueState, Dict]:
        """Generate response when taking action"""
        
        intent = extraction.intent
        entities = {k: v.value for k, v in extraction.entities.items()}
        
        # Merge with collected data
        all_data = {**session.collected_data, **entities}
        
        # Generate action-specific response
        if intent == IntentType.MAINTENANCE_REQUEST:
            return self._action_maintenance_request(all_data)
        
        elif intent == IntentType.TRACK_REQUEST:
            return self._action_track_request(all_data, session)
        
        elif intent == IntentType.INVENTORY_REQUEST:
            return self._action_inventory_request(all_data)
        
        elif intent == IntentType.TASK_UPDATE:
            return self._action_task_update(all_data)
        
        elif intent == IntentType.APPROVAL_ACTION:
            return self._action_approval(all_data, session)
        
        elif intent == IntentType.GREETING:
            return self._action_greeting()
        
        elif intent == IntentType.THANKS:
            return self._action_thanks()
        
        else:
            # Generic action
            return self._action_generic(intent, all_data)
    
    def _action_maintenance_request(self, data: Dict) -> Tuple[str, DialogueState, Dict]:
        """Create maintenance request"""
        
        # Generate reference number
        ref_number = f"#MNT-2026-{hash(str(data)) % 10000:04d}"
        
        # Map category to Arabic
        category_ar = {
            "lighting": "إنارة الشوارع",
            "sewage": "صرف صحي",
            "cleaning": "نظافة",
            "roads": "الطرق",
            "parks": "الحدائق"
        }.get(data.get("category", ""), "عام")
        
        # Map urgency
        urgency_ar = {
            "high": "عالية",
            "medium": "متوسطة",
            "low": "عادية"
        }.get(data.get("urgency", "medium"), "متوسطة")
        
        if self.language == "ar":
            response = f"""✅ تم تسجيل البلاغ بنجاح!

📋 رقم البلاغ: {ref_number}
📍 الموقع: {data.get('location', 'غير محدد')}
⚡ نوع المشكلة: {category_ar}
🔴 الأولوية: {urgency_ar}
📝 الوصف: {data.get('description', 'تم التسجيل')}

{'⚠️ الأولوية عالية - سيتم تعيين فني خلال ساعة' if data.get('urgency') == 'high' else '⏱️ سيتم تعيين فني خلال 4 ساعات'}

🔔 سنرسل لك تحديثات تلقائية على Telegram

💡 احفظ رقم البلاغ للمتابعة"""
        else:
            response = f"""✅ Request created successfully!

📋 Reference #: {ref_number}
📍 Location: {data.get('location', 'Not specified')}
⚡ Issue: {data.get('category', 'General')}
🔴 Priority: {data.get('urgency', 'medium')}

A technician will be assigned within 4 hours.
Updates will be sent automatically."""
        
        action_data = {
            "action": "create_maintenance_request",
            "reference_number": ref_number,
            "data": data
        }
        
        return (response, DialogueState.COMPLETED, action_data)
    
    def _action_track_request(
        self,
        data: Dict,
        session: DialogueSession
    ) -> Tuple[str, DialogueState, Dict]:
        """Track request status"""
        
        ref_number = data.get("reference_number", "#MNT-2026-0847")
        
        if self.language == "ar":
            # Simulated status
            response = f"""📋 حالة البلاغ {ref_number}:

✅ الحالة: قيد التنفيذ
👤 الفني: أحمد المطيري
📱 رقم الفني: 050-XXX-XXXX
⏱️ بدأ العمل: منذ 30 دقيقة

📍 الموقع: شارع الملك فهد، حي الثقبة
💡 المشكلة: إنارة معطلة

🔧 الإجراء الحالي: استبدال المصابيح المعطلة

⏱️ الوقت المتوقع للإنجاز: 30 دقيقة

سأرسل لك إشعار عند الانتهاء ✅"""
        else:
            response = f"""📋 Request Status {ref_number}:

✅ Status: In Progress
👤 Technician: Ahmed Al-Mutairi
⏱️ Started: 30 minutes ago

Expected completion: 30 minutes"""
        
        action_data = {
            "action": "track_request",
            "reference_number": ref_number
        }
        
        return (response, DialogueState.COMPLETED, action_data)
    
    def _action_inventory_request(self, data: Dict) -> Tuple[str, DialogueState, Dict]:
        """Request materials"""
        
        ref_number = f"#INV-2026-{hash(str(data)) % 10000:04d}"
        
        if self.language == "ar":
            items_list = data.get("items", "مواد")
            quantity = data.get("quantity", "")
            
            response = f"""✅ تم تسجيل طلب المواد!

📋 رقم الطلب: {ref_number}
📦 المواد المطلوبة: {items_list}
📊 الكمية: {quantity}
🎯 المشروع: {data.get('project_name', 'غير محدد')}

⏱️ سيراجع مسؤول المستودع الطلب خلال 30 دقيقة

🔔 ستصلك تحديثات عن:
• الموافقة على الطلب
• جاهزية المواد
• وقت الاستلام

احفظ رقم الطلب: {ref_number}"""
        else:
            response = f"""✅ Materials request submitted!

📋 Request #: {ref_number}
📦 Items: {data.get('items', 'materials')}
📊 Quantity: {data.get('quantity', '')}

Warehouse manager will review within 30 minutes."""
        
        action_data = {
            "action": "create_inventory_request",
            "reference_number": ref_number,
            "data": data
        }
        
        return (response, DialogueState.COMPLETED, action_data)
    
    def _action_task_update(self, data: Dict) -> Tuple[str, DialogueState, Dict]:
        """Update task status"""
        
        task_id = data.get("task_id", "#TASK-001")
        status = data.get("status", "in_progress")
        
        status_ar = {
            "started": "بدأت",
            "in_progress": "قيد العمل",
            "completed": "مكتملة",
            "blocked": "متوقفة"
        }.get(status, "قيد العمل")
        
        if self.language == "ar":
            if status == "completed":
                response = f"""✅ ممتاز! تم تحديث المهمة {task_id}

الحالة: {status_ar} ✓

📊 ملخص العمل:
• المدة: {data.get('time_spent', '45 دقيقة')}
• الإجراء: {data.get('completion_notes', 'تم الإنجاز')}

🎉 أحسنت! شكراً على جهودك

📋 هل تريد:
• عرض المهمة التالية؟
• إنهاء اليوم؟"""
            else:
                response = f"""✅ تم تحديث المهمة {task_id}

الحالة الجديدة: {status_ar}

شكراً على التحديث! 💪"""
        else:
            response = f"""✅ Task {task_id} updated

Status: {status}

Thank you for the update!"""
        
        action_data = {
            "action": "update_task",
            "task_id": task_id,
            "status": status,
            "data": data
        }
        
        return (response, DialogueState.COMPLETED, action_data)
    
    def _action_approval(
        self,
        data: Dict,
        session: DialogueSession
    ) -> Tuple[str, DialogueState, Dict]:
        """Approve/reject item"""
        
        action = data.get("action", "approve")
        target = data.get("target", "الطلب")
        
        if self.language == "ar":
            if action == "approve":
                response = f"""✅ تمت الموافقة على {target}!

📤 تم إخطار الموظف المختص
⏱️ سيتم تنفيذ الإجراء فوراً

شكراً على سرعة الاستجابة! 🙏"""
            else:  # reject
                response = f"""❌ تم رفض {target}

📤 تم إخطار الموظف المختص
💬 السبب: {data.get('comment', 'لم يتم التوضيح')}"""
        else:
            if action == "approve":
                response = f"""✅ Approved {target}!

Notification sent to relevant staff."""
            else:
                response = f"""❌ Rejected {target}

Reason: {data.get('comment', 'Not specified')}"""
        
        action_data = {
            "action": "approval_action",
            "approval_action": action,
            "target": target,
            "data": data
        }
        
        return (response, DialogueState.COMPLETED, action_data)
    
    def _action_greeting(self) -> Tuple[str, DialogueState, None]:
        """Respond to greeting"""
        
        if self.language == "ar":
            response = """مرحباً! 👋 كيف يمكنني مساعدتك؟

💡 يمكنك:
• الإبلاغ عن مشكلة
• متابعة معاملة
• طلب خدمة

أو فقط اكتب سؤالك"""
        else:
            response = """Hello! 👋 How can I help you?"""
        
        return (response, DialogueState.LISTENING, None)
    
    def _action_thanks(self) -> Tuple[str, DialogueState, None]:
        """Respond to thanks"""
        
        if self.language == "ar":
            response = """العفو! 😊 شرفت بخدمتك

أي شيء ثاني؟ أنا هنا دائماً 24/7 🎯"""
        else:
            response = """You're welcome! 😊 Happy to help!

Anything else?"""
        
        return (response, DialogueState.COMPLETED, None)
    
    def _action_generic(
        self,
        intent: IntentType,
        data: Dict
    ) -> Tuple[str, DialogueState, Dict]:
        """Generic action for unhandled intents"""
        
        if self.language == "ar":
            response = f"""تمام! فهمت طلبك: {intent.value}

جاري المعالجة... ⏳"""
        else:
            response = f"""Got it! Processing: {intent.value}

Please wait... ⏳"""
        
        action_data = {
            "action": intent.value,
            "data": data
        }
        
        return (response, DialogueState.ACTING, action_data)
    
    def _generate_confirmation_request(
        self,
        extraction: IntentExtraction,
        session: DialogueSession
    ) -> Tuple[str, DialogueState, None]:
        """Generate confirmation request (medium confidence)"""
        
        entities = {k: v.value for k, v in extraction.entities.items()}
        all_data = {**session.collected_data, **entities}
        
        if self.language == "ar":
            # Build summary
            summary_parts = []
            for key, value in all_data.items():
                key_ar = {
                    "category": "نوع المشكلة",
                    "location": "الموقع",
                    "urgency": "الأولوية",
                    "description": "الوصف",
                    "items": "المواد",
                    "quantity": "الكمية"
                }.get(key, key)
                
                summary_parts.append(f"• {key_ar}: {value}")
            
            summary = "\n".join(summary_parts)
            
            response = f"""دعني أتأكد أنني فهمت صح:

{summary}

هل هذا صحيح؟
✅ نعم، تمام
✍️ تعديل
❌ لا، غير صحيح"""
        else:
            summary_parts = [f"• {k}: {v}" for k, v in all_data.items()]
            summary = "\n".join(summary_parts)
            
            response = f"""Let me confirm:

{summary}

Is this correct?
✅ Yes
✍️ Edit
❌ No"""
        
        return (response, DialogueState.CONFIRMING, None)


# ============================================================================
# DIALOGUE MANAGER
# ============================================================================

class ConversationalDialogueManager:
    """
    Main dialogue manager
    Orchestrates conversation flow, intent extraction, clarification, and actions
    """
    
    def __init__(self, language: str = "ar"):
        self.intent_engine = ConversationalIntentEngine()
        self.response_generator = ResponseGenerator(language)
        self.language = language
        
        # Active sessions
        self.sessions: Dict[str, DialogueSession] = {}
    
    def create_session(
        self,
        user_id: str,
        user_name: str = "",
        user_role: str = "citizen",
        context_data: Dict = None
    ) -> str:
        """Create new dialogue session"""
        
        session_id = f"session_{user_id}_{datetime.now().timestamp()}"
        
        # Create context
        context = ConversationContext(
            user_id=user_id,
            session_id=session_id,
            start_time=datetime.now(),
            user_role=user_role,
            user_name=user_name
        )
        
        # Add context data if provided
        if context_data:
            context.pending_approvals = context_data.get("pending_approvals", [])
            context.recent_requests = context_data.get("recent_requests", [])
            context.active_tasks = context_data.get("active_tasks", [])
        
        # Create session
        session = DialogueSession(
            session_id=session_id,
            user_id=user_id,
            start_time=datetime.now(),
            context=context
        )
        
        self.sessions[session_id] = session
        
        return session_id
    
    async def process_message(
        self,
        session_id: str,
        message: str,
        message_type: str = "text"
    ) -> Tuple[str, Optional[Dict]]:
        """
        Process user message and generate response
        
        Args:
            session_id: Session identifier
            message: User's message
            message_type: text, voice, location, image
        
        Returns:
            (bot_response, action_data)
        """
        
        start_time = datetime.now()
        
        # Get session
        session = self.sessions.get(session_id)
        if not session:
            return ("Error: Session not found", None)
        
        # Extract intent
        extraction = await self.intent_engine.extract_intent(message, session.context)
        
        # Update context
        session.context.add_message(
            role="user",
            content=message,
            entities={k: v.value for k, v in extraction.entities.items()}
        )
        
        # Merge extracted data with collected data
        session.collected_data.update({k: v.value for k, v in extraction.entities.items()})
        
        # Update current intent
        if extraction.confidence >= 0.60:
            session.current_intent = extraction.intent
            session.context.current_intent = extraction.intent
            session.context.recent_intents.append(extraction.intent)
        
        # Generate response
        bot_response, new_state, action_data = self.response_generator.generate_response(
            extraction, session
        )
        
        # Update session state
        session.current_state = new_state
        
        # Add bot response to context
        session.context.add_message(
            role="assistant",
            content=bot_response,
            entities={}
        )
        
        # Create turn record
        processing_time = (datetime.now() - start_time).total_seconds()
        turn = DialogueTurn(
            turn_number=session.total_turns + 1,
            timestamp=datetime.now(),
            user_message=message,
            user_message_type=message_type,
            intent_extraction=extraction,
            dialogue_state=new_state,
            bot_response=bot_response,
            bot_action=action_data.get("action") if action_data else None,
            bot_action_data=action_data,
            processing_time=processing_time,
            confidence=extraction.confidence
        )
        
        session.add_turn(turn)
        
        # Check if session should end
        if new_state in [DialogueState.COMPLETED, DialogueState.STUCK, DialogueState.ESCALATED]:
            if extraction.intent not in [IntentType.GREETING, IntentType.THANKS]:
                # Session can end
                pass
        
        return (bot_response, action_data)
    
    def get_session_summary(self, session_id: str) -> Dict:
        """Get session summary for analysis"""
        
        session = self.sessions.get(session_id)
        if not session:
            return {"error": "Session not found"}
        
        return {
            "session_id": session.session_id,
            "user_id": session.user_id,
            "duration": session.get_duration(),
            "total_turns": session.total_turns,
            "clarification_turns": session.clarification_turns,
            "stuck_count": session.stuck_count,
            "final_state": session.current_state.value,
            "intent": session.current_intent.value if session.current_intent else None,
            "collected_data": session.collected_data
        }


# ============================================================================
# EXAMPLE USAGE
# ============================================================================

async def test_dialogue_manager():
    """Test the dialogue manager with multi-turn conversation"""
    
    print("=" * 70)
    print("  CONVERSATIONAL DIALOGUE MANAGER - TEST")
    print("=" * 70)
    print()
    
    manager = ConversationalDialogueManager(language="ar")
    
    # Create session
    session_id = manager.create_session(
        user_id="citizen_123",
        user_name="أحمد",
        user_role="citizen"
    )
    
    print(f"📱 Session Created: {session_id}")
    print()
    
    # Simulate conversation
    conversation = [
        "في مشكلة بالحي",
        "صرف صحي",
        "حي الثقبة", "شارع الأمير محمد",
    ]
    
    for i, user_message in enumerate(conversation, 1):
        print(f"👤 User (Turn {i}): {user_message}")
        print("-" * 70)
        
        bot_response, action_data = await manager.process_message(
            session_id, user_message
        )
        
        print(f"🤖 Bot: {bot_response}")
        
        if action_data:
            print(f"\n⚙️ Action: {action_data.get('action')}")
            print(f"📋 Data: {json.dumps(action_data.get('data', {}), ensure_ascii=False, indent=2)}")
        
        print()
    
    # Get session summary
    summary = manager.get_session_summary(session_id)
    
    print("=" * 70)
    print("  SESSION SUMMARY")
    print("=" * 70)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    
    print("\n" + "=" * 70)
    print("  TEST COMPLETE")
    print("=" * 70)


if __name__ == "__main__":
    import asyncio
    asyncio.run(test_dialogue_manager())
