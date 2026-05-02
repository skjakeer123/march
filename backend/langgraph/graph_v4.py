"""
LangGraph v4 StateGraph with clarification nodes for vague questions.

Extends v3 by adding clarifier nodes in the specific_fact and comparison
paths. When a question is vague, the clarifier either rephrases (looping
back to the router, max 1 retry) or asks the user to clarify.

Graph Structure:
    START
      |
      v
    router
      |
  +---+---+
  |   |   |
  v   v   v
 gen  sf  comp
  |   |     |
  |   v     v
  | sf_clar comp_clar
  |   |       |
  | route?  route?
  | /    \  /     \\
  |NONE  ASK NONE  ASK
  | |    |    |     |
  | v    v    v     v
  | sf  END  comp  END
  | |         |
  +--+---+---+
       |
       v
    verifier
       |
   PASS? --yes--> END
       |
      no
       |
       v
    fallback --> END

Clarifier REPHRASE outcome:
  sf_clarifier/comp_clarifier -> router (with retry_count incremented)
  On 2nd pass, clarifiers are skipped (retry_count > 0).
"""

import logging
from typing import Optional

from langgraph.graph import StateGraph, END
from langgraph.state import AgentState   
fromrouter import router_node, route_by_classification
fromnodes.general_node import general_node
fromnodes.specific_fact_node import specific_fact_node
fromnodes.comparison_node import comparison_node
fromnodes.verifier_node import verifier_node
fromnodes.fallback_node import fallback_node
fromnodes.specific_fact_clarifier_node import specific_fact_clarifier_node
fromnodes.comparison_clarifier_node import comparison_clarifier_node

logger = logging.getLogger(__name__)

# Singleton compiled graph
_compiled_graph_v4 = None


def _route_after_sf_clarifier(state: AgentState) -> str:
    """
    Route after specific_fact clarifier assessment.

    - REPHRASE: loop back to router (with updated question)
    - ASK_USER: go to END (response has suggested questions)
    - NONE: proceed to specific_fact processing
    """
    action = state.get("clarification_action", "NONE")
    if action == "REPHRASE":
        return "router"
    elif action == "ASK_USER":
        return "end"
    else:
        return "specific_fact"


def _route_after_comp_clarifier(state: AgentState) -> str:
    """
    Route after comparison clarifier assessment.

    - REPHRASE: loop back to router (with updated question)
    - ASK_USER: go to END (response has suggested questions)
    - NONE: proceed to comparison processing
    """
    action = state.get("clarification_action", "NONE")
    if action == "REPHRASE":
        return "router"
    elif action == "ASK_USER":
        return "end"
    else:
        return "comparison"


def _route_after_verification(state: AgentState) -> str:
    """
    Route after verification: END if passed, fallback if failed.
    """
    if state.get("verification_passed", True):
        return "end"
    return "fallback"


def create_insurance_graph_v4() -> StateGraph:
    """
    Build the v4 LangGraph with clarifier + verifier + fallback nodes.

    Returns:
        Compiled StateGraph ready for invocation
    """
    logger.info("Creating insurance LangGraph v4...")

    workflow = StateGraph(AgentState)

    # Add all nodes
    workflow.add_node("router", router_node)
    workflow.add_node("general", general_node)
    workflow.add_node("sf_clarifier", specific_fact_clarifier_node)
    workflow.add_node("specific_fact", specific_fact_node)
    workflow.add_node("comp_clarifier", comparison_clarifier_node)
    workflow.add_node("comparison", comparison_node)
    workflow.add_node("verifier", verifier_node)
    workflow.add_node("fallback", fallback_node)

    # Entry point
    workflow.set_entry_point("router")

    # Router -> processing paths
    # GENERAL goes straight to general node
    # SPECIFIC_FACT goes to clarifier first
    # COMPARISON goes to clarifier first
    workflow.add_conditional_edges(
        "router",
        route_by_classification,
        {
            "general": "general",
            "specific_fact": "sf_clarifier",
            "comparison": "comp_clarifier",
        },
    )

    # Specific fact clarifier -> route based on assessment
    workflow.add_conditional_edges(
        "sf_clarifier",
        _route_after_sf_clarifier,
        {
            "router": "router",       # REPHRASE: loop back
            "end": END,               # ASK_USER: return suggestions
            "specific_fact": "specific_fact",  # NONE: proceed normally
        },
    )

    # Comparison clarifier -> route based on assessment
    workflow.add_conditional_edges(
        "comp_clarifier",
        _route_after_comp_clarifier,
        {
            "router": "router",       # REPHRASE: loop back
            "end": END,               # ASK_USER: return suggestions
            "comparison": "comparison",  # NONE: proceed normally
        },
    )

    # Processing nodes -> verifier
    workflow.add_edge("general", "verifier")
    workflow.add_edge("specific_fact", "verifier")
    workflow.add_edge("comparison", "verifier")

    # Verifier -> END (if passed) or -> fallback (if failed)
    workflow.add_conditional_edges(
        "verifier",
        _route_after_verification,
        {
            "end": END,
            "fallback": "fallback",
        },
    )

    # Fallback -> END (hard stop, no loop)
    workflow.add_edge("fallback", END)

    logger.info("Insurance LangGraph v4 created successfully")

    return workflow.compile()


def get_compiled_graph_v4():
    """
    Get the singleton compiled v4 graph instance.

    Creates the graph on first call, then returns the cached instance.
    """
    global _compiled_graph_v4
    if _compiled_graph_v4 is None:
        _compiled_graph_v4 = create_insurance_graph_v4()
    return _compiled_graph_v4


def reset_graph_v4():
    """Reset the compiled v4 graph (useful for testing)."""
    global _compiled_graph_v4
    _compiled_graph_v4 = None
    logger.info("LangGraph v4 reset")
