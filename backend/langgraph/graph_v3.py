"""
LangGraph v3 StateGraph with answer verification and fallback.

Extends the v2 graph by adding a verifier node after processing nodes
and a fallback node for when verification fails. Guaranteed termination:
fallback goes directly to END without re-verification.

Graph Structure:
    START
      |
      v
    router
      |
  +---+---+
  |   |   |
  v   v   v
 gen spec comp
  |   |   |
  +---+---+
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

logger = logging.getLogger(__name__)

# Singleton compiled graph
_compiled_graph_v3 = None


def _route_after_verification(state: AgentState) -> str:
    """
    Route after verification: END if passed, fallback if failed.
    """
    if state.get("verification_passed", True):
        return "end"
    return "fallback"


def create_insurance_graph_v3() -> StateGraph:
    """
    Build the v3 LangGraph with verifier + fallback nodes.

    Returns:
        Compiled StateGraph ready for invocation
    """
    logger.info("Creating insurance LangGraph v3...")

    workflow = StateGraph(AgentState)

    # Add all nodes (same processing nodes as v2, plus verifier + fallback)
    workflow.add_node("router", router_node)
    workflow.add_node("general", general_node)
    workflow.add_node("specific_fact", specific_fact_node)
    workflow.add_node("comparison", comparison_node)
    workflow.add_node("verifier", verifier_node)
    workflow.add_node("fallback", fallback_node)

    # Entry point
    workflow.set_entry_point("router")

    # Router → processing nodes (same as v2)
    workflow.add_conditional_edges(
        "router",
        route_by_classification,
        {
            "general": "general",
            "specific_fact": "specific_fact",
            "comparison": "comparison",
        },
    )

    # Processing nodes → verifier (instead of END)
    workflow.add_edge("general", "verifier")
    workflow.add_edge("specific_fact", "verifier")
    workflow.add_edge("comparison", "verifier")

    # Verifier → END (if passed) or → fallback (if failed)
    workflow.add_conditional_edges(
        "verifier",
        _route_after_verification,
        {
            "end": END,
            "fallback": "fallback",
        },
    )

    # Fallback → END (hard stop, no loop)
    workflow.add_edge("fallback", END)

    logger.info("Insurance LangGraph v3 created successfully")

    return workflow.compile()


def get_compiled_graph_v3():
    """
    Get the singleton compiled v3 graph instance.

    Creates the graph on first call, then returns the cached instance.
    """
    global _compiled_graph_v3
    if _compiled_graph_v3 is None:
        _compiled_graph_v3 = create_insurance_graph_v3()
    return _compiled_graph_v3


def reset_graph_v3():
    """Reset the compiled v3 graph (useful for testing)."""
    global _compiled_graph_v3
    _compiled_graph_v3 = None
    logger.info("LangGraph v3 reset")
