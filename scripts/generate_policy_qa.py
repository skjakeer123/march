"""
Comprehensive Policy Q&A Generator
Generates 40 questions and answers for each insurance policy using Gemini AI
"""
import os
import sys
import json
import asyncio
import sqlite3
from pathlib import Path
from typing import Dict, List, Any
from datetime import datetime
import pandas as pd

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.gemini_service import GeminiPolicyService
from backend.database import PolicyDatabase
import google.generativeai as genai   
from dotenv import load_dotenv

load_dotenv()

# 40 Comprehensive Questions Template (covering all policy aspects)
QUESTION_TEMPLATE = [
    # Basic Policy Information (5 questions)
    "What is the name of this insurance policy and which company provides it?",
    "What type of policy is this (Individual/Family Floater/Senior Citizen)?",
    "What are the sum insured options available in this policy?",
    "What are the premium payment modes available?",
    "Is this policy eligible for tax benefits under Section 80D?",

    # Coverage & Benefits (10 questions)
    "What is covered under in-patient hospitalization in this policy?",
    "How many days of pre-hospitalization and post-hospitalization are covered?",
    "What are the room rent limits in this policy?",
    "Are daycare procedures covered? If yes, provide details.",
    "Is ambulance cover available? What is the limit per hospitalization?",
    "Is maternity coverage available? What is the waiting period and coverage limit?",
    "Does this policy cover newborn baby expenses? What are the details?",
    "Are AYUSH treatments (Ayurveda, Yoga, Unani, Siddha, Homeopathy) covered?",
    "Is domiciliary hospitalization covered? What are the conditions?",
    "Does this policy offer OPD (Outpatient Department) coverage?",

    # Special Features & Benefits (8 questions)
    "What is the No Claim Bonus benefit in this policy? How much can it increase?",
    "Does this policy offer restoration benefit? How does it work?",
    "Is annual health check-up included? What is covered?",
    "Are organ donor expenses covered in this policy?",
    "Does this policy cover critical illnesses? What are they?",
    "Is there a provision for lifelong renewal in this policy?",
    "What alternative treatment options are covered (if any)?",
    "Are there any wellness or preventive care benefits?",

    # Waiting Periods (4 questions)
    "What is the initial waiting period for this policy?",
    "What is the waiting period for pre-existing diseases?",
    "What is the waiting period for specific ailments/diseases?",
    "Are there any waiting period waivers available?",

    # Exclusions & Limitations (5 questions)
    "What are the major exclusions in this policy?",
    "Are there any disease-specific sub-limits? What are they?",
    "What treatments or conditions are permanently excluded?",
    "Are cosmetic or plastic surgeries covered?",
    "What are the geographical limitations (if any)?",

    # Co-payment & Cost Sharing (3 questions)
    "Is co-payment applicable in this policy? What percentage?",
    "Are there any deductibles in this policy?",
    "How does zone-based co-payment work (if applicable)?",

    # Claims & Network (3 questions)
    "What is the claim settlement ratio of the insurance provider?",
    "How many network hospitals does this policy have access to?",
    "What is the cashless claim process for this policy?",

    # Comparison & Value (2 questions)
    "What makes this policy unique compared to other health insurance policies?",
    "Who should consider buying this policy (target customer profile)?"
]


