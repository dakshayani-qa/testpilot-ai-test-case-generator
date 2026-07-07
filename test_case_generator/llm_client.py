"""
llm_client.py
--------------
Thin wrapper around a locally running Ollama server.
Install Ollama from https://ollama.com, then run:
    ollama pull llama3.1
    ollama serve   (usually starts automatically after install)

This keeps every other module free of any AI-provider-specific code,
so you can later swap Ollama for LM Studio, vLLM, or any other free
local runner just by editing this one file.
"""

import json
import re
import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
DEFAULT_MODEL = "llama3.2"  # 3B version — more reliable JSON output than the 1b model


def call_llm(prompt: str, model: str = DEFAULT_MODEL, temperature: float = 0.3,
             max_tokens: int = 2048) -> str:
    """Send a prompt to the local Ollama model and return the raw text response."""
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": temperature,
            "num_predict": max_tokens,  # raise this if responses still get cut off
            "num_ctx": 4096,             # bigger context window for longer prompts
        },
    }
    try:
        resp = requests.post(OLLAMA_URL, json=payload, timeout=300)
        resp.raise_for_status()
        return resp.json().get("response", "").strip()
    except requests.exceptions.ConnectionError:
        raise RuntimeError(
            "Could not reach Ollama at http://localhost:11434. "
            "Make sure Ollama is installed and running: `ollama serve`"
        )


def extract_json(text: str):
    """
    LLMs often wrap JSON in prose or markdown fences.
    This pulls out the first valid JSON array/object it can find.
    """
    text = text.strip()
    text = re.sub(r"^```(json)?", "", text.strip(), flags=re.IGNORECASE)
    text = re.sub(r"```$", "", text.strip())

    # Try direct parse first
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Fall back to grabbing the outermost [...] or {...}
    for open_ch, close_ch in [("[", "]"), ("{", "}")]:
        start = text.find(open_ch)
        end = text.rfind(close_ch)
        if start != -1 and end != -1 and end > start:
            candidate = text[start:end + 1]
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                continue

    # Last resort: the response was likely truncated mid-array (ran out of tokens).
    # Try closing off the last complete object and the array, then re-parse.
    repaired = _attempt_repair(text)
    if repaired is not None:
        return repaired

    raise ValueError(f"Could not parse JSON from LLM response:\n{text[:500]}")


def _attempt_repair(text: str):
    """
    Best-effort recovery for a JSON array cut off mid-object, e.g.:
    [ {"a": 1}, {"a": 2}, {"a": 3, "b":  <-- cut off here
    Strategy: walk backwards to the last '},' that closes a complete object,
    truncate there, and close the array.
    """
    start = text.find("[")
    if start == -1:
        return None

    last_complete = text.rfind("},")
    if last_complete == -1 or last_complete < start:
        return None

    candidate = text[start:last_complete + 1] + "]"
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        return None
