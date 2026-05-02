"""
Prompt Manager with database persistence and in-memory caching.

This module provides persistent storage for custom prompts with:
- SQLite database for persistence across restarts
- In-memory cache for fast reads
- Version history tracking
- Audit trail of changes
"""

import logging
from datetime import datetime
from typing import Dict, Optional, List, Any
from threading import Lock

from prompts import (
    POLICY_QA_PROMPT,
    SQL_GENERATION_PROMPT,
    COMPARISON_PDF_INDIVIDUAL_PROMPT,
    COMPARISON_PDF_MERGE_PROMPT,
    COMPARISON_SMART_QUESTION_PROMPT,
    SINGLE_POLICY_RESPONSE_PROMPT,
    GENERAL_QA_PROMPT,
    PDF_ANALYSIS_PROMPT,
    SPECIFIC_FACT_ROUTER_PROMPT,
    DATABASE_QUERY_INSIGHTS_PROMPT,
)
from langgraph.router import ROUTER_SYSTEM_PROMPT

logger = logging.getLogger(__name__)

# In-memory cache for fast reads
_custom_prompts_cache: Dict[str, str] = {}
_cache_lock = Lock()
_cache_initialized = False

# In-memory prompt log ring buffer (for live debugging)
_prompt_log: List[Dict[str, Any]] = []
_prompt_log_lock = Lock()
_PROMPT_LOG_MAX = 50

# Database instance (lazy loaded)
_db = None


def _get_db():
    """Get or create the database instance."""
    global _db
    if _db is None:
        from database import PolicyDatabase
        _db = PolicyDatabase()
    return _db


def _init_cache():
    """Load custom prompts from database into cache."""
    global _cache_initialized
    if _cache_initialized:
        return

    with _cache_lock:
        if _cache_initialized:
            return

        try:
            db = _get_db()
            prompts = db.get_all_custom_prompts()
            _custom_prompts_cache.update(prompts)
            _cache_initialized = True
            logger.info(f"Loaded {len(prompts)} custom prompts from database")
        except Exception as e:
            logger.error(f"Failed to load prompts from database: {e}")
            _cache_initialized = True  # Don't retry on every request


# Prompt metadata for UI display
PROMPT_METADATA = {
    "POLICY_QA_PROMPT": {
        "name": "Policy Q&A Prompt",
        "description": "Used when answering questions about a specific selected policy. Generates explanations with examples and pitfalls.",
        "variables": ["{policy_name}", "{provider_name}", "{context_block}", "{history_context}", "{question}"]
    },
    "SQL_GENERATION_PROMPT": {
        "name": "SQL Query Generator Prompt",
        "description": "Generates safe SQL queries from natural language questions to search the policy database for rankings, filters, and comparisons.",
        "variables": ["{question}", "{entities}"]
    },
    "ROUTER_SYSTEM_PROMPT": {
        "name": "Router System Prompt",
        "description": "Used for LangGraph intent classification. Routes questions to COMPARISON, SPECIFIC_FACT, or GENERAL_CONCEPT handlers.",
        "variables": ["{selected_policies}", "{num_policies}", "{available_policies}"]
    },
    "GENERAL_QA_PROMPT": {
        "name": "General Q&A Prompt",
        "description": "Used for general insurance questions when no policy is selected. Explains concepts and guides users.",
        "variables": ["{chat_history}", "{question}"]
    },
    "COMPARISON_PDF_INDIVIDUAL_PROMPT": {
        "name": "Comparison PDF Individual Prompt",
        "description": "Used to analyze a single policy PDF document for comparison. Extracts exact terms, numbers, exclusions, and fine print.",
        "variables": ["{policy_name}", "{provider_name}", "{question}"]
    },
    "COMPARISON_PDF_MERGE_PROMPT": {
        "name": "Comparison PDF Merge Prompt",
        "description": "Merges two individual PDF policy analyses into a unified comparison with differences, advantages, disadvantages, and suggestions.",
        "variables": ["{question}", "{policy_a_name}", "{answer_a}", "{policy_b_name}", "{answer_b}"]
    },
    "PDF_ANALYSIS_PROMPT": {
        "name": "PDF Analysis Prompt",
        "description": "Used for complex questions that require analyzing the full policy PDF document. Triggered for exclusions, sub-limits, and fine print questions.",
        "variables": ["{policy_name}", "{provider_name}", "{question}", "{history_context}"]
    },
    "SPECIFIC_FACT_ROUTER_PROMPT": {
        "name": "Specific Fact Router Prompt",
        "description": "Used by the LLM sub-router to classify specific fact questions as DATABASE_QUERY or POLICY_ANALYSIS, and determine complexity.",
        "variables": ["{selected_policies}", "{num_policies}", "{question}"]
    },
    "DATABASE_QUERY_INSIGHTS_PROMPT": {
        "name": "Database Query Insights Prompt",
        "description": "Used to generate contextual insights for database query results. Creates personalized summaries based on user's question.",
        "variables": ["{question}", "{num_results}", "{data_summary}"]
    },
    "COMPARISON_SMART_QUESTION_PROMPT": {
        "name": "Smart Question Generator Prompt",
        "description": "Analyzes user questions to determine SINGLE_POLICY vs BOTH mode and generates tailored, expanded questions for each policy's PDF analysis.",
        "variables": ["{policy_a_name}", "{policy_b_name}", "{chat_history}", "{question}"]
    },
    "SINGLE_POLICY_RESPONSE_PROMPT": {
        "name": "Single Policy Response Prompt",
        "description": "Formats a single policy's PDF analysis into a clear, user-facing response. Used when the Smart Question Generator detects a question about only one policy.",
        "variables": ["{question}", "{policy_name}", "{analysis}"]
    }
}

