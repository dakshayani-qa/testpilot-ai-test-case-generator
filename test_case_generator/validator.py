"""
validator.py — Validator & Regression Tagger Agent
-----------------------------------------------------
Cleans up generated test cases:
  1. Removes near-duplicate titles (simple text similarity, no LLM call needed
     — keeps this step fast and free of extra model cost).
  2. Assigns a sequential Test Case ID.
  3. Flags cases touching high-risk keywords (auth, payment, transfer, security,
     login, OTP) as regression-suite candidates.
"""

from difflib import SequenceMatcher
from typing import List, Dict

REGRESSION_KEYWORDS = [
    "login", "otp", "transfer", "payment", "authentication",
    "authorization", "password", "security", "balance", "transaction",
]

SIMILARITY_THRESHOLD = 0.85  # titles more similar than this are treated as duplicates


def _is_duplicate(title: str, seen_titles: List[str]) -> bool:
    for existing in seen_titles:
        if SequenceMatcher(None, title.lower(), existing.lower()).ratio() > SIMILARITY_THRESHOLD:
            return True
    return False


def _is_regression_candidate(case: Dict) -> bool:
    text = f"{case.get('module','')} {case.get('title','')}".lower()
    return any(keyword in text for keyword in REGRESSION_KEYWORDS)


REQUIRED_FIELDS = ["module", "type", "title", "precondition", "steps", "expected_result", "priority"]


def _is_well_formed(case: Dict) -> bool:
    """Reject cases where the model merged fields together or left one empty."""
    for field in REQUIRED_FIELDS:
        value = str(case.get(field, "")).strip()
        if not value:
            return False
    # If "steps" is missing/empty but got merged into precondition, precondition
    # ends up abnormally long (150+ chars) while steps is short/empty — catch that too.
    if len(str(case.get("steps", ""))) < 10:
        return False
    return True


def validate_and_tag(test_cases: List[Dict]) -> List[Dict]:
    cleaned = []
    seen_titles = []
    dropped_malformed = 0

    for case in test_cases:
        if not _is_well_formed(case):
            dropped_malformed += 1
            continue

        title = case.get("title", "").strip()
        if not title or _is_duplicate(title, seen_titles):
            continue
        seen_titles.append(title)

        case["regression"] = "Yes" if _is_regression_candidate(case) else "No"
        cleaned.append(case)

    for idx, case in enumerate(cleaned, start=1):
        case["id"] = f"TC-{idx:03d}"

    if dropped_malformed:
        print(f"[validator] Dropped {dropped_malformed} malformed case(s) (missing/merged fields).")
    print(f"[validator] {len(test_cases)} raw -> {len(cleaned)} after de-duplication.")
    return cleaned
