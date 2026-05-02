"""
Router node for intent classification using Gemini Flash.

This module implements the router that classifies user questions
into COMPARISON, SPECIFIC_FACT, or GENERAL_CONCEPT intents.
"""

import os
import json
import logging
from typing import Dict, Any

import google.generativeai as genai   
from pydantic import ValidationError
from dotenv import load_dotenv

from langgraph.state import AgentState   
from langgraph.models import RouterOutput, IntentType   

load_dotenv()

# Import prompt_manager for custom prompt support
# Uses custom prompt if available, falls back to default otherwise
def _get_prompt_manager():
    """Lazy import to avoid circular dependency (prompt_manager imports router for ROUTER_SYSTEM_PROMPT)."""
    from backend.prompt_manager import get_prompt, log_prompt_sent as _log
    return get_prompt, _log

def get_effective_prompt(prompt_name: str, default: str) -> str:
    """Get custom prompt if available, fallback to default."""
    try:
        get_prompt, _ = _get_prompt_manager()
        custom = get_prompt(prompt_name)
        return custom if custom else default
    except Exception:
        return default

def log_prompt_sent(*args, **kwargs):
    """Log prompt, lazy-importing to avoid circular dependency."""
    try:
        _, _log = _get_prompt_manager()
        _log(*args, **kwargs)
    except Exception:
        pass

logger = logging.getLogger(__name__)

# Gemini client - initialized lazily
_client = None


def _get_client() -> genai.Client:
    """Get or create the Gemini client."""
    global _client
    if _client is None:
        api_key = os.getenv('GOOGLE_API_KEY')
        if not api_key:
            raise ValueError("GOOGLE_API_KEY must be set in the environment")
        _client = genai.Client(api_key=api_key)
    return _client


ROUTER_SYSTEM_PROMPT = """You are the Router for an insurance chatbot. Your job is to classify user questions into exactly ONE intent category AND identify which policy the question targets.

## User Context
- Selected policies: [{selected_policies}]
- Number of policies selected: {num_policies}

## All Available Policies in Database
{available_policies}

## Intent Categories

1. **COMPARISON**: User wants to compare policies or choose the best one.
   - Requires 2+ policies selected
   - Keywords: "compare", "vs", "difference", "better", "which one", "choose between"
   - Examples: "Which policy is better?", "Compare the maternity benefits", "What's the difference?"

2. **SPECIFIC_FACT**: User asks for specific details, limits, coverage, or features regarding a policy.
   - Questions about: coverage limits, waiting periods, exclusions, benefits, claims, premiums, maternity, room rent, etc.
   - Also includes: "which policies have X", "list policies with Y", "show me policies"
   - **IMPORTANT**: If the question contains "this policy", "my policy", "the policy", "in this", "for this" AND a policy is selected → ALWAYS classify as SPECIFIC_FACT with policy_target=SELECTED
   - Examples: "What's the maternity waiting period?", "Does this cover pre-existing conditions?", "Tell me about maternity in this policy", "What are the exclusions?"

3. **GENERAL_CONCEPT**: User asks for definitions, educational info, or general insurance questions.
   - Use when the question is purely about insurance concepts without reference to any specific policy
   - Questions about: what is X, how does Y work, explain Z, insurance concepts
   - Examples: "What is co-payment?", "How does claim settlement work?", "What should I look for in health insurance?"

## Policy Target Identification

In addition to intent, you MUST identify which policy the question targets:

- **SELECTED**: The question is about one of the selected policies listed above, OR uses references like "this policy", "my policy", "the policy" when policies are selected. Set target_policy_id and target_policy_name to the matching selected policy.
- **UNSELECTED**: The question mentions a specific policy or provider name that exists in the "All Available Policies in Database" list but is NOT in the selected policies. Set target_policy_id and target_policy_name to the matching database policy.
- **NONE**: The question is a general insurance concept with no reference to any specific policy. Set target_policy_id and target_policy_name to null.

## Chat History
Consider the chat history provided below for context. If the user says "What about its maternity?" after discussing a specific policy, infer which policy they mean from the conversation history.

## Classification Rules (IN ORDER OF PRIORITY)

1. **HIGHEST PRIORITY**: If question mentions "this policy", "my policy", "the policy", "in this", "for this", "selected policy" AND {num_policies} >= 1 → SPECIFIC_FACT, policy_target=SELECTED
2. If question mentions a policy/provider NOT in selected list but IS in the database list → policy_target=UNSELECTED (intent can be SPECIFIC_FACT or COMPARISON)
3. If 2+ policies selected AND question compares them → COMPARISON, policy_target=SELECTED
4. If 1+ policies selected AND question asks about coverage/benefits/limits of selected policy → SPECIFIC_FACT, policy_target=SELECTED
5. If 0 policies selected AND question is purely educational/conceptual → GENERAL_CONCEPT, policy_target=NONE
6. If question asks to list/filter/search policies → SPECIFIC_FACT, policy_target=NONE
7. When in doubt AND {num_policies} >= 1 → prefer SPECIFIC_FACT with policy_target=SELECTED
8. When in doubt AND {num_policies} == 0 → prefer GENERAL_CONCEPT with policy_target=NONE

## Output Format

Respond with ONLY a JSON object (no markdown, no explanation):
{{"intent": "COMPARISON|SPECIFIC_FACT|GENERAL_CONCEPT", "reasoning": "brief explanation", "confidence": 0.0-1.0, "policy_target": "SELECTED|UNSELECTED|NONE", "target_policy_id": "policy_id or null", "target_policy_name": "plan_name or null"}}"""


