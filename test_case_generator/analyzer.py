"""
analyzer.py — Requirement Analyzer Agent
------------------------------------------
Takes raw document chunks and asks the LLM to identify every distinct
testable scenario/functionality mentioned (e.g. "fund transfer",
"OTP verification", "login with invalid password").
"""

from typing import List, Dict
from llm_client import call_llm, extract_json

ANALYZER_PROMPT = """You are a senior QA analyst reviewing a banking software requirement document.

Read the requirement text below and extract every distinct TESTABLE functionality or business rule.
For each one, give a short module name and a one-sentence description that includes any numbers,
limits, or conditions mentioned (amounts, timeouts, formats, mandatory fields, etc).

Return ONLY a JSON array, no prose, no markdown fences, in this exact format:
[
  {{"module": "Fund Transfer", "description": "Allow registered customer to transfer funds between own accounts, min ₹1 max ₹5,00,000, OTP mandatory"}}
]

Requirement text:
\"\"\"
{chunk}
\"\"\"
"""


def extract_scenarios(chunks: List[str]) -> List[Dict]:
    """Run the analyzer agent over each chunk and merge results, removing duplicates."""
    all_scenarios = []
    seen_modules = set()

    for i, chunk in enumerate(chunks):
        prompt = ANALYZER_PROMPT.format(chunk=chunk)
        raw = call_llm(prompt)
        try:
            scenarios = extract_json(raw)
        except ValueError as e:
            print(f"[analyzer] Warning: chunk {i} could not be parsed, skipping. {e}")
            continue

        for s in scenarios:
            key = s.get("module", "").strip().lower()
            if key and key not in seen_modules:
                seen_modules.add(key)
                all_scenarios.append(s)

    print(f"[analyzer] Extracted {len(all_scenarios)} distinct scenario(s).")
    return all_scenarios
