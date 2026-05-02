"""
A new extractor that uses the Gemini 2.5 Pro model to process entire PDFs.
"""
import json
import logging
import os
from pathlib import Path
from typing import Any, Dict

fromhealth_mapper import HEALTH_SCHEMA

# Load environment variables fromenv file at the module level
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    logging.warning("python-dotenv not installed, proceeding without loading .env file.")

# Ensure GOOGLE_API_KEY is available
if not os.environ.get("GOOGLE_API_KEY"):
    raise ImportError("GOOGLE_API_KEY must be set in the environment to use the Gemini File API.")

try:
    from google import genai
    from google.genai import types
    import httpx
except ImportError:
    raise ImportError("google-genai and httpx are not installed. Please pip install google-genai httpx")

logger = logging.getLogger(__name__)


def _fix_schema_compliance(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Post-process extracted data to ensure schema compliance.
    Fixes common issues like null values for required numeric fields.
    """
    if not isinstance(data, dict):
        return data
    
    # Fix provider_information numeric fields
    if "provider_information" in data and isinstance(data["provider_information"], dict):
        provider_info = data["provider_information"]
        
        # Required numeric fields that should never be null
        numeric_fields = ["claim_settlement_ratio", "solvency_ratio"]
        for field in numeric_fields:
            if field in provider_info and provider_info[field] is None:
                provider_info[field] = 0.0
                logger.warning(f"Fixed null {field} to 0.0 for schema compliance")
        
        # Optional integer fields
        if "incurred_claim_ratio" in provider_info and provider_info["incurred_claim_ratio"] is None:
            provider_info["incurred_claim_ratio"] = 0.0
        if "network_hospitals_count" in provider_info and provider_info["network_hospitals_count"] is None:
            provider_info["network_hospitals_count"] = 0
    
    # Fix other required fields recursively
    def fix_nulls_recursive(obj):
        if isinstance(obj, dict):
            for key, value in obj.items():
                if value is None:
                    # Set reasonable defaults based on context
                    if "ratio" in key.lower() or "premium" in key.lower() or "limit" in key.lower():
                        obj[key] = 0.0
                    elif "count" in key.lower() or "days" in key.lower() or "period" in key.lower():
                        obj[key] = 0
                    elif "name" in key.lower() or "id" in key.lower() or "description" in key.lower():
                        obj[key] = ""
                    elif isinstance(obj.get(key), bool) or "is_" in key or key.endswith("_covered") or key.endswith("_available"):
                        obj[key] = False
                else:
                    fix_nulls_recursive(value)
        elif isinstance(obj, list):
            for item in obj:
                fix_nulls_recursive(item)
    
    fix_nulls_recursive(data)
    return data


def extract_with_file_api(pdf_path: str) -> Dict[str, Any] | None:
    """
    Uses Gemini 2.5 Pro to extract structured data from a PDF file.

    Args:
        pdf_path: The local path to the PDF file.

    Returns:
        A dictionary containing the structured data, or None on failure.
    """
    try:
        # Initialize the client with API key
        client = genai.Client(api_key=os.environ["GOOGLE_API_KEY"])

        logger.info(f"Reading PDF file: '{pdf_path}'")
        pdf_file = Path(pdf_path)
        
        if not pdf_file.exists():
            logger.error(f"PDF file not found: {pdf_path}")
            return None

        # Read the PDF file as bytes
        with open(pdf_file, 'rb') as f:
            pdf_data = f.read()

        logger.info(f"Loaded {len(pdf_data)} bytes from '{pdf_path}'")

        prompt = f"""
        You are an expert insurance document analyst. Your task is to extract information from the provided PDF document and format it into a valid JSON object that strictly adheres to the JSON Schema below.

        JSON SCHEMA:
        ```json
        {json.dumps(HEALTH_SCHEMA, indent=2)}
        ```

        CRITICAL INSTRUCTIONS:
        1. Thoroughly analyze the entire document to find all the required information.
        2. The output MUST be valid according to the schema. Pay special attention to required fields and data types.
        3. For numeric fields (type: "number"), NEVER use null. Use 0.0 as default if the value cannot be found.
        4. For integer fields (type: "integer"), NEVER use null. Use 0 as default if the value cannot be found.
        5. For string fields, use empty string "" if the value cannot be found.
        6. For boolean fields, use false as default if the value cannot be found.
        7. For array fields, use empty array [] if no values can be found.
        8. Pay close attention to enum values - only use the exact values listed in the schema.
        9. Your entire output must be ONLY the JSON object, with no extra text, explanations, or markdown formatting.
        10. Validate your JSON output mentally before providing it to ensure it matches the schema exactly.
        """

        logger.info(f"Sending PDF '{pdf_path}' to Gemini 2.5 Pro...")
        response = client.models.generate_content(
            model="gemini-2.5-pro",
            contents=[
                types.Part.from_bytes(
                    data=pdf_data,
                    mime_type='application/pdf',
                ),
                prompt
            ]
        )

        # Clean and parse the response
        if not response.text:
            logger.error("Received an empty response from Gemini 2.5 Pro.")
            return None

        json_text = response.text.strip()
        
        # Remove markdown code blocks if present
        if json_text.startswith("```json"):
            json_text = json_text[7:]
        if json_text.endswith("```"):
            json_text = json_text[:-3]
        json_text = json_text.strip()

        try:
            extracted_data = json.loads(json_text)
            
            # Post-process to ensure schema compliance
            extracted_data = _fix_schema_compliance(extracted_data)
            
            logger.info(f"Successfully extracted data from '{pdf_path}' using Gemini 2.5 Pro.")
            return extracted_data
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response from Gemini 2.5 Pro: {e}")
            logger.debug(f"Raw response was: {response.text}")
            return None

    except Exception as e:
        logger.error(f"An unexpected error occurred during Gemini 2.5 Pro extraction for '{pdf_path}': {e}", exc_info=True)
        return None