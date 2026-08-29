"""
src/document_loader.py

Loads .txt documents from the data/ directory and attaches metadata.

Each document is returned as a dict with:
    - text     : str  — full document text
    - source   : str  — filename (e.g., "air_quality.txt")
    - category : str  — human-readable category derived from filename
    - title    : str  — extracted from the first H1 heading in the document
"""

import os
from typing import List, Dict


# Maps filename stems to human-readable categories
CATEGORY_MAP = {
    "air_quality":         "Air Quality",
    "climate_change":      "Climate Change",
    "greenhouse_gases":    "Greenhouse Gases",
    "pollution":           "Particulate Matter & Pollution",
    "sustainability":      "Sustainability",
    "extreme_weather":     "Extreme Weather",
    "environmental_health":"Environmental Health",
}


def _infer_category(filename: str) -> str:
    """Derive a category label from the filename stem."""
    stem = os.path.splitext(filename)[0].lower()
    return CATEGORY_MAP.get(stem, stem.replace("_", " ").title())


def _extract_title(text: str, fallback: str) -> str:
    """
    Extract the document title from the first Markdown H1 heading.

    Parameters
    ----------
    text     : str — full document text
    fallback : str — used if no H1 heading is found

    Returns
    -------
    str
    """
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip()
    return fallback


def load_documents(data_dir: str) -> List[Dict]:
    """
    Load all .txt files from data_dir and return a list of document dicts.

    Parameters
    ----------
    data_dir : str — path to the directory containing .txt knowledge files

    Returns
    -------
    list of dict, each containing:
        - text     : str
        - source   : str
        - category : str
        - title    : str
    """
    documents = []

    if not os.path.isdir(data_dir):
        raise FileNotFoundError(
            f"Knowledge base directory not found: {data_dir}. "
            "Ensure the data/ directory exists and contains .txt files."
        )

    txt_files = sorted([f for f in os.listdir(data_dir) if f.endswith(".txt")])

    if not txt_files:
        raise FileNotFoundError(
            f"No .txt files found in {data_dir}. "
            "The knowledge base appears to be empty."
        )

    for filename in txt_files:
        filepath = os.path.join(data_dir, filename)
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                text = f.read().strip()

            if not text:
                continue  # skip empty files

            category = _infer_category(filename)
            title = _extract_title(text, fallback=filename.replace(".txt", "").replace("_", " ").title())

            documents.append({
                "text": text,
                "source": filename,
                "category": category,
                "title": title,
            })

        except OSError as exc:
            # Log and skip unreadable files rather than crashing
            print(f"Warning: Could not read {filepath}: {exc}")

    return documents
