#!/usr/bin/env python3
"""
Demo script for testing insurance policy extraction pipeline.
"""
import os
import sys
import argparse
import logging
import json
from pathlib import Path
from typing import List, Optional

# Add the project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ingestion_agent.policy_extractor import extract_policy_from_pdf, extract_policies_batch
from ingestion_agent.schema import ExtractionConfig, ExtractionResult
from config import ROOT_DIR

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def find_sample_policies(root_dir: str, limit: int = 5) -> List[str]:
    """Find sample policy PDFs for testing."""
    pdf_files = []
    
    # Look in Health_Policy and Term_Policy directories
    for policy_type in ['Health_Policy', 'Term_Policy']:
        policy_dir = os.path.join(root_dir, policy_type)
        if os.path.exists(policy_dir):
            for root, dirs, files in os.walk(policy_dir):
                for file in files:
                    if file.lower().endswith('.pdf'):
                        pdf_files.append(os.path.join(root, file))
                        if len(pdf_files) >= limit:
                            return pdf_files
    
    return pdf_files


def print_extraction_summary(result: ExtractionResult, file_path: str):
    """Print a summary of extraction results."""
    filename = os.path.basename(file_path)
    print(f"\n{'='*60}")
    print(f"FILE: {filename}")
    print(f"{'='*60}")
    
    if result.success:
        print("✅ EXTRACTION: SUCCESS")
        
        if result.policy_data:
            policy = result.policy_data
            
            # Basic information
            print("\n📋 BASIC INFORMATION:")
            print(f"  Insurer: {policy.insurer_name or 'Not found'}")
            print(f"  Product: {policy.product_name or 'Not found'}")
            print(f"  Policy Number: {policy.policy_number or 'Not found'}")
            print(f"  UIN: {policy.uin or 'Not found'}")
            print(f"  Document Type: {policy.document_type or 'Unknown'}")
            
            # Coverage details
            print("\n💰 COVERAGE DETAILS:")
            if policy.sum_insured:
                print(f"  Sum Insured: ₹{policy.sum_insured.amount:,} {policy.sum_insured.currency}")
            else:
                print("  Sum Insured: Not found")
            
            if policy.premium and policy.premium.total_premium:
                print(f"  Premium: ₹{policy.premium.total_premium:,}")
                if policy.premium.frequency:
                    print(f"  Frequency: {policy.premium.frequency}")
            else:
                print("  Premium: Not found")
            
            # Policy period
            if policy.policy_period:
                period = policy.policy_period
                if period.start_date and period.end_date:
                    print(f"  Period: {period.start_date} to {period.end_date}")
                    if period.term_years:
                        print(f"  Term: {period.term_years} years")
            
            # Proposer information
            if policy.proposer and policy.proposer.name:
                print(f"\n👤 PROPOSER: {policy.proposer.name}")
                if policy.proposer.contact:
                    contact = policy.proposer.contact
                    if contact.phone:
                        print(f"  Phone: {contact.phone}")
                    if contact.email:
                        print(f"  Email: {contact.email}")
            
            # Insured members
            if policy.insured_members:
                print(f"\n👥 INSURED MEMBERS ({len(policy.insured_members)}):")
                for i, member in enumerate(policy.insured_members[:3], 1):  # Show first 3
                    print(f"  {i}. {member.name or 'Unknown'}")
                    if member.age:
                        print(f"     Age: {member.age}")
                    if member.relation:
                        print(f"     Relation: {member.relation}")
                    if member.sum_insured:
                        print(f"     Sum Insured: ₹{member.sum_insured:,}")
            
            # Tables found
            tables_count = {
                'benefits': len(policy.benefits_table),
                'waiting_periods': len(policy.waiting_periods),
                'exclusions': len(policy.exclusions),
                'sub_limits': len(policy.sub_limits),
                'raw_tables': len(policy.raw_tables)
            }
            
            if any(tables_count.values()):
                print(f"\n📊 TABLES EXTRACTED:")
                for table_type, count in tables_count.items():
                    if count > 0:
                        print(f"  {table_type.replace('_', ' ').title()}: {count}")
            
            # Claims servicing
            if policy.claims_servicing:
                claims = policy.claims_servicing
                print(f"\n🏥 CLAIMS & SERVICING:")
                if claims.tpa_name:
                    print(f"  TPA: {claims.tpa_name}")
                if claims.toll_free:
                    print(f"  Toll Free: {claims.toll_free}")
                if claims.claim_email:
                    print(f"  Claims Email: {claims.claim_email}")
            
            # Extraction metadata
            if policy.extraction_metadata:
                meta = policy.extraction_metadata
                print(f"\n📈 EXTRACTION QUALITY:")
                if meta.extraction_confidence:
                    print(f"  Overall Confidence: {meta.extraction_confidence:.2%}")
                if meta.processing_time:
                    print(f"  Processing Time: {meta.processing_time:.2f}s")
                
                # Top confident fields
                if meta.field_confidences:
                    top_fields = sorted(meta.field_confidences.items(), 
                                      key=lambda x: x[1], reverse=True)[:5]
                    print("  Top Confident Fields:")
                    for field, conf in top_fields:
                        print(f"    {field}: {conf:.2%}")
        
    else:
        print("❌ EXTRACTION: FAILED")
        
        if result.errors:
            print("\n🚨 ERRORS:")
            for error in result.errors:
                print(f"  • {error}")
    
    if result.warnings:
        print("\n⚠️  WARNINGS:")
        for warning in result.warnings:
            print(f"  • {warning}")
    
    print(f"\n⏱️  Processing Time: {result.processing_time:.2f} seconds")


