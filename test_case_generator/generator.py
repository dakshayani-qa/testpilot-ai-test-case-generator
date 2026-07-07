"""
generator.py — Test Case Generator Agent
-------------------------------------------
For each extracted scenario, prompts the LLM to produce structured
test cases covering positive, negative, and edge conditions.
"""

from typing import List, Dict
from llm_client import call_llm, extract_json

GENERATOR_PROMPT = """You are a QA test case generator for banking systems.

Scenario module: {module}
Scenario description: {description}

Generate test cases covering ALL of the following categories:
- 2 POSITIVE test cases (valid, expected flow)
- 2 NEGATIVE test cases (invalid input, unauthorized access, missing/wrong data)
- 2 EDGE test cases (boundary values, limits, concurrency, timeouts, zero/max values)

Keep each "steps" value to 3 short steps maximum, separated by ' | '.
Keep the JSON compact — no extra whitespace, no explanations outside the array.

IMPORTANT: "precondition" and "steps" are two SEPARATE fields. "precondition" is
ONE short sentence describing the starting state (max 15 words). "steps" is the
numbered actions the tester performs. Never combine them into one field.

Example of a correctly formatted case:
{{"module": "Login", "type": "Positive", "title": "Valid login",
  "precondition": "User is registered and on the login page",
  "steps": "1. Enter valid username | 2. Enter valid password | 3. Click login",
  "expected_result": "User is redirected to dashboard", "priority": "High"}}

Return ONLY a JSON array, no prose, no markdown fences. Each item must follow this exact schema:
[
  {{
    "module": "{module}",
    "type": "Positive",
    "title": "short descriptive title",
    "precondition": "state required before the test",
    "steps": "numbered steps as a single string, separated by ' | '",
    "expected_result": "what should happen",
    "priority": "High, Medium, or Low"
  }}
]
"""


def generate_test_cases(scenarios: List[Dict]) -> List[Dict]:
    """Run the generator agent over every scenario and flatten results into one list."""
    all_cases = []

    for s in scenarios:
        prompt = GENERATOR_PROMPT.format(
            module=s.get("module", "Unknown"),
            description=s.get("description", ""),
        )
        raw = call_llm(prompt, temperature=0.4)
        try:
            cases = extract_json(raw)
            all_cases.extend(cases)
        except ValueError as e:
            print(f"[generator] Warning: could not parse cases for '{s.get('module')}'. {e}")
            continue

    print(f"[generator] Generated {len(all_cases)} raw test case(s).")
    return all_cases
