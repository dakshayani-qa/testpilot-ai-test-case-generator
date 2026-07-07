"""
test_connection.py
---------------------
Run this FIRST, before the full pipeline, to confirm Python can talk to Ollama.

Usage:
    python test_connection.py
"""

from llm_client import call_llm, DEFAULT_MODEL

if __name__ == "__main__":
    print(f"Testing connection to Ollama using model: {DEFAULT_MODEL}")
    try:
        response = call_llm("Reply with exactly one word: OK")
        print("Ollama responded:", response)
        print("\nConnection working. You can now run: python main.py --input sample_requirement.txt --output output/test_cases.xlsx")
    except RuntimeError as e:
        print("Connection FAILED:", e)
