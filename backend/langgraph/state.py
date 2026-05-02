"""
State definitions for the LangGraph insurance chatbot.

This module defines the AgentState TypedDict that flows through
the LangGraph nodes, carrying all context and intermediate results.
"""

from typing import TypedDict, List, Dict, Any, Optional, Literal


class PolicyInfo(TypedDict):
    """Minimal policy information for routing decisions."""
    id: str
    name: str
    provider: str


class AgentState(TypedDict, total=False):
    """
    State that flows through the LangGraph nodes.

    Uses total=False to make all fields optional, allowing
    incremental state updates from each node.
    """
    # === Input fields (set at graph entry) ===
    question: str
    selected_policies: List[PolicyInfo]
    chat_history: List[Dict[str, Any]]
    user_id: Optional[str]
    is_premium: Optional[bool]

    # === Full policy data (fetched from DB) ===
    full_policies: List[Dict[str, Any]]

    # === Router output ===
    classification: Optional[Literal["COMPARISON", "SPECIFIC_FACT", "GENERAL_CONCEPT"]]
    router_reasoning: Optional[str]
    router_confidence: Optional[float]
    policy_target: Optional[Literal["SELECTED", "UNSELECTED", "NONE"]]
    target_policy_id: Optional[str]
    target_policy_name: Optional[str]

    # === Node outputs ===
    response: Optional[str]
    response_html: Optional[str]
    follow_up_questions: List[str]

    # === Metadata ===
    node_executed: Optional[str]
    error: Optional[str]

    # === Comparison-specific ===
    individual_answers: Optional[Dict[str, Any]]

    # === Flags ===
    open_policy_features: bool

    # === Prompt debugging info ===
    prompt_info: Optional[Dict[str, Any]]

    # === Verification fields (v3) ===
    verification_passed: Optional[bool]
    verification_reasoning: Optional[str]
    verification_score: Optional[float]
    missing_aspects: Optional[List[str]]
    detected_misclassification: Optional[bool]
    suggested_classification: Optional[str]
    is_fallback: Optional[bool]
    original_response: Optional[str]
    original_node_executed: Optional[str]

    # === Clarification fields (v4) ===
    clarification_action: Optional[Literal["REPHRASE", "ASK_USER", "NONE"]]
    clarification_reasoning: Optional[str]
    is_clarification: Optional[bool]
    suggested_questions: Optional[List[str]]
    original_pre_clarification_response: Optional[str]
    retry_count: Optional[int]
    rephrased_question: Optional[str]

    # === Orchestrator fields (v5) ===
    orchestrator_decision: Optional[Literal["UNCLEAR", "SIMPLE", "COMPLEX"]]
    orchestrator_reasoning: Optional[str]
    sub_questions: Optional[List[Dict[str, Any]]]
    sub_answers: Optional[List[Dict[str, Any]]]
    synthesis_response: Optional[str]
    is_compound: Optional[bool]
    num_sub_questions: Optional[int]


def create_initial_state(
    question: str,
    selected_policies: List[PolicyInfo],
    chat_history: List[Dict[str, Any]] = None,
    user_id: Optional[str] = None,
    full_policies: List[Dict[str, Any]] = None,
    is_premium: Optional[bool] = None
) -> AgentState:
    """
    Create an initial AgentState with required fields.

    Args:
        question: The user's question
        selected_policies: List of PolicyInfo dicts with id, name, provider
        chat_history: Previous conversation messages
        user_id: Optional user identifier
        full_policies: Full policy data from database
        is_premium: Whether the user has premium subscription

    Returns:
        AgentState with all fields initialized
    """
    return AgentState(
        question=question,
        selected_policies=selected_policies or [],
        chat_history=chat_history or [],
        user_id=user_id,
        is_premium=is_premium,
        full_policies=full_policies or [],
        classification=None,
        router_reasoning=None,
        router_confidence=None,
        policy_target=None,
        target_policy_id=None,
        target_policy_name=None,
        response=None,
        response_html=None,
        follow_up_questions=[],
        node_executed=None,
        error=None,
        individual_answers=None,
        open_policy_features=False
    )


def create_initial_state_v3(
    question: str,
    selected_policies: List[PolicyInfo],
    chat_history: List[Dict[str, Any]] = None,
    user_id: Optional[str] = None,
    full_policies: List[Dict[str, Any]] = None,
    is_premium: Optional[bool] = None
) -> AgentState:
    """
    Create an initial AgentState for v3 graph with verification fields.

    Extends create_initial_state() with verification-specific defaults.
    """
    state = create_initial_state(
        question=question,
        selected_policies=selected_policies,
        chat_history=chat_history,
        user_id=user_id,
        full_policies=full_policies,
        is_premium=is_premium
    )
    # Add v3 verification defaults
    state["verification_passed"] = None
    state["verification_reasoning"] = None
    state["verification_score"] = None
    state["missing_aspects"] = []
    state["detected_misclassification"] = False
    state["suggested_classification"] = None
    state["is_fallback"] = False
    state["original_response"] = None
    state["original_node_executed"] = None
    return state


def create_initial_state_v4(
    question: str,
    selected_policies: List[PolicyInfo],
    chat_history: List[Dict[str, Any]] = None,
    user_id: Optional[str] = None,
    full_policies: List[Dict[str, Any]] = None,
    is_premium: Optional[bool] = None
) -> AgentState:
    """
    Create an initial AgentState for v4 graph with clarification fields.

    Extends create_initial_state_v3() with clarification-specific defaults.
    """
    state = create_initial_state_v3(
        question=question,
        selected_policies=selected_policies,
        chat_history=chat_history,
        user_id=user_id,
        full_policies=full_policies,
        is_premium=is_premium
    )
    # Add v4 clarification defaults
    state["clarification_action"] = None
    state["clarification_reasoning"] = None
    state["is_clarification"] = False
    state["suggested_questions"] = []
    state["original_pre_clarification_response"] = None
    state["retry_count"] = 0
    state["rephrased_question"] = None
    return state


def create_initial_state_v5(
    question: str,
    selected_policies: List[PolicyInfo],
    chat_history: List[Dict[str, Any]] = None,
    user_id: Optional[str] = None,
    full_policies: List[Dict[str, Any]] = None,
    is_premium: Optional[bool] = None
) -> AgentState:
    """
    Create an initial AgentState for v5 graph with orchestrator fields.

    Extends create_initial_state_v4() with orchestrator-specific defaults.
    """
    state = create_initial_state_v4(
        question=question,
        selected_policies=selected_policies,
        chat_history=chat_history,
        user_id=user_id,
        full_policies=full_policies,
        is_premium=is_premium
    )
    # Add v5 orchestrator defaults
    state["orchestrator_decision"] = None
    state["orchestrator_reasoning"] = None
    state["sub_questions"] = []
    state["sub_answers"] = []
    state["synthesis_response"] = None
    state["is_compound"] = False
    state["num_sub_questions"] = 0
    return state
