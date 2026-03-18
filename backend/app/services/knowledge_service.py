"""
Knowledge Base Service — ChromaDB + TF-IDF fallback embeddings.

Embedding priority:
  1. sentence-transformers  (best quality, pip install sentence-transformers)
  2. Built-in ChromaDB ONNX (downloads ~50MB on first use)
  3. Pure-Python TF-IDF     (zero deps, zero downloads, 100% offline)
"""

import os
import math
import re
import warnings
from collections import Counter
from typing import List, Dict, Any, Optional

from app.core.config import settings


# ── TF-IDF Embedding (full ChromaDB 1.5.x protocol) ─────────────────────────

class _TFIDFEmbeddingFunction:
    """
    Pure-Python TF-IDF embedding — no downloads, no network, works anywhere.
    Implements the full ChromaDB 1.5.x EmbeddingFunction protocol.
    """

    DIM = 256

    def __init__(self):
        pass

    @staticmethod
    def name() -> str:
        return "tfidf-hash-v1"

    def get_config(self) -> Dict[str, Any]:
        return {"dim": self.DIM}

    @staticmethod
    def build_from_config(config: Dict[str, Any]) -> "_TFIDFEmbeddingFunction":
        return _TFIDFEmbeddingFunction()

    def __call__(self, input: List[str]) -> List[List[float]]:
        return [self._embed(text) for text in input]

    def embed_query(self, input: List[str]) -> List[List[float]]:
        return self.__call__(input)

    def _tokenize(self, text: str) -> List[str]:
        return re.findall(r"[a-z]{2,}", text.lower())

    def _embed(self, text: str) -> List[float]:
        tokens = self._tokenize(text)
        if not tokens:
            return [0.0] * self.DIM

        tf = Counter(tokens)
        total = sum(tf.values())
        vec = [0.0] * self.DIM

        for tok, count in tf.items():
            idx = abs(hash(tok)) % self.DIM
            vec[idx] += math.log1p(count / total)

        # L2 normalise
        norm = math.sqrt(sum(x * x for x in vec)) or 1.0
        return [x / norm for x in vec]


# ── Embedding function selector ───────────────────────────────────────────────

_embedding_fn = None


def _get_embedding_function():
    global _embedding_fn
    if _embedding_fn is not None:
        return _embedding_fn

    # Option 1: sentence-transformers
    try:
        from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
        ef = SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
        _embedding_fn = ef
        print("[knowledge] Using sentence-transformers embeddings")
        return _embedding_fn
    except Exception:
        pass

    # Option 2: ChromaDB built-in ONNX (needs network on first run to download model)
    try:
        from chromadb.utils.embedding_functions.onnx_mini_lm_l6_v2 import ONNXMiniLM_L6_V2
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            ef = ONNXMiniLM_L6_V2()
            ef(["warmup test"])
        _embedding_fn = ef
        print("[knowledge] Using ChromaDB built-in ONNX embeddings")
        return _embedding_fn
    except Exception:
        pass

    # Option 3: TF-IDF fallback (always works)
    _embedding_fn = _TFIDFEmbeddingFunction()
    print("[knowledge] Using TF-IDF hash embeddings (offline fallback)")
    return _embedding_fn


# ── ChromaDB helpers ──────────────────────────────────────────────────────────

def _get_client():
    try:
        import chromadb
        os.makedirs(settings.CHROMA_PATH, exist_ok=True)
        return chromadb.PersistentClient(path=settings.CHROMA_PATH)
    except ImportError:
        raise RuntimeError("Run: pip install chromadb")


def _get_collection(agent_id: str):
    """
    Get or create a ChromaDB collection for an agent.
    Handles stale/conflicting collections by deleting and recreating them.
    """
    from chromadb.errors import NotFoundError, InternalError
    client = _get_client()
    name = "agent_" + agent_id.replace("-", "_")
    ef = _get_embedding_function()

    # Try to get the existing collection without passing embedding_function
    # (passing ef causes a conflict if the persisted ef differs)
    try:
        col = client.get_collection(name=name)
        # Verify we can actually use it by checking count — catches silent conflicts
        _ = col.count()
        # Re-attach our embedding function for query/add operations
        col._embedding_function = ef
        return col
    except NotFoundError:
        # Does not exist yet — create fresh
        return client.create_collection(
            name=name,
            embedding_function=ef,
            metadata={"hnsw:space": "cosine"},
        )
    except Exception as e:
        err = str(e).lower()
        if "already exists" in err or "embedding function" in err or "conflict" in err:
            # Stale/incompatible collection — delete and recreate
            print(f"[knowledge] Stale collection detected ({e}). Recreating...")
            try:
                client.delete_collection(name)
            except Exception:
                pass
            return client.create_collection(
                name=name,
                embedding_function=ef,
                metadata={"hnsw:space": "cosine"},
            )
        raise


# ── Public API ────────────────────────────────────────────────────────────────

async def add_knowledge(
    agent_id: str,
    doc_id: str,
    text: str,
    metadata: Optional[Dict] = None,
) -> int:
    """Chunk text and store in ChromaDB. Returns number of chunks."""
    collection = _get_collection(agent_id)
    chunks = _chunk_text(text)
    if not chunks:
        return 0

    ids = [f"{doc_id}_{i}" for i in range(len(chunks))]
    metas = [{**(metadata or {}), "doc_id": doc_id, "chunk": i} for i in range(len(chunks))]

    # Delete existing chunks for this doc (for re-upload support)
    try:
        existing = collection.get(where={"doc_id": doc_id})
        if existing["ids"]:
            collection.delete(ids=existing["ids"])
    except Exception:
        pass

    collection.add(documents=chunks, ids=ids, metadatas=metas)
    return len(chunks)


async def search_knowledge(agent_id: str, query: str, top_k: int = 3) -> str:
    """Search knowledge base. Returns context string, empty string if none."""
    try:
        collection = _get_collection(agent_id)
        count = collection.count()
        if count == 0:
            return ""
        n = max(1, min(top_k, count))
        results = collection.query(
            query_texts=[query],
            n_results=n,
        )
        docs = results.get("documents", [[]])[0]
        return "\n\n".join(d for d in docs if d) if docs else ""

    except Exception as e:
        print(f"[knowledge] search error: {e}")
        return ""


async def delete_agent_knowledge(agent_id: str):
    """Delete all ChromaDB data for an agent."""
    try:
        client = _get_client()
        name = "agent_" + agent_id.replace("-", "_")
        client.delete_collection(name)
    except Exception as e:
        print(f"[knowledge] delete error: {e}")


# ── Text chunking ─────────────────────────────────────────────────────────────

def _chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    text = text.strip()
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]

    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunk = text[start:end]
        if end < len(text):
            for sep in (". ", ".\n", "\n\n", "\n", " "):
                pos = chunk.rfind(sep)
                if pos > chunk_size // 2:
                    chunk = chunk[: pos + len(sep)]
                    end = start + pos + len(sep)
                    break
        chunk = chunk.strip()
        if chunk:
            chunks.append(chunk)
        start = end - overlap
    return chunks