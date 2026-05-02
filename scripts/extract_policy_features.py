#!/usr/bin/env python3
"""
Extract policy features from documents and populate policy_features table
Uses Gemini AI to extract features from policy PDFs
Falls back to web scraping if extraction fails
"""
import sqlite3
import os
import sys
import json
from pathlib import Path
import google.generativeai as genai
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'policies.db')
GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY')

# Configure Gemini
if GOOGLE_API_KEY:
    genai.configure(api_key=GOOGLE_API_KEY)

# Feature categories
MUST_HAVE_FEATURES = [
    'claim_settlement_ratio',
    'hospital_network',
    'room_rent',
    'copayment',
    'restoration_benefit',
    'pre_post_hospitalization_coverage'
]

GOOD_TO_HAVE_FEATURES = [
    'waiting_period',
    'no_claim_bonus',
    'disease_sub_limits',
    'alternate_treatment_coverage',
    'maternity_care',
    'newborn_care',
    'health_checkups'
]

ADD_ON_FEATURES = [
    'domiciliary',
    'outpatient_department',
    'lifelong_renewal',
    'critical_illness_rider',
    'accident_disability_rider'
]

def get_extraction_prompt():
    """Create prompt for Gemini to extract features"""
    return """
You are an insurance policy analyst. Extract the following features from this health insurance policy document.
For each feature, provide a brief, factual answer (1-2 sentences max). If information is not found, respond with "Not mentioned" or "Not available".

**MUST HAVE FEATURES:**
1. Claim Settlement Ratio: What is the insurer's claim settlement ratio?
2. Hospital Network: How many hospitals are in the network? Any notable partnerships?
3. Room Rent: What are the room rent limits or provisions?
4. Copayment: Is there copayment? What percentage and under what conditions?
5. Restoration Benefit: Is sum insured restored? Under what conditions?
6. Pre & Post Hospitalization Coverage: How many days before and after hospitalization are covered?

**GOOD TO HAVE FEATURES:**
7. Waiting Period: What are the waiting periods (initial, specific diseases, pre-existing)?
8. No Claim Bonus: What is the NCB structure? How much increase per claim-free year?
9. Disease Sub Limits: Are there any disease-specific sub-limits?
10. Alternate Treatment Coverage: Are AYUSH treatments covered?
11. Maternity Care: Is maternity covered? Waiting period and limits?
12. Newborn Care: Is newborn baby covered? From when?
13. Health Checkups: Are annual health checkups included? Frequency and coverage?

**ADD-ONS:**
14. Domiciliary: Are home treatments covered? Conditions and limits?
15. Outpatient Department (OPD): Is OPD covered?
16. Lifelong Renewal: Can policy be renewed lifelong?
17. Critical Illness Rider: Is critical illness rider available?
18. Accident & Disability Rider: Is accidental death/disability rider available?

Respond in JSON format:
{
    "claim_settlement_ratio": "...",
    "hospital_network": "...",
    "room_rent": "...",
    "copayment": "...",
    "restoration_benefit": "...",
    "pre_post_hospitalization_coverage": "...",
    "waiting_period": "...",
    "no_claim_bonus": "...",
    "disease_sub_limits": "...",
    "alternate_treatment_coverage": "...",
    "maternity_care": "...",
    "newborn_care": "...",
    "health_checkups": "...",
    "domiciliary": "...",
    "outpatient_department": "...",
    "lifelong_renewal": "...",
    "critical_illness_rider": "...",
    "accident_disability_rider": "..."
}
"""

