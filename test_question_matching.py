import sys
sys.path.insert(0, '.')

from sentence_transformers import SentenceTransformer, util
import torch

# Load the same model used in the app
model = SentenceTransformer('all-MiniLM-L6-v2')

# Test question
test_question = "what are things to consider before buying a policy"

# All categories with their reference questions from general_qa.py
categories = {
    "greeting": [
        "Hi", "Hello", "Hey", "Good morning", "Good afternoon",
        "Good evening", "Greetings", "Hi there", "Hello there"
    ],
    "policy_recommendation": [
        "Suggest a policy", "Best policy", "Recommend a policy",
        "Which policy is best", "What policy should I buy",
        "Best insurance for me", "Suggest me insurance",
        "Which insurance to buy", "Best policy for me"
    ],
    "copayment": [
        "What is copayment", "What is co-payment", "Explain copayment",
        "Tell me about copayment", "What does copayment mean",
        "Co payment meaning", "Define copayment"
    ],
    "sum_insured": [
        "What is sum insured", "Explain sum insured", "Sum insured meaning",
        "What does sum insured mean", "Coverage amount", "Insurance coverage limit"
    ],
    "claim_settlement_ratio": [
        "What is claim settlement ratio", "What is CSR", "Explain claim settlement ratio",
        "Claim settlement ratio meaning", "What does CSR mean",
        "Tell me about claim settlement ratio"
    ],
    "waiting_period": [
        "What is waiting period", "Explain waiting period", "Waiting period meaning",
        "What does waiting period mean", "Tell me about waiting period",
        "When does coverage start"
    ],
    "how_to_compare": [
        "How to compare policies", "How do I compare policies",
        "Compare insurance policies", "How to compare insurance",
        "Policy comparison", "Compare different policies"
    ],
    "insurance_types": [
        "What types of insurance", "Types of insurance", "Insurance types",
        "Different types of insurance", "Kinds of insurance",
        "What insurance types are there"
    ],
    "importance": [
        "Importance of insurance", "Why need insurance", "Why is insurance important",
        "Benefits of insurance", "Why buy insurance", "Why should I have insurance"
    ],
    "how_to_choose": [
        "How do I choose right insurance", "How to choose right policy",
        "What factors to consider when choosing", "Criteria for selecting insurance",
        "What to look for in insurance", "How to evaluate insurance policies",
        "What should I consider before choosing"
    ],
    "common_pitfalls": [
        "Common pitfalls in buying health insurance", "Common mistakes in buying insurance",
        "What to avoid when buying insurance", "Common errors in insurance purchase",
        "Mistakes to avoid in health insurance", "What not to do when buying insurance",
        "Pitfalls in buying health insurance policy"
    ],
    "salary_planning": [
        "How to factor in salary before buying insurance", "Factor salary before buying health insurance",
        "Salary consideration for insurance", "How much coverage based on salary",
        "Insurance coverage based on income", "Salary and insurance planning",
        "How to calculate insurance based on salary"
    ],
    "company_vs_individual": [
        "Company provided group medical insurance separate policy", "Should I buy separate policy if I have company insurance",
        "Group insurance vs individual policy", "Company insurance vs personal insurance",
        "Do I need individual policy with company insurance", "Corporate insurance vs personal policy"
    ],
    "base_vs_topup": [
        "Difference between base policy and top up", "Base policy vs top up",
        "What is base policy and top up", "Base vs top up insurance",
        "Difference between base and top up insurance", "Explain base and top up policy"
    ],
    "premium_factors": [
        "What factors influence insurance premiums", "What affects premium",
        "Factors affecting insurance cost", "What determines premium amount",
        "Why is my premium high", "What influences insurance price",
        "Factors that affect premium"
    ]
}

# Encode test question
test_embedding = model.encode(test_question, convert_to_tensor=True)

# Find best matches
results = []

for category, questions in categories.items():
    for question in questions:
        question_embedding = model.encode(question, convert_to_tensor=True)
        similarity = util.pytorch_cos_sim(test_embedding, question_embedding).item()
        results.append({
            'category': category,
            'question': question,
            'similarity': similarity
        })

# Sort by similarity
results.sort(key=lambda x: x['similarity'], reverse=True)

# Display top 10 matches
print(f"\n{'='*80}")
print(f"Test Question: '{test_question}'")
print(f"{'='*80}\n")
print(f"Top 10 Matches (Threshold = 0.80):\n")
print(f"{'Rank':<6} {'Score':<8} {'Category':<25} {'Matched Question'}")
print(f"{'-'*80}")

for i, result in enumerate(results[:10], 1):
    match_indicator = "✅ MATCH" if result['similarity'] >= 0.80 else "❌ NO MATCH"
    print(f"{i:<6} {result['similarity']:.4f}   {result['category']:<25} {result['question']}")
    print(f"       {match_indicator}")
    print()

print(f"\n{'='*80}")
print(f"Summary:")
print(f"{'='*80}")
best = results[0]
if best['similarity'] >= 0.80:
    print(f"✅ WOULD MATCH: Category '{best['category']}' with similarity {best['similarity']:.4f}")
    print(f"   Matched Question: '{best['question']}'")
else:
    print(f"❌ NO MATCH FOUND (Best: {best['similarity']:.4f} < 0.80 threshold)")
    print(f"   Closest Category: '{best['category']}'")
    print(f"   Would fall back to Gemini Pro for AI-generated answer")
print(f"{'='*80}\n")
