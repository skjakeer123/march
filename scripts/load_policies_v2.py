"""
Policy Loader Script for V2 Schema
Loads enriched policy JSON files into the policies_v2 SQLite database
"""

import json
import sqlite3
import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, List

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))


def get_nested_value(data: Dict, *keys, default=None) -> Any:
    """Safely get nested dictionary values"""
    current = data
    for key in keys:
        if isinstance(current, dict) and key in current:
            current = current[key]
        else:
            return default
    return current


def extract_boolean_flag(coverage_benefits: Dict, benefit_key: str) -> bool:
    """Extract boolean flag from coverage_benefits structure

    The structure is: coverage_benefits.{benefit_key}.is_available or is_covered
    Example: coverage_benefits.maternity_cover.is_available
    """
    if not coverage_benefits:
        return False

    benefit = coverage_benefits.get(benefit_key, {})
    if isinstance(benefit, dict):
        # Check for 'is_available', 'is_covered', 'covered', or 'available' field
        return (benefit.get('is_available', False) or
                benefit.get('is_covered', False) or
                benefit.get('covered', False) or
                benefit.get('available', False))
    return bool(benefit)


def parse_room_rent(hospitalization_limits: Dict) -> tuple:
    """Parse room rent information from hospitalization_limits

    Actual JSON structure:
    room_rent: {
        limit_type: 'Percentage of SI' | 'Specific Room Type' | 'No Capping' | etc.,
        limit_value: number or None,
        is_percentage: bool,
        room_category: 'Single Private AC' | 'Any' | etc.
    }
    """
    room_rent = get_nested_value(hospitalization_limits, 'room_rent', default={})

    limit_type = room_rent.get('limit_type', 'No Limit')
    limit_value = room_rent.get('limit_value')
    category = room_rent.get('room_category')

    return limit_type, limit_value, category


