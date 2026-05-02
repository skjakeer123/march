#!/usr/bin/env python3
"""
Script to generate embeddings and summaries for policies that don't have them.
This enables RAG-based semantic search in the chat feature.
"""
import sys
import os
import json
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from backend.database import PolicyDatabase
from backend.summaries import PolicySummariesGenerator


def main():
    """Generate embeddings for all policies without summaries/chunks."""

    print("="*80)
    print("Policy Embeddings Generator")
    print("="*80)
    print()

    # Initialize database and generator
    db = PolicyDatabase(str(project_root / "policies.db"))
    generator = PolicySummariesGenerator(db)

    print("📊 Checking which policies need embeddings...")
    print()

    # Get all policies
    all_policies = db.get_all_policies()
    print(f"Total policies in database: {len(all_policies)}")

    # Check which ones have summaries/chunks
    policies_needing_embeddings = []

    for policy in all_policies:
        policy_id = policy['id']
        summaries = db.get_section_summaries(policy_id)
        chunks = db.get_chunks_for_policy(policy_id)

        if not summaries and not chunks:
            policies_needing_embeddings.append(policy)

    print(f"Policies needing embeddings: {len(policies_needing_embeddings)}")
    print()

    if not policies_needing_embeddings:
        print("✅ All policies already have embeddings!")
        return

    print("="*80)
    print("Generating Embeddings & Summaries")
    print("="*80)
    print()

    processed = 0
    failed = 0

    for policy in policies_needing_embeddings:
        try:
            policy_id = policy['id']
            plan_name = policy['plan_name']

            print(f"Processing: {plan_name}")

            # Parse the raw_json field
            if isinstance(policy['raw_json'], str):
                policy_json = json.loads(policy['raw_json'])
            else:
                policy_json = policy['raw_json']

            # Generate summaries and embeddings
            generator.generate_for_policy(policy_id, policy_json)

            # Verify it was created
            summaries = db.get_section_summaries(policy_id)
            chunks = db.get_chunks_for_policy(policy_id)

            print(f"  ✅ Created {len(summaries)} summaries and {len(chunks)} chunks")
            processed += 1

        except Exception as e:
            print(f"  ❌ Error: {str(e)}")
            failed += 1

    print()
    print("="*80)
    print("Summary")
    print("="*80)
    print(f"  Processed: {processed}")
    print(f"  Failed: {failed}")
    print(f"  Total: {len(policies_needing_embeddings)}")
    print("="*80)
    print()

    if processed > 0:
        print("✅ Embeddings generated successfully!")
        print("   Chat feature will now use semantic search for these policies.")


if __name__ == "__main__":
    main()
