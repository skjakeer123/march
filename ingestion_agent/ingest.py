import argparse
import os
from typing import Any, Dict, List

import pdfplumber
from tqdm import tqdm

frommetadata import detect_category, detect_doc_type, detect_insurer, derive_product_name
fromutils import compute_sha256, ensure_dir, now_iso, stat_file, write_csv_row, write_json
from import ocr_gemini


def find_pdfs(root: str) -> List[str]:
    pdfs = []
    for dirpath, _dirnames, filenames in os.walk(root):
        for fname in filenames:
            if fname.lower().endswith(".pdf"):
                pdfs.append(os.path.join(dirpath, fname))
    return sorted(pdfs)


def extract_text_pages(file_path: str, max_pages: int = -1) -> Dict[str, Any]:
    pages: List[Dict[str, Any]] = []
    pages_with_text = 0
    total_pages = 0
    with pdfplumber.open(file_path) as pdf:
        total_pages = len(pdf.pages)
        page_iter = enumerate(pdf.pages, start=1)
        for page_number, page in page_iter:
            if max_pages > 0 and page_number > max_pages:
                break
            text = page.extract_text(x_tolerance=2.0, y_tolerance=2.0) or ""
            text = text.strip()
            if len(text) > 20:
                pages_with_text += 1
            pages.append({
                "page_number": page_number,
                "char_count": len(text),
                "text": text,
            })
    is_scanned = pages_with_text / max(total_pages, 1) < 0.2
    return {
        "pages": pages,
        "total_pages": total_pages,
        "is_scanned": is_scanned,
        "pages_with_text": pages_with_text,
    }


def ingest(source: str, out_dir: str, ocr: bool = False, max_pages: int = -1, use_gemini: bool = False, ocr_pages: int = -1, gemini_model: str = "gemini-1.5-flash", ocr_all_pages: bool = False, render_scale: float = 2.0) -> None:
    ensure_dir(out_dir)
    manifest_path = os.path.join(out_dir, "manifest.csv")
    header = [
        "id",
        "relative_path",
        "category",
        "insurer",
        "doc_type",
        "product_name",
        "pages_count",
        "is_scanned",
        "size_bytes",
        "modified_at",
        "ingested_at",
    ]
    pdf_files = find_pdfs(source)
    records_dir = os.path.join(out_dir, "records")
    ensure_dir(records_dir)
    for file_path in tqdm(pdf_files, desc="Ingesting PDFs"):
        try:
            file_hash = compute_sha256(file_path)
            rel_path = os.path.relpath(file_path, start=source)
            file_name = os.path.basename(file_path)
            category = detect_category(file_path)
            insurer = detect_insurer(file_path, category)
            doc_type = detect_doc_type(file_name)
            product_name = derive_product_name(file_name, doc_type)

            text_info = extract_text_pages(file_path, max_pages=max_pages)

            # OCR fallback using Gemini VLM if requested and available
            if ocr and use_gemini and ocr_gemini.is_available():
                total = text_info["total_pages"]
                target_pages = list(range(1, total + 1))
                if max_pages > 0:
                    target_pages = [p for p in target_pages if p <= max_pages]
                if not ocr_all_pages:
                    # choose pages with low text first
                    low_text_pages = [p["page_number"] for p in text_info["pages"] if (p.get("char_count", 0) < 40)]
                    if low_text_pages:
                        target_pages = [p for p in target_pages if p in low_text_pages]
                if ocr_pages > 0:
                    target_pages = target_pages[: ocr_pages]
                if target_pages:
                    ocr_map = ocr_gemini.ocr_pages_with_gemini(file_path, target_pages, model_name=gemini_model)
                    # merge OCR text into pages
                    for page in text_info["pages"]:
                        pn = page["page_number"]
                        if pn in ocr_map and (not page.get("text") or len(page.get("text", "")) < 40):
                            page_text = (ocr_map.get(pn) or "").strip()
                            if page_text:
                                page["text"] = page_text
                                page["char_count"] = len(page_text)
                    # recompute scanned flag
                    pages_with_text = sum(1 for p in text_info["pages"] if (p.get("char_count", 0) > 20))
                    text_info["pages_with_text"] = pages_with_text
                    text_info["is_scanned"] = pages_with_text / max(text_info["total_pages"], 1) < 0.2

            file_stats = stat_file(file_path)
            record: Dict[str, Any] = {
                "id": file_hash,
                "file_path": file_path,
                "relative_path": rel_path,
                "file_name": file_name,
                "category": category,
                "insurer": insurer,
                "doc_type": doc_type,
                "product_name": product_name,
                "pages_count": text_info["total_pages"],
                "is_scanned": text_info["is_scanned"],
                "pages_with_text": text_info["pages_with_text"],
                "pages": text_info["pages"],
                "ingested_at": now_iso(),
                **file_stats,
            }

            out_path = os.path.join(records_dir, f"{file_hash}.json")
            write_json(out_path, record)

            write_csv_row(
                manifest_path,
                header,
                {
                    "id": file_hash,
                    "relative_path": rel_path,
                    "category": category,
                    "insurer": insurer,
                    "doc_type": doc_type,
                    "product_name": product_name,
                    "pages_count": text_info["total_pages"],
                    "is_scanned": text_info["is_scanned"],
                    "size_bytes": file_stats["size_bytes"],
                    "modified_at": file_stats["modified_at"],
                    "ingested_at": record["ingested_at"],
                },
            )
        except Exception as e:
            tqdm.write(f"Error ingesting {file_path}: {e}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest PDFs from a folder and emit JSON + manifest")
    parser.add_argument("--source", required=True, help="Root folder with PDFs")
    parser.add_argument("--out", required=True, help="Output folder for records and manifest")
    parser.add_argument("--ocr", action="store_true", help="Enable OCR fallback for low-text pages")
    parser.add_argument("--ocr-gemini", action="store_true", help="Use Gemini VLM for OCR (requires GOOGLE_API_KEY)")
    parser.add_argument("--ocr-pages", type=int, default=-1, help="Limit number of pages to OCR per file (-1 = all in scope)")
    parser.add_argument("--ocr-all-pages", action="store_true", help="OCR all pages (render images) regardless of existing text")
    parser.add_argument("--ocr-render-scale", type=float, default=2.0, help="Rendering scale for PDFs to images")
    parser.add_argument("--ocr-model", type=str, default="gemini-1.5-flash", help="Gemini model for OCR")
    parser.add_argument("--max-pages", type=int, default=-1, help="Limit pages per file for extraction (-1 = all)")
    args = parser.parse_args()

    ingest(
        source=os.path.abspath(args.source),
        out_dir=os.path.abspath(args.out),
        ocr=args.ocr,
        max_pages=args.max_pages,
        use_gemini=args.ocr_gemini,
        ocr_pages=args.ocr_pages,
        gemini_model=args.ocr_model,
        ocr_all_pages=args.ocr_all_pages,
        render_scale=args.ocr_render_scale,
    )


if __name__ == "__main__":
    main()


