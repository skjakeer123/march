# Health Insurance Schema Migration Plan

**Version:** 2.0
**Date:** January 2026
**Status:** Planning Phase

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Key Principles](#key-principles)
3. [Data Gap Analysis](#data-gap-analysis)
4. [Web Scraping Phase](#web-scraping-phase)
5. [Data Enrichment Pipeline](#data-enrichment-pipeline)
6. [Database Schema](#database-schema)
7. [UI Feature Mapping](#ui-feature-mapping)
8. [Implementation Steps](#implementation-steps)
9. [File Changes Summary](#file-changes-summary)
10. [Testing Plan](#testing-plan)

---

## Executive Summary

This plan migrates the database to the new comprehensive health insurance schema while keeping the UI display unchanged.

**What this migration does:**
- Store **ALL fields** from the new schema in the database (unchanged)
- Add **premium_value** field to the database
- **Enrich missing data** (CSR, solvency, hospital network) via web scraping
- **UI displays same 18 features** - just maps from new schema fields
- Load **57 extracted policy JSON files** into the new structure

---

## Key Principles

| Principle | Description |
|-----------|-------------|
| **Schema unchanged** | Use the full JSON schema exactly as provided - no modifications |
| **Add premium field** | Add `premium_value` field to store premium amounts |
| **UI unchanged** | Same 18 features displayed in same 3 categories |
| **Mapping layer** | Backend transforms schema fields to UI feature format |
| **Web scraping** | Fill null values for CSR, solvency, hospital network |

---

## Data Gap Analysis

### Missing Data in Extracted JSONs

All 57 extracted files have **null values** for:

| Field | Location in Schema | Action |
|-------|-------------------|--------|
| `claim_settlement_ratio` | `provider_information` | Web scraping |
| `solvency_ratio` | `provider_information` | Web scraping |
| `network_hospitals_count` | `provider_information` | Web scraping |
| `incurred_claim_ratio` | `provider_information` | Web scraping |
| `grievance_ratio` | `provider_information` | Web scraping |
| `indicative_premium` | `core_financials.premium_details` | Web scraping / manual |

### Current Web Scraping Data Available

**CSR Data (11 insurers in `csr_results.json`):**
- Reliance, Edelweiss, Magma HDI, Bajaj Allianz, Tata AIG
- Aditya Birla, New India, IFFCO Tokio, Niva Bupa, Cholamandalam, Galaxy

**Hospital Network (11 insurers in `network_hospital_results.json`):**
- Same 11 insurers as above

### Missing Insurers (Need to Add to Scrapers)

| Insurer | Policies in Data | Needs Scraping |
|---------|------------------|----------------|
| Star Health | 12 | Yes |
| HDFC Ergo | 3 | Yes |
| Care Health | 8 | Yes |
| ICICI Lombard | 6 | Yes |
| Digit | 2 | Yes |

---

## Web Scraping Phase

### Step 1: Extend CSR Scraper

**File:** `web_scraping_pipeline/scrapers/csr_scraper.py`

Add missing insurers to `INSURER_MAPPING` and `csr_data_map`:

```python
# Add to INSURER_MAPPING
"STAR HEALTH": ["Star Health and Allied Insurance", "Star Health"],
"HDFC ERGO": ["HDFC ERGO General Insurance", "HDFC Ergo"],
"CARE HEALTH": ["Care Health Insurance", "Care Insurance"],
"ICICI LOMBARD": ["ICICI Lombard General Insurance"],
"DIGIT": ["Go Digit General Insurance", "Digit Insurance"],

# Add to csr_data_map (research from IRDAI FY 2023-24)
"STAR HEALTH": CSRData(insurer_name="STAR HEALTH", csr_percentage=89.12, ...),
"HDFC ERGO": CSRData(insurer_name="HDFC ERGO", csr_percentage=94.85, ...),
"CARE HEALTH": CSRData(insurer_name="CARE HEALTH", csr_percentage=87.23, ...),
"ICICI LOMBARD": CSRData(insurer_name="ICICI LOMBARD", csr_percentage=91.42, ...),
"DIGIT": CSRData(insurer_name="DIGIT", csr_percentage=93.56, ...),
```

### Step 2: Extend Hospital Network Scraper

**File:** `web_scraping_pipeline/scrapers/network_hospital_scraper.py`

Add hospital counts for missing insurers:

```python
{"insurer_name": "STAR HEALTH", "hospital_count": 14000, ...},
{"insurer_name": "HDFC ERGO", "hospital_count": 13000, ...},
{"insurer_name": "CARE HEALTH", "hospital_count": 18500, ...},
{"insurer_name": "ICICI LOMBARD", "hospital_count": 10000, ...},
{"insurer_name": "DIGIT", "hospital_count": 10500, ...},
```

### Step 3: Create Solvency Scraper (New)

**File:** `web_scraping_pipeline/scrapers/solvency_scraper.py`

```python
SOLVENCY_DATA = {
    "STAR HEALTH": 1.91,
    "HDFC ERGO": 1.78,
    "CARE HEALTH": 1.82,
    "ICICI LOMBARD": 2.43,
    "DIGIT": 2.15,
    "NIVA BUPA": 1.89,
    "ADITYA BIRLA": 1.76,
    "BAJAJ ALLIANZ": 2.89,
    # ... etc
}
```

---

## Data Enrichment Pipeline

### Enrichment Script

**New File:** `scripts/enrich_policy_data.py`

```python
def enrich_policy(policy: dict, scraped_data: dict) -> dict:
    """Enrich policy with scraped provider metrics"""
    provider_name = policy['provider_information']['provider_name']
    insurer_key = normalize_insurer_name(provider_name)

    # Fill in null values from scraped data
    if insurer_key in scraped_data['csr']:
        policy['provider_information']['claim_settlement_ratio'] = \
            scraped_data['csr'][insurer_key]['csr_percentage']

    if insurer_key in scraped_data['hospitals']:
        policy['provider_information']['network_hospitals_count'] = \
            scraped_data['hospitals'][insurer_key]['hospital_count']

    if insurer_key in scraped_data['solvency']:
        policy['provider_information']['solvency_ratio'] = \
            scraped_data['solvency'][insurer_key]

    return policy
```

### Data Flow

```
extracted_policies_v2/*.json     +     Web Scraping Results
        │                                      │
        └──────────────┬───────────────────────┘
                       ▼
              Enrichment Script
                       │
                       ▼
           enriched_policies_v2/*.json
                       │
                       ▼
                 Data Loader
                       │
                       ▼
               policies_v2 table
                 (SQLite DB)
```

---

## Database Schema

### Approach: Store Full Schema + Add Premium Field

The database will store the **complete new schema as-is**, with one addition:

- Add `premium_value` field for storing premium amounts

### Table Structure: `policies_v2`

```sql
CREATE TABLE policies_v2 (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    -- =============================================
    -- INDEXED COLUMNS (extracted for fast queries)
    -- =============================================

    -- From provider_information
    provider_id TEXT NOT NULL,
    provider_name TEXT NOT NULL,
    claim_settlement_ratio REAL,
    incurred_claim_ratio REAL,
    solvency_ratio REAL,
    network_hospitals_count INTEGER,
    grievance_ratio REAL,

    -- From policy_identification
    policy_id TEXT UNIQUE NOT NULL,
    plan_name TEXT NOT NULL,
    product_uin TEXT NOT NULL,
    policy_category TEXT,
    plan_variant TEXT,
    effective_date DATE,
    version TEXT,

    -- From core_financials
    sum_insured_min INTEGER,
    sum_insured_max INTEGER,
    indicative_premium REAL,
    premium_value REAL,            -- ADDED FIELD
    tax_benefit_80d BOOLEAN,
    free_look_period_days INTEGER,
    grace_period_days INTEGER,

    -- From waiting_periods
    initial_waiting_days INTEGER,
    ped_waiting_months INTEGER,
    specific_ailments_months INTEGER,
    maternity_waiting_months INTEGER,

    -- From hospitalization_limits.room_rent
    room_rent_limit_type TEXT,
    room_rent_limit_value REAL,
    room_rent_category TEXT,

    -- From cost_sharing.copay
    copay_applicable BOOLEAN,
    copay_base_percentage REAL,

    -- Quick filter flags (derived)
    has_maternity_cover BOOLEAN,
    has_opd_cover BOOLEAN,
    has_restoration_benefit BOOLEAN,
    has_no_claim_bonus BOOLEAN,
    has_daycare_procedures BOOLEAN,
    has_domiciliary BOOLEAN,

    -- =============================================
    -- JSON COLUMNS (store full nested structures)
    -- =============================================

    provider_information JSON,
    policy_identification JSON,
    eligibility_criteria JSON,
    core_financials JSON,
    hospitalization_limits JSON,
    coverage_benefits JSON,
    no_claim_bonus JSON,
    waiting_periods JSON,
    cost_sharing JSON,
    disease_sublimits JSON,
    exclusions JSON,
    addons_and_riders JSON,
    claim_process JSON,
    portability JSON,
    metadata JSON,

    -- Full document for RAG
    full_policy_json JSON NOT NULL,

    -- Tracking
    source_file TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for common queries
CREATE INDEX idx_v2_provider ON policies_v2(provider_name);
CREATE INDEX idx_v2_category ON policies_v2(policy_category);
CREATE INDEX idx_v2_sum_insured ON policies_v2(sum_insured_min, sum_insured_max);
CREATE INDEX idx_v2_csr ON policies_v2(claim_settlement_ratio DESC);
CREATE INDEX idx_v2_premium ON policies_v2(premium_value);
```

---

## UI Feature Mapping

### Current UI Features (Keep Unchanged)

The UI displays **18 features** in **3 categories**. The backend will map schema fields to these exact features.

#### Must Have (6 features)

| Feature | Schema Field | Display Format |
|---------|--------------|----------------|
| Claim Settlement Ratio | `provider_information.claim_settlement_ratio` | `"{value}%"` |
| Hospital Network | `provider_information.network_hospitals_count` | `"{value:,}"` |
| Room Rent | `hospitalization_limits.room_rent.limit_type` | Text value |
| Copayment | `cost_sharing.copay.base_percentage` | `"{value}%"` or `"None"` |
| Restoration Benefit | `coverage_benefits.restoration_benefit.restoration_percentage` | `"{value}%"` |
| Post Hospitalisation Coverage | `coverage_benefits.in_patient_hospitalization.post_hospitalization_days` | `"{value} days"` |

#### Good To Have (7 features)

| Feature | Schema Field | Display Format |
|---------|--------------|----------------|
| Waiting Period | `waiting_periods.initial_waiting_days` | `"{value} days"` |
| No Claim Bonus | `no_claim_bonus.bonus_percentage_per_year` | `"{value}% per year"` |
| Disease Sub limits | `disease_sublimits` (array length) | Count or `"None"` |
| Alternate Treatment Coverage | `coverage_benefits.ayush_treatment.is_covered` | `"Yes"` / `"No"` |
| Maternity Care | `coverage_benefits.maternity_cover.is_available` | Wait period or `"No"` |
| Newborn Care | `coverage_benefits.newborn_cover.is_covered` | `"Day {from_day}"` |
| Health Checkups | `coverage_benefits.annual_health_checkup.is_available` | `"Yes"` / `"No"` |

#### Add On (5 features)

| Feature | Schema Field | Display Format |
|---------|--------------|----------------|
| Domiciliary | `coverage_benefits.domiciliary_hospitalization.is_covered` | `"Yes"` / `"No"` |
| Outpatient Department | `coverage_benefits.opd_cover.is_available` | Limit or `"No"` |
| Lifelong Renewal | `eligibility_criteria.entry_age.max_renewal_age` | null = `"Yes"` |
| Critical Illness Rider | `addons_and_riders` (search for "critical") | `"Available"` |
| Accident & Disability Rider | `addons_and_riders` (search for "accident") | `"Available"` |

### Transformer Implementation

**File:** `backend/transformers.py`

```python
class PolicyTransformer:
    """Maps full schema to UI feature arrays"""

    @staticmethod
    def to_comparison_format(policy: dict) -> dict:
        """Transform for PolicyComparisonModern component"""
        return {
            "id": policy["policy_id"],
            "name": policy["plan_name"],
            "company": policy["provider_name"],
            "rating": PolicyTransformer._calc_rating(policy),
            "mustHave": PolicyTransformer._must_have(policy),
            "goodToHave": PolicyTransformer._good_to_have(policy),
            "addOns": PolicyTransformer._addons(policy),
        }

    @staticmethod
    def _must_have(p: dict) -> list:
        features = []
        pi = p.get("provider_information", {})
        hl = p.get("hospitalization_limits", {})
        cs = p.get("cost_sharing", {})
        cb = p.get("coverage_benefits", {})

        # 1. Claim Settlement Ratio
        csr = pi.get("claim_settlement_ratio")
        features.append(f"Claim Settlement Ratio: {csr}%" if csr else "Claim Settlement Ratio")

        # 2. Hospital Network
        hosp = pi.get("network_hospitals_count")
        features.append(f"Hospital Network: {hosp:,}" if hosp else "Hospital Network")

        # 3. Room Rent
        rr = hl.get("room_rent", {}).get("limit_type", "")
        features.append(f"Room Rent: {rr}" if rr else "Room Rent")

        # 4. Copayment
        copay = cs.get("copay", {})
        if copay.get("is_applicable"):
            features.append(f"Copayment: {copay.get('base_percentage', 0)}%")
        else:
            features.append("Copayment: None")

        # 5. Restoration Benefit
        rest = cb.get("restoration_benefit", {})
        if rest.get("is_available"):
            features.append(f"Restoration Benefit: {rest.get('restoration_percentage', 100)}%")
        else:
            features.append("Restoration Benefit")

        # 6. Post Hospitalisation Coverage
        iph = cb.get("in_patient_hospitalization", {})
        post = iph.get("post_hospitalization_days", 0)
        features.append(f"Post Hospitalisation Coverage: {post} days" if post else "Post Hospitalisation Coverage")

        return features
```

---

## Implementation Steps

### Phase 0: Web Scraping & Enrichment

| Step | Task | Output |
|------|------|--------|
| 0.1 | Extend `csr_scraper.py` with missing insurers | Updated `csr_results.json` |
| 0.2 | Extend `network_hospital_scraper.py` | Updated `network_hospital_results.json` |
| 0.3 | Create `solvency_scraper.py` | New `solvency_results.json` |
| 0.4 | Create `scripts/enrich_policy_data.py` | `enriched_policies_v2/` folder |
| 0.5 | Run enrichment on all 57 policies | Policies with filled metrics |

### Phase 1: Database Setup

| Step | Task | Output |
|------|------|--------|
| 1.1 | Create `scripts/create_schema_v2.sql` | SQL DDL file |
| 1.2 | Create `scripts/load_policies_v2.py` | Data loader script |
| 1.3 | Run loader on enriched JSONs | `policies_v2` table populated |

### Phase 2: Backend Updates

| Step | Task | Output |
|------|------|--------|
| 2.1 | Create `backend/transformers.py` | UI feature mapping |
| 2.2 | Update `backend/database.py` | PolicyDatabaseV2 class |
| 2.3 | Update `backend/api.py` | v2 endpoints |
| 2.4 | Update `backend/sql_generator.py` | Schema description for LLM |

### Phase 3: Testing

| Step | Task | Output |
|------|------|--------|
| 3.1 | Verify all 57 policies loaded | Data validation |
| 3.2 | Test UI displays same 18 features | UI verification |
| 3.3 | Test LLM query generation | SQL validation |

---

## File Changes Summary

| File | Change | Description |
|------|--------|-------------|
| `web_scraping_pipeline/scrapers/csr_scraper.py` | MODIFY | Add missing insurers |
| `web_scraping_pipeline/scrapers/network_hospital_scraper.py` | MODIFY | Add missing insurers |
| `web_scraping_pipeline/scrapers/solvency_scraper.py` | NEW | Solvency ratio scraper |
| `scripts/enrich_policy_data.py` | NEW | Merge scraped data with JSONs |
| `scripts/create_schema_v2.sql` | NEW | Database DDL |
| `scripts/load_policies_v2.py` | NEW | Load JSONs to database |
| `backend/transformers.py` | NEW | Map schema to UI features |
| `backend/database.py` | MODIFY | Add PolicyDatabaseV2 |
| `backend/api.py` | MODIFY | Add v2 endpoints |
| `backend/sql_generator.py` | MODIFY | Update schema description |

### Files NOT Changed

- `ui/src/components/*` - **All UI components unchanged**
- `ui/src/utils/constants.js` - **Feature list unchanged**
- Schema stored in DB exactly as provided

---

## Testing Plan

### Checklist

**Data Verification:**
- [ ] All 57 policies loaded into `policies_v2`
- [ ] CSR populated for all insurers (no nulls)
- [ ] Hospital network populated (no nulls)
- [ ] Solvency ratio populated
- [ ] Premium value field populated where available

**UI Verification:**
- [ ] Must Have tab shows exactly 6 features
- [ ] Good To Have tab shows exactly 7 features
- [ ] Add On tab shows exactly 5 features
- [ ] Feature names identical to current
- [ ] Values display correctly

**API Verification:**
- [ ] `/api/v2/policies` returns correct format
- [ ] `/api/v2/compare` returns comparison format
- [ ] LLM generates valid SQL for new schema

---

## Appendix: Premium Value Sources

Options for populating `premium_value`:

1. **Web scraping** from insurer websites (quote calculators)
2. **Manual entry** from policy brochures
3. **API integration** with aggregator sites
4. **Leave null** and populate on demand

---

**Document End**
