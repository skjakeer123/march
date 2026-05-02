# Insurance Policy Advisor - Complete Answering Workflow

This document provides a comprehensive breakdown of how the system processes and answers user questions for **Generic**, **Policy-Specific**, and **Comparison** queries.

---

## 📊 High-Level Overview

```
User Question → API Endpoint → Intent Classification → Route to Handler → Generate Response → Format & Return
```

All questions flow through the **unified chat endpoint** (`/api/chat`) which intelligently routes them based on detected intent.

---

## 🔍 Detailed Workflow by Question Type

### **1️⃣ GENERIC QUESTIONS** 
*Example: "What is copayment?", "How do I choose the right policy?", "Hi"*

#### **Step-by-Step Flow:**

**A. Request Entry** (`backend/api.py:589`)
- User sends question via POST to `/api/chat`
- Request includes: `question`, `policy_ids[]`, `chat_history[]`
- Validation: Question must be ≥2 characters

**B. Intent Classification** (`backend/intent_classifier.py:44`)
1. Check cache first (10-minute TTL)
2. If not cached, prepare context:
   - Selected policies (if any)
   - Sample available policy names
3. Send to Gemini Flash (`gemini-2.0-flash-exp`) with `INTENT_CLASSIFICATION_PROMPT`
4. Parse JSON response for intent type
5. Apply heuristics for refinement:
   - No policies selected + insurance concept keywords → `GENERAL`
   - Contains "what is", "how does", "explain" → likely `GENERAL`
6. Cache result for future use

**C. Route to General QA Handler** (`backend/general_qa.py:246`)

**D. Semantic Matching (NEW - Primary Path)** (`backend/general_qa.py:270-306`)
1. **Iterate through semantic categories** (e.g., `greeting`, `copayment`, `how_to_choose`)
2. For each category:
   - Get `reference_questions` list (e.g., ["Hi", "Hello", "Hey"])
   - Get `threshold` (e.g., 0.75 for greetings, 0.70 for most concepts)
   - Use `semantic_matcher.is_similar_to_any()`:
     ```python
     # backend/semantic_matcher.py:59
     question_embedding = model.encode(question)
     reference_embeddings = model.encode(reference_questions)
     similarities = cosine_similarity(question_embedding, reference_embeddings)
     max_similarity = max(similarities)
     return max_similarity >= threshold
     ```
3. **If match found** → Return predefined response immediately
4. **Extract follow-up question**:
   ```python
   if "FOLLOW_UP:" in response:
       main_response = response.split("FOLLOW_UP:")[0]
       follow_up_question = response.split("FOLLOW_UP:")[1]
   ```
5. Cache for 1 hour

**E. Legacy Keyword Matching (Fallback)** (`backend/general_qa.py:308-369`)
- If semantic matching fails, try exact keyword matching
- Check `self.quick_responses` dictionary
- Use word-boundary matching to avoid false positives

**F. Gemini Generation (Ultimate Fallback)** (`backend/general_qa.py:387`)
1. **Format chat history** (last 4 Q&A pairs = 8 messages):
   ```python
   recent_history = chat_history[-8:]
   history_context = "PREVIOUS CONVERSATION:\n"
   for msg in recent_history:
       role = "User" if msg["role"] == "user" else "Assistant"
       history_context += f"{role}: {msg['content']}\n"
   ```
2. **Build prompt** using `GENERAL_QA_PROMPT`:
   ```python
   prompt = GENERAL_QA_PROMPT.format(
       question=question,
       chat_history=history_context
   )
   ```
3. **Call Gemini 2.5 Pro**:
   - Model: `gemini-2.5-pro`
   - Temperature: 0.7 (balanced)
   - Max tokens: 1000
   - Instructions: Concise 3-4 line answers, bold important terms, FOLLOW_UP question required
4. **Parse response** for `FOLLOW_UP:` marker
5. Cache for 30 minutes

**G. Response Formatting** (`backend/api.py:652-665`)
1. Convert to HTML using `markdown.markdown()`:
   ```python
   html = markdown.markdown(text, extensions=['fenced_code', 'tables', 'nl2br'])
   html = f"<div style='font-family: sans-serif;'>{html}</div>"
   ```
2. Add metadata:
   ```json
   {
     "response": "HTML formatted answer",
     "intent": "GENERAL",
     "classification": {...},
     "follow_up_questions": ["..."]
   }
   ```
