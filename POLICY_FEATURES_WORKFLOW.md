# Policy Features System - Complete Workflow

This document explains how the **Policy Features** (Must Have, Good to Have, Add-ons) system works, including data storage, categorization, display, and question answering.

---

## 🏗️ System Architecture Overview

```
Policy Documents → Feature Extraction → Database Storage → Frontend Display → User Questions → AI Answers
```

---

## 📊 1. Feature Categorization (Hardcoded)

### **Defined in:** `ui/src/App.js:98-138`

The categorization of features is **predefined and static** (not AI-generated):

```javascript
const policyFeatures = [
  {
    id: 'must',
    title: 'Must To Have',
    description: 'Essential features that form the foundation of any good insurance policy',
    features: [
       'Claim Settlement Ratio',
       'Hospital Network',
       'Room Rent',
       'Copayment',
       'Restoration Benefit',
       'Post Hospitalisation Coverage',
    ]
  },
  {
    id: 'good',
    title: 'Good To Have',
    description: 'Valuable additions that significantly enhance your coverage experience',
    features: [
      'Waiting Period',
      'No Claim Bonus',
      'Disease Sub limits',
      'Alternate Treatment Coverage',
      'Maternity Care',
      'Newborn Care',
      'Health Checkups',
    ]
  },
  {
    id: 'very',
    title: 'Add On',
    description: 'Premium features that provide maximum protection and convenience',
    features: [
      'Domiciliary',
      'Outpatient Department',
      'Lifelong Renewal',
      'Critical Illness Rider',
      'Accident & Disability Rider',
    ]
  }
];
```

### **Why These Categories?**

**Must Have (6 features):**
- Core features that every health insurance buyer should evaluate
- Critical for claim processing and basic coverage
- High impact on out-of-pocket expenses

**Good to Have (7 features):**
- Enhance coverage quality and reduce waiting times
- Important for specific life stages (maternity, newborn)
- Add value without significantly increasing premiums

**Add-ons (5 features):**
- Premium/optional features for comprehensive protection
- Often come with higher premiums
- Provide specialized coverage (critical illness, accident, OPD)

---

## 💾 2. Database Storage

### **Table Structure:** `policy_features`

**Created by:** `scripts/create_policy_features_table.py`

```sql
CREATE TABLE IF NOT EXISTS policy_features (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    policy_id TEXT NOT NULL UNIQUE,
    
    -- Must Have Features (stored as TEXT descriptions)
    claim_settlement_ratio TEXT,        -- e.g., "96.0% (Very High)"
    hospital_network TEXT,               -- e.g., "10,051 hospitals"
    room_rent TEXT,                      -- e.g., "No Limit on Room Rent"
    copayment TEXT,                      -- e.g., "Zero Co-payment"
    restoration_benefit TEXT,            -- e.g., "100% Sum Insured Restoration"
    pre_post_hospitalization_coverage TEXT, -- e.g., "60 days Pre + 180 days Post"
    
    -- Good to Have Features
    waiting_period TEXT,                 -- e.g., "30 days initial, 2 years PED"
    no_claim_bonus TEXT,                 -- e.g., "50% per year, max 100%"
    disease_sub_limits TEXT,             -- e.g., "Sub-limits on cataract: ₹40,000"
    alternate_treatment_coverage TEXT,   -- e.g., "AYUSH covered"
    maternity_care TEXT,                 -- e.g., "Covered after 9 months"
    newborn_care TEXT,                   -- e.g., "Covered from Day 1"
    health_checkups TEXT,                -- e.g., "Annual health checkup included"
    
    -- Add-ons
    domiciliary TEXT,                    -- e.g., "Home treatment covered > 3 days"
    outpatient_department TEXT,          -- e.g., "OPD covered up to ₹5,000/year"
    lifelong_renewal TEXT,               -- e.g., "Lifelong renewability"
    critical_illness_rider TEXT,         -- e.g., "Optional CI rider available"
    accident_disability_rider TEXT,      -- e.g., "Accident cover up to ₹10 lakhs"
    
    -- Metadata
    extraction_source TEXT,              -- 'document' or 'web_scraping'
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    confidence_score REAL,               -- 0.0 to 1.0
    
    FOREIGN KEY (policy_id) REFERENCES policies(id)
)
```

### **Key Points:**
- ✅ Each feature value is stored as **human-readable text** (not just Yes/No)
- ✅ Includes specific details (e.g., "60 days Pre + 180 days Post")
- ✅ One row per policy (policy_id is UNIQUE)
- ✅ Tracks extraction source and confidence

---

## 🔄 3. Feature Extraction Process

### **Sources:**

#### **A. Document Extraction** 
**Script:** `scripts/extract_policy_features.py`

- Parses policy PDF/JSON documents
- Uses Gemini AI to extract feature values
- Stores structured descriptions in `policy_features` table
- Sets `extraction_source = 'document'`

