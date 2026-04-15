"""
=============================================================================
Conversational Intelligence Core - Digital Brain
=============================================================================
Description: Natural language processing engine for citizen and government
             interaction through chat and voice interfaces. Handles intent
             classification, clarification, and routing to appropriate systems.
Author: Digital Employees System
Created: March 5, 2026
=============================================================================
"""

import asyncio
import re
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any, Tuple
from enum import Enum
from dataclasses import dataclass, asdict
import logging
import json
import uuid

logger = logging.getLogger(__name__)

# =============================================================================
# ENUMS
# =============================================================================

class RequestIntent(Enum):
    """Classification of user request types"""
    INQUIRY = "inquiry"  # General questions
    CITIZEN_REPORT = "citizen_report"  # Report infrastructure issues
    SERVICE_REQUEST = "service_request"  # Request government services
    ANALYSIS_QUERY = "analysis_query"  # Request data analysis/reports
    COMPLAINT = "complaint"  # Formal complaint
    FEEDBACK = "feedback"  # Feedback on services
    EMERGENCY = "emergency"  # Emergency situations
    UNKNOWN = "unknown"  # Unable to classify

class ConversationChannel(Enum):
    """Communication channels"""
    TELEGRAM = "telegram"
    WHATSAPP = "whatsapp"
    WEB = "web"
    MOBILE = "mobile"
    VOICE = "voice"
    SMS = "sms"

class ConversationState(Enum):
    """Current state of conversation"""
    GREETING = "greeting"
    LISTENING = "listening"
    CLARIFYING = "clarifying"
    CONFIRMING = "confirming"
    EXECUTING = "executing"
    COMPLETED = "completed"
    ESCALATED = "escalated"

class ReportStatus(Enum):
    """Status of citizen reports"""
    SUBMITTED = "submitted"
    CLARIFICATION_NEEDED = "clarification_needed"
    CONFIRMED = "confirmed"
    OPERATION_CREATED = "operation_created"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    REJECTED = "rejected"

class Language(Enum):
    """Supported languages"""
    ARABIC = "ar"
    ENGLISH = "en"

# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class ConversationSession:
    """Represents an ongoing conversation session"""
    session_id: str
    user_id: str
    channel: ConversationChannel
    language: Language
    state: ConversationState
    context: Dict[str, Any]
    started_at: datetime
    last_activity: datetime
    message_count: int = 0

@dataclass
class InterpretationResult:
    """Result of natural language interpretation"""
    intent: RequestIntent
    confidence: float  # 0.0 to 1.0
    clarification_needed: bool
    extracted_entities: Dict[str, Any]
    suggested_actions: List[Dict[str, Any]]
    clarification_questions: List[str]
    response_template: str
    language: Language

@dataclass
class CitizenReport:
    """Citizen-submitted infrastructure report"""
    report_id: str
    citizen_id: str
    session_id: str
    report_type: str  # pothole, water_leak, broken_light, etc.
    location: Optional[str]
    location_coordinates: Optional[Tuple[float, float]]
    description: str
    urgency: str  # LOW, MEDIUM, HIGH, CRITICAL
    status: ReportStatus
    operation_id: Optional[str]
    photo_urls: List[str]
    created_at: datetime
    confirmed_at: Optional[datetime]

@dataclass
class ConversationMemory:
    """Learned conversation patterns"""
    memory_id: str
    question_pattern: str
    intent: RequestIntent
    answer_template: str
    frequency: int
    confidence: float
    language: Language
    last_used: datetime
    created_at: datetime

# =============================================================================
# NATURAL LANGUAGE PATTERNS
# =============================================================================

