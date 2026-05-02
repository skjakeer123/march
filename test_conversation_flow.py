"""
Simulate a real user conversation flow to test intent classification + routing:

1. Compare copayment between two policies  (COMPARISON)
2. "What do you mean by 20% copayment?"    (should be GENERAL — concept question)
3. "Does it apply to all claims?"           (ambiguous — no policy named, but refers to context)
4. "What about the waiting period?"         (indirect policy question — no name)
5. "Is this policy better than market avg?" (DATABASE_QUERY — needs market data)
6. "Tell me more about the exclusions"      (POLICY_SPECIFIC — refers to selected policy)
7. "What other features does it have?"      (POLICY_SPECIFIC — indirect)
"""
import asyncio
import sys
import os
import re

sys.path.insert(0, os.path.dirname(__file__))
from dotenv import load_dotenv
load_dotenv()

from backend.intent_classifier import IntentClassifier, Intent
from backend.gemini_service import GeminiPolicyService
from backend.general_qa import GeneralQAHandler
from backend.comparison_service import ComparisonService
from backend.database import PolicyDatabaseV2
from backend.cache import cache


def strip_html(text):
    return re.sub(r'<[^>]+>', ' ', text).strip()[:200]


async def main():
    # Init services
    db = PolicyDatabaseV2()
    classifier = IntentClassifier()
    gemini_service = GeminiPolicyService()
    general_qa = GeneralQAHandler()
    comparison_service = ComparisonService()

    # Pick two policies with copay data
    policy_a = db.get_policy_by_id("ADITYABIRLA-CAPITAL-ACTIV-ONE-MAX")
    policy_b = db.get_policy_by_id("ADITYABIRLA-CAPITAL-ACTIV-HEALTH-PLATINUM-ESSENTIAL")

    if not policy_a or not policy_b:
        print("ERROR: Could not load test policies")
        return

    policy_a_name = policy_a['plan_name']
    policy_b_name = policy_b['plan_name']
    print(f"Policy A: {policy_a_name} ({policy_a['provider_name']})")
    print(f"Policy B: {policy_b_name} ({policy_b['provider_name']})")
    print()

    two_policies = [policy_a, policy_b]
    one_policy = [policy_a]  # Simulates user having Policy A selected
    sample_names = [policy_a_name, policy_b_name, "Star Health", "ICICI Lombard"]

    # Build chat history as conversation progresses
    chat_history = []

    # ── Conversation turns ──
    turns = [
        {
            "question": "Can you compare the copayment between these two policies?",
            "selected_policies": two_policies,
            "description": "STEP 1: Compare copayment (2 policies selected)",
            "expected_intent": "COMPARISON",
        },
        {
            "question": "What do you mean by 20% copayment?",
            "selected_policies": one_policy,
            "description": "STEP 2: Concept clarification — no policy named, asking what 20% copay means",
            "expected_intent": "GENERAL",
        },
        {
            "question": "Does it apply to all claims?",
            "selected_policies": one_policy,
            "description": "STEP 3: Indirect follow-up — 'it' refers to copay in selected policy",
            "expected_intent": "POLICY_SPECIFIC",
        },
        {
            "question": "What about the waiting period?",
            "selected_policies": one_policy,
            "description": "STEP 4: Indirect feature question — no policy name mentioned",
            "expected_intent": "POLICY_SPECIFIC",
        },
        {
            "question": "Is this policy better than the market average?",
            "selected_policies": one_policy,
            "description": "STEP 5: Market comparison — needs DB data, not just policy doc",
            "expected_intent": "DATABASE_QUERY",
        },
        {
            "question": "Tell me more about the exclusions",
            "selected_policies": one_policy,
            "description": "STEP 6: Policy-specific — refers to selected policy's exclusions",
            "expected_intent": "POLICY_SPECIFIC",
        },
        {
            "question": "What other features does it have?",
            "selected_policies": one_policy,
            "description": "STEP 7: Indirect feature listing — 'it' = selected policy",
            "expected_intent": "POLICY_SPECIFIC",
        },
    ]

    passed = 0
    failed = 0

    for i, turn in enumerate(turns):
        cache.clear()  # Clear to force fresh classification each time

        question = turn["question"]
        selected = turn["selected_policies"]
        expected = turn["expected_intent"]
        desc = turn["description"]

        print("=" * 70)
        print(f"  {desc}")
        print(f"  Q: \"{question}\"")
        print(f"  Policies selected: {[p['plan_name'] for p in selected]}")
        print()

        # Classify
        classification = await classifier.classify_intent(
            question=question,
            selected_policies=selected,
            available_policies=sample_names,
        )

        intent = classification["intent"]
        confidence = classification["confidence"]
        reasoning = classification.get("reasoning", "")[:120]

        intent_match = intent == expected
        if intent_match:
            passed += 1
        else:
            failed += 1

        icon = "✓" if intent_match else "✗"
        print(f"  {icon} Intent: {intent} (expected {expected}) — conf={confidence:.2f}")
        print(f"    Reasoning: {reasoning}")
        print()

        # Execute the handler to verify end-to-end
        try:
            if intent == "COMPARISON" and len(selected) >= 2:
                result = await comparison_service.compare_policies(
                    question=question,
                    policies=selected,
                    chat_history=chat_history,
                )
                success = result.get("success", False)
                response = strip_html(result.get("response", ""))
                print(f"  Handler: ComparisonService → {'OK' if success else 'FAIL'}")
                print(f"  Response: {response}...")

            elif intent == "POLICY_SPECIFIC" and len(selected) >= 1:
                pid = selected[0].get('policy_id') or selected[0].get('id')
                result = await gemini_service.ask_policy_question(
                    policy_id=str(pid),
                    question=question,
                    chat_history=chat_history,
                )
                success = result.get("success", False)
                response = strip_html(result.get("response_text", result.get("response", "")))
                print(f"  Handler: GeminiPolicyService → {'OK' if success else 'FAIL'}")
                if not success:
                    print(f"  ERROR: {result.get('error', 'unknown')}")
                else:
                    print(f"  Response: {response}...")

            elif intent == "GENERAL":
                result = await general_qa.answer_general_question(
                    question=question,
                    chat_history=chat_history,
                )
                response = strip_html(result.get("response", ""))
                print(f"  Handler: GeneralQAHandler → OK")
                print(f"  Response: {response}...")

            elif intent == "DATABASE_QUERY":
                # We don't have sql_generator easily callable here; just confirm intent
                print(f"  Handler: SQLQueryGenerator (skipped — intent classification confirmed)")

        except Exception as e:
            print(f"  Handler ERROR: {e}")

        # Add to chat history for next turn
        chat_history.append({"role": "user", "content": question})
        chat_history.append({"role": "assistant", "content": f"[Response for: {question}]"})
        print()

    print("=" * 70)
    print(f"RESULTS: {passed}/{passed + failed} intents classified correctly")
    if failed > 0:
        print(f"  {failed} misclassification(s) detected")
    else:
        print("  All intent classifications matched expectations!")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