**Example Extraction:**
```python
# From policy JSON
{
  "coverage_details": {
    "room_rent": {
      "limit_type": "No Limit",
      "description": "Any room category allowed"
    }
  }
}

# Extracted to database
room_rent = "No Limit on Room Rent (Any room category allowed)"
```

#### **B. Web Scraping**
**Pipeline:** `web_scraping_pipeline/orchestrator.py`

- Scrapes insurance company websites
- Updates `policy_features` table with latest data
- Sets `extraction_source = 'web_scraping'`

#### **C. Manual Standardization**
**Script:** `scripts/standardize_all_features.py`

- Normalizes feature descriptions across policies
- Ensures consistent formatting
- Updates confidence scores

---

## 🎨 4. Frontend Display

### **Component:** `PolicyFeaturesPanel` (`ui/src/App.js:2120`)

**Flow:**
1. User clicks **"Policy Features"** button in chat header
2. Panel opens showing 3 categories (Must Have, Good to Have, Add-ons)
3. User clicks a category → expands to show individual features
4. User clicks a feature → sends question to chatbot

### **Feature Click Behavior:**

```javascript
const handleFeatureClick = (feature) => {
  let message = '';
  
  // Context-aware question generation
  if (policiesToCompare && policiesToCompare.length > 0) {
    if (policiesToCompare.length === 1) {
      // Single policy: Ask about specific policy
      message = `Can you tell me more about "${feature}"?`;
    } else {
      // Multiple policies: Compare feature
      message = `Can you compare the ${feature.toLowerCase()}?`;
    }
  } else {
    // No policy selected: General question
    message = `Can you tell me more about "${feature}"?`;
  }
  
  handleNewMessage(message, 'user');
};
```

### **Data Retrieval:**

When displaying policies, the frontend receives feature data via `/api/policies`:

```javascript
// backend/api.py:286-333
frontend_policy = {
  "id": policy['id'],
  "name": policy['plan_name'],
  // ... other fields ...
  
  // Policy features from policy_features table (joined in database.py)
  "hospital_network": policy.get('hospital_network'),
  "room_rent": policy.get('room_rent'),
  "copayment": policy.get('copayment'),
  "restoration_benefit": policy.get('restoration_benefit'),
  "pre_post_hospitalization_coverage": policy.get('pre_post_hospitalization_coverage'),
  "waiting_period": policy.get('waiting_period'),
  "no_claim_bonus": policy.get('no_claim_bonus'),
  "disease_sub_limits": policy.get('disease_sub_limits'),
  "alternate_treatment_coverage": policy.get('alternate_treatment_coverage'),
  "maternity_care": policy.get('maternity_care'),
  "newborn_care": policy.get('newborn_care'),
  "health_checkups": policy.get('health_checkups'),
  "domiciliary": policy.get('domiciliary'),
  "outpatient_department": policy.get('outpatient_department'),
  "lifelong_renewal": policy.get('lifelong_renewal'),
  "critical_illness_rider": policy.get('critical_illness_rider'),
  "accident_disability_rider": policy.get('accident_disability_rider')
}
```

**Database Join:** `backend/database.py:309`
```sql
SELECT p.*, pf.claim_settlement_ratio, pf.hospital_network, pf.room_rent, ...
FROM policies p
LEFT JOIN policy_features pf ON p.id = pf.policy_id
```

---

## 🤖 5. Question Answering Workflow

### **When User Asks About a Feature:**

#### **Scenario 1: General Question** (No policy selected)
**Example:** "What is copayment?"

**Flow:**
1. Intent Classifier → `GENERAL`
2. General QA Handler → Semantic matching
3. Returns predefined quick response about copayment
4. **No database lookup needed** (concept explanation)

**Response Example:**
> **Co-payment** is the percentage of medical expenses you pay from your own pocket, even after insurance kicks in. It's **cost-sharing** between you and the insurer. For example, with 20% co-payment on a ₹1 lakh bill, you pay ₹20,000 and insurance covers ₹80,000.

---

#### **Scenario 2: Policy-Specific Question** (1 policy selected)
**Example:** "What is the copayment in TATA AIG MediCare?"

**Flow:**
1. Intent Classifier → `POLICY_SPECIFIC`
2. Gemini Service loads policy data:
   - **Full policy JSON** (2-5K tokens)
   - **Including policy_features data** (joined in database)
3. Gemini analyzes the complete policy context
4. Returns specific answer about copayment in that policy

**Response Example:**
> TATA AIG MediCare offers **Zero Co-payment** for all age groups, meaning you won't have to pay any percentage of the bill from your pocket. The insurance covers 100% of eligible expenses. However, voluntary co-payment of 10% or 20% can be opted to reduce premium by 10-15%.

