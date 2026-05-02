"""
V2 Policy API Endpoints
Provides REST API endpoints for the V2 schema with UI-ready transformations
"""

import os
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Query, HTTPException
from pydantic import BaseModel

from backend.database import PolicyDatabaseV2
from backend.transformers import PolicyTransformer, transform_policies_for_api

# Create router for V2 endpoints
router = APIRouter(prefix="/api/v2", tags=["policies-v2"])

# Database instance (initialized on startup)
db_v2: PolicyDatabaseV2 = None


def init_db_v2(db_path: str = None):
    """Initialize V2 database connection."""
    global db_v2
    if db_path is None:
        db_path = os.environ.get("DB_V2_PATH", "policies_v2.db")
    db_v2 = PolicyDatabaseV2(db_path)
    return db_v2


# Request/Response Models
class PolicySearchRequest(BaseModel):
    provider_name: Optional[str] = None
    policy_category: Optional[str] = None
    min_sum_insured: Optional[int] = None
    max_sum_insured: Optional[int] = None
    has_maternity: Optional[bool] = None
    has_opd: Optional[bool] = None
    min_csr: Optional[float] = None
    min_hospitals: Optional[int] = None
    limit: int = 50


class PolicyCompareRequest(BaseModel):
    policy_ids: List[str]


class TextSearchRequest(BaseModel):
    query: str
    limit: int = 20


# Endpoints
@router.get("/policies")
def get_all_policies(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    format: str = Query("ui", description="Response format: 'ui' or 'raw'")
) -> Dict[str, Any]:
    """
    Get all policies with pagination.

    Args:
        limit: Maximum number of policies to return
        offset: Number of policies to skip
        format: 'ui' for transformed UI format, 'raw' for database format
    """
    if db_v2 is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    policies = db_v2.get_all_policies(limit=limit, offset=offset)

    if format == "ui":
        policies = transform_policies_for_api(policies)

    return {
        "count": len(policies),
        "offset": offset,
        "limit": limit,
        "policies": policies
    }


@router.get("/policies/{policy_id}")
def get_policy_by_id(
    policy_id: str,
    format: str = Query("ui", description="Response format: 'ui' or 'raw'")
) -> Dict[str, Any]:
    """
    Get a single policy by ID.

    Args:
        policy_id: The unique policy identifier
        format: 'ui' for transformed UI format, 'raw' for database format
    """
    if db_v2 is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    policy = db_v2.get_policy_by_id(policy_id)

    if policy is None:
        raise HTTPException(status_code=404, detail=f"Policy not found: {policy_id}")

    if format == "ui":
        policy = PolicyTransformer.transform_policy_for_ui(policy, include_raw=True)

    return {"policy": policy}


@router.post("/policies/search")
def search_policies(req: PolicySearchRequest) -> Dict[str, Any]:
    """
    Search policies with filters.
    Returns UI-transformed policies.
    """
    if db_v2 is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    policies = db_v2.search_policies(
        provider_name=req.provider_name,
        policy_category=req.policy_category,
        min_sum_insured=req.min_sum_insured,
        max_sum_insured=req.max_sum_insured,
        has_maternity=req.has_maternity,
        has_opd=req.has_opd,
        min_csr=req.min_csr,
        min_hospitals=req.min_hospitals,
        limit=req.limit
    )

    ui_policies = transform_policies_for_api(policies)

    return {
        "count": len(ui_policies),
        "filters": req.model_dump(exclude_none=True),
        "policies": ui_policies
    }


@router.post("/policies/search/text")
def search_policies_by_text(req: TextSearchRequest) -> Dict[str, Any]:
    """
    Full-text search on policy names and providers.
    """
    if db_v2 is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    policies = db_v2.search_by_text(req.query, limit=req.limit)
    ui_policies = transform_policies_for_api(policies)

    return {
        "query": req.query,
        "count": len(ui_policies),
        "policies": ui_policies
    }


@router.post("/policies/compare")
def compare_policies(req: PolicyCompareRequest) -> Dict[str, Any]:
    """
    Compare multiple policies side-by-side.
    Returns UI-transformed policies with full feature arrays.
    """
    if db_v2 is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    if len(req.policy_ids) < 2:
        raise HTTPException(status_code=400, detail="At least 2 policies required for comparison")

    if len(req.policy_ids) > 5:
        raise HTTPException(status_code=400, detail="Maximum 5 policies can be compared at once")

    policies = db_v2.compare_policies(req.policy_ids)

    if len(policies) != len(req.policy_ids):
        found_ids = {p['policy_id'] for p in policies}
        missing = set(req.policy_ids) - found_ids
        raise HTTPException(status_code=404, detail=f"Policies not found: {list(missing)}")

    ui_policies = transform_policies_for_api(policies)

    return {
        "count": len(ui_policies),
        "policies": ui_policies
    }


@router.get("/policies/provider/{provider_name}")
def get_policies_by_provider(
    provider_name: str,
    format: str = Query("ui")
) -> Dict[str, Any]:
    """
    Get all policies from a specific provider.
    """
    if db_v2 is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    policies = db_v2.get_policies_by_provider(provider_name)

    if format == "ui":
        policies = transform_policies_for_api(policies)

    return {
        "provider": provider_name,
        "count": len(policies),
        "policies": policies
    }


@router.get("/policies/top/csr")
def get_top_policies_by_csr(
    limit: int = Query(10, ge=1, le=50)
) -> Dict[str, Any]:
    """
    Get top policies by claim settlement ratio.
    """
    if db_v2 is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    policies = db_v2.get_top_policies_by_csr(limit=limit)
    ui_policies = transform_policies_for_api(policies)

    return {
        "count": len(ui_policies),
        "policies": ui_policies
    }


@router.get("/policies/maternity")
def get_maternity_policies(
    max_waiting_months: int = Query(48, ge=0, le=72)
) -> Dict[str, Any]:
    """
    Get policies with maternity coverage.
    """
    if db_v2 is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    policies = db_v2.get_policies_with_maternity(max_waiting_months=max_waiting_months)
    ui_policies = transform_policies_for_api(policies)

    return {
        "count": len(ui_policies),
        "max_waiting_months": max_waiting_months,
        "policies": ui_policies
    }


@router.get("/statistics")
def get_statistics() -> Dict[str, Any]:
    """
    Get database statistics.
    """
    if db_v2 is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    stats = db_v2.get_statistics()

    return {"statistics": stats}


@router.get("/schema")
def get_schema_description() -> Dict[str, Any]:
    """
    Get the database schema description (useful for LLM context).
    """
    if db_v2 is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    return {"schema": db_v2.get_schema_description()}


# Feature extraction endpoint for specific features
@router.get("/policies/{policy_id}/features")
def get_policy_features(policy_id: str) -> Dict[str, Any]:
    """
    Get transformed UI features for a specific policy.
    """
    if db_v2 is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    policy = db_v2.get_policy_by_id(policy_id)

    if policy is None:
        raise HTTPException(status_code=404, detail=f"Policy not found: {policy_id}")

    features = PolicyTransformer.transform_to_ui_features(policy)

    return {
        "policy_id": policy_id,
        "plan_name": policy.get('plan_name'),
        "provider_name": policy.get('provider_name'),
        "features": features
    }
