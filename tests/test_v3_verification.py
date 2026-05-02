"""
Tests for the v3 verification layer: state, models, prompts, nodes, graph, and API.

Run with: python -m pytest tests/test_v3_verification.py -v
"""

import sys
import pytest
import json
import asyncio
from unittest.mock import patch, MagicMock, AsyncMock


def _get_verifier_module():
    """Get the actual verifier_node MODULE (not the function shadowed by __init__)."""
    # Force import the module first
    import backend.langgraph.nodes.verifier_node  # noqa: F811
    return sys.modules['backend.langgraph.nodes.verifier_node']


def _get_fallback_module():
    """Get the actual fallback_node MODULE (not the function shadowed by __init__)."""
    import backend.langgraph.nodes.fallback_node  # noqa: F811
    return sys.modules['backend.langgraph.nodes.fallback_node']


# ============================================================================
# 1. State Tests
# ============================================================================

class TestStateV3:
    """Test AgentState v3 extensions."""

    def test_v3_fields_exist_in_agent_state(self):
        from backend.langgraph.state import AgentState
        annotations = AgentState.__annotations__
        v3_fields = [
            "verification_passed", "verification_reasoning", "verification_score",
            "missing_aspects", "detected_misclassification", "suggested_classification",
            "is_fallback", "original_response", "original_node_executed",
        ]
        for field in v3_fields:
            assert field in annotations, f"Missing field: {field}"

    def test_create_initial_state_v3_defaults(self):
        from backend.langgraph.state import create_initial_state_v3
        state = create_initial_state_v3(question="test", selected_policies=[])
        assert state["verification_passed"] is None
        assert state["verification_reasoning"] is None
        assert state["verification_score"] is None
        assert state["missing_aspects"] == []
        assert state["detected_misclassification"] is False
        assert state["suggested_classification"] is None
        assert state["is_fallback"] is False
        assert state["original_response"] is None
        assert state["original_node_executed"] is None

    def test_create_initial_state_v3_inherits_v2_fields(self):
        from backend.langgraph.state import create_initial_state_v3
        state = create_initial_state_v3(
            question="What is copayment?",
            selected_policies=[{"id": "p1", "name": "Test Policy", "provider": "Test"}],
            chat_history=[{"role": "user", "content": "hello"}],
            user_id="user123",
            is_premium=True,
        )
        assert state["question"] == "What is copayment?"
        assert len(state["selected_policies"]) == 1
        assert state["user_id"] == "user123"
        assert state["is_premium"] is True
        assert state["classification"] is None
        assert state["response"] is None

    def test_create_initial_state_unchanged(self):
        """Ensure original create_initial_state is not affected."""
        from backend.langgraph.state import create_initial_state
        state = create_initial_state(question="test", selected_policies=[])
        assert "verification_passed" not in state or state.get("verification_passed") is None


# ============================================================================
# 2. Pydantic Model Tests
# ============================================================================

