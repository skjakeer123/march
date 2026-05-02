#!/usr/bin/env python3
"""
Script to show detailed extraction output from AVIVA term policy
"""
import sys
import json
from pathlib import Path

# Add the project root to path
sys.path.append(str(Path(__file__).parent))

from ingestion_agent.policy_extractor import PolicyExtractionPipeline
from ingestion_agent.schema import ExtractionConfig
import pdfplumber

def analyze_pdf_content(file_path):
    """Analyze PDF content to show what's available for extraction"""
    print(f"📄 Analyzing PDF: {file_path}")
    print("=" * 60)
    
    try:
        with pdfplumber.open(file_path) as pdf:
            print(f"📊 PDF Info:")
            print(f"  Total Pages: {len(pdf.pages)}")
            print(f"  PDF Metadata: {pdf.metadata}")
            print()
            
            # Show text content from first few pages
            for i, page in enumerate(pdf.pages[:3]):
                print(f"📖 Page {i+1} Text Content:")
                text = page.extract_text()
                if text:
                    # Show first 500 characters
                    preview = text[:500] + "..." if len(text) > 500 else text
                    print(preview)
                else:
                    print("  [No text extracted - possibly scanned]")
                print("-" * 40)
                
    except Exception as e:
        print(f"❌ Error analyzing PDF: {e}")

def run_extraction_with_details(file_path):
    """Run extraction and show detailed results"""
    print(f"\n🔍 Running Extraction Pipeline")
    print("=" * 60)
    
    # Configure for basic extraction (no complex layout analysis)
    config = ExtractionConfig(
        use_docling=False,
        use_layout_analysis=False,  # Disable layout analysis to avoid errors
        use_table_extraction=True,
        use_ocr=True,
        use_llm_normalization=False,  # Disable LLM for faster processing
        max_pages=3
    )
    
    # Initialize pipeline
    pipeline = PolicyExtractionPipeline(config)
    
    # Run extraction
    result = pipeline.extract_policy_data(file_path)
    
    print(f"✅ Extraction Result:")
    print(f"  Success: {result.success}")
    print(f"  Processing Time: {result.processing_time:.2f}s")
    print(f"  Errors: {len(result.errors)}")
    print(f"  Warnings: {len(result.warnings)}")
    
    if result.errors:
        print(f"\n🚨 Errors:")
        for error in result.errors:
            print(f"  • {error}")
    
    if result.warnings:
        print(f"\n⚠️  Warnings:")
        for warning in result.warnings:
            print(f"  • {warning}")
    
    # Show extracted data
    if result.policy_data:
        policy = result.policy_data
        print(f"\n📋 Extracted Policy Data:")
        print(f"  Document Type: {policy.document_type}")
        print(f"  Source: {policy.source_path}")
        print(f"  Total Pages: {policy.total_pages}")
        print(f"  UIN: {policy.uin}")
        print(f"  Policy Number: {policy.policy_number}")
        print(f"  Insurer: {policy.insurer_name}")
        print(f"  Product: {policy.product_name}")
        print(f"  Sum Insured: {policy.sum_insured}")
        print(f"  Premium: {policy.premium}")
        print(f"  Raw Tables Found: {len(policy.raw_tables)}")
        print(f"  Benefits: {len(policy.benefits_table)}")
        print(f"  Exclusions: {len(policy.exclusions)}")
        
        # Show any text that was extracted
        if hasattr(result, 'debug_info') and 'text_content' in result.debug_info:
            text_content = result.debug_info['text_content']
            if text_content:
                print(f"\n📝 Sample Extracted Text (first 300 chars):")
                sample_text = str(text_content)[:300] + "..."
                print(sample_text)
    
    return result

def main():
    """Main function"""
    # AVIVA term policy file
    aviva_file = "Term_Policy/AVIVA/64187bb6-0bfc-4e57-a0b3-df3cf049f799.pdf"
    
    if not Path(aviva_file).exists():
        print(f"❌ File not found: {aviva_file}")
        return
    
    # Analyze PDF content
    analyze_pdf_content(aviva_file)
    
    # Run extraction
    result = run_extraction_with_details(aviva_file)
    
    # Save detailed results
    output_file = f"aviva_term_extraction_details.json"
    try:
        with open(output_file, 'w') as f:
            json.dump({
                'success': result.success,
                'errors': result.errors,
                'warnings': result.warnings,
                'processing_time': result.processing_time,
                'policy_data': result.policy_data.model_dump() if result.policy_data else None,
                'extraction_metadata': result.extraction_metadata
            }, f, indent=2, default=str)
        print(f"\n💾 Detailed results saved to: {output_file}")
    except Exception as e:
        print(f"❌ Error saving results: {e}")

if __name__ == "__main__":
    main()
