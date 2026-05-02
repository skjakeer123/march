"""
Specific fact node for handling SPECIFIC_FACT intent.

This node handles both:
1. Policy-specific questions (via GeminiPolicyService)
2. Database queries (via SQLQueryGenerator)

Uses LLM-based sub-routing for intelligent classification with
regex-based fallback for reliability.
"""

import re
import json
import os
import logging
from typing import Dict, Any, Tuple

import google.generativeai as genai   

from langgraph.state import AgentState
from langgraph.models import SpecificFactRouterOutput
from backend.prompts import SPECIFIC_FACT_ROUTER_PROMPT

logger = logging.getLogger(__name__)

# Check if custom prompts are being used
def _get_prompt_manager():
    """Lazy import to avoid circular dependency."""
    from backend.prompt_manager import is_custom, get_prompt, log_prompt_sent
    return is_custom, get_prompt, log_prompt_sent

def _is_custom_prompt(name):
    try:
        is_custom, _, _ = _get_prompt_manager()
        return is_custom(name)
    except Exception:
        return False

def _get_custom_prompt(name):
    try:
        _, get_prompt, _ = _get_prompt_manager()
        return get_prompt(name)
    except Exception:
        return None

def log_prompt_sent(*args, **kwargs):
    try:
        _, _, _log = _get_prompt_manager()
        _log(*args, **kwargs)
    except Exception:
        pass

# Lazy-loaded service instances
_gemini_service = None
_sql_generator = None
_genai_client = None


def _get_gemini_service():
    """Get or create the GeminiPolicyService instance."""
    global _gemini_service
    if _gemini_service is None:
        from backend.gemini_service import GeminiPolicyService
        _gemini_service = GeminiPolicyService()
    return _gemini_service


def _find_mentioned_policy(question: str, policies: list) -> dict:
    """
    Detect which policy the user is asking about by matching policy/provider names.

    Args:
        question: The user's question
        policies: List of selected policy dicts with 'name', 'provider', 'id' keys

    Returns:
        The matched policy dict, or None if no specific policy is mentioned
    """
    if not policies or len(policies) == 0:
        return None

    question_lower = question.lower()

    # Build search terms for each policy
    for policy in policies:
        policy_name = policy.get('name', '').lower()
        provider_name = policy.get('provider', '').lower()

        # Extract key identifiable terms from policy name
        # e.g., "Reliance Health Infinity Insurance" -> ["reliance", "infinity"]
        # e.g., "my: Optima Secure" -> ["optima", "secure"]
        name_words = re.findall(r'\b[a-z]{3,}\b', policy_name)
        provider_words = re.findall(r'\b[a-z]{3,}\b', provider_name)

        # Check if any significant policy name word is in the question
        for word in name_words:
            # Skip common words that appear in many policy names
            if word in ['insurance', 'policy', 'health', 'plan', 'cover', 'care']:
                continue
            if word in question_lower:
                logger.info(f"Found policy match: '{word}' in question -> {policy.get('name')}")
                return policy

        # Check provider name (e.g., "reliance", "hdfc", "star", "bajaj")
        for word in provider_words:
            if word in ['insurance', 'company', 'limited', 'general', 'health']:
                continue
            if word in question_lower:
                logger.info(f"Found provider match: '{word}' in question -> {policy.get('name')}")
                return policy

    return None


def _get_sql_generator():
    """Get or create the SQLQueryGenerator instance."""
    global _sql_generator
    if _sql_generator is None:
        from backend.sql_generator import SQLQueryGenerator
        _sql_generator = SQLQueryGenerator()
    return _sql_generator


def _get_genai_client():
    """Get or create the Google GenAI client for sub-routing."""
    global _genai_client
    if _genai_client is None:
        api_key = os.getenv('GOOGLE_API_KEY')
        if not api_key:
            raise ValueError("GOOGLE_API_KEY not set")
        _genai_client = genai.Client(api_key=api_key)
    return _genai_client


# =============================================================================
# PREMIUM GATING CONSTANTS AND HELPERS
# =============================================================================

DATABASE_QUERY_GATED_RESPONSE = (
    "Searching policies by this criteria requires a premium subscription. "
    "As a free user, you can search policies by:\n\n"
    "- **Claim Settlement Ratio (CSR)** - e.g., 'Which policies have the best CSR?'\n"
    "- **Copayment** - e.g., 'Which policies have no copayment?'\n\n"
    "Please subscribe to search by room rent, waiting periods, maternity, "
    "network hospitals, and other criteria."
)

