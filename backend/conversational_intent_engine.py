"""
🧠 CONVERSATIONAL INTENT EXTRACTION ENGINE

Phase 15 - Core Intelligence
Extracts intents and entities from natural language (Arabic/English)

Author: Digital Employees Team
Date: February 27, 2026
"""

import re
import json
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from enum import Enum
import asyncio

# Import existing LLM infrastructure
try:
    from llm import generate_completion, llm_available
except ImportError:
    # Fallback for testing
    llm_available = False
    async def generate_completion(prompt: str, temperature: float = 0.1) -> str:
        return '{"intent": "general_inquiry", "confidence": 0.5, "entities": {}, "missing_required": [], "ambiguities": []}'


# ============================================================================
# INTENT DEFINITIONS
# ============================================================================

class IntentType(Enum):
    """All possible user intents"""
    
    # Maintenance & Infrastructure
    MAINTENANCE_REQUEST = "maintenance_request"  # Report infrastructure issue
    TRACK_REQUEST = "track_request"  # Check status of request
    
    # Finance
    FINANCE_INQUIRY = "finance_inquiry"  # Ask about budget/expenses
    FINANCE_APPROVAL = "finance_approval"  # Approve/reject finance request
    
    # Correspondence
    CORRESPONDENCE_CREATE = "correspondence_create"  # Draft official letter
    CORRESPONDENCE_REVIEW = "correspondence_review"  # Review/approve letter
    
    # Inventory
    INVENTORY_REQUEST = "inventory_request"  # Request materials from warehouse
    INVENTORY_CHECK = "inventory_check"  # Check stock levels
    
    # Approvals (Generic)
    APPROVAL_LIST = "approval_list"  # Show pending approvals
    APPROVAL_ACTION = "approval_action"  # Approve/reject specific item
    
    # Task Management
    TASK_LIST = "task_list"  # Show my tasks
    TASK_UPDATE = "task_update"  # Update task status
    
    # Reporting
    REPORT_GENERATE = "report_generate"  # Generate report
    REPORT_VIEW = "report_view"  # View existing report
    
    # General
    GREETING = "greeting"  # Just saying hello
    THANKS = "thanks"  # Expressing gratitude
    COMPLAINT = "complaint"  # Complaint about service
    GENERAL_INQUIRY = "general_inquiry"  # Ask general question
    UNCLEAR = "unclear"  # Cannot determine intent
    
    # Navigation
    HELP = "help"  # User asking for help
    CANCEL = "cancel"  # Cancel current operation
    RESTART = "restart"  # Start over


# ============================================================================
# CONFIDENCE THRESHOLDS
# ============================================================================

class ConfidenceLevel(Enum):
    """Confidence level categories"""
    VERY_HIGH = "very_high"  # 0.95-1.0 - Act immediately
    HIGH = "high"  # 0.85-0.94 - Act with brief confirmation
    MEDIUM = "medium"  # 0.60-0.84 - Confirm before acting
    LOW = "low"  # 0.40-0.59 - Ask clarifying questions
    VERY_LOW = "very_low"  # <0.40 - Ask open-ended question


def get_confidence_level(confidence: float) -> ConfidenceLevel:
    """Convert confidence score to level"""
    if confidence >= 0.95:
        return ConfidenceLevel.VERY_HIGH
    elif confidence >= 0.85:
        return ConfidenceLevel.HIGH
    elif confidence >= 0.60:
        return ConfidenceLevel.MEDIUM
    elif confidence >= 0.40:
        return ConfidenceLevel.LOW
    else:
        return ConfidenceLevel.VERY_LOW


# ============================================================================
# DATA STRUCTURES
# ============================================================================

@dataclass
class Entity:
    """Extracted entity from user message"""
    type: str  # Entity type (location, category, priority, etc.)
    value: Any  # Extracted value
    confidence: float  # Confidence in extraction (0.0-1.0)
    raw_text: str  # Original text that was extracted from
    alternatives: List[Any] = field(default_factory=list)  # Alternative interpretations


@dataclass
class Ambiguity:
    """Represents an ambiguous entity needing clarification"""
    entity_type: str  # What needs clarification
    possible_values: List[Any]  # Possible interpretations
    context: str  # Why it's ambiguous
    clarification_question: str  # Question to ask user


