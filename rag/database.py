"""
RAG (Retrieval Augmented Generation) Database.
Uses ChromaDB for vector storage and Ollama for embeddings.
This is the knowledge base that makes agents smart.
"""

import chromadb
from chromadb.utils import embedding_functions
from config import RAG_DB_PATH, RAG_COLLECTION, EMBEDDING_MODEL, OLLAMA_BASE_URL


def get_rag_client():
    """Get or create the ChromaDB client."""
    client = chromadb.PersistentClient(path=RAG_DB_PATH)
    return client


def get_collection():
    """Get or create the audit reports collection."""
    client = get_rag_client()

    # Use Ollama for local embeddings
    embedding_fn = embedding_functions.OllamaEmbeddingFunction(
        url=f"{OLLAMA_BASE_URL}/api/embeddings",
        model_name=EMBEDDING_MODEL,
    )

    collection = client.get_or_create_collection(
        name=RAG_COLLECTION,
        embedding_function=embedding_fn,
        metadata={"hnsw:space": "cosine"},
    )

    return collection


def ingest_report(report_text: str, metadata: dict) -> str:
    """
    Add an audit report to the RAG database.

    Args:
        report_text: The full text of the audit report
        metadata: Dict with keys like:
            - source: report URL or filename
            - protocol: protocol name
            - date: audit date
            - auditor: audit firm name
            - severity: highest severity finding

    Returns:
        The document ID
    """
    collection = get_rag_collection()

    # Generate a simple ID
    import hashlib
    doc_id = hashlib.md5(report_text[:500].encode()).hexdigest()

    collection.add(
        documents=[report_text],
        metadatas=[metadata],
        ids=[doc_id],
    )

    return doc_id


def ingest_report_chunked(report_text: str, metadata: dict, chunk_size: int = 2000) -> list:
    """
    Add an audit report in chunks for better retrieval.
    Long reports are split into smaller pieces.
    """
    collection = get_collection()
    import hashlib

    # Split into chunks
    chunks = []
    for i in range(0, len(report_text), chunk_size):
        chunk = report_text[i:i + chunk_size]
        chunk_meta = {**metadata, "chunk_index": i // chunk_size}
        chunk_id = hashlib.md5(chunk[:200].encode()).hexdigest()

        chunks.append((chunk, chunk_meta, chunk_id))

    # Add all chunks
    documents = [c[0] for c in chunks]
    metadatas = [c[1] for c in chunks]
    ids = [c[2] for c in chunks]

    collection.add(documents=documents, metadatas=metadatas, ids=ids)

    return ids


def search_rag(query: str, n_results: int = 10, filters: dict = None) -> dict:
    """
    Search the RAG database for relevant audit findings.

    Args:
        query: What to search for (e.g., "reentrancy vulnerability in staking contract")
        n_results: Number of results to return
        filters: Optional metadata filters (e.g., {"protocol": "Uniswap"})

    Returns:
        Dict with documents, metadatas, and distances
    """
    collection = get_collection()

    kwargs = {
        "query_texts": [query],
        "n_results": n_results,
    }
    if filters:
        kwargs["where"] = filters

    results = collection.query(**kwargs)
    return results


def get_rag_stats() -> dict:
    """Get statistics about the RAG database."""
    collection = get_collection()
    return {
        "total_documents": collection.count(),
        "collection_name": RAG_COLLECTION,
        "embedding_model": EMBEDDING_MODEL,
    }