# Arabic patterns for intent recognition
ARABIC_PATTERNS = {
    RequestIntent.CITIZEN_REPORT: [
        r'حفرة|حفر|فجوة',  # Pothole
        r'تسرب|تسريب|ماء متسرب',  # Water leak
        r'عطل|عطلان|مكسور|خربان',  # Broken/damaged
        r'انارة|اضاءة|نور|عمود',  # Lighting
        r'زبالة|قمامة|نفايات',  # Garbage
        r'صرف|مجاري|صحي',  # Sewage
        r'شارع|طريق|رصيف',  # Road/street/sidewalk
        r'ابلغ|بلاغ|شكوى|مشكلة',  # Report/complaint/problem
    ],
    RequestIntent.INQUIRY: [
        r'كم|متى|اين|ما هو|ماذا|هل',  # Question words
        r'معلومات|استفسار|سؤال',  # Information/inquiry
        r'اريد ان اعرف|اود معرفة',  # Want to know
        r'كيف|طريقة',  # How/method
    ],
    RequestIntent.SERVICE_REQUEST: [
        r'خدمة|طلب خدمة',  # Service request
        r'تصريح|رخصة|موافقة',  # Permit/license
        r'شهادة|وثيقة',  # Certificate/document
        r'تسجيل|تقديم',  # Registration/submission
        r'اريد|احتاج|ارغب',  # Want/need
    ],
    RequestIntent.EMERGENCY: [
        r'طوارئ|عاجل|سريع',  # Emergency/urgent
        r'خطر|خطير|حريق',  # Danger/fire
        r'حادث|اصابة',  # Accident/injury
        r'انقطاع كامل',  # Complete outage
    ],
    RequestIntent.COMPLAINT: [
        r'شكوى رسمية|تظلم',  # Formal complaint
        r'غير راض|استياء',  # Dissatisfied
        r'سيء|سيئة|سوء',  # Bad/poor
    ],
}

# English patterns for intent recognition
ENGLISH_PATTERNS = {
    RequestIntent.CITIZEN_REPORT: [
        r'pothole|hole in road|road damage',
        r'water leak|leaking|burst pipe',
        r'broken|damaged|not working',
        r'street ?light|lamp|lighting',
        r'garbage|trash|waste',
        r'sewage|sewer|drainage',
        r'report|problem|issue',
    ],
    RequestIntent.INQUIRY: [
        r'how|what|when|where|why|which',
        r'information|question|query',
        r'want to know|need to know',
        r'tell me|show me',
    ],
    RequestIntent.SERVICE_REQUEST: [
        r'service|request service',
        r'permit|license|approval',
        r'certificate|document',
        r'register|apply|submit',
        r'i need|i want|i would like',
    ],
    RequestIntent.EMERGENCY: [
        r'emergency|urgent|immediate',
        r'danger|fire|hazard',
        r'accident|injury',
        r'complete outage|total failure',
    ],
    RequestIntent.COMPLAINT: [
        r'complaint|dissatisfied',
        r'poor service|bad quality',
        r'frustrated|unhappy',
    ],
}

# Report type keywords
REPORT_TYPE_KEYWORDS = {
    'ar': {
        'pothole': ['حفرة', 'حفر', 'فجوة', 'طريق مكسور'],
        'water_leak': ['تسرب ماء', 'تسريب', 'ماء متسرب', 'انفجار انبوب'],
        'street_light': ['انارة', 'اضاءة', 'نور', 'عمود انارة', 'كشاف'],
        'sewage': ['صرف', 'مجاري', 'صحي', 'طفح'],
        'garbage': ['زبالة', 'قمامة', 'نفايات'],
        'road_damage': ['شارع', 'طريق مكسور', 'اسفلت'],
        'broken_equipment': ['عطل', 'عطلان', 'مكسور', 'خربان'],
    },
    'en': {
        'pothole': ['pothole', 'hole in road', 'road hole', 'pavement damage'],
        'water_leak': ['water leak', 'leaking pipe', 'burst pipe', 'water main'],
        'street_light': ['street light', 'lamp', 'lighting', 'broken light'],
        'sewage': ['sewage', 'sewer', 'drainage', 'overflow'],
        'garbage': ['garbage', 'trash', 'waste', 'rubbish'],
        'road_damage': ['road damage', 'damaged road', 'broken pavement'],
        'broken_equipment': ['broken', 'damaged', 'not working', 'malfunctioning'],
    }
}

# Location keywords
LOCATION_KEYWORDS = {
    'ar': ['في', 'عند', 'بجانب', 'امام', 'خلف', 'قرب', 'بالقرب من'],
    'en': ['at', 'near', 'next to', 'in front of', 'behind', 'close to', 'by']
}

# =============================================================================
# LANGUAGE DETECTION
# =============================================================================

def detect_language(text: str) -> Language:
    """
    Detect language of input text (Arabic or English)
    
    Args:
        text: Input text
        
    Returns:
        Detected language
    """
    # Check for Arabic characters
    arabic_chars = re.findall(r'[\u0600-\u06FF]', text)
    english_chars = re.findall(r'[a-zA-Z]', text)
    
    if len(arabic_chars) > len(english_chars):
        return Language.ARABIC
    else:
        return Language.ENGLISH

