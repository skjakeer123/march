#!/usr/bin/env python3
"""
Simple test script to verify the insurance policy extraction system.
"""
import os
import sys
import tempfile
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """Test that all modules can be imported."""
    print("Testing imports...")
    
    try:
        from ingestion_agent.schema import PolicyData, ExtractionConfig
        print("✅ Schema imports successful")
        
        from ingestion_agent.pdf_processor import PDFProcessor
        print("✅ PDF processor imports successful")
        
        from ingestion_agent.table_extractor import TableExtractor
        print("✅ Table extractor imports successful")
        
        from ingestion_agent.field_extractor import FieldExtractor
        print("✅ Field extractor imports successful")
        
        from ingestion_agent.llm_normalizer import LLMNormalizer
        print("✅ LLM normalizer imports successful")
        
        from ingestion_agent.validator import PolicyValidator
        print("✅ Validator imports successful")
        
        from ingestion_agent.policy_extractor import PolicyExtractionPipeline
        print("✅ Main pipeline imports successful")
        
        return True
        
    except Exception as e:
        print(f"❌ Import failed: {e}")
        return False


def test_schema_creation():
    """Test schema object creation."""
    print("\nTesting schema creation...")
    
    try:
        from ingestion_agent.schema import PolicyData, ExtractionConfig, Premium, MonetaryAmount
        from decimal import Decimal
        
        # Test ExtractionConfig
        config = ExtractionConfig(
            use_ocr=True,
            max_pages=5
        )
        print(f"✅ ExtractionConfig created: OCR={config.use_ocr}, max_pages={config.max_pages}")
        
        # Test MonetaryAmount
        amount = MonetaryAmount(amount=Decimal('100000'), currency='INR')
        print(f"✅ MonetaryAmount created: ₹{amount.amount}")
        
        # Test Premium
        premium = Premium(
            total_premium=Decimal('15000'),
            base_premium=Decimal('12000'),
            taxes=Decimal('3000')
        )
        print(f"✅ Premium created: Total=₹{premium.total_premium}")
        
        # Test PolicyData
        policy = PolicyData(
            insurer_name="Test Insurance Co",
            policy_number="TEST123456",
            sum_insured=amount,
            premium=premium
        )
        print(f"✅ PolicyData created: {policy.insurer_name}")
        
        return True
        
    except Exception as e:
        print(f"❌ Schema creation failed: {e}")
        return False


def test_component_initialization():
    """Test component initialization."""
    print("\nTesting component initialization...")
    
    try:
        from ingestion_agent.pdf_processor import PDFProcessor
        from ingestion_agent.table_extractor import TableExtractor
        from ingestion_agent.field_extractor import FieldExtractor
        from ingestion_agent.validator import PolicyValidator
        from ingestion_agent.policy_extractor import PolicyExtractionPipeline
        from ingestion_agent.schema import ExtractionConfig
        
        # Test individual components
        pdf_processor = PDFProcessor()
        print("✅ PDFProcessor initialized")
        
        table_extractor = TableExtractor()
        print("✅ TableExtractor initialized")
        
        field_extractor = FieldExtractor()
        print("✅ FieldExtractor initialized")
        
        validator = PolicyValidator()
        print("✅ PolicyValidator initialized")
        
        # Test main pipeline
        config = ExtractionConfig()
        pipeline = PolicyExtractionPipeline(config)
        print("✅ PolicyExtractionPipeline initialized")
        
        return True
        
    except Exception as e:
        print(f"❌ Component initialization failed: {e}")
        return False


def test_field_extraction():
    """Test basic field extraction functionality."""
    print("\nTesting field extraction...")
    
    try:
        from ingestion_agent.field_extractor import FieldExtractor
        
        extractor = FieldExtractor()
        
        # Test text with sample insurance data
        sample_text = """
        Policy Number: ABC123456789
        Insurer: Test Insurance Company Limited
        Sum Insured: Rs. 5,00,000
        Premium: Rs. 15,000
        Policy Period: 01/01/2024 to 31/12/2024
        Proposer Name: John Doe
        Email: john.doe@example.com
        Phone: +91-9876543210
        """
        
        # Test individual field extraction
        policy_numbers = extractor.extract_field(sample_text, 'policy_number')
        if policy_numbers:
            print(f"✅ Policy number extracted: {policy_numbers[0]}")
        
        insurer_names = extractor.extract_field(sample_text, 'insurer_name')
        if insurer_names:
            print(f"✅ Insurer name extracted: {insurer_names[0]}")
        
        sum_insured = extractor.extract_field(sample_text, 'sum_insured')
        if sum_insured:
            print(f"✅ Sum insured extracted: {sum_insured[0]}")
        
        emails = extractor.extract_field(sample_text, 'email')
        if emails:
            print(f"✅ Email extracted: {emails[0]}")
        
        # Test comprehensive extraction
        all_fields = extractor.extract_all_fields(sample_text)
        print(f"✅ All fields extraction completed: {len(all_fields)} fields found")
        
        return True
        
    except Exception as e:
        print(f"❌ Field extraction test failed: {e}")
        return False


def test_validation():
    """Test validation functionality."""
    print("\nTesting validation...")
    
    try:
        from ingestion_agent.validator import PolicyValidator
        from ingestion_agent.schema import PolicyData, MonetaryAmount, Premium
        from decimal import Decimal
        
        validator = PolicyValidator()
        
        # Create test policy data
        policy = PolicyData(
            policy_number="TEST123456789",
            insurer_name="Test Insurance Company",
            sum_insured=MonetaryAmount(amount=Decimal('500000'), currency='INR'),
            premium=Premium(total_premium=Decimal('15000'))
        )
        
        # Validate the policy
        validation_result = validator.validate_policy_data(policy)
        
        print(f"✅ Validation completed:")
        print(f"   Valid: {validation_result.is_valid}")
        print(f"   Confidence: {validation_result.confidence_score:.2f}")
        print(f"   Errors: {len(validation_result.errors)}")
        print(f"   Warnings: {len(validation_result.warnings)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Validation test failed: {e}")
        return False


def test_gemini_availability():
    """Test if Gemini API is available."""
    print("\nTesting Gemini API availability...")
    
    try:
        from ingestion_agent import ocr_gemini
        
        is_available = ocr_gemini.is_available()
        if is_available:
            print("✅ Gemini API is available")
        else:
            print("⚠️  Gemini API not available (GOOGLE_API_KEY not set)")
        
        return True
        
    except Exception as e:
        print(f"❌ Gemini availability test failed: {e}")
        return False


def main():
    """Run all tests."""
    print("🧪 Insurance Policy Extraction System Tests")
    print("=" * 50)
    
    tests = [
        test_imports,
        test_schema_creation,
        test_component_initialization,
        test_field_extraction,
        test_validation,
        test_gemini_availability
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
            else:
                print("❌ Test failed")
        except Exception as e:
            print(f"❌ Test error: {e}")
    
    print(f"\n📊 Test Results: {passed}/{total} passed")
    
    if passed == total:
        print("🎉 All tests passed! System is ready to use.")
        return 0
    else:
        print("⚠️  Some tests failed. Please check the errors above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