class TestModelsV3:
    """Test VerifierOutput and ChatV3Response models."""

    def test_verifier_output_pass(self):
        from backend.langgraph.models import VerifierOutput
        v = VerifierOutput(
            verdict="PASS", alignment_score=0.9, missing_aspects=[],
            is_misclassified=False, reasoning="Answer aligns well",
        )
        assert v.verdict == "PASS"
        assert v.alignment_score == 0.9
        assert v.suggested_classification is None

    def test_verifier_output_fail(self):
        from backend.langgraph.models import VerifierOutput
        v = VerifierOutput(
            verdict="FAIL", alignment_score=0.3,
            missing_aspects=["maternity benefit", "waiting period"],
            is_misclassified=True, suggested_classification="SPECIFIC_FACT",
            reasoning="Answer is too generic",
        )
        assert v.verdict == "FAIL"
        assert len(v.missing_aspects) == 2
        assert v.suggested_classification == "SPECIFIC_FACT"

    def test_verifier_output_score_bounds(self):
        from backend.langgraph.models import VerifierOutput
        with pytest.raises(Exception):
            VerifierOutput(verdict="PASS", alignment_score=1.5, reasoning="test")
        with pytest.raises(Exception):
            VerifierOutput(verdict="PASS", alignment_score=-0.1, reasoning="test")

    def test_verifier_output_invalid_verdict(self):
        from backend.langgraph.models import VerifierOutput
        with pytest.raises(Exception):
            VerifierOutput(verdict="MAYBE", alignment_score=0.5, reasoning="test")

    def test_chat_v3_response_extends_v2(self):
        from backend.langgraph.models import ChatV3Response, ChatV2Response
        assert issubclass(ChatV3Response, ChatV2Response)

    def test_chat_v3_response_defaults(self):
        from backend.langgraph.models import ChatV3Response
        r = ChatV3Response(
            response="<p>Hello</p>", intent="GENERAL_CONCEPT",
            classification={"intent": "GENERAL_CONCEPT", "reasoning": "test", "confidence": 0.9},
        )
        assert r.version == "v3"
        assert r.is_fallback is False
        assert r.verification is None
        assert r.original_intent is None

    def test_chat_v3_response_with_verification(self):
        from backend.langgraph.models import ChatV3Response
        r = ChatV3Response(
            response="<p>Answer</p>", intent="SPECIFIC_FACT",
            classification={"intent": "SPECIFIC_FACT", "reasoning": "test", "confidence": 0.8},
            verification={"passed": False, "score": 0.4, "missing_aspects": ["details"]},
            is_fallback=True, original_intent="specific_fact_node",
        )
        assert r.verification["score"] == 0.4
        assert r.is_fallback is True
        assert r.original_intent == "specific_fact_node"


# ============================================================================
# 3. Prompt Tests
# ============================================================================

class TestPromptsV3:
    """Test VERIFIER_PROMPT and FALLBACK_PROMPT."""

    def test_verifier_prompt_exists_and_has_placeholders(self):
        from backend.prompts import VERIFIER_PROMPT
        assert "{question}" in VERIFIER_PROMPT
        assert "{classification}" in VERIFIER_PROMPT
        assert "{answer_text}" in VERIFIER_PROMPT
        assert "PASS" in VERIFIER_PROMPT
        assert "FAIL" in VERIFIER_PROMPT

    def test_verifier_prompt_formats(self):
        from backend.prompts import VERIFIER_PROMPT
        formatted = VERIFIER_PROMPT.format(
            question="What is copayment?",
            classification="GENERAL_CONCEPT",
            answer_text="Copayment is a fixed percentage...",
        )
        assert "What is copayment?" in formatted
        assert "GENERAL_CONCEPT" in formatted

    def test_fallback_prompt_exists_and_has_placeholders(self):
        from backend.prompts import FALLBACK_PROMPT
        assert "{question}" in FALLBACK_PROMPT
        assert "{missing_aspects}" in FALLBACK_PROMPT
        assert "{verification_reasoning}" in FALLBACK_PROMPT
        assert "{policy_context}" in FALLBACK_PROMPT
        assert "{chat_history}" in FALLBACK_PROMPT

    def test_fallback_prompt_formats(self):
        from backend.prompts import FALLBACK_PROMPT
        formatted = FALLBACK_PROMPT.format(
            question="What is maternity benefit and waiting period?",
            missing_aspects="waiting period details",
            verification_reasoning="Missing second part of question",
            suggested_classification_note="",
            policy_context="POLICY: Test Policy\nMaternity: covered",
            chat_history="",
        )
        assert "maternity benefit" in formatted
        assert "waiting period details" in formatted


# ============================================================================
# 4. Verifier Node Tests
# ============================================================================