3. **Detect "key features" questions** using semantic similarity:
   ```python
   key_features_reference = [
       "What are the key features of an insurance policy?",
       "What features should I look for?",
       ...
   ]
   should_open_policy_features = semantic_matcher.is_similar_to_any(
       question, 
       key_features_reference,
       threshold=0.67
   )
   if should_open_policy_features:
       response_data["open_policy_features"] = True
   ```

**H. Frontend Display** (`ui/src/App.js`)
1. Receive response with `open_policy_features` flag
2. If flag is true, automatically call:
   ```javascript
   if (chatResponse.openPolicyFeatures) {
       setShowChatPolicyFeaturesDropdown(true);
   }
   ```
3. Render HTML response in chat bubble
4. Display follow-up questions as clickable buttons

---

### **2️⃣ POLICY-SPECIFIC QUESTIONS**
*Example: "What is the copayment in TATA AIG MediCare?", "Does this policy cover maternity?"*

#### **Step-by-Step Flow:**

**A. Request Entry** (same as Generic)
- User sends question + `policy_ids: ["policy_123"]`

**B. Intent Classification** (`backend/intent_classifier.py:163`)
- Detects: 1 policy selected + NO comparison keywords
- Heuristic boost:
  ```python
  if len(selected_policies) == 1 and "compare" not in question:
      result["intent"] = "POLICY_SPECIFIC"
  ```

**C. Route to Gemini Service** (`backend/gemini_service.py:285`)

**D. Load Policy Document** (`backend/gemini_service.py:121`)
1. Check database first:
   ```python
   policy_record = db.get_policy_by_id(policy_id)
   policy_data = policy_record.get("raw_json")
   ```
2. Fallback to filesystem if not in DB

**E. Retrieve Context (RAG - Currently Disabled)** (`backend/gemini_service.py:165`)
- Originally used semantic search + reranking to select relevant chunks
- Now simplified: returns empty context to avoid rate limits
- **Instead, we send the ENTIRE policy document** (see next step)

**F. Build Context Block** (`backend/gemini_service.py:235`)
```python
context_block = f"""
COMPLETE POLICY DETAILS:
{json.dumps(policy_data, indent=2)}
"""
```

**⚠️ KEY POINT:** The **entire policy JSON document** (typically 2,000-5,000 tokens) is sent to Gemini in every policy-specific request. This includes:
- All policy metadata (provider, UIN, category)
- Complete coverage details (sum insured, premiums, benefits)
- Full feature descriptions (maternity, copayment, room rent, etc.)
- Waiting periods, exclusions, claim processes
- Hospital network information
- All sub-limits and conditions

**Why send the full document?**
- Gemini 2.5 Pro has a 1M token context window (plenty of capacity)
- Ensures AI has complete context for accurate answers
- Avoids missing crucial information that RAG chunks might skip
- Simpler architecture (no embedding/reranking needed)
- More reliable (no HuggingFace rate limits)

**G. Format Chat History** (`backend/gemini_service.py:141`)
```python
recent_history = chat_history[-8:]  # Last 4 Q&A pairs
formatted_history = "PREVIOUS CONVERSATION:\n"
for message in recent_history:
    sender = "User" if message["role"] == "user" else "Assistant"
    formatted_history += f"{sender}: {message['content']}\n"
```

**H. Create Prompt** (`backend/gemini_service.py:261`)
```python
prompt = POLICY_QA_PROMPT.format(
    policy_name=policy_data["policy_identification"]["plan_name"],
    provider_name=policy_data["provider_information"]["provider_name"],
    context_block=context_block,
    question=question,
    history_context=formatted_history
)
```

**Prompt Instructions** (`backend/prompts.py:POLICY_QA_PROMPT`):
- Answer directly and accurately based on policy data
- CHECK chat history for already-explained terms → DO NOT re-explain
- SKIP pleasantries when history exists → Start directly with answer
- Provide 2 follow-up questions separated by `|`

**I. Model Selection** (`backend/gemini_service.py:328`)
```python
selected_model = model_router.select_model(question, relevance_scores)
# Always returns "gemini-2.5-pro" (Flash not available yet)
```

