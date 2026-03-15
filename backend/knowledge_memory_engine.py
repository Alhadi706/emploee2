"""
Knowledge Memory and Learning Engine
Created: March 6, 2026
Purpose: Enable the Digital Brain to learn from conversations, incidents, and operational outcomes
"""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
import uuid
import re
import json
from collections import Counter


class KnowledgeMemoryEngine:
    """
    Intelligent learning engine that continuously improves system performance
    by learning from conversations, incidents, and human feedback
    """
    
    def __init__(self, db_pool):
        self.db_pool = db_pool
        self.faq_frequency_threshold = 5  # Minimum occurrences to become FAQ
        self.pattern_confidence_threshold = 0.7  # Minimum confidence for patterns
        self.learning_enabled = True
    
    # ============================================================================
    # CONVERSATION LEARNING
    # ============================================================================
    
    async def learn_from_conversation(
        self,
        conversation_id: str,
        intent: str,
        query: str,
        response: str,
        success: bool = True,
        tenant_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Learn from completed conversation
        
        Process:
        1. Extract query pattern
        2. Store or update knowledge
        3. Update usage statistics
        4. Detect if FAQ candidate
        """
        
        # Extract pattern from query (remove specific details)
        pattern = self._extract_pattern(query)
        
        # Check if knowledge exists for this intent and pattern
        async with self.db_pool.acquire() as conn:
            existing = await conn.fetchrow("""
                SELECT knowledge_id, usage_count, success_count, example_queries
                FROM conversation_knowledge
                WHERE tenant_id = $1 AND intent = $2 AND question_pattern = $3
            """, tenant_id, intent, pattern)
            
            if existing:
                # Update existing knowledge
                knowledge_id = existing["knowledge_id"]
                
                # Add query to examples if not already there
                example_queries = list(existing["example_queries"]) if existing["example_queries"] else []
                if query not in example_queries:
                    example_queries.append(query)
                    example_queries = example_queries[-10:]  # Keep last 10 examples
                
                # Update statistics
                new_usage = existing["usage_count"] + 1
                new_success = existing["success_count"] + (1 if success else 0)
                new_confidence = new_success / new_usage if new_usage > 0 else 0.5
                
                await conn.execute("""
                    UPDATE conversation_knowledge
                    SET 
                        usage_count = $1,
                        success_count = $2,
                        confidence = $3,
                        example_queries = $4,
                        last_used_at = $5,
                        updated_at = $6
                    WHERE knowledge_id = $7
                """, new_usage, new_success, new_confidence, example_queries,
                     datetime.now(), datetime.now(), knowledge_id)
                
                action = "updated"
            else:
                # Create new knowledge entry
                knowledge_id = f"ck_{uuid.uuid4().hex[:12]}"
                
                await conn.execute("""
                    INSERT INTO conversation_knowledge (
                        knowledge_id, tenant_id, intent, question_pattern,
                        example_queries, recommended_response, confidence,
                        usage_count, success_count, last_used_at, created_at
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                """, knowledge_id, tenant_id, intent, pattern,
                     [query], response, 0.5, 1, (1 if success else 0),
                     datetime.now(), datetime.now())
                
                action = "created"
                
                # Record learning event
                await self._record_learning_event(
                    tenant_id=tenant_id,
                    event_type="pattern_learned",
                    entity_type="knowledge",
                    entity_id=knowledge_id,
                    learning_source="conversation",
                    metrics={"intent": intent, "confidence": 0.5},
                    description=f"Learned new pattern for intent: {intent}"
                )
            
            # Check if this should become a FAQ
            frequency = await self._get_query_frequency(tenant_id, intent, pattern)
            if frequency >= self.faq_frequency_threshold:
                await self._maybe_create_faq(tenant_id, intent, query, response, frequency)
        
        return {
            "knowledge_id": knowledge_id,
            "action": action,
            "intent": intent,
            "pattern": pattern,
            "frequency": frequency
        }
    
    async def record_knowledge_usage(
        self,
        knowledge_id: str,
        success: bool,
        escalated: bool = False
    ) -> None:
        """Record usage of knowledge entry and update confidence"""
        
        async with self.db_pool.acquire() as conn:
            await conn.execute("""
                SELECT record_knowledge_usage($1, $2, $3)
            """, knowledge_id, success, escalated)
    
    # ============================================================================
    # INCIDENT PATTERN LEARNING
    # ============================================================================
    
    async def learn_from_incident(
        self,
        tenant_id: str,
        incident_type: str,
        location: Optional[str] = None,
        location_coords: Optional[Tuple[float, float]] = None,
        severity: str = "medium",
        resolution_time: Optional[int] = None,
        timestamp: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Learn patterns from operational incidents
        
        Process:
        1. Identify location type (street, neighborhood, etc.)
        2. Extract time patterns (day, hour, season)
        3. Update or create pattern entry
        4. Update frequency and confidence
        """
        
        if timestamp is None:
            timestamp = datetime.now()
        
        # Classify location type
        location_type = self._classify_location(location) if location else "unknown"
        
        # Extract time patterns
        time_patterns = {
            "day_of_week": timestamp.strftime("%A"),
            "hour": timestamp.hour,
            "season": self._get_season(timestamp.month),
            "is_weekend": timestamp.weekday() >= 5
        }
        
        async with self.db_pool.acquire() as conn:
            # Check if pattern exists
            existing = await conn.fetchrow("""
                SELECT pattern_id, frequency, severity_distribution, 
                       time_patterns, average_resolution_time
                FROM incident_patterns
                WHERE tenant_id = $1 AND incident_type = $2 AND location_type = $3
            """, tenant_id, incident_type, location_type)
            
            if existing:
                # Update existing pattern
                pattern_id = existing["pattern_id"]
                
                # Update frequency
                new_frequency = existing["frequency"] + 1
                
                # Update severity distribution
                severity_dist = json.loads(existing["severity_distribution"]) if existing["severity_distribution"] else {}
                severity_dist[severity] = severity_dist.get(severity, 0) + 1
                
                # Update time patterns (accumulate counts)
                old_time_patterns = json.loads(existing["time_patterns"]) if existing["time_patterns"] else {}
                
                # Count peak hour
                hour_counts = old_time_patterns.get("hour_counts", {})
                hour_counts[str(time_patterns["hour"])] = hour_counts.get(str(time_patterns["hour"]), 0) + 1
                peak_hour = max(hour_counts, key=hour_counts.get)
                
                # Count peak day
                day_counts = old_time_patterns.get("day_counts", {})
                day_counts[time_patterns["day_of_week"]] = day_counts.get(time_patterns["day_of_week"], 0) + 1
                peak_day = max(day_counts, key=day_counts.get)
                
                updated_time_patterns = {
                    "hour_counts": hour_counts,
                    "day_counts": day_counts,
                    "peak_hour": peak_hour,
                    "peak_day_of_week": peak_day,
                    "weekend_percentage": sum(1 for d in day_counts if d in ["Saturday", "Sunday"]) / len(day_counts) * 100 if day_counts else 0
                }
                
                # Update average resolution time
                if resolution_time and existing["average_resolution_time"]:
                    new_avg_resolution = (existing["average_resolution_time"] * existing["frequency"] + resolution_time) / new_frequency
                elif resolution_time:
                    new_avg_resolution = resolution_time
                else:
                    new_avg_resolution = existing["average_resolution_time"]
                
                # Calculate confidence (based on frequency)
                confidence = min(new_frequency / 20.0, 0.95)  # Max confidence at 20 occurrences
                
                # Add location to patterns
                location_patterns = await conn.fetchval("""
                    SELECT location_patterns FROM incident_patterns WHERE pattern_id = $1
                """, pattern_id)
                location_patterns = list(location_patterns) if location_patterns else []
                if location and location not in location_patterns:
                    location_patterns.append(location)
                    location_patterns = location_patterns[-20:]  # Keep last 20 locations
                
                await conn.execute("""
                    UPDATE incident_patterns
                    SET 
                        frequency = $1,
                        severity_distribution = $2,
                        time_patterns = $3,
                        average_resolution_time = $4,
                        confidence = $5,
                        location_patterns = $6,
                        last_seen_at = $7,
                        updated_at = $8
                    WHERE pattern_id = $9
                """, new_frequency, json.dumps(severity_dist), json.dumps(updated_time_patterns),
                     int(new_avg_resolution) if new_avg_resolution else None,
                     confidence, location_patterns, datetime.now(), datetime.now(), pattern_id)
                
                action = "updated"
            else:
                # Create new pattern
                pattern_id = f"ip_{uuid.uuid4().hex[:12]}"
                
                severity_dist = {severity: 1}
                time_patterns_initial = {
                    "hour_counts": {str(time_patterns["hour"]): 1},
                    "day_counts": {time_patterns["day_of_week"]: 1},
                    "peak_hour": str(time_patterns["hour"]),
                    "peak_day_of_week": time_patterns["day_of_week"]
                }
                
                await conn.execute("""
                    INSERT INTO incident_patterns (
                        pattern_id, tenant_id, incident_type, location_type,
                        location_patterns, time_patterns, frequency,
                        severity_distribution, average_resolution_time,
                        confidence, first_seen_at, last_seen_at, created_at
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13)
                """, pattern_id, tenant_id, incident_type, location_type,
                     [location] if location else [],
                     json.dumps(time_patterns_initial), 1,
                     json.dumps(severity_dist),
                     resolution_time, 0.05, timestamp, timestamp, datetime.now())
                
                action = "created"
                
                # Record learning event
                await self._record_learning_event(
                    tenant_id=tenant_id,
                    event_type="pattern_learned",
                    entity_type="incident_pattern",
                    entity_id=pattern_id,
                    learning_source="incident",
                    metrics={"incident_type": incident_type, "confidence": 0.05},
                    description=f"Learned new incident pattern: {incident_type}"
                )
        
        return {
            "pattern_id": pattern_id,
            "action": action,
            "incident_type": incident_type,
            "location_type": location_type,
            "confidence": confidence if existing else 0.05
        }
    
    # ============================================================================
    # FAQ DETECTION
    # ============================================================================
    
    async def detect_faq_candidates(
        self,
        tenant_id: str,
        days_back: int = 30,
        min_frequency: int = 5
    ) -> List[Dict[str, Any]]:
        """Detect frequently asked questions that should become FAQs"""
        
        async with self.db_pool.acquire() as conn:
            candidates = await conn.fetch("""
                SELECT 
                    intent,
                    pattern as question,
                    frequency,
                    example_query
                FROM detect_faq_patterns($1, $2)
            """, tenant_id, min_frequency)
            
            result = []
            for candidate in candidates:
                # Check if already exists as FAQ
                exists = await conn.fetchval("""
                    SELECT COUNT(*) FROM knowledge_faqs
                    WHERE tenant_id = $1 AND intent = $2 AND question = $3
                """, tenant_id, candidate["intent"], candidate["question"])
                
                if not exists:
                    result.append({
                        "intent": candidate["intent"],
                        "question": candidate["question"],
                        "frequency": candidate["frequency"],
                        "example": candidate["example_query"]
                    })
            
            return result
    
    async def create_faq_from_pattern(
        self,
        tenant_id: str,
        intent: str,
        question: str,
        answer: str,
        frequency: int,
        category: Optional[str] = None,
        source: str = "learned"
    ) -> str:
        """Create FAQ entry from detected pattern"""
        
        faq_id = f"faq_{uuid.uuid4().hex[:12]}"
        confidence = min(frequency / 100.0, 0.95)
        
        async with self.db_pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO knowledge_faqs (
                    faq_id, tenant_id, question, answer, intent, category,
                    ask_frequency, confidence, source, is_active, created_at
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
            """, faq_id, tenant_id, question, answer, intent, category,
                 frequency, confidence, source, True, datetime.now())
            
            # Record learning event
            await self._record_learning_event(
                tenant_id=tenant_id,
                event_type="faq_created",
                entity_type="faq",
                entity_id=faq_id,
                learning_source="conversation",
                metrics={"frequency": frequency, "confidence": confidence},
                description=f"Created FAQ for intent: {intent}"
            )
        
        return faq_id
    
    async def update_faq_frequency(
        self,
        faq_id: str,
        increment: int = 1
    ) -> None:
        """Update FAQ ask frequency"""
        
        async with self.db_pool.acquire() as conn:
            await conn.execute("""
                UPDATE knowledge_faqs
                SET 
                    ask_frequency = ask_frequency + $1,
                    confidence = LEAST((ask_frequency + $1)::FLOAT / 100, 0.95),
                    updated_at = $2
                WHERE faq_id = $3
            """, increment, datetime.now(), faq_id)
    
    # ============================================================================
    # RESPONSE IMPROVEMENT
    # ============================================================================
    
    async def record_response_improvement(
        self,
        tenant_id: str,
        conversation_id: str,
        original_query: str,
        intent: str,
        system_response: str,
        human_response: str,
        human_agent_id: str,
        improvement_reason: str = "escalation"
    ) -> str:
        """
        Record human response that improved upon system response
        
        This happens when:
        1. Conversation escalated to human
        2. Human corrects system response
        3. Human provides better quality answer
        """
        
        improvement_id = f"ri_{uuid.uuid4().hex[:12]}"
        
        # Calculate confidence improvement (simple heuristic)
        confidence_improvement = 0.1  # Base improvement
        if improvement_reason == "correction":
            confidence_improvement = 0.2  # Correction means system was wrong
        elif improvement_reason == "better_quality":
            confidence_improvement = 0.15  # Better quality improves confidence
        
        async with self.db_pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO response_improvements (
                    improvement_id, tenant_id, conversation_id, original_query,
                    intent, system_response, human_response, improvement_reason,
                    human_agent_id, confidence_improvement, created_at
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
            """, improvement_id, tenant_id, conversation_id, original_query,
                 intent, system_response, human_response, improvement_reason,
                 human_agent_id, confidence_improvement, datetime.now())
            
            # Record learning event
            await self._record_learning_event(
                tenant_id=tenant_id,
                event_type="response_improved",
                entity_type="response_improvement",
                entity_id=improvement_id,
                learning_source="human_feedback",
                metrics={
                    "improvement_reason": improvement_reason,
                    "confidence_improvement": confidence_improvement
                },
                description=f"Human improved response for intent: {intent}"
            )
        
        return improvement_id
    
    async def apply_improvement_to_knowledge(
        self,
        improvement_id: str
    ) -> bool:
        """Apply human improvement to knowledge base"""
        
        async with self.db_pool.acquire() as conn:
            # Get improvement details
            improvement = await conn.fetchrow("""
                SELECT tenant_id, intent, original_query, human_response, confidence_improvement
                FROM response_improvements
                WHERE improvement_id = $1 AND applied_to_knowledge = false
            """, improvement_id)
            
            if not improvement:
                return False
            
            # Extract pattern
            pattern = self._extract_pattern(improvement["original_query"])
            
            # Update or create knowledge entry
            knowledge = await conn.fetchrow("""
                SELECT knowledge_id, confidence
                FROM conversation_knowledge
                WHERE tenant_id = $1 AND intent = $2 AND question_pattern = $3
            """, improvement["tenant_id"], improvement["intent"], pattern)
            
            if knowledge:
                # Update existing knowledge with human response
                new_confidence = min(
                    knowledge["confidence"] + improvement["confidence_improvement"],
                    0.95
                )
                
                await conn.execute("""
                    UPDATE conversation_knowledge
                    SET 
                        recommended_response = $1,
                        confidence = $2,
                        updated_at = $3
                    WHERE knowledge_id = $4
                """, improvement["human_response"], new_confidence,
                     datetime.now(), knowledge["knowledge_id"])
            else:
                # Create new knowledge entry with human response
                knowledge_id = f"ck_{uuid.uuid4().hex[:12]}"
                
                await conn.execute("""
                    INSERT INTO conversation_knowledge (
                        knowledge_id, tenant_id, intent, question_pattern,
                        example_queries, recommended_response, confidence,
                        usage_count, success_count, created_at
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
                """, knowledge_id, improvement["tenant_id"], improvement["intent"],
                     pattern, [improvement["original_query"]], improvement["human_response"],
                     0.7, 0, 0, datetime.now())
            
            # Mark improvement as applied
            await conn.execute("""
                UPDATE response_improvements
                SET applied_to_knowledge = true
                WHERE improvement_id = $1
            """, improvement_id)
            
            return True
    
    # ============================================================================
    # KNOWLEDGE RETRIEVAL
    # ============================================================================
    
    async def get_knowledge_for_intent(
        self,
        tenant_id: str,
        intent: str,
        min_confidence: float = 0.7
    ) -> Optional[Dict[str, Any]]:
        """Get best knowledge entry for intent"""
        
        async with self.db_pool.acquire() as conn:
            knowledge = await conn.fetchrow("""
                SELECT 
                    knowledge_id, question_pattern, recommended_response,
                    confidence, usage_count, success_count, last_used_at
                FROM conversation_knowledge
                WHERE tenant_id = $1 AND intent = $2 AND confidence >= $3
                ORDER BY confidence DESC, usage_count DESC
                LIMIT 1
            """, tenant_id, intent, min_confidence)
            
            if knowledge:
                return dict(knowledge)
            return None
    
    async def search_faqs(
        self,
        tenant_id: str,
        query: str,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Search FAQs by query text"""
        
        async with self.db_pool.acquire() as conn:
            faqs = await conn.fetch("""
                SELECT 
                    faq_id, question, answer, intent, category,
                    ask_frequency, confidence,
                    ts_rank(to_tsvector('arabic', question), plainto_tsquery('arabic', $1)) as relevance
                FROM knowledge_faqs
                WHERE tenant_id = $2 
                  AND is_active = true
                  AND to_tsvector('arabic', question) @@ plainto_tsquery('arabic', $1)
                ORDER BY relevance DESC, ask_frequency DESC
                LIMIT $3
            """, query, tenant_id, limit)
            
            return [dict(faq) for faq in faqs]
    
    async def get_incident_patterns(
        self,
        tenant_id: str,
        incident_type: Optional[str] = None,
        min_confidence: float = 0.6
    ) -> List[Dict[str, Any]]:
        """Get learned incident patterns"""
        
        async with self.db_pool.acquire() as conn:
            if incident_type:
                patterns = await conn.fetch("""
                    SELECT 
                        pattern_id, incident_type, location_type, frequency,
                        time_patterns, severity_distribution, recommended_action,
                        average_resolution_time, confidence, last_seen_at
                    FROM incident_patterns
                    WHERE tenant_id = $1 AND incident_type = $2 AND confidence >= $3
                    ORDER BY confidence DESC, frequency DESC
                """, tenant_id, incident_type, min_confidence)
            else:
                patterns = await conn.fetch("""
                    SELECT 
                        pattern_id, incident_type, location_type, frequency,
                        time_patterns, severity_distribution, recommended_action,
                        average_resolution_time, confidence, last_seen_at
                    FROM incident_patterns
                    WHERE tenant_id = $1 AND confidence >= $2
                    ORDER BY confidence DESC, frequency DESC
                    LIMIT 50
                """, tenant_id, min_confidence)
            
            return [dict(pattern) for pattern in patterns]
    
    # ============================================================================
    # ANALYTICS AND REPORTING
    # ============================================================================
    
    async def get_learning_statistics(
        self,
        tenant_id: str,
        days_back: int = 30
    ) -> Dict[str, Any]:
        """Get comprehensive learning statistics"""
        
        since_date = datetime.now() - timedelta(days=days_back)
        
        async with self.db_pool.acquire() as conn:
            # Knowledge statistics
            knowledge_stats = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_knowledge,
                    COUNT(*) FILTER (WHERE confidence >= 0.7) as high_confidence,
                    AVG(confidence) as avg_confidence,
                    SUM(usage_count) as total_usage
                FROM conversation_knowledge
                WHERE tenant_id = $1 AND created_at > $2
            """, tenant_id, since_date)
            
            # FAQ statistics
            faq_stats = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_faqs,
                    SUM(ask_frequency) as total_asks,
                    AVG(confidence) as avg_confidence
                FROM knowledge_faqs
                WHERE tenant_id = $1 AND is_active = true
            """, tenant_id)
            
            # Incident pattern statistics
            incident_stats = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_patterns,
                    COUNT(*) FILTER (WHERE confidence >= 0.6) as reliable_patterns,
                    SUM(frequency) as total_incidents,
                    AVG(average_resolution_time) as avg_resolution_minutes
                FROM incident_patterns
                WHERE tenant_id = $1 AND last_seen_at > $2
            """, tenant_id, since_date)
            
            # Learning events
            learning_events = await conn.fetch("""
                SELECT event_type, COUNT(*) as count
                FROM learning_events
                WHERE tenant_id = $1 AND created_at > $2
                GROUP BY event_type
            """, tenant_id, since_date)
            
            # Response improvements
            improvements = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_improvements,
                    COUNT(*) FILTER (WHERE applied_to_knowledge = true) as applied_improvements,
                    AVG(confidence_improvement) as avg_confidence_gain
                FROM response_improvements
                WHERE tenant_id = $1 AND created_at > $2
            """, tenant_id, since_date)
        
        return {
            "period_days": days_back,
            "knowledge": dict(knowledge_stats) if knowledge_stats else {},
            "faqs": dict(faq_stats) if faq_stats else {},
            "incidents": dict(incident_stats) if incident_stats else {},
            "learning_events": {event["event_type"]: event["count"] for event in learning_events},
            "improvements": dict(improvements) if improvements else {}
        }
    
    async def get_top_performing_knowledge(
        self,
        tenant_id: str,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Get best performing knowledge entries"""
        
        async with self.db_pool.acquire() as conn:
            knowledge = await conn.fetch("""
                SELECT * FROM v_high_performing_knowledge
                WHERE tenant_id = $1
                LIMIT $2
            """, tenant_id, limit)
            
            return [dict(k) for k in knowledge]
    
    # ============================================================================
    # HELPER METHODS
    # ============================================================================
    
    def _extract_pattern(self, query: str) -> str:
        """
        Extract generalized pattern from specific query
        
        Examples:
        - "هناك حفرة في شارع الملك فهد" → "هناك حفرة في {location}"
        - "متى سينتهي مشروع توسعة الطريق" → "متى سينتهي مشروع {project_name}"
        """
        
        pattern = query
        
        # Replace street names with placeholder
        pattern = re.sub(r'شارع [^\s]+', '{location}', pattern)
        pattern = re.sub(r'طريق [^\s]+', '{location}', pattern)
        
        # Replace project names
        pattern = re.sub(r'مشروع [^؟\s]+', 'مشروع {project_name}', pattern)
        
        # Replace numbers
        pattern = re.sub(r'\d+', '{number}', pattern)
        
        # Replace dates
        pattern = re.sub(r'\d{4}-\d{2}-\d{2}', '{date}', pattern)
        
        return pattern
    
    def _classify_location(self, location: str) -> str:
        """Classify location into type"""
        
        if not location:
            return "unknown"
        
        location_lower = location.lower()
        
        if "شارع" in location_lower or "street" in location_lower:
            return "street"
        elif "حي" in location_lower or "neighborhood" in location_lower:
            return "neighborhood"
        elif "طريق" in location_lower or "road" in location_lower:
            return "road"
        elif "منطقة" in location_lower or "area" in location_lower:
            return "area"
        elif "مدينة" in location_lower or "city" in location_lower:
            return "city"
        else:
            return "other"
    
    def _get_season(self, month: int) -> str:
        """Get season from month"""
        
        if month in [12, 1, 2]:
            return "winter"
        elif month in [3, 4, 5]:
            return "spring"
        elif month in [6, 7, 8]:
            return "summer"
        else:
            return "autumn"
    
    async def _get_query_frequency(
        self,
        tenant_id: str,
        intent: str,
        pattern: str
    ) -> int:
        """Get frequency of query pattern"""
        
        async with self.db_pool.acquire() as conn:
            count = await conn.fetchval("""
                SELECT COUNT(*)
                FROM conversation_messages cm
                JOIN conversations c ON cm.conversation_id = c.conversation_id
                WHERE c.tenant_id = $1 
                  AND cm.intent = $2
                  AND cm.created_at > CURRENT_TIMESTAMP - INTERVAL '30 days'
            """, tenant_id, intent)
            
            return count or 0
    
    async def _maybe_create_faq(
        self,
        tenant_id: str,
        intent: str,
        question: str,
        answer: str,
        frequency: int
    ) -> Optional[str]:
        """Create FAQ if frequency threshold reached"""
        
        if frequency < self.faq_frequency_threshold:
            return None
        
        # Check if FAQ already exists
        async with self.db_pool.acquire() as conn:
            exists = await conn.fetchval("""
                SELECT faq_id FROM knowledge_faqs
                WHERE tenant_id = $1 AND intent = $2 AND question = $3
            """, tenant_id, intent, question)
            
            if exists:
                return exists
            
            # Create FAQ using SQL function
            faq_id = await conn.fetchval("""
                SELECT auto_create_faq($1, $2, $3, $4, $5)
            """, tenant_id, intent, question, answer, frequency)
            
            return faq_id
    
    async def _record_learning_event(
        self,
        tenant_id: str,
        event_type: str,
        entity_type: str,
        entity_id: str,
        learning_source: str,
        metrics: Dict[str, Any],
        description: str
    ) -> None:
        """Record learning event for audit"""
        
        event_id = f"le_{uuid.uuid4().hex[:12]}"
        
        async with self.db_pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO learning_events (
                    event_id, tenant_id, event_type, entity_type, entity_id,
                    learning_source, metrics, description, created_at
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            """, event_id, tenant_id, event_type, entity_type, entity_id,
                 learning_source, json.dumps(metrics), description, datetime.now())


# ============================================================================
# GLOBAL INSTANCE
# ============================================================================

_knowledge_engine_instance = None


def initialize_knowledge_engine(db_pool) -> KnowledgeMemoryEngine:
    """Initialize global knowledge engine instance"""
    global _knowledge_engine_instance
    _knowledge_engine_instance = KnowledgeMemoryEngine(db_pool)
    return _knowledge_engine_instance


def get_knowledge_engine() -> KnowledgeMemoryEngine:
    """Get global knowledge engine instance"""
    if _knowledge_engine_instance is None:
        raise RuntimeError("Knowledge engine not initialized. Call initialize_knowledge_engine() first.")
    return _knowledge_engine_instance