@dataclass
class IntentExtraction:
    """Result of intent extraction from user message"""
    
    # Core intent
    intent: IntentType
    confidence: float  # Overall confidence (0.0-1.0)
    confidence_level: ConfidenceLevel
    
    # Extracted entities
    entities: Dict[str, Entity]
    
    # Missing information
    missing_required: List[str]  # Required fields not extracted
    missing_optional: List[str]  # Optional fields not extracted
    
    # Ambiguities
    ambiguities: List[Ambiguity]
    
    # Context
    raw_message: str
    language: str  # 'ar' or 'en'
    processing_time: float  # Seconds
    
    # Metadata
    timestamp: datetime = field(default_factory=datetime.now)
    llm_raw_response: Optional[str] = None
    
    def is_actionable(self) -> bool:
        """Can we act on this extraction?"""
        return (
            self.confidence >= 0.60 and
            len(self.missing_required) == 0 and
            len(self.ambiguities) == 0
        )
    
    def needs_clarification(self) -> bool:
        """Does this need clarification before acting?"""
        return (
            len(self.missing_required) > 0 or
            len(self.ambiguities) > 0 or
            self.confidence < 0.85
        )
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization"""
        return {
            "intent": self.intent.value,
            "confidence": self.confidence,
            "confidence_level": self.confidence_level.value,
            "entities": {k: asdict(v) for k, v in self.entities.items()},
            "missing_required": self.missing_required,
            "missing_optional": self.missing_optional,
            "ambiguities": [asdict(a) for a in self.ambiguities],
            "raw_message": self.raw_message,
            "language": self.language,
            "processing_time": self.processing_time,
            "is_actionable": self.is_actionable(),
            "needs_clarification": self.needs_clarification()
        }


@dataclass
class ConversationContext:
    """Maintains conversation state across turns"""
    user_id: str
    session_id: str
    start_time: datetime
    
    # Message history
    messages: List[Dict] = field(default_factory=list)
    
    # Intent tracking
    current_intent: Optional[IntentType] = None
    intent_confidence: float = 0.0
    partial_data: Dict[str, Any] = field(default_factory=dict)
    
    # Clarification state
    awaiting_clarification: bool = False
    clarification_for: str = ""
    clarification_attempts: int = 0
    
    # Context from previous turns
    recent_intents: List[IntentType] = field(default_factory=list)
    mentioned_entities: Dict[str, Any] = field(default_factory=dict)
    
    # User profile
    user_role: str = "citizen"  # citizen, technician, manager, finance, admin
    user_name: str = ""
    
    # External context
    pending_approvals: List[Dict] = field(default_factory=list)
    recent_requests: List[Dict] = field(default_factory=list)
    active_tasks: List[Dict] = field(default_factory=list)
    
    def add_message(self, role: str, content: str, entities: Dict = None):
        """Add message to history"""
        self.messages.append({
            "role": role,
            "content": content,
            "entities": entities or {},
            "timestamp": datetime.now().isoformat()
        })
        
        # Update mentioned entities
        if entities:
            self.mentioned_entities.update(entities)
    
    def merge_partial_data(self, new_data: Dict):
        """Merge new extracted data with partial data"""
        self.partial_data.update(new_data)
    
    def is_complete(self, required_fields: List[str]) -> bool:
        """Check if we have all required data"""
        return all(field in self.partial_data for field in required_fields)
    
    def get_recent_context(self, turns: int = 3) -> List[Dict]:
        """Get last N conversation turns"""
        return self.messages[-turns:] if self.messages else []


# ============================================================================
# INTENT SCHEMAS
# ============================================================================

INTENT_SCHEMAS = {
    IntentType.MAINTENANCE_REQUEST: {
        "required": ["category", "location"],
        "optional": ["urgency", "description", "exact_address", "attachments"],
        "categories": ["lighting", "sewage", "cleaning", "roads", "parks", "other"],
        "urgencies": ["high", "medium", "low"]
    },
    
    IntentType.TRACK_REQUEST: {
        "required": [],  # Either reference_number OR recent_request
        "optional": ["reference_number", "recent_request"],
        "context_dependent": True  # Can use conversation context
    },
    
    IntentType.FINANCE_INQUIRY: {
        "required": [],
        "optional": ["budget_code", "fiscal_year", "department", "query_type"],
        "query_types": ["balance", "expenses", "comparison", "forecast"]
    },
    
    IntentType.INVENTORY_REQUEST: {
        "required": ["items", "quantity"],
        "optional": ["project_name", "justification", "urgency"],
    },
    
    IntentType.APPROVAL_ACTION: {
        "required": ["action", "target"],
        "optional": ["comment", "conditions"],
        "actions": ["approve", "reject", "request_changes"],
        "context_dependent": True
    },
    
    IntentType.TASK_UPDATE: {
        "required": ["task_id", "status"],
        "optional": ["completion_notes", "time_spent", "materials_used"],
        "statuses": ["started", "in_progress", "completed", "blocked"]
    },
}


# ============================================================================
# INTENT EXTRACTION ENGINE
# ============================================================================

class ConversationalIntentEngine:
    """
    Core engine for extracting intents and entities from natural language
    """
    
    def __init__(self):
        self.intent_schemas = INTENT_SCHEMAS
        self.llm_enabled = llm_available
    
    async def extract_intent(
        self,
        message: str,
        context: Optional[ConversationContext] = None
    ) -> IntentExtraction:
        """
        Main entry point: Extract intent and entities from user message
        
        Args:
            message: User's natural language message
            context: Conversation context (optional)
        
        Returns:
            IntentExtraction with intent, entities, and confidence
        """
        start_time = datetime.now()
        
        # Detect language
        language = self._detect_language(message)
        
        # Preprocess message
        cleaned_message = self._preprocess_message(message, language)
        
        # Build LLM prompt
        prompt = self._build_extraction_prompt(cleaned_message, context, language)
        
        # Call LLM
        try:
            llm_response = await generate_completion(prompt, temperature=0.1)
            llm_data = self._parse_llm_response(llm_response)
        except Exception as e:
            print(f"❌ LLM extraction failed: {e}")
            # Fallback to rule-based extraction
            llm_data = self._fallback_extraction(cleaned_message, context)
            llm_response = None
        
        # Parse intent
        intent = IntentType(llm_data.get("intent", "unclear"))
        
        # Parse entities
        entities = self._parse_entities(llm_data.get("entities", {}))
        
        # Identify missing required fields
        schema = self.intent_schemas.get(intent, {})
        required_fields = schema.get("required", [])
        missing_required = [
            field for field in required_fields
            if field not in entities
        ]
        
        # Identify missing optional fields
        optional_fields = schema.get("optional", [])
        missing_optional = [
            field for field in optional_fields
            if field not in entities
        ]
        
        # Parse ambiguities
        ambiguities = self._parse_ambiguities(llm_data.get("ambiguities", []))
        
        # Calculate confidence
        llm_confidence = llm_data.get("confidence", 0.5)
        entity_completeness = len(entities) / max(len(required_fields) + len(optional_fields), 1)
        context_consistency = self._calculate_context_consistency(intent, context)
        
        confidence = self._calculate_overall_confidence(
            llm_confidence,
            entity_completeness,
            context_consistency,
            missing_required
        )
        
        confidence_level = get_confidence_level(confidence)
        
        # Build result
        processing_time = (datetime.now() - start_time).total_seconds()
        
        extraction = IntentExtraction(
            intent=intent,
            confidence=confidence,
            confidence_level=confidence_level,
            entities=entities,
            missing_required=missing_required,
            missing_optional=missing_optional,
            ambiguities=ambiguities,
            raw_message=message,
            language=language,
            processing_time=processing_time,
            llm_raw_response=llm_response
        )
        
        return extraction
    
    def _detect_language(self, message: str) -> str:
        """Detect message language (ar or en)"""
        # Check for Arabic characters
        arabic_chars = len(re.findall(r'[\u0600-\u06FF]', message))
        total_chars = len(re.findall(r'[a-zA-Z\u0600-\u06FF]', message))
        
        if total_chars == 0:
            return "ar"  # Default to Arabic
        
        arabic_ratio = arabic_chars / total_chars
        return "ar" if arabic_ratio > 0.3 else "en"
    
    def _preprocess_message(self, message: str, language: str) -> str:
        """Clean and normalize message"""
        # Remove extra whitespace
        cleaned = re.sub(r'\s+', ' ', message.strip())
        
        # If Arabic, normalize dialect
        if language == "ar":
            cleaned = self._normalize_saudi_dialect(cleaned)
        
        return cleaned
    
    def _normalize_saudi_dialect(self, text: str) -> str:
        """Normalize Saudi dialect to MSA for better understanding"""
        corrections = {
            r'\bمو\b': 'لا',
            r'\bوين\b': 'أين',
            r'\bشلون\b': 'كيف',
            r'\bشنو\b': 'ماذا',
            r'\bيالله\b': 'هيا',
            r'\bإيش\b': 'ما',
            r'\bليش\b': 'لماذا',
        }
        
        normalized = text
        for pattern, replacement in corrections.items():
            normalized = re.sub(pattern, replacement, normalized, flags=re.IGNORECASE)
        
        return normalized
    
    def _build_extraction_prompt(
        self,
        message: str,
        context: Optional[ConversationContext],
        language: str
    ) -> str:
        """Build LLM prompt for intent extraction"""
        
        # Context information
        user_role = context.user_role if context else "citizen"
        recent_intents_str = ", ".join([i.value for i in context.recent_intents[-3:]]) if context and context.recent_intents else "none"
        partial_data_str = json.dumps(context.partial_data, ensure_ascii=False) if context and context.partial_data else "{}"
        history_str = json.dumps(context.get_recent_context(2), ensure_ascii=False) if context else "[]"
        
        prompt = f"""You are an intent classifier for a Saudi municipality digital assistant (البلدية الرقمية).