# Patterns for FREE_TIER topics (CSR and Copayment)
FREE_TIER_PATTERNS = [
    r"\bcsr\b",
    r"claim\s*settlement\s*ratio",
    r"settlement\s*ratio",
    r"claim\s*ratio",
    r"claims?\s*settled",
    r"\bcopay\b",
    r"co-?pay",
    r"copayment",
    r"co-?payment",
]


def _infer_topic_category(question: str) -> str:
    """Fallback regex for topic categorization."""
    question_lower = question.lower()

    for pattern in FREE_TIER_PATTERNS:
        if re.search(pattern, question_lower):
            return "FREE_TIER"

    return "PREMIUM"


# =============================================================================
# REGEX PATTERNS (kept as fallback)
# =============================================================================

# Patterns that indicate a database query rather than policy analysis
DATABASE_QUERY_PATTERNS = [
    r"which policies",
    r"list (?:all |the )?policies",
    r"show (?:me )?(?:all |the )?policies",
    r"policies (?:with|that have|that include)",
    r"top \d+ policies",
    r"top \d+ (?:affordable|cheap|expensive|best)",
    r"best policies",
    r"how many policies",
    r"filter policies",
    r"search (?:for )?policies",
    r"find (?:me )?policies",
    r"policies (?:under|above|over|below)",
    r"cheapest policies",
    r"most (?:expensive|affordable) policies",
    r"give (?:me )?(?:all )?policies",
    r"all policies (?:with|that|having)",
    r"(?:affordable|cheap|budget) policies",
    r"policies (?:having|with) (?:better|good|high|best)",
]

# Patterns that indicate complex questions requiring PDF document analysis
COMPLEX_QUESTION_PATTERNS = [
    # Exclusions and what's not covered
    r"(?:what|which|list).*exclusions?",
    r"(?:is|are).*(?:excluded|not covered)",
    r"permanent(?:ly)? excluded",
    r"general exclusions",
    r"specific exclusions",

    # Sub-limits and disease-specific limits
    r"sub[- ]?limits?",
    r"disease[- ]?(?:wise|specific) limits?",
    r"capp(?:ed|ing)",
    r"limit(?:s|ed)? (?:for|on) (?:cancer|heart|kidney|mental|surgery)",

    # Fine print and hidden clauses
    r"fine print",
    r"hidden (?:clauses?|terms?|conditions?)",
    r"small print",
    r"catch(?:es)?",
    r"gotcha",
    r"loopholes?",

    # Claim-related complexities
    r"claim (?:denial|rejection|refused)",
    r"(?:when|why).*claim.*(?:denied|rejected)",
    r"grounds? for (?:rejection|denial)",
    r"not payable",

    # Exact wording and quotes
    r"exact (?:wording|text|clause|definition)",
    r"quote (?:from|the) (?:policy|document)",
    r"what does (?:the|this) policy (?:say|state)",
    r"policy (?:wording|document) (?:says?|states?)",
    r"according to (?:the )?policy",

    # Specific disease coverage
    r"(?:cancer|heart|kidney|dialysis|mental|psychiatric).*(?:cover|treatment|limit)",
    r"(?:cover|treatment|limit).*(?:cancer|heart|kidney|dialysis|mental|psychiatric)",
    r"critical illness.*(?:cover|define|include)",
    r"pre[- ]?existing.*(?:defined|considered|excluded)",

    # Rider and add-on specifics
    r"rider.*(?:terms|conditions|cover|exclusions)",
    r"add[- ]?on.*(?:terms|conditions|cover|exclusions)",
    r"optional cover.*(?:details|terms)",
    r"terms and conditions",
    r"(?:critical|serious) illness",

    # Premium-related questions (policy wording has detailed premium info)
    r"\bpremium\b",
    r"premium\s*(?:amount|structure|breakup|calculation|details|table|chart|schedule)",
    r"(?:annual|monthly|yearly)\s*premium",
    r"premium\s*(?:for|at)\s*(?:age|sum|cover)",
    r"premium\s*(?:discount|loading|increase|hike)",
    r"how much\s*(?:does|is|will).*(?:cost|premium|pay)",
    r"(?:cost|price|pricing)\s*(?:of|for)\s*(?:the|this)?\s*polic",

    # Legal and dispute resolution
    r"grievance",
    r"arbitration",
    r"dispute resolution",
    r"ombudsman",
    r"legal recourse",

    # Procedural complexities
    r"cooling[- ]?off",
    r"free[- ]?look",
    r"policy (?:cancellation|termination)",
    r"non[- ]?disclosure",
    r"material facts?",

    # Specific scenarios
    r"what (?:if|happens)",
    r"scenario",
    r"in case of",
]


