"""
Fallback node for regenerating answers when verification fails (v3).

Uses Gemini 2.5 Pro with full context — original question, missing aspects,
policy data, and chat history — to produce a comprehensive answer.
"""

import os
import logging
from typing import Dict, Any

import google.generativeai as genai   
from dotenv import load_dotenv

from langgraph. import AgentState
from backend.prompts import FALLBACK_PROMPT
from backend.utils import format_gemini_response

load_dotenv()

logger = logging.getLogger(__name__)

# Lazy-loaded services
_client = None
_gemini_service = None


def _get_client():
    """Get or create the Gemini client."""
    global _client
    if _client is None:
        _client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    return _client


def _get_gemini_service():
    """Get or create the GeminiPolicyService instance."""
    global _gemini_service
    if _gemini_service is None:
        from backend.gemini_service import GeminiPolicyService
        _gemini_service = GeminiPolicyService()
    return _gemini_service


def _build_policy_context(state: AgentState) -> str:
    """
    Build policy context string for the fallback prompt.
    Reuses GeminiPolicyService methods for consistency.
    """
    selected_policies = state.get("selected_policies", [])
    if not selected_policies:
        return ""

    service = _get_gemini_service()
    context_parts = []

    for policy_info in selected_policies:
        policy_id = policy_info.get("id", "")
        policy_name = policy_info.get("name", "Unknown")

        try:
            policy_data = service.get_policy_document(policy_id)
            if not policy_data:
                continue

            retrieval_context = service.retrieve_policy_context(
                policy_id, state.get("question", "")
            )
            context_block = service.build_context_block(policy_data, retrieval_context)

            context_parts.append(
                f"POLICY: {policy_name}\n{context_block}"
            )
        except Exception as e:
            logger.warning(f"Failed to build context for policy {policy_id}: {e}")
            continue

    if context_parts:
        return "POLICY CONTEXT:\n" + "\n\n---\n\n".join(context_parts)
    return ""


def _build_chat_history(state: AgentState) -> str:
    """Format chat history for the prompt."""
    history = state.get("chat_history", [])
    if not history:
        return ""

    recent = history[-5:]  # Last 5 messages
    lines = ["CHAT HISTORY:"]
    for msg in recent:
        role = msg.get("role", "user").upper()
        content = msg.get("content", "")[:300]
        lines.append(f"  {role}: {content}")
    return "\n".join(lines)


async def fallback_node(state: AgentState) -> Dict[str, Any]:
    """
    Regenerate the answer with full context when verification fails.

    Uses Gemini 2.5 Pro for high-quality reasoning.
    Gets original question, missing aspects, policy data, and chat history.

    Args:
        state: Current agent state with verification results

    Returns:
        Dict with regenerated response and fallback metadata
    """
    try:
        question = state.get("question", "")
        missing_aspects = state.get("missing_aspects", [])
        verification_reasoning = state.get("verification_reasoning", "")
        suggested_classification = state.get("suggested_classification")

        logger.info(
            f"Fallback node: regenerating for '{question[:80]}...' "
            f"missing={missing_aspects}"
        )

        # Build context components
        policy_context = _build_policy_context(state)
        chat_history = _build_chat_history(state)

        # Build suggested classification note
        suggested_note = ""
        if suggested_classification:
            suggested_note = (
                f"- Suggested correct classification: {suggested_classification}"
            )

        # Format the fallback prompt
        prompt = FALLBACK_PROMPT.format(
            question=question,
            missing_aspects=", ".join(missing_aspects) if missing_aspects else "None identified",
            verification_reasoning=verification_reasoning or "Answer did not adequately address the question",
            suggested_classification_note=suggested_note,
            policy_context=policy_context or "No specific policy selected.",
            chat_history=chat_history,
        )

        # Call Gemini 2.5 Pro
        client = _get_client()
        gemini_response = client.models.generate_content(
            model="gemini-2.5-pro",
            contents=prompt,
            config={
                "temperature": 0.7,
                "max_output_tokens": 3000,
            },
        )

        response_text = gemini_response.text.strip()

        # Format to HTML
        response_html = format_gemini_response(response_text)

        logger.info("Fallback node completed successfully")

        return {
            "response": response_html,
            "is_fallback": True,
            "node_executed": "fallback_node",
            "error": None,
        }

    except Exception as e:
        logger.error(f"Error in fallback_node: {e}", exc_info=True)
        # On failure, keep the original response rather than returning an error
        return {
            "is_fallback": True,
            "node_executed": "fallback_node",
            "error": f"Fallback generation failed: {str(e)}",
        }
