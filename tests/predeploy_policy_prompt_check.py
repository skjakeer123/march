#!/usr/bin/env python3
"""Pre-deployment sanity checks for policy-specific responses.

Usage
-----
python tests/predeploy_policy_prompt_check.py \
    --backend http://localhost:8000 \
    --db policies.db \
    --question "What are the pitfalls of this policy?"

The script will:
1. Fetch a policy id from the local SQLite database.
2. Hit the backend /chat endpoint with the supplied question.
3. Validate that the response follows the enforced structure:
   - Summary ≤ 45 words.
   - Includes "### Quick Takeaways" section.
   - Contains 4-6 flip cards, each ≤ 50 words combined front/back.
   - Follow up questions line is present.

Exit code is non-zero if any structural issue is detected.
"""

from __future__ import annotations

import argparse
import html
import os
import re
import sqlite3
import sys
from typing import List, Tuple

import requests

DEFAULT_BACKEND_URL = "http://localhost:8000"
DEFAULT_DB_PATH = "policies.db"
DEFAULT_QUESTION = "What are the pitfalls of this policy?"

SUMMARY_WORD_LIMIT = 45
MIN_CARDS = 4
MAX_CARDS = 6
CARD_WORD_LIMIT = 50


def fetch_any_policy_id(db_path: str) -> Tuple[str, str]:
    """Return (policy_id, plan_name) from the first row of policies table."""
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"Database not found at {db_path}")

    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, plan_name FROM policies LIMIT 1")
        row = cursor.fetchone()

    if not row:
        raise RuntimeError("No policies found in policies.db")

    return row[0], row[1]


def request_policy_response(backend_url: str, question: str, policy_id: str) -> dict:
    endpoint = backend_url.rstrip("/") + "/api/chat"
    payload = {
        "question": question,
        "policy_ids": [policy_id],
        "chat_history": [],
    }

    response = requests.post(endpoint, json=payload, timeout=60)
    response.raise_for_status()
    return response.json()


def strip_html(text: str) -> str:
    """Remove HTML tags and collapse whitespace."""
    no_tags = re.sub(r"<[^>]+>", " ", text)
    return " ".join(no_tags.split())


def validate_summary(response_html: str) -> List[str]:
    errors: List[str] = []
    parts = re.split(r"###\s*Quick Takeaways", response_html, maxsplit=1, flags=re.IGNORECASE)
    if len(parts) != 2:
        errors.append("Missing '### Quick Takeaways' heading")
        return errors

    summary_html = parts[0]
    summary_text = strip_html(summary_html)
    summary_words = summary_text.split()

    if not summary_words:
        errors.append("Summary section appears empty")
    elif len(summary_words) > SUMMARY_WORD_LIMIT:
        errors.append(
            f"Summary too long: {len(summary_words)} words (limit {SUMMARY_WORD_LIMIT})"
        )

    return errors


def extract_flip_cards(response_html: str) -> List[Tuple[str, str]]:
    pattern = re.compile(
        r"<div\s+class=\"flip-card\"[^>]*>\s*"
        r"<div\s+class=\"flip-inner\"[^>]*>\s*"
        r"<div\s+class=\"flip-front\"[^>]*>(.*?)</div>\s*"
        r"<div\s+class=\"flip-back\"[^>]*>(.*?)</div>\s*"
        r"</div>\s*</div>",
        re.IGNORECASE | re.DOTALL,
    )
    cards = []
    for front_html, back_html in pattern.findall(response_html):
        front_text = strip_html(front_html)
        back_text = strip_html(back_html)
        cards.append((front_text, back_text))
    return cards


def validate_flip_cards(response_html: str) -> List[str]:
    errors: List[str] = []
    cards = extract_flip_cards(response_html)

    if not cards:
        errors.append("No flip cards detected")
        return errors

    if len(cards) < MIN_CARDS or len(cards) > MAX_CARDS:
        errors.append(
            f"Unexpected number of flip cards: {len(cards)} (expected between {MIN_CARDS} and {MAX_CARDS})"
        )

    for idx, (front, back) in enumerate(cards, start=1):
        combined_words = (front + " " + back).split()
        if len(combined_words) > CARD_WORD_LIMIT:
            errors.append(
                f"Flip card {idx} too verbose: {len(combined_words)} words (limit {CARD_WORD_LIMIT})"
            )
        if not front.strip():
            errors.append(f"Flip card {idx} missing front text")
        if not back.strip():
            errors.append(f"Flip card {idx} missing back text")

    return errors


def validate_follow_up_line(response_html: str) -> List[str]:
    errors: List[str] = []
    if "FOLLOW_UP_QUESTIONS:" not in response_html:
        errors.append("Missing FOLLOW_UP_QUESTIONS line")
    return errors


def run_checks(backend_url: str, db_path: str, question: str) -> int:
    policy_id, plan_name = fetch_any_policy_id(db_path)
    print(f"Using policy: {plan_name} ({policy_id})")

    payload = request_policy_response(backend_url, question, policy_id)
    response_html = payload.get("response", "")
    if not response_html:
        print("❌ No response text returned from backend")
        return 1

    errors: List[str] = []
    errors.extend(validate_summary(response_html))
    errors.extend(validate_flip_cards(response_html))
    errors.extend(validate_follow_up_line(response_html))

    if errors:
        print("❌ Validation failed:")
        for error in errors:
            print(f"  - {error}")
        return 1

    print("✅ Policy response passed sanity checks")
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate policy prompt output structure")
    parser.add_argument("--backend", default=DEFAULT_BACKEND_URL, help="Backend base URL")
    parser.add_argument("--db", default=DEFAULT_DB_PATH, help="Path to policies SQLite DB")
    parser.add_argument(
        "--question",
        default=DEFAULT_QUESTION,
        help="Policy-specific question to ask during validation",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    try:
        exit_code = run_checks(args.backend, args.db, args.question)
        sys.exit(exit_code)
    except Exception as exc:  # pylint: disable=broad-except
        print(f"❌ Unexpected error: {exc}")
        sys.exit(1)
