"""
ingestion.py — Document Ingestion Agent
----------------------------------------
Reads a requirement document (.docx or .txt) and splits it into
manageable chunks. For long documents, chunks are stored in a local
ChromaDB vector collection so later agents can retrieve only the
relevant pieces instead of re-reading the whole file every time.
"""

import os
from typing import List

import chromadb

CHROMA_PATH = os.path.join(os.path.dirname(__file__), "output", "chroma_db")

SUPPORTED_EXTENSIONS = [".txt", ".docx", ".pdf", ".csv", ".xlsx", ".xls"]


def load_document(path: str) -> str:
    """Load and flatten text from any supported requirement document format."""
    ext = os.path.splitext(path)[1].lower()

    if ext == ".docx":
        from docx import Document
        doc = Document(path)
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip())

    elif ext == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(path)
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages)

    elif ext == ".csv":
        import pandas as pd
        df = pd.read_csv(path)
        return _dataframe_to_text(df)

    elif ext in (".xlsx", ".xls"):
        import pandas as pd
        sheets = pd.read_excel(path, sheet_name=None)  # dict of {sheet_name: DataFrame}
        parts = []
        for sheet_name, df in sheets.items():
            parts.append(f"Sheet: {sheet_name}")
            parts.append(_dataframe_to_text(df))
        return "\n".join(parts)

    elif ext == ".txt":
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()

    else:
        raise ValueError(
            f"Unsupported file type '{ext}'. Supported types: {', '.join(SUPPORTED_EXTENSIONS)}"
        )


def _dataframe_to_text(df) -> str:
    """Turn a spreadsheet/CSV table into plain sentences the analyzer can read."""
    df = df.fillna("")
    lines = []
    for _, row in df.iterrows():
        pieces = [f"{col}: {row[col]}" for col in df.columns if str(row[col]).strip()]
        if pieces:
            lines.append(" | ".join(pieces))
    return "\n".join(lines)


def chunk_text(text: str, chunk_size: int = 900, overlap: int = 150) -> List[str]:
    """Simple sliding-window chunker, splitting on paragraph boundaries first."""
    paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
    chunks, current = [], ""

    for para in paragraphs:
        if len(current) + len(para) < chunk_size:
            current += ("\n" if current else "") + para
        else:
            if current:
                chunks.append(current)
            # start new chunk, carrying a small overlap from the previous one
            carry_over = current[-overlap:] if current else ""
            current = (carry_over + "\n" + para).strip()

    if current:
        chunks.append(current)

    return chunks


def build_vector_store(chunks: List[str], collection_name: str = "requirements"):
    """Embed and store chunks in a local Chroma collection (persisted to disk)."""
    client = chromadb.PersistentClient(path=CHROMA_PATH)

    # Reset collection each run so re-runs don't accumulate stale data
    try:
        client.delete_collection(collection_name)
    except Exception:
        pass

    collection = client.create_collection(collection_name)
    ids = [f"chunk_{i}" for i in range(len(chunks))]
    collection.add(documents=chunks, ids=ids)
    return collection


def ingest(path: str) -> List[str]:
    """Full ingestion step: load -> chunk -> (optionally) index. Returns chunks."""
    text = load_document(path)
    chunks = chunk_text(text)
    print(f"[ingestion] Loaded document, split into {len(chunks)} chunk(s).")
    return chunks
