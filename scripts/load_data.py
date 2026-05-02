#!/usr/bin/env python3
"""
Script to load extracted policy JSON files into the database.
"""
import sys
import os
from pathlib import Path

# Add the project root to the Python path
sys.path.append(str(Path(__file__).parent))

from backend.database import PolicyDatabase

def main():
    """Load all extracted policy data into the database."""
    
    # Initialize database
    db = PolicyDatabase("policies.db")
    
    # Directory containing extracted JSON files
    extracted_data_dir = "results/health_file_api"
    
    if not os.path.exists(extracted_data_dir):
        print(f"❌ Directory {extracted_data_dir} does not exist!")
        return
    
    print(f"🔄 Loading policies from {extracted_data_dir}...")
    
    # Load all extracted policies
    loaded_count = db.load_all_policies_from_directory(extracted_data_dir)
    
    print(f"\n✅ Successfully loaded {loaded_count} policies into the database!")
    
    # Show statistics
    stats = db.get_policy_statistics()
    print(f"\n📊 Database Statistics:")
    print(f"   Total Policies: {stats['total_policies']}")
    print(f"   Total Providers: {stats['total_providers']}")
    print(f"   Average Claim Settlement Ratio: {stats['avg_claim_settlement_ratio']:.1f}%")
    
    if stats['by_category']:
        print(f"   Policies by Category:")
        for category, count in stats['by_category'].items():
            print(f"     - {category}: {count}")
    
    # Show sample policies
    print(f"\n📋 Sample Policies:")
    policies = db.get_all_policies()
    for i, policy in enumerate(policies[:3]):
        print(f"   {i+1}. {policy['plan_name']} by {policy['provider_name']}")

if __name__ == "__main__":
    main()

