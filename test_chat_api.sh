#!/bin/bash

# Test script for Chat API
echo "🧪 Testing Insurance Chat API..."
echo ""

# Test 1: General Question with Quick Response
echo "Test 1: General Question (Quick Response)"
curl -s -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"question":"What is copayment?","policy_ids":[],"chat_history":[]}' | python3 -c "import sys, json; data=json.load(sys.stdin); print('✅ Success' if 'response' in data else '❌ Failed'); print('Intent:', data.get('intent', 'N/A'))"

echo ""

# Test 2: Health check
echo "Test 2: Health Check"
curl -s http://localhost:8000/health | python3 -c "import sys, json; data=json.load(sys.stdin); print('✅ Backend healthy' if data.get('status')=='healthy' else '❌ Backend unhealthy')"

echo ""

# Test 3: Get Policies
echo "Test 3: Get Policies"
curl -s http://localhost:8000/api/policies | python3 -c "import sys, json; data=json.load(sys.stdin); print(f'✅ Found {len(data)} policies' if isinstance(data, list) else '❌ Failed')"

echo ""
echo "🎉 All tests completed!"
