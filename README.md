# Insurance Policy Chatbot

An AI-powered insurance policy comparison and question-answering system built with **FastAPI**, **React 18**, **LangGraph**, and **Google Gemini**.

**Live:** [polysee.in](https://polysee.in)

---

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Backend Setup](#backend-setup)
  - [Frontend Setup](#frontend-setup)
- [Environment Variables](#environment-variables)
- [API Endpoints](#api-endpoints)
- [Frontend Architecture](#frontend-architecture)
- [Backend Architecture](#backend-architecture)
- [LangGraph Multi-Agent System](#langgraph-multi-agent-system)
- [Database Schema](#database-schema)
- [Deployment](#deployment)
- [Testing](#testing)

---

## Features

- **AI-Powered Q&A** - Ask natural language questions about insurance policies using Gemini 2.0 Flash / 2.5 Pro
- **Multi-Agent Routing** - LangGraph-based orchestrator decomposes complex questions and routes to specialist nodes
- **Policy Comparison** - Compare multiple policies side-by-side with synthesized recommendations
- **Intent Classification** - Automatically classifies queries into GENERAL, DATABASE_QUERY, POLICY_SPECIFIC, or COMPARISON
- **OTP Authentication** - Phone-based login with MSG91 OTP verification
- **Premium Subscriptions** - Razorpay payment integration for premium features
- **Chat History** - Save and resume previous conversations
- **Semantic Search** - Sentence transformers + BM25 hybrid search
- **Rate Limiting** - IP-based rate limiting (10 req/min) on AI endpoints
- **Responsive UI** - Mobile-first design with Tailwind CSS

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, Tailwind CSS, Radix UI, Framer Motion, Recharts |
| Backend | FastAPI, Uvicorn, Python 3.9+ |
| AI/LLM | Google Gemini 2.0 Flash & 2.5 Pro, LangGraph, LangChain |
| NLP | Sentence Transformers, scikit-learn |
| Database | SQLite (policies, users, chat sessions) |
| Payments | Razorpay |
| Auth | MSG91 OTP |

---

## Project Structure

```
insurance-app/
├── backend/                    # FastAPI backend
│   ├── api.py                  # Main API server (primary entry point)
│   ├── api_v2.py - api_v5.py   # Versioned API endpoints
│   ├── database.py             # SQLite database layer (v1 + v2 schemas)
│   ├── gemini_service.py       # Gemini AI integration & PDF analysis
│   ├── intent_classifier.py    # Query intent classification
│   ├── comparison_service.py   # Multi-policy comparison engine
│   ├── general_qa.py           # General insurance Q&A handler
│   ├── sql_generator.py        # Natural language to SQL
│   ├── prompt_manager.py       # Dynamic prompt management
│   ├── prompts.py              # AI prompt templates
│   ├── premium_data.py         # Premium calculations
│   ├── pdf_resolver.py         # PDF document resolution
│   └── langgraph/              # Multi-agent orchestration
│       ├── router.py           # Intent-based routing
│       ├── state.py            # Agent state definitions
│       ├── models.py           # Pydantic models for LLM output
│       ├── graph.py            # Base graph
│       ├── graph_v3.py         # + verification layer
│       ├── graph_v4.py         # + clarification layer
│       ├── graph_v5.py         # + orchestrator & parallel execution
│       └── nodes/              # Specialist agent nodes
│           ├── orchestrator_node.py        # Decomposes compound questions
│           ├── specific_fact_node.py       # Policy-specific fact lookup
│           ├── comparison_node.py          # Policy comparison
│           ├── general_node.py             # General insurance concepts
│           ├── synthesizer_node.py         # Merges sub-answers
│           ├── verifier_node.py            # Response validation
│           ├── fallback_node.py            # Fallback responses
│           ├── comparison_clarifier_node.py
│           └── specific_fact_clarifier_node.py
├── ui/                         # React frontend
│   ├── public/                 # Static assets
│   ├── src/
│   │   ├── App.js              # Main app component (screen routing)
│   │   ├── index.js            # Entry point
│   │   ├── components/
│   │   │   ├── auth/           # OTP login, user profile modal
│   │   │   ├── chat/           # Chat UI, policy comparison panels
│   │   │   ├── common/         # TopBar, modals, loaders, feedback
│   │   │   ├── payment/        # Razorpay integration, subscription
│   │   │   ├── policy/         # Policy cards
│   │   │   └── screens/        # Home, PolicyListing, Pricing, AboutUs, PromptEditor
│   │   ├── contexts/           # AuthContext (React Context)
│   │   ├── services/           # API client, Gemini API service
│   │   └── utils/              # Config, helpers
│   ├── tailwind.config.js      # Tailwind theme (cyan/sky palette)
│   ├── package.json
│   ├── Dockerfile              # Multi-stage: Node build -> Nginx serve
│   ├── nginx.conf              # Production Nginx config (port 8080)
│   └── vercel.json             # Vercel deployment config
├── scripts/                    # Utility scripts
├── tests/                      # Test suite
├── requirements.txt            # Python dependencies
├── Dockerfile                  # Backend Docker config
├── .gitignore
└── README.md
```

---

## Getting Started

### Prerequisites

- **Python 3.9+**
- **Node.js 16+** and npm
- **Google Gemini API key** ([Get one here](https://aistudio.google.com/apikey))

### Backend Setup

```bash
# 1. Clone the repository
git clone git@github.com:velagvk/insurance_updated_chatbot.git
cd insurance_updated_chatbot

# 2. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # On Windows: venv\Scripts\activate

# 3. Install Python dependencies
pip install -r requirements.txt

# 4. Create .env file in the project root
cat > .env << 'EOF'
GOOGLE_API_KEY=your_gemini_api_key_here
DATABASE_PATH=./policies.db
EOF

# 5. Start the backend
python -m uvicorn backend.api:app --reload --host 0.0.0.0 --port 8000
```

The backend will be available at:
- **API:** http://localhost:8000
- **Swagger Docs:** http://localhost:8000/docs
- **Health Check:** http://localhost:8000/health

### Frontend Setup

```bash
# 1. Navigate to the frontend directory
cd ui

# 2. Install dependencies
npm install

# 3. Start the development server
npm start
```

The frontend will be available at **http://localhost:3000**.

In development, the React dev server proxies API requests to `http://localhost:8000` automatically (configured in `ui/package.json` via the `proxy` field).

### Running Both Together (Local Development)

Open two terminals:

**Terminal 1 - Backend:**
```bash
cd insurance_updated_chatbot
source venv/bin/activate
python -m uvicorn backend.api:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 2 - Frontend:**
```bash
cd insurance_updated_chatbot/ui
npm start
```

Visit http://localhost:3000 to use the app.

---

## Environment Variables

### Backend (.env in project root)

| Variable | Required | Description |
|----------|----------|-------------|
| `GOOGLE_API_KEY` | Yes | Google Gemini API key |
| `DATABASE_PATH` | No | Path to SQLite database (default: `./policies.db`) |
| `RAZORPAY_KEY_ID` | No | Razorpay key for payments (needed for premium features) |
| `RAZORPAY_KEY_SECRET` | No | Razorpay secret |
| `RAZORPAY_WEBHOOK_SECRET` | No | Razorpay webhook secret |

### Frontend (ui/.env or ui/.env.production)

| Variable | Required | Description |
|----------|----------|-------------|
| `REACT_APP_API_URL` | No | Backend API URL. Defaults to `http://localhost:8000/api` in dev |

---

## API Endpoints

### Core

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/api/policies` | List all policies (pagination supported) |
| GET | `/api/policies/{id}` | Get single policy |
| GET | `/api/providers` | List insurance providers |
| GET | `/api/categories` | List policy categories |
| GET | `/api/statistics` | Database statistics |

### Chat & AI

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/chat` | Primary chat endpoint (intent-based routing) |
| POST | `/api/chat/v2` | LangGraph v2 (basic routing) |
| POST | `/api/chat/v3` | LangGraph v3 (+ verification) |
| POST | `/api/chat/v4` | LangGraph v4 (+ clarification) |
| POST | `/api/chat/v5` | LangGraph v5 (+ orchestrator, parallel execution) |
| POST | `/api/gemini` | Direct Gemini query |
| POST | `/api/gemini/analyze` | Policy document analysis |

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/otp/send` | Send OTP to phone |
| POST | `/api/auth/otp/verify` | Verify OTP |
| GET | `/api/user/profile/{user_id}` | Get user profile |
| POST | `/api/user/profile` | Update user profile |

### Payments

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/payment/create-order` | Create Razorpay order |
| POST | `/api/payment/verify` | Verify payment |

### Chat History

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/user/chats/{user_id}` | Get all chat sessions |
| POST | `/api/user/chats` | Save chat session |
| DELETE | `/api/user/chats/{user_id}/{session_id}` | Delete a chat |

---

## Frontend Architecture

### Screen Navigation

The app uses **state-based routing** (via `currentScreen` state in `App.js`) rather than React Router:

| Screen Key | Component | Description |
|-----------|-----------|-------------|
| `home` | HomeScreenModern | Landing page with features, FAQs |
| `login` | OTPLogin | Phone OTP authentication |
| `policyAdvisorChat` | PolicyAdvisorChat | Main AI chat interface |
| `policyListing` | PolicyListingScreen | Browse/filter policies |
| `policyDetails` | (inline in App.js) | Single policy detail view |
| `payment` | RazorpayPayment | Payment screen |
| `pricing` | PricingPage | Subscription plans |
| `aboutUs` | AboutUs | About page |
| `promptEditor` | PromptEditor | Admin prompt management |

### Key Frontend Components

- **PolicyAdvisorChat** (`ui/src/components/chat/PolicyAdvisorChat.jsx`) - The main chat interface. Sends queries to `/api/chat/v2` or `/api/chat/v4`, displays AI responses with follow-up suggestions, and supports policy comparison mode.

- **MenuSidePanel** (`ui/src/components/chat/MenuSidePanel.jsx`) - Side navigation with links to all screens, chat history, and user profile.

- **HomeScreenModern** (`ui/src/components/screens/Home/HomeScreenModern.jsx`) - Landing page with feature highlights, animated sections, and FAQs.

- **PolicyComparisonModern** (`ui/src/components/chat/PolicyComparisonModern.jsx`) - Side-by-side policy comparison view.

- **FeedbackModal** (`ui/src/components/common/FeedbackModal.jsx`) - Collects user feedback.

### API Communication

All backend calls go through two service files:

- **`ui/src/services/geminiApi.js`** - High-level methods: `chatWithAI()`, `chatWithAI_v4()`, `askPolicyQuestion()`, `getPolicyAnalysis()`
- **`ui/src/services/apiClient.js`** - HTTP client with retry logic, timeouts (30s default, 60s for comparisons), and AbortController support

### API URL Resolution (`ui/src/utils/config.js`)

- **Local dev (localhost):** `http://localhost:8000/api`
- **Production:** `/api` (Nginx proxied)
- **Override:** Set `REACT_APP_API_URL` environment variable

### Styling

- **Tailwind CSS** with custom cyan/sky color palette
- **Radix UI** for accessible primitives (accordion, dialog, tabs, tooltip)
- **Framer Motion** for animations
- Responsive breakpoints: `xs: 320px`, `mobile: 375px`, `sm: 640px`, `md: 768px`, `lg: 1024px`

### State Management

- **AuthContext** (React Context) for authentication state
- **useState hooks** for component-level state
- **localStorage** for persisting user session and screen state

---

## Backend Architecture

```
Request Flow:

User Query
    |
    v
FastAPI (backend/api.py)
    |
    v
Intent Classifier (intent_classifier.py)
    |
    +--> GENERAL -----------> GeneralQAHandler (general_qa.py)
    +--> DATABASE_QUERY -----> SQLQueryGenerator (sql_generator.py)
    +--> POLICY_SPECIFIC ----> GeminiPolicyService (gemini_service.py)
    +--> COMPARISON ---------> ComparisonService (comparison_service.py)
    |
    v
Formatted Response (HTML) --> Frontend
```

### Key Services

| Service | File | Purpose |
|---------|------|---------|
| GeminiPolicyService | `gemini_service.py` | Policy analysis, PDF parsing, Q&A with Gemini models |
| IntentClassifier | `intent_classifier.py` | Classifies user queries into 4 intent categories |
| ComparisonService | `comparison_service.py` | Multi-policy comparison with synthesized recommendations |
| GeneralQAHandler | `general_qa.py` | Handles general insurance questions and concepts |
| SQLQueryGenerator | `sql_generator.py` | Converts natural language to SQL for policy search |
| PremiumData | `premium_data.py` | Premium calculation and formatting |
| PromptManager | `prompt_manager.py` | Dynamic prompt templates with version history |

### Gemini Models Used

| Use Case | Model |
|----------|-------|
| Intent classification | Gemini 2.0 Flash (fast, cheap) |
| Simple policy facts | Gemini 2.0 Flash |
| Complex analysis & comparison | Gemini 2.5 Pro |
| General Q&A | Gemini 2.5 Pro |
| Response verification | Gemini 2.5 Pro |

---

## LangGraph Multi-Agent System

The app has multiple LangGraph versions (v2-v5) with increasing sophistication:

### V5 (Latest) - Multi-Agent Orchestrator

```
START
  |
  v
Orchestrator (decompose & assess clarity)
  |
  +-- UNCLEAR --> Clarification --> END
  |
  +-- SIMPLE --> Specialist Node --> Verifier --> END
  |                                     |
  |                                     +--> Fallback --> END
  |
  +-- COMPLEX --> Parallel Sub-Questions --> Synthesizer --> Verifier --> END
```

**Nodes:**
- **Orchestrator** - Breaks complex questions into sub-questions, routes to specialists
- **Specific Fact Node** - Handles policy-specific detail lookups
- **Comparison Node** - Compares multiple policies
- **General Node** - General insurance concepts
- **Synthesizer** - Merges parallel sub-answers into coherent response
- **Verifier** - Validates response accuracy and completeness
- **Fallback** - Provides response when verification fails
- **Clarifier Nodes** - Ask follow-up questions when queries are ambiguous

---

## Database Schema

### PolicyDatabase (v1) - Users & Auth

| Table | Purpose |
|-------|---------|
| `users` | User profiles, phone, auth, premium status, usage quota |
| `transactions` | Razorpay payment records |
| `chat_sessions` | Conversation history |
| `feedback` | User feedback |
| `custom_prompts` | Dynamic prompt management |
| `policy_premiums` | Premium pricing data |

### PolicyDatabaseV2 - Policies

| Table | Purpose |
|-------|---------|
| `policies_v2` | Policy details (indexed columns + JSON fields for flexible queries) |
| `policy_chunks` | Chunked text with embeddings for semantic search |
| `policy_section_summaries` | Pre-computed section summaries |

**User quotas:** Free tier = 10 questions/month, Premium = 500 questions/month.

---

## Deployment

### Docker (Backend)

```bash
docker build -t insurance-backend .
docker run -p 8000:8000 --env-file .env insurance-backend
```

### Docker (Frontend)

```bash
cd ui
docker build -t insurance-frontend .
docker run -p 8080:8080 insurance-frontend
```

### Vercel (Frontend)

The frontend includes a `vercel.json` config. Set `REACT_APP_API_URL` in Vercel environment settings.

### Google Cloud Run

See [CLOUD_RUN_DEPLOYMENT.md](CLOUD_RUN_DEPLOYMENT.md) for detailed GCP deployment instructions.

---

## Testing

```bash
# Activate virtual environment
source venv/bin/activate

# Run all tests
pytest tests/

# Run specific test files
pytest test_intent_classifier.py
pytest test_conversation_flow.py
pytest test_policy_resolver.py

# Test the API manually
curl http://localhost:8000/health
curl http://localhost:8000/api/policies?limit=5
```

---

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/your-feature`)
3. Make your changes
4. Run tests
5. Submit a pull request

## License

This project is licensed under the MIT License.