# Default prompts mapping
DEFAULT_PROMPTS = {
    "POLICY_QA_PROMPT": POLICY_QA_PROMPT,
    "SQL_GENERATION_PROMPT": SQL_GENERATION_PROMPT,
    "ROUTER_SYSTEM_PROMPT": ROUTER_SYSTEM_PROMPT,
    "GENERAL_QA_PROMPT": GENERAL_QA_PROMPT,
    "COMPARISON_PDF_INDIVIDUAL_PROMPT": COMPARISON_PDF_INDIVIDUAL_PROMPT,
    "COMPARISON_PDF_MERGE_PROMPT": COMPARISON_PDF_MERGE_PROMPT,
    "PDF_ANALYSIS_PROMPT": PDF_ANALYSIS_PROMPT,
    "SPECIFIC_FACT_ROUTER_PROMPT": SPECIFIC_FACT_ROUTER_PROMPT,
    "DATABASE_QUERY_INSIGHTS_PROMPT": DATABASE_QUERY_INSIGHTS_PROMPT,
    "COMPARISON_SMART_QUESTION_PROMPT": COMPARISON_SMART_QUESTION_PROMPT,
    "SINGLE_POLICY_RESPONSE_PROMPT": SINGLE_POLICY_RESPONSE_PROMPT,
}


def get_all_prompts() -> Dict[str, Dict]:
    """
    Get all prompts with their current values and metadata.

    Returns:
        Dict with prompt names as keys, containing:
        - current: Current prompt text (custom if set, else default)
        - default: Default prompt text
        - is_custom: Whether a custom prompt is set
        - metadata: Prompt metadata (name, description, variables)
    """
    _init_cache()

    with _cache_lock:
        result = {}
        for prompt_name, default_value in DEFAULT_PROMPTS.items():
            custom_value = _custom_prompts_cache.get(prompt_name)
            result[prompt_name] = {
                "current": custom_value if custom_value else default_value,
                "default": default_value,
                "is_custom": prompt_name in _custom_prompts_cache,
                "metadata": PROMPT_METADATA.get(prompt_name, {})
            }
        return result


def get_prompt(prompt_name: str) -> str:
    """
    Get the current value of a prompt (custom if set, else default).

    Args:
        prompt_name: Name of the prompt

    Returns:
        Current prompt text
    """
    _init_cache()

    with _cache_lock:
        if prompt_name in _custom_prompts_cache:
            return _custom_prompts_cache[prompt_name]

    return DEFAULT_PROMPTS.get(prompt_name, "")


def set_prompt(prompt_name: str, prompt_text: str, user_id: Optional[str] = None) -> bool:
    """
    Set a custom prompt value with database persistence.

    Args:
        prompt_name: Name of the prompt
        prompt_text: New prompt text
        user_id: Optional user ID for audit trail

    Returns:
        True if successful, False if prompt_name is invalid
    """
    if prompt_name not in DEFAULT_PROMPTS:
        logger.warning(f"Invalid prompt name: {prompt_name}")
        return False

    _init_cache()

    try:
        # Save to database
        db = _get_db()
        version = db.save_custom_prompt(prompt_name, prompt_text, user_id)

        # Update cache
        with _cache_lock:
            _custom_prompts_cache[prompt_name] = prompt_text

        logger.info(f"Custom prompt saved: {prompt_name} (version {version})")
        return True
    except Exception as e:
        logger.error(f"Failed to save prompt {prompt_name}: {e}")
        return False


