#!/usr/bin/env python3
"""
Test script for semantic similarity in general Q&A
"""
import sys
import os
import asyncio

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from backend.general_qa import GeneralQAHandler

async def test_general_qa_semantic():
    """Test semantic matching in general Q&A"""
    
    print("=" * 80)
    print("🧪 Testing Semantic Similarity for General Q&A")
    print("=" * 80)
    print()
    
    # Initialize handler
    print("📦 Loading GeneralQAHandler with semantic matcher...")
    handler = GeneralQAHandler()
    print("✅ Handler loaded successfully!")
    print()
    
    # Test questions - variations that should match semantically
    test_cases = [
        {
            "category": "Greetings",
            "questions": [
                ("Hi", True, "greeting"),
                ("Hello there", True, "greeting"),
                ("Hey", True, "greeting"),
                ("Good morning", True, "greeting"),
                ("Greetings", True, "greeting"),
            ]
        },
        {
            "category": "Copayment",
            "questions": [
                ("What is copayment", True, "copayment"),
                ("what is copayment?", True, "copayment"),  # With punctuation
                ("Tell me about copayment", True, "copayment"),
                ("Explain co-payment", True, "copayment"),  # Different spelling
                ("copayment meaning", True, "copayment"),  # No question format
                ("What's a copayment?", True, "copayment"),  # Contraction
            ]
        },
        {
            "category": "Policy Recommendation",
            "questions": [
                ("Suggest a policy", True, "policy_recommendation"),
                ("Best policy for me", True, "policy_recommendation"),
                ("Recommend me insurance", True, "policy_recommendation"),
                ("Which policy should I buy", True, "policy_recommendation"),
                ("Best insurance policy", True, "policy_recommendation"),
            ]
        },
        {
            "category": "How to Choose",
            "questions": [
                ("How do I choose", True, "how_to_choose"),
                ("How to select insurance", True, "how_to_choose"),
                ("How to pick insurance", True, "how_to_choose"),
                ("Criteria for selecting insurance", True, "how_to_choose"),
            ]
        },
        {
            "category": "Sum Insured",
            "questions": [
                ("What is sum insured", True, "sum_insured"),
                ("Explain sum insured", True, "sum_insured"),
                ("Coverage amount", True, "sum_insured"),
                ("Insurance coverage limit", True, "sum_insured"),
            ]
        },
        {
            "category": "Common Pitfalls",
            "questions": [
                ("What are the common pitfalls in buying a health insurance policy?", True, "common_pitfalls"),
                ("common mistakes in buying health insurance", True, "common_pitfalls"),
                ("what to avoid when buying insurance", True, "common_pitfalls"),
            ]
        },
        {
            "category": "Salary Based Planning",
            "questions": [
                ("How to factor in my salary before buying a health insurance?", True, "salary_planning"),
                ("factor salary before buying insurance", True, "salary_planning"),
                ("salary consideration for insurance", True, "salary_planning"),
            ]
        },
        {
            "category": "Company vs Individual",
            "questions": [
                ("I have a company provided group medical insurance, should I buy a separate policy?", True, "company_vs_individual"),
                ("company insurance separate policy", True, "company_vs_individual"),
                ("group insurance vs individual", True, "company_vs_individual"),
            ]
        },
        {
            "category": "Base vs Top-up",
            "questions": [
                ("What is the difference between base policy and a top up?", True, "base_vs_topup"),
                ("base policy vs top up", True, "base_vs_topup"),
                ("difference between base and top up insurance", True, "base_vs_topup"),
            ]
        },
        {
            "category": "Premium Factors",
            "questions": [
                ("What factor influence the insurance premiums?", True, "premium_factors"),
                ("what affects premium", True, "premium_factors"),
                ("factors affecting insurance cost", True, "premium_factors"),
            ]
        }
    ]
    
    print("🎯 Testing Questions:")
    print("-" * 80)
    
    total_tests = 0
    passed_tests = 0
    
    for test_category in test_cases:
        category_name = test_category["category"]
        questions = test_category["questions"]
        
        print(f"\n📋 {category_name}:")
        print("-" * 80)
        
        for question, should_match, expected_category in questions:
            total_tests += 1
            
            # Test with the handler
            result = await handler.answer_general_question(question, chat_history=[])
            
            # Check if it matched semantically
            is_semantic = result.get("source") == "semantic_quick_response"
            matched_category = result.get("category", "")
            success = result.get("success", False)
            
            if should_match:
                if expected_category is None:
                    # Just check if we got a valid response (semantic or legacy)
                    if success and result.get("response"):
                        status = "✅"
                        passed_tests += 1
                    else:
                        status = "❌"
                        print(f"   No valid response. Source: {result.get('source')}")
                else:
                    # Should match semantically with specific category
                    if is_semantic and matched_category == expected_category and success:
                        status = "✅"
                        passed_tests += 1
                    else:
                        status = "❌"
                        print(f"   Expected: {expected_category}, Got: {matched_category}, Source: {result.get('source')}")
            else:
                # Should not match
                if not is_semantic:
                    status = "✅"
                    passed_tests += 1
                else:
                    status = "❌"
            
            # Truncate response for display
            response_preview = result.get("response", "")[:60].replace("\n", " ")
            print(f"{status} '{question}' → {matched_category or 'N/A'}")
            print(f"   Response: {response_preview}...")
    
    print()
    print("-" * 80)
    
    # Summary
    percentage = (passed_tests / total_tests) * 100
    
    print()
    print("📊 RESULTS:")
    print(f"   Passed: {passed_tests}/{total_tests} ({percentage:.1f}%)")
    print()
    
    if percentage == 100:
        print("🎉 All tests passed! Semantic matching is working correctly for general Q&A!")
    elif percentage >= 80:
        print("⚠️  Most tests passed, good performance")
    else:
        print("❌ Many tests failed. Check thresholds and reference questions")
    
    print()
    print("=" * 80)
    
    return percentage >= 80

if __name__ == "__main__":
    success = asyncio.run(test_general_qa_semantic())
    sys.exit(0 if success else 1)