**J. Call Gemini API** (`backend/gemini_service.py:335`)
```python
response = client.models.generate_content(
    model="gemini-2.5-pro",
    contents=prompt,
    config=types.GenerateContentConfig(
        max_output_tokens=3000,  # Increased for comprehensive answers
        temperature=0.7
    )
)
```

**K. Parse Response** (`backend/gemini_service.py:362`)
1. Extract text robustly:
   ```python
   if hasattr(response, 'text'):
       response_text = response.text
   elif hasattr(response, 'candidates'):
       response_text = response.candidates[0].content.parts[0].text
   ```
2. Extract follow-up questions:
   ```python
   match = re.search(r"FOLLOW_UP_QUESTIONS:(.*)", response_text)
   if match:
       questions_part = match.group(1)
       follow_up_questions = [q.strip() for q in questions_part.split("|")][:2]
   ```
3. Remove `FOLLOW_UP_QUESTIONS:` from main response
4. Cache for 1 hour

**L. Response Formatting** (`backend/api.py:751`)
```json
{
  "response": "HTML formatted answer",
  "intent": "POLICY_SPECIFIC",
  "classification": {...},
  "follow_up_questions": ["...", "..."],
  "policy_name": "TATA AIG MediCare",
  "provider_name": "TATA AIG",
  "open_policy_features": true  // If "key features" detected
}
```

**M. Frontend Display**
- Same as Generic, but may auto-open Policy Features panel

---

### **3️⃣ COMPARISON QUESTIONS**
*Example: "Compare TATA AIG MediCare and Care Health Select"*

#### **Step-by-Step Flow:**

**A. Request Entry**
- User sends question + `policy_ids: ["policy_123", "policy_456"]`

**B. Intent Classification** (`backend/intent_classifier.py:171`)
```python
if len(selected_policies) >= 2 and any(word in question for word in ["compare", "vs", "difference"]):
    result["intent"] = "COMPARISON"
    result["confidence"] += 0.15
```

**C. Route to Comparison Service** (`backend/comparison_service.py`)

**D. Determine Comparison Type** (`backend/comparison_service.py:compare_policies`)
```python
if len(policies) == 2:
    return await _compare_two_policies(question, policies, chat_history)
else:
    return await _compare_multiple_policies(question, policies, chat_history)
```

---

#### **For 2-Policy Comparison:**

**E. Generate Individual Analyses** (`backend/comparison_service.py:_compare_two_policies`)
1. For each policy:
   ```python
   analysis = await gemini_service.ask_policy_question(
       policy_id=policy["id"],
       question=question,
       chat_history=chat_history
   )
   individual_answers[policy_name] = analysis["response_text"]
   ```
2. Store answers for sidebar display

**F. Build Comparison Context** (`backend/comparison_service.py:_generate_comparison_synthesis`)
```python
comparison_context = f"""
POLICY 1: {policy1_name} ({policy1_provider})
{policy1_details}

POLICY 2: {policy2_name} ({policy2_provider})
{policy2_details}

INDIVIDUAL ANALYSES:
{policy1_name} Response: {individual_answers[policy1_name]}
{policy2_name} Response: {individual_answers[policy2_name]}
"""
```

**G. Format Chat History** (same as policy-specific)

**H. Create Synthesis Prompt** (`backend/prompts.py:COMPARISON_SYNTHESIS_PROMPT`)
```python
prompt = COMPARISON_SYNTHESIS_PROMPT.format(
    comparison_context=comparison_context,
    question=question,
    history_context=formatted_history
)
```

**Prompt Instructions:**
- Synthesize insights from both analyses
- Output **direct HTML** (not Markdown)
- Structure: Individual sections + Synthesis section
- Use flip cards for examples
- CHECK chat history → avoid re-explaining terms

**I. Call Gemini API** (`backend/comparison_service.py:_generate_comparison_synthesis`)
```python
response = client.models.generate_content(
    model="gemini-2.5-pro",
    contents=prompt,
    config=types.GenerateContentConfig(
        max_output_tokens=6000,  # Large for comprehensive comparisons
        temperature=0.7
    )
)
```