def demo_single_file(file_path: str, config: ExtractionConfig, 
                    output_dir: Optional[str] = None):
    """Demo extraction on a single file."""
    print(f"\n🔍 Extracting data from: {os.path.basename(file_path)}")
    
    try:
        result = extract_policy_from_pdf(file_path, config, output_dir)
        print_extraction_summary(result, file_path)
        
        # Save detailed results if output directory is specified
        if output_dir and result.policy_data:
            os.makedirs(output_dir, exist_ok=True)
            output_file = os.path.join(output_dir, f"{Path(file_path).stem}_extracted.json")
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(result.policy_data.dict(), f, indent=2, ensure_ascii=False, default=str)
            
            print(f"\n💾 Detailed results saved to: {output_file}")
        
        return result
        
    except Exception as e:
        logger.error(f"Error processing {file_path}: {e}", exc_info=True)
        return None


def demo_batch(file_paths: List[str], config: ExtractionConfig,
               output_dir: Optional[str] = None):
    """Demo batch extraction."""
    print(f"\n🔄 Batch processing {len(file_paths)} files...")
    
    try:
        results = extract_policies_batch(file_paths, config, output_dir)
        
        # Summary statistics
        successful = sum(1 for r in results if r.success)
        total_time = sum(r.processing_time for r in results if r.processing_time)
        avg_time = total_time / len(results) if results else 0
        
        print(f"\n📊 BATCH SUMMARY:")
        print(f"  Total Files: {len(file_paths)}")
        print(f"  Successful: {successful}")
        print(f"  Failed: {len(results) - successful}")
        print(f"  Success Rate: {successful/len(results)*100:.1f}%")
        print(f"  Total Time: {total_time:.1f}s")
        print(f"  Average Time: {avg_time:.1f}s per file")
        
        # Show details for each file
        for result, file_path in zip(results, file_paths):
            print_extraction_summary(result, file_path)
        
        return results
        
    except Exception as e:
        logger.error(f"Error in batch processing: {e}", exc_info=True)
        return []


