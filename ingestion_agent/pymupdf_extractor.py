"""
Fast PyMuPDF-based text and basic table extraction for health policies.
Outputs a minimal structured dict suitable for LLM normalization and schema mapping.
"""
import logging
import os
from typing import Any, Dict, List

import fitz  # PyMuPDF

logger = logging.getLogger(__name__)


def extract_text_per_page(pdf_path: str, max_pages: int = -1, include_markdown: bool = True) -> Dict[int, Dict[str, Any]]:
    """
    Use PyMuPDF to extract text; optionally export detected tables to markdown via blocks heuristics.
    """
    doc = fitz.open(pdf_path)
    results: Dict[int, Dict[str, Any]] = {}
    total = len(doc)
    page_indices = range(0, total if max_pages <= 0 else min(total, max_pages))
    for i in page_indices:
        page = doc[i]
        text = page.get_text("text") or ""
        md = None
        tables_md: List[str] = []
        if include_markdown:
            try:
                # PyMuPDF table detection (available in recent versions)
                tables = page.find_tables()  # type: ignore[attr-defined]
                if tables and getattr(tables, "tables", None):
                    for t in tables.tables:  # type: ignore[attr-defined]
                        try:
                            mds = t.to_markdown()  # markdown string
                            if mds:
                                tables_md.append(mds)
                        except Exception:
                            continue
            except Exception:
                # Fallback: no table API on this version/page; ignore
                pass
        if include_markdown and tables_md:
            # Combine textual page with appended markdown blocks
            md = (text.strip() + "\n\n" + "\n\n".join(tables_md)).strip()
        results[i + 1] = {
            "text": text.strip(),
            "markdown": md or text.strip(),
            "tables_markdown": tables_md,
            "char_count": len(text or ""),
        }
    return results


def quick_metadata(pdf_path: str) -> Dict[str, Any]:
    doc = fitz.open(pdf_path)
    meta = doc.metadata or {}
    return {
        "pages": len(doc),
        "metadata": {k.lower(): (v or "").strip() for k, v in meta.items() if v},
    }


def concatenate_markdown(pages_map: Dict[int, Dict[str, Any]], max_chars: int = 200000) -> str:
    parts: List[str] = []
    total = 0
    for pno in sorted(pages_map.keys()):
        chunk = pages_map[pno].get("markdown") or pages_map[pno].get("text") or ""
        if not chunk:
            continue
        header = f"\n\n# Page {pno}\n\n"
        piece = header + chunk.strip() + "\n"
        if total + len(piece) > max_chars:
            break
        parts.append(piece)
        total += len(piece)
    return "".join(parts).strip()


def basic_health_fields_from_text(text: str) -> Dict[str, Any]:
    """
    Extremely light regex-based hints for health policies; defer accuracy to LLM normalization.
    """
    import re
    data: Dict[str, Any] = {}
    # Insurer heuristic
    m = re.search(r"([A-Z][A-Za-z& ]+)(?:\s+General|\s+Health|\s+Insurance)", text)
    if m:
        data.setdefault("insurer_name", m.group(1).strip())
    # UIN
    m = re.search(r"UIN\s*[:#]?\s*([A-Z0-9]{10,})", text, re.IGNORECASE)
    if m:
        data.setdefault("uin", m.group(1).strip())
    # Policy number (for schedules)
    m = re.search(r"Policy\s*(?:No\.|Number|#)\s*[:]?\s*([A-Z0-9\-/]{6,})", text, re.IGNORECASE)
    if m:
        data.setdefault("policy_number", m.group(1).strip())
    # Sum insured
    m = re.search(r"Sum\s*Insured\s*[:]?\s*₹?\s*([\d,]+)\b", text, re.IGNORECASE)
    if m:
        try:
            amt = int(m.group(1).replace(",", ""))
            data.setdefault("sum_insured", {"amount": amt, "currency": "INR"})
        except Exception:
            pass
    return data


def extract_health_with_pymupdf(pdf_path: str, max_pages: int = -1) -> Dict[str, Any]:
    meta = quick_metadata(pdf_path)
    pages = extract_text_per_page(pdf_path, max_pages=max_pages)
    md = concatenate_markdown(pages)
    seed = basic_health_fields_from_text(md[:5000])
    return {
        "source_path": os.path.abspath(pdf_path),
        "total_pages": meta.get("pages"),
        "seed_fields": seed,
        "pages": [{"page_number": p, "text": d.get("text"), "tables_md": d.get("tables_markdown", [])} for p, d in pages.items()],
        "markdown": md,
    }



