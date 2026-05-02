"""
LangGraph-based Chat API v4 with clarification layer.

This module provides the /api/chat/v4 endpoint that extends v3
with clarifier nodes for vague questions. When a question is
ambiguous, the system either auto-rephrases using chat history
or asks the user to pick from suggested questions.
"""

import logging
from datetime import datetime
from typing import List, Dict, Any, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, field_validator

fromdatabase import PolicyDatabase, PolicyDatabaseV2
fromlanggraph.graph_v4 import get_compiled_graph_v4
fromlanggraph.state import AgentState, PolicyInfo
fromlanggraph.models import ChatV4Response, ClarificationInfo, PromptInfo

fromutils import format_gemini_response, log_chat_interaction, strip_html_tags

logger = logging.getLogger(__name__)

# Create router with prefix
router = APIRouter(prefix="/api/chat", tags=["Chat V4"])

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


class ChatV4Request(BaseModel):
    """Request model for v4 chat endpoint."""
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


@router.post("/v4", response_model=ChatV4Response)
async def chat_v4(request: ChatV4Request):
    """
    LangGraph-based chat endpoint with clarification layer.

    Extends v3 with:
    1. Clarifier nodes: assess vague questions before processing
    2. Auto-rephrase: uses chat history to disambiguate (max 1 retry)
    3. Ask user: returns clickable suggested questions when truly vague

    Max path: router -> clarifier -> router -> node -> verifier -> fallback -> END.
    """
    try:
        logger.info(
            f"V4- Chat request: '{request.question[:100]}...' "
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
                logger.warning(f"V4- Failed to fetch premium status: {premium_error}")

        # Prepare initial state with v4 clarification fields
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
        }

        # Get compiled v4 graph and invoke
        graph = get_compiled_graph_v4()
        final_state = await graph.ainvoke(initial_state)

        # Format response if not already HTML
        response_text = final_state.get("response", "")
        if response_text:
            if not response_text.strip().startswith("<") and "<" not in response_text[:50]:
                response_text = format_gemini_response(response_text)

        # Log interaction for analytics
        try:
            is_fallback = final_state.get("is_fallback", False)
            is_clarification = final_state.get("is_clarification", False)
            clarification_action = final_state.get("clarification_action", "NONE")

            suffix = ""
            if is_fallback:
                suffix = "-FALLBACK"
            elif is_clarification:
                suffix = f"-CLARIFY-{clarification_action}"

            log_chat_interaction(
                question=request.question,
                answer=strip_html_tags(response_text) if response_text else "",
                intent=final_state.get("classification", "UNKNOWN"),
                question_type=f"V4-{final_state.get('classification', 'UNKNOWN')}{suffix}",
                selected_policies=", ".join([p['name'] for p in selected_policies]),
                confidence=final_state.get("router_confidence")
            )
        except Exception as log_error:
            logger.warning(f"V4- Failed to log interaction: {log_error}")

        # Increment usage quota
        if request.user_id:
            try:
                user_db = _get_user_db()
                user_db.increment_question_count(request.user_id)
            except Exception as quota_error:
                logger.warning(f"V4- Failed to increment quota: {quota_error}")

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

        # Build response
        is_fallback = final_state.get("is_fallback", False)
        is_clarification = final_state.get("is_clarification", False)

        return ChatV4Response(
            response=response_text,
            intent=final_state.get("classification", "UNKNOWN"),
            classification={
                "intent": final_state.get("classification"),
                "reasoning": final_state.get("router_reasoning"),
                "confidence": final_state.get("router_confidence")
            },
            follow_up_questions=final_state.get("follow_up_questions", []),
            individual_answers=final_state.get("individual_answers"),
            open_policy_features=final_state.get("open_policy_features", False),
            node_executed=final_state.get("node_executed"),
            prompt_info=prompt_info,
            version="v4",
            verification=verification_meta,
            is_fallback=is_fallback,
            original_intent=final_state.get("original_node_executed") if is_fallback else None,
            # v4 clarification fields
            clarification=clarification_meta,
            is_clarification=is_clarification,
            suggested_questions=final_state.get("suggested_questions", []),
        )

    except ValueError as ve:
        logger.warning(f"V4- Validation error: {str(ve)}")
        raise HTTPException(status_code=400, detail=str(ve))

    except Exception as e:
        logger.error(f"V4- Error in chat v4: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error processing chat request: {str(e)}"
        )


@router.get("/v4/health")
async def chat_v4_health():
    """Health check endpoint for v4 chat service."""
    try:
        graph = get_compiled_graph_v4()
        return {
            "status": "healthy",
            "version": "v4",
            "graph_compiled": graph is not None,
            "features": ["clarifier", "verifier", "fallback"],
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "version": "v4",
            "error": str(e)
        }