class TestVerifierNode:
    """Test verifier_node behavior."""

    @pytest.mark.asyncio
    async def test_verifier_skips_empty_response(self):
        from backend.langgraph.nodes.verifier_node import verifier_node
        state = {
            "question": "What is copayment?", "response": "",
            "classification": "GENERAL_CONCEPT", "node_executed": "general_node",
        }
        result = await verifier_node(state)
        assert result["verification_passed"] is True
        assert result["verification_score"] == 1.0
        assert "No response to verify" in result["verification_reasoning"]

    @pytest.mark.asyncio
    async def test_verifier_skips_short_response(self):
        from backend.langgraph.nodes.verifier_node import verifier_node
        state = {
            "question": "What is copayment?", "response": "OK",
            "classification": "GENERAL_CONCEPT", "node_executed": "general_node",
        }
        result = await verifier_node(state)
        assert result["verification_passed"] is True

    @pytest.mark.asyncio
    async def test_verifier_pass_result(self):
        from backend.langgraph.nodes.verifier_node import verifier_node
        vmod = _get_verifier_module()

        mock_response = MagicMock()
        mock_response.text = json.dumps({
            "verdict": "PASS", "alignment_score": 0.85, "missing_aspects": [],
            "is_misclassified": False, "suggested_classification": None,
            "reasoning": "Answer directly addresses copayment"
        })
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = mock_response

        old = vmod._client
        vmod._client = mock_client
        try:
            state = {
                "question": "What is copayment?",
                "response": "<p>Copayment is a fixed percentage of the claim amount...</p>",
                "classification": "GENERAL_CONCEPT", "node_executed": "general_node",
            }
            result = await verifier_node(state)
        finally:
            vmod._client = old

        assert result["verification_passed"] is True
        assert result["verification_score"] == 0.85
        assert result["missing_aspects"] == []
        assert result["detected_misclassification"] is False
        assert result["original_response"] == state["response"]
        assert result["original_node_executed"] == "general_node"

    @pytest.mark.asyncio
    async def test_verifier_fail_result(self):
        from backend.langgraph.nodes.verifier_node import verifier_node
        vmod = _get_verifier_module()

        mock_response = MagicMock()
        mock_response.text = json.dumps({
            "verdict": "FAIL", "alignment_score": 0.3,
            "missing_aspects": ["waiting period details"],
            "is_misclassified": True, "suggested_classification": "SPECIFIC_FACT",
            "reasoning": "Generic answer for policy-specific question"
        })
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = mock_response

        old = vmod._client
        vmod._client = mock_client
        try:
            state = {
                "question": "What is the waiting period in my policy?",
                "response": "<p>Waiting periods vary...</p>",
                "classification": "GENERAL_CONCEPT", "node_executed": "general_node",
            }
            result = await verifier_node(state)
        finally:
            vmod._client = old

        assert result["verification_passed"] is False
        assert result["verification_score"] == 0.3
        assert "waiting period details" in result["missing_aspects"]
        assert result["detected_misclassification"] is True
        assert result["suggested_classification"] == "SPECIFIC_FACT"

    @pytest.mark.asyncio
    async def test_verifier_fail_open_on_error(self):
        """If Gemini call fails, verifier should pass through (fail-open)."""
        from backend.langgraph.nodes.verifier_node import verifier_node
        vmod = _get_verifier_module()

        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = Exception("API timeout")

        old = vmod._client
        vmod._client = mock_client
        try:
            state = {
                "question": "What is copayment?",
                "response": "<p>Copayment explanation here</p>",
                "classification": "GENERAL_CONCEPT", "node_executed": "general_node",
            }
            result = await verifier_node(state)
        finally:
            vmod._client = old

        assert result["verification_passed"] is True
        assert "fail-open" in result["verification_reasoning"].lower()
        assert result["verification_score"] == 1.0

    @pytest.mark.asyncio
    async def test_verifier_pass_threshold_boundary(self):
        """Score exactly 0.6 with PASS verdict should pass."""
        from backend.langgraph.nodes.verifier_node import verifier_node
        vmod = _get_verifier_module()

        mock_response = MagicMock()
        mock_response.text = json.dumps({
            "verdict": "PASS", "alignment_score": 0.6,
            "missing_aspects": [], "is_misclassified": False, "reasoning": "Barely passes"
        })
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = mock_response

        old = vmod._client
        vmod._client = mock_client
        try:
            result = await verifier_node({
                "question": "test", "response": "a" * 50,
                "classification": "GENERAL_CONCEPT", "node_executed": "general_node",
            })
        finally:
            vmod._client = old

        assert result["verification_passed"] is True

    @pytest.mark.asyncio
    async def test_verifier_fails_with_pass_verdict_but_low_score(self):
        """Verdict PASS but score < 0.6 should still fail."""
        from backend.langgraph.nodes.verifier_node import verifier_node
        vmod = _get_verifier_module()

        mock_response = MagicMock()
        mock_response.text = json.dumps({
            "verdict": "PASS", "alignment_score": 0.5,
            "missing_aspects": ["some detail"], "is_misclassified": False,
            "reasoning": "Mostly ok but missing detail"
        })
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = mock_response

        old = vmod._client
        vmod._client = mock_client
        try:
            result = await verifier_node({
                "question": "test", "response": "a" * 50,
                "classification": "GENERAL_CONCEPT", "node_executed": "general_node",
            })
        finally:
            vmod._client = old

        assert result["verification_passed"] is False

    @pytest.mark.asyncio
    async def test_verifier_strips_html_before_sending(self):
        """Verifier should strip HTML tags from response before sending to LLM."""
        from backend.langgraph.nodes.verifier_node import verifier_node
        vmod = _get_verifier_module()

        mock_response = MagicMock()
        mock_response.text = json.dumps({
            "verdict": "PASS", "alignment_score": 0.9,
            "missing_aspects": [], "is_misclassified": False, "reasoning": "Good"
        })
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = mock_response

        old = vmod._client
        vmod._client = mock_client
        try:
            await verifier_node({
                "question": "test",
                "response": '<div class="response"><p><strong>Bold</strong> text</p></div>',
                "classification": "GENERAL_CONCEPT", "node_executed": "general_node",
            })
        finally:
            vmod._client = old

        call_args = mock_client.models.generate_content.call_args
        prompt_sent = call_args[1]["contents"] if "contents" in call_args[1] else call_args[0][1]
        assert "<div" not in prompt_sent
        assert "<strong>" not in prompt_sent

    @pytest.mark.asyncio
    async def test_verifier_truncates_long_answer(self):
        """Answers > 1500 chars should be truncated."""
        from backend.langgraph.nodes.verifier_node import verifier_node
        vmod = _get_verifier_module()

        mock_response = MagicMock()
        mock_response.text = json.dumps({
            "verdict": "PASS", "alignment_score": 0.9,
            "missing_aspects": [], "is_misclassified": False, "reasoning": "Ok"
        })
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = mock_response

        old = vmod._client
        vmod._client = mock_client
        try:
            await verifier_node({
                "question": "test", "response": "word " * 500,
                "classification": "GENERAL_CONCEPT", "node_executed": "general_node",
            })
        finally:
            vmod._client = old

        call_args = mock_client.models.generate_content.call_args
        prompt_sent = call_args[1]["contents"] if "contents" in call_args[1] else call_args[0][1]
        assert "..." in prompt_sent

    @pytest.mark.asyncio
    async def test_verifier_handles_markdown_fenced_json(self):
        """Verifier should handle JSON wrapped in ```json fences."""
        from backend.langgraph.nodes.verifier_node import verifier_node
        vmod = _get_verifier_module()

        mock_response = MagicMock()
        mock_response.text = '```json\n{"verdict": "PASS", "alignment_score": 0.8, "missing_aspects": [], "is_misclassified": false, "reasoning": "Good"}\n```'
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = mock_response

        old = vmod._client
        vmod._client = mock_client
        try:
            result = await verifier_node({
                "question": "test", "response": "a" * 50,
                "classification": "GENERAL_CONCEPT", "node_executed": "general_node",
            })
        finally:
            vmod._client = old

        assert result["verification_passed"] is True
        assert result["verification_score"] == 0.8


