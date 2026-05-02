import argparse
import json
import os
from typing import Any, Dict, List

frompymupdf_extractor import extract_health_with_pymupdf
fromhealth_mapper import to_health_schema
fromllm_normalizer import normalize_with_llm


def _build_chunks(pages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    chunks: List[Dict[str, Any]] = []
    for p in pages:
        text = (p.get("text") or "").strip()
        if not text:
            continue
        chunk_id = f"p{p.get('page_number')}"
        chunks.append({
            "chunk_id": chunk_id,
            "chunk_text": text[:2000],
            "source_page_number": p.get("page_number"),
            "related_schema_fields": [],
        })
    return chunks


def process_pdf(pdf_path: str, out_dir: str, use_llm: bool, max_pages: int) -> str:
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.splitext(os.path.basename(pdf_path))[0]
    raw = extract_health_with_pymupdf(pdf_path, max_pages=max_pages)
    seed = raw.get("seed_fields", {})
    markdown = raw.get("markdown", "")
    pages = raw.get("pages", [])

    llm_filled: Dict[str, Any] | None = None
    if use_llm:
        llm_filled = normalize_with_llm(extracted_data=seed, raw_text=markdown)

    chunks = _build_chunks(pages)
    health_json = to_health_schema(seed=seed, llm_filled=llm_filled, source_path=pdf_path, chunks=chunks)

    out_path = os.path.join(out_dir, f"{base}_health_phase1.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(health_json, f, ensure_ascii=False, indent=2)
    return out_path


def main() -> None:
    ap = argparse.ArgumentParser(description="Phase 1: PyMuPDF + optional LLM extraction for health policies")
    ap.add_argument("--source", required=True, help="File or directory under Health_Policy to process")
    ap.add_argument("--out", required=True, help="Output directory for JSON results")
    ap.add_argument("--llm", action="store_true", help="Enable Gemini LLM normalization (requires GOOGLE_API_KEY)")
    ap.add_argument("--max-pages", type=int, default=5, help="Max pages per file to process (-1 for all)")
    args = ap.parse_args()

    src = os.path.abspath(args.source)
    out_dir = os.path.abspath(args.out)

    processed: List[str] = []
    if os.path.isdir(src):
        for root, _dirs, files in os.walk(src):
            for fn in files:
                if not fn.lower().endswith(".pdf"):
                    continue
                pdf_path = os.path.join(root, fn)
                try:
                    outp = process_pdf(pdf_path, out_dir, use_llm=args.llm, max_pages=args.max_pages)
                    processed.append(outp)
                    print(f"OK: {pdf_path} -> {outp}")
                except Exception as e:
                    print(f"FAIL: {pdf_path} -> {e}")
    else:
        if not src.lower().endswith(".pdf"):
            raise RuntimeError("--source must be a PDF or a directory containing PDFs")
        outp = process_pdf(src, out_dir, use_llm=args.llm, max_pages=args.max_pages)
        processed.append(outp)
        print(f"OK: {src} -> {outp}")


if __name__ == "__main__":
    main()


