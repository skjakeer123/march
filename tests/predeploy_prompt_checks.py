#!/usr/bin/env python3
"""Pre-deployment sanity checks for general, policy, and comparison prompts.

Usage
-----
python tests/predeploy_prompt_checks.py \
  --backend http://localhost:8000 \
  --db policies.db

This script will run three smoke tests:
1. General question response from the `/chat` endpoint.
2. Policy-specific response (single policy selected).
3. Policy comparison response (two policies selected).

Each test validates structural expectations so that the UI renders correctly:
- General: summary ≤45 words, flip-card section present, follow-up line present.
- Policy: same as general (the same template is used).
- Comparison: summary section skipped, but flip-card grid (if present) must obey word limits.

Exit code is non-zero if any check fails.
"""

from __future__ import annotations

import argparse
import os
import re
import sqlite3
import sys
from typing import Dict, List, Tuple

import requests

DEFAULT_BACKEND_URL = "http://localhost:8000"
DEFAULT_DB_PATH = "policies.db"

GENERAL_QUESTION = "What is copayment?"
POLICY_QUESTION = "What are the pitfalls of this policy?"
COMPARISON_QUESTION = "Compare room rent limits between these policies."

SUMMARY_WORD_LIMIT = 45
MIN_CARDS = 4
MAX_CARDS = 6
CARD_WORD_LIMIT = 50


# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def strip_html(text: str) -> str:
    """Remove HTML tags and collapse whitespace."""
    no_tags = re.sub(r"<[^>]+>", " ", text)
    return " ".join(no_tags.split())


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


def fetch_multiple_policy_ids(db_path: str, limit: int = 2) -> List[Tuple[str, str]]:
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"Database not found at {db_path}")

    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, plan_name FROM policies LIMIT ?", (limit,))
        rows = cursor.fetchall()

    if len(rows) < limit:
        raise RuntimeError(f"Need at least {limit} policies in the database for comparison test")

    return rows


def call_chat(backend_url: str, question: str, policy_ids: List[str]) -> Dict:
    endpoint = backend_url.rstrip("/") + "/api/chat"
    payload = {
        "question": question,
        "policy_ids": policy_ids,
        "chat_history": [],
    }
    response = requests.post(endpoint, json=payload, timeout=60)
    response.raise_for_status()
    return response.json()


def run_general_check(backend_url: str) -> List[str]:
    print("→ Checking general question prompt")
    payload = call_chat(backend_url, GENERAL_QUESTION, [])
    response_html = payload.get("response", "")
    errors: List[str] = []
    if not response_html:
        return ["No response text returned for general question"]

    errors.extend(validate_summary(response_html))
    errors.extend(validate_flip_cards(response_html))
    errors.extend(validate_follow_up_line(response_html))
    return errors


def run_policy_check(backend_url: str, db_path: str) -> List[str]:
    print("→ Checking policy-specific prompt")
    (policy_id, plan_name) = fetch_multiple_policy_ids(db_path, limit=1)[0]
    print(f"   Using policy: {plan_name} ({policy_id})")
    payload = call_chat(backend_url, POLICY_QUESTION, [policy_id])
    response_html = payload.get("response", "")
    errors: List[str] = []
    if not response_html:
        return ["No response text returned for policy question"]

    errors.extend(validate_summary(response_html))
    errors.extend(validate_flip_cards(response_html))
    errors.extend(validate_follow_up_line(response_html))
    return errors


def run_comparison_check(backend_url: str, db_path: str) -> List[str]:
    print("→ Checking comparison prompt")
    policies = fetch_multiple_policy_ids(db_path, limit=2)
    policy_ids = [p[0] for p in policies]
    names = ", ".join(p[1] for p in policies)
    print(f"   Comparing: {names}")

    payload = call_chat(backend_url, COMPARISON_QUESTION, policy_ids)
    response_html = payload.get("response", "")
    errors: List[str] = []
    if not response_html:
        return ["No response text returned for comparison question"]

    # Comparison synthesis may not include summary; focus on flip cards and follow-up data
    errors.extend(validate_flip_cards(response_html))

    # Optional: some comparison responses may omit follow-up line; treat absence as warning only.
    if "FOLLOW_UP_QUESTIONS:" not in response_html:
        errors.append("Warning: comparison response missing FOLLOW_UP_QUESTIONS line")

    return errors


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Pre-deploy prompt checks")
    parser.add_argument("--backend", default=DEFAULT_BACKEND_URL, help="Backend base URL")
    parser.add_argument("--db", default=DEFAULT_DB_PATH, help="Path to policies SQLite DB")
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    overall_errors: List[str] = []

    try:
        overall_errors.extend(run_general_check(args.backend))
    except Exception as exc:  # pylint: disable=broad-except
        overall_errors.append(f"General check error: {exc}")

    try:
        overall_errors.extend(run_policy_check(args.backend, args.db))
    except Exception as exc:  # pylint: disable=broad-except
        overall_errors.append(f"Policy check error: {exc}")

    try:
        overall_errors.extend(run_comparison_check(args.backend, args.db))
    except Exception as exc:  # pylint: disable=broad-except
        overall_errors.append(f"Comparison check error: {exc}")

    if overall_errors:
        print("❌ Pre-deploy checks failed:")
        for issue in overall_errors:
            print(f"  - {issue}")
        return 1

    print("✅ All prompt checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