# ============================================================================
# 5. Fallback Node Tests
# ============================================================================

class TestFallbackNode:
    """Test fallback_node behavior."""

    @pytest.mark.asyncio
    async def test_fallback_generates_response(self):
        from backend.langgraph.nodes.fallback_node import fallback_node
        fmod = _get_fallback_module()

        mock_response = MagicMock()
        mock_response.text = "1. **Copayment** means you pay a fixed percentage.\n2. **Waiting period** is 30 days initially."
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = mock_response

        old = fmod._client
        fmod._client = mock_client
        try:
            result = await fallback_node({
                "question": "What is copayment and waiting period?",
                "missing_aspects": ["waiting period"],
                "verification_reasoning": "Missing waiting period info",
                "suggested_classification": None,
                "selected_policies": [], "chat_history": [],
            })
        finally:
            fmod._client = old

        assert result["is_fallback"] is True
        assert result["node_executed"] == "fallback_node"
        assert result["error"] is None
        assert "Copayment" in result["response"]

    @pytest.mark.asyncio
    async def test_fallback_uses_gemini_25_pro(self):
        from backend.langgraph.nodes.fallback_node import fallback_node
        fmod = _get_fallback_module()

        mock_response = MagicMock()
        mock_response.text = "Comprehensive answer here."
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = mock_response

        old = fmod._client
        fmod._client = mock_client
        try:
            await fallback_node({
                "question": "test", "missing_aspects": [], "verification_reasoning": "",
                "suggested_classification": None, "selected_policies": [], "chat_history": [],
            })
        finally:
            fmod._client = old

        call_args = mock_client.models.generate_content.call_args
        assert call_args[1]["model"] == "gemini-2.5-pro"
        assert call_args[1]["config"]["temperature"] == 0.7
        assert call_args[1]["config"]["max_output_tokens"] == 3000

    @pytest.mark.asyncio
    async def test_fallback_handles_error_gracefully(self):
        from backend.langgraph.nodes.fallback_node import fallback_node
        fmod = _get_fallback_module()

        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = Exception("Model overloaded")

        old = fmod._client
        fmod._client = mock_client
        try:
            result = await fallback_node({
                "question": "test", "missing_aspects": [], "verification_reasoning": "",
                "suggested_classification": None, "selected_policies": [], "chat_history": [],
            })
        finally:
            fmod._client = old

        assert result["is_fallback"] is True
        assert result["node_executed"] == "fallback_node"
        assert result["error"] is not None
        assert "Fallback generation failed" in result["error"]

    @pytest.mark.asyncio
    async def test_fallback_includes_suggested_classification(self):
        from backend.langgraph.nodes.fallback_node import fallback_node
        fmod = _get_fallback_module()

        mock_response = MagicMock()
        mock_response.text = "Policy-specific answer."
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = mock_response

        old = fmod._client
        fmod._client = mock_client
        try:
            await fallback_node({
                "question": "What is the waiting period in this policy?",
                "missing_aspects": ["specific policy data"],
                "verification_reasoning": "Generic answer for specific question",
                "suggested_classification": "SPECIFIC_FACT",
                "selected_policies": [], "chat_history": [],
            })
        finally:
            fmod._client = old

        call_args = mock_client.models.generate_content.call_args
        prompt_sent = call_args[1]["contents"] if "contents" in call_args[1] else call_args[0][1]
        assert "SPECIFIC_FACT" in prompt_sent