class PolicyQAGenerator:
    def __init__(self):
        self.api_key = os.getenv('GOOGLE_API_KEY')
        if not self.api_key:
            raise ValueError("GOOGLE_API_KEY must be set")

        self.client = genai.Client(api_key=self.api_key)
        self.db = PolicyDatabase()
        self.gemini_service = GeminiPolicyService()

        # Output directories
        self.base_dir = Path(__file__).parent.parent
        self.qa_dir = self.base_dir / "policy_qa_database"
        self.json_dir = self.qa_dir / "json"
        self.excel_dir = self.qa_dir / "excel"

    def create_qa_prompt(self, policy_data: Dict[str, Any], question: str) -> str:
        """Create a prompt for generating Q&A"""
        policy_name = policy_data.get("policy_identification", {}).get("plan_name", "Unknown")
        provider_name = policy_data.get("provider_information", {}).get("provider_name", "Unknown")

        return f"""You are an expert insurance analyst. Answer the following question about the "{policy_name}" policy by {provider_name} based STRICTLY on the policy data provided.

POLICY DATA:
{json.dumps(policy_data, indent=2)}

QUESTION: {question}

INSTRUCTIONS:
1. Answer ONLY based on the policy data provided above
2. Be factual, precise, and concise (2-4 sentences)
3. If specific information is not available in the policy data, clearly state: "Information not available in policy documents"
4. Include specific numbers, percentages, limits, and amounts when available
5. Use simple, clear language without jargon
6. DO NOT make assumptions or add information not in the policy data

ANSWER:"""

    async def generate_answer_for_question(self, policy_data: Dict[str, Any], question: str, policy_id: str) -> str:
        """Generate answer using Gemini AI"""
        try:
            # First check if we can answer from structured data directly
            direct_answer = self.get_direct_answer(policy_data, question)
            if direct_answer:
                return direct_answer

            # Use Gemini for complex questions
            prompt = self.create_qa_prompt(policy_data, question)

            response = self.client.models.generate_content(
                model='gemini-2.5-pro',
                contents=prompt,
                config=genai.types.GenerateContentConfig(
                    max_output_tokens=500,
                    temperature=0.3  # Lower temperature for more factual responses
                )
            )

            # Extract response text
            if hasattr(response, 'text') and response.text:
                return response.text.strip()
            elif hasattr(response, 'candidates') and len(response.candidates) > 0:
                candidate = response.candidates[0]
                if hasattr(candidate, 'content') and candidate.content:
                    if hasattr(candidate.content, 'parts') and candidate.content.parts:
                        return candidate.content.parts[0].text.strip()

            return "Unable to generate answer"

        except Exception as e:
            print(f"Error generating answer: {str(e)}")
            return f"Error: {str(e)}"

    def get_direct_answer(self, policy_data: Dict[str, Any], question: str) -> str:
        """Get direct answers for simple factual questions from structured data"""
        q_lower = question.lower()

        # Policy identification
        if "name of this insurance policy" in q_lower or "which company provides" in q_lower:
            policy_name = policy_data.get("policy_identification", {}).get("plan_name", "N/A")
            provider = policy_data.get("provider_information", {}).get("provider_name", "N/A")
            return f"This is the **{policy_name}** policy provided by **{provider}**."

        # Policy type
        if "type of policy" in q_lower and ("individual" in q_lower or "family" in q_lower):
            policy_type = policy_data.get("policy_identification", {}).get("policy_category", "N/A")
            return f"This is a **{policy_type}** policy."

        # Sum insured
        if "sum insured options" in q_lower:
            options = policy_data.get("core_financials_and_terms", {}).get("sum_insured_options", [])
            if options:
                formatted = ", ".join([f"₹{opt:,}" if isinstance(opt, (int, float)) else str(opt) for opt in options])
                return f"The sum insured options available are: **{formatted}**."

        # Payment modes
        if "premium payment modes" in q_lower:
            modes = policy_data.get("core_financials_and_terms", {}).get("premium_details", {}).get("payment_modes", [])
            if modes:
                return f"Premium payment modes: **{', '.join(modes)}**."

        # Tax benefits
        if "tax benefit" in q_lower and "80d" in q_lower:
            eligible = policy_data.get("core_financials_and_terms", {}).get("is_tax_benefit_eligible_80d", False)
            return f"**{'Yes' if eligible else 'No'}**, this policy {'is' if eligible else 'is not'} eligible for tax benefits under Section 80D."

        # Claim settlement ratio
        if "claim settlement ratio" in q_lower:
            csr = policy_data.get("provider_information", {}).get("claim_settlement_ratio", 0)
            if csr > 0:
                return f"The claim settlement ratio of the insurance provider is **{csr}%**."

        # Network hospitals
        if "network hospitals" in q_lower and "how many" in q_lower:
            count = policy_data.get("provider_information", {}).get("network_hospitals_count", 0)
            if count > 0:
                return f"This policy has access to **{count:,}** network hospitals across India."

        # Waiting periods
        if "initial waiting period" in q_lower:
            days = policy_data.get("conditions_and_cost_sharing", {}).get("waiting_periods", {}).get("initial_period_days", 0)
            return f"The initial waiting period is **{days} days**."

        if "waiting period for pre-existing" in q_lower:
            years = policy_data.get("conditions_and_cost_sharing", {}).get("waiting_periods", {}).get("pre_existing_diseases_period_years", 0)
            return f"The waiting period for pre-existing diseases is **{years} years**."

        if "waiting period for specific ailments" in q_lower:
            years = policy_data.get("conditions_and_cost_sharing", {}).get("waiting_periods", {}).get("specific_ailments_period_years", 0)
            return f"The waiting period for specific ailments/diseases is **{years} years**."

        # Co-payment
        if "co-payment applicable" in q_lower or "copayment applicable" in q_lower:
            applicable = policy_data.get("conditions_and_cost_sharing", {}).get("co_payment", {}).get("is_applicable", False)
            details = policy_data.get("conditions_and_cost_sharing", {}).get("co_payment", {}).get("details", "")
            if applicable:
                return f"**Yes**, co-payment is applicable. {details}"
            else:
                return "**No**, co-payment is not applicable in this policy."

        return None  # No direct answer available

    async def generate_qa_for_policy(self, policy_id: str) -> Dict[str, Any]:
        """Generate 40 Q&A pairs for a single policy"""
        print(f"\n{'='*80}")
        print(f"Generating Q&A for Policy: {policy_id}")
        print(f"{'='*80}")

        # Get policy data
        policy_record = self.db.get_policy_by_id(policy_id)
        if not policy_record:
            print(f"❌ Policy not found: {policy_id}")
            return None

        policy_data = policy_record.get("raw_json", {})
        policy_name = policy_data.get("policy_identification", {}).get("plan_name", policy_id)
        provider_name = policy_data.get("provider_information", {}).get("provider_name", "Unknown")

        qa_pairs = []

        for idx, question in enumerate(QUESTION_TEMPLATE, 1):
            print(f"  [{idx}/40] Generating answer for: {question[:60]}...")

            answer = await self.generate_answer_for_question(policy_data, question, policy_id)

            qa_pairs.append({
                "question_number": idx,
                "question": question,
                "answer": answer,
                "category": self.categorize_question(question)
            })

            # Small delay to avoid rate limiting
            await asyncio.sleep(0.5)

        result = {
            "policy_id": policy_id,
            "policy_name": policy_name,
            "provider_name": provider_name,
            "generated_at": datetime.now().isoformat(),
            "total_questions": len(qa_pairs),
            "qa_pairs": qa_pairs
        }

        # Save to JSON
        json_path = self.json_dir / f"{policy_id}_qa.json"
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)

        print(f"✅ Generated {len(qa_pairs)} Q&A pairs for {policy_name}")
        print(f"   Saved to: {json_path}")

        return result

    def categorize_question(self, question: str) -> str:
        """Categorize question into topics"""
        q_lower = question.lower()

        if any(word in q_lower for word in ["name", "type", "sum insured", "premium", "tax"]):
            return "Basic Information"
        elif any(word in q_lower for word in ["covered", "hospitalization", "daycare", "ambulance", "maternity", "opd"]):
            return "Coverage & Benefits"
        elif any(word in q_lower for word in ["no claim bonus", "restoration", "health check", "critical illness", "renewal"]):
            return "Special Features"
        elif any(word in q_lower for word in ["waiting period"]):
            return "Waiting Periods"
        elif any(word in q_lower for word in ["exclusion", "sub-limit", "excluded", "cosmetic"]):
            return "Exclusions & Limitations"
        elif any(word in q_lower for word in ["co-payment", "deductible", "zone"]):
            return "Cost Sharing"
        elif any(word in q_lower for word in ["claim", "network", "cashless"]):
            return "Claims & Network"
        else:
            return "General"

    async def generate_all_policies_qa(self, limit: int = None):
        """Generate Q&A for all policies"""
        policies = self.db.get_all_policies()

        if limit:
            policies = policies[:limit]

        print(f"\n🚀 Starting Q&A Generation for {len(policies)} policies...")
        print(f"📁 Output directory: {self.qa_dir}")

        all_results = []

        for idx, policy in enumerate(policies, 1):
            policy_id = policy['id']
            print(f"\n[{idx}/{len(policies)}] Processing: {policy_id}")

            result = await self.generate_qa_for_policy(policy_id)
            if result:
                all_results.append(result)

        # Generate master Excel file
        self.export_to_excel(all_results)

        print(f"\n{'='*80}")
        print(f"✅ COMPLETED: Generated Q&A for {len(all_results)} policies")
        print(f"📊 Total Q&A pairs: {len(all_results) * 40}")
        print(f"📁 JSON files: {self.json_dir}")
        print(f"📊 Excel files: {self.excel_dir}")
        print(f"{'='*80}")

    def export_to_excel(self, all_results: List[Dict[str, Any]]):
        """Export all Q&A to Excel files"""
        print(f"\n📊 Exporting to Excel...")

        # 1. Create master Excel with all policies
        master_data = []
        for result in all_results:
            for qa in result['qa_pairs']:
                master_data.append({
                    'Policy ID': result['policy_id'],
                    'Policy Name': result['policy_name'],
                    'Provider': result['provider_name'],
                    'Question #': qa['question_number'],
                    'Category': qa['category'],
                    'Question': qa['question'],
                    'Answer': qa['answer']
                })

        master_df = pd.DataFrame(master_data)
        master_path = self.excel_dir / f"All_Policies_QA_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"

        with pd.ExcelWriter(master_path, engine='openpyxl') as writer:
            master_df.to_excel(writer, sheet_name='All Policies Q&A', index=False)

            # Auto-adjust column widths
            worksheet = writer.sheets['All Policies Q&A']
            for idx, col in enumerate(master_df.columns):
                max_length = max(
                    master_df[col].astype(str).apply(len).max(),
                    len(col)
                )
                worksheet.column_dimensions[chr(65 + idx)].width = min(max_length + 2, 100)

        print(f"✅ Master Excel: {master_path}")

        # 2. Create individual Excel files per policy
        for result in all_results:
            policy_data = []
            for qa in result['qa_pairs']:
                policy_data.append({
                    'Question #': qa['question_number'],
                    'Category': qa['category'],
                    'Question': qa['question'],
                    'Answer': qa['answer']
                })

            policy_df = pd.DataFrame(policy_data)
            policy_path = self.excel_dir / f"{result['policy_id']}_QA.xlsx"

            with pd.ExcelWriter(policy_path, engine='openpyxl') as writer:
                policy_df.to_excel(writer, sheet_name=result['policy_name'][:31], index=False)

                # Auto-adjust column widths
                worksheet = writer.sheets[result['policy_name'][:31]]
                for idx, col in enumerate(policy_df.columns):
                    max_length = max(
                        policy_df[col].astype(str).apply(len).max(),
                        len(col)
                    )
                    worksheet.column_dimensions[chr(65 + idx)].width = min(max_length + 2, 100)

        print(f"✅ Individual Excel files: {len(all_results)} files created")


async def main():
    """Main entry point"""
    generator = PolicyQAGenerator()

    # Generate for all policies (or limit for testing)
    # Use limit=3 for testing, None for all policies
    await generator.generate_all_policies_qa(limit=None)


if __name__ == "__main__":
    asyncio.run(main())