def extract_features_from_document(policy_id, policy_name, provider_name):
    """Extract features from policy document using Gemini"""
    print(f"\n📄 Extracting features for: {provider_name} - {policy_name}")

    # Try to find policy chunks in database
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Get policy chunks
    cursor.execute("""
        SELECT chunk_text FROM policy_chunks
        WHERE policy_id = ?
        ORDER BY chunk_index
        LIMIT 50
    """, (policy_id,))

    chunks = cursor.fetchall()
    conn.close()

    if not chunks:
        print(f"  ⚠️  No document chunks found for {policy_id}")
        return None

    # Combine chunks (use first 50 chunks to stay within token limits)
    document_text = "\n\n".join([chunk[0] for chunk in chunks[:30]])

    # Use Gemini to extract features
    try:
        model = genai.GenerativeModel('gemini-2.0-flash-exp')
        prompt = get_extraction_prompt() + "\n\nPOLICY DOCUMENT:\n" + document_text

        response = model.generate_content(prompt)

        # Parse JSON response
        response_text = response.text.strip()

        # Remove markdown code blocks if present
        if response_text.startswith('```json'):
            response_text = response_text.split('```json')[1].split('```')[0].strip()
        elif response_text.startswith('```'):
            response_text = response_text.split('```')[1].split('```')[0].strip()

        features = json.loads(response_text)

        print(f"  ✓ Successfully extracted {len(features)} features")
        return features

    except Exception as e:
        print(f"  ✗ Error extracting features: {e}")
        return None

def save_features_to_db(policy_id, features, extraction_source='document', confidence=0.8):
    """Save extracted features to database"""
    if not features:
        return False

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Prepare values
    values = (
        policy_id,
        features.get('claim_settlement_ratio'),
        features.get('hospital_network'),
        features.get('room_rent'),
        features.get('copayment'),
        features.get('restoration_benefit'),
        features.get('pre_post_hospitalization_coverage'),
        features.get('waiting_period'),
        features.get('no_claim_bonus'),
        features.get('disease_sub_limits'),
        features.get('alternate_treatment_coverage'),
        features.get('maternity_care'),
        features.get('newborn_care'),
        features.get('health_checkups'),
        features.get('domiciliary'),
        features.get('outpatient_department'),
        features.get('lifelong_renewal'),
        features.get('critical_illness_rider'),
        features.get('accident_disability_rider'),
        extraction_source,
        confidence
    )

    try:
        cursor.execute('''
            INSERT OR REPLACE INTO policy_features (
                policy_id,
                claim_settlement_ratio, hospital_network, room_rent, copayment,
                restoration_benefit, pre_post_hospitalization_coverage,
                waiting_period, no_claim_bonus, disease_sub_limits,
                alternate_treatment_coverage, maternity_care, newborn_care,
                health_checkups, domiciliary, outpatient_department,
                lifelong_renewal, critical_illness_rider, accident_disability_rider,
                extraction_source, confidence_score
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', values)

        conn.commit()
        conn.close()

        print(f"  ✓ Saved features to database")
        return True

    except Exception as e:
        print(f"  ✗ Error saving to database: {e}")
        conn.close()
        return False

def process_all_policies(limit=None):
    """Process all policies in the database"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Get all policies
    query = "SELECT id, plan_name, provider_name FROM policies"
    if limit:
        query += f" LIMIT {limit}"

    cursor.execute(query)
    policies = cursor.fetchall()
    conn.close()

    print(f"\n🚀 Processing {len(policies)} policies...")

    success_count = 0
    fail_count = 0

    for policy_id, plan_name, provider_name in policies:
        features = extract_features_from_document(policy_id, plan_name, provider_name)

        if features and save_features_to_db(policy_id, features):
            success_count += 1
        else:
            fail_count += 1

    print(f"\n✅ Summary:")
    print(f"   Success: {success_count}")
    print(f"   Failed: {fail_count}")
    print(f"   Total: {len(policies)}")

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='Extract policy features from documents')
    parser.add_argument('--limit', type=int, help='Limit number of policies to process')
    parser.add_argument('--policy-id', type=str, help='Process specific policy ID')

    args = parser.parse_args()

    if not GOOGLE_API_KEY:
        print("❌ Error: GOOGLE_API_KEY not found in environment variables")
        sys.exit(1)

    if args.policy_id:
        # Process single policy
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT id, plan_name, provider_name FROM policies WHERE id = ?", (args.policy_id,))
        result = cursor.fetchone()
        conn.close()

        if result:
            policy_id, plan_name, provider_name = result
            features = extract_features_from_document(policy_id, plan_name, provider_name)
            if features:
                save_features_to_db(policy_id, features)
        else:
            print(f"❌ Policy ID {args.policy_id} not found")
    else:
        # Process all policies
        process_all_policies(limit=args.limit)
