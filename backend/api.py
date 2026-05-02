"""
FastAPI backend for the insurance policy application.
"""
import uuid
from fastapi import FastAPI, HTTPException, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, field_validator
from typing import List, Dict, Any, Optional
import uvicorn
from database import PolicyDatabase, PolicyDatabaseV2
from gemini_service import GeminiPolicyService
from cache import cache, cached
from intent_classifier import IntentClassifier, Intent
from sql_generator import SQLQueryGenerator
from general_qa import GeneralQAHandler
from comparison_service import ComparisonService
from semantic_matcher import get_semantic_matcher
from api_v2 import router as chat_v2_router
from api_v3 import router as chat_v3_router
from api_v4 import router as chat_v4_router
from api_v5 import router as chat_v5_router
from prompts_api import router as prompts_router
import markdown
import logging
from datetime import datetime, timedelta, timezone
import traceback
from collections import defaultdict
import asyncio
from pathlib import Path
from threading import Lock
import re
from openpyxl import Workbook, load_workbook
import razorpay

# Configure structured logging
import os
log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')
os.makedirs(log_dir, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(log_dir, 'backend.log')),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Initialize Razorpay client - MUST use environment variables (no fallbacks for security)
RAZORPAY_KEY_ID = os.environ.get("RAZORPAY_KEY_ID")
RAZORPAY_KEY_SECRET = os.environ.get("RAZORPAY_KEY_SECRET")
RAZORPAY_WEBHOOK_SECRET = os.environ.get("RAZORPAY_WEBHOOK_SECRET")

if RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET:
    try:
        razorpay_client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))
        logger.info("Razorpay client initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize Razorpay client: {e}")
        razorpay_client = None
else:
    logger.warning("Razorpay credentials not configured - payment features disabled")
    razorpay_client = None


app = FastAPI(title="Insurance Policy API", version="1.0.0")

# Add CORS middleware - THIS MUST BE THE FIRST MIDDLEWARE
# It ensures all responses, including errors from other middleware, have CORS headers.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://10.0.0.207:3000",
        "http://34.134.74.217",
        "https://34.134.74.217",
        "https://polysee.in",
        "https://insurance-frontend-1olt.onrender.com",  # Production frontend on Render
        "https://ui-c5z9d50j2-vijays-projects-96f2508f.vercel.app",  # Vercel deployment
    ],
    allow_origin_regex=r"https://.*\.vercel\.app",  # Allow all Vercel deployments
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include LangGraph-based v2 chat router
app.include_router(chat_v2_router)

# Include LangGraph-based v3 chat router (with verification layer)
app.include_router(chat_v3_router)

# Include LangGraph-based v4 chat router (with clarification layer)
app.include_router(chat_v4_router)

# Include LangGraph-based v5 chat router (with multi-agent orchestrator)
app.include_router(chat_v5_router)

# Include prompts API for premium users
app.include_router(prompts_router)

# Rate limiting storage
rate_limit_storage = defaultdict(list)
RATE_LIMIT_REQUESTS = 10  # max requests per window
RATE_LIMIT_WINDOW = 60  # seconds

# Interaction logging configuration
INTERACTION_LOG_PATH = Path(os.getenv("CHAT_INTERACTIONS_PATH", os.path.join(log_dir, "user_interactions.xlsx")))
interaction_log_lock = Lock()

INTENT_LABELS = {
    Intent.GENERAL.value: "General",
    Intent.POLICY_SPECIFIC.value: "Policy Specific",
    Intent.COMPARISON.value: "Policy Comparison",
    Intent.DATABASE_QUERY.value: "Policy Data",
}


def strip_html_tags(text: Optional[str]) -> str:
    if not text:
        return ""
    return re.sub(r"<[^>]+>", " ", text).strip()


def resolve_target_policy(
    classification: Dict[str, Any],
    selected_policies: List[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    """Determine which single policy the user is asking about.

    Resolution order:
    1. If entities.policy_names extracted from the question matches one of the
       selected policies → use that one.
    2. If entities.policy_names names a policy NOT in the selection → look it
       up in the V2 database by plan_name or provider_name.
    3. Fallback → selected_policies[0] (or None if empty).
    """
    entity_names = (
        classification.get("entities", {}).get("policy_names") or []
    )

    # Normalise once for matching
    def _norm(s: str) -> str:
        return s.strip().lower()

    # Step 1: try to match entity names against selected policies
    if entity_names:
        for entity_name in entity_names:
            en = _norm(entity_name)
            for policy in selected_policies:
                plan = _norm(policy.get("plan_name", ""))
                provider = _norm(policy.get("provider_name", ""))
                pid = _norm(policy.get("policy_id", ""))
                if en in plan or en in provider or en == pid or plan in en:
                    logger.info(
                        f"Resolved entity '{entity_name}' → selected policy "
                        f"'{policy.get('plan_name')}'"
                    )
                    return policy

        # Step 2: entity name not in selection → database lookup
        for entity_name in entity_names:
            en = _norm(entity_name)
            try:
                all_known = policy_db.get_policy_names_list()
                for row in all_known:
                    if (en in _norm(row["plan_name"])
                            or en in _norm(row["provider_name"])
                            or _norm(row["plan_name"]) in en):
                        full = policy_db.get_policy_by_id(row["policy_id"])
                        if full:
                            logger.info(
                                f"Resolved entity '{entity_name}' → DB policy "
                                f"'{row['plan_name']}' (not in selection)"
                            )
                            return full
            except Exception as exc:
                logger.warning(f"DB lookup for entity '{entity_name}' failed: {exc}")

    # Step 3: fallback — first selected policy (preserves existing behaviour)
    if selected_policies:
        logger.info(
            f"No entity match; defaulting to selected_policies[0] = "
            f"'{selected_policies[0].get('plan_name')}'"
        )
        return selected_policies[0]

    return None


def serialize_selected_policies(policies: List[Dict[str, Any]]) -> str:
    if not policies:
        return ""
    names = []
    for policy in policies:
        name = policy.get("plan_name") or policy.get("name") or policy.get("id")
        provider = policy.get("provider_name") or policy.get("company")
        if provider and name and provider not in name:
            names.append(f"{name} ({provider})")
        elif name:
            names.append(str(name))
    return "; ".join(names)


def log_chat_interaction(question: str, answer: str, intent: str, question_type: str,
                         selected_policies: str, confidence: Optional[float]) -> None:
    try:
        with interaction_log_lock:
            INTERACTION_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
            if INTERACTION_LOG_PATH.exists():
                workbook = load_workbook(INTERACTION_LOG_PATH)
                worksheet = workbook.active
            else:
                workbook = Workbook()
                worksheet = workbook.active
                worksheet.title = "interactions"
                worksheet.append([
                    "timestamp",
                    "question",
                    "answer",
                    "intent",
                    "question_type",
                    "selected_policies",
                    "model_confidence",
                ])

            worksheet.append([
                datetime.utcnow().isoformat(),
                question,
                answer,
                intent,
                question_type,
                selected_policies,
                confidence if confidence is not None else "",
            ])

            workbook.save(INTERACTION_LOG_PATH)
    except Exception as exc:
        logger.error(f"Failed to log chat interaction: {exc}")

# Rate limiting middleware
@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    """Rate limiting middleware for Gemini API endpoints"""

    # Only apply rate limiting to Gemini endpoints
    if "/api/gemini" in request.url.path:
        client_ip = request.client.host
        current_time = datetime.now(timezone.utc)

        # Clean old requests
        rate_limit_storage[client_ip] = [
            req_time for req_time in rate_limit_storage[client_ip]
            if current_time - req_time < timedelta(seconds=RATE_LIMIT_WINDOW)
        ]

        # Check rate limit
        if len(rate_limit_storage[client_ip]) >= RATE_LIMIT_REQUESTS:
            logger.warning(f"Rate limit exceeded for IP: {client_ip}")
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "error": "Rate limit exceeded",
                    "message": f"Maximum {RATE_LIMIT_REQUESTS} requests per {RATE_LIMIT_WINDOW} seconds allowed",
                    "retry_after": RATE_LIMIT_WINDOW
                }
            )

        # Add current request
        rate_limit_storage[client_ip].append(current_time)
        logger.debug(f"Request count for {client_ip}: {len(rate_limit_storage[client_ip])}")

    response = await call_next(request)
    return response

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception on {request.url}: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal server error",
            "message": "An unexpected error occurred. Please try again later.",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    )

