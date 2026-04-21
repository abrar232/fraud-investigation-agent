"""
Semantic retrieval from OpenSearch.
Given a query string, returns the top-k most relevant policy chunks.
"""

from opensearchpy import OpenSearch
from rag.embeddings import embed_text
from config import settings

INDEX_NAME = settings.opensearch_index


def get_client() -> OpenSearch:
    return OpenSearch(
        hosts=[{"host": settings.opensearch_host, "port": settings.opensearch_port}],
        use_ssl=False,
    )


def retrieve_policy_chunks(query: str, top_k: int = None) -> list[dict]:
    """
    Embed the query and run a k-NN search against the OpenSearch index.
    Returns top_k policy chunks with content and metadata.
    """
    k = top_k or settings.max_retrieval_chunks
    client = get_client()
    query_embedding = embed_text(query)

    search_body = {
        "size": k,
        "query": {
            "knn": {
                "embedding": {
                    "vector": query_embedding,
                    "k": k,
                }
            }
        },
        "_source": ["chunk_id", "policy_id", "policy_name", "category", "content"],
    }

    response = client.search(index=INDEX_NAME, body=search_body)
    hits = response["hits"]["hits"]

    return [
        {
            "chunk_id": h["_source"]["chunk_id"],
            "policy_id": h["_source"]["policy_id"],
            "policy_name": h["_source"]["policy_name"],
            "category": h["_source"]["category"],
            "content": h["_source"]["content"],
            "score": h["_score"],
        }
        for h in hits
    ]


def format_policy_context(chunks: list[dict]) -> str:
    """
    Formats retrieved chunks into a single context string
    for injection into the decision orchestrator prompt.
    """
    if not chunks:
        return "No relevant policy documents retrieved."

    sections = []
    for i, chunk in enumerate(chunks, 1):
        sections.append(
            f"[Policy {i}: {chunk['policy_name']} | Category: {chunk['category']}]\n"
            f"{chunk['content']}"
        )

    return "\n\n---\n\n".join(sections)