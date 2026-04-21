"""
Centralised configuration — all env vars loaded here.
No other file should call os.getenv directly.
"""

import os
from pathlib import Path
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).parent / ".env", override=True)


@dataclass(frozen=True)
class Settings:
    # Anthropic
    anthropic_api_key: str
    primary_model: str

    # OpenSearch
    opensearch_host: str
    opensearch_port: int
    opensearch_index: str

    # Langfuse
    langfuse_public_key: str
    langfuse_secret_key: str
    langfuse_host: str

    # FastAPI
    api_host: str
    api_port: int

    # Agent behaviour
    max_retrieval_chunks: int
    guardrail_confidence_threshold: float
    max_agent_iterations: int


def load_settings() -> Settings:
    return Settings(
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY", ""),
        primary_model=os.getenv("PRIMARY_MODEL", "claude-sonnet-4-5"),

        opensearch_host=os.getenv("OPENSEARCH_HOST", "localhost"),
        opensearch_port=int(os.getenv("OPENSEARCH_PORT", "9200")),
        opensearch_index=os.getenv("OPENSEARCH_INDEX", "amex-fraud-policies"),

        langfuse_public_key=os.getenv("LANGFUSE_PUBLIC_KEY", ""),
        langfuse_secret_key=os.getenv("LANGFUSE_SECRET_KEY", ""),
        langfuse_host=os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com"),

        api_host=os.getenv("API_HOST", "0.0.0.0"),
        api_port=int(os.getenv("API_PORT", "8000")),

        max_retrieval_chunks=int(os.getenv("MAX_RETRIEVAL_CHUNKS", "5")),
        guardrail_confidence_threshold=float(os.getenv("GUARDRAIL_CONFIDENCE_THRESHOLD", "0.75")),
        max_agent_iterations=int(os.getenv("MAX_AGENT_ITERATIONS", "10")),
    )


settings = load_settings()