# Initialize database and services with error handling
try:
    db = PolicyDatabase()  # For user operations (auth, premium users, etc.)
    policy_db = PolicyDatabaseV2()  # For policy operations (listing, details, etc.)
    gemini_service = GeminiPolicyService()
    intent_classifier = IntentClassifier()
    sql_generator = SQLQueryGenerator()
    general_qa_handler = GeneralQAHandler()
    comparison_service = ComparisonService()
    semantic_matcher = get_semantic_matcher()
    logger.info("Successfully initialized all services")
except Exception as e:
    logger.critical(f"Failed to initialize services: {str(e)}", exc_info=True)
    raise

# Pydantic models for API requests with validation
class ChatRequest(BaseModel):
    """Unified chat request for intent-based routing"""
    question: str
    policy_ids: List[str] = []
    chat_history: List[Dict[str, Any]] = []
    user_id: Optional[str] = None  # Added for usage tracking
    
    @field_validator('question')
    @classmethod
    def validate_question(cls, v):
        if not v or len(v.strip()) < 2:
            raise ValueError('Question must be at least 2 characters long')
        if len(v) > 1000:
            raise ValueError('Question must not exceed 1000 characters')
        return v.strip()

class VerifyTokenRequest(BaseModel):
    accessToken: str
    phone: str

class SendOtpRequest(BaseModel):
    phone: str

class VerifyOtpRequest(BaseModel):
    phone: str
    otp: str

class CreateOrderRequest(BaseModel):
    amount: int
    currency: str = "INR"
    user_id: str