**J. Extract & Consolidate CSS** (`backend/comparison_service.py:_extract_and_consolidate_styles`)
```python
def _extract_and_consolidate_styles(html_content: str) -> str:
    # Find all <style> blocks
    style_blocks = re.findall(r'<style>(.*?)</style>', html_content, re.DOTALL)
    
    # Deduplicate CSS rules
    unique_styles = []
    seen = set()
    for block in style_blocks:
        for rule in block.split('}'):
            if rule.strip() and rule not in seen:
                unique_styles.append(rule.strip() + '}')
                seen.add(rule)
    
    # Remove all <style> tags from content
    cleaned_html = re.sub(r'<style>.*?</style>', '', html_content, flags=re.DOTALL)
    
    # Add consolidated CSS at the top
    consolidated_css = '\n'.join(unique_styles)
    final_html = f"<style>\n{consolidated_css}\n</style>\n{cleaned_html}"
    
    return final_html
```

**K. Fallback for Missing Flip Card Styles** (`backend/comparison_service.py:_extract_and_consolidate_styles`)
```python
if '.flip-card' not in final_html:
    # Add default flip card CSS
    default_styles = """
    <style>
    .flip-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); ... }
    .flip-card { background-color: transparent; perspective: 1000px; ... }
    ...
    </style>
    """
    final_html = default_styles + final_html
```

**L. Build Response** (`backend/comparison_service.py:_compare_two_policies`)
```python
response_html = f"""
<div class="policy-comparison-container">
    <div class="policy-analysis-card">
        <h3>📋 Individual Policy Analysis</h3>
        
        <div class="policy-content">
            <h4>{policy1_name}</h4>
            {individual_answers[policy1_name]}
        </div>
        
        <div class="policy-content">
            <h4>{policy2_name}</h4>
            {individual_answers[policy2_name]}
        </div>
    </div>
    
    <div class="comparison-synthesis">
        <h3>🔍 Comparison Summary</h3>
        {synthesis_html}
    </div>
</div>
"""
```

**M. Return Result** (`backend/api.py:719`)
```json
{
  "response": "HTML (no markdown conversion)",
  "intent": "COMPARISON",
  "classification": {...},
  "comparison_type": "two_policies",
  "individual_answers": {
    "Policy A": "...",
    "Policy B": "..."
  }
}
```

**N. Frontend Display** (`ui/src/App.js`)
1. Detect comparison response (no additional formatting needed)
2. Render HTML with expanded width:
   ```javascript
   className={message.type === 'comparison' ? 'max-w-[95%]' : 'max-w-[80%]'}
   ```
3. Apply CSS for flip cards, comparison tables, etc.
4. Track `lastComparedPolicies` for follow-up context

---

#### **For 3+ Policy Comparison:**

Similar flow but uses `MULTI_POLICY_COMPARISON_PROMPT`:
- Individual analyses for each policy
- Side-by-side comparison table
- Consolidated synthesis section
- Recommendations based on use cases

---

## 🧩 Key Components & Their Roles

### **1. Intent Classifier** (`backend/intent_classifier.py`)
- **Model:** Gemini 2.0 Flash (fast & cheap)
- **Purpose:** Routes questions to correct handler
- **Caching:** 10 minutes
- **Heuristics:** Refines LLM classification with rule-based logic

### **2. Semantic Matcher** (`backend/semantic_matcher.py`)
- **Model:** `all-MiniLM-L6-v2` (sentence-transformers)
- **Purpose:** Robust question matching for quick responses
- **Method:** Cosine similarity on embeddings
- **Threshold:** 0.60-0.75 depending on category
- **Benefit:** Handles variations like "hi" vs "hello" vs "hey there"

### **3. General QA Handler** (`backend/general_qa.py`)
- **Priority:** Semantic matching → Keyword matching → Gemini generation
- **Quick Responses:** 15+ categories with 3-9 reference questions each
- **Follow-ups:** Every answer includes a contextual follow-up
- **Caching:** 1 hour for quick responses, 30 min for Gemini

### **4. Gemini Service** (`backend/gemini_service.py`)
- **Model:** Gemini 2.5 Pro
- **RAG:** Currently disabled (rate limit issues)
- **Context Approach:** Sends **entire policy document** (2-5K tokens) + chat history (last 4 Q&A pairs)
- **Output Tokens:** 3000 max (allows comprehensive answers)
- **Input Tokens:** ~3,000-6,000 per request (full policy + history + prompt)
- **Caching:** 1 hour per unique (policy, question, recent_history)
- **Rationale:** Gemini's 1M token window makes full-document approach feasible and more accurate

