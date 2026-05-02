"""
General concept node for handling GENERAL_CONCEPT intent.

This node wraps the existing GeneralQAHandler to answer
questions about insurance concepts, definitions, and general info.
"""

import logging
from typing import Dict, Any

from langgraph.state import AgentState

logger = logging.getLogger(__name__)

# Check if custom prompts are being used
try:
    from backend.prompt_manager import is_custom as _is_custom_prompt
except ImportError:
    def _is_custom_prompt(name): return False

# Lazy-loaded handler instance
_handler = None


def _get_handler():
    """Get or create the GeneralQAHandler instance."""
    global _handler
    if _handler is None:
        from backend.general_qa import GeneralQAHandler
        _handler = GeneralQAHandler()
    return _handler


async def general_node(state: AgentState) -> Dict[str, Any]:
    """
    Handle GENERAL_CONCEPT questions about insurance concepts.

    Wraps the existing GeneralQAHandler which provides:
    - Semantic matching against predefined Q&A categories
    - Gemini Pro fallback for complex questions
    - Follow-up question suggestions

    Args:
        state: Current agent state with question and chat_history

    Returns:
        Dict with response, follow_up_questions, node_executed, error
    """
    try:
        handler = _get_handler()

        logger.info(f"General node processing: '{state['question'][:80]}...'")

        # Call the existing handler
        result = await handler.answer_general_question(
            question=state['question'],
            chat_history=state.get('chat_history', [])
        )

        # Extract follow-up questions
        follow_ups = []
        if result.get("follow_up_question"):
            follow_ups = [result["follow_up_question"]]

        # Check for success
        if not result.get("success", True):
            logger.warning(f"General handler returned error: {result.get('error')}")
            return {
                "response": result.get("response", "I'm sorry, I couldn't process your question."),
                "follow_up_questions": follow_ups,
                "node_executed": "general_node",
                "error": result.get("error")
            }

        logger.info(f"General node completed, source: {result.get('source', 'unknown')}")

        # Update prompt_info with handler prompt status
        prompt_info = state.get("prompt_info", {})
        is_custom = _is_custom_prompt("GENERAL_QA_PROMPT")
        prompt_info["handler_prompt"] = "CUSTOM" if is_custom else "default"

        return {
            "response": result.get("response", ""),
            "follow_up_questions": follow_ups,
            "node_executed": "general_node",
            "error": None,
            "prompt_info": prompt_info
        }

    except Exception as e:
        logger.error(f"Error in general_node: {str(e)}", exc_info=True)
        return {
            "response": "I'm sorry, I encountered an error processing your question. Please try again.",
            "follow_up_questions": [],
            "node_executed": "general_node",
            "error": str(e)
        }