# ============================================================================
# 6. Graph V3 Tests
# ============================================================================

class TestGraphV3:
    """Test v3 graph structure and compilation."""

    def test_graph_compiles(self):
        from backend.langgraph.graph_v3 import create_insurance_graph_v3
        graph = create_insurance_graph_v3()
        assert graph is not None

    def test_graph_has_all_nodes(self):
        from backend.langgraph.graph_v3 import create_insurance_graph_v3
        graph = create_insurance_graph_v3()
        node_names = list(graph.get_graph().nodes.keys())
        assert "router" in node_names
        assert "general" in node_names
        assert "specific_fact" in node_names
        assert "comparison" in node_names
        assert "verifier" in node_names
        assert "fallback" in node_names

    def test_graph_singleton(self):
        from backend.langgraph.graph_v3 import get_compiled_graph_v3, reset_graph_v3
        reset_graph_v3()
        g1 = get_compiled_graph_v3()
        g2 = get_compiled_graph_v3()
        assert g1 is g2
        reset_graph_v3()

    def test_graph_reset(self):
        from backend.langgraph.graph_v3 import get_compiled_graph_v3, reset_graph_v3
        g1 = get_compiled_graph_v3()
        reset_graph_v3()
        g2 = get_compiled_graph_v3()
        assert g1 is not g2
        reset_graph_v3()

    def test_route_after_verification_pass(self):
        from backend.langgraph.graph_v3 import _route_after_verification
        assert _route_after_verification({"verification_passed": True}) == "end"

    def test_route_after_verification_fail(self):
        from backend.langgraph.graph_v3 import _route_after_verification
        assert _route_after_verification({"verification_passed": False}) == "fallback"

    def test_route_after_verification_default_passes(self):
        """If verification_passed is not set, default to passing."""
        from backend.langgraph.graph_v3 import _route_after_verification
        assert _route_after_verification({}) == "end"

    def test_graph_edges_processing_to_verifier(self):
        """Processing nodes should edge to verifier, not END."""
        from backend.langgraph.graph_v3 import create_insurance_graph_v3
        graph = create_insurance_graph_v3()
        edges = graph.get_graph().edges
        processing_targets = set()
        for edge in edges:
            if edge.source in ("general", "specific_fact", "comparison"):
                processing_targets.add(edge.target)
        assert "verifier" in processing_targets
        assert "__end__" not in processing_targets


