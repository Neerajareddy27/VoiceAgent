"""
Knowledge Base Service using ChromaDB (free, local vector DB).
Supports semantic search over business documents (menus, FAQs, policies).

Install: pip install chromadb sentence-transformers
"""

import os
from typing import Optional
from app.core.config import settings


def _get_chroma_client():
    try:
        import chromadb
        client = chromadb.PersistentClient(path=settings.CHROMA_PATH)
        return client
    except ImportError:
        raise RuntimeError(
            "ChromaDB not installed. Run: pip install chromadb sentence-transformers"
        )


def _get_collection(agent_id: str):
    """Get or create a ChromaDB collection for an agent."""
    client = _get_chroma_client()
    # Collection name must be alphanumeric + hyphens
    collection_name = f"agent_{agent_id.replace('-', '_')}"
    return client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"}
    )


async def add_knowledge(agent_id: str, doc_id: str, text: str, metadata: dict = None):
    """
    Add a document to the agent's knowledge base.
    Text is automatically chunked and embedded.
    """
    collection = _get_collection(agent_id)

    # Chunk text into ~500 char pieces with overlap
    chunks = _chunk_text(text, chunk_size=500, overlap=50)

    ids = [f"{doc_id}_{i}" for i in range(len(chunks))]
    metadatas = [{**(metadata or {}), "doc_id": doc_id, "chunk": i} for i in range(len(chunks))]

    collection.add(
        documents=chunks,
        ids=ids,
        metadatas=metadatas,
    )
    return len(chunks)


async def search_knowledge(agent_id: str, query: str, top_k: int = 3) -> str:
    """
    Search the agent's knowledge base for relevant context.
    Returns a formatted string of the most relevant chunks.
    """
    try:
        collection = _get_collection(agent_id)
        results = collection.query(
            query_texts=[query],
            n_results=min(top_k, collection.count()),
        )

        if not results["documents"] or not results["documents"][0]:
            return ""

        # Format context
        context_parts = []
        for doc, meta in zip(results["documents"][0], results["metadatas"][0]):
            context_parts.append(doc)

        return "\n\n".join(context_parts)

    except Exception as e:
        print(f"Knowledge search error: {e}")
        return ""


async def delete_agent_knowledge(agent_id: str):
    """Delete all knowledge for an agent."""
    try:
        client = _get_chroma_client()
        collection_name = f"agent_{agent_id.replace('-', '_')}"
        client.delete_collection(collection_name)
    except Exception as e:
        print(f"Delete knowledge error: {e}")


def _chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """Split text into overlapping chunks."""
    if len(text) <= chunk_size:
        return [text]

    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        # Try to break at sentence boundary
        if end < len(text):
            last_period = chunk.rfind(". ")
            if last_period > chunk_size // 2:
                chunk = chunk[: last_period + 1]
                end = start + last_period + 1
        chunks.append(chunk.strip())
        start = end - overlap
    return [c for c in chunks if c]
