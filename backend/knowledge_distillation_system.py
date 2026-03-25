"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🎓 KNOWLEDGE DISTILLATION SYSTEM
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose: Transfer knowledge from powerful teacher model (Groq/GPT-4)
         to smaller student model (DeepSeek local) to improve local
         performance without cloud dependency.

Process:
  1. Teacher (Groq) generates high-quality response
  2. Extract reasoning patterns and key insights
  3. Store distilled knowledge in memory
  4. Student (DeepSeek) learns from stored examples
  5. Over time, student handles more queries locally

Benefits:
  - Reduced API costs (less cloud usage)
  - Faster responses (more local processing)
  - Offline capability (learned knowledge persists)
  - Privacy (sensitive queries handled locally)

Created: March 16, 2026
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncpg
from typing import Dict, List, Any, Optional
from datetime import datetime
import logging
import json
import re
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class DistilledKnowledge:
    """Single piece of distilled knowledge"""
    knowledge_id: str
    query_pattern: str
    teacher_response: str
    reasoning_steps: List[str]
    key_insights: List[str]
    complexity_score: float
    confidence: float
    usage_count: int


class KnowledgeDistillationSystem:
    """
    Transfer learning system that improves local model performance
    by learning from cloud model responses.
    
    Architecture:
    
    ┌─────────────┐
    │ User Query  │
    └──────┬──────┘
           │
           ▼
    ┌─────────────┐
    │ Complexity  │
    │  Analyzer   │ → Simple? → Local Model
    └──────┬──────┘           (DeepSeek)
           │
           │ Complex?
           ▼
    ┌─────────────┐
    │  Teacher    │
    │  (Groq)     │ → High-quality response
    └──────┬──────┘
           │
           ▼
    ┌─────────────┐
    │  Distill    │
    │  Knowledge  │ → Store patterns
    └──────┬──────┘
           │
           ▼
    ┌─────────────┐
    │  Student    │
    │ (DeepSeek)  │ → Learns from examples
    └─────────────┘
    """
    
    def __init__(self, db_pool: asyncpg.Pool):
        """
        Initialize knowledge distillation system
        
        Args:
            db_pool: Database connection pool
        """
        self.db_pool = db_pool
        self.complexity_threshold = 0.6  # Above this, use teacher
        self.distillation_threshold = 0.8  # Confidence needed to save
    
    
    async def should_use_teacher(self, query: str, context: Optional[Dict] = None) -> bool:
        """
        Decide whether to use teacher model or student can handle it
        
        Decision factors:
        - Query complexity (word count, technical terms, etc.)
        - Similar queries seen before
        - Student success rate on similar queries
        
        Returns:
            True if teacher should be used
        """
        
        # Calculate complexity score
        complexity = self._calculate_complexity(query)
        
        # Check if student has handled similar queries successfully
        student_success_rate = await self._get_student_success_rate(query)
        
        # Decision logic
        if complexity > self.complexity_threshold:
            # Complex query
            if student_success_rate < 0.7:
                # Student not reliable yet
                logger.info(f"🎓 Using teacher model (complexity={complexity:.2f}, student_success={student_success_rate:.2f})")
                return True
        
        logger.info(f"🤖 Using student model (complexity={complexity:.2f}, student_success={student_success_rate:.2f})")
        return False
    
    
    async def distill_from_teacher(
        self,
        query: str,
        teacher_response: str,
        teacher_model: str,
        latency_ms: int
    ) -> Dict[str, Any]:
        """
        Extract and store knowledge from teacher model response
        
        Args:
            query: Original user query
            teacher_response: Teacher's response
            teacher_model: Model name (e.g., 'groq')
            latency_ms: Response time
            
        Returns:
            Distillation result with knowledge_id
        """
        
        try:
            # Step 1: Extract reasoning patterns
            reasoning_steps = self._extract_reasoning(teacher_response)
            
            # Step 2: Extract key insights
            key_insights = self._extract_insights(teacher_response)
            
            # Step 3: Calculate complexity
            complexity = self._calculate_complexity(query)
            
            # Step 4: Generate query pattern (generalized version)
            pattern = self._generalize_query(query)
            
            # Step 5: Store distilled knowledge
            knowledge_id = await self._store_distilled_knowledge(
                query_pattern=pattern,
                original_query=query,
                teacher_response=teacher_response,
                teacher_model=teacher_model,
                reasoning_steps=reasoning_steps,
                key_insights=key_insights,
                complexity=complexity,
                latency_ms=latency_ms
            )
            
            logger.info(f"🎓 Knowledge distilled: {knowledge_id}")
            
            return {
                "knowledge_id": knowledge_id,
                "pattern": pattern,
                "complexity": complexity,
                "reasoning_steps": len(reasoning_steps),
                "insights": len(key_insights)
            }
            
        except Exception as e:
            logger.error(f"❌ Distillation error: {e}")
            return {"error": str(e)}
    
    
    async def get_student_guidance(self, query: str) -> Optional[Dict]:
        """
        Get guidance for student model from distilled knowledge
        
        When student handles a query, check if we have relevant
        distilled knowledge to guide it.
        
        Returns:
            Guidance dict with examples and patterns, or None
        """
        
        pattern = self._generalize_query(query)
        
        try:
            async with self.db_pool.acquire() as conn:
                # Find similar distilled knowledge
                row = await conn.fetchrow("""
                    SELECT 
                        knowledge_id,
                        query_pattern,
                        teacher_response,
                        reasoning_steps,
                        key_insights,
                        usage_count,
                        success_rate
                    FROM distilled_knowledge
                    WHERE query_pattern ILIKE $1
                       OR similarity(query_pattern, $1) > 0.7
                    ORDER BY usage_count DESC, success_rate DESC
                    LIMIT 1
                """, f"%{pattern}%")
                
                if row:
                    # Found relevant knowledge
                    guidance = {
                        "knowledge_id": row['knowledge_id'],
                        "example_response": row['teacher_response'],
                        "reasoning_steps": row['reasoning_steps'],
                        "key_insights": row['key_insights'],
                        "usage_count": row['usage_count']
                    }
                    
                    # Update usage
                    await conn.execute("""
                        UPDATE distilled_knowledge
                        SET usage_count = usage_count + 1,
                            last_used_at = $1
                        WHERE knowledge_id = $2
                    """, datetime.now(), row['knowledge_id'])
                    
                    return guidance
                
        except Exception as e:
            logger.error(f"❌ Guidance retrieval error: {e}")
        
        return None
    
    
    async def record_student_result(
        self,
        knowledge_id: str,
        success: bool,
        user_feedback: Optional[str] = None
    ):
        """
        Record how student performed using distilled knowledge
        
        This helps us track if distillation is working
        """
        
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    UPDATE distilled_knowledge
                    SET 
                        student_attempts = student_attempts + 1,
                        student_successes = student_successes + CASE WHEN $2 THEN 1 ELSE 0 END,
                        success_rate = CAST(student_successes AS FLOAT) / NULLIF(student_attempts, 0),
                        updated_at = $3
                    WHERE knowledge_id = $1
                """, knowledge_id, success, datetime.now())
                
                logger.info(f"📊 Student result recorded: {knowledge_id} (success={success})")
                
        except Exception as e:
            logger.error(f"❌ Result recording error: {e}")
    
    
    async def get_distillation_stats(self) -> Dict[str, Any]:
        """Get statistics about knowledge distillation"""
        
        try:
            async with self.db_pool.acquire() as conn:
                stats = await conn.fetchrow("""
                    SELECT 
                        COUNT(*) as total_knowledge,
                        AVG(complexity_score) as avg_complexity,
                        AVG(success_rate) as avg_success_rate,
                        SUM(usage_count) as total_usages,
                        COUNT(*) FILTER (WHERE success_rate > 0.8) as high_quality_count
                    FROM distilled_knowledge
                """)
                
                return {
                    "total_knowledge_pieces": stats['total_knowledge'],
                    "avg_complexity": float(stats['avg_complexity'] or 0),
                    "avg_success_rate": float(stats['avg_success_rate'] or 0),
                    "total_usages": stats['total_usages'] or 0,
                    "high_quality_pieces": stats['high_quality_count'] or 0
                }
                
        except Exception as e:
            logger.error(f"❌ Stats error: {e}")
            return {}
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # HELPER FUNCTIONS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def _calculate_complexity(self, query: str) -> float:
        """
        Calculate query complexity score (0-1)
        
        Factors:
        - Length (longer = more complex)
        - Technical terms
        - Question depth
        - Multi-part questions
        """
        
        score = 0.0
        
        # Length factor
        word_count = len(query.split())
        if word_count > 20:
            score += 0.3
        elif word_count > 10:
            score += 0.2
        else:
            score += 0.1
        
        # Technical terms
        technical_terms = ['تحليل', 'معالجة', 'optimization', 'algorithm', 'spatial', 'temporal']
        if any(term in query.lower() for term in technical_terms):
            score += 0.2
        
        # Multi-part (contains "و" or "and")
        if ' و ' in query or ' and ' in query.lower():
            score += 0.15
        
        # Question marks (multiple questions)
        question_marks = query.count('?') + query.count('؟')
        if question_marks > 1:
            score += 0.15
        
        # Spatial terms (higher complexity)
        spatial_terms = ['أين', 'where', 'موقع', 'location', 'خريطة', 'map']
        if any(term in query.lower() for term in spatial_terms):
            score += 0.2
        
        return min(score, 1.0)
    
    
    def _generalize_query(self, query: str) -> str:
        """
        Convert specific query to general pattern
        
        Example:
        "أين محطة الضخ رقم 123؟" → "أين محطة الضخ؟"
        "Show asset A-456" → "Show asset"
        """
        
        # Remove numbers
        pattern = re.sub(r'\d+', '', query)
        
        # Remove specific IDs
        pattern = re.sub(r'[A-Z]-\d+', '', pattern)
        
        # Clean up extra spaces
        pattern = re.sub(r'\s+', ' ', pattern).strip()
        
        return pattern
    
    
    def _extract_reasoning(self, response: str) -> List[str]:
        """
        Extract reasoning steps from response
        
        Looks for:
        - Numbered lists
        - Step indicators
        - Logical flow markers
        """
        
        steps = []
        
        # Split by sentences
        sentences = re.split(r'[.؛\n]+', response)
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # Check if it's a reasoning step
            if any(marker in sentence for marker in ['أولاً', 'ثانياً', 'ثالثاً', 'first', 'second', 'therefore']):
                steps.append(sentence)
            elif re.match(r'^\d+\.', sentence):  # Numbered list
                steps.append(sentence)
        
        return steps[:10]  # Max 10 steps
    
    
    def _extract_insights(self, response: str) -> List[str]:
        """
        Extract key insights from response
        
        Looks for:
        - Important facts
        - Conclusions
        - Recommendations
        """
        
        insights = []
        
        # Look for key phrases
        insight_markers = [
            'المهم', 'يجب', 'من الضروري', 'ينصح',
            'important', 'should', 'must', 'recommend'
        ]
        
        sentences = re.split(r'[.؛\n]+', response)
        
        for sentence in sentences:
            sentence = sentence.strip()
            if any(marker in sentence.lower() for marker in insight_markers):
                insights.append(sentence)
        
        return insights[:5]  # Max 5 insights
    
    
    async def _get_student_success_rate(self, query: str) -> float:
        """Get student model success rate for similar queries"""
        
        pattern = self._generalize_query(query)
        
        try:
            async with self.db_pool.acquire() as conn:
                result = await conn.fetchval("""
                    SELECT AVG(success_rate)
                    FROM distilled_knowledge
                    WHERE query_pattern ILIKE $1
                """, f"%{pattern}%")
                
                return float(result or 0.5)
                
        except:
            return 0.5  # Default: 50% success rate
    
    
    async def _store_distilled_knowledge(
        self,
        query_pattern: str,
        original_query: str,
        teacher_response: str,
        teacher_model: str,
        reasoning_steps: List[str],
        key_insights: List[str],
        complexity: float,
        latency_ms: int
    ) -> str:
        """Store distilled knowledge in database"""
        
        import uuid
        knowledge_id = f"dk_{uuid.uuid4().hex[:12]}"
        
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO distilled_knowledge (
                        knowledge_id,
                        query_pattern,
                        example_query,
                        teacher_response,
                        teacher_model,
                        reasoning_steps,
                        key_insights,
                        complexity_score,
                        teacher_latency_ms,
                        usage_count,
                        student_attempts,
                        student_successes,
                        success_rate,
                        created_at,
                        last_used_at
                    ) VALUES (
                        $1, $2, $3, $4, $5, $6, $7, $8, $9, 0, 0, 0, 0.5, $10, $10
                    )
                    ON CONFLICT (query_pattern) DO UPDATE SET
                        teacher_response = EXCLUDED.teacher_response,
                        reasoning_steps = EXCLUDED.reasoning_steps,
                        key_insights = EXCLUDED.key_insights,
                        updated_at = $10
                """, 
                    knowledge_id, query_pattern, original_query, teacher_response,
                    teacher_model, reasoning_steps, key_insights, complexity,
                    latency_ms, datetime.now()
                )
                
            return knowledge_id
            
        except Exception as e:
            logger.error(f"❌ Storage error: {e}")
            # Table might not exist yet, create it
            await self._ensure_table_exists()
            return knowledge_id
    
    
    async def _ensure_table_exists(self):
        """Ensure distilled_knowledge table exists"""
        
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS distilled_knowledge (
                        knowledge_id VARCHAR(50) PRIMARY KEY,
                        query_pattern TEXT NOT NULL,
                        example_query TEXT,
                        teacher_response TEXT,
                        teacher_model VARCHAR(50),
                        reasoning_steps TEXT[],
                        key_insights TEXT[],
                        complexity_score FLOAT,
                        teacher_latency_ms INTEGER,
                        usage_count INTEGER DEFAULT 0,
                        student_attempts INTEGER DEFAULT 0,
                        student_successes INTEGER DEFAULT 0,
                        success_rate FLOAT DEFAULT 0.5,
                        created_at TIMESTAMP DEFAULT NOW(),
                        last_used_at TIMESTAMP,
                        updated_at TIMESTAMP,
                        UNIQUE(query_pattern)
                    );
                    
                    CREATE INDEX IF NOT EXISTS idx_distilled_pattern 
                    ON distilled_knowledge(query_pattern);
                    
                    CREATE INDEX IF NOT EXISTS idx_distilled_success 
                    ON distilled_knowledge(success_rate DESC, usage_count DESC);
                """)
                
                logger.info("✅ Distilled knowledge table ensured")
                
        except Exception as e:
            logger.error(f"❌ Table creation error: {e}")
