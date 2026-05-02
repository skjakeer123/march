"""
Intent classification service for routing user queries appropriately.
"""
import os
import json
import logging
from typing import Dict, List, Any, Optional
from enum import Enum

import google.generativeai as genai   
from dotenv import load_dotenv

from prompts import INTENT_CLASSIFICATION_PROMPT
from cache import cache

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)


class Intent(str, Enum):
    """Intent types for user queries"""
    GENERAL = "GENERAL"
    DATABASE_QUERY = "DATABASE_QUERY"
    POLICY_SPECIFIC = "POLICY_SPECIFIC"
    COMPARISON = "COMPARISON"


class IntentClassifier:
    """Classifies user queries into appropriate intent categories using Gemini"""
    
    def __init__(self):
        self.api_key = os.getenv('GOOGLE_API_KEY')
        if not self.api_key:
            raise ValueError("GOOGLE_API_KEY must be set in the environment")
        
        # Initialize the Google GenAI client
        self.client = genai.Client(api_key=self.api_key)
        
        # Use Flash model for fast, cost-effective classification
        self.model_name = "gemini-2.0-flash"
    
    async def classify_intent(
        self,
        question: str,
        selected_policies: Optional[List[Dict[str, Any]]] = None,
        available_policies: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Classify the user's question into an intent category.
        
        Args:
            question: User's question text
            selected_policies: List of currently selected policy objects (if any)
            available_policies: Sample of available policy names in database
        
        Returns:
            Dict with intent, confidence, reasoning, and extracted entities
        """
        try:
            # Generate cache key
            cache_key = cache._make_key((
                "intent_classification",
                question.lower().strip(),
                str([p.get('name', p.get('id', '')) for p in (selected_policies or [])])
            ))
            
            # Check cache first
            cached_result = cache.get(cache_key)
            if cached_result:
                logger.info(f"Intent classification cache hit for: {question[:50]}...")
                return cached_result
            
            # Prepare context
            selected_policies_str = "None"
            if selected_policies and len(selected_policies) > 0:
                policy_names = [p.get('name', p.get('plan_name', p.get('id', 'Unknown'))) 
                               for p in selected_policies]
                selected_policies_str = ", ".join(policy_names)
            
            available_policies_str = "Sample policies available in database"
            if available_policies and len(available_policies) > 0:
                available_policies_str = ", ".join(available_policies[:5]) + ", ..."
            
            # Create prompt
            prompt = INTENT_CLASSIFICATION_PROMPT.format(
                question=question,
                selected_policies=selected_policies_str,
                available_policies_sample=available_policies_str
            )
            
            # Call Gemini API
            logger.info(f"Classifying intent for question: {question[:100]}...")
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=genai.types.GenerateContentConfig(
                    temperature=0.1,  # Low temperature for consistent classification
                    max_output_tokens=500
                )
            )
            
            # Parse JSON response
            response_text = response.text.strip()
            
            # Extract JSON from markdown code blocks if present
            if "```json" in response_text:
                response_text = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                response_text = response_text.split("```")[1].split("```")[0].strip()
            
            result = json.loads(response_text)
            
            # Validate intent
            intent_value = result.get("intent", "GENERAL")
            if intent_value not in [e.value for e in Intent]:
                logger.warning(f"Invalid intent '{intent_value}', defaulting to GENERAL")
                intent_value = Intent.GENERAL.value
            
            result["intent"] = intent_value
            
            # Apply heuristics to improve classification
            result = self._apply_heuristics(question, selected_policies, result)
            
            # Cache the result for 10 minutes
            cache.set(cache_key, result, ttl=600)
            
            logger.info(f"Classified as {result['intent']} with confidence {result['confidence']}")
            return result
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON from Gemini response: {e}")
            return self._fallback_classification(question, selected_policies)
        except Exception as e:
            logger.error(f"Error classifying intent: {str(e)}", exc_info=True)
            return self._fallback_classification(question, selected_policies)
    
    # Confidence threshold above which the LLM classification is trusted
    # and heuristic overrides are skipped. Below this threshold, heuristics
    # act as a safety net to correct uncertain classifications.
    HEURISTIC_OVERRIDE_THRESHOLD = 0.80

    def _apply_heuristics(
        self,
        question: str,
        selected_policies: Optional[List[Dict[str, Any]]],
        result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Apply rule-based heuristics to refine classification.

        Heuristics only override the LLM when its confidence is below
        HEURISTIC_OVERRIDE_THRESHOLD. High-confidence LLM classifications
        are trusted as-is to avoid brittle keyword rules overruling a
        correct model decision.
        """

        llm_confidence = result.get("confidence", 0)
        question_lower = question.lower()

        # --- High-confidence: only apply non-destructive context signals ---
        # These are strong structural signals (policy count) that BOOST
        # confidence or nudge intent without overriding a confident LLM.

        # If 2+ policies selected AND comparison keywords present, this is
        # an unambiguous signal regardless of LLM confidence.
        if selected_policies and len(selected_policies) >= 2:
            if any(word in question_lower for word in ["compare", "better", "difference", "vs"]):
                result["intent"] = Intent.COMPARISON.value
                result["confidence"] = min(1.0, llm_confidence + 0.15)
                result["reasoning"] += " (Multiple policies with comparison keywords)"
                return result

        # If LLM is confident, trust it — skip remaining heuristic overrides
        if llm_confidence >= self.HEURISTIC_OVERRIDE_THRESHOLD:
            logger.debug(
                f"LLM confidence {llm_confidence:.2f} >= {self.HEURISTIC_OVERRIDE_THRESHOLD}, "
                f"skipping heuristic overrides for intent {result['intent']}"
            )
            return result

        # --- Low-confidence: apply heuristic safety net ---
        logger.info(
            f"LLM confidence {llm_confidence:.2f} < {self.HEURISTIC_OVERRIDE_THRESHOLD}, "
            f"applying heuristic refinement for intent {result['intent']}"
        )

        # No policies selected + concept question → GENERAL
        if not selected_policies or len(selected_policies) == 0:
            general_keywords = ["what is", "what are", "how does", "explain", "tell me about", "factors", "affect"]
            concept_keywords = ["insurance", "premium", "co-payment", "sum insured", "claim", "policy",
                              "copay", "waiting period", "network hospital", "cashless"]
            if any(kw in question_lower for kw in general_keywords) and any(c in question_lower for c in concept_keywords):
                result["intent"] = Intent.GENERAL.value
                result["confidence"] = 0.9
                result["reasoning"] = "Heuristic override: No policy selected and question is about a general insurance concept."
                return result

        # Single policy selected + no comparison/listing language → POLICY_SPECIFIC
        if selected_policies and len(selected_policies) == 1:
            comparison_or_listing_words = [
                "compare", "list", "show me", "which policies",
                "market average", "other policies", "better than", "worse than"
            ]
            if not any(word in question_lower for word in comparison_or_listing_words):
                if result["intent"] != Intent.COMPARISON.value:
                    result["intent"] = Intent.POLICY_SPECIFIC.value
                    result["confidence"] = min(1.0, llm_confidence + 0.1)
                    result["reasoning"] += " (Single policy selected, no comparison language)"

        # Database query keywords (only override if currently GENERAL)
        db_keywords = ["which policies", "list", "show me", "top", "best", "all policies",
                       "policies with", "policies that have", "how many"]
        if any(keyword in question_lower for keyword in db_keywords):
            if result["intent"] == Intent.GENERAL.value:
                result["intent"] = Intent.DATABASE_QUERY.value
                result["confidence"] = 0.75
                result["reasoning"] += " (Database query keywords detected)"

        # General concept question (only if no policy selected)
        general_keywords = ["what is", "what are", "how does", "explain", "tell me about",
                           "how can i", "how do i", "what's the difference between"]
        if any(keyword in question_lower for keyword in general_keywords):
            concept_keywords = ["insurance", "premium", "copay", "co-payment", "sum insured",
                              "claim", "waiting period", "network hospital", "cashless"]
            if any(concept in question_lower for concept in concept_keywords):
                if not selected_policies or len(selected_policies) == 0:
                    result["intent"] = Intent.GENERAL.value
                    result["confidence"] = 0.80
                    result["reasoning"] += " (Insurance concept question)"

        return result
    
    def _fallback_classification(
        self,
        question: str,
        selected_policies: Optional[List[Dict[str, Any]]]
    ) -> Dict[str, Any]:
        """Fallback classification using simple rules"""
        
        question_lower = question.lower()
        
        # Default to GENERAL for simple questions
        intent = Intent.GENERAL
        confidence = 0.5
        reasoning = "Fallback classification"
        
        # Check for comparison
        if selected_policies and len(selected_policies) >= 2:
            if any(word in question_lower for word in ["compare", "vs", "difference", "better"]):
                intent = Intent.COMPARISON
                confidence = 0.7
        
        # Check for database query
        elif any(word in question_lower for word in ["list", "show", "which policies", "all"]):
            intent = Intent.DATABASE_QUERY
            confidence = 0.6
        
        # Check for policy-specific
        elif selected_policies and len(selected_policies) == 1:
            intent = Intent.POLICY_SPECIFIC
            confidence = 0.65
        
        return {
            "intent": intent.value,
            "confidence": confidence,
            "reasoning": reasoning + " (error in LLM classification)",
            "entities": {
                "policy_names": [],
                "features": [],
                "filters": {}
            }
        }

