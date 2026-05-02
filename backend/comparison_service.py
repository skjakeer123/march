"""
Policy comparison service for multi-policy analysis.
"""
import os
import logging
import asyncio
import json
import re
from html import escape
from typing import Dict, List, Any, Optional

import google.generativeai as genai   
from dotenv import load_dotenv

from prompts import (
    COMPARISON_SYNTHESIS_PROMPT,
    COMPARISON_GENERAL_SYNTHESIS_PROMPT,
    COMPARISON_PDF_INDIVIDUAL_PROMPT,
    COMPARISON_PDF_MERGE_PROMPT,
    COMPARISON_ROUTE_CLASSIFIER_PROMPT,
    COMPARISON_SMART_QUESTION_PROMPT,
    SINGLE_POLICY_RESPONSE_PROMPT,
)
from gemini_service import GeminiPolicyService
from cache import cache

# Import prompt_manager for custom prompt support
# Uses custom prompt if available, falls back to default otherwise
try:
    from prompt_manager import get_prompt as _get_custom_prompt, log_prompt_sent
    def get_effective_prompt(prompt_name: str, default: str) -> str:
        """Get custom prompt if available, fallback to default."""
        custom = _get_custom_prompt(prompt_name)
        return custom if custom else default
except ImportError:
    def get_effective_prompt(prompt_name: str, default: str) -> str:
        """Fallback: always use default when prompt_manager not available."""
        return default
    def log_prompt_sent(*args, **kwargs):
        pass


DEFAULT_FLIP_CARD_STYLES = """<style>
.comparison-flipcards { margin-top: 1.5rem; }
.comparison-flipcards h3 { font-size: 1.1rem; font-weight: 600; margin-bottom: 0.75rem; color: #0f172a; }
.comparison-flipcards p { margin: 0; }
.flip-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; }
.flip-card { width: 100%; perspective: 1000px; }
.flip-inner { position: relative; width: 100%; height: 170px; text-align: center; transition: transform 0.6s; transform-style: preserve-3d; }
.flip-card:hover .flip-inner { transform: rotateY(180deg); }
.flip-front, .flip-back { position: absolute; width: 100%; height: 100%; border: 1px solid #d4d4d4; border-radius: 12px; backface-visibility: hidden; display: flex; align-items: center; justify-content: center; padding: 12px; font-size: 0.9rem; line-height: 1.3; word-wrap: break-word; background: #ffffff; }
.flip-front { font-weight: 600; color: #0f172a; background: #f8fafc; }
.flip-back { transform: rotateY(180deg); background: #f1f5f9; color: #1f2937; }
</style>"""

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)


