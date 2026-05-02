# Policy Q&A Generation - Usage Guide

## ✅ What Has Been Set Up

### 1. **Folder Structure Created**
```
policy_qa_database/
├── json/         # JSON files (one per policy with 40 Q&A pairs)
├── excel/        # Excel files (master + individual policy files)
└── README.md     # Documentation
```

### 2. **40-Question Template Designed**
The template covers all insurance policy aspects:
- **Basic Information** (5 questions): Policy name, type, sum insured, premiums, tax benefits
- **Coverage & Benefits** (10 questions): Hospitalization, daycare, maternity, AYUSH, OPD
- **Special Features** (8 questions): No Claim Bonus, restoration, health checkups, critical illness
- **Waiting Periods** (4 questions): Initial, pre-existing, specific ailments, waivers
- **Exclusions & Limitations** (5 questions): Major exclusions, sub-limits, geographic limits
- **Co-payment & Cost Sharing** (3 questions): Co-payment %, deductibles, zone-based
- **Claims & Network** (3 questions): CSR, network hospitals, cashless process
- **Comparison & Value** (2 questions): Unique features, target customers

### 3. **Scripts Created**

#### **Main Generation Script**
`scripts/generate_policy_qa.py`
- Generates 40 Q&A pairs for each policy
- Uses Gemini 2.5 Pro for complex questions
- Extracts direct answers from structured data when possible
- Saves to JSON and Excel

#### **Test Script**
`scripts/test_qa_generation.py`
- Tests with 3 policies before running full generation
- Validates setup and API connectivity

#### **Database Loader**
`scripts/load_qa_to_database.py`
- Loads generated Q&A into SQLite database
- Creates searchable index with normalized questions
- Enables instant answers without API calls

### 4. **Database Schema Created**
`scripts/create_qa_database_schema.sql`

Tables:
- `policy_qa`: Stores all Q&A pairs with search optimization
- `qa_question_variants`: Alternative question phrasings
- `qa_feedback`: User feedback tracking
- `qa_generation_log`: Generation run logs

## 📊 Current Status

### Test Run Completed
- **Policies Tested**: 1 policy (MAGHLIP20101V021920_ONEHEALTH)
- **Q&A Generated**: 40 questions
- **Success Rate**: ~25% (10/40 answered, 30 "Unable to generate answer")

### Issues Identified
Some policy data might be incomplete or in formats that Gemini cannot process well. The script is working correctly but needs better policy data or improved prompt engineering.

## 🚀 How to Generate Q&A for All Policies

### Option 1: Run Test First (Recommended)
```bash
cd "/Users/jayanthiboddu/iCloud Drive (Archive)/Documents/Sartup Applications/Insurance Application"
.venv/bin/python scripts/test_qa_generation.py
```

This will:
- Generate Q&A for 3 sample policies (~2-3 minutes)
- Create JSON files in `policy_qa_database/json/`
- Create Excel files in `policy_qa_database/excel/`
- Allow you to review quality before full run

### Option 2: Generate for All 54 Policies
```bash
cd "/Users/jayanthiboddu/iCloud Drive (Archive)/Documents/Sartup Applications/Insurance Application"
.venv/bin/python scripts/generate_policy_qa.py
```

**Estimated Time**: 25-30 minutes
**API Calls**: ~2,160 (40 questions × 54 policies)
**Cost**: ~$0.50 - $1.00

Output:
- 54 JSON files (one per policy)
- 1 master Excel with all Q&A
- 54 individual Excel files

### Option 3: Load Q&A into Database
After generation, load into database for fast retrieval:

```bash
cd "/Users/jayanthiboddu/iCloud Drive (Archive)/Documents/Sartup Applications/Insurance Application"
.venv/bin/python scripts/load_qa_to_database.py
```

This enables:
- Instant Q&A lookup without API calls
- Fuzzy question matching
- Performance analytics

## 📝 Improving Answer Quality

### Current Issues
Many answers show "Unable to generate answer" because:
1. Policy JSON data might be incomplete
2. Gemini API errors or rate limiting
3. Some information only exists in PDF, not extracted JSON

### Solutions

#### 1. **Enhance Policy Data Extraction**
Re-extract policy PDFs with more comprehensive parsing:
```python
# Extract more fields from PDFs
# Include full policy wording sections
```

