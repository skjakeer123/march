"""
LangGraph StateGraph construction for the insurance chatbot.

This module builds and compiles the graph that routes user questions
through the appropriate processing nodes based on intent classification.
"""

import logging
from typing import Optional
import langgraph as lg
  
from langgraph.state import AgentState   
from langgraph.router import router_node, route_by_classification   
from langgraph.nodes.general_node import general_node   
from nodes.specific_fact_node import specific_fact_node
from nodes.comparison_node import comparison_node

logger = logging.getLogger(__name__)

# Singleton compiled graph
_compiled_graph = None


def create_insurance_graph() -> StateGraph:
    """
    Build the LangGraph StateGraph for insurance question handling.

    Graph Structure:
        START
          │
          v
        router (Gemini Flash 2.0)
          │
    ┌─────┼─────┐
    │     │     │
    v     v     v
  general specific comparison
    │     │     │
    └─────┴─────┘
          │
          v
         END

    Returns:
        Compiled StateGraph ready for invocation
    """
    logger.info("Creating insurance LangGraph...")

    # Initialize the graph with state schema
    workflow = StateGraph(AgentState)

    # Add nodes
    workflow.add_node("router", router_node)
    workflow.add_node("general", general_node)
    workflow.add_node("specific_fact", specific_fact_node)
    workflow.add_node("comparison", comparison_node)

    # Set entry point
    workflow.set_entry_point("router")

    # Add conditional edges from router to processing nodes
    workflow.add_conditional_edges(
        "router",
        route_by_classification,
        {
            "general": "general",
            "specific_fact": "specific_fact",
            "comparison": "comparison"
        }
    )

    # All processing nodes end the graph
    workflow.add_edge("general", END)
    workflow.add_edge("specific_fact", END)
    workflow.add_edge("comparison", END)

    logger.info("Insurance LangGraph created successfully")

    # Compile and return
    return workflow.compile()


def get_compiled_graph():
    """
    Get the singleton compiled graph instance.

    Creates the graph on first call, then returns the cached instance.
    Thread-safe for concurrent access.

    Returns:
        Compiled StateGraph
    """
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = create_insurance_graph()
    return _compiled_graph


def reset_graph():
    """
    Reset the compiled graph (useful for testing or reconfiguration).
    """
    global _compiled_graph
    _compiled_graph = None
    logger.info("LangGraph reset")


async def invoke_graph(
    question: str,
    selected_policies: list = None,
    chat_history: list = None,
    user_id: str = None,
    full_policies: list = None
) -> AgentState:
    """
    Convenience function to invoke the graph with an initial state.

    Args:
        question: The user's question
        selected_policies: List of PolicyInfo dicts with id, name, provider
        chat_history: Previous conversation messages
        user_id: Optional user identifier
        full_policies: Full policy data from database

    Returns:
        Final AgentState after graph execution
    """
    from state import create_initial_state

    initial_state = create_initial_state(
        question=question,
        selected_policies=selected_policies or [],
        chat_history=chat_history or [],
        user_id=user_id,
        full_policies=full_policies or []
    )

    graph = get_compiled_graph()
    final_state = await graph.ainvoke(initial_state)

    return final_state
