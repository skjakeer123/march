#!/usr/bin/env python3
"""
Test script to understand the correct Docling API
"""

def test_basic_docling():
    """Test basic Docling functionality"""
    try:
        from docling.document_converter import DocumentConverter
        print("✅ Basic DocumentConverter import successful")
        
        # Test basic converter initialization
        converter = DocumentConverter()
        print("✅ Basic DocumentConverter initialization successful")
        
    except Exception as e:
        print(f"❌ Basic DocumentConverter failed: {e}")

def test_pdf_options():
    """Test PDF pipeline options"""
    try:
        from docling.datamodel.pipeline_options import PdfPipelineOptions
        print("✅ PdfPipelineOptions import successful")
        
        # Test basic options
        options = PdfPipelineOptions()
        print("✅ Basic PdfPipelineOptions initialization successful")
        print(f"   Available attributes: {dir(options)}")
        
    except Exception as e:
        print(f"❌ PdfPipelineOptions failed: {e}")

def test_format_options():
    """Test format options"""
    try:
        from docling.document_converter import PdfFormatOption
        from docling.datamodel.base_models import InputFormat
        print("✅ Format options import successful")
        
        # Test format option creation
        pdf_option = PdfFormatOption()
        print("✅ Basic PdfFormatOption initialization successful")
        
        # Test with pipeline options
        from docling.datamodel.pipeline_options import PdfPipelineOptions
        pipeline_options = PdfPipelineOptions()
        pdf_option_with_pipeline = PdfFormatOption(pipeline_options=pipeline_options)
        print("✅ PdfFormatOption with pipeline options successful")
        
    except Exception as e:
        print(f"❌ Format options failed: {e}")

def test_ocr_options():
    """Test OCR options specifically"""
    try:
        from docling.datamodel.pipeline_options import PdfPipelineOptions
        
        # Try different OCR configurations
        print("Testing OCR options...")
        
        # Test 1: Basic OCR
        options1 = PdfPipelineOptions(do_ocr=True)
        print("✅ Basic OCR option successful")
        
        # Test 2: OCR with language
        options2 = PdfPipelineOptions(
            do_ocr=True,
            ocr_options={"lang": ["eng"]}
        )
        print("✅ OCR with language successful")
        
        # Test 3: Check what OCR options are available
        basic_options = PdfPipelineOptions()
        if hasattr(basic_options, 'ocr_options'):
            print(f"   OCR options type: {type(basic_options.ocr_options)}")
            if basic_options.ocr_options:
                print(f"   OCR options attributes: {dir(basic_options.ocr_options)}")
        
    except Exception as e:
        print(f"❌ OCR options failed: {e}")
        import traceback
        traceback.print_exc()

def test_simple_conversion():
    """Test simple document conversion"""
    try:
        from docling.document_converter import DocumentConverter
        
        converter = DocumentConverter()
        print("✅ Converter ready for testing")
        
        # We won't actually convert a file here, just test the setup
        
    except Exception as e:
        print(f"❌ Simple conversion setup failed: {e}")

if __name__ == "__main__":
    print("🧪 Testing Docling API")
    print("=" * 50)
    
    test_basic_docling()
    print()
    
    test_pdf_options()
    print()
    
    test_format_options()
    print()
    
    test_ocr_options()
    print()
    
    test_simple_conversion()
    print()
    
    print("🏁 Docling API testing complete")
