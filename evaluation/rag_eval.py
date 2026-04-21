"""
RAG evaluation — measures retrieval precision and groundedness.
Tests whether the policy retriever returns relevant chunks for known queries.
"""

import json
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rag.retriever import retrieve_policy_chunks

RAG_TEST_CASES = [
    {
        "query": "card dispute chargeback eligibility unauthorised transaction",
        "expected_categories": ["DISPUTE"],
        "expected_chunk_ids": ["DISP-001", "DISP-004"],
        "description": "Dispute query should return dispute policy chunks",
    },
    {
        "query": "fraud ML score velocity check account takeover",
        "expected_categories": ["FRAUD"],
        "expected_chunk_ids": ["FRAUD-001", "FRAUD-002", "FRAUD-003"],
        "description": "Fraud query should return fraud detection policy chunks",
    },
    {
        "query": "regulatory compliance AI decision explainability audit",
        "expected_categories": ["COMPLIANCE"],
        "expected_chunk_ids": ["COMP-001", "COMP-002"],
        "description": "Compliance query should return compliance policy chunks",
    },
    {
        "query": "merchant compromise chargeback rate investigation",
        "expected_categories": ["FRAUD", "DISPUTE"],
        "expected_chunk_ids": ["FRAUD-006"],
        "description": "Merchant query should return merchant compromise policy",
    },
]


def evaluate_retrieval_precision(chunks: list[dict], expected_chunk_ids: list[str]) -> float:
    """Precision: what fraction of retrieved chunks are relevant."""
    if not chunks:
        return 0.0
    retrieved_ids = {c["chunk_id"] for c in chunks}
    expected_ids = set(expected_chunk_ids)
    relevant_retrieved = retrieved_ids & expected_ids
    return len(relevant_retrieved) / len(retrieved_ids)


def evaluate_retrieval_recall(chunks: list[dict], expected_chunk_ids: list[str]) -> float:
    """Recall: what fraction of expected chunks were retrieved."""
    if not expected_chunk_ids:
        return 1.0
    retrieved_ids = {c["chunk_id"] for c in chunks}
    expected_ids = set(expected_chunk_ids)
    relevant_retrieved = retrieved_ids & expected_ids
    return len(relevant_retrieved) / len(expected_ids)


def evaluate_category_relevance(chunks: list[dict], expected_categories: list[str]) -> float:
    """What fraction of retrieved chunks belong to expected categories."""
    if not chunks:
        return 0.0
    relevant = sum(1 for c in chunks if c["category"] in expected_categories)
    return relevant / len(chunks)


def run_rag_evaluation():
    print("=" * 60)
    print("RAG EVALUATION SUITE")
    print("=" * 60)

    results = []
    for test in RAG_TEST_CASES:
        print(f"\nTest: {test['description']}")
        chunks = retrieve_policy_chunks(test["query"], top_k=5)

        precision = evaluate_retrieval_precision(chunks, test["expected_chunk_ids"])
        recall = evaluate_retrieval_recall(chunks, test["expected_chunk_ids"])
        category_relevance = evaluate_category_relevance(chunks, test["expected_categories"])
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

        print(f"  Retrieved chunks: {[c['chunk_id'] for c in chunks]}")
        print(f"  Precision:          {precision:.2f}")
        print(f"  Recall:             {recall:.2f}")
        print(f"  F1:                 {f1:.2f}")
        print(f"  Category relevance: {category_relevance:.2f}")

        results.append({
            "test": test["description"],
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "category_relevance": category_relevance,
        })

    avg_precision = sum(r["precision"] for r in results) / len(results)
    avg_recall = sum(r["recall"] for r in results) / len(results)
    avg_f1 = sum(r["f1"] for r in results) / len(results)
    avg_category = sum(r["category_relevance"] for r in results) / len(results)

    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"  Average Precision:          {avg_precision:.2f}")
    print(f"  Average Recall:             {avg_recall:.2f}")
    print(f"  Average F1:                 {avg_f1:.2f}")
    print(f"  Average Category Relevance: {avg_category:.2f}")
    print("=" * 60)

    return results


if __name__ == "__main__":
    run_rag_evaluation()