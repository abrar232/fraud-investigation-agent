"""
Unit tests for RAG pipeline — embeddings and retrieval.
"""

import math
import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rag.embeddings import embed_text, embed_batch
from rag.retriever import retrieve_policy_chunks, format_policy_context


# ── Fixtures ────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def fraud_chunks():
    return retrieve_policy_chunks("ML fraud score velocity breach", top_k=5)

@pytest.fixture(scope="module")
def dispute_chunks():
    return retrieve_policy_chunks("card dispute chargeback eligibility", top_k=5)

@pytest.fixture(scope="module")
def sample_embedding():
    return embed_text("test query about fraud detection")


# ── Embedding tests ──────────────────────────────────────────────────────────

class TestEmbeddings:

    def test_embed_returns_list(self, sample_embedding):
        assert isinstance(sample_embedding, list)

    def test_embed_correct_dimension(self, sample_embedding):
        assert len(sample_embedding) == 384

    def test_embed_returns_floats(self, sample_embedding):
        assert all(isinstance(v, float) for v in sample_embedding)

    def test_embed_is_normalised(self, sample_embedding):
        magnitude = math.sqrt(sum(v ** 2 for v in sample_embedding))
        assert abs(magnitude - 1.0) < 0.01

    @pytest.mark.parametrize("text", [
        "fraud detection policy",
        "card dispute chargeback",
        "regulatory compliance AI",
        "merchant compromise investigation",
    ])
    def test_embed_various_inputs(self, text):
        result = embed_text(text)
        assert len(result) == 384

    def test_embed_batch_correct_count(self):
        texts = ["query one", "query two", "query three"]
        result = embed_batch(texts)
        assert len(result) == 3

    def test_embed_batch_correct_dimension(self):
        result = embed_batch(["fraud", "dispute"])
        for embedding in result:
            assert len(embedding) == 384

    def test_different_texts_produce_different_vectors(self):
        v1 = embed_text("fraud detection velocity check")
        v2 = embed_text("chargeback eligibility dispute policy")
        assert v1 != v2

    def test_same_text_produces_same_vector(self):
        v1 = embed_text("consistent query")
        v2 = embed_text("consistent query")
        assert v1 == v2


# ── Retriever tests ──────────────────────────────────────────────────────────

class TestRetriever:

    def test_retrieve_returns_list(self, fraud_chunks):
        assert isinstance(fraud_chunks, list)

    @pytest.mark.parametrize("top_k", [1, 3, 5])
    def test_retrieve_respects_top_k(self, top_k):
        result = retrieve_policy_chunks("fraud policy", top_k=top_k)
        assert len(result) <= top_k

    @pytest.mark.parametrize("field", [
        "chunk_id", "policy_name", "category", "content", "score"
    ])
    def test_chunks_have_required_field(self, fraud_chunks, field):
        for chunk in fraud_chunks:
            assert field in chunk, f"Missing field: {field}"

    def test_scores_are_non_negative(self, fraud_chunks):
        for chunk in fraud_chunks:
            assert chunk["score"] >= 0

    def test_fraud_query_returns_fraud_chunks(self, fraud_chunks):
        categories = [c["category"] for c in fraud_chunks]
        assert "FRAUD" in categories

    def test_dispute_query_returns_dispute_chunks(self, dispute_chunks):
        categories = [c["category"] for c in dispute_chunks]
        assert "DISPUTE" in categories

    def test_chunk_ids_are_unique(self, fraud_chunks):
        ids = [c["chunk_id"] for c in fraud_chunks]
        assert len(ids) == len(set(ids))

    def test_format_context_returns_string(self, fraud_chunks):
        context = format_policy_context(fraud_chunks)
        assert isinstance(context, str)

    def test_format_context_not_empty(self, fraud_chunks):
        context = format_policy_context(fraud_chunks)
        assert len(context) > 0

    def test_format_context_empty_chunks_returns_fallback(self):
        context = format_policy_context([])
        assert "No relevant policy documents retrieved" in context

    def test_format_context_includes_policy_names(self, fraud_chunks):
        context = format_policy_context(fraud_chunks)
        for chunk in fraud_chunks:
            assert chunk["policy_name"] in context