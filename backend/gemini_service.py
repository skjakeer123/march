"""
Gemini service for policy document analysis
"""
import os
import json
import re
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional

import numpy as np
from sentence_transformers import SentenceTransformer, CrossEncoder
import google.generativeai as genai   

from dotenv import load_dotenv

from database import PolicyDatabaseV2   
from cache import cache
from premium_data import format_premium_context
from prompts import (
    POLICY_QA_PROMPT,
    POLICY_SUMMARY_PROMPT,
    ERROR_POLICY_NOT_FOUND,
    ERROR_GEMINI_FAILURE,
    DEFAULT_FOLLOW_UPS,
    PDF_ANALYSIS_PROMPT,
    PDF_FALLBACK_NOTICE
)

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

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

DEFAULT_POLICY_FLIPCARD_STYLES = """<style>
.flip-section { margin-top: 1.5rem; }
.flip-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; }
.flip-card { display: inline-block; width: 100%; max-width: 240px; margin: 0 auto; perspective: 1200px; }
.flip-inner { position: relative; width: 100%; height: 180px; transition: transform 0.6s ease; transform-style: preserve-3d; }
.flip-card:hover .flip-inner { transform: rotateY(180deg); }
.flip-front, .flip-back { position: absolute; width: 100%; height: 100%; padding: 14px; border-radius: 14px; backface-visibility: hidden; border: 1px solid #d4d4d4; display: flex; align-items: center; justify-content: center; text-align: center; font-size: 0.95rem; line-height: 1.35; background: #ffffff; box-shadow: 0 6px 16px rgba(15, 23, 42, 0.08); }
.flip-front { font-weight: 600; background: #f1f5f9; color: #0f172a; }
.flip-back { transform: rotateY(180deg); background: #e0f2fe; color: #1f2937; }
</style>"""


class ModelRouter:
    """Routes queries to appropriate Gemini model based on complexity"""

    # Simple factual queries that can use the cheaper Flash model
    SIMPLE_PATTERNS = [
        "what is the premium",
        "premium amount",
        "coverage amount",
        "sum insured",
        "waiting period",
        "claim process",
        "claim settlement ratio",
        "csr",
        "hospital network",
        "how many hospitals",
        "room rent",
        "copayment",
        "co-payment",
        "restoration",
        "pre hospitalization",
        "post hospitalization",
        "maternity",
        "daycare"
    ]

    def select_model(self, question: str, relevance_scores: List[float] = None) -> str:
        """
        Select appropriate model based on question complexity.

        Args:
            question: User's question
            relevance_scores: Optional list of relevance scores from retrieval

        Returns:
            Model name to use
        """
        question_lower = question.lower()

        # Check if it's a simple lookup question
        is_simple = any(pattern in question_lower for pattern in self.SIMPLE_PATTERNS)

        # Calculate average relevance if provided
        high_relevance = False
        if relevance_scores and len(relevance_scores) > 0:
            avg_score = sum(relevance_scores) / len(relevance_scores)
            high_relevance = avg_score > 0.7  # High confidence retrieval

        # Use Flash for simple queries or high-confidence retrievals
        if is_simple or high_relevance:
            return "gemini-2.5-pro"  # Use Pro model as flash is not available

        # Use Pro for complex reasoning and comparisons
        return "gemini-2.5-pro"


