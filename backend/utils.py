"""
Utility functions shared across API modules.

This module contains helper functions used by both api.py and api_v2.py
to avoid circular imports.
"""

import re
import os
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime
from pathlib import Path
from threading import Lock

import markdown
from openpyxl import Workbook, load_workbook

logger = logging.getLogger(__name__)

# Interaction logging configuration
log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')
os.makedirs(log_dir, exist_ok=True)
INTERACTION_LOG_PATH = Path(os.getenv("CHAT_INTERACTIONS_PATH", os.path.join(log_dir, "user_interactions.xlsx")))
interaction_log_lock = Lock()


def strip_html_tags(text: Optional[str]) -> str:
    """Remove HTML tags from text."""
    if not text:
        return ""
    return re.sub(r"<[^>]+>", " ", text).strip()


def serialize_selected_policies(policies: List[Dict[str, Any]]) -> str:
    """Serialize policy list to readable string."""
    if not policies:
        return ""
    names = []
    for policy in policies:
        name = policy.get("plan_name") or policy.get("name") or policy.get("id")
        provider = policy.get("provider_name") or policy.get("company")
        if provider and name and provider not in name:
            names.append(f"{name} ({provider})")
        elif name:
            names.append(str(name))
    return "; ".join(names)


def log_chat_interaction(
    question: str,
    answer: str,
    intent: str,
    question_type: str,
    selected_policies: str,
    confidence: Optional[float]
) -> None:
    """Log chat interaction to Excel file for analytics."""
    try:
        with interaction_log_lock:
            INTERACTION_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
            if INTERACTION_LOG_PATH.exists():
                workbook = load_workbook(INTERACTION_LOG_PATH)
                worksheet = workbook.active
            else:
                workbook = Workbook()
                worksheet = workbook.active
                worksheet.title = "interactions"
                worksheet.append([
                    "timestamp",
                    "question",
                    "answer",
                    "intent",
                    "question_type",
                    "selected_policies",
                    "model_confidence",
                ])

            worksheet.append([
                datetime.utcnow().isoformat(),
                question,
                answer,
                intent,
                question_type,
                selected_policies,
                confidence if confidence is not None else "",
            ])

            workbook.save(INTERACTION_LOG_PATH)
    except Exception as exc:
        logger.error(f"Failed to log chat interaction: {exc}")


def format_gemini_response(text: str) -> str:
    """
    Convert Gemini's Markdown response to HTML while preserving ACTION tags.
    Wraps content in a styled container for consistent visual appearance.
    """
    # Step 1: Extract and preserve ACTION tags before markdown conversion
    action_placeholders = {}
    action_counter = 0

    def replace_action(match):
        nonlocal action_counter
        # Use Unicode zero-width characters as markers (invisible to markdown)
        placeholder = f"\u200B\u200C\u200D{action_counter}\u200B\u200C\u200D"
        action_placeholders[placeholder] = match.group(0)
        action_counter += 1
        return placeholder

    # Replace ACTION tags with placeholders
    action_pattern = r'\[ACTION:(BROWSE_POLICIES|POLICY_FEATURES)\](.*?)\[/ACTION\]'
    text_with_placeholders = re.sub(action_pattern, replace_action, text)

    # Step 2: Convert markdown to HTML
    html_content = markdown.markdown(
        text_with_placeholders,
        extensions=['fenced_code', 'tables', 'nl2br']
    )

    # Step 2.5: Remove empty hyperlinks (href="" or href='') - keep text content
    # This fixes Gemini responses that contain [text]() markdown syntax
    html_content = re.sub(r'<a\s+href=["\']["\']>([^<]*)</a>', r'\1', html_content)

    # Step 3: Restore ACTION tags
    for placeholder, original_tag in action_placeholders.items():
        html_content = html_content.replace(placeholder, original_tag)

    # Step 4: Wrap in styled container (matching comparison response styling)
    formatted_response = f"""<div class="response-container" style="font-family: system-ui, -apple-system, sans-serif;">
    <div class="response-content" style="padding: 1.5rem; background-color: #f8fafc; border-radius: 0.75rem; line-height: 1.7;">
        {html_content}
    </div>
</div>"""

    return formatted_response
