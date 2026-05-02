"""
LangGraph-based Chat API v5 with multi-agent orchestrator.

This module provides the /api/chat/v5 endpoint that extends v4
with a hierarchical orchestrator that can decompose compound questions
into sub-questions, route them to specialists in parallel, and
synthesize a unified response.
"""

import logging
from datetime import datetime
from typing import List, Dict, Any, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, field_validator

fromdatabase import PolicyDatabase, PolicyDatabaseV2
fromlanggraph.graph_v5 import get_compiled_graph_v5
fromlanggraph.state import AgentState, PolicyInfo
fromlanggraph.models import (
    ChatV5Response,
    OrchestratorInfo,
    ClarificationInfo,
    PromptInfo,
)

fromutils import format_gemini_response, log_chat_interaction, strip_html_tags

logger = logging.getLogger(__name__)

# Create router with prefix
router = APIRouter(prefix="/api/chat", tags=["Chat V5"])

# Database instances (lazy loaded)
_policy_db = None
_user_db = None


def _get_policy_db() -> PolicyDatabaseV2:
    """Get or create the PolicyDatabaseV2 instance."""
    global _policy_db
    if _policy_db is None:
        _policy_db = PolicyDatabaseV2()
    return _policy_db


def _get_user_db() -> PolicyDatabase:
    """Get or create the PolicyDatabase instance for user operations."""
    global _user_db
    if _user_db is None:
        _user_db = PolicyDatabase()
    return _user_db


class ChatV5Request(BaseModel):
    """Request model for v5 chat endpoint."""
    question: str
    policy_ids: List[str] = []
    chat_history: List[Dict[str, Any]] = []
    user_id: Optional[str] = None

    @field_validator('question')
    @classmethod
    def validate_question(cls, v):
        if not v or len(v.strip()) < 2:
            raise ValueError('Question must be at least 2 characters long')
        if len(v) > 1000:
            raise ValueError('Question must not exceed 1000 characters')
        return v.strip()


