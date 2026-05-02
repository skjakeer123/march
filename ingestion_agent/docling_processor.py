"""
Docling-enhanced document processing for improved accuracy with complex layouts.
Integrates Docling's advanced parsing capabilities into the insurance extraction pipeline.
"""
import logging
import os
import tempfile
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
import json

from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling_core.types.doc import DoclingDocument, TableItem, TextItem, PictureItem

fromschema import TableData, ExtractionConfig
fromtable_extractor import ExtractedTable

logger = logging.getLogger(__name__)


class DoclingEnhancedProcessor:
    """Enhanced document processor using Docling for improved accuracy."""
    
    def __init__(self, config: Optional[ExtractionConfig] = None):
        self.config = config or ExtractionConfig()
        self.converter = self._initialize_converter()
        
    def _initialize_converter(self) -> DocumentConverter:
        """Initialize Docling document converter with optimized settings."""
        try:
            logger.info("Attempting to initialize basic Docling converter...")
            
            # Try the most basic converter first
            converter = DocumentConverter()
            logger.info("Basic Docling converter initialized successfully")
            return converter
            
        except Exception as e:
            logger.error(f"Error initializing basic Docling converter: {e}")
            
            # If basic fails, try with minimal configuration
            try:
                logger.info("Trying minimal configuration...")
                
                # Minimal PDF options - disable everything that might require models
                pdf_options = PdfPipelineOptions(
                    do_ocr=False,  # Disable OCR completely
                    do_table_structure=False,  # Disable advanced table structure
                    do_picture_classification=False,  # Disable image processing
                    do_picture_description=False,  # Disable image descriptions
                    do_code_enrichment=False,  # Disable code enrichment
                    do_formula_enrichment=False,  # Disable formula enrichment
                    generate_page_images=False,  # Don't generate images
                    generate_table_images=False,  # Don't generate table images
                    generate_picture_images=False  # Don't generate picture images
                )
                
                # Create format options
                format_options = {
                    InputFormat.PDF: PdfFormatOption(pipeline_options=pdf_options)
                }
                
                # Initialize converter with minimal config
                converter = DocumentConverter(format_options=format_options)
                logger.info("Minimal Docling converter initialized successfully")
                return converter
                
            except Exception as minimal_error:
                logger.error(f"Even minimal Docling configuration failed: {minimal_error}")
                raise Exception(f"Unable to initialize Docling: {minimal_error}")
    
    def process_document(self, file_path: str) -> Dict[str, Any]:
        """
        Process document using Docling for enhanced accuracy.
        
        Returns:
            Dict containing structured document data
        """
        try:
            logger.info(f"Processing document with Docling: {os.path.basename(file_path)}")
            
            # Convert document
            result = self.converter.convert(file_path)
            doc = result.document
            
            # Extract structured information
            processed_data = {
                'docling_document': doc,
                'text_content': self._extract_text_content(doc),
                'tables': self._extract_tables(doc),
                'images': self._extract_images(doc),
                'layout_structure': self._analyze_layout_structure(doc),
                'markdown_content': doc.export_to_markdown(),
                'metadata': self._extract_document_metadata(doc),
                'processing_stats': {
                    'total_pages': len(doc.pages),
                    'total_elements': len(doc.main_text),
                    'tables_found': len([item for item in doc.main_text if isinstance(item, TableItem)]),
                    'images_found': len([item for item in doc.main_text if isinstance(item, PictureItem)])
                }
            }
            
            logger.info(f"Docling processing completed: {processed_data['processing_stats']}")
            return processed_data
            
        except Exception as e:
            logger.error(f"Error processing document with Docling: {e}")
            return {
                'error': str(e),
                'text_content': {},
                'tables': [],
                'images': [],
                'layout_structure': {},
                'markdown_content': '',
                'metadata': {},
                'processing_stats': {}
            }
    
    def _extract_text_content(self, doc: DoclingDocument) -> Dict[int, Dict[str, Any]]:
        """Extract text content organized by pages."""
        text_content = {}
        
        try:
            # Try different ways to extract text based on Docling API
            if hasattr(doc, 'pages') and doc.pages:
                for page_num, page in enumerate(doc.pages, 1):
                    page_text = ""
                    text_blocks = []
                    
                    # Try to extract text from page
                    if hasattr(page, 'text') and page.text:
                        page_text = page.text
                    elif hasattr(page, 'content') and page.content:
                        page_text = str(page.content)
                    
                    text_content[page_num] = {
                        'text': page_text.strip(),
                        'char_count': len(page_text.strip()),
                        'text_blocks': text_blocks,
                        'extraction_method': 'docling'
                    }
            
            # If no pages, try to get text from document body
            elif hasattr(doc, 'body') and doc.body:
                if hasattr(doc.body, 'content'):
                    full_text = str(doc.body.content)
                    text_content[1] = {
                        'text': full_text.strip(),
                        'char_count': len(full_text.strip()),
                        'text_blocks': [],
                        'extraction_method': 'docling'
                    }
                
        except Exception as e:
            logger.error(f"Error extracting text content: {e}")
        
        return text_content
    
    def _extract_tables(self, doc: DoclingDocument) -> List[ExtractedTable]:
        """Extract tables with enhanced structure recognition."""
        tables = []
        
        try:
            # Try to find tables in the document structure
            # This is a simplified approach since the API has changed
            if hasattr(doc, 'body') and doc.body and hasattr(doc.body, 'content'):
                # Look for table-like structures in the content
                # For now, return empty list as table extraction needs the correct API
                logger.info("Table extraction from Docling requires API update - returning empty list")
            
            # Alternative: try to extract tables from markdown if available
            if hasattr(doc, 'export_to_markdown'):
                markdown_content = doc.export_to_markdown()
                # Look for markdown tables (basic detection)
                if '|' in markdown_content and '\n' in markdown_content:
                    logger.info("Markdown tables detected but extraction needs implementation")
                    
        except Exception as e:
            logger.error(f"Error extracting tables: {e}")
        
        return tables
    
    def _classify_table_type_from_headers(self, headers: List[str]) -> str:
        """Classify table type based on header content."""
        if not headers:
            return "unknown"
        
        headers_text = " ".join(headers).lower()
        
        # Define classification patterns
        patterns = {
            'benefits': ['benefit', 'coverage', 'limit', 'sum insured', 'room rent'],
            'premium': ['premium', 'amount', 'tax', 'total', 'frequency'],
            'waiting_periods': ['waiting', 'period', 'disease', 'condition', 'months'],
            'exclusions': ['exclusion', 'not covered', 'excluded', 'limitation'],
            'sub_limits': ['sub limit', 'per incident', 'annual limit', 'treatment'],
            'claims': ['claim', 'procedure', 'document', 'tpa', 'settlement']
        }
        
        for table_type, keywords in patterns.items():
            if any(keyword in headers_text for keyword in keywords):
                return table_type
        
        return "general"
    
    def _extract_images(self, doc: DoclingDocument) -> List[Dict[str, Any]]:
        """Extract image information."""
        images = []
        
        try:
            # Simplified image extraction - API needs to be updated
            logger.info("Image extraction from Docling requires API update - returning empty list")
                
        except Exception as e:
            logger.error(f"Error extracting images: {e}")
        
        return images
    
    def _analyze_layout_structure(self, doc: DoclingDocument) -> Dict[str, Any]:
        """Analyze document layout structure."""
        structure = {
            'sections': [],
            'headings': [],
            'paragraphs': [],
            'lists': [],
            'page_structure': {}
        }
        
        try:
            # Simplified layout analysis using available attributes
            if hasattr(doc, 'pages') and doc.pages:
                for page_num, page in enumerate(doc.pages, 1):
                    structure['page_structure'][page_num] = {
                        'elements_count': 1,  # Basic count
                        'has_tables': False,  # Will be updated when API is fixed
                        'has_images': False   # Will be updated when API is fixed
                    }
                
        except Exception as e:
            logger.error(f"Error analyzing layout structure: {e}")
        
        return structure
    
    def _is_heading(self, text: str) -> bool:
        """Determine if text is likely a heading."""
        if len(text) > 100:  # Headings are usually shorter
            return False
        
        # Check for heading patterns
        heading_patterns = [
            text.isupper(),  # ALL CAPS
            text.endswith(':'),  # Ends with colon
            any(word in text.lower() for word in ['section', 'clause', 'part', 'chapter']),
            len(text.split()) <= 10 and text[0].isupper()  # Short and capitalized
        ]
        
        return any(heading_patterns)
    
    def _is_list_item(self, text: str) -> bool:
        """Determine if text is a list item."""
        list_patterns = [
            text.strip().startswith(('•', '-', '*', '○')),
            text.strip().startswith(tuple(f'{i}.' for i in range(1, 100))),
            text.strip().startswith(tuple(f'({i})' for i in range(1, 100))),
            text.strip().startswith(tuple(f'{chr(i)}.' for i in range(ord('a'), ord('z')+1)))
        ]
        
        return any(list_patterns)
    
    def _extract_document_metadata(self, doc: DoclingDocument) -> Dict[str, Any]:
        """Extract document metadata."""
        metadata = {}
        
        try:
            # Extract available metadata
            if hasattr(doc, 'meta') and doc.meta:
                metadata.update(doc.meta)
            
            # Add processing metadata
            metadata.update({
                'total_pages': len(doc.pages),
                'total_elements': len(doc.main_text),
                'processing_method': 'docling'
            })
            
        except Exception as e:
            logger.error(f"Error extracting metadata: {e}")
        
        return metadata
    
    def convert_to_table_data_objects(self, docling_tables: List[ExtractedTable]) -> List[TableData]:
        """Convert Docling tables to our TableData schema."""
        table_data_objects = []
        
        for table in docling_tables:
            table_data = TableData(
                table_type=table.table_type,
                headers=table.headers,
                rows=table.rows,
                page_ref=table.page_number,
                bbox=dict(zip(['x0', 'y0', 'x1', 'y1'], table.bbox)) if table.bbox else None,
                confidence=table.confidence
            )
            table_data_objects.append(table_data)
        
        return table_data_objects
    
    def get_enhanced_text_for_extraction(self, docling_data: Dict[str, Any]) -> str:
        """Get enhanced text content optimized for field extraction."""
        try:
            # Use markdown content as it preserves structure
            markdown_content = docling_data.get('markdown_content', '')
            
            # Also include structured text from pages
            page_texts = []
            text_content = docling_data.get('text_content', {})
            
            for page_num in sorted(text_content.keys()):
                page_data = text_content[page_num]
                page_text = page_data.get('text', '')
                if page_text:
                    page_texts.append(f"=== Page {page_num} ===\n{page_text}")
            
            # Combine markdown and structured text
            combined_text = markdown_content
            if page_texts:
                combined_text += "\n\n" + "\n\n".join(page_texts)
            
            return combined_text
            
        except Exception as e:
            logger.error(f"Error getting enhanced text: {e}")
            return docling_data.get('markdown_content', '')


def process_document_with_docling(file_path: str, config: Optional[ExtractionConfig] = None) -> Dict[str, Any]:
    """
    Main function to process a document using Docling for enhanced accuracy.
    
    Args:
        file_path: Path to the document to process
        config: Extraction configuration
        
    Returns:
        Dict containing processed document data
    """
    processor = DoclingEnhancedProcessor(config)
    return processor.process_document(file_path)
