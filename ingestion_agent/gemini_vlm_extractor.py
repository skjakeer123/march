"""
New VLM-based extractor using Gemini to directly process PDF page images against a schema.
"""
import json
import logging
from typing import Any, Dict, List

import pypdfium2 as pdfium
from PIL.Image import Image

from import ocr_gemini

logger = logging.getLogger(__name__)


def extract_with_vlm(pdf_path: str, json_schema: Dict[str, Any], max_pages: int = 5) -> Dict[str, Any] | None:
    """
    Renders PDF pages and uses a Gemini VLM to extract structured data based on a JSON schema.

    Args:
        pdf_path: Path to the source PDF document.
        json_schema: The JSON schema the output must conform to.
        max_pages: The maximum number of pages to process from the start of the document.

    Returns:
        A dictionary with the extracted data, or None if the process fails.
    """
    if not ocr_gemini.is_available():
        logger.error("Gemini API key is not configured. Cannot use VLM extractor.")
        return None

    try:
        model = ocr_gemini._init_model("gemini-1.5-flash")
        
        pdf_doc = pdfium.PdfDocument(pdf_path)
        total_pages = len(pdf_doc)
        pages_to_process = total_pages if max_pages == -1 else min(total_pages, max_pages)

        logger.info(f"Rendering first {pages_to_process} pages of '{pdf_path}' for VLM extraction.")
        images = ocr_gemini._render_pdf_pages(pdf_path, page_numbers=list(range(1, pages_to_process + 1)))

        if not images:
            logger.error(f"Could not render any pages from '{pdf_path}'.")
            return None

        prompt = f"""
        You are an expert insurance document analyst. Your task is to extract information from the provided document images and format it into a valid JSON object that strictly adheres to the JSON Schema below.

        JSON SCHEMA:
        ```json
        {json.dumps(json_schema, indent=2)}
        ```

        INSTRUCTIONS:
        1.  Carefully analyze the document pages to find all the required information.
        2.  Populate every field defined in the schema's properties.
        3.  If a value for a specific field cannot be found in the document, you MUST use `null` as its value.
        4.  Pay close attention to data types and enums defined in the schema.
        5.  Your entire output must be ONLY the JSON object, with no extra text, explanations, or markdown formatting.
        """

        # Prepare the multimodal request
        content: List[Any] = [prompt]
        content.extend(images)

        logger.info(f"Sending {len(images)} page(s) to Gemini VLM for extraction.")
        response = model.generate_content(content)

        # Clean and parse the response
        if not response.text:
            logger.error("Received an empty response from Gemini VLM.")
            return None

        json_text = response.text.strip()
        if json_text.startswith("```json"):
            json_text = json_text[7:]
        if json_text.endswith("```"):
            json_text = json_text[:-3]

        try:
            extracted_data = json.loads(json_text)
            logger.info(f"Successfully extracted data from '{pdf_path}' using Gemini VLM.")
            return extracted_data
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response from Gemini VLM: {e}")
            logger.debug(f"Raw response was: {response.text}")
            return None

    except Exception as e:
        logger.error(f"An unexpected error occurred during VLM extraction for '{pdf_path}': {e}", exc_info=True)
        return None
