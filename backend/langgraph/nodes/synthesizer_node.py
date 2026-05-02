"""
Synthesizer node for V5 multi-agent orchestration.

Only runs on the COMPLEX path. Calls gemini-2.5-pro to merge
sub-answers into one coherent response. Handles failed sub-answers gracefully.
"""

import os
import logging
from typing import Dict, Any, List

import google.generativeai as genai   

from langgraph.state import AgentState
from backend.prompts import SYNTHESIZER_PROMPT
from backend.utils import format_gemini_response, strip_html_tags

logger = logging.getLogger(__name__)

# Lazy-loaded Gemini client
_client = None


def _get_client():
    """Get or create the Gemini client."""
    global _client
    if _client is None:
        api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_API_KEY or GEMINI_API_KEY must be set")
        _client = genai.Client(api_key=api_key)
    return _client


def _build_sub_answers_block(sub_answers: List[Dict[str, Any]]) -> str:
    """Format sub-answers for the synthesis prompt."""
    if not sub_answers:
        return "No sub-answers available."

    parts = []
    for ans in sub_answers:
        sub_id = ans.get("id", "?")
        question = ans.get("question", "Unknown question")
        route = ans.get("route", "UNKNOWN")
        success = ans.get("success", False)
        response = ans.get("response", "")

        if success and response:
            # Strip HTML for cleaner synthesis input
            plain_response = strip_html_tags(response)
            # Truncate very long responses
            if len(plain_response) > 1500:
                plain_response = plain_response[:1500] + "..."
            parts.append(
                f"### Sub-Question #{sub_id} ({route})\n"
                f"Q: {question}\n"
                f"A: {plain_response}"
            )
        else:
            error = ans.get("error", "Unknown error")
            parts.append(
                f"### Sub-Question #{sub_id} ({route})\n"
                f"Q: {question}\n"
                f"A: [FAILED - {error}]"
            )

    return "\n\n".join(parts)


async def synthesizer_node(state: AgentState) -> Dict[str, Any]:
    """
    Synthesize sub-answers into a unified response for COMPLEX questions.

    Only called when orchestrator_decision == "COMPLEX".
    If all sub-answers failed, returns an error message.
    If only some failed, synthesizes available answers and notes gaps.

    Args:
        state: Agent state with sub_answers from orchestrator

    Returns:
        Dict with synthesized response and metadata
    """
    try:
        question = state.get("question", "")
        sub_answers = state.get("sub_answers", [])

        logger.info(
            f"[SYNTHESIZER] Synthesizing {len(sub_answers)} sub-answers "
            f"for: '{question[:60]}...'"
        )

        # Check if we have any successful sub-answers
        successful = [a for a in sub_answers if a.get("success")]

        if not successful:
            logger.warning("[SYNTHESIZER] All sub-answers failed")
            return {
                "response": (
                    "I'm sorry, I wasn't able to fully process your compound question. "
                    "Please try breaking it into separate questions for better results."
                ),
                "synthesis_response": None,
                "node_executed": "synthesizer_node/all_failed",
                "error": "All sub-questions failed",
            }

        # If only one successful answer, use it directly (no need for synthesis)
        if len(successful) == 1:
            logger.info("[SYNTHESIZER] Only 1 successful sub-answer, passing through")
            response = successful[0].get("response", "")
            return {
                "response": response,
                "synthesis_response": response,
                "node_executed": "synthesizer_node/passthrough",
                "error": None,
            }

        # Build the synthesis prompt
        sub_answers_block = _build_sub_answers_block(sub_answers)
        prompt = SYNTHESIZER_PROMPT.format(
            question=question,
            sub_answers_block=sub_answers_block,
        )

        # Call Gemini 2.5 Pro for synthesis
        client = _get_client()
        gemini_response = client.models.generate_content(
            model="gemini-2.5-pro",
            contents=prompt,
            config=genai.types.GenerateContentConfig(
                temperature=0.7,
                max_output_tokens=2000,
            ),
        )

        synthesis_text = gemini_response.text.strip()

        # Format to HTML
        response_html = format_gemini_response(synthesis_text)

        logger.info(
            f"[SYNTHESIZER] Synthesis completed: "
            f"{len(successful)}/{len(sub_answers)} sub-answers used"
        )

        return {
            "response": response_html,
            "synthesis_response": synthesis_text,
            "node_executed": "synthesizer_node",
            "error": None,
        }

    except Exception as e:
        logger.error(f"[SYNTHESIZER] Error: {e}", exc_info=True)

        # Fallback: concatenate successful sub-answers
        sub_answers = state.get("sub_answers", [])
        successful = [a for a in sub_answers if a.get("success") and a.get("response")]

        if successful:
            fallback_parts = []
            for ans in successful:
                fallback_parts.append(ans["response"])
            fallback_response = "<hr>".join(fallback_parts)

            return {
                "response": fallback_response,
                "synthesis_response": None,
                "node_executed": "synthesizer_node/fallback_concat",
                "error": f"Synthesis failed, concatenated sub-answers: {str(e)}",
            }

        return {
            "response": "I'm sorry, I encountered an error synthesizing the answer. Please try again.",
            "synthesis_response": None,
            "node_executed": "synthesizer_node/error",
            "error": str(e),
        }