# =============================================================================
# REGEX-BASED FALLBACK FUNCTIONS
# =============================================================================

def _is_database_query_regex(question: str) -> bool:
    """
    Fallback: Detect if the question is a database-style query using regex.
    """
    question_lower = question.lower()
    for pattern in DATABASE_QUERY_PATTERNS:
        if re.search(pattern, question_lower):
            return True
    return False


def _classify_complexity_regex(question: str) -> Tuple[str, float]:
    """
    Fallback: Classify question complexity using regex patterns.

    Also exported as classify_question_complexity for backward compatibility.
    """
    question_lower = question.lower()

    # Count matching complex patterns
    matches = 0
    for pattern in COMPLEX_QUESTION_PATTERNS:
        if re.search(pattern, question_lower):
            matches += 1

    # Calculate confidence based on number of pattern matches
    if matches >= 3:
        return ("complex", 0.95)
    elif matches == 2:
        return ("complex", 0.85)
    elif matches == 1:
        return ("complex", 0.70)
    else:
        # Check question length and specific keywords as additional signals
        word_count = len(question.split())
        has_specific_keywords = any(kw in question_lower for kw in [
            "detailed", "specific", "exact", "all", "complete", "full",
            "every", "comprehensive", "thorough"
        ])

        if word_count > 20 and has_specific_keywords:
            return ("complex", 0.60)

        return ("simple", 0.80)


def _fallback_classification(question: str, selected_policies: list) -> SpecificFactRouterOutput:
    """
    Fallback to regex-based classification if LLM fails.
    """
    topic_category = _infer_topic_category(question)

    if _is_database_query_regex(question):
        return SpecificFactRouterOutput(
            query_type="DATABASE_QUERY",
            complexity="simple",
            topic_category=topic_category,
            reasoning="Fallback: Matched database query pattern",
            confidence=0.70
        )

    complexity, conf = _classify_complexity_regex(question)
    return SpecificFactRouterOutput(
        query_type="POLICY_ANALYSIS",
        complexity=complexity,
        topic_category=topic_category,
        reasoning=f"Fallback: Regex classification ({complexity})",
        confidence=conf
    )


# =============================================================================
# LLM-BASED SUB-ROUTER
# =============================================================================

async def classify_specific_fact_question(
    question: str,
    selected_policies: list,
) -> SpecificFactRouterOutput:
    """
    Use Gemini to classify specific fact questions.

    This provides smarter, context-aware classification compared to
    regex patterns. Falls back to regex if LLM fails.

    Args:
        question: The user's question
        selected_policies: List of selected policy dicts

    Returns:
        SpecificFactRouterOutput with query_type, complexity, reasoning, confidence
    """
    try:
        client = _get_genai_client()

        # Format policy names for context
        policy_names = [p.get('name', 'Unknown') for p in selected_policies[:3]]
        policies_str = ", ".join(policy_names) if policy_names else "None"

        # Get prompt (support custom prompts)
        prompt_template = _get_custom_prompt("SPECIFIC_FACT_ROUTER_PROMPT")
        if not prompt_template:
            prompt_template = SPECIFIC_FACT_ROUTER_PROMPT
        is_custom = prompt_template != SPECIFIC_FACT_ROUTER_PROMPT

        prompt = prompt_template.format(
            selected_policies=policies_str,
            num_policies=len(selected_policies),
            question=question
        )
        log_prompt_sent("SPECIFIC_FACT_ROUTER_PROMPT", "gemini-2.0-flash", prompt, is_custom)

        logger.info(f"[SUB-ROUTER] Using {'CUSTOM' if is_custom else 'DEFAULT'} prompt")
        logger.info(f"[SUB-ROUTER] Question: {question[:80]}...")

        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt,
            config=genai.types.GenerateContentConfig(
                temperature=0.1,
                max_output_tokens=300
            )
        )

        # Parse JSON response
        response_text = response.text.strip()

        # Strip markdown if present
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0].strip()
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0].strip()

        parsed = json.loads(response_text)
        result = SpecificFactRouterOutput(**parsed)

        logger.info(
            f"[SUB-ROUTER] LLM classified: {result.query_type} "
            f"(complexity={result.complexity}, confidence={result.confidence:.2f})"
        )

        return result

    except json.JSONDecodeError as e:
        logger.warning(f"[SUB-ROUTER] JSON parse error: {e}, using fallback")
        return _fallback_classification(question, selected_policies)

    except Exception as e:
        logger.warning(f"[SUB-ROUTER] LLM error: {e}, using fallback")
        return _fallback_classification(question, selected_policies)


