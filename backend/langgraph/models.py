"""
Pydantic models for structured output in the LangGraph system.

These models define the expected output format from LLM calls,
enabling validation and type safety.
"""

from typing import Literal, Optional, List
from pydantic import BaseModel, Field
from enum import Enum


class IntentType(str, Enum):
    """Intent types for routing user queries."""
    COMPARISON = "COMPARISON"
    SPECIFIC_FACT = "SPECIFIC_FACT"
    GENERAL_CONCEPT = "GENERAL_CONCEPT"


class RouterOutput(BaseModel):
    """
    Structured output from the router node.

    The router classifies user questions into one of three intents:
    - COMPARISON: User wants to compare policies or choose the best one
    - SPECIFIC_FACT: User asks for specific details about selected policies
    - GENERAL_CONCEPT: User asks about insurance concepts or definitions
    """
    intent: Literal["COMPARISON", "SPECIFIC_FACT", "GENERAL_CONCEPT"] = Field(
        description="The classified intent category"
    )
    reasoning: str = Field(
        description="Brief explanation of why this intent was chosen"
    )
    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Confidence score between 0 and 1"
    )
    policy_target: Literal["SELECTED", "UNSELECTED", "NONE"] = Field(
        default="SELECTED",
        description="Whether the question targets a selected policy, an unselected database policy, or no specific policy"
    )
    target_policy_id: Optional[str] = Field(
        default=None,
        description="The exact policy_id from the database if a specific policy was identified"
    )
    target_policy_name: Optional[str] = Field(
        default=None,
        description="The exact plan_name from the database if a specific policy was identified"
    )

    class Config:
        use_enum_values = True


class SpecificFactRouterOutput(BaseModel):
    """
    Structured output from the specific fact sub-router.

    This sub-router classifies SPECIFIC_FACT questions into:
    - DATABASE_QUERY: Search/filter/list policies from database
    - POLICY_ANALYSIS: Analyze a specific selected policy

    For POLICY_ANALYSIS, also determines complexity:
    - simple: Can be answered from JSON context (fast)
    - complex: Requires PDF document analysis (accurate)
    """
    query_type: Literal["DATABASE_QUERY", "POLICY_ANALYSIS"] = Field(
        description="Type of query: database search or policy-specific analysis"
    )
    complexity: Optional[str] = Field(
        default="simple",
        description="Question complexity for policy analysis (ignored for database queries)"
    )
    reasoning: str = Field(
        description="Brief explanation of classification decision"
    )
    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Confidence score between 0 and 1"
    )
    topic_category: Optional[Literal["FREE_TIER", "PREMIUM"]] = Field(
        default="PREMIUM",
        description="FREE_TIER for CSR/copayment queries, PREMIUM for all others. Null for POLICY_ANALYSIS queries."
    )

    def model_post_init(self, __context):
        """Normalize complexity to lowercase and handle None."""
        if self.complexity is None:
            object.__setattr__(self, 'complexity', 'simple')
        elif isinstance(self.complexity, str):
            normalized = self.complexity.lower()
            if normalized not in ('simple', 'complex'):
                normalized = 'simple'
            object.__setattr__(self, 'complexity', normalized)


class NodeResponse(BaseModel):
    """
    Standard response structure from processing nodes.
    """
    success: bool = Field(default=True)
    response: str = Field(description="The generated response text/HTML")
    follow_up_questions: list[str] = Field(
        default_factory=list,
        description="Suggested follow-up questions"
    )
    error: Optional[str] = Field(
        default=None,
        description="Error message if success is False"
    )
    metadata: dict = Field(
        default_factory=dict,
        description="Additional metadata from the node"
    )


class VerifierOutput(BaseModel):
    """Structured output from the verifier node."""
    verdict: Literal["PASS", "FAIL"] = Field(
        description="Whether the answer adequately addresses the question"
    )
    alignment_score: float = Field(
        ge=0.0,
        le=1.0,
        description="How well the answer aligns with the question (0.0-1.0)"
    )
    missing_aspects: List[str] = Field(
        default_factory=list,
        description="Parts of the question not addressed by the answer"
    )
    is_misclassified: bool = Field(
        default=False,
        description="Whether the question was likely routed to the wrong node"
    )
    suggested_classification: Optional[Literal["COMPARISON", "SPECIFIC_FACT", "GENERAL_CONCEPT"]] = Field(
        default=None,
        description="Suggested classification if misclassified"
    )
    reasoning: str = Field(
        description="Brief explanation of the verification decision"
    )


class ChatV2Request(BaseModel):
    """Request model for the v2 chat endpoint."""
    question: str = Field(
        min_length=2,
        max_length=1000,
        description="The user's question"
    )
    policy_ids: list[str] = Field(
        default_factory=list,
        description="List of selected policy IDs"
    )
    chat_history: list[dict] = Field(
        default_factory=list,
        description="Previous conversation messages"
    )
    user_id: Optional[str] = Field(
        default=None,
        description="User identifier for quota tracking"
    )


class PromptInfo(BaseModel):
    """Information about prompts used in this request."""
    router_prompt: str = Field(default="default", description="Router prompt status")
    handler_prompt: str = Field(default="default", description="Handler prompt status")
    prompt_preview: Optional[str] = Field(default=None, description="First 150 chars of the prompt used")