class ComparisonService:
    """Handles multi-policy comparison queries"""
    
    def __init__(self):
        self.api_key = os.getenv('GOOGLE_API_KEY')
        if not self.api_key:
            raise ValueError("GOOGLE_API_KEY must be set in the environment")
        
        # Initialize the Google GenAI client
        self.client = genai.Client(api_key=self.api_key)
        
        # Use Pro model for quality comparisons
        self.model_name = "gemini-2.5-pro"
        
        # Initialize Gemini service for individual policy analysis
        self.gemini_service = GeminiPolicyService()
    
    # Keywords indicating a specific feature comparison (not general)
    FEATURE_KEYWORDS = [
        "copayment", "copay", "co-payment", "co pay",
        "maternity", "room rent", "claim settlement", "csr",
        "waiting period", "pre-existing", "restoration",
        "no claim bonus", "ncb", "daycare", "ambulance",
        "network hospital", "sum insured", "premium",
        "sub-limit", "sublimit", "exclusion", "deductible",
        "cashless", "reimbursement", "critical illness",
        "pre hospitalization", "post hospitalization",
        "tax benefit", "lifelong renewal", "newborn",
    ]

    # Patterns indicating a general/holistic comparison
    GENERAL_PATTERNS = [
        r"\bwhich\b.*\bbetter\b",
        r"\bwhich\b.*\bgood\b",
        r"\bwhich\b.*\bsuper(ior)?\b",
        r"\bcompare\b.*\b(these|them|two|both|policies|overall)\b",
        r"\b(overall|holistic|complete|full)\b.*\bcompar",
        r"\bgive\b.*\bbetter\b",
        r"\brecommend\b",
        r"\bwhich\b.*\bchoose\b",
        r"\bwhich\b.*\bpick\b",
        r"\bwhich\b.*\bselect\b",
        r"\bbetter\b.*\bpolic",
        r"\bbest\b.*\bpolic",
        r"\bdifferences?\b.*\bbetween\b",
    ]

    GENERAL_OVERVIEW_QUESTION = (
        "Summarize the key features of this policy including: "
        "claim settlement ratio, copayment, room rent limits, waiting periods, "
        "maternity coverage, restoration benefit, no claim bonus, and any unique features. "
        "Be concise with specific numbers for each feature."
    )

    # Keywords indicating a complex comparison that needs PDF-level detail
    COMPLEX_COMPARISON_KEYWORDS = [
        "exclusion", "exclusions",
        "sub-limit", "sub limit", "sublimit", "sub-limits", "sublimits",
        "fine print", "fine-print",
        "loophole", "loopholes",
        "hidden clause", "hidden clauses",
        "claim denial", "claim denials", "claim rejected", "claim rejection",
        "exact wording", "exact terms",
        "not covered", "what is not",
        "what happens if", "what if",
        "disease-specific", "disease specific",
        "cancer", "dialysis", "transplant", "kidney", "heart", "cardiac",
        "rider terms", "rider conditions",
        "grievance", "arbitration", "dispute",
        "capping", "cap on", "maximum limit",
        "co-pay condition", "copay condition",
        "pre-existing condition", "pre existing condition",
        "mental health", "maternity exclusion",
    ]

    def _is_complex_comparison(self, question: str) -> bool:
        """
        Keyword-based fallback for detecting complex comparison questions.

        NOTE: This is now used only as a fallback when the LLM-based
        _classify_comparison_route() fails. The LLM classifier is the
        primary route decision maker.
        """
        q_lower = question.lower().strip()
        for keyword in self.COMPLEX_COMPARISON_KEYWORDS:
            if keyword in q_lower:
                logger.info(f"Complex comparison detected via keyword fallback (keyword: '{keyword}')")
                return True
        return False

    async def _classify_comparison_route(self, question: str) -> str:
        """
        Classify whether a comparison question should use DB_JSON (Route 1)
        or PDF_ANALYSIS (Route 2).

        Currently forced to always use PDF_ANALYSIS for more accurate,
        document-grounded answers. Route 1 (DB_JSON) is kept as fallback
        in _compare_two_policies() when PDFs are unavailable.

        Args:
            question: The user's comparison question

        Returns:
            "PDF_ANALYSIS" (always)
        """
        logger.info(f"[ROUTE_CLASSIFIER] Forced PDF_ANALYSIS for: '{question[:80]}...'")
        return "PDF_ANALYSIS"

    async def _generate_smart_questions(
        self,
        question: str,
        policy_a_name: str,
        policy_b_name: str,
        chat_history: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        Smart Question Generator: Replaces the route classifier.

        Determines if the question targets a single policy or both,
        and generates tailored, expanded questions for each PDF analysis.

        Returns:
            Dict with keys: mode, target_policy, question_for_a, question_for_b, reasoning
        """
        try:
            # Build chat history text
            history_text = ""
            if chat_history:
                recent = chat_history[-5:]
                history_lines = []
                for msg in recent:
                    role = msg.get('role', msg.get('sender', 'user'))
                    content = msg.get('content', msg.get('text', ''))
                    history_lines.append(f"{role}: {content[:200]}")
                history_text = "\n".join(history_lines)

            prompt_template = get_effective_prompt(
                "COMPARISON_SMART_QUESTION_PROMPT", COMPARISON_SMART_QUESTION_PROMPT
            )
            prompt = prompt_template.format(
                policy_a_name=policy_a_name,
                policy_b_name=policy_b_name,
                chat_history=history_text or "No previous chat history",
                question=question,
            )

            log_prompt_sent(
                "COMPARISON_SMART_QUESTION_PROMPT", "gemini-2.0-flash",
                prompt, prompt_template != COMPARISON_SMART_QUESTION_PROMPT
            )

            # Use Gemini Flash for fast classification
            response = self.client.models.generate_content(
                model="gemini-2.0-flash",
                contents=prompt,
                config=genai.types.GenerateContentConfig(
                    temperature=0.1,
                    max_output_tokens=500,
                )
            )

            response_text = response.text.strip()
            logger.debug(f"Smart question generator raw response: {response_text}")

            # Extract JSON from markdown blocks if present
            if "```json" in response_text:
                response_text = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                response_text = response_text.split("```")[1].split("```")[0].strip()

            result = json.loads(response_text)

            logger.info(
                f"[SMART_Q] mode={result.get('mode')}, target={result.get('target_policy')}, "
                f"reasoning={result.get('reasoning', '')[:100]}"
            )

            return result

        except Exception as e:
            logger.warning(f"Smart question generator failed: {e}, defaulting to BOTH mode")
            return {
                "mode": "BOTH",
                "target_policy": None,
                "question_for_a": question,
                "question_for_b": question,
                "reasoning": f"Fallback due to error: {str(e)}"
            }

    async def _analyze_single_policy_pdf(
        self,
        question: str,
        policy_id: str,
        policy_name: str,
        pdf_path: str,
        tailored_question: str,
    ) -> Dict[str, Any]:
        """
        Analyze a single policy's PDF and format the response.
        Used when the Smart Question Generator detects a single-policy question.
        """
        try:
            # Get provider name
            policy_data = self.gemini_service.get_policy_document(policy_id)
            provider_name = (policy_data or {}).get("provider_information", {}).get("provider_name", "Unknown")

            # Build the individual analysis prompt with the tailored question
            individual_prompt = get_effective_prompt(
                "COMPARISON_PDF_INDIVIDUAL_PROMPT", COMPARISON_PDF_INDIVIDUAL_PROMPT
            ).format(
                policy_name=policy_name,
                provider_name=provider_name,
                question=tailored_question,
            )

            logger.info(f"Single policy PDF analysis for {policy_name}")
            analysis = await self._call_gemini_with_pdf(pdf_path, individual_prompt)

            if not analysis:
                return {"success": False, "error": f"Empty analysis for {policy_name}"}

            # Format using the single-policy response prompt
            format_prompt = get_effective_prompt(
                "SINGLE_POLICY_RESPONSE_PROMPT", SINGLE_POLICY_RESPONSE_PROMPT
            ).format(
                question=question,
                policy_name=policy_name,
                analysis=analysis,
            )
            log_prompt_sent(
                "SINGLE_POLICY_RESPONSE_PROMPT", self.model_name,
                format_prompt, False
            )

            response = self.client.models.generate_content(
                model=self.model_name,
                contents=format_prompt,
                config=genai.types.GenerateContentConfig(
                    temperature=0.7,
                    max_output_tokens=2000,
                    safety_settings=[
                        genai.types.SafetySetting(category="HARM_CATEGORY_DANGEROUS_CONTENT", threshold="BLOCK_NONE"),
                        genai.types.SafetySetting(category="HARM_CATEGORY_HARASSMENT", threshold="BLOCK_NONE"),
                        genai.types.SafetySetting(category="HARM_CATEGORY_HATE_SPEECH", threshold="BLOCK_NONE"),
                        genai.types.SafetySetting(category="HARM_CATEGORY_SEXUALLY_EXPLICIT", threshold="BLOCK_NONE"),
                    ]
                )
            )

            formatted_text = ""
            if hasattr(response, 'text') and response.text:
                formatted_text = response.text.strip()
            elif hasattr(response, 'candidates') and len(response.candidates) > 0:
                candidate = response.candidates[0]
                if hasattr(candidate, 'content') and candidate.content:
                    if hasattr(candidate.content, 'parts') and candidate.content.parts:
                        part = candidate.content.parts[0]
                        if hasattr(part, 'text') and part.text:
                            formatted_text = part.text.strip()

            if not formatted_text:
                formatted_text = analysis  # Use raw analysis as fallback

            summary_html = self._markdown_to_html(formatted_text)
            html_response = f"""
<div class="policy-comparison-container" style="font-family: system-ui, -apple-system, sans-serif;">
    <div class="comparison-synthesis" style="padding: 1.5rem; background-color: #f8fafc; border-radius: 0.75rem; line-height: 1.7;">
        {summary_html}
    </div>
</div>
"""

            logger.info(f"Single policy analysis completed for {policy_name}")

            return {
                "success": True,
                "intent": "COMPARISON",
                "comparison_type": "single_policy",
                "comparison_route": "pdf_analysis_single",
                "response": html_response,
                "individual_answers": {
                    "policy": {
                        "name": policy_name,
                        "id": policy_id,
                        "answer": analysis,
                    }
                }
            }

        except Exception as e:
            logger.error(f"Error in single policy PDF analysis: {str(e)}", exc_info=True)
            return {"success": False, "error": str(e)}

    def _is_general_comparison(self, question: str) -> bool:
        """Detect if the question is a general/holistic comparison (no specific feature)."""
        q_lower = question.lower().strip()

        # If any specific feature keyword is mentioned, it's NOT a general comparison
        for keyword in self.FEATURE_KEYWORDS:
            if keyword in q_lower:
                return False

        # Check if it matches general comparison patterns
        for pattern in self.GENERAL_PATTERNS:
            if re.search(pattern, q_lower):
                return True

        return False

    async def compare_policies(
        self,
        question: str,
        policies: List[Dict[str, Any]],
        chat_history: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Compare multiple policies based on user question.
        
        For 2 policies:
        1. Get individual answer for Policy A
        2. Get individual answer for Policy B
        3. Generate comparison synthesis
        
        Args:
            question: User's comparison question
            policies: List of policy objects to compare (2+)
            chat_history: Previous chat messages for context
        
        Returns:
            Dict with individual answers and comparison synthesis
        """
        try:
            if not policies or len(policies) < 2:
                return {
                    "success": False,
                    "error": "At least 2 policies required for comparison",
                    "response": "Please select at least 2 policies to compare."
                }
            
            # Generate cache key - use policy_id (string) instead of id (integer row ID)
            policy_ids = [p.get('policy_id', p.get('id', '')) for p in policies]
            cache_key = cache._make_key((
                "policy_comparison",
                question.lower().strip(),
                str(sorted(policy_ids))
            ))
            
            # Check cache first
            cached_result = cache.get(cache_key)
            if cached_result:
                logger.info(f"Policy comparison cache hit for: {question[:50]}...")
                return cached_result
            
            # Handle 2-policy comparison (most common)
            if len(policies) == 2:
                result = await self._compare_two_policies(
                    question, policies[0], policies[1], chat_history or []
                )
            else:
                # Handle 3+ policy comparison
                result = await self._compare_multiple_policies(
                    question, policies, chat_history or []
                )
            
            # Cache for 15 minutes
            cache.set(cache_key, result, ttl=900)
            
            return result
            
        except Exception as e:
            logger.error(f"Error in policy comparison: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
                "response": "I encountered an error while comparing the policies. Please try again."
            }
    
    def _get_policy_premiums(self, policy_id: str) -> List[Dict[str, Any]]:
        """Fetch premium data for a policy from the policy_premiums table"""
        from database import PolicyDatabaseV2
        import sqlite3

        try:
            db = PolicyDatabaseV2()
            conn = sqlite3.connect(db.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            cursor.execute("""
                SELECT coverage_amount, monthly_premium, annual_premium
                FROM policy_premiums
                WHERE policy_id = ?
                ORDER BY coverage_amount ASC
            """, (policy_id,))

            rows = cursor.fetchall()
            conn.close()

            return [dict(row) for row in rows]

        except Exception as e:
            logger.error(f"Error fetching policy premiums: {e}")
            return []

    def _format_premium_text(self, premiums: List[Dict[str, Any]]) -> str:
        """Format premium data as readable text for the LLM prompt"""
        if not premiums:
            return "Premium data not available"

        lines = []
        for premium in premiums:
            coverage = premium.get('coverage_amount', 0)
            monthly = premium.get('monthly_premium', 0)
            annual = premium.get('annual_premium', 0)

            coverage_str = f"{coverage}L" if coverage < 100 else f"{coverage}L (Super Top-up)"
            if coverage == 9999:
                coverage_str = "Unlimited"

            lines.append(f"  - {coverage_str} coverage: \u20b9{monthly}/month (\u20b9{annual}/year)")

        return "Premium Options:\n" + "\n".join(lines)

    def _get_policy_facts(self, policy_id: str) -> Dict[str, Any]:
        """Fetch key facts about a policy from V2 database"""
        from database import PolicyDatabaseV2
        import sqlite3

        try:
            db = PolicyDatabaseV2()
            conn = sqlite3.connect(db.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            # Use V2 schema column names
            cursor.execute("""
                SELECT
                    plan_name,
                    provider_name,
                    claim_settlement_ratio,
                    network_hospitals_count,
                    premium_value,
                    has_maternity_cover,
                    has_daycare_procedures,
                    has_no_claim_bonus,
                    has_restoration_benefit,
                    copay_applicable,
                    copay_base_percentage,
                    cost_sharing
                FROM policies_v2
                WHERE policy_id = ?
            """, (policy_id,))

            row = cursor.fetchone()
            conn.close()

            if row:
                facts = dict(row)
                # Add premium data from policy_premiums table
                facts['premiums'] = self._get_policy_premiums(policy_id)
                return facts
            return {}

        except Exception as e:
            logger.error(f"Error fetching policy facts: {e}")
            return {}

    async def _compare_two_policies(
        self,
        question: str,
        policy_a: Dict[str, Any],
        policy_b: Dict[str, Any],
        chat_history: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Compare exactly two policies using one of two routes:
        - Route 2 (PDF): For complex questions (exclusions, sub-limits, fine print)
          → parallel PDF analysis + merge
        - Route 1 (DB/JSON): For general/feature comparisons
          → full structured JSON context + single synthesis call
        """

        try:
            # Use policy_id (string) instead of id (integer row ID)
            policy_a_id = policy_a.get('policy_id', policy_a.get('id', ''))
            policy_b_id = policy_b.get('policy_id', policy_b.get('id', ''))
            policy_a_name = policy_a.get('name', policy_a.get('plan_name', 'Policy A'))
            policy_b_name = policy_b.get('name', policy_b.get('plan_name', 'Policy B'))

            logger.info(f"Comparing two policies: {policy_a_name} vs {policy_b_name}")

            # --- Smart Question Generator (replaces route classifier) ---
            smart_q = await self._generate_smart_questions(
                question=question,
                policy_a_name=policy_a_name,
                policy_b_name=policy_b_name,
                chat_history=chat_history,
            )

            mode = smart_q.get("mode", "BOTH")

            pdf_a = self.gemini_service.get_pdf_path_for_policy(policy_a_id)
            pdf_b = self.gemini_service.get_pdf_path_for_policy(policy_b_id)

            if mode == "SINGLE_POLICY":
                # Only analyze the target policy's PDF
                target = smart_q.get("target_policy", "A")
                if target == "B":
                    target_pdf, target_id, target_name = pdf_b, policy_b_id, policy_b_name
                    tailored_question = smart_q.get("question_for_b", question)
                else:
                    target_pdf, target_id, target_name = pdf_a, policy_a_id, policy_a_name
                    tailored_question = smart_q.get("question_for_a", question)

                if target_pdf:
                    logger.info(f"SINGLE_POLICY mode: Analyzing only {target_name}")
                    result = await self._analyze_single_policy_pdf(
                        question=question,
                        policy_id=target_id,
                        policy_name=target_name,
                        pdf_path=target_pdf,
                        tailored_question=tailored_question,
                    )
                    if result.get("success"):
                        return result
                    logger.warning("Single policy PDF analysis failed, falling back to BOTH mode")
                    mode = "BOTH"
                else:
                    logger.warning(f"PDF not available for {target_name}, falling back to BOTH mode")
                    mode = "BOTH"

            if mode == "BOTH":
                if pdf_a and pdf_b:
                    logger.info("BOTH mode: PDF parallel analysis + merge")
                    result = await self._compare_via_pdfs(
                        question=question,
                        policy_a_id=policy_a_id,
                        policy_a_name=policy_a_name,
                        pdf_a=pdf_a,
                        policy_b_id=policy_b_id,
                        policy_b_name=policy_b_name,
                        pdf_b=pdf_b,
                        chat_history=chat_history,
                        question_for_a=smart_q.get("question_for_a"),
                        question_for_b=smart_q.get("question_for_b"),
                    )
                    if result.get("success"):
                        return result
                    logger.warning("PDF comparison failed, falling back to Route 1 (DB)")
                else:
                    logger.info(
                        f"PDFs not available "
                        f"(pdf_a={'yes' if pdf_a else 'no'}, pdf_b={'yes' if pdf_b else 'no'}), "
                        f"falling back to Route 1"
                    )

            # --- Route 1: Database/JSON → single synthesis ---
            logger.info("Route 1: DB/JSON full-context synthesis")

            is_general = self._is_general_comparison(question)

            # Load full policy JSON and build rich context blocks (no truncation)
            policy_a_data = self.gemini_service.get_policy_document(policy_a_id)
            policy_b_data = self.gemini_service.get_policy_document(policy_b_id)

            # Build context blocks — pass empty retrieval context so we get full JSON
            empty_context = {"summaries": {}, "relevant_chunks": []}
            context_a = self.gemini_service.build_context_block(policy_a_data, empty_context) if policy_a_data else "Policy data not available"
            context_b = self.gemini_service.build_context_block(policy_b_data, empty_context) if policy_b_data else "Policy data not available"

            # Fetch DB facts for additional structured data
            policy_a_facts = self._get_policy_facts(policy_a_id)
            policy_b_facts = self._get_policy_facts(policy_b_id)

            # Generate comparison synthesis with full context (no truncation)
            synthesis = await self._generate_comparison_synthesis(
                question=question,
                policy_a_name=policy_a_name,
                policy_a_answer=context_a,
                policy_a_facts=policy_a_facts,
                policy_b_name=policy_b_name,
                policy_b_answer=context_b,
                policy_b_facts=policy_b_facts,
                is_general=is_general,
                raw_context=True,
            )

            return {
                "success": True,
                "intent": "COMPARISON",
                "comparison_type": "two_policy",
                "comparison_route": "db_json",
                "response": synthesis,
                "individual_answers": {
                    "policy_a": {
                        "name": policy_a_name,
                        "id": policy_a_id,
                        "answer": context_a[:500] + "..." if len(context_a) > 500 else context_a,
                    },
                    "policy_b": {
                        "name": policy_b_name,
                        "id": policy_b_id,
                        "answer": context_b[:500] + "..." if len(context_b) > 500 else context_b,
                    }
                }
            }

        except Exception as e:
            logger.error(f"Error in two-policy comparison: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
                "response": "Error comparing the two policies."
            }
    
    async def _compare_via_pdfs(
        self,
        question: str,
        policy_a_id: str,
        policy_a_name: str,
        pdf_a: str,
        policy_b_id: str,
        policy_b_name: str,
        pdf_b: str,
        chat_history: List[Dict[str, Any]],
        question_for_a: Optional[str] = None,
        question_for_b: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Route 2: Compare two policies via parallel PDF analysis + merge.

        1. Send each PDF to Gemini with a tailored question for individual analysis
        2. Collect both individual answers in parallel
        3. Merge both answers into a unified comparison via a third LLM call

        Args:
            question_for_a: Tailored question for policy A from smart question generator.
                           Falls back to raw question if not provided.
            question_for_b: Tailored question for policy B from smart question generator.
                           Falls back to raw question if not provided.
        """
        try:
            # Get provider names for the individual prompt
            policy_a_data = self.gemini_service.get_policy_document(policy_a_id)
            policy_b_data = self.gemini_service.get_policy_document(policy_b_id)
            provider_a = (policy_a_data or {}).get("provider_information", {}).get("provider_name", "Unknown")
            provider_b = (policy_b_data or {}).get("provider_information", {}).get("provider_name", "Unknown")

            # Use tailored questions from smart question generator, or fall back to raw question
            effective_question_a = question_for_a or question
            effective_question_b = question_for_b or question

            logger.info(f"[PDF_ANALYSIS] Question for A: {effective_question_a[:100]}...")
            logger.info(f"[PDF_ANALYSIS] Question for B: {effective_question_b[:100]}...")

            # Build modified question for individual PDF analysis
            individual_prompt_a = get_effective_prompt(
                "COMPARISON_PDF_INDIVIDUAL_PROMPT", COMPARISON_PDF_INDIVIDUAL_PROMPT
            ).format(
                policy_name=policy_a_name,
                provider_name=provider_a,
                question=effective_question_a,
            )
            individual_prompt_b = get_effective_prompt(
                "COMPARISON_PDF_INDIVIDUAL_PROMPT", COMPARISON_PDF_INDIVIDUAL_PROMPT
            ).format(
                policy_name=policy_b_name,
                provider_name=provider_b,
                question=effective_question_b,
            )

            logger.info(f"Route 2: Sending parallel PDF analysis for {policy_a_name} and {policy_b_name}")

            # Step 1 + 2: Parallel PDF analysis
            pdf_tasks = [
                self._call_gemini_with_pdf(pdf_a, individual_prompt_a),
                self._call_gemini_with_pdf(pdf_b, individual_prompt_b),
            ]
            pdf_results = await asyncio.gather(*pdf_tasks, return_exceptions=True)

            # Extract answers
            answer_a = None
            answer_b = None

            if isinstance(pdf_results[0], Exception):
                logger.error(f"PDF analysis failed for {policy_a_name}: {pdf_results[0]}")
                return {"success": False, "error": f"PDF analysis failed for {policy_a_name}"}
            answer_a = pdf_results[0]

            if isinstance(pdf_results[1], Exception):
                logger.error(f"PDF analysis failed for {policy_b_name}: {pdf_results[1]}")
                return {"success": False, "error": f"PDF analysis failed for {policy_b_name}"}
            answer_b = pdf_results[1]

            if not answer_a or not answer_b:
                return {"success": False, "error": "One or both PDF analyses returned empty results"}

            logger.info(
                f"Route 2: Individual analyses received "
                f"(A: {len(answer_a)} chars, B: {len(answer_b)} chars). Merging..."
            )

            # Step 3: Merge both analyses
            merge_prompt_template = get_effective_prompt(
                "COMPARISON_PDF_MERGE_PROMPT", COMPARISON_PDF_MERGE_PROMPT
            )
            merge_prompt = merge_prompt_template.format(
                question=question,
                policy_a_name=policy_a_name,
                answer_a=answer_a,
                policy_b_name=policy_b_name,
                answer_b=answer_b,
            )
            log_prompt_sent("COMPARISON_PDF_MERGE_PROMPT", self.model_name, merge_prompt, merge_prompt_template != COMPARISON_PDF_MERGE_PROMPT)

            response = self.client.models.generate_content(
                model=self.model_name,
                contents=merge_prompt,
                config=genai.types.GenerateContentConfig(
                    temperature=0.7,
                    max_output_tokens=2500,
                    safety_settings=[
                        genai.types.SafetySetting(category="HARM_CATEGORY_DANGEROUS_CONTENT", threshold="BLOCK_NONE"),
                        genai.types.SafetySetting(category="HARM_CATEGORY_HARASSMENT", threshold="BLOCK_NONE"),
                        genai.types.SafetySetting(category="HARM_CATEGORY_HATE_SPEECH", threshold="BLOCK_NONE"),
                        genai.types.SafetySetting(category="HARM_CATEGORY_SEXUALLY_EXPLICIT", threshold="BLOCK_NONE"),
                    ]
                )
            )

            synthesis = None
            if hasattr(response, 'text') and response.text:
                synthesis = response.text.strip()
            elif hasattr(response, 'candidates') and len(response.candidates) > 0:
                candidate = response.candidates[0]
                if hasattr(candidate, 'content') and candidate.content:
                    if hasattr(candidate.content, 'parts') and candidate.content.parts and len(candidate.content.parts) > 0:
                        part = candidate.content.parts[0]
                        if hasattr(part, 'text') and part.text:
                            synthesis = part.text.strip()

            if not synthesis:
                return {"success": False, "error": "Empty merge response from Gemini"}

            # Format the merged synthesis as HTML
            summary_html = self._markdown_to_html(synthesis)
            formatted_response = f"""
<div class="policy-comparison-container" style="font-family: system-ui, -apple-system, sans-serif;">
    <div class="comparison-synthesis" style="padding: 1.5rem; background-color: #f8fafc; border-radius: 0.75rem; line-height: 1.7;">
        {summary_html}
    </div>
</div>
"""

            logger.info("Route 2: PDF comparison completed successfully")

            return {
                "success": True,
                "intent": "COMPARISON",
                "comparison_type": "two_policy",
                "comparison_route": "pdf_analysis",
                "response": formatted_response,
                "individual_answers": {
                    "policy_a": {
                        "name": policy_a_name,
                        "id": policy_a_id,
                        "answer": answer_a,
                    },
                    "policy_b": {
                        "name": policy_b_name,
                        "id": policy_b_id,
                        "answer": answer_b,
                    }
                }
            }

        except Exception as e:
            logger.error(f"Error in PDF comparison: {str(e)}", exc_info=True)
            return {"success": False, "error": str(e)}

    async def _call_gemini_with_pdf(self, pdf_path: str, prompt: str) -> str:
        """Send a PDF + prompt to Gemini and return the response text."""
        from google.genai import types as _types

        with open(pdf_path, 'rb') as f:
            pdf_data = f.read()

        response = self.client.models.generate_content(
            model=self.model_name,
            contents=[
                _types.Part.from_bytes(data=pdf_data, mime_type='application/pdf'),
                prompt,
            ],
            config=genai.types.GenerateContentConfig(
                max_output_tokens=3000,
                temperature=0.7,
            )
        )

        if hasattr(response, 'text') and response.text:
            return response.text.strip()
        if hasattr(response, 'candidates') and len(response.candidates) > 0:
            candidate = response.candidates[0]
            if hasattr(candidate, 'content') and candidate.content:
                if hasattr(candidate.content, 'parts') and candidate.content.parts and len(candidate.content.parts) > 0:
                    part = candidate.content.parts[0]
                    if hasattr(part, 'text') and part.text:
                        return part.text.strip()

        raise ValueError(f"Empty response from Gemini for PDF: {pdf_path}")

    async def _compare_multiple_policies(
        self,
        question: str,
        policies: List[Dict[str, Any]],
        chat_history: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Compare 3+ policies"""
        
        try:
            logger.info(f"Comparing {len(policies)} policies")
            
            # Get individual answers for all policies in parallel
            tasks = []
            for policy in policies:
                # Use policy_id (string) instead of id (integer row ID)
                pid = policy.get('policy_id', policy.get('id', ''))
                task = self.gemini_service.ask_policy_question(
                    policy_id=pid,
                    question=question,
                    chat_history=chat_history
                )
                tasks.append(task)

            results = await asyncio.gather(*tasks, return_exceptions=True)

            # Collect answers
            individual_answers = []
            for i, (policy, result) in enumerate(zip(policies, results)):
                policy_name = policy.get('name', policy.get('plan_name', f'Policy {i+1}'))
                # Use policy_id (string) instead of id (integer row ID)
                policy_id = policy.get('policy_id', policy.get('id', ''))
                
                if isinstance(result, Exception):
                    answer = f"Error: Could not analyze {policy_name}"
                elif result.get("success"):
                    answer = result.get("response_text", result.get("response", ""))
                else:
                    answer = f"Error: {result.get('error', 'Unknown error')}"
                
                individual_answers.append({
                    "name": policy_name,
                    "id": policy_id,
                    "answer": answer
                })
            
            # Generate multi-policy comparison summary
            synthesis = await self._generate_multi_policy_synthesis(
                question=question,
                policy_answers=individual_answers
            )
            
            return {
                "success": True,
                "intent": "COMPARISON",
                "comparison_type": "multiple_policy",
                "response": synthesis,
                "individual_answers": individual_answers
            }
            
        except Exception as e:
            logger.error(f"Error in multi-policy comparison: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
                "response": "Error comparing multiple policies."
            }
    
    def _extract_text_summary(self, answer: str, max_chars: int = 500) -> str:
        """Extract text content from answer, removing HTML/CSS and keeping key information"""
        import re

        # Remove style blocks
        answer = re.sub(r'<style>.*?</style>', '', answer, flags=re.DOTALL)

        # Remove HTML tags but keep the text content
        answer = re.sub(r'<[^>]+>', ' ', answer)

        # Remove extra whitespace
        answer = re.sub(r'\s+', ' ', answer).strip()

        # Limit characters to save tokens
        if len(answer) > max_chars:
            answer = answer[:max_chars] + "..."

        return answer

    def _markdown_to_html(self, text: str) -> str:
        """Convert markdown formatting to HTML for proper rendering"""
        import re

        # Convert **bold** to <strong>
        text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)

        lines = text.split('\n')
        html_lines = []
        in_list = False
        in_table = False
        table_rows = []

        def _flush_table():
            """Convert collected table rows into an HTML table."""
            nonlocal table_rows, in_table
            if not table_rows:
                return
            tbl = '<table style="width: 100%; border-collapse: collapse; margin: 0.75rem 0; font-size: 0.9rem;">'
            for idx, row in enumerate(table_rows):
                cells = [c.strip() for c in row.strip('|').split('|')]
                if idx == 0:
                    tbl += '<thead><tr>'
                    for cell in cells:
                        tbl += f'<th style="border: 1px solid #d4d4d4; padding: 0.5rem 0.75rem; background: #f1f5f9; font-weight: 600; text-align: left;">{cell}</th>'
                    tbl += '</tr></thead><tbody>'
                else:
                    tbl += '<tr>'
                    for cell in cells:
                        tbl += f'<td style="border: 1px solid #d4d4d4; padding: 0.5rem 0.75rem;">{cell}</td>'
                    tbl += '</tr>'
            tbl += '</tbody></table>'
            html_lines.append(tbl)
            table_rows = []
            in_table = False

        for line in lines:
            line_stripped = line.strip()

            # Detect markdown table rows (start and end with |)
            is_table_row = line_stripped.startswith('|') and line_stripped.endswith('|')
            # Detect separator rows like |---|---|
            is_separator = is_table_row and re.match(r'^\|[\s\-:|]+\|$', line_stripped)

            if is_table_row:
                if is_separator:
                    # Skip separator rows, they just mark header boundary
                    in_table = True
                    continue
                if in_list:
                    html_lines.append('</ul>')
                    in_list = False
                in_table = True
                table_rows.append(line_stripped)
                continue

            # If we were in a table and hit a non-table line, flush the table
            if in_table:
                _flush_table()

            # Check if this is a bullet point line
            if line_stripped.startswith('* ') or line_stripped.startswith('- '):
                if not in_list:
                    html_lines.append('<ul style="margin: 0.5rem 0; padding-left: 1.5rem;">')
                    in_list = True
                content = line_stripped[2:].strip()
                html_lines.append(f'<li style="margin: 0.3rem 0;">{content}</li>')
            else:
                if in_list:
                    html_lines.append('</ul>')
                    in_list = False

                if line_stripped.startswith('<strong>') and line_stripped.endswith('</strong>'):
                    heading_text = line_stripped[8:-9]
                    html_lines.append(f'<h3 style="font-size: 1.1rem; font-weight: 600; margin: 1rem 0 0.5rem 0; color: #1f2937;">{heading_text}</h3>')
                elif line_stripped:
                    html_lines.append(f'<p style="margin: 0.5rem 0;">{line_stripped}</p>')

        # Flush any remaining open elements
        if in_table:
            _flush_table()
        if in_list:
            html_lines.append('</ul>')

        return '\n'.join(html_lines)
    
    def _extract_and_consolidate_styles(self, *html_contents: str) -> tuple:
        """
        Extract all <style> blocks and bare CSS from HTML contents and consolidate them.
        Returns tuple of (consolidated_styles, cleaned_html_contents)
        """
        import re
        
        all_styles = []
        cleaned_contents = []
        
        for html in html_contents:
            if not html:
                cleaned_contents.append("")
                continue
            
            cleaned_html = html
            
            # Pattern 1: Extract formal <style>...</style> blocks
            style_matches = re.findall(r'<style[^>]*>(.*?)</style>', cleaned_html, flags=re.DOTALL | re.IGNORECASE)
            all_styles.extend(style_matches)
            cleaned_html = re.sub(r'<style[^>]*>.*?</style>', '', cleaned_html, flags=re.DOTALL | re.IGNORECASE)
            
            # Pattern 2: Extract CSS from markdown code blocks (```css ... ```)
            md_css_matches = re.findall(r'```css\s*(.*?)```', cleaned_html, flags=re.DOTALL | re.IGNORECASE)
            if md_css_matches:
                logger.info(f"Found {len(md_css_matches)} CSS code blocks in markdown")
                all_styles.extend(md_css_matches)
                cleaned_html = re.sub(r'```css\s*.*?```', '', cleaned_html, flags=re.DOTALL | re.IGNORECASE)
            
            # Pattern 3: Extract all CSS-like patterns (class definitions with braces)
            # This catches bare CSS that appears anywhere in the text
            # Match patterns like: .classname { property: value; ... }
            bare_css_pattern = r'(\.[\w-]+\s*\{[^}]+\})'
            bare_css_matches = re.findall(bare_css_pattern, cleaned_html, flags=re.DOTALL)
            
            if bare_css_matches:
                logger.info(f"Found {len(bare_css_matches)} bare CSS rules")
                # Collect all bare CSS
                for css_rule in bare_css_matches:
                    all_styles.append(css_rule)
                
                # Remove all bare CSS from the content
                cleaned_html = re.sub(bare_css_pattern, '', cleaned_html, flags=re.DOTALL)
            
            # Clean up extra whitespace left behind
            cleaned_html = re.sub(r'\s+', ' ', cleaned_html).strip()
            cleaned_contents.append(cleaned_html)
        
        # Consolidate styles (remove duplicates while preserving order)
        seen_styles = set()
        unique_styles = []
        for style in all_styles:
            style_trimmed = style.strip()
            if style_trimmed and style_trimmed not in seen_styles:
                seen_styles.add(style_trimmed)
                unique_styles.append(style_trimmed)
        
        consolidated_style_block = ""
        if unique_styles:
            logger.info(f"Consolidating {len(unique_styles)} unique style rules")
            # Join styles with newlines for readability
            styles_joined = '\n'.join(unique_styles)
            consolidated_style_block = f"<style>\n{styles_joined}\n</style>"
        else:
            logger.warning("No style blocks or CSS rules found in any of the HTML contents")
        
        return consolidated_style_block, cleaned_contents

    def _ensure_flipcard_styles(self, styles: str) -> str:
        """Ensure flip-card CSS is present in the returned style block."""
        if not styles:
            return DEFAULT_FLIP_CARD_STYLES

        styles_stripped = styles.strip()
        if DEFAULT_FLIP_CARD_STYLES.strip() in styles_stripped:
            return styles_stripped

        return f"{styles_stripped}\n{DEFAULT_FLIP_CARD_STYLES}"

    def _build_flipcard_section_from_summary(self, synthesis: str) -> str:
        """Create a flip-card section from the comparison synthesis text."""
        points = self._extract_flipcard_points(synthesis)
        if not points:
            return ""

        cards_html = "\n".join(self._build_flipcard_card(point) for point in points)
        return f"""
    <div class="comparison-flipcards">
        <h3>🃏 Key Takeaways</h3>
        <div class="flip-grid">
            {cards_html}
        </div>
    </div>
"""

    def _build_flipcard_card(self, point: str) -> str:
        front, back = self._split_flipcard_content(point)
        front = self._truncate_text(front, limit=110)
        back = self._truncate_text(back if back else point, limit=220)

        front_html = self._format_flipcard_text(front)
        back_html = self._format_flipcard_text(back)

        return (
            '<div class="flip-card">'
            '<div class="flip-inner">'
            f'<div class="flip-front"><p>{front_html}</p></div>'
            f'<div class="flip-back"><p>{back_html}</p></div>'
            '</div>'
            '</div>'
        )

    def _extract_flipcard_points(self, synthesis: str) -> List[str]:
        """Extract bullet points or sentences to use as flip-card content."""
        if not synthesis:
            return []

        text = synthesis.strip()
        bullet_points = re.findall(r'^[\-\*\u2022]\s+(.*)', text, flags=re.MULTILINE)
        numbered_points = re.findall(r'^\d+\.\s+(.*)', text, flags=re.MULTILINE)

        candidates = bullet_points or numbered_points
        cleaned_points: List[str] = []

        for candidate in candidates:
            cleaned = re.sub(r'\*\*(.*?)\*\*', r'\1', candidate).strip()
            cleaned = re.sub(r'<[^>]+>', '', cleaned)
            if cleaned and cleaned not in cleaned_points:
                cleaned_points.append(cleaned)
            if len(cleaned_points) >= 6:
                break

        if not cleaned_points:
            sentences = re.split(r'(?<=[.!?])\s+', text)
            for sentence in sentences:
                cleaned = re.sub(r'\*\*(.*?)\*\*', r'\1', sentence).strip()
                cleaned = re.sub(r'<[^>]+>', '', cleaned)
                if cleaned:
                    cleaned_points.append(cleaned)
                if len(cleaned_points) >= 6:
                    break

        return cleaned_points[:6]

    def _split_flipcard_content(self, point: str) -> tuple:
        """Split a point into front/back contents for the flip card."""
        if ':' in point:
            front, back = point.split(':', 1)
        else:
            sentences = re.split(r'(?<=[.!?])\s+', point, maxsplit=1)
            if len(sentences) > 1:
                front, back = sentences[0], sentences[1]
            else:
                front = back = point

        front = front.strip()
        back = back.strip() if back else front

        if not back:
            back = front

        return front, back

    def _format_flipcard_text(self, text: str) -> str:
        """Sanitize and format text for flip-card display."""
        if not text:
            return ""

        # Remove any residual HTML tags
        cleaned = re.sub(r'<[^>]+>', '', text)
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()

        # Preserve bold syntax while escaping
        cleaned = re.sub(r'\*\*(.*?)\*\*', r'@@strong@@\1@@/strong@@', cleaned)
        escaped_text = escape(cleaned, quote=False)
        escaped_text = escaped_text.replace('@@strong@@', '<strong>').replace('@@/strong@@', '</strong>')

        return escaped_text

    def _truncate_text(self, text: str, limit: int = 120) -> str:
        """Truncate text to a safe length for flip-card display."""
        text = text.strip()
        if len(text) <= limit:
            return text

        truncated = text[:limit].rstrip()
        last_space = truncated.rfind(' ')
        if last_space > 40:  # Avoid extremely short truncations
            truncated = truncated[:last_space]

        return truncated.rstrip(' .,;:') + '…'

    async def _generate_comparison_synthesis(
        self,
        question: str,
        policy_a_name: str,
        policy_a_answer: str,
        policy_a_facts: Dict[str, Any],
        policy_b_name: str,
        policy_b_answer: str,
        policy_b_facts: Dict[str, Any],
        is_general: bool = False,
        raw_context: bool = False,
    ) -> str:
        """
        Generate comparison synthesis using Gemini.

        Args:
            raw_context: When True, policy_a_answer and policy_b_answer are
                already full context blocks (from build_context_block) and
                should NOT be truncated via _extract_text_summary().
        """

        try:
            # Format facts as readable text, including premium data
            def format_facts(facts: Dict[str, Any]) -> str:
                if not facts:
                    return "No additional data available"

                lines = []
                if facts.get('claim_settlement_ratio'):
                    lines.append(f"- Claim Settlement Ratio: {facts['claim_settlement_ratio']:.1f}%")
                if facts.get('network_hospitals_count'):
                    lines.append(f"- Network Hospitals: {facts['network_hospitals_count']:,}")
                if facts.get('base_premium'):
                    lines.append(f"- Base Premium: \u20b9{facts['base_premium']:,.0f}")
                if facts.get('has_maternity_cover'):
                    lines.append(f"- Maternity Coverage: {'Yes' if facts['has_maternity_cover'] else 'No'}")
                if facts.get('has_no_claim_bonus'):
                    lines.append(f"- No Claim Bonus: {'Available' if facts['has_no_claim_bonus'] else 'Not Available'}")
                if facts.get('has_restoration_benefit'):
                    lines.append(f"- Restoration Benefit: {'Available' if facts['has_restoration_benefit'] else 'Not Available'}")
                # Determine copay from both the indexed column and cost_sharing JSON
                copay_applicable = facts.get('copay_applicable')
                copay_pct = facts.get('copay_base_percentage')
                # Cross-reference cost_sharing JSON for accurate is_applicable flag
                cost_sharing_raw = facts.get('cost_sharing')
                if cost_sharing_raw:
                    try:
                        import json as _json
                        cs = _json.loads(cost_sharing_raw) if isinstance(cost_sharing_raw, str) else cost_sharing_raw
                        copay_json = cs.get('copay', {})
                        if copay_json.get('is_applicable'):
                            copay_applicable = True
                        if not copay_pct and copay_json.get('base_percentage'):
                            copay_pct = copay_json['base_percentage']
                    except (ValueError, TypeError):
                        pass
                if copay_applicable and copay_pct:
                    lines.append(f"- Co-payment: {copay_pct}%")
                elif copay_applicable:
                    lines.append(f"- Co-payment: Applicable")
                elif copay_applicable is not None:
                    lines.append(f"- Co-payment: No Co-payment")

                # Add premium data if available
                premiums = facts.get('premiums', [])
                if premiums:
                    lines.append("\nPremium Comparison:")
                    for premium in premiums[:3]:  # Limit to first 3 coverage options
                        coverage = premium.get('coverage_amount', 0)
                        monthly = premium.get('monthly_premium', 0)
                        annual = premium.get('annual_premium', 0)

                        coverage_str = f"{coverage}L" if coverage < 100 else f"{coverage}L (Super Top-up)"
                        if coverage == 9999:
                            coverage_str = "Unlimited"

                        lines.append(f"  - {coverage_str}: \u20b9{monthly}/month (\u20b9{annual}/year)")

                return "\n".join(lines) if lines else "No additional data available"

            policy_a_facts_text = format_facts(policy_a_facts)
            policy_b_facts_text = format_facts(policy_b_facts)

            # Build combined context for the prompt
            if raw_context:
                # Route 1: policy_a_answer is already a full context block — use directly
                policy_a_combined = f"Facts: {policy_a_facts_text}\nFull Policy Context:\n{policy_a_answer}"
                policy_b_combined = f"Facts: {policy_b_facts_text}\nFull Policy Context:\n{policy_b_answer}"
            else:
                # Legacy path: answers are HTML from ask_policy_question(), combine with facts
                policy_a_combined = f"Facts: {policy_a_facts_text}\nAnalysis: {policy_a_answer}"
                policy_b_combined = f"Facts: {policy_b_facts_text}\nAnalysis: {policy_b_answer}"

            # Select the appropriate prompt based on whether this is a general comparison
            if is_general:
                default_prompt = COMPARISON_GENERAL_SYNTHESIS_PROMPT
                prompt_name = "COMPARISON_GENERAL_SYNTHESIS_PROMPT"
            else:
                default_prompt = COMPARISON_SYNTHESIS_PROMPT
                prompt_name = "COMPARISON_SYNTHESIS_PROMPT"
            prompt_template = get_effective_prompt(prompt_name, default_prompt)
            is_custom = prompt_template != default_prompt
            logger.info(f"[PROMPT] {prompt_name} - Using {'CUSTOM' if is_custom else 'DEFAULT'} prompt (general={is_general})")
            logger.info(f"[PROMPT] Question: {question[:100]}...")
            logger.info(f"[PROMPT] Template preview: {prompt_template[:200]}...")
            prompt = prompt_template.format(
                question=question,
                policy_a_name=policy_a_name,
                policy_a_answer=policy_a_combined,
                policy_b_name=policy_b_name,
                policy_b_answer=policy_b_combined
            )
            log_prompt_sent(prompt_name, self.model_name, prompt, is_custom)

            logger.info("Generating comparison synthesis...")
            logger.debug(f"Prompt length: {len(prompt)} chars")

            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=genai.types.GenerateContentConfig(
                    temperature=0.7,
                    max_output_tokens=2000,  # Increased for longer synthesis
                    safety_settings=[
                        genai.types.SafetySetting(
                            category="HARM_CATEGORY_DANGEROUS_CONTENT",
                            threshold="BLOCK_NONE"
                        ),
                        genai.types.SafetySetting(
                            category="HARM_CATEGORY_HARASSMENT",
                            threshold="BLOCK_NONE"
                        ),
                        genai.types.SafetySetting(
                            category="HARM_CATEGORY_HATE_SPEECH",
                            threshold="BLOCK_NONE"
                        ),
                        genai.types.SafetySetting(
                            category="HARM_CATEGORY_SEXUALLY_EXPLICIT",
                            threshold="BLOCK_NONE"
                        ),
                    ]
                )
            )

            # Handle different response formats with robust error checking
            synthesis = None

            # Try to extract text from response
            if hasattr(response, 'text') and response.text:
                synthesis = response.text.strip()
            elif hasattr(response, 'candidates') and len(response.candidates) > 0:
                candidate = response.candidates[0]
                if hasattr(candidate, 'content') and candidate.content:
                    if hasattr(candidate.content, 'parts') and candidate.content.parts and len(candidate.content.parts) > 0:
                        part = candidate.content.parts[0]
                        if hasattr(part, 'text') and part.text:
                            synthesis = part.text.strip()

            # If we couldn't get synthesis, log details and raise error
            if not synthesis:
                logger.warning("Empty response from Gemini for comparison synthesis")
                if hasattr(response, 'candidates') and len(response.candidates) > 0:
                    candidate = response.candidates[0]
                    if hasattr(candidate, 'finish_reason'):
                        logger.warning(f"Finish reason: {candidate.finish_reason}")
                    if hasattr(candidate, 'safety_ratings'):
                        logger.warning(f"Safety ratings: {candidate.safety_ratings}")
                raise ValueError("Could not generate comparison synthesis")
            
            # Only extract/consolidate HTML styles when answers are HTML (not raw context)
            if not raw_context:
                consolidated_styles, cleaned_contents = self._extract_and_consolidate_styles(
                    policy_a_answer, policy_b_answer
                )
                logger.info(f"Policy A cleaned length: {len(cleaned_contents[0])}, Policy B cleaned length: {len(cleaned_contents[1])}")

            summary_html = self._markdown_to_html(synthesis)

            # Simple, clean comparison format without flip cards
            formatted_response = f"""
<div class="policy-comparison-container" style="font-family: system-ui, -apple-system, sans-serif;">
    <div class="comparison-synthesis" style="padding: 1.5rem; background-color: #f8fafc; border-radius: 0.75rem; line-height: 1.7;">
        {summary_html}
    </div>
</div>
"""

            return formatted_response

        except Exception as e:
            logger.error(f"Error generating synthesis: {str(e)}", exc_info=True)
            return f"""
<div class="policy-comparison-container" style="font-family: system-ui, -apple-system, sans-serif;">
    <div class="comparison-synthesis" style="padding: 1.5rem; background-color: #fff3cd; border-radius: 0.75rem; border-left: 4px solid #ffc107;">
        <p style="margin: 0; font-style: italic; color: #856404;">Note: Comparison synthesis unavailable at this time.</p>
    </div>
</div>
"""
    
    async def _generate_multi_policy_synthesis(
        self,
        question: str,
        policy_answers: List[Dict[str, str]]
    ) -> str:
        """Generate synthesis for 3+ policies"""
        
        try:
            # Build a prompt for multi-policy comparison
            answers_text = "\n\n".join([
                f"**{ans['name']}**:\n{ans['answer']}"
                for ans in policy_answers
            ])
            
            prompt = f"""
You are an insurance expert comparing multiple policies. Provide a concise comparison summary.

USER QUESTION: {question}

POLICY ANSWERS:
{answers_text}

Provide a comparison summary that:
1. Highlights key differences across all policies
2. Ranks policies if appropriate for the question
3. Provides clear recommendations
4. Uses tables for multi-feature comparisons
5. Keep it under 200 words

Use markdown formatting.

Comparison:"""
            
            logger.info(f"Generating multi-policy synthesis for {len(policy_answers)} policies...")
            logger.debug(f"Prompt length: {len(prompt)} chars")

            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=genai.types.GenerateContentConfig(
                    temperature=0.7,
                    max_output_tokens=2000,  # Increased for longer synthesis
                    safety_settings=[
                        genai.types.SafetySetting(
                            category="HARM_CATEGORY_DANGEROUS_CONTENT",
                            threshold="BLOCK_NONE"
                        ),
                        genai.types.SafetySetting(
                            category="HARM_CATEGORY_HARASSMENT",
                            threshold="BLOCK_NONE"
                        ),
                        genai.types.SafetySetting(
                            category="HARM_CATEGORY_HATE_SPEECH",
                            threshold="BLOCK_NONE"
                        ),
                        genai.types.SafetySetting(
                            category="HARM_CATEGORY_SEXUALLY_EXPLICIT",
                            threshold="BLOCK_NONE"
                        ),
                    ]
                )
            )

            # Handle different response formats with robust error checking
            synthesis = None

            # Try to extract text from response
            if hasattr(response, 'text') and response.text:
                synthesis = response.text.strip()
            elif hasattr(response, 'candidates') and len(response.candidates) > 0:
                candidate = response.candidates[0]
                if hasattr(candidate, 'content') and candidate.content:
                    if hasattr(candidate.content, 'parts') and candidate.content.parts and len(candidate.content.parts) > 0:
                        part = candidate.content.parts[0]
                        if hasattr(part, 'text') and part.text:
                            synthesis = part.text.strip()

            # If we couldn't get synthesis, log details and raise error
            if not synthesis:
                logger.warning("Empty response from Gemini for multi-policy synthesis")
                if hasattr(response, 'candidates') and len(response.candidates) > 0:
                    candidate = response.candidates[0]
                    if hasattr(candidate, 'finish_reason'):
                        logger.warning(f"Finish reason: {candidate.finish_reason}")
                    if hasattr(candidate, 'safety_ratings'):
                        logger.warning(f"Safety ratings: {candidate.safety_ratings}")
                raise ValueError("Could not generate multi-policy synthesis")
            
            # Extract and consolidate style blocks from all policy answers
            all_answers = [ans['answer'] for ans in policy_answers]
            consolidated_styles, _ = self._extract_and_consolidate_styles(*all_answers)

            summary_html = self._markdown_to_html(synthesis)

            # Simple, clean comparison format without flip cards
            formatted_response = f"""
<div class="policy-comparison-container" style="font-family: system-ui, -apple-system, sans-serif;">
    <div class="comparison-synthesis" style="padding: 1.5rem; background-color: #f8fafc; border-radius: 0.75rem; line-height: 1.7;">
        {summary_html}
    </div>
</div>
"""

            return formatted_response
            
        except Exception as e:
            logger.error(f"Error generating multi-policy synthesis: {str(e)}", exc_info=True)
            # Fallback: Show all individual answers
            all_answers = [ans['answer'] for ans in policy_answers]
            consolidated_styles, _ = self._extract_and_consolidate_styles(*all_answers)

            return f"""
<div class="policy-comparison-container" style="font-family: system-ui, -apple-system, sans-serif;">
    <div class="comparison-synthesis" style="padding: 1.5rem; background-color: #fff3cd; border-radius: 0.75rem; border-left: 4px solid #ffc107;">
        <p style="margin: 0; font-style: italic; color: #856404;">Note: Comparison synthesis unavailable at this time.</p>
    </div>
</div>
"""