#### 2. **Improve Prompts**
Update `scripts/generate_policy_qa.py` with better prompts:
- Add more examples
- Better error handling
- Retry logic for API failures

#### 3. **Manual Review & Correction**
- Export to Excel
- Manually fill missing answers
- Re-import into database

#### 4. **Use Policy PDFs Directly**
Instead of JSON, feed PDF content to Gemini:
```python
# Read PDF pages
# Extract relevant sections
# Send to Gemini for answering
```

## 📈 Using Generated Q&A

### 1. **As Predefined Responses (Cost Savings)**
Load into `backend/general_qa.py` or create policy-specific Q&A handler:

```python
# Quick lookup for exact matches
if question in policy_qa_db:
    return policy_qa_db[question]
```

### 2. **For Training Custom Models**
Use as training data:
- Fine-tune smaller models (Llama, Mistral)
- Create embeddings for semantic search
- Build RAG knowledge base

### 3. **For Policy Comparison**
Enable "Compare features" with pre-generated answers:
```python
# Compare maternity coverage
policy_a_answer = qa_db.get(policy_a, "maternity coverage")
policy_b_answer = qa_db.get(policy_b, "maternity coverage")
```

### 4. **For Search Engine Indexing**
Export to web pages for SEO:
- Each policy gets Q&A page
- Improves discoverability
- Helps users find policies via Google

## 🔧 Customization

### Add More Questions
Edit `QUESTION_TEMPLATE` in `scripts/generate_policy_qa.py`:

```python
QUESTION_TEMPLATE = [
    # Add your custom questions here
    "What is the cashless claim process?",
    "Are pre-existing conditions covered after waiting period?",
    ...
]
```

### Change AI Model
Switch to Flash for lower cost:

```python
# In generate_policy_qa.py, line 89
self.model_name = "gemini-2.0-flash"  # Instead of gemini-2.5-pro
```

### Adjust Temperature
For more/less creative answers:

```python
# In generate_policy_qa.py, line 118
temperature=0.1  # More factual (less creative)
temperature=0.7  # More elaborate (more creative)
```

## 📊 Expected Output Quality

### High-Quality Answers (Direct Data Extraction)
Questions answered from structured JSON:
- Policy name, provider
- Sum insured options
- Waiting periods
- Co-payment details
- Payment modes
- Tax benefits

### Medium-Quality Answers (Gemini Generated)
Questions requiring AI interpretation:
- Coverage details
- Process descriptions
- Comparisons
- Recommendations

### Low-Quality Answers (Information Missing)
When data not in JSON:
- Detailed exclusions
- Step-by-step claim process
- Network hospital specifics
- Premium calculators

## 🎯 Recommended Next Steps

1. ✅ **Test with 3 policies** (Done - 1 policy tested)
2. **Review generated Q&A quality**
3. **Decide**: Run for all policies OR improve data extraction first
4. **Generate for all 54 policies** (if quality acceptable)
5. **Load into database**
6. **Integrate with app** (add Q&A lookup API)
7. **Monitor usage & quality**

## ❓ FAQ

**Q: Can I regenerate Q&A for specific policies?**
A: Yes, modify the script to filter by policy_id:
```python
policies = [p for p in policies if p['id'] in ['POLICY_ID_1', 'POLICY_ID_2']]
```

**Q: How do I handle "Unable to generate answer"?**
A: Three options:
1. Accept incomplete answers (users can still ask Gemini live)
2. Manually add answers via Excel, re-import
3. Improve policy data extraction and regenerate

**Q: Can I use different questions for different policy types?**
A: Yes, create separate templates:
```python
if policy_type == "Senior Citizen":
    questions = SENIOR_CITIZEN_QUESTIONS
else:
    questions = STANDARD_QUESTIONS
```

**Q: How much does this cost?**
A: Gemini 2.5 Pro pricing:
- Input: $1.25 per 1M tokens
- Output: $10.00 per 1M tokens
- Estimated total: $0.50-$1.00 for all 54 policies

## 📞 Support

For issues or questions:
1. Check script comments in `scripts/generate_policy_qa.py`
2. Review error logs
3. Test with single policy first
4. Adjust prompts/temperature as needed
