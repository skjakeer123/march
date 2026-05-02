"""
Pydantic models for insurance policy data extraction schema.
"""
from datetime import date, datetime
from decimal import Decimal
from typing import Dict, List, Optional, Union, Any
from enum import Enum

from pydantic import BaseModel, Field, validator


class DocumentType(str, Enum):
    BROCHURE = "brochure"
    POLICY_WORDING = "policy_wording"
    POLICY_SCHEDULE = "policy_schedule"
    PROPOSAL_FORM = "proposal_form"
    CLAIM_FORM = "claim_form"
    OTHER = "other"


class Currency(str, Enum):
    INR = "INR"
    USD = "USD"
    EUR = "EUR"


class Frequency(str, Enum):
    ANNUAL = "Annual"
    MONTHLY = "Monthly"
    QUARTERLY = "Quarterly"
    HALF_YEARLY = "Half-Yearly"


class Relation(str, Enum):
    SELF = "Self"
    SPOUSE = "Spouse"
    SON = "Son"
    DAUGHTER = "Daughter"
    FATHER = "Father"
    MOTHER = "Mother"
    FATHER_IN_LAW = "Father-in-Law"
    MOTHER_IN_LAW = "Mother-in-Law"
    OTHER = "Other"


class Gender(str, Enum):
    MALE = "Male"
    FEMALE = "Female"
    OTHER = "Other"


class Address(BaseModel):
    """Address information."""
    line1: Optional[str] = None
    line2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    country: Optional[str] = "India"


class Contact(BaseModel):
    """Contact information."""
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[Address] = None


class Proposer(BaseModel):
    """Proposer/policyholder information."""
    name: Optional[str] = None
    contact: Optional[Contact] = None
    pan: Optional[str] = None
    aadhaar: Optional[str] = None


class InsuredMember(BaseModel):
    """Individual insured member details."""
    name: Optional[str] = None
    relation: Optional[Relation] = None
    gender: Optional[Gender] = None
    dob: Optional[date] = None
    age: Optional[int] = None
    sum_insured: Optional[Decimal] = None
    premium: Optional[Decimal] = None


class MonetaryAmount(BaseModel):
    """Monetary amount with currency."""
    amount: Optional[Decimal] = None
    currency: Currency = Currency.INR

    @validator('amount', pre=True)
    def parse_amount(cls, v):
        if v is None:
            return None
        if isinstance(v, str):
            # Remove common currency symbols and separators
            v = v.replace('₹', '').replace(',', '').replace(' ', '').strip()
            if v == '' or v == '-' or v.upper() == 'NA':
                return None
        try:
            return Decimal(str(v))
        except:
            return None


class PolicyPeriod(BaseModel):
    """Policy period information."""
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    term_years: Optional[int] = None

    @validator('term_years', pre=True, always=True)
    def calculate_term(cls, v, values):
        if v is not None:
            return v
        start = values.get('start_date')
        end = values.get('end_date')
        if start and end:
            return (end - start).days // 365
        return None


class Premium(BaseModel):
    """Premium breakdown."""
    frequency: Optional[Frequency] = None
    base_premium: Optional[Decimal] = None
    taxes: Optional[Decimal] = None
    loading: Optional[Decimal] = None
    discount: Optional[Decimal] = None
    total_premium: Optional[Decimal] = None
    currency: Currency = Currency.INR

    @validator('base_premium', 'taxes', 'loading', 'discount', 'total_premium', pre=True)
    def parse_decimal(cls, v):
        if v is None:
            return None
        if isinstance(v, str):
            v = v.replace('₹', '').replace(',', '').replace(' ', '').strip()
            if v == '' or v == '-' or v.upper() == 'NA':
                return None
        try:
            return Decimal(str(v))
        except:
            return None


class BenefitItem(BaseModel):
    """Individual benefit/coverage item."""
    benefit: str
    limit: Optional[str] = None
    sublimit: Optional[str] = None
    conditions: Optional[str] = None
    page_ref: Optional[int] = None
    bbox: Optional[Dict[str, float]] = None  # bounding box coordinates


class WaitingPeriod(BaseModel):
    """Waiting period information."""
    condition: str
    period: Optional[str] = None
    page_ref: Optional[int] = None


class Exclusion(BaseModel):
    """Policy exclusion."""
    exclusion: str
    category: Optional[str] = None  # e.g., "General", "Specific", "Permanent"
    page_ref: Optional[int] = None


class SubLimit(BaseModel):
    """Sub-limit information."""
    item: str
    limit: Optional[str] = None
    notes: Optional[str] = None
    page_ref: Optional[int] = None


class Rider(BaseModel):
    """Policy rider/add-on."""
    name: str
    sum_insured: Optional[Decimal] = None
    premium: Optional[Decimal] = None
    description: Optional[str] = None