**Key Point:** The answer comes from:
- Primary source: `policy_features.copayment` (if available)
- Fallback: Full policy JSON analysis by Gemini
- Gemini synthesizes both sources for comprehensive answer

---

#### **Scenario 3: Comparison Question** (2+ policies selected)
**Example:** "Compare copayment between TATA AIG and Care Health"

**Flow:**
1. Intent Classifier → `COMPARISON`
2. Comparison Service:
   - Loads **full policy JSON for both policies** (including policy_features)
   - Generates individual analyses (2 Gemini calls)
   - Synthesizes comparison (1 Gemini call)
3. Returns side-by-side comparison with synthesis

**Response Example:**
> ### 📋 Individual Policy Analysis
> 
> **TATA AIG MediCare:**
> Zero Co-payment for all age groups. Optional voluntary co-payment (10-20%) available for premium discount.
> 
> **Care Health Select:**
> 20% Co-payment mandatory for claims above ₹5 lakhs. No co-payment for claims below ₹5 lakhs.
> 
> ### 🔍 Comparison Summary
> 
> **Key Differences:**
> - TATA AIG has **zero mandatory co-payment**, while Care Health requires **20% co-payment on large claims**
> - TATA AIG offers flexibility with voluntary co-payment options
> - Care Health's co-payment clause can significantly increase out-of-pocket expenses for major hospitalizations
> 
> **Which is Better?**
> - **TATA AIG** is better if you want **full coverage without cost-sharing**
> - **Care Health** may work if your claims are typically under ₹5 lakhs

---

## 📤 6. Data Flow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│  POLICY DOCUMENTS (PDF/JSON)                                    │
└─────────────────┬───────────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────────┐
│  FEATURE EXTRACTION                                             │
│  - scripts/extract_policy_features.py                           │
│  - Uses Gemini AI to extract structured data                    │
│  - Validates and normalizes feature descriptions                │
└─────────────────┬───────────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────────┐
│  DATABASE: policy_features table                                │
│  - 18 feature columns (6 Must Have + 7 Good to Have + 5 Add-on) │
│  - Human-readable text descriptions                             │
│  - Metadata (source, confidence, timestamp)                     │
└─────────────────┬───────────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────────┐
│  BACKEND API: /api/policies                                     │
│  - JOIN policies + policy_features tables                       │
│  - Return combined data to frontend                             │
└─────────────────┬───────────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────────┐
│  FRONTEND: Policy Features Panel                                │
│  - Display 3 categories (hardcoded)                             │
│  - Show feature values from database                            │
│  - Handle feature clicks → generate questions                   │
└─────────────────┬───────────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────────┐
│  CHATBOT: Answer Generation                                     │
│  - General: Quick response from predefined answers              │
│  - Policy-Specific: Gemini analyzes full policy JSON            │
│  - Comparison: Gemini compares full policy JSONs                │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🎯 7. Important Distinctions

### **What is NOT AI-Generated:**
❌ Feature categorization (Must Have, Good to Have, Add-ons)
❌ Which features belong to which category
❌ The list of 18 features being tracked

### **What IS AI-Generated:**
✅ Feature value extraction from policy documents
✅ Answers to user questions about features
✅ Comparisons between policy features
✅ Synthesis and insights in comparison responses

### **What Comes from Database:**
✅ Feature values (e.g., "96% CSR", "No room rent limit")
✅ Policy metadata (provider, UIN, category)
✅ All structured policy data

### **What Comes from Gemini:**
✅ Natural language explanations of features
✅ Context-aware answers based on chat history
✅ Comparative analysis between policies
✅ Follow-up questions suggestions

---

## 💡 8. Auto-Open Policy Features Panel

### **Trigger:** Semantic similarity detection

When users ask questions like:
- "What are the key features of an insurance policy?"
- "What features should I look for?"
- "Tell me about important policy features"

**Backend Detection:** (`backend/api.py:626-663`)
```python
key_features_reference_questions = [
    "What are the key features of an insurance policy?",
    "What are the main features I should look for?",
    "What are the important features of a good policy?",
    ...
]

should_open_policy_features = semantic_matcher.is_similar_to_any(
    request.question, 
    key_features_reference_questions,
    threshold=0.67
)

if should_open_policy_features:
    response_data["open_policy_features"] = True
```

**Frontend Response:** (`ui/src/App.js`)
```javascript
if (chatResponse.openPolicyFeatures) {
    setShowChatPolicyFeaturesDropdown(true); // Auto-opens panel
}
```

**Result:**
- Panel automatically opens showing Must Have, Good to Have, Add-ons
- User can immediately click features to learn more
- Enhances discovery of important policy aspects

---

## 📊 9. Example Feature Values

### **Must Have Features:**