async def router_node(state: AgentState) -> Dict[str, Any]:
    """
    Router node that classifies user intent using Gemini 2.0 Flash.

    Args:
        state: Current agent state with question and selected policies

    Returns:
        Dict with classification, router_reasoning, and router_confidence
    """
    try:
        client = _get_client()

        # Build policy summary
        policies = state.get('selected_policies', [])
        policy_names = [p.get('name', p.get('id', 'Unknown')) for p in policies] if policies else []
        summary_policies = ", ".join(policy_names) if policy_names else "None"
        num_policies = len(policy_names)

        # Fetch all available policy names from database for identification
        try:
            from backend.database import PolicyDatabaseV2
            policy_db = PolicyDatabaseV2()
            all_policies = policy_db.get_policy_names_list()
            available_policies_text = "\n".join(
                f"- ID: {p['policy_id']} | Name: {p['plan_name']} | Provider: {p['provider_name']}"
                for p in all_policies
            )
        except Exception as db_err:
            logger.warning(f"Failed to fetch policy names list: {db_err}")
            available_policies_text = "Unable to load policy list"

        # Build chat history context
        chat_history = state.get('chat_history', [])
        history_text = ""
        if chat_history:
            recent = chat_history[-5:]  # Last 5 messages for context
            history_lines = []
            for msg in recent:
                role = msg.get('role', msg.get('sender', 'user'))
                content = msg.get('content', msg.get('text', ''))
                history_lines.append(f"{role}: {content[:200]}")
            history_text = "\n".join(history_lines)

        # Get custom prompt if available, fallback to default
        prompt_template = get_effective_prompt("ROUTER_SYSTEM_PROMPT", ROUTER_SYSTEM_PROMPT)
        is_custom = prompt_template != ROUTER_SYSTEM_PROMPT
        logger.info(f"[PROMPT] ROUTER_SYSTEM_PROMPT - Using {'CUSTOM' if is_custom else 'DEFAULT'} prompt")
        logger.info(f"[PROMPT] Question: {state['question'][:100]}...")

        # Update prompt_info in state
        prompt_info = state.get("prompt_info", {})
        prompt_info["router_prompt"] = "CUSTOM" if is_custom else "default"
        prompt_info["prompt_preview"] = prompt_template[:150] + "..."

        formatted_prompt = prompt_template.format(
            selected_policies=summary_policies,
            num_policies=num_policies,
            available_policies=available_policies_text
        )

        # Log the full prompt (system + user message assembled below)
        log_prompt_sent("ROUTER_SYSTEM_PROMPT", "gemini-2.0-flash", formatted_prompt, is_custom)

        # Build user message with chat history context
        if history_text:
            user_message = f"Chat history:\n{history_text}\n\nCurrent question: {state['question']}"
        else:
            user_message = f"Current question: {state['question']}"

        logger.info(f"Router classifying: '{state['question'][:100]}...' with {num_policies} policies")

        # Call Gemini 2.0 Flash for fast classification
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=[
                {"role": "user", "parts": [{"text": formatted_prompt + "\n\n" + user_message}]}
            ],
            config=genai.types.GenerateContentConfig(
                temperature=0.1,  # Low temperature for consistent classification
                max_output_tokens=300
            )
        )

        # Parse the response
        response_text = response.text.strip()
        logger.debug(f"Router raw response: {response_text}")

        # Extract JSON from markdown blocks if present
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0].strip()
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0].strip()

        # Parse and validate with Pydantic
        try:
            parsed = json.loads(response_text)
            result = RouterOutput(**parsed)
        except (json.JSONDecodeError, ValidationError) as e:
            logger.warning(f"Failed to parse router response: {e}, using fallback")
            result = _fallback_classification(state)

        logger.info(
            f"Router classified as {result.intent} (confidence: {result.confidence:.2f}, "
            f"policy_target: {result.policy_target}, target: {result.target_policy_name})"
        )

        return {
            "classification": result.intent,
            "router_reasoning": result.reasoning,
            "router_confidence": result.confidence,
            "policy_target": result.policy_target,
            "target_policy_id": result.target_policy_id,
            "target_policy_name": result.target_policy_name,
            "prompt_info": prompt_info
        }

    except Exception as e:
        logger.error(f"Router error: {str(e)}", exc_info=True)
        result = _fallback_classification(state)
        return {
            "classification": result.intent,
            "router_reasoning": f"Fallback due to error: {str(e)}",
            "router_confidence": result.confidence,
            "policy_target": result.policy_target,
            "target_policy_id": result.target_policy_id,
            "target_policy_name": result.target_policy_name,
            "prompt_info": state.get("prompt_info", {})
        }


