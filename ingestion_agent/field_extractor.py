"""
Field extraction utilities for insurance policy documents.
Handles key-value extraction, entity recognition, and structured data parsing.
"""
import re
import logging
from typing import Dict, List, Tuple, Optional, Any, Union
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
import json

fromschema import (
    PolicyData, Proposer, InsuredMember, Premium, MonetaryAmount, 
    PolicyPeriod, BenefitItem, WaitingPeriod, Exclusion, SubLimit,
    Rider, ClaimsServicing, Contact, Address, ExtractionMetadata
)

logger = logging.getLogger(__name__)


class FieldExtractor:
    """Extracts structured fields from insurance policy text and tables."""
    
    def __init__(self):
        self.patterns = self._load_extraction_patterns()
        self.currency_symbols = ['₹', 'Rs.', 'Rs', 'INR', '$', 'USD']
        self.date_patterns = [
            r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}',
            r'\d{1,2}\s+\w+\s+\d{2,4}',
            r'\w+\s+\d{1,2},?\s+\d{2,4}',
        ]
    
    def _load_extraction_patterns(self) -> Dict[str, List[str]]:
        """Load regex patterns for field extraction."""
        return {
            'policy_number': [
                r'policy\s*(?:no|number)[.\s:]*([A-Z0-9\-/]{6,})',
                r'policy\s*#\s*([A-Z0-9\-/]{6,})',
                r'certificate\s*(?:no|number)[.\s:]*([A-Z0-9\-/]{6,})',
            ],
            'proposal_number': [
                r'proposal\s*(?:no|number)[.\s:]*([A-Z0-9\-/]{6,})',
                r'application\s*(?:no|number)[.\s:]*([A-Z0-9\-/]{6,})',
            ],
            'uin': [
                r'uin[.\s:]*([A-Z0-9]{10,})',
                r'unique\s*identification\s*(?:no|number)[.\s:]*([A-Z0-9]{10,})',
                r'irda[.\s:]*([A-Z0-9]{10,})',
            ],
            'sum_insured': [
                r'sum\s*insured[.\s:]*(?:rs\.?|₹)?\s*([\d,]+)',
                r'coverage\s*amount[.\s:]*(?:rs\.?|₹)?\s*([\d,]+)',
                r'benefit\s*amount[.\s:]*(?:rs\.?|₹)?\s*([\d,]+)',
                r'insured\s*amount[.\s:]*(?:rs\.?|₹)?\s*([\d,]+)',
            ],
            'premium': [
                r'(?:total\s*)?premium[.\s:]*(?:rs\.?|₹)?\s*([\d,]+\.?\d*)',
                r'annual\s*premium[.\s:]*(?:rs\.?|₹)?\s*([\d,]+\.?\d*)',
                r'premium\s*amount[.\s:]*(?:rs\.?|₹)?\s*([\d,]+\.?\d*)',
            ],
            'base_premium': [
                r'base\s*premium[.\s:]*(?:rs\.?|₹)?\s*([\d,]+\.?\d*)',
                r'basic\s*premium[.\s:]*(?:rs\.?|₹)?\s*([\d,]+\.?\d*)',
            ],
            'service_tax': [
                r'service\s*tax[.\s:]*(?:rs\.?|₹)?\s*([\d,]+\.?\d*)',
                r'gst[.\s:]*(?:rs\.?|₹)?\s*([\d,]+\.?\d*)',
                r'tax[.\s:]*(?:rs\.?|₹)?\s*([\d,]+\.?\d*)',
            ],
            'policy_period': [
                r'policy\s*period[.\s:]*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\s*to\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
                r'coverage\s*period[.\s:]*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\s*to\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
                r'from[.\s:]*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\s*to\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            ],
            'policy_start_date': [
                r'(?:policy\s*)?(?:start|commencement|effective)\s*date[.\s:]*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
                r'from[.\s:]*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            ],
            'policy_end_date': [
                r'(?:policy\s*)?(?:end|expiry|maturity)\s*date[.\s:]*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
                r'to[.\s:]*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            ],
            'insurer_name': [
                r'(?:issued\s*by|insurer|company)[.\s:]*([A-Z][A-Za-z\s&]+(?:Insurance|General|Life|Health)(?:\s*Company)?)',
                r'^([A-Z][A-Za-z\s&]+(?:Insurance|General|Life|Health)(?:\s*Company)?)',
            ],
            'product_name': [
                r'(?:plan|product|scheme)\s*name[.\s:]*([A-Za-z\s\-]+)',
                r'policy\s*name[.\s:]*([A-Za-z\s\-]+)',
            ],
            'proposer_name': [
                r'(?:proposer|insured|policyholder)\s*name[.\s:]*([A-Z][A-Za-z\s\.]+)',
                r'name\s*of\s*(?:proposer|insured)[.\s:]*([A-Z][A-Za-z\s\.]+)',
            ],
            'age': [
                r'age[.\s:]*(\d{1,3})\s*(?:years?|yrs?)?',
                r'(\d{1,3})\s*(?:years?|yrs?)\s*old',
            ],
            'gender': [
                r'(?:sex|gender)[.\s:]*(male|female|m|f)',
            ],
            'room_rent_limit': [
                r'room\s*rent\s*limit[.\s:]*(?:rs\.?|₹)?\s*([\d,]+)',
                r'room\s*rent[.\s:]*(?:rs\.?|₹)?\s*([\d,]+)',
                r'hospital\s*room[.\s:]*(?:rs\.?|₹)?\s*([\d,]+)',
            ],
            'copay': [
                r'co-?pay[.\s:]*(\d{1,2})%',
                r'copayment[.\s:]*(\d{1,2})%',
                r'patient\s*contribution[.\s:]*(\d{1,2})%',
            ],
            'deductible': [
                r'deductible[.\s:]*(?:rs\.?|₹)?\s*([\d,]+)',
                r'excess[.\s:]*(?:rs\.?|₹)?\s*([\d,]+)',
            ],
            'tpa_name': [
                r'tpa[.\s:]*([A-Z][A-Za-z\s&]+(?:TPA|Services|Healthcare)?)',
                r'third\s*party\s*administrator[.\s:]*([A-Z][A-Za-z\s&]+)',
            ],
            'claim_number': [
                r'claim\s*(?:no|number)[.\s:]*([A-Z0-9\-/]{6,})',
                r'claim\s*#\s*([A-Z0-9\-/]{6,})',
            ],
            'phone': [
                r'(?:phone|tel|mobile|contact)[.\s:]*(\+?\d{1,4}[\s\-]?\d{3,4}[\s\-]?\d{3,4}[\s\-]?\d{3,4})',
                r'(\+?\d{1,4}[\s\-]?\d{3,4}[\s\-]?\d{3,4}[\s\-]?\d{3,4})',
            ],
            'email': [
                r'(?:email|e-mail)[.\s:]*([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})',
                r'([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})',
            ],
            'website': [
                r'(?:website|web|www)[.\s:]*(?:www\.)?([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})',
                r'(www\.[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})',
            ],
        }
    
    def extract_field(self, text: str, field_name: str, context: str = "") -> List[str]:
        """
        Extract a specific field from text using predefined patterns.
        """
        if field_name not in self.patterns:
            return []
        
        matches = []
        text_clean = self._clean_text_for_extraction(text)
        
        for pattern in self.patterns[field_name]:
            try:
                found = re.findall(pattern, text_clean, re.IGNORECASE | re.MULTILINE)
                if found:
                    if isinstance(found[0], tuple):
                        # Multiple capture groups
                        matches.extend([' '.join(match) for match in found])
                    else:
                        # Single capture group
                        matches.extend(found)
            except Exception as e:
                logger.warning(f"Error applying pattern {pattern} for field {field_name}: {e}")
        
        # Clean and deduplicate matches
        clean_matches = []
        for match in matches:
            clean_match = str(match).strip()
            if clean_match and clean_match not in clean_matches:
                clean_matches.append(clean_match)
        
        return clean_matches
    
    def _clean_text_for_extraction(self, text: str) -> str:
        """Clean text for better pattern matching."""
        if not text:
            return ""
        
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text.strip())
        
        # Handle common OCR errors
        text = text.replace('0', 'O').replace('o', '0')  # Context-dependent
        text = text.replace('|', 'I')
        
        return text
    
    def extract_monetary_amount(self, text: str, context: str = "") -> Optional[MonetaryAmount]:
        """
        Extract monetary amounts from text.
        """
        # Pattern for Indian currency
        patterns = [
            r'(?:rs\.?|₹)\s*([\d,]+(?:\.\d{2})?)',
            r'([\d,]+(?:\.\d{2})?)\s*(?:rs\.?|₹|rupees?)',
            r'inr\s*([\d,]+(?:\.\d{2})?)',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text.lower(), re.IGNORECASE)
            if matches:
                try:
                    # Take the first match
                    amount_str = matches[0].replace(',', '')
                    amount = Decimal(amount_str)
                    return MonetaryAmount(amount=amount, currency="INR")
                except (InvalidOperation, ValueError):
                    continue
        
        return None
    
    def extract_date(self, text: str, context: str = "") -> Optional[date]:
        """
        Extract dates from text.
        """
        for pattern in self.date_patterns:
            matches = re.findall(pattern, text)
            if matches:
                date_str = matches[0]
                parsed_date = self._parse_date_string(date_str)
                if parsed_date:
                    return parsed_date
        
        return None
    
    def _parse_date_string(self, date_str: str) -> Optional[date]:
        """
        Parse various date formats.
        """
        date_formats = [
            '%d/%m/%Y', '%d-%m-%Y', '%d.%m.%Y',
            '%d/%m/%y', '%d-%m-%y', '%d.%m.%y',
            '%d %B %Y', '%d %b %Y',
            '%B %d, %Y', '%b %d, %Y',
            '%Y-%m-%d'
        ]
        
        for fmt in date_formats:
            try:
                parsed = datetime.strptime(date_str.strip(), fmt).date()
                # Validate reasonable date range
                if 1900 <= parsed.year <= 2100:
                    return parsed
            except ValueError:
                continue
        
        return None
    
    def extract_policy_identifiers(self, text: str, tables: List[Any] = None) -> Dict[str, Any]:
        """
        Extract policy identification fields.
        """
        identifiers = {}
        
        # Policy number
        policy_numbers = self.extract_field(text, 'policy_number')
        if policy_numbers:
            identifiers['policy_number'] = policy_numbers[0]
        
        # Proposal number
        proposal_numbers = self.extract_field(text, 'proposal_number')
        if proposal_numbers:
            identifiers['proposal_number'] = proposal_numbers[0]
        
        # UIN
        uins = self.extract_field(text, 'uin')
        if uins:
            identifiers['uin'] = uins[0]
        
        # Insurer name
        insurer_names = self.extract_field(text, 'insurer_name')
        if insurer_names:
            identifiers['insurer_name'] = insurer_names[0]
        
        # Product name
        product_names = self.extract_field(text, 'product_name')
        if product_names:
            identifiers['product_name'] = product_names[0]
        
        return identifiers
    
    def extract_coverage_details(self, text: str, tables: List[Any] = None) -> Dict[str, Any]:
        """
        Extract coverage-related fields.
        """
        coverage = {}
        
        # Sum insured
        sum_insured_matches = self.extract_field(text, 'sum_insured')
        if sum_insured_matches:
            try:
                amount_str = sum_insured_matches[0].replace(',', '')
                amount = Decimal(amount_str)
                coverage['sum_insured'] = MonetaryAmount(amount=amount, currency="INR")
            except (InvalidOperation, ValueError):
                pass
        
        # Room rent limit
        room_rent_matches = self.extract_field(text, 'room_rent_limit')
        if room_rent_matches:
            coverage['room_rent_limit'] = room_rent_matches[0]
        
        # Copay
        copay_matches = self.extract_field(text, 'copay')
        if copay_matches:
            coverage['copay'] = f"{copay_matches[0]}%"
        
        # Deductible
        deductible_matches = self.extract_field(text, 'deductible')
        if deductible_matches:
            try:
                amount_str = deductible_matches[0].replace(',', '')
                amount = Decimal(amount_str)
                coverage['deductible'] = MonetaryAmount(amount=amount, currency="INR")
            except (InvalidOperation, ValueError):
                pass
        
        return coverage
    
    def extract_premium_details(self, text: str, tables: List[Any] = None) -> Optional[Premium]:
        """
        Extract premium breakdown.
        """
        premium_data = {}
        
        # Total premium
        premium_matches = self.extract_field(text, 'premium')
        if premium_matches:
            try:
                amount_str = premium_matches[0].replace(',', '')
                premium_data['total_premium'] = Decimal(amount_str)
            except (InvalidOperation, ValueError):
                pass
        
        # Base premium
        base_premium_matches = self.extract_field(text, 'base_premium')
        if base_premium_matches:
            try:
                amount_str = base_premium_matches[0].replace(',', '')
                premium_data['base_premium'] = Decimal(amount_str)
            except (InvalidOperation, ValueError):
                pass
        
        # Service tax
        tax_matches = self.extract_field(text, 'service_tax')
        if tax_matches:
            try:
                amount_str = tax_matches[0].replace(',', '')
                premium_data['taxes'] = Decimal(amount_str)
            except (InvalidOperation, ValueError):
                pass
        
        # Determine frequency
        if 'annual' in text.lower():
            premium_data['frequency'] = 'Annual'
        elif 'monthly' in text.lower():
            premium_data['frequency'] = 'Monthly'
        elif 'quarterly' in text.lower():
            premium_data['frequency'] = 'Quarterly'
        
        if premium_data:
            return Premium(**premium_data)
        
        return None
    
    def extract_policy_period(self, text: str) -> Optional[PolicyPeriod]:
        """
        Extract policy period information.
        """
        # Try to extract period range
        period_matches = self.extract_field(text, 'policy_period')
        if period_matches and len(period_matches) >= 2:
            start_date = self._parse_date_string(period_matches[0])
            end_date = self._parse_date_string(period_matches[1])
            
            if start_date and end_date:
                return PolicyPeriod(
                    start_date=start_date,
                    end_date=end_date
                )
        
        # Try individual start/end dates
        start_date = None
        end_date = None
        
        start_matches = self.extract_field(text, 'policy_start_date')
        if start_matches:
            start_date = self._parse_date_string(start_matches[0])
        
        end_matches = self.extract_field(text, 'policy_end_date')
        if end_matches:
            end_date = self._parse_date_string(end_matches[0])
        
        if start_date or end_date:
            return PolicyPeriod(
                start_date=start_date,
                end_date=end_date
            )
        
        return None
    
    def extract_proposer_info(self, text: str) -> Optional[Proposer]:
        """
        Extract proposer/policyholder information.
        """
        proposer_data = {}
        
        # Name
        name_matches = self.extract_field(text, 'proposer_name')
        if name_matches:
            proposer_data['name'] = name_matches[0]
        
        # Contact information
        contact_data = {}
        
        phone_matches = self.extract_field(text, 'phone')
        if phone_matches:
            contact_data['phone'] = phone_matches[0]
        
        email_matches = self.extract_field(text, 'email')
        if email_matches:
            contact_data['email'] = email_matches[0]
        
        if contact_data:
            proposer_data['contact'] = Contact(**contact_data)
        
        if proposer_data:
            return Proposer(**proposer_data)
        
        return None
    
    def extract_claims_servicing(self, text: str) -> Optional[ClaimsServicing]:
        """
        Extract claims and servicing information.
        """
        claims_data = {}
        
        # TPA name
        tpa_matches = self.extract_field(text, 'tpa_name')
        if tpa_matches:
            claims_data['tpa_name'] = tpa_matches[0]
        
        # Contact details
        phone_matches = self.extract_field(text, 'phone')
        if phone_matches:
            claims_data['toll_free'] = phone_matches[0]
        
        email_matches = self.extract_field(text, 'email')
        if email_matches:
            claims_data['claim_email'] = email_matches[0]
        
        website_matches = self.extract_field(text, 'website')
        if website_matches:
            claims_data['website'] = website_matches[0]
        
        # Extract periods
        if 'grace period' in text.lower():
            grace_match = re.search(r'grace\s*period[.\s:]*(\d+\s*days?)', text, re.IGNORECASE)
            if grace_match:
                claims_data['grace_period'] = grace_match.group(1)
        
        if 'free look' in text.lower():
            freelook_match = re.search(r'free\s*look[.\s:]*(\d+\s*days?)', text, re.IGNORECASE)
            if freelook_match:
                claims_data['free_look_period'] = freelook_match.group(1)
        
        if claims_data:
            return ClaimsServicing(**claims_data)
        
        return None
    
    def extract_benefits_from_table(self, table_data: Any, table_type: str = "benefits") -> List[BenefitItem]:
        """
        Extract benefits from structured table data.
        """
        benefits = []
        
        if not hasattr(table_data, 'headers') or not hasattr(table_data, 'rows'):
            return benefits
        
        headers = [h.lower().strip() for h in table_data.headers]
        
        # Find relevant columns
        benefit_col = self._find_column_index(headers, ['benefit', 'coverage', 'item', 'description'])
        limit_col = self._find_column_index(headers, ['limit', 'amount', 'sum insured', 'coverage limit'])
        sublimit_col = self._find_column_index(headers, ['sub limit', 'sublimit', 'per incident', 'annual limit'])
        conditions_col = self._find_column_index(headers, ['condition', 'terms', 'remarks', 'notes'])
        
        for row in table_data.rows:
            if len(row) > max(benefit_col or 0, limit_col or 0):
                benefit_text = row[benefit_col] if benefit_col is not None else ""
                limit_text = row[limit_col] if limit_col is not None else ""
                sublimit_text = row[sublimit_col] if sublimit_col is not None else ""
                conditions_text = row[conditions_col] if conditions_col is not None else ""
                
                if benefit_text and benefit_text.strip():
                    benefits.append(BenefitItem(
                        benefit=benefit_text.strip(),
                        limit=limit_text.strip() if limit_text else None,
                        sublimit=sublimit_text.strip() if sublimit_text else None,
                        conditions=conditions_text.strip() if conditions_text else None,
                        page_ref=getattr(table_data, 'page_number', None)
                    ))
        
        return benefits
    
    def extract_waiting_periods_from_table(self, table_data: Any) -> List[WaitingPeriod]:
        """
        Extract waiting periods from structured table data.
        """
        waiting_periods = []
        
        if not hasattr(table_data, 'headers') or not hasattr(table_data, 'rows'):
            return waiting_periods
        
        headers = [h.lower().strip() for h in table_data.headers]
        
        condition_col = self._find_column_index(headers, ['condition', 'disease', 'treatment', 'item'])
        period_col = self._find_column_index(headers, ['waiting period', 'period', 'months', 'days'])
        
        for row in table_data.rows:
            if len(row) > max(condition_col or 0, period_col or 0):
                condition_text = row[condition_col] if condition_col is not None else ""
                period_text = row[period_col] if period_col is not None else ""
                
                if condition_text and condition_text.strip():
                    waiting_periods.append(WaitingPeriod(
                        condition=condition_text.strip(),
                        period=period_text.strip() if period_text else None,
                        page_ref=getattr(table_data, 'page_number', None)
                    ))
        
        return waiting_periods
    
    def extract_exclusions_from_table(self, table_data: Any) -> List[Exclusion]:
        """
        Extract exclusions from structured table data.
        """
        exclusions = []
        
        if not hasattr(table_data, 'headers') or not hasattr(table_data, 'rows'):
            return exclusions
        
        headers = [h.lower().strip() for h in table_data.headers]
        
        exclusion_col = self._find_column_index(headers, ['exclusion', 'not covered', 'excluded', 'item'])
        category_col = self._find_column_index(headers, ['category', 'type', 'class'])
        
        for row in table_data.rows:
            if len(row) > max(exclusion_col or 0, category_col or 0):
                exclusion_text = row[exclusion_col] if exclusion_col is not None else ""
                category_text = row[category_col] if category_col is not None else ""
                
                if exclusion_text and exclusion_text.strip():
                    exclusions.append(Exclusion(
                        exclusion=exclusion_text.strip(),
                        category=category_text.strip() if category_text else None,
                        page_ref=getattr(table_data, 'page_number', None)
                    ))
        
        return exclusions
    
    def _find_column_index(self, headers: List[str], candidates: List[str]) -> Optional[int]:
        """
        Find the index of a column that matches any of the candidates.
        """
        for i, header in enumerate(headers):
            for candidate in candidates:
                if candidate.lower() in header.lower():
                    return i
        return None
    
    def extract_all_fields(self, text: str, tables: List[Any] = None) -> Dict[str, Any]:
        """
        Extract all available fields from text and tables.
        """
        extracted_data = {}
        
        # Extract basic identifiers
        extracted_data.update(self.extract_policy_identifiers(text, tables))
        
        # Extract coverage details
        coverage = self.extract_coverage_details(text, tables)
        extracted_data.update(coverage)
        
        # Extract premium
        premium = self.extract_premium_details(text, tables)
        if premium:
            extracted_data['premium'] = premium
        
        # Extract policy period
        policy_period = self.extract_policy_period(text)
        if policy_period:
            extracted_data['policy_period'] = policy_period
        
        # Extract proposer info
        proposer = self.extract_proposer_info(text)
        if proposer:
            extracted_data['proposer'] = proposer
        
        # Extract claims servicing
        claims_servicing = self.extract_claims_servicing(text)
        if claims_servicing:
            extracted_data['claims_servicing'] = claims_servicing
        
        # Extract from tables if available
        if tables:
            all_benefits = []
            all_waiting_periods = []
            all_exclusions = []
            
            for table in tables:
                if hasattr(table, 'table_type'):
                    if table.table_type == 'benefits':
                        all_benefits.extend(self.extract_benefits_from_table(table))
                    elif table.table_type == 'waiting_periods':
                        all_waiting_periods.extend(self.extract_waiting_periods_from_table(table))
                    elif table.table_type == 'exclusions':
                        all_exclusions.extend(self.extract_exclusions_from_table(table))
            
            if all_benefits:
                extracted_data['benefits_table'] = all_benefits
            if all_waiting_periods:
                extracted_data['waiting_periods'] = all_waiting_periods
            if all_exclusions:
                extracted_data['exclusions'] = all_exclusions
        
        return extracted_data


def extract_fields_from_document(text: str, tables: List[Any] = None, 
                               config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Main function to extract fields from document text and tables.
    """
    extractor = FieldExtractor()
    return extractor.extract_all_fields(text, tables)
