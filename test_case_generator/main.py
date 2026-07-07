"""
main.py — Pipeline Orchestrator
-----------------------------------
Runs all five agents in sequence:
  1. Ingestion Agent      -> ingestion.py
  2. Analyzer Agent       -> analyzer.py
  3. Generator Agent      -> generator.py
  4. Validator Agent      -> validator.py
  5. Export Agent         -> export.py

Usage:
    python main.py --input sample_requirement.txt --output output/test_cases.xlsx
"""

import argparse
import os

from ingestion import ingest
from analyzer import extract_scenarios
from generator import generate_test_cases
from validator import validate_and_tag
from export import export_to_excel


def run_pipeline(input_path: str, output_path: str):
    print("=" * 60)
    print("AI Test Case Generator — starting pipeline")
    print("=" * 60)

    chunks = ingest(input_path)
    scenarios = extract_scenarios(chunks)

    if not scenarios:
        print("No scenarios extracted. Check that Ollama is running and the "
              "requirement document has clear functional statements.")
        return

    raw_cases = generate_test_cases(scenarios)
    final_cases = validate_and_tag(raw_cases)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    export_to_excel(final_cases, output_path)

    print("=" * 60)
    print(f"Done. {len(final_cases)} test cases written to {output_path}")
    print("=" * 60)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate test cases from a requirement document.")
    parser.add_argument("--input", required=True, help="Path to requirement .docx or .txt file")
    parser.add_argument("--output", default="output/test_cases.xlsx", help="Path to output .xlsx file")
    args = parser.parse_args()

    run_pipeline(args.input, args.output)
