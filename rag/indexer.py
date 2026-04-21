"""
Indexes policy documents into OpenSearch.
Run this once to populate the index before the agents can retrieve from it.
"""

import json
import os
from opensearchpy import OpenSearch
from rag.embeddings import embed_text
from config import settings

INDEX_NAME = settings.opensearch_index

MAPPING = {
    "mappings": {
        "properties": {
            "chunk_id":    {"type": "keyword"},
            "policy_id":   {"type": "keyword"},
            "policy_name": {"type": "text"},
            "category":    {"type": "keyword"},
            "content":     {"type": "text"},
            "embedding":   {"type": "knn_vector", "dimension": 384},
        }
    },
    "settings": {
        "index": {
            "knn": True,
        }
    }
}


def get_client() -> OpenSearch:
    return OpenSearch(
        hosts=[{"host": settings.opensearch_host, "port": settings.opensearch_port}],
        use_ssl=False,
    )


def create_index(client: OpenSearch):
    if not client.indices.exists(index=INDEX_NAME):
        client.indices.create(index=INDEX_NAME, body=MAPPING)
        print(f"Created index: {INDEX_NAME}")
    else:
        print(f"Index already exists: {INDEX_NAME}")


def index_policy_documents(policies_dir: str = "data/policies"):
    client = get_client()
    create_index(client)

    for filename in os.listdir(policies_dir):
        if not filename.endswith(".json"):
            continue

        filepath = os.path.join(policies_dir, filename)
        with open(filepath, "r") as f:
            chunks = json.load(f)

        for chunk in chunks:
            embedding = embed_text(chunk["content"])
            doc = {**chunk, "embedding": embedding}
            client.index(index=INDEX_NAME, id=chunk["chunk_id"], body=doc)
            print(f"Indexed: {chunk['chunk_id']}")

    print("Indexing complete.")


if __name__ == "__main__":
    index_policy_documents()