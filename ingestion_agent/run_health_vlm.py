"""
CLI script to run the VLM-based extraction on health policy documents.
"""
import argparse
import json
import logging
import os
from typing import List

from jsonschema import validate

fromgemini_vlm_extractor import extract_with_vlm
fromhealth_mapper import HEALTH_SCHEMA

# Configure basic logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


def process_pdf_vlm(pdf_path: str, out_dir: str, max_pages: int):
    """
    Processes a single PDF using the VLM extractor and saves the validated result.
    """
    logging.info(f"Starting VLM extraction for: {pdf_path}")
    os.makedirs(out_dir, exist_ok=True)
    base_name = os.path.splitext(os.path.basename(pdf_path))[0]
    output_path = os.path.join(out_dir, f"{base_name}_vlm_extracted.json")

    extracted_data = extract_with_vlm(pdf_path, HEALTH_SCHEMA, max_pages=max_pages)

    if extracted_data:
        try:
            # Validate the output from the VLM against the schema
            validate(instance=extracted_data, schema=HEALTH_SCHEMA)
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(extracted_data, f, indent=2, ensure_ascii=False)
            logging.info(f"Successfully extracted and saved validated data to {output_path}")
        except Exception as e:
            logging.error(f"VLM output for '{pdf_path}' failed schema validation: {e}")
            # Save the invalid output for debugging
            invalid_path = os.path.join(out_dir, f"{base_name}_vlm_invalid.json")
            with open(invalid_path, "w", encoding="utf-8") as f:
                json.dump(extracted_data, f, indent=2, ensure_ascii=False)
            logging.error(f"Invalid VLM output saved to {invalid_path}")
    else:
        logging.error(f"VLM extraction failed for '{pdf_path}', no data was returned.")


def main():
    parser = argparse.ArgumentParser(description="Run VLM-based health insurance policy extraction.")
    parser.add_argument("--source", required=True, help="Path to a single PDF or a directory of PDFs to process.")
    parser.add_argument("--out", required=True, help="Directory to save the JSON output files.")
    parser.add_argument("--max-pages", type=int, default=5, help="Maximum number of pages to send to the VLM per document.")
    args = parser.parse_args()

    source_path = os.path.abspath(args.source)

    if os.path.isdir(source_path):
        pdf_files = [os.path.join(source_path, f) for f in os.listdir(source_path) if f.lower().endswith(".pdf")]
        for pdf_file in pdf_files:
            process_pdf_vlm(pdf_file, args.out, args.max_pages)
    elif os.path.isfile(source_path) and source_path.lower().endswith(".pdf"):
        process_pdf_vlm(source_path, args.out, args.max_pages)
    else:
        logging.error(f"The source must be a valid PDF file or a directory. Provided: {source_path}")


if __name__ == "__main__":
    main()

