# Intent-Based Chat System - Testing Guide

## 🚀 Quick Start

### Starting the System

1. **Start Backend**:
   
   **Option A: Using startup script (recommended)**
   ```bash
   cd "Insurance Application"
   ./start_backend.sh
   ```
   
   **Option B: Manual start**
   ```bash
   cd "Insurance Application"
   
   # Activate virtual environment first
   source venv/bin/activate
   
   # Start the backend server
   python -m uvicorn backend.api:app --reload --host 0.0.0.0 --port 8000
   ```

2. **Start Frontend**:
   ```bash
   cd ui
   npm start
   ```

3. **Access Application**:
   - Frontend: http://localhost:3000
   - Backend API Docs: http://localhost:8000/docs

---

## 🧪 Test Scenarios

### 1. General Questions (No Policy Selected)

**Purpose**: Verify users can ask insurance questions without selecting a policy

**Test Cases**:

| Question | Expected Intent | Expected Behavior |
|----------|----------------|-------------------|
| "What is copayment?" | GENERAL | Quick response explaining copayment |
| "How does health insurance work?" | GENERAL | Educational response about insurance |
| "What is claim settlement ratio?" | GENERAL | Explanation with examples |
| "How can I compare policies?" | GENERAL | System guidance on comparison |
| "What should I look for in a policy?" | GENERAL | Feature recommendations |

**Steps**:
1. Open chat without selecting any policy
2. Type one of the test questions
3. Verify you get an immediate, helpful answer
4. Check browser console for intent classification logs

**Expected Console Output**:
```
🎯 Intent classified as: GENERAL
📊 Classification confidence: 0.85
```

---

### 2. Database Queries

**Purpose**: Verify natural language queries are converted to SQL

**Test Cases**:

| Question | Expected Intent | Expected Behavior |
|----------|----------------|-------------------|
| "Which policies have CSR above 95%?" | DATABASE_QUERY | List of policies with high CSR |
| "Show me all HDFC policies" | DATABASE_QUERY | List of HDFC policies |
| "List policies with maternity coverage" | DATABASE_QUERY | Filtered policy list |
| "Top 5 policies by network hospitals" | DATABASE_QUERY | Ranked list of policies |
| "Which policies cover daycare?" | DATABASE_QUERY | Policies with daycare coverage |

**Steps**:
1. Open chat without selecting any policy
2. Type a database query question
3. Verify you get a formatted list of matching policies
4. Check backend logs for generated SQL query

**Expected Response Format**:
```
I found 8 policies matching your query.

1. **HDFC Optima Secure** by HDFC ERGO
   CSR: 96.5% | 15,000 hospitals | Maternity ✓

2. **Bajaj Allianz Health Guard** by Bajaj Allianz
   CSR: 95.8% | 12,000 hospitals | Maternity ✓
...
```

---

### 3. Policy-Specific Questions

**Purpose**: Verify deep document analysis when a policy is selected

**Test Cases**:

| Scenario | Question | Expected Behavior |
|----------|----------|-------------------|
| 1 policy selected | "What are the exclusions?" | Detailed exclusions from selected policy |
| 1 policy selected | "Explain the room rent limit" | Room rent details from policy doc |
| 1 policy selected | "What's covered under daycare?" | Daycare coverage specifics |
| 1 policy selected | "What are waiting periods?" | Comprehensive waiting period info |

**Steps**:
1. Go to policy listing page
2. Select "Get Advice" or "Chat" on any single policy
3. Ask a question about that policy
4. Verify you get a detailed answer with flip cards and examples

**Expected Console Output**:
```
🎯 Intent classified as: POLICY_SPECIFIC
📊 Classification confidence: 0.92
```

---

### 4. Two-Policy Comparison

**Purpose**: Verify individual answers + comparison synthesis

**Test Cases**:

| Scenario | Question | Expected Response Structure |
|----------|----------|----------------------------|
| 2 policies selected | "Compare maternity coverage" | Individual answers + comparison table |
| 2 policies selected | "Which one is better?" | Side-by-side analysis + recommendation |
| 2 policies selected | "Compare waiting periods" | Individual periods + which is shorter |
| 2 policies selected | "Differences in room rent?" | Room rent details + comparison |

**Steps**:
1. Go to policy listing page
2. Select 2 policies for comparison
3. Click "Chat with Policies"
4. Ask a comparison question
5. Verify response shows:
   - Individual answer for Policy A
   - Individual answer for Policy B
   - Comparison summary with key differences

**Expected Response Structure**:
```markdown
## Individual Policy Analysis

### HDFC Optima Secure
[Detailed answer about feature in HDFC]

---

### Bajaj Allianz Health Guard
[Detailed answer about feature in Bajaj]

---

## 🔍 Comparison Summary
[Gemini-generated comparison with recommendations]
```

**Expected Console Output**:
```
🎯 Intent classified as: COMPARISON
📊 Classification confidence: 0.95
```

---

## 🔍 Edge Case Testing

### Edge Case 1: Ambiguous Questions

**Test**: Ask questions that could be multiple intents

| Question | Expected Intent | Reasoning |
|----------|----------------|-----------|
| "What is copayment in this policy?" (no policy selected) | GENERAL | Explains concept generally |
| "What is copayment in this policy?" (policy selected) | POLICY_SPECIFIC | Gives policy-specific answer |
| "Show me policies" (no filters) | DATABASE_QUERY | Lists all policies |

### Edge Case 2: Error Handling