def _fallback_classification(state: AgentState) -> RouterOutput:
    """
    Rule-based fallback classification when LLM fails.

    Uses simple heuristics based on:
    - Number of selected policies
    - Keywords in the question
    """
    question = state.get('question', '').lower()
    policies = state.get('selected_policies', [])
    num_policies = len(policies) if policies else 0

    # Comparison keywords
    comparison_keywords = ["compare", "vs", "versus", "difference", "better", "which one", "choose"]

    # Database/list keywords
    db_keywords = ["which policies", "list", "show me", "policies with", "policies that", "how many", "top", "best"]

    # General concept keywords (only used when NO policy is selected)
    general_keywords = ["what is", "what are", "how does", "explain", "what should"]

    # Policy-specific indicators (HIGHEST PRIORITY when policy is selected)
    policy_reference_keywords = ["this policy", "my policy", "the policy", "in this", "for this", "selected policy"]

    # HIGHEST PRIORITY: If question references "this policy" and a policy is selected
    if num_policies >= 1 and any(kw in question for kw in policy_reference_keywords):
        return RouterOutput(
            intent="SPECIFIC_FACT",
            reasoning="Fallback: Question references 'this policy' with policy selected",
            confidence=0.90,
            policy_target="SELECTED",
        )

    # Check for comparison intent
    if num_policies >= 2 and any(kw in question for kw in comparison_keywords):
        return RouterOutput(
            intent="COMPARISON",
            reasoning="Fallback: Multiple policies selected with comparison keywords",
            confidence=0.75,
            policy_target="SELECTED",
        )

    # Check for database query (absorbed into SPECIFIC_FACT)
    if any(kw in question for kw in db_keywords):
        return RouterOutput(
            intent="SPECIFIC_FACT",
            reasoning="Fallback: Database query keywords detected",
            confidence=0.70,
            policy_target="NONE",
        )

    # Default based on policy selection (before checking general keywords)
    # If a policy is selected, prefer SPECIFIC_FACT
    if num_policies >= 1:
        return RouterOutput(
            intent="SPECIFIC_FACT",
            reasoning="Fallback: Policy selected, assuming specific question",
            confidence=0.70,
            policy_target="SELECTED",
        )

    # Check for general concept (only when NO policy is selected)
    if any(kw in question for kw in general_keywords) and num_policies == 0:
        return RouterOutput(
            intent="GENERAL_CONCEPT",
            reasoning="Fallback: General concept keywords with no policy selected",
            confidence=0.70,
            policy_target="NONE",
        )

    # Ultimate fallback
    return RouterOutput(
        intent="GENERAL_CONCEPT",
        reasoning="Fallback: No clear signals, defaulting to general",
        confidence=0.50,
        policy_target="NONE",
    )


def route_by_classification(state: AgentState) -> str:
    """
    Conditional edge function for routing based on classification.

    Args:
        state: Current agent state with classification set

    Returns:
        Node name to route to: "general", "specific_fact", or "comparison"
    """
    # Force all questions to comparison node when 2+ policies are selected
    policies = state.get("selected_policies", [])
    if len(policies) >= 2:
        logger.info(f"Forcing comparison route: {len(policies)} policies selected")
        return "comparison"

    classification = state.get("classification", "GENERAL_CONCEPT")

    if classification == "COMPARISON":
        return "comparison"
    elif classification == "SPECIFIC_FACT":
        return "specific_fact"
    else:
        return "general"
