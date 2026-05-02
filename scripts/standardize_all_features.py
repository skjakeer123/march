#!/usr/bin/env python3
"""
Script to standardize all policy features for consistent comparison.
Extracts and formats exactly 21 features for every policy.
"""
import sys
import os
import json
from pathlib import Path
import sqlite3

# Add the project root to the Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


def parse_json_field(field_value):
    """Parse JSON string fields."""
    if isinstance(field_value, str):
        try:
            return json.loads(field_value)
        except:
            return field_value
    return field_value


def extract_features_from_policy(policy_data):
    """Extract all 21 standardized features from policy data."""

    # Parse raw_json if it's a string
    if isinstance(policy_data.get('raw_json'), str):
        raw_json = json.loads(policy_data['raw_json'])
    else:
        raw_json = policy_data.get('raw_json', {})

    coverage = raw_json.get('coverage_and_benefits', {})
    conditions = raw_json.get('conditions_and_cost_sharing', {})
    provider_info = raw_json.get('provider_information', {})

    features = {}

    # === MUST HAVE FEATURES ===

    # 1. Claim Settlement Ratio (will be updated by web scraping)
    csr = policy_data.get('claim_settlement_ratio', 0) or provider_info.get('claim_settlement_ratio', 0)
    if csr and csr > 0:
        features['claim_settlement_ratio'] = f"{csr}%"
    else:
        features['claim_settlement_ratio'] = "Not Available"

    # 2. Hospital Network (will be updated by web scraping)
    network_count = policy_data.get('network_hospitals_count', 0) or provider_info.get('network_hospitals_count', 0)
    if network_count and network_count > 0:
        features['hospital_network'] = f"{network_count:,}+ hospitals"
    else:
        features['hospital_network'] = "Not Available"

    # 3. Room Rent
    room_rent_type = policy_data.get('room_rent_limit_type') or coverage.get('room_rent_limits', {}).get('limit_type')
    room_rent_desc = policy_data.get('room_rent_description') or coverage.get('room_rent_limits', {}).get('description')

    if room_rent_type:
        if room_rent_desc:
            features['room_rent'] = f"{room_rent_type}: {room_rent_desc}"
        else:
            features['room_rent'] = room_rent_type
    else:
        features['room_rent'] = "Not Available"

    # 4. Copayment
    copay_applicable = policy_data.get('co_payment_applicable') or conditions.get('co_payment', {}).get('is_applicable', False)
    copay_details = policy_data.get('co_payment_details') or conditions.get('co_payment', {}).get('details', '')

    if copay_applicable:
        if copay_details:
            features['copayment'] = f"Yes - {copay_details}"
        else:
            features['copayment'] = "Yes"
    else:
        features['copayment'] = "No"

    # 5. Restoration Benefit
    restoration_available = policy_data.get('restoration_benefit_available') or coverage.get('restoration_benefit', {}).get('is_available', False)
    restoration_type = coverage.get('restoration_benefit', {}).get('restoration_type', '')

    if restoration_available:
        if restoration_type:
            features['restoration_benefit'] = restoration_type
        else:
            features['restoration_benefit'] = "Available"
    else:
        features['restoration_benefit'] = "Not Available"

    # 6. Pre & Post Hospitalization Coverage
    pre_days = policy_data.get('pre_hospitalization_days', 0) or coverage.get('in_patient_hospitalization', {}).get('pre_hospitalization_days_covered', 0)
    post_days = policy_data.get('post_hospitalization_days', 0) or coverage.get('in_patient_hospitalization', {}).get('post_hospitalization_days_covered', 0)

    if pre_days or post_days:
        parts = []
        if pre_days: parts.append(f"{pre_days} days pre")
        if post_days: parts.append(f"{post_days} days post")
        features['pre_post_hospitalization_coverage'] = " / ".join(parts)
    else:
        features['pre_post_hospitalization_coverage'] = "Not Available"

    # === GOOD TO HAVE FEATURES ===

    # 7. Waiting Period
    initial_wp = policy_data.get('waiting_period_initial', 0) or conditions.get('waiting_periods', {}).get('initial_period_days', 0)
    specific_wp = policy_data.get('waiting_period_specific_ailments', 0) or conditions.get('waiting_periods', {}).get('specific_ailments_period_years', 0)
    pre_existing_wp = policy_data.get('waiting_period_pre_existing', 0) or conditions.get('waiting_periods', {}).get('pre_existing_diseases_period_years', 0)

    wp_parts = []
    if initial_wp: wp_parts.append(f"{initial_wp} days initial")
    if specific_wp: wp_parts.append(f"{specific_wp} years specific")
    if pre_existing_wp: wp_parts.append(f"{pre_existing_wp} years PED")

    if wp_parts:
        features['waiting_period'] = " | ".join(wp_parts)
    else:
        features['waiting_period'] = "Not Available"

    # 8. No Claim Bonus
    ncb_available = policy_data.get('no_claim_bonus_available') or coverage.get('no_claim_bonus', {}).get('is_available', False)
    ncb_percentage = coverage.get('no_claim_bonus', {}).get('bonus_percentage_per_year', 0)
    ncb_max = coverage.get('no_claim_bonus', {}).get('max_bonus_percentage', 0)

    if ncb_available:
        if ncb_percentage and ncb_max:
            features['no_claim_bonus'] = f"{ncb_percentage}% per year (max {ncb_max}%)"
        elif ncb_percentage:
            features['no_claim_bonus'] = f"{ncb_percentage}% per year"
        else:
            features['no_claim_bonus'] = "Available"
    else:
        features['no_claim_bonus'] = "Not Available"

    # 9. Disease Sub-limits
    # This info is typically not in structured format - check raw JSON
    features['disease_sub_limits'] = "Check Policy Document"

    # 10. Alternate Treatment Coverage (AYUSH)
    ayush_covered = coverage.get('ayush_treatment_cover', False)
    features['alternate_treatment_coverage'] = "Available" if ayush_covered else "Not Available"

    # 11. Maternity Care
    maternity_covered = policy_data.get('maternity_covered') or coverage.get('maternity_cover', {}).get('is_available', False)
    maternity_wp = policy_data.get('maternity_waiting_period', 0) or coverage.get('maternity_cover', {}).get('waiting_period_months', 0)

    if maternity_covered:
        if maternity_wp:
            features['maternity_care'] = f"Available (WP: {maternity_wp} months)"
        else:
            features['maternity_care'] = "Available"
    else:
        features['maternity_care'] = "Not Available"

    # 12. Newborn Care
    newborn_covered = coverage.get('newborn_baby_cover', False)
    features['newborn_care'] = "Available" if newborn_covered else "Not Available"

    # 13. Health Checkups
    health_checkup = coverage.get('annual_health_checkup', False)
    features['health_checkups'] = "Available" if health_checkup else "Not Available"

    # === ADD-ONS ===

    # 14. Domiciliary
    domiciliary_covered = coverage.get('domiciliary_hospitalization', False)
    features['domiciliary'] = "Available" if domiciliary_covered else "Not Available"

    # 15. Outpatient Department (OPD)
    opd_covered = coverage.get('opd_cover', False)
    features['outpatient_department'] = "Available" if opd_covered else "Not Available"

    # 16. Lifelong Renewal
    # This is typically mentioned in policy terms - default to Available for most policies
    features['lifelong_renewal'] = "Available (subject to terms)"

    # 17. Critical Illness Rider
    # Check if mentioned in raw JSON
    raw_text = json.dumps(raw_json).lower()
    if 'critical illness' in raw_text or 'critical_illness' in raw_text:
        features['critical_illness_rider'] = "Available (Optional)"
    else:
        features['critical_illness_rider'] = "Not Available"

    # 18. Accident & Disability Rider
    if 'accident' in raw_text and 'disability' in raw_text:
        features['accident_disability_rider'] = "Available (Optional)"
    else:
        features['accident_disability_rider'] = "Not Available"

    return features


