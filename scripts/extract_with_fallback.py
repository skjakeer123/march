#!/usr/bin/env python3
"""
Extract policy features with fallback to web scraping
1. First tries to extract from policy documents
2. If extraction fails or data is incomplete, uses insurance-scraper agent
"""
import sqlite3
import os
import sys
import json
import subprocess
from extract_policy_features import extract_features_from_document, save_features_to_db

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'policies.db')

def is_feature_complete(features):
    """Check if extracted features are reasonably complete"""
    if not features:
        return False

    # Count how many features have meaningful values
    meaningful_count = 0
    total_count = 0

    for key, value in features.items():
        total_count += 1
        if value and value.lower() not in ['not mentioned', 'not available', 'n/a', 'na', 'none']:
            meaningful_count += 1

    # Consider complete if at least 50% of features have data
    completeness_ratio = meaningful_count / total_count if total_count > 0 else 0
    return completeness_ratio >= 0.5

def scrape_features_from_web(policy_name, provider_name):
    """Use insurance-scraper agent to get missing features from web"""
    print(f"\n🌐 Attempting web scraping for: {provider_name} - {policy_name}")

    try:
        # Call Claude Code agent (you would use Task tool in actual implementation)
        # For now, this is a placeholder that returns None
        # The actual implementation would use the insurance-policy-scraper agent

        print(f"  ⚠️  Web scraping integration pending - requires Claude Code agent invocation")
        print(f"  💡 To enable: Use the insurance-policy-scraper agent via Task tool")

        return None

    except Exception as e:
        print(f"  ✗ Web scraping failed: {e}")
        return None

def merge_features(doc_features, web_features):
    """Merge features from document and web, preferring document data"""
    if not doc_features:
        return web_features

    if not web_features:
        return doc_features

    merged = doc_features.copy()

    # Fill in missing values from web scraping
    for key, value in web_features.items():
        if not merged.get(key) or merged[key].lower() in ['not mentioned', 'not available']:
            merged[key] = value

    return merged

def extract_with_fallback(policy_id, policy_name, provider_name):
    """Extract features with fallback to web scraping"""

    # Step 1: Try document extraction
    print(f"\n{'='*60}")
    print(f"Processing: {provider_name} - {policy_name}")
    print(f"{'='*60}")

    doc_features = extract_features_from_document(policy_id, policy_name, provider_name)

    # Step 2: Check if complete
    if is_feature_complete(doc_features):
        print(f"  ✓ Document extraction complete")
        save_features_to_db(policy_id, doc_features, extraction_source='document', confidence=0.9)
        return True

    # Step 3: Try web scraping for missing data
    print(f"  ⚠️  Document extraction incomplete, trying web scraping...")
    web_features = scrape_features_from_web(policy_name, provider_name)

    # Step 4: Merge and save
    if web_features:
        merged_features = merge_features(doc_features, web_features)
        save_features_to_db(policy_id, merged_features, extraction_source='hybrid', confidence=0.75)
        print(f"  ✓ Saved hybrid features (document + web)")
        return True
    elif doc_features:
        # Save partial document features anyway
        save_features_to_db(policy_id, doc_features, extraction_source='document', confidence=0.6)
        print(f"  ⚠️  Saved partial features from document only")
        return True
    else:
        print(f"  ✗ Failed to extract features")
        return False

def process_all_with_fallback(limit=None):
    """Process all policies with fallback mechanism"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Get policies that don't have features yet
    query = """
        SELECT p.id, p.plan_name, p.provider_name
        FROM policies p
        LEFT JOIN policy_features pf ON p.id = pf.policy_id
        WHERE pf.policy_id IS NULL
    """

    if limit:
        query += f" LIMIT {limit}"

    cursor.execute(query)
    policies = cursor.fetchall()
    conn.close()

    print(f"\n🚀 Processing {len(policies)} policies without features...")

    success_count = 0
    fail_count = 0

    for policy_id, plan_name, provider_name in policies:
        if extract_with_fallback(policy_id, plan_name, provider_name):
            success_count += 1
        else:
            fail_count += 1

    print(f"\n{'='*60}")
    print(f"✅ SUMMARY:")
    print(f"{'='*60}")
    print(f"   ✓ Success: {success_count}")
    print(f"   ✗ Failed: {fail_count}")
    print(f"   📊 Total: {len(policies)}")

    # Show statistics
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM policy_features")
    total_with_features = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM policies")
    total_policies = cursor.fetchone()[0]
    conn.close()

    print(f"\n📈 Database Status:")
    print(f"   Policies with features: {total_with_features}/{total_policies}")
    print(f"   Coverage: {total_with_features/total_policies*100:.1f}%")

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='Extract policy features with web scraping fallback')
    parser.add_argument('--limit', type=int, help='Limit number of policies to process', default=5)
    parser.add_argument('--policy-id', type=str, help='Process specific policy ID')

    args = parser.parse_args()

    if args.policy_id:
        # Process single policy
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT id, plan_name, provider_name FROM policies WHERE id = ?", (args.policy_id,))
        result = cursor.fetchone()
        conn.close()

        if result:
            policy_id, plan_name, provider_name = result
            extract_with_fallback(policy_id, plan_name, provider_name)
        else:
            print(f"❌ Policy ID {args.policy_id} not found")
    else:
        # Process policies without features
        process_all_with_fallback(limit=args.limit)