def extract_policy_data(policy: Dict) -> Dict[str, Any]:
    """Extract all fields from policy JSON for database insertion"""

    provider_info = policy.get('provider_information', {})
    policy_id_info = policy.get('policy_identification', {})
    core_financials = policy.get('core_financials', {})
    waiting_periods = policy.get('waiting_periods', {})
    hospitalization_limits = policy.get('hospitalization_limits', {})
    cost_sharing = policy.get('cost_sharing', {})
    coverage_benefits = policy.get('coverage_benefits', {})

    # Parse room rent
    room_rent_type, room_rent_value, room_rent_category = parse_room_rent(hospitalization_limits)

    # Parse copay
    copay = cost_sharing.get('copay', {})
    copay_applicable = copay.get('is_applicable', copay.get('applicable', False))
    copay_base_percentage = copay.get('base_percentage')

    # Extract sum insured range
    sum_insured = core_financials.get('sum_insured', {})
    sum_insured_min = None
    sum_insured_max = None
    if isinstance(sum_insured, dict):
        si_range = sum_insured.get('range', {})
        sum_insured_min = si_range.get('min')
        sum_insured_max = si_range.get('max')

    # Extract boolean flags from coverage_benefits
    # Structure: coverage_benefits.{benefit_key}.is_available
    has_maternity = extract_boolean_flag(coverage_benefits, 'maternity_cover')
    has_opd = extract_boolean_flag(coverage_benefits, 'opd_cover')
    has_restoration = extract_boolean_flag(coverage_benefits, 'restoration_benefit')
    has_ncb = bool(policy.get('no_claim_bonus', {}).get('is_available', False))
    has_daycare = extract_boolean_flag(coverage_benefits, 'daycare_procedures')
    has_domiciliary = extract_boolean_flag(coverage_benefits, 'domiciliary_hospitalization')
    has_air_ambulance = extract_boolean_flag(coverage_benefits, 'ambulance_cover')
    has_mental_health = extract_boolean_flag(coverage_benefits, 'mental_health_cover')

    # Get premium value (check multiple locations)
    premium_value = None
    premium_info = core_financials.get('premium', {})
    if isinstance(premium_info, dict):
        premium_value = premium_info.get('amount') or premium_info.get('value')
    if premium_value is None:
        premium_value = core_financials.get('indicative_premium')
    # Also check premium_details.indicative_premium
    if premium_value is None:
        premium_details = core_financials.get('premium_details', {})
        if isinstance(premium_details, dict):
            premium_value = premium_details.get('indicative_premium')

    # Get maternity waiting months (from coverage_benefits.maternity_cover.waiting_period_months)
    maternity_waiting_months = None
    maternity_cover = coverage_benefits.get('maternity_cover', {})
    if isinstance(maternity_cover, dict):
        maternity_waiting_months = (maternity_cover.get('waiting_period_months') or
                                    maternity_cover.get('waiting_months'))

    return {
        # Provider information (indexed)
        'provider_id': provider_info.get('provider_id', ''),
        'provider_name': provider_info.get('provider_name', ''),
        'claim_settlement_ratio': provider_info.get('claim_settlement_ratio'),
        'incurred_claim_ratio': provider_info.get('incurred_claim_ratio'),
        'solvency_ratio': provider_info.get('solvency_ratio'),
        'network_hospitals_count': provider_info.get('network_hospitals_count'),
        'grievance_ratio': provider_info.get('grievance_ratio'),

        # Policy identification (indexed)
        'policy_id': policy_id_info.get('policy_id', ''),
        'plan_name': policy_id_info.get('plan_name', ''),
        'product_uin': policy_id_info.get('product_uin', ''),
        'policy_category': policy_id_info.get('policy_category'),
        'plan_variant': policy_id_info.get('plan_variant'),
        'effective_date': policy_id_info.get('effective_date'),
        'version': policy_id_info.get('version'),

        # Core financials (indexed)
        'sum_insured_min': sum_insured_min,
        'sum_insured_max': sum_insured_max,
        'indicative_premium': core_financials.get('indicative_premium'),
        'premium_value': premium_value,
        'tax_benefit_80d': core_financials.get('tax_benefit_80d', True),
        'free_look_period_days': core_financials.get('free_look_period_days', 15),
        'grace_period_days': core_financials.get('grace_period_days', 30),

        # Waiting periods (indexed)
        'initial_waiting_days': waiting_periods.get('initial_waiting_days', 30),
        'ped_waiting_months': waiting_periods.get('ped_waiting_months', 48),
        'specific_ailments_months': waiting_periods.get('specific_ailments_waiting_months', 24),
        'maternity_waiting_months': maternity_waiting_months,  # From coverage_benefits.maternity_cover

        # Room rent (indexed)
        'room_rent_limit_type': room_rent_type,
        'room_rent_limit_value': room_rent_value,
        'room_rent_category': room_rent_category,

        # Copay (indexed)
        'copay_applicable': copay_applicable,
        'copay_base_percentage': copay_base_percentage,

        # Boolean flags (indexed)
        'has_maternity_cover': has_maternity,
        'has_opd_cover': has_opd,
        'has_restoration_benefit': has_restoration,
        'has_no_claim_bonus': has_ncb,
        'has_daycare_procedures': has_daycare,
        'has_domiciliary': has_domiciliary,
        'has_air_ambulance': has_air_ambulance,
        'has_mental_health': has_mental_health,

        # JSON columns
        'provider_information': json.dumps(provider_info),
        'policy_identification': json.dumps(policy_id_info),
        'eligibility_criteria': json.dumps(policy.get('eligibility_criteria', {})),
        'core_financials': json.dumps(core_financials),
        'hospitalization_limits': json.dumps(hospitalization_limits),
        'coverage_benefits': json.dumps(coverage_benefits),
        'no_claim_bonus': json.dumps(policy.get('no_claim_bonus', {})),
        'waiting_periods': json.dumps(waiting_periods),
        'cost_sharing': json.dumps(cost_sharing),
        'disease_sublimits': json.dumps(policy.get('disease_sublimits', {})),
        'exclusions': json.dumps(policy.get('exclusions', {})),
        'addons_and_riders': json.dumps(policy.get('addons_and_riders', {})),
        'claim_process': json.dumps(policy.get('claim_process', {})),
        'portability': json.dumps(policy.get('portability', {})),
        'metadata': json.dumps(policy.get('metadata', {})),

        # Full document
        'full_policy_json': json.dumps(policy),
    }


def create_database(db_path: Path, schema_path: Path) -> sqlite3.Connection:
    """Create database with schema"""
    conn = sqlite3.connect(db_path)

    # Read and execute schema
    with open(schema_path, 'r') as f:
        schema_sql = f.read()

    conn.executescript(schema_sql)
    conn.commit()

    return conn


