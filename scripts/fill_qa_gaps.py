"""
Q&A Gap Filler
Uses scraped aggregator data + Gemini to fill missing answers
"""
import os
import sys
import json
import asyncio
from pathlib import Path
from typing import Dict, List, Any, Optional

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import google.generativeai as genai   
from dotenv import load_dotenv

load_dotenv()


class QAGapFiller:
    """Fills missing Q&A answers using scraped data"""

    def __init__(self):
        self.api_key = os.getenv('GOOGLE_API_KEY')
        if not self.api_key:
            raise ValueError("GOOGLE_API_KEY must be set")

        self.client = genai.Client(api_key=self.api_key)
        self.base_dir = Path(__file__).parent.parent
        self.qa_dir = self.base_dir / "policy_qa_database" / "json"
        self.scraped_dir = self.base_dir / "policy_qa_database" / "scraped_data"
        self.enhanced_dir = self.base_dir / "policy_qa_database" / "enhanced_qa"
        self.enhanced_dir.mkdir(exist_ok=True)

    def load_qa_file(self, policy_id: str) -> Optional[Dict[str, Any]]:
        """Load Q&A JSON file"""
        qa_file = self.qa_dir / f"{policy_id}_qa.json"
        if qa_file.exists():
            with open(qa_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return None

    def load_scraped_data(self, policy_id: str) -> Optional[Dict[str, Any]]:
        """Load scraped aggregator data"""
        scraped_file = self.scraped_dir / f"{policy_id}_scraped.json"
        if scraped_file.exists():
            with open(scraped_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return None

    def extract_relevant_scraped_info(self, question: str, scraped_data: Dict[str, Any]) -> str:
        """Extract relevant information from scraped data for a question"""
        relevant_info = []

        question_lower = question.lower()

        # Keywords to look for
        keyword_mapping = {
            'sum insured': ['sum_insured', 'coverage', 'sum insured'],
            'room rent': ['room_rent', 'room rent', 'accommodation'],
            'daycare': ['daycare', 'day care'],
            'ambulance': ['ambulance'],
            'maternity': ['maternity', 'maternal'],
            'newborn': ['newborn', 'new born', 'baby'],
            'ayush': ['ayush', 'ayurveda', 'homeopathy'],
            'opd': ['opd', 'outpatient'],
            'domiciliary': ['domiciliary', 'home treatment'],
            'no claim bonus': ['no_claim_bonus', 'ncb', 'no claim'],
            'restoration': ['restoration', 'restore'],
            'health check': ['health_check', 'health checkup'],
            'critical illness': ['critical_illness', 'critical illness'],
            'waiting period': ['waiting_period', 'waiting period'],
            'exclusion': ['exclusion', 'excluded'],
            'co-payment': ['co-payment', 'copayment', 'co payment'],
            'deductible': ['deductible'],
            'network hospital': ['network', 'hospital'],
            'claim settlement': ['claim_settlement', 'csr']
        }

        # Find matching keywords in question
        for key_phrase, keywords in keyword_mapping.items():
            if key_phrase in question_lower:
                # Search in scraped data
                for source in scraped_data.get('sources', []):
                    source_data = source.get('data', {})

                    for keyword in keywords:
                        for data_key, data_value in source_data.items():
                            if keyword in data_key.lower():
                                if isinstance(data_value, list):
                                    relevant_info.extend(data_value)
                                else:
                                    relevant_info.append(str(data_value))

                                # Also check in full description
                                if 'full_description' in source_data:
                                    desc = source_data['full_description']
                                    if keyword in desc.lower():
                                        # Extract relevant sentences
                                        sentences = desc.split('.')
                                        for sentence in sentences:
                                            if keyword in sentence.lower():
                                                relevant_info.append(sentence.strip())

        return '\n'.join(set(relevant_info[:10]))  # Deduplicate and limit

    async def fill_missing_answer(self, question: str, scraped_info: str, policy_name: str, provider_name: str) -> str:
        """Use Gemini to generate answer from scraped data"""
        if not scraped_info.strip():
            return "Information not available in policy documents or aggregator sites"

        prompt = f"""You are an insurance expert analyzing the "{policy_name}" policy by {provider_name}.

SCRAPED INFORMATION FROM AGGREGATOR SITES:
{scraped_info}

USER QUESTION: {question}

Based on the scraped information above, provide a concise, factual answer to the question.

IMPORTANT RULES:
1. ONLY use information from the scraped data above
2. Be specific - include numbers, percentages, amounts when available
3. Keep answer to 2-4 sentences
4. If the scraped data doesn't fully answer the question, say "Partial information available: [what you know]"
5. Use **bold** for key terms and numbers
6. NO assumptions or external knowledge

ANSWER:"""

        try:
            response = self.client.models.generate_content(
                model='gemini-2.5-pro',
                contents=prompt,
                config=genai.types.GenerateContentConfig(
                    max_output_tokens=500,
                    temperature=0.2
                )
            )

            if hasattr(response, 'text') and response.text:
                return response.text.strip()
            elif hasattr(response, 'candidates') and len(response.candidates) > 0:
                candidate = response.candidates[0]
                if hasattr(candidate, 'content') and candidate.content:
                    if hasattr(candidate.content, 'parts') and candidate.content.parts:
                        return candidate.content.parts[0].text.strip()

            return "Unable to generate answer from scraped data"

        except Exception as e:
            print(f"      Error generating answer: {str(e)}")
            return f"Error: {str(e)}"

    async def enhance_qa_file(self, policy_id: str):
        """Enhance Q&A file by filling missing answers with scraped data"""
        print(f"\n{'='*80}")
        print(f"Enhancing Q&A for: {policy_id}")
        print(f"{'='*80}")

        # Load Q&A and scraped data
        qa_data = self.load_qa_file(policy_id)
        if not qa_data:
            print(f"❌ Q&A file not found for {policy_id}")
            return

        scraped_data = self.load_scraped_data(policy_id)
        if not scraped_data or not scraped_data.get('sources'):
            print(f"⚠️  No scraped data found for {policy_id}")
            print(f"   Run: python scripts/policy_web_scraper.py first")
            return

        print(f"✅ Loaded Q&A: {len(qa_data['qa_pairs'])} questions")
        print(f"✅ Loaded scraped data from {len(scraped_data['sources'])} sources")

        # Find missing answers
        missing_qa = [qa for qa in qa_data['qa_pairs'] if 'Unable to generate answer' in qa['answer'] or 'Error:' in qa['answer']]

        print(f"\n📝 Found {len(missing_qa)} missing answers to fill")

        filled_count = 0

        for idx, qa in enumerate(missing_qa, 1):
            question = qa['question']
            print(f"\n  [{idx}/{len(missing_qa)}] {question[:70]}...")

            # Extract relevant scraped info
            scraped_info = self.extract_relevant_scraped_info(question, scraped_data)

            if scraped_info.strip():
                print(f"    Found {len(scraped_info)} chars of relevant data")

                # Generate answer
                new_answer = await self.fill_missing_answer(
                    question,
                    scraped_info,
                    qa_data['policy_name'],
                    qa_data['provider_name']
                )

                # Update answer in qa_data
                for qa_pair in qa_data['qa_pairs']:
                    if qa_pair['question'] == question:
                        qa_pair['answer'] = new_answer
                        qa_pair['answer_source'] = 'scraped_data'
                        filled_count += 1
                        break

                print(f"    ✅ Answer updated")

                # Delay to avoid rate limiting
                await asyncio.sleep(0.5)
            else:
                print(f"    ⚠️  No relevant scraped data found")

        # Save enhanced Q&A
        enhanced_file = self.enhanced_dir / f"{policy_id}_enhanced_qa.json"
        with open(enhanced_file, 'w', encoding='utf-8') as f:
            json.dump(qa_data, f, indent=2, ensure_ascii=False)

        print(f"\n{'='*80}")
        print(f"✅ Enhancement complete!")
        print(f"   Filled answers: {filled_count}/{len(missing_qa)}")
        print(f"   Saved to: {enhanced_file}")
        print(f"{'='*80}")

    async def enhance_all_qa_files(self):
        """Enhance all Q&A files with scraped data"""
        qa_files = list(self.qa_dir.glob("*_qa.json"))

        print(f"\n🚀 Enhancing {len(qa_files)} Q&A files with scraped data...")

        for idx, qa_file in enumerate(qa_files, 1):
            policy_id = qa_file.stem.replace('_qa', '')
            print(f"\n[{idx}/{len(qa_files)}] Processing: {policy_id}")

            await self.enhance_qa_file(policy_id)

            # Delay between policies
            await asyncio.sleep(2)

        print(f"\n{'='*80}")
        print(f"✅ ALL Q&A FILES ENHANCED!")
        print(f"📁 Enhanced files: {self.enhanced_dir}")
        print(f"{'='*80}")


async def main():
    """Main entry point"""
    filler = QAGapFiller()

    # Enhance Q&A for test policy
    await filler.enhance_qa_file("MAGHLIP20101V021920_ONEHEALTH")


if __name__ == "__main__":
    asyncio.run(main())
