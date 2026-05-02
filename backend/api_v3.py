"""
LangGraph-based Chat API v3 with answer verification layer.

This module provides the /api/chat/v3 endpoint that extends v2
with a verifier node (checks answer-question alignment) and a
fallback node (regenerates on failure). For A/B testing alongside v2.
"""

import logging
from datetime import datetime
from typing import List, Dict, Any, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, field_validator

fromdatabase import PolicyDatabase, PolicyDatabaseV2
fromlanggraph.graph_v3 import get_compiled_graph_v3
fromlanggraph.state import AgentState, PolicyInfo
fromlanggraph.models import ChatV3Response, PromptInfo

fromutils import format_gemini_response, log_chat_interaction, strip_html_tags

logger = logging.getLogger(__name__)

# Create router with prefix
router = APIRouter(prefix="/api/chat", tags=["Chat V3"])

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


class ChatV3Request(BaseModel):
    """Request model for v3 chat endpoint."""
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


@router.post("/v3", response_model=ChatV3Response)
async def chat_v3(request: ChatV3Request):
    """
    LangGraph-based chat endpoint with answer verification layer.

    Extends v2 with:
    1. Verifier node: checks if the answer addresses the question
    2. Fallback node: regenerates answer with full context if verification fails

    Max path: router -> node -> verifier -> fallback -> END (guaranteed termination).
    """
    try:
        logger.info(
            f"V3- Chat request: '{request.question[:100]}...' "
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
                logger.warning(f"V3- Failed to fetch premium status: {premium_error}")

        # Prepare initial state with v3 verification fields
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
        }

        # Get compiled v3 graph and invoke
        graph = get_compiled_graph_v3()
        final_state = await graph.ainvoke(initial_state)

        # Format response if not already HTML
        response_text = final_state.get("response", "")
        if response_text:
            if not response_text.strip().startswith("<") and "<" not in response_text[:50]:
                response_text = format_gemini_response(response_text)

        # Log interaction for analytics
        try:
            is_fallback = final_state.get("is_fallback", False)
            log_chat_interaction(
                question=request.question,
                answer=strip_html_tags(response_text) if response_text else "",
                intent=final_state.get("classification", "UNKNOWN"),
                question_type=f"V3-{final_state.get('classification', 'UNKNOWN')}"
                    + ("-FALLBACK" if is_fallback else ""),
                selected_policies=", ".join([p['name'] for p in selected_policies]),
                confidence=final_state.get("router_confidence")
            )
        except Exception as log_error:
            logger.warning(f"V3- Failed to log interaction: {log_error}")

        # Increment usage quota
        if request.user_id:
            try:
                user_db = _get_user_db()
                user_db.increment_question_count(request.user_id)
            except Exception as quota_error:
                logger.warning(f"V3- Failed to increment quota: {quota_error}")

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

        # Build response
        is_fallback = final_state.get("is_fallback", False)
        return ChatV3Response(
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
            version="v3",
            verification=verification_meta,
            is_fallback=is_fallback,
            original_intent=final_state.get("original_node_executed") if is_fallback else None,
        )

    except ValueError as ve:
        logger.warning(f"V3- Validation error: {str(ve)}")
        raise HTTPException(status_code=400, detail=str(ve))

    except Exception as e:
        logger.error(f"V3- Error in chat v3: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error processing chat request: {str(e)}"
        )


@router.get("/v3/health")
async def chat_v3_health():
    """Health check endpoint for v3 chat service."""
    try:
        graph = get_compiled_graph_v3()
        return {
            "status": "healthy",
            "version": "v3",
            "graph_compiled": graph is not None,
            "features": ["verifier", "fallback"],
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "version": "v3",
            "error": str(e)
        }
