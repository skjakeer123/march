"""
CLI script to run the Gemini File API-based extraction on health policy wordings.
"""
import argparse
import json
import logging
import os

from jsonschema import validate

fromgemini_file_extractor import extract_with_file_api
fromhealth_mapper import HEALTH_SCHEMA

# Configure basic logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


def find_policy_wordings(root_dir: str):
    """Finds files that appear to be policy wordings."""
    wordings_keywords = ["policy wording", "policy wordings", "policy_wordings", "pw"]
    for dirpath, _, filenames in os.walk(root_dir):
        for fname in filenames:
            if not fname.lower().endswith(".pdf"):
                continue
            base = os.path.splitext(fname)[0].lower().replace("_", " ").replace("-", " ")
            if any(keyword in base for keyword in wordings_keywords):
                yield os.path.join(dirpath, fname)


def process_pdf_file_api(pdf_path: str, out_dir: str):
    """
    Processes a single PDF using the File API extractor and saves the validated result.
    """
    logging.info(f"Starting File API extraction for: {pdf_path}")
    os.makedirs(out_dir, exist_ok=True)
    base_name = os.path.splitext(os.path.basename(pdf_path))[0]
    output_path = os.path.join(out_dir, f"{base_name}_file_api_extracted.json")

    extracted_data = extract_with_file_api(pdf_path)

    if extracted_data:
        try:
            validate(instance=extracted_data, schema=HEALTH_SCHEMA)
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(extracted_data, f, indent=2, ensure_ascii=False)
            logging.info(f"Successfully extracted and saved validated data to {output_path}")
        except Exception as e:
            logging.error(f"File API output for '{pdf_path}' failed schema validation: {e}")
            invalid_path = os.path.join(out_dir, f"{base_name}_file_api_invalid.json")
            with open(invalid_path, "w", encoding="utf-8") as f:
                json.dump(extracted_data, f, indent=2, ensure_ascii=False)
            logging.error(f"Invalid File API output saved to {invalid_path}")
    else:
        logging.error(f"File API extraction failed for '{pdf_path}', no data returned.")


def main():
    parser = argparse.ArgumentParser(description="Run Gemini File API-based health insurance extraction.")
    parser.add_argument("--source", default="Health_Policy", help="Directory containing health policies.")
    parser.add_argument("--out", default="results/health_file_api", help="Directory to save the JSON output files.")
    args = parser.parse_args()

    source_path = os.path.abspath(args.source)
    output_dir = os.path.abspath(args.out)

    logging.info(f"Searching for policy wordings in '{source_path}'...")
    policy_files = list(find_policy_wordings(source_path))

    if not policy_files:
        logging.warning("No policy wordings documents found to process.")
        return

    logging.info(f"Found {len(policy_files)} policy wordings to process.")
    for pdf_file in policy_files:
        process_pdf_file_api(pdf_file, output_dir)


if __name__ == "__main__":
    main()