# ============================================================================
# 7. API V3 Tests
# ============================================================================

class TestAPIV3:
    """Test v3 API endpoint registration and response models."""

    def test_v3_router_has_correct_routes(self):
        from backend.api_v3 import router
        paths = [r.path for r in router.routes]
        assert "/api/chat/v3" in paths
        assert "/api/chat/v3/health" in paths

    def test_v3_routes_in_main_app(self):
        from backend.api import app
        paths = [r.path for r in app.routes if hasattr(r, "path")]
        assert "/api/chat/v3" in paths
        assert "/api/chat/v3/health" in paths

    def test_v3_request_validation(self):
        from backend.api_v3 import ChatV3Request
        req = ChatV3Request(question="What is copayment?")
        assert req.question == "What is copayment?"
        assert req.policy_ids == []

    def test_v3_request_strips_whitespace(self):
        from backend.api_v3 import ChatV3Request
        req = ChatV3Request(question="  What is copayment?  ")
        assert req.question == "What is copayment?"

    def test_v3_request_rejects_short_question(self):
        from backend.api_v3 import ChatV3Request
        with pytest.raises(Exception):
            ChatV3Request(question="a")

    def test_v3_request_rejects_long_question(self):
        from backend.api_v3 import ChatV3Request
        with pytest.raises(Exception):
            ChatV3Request(question="x" * 1001)

    @pytest.mark.asyncio
    async def test_v3_health_endpoint(self):
        from backend.api_v3 import chat_v3_health
        result = await chat_v3_health()
        assert result["status"] == "healthy"
        assert result["version"] == "v3"
        assert result["graph_compiled"] is True
        assert "verifier" in result["features"]
        assert "fallback" in result["features"]


