"""
SQL query generation service for database-answerable questions.

Uses a hybrid approach for formatting results:
- LLM generates contextual insights tailored to the question
- Template generates consistent structured policy list
"""
import os
import json
import logging
import sqlite3
import re
from typing import Dict, List, Any, Optional

import google.generativeai as genai   
from dotenv import load_dotenv

from cache import cache
from database import PolicyDatabaseV2
from prompts import DATABASE_QUERY_INSIGHTS_PROMPT

try:
    from prompt_manager import log_prompt_sent
except ImportError:
    def log_prompt_sent(*args, **kwargs):
        pass

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)


class SQLQueryGenerator:
    """Generates and executes safe SQL queries for policy database"""
    
    def __init__(self):
        self.api_key = os.getenv('GOOGLE_API_KEY')
        if not self.api_key:
            raise ValueError("GOOGLE_API_KEY must be set in the environment")
        
        # Initialize the Google GenAI client
        self.client = genai.Client(api_key=self.api_key)
        
        # Use Pro model for accurate SQL generation
        self.model_name = "gemini-2.5-pro"

        # Initialize database (V2 schema)
        self.db = PolicyDatabaseV2()
        
        # Whitelist of allowed SQL operations
        self.allowed_operations = {"SELECT"}
        self.dangerous_keywords = ["DROP", "DELETE", "INSERT", "UPDATE", "ALTER", "CREATE",
                                  "EXEC", "EXECUTE", "--", ";--", "/*", "*/", "xp_"]
    
    async def generate_and_execute_query(
        self,
        question: str,
        entities: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Generate SQL query from question and execute it.
        
        Args:
            question: User's question
            entities: Extracted entities from intent classification
        
        Returns:
            Dict with success, results, and formatted response
        """
        try:
            # Generate cache key
            cache_key = cache._make_key((
                "sql_query",
                question.lower().strip(),
                str(entities)
            ))
            
            # Check cache first
            cached_result = cache.get(cache_key)
            if cached_result:
                logger.info(f"SQL query cache hit for: {question[:50]}...")
                return cached_result
            
            # Generate SQL query using Gemini
            sql_result = await self._generate_sql_query(question, entities or {})
            
            if not sql_result["success"]:
                return sql_result
            
            sql_query = sql_result["sql_query"]
            
            # Validate the SQL query
            is_safe, validation_msg = self._validate_sql_query(sql_query)
            if not is_safe:
                logger.warning(f"Unsafe SQL query blocked: {validation_msg}")
                return {
                    "success": False,
                    "error": f"Generated query failed safety validation: {validation_msg}",
                    "response": "I couldn't generate a safe query for that question. Please rephrase it."
                }
            
            # Execute the query
            execution_result = self._execute_query(sql_query, sql_result.get("requires_json_parsing", []))
            
            if not execution_result["success"]:
                return execution_result
            
            # Format results as natural language
            formatted_response = await self._format_query_results(
                question=question,
                results=execution_result["results"],
                query_explanation=sql_result.get("explanation", "")
            )
            
            result = {
                "success": True,
                "intent": "DATABASE_QUERY",
                "response": formatted_response,
                "data": {
                    "sql_query": sql_query,
                    "row_count": len(execution_result["results"]),
                    "results": execution_result["results"][:10]  # Limit to first 10 for response
                }
            }
            
            # Cache for 5 minutes
            cache.set(cache_key, result, ttl=300)
            
            return result
            
        except Exception as e:
            logger.error(f"Error in SQL generation and execution: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
                "response": "I encountered an error while querying the database. Please try rephrasing your question."
            }
    
    async def _generate_sql_query(
        self,
        question: str,
        entities: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Use Gemini to generate SQL query for V2 schema"""

        try:
            # Get V2 schema description from database
            schema_description = self.db.get_schema_description()

            # Create prompt with V2 schema
            prompt = f"""You are a SQL query generator for an insurance policy database. Generate a safe, optimized SQL query.

DATABASE SCHEMA:
{schema_description}

USER QUESTION: {question}

EXTRACTED ENTITIES: {json.dumps(entities, indent=2)}

INTERPRETATION GUIDELINES:
- "better CSR", "good CSR", "high CSR" → claim_settlement_ratio > 90
- "best CSR" → ORDER BY claim_settlement_ratio DESC
- "with maternity" → has_maternity_cover = 1
- "with OPD" → has_opd_cover = 1
- "with restoration" → has_restoration_benefit = 1
- "no copay" → copay_applicable = 0
- "more hospitals", "large network" → ORDER BY network_hospitals_count DESC
- "affordable", "cheap" → ORDER BY premium_value ASC (if available)

REQUIREMENTS:
1. Generate a SELECT query only (READ-ONLY)
2. Use policies_v2 table
3. Use LIMIT for top N queries (default 10)
4. Return relevant columns only

Respond in JSON format:
{{
  "sql_query": "SELECT ... FROM policies_v2 ...",
  "explanation": "What this query does",
  "result_columns": ["column1", "column2"],
  "requires_json_parsing": ["json_column"] or []
}}

SQL Query:"""
            
            logger.info(f"Generating SQL query for: {question[:100]}...")
            log_prompt_sent("SQL_GENERATION_PROMPT", self.model_name, prompt, False)
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=genai.types.GenerateContentConfig(
                    temperature=0.1,  # Low temperature for precise SQL
                    max_output_tokens=2048
                )
            )

            # Handle different response formats with robust error checking
            response_text = None
            finish_reason = None
            block_reason = None

            # Try to extract text from response
            if hasattr(response, 'text') and response.text:
                response_text = response.text.strip()
            elif hasattr(response, 'candidates') and response.candidates and len(response.candidates) > 0:
                candidate = response.candidates[0]
                # Get finish reason
                if hasattr(candidate, 'finish_reason'):
                    finish_reason = candidate.finish_reason
                if hasattr(candidate, 'content') and candidate.content:
                    if hasattr(candidate.content, 'parts') and candidate.content.parts and len(candidate.content.parts) > 0:
                        part = candidate.content.parts[0]
                        if hasattr(part, 'text') and part.text:
                            response_text = part.text.strip()

            # Check for prompt feedback (safety blocks)
            if hasattr(response, 'prompt_feedback'):
                pf = response.prompt_feedback
                if hasattr(pf, 'block_reason') and pf.block_reason:
                    block_reason = pf.block_reason
                    logger.warning(f"Prompt blocked. Block reason: {block_reason}")
                if hasattr(pf, 'safety_ratings'):
                    logger.warning(f"Safety ratings: {pf.safety_ratings}")

            # Check if we got a valid response
            if not response_text:
                logger.warning(f"Empty or blocked SQL response from Gemini")
                logger.warning(f"Finish reason: {finish_reason}")
                logger.warning(f"Block reason: {block_reason}")
                logger.warning(f"Full response object: {response}")

                # If blocked by safety, return a more helpful error
                if block_reason or finish_reason in ['SAFETY', 'BLOCKED', 'RECITATION']:
                    return {
                        "success": False,
                        "error": "Query was blocked by content filter. Try rephrasing your question."
                    }
                raise ValueError("Gemini returned an empty response for SQL generation")
            
            # Extract JSON from markdown code blocks if present
            if "```json" in response_text:
                response_text = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                response_text = response_text.split("```")[1].split("```")[0].strip()
            
            result = json.loads(response_text)
            
            logger.info(f"Generated SQL: {result.get('sql_query', 'N/A')[:100]}...")
            
            return {
                "success": True,
                "sql_query": result.get("sql_query", ""),
                "explanation": result.get("explanation", ""),
                "result_columns": result.get("result_columns", []),
                "requires_json_parsing": result.get("requires_json_parsing", [])
            }
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON from Gemini SQL response: {e}")
            return {
                "success": False,
                "error": "Failed to generate valid SQL query"
            }
        except Exception as e:
            logger.error(f"Error generating SQL: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }
    
    def _validate_sql_query(self, sql_query: str) -> tuple[bool, str]:
        """Validate SQL query for safety"""
        
        sql_upper = sql_query.upper()
        
        # Check for dangerous keywords
        for keyword in self.dangerous_keywords:
            if keyword in sql_upper:
                return False, f"Dangerous keyword detected: {keyword}"
        
        # Must start with SELECT
        if not sql_upper.strip().startswith("SELECT"):
            return False, "Query must be a SELECT statement"
        
        # Check for multiple statements (semicolon not at end)
        semicolon_count = sql_query.count(";")
        if semicolon_count > 1:
            return False, "Multiple statements not allowed"
        
        # Check for SQL injection patterns
        injection_patterns = [
            r";\s*DROP",
            r";\s*DELETE",
            r";\s*INSERT",
            r";\s*UPDATE",
            r"UNION\s+SELECT",
            r"--",
            r"/\*.*\*/"
        ]
        
        for pattern in injection_patterns:
            if re.search(pattern, sql_upper):
                return False, f"Potential SQL injection pattern detected"
        
        return True, "Query passed validation"
    
    def _execute_query(
        self,
        sql_query: str,
        json_columns: List[str]
    ) -> Dict[str, Any]:
        """Execute the SQL query safely"""
        
        try:
            conn = sqlite3.connect(self.db.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Remove trailing semicolon if present
            sql_query = sql_query.rstrip(';')
            
            logger.info(f"Executing SQL: {sql_query}")
            cursor.execute(sql_query)
            rows = cursor.fetchall()
            conn.close()
            
            # Convert to list of dicts and parse JSON columns
            results = []
            for row in rows:
                row_dict = dict(row)
                
                # Parse JSON columns
                for col in json_columns:
                    if col in row_dict and row_dict[col]:
                        try:
                            row_dict[col] = json.loads(row_dict[col])
                        except (json.JSONDecodeError, TypeError):
                            pass  # Keep as string if parsing fails
                
                results.append(row_dict)
            
            logger.info(f"Query executed successfully, {len(results)} rows returned")
            
            return {
                "success": True,
                "results": results,
                "row_count": len(results)
            }
            
        except sqlite3.Error as e:
            logger.error(f"Database error executing query: {str(e)}")
            return {
                "success": False,
                "error": f"Database error: {str(e)}",
                "results": []
            }
        except Exception as e:
            logger.error(f"Error executing query: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
                "results": []
            }
    
    async def _format_query_results(
        self,
        question: str,
        results: List[Dict[str, Any]],
        query_explanation: str
    ) -> str:
        """
        Format SQL query results using hybrid approach:
        1. LLM generates contextual insights tailored to the question
        2. Template generates consistent structured policy list
        """

        if not results or len(results) == 0:
            return "I couldn't find any policies matching your criteria. Try adjusting your requirements."

        # Generate LLM insights (contextual to the question)
        insights = await self._generate_insights(question, results)

        # Generate structured policy list (template-based, consistent)
        policy_list = self._format_policy_list(results)

        # Combine: Insights first, then structured list
        return f"{insights}\n\n---\n\n{policy_list}"

    async def _generate_insights(
        self,
        question: str,
        results: List[Dict[str, Any]]
    ) -> str:
        """
        Use LLM to generate contextual insights based on the question and results.
        Falls back to simple summary if LLM fails.
        """
        try:
            # Prepare data summary for the LLM
            top_policies = ", ".join([
                f"{p.get('plan_name', 'Unknown')} ({p.get('provider_name', 'Unknown')})"
                for p in results[:3]
            ])

            # Build data summary with relevant fields
            data_points = []

            # Analyze results for patterns
            csr_values = [p.get('claim_settlement_ratio') for p in results if p.get('claim_settlement_ratio')]
            if csr_values:
                data_points.append(f"- CSR range: {min(csr_values):.1f}% to {max(csr_values):.1f}%")

            maternity_count = sum(1 for p in results if p.get('has_maternity_cover'))
            if maternity_count:
                data_points.append(f"- {maternity_count}/{len(results)} have maternity coverage")

            opd_count = sum(1 for p in results if p.get('has_opd_cover'))
            if opd_count:
                data_points.append(f"- {opd_count}/{len(results)} have OPD coverage")

            no_copay_count = sum(1 for p in results if not p.get('copay_applicable'))
            if no_copay_count:
                data_points.append(f"- {no_copay_count}/{len(results)} have no copayment")

            hospital_counts = [p.get('network_hospitals_count') for p in results if p.get('network_hospitals_count')]
            if hospital_counts:
                data_points.append(f"- Network hospitals: {min(hospital_counts):,} to {max(hospital_counts):,}")

            # Check for waiting periods
            ped_waiting = [p.get('pre_existing_waiting_years') for p in results if p.get('pre_existing_waiting_years')]
            if ped_waiting:
                data_points.append(f"- PED waiting period: {min(ped_waiting)} to {max(ped_waiting)} years")

            data_summary = "\n".join(data_points) if data_points else "Standard policy features available"

            # Format the prompt
            prompt = DATABASE_QUERY_INSIGHTS_PROMPT.format(
                question=question,
                total_count=len(results),
                top_policies=top_policies,
                data_summary=data_summary
            )
            log_prompt_sent("DATABASE_QUERY_INSIGHTS_PROMPT", "gemini-2.0-flash", prompt, False)

            logger.info(f"Generating insights for: {question[:50]}...")

            # Use Flash model for speed (insights don't need Pro)
            response = self.client.models.generate_content(
                model="gemini-2.0-flash",
                contents=prompt,
                config=genai.types.GenerateContentConfig(
                    temperature=0.7,  # Slightly creative for natural language
                    max_output_tokens=500
                )
            )

            if response.text:
                insights = response.text.strip()
                logger.info(f"Generated insights: {insights[:100]}...")
                return insights
            else:
                logger.warning("Empty response from insights generation")
                return self._fallback_insights(question, results)

        except Exception as e:
            logger.warning(f"Error generating insights: {e}, using fallback")
            return self._fallback_insights(question, results)

    def _fallback_insights(self, question: str, results: List[Dict[str, Any]]) -> str:
        """Simple fallback summary if LLM fails."""
        return f"I found **{len(results)} {'policy' if len(results) == 1 else 'policies'}** matching your query."

    def _format_policy_list(self, results: List[Dict[str, Any]]) -> str:
        """
        Template-based formatting for consistent policy list.
        This ensures reliable, structured output.
        """
        response_parts = []

        response_parts.append(f"**📋 Top {min(len(results), 5)} Results:**\n")

        # Show top 5 results
        for i, policy in enumerate(results[:5], 1):
            plan_name = policy.get('plan_name', 'Unknown Policy')
            provider = policy.get('provider_name', 'Unknown Provider')

            details = []

            # Add relevant details based on what columns are present
            if 'claim_settlement_ratio' in policy and policy['claim_settlement_ratio']:
                details.append(f"CSR: {policy['claim_settlement_ratio']:.1f}%")

            if 'network_hospitals_count' in policy and policy['network_hospitals_count']:
                details.append(f"{policy['network_hospitals_count']:,} hospitals")

            if policy.get('has_maternity_cover'):
                details.append("Maternity ✓")

            if policy.get('has_daycare_procedures'):
                details.append("Daycare ✓")

            if policy.get('has_opd_cover'):
                details.append("OPD ✓")

            if not policy.get('copay_applicable'):
                details.append("No copay")

            if 'room_rent_limit_type' in policy and policy['room_rent_limit_type']:
                room_rent = policy['room_rent_limit_type']
                if room_rent.lower() in ['no limit', 'unlimited', 'none']:
                    details.append("No room rent limit ✓")

            detail_str = " | ".join(details) if details else ""

            response_parts.append(f"{i}. **{plan_name}** by {provider}")
            if detail_str:
                response_parts.append(f"   {detail_str}")
            response_parts.append("")

        # If more results exist
        if len(results) > 5:
            response_parts.append(f"*...and {len(results) - 5} more policies*\n")

        # Add helpful tip
        response_parts.append("💡 *Select policies to compare them side-by-side or click for details.*")

        return "\n".join(response_parts)