# =============================================================================
# MAIN NODE AND HANDLERS
# =============================================================================

async def specific_fact_node(state: AgentState) -> Dict[str, Any]:
    """
    Handle SPECIFIC_FACT questions about policies or database queries.

    Uses LLM-based sub-routing to intelligently classify questions:
    - DATABASE_QUERY: Routes to SQLQueryGenerator
    - POLICY_ANALYSIS: Routes to GeminiPolicyService with complexity-based method

    Args:
        state: Current agent state with question, selected_policies, chat_history

    Returns:
        Dict with response, follow_up_questions, node_executed, error
    """
    try:
        question = state['question']
        selected_policies = state.get('selected_policies', [])

        # Check if router identified this as a question about an unselected policy
        # This must happen BEFORE sub-routing to prevent wrong-policy answers
        policy_target = state.get('policy_target', 'SELECTED')
        target_policy_name = state.get('target_policy_name')

        if policy_target == 'UNSELECTED' and target_policy_name:
            logger.info(f"Router detected unselected policy: '{target_policy_name}' — returning selection prompt")
            response_html = (
                f'<div style="background: #fff7ed; border-left: 4px solid #f97316; '
                f'padding: 12px 16px; border-radius: 4px; color: #9a3412;">'
                f'<strong>Policy Not Selected</strong><br/>'
                f'You\'re asking about <strong>{target_policy_name}</strong>, which is not in your '
                f'currently selected policies. Please select it from the policy listing to get '
                f'detailed information about it.'
                f'</div>'
            )
            return {
                "response": response_html,
                "follow_up_questions": [
                    "Tell me about my selected policy instead",
                    "What features should I look for in a policy?"
                ],
                "node_executed": "specific_fact_node/unselected_policy",
                "error": None
            }

        # Use LLM to classify the question
        classification = await classify_specific_fact_question(
            question=question,
            selected_policies=selected_policies
        )

        logger.info(
            f"[SPECIFIC_FACT] Sub-router: {classification.query_type} "
            f"(complexity={classification.complexity}, "
            f"confidence={classification.confidence:.2f}, "
            f"reasoning={classification.reasoning[:50]}...)"
        )

        # Route based on classification
        if classification.query_type == "DATABASE_QUERY":
            return await _handle_database_query(state, classification)
        else:
            return await _handle_policy_analysis(
                state,
                complexity=classification.complexity,
                classification=classification
            )

    except Exception as e:
        logger.error(f"Error in specific_fact_node: {str(e)}", exc_info=True)
        return {
            "response": "I'm sorry, I encountered an error analyzing your question. Please try again.",
            "follow_up_questions": [],
            "node_executed": "specific_fact_node",
            "error": str(e)
        }


async def _handle_database_query(
    state: AgentState,
    classification: SpecificFactRouterOutput = None
) -> Dict[str, Any]:
    """Handle database-style queries with premium gating."""
    question = state['question']
    is_premium = state.get('is_premium', False)

    # Determine topic category
    topic = "PREMIUM"  # Default to premium
    if classification and hasattr(classification, 'topic_category'):
        topic = classification.topic_category
    else:
        topic = _infer_topic_category(question)

    # Premium gating for non-free-tier topics
    if not is_premium and topic == "PREMIUM":
        logger.info(f"[PREMIUM_GATE] Blocking database query: {question[:50]}")
        return {
            "response": DATABASE_QUERY_GATED_RESPONSE,
            "follow_up_questions": [
                "Which policies have the best claim settlement ratio?",
                "Show me policies with no copayment"
            ],
            "node_executed": "specific_fact_node/database/gated",
            "error": None
        }

    # Continue with normal database query execution
    logger.info(f"Specific fact node handling as DATABASE query: '{question[:80]}...'")

    sql_generator = _get_sql_generator()

    result = await sql_generator.generate_and_execute_query(
        question=question,
        entities={}  # Could extract entities from classification
    )

    if not result.get("success"):
        return {
            "response": result.get("error", "Error executing database query"),
            "follow_up_questions": [],
            "node_executed": "specific_fact_node/database",
            "error": result.get("error")
        }

    return {
        "response": result.get("response", ""),
        "follow_up_questions": [],
        "node_executed": "specific_fact_node/database",
        "error": None
    }