def reset_prompt(prompt_name: str, user_id: Optional[str] = None) -> bool:
    """
    Reset a prompt to its default value with history tracking.

    Args:
        prompt_name: Name of the prompt
        user_id: Optional user ID for audit trail

    Returns:
        True if successful, False if prompt_name is invalid
    """
    if prompt_name not in DEFAULT_PROMPTS:
        logger.warning(f"Invalid prompt name: {prompt_name}")
        return False

    _init_cache()

    try:
        # Delete from database
        db = _get_db()
        db.delete_custom_prompt(prompt_name, user_id)

        # Remove from cache
        with _cache_lock:
            if prompt_name in _custom_prompts_cache:
                del _custom_prompts_cache[prompt_name]

        logger.info(f"Prompt reset to default: {prompt_name}")
        return True
    except Exception as e:
        logger.error(f"Failed to reset prompt {prompt_name}: {e}")
        return False


def reset_all_prompts(user_id: Optional[str] = None) -> None:
    """Reset all prompts to their default values."""
    _init_cache()

    try:
        db = _get_db()
        # Reset each custom prompt
        with _cache_lock:
            for prompt_name in list(_custom_prompts_cache.keys()):
                db.delete_custom_prompt(prompt_name, user_id)
            _custom_prompts_cache.clear()

        logger.info("All prompts reset to defaults")
    except Exception as e:
        logger.error(f"Failed to reset all prompts: {e}")


def is_custom(prompt_name: str) -> bool:
    """Check if a custom prompt is set for the given name."""
    _init_cache()

    with _cache_lock:
        return prompt_name in _custom_prompts_cache


def get_prompt_history(prompt_name: str, limit: int = 10) -> List[Dict[str, Any]]:
    """
    Get version history for a prompt.

    Args:
        prompt_name: Name of the prompt
        limit: Maximum number of versions to return

    Returns:
        List of version records with version, prompt_text, created_at, action
    """
    try:
        db = _get_db()
        return db.get_prompt_history(prompt_name, limit)
    except Exception as e:
        logger.error(f"Failed to get history for {prompt_name}: {e}")
        return []


def restore_prompt_version(prompt_name: str, version: int, user_id: Optional[str] = None) -> bool:
    """
    Restore a specific version of a prompt.

    Args:
        prompt_name: Name of the prompt
        version: Version number to restore
        user_id: Optional user ID for audit trail

    Returns:
        True if successful, False if version not found
    """
    if prompt_name not in DEFAULT_PROMPTS:
        logger.warning(f"Invalid prompt name: {prompt_name}")
        return False

    try:
        db = _get_db()
        success = db.restore_prompt_version(prompt_name, version, user_id)

        if success:
            # Refresh cache
            prompt_text = db.get_custom_prompt(prompt_name)
            if prompt_text:
                with _cache_lock:
                    _custom_prompts_cache[prompt_name] = prompt_text
            logger.info(f"Restored {prompt_name} to version {version}")

        return success
    except Exception as e:
        logger.error(f"Failed to restore prompt {prompt_name} version {version}: {e}")
        return False


def log_prompt_sent(prompt_name: str, model: str, prompt_text: str, is_custom: bool = False) -> None:
    """
    Log a formatted prompt that was sent to the LLM.

    Stores in an in-memory ring buffer (max 50 entries) for live debugging.
    Thread-safe. Does not persist across restarts.
    """
    entry = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "prompt_name": prompt_name,
        "model": model,
        "is_custom": is_custom,
        "prompt_text": prompt_text,
        "length": len(prompt_text),
    }
    with _prompt_log_lock:
        _prompt_log.append(entry)
        # Trim to max size
        if len(_prompt_log) > _PROMPT_LOG_MAX:
            del _prompt_log[: len(_prompt_log) - _PROMPT_LOG_MAX]
    logger.debug(f"[PROMPT-LOG] {prompt_name} ({model}) — {len(prompt_text)} chars, custom={is_custom}")


def get_prompt_logs(prompt_name: Optional[str] = None, limit: int = 20) -> List[Dict[str, Any]]:
    """
    Return recent prompt log entries (newest first).

    Args:
        prompt_name: Optional filter — only entries for this prompt
        limit: Max entries to return (capped at 50)
    """
    limit = min(limit, _PROMPT_LOG_MAX)
    with _prompt_log_lock:
        entries = list(_prompt_log)
    if prompt_name:
        entries = [e for e in entries if e["prompt_name"] == prompt_name]
    # Newest first
    entries.reverse()
    return entries[:limit]
