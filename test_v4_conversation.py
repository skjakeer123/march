"""
Conversational test for v4 LangGraph.

Simulates a real user session:
  - Starts with a general question (no policies)
  - Picks a single policy → asks specific questions
  - Sends a vague follow-up → expects clarification
  - Picks a suggested question → gets a real answer
  - Adds a second policy → asks a clear comparison
  - Sends a vague comparison → expects clarification
  - Picks a suggested comparison → gets a real answer
"""

import asyncio
import logging
import sys
import os
import textwrap

sys.path.insert(0, os.path.dirname(__file__))

logging.basicConfig(level=logging.WARNING)
# Only show our test output + key node logs
for name in [
    "backend.langgraph.router",
    "backend.langgraph.nodes.specific_fact_clarifier_node",
    "backend.langgraph.nodes.comparison_clarifier_node",
    "backend.langgraph.nodes.verifier_node",
]:
    logging.getLogger(name).setLevel(logging.INFO)

from backend.langgraph.graph_v4 import get_compiled_graph_v4
from backend.database import PolicyDatabaseV2


# ── helpers ──────────────────────────────────────────────────────────

def strip_html(text: str) -> str:
    """Crude HTML tag stripper for display."""
    import re
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def make_state(question, policies, chat_history):
    """Build a fresh v4 initial state dict."""
    return {
        "question": question,
        "selected_policies": policies,
        "full_policies": [],
        "chat_history": chat_history,
        "user_id": None,
        "is_premium": True,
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
        "prompt_info": {
            "router_prompt": "default",
            "handler_prompt": "default",
            "prompt_preview": None,
        },
        "verification_passed": None,
        "verification_reasoning": None,
        "verification_score": None,
        "missing_aspects": [],
        "detected_misclassification": False,
        "suggested_classification": None,
        "is_fallback": False,
        "original_response": None,
        "original_node_executed": None,
        "clarification_action": None,
        "clarification_reasoning": None,
        "is_clarification": False,
        "suggested_questions": [],
        "original_pre_clarification_response": None,
        "retry_count": 0,
        "rephrased_question": None,
    }


class Conversation:
    """Keeps rolling chat history and pretty-prints each turn."""

    def __init__(self, graph):
        self.graph = graph
        self.history = []          # [{role, content}, ...]
        self.policies = []         # PolicyInfo dicts currently selected
        self.turn = 0

    def set_policies(self, policy_infos):
        self.policies = policy_infos
        names = ", ".join(p["name"] for p in policy_infos)
        print(f"\n  [Selected policies: {names}]")

    async def ask(self, question: str) -> dict:
        self.turn += 1

        # append user message to history
        self.history.append({"role": "user", "content": question})

        state = make_state(question, self.policies, self.history)
        result = await self.graph.ainvoke(state)

        # extract key fields
        cls        = result.get("classification", "?")
        node       = result.get("node_executed", "?")
        clar       = result.get("clarification_action")
        is_clar    = result.get("is_clarification", False)
        sugg       = result.get("suggested_questions", [])
        resp_raw   = result.get("response", "") or ""
        resp_short = strip_html(resp_raw)[:220]
        v_pass     = result.get("verification_passed")
        v_score    = result.get("verification_score")
        is_fb      = result.get("is_fallback", False)

        # append bot reply to history
        self.history.append({"role": "bot", "content": strip_html(resp_raw)[:500]})

        # ── pretty print ──
        print(f"\n{'─'*72}")
        print(f"  Turn {self.turn}  USER: {question}")
        print(f"{'─'*72}")
        print(f"  Route   : {cls} → {node}")
        if clar and clar != "NONE":
            print(f"  Clarify : {clar}  (is_clarification={is_clar})")
        if sugg:
            print(f"  Suggestions:")
            for i, s in enumerate(sugg, 1):
                print(f"    {i}. {s}")
        if v_score is not None:
            print(f"  Verify  : {'PASS' if v_pass else 'FAIL'} (score={v_score})"
                  + (" → fallback" if is_fb else ""))
        print(f"  BOT     : {textwrap.fill(resp_short, width=68, subsequent_indent='            ')}")
        print(f"{'─'*72}")

        return result