**User Message:** "{message}"
**Language:** {language}
**User Role:** {user_role}
**Recent Intents:** {recent_intents_str}
**Partial Data:** {partial_data_str}
**Conversation History:** {history_str}

**Task:** Extract intent and entities from the user message.

**Available Intents:**
1. maintenance_request - Report infrastructure issue (lighting, sewage, cleaning, roads, parks)
2. track_request - Check status of existing request
3. finance_inquiry - Ask about budget, approvals, expenses
4. finance_approval - Approve/reject finance request
5. correspondence_create - Draft official letter
6. correspondence_review - Review/approve correspondence
7. inventory_request - Request materials from warehouse
8. inventory_check - Check stock levels
9. approval_list - Show pending approvals
10. approval_action - Approve/reject specific item
11. task_list - Show my tasks
12. task_update - Update task status
13. report_generate - Generate report
14. report_view - View existing report
15. greeting - Just saying hello
16. thanks - Expressing gratitude
17. complaint - Complaint about service
18. general_inquiry - General question about procedures/services
19. help - User asking for help
20. cancel - Cancel current operation
21. unclear - Cannot determine intent

**Entity Extraction Guidelines:**

For maintenance_request:
- category: lighting, sewage, cleaning, roads, parks, other
- location: Street name, neighborhood
- exact_address: Specific landmark or GPS
- urgency: high, medium, low (infer from context)
- description: Problem details

