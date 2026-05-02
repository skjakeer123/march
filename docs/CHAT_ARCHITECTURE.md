# Insurance Chat Architecture - Detailed Technical Documentation

## Overview

The chat system uses a **LangGraph-based state machine** with multiple routing layers to handle different types of insurance questions. The system does **NOT use traditional RAG (Retrieval Augmented Generation)** - instead, it sends **full policy documents** directly to Gemini.

---

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                                 USER INPUT                                       │
│                           "What is the maternity waiting period?"                │
└─────────────────────────────────────────────────────────────────────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              POST /api/chat                                      │
│                                                                                  │
│   Input:                                                                         │
│   • question: string                                                             │
│   • policy_ids: string[]  (selected policies)                                    │
│   • chat_history: Message[]                                                      │
│   • user_id: string                                                              │
└─────────────────────────────────────────────────────────────────────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                            LANGGRAPH STATE MACHINE                               │
│                                                                                  │
│   File: backend/langgraph/graph.py                                               │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## Layer 1: Main Router (Intent Classification)

**File:** `backend/langgraph/router.py`
**Model:** `gemini-2.0-flash` (fast, low latency)
**Temperature:** 0.1 (deterministic)

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              ROUTER NODE                                         │
│                          (First Decision Point)                                  │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   INPUT:                                                                         │
│   • User question                                                                │
│   • Number of selected policies (0, 1, 2+)                                       │
│   • Policy names                                                                 │
│                                                                                  │
│   CLASSIFICATION RULES (Priority Order):                                         │
│                                                                                  │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │ PRIORITY 1: "this policy", "my policy" + policy selected                │   │
│   │             → SPECIFIC_FACT (confidence: 0.95)                          │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│                              │ NO                                                │
│                              ▼                                                   │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │ PRIORITY 2: 2+ policies + "compare", "vs", "difference", "better"       │   │
│   │             → COMPARISON (confidence: 0.90)                             │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│                              │ NO                                                │
│                              ▼                                                   │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │ PRIORITY 3: 1+ policies + feature question                              │   │
│   │             (coverage, benefits, limits, exclusions)                    │   │
│   │             → SPECIFIC_FACT (confidence: 0.85)                          │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│                              │ NO                                                │
│                              ▼                                                   │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │ PRIORITY 4: 0 policies + "what is", "how does", "explain"               │   │
│   │             → GENERAL_CONCEPT (confidence: 0.90)                        │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│                              │ NO                                                │
│                              ▼                                                   │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │ PRIORITY 5: "list", "show", "which policies", "filter"                  │   │
│   │             → SPECIFIC_FACT (database query sub-intent)                 │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│                              │ NO                                                │
│                              ▼                                                   │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │ FALLBACK: policy selected → SPECIFIC_FACT                               │   │
│   │           no policy → GENERAL_CONCEPT                                   │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│                                                                                  │
│   OUTPUT: { intent, reasoning, confidence }                                      │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
                                       │
                    ┌──────────────────┼──────────────────┐
                    │                  │                  │
                    ▼                  ▼                  ▼
             ┌──────────┐      ┌─────────────┐     ┌────────────┐
             │ GENERAL  │      │SPECIFIC_FACT│     │ COMPARISON │
             │  NODE    │      │    NODE     │     │    NODE    │
             └──────────┘      └─────────────┘     └────────────┘
