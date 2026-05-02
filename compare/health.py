import re
from typing import Any, Dict, List, Optional, Tuple


Attribute = Dict[str, Any]


HEALTH_ATTRIBUTES = [
    "Room rent",
    "ICU limit",
    "Pre-hospitalization",
    "Post-hospitalization",
    "Co-pay",
    "PED waiting period",
    "Specific disease waiting",
    "Daycare procedures",
    "Ambulance cover",
]


PATTERNS: Dict[str, List[re.Pattern[str]]] = {
    "Room rent": [
        re.compile(r"room\s*rent[^\n:]*[:\-]?\s*([\w%₹.,/ \-]+)", re.I),
        re.compile(r"room\s*category[^\n:]*[:\-]?\s*([\w%₹.,/ \-]+)", re.I),
    ],
    "ICU limit": [
        re.compile(r"ICU[^\n:]*limit[^\n:]*[:\-]?\s*([\w%₹.,/ \-]+)", re.I),
        re.compile(r"ICU[^\n:]*charges[^\n:]*[:\-]?\s*([\w%₹.,/ \-]+)", re.I),
    ],
    "Pre-hospitalization": [
        re.compile(r"pre[\- ]?hospitali[sz]ation[^\n]*?(\d+\s*days)", re.I),
    ],
    "Post-hospitalization": [
        re.compile(r"post[\- ]?hospitali[sz]ation[^\n]*?(\d+\s*days)", re.I),
    ],
    "Co-pay": [
        re.compile(r"co[- ]?pay[^\n:]*[:\-]?\s*([\w%₹.,/ \-]+)", re.I),
    ],
    "PED waiting period": [
        re.compile(r"pre[- ]existing[^\n]*?waiting[^\n]*?(\d+\s*years?)", re.I),
    ],
    "Specific disease waiting": [
        re.compile(r"specific[^\n]*?disease[^\n]*?waiting[^\n]*?(\d+\s*years?)", re.I),
    ],
    "Daycare procedures": [
        re.compile(r"day\s*care[^\n:]*[:\-]?\s*(\d+\+?\s*procedures?)", re.I),
        re.compile(r"(\d+\+?)\s*day\s*care[^\n]*procedures", re.I),
    ],
    "Ambulance cover": [
        re.compile(r"ambulance[^\n:]*[:\-]?\s*([\w%₹.,/ \-]+)", re.I),
    ],
}


def _extract_snippet(full_text: str, start: int, end: int) -> str:
    left = max(0, full_text.rfind(". ", 0, start))
    right = full_text.find(". ", end)
    if left == -1:
        left = 0
    else:
        left = left + 2
    if right == -1:
        right = len(full_text)
    return re.sub(r"\s+", " ", full_text[left:right]).strip()


def _search_page_for_attr(text: str, attr: str) -> Optional[Tuple[str, str]]:
    for pat in PATTERNS.get(attr, []):
        m = pat.search(text)
        if m:
            val = m.group(1).strip()
            val = re.sub(r"\s+", " ", val)
            snippet = _extract_snippet(text, m.start(1), m.end(1))
            return val, snippet
    return None


def extract_attributes(record: Dict[str, Any], attributes: Optional[List[str]] = None) -> Dict[str, Dict[str, Any]]:
    target_attrs = attributes or HEALTH_ATTRIBUTES
    results: Dict[str, Dict[str, Any]] = {a: {"value": None, "page": None, "snippet": None} for a in target_attrs}
    pages: List[Dict[str, Any]] = record.get("pages", [])
    for page in pages:
        text = page.get("text") or ""
        if not text:
            continue
        for attr in target_attrs:
            if results[attr]["value"] is not None:
                continue
            hit = _search_page_for_attr(text, attr)
            if hit:
                val, snippet = hit
                results[attr] = {"value": val, "page": page.get("page_number"), "snippet": snippet}
    return results


