"""
Policy Data Enrichment Script
Enriches extracted policy JSONs with scraped provider metrics (CSR, solvency, hospital network)
"""

import json
import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, Optional, Any

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))


def load_scraped_data(base_path: Path) -> Dict[str, Dict]:
    """Load all scraped data from JSON files"""
    scraped_data = {
        'csr': {},
        'hospitals': {},
        'solvency': {}
    }

    # Check multiple possible output directories
    possible_dirs = [
        base_path / 'output',  # When scrapers run from project root
        base_path / 'web_scraping_pipeline' / 'scrapers' / 'output',  # Original path
    ]

    output_dir = None
    for d in possible_dirs:
        if d.exists() and any(d.glob('*.json')):
            output_dir = d
            print(f"Found scraped data in: {output_dir}")
            break

    if not output_dir:
        print("Warning: No scraped data directory found!")
        return scraped_data

    # Load CSR data
    csr_file = output_dir / 'csr_results.json'
    if csr_file.exists():
        with open(csr_file, 'r') as f:
            data = json.load(f)
            for result in data.get('results', []):
                scraped_data['csr'][result['insurer_name']] = result
        print(f"Loaded CSR data for {len(scraped_data['csr'])} insurers")

    # Load hospital network data
    hospital_file = output_dir / 'network_hospital_results.json'
    if hospital_file.exists():
        with open(hospital_file, 'r') as f:
            data = json.load(f)
            for result in data.get('results', []):
                scraped_data['hospitals'][result['insurer_name']] = result
        print(f"Loaded hospital data for {len(scraped_data['hospitals'])} insurers")

    # Load solvency data
    solvency_file = output_dir / 'solvency_results.json'
    if solvency_file.exists():
        with open(solvency_file, 'r') as f:
            data = json.load(f)
            for result in data.get('results', []):
                scraped_data['solvency'][result['insurer_name']] = result
        print(f"Loaded solvency data for {len(scraped_data['solvency'])} insurers")

    return scraped_data


def normalize_insurer_name(provider_name: str) -> str:
    """Map provider name from JSON to standard insurer key"""
    if not provider_name:
        return ""

    provider_upper = provider_name.upper()

    # Mapping from provider names in JSON to scraper keys
    mappings = {
        "STAR HEALTH": ["STAR HEALTH", "STAR"],
        "HDFC ERGO": ["HDFC ERGO", "HDFC"],
        "CARE HEALTH": ["CARE HEALTH", "CARE INSURANCE", "CARE"],
        "ICICI LOMBARD": ["ICICI LOMBARD", "ICICI"],
        "DIGIT": ["DIGIT", "GO DIGIT"],
        "NIVA BUPA": ["NIVA BUPA", "NIVABUPA", "MAX BUPA"],
        "ADITYA BIRLA": ["ADITYA BIRLA", "ADITYABIRLA", "ABHICL"],
        "BAJAJ ALLIANZ": ["BAJAJ ALLIANZ", "BAJAJ GENERAL", "BAJAJ"],
        "RELIANCE": ["RELIANCE GENERAL", "RELIANCE", "RGICL"],
        "TATA AIG": ["TATA AIG", "TATA AGI", "TATA"],
        "CHOLAMANDALAM": ["CHOLAMANDALAM", "CHOLA MS"],
        "NEW INDIA ASSURANCE": ["NEW INDIA", "NIAC"],
        "IFFCO TOKIO": ["IFFCO TOKIO", "IFFCO-TOKIO"],
        "MAGMA HDI": ["MAGMA HDI", "MAGMA"],
        "EDELWEISS": ["EDELWEISS", "ZUNO"],
        "GALAXY": ["GALAXY"],
    }

    for standard_name, variants in mappings.items():
        for variant in variants:
            if variant in provider_upper:
                return standard_name

    return ""


