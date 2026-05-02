"""
Specific fact clarifier node for handling vague SPECIFIC_FACT questions.

This node is a peer route alongside DB_QUERY and POLICY_ANALYSIS in
the specific_fact sub-routing. When the sub-router detects a vague
question, it routes here instead of processing blindly.

Outcomes:
  - REPHRASE: Auto-rephrase from chat history, loop back to router
  - ASK_USER: Return clickable suggested questions to the user
  - NONE: Question is clear, should not have been routed here (pass through)
"""

import os
import json
import logging
from typing import Dict, Any

import google.generativeai as genai   

from langgraph.state import AgentState
from backend.prompts import (
    SPECIFIC_FACT_CLARIFICATION_PROMPT,
    CLARIFICATION_ASK_USER_TEMPLATE,
)

logger = logging.getLogger(__name__)


def _get_prompt_manager():
    """Lazy import to avoid circular dependency."""
    from backend.prompt_manager import is_custom, get_prompt, log_prompt_sent
    return is_custom, get_prompt, log_prompt_sent

def _get_effective_prompt():
    """Get the clarification prompt (custom if set, else default)."""
    try:
        is_custom, get_prompt, _ = _get_prompt_manager()
        if is_custom("SPECIFIC_FACT_CLARIFICATION_PROMPT"):
            return get_prompt("SPECIFIC_FACT_CLARIFICATION_PROMPT")
    except Exception:
        pass
    return SPECIFIC_FACT_CLARIFICATION_PROMPT

def _log_prompt(prompt_text, is_custom_flag):
    """Log the prompt for live debugging."""
    try:
        _, _, log_prompt_sent = _get_prompt_manager()
        log_prompt_sent("SPECIFIC_FACT_CLARIFICATION_PROMPT", "gemini-2.0-flash", prompt_text, is_custom_flag)
    except Exception:
        pass

_genai_client = None


def _get_genai_client():
    """Get or create the Google GenAI client."""
    global _genai_client
    if _genai_client is None:
        api_key = os.getenv('GOOGLE_API_KEY')
        if not api_key:
            raise ValueError("GOOGLE_API_KEY not set")
        _genai_client = genai.Client(api_key=api_key)
    return _genai_client


def _format_chat_history(chat_history: list, limit: int = 5) -> str:
    """Format recent chat history for the prompt."""
    if not chat_history:
        return "No previous messages."
    recent = chat_history[-limit:]
    lines = []
    for msg in recent:
        role = msg.get('role', msg.get('sender', 'user'))
        content = msg.get('content', msg.get('text', ''))
        lines.append(f"{role}: {content[:200]}")
    return "\n".join(lines)


async def specific_fact_clarifier_node(state: AgentState) -> Dict[str, Any]:
    """
    Assess whether a SPECIFIC_FACT question needs clarification.

    If the question is vague:
      - Try to rephrase using chat history (action=REPHRASE)
      - Or ask the user with suggested questions (action=ASK_USER)

    If the question is clear (action=NONE), this node is a no-op
    and the graph should route to normal specific_fact processing.

    Args:
        state: Current agent state

    Returns:
        Dict with clarification fields set in state
    """
    try:
        question = state['question']
        selected_policies = state.get('selected_policies', [])
        chat_history = state.get('chat_history', [])
        retry_count = state.get('retry_count', 0)

        # Skip clarification on retry (max 1 loop)
        if retry_count > 0:
            logger.info("[SF_CLARIFIER] Skipping clarification on retry pass")
            return {
                "clarification_action": "NONE",
                "clarification_reasoning": "Skipped: retry pass",
            }

        client = _get_genai_client()

        policy_names = [p.get('name', 'Unknown') for p in selected_policies[:5]]
        policies_str = ", ".join(policy_names) if policy_names else "None"
        history_str = _format_chat_history(chat_history)

        prompt_template = _get_effective_prompt()
        prompt = prompt_template.format(
            question=question,
            selected_policies=policies_str,
            num_policies=len(selected_policies),
            chat_history=history_str,
        )

        try:
            is_custom_fn, _, _ = _get_prompt_manager()
            _log_prompt(prompt, is_custom_fn("SPECIFIC_FACT_CLARIFICATION_PROMPT"))
        except Exception:
            pass

        logger.info(f"[SF_CLARIFIER] Assessing: '{question[:80]}...'")

        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt,
            config=genai.types.GenerateContentConfig(
                temperature=0.1,
                max_output_tokens=400,
            ),
        )

        response_text = response.text.strip()

        # Strip markdown fences
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0].strip()
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0].strip()

        parsed = json.loads(response_text)
        action = parsed.get("action", "NONE")
        reasoning = parsed.get("reasoning", "")
        rephrased = parsed.get("rephrased_question")
        suggestions = parsed.get("suggested_questions", [])

        logger.info(f"[SF_CLARIFIER] Action: {action}, Reasoning: {reasoning[:60]}")

        if action == "REPHRASE" and rephrased:
            return {
                "clarification_action": "REPHRASE",
                "clarification_reasoning": reasoning,
                "rephrased_question": rephrased,
                "question": rephrased,  # Replace the question for re-routing
                "retry_count": retry_count + 1,
                "node_executed": "specific_fact_clarifier/rephrase",
            }

        elif action == "ASK_USER" and suggestions:
            # Build a user-facing response with clickable suggestions
            ask_response = CLARIFICATION_ASK_USER_TEMPLATE
            return {
                "clarification_action": "ASK_USER",
                "clarification_reasoning": reasoning,
                "suggested_questions": suggestions[:3],
                "is_clarification": True,
                "response": ask_response,
                "follow_up_questions": suggestions[:3],
                "node_executed": "specific_fact_clarifier/ask_user",
            }

        else:
            # NONE — question is clear
            return {
                "clarification_action": "NONE",
                "clarification_reasoning": reasoning or "Question is clear",
            }

    except json.JSONDecodeError as e:
        logger.warning(f"[SF_CLARIFIER] JSON parse error: {e}, treating as clear")
        return {
            "clarification_action": "NONE",
            "clarification_reasoning": f"Parse error fallback: {e}",
        }
    except Exception as e:
        logger.error(f"[SF_CLARIFIER] Error: {e}", exc_info=True)
        # Fail open: treat as clear question
        return {
            "clarification_action": "NONE",
            "clarification_reasoning": f"Error fallback: {e}",
        }