@router.post("/v5", response_model=ChatV5Response)
async def chat_v5(request: ChatV5Request):
    """
    LangGraph-based chat endpoint with multi-agent orchestrator.

    Extends v4 with:
    1. Orchestrator: decomposes compound questions into sub-questions
    2. Parallel execution: runs sub-questions on specialists simultaneously
    3. Synthesizer: merges sub-answers into one coherent response
    4. Verifier + Fallback: validates final output quality
    """
    try:
        logger.info(
            f"V5- Chat request: '{request.question[:100]}...' "
            f"with {len(request.policy_ids)} policies"
        )

        policy_db = _get_policy_db()

        # Build selected_policies list with PolicyInfo
        selected_policies: List[PolicyInfo] = []
        full_policies: List[Dict[str, Any]] = []

        if request.policy_ids:
            for policy_id in request.policy_ids:
                policy = policy_db.get_policy_by_id(policy_id)
                if policy:
                    selected_policies.append({
                        "id": policy.get('policy_id') or policy.get('id'),
                        "name": policy.get('plan_name', policy.get('name', 'Unknown')),
                        "provider": policy.get('provider_name', 'Unknown')
                    })
                    full_policies.append(policy)

        # Fetch premium status
        is_premium = False
        if request.user_id:
            try:
                user_db = _get_user_db()
                user = user_db.get_user(request.user_id)
                if user:
                    is_premium = bool(user.get('is_premium', False))
                    if is_premium and user.get('premium_expiry_date'):
                        try:
                            expiry = datetime.fromisoformat(user['premium_expiry_date'])
                            if datetime.now() > expiry:
                                is_premium = False
                        except ValueError:
                            pass
            except Exception as premium_error:
                logger.warning(f"V5- Failed to fetch premium status: {premium_error}")

        # Prepare initial state with all fields
        initial_state: AgentState = {
            "question": request.question,
            "selected_policies": selected_policies,
            "full_policies": full_policies,
            "chat_history": request.chat_history,
            "user_id": request.user_id,
            "is_premium": is_premium,
            "classification": None,
            "router_reasoning": None,
            "router_confidence": None,
            "policy_target": None,
            "target_policy_id": None,
            "target_policy_name": None,
            "response": None,
            "response_html": None,
            "follow_up_questions": [],
            "node_executed": None,
            "error": None,
            "individual_answers": None,
            "open_policy_features": False,
            "prompt_info": {"router_prompt": "default", "handler_prompt": "default", "prompt_preview": None},
            # v3 verification fields
            "verification_passed": None,
            "verification_reasoning": None,
            "verification_score": None,
            "missing_aspects": [],
            "detected_misclassification": False,
            "suggested_classification": None,
            "is_fallback": False,
            "original_response": None,
            "original_node_executed": None,
            # v4 clarification fields
            "clarification_action": None,
            "clarification_reasoning": None,
            "is_clarification": False,
            "suggested_questions": [],
            "original_pre_clarification_response": None,
            "retry_count": 0,
            "rephrased_question": None,
            # v5 orchestrator fields
            "orchestrator_decision": None,
            "orchestrator_reasoning": None,
            "sub_questions": [],
            "sub_answers": [],
            "synthesis_response": None,
            "is_compound": False,
            "num_sub_questions": 0,
        }

        # Get compiled v5 graph and invoke
        graph = get_compiled_graph_v5()
        final_state = await graph.ainvoke(initial_state)

        # Format response if not already HTML
        response_text = final_state.get("response") or ""
        if response_text:
            if not response_text.strip().startswith("<") and "<" not in response_text[:50]:
                response_text = format_gemini_response(response_text)
        if not response_text:
            response_text = "I'm sorry, I couldn't generate a response. Please try rephrasing your question."

        # Log interaction for analytics
        try:
            is_fallback = final_state.get("is_fallback", False)
            is_clarification = final_state.get("is_clarification", False)
            orch_decision = final_state.get("orchestrator_decision", "UNKNOWN")

            suffix = f"-ORCH-{orch_decision}"
            if is_fallback:
                suffix += "-FALLBACK"
            elif is_clarification:
                suffix += "-CLARIFY"

            log_chat_interaction(
                question=request.question,
                answer=strip_html_tags(response_text) if response_text else "",
                intent=final_state.get("classification", "UNKNOWN"),
                question_type=f"V5-{final_state.get('classification', 'UNKNOWN')}{suffix}",
                selected_policies=", ".join([p['name'] for p in selected_policies]),
                confidence=final_state.get("router_confidence")
            )
        except Exception as log_error:
            logger.warning(f"V5- Failed to log interaction: {log_error}")

        # Increment usage quota
        if request.user_id:
            try:
                user_db = _get_user_db()
                user_db.increment_question_count(request.user_id)
            except Exception as quota_error:
                logger.warning(f"V5- Failed to increment quota: {quota_error}")

        # Build prompt_info
        prompt_info_data = final_state.get("prompt_info", {})
        prompt_info = PromptInfo(
            router_prompt=prompt_info_data.get("router_prompt", "default"),
            handler_prompt=prompt_info_data.get("handler_prompt", "default"),
            prompt_preview=prompt_info_data.get("prompt_preview")
        )

        # Build verification metadata
        verification_meta = None
        if final_state.get("verification_score") is not None:
            verification_meta = {
                "passed": final_state.get("verification_passed"),
                "score": final_state.get("verification_score"),
                "missing_aspects": final_state.get("missing_aspects", []),
                "reasoning": final_state.get("verification_reasoning"),
            }

        # Build clarification metadata
        clarification_meta = None
        clar_action = final_state.get("clarification_action")
        if clar_action and clar_action != "NONE":
            clarification_meta = ClarificationInfo(
                action=clar_action,
                reasoning=final_state.get("clarification_reasoning"),
                suggested_questions=final_state.get("suggested_questions", []),
                was_rephrased=(clar_action == "REPHRASE"),
                rephrased_question=final_state.get("rephrased_question"),
            )

        # Build orchestrator metadata
        orchestrator_meta = None
        orch_decision = final_state.get("orchestrator_decision")
        if orch_decision:
            sub_questions = final_state.get("sub_questions", [])
            sub_answers = final_state.get("sub_answers", [])

            sub_q_summary = [
                {"id": sq.get("id"), "question": sq.get("question", "")[:80], "route": sq.get("route")}
                for sq in sub_questions
            ]
            sub_a_summary = [
                {
                    "id": sa.get("id"),
                    "route": sa.get("route"),
                    "success": sa.get("success", False),
                    "snippet": strip_html_tags(sa.get("response", ""))[:100] if sa.get("response") else "",
                }
                for sa in sub_answers
            ]

            orchestrator_meta = OrchestratorInfo(
                decision=orch_decision,
                reasoning=final_state.get("orchestrator_reasoning"),
                num_sub_questions=final_state.get("num_sub_questions", 0),
                sub_questions_summary=sub_q_summary,
                sub_answers_summary=sub_a_summary,
            )

        # Build response
        is_fallback = final_state.get("is_fallback", False)
        is_clarification = final_state.get("is_clarification", False)
        is_compound = final_state.get("is_compound", False)

        intent = final_state.get("classification") or "UNKNOWN"

        return ChatV5Response(
            response=response_text,
            intent=intent,
            classification={
                "intent": intent,
                "reasoning": final_state.get("router_reasoning") or final_state.get("orchestrator_reasoning"),
                "confidence": final_state.get("router_confidence")
            },
            follow_up_questions=final_state.get("follow_up_questions", []),
            individual_answers=final_state.get("individual_answers"),
            open_policy_features=final_state.get("open_policy_features", False),
            node_executed=final_state.get("node_executed"),
            prompt_info=prompt_info,
            version="v5",
            verification=verification_meta,
            is_fallback=is_fallback,
            original_intent=final_state.get("original_node_executed") if is_fallback else None,
            # v4 clarification fields
            clarification=clarification_meta,
            is_clarification=is_clarification,
            suggested_questions=final_state.get("suggested_questions", []),
            # v5 orchestrator fields
            orchestrator=orchestrator_meta,
            is_compound=is_compound,
        )

    except ValueError as ve:
        logger.warning(f"V5- Validation error: {str(ve)}")
        raise HTTPException(status_code=400, detail=str(ve))

    except Exception as e:
        logger.error(f"V5- Error in chat v5: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error processing chat request: {str(e)}"
        )


@router.get("/v5/health")
async def chat_v5_health():
    """Health check endpoint for v5 chat service."""
    try:
        graph = get_compiled_graph_v5()
        return {
            "status": "healthy",
            "version": "v5",
            "graph_compiled": graph is not None,
            "features": ["orchestrator", "synthesizer", "verifier", "fallback"],
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "version": "v5",
            "error": str(e)
        }
