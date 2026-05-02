"""
Premium pricing data for insurance policies.
Mirrors the frontend premiumData.js — prices are for a 28-year-old male
with no pre-existing conditions.
"""

import re
from typing import Optional, Dict, List, Any

PREMIUM_DATA: Dict[str, Dict[str, Any]] = {
    # Care Health Insurance
    "care health insurance|ultimate care": {
        "provider": "Care Health Insurance",
        "productName": "Ultimate Care Direct",
        "plans": [
            {"coverage": 5, "monthly": 795, "annual": 9540},
            {"coverage": 7, "monthly": 825, "annual": 9900},
            {"coverage": 10, "monthly": 903, "annual": 10836},
        ],
    },
    "care health insurance|care supreme": {
        "provider": "Care Health Insurance",
        "productName": "Care Supreme Direct",
        "plans": [
            {"coverage": 7, "monthly": 573, "annual": 6876},
            {"coverage": 10, "monthly": 637, "annual": 7644},
        ],
    },
    "care health insurance|care supreme combo": {
        "provider": "Care Health Insurance",
        "productName": "Care Supreme Combo",
        "plans": [{"coverage": 100, "monthly": 751, "annual": 9012}],
    },
    "care health insurance|care plus": {
        "provider": "Care Health Insurance",
        "productName": "Care Plus",
        "plans": [
            {"coverage": 5, "monthly": 674, "annual": 8088},
            {"coverage": 7, "monthly": 806, "annual": 9672},
            {"coverage": 10, "monthly": 923, "annual": 11076},
        ],
    },
    "care health insurance|joy tomorrow": {
        "provider": "Care Health Insurance",
        "productName": "Joy Tomorrow",
        "plans": [{"coverage": 5, "monthly": 1818, "annual": 21816}],
    },
    "care health insurance|care freedom": {
        "provider": "Care Health Insurance",
        "productName": "Care Freedom",
        "plans": [{"coverage": 5, "monthly": 639, "annual": 7668}],
    },
    "care health insurance|care heart": {
        "provider": "Care Health Insurance",
        "productName": "Care Heart",
        "plans": [
            {"coverage": 5, "monthly": 734, "annual": 8808},
            {"coverage": 7, "monthly": 979, "annual": 11748},
            {"coverage": 10, "monthly": 1078, "annual": 12936},
        ],
    },
    # Niva (Niva Bupa)
    "niva|reassure 3.0": {
        "provider": "Niva",
        "productName": "Reassure 3.0 Elite",
        "plans": [
            {"coverage": 5, "monthly": 558, "annual": 6696},
            {"coverage": 10, "monthly": 656, "annual": 7872},
            {"coverage": "unlimited", "monthly": 831, "annual": 9972},
        ],
    },
    "niva|aspire gold": {
        "provider": "Niva",
        "productName": "Aspire Gold+Value (Direct)",
        "plans": [
            {"coverage": 5, "monthly": 417, "annual": 5004},
            {"coverage": 7.5, "monthly": 447, "annual": 5364},
            {"coverage": 10, "monthly": 458, "annual": 5496},
        ],
    },
    "niva|reassure 2.0": {
        "provider": "Niva",
        "productName": "ReAssure 2.0 Bronze+Value (Direct)",
        "plans": [
            {"coverage": 5, "monthly": 426, "annual": 5112},
            {"coverage": 7.5, "monthly": 465, "annual": 5580},
            {"coverage": 10, "monthly": 505, "annual": 6060},
        ],
    },
    "niva|rise": {
        "provider": "Niva",
        "productName": "Rise",
        "plans": [
            {"coverage": 5, "monthly": 371, "annual": 4452},
            {"coverage": 7.5, "monthly": 383, "annual": 4596},
            {"coverage": 10, "monthly": 410, "annual": 4920},
        ],
    },
    "niva|max saver 2.0": {
        "provider": "Niva",
        "productName": "Max Saver 2.0",
        "plans": [{"coverage": 100, "monthly": 711, "annual": 8532}],
    },
    "niva|reassure 2.0 bronze+": {
        "provider": "Niva",
        "productName": "ReAssure 2.0 Bronze+",
        "plans": [
            {"coverage": 5, "monthly": 546, "annual": 6552},
            {"coverage": 7.5, "monthly": 597, "annual": 7164},
            {"coverage": 10, "monthly": 648, "annual": 7776},
        ],
    },
    "niva|aspire gold+": {
        "provider": "Niva",
        "productName": "Aspire Gold+",
        "plans": [
            {"coverage": 5, "monthly": 529, "annual": 6348},
            {"coverage": 7.5, "monthly": 561, "annual": 6732},
            {"coverage": 10, "monthly": 575, "annual": 6900},
        ],
    },
    "niva|health reassure": {
        "provider": "Niva",
        "productName": "Health ReAssure",
        "plans": [
            {"coverage": 5, "monthly": 710, "annual": 8520},
            {"coverage": 7.5, "monthly": 777, "annual": 9324},
            {"coverage": 10, "monthly": 845, "annual": 10140},
        ],
    },
    "niva|health companion": {
        "provider": "Niva",
        "productName": "Health Companion",
        "plans": [
            {"coverage": 5, "monthly": 684, "annual": 8208},
            {"coverage": 7.5, "monthly": 729, "annual": 8748},
            {"coverage": 10, "monthly": 802, "annual": 9624},
        ],
    },
    "niva|health premia": {
        "provider": "Niva",
        "productName": "Health Premia",
        "plans": [
            {"coverage": 5, "monthly": 671, "annual": 8052},
            {"coverage": 7.5, "monthly": 767, "annual": 9204},
            {"coverage": 10, "monthly": 917, "annual": 11004},
        ],
    },
    "niva|aspire gold+ combo": {
        "provider": "Niva",
        "productName": "Aspire Gold+Combo",
        "plans": [{"coverage": 100, "monthly": 638, "annual": 7656}],
    },
    "niva|health pulse enhanced": {
        "provider": "Niva",
        "productName": "Health Pulse enhanced",
        "plans": [
            {"coverage": 5, "monthly": 620, "annual": 7440},
            {"coverage": 7.5, "monthly": 702, "annual": 8424},
            {"coverage": 10, "monthly": 756, "annual": 9072},
        ],
    },
    "niva|go active": {
        "provider": "Niva",
        "productName": "Go Active",
        "plans": [
            {"coverage": 5, "monthly": 472, "annual": 5664},
            {"coverage": 7.5, "monthly": 510, "annual": 6120},
            {"coverage": 10, "monthly": 610, "annual": 7320},
        ],
    },
    "niva|health reassure direct": {
        "provider": "Niva",
        "productName": "Health ReAssure (Direct)",
        "plans": [
            {"coverage": 5, "monthly": 675, "annual": 8100},
            {"coverage": 7.5, "monthly": 739, "annual": 8868},
            {"coverage": 10, "monthly": 802, "annual": 9624},
        ],
    },
    # Star Health
    "star|super star value": {
        "provider": "Star",
        "productName": "Super Star Value",
        "plans": [
            {"coverage": 7.5, "monthly": 474, "annual": 5688},
            {"coverage": 10, "monthly": 503, "annual": 6036},
        ],
    },
    "star|super star essential": {
        "provider": "Star",
        "productName": "Super Star Essential",
        "plans": [
            {"coverage": 5, "monthly": 549, "annual": 6588},
            {"coverage": 7.5, "monthly": 611, "annual": 7332},
            {"coverage": 10, "monthly": 645, "annual": 7740},
        ],
    },
    "star|super star": {
        "provider": "Star",
        "productName": "Super Star",
        "plans": [
            {"coverage": 7.5, "monthly": 596, "annual": 7152},
            {"coverage": 10, "monthly": 633, "annual": 7596},
        ],
    },
    "star|star comprehensive": {
        "provider": "Star",
        "productName": "Star Comprehensive",
        "plans": [
            {"coverage": 5, "monthly": 750, "annual": 9000},
            {"coverage": 7.5, "monthly": 913, "annual": 10956},
            {"coverage": 10, "monthly": 998, "annual": 11976},
        ],
    },
    "star|young star silver": {
        "provider": "Star",
        "productName": "Young Star Silver Plan",
        "plans": [
            {"coverage": 5, "monthly": 519, "annual": 6228},
            {"coverage": 10, "monthly": 647, "annual": 7764},
        ],
    },
    "star|star health assure": {
        "provider": "Star",
        "productName": "Star Health Assure Insurance Policy",
        "plans": [
            {"coverage": 5, "monthly": 515, "annual": 6180},
            {"coverage": 10, "monthly": 700, "annual": 8400},
        ],
    },
    "star|young star gold": {
        "provider": "Star",
        "productName": "Young Star Gold Plan",
        "plans": [
            {"coverage": 5, "monthly": 640, "annual": 7680},
            {"coverage": 10, "monthly": 760, "annual": 9120},
        ],
    },
    "star|star comprehensive ped": {
        "provider": "Star",
        "productName": "Star Comprehensive with PED buyback rider",
        "plans": [
            {"coverage": 5, "monthly": 900, "annual": 10800},
            {"coverage": 7.5, "monthly": 1096, "annual": 13152},
            {"coverage": 10, "monthly": 1198, "annual": 14376},
        ],
    },
    "star|diabetes safe": {
        "provider": "Star",
        "productName": "Diabetes Safe Plan B",
        "plans": [
            {"coverage": 5, "monthly": 1039, "annual": 12468},
            {"coverage": 10, "monthly": 1351, "annual": 16212},
        ],
    },
    # Aditya Birla Capital
    "aditya birla|activone smart": {
        "provider": "Aditya Birla Capital",
        "productName": "ActivOne Smart",
        "plans": [
            {"coverage": 5, "monthly": 319, "annual": 3828},
            {"coverage": 7.5, "monthly": 356, "annual": 4272},
            {"coverage": 10, "monthly": 376, "annual": 4512},
        ],
    },
    "aditya birla|activ one nxt": {
        "provider": "Aditya Birla Capital",
        "productName": "Activ One NXT",
        "plans": [
            {"coverage": 5, "monthly": 535, "annual": 6420},
            {"coverage": 7.5, "monthly": 591, "annual": 7092},
            {"coverage": 10, "monthly": 622, "annual": 7464},
        ],
    },
    "aditya birla|activ one max": {
        "provider": "Aditya Birla Capital",
        "productName": "Activ One MAX",
        "plans": [
            {"coverage": 5, "monthly": 600, "annual": 7200},
            {"coverage": 7.5, "monthly": 634, "annual": 7608},
            {"coverage": 10, "monthly": 670, "annual": 8040},
        ],
    },
    "aditya birla|activ one combo": {
        "provider": "Aditya Birla Capital",
        "productName": "Activ One Combo",
        "plans": [{"coverage": 100, "monthly": 660, "annual": 7920}],
    },
    "aditya birla|activ one nxt pro": {
        "provider": "Aditya Birla Capital",
        "productName": "Activ One NXT Pro",
        "plans": [
            {"coverage": 5, "monthly": 428, "annual": 5136},
            {"coverage": 7.5, "monthly": 476, "annual": 5712},
            {"coverage": 10, "monthly": 504, "annual": 6048},
        ],
    },
    "aditya birla|activ fit plus": {
        "provider": "Aditya Birla Capital",
        "productName": "Activ Fit Plus",
        "plans": [
            {"coverage": 5, "monthly": 464, "annual": 5568},
            {"coverage": 7.5, "monthly": 493, "annual": 5916},
            {"coverage": 10, "monthly": 543, "annual": 6516},
        ],
    },
    "aditya birla|active health platinum enhanced": {
        "provider": "Aditya Birla Capital",
        "productName": "Active Health Platinum Enhanced",
        "plans": [
            {"coverage": 5, "monthly": 581, "annual": 6972},
            {"coverage": 7, "monthly": 745, "annual": 8940},
            {"coverage": 10, "monthly": 713, "annual": 8556},
        ],
    },
    "aditya birla|active health platinum essential": {
        "provider": "Aditya Birla Capital",
        "productName": "Active Health Platinum Essential",
        "plans": [
            {"coverage": 5, "monthly": 473, "annual": 5676},
            {"coverage": 7, "monthly": 524, "annual": 6288},
            {"coverage": 10, "monthly": 582, "annual": 6984},
        ],
    },
    # HDFC ERGO
    "hdfc ergo|optima select": {
        "provider": "HDFC ERGO",
        "productName": "Optima Select",
        "plans": [
            {"coverage": 5, "monthly": 564, "annual": 6768},
            {"coverage": 7.5, "monthly": 649, "annual": 7788},
            {"coverage": 10, "monthly": 722, "annual": 8664},
        ],
    },
    "hdfc ergo|optima secure": {
        "provider": "HDFC ERGO",
        "productName": "Optima Secure",
        "plans": [
            {"coverage": 5, "monthly": 788, "annual": 9456},
            {"coverage": 10, "monthly": 970, "annual": 11640},
        ],
    },
    # ICICI Lombard
    "icici lombard|elevate": {
        "provider": "ICICI Lombard",
        "productName": "Elevate",
        "plans": [
            {"coverage": 5, "monthly": 512, "annual": 6144},
            {"coverage": 7.5, "monthly": 561, "annual": 6732},
            {"coverage": 10, "monthly": 590, "annual": 7080},
        ],
    },
    "icici lombard|elevate opd": {
        "provider": "ICICI Lombard",
        "productName": "Elevate OPD",
        "plans": [{"coverage": 10, "monthly": 720, "annual": 8640}],
    },
    "icici lombard|elevate value": {
        "provider": "ICICI Lombard",
        "productName": "Elevate Value",
        "plans": [
            {"coverage": 5, "monthly": 432, "annual": 5184},
            {"coverage": 7.5, "monthly": 473, "annual": 5676},
            {"coverage": 10, "monthly": 498, "annual": 5976},
        ],
    },
    "icici lombard|elevate combo": {
        "provider": "ICICI Lombard",
        "productName": "Elevate Combo",
        "plans": [
            {"coverage": 100, "monthly": 708, "annual": 8496},
            {"coverage": 500, "monthly": 810, "annual": 9720},
        ],
    },
    "icici lombard|health advantedge": {
        "provider": "ICICI Lombard",
        "productName": "Health AdvantEdge",
        "plans": [
            {"coverage": 7.5, "monthly": 677, "annual": 8124},
            {"coverage": 10, "monthly": 781, "annual": 9372},
            {"coverage": 15, "monthly": 915, "annual": 10980},
        ],
    },
    "icici lombard|max protect classic": {
        "provider": "ICICI Lombard",
        "productName": "Max Protect Classic",
        "plans": [{"coverage": 100, "monthly": 1087, "annual": 13044}],
    },
    "icici lombard|activate booster": {
        "provider": "ICICI Lombard",
        "productName": "Activate Booster",
        "plans": [
            {"coverage": 100, "monthly": 708, "annual": 8496},
            {"coverage": 500, "monthly": 810, "annual": 9720},
        ],
    },
    # TATA AIG
    "tata aig|medicare select": {
        "provider": "TATA AIG",
        "productName": "Medicare Select",
        "plans": [
            {"coverage": 5, "monthly": 470, "annual": 5640},
            {"coverage": 7.5, "monthly": 489, "annual": 5868},
            {"coverage": 10, "monthly": 477, "annual": 5724},
        ],
    },
    "tata aig|medicare premier": {
        "provider": "TATA AIG",
        "productName": "Medicare Premier",
        "plans": [{"coverage": 10, "monthly": 965, "annual": 11580}],
    },
    "tata aig|medicare plus": {
        "provider": "TATA AIG",
        "productName": "Medicare Plus",
        "plans": [
            {"coverage": 5, "monthly": 270, "annual": 3240},
            {"coverage": 10, "monthly": 410, "annual": 4920},
        ],
    },
    # Bajaj General
    "bajaj general|my health care": {
        "provider": "Bajaj General",
        "productName": "My Health Care",
        "plans": [
            {"coverage": 5, "monthly": 493, "annual": 5916},
            {"coverage": 7.5, "monthly": 559, "annual": 6708},
            {"coverage": 10, "monthly": 611, "annual": 7332},
        ],
    },
    # Reliance General Insurance
    "reliance|health gain": {
        "provider": "Reliance General Insurance",
        "productName": "Health Gain",
        "plans": [
            {"coverage": 5, "monthly": 304, "annual": 3648},
            {"coverage": 10, "monthly": 429, "annual": 5148},
        ],
    },
    "reliance|health infinity": {
        "provider": "Reliance General Insurance",
        "productName": "Health Infinity",
        "plans": [
            {"coverage": 5, "monthly": 420, "annual": 5040},
            {"coverage": 10, "monthly": 604, "annual": 7248},
        ],
    },
    # Digit
    "digit|bharat x": {
        "provider": "Digit",
        "productName": "Bharat X",
        "plans": [
            {"coverage": 5, "monthly": 447, "annual": 5364},
            {"coverage": 7.5, "monthly": 491, "annual": 5892},
            {"coverage": 10, "monthly": 536, "annual": 6432},
        ],
    },
    "digit|digit health": {
        "provider": "Digit",
        "productName": "Digit Health Insurance Policy",
        "plans": [
            {"coverage": 5, "monthly": 447, "annual": 5364},
            {"coverage": 7.5, "monthly": 491, "annual": 5892},
            {"coverage": 10, "monthly": 536, "annual": 6432},
        ],
    },
}


