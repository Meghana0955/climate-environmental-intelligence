"""
build_index.py

Standalone script that builds the FAISS vector store from the knowledge
base in data/*.txt and saves it to vector_store/.

The Streamlit app (app.py) builds the index automatically on first run
if it does not already exist, but this script is useful for rebuilding
the index manually after editing the knowledge base, or for verifying
the pipeline outside of Streamlit.

Usage:
    python build_index.py
"""

from app.services.document_loader import load_documents
from app.services.text_splitter import split_documents
from app.services.vector_store import build_vector_store, save_vector_store

DATA_DIR = "data"


def main() -> None:
    print(f"Loading documents from {DATA_DIR}/ ...")
    documents = load_documents(DATA_DIR)
    print(f"  Loaded {len(documents)} documents.")

    print("Splitting documents into chunks...")
    chunks = split_documents(documents)
    print(f"  Created {len(chunks)} chunks.")

    print("Generating embeddings and building FAISS index "
          "(downloads the embedding model on first run)...")
    index, metadata = build_vector_store(chunks)

    print("Saving vector store to disk...")
    save_vector_store(index, metadata)

    print(f"Done. Indexed {index.ntotal} chunks into vector_store/")


if __name__ == "__main__":
    main()
