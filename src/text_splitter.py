"""
src/text_splitter.py

Splits documents into overlapping text chunks for embedding and retrieval.

Strategy: Fixed-size character-level chunking with overlap.
This is simple, predictable, and easy to explain in an interview.

Each chunk carries metadata from its parent document so the retriever
can trace answers back to their source.
"""

from typing import List, Dict


def split_document(
    document: Dict,
    chunk_size: int = 600,
    overlap: int = 100,
) -> List[Dict]:
    """
    Split a single document into overlapping text chunks.

    Parameters
    ----------
    document   : dict  — output from document_loader.load_documents()
    chunk_size : int   — maximum number of characters per chunk
    overlap    : int   — number of characters shared between adjacent chunks

    Returns
    -------
    list of dict, each containing:
        - text      : str  — chunk text
        - source    : str  — source filename
        - category  : str  — document category
        - title     : str  — document title
        - chunk_id  : str  — unique identifier (e.g., "air_quality.txt_3")
    """
    text = document["text"]
    source = document["source"]
    category = document["category"]
    title = document["title"]

    chunks = []
    start = 0
    chunk_index = 0
    text_length = len(text)

    while start < text_length:
        end = min(start + chunk_size, text_length)

        # Try to break at a sentence boundary (period, newline) for readability
        if end < text_length:
            # Look back up to 80 characters for a good break point
            break_search = text[max(end - 80, start):end]
            for delimiter in ["\n\n", "\n", ". ", "? ", "! "]:
                idx = break_search.rfind(delimiter)
                if idx != -1:
                    end = max(end - 80, start) + idx + len(delimiter)
                    break

        chunk_text = text[start:end].strip()
        if chunk_text:
            chunks.append({
                "text": chunk_text,
                "source": source,
                "category": category,
                "title": title,
                "chunk_id": f"{source}_{chunk_index}",
            })
            chunk_index += 1

        # Move forward by chunk_size minus overlap
        step = max(chunk_size - overlap, 1)
        start += step

    return chunks


def split_documents(
    documents: List[Dict],
    chunk_size: int = 600,
    overlap: int = 100,
) -> List[Dict]:
    """
    Split a list of documents into chunks.

    Parameters
    ----------
    documents  : list of dicts — output from document_loader.load_documents()
    chunk_size : int
    overlap    : int

    Returns
    -------
    list of all chunks from all documents
    """
    all_chunks = []
    for doc in documents:
        chunks = split_document(doc, chunk_size=chunk_size, overlap=overlap)
        all_chunks.extend(chunks)
    return all_chunks