### **5. Comparison Service** (`backend/comparison_service.py`)
- **Model:** Gemini 2.5 Pro
- **Strategy:** Individual analysis + Synthesis (3 Gemini calls for 2-policy comparison)
- **Context per call:** Full policy document (2-5K tokens each)
- **Total input tokens:** ~10,000-20,000 per comparison (2 policies × full docs + synthesis)
- **Output:** Direct HTML (not Markdown)
- **CSS Handling:** Extracts & consolidates inline styles
- **Output tokens:** 6000 max (allows detailed comparisons)

### **6. Cache System** (`backend/cache.py`)
- **Type:** In-memory LRU cache
- **TTLs:**
  - Intent classification: 10 minutes
  - Quick responses: 1 hour
  - Gemini answers: 30 minutes - 1 hour
- **Keys:** Include question, context, and recent history

---

## 🔄 Chat History Management

**All three question types** now include chat history context:

### **Format:**
```python
# Last 4 Q&A pairs (8 messages total)
recent_history = chat_history[-8:]

history_context = "PREVIOUS CONVERSATION (for context):\n"
for msg in recent_history:
    role = "User" if msg["role"] == "user" else "Assistant"
    history_context += f"{role}: {msg['content']}\n"
```

### **Usage:**
- **General:** Avoids re-explaining basic concepts
- **Policy-Specific:** References previous policy discussions
- **Comparison:** Maintains comparison context for follow-ups

### **Prompt Instructions:**
```
**CHECK** the previous conversation for already-explained terms.
**DO NOT re-explain** terms already defined in the history.
**SKIP pleasantries** like "Of course!" or "Great question!" when history exists.
**Start directly with the answer**.
```

---

## 📈 Performance Optimizations

1. **Caching Strategy:**
   - Intent: 10 min (frequent changes in selected policies)
   - Quick responses: 1 hour (static content)
   - Gemini: 30-60 min (balance freshness & cost)

2. **Model Selection:**
   - Classification: Flash (fast, cheap)
   - Answering: Pro (quality, comprehensive)

3. **Semantic Matching:**
   - Pre-loads model once (singleton)
   - Fast inference (~50ms per question)
   - Reduces Gemini API calls by ~60%

4. **Context Window:**
   - Only last 8 messages (4 Q&A pairs)
   - Prevents token bloat
   - Maintains relevance

---

## 🎯 Special Features

### **Auto-Open Policy Features**
When users ask about "key features", the system:
1. Detects using semantic similarity (threshold 0.67)
2. Sets `open_policy_features: true` in response
3. Frontend automatically opens Policy Features panel
4. Shows "Must Have", "Good to Have", "Add-On" features

### **Feature-Based Comparisons**
When users click a feature from comparison table:
```javascript
handleFeatureClick(feature) {
    if (policiesToCompare.length > 1) {
        message = `Can you compare the ${feature.toLowerCase()}?`
    } else {
        message = `Can you tell me more about "${feature}"?`
    }
}
```

### **Follow-Up Questions**
- **Predefined:** For quick responses (15+ categories)
- **Generated:** For Gemini responses (policy-specific, comparisons)
- **Display:** Clickable buttons in UI
- **Functionality:** Automatically sends as new question

---

## 🚀 Complete Example Flow

### **User asks: "What is copayment?"**

1. **API receives:** `{"question": "What is copayment?", "policy_ids": []}`
2. **Intent Classifier:** → `GENERAL` (no policies, concept question)
3. **General QA Handler:**
   - Semantic match: Finds `copayment` category (threshold 0.70) ✅
   - Returns predefined answer immediately
4. **Extract follow-up:** `"Are you looking for policies with low or zero co-payment?"`
5. **Format response:** Convert to HTML
6. **Return:** 
   ```json
   {
     "response": "<div>**Co-payment** is the percentage of medical expenses...</div>",
     "intent": "GENERAL",
     "follow_up_questions": ["Are you looking for policies with low or zero co-payment?"],
     "source": "semantic_quick_response"
   }
   ```
7. **Frontend:** Renders answer + follow-up button
8. **Cache:** Stored for 1 hour

**Total time:** ~100ms (no Gemini call!)

---

### **User asks: "Does TATA AIG cover maternity?"** (with policy selected)