def enrich_policy(policy: Dict[str, Any], scraped_data: Dict[str, Dict]) -> Dict[str, Any]:
    """Enrich a single policy with scraped provider metrics"""

    provider_info = policy.get('provider_information', {})
    provider_name = provider_info.get('provider_name', '')

    insurer_key = normalize_insurer_name(provider_name)

    if not insurer_key:
        print(f"  Warning: Could not normalize provider name: {provider_name}")
        return policy

    enriched = False

    # Enrich with CSR data
    if insurer_key in scraped_data['csr']:
        csr_info = scraped_data['csr'][insurer_key]
        if provider_info.get('claim_settlement_ratio') is None:
            provider_info['claim_settlement_ratio'] = csr_info.get('csr_percentage')
            enriched = True

    # Enrich with hospital network data
    if insurer_key in scraped_data['hospitals']:
        hospital_info = scraped_data['hospitals'][insurer_key]
        if provider_info.get('network_hospitals_count') is None:
            provider_info['network_hospitals_count'] = hospital_info.get('hospital_count')
            enriched = True

    # Enrich with solvency data
    if insurer_key in scraped_data['solvency']:
        solvency_info = scraped_data['solvency'][insurer_key]
        if provider_info.get('solvency_ratio') is None:
            provider_info['solvency_ratio'] = solvency_info.get('solvency_ratio')
            enriched = True

    # Update the policy with enriched provider info
    policy['provider_information'] = provider_info

    # Add enrichment metadata
    if 'metadata' not in policy:
        policy['metadata'] = {}
    policy['metadata']['enriched_at'] = datetime.now().isoformat()
    policy['metadata']['enriched_fields'] = []

    if provider_info.get('claim_settlement_ratio'):
        policy['metadata']['enriched_fields'].append('claim_settlement_ratio')
    if provider_info.get('network_hospitals_count'):
        policy['metadata']['enriched_fields'].append('network_hospitals_count')
    if provider_info.get('solvency_ratio'):
        policy['metadata']['enriched_fields'].append('solvency_ratio')

    return policy


def main():
    """Main enrichment process"""
    base_path = Path(__file__).parent.parent

    input_dir = base_path / 'extracted_policies_v2'
    output_dir = base_path / 'enriched_policies_v2'

    # Create output directory
    output_dir.mkdir(exist_ok=True)

    print("=" * 60)
    print("Policy Data Enrichment")
    print("=" * 60)

    # Load scraped data
    print("\nLoading scraped data...")
    scraped_data = load_scraped_data(base_path)

    # Process each policy file
    json_files = list(input_dir.glob('*.json'))
    print(f"\nFound {len(json_files)} policy files to enrich")
    print("-" * 60)

    success_count = 0
    error_count = 0

    for json_file in json_files:
        try:
            # Load policy
            with open(json_file, 'r') as f:
                policy = json.load(f)

            provider_name = policy.get('provider_information', {}).get('provider_name', 'Unknown')
            plan_name = policy.get('policy_identification', {}).get('plan_name', 'Unknown')

            # Enrich policy
            enriched_policy = enrich_policy(policy, scraped_data)

            # Save enriched policy
            output_path = output_dir / json_file.name
            with open(output_path, 'w') as f:
                json.dump(enriched_policy, f, indent=2)

            # Report results
            csr = enriched_policy.get('provider_information', {}).get('claim_settlement_ratio')
            hospitals = enriched_policy.get('provider_information', {}).get('network_hospitals_count')
            solvency = enriched_policy.get('provider_information', {}).get('solvency_ratio')

            csr_str = f"{csr}%" if csr else "N/A"
            hospitals_str = f"{hospitals:,}" if hospitals else "N/A"
            solvency_str = f"{solvency}" if solvency else "N/A"

            print(f"  {json_file.name[:50]:<50} CSR: {csr_str:<8} Hospitals: {hospitals_str:<10} Solvency: {solvency_str}")
            success_count += 1

        except Exception as e:
            print(f"  ERROR processing {json_file.name}: {str(e)}")
            error_count += 1

    print("-" * 60)
    print(f"\nEnrichment complete!")
    print(f"  Successful: {success_count}")
    print(f"  Errors: {error_count}")
    print(f"  Output directory: {output_dir}")
    print("=" * 60)


if __name__ == "__main__":
    main()
