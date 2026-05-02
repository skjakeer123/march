"""
Comparison node for handling COMPARISON intent.

This node wraps the existing ComparisonService to handle
multi-policy comparison questions.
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

# Lazy-loaded service instance
_service = None


def _get_service():
    """Get or create the ComparisonService instance."""
    global _service
    if _service is None:
        from backend.comparison_service import ComparisonService
        _service = ComparisonService()
    return _service


async def comparison_node(state: AgentState) -> Dict[str, Any]:
    """
    Handle COMPARISON questions for 2+ selected policies.

    Wraps the existing ComparisonService which provides:
    - Parallel individual policy analysis
    - Synthesis comparison generation
    - Side-by-side HTML formatting

    Args:
        state: Current agent state with question, selected_policies, chat_history

    Returns:
        Dict with response, individual_answers, node_executed, error
    """
    try:
        policies = state.get('selected_policies', [])
        full_policies = state.get('full_policies', [])

        # Check if router identified a question about an unselected policy
        policy_target = state.get('policy_target', 'SELECTED')
        target_policy_name = state.get('target_policy_name')

        if policy_target == 'UNSELECTED' and target_policy_name:
            logger.info(f"Comparison node: Router detected unselected policy '{target_policy_name}'")
            notice_html = (
                f'<div style="background: #fff7ed; border-left: 4px solid #f97316; '
                f'padding: 12px 16px; margin-bottom: 16px; border-radius: 4px; color: #9a3412;">'
                f'<strong>Policy Not Selected</strong><br/>'
                f'You mentioned <strong>{target_policy_name}</strong>, which is not in your '
                f'currently selected policies. Please add it from the policy listing to include it '
                f'in the comparison.'
                f'</div>'
            )
            return {
                "response": notice_html,
                "follow_up_questions": [
                    "Compare my currently selected policies instead",
                    "What are the key differences between my selected policies?"
                ],
                "individual_answers": None,
                "node_executed": "comparison_node/unselected_policy",
                "error": None
            }

        # Validate that we have at least 2 policies
        if not policies or len(policies) < 2:
            logger.warning(f"Comparison node called with {len(policies) if policies else 0} policies")
            return {
                "response": "Please select at least 2 policies to compare. You can select policies from the policy listing page.",
                "follow_up_questions": [
                    "Would you like me to help you find policies to compare?",
                    "What features are you looking to compare?"
                ],
                "node_executed": "comparison_node",
                "error": "Not enough policies for comparison",
                "open_policy_features": True
            }

        logger.info(f"Comparison node comparing {len(policies)} policies: '{state['question'][:60]}...'")

        service = _get_service()

        # Use full_policies if available, otherwise use selected_policies
        policies_to_compare = full_policies if full_policies else policies

        result = await service.compare_policies(
            question=state['question'],
            policies=policies_to_compare,
            chat_history=state.get('chat_history', [])
        )

        if not result.get("success"):
            return {
                "response": result.get("error", "Error comparing policies"),
                "follow_up_questions": [],
                "individual_answers": None,
                "node_executed": "comparison_node",
                "error": result.get("error")
            }

        logger.info(f"Comparison node completed, type: {result.get('comparison_type')}")

        # Update prompt_info with handler prompt status
        prompt_info = state.get("prompt_info", {})
        is_custom = _is_custom_prompt("COMPARISON_SYNTHESIS_PROMPT")
        prompt_info["handler_prompt"] = "CUSTOM" if is_custom else "default"

        return {
            "response": result.get("response", ""),
            "follow_up_questions": [],
            "individual_answers": result.get("individual_answers"),
            "node_executed": "comparison_node",
            "error": None,
            "prompt_info": prompt_info
        }

    except Exception as e:
        logger.error(f"Error in comparison_node: {str(e)}", exc_info=True)
        return {
            "response": "I'm sorry, I encountered an error comparing the policies. Please try again.",
            "follow_up_questions": [],
            "individual_answers": None,
            "node_executed": "comparison_node",
            "error": str(e)
        }