# ============================================================================
# 8. Exports Tests
# ============================================================================

class TestExports:
    """Test that all v3 components are properly exported."""

    def test_nodes_init_exports(self):
        from backend.langgraph.nodes import verifier_node, fallback_node
        assert callable(verifier_node)
        assert callable(fallback_node)

    def test_langgraph_init_exports(self):
        from backend.langgraph import get_compiled_graph_v3
        assert callable(get_compiled_graph_v3)

    def test_models_exports(self):
        from backend.langgraph.models import VerifierOutput, ChatV3Response
        assert VerifierOutput is not None
        assert ChatV3Response is not None

    def test_state_exports(self):
        from backend.langgraph.state import create_initial_state_v3
        assert callable(create_initial_state_v3)

    def test_prompts_exports(self):
        from backend.prompts import VERIFIER_PROMPT, FALLBACK_PROMPT
        assert isinstance(VERIFIER_PROMPT, str)
        assert isinstance(FALLBACK_PROMPT, str)


# ============================================================================
# 9. Integration-style Tests (mocked LLM calls)
# ============================================================================

class TestIntegration:
    """Integration tests with mocked LLM calls to test full flow logic."""

    @pytest.mark.asyncio
    async def test_verifier_pass_flow_no_fallback(self):
        from backend.langgraph.graph_v3 import _route_after_verification
        assert _route_after_verification({"verification_passed": True, "verification_score": 0.9}) == "end"

    @pytest.mark.asyncio
    async def test_verifier_fail_flow_triggers_fallback(self):
        from backend.langgraph.graph_v3 import _route_after_verification
        assert _route_after_verification({"verification_passed": False, "verification_score": 0.3}) == "fallback"

    @pytest.mark.asyncio
    async def test_full_verifier_to_fallback_flow(self):
        """Test verifier detecting failure -> fallback regenerating."""
        from backend.langgraph.nodes.verifier_node import verifier_node
        from backend.langgraph.nodes.fallback_node import fallback_node
        vmod = _get_verifier_module()
        fmod = _get_fallback_module()

        # Step 1: Verifier detects failure
        verifier_resp = MagicMock()
        verifier_resp.text = json.dumps({
            "verdict": "FAIL", "alignment_score": 0.3,
            "missing_aspects": ["specific policy data"],
            "is_misclassified": True, "suggested_classification": "SPECIFIC_FACT",
            "reasoning": "Too generic"
        })
        mock_vclient = MagicMock()
        mock_vclient.models.generate_content.return_value = verifier_resp

        old_v = vmod._client
        vmod._client = mock_vclient
        try:
            state = {
                "question": "What is the waiting period in my policy?",
                "response": "<p>Waiting periods typically range from...</p>",
                "classification": "GENERAL_CONCEPT", "node_executed": "general_node",
            }
            verifier_result = await verifier_node(state)
        finally:
            vmod._client = old_v

        assert verifier_result["verification_passed"] is False
        assert verifier_result["original_response"] == state["response"]

        # Step 2: Merge verifier result into state (as LangGraph would)
        state.update(verifier_result)
        state["selected_policies"] = []
        state["chat_history"] = []

        # Step 3: Fallback regenerates
        fallback_resp = MagicMock()
        fallback_resp.text = "1. **Initial waiting period**: 30 days.\n2. **PED waiting**: 2 years."
        mock_fclient = MagicMock()
        mock_fclient.models.generate_content.return_value = fallback_resp

        old_f = fmod._client
        fmod._client = mock_fclient
        try:
            fallback_result = await fallback_node(state)
        finally:
            fmod._client = old_f

        assert fallback_result["is_fallback"] is True
        assert fallback_result["node_executed"] == "fallback_node"
        assert "30 days" in fallback_result["response"]