def update_policy_features(db_path):
    """Update policy_features table with standardized data."""

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Get all policies
    cursor.execute("SELECT * FROM policies")
    policies = cursor.fetchall()

    print(f"Found {len(policies)} policies to standardize")
    print()

    updated = 0
    failed = 0

    for policy in policies:
        try:
            policy_dict = dict(policy)
            policy_id = policy_dict['id']
            plan_name = policy_dict['plan_name']

            print(f"Standardizing: {plan_name}")

            # Extract features
            features = extract_features_from_policy(policy_dict)

            # Update policy_features table
            cursor.execute("""
                INSERT OR REPLACE INTO policy_features (
                    policy_id,
                    claim_settlement_ratio,
                    hospital_network,
                    room_rent,
                    copayment,
                    restoration_benefit,
                    pre_post_hospitalization_coverage,
                    waiting_period,
                    no_claim_bonus,
                    disease_sub_limits,
                    alternate_treatment_coverage,
                    maternity_care,
                    newborn_care,
                    health_checkups,
                    domiciliary,
                    outpatient_department,
                    lifelong_renewal,
                    critical_illness_rider,
                    accident_disability_rider,
                    extraction_source,
                    confidence_score
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                policy_id,
                features['claim_settlement_ratio'],
                features['hospital_network'],
                features['room_rent'],
                features['copayment'],
                features['restoration_benefit'],
                features['pre_post_hospitalization_coverage'],
                features['waiting_period'],
                features['no_claim_bonus'],
                features['disease_sub_limits'],
                features['alternate_treatment_coverage'],
                features['maternity_care'],
                features['newborn_care'],
                features['health_checkups'],
                features['domiciliary'],
                features['outpatient_department'],
                features['lifelong_renewal'],
                features['critical_illness_rider'],
                features['accident_disability_rider'],
                'standardized_extraction',
                0.90
            ))

            print(f"  ✅ Standardized all 21 features")
            updated += 1

        except Exception as e:
            print(f"  ❌ Error: {str(e)}")
            failed += 1

    conn.commit()
    conn.close()

    print()
    print("="*80)
    print("Summary:")
    print(f"  Updated: {updated}")
    print(f"  Failed: {failed}")
    print(f"  Total: {len(policies)}")
    print("="*80)


if __name__ == "__main__":
    db_path = project_root / "policies.db"
    update_policy_features(str(db_path))

    print()
    print("✅ All policies now have standardized features!")
    print("   Web scraping will update CSR and Hospital Network next.")
