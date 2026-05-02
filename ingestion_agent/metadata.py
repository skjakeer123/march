import os
import re
from typing import Optional


DOC_TYPE_KEYWORDS = {
    "brochure": "Brochure",
    "policy wording": "Policy Wordings",
    "policy wordings": "Policy Wordings",
    "policy_wordings": "Policy Wordings",
    "policy": "Policy",
    "prospectus": "Prospectus",
    "terms & conditions": "Terms & Conditions",
    "t&c": "Terms & Conditions",
    "pw": "Policy Wordings",
}


def detect_category(file_path: str) -> Optional[str]:
    lowered = file_path.lower()
    if "/health_policy/" in lowered:
        return "Health"
    if "/term_policy/" in lowered:
        return "Term"
    return None


def detect_insurer(file_path: str, category: Optional[str]) -> Optional[str]:
    parts = file_path.split(os.sep)
    try:
        if category == "Health":
            idx = [p.lower() for p in parts].index("health_policy")
        elif category == "Term":
            idx = [p.lower() for p in parts].index("term_policy")
        else:
            return None
        # Insurer folder is the next component after category
        return parts[idx + 1] if idx + 1 < len(parts) else None
    except ValueError:
        return None


def normalize_spaces(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def detect_doc_type(file_name: str) -> Optional[str]:
    base = os.path.splitext(file_name)[0]
    lowered = base.lower().replace("_", " ").replace("-", " ")
    for key, value in DOC_TYPE_KEYWORDS.items():
        if key in lowered:
            return value
    return None


def derive_product_name(file_name: str, doc_type: Optional[str]) -> str:
    base = os.path.splitext(file_name)[0]
    cleaned = base
    if doc_type:
        lowered = cleaned.lower()
        for key in DOC_TYPE_KEYWORDS.keys():
            lowered = lowered.replace(key, " ")
        cleaned = lowered
    cleaned = cleaned.replace("_", " ").replace("-", " ")
    cleaned = re.sub(r"\b\d+\b", " ", cleaned)
    cleaned = normalize_spaces(cleaned)
    words = [w for w in cleaned.split(" ") if w]
    title = " ".join(words) if words else base
    return title.title()



