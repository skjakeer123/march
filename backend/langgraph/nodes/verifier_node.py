"""
Verifier node for checking answer-question alignment (v3).

Uses Gemini 2.0 Flash to verify that the generated answer
actually addresses the user's question. Fail-open: if verification
fails to run, the answer passes through unchanged.
"""

import os
import json
import logging
from typing import Dict, Any

import google.generativeai as genai   
from dotenv import load_dotenv

from langgraph.state import AgentState
from backend.prompts import VERIFIER_PROMPT
from backend.utils import strip_html_tags

load_dotenv()

logger = logging.getLogger(__name__)

# Lazy-loaded Gemini client
_client = None


def _get_client():
    """Get or create the Gemini client."""
    global _client
    if _client is None:
        _client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    return _client


async def verifier_node(state: AgentState) -> Dict[str, Any]:
    """
    Verify that the generated answer addresses the user's question.

    Uses Gemini 2.0 Flash for fast, cheap verification.
    Stashes original response in state for potential fallback use.
    Fail-open: defaults to verification_passed=True on any error.

    Args:
        state: Current agent state with response and question

    Returns:
        Dict with verification fields
    """
    try:
        response_text = state.get("response", "") or ""
        question = state.get("question", "")
        classification = state.get("classification", "UNKNOWN")
        node_executed = state.get("node_executed", "")

        # Stash original response for fallback
        original_response = response_text
        original_node = node_executed

        # Strip HTML and truncate for token efficiency
        plain_answer = strip_html_tags(response_text)
        if len(plain_answer) > 1500:
            plain_answer = plain_answer[:1500] + "..."

        # Skip verification if there's no meaningful response
        if not plain_answer or len(plain_answer.strip()) < 10:
            logger.info("Verifier: skipping - no meaningful response to verify")
            return {
                "verification_passed": True,
                "verification_reasoning": "No response to verify",
                "verification_score": 1.0,
                "missing_aspects": [],
                "detected_misclassification": False,
                "suggested_classification": None,
                "original_response": original_response,
                "original_node_executed": original_node,
            }

        # Build verification prompt
        prompt = VERIFIER_PROMPT.format(
            question=question,
            classification=classification,
            answer_text=plain_answer,
        )

        logger.info(f"Verifier: checking answer for '{question[:80]}...'")

        # Call Gemini 2.0 Flash
        client = _get_client()
        gemini_response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt,
            config={
                "temperature": 0.0,
                "max_output_tokens": 200,
            },
        )

        raw_text = gemini_response.text.strip()

        # Clean JSON from markdown fences if present
        if raw_text.startswith("```"):
            raw_text = raw_text.split("\n", 1)[-1]
            if raw_text.endswith("```"):
                raw_text = raw_text[:-3].strip()

        result = json.loads(raw_text)

        verdict = result.get("verdict", "PASS")
        alignment_score = float(result.get("alignment_score", 1.0))
        missing_aspects = result.get("missing_aspects", [])
        is_misclassified = bool(result.get("is_misclassified", False))
        suggested = result.get("suggested_classification")
        reasoning = result.get("reasoning", "")

        # PASS threshold: score >= 0.6 AND verdict == "PASS"
        passed = alignment_score >= 0.6 and verdict == "PASS"

        logger.info(
            f"Verifier result: verdict={verdict}, score={alignment_score}, "
            f"passed={passed}, misclassified={is_misclassified}"
        )

        return {
            "verification_passed": passed,
            "verification_reasoning": reasoning,
            "verification_score": alignment_score,
            "missing_aspects": missing_aspects if not passed else [],
            "detected_misclassification": is_misclassified,
            "suggested_classification": suggested if is_misclassified else None,
            "original_response": original_response,
            "original_node_executed": original_node,
        }

    except Exception as e:
        # Fail-open: if verification itself fails, let the answer through
        logger.warning(f"Verifier failed (fail-open, passing through): {e}")
        return {
            "verification_passed": True,
            "verification_reasoning": f"Verification error (fail-open): {str(e)}",
            "verification_score": 1.0,
            "missing_aspects": [],
            "detected_misclassification": False,
            "suggested_classification": None,
            "original_response": state.get("response", ""),
            "original_node_executed": state.get("node_executed", ""),
        }