For track_request:
- reference_number: Extract #MNT-XXXX or similar
- recent_request: If no ref number, indicate "recent" to search user's history

For finance_inquiry:
- budget_code: Budget code mentioned
- fiscal_year: Year mentioned
- query_type: balance, expenses, comparison, forecast

For inventory_request:
- items: List of materials requested
- quantity: Amounts with units
- project_name: Project or reason mentioned
- urgency: high, medium, low

For approval_action:
- action: approve, reject, request_changes
- target: What to act on (use context if just saying "أوافق")
- comment: Any conditions or notes

For task_update:
- task_id: Task reference number
- status: started, in_progress, completed, blocked
- completion_notes: What was done
- time_spent: Duration mentioned
- materials_used: Materials consumed

**Arabic Keyword Patterns:**
- Maintenance: إنارة، صرف، نظافة، طريق، شارع، حديقة، معطل، مشكلة، عطل
- Track: وين وصل، البلاغ، المعاملة، رقم، الطلب، الحالة
- Approval: أوافق، موافقة، أرفض، معلق، اعتماد
- Inventory: مواد، أدوات، مستودع، محتاج، طلب
- Thanks: شكراً، يعطيك العافية، ممتاز
- Greeting: مرحبا، السلام عليكم، هلا، أهلين

**Return JSON ONLY:**
{{
  "intent": "maintenance_request",
  "confidence": 0.92,
  "entities": {{
    "category": "lighting",
    "location": "King Fahd Street",
    "urgency": "high",
    "description": "All lights are out"
  }},
  "missing_required": ["exact_address"],
  "ambiguities": []
}}

**Important:**
- confidence: Must be between 0.0 and 1.0
- If intent unclear or message too vague: use "unclear" intent, confidence < 0.4
- If greeting/thanks with no request: use appropriate intent
- Use conversation history and partial_data to fill gaps
- missing_required: List required fields not extracted (based on intent schema)
- ambiguities: List entities with multiple interpretations - format: [{{"entity_type": "category", "possible_values": ["lighting", "sewage"], "context": "user said 'مشكلة', unclear type"}}]

