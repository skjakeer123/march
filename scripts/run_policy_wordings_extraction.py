#!/usr/bin/env python3
"""
Extract data from health policy wordings PDFs only.
"""
import os
import sys
from pathlib import Path
import glob

# Add the project root to the Python path
sys.path.append(str(Path(__file__).parent))

from ingestion_agent.gemini_file_extractor import extract_with_file_api
from ingestion_agent.health_mapper import HEALTH_SCHEMA
from ingestion_agent.utils import now_iso
import json
from jsonschema import validate

def find_policy_wording_pdfs():
    """Find all policy wording PDF files."""
    policy_wording_files = []
    
    # Search patterns for policy wordings
    patterns = [
        "Health_Policy/**/policy*wording*.pdf",
        "Health_Policy/**/Policy*Wording*.pdf", 
        "Health_Policy/**/*wording*.pdf",
        "Health_Policy/**/*Wording*.pdf",
        "Health_Policy/**/*PW*.pdf",
        "Health_Policy/**/*pw*.pdf"
    ]
    
    for pattern in patterns:
        files = glob.glob(pattern, recursive=True)
        for file in files:
            if file not in policy_wording_files:
                policy_wording_files.append(file)
    
    return sorted(policy_wording_files)

def main():
    """Extract data from policy wording PDFs only."""
    
    # Find all policy wording PDFs
    policy_files = find_policy_wording_pdfs()
    
    print(f"🔍 Found {len(policy_files)} policy wording PDFs:")
    for i, file in enumerate(policy_files, 1):
        print(f"   {i:2d}. {Path(file).name}")
    
    print(f"\n🚀 Starting extraction for policy wordings...")
    
    output_dir = Path("results/health_file_api")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    successful_extractions = 0
    failed_extractions = 0
    
    for i, pdf_path in enumerate(policy_files, 1):
        pdf_name = Path(pdf_path).name
        base_name = Path(pdf_path).stem
        
        print(f"\n📄 [{i:2d}/{len(policy_files)}] Processing: {pdf_name}")
        
        # Check if already processed
        extracted_file = output_dir / f"{base_name}_file_api_extracted.json"
        invalid_file = output_dir / f"{base_name}_file_api_invalid.json"
        
        if extracted_file.exists():
            print(f"   ✅ Already extracted: {extracted_file.name}")
            successful_extractions += 1
            continue
        elif invalid_file.exists():
            print(f"   ❌ Previously failed validation: {invalid_file.name}")
            failed_extractions += 1
            continue
        
        try:
            # Extract using Gemini File API
            print(f"   🤖 Extracting with Gemini 2.5 Pro...")
            raw_data = extract_with_file_api(pdf_path)
            
            if not raw_data:
                print(f"   ❌ Extraction failed for {pdf_name}")
                failed_extractions += 1
                continue
            
            # Validate against schema
            print(f"   ✅ Validating against schema...")
            try:
                validate(instance=raw_data, schema=HEALTH_SCHEMA)
                is_valid = True
                validation_errors = []
            except Exception as e:
                is_valid = False
                validation_errors = [str(e)]
            
            if is_valid:
                # Save valid extraction
                with open(extracted_file, 'w', encoding='utf-8') as f:
                    json.dump(raw_data, f, indent=2, ensure_ascii=False)
                print(f"   ✅ Successfully extracted and validated: {extracted_file.name}")
                successful_extractions += 1
            else:
                # Save invalid extraction for debugging
                invalid_data = {
                    "extraction_timestamp": now_iso(),
                    "source_file": str(pdf_path),
                    "validation_errors": validation_errors,
                    "raw_extracted_data": raw_data
                }
                with open(invalid_file, 'w', encoding='utf-8') as f:
                    json.dump(invalid_data, f, indent=2, ensure_ascii=False)
                print(f"   ❌ Validation failed: {invalid_file.name}")
                print(f"      Errors: {validation_errors[:2]}...")  # Show first 2 errors
                failed_extractions += 1
                
        except Exception as e:
            print(f"   ❌ Error processing {pdf_name}: {str(e)}")
            failed_extractions += 1
    
    print(f"\n🎉 Extraction Complete!")
    print(f"   ✅ Successful: {successful_extractions}")
    print(f"   ❌ Failed: {failed_extractions}")
    print(f"   📊 Total: {successful_extractions + failed_extractions}")
    
    if successful_extractions > 0:
        print(f"\n💾 Loading successful extractions into database...")
        from backend.database import PolicyDatabase
        db = PolicyDatabase()
        loaded_count = db.load_all_policies_from_directory("results/health_file_api")
        print(f"   ✅ Loaded {loaded_count} policies into database")
        
        # Show updated statistics
        stats = db.get_policy_statistics()
        print(f"\n📊 Updated Database Statistics:")
        print(f"   Total Policies: {stats['total_policies']}")
        print(f"   Total Providers: {stats['total_providers']}")
        if stats['by_category']:
            print(f"   By Category:")
            for category, count in stats['by_category'].items():
                print(f"     - {category}: {count}")

if __name__ == "__main__":
    main()