# =============================================================================
# INTENT CLASSIFICATION
# =============================================================================

def classify_intent(text: str, language: Language) -> Tuple[RequestIntent, float]:
    """
    Classify user intent from natural language text
    
    Args:
        text: User message
        language: Detected language
        
    Returns:
        Tuple of (intent, confidence_score)
    """
    text_lower = text.lower()
    
    # Select pattern set based on language
    patterns = ARABIC_PATTERNS if language == Language.ARABIC else ENGLISH_PATTERNS
    
    # Score each intent
    intent_scores = {}
    
    for intent, pattern_list in patterns.items():
        score = 0
        matches = 0
        
        for pattern in pattern_list:
            if re.search(pattern, text_lower, re.IGNORECASE):
                matches += 1
                score += 1
        
        if matches > 0:
            intent_scores[intent] = score
    
    # Get highest scoring intent
    if intent_scores:
        best_intent = max(intent_scores, key=intent_scores.get)
        max_score = intent_scores[best_intent]
        
        # Calculate confidence (normalize by number of patterns)
        confidence = min(1.0, max_score / 3.0)  # 3 matches = 100% confidence
        
        return best_intent, confidence
    else:
        return RequestIntent.UNKNOWN, 0.0

# =============================================================================
# ENTITY EXTRACTION
# =============================================================================

def extract_report_type(text: str, language: Language) -> Optional[str]:
    """
    Extract report type from citizen message
    
    Args:
        text: User message
        language: Detected language
        
    Returns:
        Report type or None
    """
    text_lower = text.lower()
    lang_code = 'ar' if language == Language.ARABIC else 'en'
    
    keywords = REPORT_TYPE_KEYWORDS.get(lang_code, {})
    
    for report_type, keyword_list in keywords.items():
        for keyword in keyword_list:
            if keyword in text_lower:
                return report_type
    
    return None

def extract_location(text: str, language: Language) -> Optional[str]:
    """
    Extract location information from text
    
    Args:
        text: User message
        language: Detected language
        
    Returns:
        Extracted location or None
    """
    lang_code = 'ar' if language == Language.ARABIC else 'en'
    location_indicators = LOCATION_KEYWORDS.get(lang_code, [])
    
    # Look for location patterns
    for indicator in location_indicators:
        pattern = rf'{indicator}\s+(.{{5,50}}?)(?:\.|،|,|$)'
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).strip()
    
    # Fallback: look for common location names (Saudi cities/areas)
    cities = ['الرياض', 'جدة', 'مكة', 'المدينة', 'الدمام', 'الخبر', 
              'riyadh', 'jeddah', 'makkah', 'madinah', 'dammam', 'khobar']
    
    for city in cities:
        if city in text.lower():
            # Extract surrounding context
            idx = text.lower().find(city)
            start = max(0, idx - 20)
            end = min(len(text), idx + len(city) + 20)
            return text[start:end].strip()
    
    return None

def extract_urgency(text: str, language: Language) -> str:
    """
    Determine urgency level from text
    
    Args:
        text: User message
        language: Detected language
        
    Returns:
        Urgency level: CRITICAL, HIGH, MEDIUM, LOW
    """
    text_lower = text.lower()
    
    # Critical urgency keywords
    critical_keywords = {
        'ar': ['طوارئ', 'عاجل جدا', 'خطر', 'حريق', 'انفجار', 'حادث', 'اصابة'],
        'en': ['emergency', 'critical', 'urgent', 'danger', 'fire', 'explosion', 'accident', 'injury']
    }
    
    # High urgency keywords
    high_keywords = {
        'ar': ['عاجل', 'سريع', 'مهم', 'كبير', 'انقطاع كامل'],
        'en': ['urgent', 'important', 'major', 'serious', 'complete outage']
    }
    
    # Medium urgency keywords
    medium_keywords = {
        'ar': ['متوسط', 'يحتاج اصلاح'],
        'en': ['moderate', 'needs repair', 'should fix']
    }
    
    lang_code = 'ar' if language == Language.ARABIC else 'en'
    
    # Check for critical
    for keyword in critical_keywords.get(lang_code, []):
        if keyword in text_lower:
            return 'CRITICAL'
    
    # Check for high
    for keyword in high_keywords.get(lang_code, []):
        if keyword in text_lower:
            return 'HIGH'
    
    # Check for medium
    for keyword in medium_keywords.get(lang_code, []):
        if keyword in text_lower:
            return 'MEDIUM'
    
    # Default
    return 'MEDIUM'

