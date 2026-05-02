#!/usr/bin/env python3
"""
Test script to understand DoclingDocument structure
"""

def test_docling_document():
    """Test actual document processing to understand the API"""
    try:
        from docling.document_converter import DocumentConverter
        
        converter = DocumentConverter()
        print("✅ Converter initialized")
        
        # Convert a simple document
        test_file = "Term_Policy/AVIVA/64187bb6-0bfc-4e57-a0b3-df3cf049f799.pdf"
        print(f"🔍 Converting: {test_file}")
        
        result = converter.convert(test_file)
        print("✅ Conversion completed")
        
        print(f"📄 Result type: {type(result)}")
        print(f"📄 Result attributes: {dir(result)}")
        
        if hasattr(result, 'document'):
            doc = result.document
            print(f"📄 Document type: {type(doc)}")
            print(f"📄 Document attributes: {[attr for attr in dir(doc) if not attr.startswith('_')]}")
            
            # Check for text content
            if hasattr(doc, 'body'):
                print("✅ Document has 'body' attribute")
                print(f"   Body type: {type(doc.body)}")
                if hasattr(doc.body, 'content'):
                    print(f"   Body content type: {type(doc.body.content)}")
                    print(f"   Body content length: {len(doc.body.content) if doc.body.content else 0}")
            
            if hasattr(doc, 'pages'):
                print(f"✅ Document has 'pages' attribute with {len(doc.pages)} pages")
                
            # Check export methods
            if hasattr(doc, 'export_to_markdown'):
                markdown = doc.export_to_markdown()
                print(f"✅ Exported to markdown: {len(markdown)} characters")
                print(f"   Sample: {markdown[:200]}...")
                
    except Exception as e:
        print(f"❌ Document processing failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("🧪 Testing DoclingDocument API")
    print("=" * 50)
    test_docling_document()