Now extract intent and entities from the user message.
"""
        
        return prompt
    
    def _parse_llm_response(self, response: str) -> Dict:
        """Parse LLM JSON response"""
        try:
            # Extract JSON from response (in case LLM adds extra text)
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
                return json.loads(json_str)
            else:
                return json.loads(response)
        except json.JSONDecodeError as e:
            print(f"❌ Failed to parse LLM JSON: {e}")
            print(f"Response was: {response[:200]}")
            return {
                "intent": "unclear",
                "confidence": 0.3,
                "entities": {},
                "missing_required": [],
                "ambiguities": []
            }
    
    def _fallback_extraction(
        self,
        message: str,
        context: Optional[ConversationContext]
    ) -> Dict:
        """Rule-based fallback when LLM fails"""
        message_lower = message.lower()
        
        # Greeting detection
        if any(word in message_lower for word in ['مرحبا', 'هلا', 'السلام', 'hello', 'hi']):
            return {
                "intent": "greeting",
                "confidence": 0.9,
                "entities": {},
                "missing_required": [],
                "ambiguities": []
            }
        
        # Thanks detection
        if any(word in message_lower for word in ['شكر', 'يعطيك', 'ممتاز', 'تمام', 'thanks', 'thank']):
            return {
                "intent": "thanks",
                "confidence": 0.85,
                "entities": {},
                "missing_required": [],
                "ambiguities": []
            }
        
        # Maintenance keywords
        maintenance_keywords = ['إنارة', 'صرف', 'نظافة', 'طريق', 'شارع', 'معطل', 'مشكلة', 'عطل']
        if any(kw in message for kw in maintenance_keywords):
            return {
                "intent": "maintenance_request",
                "confidence": 0.6,
                "entities": {},
                "missing_required": ["category", "location"],
                "ambiguities": []
            }
        
        # Track request keywords
        track_keywords = ['وين وصل', 'البلاغ', 'المعاملة', 'الطلب', 'track', 'status']
        if any(kw in message_lower for kw in track_keywords):
            return {
                "intent": "track_request",
                "confidence": 0.7,
                "entities": {},
                "missing_required": [],
                "ambiguities": []
            }
        
        # Default: unclear
        return {
            "intent": "unclear",
            "confidence": 0.2,
            "entities": {},
            "missing_required": [],
            "ambiguities": []
        }
    
    def _parse_entities(self, entities_dict: Dict) -> Dict[str, Entity]:
        """Convert entity dict to Entity objects"""
        entities = {}
        for entity_type, entity_value in entities_dict.items():
            entities[entity_type] = Entity(
                type=entity_type,
                value=entity_value,
                confidence=0.8,  # Default confidence
                raw_text=str(entity_value),
                alternatives=[]
            )
        return entities
    
    def _parse_ambiguities(self, ambiguities_list: List[Dict]) -> List[Ambiguity]:
        """Convert ambiguities to Ambiguity objects"""
        ambiguities = []
        for amb_dict in ambiguities_list:
            clarification = self._generate_clarification_question(amb_dict)
            ambiguities.append(Ambiguity(
                entity_type=amb_dict.get("entity_type", "unknown"),
                possible_values=amb_dict.get("possible_values", []),
                context=amb_dict.get("context", ""),
                clarification_question=clarification
            ))
        return ambiguities
    
    def _generate_clarification_question(self, ambiguity: Dict) -> str:
        """Generate clarification question for ambiguity"""
        entity_type = ambiguity.get("entity_type")
        possible_values = ambiguity.get("possible_values", [])
        
        if entity_type == "category":
            return f"""نوع المشكلة:
1️⃣ {possible_values[0] if len(possible_values) > 0 else 'إنارة'}
2️⃣ {possible_values[1] if len(possible_values) > 1 else 'صرف صحي'}
3️⃣ {possible_values[2] if len(possible_values) > 2 else 'نظافة'}

