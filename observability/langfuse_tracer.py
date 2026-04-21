"""
Langfuse tracing integration — compatible with Langfuse v2.
Instruments agent runs with trace/span observability.
"""

from langfuse import Langfuse
from config import settings

_client = None


def get_langfuse() -> Langfuse:
    global _client
    if _client is None:
        _client = Langfuse(
            public_key=settings.langfuse_public_key,
            secret_key=settings.langfuse_secret_key,
            host=settings.langfuse_host,
        )
    return _client


def create_trace(case_id: str, case_type: str, input_data: dict):
    lf = get_langfuse()
    return lf.trace(
        name="fraud-investigation",
        id=case_id,
        input=input_data,
        tags=[case_type],
        metadata={"case_type": case_type},
    )


def log_span(trace, name: str, input_data: dict, output_data: dict):
    return trace.span(
        name=name,
        input=input_data,
        output=output_data,
    )


def finalise_trace(trace, output: dict, passed: bool):
    try:
        trace.update(
            output=output,
            metadata={"guardrail_passed": passed},
        )
        get_langfuse().flush()
    except Exception:
        pass