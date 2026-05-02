"""
Test: Verify premium-related questions are routed to PDF-based analysis.

Compares routing behavior for:
  - Premium question (should → complex → PDF)
  - Simple question  (should → simple → JSON)
"""

import asyncio
import logging
import sys
import os

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(__file__))

from dotenv import load_dotenv
load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(name)s | %(message)s")
logger = logging.getLogger("test_premium")

POLICY_ID = "ADITYABIRLA-CAPITAL-ACTIV-ONE-MAX"

TEST_CASES = [
    {
        "label": "PREMIUM question (should use PDF)",
        "question": "What is the premium for this policy?",
    },
    {
        "label": "SIMPLE question (should use JSON)",
        "question": "Does this policy cover maternity?",
    },
]


async def run_test(label: str, question: str):
    """Run a single question through the full LangGraph pipeline."""
    from backend.langgraph.graph import get_compiled_graph
    from backend.langgraph.state import create_initial_state
    from backend.database import PolicyDatabaseV2

    db = PolicyDatabaseV2()
    policy = db.get_policy_by_id(POLICY_ID)
    if not policy:
        print(f"ERROR: Policy {POLICY_ID} not found in database")
        return

    selected_policies = [{
        "id": POLICY_ID,
        "name": policy.get("plan_name", ""),
        "provider": policy.get("provider_name", ""),
    }]

    initial_state = create_initial_state(
        question=question,
        selected_policies=selected_policies,
        chat_history=[],
        user_id=None,
        full_policies=[policy],
    )

    graph = get_compiled_graph()
    final_state = await graph.ainvoke(initial_state)

    # Extract key fields
    intent = final_state.get("classification", "?")
    node = final_state.get("node_executed", "?")
    prompt_info = final_state.get("prompt_info", {})
    analysis_method = prompt_info.get("analysis_method", "unknown")
    complexity = prompt_info.get("question_complexity", "unknown")

    print("\n" + "=" * 70)
    print(f"TEST: {label}")
    print(f"  Question       : {question}")
    print(f"  Intent          : {intent}")
    print(f"  Node executed   : {node}")
    print(f"  Complexity      : {complexity}")
    print(f"  Analysis method : {analysis_method}")
    print(f"  Prompt info     : {prompt_info}")
    print("=" * 70)

    return {
        "label": label,
        "analysis_method": analysis_method,
        "complexity": complexity,
    }


async def main():
    results = []
    for tc in TEST_CASES:
        result = await run_test(tc["label"], tc["question"])
        if result:
            results.append(result)

    # Summary
    print("\n\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    for r in results:
        pdf_used = "pdf" in r["analysis_method"].lower()
        status = "PASS" if (
            ("PREMIUM" in r["label"] and pdf_used) or
            ("SIMPLE" in r["label"] and not pdf_used)
        ) else "FAIL"
        print(f"  [{status}] {r['label']}")
        print(f"        complexity={r['complexity']}  method={r['analysis_method']}")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
