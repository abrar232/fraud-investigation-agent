"""
Embedding generation using sentence-transformers.
Converts text chunks into dense vectors for semantic search in OpenSearch.
"""

from sentence_transformers import SentenceTransformer
from config import settings

# Loaded once at module level — not reloaded per request
_model = None


def get_embedding_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model


def embed_text(text: str) -> list[float]:
    """Embed a single string into a vector."""
    model = get_embedding_model()
    return model.encode(text, normalize_embeddings=True).tolist()


def embed_batch(texts: list[str]) -> list[list[float]]:
    """Embed a batch of strings — more efficient than calling embed_text in a loop."""
    model = get_embedding_model()
    return model.encode(texts, normalize_embeddings=True).tolist()