async def _handle_policy_analysis(
    state: AgentState,
    complexity: str = "simple",
    classification: SpecificFactRouterOutput = None
) -> Dict[str, Any]:
    """
    Handle policy-specific questions using GeminiPolicyService.

    Uses smart routing based on question complexity:
    - Simple questions: Use JSON context (faster, cached)
    - Complex questions: Try PDF upload for more accurate answers

    Args:
        state: Agent state
        complexity: "simple" or "complex" from sub-router
        classification: Full classification result for metadata
    """
    policies = state.get('selected_policies', [])

    # Validate that we have at least one policy
    if not policies or len(policies) == 0:
        logger.warning("Specific fact node called with no policies selected")
        return {
            "response": "Please select a policy from the policy listing page to ask specific questions about it.",
            "follow_up_questions": [],
            "node_executed": "specific_fact_node",
            "error": "No policy selected",
            "open_policy_features": True
        }

    question = state['question']

    # Use router's policy identification to pick the right policy
    policy_target = state.get('policy_target', 'SELECTED')
    target_policy_id = state.get('target_policy_id')
    target_policy_name = state.get('target_policy_name')

    if target_policy_id:
        # Router identified a specific policy — check if it's in the selected list
        matched_by_id = next((p for p in policies if p.get('id', '') == target_policy_id), None)
        matched_by_name = next((p for p in policies if p.get('name', '').lower() == (target_policy_name or '').lower()), None) if not matched_by_id else None
        matched = matched_by_id or matched_by_name

        if matched:
            # Policy is in the selected list — use it
            policy = matched
            logger.info(f"Router identified selected policy: '{policy.get('name')}'")
        else:
            # Policy exists in DB but NOT in user's selected list — ask user to select it
            display_name = target_policy_name or target_policy_id
            logger.info(f"Router target '{display_name}' not in selected list — asking user to select it")
            response_html = (
                f'<div style="background: #fff7ed; border-left: 4px solid #f97316; '
                f'padding: 12px 16px; border-radius: 4px; color: #9a3412;">'
                f'<strong>Policy Not Selected</strong><br/>'
                f'You\'re asking about <strong>{display_name}</strong>, which is not in your '
                f'currently selected policies. Please select it from the policy listing to get '
                f'detailed information about it.'
                f'</div>'
            )
            return {
                "response": response_html,
                "follow_up_questions": [
                    "Tell me about my selected policy instead",
                    "What features should I look for in a policy?"
                ],
                "node_executed": "specific_fact_node/unselected_policy",
                "error": None
            }
    else:
        # Router didn't identify a specific policy — use heuristic
        mentioned_policy = _find_mentioned_policy(question, policies)
        if mentioned_policy:
            policy = mentioned_policy
            logger.info(f"Smart detection: User asked about '{policy.get('name')}'")
        else:
            policy = policies[0]
            logger.info(f"No specific policy mentioned, using first: '{policy.get('name')}'")

    policy_id = policy.get('id', '')

    logger.info(f"Specific fact node analyzing policy '{policy.get('name')}': '{question[:60]}...'")
    logger.info(f"Question complexity: {complexity}")

    gemini_service = _get_gemini_service()

    # Use smart routing based on complexity
    if complexity == "complex":
        # Try PDF analysis for complex questions
        logger.info(f"Complex question detected, attempting PDF analysis")
        result = await gemini_service.ask_policy_question_smart(
            policy_id=policy_id,
            question=question,
            chat_history=state.get('chat_history', []),
            complexity=complexity,
            confidence=classification.confidence if classification else 0.8
        )
    else:
        # Use standard JSON context for simple questions
        result = await gemini_service.ask_policy_question(
            policy_id=policy_id,
            question=question,
            chat_history=state.get('chat_history', [])
        )
        # Add complexity info for simple questions
        result["analysis_method"] = "json_context"
        result["question_complexity"] = complexity

    if not result.get("success"):
        return {
            "response": result.get("error", "Error analyzing policy"),
            "follow_up_questions": [],
            "node_executed": "specific_fact_node/policy",
            "error": result.get("error")
        }

    # Update prompt_info with handler prompt status and analysis method
    prompt_info = state.get("prompt_info", {})
    is_custom = _is_custom_prompt("POLICY_QA_PROMPT")
    prompt_info["handler_prompt"] = "CUSTOM" if is_custom else "default"
    prompt_info["analysis_method"] = result.get("analysis_method", "json_context")
    prompt_info["question_complexity"] = result.get("question_complexity", complexity)

    # Add sub-router info if available
    if classification:
        prompt_info["sub_router_confidence"] = classification.confidence
        prompt_info["sub_router_reasoning"] = classification.reasoning[:100]

    return {
        "response": result.get("response_text", ""),
        "follow_up_questions": result.get("follow_up_questions", []),
        "node_executed": "specific_fact_node/policy",
        "error": None,
        "prompt_info": prompt_info
    }
