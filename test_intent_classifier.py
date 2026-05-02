"""
Tests for the intent classifier changes:
  1. Heuristic confidence guard (unit tests — no API calls)
  2. Full LLM classification with improved prompt (live Gemini calls)
"""
import asyncio
import sys
import os
import json

# Add project root to path so we can import backend modules
sys.path.insert(0, os.path.dirname(__file__))

from dotenv import load_dotenv
load_dotenv()

from backend.intent_classifier import IntentClassifier, Intent

# ──────────────────────────────────────────────────────────────
# PART 1: Unit tests for _apply_heuristics (no API calls)
# ──────────────────────────────────────────────────────────────

def test_heuristics():
    classifier = IntentClassifier()
    passed = 0
    failed = 0
    results = []

    def run(name, question, selected_policies, llm_result, expected_intent):
        nonlocal passed, failed
        # Deep-copy to avoid mutation across tests
        result_copy = json.loads(json.dumps(llm_result))
        output = classifier._apply_heuristics(question, selected_policies, result_copy)
        actual = output["intent"]
        status = "PASS" if actual == expected_intent else "FAIL"
        if status == "PASS":
            passed += 1
        else:
            failed += 1
        results.append((status, name, expected_intent, actual, output.get("confidence")))

    one_policy = [{"id": "p1", "name": "HDFC Optima Secure"}]
    two_policies = [
        {"id": "p1", "name": "HDFC Optima Secure"},
        {"id": "p2", "name": "Bajaj Allianz Health Guard"},
    ]

    # ── Test 1: High-confidence LLM says DATABASE_QUERY with 1 policy ──
    # Old behavior: heuristic would OVERRIDE to POLICY_SPECIFIC
    # New behavior: confidence >= 0.80 → trust LLM, skip heuristics
    run(
        "High-conf LLM DATABASE_QUERY not overridden (1 policy)",
        "Is this policy good compared to the market average?",
        one_policy,
        {"intent": "DATABASE_QUERY", "confidence": 0.85, "reasoning": "Needs market data"},
        "DATABASE_QUERY",
    )

    # ── Test 2: High-confidence LLM says GENERAL, no policies ──
    # Should be trusted as-is
    run(
        "High-conf LLM GENERAL trusted (no policy)",
        "What is copayment in health insurance?",
        None,
        {"intent": "GENERAL", "confidence": 0.92, "reasoning": "Concept question"},
        "GENERAL",
    )

    # ── Test 3: Low-confidence LLM + 1 policy + no comparison words ──
    # Heuristic SHOULD override to POLICY_SPECIFIC
    run(
        "Low-conf overridden to POLICY_SPECIFIC (1 policy, no compare words)",
        "What are the exclusions?",
        one_policy,
        {"intent": "GENERAL", "confidence": 0.55, "reasoning": "Unsure"},
        "POLICY_SPECIFIC",
    )

    # ── Test 4: Low-conf LLM + 1 policy + market comparison language ──
    # Heuristic should NOT force POLICY_SPECIFIC because question has "market average"
    run(
        "Low-conf with market language stays DATABASE_QUERY (1 policy)",
        "Is this policy better than market average?",
        one_policy,
        {"intent": "DATABASE_QUERY", "confidence": 0.60, "reasoning": "Market comparison"},
        "DATABASE_QUERY",
    )

    # ── Test 5: 2 policies + comparison keyword → always COMPARISON ──
    # This should fire regardless of confidence
    run(
        "2 policies + compare keyword → COMPARISON (even high-conf other intent)",
        "Compare these two policies on maternity",
        two_policies,
        {"intent": "GENERAL", "confidence": 0.90, "reasoning": "Misclassified"},
        "COMPARISON",
    )

    # ── Test 6: 2 policies + "difference" → COMPARISON ──
    run(
        "2 policies + difference keyword → COMPARISON",
        "What is the difference in room rent?",
        two_policies,
        {"intent": "POLICY_SPECIFIC", "confidence": 0.70, "reasoning": ""},
        "COMPARISON",
    )

    # ── Test 7: Low-conf GENERAL + DB keywords → DATABASE_QUERY ──
    run(
        "Low-conf GENERAL + 'which policies' → DATABASE_QUERY",
        "Which policies have CSR above 95?",
        None,
        {"intent": "GENERAL", "confidence": 0.50, "reasoning": ""},
        "DATABASE_QUERY",
    )

    # ── Test 8: High-conf POLICY_SPECIFIC not overridden by concept keywords ──
    # "What is" + "insurance" keywords exist but LLM is confident
    run(
        "High-conf POLICY_SPECIFIC not overridden despite concept keywords",
        "What is the waiting period for this insurance policy?",
        one_policy,
        {"intent": "POLICY_SPECIFIC", "confidence": 0.88, "reasoning": "Policy-specific question"},
        "POLICY_SPECIFIC",
    )

    # ── Test 9: 1 policy + "better than" → should NOT force POLICY_SPECIFIC ──
    run(
        "Low-conf + 'better than' keeps DATABASE_QUERY (1 policy)",
        "Are there policies better than this one?",
        one_policy,
        {"intent": "DATABASE_QUERY", "confidence": 0.65, "reasoning": "Needs search"},
        "DATABASE_QUERY",
    )

    # ── Test 10: No policies + concept question + low confidence → GENERAL ──
    run(
        "Low-conf concept question → GENERAL override (no policy)",
        "How does cashless insurance work?",
        None,
        {"intent": "DATABASE_QUERY", "confidence": 0.45, "reasoning": ""},
        "GENERAL",
    )

    # ── Print results ──
    print("=" * 70)
    print("PART 1: _apply_heuristics UNIT TESTS (no API calls)")
    print("=" * 70)
    for status, name, expected, actual, conf in results:
        icon = "✓" if status == "PASS" else "✗"
        print(f"  {icon} {status}  {name}")
        if status == "FAIL":
            print(f"           Expected: {expected}  |  Got: {actual}  (conf={conf})")
    print(f"\n  Results: {passed} passed, {failed} failed out of {passed + failed}")
    print()
    return failed == 0


