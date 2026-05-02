"""
LLM-based normalization and gap-filling for insurance policy extraction.
Uses structured prompts to clean and complete extracted data.
"""
import json
import logging
from typing import Dict, List, Optional, Any, Union
import time

fromschema import PolicyData, ExtractionConfig
from import ocr_gemini

logger = logging.getLogger(__name__)


class LLMNormalizer:
    """Handles LLM-based normalization and gap-filling of extracted policy data."""
    
    def __init__(self, config: Optional[ExtractionConfig] = None):
        self.config = config or ExtractionConfig()
        self.model_name = self.config.llm_model
        self.temperature = self.config.llm_temperature
        
    def _init_model(self):
        """Initialize the LLM model."""
        if not ocr_gemini.is_available():
            raise RuntimeError("Google API key not available for LLM normalization")
        return ocr_gemini._init_model(self.model_name)
    
    def normalize_policy_data(self, extracted_data: Dict[str, Any], 
                            raw_text: str, confidence_scores: Dict[str, float] = None) -> Dict[str, Any]:
        """
        Normalize and complete extracted policy data using LLM.
        """
        try:
            model = self._init_model()
            
            # Prepare the normalization prompt
            prompt = self._create_normalization_prompt(extracted_data, raw_text, confidence_scores)
            
            # Generate normalized data
            response = model.generate_content(
                prompt,
                generation_config={
                    'temperature': self.temperature,
                    'max_output_tokens': 4000,
                }
            )
            
            if response and response.text:
                normalized_data = self._parse_llm_response(response.text, extracted_data)
                return normalized_data
            
        except Exception as e:
            logger.error(f"Error in LLM normalization: {e}")
        
        # Return original data if normalization fails
        return extracted_data
    
    def _create_normalization_prompt(self, extracted_data: Dict[str, Any], 
                                   raw_text: str, confidence_scores: Dict[str, float] = None) -> str:
        """
        Create a structured prompt for LLM normalization.
        """
        confidence_info = ""
        if confidence_scores:
            low_confidence_fields = [k for k, v in confidence_scores.items() if v < 0.7]
            if low_confidence_fields:
                confidence_info = f"\nLow confidence fields that need attention: {', '.join(low_confidence_fields)}"
        
        prompt = f"""
You are an expert insurance policy data analyst. Your task is to normalize and complete the extracted policy data using the provided raw text.

EXTRACTED DATA (may contain errors or missing values):
{json.dumps(extracted_data, indent=2, default=str)}

RAW TEXT SNIPPET (first 2000 characters):
{raw_text[:2000]}
{confidence_info}

INSTRUCTIONS:
1. Review the extracted data and identify any obvious errors or inconsistencies
2. Use the raw text to fill in missing values or correct errors
3. Ensure all monetary amounts are properly formatted (remove currency symbols, use decimal format)
4. Standardize date formats to YYYY-MM-DD
5. Clean and normalize text fields (proper capitalization, remove extra spaces)
6. Validate that numbers make sense (e.g., premium components should add up to total)
7. If you cannot find information in the raw text, leave the field as null rather than guessing

SPECIFIC VALIDATION RULES:
- Policy numbers should be alphanumeric, 6+ characters
- Dates should be reasonable (between 1900-2100)
- Premium amounts should be positive numbers
- Sum insured should be greater than premium
- Ages should be between 0-120
- Phone numbers should be 10+ digits
- Email addresses should be valid format

OUTPUT FORMAT:
Return ONLY a valid JSON object with the corrected/normalized data. Use the same structure as the input but with cleaned values.

NORMALIZED DATA:
"""
        return prompt
    
    def _parse_llm_response(self, response_text: str, original_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parse and validate the LLM response.
        """
        try:
            # Extract JSON from response
            json_start = response_text.find('{')
            json_end = response_text.rfind('}') + 1
            
            if json_start >= 0 and json_end > json_start:
                json_text = response_text[json_start:json_end]
                normalized_data = json.loads(json_text)
                
                # Validate the structure
                if self._validate_normalized_data(normalized_data, original_data):
                    return normalized_data
                else:
                    logger.warning("LLM response failed validation, using original data")
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response as JSON: {e}")
        except Exception as e:
            logger.error(f"Error parsing LLM response: {e}")
        
        return original_data
    
    def _validate_normalized_data(self, normalized: Dict[str, Any], 
                                original: Dict[str, Any]) -> bool:
        """
        Validate that normalized data is reasonable.
        """
        try:
            # Check that we haven't lost critical fields
            critical_fields = ['policy_number', 'insurer_name', 'sum_insured', 'premium']
            
            for field in critical_fields:
                if field in original and original[field]:
                    if field not in normalized or not normalized[field]:
                        logger.warning(f"Critical field {field} lost during normalization")
                        return False
            
            # Validate specific field types
            if 'premium' in normalized and isinstance(normalized['premium'], dict):
                total = normalized['premium'].get('total_premium')
                if total is not None and (not isinstance(total, (int, float)) or total <= 0):
                    logger.warning("Invalid premium amount in normalized data")
                    return False
            
            if 'sum_insured' in normalized and isinstance(normalized['sum_insured'], dict):
                amount = normalized['sum_insured'].get('amount')
                if amount is not None and (not isinstance(amount, (int, float)) or amount <= 0):
                    logger.warning("Invalid sum insured amount in normalized data")
                    return False
            
            # Check date formats
            date_fields = ['policy_start_date', 'policy_end_date']
            for field in date_fields:
                if field in normalized and normalized[field]:
                    if not self._is_valid_date_format(str(normalized[field])):
                        logger.warning(f"Invalid date format for {field}: {normalized[field]}")
                        return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error validating normalized data: {e}")
            return False
    
    def _is_valid_date_format(self, date_str: str) -> bool:
        """Check if date string is in valid format."""
        import re
        # Check for YYYY-MM-DD format
        return bool(re.match(r'^\d{4}-\d{2}-\d{2}$', date_str))
    
    def fill_missing_fields(self, policy_data: PolicyData, raw_text: str, 
                          page_images: List[Any] = None) -> PolicyData:
        """
        Use LLM to fill missing critical fields.
        """
        try:
            model = self._init_model()
            
            # Identify missing critical fields
            missing_fields = self._identify_missing_fields(policy_data)
            
            if not missing_fields:
                return policy_data
            
            # Create targeted prompt for missing fields
            prompt = self._create_gap_filling_prompt(policy_data, raw_text, missing_fields)
            
            # Include page images if available and model supports vision
            content = [prompt]
            if page_images and len(page_images) > 0:
                content.extend(page_images[:3])  # Limit to first 3 pages
            
            response = model.generate_content(
                content,
                generation_config={
                    'temperature': self.temperature,
                    'max_output_tokens': 2000,
                }
            )
            
            if response and response.text:
                filled_data = self._parse_gap_filling_response(response.text, policy_data)
                return filled_data
            
        except Exception as e:
            logger.error(f"Error in gap filling: {e}")
        
        return policy_data
    
    def _identify_missing_fields(self, policy_data: PolicyData) -> List[str]:
        """Identify missing critical fields."""
        missing = []
        
        critical_fields = [
            ('policy_number', policy_data.policy_number),
            ('insurer_name', policy_data.insurer_name),
            ('product_name', policy_data.product_name),
            ('sum_insured', policy_data.sum_insured),
            ('premium', policy_data.premium),
            ('policy_period', policy_data.policy_period),
            ('proposer', policy_data.proposer),
        ]
        
        for field_name, field_value in critical_fields:
            if not field_value:
                missing.append(field_name)
            elif isinstance(field_value, dict) and not any(field_value.values()):
                missing.append(field_name)
        
        return missing
    
    def _create_gap_filling_prompt(self, policy_data: PolicyData, raw_text: str, 
                                 missing_fields: List[str]) -> str:
        """Create prompt for filling missing fields."""
        
        current_data = policy_data.dict(exclude_none=True)
        
        prompt = f"""
You are an expert at extracting insurance policy information. I have partially extracted data from a policy document, but some critical fields are missing.

CURRENT EXTRACTED DATA:
{json.dumps(current_data, indent=2, default=str)}

MISSING FIELDS NEEDED:
{', '.join(missing_fields)}

RAW TEXT FROM POLICY DOCUMENT:
{raw_text[:3000]}

INSTRUCTIONS:
1. Carefully read the raw text to find the missing information
2. Extract only the specific missing fields listed above
3. Return ONLY a JSON object with the missing fields and their values
4. Use proper data types (numbers for amounts, dates in YYYY-MM-DD format)
5. If you cannot find a field in the text, omit it from the response
6. Be precise and extract exact values from the text

EXAMPLE OUTPUT FORMAT:
{{
    "policy_number": "ABC123456789",
    "insurer_name": "XYZ Insurance Company",
    "sum_insured": {{"amount": 500000, "currency": "INR"}}
}}

EXTRACTED MISSING FIELDS:
"""
        return prompt
    
    def _parse_gap_filling_response(self, response_text: str, 
                                  original_policy: PolicyData) -> PolicyData:
        """Parse gap filling response and merge with original data."""
        try:
            # Extract JSON from response
            json_start = response_text.find('{')
            json_end = response_text.rfind('}') + 1
            
            if json_start >= 0 and json_end > json_start:
                json_text = response_text[json_start:json_end]
                missing_data = json.loads(json_text)
                
                # Merge with original data
                original_dict = original_policy.dict()
                
                for key, value in missing_data.items():
                    if key in original_dict and not original_dict[key]:
                        original_dict[key] = value
                
                # Create new PolicyData object
                return PolicyData(**original_dict)
                
        except Exception as e:
            logger.error(f"Error parsing gap filling response: {e}")
        
        return original_policy
    
    def validate_business_rules(self, policy_data: PolicyData) -> Dict[str, Any]:
        """
        Use LLM to validate business rules and consistency.
        """
        try:
            model = self._init_model()
            
            prompt = self._create_validation_prompt(policy_data)
            
            response = model.generate_content(
                prompt,
                generation_config={
                    'temperature': 0.1,  # Low temperature for consistency
                    'max_output_tokens': 1000,
                }
            )
            
            if response and response.text:
                return self._parse_validation_response(response.text)
                
        except Exception as e:
            logger.error(f"Error in business rule validation: {e}")
        
        return {'valid': True, 'warnings': [], 'errors': []}
    
    def _create_validation_prompt(self, policy_data: PolicyData) -> str:
        """Create prompt for business rule validation."""
        
        data_dict = policy_data.dict(exclude_none=True)
        
        prompt = f"""
You are an insurance policy validation expert. Review the following extracted policy data for business logic errors and inconsistencies.

POLICY DATA:
{json.dumps(data_dict, indent=2, default=str)}

VALIDATION RULES TO CHECK:
1. Premium components should add up to total premium (within ₹100 tolerance)
2. Policy start date should be before end date
3. Sum insured should be reasonable (₹50,000 to ₹1 crore for health insurance)
4. Premium should be reasonable (0.5% to 15% of sum insured annually)
5. Ages should be realistic (0-120 years)
6. Policy period should typically be 1 year
7. Phone numbers should be 10+ digits
8. Email addresses should be valid format
9. Policy numbers should be alphanumeric, 6+ characters

OUTPUT FORMAT:
Return ONLY a JSON object with validation results:
{{
    "valid": true/false,
    "errors": ["Critical errors that make the policy invalid"],
    "warnings": ["Issues that should be reviewed but don't invalidate the policy"],
    "confidence_score": 0.0-1.0
}}

VALIDATION RESULT:
"""
        return prompt
    
    def _parse_validation_response(self, response_text: str) -> Dict[str, Any]:
        """Parse validation response."""
        try:
            json_start = response_text.find('{')
            json_end = response_text.rfind('}') + 1
            
            if json_start >= 0 and json_end > json_start:
                json_text = response_text[json_start:json_end]
                validation_result = json.loads(json_text)
                
                # Ensure required fields
                if 'valid' not in validation_result:
                    validation_result['valid'] = True
                if 'errors' not in validation_result:
                    validation_result['errors'] = []
                if 'warnings' not in validation_result:
                    validation_result['warnings'] = []
                if 'confidence_score' not in validation_result:
                    validation_result['confidence_score'] = 0.8
                
                return validation_result
                
        except Exception as e:
            logger.error(f"Error parsing validation response: {e}")
        
        return {'valid': True, 'errors': [], 'warnings': [], 'confidence_score': 0.5}
    
    def enhance_table_classification(self, table_data: Any, surrounding_text: str) -> str:
        """
        Use LLM to classify table type based on content and context.
        """
        try:
            model = self._init_model()
            
            # Prepare table content
            if hasattr(table_data, 'headers') and hasattr(table_data, 'rows'):
                table_content = f"Headers: {', '.join(table_data.headers)}\n"
                table_content += "Sample rows:\n"
                for i, row in enumerate(table_data.rows[:3]):  # First 3 rows
                    table_content += f"Row {i+1}: {', '.join(str(cell) for cell in row)}\n"
            else:
                table_content = str(table_data)[:500]
            
            prompt = f"""
You are an insurance document analyst. Classify the type of this table based on its content and surrounding context.

TABLE CONTENT:
{table_content}

SURROUNDING TEXT:
{surrounding_text[:500]}

POSSIBLE TABLE TYPES:
- benefits: Coverage benefits and limits
- premium: Premium breakdown and calculations
- waiting_periods: Waiting periods for different conditions
- exclusions: Items not covered by the policy
- sub_limits: Sub-limits for specific treatments/conditions
- claims: Claims process and requirements
- general: General information table
- unknown: Cannot determine type

Return ONLY the table type (one word from the list above).

TABLE TYPE:
"""
            
            response = model.generate_content(
                prompt,
                generation_config={
                    'temperature': 0.1,
                    'max_output_tokens': 50,
                }
            )
            
            if response and response.text:
                table_type = response.text.strip().lower()
                valid_types = ['benefits', 'premium', 'waiting_periods', 'exclusions', 
                             'sub_limits', 'claims', 'general', 'unknown']
                
                if table_type in valid_types:
                    return table_type
                    
        except Exception as e:
            logger.error(f"Error in table classification: {e}")
        
        return 'unknown'


def normalize_with_llm(extracted_data: Dict[str, Any], raw_text: str, 
                      config: Optional[ExtractionConfig] = None) -> Dict[str, Any]:
    """
    Main function to normalize extracted data using LLM.
    """
    if not ocr_gemini.is_available():
        logger.warning("LLM normalization not available, returning original data")
        return extracted_data
    
    normalizer = LLMNormalizer(config)
    return normalizer.normalize_policy_data(extracted_data, raw_text)
