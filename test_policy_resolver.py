"""
Test resolve_target_policy and the full POLICY_SPECIFIC routing with:

1. Two policies selected — user names one explicitly
2. Two policies selected — user names the OTHER one explicitly
3. Two policies selected — ambiguous "it" / no name → fallback to [0]
4. One policy selected — user asks about a DIFFERENT policy not in selection
5. No policies selected — user names a policy by name → DB lookup
6. No policies selected — no entity → returns None (prompt user to select)
"""
import asyncio
import sys
import os
import re

sys.path.insert(0, os.path.dirname(__file__))
from dotenv import load_dotenv
load_dotenv()

from backend.intent_classifier import IntentClassifier
from backend.gemini_service import GeminiPolicyService
from backend.database import PolicyDatabaseV2
from backend.cache import cache


def strip_html(text):
    return re.sub(r'<[^>]+>', ' ', text).strip()[:200]


async def main():
    db = PolicyDatabaseV2()
    classifier = IntentClassifier()
    gemini_service = GeminiPolicyService()

    # Load real policies
    policy_a = db.get_policy_by_id("ADITYABIRLA-CAPITAL-ACTIV-ONE-MAX")
    policy_b = db.get_policy_by_id("ADITYABIRLA-CAPITAL-ACTIV-HEALTH-PLATINUM-ESSENTIAL")

    # A third policy NOT in the selection — for the "different policy" test
    all_names = db.get_policy_names_list()
    # pick one that's neither policy_a nor policy_b
    third = None
    for row in all_names:
        if row["policy_id"] not in (
            "ADITYABIRLA-CAPITAL-ACTIV-ONE-MAX",
            "ADITYABIRLA-CAPITAL-ACTIV-HEALTH-PLATINUM-ESSENTIAL",
        ):
            third = row
            break

    policy_a_name = policy_a["plan_name"]
    policy_b_name = policy_b["plan_name"]
    third_name = third["plan_name"] if third else "Unknown"

    print(f"Policy A: {policy_a_name}")
    print(f"Policy B: {policy_b_name}")
    print(f"Third (not selected): {third_name}")
    print()

    two_policies = [policy_a, policy_b]
    one_policy_a = [policy_a]
    sample_names = [policy_a_name, policy_b_name, third_name, "Star Health"]

    # Import resolve_target_policy from api module
    # We can't easily import it from api.py (FastAPI init side-effects),
    # so we replicate the function locally for the unit test, then do
    # a live end-to-end test via GeminiPolicyService.

    from backend.api import resolve_target_policy

    tests = [
        # (description, question, selected_policies, expected_policy_name_substring, run_gemini)
        (
            "TEST 1: 2 selected — user names Policy A explicitly",
            f"What are the exclusions in {policy_a_name}?",
            two_policies,
            policy_a_name,
            True,
        ),
        (
            "TEST 2: 2 selected — user names Policy B explicitly",
            f"What is the waiting period in {policy_b_name}?",
            two_policies,
            policy_b_name,
            True,
        ),
        (
            "TEST 3: 2 selected — ambiguous 'it' → should fallback to [0]",
            "What other features does it have?",
            two_policies,
            policy_a_name,  # first in list
            True,
        ),
        (
            f"TEST 4: 1 selected (A) — user asks about different policy ({third_name})",
            f"Tell me about the copayment in {third_name}",
            one_policy_a,
            third_name,
            True,
        ),
        (
            f"TEST 5: No policies selected — user names {policy_b_name} → DB lookup",
            f"What is the room rent limit in {policy_b_name}?",
            [],
            policy_b_name,
            True,
        ),
        (
            "TEST 6: No policies selected — no entity → returns None",
            "What about the exclusions?",
            [],
            None,  # expect None
            False,
        ),
    ]

    passed = 0
    failed = 0

    for desc, question, selected, expected_name, run_gemini in tests:
        cache.clear()
        print("=" * 70)
        print(f"  {desc}")
        print(f"  Q: \"{question}\"")
        print(f"  Selected: {[p['plan_name'] for p in selected]}")
        print()

        # Step 1: classify to get entities
        classification = await classifier.classify_intent(
            question=question,
            selected_policies=selected,
            available_policies=sample_names,
        )
        entity_names = classification.get("entities", {}).get("policy_names", [])
        print(f"  Classifier intent={classification['intent']} conf={classification['confidence']:.2f}")
        print(f"  Extracted entities: {entity_names}")

        # Step 2: resolve target policy
        resolved = resolve_target_policy(classification, selected)

        if expected_name is None:
            # Expect None
            ok = resolved is None
            resolved_name = "None"
        else:
            resolved_name = resolved.get("plan_name", "???") if resolved else "None"
            ok = expected_name.lower() in resolved_name.lower()

        icon = "✓" if ok else "✗"
        if ok:
            passed += 1
        else:
            failed += 1

        print(f"  {icon} Resolved to: {resolved_name} (expected: {expected_name})")

        # Step 3: run Gemini to confirm end-to-end works
        if run_gemini and resolved:
            pid = resolved.get("policy_id") or resolved.get("id")
            result = await gemini_service.ask_policy_question(
                policy_id=str(pid),
                question=question,
                chat_history=[],
            )
            if result["success"]:
                preview = strip_html(result.get("response_text", ""))
                print(f"  Gemini OK: {preview}...")
            else:
                print(f"  Gemini FAIL: {result.get('error')}")
        print()

    print("=" * 70)
    print(f"RESULTS: {passed}/{passed + failed} passed")
    if failed:
        print(f"  {failed} failure(s)")
    else:
        print("  All policy resolution tests passed!")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