class GeminiPolicyService:
    def __init__(self):
        self.api_key = os.getenv('GOOGLE_API_KEY')
        if not self.api_key:
            raise ValueError("GOOGLE_API_KEY must be set in the environment")

        # Initialize the new Google GenAI client
        self.client = genai.Client(api_key=self.api_key)

        # Initialize database (V2 schema)
        self.db = PolicyDatabaseV2()

        # Lazy load models (only when first needed to save memory at startup)
        self._embedding_model = None
        self._reranker = None

        # Initialize model router for cost optimization
        self.model_router = ModelRouter()

        # Path to extracted policy data (fallback)
        self.policy_data_dir = Path("results/health_file_api")

    @property
    def embedding_model(self):
        """Lazy load embedding model only when needed"""
        if self._embedding_model is None:
            self._embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
        return self._embedding_model

    @property
    def reranker(self):
        """Lazy load reranker model only when needed"""
        if self._reranker is None:
            self._reranker = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')
        return self._reranker
    
    def get_policy_document(self, policy_id: str) -> Optional[Dict[str, Any]]:
        """
        Load policy document data from V2 database.
        Returns a combined structure with full_policy_json AND extracted features.
        """
        policy_record = self.db.get_policy_by_id(policy_id)
        if policy_record:
            # Extract key policy features from V2 indexed columns
            policy_features = {
                "claim_settlement_ratio": f"{policy_record.get('claim_settlement_ratio')}%" if policy_record.get('claim_settlement_ratio') else None,
                "solvency_ratio": f"{policy_record.get('solvency_ratio')}%" if policy_record.get('solvency_ratio') else None,
                "network_hospitals_count": f"{policy_record.get('network_hospitals_count'):,}" if policy_record.get('network_hospitals_count') else None,
                "room_rent": self._format_room_rent(policy_record),
                "copayment": self._format_copay(policy_record),
                "waiting_periods": self._format_waiting_periods(policy_record),
                "maternity_cover": "Available" if policy_record.get('has_maternity_cover') else "Not Available",
                "opd_cover": "Available" if policy_record.get('has_opd_cover') else "Not Available",
                "restoration_benefit": "Available" if policy_record.get('has_restoration_benefit') else "Not Available",
                "no_claim_bonus": "Available" if policy_record.get('has_no_claim_bonus') else "Not Available",
                "daycare_procedures": "Covered" if policy_record.get('has_daycare_procedures') else "Not Covered",
                "domiciliary_treatment": "Covered" if policy_record.get('has_domiciliary') else "Not Covered",
                "air_ambulance": "Covered" if policy_record.get('has_air_ambulance') else "Not Covered",
                "mental_health_cover": "Covered" if policy_record.get('has_mental_health') else "Not Covered",
            }
            # Filter out None values
            policy_features = {k: v for k, v in policy_features.items() if v is not None}

            # Get full policy JSON for complete details
            full_json = policy_record.get("full_policy_json", {})

            # Return combined structure
            return {
                "_raw_json": full_json,
                "_policy_features": policy_features,
                "_v2_record": policy_record,  # Keep V2 record for reference
                **full_json  # Spread full_json for backward compatibility
            }

        # Fallback to enriched_policies_v2 directory
        enriched_dir = Path("enriched_policies_v2")
        if enriched_dir.exists():
            for json_file in enriched_dir.glob("*.json"):
                try:
                    with open(json_file, 'r', encoding='utf-8') as f:
                        policy_data = json.load(f)
                    if (policy_data.get("policy_identification", {}).get("policy_id") == policy_id or
                        policy_data.get("policy_identification", {}).get("plan_name", "").lower() in policy_id.lower()):
                        return {"_raw_json": policy_data, "_policy_features": {}, **policy_data}
                except (json.JSONDecodeError, KeyError):
                    continue
        return None

    def _format_room_rent(self, policy_record: Dict) -> str:
        """Format room rent information from V2 record."""
        rent_type = policy_record.get('room_rent_limit_type', '')
        rent_value = policy_record.get('room_rent_limit_value')
        rent_category = policy_record.get('room_rent_category')

        if rent_type in ['No Capping', 'No Limit']:
            return "No room rent capping"
        elif rent_type == 'Percentage of SI' and rent_value:
            return f"{rent_value}% of Sum Insured"
        elif rent_type == 'Specific Room Type' and rent_category:
            return f"Limited to {rent_category}"
        elif rent_category:
            return f"{rent_type}: {rent_category}"
        return rent_type or "Check policy document"

    def _format_copay(self, policy_record: Dict) -> str:
        """Format copay information from V2 record."""
        if not policy_record.get('copay_applicable'):
            return "No copayment required"
        base_pct = policy_record.get('copay_base_percentage')
        if base_pct:
            return f"{base_pct}% copayment applicable"
        return "Copayment applicable (check policy for details)"

    def _format_waiting_periods(self, policy_record: Dict) -> str:
        """Format waiting period information from V2 record."""
        parts = []
        initial = policy_record.get('initial_waiting_days')
        ped = policy_record.get('ped_waiting_months')
        specific = policy_record.get('specific_ailments_months')
        maternity = policy_record.get('maternity_waiting_months')

        if initial:
            parts.append(f"Initial: {initial} days")
        if ped:
            parts.append(f"PED: {ped} months")
        if specific:
            parts.append(f"Specific ailments: {specific} months")
        if maternity:
            parts.append(f"Maternity: {maternity} months")

        return "; ".join(parts) if parts else "Check policy document"
    
    def format_chat_history(self, chat_history: List[Dict[str, Any]]) -> str:
        """
        Format chat history for context (uses last 4 Q&A pairs = 8 messages)
        """
        if not chat_history:
            return ""
        
        # Get last 8 messages (4 Q&A pairs) for consistency with general_qa
        recent_history = chat_history[-8:] if len(chat_history) > 8 else chat_history
        
        if not recent_history:
            return ""
        
        formatted_history = "\n\n**PREVIOUS CONVERSATION (for context):**\n"
        for message in recent_history:
            # Support both old format (sender/text) and new format (role/content)
            role = message.get("role", message.get("sender", ""))
            content = message.get("content", message.get("text", ""))
            
            sender = "User" if role == "user" else "Assistant"
            formatted_history += f"{sender}: {content}\n"
        
        return formatted_history
    
    def retrieve_policy_context(self, policy_id: str, question: str, top_k: int = 4) -> Dict[str, Any]:
        """
        Fetch section summaries and the most relevant semantic chunks for the question.
        Uses two-stage retrieval: (1) initial embedding search, (2) cross-encoder reranking
        """
        # Temporarily disabled to avoid HuggingFace rate-limiting.
        return {
            "summaries": {},
            "relevant_chunks": []
        }
        
        summaries = self.db.get_section_summaries(policy_id)
        chunks = self.db.get_chunks_for_policy(policy_id)
        relevant_chunks: List[Dict[str, Any]] = []

        if chunks:
            # STAGE 1: Initial retrieval with embeddings (get top 10)
            question_embedding = self.embedding_model.encode([question])[0]
            question_embedding = question_embedding / (np.linalg.norm(question_embedding) + 1e-10)

            scored_chunks = []
            for chunk in chunks:
                embedding_blob = chunk.get("embedding")
                if not embedding_blob:
                    continue
                chunk_embedding = np.frombuffer(embedding_blob, dtype=np.float32)
                norm = np.linalg.norm(chunk_embedding)
                if norm == 0:
                    continue
                chunk_embedding = chunk_embedding / norm
                score = float(np.dot(question_embedding, chunk_embedding))
                scored_chunks.append((score, chunk))

            scored_chunks.sort(key=lambda x: x[0], reverse=True)

            # Get top 10 candidates for reranking (or fewer if not enough chunks)
            initial_top_k = min(10, len(scored_chunks))
            candidate_chunks = [chunk for _, chunk in scored_chunks[:initial_top_k]]

            # STAGE 2: Rerank with cross-encoder for better relevance
            if len(candidate_chunks) > top_k:
                # Create pairs of (question, chunk_text) for reranking
                pairs = [(question, chunk["chunk_text"]) for chunk in candidate_chunks]

                # Get reranking scores from cross-encoder
                rerank_scores = self.reranker.predict(pairs)

                # Sort by reranking scores and take top_k
                reranked = sorted(zip(rerank_scores, candidate_chunks), key=lambda x: x[0], reverse=True)
                final_chunks = [(score, chunk) for score, chunk in reranked[:top_k]]
            else:
                # If we have fewer candidates than top_k, use them all with original scores
                final_chunks = [(scored_chunks[i][0], candidate_chunks[i]) for i in range(len(candidate_chunks))]

            # Format final results
            for score, chunk in final_chunks:
                snippet = chunk["chunk_text"]
                if len(snippet) > 900:
                    snippet = snippet[:900] + "..."
                relevant_chunks.append({
                    "section_name": chunk.get("section_name"),
                    "chunk_text": snippet,
                    "score": float(score)
                })

        return {
            "summaries": summaries,
            "relevant_chunks": relevant_chunks
        }

    def build_context_block(self, policy_data: Dict[str, Any], context: Dict[str, Any]) -> str:
        sections = []
        summaries = context.get("summaries") or {}
        relevant_chunks = context.get("relevant_chunks") or []

        # Extract policy features if available (from V2 database)
        policy_features = policy_data.get("_policy_features", {})
        if policy_features:
            feature_lines = []
            feature_display_names = {
                # Provider metrics
                "claim_settlement_ratio": "Claim Settlement Ratio (CSR)",
                "solvency_ratio": "Solvency Ratio",
                "network_hospitals_count": "Network Hospitals",
                # Coverage features
                "room_rent": "Room Rent Limit",
                "copayment": "Copayment",
                "waiting_periods": "Waiting Periods",
                # Boolean features
                "maternity_cover": "Maternity Coverage",
                "opd_cover": "OPD Coverage",
                "restoration_benefit": "Restoration Benefit",
                "no_claim_bonus": "No Claim Bonus",
                "daycare_procedures": "Daycare Procedures",
                "domiciliary_treatment": "Domiciliary Treatment",
                "air_ambulance": "Air Ambulance",
                "mental_health_cover": "Mental Health Coverage",
            }
            for key, value in policy_features.items():
                display_name = feature_display_names.get(key, key.replace("_", " ").title())
                feature_lines.append(f"- {display_name}: {value}")
            sections.append("KEY POLICY METRICS:\n" + "\n".join(feature_lines))

        if summaries:
            summary_lines = []
            for section, data in summaries.items():
                title = section.replace("_", " ").title()
                summary_text = data.get("summary", "")
                summary_lines.append(f"- {title}: {summary_text}")
            sections.append("POLICY SECTION SUMMARIES:\n" + "\n".join(summary_lines))

        if relevant_chunks:
            chunk_lines = []
            for idx, chunk in enumerate(relevant_chunks, 1):
                section = (chunk.get("section_name") or "Unknown Section").replace("_", " ").title()
                chunk_lines.append(f"{idx}. [{section}] {chunk['chunk_text']}")
            sections.append("RELEVANT POLICY EXCERPTS:\n" + "\n\n".join(chunk_lines))

        # ALWAYS include full policy data for maximum accuracy (instead of just fallback)
        # This ensures Gemini has complete information even if RAG chunks miss something
        # Remove internal fields before sending to Gemini
        policy_data_clean = {k: v for k, v in policy_data.items() if not k.startswith("_")}
        sections.append("COMPLETE POLICY DETAILS:\n" + json.dumps(policy_data_clean, indent=2))

        return "\n\n".join(sections)
    
    def create_policy_prompt(
        self,
        policy_data: Dict[str, Any],
        question: str,
        chat_history: List[Dict[str, Any]],
        context_block: str
    ) -> str:
        """
        Create a comprehensive prompt for policy analysis using retrieved context
        """
        policy_name = policy_data.get("policy_identification", {}).get("plan_name", "Unknown Policy")
        provider_name = policy_data.get("provider_information", {}).get("provider_name", "Unknown Provider")

        history_context = self.format_chat_history(chat_history)

        # Use custom prompt if available, fallback to default
        prompt_template = get_effective_prompt("POLICY_QA_PROMPT", POLICY_QA_PROMPT)
        is_custom = prompt_template != POLICY_QA_PROMPT
        logger.info(f"[PROMPT] POLICY_QA_PROMPT - Using {'CUSTOM' if is_custom else 'DEFAULT'} prompt")
        logger.info(f"[PROMPT] Question: {question[:100]}...")
        logger.info(f"[PROMPT] Template preview: {prompt_template[:200]}...")
        formatted = prompt_template.format(
            policy_name=policy_name,
            provider_name=provider_name,
            context_block=context_block,
            question=question,
            history_context=history_context
        )
        log_prompt_sent("POLICY_QA_PROMPT", "gemini-2.5-pro", formatted, is_custom)
        return formatted
    
    async def ask_policy_question(
        self,
        policy_id: str,
        question: str,
        chat_history: List[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Ask a question about a specific policy using Gemini (with caching and smart model routing)
        """
        try:
            # Generate cache key for question + policy + recent context
            # Only include last 2 messages to avoid cache misses from full history
            recent_history = ""
            if chat_history and len(chat_history) > 0:
                recent_history = str(chat_history[-2:])

            cache_key = cache._make_key((
                "gemini_qa",
                policy_id,
                question.lower().strip(),
                recent_history
            ))

            # Check cache first
            cached_response = cache.get(cache_key)
            if cached_response:
                return cached_response

            # Load policy document
            policy_data = self.get_policy_document(policy_id)
            if not policy_data:
                return {
                    "success": False,
                    "error": f"Policy document not found for ID: {policy_id}",
                    "response": ERROR_POLICY_NOT_FOUND
                }

            retrieval_context = self.retrieve_policy_context(policy_id, question)
            context_block = self.build_context_block(policy_data, retrieval_context)

            # Extract relevance scores for model routing
            relevance_scores = [chunk.get('score', 0) for chunk in retrieval_context.get('relevant_chunks', [])]

            # Select appropriate model based on question complexity
            selected_model = self.model_router.select_model(question, relevance_scores)

            # Create prompt with retrieved policy context
            prompt = self.create_policy_prompt(policy_data, question, chat_history or [], context_block)

            # Call Gemini API with selected model and increased token limit
            # Higher token limit to support comprehensive feature overviews (400-500 words)
            response = self.client.models.generate_content(
                model=selected_model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    max_output_tokens=3000,  # Increased to support comprehensive overviews (400-500 words)
                    temperature=0.7
                )
            )

            # Robust response text extraction (handle different SDK response formats)
            response_text = None
            if hasattr(response, 'text') and response.text:
                response_text = response.text
            elif hasattr(response, 'candidates') and len(response.candidates) > 0:
                candidate = response.candidates[0]
                if hasattr(candidate, 'content') and candidate.content:
                    if hasattr(candidate.content, 'parts') and candidate.content.parts and len(candidate.content.parts) > 0:
                        part = candidate.content.parts[0]
                        if hasattr(part, 'text') and part.text:
                            response_text = part.text

            if not response_text:
                raise ValueError("Empty response from Gemini API")

            response_text = response_text.strip()

            # Extract follow-up questions from the model response
            follow_up_questions: List[str] = []
            follow_up_pattern = r"FOLLOW_UP_QUESTIONS:(.*)"
            match = re.search(follow_up_pattern, response_text)
            if match:
                questions_part = match.group(1).strip()
                # Remove the follow-up line from the main response
                response_text = re.sub(follow_up_pattern, "", response_text).strip()
                follow_up_questions = [
                    q.strip().lstrip("-•").strip()
                    for q in questions_part.split("|")
                    if q.strip()
                ][:2]

            if not follow_up_questions:
                follow_up_questions = DEFAULT_FOLLOW_UPS

            response_text = self._ensure_flipcard_styles(response_text)

            result = {
                "success": True,
                "response_text": response_text,
                "follow_up_questions": follow_up_questions,
                "policy_name": policy_data.get("policy_identification", {}).get("plan_name"),
                "provider_name": policy_data.get("provider_information", {}).get("provider_name"),
                "model_used": selected_model  # Add for transparency
            }

            # Cache successful responses for 1 hour
            cache.set(cache_key, result, ttl=3600)

            return result

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "response": ERROR_GEMINI_FAILURE
            }
    
    def _ensure_flipcard_styles(self, response_text: str) -> str:
        """Ensure default flip-card styling is present for policy answers."""
        if "flip-card" not in response_text:
            return response_text

        # If our signature is already present, return as-is
        if "max-width: 240px" in response_text and "flip-grid" in response_text:
            return response_text

        return f"{DEFAULT_POLICY_FLIPCARD_STYLES}\n{response_text}"

    async def get_policy_summary(self, policy_id: str) -> Dict[str, Any]:
        """
        Get a comprehensive summary of a policy
        """
        try:
            policy_data = self.get_policy_document(policy_id)
            if not policy_data:
                return {
                    "success": False,
                    "error": f"Policy document not found for ID: {policy_id}"
                }
            
            # Use template from prompts.py
            summary_prompt = POLICY_SUMMARY_PROMPT.format(
                policy_data=json.dumps(policy_data, indent=2)
            )
            
            response = self.client.models.generate_content(
                model='gemini-2.5-pro',
                contents=summary_prompt,
                config=types.GenerateContentConfig(
                    max_output_tokens=2048,
                    temperature=0.7
                )
            )

            # Robust response text extraction
            response_text = None
            if hasattr(response, 'text') and response.text:
                response_text = response.text
            elif hasattr(response, 'candidates') and len(response.candidates) > 0:
                candidate = response.candidates[0]
                if hasattr(candidate, 'content') and candidate.content:
                    if hasattr(candidate.content, 'parts') and candidate.content.parts and len(candidate.content.parts) > 0:
                        part = candidate.content.parts[0]
                        if hasattr(part, 'text') and part.text:
                            response_text = part.text

            if not response_text:
                raise ValueError("Empty response from Gemini API for policy summary")

            return {
                "success": True,
                "summary": response_text.strip(),
                "policy_name": policy_data.get("policy_identification", {}).get("plan_name"),
                "provider_name": policy_data.get("provider_information", {}).get("provider_name")
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

    def get_pdf_path_for_policy(self, policy_id: str) -> Optional[str]:
        """
        Find the PDF document path for a given policy.

        Args:
            policy_id: The policy ID to look up

        Returns:
            Absolute path to PDF file, or None if not found
        """
        try:
            from pdf_resolver import find_pdf_for_policy_id   
            return find_pdf_for_policy_id(policy_id)
        except ImportError:
            logger.warning("pdf_resolver module not available")
            return None
        except Exception as e:
            logger.error(f"Error finding PDF for policy {policy_id}: {e}")
            return None

    async def ask_policy_question_with_pdf(
        self,
        policy_id: str,
        question: str,
        pdf_path: str,
        chat_history: List[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Ask a question about a policy by uploading the PDF document to Gemini.
        This provides more accurate answers for complex questions about exclusions,
        sub-limits, and fine print.

        Args:
            policy_id: The policy ID
            question: User's question
            pdf_path: Absolute path to the PDF file
            chat_history: Optional chat history for context

        Returns:
            Dict with success, response_text, and metadata
        """
        try:
            # Validate PDF exists and is readable
            if not pdf_path or not os.path.exists(pdf_path):
                logger.warning(f"PDF not found at: {pdf_path}")
                return {
                    "success": False,
                    "error": "PDF file not found",
                    "fallback_reason": "pdf_not_found"
                }

            # Check file size (limit to 20MB for Gemini)
            file_size = os.path.getsize(pdf_path)
            max_size = 20 * 1024 * 1024  # 20MB
            if file_size > max_size:
                logger.warning(f"PDF too large: {file_size / 1024 / 1024:.1f}MB > 20MB")
                return {
                    "success": False,
                    "error": "PDF file too large",
                    "fallback_reason": "pdf_too_large"
                }

            # Get policy metadata for prompt
            policy_data = self.get_policy_document(policy_id)
            policy_name = "Unknown Policy"
            provider_name = "Unknown Provider"
            if policy_data:
                policy_name = policy_data.get("policy_identification", {}).get("plan_name", policy_name)
                provider_name = policy_data.get("provider_information", {}).get("provider_name", provider_name)

            # Format chat history for context
            history_context = self.format_chat_history(chat_history) if chat_history else ""

            # Build prompt using PDF_ANALYSIS_PROMPT template (with custom prompt support)
            prompt_template = get_effective_prompt("PDF_ANALYSIS_PROMPT", PDF_ANALYSIS_PROMPT)
            is_custom = prompt_template != PDF_ANALYSIS_PROMPT
            logger.info(f"[PROMPT] PDF_ANALYSIS_PROMPT - Using {'CUSTOM' if is_custom else 'DEFAULT'} prompt")
            prompt = prompt_template.format(
                policy_name=policy_name,
                provider_name=provider_name,
                question=question,
                history_context=history_context
            )
            log_prompt_sent("PDF_ANALYSIS_PROMPT", "gemini-2.5-pro", prompt, is_custom)

            # Append premium pricing data if available
            premium_context = format_premium_context(provider_name, policy_name)
            if premium_context:
                prompt += f"\n\n{premium_context}"
                logger.info(f"[PDF] Included premium pricing data for {policy_name}")

            logger.info(f"Uploading PDF ({file_size / 1024:.0f}KB) for question: {question[:50]}...")

            # Read PDF file
            with open(pdf_path, 'rb') as f:
                pdf_data = f.read()

            # Call Gemini with PDF document
            response = self.client.models.generate_content(
                model="gemini-2.5-pro",
                contents=[
                    types.Part.from_bytes(data=pdf_data, mime_type='application/pdf'),
                    prompt
                ],
                config=types.GenerateContentConfig(
                    max_output_tokens=3000,
                    temperature=0.7
                )
            )

            # Extract response text
            response_text = None
            if hasattr(response, 'text') and response.text:
                response_text = response.text
            elif hasattr(response, 'candidates') and len(response.candidates) > 0:
                candidate = response.candidates[0]
                if hasattr(candidate, 'content') and candidate.content:
                    if hasattr(candidate.content, 'parts') and candidate.content.parts and len(candidate.content.parts) > 0:
                        part = candidate.content.parts[0]
                        if hasattr(part, 'text') and part.text:
                            response_text = part.text

            if not response_text:
                logger.warning("Empty response from Gemini PDF analysis")
                return {
                    "success": False,
                    "error": "Empty response from Gemini",
                    "fallback_reason": "empty_response"
                }

            response_text = response_text.strip()
            logger.info(f"PDF analysis successful, response length: {len(response_text)}")

            return {
                "success": True,
                "response_text": response_text,
                "follow_up_questions": [],  # PDF analysis typically doesn't generate follow-ups
                "policy_name": policy_name,
                "provider_name": provider_name,
                "model_used": "gemini-2.5-pro",
                "analysis_method": "pdf_upload",
                "pdf_path": pdf_path
            }

        except Exception as e:
            logger.error(f"Error in PDF analysis: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
                "fallback_reason": "api_error"
            }

    async def ask_policy_question_smart(
        self,
        policy_id: str,
        question: str,
        chat_history: List[Dict[str, Any]] = None,
        force_pdf: bool = False,
        complexity: str = None,
        confidence: float = None
    ) -> Dict[str, Any]:
        """
        Smart policy question handler that chooses between PDF upload and JSON context
        based on question complexity.

        Args:
            policy_id: The policy ID
            question: User's question
            chat_history: Optional chat history for context
            force_pdf: Force PDF upload regardless of question complexity
            complexity: Pre-classified complexity from LLM router ("simple" or "complex")
            confidence: Confidence score from LLM router (0.0-1.0)

        Returns:
            Dict with success, response_text, and metadata including analysis_method
        """
        # Use pre-classified complexity if provided (from LLM-based router)
        # Otherwise default to "complex" to ensure thorough analysis
        if complexity is None:
            complexity = "complex"  # Default to complex for safety
            confidence = 0.5
            logger.info(f"No complexity provided, defaulting to: {complexity}")
        else:
            logger.info(f"Using pre-classified complexity: {complexity} (confidence: {confidence:.2f})")

        analysis_method = "json_context"
        result = None

        # Try PDF upload for complex questions or when forced
        if force_pdf or complexity == "complex":
            pdf_path = self.get_pdf_path_for_policy(policy_id)
            if pdf_path:
                logger.info(f"Attempting PDF analysis for complex question")
                result = await self.ask_policy_question_with_pdf(
                    policy_id, question, pdf_path, chat_history
                )
                if result.get("success"):
                    analysis_method = "pdf_upload"
                else:
                    # Log fallback reason and continue to JSON fallback
                    logger.info(f"PDF analysis failed: {result.get('fallback_reason')}, falling back to JSON")
                    result = None
            else:
                logger.info(f"No PDF found for policy {policy_id}, using JSON context")

        # Fall back to JSON context
        if result is None or not result.get("success"):
            result = await self.ask_policy_question(policy_id, question, chat_history)
            if analysis_method == "pdf_upload":
                # We tried PDF but it failed
                analysis_method = f"json_fallback:{result.get('fallback_reason', 'unknown')}"
                # Add notice about fallback
                if result.get("success") and result.get("response_text"):
                    result["response_text"] = PDF_FALLBACK_NOTICE + result["response_text"]
            else:
                analysis_method = "json_context"

        # Add metadata about the analysis method
        if result:
            result["analysis_method"] = analysis_method
            result["question_complexity"] = complexity
            result["complexity_confidence"] = confidence

        return result
