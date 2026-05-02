import re
from typing import Any, Dict, Iterable, List


def split_into_paragraphs(text: str) -> List[str]:
    parts = re.split(r"\n\s*\n+", text)
    return [p.strip() for p in parts if p and p.strip()]


def chunk_pages(pages: List[Dict[str, Any]], chunk_tokens: int = 900, overlap_tokens: int = 120) -> List[Dict[str, Any]]:
    chunks: List[Dict[str, Any]] = []
    token_count = 0
    buf: List[str] = []
    start_page = None
    for page in pages:
        text = page.get("text", "")
        paragraphs = split_into_paragraphs(text) if text else []
        for para in paragraphs:
            words = para.split()
            if start_page is None:
                start_page = page["page_number"]
            if token_count + len(words) > chunk_tokens and buf:
                chunk_text = "\n\n".join(buf)
                chunks.append({
                    "start_page": start_page,
                    "end_page": page["page_number"],
                    "char_count": len(chunk_text),
                    "text": chunk_text,
                })
                # overlap
                overlap_words = []
                if overlap_tokens > 0:
                    current_words = chunk_text.split()
                    overlap_words = current_words[-overlap_tokens:]
                buf = [" ".join(overlap_words), para]
                token_count = len(overlap_words) + len(words)
                start_page = page["page_number"]
            else:
                buf.append(para)
                token_count += len(words)
        # flush at page boundary if page had no paragraphs
        if not paragraphs and buf and token_count > chunk_tokens:
            chunk_text = "\n\n".join(buf)
            chunks.append({
                "start_page": start_page,
                "end_page": page["page_number"],
                "char_count": len(chunk_text),
                "text": chunk_text,
            })
            buf = []
            token_count = 0
            start_page = None
    if buf:
        chunk_text = "\n\n".join(buf)
        chunks.append({
            "start_page": start_page,
            "end_page": pages[-1]["page_number"] if pages else None,
            "char_count": len(chunk_text),
            "text": chunk_text,
        })
    return chunks



