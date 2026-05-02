#!/usr/bin/env python3
"""
Script to populate policy_features table from policies table data.
Converts structured data into human-readable feature descriptions.
"""
import sys
import os
from pathlib import Path
import sqlite3

# Add the project root to the Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


def format_csr(csr, provider_name):
    """Format claim settlement ratio."""
    if csr and csr > 0:
        return f"The claim settlement ratio is {csr}% (2023-24)."
    return None


def format_hospital_network(count):
    """Format hospital network count."""
    if count and count > 0:
        return f"{count:,}+ network hospitals across India"
    return None


def format_room_rent(limit_type, description):
    """Format room rent limits."""
    if limit_type and limit_type.strip():
        if description and description.strip():
            return f"{limit_type}: {description}"
        return f"Room rent limit type: {limit_type}"
    return None


def format_copayment(is_applicable, details):
    """Format copayment information."""
    if is_applicable:
        if details and details.strip():
            return f"Yes, copayment is applicable. {details}"
        return "Yes, copayment is applicable."
    return "Copayment is not applicable."


def format_restoration(is_available, policy_data):
    """Format restoration benefit."""
    if is_available:
        return "Yes, the sum insured is restored. Restoration benefit available on exhaustion."
    return "Restoration benefit is not available."


def format_pre_post_hospitalization(pre_days, post_days):
    """Format pre and post hospitalization coverage."""
    if pre_days or post_days:
        parts = []
        if pre_days:
            parts.append(f"{pre_days} days pre-hospitalization")
        if post_days:
            parts.append(f"{post_days} days post-hospitalization")
        return f"Coverage includes {' and '.join(parts)}."
    return None


def format_waiting_period(initial, specific, pre_existing):
    """Format waiting periods."""
    parts = []
    if initial:
        parts.append(f"Initial waiting period is {initial} days")
    if specific:
        parts.append(f"specific ailments period is {specific} years")
    if pre_existing:
        parts.append(f"pre-existing diseases period is {pre_existing} years")

    if parts:
        return ", ".join(parts) + "."
    return None


def format_ncb(is_available):
    """Format no claim bonus."""
    if is_available:
        return "No claim bonus is available as a cumulative bonus on sum insured."
    return "No claim bonus is not available."


def format_maternity(is_covered, waiting_period):
    """Format maternity coverage."""
    if is_covered:
        if waiting_period:
            return f"Maternity is covered with a waiting period of {waiting_period} months."
        return "Maternity is covered."
    return "Maternity cover is not available."


def format_newborn(policy_data):
    """Format newborn coverage."""
    # Check various fields that might indicate newborn coverage
    raw_json = policy_data.get('raw_json', '{}')
    if 'newborn' in raw_json.lower():
        return "Newborn baby is covered."
    return None


def format_health_checkup(policy_data):
    """Format health checkup benefit."""
    raw_json = policy_data.get('raw_json', '{}')
    if 'health check' in raw_json.lower() or 'annual check' in raw_json.lower():
        return "Annual health checkup is available."
    return None


def format_domiciliary(policy_data):
    """Format domiciliary hospitalization."""
    raw_json = policy_data.get('raw_json', '{}')
    if 'domiciliary' in raw_json.lower():
        return "Domiciliary hospitalization is covered."
    return "Domiciliary hospitalization is not covered."


def format_opd(policy_data):
    """Format OPD coverage."""
    raw_json = policy_data.get('raw_json', '{}')
    if '"opd_cover": true' in raw_json.lower() or '"is_covered": true' in raw_json.lower():
        return "OPD is covered."
    return "OPD is not covered."


def populate_policy_features(db_path):
    """Populate policy_features table from policies table."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Get all policies that don't have features yet
    cursor.execute("""
        SELECT p.*
        FROM policies p
        LEFT JOIN policy_features pf ON p.id = pf.policy_id
        WHERE pf.policy_id IS NULL
    """)

    policies = cursor.fetchall()
    print(f"Found {len(policies)} policies without features")
    print()

    processed = 0
    failed = 0

    for policy in policies:
        try:
            policy_dict = dict(policy)
            policy_id = policy_dict['id']

            print(f"Processing: {policy_dict['plan_name']}")

            # Format all features
            features = {
                'policy_id': policy_id,
                'claim_settlement_ratio': format_csr(
                    policy_dict.get('claim_settlement_ratio'),
                    policy_dict.get('provider_name')
                ),
                'hospital_network': format_hospital_network(
                    policy_dict.get('network_hospitals_count')
                ),
                'room_rent': format_room_rent(
                    policy_dict.get('room_rent_limit_type'),
                    policy_dict.get('room_rent_description')
                ),
                'copayment': format_copayment(
                    policy_dict.get('co_payment_applicable'),
                    policy_dict.get('co_payment_details')
                ),
                'restoration_benefit': format_restoration(
                    policy_dict.get('restoration_benefit_available'),
                    policy_dict
                ),
                'pre_post_hospitalization_coverage': format_pre_post_hospitalization(
                    policy_dict.get('pre_hospitalization_days'),
                    policy_dict.get('post_hospitalization_days')
                ),
                'waiting_period': format_waiting_period(
                    policy_dict.get('waiting_period_initial'),
                    policy_dict.get('waiting_period_specific_ailments'),
                    policy_dict.get('waiting_period_pre_existing')
                ),
                'no_claim_bonus': format_ncb(
                    policy_dict.get('no_claim_bonus_available')
                ),
                'maternity_care': format_maternity(
                    policy_dict.get('maternity_covered'),
                    policy_dict.get('maternity_waiting_period')
                ),
                'newborn_care': format_newborn(policy_dict),
                'health_checkups': format_health_checkup(policy_dict),
                'domiciliary': format_domiciliary(policy_dict),
                'outpatient_department': format_opd(policy_dict),
                'extraction_source': 'document',
                'confidence_score': 0.85
            }

            # Insert into policy_features
            cursor.execute("""
                INSERT INTO policy_features (
                    policy_id, claim_settlement_ratio, hospital_network, room_rent,
                    copayment, restoration_benefit, pre_post_hospitalization_coverage,
                    waiting_period, no_claim_bonus, maternity_care, newborn_care,
                    health_checkups, domiciliary, outpatient_department,
                    extraction_source, confidence_score
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                features['policy_id'],
                features['claim_settlement_ratio'],
                features['hospital_network'],
                features['room_rent'],
                features['copayment'],
                features['restoration_benefit'],
                features['pre_post_hospitalization_coverage'],
                features['waiting_period'],
                features['no_claim_bonus'],
                features['maternity_care'],
                features['newborn_care'],
                features['health_checkups'],
                features['domiciliary'],
                features['outpatient_department'],
                features['extraction_source'],
                features['confidence_score']
            ))

            print(f"  ✅ Added features for {policy_dict['plan_name']}")
            processed += 1

        except Exception as e:
            print(f"  ❌ Error processing {policy_dict.get('plan_name', 'unknown')}: {str(e)}")
            failed += 1

    conn.commit()
    conn.close()

    print()
    print("="*80)
    print("Summary:")
    print(f"  Processed: {processed}")
    print(f"  Failed: {failed}")
    print(f"  Total: {len(policies)}")
    print("="*80)


if __name__ == "__main__":
    db_path = project_root / "policies.db"
    populate_policy_features(str(db_path))
