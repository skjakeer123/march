"""
Mapping utilities to convert PyMuPDF + LLM outputs into the Health Insurance Policy Schema.
"""
from __future__ import annotations

import os
from datetime import datetime
from typing import Any, Dict, List

from jsonschema import validate, Draft7Validator


def _load_schema() -> Dict[str, Any]:
    import json
    here = os.path.dirname(__file__)
    schema_path = os.path.join(here, "health_schema.json")
    with open(schema_path, "r", encoding="utf-8") as f:
        return json.load(f)


HEALTH_SCHEMA = _load_schema()
HEALTH_VALIDATOR = Draft7Validator(HEALTH_SCHEMA)


def _prune_nones(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _prune_nones(v) for k, v in obj.items() if v is not None}
    if isinstance(obj, list):
        return [_prune_nones(v) for v in obj if v is not None]
    return obj


def to_health_schema(seed: Dict[str, Any], llm_filled: Dict[str, Any] | None, source_path: str, chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
    data: Dict[str, Any] = {}

    # Provider information
    provider_name = None
    if llm_filled and llm_filled.get("insurer_name"):
        provider_name = llm_filled.get("insurer_name")
    elif seed.get("insurer_name"):
        provider_name = seed.get("insurer_name")
    provider_info = {
        "provider_id": (provider_name or "").lower().replace(" ", "_")[:64] or "unknown_insurer",
        "provider_name": provider_name or "Unknown",
        "claim_settlement_ratio": (llm_filled or {}).get("provider", {}).get("claim_settlement_ratio"),
        "incurred_claim_ratio": (llm_filled or {}).get("provider", {}).get("incurred_claim_ratio"),
        "solvency_ratio": (llm_filled or {}).get("provider", {}).get("solvency_ratio"),
        "network_hospitals_count": (llm_filled or {}).get("provider", {}).get("network_hospitals_count"),
    }
    # Ensure required numeric fields have defaults
    if provider_info.get("claim_settlement_ratio") is None:
        provider_info["claim_settlement_ratio"] = 0.0
    if provider_info.get("solvency_ratio") is None:
        provider_info["solvency_ratio"] = 0.0
    data["provider_information"] = _prune_nones(provider_info)

    # Policy identification
    plan_name = (llm_filled or {}).get("product_name") or (llm_filled or {}).get("plan_name")
    uin = (llm_filled or {}).get("uin") or seed.get("uin")
    policy_id = (llm_filled or {}).get("policy_number") or seed.get("policy_number") or os.path.basename(source_path)
    category = (llm_filled or {}).get("policy_category") or "Individual"
    # Canonicalize category to allowed set
    allowed_categories = {
        "individual": "Individual",
        "family floater": "Family Floater",
        "senior citizen": "Senior Citizen",
        "critical illness": "Critical Illness",
        "top-up": "Top-Up",
    }
    if isinstance(category, str):
        category = allowed_categories.get(category.lower().strip(), "Individual")
    data["policy_identification"] = {
        "policy_id": str(policy_id or os.path.basename(source_path)),
        "plan_name": str((plan_name or "Health Policy")),
        "product_uin": str(uin or ""),
        "policy_category": category if category in ["Individual", "Family Floater", "Senior Citizen", "Critical Illness", "Top-Up"] else "Individual",
    }

    # Core financials and terms
    sum_options = (llm_filled or {}).get("sum_insured_options") or []
    if not sum_options and (llm_filled or {}).get("sum_insured"):
        amt = (llm_filled or {}).get("sum_insured", {}).get("amount")
        if isinstance(amt, (int, float)):
            sum_options = [int(amt)]
    if not sum_options and seed.get("sum_insured"):
        amt = seed.get("sum_insured", {}).get("amount")
        if isinstance(amt, int):
            sum_options = [amt]
    term_options = (llm_filled or {}).get("policy_term_options") or [1]
    premium_details = (llm_filled or {}).get("premium_details") or {}
    # Canonicalize payment_modes
    pmodes = []
    allowed_modes = {
        "annual": "Annual",
        "half-yearly": "Half-Yearly",
        "quarterly": "Quarterly",
        "monthly": "Monthly",
    }
    for m in premium_details.get("payment_modes", []) or []:
        s = str(m).lower().strip()
        if s in allowed_modes:
            pmodes.append(allowed_modes[s])
    premium_details["payment_modes"] = pmodes
    core_fin = {
        "sum_insured_options": [int(x) for x in sum_options if isinstance(x, (int, float))],
        "policy_term_options": [int(x) for x in term_options if isinstance(x, (int, float))],
        "premium_details": {
            "base_premium_for_standard_profile": premium_details.get("base_premium_for_standard_profile"),
            "payment_modes": premium_details.get("payment_modes") or [],
        },
        "is_tax_benefit_eligible_80d": (llm_filled or {}).get("is_tax_benefit_eligible_80d", True),
    }
    data["core_financials_and_terms"] = _prune_nones(core_fin)

    # Coverage and benefits (best-effort mapping from llm_filled)
    cov = (llm_filled or {}).get("coverage_and_benefits") or {}
    # Canonicalize limit types
    def _canon_room_limit(v: Any) -> Any:
        if not isinstance(v, dict):
            return v
        t = (v.get("limit_type") or "").lower().strip()
        if "no cap" in t:
            v["limit_type"] = "No Capping"
        elif "specific room" in t or "single" in t:
            v["limit_type"] = "Specific Room Type"
        elif "%" in t or "sum insured" in t:
            v["limit_type"] = "Percentage of Sum Insured"
        elif "specific amount" in t:
             v["limit_type"] = "Specific Amount"
        return v
    def _canon_icu_limit(v: Any) -> Any:
        if not isinstance(v, dict):
            return v
        t = (v.get("limit_type") or "").lower().strip()
        if "no cap" in t or "no limit" in t:
            v["limit_type"] = "No Capping"
        elif "%" in t or "sum insured" in t:
            v["limit_type"] = "Percentage of Sum Insured"
        else:
            v["limit_type"] = "As Per Actuals"
        return v
    if cov.get("room_rent_limits"):
        cov["room_rent_limits"] = _canon_room_limit(cov["room_rent_limits"])
    if cov.get("icu_charge_limits"):
        cov["icu_charge_limits"] = _canon_icu_limit(cov["icu_charge_limits"])
    data["coverage_and_benefits"] = _prune_nones({
        "in_patient_hospitalization": cov.get("in_patient_hospitalization"),
        "room_rent_limits": cov.get("room_rent_limits"),
        "icu_charge_limits": cov.get("icu_charge_limits"),
        "daycare_procedures": cov.get("daycare_procedures"),
        "domiciliary_hospitalization": cov.get("domiciliary_hospitalization"),
        "organ_donor_expenses": cov.get("organ_donor_expenses"),
        "ambulance_cover": cov.get("ambulance_cover"),
        "no_claim_bonus": cov.get("no_claim_bonus"),
        "restoration_benefit": cov.get("restoration_benefit"),
        "annual_health_checkup": cov.get("annual_health_checkup"),
        "maternity_cover": cov.get("maternity_cover"),
        "newborn_baby_cover": cov.get("newborn_baby_cover"),
        "opd_cover": cov.get("opd_cover"),
        "ayush_treatment_cover": cov.get("ayush_treatment_cover"),
    })

    # Conditions and cost sharing
    ccs = (llm_filled or {}).get("conditions_and_cost_sharing") or {}
    data["conditions_and_cost_sharing"] = _prune_nones({
        "waiting_periods": ccs.get("waiting_periods"),
        "co_payment": ccs.get("co_payment"),
        "deductible": ccs.get("deductible"),
        "disease_wise_sub_limits": ccs.get("disease_wise_sub_limits") or [],
    })

    # Exclusions
    excl = (llm_filled or {}).get("exclusions") or {}
    data["exclusions"] = _prune_nones({
        "permanent_exclusions": excl.get("permanent_exclusions") or [],
    })

    # Metadata
    now_iso = datetime.utcnow().isoformat() + "Z"
    data["metadata"] = _prune_nones({
        "source_document_id": os.path.basename(source_path),
        "source_document_filepath": os.path.abspath(source_path),
        "data_extraction_date": now_iso,
        "chunk_details": chunks,
    })

    # Validate and minimal healing
    errors = sorted(HEALTH_VALIDATOR.iter_errors(data), key=lambda e: e.path)
    if errors:
        data.setdefault("provider_information", data.get("provider_information") or {
            "provider_id": "unknown_insurer",
            "provider_name": "Unknown",
            "claim_settlement_ratio": 0.0,
        })
        data.setdefault("policy_identification", data.get("policy_identification") or {
            "policy_id": os.path.basename(source_path),
            "plan_name": "Health Policy",
            "product_uin": "",
            "policy_category": "Individual",
        })
        data.setdefault("core_financials_and_terms", data.get("core_financials_and_terms") or {
            "sum_insured_options": [],
            "policy_term_options": [1],
        })
        data.setdefault("coverage_and_benefits", data.get("coverage_and_benefits") or {})
        data.setdefault("conditions_and_cost_sharing", data.get("conditions_and_cost_sharing") or {})

    validate(instance=data, schema=HEALTH_SCHEMA)
    return data