اختر رقم أو اكتب نوع المشكلة"""
        
        elif entity_type == "location":
            return "ما هو الموقع بالتحديد؟ يمكنك إرسال موقع من الخريطة 📍 أو وصف المكان"
        
        elif entity_type == "urgency":
            return "ما مدى أهمية/استعجال المشكلة؟\n1️⃣ عالية (طارئة)\n2️⃣ متوسطة\n3️⃣ عادية"
        
        else:
            return f"ممكن توضيح {entity_type} بالتحديد؟"
    
    def _calculate_context_consistency(
        self,
        intent: IntentType,
        context: Optional[ConversationContext]
    ) -> float:
        """Check if intent fits conversation context"""
        if not context:
            return 0.5  # Neutral when no context
        
        # If continuing same intent, high consistency
        if context.current_intent == intent:
            return 1.0
        
        # If recently used this intent, moderate consistency
        if intent in context.recent_intents[-3:]:
            return 0.7
        
        # Role-based consistency
        role_intent_fit = {
            "citizen": [IntentType.MAINTENANCE_REQUEST, IntentType.TRACK_REQUEST, IntentType.GENERAL_INQUIRY],
            "technician": [IntentType.TASK_LIST, IntentType.TASK_UPDATE, IntentType.INVENTORY_REQUEST],
            "manager": [IntentType.APPROVAL_LIST, IntentType.APPROVAL_ACTION, IntentType.REPORT_VIEW],
            "finance": [IntentType.FINANCE_INQUIRY, IntentType.FINANCE_APPROVAL, IntentType.REPORT_GENERATE]
        }
        
        expected_intents = role_intent_fit.get(context.user_role, [])
        if intent in expected_intents:
            return 0.6
        
        return 0.4  # Lower consistency for unexpected intent
    
    def _calculate_overall_confidence(
        self,
        llm_confidence: float,
        entity_completeness: float,
        context_consistency: float,
        missing_required: List[str]
    ) -> float:
        """Calculate overall confidence score"""
        
        # Weighted average
        confidence = (
            llm_confidence * 0.5 +
            entity_completeness * 0.3 +
            context_consistency * 0.2
        )
        
        # Penalties
        if len(missing_required) > 0:
            # Penalty proportional to missing fields
            penalty = min(0.3, len(missing_required) * 0.1)
            confidence *= (1.0 - penalty)
        
        if entity_completeness < 0.5:
            # Missing >50% of data
            confidence *= 0.8
        
        if context_consistency < 0.3:
            # Doesn't fit context well
            confidence *= 0.7
        
        # Clamp to [0, 1]
        return max(0.0, min(1.0, confidence))


# ============================================================================
# CLARIFICATION GENERATOR
# ============================================================================

class ClarificationGenerator:
    """Generates clarification questions based on extraction results"""
    
    def __init__(self, language: str = "ar"):
        self.language = language
    
    def generate_clarification(
        self,
        extraction: IntentExtraction,
        context: Optional[ConversationContext] = None
    ) -> str:
        """
        Generate clarification question based on what's missing or ambiguous
        
        Strategy:
        1. If ambiguities exist, clarify those first
        2. If missing required fields, ask for them
        3. If low confidence, confirm understanding
        """
        
        # Handle ambiguities first
        if extraction.ambiguities:
            return extraction.ambiguities[0].clarification_question
        
        # Handle missing required fields
        if extraction.missing_required:
            return self._ask_for_missing_field(
                extraction.intent,
                extraction.missing_required[0],
                extraction.entities,
                context
            )
        
        # Handle low/medium confidence - confirm understanding
        if extraction.confidence < 0.85:
            return self._confirm_understanding(extraction, context)
        
        # Should not reach here if extraction.needs_clarification() was true
        return self._fallback_clarification()
    
    def _ask_for_missing_field(
        self,
        intent: IntentType,
        field: str,
        existing_entities: Dict[str, Entity],
        context: Optional[ConversationContext]
    ) -> str:
        """Ask for specific missing field"""
        
        if self.language == "ar":
            questions = {
                "category": """ما نوع المشكلة بالتحديد؟
1️⃣ إنارة الشوارع
2️⃣ الصرف الصحي
3️⃣ النظافة / جمع النفايات
4️⃣ الطرق / الأسفلت
5️⃣ الحدائق
6️⃣ أخرى

اختر رقم أو اكتب نوع المشكلة""",
                
                "location": "ما هو الموقع بالضبط؟ يمكنك إرسال موقعك من الخريطة 📍 أو كتابة اسم الشارع",
                
                "exact_address": "ممتاز! ممكن تحدد الموقع أكثر؟ (مثلاً: بجانب محطة الوقود، أمام المسجد...)",
                
                "description": "تمام! صف المشكلة بالتفصيل - كل التفاصيل تساعدنا 📝",
                
                "items": "ما هي المواد التي تحتاجها؟\nمثال: أسمنت، حديد تسليح، أنابيب...",
                
                "quantity": f"كم الكمية المطلوبة من {existing_entities.get('items', Entity('items', 'المواد', 0.5, '')).value}؟",
                
                "action": """ما القرار؟