```

---

## Layer 2: Specific Fact Node (Secondary Router)

**File:** `backend/langgraph/nodes/specific_fact_node.py`

This node has **its own internal routing logic** to decide between:
1. **Database Query** → SQL generation and execution
2. **Policy Analysis** → Gemini with document context

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           SPECIFIC FACT NODE                                     │
│                        (Secondary Decision Point)                                │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   INPUT: question, selected_policies[], chat_history                             │
│                                                                                  │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │                    DATABASE QUERY DETECTION                             │   │
│   │                                                                         │   │
│   │   Regex Patterns Checked:                                               │   │
│   │   • "which policies"                                                    │   │
│   │   • "list (?:all |the )?policies"                                       │   │
│   │   • "show (?:me )?(?:all |the )?policies"                               │   │
│   │   • "policies (?:with|that have|that include)"                          │   │
│   │   • "top \d+ policies"                                                  │   │
│   │   • "best policies", "cheapest policies"                                │   │
│   │   • "filter policies", "search (?:for )?policies"                       │   │
│   │   • "how many policies"                                                 │   │
│   └───────────────────────────────┬─────────────────────────────────────────┘   │
│                                   │                                              │
│                    ┌──────────────┴──────────────┐                               │
│                    │ MATCH                       │ NO MATCH                      │
│                    ▼                             ▼                               │
│   ┌─────────────────────────┐    ┌─────────────────────────────────────────┐    │
│   │   DATABASE QUERY PATH   │    │      POLICY ANALYSIS PATH               │    │
│   │                         │    │                                         │    │
│   │   → _handle_database_   │    │   → _handle_policy_analysis()           │    │
│   │      query()            │    │                                         │    │
│   └───────────┬─────────────┘    └──────────────────┬──────────────────────┘    │
│               │                                      │                           │
│               ▼                                      ▼                           │
│   ┌─────────────────────────┐    ┌─────────────────────────────────────────┐    │
│   │   SQL QUERY GENERATOR   │    │     QUESTION COMPLEXITY CLASSIFIER      │    │
│   │   (See Layer 3)         │    │     (See Layer 3)                       │    │
│   └─────────────────────────┘    └─────────────────────────────────────────┘    │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## Layer 3A: SQL Query Generation Flow

**File:** `backend/sql_generator.py`
**Model:** `gemini-2.5-pro`
**Temperature:** 0.1 (precise SQL generation)

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                          SQL QUERY GENERATION FLOW                               │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   INPUT: "Show me policies with maternity cover and CSR > 90%"                   │
│                                                                                  │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │ STEP 1: GENERATE SQL (Gemini 2.5 Pro)                                   │   │
│   │                                                                         │   │
│   │   Prompt includes:                                                      │   │
│   │   • Database schema (policies_v2 table)                                 │   │
│   │   • User question                                                       │   │
│   │   • Interpretation guidelines:                                          │   │
│   │     - "better CSR" → claim_settlement_ratio > 90                        │   │
│   │     - "with maternity" → has_maternity_cover = 1                        │   │
│   │     - "affordable" → ORDER BY premium_value ASC                         │   │
│   │                                                                         │   │
│   │   Output: JSON { sql_query, explanation, result_columns }               │   │
│   └───────────────────────────────┬─────────────────────────────────────────┘   │
│                                   │                                              │
│                                   ▼                                              │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │ STEP 2: VALIDATE SQL                                                    │   │
│   │                                                                         │   │
│   │   Security Checks:                                                      │   │
│   │   • Must start with SELECT                                              │   │
│   │   • No dangerous keywords: DROP, DELETE, INSERT, UPDATE, ALTER          │   │
│   │   • No SQL injection patterns: UNION SELECT, --, /*, */                 │   │
│   │   • Max 1 semicolon (no multiple statements)                            │   │
│   └───────────────────────────────┬─────────────────────────────────────────┘   │
│                                   │                                              │
│                    ┌──────────────┴──────────────┐                               │
│                    │ VALID                       │ INVALID                       │
│                    ▼                             ▼                               │
│   ┌─────────────────────────┐    ┌─────────────────────────────────────────┐    │
│   │ STEP 3: EXECUTE SQL     │    │   Return Error:                         │    │
│   │                         │    │   "Generated query failed safety        │    │
│   │   • Connect to SQLite   │    │    validation"                          │    │
│   │   • Execute SELECT      │    └─────────────────────────────────────────┘    │
│   │   • Fetch results       │                                                    │
│   └───────────┬─────────────┘                                                    │
│               │                                                                  │
│               ▼                                                                  │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │ STEP 4: FORMAT RESULTS (Natural Language)                               │   │
│   │                                                                         │   │
│   │   Output: "I found 5 policies matching your query.                      │   │
│   │           1. Care Supreme by Care Health Insurance                      │   │
│   │              CSR: 92.5% | 12,000 hospitals | Maternity ✓                │   │
│   │           2. ..."                                                       │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## Layer 3B: Policy Analysis Flow (Question Complexity Router)

**File:** `backend/gemini_service.py` + `backend/langgraph/nodes/specific_fact_node.py`

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                       QUESTION COMPLEXITY CLASSIFIER                             │
│                          (Third Decision Point)                                  │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   INPUT: "What are the exclusions in this policy?"                               │
│                                                                                  │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │                    COMPLEX QUESTION PATTERNS                            │   │
│   │                                                                         │   │
│   │   Patterns that trigger PDF upload:                                     │   │
│   │   • Exclusions: "what.*exclusions", "is.*excluded"                      │   │
│   │   • Sub-limits: "sub[- ]?limits", "disease[- ]?specific limits"         │   │
│   │   • Fine print: "fine print", "hidden clauses", "loopholes"             │   │
│   │   • Claim issues: "claim denial", "why.*rejected"                       │   │
│   │   • Exact wording: "exact wording", "quote from policy"                 │   │
│   │   • Specific diseases: "cancer.*cover", "heart.*treatment"              │   │
│   │   • Riders: "rider.*terms", "add-on.*conditions"                        │   │
│   │   • Legal: "grievance", "arbitration", "ombudsman"                      │   │
│   │   • Scenarios: "what if", "in case of"                                  │   │
│   │                                                                         │   │
│   │   Confidence Scoring:                                                   │   │
│   │   • 3+ pattern matches → COMPLEX (0.95)                                 │   │
│   │   • 2 pattern matches → COMPLEX (0.85)                                  │   │
│   │   • 1 pattern match → COMPLEX (0.70)                                    │   │
│   │   • 0 matches + long question + specific keywords → COMPLEX (0.60)      │   │
│   │   • Otherwise → SIMPLE (0.80)                                           │   │
│   └───────────────────────────────┬─────────────────────────────────────────┘   │
│                                   │                                              │
│                    ┌──────────────┴──────────────┐                               │
│                    │ COMPLEX                     │ SIMPLE                        │
│                    ▼                             ▼                               │
│   ┌─────────────────────────────┐  ┌────────────────────────────────────────┐   │
│   │   PDF UPLOAD PATH           │  │   JSON CONTEXT PATH                    │   │
│   │   (ask_policy_question_     │  │   (ask_policy_question)                │   │
│   │    with_pdf)                │  │                                        │   │
│   └───────────┬─────────────────┘  └──────────────────┬─────────────────────┘   │
│               │                                        │                         │
│               ▼                                        ▼                         │
│   ┌─────────────────────────────┐  ┌────────────────────────────────────────┐   │
│   │ • Find PDF path for policy  │  │ • Load full policy JSON from DB        │   │
│   │ • Upload PDF to Gemini      │  │ • Build context block with:            │   │
│   │ • Send with PDF_ANALYSIS_   │  │   - Policy features (CSR, hospitals)   │   │
│   │   PROMPT                    │  │   - Complete policy JSON               │   │
│   │ • Model: gemini-2.5-pro     │  │ • Send to Gemini with POLICY_QA_PROMPT │   │
│   │ • If fails → fallback to    │  │ • Model: gemini-2.5-pro                │   │
│   │   JSON path                 │  │                                        │   │
│   └─────────────────────────────┘  └────────────────────────────────────────┘   │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## Document Handling: NOT RAG - Full Document Submission

**Important:** The system does **NOT** use traditional RAG (chunking + embedding + retrieval). Instead:

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                       DOCUMENT HANDLING STRATEGY                                 │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │                    SIMPLE QUESTIONS                                     │   │
│   │                                                                         │   │
│   │   Document: Full Policy JSON (from policies_v2 database)                │   │
│   │                                                                         │   │
│   │   Context Block Includes:                                               │   │
│   │   ┌─────────────────────────────────────────────────────────────────┐   │   │
│   │   │ KEY POLICY METRICS:                                             │   │   │
│   │   │ - Claim Settlement Ratio: 92.5%                                 │   │   │
│   │   │ - Network Hospitals: 12,000                                     │   │   │
│   │   │ - Room Rent: No capping                                         │   │   │
│   │   │ - Copayment: None                                               │   │   │
│   │   │ - Maternity Coverage: Available                                 │   │   │
│   │   │ ...                                                             │   │   │
│   │   └─────────────────────────────────────────────────────────────────┘   │   │
│   │   ┌─────────────────────────────────────────────────────────────────┐   │   │
│   │   │ COMPLETE POLICY DETAILS:                                        │   │   │
│   │   │ {                                                               │   │   │
│   │   │   "policy_identification": { ... },                             │   │   │
│   │   │   "provider_information": { ... },                              │   │   │
│   │   │   "coverage_benefits": { ... },                                 │   │   │
│   │   │   "exclusions": { ... },                                        │   │   │
│   │   │   "waiting_periods": { ... },                                   │   │   │
│   │   │   ...entire JSON document...                                    │   │   │
│   │   │ }                                                               │   │   │
│   │   └─────────────────────────────────────────────────────────────────┘   │   │
│   │                                                                         │   │
│   │   Sent to: Gemini 2.5 Pro with POLICY_QA_PROMPT                         │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│                                                                                  │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │                    COMPLEX QUESTIONS                                    │   │
│   │                                                                         │   │
│   │   Document: Original PDF file uploaded directly to Gemini               │   │
│   │                                                                         │   │
│   │   Process:                                                              │   │
│   │   1. Find PDF path using pdf_resolver.find_pdf_for_policy_id()          │   │
│   │   2. Validate: exists, < 20MB                                           │   │
│   │   3. Read PDF bytes                                                     │   │
│   │   4. Send to Gemini as multipart:                                       │   │
│   │      - Part 1: PDF bytes (application/pdf)                              │   │
│   │      - Part 2: PDF_ANALYSIS_PROMPT                                      │   │
│   │                                                                         │   │
│   │   Sent to: Gemini 2.5 Pro with PDF_ANALYSIS_PROMPT                      │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│                                                                                  │
│   NOTE: The RAG code (embedding search, cross-encoder reranking) exists in      │
│   gemini_service.py but is DISABLED (returns empty results). See line 275-279:  │
│                                                                                  │
│       def retrieve_policy_context(...):                                          │
│           # Temporarily disabled to avoid HuggingFace rate-limiting.            │
│           return {"summaries": {}, "relevant_chunks": []}                       │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## Complete Flow Diagram

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              COMPLETE CHAT FLOW                                  │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│                              USER QUESTION                                       │
│                                    │                                             │
│                                    ▼                                             │
│                           ┌────────────────┐                                     │
│                           │  POST /api/chat │                                    │
│                           └───────┬────────┘                                     │
│                                   │                                              │
│                                   ▼                                              │
│   ╔═══════════════════════════════════════════════════════════════════════════╗ │
│   ║                     LAYER 1: MAIN ROUTER                                  ║ │
│   ║                     (Gemini 2.0 Flash)                                    ║ │
│   ║                                                                           ║ │
│   ║   Classifies into: GENERAL | SPECIFIC_FACT | COMPARISON                   ║ │
│   ╚═══════════════════════════════════════════════════════════════════════════╝ │
│                                   │                                              │
│              ┌────────────────────┼────────────────────┐                         │
│              │                    │                    │                         │
│              ▼                    ▼                    ▼                         │
│   ┌──────────────────┐  ┌─────────────────┐  ┌─────────────────┐                │
│   │   GENERAL NODE   │  │ SPECIFIC_FACT   │  │  COMPARISON     │                │
│   │                  │  │     NODE        │  │     NODE        │                │
│   │ • Semantic search│  │                 │  │                 │                │
│   │   predefined Q&A │  │      ┌──────────┴──────────┐        │                │
│   │ • Fallback to    │  │      │                     │        │                │
│   │   Gemini Pro     │  │      ▼                     ▼        │                │
│   └──────────────────┘  │ ╔════════════╗  ╔═══════════════╗   │                │
│                         │ ║  LAYER 2   ║  ║   LAYER 2     ║   │                │
│                         │ ║  DATABASE  ║  ║   POLICY      ║   │                │
│                         │ ║  QUERY?    ║  ║   ANALYSIS    ║   │                │
│                         │ ╚═════╤══════╝  ╚═══════╤═══════╝   │                │
│                         │       │                 │           │                │
│                         │       ▼                 ▼           │                │
│                         │ ┌───────────┐  ┌────────────────┐   │                │
│                         │ │SQL        │  │╔══════════════╗│   │                │
│                         │ │Generator  │  │║  LAYER 3     ║│   │                │
│                         │ │           │  │║  COMPLEX?    ║│   │                │
│                         │ │• Generate │  │╚══════╤═══════╝│   │                │
│                         │ │• Validate │  │       │        │   │                │
│                         │ │• Execute  │  │   ┌───┴───┐    │   │                │
│                         │ │• Format   │  │   │       │    │   │                │
│                         │ └───────────┘  │   ▼       ▼    │   │                │
│                         │                │ ┌────┐ ┌─────┐ │   │                │
│                         │                │ │PDF │ │JSON │ │   │                │
│                         │                │ │    │ │     │ │   │ • Get answers  │
│                         │                │ │    │ │Full │ │   │   per policy   │
│                         │                │ │    │ │Doc  │ │   │ • Synthesize   │
│                         │                │ └────┘ └─────┘ │   │   comparison   │
│                         │                └────────────────┘   │                │
│                         └─────────────────────────────────────┘                │
│                                                                                  │
│                                   │                                              │
│                                   ▼                                              │
│                           ┌────────────────┐                                     │
│                           │ Format Response│                                     │
│                           │ (Markdown→HTML)│                                     │
│                           └───────┬────────┘                                     │
│                                   │                                              │
│                                   ▼                                              │
│                           ┌────────────────┐                                     │
│                           │   JSON Response │                                    │
│                           │   to Frontend   │                                    │
│                           └────────────────┘                                     │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## Model Usage Summary

| Layer | Decision Point | Model | Temperature | Purpose |
|-------|---------------|-------|-------------|---------|
| 1 | Main Router | `gemini-2.0-flash` | 0.1 | Fast intent classification |
| 2 | SQL Generation | `gemini-2.5-pro` | 0.1 | Precise SQL query generation |
| 3 | Policy Analysis (Simple) | `gemini-2.5-pro` | 0.7 | JSON document Q&A |
| 3 | Policy Analysis (Complex) | `gemini-2.5-pro` | 0.7 | PDF document analysis |
| - | General Concepts | `gemini-2.5-pro` | 0.7 | Educational responses |
| - | Comparison Synthesis | `gemini-2.5-pro` | 0.7 | Multi-policy comparison |

---

## File Reference

| File | Purpose |
|------|---------|
| `backend/langgraph/graph.py` | LangGraph state machine definition |
| `backend/langgraph/router.py` | Layer 1: Intent classification |
| `backend/langgraph/nodes/specific_fact_node.py` | Layer 2 & 3: Database/Policy routing |
| `backend/sql_generator.py` | SQL query generation and execution |
| `backend/gemini_service.py` | Policy document analysis (JSON & PDF) |
| `backend/langgraph/nodes/general_node.py` | General concept Q&A |
| `backend/langgraph/nodes/comparison_node.py` | Multi-policy comparison |

---

## Key Architectural Decisions

1. **No RAG**: Full documents sent to Gemini instead of chunked retrieval
   - Simpler architecture
   - More accurate answers (no chunk boundary issues)
   - Leverages Gemini's large context window

2. **Three-Layer Routing**: Ensures questions are handled by the most appropriate handler
   - Layer 1: Intent type
   - Layer 2: Database vs Document analysis
   - Layer 3: Simple vs Complex (JSON vs PDF)

3. **PDF Upload for Complex Questions**: Original policy wording for accuracy
   - Exclusions, sub-limits, fine print
   - Exact policy language when needed

4. **SQL Generation with Validation**: Safe database queries
   - Gemini generates SQL
   - Strict validation before execution
   - Natural language result formatting
