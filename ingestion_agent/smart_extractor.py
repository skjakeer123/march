"""
Advanced Smart Extraction using Gemini VLM and other AI methods.
Replaces pattern-based field recognition with intelligent document understanding.
"""
import logging
import json
import os
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
import base64
from io import BytesIO

# Load environment variables fromenv file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv not installed, rely on system env vars

import google.generativeai as genai
from PIL import Image
import pypdfium2 as pdfium

fromschema import PolicyData, ExtractionConfig, MonetaryAmount, Premium, InsuredMember
from import ocr_gemini

logger = logging.getLogger(__name__)


class GeminiSmartExtractor:
    """Advanced extraction using Gemini VLM for intelligent document understanding."""
    
    def __init__(self, config: Optional[ExtractionConfig] = None):
        self.config = config or ExtractionConfig()
        self.model_name = self.config.gemini_model
        self.model = None
        self._initialize_model()
    
    def _initialize_model(self):
        """Initialize Gemini model."""
        try:
            if not ocr_gemini.is_available():
                raise RuntimeError("Gemini API key not available")
            
            self.model = ocr_gemini._init_model(sckself.model_name)
            logger.info(f"Gemini model {self.model_name} initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Gemini model: {e}")
            self.model = None
    
    def extract_policy_data(self, file_path: str, pages_limit: int = -1) -> Dict[str, Any]:
        """
        Extract comprehensive policy data using Gemini VLM.
        
        Args:
            file_path: Path to PDF file
            pages_limit: Maximum pages to process
            
        Returns:
            Extracted policy data
        """
        if not self.model:
            logger.error("Gemini model not available")
            return {}
        
        try:
            logger.info(f"Starting Gemini smart extraction for {os.path.basename(file_path)}")
            
            # Render PDF pages as images
            pdf_images = self._render_pdf_pages(file_path, pages_limit)
            
            if not pdf_images:
                logger.error("No pages could be rendered")
                return {}
            
            # Extract structured data using different prompting strategies
            extraction_results = {}
            
            # Method 1: Comprehensive structured extraction
            extraction_results['structured'] = self._extract_structured_data(pdf_images)
            
            # Method 2: Table-specific extraction
            extraction_results['tables'] = self._extract_tables_data(pdf_images)
            
            # Method 3: Key-value pair extraction
            extraction_results['key_values'] = self._extract_key_value_pairs(pdf_images)
            
            # Method 4: Document classification and metadata
            extraction_results['metadata'] = self._extract_document_metadata(pdf_images[0])
            
            # Combine and normalize results
            final_data = self._combine_extraction_results(extraction_results)
            
            logger.info(f"Gemini extraction completed: {len(final_data)} fields extracted")
            return final_data
            
        except Exception as e:
            logger.error(f"Gemini extraction failed: {e}")
            return {}
    
    def _render_pdf_pages(self, file_path: str, pages_limit: int) -> List[Image.Image]:
        """Render PDF pages as high-quality images for VLM processing."""
        try:
            pdf = pdfium.PdfDocument(file_path)
            images = []
            
            # If pages_limit is -1 or 0, process all pages
            total_pages = len(pdf)
            max_pages = total_pages if pages_limit <= 0 else min(total_pages, pages_limit)
            
            logger.info(f"Processing {max_pages} out of {total_pages} pages")
            
            for page_num in range(max_pages):
                page = pdf[page_num]
                # High resolution for better VLM understanding
                pil_image = page.render(scale=3.0).to_pil()
                if pil_image.mode != "RGB":
                    pil_image = pil_image.convert("RGB")
                images.append(pil_image)
                
            logger.info(f"Rendered {len(images)} pages for VLM processing")
            return images
            
        except Exception as e:
            logger.error(f"Error rendering PDF pages: {e}")
            return []
    
    def _extract_structured_data(self, images: List[Image.Image]) -> Dict[str, Any]:
        """Extract structured policy data using comprehensive prompting."""
        
        extraction_prompt = """
        You are an expert insurance document analyst. Analyze this insurance policy document and extract the following information in JSON format:

        {
            "policy_number": "string or null",
            "insurer_name": "string or null", 
            "product_name": "string or null",
            "uin": "string or null",
            "document_type": "health_policy|term_policy|motor_policy|other",
            "policy_holder_name": "string or null",
            "sum_insured": {
                "amount": "number or null",
                "currency": "string",
                "per": "individual|family|null"
            },
            "premium": {
                "base_premium": "number or null",
                "taxes": "number or null", 
                "total_premium": "number or null",
                "frequency": "Annual|Monthly|Quarterly|null",
                "currency": "string"
            },
            "policy_period": {
                "start_date": "string or null",
                "end_date": "string or null", 
                "duration_years": "number or null"
            },
            "insured_members": [
                {
                    "name": "string",
                    "relationship": "string", 
                    "age": "number or null",
                    "gender": "string or null"
                }
            ],
            "benefits": [
                {
                    "benefit_name": "string",
                    "coverage_amount": "number or null",
                    "description": "string or null"
                }
            ],
            "exclusions": ["list of exclusion strings"],
            "waiting_periods": [
                {
                    "condition": "string",
                    "period_months": "number"
                }
            ],
            "deductible": "number or null",
            "copay": "string or null",
            "room_rent_limit": "string or null",
            "confidence_score": "number between 0-1"
        }

        Instructions:
        - Extract only information that is clearly visible in the document
        - Use null for any field that cannot be found or is unclear
        - For monetary amounts, extract only the numeric value
        - Be precise with dates (use YYYY-MM-DD format if possible)
        - Provide a confidence score based on document clarity
        - Focus on accuracy over completeness
        """
        
        try:
            # Use the first page for comprehensive extraction
            response = self.model.generate_content([extraction_prompt, images[0]])
            
            if not response.text:
                return {}
            
            # Try to parse JSON response
            try:
                # Clean the response text
                json_text = response.text.strip()
                if json_text.startswith('```json'):
                    json_text = json_text[7:]
                if json_text.endswith('```'):
                    json_text = json_text[:-3]
                
                extracted_data = json.loads(json_text)
                logger.info("Successfully extracted structured data with Gemini VLM")
                return extracted_data
                
            except json.JSONDecodeError as e:
                logger.warning(f"Failed to parse JSON response: {e}")
                # Return raw text for manual processing
                return {"raw_response": response.text}
                
        except Exception as e:
            logger.error(f"Structured extraction failed: {e}")
            return {}
    
    def _extract_tables_data(self, images: List[Image.Image]) -> List[Dict[str, Any]]:
        """Extract table data using table-specific prompting."""
        
        table_prompt = """
        Analyze this document page and extract all tables in JSON format. For each table found:

        {
            "tables": [
                {
                    "table_type": "benefits|premium|exclusions|waiting_periods|general",
                    "headers": ["list of column headers"],
                    "rows": [["row1_col1", "row1_col2", ...], ["row2_col1", "row2_col2", ...]],
                    "page_number": "number",
                    "table_title": "string or null",
                    "confidence": "number between 0-1"
                }
            ]
        }

        Instructions:
        - Extract all visible tables, even partial ones
        - Preserve the exact text from cells
        - Classify table type based on content
        - Use null for empty cells
        - Maintain row and column structure accurately
        """
        
        all_tables = []
        
        for page_num, image in enumerate(images[:3], 1):  # Process first 3 pages
            try:
                response = self.model.generate_content([table_prompt, image])
                
                if response.text:
                    try:
                        # Clean and parse response
                        json_text = response.text.strip()
                        if json_text.startswith('```json'):
                            json_text = json_text[7:]
                        if json_text.endswith('```'):
                            json_text = json_text[:-3]
                        
                        page_tables = json.loads(json_text)
                        if 'tables' in page_tables:
                            for table in page_tables['tables']:
                                table['page_number'] = page_num
                                all_tables.append(table)
                                
                    except json.JSONDecodeError:
                        logger.warning(f"Failed to parse table JSON for page {page_num}")
                        
            except Exception as e:
                logger.error(f"Table extraction failed for page {page_num}: {e}")
        
        logger.info(f"Extracted {len(all_tables)} tables using Gemini VLM")
        return all_tables
    
    def _extract_key_value_pairs(self, images: List[Image.Image]) -> Dict[str, str]:
        """Extract key-value pairs using targeted prompting."""
        
        kv_prompt = """
        Extract all key-value pairs from this insurance document. Focus on important policy information:

        Return as JSON object with key-value pairs:
        {
            "Policy Number": "value or null",
            "Certificate Number": "value or null", 
            "UIN": "value or null",
            "Insurer": "value or null",
            "Product Name": "value or null",
            "Policy Holder": "value or null",
            "Sum Insured": "value or null",
            "Premium Amount": "value or null",
            "Policy Start Date": "value or null",
            "Policy End Date": "value or null",
            "Plan Type": "value or null",
            "Deductible": "value or null",
            "Co-payment": "value or null",
            "Room Rent Limit": "value or null",
            "TPA Name": "value or null",
            "Customer ID": "value or null"
        }

        Instructions:
        - Extract exact values as they appear
        - Use null for fields not found
        - Look for information in headers, tables, and text blocks
        - Include any additional important key-value pairs you find
        """
        
        try:
            response = self.model.generate_content([kv_prompt, images[0]])
            
            if response.text:
                try:
                    json_text = response.text.strip()
                    if json_text.startswith('```json'):
                        json_text = json_text[7:]
                    if json_text.endswith('```'):
                        json_text = json_text[:-3]
                    
                    kv_pairs = json.loads(json_text)
                    logger.info(f"Extracted {len(kv_pairs)} key-value pairs")
                    return kv_pairs
                    
                except json.JSONDecodeError:
                    logger.warning("Failed to parse key-value JSON")
                    return {}
            
        except Exception as e:
            logger.error(f"Key-value extraction failed: {e}")
        
        return {}
    
    def _extract_document_metadata(self, image: Image.Image) -> Dict[str, Any]:
        """Extract document metadata and classification."""
        
        metadata_prompt = """
        Analyze this insurance document and provide metadata:

        {
            "document_type": "health_policy|term_policy|motor_policy|travel_policy|other",
            "document_subtype": "policy_certificate|policy_wording|proposal_form|claim_form|other", 
            "insurer_category": "public|private|foreign",
            "language": "english|hindi|regional|mixed",
            "document_quality": "excellent|good|fair|poor",
            "pages_estimated": "number",
            "has_tables": "boolean",
            "has_images": "boolean", 
            "has_signatures": "boolean",
            "complexity_level": "simple|moderate|complex",
            "extraction_confidence": "number between 0-1"
        }

        Provide your assessment based on document layout, content, and clarity.
        """
        
        try:
            response = self.model.generate_content([metadata_prompt, image])
            
            if response.text:
                try:
                    json_text = response.text.strip()
                    if json_text.startswith('```json'):
                        json_text = json_text[7:]
                    if json_text.endswith('```'):
                        json_text = json_text[:-3]
                    
                    metadata = json.loads(json_text)
                    return metadata
                    
                except json.JSONDecodeError:
                    logger.warning("Failed to parse metadata JSON")
        
        except Exception as e:
            logger.error(f"Metadata extraction failed: {e}")
        
        return {}
    
    def _combine_extraction_results(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Combine results from different extraction methods."""
        
        combined = {}
        
        # Priority order: structured > key_values > tables
        structured = results.get('structured', {})
        key_values = results.get('key_values', {})
        tables = results.get('tables', [])
        metadata = results.get('metadata', {})
        
        # Start with structured data
        if structured and not structured.get('raw_response'):
            combined.update(structured)
        
        # Fill gaps with key-value pairs
        if key_values:
            for key, value in key_values.items():
                if value and value != "null":
                    # Map key-value fields to structured fields
                    field_mapping = {
                        'Policy Number': 'policy_number',
                        'UIN': 'uin', 
                        'Insurer': 'insurer_name',
                        'Product Name': 'product_name',
                        'Policy Holder': 'policy_holder_name',
                        'Sum Insured': 'sum_insured_text',
                        'Premium Amount': 'premium_text'
                    }
                    
                    mapped_field = field_mapping.get(key, key.lower().replace(' ', '_'))
                    if mapped_field not in combined or not combined[mapped_field]:
                        combined[mapped_field] = value
        
        # Fix schema compatibility issues
        if combined:
            # Map document types to allowed values
            if combined.get('document_type') == 'term_policy':
                combined['document_type'] = 'other'
            
            # Fix currency format
            if combined.get('sum_insured') and isinstance(combined['sum_insured'], dict):
                if combined['sum_insured'].get('currency') == '₹':
                    combined['sum_insured']['currency'] = 'INR'
            
            # Fix premium currency
            if combined.get('premium') and isinstance(combined['premium'], dict):
                if not combined['premium'].get('currency'):
                    combined['premium']['currency'] = 'INR'
            
            # Convert exclusions to proper format
            if combined.get('exclusions') and isinstance(combined['exclusions'], list):
                formatted_exclusions = []
                for exclusion in combined['exclusions']:
                    if isinstance(exclusion, str):
                        formatted_exclusions.append({
                            'exclusion': exclusion,
                            'exclusion_type': 'general',
                            'description': exclusion,
                            'applicable_coverage': 'all'
                        })
                    else:
                        formatted_exclusions.append(exclusion)
                combined['exclusions'] = formatted_exclusions
        
        # Add table information
        combined['extracted_tables'] = tables
        
        # Add metadata
        combined['extraction_metadata'] = metadata
        combined['extraction_method'] = 'gemini_vlm'
        
        return combined


class HybridSmartExtractor:
    """Hybrid extraction combining multiple AI methods."""
    
    def __init__(self, config: Optional[ExtractionConfig] = None):
        self.config = config or ExtractionConfig()
        self.gemini_extractor = GeminiSmartExtractor(config)
    
    def extract_with_multiple_methods(self, file_path: str) -> Dict[str, Any]:
        """Extract using multiple AI methods and combine results."""
        
        results = {}
        
        # Method 1: Gemini VLM (primary)
        if self.gemini_extractor.model:
            results['gemini_vlm'] = self.gemini_extractor.extract_policy_data(file_path)
        
        # Method 2: OCR + NLP (fallback)
        results['ocr_nlp'] = self._extract_with_ocr_nlp(file_path)
        
        # Method 3: Pattern-based (backup)
        results['pattern_based'] = self._extract_with_patterns(file_path)
        
        # Combine results with confidence weighting
        final_result = self._weighted_combination(results)
        
        return final_result
    
    def _extract_with_ocr_nlp(self, file_path: str) -> Dict[str, Any]:
        """Extract using OCR + NLP processing."""
        # This would use advanced NLP on OCR text
        # For now, return placeholder
        return {"method": "ocr_nlp", "status": "not_implemented"}
    
    def _extract_with_patterns(self, file_path: str) -> Dict[str, Any]:
        """Extract using traditional pattern matching."""
        # This would use the existing field_extractor
        return {"method": "pattern_based", "status": "fallback"}
    
    def _weighted_combination(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Combine results with confidence-based weighting."""
        
        # Priority: Gemini VLM > OCR+NLP > Pattern-based
        if 'gemini_vlm' in results and results['gemini_vlm']:
            primary_result = results['gemini_vlm']
            primary_result['extraction_methods_used'] = list(results.keys())
            return primary_result
        
        # Fallback logic here...
        return {"error": "All extraction methods failed"}


# Integration functions
def extract_with_gemini_vlm(file_path: str, config: Optional[ExtractionConfig] = None) -> Dict[str, Any]:
    """Main function for Gemini VLM extraction."""
    extractor = GeminiSmartExtractor(config)
    return extractor.extract_policy_data(file_path)


def extract_with_hybrid_methods(file_path: str, config: Optional[ExtractionConfig] = None) -> Dict[str, Any]:
    """Main function for hybrid multi-method extraction."""
    extractor = HybridSmartExtractor(config)
    return extractor.extract_with_multiple_methods(file_path)