def main():
    parser = argparse.ArgumentParser(description="Demo insurance policy extraction")
    parser.add_argument("--file", type=str, help="Single PDF file to process")
    parser.add_argument("--batch", type=str, help="Directory containing PDFs to process")
    parser.add_argument("--samples", type=int, default=3, help="Number of sample files to process")
    parser.add_argument("--output", type=str, help="Output directory for results")
    parser.add_argument("--max-pages", type=int, default=-1, help="Maximum pages to process per file")
    parser.add_argument("--no-ocr", action="store_true", help="Disable OCR")
    parser.add_argument("--no-llm", action="store_true", help="Disable LLM normalization")
    parser.add_argument("--no-tables", action="store_true", help="Disable table extraction")
    parser.add_argument("--no-docling", action="store_true", help="Disable Docling enhanced processing")
    parser.add_argument("--docling-only", action="store_true", help="Use only Docling (no fallback)")
    parser.add_argument("--extraction-method", choices=["pattern", "gemini_vlm", "hybrid"], 
                       default="hybrid", help="Extraction method to use")
    parser.add_argument("--no-smart", action="store_true", help="Disable Gemini smart extraction")
    parser.add_argument("--save-images", action="store_true", help="Save page images")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose logging")
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Create extraction configuration
    config = ExtractionConfig(
        use_ocr=not args.no_ocr,
        use_llm_normalization=not args.no_llm,
        use_table_extraction=not args.no_tables,
        use_docling=not args.no_docling,
        docling_fallback=not args.docling_only,
        use_gemini_smart_extraction=not args.no_smart,
        extraction_method=args.extraction_method,
        max_pages=args.max_pages,
        save_page_images=args.save_images,
        save_intermediate_results=bool(args.output)
    )
    
    print("🚀 Insurance Policy Extraction Demo")
    print("=" * 50)
    
    print(f"Configuration:")
    print(f"  🧠 Extraction Method: {config.extraction_method.upper()}")
    print(f"  🤖 Gemini Smart: {config.use_gemini_smart_extraction}")
    print(f"  📄 Docling Enhanced: {config.use_docling}")
    print(f"  🔄 Docling Fallback: {config.docling_fallback}")
    print(f"  👁️  OCR Enabled: {config.use_ocr}")
    print(f"  🧪 LLM Normalization: {config.use_llm_normalization}")
    print(f"  📊 Table Extraction: {config.use_table_extraction}")
    print(f"  📑 Max Pages: {config.max_pages if config.max_pages > 0 else 'All'}")
    print(f"  💾 Save Images: {config.save_page_images}")
    
    try:
        if args.file:
            # Single file processing
            if not os.path.exists(args.file):
                print(f"❌ File not found: {args.file}")
                return 1
            
            demo_single_file(args.file, config, args.output)
            
        elif args.batch:
            # Batch processing
            if not os.path.exists(args.batch):
                print(f"❌ Directory not found: {args.batch}")
                return 1
            
            pdf_files = []
            for root, dirs, files in os.walk(args.batch):
                for file in files:
                    if file.lower().endswith('.pdf'):
                        pdf_files.append(os.path.join(root, file))
            
            if not pdf_files:
                print(f"❌ No PDF files found in: {args.batch}")
                return 1
            
            # Limit files if specified
            if args.samples > 0:
                pdf_files = pdf_files[:args.samples]
            
            demo_batch(pdf_files, config, args.output)
            
        else:
            # Demo with sample files
            print(f"🔍 Looking for sample policy files...")
            sample_files = find_sample_policies(ROOT_DIR, args.samples)
            
            if not sample_files:
                print("❌ No sample policy files found.")
                print("Please specify --file or --batch arguments.")
                return 1
            
            print(f"Found {len(sample_files)} sample files:")
            for f in sample_files:
                print(f"  • {os.path.relpath(f, ROOT_DIR)}")
            
            demo_batch(sample_files, config, args.output)
        
        print(f"\n✅ Demo completed successfully!")
        
    except KeyboardInterrupt:
        print(f"\n⏹️  Demo interrupted by user")
        return 1
    except Exception as e:
        logger.error(f"Demo failed: {e}", exc_info=True)
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