# =============================================================================
# CLARIFICATION GENERATION
# =============================================================================

def generate_clarification_questions(
    intent: RequestIntent,
    confidence: float,
    entities: Dict[str, Any],
    language: Language
) -> List[str]:
    """
    Generate clarification questions based on missing information
    
    Args:
        intent: Classified intent
        confidence: Confidence score
        entities: Extracted entities
        language: User language
        
    Returns:
        List of clarification questions
    """
    questions = []
    
    # Templates
    templates = {
        'ar': {
            'confirm_intent': 'هل تقصد {action}؟',
            'missing_location': 'أين يقع هذا بالضبط؟ يرجى تحديد الموقع.',
            'missing_details': 'هل يمكنك تقديم المزيد من التفاصيل؟',
            'confirm_report': 'هل تريد الإبلاغ عن {report_type} في {location}؟',
            'urgency': 'ما مدى إلحاح هذه المشكلة؟ (عادي، مهم، عاجل، طوارئ)',
        },
        'en': {
            'confirm_intent': 'Do you mean to {action}?',
            'missing_location': 'Where exactly is this located? Please specify the location.',
            'missing_details': 'Can you provide more details?',
            'confirm_report': 'Do you want to report {report_type} at {location}?',
            'urgency': 'How urgent is this issue? (normal, important, urgent, emergency)',
        }
    }
    
    lang_code = 'ar' if language == Language.ARABIC else 'en'
    t = templates[lang_code]
    
    # Low confidence - confirm intent
    if confidence < 0.6:
        action_names = {
            'ar': {
                RequestIntent.CITIZEN_REPORT: 'الإبلاغ عن مشكلة',
                RequestIntent.INQUIRY: 'الاستفسار عن معلومات',
                RequestIntent.SERVICE_REQUEST: 'طلب خدمة',
                RequestIntent.ANALYSIS_QUERY: 'طلب تقرير أو تحليل',
            },
            'en': {
                RequestIntent.CITIZEN_REPORT: 'report an issue',
                RequestIntent.INQUIRY: 'inquire about information',
                RequestIntent.SERVICE_REQUEST: 'request a service',
                RequestIntent.ANALYSIS_QUERY: 'request a report or analysis',
            }
        }
        
        action = action_names[lang_code].get(intent, 'تقديم طلب' if lang_code == 'ar' else 'submit a request')
        questions.append(t['confirm_intent'].format(action=action))
    
    # Citizen report - check for missing info
    if intent == RequestIntent.CITIZEN_REPORT:
        if not entities.get('report_type'):
            questions.append(t['missing_details'])
        
        if not entities.get('location'):
            questions.append(t['missing_location'])
        
        # If we have report type and location, confirm
        if entities.get('report_type') and entities.get('location') and confidence >= 0.6:
            report_type_names = {
                'ar': {
                    'pothole': 'حفرة في الطريق',
                    'water_leak': 'تسرب ماء',
                    'street_light': 'عطل في الإنارة',
                    'sewage': 'مشكلة في الصرف الصحي',
                    'garbage': 'مشكلة في النظافة',
                },
                'en': {
                    'pothole': 'a pothole',
                    'water_leak': 'a water leak',
                    'street_light': 'a broken street light',
                    'sewage': 'a sewage issue',
                    'garbage': 'a garbage issue',
                }
            }
            
            report_type = report_type_names[lang_code].get(entities['report_type'], entities['report_type'])
            location = entities['location']
            
            questions.append(t['confirm_report'].format(report_type=report_type, location=location))
    
    return questions

# =============================================================================
# RESPONSE GENERATION
# =============================================================================