# ── main conversation ────────────────────────────────────────────────

async def run_conversation():
    print("=" * 72)
    print("  V4 CONVERSATIONAL TEST")
    print("=" * 72)

    # load graph
    graph = get_compiled_graph_v4()
    print("  Graph v4 compiled OK\n")

    # load two real policies from DB
    db = PolicyDatabaseV2()
    all_pols = db.get_all_policies(limit=50)

    # pick two from different providers
    pol_a = pol_b = None
    for p in all_pols:
        pid = p.get("policy_id") or p.get("id")
        name = p.get("plan_name", "?")
        prov = p.get("provider_name", "?")
        if "HDFC" in prov.upper() and pol_a is None:
            pol_a = {"id": pid, "name": name, "provider": prov}
        if "CARE" in prov.upper() and "Freedom" not in name and pol_b is None:
            pol_b = {"id": pid, "name": name, "provider": prov}
        if pol_a and pol_b:
            break

    # fallbacks in case providers not found
    if not pol_a:
        pol_a = {"id": all_pols[0]["policy_id"], "name": all_pols[0]["plan_name"], "provider": all_pols[0]["provider_name"]}
    if not pol_b:
        pol_b = {"id": all_pols[1]["policy_id"], "name": all_pols[1]["plan_name"], "provider": all_pols[1]["provider_name"]}

    print(f"  Policy A: {pol_a['name']} ({pol_a['provider']})")
    print(f"  Policy B: {pol_b['name']} ({pol_b['provider']})")

    conv = Conversation(graph)

    # ── PHASE 1: General question (no policies) ──────────────────
    print("\n\n>>> PHASE 1: General insurance question (no policies selected)")
    await conv.ask("What is the difference between copayment and deductible?")

    # ── PHASE 2: Select one policy, ask specific questions ───────
    print("\n\n>>> PHASE 2: Single policy — specific questions")
    conv.set_policies([pol_a])

    await conv.ask(f"What is the room rent limit in this policy?")

    await conv.ask("Does it cover pre-existing diseases? What is the waiting period?")

    # ── PHASE 3: Vague follow-up → clarifier should kick in ─────
    print("\n\n>>> PHASE 3: Vague follow-up — expecting clarification")
    r3 = await conv.ask("What about that other thing?")

    # ── PHASE 4: Pick a suggested question (if suggestions came) ─
    suggestions = r3.get("suggested_questions", [])
    if suggestions:
        print("\n\n>>> PHASE 4: Picking first suggested question from clarifier")
        await conv.ask(suggestions[0])
    else:
        print("\n\n>>> PHASE 4: No suggestions (clarifier said NONE), asking maternity instead")
        await conv.ask("What is the maternity benefit in this policy?")

    # ── PHASE 5: Add second policy, clear comparison ─────────────
    print("\n\n>>> PHASE 5: Two policies — clear comparison")
    conv.set_policies([pol_a, pol_b])

    await conv.ask(
        f"Compare the claim settlement ratio between {pol_a['name']} and {pol_b['name']}"
    )

    # ── PHASE 6: Vague comparison → clarifier should kick in ─────
    print("\n\n>>> PHASE 6: Vague comparison — expecting clarification")
    r6 = await conv.ask("which is better?")

    # ── PHASE 7: Pick a suggested comparison question ────────────
    comp_suggestions = r6.get("suggested_questions", [])
    if comp_suggestions:
        print("\n\n>>> PHASE 7: Picking first suggested comparison question")
        await conv.ask(comp_suggestions[0])
    else:
        print("\n\n>>> PHASE 7: No suggestions (clarifier said NONE), asking network hospitals")
        await conv.ask("Which policy has more network hospitals?")

    # ── SUMMARY ──────────────────────────────────────────────────
    print("\n\n" + "=" * 72)
    print("  CONVERSATION COMPLETE — all 7 turns finished")
    print("=" * 72)
    print(f"  Total turns: {conv.turn}")
    print(f"  Chat history length: {len(conv.history)} messages")
    print("=" * 72)


if __name__ == "__main__":
    asyncio.run(run_conversation())