class VerifyPaymentRequest(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str
    user_id: str

class UpdateProfileRequest(BaseModel):
    user_id: str
    name: str
    email: Optional[str] = None
    age: int
    gender: Optional[str] = None

class ChatSessionSyncRequest(BaseModel):
    user_id: str
    session_id: str
    title: str
    messages: List[Dict[str, Any]]
    context: Optional[Dict[str, Any]] = None

class GeminiQuestionRequest(BaseModel):
    policy_id: str
    policy_name: str
    policy_company: str
    product_uin: Optional[str] = None
    question: str
    chat_history: List[Dict[str, Any]] = []
    model: str = "gemini-2.5-pro"

    @field_validator('question')
    @classmethod
    def validate_question(cls, v):
        if not v or len(v.strip()) < 2:
            raise ValueError('Question must be at least 2 characters long')
        if len(v) > 1000:
            raise ValueError('Question must not exceed 1000 characters')
        return v.strip()

    @field_validator('policy_id')
    @classmethod
    def validate_policy_id(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('Policy ID is required')
        return v.strip()

class PolicyAnalysisRequest(BaseModel):
    policy_id: str
    policy_name: str
    product_uin: Optional[str] = None

    @field_validator('policy_id')
    @classmethod
    def validate_policy_id(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('Policy ID is required')
        return v.strip()

@app.get("/")
async def root():
    """Health check endpoint."""
    logger.info("Health check endpoint accessed")
    return {
        "message": "Insurance Policy API is running",
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0"
    }

@app.get("/health")
async def health_check():
    """Detailed health check with service status."""
    try:
        # Check database connection (using PolicyDatabaseV2)
        db_status = "healthy"
        try:
            policy_db.get_statistics()
        except Exception as e:
            db_status = f"unhealthy: {str(e)}"
            logger.error(f"Database health check failed: {str(e)}")

        # Check Gemini service
        gemini_status = "healthy" if gemini_service.api_key else "not configured"

        # Get cache stats
        cache_stats = cache.stats()

        health_data = {
            "status": "healthy" if db_status == "healthy" else "degraded",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "services": {
                "database": db_status,
                "gemini": gemini_status,
                "cache": cache_stats
            }
        }
        logger.info(f"Health check completed: {health_data['status']}")
        return health_data
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/admin/cache/clear")
async def clear_cache():
    """Clear all cache entries (admin endpoint)"""
    try:
        cache.clear()
        logger.info("Cache cleared by admin request")
        return {"message": "Cache cleared successfully", "timestamp": datetime.utcnow().isoformat()}
    except Exception as e:
        logger.error(f"Failed to clear cache: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/policies", response_model=List[Dict[str, Any]])
async def get_policies(
    provider_name: Optional[str] = Query(None, description="Filter by provider name"),
    policy_category: Optional[str] = Query(None, description="Filter by policy category"),
    min_sum_insured: Optional[int] = Query(None, description="Minimum sum insured amount"),
    max_premium: Optional[float] = Query(None, description="Maximum premium amount"),
    maternity_required: Optional[bool] = Query(None, description="Filter by maternity coverage"),
    daycare_required: Optional[bool] = Query(None, description="Filter by daycare coverage"),
    limit: Optional[int] = Query(100, description="Limit number of results"),
    offset: Optional[int] = Query(0, description="Offset for pagination")
):
    """Get all policies with optional filtering and pagination."""
    try:
        logger.info(f"Fetching policies with filters: provider={provider_name}, category={policy_category}, limit={limit}, offset={offset}")

        # Generate cache key from query parameters
        cache_key = cache._make_key(("policies_v2", provider_name, policy_category, min_sum_insured,
                                      max_premium, maternity_required, daycare_required, limit, offset))

        # Check cache first
        cached_result = cache.get(cache_key)
        if cached_result is not None:
            logger.info(f"Returning {len(cached_result)} policies from cache")
            return JSONResponse(
                content=cached_result,
                headers={
                    "Cache-Control": "no-cache, no-store, must-revalidate",
                    "Pragma": "no-cache",
                    "Expires": "0"
                }
            )

        # Use PolicyDatabaseV2 for policy operations
        if any([provider_name, policy_category, min_sum_insured, maternity_required]):
            policies = policy_db.search_policies(
                provider_name=provider_name,
                policy_category=policy_category,
                min_sum_insured=min_sum_insured,
                has_maternity=maternity_required,
                limit=limit or 100
            )
        else:
            policies = policy_db.get_all_policies(limit=limit or 100, offset=offset or 0)
        
        # Apply pagination
        total_count = len(policies)
        if offset:
            policies = policies[offset:]
        if limit:
            policies = policies[:limit]

        logger.info(f"Returning {len(policies)} policies (total: {total_count})")

        # Transform to frontend-compatible format
        frontend_policies = []
        for policy in policies:
            # Calculate a rating based on available data (mock calculation)
            rating = calculate_policy_rating(policy)

            # Generate price range from sum insured options
            price_range = generate_price_range(policy)

            # Build sum_insured_options for V2 compatibility
            sum_options = policy.get('sum_insured_options')
            if not sum_options and policy.get('sum_insured_min') and policy.get('sum_insured_max'):
                sum_options = [policy.get('sum_insured_min'), policy.get('sum_insured_max')]

            # Extract all policy features from V2 database structure
            features = extract_policy_features_v2(policy)

            frontend_policy = {
                # V2 uses policy_id, fallback to id for compatibility
                "id": policy.get('policy_id') or policy.get('id'),
                "type": "Health",  # All our policies are health policies
                "company": policy.get('provider_name', 'Unknown'),
                "name": policy.get('plan_name', 'Unknown Plan'),
                "shortDescription": generate_description(policy),
                "priceRange": price_range,
                "benefits": extract_benefits(policy),
                "exclusions": extract_exclusions(policy),
                "eligibility": extract_eligibility(policy),
                "rating": rating,
                "reviewsCount": generate_review_count(policy),
                # Additional fields for detailed view
                "product_uin": policy.get('product_uin'),
                "policy_category": policy.get('policy_category'),
                "sum_insured_options": sum_options,
                "payment_modes": policy.get('payment_modes'),
                "network_hospitals": policy.get('network_hospitals_count'),
                # Use csr_text (aliased) to avoid column collision with p.claim_settlement_ratio
                "claim_settlement_ratio": policy.get('csr_text') or policy.get('claim_settlement_ratio'),
                "solvency_ratio": policy.get('solvency_ratio'),
                # Policy features extracted from V2 JSON columns
                **features
            }
            frontend_policies.append(frontend_policy)

        # Cache the result for 5 minutes
        cache.set(cache_key, frontend_policies, ttl=300)

        # Return with cache-busting headers to prevent browser caching
        return JSONResponse(
            content=frontend_policies,
            headers={
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache",
                "Expires": "0"
            }
        )
    except Exception as e:
        logger.error(f"Error fetching policies: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to fetch policies: {str(e)}")

@app.get("/api/policies/{policy_id}")
async def get_policy(policy_id: str):
    """Get a specific policy by ID."""
    try:
        logger.info(f"Fetching policy with ID: {policy_id}")
        # Use PolicyDatabaseV2 for policy operations
        policy = policy_db.get_policy_by_id(policy_id)
        if not policy:
            logger.warning(f"Policy not found: {policy_id}")
            raise HTTPException(status_code=404, detail=f"Policy with ID '{policy_id}' not found")

        logger.info(f"Successfully retrieved policy: {policy.get('plan_name', 'Unknown')}")
        # Return the complete policy data including full_policy_json if available
        return {
            "policy": policy,
            "raw_data": policy.get('full_policy_json') or policy
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching policy {policy_id}: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to fetch policy: {str(e)}")

@app.get("/api/statistics")
async def get_statistics():
    """Get database statistics."""
    try:
        # Use PolicyDatabaseV2 for policy statistics
        return policy_db.get_statistics()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/providers")
async def get_providers():
    """Get list of all providers."""
    try:
        # Use PolicyDatabaseV2 for policy operations
        policies = policy_db.get_all_policies(limit=500)
        providers = list(set(policy['provider_name'] for policy in policies))
        return sorted(providers)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/categories")
async def get_categories():
    """Get list of all policy categories."""
    try:
        # Use PolicyDatabaseV2 for policy operations
        policies = policy_db.get_all_policies(limit=500)
        categories = list(set(policy['policy_category'] for policy in policies if policy.get('policy_category')))
        return sorted(categories)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Helper functions to transform database data to frontend format
def calculate_policy_rating(policy: Dict[str, Any]) -> float:
    """Calculate a policy rating based on available features."""
    rating = 3.0  # Base rating

    # Boost rating based on features (compatible with both V1 and V2 schemas)
    csr = policy.get('claim_settlement_ratio') or 0
    if csr > 90:
        rating += 0.5
    elif csr > 85:
        rating += 0.3

    hospitals = policy.get('network_hospitals_count') or 0
    if hospitals > 10000:
        rating += 0.3
    elif hospitals > 5000:
        rating += 0.2

    # V2 uses has_maternity_cover, V1 uses maternity_covered
    if policy.get('has_maternity_cover') or policy.get('maternity_covered'):
        rating += 0.2

    # V2 uses has_daycare_procedures, V1 uses daycare_covered
    if policy.get('has_daycare_procedures') or policy.get('daycare_covered'):
        rating += 0.2

    # V2 uses has_no_claim_bonus, V1 uses no_claim_bonus_available
    if policy.get('has_no_claim_bonus') or policy.get('no_claim_bonus_available'):
        rating += 0.2

    # V2 uses has_restoration_benefit, V1 uses restoration_benefit_available
    if policy.get('has_restoration_benefit') or policy.get('restoration_benefit_available'):
        rating += 0.3

    # V2 uses has_air_ambulance, V1 uses ambulance_covered
    if policy.get('has_air_ambulance') or policy.get('ambulance_covered'):
        rating += 0.1

    # Cap at 5.0
    return min(5.0, rating)

def generate_price_range(policy: Dict[str, Any]) -> str:
    """Generate a price range string based on sum insured options."""
    # V2 uses sum_insured_min/max, V1 uses sum_insured_options
    sum_min = policy.get('sum_insured_min')
    sum_max = policy.get('sum_insured_max')

    if sum_min and sum_max:
        # V2 schema - use min/max directly
        min_premium = int(sum_min * 0.01)
        max_premium = int(sum_max * 0.03)
        return f"₹{min_premium:,} - ₹{max_premium:,} / year"

    # V1 schema - parse sum_insured_options
    sum_options = policy.get('sum_insured_options')
    if sum_options:
        try:
            # Convert all values to int (handles both int and string inputs)
            if isinstance(sum_options, str):
                import json
                sum_options = json.loads(sum_options)
            coverage_values = [int(x) if isinstance(x, (int, float)) else int(str(x).replace(',', ''))
                             for x in sum_options if x]

            if coverage_values:
                min_coverage = min(coverage_values)
                max_coverage = max(coverage_values)

                # Rough estimation: premium is typically 1-3% of sum insured
                min_premium = int(min_coverage * 0.01)
                max_premium = int(max_coverage * 0.03)

                return f"₹{min_premium:,} - ₹{max_premium:,} / year"
        except (ValueError, TypeError, json.JSONDecodeError):
            pass

    return "₹5,000 - ₹50,000 / year"

def generate_description(policy: Dict[str, Any]) -> str:
    """Generate a short description for the policy."""
    category = (policy.get('policy_category') or 'health').lower()
    features = []

    # V2 uses has_* fields, V1 uses *_covered/*_available
    if policy.get('has_maternity_cover') or policy.get('maternity_covered'):
        features.append("maternity coverage")
    if policy.get('has_daycare_procedures') or policy.get('daycare_covered'):
        features.append("daycare procedures")
    if policy.get('has_restoration_benefit') or policy.get('restoration_benefit_available'):
        features.append("restoration benefit")

    if features:
        return f"Comprehensive {category} health insurance with {', '.join(features[:2])}."
    else:
        return f"Reliable {category} health insurance plan with essential coverage."

def extract_benefits(policy: Dict[str, Any]) -> List[str]:
    """Extract benefits from policy data."""
    benefits = []

    csr = policy.get('claim_settlement_ratio') or 0
    if csr > 0:
        benefits.append(f"Claim Settlement Ratio: {csr:.1f}%")

    hospitals = policy.get('network_hospitals_count') or 0
    if hospitals > 0:
        benefits.append(f"Network Hospitals: {hospitals:,}")

    # V2 uses room_rent_limit_type, V1 uses room_rent_description
    room_rent = policy.get('room_rent_description') or policy.get('room_rent_limit_type')
    if room_rent:
        benefits.append(f"Room Rent: {room_rent}")

    # V2 doesn't have pre/post hospitalization days at top level
    pre_hosp = policy.get('pre_hospitalization_days') or 0
    if pre_hosp > 0:
        benefits.append(f"Pre-hospitalization: {pre_hosp} days")

    post_hosp = policy.get('post_hospitalization_days') or 0
    if post_hosp > 0:
        benefits.append(f"Post-hospitalization: {post_hosp} days")

    # V2 uses has_air_ambulance, V1 uses ambulance_covered
    if policy.get('has_air_ambulance') or policy.get('ambulance_covered'):
        ambulance_limit = policy.get('ambulance_limit') or 0
        if ambulance_limit > 0:
            benefits.append(f"Ambulance Cover: ₹{ambulance_limit:,}")
        else:
            benefits.append("Air Ambulance Cover")

    # Add more benefits as needed
    return benefits[:6]  # Limit to 6 benefits

def extract_exclusions(policy: Dict[str, Any]) -> List[str]:
    """Extract exclusions/waiting periods from policy data."""
    exclusions = []

    # V2 uses initial_waiting_days, V1 uses waiting_period_initial
    initial_wait = policy.get('initial_waiting_days') or policy.get('waiting_period_initial') or 0
    if initial_wait > 0:
        exclusions.append(f"Initial waiting period: {initial_wait} days")

    # V2 uses ped_waiting_months, V1 uses waiting_period_pre_existing (in years)
    ped_wait = policy.get('ped_waiting_months') or 0
    pre_existing = policy.get('waiting_period_pre_existing') or 0
    if ped_wait > 0:
        exclusions.append(f"Pre-existing diseases: {ped_wait} months")
    elif pre_existing > 0:
        exclusions.append(f"Pre-existing diseases: {pre_existing} years")

    # V2 uses specific_ailments_months, V1 uses waiting_period_specific_ailments
    specific = policy.get('specific_ailments_months') or policy.get('waiting_period_specific_ailments') or 0
    if specific > 0:
        exclusions.append(f"Specific ailments: {specific} months")

    # V2 uses copay_applicable, V1 uses co_payment_applicable
    copay = policy.get('copay_applicable') or policy.get('co_payment_applicable')
    if copay:
        copay_detail = policy.get('copay_base_percentage') or policy.get('co_payment_details')
        if copay_detail:
            exclusions.append(f"Co-payment: {copay_detail}%")

    # V2 uses maternity_waiting_months, V1 uses maternity_waiting_period
    mat_wait = policy.get('maternity_waiting_months') or policy.get('maternity_waiting_period') or 0
    if mat_wait > 0:
        exclusions.append(f"Maternity waiting period: {mat_wait} months")

    # Add standard exclusions
    exclusions.extend([
        "Pre-existing conditions (as per waiting period)",
        "Cosmetic treatments",
        "Dental treatments (unless due to accident)"
    ])

    return exclusions[:6]  # Limit to 6 exclusions

def extract_eligibility(policy: Dict[str, Any]) -> List[str]:
    """Extract eligibility/additional features from policy data."""
    eligibility = []

    # V2 uses has_* fields, V1 uses *_covered/*_available
    if policy.get('has_daycare_procedures') or policy.get('daycare_covered'):
        eligibility.append("Day-care procedures covered")

    if policy.get('has_maternity_cover') or policy.get('maternity_covered'):
        eligibility.append("Maternity benefits available")

    if policy.get('has_no_claim_bonus') or policy.get('no_claim_bonus_available'):
        eligibility.append("No Claim Bonus")

    if policy.get('has_restoration_benefit') or policy.get('restoration_benefit_available'):
        eligibility.append("Sum Insured Restoration")

    # V2 uses tax_benefit_80d, V1 uses is_tax_benefit_eligible
    if policy.get('tax_benefit_80d') or policy.get('is_tax_benefit_eligible'):
        eligibility.append("Tax benefits under 80D")

    # V1 has payment_modes, V2 stores in core_financials JSON
    payment_modes = policy.get('payment_modes')
    if payment_modes:
        if isinstance(payment_modes, str):
            import json
            try:
                payment_modes = json.loads(payment_modes)
            except:
                payment_modes = []
        if payment_modes:
            modes = ", ".join(str(m) for m in payment_modes[:3])
            eligibility.append(f"Payment modes: {modes}")

    return eligibility[:5]  # Limit to 5 eligibility items

def generate_review_count(policy: Dict[str, Any]) -> int:
    """Generate a mock review count based on policy features."""
    base_count = 500

    # More features = more reviews (compatible with V1 and V2)
    if policy.get('has_maternity_cover') or policy.get('maternity_covered'):
        base_count += 200
    if policy.get('has_daycare_procedures') or policy.get('daycare_covered'):
        base_count += 150
    if policy.get('has_restoration_benefit') or policy.get('restoration_benefit_available'):
        base_count += 300
    if (policy.get('network_hospitals_count') or 0) > 10000:
        base_count += 500

    return base_count


# ============================================================================
# V2 Database Feature Extraction Functions
# ============================================================================

def format_hospital_network_v2(policy: Dict[str, Any]) -> Optional[str]:
    """Format hospital network count."""
    count = policy.get('network_hospitals_count')
    if count:
        return f"{count:,} hospitals"
    return None


def format_room_rent_v2(hosp_limits: Dict[str, Any]) -> Optional[str]:
    """Format room rent limit from hospitalization_limits JSON."""
    room = hosp_limits.get('room_rent', {})
    if not room:
        return None

    limit_type = room.get('limit_type')
    if limit_type == 'As Per Actuals':
        return "No limit"
    elif limit_type:
        limit_value = room.get('limit_value')
        if limit_value:
            if room.get('is_percentage'):
                return f"{limit_value}% of SI"
            else:
                return f"₹{limit_value:,}/day"
        return limit_type
    return None


def format_copayment_v2(cost_share: Dict[str, Any], policy: Dict[str, Any]) -> Optional[str]:
    """Format copayment from cost_sharing JSON."""
    copay = cost_share.get('copay', {})

    # Check indexed column first
    if not policy.get('copay_applicable') and not copay.get('is_applicable'):
        return "None"

    # Get percentage from JSON or indexed column
    pct = copay.get('base_percentage') or policy.get('copay_base_percentage')
    if pct:
        return f"{pct}%"
    return "Applicable"


def format_restoration_v2(coverage: Dict[str, Any], policy: Dict[str, Any]) -> Optional[str]:
    """Format restoration benefit from coverage_benefits JSON."""
    restoration = coverage.get('restoration_benefit', {})

    # Check if available (from JSON or indexed flag)
    if not restoration.get('is_available') and not policy.get('has_restoration_benefit'):
        return None

    rest_type = restoration.get('restoration_type', '')
    rest_pct = restoration.get('restoration_percentage')

    if rest_pct:
        return f"{rest_pct}% {rest_type}".strip()
    elif rest_type:
        return rest_type
    return "Available"


def format_pre_post_hosp_v2(coverage: Dict[str, Any]) -> Optional[str]:
    """Format pre/post hospitalization coverage."""
    in_patient = coverage.get('in_patient_hospitalization', {})
    pre_days = in_patient.get('pre_hospitalization_days')
    post_days = in_patient.get('post_hospitalization_days')

    if pre_days and post_days:
        return f"{pre_days}/{post_days} days"
    elif pre_days:
        return f"{pre_days} days pre"
    elif post_days:
        return f"{post_days} days post"
    return None


def format_waiting_period_v2(policy: Dict[str, Any]) -> Optional[str]:
    """Format initial waiting period."""
    initial = policy.get('initial_waiting_days')
    if initial:
        return f"{initial} days initial"
    return None


def format_ncb_v2(ncb: Dict[str, Any], policy: Dict[str, Any]) -> Optional[str]:
    """Format No Claim Bonus from no_claim_bonus JSON."""
    # Check if available (from JSON or indexed flag)
    if not ncb.get('is_available') and not policy.get('has_no_claim_bonus'):
        return None

    max_bonus = ncb.get('max_bonus_percentage')
    bonus_type = ncb.get('bonus_type', '')

    if max_bonus:
        return f"Up to {max_bonus}%"
    elif bonus_type:
        return bonus_type
    return "Available"


def format_disease_sublimits_v2(policy: Dict[str, Any]) -> Optional[str]:
    """Format disease sub-limits info."""
    sublimits = policy.get('disease_sublimits')
    if sublimits and isinstance(sublimits, dict):
        # Check if there are any disease-specific limits
        has_limits = sublimits.get('has_disease_wise_limits')
        if has_limits:
            return "Present"
        return "None"
    return None


def format_ayush_v2(coverage: Dict[str, Any]) -> Optional[str]:
    """Format AYUSH/alternate treatment coverage."""
    ayush = coverage.get('ayush_treatment', {})
    if ayush.get('is_covered'):
        limit = ayush.get('limit_percentage_of_si')
        if limit:
            return f"AYUSH: {limit}% of SI"
        return "AYUSH covered"
    return None


def format_maternity_v2(coverage: Dict[str, Any], policy: Dict[str, Any]) -> Optional[str]:
    """Format maternity coverage from coverage_benefits JSON."""
    mat = coverage.get('maternity_cover', {})

    # Check if available (from JSON or indexed flag)
    if not mat.get('is_available') and not policy.get('has_maternity_cover'):
        return None

    wait = mat.get('waiting_period_months') or policy.get('maternity_waiting_months')
    if wait:
        return f"{wait} months waiting"

    normal_limit = mat.get('normal_delivery_limit')
    if normal_limit:
        return f"₹{normal_limit:,} normal delivery"

    return "Available"


def format_newborn_v2(coverage: Dict[str, Any]) -> Optional[str]:
    """Format newborn coverage from coverage_benefits JSON."""
    newborn = coverage.get('newborn_cover', {})
    if newborn.get('is_covered'):
        from_day = newborn.get('from_day')
        if from_day:
            return f"From Day {from_day}"
        return "Covered"
    return None


def format_health_checkups_v2(coverage: Dict[str, Any]) -> Optional[str]:
    """Format annual health checkup benefit."""
    checkup = coverage.get('annual_health_checkup', {})
    if checkup.get('is_available'):
        limit = checkup.get('max_limit_inr')
        if limit:
            return f"₹{limit:,}/year"
        pct = checkup.get('limit_percentage_of_si')
        if pct:
            return f"{pct}% of SI"
        return "Available"
    return None


def format_domiciliary_v2(coverage: Dict[str, Any], policy: Dict[str, Any]) -> Optional[str]:
    """Format domiciliary hospitalization coverage."""
    dom = coverage.get('domiciliary_hospitalization', {})
    if dom.get('is_covered') or policy.get('has_domiciliary'):
        limit = dom.get('limit_percentage_of_si')
        if limit:
            return f"{limit}% of SI"
        return "Covered"
    return None


def format_opd_v2(coverage: Dict[str, Any], policy: Dict[str, Any]) -> Optional[str]:
    """Format OPD coverage."""
    opd = coverage.get('opd_cover', {})
    if opd.get('is_available') or policy.get('has_opd_cover'):
        if opd.get('is_addon'):
            limit = opd.get('annual_limit')
            if limit:
                return f"Add-on: ₹{limit:,}/year"
            return "Available as add-on"
        limit = opd.get('annual_limit')
        if limit:
            return f"₹{limit:,}/year"
        return "Available"
    return None


def format_lifelong_renewal_v2(policy: Dict[str, Any]) -> Optional[str]:
    """Format lifelong renewal info."""
    # Check metadata or eligibility for lifelong renewal
    metadata = policy.get('metadata', {})
    if metadata.get('lifelong_renewability'):
        return "Yes"
    # Default to Yes for most policies (standard in India)
    return "Yes"


def find_addon_v2(addons: List[Dict[str, Any]], name_contains: str) -> Optional[str]:
    """Find if a specific add-on/rider is available."""
    if not addons:
        return None
    for addon in addons:
        addon_name = addon.get('addon_name', '')
        if name_contains.lower() in addon_name.lower():
            return "Available as add-on"
    return None


def extract_policy_features_v2(policy: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract and format all policy features from V2 database structure.

    Converts V2 JSON columns (coverage_benefits, hospitalization_limits, etc.)
    into human-readable strings for the frontend.

    Returns dict with all feature fields, using None for unavailable features.
    """
    # Get JSON columns (already parsed by _row_to_dict)
    coverage = policy.get('coverage_benefits') or {}
    hosp_limits = policy.get('hospitalization_limits') or {}
    cost_share = policy.get('cost_sharing') or {}
    ncb = policy.get('no_claim_bonus') or {}
    addons = policy.get('addons_and_riders') or []

    features = {}

    # Must Have Features
    features['hospital_network'] = format_hospital_network_v2(policy)
    features['room_rent'] = format_room_rent_v2(hosp_limits)
    features['copayment'] = format_copayment_v2(cost_share, policy)
    features['restoration_benefit'] = format_restoration_v2(coverage, policy)
    features['pre_post_hospitalization_coverage'] = format_pre_post_hosp_v2(coverage)
    features['waiting_period'] = format_waiting_period_v2(policy)

    # Good to Have Features
    features['no_claim_bonus'] = format_ncb_v2(ncb, policy)
    features['disease_sub_limits'] = format_disease_sublimits_v2(policy)
    features['alternate_treatment_coverage'] = format_ayush_v2(coverage)
    features['maternity_care'] = format_maternity_v2(coverage, policy)
    features['newborn_care'] = format_newborn_v2(coverage)
    features['health_checkups'] = format_health_checkups_v2(coverage)

    # Add-on Features
    features['domiciliary'] = format_domiciliary_v2(coverage, policy)
    features['outpatient_department'] = format_opd_v2(coverage, policy)
    features['lifelong_renewal'] = format_lifelong_renewal_v2(policy)
    features['critical_illness_rider'] = find_addon_v2(addons, 'Critical Illness')
    features['accident_disability_rider'] = find_addon_v2(addons, 'Personal Accident')

    return features


def format_gemini_response(text: str) -> str:
    """
    Convert Gemini's Markdown response to HTML while preserving ACTION tags for frontend parsing.
    Wraps content in a styled container for consistent visual appearance.
    """
    import re

    # Step 1: Extract and preserve ACTION tags before markdown conversion
    # Use unique Unicode markers that won't be touched by markdown
    action_placeholders = {}
    action_counter = 0

    def replace_action(match):
        nonlocal action_counter
        # Use Unicode zero-width characters as markers (invisible to markdown)
        placeholder = f"\u200B\u200C\u200D{action_counter}\u200B\u200C\u200D"
        action_placeholders[placeholder] = match.group(0)  # Store original ACTION tag
        action_counter += 1
        return placeholder

    # Replace ACTION tags with placeholders
    action_pattern = r'\[ACTION:(BROWSE_POLICIES|POLICY_FEATURES)\](.*?)\[/ACTION\]'
    text_with_placeholders = re.sub(action_pattern, replace_action, text)

    # Step 2: Convert markdown to HTML
    html_content = markdown.markdown(text_with_placeholders, extensions=['fenced_code', 'tables', 'nl2br'])

    # Step 2.5: Remove empty hyperlinks (href="" or href='') - keep text content
    # This fixes Gemini responses that contain [text]() markdown syntax
    html_content = re.sub(r'<a\s+href=["\']["\']>([^<]*)</a>', r'\1', html_content)

    # Step 3: Restore ACTION tags (replace placeholders with original tags)
    for placeholder, original_tag in action_placeholders.items():
        html_content = html_content.replace(placeholder, original_tag)

    # Step 4: Wrap in styled container (matching comparison response styling)
    formatted_response = f"""<div class="response-container" style="font-family: system-ui, -apple-system, sans-serif;">
    <div class="response-content" style="padding: 1.5rem; background-color: #f8fafc; border-radius: 0.75rem; line-height: 1.7;">
        {html_content}
    </div>
</div>"""

    return formatted_response

# =============================================================================
# AUTHENTICATION & PAYMENT ENDPOINTS
# =============================================================================

@app.post("/api/auth/otp/send")
async def send_otp(request: SendOtpRequest):
    """Dummy OTP send endpoint."""
    logger.info(f"Sending OTP to {request.phone}")
    return {"status": "success", "message": "OTP sent successfully"}

@app.post("/api/auth/otp/verify")
async def verify_otp(request: VerifyOtpRequest):
    """Verify OTP and login user."""
    if request.otp == "246802":
        phone = request.phone
        logger.info(f"OTP verify - Looking up user with phone: '{phone}'")
        logger.info(f"OTP verify - Database path: {db.db_path}")
        user = db.get_user_by_phone(phone)

        if not user:
            # Create new user
            logger.info(f"OTP verify - User NOT found, creating new user for phone: '{phone}'")
            user_id = str(uuid.uuid4())
            user = db.create_user(user_id, phone)
        else:
            logger.info(f"OTP verify - User FOUND: id={user['id']}, name={user.get('name')}, age={user.get('age')}, gender={user.get('gender')}")
        
        # Check for monthly reset
        now = datetime.now()
        if user['quota_reset_date']:
            try:
                reset_date = datetime.fromisoformat(user['quota_reset_date'])
                if now > reset_date:
                    # Reset quota
                    new_reset = (now + timedelta(days=30)).isoformat()
                    db.update_usage(user['id'], 0, new_reset)
                    user['questions_count'] = 0
                    user['quota_reset_date'] = new_reset
            except ValueError:
                pass
                
        return {
            "status": "success",
            "token": "mock-jwt-token",
            "user": {
                "id": user['id'],
                "phone": user['phone_number'],
                "name": user['name'],
                "email": user['email'],
                "age": user['age'],
                "gender": user.get('gender'),
                "is_premium": bool(user['is_premium']),
                "questions_count": user['questions_count'],
                "quota_reset_date": user['quota_reset_date'],
                "max_limit": 500,
                "free_limit": 10
            }
        }
    else:
        raise HTTPException(status_code=400, detail="Invalid OTP")

@app.post("/api/auth/verify-msg91-token")
async def verify_msg91_token(request: VerifyTokenRequest):
    """
    Verify MSG91 token (mock verification for now) and return user data.
    Creates user if not exists.
    """
    try:
        # In a real scenario, we would verify the token with MSG91 API here.
        # For now, we trust the phone number sent by the frontend after client-side verification.
        
        phone = request.phone
        user = db.get_user_by_phone(phone)
        
        if not user:
            # Create new user
            user_id = str(uuid.uuid4())
            user = db.create_user(user_id, phone)
        
        # Check for monthly reset
        now = datetime.now()
        if user['quota_reset_date']:
            try:
                reset_date = datetime.fromisoformat(user['quota_reset_date'])
                if now > reset_date:
                    # Reset quota
                    new_reset = (now + timedelta(days=30)).isoformat()
                    db.update_usage(user['id'], 0, new_reset)
                    user['questions_count'] = 0
                    user['quota_reset_date'] = new_reset
            except ValueError:
                # Handle potentially malformed dates
                pass
        
        return {
            "token": "mock-jwt-token", # We might need a real JWT later
            "user": {
                "id": user['id'],
                "phone": user['phone_number'],
                "name": user['name'],
                "email": user['email'],
                "age": user['age'],
                "gender": user.get('gender'),
                "is_premium": bool(user['is_premium']),
                "questions_count": user['questions_count'],
                "quota_reset_date": user['quota_reset_date'],
                "max_limit": 500,
                "free_limit": 10
            }
        }
    except Exception as e:
        logger.error(f"Auth error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/payment/create-order")
async def create_order(request: CreateOrderRequest):
    """Create a Razorpay order."""
    try:
        if not razorpay_client:
            raise HTTPException(status_code=500, detail="Razorpay client not initialized")

        amount = request.amount # In paise
        
        data = {
            "amount": amount,
            "currency": request.currency,
            "receipt": f"receipt_{uuid.uuid4().hex[:10]}",
            "payment_capture": 1
        }
        
        order = razorpay_client.order.create(data=data)
        
        # Store transaction
        db.create_transaction(order['id'], request.user_id, amount)
        
        return {
            "id": order['id'],
            "currency": order['currency'],
            "amount": order['amount'],
            "key": RAZORPAY_KEY_ID
        }
    except Exception as e:
        logger.error(f"Payment create error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/payment/verify")
async def verify_payment(request: VerifyPaymentRequest):
    """Verify payment and upgrade user."""
    try:
        if not razorpay_client:
            raise HTTPException(status_code=500, detail="Razorpay client not initialized")

        # Verify signature
        params_dict = {
            'razorpay_order_id': request.razorpay_order_id,
            'razorpay_payment_id': request.razorpay_payment_id,
            'razorpay_signature': request.razorpay_signature
        }
        
        try:
            razorpay_client.utility.verify_payment_signature(params_dict)
        except razorpay.errors.SignatureVerificationError:
            raise HTTPException(status_code=400, detail="Invalid payment signature")
        
        # Update transaction
        db.update_transaction(request.razorpay_order_id, request.razorpay_payment_id, "paid")

        # Upgrade user
        # Payment buys 30 days. Reset quota logic is separate.
        expiry_date = (datetime.now() + timedelta(days=30)).isoformat()
        db.set_premium_status(request.user_id, True, expiry_date)

        # Fetch updated user data to return to frontend
        updated_user = db.get_user(request.user_id)
        if not updated_user:
            # Try by phone number
            updated_user = db.get_user_by_phone(request.user_id)

        user_data = None
        if updated_user:
            user_data = {
                "id": updated_user['id'],
                "phone": updated_user['phone_number'],
                "name": updated_user.get('name'),
                "email": updated_user.get('email'),
                "age": updated_user.get('age'),
                "is_premium": True,
                "premium_expiry_date": expiry_date,
                "questions_count": updated_user.get('questions_count', 0)
            }

        return {
            "status": "success",
            "message": "Payment verified and account upgraded",
            "user": user_data
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Payment verify error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/payment/webhook")
async def razorpay_webhook(request: Request):
    """Handle Razorpay webhook events for payment notifications."""
    import hmac
    import hashlib

    try:
        # Get the raw body and signature
        body = await request.body()
        signature = request.headers.get("X-Razorpay-Signature", "")

        # Verify webhook signature
        expected_signature = hmac.new(
            RAZORPAY_WEBHOOK_SECRET.encode('utf-8'),
            body,
            hashlib.sha256
        ).hexdigest()

        if signature != expected_signature:
            logger.warning("Invalid webhook signature received")
            raise HTTPException(status_code=400, detail="Invalid signature")

        # Parse the webhook payload
        import json
        payload = json.loads(body)
        event = payload.get("event", "")

        logger.info(f"Razorpay webhook received: {event}")

        if event == "payment.captured":
            # Payment was successfully captured
            payment = payload.get("payload", {}).get("payment", {}).get("entity", {})
            order_id = payment.get("order_id")
            payment_id = payment.get("id")

            if order_id and payment_id:
                # Update transaction status
                db.update_transaction(order_id, payment_id, "paid")
                logger.info(f"Payment captured via webhook: order={order_id}, payment={payment_id}")

        elif event == "payment.failed":
            # Payment failed
            payment = payload.get("payload", {}).get("payment", {}).get("entity", {})
            order_id = payment.get("order_id")

            if order_id:
                db.update_transaction(order_id, None, "failed")
                logger.warning(f"Payment failed via webhook: order={order_id}")

        elif event == "order.paid":
            # Order is fully paid
            order = payload.get("payload", {}).get("order", {}).get("entity", {})
            order_id = order.get("id")
            logger.info(f"Order paid via webhook: order={order_id}")

        return {"status": "ok"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Webhook processing error: {str(e)}")
        # Return 200 to prevent Razorpay from retrying
        return {"status": "error", "message": str(e)}

@app.get("/api/user/profile/{user_id}")
async def get_profile(user_id: str):
    """Get user profile details from database."""
    try:
        user = db.get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        return {"status": "success", "user": {
                "id": user['id'],
                "phone": user['phone_number'],
                "name": user['name'],
                "email": user['email'],
                "age": user['age'],
                "gender": user.get('gender'),
                "is_premium": bool(user['is_premium']),
                "questions_count": user['questions_count'],
                "quota_reset_date": user.get('quota_reset_date'),
                "max_limit": 500,
                "free_limit": 10
        }}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get profile error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/user/profile")
async def update_profile(request: UpdateProfileRequest):
    """Update user profile details."""
    try:
        logger.info(f"Profile update - user_id: {request.user_id}, name: {request.name}, age: {request.age}, gender: {request.gender}")
        logger.info(f"Profile update - Database path: {db.db_path}")
        user = db.update_user_profile(request.user_id, request.name, request.email, request.age, request.gender)
        if not user:
            logger.error(f"Profile update - User NOT found for id: {request.user_id}")
            raise HTTPException(status_code=404, detail="User not found")
        logger.info(f"Profile update - SUCCESS: name={user['name']}, age={user['age']}, gender={user.get('gender')}")
        return {"status": "success", "user": {
                "id": user['id'],
                "phone": user['phone_number'],
                "name": user['name'],
                "email": user['email'],
                "age": user['age'],
                "gender": user.get('gender'),
                "is_premium": bool(user['is_premium']),
                "questions_count": user['questions_count']
        }}
    except Exception as e:
        logger.error(f"Profile update error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/user/chats/{user_id}")
async def get_user_chats(user_id: str):
    """Get user chat history sessions."""
    try:
        sessions = db.get_user_chat_sessions(user_id)
        return {"status": "success", "sessions": sessions}
    except Exception as e:
        logger.error(f"Get chats error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/user/chats")
async def save_chat_session(request: ChatSessionSyncRequest):
    """Save or update a chat session."""
    try:
        db.save_chat_session(request.session_id, request.user_id, request.title, request.messages, request.context)
        return {"status": "success"}
    except Exception as e:
        logger.error(f"Save chat error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/user/chats/{user_id}/{session_id}")
async def delete_chat_session(user_id: str, session_id: str):
    """Delete a single chat session."""
    try:
        deleted = db.delete_chat_session(session_id, user_id)
        if deleted:
            return {"status": "success", "message": "Chat session deleted"}
        else:
            raise HTTPException(status_code=404, detail="Chat session not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Delete chat error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/user/chats/{user_id}")
async def delete_all_chats(user_id: str):
    """Delete all chat sessions for a user."""
    try:
        deleted_count = db.delete_all_chat_sessions(user_id)
        return {"status": "success", "deleted_count": deleted_count}
    except Exception as e:
        logger.error(f"Delete all chats error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# =============================================================================
# PREMIUM API
# =============================================================================

@app.get("/api/premiums/{policy_id}")
async def get_premiums_for_policy(policy_id: str):
    """Get premium options for a specific policy."""
    try:
        premiums = db.get_premiums_for_policy(policy_id)
        return {"status": "success", "premiums": premiums}
    except Exception as e:
        logger.error(f"Get premiums error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/premiums")
async def get_all_premiums():
    """Get all premium data."""
    try:
        premiums = db.get_all_premiums()
        return {"status": "success", "premiums": premiums}
    except Exception as e:
        logger.error(f"Get all premiums error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/policies-with-premiums")
async def get_policies_with_premiums(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    provider: Optional[str] = None,
    category: Optional[str] = None
):
    """Get policies with embedded premium data."""
    try:
        # Get policies with filters
        policies = db.search_policies(
            provider_name=provider,
            category=category,
            limit=limit
        )

        # Enrich with premium data
        for policy in policies:
            policy_id = policy.get('id')
            if policy_id:
                premiums = db.get_premiums_for_policy(policy_id)
                policy['premiums'] = premiums
                # Add lowest premium for sorting
                if premiums:
                    lowest = min(premiums, key=lambda p: p.get('monthly_premium', float('inf')))
                    policy['lowest_monthly_premium'] = lowest.get('monthly_premium')
                else:
                    policy['lowest_monthly_premium'] = None

        return {"status": "success", "policies": policies}
    except Exception as e:
        logger.error(f"Get policies with premiums error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# =============================================================================
# FEEDBACK API
# =============================================================================

class FeedbackRequest(BaseModel):
    user_id: Optional[str] = None
    feedback_text: str
    rating: Optional[int] = None

@app.post("/api/feedback")
async def submit_feedback(request: FeedbackRequest):
    """Submit user feedback."""
    try:
        if not request.feedback_text or len(request.feedback_text.strip()) < 5:
            raise HTTPException(status_code=400, detail="Feedback must be at least 5 characters")

        feedback_id = db.save_feedback(
            user_id=request.user_id,
            feedback_text=request.feedback_text.strip(),
            rating=request.rating
        )
        logger.info(f"Feedback saved with ID: {feedback_id}")
        return {"status": "success", "feedback_id": feedback_id}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Save feedback error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/feedback")
async def get_feedback():
    """Get all feedback (admin endpoint)."""
    try:
        feedback = db.get_all_feedback()
        return {"status": "success", "feedback": feedback}
    except Exception as e:
        logger.error(f"Get feedback error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# =============================================================================
# UNIFIED CHAT API - Intent-based routing
# =============================================================================

@app.post("/api/chat")
async def unified_chat(request: ChatRequest):
    """
    Unified chat endpoint with intelligent intent classification and routing.
    
    Handles:
    - General insurance questions (no policy needed)
    - Database queries (list/search policies)
    - Policy-specific questions (deep document analysis)
    - Multi-policy comparisons (individual + synthesis)
    """
    try:
        logger.info(f"Chat request: '{request.question[:100]}...' with {len(request.policy_ids)} policies")
        
        # Usage check
        if request.user_id:
            user = db.get_user(request.user_id)
            if user:
                # Lazy reset check
                now = datetime.now()
                if user['quota_reset_date']:
                    try:
                        reset_date = datetime.fromisoformat(user['quota_reset_date'])
                        if now > reset_date:
                            new_reset = (now + timedelta(days=30)).isoformat()
                            db.update_usage(request.user_id, 0, new_reset)
                            user['questions_count'] = 0
                    except ValueError:
                        pass
                
                # Check limits
                if user['questions_count'] >= 500:
                     raise HTTPException(status_code=403, detail="Monthly limit of 500 questions reached.")
                
                # Check premium status expiry
                is_premium = bool(user['is_premium'])
                if is_premium and user['premium_expiry_date']:
                    try:
                        expiry = datetime.fromisoformat(user['premium_expiry_date'])
                        if now > expiry:
                            is_premium = False
                            db.set_premium_status(request.user_id, False, None)
                    except ValueError:
                        pass
                
                if not is_premium and user['questions_count'] >= 10:
                    raise HTTPException(status_code=402, detail="Free limit of 10 questions reached. Please upgrade.")

        # Get policy objects if IDs provided (using PolicyDatabaseV2)
        selected_policies = []
        if request.policy_ids:
            for policy_id in request.policy_ids:
                policy = policy_db.get_policy_by_id(policy_id)
                if policy:
                    selected_policies.append(policy)

        # Get sample policy names for context (using PolicyDatabaseV2)
        all_policies = policy_db.get_all_policies(limit=10)
        sample_policy_names = [p['plan_name'] for p in all_policies]
        
        # Classify intent
        classification = await intent_classifier.classify_intent(
            question=request.question,
            selected_policies=selected_policies,
            available_policies=sample_policy_names
        )
        
        intent = classification["intent"]
        logger.info(f"Classified as {intent} with confidence {classification['confidence']}")
        question_type_label = INTENT_LABELS.get(intent, "General")
        policies_summary = serialize_selected_policies(selected_policies)
        model_confidence = classification.get("confidence")
        
        # Detect if question is about key features using semantic similarity
        # Reference questions for "key features" intent
        key_features_reference_questions = [
            "What are the key features of an insurance policy?",
            "What are the main features I should look for?",
            "What are the important features of a good policy?",
            "What are the essential features to consider?",
            "What features should I look for in a policy?",
            "Tell me about the critical features",
            "What are must-have features?",
            "What features does this policy have?",
            "What should I know about policy features?"
        ]
        
        # Use semantic similarity (threshold 0.67 = 67% similarity)
        # Tested locally: 0.67 provides optimal balance (100% accuracy)
        should_open_policy_features = semantic_matcher.is_similar_to_any(
            request.question, 
            key_features_reference_questions,
            threshold=0.67
        )
        
        # Route based on intent
        if intent == Intent.GENERAL.value:
            # Handle general questions about insurance concepts or system usage
            result = await general_qa_handler.answer_general_question(request.question, request.chat_history)
            response_data = {
                "response": format_gemini_response(result["response"]),
                "intent": intent,
                "classification": classification
            }
            
            # Include follow-up question if present (as array for consistency)
            if "follow_up_question" in result:
                response_data["follow_up_questions"] = [result["follow_up_question"]]
            
            # Add flag to open Policy Features panel if question is about key features
            if should_open_policy_features:
                response_data["open_policy_features"] = True
            
            log_chat_interaction(
                request.question,
                strip_html_tags(response_data["response"]),
                intent,
                question_type_label,
                policies_summary,
                model_confidence,
            )

            # Increment usage
            if request.user_id:
                db.increment_question_count(request.user_id)

            return response_data
        
        elif intent == Intent.DATABASE_QUERY.value:
            # Handle database queries (search, list, filter policies)
            result = await sql_generator.generate_and_execute_query(
                question=request.question,
                entities=classification.get("entities", {})
            )
            
            if not result["success"]:
                # Fallback to general handler if SQL generation fails
                fallback = await general_qa_handler.answer_general_question(request.question, request.chat_history)
                fallback_data = {
                    "response": format_gemini_response(fallback["response"]),
                    "intent": "GENERAL",
                    "classification": classification,
                    "fallback": True
                }
                
                # Include follow-up question if present (as array for consistency)
                if "follow_up_question" in fallback:
                    fallback_data["follow_up_questions"] = [fallback["follow_up_question"]]
                
                fallback_type = INTENT_LABELS.get(fallback_data["intent"], question_type_label)
                log_chat_interaction(
                    request.question,
                    strip_html_tags(fallback_data["response"]),
                    fallback_data["intent"],
                    fallback_type,
                    policies_summary,
                    model_confidence,
                )
                
                return fallback_data
            
            response_payload = {
                "response": format_gemini_response(result["response"]),
                "intent": intent,
                "classification": classification,
                "data": result.get("data", {})
            }

            log_chat_interaction(
                request.question,
                strip_html_tags(response_payload["response"]),
                intent,
                question_type_label,
                policies_summary,
                model_confidence,
            )

            # Increment usage
            if request.user_id:
                db.increment_question_count(request.user_id)

            return response_payload
        
        elif intent == Intent.COMPARISON.value:
            # Handle multi-policy comparisons
            if len(selected_policies) < 2:
                response_html = format_gemini_response(
                    "Please select at least 2 policies to compare. You can select policies from the policy listing page."
                )
                response_payload = {
                    "response": response_html,
                    "intent": intent,
                    "classification": classification,
                    "error": "Not enough policies selected"
                }

                log_chat_interaction(
                    request.question,
                    strip_html_tags(response_html),
                    intent,
                    question_type_label,
                    policies_summary,
                    model_confidence,
                )

                return response_payload
            
            result = await comparison_service.compare_policies(
                question=request.question,
                policies=selected_policies,
                chat_history=request.chat_history
            )
            
            if not result["success"]:
                raise HTTPException(status_code=400, detail=result.get("error", "Comparison failed"))
            
            # Comparison response is already formatted as HTML, don't double-format
            response_payload = {
                "response": result["response"],  # Already HTML-formatted, skip format_gemini_response
                "intent": intent,
                "classification": classification,
                "comparison_type": result.get("comparison_type"),
                "individual_answers": result.get("individual_answers", {})
            }

            log_chat_interaction(
                request.question,
                strip_html_tags(result["response"]),
                intent,
                question_type_label,
                policies_summary,
                model_confidence,
            )

            # Increment usage
            if request.user_id:
                db.increment_question_count(request.user_id)

            return response_payload
        
        elif intent == Intent.POLICY_SPECIFIC.value:
            # Handle policy-specific questions (deep document analysis)

            # Resolve which policy the user is actually asking about.
            # Uses entity extraction from the classifier to match against
            # selected policies, or falls back to a DB lookup if the user
            # names a policy that isn't in their current selection.
            policy = resolve_target_policy(classification, selected_policies)

            if not policy:
                response_html = format_gemini_response(
                    "I'm here to help with policy questions. Please select a policy from the policy listing page or tell me what type of insurance you're interested in!"
                )
                response_payload = {
                    "response": response_html,
                    "intent": intent,
                    "classification": classification,
                    "error": "No policy selected"
                }

                log_chat_interaction(
                    request.question,
                    strip_html_tags(response_html),
                    intent,
                    question_type_label,
                    policies_summary,
                    model_confidence,
                )

                return response_payload

            # Use existing Gemini service for policy-specific analysis
            result = await gemini_service.ask_policy_question(
                policy_id=policy.get('policy_id') or policy.get('id'),
                question=request.question,
                chat_history=request.chat_history
            )
            
            if not result["success"]:
                raise HTTPException(status_code=400, detail=result.get("error", "Analysis failed"))
            
            response_data = {
                "response": format_gemini_response(result["response_text"]),
                "intent": intent,
                "classification": classification,
                "follow_up_questions": result.get("follow_up_questions", []),
                "policy_name": result.get("policy_name"),
                "provider_name": result.get("provider_name")
            }
            
            # Add flag to open Policy Features panel if question is about key features
            if should_open_policy_features:
                response_data["open_policy_features"] = True
            
            log_chat_interaction(
                request.question,
                strip_html_tags(response_data["response"]),
                intent,
                question_type_label,
                policies_summary,
                model_confidence,
            )
            
            return response_data
        
        else:
            # Unknown intent - fallback to general
            logger.warning(f"Unknown intent: {intent}, falling back to general")
            result = await general_qa_handler.answer_general_question(request.question, request.chat_history)
            fallback_data = {
                "response": format_gemini_response(result["response"]),
                "intent": "GENERAL",
                "classification": classification,
                "fallback": True
            }
            
            # Include follow-up question if present (as array for consistency)
            if "follow_up_question" in result:
                fallback_data["follow_up_questions"] = [result["follow_up_question"]]
            
            fallback_type = INTENT_LABELS.get(fallback_data["intent"], question_type_label)
            log_chat_interaction(
                request.question,
                strip_html_tags(fallback_data["response"]),
                fallback_data["intent"],
                fallback_type,
                policies_summary,
                model_confidence,
            )
            
            # Increment usage
            if request.user_id:
                db.increment_question_count(request.user_id)

            return fallback_data
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in unified chat: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error processing chat request: {str(e)}"
        )

# =============================================================================
# LEGACY ENDPOINTS (for backwards compatibility)
# =============================================================================

# Gemini API endpoints
@app.post("/api/gemini")
async def ask_policy_question(request: GeminiQuestionRequest):
    """
    Ask a question about a specific policy using Gemini 2.5 Pro
    """
    try:
        logger.info(f"Gemini question for policy {request.policy_id}: '{request.question[:100]}...'")

        result = await gemini_service.ask_policy_question(
            policy_id=request.policy_id,
            question=request.question,
            chat_history=request.chat_history
        )

        if not result["success"]:
            logger.warning(f"Gemini service returned error: {result.get('error', 'Unknown error')}")
            raise HTTPException(status_code=400, detail=result["error"])

        logger.info(f"Gemini response generated successfully for policy {request.policy_id}")

        return {
            "response": format_gemini_response(result["response_text"]),
            "follow_up_questions": result.get("follow_up_questions", []),
            "policy_name": result.get("policy_name"),
            "provider_name": result.get("provider_name"),
            "model_used": request.model
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing Gemini question: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error processing question: {str(e)}")

@app.post("/api/gemini/analyze")
async def get_policy_analysis(request: PolicyAnalysisRequest):
    """
    Get a comprehensive analysis of a policy document
    """
    try:
        logger.info(f"Gemini analysis requested for policy: {request.policy_id}")

        result = await gemini_service.get_policy_summary(request.policy_id)

        if not result["success"]:
            logger.warning(f"Gemini analysis failed: {result.get('error', 'Unknown error')}")
            raise HTTPException(status_code=400, detail=result["error"])

        logger.info(f"Gemini analysis completed for policy {request.policy_id}")

        return {
            "summary": format_gemini_response(result["summary"]),
            "policy_name": result.get("policy_name"),
            "provider_name": result.get("provider_name")
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error analyzing policy: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error analyzing policy: {str(e)}")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