def generate_response_template(
    intent: RequestIntent,
    confidence: float,
    entities: Dict[str, Any],
    language: Language,
    clarification_needed: bool
) -> str:
    """
    Generate response template based on intent and context
    
    Args:
        intent: Classified intent
        confidence: Confidence score
        entities: Extracted entities
        language: User language
        clarification_needed: Whether clarification is needed
        
    Returns:
        Response template
    """
    templates = {
        'ar': {
            'greeting': 'مرحباً! أنا المساعد الرقمي. كيف يمكنني مساعدتك اليوم؟',
            'report_received': 'تم استلام بلاغك. سيتم مراجعته والرد عليك قريباً.',
            'report_confirmed': 'تم تأكيد بلاغك. رقم البلاغ: {report_id}. سنبدأ معالجته فوراً.',
            'inquiry_processing': 'جاري البحث عن المعلومات المطلوبة...',
            'service_request_received': 'تم استلام طلب الخدمة. سيتم التواصل معك خلال 24 ساعة.',
            'unknown': 'عذراً، لم أتمكن من فهم طلبك بشكل كامل. هل يمكنك إعادة صياغته؟',
            'clarification_intro': 'لمساعدتك بشكل أفضل، أحتاج لبعض التوضيحات:',
        },
        'en': {
            'greeting': 'Hello! I am your digital assistant. How can I help you today?',
            'report_received': 'Your report has been received. It will be reviewed shortly.',
            'report_confirmed': 'Your report has been confirmed. Report ID: {report_id}. We will process it immediately.',
            'inquiry_processing': 'Searching for the requested information...',
            'service_request_received': 'Service request received. We will contact you within 24 hours.',
            'unknown': 'Sorry, I could not fully understand your request. Can you rephrase it?',
            'clarification_intro': 'To assist you better, I need some clarifications:',
        }
    }
    
    lang_code = 'ar' if language == Language.ARABIC else 'en'
    t = templates[lang_code]
    
    if clarification_needed:
        return t['clarification_intro']
    
    # Intent-based responses
    if intent == RequestIntent.CITIZEN_REPORT:
        if entities.get('confirmed'):
            return t['report_confirmed']
        else:
            return t['report_received']
    elif intent == RequestIntent.INQUIRY:
        return t['inquiry_processing']
    elif intent == RequestIntent.SERVICE_REQUEST:
        return t['service_request_received']
    elif intent == RequestIntent.UNKNOWN:
        return t['unknown']
    else:
        return t['greeting']

# =============================================================================
# MAIN INTERPRETATION FUNCTION
# =============================================================================

async def interpret_message(
    message: str,
    user_id: str,
    session_id: Optional[str] = None,
    context: Optional[Dict[str, Any]] = None
) -> InterpretationResult:
    """
    Main function to interpret natural language message
    
    Args:
        message: User message text
        user_id: User identifier
        session_id: Session identifier (optional)
        context: Conversation context (optional)
        
    Returns:
        InterpretationResult with intent, confidence, and suggested actions
    """
    # Detect language
    language = detect_language(message)
    
    # Classify intent
    intent, confidence = classify_intent(message, language)
    
    # Extract entities
    entities = {
        'report_type': extract_report_type(message, language) if intent == RequestIntent.CITIZEN_REPORT else None,
        'location': extract_location(message, language),
        'urgency': extract_urgency(message, language) if intent == RequestIntent.CITIZEN_REPORT else None,
    }
    
    # Check if context has confirmation
    if context and context.get('awaiting_confirmation'):
        # User is responding to confirmation request
        confirmation_keywords = {
            'ar': ['نعم', 'اي', 'صح', 'صحيح', 'اؤكد', 'موافق', 'اوك'],
            'en': ['yes', 'yeah', 'yep', 'correct', 'confirm', 'ok', 'sure']
        }
        
        lang_code = 'ar' if language == Language.ARABIC else 'en'
        message_lower = message.lower()
        
        if any(keyword in message_lower for keyword in confirmation_keywords[lang_code]):
            entities['confirmed'] = True
        else:
            entities['confirmed'] = False
    
    # Determine if clarification is needed
    clarification_needed = (
        confidence < 0.6 or  # Low confidence
        (intent == RequestIntent.CITIZEN_REPORT and not entities.get('report_type')) or  # Missing report type
        (intent == RequestIntent.CITIZEN_REPORT and not entities.get('location')) or  # Missing location
        (context and context.get('awaiting_confirmation') and not entities.get('confirmed'))  # Need confirmation
    )
    
    # Generate clarification questions
    clarification_questions = generate_clarification_questions(
        intent, confidence, entities, language
    ) if clarification_needed else []
    
    # Generate suggested actions
    suggested_actions = []
    
    if intent == RequestIntent.CITIZEN_REPORT and entities.get('confirmed'):
        suggested_actions.append({
            'action': 'create_citizen_report',
            'params': {
                'report_type': entities.get('report_type'),
                'location': entities.get('location'),
                'urgency': entities.get('urgency', 'MEDIUM'),
                'description': message
            }
        })
    elif intent == RequestIntent.INQUIRY:
        suggested_actions.append({
            'action': 'search_knowledge_base',
            'params': {
                'query': message,
                'language': language.value
            }
        })
    elif intent == RequestIntent.SERVICE_REQUEST:
        suggested_actions.append({
            'action': 'create_service_request',
            'params': {
                'description': message,
                'user_id': user_id
            }
        })
    
    # Generate response template
    response_template = generate_response_template(
        intent, confidence, entities, language, clarification_needed
    )
    
    return InterpretationResult(
        intent=intent,
        confidence=confidence,
        clarification_needed=clarification_needed,
        extracted_entities=entities,
        suggested_actions=suggested_actions,
        clarification_questions=clarification_questions,
        response_template=response_template,
        language=language
    )