1. **API receives:** `{"question": "Does TATA AIG cover maternity?", "policy_ids": ["tata_aig_123"]}`
2. **Intent Classifier:** → `POLICY_SPECIFIC` (1 policy, no comparison keywords)
3. **Gemini Service:**
   - Load policy JSON from DB
   - Format chat history (last 8 messages)
   - Build prompt with policy context + history
   - Call Gemini 2.5 Pro (3000 tokens max)
4. **Parse response:** Extract answer + 2 follow-ups
5. **Format:** Markdown → HTML
6. **Return:**
   ```json
   {
     "response": "<div>Yes, TATA AIG MediCare covers maternity...</div>",
     "intent": "POLICY_SPECIFIC",
     "follow_up_questions": ["What is the waiting period?", "Is delivery covered?"],
     "policy_name": "TATA AIG MediCare"
   }
   ```
7. **Cache:** 1 hour

**Total time:** ~2-3 seconds (Gemini API call)

---

### **User asks: "Compare copayment"** (with 2 policies selected)

1. **API receives:** `{"question": "Compare copayment", "policy_ids": ["tata_123", "care_456"]}`
2. **Intent Classifier:** → `COMPARISON` (2 policies + "compare")
3. **Comparison Service:**
   - Call Gemini for Policy 1 analysis (with chat history)
   - Call Gemini for Policy 2 analysis (with chat history)
   - Build comparison context
   - Call Gemini for synthesis (direct HTML output)
   - Extract & consolidate CSS
   - Add fallback flip card styles if needed
4. **Build response:** Individual sections + Synthesis
5. **Return:** (no markdown conversion!)
   ```json
   {
     "response": "<div class='policy-comparison-container'>...</div>",
     "intent": "COMPARISON",
     "comparison_type": "two_policies",
     "individual_answers": {...}
   }
   ```
6. **Frontend:** Renders with expanded width + flip card CSS

**Total time:** ~5-7 seconds (3 Gemini API calls)

---

## 📊 Summary

| Question Type | Model | Cache TTL | Avg Response Time | Context Used |
|--------------|-------|-----------|-------------------|--------------|
| **Generic (Quick)** | None (Semantic) | 1 hour | ~100ms | None |
| **Generic (Gemini)** | Gemini 2.5 Pro | 30 min | ~2-3s | Last 4 Q&A pairs |
| **Policy-Specific** | Gemini 2.5 Pro | 1 hour | ~2-3s | Full policy + last 4 Q&A |
| **Comparison (2)** | Gemini 2.5 Pro | N/A | ~5-7s | Both policies + last 4 Q&A |
| **Comparison (3+)** | Gemini 2.5 Pro | N/A | ~10-15s | All policies + last 4 Q&A |

---

## 🎉 Key Takeaways

1. **Semantic matching** drastically reduces Gemini API calls (~60% reduction for general questions)
2. **Full document approach:** Entire policy JSON (2-5K tokens) sent to Gemini for maximum accuracy (no RAG chunking)
3. **Chat history** (last 4 Q&A pairs) prevents redundant explanations across all question types
4. **Direct HTML output** for comparisons ensures consistent rendering of flip cards
5. **CSS consolidation** prevents flip card styling conflicts
6. **Context-aware follow-ups** maintain conversation flow
7. **Intelligent routing** optimizes for speed and cost (Flash for classification, Pro for answers)
8. **Caching strategy** balances freshness with performance (1 hour for policy questions)

## 💰 Token Usage & Cost Implications

### **Per Request Type:**
- **Generic (Quick):** 0 tokens (semantic matching)
- **Generic (Gemini):** ~1,500 tokens input + 500 output = ~2,000 total
- **Policy-Specific:** ~4,000 tokens input (full policy + history) + 1,000 output = ~5,000 total
- **Comparison (2 policies):** ~15,000 tokens input (2 full policies × 3 calls) + 3,000 output = ~18,000 total

### **Why Full Document Works:**
- Gemini 2.5 Pro: **1M token context window** (policies use <1% of capacity)
- Ensures **complete accuracy** (no missing context from RAG chunks)
- **Simpler architecture** (no embedding models, no reranking, no chunk management)
- **More reliable** (no HuggingFace rate limits)
- Trade-off: Higher token cost (~2-3x) but better user experience