**Test**: Verify graceful error handling

| Scenario | Expected Behavior |
|----------|-------------------|
| Backend down | User-friendly error message |
| Invalid SQL generated | Falls back to general response |
| Gemini API timeout | Error message with retry suggestion |
| No policies match query | "No policies found" message |

### Edge Case 3: Intent Classification Confidence

**Test**: Questions with low confidence should still work

| Question | Notes |
|----------|-------|
| "policies maternity" | Should handle abbreviated queries |
| "which better?" (2 policies selected) | Should infer comparison intent |
| "covered?" (policy selected) | Should ask for clarification |

---

## 📊 Performance Testing

### Response Time Benchmarks

| Intent Type | Target Response Time | Acceptable Range |
|-------------|---------------------|------------------|
| GENERAL (cached) | < 100ms | 50-200ms |
| GENERAL (uncached) | < 1s | 500ms-2s |
| DATABASE_QUERY | < 2s | 1-3s |
| POLICY_SPECIFIC | < 5s | 3-8s |
| COMPARISON (2 policies) | < 8s | 5-12s |

**How to Test**:
1. Open browser DevTools → Network tab
2. Ask a question
3. Look for `/api/chat` request
4. Check response time

### Cache Testing

**Test**: Verify caching works

1. Ask "What is copayment?" → Note response time
2. Ask same question again → Should be much faster (<100ms)
3. Wait 10 minutes
4. Ask again → Should be slower (cache expired for intent)

---

## 🐛 Debugging

### Backend Logs

**Location**: `logs/backend.log`

**What to Look For**:
```
[INFO] Chat request: 'What is copayment?...' with 0 policies
[INFO] Classifying intent for question: What is copayment?...
[INFO] Classified as GENERAL with confidence 0.88
[INFO] Generating general answer for: What is copayment?...
[INFO] General answer generated successfully
```

### Frontend Console

**Key Logs**:
```javascript
🎯 Intent classified as: GENERAL
📊 Classification confidence: 0.88
```

### Common Issues & Solutions

| Issue | Possible Cause | Solution |
|-------|---------------|----------|
| "Policy not found" error | Invalid policy ID | Check policy exists in database |
| SQL injection warning | Generated unsafe query | Check SQL validation logic |
| Always gets GENERAL intent | Classification confidence too low | Check prompt or add heuristics |
| Comparison not working | Less than 2 policies | Verify policy selection logic |
| Slow responses | No caching | Check cache service initialization |

---

## ✅ Acceptance Criteria

### Must Pass

- [ ] General questions work without policy selection
- [ ] Database queries return formatted lists
- [ ] Policy-specific questions use full document
- [ ] Two-policy comparisons show individual + synthesis
- [ ] Intent classification confidence > 80% on average
- [ ] No SQL injection vulnerabilities
- [ ] Response times within acceptable ranges
- [ ] Error messages are user-friendly
- [ ] Console logs show intent classification

### Nice to Have

- [ ] Intent classification > 90% accurate
- [ ] Cache hit rate > 50%
- [ ] Average response time < 3 seconds
- [ ] Support for 3+ policy comparisons
- [ ] Handles typos and abbreviations

---

## 📝 Test Report Template

### Test Session Information
- **Date**: _____
- **Tester**: _____
- **Environment**: Local / Staging / Production
- **Backend Version**: _____
- **Frontend Version**: _____

### Test Results

#### General Questions (Pass/Fail)
- [ ] Test Case 1: "What is copayment?"
- [ ] Test Case 2: "How does health insurance work?"
- [ ] Test Case 3: "What is claim settlement ratio?"
- [ ] Test Case 4: "How can I compare policies?"
- [ ] Test Case 5: "What should I look for?"

#### Database Queries (Pass/Fail)
- [ ] Test Case 1: "Which policies have CSR above 95%?"
- [ ] Test Case 2: "Show me all HDFC policies"
- [ ] Test Case 3: "List policies with maternity coverage"
- [ ] Test Case 4: "Top 5 policies by network hospitals"

#### Policy-Specific Questions (Pass/Fail)
- [ ] Test Case 1: "What are the exclusions?"
- [ ] Test Case 2: "Explain the room rent limit"
- [ ] Test Case 3: "What's covered under daycare?"

#### Two-Policy Comparison (Pass/Fail)
- [ ] Test Case 1: "Compare maternity coverage"
- [ ] Test Case 2: "Which one is better?"
- [ ] Test Case 3: "Compare waiting periods"

### Issues Found
| Issue # | Description | Severity | Status |
|---------|-------------|----------|--------|
| 1 | | High/Medium/Low | Open/Fixed |

### Performance Metrics
- Average Response Time: _____ seconds
- Cache Hit Rate: _____%
- Intent Classification Accuracy: _____%

### Notes
_____

---

## 🎓 Training Users

### Key Points to Communicate

1. **You can now ask general questions anytime**:
   - "What is copayment?"
   - "How does insurance work?"
   - No need to select a policy first!

2. **Search for policies naturally**:
   - "Show me policies with high claim settlement ratio"
   - "Which policies cover maternity?"
   - System will search the database for you

3. **Get detailed analysis of specific policies**:
   - Select a policy first
   - Then ask specific questions
   - Get flip cards with real-world examples

4. **Compare policies intelligently**:
   - Select 2 policies
   - Ask comparison questions
   - See individual answers + summary

---

*For issues or questions, check `INTENT_SYSTEM_IMPLEMENTATION.md` for detailed documentation.*