# =============================================================================
# SESSION MANAGEMENT
# =============================================================================

async def create_conversation_session(
    db_pool,
    user_id: str,
    channel: ConversationChannel,
    language: Language = Language.ARABIC
) -> str:
    """
    Create a new conversation session
    
    Args:
        db_pool: Database connection pool
        user_id: User identifier
        channel: Communication channel
        language: User language preference
        
    Returns:
        Session ID
    """
    session_id = str(uuid.uuid4())
    
    async with db_pool.acquire() as conn:
        await conn.execute('''
            INSERT INTO conversation_sessions 
            (session_id, user_id, channel, language, state, context, started_at, last_activity)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
        ''', session_id, user_id, channel.value, language.value, 
             ConversationState.LISTENING.value, json.dumps({}),
             datetime.now(), datetime.now())
    
    logger.info(f"Created conversation session {session_id} for user {user_id}")
    return session_id

async def update_session_activity(db_pool, session_id: str, state: ConversationState):
    """Update session last activity and state"""
    async with db_pool.acquire() as conn:
        await conn.execute('''
            UPDATE conversation_sessions
            SET last_activity = $1, state = $2
            WHERE session_id = $3
        ''', datetime.now(), state.value, session_id)

async def get_session_context(db_pool, session_id: str) -> Dict[str, Any]:
    """Retrieve session context"""
    async with db_pool.acquire() as conn:
        result = await conn.fetchrow('''
            SELECT context FROM conversation_sessions WHERE session_id = $1
        ''', session_id)
        
        if result:
            return json.loads(result['context'])
        return {}

async def update_session_context(db_pool, session_id: str, context: Dict[str, Any]):
    """Update session context"""
    async with db_pool.acquire() as conn:
        await conn.execute('''
            UPDATE conversation_sessions
            SET context = $1, last_activity = $2
            WHERE session_id = $3
        ''', json.dumps(context), datetime.now(), session_id)

# =============================================================================
# CITIZEN REPORT MANAGEMENT
# =============================================================================

async def create_citizen_report(
    db_pool,
    citizen_id: str,
    session_id: str,
    report_type: str,
    description: str,
    location: Optional[str] = None,
    urgency: str = 'MEDIUM',
    photo_urls: Optional[List[str]] = None
) -> str:
    """
    Create a citizen report and optionally create an infrastructure operation
    
    Args:
        db_pool: Database connection pool
        citizen_id: Citizen user ID
        session_id: Conversation session ID
        report_type: Type of report
        description: Report description
        location: Location description
        urgency: Urgency level
        photo_urls: List of photo URLs (optional)
        
    Returns:
        Report ID
    """
    report_id = str(uuid.uuid4())
    
    async with db_pool.acquire() as conn:
        # Insert citizen report
        await conn.execute('''
            INSERT INTO citizen_reports
            (report_id, citizen_id, session_id, report_type, location, description,
             urgency, status, photo_urls, created_at)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
        ''', report_id, citizen_id, session_id, report_type, location, description,
             urgency, ReportStatus.CONFIRMED.value, json.dumps(photo_urls or []),
             datetime.now())
    
    logger.info(f"Created citizen report {report_id} - Type: {report_type}, Urgency: {urgency}")

    # Publish citizen_report_created event for downstream handlers (non-blocking on failure)
    try:
        from case_events import publish_citizen_report_created as _publish_case_event
        await _publish_case_event(report_id, report_type, location or "", urgency, citizen_id)
    except Exception:
        pass  # event publishing must never block report creation

    return report_id