def _normalize_provider(provider: str) -> str:
    """Normalize provider name for matching."""
    if not provider:
        return ""
    normalized = re.sub(
        r"limited|ltd|co\.|company|general insurance|health insurance|insurance",
        "",
        provider.lower(),
    ).strip()
    normalized = re.sub(r"\s+", " ", normalized).strip()

    if "care" in normalized:
        return "care health insurance"
    if "niva" in normalized or "bupa" in normalized:
        return "niva"
    if "star" in normalized:
        return "star"
    if "aditya" in normalized or "birla" in normalized:
        return "aditya birla"
    if "hdfc" in normalized:
        return "hdfc ergo"
    if "icici" in normalized:
        return "icici lombard"
    if "tata" in normalized:
        return "tata aig"
    if "bajaj" in normalized:
        return "bajaj general"
    if "reliance" in normalized:
        return "reliance"
    if "digit" in normalized:
        return "digit"
    return normalized


def _normalize_plan(plan_name: str) -> str:
    """Normalize plan name for matching."""
    if not plan_name:
        return ""
    return re.sub(
        r"direct|policy|plan|insurance", "", plan_name.lower()
    ).strip()
    return re.sub(r"\s+", " ", plan_name).strip()


def get_premium_for_policy(
    provider_name: str, plan_name: str
) -> Optional[Dict[str, Any]]:
    """
    Look up premium pricing data for a policy.

    Args:
        provider_name: Insurance provider name (e.g. "Care Health Insurance")
        plan_name: Plan/product name (e.g. "Ultimate Care")

    Returns:
        Dict with provider, productName, plans list, or None if not found.
    """
    norm_provider = _normalize_provider(provider_name)
    norm_plan = _normalize_plan(plan_name)

    # Exact match
    for key, data in PREMIUM_DATA.items():
        data_provider, data_plan = key.split("|")
        if (norm_provider in data_provider or data_provider in norm_provider) and (
            norm_plan in data_plan or data_plan in norm_plan
        ):
            return data

    # Partial word match
    plan_words = [w for w in norm_plan.split() if len(w) > 2]
    for key, data in PREMIUM_DATA.items():
        data_provider, data_plan = key.split("|")
        data_words = [w for w in data_plan.split() if len(w) > 2]
        provider_match = (
            norm_provider in data_provider or data_provider in norm_provider
        )
        plan_match = any(
            pw in dw or dw in pw for pw in plan_words for dw in data_words
        )
        if provider_match and plan_match:
            return data

    return None


def format_premium_context(provider_name: str, plan_name: str) -> str:
    """
    Format premium data as a text block suitable for inclusion in an LLM prompt.

    Returns empty string if no premium data found.
    """
    data = get_premium_for_policy(provider_name, plan_name)
    if not data:
        return ""

    lines = [
        "INDICATIVE PREMIUM PRICING (for a 28-year-old male, no pre-existing conditions):",
    ]
    for plan in data["plans"]:
        cov = plan["coverage"]
        cov_str = "Unlimited" if cov == "unlimited" else f"{cov}L"
        lines.append(
            f"  - Sum Insured {cov_str}: ~Rs.{plan['monthly']:,}/month "
            f"(Rs.{plan['annual']:,}/year)"
        )
    lines.append(
        "Note: Actual premiums may vary based on age, family size, "
        "city tier, and add-ons chosen."
    )
    return "\n".join(lines)
