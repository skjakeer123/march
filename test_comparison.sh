#!/bin/bash

echo "🧪 Testing Policy Comparison Feature"
echo "===================================="
echo ""

# Get two policy IDs first
echo "📋 Fetching policy list..."
POLICIES=$(curl -s http://localhost:8000/api/policies?limit=2)
echo "Got policies response"
echo ""

# Extract first two policy IDs (using python for JSON parsing)
POLICY_IDS=$(echo "$POLICIES" | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    if isinstance(data, list) and len(data) >= 2:
        print(data[0]['id'], data[1]['id'])
    else:
        print('ERROR: Not enough policies')
except Exception as e:
    print(f'ERROR: {e}')
")

if [[ "$POLICY_IDS" == ERROR* ]]; then
    echo "❌ Failed to get policy IDs: $POLICY_IDS"
    exit 1
fi

read -r POLICY_ID_1 POLICY_ID_2 <<< "$POLICY_IDS"
echo "✅ Selected policies:"
echo "   Policy 1: $POLICY_ID_1"
echo "   Policy 2: $POLICY_ID_2"
echo ""

# Test comparison
echo "🔍 Testing comparison: 'Which one offers better value for money?'"
echo ""

RESPONSE=$(curl -s -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d "{
    \"question\": \"Which one offers better value for money?\",
    \"policy_ids\": [\"$POLICY_ID_1\", \"$POLICY_ID_2\"],
    \"chat_history\": []
  }")

# Check if response contains expected sections
echo "$RESPONSE" | python3 -c "
import sys, json

try:
    data = json.load(sys.stdin)
    response_text = data.get('response', '')

    checks = {
        'Individual Policy Analysis': '📋 Individual Policy Analysis' in response_text or 'Individual Policy Analysis' in response_text,
        'Comparison Summary': '🔍 Comparison Summary' in response_text or 'Comparison Summary' in response_text,
        'Key Differences': '📊 Key Differences' in response_text or 'Key Differences' in response_text,
        'Better For': '🏆 Which Policy is Better For' in response_text or 'Better For' in response_text,
        'Recommendation': '💡 Recommendation' in response_text or 'Recommendation' in response_text,
        'Has CSR data': 'Claim Settlement Ratio' in response_text or 'CSR' in response_text,
        'Has hospital data': 'hospital' in response_text.lower(),
        'Not truncated': '...' not in response_text[-50:] if len(response_text) > 50 else True
    }

    print('\\n📊 Test Results:')
    print('=' * 50)
    all_passed = True
    for check, passed in checks.items():
        status = '✅' if passed else '❌'
        print(f'{status} {check}: {\"PASS\" if passed else \"FAIL\"}'  )
        if not passed:
            all_passed = False

    print('=' * 50)
    if all_passed:
        print('\\n🎉 All tests PASSED!')
        print('\\nResponse length:', len(response_text), 'characters')
    else:
        print('\\n⚠️  Some tests FAILED')
        print('\\nFirst 500 chars of response:')
        print(response_text[:500])

    sys.exit(0 if all_passed else 1)

except Exception as e:
    print(f'❌ Error parsing response: {e}')
    print('\\nRaw response:')
    print(sys.stdin.read()[:1000])
    sys.exit(1)
"

TEST_RESULT=$?

echo ""
echo "===================================="
if [ $TEST_RESULT -eq 0 ]; then
    echo "✅ Comparison feature is working correctly!"
else
    echo "❌ Comparison feature has issues"
fi

exit $TEST_RESULT