| Feature | Example Value 1 | Example Value 2 |
|---------|----------------|-----------------|
| **Claim Settlement Ratio** | "96.0% (Very High)" | "90.7% (Good)" |
| **Hospital Network** | "10,051 network hospitals" | "7,500 cashless hospitals" |
| **Room Rent** | "No Limit on Room Rent" | "1% of SI (Single Private Room)" |
| **Copayment** | "Zero Co-payment" | "20% for ages 60+" |
| **Restoration Benefit** | "100% SI Restoration" | "50% SI Restoration" |
| **Post Hospitalization** | "60 Pre + 180 Post days" | "30 Pre + 60 Post days" |

### **Good to Have Features:**

| Feature | Example Value 1 | Example Value 2 |
|---------|----------------|-----------------|
| **Waiting Period** | "30 days initial, 2 years PED" | "30 days initial, 4 years PED" |
| **No Claim Bonus** | "50% per year, max 100%" | "10% per year, max 50%" |
| **Disease Sub-limits** | "No Disease Sub-limits" | "Cataract: ₹40,000 max" |
| **Alternate Treatment** | "AYUSH covered up to SI" | "Not covered" |
| **Maternity Care** | "Covered after 9 months" | "Not covered" |
| **Newborn Care** | "Covered from Day 1" | "Covered after 90 days" |
| **Health Checkups** | "Annual checkup (₹5,000)" | "Not included" |

### **Add-ons:**

| Feature | Example Value 1 | Example Value 2 |
|---------|----------------|-----------------|
| **Domiciliary** | "Home treatment > 3 days" | "Not covered" |
| **OPD** | "OPD covered (₹5,000/year)" | "Not covered" |
| **Lifelong Renewal** | "Lifelong renewability" | "Renewal up to 65 years" |
| **Critical Illness Rider** | "Optional CI rider (₹10L)" | "Not available" |
| **Accident Rider** | "PA cover (₹10 lakhs)" | "Not available" |

---

## 🚀 10. Complete User Journey Example

### **User Journey: Learning About "Room Rent" Feature**

**Step 1: User opens app, browses policies**
- Sees policy cards with basic info
- Notices some mention "No room rent limit" in benefits

**Step 2: User clicks "Policy Features" button**
- Panel opens showing 3 categories
- Clicks "Must Have" category

**Step 3: User sees "Room Rent" in the list**
- Clicks "Room Rent"

**Step 4: Chat question generated** (context-aware)
- **If no policy selected:** "Can you tell me more about Room Rent?"
- **If 1 policy selected:** "Can you tell me more about Room Rent?" (for that policy)
- **If 2+ policies selected:** "Can you compare the room rent?"

**Step 5: Backend processing**
```
Intent Classification → GENERAL/POLICY_SPECIFIC/COMPARISON
↓
Load policy data (if policy selected):
  - Full policy JSON
  - policy_features.room_rent value
↓
Gemini generates answer:
  - Uses full policy context
  - References policy_features.room_rent
  - Provides examples and implications
↓
Format as HTML with follow-ups
```

**Step 6: User receives answer**

**Example (General):**
> **Room Rent** limits define the maximum daily amount the insurer pays for your hospital room. If you exceed this limit, you pay the difference, and **proportionate deduction** may apply to your entire claim.
> 
> Example: If room rent limit is ₹2,000/day but you use a ₹3,000/day room (50% higher), your entire claim gets reduced by 33% (proportionate deduction).
> 
> **Always look for policies with "No Room Rent Limit" or high limits.**
> 
> 💡 Follow-up: Would you like to see policies with no room rent restrictions?

**Example (Policy-Specific - TATA AIG):**
> TATA AIG MediCare has **No Limit on Room Rent**, meaning you can choose any room category (Single, Suite, Deluxe) without worrying about caps or proportionate deductions. This is one of its strongest features.
> 
> 💡 Follow-up questions:
> - What about ICU charges?
> - How does this compare to other policies?

**Example (Comparison):**
> ### TATA AIG MediCare
> **No Limit on Room Rent** - Any room category allowed
> 
> ### Care Health Select
> **1% of Sum Insured per day** - For ₹5L SI, limit is ₹5,000/day
> 
> ### 🔍 Comparison
> **TATA AIG is clearly better** for room rent as it has no restrictions. Care Health's 1% limit means on a ₹5L policy, you can only use rooms up to ₹5,000/day, or face proportionate deduction on your entire claim.

---

## 🎉 Key Takeaways

1. **Feature categories are hardcoded** (not AI-generated) based on insurance industry best practices
2. **Feature values are extracted** from policy documents using AI and stored in database
3. **Database stores human-readable descriptions** (not just binary Yes/No flags)
4. **Answers combine database values + AI analysis** for comprehensive responses
5. **Context-aware questions** automatically adapt based on selected policies
6. **Auto-open functionality** helps users discover policy features proactively
7. **No separate API endpoint** - features flow through standard policy/comparison workflows




















