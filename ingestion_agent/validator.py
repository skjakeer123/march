"""
Business validation and confidence scoring for insurance policy extraction.
"""
import re
import logging
from typing import Dict, List, Tuple, Optional, Any
from decimal import Decimal, InvalidOperation
from datetime import date, datetime
from dataclasses import dataclass

fromschema import PolicyData, ExtractionMetadata

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Result of a validation check."""
    field_name: str
    is_valid: bool
    confidence: float
    error_message: Optional[str] = None
    warning_message: Optional[str] = None
    suggested_value: Optional[Any] = None


@dataclass
class OverallValidation:
    """Overall validation result for a policy."""
    is_valid: bool
    confidence_score: float
    field_results: Dict[str, ValidationResult]
    errors: List[str]
    warnings: List[str]
    business_rule_violations: List[str]


class PolicyValidator:
    """Validates extracted policy data for business logic and data quality."""
    
    def __init__(self):
        self.validation_rules = self._load_validation_rules()
        self.confidence_weights = self._load_confidence_weights()
    
    def _load_validation_rules(self) -> Dict[str, Dict[str, Any]]:
        """Load validation rules for different fields."""
        return {
            'policy_number': {
                'required': True,
                'min_length': 6,
                'max_length': 50,
                'pattern': r'^[A-Z0-9\-/]+$',
                'weight': 0.15
            },
            'insurer_name': {
                'required': True,
                'min_length': 3,
                'max_length': 100,
                'weight': 0.10
            },
            'product_name': {
                'required': False,
                'min_length': 3,
                'max_length': 100,
                'weight': 0.05
            },
            'uin': {
                'required': False,
                'min_length': 10,
                'max_length': 20,
                'pattern': r'^[A-Z0-9]+$',
                'weight': 0.08
            },
            'sum_insured': {
                'required': True,
                'min_amount': 50000,
                'max_amount': 10000000,  # 1 crore
                'weight': 0.15
            },
            'premium': {
                'required': True,
                'min_amount': 1000,
                'max_amount': 1000000,
                'weight': 0.15
            },
            'policy_period': {
                'required': True,
                'min_term_days': 30,
                'max_term_days': 1095,  # 3 years
                'weight': 0.10
            },
            'proposer_name': {
                'required': False,
                'min_length': 2,
                'max_length': 100,
                'pattern': r'^[A-Za-z\s\.]+$',
                'weight': 0.08
            },
            'age': {
                'required': False,
                'min_value': 0,
                'max_value': 120,
                'weight': 0.05
            },
            'phone': {
                'required': False,
                'min_length': 10,
                'max_length': 15,
                'pattern': r'^[\+\d\s\-\(\)]+$',
                'weight': 0.03
            },
            'email': {
                'required': False,
                'pattern': r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$',
                'weight': 0.03
            },
        }
    
    def _load_confidence_weights(self) -> Dict[str, float]:
        """Load confidence weights for different extraction methods."""
        return {
            'regex_exact_match': 0.95,
            'regex_partial_match': 0.80,
            'table_extraction': 0.85,
            'ocr_high_confidence': 0.75,
            'ocr_medium_confidence': 0.60,
            'ocr_low_confidence': 0.40,
            'llm_normalization': 0.70,
            'heuristic_extraction': 0.50,
            'default': 0.60
        }
    
    def validate_policy_data(self, policy_data: PolicyData, 
                           extraction_metadata: Optional[ExtractionMetadata] = None) -> OverallValidation:
        """
        Perform comprehensive validation of policy data.
        """
        field_results = {}
        errors = []
        warnings = []
        business_rule_violations = []
        
        # Validate individual fields
        field_results.update(self._validate_identifiers(policy_data))
        field_results.update(self._validate_amounts(policy_data))
        field_results.update(self._validate_dates(policy_data))
        field_results.update(self._validate_personal_info(policy_data))
        field_results.update(self._validate_contact_info(policy_data))
        
        # Business rule validations
        business_violations = self._validate_business_rules(policy_data)
        business_rule_violations.extend(business_violations)
        
        # Collect errors and warnings
        for field_name, result in field_results.items():
            if result.error_message:
                errors.append(f"{field_name}: {result.error_message}")
            if result.warning_message:
                warnings.append(f"{field_name}: {result.warning_message}")
        
        # Calculate overall confidence
        confidence_score = self._calculate_overall_confidence(field_results, extraction_metadata)
        
        # Determine overall validity
        critical_errors = [e for e in errors if any(critical in e.lower() 
                          for critical in ['policy_number', 'sum_insured', 'premium', 'insurer_name'])]
        is_valid = len(critical_errors) == 0 and len(business_rule_violations) == 0
        
        return OverallValidation(
            is_valid=is_valid,
            confidence_score=confidence_score,
            field_results=field_results,
            errors=errors,
            warnings=warnings,
            business_rule_violations=business_rule_violations
        )
    
    def _validate_identifiers(self, policy_data: PolicyData) -> Dict[str, ValidationResult]:
        """Validate policy identifiers."""
        results = {}
        
        # Policy number
        if policy_data.policy_number:
            result = self._validate_string_field(
                'policy_number', 
                policy_data.policy_number, 
                self.validation_rules['policy_number']
            )
            results['policy_number'] = result
        else:
            results['policy_number'] = ValidationResult(
                field_name='policy_number',
                is_valid=False,
                confidence=0.0,
                error_message="Policy number is required"
            )
        
        # Insurer name
        if policy_data.insurer_name:
            result = self._validate_string_field(
                'insurer_name',
                policy_data.insurer_name,
                self.validation_rules['insurer_name']
            )
            results['insurer_name'] = result
        else:
            results['insurer_name'] = ValidationResult(
                field_name='insurer_name',
                is_valid=False,
                confidence=0.0,
                error_message="Insurer name is required"
            )
        
        # UIN
        if policy_data.uin:
            result = self._validate_string_field(
                'uin',
                policy_data.uin,
                self.validation_rules['uin']
            )
            results['uin'] = result
        
        # Product name
        if policy_data.product_name:
            result = self._validate_string_field(
                'product_name',
                policy_data.product_name,
                self.validation_rules['product_name']
            )
            results['product_name'] = result
        
        return results
    
    def _validate_amounts(self, policy_data: PolicyData) -> Dict[str, ValidationResult]:
        """Validate monetary amounts."""
        results = {}
        
        # Sum insured
        if policy_data.sum_insured and policy_data.sum_insured.amount:
            amount = float(policy_data.sum_insured.amount)
            rules = self.validation_rules['sum_insured']
            
            is_valid = rules['min_amount'] <= amount <= rules['max_amount']
            confidence = 0.9 if is_valid else 0.3
            
            error_msg = None
            warning_msg = None
            
            if amount < rules['min_amount']:
                error_msg = f"Sum insured too low: ₹{amount:,.0f} (minimum: ₹{rules['min_amount']:,})"
            elif amount > rules['max_amount']:
                error_msg = f"Sum insured too high: ₹{amount:,.0f} (maximum: ₹{rules['max_amount']:,})"
            
            results['sum_insured'] = ValidationResult(
                field_name='sum_insured',
                is_valid=is_valid,
                confidence=confidence,
                error_message=error_msg,
                warning_message=warning_msg
            )
        else:
            results['sum_insured'] = ValidationResult(
                field_name='sum_insured',
                is_valid=False,
                confidence=0.0,
                error_message="Sum insured is required"
            )
        
        # Premium
        if policy_data.premium and policy_data.premium.total_premium:
            amount = float(policy_data.premium.total_premium)
            rules = self.validation_rules['premium']
            
            is_valid = rules['min_amount'] <= amount <= rules['max_amount']
            confidence = 0.9 if is_valid else 0.3
            
            error_msg = None
            if amount < rules['min_amount']:
                error_msg = f"Premium too low: ₹{amount:,.0f}"
            elif amount > rules['max_amount']:
                error_msg = f"Premium too high: ₹{amount:,.0f}"
            
            results['premium'] = ValidationResult(
                field_name='premium',
                is_valid=is_valid,
                confidence=confidence,
                error_message=error_msg
            )
        else:
            results['premium'] = ValidationResult(
                field_name='premium',
                is_valid=False,
                confidence=0.0,
                error_message="Premium is required"
            )
        
        return results
    
    def _validate_dates(self, policy_data: PolicyData) -> Dict[str, ValidationResult]:
        """Validate date fields."""
        results = {}
        
        if policy_data.policy_period:
            start_date = policy_data.policy_period.start_date
            end_date = policy_data.policy_period.end_date
            
            # Validate date range
            if start_date and end_date:
                is_valid = start_date < end_date
                
                if is_valid:
                    # Check term length
                    term_days = (end_date - start_date).days
                    rules = self.validation_rules['policy_period']
                    
                    term_valid = rules['min_term_days'] <= term_days <= rules['max_term_days']
                    confidence = 0.9 if term_valid else 0.6
                    
                    warning_msg = None
                    if not term_valid:
                        warning_msg = f"Unusual policy term: {term_days} days"
                    
                    results['policy_period'] = ValidationResult(
                        field_name='policy_period',
                        is_valid=True,
                        confidence=confidence,
                        warning_message=warning_msg
                    )
                else:
                    results['policy_period'] = ValidationResult(
                        field_name='policy_period',
                        is_valid=False,
                        confidence=0.2,
                        error_message="Policy start date must be before end date"
                    )
            else:
                results['policy_period'] = ValidationResult(
                    field_name='policy_period',
                    is_valid=False,
                    confidence=0.0,
                    error_message="Policy period start and end dates are required"
                )
        
        return results
    
    def _validate_personal_info(self, policy_data: PolicyData) -> Dict[str, ValidationResult]:
        """Validate personal information."""
        results = {}
        
        # Proposer name
        if policy_data.proposer and policy_data.proposer.name:
            result = self._validate_string_field(
                'proposer_name',
                policy_data.proposer.name,
                self.validation_rules['proposer_name']
            )
            results['proposer_name'] = result
        
        # Insured members ages
        if policy_data.insured_members:
            for i, member in enumerate(policy_data.insured_members):
                if member.age is not None:
                    rules = self.validation_rules['age']
                    is_valid = rules['min_value'] <= member.age <= rules['max_value']
                    
                    results[f'insured_member_{i}_age'] = ValidationResult(
                        field_name=f'insured_member_{i}_age',
                        is_valid=is_valid,
                        confidence=0.9 if is_valid else 0.3,
                        error_message=f"Invalid age for member {i+1}: {member.age}" if not is_valid else None
                    )
        
        return results
    
    def _validate_contact_info(self, policy_data: PolicyData) -> Dict[str, ValidationResult]:
        """Validate contact information."""
        results = {}
        
        if policy_data.proposer and policy_data.proposer.contact:
            contact = policy_data.proposer.contact
            
            # Phone
            if contact.phone:
                result = self._validate_string_field(
                    'phone',
                    contact.phone,
                    self.validation_rules['phone']
                )
                results['phone'] = result
            
            # Email
            if contact.email:
                result = self._validate_string_field(
                    'email',
                    contact.email,
                    self.validation_rules['email']
                )
                results['email'] = result
        
        return results
    
    def _validate_string_field(self, field_name: str, value: str, rules: Dict[str, Any]) -> ValidationResult:
        """Validate a string field against rules."""
        is_valid = True
        confidence = 0.8
        error_msg = None
        warning_msg = None
        
        # Length checks
        if 'min_length' in rules and len(value) < rules['min_length']:
            is_valid = False
            error_msg = f"Too short (minimum {rules['min_length']} characters)"
            confidence = 0.2
        
        if 'max_length' in rules and len(value) > rules['max_length']:
            is_valid = False
            error_msg = f"Too long (maximum {rules['max_length']} characters)"
            confidence = 0.3
        
        # Pattern checks
        if 'pattern' in rules:
            if not re.match(rules['pattern'], value):
                is_valid = False
                error_msg = f"Invalid format for {field_name}"
                confidence = 0.2
        
        # Special validations
        if field_name == 'email':
            # Additional email validation
            if '@' not in value or '.' not in value.split('@')[-1]:
                is_valid = False
                error_msg = "Invalid email format"
                confidence = 0.1
        
        return ValidationResult(
            field_name=field_name,
            is_valid=is_valid,
            confidence=confidence,
            error_message=error_msg,
            warning_message=warning_msg
        )
    
    def _validate_business_rules(self, policy_data: PolicyData) -> List[str]:
        """Validate business logic rules."""
        violations = []
        
        # Premium to sum insured ratio
        if (policy_data.sum_insured and policy_data.sum_insured.amount and
            policy_data.premium and policy_data.premium.total_premium):
            
            sum_insured = float(policy_data.sum_insured.amount)
            premium = float(policy_data.premium.total_premium)
            
            ratio = premium / sum_insured
            
            # Typical health insurance premium is 0.5% to 15% of sum insured
            if ratio < 0.005:
                violations.append(f"Premium too low relative to sum insured (ratio: {ratio:.2%})")
            elif ratio > 0.15:
                violations.append(f"Premium too high relative to sum insured (ratio: {ratio:.2%})")
        
        # Premium components consistency
        if policy_data.premium:
            premium = policy_data.premium
            if (premium.base_premium and premium.taxes and premium.total_premium):
                calculated_total = float(premium.base_premium) + float(premium.taxes)
                if premium.loading:
                    calculated_total += float(premium.loading)
                if premium.discount:
                    calculated_total -= float(premium.discount)
                
                actual_total = float(premium.total_premium)
                
                # Allow 1% tolerance for rounding
                if abs(calculated_total - actual_total) / actual_total > 0.01:
                    violations.append(f"Premium components don't add up: calculated {calculated_total}, actual {actual_total}")
        
        # Age vs sum insured reasonableness
        if policy_data.insured_members and policy_data.sum_insured:
            sum_insured = float(policy_data.sum_insured.amount)
            
            for member in policy_data.insured_members:
                if member.age is not None:
                    # Very high sum insured for very young or very old people
                    if (member.age < 18 or member.age > 70) and sum_insured > 2000000:
                        violations.append(f"Unusually high sum insured (₹{sum_insured:,.0f}) for age {member.age}")
        
        return violations
    
    def _calculate_overall_confidence(self, field_results: Dict[str, ValidationResult],
                                    extraction_metadata: Optional[ExtractionMetadata] = None) -> float:
        """Calculate overall confidence score."""
        if not field_results:
            return 0.0
        
        total_weighted_score = 0.0
        total_weight = 0.0
        
        for field_name, result in field_results.items():
            # Get base field name (remove prefixes like 'insured_member_0_')
            base_field = field_name.split('_')[0] if '_' in field_name else field_name
            weight = self.validation_rules.get(base_field, {}).get('weight', 0.05)
            
            # Adjust confidence based on validation result
            confidence = result.confidence
            if not result.is_valid:
                confidence *= 0.5  # Penalize invalid fields
            
            total_weighted_score += confidence * weight
            total_weight += weight
        
        base_confidence = total_weighted_score / total_weight if total_weight > 0 else 0.5
        
        # Incorporate extraction metadata if available
        if extraction_metadata and extraction_metadata.field_confidences:
            metadata_scores = list(extraction_metadata.field_confidences.values())
            if metadata_scores:
                metadata_avg = sum(metadata_scores) / len(metadata_scores)
                # Blend with validation confidence (70% validation, 30% extraction)
                base_confidence = 0.7 * base_confidence + 0.3 * metadata_avg
        
        return min(1.0, max(0.0, base_confidence))
    
    def calculate_field_confidence(self, field_name: str, extraction_method: str,
                                 value: Any, context: Dict[str, Any] = None) -> float:
        """Calculate confidence score for a specific field extraction."""
        base_confidence = self.confidence_weights.get(extraction_method, 
                                                    self.confidence_weights['default'])
        
        # Adjust based on field type and value quality
        if field_name in ['policy_number', 'uin']:
            # Pattern matching bonus
            if isinstance(value, str) and re.match(r'^[A-Z0-9\-/]{6,}$', value):
                base_confidence = min(1.0, base_confidence + 0.1)
        
        elif field_name in ['sum_insured', 'premium']:
            # Reasonable amount bonus
            if isinstance(value, (int, float, Decimal)) and 1000 <= float(value) <= 10000000:
                base_confidence = min(1.0, base_confidence + 0.1)
        
        elif field_name in ['email']:
            # Valid email format bonus
            if isinstance(value, str) and '@' in value and '.' in value:
                base_confidence = min(1.0, base_confidence + 0.15)
        
        elif field_name in ['phone']:
            # Valid phone format bonus
            if isinstance(value, str) and len(re.sub(r'[^\d]', '', value)) >= 10:
                base_confidence = min(1.0, base_confidence + 0.1)
        
        # Context-based adjustments
        if context:
            # If found in multiple sources, increase confidence
            if context.get('multiple_sources', False):
                base_confidence = min(1.0, base_confidence + 0.1)
            
            # If OCR confidence is available
            if 'ocr_confidence' in context:
                ocr_conf = context['ocr_confidence']
                if ocr_conf > 0.9:
                    base_confidence = min(1.0, base_confidence + 0.05)
                elif ocr_conf < 0.5:
                    base_confidence = max(0.1, base_confidence - 0.2)
        
        return min(1.0, max(0.0, base_confidence))


def validate_policy(policy_data: PolicyData, 
                   extraction_metadata: Optional[ExtractionMetadata] = None) -> OverallValidation:
    """
    Main function to validate extracted policy data.
    """
    validator = PolicyValidator()
    return validator.validate_policy_data(policy_data, extraction_metadata)
