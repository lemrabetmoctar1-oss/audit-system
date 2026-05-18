"""
RAG Database Ingestion Script.
Loads audit reports into ChromaDB for the knowledge base.

Usage:
    python ingest.py <path_to_reports_directory>
    python ingest.py <single_report_file>

Supports: .md, .txt, .pdf (with pymupdf), .json
"""

import os
import sys
import json
from rag.database import ingest_report_chunked, get_rag_stats


def ingest_file(filepath: str):
    """Ingest a single file into the RAG database."""
    ext = os.path.splitext(filepath)[1].lower()

    if ext == ".pdf":
        try:
            import fitz  # pymupdf
            doc = fitz.open(filepath)
            text = ""
            for page in doc:
                text += page.get_text()
        except ImportError:
            print(f"  Skip {filepath}: pymupdf not installed (pip install pymupdf)")
            return
    elif ext in (".md", ".txt"):
        with open(filepath, "r", errors="replace") as f:
            text = f.read()
    elif ext == ".json":
        with open(filepath, "r") as f:
            data = json.load(f)
            text = json.dumps(data, indent=2)
    else:
        print(f"  Skip {filepath}: unsupported format {ext}")
        return

    # Extract metadata from filename
    filename = os.path.basename(filepath)
    metadata = {
        "source": filepath,
        "filename": filename,
        "format": ext,
    }

    # Ingest in chunks
    doc_ids = ingest_report_chunked(text, metadata)
    print(f"  Ingested {filename}: {len(doc_ids)} chunks")


def ingest_directory(dirpath: str):
    """Ingest all files in a directory."""
    count = 0
    for root, dirs, files in os.walk(dirpath):
        for filename in files:
            filepath = os.path.join(root, filename)
            try:
                ingest_file(filepath)
                count += 1
            except Exception as e:
                print(f"  Error ingesting {filepath}: {e}")

    return count


def main():
    if len(sys.argv) < 2:
        print("Usage: python ingest.py <path_to_reports_directory_or_file>")
        print("")
        print("Examples:")
        print("  python ingest.py ./audit_reports/")
        print("  python ingest.py ./report.md")
        print("")
        print("Current RAG stats:")
        try:
            stats = get_rag_stats()
            print(f"  Documents: {stats['total_documents']}")
        except Exception as e:
            print(f"  Error: {e}")
        sys.exit(1)

    target = sys.argv[1]

    if os.path.isfile(target):
        print(f"Ingesting single file: {target}")
        ingest_file(target)
    elif os.path.isdir(target):
        print(f"Ingesting directory: {target}")
        count = ingest_directory(target)
        print(f"\nIngested {count} files")
    else:
        print(f"Error: {target} is not a file or directory")
        sys.exit(1)

    # Print final stats
    print("\nRAG Database Stats:")
    stats = get_rag_stats()
    print(f"  Total documents: {stats['total_documents']}")
    print(f"  Collection: {stats['collection_name']}")
    print(f"  Embedding model: {stats['embedding_model']}")


if __name__ == "__main__":
    main()
