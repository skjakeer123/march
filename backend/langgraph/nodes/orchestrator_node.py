"""
Orchestrator node for V5 multi-agent decomposition and routing.

Single LLM call (gemini-2.5-pro) that:
1. Assesses clarity (ASK_USER if vague, REPHRASE if resolvable from history)
2. Decomposes into sub-questions with routing labels
3. Executes sub-questions by calling existing node functions with isolated mini-states
4. For COMPLEX: runs sub-questions in parallel via asyncio.gather()
5. For SIMPLE: calls single specialist, passes response through
"""

import os
import json
import asyncio
import logging
from typing import Dict, Any, List

import google.generativeai as genai   

from langgraph.state import AgentState
from langgraph.models import OrchestratorOutput, SubQuestion
from backend.prompts import ORCHESTRATOR_PROMPT, CLARIFICATION_ASK_USER_TEMPLATE
from backend.utils import strip_html_tags

logger = logging.getLogger(__name__)

# Lazy-loaded Gemini client
_client = None


def _get_client():
    """Get or create the Gemini client."""
    global _client
    if _client is None:
        api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_API_KEY or GEMINI_API_KEY must be set")
        _client = genai.Client(api_key=api_key)
    return _client


def _build_chat_history_text(chat_history: List[Dict[str, Any]]) -> str:
    """Format last 3 chat history messages for the orchestrator prompt."""
    if not chat_history:
        return "None"
    recent = chat_history[-3:]
    lines = []
    for msg in recent:
        role = msg.get("role", msg.get("sender", "user"))
        content = msg.get("content", msg.get("text", ""))[:200]
        lines.append(f"{role}: {content}")
    return "\n".join(lines)


def _create_mini_state(
    parent_state: AgentState,
    sub_question: str,
    classification: str,
) -> AgentState:
    """
    Create an isolated mini-state for a sub-question execution.

    Copies essential fields from parent state but overrides the question
    and classification. Sets retry_count=1 to bypass V4 clarifiers.
    """
    mini: AgentState = {
        "question": sub_question,
        "selected_policies": parent_state.get("selected_policies", []),
        "full_policies": parent_state.get("full_policies", []),
        "chat_history": parent_state.get("chat_history", []),
        "user_id": parent_state.get("user_id"),
        "is_premium": parent_state.get("is_premium", False),
        # Set classification so specialist nodes work correctly
        "classification": classification,
        "router_reasoning": "Orchestrator-assigned route",
        "router_confidence": 0.95,
        "policy_target": parent_state.get("policy_target", "SELECTED"),
        "target_policy_id": parent_state.get("target_policy_id"),
        "target_policy_name": parent_state.get("target_policy_name"),
        # Node output fields
        "response": None,
        "response_html": None,
        "follow_up_questions": [],
        "node_executed": None,
        "error": None,
        "individual_answers": None,
        "open_policy_features": False,
        "prompt_info": {"router_prompt": "orchestrator", "handler_prompt": "default", "prompt_preview": None},
        # V3 verification fields (not used in mini-state, but nodes may read them)
        "verification_passed": None,
        "verification_reasoning": None,
        "verification_score": None,
        "missing_aspects": [],
        "detected_misclassification": False,
        "suggested_classification": None,
        "is_fallback": False,
        "original_response": None,
        "original_node_executed": None,
        # V4 clarification - set retry_count=1 to bypass clarifiers
        "clarification_action": None,
        "clarification_reasoning": None,
        "is_clarification": False,
        "suggested_questions": [],
        "original_pre_clarification_response": None,
        "retry_count": 1,
        "rephrased_question": None,
    }
    return mini