def insert_policy(conn: sqlite3.Connection, policy_data: Dict[str, Any], source_file: str) -> bool:
    """Insert a single policy into the database"""

    policy_data['source_file'] = source_file

    columns = list(policy_data.keys())
    placeholders = ['?' for _ in columns]

    sql = f"""
        INSERT INTO policies_v2 ({', '.join(columns)})
        VALUES ({', '.join(placeholders)})
    """

    try:
        conn.execute(sql, list(policy_data.values()))
        return True
    except sqlite3.IntegrityError as e:
        if 'UNIQUE constraint failed' in str(e):
            # Update existing policy
            update_cols = [f"{col} = ?" for col in columns if col != 'policy_id']
            update_sql = f"""
                UPDATE policies_v2
                SET {', '.join(update_cols)}, updated_at = CURRENT_TIMESTAMP
                WHERE policy_id = ?
            """
            values = [v for k, v in policy_data.items() if k != 'policy_id']
            values.append(policy_data['policy_id'])
            conn.execute(update_sql, values)
            return True
        else:
            raise


def load_policies(input_dir: Path, db_path: Path, schema_path: Path) -> Dict[str, int]:
    """Load all policy JSON files into the database"""

    stats = {
        'total': 0,
        'success': 0,
        'errors': 0,
        'skipped': 0
    }

    # Create/connect to database
    print(f"Creating database at: {db_path}")
    conn = create_database(db_path, schema_path)

    # Get all JSON files
    json_files = list(input_dir.glob('*.json'))
    stats['total'] = len(json_files)

    print(f"Found {len(json_files)} policy files to load")
    print("-" * 60)

    for json_file in json_files:
        try:
            # Load policy JSON
            with open(json_file, 'r') as f:
                policy = json.load(f)

            # Skip if no policy_id
            policy_id = get_nested_value(policy, 'policy_identification', 'policy_id')
            if not policy_id:
                print(f"  SKIP {json_file.name}: No policy_id found")
                stats['skipped'] += 1
                continue

            # Extract data
            policy_data = extract_policy_data(policy)

            # Validate required fields
            if not policy_data['provider_name'] or not policy_data['plan_name']:
                print(f"  SKIP {json_file.name}: Missing required fields")
                stats['skipped'] += 1
                continue

            # Insert into database
            insert_policy(conn, policy_data, json_file.name)

            provider = policy_data['provider_name'][:20]
            plan = policy_data['plan_name'][:30]
            csr = policy_data['claim_settlement_ratio']
            csr_str = f"{csr}%" if csr else "N/A"

            print(f"  OK   {provider:<20} | {plan:<30} | CSR: {csr_str}")
            stats['success'] += 1

        except Exception as e:
            print(f"  ERR  {json_file.name}: {str(e)}")
            stats['errors'] += 1

    conn.commit()
    conn.close()

    return stats


def main():
    """Main execution function"""
    base_path = Path(__file__).parent.parent

    # Paths - try enriched first, fall back to extracted
    enriched_dir = base_path / 'enriched_policies_v2'
    extracted_dir = base_path / 'extracted_policies_v2'

    if enriched_dir.exists() and any(enriched_dir.glob('*.json')):
        input_dir = enriched_dir
        print("Using enriched policies directory")
    elif extracted_dir.exists():
        input_dir = extracted_dir
        print("Using extracted policies directory (no enriched data found)")
    else:
        print("ERROR: No policy files found!")
        print(f"  Checked: {enriched_dir}")
        print(f"  Checked: {extracted_dir}")
        sys.exit(1)

    db_path = base_path / 'policies_v2.db'
    schema_path = base_path / 'scripts' / 'create_schema_v2.sql'

    print("=" * 60)
    print("Policy Loader V2")
    print("=" * 60)
    print(f"Input directory: {input_dir}")
    print(f"Database path: {db_path}")
    print(f"Schema path: {schema_path}")
    print("=" * 60)

    # Check schema exists
    if not schema_path.exists():
        print(f"ERROR: Schema file not found: {schema_path}")
        sys.exit(1)

    # Load policies
    stats = load_policies(input_dir, db_path, schema_path)

    print("-" * 60)
    print("\nLoad Summary:")
    print(f"  Total files: {stats['total']}")
    print(f"  Successful:  {stats['success']}")
    print(f"  Skipped:     {stats['skipped']}")
    print(f"  Errors:      {stats['errors']}")
    print(f"\nDatabase created: {db_path}")
    print("=" * 60)

    # Print sample query
    if stats['success'] > 0:
        print("\nSample queries to verify data:")
        print("-" * 60)
        print("sqlite3 policies_v2.db \"SELECT COUNT(*) FROM policies_v2;\"")
        print("sqlite3 policies_v2.db \"SELECT provider_name, plan_name, claim_settlement_ratio FROM policies_v2 LIMIT 5;\"")


if __name__ == "__main__":
    main()
