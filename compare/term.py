import re
from typing import Any, Dict, List, Optional, Tuple


TERM_ATTRIBUTES = [
    "Min entry age",
    "Max entry age",
    "Policy term",
    "Premium payment term",
    "Sum assured",
    "Riders",
    "Grace period",
    "Revival",
    "Payout options",
    "Exclusions",
]


PATTERNS: Dict[str, List[re.Pattern[str]]] = {
    "Min entry age": [
        re.compile(r"min(?:imum)?\s+entry\s+age[^\n:]*[:\-]?\s*([\w₹.,/ \-]+)", re.I),
        re.compile(r"entry\s+age[^\n]*min[^\n:]*[:\-]?\s*([\w₹.,/ \-]+)", re.I),
    ],
    "Max entry age": [
        re.compile(r"max(?:imum)?\s+entry\s+age[^\n:]*[:\-]?\s*([\w₹.,/ \-]+)", re.I),
        re.compile(r"entry\s+age[^\n]*max[^\n:]*[:\-]?\s*([\w₹.,/ \-]+)", re.I),
    ],
    "Policy term": [
        re.compile(r"policy\s+term[^\n:]*[:\-]?\s*([\w₹.,/ \-]+)", re.I),
    ],
    "Premium payment term": [
        re.compile(r"premium\s+payment\s+term[^\n:]*[:\-]?\s*([\w₹.,/ \-]+)", re.I),
        re.compile(r"PPT[^\n:]*[:\-]?\s*([\w₹.,/ \-]+)", re.I),
    ],
    "Sum assured": [
        re.compile(r"sum\s+assured[^\n:]*[:\-]?\s*([\w₹.,/ \-]+)", re.I),
        re.compile(r"life\s+cover[^\n:]*[:\-]?\s*([\w₹.,/ \-]+)", re.I),
    ],
    "Riders": [
        re.compile(r"riders?[^\n:]*[:\-]?\s*([\w,&()/ \-]+)", re.I),
        re.compile(r"optional\s+benefits[^\n:]*[:\-]?\s*([\w,&()/ \-]+)", re.I),
    ],
    "Grace period": [
        re.compile(r"grace\s+period[^\n:]*[:\-]?\s*([\w₹.,/ \-]+)", re.I),
    ],
    "Revival": [
        re.compile(r"revival[^\n:]*[:\-]?\s*([\w₹.,/ \-]+)", re.I),
    ],
    "Payout options": [
        re.compile(r"payout\s+options?[^\n:]*[:\-]?\s*([\w,&()/ \-]+)", re.I),
        re.compile(r"income\s+payout[^\n:]*[:\-]?\s*([\w,&()/ \-]+)", re.I),
    ],
    "Exclusions": [
        re.compile(r"exclusions?[^\n:]*[:\-]?\s*([\w,&()/ \-]+)", re.I),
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


def extract_term_attributes(record: Dict[str, Any], attributes: Optional[List[str]] = None) -> Dict[str, Dict[str, Any]]:
    target_attrs = attributes or TERM_ATTRIBUTES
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