✅ أوافق
❌ أرفض
🔄 طلب تعديلات""",
                
                "task_id": "أي مهمة تقصد؟ اكتب رقم المهمة أو وصفها",
                
                "status": """ما الحالة الجديدة؟
🚀 بدأت
⚙️ قيد العمل
✅ اكتملت
⏸️ متوقفة""",
            }
            
            return questions.get(field, f"ممكن توضح {field} بالتحديد؟")
        
        else:  # English
            questions = {
                "category": "What type of issue is it?\n1️⃣ Street Lighting\n2️⃣ Sewage\n3️⃣ Cleaning\n4️⃣ Roads\n5️⃣ Parks\n6️⃣ Other",
                "location": "What is the exact location? You can send your location 📍 or type the street name",
                "description": "Please describe the issue in detail",
                "items": "What materials do you need?",
                "quantity": f"What quantity of {existing_entities.get('items', Entity('items', 'materials', 0.5, '')).value}?",
            }
            
            return questions.get(field, f"Please specify {field}")
    
    def _confirm_understanding(
        self,
        extraction: IntentExtraction,
        context: Optional[ConversationContext]
    ) -> str:
        """Confirm understanding when confidence is medium"""
        
        if self.language == "ar":
            # Build summary of understood entities
            summary_parts = []
            for entity_name, entity in extraction.entities.items():
                summary_parts.append(f"• {entity_name}: {entity.value}")
            
            summary = "\n".join(summary_parts) if summary_parts else "طلبك"
            
            return f"""دعني أتأكد أنني فهمت صح:

{summary}

هل هذا صحيح؟
✅ نعم
❌ لا، دعني أوضح"""
        
        else:  # English
            summary_parts = []
            for entity_name, entity in extraction.entities.items():
                summary_parts.append(f"• {entity_name}: {entity.value}")
            
            summary = "\n".join(summary_parts) if summary_parts else "your request"
            
            return f"""Let me confirm I understood correctly:

{summary}

Is this correct?
✅ Yes
❌ No, let me clarify"""
    
    def _fallback_clarification(self) -> str:
        """Fallback clarification when unsure what to ask"""
        if self.language == "ar":
            return "ممكن توضح أكثر؟ 🙏"
        else:
            return "Can you clarify? 🙏"


# ============================================================================
# EXAMPLE USAGE
# ============================================================================

async def test_intent_extraction():
    """Test the intent extraction engine"""
    
    print("=" * 70)
    print("  CONVERSATIONAL INTENT ENGINE - TEST")
    print("=" * 70)
    print()
    
    engine = ConversationalIntentEngine()
    clarifier = ClarificationGenerator(language="ar")
    
    # Test cases
    test_messages = [
        "إنارة شارع الملك فهد معطلة",
        "وين وصل بلاغي؟",
        "محتاج مواد للمشروع",
        "أوافق",
        "شكراً",
        "في مشكلة بالحي",
    ]
    
    for i, message in enumerate(test_messages, 1):
        print(f"\n🧪 Test Case {i}: \"{message}\"")
        print("-" * 70)
        
        # Extract intent
        extraction = await engine.extract_intent(message, context=None)
        
        print(f"Intent: {extraction.intent.value}")
        print(f"Confidence: {extraction.confidence:.2f} ({extraction.confidence_level.value})")
        print(f"Entities: {list(extraction.entities.keys())}")
        print(f"Missing Required: {extraction.missing_required}")
        print(f"Actionable: {extraction.is_actionable()}")
        print(f"Needs Clarification: {extraction.needs_clarification()}")
        
        if extraction.needs_clarification():
            clarification = clarifier.generate_clarification(extraction)
            print(f"\n💬 Clarification Question:")
            print(f"{clarification}")
        
        print(f"\nProcessing Time: {extraction.processing_time:.3f}s")
    
    print("\n" + "=" * 70)
    print("  TEST COMPLETE")
    print("=" * 70)


if __name__ == "__main__":
    # Run test
    asyncio.run(test_intent_extraction())