async def _execute_sub_question(
    parent_state: AgentState,
    sub_q: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Execute a single sub-question by calling the appropriate specialist node directly.

    Args:
        parent_state: The parent orchestrator state
        sub_q: Dict with 'id', 'question', 'route', 'reasoning'

    Returns:
        Dict with 'id', 'route', 'question', 'response', 'success', 'error', 'node_executed'
    """
    route = sub_q["route"]
    question = sub_q["question"]
    sub_id = sub_q["id"]

    logger.info(f"[ORCHESTRATOR] Executing sub-Q #{sub_id}: route={route}, q='{question[:60]}...'")

    try:
        # Map route to classification and node function
        if route == "GENERAL_CONCEPT":
            classification = "GENERAL_CONCEPT"
            from general_node import general_node as node_fn
        elif route in ("SPECIFIC_FACT", "DATABASE_QUERY"):
            # DATABASE_QUERY is handled by specific_fact_node internally
            classification = "SPECIFIC_FACT"
            from specific_fact_node import specific_fact_node as node_fn
        elif route == "COMPARISON":
            classification = "COMPARISON"
            from comparison_node import comparison_node as node_fn
        else:
            classification = "GENERAL_CONCEPT"
            from general_node import general_node as node_fn

        # Create isolated mini-state
        mini_state = _create_mini_state(parent_state, question, classification)

        # Call the specialist node directly
        result = await node_fn(mini_state)

        response = result.get("response", "")
        error = result.get("error")
        success = bool(response and not error)

        logger.info(
            f"[ORCHESTRATOR] Sub-Q #{sub_id} completed: "
            f"success={success}, node={result.get('node_executed')}"
        )

        return {
            "id": sub_id,
            "route": route,
            "question": question,
            "response": response,
            "success": success,
            "error": error,
            "node_executed": result.get("node_executed", "unknown"),
            "follow_up_questions": result.get("follow_up_questions", []),
        }

    except Exception as e:
        logger.error(f"[ORCHESTRATOR] Sub-Q #{sub_id} failed: {e}", exc_info=True)
        return {
            "id": sub_id,
            "route": route,
            "question": question,
            "response": "",
            "success": False,
            "error": str(e),
            "node_executed": "error",
            "follow_up_questions": [],
        }


async def orchestrator_node(state: AgentState) -> Dict[str, Any]:
    """
    V5 Orchestrator: assess, decompose, route, and execute sub-questions.

    Flow:
    - UNCLEAR → set clarification fields, return (graph routes to END)
    - SIMPLE → execute single specialist, pass response through
    - COMPLEX → execute specialists in parallel, collect sub-answers

    Args:
        state: Current agent state with question and context

    Returns:
        Dict with orchestrator fields, response (for SIMPLE/UNCLEAR), sub_answers (for COMPLEX)
    """
    try:
        question = state["question"]
        selected_policies = state.get("selected_policies", [])
        chat_history = state.get("chat_history", [])

        logger.info(f"[ORCHESTRATOR] Processing: '{question[:80]}...'")

        # Build orchestrator prompt
        policy_names = [p.get("name", "Unknown") for p in selected_policies[:5]]
        policies_str = ", ".join(policy_names) if policy_names else "None"
        history_text = _build_chat_history_text(chat_history)

        prompt = ORCHESTRATOR_PROMPT.format(
            selected_policies=policies_str,
            num_policies=len(selected_policies),
            chat_history=history_text,
        )

        user_message = f"Question: {question}"

        # Single LLM call for clarity + decomposition + routing
        client = _get_client()
        response = client.models.generate_content(
            model="gemini-2.5-pro",
            contents=prompt + "\n\n" + user_message,
            config=genai.types.GenerateContentConfig(
                temperature=0.1,
                max_output_tokens=2000,  # Higher to accommodate thinking tokens + response
            ),
        )

        # Extract text from response — handle gemini-2.5-pro thinking mode
        # where response.text may be None but content is in candidates
        raw_text = None
        try:
            raw_text = response.text
        except Exception:
            pass

        if raw_text is None:
            # Try extracting from candidates/parts directly (skip thinking parts)
            try:
                for candidate in response.candidates:
                    for part in candidate.content.parts:
                        # Skip thinking parts (they have a 'thought' attribute set to True)
                        if getattr(part, 'thought', False):
                            continue
                        if hasattr(part, 'text') and part.text:
                            raw_text = part.text
                            break
                    if raw_text:
                        break
            except (AttributeError, IndexError) as e:
                logger.warning(f"[ORCHESTRATOR] Failed to extract from candidates: {e}")

        if not raw_text:
            # Last resort: log the full response structure for debugging
            try:
                logger.warning(f"[ORCHESTRATOR] Response structure: candidates={len(response.candidates)}")
                for i, cand in enumerate(response.candidates):
                    for j, part in enumerate(cand.content.parts):
                        logger.warning(f"[ORCHESTRATOR] Part[{i}][{j}]: type={type(part).__name__}, thought={getattr(part, 'thought', 'N/A')}, has_text={hasattr(part, 'text')}, text_preview={str(getattr(part, 'text', ''))[:100]}")
            except Exception as debug_err:
                logger.warning(f"[ORCHESTRATOR] Could not log response structure: {debug_err}")
            raise ValueError("Empty response from orchestrator LLM")

        raw_text = raw_text.strip()

        # Strip markdown fences if present
        if "```json" in raw_text:
            raw_text = raw_text.split("```json")[1].split("```")[0].strip()
        elif "```" in raw_text:
            raw_text = raw_text.split("```")[1].split("```")[0].strip()

        # Try to extract JSON object if there's extra text around it
        if not raw_text.startswith("{"):
            import re as _re
            json_match = _re.search(r'\{[\s\S]*\}', raw_text)
            if json_match:
                raw_text = json_match.group(0)

        logger.info(f"[ORCHESTRATOR] Raw text length={len(raw_text)}, content: {raw_text[:500]}")
        parsed = json.loads(raw_text)
        orch_output = OrchestratorOutput(**parsed)

        logger.info(
            f"[ORCHESTRATOR] Decision: {orch_output.decision}, "
            f"sub_questions: {len(orch_output.sub_questions)}, "
            f"reasoning: {orch_output.reasoning[:80]}..."
        )

        # === Handle UNCLEAR ===
        if orch_output.decision == "UNCLEAR":
            return _handle_unclear(state, orch_output)

        # === Handle SIMPLE ===
        if orch_output.decision == "SIMPLE":
            return await _handle_simple(state, orch_output)

        # === Handle COMPLEX ===
        return await _handle_complex(state, orch_output)

    except json.JSONDecodeError as e:
        logger.warning(f"[ORCHESTRATOR] JSON parse error: {e}, falling back to SIMPLE execution")
        return await _fallback_simple(state)

    except Exception as e:
        logger.error(f"[ORCHESTRATOR] Error: {e}", exc_info=True)
        return await _fallback_simple(state)


def _handle_unclear(state: AgentState, orch_output: OrchestratorOutput) -> Dict[str, Any]:
    """Handle UNCLEAR decision — return clarification request."""
    suggested = orch_output.suggested_questions or [
        "What specific policy feature are you asking about?",
        "Could you provide more details about your question?",
    ]

    response_text = CLARIFICATION_ASK_USER_TEMPLATE
    if suggested:
        response_text += "\n\n" + "\n".join(f"- {q}" for q in suggested)

    logger.info(f"[ORCHESTRATOR] UNCLEAR — asking user to clarify")

    return {
        "orchestrator_decision": "UNCLEAR",
        "orchestrator_reasoning": orch_output.reasoning,
        "sub_questions": [],
        "sub_answers": [],
        "synthesis_response": None,
        "is_compound": False,
        "num_sub_questions": 0,
        "response": response_text,
        "is_clarification": True,
        "clarification_action": orch_output.clarification_action or "ASK_USER",
        "clarification_reasoning": orch_output.reasoning,
        "suggested_questions": suggested,
        "node_executed": "orchestrator_node/unclear",
    }


async def _handle_simple(state: AgentState, orch_output: OrchestratorOutput) -> Dict[str, Any]:
    """Handle SIMPLE decision — execute single specialist and pass through."""
    sub_q_model = orch_output.sub_questions[0] if orch_output.sub_questions else None

    if not sub_q_model:
        logger.warning("[ORCHESTRATOR] SIMPLE but no sub_questions, falling back")
        return _fallback_simple(state)

    sub_q = sub_q_model.model_dump()

    # Execute the single sub-question
    result = await _execute_sub_question(state, sub_q)

    # Map route to classification for downstream nodes
    route = sub_q["route"]
    if route == "COMPARISON":
        classification = "COMPARISON"
    elif route in ("SPECIFIC_FACT", "DATABASE_QUERY"):
        classification = "SPECIFIC_FACT"
    else:
        classification = "GENERAL_CONCEPT"

    sub_questions_data = [sub_q]
    sub_answers_data = [result]

    logger.info(f"[ORCHESTRATOR] SIMPLE completed: route={route}, success={result['success']}")

    return {
        "orchestrator_decision": "SIMPLE",
        "orchestrator_reasoning": orch_output.reasoning,
        "sub_questions": sub_questions_data,
        "sub_answers": sub_answers_data,
        "synthesis_response": None,
        "is_compound": False,
        "num_sub_questions": 1,
        # Pass through the specialist's response directly
        "response": result["response"],
        "follow_up_questions": result.get("follow_up_questions", []),
        "node_executed": result.get("node_executed", "orchestrator_node/simple"),
        "classification": classification,
        "router_reasoning": f"Orchestrator: {orch_output.reasoning}",
        "router_confidence": 0.95,
        "error": result.get("error"),
    }


async def _handle_complex(state: AgentState, orch_output: OrchestratorOutput) -> Dict[str, Any]:
    """Handle COMPLEX decision — execute specialists in parallel, collect sub-answers."""
    sub_questions_data = [sq.model_dump() for sq in orch_output.sub_questions[:4]]

    logger.info(f"[ORCHESTRATOR] COMPLEX: executing {len(sub_questions_data)} sub-questions in parallel")

    # Execute all sub-questions in parallel
    tasks = [
        _execute_sub_question(state, sq)
        for sq in sub_questions_data
    ]
    sub_answers_data = await asyncio.gather(*tasks, return_exceptions=True)

    # Convert exceptions to error dicts
    processed_answers = []
    for i, answer in enumerate(sub_answers_data):
        if isinstance(answer, Exception):
            processed_answers.append({
                "id": sub_questions_data[i]["id"],
                "route": sub_questions_data[i]["route"],
                "question": sub_questions_data[i]["question"],
                "response": "",
                "success": False,
                "error": str(answer),
                "node_executed": "error",
                "follow_up_questions": [],
            })
        else:
            processed_answers.append(answer)

    # Determine the primary classification from the first sub-question
    first_route = sub_questions_data[0]["route"] if sub_questions_data else "GENERAL_CONCEPT"
    if first_route == "COMPARISON":
        classification = "COMPARISON"
    elif first_route in ("SPECIFIC_FACT", "DATABASE_QUERY"):
        classification = "SPECIFIC_FACT"
    else:
        classification = "GENERAL_CONCEPT"

    # Collect all follow-up questions
    all_follow_ups = []
    for ans in processed_answers:
        all_follow_ups.extend(ans.get("follow_up_questions", []))

    logger.info(
        f"[ORCHESTRATOR] COMPLEX completed: "
        f"{sum(1 for a in processed_answers if a['success'])}/{len(processed_answers)} succeeded"
    )

    return {
        "orchestrator_decision": "COMPLEX",
        "orchestrator_reasoning": orch_output.reasoning,
        "sub_questions": sub_questions_data,
        "sub_answers": processed_answers,
        "synthesis_response": None,  # Will be filled by synthesizer_node
        "is_compound": True,
        "num_sub_questions": len(sub_questions_data),
        # Temporary response — synthesizer will replace this
        "response": None,
        "follow_up_questions": all_follow_ups[:3],
        "node_executed": "orchestrator_node/complex",
        "classification": classification,
        "router_reasoning": f"Orchestrator (COMPLEX): {orch_output.reasoning}",
        "router_confidence": 0.90,
        "error": None,
    }


async def _fallback_simple(state: AgentState) -> Dict[str, Any]:
    """
    Fallback: treat the question as SIMPLE and execute the general_node directly.

    Used when the orchestrator LLM fails to parse. Since the V5 graph has no
    specialist nodes, we must execute the specialist here.
    """
    logger.info("[ORCHESTRATOR] Fallback: executing general_node directly")

    # Determine route based on simple heuristics
    selected_policies = state.get("selected_policies", [])
    if selected_policies:
        route = "SPECIFIC_FACT"
        classification = "SPECIFIC_FACT"
    else:
        route = "GENERAL_CONCEPT"
        classification = "GENERAL_CONCEPT"

    sub_q = {"id": 1, "question": state["question"], "route": route, "reasoning": "fallback"}
    result = await _execute_sub_question(state, sub_q)

    return {
        "orchestrator_decision": "SIMPLE",
        "orchestrator_reasoning": "Fallback: orchestrator LLM failed, executed specialist directly",
        "sub_questions": [sub_q],
        "sub_answers": [result],
        "synthesis_response": None,
        "is_compound": False,
        "num_sub_questions": 1,
        "response": result.get("response", "I'm sorry, I encountered an error. Please try again."),
        "follow_up_questions": result.get("follow_up_questions", []),
        "classification": classification,
        "router_reasoning": "Orchestrator fallback",
        "router_confidence": 0.50,
        "node_executed": result.get("node_executed", "orchestrator_node/fallback"),
        "error": result.get("error"),
    }