# ──────────────────────────────────────────────────────────────
# PART 2: Live LLM classification tests (calls Gemini API)
# ──────────────────────────────────────────────────────────────

async def test_llm_classification():
    classifier = IntentClassifier()
    # Clear cache so every test hits the LLM
    from backend.cache import cache
    cache.clear()

    test_cases = [
        # (question, selected_policies, expected_intent, description)
        (
            "What is co-payment?",
            None,
            "GENERAL",
            "Concept question, no policy",
        ),
        (
            "Which policies have claim settlement ratio above 95%?",
            None,
            "DATABASE_QUERY",
            "Database filter question",
        ),
        (
            "What are the exclusions in this policy?",
            [{"id": "p1", "name": "HDFC Optima Secure"}],
            "POLICY_SPECIFIC",
            "Policy detail question, 1 policy selected",
        ),
        (
            "Compare maternity coverage between these policies",
            [
                {"id": "p1", "name": "HDFC Optima Secure"},
                {"id": "p2", "name": "Bajaj Allianz Health Guard"},
            ],
            "COMPARISON",
            "Comparison question, 2 policies selected",
        ),
        (
            "Is this policy good compared to the market average?",
            [{"id": "p1", "name": "HDFC Optima Secure"}],
            "DATABASE_QUERY",
            "TRICKY: 1 policy but needs market data → DATABASE_QUERY",
        ),
        (
            "Show me policies better than this one",
            [{"id": "p1", "name": "HDFC Optima Secure"}],
            "DATABASE_QUERY",
            "TRICKY: 1 policy but needs database search → DATABASE_QUERY",
        ),
        (
            "What are common exclusions in health insurance?",
            None,
            "GENERAL",
            "Generic concept, no policy needed",
        ),
        (
            "Which of these two has lower copay?",
            [
                {"id": "p1", "name": "HDFC Optima Secure"},
                {"id": "p2", "name": "Bajaj Allianz Health Guard"},
            ],
            "COMPARISON",
            "Comparison question between 2 selected policies",
        ),
    ]

    print("=" * 70)
    print("PART 2: LIVE LLM CLASSIFICATION TESTS (Gemini API)")
    print("=" * 70)

    passed = 0
    failed = 0

    for question, policies, expected, desc in test_cases:
        try:
            result = await classifier.classify_intent(
                question=question,
                selected_policies=policies,
                available_policies=["HDFC Optima Secure", "Bajaj Allianz Health Guard",
                                    "Star Health", "ICICI Lombard", "Niva Bupa"],
            )
            actual = result["intent"]
            confidence = result["confidence"]
            status = "PASS" if actual == expected else "FAIL"
            icon = "✓" if status == "PASS" else "✗"

            if status == "PASS":
                passed += 1
            else:
                failed += 1

            print(f"  {icon} {status}  {desc}")
            print(f"           Q: \"{question}\"")
            print(f"           Expected: {expected}  |  Got: {actual}  (conf={confidence:.2f})")
            print(f"           Reasoning: {result.get('reasoning', 'N/A')[:100]}")
            print()

            # Clear cache between tests
            cache.clear()
        except Exception as e:
            failed += 1
            print(f"  ✗ ERROR  {desc}")
            print(f"           {e}")
            print()

    print(f"  Results: {passed} passed, {failed} failed out of {passed + failed}")
    print()
    return failed == 0


# ──────────────────────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print()
    heuristic_ok = test_heuristics()

    print()
    llm_ok = asyncio.run(test_llm_classification())

    print("=" * 70)
    if heuristic_ok and llm_ok:
        print("ALL TESTS PASSED")
    else:
        parts = []
        if not heuristic_ok:
            parts.append("Heuristic tests")
        if not llm_ok:
            parts.append("LLM tests")
        print(f"SOME FAILURES: {', '.join(parts)}")
    print("=" * 70)
    sys.exit(0 if (heuristic_ok and llm_ok) else 1)
