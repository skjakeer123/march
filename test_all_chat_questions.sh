#!/bin/bash

echo "🧪 Testing All Chat Questions..."
echo "================================"
echo ""

# Test array of questions
declare -a questions=(
    "What types of insurance do I need?"
    "How do I choose the right insurance policy?"
    "What is the importance of insurance in financial planning?"
    "What is copayment?"
    "What is claim settlement ratio?"
)

for question in "${questions[@]}"; do
    echo "Testing: \"$question\""
    result=$(curl -s -X POST http://localhost:8000/api/chat \
      -H "Content-Type: application/json" \
      -d "{\"question\":\"$question\",\"policy_ids\":[],\"chat_history\":[]}" | \
      python3 -c "import sys, json; data=json.load(sys.stdin); print('✅ Success' if 'response' in data and len(data['response']) > 100 else '❌ Failed')")
    echo "$result"
    echo ""
done

echo "🎉 All tests completed!"
