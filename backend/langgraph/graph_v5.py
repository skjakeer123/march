"""
LangGraph v5 StateGraph with multi-agent orchestrator.

Graph Structure:
    START
      |
      v
    orchestrator
      |
  +---+---+---+
  |       |   |
  v       v   v
 UNCLEAR SIMPLE COMPLEX
  |       |      |
  v       v      v
 END   verifier  synthesizer
          |         |
       PASS?     verifier
       / \\        |
      v   v    PASS?
    END fallback / \\
          |     v   v
          v   END fallback
         END        |
                    v
                   END

The orchestrator handles all routing internally (calling specialist
node functions directly with mini-states), so the graph is simpler
than V4 — no router/clarifier/specialist nodes in the graph itself.
"""

import logging
from typing import Optional

from langgraph.graph import StateGraph, END

from langgraph.state import AgentState   
from nodes.orchestrator_node import orchestrator_node
from nodes.synthesizer_node import synthesizer_node
from nodes.verifier_node import verifier_node
from nodes.fallback_node import fallback_node

logger = logging.getLogger(__name__)

# Singleton compiled graph
_compiled_graph_v5 = None


def _route_after_orchestrator(state: AgentState) -> str:
    """
    Route based on orchestrator decision.

    - UNCLEAR: go to END (response has clarification)
    - SIMPLE: go to verifier (response already set by orchestrator)
    - COMPLEX: go to synthesizer (sub_answers need merging)
    """
    decision = state.get("orchestrator_decision")

    if decision == "UNCLEAR":
        return "end"
    elif decision == "COMPLEX":
        return "synthesizer"
    else:
        # SIMPLE or fallback — response is already set, verify it
        response = state.get("response")
        if response:
            return "verifier"
        # If orchestrator fallback didn't produce a response, end
        return "end"


def _route_after_verification(state: AgentState) -> str:
    """Route after verification: END if passed, fallback if failed."""
    if state.get("verification_passed", True):
        return "end"
    return "fallback"


def create_insurance_graph_v5() -> StateGraph:
    """
    Build the v5 LangGraph with orchestrator + synthesizer + verifier + fallback.

    Returns:
        Compiled StateGraph ready for invocation
    """
    logger.info("Creating insurance LangGraph v5...")

    workflow = StateGraph(AgentState)

    # Add all nodes
    workflow.add_node("orchestrator", orchestrator_node)
    workflow.add_node("synthesizer", synthesizer_node)
    workflow.add_node("verifier", verifier_node)
    workflow.add_node("fallback", fallback_node)

    # Entry point
    workflow.set_entry_point("orchestrator")

    # Orchestrator -> route based on decision
    workflow.add_conditional_edges(
        "orchestrator",
        _route_after_orchestrator,
        {
            "end": END,             # UNCLEAR: return clarification
            "synthesizer": "synthesizer",  # COMPLEX: merge sub-answers
            "verifier": "verifier",        # SIMPLE: verify directly
        },
    )

    # Synthesizer -> verifier (always verify synthesized response)
    workflow.add_edge("synthesizer", "verifier")

    # Verifier -> END (if passed) or -> fallback (if failed)
    workflow.add_conditional_edges(
        "verifier",
        _route_after_verification,
        {
            "end": END,
            "fallback": "fallback",
        },
    )

    # Fallback -> END
    workflow.add_edge("fallback", END)

    logger.info("Insurance LangGraph v5 created successfully")

    return workflow.compile()


def get_compiled_graph_v5():
    """
    Get the singleton compiled v5 graph instance.

    Creates the graph on first call, then returns the cached instance.
    """
    global _compiled_graph_v5
    if _compiled_graph_v5 is None:
        _compiled_graph_v5 = create_insurance_graph_v5()
    return _compiled_graph_v5


def reset_graph_v5():
    """Reset the compiled v5 graph (useful for testing)."""
    global _compiled_graph_v5
    _compiled_graph_v5 = None
    logger.info("LangGraph v5 reset")
