# TestPilot AI

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B.svg)
![Ollama](https://img.shields.io/badge/LLM-Ollama%20(Local)-0F2A47.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

**TestPilot AI** is a locally-run, multi-agent pipeline that turns any software
requirement document (PDF, Word, Excel, CSV, or plain text) into a structured
set of QA test cases — positive, negative, and edge cases — with automatic
regression-suite tagging, all exported to a ready-to-use Excel sheet.

Built entirely on free, open-source tools: no cloud LLM API, no per-request
cost, and no data ever leaves your machine.

## Why this project

Manually writing test cases from a requirement document is repetitive and
time-consuming. TestPilot AI automates the first draft: it reads the document,
identifies every testable scenario, and generates categorized test cases in
minutes — leaving QA engineers to review and refine rather than start from a
blank sheet.

## Architecture

This project chains five focused AI/automation agents rather than using one
large prompt:

1. **Ingestion Agent** — parses the document and splits it into chunks
2. **Analyzer Agent** — extracts every distinct testable scenario
3. **Generator Agent** — produces positive / negative / edge test cases per scenario
4. **Validator Agent** — removes duplicates, drops malformed output, tags regression candidates
5. **Export Agent** — writes a formatted, color-coded Excel file

## Screenshots

*(Add 1-2 screenshots of the Streamlit UI here — see "Adding screenshots" note below)*

Local, free, open-source pipeline that reads a requirement document and generates
positive / negative / edge test cases, tags regression candidates, and exports
everything to Excel — available both as a command-line tool and a professional
web UI.

## Supported input formats
- PDF (`.pdf`)
- Word (`.docx`)
- Text (`.txt`)
- Excel (`.xlsx`, `.xls`)
- CSV (`.csv`)

## 1. Install Ollama (the free local LLM runner)

- Download from https://ollama.com
- Pull a model:
  ```
  ollama pull llama3.2
  ```
- Ollama runs a local server automatically at `http://localhost:11434`.
  If it's not running, start it with `ollama serve`.

## 2. Install Python dependencies

```
pip install -r requirements.txt
```

## 3. Option A — Run the web UI (recommended)

```
streamlit run app.py
```

This opens **TestPilot AI** in your browser at `http://localhost:8501`. From there:
1. Upload your requirement document (any supported format above)
2. Click **Generate Test Cases**
3. Review the color-coded results on screen
4. Click **Download Excel File** to save your test case sheet

### Letting other devices use it too

By default Streamlit only listens on your machine. To let other devices on the
**same Wi-Fi/network** access it, run:
```
streamlit run app.py --server.address 0.0.0.0 --server.port 8501
```
Then find your machine's local IP address:
- Windows: `ipconfig` (look for "IPv4 Address")
- Mac/Linux: `ifconfig` or `ip addr`

Other devices on the same network can then open `http://<your-IP>:8501` in
their browser. (For access from outside your network entirely, you'd need a
tunneling tool like `ngrok` or `cloudflared`, or to deploy this to a server —
those are optional extra steps, not required for LAN use.)

## 3. Option B — Run from the command line

```
python main.py --input sample_requirement.txt --output output/test_cases.xlsx
```

## How it works

1. **ingestion.py** — loads the document (PDF/Word/Excel/CSV/text) and splits it
   into chunks (and can index them in a local ChromaDB vector store for larger docs).
2. **analyzer.py** — asks the LLM to extract every distinct testable scenario
   from each chunk.
3. **generator.py** — for each scenario, asks the LLM to produce positive,
   negative, and edge test cases in structured JSON.
4. **validator.py** — removes near-duplicate cases, drops malformed rows, and
   flags high-risk areas (login, OTP, payments, transfers) for the regression suite.
5. **export.py** — writes the final list to a formatted `.xlsx` file.
6. **app.py** — the Streamlit web UI wrapping all of the above.

## Swapping models or providers

Everything AI-related lives in `llm_client.py`. To use a different local model,
just change `DEFAULT_MODEL` there (any model pulled via `ollama pull <name>`
works, e.g. `mistral`, `qwen2.5`, `phi3`). To use a different free runner
(LM Studio, vLLM, etc.), only this one file needs to change — every other
module stays the same.

## Customizing test case categories

Edit the prompt template in `generator.py` (`GENERATOR_PROMPT`) to add more
categories (e.g. security test cases, performance test cases) or change how
many cases are generated per category.