class ChatV2Response(BaseModel):
    """Response model for the v2 chat endpoint."""
    response: str = Field(description="HTML formatted response")
    intent: str = Field(description="Classified intent type")
    classification: dict = Field(
        description="Full classification details including reasoning and confidence"
    )
    follow_up_questions: list[str] = Field(
        default_factory=list,
        description="Suggested follow-up questions"
    )
    individual_answers: Optional[dict] = Field(
        default=None,
        description="Individual policy answers for comparisons"
    )
    open_policy_features: bool = Field(
        default=False,
        description="Flag to open policy features panel in frontend"
    )
    node_executed: Optional[str] = Field(
        default=None,
        description="Which node processed the request"
    )
    prompt_info: Optional[PromptInfo] = Field(
        default=None,
        description="Information about prompts used (for debugging)"
    )
    version: str = Field(
        default="v2",
        description="API version identifier"
    )


class ClarificationAssessmentOutput(BaseModel):
    """Structured output from the clarification assessment LLM call."""
    action: Literal["REPHRASE", "ASK_USER", "NONE"] = Field(
        description="REPHRASE if history provides enough context to auto-rephrase, "
                    "ASK_USER if the user must clarify, NONE if the question is clear"
    )
    reasoning: str = Field(
        description="Brief explanation of the assessment"
    )
    rephrased_question: Optional[str] = Field(
        default=None,
        description="The rephrased question (only when action=REPHRASE)"
    )
    suggested_questions: List[str] = Field(
        default_factory=list,
        description="2-3 clickable suggested questions for the user (only when action=ASK_USER)"
    )


class ClarificationInfo(BaseModel):
    """Clarification metadata included in v4 API responses."""
    action: Optional[str] = Field(
        default=None,
        description="Clarification action taken: REPHRASE, ASK_USER, or NONE"
    )
    reasoning: Optional[str] = Field(
        default=None,
        description="Why clarification was needed"
    )
    suggested_questions: List[str] = Field(
        default_factory=list,
        description="Clickable suggested questions for the user"
    )
    was_rephrased: bool = Field(
        default=False,
        description="Whether the question was automatically rephrased"
    )
    rephrased_question: Optional[str] = Field(
        default=None,
        description="The rephrased question if was_rephrased is True"
    )


class ChatV3Response(ChatV2Response):
    """Response model for the v3 chat endpoint with verification metadata."""
    verification: Optional[dict] = Field(
        default=None,
        description="Verification results: passed, score, missing_aspects"
    )
    is_fallback: bool = Field(
        default=False,
        description="Whether the fallback node was used to regenerate the answer"
    )
    original_intent: Optional[str] = Field(
        default=None,
        description="Original intent before fallback (if fallback was triggered)"
    )
    version: str = Field(
        default="v3",
        description="API version identifier"
    )


class ChatV4Response(ChatV3Response):
    """Response model for the v4 chat endpoint with clarification support."""
    clarification: Optional[ClarificationInfo] = Field(
        default=None,
        description="Clarification metadata when the question was vague"
    )
    is_clarification: bool = Field(
        default=False,
        description="Whether this response is a clarification request to the user"
    )
    suggested_questions: List[str] = Field(
        default_factory=list,
        description="Clickable suggested questions for the user to choose from"
    )
    version: str = Field(
        default="v4",
        description="API version identifier"
    )


# =============================================================================
# V5 ORCHESTRATOR MODELS
# =============================================================================

class SubQuestion(BaseModel):
    """A single decomposed sub-question from the orchestrator."""
    id: int = Field(description="Sub-question index (1-based)")
    question: str = Field(description="The decomposed sub-question text")
    route: Literal["GENERAL_CONCEPT", "SPECIFIC_FACT", "COMPARISON", "DATABASE_QUERY"] = Field(
        description="Which specialist should handle this sub-question"
    )
    reasoning: str = Field(default="", description="Why this route was chosen")


class OrchestratorOutput(BaseModel):
    """Structured output from the orchestrator LLM call."""
    decision: Literal["UNCLEAR", "SIMPLE", "COMPLEX"] = Field(
        description="UNCLEAR if vague, SIMPLE if single intent, COMPLEX if compound"
    )
    reasoning: str = Field(description="Brief explanation of the decision")
    clarification_action: Optional[Literal["ASK_USER", "REPHRASE"]] = Field(
        default=None,
        description="Only set when decision=UNCLEAR"
    )
    rephrased_question: Optional[str] = Field(
        default=None,
        description="Rephrased question when clarification_action=REPHRASE"
    )
    suggested_questions: List[str] = Field(
        default_factory=list,
        description="Suggested questions when clarification_action=ASK_USER"
    )
    sub_questions: List[SubQuestion] = Field(
        default_factory=list,
        description="Decomposed sub-questions (1 for SIMPLE, 2-4 for COMPLEX)"
    )


class OrchestratorInfo(BaseModel):
    """Orchestrator metadata included in v5 API responses."""
    decision: Optional[str] = Field(
        default=None,
        description="Orchestrator decision: UNCLEAR, SIMPLE, or COMPLEX"
    )
    reasoning: Optional[str] = Field(
        default=None,
        description="Why the orchestrator made this decision"
    )
    num_sub_questions: int = Field(
        default=0,
        description="Number of sub-questions decomposed"
    )
    sub_questions_summary: List[dict] = Field(
        default_factory=list,
        description="Summary of sub-questions and their routes"
    )
    sub_answers_summary: List[dict] = Field(
        default_factory=list,
        description="Summary of sub-answers (route, success, snippet)"
    )


class ChatV5Response(ChatV4Response):
    """Response model for the v5 chat endpoint with orchestrator metadata."""
    orchestrator: Optional[OrchestratorInfo] = Field(
        default=None,
        description="Orchestrator metadata: decision, sub-questions, sub-answers"
    )
    is_compound: bool = Field(
        default=False,
        description="Whether the question was decomposed into multiple sub-questions"
    )
    version: str = Field(
        default="v5",
        description="API version identifier"
    )
