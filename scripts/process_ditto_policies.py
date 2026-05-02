#!/usr/bin/env python3
"""
Script to process policy PDFs from Health_Policy/Health Policies ditto folder
and populate the database with extracted policy data.
"""
import sys
import os
from pathlib import Path
import json
import subprocess

# Add the project root to the Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from backend.database import PolicyDatabase

def find_pdf_policies(base_dir):
    """Find all policy PDFs in the directory structure."""
    policies = {}
    base_path = Path(base_dir)

    for company_dir in base_path.iterdir():
        if not company_dir.is_dir() or company_dir.name.startswith('.'):
            continue

        for policy_dir in company_dir.iterdir():
            if not policy_dir.is_dir() or policy_dir.name.startswith('.'):
                continue

            # Find policy wording PDF
            policy_wording = None
            brochure = None

            for pdf_file in policy_dir.glob('*.pdf'):
                filename_lower = pdf_file.name.lower()
                if 'policy' in filename_lower or 'wording' in filename_lower:
                    policy_wording = pdf_file
                elif 'brochure' in filename_lower or 'prospectus' in filename_lower:
                    brochure = pdf_file

            if policy_wording:
                policy_name = policy_dir.name.replace('_', ' ')
                company_name = company_dir.name.replace('_', ' ')

                policies[str(policy_wording)] = {
                    'company': company_name,
                    'policy_name': policy_name,
                    'policy_wording': policy_wording,
                    'brochure': brochure
                }

    return policies

def extract_policy_data(pdf_path, company, policy_name):
    """Extract policy data using Gemini API."""
    try:
        import google.generativeai as genai   
        from dotenv import load_dotenv

        load_dotenv()
        api_key = os.getenv('GOOGLE_API_KEY')

        if not api_key:
            print("❌ GOOGLE_API_KEY not found in environment")
            return None

        client = genai.Client(api_key=api_key)

        # Upload the PDF
        print(f"   📤 Uploading {pdf_path.name}...")
        with open(pdf_path, 'rb') as f:
            uploaded_file = client.files.upload(file=f, config={'mime_type': 'application/pdf'})

        # Create extraction prompt
        prompt = f"""You are an insurance policy data extractor. Analyze this health insurance policy document and extract key information in JSON format.

Policy Details:
- Company: {company}
- Policy Name: {policy_name}

Please extract and return ONLY a valid JSON object with the following structure:

{{
  "provider_information": {{
    "provider_name": "{company}",
    "claim_settlement_ratio": <number or 0 if not found>,
    "network_hospitals_count": <number or 0 if not found>
  }},
  "policy_identification": {{
    "plan_name": "{policy_name}",
    "policy_category": "<Individual/Family Floater/Senior Citizen>"
  }},
  "core_financials_and_terms": {{
    "sum_insured_options": [list of amounts],
    "is_tax_benefit_eligible_80d": true
  }},
  "coverage_and_benefits": {{
    "in_patient_hospitalization": {{
      "is_covered": true,
      "pre_hospitalization_days_covered": <number>,
      "post_hospitalization_days_covered": <number>
    }},
    "room_rent_limits": {{
      "limit_type": "<Single AC/No Limit/Percentage/Specific Amount>",
      "description": "<brief description>"
    }},
    "daycare_procedures": {{
      "is_covered": <true/false>
    }},
    "domiciliary_hospitalization": <true/false>,
    "ambulance_cover": {{
      "is_covered": <true/false>,
      "limit_per_hospitalization": <number or 0>
    }},
    "no_claim_bonus": {{
      "is_available": <true/false>,
      "bonus_percentage_per_year": <number or 0>,
      "max_bonus_percentage": <number or 0>
    }},
    "restoration_benefit": {{
      "is_available": <true/false>,
      "restoration_type": "<100% Restoration/Partial/etc>"
    }},
    "annual_health_checkup": <true/false>,
    "maternity_cover": {{
      "is_available": <true/false>
    }},
    "newborn_baby_cover": <true/false>,
    "opd_cover": <true/false>,
    "ayush_treatment_cover": <true/false>
  }},
  "conditions_and_cost_sharing": {{
    "waiting_periods": {{
      "initial_period_days": <number>,
      "specific_ailments_period_years": <number>,
      "pre_existing_diseases_period_years": <number>
    }},
    "co_payment": {{
      "is_applicable": <true/false>
    }}
  }}
}}

Focus on accuracy. If information is not available, use 0 for numbers, false for booleans, or empty strings.
Return ONLY the JSON object, no additional text."""

        print(f"   🤖 Analyzing with Gemini...")
        response = client.models.generate_content(
            model='gemini-2.0-flash-exp',
            contents=[uploaded_file, prompt]
        )

        # Clean up uploaded file
        client.files.delete(name=uploaded_file.name)

        # Parse response
        response_text = response.text.strip()

        # Remove markdown code blocks if present
        if response_text.startswith('```'):
            response_text = response_text.split('```')[1]
            if response_text.startswith('json'):
                response_text = response_text[4:]
            response_text = response_text.strip()

        data = json.loads(response_text)
        return data

    except Exception as e:
        print(f"   ❌ Error extracting data: {str(e)}")
        return None

def main():
    """Main function to process ditto policies."""

    # Path to Health Policies ditto folder
    ditto_folder = project_root / "Health_Policy" / "Health Policies ditto"

    if not ditto_folder.exists():
        print(f"❌ Directory not found: {ditto_folder}")
        return

    print(f"🔍 Scanning for policies in: {ditto_folder}")
    policies = find_pdf_policies(ditto_folder)

    print(f"\n📋 Found {len(policies)} policies to process\n")

    # Initialize database
    db = PolicyDatabase(str(project_root / "policies.db"))

    # Process each policy
    processed = 0
    failed = 0

    for pdf_path, info in policies.items():
        print(f"\n{'='*80}")
        print(f"📄 Processing: {info['company']} - {info['policy_name']}")
        print(f"   File: {Path(pdf_path).name}")

        # Extract data
        data = extract_policy_data(
            info['policy_wording'],
            info['company'],
            info['policy_name']
        )

        if data:
            try:
                # Generate unique filename based on policy name
                policy_name = data.get('policy_identification', {}).get('plan_name', 'unknown')
                safe_name = policy_name.replace(' ', '_').replace('/', '_')
                temp_json_path = project_root / "results" / f"{safe_name}_extracted.json"
                temp_json_path.parent.mkdir(parents=True, exist_ok=True)

                with open(temp_json_path, 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)

                # Load into database
                if db.load_policy_from_json(str(temp_json_path)):
                    print(f"   ✅ Added to database")
                    processed += 1
                else:
                    print(f"   ❌ Failed to add to database")
                    failed += 1

                # Clean up temp file
                temp_json_path.unlink()

            except Exception as e:
                print(f"   ❌ Failed to add to database: {str(e)}")
                failed += 1
        else:
            failed += 1

    print(f"\n{'='*80}")
    print(f"\n✅ Processing complete!")
    print(f"   Processed: {processed}")
    print(f"   Failed: {failed}")
    print(f"   Total: {len(policies)}")

    # Show updated statistics
    stats = db.get_policy_statistics()
    print(f"\n📊 Database Statistics:")
    print(f"   Total Policies: {stats['total_policies']}")
    print(f"   Total Providers: {stats['total_providers']}")

if __name__ == "__main__":
    main()
