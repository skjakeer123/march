"""
End-to-end insurance policy extraction pipeline.
Orchestrates all extraction components for comprehensive policy data extraction.
"""
import os
import logging
import time
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
import json

fromschema import (
    PolicyData, ExtractionResult, ExtractionConfig, ExtractionMetadata,
    TableData, DocumentType
)
frompdf_processor import PDFProcessor, preprocess_pdf
fromtable_extractor import TableExtractor, extract_tables_from_pdf
fromfield_extractor import FieldExtractor, extract_fields_from_document
fromllm_normalizer import LLMNormalizer, normalize_with_llm
fromvalidator import PolicyValidator, validate_policy
fromdocling_processor import DoclingEnhancedProcessor, process_document_with_docling
fromsmart_extractor import GeminiSmartExtractor, extract_with_gemini_vlm, extract_with_hybrid_methods
from import ocr_gemini

logger = logging.getLogger(__name__)


class PolicyExtractionPipeline:
    """End-to-end pipeline for extracting structured data from insurance policy documents."""
    
    def __init__(self, config: Optional[ExtractionConfig] = None):
        self.config = config or ExtractionConfig()
        
        # Initialize components
        self.pdf_processor = PDFProcessor(render_dpi=self.config.image_dpi)
        self.table_extractor = TableExtractor()
        self.field_extractor = FieldExtractor()
        self.validator = PolicyValidator()
        
        # Initialize Docling processor if enabled
        if self.config.use_docling:
            try:
                self.docling_processor = DoclingEnhancedProcessor(self.config)
                logger.info("Docling processor initialized successfully")
            except Exception as e:
                logger.warning(f"Failed to initialize Docling processor: {e}")
                self.docling_processor = None
                if not self.config.docling_fallback:
                    raise
        else:
            self.docling_processor = None
        
        if self.config.use_llm_normalization and ocr_gemini.is_available():
            self.llm_normalizer = LLMNormalizer(self.config)
        else:
            self.llm_normalizer = None
            
        # Initialize smart extractor if enabled
        if self.config.use_gemini_smart_extraction and ocr_gemini.is_available():
            try:
                self.smart_extractor = GeminiSmartExtractor(self.config)
                logger.info("Gemini smart extractor initialized successfully")
            except Exception as e:
                logger.warning(f"Failed to initialize smart extractor: {e}")
                self.smart_extractor = None
        else:
            self.smart_extractor = None
            
        # Processing statistics
        self.stats = {
            'processed_documents': 0,
            'successful_extractions': 0,
            'failed_extractions': 0,
            'total_processing_time': 0.0
        }
    
    def extract_policy_data(self, file_path: str, 
                          output_dir: Optional[str] = None) -> ExtractionResult:
        """
        Extract structured policy data from a PDF file.
        
        Args:
            file_path: Path to the PDF file
            output_dir: Optional directory to save intermediate results
            
        Returns:
            ExtractionResult containing policy data and metadata
        """
        start_time = time.time()
        
        try:
            logger.info(f"Starting extraction for {file_path}")
            
            # Check if we should use Docling for enhanced processing
            use_docling = self.docling_processor is not None and self.config.use_docling
            
            if use_docling:
                logger.info("Using Docling for enhanced document processing")
                docling_data, pdf_analysis, text_data, tables_data = self._process_with_docling(file_path)
            else:
                logger.info("Using standard processing pipeline")
                # Step 1: PDF preprocessing and type detection
                logger.info("Step 1: Preprocessing PDF")
                pdf_analysis = self._preprocess_document(file_path)
                
                if not pdf_analysis or pdf_analysis.get('pdf_info', {}).get('total_pages', 0) == 0:
                    return ExtractionResult(
                        success=False,
                        errors=["Failed to analyze PDF structure"],
                        processing_time=time.time() - start_time
                    )
                
                # Step 2: Text extraction (vector + OCR as needed)
                logger.info("Step 2: Extracting text")
                text_data = self._extract_text_content(file_path, pdf_analysis)
                
                # Step 3: Table extraction
                logger.info("Step 3: Extracting tables")
                tables_data = self._extract_tables(file_path, pdf_analysis)
                
                docling_data = None
            
            # Step 4: Field extraction using intelligent methods
            logger.info("Step 4: Extracting structured fields")
            
            # Choose extraction method based on configuration
            if self.config.extraction_method == "gemini_vlm" and self.smart_extractor:
                logger.info("Using Gemini VLM smart extraction")
                extracted_fields = self._extract_with_smart_extractor(file_path)
            elif self.config.extraction_method == "hybrid" and self.smart_extractor:
                logger.info("Using hybrid smart extraction")
                extracted_fields = self._extract_with_hybrid_methods(file_path, docling_data, text_data, tables_data)
            elif use_docling and docling_data:
                logger.info("Using Docling-enhanced extraction")
                extracted_fields = self._extract_structured_fields_with_docling(docling_data, tables_data)
            else:
                logger.info("Using pattern-based extraction")
                extracted_fields = self._extract_structured_fields(text_data, tables_data)
            
            # Step 5: LLM normalization and gap-filling
            if self.llm_normalizer and self.config.use_llm_normalization:
                logger.info("Step 5: LLM normalization")
                extracted_fields = self._normalize_with_llm(extracted_fields, text_data)
            
            # Step 6: Create PolicyData object
            logger.info("Step 6: Creating policy data structure")
            policy_data = self._create_policy_data(extracted_fields, pdf_analysis, file_path)
            
            # Step 7: Validation and confidence scoring
            logger.info("Step 7: Validating extracted data")
            validation_result = self._validate_extracted_data(policy_data)
            
            # Step 8: Save intermediate results if requested
            if output_dir and self.config.save_intermediate_results:
                self._save_intermediate_results(file_path, output_dir, {
                    'pdf_analysis': pdf_analysis,
                    'text_data': text_data,
                    'tables_data': tables_data,
                    'extracted_fields': extracted_fields,
                    'policy_data': policy_data.dict(),
                    'validation': validation_result.__dict__
                })
            
            processing_time = time.time() - start_time
            
            # Update statistics
            self.stats['processed_documents'] += 1
            self.stats['total_processing_time'] += processing_time
            
            if validation_result.is_valid:
                self.stats['successful_extractions'] += 1
                logger.info(f"Successfully extracted policy data (confidence: {validation_result.confidence_score:.2f})")
            else:
                self.stats['failed_extractions'] += 1
                logger.warning(f"Extraction completed with validation issues")
            
            return ExtractionResult(
                success=validation_result.is_valid,
                policy_data=policy_data,
                errors=validation_result.errors,
                warnings=validation_result.warnings,
                processing_time=processing_time
            )
            
        except Exception as e:
            processing_time = time.time() - start_time
            error_msg = f"Extraction failed for {file_path}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            
            self.stats['processed_documents'] += 1
            self.stats['failed_extractions'] += 1
            self.stats['total_processing_time'] += processing_time
            
            return ExtractionResult(
                success=False,
                errors=[error_msg],
                processing_time=processing_time
            )
    
    def _preprocess_document(self, file_path: str) -> Dict[str, Any]:
        """Preprocess PDF and analyze structure."""
        try:
            config = {
                'render_dpi': self.config.image_dpi,
                'max_pages': self.config.max_pages
            }
            return preprocess_pdf(file_path, config)
        except Exception as e:
            logger.error(f"Error preprocessing document: {e}")
            return {}
    
    def _extract_text_content(self, file_path: str, pdf_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Extract text content using appropriate method based on PDF type."""
        text_data = {
            'pages': {},
            'full_text': '',
            'extraction_methods': {}
        }
        
        try:
            pdf_info = pdf_analysis.get('pdf_info', {})
            is_scanned = pdf_info.get('is_scanned', True)
            total_pages = pdf_info.get('total_pages', 0)
            
            if total_pages == 0:
                return text_data
            
            max_pages = min(total_pages, self.config.max_pages) if self.config.max_pages > 0 else total_pages
            pages_to_process = list(range(1, max_pages + 1))
            
            if not is_scanned:
                # Vector PDF - use direct text extraction
                vector_data = self.pdf_processor.extract_vector_text(file_path, pages_to_process)
                
                for page_num, data in vector_data.items():
                    text_data['pages'][page_num] = data['text']
                    text_data['extraction_methods'][page_num] = 'vector'
                    
                    # Check if OCR is still needed for poor extraction
                    if len(data['text']) < 50 and self.config.use_ocr:
                        ocr_text = self._perform_ocr(file_path, [page_num])
                        if page_num in ocr_text and len(ocr_text[page_num]) > len(data['text']):
                            text_data['pages'][page_num] = ocr_text[page_num]
                            text_data['extraction_methods'][page_num] = 'vector+ocr'
            else:
                # Scanned PDF - use OCR
                if self.config.use_ocr:
                    ocr_data = self._perform_ocr(file_path, pages_to_process)
                    for page_num, text in ocr_data.items():
                        text_data['pages'][page_num] = text
                        text_data['extraction_methods'][page_num] = 'ocr'
            
            # Combine all text
            text_data['full_text'] = '\n\n'.join(
                f"=== Page {page_num} ===\n{text}" 
                for page_num, text in sorted(text_data['pages'].items())
            )
            
        except Exception as e:
            logger.error(f"Error extracting text content: {e}")
        
        return text_data
    
    def _perform_ocr(self, file_path: str, page_numbers: List[int]) -> Dict[int, str]:
        """Perform OCR on specified pages."""
        ocr_results = {}
        
        try:
            if self.config.use_gemini_ocr and ocr_gemini.is_available():
                # Use Gemini OCR
                ocr_results = ocr_gemini.ocr_pages_with_gemini(
                    file_path, 
                    page_numbers, 
                    model_name=self.config.gemini_model
                )
            else:
                # Fallback: render images for other OCR engines
                images = self.pdf_processor.render_pages_to_images(file_path, page_numbers)
                
                # Placeholder for other OCR engines (PaddleOCR, Tesseract, etc.)
                for page_num, image in images.items():
                    # This would integrate with other OCR engines
                    ocr_results[page_num] = f"[OCR placeholder for page {page_num}]"
                    
        except Exception as e:
            logger.error(f"Error performing OCR: {e}")
        
        return ocr_results
    
    def _extract_tables(self, file_path: str, pdf_analysis: Dict[str, Any]) -> List[TableData]:
        """Extract tables from the document."""
        tables_data = []
        
        try:
            if not self.config.use_table_extraction:
                return tables_data
            
            # Extract tables using the table extractor
            config = {'max_pages': self.config.max_pages}
            extracted_tables = extract_tables_from_pdf(file_path, config)
            
            # Convert to TableData objects
            for page_num, page_tables in extracted_tables.items():
                for table in page_tables:
                    table_data = TableData(
                        table_type=table.table_type,
                        headers=table.headers,
                        rows=table.rows,
                        page_ref=page_num,
                        bbox=table.bbox,
                        confidence=table.confidence
                    )
                    tables_data.append(table_data)
                    
        except Exception as e:
            logger.error(f"Error extracting tables: {e}")
        
        return tables_data
    
    def _extract_structured_fields(self, text_data: Dict[str, Any], 
                                 tables_data: List[TableData]) -> Dict[str, Any]:
        """Extract structured fields using rules and patterns."""
        try:
            full_text = text_data.get('full_text', '')
            return extract_fields_from_document(full_text, tables_data)
        except Exception as e:
            logger.error(f"Error extracting structured fields: {e}")
            return {}
    
    def _normalize_with_llm(self, extracted_fields: Dict[str, Any], 
                          text_data: Dict[str, Any]) -> Dict[str, Any]:
        """Apply LLM normalization to extracted fields."""
        try:
            full_text = text_data.get('full_text', '')
            return normalize_with_llm(extracted_fields, full_text, self.config)
        except Exception as e:
            logger.error(f"Error in LLM normalization: {e}")
            return extracted_fields
    
    def _create_policy_data(self, extracted_fields: Dict[str, Any], 
                          pdf_analysis: Dict[str, Any], file_path: str) -> PolicyData:
        """Create PolicyData object from extracted fields."""
        try:
            # Add document metadata
            pdf_info = pdf_analysis.get('pdf_info', {})
            
            policy_dict = {
                'source_path': file_path,
                'total_pages': pdf_info.get('total_pages'),
                'is_scanned': pdf_info.get('is_scanned'),
                'document_type': self._detect_document_type(file_path, extracted_fields),
                **extracted_fields
            }
            
            # Clean None values and create PolicyData
            clean_dict = {k: v for k, v in policy_dict.items() if v is not None}
            return PolicyData(**clean_dict)
            
        except Exception as e:
            logger.error(f"Error creating policy data: {e}")
            # Return minimal PolicyData
            return PolicyData(
                source_path=file_path,
                extraction_metadata=ExtractionMetadata(
                    errors=[f"Error creating policy data: {str(e)}"]
                )
            )
    
    def _detect_document_type(self, file_path: str, extracted_fields: Dict[str, Any]) -> DocumentType:
        """Detect document type based on filename and content."""
        filename = os.path.basename(file_path).lower()
        
        if any(word in filename for word in ['brochure', 'leaflet', 'flyer']):
            return DocumentType.BROCHURE
        elif any(word in filename for word in ['policy', 'wording', 'terms']):
            return DocumentType.POLICY_WORDING
        elif any(word in filename for word in ['schedule', 'certificate']):
            return DocumentType.POLICY_SCHEDULE
        elif any(word in filename for word in ['proposal', 'application']):
            return DocumentType.PROPOSAL_FORM
        elif any(word in filename for word in ['claim']):
            return DocumentType.CLAIM_FORM
        else:
            return DocumentType.OTHER
    
    def _validate_extracted_data(self, policy_data: PolicyData):
        """Validate extracted policy data."""
        try:
            return validate_policy(policy_data, policy_data.extraction_metadata)
        except Exception as e:
            logger.error(f"Error validating policy data: {e}")
            # Return failed validation
            fromvalidator import OverallValidation
            return OverallValidation(
                is_valid=False,
                confidence_score=0.0,
                field_results={},
                errors=[f"Validation error: {str(e)}"],
                warnings=[],
                business_rule_violations=[]
            )
    
    def _save_intermediate_results(self, file_path: str, output_dir: str, 
                                 results: Dict[str, Any]):
        """Save intermediate processing results."""
        try:
            os.makedirs(output_dir, exist_ok=True)
            
            # Create output filename based on input file
            base_name = Path(file_path).stem
            output_file = os.path.join(output_dir, f"{base_name}_extraction_results.json")
            
            # Serialize results
            serializable_results = self._make_serializable(results)
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(serializable_results, f, indent=2, ensure_ascii=False, default=str)
                
            logger.info(f"Saved intermediate results to {output_file}")
            
        except Exception as e:
            logger.error(f"Error saving intermediate results: {e}")
    
    def _make_serializable(self, obj: Any) -> Any:
        """Make object JSON serializable."""
        if hasattr(obj, 'dict'):
            return obj.dict()
        elif hasattr(obj, '__dict__'):
            return {k: self._make_serializable(v) for k, v in obj.__dict__.items()}
        elif isinstance(obj, dict):
            return {k: self._make_serializable(v) for k, v in obj.items()}
        elif isinstance(obj, (list, tuple)):
            return [self._make_serializable(item) for item in obj]
        else:
            return obj
    
    def extract_batch(self, file_paths: List[str], 
                     output_dir: Optional[str] = None) -> List[ExtractionResult]:
        """
        Extract policy data from multiple files.
        
        Args:
            file_paths: List of PDF file paths
            output_dir: Optional directory to save results
            
        Returns:
            List of ExtractionResult objects
        """
        results = []
        
        logger.info(f"Starting batch extraction for {len(file_paths)} files")
        
        for i, file_path in enumerate(file_paths, 1):
            logger.info(f"Processing file {i}/{len(file_paths)}: {file_path}")
            
            try:
                result = self.extract_policy_data(file_path, output_dir)
                results.append(result)
                
                if result.success:
                    logger.info(f"✓ Successfully processed {file_path}")
                else:
                    logger.warning(f"⚠ Issues with {file_path}: {'; '.join(result.errors)}")
                    
            except Exception as e:
                logger.error(f"✗ Failed to process {file_path}: {e}")
                results.append(ExtractionResult(
                    success=False,
                    errors=[f"Processing failed: {str(e)}"]
                ))
        
        # Log batch statistics
        successful = sum(1 for r in results if r.success)
        logger.info(f"Batch extraction completed: {successful}/{len(file_paths)} successful")
        
        return results
    
    def get_processing_stats(self) -> Dict[str, Any]:
        """Get processing statistics."""
        stats = self.stats.copy()
        if stats['processed_documents'] > 0:
            stats['average_processing_time'] = stats['total_processing_time'] / stats['processed_documents']
            stats['success_rate'] = stats['successful_extractions'] / stats['processed_documents']
        else:
            stats['average_processing_time'] = 0.0
            stats['success_rate'] = 0.0
        
        return stats
    
    def _process_with_docling(self, file_path: str) -> Tuple[Dict[str, Any], Dict[str, Any], Dict[str, Any], List[Any]]:
        """
        Process document using Docling for enhanced accuracy.
        
        Returns:
            Tuple of (docling_data, pdf_analysis, text_data, tables_data)
        """
        try:
            # Process with Docling
            docling_data = self.docling_processor.process_document(file_path)
            
            if 'error' in docling_data:
                raise Exception(f"Docling processing failed: {docling_data['error']}")
            
            # Create compatible pdf_analysis structure
            stats = docling_data.get('processing_stats', {})
            pdf_analysis = {
                'file_path': file_path,
                'pdf_info': {
                    'total_pages': stats.get('total_pages', 0),
                    'is_scanned': False,  # Docling handles both types seamlessly
                    'pdf_type': 'docling_processed'
                },
                'metadata': docling_data.get('metadata', {}),
                'processing_notes': ['Processed with Docling for enhanced accuracy']
            }
            
            # Convert text content to compatible format
            text_data = {
                'pages': {},
                'full_text': docling_data.get('markdown_content', ''),
                'extraction_methods': {},
                'enhanced_text': self.docling_processor.get_enhanced_text_for_extraction(docling_data)
            }
            
            # Convert text content
            docling_text_content = docling_data.get('text_content', {})
            for page_num, page_data in docling_text_content.items():
                text_data['pages'][page_num] = page_data.get('text', '')
                text_data['extraction_methods'][page_num] = 'docling'
            
            # Convert tables to compatible format
            docling_tables = docling_data.get('tables', [])
            tables_data = self.docling_processor.convert_to_table_data_objects(docling_tables)
            
            logger.info(f"Docling processing completed: {len(tables_data)} tables, {len(text_data['pages'])} pages")
            
            return docling_data, pdf_analysis, text_data, tables_data
            
        except Exception as e:
            logger.error(f"Docling processing failed: {e}")
            
            if not self.config.docling_fallback:
                raise
            
            # Fallback to standard processing
            logger.info("Falling back to standard processing pipeline")
            pdf_analysis = self._preprocess_document(file_path)
            text_data = self._extract_text_content(file_path, pdf_analysis)
            tables_data = self._extract_tables(file_path, pdf_analysis)
            
            return {}, pdf_analysis, text_data, tables_data
    
    def _extract_structured_fields_with_docling(self, docling_data: Dict[str, Any], 
                                              tables_data: List[Any]) -> Dict[str, Any]:
        """Extract structured fields using enhanced Docling text."""
        try:
            # Use enhanced text from Docling
            enhanced_text = self.docling_processor.get_enhanced_text_for_extraction(docling_data)
            
            # Extract fields using the enhanced text
            extracted_fields = extract_fields_from_document(enhanced_text, tables_data)
            
            # Add Docling-specific metadata
            extracted_fields['extraction_metadata'] = {
                'primary_method': 'docling_enhanced',
                'docling_stats': docling_data.get('processing_stats', {}),
                'layout_structure': docling_data.get('layout_structure', {}),
                'images_found': len(docling_data.get('images', []))
            }
            
            return extracted_fields
            
        except Exception as e:
            logger.error(f"Error in Docling-enhanced field extraction: {e}")
            # Fallback to standard extraction
            markdown_text = docling_data.get('markdown_content', '')
            return extract_fields_from_document(markdown_text, tables_data)
    
    def _extract_with_smart_extractor(self, file_path: str) -> Dict[str, Any]:
        """Extract fields using Gemini VLM smart extraction."""
        try:
            if not self.smart_extractor:
                raise Exception("Smart extractor not available")
            
            # Extract using Gemini VLM
            pages_limit = self.config.max_pages if self.config.max_pages > 0 else -1
            smart_data = self.smart_extractor.extract_policy_data(file_path, pages_limit)
            
            if not smart_data:
                raise Exception("No data extracted by smart extractor")
            
            # Add extraction metadata
            smart_data['extraction_metadata'] = {
                'primary_method': 'gemini_vlm_smart',
                'confidence_score': smart_data.get('confidence_score', 0.8),
                'model_used': self.config.gemini_model
            }
            
            return smart_data
            
        except Exception as e:
            logger.error(f"Smart extraction failed: {e}")
            # Fallback to pattern-based
            return {"extraction_error": str(e)}
    
    def _extract_with_hybrid_methods(self, file_path: str, docling_data: Dict, 
                                   text_data: Dict, tables_data: List) -> Dict[str, Any]:
        """Extract using hybrid approach combining multiple methods."""
        try:
            results = {}
            
            # Method 1: Try Gemini VLM first
            if self.smart_extractor:
                try:
                    pages_limit = self.config.max_pages if self.config.max_pages > 0 else -1
                    gemini_result = self.smart_extractor.extract_policy_data(file_path, pages_limit)
                    if gemini_result and not gemini_result.get('extraction_error'):
                        results['gemini_vlm'] = gemini_result
                        logger.info("Gemini VLM extraction successful")
                except Exception as e:
                    logger.warning(f"Gemini VLM extraction failed: {e}")
            
            # Method 2: Try Docling if available
            if docling_data:
                try:
                    docling_result = self._extract_structured_fields_with_docling(docling_data, tables_data)
                    if docling_result:
                        results['docling'] = docling_result
                        logger.info("Docling extraction successful")
                except Exception as e:
                    logger.warning(f"Docling extraction failed: {e}")
            
            # Method 3: Pattern-based fallback
            try:
                pattern_result = self._extract_structured_fields(text_data, tables_data)
                if pattern_result:
                    results['pattern_based'] = pattern_result
                    logger.info("Pattern-based extraction successful")
            except Exception as e:
                logger.warning(f"Pattern-based extraction failed: {e}")
            
            # Combine results with priority: Gemini > Docling > Pattern
            final_result = self._combine_hybrid_results(results)
            
            # Add metadata
            final_result['extraction_metadata'] = {
                'primary_method': 'hybrid',
                'methods_used': list(results.keys()),
                'total_methods': len(results)
            }
            
            return final_result
            
        except Exception as e:
            logger.error(f"Hybrid extraction failed: {e}")
            return {"extraction_error": str(e)}
    
    def _combine_hybrid_results(self, results: Dict[str, Dict]) -> Dict[str, Any]:
        """Combine results from multiple extraction methods with priority."""
        
        # Priority order
        methods_priority = ['gemini_vlm', 'docling', 'pattern_based']
        
        combined = {}
        
        for method in methods_priority:
            if method in results and results[method]:
                method_data = results[method]
                
                # For each field, use the first non-empty value found
                for key, value in method_data.items():
                    if key not in combined or not combined[key]:
                        if value and value != "null" and value != "":
                            combined[key] = value
        
        # Add information about which methods contributed
        combined['hybrid_sources'] = {
            method: bool(results.get(method))
            for method in methods_priority
        }
        
        return combined


def extract_policy_from_pdf(file_path: str, config: Optional[ExtractionConfig] = None, 
                          output_dir: Optional[str] = None) -> ExtractionResult:
    """
    Main function to extract policy data from a PDF file.
    
    Args:
        file_path: Path to the PDF file
        config: Extraction configuration
        output_dir: Optional directory to save intermediate results
        
    Returns:
        ExtractionResult containing policy data and metadata
    """
    pipeline = PolicyExtractionPipeline(config)
    return pipeline.extract_policy_data(file_path, output_dir)


def extract_policies_batch(file_paths: List[str], config: Optional[ExtractionConfig] = None,
                         output_dir: Optional[str] = None) -> List[ExtractionResult]:
    """
    Extract policy data from multiple PDF files.
    
    Args:
        file_paths: List of PDF file paths
        config: Extraction configuration
        output_dir: Optional directory to save results
        
    Returns:
        List of ExtractionResult objects
    """
    pipeline = PolicyExtractionPipeline(config)
    return pipeline.extract_batch(file_paths, output_dir)
