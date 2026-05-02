import os
from typing import Dict, List, Optional

import pypdfium2 as pdfium
from PIL import Image

# Load environment variables fromenv file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv not installed, rely on system env vars


def _get_api_key() -> Optional[str]:
    return os.environ.get("GOOGLE_API_KEY")


def is_available() -> bool:
    return _get_api_key() is not None


def _init_model(model_name: str):
    import google.generativeai as genai

    api_key = _get_api_key()
    if not api_key:
        raise RuntimeError("GOOGLE_API_KEY not set in environment.")
    genai.configure(api_key=api_key)
    return genai.GenerativeModel(model_name=model_name)


def _render_pdf_pages(file_path: str, page_numbers: List[int], scale: float = 2.0) -> List[Image.Image]:
    pdf = pdfium.PdfDocument(file_path)
    images: List[Image.Image] = []
    for pno in page_numbers:
        if pno < 1 or pno > len(pdf):
            continue
        page = pdf[pno - 1]
        pil = page.render(scale=scale).to_pil()
        if pil.mode != "RGB":
            pil = pil.convert("RGB")
        images.append(pil)
    return images


def ocr_pages_with_gemini(file_path: str, page_numbers: List[int], model_name: str = "gemini-1.5-flash") -> Dict[int, str]:
    model = _init_model(model_name)
    images = _render_pdf_pages(file_path, page_numbers)
    results: Dict[int, str] = {}
    for idx, img in enumerate(images):
        try:
            prompt = "Extract the full readable text from this page. Return plain text only."
            resp = model.generate_content([prompt, img])
            text = (resp.text or "").strip()
            results[page_numbers[idx]] = text
        except Exception:
            results[page_numbers[idx]] = ""
    return results