class ClaimsServicing(BaseModel):
    """Claims and servicing information."""
    tpa_name: Optional[str] = None
    claim_email: Optional[str] = None
    toll_free: Optional[str] = None
    website: Optional[str] = None
    grace_period: Optional[str] = None
    free_look_period: Optional[str] = None


class TableData(BaseModel):
    """Extracted table with metadata."""
    table_type: str  # e.g., "benefits", "premium", "waiting_periods"
    headers: List[str]
    rows: List[List[str]]
    page_ref: Optional[int] = None
    bbox: Optional[Dict[str, float]] = None
    confidence: Optional[float] = None


class ExtractionMetadata(BaseModel):
    """Extraction process metadata."""
    extraction_confidence: Optional[float] = None
    field_confidences: Dict[str, float] = Field(default_factory=dict)
    method_trace: Dict[str, str] = Field(default_factory=dict)  # field -> extraction method
    processing_time: Optional[float] = None
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class PolicyData(BaseModel):
    """Complete insurance policy data structure."""
    
    # Document metadata
    document_id: Optional[str] = None
    insurer_name: Optional[str] = None
    product_name: Optional[str] = None
    uin: Optional[str] = None  # Unique Identification Number
    version_or_issue_date: Optional[date] = None
    document_type: Optional[DocumentType] = None
    source_path: Optional[str] = None
    total_pages: Optional[int] = None
    
    # Policy identifiers
    policy_number: Optional[str] = None
    proposal_number: Optional[str] = None
    customer_id: Optional[str] = None
    tpa_id: Optional[str] = None
    
    # Parties
    proposer: Optional[Proposer] = None
    insured_members: List[InsuredMember] = Field(default_factory=list)
    
    # Coverage details
    plan_variant: Optional[str] = None
    policy_period: Optional[PolicyPeriod] = None
    sum_insured: Optional[MonetaryAmount] = None
    deductible: Optional[MonetaryAmount] = None
    copay: Optional[str] = None  # e.g., "10%" or "20%"
    room_rent_limit: Optional[str] = None
    no_claim_bonus: Optional[str] = None
    restore_benefit: Optional[str] = None
    riders: List[Rider] = Field(default_factory=list)
    
    # Premium
    premium: Optional[Premium] = None
    
    # Benefits and coverage tables
    benefits_table: List[BenefitItem] = Field(default_factory=list)
    waiting_periods: List[WaitingPeriod] = Field(default_factory=list)
    exclusions: List[Exclusion] = Field(default_factory=list)
    sub_limits: List[SubLimit] = Field(default_factory=list)
    
    # Claims and servicing
    claims_servicing: Optional[ClaimsServicing] = None
    
    # Legal and compliance
    policy_wording_section_refs: List[str] = Field(default_factory=list)
    disclaimers: List[str] = Field(default_factory=list)
    
    # Raw extracted tables
    raw_tables: List[TableData] = Field(default_factory=list)
    
    # Extraction metadata
    extraction_metadata: Optional[ExtractionMetadata] = None
    
    # Original ingestion data (for backward compatibility)
    pages: List[Dict[str, Any]] = Field(default_factory=list)
    is_scanned: Optional[bool] = None
    
    class Config:
        json_encoders = {
            Decimal: lambda v: float(v) if v is not None else None,
            date: lambda v: v.isoformat() if v is not None else None,
            datetime: lambda v: v.isoformat() if v is not None else None,
        }


class ExtractionResult(BaseModel):
    """Result of policy extraction process."""
    success: bool
    policy_data: Optional[PolicyData] = None
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    processing_time: Optional[float] = None
    
    
class ExtractionConfig(BaseModel):
    """Configuration for extraction process."""
    
    # OCR settings
    use_ocr: bool = True
    ocr_confidence_threshold: float = 0.7
    use_gemini_ocr: bool = True
    gemini_model: str = "gemini-1.5-flash"
    
    # Layout analysis
    use_layout_analysis: bool = True
    layout_model: str = "detectron2"  # or "doctr"
    
    # Docling enhanced processing
    use_docling: bool = True
    docling_fallback: bool = True  # Fallback to standard processing if Docling fails
    
    # Smart extraction methods
    use_gemini_smart_extraction: bool = True  # Use Gemini VLM for intelligent extraction
    extraction_method: str = "hybrid"  # "pattern", "gemini_vlm", "hybrid"
    
    # Table extraction
    use_table_extraction: bool = True
    table_detection_model: str = "tatr"  # Table Transformer
    
    # LLM normalization
    use_llm_normalization: bool = True
    llm_model: str = "gemini-1.5-pro"
    llm_temperature: float = 0.0
    
    # Validation
    enable_business_validation: bool = True
    confidence_threshold: float = 0.8
    
    # Processing limits
    max_pages: int = -1  # -1 for no limit
    timeout_seconds: int = 300
    
    # Output settings
    save_intermediate_results: bool = True
    save_page_images: bool = False
    image_dpi: int = 300