async def link_report_to_operation(db_pool, report_id: str, operation_id: str):
    """Link citizen report to infrastructure operation"""
    async with db_pool.acquire() as conn:
        await conn.execute('''
            UPDATE citizen_reports
            SET operation_id = $1, status = $2
            WHERE report_id = $3
        ''', operation_id, ReportStatus.OPERATION_CREATED.value, report_id)

# =============================================================================
# INTEGRATION WITH OTHER SYSTEMS
# =============================================================================

async def create_operation_from_report(
    db_pool,
    report_id: str
) -> Optional[str]:
    """
    Create an infrastructure operation from a citizen report
    
    Args:
        db_pool: Database connection pool
        report_id: Citizen report ID
        
    Returns:
        Operation ID or None
    """
    # Import here to avoid circular dependency
    from government_operations_engine import (
        create_infrastructure_operation,
        OperationType,
        IncidentType,
        TaskPriority
    )
    
    async with db_pool.acquire() as conn:
        # Get report details
        report = await conn.fetchrow('''
            SELECT * FROM citizen_reports WHERE report_id = $1
        ''', report_id)
        
        if not report:
            return None
        
        # Map urgency to priority
        urgency_to_priority = {
            'CRITICAL': TaskPriority.CRITICAL,
            'HIGH': TaskPriority.HIGH,
            'MEDIUM': TaskPriority.MEDIUM,
            'LOW': TaskPriority.LOW
        }
        
        priority = urgency_to_priority.get(report['urgency'], TaskPriority.MEDIUM)
        
        # Map report type to incident type
        report_type_to_incident = {
            'pothole': IncidentType.DAMAGE,
            'water_leak': IncidentType.FAILURE,
            'street_light': IncidentType.FAILURE,
            'sewage': IncidentType.FAILURE,
            'garbage': IncidentType.QUALITY_ISSUE,
            'road_damage': IncidentType.DAMAGE,
        }
        
        incident_type = report_type_to_incident.get(
            report['report_type'],
            IncidentType.DAMAGE
        )
        
        # Create operation
        operation_id = await create_infrastructure_operation(
            db_pool=db_pool,
            operation_type=OperationType.INCIDENT_RESPONSE,
            asset_id=f"citizen-report-{report_id[:8]}",
            asset_category=report['report_type'],
            region_id=1,  # TODO: Extract from location
            incident_type=incident_type,
            incident_description=f"Citizen Report: {report['description']}",
            severity=priority,
            linked_alert_id=None
        )
        
        # Link report to operation
        await link_report_to_operation(db_pool, report_id, operation_id)
        
        # Bridge to workflow system (create workflow_instance + first step)
        try:
            from case_workflow_bridge import start_citizen_case_workflow
            await start_citizen_case_workflow(
                db_pool, operation_id, report['report_type'],
                report['urgency'], report['description']
            )
        except Exception:
            pass  # workflow bridge must never block operation creation
        
        logger.info(f"Created operation {operation_id} from citizen report {report_id}")
        return operation_id

# =============================================================================
# CONVERSATION MEMORY
# =============================================================================

async def learn_from_conversation(
    db_pool,
    question: str,
    intent: RequestIntent,
    answer: str,
    language: Language,
    confidence: float
):
    """
    Learn from successful conversations to improve future interactions
    
    Args:
        db_pool: Database connection pool
        question: User question pattern
        intent: Classified intent
        answer: Successful answer template
        language: Language
        confidence: Confidence score
    """
    memory_id = str(uuid.uuid4())
    
    async with db_pool.acquire() as conn:
        # Check if similar pattern exists
        existing = await conn.fetchrow('''
            SELECT memory_id, frequency FROM conversation_memory
            WHERE question_pattern = $1 AND intent = $2 AND language = $3
        ''', question, intent.value, language.value)
        
        if existing:
            # Increment frequency
            await conn.execute('''
                UPDATE conversation_memory
                SET frequency = frequency + 1,
                    last_used = $1,
                    confidence = (confidence + $2) / 2
                WHERE memory_id = $3
            ''', datetime.now(), confidence, existing['memory_id'])
        else:
            # Create new memory
            await conn.execute('''
                INSERT INTO conversation_memory
                (memory_id, question_pattern, intent, answer_template, 
                 frequency, confidence, language, created_at, last_used)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            ''', memory_id, question, intent.value, answer, 1, confidence,
                 language.value, datetime.now(), datetime.now())

# =============================================================================
# END OF MODULE
# =============================================================================
